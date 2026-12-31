"""What the far parts (fuji.py, far_city.py, far_sky.py) share: the painting's camera, the dusk sky as a function of the
direction, the aerial haze, a few node and noise helpers, the proofs and the glb export.

Blender axes: x right, y ahead, z up, metres; the painting's eye at (0, 0, 1.41). In the glb (y up) the eye is at
(0, 1.41, 0) looking along -z. Colours are sRGB triples (0-255) read by eye on the poster, never a texture of it.
"""
import os
import sys
import math
import subprocess
import numpy as np
import bpy
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
W, H, F, CX, CY, EYE = 1456, 816, 959.5, 700.0, 615.0, 1.41


def lin(c):
    c = np.asarray(c, float) / 255.0
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def rgba(c):
    return (*[float(v) for v in lin(c)], 1.0)


PLAIN = '--glb' in sys.argv                      # the glb keeps plain colours; the Blender scene is seen through the kit's AgX
_EM = {}


def em(c):
    """the radiance that the screen shows as this sRGB triple, through the kit's view (haze, sky, lit panes, the clouds)"""
    if PLAIN:
        return lin(c)
    k = tuple(round(float(v), 2) for v in c)
    if k not in _EM:
        _EM[k] = np.array(kit.display_to_scene(np.array(k) / 255.0))
    return _EM[k]


def glow(c):
    return (*[float(v) for v in em(c)], 1.0)


def at(col, row, D):
    """the point seen at (col, row) of the poster, D metres ahead"""
    return ((col - CX) * D / F, D, EYE - (row - CY) * D / F)


def seen(P):
    """the poster's (col, row) of points (n, 3)"""
    P = np.asarray(P, float)
    return CX + F * P[..., 0] / P[..., 1], CY + F * (EYE - P[..., 2]) / P[..., 1]


# ---------------------------------------------------------------- noise (numpy)
def _h(ix, iy, seed):
    n = (ix.astype(np.int64) * 374761393 + iy.astype(np.int64) * 668265263 + seed * 974634777) & 0x7fffffff
    n = ((n ^ (n >> 13)) * 1274126177) & 0x7fffffff
    return ((n ^ (n >> 16)) & 0xffff) / 65535.0


