"""The whole street in one scene, as the painting's view needs it, so that neighbours shade and mirror each other:
blender -b --factory-startup -P assemble.py   (reads parts/*.blend, writes street.blend)"""
import math
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import PARTS, TOOLS, work  # noqa: E402
sys.path.insert(0, TOOLS)
import bpy  # noqa: E402
import bmesh  # noqa: E402
import kit  # noqa: E402
from mathutils import Vector  # noqa: E402
import ground  # noqa: E402

sc = kit.new_scene()
kit.painting_camera()
kit.evening_light()
for n in PARTS:
    with bpy.data.libraries.load(work('parts', n + '.blend')) as (a, b):
        b.collections = [n]
    sc.collection.children.link(b.collections[0])
bpy.context.view_layer.update()
inside = lambda n: list(bpy.data.collections[n].all_objects)

# ---- what a part shows only when it stands alone, or what another part makes itself; halos (halo.py), steam
OUT = ('tower_ground_', 'tower_right_ground', 'ichiraku_service', 'ichiraku_solo', 'vending_behind', 'wing')       # (wing: the dojo has its own upstairs)
for n in PARTS:
    for o in inside(n):
        ms = [m for m in o.data.materials if m] if o.type == 'MESH' else []
        if '_solo_' in o.name or o.name.startswith(OUT) or o.name in ('arc_farend', 'arc_win4', 'arc_win5') or \
                (o.type == 'MESH' and ('halo' in o.name or ms and all(any(w in m.name for w in ('halo', 'steam', 'glint')) for m in ms))):
            bpy.data.objects.remove(o)
        elif o.name.startswith('screen_casing'):                           # (the big screen's frame and lamp: no screens)
            o.name = 'giant_' + o.name[7:]

# ---- the arcade's own settings for the painted view (its dusk())
L = bpy.data.lights
for k, f in dict(door=.05, room0=.3, room1=.3, up1=.2, room2=.3, room3=.45, cabfill=.5, sign=.2, signup=.22).items():
    L['arc_' + k].energy *= f
for k in range(1, 8):
    L['arc_scr%d' % k].energy = .2


def lamp(name, kind, at, colour, watts, size, aim=None, rot=None, size_y=None, only=None, spread=None, hidden=True):
    d = L.new(name, kind)
    d.energy, d.color = watts, [(int(colour[i:i + 2], 16) / 255) ** 2.2 for i in (1, 3, 5)]
    if kind == 'AREA':
        d.size = size
        if size_y:
            d.shape, d.size_y = 'RECTANGLE', size_y
    else:
        d.shadow_soft_size, d.spot_size, d.spot_blend = size, spread, .2
    o = bpy.data.objects.new(name, d)
    bpy.data.collections['arcade'].objects.link(o)
    o.location = at
    o.rotation_euler = Vector(aim).to_track_quat('Z', 'Y').to_euler() if aim else [math.radians(a) for a in rot]
    o.visible_camera = not hidden
    if only:
        k = bpy.data.collections.new('lit_' + name)
        k.objects.link(bpy.data.objects[only])
        o.light_linking.receiver_collection = k


lamp('arc_cool', 'AREA', (1.6, 9.6, 2.6), '#5f84c8', 5, 1.2, aim=(-3, 2.2, 1))
lamp('arc_low', 'AREA', (4.35, 6.3, 2.64), '#cfe8dc', .6, .06, rot=(0, -30, 0), size_y=1.3)
lamp('arc_rim', 'SPOT', (5.06, 8.03, 6.9), '#ff6a34', 2600, .05, aim=(-.065, 1.0, 2.52), only='arcade_ac', spread=.15)

