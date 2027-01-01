"""The shared kit of the 3D street (Blender 5.3, one importable file, nothing to install). Read KIT.md first.

    import sys; sys.path.insert(0, 'tools/world'); import kit
    kit.new_scene(); kit.painting_camera(); kit.evening_light()
    wall = kit.boards_wall(3, 2.8, colour=(1130, 480, 1150, 700), at=(4.62, 9, .15), face='-X')
    kit.render_proofs(wall, 'tools/world/proofs/wall', (1100, 300, 1290, 760), preview=True)

Axes: X right, Y ahead into the street, Z up, metres; road z = 0, sidewalks z = 0.15. Every generator is built around its
own origin with its FRONT TOWARDS -Y, X along its width, then put at `at` and turned to `face` ('-Y' faces the painting's
eye, '-X' is a right-hand shop front, '+X' a left-hand one, or an angle in degrees).
A colour is a poster rectangle (x0, y0, x1, y1), '#rrggbb', or a linear (r, g, b) albedo.
"""
import math
import os
import random
import shutil
import subprocess
import warnings

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

warnings.filterwarnings('ignore', category=DeprecationWarning)
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ASSETS = os.path.join(ROOT, 'assets')
F, CX, CY, EYE = 959.5, 700.0, 615.0, 1.41
W, H = 1456, 816
ROAD, WALK = 0.0, 0.15
KERB = 2.80            # |X| of both kerbs
XR, XL = 4.62, -5.45   # the right-hand and left-hand shop fronts
VIEW, LOOK = 'AgX', 'None'


# =====================================================================================================================
# 1. the painting's camera and its pixels
# =====================================================================================================================
def new_scene():
    """an empty scene (every object, mesh, material removed)"""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    _MATS.clear()
    _TEXT.clear()
    sc = bpy.context.scene
    sc.unit_settings.system = 'METRIC'
    sc.view_settings.view_transform = VIEW
    sc.view_settings.look = LOOK
    return sc


def painting_camera(name='painting_camera'):
    """the painting's exact camera, made the scene's; 1456 x 816"""
    sc = bpy.context.scene
    ob = bpy.data.objects.get(name)
    if ob is None:
        ob = bpy.data.objects.new(name, bpy.data.cameras.new(name))
        sc.collection.objects.link(ob)
    c = ob.data
    c.sensor_fit, c.sensor_width, c.lens = 'HORIZONTAL', 36.0, F * 36.0 / W
    c.shift_x, c.shift_y = (W / 2 - CX) / W, (CY - H / 2) / W
    c.clip_start, c.clip_end = 0.05, 40000
    ob.location, ob.rotation_euler = (0, 0, EYE), (math.pi / 2, 0, 0)
    sc.camera = ob
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = W, H, 100
    return ob


def px_ray(px, py):
    """(origin, unit direction) of the ray through a poster pixel"""
    return Vector((0, 0, EYE)), Vector(((px - CX) / F, 1.0, (CY - py) / F)).normalized()


def on_depth(px, py, depth):
    """the point seen at the pixel, `depth` metres ahead (Y = depth)"""
    return Vector(((px - CX) * depth / F, depth, EYE + (CY - py) * depth / F))


def on_ground(px, py, z=ROAD):
    """the ground point (height z) seen at the pixel; the pixel must be under the horizon (row 615)"""
    return on_depth(px, py, F * (EYE - z) / (py - CY))


def on_x(px, py, x=XR):
    """the point seen at the pixel on the vertical plane X = x (a street front: XR = 4.62, XL = -5.45)"""
    return on_depth(px, py, F * x / (px - CX))


def to_px(p):
    """the poster pixel where a 3D point is seen"""
    return CX + F * p[0] / p[1], CY - F * (p[2] - EYE) / p[1]


def front_rect(box, x=XR):
    """a poster rectangle read on the street front X = x: (at, width, height), ready for a generator's at / w / h with
    face '-X' (right) or '+X' (left). Heights are read in the rectangle's middle column."""
    x0, y0, x1, y1 = box
    a, b = on_x(x0, y1, x), on_x(x1, y1, x)
    m = on_x((x0 + x1) / 2, y1, x)
    top = on_x((x0 + x1) / 2, y0, x)
    return Vector((x, (a.y + b.y) / 2, m.z)), abs(a.y - b.y), top.z - m.z


# =====================================================================================================================
# 2. the painting's colours
# =====================================================================================================================
_POSTER = None
_OCIO = None


def poster():
    """the poster, float sRGB, rows from the top (816, 1456, 3)"""
    global _POSTER
    if _POSTER is None:
        img = bpy.data.images.load(os.path.join(ASSETS, 'poster_settled.webp'))
        w, h = img.size
        a = np.empty(w * h * 4, np.float32)
        img.pixels.foreach_get(a)
        _POSTER = a.reshape(h, w, 4)[::-1, :, :3].copy()
        bpy.data.images.remove(img)
    return _POSTER


def srgb_to_lin(c):
    c = np.asarray(c, float)
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def lin_to_srgb(c):
    c = np.clip(np.asarray(c, float), 0, None)
    return np.where(c <= 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055)


def _box(box):
    x0, y0, x1, y1 = (int(round(v)) for v in box)
    return poster()[max(0, y0):max(y0 + 1, y1), max(0, x0):max(x0 + 1, x1)].reshape(-1, 3)


def sample_colour(box):
    """the poster rectangle's mean colour (x0, y0, x1, y1), linear RGB, as painted (its light in it)"""
    return tuple(float(v) for v in srgb_to_lin(_box(box)).mean(0))


def _view(lin):
    """scene linear -> what the screen shows (sRGB 0..1), through the kit's AgX"""
    global _OCIO
    if _OCIO is None:
        import PyOpenColorIO as o
        cfg = o.Config.CreateFromFile(os.path.join(bpy.utils.system_resource('DATAFILES'), 'colormanagement', 'config.ocio'))
        t = o.GroupTransform()
        if LOOK != 'None':
            t.appendTransform(o.LookTransform('scene_linear', 'scene_linear', LOOK))
        t.appendTransform(o.DisplayViewTransform('scene_linear', 'sRGB', VIEW))
        _OCIO = cfg.getProcessor(t).getDefaultCPUProcessor()
    a = np.ascontiguousarray(np.atleast_2d(lin), np.float32).copy()
    _OCIO.applyRGB(a)
    return a


def display_to_scene(srgb):
    """the scene radiance that the screen shows as this sRGB colour (0..1) through AgX: what a light, a lit sign or the
    sky must emit to look as painted"""
    want = np.clip(np.asarray(srgb, float), 0.004, 0.985)
    x = np.log(np.clip(srgb_to_lin(want), 1e-4, None))
    lam, err = 1e-3, None
    f = lambda q: _view(np.exp(q))[0].astype(float)
    cur = f(x)
    for _ in range(40):
        J = np.stack([(f(x + d) - cur) / 0.02 for d in np.eye(3) * 0.02], 1)
        r = want - cur
        step = np.linalg.solve(J.T @ J + lam * np.eye(3), J.T @ r)
        nx = np.clip(x + np.clip(step, -1, 1), math.log(1e-4), math.log(12))
        n = f(nx)
        if ((want - n) ** 2).sum() < (r ** 2).sum():
            x, cur, lam = nx, n, max(lam * 0.4, 1e-6)
        else:
            lam *= 6
        if lam > 1e3:
            break
    return tuple(float(v) for v in np.exp(x))


def display_to_scene_vivid(srgb):
    """the same, when the colour is too pure for any light to give it through AgX (bright cyan, yellow, green): the radiance
    may then have negative parts. vivid_split() gives what a surface can emit, and the rest, which the compositor adds."""
    want = np.clip(np.asarray(srgb, float), 0.004, 0.985)
    x = np.array(display_to_scene(srgb))
    f = lambda q: _view(q)[0].astype(float)
    cur, lam = f(x), 1e-3
    for _ in range(120):
        r = want - cur
        if (r ** 2).sum() < 1e-5:
            break
        e = max(np.abs(x).max() * .01, 1e-3)
        J = np.stack([(f(x + d) - cur) / e for d in np.eye(3) * e], 1)
        st = np.linalg.solve(J.T @ J + lam * np.eye(3), J.T @ r)
        nx = np.clip(x + np.clip(st, -.4, .4), -2.5, 9)
        n = f(nx)
        if ((want - n) ** 2).sum() < (r ** 2).sum():
            x, cur, lam = nx, n, max(lam * .4, 1e-7)
        else:
            lam *= 5
            if lam > 1e4:
                break
    return tuple(float(v) for v in x)


_VIVID = {}


def vivid_split(c, default='#ffd9a0'):
    """a light's colour -> (what it emits, what the compositor adds so that the screen shows that very colour)"""
    c = default if c is None else c
    k = repr(c)
    if k not in _VIVID:
        if isinstance(c, str):
            h = c.lstrip('#')
            q = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
        elif len(c) == 4:
            q = _box(c).mean(0)
        else:
            _VIVID[k] = (tuple(map(float, c)), (0.0, 0.0, 0.0))
            return _VIVID[k]
        v = np.array(display_to_scene_vivid(q))
        _VIVID[k] = (tuple(float(t) for t in np.maximum(v, 0)), tuple(float(t) for t in np.minimum(v, 0)))
    return _VIVID[k]


# what a white (albedo 1) wall sends back to the eye under evening_light(): measured on a grey wall facing the street
WALL_LIGHT = (0.12, 0.135, 0.28)


WALL_LIGHT_LEFT = (0.49, 0.26, 0.34)                                # (the left-hand fronts take the afterglow)


def albedo(box, k=1.0):
    """the surface colour which, under evening_light(), looks as the poster rectangle does (its lighting removed; a box in
    the poster's left third is read as a left-hand front, in the afterglow)"""
    s = np.array(display_to_scene(_box(box).mean(0)))
    e = np.array(WALL_LIGHT_LEFT if (box[0] + box[2]) / 2 < 480 else WALL_LIGHT)
    e = 0.5 * e + 0.5 * e.mean()
    return tuple(float(v) for v in np.clip(s / e * k, 0.012, 0.82))


def glow(box, k=1.0):
    """the emission which looks as the poster rectangle does (lamps, screens, lit windows); give it to emissive()"""
    return tuple(v * k for v in display_to_scene(_box(box).mean(0)))


def hexcol(h):
    h = h.lstrip('#')
    return tuple(float(v) for v in srgb_to_lin([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]))


def colour(c, default='#808080'):
    """any colour the kit accepts -> linear RGB albedo"""
    if c is None:
        c = default
    if isinstance(c, str):
        return hexcol(c)
    if len(c) == 4 and max(c) > 1.5:
        return albedo(c)
    return tuple(float(v) for v in c[:3])


def emit_colour(c, default='#ffd9a0'):
    """a light's colour: a poster box or '#rrggbb' (it will look so on the screen), or a radiance"""
    c = default if c is None else c
    if isinstance(c, str):
        c = c.lstrip('#')
        return display_to_scene([int(c[i:i + 2], 16) / 255 for i in (0, 2, 4)])
    return glow(c) if len(c) == 4 else tuple(map(float, c))


def shade(c, k):
    return tuple(min(0.9, v * k) for v in c)


# =====================================================================================================================
# 3. the evening
# =====================================================================================================================
class Nodes:
    """short hand for shader nodes; sockets and plain values mix freely"""

    def __init__(self, nt):
        self.nt = nt

    def n(self, kind, ins=None, **props):
        q = self.nt.nodes.new(kind)
        for k, v in props.items():
            setattr(q, k, v)
        for k, v in (ins or {}).items():
            self.set(q.inputs[k], v)
        return q

    def set(self, sock, v):
        if v is None:
            return
        if isinstance(v, bpy.types.NodeSocket):
            self.nt.links.new(v, sock)
        elif sock.type == 'RGBA':
            sock.default_value = (*v[:3], 1) if hasattr(v, '__len__') else (v, v, v, 1)
        elif sock.type == 'VECTOR':
            sock.default_value = tuple(v) if hasattr(v, '__len__') else (v, v, v)
        else:
            sock.default_value = v

    def m(self, op, a, b=None, c=None, clamp=False):
        q = self.n('ShaderNodeMath', operation=op, use_clamp=clamp)
        for i, v in enumerate((a, b, c)):
            self.set(q.inputs[i], v)
        return q.outputs[0]

    def v(self, op, a, b=None):
        q = self.n('ShaderNodeVectorMath', operation=op)
        self.set(q.inputs[0], a)
        if op == 'SCALE':
            self.set(q.inputs[3], b)
        else:
            self.set(q.inputs[1], b)
        return q.outputs[1 if op in ('DOT_PRODUCT', 'LENGTH') else 0]

    def step(self, x, a, b, lo=0.0, hi=1.0):
        """smoothstep of x from a (gives lo) to b (gives hi)"""
        q = self.n('ShaderNodeMapRange', interpolation_type='SMOOTHSTEP')
        for i, v in enumerate((x, a, b, lo, hi)):
            self.set(q.inputs[i], v)
        return q.outputs[0]

    def mix(self, f, a, b, mode='MIX'):
        q = self.n('ShaderNodeMix', data_type='RGBA', blend_type=mode)
        self.set(q.inputs[0], f)
        self.set(q.inputs[6], a)
        self.set(q.inputs[7], b)
        return q.outputs[2]

    def noise(self, vec, scale=1.0, detail=3.0, rough=0.55, dist=0.0):
        return self.n('ShaderNodeTexNoise', {'Vector': vec, 'Scale': scale, 'Detail': detail, 'Roughness': rough,
                                             'Distortion': dist}).outputs[0]

    def sep(self, v):
        return self.n('ShaderNodeSeparateXYZ', {0: v}).outputs

    def ramp(self, f, stops):
        q = self.n('ShaderNodeValToRGB', {0: f})
        r = q.color_ramp
        while len(r.elements) < len(stops):
            r.elements.new(0.5)
        for e, (p, c) in zip(r.elements, stops):
            e.position = p
        for e, (p, c) in zip(r.elements, stops):
            e.color = (*c, 1)
        return q.outputs[0]


def _sky_stops():
    """(sin elevation, radiance) read on the poster's open sky, row by row"""
    out = []
    for y in list(range(366, 250, -13)) + list(range(240, 0, -24)) + [6]:
        b = (345, y - 5, 400, y + 5) if y > 235 else (600, y - 5, 780, y + 5)
        t = (CY - y) / F
        out.append((t / math.sqrt(1 + t * t), display_to_scene(np.median(_box(b), 0))))
    return out


def _vivid_out(g, rest, k):
    """writes the part of a pure colour that no light can emit, for the compositor (render layer 'kit_vivid')"""
    if min(rest) > -1e-4:
        return
    o = g.nt.nodes.new('ShaderNodeOutputAOV')
    o.aov_name = 'kit_vivid'
    c = g.n('ShaderNodeCombineXYZ', {0: rest[0], 1: rest[1], 2: rest[2]}).outputs[0]
    g.nt.links.new(g.v('SCALE', c, k), o.inputs[0])


def evening_light(strength=1.0, afterglow=1.0, fill=1.0, haze=0.0, bloom=0.25, stars=True):
    """the painting's dusk: its own sky, read row by row on the poster and put through AgX backwards, so the camera shows
    the painted colours; the same sky lights the scene (coral ahead, blue violet behind), with a low soft afterglow from
    ahead right (it warms the left-hand fronts, the right-hand ones stay in cool shade) and a faint cool fill.
    haze: 0 none, ~0.3 light mist with the distance (a compositor mist, free); bloom: the lamps' halo (0 = none)."""
    sc = bpy.context.scene
    sc.view_settings.view_transform, sc.view_settings.look, sc.view_settings.exposure = VIEW, LOOK, 0.0
    wd = bpy.data.worlds.get('evening') or bpy.data.worlds.new('evening')
    sc.world = wd
    wd.use_nodes = True
    nt = wd.node_tree
    nt.nodes.clear()
    g = Nodes(nt)
    d = g.n('ShaderNodeTexCoord').outputs['Generated']
    x, y, z = g.sep(d)[:3]
    st = _sky_stops()
    top, low = np.array(st[-1][1]), np.array(st[0][1])
    haze_c = np.array(display_to_scene((0.37, 0.25, 0.37)))                 # (the painted town's mist)
    stops = [(0.0, tuple(haze_c)), (0.07, tuple(low * 0.14 + haze_c * 0.82)), (0.14, tuple(low * 0.45 + haze_c * 0.45)), (0.20, tuple(low * 0.84 + haze_c * 0.12))] + st + [
        (0.72, tuple(top * (0.72, 0.72, 0.9))), (1.0, tuple(top * (0.45, 0.5, 0.75)))]
    back = [(0.0, tuple(top * (0.8, 0.75, 0.9))), (0.25, tuple(top * (1.15, 0.9, 1.05))), (0.6, tuple(top * (0.6, 0.65, 0.95))),
            (1.0, tuple(top * (0.45, 0.5, 0.75)))]
    streak = g.noise(g.v('MULTIPLY', d, (1.5, 1.5, 26)), 2.0, 3)
    # the height is read on the painting's plane straight ahead (flat bands, as painted), on a cylinder around it elsewhere
    hyp = g.m('SQRT', g.m('ADD', g.m('MULTIPLY', x, x), g.m('MULTIPLY', y, y)))
    flat = g.step(g.m('DIVIDE', y, g.m('MAXIMUM', hyp, 1e-4)), 0.35, 0.78)
    den = g.m('ADD', g.m('MULTIPLY', y, flat), g.m('MULTIPLY', hyp, g.m('SUBTRACT', 1.0, flat)))
    tt = g.m('DIVIDE', z, g.m('MAXIMUM', den, 1e-4))
    zz = g.m('DIVIDE', tt, g.m('SQRT', g.m('ADD', 1.0, g.m('MULTIPLY', tt, tt))))
    zz = g.m('ADD', zz, g.m('MULTIPLY', g.m('SUBTRACT', streak, 0.5), 0.035))
    ahead = g.step(y, -0.35, 0.55)
    sky = g.mix(ahead, g.ramp(zz, back), g.ramp(zz, stops))
    sky = g.mix(g.step(z, 0.02, -0.40), sky, tuple(top * (0.30, 0.34, 0.5)))
    cam_sky = sky
    if stars:
        vo = g.n('ShaderNodeTexVoronoi', {'Vector': d, 'Scale': 26.0})
        pick = g.m('GREATER_THAN', g.sep(vo.outputs['Color'])[0], 0.90)
        dot = g.m('MULTIPLY', g.step(vo.outputs['Distance'], 0.030, 0.012), pick)
        dot = g.m('MULTIPLY', dot, g.step(z, 0.36, 0.46))
        cam_sky = g.mix(dot, sky, (1.5, 1.2, 1.3))
    b1 = g.n('ShaderNodeBackground', {'Color': cam_sky, 'Strength': 1.0})
    # what lights the scene: the same sky, most of its red taken out (as painted, the shade is navy, not crimson)
    lum = g.v('DOT_PRODUCT', sky, (0.33, 0.45, 0.22))
    soft = g.mix(0.88, sky, g.v('SCALE', (0.44, 0.66, 1.42), lum))
    # (more of it from behind the eye, so what faces the painting's camera reads)
    soft = g.v('SCALE', soft, g.m('SUBTRACT', 2.6, g.m('MULTIPLY', ahead, 1.6)))
    # (mirrored in a puddle or a pane the sky keeps its coral, dimmer: the painted road stays dark)
    lp = g.n('ShaderNodeLightPath')
    gls = lp.outputs['Is Glossy Ray']
    b2 = g.n('ShaderNodeBackground', {'Color': g.mix(gls, soft, g.mix(0.74, sky, g.v('SCALE', (0.62, 0.66, 1.22), lum))), 'Strength': g.m('SUBTRACT', 1.35 * strength, g.m('MULTIPLY', gls, 1.08 * strength))})
    mx = g.n('ShaderNodeMixShader', {0: lp.outputs['Is Camera Ray'], 1: b2.outputs[0], 2: b1.outputs[0]})
    nt.links.new(mx.outputs[0], g.n('ShaderNodeOutputWorld').inputs[0])
    wd.cycles.sampling_method = 'NONE'                                       # (smooth: found by the surfaces' own rays)
    for nm, e, c, ang, to in (('afterglow', 2.4 * afterglow, (1.0, 0.42, 0.34), 14, (-0.62, -1.0, -0.26)),
                              ('cool_fill', 0.60 * fill, (0.36, 0.55, 1.0), 60, (0.45, 0.9, -0.75))):
        old = bpy.data.objects.get(nm)
        if old:
            bpy.data.objects.remove(old)
        ld = bpy.data.lights.new(nm, 'SUN')
        ld.energy, ld.color, ld.angle = e * strength, c, math.radians(ang)
        ob = bpy.data.objects.new(nm, ld)
        ob.rotation_euler = Vector(to).to_track_quat('-Z', 'Y').to_euler()
        ob.location = (0, 0, 30)
        ob.visible_glossy = False                                            # (no disc of light mirrored in the wet ground)
        sc.collection.objects.link(ob)
    _compositor(haze, bloom, tuple(haze_c))
    return wd


def _compositor(haze, bloom, haze_c):
    sc = bpy.context.scene
    ng = bpy.data.node_groups.get('kit_comp')
    if ng:
        bpy.data.node_groups.remove(ng)
    for l in sc.view_layers:
        if 'kit_vivid' not in l.aovs:
            a = l.aovs.add()
            a.name, a.type = 'kit_vivid', 'COLOR'
    ng = bpy.data.node_groups.new('kit_comp', 'CompositorNodeTree')
    ng.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor')
    g = Nodes(ng)
    vl = sc.view_layers[0]
    rl = g.n('CompositorNodeRLayers')
    img = rl.outputs['Image']
    if haze:
        vl.use_pass_mist = True
        sc.world.mist_settings.start, sc.world.mist_settings.depth = 12, 140
        sc.world.mist_settings.falloff = 'LINEAR'
        f = g.m('MULTIPLY', g.m('MULTIPLY', rl.outputs['Mist'], g.m('LESS_THAN', rl.outputs['Mist'], 0.9999)), haze)
        img = g.mix(f, img, haze_c)
    if bloom:
        gl = g.n('CompositorNodeGlare', {'Image': img, 'Type': 'Bloom', 'Threshold': 2.1, 'Smoothness': 0.3,
                                         'Strength': bloom, 'Size': 0.45, 'Maximum': 8.0, 'Clamp': True})
        img = gl.outputs[0]
    img = g.mix(1.0, img, rl.outputs['kit_vivid'], 'ADD')                 # (last: the bloom would cut its negative parts)
    ng.links.new(img, g.n('NodeGroupOutput').inputs[0])
    sc.compositing_node_group = ng


# =====================================================================================================================
# 4. materials
# =====================================================================================================================
_MATS = {}


def _cached(name, key, make):
    k = (name, repr(key))
    m = _MATS.get(k)
    if m is None:
        m = bpy.data.materials.new('kit_' + name)
        m.use_nodes = True
        m.node_tree.nodes.clear()
        make(m, Nodes(m.node_tree))
        _MATS[k] = m
    return m


def _coords(g):
    """the part's own coordinates in metres, X along its grain, shifted at random part by part (attribute kc); a mesh not
    made by the kit falls back on its object coordinates"""
    a = g.n('ShaderNodeAttribute', attribute_name='kc').outputs['Vector']
    has = g.n('ShaderNodeAttribute', attribute_name='kon').outputs['Fac']
    o = g.n('ShaderNodeTexCoord').outputs['Object']
    p = g.mix(has, o, a)
    e = g.n('ShaderNodeAttribute', attribute_name='kedge')
    s = g.sep(e.outputs['Vector'])
    d = g.m('MINIMUM', g.m('MINIMUM', s[0], s[1]), g.m('MINIMUM', s[2], e.outputs['Alpha']))
    d = g.m('ADD', d, g.m('MULTIPLY', g.m('SUBTRACT', 1.0, has), 9.0))
    tone = g.n('ShaderNodeAttribute', attribute_name='ktone').outputs['Fac']
    return p, d, tone, has


def surface(name, col, grain='speckle', scale=1.0, vary=0.35, rough=0.6, rough_var=0.18, metal=0.0, bump=0.25,
            wear=0.5, wear_col=None, wear_width=0.006, wear_metal=0.0, grime=0.6, grime_col=(0.012, 0.010, 0.010),
            streaks=0.35, splash=0.5, tone=0.35, coat=0.0, coat_rough=0.15, spec=0.5, flakes=0.0, sheen=0.0,
            thin=0.0, extra=None, wet=0.0):
    """the kit's one physical surface, which every opaque material below is a setting of.
    grain: 'wood' (fibres along the part), 'brushed', 'speckle', 'blotch', 'spangle' (galvanised), 'weave'; wear: how much
    the edges are rubbed to wear_col; flakes: paint gone in patches; grime: dirt in the corners and creases; streaks: rain
    marks down the walls; splash: dirt near the ground; tone: how much each board / tile differs from its neighbour; wet: rain on what lies
    flat (dark, shiny patches, puddles near 1)."""
    col = tuple(col)
    wear_col = tuple(wear_col) if wear_col else shade(col, 1.9)

    def make(mt, g):
        p, d, tn, has = _coords(g)
        geo = g.n('ShaderNodeNewGeometry')
        wp = geo.outputs['Position']
        s = scale
        big = g.noise(p, 2.3 * s, 3)
        if grain == 'wood':
            warp = g.n('ShaderNodeTexNoise', {'Vector': g.v('MULTIPLY', p, (1.1, 5, 5)), 'Scale': s, 'Detail': 2.0}).outputs[1]
            q = g.v('ADD', g.v('MULTIPLY', p, (1.6, 26, 26)), g.v('SCALE', warp, 5.0))
            fib = g.noise(q, s, 4, 0.6)
            fine = g.noise(g.v('MULTIPLY', p, (9, 330, 330)), s, 2, 0.6)
            f = g.m('ADD', g.m('MULTIPLY', fib, 0.72), g.m('MULTIPLY', fine, 0.28))
            lo, hi = 0.33, 0.67
        elif grain == 'brushed':
            f = g.noise(g.v('MULTIPLY', p, (4, 260, 260)), s, 3, 0.6)
            lo, hi = 0.25, 0.75
        elif grain == 'spangle':
            f = g.sep(g.n('ShaderNodeTexVoronoi', {'Vector': p, 'Scale': 55 * s}).outputs['Color'])[0]
            lo, hi = 0.0, 1.0
        elif grain == 'weave':
            q = g.sep(p)
            wx = g.m('SINE', g.m('MULTIPLY', q[0], 2200 * s))
            wz = g.m('SINE', g.m('MULTIPLY', q[2], 2200 * s))
            f = g.m('ADD', g.m('MULTIPLY', g.m('MULTIPLY', wx, wz), 0.18), g.noise(p, 38 * s, 4, 0.65))
            lo, hi = 0.2, 0.8
        elif grain == 'blotch':
            f = g.m('ADD', g.m('MULTIPLY', g.noise(p, 5 * s, 5, 0.65, 0.6), 0.65), g.m('MULTIPLY', g.noise(p, 90 * s, 3), 0.35))
            lo, hi = 0.32, 0.68
        else:
            f = g.m('ADD', g.m('MULTIPLY', g.noise(p, 14 * s, 5, 0.7), 0.5), g.m('MULTIPLY', g.noise(p, 210 * s, 2, 0.6), 0.5))
            lo, hi = 0.3, 0.7
        t = g.step(f, lo, hi)
        c = g.mix(t, shade(col, 1 - vary), shade(col, 1 + vary * 0.8))
        # each part its own tone, a slow drift over it
        k = g.m('ADD', 1 - tone * 0.5, g.m('MULTIPLY', tn, tone))
        k = g.m('MULTIPLY', k, g.step(big, 0.25, 0.75, 0.84, 1.14))
        c = g.v('SCALE', c, k)
        r = g.m('ADD', rough - rough_var / 2, g.m('MULTIPLY', g.noise(p, 9 * s, 4, 0.65), rough_var))
        r = g.m('ADD', r, g.m('MULTIPLY', g.m('SUBTRACT', t, 0.5), rough_var * 0.5))
        met = metal
        h = f
        if flakes:
            fl = g.noise(g.v('MULTIPLY', p, (1, 5.5, 5.5)) if grain == 'wood' else p, 11 * s, 7, 0.78)
            near = g.step(d, 0.05, 0.0, 0.0, 0.16)
            fl = g.m('ADD', fl, g.m('MULTIPLY', g.m('SUBTRACT', big, 0.5), 0.35))
            lim = 0.74 - 0.22 * flakes
            fm = g.step(g.m('ADD', fl, near), lim, lim + 0.02)
            under = g.mix(t, shade(wear_col, 0.55), wear_col)
            c = g.mix(fm, c, under)
            r = g.m('ADD', r, g.m('MULTIPLY', fm, 0.2))
            h = g.m('SUBTRACT', h, g.m('MULTIPLY', fm, 1.2))
        if wear:
            rag = g.noise(p, 34 * s, 4, 0.7)
            ww = g.m('MULTIPLY', g.step(rag, 0.36, 0.66), wear_width * (0.4 + 1.6 * wear))
            wm = g.m('MULTIPLY', g.step(d, g.m('ADD', ww, 0.0006), g.m('MULTIPLY', ww, 0.35)), min(1.0, 0.35 + wear * 0.6))
            c = g.mix(wm, c, wear_col)
            if wear_metal:
                met = g.m('MAXIMUM', metal, g.m('MULTIPLY', wm, wear_metal))
        dirt = None
        if grime:
            ao = g.n('ShaderNodeAmbientOcclusion', {'Distance': 0.16}, samples=3, only_local=False).outputs['AO']
            br = g.noise(wp, 11, 4, 0.7)
            dirt = g.m('MULTIPLY', g.step(g.m('ADD', ao, g.m('MULTIPLY', g.m('SUBTRACT', br, 0.5), 0.5)), 0.92, 0.30), grime)
        if streaks:
            up = g.m('SUBTRACT', 1.0, g.m('ABSOLUTE', g.sep(geo.outputs['Normal'])[2]))
            sk = g.noise(g.v('MULTIPLY', wp, (13, 13, 0.55)), 1.0, 4, 0.65)
            sk = g.m('MULTIPLY', g.m('MULTIPLY', g.step(sk, 0.50, 0.74), up), streaks * 0.75)
            dirt = sk if dirt is None else g.m('MAXIMUM', dirt, sk)
        if splash:
            z = g.m('ADD', g.sep(wp)[2], g.m('MULTIPLY', g.noise(wp, 9, 4), -0.35))
            sp = g.m('MULTIPLY', g.step(z, 0.42, -0.05), splash)
            dirt = sp if dirt is None else g.m('MAXIMUM', dirt, sp)
        if dirt is not None:
            c = g.mix(dirt, c, g.mix(0.22, grime_col, col))
            r = g.m('ADD', r, g.m('MULTIPLY', dirt, 0.22))
        nrm = film = None
        if wet:
            lies = g.step(g.sep(geo.outputs['Normal'])[2], 0.75, 0.95)
            pw = g.noise(g.v('MULTIPLY', wp, (0.8, 0.45, 1.0)), 1.0, 4, 0.5, 0.4)
            film = g.m('MULTIPLY', lies, g.step(g.m('ADD', pw, g.m('MULTIPLY', g.m('SUBTRACT', t, 0.5), 0.05)), 0.62 - 0.30 * wet, 0.74 - 0.30 * wet))
        if bump:
            nrm = g.n('ShaderNodeBump', {'Strength': min(1.0, bump) if film is None else g.m('MULTIPLY', min(1.0, bump), g.m('SUBTRACT', 1.0, film)), 'Distance': 0.0022 * max(1.0, bump), 'Height': h}).outputs[0]
        if wet:
            c = g.v('SCALE', c, g.m('SUBTRACT', 1.0, g.m('MULTIPLY', film, 0.5)))
            r = g.m('ADD', g.m('MULTIPLY', r, g.m('SUBTRACT', 1.0, film)), g.m('MULTIPLY', film, g.m('ADD', 0.04, g.m('MULTIPLY', t, 0.10))))
            r = g.m('SUBTRACT', r, g.m('MULTIPLY', lies, 0.24 * wet))
        ins = {'Base Color': c, 'Roughness': g.m('ADD', r, 0.0, clamp=True), 'Metallic': met, 'Normal': nrm,
               'Specular IOR Level': spec}
        if coat:
            ins.update({'Coat Weight': coat, 'Coat Roughness': coat_rough})
        if sheen:
            ins.update({'Sheen Weight': sheen, 'Sheen Roughness': 0.5})
        b = g.n('ShaderNodeBsdfPrincipled', ins)
        sh = b.outputs[0]
        if extra:
            extra(g, b, p, d, c)
        if thin:                                                     # light through a cloth or a paper
            tr = g.n('ShaderNodeBsdfTranslucent', {'Color': c})
            sh = g.n('ShaderNodeMixShader', {0: thin, 1: sh, 2: tr.outputs[0]}).outputs[0]
        g.nt.links.new(sh, g.n('ShaderNodeOutputMaterial').inputs[0])
        mt.diffuse_color = (*col, 1)
        mt['kit_colour'], mt['kit_rough'], mt['kit_metal'] = col, float(rough), float(metal)

    return _cached(name, (col, grain, scale, vary, rough, rough_var, metal, bump, wear, wear_col, wear_width, wear_metal, grime,
                          grime_col, streaks, splash, tone, coat, coat_rough, spec, flakes, sheen, thin, bool(extra), wet), make)


def _kw(base, kw):
    base.update(kw)
    return base


def aged_boards(c=None, **kw):
    """weathered bare boards, grey on their edges"""
    c = colour(c, '#5a4030')
    return surface('aged_boards', c, **_kw(dict(grain='wood', vary=0.5, rough=0.72, bump=0.8, wear=0.6, tone=0.6,
                   wear_col=tuple(min(.7, v * 1.3 + 0.05) for v in c)), kw))


def painted_wood(c=None, under=None, **kw):
    """painted wood, the paint rubbed off its edges and flaking to the timber"""
    return surface('painted_wood', colour(c, '#7a3038'), **_kw(dict(grain='wood', vary=0.16, rough=0.55, bump=0.4, wear=0.38,
                   wear_col=colour(under, '#6e6058'), flakes=0.2, tone=0.65, streaks=1.0, splash=0.9), kw))


def varnished_wood(c=None, **kw):
    """a door's varnished timber"""
    return surface('varnished_wood', colour(c, '#6b3a1e'), **_kw(dict(grain='wood', vary=0.45, rough=0.42, bump=0.25, wear=0.35,
                   coat=0.55, coat_rough=0.16, streaks=0.12, tone=0.3), kw))


def plaster(c=None, **kw):
    return surface('plaster', colour(c, '#b9ab98'), **_kw(dict(grain='blotch', vary=0.12, rough=0.88, bump=0.6, wear=0.25, tone=0.1,
                   streaks=0.5, spec=0.3), kw))


def concrete(c=None, **kw):
    return surface('concrete', colour(c, '#77757a'), **_kw(dict(grain='blotch', vary=0.22, rough=0.82, bump=0.8, wear=0.4, tone=0.2,
                   streaks=0.6, wear_width=0.012, spec=0.35), kw))


def stone(c=None, **kw):
    """kerb stones, steps, paving"""
    return surface('stone', colour(c, '#6d6a70'), **_kw(dict(grain='speckle', vary=0.35, rough=0.6, rough_var=0.35, bump=0.7, wear=0.5,
                   tone=0.4, streaks=0, wear_width=0.012), kw))


def painted_metal(c=None, **kw):
    """painted steel, chipped to bare metal on its edges"""
    return surface('painted_metal', colour(c, '#3a4048'), **_kw(dict(grain='blotch', vary=0.10, rough=0.42, bump=0.12, wear=0.45,
                   wear_col=(0.42, 0.40, 0.38), wear_width=0.003, wear_metal=0.9, coat=0.2, tone=0.12), kw))


def bare_metal(c=None, **kw):
    """brushed steel, aluminium; pass a warm colour for brass or copper"""
    return surface('bare_metal', colour(c, '#a5a5a8'), **_kw(dict(grain='brushed', vary=0.12, rough=0.36, metal=1.0, bump=0.15, wear=0.3,
                   tone=0.1, streaks=0.2, splash=0.2), kw))


def galvanised(c=None, **kw):
    """zinc-coated steel with its spangle"""
    return surface('galvanised', colour(c, '#8d949a'), **_kw(dict(grain='spangle', vary=0.10, rough=0.48, metal=0.85, bump=0.0, wear=0.3,
                   tone=0.12, streaks=0.4), kw))


def rusty_metal(c=None, **kw):
    """painted steel going to rust"""
    return surface('rusty_metal', colour(c, '#4a4a50'), **_kw(dict(grain='blotch', vary=0.2, rough=0.6, bump=0.5, wear=0.9, flakes=0.6,
                   wear_col=(0.16, 0.055, 0.022), streaks=0.7), kw))


def kawara(c=None, **kw):
    """smoked clay roof tile: blue black, a silvery sheen"""
    return surface('kawara', colour(c, '#667080'), **_kw(dict(grain='blotch', vary=0.22, rough=0.40, rough_var=0.3, metal=0.45, bump=0.3, wear=0.45,
                   wear_width=0.004, tone=0.24, coat=0.25, coat_rough=0.3, streaks=0.0, splash=0), kw))


def corrugated_metal(c=None, **kw):
    """the paint of a corrugated sheet (the waves: corrugated_sheet())"""
    return surface('corrugated', colour(c, '#59646e'), **_kw(dict(grain='blotch', vary=0.15, rough=0.5, metal=0.35, bump=0.2, wear=0.5,
                   flakes=0.15, wear_col=(0.20, 0.08, 0.04), streaks=0.8), kw))


def fabric(c=None, thin=0.35, **kw):
    """noren, awning, curtain: woven, a little light through it"""
    return surface('fabric', colour(c, '#7a1a22'), **_kw(dict(grain='weave', vary=0.22, rough=0.9, bump=0.5, wear=0.2, tone=0.1, grime=0.35,
                   streaks=0.1, splash=0, sheen=0.25, spec=0.2, thin=thin), kw))


def ceramic(c=None, **kw):
    """glazed: bowls, jars, insulators"""
    return surface('ceramic', colour(c, '#d8d0c4'), **_kw(dict(grain='speckle', vary=0.08, rough=0.2, rough_var=0.12, bump=0.05, wear=0.0,
                   coat=0.8, coat_rough=0.06, grime=0.35, streaks=0, splash=0.1, tone=0.15), kw))


def enamel(c=None, **kw):
    """enamelled steel: lamp shades, old signs; chipped to rust on the rim"""
    return surface('enamel', colour(c, '#2d4a45'), **_kw(dict(grain='speckle', vary=0.05, rough=0.22, bump=0.05, wear=0.5, wear_width=0.003,
                   wear_col=(0.05, 0.02, 0.012), coat=0.8, coat_rough=0.08, streaks=0.3, tone=0.05), kw))


def cardboard(c=None, **kw):
    return surface('cardboard', colour(c, '#a37a52'), **_kw(dict(grain='brushed', vary=0.10, rough=0.9, bump=0.2, wear=0.4, tone=0.25,
                   streaks=0, spec=0.2, thin=0.0), kw))


def plastic(c=None, **kw):
    return surface('plastic', colour(c, '#d6d6d2'), **_kw(dict(grain='speckle', vary=0.05, rough=0.38, bump=0.08, wear=0.2, tone=0.06), kw))


def rubber(c=None, **kw):
    return surface('rubber', colour(c, '#141416'), **_kw(dict(grain='speckle', vary=0.2, rough=0.8, bump=0.2, wear=0.2, streaks=0), kw))


def leaf(c=None, **kw):
    """foliage: each leaf its tone, light through it"""
    return surface('leaf', colour(c, '#3f5a34'), **_kw(dict(grain='speckle', vary=0.2, rough=0.5, bump=0.1, wear=0.0, grime=0, streaks=0,
                   splash=0, tone=0.9, thin=0.35), kw))


def asphalt(c=None, wet=0.6, puddles=0.4, fade=None, **kw):
    """road or paving in place: wet 0 (dry) .. 1; puddles: how much of it stands under water (mirrors);
    fade: (x, y, r0, r1), gone into the haze from r0 to r1 metres round (x, y)"""
    col = colour(c, '#34364a')

    def make(mt, g):
        p = g.n('ShaderNodeNewGeometry').outputs['Position']
        a = g.noise(p, 170, 3, 0.7)
        v = g.n('ShaderNodeTexVoronoi', {'Vector': p, 'Scale': 95.0}).outputs['Distance']
        big = g.noise(p, 1.1, 5, 0.6)
        c1 = g.mix(g.step(a, 0.35, 0.7), shade(col, 0.6), shade(col, 1.45))
        c1 = g.v('SCALE', c1, g.step(big, 0.3, 0.7, 0.75, 1.15))
        pud = g.noise(g.v('MULTIPLY', p, (0.62, 0.26, 1.0)), 1.0, 3, 0.42, 0.5)
        pud = g.m('ADD', pud, g.m('MULTIPLY', g.m('SUBTRACT', a, 0.5), 0.035))
        lim = 0.69 - 0.28 * puddles
        pm = g.m('MULTIPLY', g.step(pud, lim - 0.008, lim + 0.035), 1.0 if wet else 0.0)
        damp = g.step(pud, lim - 0.20, lim + 0.01, wet * 0.45, wet)
        c2 = g.v('SCALE', c1, g.m('SUBTRACT', 1.0, g.m('MULTIPLY', damp, 0.6)))
        r = g.m('SUBTRACT', 0.88, g.m('MULTIPLY', damp, 0.58))
        r = g.m('ADD', r, g.m('MULTIPLY', g.m('SUBTRACT', a, 0.5), 0.25))
        r = g.m('ADD', g.m('MULTIPLY', r, g.m('SUBTRACT', 1.0, pm)), g.m('MULTIPLY', pm, 0.035), clamp=True)
        hh = g.m('ADD', v, g.m('MULTIPLY', a, 0.6))
        st = g.m('MULTIPLY', g.m('SUBTRACT', 1.0, pm), 0.55)
        nr = g.n('ShaderNodeBump', {'Strength': st, 'Distance': 0.004, 'Height': hh}).outputs[0]
        b = g.n('ShaderNodeBsdfPrincipled', {'Base Color': c2, 'Roughness': r, 'Normal': nr,
                                             'Coat Weight': g.m('ADD', pm, g.m('MULTIPLY', damp, 0.55), clamp=True), 'Coat Roughness': g.m('SUBTRACT', 0.18, g.m('MULTIPLY', pm, 0.16))})
        sh = b.outputs[0]
        if fade:
            r_ = g.v('LENGTH', g.v('MULTIPLY', g.v('SUBTRACT', p, (fade[0], fade[1], 0)), (1, 1, 0)))
            sh = g.n('ShaderNodeMixShader', {0: g.step(r_, fade[2], fade[3]), 1: sh, 2: g.n('ShaderNodeBsdfTransparent').outputs[0]}).outputs[0]
        g.nt.links.new(sh, g.n('ShaderNodeOutputMaterial').inputs[0])
        mt.diffuse_color = (*col, 1)
        mt['kit_colour'], mt['kit_rough'], mt['kit_metal'] = col, 0.6, 0.0
    return _cached('asphalt', (col, wet, puddles, fade), make)


def glass(c=None, kind='clear', dirt=0.3):
    """kind 'clear' (one sees through, it mirrors the sky at a slant), 'frosted' (light, no shapes), 'dirty'; dust gathers on
    its edges. Made for thin panes: no caustics, lamps shine through it."""
    col = colour(c, '#e6eef0')
    if kind == 'dirty':
        kind, dirt = 'clear', max(dirt, 1.0)

    def make(mt, g):
        p, d, tn, has = _coords(g)
        ge = g.n('ShaderNodeNewGeometry')
        fr = g.n('ShaderNodeFresnel', {'IOR': 1.5}).outputs[0]
        wob = g.n('ShaderNodeBump', {'Strength': 0.12, 'Distance': 0.01, 'Height': g.noise(p, 3.5, 2)}).outputs[0]
        gl = g.n('ShaderNodeBsdfGlossy', {'Color': (1, 1, 1), 'Roughness': 0.02 if kind == 'clear' else 0.25, 'Normal': wob}).outputs[0]
        if kind == 'clear':
            tr = g.n('ShaderNodeBsdfTransparent', {'Color': col}).outputs[0]
        else:
            t1 = g.n('ShaderNodeBsdfTranslucent', {'Color': col}).outputs[0]
            t2 = g.n('ShaderNodeBsdfTransparent', {'Color': col}).outputs[0]
            tr = g.n('ShaderNodeMixShader', {0: 0.22, 1: t1, 2: t2}).outputs[0]
        sh = g.n('ShaderNodeMixShader', {0: g.m('ADD', g.m('MULTIPLY', fr, 0.55), 0.02, clamp=True), 1: tr, 2: gl}).outputs[0]
        if dirt:
            edge = g.step(g.m('ADD', d, g.m('MULTIPLY', g.noise(p, 16, 4, 0.7), -0.10)), 0.06, -0.05)
            film = g.step(g.noise(p, 5, 5, 0.7), 0.45, 0.85, 0.0, 0.06)
            f = g.m('MULTIPLY', g.m('ADD', g.m('MULTIPLY', edge, 0.5), film), dirt, clamp=True)
            du = g.n('ShaderNodeBsdfDiffuse', {'Color': (0.20, 0.17, 0.15)}).outputs[0]
            sh = g.n('ShaderNodeMixShader', {0: f, 1: sh, 2: du}).outputs[0]
        g.nt.links.new(sh, g.n('ShaderNodeOutputMaterial').inputs[0])
        mt.diffuse_color = (*col, 0.3)
        mt['kit_colour'], mt['kit_rough'], mt['kit_metal'], mt['kit_glass'] = col, 0.1, 0.0, kind
    return _cached('glass', (col, kind, dirt), make)


def tinted_glass(c=None, depth=1.0):
    """blown glass, coloured in its mass: clear in the middle, deeper at its rims, bright small reflections. Bottles, cups"""
    col = colour(c, '#2e5a34')
    lift = tuple(min(.97, v ** .42) for v in col)

    def make(mt, g):
        fc = g.n('ShaderNodeLayerWeight', {'Blend': .5}).outputs['Facing']
        rim = g.step(fc, .25, .98)
        tint = g.mix(g.m('MULTIPLY', rim, .85 * depth), lift, tuple(v ** .9 for v in col))
        tr = g.n('ShaderNodeBsdfTransparent', {'Color': tint}).outputs[0]
        fr = g.n('ShaderNodeFresnel', {'IOR': 1.52}).outputs[0]
        gl = g.n('ShaderNodeBsdfGlossy', {'Color': (1, 1, 1), 'Roughness': .045}).outputs[0]
        body = g.n('ShaderNodeBsdfTranslucent', {'Color': lift}).outputs[0]
        sh = g.n('ShaderNodeMixShader', {0: g.m('ADD', .06, g.m('MULTIPLY', rim, .22 * depth)), 1: tr, 2: body}).outputs[0]
        sh = g.n('ShaderNodeMixShader', {0: g.m('ADD', g.m('MULTIPLY', fr, .95), .03, clamp=True), 1: sh, 2: gl}).outputs[0]
        g.nt.links.new(sh, g.n('ShaderNodeOutputMaterial').inputs[0])
        mt.diffuse_color = (*col, .5)
        mt['kit_colour'], mt['kit_rough'], mt['kit_metal'] = col, .1, 0.0
    return _cached('tinted_glass', (col, depth), make)


def water(c='#0c0a12', cover=1.0, scale=1.0):
    """standing rain on a flat sheet: a dark mirror with a torn edge where the ground shows again. cover: 1 all of it, .3 a
    few puddles"""
    col = colour(c)

    def make(mt, g):
        p = g.n('ShaderNodeNewGeometry').outputs['Position']
        d = _coords(g)[1]
        n = g.noise(g.v('MULTIPLY', p, (.9, .5, 1)), 1.15 * scale, 2, .42, .35)
        n = g.m('ADD', n, g.m('MULTIPLY', g.m('SUBTRACT', g.noise(p, 9, 2, .5), .5), .016))
        n = g.m('SUBTRACT', n, g.step(d, .10, 0.0, 0.0, .5))
        lim = .74 - .52 * cover
        m = g.step(n, lim - .012, lim + .030)
        damp = g.step(n, lim - .13, lim, 0.0, .7)
        fr = g.n('ShaderNodeFresnel', {'IOR': 1.34}).outputs[0]
        gl = g.n('ShaderNodeBsdfGlossy', {'Color': (1, 1, 1), 'Roughness': .012,
                                          'Normal': g.n('ShaderNodeBump', {'Strength': .05, 'Distance': .004, 'Height': g.noise(p, 9, 2)}).outputs[0]}).outputs[0]
        bed = g.n('ShaderNodeMixShader', {0: .55, 1: g.n('ShaderNodeBsdfTransparent', {'Color': (.45, .45, .5)}).outputs[0], 2: g.n('ShaderNodeBsdfDiffuse', {'Color': tuple(v * 2.2 + .01 for v in col)}).outputs[0]}).outputs[0]
        wet = g.n('ShaderNodeMixShader', {0: g.m('ADD', g.m('MULTIPLY', fr, 1.0), .05, clamp=True), 1: bed, 2: gl}).outputs[0]
        dry = g.n('ShaderNodeMixShader', {0: damp, 1: g.n('ShaderNodeBsdfTransparent', {'Color': (1, 1, 1)}).outputs[0], 2: g.n('ShaderNodeBsdfTransparent', {'Color': (.55, .53, .60)}).outputs[0]}).outputs[0]
        g.nt.links.new(g.n('ShaderNodeMixShader', {0: m, 1: dry, 2: wet}).outputs[0], g.n('ShaderNodeOutputMaterial').inputs[0])
        mt.diffuse_color = (*col, .5)
        mt['kit_colour'], mt['kit_rough'], mt['kit_metal'] = col, .03, 0.0
    return _cached('water', (col, cover, scale), make)


def washi(c=None, strength=1.0, ends=(0.07, 0.80), core=0.0):
    """paper lit from behind: its fibres, a hot middle, darker towards the frame. c: a poster box (it will glow as painted)
    or an emission colour; ends: the paper darkens over that many metres to its frame, to that share;
    core: a lantern's hot middle, its sides darker (0..1)"""
    e = emit_colour(c, '#ffb45a')

    def make(mt, g):
        p, d, tn, has = _coords(g)
        fib = g.noise(g.v('MULTIPLY', p, (1, 1, 1)), 60, 5, 0.75, 1.5)
        cloud = g.noise(p, 3.0, 3)
        k = g.m('MULTIPLY', g.step(d, 0.0, ends[0], ends[1], 1.05), g.step(cloud, 0.25, 0.75, 0.78, 1.15))
        k = g.m('MULTIPLY', k, g.step(fib, 0.35, 0.7, 0.88, 1.08))
        k = g.m('MULTIPLY', k, g.m('ADD', 0.24, g.m('MULTIPLY', tn, 0.98)))
        if core:
            fc = g.n('ShaderNodeLayerWeight', {'Blend': 0.5}).outputs['Facing']
            k = g.m('MULTIPLY', k, g.step(fc, 0.75, 0.0, 1 - .62 * core, 1 + .55 * core))
        warm = g.mix(g.step(k, 0.6, 1.1), tuple(v * w for v, w in zip(e, (0.9, 0.66, 0.45))), e)
        b = g.n('ShaderNodeBsdfPrincipled', {'Base Color': tuple(min(0.8, v / max(e) * 0.35) for v in e), 'Roughness': 0.9,
                                             'Emission Color': warm, 'Emission Strength': g.m('MULTIPLY', k, strength)})
        g.nt.links.new(b.outputs[0], g.n('ShaderNodeOutputMaterial').inputs[0])
        mt.diffuse_color = (*[min(1, v) for v in e], 1)
        mt['kit_colour'], mt['kit_rough'], mt['kit_metal'], mt['kit_emit'] = (0.6, 0.5, 0.4), 0.9, 0.0, [v * strength for v in e]
    return _cached('washi', (e, strength, ends, core), make)


def emissive(c=None, strength=1.0, core=0.0):
    """a lit surface. c: a poster box (looks as painted), '#rrggbb' (looks as that colour) or a radiance; core > 0: hotter
    and whiter where it faces the eye (neon tubes)"""
    e, rest = vivid_split(c)

    def make(mt, g):
        cc, st = e, strength
        _vivid_out(g, rest, strength)
        if core:
            face = g.n('ShaderNodeLayerWeight', {'Blend': 0.4}).outputs['Facing']
            k = g.step(face, 0.55, 0.0)
            cc = g.mix(g.m('MULTIPLY', k, min(1.0, core)), e, tuple(v * 0.45 + 0.75 * max(e) for v in e))
            st = g.m('MULTIPLY', strength, g.m('ADD', 0.8, g.m('MULTIPLY', k, core)))
        b = g.n('ShaderNodeBsdfPrincipled', {'Base Color': tuple(min(0.8, v / max(max(e), 1e-3) * 0.6) for v in e), 'Roughness': 0.3,
                                             'Emission Color': cc, 'Emission Strength': st})
        g.nt.links.new(b.outputs[0], g.n('ShaderNodeOutputMaterial').inputs[0])
        mt.diffuse_color = (*[min(1, v) for v in e], 1)
        mt['kit_colour'], mt['kit_rough'], mt['kit_metal'], mt['kit_emit'] = (0.5, 0.5, 0.5), 0.3, 0.0, [v * strength for v in e]
        mt['kit_rest'] = [v * strength for v in rest]
    return _cached('emissive', (e, rest, strength, core), make)


def lightbox(c='#ffe0b0', strength=1.0):
    """an acrylic sign face lit from inside: even, a little hotter over its tubes, darker along the casing"""
    e, rest = vivid_split(c, '#ffe0b0')

    def make(mt, g):
        p, d, tn, has = _coords(g)
        tubes = g.m('ADD', 0.88, g.m('MULTIPLY', g.m('SINE', g.m('MULTIPLY', g.sep(p)[2], 38.0)), 0.12))
        k = g.m('MULTIPLY', g.step(d, -0.02, 0.11, 0.34, 1.0), tubes)
        k = g.m('MULTIPLY', k, g.step(g.noise(p, 6, 4, 0.7), 0.3, 0.75, 1.03, 0.90))
        _vivid_out(g, rest, g.m('MULTIPLY', k, strength))
        b = g.n('ShaderNodeBsdfPrincipled', {'Base Color': tuple(min(0.7, v / max(e) * 0.5) for v in e), 'Roughness': 0.22,
                                             'Emission Color': e, 'Emission Strength': g.m('MULTIPLY', k, strength)})
        g.nt.links.new(b.outputs[0], g.n('ShaderNodeOutputMaterial').inputs[0])
        mt.diffuse_color = (*[min(1, v) for v in e], 1)
        mt['kit_colour'], mt['kit_rough'], mt['kit_metal'], mt['kit_emit'] = (0.5, 0.5, 0.5), 0.25, 0.0, [v * strength for v in e]
    return _cached('lightbox', (e, rest, strength), make)


def neon(c='#ff6a3c', strength=1.15):
    """a lit neon tube: saturated glass, a hotter core"""
    return emissive(c, strength, core=0.2)


# =====================================================================================================================
# 5. the builder: every solid of the kit goes through it
# =====================================================================================================================
def rng(seed):
    return random.Random(repr(seed))


def turn(face):
    """'-Y', '-X', '+X', '+Y' or degrees -> the rotation about Z that turns a generator's front there"""
    return math.radians({'-Y': 0, '-X': -90, '+X': 90, '+Y': 180}.get(face, face) if isinstance(face, str) else face)


def xform(at=(0, 0, 0), rx=0.0, ry=0.0, rz=0.0, scale=1.0):
    """a placing matrix, degrees"""
    s = scale if hasattr(scale, '__len__') else (scale,) * 3
    return (Matrix.Translation(at) @ Matrix.Rotation(math.radians(rz), 4, 'Z') @ Matrix.Rotation(math.radians(ry), 4, 'Y')
            @ Matrix.Rotation(math.radians(rx), 4, 'X') @ Matrix.Diagonal((*s, 1)))


def _box_template():
    vs, idx = [], {}
    for a in range(3):
        for s in (-1, 1):
            o = [i for i in range(3) if i != a]
            for p in (-1, 1):
                for q in (-1, 1):
                    c = [0, 0, 0]
                    c[a], c[o[0]], c[o[1]] = s, p, q
                    idx[(a, tuple(c))] = len(vs)
                    vs.append((a, tuple(c)))
    corner = np.array([v[1] for v in vs], float)
    axis = np.array([v[0] for v in vs])
    faces, main = [], []
    pos = lambda i: corner[i] * np.where(np.arange(3) == axis[i], 1.0, 0.8)

    def add(f, is_main):
        c = np.mean([pos(i) for i in f], 0)
        n = np.cross(pos(f[1]) - pos(f[0]), pos(f[2]) - pos(f[0]))
        faces.append(f if n @ c > 0 else f[::-1])
        main.append(is_main)
    for a in range(3):
        o = [i for i in range(3) if i != a]
        for s in (-1, 1):
            f = []
            for p, q in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                c = [0, 0, 0]
                c[a], c[o[0]], c[o[1]] = s, p, q
                f.append(idx[(a, tuple(c))])
            add(f, True)
    for a, b in ((0, 1), (0, 2), (1, 2)):
        e = 3 - a - b
        for s in (-1, 1):
            for t in (-1, 1):
                c0, c1 = [0] * 3, [0] * 3
                c0[a] = c1[a] = s
                c0[b] = c1[b] = t
                c0[e], c1[e] = -1, 1
                add([idx[(a, tuple(c0))], idx[(a, tuple(c1))], idx[(b, tuple(c1))], idx[(b, tuple(c0))]], False)
    for c in [(x, y, z) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)]:
        add([idx[(0, c)], idx[(1, c)], idx[(2, c)]], False)
    return corner, axis, faces, main


_BOX = _box_template()
FAR = 9.0


class Build:
    """gathers solids, then done() makes one object of them. All in the generator's frame (front towards -Y).
    Every solid takes mat (a material) and m (a Matrix, optional) and gets: rounded normals on its bevels, its own grain
    direction and shift, its own tone, and the distance to its edges (which the materials wear and dirty)."""

    def __init__(self, name='part', seed=0):
        self.name, self.r = name, rng((name, seed))
        self.V, self.Fc, self.N, self.K, self.T, self.E, self.MI, self.mats, self.S = [], [], [], [], [], [], [], [], []
        self.S2, self._isbox = [], False
        self.flat = False                                                # (True: what is added is a detail laid on a surface; baked, it goes into the picture)
        self.nv, self.lights = 0, []
        self.M = Matrix()

    # ---- the lowest level
    def add(self, v, faces, mat, n=None, kc=None, edge=None, smooth=False, m=None, tone=None):
        """v (k, 3); n: loop normals (else flat, or smooth averaged); kc: grain coordinates per vertex; edge: per loop (4)"""
        v = np.asarray(v, float).reshape(-1, 3)
        fl = np.concatenate([np.asarray(f, int) for f in faces])
        if kc is None:
            kc = v
        kc = np.asarray(kc, float) + np.array([self.r.uniform(-40, 40) for _ in range(3)])
        M = np.array(self.M @ m if m is not None else self.M)
        v = v @ M[:3, :3].T + M[:3, 3]
        if n is None:
            fn = []
            for f in faces:
                p = v[list(f)]
                q = np.roll(p, -1, 0)
                fn.append(np.cross(p, q).sum(0))
            cnt = [len(f) for f in faces]
            ln = np.repeat(np.array(fn), cnt, 0)
            if smooth:
                acc = np.zeros_like(v)
                np.add.at(acc, fl, ln)
                ln = acc[fl]
        else:
            ln = np.asarray(n, float) @ np.linalg.inv(M[:3, :3])
        ln = ln / np.maximum(np.linalg.norm(ln, axis=1, keepdims=True), 1e-12)
        if mat not in self.mats:
            self.mats.append(mat)
        flip = np.linalg.det(M[:3, :3]) < 0
        if edge is None:
            edge = np.full((len(fl), 4), FAR)
        if flip:
            order, o = [], 0
            for f in faces:
                order += list(range(o + len(f) - 1, o - 1, -1))
                o += len(f)
            fl, edge = fl[order], np.asarray(edge)[order]
            ln = ln[order] * (1 if n is not None else -1)
        self.V.append(v)
        self.Fc.append((fl + self.nv, np.array([len(f) for f in faces])))
        self.N.append(ln)
        self.K.append(kc)
        self.T.append(np.full(len(v), self.r.random() if tone is None else tone))
        self.S.append(np.full(len(v), float(self.flat)))
        self.S2.append(np.full(len(v), float(self._isbox)))
        self.E.append(np.asarray(edge, float))
        self.MI.append(np.full(len(faces), self.mats.index(mat)))
        self.nv += len(v)

    def box(self, x0, x1, y0, y1, z0, z1, mat, bevel=0.004, jit=0.0, along=None, m=None, tone=None):
        """a bevelled box; jit: its 8 corners off by up to that much (hand-made); along: the grain's axis 0/1/2 (longest)"""
        lo, hi = np.minimum((x0, y0, z0), (x1, y1, z1)).astype(float), np.maximum((x0, y0, z0), (x1, y1, z1)).astype(float)
        h, c = (hi - lo) / 2, (hi + lo) / 2
        b = min(bevel, h.min() * 0.6)
        corner, axis, faces, main = _BOX
        isn = axis[:, None] == np.arange(3)
        p = corner * np.where(isn, h, h - b)
        a = int(np.argmax(h)) if along is None else along
        o = [i for i in range(3) if i != a]
        if a == 2:
            o = [0, 1]
        kc = np.stack([p[:, a], p[:, o[0]], p[:, o[1]]], 1)
        nr = np.where(isn, corner, 0.0)
        edge = []
        for f, mn in zip(faces, main):
            if mn:
                fa = axis[f[0]]
                u, w = [i for i in range(3) if i != fa]
                q = p[f]
                U, WW = h[u] - b, h[w] - b
                edge.append(np.stack([q[:, u] + U, U - q[:, u], q[:, w] + WW, WW - q[:, w]], 1))
            else:
                edge.append(np.zeros((len(f), 4)))
        if jit:
            d = {s: np.array([self.r.uniform(-jit, jit) for _ in range(3)]) for s in {tuple(k) for k in corner}}
            p = p + np.array([d[tuple(k)] for k in corner])
        self._isbox = True
        self.add(p + c, faces, mat, nr[np.concatenate(faces)], kc, np.concatenate(edge), m=m, tone=tone)
        self._isbox = False

    def lathe(self, prof, mat, seg=20, axis='Z', m=None, sharp=35, arc=(0, 360), tone=None, rib=None):
        """turned solid: prof [(radius, height), ...] from bottom to top (r = 0 closes it). axis: 'X' 'Y' or 'Z'.
        rib: f(angle rad, height) -> radius factor (lobes, dents)"""
        prof = [(float(a), float(b)) for a, b in prof]
        prof = [q for i, q in enumerate(prof) if i == 0 or math.dist(q, prof[i - 1]) > 1e-6]
        full = arc[1] - arc[0] >= 360
        th = np.radians(np.linspace(arc[0], arc[1], seg + 1))
        cs, sn = np.cos(th), np.sin(th)
        ns = []
        for (r0, z0), (r1, z1) in zip(prof, prof[1:]):
            q = np.array([z1 - z0, -(r1 - r0)])
            ns.append(q / np.linalg.norm(q))
        k = len(ns)
        soft = [i > 0 and i < k and ns[i - 1] @ ns[i] > math.cos(math.radians(sharp)) for i in range(k + 1)]
        ln = [math.dist(prof[i], prof[i + 1]) for i in range(k)]
        s = np.concatenate([[0], np.cumsum(ln)])
        hard = [s[i] for i in range(k + 1) if not soft[i]]
        rm = max(p[0] for p in prof)
        for i in range(k):
            (r0, z0), (r1, z1) = prof[i], prof[i + 1]
            n0 = ns[i] + ns[i - 1] if soft[i] else ns[i]
            n1 = ns[i] + ns[i + 1] if soft[i + 1] else ns[i]
            v, nn, kc = [], [], []
            for r, z, q in ((r0, z0, n0), (r1, z1, n1)):
                q = q / np.linalg.norm(q)
                f = np.array([rib(t, z) for t in th]) if rib else 1.0
                v.append(np.stack([r * f * cs, r * f * sn, np.full(seg + 1, z)], 1))
                nn.append(np.stack([q[0] * cs, q[0] * sn, np.full(seg + 1, q[1])], 1))
                kc.append(np.stack([np.full(seg + 1, z + r), th * rm, np.full(seg + 1, r)], 1))
            v, nn, kc = np.concatenate(v), np.concatenate(nn), np.concatenate(kc)
            faces, ed = [], []
            tiny = ln[i] < 0.0045 and (not soft[i] or not soft[i + 1]) and rm > 0.012
            d0 = 0 if tiny else min([abs(s[i] - q) for q in hard if q <= s[i]] or [FAR])
            d1 = 0 if tiny else min([abs(s[i + 1] - q) for q in hard if q >= s[i + 1]] or [FAR])
            for j in range(seg):
                a, b, c, d = j, j + 1, seg + 2 + j, seg + 1 + j
                f = [a, b, c, d] if r0 > 0 and r1 > 0 else ([a, c, d] if r0 == 0 else [a, b, d])
                faces.append(f)
                ed += [((d0, d1 + ln[i], FAR, FAR) if q <= seg else (d0 + ln[i], d1, FAR, FAR)) if not tiny else (0,) * 4 for q in f]
            P = {'Z': Matrix(), 'X': Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1))),
                 'Y': Matrix(((0, 1, 0, 0), (0, 0, 1, 0), (1, 0, 0, 0), (0, 0, 0, 1)))}[axis]
            if i == 0:
                shift, tn = [self.r.uniform(-40, 40) for _ in range(3)], self.r.random() if tone is None else tone
            st = self.r.getstate()
            self.add(v, faces, mat, nn[np.concatenate(faces)], kc, ed, m=(m @ P if m is not None else P), tone=tn)
            self.K[-1] += np.array(shift) - (self.K[-1][0] - kc[0])
            self.r.setstate(st)
        return full

    def cyl(self, c, r, h, mat, r1=None, seg=20, axis='Z', bevel=0.003, m=None, tone=None):
        """a cylinder (or cone) from the point c, h long along the axis"""
        r1 = r if r1 is None else r1
        b = min(bevel, h * 0.4, r * 0.5, max(r1, 1e-3) * 0.5)
        T = Matrix.Translation(c)
        self.lathe([(0, 0), (r - b, 0), (r, b), (r1, h - b), (max(r1 - b, 0), h), (0, h)], mat, seg, axis,
                   (m @ T) if m is not None else T, tone=tone)

    def tube(self, pts, r, mat, seg=10, closed=False, caps=True, m=None, tone=None):
        """a round tube along points; r a number or one per point"""
        P = [Vector(p) for p in pts]
        n = len(P)
        R = [r] * n if not hasattr(r, '__len__') else list(r)
        tg = []
        for i in range(n):
            a = P[(i - 1) % n] if (closed or i) else P[0]
            b = P[(i + 1) % n] if (closed or i < n - 1) else P[-1]
            t = b - a
            tg.append(t.normalized() if t.length > 1e-9 else Vector((0, 0, 1)))
        u = tg[0].orthogonal().normalized()
        v, nr, kc, s = [], [], [], 0.0
        cs = [(math.cos(2 * math.pi * j / seg), math.sin(2 * math.pi * j / seg)) for j in range(seg)]
        for i in range(n):
            u = (u - tg[i] * u.dot(tg[i])).normalized()
            w = tg[i].cross(u)
            s += (P[i] - P[i - 1]).length if i else 0
            for j, (c, q) in enumerate(cs):
                d = u * c + w * q
                nr.append(d)
                v.append(P[i] + d * R[i])
                kc.append((s, R[i] * c, R[i] * q))
        faces = []
        for i in range(n if closed else n - 1):
            k = (i + 1) % n
            for j in range(seg):
                l = (j + 1) % seg
                faces.append([i * seg + j, i * seg + l, k * seg + l, k * seg + j])
        nl = [nr[q] for f in faces for q in f]
        if caps and not closed:
            faces += [list(range(seg))[::-1], [(n - 1) * seg + j for j in range(seg)]]
            nl += [-tg[0]] * seg + [tg[-1]] * seg
        self.add([tuple(q) for q in v], faces, mat, [tuple(q) for q in nl], kc, m=m, tone=tone)

    def sheet(self, fn, nu, nv, mat, thick=0.0, m=None, tone=None, edge=True, whole=False):
        """a surface fn(u, v) -> (x, y, z), u and v numpy arrays in 0..1 (cloth, tiles, leaves); thick: a solid sheet;
        whole: a cloth with lettering, which bake_glb keeps as it hangs (its front; it is dyed through)"""
        U, Vv = np.meshgrid(np.linspace(0, 1, nu + 1), np.linspace(0, 1, nv + 1), indexing='ij')
        x, y, z = (np.broadcast_to(np.asarray(q, float), U.shape) for q in fn(U, Vv))
        P = np.stack([x, y, z], -1)
        du, dv = np.gradient(P, axis=0), np.gradient(P, axis=1)
        n = np.cross(du, dv)
        n /= np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-12)
        lu, lv = np.linalg.norm(du, axis=-1).mean() * nu, np.linalg.norm(dv, axis=-1).mean() * nv
        kc = np.stack([U * lu, np.zeros_like(U), Vv * lv], -1).reshape(-1, 3)
        ed = np.stack([U * lu, (1 - U) * lu, Vv * lv, (1 - Vv) * lv], -1).reshape(-1, 4)
        i = lambda a, b: a * (nv + 1) + b
        quads = [[i(a, b), i(a + 1, b), i(a + 1, b + 1), i(a, b + 1)] for a in range(nu) for b in range(nv)]
        P, n = P.reshape(-1, 3), n.reshape(-1, 3)
        if not thick:
            fl = np.concatenate(quads)
            self.add(P, quads, mat, n[fl], kc, ed[fl] if edge else None, m=m, tone=tone)
            return
        k = len(P)
        rim = [i(a, 0) for a in range(nu)] + [i(nu, b) for b in range(nv)] + [i(a, nv) for a in range(nu, 0, -1)] + [i(0, b) for b in range(nv, 0, -1)]
        VV = np.concatenate([P + n * thick / 2, P - n * thick / 2])
        fs = quads + [[q + k for q in f][::-1] for f in quads]
        fl = np.concatenate(fs)
        nn = np.concatenate([n, -n])[fl]
        ee = np.concatenate([ed, ed])[fl]
        side = [[a, a + k, b + k, b] for a, b in zip(rim, rim[1:] + rim[:1])]
        sn = []
        for f in side:
            q = VV[f]
            w = np.cross(q[1] - q[0], q[3] - q[0])
            sn += [w] * 4
        fs = fs + side
        self.add(VV, fs, mat, np.concatenate([nn, np.array(sn)]), np.concatenate([kc, kc + (0, .01, 0)]),
                 np.concatenate([ee, np.zeros((len(sn), 4))]) if edge else None, m=m, tone=tone)
        if whole:
            self.S[-1] = np.concatenate([np.full(k, 3.0), np.ones(k)])

    def prism(self, poly, depth, mat, bevel=0.003, m=None, tone=None):
        """a flat outline [(x, z), ...] in the front plane, from y = 0 back to y = -depth (towards the eye), its front bevelled"""
        poly = [(float(a), float(b)) for a, b in poly]
        area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(poly, poly[1:] + poly[:1]))
        if area < 0:
            poly = poly[::-1]
        n = len(poly)
        P = np.array(poly)
        inn = []
        for i in range(n):
            a, b, c = P[i - 1], P[i], P[(i + 1) % n]
            d1, d2 = (b - a) / max(np.linalg.norm(b - a), 1e-9), (c - b) / max(np.linalg.norm(c - b), 1e-9)
            q = np.array([-d1[1] - d2[1], d1[0] + d2[0]])
            q = q / max(np.linalg.norm(q), 1e-9)
            inn.append(b + q * bevel * min(2.0, 1 / max(0.3, abs(q @ np.array([-d1[1], d1[0]])))))
        inn = np.array(inn)
        y = lambda A, h: np.stack([A[:, 0], np.full(n, h), A[:, 1]], 1)
        v = np.concatenate([y(inn, -depth), y(P, -depth + bevel), y(P, 0.0)])
        fs = [list(range(n)), [2 * n + i for i in range(n)][::-1]]
        ed = [(FAR,) * 4] * (2 * n)
        for i in range(n):
            j = (i + 1) % n
            fs += [[i, n + i, n + j, j], [n + i, 2 * n + i, 2 * n + j, n + j]]
            ed += [(0,) * 4] * 4 + [(0, FAR, FAR, FAR), (depth, FAR, FAR, FAR), (depth, FAR, FAR, FAR), (0, FAR, FAR, FAR)]
        self.add(v, fs, mat, edge=np.array(ed, float), m=m, tone=tone)

    def text(self, body, height, mat, at=(0, 0, 0), depth=0.012, bevel=0.002, bold=0.0, font=None, length=None, vertical=False,
             warp=None, m=None, spacing=1.0):
        """raised lettering, centred on `at`, facing -Y, its back on y = at.y. height: of a full kana / capital square;
        length: squeezed or stretched to that run; bold: extra weight in metres; vertical: one sign under the other;
        warp: f(verts (k, 3)) -> verts, to lay it on a cloth or a drum (the letters are then cut fine)"""
        v, f = _text_mesh(body, height, depth, bevel, bold, font, length, vertical, spacing, bool(warp))
        if not len(v):
            return
        if warp:
            v = np.asarray(warp(v), float)
        T = Matrix.Translation(at)
        was, self.flat = self.flat, 2.0 if depth <= .004 else self.flat
        self.add(v, f, mat, m=(m @ T) if m is not None else T)
        self.flat = was

    def light(self, at, watts, col=(1.0, 0.62, 0.30), size=0.04, kind='POINT', to=None, spread=None):
        """a real lamp, child of the object"""
        self.lights.append(((self.M @ Vector(at)), watts, col, size, kind, None if to is None else self.M.to_3x3() @ Vector(to), spread))

    # ---- the object
    def done(self, at=(0, 0, 0), face='-Y', coll=None, tilt=(0, 0)):
        """one object, put at `at`, its front turned to `face`; tilt: (rx, ry) degrees, for what leans"""
        me = bpy.data.meshes.new(self.name)
        V = np.concatenate(self.V)
        fl = np.concatenate([a for a, b in self.Fc])
        cn = np.concatenate([b for a, b in self.Fc])
        me.vertices.add(len(V))
        me.vertices.foreach_set('co', V.astype(np.float32).ravel())
        me.loops.add(len(fl))
        me.loops.foreach_set('vertex_index', fl.astype(np.int32))
        me.polygons.add(len(cn))
        me.polygons.foreach_set('loop_start', np.concatenate([[0], np.cumsum(cn)[:-1]]).astype(np.int32))
        me.polygons.foreach_set('material_index', np.concatenate(self.MI).astype(np.int32))
        me.polygons.foreach_set('use_smooth', np.ones(len(cn), bool))
        for mt in self.mats:
            me.materials.append(mt)
        for nm, ty, dom, data, field in (('kc', 'FLOAT_VECTOR', 'POINT', np.concatenate(self.K), 'vector'),
                                         ('ktone', 'FLOAT', 'POINT', np.concatenate(self.T), 'value'),
                                         ('kon', 'FLOAT', 'POINT', np.ones(len(V)), 'value'),
                                         ('kflat', 'FLOAT', 'POINT', np.concatenate(self.S), 'value'),
                                         ('kbox', 'FLOAT', 'POINT', np.concatenate(self.S2), 'value'),
                                         ('kedge', 'FLOAT_COLOR', 'CORNER', np.concatenate(self.E), 'color')):
            me.attributes.new(nm, ty, dom).data.foreach_set(field, np.asarray(data, np.float32).ravel())
        me.update(calc_edges=True)
        me.normals_split_custom_set(np.concatenate(self.N).astype(np.float32).tolist())
        ob = bpy.data.objects.new(self.name, me)
        coll = coll or bpy.context.scene.collection
        coll.objects.link(ob)
        ob.matrix_world = Matrix.Translation(at) @ Matrix.Rotation(turn(face), 4, 'Z') @ xform(rx=tilt[0], ry=tilt[1])
        for i, (p, w, c, s, k, to, sp) in enumerate(self.lights):
            ld = bpy.data.lights.new(self.name + '_lamp', k)
            ld.energy, ld.color = w, c
            if k == 'AREA':
                ld.size = s if not hasattr(s, '__len__') else s[0]
                if hasattr(s, '__len__'):
                    ld.shape, ld.size_y = 'RECTANGLE', s[1]
                if sp:
                    ld.spread = math.radians(sp)
            else:
                ld.shadow_soft_size = s
                if k == 'SPOT' and sp:
                    ld.spot_size, ld.spot_blend = math.radians(sp), 0.8
            lo = bpy.data.objects.new(self.name + '_lamp', ld)
            coll.objects.link(lo)
            lo.parent = ob
            if k == 'AREA':                                          # (only its light: the lit thing itself is what is seen)
                lo.visible_camera = lo.visible_glossy = False
            lo.location = p
            if to is not None:
                lo.rotation_euler = to.to_track_quat('-Z', 'Y').to_euler()
        return ob


def smooth_path(pts, n=8, closed=False):
    """a Catmull-Rom curve through the points, n steps a span"""
    P = [Vector(p) for p in pts]
    out, k = [], len(P)
    for i in range(k if closed else k - 1):
        g = lambda j: P[j % k] if closed else P[max(0, min(k - 1, j))]
        a, b, c, d = g(i - 1), g(i), g(i + 1), g(i + 2)
        for t in (q / n for q in range(n)):
            out.append(0.5 * ((2 * b) + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return out if closed else out + [P[-1]]


def bend_path(pts, r=0.05, n=6):
    """straight runs with round elbows of radius r: pipes"""
    P = [Vector(p) for p in pts]
    out = [P[0]]
    for a, b, c in zip(P, P[1:], P[2:]):
        d1, d2 = (a - b), (c - b)
        q = min(r, d1.length * 0.49, d2.length * 0.49)
        s, e = b + d1.normalized() * q, b + d2.normalized() * q
        out += [s * (1 - t) ** 2 + b * 2 * t * (1 - t) + e * t * t for t in (i / n for i in range(n + 1))]
    return out + [P[-1]]


# ---- lettering
def fonts():
    """name -> path: Blender's own (NotoSansCJK has every kana and kanji) and the site's (assets/fonts, latin only)"""
    d = os.path.join(bpy.utils.system_resource('DATAFILES'), 'fonts')
    out = {'cjk': os.path.join(d, 'Noto Sans CJK Regular.woff2'), 'inter': os.path.join(d, 'Inter.woff2'),
           'mono': os.path.join(d, 'DejaVuSansMono.woff2')}
    fd = os.path.join(ASSETS, 'fonts')
    for f in sorted(os.listdir(fd)):
        if f.endswith('-latin.woff2'):
            out[f[:-12]] = os.path.join(fd, f)
    return out


_TEXT = {}


def _font_scale(font):
    """Blender's size -> the real height of a full kanji (or, in a latin font, of a capital)"""
    k = ('scale', font.filepath)
    if k not in _TEXT:
        cu = bpy.data.curves.new('kit_ref', 'FONT')
        cu.font, cu.size, cu.body = font, 1.0, '国' if 'CJK' in font.filepath else 'H'
        ob = bpy.data.objects.new('kit_ref', cu)
        bpy.context.scene.collection.objects.link(ob)
        bpy.context.view_layer.update()
        _TEXT[k] = 1.0 / max(ob.dimensions.y, 1e-3)
        bpy.data.objects.remove(ob)
        bpy.data.curves.remove(cu)
    return _TEXT[k]


# ---- the painting's own letters
# key -> where they are painted (a poster box), the plane they are on ('X', x), ('Y', depth) or ('Z', height), the colours of
# the ink and of what is round it, and, where the box holds something else, the polygon that holds them. glyphs: signs painted
# with too few pixels to be traced (8 to 15 across): the same sign of the kit's font, set in the exact place and size of each
POSTER_LETTERS = {
    # 一楽ラーメン, the neon
    'ichiraku': dict(box=(1142, 338, 1250, 412), plane=('X', 4.55), ink=('#ff7a45', '#ffb488', '#f05a30'),
                     paper=('#0a0a10', '#6a1c10', '#1a1014', '#2a3448', '#8a2c16')),
    # 一 楽, its noren
    'ichiraku_noren': dict(box=(1175, 546, 1222, 565), plane=('X', 4.62), glyphs=(('一', (1177, 557.8, 1191.8, 559.8)), ('楽', (1205.2, 548.3, 1220, 563)))),
    # だがし
    'dagashi': dict(box=(158, 498, 219, 530), plane=('X', -5.45), ink=('#592210', '#6b1c10'),
                    paper=('#cc815d', '#e89c74', '#f9ac7e', '#fdb190'), soft=.55, cut=.50),
    # 空手道場
    'karate': dict(box=(2, 493, 76, 520), plane=('X', -5.45), bold=.006, glyphs=(('空', (4, 495.6, 17.1, 509.4)), ('手', (25.3, 500.3, 37.7, 511.5)),
                                                                                   ('道', (44.3, 502.8, 57, 514.9)), ('場', (63.4, 505.6, 74.8, 517.6)))),
    # 心源流, its board
    'shingenryu': dict(box=(83, 488, 97, 594), plane=('X', -5.45), glyphs=(('心', (85, 490, 95.5, 521)), ('源', (85, 526, 95.5, 555.7)), ('流', (85, 560.7, 95.5, 591.4)))),
    # おでん, its light box
    'oden': dict(box=(478, 488, 505, 531), plane=('X', -5.0), ink=('#6b1319', '#4e1d31', '#5a1822'),
                 paper=('#bf3c36', '#b24040', '#cc3b2e', '#d8442e'), soft=.5, cut=.50, clip=((479.5, 491), (504, 502), (504, 528), (479.5, 519)), speck=.01),
    # GAME
    'game': dict(box=(1357, 368, 1443, 420), plane=('X', 4.62), ink=('#ffe030', '#ffffe8', '#ffc020', '#f8d820', '#e8b818'),
                 paper=('#3a1a78', '#4a2a8a', '#18a8e0', '#c04818', '#8a3020', '#2a1458'), cut=.50,
                 clip=((1355, 388), (1444, 362), (1444, 397), (1355, 416.5))),
    # ゲームセンター
    'game_center': dict(box=(1357, 405, 1413, 430), plane=('X', 4.62), ink=('#d4ffff', '#ffffff', '#b8f8fc'),
                        paper=('#18c0e0', '#39bad4', '#30a8e0', '#3c659f', '#3a1a78'), soft=.46, speck=.01,
                        clip=((1358, 417.5), (1411, 406), (1411, 414), (1358, 428))),
    # 止まれ, on the road, one sign under the other
    'tomare': dict(box=(624, 682, 772, 786), plane=('Z', 0.0), ink=('#53567e', '#5e6791', '#6a72a4', '#6a5c88', '#645780', '#4e4766', '#463d58'),
                   paper=('#1b1729', '#221e33', '#2b263a', '#33222c', '#4a2c34', '#37304a', '#3c2840'), soft=.7, cut=.45, speck=.012,
                   clip=((640, 682.6), (752, 682.6), (772, 760), (772, 786), (624, 786), (624, 760))),
}


def _plane_of(px, py, plane):
    k, v = plane
    return on_x(px, py, v) if k == 'X' else on_depth(px, py, v) if k == 'Y' else on_ground(px, py, v)


def _letters(key):
    """the painted letters of a POSTER_LETTERS entry as a fine mask seen square on: (im[x, z], metres a cell, its corner),
    x to the reader's right, z up, about 0. Each poster pixel's share of ink is read from its colour, laid on the letters'
    plane by the painting's camera and smoothed by half a painted pixel: the pixels' steps go, the hand stays."""
    k = ('letters', key)
    if k in _TEXT:
        return _TEXT[k]
    q = POSTER_LETTERS[key]
    x0, y0, x1, y1 = q['box']
    hx = lambda c: np.array([int(c[i:i + 2], 16) / 255 for i in (1, 3, 5)])
    a = poster()
    if q.get('glyphs'):
        ink = paper = np.zeros((1, 3))
    elif q.get('ink') is None:                                             # (two families of colours; the rarer is the ink)
        t = _box(q['box'])
        c = np.stack([t[t.sum(1).argmin()], t[t.sum(1).argmax()]])
        for _ in range(12):
            l = ((t[:, None] - c) ** 2).sum(2).argmin(1)
            c = np.stack([t[l == i].mean(0) if (l == i).any() else c[i] for i in (0, 1)])
        i = int((l == 1).mean() < .5)
        ink, paper = c[i:i + 1], c[1 - i:2 - i]
    else:
        ink, paper = np.stack([hx(c) for c in q['ink']]), np.stack([hx(c) for c in q['paper']])
    M = 5
    Y, X = np.mgrid[y0 - M:y1 + M, x0 - M:x1 + M]
    pix = a[np.clip(Y, 0, H - 1), np.clip(X, 0, W - 1)]
    d = lambda C: np.sqrt(((pix[:, :, None] - C) ** 2).sum(3).min(2))
    i_, p_ = d(ink), d(paper)
    al = np.clip((p_ / np.maximum(i_ + p_, 1e-6) - .5) * q.get('gain', 1.5) + .5, 0, 1)
    if q.get('clip'):
        C, ins = np.array(q['clip'], float), np.zeros(al.shape, bool)
        px_, py_ = X + .5, Y + .5
        for (ax, ay), (bx, by) in zip(C, np.roll(C, -1, 0)):
            ins ^= ((ay > py_) != (by > py_)) & (px_ < (bx - ax) * (py_ - ay) / ((by - ay) or 1e-9) + ax)
        al = al * ins
    # the letters' own frame: u to the reader's right, v up (away from us on the road)
    pl = q['plane']
    P = np.array([tuple(_plane_of(px, py, pl)) for px in (x0, x1) for py in (y0, y1)])
    if pl[0] == 'X':
        U, V, sg = P[:, 1], P[:, 2], -1 if pl[1] > 0 else 1
    elif pl[0] == 'Y':
        U, V, sg = P[:, 0], P[:, 2], 1
    else:
        U, V, sg = P[:, 0], P[:, 1], 1
    U = U * sg
    px = max(min(np.ptp(U), np.ptp(V)) / 420, math.sqrt(np.ptp(U) * np.ptp(V) / 2.2e6))
    nu, nv = int(np.ptp(U) / px) + 2, int(np.ptp(V) / px) + 2
    gu, gv = np.meshgrid(U.min() + (np.arange(nu) + .5) * px, V.min() + (np.arange(nv) + .5) * px, indexing='ij')
    if pl[0] == 'X':
        sx, sy = CX + F * pl[1] / (gu * sg), CY - F * (gv - EYE) / (gu * sg)
    elif pl[0] == 'Y':
        sx, sy = CX + F * gu / pl[1], CY - F * (gv - EYE) / pl[1]
    else:
        sx, sy = CX + F * gu / gv, CY - F * (pl[1] - EYE) / gv
    num, den, sig = np.zeros_like(gu), np.zeros_like(gu), q.get('soft', .58)
    bx, by = np.floor(sx).astype(int), np.floor(sy).astype(int)
    for dx in range(-2, 3):
        for dy in range(-2, 3):
            w = np.exp(-((bx + dx + .5 - sx) ** 2 + (by + dy + .5 - sy) ** 2) / (2 * sig * sig))
            num += w * al[np.clip(by + dy - y0 + M, 0, al.shape[0] - 1), np.clip(bx + dx - x0 + M, 0, al.shape[1] - 1)]
            den += w
    f = num / den
    f[(sx < x0) | (sx > x1) | (sy < y0) | (sy > y1)] = 0
    if q.get('glyphs'):
        f = np.zeros_like(gu)
        for ch, (a0, b0, a1, b1) in q['glyphs']:
            v_, fc = _text_mesh(ch, 1.0, 0, 0, 0, None, None, False, 1.0, False)
            T = v_[:, [0, 2]]
            C = [np.array(_plane_of(u_, w_, pl)) for u_, w_ in ((a0, (b0 + b1) / 2), (a1, (b0 + b1) / 2), ((a0 + a1) / 2, b1), ((a0 + a1) / 2, b0))]
            iu = 1 if pl[0] == 'X' else 0
            r0, r1, z0, z1 = C[0][iu] * sg, C[1][iu] * sg, C[2][2 if pl[0] != 'Z' else 1], C[3][2 if pl[0] != 'Z' else 1]
            T = (T - T.min(0)) / np.ptp(T, 0) * (r1 - r0, z1 - z0) + (r0, z0)
            f = np.maximum(f, _raster(T, fc, np.array((U.min(), V.min())), px, f.shape))
        for _ in range(4):
            f = (np.roll(f, 1, 0) + np.roll(f, -1, 0) + np.roll(f, 1, 1) + np.roll(f, -1, 1) + 2 * f) / 6
    im = f > q.get('cut', .46)
    # a pinhole is a flaw of the reading, not of the letter
    hole = _label(~im)
    hs = np.bincount(hole.ravel())
    pin = np.isin(hole, [i for i in range(1, len(hs)) if hs[i] < .004 * im.sum()])
    im, f = im | pin, np.where(pin, 1.0, f)
    # what touches the box's rim is not a letter, nor is a speck
    lab = _label(im)
    size = np.bincount(lab.ravel())
    rim = set()
    if not q.get('clip') and not q.get('glyphs'):
        edge = np.zeros(im.shape, bool)
        tol = .6
        edge[(sx < x0 + tol) | (sx > x1 - tol) | (sy < y0 + tol) | (sy > y1 - tol)] = True
        rim = set(np.unique(lab[edge & im]))
    big = np.sort(size[1:])[-1] if len(size) > 1 else 1
    keep = [i for i in range(1, len(size)) if i not in rim and size[i] > max(12, big * q.get('speck', .02))]
    im = np.isin(lab, keep)
    f = np.where(np.isin(lab, keep) | (lab == 0), f, 0)
    ii = np.argwhere(im)
    lo_, hi_ = ii.min(0) - 3, ii.max(0) + 4
    lo_ = np.maximum(lo_, 0)
    im, f = im[lo_[0]:hi_[0], lo_[1]:hi_[1]], f[lo_[0]:hi_[0], lo_[1]:hi_[1]]
    c = (ii.min(0) + ii.max(0) + 1) / 2
    lo = (lo_ - c) * px
    mu, mv = U.min() + c[0] * px, V.min() + c[1] * px
    _TEXT[('letters_at', key)] = ((pl[1], mu * sg, mv) if pl[0] == 'X' else (mu, pl[1], mv) if pl[0] == 'Y' else (mu, mv, pl[1]))
    _TEXT[('letters_f', key)] = f
    _TEXT[('letters_cpp', key)] = math.sqrt(nu * nv / max(1, (x1 - x0) * (y1 - y0)))
    _TEXT[k] = (im, px, lo)
    return _TEXT[k]


def _label(im):
    """connected parts of a mask, numbered from 1 (run by run, 8-connected)"""
    lab, par = np.zeros(im.shape, int), [0]

    def find(i):
        while par[i] != i:
            par[i] = par[par[i]]
            i = par[i]
        return i
    prev = []
    for x in range(im.shape[0]):
        d = np.diff(np.concatenate([[0], im[x].astype(int), [0]]))
        cur = []
        for a, b in zip(np.where(d == 1)[0], np.where(d == -1)[0]):
            i = 0
            for a2, b2, j in prev:
                if a2 <= b and b2 >= a:
                    j = find(j)
                    if i and i != j:
                        par[max(i, j)] = min(i, j)
                        i = min(i, j)
                    else:
                        i = j
            if not i:
                i = len(par)
                par.append(i)
            lab[x, a:b] = i
            cur.append((a, b, i))
        prev = cur
    root = np.array([find(i) for i in range(len(par))])
    _, out = np.unique(root[lab], return_inverse=True)
    return out.reshape(im.shape)


def _letters_scale(im, px, height, length):
    w, h = (np.array(im.shape) - 7) * px
    k = height / h if height else 1.0
    return k, (length / (w * k) if length else 1.0)


def _contours(f, cut, px, lo, passes=6):
    """the smoothed outlines of a field at a level: closed loops of (x, z); passes: how many times the line is relaxed"""
    f = np.pad(f, 1)
    nx = {}
    g = f > cut
    cells = np.argwhere((g[:-1, :-1] | g[1:, :-1] | g[1:, 1:] | g[:-1, 1:]) & ~(g[:-1, :-1] & g[1:, :-1] & g[1:, 1:] & g[:-1, 1:]))
    pt = {}

    def cross(a, b):
        e = (a, b) if a < b else (b, a)
        if e not in pt:
            u, v = f[e[0]], f[e[1]]
            t = (cut - u) / ((v - u) or 1e-9)
            pt[e] = (e[0][0] + (e[1][0] - e[0][0]) * t, e[0][1] + (e[1][1] - e[0][1]) * t)
        return e
    for i, j in cells:
        c = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
        ins = [g[q] for q in c]
        out_, in_ = [], []
        for a in range(4):
            b = (a + 1) % 4
            if ins[a] and not ins[b]:
                out_.append((a, cross(c[a], c[b])))
            elif ins[b] and not ins[a]:
                in_.append((a, cross(c[a], c[b])))
        for a, e in in_:                                                 # (inside kept on the left; a saddle goes to the nearer exit)
            o = min(out_, key=lambda t: (t[0] - a) % 4)
            nx[e] = o[1]
    loops, seen = [], set()
    for s in list(nx):
        if s in seen:
            continue
        L, e = [], s
        while e not in seen and e in nx:
            seen.add(e)
            L.append(pt[e])
            e = nx[e]
        if len(L) > 8:
            loops.append(np.array(L))
    out = []
    for L in loops:
        for i in range(min(passes, len(L) // 3)):                        # (relaxed, then let out again: the corners soften, the weight stays)
            D = (np.roll(L, 1, 0) + np.roll(L, -1, 0)) / 2 - L
            L = L + (.5 if i % 4 else -.5) * D
        # points only where the line turns
        keep, last = [0], 0
        for i in range(1, len(L)):
            a, b = L[last], L[i]
            n = b - a
            seg = L[last:i + 1] - a
            dev = np.abs(seg[:, 0] * n[1] - seg[:, 1] * n[0]) / max(np.linalg.norm(n), 1e-6)
            if dev.max() > .30 or i - last > 40:
                keep.append(i - 1 if i - 1 > last else i)
                last = keep[-1]
        if len(keep) > 3:
            out.append((L[keep] - .5) * px + lo)
    return out


def _letters_mesh(key, height, depth, bevel, bold, length, fine):
    im, px, lo = _letters(key)
    cu = bpy.data.curves.new('kit_letters', 'CURVE')
    cu.dimensions, cu.fill_mode = '2D', 'BOTH'
    k, kx = _letters_scale(im, px, height, length)
    q = POSTER_LETTERS[key]
    cpp = _TEXT[('letters_cpp', key)]                                     # (cells a painted pixel: its steps are relaxed away)
    for L in _contours(_TEXT[('letters_f', key)], q.get('cut', .46), px, lo, 4 if q.get('glyphs') else int(min(900, 6 + 3.2 * cpp * cpp))):
        sp = cu.splines.new('POLY')
        sp.points.add(len(L) - 1)
        sp.points.foreach_set('co', np.concatenate([L * (k * kx, k), np.zeros((len(L), 1)), np.ones((len(L), 1))], 1).astype(np.float32).ravel())
        sp.use_cyclic_u = True
    cu.extrude, cu.bevel_depth, cu.bevel_resolution, cu.offset = max(0, depth / 2 - bevel), bevel, 1, bold - bevel
    return _curve_mesh(cu, depth, height or im.shape[1] * px, fine)


def _curve_mesh(cu, depth, height, fine):
    """a flat filled curve -> (verts, faces), x right, z up, its back on y = 0, its front towards -Y"""
    ob = bpy.data.objects.new('kit_text', cu)
    bpy.context.scene.collection.objects.link(ob)
    bpy.context.view_layer.update()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bm = bmesh.new()
    bm.from_mesh(me)
    if not depth:
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    if fine:
        for _ in range(9):
            bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3])
            long = [e for e in bm.edges if e.calc_length() > max(min(0.007, height / 7), height / 26)]
            if not long:
                break
            bmesh.ops.subdivide_edges(bm, edges=long, cuts=1)
        bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3])
    v = np.array([q.co for q in bm.verts]).reshape(-1, 3)
    f = [[q.index for q in p.verts] for p in bm.faces]
    bm.free()
    bpy.data.meshes.remove(me)
    bpy.data.objects.remove(ob)
    bpy.data.curves.remove(cu)
    if len(v):
        v[:, 2] -= v[:, 2].min()
        v = np.stack([v[:, 0], -v[:, 2], v[:, 1]], 1)
    return v, f


def letters_from_poster(box, colour=None, mode='raised', plane=None, height=None, length=None, depth=0.02, ink=None, paper=None,
                        bold=0.0, strength=1.15, at=None, face=None, coll=None, name='letters'):
    """the painting's own lettering, traced on the poster and made geometry: its pixels' ink is read, set square on through
    the painting's camera, smoothed and outlined (no image of it is kept).
    box: a name of POSTER_LETTERS ('ichiraku' 一楽ラーメン, 'ichiraku_noren' 一楽, 'dagashi' だがし, 'karate' 空手道場,
    'shingenryu' 心源流, 'oden' おでん, 'game' GAME, 'game_center' ゲームセンター, 'tomare' 止まれ), or a poster box of your
    own, with plane: ('X', x) a street front (default: XR or XL by its side), ('Y', depth) facing us, ('Z', height) the
    ground; ink / paper: lists of '#rrggbb', the letters' colours and those round them (else found: the rarer of two).
    mode: 'neon' (bent tubes), 'painted' (flat), 'raised' (depth thick). colour: a colour or a material.
    at / face: by default exactly where they are painted; else the letters' middle goes at `at`. height, length: metres, by
    default the painted size. Everywhere a text is asked (sign_box, noren, Build.text, neon_text), '@dagashi' writes these."""
    if isinstance(box, str):
        key = box
    else:
        x0, y0, x1, y1 = (int(round(v)) for v in box)
        key = 'box%d_%d_%d_%d' % (x0, y0, x1, y1)
        POSTER_LETTERS[key] = dict(box=(x0, y0, x1, y1), plane=plane or ('X', XR if (x0 + x1) / 2 > CX else XL), ink=ink, paper=paper)
        for t in ('letters', 'letters_at', 'letters_f', 'letters_cpp'):
            _TEXT.pop((t, key), None)
    im, px, lo = _letters(key)
    pl = POSTER_LETTERS[key]['plane']
    h = height or (im.shape[1] - 7) * px
    where = _TEXT[('letters_at', key)] if at is None else at
    b = Build(name)
    flat = pl[0] == 'Z' and face is None
    if flat:                                                             # (laid on the road, read from our side)
        b.M = Matrix.Rotation(-math.pi / 2, 4, 'X') @ Matrix.Translation((0, -.004, 0))
    if mode == 'neon':
        _neon(b, '@' + key, h, _mat(colour, lambda c: neon(c or '#ff6a3c', strength)), (0, 0, 0), length, r=h * .03)
    elif flat and mode == 'painted':
        v, f = _text_mesh('@' + key, h, 0, 0, bold, None, length, False, 1.0, False)
        mt = _mat(colour, lambda c: surface('road_paint', globals()['colour'](c or '#b9b4c4'), grain='speckle', vary=.18, rough=.55, bump=.4, wear=0, flakes=.8,
                                            wear_col=(.045, .04, .05), grime=0, streaks=0, splash=0, wet=.35))
        b.add(v, f, mt, n=np.tile((0., -1., 0.), (sum(map(len, f)), 1)))
    else:
        mt = _mat(colour, lambda c: enamel(c or '#e8dcc8') if mode == 'raised' else painted_metal(c or '#e8dcc8', wear=0))
        b.text('@' + key, h, mt, (0, 0, 0), depth if mode == 'raised' else .0015, min(.003, depth / 3) if mode == 'raised' else 0, bold, length=length)
    return b.done(where, face or ('-X' if pl[0] == 'X' and pl[1] > 0 else '+X' if pl[0] == 'X' else '-Y'), coll)


def _text_mesh(body, height, depth, bevel, bold, font, length, vertical, spacing, fine):
    key = (body, height, depth, bevel, bold, font, length, vertical, spacing, fine)
    if key in _TEXT:
        return _TEXT[key]
    if body.startswith('@'):
        _TEXT[key] = _letters_mesh(body[1:], height, depth, bevel, bold, length, fine)
        return _TEXT[key]
    cu = bpy.data.curves.new('kit_text', 'FONT')
    cu.body = '\n'.join(body) if vertical else body
    cu.font = bpy.data.fonts.load(fonts().get(font or 'cjk', font), check_existing=True)
    cu.size = height * _font_scale(cu.font)
    cu.align_x = 'CENTER'
    cu.space_character = spacing
    cu.space_line = 1.12 / _font_scale(cu.font)
    cu.extrude, cu.bevel_depth, cu.bevel_resolution, cu.offset = max(0, depth / 2 - bevel), bevel, 1, bold - bevel
    cu.resolution_u = 4
    v, f = _curve_mesh(cu, depth, height, fine)
    if len(v):
        v[:, 0] -= (v[:, 0].min() + v[:, 0].max()) / 2
        v[:, 2] -= (v[:, 2].min() + v[:, 2].max()) / 2
        if length:
            ax = 2 if vertical else 0
            v[:, ax] *= length / max(1e-6, np.ptp(v[:, ax]))
    _TEXT[key] = (v, f)
    return v, f


def text(body, height, mat, at=(0, 0, 0), face='-Y', depth=0.015, coll=None, name='text', **kw):
    """an object of raised lettering (options: Build.text)"""
    b = Build(name)
    b.text(body, height, mat, depth=depth, **kw)
    return b.done(at, face, coll)


def strokes(body, height, font=None, length=None, vertical=False, res=90, spacing=1.0):
    """the lettering's single middle lines, as a glass bender would: [[(x, z), ...], ...] centred on 0"""
    if body.startswith('@'):
        im, px, lo = _letters(body[1:])
        k, kx = _letters_scale(im, px, height, length)
        t = max(1, round(min(im.shape) / 110))                          # (thinned on a coarser mask: same lines, sooner)
        im = im[t // 2::t, t // 2::t]
        return [[(x * k * kx, z * k) for x, z in ln] for ln in _trace(im, lo, px * t, min(im.shape))]
    v, f = _text_mesh(body, height, 0, 0, 0, font, length, vertical, spacing, False)
    P = v[:, [0, 2]]
    px = height / res
    lo = P.min(0) - 4 * px
    n = np.ceil((np.ptp(P, 0)) / px).astype(int) + 9
    im = _raster(P, f, lo, px, n)
    return _trace(im, lo, px, res)


def _raster(P, f, lo, px, n):
    """the cells of an n[0] x n[1] grid (px metres, corner lo) covered by the faces f of the flat points P"""
    im = np.zeros((n[0], n[1]), bool)
    for poly in f:
        q0 = (P[poly] - lo) / px
        for i in range(1, len(poly) - 1):
            a, b, c = q0[0], q0[i], q0[i + 1]
            mn, mx = np.maximum(np.floor(np.min([a, b, c], 0)).astype(int), 0), np.minimum(np.ceil(np.max([a, b, c], 0)).astype(int) + 1, im.shape)
            if (mx <= mn).any():
                continue
            X, Y = np.mgrid[mn[0]:mx[0], mn[1]:mx[1]]
            e = [(q[0] - p[0]) * (Y - p[1]) - (q[1] - p[1]) * (X - p[0]) for p, q in ((a, b), (b, c), (c, a))]
            ins = ((e[0] >= -.01) & (e[1] >= -.01) & (e[2] >= -.01)) | ((e[0] <= .01) & (e[1] <= .01) & (e[2] <= .01))
            im[mn[0]:mx[0], mn[1]:mx[1]] |= ins
    return im


def _trace(im, lo, px, res):
    """the middle lines of a mask im[x, z] (px metres a cell from the corner lo): thinned, walked, joined, smoothed"""
    # thinning (Zhang-Suen)
    ring = [(-1, 0), (-1, 1), (0, 1), (1, 1), (1, 0), (1, -1), (0, -1), (-1, -1)]
    while True:
        gone = 0
        for s in (0, 1):
            N = [np.roll(im, (-a, -b), (0, 1)) for a, b in ring]
            cnt = sum(q.astype(int) for q in N)
            tr = sum((~N[i] & N[(i + 1) % 8]).astype(int) for i in range(8))
            c1 = ~(N[0] & N[2] & N[4]) & ~(N[2] & N[4] & N[6]) if s == 0 else ~(N[0] & N[2] & N[6]) & ~(N[0] & N[4] & N[6])
            k = im & (cnt >= 3 - (cnt == 2) * (tr == 1) * ~(N[1] | N[3] | N[5] | N[7])) & (cnt <= 6) & (tr == 1) & c1
            gone += k.sum()
            im = im & ~k
        if not gone:
            break
    pts = {tuple(q) for q in np.argwhere(im)}

    def nb(p):
        out = [(p[0] + a, p[1] + b) for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)) if (p[0] + a, p[1] + b) in pts]
        for a, b in ((1, 1), (1, -1), (-1, 1), (-1, -1)):
            q = (p[0] + a, p[1] + b)
            if q in pts and (p[0] + a, p[1]) not in pts and (p[0], p[1] + b) not in pts:
                out.append(q)
        return out
    G = {p: nb(p) for p in pts}
    node = {p for p in pts if len(G[p]) != 2}
    seen, paths = set(), []

    def walk(p, q):
        path = [p, q]
        seen.add(frozenset((p, q)))
        while path[-1] not in node:
            nx = [r for r in G[path[-1]] if frozenset((path[-1], r)) not in seen]
            if not nx:
                break
            seen.add(frozenset((path[-1], nx[0])))
            path.append(nx[0])
        return path
    for p in sorted(node):
        for q in G[p]:
            if frozenset((p, q)) not in seen:
                paths.append(walk(p, q))
    for p in sorted(pts):
        for q in G[p]:
            if frozenset((p, q)) not in seen:
                paths.append(walk(p, q))
    # (a spur off a crossing goes when it is short; a free stroke, a dakuten, stays)
    paths = [p for p in paths if len(p) > res * 0.075 or (len(G[p[0]]) > 1) == (len(G[p[-1]]) > 1)]
    # through a crossing, join the two runs which go on most nearly straight
    paths = [[np.array(q, float) for q in p] for p in paths]
    while True:
        best = None
        for i in range(len(paths)):
            for j in range(i + 1, len(paths)):
                for ei in (0, -1):
                    for ej in (0, -1):
                        if np.linalg.norm(paths[i][ei] - paths[j][ej]) < 3.0:
                            a = paths[i] if ei == -1 else paths[i][::-1]
                            b = paths[j] if ej == 0 else paths[j][::-1]
                            u, w = a[-1] - a[-min(len(a), 9)], b[min(len(b), 9) - 1] - b[0]
                            c = u @ w / max(1e-6, np.linalg.norm(u) * np.linalg.norm(w))
                            if c > 0.55 and (best is None or c > best[0]):
                                best = (c, i, j, a + b)
        if not best:
            break
        _, i, j, p = best
        paths = [q for k, q in enumerate(paths) if k not in (i, j)] + [p]
    out = []
    for p in paths:
        if len(p) < res * 0.05:
            continue
        a = np.array(p)
        closed = np.linalg.norm(a[0] - a[-1]) < 2.0 and len(a) > 12
        for _ in range(10):
            b = a.copy()
            b[1:-1] = (a[:-2] + 2 * a[1:-1] + a[2:]) / 4
            if closed:
                b[0] = b[-1] = (a[-2] + 2 * a[0] + a[1]) / 4
            a = b
        k = max(3, len(a) // 5)
        a = a[np.linspace(0, len(a) - 1, k).round().astype(int)]
        out.append([tuple(q) for q in a * px + lo])
    return out


# =====================================================================================================================
# 6. generators. Origin: bottom middle of the back (the wall's plane, y = 0) unless said; front towards -Y.
# common arguments: at, face, seed, coll (a collection), name. A colour, or a ready material, wherever one is asked.
# =====================================================================================================================
def _mat(m, default):
    """a material as given, or `default` (a material maker) of the given colour"""
    return m if isinstance(m, bpy.types.Material) else default(m)


def _spans(lo, hi, cuts):
    """[lo, hi] minus the cuts"""
    out, a = [], lo
    for c, d in sorted(cuts):
        if c > a:
            out.append((a, min(c, hi)))
        a = max(a, d)
    if a < hi:
        out.append((a, hi))
    return [(p, q) for p, q in out if q - p > 0.004]


def boards_wall(w, h, colour=None, mat=None, direction='V', board=0.14, thick=0.10, gap=0.004, openings=(), battens=False,
                backing=None, corners=True, at=(0, 0, 0), face='-Y', seed=0, coll=None, name='boards_wall', nails=True):
    """a wall of separate boards on both faces and a core between. direction 'V' (upright) or 'H' (lapped siding, each
    board leaning over the next). openings: [(x0, z0, x1, z1), ...] in the wall's frame (x from -w/2). The front face of
    the boards is at y = 0, the wall goes back to y = +thick."""
    b = Build(name, seed)
    mt = _mat(mat if mat is not None else colour, aged_boards)
    core = _mat(backing, lambda c: painted_metal(c or (0.02, 0.018, 0.02), wear=0))
    ops = [tuple(o) for o in openings]
    nail = rusty_metal('#3a302c', wear=0)
    t = 0.022
    for xs, za, zb in _cells(w, h, ops):
        b.box(xs[0] + 0.002, xs[1] - 0.002, t, thick - t, za, zb, core, bevel=0)
    for side in (0, 1):
        y0 = 0.0 if side == 0 else thick - t
        L = w if direction == 'V' else h
        n = max(1, round(L / board))
        bw = L / n
        cut = [0.0] + [(i + (b.r.uniform(-.13, .13) if direction == 'V' else 0)) * bw for i in range(1, n)] + [L]
        for i in range(n):
            p, q = cut[i], cut[i + 1]
            d = b.r.uniform(0, 0.004)
            tn = b.r.random()
            if b.r.random() < .07:                                       # (a board replaced, or bleached)
                tn = b.r.choice((-.5, 1.7))
            if direction == 'V':
                p, q = p - w / 2, q - w / 2
                cuts = [(o[1], o[3]) for o in ops if o[0] < q - 0.01 and o[2] > p + 0.01]
                for za, zb in _spans(0, h, cuts):
                    b.box(p + gap / 2, q - gap / 2, y0 + d * (1 - side), y0 + t - d * side, za, zb, mt, 0.003, 0.0012, 2, tone=tn)
                for o in ops:                                            # (a board half in an opening: the strip left beside it)
                    if o[0] < q - 0.01 and o[2] > p + 0.01:
                        for u0, u1 in ((p, min(q, o[0])), (max(p, o[2]), q)):
                            if u1 - u0 > .006 and o[3] > o[1]:
                                b.box(u0 + (gap / 2 if u0 == p else 0), u1 - (gap / 2 if u1 == q else 0), y0 + d * (1 - side), y0 + t - d * side, max(0, o[1]), min(h, o[3]), mt, 0.003, 0.0008, 2, tone=tn)
                if battens and side == 0:
                    for za, zb in _spans(0, h, [(o[1], o[3]) for o in ops if o[0] < q + .02 and o[2] > q - .02]):
                        b.box(q - 0.016 - b.r.uniform(0, .004), q + 0.016, -0.014 - b.r.uniform(0, .004), 0.004, za, zb, mt, 0.004, 0.0025, 2)
            else:
                cuts = [(o[0], o[2]) for o in ops if o[1] < q - 0.01 and o[3] > p + 0.01]
                for o in ops:                                            # (the strip left over or under an opening)
                    if o[1] < q - 0.01 and o[3] > p + 0.01:
                        for z0, z1 in ((p, min(q, o[1])), (max(p, o[3]), q)):
                            if z1 - z0 > .006:
                                b.box(max(-w / 2, o[0]), min(w / 2, o[2]), y0 + (0 if side == 0 else -.004), y0 + t + (.004 if side == 0 else 0), z0, z1, mt, 0.003, 0.0008, 0, tone=tn)
                for xa, xb in _spans(-w / 2, w / 2, cuts):
                    # lapped: the foot of each board stands out over the head of the one under it
                    lean = xform(rx=(7.5 if side == 0 else -7.5))
                    m = Matrix.Translation((0, y0 + (t if side else 0), p)) @ lean
                    yy = (-t, 0) if side == 0 else (0, t)
                    j = b.r.uniform(-0.0015, 0.0015)
                    # long boards are butted
                    k = max(1, round((xb - xa) / 1.5))
                    ed = [xa] + [xa + (xb - xa) * (s + b.r.uniform(-.25, .25)) / k for s in range(1, k)] + [xb]
                    for e0, e1 in zip(ed, ed[1:]):
                        b.box(e0 + .0015, e1 - .0015, yy[0] - b.r.uniform(0, .002), yy[1], j, bw + 0.012, mt, 0.004, 0.002, 0, m=m)
                        if side == 0 and nails:
                            b.flat = True
                            for x in (e0 + .035, e1 - .035):
                                b.lathe([(.0045, -.001), (.0045, .0015), (0, .0025)], nail, 6, m=m @ Matrix.Translation((x, -t - .001, .022)) @ Matrix.Rotation(math.pi / 2, 4, 'X'))
                            b.flat = False
    if corners:
        for s in (-1, 1):
            x = s * w / 2
            o = 0.024 if direction == 'V' else 0.044
            b.box(x - 0.045, x + 0.045, -o, thick + o, 0, h, mt, 0.006, 0.001, 2)
    return b.done(at, face, coll)


def _cells(w, h, ops):
    """the wall w x h minus its openings, as upright strips: [((x0, x1), z0, z1), ...]"""
    xs = sorted({-w / 2, w / 2} | {min(max(v, -w / 2), w / 2) for o in ops for v in (o[0], o[2])})
    out = []
    for a, c in zip(xs, xs[1:]):
        if c - a < 1e-4:
            continue
        for za, zb in _spans(0, h, [(o[1], o[3]) for o in ops if o[0] < c - 1e-4 and o[2] > a + 1e-4]):
            out.append(((a, c), za, zb))
    return out


def plain_wall(w, h, mat=None, thick=0.14, openings=(), panel=None, at=(0, 0, 0), face='-Y', seed=0, coll=None, name='wall'):
    """a plaster or concrete wall with openings; panel: (dx, dz) of its joints (cast panels, blocks), or None"""
    b = Build(name, seed)
    mt = _mat(mat, plaster)
    if panel:
        nx, nz = max(1, round(w / panel[0])), max(1, round(h / panel[1]))
        ops = [tuple(o) for o in openings]
        for xs, za, zb in _cells(w, h, ops):
            b.box(xs[0], xs[1], 0.008, thick - 0.008, za, zb, mt, 0)
        for i in range(nx):
            for k in range(nz):
                x0, x1, z0, z1 = -w / 2 + i * w / nx, -w / 2 + (i + 1) * w / nx, k * h / nz, (k + 1) * h / nz
                hit = [o for o in ops if o[0] < x1 - .001 and o[2] > x0 + .001 and o[1] < z1 - .001 and o[3] > z0 + .001]
                loc = [(o[0] - (x0 + x1) / 2, o[1] - z0, o[2] - (x0 + x1) / 2, o[3] - z0) for o in hit]
                for xs, za, zb in _cells(x1 - x0, z1 - z0, loc):
                    m = (x0 + x1) / 2
                    b.box(m + xs[0] + .004, m + xs[1] - .004, 0, thick, z0 + za + .004, z0 + zb - .004, mt, 0.004)
    else:
        for xs, za, zb in _cells(w, h, list(openings)):
            b.box(xs[0], xs[1], 0, thick, za, zb, mt, 0.0)
        for o in openings:
            pass
    return b.done(at, face, coll)


def kawara_roof(w, run, pitch=24, mat=None, tile=(0.27, 0.235), ridge=True, eave_ends=True, both=False, deck=None, rafters=True,
                verge=True, gable=None, overhang=0.35, at=(0, 0, 0), face='-Y', seed=0, coll=None, name='kawara_roof'):
    """a slope of S tiles. Origin: the eave line's middle, under the tiles; the slope climbs towards +Y over `run` metres
    of plan. tile: (width, exposed length). both: the other slope too (a gable roof, 2 * run deep). ridge: the stacked
    ridge with its round caps and end tiles. verge: the edge tiles and barge boards of the two sides. gable: a material
    (or colour): boards fill the triangle under both ends, `overhang` metres in from them and from the eave."""
    b = Build(name, seed)
    mt = _mat(mat, kawara)
    wd = _mat(deck, lambda c: aged_boards(c or '#3a2a24'))
    a = math.radians(pitch)
    slope = run / math.cos(a)
    nx, ny = max(1, round(w / tile[0])), max(1, round(slope / tile[1]))
    tw, tl = w / nx, slope / ny
    lap = tl * 1.28
    sect = lambda u: np.where(u < 0.68, -0.024 * np.sin(np.pi * u / 0.68), 0.056 * np.abs(np.sin(np.pi * (u - 0.68) / 0.32)) ** 0.85)
    for back in ((0, 1) if both else (0,)):
        S = Matrix.Translation((0, 2 * run, 0)) @ Matrix.Rotation(math.pi, 4, 'Z') if back else Matrix()
        R = S @ Matrix.Rotation(a, 4, 'X')
        # deck, rafters, fascia
        b.box(-w / 2 + .01, w / 2 - .01, 0.03, slope + 0.02, -0.052, -0.030, wd, 0.002, along=0, m=R)
        if rafters:
            k = max(2, round(w / 0.42) + 1)
            for i in range(k):
                x = -w / 2 + 0.06 + (w - 0.12) * i / (k - 1)
                b.box(x - 0.024, x + 0.024, 0.055, slope, -0.115, -0.053, wd, 0.004, 0.001, m=R)
        b.box(-w / 2, w / 2, 0.028, 0.050, -0.10, -0.022, wd, 0.004, 0.001, m=R)
        for j in range(ny):
            for i in range(nx):
                x0 = -w / 2 + i * tw
                y0 = j * tl - 0.035
                dz, tx, ry = b.r.uniform(-.002, .004), b.r.uniform(-.002, .002), b.r.uniform(-.3, .3)
                if b.r.random() < .012:
                    y0, ry, dz = y0 - b.r.uniform(.006, .02) * (j > 0), ry * 2.5, dz + .003
                m = R @ Matrix.Translation((x0 + tx, y0, 0.016 + dz)) @ Matrix.Rotation(math.radians(3.6 + b.r.uniform(-.3, .3)), 4, 'X').inverted() @ Matrix.Rotation(math.radians(ry), 4, 'Z')
                b.sheet(lambda u, v: (u * (tw + 0.012), v * lap, sect(u) + 0.028), 12, 1, mt, 0.016, m=m)
                if j == 0 and eave_ends:
                    # the eave tile: a hanging lip and a round end with its rim
                    b.sheet(lambda u, v: (u * (tw + 0.004), 0.004 - 0.004 * v, sect(u) + 0.034 - v * (0.052 - 0.012 * np.sin(np.pi * np.minimum(u / .68, 1)))),
                            12, 1, mt, 0.014, m=m)
                    c = m @ Matrix.Translation((tw * 0.845, 0.012, 0.024))
                    b.lathe([(0, 0.0), (0.030, 0.0), (0.033, 0.004), (0.036, 0.013), (0.043, 0.013), (0.045, 0.010), (0.045, -0.03)][::-1], mt, 20,
                            m=c @ Matrix.Rotation(math.pi / 2, 4, 'X'))
        if verge:
            for s in (-1, 1):
                b.box(s * w / 2 - 0.012, s * w / 2 + 0.012, 0.0, slope + 0.02, -0.135, 0.018, wd, 0.004, 0.001, m=R)
                for j in range(ny):
                    m = R @ Matrix.Translation((s * (w / 2 + 0.006), j * tl - 0.03, 0.034 + b.r.uniform(-.0015, .0015)))
                    b.lathe([(0.0, 0), (0.050, 0), (0.057, .003), (0.059, .010), (0.059, .034), (0.054, .040), (0.050, tl + .02), (0, tl + .02)], mt, 18, 'Y', m=m)
                    if j == 0 and eave_ends:
                        b.lathe([(0.060, 0.02), (0.060, 0.0), (0.056, -0.006), (0.047, -0.006), (0.040, 0.0), (0.036, 0.004), (0, 0.004)], mt, 20, 'Y', m=m)
    if gable is not None:
        gm, D, sl = _mat(gable, aged_boards), 2 * run if both else run, math.tan(a)
        for s in (-1, 1):
            x, n = s * (w / 2 - overhang), max(2, round((D - 2 * overhang) / .15))
            for i in range(n):
                p, q = overhang + (D - overhang * (2 if both else 1)) * i / n, overhang + (D - overhang * (2 if both else 1)) * (i + 1) / n
                z = lambda t: min(t, 2 * run - t) * sl - .04
                mid = [(run, z(run))] if both and p < run < q else []
                # y runs along the prism's outline, its depth across the wall
                pts = [(p + .002, -.03), (q - .002, -.03), (q - .002, z(q))] + mid + [(p + .002, z(p))]
                b.prism(pts, .10, gm, .003, m=Matrix(((0, -1, 0, x - .05), (1, 0, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1))))
        for y in ([overhang, D - overhang - .1] if both else [overhang]):
            b.box(-w / 2 + overhang, w / 2 - overhang, y, y + .1, -.03, overhang * sl - .10, gm, .003)
    if ridge:
        zt = run * math.tan(a)
        T = Matrix.Translation((0, run, zt + 0.045))
        for q, (hw, z) in enumerate(((0.135, 0.0), (0.118, 0.034), (0.100, 0.068), (0.084, 0.102))):
            k = max(1, round(w / 0.33))
            for i in range(k):
                x0 = -w / 2 + (i + (0.5 if q % 2 else 0) - 0.25) * w / k
                b.box(max(-w / 2, x0) + .001, min(w / 2, x0 + w / k) - .001, -hw, hw, z - 0.02 * (q == 0), z + 0.031, mt, 0.006, 0.0015, m=T)
        k = max(1, round(w / 0.30))
        for i in range(k):
            m = T @ Matrix.Translation((-w / 2 + i * w / k, 0, 0.140 + b.r.uniform(-.002, .002)))
            L = w / k + 0.02
            b.lathe([(0, 0), (0.062, 0), (0.068, .006), (0.068, 0.03), (0.060, 0.036), (0.058, L), (0, L)], mt, 18, 'X', m=m)
        for s in (-1, 1):                                              # the end tiles (onigawara), simple shield and boss
            m = T @ Matrix.Translation((s * (w / 2 + 0.004), 0, -0.075)) @ Matrix.Rotation(math.radians(90 * s), 4, 'Z')
            shape = [(-.17, 0), (.17, 0), (.185, .05), (.15, .10), (.145, .20), (.10, .285), (.045, .325), (0, .34), (-.045, .325), (-.10, .285),
                     (-.145, .20), (-.15, .10), (-.185, .05)]
            b.prism(shape, 0.045, mt, 0.010, m=m)
            b.lathe([(0, 0), (0.075, 0), (0.075, 0.012), (0.062, 0.022), (0.048, 0.016), (0.030, 0.026), (0, 0.032)], mt, 24,
                    m=m @ Matrix.Translation((0, -0.045, 0.19)) @ Matrix.Rotation(math.pi / 2, 4, 'X'))
    return b.done(at, face, coll)


def gutter(w, drop=2.6, side=1, mat=None, r=0.055, setback=0.16, downpipe=True, at=(0, 0, 0), face='-Y', seed=0, coll=None, name='gutter', pipe_in=0.10):
    """a half-round gutter with its straps, a hopper and a downpipe. Origin: the middle of the eave edge, at the gutter's
    rim; the wall stands `setback` behind. side: the downpipe's end (-1 left, 1 right), pipe_in metres in from it; drop: its length."""
    b = Build(name, seed)
    mt = _mat(mat, lambda c: painted_metal(c or '#343c48'))
    th = np.radians(np.linspace(180, 360, 13))
    b.sheet(lambda u, v: ((v - .5) * w, -r + r * np.cos(np.pi + np.pi * u), r * np.sin(np.pi + np.pi * u) - 0.006 * (v - .5) * side), 12, 1, mt, 0.004)
    b.tube([(-w / 2, -2 * r, 0), (w / 2, -2 * r, 0)], 0.007, mt, 8)
    for s in (-1, 1):
        b.lathe([(0, 0), (r + .003, 0), (r + .003, .006), (0, .006)], mt, 14, 'X', arc=(180, 360) if False else (90, 270), m=Matrix.Translation((s * w / 2 - .003, -r, 0)))
    k = max(2, round(w / 0.8) + 1)
    for i in range(k):
        x = -w / 2 + 0.08 + (w - 0.16) * i / (k - 1)
        b.tube([(x, -r + (r + .006) * math.cos(t), (r + .006) * math.sin(t)) for t in th] + [(x, .02, .03)], 0.0055, mt, 6)
    if downpipe:
        x = side * (w / 2 - pipe_in)
        b.lathe([(0.030, -0.14), (0.032, -0.12), (0.052, -0.085), (0.052, -0.045), (0.056, -0.04)], mt, 16, m=Matrix.Translation((x, -r, 0)))
        b.tube(bend_path([(x, -r, -0.12), (x, -r, -0.22), (x, setback - 0.045, -0.42), (x, setback - 0.045, -drop + .10),
                          (x, setback - 0.13, -drop + .02)], 0.06), 0.030, mt, 14)
        z = -0.55
        while z > -drop + 0.3:
            b.lathe([(0.033, 0), (0.036, .003), (0.036, .022), (0.033, .025)], mt, 14, m=Matrix.Translation((x, setback - .045, z)))
            b.box(x - .008, x + .008, setback - .02, setback + .01, z + .004, z + .021, mt, .002)
            z -= 0.95
    return b.done(at, face, coll)


def window(w, h, cols=2, rows=1, frame=None, glass_mat=None, frame_w=0.05, bar=0.022, depth=0.12, sill=True, curtain=None, lit=None,
           sliding=True, room=0.0, hood=False, at=(0, 0, 0), face='-Y', seed=0, coll=None, name='window', room_kind=None, room_w=None, sill_h=None):
    """a window to set in an opening w x h (origin: the opening's bottom middle, on the wall's face). frame: colour or
    material; cols x rows panes; curtain: a colour (two gathered cloths); sliding: the sashes one in front of the other.
    lit: the light inside (a poster box, '#rrggbb'): a real furnished room is built behind the glass (lit_room), 1.8 m deep by
    default (`room`: its depth), its kind drawn from the seed (or room_kind), 0.35 m wider than the window on each side
    (room_w), its floor sill_h under the sill. Where the building already has its own room behind, leave lit out. Nothing
    pretends: no lit card, no flat shapes."""
    b = Build(name, seed)
    fm = _mat(frame, lambda c: painted_wood(c or '#3a2c2a'))
    if lit is not None:
        room_kind = room_kind or ROOMS[int(rng((seed, 'room')).random() * len(ROOMS))]
    gm = glass_mat or glass(kind='frosted' if lit is not None and room_kind == 'bathroom' else 'clear')
    fw, d = frame_w, depth
    x0, x1 = -w / 2, w / 2
    b.box(x0, x0 + fw, -0.025, d, 0, h, fm, .004)
    b.box(x1 - fw, x1, -0.025, d, 0, h, fm, .004)
    b.box(x0 + fw - .002, x1 - fw + .002, -0.022, d, h - fw, h, fm, .004)
    b.box(x0 + fw - .002, x1 - fw + .002, -0.022, d, 0, fw * .8, fm, .004)
    for (p, q, r0, r1) in ((x0 - .035, x0 + .004, -.02, h + .02), (x1 - .004, x1 + .035, -.02, h + .02)):
        b.box(p, q, -0.052, 0.0, r0, r1, fm, .004)
    b.box(x0 - .055, x1 + .055, -0.060, 0.0, h - .002, h + .05, fm, .005)
    if sill:
        b.box(x0 - .06, x1 + .06, -0.085, 0.02, -.045, .002, fm, .007)
        b.box(x0 - .04, x1 + .04, -0.045, 0.0, -.085, -.044, fm, .004)
    if hood:
        b.box(x0 - .10, x1 + .10, -0.24, 0.01, h + .055, h + .075, fm, .004, m=Matrix.Translation((0, 0, h + .06)) @ xform(rx=9) @ Matrix.Translation((0, 0, -h - .06)))
    ix0, ix1, iz0, iz1 = x0 + fw, x1 - fw, fw * .8, h - fw
    cw = (ix1 - ix0) / cols
    for i in range(cols):
        yo = 0.030 + (0.030 if (i % 2 and sliding) else 0)
        a, c = ix0 + i * cw - (.012 if i else 0), ix0 + (i + 1) * cw + (.012 if i < cols - 1 else 0)
        s = 0.030
        b.box(a, a + s, yo, yo + .026, iz0, iz1, fm, .003)
        b.box(c - s, c, yo, yo + .026, iz0, iz1, fm, .003)
        b.box(a + s, c - s, yo, yo + .026, iz1 - s, iz1, fm, .003)
        b.box(a + s, c - s, yo, yo + .026, iz0, iz0 + s * 1.3, fm, .003)
        for k in range(1, rows):
            z = iz0 + (iz1 - iz0) * k / rows
            b.box(a + s, c - s, yo + .003, yo + .023, z - bar / 2, z + bar / 2, fm, .003)
        for k in range(rows):
            za, zb = iz0 + (iz1 - iz0) * k / rows, iz0 + (iz1 - iz0) * (k + 1) / rows
            b.box(a + s * .8, c - s * .8, yo + .011, yo + .015, za + bar * .3, zb - bar * .3, gm, 0)
    if curtain is not None:
        cm = _mat(curtain, fabric)
        for s in (-1, 1):
            ph = b.r.uniform(0, 6)
            cwid = (ix1 - ix0) * 0.33
            b.sheet(lambda u, v: (s * ((ix1 - ix0) / 2 - u * cwid * (0.86 + 0.14 * np.cos(v * 3.0))),
                                  d + .02 + 0.020 * np.sin(u * 26 + ph + 0.7 * np.sin(v * 3)) + 0.008 * np.sin(u * 57 + ph), iz0 + .02 + v * (iz1 - iz0 - .03)),
                    60, 10, cm, 0.002)
        b.tube([(ix0, d + .02, iz1 - .015), (ix1, d + .02, iz1 - .015)], .007, fm, 8)
    kids = []
    if lit is not None and not 0 < room < .2:                            # (under 0.2 m: the caller has its own room behind)
        hue = lit if not isinstance(lit, bpy.types.Material) else tuple(lit.get('kit_emit') or (1, .6, .3))
        low = sill_h if sill_h is not None else (.10 if h > 1.55 else min(1.0, max(.75, 2.15 - h)))
        kids.append(lit_room(room_w or w + .7, max(2.3, low + h + .18), room or 1.8, room_kind, hue, seed=seed, opening=(x0, low, x1, low + h), at=(0, d, -low), coll=coll))
    ob = b.done(at, face, coll)
    for k in kids:
        k.matrix_world = ob.matrix_world @ k.matrix_world
        k.parent = ob
        k.matrix_parent_inverse = ob.matrix_world.inverted()
    return ob


ROOMS = ('kitchen', 'bedroom', 'tatami', 'office', 'storage', 'bathroom', 'stairs', 'workshop', 'library', 'laundry', 'music', 'dining')


def lit_room(w=2.0, h=2.4, d=1.8, kind=None, lit='#f2b060', seed=0, opening=None, watts=None, at=(0, 0, 0), face='-Y', coll=None, name='lit_room'):
    """a whole small room, furnished in volume, lit by its own lamp, to stand behind a window. Origin: the middle of its front
    edge, on its floor; it goes back to y = +d. kind: one of ROOMS, or drawn from the seed; two seeds never give the same
    one (walls, furniture, what lies about). lit: the colour of its light. opening: (x0, z0, x1, z1), the window in its
    front wall, which is then built too (one may look from inside). Made to be seen from outside at a slant as well as
    face on, and light enough to be baked."""
    b = Build(name, (seed, kind))
    r = b.r
    kind = kind or ROOMS[int(rng((seed, 'room')).random() * len(ROOMS))]
    d = max(d, .5)
    e = np.array(emit_colour(lit))
    hue = e / max(e.max(), 1e-4)
    lamp_col = tuple(float(v) for v in np.clip(hue ** .78, .14, 1))
    X, P, kids = w / 2, dict(coll=coll), []
    wood = lambda c=None: varnished_wood(c or r.choice(['#7a4a2a', '#5a361f', '#9a6a40', '#6e5238']), streaks=0, splash=0)
    tint = {'kitchen': ('#d8c8a0', '#a8b8a8', '#d0a888'), 'bedroom': ('#a8a0b8', '#c8a8a0', '#98a8b0'), 'tatami': ('#b8a878', '#a89878'), 'office': ('#a8b0b0', '#b8b0a0'),
            'storage': ('#8a8480', '#989078'), 'bathroom': ('#b0c8c8', '#c8d0c8', '#d0b8b8'), 'stairs': ('#b8a888', '#a0988c'), 'workshop': ('#908878', '#808890'),
            'library': ('#8a6a50', '#6a7868', '#8a5a50'), 'laundry': ('#c0c8c8', '#b8c0a8'), 'music': ('#7a5a6a', '#586878', '#8a6a4a'), 'dining': ('#c8a070', '#98a078', '#b88878')}[kind]
    wall = plaster(r.choice(tint), grime=.35, streaks=0, splash=0, vary=.10)
    wd, wd2, dk = wood(), wood(), varnished_wood('#2e1c14', streaks=0, splash=0)
    white, steel, black = ceramic('#d8d8d4', grime=.3), bare_metal(streaks=0, splash=0), plastic('#17181c', streaks=0, splash=0)
    cloth = lambda c: fabric(c, thin=0, grime=.2)
    bx = b.box
    # ---- the shell
    if kind == 'tatami':
        m1, edge = surface('tatami', (.34, .33, .16), grain='weave', vary=.22, rough=.85, wear=0, grime=.2, streaks=0, splash=0, tone=.3), cloth('#26402e')
        ny = max(1, round(d / .9))
        for j in range(ny):
            for i in range(2):
                x0, y0 = -X + i * X, j * d / ny
                bx(x0 + .002, x0 + X - .002, y0 + .002, y0 + d / ny - .002, -.05, 0, m1, .004, along=0)
                for q in (y0 + .004, y0 + d / ny - .034):
                    bx(x0 + .002, x0 + X - .002, q, q + .03, -.01, .0015, edge, 0)
    elif kind in ('bathroom', 'kitchen', 'laundry'):
        ti, n, k = [ceramic(c, grime=.5, tone=.3) for c in r.choice((('#c8c4b8', '#5a6a78'), ('#b8c0b8', '#8a5a48'), ('#d0ccc0', '#3a3a40')))], max(2, round(w / .25)), max(2, round(d / .25))
        for i in range(n):
            for j in range(k):
                bx(-X + w * i / n + .002, -X + w * (i + 1) / n - .002, d * j / k + .002, d * (j + 1) / k - .002, -.03, 0, ti[(i + j) % 2], .002)
        bx(-X, X, 0, d, -.05, -.004, concrete('#4a4642'), 0)
    else:
        n = max(3, round(w / .14))
        for i in range(n):
            bx(-X + w * i / n + .001, -X + w * (i + 1) / n - .001, 0, d, -.03, 0, wd2, .002, along=1)
    bx(-X - .03, X + .03, d, d + .03, -.05, h, wall, 0)
    for t in (-1, 1):
        bx(*sorted((t * X, t * (X + .03))), 0, d, -.05, h, wall, 0)
    bx(-X - .03, X + .03, 0, d + .03, h, h + .03, plaster('#b8b0a0', streaks=0, splash=0), 0)
    skirt, high = (wd, .09) if kind not in ('bathroom', 'kitchen', 'laundry') else (ceramic('#b8ccd0' if r.random() < .5 else '#d8d4c8', grime=.5), 1.05 if kind != 'kitchen' else .09)
    bx(-X, X, d - .014, d, 0, high, skirt, .003)
    for t in (-1, 1):
        bx(*sorted((t * X, t * (X - .014))), 0, d - .014, 0, high, skirt, .003)
        bx(*sorted((t * X, t * (X - .03))), 0, d, h - .05, h, wd if kind != 'bathroom' else white, .004)
    bx(-X, X, d - .03, d, h - .05, h, wd if kind != 'bathroom' else white, .004)
    if opening:
        x0, z0, x1, z1 = opening
        for xs, za, zb in _cells(w, h, [(x0, z0, x1, z1)]):
            bx(xs[0], xs[1], .0, .02, za, zb, wall, 0)

    # ---- furniture
    def put(o):
        kids.append(o)

    def table(x, y, tw, td, th, m, leg=.035, top=.03):
        bx(x - tw / 2, x + tw / 2, y - td / 2, y + td / 2, th - top, th, m, .006, along=0)
        for sx in (-1, 1):
            for sy in (-1, 1):
                bx(x + sx * (tw / 2 - leg) - leg / 2, x + sx * (tw / 2 - leg) + leg / 2, y + sy * (td / 2 - leg) - leg / 2, y + sy * (td / 2 - leg) + leg / 2, 0, th - top, m, .004)
        bx(x - tw / 2 + leg, x + tw / 2 - leg, y - td / 2 + leg * .7, y - td / 2 + leg * 1.2, th - top - .07, th - top, m, .003)

    def cabinet(x0, x1, y0, y1, z0, z1, m, doors=2, knob=None, drawers=0):
        bx(x0, x1, y0, y1, z0, z1, m, .006)
        n = max(1, doors)
        for i in range(n):
            a, c = x0 + (x1 - x0) * i / n, x0 + (x1 - x0) * (i + 1) / n
            k = max(1, drawers)
            for j in range(k):
                za, zb = z0 + (z1 - z0) * j / k, z0 + (z1 - z0) * (j + 1) / k
                bx(a + .008, c - .008, y0 - .016, y0, za + .010, zb - .010, m, .006, along=2 if not drawers else 0)
                kx = (a + c) / 2 if drawers else (c - .04 if i % 2 == 0 else a + .04)
                b.lathe([(.006, 0), (.006, .012), (.012, .016), (.012, .024), (0, .027)], knob or steel, 10, m=Matrix.Translation((kx, y0 - .016, (za + zb) / 2)) @ Matrix.Rotation(math.pi / 2, 4, 'X'))

    def chair(x, y, a, m, seat=None):
        M = Matrix.Translation((x, y, 0)) @ Matrix.Rotation(math.radians(a), 4, 'Z')
        bx(-.20, .20, -.20, .20, .42, .455, m, .008, m=M)
        if seat:
            bx(-.185, .185, -.185, .185, .455, .495, seat, .018, m=M)
        for sx in (-1, 1):
            bx(sx * .18 - .016, sx * .18 + .016, -.195, -.163, 0, .42, m, .004, m=M)
            bx(sx * .18 - .016, sx * .18 + .016, .163, .195, 0, .88, m, .004, m=M)
        for z in (.58, .70, .82):
            bx(-.17, .17, .170, .186, z, z + .05, m, .004, m=M)

    def things(x0, x1, y, z, room_, what, pack=.7):
        x = x0 + .02
        while x < x1 - .05:
            if r.random() > pack:
                x += r.uniform(.05, .14)
                continue
            k, sd, yy = r.choice(what), r.random(), y + r.uniform(-.015, .015)
            hh = min(room_, r.uniform(.17, .29))
            o = None
            if k == 'bottle':
                o, ww = (lambda X_: bottle(hh, hh * .13, r.choice(['#2e5a34', '#5a3018', '#9ab8b0', '#2a3a6a']), r.choice(['#e0d2b0', '#c83a30', '#e8e0d0']), r.choice(['sake', 'jug', 'wine', 'beer']), at=(X_, yy, z), seed=sd, **P)), hh * .28
            elif k == 'jar':
                hj = min(room_, r.uniform(.11, .18))
                o, ww = (lambda X_: jar(hj, hj * .36, [r.choice(['#d04a3a', '#e0a030', '#6a9a4a', '#d87a9a', '#e8d8b0', '#8a5a30'])], r.choice(['#a83028', '#c8a040', '#305a7a', '#d8d0c0']), at=(X_, yy, z), seed=sd, **P)), hj * .76
            elif k == 'pot':
                hj = min(room_, r.uniform(.10, .16))
                o, ww = (lambda X_: jar(hj, hj * .45, r.choice(['#6a4a34', '#3a4a5a', '#a8a090', '#7a8a6a']), kind='clay', at=(X_, yy, z), seed=sd, **P)), hj * .95
            elif k == 'books':
                ww = min(r.uniform(.12, .30), x1 - x - .02)
                if ww < .06:
                    break
                o = lambda X_: books(ww, min(room_, .22), .13, at=(X_, yy, z), seed=sd, **P)
            elif k == 'plant':
                o, ww = (lambda X_: potted_plant(min(room_, .24), .05, kind=r.choice(['bush', 'tall']), at=(X_, yy, z), seed=sd, **P)), .15
            elif k == 'tea':
                o, ww = (lambda X_: cup('tea', at=(X_, yy, z), seed=sd, **P)), .08
            elif k == 'glass':
                o, ww = (lambda X_: cup('glass', at=(X_, yy, z), seed=sd, **P)), .075
            elif k == 'bowl':
                n_ = r.randint(2, 4)
                o, ww = (lambda X_: [put(bowl(.06, .045, r.choice(['#7a2018', '#2a4a6a', '#d8d0c0', '#5a6a4a']), at=(X_, yy, z + q * .02), seed=q, **P)) for q in range(n_)] and None), .13
            elif k == 'box':
                bw, bh = r.uniform(.12, .28), min(room_, r.uniform(.10, .24))
                o, ww = (lambda X_: carton(bw, .18, bh, r.choice([None, '#c8553a', '#4a7a8a', '#d8a040', '#8a7a68']), at=(X_, yy, z), face=r.uniform(-6, 6), seed=sd, **P)), bw + .01
            elif k == 'teapot':
                o, ww = (lambda X_: teapot(min(.12, room_), at=(X_ - .02, yy, z), seed=sd, **P)), .19
            elif k == 'can':
                o, ww = (lambda X_: can(colour=r.choice(['#c02a24', '#2a6ab0', '#c8b070', '#6a7a70']), at=(X_, yy, z), face=r.uniform(-40, 40), seed=sd, **P)), .075
            else:
                break
            if x + ww > x1:
                break
            q = o(x + ww / 2)
            if q is not None:
                put(q)
            x += ww + r.uniform(.004, .05)

    def shelf(x0, x1, z, dep, room_, what, m=None, pack=.75, side=0):
        """side 0: on the back wall; -1 / 1: on a side wall (x0, x1 are then depths)"""
        m = m or wd
        if side == 0:
            bx(x0, x1, d - dep, d, z - .02, z, m, .004)
            for q in (x0 + .06, x1 - .06):
                b.prism([(-.008, 0), (.008, 0), (.008, -.10), (-.008, -.10)], .008, dk, 0, m=Matrix.Translation((q, d - .004, z - .02)))
            things(x0, x1, d - dep * .55, z, room_, what, pack)
        else:
            bx(*sorted((side * X, side * (X - dep))), x0, x1, z - .02, z, m, .004)
            n0 = len(kids)
            things(x0, x1, 0, z, room_, what, pack)
            for o in kids[n0:]:                                            # (laid along the wall)
                v = o.location.copy()
                o.location = (side * (X - dep * .55), v.x, v.z)
                o.rotation_euler.z = math.radians(-90 * side) + r.uniform(-.1, .1)

    def picture(x, z, pw, ph, side=0, k=None):
        if side == 0:
            put(framed_print(pw, ph, k, at=(x, d - .001, z), seed=r.random(), **P))
        else:
            put(framed_print(pw, ph, k, at=(side * (X - .001), x, z), face=-90 * side, seed=r.random(), **P))

    def door(x, dw=.72, dh=1.95, m=None, ajar=False):
        m = m or wood()
        bx(x - dw / 2 - .05, x + dw / 2 + .05, d - .025, d, 0, dh + .05, dk, .006)
        bx(x - dw / 2, x + dw / 2, d - .045, d - .02, .01, dh, m, .005, along=2)
        for za, zb in ((.12, .85), (1.0, dh - .14)):
            bx(x - dw / 2 + .11, x + dw / 2 - .11, d - .055, d - .04, za, zb, m, .012, along=2)
        b.lathe([(.008, 0), (.008, .03), (.022, .036), (.022, .055), (0, .06)], bare_metal('#b8925a'), 14, m=Matrix.Translation((x + dw / 2 - .06, d - .045, .95)) @ Matrix.Rotation(math.pi / 2, 4, 'X'))

    def cushion(x, y, z, sw, sd_, c, hh=.07):
        bx(x - sw / 2, x + sw / 2, y - sd_ / 2, y + sd_ / 2, z, z + hh, cloth(c), min(hh * .45, .035), .008)
    warm = ['#a83a30', '#c87a3a', '#3a5a6a', '#5a6a44', '#7a4a6a', '#c8a058']
    lamp_kind, lx, ly, drop = r.choice(['enamel', 'paper', 'bulb']), r.uniform(-.15, .15) * w, d * r.uniform(.40, .55), h * .24
    if kind in ('kitchen', 'laundry'):
        m = r.choice([painted_wood('#6a8a88', streaks=0, splash=0), painted_wood('#c8b890', streaks=0, splash=0), wd, painted_wood('#a85a48', streaks=0, splash=0)])
    if kind == 'kitchen':
        cabinet(-X, X, d - .55, d, 0, .84, m, max(2, round(w / .45)), drawers=1)
        bx(-X, X, d - .58, d, .84, .88, r.choice([steel, stone('#8a8480', splash=0), wd2]), .006, along=0)
        zt = d - .006
        n = round(w / .15)
        for i in range(n):
            for j in range(4):
                bx(-X + w * i / n + .0015, -X + w * (i + 1) / n - .0015, zt - .006, zt + .005, .88 + j * .15 + .0015, 1.03 + j * .15 - .0015, white, .002)
        sx = r.choice((-1, 1))
        cabinet(*sorted((sx * X, sx * X * .05)), d - .33, d, 1.55, h - .12, m, 2)
        # the hob, its pan and its kettle; the sink and its tap
        bx(-sx * X * .55 - .26, -sx * X * .55 + .26, d - .50, d - .10, .88, .90, black, .006)
        for q in (-.13, .13):
            b.lathe([(.06, 0), (.085, 0), (.085, .012), (.06, .012), (.06, 0)], dk, 20, m=Matrix.Translation((-sx * X * .55 + q, d - .30, .90)))
        b.lathe([(0, 0), (.10, 0), (.12, .05), (.115, .05), (.096, .006), (0, .006)], black, 26, m=Matrix.Translation((-sx * X * .55 - .13, d - .30, .912)))
        b.tube([(-sx * X * .55 - .13, d - .41, .955), (-sx * X * .55 - .13, d - .60, .975)], .010, black, 8)
        put(teapot(.15, r.choice(['#a83028', '#c8c8c4', '#3a5a6a']), at=(-sx * X * .55 + .13, d - .30, .912), **P))
        bx(sx * X * .5 - .22, sx * X * .5 + .22, d - .46, d - .12, .878, .886, black, .004)
        b.tube(smooth_path([(sx * X * .5, d - .08, .88), (sx * X * .5, d - .08, 1.10), (sx * X * .5, d - .16, 1.16), (sx * X * .5, d - .25, 1.08)], 6), .011, steel, 10)
        shelf(*sorted((-sx * X, -sx * X * .05)), 1.50, .20, .26, ('bowl', 'jar', 'tea', 'pot', 'glass', 'bottle'))
        things(-X + .05, X - .05, d - .09, .88, .30, ('bottle', 'jar', 'pot', 'tea'), .30)
        for i in range(4):                                               # ladles on their rail
            x = -sx * X * .5 - .18 + i * .12
            b.tube([(x, d - .03, 1.44), (x, d - .035, 1.24)], .004, steel, 6)
            b.lathe([(0, 0), (.022, .004), (.030, .018), (.028, .018), (.02, .006), (0, .003)], steel, 14, m=Matrix.Translation((x, d - .045, 1.215)))
        b.tube([(-sx * X * .5 - .24, d - .03, 1.45), (-sx * X * .5 + .24, d - .03, 1.45)], .006, steel, 8)
        if d > 1.5:
            table(sx * X * .35, d * .30, min(.8, w * .4), .55, .72, wd)
            things(sx * X * .35 - .3, sx * X * .35 + .3, d * .30, .72, .25, ('bowl', 'tea', 'plant', 'teapot'), .8)
            chair(sx * X * .35 - .1, d * .30 + .42, 180 + r.uniform(-15, 15), wd)
        for t in (-1, 1):
            shelf(.25, d - .65, r.uniform(1.25, 1.5), .17, .25, ('jar', 'bottle', 'plant', 'pot'), side=t) if d > 1.3 else None
    elif kind == 'bedroom':
        t = r.choice((-1, 1))
        bl, bw = min(1.9, w - .1), min(1.0, d * .52)
        m = wood()
        bx(-X + .04, -X + .04 + bl, d - bw - .03, d - .03, .18, .34, m, .012)
        for q in ((-X + .02, -X + .06),) if t < 0 else ((-X + bl + .02, -X + bl + .06),):
            bx(q[0], q[1], d - bw - .05, d - .01, .0, .88, m, .014)
        bx(-X + .07, -X + bl + .01, d - bw, d - .05, .34, .50, cloth('#d8d0c4'), .05)
        c = r.choice(warm)
        k0, k1 = (-X + .45, -X + bl + .03) if t < 0 else (-X + .05, -X + bl - .42)
        b.sheet(lambda u, v: (k0 + (k1 - k0) * u, d - bw - .05 + (bw - .0) * v, .53 - .30 * np.clip(.13 - v, 0, 1) / .13 + .014 * np.sin(u * 17 + 3 * v) * np.sin(v * 9 + u * 4)), 34, 24, cloth(c), .02)
        cushion((-X + .28) if t < 0 else (-X + bl - .24), d - bw * .5 - .03, .50, .38, bw * .62, '#e8e0d4', .12)
        nx = (X - .24) if bl < w - .5 else -t * (X - .24)
        if bl < w - .45:
            cabinet(X - .44, X - .04, d - .40, d - .02, 0, .50, m, 1, drawers=2)
            put(books(.10, .17, .12, at=(X - .32, d - .2, .50), seed=seed, **P))
            b.lathe([(.05, 0), (.055, .006), (.012, .02), (.010, .16), (0, .16)], ceramic(r.choice(warm)), 20, m=Matrix.Translation((X - .17, d - .2, .50)))
            b.lathe([(.10, .15), (.065, .30)], washi('#ffd8a0', 1.0, (.05, .7)), 24, m=Matrix.Translation((X - .17, d - .2, .50)))
            b.light((X - .17, d - .2, .72), 5, lamp_col, .05)
        picture(r.uniform(-.2, .2) * w, 1.45, .46, .36)
        shelf(-X + .1, X * .2, 1.85, .18, .26, ('books', 'plant', 'box', 'pot'))
        # a wardrobe on one side, clothes on pegs on the other
        cabinet(*sorted((-t * X, -t * (X - .48))), .25, min(1.15, d - bw - .1), 0, 1.9, m, 2) if d - bw > .75 else None
        for i in range(3):
            y = .22 + i * .16
            if y < d - bw - .05:
                b.sheet(lambda u, v: (t * (X - .03 - .05 * np.sin(v * 3)), y - .07 + .14 * u + .01 * np.sin(v * 9), 1.62 - .62 * v + .0 * u - t * 0), 6, 10, cloth(r.choice(warm)), .03)
        picture(d * .45, 1.55, .3, .4, side=t)
        bx(-X * .6, X * .6, .12, d - bw - .12, 0, .012, cloth(r.choice(warm)), .004)
    elif kind in ('tatami', 'dining'):
        low = kind == 'tatami'
        tw, th = min(1.0, w * .5), .34 if low else .72
        table(0, d * .46, tw, .62, th, wd, .05)
        things(-tw / 2 + .08, tw / 2 - .05, d * .46, th, .22, ('teapot', 'tea', 'tea', 'bowl', 'plant'), .8)
        put(plate(.09, food=r.choice(['onigiri', 'skewers', 'gyoza', 'fish']), at=(tw * .22, d * .46 - .17, th), seed=seed, **P))
        cs = r.choice(warm)
        for x, y, a in ((-tw / 2 - .30, d * .46, 90), (tw / 2 + .30, d * .46, -90), (0, d * .46 + .52, 180 * (not low))):
            if abs(x) < X - .18 and y < d - .22:
                cushion(x, y, 0, .46, .46, cs) if low else chair(x, y, a + (0 if y > d * .5 else 0) + r.uniform(-8, 8), wd, cloth(cs))
        if low:                                                          # the alcove: a scroll, a vase, a raised floor; paper doors
            t = r.choice((-1, 1))
            a0, a1 = sorted((t * X, t * X * .12))
            bx(a0, a1, d - .30, d, 0, .12, dk, .006)
            bx(t * X * .12 - .05, t * X * .12 + .05, d - .32, d - .22, 0, h, wood('#3e2618'), .010)
            bx((a0 + a1) / 2 - .17, (a0 + a1) / 2 + .17, d - .010, d - .004, .75, 1.75, cardboard('#d8ccb0', vary=.05), .001)
            bx((a0 + a1) / 2 - .13, (a0 + a1) / 2 + .13, d - .0125, d - .010, .92, 1.58, cardboard('#efe6d0', vary=.04), 0)
            b.text(r.choice(['和', '静', '夢', '道', '月']), .20, fabric('#16120f', thin=0), ((a0 + a1) / 2, d - .0127, 1.26), 0, 0, .003)
            put(potted_plant(.45, .07, kind='bonsai', pot='#3a4a5a', at=((a0 + a1) / 2 - .05, d - .16, .12), seed=seed, **P))
            q0, q1 = sorted((-t * X, t * X * .12 - .06 * t))
            for i in range(2):                                           # sliding paper doors, lattice in relief
                a, c = q0 + (q1 - q0) * i / 2, q0 + (q1 - q0) * (i + 1) / 2
                y = d - .05 + .02 * i
                bx(a, c, y + .010, y + .014, .10, 1.85, cardboard('#dcd2bc', vary=.06), 0)
                for x in (a + .015, c - .015):
                    bx(x - .015, x + .015, y, y + .02, .04, 1.88, dk, .003)
                for k in range(8):
                    z = .10 + 1.75 * k / 7
                    bx(a, c, y + .002, y + .014, z - .006, z + .006, dk, .001)
                for k in range(1, 4):
                    bx(a + (c - a) * k / 4 - .005, a + (c - a) * k / 4 + .005, y + .003, y + .014, .10, 1.85, dk, .001)
            bx(-X, X, d - .06, d, 1.88, 1.94, dk, .004)
            lamp_kind = 'paper'
        else:
            cabinet(-X + .05, X * .15, d - .36, d, 0, .82, wd, 3)
            shelf(-X + .05, X * .15, 1.35, .22, .28, ('bowl', 'glass', 'pot', 'bottle', 'teapot'))
            things(-X + .08, X * .10, d - .18, .82, .3, ('pot', 'plant', 'bottle', 'books'), .7)
            picture(X * .58, 1.45, .40, .50)
        for t in (-1, 1):
            picture(d * r.uniform(.3, .5), 1.5, .32, .42, side=t)
        put(potted_plant(.55, .11, kind='bush', at=(-X + .26, .34, 0), seed=seed + .1, **P))
        b.lathe([(0, 0), (.15, 0), (.17, .02), (.17, .06), (0, .06)], wd, 24, m=Matrix.Translation((X - .25, .35, 0))) if not low else None
    elif kind in ('office', 'library', 'music'):
        t = r.choice((-1, 1))
        if kind == 'library':
            for a, c in ((-X + .02, -.02), (.0, X - .02)):
                bx(a, c, d - .012, d, 0, 2.05, wd, 0)
                for x in (a, c - .025):
                    bx(x, x + .025, d - .26, d, 0, 2.08, wd, .004)
                for k in range(6):
                    z = .06 + k * .36
                    bx(a, c, d - .26, d, z - .022, z, wd, .003)
                    if k < 5:
                        things(a + .03, c - .03, d - .14, z, .30, ('books', 'books', 'books', 'books', 'pot', 'plant'), .93)
            for tt in (-1, 1):
                for z in (.95, 1.35, 1.75):
                    shelf(.25, d - .30, z, .19, .30, ('books', 'books', 'books', 'box', 'pot'), pack=.9, side=tt)
        dx, dw_ = (0, min(1.25, w * .62)) if kind == 'library' else (-t * (X - min(1.3, w * .6) / 2 - .04), min(1.3, w * .6))
        if kind != 'music':
            dy = d * .42 if kind == 'library' else d - .36
            table(dx, dy, dw_, .58, .73, wd)
            cabinet(dx + dw_ / 2 - .40, dx + dw_ / 2 - .05, dy - .25, dy + .25, .05, .69, wd, 1, drawers=3)
            put(books(.22, .22, .15, at=(dx - dw_ / 2 + .16, dy + .1, .73), seed=seed, **P))
            # the desk lamp: a jointed arm
            X_, Y_ = dx + dw_ / 2 - .14, dy + .12
            c = painted_metal(r.choice(['#a83028', '#2e5a5a', '#c8a040', '#2a2c30']), coat=.5, streaks=0, splash=0)
            b.lathe([(0, 0), (.07, 0), (.07, .014), (.012, .022), (0, .022)], c, 22, m=Matrix.Translation((X_, Y_, .73)))
            b.tube([(X_, Y_, .745), (X_ - .05, Y_ + .02, .98), (X_ - .20, Y_ - .06, 1.12)], .007, c, 8)
            b.lathe([(.075, -.07), (.045, -.01), (.018, .01), (0, .012)], c, 20, m=Matrix.Translation((X_ - .22, Y_ - .07, 1.10)))
            b.lathe([(0, -.062), (.03, -.05), (.03, -.02), (0, -.015)], emissive('#ffe6b8', 2.5), 12, m=Matrix.Translation((X_ - .22, Y_ - .07, 1.10)))
            b.light((X_ - .22, Y_ - .07, 1.02), 6, lamp_col, .04)
            for i in range(3):                                           # papers
                bx(dx - .16 + i * .05, dx + .05 + i * .05, dy - .2, dy + .08, .7305 + i * .001, .7312 + i * .001, cardboard('#e8e4d8', vary=.03), 0, m=None)
            put(cup('tea', at=(dx + .16, dy - .12, .73), seed=seed, **P))
            chair(dx, dy - .50 if kind != 'library' else dy + .48, 0 if kind == 'library' else 180, wood(), cloth(r.choice(warm)))
        if kind == 'office':
            # a screen in volume, its keyboard; a board of notes; files
            bx(dx - .25, dx + .25, dy + .10, dy + .135, .86, 1.17, black, .008)
            sc_ = r.choice(['#3a7ad0', '#40b090', '#d8d0c0', '#8a5ad0'])
            bx(dx - .235, dx + .235, dy + .0975, dy + .0995, .875, 1.155, emissive(sc_, .8), 0)
            for i in range(6):
                q = r.uniform(.10, .36)
                bx(dx - .215, dx - .215 + q, dy + .0965, dy + .0975, 1.11 - i * .036, 1.125 - i * .036, emissive('#ffffff', .7), 0)
            bx(dx - .03, dx + .03, dy + .12, dy + .14, .74, .90, black, .004)
            bx(dx - .11, dx + .11, dy + .04, dy + .20, .73, .742, black, .005)
            bx(dx - .20, dx + .20, dy - .16, dy - .03, .73, .748, black, .005)
            for i in range(11):
                for j in range(4):
                    bx(dx - .19 + i * .0345, dx - .162 + i * .0345, dy - .152 + j * .029, dy - .128 + j * .029, .748, .755, plastic('#3a3c44', grime=0), .002)
            bx(-.35, .45, d - .016, d, 1.32, 1.90, wood('#a8743a'), .006)
            for i in range(9):
                x, z = -.30 + (i % 5) * .15 + r.uniform(-.02, .02), 1.40 + (i // 5) * .24 + r.uniform(-.02, .02)
                bx(x, x + .10, d - .019, d - .016, z, z + r.uniform(.08, .15), cardboard(r.choice(['#e8d870', '#e8e4d8', '#d89a8a', '#9ac0c8']), vary=.03), 0)
            cabinet(*sorted((t * X, t * (X - .45))), d - .42, d - .01, 0, 1.25, painted_metal('#6a7a78', streaks=0, splash=0), 1, drawers=4)
            put(potted_plant(.45, .08, kind='tall', at=(t * (X - .22), d - .2, 1.25), seed=seed, **P))
            shelf(.3, d - .7, 1.5, .2, .3, ('books', 'box', 'books', 'plant'), side=-t) if d > 1.3 else None
            picture(d * .4, 1.5, .34, .46, side=t)
        if kind == 'music':                                             # an upright piano, records, a guitar on its stand
            m = varnished_wood(r.choice(['#1c1412', '#4a2416']), coat=.9, streaks=0, splash=0)
            a, c = -min(1.35, w - .3) / 2, min(1.35, w - .3) / 2
            bx(a, c, d - .36, d - .02, 0, 1.18, m, .012)
            bx(a, c, d - .62, d - .36, .60, .72, m, .010)
            bx(a - .01, c + .01, d - .40, d, 1.18, 1.21, m, .008)
            n = int((c - a - .10) / .0235)
            for i in range(n):
                x = a + .05 + i * .0235
                bx(x + .0006, x + .0229, d - .60, d - .46, .72, .735, ceramic('#e8e4d8', grime=.1), .0015)
                if i % 7 in (0, 1, 3, 4, 5):
                    bx(x + .0165, x + .0300, d - .555, d - .46, .735, .747, black, .002)
            for x in (a + .04, c - .04):
                bx(x - .03, x + .03, d - .60, d - .54, 0, .60, m, .01)
            bx(-.20, .20, d - .385, d - .375, .82, 1.05, cardboard('#e8e0cc'), .001)
            for i in range(5):
                bx(-.18, .18, d - .3865, d - .385, .86 + i * .038, .8625 + i * .038, black, 0)
            bx(-.24, .24, d - 1.02, d - .72, .44, .50, cloth(r.choice(warm)), .02)
            for sx in (-1, 1):
                for y in (d - 1.0, d - .76):
                    bx(sx * .21 - .015, sx * .21 + .015, y, y + .03, 0, .44, m, .003)
            things(a + .05, c - .05, d - .19, 1.21, .30, ('plant', 'books', 'pot'), .5)
            for i in range(3):                                           # sleeves on the wall
                picture(-.5 + i * .5, 1.72, .30, .30, k=r.choice(['sun', 'wave', 'cat', 'flowers', 'fuji']))
            gx, gy = t * (X - .32), d * .45
            M = Matrix.Translation((gx, gy, .08)) @ xform(rz=-60 * t, rx=-12)
            g_ = varnished_wood('#b8702e', coat=.9, streaks=0, splash=0)
            for (z, rr) in ((.19, .19), (.50, .145)):
                b.lathe([(0, 0), (rr, 0), (rr, .09), (0, .09)], g_, 32, m=M @ Matrix.Translation((0, 0, z)) @ Matrix.Rotation(math.pi / 2, 4, 'X'))
            b.lathe([(0, 0), (.045, 0), (.045, .002), (0, .002)], black, 22, m=M @ Matrix.Translation((0, -.0905, .44)) @ Matrix.Rotation(math.pi / 2, 4, 'X'))
            bx(-.026, .026, -.105, -.075, .55, 1.08, dk, .006, m=M)
            bx(-.036, .036, -.098, -.075, 1.08, 1.24, dk, .006, m=M)
            bx(-.06, .06, -.104, -.09, .17, .195, dk, .003, m=M)
            for i in range(6):
                b.tube([(-.016 + i * .0064, -.107, .18), (-.016 + i * .0064, -.107, 1.10)], .0008, steel, 4, m=M)
            shelf(.25, d - .65, 1.25, .2, .3, ('books', 'box', 'books'), side=-t) if d > 1.3 else None
    elif kind in ('storage', 'workshop'):
        if kind == 'storage':
            for a, c in ((-X + .03, -.03), (.03, X - .03)):
                for x in (a, c):
                    for y in (d - .42, d - .04):
                        bx(x - .018, x + .018, y - .018, y + .018, 0, 2.0, galvanised(streaks=0, splash=0), .002)
                for k in range(4):
                    z = .18 + k * .52
                    bx(a, c, d - .44, d - .02, z - .025, z, wd2, .004, along=0)
                    things(a + .04, c - .04, d - .24, z, .44, ('box', 'box', 'bottle', 'jar', 'pot', 'can', 'box'), .88)
            for i in range(3):
                x, y = r.uniform(-X + .3, X - .3), r.uniform(.3, max(.4, d - .8))
                put(r.choice([crate, carton])(at=(x, y, 0), face=r.uniform(-25, 25), seed=i, **P))
            for t in (-1, 1):
                shelf(.2, d - .5, 1.3, .22, .35, ('box', 'jar', 'bottle', 'can'), side=t) if d > 1.2 else None
            lamp_kind = 'bulb'
        else:
            table(0, d - .34, w - .12, .62, .86, wood('#8a6238'), .07, .06)
            bx(-X + .1, X - .1, d - .020, d, 1.02, 1.95, surface('pegboard', (.30, .20, .11), vary=.2, streaks=0, splash=0), .004)
            x = -X + .2
            while x < X - .2:                                            # tools hung up, each in volume
                k, z = r.choice(['saw', 'hammer', 'pliers', 'driver', 'square', 'coil']), r.choice([1.62, 1.28])
                M = Matrix.Translation((x, d - .024, z))
                hd = plastic(r.choice(['#c83a28', '#d8a030', '#2a5a8a']), grime=.4, streaks=0, splash=0)
                if k == 'saw':
                    b.prism([(-.06, .10), (.03, .12), (.05, -.22), (.03, -.22)], .003, steel, 0, m=M)
                    b.prism([(-.065, .09), (.035, .11), (.03, .21), (-.05, .20)], .02, wood('#8a5a30'), .004, m=M)
                elif k == 'hammer':
                    bx(-.011, .011, -.022, -.004, -.20, .10, wood('#a87840'), .005, m=M)
                    bx(-.055, .05, -.030, .0, .09, .125, steel, .006, m=M)
                elif k == 'driver':
                    b.cyl((0, -.016, -.16), .004, .16, steel, seg=8, m=M)
                    b.cyl((0, -.016, 0), .014, .10, hd, seg=10, m=M)
                elif k == 'pliers':
                    for q in (-1, 1):
                        b.tube([(q * .035, -.012, -.15), (q * .03, -.012, -.05), (q * .006, -.012, .02), (-q * .010, -.012, .08)], [.009, .009, .010, .005], hd, 8, m=M)
                elif k == 'square':
                    bx(-.01, .01, -.008, 0, -.18, .10, steel, .001, m=M)
                    bx(-.01, .14, -.016, 0, .08, .11, wood('#6a4424'), .003, m=M)
                else:
                    for q in range(4):
                        b.tube([(.07 * math.cos(a_), -.014 - q * .006, .07 * math.sin(a_)) for a_ in np.linspace(0, 2 * math.pi, 21)[:-1]], .005, hd, 6, closed=True, m=M)
                x += r.uniform(.15, .24)
            things(-X + .1, X - .1, d - .20, .86, .30, ('jar', 'can', 'box', 'pot', 'jar'), .55)
            bx(.1, .28, d - .58, d - .44, .86, 1.0, painted_metal('#2e5a6a', streaks=0, splash=0), .012)          # a vice
            b.cyl((.19, d - .66, .93), .012, .12, steel, axis='Y', seg=12)
            put(stool(.55, .15, at=(-.15, d - .95, 0), **P)) if d > 1.3 else None
            bx(-X + .1, -X + .6, .2, .5, 0, .30, wood('#9a7248'), .006)
            for i in range(6):                                           # planks leaning in the corner
                bx(X - .10 - i * .045, X - .07 - i * .045, d * .35, d * .35 + .14, 0, r.uniform(1.3, 2.1), wood(), .003, .003, 2, m=Matrix.Translation((0, d * .1, 0)) @ xform(rx=-5))
            for t in (-1, 1):
                shelf(.2, d - .75, 1.45, .2, .32, ('can', 'jar', 'box', 'can'), side=t) if d > 1.3 else None
            lamp_kind = 'enamel'
    elif kind == 'bathroom':
        t = r.choice((-1, 1))
        a, c = sorted((t * X, t * (X - min(1.45, w * .68))))
        y0, y1 = d - .72, d - .01                                         # the tub, hollow, its water
        for q in ((a, c, y0, y0 + .07), (a, c, y1 - .07, y1), (a, a + .07, y0, y1), (c - .07, c, y0, y1)):
            bx(*q, 0, .56, white, .02)
        bx(a, c, y0, y1, 0, .12, white, .01)
        b.sheet(lambda u, v: (a + .05 + u * (c - a - .1), y0 + .05 + v * (y1 - y0 - .1), .46 + .0 * u), 1, 1, surface('bath', (.35, .62, .62), vary=.02, rough=.05, bump=.1, wear=0, grime=0, streaks=0, splash=0, coat=1), edge=False)
        b.tube(smooth_path([((a + c) / 2, d - .02, .78), ((a + c) / 2, d - .12, .80), ((a + c) / 2, d - .17, .72)], 6), .014, steel, 10)
        for q in (-.10, .10):
            b.lathe([(.008, 0), (.008, .03), (.026, .035), (.026, .05), (0, .053)], steel, 14, m=Matrix.Translation(((a + c) / 2 + q, d - .006, .82)) @ Matrix.Rotation(math.pi / 2, 4, 'X'))
        bxw = -t * X * .62                                                # the basin, its mirror and its small shelf
        b.lathe([(.07, 0), (.06, .02), (.045, .1), (.05, .62), (.10, .70)], white, 24, m=Matrix.Translation((bxw, d - .24, 0)))
        b.lathe([(0, .74), (.14, .74), (.20, .80), (.215, .86), (.20, .86), (.17, .80), (0, .765)][0:5] + [(.19, .865), (.16, .80), (0, .775)], white, 32, m=Matrix.Translation((bxw, d - .24, 0)))
        b.tube(smooth_path([(bxw, d - .04, .86), (bxw, d - .05, .98), (bxw, d - .16, .97)], 5), .010, steel, 10)
        bx(bxw - .22, bxw + .22, d - .03, d - .001, 1.15, 1.72, wd, .008)
        bx(bxw - .19, bxw + .19, d - .034, d - .03, 1.18, 1.69, surface('mirror', (.8, .82, .82), metal=1.0, rough=.03, rough_var=0, vary=0, bump=0, wear=0, grime=.1, streaks=0, splash=0), 0)
        bx(bxw - .20, bxw + .20, d - .13, d - .001, 1.05, 1.065, white, .003)
        things(bxw - .18, bxw + .18, d - .07, 1.065, .15, ('glass', 'jar', 'tea'), .9)
        for i in range(2):                                               # towels on a rail; a stool, a pail; a mat
            b.sheet(lambda u, v: (t * (X - .055 - .012 * np.sin(u * 9 + i)), .22 + i * .30 + .24 * u, 1.35 - .55 * v), 10, 6, cloth(r.choice(['#d8d0c8', '#c88a7a', '#7a9aa8', '#d8c070'])), .012)
        b.tube([(t * (X - .05), .18, 1.36), (t * (X - .05), .80, 1.36)], .008, steel, 8)
        put(stool(.28, .15, at=(-t * .2, d - 1.0, 0), **P)) if d > 1.3 else None
        b.lathe([(0, .004), (.10, 0), (.13, .20), (.135, .20), (.135, .21), (.12, .21), (.095, .01), (0, .012)], wood('#c89a60'), 26, m=Matrix.Translation((-t * .55, d - .95, 0)))
        bx(-.35, .30, .25, .65, 0, .018, cloth('#8ab0b0'), .008)
        picture(d * .5, 1.5, .3, .4, side=-t, k='wave')
        lamp_kind = 'paper'
    elif kind == 'stairs':
        t = r.choice((-1, 1))
        n = 9
        for i in range(n):                                               # a flight going up along the back wall, its banister
            a, c = sorted((t * (-X + .15 + i * (w - .2) / n), t * (-X + .15 + (i + 1) * (w - .2) / n)))
            z = (i + 1) * .19
            bx(a - .02 * (t < 0), c + .02 * (t > 0), d - .80, d - .01, z - .035, z, wd, .006, along=1)
            bx(a, c, d - .78, d - .01, 0 if i < 5 else z - .5, z - .035, wall, 0)
            x = (a + c) / 2
            b.cyl((x, d - .76, z), .012, .80, wd2, seg=10)
        p0, p1 = t * (-X + .15 + .5 * (w - .2) / n), t * (-X + .15 + (n - .5) * (w - .2) / n)
        b.tube([(p0, d - .76, .19 + .80), (p1, d - .76, n * .19 + .80)], .028, wd, 12)
        bx(p0 - .045, p0 + .045, d - .805, d - .715, 0, 1.14, wd, .01)
        cabinet(*sorted((-t * X, -t * (X - .36))), .2, .9, 0, .85, wood(), 2)
        put(potted_plant(.45, .08, kind='tall', at=(-t * (X - .18), .55, .85), seed=seed, **P))
        for i in range(3):
            picture(t * (-X * .55 + i * w * .30), 1.55 + i * .22, .26, .34)
        for i, q in enumerate(r.sample(warm, 3)):                        # coats, an umbrella stand, shoes
            b.sheet(lambda u, v: (t * (X - .05 - .05 * np.sin(v * 3)), .25 + i * .2 + .17 * u + .01 * np.sin(v * 8), 1.62 - .85 * v), 6, 10, cloth(q), .035)
        b.lathe([(0, .005), (.09, 0), (.10, .42), (.094, .42), (.085, .01), (0, .012)], ceramic('#3a5a6a'), 24, m=Matrix.Translation((t * (X - .18), 1.0 if d > 1.9 else .9, 0)))
        for q in (-.03, .035):
            b.tube([(t * (X - .18) + q, .9 if d <= 1.9 else 1.0, .02), (t * (X - .18) + q * 1.6, .93 if d <= 1.9 else 1.03, .78)], [.012, .022], cloth(r.choice(warm)), 8)
        for i in range(4):
            x = -.3 + i * .16
            b.sheet(lambda u, v: (x + (u - .5) * .085 * (1 - .25 * (v > .8)), .30 + .25 * v, .05 * np.sin(np.pi * np.clip(u, 0, 1)) ** .5 * (1 - .4 * v)), 8, 8, surface('shoe', (.12, .07, .05), rough=.4, vary=.1, coat=.4), .006)
        bx(-X * .6, X * .6, .15, d - .95, 0, .012, cloth(r.choice(warm)), .004)
    elif kind == 'laundry':
        for i, x in enumerate(np.linspace(-X + .34, X - .34, max(2, int(w / .68)))):
            bx(x - .30, x + .30, d - .60, d - .01, 0, .86, white if i % 2 == 0 else painted_metal('#c8ccd0', streaks=0, splash=0), .02)
            M = Matrix.Translation((x, d - .60, .45)) @ Matrix.Rotation(math.pi / 2, 4, 'X')
            b.lathe([(.20, 0), (.205, .012), (.20, .025), (.16, .028), (.155, .010)], steel, 36, m=M)
            b.lathe([(.157, .012), (.10, .034), (0, .040)], glass(dirt=0), 28, m=M)
            b.lathe([(0, -.16), (.15, -.15), (.155, .005)][::-1], steel, 28, m=M)
            for q in range(3):
                b.lathe([(0, 0), (.06, .01), (.07, .04), (.04, .07), (0, .075)], cloth(r.choice(warm + ['#d8d0c8'])), 12, m=Matrix.Translation((x - .06 + q * .06, d - .52, .32 + .02 * q)))
            bx(x - .28, x + .28, d - .612, d - .60, .74, .84, black, .004)
            b.lathe([(.022, 0), (.022, .018), (0, .020)], steel, 16, m=Matrix.Translation((x + .16, d - .612, .79)) @ Matrix.Rotation(math.pi / 2, 4, 'X'))
            bx(x - .22, x - .08, d - .6135, d - .612, .775, .805, emissive('#60e0a0', .8), 0)
        shelf(-X + .05, X - .05, 1.30, .26, .32, ('box', 'jar', 'bottle', 'can', 'pot'), pack=.8)
        shelf(-X + .05, X * .3, 1.75, .26, .32, ('box', 'box', 'plant', 'jar'), pack=.7)
        y = d * .42                                                        # a line of washing
        b.tube([(-X, y, 1.95), (0, y, 1.90), (X, y, 1.95)], .004, rubber(), 6)
        for i in range(max(2, int(w / .45))):
            x = -X + .30 + i * .42
            c, L = r.choice(warm + ['#d8d0c8', '#d8d0c8']), r.uniform(.35, .6)
            b.sheet(lambda u, v: (x - .16 + .32 * u, y + .018 * np.sin(u * 7 + i) * v, 1.915 - L * v), 12, 8, fabric(c, thin=.3), .006)
        b.lathe([(0, .005), (.17, 0), (.21, .26), (.215, .27), (.20, .27), (.16, .01), (0, .012)], surface('wicker', (.42, .28, .14), grain='weave', scale=.3, vary=.5, bump=1.0, streaks=0, splash=0), 30, m=Matrix.Translation((-X + .35, .45, 0)))
        for i in range(4):
            b.lathe([(0, 0), (.07, .01), (.08, .05), (.04, .09), (0, .095)], cloth(r.choice(warm + ['#e0d8d0'])), 12, m=Matrix.Translation((-X + .35 + .07 * math.cos(i * 1.6), .45 + .07 * math.sin(i * 1.6), .22)))
        picture(d * .5, 1.5, .3, .4, side=1)
    # ---- its lamp
    lr = min(.15, w * .07)
    if kind == 'bathroom':
        b.lathe([(.10, 0), (.10, -.03), (.13, -.04), (.13, -.10), (.08, -.16), (0, -.18)][::-1], washi('#fff0d0', 1.1, (.2, .7)), 28, m=Matrix.Translation((lx, ly, h)))
        lz = h - .24
    else:
        put(pendant(drop, lr, lamp_kind, r.choice(['#26403c', '#a83028', '#2a3a5a', '#c8b890']), 0, at=(lx, ly, h), **P))
        lz = h - drop - lr * .5 - .03
    W_ = (watts or 62.0 * (w * d * h / 7.5) ** .67)
    b.light((lx, ly, lz), W_, lamp_col, .07)
    b.light((0, d * .25, h - .10), W_ * .22, lamp_col, (w * .6, d * .4), 'AREA', to=(0, .25, -1))                 # (what the ceiling sends back)
    ob = b.done(at, face, coll)
    bpy.context.view_layer.update()
    for k in kids:
        k.parent = ob
    ob['kit_room'], ob['kit_size'] = kind, (w, d, h)
    return ob


def shoji_door(w, h, panels=2, cols=3, rows=6, wood=None, paper=None, skirt=0.28, strength=1.0, depth=0.10, lamp=True, at=(0, 0, 0),
               face='-Y', seed=0, coll=None, name='shoji_door', open_=0.0):
    """sliding doors of paper on a lattice, lit from inside, a boarded skirt at the foot (skirt: its share of the height).
    paper: a poster box, a hex colour or a material; open_: how far the last leaf (< 0: the first) is slid behind the others (0..1)"""
    b = Build(name, seed)
    wm = _mat(wood, lambda c: varnished_wood(c or '#4a2a1c'))
    pm = paper if isinstance(paper, bpy.types.Material) else washi(paper, strength)
    x0, x1, fw = -w / 2, w / 2, 0.06
    b.box(x0, x0 + fw, -.03, depth, 0, h, wm, .005)
    b.box(x1 - fw, x1, -.03, depth, 0, h, wm, .005)
    b.box(x0 - .04, x1 + .04, -.045, depth, h - fw, h + .03, wm, .006)
    b.box(x0, x1, -.05, depth, 0, .035, wm, .006)
    b.box(x0 + fw, x1 - fw, -.034, -.028, .030, .040, bare_metal('#8a7a55'), .001)
    pw = (w - 2 * fw) / panels
    zb, zt = .04, h - fw - .004
    for i in range(panels):
        yo = 0.0 + (.038 if i % 2 else 0)
        a, c = x0 + fw + i * pw - (.016 if i else 0), x0 + fw + (i + 1) * pw + (.016 if i < panels - 1 else 0)
        if open_ and i == (panels - 1 if open_ > 0 else 0):
            a, c = a - open_ * pw * .92, c - open_ * pw * .92
            yo = .038
        s = .042
        b.box(a, a + s, yo, yo + .032, zb, zt, wm, .004)
        b.box(c - s, c, yo, yo + .032, zb, zt, wm, .004)
        zs = zb + (zt - zb) * skirt
        for z0, z1 in ((zt - s, zt), (zb, zb + s * 1.3), (zs - s / 2, zs + s / 2)):
            b.box(a + s, c - s, yo, yo + .032, z0, z1, wm, .004)
        n = max(2, round((c - a - 2 * s) / .10))
        for k in range(n):                                              # the skirt's boards
            q0, q1 = a + s + (c - a - 2 * s) * k / n, a + s + (c - a - 2 * s) * (k + 1) / n
            b.box(q0 + .001, q1 - .001, yo + .009, yo + .024, zb + s * 1.2, zs - s * .4, wm, .003, .0006, 2)
        A, C, Z0, Z1 = a + s, c - s, zs + s / 2, zt - s
        for k in range(1, cols):
            x = A + (C - A) * k / cols
            b.box(x - .006, x + .006, yo + .006, yo + .022, Z0, Z1, wm, .002, .0005)
        for k in range(1, rows):
            z = Z0 + (Z1 - Z0) * k / rows
            b.box(A, C, yo + .008, yo + .022, z - .006, z + .006, wm, .002, .0005)
        for k in range(cols):
            for l in range(rows):
                xa, xb = A + (C - A) * k / cols, A + (C - A) * (k + 1) / cols
                za, zz = Z0 + (Z1 - Z0) * l / rows, Z0 + (Z1 - Z0) * (l + 1) / rows
                b.box(xa, xb, yo + .022, yo + .0235, za, zz, pm, 0, 
                      # (hotter near the lamp in the room, darker towards the corners)
                      tone=min(1, max(0, 1.05 - .85 * math.hypot(((xa + xb) / 2 - w * .12) / (w * .6), ((za + zz) / 2 - h * .70) / (h * .5)) ** 1.3 + b.r.uniform(-.05, .05))))
        b.lathe([(.022, 0), (.024, .003), (.020, .003), (.017, -.004), (0, -.004)][::-1], bare_metal('#2c2622'), 18,
                m=Matrix.Translation((a + .022 if i % 2 else c - .022, yo + .001, h * .45)) @ Matrix.Rotation(math.pi / 2, 4, 'X'))
    if lamp:
        b.light((0, -.12, h * .55), 42.0 * w * h, (1.0, .52, .22), (w * .8, h * .5), 'AREA', to=(0, -1, -.55))
    return b.done(at, face, coll)


def wooden_door(w=0.9, h=2.05, mat=None, style='panel', glass_mat=None, frame=None, handle=None, depth=0.12, at=(0, 0, 0), face='-Y', seed=0,
                coll=None, name='wooden_door', lit=None):
    """a hinged door in its frame. style: 'panel' (raised panels), 'boards' (ledged boards), 'half' (glass over boards),
    'slit' (flush, a tall narrow light). lit: the colour of the light in the
    hall behind it (a real one, lit_room 'stairs', 1.6 m deep): its frosted panes glow with it"""
    b = Build(name, seed)
    mt = _mat(mat, varnished_wood)
    fm = _mat(frame, lambda c: mt if c is None else painted_wood(c))
    hm = _mat(handle, lambda c: bare_metal(c or '#b8925a'))
    gm = glass_mat or glass(kind='frosted')
    x0, x1, fw = -w / 2, w / 2, .055
    b.box(x0, x0 + fw, -.02, depth, 0, h, fm, .005)
    b.box(x1 - fw, x1, -.02, depth, 0, h, fm, .005)
    b.box(x0 + fw - .001, x1 - fw + .001, -.018, depth, h - fw, h, fm, .005)
    for p, q, r0, r1 in ((x0 - .045, x0 + .012, 0, h + .045), (x1 - .012, x1 + .045, 0, h + .045)):
        b.box(p, q, -.052, 0, r0, r1, fm, .006)
    b.box(x0 - .045, x1 + .045, -.056, 0, h - .012, h + .046, fm, .006)
    b.box(x0, x1, -.05, depth, 0, .022, stone('#5a5658'), .006)
    a, c, z0, z1, y = x0 + fw + .003, x1 - fw - .003, .026, h - fw - .003, .012
    T, s = .042, .10
    fr = lambda *q: b.box(*q, mt, .004)
    if style == 'boards':
        n = max(3, round((c - a) / .125))
        for i in range(n):
            q0, q1 = a + (c - a) * i / n, a + (c - a) * (i + 1) / n
            b.box(q0 + .0012, q1 - .0012, y + b.r.uniform(0, .002), y + T, z0, z1, mt, .004, .0008, 2)
        for z in (.30, h * .5, h - .36):
            b.box(a + .02, c - .02, y - .020, y + .004, z - .05, z + .05, mt, .005, .001)
            for q in (a + .08, (a + c) / 2, c - .08):
                b.lathe([(0, .004), (.005, .003), (.007, 0)][::-1], bare_metal('#3a3432'), 8, m=Matrix.Translation((q, y - .020, z)) @ Matrix.Rotation(math.pi / 2, 4, 'X'))
    else:
        cells = {'panel': [(z0 + .20, h * .40, 'p'), (h * .40 + .10, h * .68, 'p'), (h * .68 + .10, z1 - s, 'p')],
                 'half': [(z0 + .20, h * .44, 'p'), (h * .44 + .10, z1 - s, 'g')], 'slit': [(z0 + .5, z1 - .22, 's')]}[style]
        if style == 'slit':
            m0, m1 = a + (c - a) * .64, a + (c - a) * .82
            zz0, zz1 = cells[0][0], cells[0][1]
            for q in ((a, m0, y, y + T, z0, z1), (m1, c, y, y + T, z0, z1), (m0, m1, y, y + T, z0, zz0), (m0, m1, y, y + T, zz1, z1)):
                b.box(*q, mt, .001, along=2)
            b.box(m0 - .004, m1 + .004, y + .018, y + .024, zz0 - .004, zz1 + .004, gm, 0)
            for q in ((m0 - .012, m0 + .004, zz0 - .012, zz1 + .012), (m1 - .004, m1 + .012, zz0 - .012, zz1 + .012)):
                b.box(q[0], q[1], y - .008, y + .01, q[2], q[3], fm, .003)
            for q in (zz0 - .004, zz1 + .004):
                b.box(m0 - .012, m1 + .012, y - .0075, y + .01, q - .008, q + .008, fm, .003)
        else:
            fr(a, a + s, y, y + T, z0, z1)
            fr(c - s, c, y, y + T, z0, z1)
            zs = [z0] + [q for k in cells for q in k[:2]] + [z1]
            for q0, q1 in zip(zs[::2], zs[1::2]):
                fr(a + s, c - s, y, y + T, q0, q1)
            for q0, q1, kind in cells:
                A, C = a + s, c - s
                for (u0, u1, v0, v1) in ((A, A + .014, q0, q1), (C - .014, C, q0, q1), (A, C, q0, q0 + .014), (A, C, q1 - .014, q1)):
                    b.box(u0, u1, y + .006, y + .030, v0, v1, mt, .005)
                if kind == 'p':
                    b.box(A, C, y + .022, y + .030, q0, q1, mt, 0, along=2)
                    b.box(A + .045, C - .045, y + .008, y + .024, q0 + .045, q1 - .045, mt, .012, along=2)
                else:
                    b.box(A, C, y + .018, y + .023, q0, q1, gm, 0)
                    mz, mx = (q0 + q1) / 2, (A + C) / 2
                    b.box(A, C, y + .008, y + .032, mz - .011, mz + .011, mt, .003)
                    b.box(mx - .011, mx + .011, y + .0085, y + .0315, q0, q1, mt, .003)
    # handle: a plate and a bent lever, a keyhole; three hinges
    hx = c - .055
    b.box(hx - .021, hx + .021, y - .006, y, h * .47 - .10, h * .47 + .08, hm, .003)
    b.tube(bend_path([(hx, y, h * .47 + .02), (hx, y - .045, h * .47 + .02), (hx - .11, y - .045, h * .47 + .012)], .014), .0085, hm, 12)
    b.cyl((hx, y - .008, h * .47 - .05), .008, .004, bare_metal('#191716'), axis='Y', seg=12, bevel=.001)
    for z in (.25, h * .5, h - .25):
        b.cyl((a - .003, y - .006, z - .05), .009, .10, hm, seg=12)
    ob = b.done(at, face, coll)
    if lit is not None:
        k = lit_room(w + .7, max(2.35, h + .2), 1.6, 'stairs', lit, seed=seed, opening=(x0, 0, x1, h), at=(0, depth, 0), coll=coll)
        bpy.context.view_layer.update()
        k.parent = ob
    return ob


def sign_box(w, h, depth=0.12, body=None, face_mat=None, trim=None, trim_w=0.035, text_=None, text_mat=None, text_h=None, text_len=None,
             text_at=(0, 0), text_depth=0.02, bold=0.004, font=None, vertical=False, brackets='wall', bulbs=0, top_lamps=0, neon_=None,
             neon_h=None, neon_len=None, neon_at=(0, 0), at=(0, 0, 0), face='-Y', seed=0, coll=None, name='sign_box', double=None, outline=None):
    """a shop sign: a cased box, a raised trim, screws, and what is on it. Origin: the middle of its back.
    face_mat: any material (emissive(box) for a light box). text_: raised letters; neon_: the same as neon tubes (neon_
    = the string, its colour = text_mat). brackets: 'wall' (two arms behind), 'side' (a blade sign: iron arms on +X), None.
    bulbs: a chain of small bulbs around the trim, one every so many metres; top_lamps: n gooseneck lamps over it. double: written on both faces
    (by itself with the 'side' brackets). outline: a colour, a wider letter behind each letter, a little down to the right."""
    b = Build(name, seed)
    bm_ = _mat(body, lambda c: painted_wood(c or '#241a1c'))
    tm = _mat(trim, lambda c: painted_wood(c or '#3a2826'))
    fm = _mat(face_mat, lambda c: painted_wood(c or '#120e12', flakes=0.1))
    D = depth
    b.box(-w / 2, w / 2, -D + .012, 0, -h / 2, h / 2, bm_, .006)
    double = brackets == 'side' if double is None else double
    M0 = b.M.copy()
    for back in ((0, 1) if double else (0,)):
        # (the second face: the same, turned round the box's middle)
        b.M = M0 @ Matrix.Translation((0, -D, 0)) @ Matrix.Rotation(math.pi, 4, 'Z') if back else M0
        b.box(-w / 2 + trim_w * .6, w / 2 - trim_w * .6, -D + .004, -D + .02, -h / 2 + trim_w * .6, h / 2 - trim_w * .6, fm, .001, along=0)
        for s in (-1, 1):
            b.box(-w / 2 - .012, w / 2 + .012, -D - .016, .0, s * h / 2 - (trim_w if s > 0 else 0.012), s * h / 2 + (.012 if s > 0 else trim_w), tm, .006, .0006)
            b.box(*sorted((s * (w / 2 + .010), s * (w / 2 - trim_w))), -D - .013, -.002, -h / 2 + trim_w - .002, h / 2 - trim_w + .002, tm, .006, .0006)
        scr = bare_metal('#6a625c')
        for sx in (-1, 1):
            for sz in (-1, 1):
                b.lathe([(0, .003), (.005, .0025), (.007, 0)][::-1], scr, 10, m=Matrix.Translation((sx * (w / 2 - trim_w * .45), -D - .014, sz * (h / 2 - trim_w * .45))) @ Matrix.Rotation(math.pi / 2, 4, 'X'))
        if text_:
            th_ = text_h or h * .55
            if outline is not None:
                b.text(text_, th_, _mat(outline, lambda c: painted_metal(c, wear=0)), (text_at[0] + th_ * .035, -D + .005, text_at[1] - th_ * .035), text_depth * .6, min(.002, text_depth / 4), bold + th_ * .045, font, text_len, vertical)
            b.text(text_, text_h or h * .55, _mat(text_mat, lambda c: enamel(c or '#e8dcc8')), (text_at[0], -D + .005, text_at[1]), text_depth, min(.003, text_depth / 3),
                   bold, font, text_len, vertical)
        if neon_:
            _neon(b, neon_, neon_h or h * .5, _mat(text_mat, lambda c: neon(c or '#ff6a3c')), (neon_at[0], -D + .004, neon_at[1]), neon_len, vertical, font)
        if fm.get('kit_emit') is not None and len(fm['kit_emit']):
            e = list(fm['kit_emit'])
            b.light((0, -D - .05, 0), 9.0 * w * h, tuple(v / max(e) for v in e), (w, h), 'AREA', to=(0, -1, -.3))
    b.M = M0
    iron = painted_metal('#22252a')
    if brackets == 'wall':
        for s in (-1, 1):
            x = s * w * .36
            b.box(x - .02, x + .02, 0, .012, -h * .45, h * .45, iron, .003)
            b.box(x - .015, x + .015, -.004, .05, h * .30, h * .30 + .03, iron, .003)
            b.box(x - .015, x + .015, -.004, .05, -h * .30 - .03, -h * .30, iron, .003)
    elif brackets == 'side':
        for z in (h * .38, -h * .38):
            b.box(w / 2, w / 2 + .22, -D / 2 - .014, -D / 2 + .014, z - .014, z + .014, iron, .003)
        b.box(w / 2 + .20, w / 2 + .22, -D / 2 - .05, -D / 2 + .05, -h * .5, h * .5, iron, .003)
        b.tube([(w / 2 + .20, -D / 2, h * .05), (w / 2 + .02, -D / 2, h * .36)], .008, iron, 8)
    if bulbs:
        P = 2 * (w + h)
        n = max(4, round(P / bulbs))
        bl = emissive('#fff0c8', 2.0, .6)
        for i in range(n):
            q = P * i / n
            x, z = ((q - w / 2, h / 2) if q < w else (w / 2, h / 2 - (q - w)) if q < w + h else (w / 2 - (q - w - h), -h / 2) if q < 2 * w + h else (-w / 2, -h / 2 + q - 2 * w - h))
            x, z = x * (1 - trim_w * .7 / w), z * (1 - trim_w * .7 / h)
            m = Matrix.Translation((x, -D - .014, z)) @ Matrix.Rotation(math.pi / 2, 4, 'X')
            b.lathe([(.010, 0), (.011, .006), (.009, .008)], scr, 10, m=m)
            b.lathe([(.007, .007), (.0115, .014), (.0105, .021), (.006, .026), (0, .0275)], bl, 10, m=m)
    for i in range(top_lamps):
        x = w * ((i + .5) / top_lamps - .5)
        _gooseneck(b, Matrix.Translation((x, -.02, h / 2 + .03)), reach=.26, rise=.16, shade='cone', watts=5, r=.05)
    return b.done(at, face, coll)


def _neon(b, body, height, mt, at, length=None, vertical=False, font=None, r=None, stand=.026, watts=12.0, col=None):
    """bent tubes on glass stand-offs, blacked ends going back into the board"""
    r = r or height * .021
    blk, gl = rubber('#0c0c0e'), ceramic('#a8a49c')
    A = Vector(at)
    e = mt.get('kit_emit') or (1, .3, .1)
    xs = []
    for ln in strokes(body, height, font, length, vertical):
        P = [A + Vector((x, -stand, z)) for x, z in ln]
        xs += [p.x for p in P]
        closed = (P[0] - P[-1]).length < height * .03 and len(P) > 5
        Q = smooth_path(P[:-1] if closed else P, 5, closed)
        b.tube(Q, r, mt, 10, closed=closed)
        if not closed:
            for p, q in ((P[0], P[1]), (P[-1], P[-2])):
                d = (p - q).normalized()
                b.tube(bend_path([p - d * r * .3, p + d * r * 1.5, p + d * r * 1.7 + Vector((0, stand, 0))], r * 1.3, 4), r * 1.12, blk, 10)
        if len(P) > 4:
            p = P[len(P) // 2]
            b.cyl((p.x, p.y + r * .5, p.z), r * .55, stand - r * .5, gl, axis='Y', seg=8, bevel=0)
    if xs and watts:
        # (its light on the board: the tube's colour, less pure than the lit glass)
        e = [v / max(e) * .7 + .3 * q for v, q in zip(e, (1.0, .55, .35) if e[0] > e[2] else (.5, .6, 1.0))]
        mx = max(e)
        w = max(xs) - min(xs)
        b.light((A.x, A.y - .10, A.z), watts * (height / .3), tuple(v / mx for v in e), (max(w, .1), height * .7), 'AREA', to=(0, 1, 0))
        b.light((A.x, A.y - .12, A.z), watts * .6 * (height / .3), tuple(v / mx for v in e), (max(w, .1), height * .7), 'AREA', to=(0, -1, -.5))


def neon_text(body, height, colour='#ff6a3c', strength=1.15, length=None, vertical=False, font=None, r=None, watts=12.0, at=(0, 0, 0),
              face='-Y', coll=None, name='neon_text'):
    """lettering bent in neon tubes, one tube a stroke. Origin: the text's middle, on its board; it stands 26 mm off it."""
    b = Build(name)
    _neon(b, body, height, _mat(colour, lambda c: neon(c, strength)), (0, 0, 0), length, vertical, font, r, watts=watts)
    return b.done(at, face, coll)


def noren(w, h, panels=4, colour=None, text_=None, text_colour='#e8e0d0', text_h=None, rod=None, folds=0.026, slit=0.80, vertical=False,
          at=(0, 0, 0), face='-Y', seed=0, coll=None, name='noren'):
    """a split curtain on its bamboo rod, with folds, loops and slits. Origin: the rod's middle (the cloth hangs below).
    text_: one sign a panel if its length = panels, else written across; slit: the slits' share of the height"""
    b = Build(name, seed)
    cm = _mat(colour, fabric)
    rm = _mat(rod, lambda c: varnished_wood(c or '#8a6236'))
    b.tube([(-w / 2 - .09, 0, 0), (w / 2 + .09, 0, 0)], .014, rm, 12)
    for s in (-1, 1):
        b.lathe([(.014, 0), (.020, .004), (.020, .016), (0, .024)], rm, 12, 'X', m=Matrix.Translation((s * (w / 2 + .085), 0, 0)) @ Matrix.Rotation(0 if s > 0 else math.pi, 4, 'Z'))
        b.tube([(s * (w / 2 + .05), .06, .03), (s * (w / 2 + .05), .02, .03), (s * (w / 2 + .05), -.018, .0), (s * (w / 2 + .05), -.012, -.02), (s * (w / 2 + .05), .014, -.018)], .005, painted_metal('#26242a'), 8)
    pw = w / panels
    phs = [b.r.uniform(0, 6.28) for _ in range(panels)]
    sw = [b.r.uniform(-1, 1) for _ in range(panels)]
    lens = [h * (1 + b.r.uniform(-.012, .012)) for _ in range(panels)]

    def bulge(x, z):
        """the cloth's y at (x, z), z from 0 to -h"""
        i = np.clip(np.floor((x + w / 2) / pw), 0, panels - 1).astype(int)
        u = (x + w / 2) / pw - i
        t = np.clip(-z / h, 0, 1.1)
        ph, q = np.array(phs)[i], np.array(sw)[i]
        join = np.clip((t - (1 - slit)) / .25, 0, 1)
        glob = np.sin(x * 38 + .8 + np.sin(x * 9)) * .7 + np.sin(x * 71 + 2) * .3
        loc = np.sin(u * 14 + ph + .8 * np.sin(u * 5 + q)) + .45 * np.sin(u * 29 + 2 * ph + t * 1.2)
        return -(.016 + folds * (.35 + .65 * t) * (glob * (1 - join) + loc * join * .85)) - q * .02 * t * t - .05 * folds / .02 * (u - .5) * q * t * join
    for i in range(panels):
        x0 = -w / 2 + i * pw
        g = .004

        def f(u, v, i=i, x0=x0):
            z = -v * lens[i]
            t = v
            sl = np.clip((t - (1 - slit)) / .15, 0, 1)
            x = x0 + pw * u + (.5 - u) * 2 * g * sl * (1 + 1.5 * t)
            return x + sw[i] * .012 * t * t, bulge(x0 + pw * np.clip(u, .001, .999), z), z - .012
        b.sheet(lambda u, v: f(u, 1 - v), 56, 12, cm, .0025, whole=True)
        b.sheet(lambda u, v: (f(u, .955 + .045 * v)[0], f(u, .955 + .045 * v)[1] - .0022, f(u, .955 + .045 * v)[2]), 56, 1, cm, .0015)      # the hem
        for k in range(2):                                              # the loops
            x = x0 + pw * (.22 + .56 * k)
            yy = float(bulge(np.array(x), np.array(-.0)))
            b.sheet(lambda u, v: (x - .022 + .044 * v, np.where(u < .5, -.0165, .0165) * np.minimum(1, np.abs(u - .5) * 5) + (yy + .0165) * np.clip(1 - u * 3, 0, 1),
                                  -.03 + np.sin(np.pi * u) ** .5 * .046), 14, 1, cm, .002)
    if text_:
        tm = _mat(text_colour, lambda c: fabric(c, thin=.1, vary=.08))
        chars = list(text_) if len(text_) == panels and text_[0] != '@' else [text_]
        th = text_h or (pw * .55 if len(chars) > 1 else min(h * .4, w * .8 / max(1, len(text_))))
        for i, ch in enumerate(chars):
            cx = -w / 2 + pw * (i + .5) if len(chars) > 1 else 0.0

            def lay(v, cx=cx):
                x, z = v[:, 0] + cx, v[:, 2] - h * .50
                return np.stack([x, bulge(x, z) - .0062 - np.where(v[:, 1] < -.0002, .0008, 0), z - .012], 1)
            b.text(ch, th, tm, (0, 0, 0), .001, .0, 0.002, vertical=vertical, warp=lay)
    return b.done(at, face, coll)


def paper_lantern(h=0.42, r=0.15, colour=None, text_=None, text_colour='#1a0c0c', text_h=None, strength=1.0, watts=18.0, ribs=14, cord=0.15, shape='barrel',
                  at=(0, 0, 0), face='-Y', seed=0, coll=None, name='paper_lantern'):
    """a chochin: paper on hoops, lacquered rings, a cord, a lamp in it. Origin: the hook, at the top of the cord.
    colour: how the lit paper looks (hex or a poster box); shape: 'barrel', 'round' or 'long'"""
    b = Build(name, seed)
    pm = colour if isinstance(colour, bpy.types.Material) else washi(colour or '#ff4028', strength, (h * .42, .30), .8)
    lk = plastic('#120c10', rough=.3)
    p = {'barrel': 3.2, 'round': 2.0, 'long': 6.0}[shape]
    zc = -cord - .03 - h / 2
    prof, n = [], ribs * 4
    rad = lambda t: r * (1 - (1 - .58) * abs(t) ** p)
    for i in range(n + 1):
        t = -1 + 2 * i / n
        prof.append((rad(t) * (1 - .022 * abs(math.sin(math.pi * ribs * (i / n)))), t * h / 2))
    # its grain coordinates give washi() no edge: lit all over, darker at both ends by the rings' shade
    b.lathe(prof, pm, 36, m=Matrix.Translation((0, 0, zc)), sharp=80, tone=.75)
    b.flat = True
    for i in range(ribs + 1):
        t = -1 + 2 * i / ribs
        b.tube([(rad(t) * 1.002 * math.cos(q), rad(t) * 1.002 * math.sin(q), zc + t * h / 2) for q in np.linspace(0, 2 * math.pi, 37)[:-1]], .0020, lk if i in (0, ribs) else wood_rib(), 5, closed=True)
    b.flat = False
    re = rad(1)
    for s in (-1, 1):
        q = [(re * .62, 0), (re * 1.03, 0), (re * 1.06, .004), (re * 1.06, .022), (re * 1.0, .028), (re * .62, .028)]
        b.lathe(q if s > 0 else [(a, -c) for a, c in q[::-1]], lk, 30, m=Matrix.Translation((0, 0, zc + s * (h / 2 - .004))))
    b.tube([(-re * .62, 0, zc + h / 2 + .02), (0, 0, zc + h / 2 + .065), (re * .62, 0, zc + h / 2 + .02)], .003, bare_metal('#4a4240'), 6)
    b.tube([(0, 0, 0), (0, 0, zc + h / 2 + .06)], .003, rubber(), 6)
    if text_:
        tm = _mat(text_colour, lambda c: fabric(c, thin=0, grime=0))
        n_ = len(text_)
        th = text_h or min(h * .62 / n_, r * 1.1)

        def lay(v):
            z = v[:, 2]
            t = np.clip(z / (h / 2), -1, 1)
            R = r * (1 - (1 - .58) * np.abs(t) ** p) + .0015 - np.where(v[:, 1] < -.0002, -.0008, 0)
            a = v[:, 0] / r
            return np.stack([R * np.sin(a), -R * np.cos(a), z + zc], 1)
        b.text(text_, th, tm, (0, 0, 0), .001, 0, .002, vertical=n_ > 1, warp=lay)
    e = pm.get('kit_emit') or (1, .3, .15)
    b.light((0, 0, zc - h / 2 - .06), watts * .6, tuple(v / max(e) for v in e), .05)
    b.light((0, -r - .10, zc), watts * .3, tuple(v / max(e) for v in e), .08)
    return b.done(at, face, coll)


def wood_rib():
    return varnished_wood('#4a1812')


def _gooseneck(b, m, reach=.20, rise=.14, shade='bell', watts=10, r=.055, col=(1.0, .55, .22), glow_=None, metal=None):
    iron = _mat(metal, lambda c: painted_metal(c or '#1e2024'))
    b.lathe([(0, .014), (.020, .014), (.030, .008), (.036, 0)][::-1], iron, 20, m=m @ Matrix.Rotation(math.pi / 2, 4, 'X'))
    pts = [(0, -.01, 0), (0, -.05, .005), (0, -.05 - reach * .10, rise * .55), (0, -reach * .55, rise), (0, -reach * .93, rise * .72), (0, -reach, rise * .30)]
    b.tube(smooth_path(pts, 6), .0075, iron, 10, m=m)
    T = m @ Matrix.Translation((0, -reach, rise * .30))
    b.lathe([(.0, .012), (.012, .010), (.016, 0), (.018, -.020), (.024, -.026), (.024, -.032)][::-1], iron, 16, m=T)
    if shade == 'bell':                                                  # opal glass, scalloped
        g = emissive(glow_ or '#ffd9a0', 1.5, .5)
        rib = lambda a, z: 1 + (.035 * math.cos(a * 8)) * min(1, max(0, (-.035 - z) / .05))
        prof = [(r * 1.02, -.125), (r * 1.10, -.120), (r * 1.02, -.105), (r * .88, -.080), (r * .74, -.058), (r * .52, -.040), (.022, -.030)]
        b.lathe(prof, g, 40, m=T, rib=rib, sharp=80)
        b.lathe([(0, -.100), (.020, -.094), (.026, -.078), (.018, -.056), (.012, -.04)], emissive('#fff2d0', 3.0), 14, m=T)
        zl = -.15
    else:                                                                # an enamelled cone, white inside
        g = _mat(None, lambda c: enamel('#26403c'))
        prof = [(r * 1.55, -.095), (r * 1.58, -.090), (r * 1.1, -.055), (r * .55, -.036), (.022, -.030)]
        b.lathe(prof, g, 32, m=T, sharp=50)
        b.lathe([(a - .003, z - .002) for a, z in prof][::-1], ceramic('#e6dcc8', grime=.1), 32, m=T, sharp=50)
        b.lathe([(0, -.092), (.018, -.086), (.024, -.070), (.016, -.050), (.012, -.035)], emissive(glow_ or '#ffe2ac', 4.0, .4), 14, m=T)
        zl = -.105
    p = T @ Vector((0, 0, zl))
    if watts:                                                            # a wide cone of light down the wall, a little all around
        b.light(tuple(p), watts * 5.5, col, .07, 'SPOT', to=(0, -.16, -1), spread=128)
        b.light(tuple(p), watts * .22, col, .07)


def wall_lamp(shade='bell', reach=.20, rise=.14, watts=16.0, colour=(1.0, .55, .22), glow_=None, metal=None, r=.055, at=(0, 0, 0), face='-Y', coll=None, name='wall_lamp'):
    """a gooseneck lamp. shade: 'bell' (opal glass, as on Ichiraku's front) or 'cone' (enamelled steel). Origin: the middle
    of its wall plate. glow_: the glass's lit colour (hex or poster box); watts: 0 for an unlit scene light"""
    b = Build(name)
    _gooseneck(b, Matrix(), reach, rise, shade, watts, r, colour, glow_, metal)
    return b.done(at, face, coll)


def ac_unit(w=0.80, h=0.56, d=0.30, colour=None, stand='wall', at=(0, 0, 0), face='-Y', seed=0, coll=None, name='ac_unit'):
    """an outdoor unit: ringed grille, fan blades, louvres, side valves and hoses. Origin: bottom middle of its back.
    stand: 'wall' (brackets), 'feet' or None"""
    b = Build(name, seed)
    mt = _mat(colour, lambda c: painted_metal(c or '#8d8c94', wear_col=(.10, .05, .03), wear_metal=0))
    dk, gr = plastic('#0c0d10'), painted_metal('#4a4c54')
    b.box(-w / 2, w / 2, -d + .02, -.004, .012, h - .012, dk, .01)
    fx, R = -w * .14, h * .40
    # the front plate, a square hole faked by four boards round the fan's ring
    X0, X1 = -w / 2, w / 2
    b.box(X0, X1, -d, 0, h - .028, h, mt, .010)
    b.box(X0, X1, -d, 0, 0, .028, mt, .010)
    b.box(X0, fx - R - .012, -d - .001, -.001, .02, h - .02, mt, .008)
    b.box(fx + R + .012, X1, -d - .001, -.001, .02, h - .02, mt, .008)
    b.box(fx - R - .02, fx + R + .02, -.02, -.002, .02, h - .02, mt, .002)
    # between the ring and the square
    sq = lambda p: tuple(q * (R + .02) / max(abs(p[0]), abs(p[1])) for q in p)
    arc = [(R * math.cos(t), R * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 49)]
    for p1, p2 in zip(arc, arc[1:]):
        q1, q2 = sq(p1), sq(p2)
        b.add([(p1[0], 0, p1[1]), (p2[0], 0, p2[1]), (q2[0], 0, q2[1]), (q1[0], 0, q1[1])], [[0, 1, 2, 3]], mt, m=Matrix.Translation((fx, -d + .002, h / 2)), tone=.5)
    M = Matrix.Translation((fx, -d, h / 2)) @ Matrix.Rotation(math.pi / 2, 4, 'X')
    b.lathe([(R - .004, -.10), (R - .002, 0), (R + .004, .008), (R + .012, .006), (R + .014, 0)], mt, 40, m=M)
    for k in range(5):                                                   # blades
        b.sheet(lambda u, v: ((.04 + u * (R - .06)) * np.cos((v - .5) * 1.0 + u * .35), (.04 + u * (R - .06)) * np.sin((v - .5) * 1.0 + u * .35), -.075 + .035 * (v - .5)),
                6, 5, plastic('#3a3c42'), .003, m=M @ Matrix.Rotation(k * 2 * math.pi / 5, 4, 'Z'))
    b.lathe([(.05, -.10), (.045, -.05), (0, -.042)], plastic('#3a3c42'), 20, m=M)
    for k in range(9):
        rr = R * (k + 1) / 9.2
        b.tube([(rr * math.cos(t), rr * math.sin(t), .010 + .008 * (1 - (rr / R) ** 2)) for t in np.linspace(0, 2 * math.pi, 41)[:-1]], .0022, gr, 5, closed=True, m=M)
    for k in range(12):
        t = math.pi * 2 * k / 12
        b.tube([(q * R * math.cos(t), q * R * math.sin(t), .012 + .008 * (1 - q * q)) for q in (.1, .55, 1.0)], .0026, gr, 5, m=M)
    b.lathe([(.032, .016), (.030, .022), (0, .024)], gr, 20, m=M)
    # right-hand panel: badge, handle recess; louvres on both sides and the top lip
    px = (fx + R + .012 + X1) / 2
    b.box(px - .035, px + .035, -d - .004, -d + .001, h * .80, h * .80 + .022, plastic('#c8ccd4'), .001)
    b.box(px - .045, px + .045, -d - .003, -d + .001, h * .30, h * .52, mt, .006)
    b.box(px - .030, px + .030, -d - .0045, -d, h * .33, h * .37, dk, .002)
    for i in range(9):
        z = h * (.16 + .075 * i)
        for s in (-1, 1):
            b.box(s * w / 2 - .003, s * w / 2 + .006, -d * .85, -d * .22, z, z + .012, mt, .002, m=None)
    for i, z in enumerate((h * .22, h * .34)):                            # valves and hoses, on the right
        b.cyl((w / 2, -d * .16, z), .016, .035, bare_metal('#b08a4a'), axis='X', seg=12)
        b.tube(smooth_path([(w / 2 + .03, -d * .16, z), (w / 2 + .07, -d * .12, z - .01), (w / 2 + .085, -.03, z - .06 - .02 * i), (w / 2 + .06, .02, z - .16)], 6), .011 + .004 * i, rubber('#cfc8b8' if i else '#22201f'), 10)
    st = galvanised()
    if stand == 'wall':
        for s in (-1, 1):
            x = s * w * .34
            b.box(x - .016, x + .016, -d - .03, 0, -.034, -.004, st, .003)
            b.box(x - .016, x + .016, -.03, 0, -.30, 0, st, .003)
            b.tube([(x, -d * .86, -.034), (x, -.02, -.27)], .010, st, 8)
    if stand in ('wall', 'feet'):
        for s in (-1, 1):
            b.box(s * w * .34 - .03, s * w * .34 + .03, -d - .012, .0, -.005, .014, mt, .004)
    return b.done(at, face, coll)


def electric_meter(w=0.17, h=0.26, colour=None, conduit=0.9, at=(0, 0, 0), face='-Y', seed=0, coll=None, name='electric_meter'):
    """a dial meter in its case, its glass dome, conduits up and down. Origin: the middle of its back."""
    b = Build(name, seed)
    mt = _mat(colour, lambda c: plastic(c or '#8c8a86', wear=.4, grime=.8))
    b.box(-w / 2, w / 2, -.028, 0, -h / 2, h / 2, mt, .008)
    b.box(-w * .42, w * .42, -.055, -.02, -h * .46, -h * .16, mt, .008)
    M = Matrix.Translation((0, -.028, h * .14)) @ Matrix.Rotation(math.pi / 2, 4, 'X')
    R = w * .44
    b.lathe([(R, 0), (R + .003, .004), (R + .003, .020), (R - .003, .026), (R - .008, .026)], bare_metal('#7a7a7e'), 32, m=M)
    b.lathe([(0, .010), (R - .006, .010)][::-1], plastic('#d8d2c0', grime=0), 32, m=M)
    b.box(-R * .55, R * .55, .030 - .06, -.038, h * .14 + .012, h * .14 + .036, plastic('#17171a'), .001)
    for i in range(5):
        b.box(-R * .48 + i * R * .2, -R * .32 + i * R * .2, -.0405, -.037, h * .14 + .016, h * .14 + .032, plastic('#e8e4d8' if i < 4 else '#b03028'), .0006)
    b.box(-R * .62, R * .62, -.044, -.036, h * .14 - .020, h * .14 - .017, bare_metal(), .0004)
    b.lathe([(R - .006, .024), (R - .010, .050), (R * .72, .066), (R * .35, .073), (0, .075)], glass(dirt=.3), 32, m=M)
    for x, z in ((-w * .3, -h * .4), (w * .3, -h * .4)):
        b.lathe([(0, .003), (.005, .002), (.006, 0)][::-1], bare_metal('#5a5652'), 8, m=Matrix.Translation((x, -.055, z)) @ Matrix.Rotation(math.pi / 2, 4, 'X'))
    if conduit:
        pc = plastic('#6a6a6c', grime=.8)
        for x, s in ((-w * .2, 1), (w * .2, -1)):
            if s < 0:
                b.box(x - .045, x + .045, -.045, 0, -h * .5 - conduit * .6 - .10, -h * .5 - conduit * .6 + .005, mt, .006)
            b.tube([(x, -.018, s * h * .48), (x, -.018, s * (h * .5 + conduit * (.6 if s < 0 else 1)))], .011, pc, 10)
            for k in (.25, .75):
                z = s * (h * .5 + conduit * k * (.6 if s < 0 else 1))
                b.box(x - .026, x + .026, -.012, 0, z - .008, z + .008, galvanised(), .002)
                b.lathe([(.0125, 0), (.0135, .002), (.0135, .014), (.0125, .016)], galvanised(), 10, m=Matrix.Translation((x, -.018, z - .008)))
    return b.done(at, face, coll)


def pipes(paths, r=0.022, mat=None, elbow=0.07, clips=1.0, at=(0, 0, 0), face='-Y', coll=None, name='pipes'):
    """pipes along lists of points, round elbows, collars at the joints, a clip every `clips` metres"""
    b = Build(name)
    mt = _mat(mat, lambda c: painted_metal(c or '#4a4a50'))
    for P in paths:
        P = [Vector(p) for p in P]
        b.tube(bend_path(P, elbow), r, mt, 14)
        for p, q in zip(P, P[1:]):
            L = (q - p).length
            d = (q - p).normalized()
            R = Matrix.Translation(p) @ d.to_track_quat('Z', 'Y').to_matrix().to_4x4()
            ring = [(r, 0), (r + .005, .003), (r + .005, .028), (r, .031)]
            if L > .3:
                for z in (elbow + .01, L - elbow - .04):
                    b.lathe(ring, mt, 14, m=R @ Matrix.Translation((0, 0, z)))
            for i in range(int(L / clips) if clips else 0):
                b.lathe([(r, 0), (r + .003, .001), (r + .003, .017), (r, .018)], galvanised(), 14, m=R @ Matrix.Translation((0, 0, (i + .5) * L / int(L / clips))))
    return b.done(at, face, coll)


def vent(w=0.24, h=0.24, kind='louvre', mat=None, at=(0, 0, 0), face='-Y', coll=None, name='vent'):
    """kind 'louvre' (a slatted plate) or 'hood' (a round steel cowl). Origin: the middle of its back."""
    b = Build(name)
    mt = _mat(mat, lambda c: bare_metal(c or '#7c7c82') if kind == 'hood' else painted_metal(c or '#5a5a60'))
    if kind == 'louvre':
        t = .022
        b.box(-w / 2, w / 2, -.004, 0, -h / 2, h / 2, plastic('#0a0a0c'), .001)
        for s in (-1, 1):
            b.box(-w / 2, w / 2, -.022, 0, *sorted((s * h / 2, s * (h / 2 - t))), mt, .004)
            b.box(*sorted((s * w / 2, s * (w / 2 - t))), -.0215, 0, -h / 2 + .003, h / 2 - .003, mt, .004)
        n = max(3, round((h - 2 * t) / .026))
        for i in range(n):
            z = -h / 2 + t + (h - 2 * t) * (i + .5) / n
            b.box(-w / 2 + t, w / 2 - t, -.012, .012, -.0012, .0012, mt, .0008, m=Matrix.Translation((0, -.011, z)) @ xform(rx=40))
    else:
        r = w / 2
        b.lathe([(r * 1.15, 0), (r * 1.15, .004), (r * .92, .008), (r * .92, .03)], mt, 28, m=Matrix.Rotation(math.pi / 2, 4, 'X'))
        b.sheet(lambda u, v: (r * np.sin((u - .5) * np.pi * 1.25) * np.cos(v * 1.45) ** .6, -.008 - r * 1.15 * np.sin(v * np.pi / 2) ** .8,
                              r * np.cos((u - .5) * np.pi * 1.25) * np.cos(v * 1.2)), 24, 10, mt, .003)
        for i in range(4):
            b.box(-r * .8, r * .8, -.03 - i * .02, -.028 - i * .02, -r * .30, -r * .27, mt, .0005)
    return b.done(at, face, coll)


def balcony(w, depth=0.8, h=1.0, bars=0.11, metal=None, slab=None, slab_h=0.12, at=(0, 0, 0), face='-Y', seed=0, coll=None, name='balcony'):
    """a slab and its railing on three sides. Origin: middle of the slab's top, on the wall; it goes out to -Y.
    slab: None for the railing only is slab=False"""
    b = Build(name, seed)
    mt = _mat(metal, lambda c: painted_metal(c or '#5a6076'))
    if slab is not False:
        b.box(-w / 2, w / 2, -depth, 0, -slab_h, 0, _mat(slab, concrete), .012)
        b.box(-w / 2 + .03, w / 2 - .03, -depth + .03, -.0, -slab_h - .03, -slab_h + .002, _mat(slab, concrete), .006)
    e = .05
    A, B_, C, D_ = (-w / 2 + e, -.01), (-w / 2 + e, -depth + e), (w / 2 - e, -depth + e), (w / 2 - e, -.01)
    for (p, q) in ((A, B_), (B_, C), (C, D_)):
        p, q = Vector((*p, 0)), Vector((*q, 0))
        L = (q - p).length
        R = Matrix.Translation(p) @ Matrix.Rotation(math.atan2(q.y - p.y, q.x - p.x), 4, 'Z')
        b.box(-.022, L + .022, -.022, .022, h - .028, h, mt, .006, m=R)
        b.box(0, L, -.010, .010, .070, .092, mt, .003, m=R)
        b.box(0, L, -.008, .008, h - .16, h - .145, mt, .003, m=R)
        n = max(2, round(L / bars))
        for i in range(1, n):
            x = L * i / n
            b.box(x - .006, x + .006, -.006, .006, .08, h - .02, mt, .0015, .0008, m=R)
        for x in ([0, L] if L < 1.6 else [L * i / round(L / 1.1) for i in range(round(L / 1.1) + 1)]):
            b.box(x - .016, x + .016, -.016, .016, 0, h - .02, mt, .004, m=R)
            b.box(x - .035, x + .035, -.035, .035, 0, .010, mt, .003, m=R)
    return b.done(at, face, coll)


def corrugated_sheet(w, h, mat=None, wave=0.076, amp=0.009, screws=True, at=(0, 0, 0), face='-Y', seed=0, coll=None, name='corrugated_sheet'):
    """a corrugated steel sheet, its waves upright (shutters, lean-to roofs: tilt the object). Origin: bottom middle."""
    b = Build(name, seed)
    mt = _mat(mat, corrugated_metal)
    n = max(1, round(w / .82))
    for i in range(n):
        x0, sw = -w / 2 + i * w / n, w / n + (.05 if i < n - 1 else 0)
        k = max(8, round(sw / wave) * 10)
        b.sheet(lambda u, v: (x0 + u * sw, -amp - amp * np.cos((x0 + u * sw) * 2 * np.pi / wave) - .003 * (i % 2), v * h), k, 1, mt, .0014)
        if screws:
            for z in (.06, h * .5, h - .06):
                for q in range(round(sw / wave / 2)):
                    xx = -w / 2 + math.ceil((x0 + w / 2) / wave) * wave + q * 2 * wave
                    xx = round(xx / wave) * wave + wave / 2
                    if xx < x0 + sw - .02 and xx > x0 + .01:
                        b.lathe([(0, .006), (.005, .005), (.006, .001), (.010, 0)][::-1], galvanised(), 8, m=Matrix.Translation((xx, -2 * amp - .003 * (i % 2), z)) @ Matrix.Rotation(math.pi / 2, 4, 'X'))
    return b.done(at, face, coll)


def awning(w, depth=0.7, drop=0.35, colour=None, stripes=None, valance=0.16, at=(0, 0, 0), face='-Y', seed=0, coll=None, name='awning'):
    """a cloth awning on its frame. Origin: the middle of its top edge, on the wall. stripes: a second colour"""
    b = Build(name, seed)
    m1 = _mat(colour, lambda c: fabric(c or '#a02832', bump=.3))
    m2 = m1 if stripes is None else _mat(stripes, fabric)
    n = max(2, round(w / .20)) if stripes is not None else max(2, round(w / .5))
    iron = painted_metal('#3a3a40')
    for i in range(n):
        x0, x1 = -w / 2 + w * i / n, -w / 2 + w * (i + 1) / n
        mt = m2 if i % 2 else m1
        sag = lambda u, v: .018 * np.sin(np.pi * v) * np.sin(np.pi * (u if stripes is None else (i + u) / n))
        b.sheet(lambda u, v: (x0 + (x1 - x0) * u, -depth * (1 - v), -drop * (1 - v) - sag(u, v)), 6, 10, mt, .003, tone=.5)
        b.sheet(lambda u, v: (x0 + (x1 - x0) * u, -depth - .006 - .006 * np.sin(u * 6 + i * 2) * (1 - v), -drop - valance * (1 - v) * (1 - .30 * np.abs(2 * u - 1) ** 2.2)), 10, 4, mt, .003, tone=.5)
    b.tube([(-w / 2, -depth, -drop - .008), (w / 2, -depth, -drop - .008)], .010, iron, 8)
    for s in (-1, 1):
        x = s * (w / 2 - .02)
        b.tube([(x, 0, -.01), (x, -depth, -drop - .01)], .009, iron, 8)
        b.tube([(x, 0, -drop - .20), (x, -depth * .96, -drop - .015)], .008, iron, 8)
        b.box(x - .02, x + .02, -.006, 0, -drop - .26, -drop - .14, iron, .002)
    return b.done(at, face, coll)


# ---- small things. Origin: the middle of their foot.
def potted_plant(h=0.6, pot_r=0.13, colour=None, pot=None, kind='bush', flowers=None, at=(0, 0, 0), face='-Y', seed=0, coll=None, name='potted_plant'):
    """kind 'bush', 'tall' (long arching leaves) or 'bonsai'; flowers: a colour"""
    b = Build(name, seed)
    r = b.r
    pm = _mat(pot, lambda c: ceramic(c or '#6a3a2c', coat=.15, rough=.6))
    ph = pot_r * 1.55
    b.lathe([(0, 0), (pot_r * .70, 0), (pot_r * .74, .006), (pot_r * .97, ph * .80), (pot_r * 1.08, ph * .82), (pot_r * 1.10, ph * .85), (pot_r * 1.09, ph * .98), (pot_r * 1.04, ph), (pot_r * .94, ph),
             (pot_r * .92, ph * .90), (0, ph * .90)], pm, 32)
    b.lathe([(pot_r * .915, ph * .885), (pot_r * .5, ph * .93), (0, ph * .95)], concrete('#2a1e18', grime=.2), 20)
    b.lathe([(0, .0), (pot_r * .98, 0), (pot_r * 1.12, .016), (pot_r * 1.08, .018), (pot_r * .9, .006)], pm, 28)
    lm, bark = _mat(colour, leaf), aged_boards('#4a382a')
    base = Vector((0, 0, ph * .92))

    def lf(p, d, L, wd, mt=lm, droop=.35):
        d = d.normalized()
        side = d.cross(Vector((0, 0, 1)))
        side = side.normalized() if side.length > .01 else Vector((1, 0, 0))
        up = side.cross(d)
        roll = r.uniform(-.7, .7)
        side, up = side * math.cos(roll) + up * math.sin(roll), up * math.cos(roll) - side * math.sin(roll)
        m = Matrix((side, d, up)).transposed().to_4x4()
        m.translation = p
        b.sheet(lambda u, v: ((u - .5) * wd * np.sin(np.pi * np.clip(v * .92 + .06, 0, 1)) ** .8, v * L, np.abs(u - .5) * wd * .5 - droop * L * v * v), 2, 5, mt, 0, m=m, edge=False)
    top = h - ph
    if kind == 'tall':
        for i in range(16):
            a = i * 2.4 + r.uniform(-.3, .3)
            q = r.uniform(.10, .55)
            lf(base + Vector((math.cos(a), math.sin(a), 0)) * .02, Vector((math.cos(a) * q, math.sin(a) * q, 1)), top * r.uniform(.8, 1.25), pot_r * .36, droop=r.uniform(.2, .6))
    else:
        tips = []
        if kind == 'bonsai':
            tr = smooth_path([base, base + Vector((.03, 0, top * .25)), base + Vector((-.04, .01, top * .5)), base + Vector((.03, -.01, top * .75))], 5)
            b.tube(tr, [.022 - .013 * i / (len(tr) - 1) for i in range(len(tr))], bark, 10)
            pads = [(Vector((-.10, 0, top * .55)), .11), (Vector((.12, -.02, top * .68)), .10), (Vector((.02, .02, top * .92)), .13)]
            for c, rr in pads:
                b.tube([tr[len(tr) // 2], base + c * .7, base + c], .008, bark, 6)
                for _ in range(int(150 * (rr / .11) ** 2)):
                    a, q = r.uniform(0, 6.28), rr * math.sqrt(r.random())
                    p = base + c + Vector((q * math.cos(a), q * math.sin(a) * .8, .05 * (1 - (q / rr) ** 2) + r.uniform(-.012, .012)))
                    lf(p, Vector((math.cos(a), math.sin(a), 1.0)), .030, .014)
        else:
            for i in range(9):
                a, q = i * 2.4, r.uniform(.15, .95)
                e = base + Vector((math.cos(a) * q * pot_r * 1.25, math.sin(a) * q * pot_r * 1.25, top * r.uniform(.62, 1.0) * (1.05 - .35 * q)))
                path = smooth_path([base, base.lerp(e, .5) + Vector((0, 0, top * .08)), e], 5)
                b.tube(path, .004, bark, 6)
                tips.append(e)
                for k in range(22):
                    t = .25 + .75 * k / 21
                    p = path[min(len(path) - 1, int(t * (len(path) - 1)))]
                    aa = k * 2.4 + i
                    lf(p, Vector((math.cos(aa), math.sin(aa), r.uniform(.1, .9))), r.uniform(.05, .085), r.uniform(.022, .034))
        if flowers is not None:
            fm = _mat(flowers, lambda c: leaf(c, tone=.5))
            for e in tips:
                for _ in range(3):
                    p = e + Vector((r.uniform(-.05, .05), r.uniform(-.05, .05), r.uniform(-.02, .05)))
                    ax = Vector((r.uniform(-.6, .6), r.uniform(-.9, .1), 1)).normalized()
                    s1 = ax.orthogonal().normalized()
                    s2 = ax.cross(s1)
                    for k in range(5):
                        t = 2 * math.pi * k / 5
                        lf(p, s1 * math.cos(t) + s2 * math.sin(t) + ax * .4, .024, .020, fm, .2)
    return b.done(at, face, coll)


def crate(w=0.44, d=0.32, h=0.27, mat=None, slats=3, label=None, kind='wood', at=(0, 0, 0), face='-Y', seed=0, coll=None, name='crate'):
    """kind 'wood' (slats, corner posts, nails) or 'plastic' (a bottle crate with its windows and grips)"""
    b = Build(name, seed)
    if kind == 'plastic':
        mt = _mat(mat, lambda c: plastic(c or '#b08a2a', wear=.5, grime=.7))
        for s in (-1, 1):
            for (z0, z1) in ((0, .035), (h * .40, h * .52), (h - .045, h)):
                b.box(-w / 2, w / 2, *sorted((s * d / 2, s * (d / 2 - .012))), z0, z1, mt, .004)
                b.box(*sorted((s * w / 2, s * (w / 2 - .012))), -d / 2, d / 2, z0, z1, mt, .004)
            for i in range(6):
                x = -w / 2 + .012 + (w - .024) * i / 5
                b.box(x - .012, x + .012, *sorted((s * (d / 2 - .002), s * (d / 2 - .010))), .01, h - .01, mt, .003)
            for i in range(4):
                y = -d / 2 + .012 + (d - .024) * i / 3
                b.box(*sorted((s * (w / 2 - .002), s * (w / 2 - .010))), y - .012, y + .012, .01, h - .01, mt, .003)
        for i in range(1, 5):
            b.box(-w / 2 + w * i / 5 - .002, -w / 2 + w * i / 5 + .002, -d / 2 + .01, d / 2 - .01, .01, h * .55, mt, .001)
        for i in range(1, 4):
            b.box(-w / 2 + .01, w / 2 - .01, -d / 2 + d * i / 4 - .002, -d / 2 + d * i / 4 + .002, .01, h * .55, mt, .001)
        b.box(-w / 2 + .005, w / 2 - .005, -d / 2 + .005, d / 2 - .005, 0, .010, mt, .002)
    else:
        mt = _mat(mat, lambda c: aged_boards(c or '#9a7248'))
        t, nail = .011, bare_metal('#2c2826')
        sh = h / slats
        for i in range(slats):
            z0, z1 = i * sh + .006, (i + 1) * sh - .006
            for s in (-1, 1):
                b.box(-w / 2, w / 2, *sorted((s * d / 2, s * (d / 2 - t))), z0, z1, mt, .002, .002)
                b.box(*sorted((s * w / 2, s * (w / 2 - t))), -d / 2 + t, d / 2 - t, z0, z1, mt, .002, .002)
                for x in (-w / 2 + .024, w / 2 - .024):
                    b.cyl((x + b.r.uniform(-.004, .004), -d / 2 - .001 if s < 0 else d / 2 - .001, (z0 + z1) / 2 + b.r.uniform(-.01, .01)), .003, .002, nail, axis='Y', seg=8, bevel=0)
        for sx in (-1, 1):
            for sy in (-1, 1):
                b.box(*sorted((sx * (w / 2 - t), sx * (w / 2 - t - .026))), *sorted((sy * (d / 2 - t), sy * (d / 2 - t - .026))), .004, h - .004, mt, .002, .001)
        n = max(3, round(d / .075))
        for i in range(n):
            y = -d / 2 + t + (d - 2 * t) * i / n
            b.box(-w / 2 + t, w / 2 - t, y + .002, y + (d - 2 * t) / n - .002, .002, .011, mt, .002)
    if label:
        b.text(label, h * .42, _mat(None, lambda c: fabric('#3a1412', thin=0)), (0, -d / 2 - .0005, h * .5), .0012, 0, .001, length=None)
    return b.done(at, face, coll)


def bottle(h=0.30, r=0.038, colour='#2e5a34', label='#e0d2b0', kind='sake', at=(0, 0, 0), face='-Y', seed=0, coll=None, name='bottle', text_=None, fill=.74):
    """real glass with its drink in it, a printed label laid round it, a cap. kind 'sake', 'ramune', 'jug', 'beer' or 'wine';
    text_: what its label says (by default one of a few); fill: how full"""
    b = Build(name, seed)
    q = globals()['colour'](colour) if not isinstance(colour, bpy.types.Material) else (.2, .3, .2)
    gm = colour if isinstance(colour, bpy.types.Material) else tinted_glass(colour)
    k = {'sake': [(0, .012), (.70, .006), (.93, 0), (.99, .012), (1, .03), (1, .56), (.97, .62), (.84, .69), (.58, .765), (.42, .83), (.35, .90), (.335, .955), (.40, .958), (.41, .985), (.34, .99)],
         'ramune': [(0, .012), (.8, 0), (.98, .015), (1, .04), (1, .48), (.95, .54), (.78, .59), (.62, .62), (.60, .65), (.72, .69), (.80, .74), (.74, .81), (.52, .87), (.42, .92), (.42, .97), (.36, .98)],
         'jug': [(0, .012), (.85, 0), (1, .02), (1.0, .25), (.985, .50), (.86, .66), (.58, .78), (.40, .85), (.35, .90), (.35, .95), (.44, .955), (.44, .985), (.34, .99)],
         'beer': [(0, .012), (.86, 0), (1, .018), (1, .56), (.96, .63), (.72, .72), (.48, .79), (.38, .87), (.345, .955), (.40, .958), (.40, .975), (.34, .98)],
         'wine': [(0, .03), (.8, 0), (.98, .012), (1, .03), (1, .60), (.96, .66), (.74, .73), (.42, .78), (.34, .84), (.33, .95), (.38, .952), (.38, .98), (.33, .985)]}[kind]
    b.lathe([(a * r, z * h) for a, z in k], gm, 24, sharp=50)
    # the drink: the same shape a little inside, flat on top
    zf = min(fill, .93)
    R_ = lambda z: float(np.interp(z, [v[1] for v in k[1:]], [v[0] for v in k[1:]]))
    zs = [.02, .05] + [t for t in np.linspace(.12, zf, 7)]
    def lit_(g, n, p, d, c):                                              # (light gathers in a drink: a little of its own)
        g.set(n.inputs['Emission Color'], c)
        g.set(n.inputs['Emission Strength'], .10)
    liq = surface('drink', tuple(min(.8, v ** .75) for v in q) if kind != 'ramune' else (.55, .75, .8), grain='speckle', vary=.02, rough=.12, rough_var=.02, bump=0, wear=0, grime=0, streaks=0,
                  splash=0, tone=.15, thin=.6, coat=.4, extra=lit_)
    b.lathe([(0, .02 * h)] + [(R_(z) * r * .90, z * h) for z in zs] + [(0, zf * h)], liq, 20, sharp=50)
    caps = {'sake': '#8a2420', 'ramune': '#3a6a9a', 'jug': '#c8b088', 'beer': '#b8a050', 'wine': '#4a1420'}
    cap = painted_metal(caps[kind], coat=.5, wear=.1)
    if kind == 'wine':
        b.lathe([(r * .345, h * .84), (r * .40, h * .845), (r * .40, h * .985), (r * .33, h), (0, h)], cap, 18)
    elif kind == 'beer':
        b.lathe([(r * .30, h * .972), (r * .47, h * .972), (r * .47, h * .985), (r * .40, h * 1.002), (0, h * 1.006)], cap, 21, rib=lambda a, z: 1 + .05 * math.cos(a * 21) * (z < h * .99))
    else:
        b.lathe([(r * .30, h * .975), (r * .44, h * .975), (r * .45, h * .98), (r * .45, h * 1.02), (r * .40, h * 1.03), (0, h * 1.03)], cap, 18)
    if kind == 'ramune':
        b.lathe([(0, -.3 * r), (.21 * r, -.21 * r), (.3 * r, 0), (.21 * r, .21 * r), (0, .3 * r)], tinted_glass('#9ad0e0'), 12, m=Matrix.Translation((0, 0, h * .70)), sharp=80)
    if label:
        lm = cardboard(label, vary=.04, rough=.6) if not isinstance(label, bpy.types.Material) else label
        z0, z1 = (.14, .47) if kind != 'ramune' else (.16, .36)
        half = 118
        b.lathe([(r * 1.006, h * z0), (r * 1.020, h * z0 + .0006), (r * 1.020, h * z1 - .0006), (r * 1.006, h * z1)], lm, 22, arc=(-90 - half, -90 + half))
        ink = b.r.choice(['#8a1a18', '#1c2a4a', '#1a1a1c', '#7a3a10'])
        bd = plastic(ink, grime=0, coat=.2)
        for z in (z0 + .025, z1 - .035):
            b.lathe([(r * 1.021, h * z), (r * 1.026, h * z), (r * 1.026, h * (z + .012)), (r * 1.021, h * (z + .012))], bd, 22, arc=(-90 - half, -90 + half))
        t = text_ or b.r.choice({'sake': ['純米', '大関', '月光', '花酒'], 'jug': ['焼酎', '梅酒'], 'beer': ['麦', '生'], 'wine': ['赤'], 'ramune': ['ラムネ']}[kind])
        hh = min((z1 - z0) * h * .72 / (len(t) if kind != 'ramune' else 1), r * (1.15 if kind != 'ramune' else .55))

        def lay(v):
            a = v[:, 0] / r
            return np.stack([r * 1.030 * np.sin(a), -r * 1.030 * np.cos(a), v[:, 2]], 1)
        b.text(t, hh, bd, (0, 0, h * (z0 + z1) / 2), 0, 0, hh * .012, vertical=kind != 'ramune' and len(t) > 1, warp=lay)
    return b.done(at, face, coll)


def _bottle_glass(c):
    c = colour(c)
    return surface('bottle_glass', c, grain='speckle', vary=.02, rough=.10, rough_var=.06, bump=.0, wear=0, coat=1.0, coat_rough=.03, grime=.25, streaks=0,
                   splash=0, tone=.25, thin=.55)


def bowl(r=0.085, h=0.07, colour=None, inside='#c8b89a', food=None, chopsticks=False, at=(0, 0, 0), face='-Y', seed=0, coll=None, name='bowl'):
    """a glazed bowl on its foot; food: 'ramen' or a colour (broth); chopsticks laid across it"""
    b = Build(name, seed)
    mt, im = _mat(colour, lambda c: ceramic(c or '#7a2018')), ceramic(inside)
    wall = [(r * .42, h * .10), (r * .62, h * .18), (r * .84, h * .42), (r * .96, h * .72), (r, h)]
    b.lathe([(0, h * .04), (r * .34, h * .04), (r * .38, 0), (r * .44, 0), (r * .43, h * .10)] + wall[1:] + [(r * .975, h * 1.012)], mt, 40)
    b.lathe([(r * .975, h * 1.012), (r * .945, h * .98)] + [(a * .93, z + h * .05) for a, z in wall[::-1][1:]] + [(0, h * .14)], im, 40, sharp=60)
    if food:
        zs = h * .80
        br = '#8a4a1a' if food == 'ramen' else food
        b.lathe([(r * .92, zs), (0, zs)], ceramic(br, coat=1, grime=0), 32)
        if food == 'ramen':
            nd = plastic('#e0bc6a', grime=.2)
            for i in range(22):
                a, q = b.r.uniform(0, 6.28), b.r.uniform(.1, .62) * r
                c = Vector((q * math.cos(a), q * math.sin(a), zs + .002))
                L, t = b.r.uniform(.25, .5) * r, b.r.uniform(0, 6.28)
                dd = Vector((math.cos(t), math.sin(t), 0)) * L
                s = Vector((-dd.y, dd.x, 0)) * b.r.uniform(-.6, .6)
                b.tube(smooth_path([c - dd, c + s + Vector((0, 0, .006)), c + dd], 4), .0022, nd, 6)
            for x, y in ((-.35, -.2), (.1, -.42)):                          # naruto, egg
                b.lathe([(0, 0), (r * .24, 0), (r * .25, .002), (r * .25, .006), (0, .008)], ceramic('#efe6dc', grime=0), 20, m=Matrix.Translation((x * r, y * r, zs + .005)) @ xform(rx=12, ry=-8))
            b.lathe([(0, .0085), (r * .10, .0088), (r * .11, .0080)][::-1], ceramic('#d86a80', grime=0), 12, m=Matrix.Translation((-.35 * r, -.2 * r, zs + .005)) @ xform(rx=12, ry=-8))
            b.sheet(lambda u, v: ((u - .5) * r * .5, .003 * np.sin(u * 5), v * r * .75), 4, 2, plastic('#141c14'), .001, m=Matrix.Translation((.38 * r, .35 * r, zs - .01)) @ xform(rx=-20))
    if chopsticks:
        cm = varnished_wood('#7a2a1a')
        for s in (-1, 1):
            b.tube([(-r * 1.5, s * .006 - .02, h * 1.02 + .004), (r * 1.7, s * .012 + .02, h * 1.02 + .006)], [.0022, .0042], cm, 8)
    return b.done(at, face, coll)


def jar(h=0.22, r=0.075, content='#c8503a', lid=None, kind='glass', at=(0, 0, 0), face='-Y', seed=0, coll=None, name='jar'):
    """kind 'glass' (sweets in it: content = a colour or a list of colours) or 'clay' (a lidded pot)"""
    b = Build(name, seed)
    lm = _mat(lid, lambda c: painted_metal(c or '#a83028'))
    if kind == 'clay':
        mt = _mat(content if content != '#c8503a' else None, lambda c: ceramic(c or '#5a3a2a', coat=.4))
        b.lathe([(0, 0), (r * .7, 0), (r * .74, .005), (r, h * .45), (r * .94, h * .70), (r * .66, h * .86), (r * .66, h * .92), (r * .72, h * .94)], mt, 32)
        b.lathe([(r * .74, h * .93), (r * .76, h * .95), (r * .4, h * 1.0), (r * .14, h * 1.01), (r * .16, h * 1.06), (0, h * 1.08)], mt, 28)
        return b.done(at, face, coll)
    b.lathe([(0, .003), (r * .85, 0), (r * .98, .008), (r, .02), (r, h * .74), (r * .9, h * .84), (r * .78, h * .86), (r * .78, h * .90)], glass('#eef4f2', dirt=.25), 32)
    b.lathe([(r * .80, h * .87), (r * .86, h * .875), (r * .86, h * .985), (r * .80, h), (0, h * 1.005)], lm, 32)
    cols = content if isinstance(content, (list, tuple)) and not isinstance(content[0], (int, float)) else [content]
    ms = [_mat(c, lambda q: plastic(q, grime=0, coat=.4)) for c in cols]
    q = r * .26
    z = q
    while z < h * .70:
        n = 6
        for i in range(n + 1):
            a = i * 2 * math.pi / n + z * 40
            R = 0 if i == n else r * .66
            c = Matrix.Translation((R * math.cos(a) + b.r.uniform(-.1, .1) * q, R * math.sin(a) + b.r.uniform(-.1, .1) * q, z + b.r.uniform(-.2, .2) * q))
            b.lathe([(0, -q), (q * .7, -q * .7), (q, 0), (q * .7, q * .7), (0, q)], ms[(i + int(z * 99)) % len(ms)], 10, m=c, sharp=80)
        z += q * 1.6
    return b.done(at, face, coll)


def carton(w=0.34, d=0.26, h=0.24, colour=None, tape=True, open_=False, label=None, at=(0, 0, 0), face='-Y', seed=0, coll=None, name='carton'):
    """a cardboard box, its flaps and tape"""
    b = Build(name, seed)
    mt = _mat(colour, cardboard)
    if open_:
        for s in (-1, 1):
            b.box(-w / 2, w / 2, *sorted((s * d / 2, s * (d / 2 - .004))), 0, h, mt, .001, .002)
            b.box(*sorted((s * w / 2, s * (w / 2 - .004))), -d / 2 + .004, d / 2 - .004, 0, h, mt, .001, .002)
            b.box(-w / 2, w / 2, 0, d * .42, -.002, .002, mt, .001, .002, m=Matrix.Translation((0, s * d / 2, h)) @ xform(rz=0 if s > 0 else 180) @ xform(rx=-28))
            b.box(-d / 2, d / 2, 0, w * .3, -.002, .002, mt, .001, .002, m=Matrix.Translation((s * w / 2, 0, h)) @ xform(rz=-90 * s) @ xform(rx=-35))
        b.box(-w / 2 + .003, w / 2 - .003, -d / 2 + .003, d / 2 - .003, 0, .004, mt, 0)
    else:
        b.box(-w / 2, w / 2, -d / 2, d / 2, 0, h, mt, .004, .003)
        for s in (-1, 1):
            b.box(-w / 2 + .001, w / 2 - .001, *sorted((s * .001, s * (d / 2 - .002))), h, h + .003, mt, .001, .0008)
    if tape and not open_:
        tp = plastic('#a8793e', rough=.25, vary=.02)
        b.box(-w / 2 - .0012, w / 2 + .0012, -.024, .024, h + .002, h + .0042, tp, .0005)
        for s in (-1, 1):
            b.box(*sorted((s * (w / 2 - .001), s * (w / 2 + .0018))), -.024, .024, h * .72, h + .003, tp, .0005)
    if label:
        b.text(label, h * .3, fabric('#2a1a14', thin=0), (0, -d / 2 - .002, h * .5), .001, 0, .001)
    return b.done(at, face, coll)


def cup(kind='glass', h=None, r=None, colour=None, at=(0, 0, 0), face='-Y', seed=0, coll=None, name='cup'):
    """kind 'glass' (water), 'beer' (a handled mug and its froth) or 'tea' (a yunomi with green tea)"""
    b = Build(name, seed)
    if kind == 'tea':
        h, r = h or .085, r or .034
        mt = _mat(colour, lambda c: ceramic(c or b.r.choice(['#5a6a5a', '#8a4a30', '#c8c0b0', '#2e4a6a'])))
        b.lathe([(0, .004), (r * .6, .004), (r * .64, 0), (r * .74, 0), (r * .76, .006), (r * .96, h * .25), (r, h * .6), (r * .99, h), (r * .93, h), (r * .92, h * .55), (r * .8, h * .12), (0, h * .10)], mt, 28, sharp=60)
        b.lathe([(r * .92, h * .80), (0, h * .80)], ceramic('#7a8a3a', grime=0, coat=1), 24)
        return b.done(at, face, coll)
    h, r = h or (.15 if kind == 'beer' else .11), r or (.042 if kind == 'beer' else .032)
    gm = tinted_glass(colour or '#c8dce0', .8)
    rib = (lambda a, z: 1 + (.025 * math.cos(a * 10) if h * .12 < z < h * .78 else 0)) if kind == 'beer' else None
    b.lathe([(0, 0), (r * .86, 0), (r * .92, .004), (r, h), (r * .93, h), (r * .84, h * .10), (0, h * .09)], gm, 30, sharp=50, rib=rib)
    top = .80 if kind == 'beer' else .62

    def lit_(g, n, p, d, c):
        g.set(n.inputs['Emission Color'], c)
        g.set(n.inputs['Emission Strength'], .32 if kind == 'beer' else .05)
    liq = surface('beer' if kind == 'beer' else 'cold', (.85, .42, .05) if kind == 'beer' else (.62, .74, .78), vary=.03, rough=.1, rough_var=0, bump=0, wear=0, grime=0, streaks=0, splash=0, thin=.7, coat=.3, extra=lit_)
    b.lathe([(0, h * .105), (r * .82, h * .11), (r * (.84 + .08 * top), h * top), (0, h * top)], liq, 26, sharp=50)
    if kind == 'beer':
        fr = plaster('#f4ead2', grime=0, streaks=0, splash=0, tone=0)
        b.lathe([(r * .9, h * .78), (r * .93, h * .86), (r * .96, h * 1.0), (r * .9, h * 1.05), (r * .5, h * 1.08), (0, h * 1.07)], fr, 26, rib=lambda a, z: 1 + .03 * math.sin(a * 5 + z * 90))
        b.tube(smooth_path([(r * .96, 0, h * .80), (r * 1.55, 0, h * .76), (r * 1.66, 0, h * .45), (r * 1.5, 0, h * .2), (r * .93, 0, h * .20)], 6), .0062, gm, 10)
    return b.done(at, face, coll)


def sake_set(h=0.13, colour=None, cups=1, at=(0, 0, 0), face='-Y', seed=0, coll=None, name='sake_set'):
    """a tokkuri and its small cups"""
    b = Build(name, seed)
    mt = _mat(colour, lambda c: ceramic(c or b.r.choice(['#d8d0c0', '#3a4a5a', '#6a4a34', '#a8b4a8'])))
    r = h * .30
    b.lathe([(0, .003), (r * .7, 0), (r * .95, h * .08), (r, h * .30), (r * .86, h * .50), (r * .45, h * .70), (r * .34, h * .82), (r * .40, h * .92), (r * .58, h), (r * .50, h), (r * .28, h * .86), (0, h * .84)], mt, 28, sharp=60)
    b.lathe([(r * 1.004, h * .24), (r * 1.012, h * .245), (r * 1.008, h * .30), (r * .985, h * .305)], ceramic('#2a3a6a'), 28)
    for i in range(cups):
        c = h * .17
        m = Matrix.Translation((r * 1.9 + i * c * 2.5, -.01 - .02 * i, 0))
        b.lathe([(0, .003), (c * .45, .003), (c * .48, 0), (c * .56, 0), (c * .60, .005), (c * .92, c * .55), (c, c * 1.15), (c * .92, c * 1.15), (c * .80, c * .5), (0, c * .25)], mt, 22, m=m, sharp=60)
        b.lathe([(c * .88, c * .95), (0, c * .95)], ceramic('#d8e0d8', coat=1, grime=0), 18, m=m)
    return b.done(at, face, coll)


def can(h=0.122, r=0.033, colour='#c02a24', text_=None, at=(0, 0, 0), face='-Y', seed=0, coll=None, name='can'):
    """a drink can: necked, printed, its rim and tab"""
    b = Build(name, seed)
    pm, al = _mat(colour, lambda c: painted_metal(c, wear=.05, coat=.8, rough=.25, grime=.2, streaks=0, splash=0)), bare_metal('#c0c0c4', streaks=0)
    b.lathe([(0, .004), (r * .72, .003), (r * .80, 0), (r * .86, .002), (r * .98, h * .07), (r, h * .09)], al, 30)
    b.lathe([(r, h * .09), (r, h * .88)], pm, 30)
    b.lathe([(r, h * .88), (r * .86, h * .965), (r * .88, h * .985), (r * .86, h), (r * .80, h * .985), (r * .78, h * .96), (0, h * .96)], al, 30, sharp=50)
    w = plastic(b.r.choice(['#f0e8d8', '#f0d040', '#f4f4f4']), grime=0)
    wave = lambda a, k: h * (.34 + .07 * math.sin(a * 2 + k))
    n = 30
    for k in range(n):
        a0, a1 = 2 * math.pi * k / n, 2 * math.pi * (k + 1) / n
        R_ = r * 1.004
        b.add([(R_ * math.cos(a), R_ * math.sin(a), z) for a, z in ((a0, wave(a0, 0)), (a1, wave(a1, 0)), (a1, wave(a1, 0) + h * .05), (a0, wave(a0, 0) + h * .05))], [[0, 1, 2, 3]], w, tone=.5)
    t = text_ or b.r.choice(['コーラ', 'お茶', 'サイダー', 'コーヒー'])
    lay = lambda v: np.stack([r * 1.008 * np.sin(v[:, 0] / r), -r * 1.008 * np.cos(v[:, 0] / r), v[:, 2]], 1)
    b.text(t, r * .50, w, (0, 0, h * .66), 0, 0, .0006, warp=lay)
    b.tube([(-.006, -.004, h * .972), (.006, -.004, h * .972), (.007, .008, h * .975), (-.007, .008, h * .975)], .0012, al, 6, closed=True)
    return b.done(at, face, coll)


def plate(r=0.10, colour=None, food='gyoza', at=(0, 0, 0), face='-Y', seed=0, coll=None, name='plate'):
    """food: 'gyoza', 'skewers' (yakitori, dango), 'onigiri', 'fish' or None"""
    b = Build(name, seed)
    mt = _mat(colour, lambda c: ceramic(c or b.r.choice(['#d8d4c8', '#3a4a5e', '#8a9a90'])))
    b.lathe([(0, .004), (r * .5, .004), (r * .52, 0), (r * .6, 0), (r * .64, .005), (r * .95, .018), (r, .021), (r * .97, .024), (r * .66, .011), (0, .009)], mt, 40, sharp=50)
    brown, z = surface('fried', (.52, .26, .08), grain='blotch', vary=.45, rough=.45, wear=0, grime=.2, streaks=0, splash=0, coat=.25), .011
    if food == 'gyoza':
        dough = surface('dough', (.72, .58, .38), grain='blotch', vary=.25, rough=.5, wear=0, grime=.2, streaks=0, splash=0, coat=.2)
        for i in range(5):
            m = Matrix.Translation(((i - 2) * r * .26, b.r.uniform(-.004, .004), z)) @ Matrix.Rotation(math.radians(82 + b.r.uniform(-6, 6)), 4, 'Z')
            b.sheet(lambda u, v: ((u - .5) * r * .95, (v - .5) * r * .30 * np.sin(np.pi * u) ** .6 + .006 * np.sin(u * np.pi), np.sin(np.pi * v) ** .7 * np.sin(np.pi * u) ** .5 * r * .22 * (1 + .10 * np.sin(u * 30) * (v > .6))), 18, 8, dough, .002, m=m)
            b.lathe([(0, 0), (r * .12, 0), (r * .13, .003), (0, .004)], brown, 12, m=m @ Matrix.Diagonal((3.2, 1, 1, 1)))
    elif food == 'skewers':
        st = varnished_wood('#c8a468', coat=0)
        for i in range(3):
            m = Matrix.Translation((-r * .15, (i - 1) * r * .45, z + .014)) @ Matrix.Rotation(math.radians(b.r.uniform(-7, 7)), 4, 'Z')
            b.tube([(-r * .75, 0, 0), (r * 1.25, 0, .006)], .0016, st, 6, m=m)
            for k in range(4):
                q = r * .15
                b.lathe([(0, -q * .9), (q * .75, -q * .75), (q, 0), (q * .75, q * .75), (0, q * .9)], brown if i % 2 == 0 else ceramic(['#d88a9a', '#e8e0c8', '#7a9a50', '#e8e0c8'][k], grime=0), 12, 'X', m=m @ Matrix.Translation((-r * .5 + k * q * 1.9, 0, 0)), sharp=80)
    elif food == 'onigiri':
        rice, nori = surface('rice', (.80, .78, .72), grain='speckle', vary=.12, rough=.7, bump=1.0, wear=0, grime=.1, streaks=0, splash=0), plastic('#101610', rough=.6)
        for x in (-r * .36, r * .36):
            s_ = r * .40
            m = Matrix.Translation((x, .01, z)) @ xform(rx=-8, rz=b.r.uniform(-15, 15))
            b.prism([(-s_, .1 * s_), (-s_ * .8, 0), (s_ * .8, 0), (s_, .1 * s_), (s_ * .95, .35 * s_), (.22 * s_, 1.55 * s_), (-.22 * s_, 1.55 * s_), (-s_ * .95, .35 * s_)], s_ * .8, rice, s_ * .16, m=m)
            b.box(-s_ * .42, s_ * .42, -s_ * .815, .002, -.001, s_ * .72, nori, .002, m=m)
    elif food == 'fish':
        sk = surface('fish', (.34, .30, .26), grain='blotch', vary=.6, rough=.3, wear=0, grime=.1, streaks=0, splash=0, coat=.6)
        b.sheet(lambda u, v: ((u - .5) * r * 1.5, np.cos(v * 2 * np.pi) * r * .24 * np.sin(np.pi * np.clip(u * .88 + .04, 0, 1)) ** .6 + np.sin(u * 3) * .008, z + .010 + np.sin(v * 2 * np.pi) * .010 * np.sin(np.pi * np.clip(u * .9 + .03, 0, 1)) ** .5), 22, 14, sk)
        b.sheet(lambda u, v: (r * (.70 + .25 * u), (v - .5) * r * .5 * (.3 + u), z + .010 + 0 * u), 4, 4, sk, .002)
        b.lathe([(0, 0), (r * .16, 0), (r * .17, .004), (0, .006)], ceramic('#e8d850', grime=0), 14, m=Matrix.Translation((-r * .2, -r * .55, z)))
    return b.done(at, face, coll)


def teapot(h=0.12, colour=None, at=(0, 0, 0), face='-Y', seed=0, coll=None, name='teapot'):
    """an iron or clay pot with its spout, lid and hoop handle"""
    b = Build(name, seed)
    mt = _mat(colour, lambda c: ceramic(c or '#2e3436', coat=.25, rough=.45, bump=.5))
    r = h * .62
    b.lathe([(0, 0), (r * .6, 0), (r * .72, .004), (r * .98, h * .25), (r, h * .38), (r * .88, h * .58), (r * .52, h * .70), (r * .48, h * .72)], mt, 32)
    b.lathe([(r * .50, h * .715), (r * .50, h * .74), (r * .3, h * .79), (r * .08, h * .80), (r * .12, h * .86), (r * .08, h * .90), (0, h * .905)], mt, 24)
    b.tube(smooth_path([(r * .85, 0, h * .30), (r * 1.25, 0, h * .42), (r * 1.45, 0, h * .66)], 6), [h * (.085 - .045 * i / 12) for i in range(13)], mt, 12)
    b.tube([(math.cos(t) * r * .78, 0, h * .55 + math.sin(t) * h * .62) for t in np.linspace(0, math.pi, 17)], .0034, bare_metal('#4a3a2c'), 8)
    return b.done(at, face, coll)


def snack_bag(w=0.13, h=0.18, colour=None, text_=None, at=(0, 0, 0), face='-Y', seed=0, coll=None, name='snack_bag'):
    """a plump printed bag, crimped at both ends"""
    b = Build(name, seed)
    c = colour or b.r.choice(['#d84030', '#e8b030', '#3a8a4a', '#3a6ab0', '#d8709a'])
    mt = _mat(c, lambda q: plastic(q, rough=.22, coat=.5, grime=.1, bump=.15))
    ph = b.r.uniform(0, 6)
    puff = lambda u, v: np.sin(np.pi * np.clip((v - .09) / .82, 0, 1)) ** .55 * np.sin(np.pi * u) ** .5
    for sd in (-1, 1):
        f = lambda u, v, sd=sd: ((u - .5) * w * (1 - .05 * puff(.5 + 0 * u, v)), sd * (.001 + .030 * puff(u, v) + .0016 * np.sin(u * 40 + ph) * (np.abs(v - .5) > .36)), v * h)
        b.sheet(f if sd < 0 else (lambda u, v, f=f: f(1 - u, v)), 22, 18, mt)
    w_ = plastic('#f8f0d8', grime=0)
    lay = lambda v: np.stack([v[:, 0], -.0325 * (np.sin(np.pi * np.clip((v[:, 2] / h - .09) / .82, 0, 1)) ** .55) * np.sin(np.pi * np.clip(v[:, 0] / w + .5, 0, 1)) ** .5 - .0015, v[:, 2]], 1)
    t = text_ or b.r.choice(['ポテト', 'えびせん', 'チョコ', 'あられ'])
    b.text(t, min(h * .17, w * .8 / len(t)), w_, (0, 0, 0), 0, 0, .001, warp=lambda v: lay(v + (0, 0, h * .68)))
    disc = [(math.cos(a) * w * .25, math.sin(a) * w * .22 + h * .36) for a in np.linspace(0, 2 * math.pi, 25)[:-1]]
    v = lay(np.array([(x, 0, z) for x, z in disc] + [(0, 0, h * .36)]))
    b.add(v - (0, .0008, 0), [[i, (i + 1) % 24, 24] for i in range(24)], plastic(b.r.choice(['#f0c050', '#f4e8c8', '#a85a28']), grime=0), smooth=True)
    return b.done(at, face, coll)


def soy(h=0.13, colour=None, at=(0, 0, 0), face='-Y', seed=0, coll=None, name='soy'):
    """a table bottle of soy sauce, its red spouted cap"""
    b = Build(name, seed)
    r = h * .26
    k = [(0, .01), (.95, 0), (1, .03), (1.0, .18), (.80, .45), (.46, .70), (.40, .80)]
    b.lathe([(a * r, z * h) for a, z in k], tinted_glass('#d8e0dc', .7), 24)
    b.lathe([(0, .012 * h)] + [(a * r * .9, z * h) for a, z in k[1:5]] + [(0, .45 * h)], plastic('#1a0a06', rough=.1, coat=.8, grime=0), 20)
    rd = _mat(colour, lambda c: plastic(c or '#b82820', coat=.4, grime=.2))
    b.lathe([(r * .38, h * .78), (r * .52, h * .78), (r * .52, h * .90), (r * .34, h * .96), (0, h * .97)], rd, 20)
    for s in (-1, 1):
        b.tube([(s * r * .3, 0, h * .90), (s * r * .8, 0, h * .96)], [r * .16, r * .08], rd, 8)
    return b.done(at, face, coll)


def books(w=0.25, h=0.20, d=0.14, colours=None, at=(0, 0, 0), face='-Y', seed=0, coll=None, name='books'):
    """a row of books or magazines, one leaning. Origin: the middle of its foot"""
    b = Build(name, seed)
    cs = colours or ['#a83a30', '#2e4a6a', '#d8c8a0', '#4a6a4a', '#c88a3a', '#5a3a5a', '#e0d8c8', '#2a2a30']
    x = -w / 2
    pg = cardboard('#e0d4b8', vary=.05)
    while x < w / 2 - .012:
        t, hh, dd = b.r.uniform(.011, .030), h * b.r.uniform(.72, 1.0), d * b.r.uniform(.8, 1)
        last = x + t > w / 2 - .035
        m = Matrix.Translation((x, 0, 0)) @ (xform(ry=-9) if last else Matrix())
        cv = plastic(b.r.choice(cs), rough=.5, vary=.12, wear=.35)
        b.box(0, t, -dd / 2, dd / 2, 0, hh, cv, .0012, m=m)
        b.box(.0016, t - .0016, -dd / 2 + .004, dd / 2 + .0006, .003, hh + .0006, pg, 0, m=m)
        for z in (.15, .82):
            b.box(-.0002 + t * .12, t * .88, -dd / 2 - .0006, -dd / 2 + .002, hh * z, hh * z + .006, plastic('#d8b860', grime=0), 0, m=m)
        x += t + .0012
    return b.done(at, face, coll)


def framed_print(w=0.40, h=0.50, kind=None, frame=None, at=(0, 0, 0), face='-Y', seed=0, coll=None, name='framed_print'):
    """a small picture under its frame, in cut paper. kind 'fuji', 'sun', 'wave', 'cat' or 'flowers'"""
    b = Build(name, seed)
    kind = kind or b.r.choice(['fuji', 'sun', 'wave', 'flowers'])
    fm = _mat(frame, lambda c: varnished_wood(c or '#2e1c14', streaks=0))
    t = min(w, h) * .07
    for s in (-1, 1):
        b.box(-w / 2, w / 2, -.026, 0, *sorted((s * h / 2, s * (h / 2 - t))), fm, .004)
        b.box(*sorted((s * w / 2, s * (w / 2 - t))), -.0255, 0, -h / 2 + t, h / 2 - t, fm, .004)
    W_, H_ = w - 2 * t, h - 2 * t
    pp = lambda c: cardboard(c, vary=.06, wear=0, grime=.15)
    sky = {'fuji': '#e08a68', 'sun': '#e8d8b0', 'wave': '#e8dcc0', 'cat': '#d8a0a0', 'flowers': '#2a3a4a'}[kind]
    b.box(-W_ / 2, W_ / 2, -.010, -.002, -H_ / 2, H_ / 2, pp(sky), 0)
    y = [-.0105]

    def cut(poly, c):
        y[0] -= .0006
        b.prism([(px * W_ / 2, pz * H_ / 2) for px, pz in poly], .0006, pp(c), 0, m=Matrix.Translation((0, y[0], 0)))
    disc = lambda cx, cz, r, n=26: [(cx + r * math.cos(a), cz + r * W_ / H_ * math.sin(a)) for a in np.linspace(0, 2 * math.pi, n + 1)[:-1]]
    if kind == 'fuji':
        cut(disc(.45, .5, .2), '#f0d8a0')
        cut([(-1, -.35), (-.15, .42), (.15, .42), (1, -.35), (1, -1), (-1, -1)], '#3a3a5e')
        cut([(-.37, .22), (-.15, .42), (.15, .42), (.37, .22), (.2, .12), (.06, .22), (-.1, .08), (-.22, .2)], '#f0e8e0')
        cut([(-1, -.5), (-.5, -.42), (0, -.55), (.6, -.45), (1, -.55), (1, -1), (-1, -1)], '#1e2a34')
    elif kind == 'sun':
        cut(disc(0, .12, .58), '#c83a28')
        for i in range(3):
            cut([(-1, -.35 - i * .2), (-.3, -.28 - i * .2), (.3, -.38 - i * .2), (1, -.30 - i * .2), (1, -.42 - i * .2), (-1, -.45 - i * .2)], ['#2a4a6a', '#3a6a8a', '#1e3450'][i])
    elif kind == 'wave':
        cut(disc(.4, .5, .22), '#c84a30')
        cut([(-1, -.1), (-.7, .35), (-.3, .55), (.05, .42), (.2, .15), (-.02, .25), (-.25, .18), (-.3, -.1), (.1, -.35), (1, -.25), (1, -1), (-1, -1)], '#2a4a7a')
        cut([(-.7, .30), (-.3, .50), (.05, .38), (.16, .18), (0, .29), (-.28, .28), (-.5, .12)], '#e8ecea')
        cut([(-1, -.55), (-.3, -.45), (.4, -.62), (1, -.5), (1, -1), (-1, -1)], '#1c3256')
    elif kind == 'cat':
        cut([(-.6, -1), (-.55, -.2), (-.5, .55), (-.25, .28), (.25, .28), (.5, .55), (.55, -.2), (.6, -1)], '#2a2428')
        for x in (-.24, .24):
            cut(disc(x, .02, .11), '#e8c840')
            cut(disc(x, .02, .035), '#101010')
    else:
        for i in range(7):
            x, z = b.r.uniform(-.65, .65), b.r.uniform(-.1, .7)
            cut([(x - .012, z), (x + .012, z), (.03, -1), (-.03, -1)], '#4a6a44')
            for k in range(5):
                a = k * 2 * math.pi / 5
                cut(disc(x + .12 * math.cos(a), z + .12 * math.sin(a) * W_ / H_, .09, 10), ['#d86a7a', '#e8a8b0', '#e8d8c0'][i % 3])
            cut(disc(x, z, .05, 10), '#e8c050')
    if True:
        b.box(-W_ / 2, W_ / 2, -.0185, -.0175, -H_ / 2, H_ / 2, glass(dirt=0), 0)
    return b.done(at, face, coll)


def pendant(drop=0.6, r=0.12, kind='enamel', colour=None, watts=30.0, glow_='#ffe6b8', at=(0, 0, 0), face='-Y', seed=0, coll=None, name='pendant'):
    """a lamp hanging from the ceiling (origin: its hook). kind 'enamel' (a cone), 'paper' (a round paper globe) or 'bulb'"""
    b = Build(name, seed)
    z = -drop
    b.lathe([(0, 0), (.03, 0), (.026, -.018), (0, -.02)][::-1], plastic('#1a1a1c'), 16)
    b.tube([(0, 0, 0), (0, 0, z + (r * 1.0 if kind != 'paper' else r * 1.9))], .0028, rubber(), 6)
    if kind == 'paper':
        b.lathe([(r * math.sin(t) * (1 - .02 * abs(math.sin(t * 9))), z + r * .9 - r * .9 * math.cos(t)) for t in np.linspace(.12, math.pi - .12, 40)], washi(glow_, 1.0, (r, .5), .5), 32, sharp=80)
        lz = z - .05
    elif kind == 'enamel':
        b.lathe([(r, z), (r * 1.02, z + .004), (r * .75, z + r * .30), (r * .33, z + r * .62), (r * .17, z + r * .85), (0, z + r * .88)], _mat(colour, lambda c: enamel(c or '#26403c')), 32)
        b.lathe([(0, z + r * .58), (r * .30, z + r * .57), (r * .71, z + r * .26), (r * .98, z + .001)], ceramic('#e8dcc4', grime=0), 32)
        lz = z - .03
    if kind != 'paper':
        q = r * .26
        b.lathe([(0, z - q * .4), (q * .72, z - q * .1), (q, z + q * .6), (q * .6, z + q * 1.5), (q * .4, z + q * 1.9), (0, z + q * 2)], emissive(glow_, 3.0), 16)
        lz = z - q * .8 - .02
    if watts:
        b.light((0, 0, lz), watts, (1.0, .66, .36), .06)
    return b.done(at, face, coll)


def stock(w, h, d=0.22, rows=3, kinds=('bottle', 'jar', 'box', 'cup', 'sake', 'can', 'books'), wood=None, back=False, density=1.0, at=(0, 0, 0), face='-Y', seed=0, coll=None, name='stock'):
    """shelves on a wall, filled with real small things (origin: bottom middle of their back). kinds: among 'bottle' 'beer'
    'wine' 'ramune' 'jar' 'box' 'bag' 'bowl' 'cup' 'glass' 'tea' 'sake' 'can' 'books' 'plate' 'teapot' 'soy' 'plant';
    density: 1 packed, .6 with air; back: a board behind"""
    b = Build(name, seed)
    r, wd = b.r, _mat(wood, lambda c: varnished_wood(c or '#5a321a', streaks=0))
    gap = h / rows
    for i in range(rows):
        b.box(-w / 2, w / 2, -d, 0, i * gap, i * gap + .020, wd, .004)
    for s in (-1, 1):
        b.box(*sorted((s * w / 2, s * (w / 2 + .020))), -d, 0, -.02, h + .01, wd, .004)
    if back:
        b.box(-w / 2, w / 2, -.008, 0, 0, h, wd, 0, along=0)
    kids, P = [], dict(coll=coll)
    for i in range(rows):
        x, z = -w / 2 + .03, i * gap + .020
        room_ = gap - .035
        while x < w / 2 - .04:
            k, sd = r.choice(kinds), r.random()
            y = -d * .5
            q = None
            if k in ('bottle', 'beer', 'wine', 'ramune'):
                hh = min(room_, r.uniform(.22, .31))
                q = (hh * .27, lambda X: bottle(hh, hh * .125, r.choice(['#2e5a34', '#5a3018', '#9ab8b0', '#2a3a6a']) if k != 'ramune' else '#8ac0c8', r.choice(['#e0d2b0', '#d8c8c0', '#c83a30', '#e8e0d0']), kind=r.choice(['sake', 'jug', 'wine']) if k == 'bottle' else k, at=(X, y, z), seed=sd, **P))
            elif k == 'jar':
                hh = min(room_, r.uniform(.14, .20))
                q = (hh * .74, lambda X: jar(hh, hh * .35, [r.choice(['#d04a3a', '#e0a030', '#6a9a4a', '#d87a9a', '#e8d8b0', '#7a4ab0', '#4a9ac0']) for _ in range(2)], r.choice(['#a83028', '#c8a040', '#305a7a', '#d8d0c0']), at=(X, y, z), seed=sd, **P))
            elif k == 'box':
                ww, hh = r.uniform(.08, .16), min(room_, r.uniform(.09, .18))
                q = (ww + .008, lambda X: carton(ww, d * .68, hh, r.choice(['#c8553a', '#d8a040', '#4a7a8a', '#e0d0b0', '#8a3a5a', '#3a6a4a']), tape=False, label=r.choice(['茶', '菓子', '米', None]), at=(X, y, z), seed=sd, **P))
            elif k == 'bag':
                hh = min(room_, .17)
                q = (.13, lambda X: snack_bag(.12, hh, at=(X, y - .02, z), seed=sd, **P))
            elif k == 'bowl':
                def q_(X):
                    for t in range(r.randint(2, 4)):
                        o = bowl(.055, .045, r.choice(['#7a2018', '#2a4a6a', '#d8d0c0']), at=(X, y, z + t * .020), seed=t, **P)
                        kids.append(o)
                    return None
                q = (.125, q_)
            elif k in ('cup', 'glass', 'tea'):
                kk = {'cup': r.choice(['tea', 'glass']), 'glass': 'glass', 'tea': 'tea'}[k]
                q = (.082, lambda X: cup(kk, at=(X, y, z), seed=sd, **P))
            elif k == 'sake':
                q = (.16, lambda X: sake_set(min(room_, .13), at=(X - .035, y, z), seed=sd, **P))
            elif k == 'can':
                q = (.073, lambda X: can(min(room_, .122), colour=r.choice(['#c02a24', '#2a6ab0', '#2e7a44', '#d8a030', '#e0e0e0', '#1c1c20']), at=(X, y, z), face=r.uniform(-25, 25), seed=sd, **P))
            elif k == 'books':
                ww = r.uniform(.14, .26)
                q = (ww + .01, lambda X: books(ww, min(room_, .20), d * .7, at=(X, y, z), seed=sd, **P))
            elif k == 'plate':
                q = (.16, lambda X: plate(.072, food=r.choice(['gyoza', 'skewers', 'onigiri', 'fish']), at=(X, y, z), seed=sd, **P))
            elif k == 'teapot':
                q = (.19, lambda X: teapot(min(room_, .12), at=(X - .02, y, z), seed=sd, **P))
            elif k == 'soy':
                q = (.085, lambda X: soy(min(room_, .13), at=(X, y, z), seed=sd, **P))
            elif k == 'plant':
                q = (.14, lambda X: potted_plant(min(room_, .20), .045, at=(X, y, z), seed=sd, **P))
            if q is None or x + q[0] > w / 2 - .015:
                x += .05
                continue
            o = q[1](x + q[0] / 2)
            if o is not None:
                kids.append(o)
            x += q[0] + .004 + r.random() * .10 * (1.25 - density)
    ob = b.done(at, face, coll)
    M = ob.matrix_world.copy()
    for o in kids:
        o.parent = ob
    return ob


def puddle(w=1.2, d=0.5, seed=0, at=(0, 0, 0), coll=None, name='puddle'):
    """one puddle of standing rain, its edge torn, on flat ground: lay it where the painting has one. Origin: its middle, on
    the ground"""
    b = Build(name, seed)
    r = b.r
    ph = [r.uniform(0, 6.28) for _ in range(4)]
    n = 90
    R_ = lambda a: 1 + .16 * math.sin(2 * a + ph[0]) + .11 * math.sin(3 * a + ph[1]) + .06 * math.sin(7 * a + ph[2]) + .03 * math.sin(17 * a + ph[3])
    P = [(math.cos(a) * w / 2 * R_(a), math.sin(a) * d / 2 * R_(a), .0022) for a in np.linspace(0, 2 * math.pi, n + 1)[:-1]]
    b.add(P, [list(range(n))], water(cover=1.6), n=np.tile((0., 0., 1.), (n, 1)))
    b.add([(x * 1.10 + .004, y * 1.16, .0010) for x, y, _ in P], [list(range(n))], _damp(), n=np.tile((0., 0., 1.), (n, 1)))
    return b.done(at, '-Y', coll)


def _damp():
    """the darker, damp ring round a puddle"""
    def make(mt, g):
        g.nt.links.new(g.n('ShaderNodeBsdfTransparent', {'Color': (.50, .48, .54)}).outputs[0], g.n('ShaderNodeOutputMaterial').inputs[0])
        mt['kit_colour'], mt['kit_rough'], mt['kit_metal'] = (.05, .05, .06), .4, 0.0
    return _cached('damp', (), make)


def stool(h=0.46, r=0.16, seat=None, legs=None, kind='wood', at=(0, 0, 0), face='-Y', seed=0, coll=None, name='stool'):
    """kind 'wood' (four splayed legs) or 'bar' (a padded seat on a steel frame)"""
    b = Build(name, seed)
    if kind == 'bar':
        sm, lm = _mat(seat, lambda c: plastic(c or '#a02a24', coat=.3)), _mat(legs, bare_metal)
        b.lathe([(0, h - .055), (r * .97, h - .055), (r, h - .05), (r, h - .035)], lm, 36)
        b.lathe([(r * .98, h - .036), (r * 1.03, h - .022), (r * .98, h - .008), (r * .8, h), (0, h + .002)], sm, 36, sharp=60)
    else:
        sm = _mat(seat, lambda c: varnished_wood(c or '#8a5a32'))
        lm = _mat(legs, lambda c: sm if c is None else varnished_wood(c))
        b.lathe([(0, h - .034), (r * .93, h - .034), (r, h - .026), (r, h - .008), (r * .95, h), (r * .75, h - .003), (0, h - .005)], sm, 40)
    ft = []
    for i in range(4):
        a = math.pi / 4 + i * math.pi / 2
        p, q = Vector((r * .62 * math.cos(a), r * .62 * math.sin(a), h - .034)), Vector((r * 1.02 * math.cos(a), r * 1.02 * math.sin(a), 0))
        b.tube([q, q.lerp(p, .5), p], [.012, .0155, .0135] if kind == 'wood' else .010, lm, 12)
        ft.append((p, q))
    for k, t in ((0, .62), (1, .70)) if kind == 'wood' else ((0, .7), (1, .7)):
        for i in (0, 2) if kind == 'wood' else (0, 1, 2, 3):
            i = i + k if kind == 'wood' else i
            A, B2 = ft[i % 4], ft[(i + 1) % 4]
            b.tube([A[0].lerp(A[1], t), B2[0].lerp(B2[1], t)], .009 if kind == 'wood' else .007, lm, 10)
    return b.done(at, face, coll)


def paving(w, d, slab=(0.42, 0.30), mat=None, kerb=True, thick=0.15, at=(0, 0, 0), face='-Y', seed=0, coll=None, name='paving', wet=0.75, puddles=0.35):
    """a piece of sidewalk: slabs, joints, a kerb on its front (-Y) edge. Origin: its front edge's middle, at ROAD height;
    its top is `thick` higher. puddles: how much of it lies under standing rain (0: none)"""
    b = Build(name, seed)
    mt = _mat(mat, lambda c: stone(c or '#827d92', rough=.52 - .28 * wet, rough_var=.22, bump=.45, coat=min(1.0, 1.25 * wet), coat_rough=.17, wet=wet * (.35 if puddles else 1)))
    k0 = .15 if kerb else 0
    b.box(-w / 2, w / 2, .01, d, 0, thick - .012, concrete('#2a262a'), 0)
    ny, nx = max(1, round((d - k0) / slab[1])), max(1, round(w / slab[0]))
    for j in range(ny):
        for i in range(-1, nx + 1):
            x0 = -w / 2 + (i + (.5 if j % 2 else 0)) * w / nx
            a, c = max(-w / 2, x0), min(w / 2, x0 + w / nx)
            if c - a > .02:
                y = k0 + (d - k0) * j / ny
                e = b.r.uniform(-.0025, .0015)
                b.box(a + .003, c - .003, y + .003, y + (d - k0) / ny - .003, thick - .05, thick + e, mt, .005, .0012, 0)
    if kerb:
        n = max(1, round(w / .9))
        for i in range(n):
            b.box(-w / 2 + w * i / n + .003, -w / 2 + w * (i + 1) / n - .003, 0, k0, 0, thick, concrete('#5c5866', wet=wet * .6, splash=0, streaks=.2), .016, .002)
    if puddles and wet:
        b.sheet(lambda u, v: ((u - .5) * w, k0 + .02 + v * (d - k0 - .02), thick + .0032 + 0 * u), 1, 1, water(cover=puddles, scale=.62))
    return b.done(at, face, coll)


def marking(w=None, d=None, text_=None, height=1.6, length=None, colour='#b9b4c4', worn=0.5, at=(0, 0, 0), face='-Y', coll=None, name='marking'):
    """white paint on the road, worn: a w x d band, or lettering (text_, `height` along the road, `length` across it).
    Origin: its middle, on the ground; read from the side of `face`"""
    b = Build(name)
    c = globals()['colour'](colour)
    mt = surface('road_paint', c, grain='speckle', vary=.18, rough=.55, bump=.4, wear=0, flakes=.35 + .9 * worn, wear_col='#3a3640' if False else (.045, .04, .05),
                 grime=0, streaks=0, splash=0, wet=.35)
    if text_:
        v, f = _text_mesh(text_, height, 0, 0, .0, None, None, False, 1.0, False)
        v = v.copy()
        if length:
            v[:, 0] *= length / max(1e-6, np.ptp(v[:, 0]))
        b.add(np.stack([v[:, 0], v[:, 2], np.full(len(v), .004)], 1), f, mt, n=np.tile((0., 0., 1.), (sum(map(len, f)), 1)))
    else:
        b.sheet(lambda u, q: ((u - .5) * w, (q - .5) * d, .004 + 0 * u), 1, 1, mt)
    return b.done(at, face, coll)


def step(w, d=0.32, h=0.15, mat=None, at=(0, 0, 0), face='-Y', seed=0, coll=None, name='step'):
    """a worn stone step before a door. Origin: the middle of its back, on the ground"""
    b = Build(name, seed)
    b.box(-w / 2, w / 2, -d, 0, -.02, h, _mat(mat, lambda c: stone(c or '#575160', wet=.5, wear=.7)), .009, .004)
    return b.done(at, face, coll)


def lattice(w, h, pitch=0.055, bar=0.022, depth=0.05, frame=None, back=None, watts=None, at=(0, 0, 0), face='-Y', seed=0, coll=None, name='lattice'):
    """a slatted transom or window screen (koshi). Origin: bottom middle of its back. back: the lit paper behind the slats
    (a poster box, a hex colour, a material) or None"""
    b = Build(name, seed)
    fm = _mat(frame, lambda c: varnished_wood(c or '#4a2a1c'))
    f = .035
    for s in (-1, 1):
        b.box(*sorted((s * w / 2, s * (w / 2 - f))), -depth, .02, 0, h, fm, .004)
        z = 0 if s < 0 else h - f
        b.box(-w / 2 + f, w / 2 - f, -depth + .001, .02, z, z + f, fm, .004)
    n = max(2, round((w - 2 * f) / pitch))
    for i in range(1, n):
        x = -w / 2 + f + (w - 2 * f) * i / n
        b.box(x - bar / 2, x + bar / 2, -depth * .8, -depth * .2, f, h - f, fm, .003, .0008, 2)
    b.box(-w / 2 + f, w / 2 - f, -depth * .2, -depth * .05, h * .5 - .01, h * .5 + .01, fm, .002)
    if back is not None:
        pm = back if isinstance(back, bpy.types.Material) else washi(back)
        b.box(-w / 2 + f * .5, w / 2 - f * .5, .004, .006, f * .5, h - f * .5, pm, 0)
        b.light((0, -depth - .06, h / 2), 8.0 * w * h if watts is None else watts, (1.0, .62, .32), (w * .9, h * .8), 'AREA', to=(0, -1, -.4))
    return b.done(at, face, coll)


def shutter(w, h, colour=None, box_h=0.26, down=1.0, at=(0, 0, 0), face='-Y', seed=0, coll=None, name='shutter'):
    """a rolling steel shutter: its housing, side rails, ribbed curtain, bottom bar, handle and lock. down: 1 closed .. 0
    open. Origin: bottom middle, on the wall; h: under the housing"""
    b = Build(name, seed)
    mt = _mat(colour, lambda c: painted_metal(c or '#56606c', streaks=.7, grime=.8, flakes=.12, wear_metal=.3, wear_col=(.12, .06, .04)))
    st = galvanised()
    for s in (-1, 1):
        b.box(*sorted((s * w / 2, s * (w / 2 + .055))), -.055, 0, 0, h, st, .004)
        b.box(*sorted((s * (w / 2 - .02), s * (w / 2 + .01))), -.056, -.046, 0, h, st, .002)
    b.box(-w / 2 - .07, w / 2 + .07, -.24, 0, h, h + box_h, mt, .012)
    b.box(-w / 2 - .075, w / 2 + .075, -.25, -.0, h + box_h - .012, h + box_h + .008, mt, .004)
    z0, p = h * (1 - down), .075
    n = max(1, round((h - z0) / p))
    prof = [(0, .0), (.10, -.009), (.45, -.013), (.80, -.009), (.92, .0), (.96, .006), (1.0, .006)]
    for i in range(n):
        a, q = z0 + (h - z0) * i / n, (h - z0) / n
        zs, ys = np.array([v[0] for v in prof]), np.array([v[1] for v in prof])
        b.sheet(lambda u, v: ((u - .5) * w, -.026 + np.interp(v, zs, ys), a + v * q), 1, 14, mt, .0016, edge=False)
    b.box(-w / 2 + .004, w / 2 - .004, -.046, -.012, z0, z0 + .055, st, .004)
    for s in (-1, 1):
        x = s * w * .22
        b.tube(bend_path([(x - .05, -.044, z0 + .03), (x - .05, -.075, z0 + .03), (x + .05, -.075, z0 + .03), (x + .05, -.044, z0 + .03)], .012, 4), .005, st, 8)
    b.lathe([(.022, 0), (.022, .004), (.016, .008), (.006, .008), (.006, .004), (0, .004)], bare_metal('#b8b0a0'), 18,
            m=Matrix.Translation((0, -.040, z0 + (h - z0) * .42)) @ Matrix.Rotation(math.pi / 2, 4, 'X'))
    return b.done(at, face, coll)


def room(w, d, h, kind='shop', walls=None, floor=None, watts=None, seed=0, at=(0, 0, 0), face='-Y', coll=None, name='room'):
    """an interior to put behind a glazed or open front: floor, walls, beamed ceiling, hanging lamps, and its furniture.
    kind 'ramen' (counter, stools, shelves of bottles and bowls, menu strips), 'shop' (shelves of jars and boxes on three
    sides, a counter), 'living' (a table, a shelf, a picture, a plant), 'empty'. Origin: bottom middle of its open front;
    it goes back to y = +d."""
    b = Build(name, seed)
    r = b.r
    wm = _mat(walls, lambda c: plaster(c or {'ramen': '#a87c4c', 'living': b.r.choice(['#7c8a78', '#8a8698', '#a8907c']), 'shop': b.r.choice(['#b8a888', '#8a9aa0'])}.get(kind, '#a87c4c'), grime=.4, streaks=0, splash=0))
    fl = _mat(floor, lambda c: varnished_wood(c or '#6a4426'))
    wd, dk = varnished_wood('#5a321a', streaks=0), varnished_wood('#3a2014', streaks=0)
    n = max(2, round(w / .16))
    for i in range(n):
        b.box(-w / 2 + w * i / n + .001, -w / 2 + w * (i + 1) / n - .001, 0, d, -.02, 0, fl, .002, along=1)
    b.box(-w / 2 - .02, w / 2 + .02, d, d + .02, 0, h, wm, 0)
    for s in (-1, 1):
        b.box(*sorted((s * w / 2, s * (w / 2 + .02))), 0, d, 0, h, wm, 0)
        b.box(*sorted((s * w / 2, s * (w / 2 - .02))), .02, d, 0, .75, wd, .004, along=1)
    b.box(-w / 2, w / 2, d - .02, d, 0, .75, wd, .004)
    b.box(-w / 2 - .02, w / 2 + .02, 0, d + .02, h, h + .02, plaster('#7a6248', streaks=0), 0)
    for i in range(max(2, round(d / .6))):
        y = d * (i + .5) / max(2, round(d / .6))
        b.box(-w / 2, w / 2, y - .035, y + .035, h - .09, h, dk, .004)
    kids = []
    P = dict(coll=coll)

    def shelf(x0, x1, y, z, dep, what):
        b.box(x0, x1, y - dep, y, z - .02, z, wd, .004)
        x = x0 + .07
        while x < x1 - .05:
            if r.random() < .10:                                         # (a gap: something was taken)
                x += r.uniform(.05, .16)
                continue
            k = r.choice(what)
            yy = y - dep * r.uniform(.38, .62)
            if k == 'box' and r.random() < .55:
                if r.random() < .5:
                    kids.append(snack_bag(.11, .16, at=(x + .03, yy, z), seed=r.random(), **P))
                    x += .13
                else:
                    kids.append(can(colour=r.choice(['#c02a24', '#2a6ab0', '#2e7a44', '#d8a030']), at=(x, yy, z), face=r.uniform(-20, 20), seed=r.random(), **P))
                    x += .075
            elif k == 'bottle':
                kids.append(bottle(r.uniform(.24, .31), .034, r.choice(['#2e5a34', '#5a3018', '#c8d0c0', '#2a3a6a']), kind=r.choice(['sake', 'jug']), at=(x, yy, z), seed=r.random(), **P))
                x += .085
            elif k == 'jar':
                kids.append(jar(r.uniform(.15, .20), .055, [r.choice(['#d04a3a', '#e0a030', '#6a9a4a', '#d87a9a', '#e8d8b0', '#7a4ab0']) for _ in range(2)], r.choice(['#a83028', '#c8a040', '#305a7a']), at=(x, yy, z), seed=r.random(), **P))
                x += .125
            elif k == 'bowl':
                for q in range(r.randint(2, 4)):
                    kids.append(bowl(.062, .05, r.choice(['#7a2018', '#2a4a6a', '#d8d0c0']), at=(x + .02, yy, z + q * .022), seed=q, **P))
                x += .16
            else:
                ww = r.uniform(.10, .17)
                kids.append(carton(ww, dep * .7, r.uniform(.10, .19), r.choice(['#c8553a', '#d8a040', '#4a7a8a', '#e0d0b0', '#8a3a5a']), tape=False, at=(x + ww / 2 - .04, yy, z), seed=r.random(), **P))
                x += ww + .02

    def lamp(x, y, z, wt):
        b.tube([(x, y, h), (x, y, z + .10)], .003, rubber(), 6)
        b.lathe([(.12, 0), (.122, .004), (.09, .035), (.04, .075), (.02, .10), (0, .105)], enamel('#26403c'), 28, m=Matrix.Translation((x, y, z)))
        b.lathe([(0, .07), (.036, .069), (.086, .031), (.118, .001)], ceramic('#e8dcc4'), 28, m=Matrix.Translation((x, y, z)))
        b.lathe([(0, -.012), (.022, -.004), (.030, .018), (.02, .045), (0, .05)], emissive('#ffe6b8', 4.0), 14, m=Matrix.Translation((x, y, z)))
        b.light((x, y, z - .03), wt, (1.0, .66, .36), .06)
    if kind == 'ramen':
        cy = d * .45
        b.box(-w / 2, w / 2, cy, cy + .05, 0, 1.0, wd, .004, along=2)
        nn = round(w / .12)
        for i in range(nn):
            b.box(-w / 2 + w * i / nn + .002, -w / 2 + w * (i + 1) / nn - .002, cy - .014, cy + .002, .06, .98, wd, .004, .001, 2)
        b.box(-w / 2, w / 2, cy - .18, cy + .28, 1.0, 1.045, varnished_wood('#8a4e24', streaks=0), .010, along=0)
        b.box(-w / 2, w / 2, cy + .28, cy + .34, 1.0, 1.17, wd, .006, along=0)
        k = max(1, round(w / .62))
        for i in range(k):
            x = -w / 2 + w * (i + .5) / k
            kids.append(stool(.66, .15, kind='bar', at=(x, cy - .42, 0), **P))
            if r.random() < .75:
                kids.append(bowl(food='ramen', chopsticks=True, at=(x + r.uniform(-.05, .05), cy - .02, 1.045), seed=i, **P))
            kids.append(soy(.12, at=(x + .2, cy + .16, 1.045), seed=i, **P))
            if r.random() < .8:
                kids.append(cup(r.choice(['beer', 'glass', 'tea']), at=(x + .17, cy - .05, 1.045), seed=i + .3, **P))
            if r.random() < .6:
                kids.append(plate(.07, food=r.choice(['gyoza', 'skewers', 'onigiri']), at=(x - .18, cy + .08, 1.045), seed=i + .6, **P))
            # the chopsticks' pot
            b.lathe([(0, 0), (.026, 0), (.028, .003), (.028, .085), (.024, .085), (.024, .01), (0, .01)], ceramic('#3a4a5a'), 18, m=Matrix.Translation((x + .27, cy + .16, 1.045)))
            for q in range(7):
                a = q * 2.4
                b.tube([(x + .27 + .010 * math.cos(a), cy + .16 + .010 * math.sin(a), 1.05), (x + .27 + .022 * math.cos(a), cy + .16 + .022 * math.sin(a), 1.22)], .0022, varnished_wood('#a8703a'), 5)
        for i, q in enumerate((-.28, .02) if w > 1.5 else (-.1,)):          # the kitchen: stock pots on their range, a hood, ladles
            X0, Y0, R_, H_ = w * q, d - .34, .17 - .03 * i, .30 - .05 * i
            b.lathe([(0, 0), (R_, 0), (R_ + .003, .004), (R_ + .003, H_), (R_ + .012, H_ + .004), (R_ + .012, H_ + .012), (R_ - .004, H_ + .012), (R_ - .004, H_ * .8), (0, H_ * .8)], bare_metal(streaks=.1), 32, m=Matrix.Translation((X0, Y0, .92)))
            b.lathe([(R_ - .006, H_ * .82), (0, H_ * .82)], ceramic('#c89a50', coat=1, grime=0), 24, m=Matrix.Translation((X0, Y0, .92)))
            for t in (-1, 1):
                b.tube(smooth_path([(X0 + t * (R_ + .002), Y0, .92 + H_ * .74), (X0 + t * (R_ + .05), Y0, .92 + H_ * .76), (X0 + t * (R_ + .05), Y0, .92 + H_ * .86), (X0 + t * (R_ + .002), Y0, .92 + H_ * .88)], 4), .006, bare_metal(), 8)
        b.box(-w / 2 + .02, w * .22, d - .56, d - .04, .0, .92, bare_metal('#8a8a90', rough=.4), .008, along=0)
        for z, what in ((1.35, ('bowl', 'bottle')), (1.72, ('bottle', 'jar', 'bottle')), (2.06, ('box', 'jar'))):
            if z < h - .3:
                shelf(-w / 2 + .03, w / 2 - .03, d - .02, z, .20, what)
        for i in range(max(2, round(w / .28))):                             # menu strips
            x = -w / 2 + .15 + i * .28
            if x < w / 2 - .1 and h > 2.3:
                b.box(x - .045, x + .045, d - .235, d - .232, h - .42, h - .12, cardboard('#e8d8a8'), .0005)
                b.text(('ラーメン', '味噌', '餃子', '醤油', '替玉')[i % 5], .058 if i % 5 == 0 else .075, fabric('#7a1a14', thin=0), (x, d - .2355, h - .27), .001, 0, .001, vertical=True)
        for sd in (-1, 1):                                                  # the side walls: a print, menu strips, a shelf
            m = Matrix.Translation((sd * (w / 2 - .001), 0, 0)) @ Matrix.Rotation(math.radians(-90 * sd), 4, 'Z')
            X = lambda y: -y if sd > 0 else y
            y1 = cy - .55 if cy > .9 else cy * .5
            kids.append(framed_print(.42, .56, ('sun', 'wave')[sd > 0], at=tuple(m @ Vector((X(y1), 0, 1.55))), face=-90 * sd, seed=sd, **P))
            for i in range(3):
                y = cy + .02 + i * .22
                if y < d - .3:
                    b.box(X(y) - .05, X(y) + .05, -.004, -.001, 1.45, 1.80, cardboard('#e8d8a8'), .0005, m=m)
                    b.text(('餃子', '味噌', '醤油')[i], .085, fabric('#7a1a14', thin=0), (X(y), -.0045, 1.625), .001, 0, .001, vertical=True, m=m)
        lamp(0 if w < 1.6 else -w * .25, cy - .02, h - .75, (watts or 95) / (1 if w < 1.6 else 2))
        b.light((0, cy - .10, .93), 9.0 * w, (1.0, .58, .28), (w * .9, .06), 'AREA', to=(0, -.35, -1))    # under the counter's edge
        if w >= 1.6:
            lamp(w * .25, cy - .02, h - .75, (watts or 95) / 2)
    elif kind == 'shop':
        z = .35
        while z < h - .35:
            shelf(-w / 2 + .03, w / 2 - .03, d - .02, z, .24, ('jar', 'jar', 'box', 'bottle'))
            z += .34
        for sd in (-1, 1):
            if d > .9:
                kids.append(stock(d * .62, 1.36, .22, 4, ('bag', 'jar', 'can', 'box', 'ramune', 'bag'), at=(sd * (w / 2 - .002), d * .62, .45), face=-90 * sd, seed=seed + sd, **P))
        b.box(-w * .32, w * .32, d * .5, d * .5 + .4, .0, .78, wd, .006)
        nn = max(3, round(w * .64 / .13))
        for i in range(nn):                                              # its boarded front, its notices
            b.box(-w * .32 + w * .64 * i / nn + .002, -w * .32 + w * .64 * (i + 1) / nn - .002, d * .5 - .014, d * .5, .07, .74, wd, .004, .001, 2)
        for i, t in enumerate(('特売', '新発売')):
            x = w * (-.17 + .30 * i)
            b.box(x - .085, x + .085, d * .5 - .018, d * .5 - .0145, .36, .60, cardboard(('#e8c040', '#e8e0d0')[i]), .0006)
            b.text(t, .072 if i == 0 else .048, plastic('#b8281c', grime=0), (x, d * .5 - .0184, .48), 0, 0, .0012)
        b.box(-w * .34, w * .34, d * .5 - .03, d * .5 + .43, .78, .81, varnished_wood('#8a4e24', streaks=0), .008)
        for i in range(3):
            kids.append(jar(.17, .06, ['#d04a3a', '#e0a030'], at=(-w * .22 + i * w * .2, d * .5 + .15, .81), seed=i, **P))
        lamp(0, d * .4, h - .55, watts or 110)
    elif kind == 'living':
        b.box(-w * .3, w * .3, d * .45, d * .45 + .5, .68, .72, varnished_wood('#8a4e24', streaks=0), .008)
        for x in (-w * .27, w * .27):
            for y in (d * .45 + .04, d * .45 + .46):
                b.box(x - .02, x + .02, y - .02, y + .02, 0, .68, wd, .004)
        kids.append(stock(w * .46, .84, .20, 3, ('books', 'books', 'plant', 'jar', 'tea', 'box'), at=(-w * .22, d - .005, 1.02), seed=seed, **P))
        kids.append(framed_print(min(.5, w * .26), min(.42, w * .22), 'fuji', at=(w * .27, d - .002, 1.50), seed=seed, **P))
        for sd in (-1, 1):                                                # (what one sees of it from the side: a print, a plant)
            kids.append(framed_print(.36, .46, at=(sd * (w / 2 - .002), d * .55, 1.50), face=-90 * sd, seed=seed + sd, **P))
            kids.append(potted_plant(.85, .13, kind='tall', at=(sd * (w / 2 - .22), d * .22, 0), seed=seed + sd + .5, **P))
        rug = fabric('#7a2a2a', thin=0)                                  # a rug and its border, cushions, things left about
        b.box(-w * .30, w * .34, d * .25, d * .78, 0, .012, rug, .004)
        b.box(-w * .27, w * .31, d * .25 + .05, d * .78 - .05, .012, .0135, fabric('#c8a468', thin=0), 0)
        b.box(-w * .245, w * .285, d * .25 + .09, d * .78 - .09, .0135, .015, fabric('#2e4a5a', thin=0), 0)
        for x, y, q in ((-w * .30, d * .30, '#c87a3a'), (w * .05, d * .24, '#4a6a5a')):
            b.box(x - .22, x + .22, y - .20, y + .20, .015, .085, fabric(q, thin=0), .035)
        kids.append(teapot(.11, at=(-w * .02, d * .45 + .22, .72), seed=seed, **P))
        kids.append(plate(.08, food='onigiri', at=(w * .05, d * .45 + .12, .72), seed=seed, **P))
        kids.append(carton(.34, .26, .22, at=(-w * .36, d - .25, 0), open_=True, seed=seed, **P))
        cloth = fabric('#8a4a3a', thin=0)                                 # a low sofa under the shelf
        b.box(w * .04, w * .46, d - .62, d - .04, .12, .40, cloth, .05)
        b.box(w * .04, w * .46, d - .20, d - .03, .30, .78, cloth, .06)
        for q in (.03, .43):
            b.box(w * q, w * q + .12, d - .62, d - .04, .12, .56, cloth, .04)
        b.box(w * .12, w * .12 + .34, d - .30, d - .20, .42, .74, fabric('#d8b070', thin=0), .045, m=None)
        kids.append(cup('tea', at=(w * .12, d * .45 + .2, .72), seed=seed, **P))
        kids.append(books(.16, .2, at=(w * .2, d * .45 + .3, .72), seed=seed, **P))
        kids.append(potted_plant(.45, .08, kind='tall', at=(-w * .15, d * .45 + .25, .72), seed=seed, **P))
        lamp(w * .05, d * .45 + .2, h - .65, watts or 170)
    else:
        lamp(0, d * .5, h - .5, watts or 60)
    ob = b.done(at, face, coll)
    for c in kids:
        c.parent = ob
    ob['kit_room'], ob['kit_size'] = kind, (w, d, h)
    return ob


def cable(a, b, sag=0.25, r=0.008, n=1, spread=0.05, mat=None, coll=None, name='cable'):
    """n hanging cables from the point a to the point b (world), sagging"""
    q = Build(name)
    A, B2 = Vector(a), Vector(b)
    for k in range(n):
        o = Vector((0, 0, -spread * k)) + Vector((q.r.uniform(-.3, .3), q.r.uniform(-.3, .3), 0)) * spread
        sg = sag * q.r.uniform(.85, 1.2)
        q.tube([A.lerp(B2, t) + o - Vector((0, 0, 4 * sg * t * (1 - t))) - A for t in np.linspace(0, 1, 25)], r, mat or rubber('#0e0f14'), 6)
    return q.done(a, 0, coll)


def utility_pole(h=8.0, r=0.17, colour=None, arms=2, lamp=None, steps=True, at=(0, 0, 0), face='-Y', seed=0, coll=None, name='utility_pole'):
    """a street pole with its bands, crossarms, insulators, a transformer, step bolts. Origin: its foot's middle.
    lamp: a street lamp's arm reaching that many metres towards the front, lit"""
    b = Build(name, seed)
    mt = _mat(colour, lambda c: painted_metal(c or '#5c5a6c', grime=.8, streaks=.8, flakes=.15, wear_col=(.10, .07, .06), wear_metal=0))
    st, pc = galvanised(), ceramic('#c8c2b8')
    b.lathe([(0, 0), (r * 1.02, 0), (r, .02), (r * .74, h - .03), (r * .70, h), (0, h + .02)], mt, 28)
    b.lathe([(r * 1.0, 0), (r * 1.25, 0), (r * 1.22, .05), (r * 1.0, .09)], concrete(), 28)
    R_ = lambda z: r * (1 - .26 * z / h)
    for z in [.9 + i * 1.35 for i in range(int((h - 1) / 1.35))]:
        b.lathe([(R_(z), 0), (R_(z) + .006, .002), (R_(z) + .006, .038), (R_(z), .04)], st, 28, m=Matrix.Translation((0, 0, z)))
        b.box(R_(z), R_(z) + .03, -.012, .012, z + .005, z + .035, st, .003)
    if steps:
        for i in range(int((h - 2.6) / .42)):
            z, q = 2.2 + i * .42, 1 if i % 2 else -1
            b.cyl((q * R_(z) * .9, 0, z), .008, q * .16, st, axis='X', seg=8, bevel=0)
    for i in range(arms):
        z, w = h - .35 - i * .62, 1.7 - .3 * i
        b.box(-w / 2, w / 2, -R_(z) - .08, -R_(z), z, z + .085, st, .006)
        for x in ([-w * .46, -w * .27, w * .27, w * .46]):
            b.lathe([(.012, 0), (.012, .02), (.034, .024), (.036, .040), (.020, .048), (.030, .062), (.030, .076), (.014, .084), (.016, .10), (0, .105)], pc, 16, m=Matrix.Translation((x, -R_(z) - .04, z + .085)))
        for q in (-1, 1):
            b.tube([(q * w * .30, -R_(z) - .04, z), (0, -R_(z), z - .34)], .011, st, 8)
    z = h - 2.35
    b.lathe([(0, 0), (.17, 0), (.185, .02), (.185, .56), (.20, .575), (.20, .60), (.14, .64), (0, .66)], painted_metal('#6a6a76', streaks=.8), 28, m=Matrix.Translation((R_(z) + .23, 0, z)))
    b.box(R_(z) - .02, R_(z) + .08, -.05, .05, z + .12, z + .17, st, .004)
    b.box(R_(z) - .02, R_(z) + .08, -.05, .05, z + .42, z + .47, st, .004)
    if lamp:
        z = h * .72
        P = smooth_path([(0, -R_(z), z - .15), (0, -R_(z) - .25, z + .02), (0, -lamp * .6, z + .20), (0, -lamp, z + .24)], 6)
        b.tube(P, .024, mt, 12)
        m = Matrix.Translation((0, -lamp - .28, z + .24))
        rb = lambda a, t: 1.0
        b.lathe([(.0, -.035), (.13, -.035), (.15, -.02), (.15, .0), (.12, .045), (.05, .07), (0, .075)], mt, 32, m=m @ Matrix.Diagonal((.72, 2.1, 1, 1)))
        b.lathe([(0, -.060), (.07, -.056), (.115, -.045), (.13, -.034)], emissive('#ffc8a8', 2.2), 32, m=m @ Matrix.Diagonal((.72, 2.1, 1, 1)))
        b.light((0, -lamp - .28, z + .14), 900, (1.0, .56, .36), .12, 'SPOT', to=(0, 0, -1), spread=140)
    return b.done(at, face, coll)


def menu_board(w=0.46, h=0.86, lines=('本日', 'ラーメン', '餃子'), colour=None, at=(0, 0, 0), face='-Y', seed=0, coll=None, name='menu_board'):
    """a folding chalk board for the pavement"""
    b = Build(name, seed)
    wd = _mat(colour, lambda c: varnished_wood(c or '#6a4428'))
    bk = plastic('#1c2624', rough=.8, vary=.35, grain='blotch')
    for s in (0, 1):
        m = Matrix.Translation((0, 0, h)) @ (Matrix.Rotation(math.pi, 4, 'Z') if s else Matrix()) @ xform(rx=-13) @ Matrix.Translation((0, 0, -h))
        for q in (-1, 1):
            b.box(*sorted((q * w / 2, q * (w / 2 - .035))), -.026, 0, 0, h, wd, .004, .001, m=m)
        for z0, z1 in ((h - .04, h), (.16, .20)):
            b.box(-w / 2 + .035, w / 2 - .035, -.025, 0, z0, z1, wd, .004, m=m)
        b.box(-w / 2 + .03, w / 2 - .03, -.014, -.004, .19, h - .035, bk, 0, m=m)
        n = len(lines)
        H = (h - .30) / n
        for i, t in enumerate(lines):
            ch = fabric(('#e8e0d0', '#e8c070', '#d8a0a0')[i % 3], thin=0, vary=.35)
            hh = min(H * .72, (w - .12) / max(1, len(t)) * .92)
            b.text(t, hh, ch, (b.r.uniform(-.01, .01), -.0145, h - .07 - H * (i + .5)), .0006, 0, .001, m=m)
    return b.done(at, face, coll)


def road(w, d, wet=.7, puddles=.4, at=(0, 0, 0), coll=None, name='road'):
    """a flat piece of wet asphalt, centred on `at`"""
    b = Build(name)
    b.sheet(lambda u, v: ((u - .5) * w, (v - .5) * d, 0 * u), 1, 1, asphalt(wet=wet, puddles=puddles), edge=False)
    return b.done(at, '-Y', coll)


# =====================================================================================================================
# 7. proofs
# =====================================================================================================================
def _objects(part):
    if isinstance(part, bpy.types.Collection):
        return list(part.all_objects)
    if isinstance(part, bpy.types.Object):
        return [part] + list(part.children_recursive)
    return [o for p in part for o in _objects(p)]


def bounds(part):
    bpy.context.view_layer.update()
    P = [o.matrix_world @ Vector(c) for o in _objects(part) if o.type == 'MESH' for c in o.bound_box]
    a = np.array([tuple(p) for p in P])
    return Vector(a.min(0)), Vector(a.max(0))


def quality(preview=False, samples=None):
    """Cycles on the CPU, denoised; preview: under 30 s a still"""
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    c = sc.cycles
    c.device = 'CPU'
    c.samples = samples or (24 if preview else 40)
    c.use_adaptive_sampling, c.adaptive_threshold = True, 0.06 if preview else 0.045
    c.use_denoising, c.denoiser = True, 'OPENIMAGEDENOISE'
    c.max_bounces, c.diffuse_bounces, c.glossy_bounces, c.transmission_bounces, c.transparent_max_bounces = (4, 2, 2, 3, 8) if preview else (5, 2, 3, 4, 10)
    c.caustics_reflective = c.caustics_refractive = False
    c.sample_clamp_indirect = 3.0
    sc.render.use_persistent_data = True
    sc.render.compositor_device = 'CPU'


def shot(path, cam=None, size=None, scale=1.0, samples=None, preview=False):
    """one still; scale < 1 renders smaller"""
    sc = bpy.context.scene
    quality(preview, samples)
    old = sc.camera
    if cam:
        sc.camera = cam
    rw, rh = size or (W, H)
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = rw, rh, round(100 * scale)
    sc.render.image_settings.file_format = 'PNG'
    sc.render.filepath = os.path.abspath(path)
    bpy.ops.render.render(write_still=True)
    sc.camera = old
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = W, H, 100
    return path


def view_camera(eye, target, lens=45, name='view_camera'):
    """a free camera at eye, looking at target"""
    ob = bpy.data.objects.get(name)
    if ob is None:
        ob = bpy.data.objects.new(name, bpy.data.cameras.new(name))
        bpy.context.scene.collection.objects.link(ob)
    ob.data.lens, ob.data.clip_start, ob.data.clip_end = lens, .02, 40000
    ob.location = eye
    ob.rotation_euler = (Vector(target) - Vector(eye)).to_track_quat('-Z', 'Y').to_euler()
    return ob


def read_png(path):
    img = bpy.data.images.load(os.path.abspath(path), check_existing=False)
    w, h = img.size
    a = np.empty(w * h * 4, np.float32)
    img.pixels.foreach_get(a)
    bpy.data.images.remove(img)
    return a.reshape(h, w, 4)[::-1, :, :3].copy()


def write_png(path, a):
    h, w = a.shape[:2]
    img = bpy.data.images.new('kit_out', w, h)
    img.pixels.foreach_set(np.concatenate([a, np.ones((h, w, 1), np.float32)], 2)[::-1].astype(np.float32).ravel())
    img.filepath_raw, img.file_format = os.path.abspath(path), 'PNG'
    img.save()
    bpy.data.images.remove(img)


def check_exposure(png, box, poster_box=None, quiet=False):
    """prints and returns the mean colour (0..255) of a box in a front.png and in the poster (poster_box, else the same),
    and the ratio of their lightness: aim at 0.8 to 1.2 on each main surface. It takes a like for like patch: a stretch of
    wall in the shade against the painted wall in the shade."""
    x0, y0, x1, y1 = (int(round(v)) for v in box)
    a = read_png(png)[y0:y1, x0:x1].reshape(-1, 3).mean(0) * 255
    b = _box(poster_box or box).mean(0) * 255
    k = float((a @ (.3, .59, .11)) / max(1e-3, b @ (.3, .59, .11)))
    if not quiet:
        print('exposure %s: render (%.0f %.0f %.0f), poster (%.0f %.0f %.0f), lightness x%.2f %s' % (
            tuple(box), *a, *b, k, 'ok' if .8 <= k <= 1.2 else 'TOO DARK' if k < .8 else 'TOO LIGHT'))
    return tuple(a), tuple(b), k


def on_wall(wall, u, z, out=0.0):
    """where to hang something on a wall made by the kit: dict(at=, face=, coll=) for a generator, u from the wall's middle,
    z from its foot. It lands flush on what is really there (a batten, a board), `out` metres off it.
        kit.wall_lamp(**kit.on_wall(wall, .8, 2.2))"""
    bpy.context.view_layer.update()
    hit, p, n, i = wall.ray_cast(Vector((u, -5, z)), Vector((0, 1, 0)))
    p = wall.matrix_world @ (Vector((u, p.y if hit else 0.0, z)) - Vector((0, out, 0)))
    d = wall.matrix_world.to_3x3() @ Vector((0, -1, 0))
    return dict(at=tuple(p), face=math.degrees(math.atan2(d.x, -d.y)), coll=wall.users_collection[0])


def interior(boxes, png='front.png', out=None):
    """each opening of the painting (a poster box), x4, the render at the left, the poster at the right, one under the
    other, written in `out` (interior.png beside the render by default)"""
    a, rows = read_png(png), []
    for x0, y0, x1, y1 in (tuple(int(round(v)) for v in q) for q in boxes):
        q = [i[y0:y1, x0:x1].repeat(4, 0).repeat(4, 1) for i in (a, poster())]
        rows.append(np.concatenate([q[0], np.ones((q[0].shape[0], 8, 3), np.float32), q[1]], 1))
    w = max(r.shape[1] for r in rows)
    rows = [np.pad(r, ((0, 8), (0, w - r.shape[1]), (0, 0)), constant_values=1) for r in rows]
    out = out or os.path.join(os.path.dirname(os.path.abspath(png)), 'interior.png')
    write_png(out, np.concatenate(rows, 0))
    return out


def render_proofs(part, dir, target_box, preview=False, only=None, face=None, dist=None, ground=True, orbit_fps=9.6, orbit_scale=1.0,
                  openings=()):
    """the proofs of a part (an object, a list, a collection), in dir:
    front.png: the painting's camera, 1456 x 816; compare.png: target_box of it beside the same box of the poster, x2;
    close.png: from near, three quarters; back.png: from behind; views.png: eight angles, one from above; interior.png,
    with openings=[poster boxes]: each window or door of the painting x4 beside the same crop of the render; the lot in
    window_angle.png: each room of the part (lit_room, room) through its window at 45 degrees; room.png: each from inside;
    the lot in about six minutes. only: a set of names among 'front', 'close', 'back', 'views', 'window_angle', 'room', and 'orbit', made only
    when asked for: orbit.mp4, 10 s, 96 images at 640 x 360, 300 degrees round it. (compare and interior come with front)
    face: where the part's front looks (default: '-X' at the right, '+X' at the left, '-Y' in the middle);
    ground: a wet road is put under a part which has none, for the time of the proofs. preview: fast and grainy."""
    os.makedirs(dir, exist_ok=True)
    sc = bpy.context.scene
    want = set(only or ('front', 'close', 'back', 'views', 'window_angle', 'room'))
    out = lambda n: os.path.join(dir, n)
    lo, hi = bounds(part)
    c = (lo + hi) / 2
    size = hi - lo
    tmp = None
    if ground and not any(o.name.split('.')[0] in ('road', 'paving', 'ground') for o in bpy.data.objects):
        q = Build('proof_ground')
        r_ = size.length
        q.sheet(lambda u, v: ((u - .5) * 6 * r_, (v - .5) * 6 * r_, 0 * u), 1, 1, asphalt(fade=(c.x, c.y, r_ * .9, r_ * 2.6)), edge=False)
        tmp = q.done((c.x, c.y, min(0, lo.z)))
    face = face or ('-X' if c.x > 2.5 else '+X' if c.x < -2.5 else '-Y')
    a0 = turn(face) - math.pi / 2                                          # the angle towards which its front looks
    R = dist or size.length / 2 / math.tan(math.radians(15.7)) * .92
    e1 = [(c.x + math.cos(a0 + math.radians(q)) * R) ** 2 + (c.y + math.sin(a0 + math.radians(q)) * R) ** 2 for q in (-34, 34)]
    near = -1 if e1[0] <= e1[1] else 1                                     # the side of the front that the painting's eye sees
    eye = lambda deg, up, k=1.0: c + Vector((math.cos(a0 + math.radians(deg)) * R * k, math.sin(a0 + math.radians(deg)) * R * k, 0)) + Vector((0, 0, max(.35 - c.z, size.z * up)))
    if 'front' in want:
        shot(out('front.png'), painting_camera(), preview=preview)
        x0, y0, x1, y1 = (int(round(v)) for v in target_box)
        x0, y0, x1, y1 = max(0, x0), max(0, y0), min(W, x1), min(H, y1)
        a, b = read_png(out('front.png'))[y0:y1, x0:x1], poster()[y0:y1, x0:x1]
        both = np.concatenate([a, np.ones((y1 - y0, 4, 3), np.float32), b], 1)
        write_png(out('compare.png'), both.repeat(2, 0).repeat(2, 1))
        if openings:
            interior(openings, out('front.png'), out('interior.png'))
    k = .6 if preview else 1.0
    if 'close' in want:
        shot(out('close.png'), view_camera(eye(34 * near, .02, .80), c - Vector((0, 0, size.z * .06)), 40), (1360, 850), k, preview=preview)
    if 'back' in want:
        shot(out('back.png'), view_camera(eye(155, .22), c, 40), (1360, 850), k, preview=preview)
    if 'views' in want:
        t = []
        for d, u, q in ((-60, .10, 1), (-25, .10, 1), (25, .10, 1), (60, .10, 1), (8, 1.5, .55), (120, .15, 1), (180, .15, 1), (-120, .15, 1)):
            shot(out('_v.png'), view_camera(eye(d, u, q), c, 38), (640, 400), .75 if preview else 1, samples=16 if preview else 32, preview=True)
            t.append(read_png(out('_v.png')))
        os.remove(out('_v.png'))
        write_png(out('views.png'), np.concatenate([np.concatenate(t[:4], 1), np.concatenate(t[4:], 1)], 0))
    rooms_ = [o for o in _objects(part) if o.get('kit_room')] if want & {'room', 'window_angle'} else []
    if rooms_:
        bpy.context.view_layer.update()
        t1, t2 = [], []
        for o in rooms_[:6]:
            W_, H_, D_ = o['kit_size'][0], o['kit_size'][2], o['kit_size'][1]
            M = o.matrix_world
            sm = 14 if preview else 24
            shot(out('_v.png'), view_camera(M @ Vector((-1.55, -1.75, 1.55)), M @ Vector((W_ * .12, D_ * .45, 1.15)), 30), (600, 450), .75 if preview else 1, samples=sm, preview=True)
            t1.append(read_png(out('_v.png')))
            shot(out('_v.png'), view_camera(M @ Vector((W_ * .32, .06, 1.55)), M @ Vector((-W_ * .25, D_, .95)), 17), (600, 450), .75 if preview else 1, samples=sm, preview=True)
            t2.append(read_png(out('_v.png')))
        os.remove(out('_v.png'))

        def tiles(t):
            n = min(3, len(t))
            t = t + [np.zeros_like(t[0])] * (-len(t) % n)
            return np.concatenate([np.concatenate(t[i:i + n], 1) for i in range(0, len(t), n)], 0)
        if 'window_angle' in want:
            write_png(out('window_angle.png'), tiles(t1))
        if 'room' in want:
            write_png(out('room.png'), tiles(t2))
    if 'orbit' in want:
        fd = out('_frames')
        shutil.rmtree(fd, ignore_errors=True)
        os.makedirs(fd)
        n = round(10 * orbit_fps)
        for i in range(n):
            t = i / (n - 1)
            shot(os.path.join(fd, 'f%04d.png' % i), view_camera(eye(-150 + 300 * t, .10 + .12 * math.sin(math.pi * t), .92), c, 38), (640, 360), orbit_scale, samples=12, preview=True)
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', str(orbit_fps), '-i', os.path.join(fd, 'f%04d.png'), '-vf', 'scale=640:360:flags=lanczos', '-r', '24', '-c:v', 'libx264', '-crf', '22',
                        '-pix_fmt', 'yuv420p', '-movflags', '+faststart', out('orbit.mp4')], check=True)
        shutil.rmtree(fd)
    if tmp:
        bpy.data.objects.remove(tmp)
    painting_camera()


def export_glb(part, path):
    """the part as a .glb (y up, -Z ahead) for the web: its geometry, rounded normals, lamps, and for each material its
    plain colour, roughness, metal and glow, the boards' different tones going into the vertex colours. The procedural
    grain and dirt are not in it (glTF has none): this is a light real-time version, not the render."""
    made, copies = {}, []
    bpy.context.view_layer.update()

    def simple(m):
        if m is None:
            return None
        if m.name not in made:
            q = bpy.data.materials.new(m.name.replace('kit_', 'web_'))
            q.use_nodes = True
            g = Nodes(q.node_tree)
            b = next(n for n in q.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
            c = m.get('kit_colour') or m.diffuse_color[:3]
            b.inputs['Roughness'].default_value = m.get('kit_rough', .6)
            b.inputs['Metallic'].default_value = m.get('kit_metal', 0.0)
            e = m.get('kit_emit')
            if e is not None and len(e):
                k = max(max(e), 1e-3)
                b.inputs['Emission Color'].default_value = (*[v / k for v in e], 1)
                b.inputs['Emission Strength'].default_value = k
            if m.get('kit_glass'):
                b.inputs['Alpha'].default_value = .25 if m['kit_glass'] == 'clear' else .7
            vc = g.n('ShaderNodeVertexColor', layer_name='Color')
            g.set(b.inputs['Base Color'], g.mix(1.0, tuple(c), vc.outputs['Color'], 'MULTIPLY'))
            made[m.name] = q
        return made[m.name]
    bpy.ops.object.select_all(action='DESELECT')
    twin = {}
    for o in dict.fromkeys(_objects(part)):
        c = o.copy()
        bpy.context.scene.collection.objects.link(c)
        twin[o] = c
        copies.append(c)
        if o.type == 'MESH':
            me = c.data = o.data.copy()
            t = np.full(len(me.vertices), .5, np.float32)
            if 'ktone' in me.attributes:
                me.attributes['ktone'].data.foreach_get('value', t)
            k = .72 + .28 * t
            a = me.color_attributes.new('Color', 'FLOAT_COLOR', 'POINT')
            a.data.foreach_set('color', np.stack([k, k, k, np.ones_like(k)], 1).astype(np.float32).ravel())
            for nm in ('kc', 'ktone', 'kon', 'kedge', 'kflat', 'kbox'):
                if nm in me.attributes:
                    me.attributes.remove(me.attributes[nm])
            for i, m in enumerate(me.materials):
                me.materials[i] = simple(m)
        c.select_set(True)
    for o, c in twin.items():
        if o.parent in twin:
            c.parent = twin[o.parent]
            c.matrix_parent_inverse = o.matrix_parent_inverse
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=os.path.abspath(path), export_format='GLB', use_selection=True, export_yup=True, export_lights=True)
    for c in copies:
        d = c.data
        bpy.data.objects.remove(c)
        if isinstance(d, bpy.types.Mesh):
            bpy.data.meshes.remove(d)
    for q in made.values():
        bpy.data.materials.remove(q)
    return path


# =====================================================================================================================
# 8. for the web: one light mesh, its colour and its evening light baked in one picture
# =====================================================================================================================
def _merged(objs, name):
    """the objects' meshes in one (world space), with the kit's attributes"""
    cs = []
    for o in objs:
        c = bpy.data.objects.new(name, o.data.copy())
        bpy.context.scene.collection.objects.link(c)
        c.matrix_world = o.matrix_world
        cs.append(c)
    bpy.ops.object.select_all(action='DESELECT')
    for c in cs:
        c.select_set(True)
    bpy.context.view_layer.objects.active = cs[0]
    if len(cs) > 1:
        bpy.ops.object.join()
    ob = bpy.context.view_layer.objects.active
    ob.data.transform(ob.matrix_world)
    ob.matrix_world = Matrix()
    ob.name = name
    return ob


def _seen_faces(ob, clear, rays=44, skip=None, eye=None, glass=None, fine=None):
    """which faces some eye outside (or behind a pane) can see: a ray leaves each towards the open. clear: faces that do not stop one"""
    from mathutils.bvhtree import BVHTree
    me = ob.data
    nv, nf = len(me.vertices), len(me.polygons)
    co = np.empty(nv * 3, np.float32)
    me.vertices.foreach_get('co', co)
    co = co.reshape(-1, 3)
    V = [tuple(v) for v in co.tolist()]
    polys = [tuple(p.vertices) for p in me.polygons]
    solid = [p for p, c in zip(polys, clear) if not c]
    tree = BVHTree.FromPolygons(V, solid)
    cen, nor = np.empty(nf * 3, np.float32), np.empty(nf * 3, np.float32)
    me.polygons.foreach_get('center', cen)
    me.polygons.foreach_get('normal', nor)
    cen, nor = cen.reshape(-1, 3), nor.reshape(-1, 3)
    g = (1 + 5 ** .5) / 2
    i = np.arange(rays * 2)
    z = 1 - (2 * i + 1) / (rays * 2)
    th = 2 * np.pi * i / g
    D = np.stack([np.sqrt(1 - z * z) * np.cos(th), np.sqrt(1 - z * z) * np.sin(th), z], 1)
    D = D[D[:, 2] > -.35]                                                # (nobody looks from under the ground)
    DV = [Vector(d) for d in D.tolist()]
    dots = nor @ D.T
    far = float(np.linalg.norm(np.ptp(co, 0)))
    seen = np.zeros(nf, bool)
    order = np.argsort(-dots, 1)
    # the panes: what stands in a room is asked whether it sees the outside through one of them
    pane, got = [], set()
    for f in np.where(clear if glass is None else glass)[0]:
        q = co[list(polys[f])]
        if np.linalg.norm(np.cross(q[1] - q[0], q[2] - q[0])) > .012:
            for w in ((.5, .5), (.12, .15), (.88, .15), (.12, .85), (.88, .85), (.5, .15), (.5, .85), (.15, .5), (.85, .5)):
                g_ = q[0] + (q[1] - q[0]) * w[0] + (q[-1] - q[0]) * w[1]
                k_ = tuple(np.round(g_ / .03).astype(int))
                if k_ not in got:
                    got.add(k_)
                    pane.append(g_)
    pane = np.array(pane).reshape(-1, 3)
    ray = tree.ray_cast
    if eye is not None:                                                  # (only what is seen from about there, and what touches it)
        many = hasattr(eye[0], '__len__')                                # (places one walks to: all round each of them)
        framed, cm = np.ones(nv, bool), None if many else bpy.context.scene.camera
        if cm and cm.data.type == 'PERSP':                               # (and in its picture, or a little round it)
            vf = np.array([tuple(v) for v in cm.data.view_frame(scene=bpy.context.scene)])
            vf = vf[:, :2] / -vf[:, 2:]
            M = np.array(cm.matrix_world.inverted())
            pc = co @ M[:3, :3].T + M[:3, 3]
            xy = pc[:, :2] / np.maximum(-pc[:, 2:], 1e-6)
            a_, b_ = vf.min(0), vf.max(0)
            framed = ((xy > a_ - .06) & (xy < b_ + .06)).all(1) & (pc[:, 2] < 0)
        # a ray for every pixel of it, from where the eye may stand: what stops one is seen
        back_, ids, turned = np.where(~np.asarray(clear))[0], np.zeros(nf, bool), np.zeros(nf, bool)
        inside = framed if cm is not None else np.ones(nv, bool)
        if cm is not None and inside.any():
            a_, b_ = np.maximum(xy[inside].min(0), vf.min(0) - .06), np.minimum(xy[inside].max(0), vf.max(0) + .06)
            px_ = float(np.ptp(vf, 0)[0]) / bpy.context.scene.render.resolution_x
            R_ = np.array(cm.matrix_world)[:3, :3]
            for i_, e_ in enumerate([Vector(eye) + Vector(q) for q in ((0, 0, 0), (-.12, 0, -.07), (.12, 0, -.07), (-.12, 0, .07), (.12, 0, .07))]):
                st_ = px_ * (.8 if i_ == 0 else 1.7)
                gx, gy = np.meshgrid(np.arange(a_[0] - .03, b_[0] + .03, st_), np.arange(a_[1] - .03, b_[1] + .03, st_))
                d_ = np.stack([gx.ravel(), gy.ravel(), -np.ones(gx.size)], 1) @ R_.T
                for v in d_.tolist():
                    h = ray(e_, v)
                    if h[2] is not None:
                        ids[h[2]] = True
                        if h[1][0] * v[0] + h[1][1] * v[1] + h[1][2] * v[2] > 0:
                            turned[h[2]] = True
        if many:
            front, lo_, hi_ = np.zeros(nf, bool), co.min(0), co.max(0)
            some = co[::max(1, nv // 20000)]
            gap = lambda e: float(np.linalg.norm(np.maximum(np.maximum(lo_ - e, np.array(e) - hi_), 0)))
            at_ = [e for i, e in enumerate(eye) if gap(np.array(e)) < 9 or i % 4 == 0 and gap(np.array(e)) < 30]
            plan_ = []
            for e in at_:
                w_ = some - np.array(e)
                m_ = (lo_ + hi_) / 2 - np.array(e)
                a0 = math.atan2(m_[1], m_[0])
                az = (np.arctan2(w_[:, 1], w_[:, 0]) - a0 + np.pi) % (2 * np.pi) - np.pi
                el = np.arctan2(w_[:, 2], np.hypot(w_[:, 0], w_[:, 1]))
                plan_.append((e, a0 + az.min() - .01, a0 + az.max() + .01, el.min() - .01, el.max() + .01))
            total = sum((b - a) * (d - c) for _, a, b, c, d in plan_)
            st_ = max(math.radians(.13), math.sqrt(total / 1.4e7))       # (fourteen million rays at most)
            for e, a, b, c, d in plan_:
                aa, ee = np.meshgrid(np.arange(a, b, st_), np.arange(c, d, st_))
                aa, ee = aa.ravel() + st_ * .5 * (np.arange(aa.size) // max(1, aa.shape[1]) % 2), ee.ravel()
                E_ = Vector(e)
                for v in np.stack([np.cos(ee) * np.cos(aa), np.cos(ee) * np.sin(aa), np.sin(ee)], 1).tolist():
                    h = ray(E_, v)
                    if h[2] is not None:
                        ids[h[2]] = True
                        if h[1][0] * v[0] + h[1][1] * v[1] + h[1][2] * v[2] > 0:
                            turned[h[2]] = True
                        else:
                            front[h[2]] = True
            turned &= ~front
        seen[back_[ids[:len(back_)]]] = True
        t_ = np.zeros(nf, np.int32)
        t_[back_[turned[:len(back_)]]] = 1                               # (a cloth, a tile's underside: seen from behind, it is that side which is baked)
        me.attributes.new('kturn', 'INT', 'FACE').data.foreach_set('value', t_)
        for f in np.where(clear)[0]:
            seen[f] = framed[list(polys[f])].any()
        # what is laid on something else, within 4 mm (letters, a picture in its frame), is baked onto it
        on_, more, wide = np.asarray(clear).copy(), [], np.empty(nf, np.float32)
        me.polygons.foreach_get('area', wide)                            # (not the glass round a neon's core: what is under must be larger)
        for f in np.where(seen & ~on_ if fine is None else seen & ~on_ & ~fine)[0]:
            n, q = Vector(nor[f].tolist()), co[list(polys[f])]
            if n.length < .5:
                continue
            to_ = []
            for p in [cen[f]] + [v * .85 + cen[f] * .15 for v in q[:4]]:
                h = ray(Vector(p.tolist()) - n * .0002, -n, .0045)
                if h[0] is None or h[1].dot(n) < .9 or back_[h[2]] == f or wide[back_[h[2]]] < wide[f]:
                    break
                to_.append(int(back_[h[2]]))
            else:
                on_[f] = True
                more += to_
        seen[on_ & ~np.asarray(clear)] = False
        laid = on_ & ~np.asarray(clear)
        seen[[f for f in more if not laid[f]]] = True
        near = np.zeros(nv, bool)
        for f in np.where(seen)[0]:
            near[list(polys[f])] = True
        for f in np.where(~seen & ~laid)[0]:
            if near[list(polys[f])].any():
                seen[f] = True
        lit = np.zeros(nf, bool) if fine is None else np.asarray(fine) & ~np.asarray(clear)
        if (lit & seen).any():                                           # (a neon or a lamp whole, where a part of it is seen: thin, a ray misses some)
            from mathutils.kdtree import KDTree
            at_ = np.where(lit & seen)[0]
            kd = KDTree(len(at_))
            for i, f in enumerate(at_):
                kd.insert(cen[f].tolist(), i)
            kd.balance()
            to = np.array(eye[0] if many else eye) - cen
            facing = np.ones(nf, bool) if many else (to * nor).sum(1) > -.25 * np.linalg.norm(to, axis=1)
            for f in np.where(lit & ~seen & facing)[0]:
                seen[f] = kd.find(cen[f].tolist())[2] < .03
        if skip is not None:
            seen &= ~np.asarray(skip)
        return seen
    for f in range(nf):
        if skip is not None and skip[f]:
            continue
        n = nor[f]
        q = co[list(polys[f])]
        pts = [cen[f]]
        L = float(np.ptp(q, 0).max())
        if L > .10:                                                      # (a large face is asked in several places)
            k = len(q)
            for w in (.12, .5):
                pts += [q[i] * (1 - w) + cen[f] * w for i in range(k)]
            if L > .6:
                for t in np.linspace(.12, .88, 6):
                    a_, b_ = q[0] * (1 - t) + q[1] * t, q[k - 1] * (1 - t) + q[k - 2] * t
                    c_, d_ = q[1] * (1 - t) + q[2 % k] * t, q[0] * (1 - t) + q[k - 1] * t
                    pts += [a_ * .7 + b_ * .3, a_ * .3 + b_ * .7, c_ * .7 + d_ * .3, c_ * .3 + d_ * .7]
        pts = [Vector((p + n * .0012).tolist()) for p in pts]
        for k in order[f]:
            if dots[f, k] < .05:
                break
            d = DV[k]
            if any(ray(p, d, far)[0] is None for p in pts):
                seen[f] = True
                break
        if not seen[f] and len(pane):
            to = pane - cen[f]
            L_ = np.linalg.norm(to, axis=1)
            near = np.where((L_ < 4.5) & (L_ > .02) & (to @ n > .03 * L_))[0]
            for j in near[np.argsort(L_[near])][:60]:
                if any(ray(p, Vector((pane[j] - np.array(p)).tolist()).normalized(), far)[0] is None for p in pts[:5]):
                    seen[f] = True
                    break
    return seen


def _room_in_picture(ob, pts, eye=None, clear=None, k=2.6):
    """the islands of the unfolding sized for what they show: k times more room where there is lettering (pts: its
    vertices); with an eye, as much as it sees of them (near ones more, what it never sees little)"""
    from mathutils.bvhtree import BVHTree
    me = ob.data
    nl, nf = len(me.loops), len(me.polygons)
    co, vi, uv = np.empty(len(me.vertices) * 3, np.float32), np.empty(nl, np.int32), np.empty(nl * 2, np.float32)
    me.vertices.foreach_get('co', co)
    co = co.reshape(-1, 3)
    me.loops.foreach_get('vertex_index', vi)
    L = me.uv_layers[0].data
    L.foreach_get('uv', uv)
    uv = uv.reshape(-1, 2)
    st, ct = np.empty(nf, np.int32), np.empty(nf, np.int32)
    me.polygons.foreach_get('loop_start', st)
    me.polygons.foreach_get('loop_total', ct)
    polys = [vi[a:a + n].tolist() for a, n in zip(st, ct)]
    size = np.ones(nf)
    if eye is not None:
        clear = np.zeros(nf, bool) if clear is None else clear
        tree = BVHTree.FromPolygons(co.tolist(), [p for p, c in zip(polys, clear) if not c])
        many = hasattr(eye[0], '__len__')
        Es = np.array(eye, float).reshape(-1, 3)
        E = [] if many else [Vector(eye) + Vector(q) for q in ((0, 0, 0), (-.11, 0, .06), (.11, 0, .06), (-.11, 0, -.06), (.11, 0, -.06))]
        for f in range(nf):
            q = co[polys[f]]
            c = q.mean(0)
            d = np.linalg.norm(c - Es, axis=1)
            if many:
                E = [Vector(Es[i]) for i in np.argsort(d)[:7]]
            d = float(d.min())
            ok = False
            for p in [c] + [c + (v - c) * .8 for v in q[:4]]:
                p = Vector(p.tolist())
                for e_ in E:
                    w = e_ - p
                    L_ = w.length
                    w /= L_
                    if tree.ray_cast(p + w * .004, w, L_ - .01)[0] is None:
                        ok = True
                        break
                if ok:
                    break
            size[f] = (min(1.5, max(.3, 3.0 / d)) if many else min(1.5, max(.45, 9.0 / d))) if ok else .24
    if len(pts):
        tree = BVHTree.FromPolygons(co.tolist(), polys)
        hit = set()
        for p in pts[::3].tolist():
            q = tree.find_nearest(p, .02)
            if q[2] is not None:
                hit.add(q[2])
        for f in hit:
            size[f] *= k if size[f] > .3 or eye is None else 1.0
    par = list(range(nf))

    def find(i):
        while par[i] != i:
            par[i] = par[par[i]]
            i = par[i]
        return i
    at = {}
    for f in range(nf):
        for l in range(st[f], st[f] + ct[f]):
            key = (int(vi[l]), round(float(uv[l, 0]), 5), round(float(uv[l, 1]), 5))
            j = at.setdefault(key, f)
            if j != f:
                par[find(f)] = find(j)
    _, root = np.unique(np.array([find(f) for f in range(nf)]), return_inverse=True)
    n = root.max() + 1
    big = np.zeros(n)
    np.maximum.at(big, root, size)
    of = np.repeat(root, ct)
    cnt = np.bincount(of, minlength=n)
    c = np.stack([np.bincount(of, uv[:, i], n) / cnt for i in (0, 1)], 1)
    uv = c[of] + (uv - c[of]) * big[of][:, None]
    L.foreach_set('uv', uv.astype(np.float32).ravel())


def _only_vivid(objs):
    """for a baking: every material shows only what the compositor would take off its pure colour, as a light. Returns what
    puts them back, or None when there is nothing of the kind"""
    use = {m for o in objs for m in o.data.materials if m}

    def src(m):
        for n in (m.node_tree.nodes if m.node_tree else ()):
            if n.type == 'OUTPUT_AOV' and n.inputs[0].is_linked:
                return n.inputs[0].links[0].from_socket
    viv = {m for m in use if src(m)}
    if not viv:
        return None
    new = {}
    for m in use:
        if m in viv:
            q = m.copy()
            col = src(q)
            g = Nodes(q.node_tree)
            col = g.v('SCALE', col, -1.0)
        else:
            if None not in new:
                new[None] = bpy.data.materials.new('kit_black')
                new[None].use_nodes = True
            q, col = new[None], (0, 0, 0)
            g = Nodes(q.node_tree)
        if m in viv or not new[None].get('set'):
            for o in [n for n in q.node_tree.nodes if n.type == 'OUTPUT_MATERIAL']:
                q.node_tree.nodes.remove(o)
            q.node_tree.links.new(g.n('ShaderNodeEmission', {'Color': col}).outputs[0], g.n('ShaderNodeOutputMaterial').inputs[0])
            if m not in viv:
                q['set'] = 1
        new[m] = q
    was = {}
    for o in objs:
        if o.data not in was:
            was[o.data] = list(o.data.materials)
            for i, m in enumerate(was[o.data]):
                if m:
                    o.data.materials[i] = new[m]

    def back():
        for d, ms in was.items():
            for i, m in enumerate(ms):
                d.materials[i] = m
        for q in set(new.values()):
            bpy.data.materials.remove(q)
    return back


def _nothing_else(objs):
    """for a baking of what shines by itself: the rest of the scene out of it (quicker). Returns what brings it back"""
    was = [(o, o.hide_render) for o in bpy.context.scene.objects if o not in objs and o.type in ('MESH', 'LIGHT', 'CURVE', 'FONT')]
    for o, _ in was:
        o.hide_render = True

    def show():
        for o, v in was:
            o.hide_render = v
    return show


def _only_through(objs):
    """for a baking: every material shows, as a light, what it lets through of the thing behind it. Returns what puts them back"""
    new, was = {}, {}
    for m in {m for o in objs for m in o.data.materials if m}:
        q = new[m] = m.copy()
        t = q.node_tree
        for n in list(t.nodes):
            kind = n.type
            if not kind.startswith('BSDF') and kind not in ('EMISSION', 'SUBSURFACE_SCATTERING'):
                continue
            outs = [l.to_socket for l in n.outputs[0].links]
            e = t.nodes.new('ShaderNodeEmission')
            e.inputs['Color'].default_value = (0, 0, 0, 1)
            if kind == 'BSDF_TRANSPARENT':
                e.inputs['Color'].default_value = n.inputs['Color'].default_value
                if n.inputs['Color'].is_linked:
                    t.links.new(n.inputs['Color'].links[0].from_socket, e.inputs['Color'])
            elif kind == 'BSDF_PRINCIPLED':
                a = t.nodes.new('ShaderNodeMath')
                a.operation = 'SUBTRACT'
                a.inputs[0].default_value, a.inputs[1].default_value = 1.0, n.inputs['Alpha'].default_value
                if n.inputs['Alpha'].is_linked:
                    t.links.new(n.inputs['Alpha'].links[0].from_socket, a.inputs[1])
                t.links.new(a.outputs[0], e.inputs['Color'])
            t.nodes.remove(n)
            for s in outs:
                t.links.new(e.outputs[0], s)
    for o in objs:
        if o.data not in was:
            was[o.data] = list(o.data.materials)
            for i, m in enumerate(was[o.data]):
                if m:
                    o.data.materials[i] = new[m]

    def back():
        for d, ms in was.items():
            for i, m in enumerate(ms):
                d.materials[i] = m
        for q in new.values():
            bpy.data.materials.remove(q)
    return back


def bake_glb(part, path, size=2048, tris=42000, samples=12, quality=82, smallest=0.014, name=None, keep=False, eye=None, over=2, sky=None, about=()):
    """a part (object, list or collection) as one light .glb for the browser: a single mesh of about `tris` triangles, and
    one picture (size x size, WebP) holding its colours AND the evening's light on them, already through AgX, so the page
    shows it as it is, without lamps nor shaders (unlit). What is hidden inside is taken out, what is under `smallest`
    metres too; the grain, the wear, the bevels' light are baked from the full part onto the light one.
    In the file: 'body', 'lit' (what shines: lamps, neons, lit paper; apart, for the page to make it bloom or go out) and
    'glass' (clear panes). A dark or tinted pane: m['kit_pane'] = (r, g, b, opacity), linear, beside kit_glass. m['kit_fine'] = True keeps every vertex of what is of it (a face). What is of a material with m['kit_film'] = True (a stain laid on a wall) is in the picture only. Objects named light_* are baked too but stay objects of their own, under their names (the page
    dims them); those named screen_* (or sign_*: a plain board to lay a picture on) keep their own picture, as it is at rest, on coordinates going from 0 to 1 over their face; the lamps (place, colour, watts) are listed in the node's extras. Axes: y up, -z ahead.
    The light baked is that of the scene as it stands: bake in the assembled street, so that neighbours shade each other.
    The folder's manifest.json (its list of .glb, read by tools/world/viewer) is brought up to date.
    eye: (x, y, z), when the page looks from about one place only, as the painting does (0.15 m round it at most): the rest is
    left out, near things get more of the picture, and all shines as seen from the scene's camera.
    Or a list of such places, about every 2 m, where one walks: what none of them sees is left out, in all directions, and the
    picture's room goes by the distance to the nearest. over: baked that many times larger than `size`, then averaged (2, 1.5, 4/3).
    about: with a list of places, more of them, from where the part must be whole too (its back, its roof), with less room in the picture.
    sky: a regular expression, the names of the lamps which stand for the sky's light. The file then holds two pictures on the same
    coordinates: what the sky lights, then what the lamps and lit things light (light_code); the page adds them, each times what it
    wants, and shows the sum through the view's table (view_table). Materials: extras {"sky": texture, "lamps": texture}.
    Returns a dict (bytes, triangles, texture bytes). keep: leaves the light mesh in the scene, hidden."""
    import time
    T0, spent = [time.time()], {}

    def clock(k):
        spent[k] = round(time.time() - T0[0], 1)
        T0[0] = time.time()
    sc = bpy.context.scene
    many = eye is not None and hasattr(eye[0], '__len__')
    bpy.context.view_layer.update()
    objs = [o for o in dict.fromkeys(_objects(part)) if o.type == 'MESH']
    lamps = [o for o in dict.fromkeys(_objects(part)) if o.type == 'LIGHT']
    alone = [o for o in objs if o.name.startswith(('screen_', 'sign_'))]
    objs = [o for o in objs if o not in alone]
    name = name or os.path.splitext(os.path.basename(path))[0]
    apart, twins = {}, []                                                # (light_*: their materials under names of their own, to be told from the rest)
    for o in objs:
        if o.name.startswith('light_'):
            c = bpy.data.objects.new('kit_twin', o.data.copy())
            sc.collection.objects.link(c)
            c.matrix_world = o.matrix_world
            for i, m in enumerate(c.data.materials):
                if m:
                    q = m.copy()
                    apart[q] = o.name
                    c.data.materials[i] = q
            twins.append(c)
    bpy.context.view_layer.update()
    hi = _merged([o for o in objs if not o.name.startswith('light_')] + twins, name + '_full')
    for c in twins:
        d_ = c.data
        bpy.data.objects.remove(c)
        bpy.data.meshes.remove(d_)
    me = hi.data
    nf = len(me.polygons)
    mi = np.empty(nf, np.int32)
    me.polygons.foreach_get('material_index', mi)
    mats = list(me.materials)
    isglass = np.array([bool(m and m.get('kit_glass') == 'clear') for m in mats] or [False])
    film = np.array([bool(m and m.get('kit_film')) for m in mats] or [False])      # (stains: on what is under them, in the picture only)
    islit = np.array([bool(m and m.get('kit_emit') is not None) for m in mats] or [False])
    pane_ = lambda m: 'pane_' + '_'.join('%.4f' % v for v in m['kit_pane']) if m and m.get('kit_glass') == 'clear' and m.get('kit_pane') is not None else None
    own = [apart.get(m) or pane_(m) for m in mats]
    fine = islit | np.array([bool(n) for n in own] or [False]) | np.array([bool(m and m.get('kit_fine')) for m in mats] or [False]) | np.array([bool(m and m.node_tree and any(n.type == 'EMISSION' for n in m.node_tree.nodes)) for m in mats] or [False])   # (neons, lamps)
    clock('merge')
    # the kit's own boxes: 24 vertices and 26 faces each, in a row, their six sides first
    nvx = len(me.vertices)
    vbox, vflat, vco = np.zeros(nvx, np.float32), np.zeros(nvx, np.float32), np.empty(nvx * 3, np.float32)
    for a, t in (('kbox', vbox), ('kflat', vflat)):
        if a in me.attributes:
            me.attributes[a].data.foreach_get('value', t)
    me.vertices.foreach_get('co', vco)
    vco = vco.reshape(-1, 3)
    first = np.empty(nf, np.int32)
    me.polygons.foreach_get('loop_start', first)
    lvi = np.empty(len(me.loops), np.int32)
    me.loops.foreach_get('vertex_index', lvi)
    first = lvi[first]
    bf, bv = np.where(vbox[first] > .5)[0], np.where(vbox > .5)[0]
    if len(bf) * 24 != len(bv) * 26:                                     # (a mesh cut after the kit made it: taken as any other)
        bf, bv = bf[:0], bv[:0]
    bf, bv = bf.reshape(-1, 26), bv.reshape(-1, 24)
    skip = vflat[first] > .5
    skip[bf[:, 6:].ravel()] = True
    skip |= film[mi]
    seen = _seen_faces(hi, isglass[mi] | film[mi], skip=skip, eye=[*eye, *about] if many else eye, glass=isglass[mi], fine=fine[mi])
    behind = None
    if 'kturn' in me.attributes:                                         # (the places of the faces seen from behind: turned in what is baked as well)
        t_, c_ = np.empty(nf, np.int32), np.empty(nf * 3, np.float32)
        me.attributes['kturn'].data.foreach_get('value', t_)
        me.polygons.foreach_get('center', c_)
        behind = {tuple(r) for r in np.round(c_.reshape(-1, 3)[t_ > 0] * 2000).astype(int).tolist()}
    clock('seen')
    # the light mesh: the boxes with their bevels folded, as they are; the rest thinned to what is left of the budget
    corner, axis, faces, _ = _BOX
    cs = [(x, y, z) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)]
    tri = np.array([[i for i in range(24) if tuple(corner[i].astype(int)) == c] for c in cs])
    Bx = vco[bv]                                                         # (n, 24, 3)
    mid = Bx.mean(1)
    a_, b_, c_ = Bx[:, tri[:, 0]], Bx[:, tri[:, 1]], Bx[:, tri[:, 2]]
    m_ = (a_ + b_ + c_) / 3
    nn = np.cross(b_ - a_, c_ - a_)
    ln = np.linalg.norm(nn, axis=2, keepdims=True)
    nn = np.where(ln > 1e-12, nn / np.maximum(ln, 1e-12), 0)
    nn *= np.sign((nn * (m_ - mid[:, None])).sum(2, keepdims=True))
    bev = np.linalg.norm(a_ - b_, axis=2, keepdims=True) / math.sqrt(2)
    C = m_ + nn * bev * 2 / math.sqrt(3)
    quad = np.array([[cs.index(tuple(corner[i].astype(int))) for i in f] for f in faces[:6]])
    keepb = seen[bf[:, :6]] & (np.linalg.norm(np.ptp(Bx, 1), axis=1) >= smallest)[:, None] & (vflat[bv[:, 0]] < .5)[:, None]
    bi, fi = np.where(keepb)
    bme = bpy.data.meshes.new(name + '_boxes')
    bme.from_pydata(C.reshape(-1, 3).tolist(), [], (quad[fi] + bi[:, None] * 8).tolist())
    for m in mats:
        bme.materials.append(m)
    bme.polygons.foreach_set('material_index', mi[bf[bi, fi]])
    # the cloths kept whole
    cf = np.where(vflat[first] > 2.5)[0]
    cf = [tuple(me.polygons[int(i)].vertices) for i in cf if all(vflat[v] > 2.5 for v in me.polygons[int(i)].vertices)]
    use = sorted({v for f in cf for v in f})
    idx = {v: i for i, v in enumerate(use)}
    cme = bpy.data.meshes.new(name + '_cloth')
    cme.from_pydata(vco[use].tolist() if use else [], [], [tuple(idx[v] for v in f) for f in cf])
    for m in mats:
        cme.materials.append(m)
    if cf:
        at_ = {f: i for i, f in enumerate(cf)}
        cm_ = [me.polygons[int(i)].material_index for i in np.where(vflat[first] > 2.5)[0] if tuple(me.polygons[int(i)].vertices) in at_]
        cme.polygons.foreach_set('material_index', cm_)
    cme.attributes.new('kkeep', 'FLOAT', 'POINT').data.foreach_set('value', np.ones(len(use), np.float32))
    co_ = bpy.data.objects.new(name + '_cloth', cme)
    sc.collection.objects.link(co_)
    bo = bpy.data.objects.new(name + '_boxes', bme)
    sc.collection.objects.link(bo)
    isbf = np.zeros(nf, bool)
    isbf[bf.ravel()] = True
    lo = bpy.data.objects.new(name, me.copy())
    sc.collection.objects.link(lo)
    bm = bmesh.new()
    bm.from_mesh(lo.data)
    bm.faces.ensure_lookup_table()
    lt_ = bm.faces.layers.int.get('kturn')
    if lt_ is not None:
        for f in bm.faces:
            if f[lt_]:
                f.normal_flip()
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if not seen[f.index] or isbf[f.index] or skip[f.index]], context='FACES')
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=.0004)
    bare = {v for f in bm.faces if not fine[min(f.material_index, len(fine) - 1)] for v in f.verts}
    if eye is not None:                                                  # (under half a pixel of the painting, edges fold and flat ground is one)
        for a_, e_ in () if many else ((0, 8), (8, 14), (14, 1e9)):
            vs = [v for v in bm.verts if v in bare and a_ <= (v.co - Vector(eye)).length < e_]
            bmesh.ops.remove_doubles(bm, verts=vs, dist=.00025 * max(a_, 5.5))
        fs = [f for f in bm.faces if not fine[min(f.material_index, len(fine) - 1)]]
        bmesh.ops.dissolve_limit(bm, angle_limit=math.radians(2.5), verts=list({v for f in fs for v in f.verts}), edges=list({e for f in fs for e in f.edges}), delimit={'MATERIAL'})
    left, dead = set(bm.verts), []
    while left:
        st, isl = [left.pop()], []
        while st:
            v = st.pop()
            isl.append(v)
            for e in v.link_edges:
                w = e.other_vert(v)
                if w in left:
                    left.discard(w)
                    st.append(w)
        P = np.array([tuple(v.co) for v in isl])
        if np.linalg.norm(np.ptp(P, 0)) < (smallest if eye is None else max(smallest * .7, .0012 * np.linalg.norm(P[0] - np.array(eye).reshape(-1, 3), axis=1).min())):
            dead += isl
    bmesh.ops.delete(bm, geom=dead, context='VERTS')
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    bm.to_mesh(lo.data)
    n0 = len(bm.faces)
    bm.free()
    for a in ('kc', 'ktone', 'kon', 'kedge', 'kflat', 'kbox', 'kturn', 'custom_normal'):
        if a in lo.data.attributes:
            lo.data.attributes.remove(lo.data.attributes[a])
    bpy.ops.object.select_all(action='DESELECT')
    lo.select_set(True)
    bpy.context.view_layer.objects.active = lo
    rest = max(tris - 2 * len(bi) - 2 * len(cf), tris * .35)
    if n0 > rest:
        md = lo.modifiers.new('light', 'DECIMATE')
        md.ratio, md.use_collapse_triangulate = rest / n0, True
        bpy.ops.object.modifier_apply(modifier='light')
    counts = dict(boxes=len(bf), box_triangles=2 * len(bi), rest_full=n0, rest=len(lo.data.polygons), cloth=2 * len(cf))
    bo.select_set(True)
    if cf:
        co_.select_set(True)
    else:
        bpy.data.objects.remove(co_)
    lo.select_set(True)
    bpy.context.view_layer.objects.active = lo
    bpy.ops.object.join()
    lo = bpy.context.view_layer.objects.active
    # its unfolding
    lo.data.uv_layers.new(name='UV')
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.0, area_weight=.2, correct_aspect=False, scale_to_bounds=False)
    bpy.ops.object.mode_set(mode='OBJECT')
    lmi = np.empty(len(lo.data.polygons), np.int32)
    lo.data.polygons.foreach_get('material_index', lmi)
    _room_in_picture(lo, vco[vflat > 1.5], eye, isglass[lmi])
    w_ = np.zeros(len(lo.data.vertices), np.float32)
    if 'kkeep' in lo.data.attributes:
        lo.data.attributes['kkeep'].data.foreach_get('value', w_)
    lettered = np.array([all(w_[i] > .5 for i in p.vertices) for p in lo.data.polygons])
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.select_all(action='SELECT')
    bpy.ops.uv.pack_islands(rotate=True, rotate_method='CARDINAL', margin_method='FRACTION', margin=1.5 / size, shape_method='AABB')
    bpy.ops.object.mode_set(mode='OBJECT')
    clock('light mesh')
    # the baking: everything lit as in the scene, from the full part (without its panes) onto the light one
    big = round(size * over)                                             # (baked twice as large, then averaged: thin things stay whole)
    img = bpy.data.images.new(name + '_bake', big, big, float_buffer=True, is_data=True)
    alone_ = [None] if sky is None else ['sky', 'lamps']                 # (the lights, all at once, or each kind alone)
    rgbs = []

    def light(what_):
        px = np.empty(big * big * 4, np.float32)
        img.pixels.foreach_get(px)
        return np.maximum(px.reshape(-1, 4)[:, :3], 0)
    bmat = bpy.data.materials.new(name + '_bake')
    bmat.use_nodes = True
    tn = bmat.node_tree.nodes.new('ShaderNodeTexImage')
    tn.image = img
    bmat.node_tree.nodes.active = tn
    lmi = np.empty(len(lo.data.polygons), np.int32)
    lo.data.polygons.foreach_get('material_index', lmi)
    lo.data.materials.clear()
    lo.data.materials.append(bmat)
    lo.data.polygons.foreach_set('material_index', np.zeros(len(lmi), np.int32))
    # what is baked: the parts joined, without their panes (those which some lamps light alone, or spare, by their own lot:
    # a baking goes over the whole picture once for each object)
    bpy.data.objects.remove(hi)
    bpy.data.meshes.remove(me)
    bound = {k for l in bpy.data.objects if l.type == 'LIGHT' for k in (l.light_linking.receiver_collection, l.light_linking.blocker_collection) if k}
    lots = {}
    for o in objs:
        lots.setdefault(frozenset(k for k in bound if o.name in k.all_objects), []).append(o)
    full, films, hidden, turned_ = [], [], [], []
    for ks, os_ in lots.items():
        q = _merged(os_, name + '_lot')
        g_ = [bool(m and (m.get('kit_glass') == 'clear' or m.get('kit_film'))) for m in q.data.materials] or [False]
        if any(m and m.get('kit_film') for m in q.data.materials):       # (the stains, on their own)
            t = q.copy()
            t.data = q.data.copy()
            sc.collection.objects.link(t)
            s_ = [bool(m and m.get('kit_film')) for m in t.data.materials]
            bm = bmesh.new()
            bm.from_mesh(t.data)
            bmesh.ops.delete(bm, geom=[f for f in bm.faces if not s_[min(f.material_index, len(s_) - 1)]], context='FACES')
            bm.to_mesh(t.data)
            bm.free()
            t.hide_render = True
            films.append(t)
        bm = bmesh.new()
        bm.from_mesh(q.data)
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if g_[min(f.material_index, len(g_) - 1)]], context='FACES')
        bm.to_mesh(q.data)
        if behind:
            bm.faces.ensure_lookup_table()
            c_ = np.empty(len(q.data.polygons) * 3, np.float32)
            q.data.polygons.foreach_get('center', c_)
            back_ = [i for i, r in enumerate(np.round(c_.reshape(-1, 3) * 2000).astype(int).tolist()) if tuple(r) in behind]
            if back_:                                                    # (on their own: a normal shared with the others would be neither's)
                t = q.copy()
                t.data = q.data.copy()
                sc.collection.objects.link(t)
                on_ = set(back_)
                b2 = bmesh.new()
                b2.from_mesh(t.data)
                bmesh.ops.delete(b2, geom=[f for i, f in enumerate(b2.faces) if i not in on_], context='FACES')
                bmesh.ops.reverse_faces(b2, faces=b2.faces[:])
                for ed in b2.edges:
                    ed.smooth = len(ed.link_faces) == 2 and ed.calc_face_angle(0) < .6
                b2.to_mesh(t.data)
                b2.free()
                if 'custom_normal' in t.data.attributes:
                    t.data.attributes.remove(t.data.attributes['custom_normal'])
                bmesh.ops.delete(bm, geom=[bm.faces[i] for i in back_], context='FACES')
                bm.to_mesh(q.data)
                turned_.append((t, ks))
        bm.free()
        for o_ in [q] + [t for t, k_ in turned_ if k_ is ks]:
            for k in ks:
                k.objects.link(o_)
                k.collection_objects[-1].light_linking.link_state = k.collection_objects[0].light_linking.link_state
            full.append(o_)
        hidden += [(o, o.hide_render) for o in os_]
    for o, _ in hidden:
        o.hide_render = True

    def choose(low, lots=full):
        bpy.ops.object.select_all(action='DESELECT')
        for o in lots:
            if len(o.data.polygons):
                o.select_set(True)
        low.select_set(True)
        bpy.context.view_layer.objects.active = low
    eng = sc.render.engine
    quality_ = (sc.cycles.samples, sc.cycles.use_denoising)
    globals()['quality'](False, max(2, samples // 3))
    sc.render.use_persistent_data = False                                # (kept from one baking to the next, the street fills the memory)
    choose(lo)
    bk = sc.render.bake
    bk.view_from = 'ACTIVE_CAMERA' if eye is not None and not many and sc.camera else 'ABOVE_SURFACE'
    clock('joined')
    out_, in_ = (.016, .05) if eye is None else (.008, .03)             # (with an eye the light mesh is within 2 mm of the full one)
    bk.use_pass_direct = bk.use_pass_indirect = bk.use_pass_diffuse = bk.use_pass_glossy = bk.use_pass_transmission = bk.use_pass_emit = True
    lo2 = None
    if lettered.any():                                                   # (the letters stand 6 mm off a cloth that was simplified: reached from farther)
        me2 = lo.data.copy()
        bm = bmesh.new()
        bm.from_mesh(me2)
        bm.faces.ensure_lookup_table()
        bmesh.ops.delete(bm, geom=[bm.faces[i] for i in np.where(~lettered)[0]], context='FACES')
        bm.to_mesh(me2)
        bm.free()
        lo2 = bpy.data.objects.new(name + '_letters', me2)
        sc.collection.objects.link(lo2)

    def again(kind_):
        if lo2 is None:
            return
        choose(lo2)
        bpy.ops.object.bake(type=kind_, use_selected_to_active=True, cage_extrusion=.032, max_ray_distance=.08, margin=1, margin_type='EXTEND', use_clear=False)
        choose(lo)
    for what_ in alone_:
        back = _only_light(sky, what_) if what_ else None
        if what_:
            sc.cycles.samples = max(2, samples // 3 - (what_ == 'sky'))
        choose(lo)
        bpy.ops.object.bake(type='COMBINED', use_selected_to_active=True, cage_extrusion=out_, max_ray_distance=in_, margin=6, margin_type='EXTEND', use_clear=True)
        again('COMBINED')
        rgbs.append(light(what_))
        if back:
            back()
        clock('light' if what_ is None else 'light: ' + what_)
    # the part of the pure colours that no light gives: baked apart (its opposite, as a light), then taken off
    less, back = None, _only_vivid(full)
    if back:
        img2 = bpy.data.images.new(name + '_less', big, big, float_buffer=True, is_data=True)
        tn.image = img2
        sc.cycles.samples = 1
        show = _nothing_else(full + [lo] + ([lo2] if lo2 else []))
        bpy.ops.object.bake(type='EMIT', use_selected_to_active=True, cage_extrusion=out_, max_ray_distance=in_, margin=6, margin_type='EXTEND', use_clear=True)
        again('EMIT')
        show()
        less = np.empty(big * big * 4, np.float32)
        img2.pixels.foreach_get(less)
        bpy.data.images.remove(img2)
        back()
    if lo2 is not None:
        bpy.data.objects.remove(lo2)
        bpy.data.meshes.remove(me2)
    clock('vivid')
    # the stains: their own light, and how much they let through of what is under them
    film_, through = [], None
    if films:
        for o in films:
            o.hide_render = False
        choose(lo, films)
        img3 = bpy.data.images.new(name + '_film', big, big, float_buffer=True, is_data=True)
        tn.image = img3
        sc.cycles.samples = max(1, samples // 6)
        for what_ in alone_:
            back = _only_light(sky, what_) if what_ else None
            bpy.ops.object.bake(type='COMBINED', use_selected_to_active=True, cage_extrusion=out_, max_ray_distance=out_ + .005, margin=0, use_clear=True)
            f_ = np.empty(big * big * 4, np.float32)
            img3.pixels.foreach_get(f_)
            film_.append(np.maximum(f_.reshape(-1, 4)[:, :3], 0))
            if back:
                back()
        back = _only_through(films)
        sc.cycles.samples = 1
        show = _nothing_else(films + [lo])
        bpy.ops.object.bake(type='EMIT', use_selected_to_active=True, cage_extrusion=out_, max_ray_distance=out_ + .005, margin=0, use_clear=True)
        show()
        through = np.empty(big * big * 4, np.float32)
        img3.pixels.foreach_get(through)
        back()
        bpy.data.images.remove(img3)
        through = through.reshape(-1, 4)
    for o, v in hidden:
        o.hide_render = v
    for o in full + films:
        d_ = o.data
        bpy.data.objects.remove(o)
        bpy.data.meshes.remove(d_)
    clock('stains')
    stills = [_alone(o) for o in alone]
    bk.view_from = 'ABOVE_SURFACE'
    clock('bake')
    if film_:
        on = through[:, 3] > .5
        for rgb, f_ in zip(rgbs, film_):
            rgb[on] = rgb[on] * np.clip(through[on, :3], 0, 1) + f_[on]
    if less is not None:                                                 # (from each light by its share)
        less = less.reshape(-1, 4)[:, :3]
        total = sum(rgbs).sum(1, keepdims=True) + 1e-9
        part_ = [rgb.sum(1, keepdims=True) / total for rgb in rgbs]
        rgbs = [rgb - less * q_ for rgb, q_ in zip(rgbs, part_)]
    texs = []
    for i_, rgb in enumerate(rgbs):
        shown = (np.clip(_view(rgb), 0, 1) if sky is None else light_code(rgb)).reshape(big, big, 3)
        for ax in (0, 1):                                                # (each pixel the mean of what it covers)
            edge = np.arange(size + 1) * big / size
            sums = np.concatenate([np.zeros_like(shown.take([0], ax), np.float64), np.cumsum(shown, ax, np.float64)], ax)
            at_ = np.minimum(edge.astype(int), big - 1)
            k_ = (edge - at_).reshape((-1, 1, 1) if ax == 0 else (1, -1, 1))
            upto = sums.take(at_, ax) + k_ * shown.take(at_, ax)
            shown = np.diff(upto, axis=ax) * size / big
        del sums, upto
        out = bpy.data.images.new(name + '_tex', size, size)
        out.pixels.foreach_set(np.concatenate([shown, np.ones((size, size, 1), np.float32)], 2).astype(np.float32).ravel())
        tmp = os.path.abspath(path) + '.webp'
        os.makedirs(os.path.dirname(tmp), exist_ok=True)
        out.filepath_raw, out.file_format = tmp, 'WEBP'
        out.save(quality=quality)
        with open(tmp, 'rb') as fh:
            texs.append(fh.read())
        os.remove(tmp)
        bpy.data.images.remove(out)
    tex = texs[0] if sky is None else texs
    # the file
    L = lo.data
    L.calc_loop_triangles()
    nt = len(L.loop_triangles)
    tl, tp = np.empty(nt * 3, np.int32), np.empty(nt, np.int32)
    L.loop_triangles.foreach_get('loops', tl)
    L.loop_triangles.foreach_get('polygon_index', tp)
    vi = np.empty(len(L.loops), np.int32)
    L.loops.foreach_get('vertex_index', vi)
    co = np.empty(len(L.vertices) * 3, np.float32)
    L.vertices.foreach_get('co', co)
    uv = np.empty(len(L.loops) * 2, np.float32)
    L.uv_layers[0].data.foreach_get('uv', uv)
    P = co.reshape(-1, 3)[vi[tl]][:, [0, 2, 1]] * (1, 1, -1)
    T = uv.reshape(-1, 2)[tl]
    T = np.stack([T[:, 0], 1 - T[:, 1]], 1)
    names_ = sorted({n for n in own if n})
    own_ = np.array([3 + names_.index(n) if n else -1 for n in own] or [-1])
    kind = np.where(own_[lmi] >= 0, own_[lmi], np.where(isglass[lmi], 2, np.where(islit[lmi], 1, 0)))[tp]
    info = _write_glb(path, name, P, T, kind, tex, [dict(at=[round(v, 3) for v in (o.matrix_world.translation.x, o.matrix_world.translation.z, -o.matrix_world.translation.y)],
                                                         colour=[round(v, 3) for v in o.data.color], watts=round(o.data.energy, 2), kind=o.data.type) for o in lamps], stills, names_)
    clock('file')
    # the folder's list, for the viewer
    import json
    fd = os.path.dirname(os.path.abspath(path))
    with open(os.path.join(fd, 'manifest.json'), 'w') as fh:
        json.dump(dict(files=sorted(f for f in os.listdir(fd) if f.endswith('.glb'))), fh)
    info.update(counts, seconds=spent, faces_full=nf, faces_seen=int(seen.sum()))
    for q in apart:
        bpy.data.materials.remove(q)
    sc.render.engine = eng
    sc.cycles.samples, sc.cycles.use_denoising = quality_
    if keep:
        lo.hide_render = True
        lo.hide_set(True)
    else:
        bpy.data.objects.remove(lo)
        bpy.data.meshes.remove(L)
        bpy.data.materials.remove(bmat)
        bpy.data.images.remove(img)
    return info


LIGHT_K, LIGHT_M, LIGHT_0, LIGHT_N, LIGHT_Q = 250.0, 16.0, 2 / 31, 30.0, 2.0


def light_code(x):
    """a light (linear, 0 to 16, a little under nought for the purest colours) as 0..1, in steps the eye sees as even: what the two
    pictures of a part hold (bake_glb, sky=...)"""
    x = np.asarray(x, np.float32)
    up = LIGHT_0 + (1 - LIGHT_0) * np.log1p(np.clip(x, 0, LIGHT_M) * LIGHT_K) / math.log1p(LIGHT_M * LIGHT_K)
    return np.where(x >= 0, up, LIGHT_0 - LIGHT_0 * np.log1p(np.clip(-x, 0, LIGHT_Q) * LIGHT_N) / math.log1p(LIGHT_Q * LIGHT_N)).astype(np.float32)


def light_decode(c):
    c = np.asarray(c, np.float32)
    return np.where(c >= LIGHT_0, np.expm1((c - LIGHT_0) / (1 - LIGHT_0) * math.log1p(LIGHT_M * LIGHT_K)) / LIGHT_K,
                    -np.expm1((LIGHT_0 - c) / LIGHT_0 * math.log1p(LIGHT_Q * LIGHT_N)) / LIGHT_N)


def view_table(path, n=32):
    """the view (AgX) as a table for the page: n x n x n colours of 3 bytes, red first, each axis a light_code from 0 to 1"""
    x = light_decode(np.arange(n) / (n - 1))
    b, g, r = np.meshgrid(x, x, x, indexing='ij')
    (np.clip(_view(np.stack([r, g, b], -1).reshape(-1, 3)), 0, 1) * 255).round().astype(np.uint8).tofile(path)


def _only_light(sky, what):
    """the scene under the sky's light alone (the world, the lamps whose names match `sky`), or under the other lamps and what
    shines by itself alone. Returns what puts all back"""
    import re
    lamps = [(o, o.hide_render) for o in bpy.context.scene.objects if o.type == 'LIGHT']
    for o, v in lamps:
        o.hide_render = v or bool(re.match(sky, o.name)) != (what == 'sky')
    trees = [bpy.context.scene.world.node_tree] if what == 'lamps' else [m.node_tree for m in bpy.data.materials if m.node_tree] + [g for g in bpy.data.node_groups if g.bl_idname == 'ShaderNodeTree']
    was = []
    for t in trees:
        for n in t.nodes:
            i = n.inputs.get('Emission Strength') if n.type == 'BSDF_PRINCIPLED' else n.inputs.get('Strength') if n.type in ('EMISSION', 'BACKGROUND') else None
            if i is None:
                continue
            src = i.links[0].from_socket if i.is_linked else None
            was.append((t, i, i.default_value, src))
            if src:
                t.links.remove(i.links[0])
            i.default_value = 0

    def back():
        for o, v in lamps:
            o.hide_render = v
        for t, i, v, src in was:
            i.default_value = v
            if src:
                t.links.new(src, i)
    return back


def _alone(o):
    """a screen_* or light_* object, kept as it is for the page: (name, places, picture coordinates, colour on the screen).
    A screen's picture coordinates go from 0 to 1 over its face, upright: the page lays a picture, or a strip of them, on it"""
    me = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    me.calc_loop_triangles()
    M = np.array(o.matrix_world)
    V = np.array([tuple(v.co) for v in me.vertices]) @ M[:3, :3].T + M[:3, 3]
    tr = np.array([tuple(t.vertices) for t in me.loop_triangles])
    Q = V[tr]
    nn = np.cross(Q[:, 1] - Q[:, 0], Q[:, 2] - Q[:, 0])
    ar = np.linalg.norm(nn, axis=1)
    c, rest = (.8, .8, .8), (0, 0, 0)
    mt = next((m for m in me.materials if m), None)
    if mt is not None:
        e = mt.get('kit_emit')
        c = tuple(u + v for u, v in zip(e, mt.get('kit_rest') or (0, 0, 0))) if e is not None else tuple(mt.get('kit_colour') or mt.diffuse_color[:3])
    shown = srgb_to_lin(np.clip(_view(np.array(c, float))[0], 0, 1)).tolist() + ([.05] if mt is not None and mt.get('kit_glass') == 'clear' else [])      # (a pane with nothing on it: seen through)
    T = np.zeros((len(Q), 3, 2))
    if o.name.startswith(('screen_', 'sign_')):
        n = nn[ar.argmax()] / max(ar.max(), 1e-12)
        keep = (nn @ n) > .9 * np.maximum(ar, 1e-12)
        keep &= ((Q.mean(1) @ n) > (Q.mean(1) @ n).max() - .01)
        Q = Q[keep]
        right = np.cross((0, 0, 1.0), n)
        right = right / np.linalg.norm(right) if np.linalg.norm(right) > 1e-3 else np.array((1.0, 0, 0))
        up = np.cross(n, right)
        u, v = Q @ right, Q @ up
        T = np.stack([(u - u.min()) / max(np.ptp(u), 1e-6), 1 - (v - v.min()) / max(np.ptp(v), 1e-6)], -1)
        if ar[keep].sum() / 2 > .98 * np.ptp(u) * np.ptp(v):             # (cut in small ones, flat and full: two triangles do)
            at = float(np.mean(Q @ n))
            c_ = [right * x + up * y + n * at for x, y in ((u.min(), v.min()), (u.max(), v.min()), (u.max(), v.max()), (u.min(), v.max()))]
            Q = np.array([[c_[i] for i in t] for t in ((0, 1, 2), (0, 2, 3))])
            t_ = ((0, 1), (1, 1), (1, 0), (0, 0))
            T = np.array([[t_[i] for i in t] for t in ((0, 1, 2), (0, 2, 3))], float)
    o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh_clear()
    still = None
    if o.name.startswith('screen_') and mt is not None and mt.node_tree and mt.get('kit_glass') != 'clear' and any(n.type in ('TEX_IMAGE', 'EMISSION') for n in mt.node_tree.nodes):
        still = _still(o, Q, T)
    return o.name, Q.reshape(-1, 3)[:, [0, 2, 1]] * (1, 1, -1), T.reshape(-1, 2), [round(float(x), 4) for x in shown], still


def _still(o, Q, T, most=224):
    """the picture a screen shows at rest, as a small WebP laid on the coordinates T of its triangles Q"""
    sc = bpy.context.scene
    du = np.linalg.norm(np.ptp(Q.reshape(-1, 3)[:, :2], 0))
    dv = np.ptp(Q.reshape(-1, 3)[:, 2])
    w, h = (most, max(16, int(most * dv / max(du, 1e-6)))) if du > dv else (max(16, int(most * du / max(dv, 1e-6))), most)
    me = bpy.data.meshes.new('kit_still')
    me.from_pydata(Q.reshape(-1, 3).tolist(), [], [(3 * i, 3 * i + 1, 3 * i + 2) for i in range(len(Q))])
    t = T.reshape(-1, 2).copy()
    t[:, 1] = 1 - t[:, 1]
    me.uv_layers.new(name='UV').data.foreach_set('uv', t.astype(np.float32).ravel())
    low = bpy.data.objects.new('kit_still', me)
    sc.collection.objects.link(low)
    m = bpy.data.materials.new('kit_still')
    m.use_nodes = True
    tn = m.node_tree.nodes.new('ShaderNodeTexImage')
    m.node_tree.nodes.active = tn
    me.materials.append(m)

    def one():
        im = bpy.data.images.new('kit_still', w, h, float_buffer=True, is_data=True)
        tn.image = im
        bpy.ops.object.select_all(action='DESELECT')
        o.select_set(True)
        low.select_set(True)
        bpy.context.view_layer.objects.active = low
        sc.cycles.samples = 4
        bpy.ops.object.bake(type='EMIT', use_selected_to_active=True, cage_extrusion=.004, max_ray_distance=.012, margin=4, margin_type='EXTEND', use_clear=True)
        a = np.empty(w * h * 4, np.float32)
        im.pixels.foreach_get(a)
        bpy.data.images.remove(im)
        return a.reshape(-1, 4)[:, :3]
    show = _nothing_else([o, low])
    rgb = one()
    back = _only_vivid([o])
    if back:
        rgb = rgb - one()
        back()
    show()
    a = np.clip(_view(rgb), 0, 1).reshape(h, w, 3)
    im = bpy.data.images.new('kit_still', w, h)
    im.pixels.foreach_set(np.concatenate([a, np.ones((h, w, 1), np.float32)], 2).astype(np.float32).ravel())
    f = os.path.join(bpy.app.tempdir, 'kit_still.webp')
    im.filepath_raw, im.file_format = f, 'WEBP'
    im.save(quality=88)
    with open(f, 'rb') as fh:
        data = fh.read()
    os.remove(f)
    bpy.data.images.remove(im)
    bpy.data.objects.remove(low)
    bpy.data.meshes.remove(me)
    bpy.data.materials.remove(m)
    return data


def _write_glb(path, name, P, T, kind, tex, lamps, alone=(), names=()):
    """a .glb by hand: 16-bit places and picture coordinates (KHR_mesh_quantization), unlit materials, one WebP"""
    import json
    lo, hi = P.min(0), P.max(0)
    k = float((hi - lo).max()) / 65534
    Q = np.round((P - (lo + hi) / 2) / k).astype(np.int16)
    U = np.round(np.clip(T, 0, 1) * 65535).astype(np.uint16)
    blob, views, acc, prims, mats = b'', [], [], [], []

    def view(b, target=None, stride=None):
        nonlocal blob
        blob += b'\0' * (-len(blob) % 4)
        views.append(dict(buffer=0, byteOffset=len(blob), byteLength=len(b), **({'target': target} if target else {}), **({'byteStride': stride} if stride else {})))
        blob += b
        return len(views) - 1
    nt, own = 0, []
    for i, nm in enumerate(('body', 'lit', 'glass', *names)):
        s = np.repeat(kind[::1] == i, 3)
        if not s.any():
            continue
        row = np.concatenate([Q[s].view(np.uint16), U[s]], 1)
        u, inv = np.unique(row, axis=0, return_inverse=True)
        inv = inv.ravel().reshape(-1, 3)
        inv = inv[(inv[:, 0] != inv[:, 1]) & (inv[:, 1] != inv[:, 2]) & (inv[:, 0] != inv[:, 2])]
        nt += len(inv)
        q = np.zeros((len(u), 4), np.int16)
        q[:, :3] = u[:, :3].view(np.int16)
        big = len(u) > 65535
        ix = inv.astype(np.uint32 if big else np.uint16)
        a = len(acc)
        acc.append(dict(bufferView=view(q.tobytes(), 34962, 8), componentType=5122, count=len(u), type='VEC3', min=q[:, :3].min(0).tolist(), max=q[:, :3].max(0).tolist()))
        at = dict(POSITION=a)
        m = dict(name=nm, doubleSided=True, extensions={'KHR_materials_unlit': {}}, pbrMetallicRoughness=dict(metallicFactor=0, roughnessFactor=1))
        if nm != 'glass' and not nm.startswith('pane_'):
            acc.append(dict(bufferView=view(u[:, 3:].tobytes(), 34962, 4), componentType=5123, normalized=True, count=len(u), type='VEC2'))
            at['TEXCOORD_0'] = len(acc) - 1
            m['pbrMetallicRoughness']['baseColorTexture'] = dict(index=0)
        else:
            m['alphaMode'] = 'BLEND'
            m['pbrMetallicRoughness']['baseColorFactor'] = [.16, .10, .20, .13] if nm == 'glass' else [float(v) for v in nm.split('_')[1:]]
        acc.append(dict(bufferView=view(ix.tobytes(), 34963), componentType=5125 if big else 5123, count=int(ix.size), type='SCALAR'))
        (prims if i < 3 else own).append(dict(attributes=at, indices=len(acc) - 1, material=len(mats)))
        if i >= 3:
            own[-1] = (nm, own[-1])
        mats.append(m)
    pair_ = None if isinstance(tex, bytes) else tex[1]                   # (the sky's picture, the lamps')
    tex = tex if pair_ is None else tex[0]
    iv = view(tex)
    iv2 = view(pair_) if pair_ is not None else None
    blob += b'\0' * (-len(blob) % 4)
    g = dict(asset=dict(version='2.0', generator='kit.py'), scene=0, scenes=[dict(nodes=[0])],
             nodes=[dict(name=name, mesh=0, translation=((lo + hi) / 2).tolist(), scale=[k] * 3, extras=dict(lamps=lamps))],
             meshes=[dict(name=name, primitives=prims)], materials=mats, textures=[dict(sampler=0, extensions=dict(EXT_texture_webp=dict(source=0)))],
             images=[dict(mimeType='image/webp', bufferView=iv)], samplers=[dict(magFilter=9729, minFilter=9987, wrapS=33071, wrapT=33071)],
             accessors=acc, bufferViews=views, buffers=[dict(byteLength=len(blob))],
             extensionsUsed=['KHR_materials_unlit', 'KHR_mesh_quantization', 'EXT_texture_webp'], extensionsRequired=['KHR_mesh_quantization', 'EXT_texture_webp'])
    if pair_ is not None:
        g['images'].append(dict(mimeType='image/webp', bufferView=iv2))
        g['textures'].append(dict(sampler=0, extensions=dict(EXT_texture_webp=dict(source=1))))
        for m in mats:
            if 'baseColorTexture' in m['pbrMetallicRoughness']:
                m['extras'] = dict(sky=0, lamps=1)
    for nm, pr in own:                                                   # (light_*: in the same picture, each a node)
        g['meshes'].append(dict(name=nm, primitives=[pr]))
        g['nodes'].append(dict(name=nm, mesh=len(g['meshes']) - 1, translation=g['nodes'][0]['translation'], scale=[k] * 3))
        g['scenes'][0]['nodes'].append(len(g['nodes']) - 1)
    for nm, q_, t_, col, still in alone:
        a = len(acc)
        q_, t_ = q_.astype(np.float32), t_.astype(np.float32)
        o_ = q_.mean(0)
        q_ = q_ - o_
        acc.append(dict(bufferView=view(q_.tobytes(), 34962), componentType=5126, count=len(q_), type='VEC3', min=q_.min(0).tolist(), max=q_.max(0).tolist()))
        acc.append(dict(bufferView=view(t_.tobytes(), 34962), componentType=5126, count=len(t_), type='VEC2'))
        mats.append(dict(name=nm, doubleSided=True, extensions={'KHR_materials_unlit': {}}, pbrMetallicRoughness=dict(metallicFactor=0, roughnessFactor=1, baseColorFactor=[*col, 1][:4]), **({'alphaMode': 'BLEND'} if len(col) > 3 else {})))
        if still:
            g['images'].append(dict(mimeType='image/webp', bufferView=view(still)))
            g['textures'].append(dict(sampler=0, extensions=dict(EXT_texture_webp=dict(source=len(g['images']) - 1))))
            mats[-1]['pbrMetallicRoughness'] = dict(metallicFactor=0, roughnessFactor=1, baseColorTexture=dict(index=len(g['textures']) - 1))
        g['meshes'].append(dict(name=nm, primitives=[dict(attributes=dict(POSITION=a, TEXCOORD_0=a + 1), material=len(mats) - 1)]))
        g['nodes'].append(dict(name=nm, mesh=len(g['meshes']) - 1, translation=[float(x) for x in o_]))
        g['scenes'][0]['nodes'].append(len(g['nodes']) - 1)
        nt += len(q_) // 3
    blob += b'\0' * (-len(blob) % 4)
    g['buffers'][0]['byteLength'] = len(blob)
    js = json.dumps(g, separators=(',', ':')).encode()
    js += b' ' * (-len(js) % 4)
    import struct
    with open(path, 'wb') as fh:
        fh.write(struct.pack('<III', 0x46546C67, 2, 12 + 8 + len(js) + 8 + len(blob)))
        fh.write(struct.pack('<II', len(js), 0x4E4F534A) + js + struct.pack('<II', len(blob), 0x004E4942) + blob)
    return dict(bytes=os.path.getsize(path), triangles=nt, texture=len(tex) + len(pair_ or b''))
