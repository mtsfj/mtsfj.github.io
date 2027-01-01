"""The great cherry tree in blossom at the street's end, on the right: a whole tree, real flowers (Blender 5.3).

    blender -b --factory-startup -P tools/world/cherry.py -- [--preview] [--only front,close,back,views,blossom,trunk,under,snow]
                                                            [--out DIR] [--glb]

It stands ~55 m ahead, behind the end houses. How it is made (no picture of the painting on it, its colours only):
- the limbs the painting shows are traced by hand (STROKES, poster pixels and a depth), the others spread round the trunk
  in tiers that droop outwards; twigs grow from them by space colonisation into flattened pads of blossom;
- what the painting's eye would see outside the painted crown is not grown, so the outline is the painter's;
- the blossom: sprays of real five-petal flowers on their pedicels, instanced along the twigs. Each spray has one tone, by
  the light that reaches it through the crown (a voxel march): flat touches, as painted;
- the trunk and its roots are one sculpted skin with a cherry's bark: horizontal lenticels, peeling bands, cracks.
Its growing, skinning, instancing and glb helpers also serve trees_left.py.
"""
import json
import math
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Vector  # noqa: E402

import kit  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
BOX = (760, 40, 1160, 560)
F, CX, CY, EYE = kit.F, kit.CX, kit.CY, kit.EYE


# =====================================================================================================================
# helpers, shared by the street's trees
# =====================================================================================================================
def load(name):
    """an image of assets/, rows from the top, RGBA 0..1"""
    img = bpy.data.images.load(os.path.join(kit.ASSETS, name))
    img.alpha_mode = 'CHANNEL_PACKED'
    w, h = img.size
    a = np.empty(w * h * 4, np.float32)
    img.pixels.foreach_get(a)
    bpy.data.images.remove(img)
    return a.reshape(h, w, 4)[::-1].copy()


def unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


def gnoise(p, seed=0):
    """3D gradient noise, about -1..1, for an array of points"""
    p = np.asarray(p, float)
    i = np.floor(p).astype(np.int64)
    f = p - i
    u = f * f * f * (f * (f * 6 - 15) + 10)
    out = 0.0
    for c in range(8):
        o = np.array([c & 1, c >> 1 & 1, c >> 2 & 1])
        q = i + o
        h = (q[..., 0] * 73856093) ^ (q[..., 1] * 19349663) ^ (q[..., 2] * 83492791) ^ (seed * 2654435761 % (1 << 31))
        h = (h ^ (h >> 13)) * 1274126177 & 0x7fffffff
        h ^= h >> 16
        a, z = (h & 1023) / 1023 * 2 * np.pi, ((h >> 10) & 1023) / 1023 * 2 - 1
        r = np.sqrt(1 - z * z)
        g = np.stack([r * np.cos(a), r * np.sin(a), z], -1)
        w = np.where(o, u, 1 - u).prod(-1)
        out = out + w * (g * (f - o)).sum(-1)
    return out * 1.55


def noise3(p, seed=0):
    return np.stack([gnoise(p, seed + k * 17) for k in range(3)], -1)


def fbm(p, octaves=4, seed=0, gain=.5):
    s, a = 0, 1.0
    for k in range(octaves):
        s = s + a * gnoise(np.asarray(p) * 2 ** k, seed + k)
        a *= gain
    return s


def dilate(m, n=1):
    for _ in range(n):
        o = m.copy()
        o[1:] |= m[:-1]
        o[:-1] |= m[1:]
        o[:, 1:] |= m[:, :-1]
        o[:, :-1] |= m[:, 1:]
        m = o
    return m


def project(P):
    """poster pixels (column, row) of points (n, 3)"""
    return CX + F * P[:, 0] / P[:, 1], CY - F * (P[:, 2] - EYE) / P[:, 1]


def look(m, P, out=False):
    """the mask's value where each point is seen; `out` for those off the frame"""
    u, v = project(P)
    i, j = np.floor(v).astype(int), np.floor(u).astype(int)
    ok = (i >= 0) & (i < kit.H) & (j >= 0) & (j < kit.W) & (P[:, 1] > .2)
    r = np.full(len(P), out)
    r[ok] = m[i[ok], j[ok]]
    return r


def spline(pts, step):
    """a smooth path through the points, a node every `step` metres"""
    p = np.array(pts, float)
    q = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    out = []
    for i in range(1, len(q) - 2):
        t = np.linspace(0, 1, 40, endpoint=False)[:, None]
        a, b, c, d = q[i - 1:i + 3]
        out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    out = np.vstack(out + [p[-1:]])
    s = np.r_[0, np.linalg.norm(np.diff(out, axis=0), axis=1).cumsum()]
    n = max(2, int(round(s[-1] / step)) + 1)
    t = np.linspace(0, s[-1], n)
    return np.stack([np.interp(t, s, out[:, k]) for k in range(out.shape[1])], 1)


