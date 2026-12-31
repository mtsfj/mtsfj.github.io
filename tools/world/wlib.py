"""Shared helpers for the street's buildings in 3D (tools/world/<part>.py): the painting's camera, the evening (a
procedural sky with a low sun), procedural PBR materials whose colours are sampled from the painting, building pieces
(bevelled boards, panels, walls with openings, windows, curtains, pipes), the proofs (front, compare, views, orbit) and
the export.

Coordinates (Blender, while building): x right, y ahead (depth), z up; the painting's eye at (0, 0, 1.41) looking along
+y. The glb export turns them into three.js axes (y up, -z ahead): Blender (x, y, z) -> glTF (x, z, -y).
The painting's camera (tools/zombie_sol.py, camera B): 1456 x 816 px, principal point (700, 615), f 959.5 px, no pitch.
"""
import os
import math
import numpy as np
import bpy
import bmesh
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
W, H, F, CX, CY, EYE, TR = 1456, 816, 959.5, 700.0, 615.0, 1.41, 0.15
BEVEL = 0.012


def blender_datafiles():
    return os.path.join(os.path.dirname(bpy.app.binary_path), '%d.%d' % bpy.app.version[:2], 'datafiles')


def font(name):
    """a font bundled with Blender (datafiles/fonts)"""
    d = os.path.join(blender_datafiles(), 'fonts')
    for f in sorted(os.listdir(d)):
        if f.lower().startswith(name.lower()):
            return bpy.data.fonts.load(os.path.join(d, f), check_existing=True)
    raise FileNotFoundError(name)


# ---------------------------------------------------------------- the painting
_POSTER = None


def poster():
    """poster_settled.webp as float sRGB 0..255, top row first"""
    global _POSTER
    if _POSTER is None:
        im = bpy.data.images.load(os.path.join(ROOT, 'assets', 'poster_settled.webp'), check_existing=True)
        im.colorspace_settings.name = 'Non-Color'
        px = np.empty(im.size[0] * im.size[1] * 4, np.float32); im.pixels.foreach_get(px)
        _POSTER = px.reshape(im.size[1], im.size[0], 4)[::-1, :, :3] * 255.0
        bpy.data.images.remove(im)
    return _POSTER


def sample(x0, y0, x1, y1):
    """the mean colour (sRGB 0..255) of a box of the painting"""
    return tuple(float(v) for v in poster()[y0:y1, x0:x1].reshape(-1, 3).mean(0))


def wall_point(c, r, X):
    """the point of the vertical plane x = X seen at painting pixel (c, r): (X, D, Z)"""
    D = X * F / (c - CX)
    return (X, D, EYE + (CY - r) * D / F)


def depth_point(c, r, D):
    """the point at depth D seen at painting pixel (c, r)"""
    return ((c - CX) * D / F, D, EYE + (CY - r) * D / F)


def to_px(p):
    x, y, z = p
    return CX + F * x / y, CY - F * (z - EYE) / y


# ---------------------------------------------------------------- the scene
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.unit_settings.system = 'METRIC'
    return sc


def lin(c):
    """sRGB 0..255 -> linear 0..1"""
    c = max(0.0, c) / 255.0
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def rgb(c, gain=1.0):
    return tuple(min(1.0, lin(v) * gain) for v in c) + (1.0,)


def painting_camera(name='painting'):
    cd = bpy.data.cameras.new(name)
    cd.sensor_fit = 'HORIZONTAL'; cd.sensor_width = W; cd.lens = F
    cd.shift_x = (W / 2 - CX) / W; cd.shift_y = (CY - H / 2) / W
    cd.clip_start = 0.1; cd.clip_end = 50000
    ob = bpy.data.objects.new(name, cd); bpy.context.scene.collection.objects.link(ob)
    ob.location = (0, 0, EYE); ob.rotation_euler = (math.pi / 2, 0, 0)
    return ob


