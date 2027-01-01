"""One piece of the page one walks in, baked in the assembled street for whoever walks there (walk/points.json, by walk_plan.py):
blender -b --factory-startup -P walk_bake.py -- dojo [512]   (a number: a smaller picture, a quick look; writes walk/NAME.glb)"""
import json
import math
import os
import sys
import time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import EYE, TOOLS, args, work  # noqa: E402
sys.path.insert(0, TOOLS)
import bmesh  # noqa: E402
import bpy  # noqa: E402
import kit  # noqa: E402
from mathutils import Vector  # noqa: E402

# the lamps which stand for the sky's light (its glow on a front, the moon in a room)
SKY = r'afterglow|cool_fill|arc_cool|arc_rim|b_moon|b_night|dojo_dusk|dojo_fill|helper_|oden_l_cool|k_rim|.*(sky|dusk)'
# who is moved about, each in a file of its own, seen from all sides: (the picture's side, triangles at most, samples)
PEOPLE = {'char_obaachan': (1024, 36000, 12), 'char_cat': (512, 16000, 12), 'char_coder': (512, 12000, 12)}
# the rest: (its parts, the picture's side, triangles at most, samples, baked how many times larger)
PIECES = {
    'dojo': (('dojo',), 3072, 160000, 9, 4 / 3),
    'vending': (('vending',), 2048, 120000, 9, 4 / 3),
    'dagashiya': (('dagashiya',), 3072, 220000, 9, 4 / 3),
    'kirua_house': (('kirua_house',), 2048, 110000, 9, 4 / 3),
    'oden': (('oden',), 3072, 210000, 9, 4 / 3),
    'arcade': (('arcade',), 3072, 190000, 9, 4 / 3),
    'ichiraku': (('ichiraku',), 3072, 220000, 9, 4 / 3),
    'tower': (('tower',), 3072, 160000, 9, 4 / 3),
    'building_b': (('building_b',), 3072, 160000, 9, 4 / 3),
    'pole': (('pole', 'bicycle'), 1536, 80000, 9, 4 / 3),
    'center': (('center',), 3072, 160000, 9, 4 / 3),
    'end_houses': (('end_houses',), 3072, 150000, 9, 4 / 3),
}
# too heavy for 16 GB with the whole street round it: what is far from it is left out
WITHOUT = {'dagashiya': ('oden', 'end_houses', 'center', 'building_b', 'bicycle', 'char_cat', 'char_coder'), 'oden': ('dagashiya', 'end_houses', 'ichiraku', 'arcade', 'char_obaachan'),
           **{n: ('dagashiya', 'oden', 'end_houses') for n in ('arcade', 'ichiraku', 'tower', 'building_b')}}


