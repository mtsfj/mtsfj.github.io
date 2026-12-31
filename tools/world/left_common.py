"""Shared toolkit of the left side's buildings (tools/world/dagashiya.py, vending.py, dojo.py): the painting's camera,
the evening (a multiple-scattering sky with a low sun, AgX), procedural PBR materials whose colours are sampled from the
painting, bevelled parts, modelled text, the renders (previews, front, compare, close-up, back, a 300 degree orbit) and
the export. Blender 5.3, headless: blender -b --factory-startup -P tools/world/<part>.py -- [--render DIR] [--preview DIR]

Coordinates: Blender x = X (m right of the eye's line), y = D (m ahead), z = height over the road; the painting's eye at
(0, 0, 1.41) looking along +y; the glTF exporter's +Y up turns this into the contract (x right, y up, -Z ahead).
The camera (tools/zombie_sol.py, B): 1456 x 816, principal point (700, 615), f 959.5 px, no pitch.
"""
import math
import os
import sys

import bpy
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
W, H = 1456, 816
F, CX, CY, EYE, TR = 959.5, 700.0, 615.0, 1.41, 0.15
BLENDER_FONTS = os.path.join(os.path.dirname(bpy.app.binary_path), '%d.%d' % bpy.app.version[:2], 'datafiles', 'fonts')
FONT_JP = os.path.join(BLENDER_FONTS, 'Noto Sans CJK Regular.woff2')
FONT_LATIN = os.path.join(BLENDER_FONTS, 'Inter.woff2')
BEVEL = 0.012                                    # every part's edges (m), two segments


# ---------------------------------------------------------------- the painting's geometry
def D_at(x, X):
    """the depth where the plane parallel to the street at X is seen at column x"""
    return F * X / (x - CX)


def Y_at(row, D):
    """the height seen at `row` at depth D"""
    return EYE + (CY - row) * D / F


def X_at(x, D):
    return (x - CX) * D / F


def ray_Y(s, X):
    """the height of a line along the street on the painter's ray s = (615 - y) / (700 - x), on the plane at X"""
    return EYE + s * abs(X)


# ---------------------------------------------------------------- the painting's colours
_POSTER = None


def poster():
    """poster_settled.webp as sRGB floats (816, 1456, 3), row 0 at the top"""
    global _POSTER
    if _POSTER is None:
        img = bpy.data.images.load(os.path.join(ROOT, 'assets', 'poster_settled.webp'), check_existing=True)
        img.colorspace_settings.name = 'Non-Color'
        a = np.empty(img.size[0] * img.size[1] * 4, np.float32)
        img.pixels.foreach_get(a)
        _POSTER = a.reshape(img.size[1], img.size[0], 4)[::-1, :, :3].copy()
        bpy.data.images.remove(img)
    return _POSTER


def lin(c):
    c = np.asarray(c, float)
    return tuple(float(v) for v in np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4))


def sample(box, q=None):
    """the colour of a surface in the painting: the box (x0, y0, x1, y1) of its pixels, their median (or the pixel at a
    luminance quantile q: its lit or its shaded part), linear RGB"""
    x0, y0, x1, y1 = box
    p = poster()[y0:y1, x0:x1].reshape(-1, 3)
    if q is not None:
        L = p @ np.array([0.299, 0.587, 0.114])
        return lin(p[np.argsort(L)[int(q * (len(L) - 1))]])
    return lin(np.median(p, 0))


def palette(box, k=8, seed=0):
    """k colours of a region (k-means in sRGB), linear, most frequent first"""
    x0, y0, x1, y1 = box
    p = poster()[y0:y1, x0:x1].reshape(-1, 3).astype(np.float64)
    rng = np.random.RandomState(seed)
    c = p[rng.choice(len(p), k, replace=False)]
    for _ in range(20):
        lab = ((p[:, None] - c[None]) ** 2).sum(-1).argmin(1)
        for i in range(k):
            if (lab == i).any():
                c[i] = p[lab == i].mean(0)
    n = np.bincount(lab, minlength=k)
    return [lin(c[i]) for i in np.argsort(-n)]


def lift(c, k=1.0, sat=1.0):
    """a sampled colour brightened by k and its saturation scaled (the painting's colours are its lit colours: the
    material's own albedo is brighter than what the evening leaves of it)"""
    c = np.asarray(c, float) * k
    m = c.mean()
    c = m + (c - m) * sat
    return tuple(float(v) for v in np.clip(c, 0.0, 0.95))


# ---------------------------------------------------------------- materials (procedural PBR)
_MATS = {}


def _mix(nt, fac, a, b, blend='MIX'):
    m = nt.nodes.new('ShaderNodeMix')
    m.data_type = 'RGBA'
    m.blend_type = blend
    ins = {s.identifier: s for s in m.inputs}
    for v, key in ((fac, 'Factor_Float'), (a, 'A_Color'), (b, 'B_Color')):
        sock = ins[key]
        if isinstance(v, (tuple, list)):
            sock.default_value = tuple(v) + ((1.0,) if len(v) == 3 else ())
        elif isinstance(v, (int, float)):
            sock.default_value = v
        else:
            nt.links.new(v, sock)
    return {o.identifier: o for o in m.outputs}['Result_Color']


def _math(nt, op, a, b=None, clamp=False):
    n = nt.nodes.new('ShaderNodeMath')
    n.operation = op
    n.use_clamp = clamp
    for i, v in enumerate((a, b)):
        if v is None:
            continue
        if isinstance(v, (int, float)):
            n.inputs[i].default_value = v
        else:
            nt.links.new(v, n.inputs[i])
    return n.outputs[0]


def _noise(nt, vec, scale, detail=4.0, rough=0.55):
    n = nt.nodes.new('ShaderNodeTexNoise')
    n.inputs['Scale'].default_value = scale
    n.inputs['Detail'].default_value = detail
    n.inputs['Roughness'].default_value = rough
    nt.links.new(vec, n.inputs['Vector'])
    return n.outputs['Fac']


