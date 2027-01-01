"""What the street's three figures share (char_obaachan.py, char_coder.py, char_cat.py): sculpting with distance fields,
lofts and sweeps, painted textures, skinning, and the proofs. Blender 5.3.1, numpy, nothing else.

A form is a function of an (n, 3) array giving its signed distance; `sculpt` meshes it, brings it to a number of triangles and
gives it the field's own normals, so a light mesh keeps round shading.
"""
import math
import os
import shutil
import subprocess
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402
import kit  # noqa: E402

V = lambda *a: np.array(a, float)


# ================================================================ distance fields
def length(a): return np.sqrt((a * a).sum(-1))


def sphere(P, c, r): return length(P - V(*c)) - r


def ellipsoid(P, c, r, R=None):
    """R: a 3 x 3 rotation of the ellipsoid"""
    q = P - V(*c)
    if R is not None: q = q @ R
    r = V(*r)
    k0, k1 = length(q / r), length(q / (r * r))
    return k0 * (k0 - 1.0) / np.maximum(k1, 1e-9)


def cone(P, a, b, ra, rb):
    """a capsule from a to b whose radius goes from ra to rb"""
    a, b = V(*a), V(*b)
    ab = b - a
    t = np.clip(((P - a) @ ab) / max(ab @ ab, 1e-12), 0, 1)
    return length(P - a - t[:, None] * ab) - (ra + (rb - ra) * t)


def chain(P, pts, rs, k=0.0):
    d = None
    for i in range(len(pts) - 1):
        e = cone(P, pts[i], pts[i + 1], rs[i], rs[i + 1])
        d = e if d is None else (join(d, e, k) if k else np.minimum(d, e))
    return d


def rbox(P, c, h, r, R=None):
    q = P - V(*c)
    if R is not None: q = q @ R
    q = np.abs(q) - (V(*h) - r)
    return length(np.maximum(q, 0)) + np.minimum(q.max(-1), 0) - r


def join(a, b, k):
    h = np.maximum(k - np.abs(a - b), 0) / k
    return np.minimum(a, b) - h * h * k * .25


def cut(a, b, k):
    """a without b"""
    return -join(-a, b, k)


def common(a, b, k): return -join(-a, -b, k)


def rot(x=0, y=0, z=0):
    """degrees, x then y then z, as a numpy 3 x 3 whose columns are the turned axes"""
    m = Matrix.Rotation(math.radians(z), 3, 'Z') @ Matrix.Rotation(math.radians(y), 3, 'Y') @ Matrix.Rotation(math.radians(x), 3, 'X')
    return np.array(m)


def gradient(f, P, e=6e-4):
    g = np.stack([f(P + d) - f(P - d) for d in np.eye(3) * e], 1)
    return g / np.maximum(length(g)[:, None], 1e-9)


def _field(f, lo, hi, h):
    """the field on a grid, only worked out near its zero"""
    lo, hi = V(*lo), V(*hi)
    n = np.ceil((hi - lo) / h).astype(int) + 1
    q = 5
    m = (n + q - 1) // q
    ax = [lo[i] + (np.arange(m[i]) * q + (q - 1) / 2) * h for i in range(3)]
    C = np.stack(np.meshgrid(*ax, indexing='ij'), -1).reshape(-1, 3)
    D = f(C).reshape(m)
    near = np.abs(D) < q * h * 2.2
    F = np.repeat(np.repeat(np.repeat(np.where(D > 0, 1.0, -1.0), q, 0), q, 1), q, 2)
    N = np.repeat(np.repeat(np.repeat(near, q, 0), q, 1), q, 2)
    I = np.argwhere(N)
    for s in range(0, len(I), 400000):
        J = I[s:s + 400000]
        F[J[:, 0], J[:, 1], J[:, 2]] = f(lo + J * h)
    return F, lo


