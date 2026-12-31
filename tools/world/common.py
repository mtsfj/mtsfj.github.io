"""Shared helpers for the street's 3D parts (run inside Blender 5.3).

Every part script (tools/world/<part>.py) imports this module: it builds the painting's camera and its evening light, offers
small modelling helpers (boxes, extruded profiles, text, materials with colours sampled from the painting), exports a
collection as glTF and renders the proofs (front.png, compare.png, orbit.mp4).

Axes. In Blender: x to the right of the eye's line, y the depth down the street (D), z up; the road at z = 0, the sidewalks at
0.15, the eye at (0, 0, 1.41) looking along +y. The glTF exporter turns that into three.js axes (y up, -Z ahead): a point at
depth D lands at z = -D.

The painting's camera (tools/zombie_sol.py, camera B): 1456 x 816, principal point (700, 615), focal 959.5 px, no pitch.
"""
import math
import os
import subprocess
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
POSTER = os.path.join(ROOT, 'assets', 'poster_settled.webp')
W, H = 1456, 816
F_PX, PPX, PPY, EYE = 959.5, 700.0, 615.0, 1.41
XR = 4.62                                    # the right fronts' plane
FONT_DIR = os.path.join(os.path.dirname(bpy.app.binary_path), '%d.%d' % bpy.app.version[:2], 'datafiles', 'fonts')


# ---------------------------------------------------------------- the painting's camera
def screen(x, y, z):
    """Painting pixel (col, row) of a Blender point."""
    return PPX + F_PX * x / y, PPY + F_PX * (EYE - z) / y


def args():
    a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    out = {'render': None, 'preview': None, 'samples': None, 'frames': None, 'orbit_only': False}
    i = 0
    while i < len(a):
        if a[i] == '--render':
            out['render'] = a[i + 1]; i += 2
        elif a[i] == '--orbit-only':
            out['orbit_only'] = True; i += 1
        elif a[i] == '--preview':
            out['preview'] = a[i + 1]; i += 2
        elif a[i] == '--samples':
            out['samples'] = int(a[i + 1]); i += 2
        elif a[i] == '--frames':
            out['frames'] = int(a[i + 1]); i += 2
        else:
            i += 1
    return out


def reset():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    for c in list(bpy.data.collections):
        bpy.data.collections.remove(c)
    for blocks in (bpy.data.meshes, bpy.data.materials, bpy.data.lights, bpy.data.cameras, bpy.data.curves):
        for b in list(blocks):
            blocks.remove(b)


def painting_camera():
    cam = bpy.data.cameras.new('painting')
    cam.sensor_fit = 'HORIZONTAL'
    cam.sensor_width = 36.0
    cam.lens = F_PX / W * 36.0
    cam.shift_x = (W / 2 - PPX) / W            # the principal point left of the frame's middle
    cam.shift_y = (PPY - H / 2) / W            # and below it (the horizon at row 615)
    cam.clip_start, cam.clip_end = 0.1, 500.0
    ob = bpy.data.objects.new('painting_camera', cam)
    bpy.context.scene.collection.objects.link(ob)
    ob.location = (0, 0, EYE)
    ob.rotation_euler = (math.radians(90), 0, 0)
    sc = bpy.context.scene
    sc.camera = ob
    sc.render.resolution_x, sc.render.resolution_y = W, H
    sc.render.resolution_percentage = 100
    return ob


# ---------------------------------------------------------------- the evening
def evening(sun=True, elevation=-1.0, rotation=8.0, strength=1.0):
    """The painting's mood: a physical sky (Blender's multiple-scattering sky, the Nishita model's successor) with the sun
    just under the horizon far down the street (+y): the pink-orange afterglow low ahead, violet overhead; a light pink
    tint over it, the painter's. The shops' own lights carry the rest."""
    sc = bpy.context.scene
    w = bpy.data.worlds.new('evening'); sc.world = w
    w.use_nodes = True
    nt = w.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputWorld')
    bg = nt.nodes.new('ShaderNodeBackground')
    sky = nt.nodes.new('ShaderNodeTexSky')
    sky.sky_type = 'MULTIPLE_SCATTERING'
    sky.sun_elevation = math.radians(elevation)
    sky.sun_rotation = math.radians(rotation)
    sky.air_density = 1.2; sky.aerosol_density = 1.6
    tint = nt.nodes.new('ShaderNodeMix'); tint.data_type = 'RGBA'; tint.blend_type = 'MULTIPLY'
    tint.inputs['Factor'].default_value = 1.0
    tint.inputs['B'].default_value = (1.0, 0.78, 0.92, 1.0)
    nt.links.new(sky.outputs['Color'], tint.inputs['A'])
    nt.links.new(tint.outputs['Result'], bg.inputs['Color'])
    bg.inputs['Strength'].default_value = strength
    nt.links.new(bg.outputs[0], out.inputs[0])