def pbr(name, kind, color, rough=None, emit=0.0, emit_color=None, scale=1.0, grime=0.5, metal=None, under=None,
        alpha=1.0):
    """a procedural material: kind 'wood' (grain), 'paint' (painted wood or metal, worn to `under` in patches),
    'plaster', 'concrete', 'metal', 'tile' (glazed roof tiles), 'glass', 'fabric', 'plastic', 'paper', 'emit' (a lit
    face); the colour sampled from the painting; grime: dirt in the creases (ambient occlusion) and a little all over"""
    if name in _MATS:
        return _MATS[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes['Principled BSDF']
    tc = nt.nodes.new('ShaderNodeTexCoord')
    vec = tc.outputs['Object']
    col = tuple(color)
    R = {'kawara': 0.3, 'wood': 0.62, 'paint': 0.5, 'plaster': 0.92, 'concrete': 0.88, 'metal': 0.38, 'tile': 0.32, 'glass': 0.02,
         'fabric': 0.95, 'plastic': 0.35, 'paper': 0.9, 'emit': 0.5}[kind]
    rough = R if rough is None else rough
    base = col
    bump_h = None
    if kind == 'wood':
        wv = nt.nodes.new('ShaderNodeTexWave')
        wv.wave_type = 'BANDS'
        wv.bands_direction = 'Z'
        wv.inputs['Scale'].default_value = 6.0 * scale
        wv.inputs['Distortion'].default_value = 6.0
        wv.inputs['Detail'].default_value = 3.0
        nt.links.new(vec, wv.inputs['Vector'])
        n = _noise(nt, vec, 30.0 * scale)
        g = _math(nt, 'ADD', _math(nt, 'MULTIPLY', wv.outputs['Fac'], 0.6), _math(nt, 'MULTIPLY', n, 0.4))
        base = _mix(nt, g, lift(col, 0.78), lift(col, 1.18))
        bump_h = g
    elif kind == 'paint':
        n = _noise(nt, vec, 7.0 * scale, detail=8.0, rough=0.7)
        wear = _math(nt, 'GREATER_THAN', n, 0.66)
        fine = _noise(nt, vec, 60.0 * scale)
        tone = _mix(nt, fine, lift(col, 0.92), lift(col, 1.06))
        base = _mix(nt, wear, tone, under or lift(col, 0.55, 0.6))
        bump_h = _math(nt, 'MULTIPLY', wear, 0.5)
    elif kind in ('plaster', 'concrete'):
        n = _noise(nt, vec, 4.0 * scale, detail=6.0)
        f = _noise(nt, vec, 120.0 * scale, detail=2.0)
        base = _mix(nt, n, lift(col, 0.88), lift(col, 1.1))
        if kind == 'concrete':
            sp = _math(nt, 'GREATER_THAN', f, 0.62)
            base = _mix(nt, _math(nt, 'MULTIPLY', sp, 0.5), base, lift(col, 0.6))
        bump_h = f
    elif kind == 'kawara':
        wv = nt.nodes.new('ShaderNodeTexWave')                        # (the courses: a step every 0.3 m up the slope)
        wv.wave_type = 'BANDS'
        wv.bands_direction = 'Z'
        wv.wave_profile = 'SAW'
        wv.inputs['Scale'].default_value = 3.4 * scale
        wv.inputs['Distortion'].default_value = 0.0
        nt.links.new(vec, wv.inputs['Vector'])
        n = _noise(nt, vec, 9.0 * scale)
        base = _mix(nt, n, lift(col, 0.85), lift(col, 1.12))
        base = _mix(nt, _math(nt, 'MULTIPLY', _math(nt, 'GREATER_THAN', wv.outputs['Fac'], 0.85), 0.6), base, lift(col, 0.4))
        bump_h = wv.outputs['Fac']
    elif kind in ('metal', 'plastic', 'tile', 'emit', 'paper', 'fabric'):
        n = _noise(nt, vec, (12.0 if kind != 'fabric' else 200.0) * scale)
        base = _mix(nt, n, lift(col, 0.9), lift(col, 1.08))
        bump_h = n if kind in ('fabric', 'paper', 'tile') else None
        rn = _math(nt, 'ADD', _math(nt, 'MULTIPLY', n, 0.3), max(0.02, rough - 0.15))
        nt.links.new(rn, b.inputs['Roughness'])
    if kind == 'glass':
        b.inputs['Base Color'].default_value = col + (1.0,)
        b.inputs['Transmission Weight'].default_value = 1.0
        b.inputs['IOR'].default_value = 1.1
        b.inputs['Thin Wall'].default_value = True
        b.inputs['Roughness'].default_value = rough
    else:
        if grime and kind != 'emit':
            ao = nt.nodes.new('ShaderNodeAmbientOcclusion')
            ao.inputs['Distance'].default_value = 0.25
            ao.samples = 8
            dirt = _noise(nt, vec, 2.5, detail=5.0)
            occ = _math(nt, 'SUBTRACT', 1.0, ao.outputs['AO'], clamp=True)
            fac = _math(nt, 'MULTIPLY', _math(nt, 'ADD', occ, _math(nt, 'MULTIPLY', dirt, 0.25)), grime, clamp=True)
            base = _mix(nt, fac, base, lift(col, 0.35, 0.7))
        if isinstance(base, tuple):
            b.inputs['Base Color'].default_value = base + (1.0,)
        else:
            nt.links.new(base, b.inputs['Base Color'])
        if not b.inputs['Roughness'].is_linked:
            b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal if metal is not None else (0.85 if kind == 'metal' else 0.0)
    if kind in ('tile', 'kawara'):
        b.inputs['Coat Weight'].default_value = 0.4
        b.inputs['Coat Roughness'].default_value = 0.2
    if kind == 'fabric':
        b.inputs['Sheen Weight'].default_value = 0.6
    if bump_h is not None:
        bp = nt.nodes.new('ShaderNodeBump')
        bp.inputs['Strength'].default_value = 0.5 if kind == 'kawara' else (0.25 if kind in ('wood', 'paint', 'tile') else 0.12)
        bp.inputs['Distance'].default_value = 0.004
        nt.links.new(bump_h, bp.inputs['Height'])
        nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    if emit:
        b.inputs['Emission Color'].default_value = tuple(emit_color or col) + (1.0,)
        b.inputs['Emission Strength'].default_value = emit
    if alpha < 1.0:
        b.inputs['Alpha'].default_value = alpha
    _MATS[name] = m
    return m


# ---------------------------------------------------------------- geometry
def link(ob, coll):
    coll.objects.link(ob)
    return ob


def bevel(ob, w=BEVEL, seg=2):
    md = ob.modifiers.new('bevel', 'BEVEL')
    md.width = w
    md.segments = seg
    md.limit_method = 'ANGLE'
    return ob


def mesh_object(name, verts, faces, mat, coll, bev=0.0, smooth=False):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(map(float, v)) for v in verts], [], [tuple(f) for f in faces])
    me.validate()
    for mm in (mat if isinstance(mat, (list, tuple)) else [mat]):
        me.materials.append(mm)
    ob = link(bpy.data.objects.new(name, me), coll)
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    if bev:
        v = np.array(verts, float)
        ext = v.max(0) - v.min(0)
        w = min(bev, 0.45 * min(e for e in ext if e > 1e-6))
        if w > 0.0015:
            bevel(ob, w)
    return ob