def nets(f, lo, hi, h):
    """surface nets: vertices, quads"""
    F, lo = _field(f, lo, hi, h)
    S = F < 0
    c = np.zeros(tuple(np.array(F.shape) - 1), int)
    off = [(i, j, k) for i in (0, 1) for j in (0, 1) for k in (0, 1)]
    n = F.shape
    sl = lambda o: tuple(slice(o[a], n[a] - 1 + o[a]) for a in range(3))
    for o in off: c += S[sl(o)]
    act = (c > 0) & (c < 8)
    idx = -np.ones(act.shape, int)
    A = np.argwhere(act)
    idx[act] = np.arange(len(A))
    acc, cnt = np.zeros((len(A), 3)), np.zeros(len(A))
    for o in off:
        for a in range(3):
            if o[a]: continue
            p = list(o); p[a] = 1
            fa, fb = F[tuple((A + o).T)], F[tuple((A + p).T)]
            x = (fa < 0) != (fb < 0)
            t = np.where(x, fa / np.where(x, fa - fb, 1), 0)
            v = np.tile(np.array(o, float), (len(A), 1)); v[:, a] = t
            acc[x] += v[x]; cnt[x] += 1
    P = lo + (A + acc / cnt[:, None]) * h
    Q = []
    for a in range(3):
        b, d = (a + 1) % 3, (a + 2) % 3
        s0 = [slice(1, n[i] - 1) for i in range(3)]; s0[a] = slice(0, n[a] - 1)
        s1 = list(s0); s1[a] = slice(1, n[a])
        x = S[tuple(s0)] != S[tuple(s1)]
        E = np.argwhere(x) + 1; E[:, a] -= 1
        ins = S[tuple(E.T)]
        eb, ed = np.eye(3, dtype=int)[b], np.eye(3, dtype=int)[d]
        q = np.stack([idx[tuple((E - eb - ed).T)], idx[tuple((E - ed).T)], idx[tuple(E.T)], idx[tuple((E - eb).T)]], 1)
        q[~ins] = q[~ins][:, ::-1]
        Q.append(q)
    return P, np.concatenate(Q)


def snap(f, P, n=3, lim=.004):
    for _ in range(n):
        d = np.clip(f(P), -lim, lim)
        P = P - gradient(f, P) * d[:, None]
    return P


def new_mesh(name, P, faces, coll):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(p) for p in np.asarray(P, float)], [], [tuple(int(i) for i in q) for q in faces])
    me.validate()
    me.shade_smooth()
    ob = bpy.data.objects.new(name, me)
    coll.objects.link(ob)
    return ob


def verts(ob):
    a = np.empty(len(ob.data.vertices) * 3)
    ob.data.vertices.foreach_get('co', a)
    return a.reshape(-1, 3)


def set_verts(ob, P):
    ob.data.vertices.foreach_set('co', np.asarray(P, float).ravel())
    ob.data.update()


def reduce(ob, tris):
    n = sum(len(p.vertices) - 2 for p in ob.data.polygons)
    if n <= tris: return
    m = ob.modifiers.new('d', 'DECIMATE')
    m.ratio = tris / n
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    ob.modifiers.remove(m)
    old = ob.data
    ob.data = me
    bpy.data.meshes.remove(old)
    me.name = ob.name


def sculpt(name, f, lo, hi, h, tris, coll, mat=None, normals=True, drop=None):
    """a mesh of the field f in the box lo..hi, meshed at h metres then brought to `tris` triangles.
    drop: a function of the points, true where the surface is never seen (it is taken off)"""
    P, Q = nets(f, lo, hi, h)
    P = snap(f, P, 1, h)
    if drop is not None:
        bad = drop(P)
        Q = Q[~bad[Q].all(1)]
        use = np.unique(Q)
        m = np.zeros(len(P), int); m[use] = np.arange(len(use))
        P, Q = P[use], m[Q]
    ob = new_mesh(name, P, Q, coll)
    reduce(ob, tris)
    if normals:
        P = snap(f, verts(ob), 1, h * .6)
        set_verts(ob, P)
        set_normals(ob, gradient(f, P, max(6e-4, h * .5)))
    if mat: ob.data.materials.append(mat)
    return ob


