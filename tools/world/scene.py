"""The whole street as one real 3D scene (Blender): every part built from its own script, the street, the painting's
camera and the one evening light of the kit; rendered from the painting's eye beside the painting, and flown through.

    blender -b --factory-startup -P tools/world/scene.py -- --branches REMOTE:PREFIX --out DIR
            [--samples 96] [--views-samples 48] [--no-views] [--fly [--fly-samples 24] [--fps 24]] [--only P1,P2]
            [--no-fetch] [--blend FILE [--build-only]] [--render-blend FILE] [--work DIR] [--views NAME,NAME]
(the whole street needs more than this machine's 15 GB to be built and rendered in one go: --blend FILE --build-only builds
it and saves it, --render-blend FILE renders the saved one in a fresh, lighter Blender. --work DIR: the folder the
branches' scripts are read into, reused from run to run (only tools/world, without its proofs); --views: some of VIEWS)

The parts (PARTS), each tools/world/<part>.py with build(collection), on its machine's branch PREFIX<machine> of REMOTE
(the first of its machines whose branch has it: a part moved to a new machine falls back on its old one meanwhile):
fetched each run, the branch's tools/ read with git archive into a temporary folder (never merged, never checked out
here), each part imported from there into its own collection; a part that is missing or fails is skipped and listed.
Then the street (tools/world/street.py, from this checkout), the painting's camera and the evening (tools/world/kit.py,
the shared kit: kit.painting_camera(), kit.evening_light(), once; a part's own suns and skies are dropped, its lamps
kept), the screens, signs and lights plugged with the site's own animations (tools/world/screens.py: attach(seed 0,
24 frames a second, 14 h, the wide working space)), Cycles denoised (kit.quality).

Writes in DIR: painting.png (the painting's camera, 1456 x 816), compare.png (painting.png beside the poster),
view_<name>.png (VIEWS: six places in the street, 960 x 540), views.png (the six together), with --fly fly.mp4 (12 s,
960 x 540: from the painting's eye slowly 10 m up the street, turning a little left, then right; its frames removed once
it is made), and scene.txt (which commit of each machine, which parts were built, skipped, failed).
"""
import importlib.util
import math
import os
import re
import subprocess
import sys
import tempfile
import traceback

import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
import kit  # noqa: E402
import screens  # noqa: E402  (the street's screens, signs and lights: the site's own animations, plugged in)
import street  # noqa: E402

PARTS = {                     # part: the machines (branch PREFIX + machine) it is taken from, the first that has it;
                              # machine@commit: a finished part, frozen at that commit
    'ichiraku': ('ichiraku@0a6b06b',), 'dagashiya': ('dagashiya@c60b6da',), 'kirua_house': ('redhouse@8bd2b89',),
    'center': ('corner@a7df643',), 'cherry': ('trees@0d8742c',), 'trees_left': ('trees@0d8742c',),
    'arcade': ('arcade@357d7d1',), 'tower_right': ('tower@cb30d51',), 'dojo': ('dojo@ea7c89b',),
    'vending': ('dojo@ea7c89b',), 'oden': ('oden@966f591',),
    'end_houses': ('endhouses@e3141f9',), 'building_b': ('pole@fcf776a',), 'pole': ('pole@fcf776a',),
    'bicycle': ('pole@fcf776a',),
    'fuji': ('far@a43d524',), 'far_city': ('far@a43d524',), 'far_sky': ('far@a43d524',),
    'char_obaachan': ('people',), 'char_coder': ('people',), 'char_cat': ('people',),
}
FAR_PARTS = ('fuji', 'far_city', 'far_sky')   # (the far landscape: rendered apart as a plate, never with the street)
MACHINES_ALL = sorted({m for ms in PARTS.values() for m in ms} | {'kit'})   # (and the shared kit, as it is now)


def latest_kit(folders, log):
    """the shared kit as its branch has it now, for every part, the street and the light (one kit, the newest)"""
    global kit
    d = folders.get('kit')
    src = os.path.join(d, 'tools', 'world', 'kit.py') if d else None
    if not src or not os.path.exists(src):
        log.append('  kit: this checkout\'s')
        return
    spec = importlib.util.spec_from_file_location('kit', src)
    mod = importlib.util.module_from_spec(spec)
    sys.modules['kit'] = mod
    spec.loader.exec_module(mod)
    kit = street.kit = mod
    log.append('  kit: its branch\'s, as it is now')


VIEWS = {                     # six places in the street: (eye, the point looked at, lens mm)
    'left_shops': ((-3.55, 9.6, 1.6), (-4.6, 40.0, 2.3), 24),   # (on the left pavement before the drinks machines, toward
                                                                 #  the oden bar and the end houses)
    'right_shops': ((-0.9, 4.5, 1.6), (4.6, 10.5, 2.2), 24),
    'up_street': ((0.0, 13.0, 1.6), (0.0, 46.0, 3.0), 24),
    'looking_back': ((0.3, 27.0, 1.6), (0.0, 0.0, 2.2), 24),
    'right_sidewalk': ((3.7, 2.5, 1.6), (3.3, 22.0, 1.4), 24),
    'oden_corner': ((-1.5, 24.0, 1.6), (-8.0, 30.0, 2.2), 24),
    'from_railing': ((0.0, 53.3, 1.75), (0.0, 0.0, 2.6), 24),
}


def args():
    a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    o = {'branches': None, 'out': None, 'samples': '96', 'views-samples': '48', 'no-views': False, 'fly': False, 'only': None,
         'work': None, 'views': None,
         'build-only': False, 'render-blend': None, 'one-part': None, 'save': None, 'machine-dir': None,
         'kit-dir': None, 'reuse': False, 'far': False, 'plate': False, 'plates': None, 'thin': None, 'views-only': False, 'frames': 1,
         'fly-samples': '24', 'fps': '24', 'no-fetch': False, 'blend': None}
    i = 0
    while i < len(a):
        k = a[i].lstrip('-')
        if k in ('fly', 'no-fetch', 'no-views', 'build-only', 'reuse', 'far', 'plate', 'views-only'):
            o[k] = True
            i += 1
        else:
            o[k] = a[i + 1]
            i += 2
    return o


def git(*cmd):
    return subprocess.run(['git', '-C', ROOT] + list(cmd), capture_output=True)


def fetch(o, tmp, log):
    """{machine: the folder holding its branch's tools/}, and the commits in the log"""
    out = {}
    if not o['branches']:
        log.append('no --branches: the street alone')
        return out
    remote, prefix = o['branches'].split(':', 1)
    for r in MACHINES_ALL:
        machine, _, pin = r.partition('@')
        br = prefix + machine
        if not o['no-fetch']:
            git('fetch', '-q', remote, br)
        rp = git('rev-parse', '--verify', '-q', (pin or '%s/%s' % (remote, br)) + '^{commit}')
        if rp.returncode:
            log.append('%s: no branch' % r)
            continue
        sha = rp.stdout.decode().strip()
        d = os.path.join(tmp, r)
        if os.path.isdir(d):
            subprocess.run(['rm', '-rf', d], check=True)
        os.makedirs(d)
        # (only the scripts: tools/world without its proofs, and the branch's own world_parts)
        subprocess.run('git -C "%s" archive %s tools/world 2>/dev/null | tar -x -C "%s" --exclude="tools/world/proofs*"'
                       % (ROOT, sha, d), shell=True)
        if not os.path.isdir(os.path.join(d, 'tools', 'world')):
            log.append('%s: commit %s, unreadable' % (r, sha[:12]))
            continue
        for sub in ('assets', os.path.join('tools', 'src')):           # (what the scripts read: this checkout's)
            dst = os.path.join(d, sub)
            if not os.path.exists(dst):
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                os.symlink(os.path.join(ROOT, sub), dst)
        for f in os.listdir(os.path.join(ROOT, 'tools')):              # (and the street's own tools they may import)
            src, dst = os.path.join(ROOT, 'tools', f), os.path.join(d, 'tools', f)
            if f.endswith('.py') and not os.path.exists(dst):
                os.symlink(src, dst)
        out[r] = d
        log.append('%s: commit %s' % (r, sha[:12]))
    return out


OWN_KIT = ()                      # (parts built with the kit of their own branch instead of the newest)