def context_lamp(watts=300.0):
    """The street lamp on the right pole (its head 5.6 m up, 8.89 m down the street, 1.7 m right of the eye's line), as
    light only, for the renders of the parts it lights (pole.py models it and carries the same light in its glb)."""
    l = bpy.data.lights.new('ctx_pole_lamp', 'POINT'); l.energy = watts; l.color = srgb_lin((255, 214, 200))
    l.shadow_soft_size = 0.2
    ob = bpy.data.objects.new('ctx_pole_lamp', l); bpy.context.scene.collection.objects.link(ob)
    ob.location = (1.70, 8.885, 5.55)
    return ob


def context_ground(x0=-4000, x1=4000, y0=-4000, y1=4000, curb=2.80, walk_x=None):
    """The road and the right sidewalk, for the renders only (not exported): wet dark asphalt, a kerb."""
    col = bpy.data.collections.new('context'); bpy.context.scene.collection.children.link(col)
    asphalt = material('ctx_asphalt', (40, 40, 52), rough=0.55, noise=0.3, kind='concrete', gain=1.6)
    walk = material('ctx_walk', (70, 66, 80), rough=0.7, noise=0.2, kind='concrete', gain=1.6)
    box('road', (x0, y0, -0.2), (x1, y1, 0.0), asphalt, col)
    box('right_walk', (curb, -20, 0.0), (40, 120, 0.15), walk, col)
    box('left_walk', (-40, -20, 0.0), (-curb, 120, 0.15), walk, col)
    return col


# ---------------------------------------------------------------- materials
def srgb_lin(c, a=None):
    def f(v):
        v = v / 255.0
        return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4
    t = tuple(f(v) for v in c)
    return t + ((a,) if a is not None else ())


GAIN = 2.6      # sampled painting colours are a dim evening's; the albedo is the sample lifted by this (clamped)


def albedo(c, gain=None):
    g = GAIN if gain is None else gain
    return tuple(min(0.9, v * g) for v in srgb_lin(c))


KINDS = {   # bump strength, bump scale, grime (in creases), streaks (down walls), edge wear
    'paint': (0.04, 60.0, 0.35, 0.15, 0.25), 'plaster': (0.12, 45.0, 0.45, 0.35, 0.15),
    'concrete': (0.18, 30.0, 0.5, 0.3, 0.1), 'metal': (0.02, 80.0, 0.25, 0.1, 0.35),
    'wood': (0.08, 6.0, 0.35, 0.05, 0.2), 'fabric': (0.12, 160.0, 0.2, 0.0, 0.0),
    'tile': (0.1, 4.0, 0.3, 0.0, 0.0), 'roof': (0.15, 20.0, 0.55, 0.2, 0.0), 'plain': (0.0, 1.0, 0.0, 0.0, 0.0),
}


