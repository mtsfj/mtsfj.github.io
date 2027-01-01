"""The tableware within reach of the eye, baked apart from its shop, in the assembled street (near.py set it apart when the shop was built):
blender -b --factory-startup -P walk_near.py -- oden|ichiraku [samples] [alone]
  writes walk/near_oden.glb or walk/near_ramen.glb: round shapes as they are, never thinned, unrolled sheet by sheet; two pictures, the
  sky's light and the lamps', as walk_bake.py's. alone: the shop by itself, without the street round it (a try)."""
import math
import os
import sys
import time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import TOOLS, args, webp, work, write_glb  # noqa: E402
sys.path.insert(0, TOOLS)
import bpy  # noqa: E402
import kit  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Vector  # noqa: E402
from mathutils.bvhtree import BVHTree  # noqa: E402
from walk_bake import SKY  # noqa: E402

FILE = {'oden': 'near_oden', 'ichiraku': 'near_ramen'}
MOST, DENSE = 40000, 300                                                       # (triangles; texels a metre)
E_ = lambda xs, ys, zs: [(x, y, z) for x in xs for y in ys for z in zs]
# where the eye may be: on the walk and the road, before the shop (one does not go in)
EYES = {'oden': E_((-4.7, -3.4, -1), np.arange(15.4, 26.2, .7), (1.45, 1.75))}
# (Ichiraku's are few: kept whole)


def mesh(o):
    """places, faces (triangles), their material, the places in the picture (m)"""
    me = o.data
    me.calc_loop_triangles()
    n, t = len(me.vertices), len(me.loop_triangles)
    V, T, M = np.empty(n * 3, np.float32), np.empty(t * 3, np.int32), np.empty(t, np.int32)
    me.vertices.foreach_get('co', V)
    me.loop_triangles.foreach_get('vertices', T)
    me.loop_triangles.foreach_get('material_index', M)
    W = np.array(o.matrix_world)
    V, T = V.reshape(-1, 3) @ W[:3, :3].T + W[:3, 3], T.reshape(-1, 3)
    if 'uvm' in me.attributes:
        U = np.empty(n * 2, np.float32)
        me.attributes['uvm'].data.foreach_get('vector', U)
        U = U.reshape(-1, 2)
    elif not me.uv_layers:
        U = np.zeros((n, 2), np.float32)
    else:                                                                      # (the oden bar's own, in metres over two)
        L, q = np.empty(len(me.loops), np.int32), np.empty(len(me.loops) * 2, np.float32)
        me.loops.foreach_get('vertex_index', L)
        me.uv_layers[0].data.foreach_get('uv', q)
        U = np.zeros((n, 2), np.float32)
        U[L] = q.reshape(-1, 2) * 2
    return V, T, M, U


def components(n, T):
    lab = np.arange(n)
    while True:
        m = lab[T].min(1)
        new = lab.copy()
        np.minimum.at(new, T.ravel(), np.repeat(m, 3))
        new = new[new]
        if (new == lab).all():
            return lab
        lab = new


def seen(V, T, eyes, solid):
    """the faces which an eye sees, past the tableware and the shelves (the panes and the fronts do not count)"""
    tree = BVHTree.FromPolygons(V.tolist(), T.tolist())
    back = BVHTree.FromPolygons(solid[0].tolist(), solid[1].tolist()) if solid else None
    P = V[T]
    N = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
    N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-12
    G = np.stack([P.mean(1), P[:, 0] * .8 + P[:, 1] * .1 + P[:, 2] * .1, P[:, 0] * .1 + P[:, 1] * .8 + P[:, 2] * .1, P[:, 0] * .1 + P[:, 1] * .1 + P[:, 2] * .8], 1)
    on = np.zeros(len(T), bool)
    for e in np.array(eyes)[np.random.default_rng(1).permutation(len(eyes))]:
        todo = np.where(~on & ((N * (e - P[:, 0])).sum(1) > 0))[0]
        for i in todo:
            for g in G[i]:
                d = e - g
                L = float(np.linalg.norm(d))
                d = Vector(d / L)
                o = Vector(g) + Vector(N[i]) * .0006
                if tree.ray_cast(o, d, L)[0] is None and (back is None or back.ray_cast(o, d, min(L, 3.))[0] is None):
                    on[i] = True
                    break
    return on