def build_parts(scene, folders, log, only=None, work=None, reuse=False, far=False):
    """each part built in a Blender of its own (the whole street no longer fits this machine's memory while its parts
    are being made), saved, then appended here into its own collection"""
    built = []
    blends = os.path.join(work, '_blends')
    os.makedirs(blends, exist_ok=True)
    for name, machines in PARTS.items():
        if only and name not in only or name in FAR_PARTS and not far and not only:
            continue
        r = next((m for m in machines if m in folders and
                  os.path.exists(os.path.join(folders[m], 'tools', 'world', name + '.py'))), None)
        if r is None:
            log.append('  %s: missing (%s)' % (name, ', '.join(machines)))
            continue
        out = os.path.join(blends, name + '.blend')
        if reuse and os.path.exists(out):                    # (kept from the last run: --reuse takes it as it is)
            pass
        elif os.path.exists(out):
            os.remove(out)
        cmd = [bpy.app.binary_path, '-b', '--factory-startup', '-P', os.path.abspath(__file__), '--', '--one-part', name,
               '--machine-dir', folders[r], '--save', out, '--out', blends]
        if 'kit' in folders and name not in OWN_KIT:
            cmd += ['--kit-dir', folders['kit']]
        res = None if os.path.exists(out) else subprocess.run(cmd, capture_output=True, text=True)
        if not os.path.exists(out):
            tail = [ln for ln in ((res.stdout + res.stderr) if res else '').splitlines() if ln.strip()][-3:]
            log.append('  %s (%s): failed: %s' % (name, r, ' / '.join(tail)[-300:]))
            continue
        with bpy.data.libraries.load(out, link=False) as (src, dst):
            dst.collections = [c for c in src.collections if c == name]
        for c in dst.collections:
            scene.collection.children.link(c)
            log.append('  %s (%s): %d objects' % (name, r, len(c.all_objects)))
            built.append(name)
    return built


CALLS = {}                        # (a part's makers other than build(), called in turn)
MORE = {'center': (True,)}        # (and what follows the collection: the corner's own sloping pavers, the ground about
                                  #  10 cm higher at the foot of its walls as painted; the street's are cut there)
CORNER_GROUND = ((3.42, 14.2), (18.3, 27.2))


def adapt(scene, mod, name, log):
    """the part's collection, whatever its maker's way: build(collection) fills the one given (the corner's without its
    pavers: the street's own ground goes there); a maker whose first parameter is not a collection (it has a default, or
    there is none) is called with its defaults, and the collections and objects it put in the scene go under the part's
    collection"""
    import inspect
    makers = [getattr(mod, f) for f in CALLS.get(name, ('build',))]
    takes = [bool(ps) and (ps[0].default is inspect.Parameter.empty or ps[0].name in ('collection', 'coll', 'col'))
             for ps in (list(inspect.signature(f).parameters.values()) for f in makers)]
    if all(takes):
        col = bpy.data.collections.new(name)
        scene.collection.children.link(col)
        for f in makers:
            f(col, *MORE.get(name, ()))
        return col
    before_c = {c.name for c in scene.collection.children}
    before_o = {ob.name for ob in scene.collection.objects}
    for f, t in zip(makers, takes):
        if t:
            raise SystemExit('%s: %s takes a collection, its fellows do not' % (name, f.__name__))
        f()
    new_c = [c for c in scene.collection.children if c.name not in before_c]
    new_o = [ob for ob in scene.collection.objects if ob.name not in before_o]
    own = next((c for c in new_c if c.name == name), None)
    col = own or bpy.data.collections.new(name)
    if own is None:
        scene.collection.children.link(col)
    for c in new_c:
        if c is not col:
            scene.collection.children.unlink(c)
            col.children.link(c)
    for ob in new_o:
        scene.collection.objects.unlink(ob)
        col.objects.link(ob)
    log.append('  %s: %s called with their defaults; %d collections, %d loose objects put under %r' % (
        name, ', '.join(f.__name__ for f in makers), len(new_c), len(new_o), col.name))
    return col


def one_part(o):
    """(in its own Blender) one part built into its collection, its far meshes lightened, saved"""
    log = []
    kit.new_scene()
    if o['kit-dir']:
        latest_kit({'kit': o['kit-dir']}, log)
        kit.new_scene()
    scene = bpy.context.scene
    d, name = o['machine-dir'], o['one-part']
    sys.path[:0] = [os.path.join(d, 'tools', 'world'), os.path.join(d, 'tools')]
    spec = importlib.util.spec_from_file_location('part_' + name, os.path.join(d, 'tools', 'world', name + '.py'))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    col = adapt(scene, mod, name, log)
    snow = [ob.name for ob in col.all_objects if '_snow_' in ob.name]      # (the trees' hidden snow: left out of memory)
    for n in snow:
        drop_tree(n)
    if snow:
        log.append('  %s: %d snow objects left out' % (name, len(snow)))
    lighten(scene, log)
    for ob in list(scene.objects):                  # (anything outside the part's collection: not the part's)
        if ob.name not in col.all_objects:
            bpy.data.objects.remove(ob, do_unlink=True)
    bpy.ops.wm.save_as_mainfile(filepath=o['save'])
    print('\n'.join(['PART LOG'] + log))


HIDE = ('tower_right_ground_', 'tower_ground_', 'arcade_solo_', 'vending_behind', 'redhouse_solo_', 'ichiraku_solo_',
        'ichiraku_paving')   # (the arcade's hall takes the tower's
                                                    #  ground floor; vending's group behind enters the sweet shop
                                                    #  (its objects also named tower_ground_*); the arcade's pieces
                                                    #  that only make sense when it is shown alone)
FOREIGN_LAMPS = ('vending_back', 'vending_back.001', 'dojo_sidelamp')
SHOP_ROOM = (('dagashiya_lamp_lamp', 'dagashiya_second_lamp_lamp', 'dagashiya_back_room_lamp_lamp'), 0.75)   # (the sweet
    # shop's room lamps, in the street: its shelves read brighter and more even than painted, as in its own proof; a
    # quarter down, so the old lady stands out of them)
RED_HOUSE = ('dagashiya', 'kirua_house', 'vending')  # the red house, split: its ground floor, what is above, the
                                                    # tiled canopy and the drinks machines
GROUND_FLOOR = 3.2                                  # (m: where the dagashi-ya ends and Kirua's house begins)
MACHINES = ((-5.25, -3.8), (10.4, 14.3), (-0.1, 2.6))  # (the canopy and the machines' box, X, Y, Z m: vending's)
FAR = ('fuji', 'far_city', 'far_sky', 'cherry', 'street')   # (too big or too far to be compared as boxes)


def drop_tree(n, keep_lamps=True):
    """an object taken away with the meshes that hang from it; its lamps, which light rooms of their own, are re-hung
    where they are in the world (left under a removed parent, a lamp falls to its local place: the street's origin)"""
    ob = bpy.data.objects.get(n)
    if ob is None:
        return
    for c in list(ob.children_recursive)[::-1]:
        if keep_lamps and c.type == 'LIGHT':
            mw = c.matrix_world.copy()
            c.parent = None
            c.matrix_world = mw
        else:
            bpy.data.objects.remove(c, do_unlink=True)
    bpy.data.objects.remove(ob, do_unlink=True)


def shift_faces(ob, box, dy):
    """the pieces of ob wholly inside box ((x0, x1), (y0, y1), (z0, z1), world) moved by dy in depth: its faces inside,
    less those sharing a vertex with a face outside (the end of a longer piece, which stays); returns how many faces
    moved, and how many of their vertices other faces share (0: the pieces move alone)"""
    import numpy as np
    me = ob.data
    v = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', v); v = v.reshape(-1, 3)
    M = np.array(ob.matrix_world); w = v @ M[:3, :3].T + M[:3, 3]
    (x0, x1), (y0, y1), (z0, z1) = box
    inside = (w[:, 0] >= x0) & (w[:, 0] <= x1) & (w[:, 1] >= y0) & (w[:, 1] <= y1) & (w[:, 2] >= z0) & (w[:, 2] <= z1)
    faces = [p for p in me.polygons if inside[list(p.vertices)].all()]
    while True:
        keep = {p.index for p in faces}
        others = {i for p in me.polygons if p.index not in keep for i in p.vertices}
        left = [p for p in faces if not others.intersection(p.vertices)]
        if len(left) == len(faces):
            break
        faces = left
    sel = sorted({i for p in faces for i in p.vertices})
    Minv = np.linalg.inv(M)
    w[sel, 1] += dy
    loc = w[sel] @ Minv[:3, :3].T + Minv[:3, 3]
    for i, c in zip(sel, loc):
        me.vertices[i].co = c
    me.update()
    return len(faces), len(others.intersection(sel))


def cut_islands(ob, box, touch=False):
    """the loose pieces of ob (its stones, its pools, its plates) whose middle lies inside box (x0, x1, y0, y1, world),
    or with touch any of whose corners does, deleted whole; returns how many"""
    import bmesh
    me = ob.data
    nv = len(me.vertices)
    lv = np.empty(len(me.loops), np.int64); me.loops.foreach_get('vertex_index', lv)
    ls = np.empty(len(me.polygons), np.int64); me.polygons.foreach_get('loop_start', ls)
    lt = np.empty(len(me.polygons), np.int64); me.polygons.foreach_get('loop_total', lt)
    lp = np.repeat(np.arange(len(me.polygons)), lt)
    lab = np.arange(nv)
    while True:                                      # (each vertex takes the least label of its faces, until none moves)
        pm = np.full(len(me.polygons), nv)
        np.minimum.at(pm, lp, lab[lv])
        new = lab.copy()
        np.minimum.at(new, lv, pm[lp])
        if (new == lab).all():
            break
        lab = new
    co = np.empty(nv * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
    M = np.array(ob.matrix_world); w = co @ M[:3, :3].T + M[:3, 3]
    ids, inv, cnt = np.unique(lab, return_inverse=True, return_counts=True)
    x0, x1, y0, y1 = box
    if touch:
        hit = (w[:, 0] >= x0) & (w[:, 0] <= x1) & (w[:, 1] >= y0) & (w[:, 1] <= y1)
        gone = np.bincount(inv, hit.astype(float)) > 0
    else:
        cx = np.bincount(inv, w[:, 0]) / cnt
        cy = np.bincount(inv, w[:, 1]) / cnt
        gone = (cx >= x0) & (cx <= x1) & (cy >= y0) & (cy <= y1)
    if not gone.any():
        return 0
    kill = set(np.nonzero(gone[inv])[0].tolist())
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.verts.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[bm.verts[i] for i in kill], context='VERTS')
    bm.to_mesh(me)
    bm.free()
    me.update()
    return int(gone.sum())