def material(name, rgb, rough=0.6, metal=0.0, noise=0.12, gain=None, scale=4.0, emit=None, emit_strength=0.0,
             transmission=0.0, ior=1.45, alpha=1.0, coat=0.0, spec=0.3, kind='paint', grain_axis='Z', tile=0.3):
    """A procedural PBR material on a Principled BSDF. rgb: the surface's colour sampled from the painting (sRGB 0..255),
    lifted by GAIN into an albedo; noise: its broad variation; kind: its surface (paint, plaster, concrete, metal, wood,
    fabric, tile, roof, plain), which sets its relief (a bump), its grime in the creases (ambient occlusion), its dirt
    streaks down walls and its worn edges (pointiness). The plain colour is kept in mat['base'] for the glTF export."""
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    L = nt.links.new
    p = nt.nodes.get('Principled BSDF')
    base = albedo(rgb, gain) + (1.0,)
    m['base'] = base
    m['rough'] = rough
    p.inputs['Base Color'].default_value = base
    p.inputs['Roughness'].default_value = rough
    p.inputs['Metallic'].default_value = metal
    p.inputs['IOR'].default_value = ior
    if not transmission:
        p.inputs['Specular IOR Level'].default_value = spec
    if coat:
        p.inputs['Coat Weight'].default_value = coat
    if transmission:
        p.inputs['Transmission Weight'].default_value = transmission
    if alpha < 1.0:
        p.inputs['Alpha'].default_value = alpha
    if emit is not None:
        p.inputs['Emission Color'].default_value = srgb_lin(emit, 1.0)
        p.inputs['Emission Strength'].default_value = emit_strength
    m.diffuse_color = base
    if transmission or emit is not None or kind == 'plain':
        return m
    bump_s, bump_scale, grime, streaks, wear = KINDS[kind]
    tc = nt.nodes.new('ShaderNodeTexCoord')
    obj = tc.outputs['Object']
    # broad variation
    nz = nt.nodes.new('ShaderNodeTexNoise')
    nz.inputs['Scale'].default_value = scale; nz.inputs['Detail'].default_value = 6.0
    nz.inputs['Roughness'].default_value = 0.6
    L(obj, nz.inputs['Vector'])
    col = nt.nodes.new('ShaderNodeMix'); col.data_type = 'RGBA'
    col.inputs['A'].default_value = tuple(v * (1 - noise) for v in base[:3]) + (1.0,)
    col.inputs['B'].default_value = tuple(min(1.0, v * (1 + noise * 0.6)) for v in base[:3]) + (1.0,)
    L(nz.outputs['Fac'], col.inputs['Factor'])
    cur = col.outputs['Result']
    relief = None
    if kind == 'wood':
        wv = nt.nodes.new('ShaderNodeTexWave'); wv.wave_type = 'BANDS'
        wv.bands_direction = {'X': 'X', 'Y': 'Y', 'Z': 'Z'}[grain_axis]
        wv.inputs['Scale'].default_value = bump_scale; wv.inputs['Distortion'].default_value = 8.0
        wv.inputs['Detail'].default_value = 3.0
        L(obj, wv.inputs['Vector'])
        g = nt.nodes.new('ShaderNodeMix'); g.data_type = 'RGBA'; g.blend_type = 'MULTIPLY'
        g.inputs['Factor'].default_value = 0.35
        L(cur, g.inputs['A']); L(wv.outputs['Color'], g.inputs['B'])
        cur = g.outputs['Result']; relief = wv.outputs['Fac']
    elif kind == 'tile':
        br = nt.nodes.new('ShaderNodeTexBrick')
        br.inputs['Scale'].default_value = 1.0 / tile
        br.inputs['Mortar Size'].default_value = 0.008; br.offset = 0.0
        br.inputs['Color1'].default_value = (1, 1, 1, 1); br.inputs['Color2'].default_value = (0.9, 0.9, 0.9, 1)
        br.inputs['Mortar'].default_value = (0.45, 0.45, 0.45, 1)
        L(obj, br.inputs['Vector'])
        g = nt.nodes.new('ShaderNodeMix'); g.data_type = 'RGBA'; g.blend_type = 'MULTIPLY'
        g.inputs['Factor'].default_value = 1.0
        L(cur, g.inputs['A']); L(br.outputs['Color'], g.inputs['B'])
        cur = g.outputs['Result']; relief = br.outputs['Fac']
    # streaks down the walls (noise stretched along z)
    if streaks:
        mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (6.0, 6.0, 0.35)
        L(obj, mp.inputs['Vector'])
        sn = nt.nodes.new('ShaderNodeTexNoise'); sn.inputs['Scale'].default_value = 3.0; sn.inputs['Detail'].default_value = 4.0
        L(mp.outputs['Vector'], sn.inputs['Vector'])
        sr = nt.nodes.new('ShaderNodeMapRange'); sr.inputs['From Min'].default_value = 0.5; sr.inputs['From Max'].default_value = 0.75
        sr.inputs['To Max'].default_value = streaks
        L(sn.outputs['Fac'], sr.inputs['Value'])
        d = nt.nodes.new('ShaderNodeMix'); d.data_type = 'RGBA'; d.blend_type = 'MULTIPLY'
        d.inputs['B'].default_value = (0.55, 0.52, 0.5, 1.0)
        L(sr.outputs['Result'], d.inputs['Factor']); L(cur, d.inputs['A'])
        cur = d.outputs['Result']
    # worn, lighter edges
    if wear:
        geo = nt.nodes.new('ShaderNodeNewGeometry')
        wr = nt.nodes.new('ShaderNodeMapRange'); wr.inputs['From Min'].default_value = 0.52; wr.inputs['From Max'].default_value = 0.6
        wr.inputs['To Max'].default_value = wear
        L(geo.outputs['Pointiness'], wr.inputs['Value'])
        e = nt.nodes.new('ShaderNodeMix'); e.data_type = 'RGBA'; e.blend_type = 'SCREEN'
        e.inputs['B'].default_value = (0.35, 0.33, 0.32, 1.0)
        L(wr.outputs['Result'], e.inputs['Factor']); L(cur, e.inputs['A'])
        cur = e.outputs['Result']
    # grime in the creases
    if grime:
        ao = nt.nodes.new('ShaderNodeAmbientOcclusion'); ao.inputs['Distance'].default_value = 0.25; ao.samples = 8
        inv = nt.nodes.new('ShaderNodeMapRange'); inv.inputs['From Min'].default_value = 1.0; inv.inputs['From Max'].default_value = 0.3
        inv.inputs['To Max'].default_value = grime
        L(ao.outputs['AO'], inv.inputs['Value'])
        gm = nt.nodes.new('ShaderNodeMix'); gm.data_type = 'RGBA'; gm.blend_type = 'MULTIPLY'
        gm.inputs['B'].default_value = (0.3, 0.27, 0.25, 1.0)
        L(inv.outputs['Result'], gm.inputs['Factor']); L(cur, gm.inputs['A'])
        cur = gm.outputs['Result']
    L(cur, p.inputs['Base Color'])
    # roughness: varied with the broad noise
    rr = nt.nodes.new('ShaderNodeMapRange')
    rr.inputs['To Min'].default_value = max(0.0, rough - 0.15)
    rr.inputs['To Max'].default_value = min(1.0, rough + 0.15)
    L(nz.outputs['Fac'], rr.inputs['Value'])
    L(rr.outputs['Result'], p.inputs['Roughness'])
    # relief
    if bump_s:
        if relief is None:
            fn = nt.nodes.new('ShaderNodeTexNoise'); fn.inputs['Scale'].default_value = bump_scale
            fn.inputs['Detail'].default_value = 8.0; fn.inputs['Roughness'].default_value = 0.7
            L(obj, fn.inputs['Vector']); relief = fn.outputs['Fac']
        bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = bump_s
        bp.inputs['Distance'].default_value = 0.01
        L(relief, bp.inputs['Height']); L(bp.outputs['Normal'], p.inputs['Normal'])
    return m