def box(name, x0, x1, y0, y1, z0, z1, mat, coll, bev=BEVEL):
    """an axis-aligned box (Blender axes: x = X, y = D, z = height), its edges bevelled"""
    xa, xb = sorted((x0, x1))
    ya, yb = sorted((y0, y1))
    za, zb = sorted((z0, z1))
    v = [(xa, ya, za), (xb, ya, za), (xb, yb, za), (xa, yb, za), (xa, ya, zb), (xb, ya, zb), (xb, yb, zb), (xa, yb, zb)]
    f = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    return mesh_object(name, v, f, mat, coll, bev=bev)


def prism(name, sec, axis, a0, a1, mat, coll, bev=BEVEL):
    """a prism: its section [(u, v), ...] (counter-clockwise) swept along `axis` from a0 to a1; (u, v) are the two
    other axes in order (x: (y, z); y: (x, z); z: (x, y))"""
    def P(u, v, a):
        return {'x': (a, u, v), 'y': (u, a, v), 'z': (u, v, a)}[axis]
    n = len(sec)
    verts = [P(u, v, a0) for u, v in sec] + [P(u, v, a1) for u, v in sec]
    faces = [tuple(range(n - 1, -1, -1)), tuple(range(n, 2 * n))]
    for i in range(n):
        j = (i + 1) % n
        faces.append((i, j, j + n, i + n))
    ob = mesh_object(name, verts, faces, mat, coll, bev=bev)
    me = ob.data
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    return ob


def cylinder(name, x, y, z0, z1, r, mat, coll, n=16, axis='z', bev=0.0, r1=None):
    """a cylinder (or a cone, r1 its other end) along `axis`: for 'z' its centre (x, y) and z0..z1; for 'x' (x = its
    centre's y, y = its centre's z) and z0..z1 along x; for 'y' (x, y = its centre's z) and z0..z1 along y"""
    r1 = r if r1 is None else r1
    v = []
    for zz, rr in ((z0, r), (z1, r1)):
        for k in range(n):
            a = 2 * math.pi * k / n
            c, s = rr * math.cos(a), rr * math.sin(a)
            v.append({'z': (x + c, y + s, zz), 'x': (zz, x + c, y + s), 'y': (x + c, zz, y + s)}[axis])
    f = [tuple(range(n - 1, -1, -1)), tuple(range(n, 2 * n))]
    for k in range(n):
        j = (k + 1) % n
        f.append((k, j, j + n, k + n))
    ob = mesh_object(name, v, f, mat, coll)
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(ob.data)
    bm.free()
    for p in ob.data.polygons:
        p.use_smooth = len(p.vertices) == 4
    if bev:
        bevel(ob, bev)
    return ob


def tube(name, pts, r, mat, coll, n=10):
    """a pipe along the polyline pts, closed at its ends"""
    pts = [np.asarray(p, float) for p in pts]
    rings = []
    for i, p in enumerate(pts):
        t = pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]
        t /= np.linalg.norm(t)
        a = np.cross(t, [0, 0, 1.0]) if abs(t[2]) < 0.9 else np.cross(t, [1.0, 0, 0])
        a /= np.linalg.norm(a)
        b = np.cross(t, a)
        rings.append([p + r * (math.cos(2 * math.pi * k / n) * a + math.sin(2 * math.pi * k / n) * b) for k in range(n)])
    v = [tuple(q) for ring in rings for q in ring]
    f = [tuple(range(n - 1, -1, -1)), tuple(range((len(pts) - 1) * n, len(pts) * n))]
    for i in range(len(pts) - 1):
        for k in range(n):
            j = (k + 1) % n
            f.append((i * n + k, i * n + j, (i + 1) * n + j, (i + 1) * n + k))
    ob = mesh_object(name, v, f, mat, coll)
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(ob.data)
    bm.free()
    for p in ob.data.polygons:
        p.use_smooth = len(p.vertices) == 4
    return ob