def set_normals(ob, N):
    ob.data.normals_split_custom_set_from_vertices([tuple(n) for n in N])


# ================================================================ lofts, sweeps
def grid(name, G, coll, mat=None, uv=None, wrap=False, thick=0.0, cap=False):
    """a mesh of a (rows, columns, 3) array of points. uv: (rows, columns[+1 if wrapped], 2); thick: a second skin that much
    behind, the rim closed; cap: the two end rows closed"""
    G = np.asarray(G, float)
    r, c = G.shape[:2]
    P = [G.reshape(-1, 3)]
    idx = np.arange(r * c).reshape(r, c)
    j1 = c if wrap else c - 1
    F, U = [], []
    if uv is None:
        uv = np.stack(np.meshgrid(np.linspace(0, 1, r), np.linspace(0, 1, c + (1 if wrap else 0)), indexing='ij')[::-1], -1)
    for i in range(r - 1):
        for j in range(j1):
            k = (j + 1) % c
            F.append((idx[i, j], idx[i, k], idx[i + 1, k], idx[i + 1, j]))
            U.append((uv[i, j], uv[i, j + 1], uv[i + 1, j + 1], uv[i + 1, j]))
    if cap:
        for i, s in ((0, 1), (r - 1, -1)):
            q = [int(v) for v in idx[i]][::-s]
            F.append(tuple(q)); U.append([(0.0, 0.0)] * len(q))
    if thick:
        N = grid_normals(G, wrap)
        P.append((G - N * thick).reshape(-1, 3))
        n = r * c
        F += [tuple(int(v) + n for v in q[::-1]) for q in list(F)]
        U += [q[::-1] for q in list(U)]
        rim = [[(i, j) for i in range(r)] for j in ((0, c - 1) if not wrap else ())] + [[(i, j % c) for j in range(c + (1 if wrap else 0))] for i in (0, r - 1)]
        for e, s in zip(rim, ((1, -1) if not wrap else ()) + (-1, 1)):
            for (a0, a1), (b0, b1) in zip(e[:-1], e[1:]):
                a, b = idx[a0, a1], idx[b0, b1]
                q = (a, b, b + n, a + n)[::s]
                F.append(q); U.append([uv[a0, a1]] * 4)
    ob = new_mesh(name, np.concatenate(P), F, coll)
    set_uv(ob, U)
    if mat: ob.data.materials.append(mat)
    return ob


def set_uv(ob, U):
    """U: per face, a list of (u, v)"""
    l = ob.data.uv_layers.get('UVMap') or ob.data.uv_layers.new(name='UVMap')
    a = np.array([q for f in U for q in f], float)
    if len(a) != len(ob.data.loops): raise RuntimeError('%s: %d uv for %d corners' % (ob.name, len(a), len(ob.data.loops)))
    l.data.foreach_set('uv', a.ravel())


def map_uv(ob, fn):
    """fn(points of one face, its centre) -> uv of its corners, face by face, from arrays: fn(P (n,3), face index per point)"""
    me = ob.data
    li = np.empty(len(me.loops), int); me.loops.foreach_get('vertex_index', li)
    ls = np.empty(len(me.polygons), int); me.polygons.foreach_get('loop_start', ls)
    lt = np.empty(len(me.polygons), int); me.polygons.foreach_get('loop_total', lt)
    fi = np.repeat(np.arange(len(ls)), lt)
    uv = fn(verts(ob)[li], fi, ls)
    l = me.uv_layers.get('UVMap') or me.uv_layers.new(name='UVMap')
    l.data.foreach_set('uv', np.asarray(uv, float).ravel())


def grid_normals(G, wrap=False):
    if wrap: a = np.roll(G, -1, 1) - np.roll(G, 1, 1)
    else: a = np.gradient(G, axis=1)
    b = np.gradient(G, axis=0)
    n = np.cross(a, b)
    return n / np.maximum(length(n)[..., None], 1e-9)