def cut_above(ob, z, area):
    """ob cut level at height z (world), and its faces above it whose middle lies in area ((x0, x1), (y0, y1)) deleted;
    returns how many"""
    import bmesh
    from mathutils import Vector
    (x0, x1), (y0, y1) = area
    M = ob.matrix_world
    lo, hi = box_of(ob)
    if hi[2] <= z or hi[0] < x0 or lo[0] > x1 or hi[1] < y0 or lo[1] > y1:
        return 0
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    Mi = M.inverted()
    co = Mi @ Vector((0, 0, z))
    no = (Mi.to_3x3().transposed().inverted() @ Vector((0, 0, 1))).normalized()
    bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], dist=1e-5, plane_co=co, plane_no=no)
    gone = []
    for f in bm.faces:
        c = M @ f.calc_center_median()
        if c.z > z + 1e-4 and x0 <= c.x <= x1 and y0 <= c.y <= y1:
            gone.append(f)
    if gone:
        bmesh.ops.delete(bm, geom=gone, context='FACES')
        if ob.data.users > 1:
            ob.data = ob.data.copy()
        bm.to_mesh(ob.data)
        ob.data.update()
    bm.free()
    return len(gone)


def cut_box(ob, box):
    """ob cut along the six planes of box ((x0, x1), (y0, y1), (z0, z1), world) and what lies inside taken away (a branch
    through a wall ends at the wall); returns how many faces went"""
    import bmesh
    from mathutils import Vector
    (x0, x1), (y0, y1), (z0, z1) = box
    M, Mi = ob.matrix_world, ob.matrix_world.inverted()
    N = Mi.to_3x3().transposed().inverted()
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    for co, no in (((x0, 0, 0), (1, 0, 0)), ((x1, 0, 0), (1, 0, 0)), ((0, y0, 0), (0, 1, 0)), ((0, y1, 0), (0, 1, 0)),
                   ((0, 0, z0), (0, 0, 1)), ((0, 0, z1), (0, 0, 1))):
        bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], dist=1e-5,
                               plane_co=Mi @ Vector(co), plane_no=(N @ Vector(no)).normalized())
    gone = []
    for f in bm.faces:
        c = M @ f.calc_center_median()
        if x0 < c.x < x1 and y0 < c.y < y1 and z0 < c.z < z1:
            gone.append(f)
    if gone:
        bmesh.ops.delete(bm, geom=gone, context='FACES')
        if ob.data.users > 1:
            ob.data = ob.data.copy()
        bm.to_mesh(ob.data)
        ob.data.update()
    bm.free()
    return len(gone)


def cut_faces(ob, box):
    """the faces of ob wholly inside box ((x0, x1), (y0, y1), (z0, z1), world) deleted; returns how many"""
    import bmesh
    (x0, x1), (y0, y1), (z0, z1) = box
    M = ob.matrix_world
    bm = bmesh.new()
    bm.from_mesh(ob.data)

    def inside(v):
        p = M @ v.co
        return x0 - 1e-4 <= p.x <= x1 + 1e-4 and y0 - 1e-4 <= p.y <= y1 + 1e-4 and z0 <= p.z <= z1 + 1e-4
    gone = [f for f in bm.faces if all(inside(v) for v in f.verts)]
    if gone:
        bmesh.ops.delete(bm, geom=gone, context='FACES')
        if ob.data.users > 1:                        # (its own copy: the others sharing the mesh keep theirs)
            ob.data = ob.data.copy()
        bm.to_mesh(ob.data)
        ob.data.update()
    bm.free()
    return len(gone)


def box_of(ob):
    from mathutils import Vector
    pts = [ob.matrix_world @ Vector(c) for c in ob.bound_box]
    lo = [min(p[i] for p in pts) for i in range(3)]
    hi = [max(p[i] for p in pts) for i in range(3)]
    return lo, hi


def inter(a, b):
    (alo, ahi), (blo, bhi) = a, b
    d = [min(ahi[i], bhi[i]) - max(alo[i], blo[i]) for i in range(3)]
    return d[0] * d[1] * d[2] if min(d) > 0 else 0.0


def vol(b):
    lo, hi = b
    return max(1e-6, (hi[0] - lo[0]) * (hi[1] - lo[1]) * (hi[2] - lo[2]))


def fmt(b):
    lo, hi = b
    return 'X %.2f..%.2f Y %.2f..%.2f Z %.2f..%.2f' % (lo[0], hi[0], lo[1], hi[1], lo[2], hi[2])