def sphere(name, loc, r, mat, coll, scale=(1, 1, 1), seg=16, rings=10):
    v, f = [], []
    for i in range(1, rings):
        t = math.pi * i / rings
        for k in range(seg):
            a = 2 * math.pi * k / seg
            v.append((loc[0] + r * scale[0] * math.sin(t) * math.cos(a), loc[1] + r * scale[1] * math.sin(t) * math.sin(a),
                      loc[2] + r * scale[2] * math.cos(t)))
    top, bot = len(v), len(v) + 1
    v += [(loc[0], loc[1], loc[2] + r * scale[2]), (loc[0], loc[1], loc[2] - r * scale[2])]
    for i in range(rings - 2):
        for k in range(seg):
            a, b = i * seg + k, i * seg + (k + 1) % seg
            f.append((a, a + seg, b + seg, b))
    for k in range(seg):
        f.append((top, k, (k + 1) % seg))
        o = (rings - 2) * seg
        f.append((bot, o + (k + 1) % seg, o + k))
    return mesh_object(name, v, f, mat, coll, smooth=True)


def text(name, body, height, loc, facing, mat, coll, font=FONT_JP, extrude=0.01, align='CENTER', width=None,
         space_line=1.0, bev=0.0):
    """modelled lettering (extruded text, made a mesh), its glyphs `height` m tall (or fitted in `width`); facing '+x'
    (read from the street: reading toward +y), '-x', '-y' (face on to the eye) or '+y'"""
    cu = bpy.data.curves.new(name, 'FONT')
    cu.body = body
    cu.font = bpy.data.fonts.load(font, check_existing=True)
    cu.size = 1.0
    cu.space_line = space_line
    cu.align_x = align
    cu.align_y = 'CENTER'
    probe = bpy.data.objects.new(name + '_probe', cu)
    coll.objects.link(probe)
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    pm = bpy.data.meshes.new_from_object(probe.evaluated_get(dg))
    vs = [v.co for v in pm.vertices]
    h0 = max(v.y for v in vs) - min(v.y for v in vs)
    w0 = max(v.x for v in vs) - min(v.x for v in vs)
    bpy.data.meshes.remove(pm)
    bpy.data.objects.remove(probe)
    size = height / h0
    if width is not None and w0 * size > width:
        size = width / w0
    cu.size = size
    cu.extrude = extrude
    cu.bevel_depth = bev
    ob = bpy.data.objects.new(name + '_txt', cu)
    coll.objects.link(ob)
    ob.location = loc
    ob.rotation_euler = {'+x': (math.pi / 2, 0.0, math.pi / 2), '-x': (math.pi / 2, 0.0, -math.pi / 2),
                         '-y': (math.pi / 2, 0.0, 0.0), '+y': (math.pi / 2, 0.0, math.pi)}[facing]
    cu.materials.append(mat)
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    mo = bpy.data.objects.new(name, me)
    mo.matrix_world = ob.matrix_world.copy()
    coll.objects.link(mo)
    bpy.data.objects.remove(ob)
    return mo


def _light(name, kind, loc, power, color, coll, size=0.1, rot=(0, 0, 0)):
    li = bpy.data.lights.new(name, kind)
    li.energy = power
    li.color = color
    if kind == 'AREA':
        li.size = size
    else:
        li.shadow_soft_size = size
    ob = bpy.data.objects.new(name, li)
    ob.location = loc
    ob.rotation_euler = rot
    ob.visible_camera = False
    ob.visible_glossy = False
    ob.visible_transmission = False
    return link(ob, coll)


def point_light(name, loc, power, color, coll, radius=0.05):
    return _light(name, 'POINT', loc, power, color, coll, radius)


def area_light(name, loc, size, power, color, coll, rot=(0, 0, 0)):
    """an area light; it faces -z, rot turns it"""
    return _light(name, 'AREA', loc, power, color, coll, size, rot)


def spot_light(name, loc, power, color, coll, rot, angle=1.2, radius=0.05):
    ob = _light(name, 'SPOT', loc, power, color, coll, radius, rot)
    ob.data.spot_size = angle
    ob.data.spot_blend = 0.6
    return ob


# ---------------------------------------------------------------- the scene: camera, evening, renders, export
def painting_camera(name='painting_cam'):
    cam = bpy.data.objects.get(name) or bpy.data.objects.new(name, bpy.data.cameras.new(name))
    if cam.name not in bpy.context.scene.collection.objects:
        bpy.context.scene.collection.objects.link(cam)
    c = cam.data
    c.sensor_fit = 'HORIZONTAL'
    c.sensor_width = 36.0
    c.lens = F * 36.0 / W
    c.shift_x = (W / 2.0 - CX) / W
    c.shift_y = (CY - H / 2.0) / W
    c.clip_start, c.clip_end = 0.05, 5000.0
    cam.location = (0.0, 0.0, EYE)
    cam.rotation_euler = (math.pi / 2, 0.0, 0.0)
    return cam