def emissive(name, rgb, strength, base=None):
    return material(name, base or rgb, rough=0.4, noise=0.0, emit=rgb, emit_strength=strength)


def glass(name, rgb=(150, 160, 190), rough=0.04, ior=1.5):
    m = material(name, rgb, rough=rough, noise=0.0, transmission=1.0, ior=ior, gain=1.0)
    return m


# ---------------------------------------------------------------- geometry
def link(ob, col):
    col.objects.link(ob)
    return ob


def mesh_object(name, bm, mats, col, smooth=False):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me); bm.free()
    for m in mats:
        me.materials.append(m)
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    ob = bpy.data.objects.new(name, me)
    return link(ob, col)


def bm_box(bm, a, b, mi=0, rot=None, pivot=None):
    """An axis-aligned box from corner a to corner b into bm (optionally rotated by a Matrix about pivot)."""
    (x0, y0, z0), (x1, y1, z1) = a, b
    vs = [Vector(v) for v in ((x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
                              (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1))]
    if rot is not None:
        pv = Vector(pivot)
        vs = [rot @ (v - pv) + pv for v in vs]
    v = [bm.verts.new(p) for p in vs]
    for f in ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
        bm.faces.new([v[i] for i in f]).material_index = mi


BEVEL = 0.015          # every box's edges rounded: up to 1.5 cm, a quarter of its thinnest side, 2 segments


def auto_bevel(dims):
    return max(0.0015, min(BEVEL, 0.25 * min(dims)))


def box(name, a, b, mat, col, bevel=None):
    bm = bmesh.new(); bm_box(bm, a, b)
    ob = mesh_object(name, bm, [mat], col)
    w = auto_bevel([abs(b[i] - a[i]) for i in range(3)]) if bevel is None else bevel
    if w:
        bev(ob, w)
    return ob


def boxes(name, rects, mats, col, bevel=None):
    """Many boxes as one object: rects = [(a, b, material index), ...]"""
    bm = bmesh.new()
    for r in rects:
        bm_box(bm, r[0], r[1], r[2] if len(r) > 2 else 0)
    ob = mesh_object(name, bm, mats, col)
    if rects:
        w = auto_bevel([min(abs(r[1][i] - r[0][i]) for r in rects) for i in range(3)]) if bevel is None else bevel
        if w:
            bev(ob, w)
    return ob


def bev(ob, w, seg=2):
    md = ob.modifiers.new('bevel', 'BEVEL'); md.width = w; md.segments = seg; md.limit_method = 'ANGLE'
    md.use_clamp_overlap = True; md.harden_normals = False
    return md


def cylinder(name, p0, p1, r, mat, col, seg=16, cap=True):
    """A tube/cylinder between two points."""
    p0, p1 = Vector(p0), Vector(p1)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=cap, segments=seg, radius1=r, radius2=r, depth=(p1 - p0).length)
    d = (p1 - p0).normalized()
    rot = d.to_track_quat('Z', 'Y').to_matrix().to_4x4()
    bmesh.ops.transform(bm, matrix=Matrix.Translation((p0 + p1) / 2) @ rot, verts=bm.verts)
    return mesh_object(name, bm, [mat], col, smooth=True)