def neighbours(scene, log):
    """the rules between neighbours: HIDE dropped; the red house's pieces each kept from its owner; every other overlap
    between two parts' objects listed (names and boxes in metres)"""
    part_of = {}                                  # (read before anything is removed: a collection's list is cached)
    for col in scene.collection.children:
        for ob in col.all_objects:
            if ob.type == 'MESH':
                part_of[ob.name] = col.name
    dropped = [ob.name for ob in scene.objects if ob.name.startswith(HIDE)]
    # (the dojo keeps everything nearer than Y 9.3, its red upper floor the painting's left wing: the red house's pieces
    #  lying there, four fifths of their depth or more, are hidden: the left wing's, which reach 9.38 to 9.45, with them)
    def before(n, y=9.3):
        (x0, y0, z0), (x1, y1, z1) = box_of(bpy.data.objects[n])
        return (min(y, y1) - y0) / max(y1 - y0, 1e-6) >= 0.8
    # (the left wing is now the red house's: its wing_* and helper_eave_wing kept whole, and of the dojo, in the wing's
    #  volume (depth 3.90 to 9.10), only its ground floor: what of it lies wholly above 2.9 m there is hidden)
    wing = lambda n: n.startswith('wing_') or n == 'helper_eave_wing'
    dropped += [n for n, p in part_of.items() if p == 'kirua_house' and n not in dropped and before(n) and not wing(n)]

    def dojo_upper(n):
        (x0, y0, z0), (x1, y1, z1) = box_of(bpy.data.objects[n])
        return z0 >= 2.9 and y0 >= 3.5 and y1 <= 9.8
    dropped += [n for n, p in part_of.items() if p == 'dojo' and n not in dropped and dojo_upper(n)]
    # (its walls are merged a material at a time over both floors: cut at 2.95 m, what is above inside the wing's volume
    #  taken away, the ground floor and the near gable kept)
    upper = []
    for n, p in part_of.items():
        if p == 'dojo' and n not in dropped and n in bpy.data.objects and bpy.data.objects[n].type == 'MESH' \
                and not n.startswith(('dojo_pent_', 'dojo_front_post')):   # (its tiled eave over 空手道場 kept whole)
            k = cut_above(bpy.data.objects[n], 2.95, ((-12.6, -4.4), (3.9, 9.8)))
            if k:
                upper.append('%s %d' % (n, k))
    if upper:
        log.append('  the dojo\'s upper floor in the red house\'s wing, cut at 2.95 m: ' + ', '.join(upper))
    # (with them what hangs from them, first: a lamp whose parent is taken away stays at its own local place, the street's
    #  origin: the red house's wing lamps lit the road at the painting's eye so)
    kids = [c.name for n in dropped if n in bpy.data.objects for c in bpy.data.objects[n].children_recursive
            if c.type != 'LIGHT']
    for n in dropped:                                # (their lamps re-hung in the world, where they are)
        if n in bpy.data.objects:
            for c in bpy.data.objects[n].children_recursive:
                if c.type == 'LIGHT':
                    mw = c.matrix_world.copy()
                    c.parent = None
                    c.matrix_world = mw
    # (and the drinks corner's lamps for its group behind, hidden, and the dojo's lamp for a side passage the sweet shop
    #  now fills: they lit the sweet shop's room from inside)
    kids += [n for n in FOREIGN_LAMPS if n in bpy.data.objects]
    dropped = list(dict.fromkeys(kids + dropped))
    for n in dropped:
        if n in bpy.data.objects:
            bpy.data.objects.remove(bpy.data.objects[n], do_unlink=True)
        part_of.pop(n, None)
    # the end houses' terrace (its paving, kerb and wall) finishes the street's end: the street's own plaza, parapet and
    # planting give way to it (never both)
    if any(n.startswith('end_terrace') for n in part_of) or any(ob.name.startswith('end_terrace') for ob in scene.objects):
        for n in ('street_plaza', 'street_parapet', 'street_planting'):
            if n in bpy.data.objects:
                dropped.append(n)
                drop_tree(n)
        log.append("  the end houses' terrace kept, the street's plaza, parapet and planting hidden")
    # the cat between the right house's doors (the free space from Y 46.70 to 47.25): only its eyes should read
    cat = [n for n, p in part_of.items() if p == 'char_cat' and n in bpy.data.objects]
    if cat:
        ys = [box_of(bpy.data.objects[n]) for n in cat]
        y0, y1 = min(b[0][1] for b in ys), max(b[1][1] for b in ys)
        dy = (46.70 + 47.25) / 2 - (y0 + y1) / 2
        for n in cat:
            ob = bpy.data.objects[n]
            if ob.parent is None or ob.parent.name not in cat:
                ob.location.y += dy
        log.append('  char_cat moved %.2f m in depth, into Y 46.70..47.25 (it was %.2f..%.2f)' % (dy, y0, y1))
    # the vending lean-to's first post (dark timber, 7 cm square, at Y 10.80 to 10.87) and its concrete foot hid the right
    # jamb of the sweet shop's door: that post and its foot alone go to Y 11.03 (nothing else of the dojo's is moved)
    moved = []
    for name, box in (('vending_roof_dark', ((-5.43, -5.34), (10.79, 10.88), (0.10, 2.45))),
                      ('vending_roof_conc', ((-5.47, -5.30), (10.75, 10.92), (0.10, 0.25)))):
        ob = bpy.data.objects.get(name)
        if ob is not None:
            moved.append('%s %d faces (%d vertices shared with the rest)' % ((name,) + shift_faces(ob, box, 11.03 - 10.835)))
    if moved:
        log.append('  the lean-to\'s first post and its foot moved to Y 11.03: ' + ', '.join(moved))
    # the corner's own pavers (X 3.42 to 14.2, Y 18.3 to 27.2): the street's stones, water and petals there taken away
    if any(p == 'center' and n.startswith('center_ground') for n, p in part_of.items()):
        (x0, x1), (y0, y1) = CORNER_GROUND
        cut = ['%s %d' % (n, cut_islands(bpy.data.objects[n], (x0, x1, y0, y1)))
               for n in ('street_puddles', 'street_petals', 'street_leaves') if n in bpy.data.objects]
        log.append('  the corner\'s pavers kept (the street\'s sidewalk stops at them, two rows of their size before them), '
                   'the street\'s pieces there cut (islands): ' + ', '.join(cut))
    # the tall building's end wall (X 5.17 to 6.01, depth 8.15 to 8.45, under 3 m) cut the view into the arcade's door
    # (it hid the claw machine): its pieces there hidden, or cut where they go on beyond
    cut = []
    box = ((5.17, 6.01), (8.15, 8.45), (-1.0, 3.0))
    for n, p in list(part_of.items()):
        if p != 'tower_right' or n not in bpy.data.objects:
            continue
        (x0, y0, z0), (x1, y1, z1) = box_of(bpy.data.objects[n])
        if x1 < box[0][0] or x0 > box[0][1] or y1 < box[1][0] or y0 > box[1][1] or z0 > box[2][1]:
            continue
        if x0 >= box[0][0] - 1e-3 and x1 <= box[0][1] + 1e-3 and y0 >= box[1][0] - 1e-3 and y1 <= box[1][1] + 1e-3 and z1 <= box[2][1] + 1e-3:
            drop_tree(n)
            part_of.pop(n, None)
            cut.append(n + ' (hidden)')
        else:
            k = cut_faces(bpy.data.objects[n], box)
            if k:
                cut.append('%s (%d faces)' % (n, k))
    # (and its rust plates, which hung in the arcade's doorway before the neon picture on its wall: every plate touching
    #  X 5.1 to 6.1, depth 8.1 to 8.5, whole)
    for n in [n for n, p in part_of.items() if p == 'tower_right' and n.startswith(('tower_patch', 'tower_rustplate'))]:
        if n in bpy.data.objects:
            k = cut_islands(bpy.data.objects[n], (5.1, 6.1, 8.1, 8.5), touch=True)
            if k:
                cut.append('%s (%d plates)' % (n, k))
    if cut:
        log.append('  the tall building\'s end wall before the arcade\'s door: ' + ', '.join(cut))
    # Ichiraku's own room: the arcade's and the tall building's faces standing inside its walls (X 4.66 to 5.32 for
    # depth 7.83 to 9.25, X 4.66 to 6.28 for depth 9.25 to 10.68, under 3.93 m) cut, faces wholly inside only (a floor
    # of theirs crossing it keeps what lies beyond)
    inside = []
    for box in (((4.66, 5.32), (7.83, 9.25), (-1.0, 3.93)), ((4.66, 6.28), (9.25, 10.68), (-1.0, 3.93))):
        for n, p in list(part_of.items()):
            if p in ('arcade', 'tower_right') and n.startswith(('arcade_', 'tower_')) and n in bpy.data.objects \
                    and bpy.data.objects[n].type == 'MESH':
                k = cut_faces(bpy.data.objects[n], box)
                if k:
                    inside.append('%s %d' % (n, k))
    if inside:
        log.append('  inside Ichiraku\'s walls, cut: ' + ', '.join(inside))
    dim = [ob.name for ob in scene.objects if ob.type == 'LIGHT' and ob.name.split('.')[0] in SHOP_ROOM[0]]
    for d in {bpy.data.objects[n].data for n in dim}:     # (each lamp's data once: some are shared)
        d.energy *= SHOP_ROOM[1]
    if dim:
        log.append('  the sweet shop\'s room lamps at %g: %s' % (SHOP_ROOM[1], ', '.join(sorted(dim))))
    if dropped:
        log.append('  hidden (HIDE): %d objects' % len(dropped))
    obs = [bpy.data.objects[n] for n in sorted(part_of) if part_of[n] not in FAR]
    boxes = {ob.name: box_of(ob) for ob in obs}

    def owner(b):
        (x0, y0, z0), (x1, y1, z1) = b
        c = ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)
        if all(lo <= v <= hi for v, (lo, hi) in zip(c, MACHINES)):
            return 'vending'
        return 'dagashiya' if c[2] < GROUND_FLOOR else 'kirua_house'
    gone = set()
    red = [ob for ob in obs if part_of[ob.name] in RED_HOUSE]
    for i, a in enumerate(red):
        for b in red[i + 1:]:
            pa, pb = part_of[a.name], part_of[b.name]
            if pa == pb or a.name in gone or b.name in gone:
                continue
            v = inter(boxes[a.name], boxes[b.name])
            iou = v / (vol(boxes[a.name]) + vol(boxes[b.name]) - v)
            if iou > 0.4:                                # (the same piece twice: boxes nearly the same)
                for ob, other in ((a, b), (b, a)):
                    if owner(boxes[ob.name]) != part_of[ob.name] and owner(boxes[other.name]) == part_of[other.name]:
                        gone.add(ob.name)
                        log.append('  red house: %s (%s, %s) dropped for %s (%s)' % (
                            ob.name, part_of[ob.name], fmt(boxes[ob.name]), other.name, part_of[other.name]))
                        break
    obs = [ob for ob in obs if ob.name not in gone]
    for n in gone:
        drop_tree(n)
    found = []
    for i, a in enumerate(obs):
        for b in obs[i + 1:]:
            pa, pb = part_of[a.name], part_of[b.name]
            if pa == pb:
                continue
            v = inter(boxes[a.name], boxes[b.name])
            if v > 0.02 and v > 0.2 * min(vol(boxes[a.name]), vol(boxes[b.name])):
                found.append((v, a.name, pa, b.name, pb))
    found.sort(reverse=True)
    pairs = {}
    for v, a, pa, b, pb in found:
        k = tuple(sorted((pa, pb)))
        pairs[k] = pairs.get(k, 0) + 1
    log.append('  overlaps between parts (intersection > 0.02 m3 and > 20 %% of the smaller box): %d; by pair: %s' % (
        len(found), ', '.join('%s/%s %d' % (k[0], k[1], n) for k, n in sorted(pairs.items(), key=lambda kv: -kv[1]))))
    for v, a, pa, b, pb in found[:40]:
        log.append('    %.2f m3: %s (%s, %s) / %s (%s, %s)' % (v, a, pa, fmt(boxes[a]), b, pb, fmt(boxes[b])))