def evening(scene):
    """the painting's mood: a multiple-scattering sky with the sun a few degrees up far down the street (pink-orange at
    the horizon, tinted toward the painting's purple), the sun lamp with it, a soft warm fill: the street's own lights"""
    w = bpy.data.worlds.new('evening')
    scene.world = w
    w.use_nodes = True
    nt = w.node_tree
    bg = nt.nodes['Background']
    sky = nt.nodes.new('ShaderNodeTexSky')
    sky.sky_type = 'MULTIPLE_SCATTERING'
    sky.sun_elevation = math.radians(2.5)
    sky.sun_rotation = math.radians(100.0)
    sky.altitude = 50.0
    sky.air_density = 1.4
    sky.aerosol_density = 2.5
    sky.sun_intensity = 0.6
    # (the painting's own sky over it: its gradient from the horizon's orange through pink to the purple zenith)
    tc = nt.nodes.new('ShaderNodeTexCoord')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(tc.outputs['Generated'], sep.inputs[0])
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    nt.links.new(sep.outputs['Z'], ramp.inputs['Fac'])
    cr = ramp.color_ramp
    cr.elements[0].position, cr.elements[0].color = 0.0, lift(sample((345, 330, 380, 380)), 1.0) + (1,)
    cr.elements[1].position, cr.elements[1].color = 0.45, lift(sample((560, 20, 700, 60)), 1.0) + (1,)
    e = cr.elements.new(0.12)
    e.color = lift(sample((350, 180, 400, 220)), 1.0) + (1,)
    sky_lum = nt.nodes.new('ShaderNodeRGBToBW')
    nt.links.new(sky.outputs['Color'], sky_lum.inputs[0])
    paint = _mix(nt, _math(nt, 'MULTIPLY', sky_lum.outputs[0], 0.0), ramp.outputs['Color'], (0, 0, 0))
    col = _mix(nt, 0.7, sky.outputs['Color'], _mix(nt, 1.0, paint, (2.2, 2.2, 2.2), blend='MULTIPLY'))
    nt.links.new(col, bg.inputs['Color'])
    bg.inputs['Strength'].default_value = 0.45
    sun = bpy.data.lights.new('sun', 'SUN')
    sun.energy = 2.2
    sun.color = (1.0, 0.55, 0.38)
    sun.angle = math.radians(2)
    so = bpy.data.objects.new('sun', sun)
    so.rotation_euler = (math.radians(86), 0.0, math.radians(190))
    scene.collection.objects.link(so)
    fill = bpy.data.lights.new('street_fill', 'AREA')
    fill.energy = 900.0
    fill.size = 14.0
    fill.color = (1.0, 0.62, 0.5)
    fo = bpy.data.objects.new('street_fill', fill)
    fo.location = (3.0, 9.0, 8.0)
    fo.rotation_euler = (0.0, math.radians(50), 0.0)
    fo.visible_camera = False
    scene.collection.objects.link(fo)


def setup(samples=128):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.seed = 1
    sc.cycles.max_bounces = 8
    sc.render.resolution_x, sc.render.resolution_y = W, H
    sc.render.resolution_percentage = 100
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'AgX - Punchy'
    sc.view_settings.exposure = 0.75
    evening(sc)
    sc.camera = painting_camera()
    return sc


def ground(coll, y0, y1, x0=-12.0, x1=-2.8):
    """the sidewalk and road under the part, for the renders only (the ground is another machine's)"""
    m = pbr('render_sidewalk', 'concrete', lift(sample((300, 760, 420, 800)), 1.4), rough=0.4)
    box('render_sidewalk', x0, x1, y0, y1, 0.0, TR, m, coll, bev=0.0)
    r = pbr('render_road', 'concrete', lift(sample((560, 760, 680, 800)), 1.3), rough=0.3)
    box('render_road', x1, x1 + 6.0, y0, y1, -0.05, 0.0, r, coll, bev=0.0)
    box('render_land', -150.0, 150.0, -150.0, 150.0, -0.1, -0.05, r, coll, bev=0.0)


def export(coll, path):
    for ob in bpy.context.scene.objects:
        ob.select_set(ob.name in coll.all_objects)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', use_selection=True, export_yup=True,
                              export_apply=True, export_lights=True, export_extras=True, export_cameras=False)
    print('%s: %d bytes' % (path, os.path.getsize(path)))


def _still(path, cam, res, samples):
    sc = bpy.context.scene
    sc.camera = cam
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.cycles.samples = samples
    sc.render.image_settings.media_type = 'IMAGE'
    sc.render.image_settings.file_format = 'PNG'
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)


def look_cam(name, loc, target, lens=28.0):
    cam = bpy.data.objects.get(name) or bpy.data.objects.new(name, bpy.data.cameras.new(name))
    if cam.name not in bpy.context.scene.collection.objects:
        bpy.context.scene.collection.objects.link(cam)
    cam.data.lens = lens
    cam.data.clip_start = 0.05
    cam.data.shift_x = cam.data.shift_y = 0.0
    cam.location = loc
    d = np.asarray(target, float) - np.asarray(loc, float)
    yaw = math.atan2(d[1], d[0]) - math.pi / 2
    pitch = math.atan2(d[2], math.hypot(d[0], d[1]))
    cam.rotation_euler = (math.pi / 2 + pitch, 0.0, yaw)
    return cam


def render_front(out, samples=128):
    _still(os.path.join(out, 'front.png'), painting_camera(), (W, H), samples)


def render_view(path, loc, target, res=(960, 540), samples=64, lens=28.0):
    _still(path, look_cam('view_cam', loc, target, lens), res, samples)


def previews(out, center, radius, height, close=None, samples=24, res=(640, 360)):
    """quick looks: the painting's camera, four views round the part, a close-up"""
    os.makedirs(out, exist_ok=True)
    _still(os.path.join(out, 'p_front.png'), painting_camera(), (728, 408), samples)
    for k, a in enumerate((-60, 30, 120, 210)):
        r = math.radians(a)
        loc = (center[0] + radius * math.cos(r), center[1] + radius * math.sin(r), center[2] + height + (7.0 if k == 1 else 0.0))
        render_view(os.path.join(out, 'p_view%d.png' % k), loc, center, res, samples)
    if close:
        render_view(os.path.join(out, 'p_close.png'), close[0], close[1], res, samples, lens=35.0)


def compare(out, box_px, k=2):
    """the render's crop around the part beside the painting's same crop, x k"""
    img = bpy.data.images.load(os.path.join(out, 'front.png'))
    a = np.empty(img.size[0] * img.size[1] * 4, np.float32)
    img.pixels.foreach_get(a)
    a = a.reshape(img.size[1], img.size[0], 4)[::-1, :, :3]
    x0, y0, x1, y1 = box_px
    r = a[y0:y1, x0:x1]
    p = poster()[y0:y1, x0:x1]
    gap = np.ones((y1 - y0, 4, 3), np.float32)
    both = np.concatenate([r, gap, p], 1)
    both = np.repeat(np.repeat(both, k, 0), k, 1)
    h, w = both.shape[:2]
    im = bpy.data.images.new('compare', w, h, alpha=False)
    im.pixels.foreach_set(np.concatenate([both[::-1], np.ones((h, w, 1), np.float32)], -1).ravel())
    im.filepath_raw = os.path.join(out, 'compare.png')
    im.file_format = 'PNG'
    im.save()