def spline(pts, n, closed=False):
    """a Catmull-Rom curve through pts, n points evenly spaced (any dimension)"""
    p = np.asarray(pts, float)
    m = len(p)
    if closed: q = np.concatenate([p[-1:], p, p[:2]]); segs = m
    else: q = np.concatenate([2 * p[:1] - p[1:2], p, 2 * p[-1:] - p[-2:-1]]); segs = m - 1
    t = np.linspace(0, 1, 24, endpoint=False)[:, None]
    out = []
    for i in range(segs):
        a, b, c, d = q[i:i + 4]
        out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3))
    out = np.concatenate(out + [q[segs + 1][None]])
    s = np.concatenate([[0], np.cumsum(length(np.diff(out, axis=0)))])
    x = np.linspace(0, s[-1], n + 1)[:-1] if closed else np.linspace(0, s[-1], n)
    return np.stack([np.interp(x, s, out[:, i]) for i in range(p.shape[1])], 1)


def interp(xs, ys, x):
    """smooth interpolation of values (scalars) given at xs"""
    xs, ys, x = np.asarray(xs, float), np.asarray(ys, float), np.asarray(x, float)
    m = np.gradient(ys, xs)
    i = np.clip(np.searchsorted(xs, x) - 1, 0, len(xs) - 2)
    h = xs[i + 1] - xs[i]
    t = np.clip((x - xs[i]) / h, 0, 1)
    return (ys[i] * (2 * t ** 3 - 3 * t ** 2 + 1) + m[i] * h * (t ** 3 - 2 * t ** 2 + t) + ys[i + 1] * (-2 * t ** 3 + 3 * t ** 2)
            + m[i + 1] * h * (t ** 3 - t ** 2))


def frames(C, up=(0, 0, 1)):
    """tangent, side, up along a curve, with no twist"""
    C = np.asarray(C, float)
    T = np.gradient(C, axis=0); T /= np.maximum(length(T)[:, None], 1e-12)
    u = V(*up); u = u - T[0] * (u @ T[0])
    if length(u) < 1e-6: u = V(1, 0, 0) - T[0] * T[0][0]
    u /= length(u)
    U = []
    for t in T:
        u = u - t * (u @ t); u = u / length(u); U.append(u)
    U = np.array(U)
    return T, np.cross(T, U), U


def tube(name, C, r, coll, mat=None, n=8, cap=True, flat=1.0, up=(0, 0, 1), closed=False):
    """r: a radius, or one a point; flat: its height against its width along `up`"""
    C = np.asarray(C, float)
    r = np.broadcast_to(np.asarray(r, float), (len(C),))
    if closed:
        D = np.concatenate([C[-2:], C, C[:2]]); T, S, U = (q[2:-2] for q in frames(D, up))
        C = np.concatenate([C, C[:1]]); S, U = (np.concatenate([q, q[:1]]) for q in (S, U)); r = np.concatenate([r, r[:1]])
    else: T, S, U = frames(C, up)
    a = np.arange(n) * 2 * math.pi / n
    G = C[:, None] + r[:, None, None] * (np.cos(a)[None, :, None] * S[:, None] + flat * np.sin(a)[None, :, None] * U[:, None])
    L = np.concatenate([[0], np.cumsum(length(np.diff(C, axis=0)))])
    uv = np.stack(np.meshgrid(L, np.linspace(0, 1, n + 1), indexing='ij')[::-1], -1)
    return grid(name, G[:, ::-1], coll, mat, uv, wrap=True, cap=cap and not closed)


def merge(name, obs, coll, weld=0.0):
    """one object of several (their materials kept)"""
    obs = [o for o in obs if o]
    norm = any(o.data.has_custom_normals for o in obs)
    dst = obs[0]
    with bpy.context.temp_override(active_object=dst, object=dst, selected_objects=obs, selected_editable_objects=obs):
        bpy.ops.object.join()
    dst.name = dst.data.name = name
    return dst


