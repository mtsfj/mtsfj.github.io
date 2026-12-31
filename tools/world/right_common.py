"""Shared helpers for the right side's buildings in 3D (tools/world/ichiraku.py, arcade.py, tower_right.py).

The painting's camera (tools/zombie_sol.py, model B): eye 1.41 m over the road, principal point = vanishing point
(700, 615) of the 1456 x 816 picture, focal 959.5 px, level. Blender axes here: X right, Y ahead (the depth D), Z up;
the glTF exporter turns them into three.js's (x, y up, -z ahead): the eye at (0, 1.41, 0) looking along -z.
A point X m right of the eye's line, D m ahead, H m up is seen at column 700 + f X / D, row 615 - f (H - 1.41) / D.
The right fronts stand on X = 4.62 (zombie_sol.XR).

Materials are procedural PBR (wood grain, painted wood with wear, plaster, concrete, metal, fabric, glass, roofing),
with grime in the creases (ambient occlusion) and wear on the edges (pointiness); their colours are sampled from the
painting (assets/poster_settled.webp): a surface's mean colour. No image of the painting is ever put on a building.
"""
import math
import os
import shutil
import subprocess
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
A = lambda p: os.path.join(ROOT, 'assets', p)
F, CX, CY, EYE, TR = 959.5, 700.0, 615.0, 1.41, 0.15
W, H = 1456, 816
XR = 4.62


# ---- the camera's geometry
def on_x(x, y, xp=XR):
    d = F * xp / (x - CX)
    return Vector((xp, d, EYE - (y - CY) * d / F))


def on_d(x, y, dp):
    return Vector(((x - CX) * dp / F, dp, EYE - (y - CY) * dp / F))


def d_of_col(x, xp=XR):
    return F * xp / (x - CX)


def to_px(p):
    return CX + F * p[0] / p[1], CY - F * (p[2] - EYE) / p[1]


# ---- the painting's colours
_POSTER = None


def poster():
    global _POSTER
    if _POSTER is None:
        img = bpy.data.images.load(A('poster_settled.webp'), check_existing=True)
        w, h = img.size
        _POSTER = np.array(img.pixels[:], dtype=np.float32).reshape(h, w, 4)[::-1, :, :3]
    return _POSTER


def srgb_to_lin(c):
    c = np.asarray(c, float)
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def sample(box, k=1.0):
    """the painting's mean colour in a picture box (x0, y0, x1, y1), linear, times k"""
    x0, y0, x1, y1 = (int(round(v)) for v in box)
    c = poster()[y0:y1, x0:x1].reshape(-1, 3).mean(0)
    return tuple(float(v) for v in np.clip(srgb_to_lin(c) * k, 0, 1))


# ---- procedural materials
KINDS = {   # kind: roughness range, colour variation, pattern, bump, metallic
    'wood': dict(rough=(0.45, 0.75), var=0.3, pattern='wave', scale=9.0, bump=0.25, metal=0.0, dist=2.5),
    'painted_wood': dict(rough=(0.4, 0.7), var=0.18, pattern='wave', scale=4.0, bump=0.12, metal=0.0, wear=True),
    'plaster': dict(rough=(0.75, 0.95), var=0.15, pattern='noise', scale=18.0, bump=0.18, metal=0.0),
    'concrete': dict(rough=(0.7, 0.95), var=0.22, pattern='noise', scale=9.0, bump=0.3, metal=0.0),
    'stone': dict(rough=(0.55, 0.85), var=0.25, pattern='voronoi', scale=12.0, bump=0.35, metal=0.0),
    'metal': dict(rough=(0.25, 0.55), var=0.12, pattern='noise', scale=6.0, bump=0.05, metal=0.85),
    'painted_metal': dict(rough=(0.35, 0.6), var=0.12, pattern='noise', scale=8.0, bump=0.05, metal=0.2, wear=True),
    'fabric': dict(rough=(0.85, 1.0), var=0.2, pattern='wave', scale=60.0, bump=0.1, metal=0.0, sheen=0.5),
    'roof': dict(rough=(0.6, 0.9), var=0.25, pattern='noise', scale=5.0, bump=0.25, metal=0.0),
    'plastic': dict(rough=(0.3, 0.45), var=0.05, pattern='noise', scale=10.0, bump=0.02, metal=0.0),
    'ceramic': dict(rough=(0.08, 0.2), var=0.04, pattern='noise', scale=10.0, bump=0.01, metal=0.0),
    'rubber': dict(rough=(0.8, 0.95), var=0.05, pattern='noise', scale=20.0, bump=0.05, metal=0.0),
}


