"""What the far parts (fuji.py, far_city.py, far_sky.py) share: the painting's camera, the dusk sky as a function of the
direction, the aerial haze, a few node and noise helpers, the proofs and the glb export.

Blender axes: x right, y ahead, z up, metres; the painting's eye at (0, 0, 1.41). In the glb (y up) the eye is at
(0, 1.41, 0) looking along -z. Colours are sRGB triples (0-255) read by eye on the poster, never a texture of it.
"""
import os
import sys
import math
import json
import struct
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
    k = 0.10 + 0.90 * smooth(0.85, 2.6, np.abs(d[..., 0]) / np.maximum(d[..., 1], 1e-3))
    t = d[..., 2] / np.sqrt(d[..., 1] ** 2 + k * d[..., 0] ** 2 + 1e-9)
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
    # (flat bands in the painting's frame, a true dome away from it)
    k = n.math('MULTIPLY_ADD', n.smooth(0.85, 2.6, n.math('DIVIDE', n.math('ABSOLUTE', x), n.math('MAXIMUM', y, 1e-3))), 0.90, 0.10)
    h = n.math('SQRT', n.math('ADD', n.math('MULTIPLY', y, y), n.math('MULTIPLY_ADD', n.math('MULTIPLY', x, x), k, 1e-9)))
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
    kit.evening_light(stars=False, afterglow=0.31, fill=0.67)                # (each far part has its own last light)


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


def views(cam, path, poses, samples=10):
    """eight small views on one sheet, two by two; poses: (eye, target, lens)"""
    ims = []
    for i, (e, t, l) in enumerate(poses):
        look(cam, e, t, l); p = '%s.%d.png' % (path, i); shoot(cam, p, (800, 450), samples=samples); ims.append(pixels(p)); os.remove(p)
    g = np.ones((450, 8, 3), np.float32); rows = [np.concatenate([ims[i], g, ims[i + 1]], 1) for i in range(0, len(ims), 2)]
    save(path, np.concatenate([np.concatenate([r, np.ones((8, r.shape[1], 3), np.float32)], 0) for r in rows], 0))


def film(cam, path, poses, tmp, samples=8, fps=12):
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


def decimate(ob, ratio):
    """a lighter mesh for the glb, on every object that shares it"""
    m = ob.modifiers.new('d', 'DECIMATE'); m.ratio = ratio
    dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
    ob.modifiers.clear(); old = ob.data
    for o in bpy.data.objects:
        if o.data == old:
            o.data = me