class Skeleton:
    """nodes, each with its parent; the limbs first, then the twigs which space colonisation grows from them"""

    def __init__(self):
        self.p, self.par, self.floor = [], [], []

    def chain(self, pts, parent=-1, floor=0.0):
        """a limb: a list of points, tied to node `parent`; floor: (radius at its start, at its end) at least"""
        ids, n = [], len(pts)
        a, b = floor if isinstance(floor, tuple) else (floor, floor)
        for k, q in enumerate(pts):
            self.p.append(np.array(q[:3], float))
            self.par.append(parent)
            self.floor.append(a + (b - a) * k / max(1, n - 1))
            parent = len(self.p) - 1
            ids.append(parent)
        return ids

    def nearest(self, q, below=None):
        P = np.array(self.p)
        d = np.linalg.norm(P - np.asarray(q), axis=1)
        if below is not None:
            d = d + 1e3 * (P[:, 2] > below)
        return int(d.argmin())

    def grow(self, A, step=.45, kill=.8, reach=6.0, gnarl=.35, pull=(0, 0, 0), rng=None, rounds=220, scale=.7, allowed=None):
        A = np.asarray(A, float)
        P, par, fl = [np.array(self.p)], list(self.par), list(self.floor)
        near, dist = np.zeros(len(A), int), np.full(len(A), 1e9)

        def see(new, base):
            todo = np.where(dist > kill)[0]                                    # (those already reached need no more)
            for k in range(0, len(todo), 4000):
                q = todo[k:k + 4000]
                d = ((A[q, None].astype(np.float32) - new[None].astype(np.float32)) ** 2).sum(2)
                j = d.argmin(1)
                m = np.sqrt(d[np.arange(len(d)), j])
                up = m < dist[q]
                dist[q[up]] = m[up]
                near[q[up]] = base + j[up]
        N = P[0]
        for k in range(0, len(N), 2000):
            see(N[k:k + 2000], k)
        last = {}
        for it in range(rounds):
            live = (dist < reach) & (dist > kill)
            if not live.any():
                break
            idx, inv = np.unique(near[live], return_inverse=True)
            V = np.zeros((len(idx), 3))
            np.add.at(V, inv, unit(A[live] - N[near[live]]))
            base = N[idx]
            V = unit(unit(V) + gnarl * noise3(base * scale, 5 + it // 6) + np.array(pull))
            new = base + V * step
            keep = []
            for k, i in enumerate(idx):
                q = last.get(i)
                ok = q is None or (len(q) < 3 and min(np.linalg.norm(new[k] - w) for w in q) > step * .5)
                keep.append(ok)
            keep = np.array(keep)
            if allowed is not None:
                keep &= allowed(new)
            if not keep.any():
                # those attractors cannot be reached: forget the ones that stalled
                dist[live] = 1e9 * 0
                continue
            # attractors whose node refuses to grow are forgotten
            stuck = np.zeros(len(live), bool)
            stuck[np.where(live)[0]] = ~keep[inv]
            dist[stuck] = 0
            new, src = new[keep], idx[keep]
            for w, i in zip(new, src):
                last.setdefault(i, []).append(w)
            see(new, len(N))
            par += list(src)
            fl += [0.0] * len(src)
            N = np.vstack([N, new])
        self.p, self.par, self.floor = list(N), par, fl
        return self

    def finish(self, tip=.012, power=2.15, smooth=2, fixed=0):
        """smooths the twigs, gives every node its radius (a fork's section is its branches' together) and its chains"""
        P, par = np.array(self.p), np.array(self.par)
        n = len(P)
        kids = [[] for _ in range(n)]
        for i, q in enumerate(par):
            if q >= 0:
                kids[q].append(i)
        for _ in range(smooth):
            S, c = P.copy(), np.ones(n)
            np.add.at(S, par[par >= 0], P[par >= 0])
            np.add.at(c, par[par >= 0], 1)
            m = par >= 0
            S[m] += P[par[m]]
            c[m] += 1
            Q = S / c[:, None]
            tips = np.array([not k for k in kids])
            Q[tips] = P[tips]
            Q[:fixed] = P[:fixed]
            P = Q
        sec = np.zeros(n)
        order = self._order(par, kids)
        R = np.zeros(n)
        for i in order[::-1]:
            R[i] = max(sec[i] ** (1 / power) if kids[i] else tip, self.floor[i], tip)
            if par[i] >= 0:
                sec[par[i]] += R[i] ** power
        # a limb never swells towards its end
        for i in order:
            if par[i] >= 0:
                R[i] = min(R[i], R[par[i]])
        chains, todo = [], [i for i in range(n) if par[i] < 0]
        while todo:
            s = todo.pop()
            c, i = ([par[s], s] if par[s] >= 0 else [s]), s
            while kids[i]:
                k = max(kids[i], key=lambda q: R[q])
                todo += [q for q in kids[i] if q != k]
                c.append(k)
                i = k
            chains.append(c)
        self.P, self.R, self.parent, self.kids, self.chains = P, R, par, kids, chains
        self.dir = unit(P - P[np.maximum(par, 0)] + np.array([0, 0, 1e-6]))
        return self

    @staticmethod
    def _order(par, kids):
        out, st = [], [i for i in range(len(par)) if par[i] < 0]
        while st:
            i = st.pop()
            out.append(i)
            st += kids[i]
        return out


def mesh(name, V, faces, mats, attrs=None, smooth=True, coll=None, face_mat=None):
    """a mesh object from numpy: faces is a list of (n, k) index arrays"""
    me = bpy.data.meshes.new(name)
    faces = [np.asarray(f) for f in faces if len(f)]
    loops = np.concatenate([f.ravel() for f in faces])
    sizes = np.concatenate([np.full(len(f), f.shape[1]) for f in faces])
    me.vertices.add(len(V))
    me.vertices.foreach_set('co', np.asarray(V, np.float32).ravel())
    me.loops.add(len(loops))
    me.loops.foreach_set('vertex_index', loops.astype(np.int32))
    me.polygons.add(len(sizes))
    me.polygons.foreach_set('loop_start', np.r_[0, sizes.cumsum()[:-1]].astype(np.int32))
    if face_mat is not None:
        me.polygons.foreach_set('material_index', np.asarray(face_mat, np.int32))
    me.update(calc_edges=True)
    if smooth:
        me.polygons.foreach_set('use_smooth', np.ones(len(sizes), bool))
    for k, a in (attrs or {}).items():
        a = np.asarray(a, np.float32)
        if a.ndim == 1:
            me.attributes.new(k, 'FLOAT', 'POINT').data.foreach_set('value', a)
        else:
            me.attributes.new(k, 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', a.ravel())
    for m in mats:
        me.materials.append(m)
    ob = bpy.data.objects.new(name, me)
    (coll or bpy.context.scene.collection).objects.link(ob)
    return ob


def frames(P):
    """tangent, normal, binormal along a path, without twist"""
    T = np.zeros_like(P)
    T[1:-1] = P[2:] - P[:-2]
    T[0], T[-1] = P[1] - P[0], P[-1] - P[-2]
    T = unit(T)
    a = np.array([1.0, 0, 0]) if abs(T[0][0]) < .8 else np.array([0, 1.0, 0])
    N = np.zeros_like(P)
    v = a - T[0] * (a @ T[0])
    for i in range(len(P)):
        v = v - T[i] * (v @ T[i])
        v /= max(np.linalg.norm(v), 1e-9)
        N[i] = v
    return T, N, np.cross(T, N)


def tube(P, R, sides, twist=0.0):
    """rings of a tube: (vertices, quads, bark coordinates, ring index)"""
    T, N, B = frames(P)
    a = np.linspace(0, 2 * np.pi, sides, endpoint=False)
    s = np.r_[0, np.linalg.norm(np.diff(P, axis=0), axis=1).cumsum()]
    an = a[None] + twist * s[:, None]
    O = np.cos(an)[..., None] * N[:, None] + np.sin(an)[..., None] * B[:, None]
    V = P[:, None] + O * np.asarray(R)[:, None, None]
    K = np.stack([np.cos(a)[None] * np.asarray(R)[:, None], np.sin(a)[None] * np.asarray(R)[:, None], np.repeat(s[:, None], sides, 1)], -1)
    n = len(P)
    i, j = np.meshgrid(np.arange(n - 1), np.arange(sides), indexing='ij')
    j2 = (j + 1) % sides
    Q = np.stack([i * sides + j, i * sides + j2, (i + 1) * sides + j2, (i + 1) * sides + j], -1).reshape(-1, 4)
    return V.reshape(-1, 3), Q, K.reshape(-1, 3), O.reshape(-1, 3)


def skin(sk, name, mats, coll, thick=.16, seed=0, gnarl=.10, u=1.0, great=None):
    """the limbs and twigs as tubes: fine, knotty rings on the thick ones, three to six sides on the twigs. mats: (bark, twig);
    u: how much smaller than the cherry the tree is (its bark and knots shrink with it)"""
    Vs, Qs, Ks, Rs, Ms, base = [], [], [], [], [], 0
    G = [[], [], [], [], 0]
    for c in sk.chains:
        P, R = sk.P[c] * u, sk.R[c] * u
        if len(c) < 2:
            continue
        child = sk.parent[c[1]] == c[0] and len(sk.kids[c[0]]) > 1
        if child:
            R[0] = min(R[0], R[1] * 1.45)                                     # (a collar where a limb leaves another)
        big = R.max() > thick
        if big:
            s = np.r_[0, np.linalg.norm(np.diff(P, axis=0), axis=1).cumsum()]
            st = max(.05, min(.14, R.max() * .22))
            Z = spline(np.c_[P, R], st)
            P, R = Z[:, :3], np.maximum(Z[:, 3], .008)
            sides = int(np.clip(R.max() * 2 * np.pi / .07, 12, 72))
            if child:                                                        # the limb opens where it leaves the other one
                w = np.r_[0, np.linalg.norm(np.diff(P, axis=0), axis=1).cumsum()]
                w0 = sk.R[c[0]] * u
                R = R * (1 + .24 * np.exp(-np.maximum(0, w - .7 * w0) / (.9 * R[min(len(R) - 1, 3)] + .25 * w0))) * np.clip(.35 + .65 * w / (.95 * w0), 0, 1)
        else:
            sides = 10 if R.max() > .05 else 6
            if len(P) > 1:                                # (a crooked twig, not a broken line)
                for _ in range(2):                                           # (elbows rounded, its two ends kept)
                    P = np.vstack([P[:1], .25 * P[:-2] + .5 * P[1:-1] + .25 * P[2:], P[-1:]]) if len(P) > 2 else P
                Z = spline(np.c_[P, R], .075 if R.max() > .03 else .15)
                P, R = Z[:, :3] + (.055 * noise3(Z[:, :3] * 2.0, seed + 2) + .024 * noise3(Z[:, :3] * 5.5, seed + 4)) * np.minimum(1, np.arange(len(Z)) / 3)[:, None], np.maximum(Z[:, 3], .003)
                R = R * (1 - .68 * np.linspace(0, 1, len(R)) ** 1.2) * (1 + .16 * gnoise(Z[:, :3] * 9, seed + 6))            # (each twig thins to its end)
        if R[-1] > .002:                                                     # every limb ends in a point
            P = np.vstack([P, P[-1] + unit(P[-1] - P[-2]) * np.array([[R[-1] * 3], [R[-1] * 6]])])
            R = np.r_[R, R[-1] * .6, R[-1] * .08]
        V, Q, K, O = tube(P, R, sides)
        r = np.repeat(R, sides)
        if big:                                                              # knots, flutes, swellings
            g = r * (gnarl * 1.1 * gnoise(V * 1.3, seed) + gnarl * .55 * gnoise(V * 4.1, seed + 3))
            fl = gnoise(np.c_[unit(K[:, :2]) * 1.9, K[:, 2] * .22], seed + 7)
            g += r * gnarl * 1.0 * fl
            g += np.minimum(r, .5) * .05 * gnoise(np.c_[K[:, :2] * 9, K[:, 2] * 2.4], seed + 9)
            V = V + O * (g * np.clip(r / .10, .2, 1))[:, None]
        if great and big and R.max() > great:                                # (the great limbs: to be fused with the trunk)
            for a, b in zip(G, (V, Q + G[4], K, r)):
                a.append(b)
            G[4] += len(V)
            continue
        Vs.append(V)
        Qs.append(Q + base)
        Ks.append(K)
        Rs.append(r)
        Ms.append(np.full(len(Q), 0 if R.max() > .05 else 1))
        base += len(V)
    return mesh(name, np.vstack(Vs) / u, [np.vstack(Qs)], mats, {'bk': np.vstack(Ks), 'br': np.concatenate(Rs)}, coll=coll, face_mat=np.concatenate(Ms)), \
        mesh(name + '_great', np.vstack(G[0]) / u, [np.vstack(G[1])], mats[:1], {'bk': np.vstack(G[2]), 'br': np.concatenate(G[3])}, coll=coll) if G[4] else None


def scatter(name, P, axis, scale, tone, pick, kinds, coll, spin=None, extra=None):
    """instances by geometry nodes: meshes `kinds` at P, their +Z along axis, turned by spin, each with its tone (read in the
    material by a 'tone' attribute of the instancer). Nothing is realised."""
    n = len(P)
    if spin is None:
        spin = np.random.default_rng(n).uniform(0, 2 * np.pi, n)
    z = unit(np.asarray(axis, float))
    a = np.where(np.abs(z[:, 2:]) < .95, np.array([[0, 0, 1.0]]), np.array([[1.0, 0, 0]]))
    x = unit(np.cross(a, z))
    y = np.cross(z, x)
    c, s = np.cos(spin)[:, None], np.sin(spin)[:, None]
    x, y = x * c + y * s, y * c - x * s
    M = np.stack([x, y, z], 2)                                                # columns
    ey = np.arcsin(np.clip(-M[:, 2, 0], -1, 1))
    ex, ez = np.arctan2(M[:, 2, 1], M[:, 2, 2]), np.arctan2(M[:, 1, 0], M[:, 0, 0])
    me = bpy.data.meshes.new(name)
    me.vertices.add(n)
    me.vertices.foreach_set('co', np.asarray(P, np.float32).ravel())
    me.attributes.new('rot', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', np.stack([ex, ey, ez], 1).astype(np.float32).ravel())
    sc = np.asarray(scale, np.float32)
    sc = np.repeat(sc[:, None], 3, 1) if sc.ndim == 1 else sc
    me.attributes.new('scl', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', sc.ravel())
    me.attributes.new('tone', 'FLOAT', 'POINT').data.foreach_set('value', np.asarray(tone, np.float32))
    me.attributes.new('pick', 'INT', 'POINT').data.foreach_set('value', np.asarray(pick, np.int32))
    ob = bpy.data.objects.new(name, me)
    coll.objects.link(ob)
    store = bpy.data.collections.new(name + '_kinds')
    for i, k in enumerate(kinds):
        for u in list(k.users_collection):
            u.objects.unlink(k)
        k.name = '%s_kind_%02d' % (name, i)
        store.objects.link(k)
    ng = bpy.data.node_groups.new(name, 'GeometryNodeTree')
    ng.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry')
    ng.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    N, L = ng.nodes.new, ng.links.new

    def attr(nm, tp):
        q = N('GeometryNodeInputNamedAttribute')
        q.data_type = tp
        q.inputs[0].default_value = nm
        return q.outputs[0]
    ci = N('GeometryNodeCollectionInfo')
    ci.inputs['Collection'].default_value = store
    ci.inputs['Separate Children'].default_value = True
    ci.inputs['Reset Children'].default_value = True
    ip = N('GeometryNodeInstanceOnPoints')
    L(N('NodeGroupInput').outputs[0], ip.inputs['Points'])
    L(ci.outputs[0], ip.inputs['Instance'])
    ip.inputs['Pick Instance'].default_value = True
    L(attr('pick', 'INT'), ip.inputs['Instance Index'])
    e = N('FunctionNodeEulerToRotation')
    L(attr('rot', 'FLOAT_VECTOR'), e.inputs[0])
    L(e.outputs[0], ip.inputs['Rotation'])
    L(attr('scl', 'FLOAT_VECTOR'), ip.inputs['Scale'])
    L(ip.outputs[0], N('NodeGroupOutput').inputs[0])
    md = ob.modifiers.new('instances', 'NODES')
    md.node_group = ng
    ob['instanced'] = [k.name for k in kinds]
    return ob


def tufts(P, gap, seed=0):
    """centres at least `gap` apart among the points, and for each point the nearest one's index"""
    from mathutils import kdtree
    rg = np.random.default_rng(seed)
    grid, C_ = {}, []
    key = np.floor(P / gap).astype(int)
    for i in rg.permutation(len(P)):
        k = key[i]
        ok = True
        for a in (-1, 0, 1):
            for b in (-1, 0, 1):
                for c in (-1, 0, 1):
                    for j in grid.get((k[0] + a, k[1] + b, k[2] + c), ()):
                        d = P[i] - C_[j]
                        if d[0] * d[0] + d[1] * d[1] + d[2] * d[2] < gap * gap:
                            ok = False
                            break
                    if not ok:
                        break
                if not ok:
                    break
            if not ok:
                break
        if ok:
            grid.setdefault(tuple(k), []).append(len(C_))
            C_.append(P[i])
    kd = kdtree.KDTree(len(C_))
    for j, q in enumerate(C_):
        kd.insert(q, j)
    kd.balance()
    return np.array(C_), np.array([kd.find(q)[1] for q in P])


def fuse(obs, name, mat, coll, voxel=.045, smooth=5, rough=.012, seed=0, u=1.0, crotch=None):
    """several overlapping woods (trunk, great limbs, roots) made one continuous skin: no seam, rounded forks. Each point
    keeps the bark coordinates of the wood it came from"""
    from mathutils import kdtree
    Vs, Ks, Rs, Qs, base = [], [], [], [], 0
    for o in obs:
        me = o.data
        n = len(me.vertices)
        v, k, q = np.empty(n * 3, np.float32), np.empty(n * 3, np.float32), np.empty(n, np.float32)
        me.vertices.foreach_get('co', v)
        me.attributes['bk'].data.foreach_get('vector', k)
        me.attributes['br'].data.foreach_get('value', q)
        f = np.empty(len(me.polygons) * 4, np.int32)
        me.loops.foreach_get('vertex_index', f)
        Vs.append(v.reshape(-1, 3))
        Ks.append(k.reshape(-1, 3))
        Rs.append(q)
        Qs.append(f.reshape(-1, 4) + base)
        base += n
        bpy.data.objects.remove(o)
    V, K, R = np.vstack(Vs), np.vstack(Ks), np.concatenate(Rs)
    ob = mesh(name, V, [np.vstack(Qs)], [mat], coll=coll)
    import bmesh
    b = bmesh.new()                                                            # (every tube closed, or the remesh would eat it)
    b.from_mesh(ob.data)
    bmesh.ops.holes_fill(b, edges=[e for e in b.edges if e.is_boundary], sides=0)
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    b.to_mesh(ob.data)
    b.free()
    m = ob.modifiers.new('fuse', 'REMESH')
    m.mode, m.voxel_size, m.use_smooth_shade = 'VOXEL', voxel, True
    m = ob.modifiers.new('soft', 'SMOOTH')
    m.factor, m.iterations = .5, smooth
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    ob.modifiers.clear()
    ob.data = me
    me.name = name
    if crotch:
        b = bmesh.new()
        b.from_mesh(me)
        ce, ra = Vector(crotch[0]), crotch[1]
        for k in range(5):
            q = [w for w in b.verts if (w.co - ce).length < ra * (1 - .12 * k)]
            for _ in range(28):
                bmesh.ops.smooth_vert(b, verts=q, factor=.5, use_axis_x=True, use_axis_y=True, use_axis_z=True)
        bmesh.ops.recalc_face_normals(b, faces=b.faces)
        b.to_mesh(me)
        b.free()
        me.update()
    n = len(me.vertices)
    v, nr = np.empty(n * 3, np.float32), np.empty(n * 3, np.float32)
    me.vertices.foreach_get('co', v)
    me.vertex_normals.foreach_get('vector', nr)
    v, nr = v.reshape(-1, 3), nr.reshape(-1, 3)
    kd = kdtree.KDTree(len(V))
    for i, q in enumerate(V):
        kd.insert(q, i)
    kd.balance()
    j = np.array([kd.find(q)[1] for q in v])
    k = K[j] + (v - V[j]) * u * .5                                              # (between two source points the grain goes on)
    h = rough * (gnoise(v * u * 7, seed) + .6 * gnoise(np.c_[k[:, :2] * 9, k[:, 2] * 3], seed + 1) + .5 * gnoise(np.c_[k[:, :2] * 3, k[:, 2] * 15], seed + 2))
    me.vertices.foreach_set('co', (v + nr * (h / 1)[:, None]).astype(np.float32).ravel())
    for nm, tp, a, f in (('bk', 'FLOAT_VECTOR', k, 'vector'), ('br', 'FLOAT', R[j], 'value')):
        if nm in me.attributes:
            me.attributes.remove(me.attributes[nm])
        me.attributes.new(nm, tp, 'POINT').data.foreach_set(f, np.asarray(a, np.float32).ravel())
    me.materials.clear()
    me.materials.append(mat)
    return ob


def sunlight(P, lights, cell=.45, reach=7, dens=1.0):
    """how much light reaches each point through the others: for each (direction, weight), a march through their voxels"""
    lo = P.min(0) - cell * 2
    dim = np.ceil((P.max(0) - lo) / cell).astype(int) + 3
    G = np.zeros(dim, np.float32)
    i = ((P - lo) / cell).astype(int)
    np.add.at(G, tuple(i.T), 1)
    G = np.minimum(G / max(1e-6, np.percentile(G[G > 0], 80)), 1.5)
    out, tot = 0, 0
    for d, w in lights:
        d = np.array(d, float) / np.linalg.norm(d)
        t = np.zeros(len(P))
        for s in range(reach):
            q = P + d * cell * (s + .9)
            j = ((q - lo) / cell).astype(int)
            ok = ((j >= 0) & (j < dim)).all(1)
            t[ok] += G[tuple(j[ok].T)] * (1.25 - s / reach)
        out, tot = out + w * np.exp(-dens * t), tot + w
    return out / tot


# ---------------------------------------------------------------------------------------------------- the web version
def web(tones, rough=.7, glow=.35, k=1.0):
    """a scatter's colour for the web, by its tone"""
    p, c = [t[0] for t in tones], np.array([kit.hexcol(t[1]) for t in tones])

    def f(t):
        v = np.array([np.interp(t if t is not None else .6, p, c[:, i]) for i in range(3)])
        return tuple(np.clip(v * k, 0, 1)), rough, 0, tuple(v * glow)
    return f


SNOW_WEB = (((.80, .66, .74), .7, 0, (.10, .07, .09)))


def write_glb(path, parts, colours, most=90000):
    """parts: mesh objects, and scatters (written with EXT_mesh_gpu_instancing, one batch a kind and a tone). colours:
    {material name: (base colour, roughness, metal, emission) or f(tone) for a scatter's}. Axes: y up, -z ahead."""
    buf, views, accs, nodes, meshes, mats, mid = bytearray(), [], [], [], [], [], {}

    def acc(a, comp, typ, target=None, norm=False):
        a = np.ascontiguousarray(a)
        while len(buf) % 4:
            buf.append(0)
        v = {'buffer': 0, 'byteOffset': len(buf), 'byteLength': a.nbytes}
        if target:
            v['target'] = target
        views.append(v)
        buf.extend(a.tobytes())
        q = {'bufferView': len(views) - 1, 'componentType': comp, 'count': len(a), 'type': typ}
        if norm:
            q['normalized'] = True
        if typ == 'VEC3' and target:
            q['min'], q['max'] = a.min(0).tolist(), a.max(0).tolist()
        accs.append(q)
        return len(accs) - 1
    yup = lambda p: np.stack([p[:, 0], p[:, 2], -p[:, 1]], 1).astype(np.float32)

    def material(nm, tone=None):
        k = (nm, tone)
        if k not in mid:
            c = colours.get(nm, ((.3, .3, .3), .7, 0, None))
            c = c(tone) if callable(c) else c
            m = {'name': nm + ('' if tone is None else '_%d' % round(tone * 100)), 'doubleSided': True,
                 'pbrMetallicRoughness': {'baseColorFactor': [*map(float, c[0]), 1], 'roughnessFactor': c[1], 'metallicFactor': c[2]}}
            if c[3] is not None:
                m['emissiveFactor'] = [float(min(1, v)) for v in c[3]]
            mats.append(m)
            mid[k] = len(mats) - 1
        return mid[k]

    shared = {}

    def slim(ob):
        """a heavy wood made lighter: fewer faces, no more than the web can see"""
        n = len(ob.data.polygons)
        if n < 30000:
            return ob.data, None
        was, ob.hide_viewport = ob.hide_viewport, False                          # (the snow is hidden: shown, for its modifier to work)
        bpy.context.view_layer.update()
        m = ob.modifiers.new('slim', 'DECIMATE')
        m.ratio = max(.16, 30000 / n) if 'trunk' in ob.name else .22
        me = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        ob.modifiers.remove(m)
        ob.hide_viewport = was
        return me, me

    def prims(ob, tone=None):
        if ob.name in shared:                                                # (a flower's shape is written once, for all its tones)
            return [dict(q, material=material(nm, tone)) for q, nm in shared[ob.name]]
        me, tmp = slim(ob)
        me.calc_loop_triangles()
        nv, nt = len(me.vertices), len(me.loop_triangles)
        co, no = np.empty(nv * 3, np.float32), np.empty(nv * 3, np.float32)
        me.vertices.foreach_get('co', co)
        me.vertex_normals.foreach_get('vector', no)
        tri, mi = np.empty(nt * 3, np.int32), np.empty(nt, np.int32)
        me.loop_triangles.foreach_get('vertices', tri)
        me.loop_triangles.foreach_get('material_index', mi)
        pa, na, tri = acc(yup(co.reshape(-1, 3)), 5126, 'VEC3', 34962), acc(yup(no.reshape(-1, 3)), 5126, 'VEC3', 34962), tri.reshape(-1, 3)
        at = {'POSITION': pa, 'NORMAL': na}
        if 'kp' in me.attributes:                                            # (a flower's heart, a leaf's shade: in its vertices)
            kp = np.empty(nv, np.float32)
            me.attributes['kp'].data.foreach_get('value', kp)
            g = np.where(kp > 1.5, .45, .55 + .45 * np.clip(kp, 0, 1))
            at['COLOR_0'] = acc(np.stack([np.minimum(1, g + .08), g, g, np.ones(nv)], 1).astype(np.float32), 5126, 'VEC4', 34962)
        out = []
        for k in np.unique(mi):
            t = tri[mi == k].ravel()
            ia = acc(t.astype(np.uint16 if nv < 65536 else np.uint32), 5123 if nv < 65536 else 5125, 'SCALAR', 34963)
            m = me.materials[k] if k < len(me.materials) else None
            out.append(({'attributes': at, 'indices': ia}, m.name if m else '-'))
        shared[ob.name] = out
        if tmp:
            bpy.data.meshes.remove(tmp)
        return prims(ob, tone)
    ext = False
    for ob in parts:
        if 'instanced' not in ob:
            meshes.append({'name': ob.name, 'primitives': prims(ob)})
            nodes.append({'name': ob.name, 'mesh': len(meshes) - 1})
            continue
        ext = True
        me = ob.data
        n = len(me.vertices)
        get = lambda k, d, tp, f: (lambda a: (me.attributes[k].data.foreach_get(f, a), a)[1])(np.empty(n * d, tp))
        co = np.empty(n * 3, np.float32)
        me.vertices.foreach_get('co', co)
        co, rot, scl = co.reshape(-1, 3), get('rot', 3, np.float32, 'vector').reshape(-1, 3), get('scl', 3, np.float32, 'vector').reshape(-1, 3)
        tone, pick = get('tone', 1, np.float32, 'value'), get('pick', 1, np.int32, 'value')
        h = rot / 2
        cx, cy, cz = np.cos(h).T
        sx, sy, sz = np.sin(h).T
        q = np.stack([sx * cy * cz - cx * sy * sz, cx * sy * cz + sx * cy * sz, cx * cy * sz - sx * sy * cz, cx * cy * cz + sx * sy * sz], 1)
        q = np.stack([q[:, 0], q[:, 2], -q[:, 1], q[:, 3]], 1)
        if n > most:                                                         # (the web gets fewer sprays or sprigs, each larger: as full, lighter)
            w = np.random.default_rng(1).permutation(n)[:most]
            co, q, scl, tone, pick = co[w], q[w], scl[w] * (n / most) ** .42, tone[w], pick[w]
        q = np.round(q * 32767).astype(np.int16)                             # (a turn on four short integers)
        lev = np.clip((tone * 5).astype(int), 0, 4)
        for k, nm in enumerate(ob['instanced']):
            for t in range(5):
                s = (pick == k) & (lev == t)
                if not s.any():
                    continue
                meshes.append({'name': nm, 'primitives': prims(bpy.data.objects[nm], (t + .5) / 5)})
                at = {'TRANSLATION': acc(yup(co[s]), 5126, 'VEC3'), 'ROTATION': acc(q[s], 5122, 'VEC4', norm=True),
                      'SCALE': acc(scl[s][:, [0, 2, 1]].astype(np.float32), 5126, 'VEC3')}
                nodes.append({'name': '%s_%d_%d' % (ob.name, k, t), 'mesh': len(meshes) - 1, 'extensions': {'EXT_mesh_gpu_instancing': {'attributes': at}}})
    while len(buf) % 4:
        buf.append(0)
    js = {'asset': {'version': '2.0'}, 'scene': 0, 'scenes': [{'nodes': list(range(len(nodes)))}], 'nodes': nodes, 'meshes': meshes, 'materials': mats,
          'accessors': accs, 'bufferViews': views, 'buffers': [{'byteLength': len(buf)}]}
    if ext:
        js['extensionsUsed'] = js['extensionsRequired'] = ['EXT_mesh_gpu_instancing']
    j = json.dumps(js, separators=(',', ':')).encode()
    j += b' ' * (-len(j) % 4)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'wb') as f:
        f.write(struct.pack('<4sII', b'glTF', 2, 28 + len(j) + len(buf)) + struct.pack('<I4s', len(j), b'JSON') + j + struct.pack('<I4s', len(buf), b'BIN\0') + buf)
    print('glb %s %.1f MB' % (path, os.path.getsize(path) / 1e6))



# ------------------------------------------------------------------------------------------------------------- proofs
_quality = kit.quality


def quality(preview=False, samples=None):
    """the kit's settings; a crown needs few bounces (its leaves and petals carry their own glow)"""
    _quality(preview, samples or (None if preview else 26))
    c = bpy.context.scene.cycles
    c.max_bounces, c.diffuse_bounces, c.transmission_bounces = 3, 1, 2


kit.quality = quality


def fine(path, samples=220, border=None):
    """the painting's view for crowns whose touches are two pixels wide: many samples and no denoiser, which would smear them"""
    keep = kit.quality

    def q(preview=False, n=None):
        keep(False, samples)
        c = bpy.context.scene.cycles
        c.use_denoising, c.adaptive_threshold = False, .02
    R = bpy.context.scene.render
    if border:
        x0, y0, x1, y1 = border
        R.use_border, R.border_min_x, R.border_max_x, R.border_min_y, R.border_max_y = True, x0 / kit.W, x1 / kit.W, 1 - y1 / kit.H, 1 - y0 / kit.H
    kit.quality = q
    try:
        kit.shot(path, kit.painting_camera())
    finally:
        kit.quality, R.use_border = keep, False


def pair(front, box, out, k=2, over=(), alpha=None):
    """a crop of a render beside the poster's, enlarged"""
    x0, y0, x1, y1 = box
    a, b = kit.read_png(front)[y0:y1, x0:x1], kit.poster()[y0:y1, x0:x1]
    kit.write_png(out, np.concatenate([a, np.ones((y1 - y0, 4, 3), np.float32), b], 1).repeat(k, 0).repeat(k, 1))


def tree_alpha(path, samples=6, rgba=False):
    """what the painting's eye sees of the objects alone: coverage 0..1 (816, 1456)"""
    sc = bpy.context.scene
    ng, sc.compositing_node_group = sc.compositing_node_group, None
    sc.render.film_transparent = True
    sc.render.image_settings.color_mode = 'RGBA'
    fine(path, samples) if rgba else kit.shot(path, kit.painting_camera(), samples=samples, preview=True)
    img = bpy.data.images.load(os.path.abspath(path), check_existing=False)
    a = np.empty(kit.W * kit.H * 4, np.float32)
    img.pixels.foreach_get(a)
    bpy.data.images.remove(img)
    sc.render.film_transparent, sc.compositing_node_group = False, ng
    sc.render.image_settings.color_mode = 'RGB'
    a = a.reshape(kit.H, kit.W, 4)[::-1].copy()
    return a if rgba else a[..., 3]


# =====================================================================================================================
# the cherry
# =====================================================================================================================
D0 = 55.0
AXIS = np.array([19.6, 55.4])                                                  # the crown's middle
ROOT = np.array([16.4, 55.2, 0.0])
# the painted limbs: poster pixels, metres ahead; the radius at their start and at their end
STROKES = [
    ([(962, 318, 54), (940, 285, 51), (915, 276, 49), (888, 277, 47.5), (868, 284, 46.6), (850, 299, 46), (833, 307, 45.6), (811, 309, 45.3)], (0.19, 0.04)),
    ([(905, 277, 48.5), (888, 290, 47.6), (880, 303, 47.2)], (0.068, 0.024)),
    ([(958, 262, 54), (938, 242, 51), (920, 236, 49.8), (898, 226, 48.6), (874, 229, 48), (856, 234, 47.6)], (0.11, 0.028)),
    ([(926, 262, 49.6), (906, 251, 48.6), (890, 249, 48.2)], (0.062, 0.028)),
    ([(968, 215, 54), (945, 205, 51.5), (925, 193, 50.3), (905, 194, 49.5), (888, 186, 49), (872, 192, 48.6)], (0.087, 0.024)),
    ([(975, 180, 53.5), (960, 163, 51.8), (945, 150, 51), (932, 152, 50.6), (918, 147, 50.2)], (0.087, 0.024)),
    ([(950, 155, 51.4), (943, 144, 51), (931, 139, 50.6)], (0.05, 0.024)),
    ([(1006, 128, 53.5), (996, 104, 52.6), (984, 94, 52), (972, 88, 51.6)], (0.081, 0.024)),
    ([(996, 104, 52.6), (1002, 88, 52.2), (1012, 82, 52)], (0.05, 0.024)),
    ([(990, 98, 52.3), (988, 84, 52.1), (980, 76, 52)], (0.037, 0.02)),
    ([(965, 352, 54), (940, 340, 51), (918, 335, 49.6), (900, 332, 48.8), (888, 322, 48.3)], (0.11, 0.032)),
    ([(968, 440, 54), (945, 425, 51), (925, 410, 49.5), (905, 398, 48.3), (880, 384, 47.2), (862, 370, 46.6), (842, 361, 46.1)], (0.15, 0.032)),
    ([(925, 410, 49.5), (910, 419, 48.6), (890, 418, 47.8), (870, 424, 47.2)], (0.068, 0.024)),
    ([(958, 462, 54), (930, 440, 50.5), (902, 436, 48.8), (874, 441, 47.3), (845, 440, 46.4), (815, 450, 45.7), (784, 458, 45.2)], (0.14, 0.024)),
    ([(945, 388, 51), (932, 372, 49.8), (915, 362, 49), (900, 366, 48.5)], (0.074, 0.024)),
]
LEADERS = [
    ([(15.4, 54.2, 8.4), (13.8, 53.6, 13.5), (13.9, 53.4, 19.5), (15.3, 53.6, 25.0), (16.6, 54.0, 30.0)], .46),
    ([(19.3, 55.7, 8.2), (23.4, 56.7, 11.8), (27.0, 57.3, 16.0), (29.0, 57.0, 21.0), (29.0, 56.5, 25.5)], .48),
    ([(17.0, 57.6, 8.0), (17.6, 62.2, 12.0), (19.4, 66.0, 17.0), (21.4, 67.4, 22.0)], .42),
    ([(18.2, 53.3, 8.0), (20.8, 49.6, 11.6), (22.8, 47.0, 16.0), (23.8, 46.4, 20.5)], .40),
    ([(18.2, 55.6, 9.8), (20.4, 56.5, 14.5), (21.0, 55.4, 19.5), (23.2, 55.0, 24.5), (23.6, 56.0, 29.0)], .38),
]
PROFILE = [(6, 13.0), (10, 17.2), (16, 18.2), (21, 17.0), (25, 14.4), (28, 12.6), (30.5, 9.2), (32.5, 3.6)]  # the crown's reach at each height


def painted():
    """(the painted crown, what the street hides): two masks in poster pixels. fuji_tree and fuji_front lie at column 376
    (street.js), fuji_aux at 320."""
    vis = np.zeros((kit.H, kit.W), bool)
    for n in ('fuji_tree.webp', 'fuji_front.webp'):
        a = load(n)[:640, :, 3] > .5
        if 'front' in n:
            a[:, :460] = False                                                  # (its left part is the mountain's edge)
        vis[66:706, 376:1016] |= a
    vis[66:706, 320:1016] |= load('fuji_aux.webp')[:640, :, 0] > .99
    city = load('layer_city_off.webp')[..., 3] > .5
    return vis & ~city, city


def flower(seed=0, size=.09, part=0.0):
    """one cherry blossom, its face +Z, on the origin: five notched, cupped petals, a deeper heart, stamens, a calyx.
    (vertices, faces, petal coordinate: 0 heart .. 1 rim, 2 stamen, 3 calyx and pedicel)"""
    r = np.random.default_rng(seed)
    V, T, K = [], [], []
    cup = r.uniform(.15, .55) + part
    for i in range(5):
        a = i * 2 * np.pi / 5 + r.normal(0, .07)
        L = size * .5 * r.uniform(.9, 1.1)
        wd = L * r.uniform(.60, .70)
        tl = cup + r.normal(0, .10)
        pts = [(.07, 0, 0), (.45, -.80, .03), (.45, .80, .03), (.55, 0, -.05), (.92, -.62, .02), (.92, .62, .02), (.86, 0, -.02)]
        ca, sa, b = math.cos(a), math.sin(a), len(V)
        for x, y, z in pts:
            x, y, z = x * L, y * wd, z * L
            x, z = x * math.cos(tl * x / L), z + x * math.sin(tl * (.4 + .6 * x / L))
            V.append((x * ca - y * sa, x * sa + y * ca, z))
        K += [0, .5, .5, .5, 1, 1, .9]
        T += [(b, b + 1, b + 3), (b, b + 3, b + 2), (b + 1, b + 4, b + 3), (b + 3, b + 5, b + 2), (b + 3, b + 4, b + 6), (b + 3, b + 6, b + 5)]
    for i in range(7):                                                          # stamens: thin blades with a yellow tip
        a, q = r.uniform(0, 6.3), r.uniform(.10, .26) * size
        b, h = len(V), size * r.uniform(.16, .26)
        w = size * .022
        t = (q * math.cos(a), q * math.sin(a), h)
        V += [(0, 0, 0), (t[0] - w, t[1], h), (t[0] + w, t[1], h), (t[0], t[1] + w, h + 2 * w)]
        K += [1.9, 2, 2, 2]
        T += [(b, b + 1, b + 2), (b + 1, b + 2, b + 3)]
    return np.array(V), np.array(T), np.array(K, float)


def bud(size=.03):
    V = np.array([(0, 0, -.5), (.35, 0, .1), (-.18, .3, .1), (-.18, -.3, .1), (0, 0, .75)]) * size
    T = np.array([(0, 2, 1), (0, 3, 2), (0, 1, 3), (1, 2, 4), (2, 3, 4), (3, 1, 4)])
    return V, T, np.array([3, .6, .6, .6, .9.__float__()])


def spray(name, n, mat, seed, reach=.078, size=.070, spread=1.3, buds=1, leaves=0):
    """an umbel: n flowers, each on its pedicel, from one point of the twig, facing every way outwards"""
    r = np.random.default_rng(seed)
    Vs, Ts, Ks, base = [], [], [], 0
    for i in range(n + buds):
        th = spread * math.sqrt(r.uniform(.02, 1)) * r.uniform(.8, 1.15)
        ph = i * 2.4 + r.normal(0, .5)
        d = np.array([math.sin(th) * math.cos(ph), math.sin(th) * math.sin(ph), math.cos(th)])
        L = reach * r.uniform(.55, 1.25)
        isb = i >= n
        V, T, K = bud(size * .42) if isb else flower(seed * 31 + i, size * r.uniform(.74, 1.14), part=r.uniform(-.1, .25))
        f = unit(d + r.normal(0, .35, 3))
        x = unit(np.cross(f, [.3, .5, .8]))
        V = V @ np.array([x, np.cross(f, x), f]) + d * L
        # the pedicel: a three-sided thread
        u = unit(np.cross(d, [.2, .9, .4]))
        w = np.cross(d, u)
        ring = [(math.cos(q) * u + math.sin(q) * w) * size * .022 for q in (0, 2.1, 4.2)]
        mid = d * L * .5 + np.array([0, 0, -.06]) * L
        pv = np.array([c + o for c in (np.zeros(3), mid, d * L) for o in ring])
        pt = np.array([(a + k * 3, (a + 1) % 3 + k * 3, a + 3 + k * 3) for k in range(2) for a in range(3)]
                      + [((a + 1) % 3 + k * 3, (a + 1) % 3 + 3 + k * 3, a + 3 + k * 3) for k in range(2) for a in range(3)])
        for v, t, k in ((V, T, K), (pv, pt, np.full(9, 3.0))):
            Vs.append(v)
            Ts.append(t + base)
            Ks.append(k)
            base += len(v)
    for i in range(leaves):                                                     # young bronze leaves, still folded
        a, e = r.uniform(0, 6.28), r.uniform(.5, 1.1)
        d = np.array([math.cos(a) * math.sin(e), math.sin(a) * math.sin(e), math.cos(e)])
        w = unit(np.cross(d, [0, 0, 1.0]))
        L = size * r.uniform(1.0, 1.6)
        v = np.array([d * 0, d * L * .45 - w * L * .17, d * L * .45 + w * L * .17, d * L * .5 - np.cross(w, d) * L * .08, d * L])
        Vs.append(v)
        Ts.append(np.array([(0, 1, 3), (0, 3, 2), (1, 4, 3), (3, 4, 2)]) + base)
        Ks.append(np.full(5, 4.0))
        base += 5
    return mesh(name, np.vstack(Vs), [np.vstack(Ts)], [mat], {'kp': np.concatenate(Ks)}, smooth=False)


# the blossom's tones, from the hollow of the crown to the light: what the painting shows
TONES = [(0.00, '#523258'), (.22, '#6a4066'), (.45, '#8c5074'), (.66, '#b96482'), (.84, '#e07888'), (1.0, '#f48e90')]


def blossom_mat(name='cherry_blossom'):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.node_tree.nodes.clear()
    g = kit.Nodes(m.node_tree)
    tone = g.n('ShaderNodeAttribute', attribute_name='tone', attribute_type='INSTANCER').outputs['Fac']
    kp = g.n('ShaderNodeAttribute', attribute_name='kp').outputs['Fac']
    c = g.ramp(tone, [(p, kit.hexcol(h)) for p, h in TONES])
    zz = g.sep(g.n('ShaderNodeNewGeometry').outputs['Position'])[2]              # (coral low down, where the sky burns; mauve at the top)
    c = g.mix(1.0, c, g.mix(g.step(zz, 9.0, 27.0), (1.12, .97, .90), (.90, .93, 1.02)), 'MULTIPLY')
    c = g.mix(1.0, c, g.ramp(kp, [(0.0, (.62, .30, .42)), (.22, (.84, .66, .74)), (.50, (.98, .92, .94)), (1.0, (1.16, 1.14, 1.10))]), 'MULTIPLY')
    c = g.mix(g.m('GREATER_THAN', kp, 1.5), c, g.mix(g.m('GREATER_THAN', kp, 1.95), kit.hexcol('#8a3a50'), kit.hexcol('#c98078')))
    c = g.mix(g.m('GREATER_THAN', kp, 2.5), c, kit.hexcol('#5a2c3c'))
    c = g.mix(g.m('GREATER_THAN', kp, 3.5), c, g.mix(tone, kit.hexcol('#3c2030'), kit.hexcol('#a85c4c')))
    col = g.mix(1.0, c, (.82, .98, 1.14), 'MULTIPLY')
    di = g.n('ShaderNodeBsdfDiffuse', {'Color': col})
    tr = g.n('ShaderNodeBsdfTranslucent', {'Color': g.mix(1.0, col, (1.05, .95, 1.0), 'MULTIPLY')})
    mx = g.n('ShaderNodeMixShader', {0: .55, 1: di.outputs[0], 2: tr.outputs[0]})
    # the light that comes through a crown of petals from the whole glowing sky, which a few bounces cannot carry
    # and the petals seen against the sun glow: the more one looks towards it, the warmer
    to = g.v('DOT_PRODUCT', g.n('ShaderNodeNewGeometry').outputs['Incoming'], tuple(-v for v in unit(np.array([.62, 1.0, .22]))))
    to = g.m('POWER', g.m('MAXIMUM', to, 0.0), 2.0)
    glow = g.m('MULTIPLY', to, g.m('MULTIPLY', tone, GLOW))
    em = g.n('ShaderNodeEmission', {'Color': g.mix(g.m('MULTIPLY', to, .5), c, g.mix(1.0, c, (1.25, .80, .74), 'MULTIPLY')), 'Strength': g.m('ADD', EMIT, glow)})
    ad = g.n('ShaderNodeAddShader', {0: mx.outputs[0], 1: em.outputs[0]})
    m.cycles.emission_sampling = 'NONE'                                          # (a faint glow, not a hundred thousand lamps to sample)
    g.nt.links.new(ad.outputs[0], g.n('ShaderNodeOutputMaterial').inputs[0])
    return m


EMIT, GLOW = .62, .55


def bark_mat(name='cherry_bark', high=None, dark='#46323c', light='#8f7280', lenticel='#a87c78', moss=.0, twig=False, cracked=0.0):
    """a cherry's bark: a satin skin with horizontal lenticels and peeling bands; on the old wood, cracks and grey plates"""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.node_tree.nodes.clear()
    g = kit.Nodes(m.node_tree)
    k = g.n('ShaderNodeAttribute', attribute_name='bk').outputs['Vector']
    r = g.n('ShaderNodeAttribute', attribute_name='br').outputs['Fac']
    old = g.step(r, .18, .75)
    if twig:
        c, rough, h = g.mix(g.noise(k, 9, 3), kit.hexcol(dark), kit.hexcol(light)), .7, None
    else:
        big = g.noise(k, 1.7, 4, .6)
        fine = g.noise(k, 26, 5, .65)
        band = g.noise(g.v('MULTIPLY', k, (.55, .55, 5.5)), 1.0, 6, .6, .5)          # rings round the limb, where the skin peels
        bands = g.step(band, .50, .58)
        ln = g.noise(g.v('MULTIPLY', k, (4.2, 4.2, 34)), 1.0, 2, .5, .2)
        lent = g.step(ln, .615, .665)                                                # the lenticels: short dashes across
        cr = g.noise(g.v('MULTIPLY', k, (9, 9, 1.5)), 1.0, 6, .68, .9)
        crack = g.m('MULTIPLY', g.step(g.m('ABSOLUTE', g.m('SUBTRACT', cr, .5)), .035, .0), g.m('MAXIMUM', g.m('MULTIPLY', old, g.step(big, .40, .58)), cracked))
        c = g.mix(g.step(big, .30, .72), kit.hexcol(dark), kit.hexcol(light))
        c = g.mix(g.m('MULTIPLY', bands, .55 * (1 - cracked)), c, g.mix(fine, kit.hexcol('#54323a'), kit.hexcol('#a87472')))
        c = g.v('SCALE', c, g.step(fine, .2, .8, .72, 1.25))
        c = g.mix(g.m('MULTIPLY', lent, .75 * (1 - cracked)), c, kit.hexcol(lenticel))
        c = g.mix(g.m('MULTIPLY', crack, .9), c, (.006, .004, .006))
        if moss:
            geo = g.n('ShaderNodeNewGeometry')
            nx, ny, nz = g.sep(geo.outputs['Normal'])[:3]
            zz = g.sep(geo.outputs['Position'])[2]
            mo = g.m('ADD', g.noise(k, 2.6, 6, .72), g.m('MULTIPLY', g.m('ADD', nz, g.m('MULTIPLY', ny, .35)), .17))
            mo = g.m('MULTIPLY', g.step(mo, .58, .70), g.step(zz, 7.0, .3))
            c = g.mix(g.m('MULTIPLY', mo, moss), c, g.mix(fine, kit.hexcol('#23301f'), kit.hexcol('#5d6b3a')))
        rough = g.m('ADD', .52, g.m('MULTIPLY', fine, .3))
        h = g.m('ADD', g.m('MULTIPLY', lent, .5 * (1 - cracked)), g.m('ADD', g.m('MULTIPLY', bands, .8 * (1 - cracked)), g.m('SUBTRACT', g.m('MULTIPLY', fine, .7), g.m('MULTIPLY', crack, 2.6))))
    if high:                                                                    # (up in the crown the wood is nearly black, as painted)
        zz = g.sep(g.n('ShaderNodeNewGeometry').outputs['Position'])[2]
        c = g.mix(g.step(zz, *high[1:]), c, g.v('MULTIPLY', c, high[0]))
    b = g.n('ShaderNodeBsdfPrincipled', {'Base Color': c, 'Roughness': rough, 'Specular IOR Level': .35})
    if h is not None:
        g.set(b.inputs['Normal'], g.n('ShaderNodeBump', {'Strength': .75, 'Distance': .03, 'Height': h}).outputs[0])
    g.nt.links.new(b.outputs[0], g.n('ShaderNodeOutputMaterial').inputs[0])
    return m


def trunk(sk, path, R, name, mat, coll, lobes=7, seed=0, flare=1.0, ground=0.0, u=1.0, burls=4):
    """the trunk as one skin: flutes that open into roots at its foot, burls, a twist"""
    Z = spline(np.c_[(np.array(path) - [0, 0, ground]) * u, np.array(R) * u], .07)
    P, r = Z[:, :3], Z[:, 3]
    sides = 168
    V, Q, K, O = tube(P, r, sides, twist=.05)
    th = np.tile(np.linspace(0, 2 * np.pi, sides, endpoint=False), len(P))
    z = np.repeat(P[:, 2], sides)
    rr = np.repeat(r, sides)
    rg = np.random.default_rng(seed)
    w = np.zeros_like(th)
    for i in range(lobes):                                                      # the buttresses, each ending in a root
        a = 2 * np.pi * (i + rg.uniform(-.28, .28)) / lobes
        d = np.angle(np.exp(1j * (th - a - .12 * z)))
        w = w + rg.uniform(.75, 1.2) * np.exp(-(d / rg.uniform(.20, .30)) ** 2)
    f = np.exp(-np.maximum(z, 0) / .75)
    g = flare * (.28 * f + .95 * w * f ** 1.5 + .13 * w * np.exp(-z / 3.0))
    c = np.c_[np.cos(th) * 1.5, np.sin(th) * 1.5, z * .35]
    g = g + .15 * gnoise(c * 1.2, seed) + .10 * gnoise(np.c_[np.cos(th) * 3.2, np.sin(th) * 3.2, z * .5], seed + 1)
    g = g + .055 * gnoise(np.c_[np.cos(th) * 7, np.sin(th) * 7, z * 1.1], seed + 2) + .018 * fbm(np.c_[np.cos(th) * 13, np.sin(th) * 13, z * 5], 3, seed + 3)
    for _ in range(burls):
        a, h, q = rg.uniform(0, 6.28), rg.uniform(1.0, 4.2), rg.uniform(.22, .38)
        d = np.angle(np.exp(1j * (th - a)))
        e = (d * rr) ** 2 + (z - h) ** 2
        g = g + .24 * np.exp(-e / q ** 2) - .17 * np.exp(-e / (q * .33) ** 2)
    O2 = O.copy()
    O2[:, 2] *= np.clip(z / 1.2, 0, 1)
    V = V + unit(O2) * (g * rr)[:, None]
    return mesh(name, V / u + [0, 0, ground], [Q], [mat], {'bk': K, 'br': rr}, coll=coll)


def roots(name, at, R, mat, coll, n=9, reach=5.0, seed=0, lift=.0, u=1.0):
    """the roots that run over the ground from the trunk's foot, sinking in it, forking once"""
    rg = np.random.default_rng(seed)
    Vs, Qs, Ks, Rs, base = [], [], [], [], 0
    R, reach, lift, at, gz = R * u, reach * u, lift * u, np.array(at, float) * u, at[2]
    for i in range(n):
        a = 2 * np.pi * (i + rg.uniform(-.3, .3)) / n
        L = reach * rg.uniform(.5, 1.05)
        r0 = R * rg.uniform(.20, .34)
        t = np.linspace(0, 1, max(8, int(L / .09)))
        an = a + .55 * gnoise(np.c_[t * 2.2, np.full_like(t, i * 3.7), t * 0], seed) * t + rg.normal(0, .35) * t * t
        d = R * .75 + L * t
        r = r0 * (1 - t) ** .75 + .012
        P = np.c_[at[0] + np.cos(an) * d, at[1] + np.sin(an) * d, lift + r * .55 - r0 * .5 * t + .10 * gnoise(np.c_[t * 5, np.full_like(t, i * 1.3), t], seed + 5) * (r / r0) + .30 * R * np.exp(-t * 9)]
        runs = [(P, r)]
        if L > reach * .6:
            k = int(len(P) * rg.uniform(.35, .55))
            q = np.linspace(0, 1, max(8, int(L * .5 / .09)))
            b = an[k] + rg.choice([-1, 1]) * (.5 + .4 * q)
            p2 = np.c_[P[k, 0] + np.cos(b) * q * L * .42, P[k, 1] + np.sin(b) * q * L * .42, P[k, 2] - r0 * .4 * q]
            runs.append((p2, r[k] * .8 * (1 - q) ** .8 + .01))
        for p, rr in runs:
            V, Q, K, O = tube(p, rr, 22)
            e = np.repeat(rr, 22)
            V = V + O * (e * (.22 * gnoise(V * 3.1, seed + 8) + .10 * gnoise(V * 9, seed + 9)))[:, None]
            V[:, 2] = np.maximum(V[:, 2], .002)
            Vs.append(V)
            Qs.append(Q + base)
            Ks.append(K)
            Rs.append(e + .25)
            base += len(V)
    return mesh(name, np.vstack(Vs) / u + [0, 0, gz], [np.vstack(Qs)], [mat], {'bk': np.vstack(Ks), 'br': np.concatenate(Rs)}, coll=coll)


def mound(at, rad, h, seed=0):
    """the height of the bed of earth under the tree, for points (n, 2)"""
    def z(p):
        q = p - np.array(at[:2])
        d = np.linalg.norm(q, axis=1)
        a = np.arctan2(q[:, 1], q[:, 0])
        e = rad * (1 + .10 * gnoise(np.c_[np.cos(a) * 1.6, np.sin(a) * 1.6, a * 0], seed + 1))
        k = np.clip(1 - d / e, 0, 1)
        b = h * (1 - (1 - k) ** 3) * (.85 + .15 * k)
        return b + np.clip(k * 6, 0, 1) * (.035 * gnoise(np.c_[p * 1.3, d * 0], seed + 2) + .014 * gnoise(np.c_[p * 5, d * 0], seed + 3))
    return z


def bed(name, at, rad, zf, mat, coll, lift=0.0, rings=70, seg=160, inner=0.0):
    t = np.linspace(inner / rad, 1.14, rings)
    a = np.linspace(0, 2 * np.pi, seg, endpoint=False)
    p = np.array(at[:2]) + np.stack([np.cos(a)[None] * t[:, None] * rad, np.sin(a)[None] * t[:, None] * rad], -1).reshape(-1, 2)
    z = zf(p)
    V = np.c_[p, np.maximum(z, 0) + lift * np.clip(z / .05, 0, 1)]
    i, j = np.meshgrid(np.arange(rings - 1), np.arange(seg), indexing='ij')
    k = (j + 1) % seg
    Q = np.stack([i * seg + j, (i + 1) * seg + j, (i + 1) * seg + k, i * seg + k], -1).reshape(-1, 4)
    Q = Q[z[Q].max(1) > 0]                                                     # (nothing beyond the bed's edge)
    return mesh(name, V, [Q], [mat], coll=coll)


def petal(name, mat, size=.045, seed=0):
    """one fallen petal, curled, lying flat"""
    r = np.random.default_rng(seed)
    c = r.uniform(.1, .5)
    V = np.array([(-.5, 0, .02), (0, -.36, c * .30), (0, .36, c * .36), (.05, 0, 0), (.5, -.22, c * .22), (.5, .22, c * .12), (.42, 0, .04)]) * size * 1.25
    V[:, 2] += .002
    T = np.array([(0, 1, 3), (0, 3, 2), (1, 4, 3), (3, 5, 2), (3, 4, 6), (3, 6, 5)])
    return mesh(name, V, [T], [mat], {'kp': np.array([0, .5, .5, .5, 1, 1, .9])}, smooth=False)


def grass(name, mat, seed=0, n=13, h=.20):
    r = np.random.default_rng(seed)
    V, T = [], []
    for i in range(n):
        a, L = r.uniform(0, 6.28), h * r.uniform(.5, 1.2)
        o = np.array([r.normal(0, .03), r.normal(0, .03), 0])
        d, s = np.array([math.cos(a), math.sin(a), 0]), np.array([-math.sin(a), math.cos(a), 0]) * .005
        b, k = len(V), r.uniform(.2, .8)
        V += [o - s, o + s, o + d * L * .25 * k + [0, 0, L * .6] - s * .8, o + d * L * .25 * k + [0, 0, L * .6] + s * .8, o + d * L * .8 * k + [0, 0, L]]
        T += [(b, b + 1, b + 3), (b, b + 3, b + 2), (b + 2, b + 3, b + 4)]
    return mesh(name, np.array(V), [np.array(T)], [mat], smooth=False)


def snow_mat(name, k=1.0, cool=False):
    """snow at dusk: lavender, rose where the sky reaches it"""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.node_tree.nodes.clear()
    g = kit.Nodes(m.node_tree)
    p = g.n('ShaderNodeNewGeometry').outputs['Position']
    f = g.noise(p, 9, 5, .7)
    nz = g.sep(g.n('ShaderNodeNewGeometry').outputs['Normal'])[2]
    up = g.step(g.m('ADD', nz, g.m('MULTIPLY', g.m('SUBTRACT', f, .5), .5)), -.05, .60)         # (rose where it looks at the sky, lavender in its own shade)
    hi, lo = (tuple(kit.display_to_scene(kit.lin_to_srgb(kit.hexcol(h)))) for h in (('#ffcabc', '#947099') if not cool else ('#e6b4bc', '#806a9c')))   # (the painted snow's two colours)
    b = g.n('ShaderNodeBsdfPrincipled', {'Base Color': g.mix(up, (.30 * k, .20 * k, .30 * k), (.62 * k, .36 * k, .32 * k) if not cool else (.50 * k, .40 * k, .50 * k)), 'Roughness': .62,
                                         'Emission Color': g.mix(up, lo, hi), 'Emission Strength': .62 * k})
    g.set(b.inputs['Normal'], g.n('ShaderNodeBump', {'Strength': .3, 'Distance': .02, 'Height': f}).outputs[0])
    m.cycles.emission_sampling = 'NONE'
    g.nt.links.new(b.outputs[0], g.n('ShaderNodeOutputMaterial').inputs[0])
    return m


def snow_on_wood(sk, name, mat, coll, least=.03, seed=0, u=1.0):
    """a ridge of snow on the top of every limb that lies flat enough, broken where it slid off"""
    Vs, Qs, base = [], [], 0
    sec = np.array([(-1, .25), (-.92, .62), (-.55, 1.0), (0, 1.12), (.55, 1.0), (.92, .62), (1, .25)])
    for c in sk.chains:
        R = sk.R[c] * u
        if len(c) < 4 or R.max() < least:
            continue
        n = int((R >= least * .7).sum())
        if n < 4:
            continue
        Z = spline(np.c_[sk.P[c[:n]] * u, R[:n]], .16)
        P, r = Z[:, :3], Z[:, 3]
        T = unit(np.gradient(P, axis=0))
        flat = np.sqrt(np.maximum(0, 1 - T[:, 2] ** 2))
        side = unit(np.cross(T, [0, 0, 1.0]))
        up = np.cross(side, T)
        k = np.clip((flat - .45) / .3, 0, 1) * np.clip(.8 + 2.4 * gnoise(P * 1.6, seed), 0, 1)
        k *= np.minimum(1, np.minimum(np.arange(len(P)), np.arange(len(P))[::-1]) / 2)
        th = (.030 + .17 * r) * k
        w = r * .88 * (.35 + .65 * k)
        V = P[:, None] + side[:, None] * (sec[None, :, :1] * w[:, None, None]) + up[:, None] * ((r * .45)[:, None] + (sec[:, 1][None] * (r * .45 + th)[:, None]))[..., None]
        V = V.reshape(-1, 3)
        V[:, 2] += .012 * gnoise(V * 6, seed + 1)
        m = len(sec)
        i, j = np.meshgrid(np.arange(len(P) - 1), np.arange(m - 1), indexing='ij')
        Q = np.stack([i * m + j, i * m + j + 1, (i + 1) * m + j + 1, (i + 1) * m + j], -1).reshape(-1, 4)
        on = np.repeat(k[:-1] * k[1:] > .02, m - 1)
        Vs.append(V)
        Qs.append(Q[on] + base)
        base += len(V)
    return mesh(name, np.vstack(Vs) / u, [np.vstack(Qs)], [mat], coll=coll)


def clump(name, mat, seed=0, size=.16, flat=.5):
    """a small cushion of snow, uneven, flat underneath"""
    import bmesh
    b = bmesh.new()
    bmesh.ops.create_icosphere(b, subdivisions=3, radius=1)
    V = np.array([v.co[:] for v in b.verts])
    T = np.array([[v.index for v in f.verts] for f in b.faces])
    b.free()
    V = V * (1 + .55 * gnoise(V * 1.3 + seed * 7, seed) + .34 * gnoise(V * 3.1, seed + 2) + .16 * gnoise(V * 6.5, seed + 3))[:, None]
    V[:, 2] = np.where(V[:, 2] < 0, V[:, 2] * .25, V[:, 2] * flat * 1.3)
    return mesh(name, V * size, [T], [mat])


def carve(vis, hid):
    """where blossom may be seen: the painted crown, or behind the street (a dome there)"""
    yy, xx = np.mgrid[0:kit.H, 0:kit.W]
    dome = (xx > 790) & (yy > 62 + np.maximum(0, xx - 1130) ** 2 / 420)
    return vis | (hid & dome)


def drawn(rng, vis):
    """the painted limbs with their gnarls and their forks: [(points (column, row, depth), (radius at the start, at the end))]"""
    out = []
    for n, (pts, (a, b)) in enumerate(STROKES):
        L = spline(np.array(pts, float), 2.0)
        w = np.minimum(1, np.arange(len(L)) / 5)
        L[:, 0] += 1.8 * gnoise(L * [.11, .11, 0] + n * 5.3, 51) * w
        L[:, 1] += (3.4 * gnoise(L * [.055, .055, 0] + n * 3.1, 52) + 1.3 * gnoise(L * [.21, .21, 0] + n, 53)) * w
        a, b = a * .95, b * .85
        L = L[:-2]                                                             # (its tip stays in the flowers)
        ij = np.clip(np.round(L[:, 1::-1]).astype(int), 0, [kit.H - 1, kit.W - 1])
        inn = dilate(vis, 1)[ij[:, 0], ij[:, 1]] | (L[:, 0] > 940)
        last = len(L) if inn.all() else max(6, int(inn.argmin()))               # (its gnarls do not take it out of the crown)
        L = L[:last]
        out.append((L, (a, b)))
        side = rng.choice([-1, 1])
        i = int(rng.integers(3, 5))
        while i < len(L) - 3:
            d = unit(L[i + 2, :2] - L[i - 2, :2])
            an = side * rng.uniform(.45, .85)
            d = np.array([d[0] * math.cos(an) - d[1] * math.sin(an), d[0] * math.sin(an) + d[1] * math.cos(an)])
            m = rng.uniform(10, 30) * (1 - .35 * i / len(L))
            t = np.linspace(0, 1, 7)
            q = L[i, :2] + np.outer(t * m, d) + np.outer(t * t * m * .35, [-.45, -.5 * side * np.sign(d[1] + 1e-6)])
            q += np.c_[gnoise(np.c_[t * 3, t * 0 + i, t * 0 + n], 54), gnoise(np.c_[t * 3, t * 0 + i, t * 0 + n], 55)] * 2.6 * t[:, None]
            ij = np.clip(np.round(q[:, ::-1]).astype(int), 0, [kit.H - 1, kit.W - 1])
            k = int(vis[ij[:, 0], ij[:, 1]].argmin()) or 7
            if k >= 4:
                ra = (a + (b - a) * i / len(L)) * .62
                f = np.c_[q[:k], np.full(k, L[i, 2] - .05) - .3 * t[:k]]
                out.append((f, (max(ra, .03), .016)))
                if m > 15 and k > 5:                                            # (a fork of the fork)
                    e, sg = unit(q[4] - q[2]), -side * rng.uniform(.6, 1.0)
                    e = np.array([e[0] * math.cos(sg) - e[1] * math.sin(sg), e[0] * math.sin(sg) + e[1] * math.cos(sg)])
                    h = q[3] + np.outer(np.linspace(0, 1, 5) * m * .5, e) + np.c_[np.zeros(5), -2 * np.linspace(0, 1, 5) ** 2]
                    ij = np.clip(np.round(h[:, ::-1]).astype(int), 0, [kit.H - 1, kit.W - 1])
                    if vis[ij[:, 0], ij[:, 1]].all():
                        out.append((np.c_[h, np.full(5, f[3, 2] - .05)], (max(ra * .6, .022), .012)))
            side = -side
            i += int(rng.integers(3, 5))
    return out


def crown(rng, may, sk, trunk_ids, lead, tops, strokes):
    """the limbs, then the attractors: points in flattened pads along each limb"""
    pads, used = [], []

    def pad(path, t0=.35, w=1.0):
        n = len(path)
        for k in range(n):
            t = k / (n - 1)
            if t < t0:
                continue
            s = math.sin(math.pi * min(1, .28 + .50 * (t - t0) / (1 - t0))) ** .7      # (wide fans to their very end)
            pads.append((path[k] + np.array([0, 0, .35]), 3.5 * s * w, 1.35 * s * w))

    def join(q):
        """the leader's node from which a limb leaves towards q: lower than it, on the near side"""
        L = np.array([sk.p[i] for i in lead])
        d = np.linalg.norm((L - q) * [1, 1, 1.0], axis=1) + 6 * np.maximum(0, L[:, 2] - q[2] + 1.2)
        for u_ in used:                                                         # (never two limbs from one place)
            d = d + 3.5 * np.maximum(0, 1 - np.linalg.norm(L - u_, axis=1) / 1.1)
        j = int(d.argmin())
        used.append(L[j])
        return lead[j]
    for pts, fl in strokes:
        P = np.array([kit.on_depth(*q) for q in pts])
        m = spline(P, .22)
        # a stroke that starts on another one is its branch; else it comes from a leader
        near = sk.nearest(P[0])
        if np.linalg.norm(sk.p[near] - P[0]) > .5:
            near = join(P[0])
            a = sk.p[near]
            m = spline(np.vstack([a, a * .45 + P[0] * .55 + [0, 0, -.5], P]), .4)[1:]
        sk.chain(m, near, fl)
        pad(m, .25, .8)
    for m in tops:
        pad(m, .62, 1.1)
    N = 54
    for i in range(N):
        if True:
            a = i * 2.39996 + rng.normal(0, .25)
            h = 9.4 + 22.0 * ((i + .5) / N) ** .92 + rng.uniform(-1.3, 1.3)
            reach = np.interp(h, *zip(*PROFILE)) * rng.uniform(.74, 1.06)
            e = np.array([math.cos(a), math.sin(a) * .93])
            tip = np.r_[AXIS + e * reach, h - rng.uniform(-.06, .20) * reach]
            s = join(np.r_[AXIS + e * reach * .30, h - .34 * reach])
            p0 = sk.p[s]
            side = np.array([-e[1], e[0]]) * rng.normal(0, .09) * reach
            mid = lambda t, up: np.r_[p0[:2] * (1 - t) + tip[:2] * t + side * math.sin(math.pi * t * 1.3), p0[2] + (tip[2] - p0[2]) * math.sin(math.pi / 2 * t) ** .85 + up]
            lift = .05 * reach
            m = spline([p0, mid(.28, lift * .5), mid(.55, lift), mid(.8, lift * .75), tip], .4)
            m[:, 2] -= (.085 if h > 11 else .03) * reach * np.clip((np.linspace(0, 1, len(m)) - .6) / .4, 0, 1) ** 1.6   # (their ends hang)
            m[1:] += (.34 * noise3(m[1:] * .55, 40 + i) + .10 * noise3(m[1:] * 1.7, 90 + i)) * np.minimum(1, np.arange(1, len(m)) / 6)[:, None]
            m[3:, 2] = np.maximum(m[3:, 2], 7.8 + .25 * gnoise(m[3:] * .6, 3))
            ok = look(may, m[1:], True) if math.cos(a) < .1 else np.ones(len(m) - 1, bool)
            cut = len(m) if ok.all() else max(4, int(np.argmin(ok)) + 1)
            m = m[:cut]
            sk.chain(m[1:], s, (.11 + reach * .005, .014))
            pad(m, .38, rng.uniform(.95, 1.25))
    A = []
    for c, r, h in pads:
        n = rng.poisson(.62 * r * r * h * 4.2)
        d = unit(rng.normal(size=(n, 3))) * rng.uniform(0, 1, (n, 1)) ** (1 / 2.4)
        A.append(c + d * [r, r, h])
    A = np.vstack(A)
    A = A[look(may, A, True) & (A[:, 2] > 7.2) & (A[:, 2] < 31.4 - .032 * ((A[:, 0] - 18.5) ** 2 + (A[:, 1] - 54.5) ** 2))]   # (a round top)
    return A, pads


def target(collection, name):
    """the collection to build in: the one given, or a new one in the scene"""
    if collection is None:
        collection = bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(collection)
    return collection


def build(collection=None, seed=4, density=3.3, log=True):
    """the street's contract: the tree and its hidden *_snow_* objects, put in `collection` and nowhere else"""
    rng = np.random.default_rng(seed)
    coll = target(collection, 'cherry')
    vis, hid = painted()
    may = carve(vis, hid)
    tight = may.copy()
    may_p = dilate(may, 1)
    # ---- the trunk, the four great limbs
    sk = Skeleton()
    fork = np.array([17.25, 55.35, 5.5])
    tp = spline([ROOT + [0, 0, .0], ROOT + [.05, 0, 1.0], ROOT + [.35, .05, 2.8], fork], .35)
    ids = sk.chain(tp, -1, (1.42, .80))
    lead, tops = [], []
    for k, (L, fl) in enumerate(LEADERS):
        b0 = (-1, -7, -3, -5, -1)[k]                                            # (they leave the trunk one above the other)
        m = spline([sk.p[ids[b0 - 4]], sk.p[ids[b0 - 2]], sk.p[ids[b0]]] + L, .4)      # (they run up inside it before they part: no lip)
        m = m[int(np.linalg.norm(m - sk.p[ids[b0]], axis=1).argmin()):]
        m[3:] += .30 * noise3(m[3:] * .33, 70 + k)
        q = sk.chain(m[1:], ids[b0], (fl, .03))
        lead += q[9:]
        tops.append(m)
    strokes = drawn(rng, vis)
    A, pads = crown(rng, may, sk, ids, lead, tops, strokes)
    gx, gy = np.meshgrid(np.arange(770, 1010, 8), np.arange(70, 480, 8))           # (a far side to it, so that no sky comes through its heart)
    g = np.c_[gx.ravel(), gy.ravel()]
    heart = ~dilate(~(vis | hid), 7)
    g = g[heart[g[:, 1], g[:, 0]]]
    A = np.vstack([A] + [np.array([kit.on_depth(x, y, d) for (x, y), d in zip(g + rng.uniform(-4, 4, g.shape), rng.uniform(52, np.where(g[:, 1] < 170, 55, 61)))]) for _ in range(6)])
    fixed = len(sk.p)
    opt = dict(step=.42, gnarl=.42, pull=(0, 0, .02), scale=.9, allowed=lambda p: look(may_p, p, True))
    sk.grow(A, kill=.60, reach=6.5, **opt)
    # ---- where the painted crown is not covered yet, twigs towards it, from the nearest wood on the near side
    for gap in (5, 3, 3, 2, 2, 2):
        P = np.array(sk.p)
        u, v = project(P)
        cov = np.zeros((kit.H, kit.W), bool)
        ok = (v >= 0) & (v < kit.H) & (u >= 0) & (u < kit.W)
        cov[v[ok].astype(int), u[ok].astype(int)] = True
        yy, xx = np.where(vis & ~dilate(cov, gap))
        if not len(yy):
            break
        s = rng.choice(len(yy), max(1, len(yy) // 8))
        E = []
        for i in s:
            j = ((u - xx[i]) ** 2 + (v - yy[i]) ** 2 + 6 * np.maximum(0, P[:, 1] - 52) ** 2).argmin()
            E.append(kit.on_depth(xx[i] + .5, yy[i] + .5, P[j, 1] + rng.normal(0, .4)))
        sk.grow(np.array(E), kill=.25, reach=4.0, **dict(opt, step=.3))
        if log:
            print('gaps %d -> nodes %d' % (len(yy), len(sk.p)))
    sk.finish(tip=.0105, power=2.6, smooth=3, fixed=fixed)
    if log:
        print('attractors %d nodes %d chains %d trunk r %.2f' % (len(A), len(sk.P), len(sk.chains), sk.R[0]))
    bark, twig = bark_mat(moss=.85, high=((.42, .35, .46), 4.5, 12)), bark_mat('cherry_twig', dark='#563a46', light='#a06c76', twig=True)
    nt = len(ids)
    # ---- the blossom: sprays all along the thin wood
    R, par = sk.R, sk.parent
    thin = np.where((R < .058) & (par >= 0))[0]
    lim = np.where(R[thin] < .02, 4.6, np.where(R[thin] < .035, 3.8, 2.2)) * density
    cnt = rng.poisson(lim)
    src = np.repeat(thin, cnt)
    t = rng.uniform(0, 1, (len(src), 1))
    base = sk.P[par[src]] * (1 - t) + sk.P[src] * t
    d = sk.dir[src]
    ax = unit(np.cross(d, rng.normal(size=d.shape)))
    ax = unit(ax + d * rng.uniform(-.1, .5, (len(src), 1)) + np.array([0, 0, .28]))
    tips = np.array([i for i in thin if not sk.kids[i]])                          # every twig ends in flowers
    base, ax = np.vstack([base, sk.P[tips]]), np.vstack([ax, sk.dir[tips]])
    scl = rng.uniform(.78, 1.42, len(base))
    scl = np.where(base[:, 1] > 53, scl * 1.3, scl)                             # (the far side closes the crown)
    c = base + ax * .075 * scl[:, None]
    ok = look(~dilate(~may & ~hid, 1), c, True)
    base, ax, scl, c = base[ok], ax[ok], scl[ok], c[ok]
    # the limbs the painter drew stay bare enough to read: few sprays right in front of them
    su, sv = project(c)
    hide = np.zeros(len(c), bool)
    for m_, (pts, fl) in enumerate(strokes):
        L = spline(np.array(pts, float), .9)
        for k in range(0, len(L), 1):
            w = (1.5 if m_ == 0 else 1.0) * (1.3 + 17 * (fl[0] + (fl[1] - fl[0]) * k / len(L)))
            hide |= ((su - L[k, 0]) ** 2 + (sv - L[k, 1]) ** 2 < w * w) & (c[:, 1] < L[k, 2] + .1)
    ok = ~hide | (rng.uniform(size=len(c)) < .07)
    base, ax, scl, c = base[ok], ax[ok], scl[ok], c[ok]
    # tufts: the sprays gather in puffs two hands wide, each with its lit cap and its plum underside, gaps between them
    T, ti = tufts(c, .54, seed)
    sz = rng.uniform(.25, .36, len(T))[ti]                                    # (each puff its size)
    d = c - T[ti]
    far = np.linalg.norm(d, axis=1)
    loose = rng.uniform(size=len(c)) < .05                                      # (and some sprays alone between them, along the twig)
    u_ = d / np.maximum(far, 1e-6)[:, None]
    u_[:, 2] += .22
    u_ = unit(u_ + .35 * rng.normal(size=u_.shape) * (far < .05)[:, None])
    rag = 1 + .16 * gnoise(T[ti] * 5 + u_ * 1.5, 12)                            # (ragged, never a ball)
    to = T[ti] + u_ * (sz * rag * rng.uniform(.74, 1.0, len(c)) ** .5)[:, None] * [1.08, 1.08, .80]
    ok = loose | (rng.uniform(size=len(c)) < .92)
    c = np.where(loose[:, None], c, to)
    ax = np.where(loose[:, None], ax, unit(u_ + .25 * ax))
    base = c - ax * .075 * scl[:, None]
    ok &= look(~dilate(~may & ~hid, 1), c, True)
    own = (c - T[ti]) / sz[:, None]
    base, ax, scl, c, ti, own = base[ok], ax[ok], scl[ok], c[ok], ti[ok], own[ok]
    # the boughs: each tuft knows where it is in its own (top, underside, between two), the crown opens between them
    warp = T + .9 * noise3(T * .28, 75)                                         # (great ones, four metres wide, cloud-like)
    B_, bi = tufts(warp * [1, 1, 1.45], 4.3, seed + 1)
    dB = np.sort(np.concatenate([np.linalg.norm((warp[i:i + 2000, None] * [1, 1, 1.45]) - B_[None], axis=2) for i in range(0, len(T), 2000)]), 1)
    joint = dB[:, 1] - dB[:, 0]                                                 # (0 between two boughs)
    hgt = np.zeros(len(T))
    for b_ in range(len(B_)):
        m = bi == b_
        if m.any():
            z_ = T[m, 2] - .16 * np.linalg.norm(T[m, :2] - T[m, :2].mean(0), axis=1)
            lo_, hi_ = np.quantile(z_, [.04, .96])
            hgt[m] = np.clip((z_ - lo_) / max(hi_ - lo_, .5), 0, 1) * 2 - 1
    gone = (T[:, 2] < 25) & (joint < .62 + .45 * gnoise(T * .7, 72)) & ~look(dilate(vis, 2), T)
    keep = ~gone[ti]
    base, ax, scl, c, ti, own = base[keep], ax[keep], scl[keep], c[keep], ti[keep], own[keep]
    seen = np.zeros((kit.H, kit.W), bool)                                       # (the pinholes: a spray more on the twig seen nearest)
    px, pv = project(c)
    for dx in (-.9, 0, .9):
        for dy in (-.9, 0, .9):
            seen[np.clip((pv + dy).astype(int), 0, kit.H - 1), np.clip((px + dx).astype(int), 0, kit.W - 1)] = True
    yy, xx = np.where(vis & ~dilate(~(vis | hid), 2) & ~seen)
    wu, wv = project(sk.P)
    fill = []
    for x, y in zip(xx, yy):
        j = ((wu - x - .5) ** 2 + (wv - y - .5) ** 2 + 40 * np.maximum(0, 54 - sk.P[:, 1]) ** 2 * .05 + 1e6 * (sk.R > .06)).argmin()
        fill.append(kit.on_depth(x + .5, y + .5, sk.P[j, 1]))
    if fill:
        fill = np.array(fill)
        from mathutils import kdtree
        kd = kdtree.KDTree(len(T))
        for i, p in enumerate(T):
            kd.insert(p, i)
        kd.balance()
        m = np.array([kd.find(p)[1] for p in fill])
        v = unit(rng.normal(size=fill.shape) + [0, -.6, .4])
        base, ax, scl = np.vstack([base, fill - v * .075]), np.vstack([ax, v]), np.r_[scl, np.full(len(fill), 1.25)]
        c, ti, own = np.vstack([c, fill]), np.r_[ti, m], np.vstack([own, np.tile([0, 0, -.3], (len(fill), 1))])
        print('pinholes filled', len(fill))
    al = np.vstack([T, c])
    rank = lambda v: np.argsort(np.argsort(v)) / len(v)
    near = sunlight(al, [((-.15, -.25, 1.0), 1.0), ((-.4, -1, .5), .4)], cell=.5, reach=6, dens=.55)[:len(T)]
    bough = sunlight(al, [((-.1, -.2, 1.0), 1.0)], cell=1.25, reach=5, dens=.8)[:len(T)]    # (the boughs over one another: lit backs, dark hollows)
    sun = sunlight(al, [((.62, 1.0, .30), 1.0)], cell=.8, reach=8, dens=.8)[:len(T)]        # (what the last sun still touches)
    out = np.max([sunlight(al, [((math.cos(a), math.sin(a), .25), 1.0)], cell=.6, reach=6, dens=.55)[:len(T)] for a in np.arange(6) * np.pi / 3], 0)
    q = .10 * rank(near) + .12 * rank(bough) + .22 * rank(out) + .56 * (.5 + .5 * hgt) * (.55 + .45 * np.clip(joint / 1.2, 0, 1))                  # (and a puff deep in the crown is dark from every side)
    q = np.clip(.52 + 1.75 * (q - np.median(q)) + .08 * gnoise(T * .45, 33) + rng.normal(0, .02, len(T)), 0, 1)
    rim = np.clip((rank(sun) - .62) / .30, 0, 1)
    q, rim = q[ti], rim[ti]
    up_ = own @ unit(np.array([-.14, -.24, .96])) + .10 * gnoise(c * 3.2, 41)
    lvl = np.where(up_ > .30, 1.0, np.where(up_ > -.20, .52, 0.0))               # (three flat tones a puff: its lit cap, its side, its plum underside)
    tone = .10 + .22 * q + lvl * (.20 + .36 * q) + .14 * rim * (.35 + .65 * lvl)
    tone *= 1 - .10 * np.clip((c[:, 2] - 23) / 7, 0, 1)                          # (the top sinks a little in the violet sky)
    tone = np.clip(tone - .03 + rng.normal(0, .006, len(c)), 0, 1)
    tone = np.clip((np.floor(np.clip(tone, 0, .999) * 7) + .5) / 7, 0, 1)                         # (flat touches: seven tones)
    mat = blossom_mat()
    kinds = [spray('s%d' % i, n, mat, i + 1, rc, buds=b, leaves=l) for i, (n, rc, b, l) in enumerate([(7, .078, 1, 0), (8, .078, 2, 0), (6, .086, 1, 1), (9, .092, 0, 0), (5, .070, 3, 0), (7, .098, 1, 0), (4, .078, 3, 2), (2, .070, 4, 1)])]
    pick = rng.choice(8, len(c), p=[.17, .17, .15, .15, .12, .12, .07, .05])
    scatter('cherry_blossom', base, ax, scl, tone, pick, kinds, coll)
    inside = look(may, sk.P, True) & (sk.P[:, 2] < 31.6 - .032 * ((sk.P[:, 0] - 18.5) ** 2 + (sk.P[:, 1] - 54.5) ** 2))                                              # (no bare twig out of the painted outline)
    sk.chains = [q[max(0, nt - 3):] if q[0] == 0 else q for q in sk.chains]
    sk.chains = [q if inside[q].all() else q[:int(np.argmin(inside[q]))] for q in sk.chains]
    from mathutils import kdtree
    kd = kdtree.KDTree(len(c))
    for i, p in enumerate(c):
        kd.insert(p, i)
    kd.balance()
    full = np.array([len(kd.find_range(p, .55)) > 5 for p in sk.P]) | ((sk.R > .05) & (sk.P[:, 2] < 21))
    trim = []
    for q in sk.chains:                                                         # (a twig ends where its last flowers are)
        n = len(q)
        while n > 1 and not full[q[n - 1]]:
            n -= 1
        trim.append(q[:n])
    for _ in range(4):
        held = {q[0] for q in trim if len(q) > 1}                               # (and no cut stub: its end bears flowers, or another limb)
        trim = [q if len(q) < 2 or q[0] <= nt or full[q[-1]] and len(kd.find_range(sk.P[q[-1]], .6)) > 2 or any(w in held for w in q[-2:]) else [] for q in trim]
        trim = [q for q in trim if len(q) > 1]
    sk.chains = trim
    _, great = skin(sk, 'cherry_wood', [bark, twig], coll, seed=seed, great=.26)
    up = unit(sk.P[nt - 1] - sk.P[nt - 3])                                       # (it ends inside the fork of the limbs)
    tpth = np.vstack([sk.P[:nt], sk.P[nt - 1] + np.outer([.35, .7, 1.0, 1.15], up)])
    tr = trunk(sk, tpth, np.r_[np.maximum(sk.R[:nt], .80), .70, .50, .22, .04], 'cherry_stem', bark, coll, seed=seed)
    rt = roots('cherry_roots', ROOT, 1.45, bark, coll, n=11, reach=4.6, seed=seed, lift=.25)
    fuse([tr, great, rt], 'cherry_trunk', bark, coll, .05, 30, .018, seed, crotch=(tuple(sk.P[nt - 1] + [0, 0, .3]), 2.9))       # (where the limbs part, the wood flows from one into the other)
    # ---- its foot: roots, a bed of earth and moss, the petals it has dropped
    zf = mound(ROOT, 6.2, .30, seed)
    earth = kit.surface('earth', kit.hexcol('#3a2c2c'), grain='blotch', vary=.5, rough=.9, bump=.9, wear=0, grime=.3, streaks=0, splash=0)
    bed('cherry_bed', ROOT, 6.2, zf, earth, coll)
    gm = kit.leaf('#4a5638')
    g_ = rng.uniform(-6.4, 6.4, (5200, 2))
    d = np.linalg.norm(g_, axis=1)
    g_ = g_[(d > 1.7) & (d < 5.9) & (gnoise(np.c_[g_ * .7, d * 0], 4) + .25 * (d / 6) > .02)] + ROOT[:2]
    scatter('cherry_grass', np.c_[g_, zf(g_) - .01], np.c_[rng.normal(0, .15, (len(g_), 2)), np.ones(len(g_))], rng.uniform(.5, 1.3, len(g_)),
            rng.uniform(size=len(g_)), rng.integers(0, 4, len(g_)), [grass('g%d' % i, gm, i) for i in range(4)], coll)
    n = 15000
    a, d = rng.uniform(0, 2 * np.pi, n), 1.2 + 15 * rng.beta(1.25, 2.6, n)
    p = ROOT[:2] + np.c_[np.cos(a) * d + 1.5, np.sin(a) * d]
    p = p[(gnoise(np.c_[p * .55, p[:, 0] * 0], 9) + .5 * gnoise(np.c_[p * 1.9, p[:, 0] * 0], 10) + rng.normal(0, .35, n)) > -.12]
    scatter('cherry_petals', np.c_[p, np.maximum(zf(p), 0) + .004], np.c_[rng.normal(0, .22, (len(p), 2)), np.ones(len(p))], rng.uniform(.8, 1.7, len(p)),
            np.clip(rng.normal(.72, .14, len(p)), 0, 1), rng.integers(0, 4, len(p)), [petal('p%d' % i, mat, .05, i) for i in range(4)], coll)
    # ---- the snow day: the limbs' ridges, the crown's upper sprays, the ground
    sn, sw = snow_mat('cherry_snow', 1.25), snow_mat('cherry_snow_limb', .42)
    snow = [snow_on_wood(sk, 'cherry_snow_wood', sw, coll, .07, seed)]
    sky = sunlight(np.vstack([T, c]), [((0, 0, 1), 1), ((-.3, -.5, .8), .6)], cell=.5, reach=5, dens=.7)[:len(T)][ti]
    k = np.where((own[:, 2] > .50) & (sky > np.quantile(sky, .05)) & (rng.uniform(size=len(c)) < .97))[0]
    k = np.repeat(k, 2)
    top = c[k] + np.c_[rng.normal(0, .055, (len(k), 2)), .030 * scl[k]]
    top, k = top[look(dilate(may, 1), top, True)], k[look(dilate(may, 1), top, True)]
    snow.append(scatter('cherry_snow_blossom', top, np.c_[rng.normal(0, .25, (len(k), 2)), np.ones(len(k))], rng.uniform(.55, 1.25, len(k)) * np.clip(sky[k] * 1.4, .6, 1.1),
                        sky[k], rng.integers(0, 5, len(k)), [clump('c%d' % i, sn, i, .052, .55) for i in range(5)], coll))
    snow.append(bed('cherry_snow_ground', ROOT, 6.5, zf, sn, coll, lift=.13, inner=1.5))
    for q in snow:
        q.hide_render = q.hide_viewport = True
    if log:
        print('sprays', len(c), 'snow', len(k))
    return dict(coll=coll, sk=sk, vis=vis, hid=hid, may=may, snow=snow)


def proofs(t, out, only, preview):
    os.makedirs(out, exist_ok=True)
    o = lambda n: os.path.join(out, n + '.png')
    k = .6 if preview else 1.0
    C = t['coll']
    bpy.context.scene.cycles.filter_width = 1.0
    if {'quick', 'front'} & set(only):
        a = tree_alpha(o('_a'))
        os.remove(o('_a'))
        seen = ~t['hid']
        m = (a > .5) & seen
        iou = (m & t['vis']).sum() / (m | (t['vis'] & seen)).sum()
        print('overlap with the painted crown (where the street does not hide it): %.3f' % iou)
    if 'quick' in only:                                                         # (a draft: the painted box alone)
        fine(o('front'), 90, (740, 40, 1060, 500))
    q = kit.Build('ground')                                                     # (a plain damp yard under it, for the proofs)
    q.sheet(lambda u, v: (16 + (u - .5) * 420, 55 + (v - .5) * 420, 0 * u - .015), 1, 1, kit.asphalt(wet=0, puddles=0, fade=(16, 55, 34, 110)), edge=False)
    tmp = q.done((0, 0, 0))
    std = {'close', 'back', 'views'} & set(only)
    if std:
        kit.render_proofs(C, out, BOX, preview=preview, only=std, dist=80)
    if 'front' in only:                                                         # (finer than the kit's: its touches are two pixels wide)
        fine(o('front'))
        pair(o('front'), BOX, o('compare'))
    if {'quick', 'front'} & set(only):
        p0, p1 = kit.read_png(o('front'))[t['vis'] & (a > .5)], kit.poster()[t['vis'] & (a > .5)]
        for nm, p in (('render', p0), ('poster', p1)):                          # the tones, from the shade to the light
            p = p[np.argsort(p @ (.3, .59, .11))] * 255
            print(nm, ' '.join('(%3.0f %3.0f %3.0f)' % tuple(p[int(len(p) * q) - 40:int(len(p) * q) + 40].mean(0)) for q in (.05, .2, .4, .6, .8, .95)))
        # in its place: the rendered tree and sky; the painting's own street laid over them, its mountain behind
        im = kit.read_png(o('front'))
        far = load('fuji_night.webp')[:640]
        city = load('layer_city_off.webp')
        al = city[..., 3:] 
        fa, ta = far[..., 3:], a[66:706, 376:1016, None]                     # (behind it, the painted mountain)
        im[66:706, 376:1016] = im[66:706, 376:1016] * (1 - fa * (1 - ta)) + far[..., :3] * fa * (1 - ta)
        im = im * (1 - al) + city[..., :3] * al
        x0, y0, x1, y1 = 740, 40, 1060, 500
        both = np.concatenate([im[y0:y1, x0:x1], np.ones((y1 - y0, 4, 3), np.float32), kit.poster()[y0:y1, x0:x1]], 1)
        kit.write_png(o('in_place'), both.repeat(3, 0).repeat(3, 1))
    if 'blossom' in only:
        p = np.array(kit.on_depth(822, 300, 45.5))
        kit.shot(o('blossom'), kit.view_camera(p + [-2.6, -4.6, .2], p + [.5, .3, .1], 42), (1360, 850), k * .8, samples=26, preview=preview)
    if 'trunk' in only:
        kit.shot(o('trunk'), kit.view_camera((24.6, 47.2, 1.7), (16.9, 55.2, 2.9), 32), (1360, 1000), k * .8, samples=26, preview=preview)
    if 'under' in only:
        kit.shot(o('under'), kit.view_camera((12.5, 47.5, 1.6), (16.5, 55, 13), 22), (1000, 1000), k * .8, samples=26, preview=preview)
    if 'snow' in only or 'snow_near' in only:
        for q in t['snow']:
            q.hide_render = q.hide_viewport = False
        bpy.data.objects['cherry_petals'].hide_render = bpy.data.objects['cherry_grass'].hide_render = True
        if 'snow' in only:
            fine(o('_s'), 90 if preview else 160, (740, 40, 1060, 500))
            im, po = kit.read_png(o('_s')), snow_poster()
            os.remove(o('_s'))
            al = load('layer_city_off.webp')
            im = im * (1 - al[..., 3:]) + al[..., :3] * al[..., 3:]
            b = (slice(40, 500), slice(740, 1060))
            kit.write_png(o('snow'), np.concatenate([im[b], np.ones((460, 4, 3), np.float32), po[b]], 1).repeat(3, 0).repeat(3, 1))
        if 'snow_near' in only:
            p = np.array(kit.on_depth(822, 300, 45.5))
            kit.shot(o('snow_near'), kit.view_camera(p + [-2.6, -4.6, .2], p + [.5, .3, .1], 42), (1360, 850), k * .8, samples=26, preview=preview)
        for q in t['snow']:
            q.hide_render = q.hide_viewport = True
        bpy.data.objects['cherry_petals'].hide_render = bpy.data.objects['cherry_grass'].hide_render = False
    if tmp:
        bpy.data.objects.remove(tmp)


def snow_poster():
    return load('poster_snow_settled.webp')[..., :3]


if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    val = lambda f, d=None: a[a.index(f) + 1] if f in a else d
    kit.new_scene()
    kit.painting_camera()
    kit.evening_light()
    import time
    t0 = time.time()
    T = build()
    print('built in %.0f s' % (time.time() - t0))
    if '--glb' in a:
        wood = ((.055, .040, .050), .8, 0, None)
        write_glb(os.path.join(kit.ASSETS, 'world_parts', 'cherry.glb'), [o for o in T['coll'].all_objects if o.type == 'MESH'],
                  {'cherry_blossom': web(TONES), 'cherry_bark': ((.13, .09, .11), .8, 0, None), 'cherry_twig': wood, 'cherry_snow': SNOW_WEB, 'kit_earth': ((.035, .024, .024), .95, 0, None),
                   'kit_leaf': ((.05, .07, .035), .7, 0, None)})
    proofs(T, val('--out', os.path.join(HERE, 'proofs', 'cherry')), val('--only', 'front,close,back,views,blossom,trunk,under,snow,snow_near').split(','), '--preview' in a)