def pbr(name, color, kind='plaster', emit=None, strength=1.0, grime=0.35, axis='Z', scale=None):
    """a procedural PBR material: its colour varied by its pattern (wood grain bands along `axis`, noise, voronoi),
    grime in the creases (ambient occlusion), edge wear on painted surfaces, roughness varied, a fine bump"""
    m = bpy.data.materials.get(name)
    if m:
        return m
    k = KINDS[kind]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.diffuse_color = (*color, 1)
    nt = m.node_tree
    N, L = nt.nodes, nt.links
    b = N['Principled BSDF']
    b.inputs['Metallic'].default_value = k['metal']
    if k.get('sheen'):
        b.inputs['Sheen Weight'].default_value = k['sheen']
    tc = N.new('ShaderNodeTexCoord')
    if k['pattern'] == 'wave':
        t = N.new('ShaderNodeTexWave')
        t.bands_direction = axis
        t.inputs['Scale'].default_value = scale or k['scale']
        t.inputs['Distortion'].default_value = k.get('dist', 8.0)
        t.inputs['Detail'].default_value = 4.0
        fac = t.outputs['Fac']
    elif k['pattern'] == 'voronoi':
        t = N.new('ShaderNodeTexVoronoi')
        t.inputs['Scale'].default_value = k['scale']
        fac = t.outputs['Distance']
    else:
        t = N.new('ShaderNodeTexNoise')
        t.inputs['Scale'].default_value = k['scale']
        t.inputs['Detail'].default_value = 6.0
        fac = t.outputs['Fac']
    L.new(tc.outputs['Object'], t.inputs['Vector'])
    fine = N.new('ShaderNodeTexNoise')
    fine.inputs['Scale'].default_value = 120.0
    fine.inputs['Detail'].default_value = 8.0
    L.new(tc.outputs['Object'], fine.inputs['Vector'])
    # colour: two tones of the sampled colour by the pattern
    mix = N.new('ShaderNodeMix')
    mix.data_type = 'RGBA'
    dark = tuple(v * (1 - k['var']) for v in color)
    light = tuple(min(1.0, v * (1 + k['var'] * 0.6)) for v in color)
    mix.inputs['A'].default_value = (*dark, 1)
    mix.inputs['B'].default_value = (*light, 1)
    L.new(fac, mix.inputs['Factor'])
    col = mix.outputs['Result']
    # grime in the creases
    if grime:
        ao = N.new('ShaderNodeAmbientOcclusion')
        ao.inputs['Distance'].default_value = 0.25
        g = N.new('ShaderNodeMix')
        g.data_type = 'RGBA'
        g.blend_type = 'MULTIPLY'
        inv = N.new('ShaderNodeMath')
        inv.operation = 'SUBTRACT'
        inv.inputs[0].default_value = 1.0
        L.new(ao.outputs['AO'], inv.inputs[1])
        sc_ = N.new('ShaderNodeMath')
        sc_.operation = 'MULTIPLY'
        sc_.inputs[1].default_value = grime
        L.new(inv.outputs[0], sc_.inputs[0])
        L.new(sc_.outputs[0], g.inputs['Factor'])
        L.new(col, g.inputs['A'])
        g.inputs['B'].default_value = (0.25, 0.2, 0.18, 1)
        col = g.outputs['Result']
    # wear on the edges (painted surfaces: the paint chipped lighter)
    if k.get('wear'):
        geo = N.new('ShaderNodeNewGeometry')
        ramp = N.new('ShaderNodeValToRGB')
        ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[1].position = 0.52, 0.6
        L.new(geo.outputs['Pointiness'], ramp.inputs['Fac'])
        w_ = N.new('ShaderNodeMix')
        w_.data_type = 'RGBA'
        L.new(ramp.outputs['Color'], w_.inputs['Factor'])
        L.new(col, w_.inputs['A'])
        w_.inputs['B'].default_value = (*tuple(min(1.0, v * 1.8 + 0.02) for v in color), 1)
        col = w_.outputs['Result']
    L.new(col, b.inputs['Base Color'])
    # roughness from the fine noise
    rr = N.new('ShaderNodeMapRange')
    rr.inputs['To Min'].default_value, rr.inputs['To Max'].default_value = k['rough']
    L.new(fine.outputs['Fac'], rr.inputs['Value'])
    L.new(rr.outputs['Result'], b.inputs['Roughness'])
    bump = N.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = k['bump']
    bump.inputs['Distance'].default_value = 0.01
    L.new(fine.outputs['Fac'], bump.inputs['Height'])
    L.new(bump.outputs['Normal'], b.inputs['Normal'])
    if emit is not None:
        b.inputs['Emission Color'].default_value = (*emit, 1)
        b.inputs['Emission Strength'].default_value = strength
    return m