def sweep(name, profile, path, mat, col, closed_profile=True, seg_smooth=True):
    """A profile (list of 2D points in the plane square to the path, as (u, v) with v = world up-ish) swept along a polyline."""
    bm = bmesh.new()
    rings = []
    n = len(path)
    for i, p in enumerate(path):
        p = Vector(p)
        t = (Vector(path[min(i + 1, n - 1)]) - Vector(path[max(i - 1, 0)])).normalized()
        up = Vector((0, 0, 1)) if abs(t.z) < 0.95 else Vector((1, 0, 0))
        u = t.cross(up).normalized(); v = u.cross(t).normalized()
        rings.append([bm.verts.new(p + u * a + v * b) for a, b in profile])
    m = len(profile)
    for i in range(n - 1):
        for j in range(m if closed_profile else m - 1):
            k = (j + 1) % m
            bm.faces.new([rings[i][j], rings[i][k], rings[i + 1][k], rings[i + 1][j]])
    if closed_profile:
        bm.faces.new(rings[0][::-1]); bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return mesh_object(name, bm, [mat], col, smooth=seg_smooth)


def text(name, body, font_file, size, mat, col, extrude=0.01, loc=(0, 0, 0), rot=(math.radians(90), 0, 0), align='CENTER'):
    """Modelled lettering: a Blender text object extruded, converted to a mesh (so it exports)."""
    cu = bpy.data.curves.new(name, 'FONT')
    cu.body = body
    cu.font = bpy.data.fonts.load(os.path.join(FONT_DIR, font_file), check_existing=True)
    cu.size = size; cu.extrude = extrude; cu.align_x = align; cu.align_y = 'CENTER'
    tmp = bpy.data.objects.new(name + '_tmp', cu)
    col.objects.link(tmp)
    tmp.location = loc; tmp.rotation_euler = rot
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(tmp.evaluated_get(dg))
    ob = bpy.data.objects.new(name, me)
    ob.matrix_world = tmp.matrix_world
    col.objects.link(ob)
    bpy.data.objects.remove(tmp, do_unlink=True)
    me.materials.clear(); me.materials.append(mat)
    return ob


def point_light(name, loc, watts, rgb, col, radius=0.05):
    l = bpy.data.lights.new(name, 'POINT'); l.energy = watts; l.color = srgb_lin(rgb); l.shadow_soft_size = radius
    ob = bpy.data.objects.new(name, l); ob.location = loc
    ob.visible_camera = False; ob.visible_glossy = False         # the lamp's own glass shows it, not a glowing ball
    ob.visible_transmission = False
    return link(ob, col)