def evening(sc, sun_elev=1.5, sun_rot=10.0, strength=0.45, exposure=0.85, sky_tint=(255, 150, 175), ambient=(150, 105, 160)):
    """the painted evening: a procedural sky (multiple scattering) with the sun a few degrees up behind the street's far
    end, tinted toward the painting's rose (sky_tint), a touch of violet ambient so the shadowed faces keep the
    painting's; AgX"""
    w = bpy.data.worlds.new('evening'); w.use_nodes = True; nt = w.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputWorld')
    sky = nt.nodes.new('ShaderNodeTexSky')
    sky.sky_type = 'MULTIPLE_SCATTERING'
    for k, v in (('sun_elevation', math.radians(sun_elev)), ('sun_rotation', math.radians(sun_rot)), ('altitude', 50.0),
                 ('air_density', 1.6), ('aerosol_density', 3.0), ('ozone_density', 1.2)):
        if hasattr(sky, k):
            setattr(sky, k, v)
    if hasattr(sky, 'sun_intensity'):
        sky.sun_intensity = 0.35
    bg = nt.nodes.new('ShaderNodeBackground'); bg.inputs[1].default_value = strength
    tint = nt.nodes.new('ShaderNodeMix'); tint.data_type = 'RGBA'; tint.blend_type = 'MULTIPLY'
    tint.inputs['Factor'].default_value = 1.0; tint.inputs['B'].default_value = rgb(sky_tint)
    nt.links.new(sky.outputs[0], tint.inputs['A']); nt.links.new(tint.outputs['Result'], bg.inputs[0])
    amb = nt.nodes.new('ShaderNodeBackground'); amb.inputs[0].default_value = rgb(ambient); amb.inputs[1].default_value = 0.25
    add = nt.nodes.new('ShaderNodeAddShader')
    nt.links.new(bg.outputs[0], add.inputs[0]); nt.links.new(amb.outputs[0], add.inputs[1])
    nt.links.new(add.outputs[0], out.inputs[0])
    sc.world = w
    try:
        sc.view_settings.view_transform = 'AgX'
        sc.view_settings.look = 'AgX - Medium High Contrast'
    except Exception:
        try:
            sc.view_settings.look = 'None'
        except Exception:
            pass
    sc.view_settings.exposure = exposure
    return w


def cycles(sc, samples=64, w=W, h=H):
    sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'
    sc.cycles.samples = samples; sc.cycles.use_denoising = True
    try:
        sc.cycles.denoiser = 'OPENIMAGEDENOISE'
    except Exception:
        pass
    sc.cycles.use_adaptive_sampling = True; sc.cycles.adaptive_threshold = 0.02
    sc.cycles.max_bounces = 6; sc.cycles.diffuse_bounces = 3; sc.cycles.glossy_bounces = 3
    sc.cycles.transmission_bounces = 6; sc.cycles.transparent_max_bounces = 8
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = w, h, 100
    sc.render.dither_intensity = 1.0
    sc.render.image_settings.file_format = 'PNG'


# ---------------------------------------------------------------- materials
_MATS = {}


def _grime(nt, base_col, amount):
    """darkens the base colour in creases (ambient occlusion) and with a broad dirt noise"""
    ao = nt.nodes.new('ShaderNodeAmbientOcclusion'); ao.inputs['Distance'].default_value = 0.25; ao.samples = 4
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 2.5; nz.inputs['Detail'].default_value = 4
    mul = nt.nodes.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'
    nt.links.new(ao.outputs['AO'], mul.inputs[0]); nt.links.new(nz.outputs['Fac'], mul.inputs[1])
    rmp = nt.nodes.new('ShaderNodeMapRange')
    rmp.inputs['From Min'].default_value = 0.05; rmp.inputs['From Max'].default_value = 0.6
    rmp.inputs['To Min'].default_value = 1.0 - amount; rmp.inputs['To Max'].default_value = 1.0
    nt.links.new(mul.outputs[0], rmp.inputs['Value'])
    mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.blend_type = 'MULTIPLY'
    mix.inputs['Factor'].default_value = 1.0
    nt.links.new(base_col, mix.inputs['A'])
    nt.links.new(rmp.outputs[0], mix.inputs['B'])
    return mix.outputs['Result']