def write_glb(objects, path, unlit=(), fade=None, smooth_=()):
    """a small glb: positions on 16 bits (KHR_mesh_quantization), the vertex colours as the whole material, the repeated
    houses and trees as GPU instances (EXT_mesh_gpu_instancing). y up, metres, the eye at (0, 1.41, 0) looking along -z.
    unlit: materials (parts of names) shown as they are, KHR_materials_unlit; fade: {part of a material's name: (z0, z1)}: the
    alpha that melts the foot of the far towers; smooth_: materials that carry normals (the others are flat shaded)."""
    J = dict(asset=dict(version='2.0', generator='tools/world'), scene=0, scenes=[dict(nodes=[])], nodes=[], meshes=[], materials=[], accessors=[], bufferViews=[],
             extensionsUsed=['KHR_mesh_quantization', 'KHR_materials_unlit', 'EXT_mesh_gpu_instancing'], extensionsRequired=['KHR_mesh_quantization'])
    blob = bytearray(); mats = {}
    def acc(a, ctype, kind, norm=False, target=None, mm=False):
        while len(blob) % 4:
            blob.append(0)
        v = dict(buffer=0, byteOffset=len(blob), byteLength=a.nbytes)
        if target:
            v['target'] = target
        if a.ndim == 2 and target == 34962:
            v['byteStride'] = a.strides[0]
        blob.extend(a.tobytes()); J['bufferViews'].append(v); q = dict(bufferView=len(J['bufferViews']) - 1, componentType=ctype, count=len(a), type=kind)
        if norm:
            q['normalized'] = True
        if mm:
            q['min'], q['max'] = [int(x) for x in a[:, :3].min(0)], [int(x) for x in a[:, :3].max(0)]
        J['accessors'].append(q); return len(J['accessors']) - 1
    def mat(m, alpha):
        if m.name not in mats:
            d = dict(name=m.name, pbrMetallicRoughness=dict(metallicFactor=0.0, roughnessFactor=0.9), doubleSided=False)
            if any(u in m.name for u in unlit):
                d['extensions'] = dict(KHR_materials_unlit={})
            if alpha:
                d['alphaMode'] = 'BLEND'
            if 'sky' in m.name or 'star' in m.name:
                d['doubleSided'] = True
            J['materials'].append(d); mats[m.name] = len(J['materials']) - 1
        return mats[m.name]
    groups = {}; tris = 0
    for o in objects:
        groups.setdefault(o.data, []).append(o)
    for me, obs in groups.items():
        me.calc_loop_triangles(); nt = len(me.loop_triangles); L = np.empty(nt * 3, np.int32); me.loop_triangles.foreach_get('loops', L)
        V = np.empty(len(me.loops), np.int32); me.loops.foreach_get('vertex_index', V); V = V[L]
        M = np.empty(nt, np.int32); me.loop_triangles.foreach_get('material_index', M)
        co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
        N = np.empty(len(co) * 3, np.float32); me.vertices.foreach_get('normal', N); N = N.reshape(-1, 3)
        a = me.color_attributes['Col']; q = np.empty(len(a.data) * 4, np.float32); a.data.foreach_get('color', q); q = q.reshape(-1, 4); col = q[L] if a.domain == 'CORNER' else q[V]
        mid = (co.min(0) + co.max(0)) / 2; half = max(float((co.max(0) - co.min(0)).max()) / 2, 1e-3)
        P = np.round((co - mid) / half * 32767).astype(np.int16); P = np.stack([P[:, 0], P[:, 2], -P[:, 1]], 1)
        N = np.stack([N[:, 0], N[:, 2], -N[:, 1]], 1)
        prims = []
        for k in np.unique(M):
            m = me.materials[k]; f = np.repeat(M == k, 3); vi, c = V[f], np.clip(col[f], 0, 1).copy(); fa = [z for n_, z in (fade or {}).items() if n_ in m.name]; c[:, 3] = 1
            if fa:
                c[:, 3] = smooth(*fa[0], co[vi, 2] + obs[0].location.z)
            c = np.round(c * 65535).astype(np.uint16); sm = any(n_ in m.name for n_ in smooth_)
            key = np.zeros((len(vi), 8), np.int16); key[:, :3] = P[vi]; key[:, 4:] = c.view(np.int16)
            if sm:
                key[:, 3] = vi % 32767
            _, first, inv = np.unique(key.view('V16').ravel(), return_index=True, return_inverse=True); inv = inv.ravel()
            t = inv.reshape(-1, 3); t = t[(t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 0] != t[:, 2])]; tris += len(t)
            pa = np.zeros((len(first), 4), np.int16); pa[:, :3] = P[vi][first]
            at_ = dict(POSITION=acc(pa, 5122, 'VEC3', True, 34962, True), COLOR_0=acc(c[first] if fa else c[first], 5123, 'VEC4', True, 34962))
            if sm:
                na = np.zeros((len(first), 4), np.int8); na[:, :3] = np.round(N[vi][first] * 127); at_['NORMAL'] = acc(na, 5120, 'VEC3', True, 34962)
            i32 = len(first) > 65535; prims.append(dict(attributes=at_, indices=acc(t.ravel().astype(np.uint32 if i32 else np.uint16), 5125 if i32 else 5123, 'SCALAR', target=34963), material=mat(m, bool(fa))))
        J['meshes'].append(dict(name=me.name, primitives=prims)); mi = len(J['meshes']) - 1
        T, R, S = [], [], []
        for o in obs:
            q = o.rotation_euler.to_quaternion(); sc = np.array(o.scale); t = np.array(o.location) + np.array(q @ Vector(mid * sc))
            T.append((t[0], t[2], -t[1])); R.append((q.x, q.z, -q.y, q.w)); S.append((sc[0] * half, sc[2] * half, sc[1] * half))
        kind = dict(kind=str(obs[0].get('kind', 'solid')))
        if len(obs) > 6:
            A = {k: acc(np.array(v, np.float32), 5126, kd) for k, v, kd in (('TRANSLATION', T, 'VEC3'), ('ROTATION', R, 'VEC4'), ('SCALE', S, 'VEC3'))}
            J['nodes'].append(dict(name=obs[0].name.split('.')[0], mesh=mi, extras=kind, extensions=dict(EXT_mesh_gpu_instancing=dict(attributes=A))))
        else:
            for o, t, r, z in zip(obs, T, R, S):
                J['nodes'].append(dict(name=o.name, mesh=mi, translation=[float(v) for v in t], rotation=[float(v) for v in r], scale=[float(v) for v in z], extras=kind))
    J['scenes'][0]['nodes'] = list(range(len(J['nodes'])))
    while len(blob) % 4:
        blob.append(0)
    J['buffers'] = [dict(byteLength=len(blob))]; js = json.dumps(J, separators=(',', ':')).encode(); js += b' ' * (-len(js) % 4)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'wb') as f:
        f.write(struct.pack('<III', 0x46546C67, 2, 28 + len(js) + len(blob)) + struct.pack('<II', len(js), 0x4E4F534A) + js + struct.pack('<II', len(blob), 0x004E4942) + blob)
    print(os.path.basename(path), os.path.getsize(path) // 1024, 'KB,', len(objects), 'objects,', len(groups), 'meshes,', tris, 'triangles')


def args():
    a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    g = lambda k, d=None: a[a.index(k) + 1] if k in a else d
    return a, g