def charts(V, T, U):
    """each smooth sheet unrolled, as it was turned; what has no such picture is laid flat by the way it faces. Returns places, faces, uv, sheet"""
    lab = components(len(V), T)[T[:, 0]].astype(np.int64)
    P = V[T]
    N = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
    ax = np.abs(N).argmax(1)
    side = ax * 2 + (N[np.arange(len(T)), ax] > 0)
    uv = U[T].astype(np.float64)
    bare = np.isnan(uv).any((1, 2))
    for a in range(3):
        k = bare & (ax == a)
        uv[k] = P[k][:, :, [i for i in range(3) if i != a]]
    key = lab * 8 + np.where(bare, side + 1, 0)
    _, key = np.unique(key, return_inverse=True)
    pair = np.stack([T.ravel(), np.repeat(key, 3)], 1)
    _, first, inv = np.unique(pair, axis=0, return_index=True, return_inverse=True)
    return V[T.ravel()[first]], inv.ravel().reshape(-1, 3), uv.reshape(-1, 2)[first], np.repeat(key, 3)[first]


def pack(uv, lab, size, dense, gap=3):
    """the sheets in rows; None when they do not fit"""
    n = lab.max() + 1
    lo, hi = np.full((n, 2), 1e9), np.full((n, 2), -1e9)
    np.minimum.at(lo, lab, uv)
    np.maximum.at(hi, lab, uv)
    w = (hi - lo) * dense
    turn = w[:, 1] > w[:, 0]
    w[turn] = w[turn][:, ::-1]
    px = np.maximum(np.ceil(w), 2).astype(int)
    at, x, y, row = np.zeros((n, 2)), gap, gap, 0
    for i in np.lexsort((-px[:, 0], -px[:, 1])):
        if px[i, 0] + 2 * gap > size:
            return None
        if x + px[i, 0] + gap > size:
            x, y, row = gap, y + row + gap, 0
        if y + px[i, 1] + gap > size:
            return None
        at[i] = x, y
        x, row = x + px[i, 0] + gap, max(row, px[i, 1])
    q = (uv - lo[lab]) * dense
    q[turn[lab]] = q[turn[lab]][:, ::-1]
    return (q + at[lab]) / size