def lighten(scene, log, ratio=0.35, over=3000):
    """the far town's heaviest meshes (hundreds of metres off, a few pixels each) decimated, so it fits this machine's
    memory; Fuji and the far sky are kept whole (decimated, the pagoda's spire came out short and wavy)"""
    names = [ob.name for c in scene.collection.children if c.name in ('far_city',)
             for ob in c.all_objects if ob.type == 'MESH' and len(ob.data.polygons) > over]
    names = list(dict.fromkeys(names))
    mods = []
    for n in names:                                  # (all the modifiers first, one evaluation for them all)
        ob = bpy.data.objects[n]
        md = ob.modifiers.new('lighten', 'DECIMATE')
        md.ratio = ratio
        mods.append((ob, md))
    dg = bpy.context.evaluated_depsgraph_get()
    done = 0
    for ob, md in mods:
        me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
        old = ob.data
        ob.modifiers.remove(md)
        ob.data = me
        if old.users == 0:
            bpy.data.meshes.remove(old)
        done += 1
    if done:
        log.append('  %d far meshes decimated to %d %%' % (done, round(100 * ratio)))


def thin_far(scene, log, margin=0.25, ratios=(('far_city', 0.2),), over=500):
    """the far landscape made light enough to render here (the far city is 42 000 objects and 27 million faces, 170 m to
    1 km off, a few pixels a house): what the painting's camera cannot see (outside its frame widened by margin) removed,
    then every mesh of over `over` faces decimated once (each instance keeps sharing it)"""
    from mathutils import Vector
    W, H = kit.W, kit.H

    def seen(ob):
        for c in ob.bound_box:
            p = ob.matrix_world @ Vector(c)
            if p.y > 1.0:
                u = kit.CX + kit.F * p.x / p.y
                v = kit.CY - kit.F * (p.z - kit.EYE) / p.y
                if -margin * W <= u <= (1 + margin) * W and -margin * H <= v <= (1 + margin) * H:
                    return True
        return False
    gone, faces0, faces1 = 0, 0, 0
    for cname, ratio in ratios:
        col = next((c for c in scene.collection.children if c.name == cname), None)
        if col is None:
            continue
        if cname == 'far_city':
            out = [ob.name for ob in col.all_objects if ob.type == 'MESH' and not seen(ob)]
            for n in out:
                drop_tree(n)
            gone += len(out)
        users = {}
        for ob in col.all_objects:
            if ob.type == 'MESH' and len(ob.data.polygons) > over:
                users.setdefault(ob.data.name, []).append(ob)
        mods = []
        for name, obs in users.items():
            md = obs[0].modifiers.new('thin', 'DECIMATE')
            md.ratio = ratio
            mods.append((obs, md))
        dg = bpy.context.evaluated_depsgraph_get()
        for obs, md in mods:
            old = obs[0].data
            me = bpy.data.meshes.new_from_object(obs[0].evaluated_get(dg))
            faces0 += len(old.polygons) * len(obs)
            faces1 += len(me.polygons) * len(obs)
            obs[0].modifiers.remove(md)
            for ob in obs:
                ob.data = me
            if old.users == 0:
                bpy.data.meshes.remove(old)
    log.append('  far landscape: %d objects out of the frame removed, %d faces decimated to %d' % (gone, faces0, faces1))


def part_light(folders, log):
    """the parts' own touches on the painted view's light (the arcade's dusk(True): its doorway's spill kept low, the
    last red on its big unit's edge, a light linked to the unit alone), before the kit's one evening is set"""
    m = next((k for k in folders if k.split('@')[0] == 'arcade'), None)
    if not m:
        return
    d = folders[m]
    sys.path[:0] = [os.path.join(d, 'tools', 'world'), os.path.join(d, 'tools')]
    try:
        spec = importlib.util.spec_from_file_location('arcade_light', os.path.join(d, 'tools', 'world', 'arcade.py'))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        mod.dusk(True)
        log.append('  arcade: its dusk(True) for the painted view')
    except Exception as e:
        log.append('  arcade: its dusk failed: %s' % ''.join(traceback.format_exception_only(type(e), e)).strip())
    finally:
        del sys.path[:2]


STILLS = ('screen_giant', 'screen_vending_red')   # (for the stills, these hold the poster's own clip and cell)