def material(name, color, kind='paint', rough=0.6, metal=0.0, gain=1.0, emit=None, emit_strength=0.0, grime=0.25,
             scale=6.0, bump=0.15, sheen=0.0):
    """a procedural PBR material, its colour (sRGB 0..255) sampled from the painting; kind: paint (painted wood: a faint
    grain under the paint, worn), wood (grain), plaster, concrete, metal, tile (glazed roof tiles), fabric, glass, emit
    (a lit surface), plain"""
    if name in _MATS:
        return _MATS[name]
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes['Principled BSDF']; out = nt.nodes['Material Output']
    base = rgb(color, gain)
    b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    b.inputs['Base Color'].default_value = base
    if kind == 'glass':
        nt.nodes.remove(b)
        gl = nt.nodes.new('ShaderNodeBsdfGlossy'); gl.inputs['Roughness'].default_value = 0.03
        tr = nt.nodes.new('ShaderNodeBsdfTransparent'); tr.inputs[0].default_value = base
        fr = nt.nodes.new('ShaderNodeLayerWeight'); fr.inputs['Blend'].default_value = 0.25
        mx = nt.nodes.new('ShaderNodeMixShader')
        rmp = nt.nodes.new('ShaderNodeMapRange'); rmp.inputs['To Min'].default_value = 0.03; rmp.inputs['To Max'].default_value = 0.3
        nt.links.new(fr.outputs['Fresnel'], rmp.inputs['Value']); nt.links.new(rmp.outputs[0], mx.inputs[0])
        nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(gl.outputs[0], mx.inputs[2])
        nt.links.new(mx.outputs[0], out.inputs['Surface'])
        _MATS[name] = m
        return m
    tc = nt.nodes.new('ShaderNodeTexCoord')
    if kind in ('paint', 'wood'):
        mp = nt.nodes.new('ShaderNodeMapping')
        mp.inputs['Scale'].default_value = (0.6, 6.0, 6.0) if kind == 'wood' else (0.3, 0.3, 8.0)
        nt.links.new(tc.outputs['Object'], mp.inputs[0])
        wv = nt.nodes.new('ShaderNodeTexWave'); wv.wave_type = 'BANDS'; wv.inputs['Scale'].default_value = scale
        wv.inputs['Distortion'].default_value = 6.0; wv.inputs['Detail'].default_value = 4
        nt.links.new(mp.outputs[0], wv.inputs['Vector'])
        cr = nt.nodes.new('ShaderNodeValToRGB')
        k = 0.12 if kind == 'paint' else 0.35
        cr.color_ramp.elements[0].color = tuple(v * (1 - k) for v in base[:3]) + (1,)
        cr.color_ramp.elements[1].color = tuple(min(1, v * (1 + k * 0.5)) for v in base[:3]) + (1,)
        nt.links.new(wv.outputs['Fac'], cr.inputs[0]); col_out = cr.outputs['Color']
        bsrc = wv.outputs['Fac']
    else:
        nz = nt.nodes.new('ShaderNodeTexNoise')
        nz.inputs['Scale'].default_value = scale * (6 if kind in ('plaster', 'concrete') else 2)
        nz.inputs['Detail'].default_value = 8
        nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
        cr = nt.nodes.new('ShaderNodeValToRGB')
        k = {'plaster': 0.08, 'concrete': 0.18, 'fabric': 0.1, 'tile': 0.15, 'metal': 0.12, 'plain': 0.05, 'emit': 0.0}.get(kind, 0.05)
        cr.color_ramp.elements[0].color = tuple(v * (1 - k) for v in base[:3]) + (1,)
        cr.color_ramp.elements[1].color = tuple(min(1, v * (1 + k)) for v in base[:3]) + (1,)
        nt.links.new(nz.outputs['Fac'], cr.inputs[0]); col_out = cr.outputs['Color']; bsrc = nz.outputs['Fac']
        if kind in ('metal', 'tile'):        # roughness varies
            rr = nt.nodes.new('ShaderNodeMapRange'); rr.inputs['To Min'].default_value = rough * 0.6
            rr.inputs['To Max'].default_value = min(1, rough * 1.5)
            nt.links.new(nz.outputs['Fac'], rr.inputs['Value']); nt.links.new(rr.outputs[0], b.inputs['Roughness'])
    if grime > 0 and kind != 'emit':
        col_out = _grime(nt, col_out, grime)
    nt.links.new(col_out, b.inputs['Base Color'])
    if bump > 0 and kind != 'emit':
        bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = bump; bp.inputs['Distance'].default_value = 0.01
        nt.links.new(bsrc, bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    if sheen:
        b.inputs['Sheen Weight'].default_value = sheen
    if emit is not None:
        b.inputs['Emission Color'].default_value = rgb(emit)
        b.inputs['Emission Strength'].default_value = emit_strength
    _MATS[name] = m
    return m


# ---------------------------------------------------------------- pieces
def link(ob, coll, kind='solid'):
    coll.objects.link(ob)
    ob['kind'] = kind
    if ob.data is not None:
        ob.data['kind'] = kind
    return ob


def bevel(ob, width=BEVEL, segments=2):
    md = ob.modifiers.new('bevel', 'BEVEL'); md.width = width; md.segments = segments
    md.limit_method = 'ANGLE'; md.angle_limit = math.radians(40)
    return ob


def mesh_object(name, verts, faces, mat, coll, kind='solid', smooth=False, bev=0.0):
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); me.validate()
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    if smooth:
        me.shade_smooth()
    if isinstance(mat, (list, tuple)):
        for mm in mat:
            me.materials.append(mm)
    elif mat is not None:
        me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    link(ob, coll, kind)
    if bev > 0:
        bevel(ob, bev)
    return ob