def main():
    name, t0 = args()[0], time.time()
    samples = int(args()[1]) if len(args()) > 1 else 64
    alone = 'alone' in args()
    bpy.ops.wm.open_mainfile(filepath=work('parts', name + '.blend') if alone else work('street.blend'))
    kit.painting_camera()
    kit.evening_light()
    sc = bpy.context.scene
    for n in ({'oden': ('dagashiya', 'end_houses', 'ichiraku', 'arcade', 'char_obaachan'), 'ichiraku': ('dagashiya', 'oden', 'end_houses')}[name] if not alone else ()):
        for o in list(bpy.data.collections[n].all_objects):                    # (too heavy for 16 GB, and far from it)
            bpy.data.objects.remove(o)
    for o in sc.objects:
        ms = [m for m in o.data.materials if m] if o.type == 'MESH' else []
        if 'halo' in o.name or 'steam' in o.name or '_solo_' in o.name or ms and all(any(w in m.name for w in ('halo', 'steam', 'glint')) for m in ms):
            o.hide_render = True
    bpy.context.view_layer.update()
    src, detail = bpy.data.objects['near_' + name], bpy.data.objects.get('near_%s_detail' % name)
    V, T, M, U = mesh(src)
    P = V[T]
    ok = np.linalg.norm(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]), axis=1) > 1e-9
    T = T[ok]
    lo, hi = V.min(0) - .5, V.max(0) + .5
    solid, k = [[], []], 0                                                     # (the furniture near it)
    for o in bpy.data.collections[name].all_objects:
        if o.type == 'MESH' and not o.name.startswith('near_') and not o.hide_render and any(w in o.name for w in ('shelves', 'counter', 'room', 'walls', 'rack', 'table', 'ledge')):
            v, t, m, _ = mesh(o)
            glass = np.array([bool(q and (q.get('kit_glass') or 'glass' in q.name or 'pane' in q.name)) for q in o.data.materials] or [False])
            c = v[t].mean(1)
            t = t[~glass[np.minimum(m, len(glass) - 1)] & (c > lo - .5).all(1) & (c < hi + .5).all(1)]
            solid[0].append(v)
            solid[1].append(t + k)
            k += len(v)
    solid = [np.concatenate(q) for q in solid] if solid[0] else None
    n0 = len(T)
    if name in EYES:
        T = T[seen(V, T, EYES[name], solid)]
    c = V[T].mean(1)
    print('WHERE', {k: int(((c[:, 0] > a) & (c[:, 0] <= b)).sum()) for k, a, b in (('back shelves', -9, -8), ('behind the counter', -8, -7.3), ('counter', -7.3, -6.5), ('windows', -6.5, -4))})
    print('SEEN', len(T), 'of', n0, 'triangles', round(time.time() - t0), 's', flush=True)
    if 'count' in args():
        return
    V, T, uv, lab = charts(V, T, U)
    size = next((s for s in (1024, 1536, 2048) if pack(uv, lab, s, DENSE) is not None), 2048)
    dense = DENSE
    while pack(uv, lab, size, dense * 1.03) is not None:
        dense *= 1.03
    Q = pack(uv, lab, size, dense)
    while Q is None:
        dense *= .97
        Q = pack(uv, lab, size, dense)
    me = bpy.data.meshes.new('low')
    me.from_pydata(V.tolist(), [], T.tolist())
    me.uv_layers.new(name='UV').data.foreach_set('uv', (Q * (1, -1) + (0, 1))[T.ravel()].astype(np.float32).ravel())
    me.polygons.foreach_set('use_smooth', np.ones(len(T), bool))
    lo_ = bpy.data.objects.new('low', me)
    sc.collection.objects.link(lo_)
    im = bpy.data.images.new('bake', size, size, float_buffer=True, is_data=True)
    m = bpy.data.materials.new('bake')
    m.use_nodes = True
    tn = m.node_tree.nodes.new('ShaderNodeTexImage')
    tn.image = im
    m.node_tree.nodes.active = tn
    me.materials.append(m)
    kit.quality(False, samples)
    sc.render.use_persistent_data = False
    bpy.ops.object.select_all(action='DESELECT')
    for o in (src, detail, lo_):
        if o:
            o.hide_render = False
            o.select_set(True)
    bpy.context.view_layer.objects.active = lo_
    bk = sc.render.bake
    bk.view_from = 'ABOVE_SURFACE'
    bk.use_pass_direct = bk.use_pass_indirect = bk.use_pass_diffuse = bk.use_pass_glossy = bk.use_pass_transmission = bk.use_pass_emit = True
    pics = []
    for what in ('sky', 'lamps'):
        back = kit._only_light(SKY, what)
        sc.cycles.samples = max(8, samples // 2) if what == 'sky' else samples
        bpy.ops.object.bake(type='COMBINED', use_selected_to_active=True, cage_extrusion=.004, max_ray_distance=.012, margin=3, margin_type='EXTEND', use_clear=True)
        back()
        a = np.empty(size * size * 4, np.float32)
        im.pixels.foreach_get(a)
        a = np.maximum(a.reshape(size, size, 4)[::-1, :, :3], 0)
        np.save(work('walk', FILE[name] + '_%s.npy' % what), a)
        pics.append((np.clip(kit.light_code(a), 0, 1) * 255).round().astype(np.uint8))
        print('BAKED', what, round(time.time() - t0), 's', flush=True)
    write_glb(work('walk', FILE[name] + '.glb'), [(FILE[name], 'body', V[:, [0, 2, 1]] * (1, 1, -1), Q, T.ravel(), tuple(webp(p, quality=88) for p in pics))], blend=False)
    print('NEAR', FILE[name], len(T), 'triangles', size, 'px', round(dense), 'texels a metre', os.path.getsize(work('walk', FILE[name] + '.glb')), 'bytes', round(time.time() - t0), 's',
          '' if len(T) <= MOST else 'TOO MANY', flush=True)


if __name__ == '__main__':
    main()