def glass_mat(name, tint=(0.9, 0.92, 0.95), rough=0.02):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*tint, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Transmission Weight'].default_value = 1.0
    b.inputs['IOR'].default_value = 1.45
    m.diffuse_color = (*tint, 0.3)
    return m


def emit_mat(name, color, strength=5.0):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Emission Color'].default_value = (*color, 1)
    b.inputs['Emission Strength'].default_value = strength
    m.diffuse_color = (*color, 1)
    return m


def mat(name, color, rough=0.7, metal=0.0, emit=None, strength=1.0, noise=0.0, noise_scale=40.0, wave=None,
        alpha=1.0, transmission=0.0):
    """(the first pass's simple material, kept for the parts not yet redone)"""
    if transmission:
        return glass_mat(name)
    if emit is not None and noise == 0 and wave is None:
        return emit_mat(name, emit, strength)
    kind = 'metal' if metal > 0.5 else ('wood' if wave else 'plaster')
    return pbr(name, color, kind, emit=emit, strength=strength)


# ---- geometry
class Part:
    """the objects of one building, named with its prefix, linked into a collection; boxes are bevelled"""

    def __init__(self, prefix, coll):
        self.prefix, self.coll, self.objs = prefix, coll, []

    def mesh(self, name, verts, faces, material, smooth=False, bevel=0.0):
        me = bpy.data.meshes.new(self.prefix + name)
        me.from_pydata([tuple(map(float, v)) for v in verts], [], faces)
        me.validate()
        bm = bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        bm.to_mesh(me)
        bm.free()
        if material:
            me.materials.append(material)
        if smooth:
            for p in me.polygons:
                p.use_smooth = True
        ob = bpy.data.objects.new(self.prefix + name, me)
        self.coll.objects.link(ob)
        self.objs.append(ob)
        if bevel:
            self.bevel(ob, bevel)
        return ob

    @staticmethod
    def bevel(ob, w=0.015, seg=2):
        md = ob.modifiers.new('bevel', 'BEVEL')
        md.width, md.segments, md.limit_method = w, seg, 'ANGLE'
        md.harden_normals = False
        return md

    def box(self, name, x0, x1, d0, d1, h0, h1, material, bevel=0.012):
        v = [(x, d, h) for h in (h0, h1) for d in (d0, d1) for x in (x0, x1)]
        f = [[0, 1, 3, 2], [4, 6, 7, 5], [0, 4, 5, 1], [2, 3, 7, 6], [0, 2, 6, 4], [1, 5, 7, 3]]
        w = min(bevel, 0.3 * min(abs(x1 - x0), abs(d1 - d0), abs(h1 - h0))) if bevel else 0
        return self.mesh(name, v, f, material, bevel=w)

    def wall(self, name, a, b, h0, h1, thick, material, inward=1, bevel=0.01):
        """a wall along the plan segment a -> b ((X, D) points), its thickness to the segment's left (inward=1) or
        right (-1), from h0 to h1"""
        a, b = Vector((a[0], a[1], 0)), Vector((b[0], b[1], 0))
        t = (b - a).normalized()
        n = Vector((-t.y, t.x, 0)) * inward * thick
        q = [a, b, b + n, a + n]
        return self.hexa(name, [(p.x, p.y, h0) for p in q], [(p.x, p.y, h1) for p in q], material, bevel=bevel)

    def slab(self, name, poly, h0, h1, material, bevel=0.0):
        """a prism on a plan polygon ((X, D) points, counter-clockwise), from h0 to h1"""
        n = len(poly)
        v = [(x, d, h0) for x, d in poly] + [(x, d, h1) for x, d in poly]
        f = [list(range(n))[::-1], list(range(n, 2 * n))] + [[i, (i + 1) % n, n + (i + 1) % n, n + i] for i in range(n)]
        return self.mesh(name, v, f, material, bevel=bevel)

    def hexa(self, name, front, back, material, bevel=0.012):
        v = list(front) + list(back)
        f = [[0, 1, 2, 3], [7, 6, 5, 4], [0, 4, 5, 1], [1, 5, 6, 2], [2, 6, 7, 3], [3, 7, 4, 0]]
        return self.mesh(name, v, f, material, bevel=bevel)

    def cylinder(self, name, center, r, h0, h1, material, seg=20, axis='Z', r1=None, bevel=0.0, caps=True):
        """axis Z: center (X, D), from H h0 to h1; axis X: center (D, H), along X; axis Y: center (X, H), along D"""
        r1 = r if r1 is None else r1
        v, f = [], []
        for k in range(seg):
            t = 2 * math.pi * k / seg
            c, s = math.cos(t), math.sin(t)
            for z, rr in ((h0, r), (h1, r1)):
                if axis == 'Z':
                    v.append((center[0] + rr * c, center[1] + rr * s, z))
                elif axis == 'X':
                    v.append((z, center[0] + rr * c, center[1] + rr * s))
                else:
                    v.append((center[0] + rr * c, z, center[1] + rr * s))
        for k in range(seg):
            a, b = 2 * k, 2 * ((k + 1) % seg)
            f.append([a, b, b + 1, a + 1])
        if caps:
            f.append([2 * k for k in range(seg)][::-1])
            f.append([2 * k + 1 for k in range(seg)])
        return self.mesh(name, v, f, material, smooth=True, bevel=bevel)

    def tube(self, name, pts, r, material, seg=10):
        """a round tube along a polyline (pipes, conduits, arms, bars)"""
        cu = bpy.data.curves.new(self.prefix + name, 'CURVE')
        cu.dimensions = '3D'
        cu.bevel_depth, cu.bevel_resolution = r, max(1, seg // 4)
        cu.use_fill_caps = True
        sp = cu.splines.new('POLY')
        sp.points.add(len(pts) - 1)
        for p, q in zip(sp.points, pts):
            p.co = (q[0], q[1], q[2], 1)
        return self._curve_to_mesh(name, cu, material)

    def _curve_to_mesh(self, name, cu, material, matrix=None):
        tmp = bpy.data.objects.new('tmp_curve', cu)
        self.coll.objects.link(tmp)
        if matrix is not None:
            tmp.matrix_world = matrix
        dg = bpy.context.evaluated_depsgraph_get()
        me = bpy.data.meshes.new_from_object(tmp.evaluated_get(dg))
        me.name = self.prefix + name
        me.transform(tmp.matrix_world)
        self.coll.objects.unlink(tmp)
        bpy.data.objects.remove(tmp)
        bpy.data.curves.remove(cu)
        me.materials.clear()
        me.materials.append(material)
        for p in me.polygons:
            p.use_smooth = True
        ob = bpy.data.objects.new(self.prefix + name, me)
        self.coll.objects.link(ob)
        self.objs.append(ob)
        return ob

    def text(self, name, body, size, material, loc, extrude=0.01, font='Noto Sans CJK Regular.woff2', facing='-X',
             spacing=1.0, align='LEFT', tilt=0.0, length=None, height=None, bevel=0.0):
        """modelled lettering, extruded (and rounded: bevel), made a mesh; facing '-X': on a right front, read toward
        the eye (its x along -Y); '+X': on a back wall, read from behind; '-Y': face on toward the eye"""
        fp = os.path.join(bpy.utils.system_resource('DATAFILES'), 'fonts', font)
        fnt = bpy.data.fonts.load(fp, check_existing=True)
        cu = bpy.data.curves.new(self.prefix + name, 'FONT')
        cu.body, cu.font, cu.size, cu.extrude = body, fnt, size, extrude
        cu.space_character = spacing
        cu.align_x = align
        cu.bevel_depth = bevel
        tmp = bpy.data.objects.new('tmp_text', cu)
        self.coll.objects.link(tmp)
        sx = 1.0
        if height:
            cu.size = height / 0.73
            bpy.context.view_layer.update()
            sx = length / max(1e-6, tmp.dimensions.x)
        elif length:
            bpy.context.view_layer.update()
            cu.size = size * length / max(1e-6, tmp.dimensions.x)
        if facing == '-X':
            rot = Matrix(((0, 0, -1), (-1, 0, 0), (0, 1, 0))).to_4x4()
        elif facing == '+X':
            rot = Matrix(((0, 0, 1), (1, 0, 0), (0, 1, 0))).to_4x4()
        else:
            rot = Matrix(((1, 0, 0), (0, 0, -1), (0, 1, 0))).to_4x4()
        mw = Matrix.Translation(loc) @ rot @ Matrix.Rotation(tilt, 4, 'Z') @ Matrix.Diagonal((sx, 1.0, 1.0, 1.0))
        self.coll.objects.unlink(tmp)
        bpy.data.objects.remove(tmp)
        return self._curve_to_mesh(name, cu, material, mw)

    def light(self, name, kind, loc, energy, color, size=0.3, rot=(0, 0, 0), spot=None):
        ld = bpy.data.lights.new(self.prefix + name, kind)
        ld.energy, ld.color = energy, color
        if kind == 'AREA':
            ld.size = size
        elif kind in ('POINT', 'SPOT'):
            ld.shadow_soft_size = size
        if kind == 'SPOT' and spot:
            ld.spot_size, ld.spot_blend = spot
        ob = bpy.data.objects.new(self.prefix + name, ld)
        ob.location, ob.rotation_euler = loc, rot
        self.coll.objects.link(ob)
        self.objs.append(ob)
        return ob


def look_at(ob, target):
    d = Vector(target) - ob.location
    ob.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()


# ---- the scene: the painting's camera, the evening, render and export
def scene_setup(samples=128):
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    sc = bpy.context.scene
    cam = bpy.data.objects.new('painting_camera', bpy.data.cameras.new('painting_camera'))
    sc.collection.objects.link(cam)
    sc.camera = cam
    c = cam.data
    c.sensor_fit, c.sensor_width, c.lens = 'HORIZONTAL', 36.0, F * 36.0 / W
    c.shift_x, c.shift_y = (W / 2 - CX) / W, (CY - H / 2) / W
    c.clip_start, c.clip_end = 0.1, 3000
    cam.location, cam.rotation_euler = (0, 0, EYE), (math.pi / 2, 0, 0)
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 6
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = W, H, 100
    try:
        sc.view_settings.view_transform = 'AgX'
        sc.view_settings.look = 'AgX - Medium High Contrast'
    except TypeError:
        sc.view_settings.view_transform = 'Standard'
    sc.view_settings.exposure = 1.3
    sc.render.film_transparent = False
    # the evening: a physical sky, the sun just set at the street's end (ahead, a little left), its pink-orange
    # glow, a dim violet zenith (the painting's), plus a faint violet fill from it
    wd = bpy.data.worlds.new('evening')
    sc.world = wd
    wd.use_nodes = True
    nt = wd.node_tree
    bg = nt.nodes['Background']
    sky = nt.nodes.new('ShaderNodeTexSky')
    sky.sky_type = 'MULTIPLE_SCATTERING'
    sky.sun_elevation = math.radians(1.5)
    sky.sun_rotation = math.radians(170.0)       # (ahead: +Y, a little to the left)
    sky.sun_intensity = 0.25
    sky.air_density, sky.aerosol_density = 1.0, 2.5
    tint = nt.nodes.new('ShaderNodeMix')
    tint.data_type = 'RGBA'
    tint.blend_type = 'MULTIPLY'
    tint.inputs['Factor'].default_value = 1.0
    tint.inputs['B'].default_value = (*sample((300, 0, 600, 60), 6.0), 1)
    nt.links.new(sky.outputs['Color'], tint.inputs['A'])
    add = nt.nodes.new('ShaderNodeMix')
    add.data_type = 'RGBA'
    add.blend_type = 'ADD'
    add.inputs['Factor'].default_value = 1.0
    add.inputs['B'].default_value = (*sample((300, 0, 600, 60), 0.6), 1)
    nt.links.new(tint.outputs['Result'], add.inputs['A'])
    nt.links.new(add.outputs['Result'], bg.inputs['Color'])
    bg.inputs['Strength'].default_value = 0.35
    # the street for the proofs only (not exported): the road, the right sidewalk and its kerb
    road = pbr('proof_road', sample((560, 760, 700, 800), 1.0), 'concrete')
    walk = pbr('proof_walk', sample((1000, 770, 1100, 800), 1.0), 'stone')
    for name, v, m in (('proof_road', [(-20, -5, 0), (2.8, -5, 0), (2.8, 80, 0), (-20, 80, 0)], road),
                       ('proof_walk', [(2.8, -5, TR), (30, -5, TR), (30, 80, TR), (2.8, 80, TR)], walk),
                       ('proof_kerb', [(2.8, -5, 0), (2.8, 80, 0), (2.8, 80, TR), (2.8, -5, TR)], walk)):
        me = bpy.data.meshes.new(name)
        me.from_pydata(v, [], [[0, 1, 2, 3]])
        me.materials.append(m)
        sc.collection.objects.link(bpy.data.objects.new(name, me))
    coll = bpy.data.collections.new('part')
    sc.collection.children.link(coll)
    return sc, cam, coll


def args():
    a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    out = a[a.index('--render') + 1] if '--render' in a else None
    return out, ('--quick' in a), ('--stills' in a), ('--orbit' in a)


def export(coll, name):
    out = A('world_parts/%s.glb' % name)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    bpy.ops.object.select_all(action='DESELECT')
    for o in coll.objects:
        o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', use_selection=True, export_extras=True,
                              export_apply=True, export_yup=True, export_lights=True)
    print('wrote', out, os.path.getsize(out))


