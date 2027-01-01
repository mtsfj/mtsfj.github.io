"""A tree one can walk round: its wood baked, and its leaves, gathered in clumps, on small cut-out cards turned every way, each clump
with the colour the tree has there, read on five views all round it:
blender -b --factory-startup -P walk_trees.py -- cherry|dojo|machines      (writes walk/tree_NAME.glb, walk/tree_NAME_wood.glb)"""
import json
import math
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import EYE, OTHERS, TOOLS, args, source, webp, work, write_glb  # noqa: E402
from trees import bleed, depth_material, picture  # noqa: E402
import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Vector  # noqa: E402

# a clump's width (m), cards to each, a card's width in clumps, px of a card's picture, the wood's picture and triangles
TREES = {'cherry': (1.0, 3, 2.1, 256, 1024, 30000), 'dojo': (.30, 3, 2.1, 256, 1024, 30000), 'machines': (.20, 3, 3.1, 256, 1024, 30000)}
COLS, ROWS, VIEWS = 4, 3, 5
lin = lambda s: np.where(s <= .04045, s / 12.92, ((s + .055) / 1.055) ** 2.4)


def points(o):
    """where an object's leaves hang, in the world, and the other values kept at each"""
    me, n = o.data, len(o.data.vertices)
    co = np.empty(n * 3, np.float32)
    me.vertices.foreach_get('co', co)
    m = np.array(o.matrix_world)
    return co.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3]


def some(o, keep, to):
    """the same leaves, only those kept, moved to `to`"""
    me, q = o.data, bpy.data.meshes.new('some')
    n = len(keep)
    q.vertices.add(n)
    q.vertices.foreach_set('co', to.astype(np.float32).ravel())
    for a in me.attributes:
        if a.domain == 'POINT' and a.name not in ('position',) and not a.name.startswith('.'):
            k, f, t = {'FLOAT': (1, 'value', np.float32), 'INT': (1, 'value', np.int32), 'FLOAT_VECTOR': (3, 'vector', np.float32)}.get(a.data_type, (0, 0, 0))
            if k:
                v = np.empty(len(me.vertices) * k, t)
                a.data.foreach_get(f, v)
                q.attributes.new(a.name, a.data_type, 'POINT').data.foreach_set(f, v.reshape(-1, k)[keep].ravel())
    p = o.copy()
    p.data = q
    p.matrix_world = [[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1]]
    bpy.context.scene.collection.objects.link(p)
    return p


def still(sc, at, to, wide, w, h, samples, file, depth=None):
    d = bpy.data.cameras.new('flat')
    d.type, d.sensor_fit, d.ortho_scale, d.clip_end = 'ORTHO', 'HORIZONTAL', wide, 200
    o = bpy.data.objects.new('flat', d)
    sc.collection.objects.link(o)
    o.location, o.rotation_euler = at, (Vector(to) - Vector(at)).to_track_quat('-Z', 'Y').to_euler()
    sc.camera, r, im = o, sc.render, sc.render.image_settings
    r.resolution_x, r.resolution_y, r.resolution_percentage, r.film_transparent, r.use_compositing = w, h, 100, True, False
    bpy.context.view_layer.update()
    bpy.context.view_layer.material_override = None
    KIT.quality(False, samples)
    im.file_format, im.color_mode, im.color_depth, r.filepath = 'PNG', 'RGBA', '8', work('walk', file + '.png')
    bpy.ops.render.render(write_still=True)
    a, z = picture(work('walk', file + '.png')), None
    if depth:
        bpy.context.view_layer.material_override = depth                       # (it shows each point's three coordinates, as a light)
        sc.cycles.samples, sc.cycles.use_denoising = 1, False
        im.file_format, im.color_depth, r.filepath = 'OPEN_EXR', '32', work('walk', file + '.exr')
        bpy.ops.render.render(write_still=True)
        z = picture(work('walk', file + '.exr'))
        bpy.context.view_layer.material_override = None
    return a, z, np.array(o.matrix_world)