def area_light(name, loc, size, watts, rgb, col, rot=(0, 0, 0), size_y=None):
    l = bpy.data.lights.new(name, 'AREA'); l.energy = watts; l.color = srgb_lin(rgb)
    if size_y:
        l.shape = 'RECTANGLE'; l.size = size; l.size_y = size_y
    else:
        l.size = size
    ob = bpy.data.objects.new(name, l); ob.location = loc; ob.rotation_euler = rot
    ob.visible_camera = False; ob.visible_glossy = False; ob.visible_transmission = False
    return link(ob, col)


def rect_minus(rect, cuts):
    """a rectangle (u0, u1, v0, v1) less the rectangles cuts: the pieces left"""
    pieces = [rect]
    for (c0, c1, d0, d1) in cuts:
        nxt = []
        for (p0, p1, q0, q1) in pieces:
            if p1 <= c0 or p0 >= c1 or q1 <= d0 or q0 >= d1:
                nxt.append((p0, p1, q0, q1)); continue
            if p0 < c0: nxt.append((p0, c0, q0, q1))
            if p1 > c1: nxt.append((c1, p1, q0, q1))
            if q1 > d1: nxt.append((max(p0, c0), min(p1, c1), d1, q1))
            if q0 < d0: nxt.append((max(p0, c0), min(p1, c1), q0, d0))
        pieces = nxt
    return [p for p in pieces if p[1] - p[0] > 0.01 and p[3] - p[2] > 0.01]


def wall_rects(axis, t0, t1, rect, cuts):
    """boxes for a wall skin lying along an axis: axis 'x' (the skin spans x, thickness in y from t0 to t1) or 'y'"""
    out = []
    for (p0, p1, q0, q1) in rect_minus(rect, cuts):
        out.append(((p0, t0, q0), (p1, t1, q1)) if axis == 'x' else ((t0, p0, q0), (t1, p1, q1)))
    return out


def apply_modifiers(col):
    bpy.context.view_layer.update()
    for ob in col.all_objects:
        if ob.type == 'MESH' and ob.modifiers:
            bpy.ops.object.select_all(action='DESELECT')
            bpy.context.view_layer.objects.active = ob
            ob.select_set(True)
            for md in list(ob.modifiers):
                bpy.ops.object.modifier_apply(modifier=md.name)


def boolean(target, cutter, op='DIFFERENCE'):
    md = target.modifiers.new('bool', 'BOOLEAN'); md.object = cutter; md.operation = op; md.solver = 'EXACT'
    bpy.context.view_layer.objects.active = target
    bpy.ops.object.select_all(action='DESELECT'); target.select_set(True)
    bpy.ops.object.modifier_apply(modifier=md.name)
    bpy.data.objects.remove(cutter, do_unlink=True)


# ---------------------------------------------------------------- export
def export_glb(col, path):
    """The collection as glTF binary (materials, lights). Procedural nodes do not export: each material's plain colour and
    roughness (mat['base'], mat['rough']) are set on the BSDF for the export, its bump unlinked, then all linked back."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    saved = []
    for m in bpy.data.materials:
        if not m.use_nodes or 'base' not in m:
            continue
        p = m.node_tree.nodes.get('Principled BSDF')
        for inp in ('Base Color', 'Roughness', 'Normal'):
            sk = p.inputs[inp]
            if sk.is_linked:
                lk = sk.links[0]
                saved.append((m, lk.from_socket, sk))
                m.node_tree.links.remove(lk)
                if inp == 'Base Color':
                    sk.default_value = tuple(m['base'])
                elif inp == 'Roughness':
                    sk.default_value = m['rough']
    bpy.ops.object.select_all(action='DESELECT')
    for ob in col.all_objects:
        ob.select_set(True)
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', use_selection=True, export_apply=True,
                              export_lights=True, export_cameras=False, export_yup=True)
    for m, frm, to in saved:
        m.node_tree.links.new(frm, to)


# ---------------------------------------------------------------- renders
EXPOSURE = -1.2        # AgX, an evening exposure: the sky's afterglow, the shops' lights bright but not burnt


def cycles(samples, w, h, exposure=None, fast=False):
    """Cycles on the CPU, denoised. fast: 3 bounces (the orbit's frames: this CPU traces about 1 s a sample at 960 x 540,
    and the rooms behind glass cost most of it), else 6."""
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = samples
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.adaptive_threshold = 0.02
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 3 if fast else 6
    sc.cycles.diffuse_bounces = 2 if fast else 4
    sc.cycles.transmission_bounces = 3 if fast else 6
    sc.cycles.glossy_bounces = 2 if fast else 3
    sc.cycles.caustics_reflective = False
    sc.cycles.caustics_refractive = False
    sc.render.resolution_x, sc.render.resolution_y = w, h
    sc.render.resolution_percentage = 100
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'None'
    sc.view_settings.exposure = EXPOSURE if exposure is None else exposure
    sc.render.image_settings.file_format = 'PNG'
    sc.render.film_transparent = False


def part_box(col):
    """The part's world bounding box (min, max)."""
    lo = Vector((1e9,) * 3); hi = Vector((-1e9,) * 3)
    for ob in col.all_objects:
        if ob.type != 'MESH':
            continue
        for c in ob.bound_box:
            p = ob.matrix_world @ Vector(c)
            lo = Vector(map(min, lo, p)); hi = Vector(map(max, hi, p))
    return lo, hi