def _save_compare(sc, outdir, box):
    img = bpy.data.images.load(os.path.join(outdir, 'front.png'), check_existing=False)
    w, h = img.size
    ren = np.array(img.pixels[:], dtype=np.float32).reshape(h, w, 4)[::-1, :, :3]
    x0, y0, x1, y1 = box
    # (the painting's crop, its sRGB values, beside the render's)
    po = poster()[y0:y1, x0:x1]
    both = np.concatenate([ren[y0:y1, x0:x1], np.ones((y1 - y0, 4, 3)), po], axis=1)
    both = np.repeat(np.repeat(both, 2, 0), 2, 1)
    out = bpy.data.images.new('compare', both.shape[1], both.shape[0])
    out.colorspace_settings.name = 'Non-Color'
    out.pixels[:] = np.concatenate([both[::-1], np.ones(both.shape[:2] + (1,))], axis=2).ravel()
    out.filepath_raw = os.path.join(outdir, 'compare.png')
    out.file_format = 'PNG'
    out.save()


def still(sc, cam_ob, path, res=(960, 540), samples=None):
    sc.camera = cam_ob
    sc.render.resolution_x, sc.render.resolution_y = res
    if samples:
        sc.cycles.samples = samples
    sc.render.image_settings.file_format = 'PNG'
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)