def triangles(obs): return sum(len(p.vertices) - 2 for o in obs if o.type == 'MESH' for p in o.data.polygons)


# ================================================================ painted textures
def image(name, a, data=False):
    """an (h, w, 3 or 4) array, 0-1, first row at the top; data: not a colour"""
    h, w = a.shape[:2]
    old = bpy.data.images.get(name)
    if old: bpy.data.images.remove(old)
    im = bpy.data.images.new(name, w, h, alpha=a.shape[2] == 4)
    if data: im.colorspace_settings.name = 'Non-Color'
    if a.shape[2] == 3: a = np.concatenate([a, np.ones((h, w, 1))], 2)
    im.pixels.foreach_set(np.clip(a[::-1], 0, 1).astype(np.float32).ravel())
    im.pack()
    return im


def normal_map(H, depth, size, wrap=True):
    """a tangent-space normal map of heights H (0-1, times depth metres) over size (w, h) metres"""
    h, w = H.shape
    H = H * depth
    if wrap: dx, dy = (np.roll(H, -1, 1) - np.roll(H, 1, 1)), (np.roll(H, 1, 0) - np.roll(H, -1, 0))
    else: dx, dy = 2 * np.gradient(H, axis=1), -2 * np.gradient(H, axis=0)
    n = np.stack([-dx / (2 * size[0] / w), -dy / (2 * size[1] / h), np.ones_like(H)], -1)
    n /= length(n)[..., None]
    return n * .5 + .5


def value_noise(n, cells, seed=0):
    """a soft tiling noise, n x n, 0-1"""
    r = np.random.default_rng(seed).random((cells, cells))
    x = np.arange(n) * cells / n
    i = x.astype(int); t = x - i; t = t * t * (3 - 2 * t)
    j = (i + 1) % cells
    a = r[:, i] * (1 - t) + r[:, j] * t
    return a[i] * (1 - t[:, None]) + a[j] * t[:, None]


def srgb(c): return V(*(int(c[i:i + 2], 16) / 255 for i in (1, 3, 5)))


def material(name, colour='#808080', img=None, normal=None, rough=.6, metal=0.0, spec=.4, sheen=0.0, sss=0.0, emit=None, power=1.0, alpha=None,
             strength=1.0, coat=0.0, sheen_col=None):
    """a plain physical material, image textures only, so that it goes whole into a .glb"""
    old = bpy.data.materials.get(name)
    if old: bpy.data.materials.remove(old)
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    t = m.node_tree
    b = next(n for n in t.nodes if n.type == 'BSDF_PRINCIPLED')
    col = kit.hexcol(colour) if isinstance(colour, str) else tuple(colour)
    b.inputs['Base Color'].default_value = (*col[:3], 1)
    m.diffuse_color = (*col[:3], 1)
    for k, v in (('Roughness', rough), ('Metallic', metal), ('Specular IOR Level', spec), ('Sheen Weight', sheen), ('Coat Weight', coat)):
        b.inputs[k].default_value = v
    if sheen: b.inputs['Sheen Roughness'].default_value = .45
    if sheen_col: b.inputs['Sheen Tint'].default_value = (*kit.hexcol(sheen_col), 1)
    if sss:
        b.inputs['Subsurface Weight'].default_value = sss
        b.inputs['Subsurface Radius'].default_value = (1, .35, .2)
        b.inputs['Subsurface Scale'].default_value = .006
    if emit:
        b.inputs['Emission Color'].default_value = (*kit.hexcol(emit), 1)
        b.inputs['Emission Strength'].default_value = power
    if alpha is not None:
        b.inputs['Alpha'].default_value = alpha
    if img:
        n = t.nodes.new('ShaderNodeTexImage'); n.image = img
        t.links.new(n.outputs['Color'], b.inputs['Base Color'])
    if normal:
        n = t.nodes.new('ShaderNodeTexImage'); n.image = normal
        k = t.nodes.new('ShaderNodeNormalMap'); k.inputs['Strength'].default_value = strength
        t.links.new(n.outputs['Color'], k.inputs['Color'])
        t.links.new(k.outputs['Normal'], b.inputs['Normal'])
    return m