# ---- cut: the tall building's end wall, which stood in the arcade's doorway, with its rust plates
for o in inside('tower'):
    if o.type != 'MESH':
        continue
    plates = o.name.startswith('tower_patch')
    bm, M = bmesh.new(), o.matrix_world
    bm.from_mesh(o.data)
    gone = []
    for f in bm.faces:
        P = [M @ v.co for v in f.verts]
        lo, hi = [min(p[i] for p in P) for i in range(3)], [max(p[i] for p in P) for i in range(3)]
        if plates and hi[0] >= 5.1 and lo[0] <= 6.1 and hi[1] >= 8.1 and lo[1] <= 8.5 and hi[2] >= 2.0 and lo[2] <= 3.0 or \
                lo[0] > 5.15 and hi[0] < 6.03 and lo[1] > 8.13 and hi[1] < 8.47 and hi[2] < 3.05:
            gone.append(f)
    if gone:
        bmesh.ops.delete(bm, geom=gone, context='FACES')
        bm.to_mesh(o.data)
    bm.free()
# ---- moved: the awning's first post, from 10.80 to 11.03 m: it hid the sweet shop's door post
for o in inside('vending'):
    if o.name.startswith(('vending_roof_dark', 'vending_roof_conc')):
        M, back, dark = o.matrix_world, o.matrix_world.inverted(), 'dark' in o.name
        for v in o.data.vertices:
            p = M @ v.co
            if (-5.50 < p.x < -5.28 and 10.79 < p.y < 10.875 and (p.z < 2.395 or -5.425 < p.x < -5.34)) if dark else \
                    (-5.50 < p.x < -5.28 and 10.75 < p.y < 10.92 and p.z < .3):
                p.y += .23
                v.co = back @ p
# ---- flush faces of Ichiraku's walk: its bed a little behind its kerb
for v in bpy.data.objects['ichiraku_paving'].data.vertices:
    if v.co.x < 2.815 and -.005 < v.co.z < .1385 and (abs(v.co.y - 7.2) < .02 or abs(v.co.y - 11.4) < .02):
        v.co.x += .02

# ---- dark in the painting: the two windows right of the tall building's balcony (their own lamps off; the first looks into the
# balcony's room, which is lit, through its dark pane)
for n in ('bath', 'living3', 'wall'):
    L['tower_l_' + n].energy = 0
for o in inside('tower'):
    if o.type == 'MESH' and o.name.startswith('tower_room_bath'):
        for i, m in enumerate(o.data.materials):
            if m and m.name.startswith('tower_bulb'):
                o.data.materials[i] = bpy.data.materials['tower_ceramic']
for m in bpy.data.materials:
    if m.name.startswith('tower_glass_e'):
        m['kit_pane'] = (.0006, .0018, .004, .68)                          # (two faces to it: 0.9 in all)

# ---- what the baking must know of materials made without the kit: clear panes; stains, which go into the wall's picture;
# what keeps every vertex; and Ichiraku's noren, which the baking lets too much light through
FILM = ('ichi_damp', 'ichi_dark_run', 'ichi_rust_run', 'ichi_soot_run', 'ichi_ring', 'ichi_smoke', 'center_rust', 'center_drip', 'glint', 'halo', 'steam')
for m in bpy.data.materials:
    n, t = m.name, m.node_tree
    p = t and t.nodes.get('Principled BSDF')
    if m.get('kind') == 'glass' or n.split('.')[0] in ('glass', 'smoke', 'pet') or n.startswith(('eh_glass', 'tower_glass', 'b_haze', 'k_lens', 'oba_lens')) or \
            n.startswith('b_') and 'pane' in n or 'jarglass' in n or 'clear_pane' in n:
        m['kit_glass'] = 'clear'
    elif m.get('skip') or any(w in n for w in FILM) or n.startswith('tower') and '_stain' in n or n.startswith('arc_') and p and p.inputs['Alpha'].is_linked:
        m['kit_film'] = True
    if 'crimson' in n and t:
        for q in t.nodes:
            if q.type == 'MIX_SHADER' and not q.inputs[0].is_linked and abs(q.inputs[0].default_value - .45) < .001:
                q.inputs[0].default_value = .33
for o in inside('char_obaachan'):
    for m in o.data.materials:
        m['kit_fine'] = True
ground.build()
bpy.ops.wm.save_as_mainfile(filepath=work('street.blend'), compress=False)
kit.shot(work('street.png'), kit.painting_camera(), None, 1, 10)
print('STREET', {n: len(inside(n)) for n in PARTS})