def _box_vf(lo, hi, o=0):
    (x0, y0, z0), (x1, y1, z1) = lo, hi
    x0, x1 = min(x0, x1), max(x0, x1); y0, y1 = min(y0, y1), max(y0, y1); z0, z1 = min(z0, z1), max(z0, z1)
    v = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
    f = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    return v, [tuple(o + i for i in q) for q in f]


def box(name, lo, hi, mat, coll, kind='solid', bev=BEVEL):
    v, f = _box_vf(lo, hi)
    return mesh_object(name, v, f, mat, coll, kind, bev=bev)


class Batch:
    """many boxes (and other bits) in one mesh with several material slots: fewer objects, the same detail"""

    def __init__(self, name, coll, kind='solid', bev=BEVEL):
        self.name, self.coll, self.kind, self.bev = name, coll, kind, bev
        self.V, self.F, self.M, self.mats = [], [], [], []

    def slot(self, mat):
        if mat not in self.mats:
            self.mats.append(mat)
        return self.mats.index(mat)

    def box(self, lo, hi, mat):
        v, f = _box_vf(lo, hi, len(self.V)); s = self.slot(mat)
        self.V += v; self.F += f; self.M += [s] * len(f)

    def poly(self, verts, faces, mat):
        o = len(self.V); s = self.slot(mat)
        self.V += [tuple(v) for v in verts]; self.F += [tuple(o + i for i in f) for f in faces]; self.M += [s] * len(faces)

    def cyl(self, p0, p1, r, mat, n=12):
        V, Fc = cylinder_vf(p0, p1, r, n, len(self.V)); s = self.slot(mat)
        self.V += V; self.F += Fc; self.M += [s] * len(Fc)

    def done(self, smooth=False):
        if not self.F:
            return None
        ob = mesh_object(self.name, self.V, self.F, self.mats, self.coll, self.kind, smooth=smooth, bev=self.bev)
        for p, s in zip(ob.data.polygons, self.M):
            p.material_index = s
        return ob