# ================================================================ a fine sculpture baked on a light mesh
def bake(low, high, name, colour, size=1024, rough=.9, spec=.15, sheen=0.0, grain=.06, ao=.75, seed=1, extrude=.022):
    """unwraps `low` and bakes on it the relief (a normal map) and the hollows' shade of `high`, which is then removed; gives
    `low` its material: the colour, its shade, a fine grain"""
    sc = bpy.context.scene
    vl = bpy.context.view_layer
    bpy.ops.object.select_all(action='DESELECT'); low.select_set(True); vl.objects.active = low
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(72), island_margin=.006, margin_method='FRACTION')
    bpy.ops.object.mode_set(mode='OBJECT')
    low.data.uv_layers.active.name = 'UVMap'
    ims = {}
    for k in ('normal', 'ao'):
        old = bpy.data.images.get(name + '_' + k)
        if old: bpy.data.images.remove(old)
        im = ims[k] = bpy.data.images.new(name + '_' + k, size, size, float_buffer=False)
        im.colorspace_settings.name = 'Non-Color'
    m = bpy.data.materials.new(name + '_bake'); m.use_nodes = True
    low.data.materials.clear(); low.data.materials.append(m)
    nd = m.node_tree.nodes.new('ShaderNodeTexImage'); m.node_tree.nodes.active = nd
    old = sc.render.engine, sc.cycles.samples
    sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.use_denoising = False
    high.select_set(True); low.select_set(True); vl.objects.active = low
    for k, t, n in (('normal', 'NORMAL', 4), ('ao', 'AO', 24)):
        nd.image = ims[k]; sc.cycles.samples = n
        bpy.ops.object.bake(type=t, use_selected_to_active=True, cage_extrusion=extrude, max_ray_distance=0, margin=6, normal_space='TANGENT')
    sc.render.engine, sc.cycles.samples = old
    A = np.empty(size * size * 4, np.float32); ims['ao'].pixels.foreach_get(A); A = A.reshape(size, size, 4)[::-1, :, :1]
    N = np.empty(size * size * 4, np.float32); ims['normal'].pixels.foreach_get(N); N = N.reshape(size, size, 4)
    bad = ((N[..., 2] < .62) | (A[::-1, :, 0] < .10))[..., None]                                      # rays that began inside a neighbour (arm against trunk)
    for _ in range(3): bad = bad | np.roll(bad, 1, 0) | np.roll(bad, -1, 0) | np.roll(bad, 1, 1) | np.roll(bad, -1, 1)
    for T, at, flat in ((N, bad, np.float32((.5, .5, 1, 1))), (A, bad[::-1], np.float32((.72,)))):    # filled from their surroundings
        w = (~at).astype(np.float32); t = T * w
        for _ in range(24):
            sw = w + np.roll(w, 1, 0) + np.roll(w, -1, 0) + np.roll(w, 1, 1) + np.roll(w, -1, 1)
            st = t + np.roll(t, 1, 0) + np.roll(t, -1, 0) + np.roll(t, 1, 1) + np.roll(t, -1, 1)
            new = (w == 0) & (sw > 0)
            t = np.where(new, st / np.maximum(sw, 1e-6), t); w = np.where(new, 1, w)
        T[:] = np.where(at, np.where(w > 0, t, flat), T)
    ims['normal'].pixels.foreach_set(N.ravel()); ims['normal'].update()
    g = np.random.default_rng(seed).random((size, size)); g = (g + np.roll(g, 1, 0) + np.roll(g, 1, 1)) / 3 - .5
    c = np.ones((size, size, 1)) * srgb(colour)
    c = c * (1 - ao + ao * np.clip(A * 1.12, 0, 1) ** 1.25) * (1 + grain * 4 * g[..., None])
    col = image(name + '_colour', c)
    bpy.data.images.remove(ims['ao']); ims['normal'].pack()
    low.data.materials.clear()
    low.data.materials.append(material(name, colour, col, ims['normal'], rough=rough, spec=spec, sheen=sheen))
    bpy.data.materials.remove(m)
    me = high.data; bpy.data.objects.remove(high); bpy.data.meshes.remove(me)
    return low