def orbit(out, center, radius, a0, a1, height, frames=240, samples=64, lens=26.0):
    """10 s at 24 fps, 960 x 540: the camera circling the part from a0 to a1 (degrees; 0 = on its +x side, the
    street's), slightly above it"""
    sc = bpy.context.scene
    cam = bpy.data.objects.new('orbit_cam', bpy.data.cameras.new('orbit_cam'))
    sc.collection.objects.link(cam)
    cam.data.lens = lens
    cam.data.clip_start = 0.05
    target = bpy.data.objects.new('orbit_target', None)
    target.location = center
    sc.collection.objects.link(target)
    tr = cam.constraints.new('TRACK_TO')
    tr.target = target
    tr.track_axis = 'TRACK_NEGATIVE_Z'
    tr.up_axis = 'UP_Y'
    for i in range(frames):
        t = i / (frames - 1)
        a = math.radians(a0 + (a1 - a0) * t)
        cam.location = (center[0] + radius * math.cos(a), center[1] + radius * math.sin(a), center[2] + height)
        cam.keyframe_insert('location', frame=i + 1)
    sc.camera = cam
    sc.frame_start, sc.frame_end = 1, frames
    sc.render.fps = 24
    sc.render.resolution_x, sc.render.resolution_y = 960, 540
    sc.cycles.samples = samples
    sc.cycles.max_bounces = 4                    # (an orbit's frames: lighter paths, the denoiser cleans them)
    sc.cycles.diffuse_bounces = 2
    sc.cycles.glossy_bounces = 2
    sc.cycles.transmission_bounces = 4
    sc.cycles.adaptive_threshold = 0.05
    sc.render.image_settings.media_type = 'VIDEO'
    sc.render.image_settings.file_format = 'FFMPEG'
    sc.render.ffmpeg.format = 'MPEG4'
    sc.render.ffmpeg.codec = 'H264'
    sc.render.ffmpeg.constant_rate_factor = 'MEDIUM'
    sc.render.ffmpeg.gopsize = 24
    sc.render.filepath = os.path.join(out, 'orbit.mp4')
    bpy.ops.render.render(animation=True)


def args():
    return sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []


# ---------------------------------------------------------------- building parts
class Wall:
    """a wall's plane: 'front' (X = c, facing the street, +x), 'back' (X = c, facing -x), 'near' (D = c, facing the eye,
    -y), 'far' (D = c, facing +y); its own axes: u along it (toward +y for front/back, toward -x for near/far) and z up;
    out: its outward normal. P(u, z, o) the point at u, z, o metres out of it"""

    def __init__(self, side, c):
        self.side, self.c = side, c
        self.n = {'front': (1, 0, 0), 'back': (-1, 0, 0), 'near': (0, -1, 0), 'far': (0, 1, 0)}[side]

    def P(self, u, z, o=0.0):
        s, c = self.side, self.c
        if s == 'front':
            return (c + o, u, z)
        if s == 'back':
            return (c - o, u, z)
        if s == 'near':
            return (-u, c - o, z)
        return (-u, c + o, z)

    def box(self, name, u0, u1, z0, z1, o0, o1, mat, coll, bev=BEVEL):
        a, b = self.P(u0, z0, o0), self.P(u1, z1, o1)
        return box(name, a[0], b[0], a[1], b[1], a[2], b[2], mat, coll, bev=bev)


def clad(name, wall, u0, u1, z0, z1, mat, coll, holes=(), pitch=0.19, lap=0.022):
    """lapped clapboard (shitami-ita) on a wall: boards `pitch` m high, each one's foot `lap` m proud of the wall, cut
    round the openings `holes` [(u0, u1, z0, z1)]; one mesh"""
    verts, faces = [], []
    z = z0
    while z < z1 - 1e-6:
        zt = min(z + pitch + 0.01, z1)
        segs = [(u0, u1)]
        for (a, b, c, d) in holes:
            if c < zt and d > z:
                nxt = []
                for (p, q) in segs:
                    if b <= p or a >= q:
                        nxt.append((p, q))
                    else:
                        if a > p:
                            nxt.append((p, a))
                        if b < q:
                            nxt.append((b, q))
                segs = nxt
        for (p, q) in segs:
            if q - p < 0.01:
                continue
            k = len(verts)
            for (u, zz, o) in ((p, z, lap), (q, z, lap), (q, zt, 0.004), (p, zt, 0.004),
                               (p, z, 0.0), (q, z, 0.0), (q, zt, 0.0), (p, zt, 0.0)):
                verts.append(wall.P(u, zz, o))
            faces += [(k, k + 1, k + 2, k + 3), (k + 4, k + 5, k + 1, k), (k + 3, k + 2, k + 6, k + 7),
                      (k + 4, k, k + 3, k + 7), (k + 1, k + 5, k + 6, k + 2)]
        z += pitch
    ob = mesh_object(name, verts, faces, mat, coll)
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(ob.data)
    bm.free()
    bevel(ob, 0.004, 1)
    return ob