def noise2(x, y, seed=0, px=0):
    """smooth value noise 0..1, periodic in x with the integer period px (0: none)"""
    x, y = np.broadcast_arrays(np.asarray(x, float), np.asarray(y, float))
    xi, yi = np.floor(x), np.floor(y)
    fx, fy = x - xi, y - yi
    fx = fx ** 3 * (fx * (fx * 6 - 15) + 10); fy = fy ** 3 * (fy * (fy * 6 - 15) + 10)
    x0, x1 = xi, xi + 1
    if px:
        x0, x1 = x0 % px, x1 % px
    a, b = _h(x0, yi, seed), _h(x1, yi, seed)
    c, d = _h(x0, yi + 1, seed), _h(x1, yi + 1, seed)
    return (a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy


def fbm2(x, y, seed=0, px=0, octaves=5, gain=0.5):
    s = 0.0; a = 1.0; t = 0.0
    for i in range(octaves):
        s = s + a * noise2(x * 2 ** i, y * 2 ** i, seed + i * 17, px * 2 ** i)
        t += a; a *= gain
    return s / t


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


# ---------------------------------------------------------------- nodes
class Nodes:
    """a short hand for a node tree: n.math('ADD', a, b), n.mix(f, a, b), ..."""
    def __init__(self, tree):
        self.t = tree; self.k = 0

    def new(self, kind, **kw):
        n = self.t.nodes.new(kind); self.k += 1
        n.location = (self.k * 40, -(self.k % 7) * 120)
        for a, v in kw.items():
            setattr(n, a, v)
        return n

    def put(self, sock, v):
        if v is None:
            return
        if isinstance(v, bpy.types.NodeSocket):
            self.t.links.new(v, sock)
        else:
            sock.default_value = v

    def math(self, op, a, b=None, c=None, clamp=False):
        n = self.new('ShaderNodeMath', operation=op, use_clamp=clamp)
        for i, v in enumerate((a, b, c)):
            self.put(n.inputs[i], v)
        return n.outputs[0]

    def vmath(self, op, a, b=None, out=0):
        n = self.new('ShaderNodeVectorMath', operation=op)
        self.put(n.inputs[0], a); self.put(n.inputs[1], b)
        return n.outputs[out]

    def smooth(self, a, b, x):
        n = self.new('ShaderNodeMapRange', interpolation_type='SMOOTHSTEP')
        self.put(n.inputs[0], x); self.put(n.inputs[1], a); self.put(n.inputs[2], b)
        return n.outputs[0]

    def mix(self, f, a, b, blend='MIX'):
        n = self.new('ShaderNodeMix', data_type='RGBA', blend_type=blend, clamp_factor=True)
        self.put(n.inputs[0], f); self.put(n.inputs[6], a); self.put(n.inputs[7], b)
        return n.outputs[2]

    def sep(self, v):
        n = self.new('ShaderNodeSeparateXYZ'); self.put(n.inputs[0], v)
        return n.outputs[0], n.outputs[1], n.outputs[2]

    def comb(self, x, y, z):
        n = self.new('ShaderNodeCombineXYZ')
        for i, v in enumerate((x, y, z)):
            self.put(n.inputs[i], v)
        return n.outputs[0]

    def noise(self, v, scale, detail=4, rough=0.55, dist=0.0):
        n = self.new('ShaderNodeTexNoise')
        self.put(n.inputs['Vector'], v); n.inputs['Scale'].default_value = scale
        n.inputs['Detail'].default_value = detail; n.inputs['Roughness'].default_value = rough
        n.inputs['Distortion'].default_value = dist
        return n.outputs[0]

    def ramp(self, f, stops, interp='LINEAR'):
        n = self.new('ShaderNodeValToRGB'); r = n.color_ramp; r.interpolation = interp
        while len(r.elements) < len(stops):
            r.elements.new(0.5)
        for e, (p, c) in zip(r.elements, stops):
            e.position = p; e.color = c if len(c) == 4 else rgba(c)
        self.put(n.inputs[0], f)
        return n.outputs[0]

    def attr(self, name, out='Color', kind='GEOMETRY'):
        n = self.new('ShaderNodeAttribute', attribute_name=name, attribute_type=kind)
        return n.outputs[out]

    def pos(self):
        return self.new('ShaderNodeNewGeometry').outputs['Position']

    def emit(self, c, s=1.0):
        n = self.new('ShaderNodeEmission'); self.put(n.inputs[0], c); self.put(n.inputs[1], s)
        return n.outputs[0]

    def mixs(self, f, a, b):
        n = self.new('ShaderNodeMixShader')
        self.put(n.inputs[0], f); self.t.links.new(a, n.inputs[1]); self.t.links.new(b, n.inputs[2])
        return n.outputs[0]

    def out(self, s):
        n = self.new('ShaderNodeOutputMaterial'); self.t.links.new(s, n.inputs[0])


def material(name):
    m = bpy.data.materials.new(name); m.use_nodes = True
    m.node_tree.nodes.clear()
    return m, Nodes(m.node_tree)


# ---------------------------------------------------------------- the dusk sky, a colour by direction
# the poster's rows (its sky is the same on a row from edge to edge), then above its top edge up to the zenith
SKY_ROWS = [(-2600, (38, 34, 74)), (-900, (48, 40, 82)), (-300, (60, 46, 90)), (0, (76, 54, 95)), (25, (83, 56, 97)),
            (50, (93, 57, 96)), (75, (103, 60, 96)), (100, (109, 63, 96)), (125, (128, 63, 94)), (150, (142, 66, 97)),
            (175, (159, 71, 98)), (200, (178, 77, 97)), (225, (196, 79, 97)), (250, (215, 85, 100)), (275, (240, 92, 99)),
            (300, (246, 94, 98)), (330, (250, 97, 97)), (365, (253, 103, 95)), (400, (254, 110, 96)),
            (480, (250, 128, 108)), (560, (214, 112, 108)), (615, (184, 104, 112)), (700, (140, 90, 108)), (1100, (104, 74, 98))]


def _u(row):
    return math.atan((CY - row) / F) / math.pi + 0.5


def sky_colour(d):
    """the sky's linear colour in the directions d (n, 3): the node group below, in numpy"""
    d = np.asarray(d, float); d = d / np.linalg.norm(d, axis=-1, keepdims=True)
    t = d[..., 2] / np.sqrt(d[..., 1] ** 2 + 0.10 * d[..., 0] ** 2 + 1e-9)
    u = np.arctan(t) / math.pi + 0.5
    st = sorted((_u(r), em(c)) for r, c in SKY_ROWS)
    c = np.stack([np.interp(u, [s[0] for s in st], [s[1][k] for s in st]) for k in range(3)], -1)
    b = smooth(0.35, -1.0, d[..., 1])[..., None]
    return c * (1 - b) + (c * np.array([0.58, 0.60, 0.88]) + np.array([0.004, 0.004, 0.012])) * b


def sky_group():
    """the node group: a direction in, the dusk sky's colour out (the haze fades into it as well)"""
    g = bpy.data.node_groups.get('far_sky_colour')
    if g:
        return g
    g = bpy.data.node_groups.new('far_sky_colour', 'ShaderNodeTree')
    g.interface.new_socket('Direction', in_out='INPUT', socket_type='NodeSocketVector')
    g.interface.new_socket('Color', in_out='OUTPUT', socket_type='NodeSocketColor')
    n = Nodes(g)
    d = n.vmath('NORMALIZE', n.new('NodeGroupInput').outputs[0])
    x, y, z = n.sep(d)
    h = n.math('SQRT', n.math('ADD', n.math('MULTIPLY', y, y), n.math('MULTIPLY_ADD', n.math('MULTIPLY', x, x), 0.10, 1e-9)))
    # the brush's long flat strokes: the row wavers a little
    t = n.math('DIVIDE', z, h)
    st = n.noise(n.comb(n.math('MULTIPLY', x, 5.0), n.math('MULTIPLY', y, 5.0), n.math('MULTIPLY', t, 95.0)), 1.0, 3, 0.6)
    st2 = n.noise(n.comb(n.math('MULTIPLY', x, 2.0), n.math('MULTIPLY_ADD', y, 2.0, 3.0), n.math('MULTIPLY', t, 26.0)), 1.0, 2, 0.5)
    w = n.math('ADD', n.math('MULTIPLY', n.math('SUBTRACT', st, 0.5), 0.013), n.math('MULTIPLY', n.math('SUBTRACT', st2, 0.5), 0.015))
    u = n.math('ADD', n.math('MULTIPLY_ADD', n.math('ARCTAN2', z, h), 1 / math.pi, 0.5), w)
    c = n.ramp(u, sorted((_u(r), glow(q)) for r, q in SKY_ROWS))
    back = n.mix(1.0, n.mix(1.0, c, (0.58, 0.60, 0.88, 1), 'MULTIPLY'), (0.004, 0.004, 0.012, 1), 'ADD')
    c = n.mix(n.smooth(0.35, -1.0, y), c, back)
    o = n.new('NodeGroupOutput'); g.links.new(c, o.inputs[0])
    return g


def sky_of(n, direction):
    s = n.new('ShaderNodeGroup', node_tree=sky_group()); n.put(s.inputs[0], direction)
    return s.outputs[0]


def view_dir(n):
    """from the camera to the shaded point"""
    return n.vmath('MULTIPLY', n.new('ShaderNodeNewGeometry').outputs['Incoming'], (-1.0, -1.0, -1.0))


def distance(n):
    return n.new('ShaderNodeCameraData').outputs['View Distance']


def dome(col, R=30000.0, name='far_sky_dome'):
    """the dusk sky all around, as a sphere about the eye"""
    nu, nv = 96, 48
    v, f, uvs = [], [], []
    for j in range(nv + 1):
        e = math.radians(-90 + 180.0 * j / nv)
        for i in range(nu):
            a = 2 * math.pi * i / nu
            v.append((R * math.cos(e) * math.sin(a), R * math.cos(e) * math.cos(a), EYE + R * math.sin(e)))
    f = [(j * nu + i, (j + 1) * nu + i, (j + 1) * nu + (i + 1) % nu, j * nu + (i + 1) % nu) for j in range(nv) for i in range(nu)]
    ob = mesh(name, v, f, col)
    m, n = material('dusk_sky')
    n.out(n.emit(sky_of(n, view_dir(n))))                                 # (by the view's direction: the same sky from any place)
    ob.data.materials.append(m)
    set_colour(ob, sky_colour(np.array(v) - np.array([0, 0, EYE])))
    for k in ('visible_shadow', 'visible_diffuse', 'visible_glossy', 'visible_transmission'):
        setattr(ob, k, False)
    ob['kind'] = 'backdrop'
    return ob


# ---------------------------------------------------------------- meshes
def mesh(name, verts, faces, col, smooth_shade=True):
    me = bpy.data.meshes.new(name)
    verts = np.asarray(verts, np.float32)
    if isinstance(faces, np.ndarray):
        nf, k = faces.shape
        me.vertices.add(len(verts)); me.vertices.foreach_set('co', verts.ravel())
        me.loops.add(nf * k); me.loops.foreach_set('vertex_index', faces.astype(np.int32).ravel())
        me.polygons.add(nf); me.polygons.foreach_set('loop_start', np.arange(0, nf * k, k, dtype=np.int32))
        me.update(calc_edges=True)
    else:
        me.from_pydata(verts.tolist(), [], faces); me.update()
    me.polygons.foreach_set('use_smooth', np.full(len(me.polygons), smooth_shade))
    ob = bpy.data.objects.new(name, me)
    col.objects.link(ob)
    return ob


def set_colour(ob, rgb, name='Col', alpha=None):
    """a linear colour by vertex (n, 3), also what the glb carries"""
    a = ob.data.color_attributes.new(name, 'FLOAT_COLOR', 'POINT')
    q = np.ones((len(ob.data.vertices), 4), np.float32); q[:, :3] = rgb
    if alpha is not None:
        q[:, 3] = alpha
    a.data.foreach_set('color', q.ravel())


def set_value(ob, v, name):
    a = ob.data.attributes.new(name, 'FLOAT', 'POINT'); a.data.foreach_set('value', np.asarray(v, np.float32))


def coords(ob):
    a = np.empty(len(ob.data.vertices) * 3, np.float32); ob.data.vertices.foreach_get('co', a)
    return a.reshape(-1, 3)


# ---------------------------------------------------------------- the scene, the proofs
def fresh():
    kit.new_scene()
    s = bpy.context.scene
    c = bpy.data.collections.new('far'); s.collection.children.link(c)
    return c


def ambient():
    """the kit's evening light (its stars left out: the painted ones are in far_sky.py)"""
    kit.evening_light(stars=False)


def camera(name='painting'):
    if name == 'painting':
        return kit.painting_camera()
    c = bpy.data.cameras.new(name); o = bpy.data.objects.new(name, c)
    bpy.context.scene.collection.objects.link(o)
    c.sensor_fit = 'HORIZONTAL'; c.sensor_width = 36.0
    c.clip_start, c.clip_end = 0.1, 90000.0
    return o


def look(o, eye, target, lens=36.0):
    o.location = eye; o.data.lens = lens
    o.rotation_euler = (Vector(target) - Vector(eye)).to_track_quat('-Z', 'Y').to_euler()


def setup(samples=32):
    s = bpy.context.scene
    kit.quality(True, samples); s.cycles.transparent_max_bounces = 96
    s.render.image_settings.file_format = 'PNG'


def shoot(cam, path, size, crop=None, samples=None, scale=100):
    """crop: the poster box (x0, y0, x1, y1), the painting's camera only"""
    s = bpy.context.scene; r = s.render
    s.camera = cam; r.resolution_x, r.resolution_y = size; r.resolution_percentage = scale
    r.use_border = r.use_crop_to_border = bool(crop)
    if crop:
        x0, y0, x1, y1 = crop
        r.border_min_x, r.border_max_x = x0 / W, x1 / W
        r.border_min_y, r.border_max_y = 1 - y1 / H, 1 - y0 / H
    if samples:
        s.cycles.samples = samples
    r.filepath = path
    bpy.ops.render.render(write_still=True)


def film(cam, path, poses, tmp, samples=6, fps=24):
    """poses: (eye, target, lens) by frame; an mp4 of 960 x 540"""
    os.makedirs(tmp, exist_ok=True)
    for i, (e, t, l) in enumerate(poses):
        fp = os.path.join(tmp, 'f%04d.png' % i)
        if os.path.exists(fp):
            continue
        look(cam, e, t, l)
        shoot(cam, fp, (960, 540), samples=samples)
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', str(fps), '-i', os.path.join(tmp, 'f%04d.png'), '-vf',
                    'fps=24', '-c:v', 'libx264', '-crf', '21', '-maxrate', '4500k', '-bufsize', '9000k', '-pix_fmt', 'yuv420p',
                    '-movflags', '+faststart', path], check=True)