def cylinder_vf(p0, p1, r, n=16, o=0, caps=True):
    p0, p1 = Vector(p0), Vector(p1); ax = p1 - p0; L = ax.length
    q = ax.to_track_quat('Z', 'Y')
    V, Fc = [], []
    for k in range(n):
        a = 2 * math.pi * k / n
        for t in (0, L):
            V.append(tuple(p0 + q @ Vector((r * math.cos(a), r * math.sin(a), t))))
    for k in range(n):
        a, b = 2 * k, 2 * ((k + 1) % n)
        Fc.append((o + a, o + b, o + b + 1, o + a + 1))
    if caps:
        Fc.append(tuple(o + 2 * k for k in reversed(range(n)))); Fc.append(tuple(o + 2 * k + 1 for k in range(n)))
    return V, Fc


def cylinder(name, p0, p1, r, mat, coll, n=16, kind='solid', caps=True):
    V, Fc = cylinder_vf(p0, p1, r, n, 0, caps)
    return mesh_object(name, V, Fc, mat, coll, kind, smooth=True)


def pipe(name, pts, r, mat, coll, kind='solid'):
    """a bent pipe through points (a poly curve with a round bevel)"""
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = r; cu.bevel_resolution = 3
    sp = cu.splines.new('POLY'); sp.points.add(len(pts) - 1)
    for p, q in zip(sp.points, pts):
        p.co = (q[0], q[1], q[2], 1)
    cu.use_fill_caps = True
    ob = bpy.data.objects.new(name, cu); cu.materials.append(mat)
    return link(ob, coll, kind)