def crease(P, folds, mirror=None):
    """cloth folds drawn as lines: folds = (points, depth, width); to be added to a field: a hollow along the line, its crest
    beside it, both dying at the line's ends"""
    out = np.zeros(len(P))
    for pts, dep, w in folds:
        C = spline(pts, 12)
        m = np.nonzero(((P > C.min(0) - 4.2 * w) & (P < C.max(0) + 4.2 * w)).all(1))[0]
        if not len(m): continue
        Q = P[m]
        best, at = np.full(len(m), 9.0), np.zeros(len(m))
        for i in range(11):
            ab = C[i + 1] - C[i]
            t = np.clip((Q - C[i]) @ ab / (ab @ ab), 0, 1)
            d = length(Q - C[i] - t[:, None] * ab)
            k = d < best
            best[k], at[k] = d[k], (i + t[k]) / 11
        e = np.sin(np.pi * np.clip(at, 0, 1)) ** .6
        out[m] += dep * e * (np.exp(-(best / w) ** 2) - .75 * np.exp(-((best - 2.1 * w) / (1.1 * w)) ** 2))
    return out


# ================================================================ skeleton
def armature(name, bones, coll):
    """bones: name -> (head, tail, parent)"""
    ar = bpy.data.armatures.new(name)
    ob = bpy.data.objects.new(name, ar)
    coll.objects.link(ob)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.mode_set(mode='EDIT')
    for n, (h, t, p) in bones.items():
        e = ar.edit_bones.new(n)
        e.head, e.tail = h, t
        if p: e.parent = ar.edit_bones[p]
    bpy.ops.object.mode_set(mode='OBJECT')
    ar.display_type = 'STICK'
    ob.hide_render = True
    return ob


def skin(ob, arm, bones, names, power=5.0):
    """ob follows the named bones, each point by its closeness to them"""
    P = verts(ob)
    if isinstance(names, str): names = [names]
    D = np.stack([np.maximum(cone(P, bones[n][0], bones[n][1], 0, 0), .004) for n in names], 1)
    w = D ** -power
    w /= w.sum(1, keepdims=True)
    w[w < .04] = 0
    w /= w.sum(1, keepdims=True)
    for j, n in enumerate(names):
        g = ob.vertex_groups.new(name=n)
        for i in np.nonzero(w[:, j])[0]: g.add([int(i)], float(w[i, j]), 'REPLACE')
    ob.modifiers.new('rig', 'ARMATURE').object = arm
    ob.parent = arm