def crop_of(col, margin=24):
    lo, hi = part_box(col)
    pts = [screen(x, y, z) for x in (lo.x, hi.x) for y in (max(lo.y, 0.5), max(hi.y, 0.5)) for z in (lo.z, hi.z)]
    xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
    return (max(0, int(min(xs)) - margin), max(0, int(min(ys)) - margin),
            min(W, int(max(xs)) + margin), min(H, int(max(ys)) + margin))


def look_camera(name, loc, target, lens=28.0):
    sc = bpy.context.scene
    ob = bpy.data.objects.get(name)
    if ob is None:
        ob = bpy.data.objects.new(name, bpy.data.cameras.new(name)); sc.collection.objects.link(ob)
    ob.data.lens = lens
    ob.data.clip_start = 0.05
    ob.location = loc
    d = Vector(target) - Vector(loc)
    ob.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    return ob


LOOK_EXPOSURE = 0.9    # the looks round the part (orbit, close-up, back) a little brighter than the painting's view


def still(cam, path, samples, w, h, fast=False):
    sc = bpy.context.scene
    keep = sc.camera
    sc.camera = cam
    cycles(samples, w, h, exposure=EXPOSURE if cam.name == 'painting_camera' else EXPOSURE + LOOK_EXPOSURE, fast=fast)
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    sc.camera = keep


def orbit_point(view, a):
    c = Vector(view['pivot'])
    r = view['radius']
    return (c.x + r * math.cos(a), c.y + r * math.sin(a), c.z + view['height']), c


def compare(out_dir, box_):
    py = ("from PIL import Image\n"
          "a=Image.open(%r).convert('RGB').crop(%r); b=Image.open(%r).convert('RGB').crop(%r)\n"
          "w,h=a.size; s=2\n"
          "im=Image.new('RGB',(2*w*s+8,h*s),(255,255,255))\n"
          "im.paste(a.resize((w*s,h*s),Image.LANCZOS),(0,0)); im.paste(b.resize((w*s,h*s),Image.NEAREST),(w*s+8,0))\n"
          "im.save(%r)\n") % (os.path.join(out_dir, 'front.png'), box_, POSTER, box_, os.path.join(out_dir, 'compare.png'))
    subprocess.run(['python3', '-c', py], check=True)