def plain_boards(name):
    """the ramen shop's and the corner's name boards, plain: what was written or hung on them taken off, a flat sign_* before each, on
    which the page lays a picture"""
    def less(ob, out):
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        M = ob.matrix_world
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if out(f, M @ f.calc_center_median())], context='FACES')
        bm.to_mesh(ob.data)
        bm.free()

    def board(sign, P, colour):
        me = bpy.data.meshes.new(sign)
        me.from_pydata(P, [], [tuple(range(len(P)))])
        m = bpy.data.materials.new(sign)
        m['kit_colour'] = kit.display_to_scene(colour)
        me.materials.append(m)
        o = bpy.data.objects.new(sign, me)
        bpy.data.collections[name].objects.link(o)
    gone = []
    if name == 'ichiraku':
        less(bpy.data.objects['ichiraku_sign'], lambda f, c: c.x < 4.3835 and 7.465 < c.y < 10.10 and 3.263 < c.z < 3.715)
        cloth = bpy.data.objects['ichiraku_noren']
        ink = [i for i, m in enumerate(cloth.data.materials) if m and 'ichi_ink' in m.name]
        less(cloth, lambda f, c: f.material_index in ink)
        board('sign_ichiraku', [(4.376, y, z) for y, z in ((10.10, 3.263), (7.465, 3.263), (7.465, 3.715), (10.10, 3.715))], (.20, .13, .13))
        gone = [o for o in bpy.data.objects if o.name.startswith('ichiraku_sign_lamp')]
    if name == 'center':
        gone = [o for o in bpy.data.objects if o.name.startswith(('center_ball', 'center_button', 'center_bracket')) or o.name == 'center_sign']
        ring = [(23.38 + .5 * math.cos(a * math.pi / 24), 4.93 + .5 * math.sin(a * math.pi / 24)) for a in range(48)]
        board('sign_center', [(4.566, y, z) for y, z in ring[::-1]], (.62, .58, .70))
        me = bpy.data.meshes.new('center_plate')                               # (its plate, a hand from the wall)
        k = len(ring)
        out = [(23.38 + (y - 23.38) * 1.05, 4.93 + (z - 4.93) * 1.05) for y, z in ring]
        me.from_pydata([(4.57, y, z) for y, z in out] + [(4.66, y, z) for y, z in out], [], [tuple(range(k))[::-1]] + [(i, (i + 1) % k, k + (i + 1) % k, k + i) for i in range(k)])
        me.materials.append(kit.painted_metal('#2c3050'))
        o = bpy.data.objects.new('center_plate', me)
        bpy.data.collections[name].objects.link(o)
    for o in gone:
        bpy.data.objects.remove(o)


if __name__ == '__main__':
    name, t = args()[0], time.time()
    bpy.ops.wm.open_mainfile(filepath=work('street.blend'))
    for n in WITHOUT.get(name, ()):
        for o in list(bpy.data.collections[n].all_objects):
            bpy.data.objects.remove(o)
    bpy.data.orphans_purge(do_recursive=True)
    kit.painting_camera()
    kit.evening_light()
    if name in PEOPLE:
        size, tris, samples = PEOPLE[name]
        for m in bpy.data.materials:                                       # (their faces keep every vertex)
            if m.name.startswith('oba'):
                m['kit_fine'] = True
        how, parts = {}, (name,)
    else:
        parts, size, tris, samples, over = PIECES[name]
        how = dict(eye=[(0, 0, EYE)] + [tuple(p) for p in json.load(open(work('walk', 'points.json')))], over=over)
        for o in bpy.data.objects:                                         # (they may be elsewhere)
            if o.name in {p.name for n in PEOPLE for p in bpy.data.collections[n].all_objects if p}:
                o.hide_render = True
    plain_boards(name)
    size = int(args()[1]) if len(args()) > 1 else size
    what = [o for p in parts for o in bpy.data.collections[p].all_objects if not o.name.startswith(('ichiraku_paving', 'oden_pavement', 'near_'))]      # (near_*: walk_near.py's)
    if 'eye' in how:                                                       # (whole from all round it as well, and from above)
        V = [o.matrix_world @ Vector(c) for o in what if o.type == 'MESH' for c in o.bound_box]
        lo, hi = [min(v[i] for v in V) for i in range(3)], [max(v[i] for v in V) for i in range(3)]
        mid, rx, ry = [(a + b) / 2 for a, b in zip(lo, hi)], (hi[0] - lo[0]) / 2 + 3.5, (hi[1] - lo[1]) / 2 + 3.5
        how['about'] = [(mid[0] + rx * math.cos(a * math.pi / 6) * k, mid[1] + ry * math.sin(a * math.pi / 6) * k, z)
                        for a in range(12) for z, k in ((1.1, 1.0), (hi[2] + 3, 1.15))] + [(mid[0], mid[1], hi[2] + 9)]
    i = kit.bake_glb(what, work('walk', name + '.glb'), size=size, tris=tris, samples=samples, quality=86, sky=SKY, **how)
    print('BAKED', name, i['bytes'], 'bytes', i['triangles'], 'triangles', round(time.time() - t), 's', i, flush=True)