def pixels(path):
    im = bpy.data.images.load(path, check_existing=False); im.colorspace_settings.name = 'Non-Color'
    w, h = im.size; a = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(a); bpy.data.images.remove(im)
    return a.reshape(h, w, 4)[::-1, :, :3]


def save(path, a):
    h, w = a.shape[:2]
    im = bpy.data.images.new('tmp', w, h, alpha=False); im.colorspace_settings.name = 'Non-Color'
    q = np.ones((h, w, 4), np.float32); q[..., :3] = a[::-1]
    im.pixels.foreach_set(q.ravel()); im.filepath_raw = path; im.file_format = 'PNG'; im.save(); bpy.data.images.remove(im)


def compare(render_png, crop, path):
    """the render's crop and the poster's, side by side (the poster's pixels doubled up to the render's size)"""
    a = pixels(render_png); x0, y0, x1, y1 = crop
    b = pixels(os.path.join(ROOT, 'assets', 'poster_settled.webp'))[y0:y1, x0:x1]
    k = max(1, round(a.shape[0] / b.shape[0])); b = b.repeat(k, 0).repeat(k, 1)[:a.shape[0], :a.shape[1]]
    save(path, np.concatenate([a[:b.shape[0], :b.shape[1]], np.ones((b.shape[0], 12, 3), np.float32), b], 1))