def preview(col, out_dir, view, crop=None, samples=24):
    """Quick looks for the review: the painting's view and its comparison, four views round the part, the close-up and
    the back, in one contact sheet (sheet.png)."""
    os.makedirs(out_dir, exist_ok=True)
    sc = bpy.context.scene
    still(sc.camera, os.path.join(out_dir, 'front.png'), samples * 2, W, H)
    compare(out_dir, crop or crop_of(col))
    lo, hi = part_box(col)
    eye = Vector((0, 0, EYE))
    c = Vector(view['pivot'])
    a0 = math.atan2(eye.y - c.y, eye.x - c.x)
    names = []
    for i, da in enumerate((0, 90, 180, 270)):
        loc, tgt = orbit_point(view, a0 + math.radians(da + 20))
        cam = look_camera('look_%d' % i, loc, tgt, view.get('lens', 26))
        f = os.path.join(out_dir, 'view_%d.png' % i); still(cam, f, samples, 640, 360, fast=True); names.append(f)
    for key in ('close', 'back'):
        loc, tgt = view[key][:2]
        lens = view[key][2] if len(view[key]) > 2 else 35
        cam = look_camera('look_' + key, loc, tgt, lens)
        f = os.path.join(out_dir, key + '.png'); still(cam, f, samples, 640, 360, fast=True); names.append(f)
    py = ("from PIL import Image\n"
          "fs=%r\nims=[Image.open(f).convert('RGB').resize((640,360)) for f in fs]\n"
          "o=Image.new('RGB',(1280,360*((len(ims)+1)//2)),(0,0,0))\n"
          "[o.paste(im,((i%%2)*640,(i//2)*360)) for i,im in enumerate(ims)]\n"
          "o.save(%r)\n") % (names, os.path.join(out_dir, 'sheet.png'))
    subprocess.run(['python3', '-c', py], check=True)


def render_proofs(col, out_dir, view, crop=None, samples=128, orbit_samples=16, frames=240, sweep_deg=300.0,
                  orbit_only=False):
    """The proofs: front.png (the painting's camera) and compare.png, close.png, back.png (stills, 960 x 540), orbit.mp4
    (10 s at 24 fps, 960 x 540, round the part over 300 degrees from the painting's side)."""
    os.makedirs(out_dir, exist_ok=True)
    sc = bpy.context.scene
    for key in () if orbit_only else ('front', 'close', 'back'):
        if key == 'front':
            still(sc.camera, os.path.join(out_dir, 'front.png'), samples, W, H)
            compare(out_dir, crop or crop_of(col))
            continue
        loc, tgt = view[key][:2]
        lens = view[key][2] if len(view[key]) > 2 else 35
        still(look_camera('look_' + key, loc, tgt, lens), os.path.join(out_dir, key + '.png'), samples, 960, 540)
    eye = Vector((0, 0, EYE))
    c = Vector(view['pivot'])
    a0 = math.atan2(eye.y - c.y, eye.x - c.x)
    cam = look_camera('orbit_camera', (0, 0, 0), (0, 0, 0), view.get('lens', 26))
    sc.render.use_persistent_data = True
    fdir = os.path.join(out_dir, '_frames'); os.makedirs(fdir, exist_ok=True)
    for i in range(frames):
        t = i / max(1, frames - 1)
        a = a0 + math.radians(sweep_deg) * (t - 0.5)
        loc, tgt = orbit_point(view, a)
        look_camera('orbit_camera', loc, tgt, view.get('lens', 26))
        still(cam, os.path.join(fdir, 'f%04d.png' % i), orbit_samples, 960, 540, fast=True)
        print('orbit frame', i, flush=True)
    fps = 24 if frames >= 240 else max(1, round(frames / 10))
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', str(fps), '-i', os.path.join(fdir, 'f%04d.png'),
                    '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '24', '-preset', 'slow',
                    os.path.join(out_dir, 'orbit.mp4')], check=True)
    for f in os.listdir(fdir):
        os.remove(os.path.join(fdir, f))
    os.rmdir(fdir)


def main(build, part, view, crop=None, lamp=False, exposure=None):
    """The standard run: scene, camera, evening, the part, its glb; --preview DIR the review's quick looks; --render DIR
    the proofs."""
    global EXPOSURE
    if exposure is not None:
        EXPOSURE = exposure
    a = args()
    reset()
    painting_camera()
    evening()
    context_ground()
    if lamp:
        context_lamp()
    col = bpy.data.collections.new(part); bpy.context.scene.collection.children.link(col)
    build(col)
    apply_modifiers(col)
    export_glb(col, os.path.join(ROOT, 'assets', 'world_parts', part + '.glb'))
    if a['preview']:
        preview(col, a['preview'], view, crop=crop, samples=a['samples'] or 24)
    if a['render']:
        kw = {}
        if a['frames']:
            kw['frames'] = a['frames']
        if a['samples']:
            kw['samples'] = a['samples']
        kw['orbit_only'] = a['orbit_only']
        render_proofs(col, a['render'], view, crop=crop, **kw)