def view_camera(sc, name, loc, target, lens=28):
    oc = bpy.data.objects.new(name, bpy.data.cameras.new(name))
    sc.collection.objects.link(oc)
    oc.data.lens = lens
    oc.data.clip_start = 0.05
    oc.location = loc
    look_at(oc, target)
    return oc


def render_proofs(sc, cam, outdir, box, center, radius, height, views, quick=False, stills_only=False,
                  frames=240, sweep=300.0, start=-150.0, orbit_only=False):
    """front.png (the painting's camera) and compare.png (its crop beside the painting's, x2); the stills of `views`
    ({name: (location, target, lens)}: close.png, back.png, ...); orbit.mp4 (10 s circling `center` over `sweep`
    degrees at `radius`, `height` up). quick: low samples, previews only"""
    os.makedirs(outdir, exist_ok=True)
    s_front, s_still, s_orbit = (16, 16, 0) if quick else (128, 96, 12)
    sc.render.image_settings.file_format = 'PNG'
    if not orbit_only:
        still(sc, cam, os.path.join(outdir, 'front.png'), (W, H), s_front)
        _save_compare(sc, outdir, box)
    for name, (loc, tgt, lens) in ({} if orbit_only else views).items():
        still(sc, view_camera(sc, 'view_' + name, loc, tgt, lens), os.path.join(outdir, name + '.png'),
              (960, 540), s_still)
    if quick or stills_only:
        sc.camera = cam
        return
    oc = view_camera(sc, 'orbit_camera', (0, 0, 0), center, 24)
    tgt = bpy.data.objects.new('orbit_target', None)
    sc.collection.objects.link(tgt)
    tgt.location = center
    con = oc.constraints.new('TRACK_TO')
    con.target, con.track_axis, con.up_axis = tgt, 'TRACK_NEGATIVE_Z', 'UP_Y'
    for i in range(frames):
        t = math.radians(start + sweep * i / (frames - 1))
        # (angle 0: from the street, square to the front; the camera circles round to the back)
        oc.location = (center[0] - radius * math.cos(t), center[1] - radius * math.sin(t), height)
        oc.keyframe_insert('location', frame=i + 1)
    sc.camera = oc
    sc.cycles.samples = s_orbit
    sc.frame_start, sc.frame_end = 1, frames
    sc.render.fps = 24
    sc.render.resolution_x, sc.render.resolution_y = 960, 540
    tmp = os.path.join(outdir, '_frames')
    os.makedirs(tmp, exist_ok=True)
    sc.render.filepath = os.path.join(tmp, 'f_')
    bpy.ops.render.render(animation=True)
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', '24', '-i', os.path.join(tmp, 'f_%04d.png'),
                    '-c:v', 'libx264', '-crf', '23', '-pix_fmt', 'yuv420p', os.path.join(outdir, 'orbit.mp4')],
                   check=True)
    shutil.rmtree(tmp)
    sc.camera = cam