def poster_stills(scene, folder, log, W=120, H=40):
    """a copy of the screens' table (its pictures linked, not copied) where each screen of STILLS holds, as a still, the
    cell of its picture that the poster shows: each cell of each clip is laid on the screen's quad through the painting's
    camera and compared with the poster there (correlation), both ways round; the module itself is not changed"""
    import json
    src = screens.DIR
    sheets = {}

    def sheet_px(file):                              # (a sheet's pixels, rows from the top, 0..1)
        if file not in sheets:
            im = bpy.data.images.load(os.path.join(src, file), check_existing=False)
            im.colorspace_settings.name = 'Non-Color'
            iw, ih = im.size
            a = np.empty(iw * ih * 4, np.float32)
            im.pixels.foreach_get(a)
            bpy.data.images.remove(im)
            sheets[file] = a.reshape(ih, iw, 4)[::-1, :, :3].copy()
        return sheets[file]

    def shrink(a, W, H):                             # (a cell read at W x H points, each the mean of its 2 x 2 nearest)
        ih, iw = a.shape[:2]
        ys = np.clip(((np.arange(H) + 0.5) * ih / H).astype(int), 0, ih - 2)
        xs = np.clip(((np.arange(W) + 0.5) * iw / W).astype(int), 0, iw - 2)
        return (a[ys][:, xs] + a[ys + 1][:, xs] + a[ys][:, xs + 1] + a[ys + 1][:, xs + 1]) / 4
    S = json.load(open(os.path.join(src, 'screens.json'), encoding='utf-8'))
    poster = kit.poster()
    ph, pw = poster.shape[:2]
    for name in STILLS:
        ob = bpy.data.objects.get(name)
        e = next((e for e in S['screens'] if re.fullmatch(e['match'], name)), None)
        if ob is None or e is None or not e.get('picture'):
            continue
        P = S['pictures'][e['picture']]
        me, M = ob.data, ob.matrix_world
        uv = me.uv_layers.active.data
        pts = [(tuple(uv[li].uv), M @ me.vertices[me.loops[li].vertex_index].co) for li in range(len(me.loops))]
        corner = lambda a, b: min(pts, key=lambda q: (q[0][0] - a) ** 2 + (q[0][1] - b) ** 2)[1]   # (a glass cut in
        #  smaller quads keeps its true corners at the UV's)
        c00, c10, c11, c01 = corner(0, 0), corner(1, 0), corner(1, 1), corner(0, 1)
        a = (c10 - c00).length / max((c01 - c00).length, 1e-6)
        w, h = P['cell']
        p = w / h
        show = (w, h) if e.get('fill') or abs(a / p - 1) <= 0.03 else (w, w / a) if a < p else (h * a, h)
        more = [math.ceil((show[i] - P['cell'][i]) / 2 - 1e-6) for i in (0, 1)]
        sw, sh = w + 2 * more[0], h + 2 * more[1]
        cx, cy = np.meshgrid((np.arange(W) + 0.5) / W * w, (np.arange(H) + 0.5) / H * h)
        cands = []
        for clip, q in P['clips'].items():
            sheet = q.get('sheet', 'main')
            if sheet not in P.get('sheets', {}):
                continue
            sd = P['sheets'][sheet]
            img = sheet_px(sd['file'])
            for k in sorted(set(q['seq'] if 'seq' in q else range(q['first'], q['first'] + q['count']))):
                x0, y0 = (k % sd['cols']) * w, (k // sd['cols']) * h
                B = shrink(img[y0:y0 + h, x0:x0 + w], W, H)
                cands.append((sheet, k, clip, B - B.mean()))
        best = None
        for flip in (False, True):
            u = (more[0] + cx) / sw
            u = 1 - u if flip else u
            v = 1 - (more[1] + cy) / sh
            X = [(1 - u) * (1 - v) * c00[i] + u * (1 - v) * c10[i] + u * v * c11[i] + (1 - u) * v * c01[i] for i in range(3)]
            col = kit.CX + kit.F * X[0] / X[1]
            row = kit.CY - kit.F * (X[2] - kit.EYE) / X[1]
            A = poster[np.clip(row.astype(int), 0, ph - 1), np.clip(col.astype(int), 0, pw - 1)]
            A = A - A.mean()
            for sheet, k, clip, B in cands:
                r = float((A * B).sum() / math.sqrt((A * A).sum() * (B * B).sum() + 1e-12))
                if best is None or r > best[0]:
                    best = (r, sheet, k, clip, flip)
        if best:
            r, sheet, k, clip, flip = best
            P['clips']['poster_still'] = {'sheet': sheet, 'first': k, 'count': 1, 'fps': 1, 'loops': 1}
            P['play'] = {'rule': 'still', 'clip': 'poster_still'}
            log.append('  %s: held on the poster\'s cell, %s %d of %r (correlation %.2f%s)' % (
                name, sheet, k, clip, r, ', read mirrored' if flip else ''))
    os.makedirs(folder, exist_ok=True)
    for f in os.listdir(src):
        if f != 'screens.json' and not os.path.exists(os.path.join(folder, f)):
            os.symlink(os.path.join(os.path.abspath(src), f), os.path.join(folder, f))
    json.dump(S, open(os.path.join(folder, 'screens.json'), 'w', encoding='utf-8'), ensure_ascii=False)
    return folder


HAZE = (0.5, 56.0, 60.0)          # (the mist's strength, where it starts and over how many metres it grows, linear: from
                                  #  behind the end houses, which stay crisp and dark as painted)


LAMPS_OFF = ('tower_l_bath',)      # (the tall building's small window at the upper right of the lit one: dark as painted)
TRANSOM = dict(paper='kit_ichi_paper', board='kit_painted_metal', obj='ichiraku_bay',
               box=((4.640, 4.72), (8.35, 9.76), (2.67, 3.04)), lamp=(4.95, 9.054, 2.86), size=(1.3, 0.28),
               colour=(1.0, 0.38, 0.12), energy=16.0)   # (Ichiraku's transom: real paper lit by a lamp in the room behind;
               # its crop (1157..1226, 437..482) measured (110, 66, 45) against the painting's (110, 62, 41))
PIPES = ('wing_pipe_back', 'pipe_back', 'pipe_far')   # (the red house's pipes: their feet down to the ground under them)


def shoji_paper(col=(0.93, 0.84, 0.70), through=0.86):
    """real paper (the red house's recipe, shoji_paper() in kirua_house.py): no light of its own, it shows the lamp
    behind it; its fibres, a little darker along the frame"""
    c = tuple(col)

    def make(mt, g):
        p, d, tn, has = kit._coords(g)
        fib = g.noise(p, 60, 5, .75, 1.5)
        cloud = g.noise(p, 5.0, 3)
        k = g.m('MULTIPLY', g.step(d, 0.0, .07, .72, 1.0), g.m('ADD', .86, g.m('ADD', g.m('MULTIPLY', fib, .18), g.m('MULTIPLY', cloud, .10))))
        q = g.v('SCALE', c, k)
        sh = g.n('ShaderNodeMixShader', {0: through, 1: g.n('ShaderNodeBsdfDiffuse', {'Color': q}).outputs[0],
                                         2: g.n('ShaderNodeBsdfTranslucent', {'Color': q}).outputs[0]}).outputs[0]
        g.nt.links.new(sh, g.n('ShaderNodeOutputMaterial').inputs[0])
        mt['kit_colour'], mt['kit_rough'], mt['kit_metal'], mt['kit_glass'] = c, .9, 0.0, 'frosted'
    return kit._cached('shoji_paper', (c, through), make)


def street_fixes(scene, log):
    """the last rules: a lamp put out, Ichiraku's transom made of real paper lit from the room behind it (its closed
    board there opened), the red house's pipes brought down to the ground"""
    import bmesh
    from mathutils import Vector
    off = [n for n in LAMPS_OFF if n in bpy.data.objects]
    for n in off:
        bpy.data.objects[n].hide_render = True
    if off:
        log.append('  lamps put out: ' + ', '.join(off))
    t = TRANSOM
    ob = bpy.data.objects.get(t['obj'])
    if ob is not None and any(s_.material and s_.material.name == t['paper'] for s_ in ob.material_slots):
        paper = shoji_paper()
        for s_ in ob.material_slots:
            if s_.material and s_.material.name == t['paper']:
                s_.link = 'OBJECT'
                s_.material = paper
        (x0, x1), (y0, y1), (z0, z1) = t['box']
        idx = [i for i, s_ in enumerate(ob.material_slots) if s_.material and s_.material.name == t['board']]
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        M = ob.matrix_world
        gone = [f for f in bm.faces if f.material_index in idx and
                all(x0 <= q.x <= x1 and y0 <= q.y <= y1 and z0 <= q.z <= z1 for q in (M @ v.co for v in f.verts))]
        if gone:
            bmesh.ops.delete(bm, geom=gone, context='FACES')
            if ob.data.users > 1:
                ob.data = ob.data.copy()
            bm.to_mesh(ob.data)
            ob.data.update()
        bm.free()
        ld = bpy.data.lights.new('ichiraku_transom_lamp', 'AREA')
        ld.shape, ld.size, ld.size_y = 'RECTANGLE', t['size'][0], t['size'][1]
        ld.color, ld.energy = t['colour'], t['energy']
        lamp = bpy.data.objects.new('ichiraku_transom_lamp', ld)
        lamp.location = t['lamp']
        lamp.rotation_euler = Vector((-1, 0, 0)).to_track_quat('-Z', 'Z').to_euler()   # (it shines toward the street)
        next(c for c in scene.collection.children if c.name == 'ichiraku').objects.link(lamp)
        log.append('  Ichiraku\'s transom: real paper, the board behind it opened (%d faces), a lamp of %g W behind it'
                   % (len(gone), t['energy']))
    # the rhododendron's branches that reach into the red house's far end (its walls at X -5.35 and depth 13.73): their
    # faces inside the house cut (its trunk, at X -6.45, depth 14.50, is clear of every building)
    inside = ((-11.0, -5.31), (9.3, 13.77), (2.40, 7.2))
    k = cut_box(bpy.data.objects['rhodo_wood'], inside) if 'rhodo_wood' in bpy.data.objects else 0
    if k:
        log.append('  the rhododendron\'s branches inside the red house cut: %d faces' % k)
    fixed = []
    for n in PIPES:
        ob = bpy.data.objects.get(n)
        if ob is None or ob.type != 'MESH':
            continue
        M = ob.matrix_world
        ws = [M @ v.co for v in ob.data.vertices]
        zmin = min(w.z for w in ws)
        feet = [i for i, w in enumerate(ws) if w.z < zmin + 0.015]
        cx = sum(ws[i].x for i in feet) / len(feet)
        cy = sum(ws[i].y for i in feet) / len(feet)
        hide = ob.hide_viewport
        ob.hide_viewport = True                      # (the ray must not meet the pipe itself)
        bpy.context.view_layer.update()
        hit, loc, *_ = scene.ray_cast(bpy.context.evaluated_depsgraph_get(), Vector((cx, cy, zmin + 0.001)), Vector((0, 0, -1)))
        ob.hide_viewport = hide
        if not hit or zmin - loc.z < 0.005:
            continue
        Mi = M.inverted()
        for i in feet:
            w = ws[i].copy()
            w.z = loc.z - 0.01
            ob.data.vertices[i].co = Mi @ w
        ob.data.update()
        fixed.append('%s %.2f m' % (n, zmin - loc.z + 0.01))
    if fixed:
        log.append('  the red house\'s pipes brought down to the ground: ' + ', '.join(fixed))


def one_light(scene, log):
    """the kit's evening, once: the parts' own suns dropped (their lamps kept)"""
    suns = [ob for ob in scene.objects if ob.type == 'LIGHT' and ob.data.type == 'SUN']
    for ob in suns:
        bpy.data.objects.remove(ob, do_unlink=True)
    if suns:
        log.append('  (%d sun(s) of the parts dropped)' % len(suns))
    # (with the kit's own evening haze, a compositor mist: beyond the end houses, as painted; the sky and the far plate,
    #  beyond the mist, are left as they are)
    kit.evening_light(haze=HAZE[0])
    scene.world.mist_settings.start, scene.world.mist_settings.depth = HAZE[1], HAZE[2]
    street.light_links(scene)


def fly(o, out):
    """12 s: from the painting's eye (its own framing) slowly 10 m up the street, looking a little left, then right"""
    fps = int(o['fps'])
    n = 12 * fps
    frames = os.path.join(out, 'fly_frames')
    os.makedirs(frames, exist_ok=True)
    for k in range(n):
        t = k / (n - 1)
        s = t * t * (3 - 2 * t)
        yaw = math.radians(14.0 * math.sin(2 * math.pi * t) * min(1.0, t / 0.15))          # (left first, then right)
        eye = (0.0, 10.0 * s, kit.EYE + 0.25 * math.sin(math.pi * t))
        dip = math.tan(math.radians(4 * min(1.0, t / 0.25)))
        look = (eye[0] - 20 * math.sin(yaw), eye[1] + 20 * math.cos(yaw), eye[2] - 20 * dip)
        cam = kit.view_camera(eye, look, 23.7, name='fly_camera')
        kit.shot(os.path.join(frames, 'f_%04d.png' % k), cam, (960, 540), samples=int(o['fly-samples']))
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', str(fps), '-i', os.path.join(frames, 'f_%04d.png'),
                    '-movflags', 'faststart', '-pix_fmt', 'yuv420p', '-c:v', 'libx264', '-crf', '18',
                    os.path.join(out, 'fly.mp4')], check=True)
    for f in os.listdir(frames):
        os.remove(os.path.join(frames, f))
    os.rmdir(frames)


def views(o, out, scene=None, pre=''):
    shots = []
    names = o['views'].split(',') if o['views'] else list(VIEWS)
    for name, (eye, target, lens) in ((n, VIEWS[n]) for n in names):
        p = os.path.join(out, '%sview_%s.png' % (pre, name))
        shot(o, scene, p, kit.view_camera(eye, target, lens, name='view_' + name), (1280, 720), int(o['views-samples']))
        shots.append(kit.read_png(p))
    if len(shots) == 6 and not pre:
        rows = [np.concatenate(shots[i:i + 3], 1) for i in (0, 3)]
        kit.write_png(os.path.join(out, 'views.png'), np.concatenate(rows, 0))