# ================================================================ out: the .glb, the proofs
def export(coll, path):
    for me in {o.data for o in coll.all_objects if o.type == 'MESH'}:
        if me.validate(): print('repaired', me.name)                     # (a doubled or flat face left by a joint)
    bpy.ops.object.select_all(action='DESELECT')
    for o in coll.all_objects:
        o.hide_set(False); o.select_set(True)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', use_selection=True, export_yup=True, export_apply=False, export_animations=False,
                              export_lights=False, export_cameras=False, export_image_format='WEBP', export_image_quality=88)
    print('glb', path, os.path.getsize(path) // 1024, 'KiB')


def args():
    a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    val = lambda f, d=None: a[a.index(f) + 1] if f in a and a.index(f) + 1 < len(a) else d
    return a, val


def zoom_shot(path, box, k, samples=48, sub=1):
    """the painting's camera, only the box of the poster, k x the painting's pixels (k = 1: its very pixels)"""
    sc = bpy.context.scene
    kit.painting_camera()
    r = sc.render
    q = .2 / k
    x0, y0, x1, y1 = box
    r.use_border, r.use_crop_to_border = True, True
    r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = (x0 + q) / kit.W, (x1 + q) / kit.W, 1 - (y1 - q) / kit.H, 1 - (y0 - q) / kit.H   # (q: no edge lost to rounding)
    kit.shot(path, size=(int(kit.W * k), int(kit.H * k)), samples=samples)
    r.use_border = r.use_crop_to_border = False


def beside(a, b, path, k=8, gap=6):
    """two small pictures side by side, their pixels k times bigger"""
    a, b = (q.repeat(k, 0).repeat(k, 1) for q in (a, b))
    h = max(a.shape[0], b.shape[0])
    pad = lambda q: np.concatenate([q, np.zeros((h - q.shape[0], q.shape[1], 3), np.float32)])
    kit.write_png(path, np.concatenate([pad(a), np.ones((h, gap, 3), np.float32), pad(b)], 1))


def compare(dir, box, samples=1024):
    """compare.png: the painting's camera at the painting's very pixels, beside the painting, x 8 (many samples and no denoiser,
    which would wipe an eye one pixel wide)"""
    p = os.path.join(dir, '_c.png')
    sc = bpy.context.scene
    kit.painting_camera(); kit.quality(False, samples)
    r = sc.render
    q = .2
    x0, y0, x1, y1 = box
    sc.cycles.use_denoising = sc.cycles.use_adaptive_sampling = False
    r.use_border = r.use_crop_to_border = True
    r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = (x0 + q) / kit.W, (x1 + q) / kit.W, 1 - (y1 - q) / kit.H, 1 - (y0 - q) / kit.H   # (q: no edge lost to rounding)
    r.resolution_x, r.resolution_y, r.resolution_percentage = kit.W, kit.H, 100
    r.image_settings.file_format, r.filepath = 'PNG', os.path.abspath(p)
    bpy.ops.render.render(write_still=True)
    r.use_border = r.use_crop_to_border = False
    a = kit.read_png(p)
    if a.shape[:2] != (y1 - y0, x1 - x0): raise RuntimeError('the crop is %s' % (a.shape,))
    beside(a, kit.poster()[y0:y1, x0:x1], os.path.join(dir, 'compare.png'))
    os.remove(p)


def orbit(path, target, dist, height, a0=-90.0, sweep=360.0, lens=50, fps=12, samples=24, back=None):
    """10 s round the target, 960 x 540"""
    fd = path + '_frames'
    shutil.rmtree(fd, ignore_errors=True); os.makedirs(fd)
    n = 10 * fps
    t = Vector(target)
    for i in range(n):
        a = math.radians(a0 + sweep * i / n)
        q = back(i / n) if back else 1.0
        cam = kit.view_camera(t + Vector((math.cos(a) * dist * q, math.sin(a) * dist * q, height)), t, lens)
        kit.shot(os.path.join(fd, 'f%04d.png' % i), cam, (960, 540), samples=samples, preview=True)
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', str(fps), '-i', os.path.join(fd, 'f%04d.png'), '-vf', 'minterpolate=fps=24:mi_mode=blend',
                    '-c:v', 'libx264', '-crf', '21', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', path], check=True)
    shutil.rmtree(fd)


def sheet(dir, name, shots, size=(960, 720), cols=2, scale=1.0, samples=48):
    """shots: (eye, target, lens) -> one picture of them all"""
    t = []
    for i, (e, q, l) in enumerate(shots):
        p = os.path.join(dir, '_%s%d.png' % (name[:-4], i))
        kit.shot(p, kit.view_camera(e, q, l), size, scale, samples=samples)
        t.append(kit.read_png(p)); os.remove(p)
    while len(t) % cols: t.append(np.zeros_like(t[0]))
    kit.write_png(os.path.join(dir, name), np.concatenate([np.concatenate(t[i:i + cols], 1) for i in range(0, len(t), cols)]))