def plain(objects, unlit=(), fade=None):
    """for the glb: every material becomes its vertex colours alone (names in unlit: shown as they are, no light);
    fade: {part of a material's name: (z0, z1)}: gone at z0, whole at z1 (the haze that hides the foot of the far towers)"""
    done = {}
    for me in {o.data for o in objects}:
        for i, m in enumerate(me.materials):
            if m.name not in done:
                q = bpy.data.materials.new(m.name + '_plain'); q.use_nodes = True; t = q.node_tree; t.nodes.clear(); n = Nodes(t)
                c = n.new('ShaderNodeVertexColor', layer_name='Col')
                if any(u in m.name for u in unlit):
                    n.out(n.emit(c.outputs[0]))
                else:
                    b = n.new('ShaderNodeBsdfPrincipled'); t.links.new(c.outputs[0], b.inputs['Base Color']); b.inputs['Roughness'].default_value = 0.9; b.inputs['Metallic'].default_value = 0.0
                    if fade and any(k in m.name for k in fade):
                        t.links.new(c.outputs[1], b.inputs['Alpha']); q.surface_render_method = 'BLENDED'
                    n.out(b.outputs[0])
                done[m.name] = q
            me.materials[i] = done[m.name]
        a = me.color_attributes.get('Col')
        if a:
            me.color_attributes.active_color = a; me.color_attributes.render_color_index = list(me.color_attributes).index(a)
        for x in [x.name for x in me.attributes if x.name in ('snow', 'lit', 'rim', 'wood', 'lake', 'shore', 'road')]:
            me.attributes.remove(me.attributes[x])
    for k, (z0, z1) in (fade or {}).items():
        for o in objects:
            if any(k in m.name for m in o.data.materials):
                me = o.data; a = me.color_attributes['Col']; v = coords(o)[:, 2] + o.location.z; q = np.empty(len(a.data) * 4, np.float32); a.data.foreach_get('color', q); q = q.reshape(-1, 4)
                if a.domain == 'CORNER':
                    li = np.empty(len(me.loops), np.int32); me.loops.foreach_get('vertex_index', li); v = v[li]
                q[:, 3] = smooth(z0, z1, v); a.data.foreach_set('color', q.ravel())


def decimate(ob, ratio):
    m = ob.modifiers.new('d', 'DECIMATE'); m.ratio = ratio
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()), preserve_all_data_layers=True, depsgraph=bpy.context.evaluated_depsgraph_get())
    ob.modifiers.clear(); old = ob.data
    for o in bpy.data.objects:
        if o.data == old:
            o.data = me


def export(objects, path, **kw):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    keep = set(objects)
    for o in list(bpy.data.objects):
        if o not in keep:
            bpy.data.objects.remove(o)
    a = dict(filepath=path, export_format='GLB', export_yup=True, export_extras=True, export_apply=False, export_animations=False, export_cameras=False,
             export_lights=False, export_vertex_color='MATERIAL', export_texcoords=False, export_attributes=False)
    a.update(kw)
    bpy.ops.export_scene.gltf(**a)
    print(os.path.basename(path), os.path.getsize(path) // 1024, 'KB,', len(objects), 'objects,', len({o.data for o in objects}), 'meshes')


def args():
    a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    g = lambda k, d=None: a[a.index(k) + 1] if k in a else d
    return a, g