def prism(name, poly, off, mat, coll, kind='solid', bev=BEVEL):
    """a planar polygon (3D points) extruded by the vector off"""
    n = len(poly); off = Vector(off)
    V = [tuple(p) for p in poly] + [tuple(Vector(p) + off) for p in poly]
    Fc = [tuple(reversed(range(n))), tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    return mesh_object(name, V, Fc, mat, coll, kind, bev=bev)


def rect_minus(u0, u1, v0, v1, holes):
    """the rectangle [u0,u1]x[v0,v1] minus holes [(a0,a1,b0,b1)], as rectangles (a grid on the holes' edges, merged
    along v)"""
    us = sorted({u0, u1} | {h[0] for h in holes if u0 < h[0] < u1} | {h[1] for h in holes if u0 < h[1] < u1})
    vs = sorted({v0, v1} | {h[2] for h in holes if v0 < h[2] < v1} | {h[3] for h in holes if v0 < h[3] < v1})
    out = []
    for i in range(len(us) - 1):
        run = None
        for j in range(len(vs) - 1):
            cu, cv = (us[i] + us[i + 1]) / 2, (vs[j] + vs[j + 1]) / 2
            solid = not any(h[0] <= cu <= h[1] and h[2] <= cv <= h[3] for h in holes)
            if solid and run is None:
                run = vs[j]
            if not solid and run is not None:
                out.append((us[i], us[i + 1], run, vs[j])); run = None
        if run is not None:
            out.append((us[i], us[i + 1], run, vs[-1]))
    return out


def wall(batch, axis, plane, out, u0, u1, z0, z1, holes, mat, thick=0.12):
    """a wall slab: axis 'x' (a wall along y, at x = plane) or 'y' (along x, at y = plane); out: +1/-1 its outer side;
    holes [(u0, u1, z0, z1)] in its own (u along the wall, z) coordinates"""
    for a0, a1, b0, b1 in rect_minus(u0, u1, z0, z1, holes):
        if axis == 'x':
            batch.box((plane - out * thick, a0, b0), (plane, a1, b1), mat)
        else:
            batch.box((a0, plane - out * thick, b0), (a1, plane, b1), mat)


def clapboard(batch, axis, plane, out, u0, u1, z0, z1, holes, mat, course=0.19, lap=0.022, gap=0.004):
    """lapped boards (下見板) on a wall's outer face: each course a wedge (its foot out by lap), skipping the openings"""
    z = z0
    while z < z1 - 0.02:
        zt = min(z1, z + course)
        spans = [(u0, u1)]
        for a0, a1, b0, b1 in holes:
            if b0 < zt and b1 > z:
                nsp = []
                for s0, s1 in spans:
                    if a1 <= s0 or a0 >= s1:
                        nsp.append((s0, s1))
                    else:
                        if a0 > s0:
                            nsp.append((s0, a0))
                        if a1 < s1:
                            nsp.append((a1, s1))
                spans = nsp
        for s0, s1 in spans:
            if s1 - s0 < 0.02:
                continue
            sec = [(0.0, z), (lap, z), (0.004, zt - gap), (0.0, zt - gap)]     # (out from the face, z)
            V = []
            for u in (s0, s1):
                for d, zz in sec:
                    V.append((plane + out * d, u, zz) if axis == 'x' else (u, plane + out * d, zz))
            Fq = [(0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]
            batch.poly(V, Fq, mat)
        z += course


def window(batch, axis, plane, out, u0, u1, z0, z1, mats, mullions=1, depth=0.12, t=0.06, sill=True, transoms=0):
    """a window in a wall: its casing on the face, its reveal, a sill out with a drip, sash rails, mullions, transoms,
    the glass between; mats: dict(frame, sill, glass)"""
    P = lambda d, u, z: (plane + out * d, u, z) if axis == 'x' else (u, plane + out * d, z)

    def bx(d0, d1, a0, a1, b0, b1, m):
        batch.box(P(d0, a0, b0), P(d1, a1, b1), m)
    bx(-0.01, 0.035, u0 - t, u0, z0 - t, z1 + t, mats['frame']); bx(-0.01, 0.035, u1, u1 + t, z0 - t, z1 + t, mats['frame'])
    bx(-0.01, 0.035, u0, u1, z1, z1 + t, mats['frame'])
    bx(-depth, 0.0, u0, u0 + 0.025, z0, z1, mats['frame']); bx(-depth, 0.0, u1 - 0.025, u1, z0, z1, mats['frame'])
    bx(-depth, 0.0, u0, u1, z1 - 0.025, z1, mats['frame'])
    if sill:
        bx(-depth, 0.07, u0 - t - 0.03, u1 + t + 0.03, z0 - 0.045, z0, mats['sill'])
    else:
        bx(-depth, 0.0, u0, u1, z0, z0 + 0.025, mats['frame'])
    d0, d1 = -depth * 0.55 - 0.03, -depth * 0.55 + 0.01
    for k in range(1, mullions + 1):
        u = u0 + (u1 - u0) * k / (mullions + 1)
        bx(d0, d1, u - 0.022, u + 0.022, z0, z1, mats['frame'])
    for k in range(1, transoms + 1):
        z = z0 + (z1 - z0) * k / (transoms + 1)
        bx(d0, d1, u0, u1, z - 0.02, z + 0.02, mats['frame'])
    bx(d0, d1, u0, u1, z0 + 0.02, z0 + 0.05, mats['frame']); bx(d0, d1, u0, u1, z1 - 0.05, z1 - 0.02, mats['frame'])
    batch.box(P(-depth * 0.55 - 0.012, u0 + 0.02, z0 + 0.02), P(-depth * 0.55 - 0.008, u1 - 0.02, z1 - 0.02), mats['glass'])


def curtain(name, axis, plane, out, u0, u1, z0, z1, mat, coll, folds=7, amp=0.035):
    """a cloth curtain: a plane with folds (a sine across it), hanging just inside a window"""
    nu, nv = max(8, folds * 6), 6
    V, Fc = [], []
    for j in range(nv + 1):
        z = z0 + (z1 - z0) * j / nv
        for i in range(nu + 1):
            t = i / nu; u = u0 + (u1 - u0) * t
            d = -amp * (1 + math.sin(t * folds * 2 * math.pi)) * (0.7 + 0.3 * (1 - j / nv))
            V.append((plane + out * d, u, z) if axis == 'x' else (u, plane + out * d, z))
    for j in range(nv):
        for i in range(nu):
            a = j * (nu + 1) + i
            Fc.append((a, a + 1, a + nu + 2, a + nu + 1))
    return mesh_object(name, V, Fc, mat, coll, 'card', smooth=True)


def text(name, s, fnt, size, mat, coll, depth=0.02, align='CENTER'):
    cu = bpy.data.curves.new(name, 'FONT'); cu.body = s; cu.font = fnt; cu.size = size; cu.extrude = depth
    cu.align_x = align; cu.align_y = 'CENTER'
    ob = bpy.data.objects.new(name, cu); ob.data.materials.append(mat)
    return link(ob, coll, 'card')


def area_light(name, loc, size, energy, color, coll, rot=(0, 0, 0), size_y=None):
    ld = bpy.data.lights.new(name, 'AREA'); ld.energy = energy; ld.color = rgb(color)[:3]; ld.shape = 'RECTANGLE'
    ld.size = size; ld.size_y = size_y or size
    ob = bpy.data.objects.new(name, ld); ob.location = loc; ob.rotation_euler = rot; coll.objects.link(ob)
    ob.visible_camera = False; ob.visible_glossy = False; ob.visible_transmission = False
    return ob


def point_light(name, loc, energy, color, coll, radius=0.05):
    ld = bpy.data.lights.new(name, 'POINT'); ld.energy = energy; ld.color = rgb(color)[:3]; ld.shadow_soft_size = radius
    ob = bpy.data.objects.new(name, ld); ob.location = loc; coll.objects.link(ob)
    ob.visible_camera = False; ob.visible_glossy = False; ob.visible_transmission = False
    return ob


# ---------------------------------------------------------------- proofs
def read_png(path):
    im = bpy.data.images.load(path, check_existing=False); im.colorspace_settings.name = 'Non-Color'
    px = np.empty(im.size[0] * im.size[1] * 4, np.float32); im.pixels.foreach_get(px)
    a = px.reshape(im.size[1], im.size[0], 4)[::-1].copy(); bpy.data.images.remove(im)
    return a


def write_png(path, a):
    h, w = a.shape[:2]
    im = bpy.data.images.new(os.path.basename(path), w, h, alpha=True)
    im.colorspace_settings.name = 'Non-Color'
    im.pixels.foreach_set(np.ascontiguousarray(a[::-1]).astype(np.float32).ravel())
    im.filepath_raw = path; im.file_format = 'PNG'; im.save(); bpy.data.images.remove(im)


def _still(sc):
    try:
        sc.render.image_settings.media_type = 'IMAGE'
    except Exception:
        pass
    sc.render.image_settings.file_format = 'PNG'


def render_front(sc, cam, out_dir, crop, samples=128):
    """front.png from the painting's camera; compare.png: the crop (x0, y0, x1, y1) of the render beside the painting's, x2"""
    os.makedirs(out_dir, exist_ok=True)
    cycles(sc, samples); _still(sc)
    sc.camera = cam
    sc.render.filepath = os.path.join(out_dir, 'front.png')
    bpy.ops.render.render(write_still=True)
    r = read_png(sc.render.filepath)
    p = np.concatenate([poster() / 255.0, np.ones(poster().shape[:2] + (1,))], -1)
    x0, y0, x1, y1 = crop
    a, b = r[y0:y1, x0:x1], p[y0:y1, x0:x1]
    gap = np.ones((y1 - y0, 6, 4)); gap[..., :3] = 0.1
    c = np.concatenate([a, gap, b], 1)
    c = np.repeat(np.repeat(c, 2, 0), 2, 1)
    write_png(os.path.join(out_dir, 'compare.png'), c)


def look_camera(sc, name, loc, target, lens=30):
    cd = bpy.data.cameras.new(name); cd.lens = lens; cd.sensor_width = 36; cd.clip_start = 0.05; cd.clip_end = 50000
    cam = bpy.data.objects.new(name, cd); sc.collection.objects.link(cam)
    cam.location = loc
    cam.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    return cam


def render_view(sc, cam, path, samples=128, w=960, h=540):
    cycles(sc, samples, w, h); _still(sc)
    sc.camera = cam; sc.render.filepath = path
    bpy.ops.render.render(write_still=True)


def render_orbit(sc, target, radius, out_dir, height=4.0, start=-60.0, sweep=300.0, seconds=10, fps=24, samples=64,
                 w=960, h=540, lens=30):
    """orbit.mp4: the camera circling the building about the vertical through target, from angle start (degrees, 0 =
    +x, counter-clockwise from above) over sweep degrees, at height (bobbing a little), looking at target"""
    os.makedirs(out_dir, exist_ok=True)
    cd = bpy.data.cameras.new('orbit'); cd.lens = lens; cd.sensor_width = 36; cd.clip_start = 0.05; cd.clip_end = 50000
    cam = bpy.data.objects.new('orbit', cd); sc.collection.objects.link(cam)
    tgt = bpy.data.objects.new('orbit_target', None); tgt.location = target; sc.collection.objects.link(tgt)
    con = cam.constraints.new('TRACK_TO'); con.target = tgt; con.track_axis = 'TRACK_NEGATIVE_Z'; con.up_axis = 'UP_Y'
    n = seconds * fps
    sc.frame_start, sc.frame_end = 1, n
    sc.render.fps = fps
    for i in range(n):
        t = i / (n - 1)
        a = math.radians(start + sweep * t)
        cam.location = (target[0] + radius * math.cos(a), target[1] + radius * math.sin(a), height + 0.8 * math.sin(t * math.pi * 2))
        cam.keyframe_insert('location', frame=i + 1)
    sc.camera = cam
    cycles(sc, samples, w, h)
    sc.cycles.adaptive_threshold = 0.05; sc.cycles.max_bounces = 4; sc.cycles.diffuse_bounces = 2
    sc.render.use_persistent_data = True
    try:
        sc.render.image_settings.media_type = 'VIDEO'
    except Exception:
        pass
    sc.render.image_settings.file_format = 'FFMPEG'
    sc.render.ffmpeg.format = 'MPEG4'; sc.render.ffmpeg.codec = 'H264'
    sc.render.ffmpeg.constant_rate_factor = 'HIGH'; sc.render.ffmpeg.ffmpeg_preset = 'GOOD'
    sc.render.filepath = os.path.join(out_dir, 'orbit.mp4')
    bpy.ops.render.render(animation=True)


def stage(sc, x0=-14.0, x1=4.0, y0=-2.0, y1=22.0):
    """a ground for the renders only (not exported): the left sidewalk and the road, so the building stands somewhere"""
    coll = bpy.data.collections.new('stage'); sc.collection.children.link(coll)
    road = material('stage_asphalt', (40, 38, 48), 'concrete', rough=0.8, grime=0.1)
    walk = material('stage_pavement', (70, 60, 70), 'concrete', rough=0.75, grime=0.2)
    box('stage_road', (-2.8, y0, -0.2), (x1, y1, 0.0), road, coll, bev=0)
    box('stage_walk', (x0, y0, -0.2), (-2.8, y1, TR), walk, coll, bev=0.01)
    return coll


def export(coll, path):
    """the collection's objects (meshes, text and curves as meshes, modifiers applied) to a glb with materials"""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    for o in bpy.context.scene.objects:
        o.select_set(False)
    for o in coll.all_objects:
        if o.type in ('MESH', 'FONT', 'CURVE'):
            o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', use_selection=True, export_extras=True, export_yup=True,
                              export_apply=True, export_materials='EXPORT', export_lights=False, export_cameras=False)