def window(name, wall, u0, u1, z0, z1, coll, frame, glass, sill=None, depth=0.12, mullions=(), transoms=(),
           trim=0.07, curtain=None, light=None, room_color=None):
    """a window set into a wall: its casing trim round the opening (proud of the wall), the frame set back `depth`, its
    glass, its mullions and transoms (fractions across), a sill with a drip under it, inside a curtain and a glow"""
    W_ = wall
    t = trim
    W_.box(name + '_trim_t', u0 - t, u1 + t, z1, z1 + t, -0.005, 0.035, frame, coll)
    W_.box(name + '_trim_l', u0 - t, u0, z0, z1, -0.005, 0.03, frame, coll)
    W_.box(name + '_trim_r', u1, u1 + t, z0, z1, -0.005, 0.03, frame, coll)
    W_.box(name + '_sill', u0 - t - 0.03, u1 + t + 0.03, z0 - 0.045, z0, -0.02, 0.07, sill or frame, coll)
    W_.box(name + '_drip', u0 - t, u1 + t, z0 - 0.07, z0 - 0.045, -0.005, 0.035, sill or frame, coll)
    for k, (a, b, c, d) in enumerate(((u0, u1, z1 - 0.04, z1), (u0, u1, z0, z0 + 0.04), (u0, u0 + 0.04, z0, z1),
                                      (u1 - 0.04, u1, z0, z1))):
        W_.box(name + '_frame%d' % k, a, b, c, d, -depth - 0.03, -depth + 0.03, frame, coll)
    for k, f in enumerate(mullions):
        u = u0 + (u1 - u0) * f
        W_.box(name + '_mull%d' % k, u - 0.018, u + 0.018, z0, z1, -depth - 0.02, -depth + 0.025, frame, coll)
    for k, f in enumerate(transoms):
        z = z0 + (z1 - z0) * f
        W_.box(name + '_tran%d' % k, u0, u1, z - 0.018, z + 0.018, -depth - 0.02, -depth + 0.025, frame, coll)
    # (the reveals: the wall's thickness round the opening)
    for k, (a, b, c, d) in enumerate(((u0, u1, z1, z1 + 0.005), (u0 - 0.005, u0, z0, z1), (u1, u1 + 0.005, z0, z1))):
        W_.box(name + '_reveal%d' % k, a, b, c, d, -depth, 0.0, frame, coll, bev=0.0)
    W_.box(name + '_glass', u0 + 0.03, u1 - 0.03, z0 + 0.03, z1 - 0.03, -depth - 0.006, -depth, glass, coll, bev=0.0)
    if curtain is not None:
        n, verts, faces = 16, [], []
        cu0, cu1 = u0 + 0.02, u0 + (u1 - u0) * 0.45
        for iz in range(2):
            z = z0 + 0.02 if iz == 0 else z1 - 0.02
            for i in range(n + 1):
                u = cu0 + (cu1 - cu0) * i / n
                verts.append(W_.P(u, z, -depth - 0.12 - 0.03 * math.sin(i * math.pi / 2)))
        faces = [(i, i + 1, n + 2 + i, n + 1 + i) for i in range(n)]
        ob = mesh_object(name + '_curtain', verts, faces, curtain, coll, smooth=True)
        sol = ob.modifiers.new('solid', 'SOLIDIFY')
        sol.thickness = 0.005
    if room_color is not None:
        W_.box(name + '_room', u0 - 0.3, u1 + 0.3, z0 - 0.3, z1 + 0.3, -depth - 1.6, -depth - 1.65, room_color, coll,
               bev=0.0)
    if light is not None:
        p = W_.P((u0 + u1) / 2, (z0 + z1) / 2 + 0.2, -depth - 0.8)
        point_light(name + '_light', p, light[0], light[1], coll, radius=0.3)


def door(name, wall, u0, u1, z0, z1, coll, leaf, frame, handle, depth=0.08, panels=2, glass=None):
    """a door set into a wall: its frame, its leaf (raised panels, or a glazed upper part), its handle and kick plate"""
    W_ = wall
    W_.box(name + '_frame_t', u0 - 0.06, u1 + 0.06, z1, z1 + 0.06, -0.01, 0.04, frame, coll)
    W_.box(name + '_frame_l', u0 - 0.06, u0, z0, z1, -0.01, 0.04, frame, coll)
    W_.box(name + '_frame_r', u1, u1 + 0.06, z0, z1, -0.01, 0.04, frame, coll)
    W_.box(name + '_leaf', u0, u1, z0 + 0.01, z1, -depth - 0.04, -depth, leaf, coll)
    h = (z1 - z0 - 0.3) / panels
    for k in range(panels):
        zz = z0 + 0.15 + k * h
        if glass is not None and k == panels - 1:
            W_.box(name + '_glass', u0 + 0.1, u1 - 0.1, zz + 0.05, zz + h - 0.05, -depth + 0.002, -depth + 0.006, glass,
                   coll, bev=0.0)
        else:
            W_.box(name + '_panel%d' % k, u0 + 0.1, u1 - 0.1, zz + 0.05, zz + h - 0.05, -depth, -depth + 0.012, leaf, coll)
    W_.box(name + '_kick', u0 + 0.03, u1 - 0.03, z0 + 0.02, z0 + 0.16, -depth, -depth + 0.006, handle, coll, bev=0.003)
    hu = u1 - 0.1
    W_.box(name + '_handle_plate', hu - 0.02, hu + 0.02, z0 + 0.9, z0 + 1.1, -depth, -depth + 0.01, handle, coll, bev=0.004)
    W_.box(name + '_handle', hu - 0.11, hu + 0.015, z0 + 0.99, z0 + 1.015, -depth + 0.01, -depth + 0.055, handle, coll,
           bev=0.006)
    W_.box(name + '_threshold', u0 - 0.06, u1 + 0.06, z0 - 0.02, z0 + 0.015, -depth - 0.02, 0.06, frame, coll)