def read_rgba(path):
    """a PNG's pixels as stored (sRGB, 0..1), rows from the top; a 16-bit one, which Blender reads as linear light,
    brought back to sRGB"""
    img = bpy.data.images.load(os.path.abspath(path), check_existing=False)
    w, h = img.size
    a = np.empty(w * h * 4, np.float32)
    img.pixels.foreach_get(a)
    linear = img.is_float
    bpy.data.images.remove(img)
    a = a.reshape(h, w, 4)[::-1].copy()
    if linear:
        c = np.clip(a[..., :3], 0, 1)
        a[..., :3] = np.where(c <= 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055)
    return a


def over_plate(path, plate):
    """the street's render (its film transparent where the sky is) laid over the far landscape's plate"""
    if not plate or not os.path.exists(plate):
        return
    a, b = read_rgba(path), read_rgba(plate)
    if a.shape[:2] != b.shape[:2]:
        return
    k = a[..., 3:4]
    kit.write_png(path, a[..., :3] * k + b[..., :3] * (1 - k))


def shot(o, scene, path, cam=None, size=None, samples=None):
    kit.shot(path, cam, size, samples=samples)
    if o['plate']:                                   # (the plate in scene-linear light too: the street's reflections)
        st = scene.render.image_settings
        st.file_format, st.color_depth, st.exr_codec = 'OPEN_EXR', '16', 'ZIP'
        bpy.data.images['Render Result'].save_render(filepath=os.path.splitext(path)[0] + '.exr', scene=scene)
        st.file_format, st.color_depth = 'PNG', '8'   # (else the next plates come out 16-bit, read back as linear light)
    elif o['plates']:
        over_plate(path, os.path.join(o['plates'], 'plate_' + os.path.basename(path)))


CLOUD_TONE = ((0.83, 0.93, 0.92), (0.88, 0.96, 0.93))   # (Fuji's clouds, scene-linear, their lower third and their upper
    # third: in Rec.709, on the same pixels, the plate's were (127, 80, 108) and (151, 88, 112) against the poster's (115,
    # 77, 103) and (142, 86, 108); the kit's own bake of them (the trial page's ciel.webp) reads as the plate)
TOWN = dict(lights=0.12, haze=0.6, near=40.0, far=600.0, colour=(80, 60, 88))   # (the far town: its windows dimmer, a
    # pale mauve haze over it growing from 40 to 600 m, of the colour the painting's town takes in the distance)
SKY_OFF = (0.82, 0.5, 0.15)       # (off the painting's axis: from cos 0.82 to 0.5 of the heading the sky becomes the painted
                                  #  one by elevation alone, darker by up to 0.15 behind)


def node(nt, kind, **kw):
    n = nt.nodes.new(kind)
    for k, v in kw.items():
        setattr(n, k, v)
    return n


def before_output(m, make):
    """the material's surface shader s replaced by make(nt, s) (a new shader socket)"""
    nt = m.node_tree
    out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL' and n.is_active_output)
    src = out.inputs['Surface'].links[0].from_socket
    nt.links.new(make(nt, src), out.inputs['Surface'])


def cloud_tone(k=CLOUD_TONE, names=('fuji_cloud',)):
    """Fuji's clouds corrected in their own materials, their lower and upper parts apart (each emission and diffuse colour
    times a factor going from k[0] at the foot of each cloud to k[1] at its top)"""
    done = 0
    for name in names:
        m = bpy.data.materials.get(name)
        if m is None or not m.use_nodes:
            continue
        nt = m.node_tree
        tc = node(nt, 'ShaderNodeTexCoord')
        sep = node(nt, 'ShaderNodeSeparateXYZ')
        nt.links.new(tc.outputs['Generated'], sep.inputs[0])
        mix = node(nt, 'ShaderNodeMix', data_type='RGBA')
        mix.inputs['A'].default_value = tuple(k[0]) + (1,)
        mix.inputs['B'].default_value = tuple(k[1]) + (1,)
        nt.links.new(sep.outputs['Z'], mix.inputs['Factor'])
        for n in list(nt.nodes):
            if n.type not in ('EMISSION', 'BSDF_DIFFUSE'):
                continue
            c = n.inputs['Color']
            mul = node(nt, 'ShaderNodeVectorMath', operation='MULTIPLY')
            if c.is_linked:
                nt.links.new(c.links[0].from_socket, mul.inputs[0])
            else:
                mul.inputs[0].default_value = tuple(c.default_value)[:3]
            nt.links.new(mix.outputs['Result'], mul.inputs[1])
            nt.links.new(mul.outputs['Vector'], c)
            done += 1
    return done


def town_tone(t=TOWN):
    """the far town as painted: its lit windows dimmer, and over it a pale mauve haze growing with the distance (in its
    own materials, for the plate)"""
    haze = tuple(kit.display_to_scene(np.array(t['colour']) / 255.0))
    for name in ('town_lit', 'town_halo'):
        m = bpy.data.materials.get(name)
        if m is not None:
            for n in m.node_tree.nodes:
                if n.type == 'EMISSION':
                    n.inputs['Strength'].default_value *= t['lights']

    def veil(nt, src):
        cam = node(nt, 'ShaderNodeCameraData')
        f = node(nt, 'ShaderNodeMapRange', clamp=True)
        nt.links.new(cam.outputs['View Distance'], f.inputs['Value'])
        f.inputs['From Min'].default_value, f.inputs['From Max'].default_value = t['near'], t['far']
        f.inputs['To Min'].default_value, f.inputs['To Max'].default_value = 0.0, t['haze']
        em = node(nt, 'ShaderNodeEmission')
        em.inputs['Color'].default_value = haze + (1,)
        mx = node(nt, 'ShaderNodeMixShader')
        nt.links.new(f.outputs['Result'], mx.inputs['Fac'])
        nt.links.new(src, mx.inputs[1])
        nt.links.new(em.outputs['Emission'], mx.inputs[2])
        return mx.outputs['Shader']
    for name in ('town_wall', 'town_tile', 'town_lit', 'town_ground', 'town_halo'):
        m = bpy.data.materials.get(name)
        if m is not None:
            before_output(m, veil)


def sky_off_axis(k=SKY_OFF, name='dusk_sky'):
    """the far sky seen off the painting's axis: there its dome shows the painted sky by elevation alone (the kit's rows
    read on the poster's open sky, put through AgX backwards, with its haze at the horizon), a little darker behind; on
    the painting's axis the dome stays as it is"""
    m = bpy.data.materials.get(name)
    if m is None:
        return
    st = kit._sky_stops()
    top, low = np.array(st[-1][1]), np.array(st[0][1])
    hz = np.array(kit.display_to_scene((0.37, 0.25, 0.37)))
    stops = [(0.0, hz), (0.07, low * 0.14 + hz * 0.82), (0.14, low * 0.45 + hz * 0.45), (0.20, low * 0.84 + hz * 0.12)] + \
        [(a, np.array(c)) for a, c in st] + [(0.72, top * (0.72, 0.72, 0.9)), (1.0, top * (0.45, 0.5, 0.75))]

    def painted(nt, src):
        geo = node(nt, 'ShaderNodeNewGeometry')
        nrm = node(nt, 'ShaderNodeVectorMath', operation='NORMALIZE')
        nt.links.new(geo.outputs['Position'], nrm.inputs[0])
        sep = node(nt, 'ShaderNodeSeparateXYZ')
        nt.links.new(nrm.outputs['Vector'], sep.inputs[0])
        ramp = node(nt, 'ShaderNodeValToRGB')
        cr = ramp.color_ramp
        cr.interpolation = 'LINEAR'
        while len(cr.elements) > 1:
            cr.elements.remove(cr.elements[-1])
        cr.elements[0].position, cr.elements[0].color = 0.0, tuple(stops[0][1]) + (1,)
        for a, c in stops[1:]:
            e = cr.elements.new(float(min(max(a, 0.0), 1.0)))
            e.color = tuple(float(v) for v in c) + (1,)
        nt.links.new(sep.outputs['Z'], ramp.inputs['Fac'])
        # the heading: cos of the angle to the painting's axis, on the level
        hyp = node(nt, 'ShaderNodeVectorMath', operation='LENGTH')
        flat = node(nt, 'ShaderNodeCombineXYZ')
        nt.links.new(sep.outputs['X'], flat.inputs['X'])
        nt.links.new(sep.outputs['Y'], flat.inputs['Y'])
        nt.links.new(flat.outputs['Vector'], hyp.inputs[0])
        cos = node(nt, 'ShaderNodeMath', operation='DIVIDE')
        nt.links.new(sep.outputs['Y'], cos.inputs[0])
        mx_ = node(nt, 'ShaderNodeMath', operation='MAXIMUM')
        nt.links.new(hyp.outputs['Value'], mx_.inputs[0])
        mx_.inputs[1].default_value = 1e-4
        nt.links.new(mx_.outputs['Value'], cos.inputs[1])
        off = node(nt, 'ShaderNodeMapRange', clamp=True)
        nt.links.new(cos.outputs['Value'], off.inputs['Value'])
        off.inputs['From Min'].default_value, off.inputs['From Max'].default_value = k[0], k[1]
        dark = node(nt, 'ShaderNodeMapRange', clamp=True)
        nt.links.new(cos.outputs['Value'], dark.inputs['Value'])
        dark.inputs['From Min'].default_value, dark.inputs['From Max'].default_value = 1.0, -1.0
        dark.inputs['To Min'].default_value, dark.inputs['To Max'].default_value = 1.0, 1.0 - k[2]
        em = node(nt, 'ShaderNodeEmission')
        nt.links.new(ramp.outputs['Color'], em.inputs['Color'])
        nt.links.new(dark.outputs['Result'], em.inputs['Strength'])
        mx = node(nt, 'ShaderNodeMixShader')
        nt.links.new(off.outputs['Result'], mx.inputs['Fac'])
        nt.links.new(src, mx.inputs[1])
        nt.links.new(em.outputs['Emission'], mx.inputs[2])
        return mx.outputs['Shader']
    before_output(m, painted)