def places():
    m = bpy.data.materials.new('places')
    m.use_nodes = True
    t = m.node_tree
    t.nodes.clear()
    e, g, o = [t.nodes.new('ShaderNode' + n) for n in ('Emission', 'NewGeometry', 'OutputMaterial')]
    a = t.nodes.new('ShaderNodeVectorMath')                                    # (kept above nought)
    a.operation = 'ADD'
    a.inputs[1].default_value = (100, 100, 100)
    t.links.new(g.outputs['Position'], a.inputs[0])
    t.links.new(a.outputs[0], e.inputs['Color'])
    t.links.new(e.outputs[0], o.inputs[0])
    return m


if __name__ == '__main__':
    name = args()[0]
    cell, cards, wide, px, wood_px, wood_tris = TREES[name]
    sys.path.insert(0, source(OTHERS['trees'][1]))
    import cherry
    import kit as KIT
    import trees_left
    KIT.new_scene()
    KIT.painting_camera()
    KIT.evening_light()
    cherry.build() if name == 'cherry' else trees_left.dojo_tree() if name == 'dojo' else trees_left.machines_tree()
    sc, rng = bpy.context.scene, np.random.default_rng(7)
    bpy.context.view_layer.update()
    leaves = [o for o in sc.objects if 'instanced' in o and not o.hide_render and 'snow' not in o.name]
    wood = [o for o in sc.objects if o.type == 'MESH' and o not in leaves and not o.hide_render and 'snow' not in o.name]
    print('LEAVES', [(o.name, len(o.data.vertices), list(o['instanced'])[:3]) for o in leaves])
    print('WOOD', [(o.name, len(o.data.polygons), [round(v, 1) for v in o.dimensions]) for o in wood], flush=True)
    fallen = [o for o in leaves if np.ptp(points(o)[:, 2]) < .6]                # (what lies on the ground, grass: left out)
    leaves = [o for o in leaves if o not in fallen]
    for o in fallen:
        o.hide_render = True
    Ps = [points(o) for o in leaves]
    P = np.concatenate(Ps)
    # ---- the clumps
    k = np.floor((P + rng.uniform(-.25, .25, P.shape) * cell) / cell).astype(int)
    _, inv, n = np.unique(k, axis=0, return_inverse=True, return_counts=True)
    inv = inv.ravel()
    C = np.stack([np.bincount(inv, P[:, i]) for i in range(3)], 1) / n[:, None]
    full = np.median(n[n > 2])
    bloom = np.bincount(inv, np.concatenate([np.full(len(p), float('flower' in o.name or 'cushion' in o.name)) for o, p in zip(leaves, Ps)])) > .5
    if bloom.mean() > .7:                                                      # (all in flower: one kind of clump)
        bloom[:] = False
    on = (n >= max(2, full * .12)) | bloom
    C, n, bloom = C[on], n[on], bloom[on]
    print('CLUMPS', len(P), 'leaves', len(C), 'clumps', full, 'each', P.min(0).round(1), P.max(0).round(1), flush=True)
    # ---- their colour, where a view shows them
    lo, hi = P.min(0), P.max(0)
    mid, big = (lo + hi) / 2, float(np.linalg.norm(hi - lo)) * 1.02
    got, much, look = np.zeros((len(C), 3)), np.zeros(len(C)), places()
    N = 900
    for i in range(VIEWS):
        a = -math.pi / 2 + 2 * math.pi * i / VIEWS
        d = np.array([math.cos(a), math.sin(a), (.12 if i % 2 else -.25)])
        rgb, xyz, M = still(sc, mid + d * 60, mid, big, N, N, 16, 'tree_view', look)
        q = (C - M[:3, 3]) @ M[:3, :3]
        u, v = (q[:, 0] / big + .5) * N, (.5 - q[:, 1] / big) * N
        r = max(1, int(cell * .55 / big * N))
        where, seen = xyz[..., :3] - 100, xyz[..., 3] > .5
        for dy in range(-r, r + 1, max(1, r // 2)):
            for dx in range(-r, r + 1, max(1, r // 2)):
                x, y = np.clip(u + dx, 0, N - 1).astype(int), np.clip(v + dy, 0, N - 1).astype(int)
                ok = seen[y, x] & (rgb[y, x, 3] > .6) & (np.linalg.norm(where[y, x] - C, axis=1) < cell)
                got[ok] += lin(rgb[y, x, :3][ok])
                much[ok] += 1
    known = much > 0
    print('COLOURED', int(known.sum()), 'of', len(C), flush=True)
    tone = np.zeros_like(got)
    tone[known] = got[known] / much[known][:, None]
    K = np.where(known)[0]
    for i in np.where(~known)[0]:                                              # (inside the crown: as its neighbours, darker)
        j = K[np.argsort(((C[K] - C[i]) ** 2).sum(1))[:4]]
        tone[i] = tone[j].mean(0) * .62
    # ---- the cards' pictures: a dozen clumps, apart from the tree
    side = cell * wide
    some_ = COLS if bloom.sum() >= COLS else 0                                 # (the first row: clumps in flower)
    pick = np.concatenate([rng.choice(np.where(bloom & known)[0], some_, replace=False), rng.choice(np.where((n > full * .8) & known & ~bloom)[0], COLS * ROWS - some_, replace=False)]).astype(int)
    far, keep, to = np.array([300.0, 0, 0]), [[] for _ in leaves], [[] for _ in leaves]
    for i, c in enumerate(pick):
        o_ = far + [(i % COLS - (COLS - 1) / 2) * side, 0, ((ROWS - 1) / 2 - i // COLS) * side]
        for j, p in enumerate(Ps):
            w = p - C[c]
            s = np.where(np.linalg.norm(w, axis=1) < cell * (.78 + .16 * np.sin(5 * np.arctan2(w[:, 0], w[:, 2]))))[0]
            keep[j].append(s)
            to[j].append(w[s] + o_)
    alone = [some(o, np.concatenate(a), np.concatenate(b)) for o, a, b in zip(leaves, keep, to) if sum(map(len, a))]
    for o in leaves + wood:
        o.hide_render = True
    at, _, _ = still(sc, far - [0, 30, 0], far, side * COLS, px * COLS, px * ROWS, 48, 'tree_cards')
    for o in alone:
        bpy.data.objects.remove(o)
    for o in leaves + wood:
        o.hide_render = False
    mean = np.array([(lambda b: lin(b[b[..., 3] > .5][:, :3]).mean(0))(at[y * px:(y + 1) * px, x * px:(x + 1) * px]) for y in range(ROWS) for x in range(COLS)])
    a255 = (at * 255).round()
    pic = np.dstack([bleed(a255, 20), a255[..., 3]]).round().clip(0, 255).astype(np.uint8)
    # ---- the cards
    V, T, I, Q = [], [], [], []
    size = side / 2 * np.where(bloom, 1, np.clip((n / full) ** .25, .6, 1.12))
    for i, c in enumerate(C):
        out = c - mid
        out = out / max(np.linalg.norm(out), 1e-6)
        for j in range(cards):
            z = rng.normal(size=3) * .8 + out * (1.1 if j == 0 else 0)
            z /= np.linalg.norm(z)
            x = np.cross(z, rng.normal(size=3))
            x /= np.linalg.norm(x)
            y = np.cross(z, x)
            t = rng.integers(some_) if bloom[i] and j < 2 else rng.integers(some_, COLS * ROWS)
            b, m = len(V), c + rng.normal(size=3) * cell * .16
            for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                V.append(m + (x * sx + y * sy) * size[i])
                T.append(((t % COLS + .5 + sx * .495) / COLS, (t // COLS + .5 - sy * .495) / ROWS))
                Q.append(np.clip(tone[i] / np.maximum(mean[t], .002), .02, 3.2))
            I += [b, b + 1, b + 2, b, b + 2, b + 3]
    V = np.array(V)[:, [0, 2, 1]] * (1, 1, -1)
    write_glb(work('walk', 'tree_%s.glb' % name), [('tree_' + name, 'leaves', V, T, I, webp(pic, quality=84, alpha_quality=90, exact=True), np.array(Q))], blend='MASK')
    # ---- the wood
    sys.modules.pop('kit')
    sys.path.insert(0, TOOLS)
    import kit
    sc.render.film_transparent = False
    kit.painting_camera()
    eye = [(0, 0, EYE)] + [tuple(p) for p in json.load(open(work('walk', 'points.json')))]
    wood = [o for o in wood if o.dimensions.z > .6]
    i = kit.bake_glb(wood, work('walk', 'tree_%s_wood.glb' % name), size=wood_px, tris=wood_tris, samples=9, quality=84, eye=eye, over=4 / 3)
    print('BAKED', name, i['bytes'], i['triangles'], flush=True)