def hip_roof(name, x_street, x_back, d0, d1, z, coll, tile, ridge, pitch=25.0, row=0.27, gutter=None, deck=None):
    """a hipped roof of kawara: its deck (each slope), barrel tiles in rows down every slope (cut along the hips), the
    round tiles' ends along the eaves, ridge and hip caps; z the eaves' height; gutters hung on every eave if given"""
    t = math.tan(math.radians(pitch))
    xs, xb = x_street, x_back                      # (xs > xb: the street's side is the larger x)
    w, L = xs - xb, d1 - d0
    s = min(w, L) / 2
    h = s * t
    if L <= w:
        r1, r2 = (xs - s, (d0 + d1) / 2, z + h), (xb + s, (d0 + d1) / 2, z + h)
    else:
        r1, r2 = ((xs + xb) / 2, d0 + s, z + h), ((xs + xb) / 2, d1 - s, z + h)
    A, B, Cc, Dd = (xs, d0, z), (xs, d1, z), (xb, d1, z), (xb, d0, z)
    if L <= w:
        faces = [[A, B, r1], [B, Cc, r2, r1], [Cc, Dd, r2], [Dd, A, r1, r2]]
    else:
        faces = [[A, B, r2, r1], [B, Cc, r2], [Cc, Dd, r1, r2], [Dd, A, r1]]
    verts, fl = [], []
    for fc in faces:
        k = len(verts)
        verts += fc
        fl.append(tuple(range(k, k + len(fc))))
    verts += [A, B, Cc, Dd]
    fl.append((len(verts) - 1, len(verts) - 2, len(verts) - 3, len(verts) - 4))
    ob = mesh_object(name + '_deck', verts, fl, deck or tile, coll)
    sol = ob.modifiers.new('solid', 'SOLIDIFY')
    sol.thickness = 0.04
    # (the barrel rows: on each slope, from the eave up to the hip or the ridge)
    eaves = [(A, B, (1, 0)), (B, Cc, (0, 1)), (Cc, Dd, (-1, 0)), (Dd, A, (0, -1))]
    k = 0
    for (P0, P1, nrm) in eaves:
        P0, P1 = np.array(P0), np.array(P1)
        e = P1 - P0
        Le = np.linalg.norm(e)
        eu = e / Le
        inward = -np.array([nrm[0], nrm[1], 0.0])
        n_rows = int(Le / row)
        for i in range(n_rows):
            a = (i + 0.5) * Le / n_rows
            run = min(a, Le - a, s) - 0.03
            if run <= 0.05:
                continue
            p0 = P0 + eu * a + np.array([0, 0, 0.045])
            p1 = p0 + inward * run + np.array([0, 0, run * t])
            cylinder_between(name + '_row%d' % k, p0, p1, 0.055, tile, coll)
            cylinder_between(name + '_end%d' % k, p0 - inward * 0.01, p0 - inward * 0.035, 0.06, tile, coll, n=12)
            k += 1
    for j, (p, q) in enumerate(((A, r1), (B, r2 if L <= w else r2), (Cc, r2), (Dd, r1), (r1, r2))):
        if L > w and j in (0, 3):
            p, q = (A, r1) if j == 0 else (Dd, r1)
        cylinder_between(name + '_cap%d' % j, np.array(p) + [0, 0, 0.06], np.array(q) + [0, 0, 0.08], 0.085, ridge, coll,
                         n=12)
    if L <= w:
        pass
    if gutter is not None:
        for j, (P0, P1, nrm) in enumerate(eaves):
            P0, P1 = np.array(P0, float), np.array(P1, float)
            off = np.array([nrm[0], nrm[1], 0.0]) * 0.07 + np.array([0, 0, -0.07])
            ext = (P1 - P0) / np.linalg.norm(P1 - P0) * 0.06
            half_round(name + '_gutter%d' % j, P0 + off - ext, P1 + off + ext, 0.065, gutter, coll)
    return ob


def cylinder_between(name, p0, p1, r, mat, coll, n=10):
    """a cylinder from p0 to p1"""
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    t = p1 - p0
    L = np.linalg.norm(t)
    t /= L
    a = np.cross(t, [0, 0, 1.0]) if abs(t[2]) < 0.9 else np.cross(t, [1.0, 0, 0])
    a /= np.linalg.norm(a)
    b = np.cross(t, a)
    v = []
    for p in (p0, p1):
        for k in range(n):
            ang = 2 * math.pi * k / n
            v.append(tuple(p + r * (math.cos(ang) * a + math.sin(ang) * b)))
    f = [tuple(range(n - 1, -1, -1)), tuple(range(n, 2 * n))]
    for k in range(n):
        j = (k + 1) % n
        f.append((k, j, j + n, k + n))
    ob = mesh_object(name, v, f, mat, coll)
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(ob.data)
    bm.free()
    for p in ob.data.polygons:
        p.use_smooth = len(p.vertices) == 4
    return ob


def half_round(name, p0, p1, r, mat, coll, n=10):
    """a half-round gutter from p0 to p1 (open upward), its rolled rim"""
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    t = p1 - p0
    t /= np.linalg.norm(t)
    a = np.cross(t, [0, 0, 1.0])
    a /= np.linalg.norm(a)
    up = np.array([0, 0, 1.0])
    v = []
    for p in (p0, p1):
        for k in range(n + 1):
            ang = math.pi + math.pi * k / n
            v.append(tuple(p + r * (math.cos(ang) * a + math.sin(ang) * up)))
    m = n + 1
    f = [(k, k + 1, m + k + 1, m + k) for k in range(n)]
    ob = mesh_object(name, v, f, mat, coll, smooth=True)
    sol = ob.modifiers.new('solid', 'SOLIDIFY')
    sol.thickness = 0.006
    for side in (0, 1):
        q = (p0 if side == 0 else p1)
        pass
    cylinder_between(name + '_rim0', p0 + a * r, p1 + a * r, 0.008, mat, coll, n=6)
    cylinder_between(name + '_rim1', p0 - a * r, p1 - a * r, 0.008, mat, coll, n=6)
    return ob


def downpipe(name, pts, coll, mat, r=0.035, clamps=True):
    """a downpipe along pts (top first), its clamps to the wall every metre, a shoe at its foot"""
    tube(name, pts, r, mat, coll)
    if clamps:
        top, foot = np.array(pts[-2], float), np.array(pts[-1], float)
        Lz = top[2] - foot[2]
        for k in range(1, int(Lz / 1.0) + 1):
            c = foot + (top - foot) * k / (Lz / 1.0 + 1)
            cylinder(name + '_clamp%d' % k, c[0], c[1], c[2] - 0.015, c[2] + 0.015, r + 0.008, mat, coll, n=12)