def bounces(n):
    """the kit's quality with more transparent bounces (the far sky's haze and mist lie in many veils: too few and
    they go black)"""
    q = kit.quality

    def quality(*a, **k):
        q(*a, **k)
        bpy.context.scene.cycles.transparent_max_bounces = n
    kit.quality = quality


def far_reflection(scene, exr, D=2000.0):
    """what the wet street mirrors of the far landscape, which is not in its render: the far plate (our own render of
    Fuji, the far sky and the city, in scene-linear light) on a screen 2 km off that fills the painting camera's frame,
    seen by the glossy and transmitted rays only (never by the camera, never lighting, never shading)"""
    if not os.path.exists(exr):
        return None
    W, H, F, CX, CY, EYE = kit.W, kit.H, kit.F, kit.CX, kit.CY, kit.EYE
    xs = ((0 - CX) * D / F, (W - CX) * D / F)
    zs = (EYE + (CY - H) * D / F, EYE + CY * D / F)
    me = bpy.data.meshes.new('far_reflection')
    me.from_pydata([(xs[0], D, zs[0]), (xs[1], D, zs[0]), (xs[1], D, zs[1]), (xs[0], D, zs[1])], [], [(0, 1, 2, 3)])
    uv = me.uv_layers.new(name='UVMap')
    for i, c in enumerate(((0, 0), (1, 0), (1, 1), (0, 1))):
        uv.data[i].uv = c
    m = bpy.data.materials.new('far_reflection')
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    tex = nt.nodes.new('ShaderNodeTexImage')
    tex.image = bpy.data.images.load(os.path.abspath(exr))
    tex.extension = 'EXTEND'
    # (as the kit's evening world does for its own sky in a glossy ray: most of its coral taken toward a cool grey of the
    #  same brightness, mix 0.74, and its strength 1.35 - 1.08: mirrored, the far landscape keeps its shapes and lights,
    #  dimmer, and the painted road stays dark)
    dot = nt.nodes.new('ShaderNodeVectorMath')
    dot.operation = 'DOT_PRODUCT'
    dot.inputs[1].default_value = (0.33, 0.45, 0.22)
    nt.links.new(tex.outputs['Color'], dot.inputs[0])
    cool = nt.nodes.new('ShaderNodeVectorMath')
    cool.operation = 'SCALE'
    cool.inputs[0].default_value = (0.62, 0.66, 1.22)
    nt.links.new(dot.outputs['Value'], cool.inputs['Scale'])
    mix = nt.nodes.new('ShaderNodeMix')
    mix.data_type = 'RGBA'
    mix.inputs['Factor'].default_value = 0.74
    nt.links.new(tex.outputs['Color'], mix.inputs['A'])
    nt.links.new(cool.outputs['Vector'], mix.inputs['B'])
    em = nt.nodes.new('ShaderNodeEmission')
    em.inputs['Strength'].default_value = 1.35 - 1.08
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    nt.links.new(mix.outputs['Result'], em.inputs['Color'])
    nt.links.new(em.outputs['Emission'], out.inputs['Surface'])
    me.materials.append(m)
    ob = bpy.data.objects.new('far_reflection', me)
    scene.collection.objects.link(ob)
    ob.visible_camera = ob.visible_diffuse = ob.visible_shadow = ob.visible_volume_scatter = False
    ob.visible_glossy = ob.visible_transmission = True
    return ob


def render(o, out, scene):
    """the stills (and the flight if asked), lighter on memory: no persistent data, subdivisions simplified.
    --plate: the far landscape alone (the plates); else the street without it, over the plates of --plates DIR if any"""
    scene.render.use_simplify = True
    scene.render.simplify_subdivision_render = 2
    for c in scene.collection.children:
        far = c.name in FAR_PARTS
        c.hide_render = (not far) if o['plate'] else (far and not o['far'])
    bounces(96 if o['plate'] else 24)
    if o['plate']:
        cloud_tone()
        town_tone()
        sky_off_axis()
    if o['plates'] and not o['plate']:
        scene.render.film_transparent = True
        scene.render.image_settings.color_mode = 'RGBA'
        far_reflection(scene, os.path.join(o['plates'], 'plate_painting.exr'))
    pre = 'plate_' if o['plate'] else ''
    kit.painting_camera()
    if not o['views-only']:
        shot(o, scene, os.path.join(out, pre + 'painting.png'), samples=int(o['samples']))
    if not o['plate'] and not o['views-only']:
        a, b = kit.read_png(os.path.join(out, 'painting.png')), kit.poster()
        kit.write_png(os.path.join(out, 'compare.png'), np.concatenate([a, np.ones((a.shape[0], 6, 3), np.float32), b], 1))
    if not o['no-views']:
        views(o, out, scene, pre)
    if o['fly']:
        fly(o, out)


def main():
    o = args()
    out = o['out']
    if not out:
        raise SystemExit('--out DIR: where the renders go (not in the checkout)')
    os.makedirs(out, exist_ok=True)
    log = []
    if o['one-part']:
        one_part(o)
        return
    if o['thin']:                                     # (--thin IN.blend --blend OUT.blend: the far city made light)
        bpy.ops.wm.open_mainfile(filepath=o['thin'])
        thin_far(bpy.context.scene, log)
        bpy.ops.wm.save_as_mainfile(filepath=o['blend'])
        print('\n'.join(log))
        return
    if o['render-blend']:
        bpy.ops.wm.open_mainfile(filepath=o['render-blend'])
        render(o, out, bpy.context.scene)
        return
    scene = kit.new_scene()
    tmp = o['work'] or tempfile.mkdtemp(prefix='scene_parts_')
    os.makedirs(tmp, exist_ok=True)
    folders = fetch(o, tmp, log)
    latest_kit(folders, log)
    built = build_parts(scene, folders, log, o['only'].split(',') if o['only'] else None, tmp, o['reuse'], o['far'])
    col = bpy.data.collections.new('street')
    scene.collection.children.link(col)
    if 'center' in MORE and any(c.name == 'center' for c in scene.collection.children):
        street.CORNER = CORNER_GROUND
    street.build(col)
    log.append('  street: %d objects (this checkout)' % len(col.all_objects))
    neighbours(scene, log)
    street_fixes(scene, log)
    part_light(folders, log)
    one_light(scene, log)
    kit.painting_camera()
    scene.render.fps, scene.frame_start = 24, 1
    scene.frame_end = 12 * 24 if o['fly'] else int(o['frames'])   # (--frames N: the screens' animations laid over N frames)
    lighten(scene, log)
    keep_dir = screens.DIR
    try:
        screens.DIR = poster_stills(scene, os.path.join(out, '_screens'), log)
        # (the file's working space left at Rec.709, where every part was made and proved: moved to Rec.2020 (wide) the
        #  warm lamps' rooms came out a seventh more saturated than their own proofs, the far clouds' undersides teal)
        r = screens.attach(scene, seed=0, fps=24, hour=14, wide=False)
    except Exception as e:                              # (the street stands without its screens' animations)
        r = {}
        log.append('  screens: failed: %s' % ''.join(traceback.format_exception_only(type(e), e)).strip())
    screens.DIR = keep_dir
    for k in ('plugged', 'missing', 'unknown', 'unmatched', 'notes'):
        if k in r:
            v = r[k]
            log.append('  screens, %s: %s' % (k, ', '.join(sorted(v)) if isinstance(v, (dict, list, set, tuple)) and v
                                              else (v or '-')))
    if o['blend']:
        bpy.ops.wm.save_as_mainfile(filepath=o['blend'])
    if not o['build-only']:
        render(o, out, scene)
    log.insert(0, 'parts built: %s' % (', '.join(built) or 'none'))
    with open(os.path.join(out, 'scene.txt'), 'w') as f:
        f.write('\n'.join(log) + '\n')
    print('\n'.join(log))


main()
