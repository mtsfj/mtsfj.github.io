#!/usr/bin/env python3
"""The two houses that close the street, and the white railing between them, as real geometry.

    blender -b --factory-startup -P tools/world/end_houses.py -- --render DIR      previews (front, angles, close-ups)
    ... -- --render DIR --views front,study --quality 0.5                          some of them, faster
    ... -- --glb PATH                                                              the glb (assets/world_parts/end_houses.glb)
    ... -- --orbit DIR --from 0 --to 120                                           the orbit's frames
    (a module: build(collection) puts everything in a collection)

Axes in Blender: x right, y the depth from the eye, z up (metres), the road at 0; the painting's eye at (0, 0, 1.41) looking
along +y, principal point (700, 615), focal 959.5 px on 1456 x 816. The glb is y up (the eye looks along -z).
What the painting shows is placed from its own columns and rows: X(col, y) and Z(row, y) give the metres of a pixel at a
depth. Left house: front 46.5 m, 6.1 m deep, its side seen on columns 601-609 as a true perspective gives it. Right house:
front 46.5 m, its gable to the street, ridge on column 834. Railing at 52.6 m (tools/far_end.py's rows and posts).
The study is the owner's room as painted (tools/owner_study.py, tools/src/edits/study_room2_model.webp), thing by thing at
its column and row; nobody in it. What the painting does not show (sides, backs, roofs, back rooms) is invented.
Nothing is stuck on a window: behind every pane, on every side, is a furnished room with its own lamps.

For the figures (metres, Blender axes): the study's floor z = 4.40. The chair's axis at (-7.41, 48.67), its seat's top at
z = 4.89, 0.34 m wide between its bolsters, facing -x (turned CHAIR_TURN = 10 degrees towards the street). The desk's top at z = 5.18, from
x = -9.58 to -7.31 and y = 49.05 to 49.82 (the keyboard's middle at (-8.15, 49.25)). The screen, a single quad named screen_study,
at y = 49.51, x = -8.77 to -7.86, z = 5.46 to 6.01, facing the street (-y). The right house's sliding doors stand at y = 46.5;
their gap is x = 6.41 to 6.63, its sill's top at z = 0.49, the hall's floor behind it at z = 0.50, left free for the cat.

Pieces: every board, tile, slat is its own bevelled piece, one mesh per group and material. Each corner carries 'Tint' (its
colour) and 'Fx' (edge flag, the piece's own chance, height grime); the materials are neutral procedural grains over it.
"""
import bpy
import math
import os
import random
import sys
import numpy as np
from mathutils import Matrix, Vector, noise

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import kit                    # noqa: E402  (the street's shared camera, dusk and renders)

ROOT = os.path.dirname(os.path.dirname(HERE))
F_PX, CX, CY, EYE = 959.5, 700.0, 615.0, 1.41
W, H = 1456, 816
YF = 46.5                     # the two fronts
YB = 52.6                     # their backs, and the railing
PAVE = 0.15
rng = random.Random(33)


def X(col, y=YF): return (col - CX) * y / F_PX
def Z(row, y=YF): return EYE + (CY - row) * y / F_PX


def lin(c):
    """'#rrggbb' or an (r, g, b) in 0-255, to linear"""
    if isinstance(c, str):
        c = tuple(int(c[i:i + 2], 16) for i in (1, 3, 5))
    return tuple(((v / 255) / 12.92 if v / 255 <= .04045 else ((v / 255 + .055) / 1.055) ** 2.4) for v in c)


# ---------------------------------------------------------------- the pieces
BAGS = {}
GROUP = ['x']


class Bag:
    def __init__(s): s.v, s.f, s.uv, s.t, s.fx, s.sm, s.n = [], [], [], [], [], [], 0


def group(name): GROUP[0] = name


def emit(mat, V, faces, uvs, tint, edge=None, smooth=None, tone=.10, vt=None):
    """V: n x 3 world points; faces: index tuples; uvs: a list of (u, v) a face; tint: a colour, or one a face (linear)"""
    if mat == 'wood' and tint is C['navyl']: mat = 'trim'                     # (frames and trims: painted timber, its own finish)
    b = BAGS.setdefault((GROUP[0], mat), Bag())
    r = rng.random()
    k = 1 + tone * (2 * r - 1)
    many = isinstance(tint, list); q = .09 * (2 * rng.random() - 1) if mat in ('wood', 'stone') and tone >= .1 else .025 * (2 * rng.random() - 1)      # (each board, tile, stone a little warmer or colder)
    for i, f in enumerate(faces):
        c = tint[i] if many else tint
        b.f.append(tuple(j + b.n for j in f))
        b.uv.extend(uvs[i])
        if vt: b.t.extend(vt[j] for j in f)
        else: b.t.extend([(c[0] * k * (1 + q), c[1] * k, c[2] * k * (1 - q))] * len(f))
        b.fx.append((1.0 if edge is not None and edge[i] else 0.0, r))
        b.sm.append(bool(smooth[i]) if smooth is not None else False)
    b.v.append(np.asarray(V, float)); b.n += len(V)


def _boxtpl():
    V, idx = [], {}
    for sx in (-1, 1):
        for sy in (-1, 1):
            for sz in (-1, 1):
                for a in range(3):
                    idx[(sx, sy, sz, a)] = len(V); V.append(((sx, sy, sz), a))
    fs, ed, ax = [], [], []
    S = (-1, 1)
    P = lambda k: np.array([V[k][0][i] * (1.0 if i == V[k][1] else .8) for i in range(3)])
    def add(f, e):
        p = [P(k) for k in f]
        n = np.cross(p[1] - p[0], p[2] - p[0])
        if n @ sum(p) < 0: f = f[::-1]
        fs.append(tuple(f)); ed.append(e)
    for a in range(3):
        i, j = [k for k in range(3) if k != a]
        for s in S:
            q = []
            for si, sj in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                c = [0, 0, 0]; c[a] = s; c[i] = si; c[j] = sj; q.append(idx[(*c, a)])
            add(q, 0)
    for a in range(3):                                   # an edge along a, between the faces i and j
        i, j = [k for k in range(3) if k != a]
        for si in S:
            for sj in S:
                c0 = [0, 0, 0]; c0[i] = si; c0[j] = sj; c1 = list(c0); c0[a] = -1; c1[a] = 1
                add([idx[(*c0, i)], idx[(*c1, i)], idx[(*c1, j)], idx[(*c0, j)]], 1)
    for sx in S:
        for sy in S:
            for sz in S: add([idx[(sx, sy, sz, a)] for a in range(3)], 1)
    return V, fs, ed


_BV, _BF, _BE = _boxtpl()
_BS = np.array([v[0] for v in _BV], float)
_BA = np.array([[1.0 if i == v[1] else 0.0 for i in range(3)] for v in _BV])


def obox(mat, T, c, d, tint, b=.008, tone=.10, R=None):
    """a bevelled box: centre c, sizes d in the frame T (4 x 4); R turns it about its centre"""
    d = np.abs(np.array(d, float)); b = min(b, d.min() * .3)
    L = _BS * (d / 2 - b * (1 - _BA))
    ax = np.argsort(-d); ou, ov = rng.random() * 7, rng.random() * 7; gr = rng.uniform(.65, 1.6) if mat == 'wood' else 1        # (its own offset and its own closeness of grain)
    uvs = []
    for f in _BF:
        p = L[list(f)]
        ext = np.ptp(p, 0); k = int(np.argmin(ext))
        a = [i for i in (ax if mat in ('wood', 'bark', 'trim') else (0, 1, 2)) if i != k]        # (wood: its grain along the piece; else the wall's own u, v)
        uvs.append([(q[a[0]] * (gr * .5 + .5) + ou, q[a[1]] * gr + ov) for q in p])
    if R is not None: L = L @ np.array(R.to_3x3()).T
    M = np.array(T)
    V = (L + np.array(c)) @ M[:3, :3].T + M[:3, 3]
    emit(mat, V, _BF, uvs, tint, _BE, None, tone)


ID = Matrix.Identity(4)


def box(mat, x0, x1, y0, y1, z0, z1, tint, b=.008, tone=.10, R=None, T=ID):
    obox(mat, T, ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), (x1 - x0, y1 - y0, z1 - z0), tint, b, tone, R)


def frame(o, U, Vv):
    U = Vector(U).normalized(); Vv = Vector(Vv).normalized(); N = U.cross(Vv)
    M = Matrix((U, Vv, N)).transposed().to_4x4(); M.translation = Vector(o); return M


def ring(n, r, ph=0): return [(r * math.cos(2 * math.pi * i / n + ph), r * math.sin(2 * math.pi * i / n + ph)) for i in range(n)]


def lathe(mat, T, prof, tint, n=16, tone=.08, caps=True, arc=1.0, edge=()):
    """a profile [(r, h)] turned about the frame's third axis"""
    V, fs, uv, sm, ed = [], [], [], [], []
    full = arc >= .999; m = n if full else n + 1
    M = np.array(T)
    for r, h in prof:
        for i in range(m):
            a = 2 * math.pi * arc * i / n; V.append((r * math.cos(a), r * math.sin(a), h))
    ou = rng.random() * 5
    run = 0
    for k in range(len(prof) - 1):
        (r0, h0), (r1, h1) = prof[k], prof[k + 1]; st = math.hypot(r1 - r0, h1 - h0)
        rr = max(r0, r1)
        for i in range(n):
            j = (i + 1) % m
            fs.append((k * m + i, k * m + j, (k + 1) * m + j, (k + 1) * m + i))
            u0, u1 = 2 * math.pi * arc * rr * i / n, 2 * math.pi * arc * rr * (i + 1) / n
            uv.append([(run + ou, u0), (run + ou, u1), (run + st + ou, u1), (run + st + ou, u0)]); sm.append(True); ed.append(k in edge)
        run += st
    if caps and full:
        for k, fl in ((0, True), (len(prof) - 1, False)):
            if prof[k][0] < 1e-5: continue
            f = [k * m + i for i in range(m)]
            if fl: f = f[::-1]
            fs.append(tuple(f)); uv.append([(V[i][0] + ou, V[i][1]) for i in f]); sm.append(False); ed.append(False)
    V = np.array(V) @ M[:3, :3].T + M[:3, 3]
    emit(mat, V, fs, uv, tint, ed, sm, tone)


def axis(p0, p1):
    p0, p1 = Vector(p0), Vector(p1); d = (p1 - p0).normalized()
    a = Vector((0, 0, 1)) if abs(d.z) < .9 else Vector((1, 0, 0))
    u = a.cross(d).normalized(); v = d.cross(u)
    M = Matrix((u, v, d)).transposed().to_4x4(); M.translation = p0; return M, (p1 - p0).length


def cyl(mat, p0, p1, r, tint, n=12, b=None, r1=None, tone=.08):
    M, L = axis(p0, p1); r1 = r if r1 is None else r1
    b = min(r * .25, .008, L * .3) if b is None else b
    lathe(mat, M, [(r - b, 0), (r, b), (r1, L - b), (r1 - b, L)], tint, n, tone, edge=(0, 2))


def tube(mat, pts, r, tint, n=8, tone=.05):
    pts = [Vector(p) for p in pts]; V, fs, uv, sm = [], [], [], []
    up = None; run = 0; ou = rng.random() * 5
    for i, p in enumerate(pts):
        d = ((pts[min(i + 1, len(pts) - 1)] - p).normalized() + (p - pts[max(i - 1, 0)]).normalized())
        d = d.normalized() if d.length > 1e-6 else Vector((0, 0, 1))
        if up is None:
            a = Vector((0, 0, 1)) if abs(d.z) < .9 else Vector((1, 0, 0)); up = a.cross(d).normalized()
        else: up = (up - d * up.dot(d)).normalized()
        w = d.cross(up)
        rr = r[i] if isinstance(r, (list, tuple)) else r
        for a, b in ring(n, rr): V.append(tuple(p + up * a + w * b))
        if i:
            st = (p - pts[i - 1]).length
            for k in range(n):
                j = (k + 1) % n
                fs.append(((i - 1) * n + k, (i - 1) * n + j, i * n + j, i * n + k))
                uv.append([(run + ou, k * rr), (run + ou, (k + 1) * rr), (run + st + ou, (k + 1) * rr), (run + st + ou, k * rr)]); sm.append(True)
            run += st
    m = (len(pts) - 1) * n
    fs.append(tuple(range(n))[::-1]); uv.append([(0, 0)] * n); sm.append(False)
    fs.append(tuple(range(m, m + n))); uv.append([(0, 0)] * n); sm.append(False)
    emit(mat, V, fs, uv, tint, None, sm, tone)


def prism(mat, T, poly, n0, n1, tint, b=.006, tone=.08):
    """a polygon (anticlockwise, in the frame's u, v) from n0 up to n1, its front edge bevelled"""
    k = len(poly); P = [Vector(p) for p in poly]; I = []
    for i in range(k):
        e0 = (P[i] - P[i - 1]).normalized(); e1 = (P[(i + 1) % k] - P[i]).normalized()
        q = Vector((-e0.y, e0.x)) + Vector((-e1.y, e1.x)); q = q.normalized() if q.length > 1e-6 else Vector((-e0.y, e0.x))
        I.append(P[i] + q * b)
    V = [(p.x, p.y, n0) for p in P] + [(p.x, p.y, n1 - b) for p in P] + [(p.x, p.y, n1) for p in I]
    fs = [tuple(range(k))[::-1], tuple(range(2 * k, 3 * k))]; ed = [0, 0]
    for i in range(k):
        j = (i + 1) % k; fs += [(i, j, k + j, k + i), (k + i, k + j, 2 * k + j, 2 * k + i)]; ed += [0, 1]
    ou = rng.random() * 5
    uv = []
    for f in fs:
        q = [V[i] for i in f]
        if f in fs[:2]: uv.append([(a[0] + ou, a[1]) for a in q])
        else: uv.append([(a[0] + a[1] + ou, a[2]) for a in q])
    M = np.array(T)
    emit(mat, np.array(V) @ M[:3, :3].T + M[:3, 3], fs, uv, tint, ed, None, tone)


def curve(P, k=5):
    """a closed outline through its points, rounded (Catmull-Rom)"""
    n = len(P); out = []
    for i in range(n):
        a, b, c, d = (Vector(P[(i + j) % n]) for j in (-1, 0, 1, 2))
        for q in range(k): t = q / k; out.append(tuple(.5 * ((2 * b) + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3)))
    return out


def pad(mat, T, poly, n0, n1, tint, b=.03, k=4, tone=.04):
    """an upholstered piece: a rounded outline, both its faces swollen over k steps"""
    P = [Vector(p) for p in poly]; n = len(P); c = sum(P, Vector((0, 0))) / n; R = []
    nr = []
    for i in range(n): e = (P[(i + 1) % n] - P[i - 1]).normalized(); nr.append(Vector((-e.y, e.x)))
    if sum((c - P[i]).dot(nr[i]) for i in range(n)) < 0: nr = [-q for q in nr]
    for s in range(k + 1): a = math.pi / 2 * s / k; R.append([(P[i] + nr[i] * b * (1 - math.sin(a)), n0 + b * (1 - math.cos(a))) for i in range(n)])
    for s in range(k + 1): a = math.pi / 2 * s / k; R.append([(P[i] + nr[i] * b * (1 - math.cos(a)), n1 - b * (1 - math.sin(a))) for i in range(n)])
    V = [(q.x, q.y, h) for r_ in R for q, h in r_]; fs, uv = [], []
    for j in range(len(R) - 1):
        for i in range(n): f = (j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i); fs.append(f); uv.append([(V[q][0] + V[q][1], V[q][2]) for q in f])
    sm = [True] * len(fs); m = (len(R) - 1) * n
    for f in (tuple(range(n))[::-1], tuple(range(m, m + n))): fs.append(f); uv.append([V[q][:2] for q in f]); sm.append(False)
    M = np.array(T); area = sum(poly[i][0] * poly[(i + 1) % n][1] - poly[(i + 1) % n][0] * poly[i][1] for i in range(n))
    if area < 0: fs = [f[::-1] for f in fs]; uv = [u[::-1] for u in uv]
    emit(mat, np.array(V) @ M[:3, :3].T + M[:3, 3], fs, uv, tint, None, sm, tone)


_FONT = {}


def text(T, q, size, tint, font='Inter.woff2', mat='paint', hand=.10):
    """words as flat geometry in the frame T, their baseline's left end at its origin"""
    if font not in _FONT: _FONT[font] = bpy.data.fonts.load(os.path.join(bpy.utils.resource_path('LOCAL'), 'datafiles', 'fonts', font))
    c = bpy.data.curves.new('t', 'FONT'); c.body = q; c.font = _FONT[font]; c.size = size; c.resolution_u = 3; o = bpy.data.objects.new('t', c); me = o.to_mesh()
    if len(me.polygons): emit(mat, [tuple(T @ (v.co + Vector((.16 * v.co.y + hand * size * noise.noise(v.co * 5 / size * .3), hand * size * (noise.noise(v.co * 3.3 / size * .3 + Vector((7, 0, 0))) + 1.8 * noise.noise(Vector((v.co.x / size * .8, 3, 0)))), 0)))) for v in me.vertices], [tuple(f.vertices) for f in me.polygons], [[tuple(me.vertices[i].co[:2]) for i in f.vertices] for f in me.polygons], tint, None, None, 0)
    o.to_mesh_clear(); bpy.data.objects.remove(o); bpy.data.curves.remove(c)


def drape(x0, x1, y0, y1, z, solids, nu, nv, grow=.055, frames=60, seed=4):
    """a cloth let fall over boxes (x0, x1, y0, y1, z0, z1) and simulated: its grid of points, rows along y. grow: the cloth's
    own size over its flat outline, which gives it its creases"""
    sc = bpy.data.scenes.new('drape'); r = random.Random(seed); V = [(x0 + (x1 - x0) * j / nu, y0 + (y1 - y0) * i / nv, z + .02 + .02 * r.random()) for i in range(nv + 1) for j in range(nu + 1)]
    n = nu + 1; me = bpy.data.meshes.new('d'); me.from_pydata(V, [], [(i * n + j, i * n + j + 1, (i + 1) * n + j + 1, (i + 1) * n + j) for i in range(nv) for j in range(nu)]); o = bpy.data.objects.new('d', me); sc.collection.objects.link(o)
    for a, b, c, d, e, f in solids:
        q = bpy.data.meshes.new('c'); q.from_pydata([(x, y, h) for x in (a, b) for y in (c, d) for h in (e, f)], [], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]); k = bpy.data.objects.new('c', q); sc.collection.objects.link(k)
        m = k.modifiers.new('b', 'BEVEL'); m.width = .035; m.segments = 3; k.modifiers.new('c', 'COLLISION'); k.collision.thickness_outer = .012; k.collision.cloth_friction = 12
    g = o.vertex_groups.new(name='pin'); g.add([nv * n + j for j in range(n) if V[j][0] > solids[0][0] + .02], 1, 'REPLACE'); g.add([i * n + nu for i in range(nv + 1) if V[i * n][1] > solids[0][2] + .02], .6, 'REPLACE')
    m = o.modifiers.new('cloth', 'CLOTH'); t = m.settings; t.vertex_group_mass = 'pin'; t.quality = 7; t.mass = .5; t.shrink_min = -grow; t.tension_stiffness = t.compression_stiffness = 12; t.shear_stiffness = 6; t.bending_stiffness = 1.5; t.air_damping = 2
    m.collision_settings.distance_min = .012; m.collision_settings.use_self_collision = True; m.collision_settings.self_distance_min = .008; m.point_cache.frame_start = 1; m.point_cache.frame_end = frames; sc.frame_start, sc.frame_end = 1, frames
    w = bpy.context.window; old = w.scene if w else None
    with bpy.context.temp_override(scene=sc, view_layer=sc.view_layers[0]):
        for f in range(1, frames + 1): sc.frame_set(f)
        ev = o.evaluated_get(sc.view_layers[0].depsgraph); q = ev.to_mesh(); P = [[tuple(q.vertices[i * n + j].co) for j in range(n)] for i in range(nv + 1)]; ev.to_mesh_clear()
    bpy.data.scenes.remove(sc); return P


def sheet(mat, P, tint, smooth=True, thick=0, tone=.05, uvs=1.0):
    """a grid of world points P[i][j] (rows, columns); tint a colour or a function (i, j) -> colour"""
    n, m = len(P), len(P[0]); V = [tuple(p) for r in P for p in r]; fs, uv, ts = [], [], []
    ou = rng.random() * 5
    for i in range(n - 1):
        for j in range(m - 1):
            fs.append((i * m + j, i * m + j + 1, (i + 1) * m + j + 1, (i + 1) * m + j))
            a = [V[k] for k in fs[-1]]
            L = (Vector(a[1]) - Vector(a[0])).length; K = (Vector(a[3]) - Vector(a[0])).length
            uv.append([(ou + i * K, j * L), (ou + i * K, (j + 1) * L), (ou + (i + 1) * K, (j + 1) * L), (ou + (i + 1) * K, j * L)])
            ts.append(tint(i, j) if callable(tint) else tint)
    vt = [tint(i - .5, j - .5) for i in range(n) for j in range(m)] if callable(tint) and mat == 'glow' else None
    emit(mat, V, fs, uv, ts, None, [smooth] * len(fs), tone, vt)


def leaf(mat, p, d, s, tint, up=(0, 0, 1)):
    """a small folded leaf at p, pointing along d, its length s"""
    p, d = Vector(p), Vector(d).normalized(); w = d.cross(Vector(up))
    w = w.normalized() if w.length > 1e-3 else Vector((1, 0, 0)); n = w.cross(d)
    V = [p, p + d * s * .5 + w * s * .32 + n * s * .1, p + d * s, p + d * s * .5 - w * s * .32 + n * s * .1]
    emit(mat, [tuple(v) for v in V], [(0, 1, 2), (0, 2, 3)], [[(0, 0), (.5, .3), (1, 0)], [(0, 0), (1, 0), (.5, -.3)]], tint, None, [True, True], .35)


def rnddir(zlo=-1.0):
    while True:
        v = Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-1, 1)))
        if .05 < v.length < 1 and v.normalized().z > zlo: return v.normalized()


# ---------------------------------------------------------------- walls, windows (in a wall's frame: u along, v up, n out)
def walls(x0, x1, y0, y1):
    """the four faces of a block, seen from outside; u = 0 at each face's left end"""
    return dict(front=frame((x0, y0, 0), (1, 0, 0), (0, 0, 1)), right=frame((x1, y0, 0), (0, 1, 0), (0, 0, 1)),
                back=frame((x1, y1, 0), (-1, 0, 0), (0, 0, 1)), left=frame((x0, y1, 0), (0, -1, 0), (0, 0, 1)))


def panels(mat, T, us, vs, holes, n0, n1, tint, b=.017, ties=False, tone=.05):
    """a wall in panels cut on the lines us, vs; holes (u0, u1, v0, v1) left open"""
    if ties:                                               # (a joint too near an opening's edge moves onto it)
        us = [us[0]] + [u for u in us[1:-1] if all(abs(u - c) > .55 for h in holes for c in h[:2])] + [us[-1]]; vs = [vs[0]] + [v for v in vs[1:-1] if all(abs(v - c) > .45 for h in holes for c in h[2:])] + [vs[-1]]; tone = .20
    us = sorted({round(u, 4) for u in us} | {round(c, 4) for h in holes for c in h[:2] if us[0] < c < us[-1]})
    vs = sorted({round(v, 4) for v in vs} | {round(c, 4) for h in holes for c in h[2:] if vs[0] < c < vs[-1]})
    for a, c in zip(us, us[1:]):
        for d, e in zip(vs, vs[1:]):
            mu, mv = (a + c) / 2, (d + e) / 2
            if any(h[0] < mu < h[1] and h[2] < mv < h[3] for h in holes): continue
            box(mat, a, c, d, e, n0, n1, tint, b, tone, T=T)
            if ties:
                for uu in (.3 + .9 * i for i in range(12)):
                    for vv in (.62 + .6 * i for i in range(14)):
                        if not (a + .12 < uu < c - .12 and d + .12 < vv < e - .12): continue
                        o = T @ Vector((uu, vv, n1)); nn = (T.to_3x3() @ Vector((0, 0, 1)))
                        cyl('concrete', o - nn * .004, o + nn * .002, .026, tuple(q * .30 for q in tint), 14, .001); M_, _ = axis(o, o + nn); lathe('concrete', M_, [(.027, .001), (.030, .006), (.036, .001)], tuple(min(1, q * 1.15) for q in tint), 14, caps=False)


def boards(T, u0, u1, v0, v1, holes, tint, h=.185, n=0.0, clip=None, mat='wood', tone=.20, studs=False):
    """lapped boards laid level, cut round the openings; clip(v) gives their two ends under a gable"""
    k = max(1, round((v1 - v0) / h)); h = (v1 - v0) / k
    for i in range(k):
        a, c = v0 + i * h, v0 + (i + 1) * h; m = (a + c) / 2
        s0, s1 = u0, u1
        if clip: q = clip(m); s0, s1 = max(u0, q[0]), min(u1, q[1])
        spans = [(s0, s1)]
        for o in holes:
            if o[2] < m < o[3]:
                nx = []
                for p, q in spans:
                    if o[1] <= p or o[0] >= q: nx.append((p, q)); continue
                    if o[0] > p: nx.append((p, o[0]))
                    if o[1] < q: nx.append((o[1], q))
                spans = nx
        for p, q in spans:
            x = p
            while x < q - .01:
                L = 9 if q - x < 3.9 else (1.82, 3.64, 2.73)[i % 3] if x == p else 3.64; e = q if q - x - L < .6 else x + L
                if e - x > .03:
                    q_ = rng.random(); w_ = 1.16 if q_ < .04 else .80 if q_ < .10 else 1; j_ = .045 if q_ > .92 else .022
                    obox(mat, T, ((x + e) / 2 + rng.uniform(-.001, .001), m + .010 + rng.uniform(-.003, .003), n + .024 + rng.uniform(0, .004)), (e - x - .004, h + .022, .022),
                         tuple(v * w_ for v in tint), .005, tone, Matrix.Rotation(-.19 + rng.uniform(-j_, j_), 4, 'X') @ Matrix.Rotation(rng.uniform(-.003, .003), 4, 'Z'))
                    for g_ in (x + .05, e - .05) if e - x > .3 else (): o_ = T @ Vector((g_, m - h * .22, n + .034)); nn_ = T.to_3x3() @ Vector((0, 0, 1)); cyl('metal', o_, o_ + nn_ * .008, .008, C['rust'], 6, .001)
                x = e
    if studs:                                              # (battens over the joints, in lengths between the openings)
        k_ = max(1, round((u1 - u0) / 1.4)); du = (u1 - u0) / k_; u = u0 + du
        while u < u1 - .2:
            z_ = v1 if not clip else min(v1, next((v0 + i * .05 for i in range(200) if not clip(v0 + i * .05)[0] + .1 < u < clip(v0 + i * .05)[1] - .1), v1)); sp = [(v0, z_)]
            for o in holes:
                if o[0] - .03 < u < o[1] + .03: sp = [w for a, c in sp for w in ((a, min(c, o[2])), (max(a, o[3]), c)) if w[1] - w[0] > .08]
            for a, c in sp: box('wood', u - .017, u + .017, a, c, n + .012, n + .082, tuple(q * .8 for q in tint), .005, .15, T=T)
            u += du


C = {k: lin(v) for k, v in dict(
    conc='#7a6c92', conc2='#786e8c', concd='#606c86', cap='#3b3850', frame='#2e2a3d', alu='#8e8fa8', shut='#7c8a96', shutd='#46505e',
    door='#945040', doord='#5e3430', navy='#5f627f', navyd='#5c596e', navyl='#56608a', post='#665c70', tile='#646872', tiled='#484c56',
    plas='#a29478', plasd='#877a64', rose='#b29a92', oak='#94603c', oakd='#663e2a', floor='#805c42', teal='#23606a', teald='#17424a', ink='#1b1c26',
    white='#d9d4d2', paper='#e8ded0', steel='#8c90a4', galv='#9a9fb2', green='#4c6a3c', greend='#33503a', red='#a02c34', stone='#7c7c90',
    soil='#3a2c28', terra='#96583c', brass='#a9874a', rust='#7c4a34', rail='#ffffff', tatami='#9a9460', ply='#a87c50', black='#14141c').items()}


def glass(T, u0, u1, v0, v1, n): box('glass', u0, u1, v0, v1, n - .003, n + .003, (.8, .85, .95), .001, 0, T=T)


def bars(T, u0, u1, v0, v1, n0, n1, fr, tint, mat='metal', b=.005):
    """a rectangular frame, fr its members' width"""
    box(mat, u0, u1, v1 - fr, v1, n0, n1, tint, b, T=T); box(mat, u0, u1, v0, v0 + fr, n0, n1, tint, b, T=T)
    box(mat, u0, u0 + fr, v0 + fr, v1 - fr, n0, n1, tint, b, T=T); box(mat, u1 - fr, u1, v0 + fr, v1 - fr, n0, n1, tint, b, T=T)


def folds(T, u0, u1, v0, v1, n, tint, k=9, amp=.03, mat='cloth', col=None, rows=6):
    """a hanging cloth in folds; col(fu, fv, fold) its colour when it glows"""
    m = max(12, int(k * 11)); ph = rng.random() * 6; P = []; w_ = [rng.uniform(.55, 1.5) for _ in range(k)]; c_ = np.concatenate([[0], np.cumsum(w_)]) / sum(w_); sh = [rng.uniform(.6, 1.35) for _ in range(k + 1)]
    for i in range(rows + 1):
        fv = i / rows; row = []
        for j in range(m + 1):
            fu = j / m; q = min(k - 1, int(np.searchsorted(c_, fu, 'right')) - 1); t = (fu - c_[q]) / (c_[q + 1] - c_[q]); a = math.sin(2 * math.pi * t + .5 * math.sin(2.2 * fv + q)); a = math.copysign(abs(a) ** .72, a)
            row.append(T @ Vector((u0 + (u1 - u0) * fu + .010 * math.sin(3 * fv + q), v1 + (v0 - v1) * fv, n + amp * sh[q] * a * (.45 + .55 * min(1, fv * 2.2)) + .008 * math.sin(5 * fv + q * 1.7))))
        P.append(row)
    f = (lambda i, j: col((j + .5) / m, (i + .5) / rows, math.sin((j + .5) / m * k * 2 * math.pi + ph))) if col else tint
    sheet(mat, P, f, tone=.03)


def window(T, u0, u1, v0, v1, n=-.05, sash=2, tint=None, mat='metal', fr=.045, sill=True, hood=False, grille=False, midrail=False, clear=True):
    """a sliding window in its opening: outer frame, sashes one behind the other, glass, catch, sill, hood, grille"""
    t = tint or C['frame']; w = u1 - u0
    bars(T, u0, u1, v0, v1, n - .05, n + .05, fr, t, mat)
    a, c = u0 + fr, u1 - fr; sw = (c - a) / sash
    for i in range(sash):
        s0 = a + i * sw - (.02 if i else 0); s1 = a + (i + 1) * sw + (.02 if i < sash - 1 else 0); k = n + (.018 if i % 2 else -.018)
        bars(T, s0, s1, v0 + fr, v1 - fr, k - .014, k + .014, .038, tuple(q * 1.15 for q in t), mat, .004)
        if midrail: box(mat, s0 + .038, s1 - .038, (v0 + v1) / 2 - .012, (v0 + v1) / 2 + .012, k - .012, k + .012, t, .003, T=T)
        if clear: glass(T, s0 + .036, s1 - .036, v0 + fr + .036, v1 - fr - .036, k)
    if sash == 2: box('metal', (a + c) / 2 - .02, (a + c) / 2 + .02, (v0 + v1) / 2, (v0 + v1) / 2 + .07, n - .055, n - .03, C['steel'], .004, T=T)
    if sill:
        box(mat, u0 - .06, u1 + .06, v0 - .05, v0, -.05, .09, t, .008, T=T); box(mat, u0 - .04, u1 + .04, v0 - .075, v0 - .05, -.02, .055, t, .005, T=T)
    if hood:
        obox(mat, T, ((u0 + u1) / 2, v1 + .09, .12), (w + .24, .022, .30), t, .005, R=Matrix.Rotation(.22, 4, 'X'))
        for q in (u0 - .08, u1 + .08): box(mat, q - .012, q + .012, v1 + .0, v1 + .09, 0, .2, t, .004, T=T)
    if grille:
        for q in (v0 + .06, v1 - .06): box('metal', u0 - .03, u1 + .03, q - .012, q + .012, .055, .075, C['steel'], .003, T=T)
        k = max(3, int(w / .09))
        for i in range(k + 1): box('metal', u0 + w * i / k - .008, u0 + w * i / k + .008, v0 + .02, v1 - .02, .06, .078, C['steel'], .003, T=T)


def ventcap(T, u, v, r=.08, tint=None):
    t = tint or C['alu']
    o = T @ Vector((u, v, 0)); nn = T.to_3x3() @ Vector((0, 0, 1)); M, _ = axis(o, o + nn)
    lathe('metal', M, [(r * 1.3, 0), (r * 1.3, .012), (r, .016), (r, .06), (r * .8, .11), (r * .3, .13), (0.001, .132)], t, 16)
    for i in range(4): box('metal', u - r * .75, u + r * .75, v - r * .7 + i * r * .28, v - r * .7 + i * r * .28 + .008, .06, .125, C['cap'], .002, T=T)


def acunit(T, u, v, w=.78, h=.56, d=.29, tint=None, feet=True):
    """an outdoor unit: case, fan grille, blades, label, feet, its hose"""
    t = tint or C['white']; n = .10
    box('plastic', u, u + w, v, v + h, n, n + d, t, .018, T=T)
    c = (u + w * .36, v + h * .5); r = h * .41
    o = T @ Vector((*c, n + d)); nn = T.to_3x3() @ Vector((0, 0, 1)); M, _ = axis(o, o + nn)
    lathe('metal', M, [(r * 1.04, -.002), (r * 1.04, .012), (r * .97, .016), (r * .97, -.0)], tuple(q * .7 for q in t), 28, caps=False)
    lathe('plastic', M, [(r * .97, .002), (.001, .002)], C['black'], 28, caps=False)
    for i in range(1, 6): lathe('metal', M, [(r * i / 6 - .003, .012), (r * i / 6, .016), (r * i / 6 + .003, .012)], t, 28, caps=False)
    for i in range(8):
        a = math.pi * i / 8
        obox('metal', T, (c[0], c[1], n + d + .013), (2 * r * .96, .006, .006), t, .001, R=Matrix.Rotation(a, 4, 'Z'))
    for i in range(5): obox('plastic', T, (c[0] + .5 * r * math.cos(i * 1.256), c[1] + .5 * r * math.sin(i * 1.256), n + d + .005), (r * .75, r * .42, .004), C['cap'], .001, R=Matrix.Rotation(i * 1.256, 4, 'Z') @ Matrix.Rotation(.25, 4, 'X'))
    for i in range(7): box('plastic', u + w * .76, u + w * .96, v + h * (.28 + i * .07), v + h * (.28 + i * .07) + .012, n + d - .002, n + d + .006, tuple(q * .75 for q in t), .003, T=T)
    if feet:
        for q in (u + .1, u + w - .16): box('metal', q, q + .06, v - .06, v, n - .02, n + d + .02, C['galv'], .005, T=T)


def pipe(T, pts, r=.035, tint=None, mat='metal', clips=True, n=10):
    t = tint or C['steel']; P = [T @ Vector(p) for p in pts]
    Q = [P[0]]                                              # (rounded elbows)
    for a, b, c in zip(P, P[1:], P[2:]):
        k = min(r * 2.2, (a - b).length * .4, (c - b).length * .4); p, q = b + (a - b).normalized() * k, b + (c - b).normalized() * k
        for i in range(5): s = i / 4; Q.append(p * (1 - s) ** 2 + b * 2 * s * (1 - s) + q * s * s)
    Q.append(P[-1]); tube(mat, Q, r, t, n)
    if clips:
        for a, b in zip(pts, pts[1:]):
            a, b = Vector(a), Vector(b); L = (b - a).length
            for i in range(1, int(L / 1.1) + 1):
                p = a + (b - a) * (i / (int(L / 1.1) + 1)); d = (b - a).normalized()
                M, _ = axis(T @ (p - d * .012), T @ (p + d * .012))
                lathe('metal', M, [(r + .001, 0), (r + .008, .002), (r + .008, .022), (r + .001, .024)], tuple(q * .8 for q in t), n, caps=False)
                box('metal', p.x - .012, p.x + .012, p.y - .012, p.y + .012, 0, max(.01, p.z - r), tuple(q * .8 for q in t), .003, T=T)


def meterbox(T, u, v, w=.34, h=.5, d=.14, tint=None):
    t = tint or C['alu']
    box('metal', u, u + w, v, v + h, 0, d, t, .012, T=T); box('metal', u + .02, u + w - .02, v + .02, v + h - .02, d - .004, d + .01, t, .006, T=T)
    box('plastic', u + w * .2, u + w * .8, v + h * .52, v + h * .84, d + .006, d + .014, C['ink'], .004, T=T)
    box('paper', u + w * .28, u + w * .72, v + h * .62, v + h * .74, d + .014, d + .016, C['paper'], .001, T=T)
    for i in range(4): box('plastic', u + w * (.32 + .1 * i), u + w * (.32 + .1 * i) + .012, v + h * .65, v + h * .71, d + .016, d + .018, C['ink'], .001, T=T)
    box('metal', u + w - .055, u + w - .035, v + h * .3, v + h * .42, d + .01, d + .03, C['steel'], .004, T=T)


# ---------------------------------------------------------------- plants
def bush(x0, x1, y0, y1, z0, z1, n, cols, s=.07, mat='leaf'):
    """a clipped hedge: a rounded block of leaves, denser on its skin, uneven on its top"""
    cx, cy, cz = (x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2; hx, hy, hz = (x1 - x0) / 2, (y1 - y0) / 2, (z1 - z0) / 2
    lumps = [(rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(.08, .3), rng.uniform(-.13, .13)) for _ in range(9)]
    seg = 14; P = []
    for i in range(8):                                     # the dark core, so no light passes
        a = -math.pi / 2 + math.pi * i / 7; P.append([])
        for j in range(seg + 1):
            b = 2 * math.pi * j / seg; f = lambda q: math.copysign(abs(q) ** .5, q)
            P[-1].append((cx + hx * .86 * f(math.cos(a)) * f(math.cos(b)), cy + hy * .86 * f(math.cos(a)) * f(math.sin(b)), cz + hz * .88 * f(math.sin(a))))
    sheet('leaf', P, tuple(q * .3 for q in cols[0]))
    for _ in range(int(n / 130)): q = Vector((rng.uniform(x0, x1), rng.uniform(y0, y1), z1 - .06)); e = q + Vector((rng.uniform(-.06, .06), rng.uniform(-.06, .06), rng.uniform(.10, .24))); tube('bark', [q, e], [.005, .002], C['oakd'], 5); [leaf(mat, q.lerp(e, t), rnddir(-.1), s * .9, rng.choice(cols), rnddir()) for t in (.4, .55, .7, .85, 1)]
    for _ in range(n):
        d = rnddir(-.7); m = max(abs(d.x), abs(d.y), abs(d.z)); q = d / m; q = d * .14 + q * .86
        k = rng.uniform(.80, 1.0) + (rng.random() ** 6) * .16
        top = sum(l[3] * math.exp(-((q.x - l[0]) ** 2 + (q.y - l[1]) ** 2) / l[2]) for l in lumps) if q.z > .3 else 0
        p = (cx + q.x * hx * k, cy + q.y * hy * k, cz + q.z * hz * k + top)
        c = rng.choice(cols); g = .55 + .6 * (q.z * .5 + .5) * k
        leaf(mat, p, (d + rnddir() * .9), s * rng.uniform(.7, 1.3), tuple(v * g for v in c), rnddir())


def crown(c, r, n, cols, s, mat='leaf', flat=.6):
    c = Vector(c)
    for _ in range(n):
        d = rnddir(); k = rng.random() ** .45
        p = c + Vector((d.x * r * k, d.y * r * k, d.z * r * k * flat)); t = rng.choice(cols); g = .6 + .5 * (d.z * .5 + .5)
        leaf(mat, p, Vector((d.x, d.y, d.z * .3 - .15)) + rnddir() * .6, s * rng.uniform(.7, 1.25), tuple(v * g for v in t), rnddir())


def globe(r, h, n=14): return [(max(.02, r * max(0, math.sin(math.pi * i / n)) ** .8), h * (1 - math.cos(math.pi * i / n)) / 2) for i in range(n + 1)]


def pot(x, y, z, r, h, tint, n=18, mat='terra'):
    lathe(mat, Matrix.Translation((x, y, z)), [(r * .7, 0), (r * .72, .005), (r * .92, h * .8), (r, h * .8), (r, h), (r * .88, h), (r * .85, h * .86), (.001, h * .86)], tint, n)
    lathe('soil', Matrix.Translation((x, y, z + h * .87)), [(r * .86, 0), (.001, .01)], C['soil'], n, caps=False)


def books(x0, x1, y0, z, hs, cols, d=.17, lean=.2):
    """a run of books standing on a shelf, their spines toward the street"""
    x = x0
    while x < x1 - .012:
        w = min(rng.uniform(.024, .055), x1 - x); h = rng.uniform(*hs); t = rng.choice(cols); q = rng.uniform(-.004, .012)
        if lean and rng.random() < .10 and x1 - x > .14:                                    # (one leaning on its neighbour)
            obox('cloth', ID, (x + w / 2 + .035, y0 + q + d / 2, z + h / 2 + .004), (w - .002, d, h), t, .004, .25, Matrix.Rotation(-.17, 4, 'Y')); x += w + .075; continue
        box('cloth', x, x + w - .002, y0 + q, y0 + q + d, z, z + h, t, .004, .25)
        if rng.random() < .75:
            for k in (.72, .8, .2)[:rng.randint(1, 3)]: box('paper', x + w * .18, x + w * .82 - .002, y0 + q - .0012, y0 + q + .002, z + h * k, z + h * k + rng.choice((.006, .02)), C['brass'] if rng.random() < .5 else C['paper'], .0005)
        x += w


def figurine(x, y, z, h, a, b):
    """a small armoured figure of plates, on its base (an invented one)"""
    k = h / .3; B = lambda x0, x1, z0, z1, t, y0=-.03, y1=.03, R=None: box('plastic', x + x0 * k, x + x1 * k, y + y0 * k, y + y1 * k, z + z0 * k, z + z1 * k, t, .004 * k, .15, R)
    cyl('plastic', (x, y, z), (x, y, z + .012 * k), .062 * k, C['ink'], 16)
    for s in (-1, 1):
        B(s * .045 - .018, s * .045 + .018, .012, .03, a, -.045, .03); B(s * .04 - .014, s * .04 + .014, .03, .075, b); B(s * .034 - .018, s * .034 + .018, .075, .13, a)
        B(s * .078 - .03, s * .078 + .03, .195, .235, b, -.036, .036, Matrix.Rotation(s * .35, 4, 'Y')); B(s * .095 - .013, s * .095 + .013, .13, .195, a, R=Matrix.Rotation(-s * .3, 4, 'Y'))
        B(s * .112 - .015, s * .112 + .015, .105, .135, b)
    B(-.04, .04, .13, .165, b); B(-.05, .05, .165, .225, a, -.036, .036); B(-.022, .022, .185, .21, b, -.044, -.03)
    B(-.022, .022, .23, .272, a, -.028, .028); B(-.03, .03, .266, .278, b, -.03, .03)
    for s in (-1, 1): B(s * .02 - .004, s * .02 + .004, .272, .305, b, -.005, .005, Matrix.Rotation(s * .4, 4, 'Y'))


# ---------------------------------------------------------------- lights
LAMPS = []


def lamp(name, p, watts, col, r=.12, kind='POINT', size=None, aim=None): LAMPS.append((GROUP[0], name, p, watts, lin(col), r, kind, size, aim))


# ================================================================ the left house: concrete, the study upstairs
LX0, LX1 = X(488), X(601)
GY = YF + .24                             # the ground floor's front, under the upper floor
ZB = Z(572.6)                             # the underside of the upper floor
ZT = Z(467)                               # the parapet's top
ZR = ZT - .62                             # the roof's floor
FL = 4.40                                 # the study's floor
CE = 7.36                                 # its ceiling
G0, G1 = X(511), X(597)                   # the big window's opening
GZ0, GZ1 = Z(555.2), Z(501)


d_strip = [0, 0]


def study_house():
    group('study_house')
    wt = .2
    T = walls(LX0, LX1, YF, YB); TG = walls(LX0, LX1, GY, YB)
    D = YB - YF; WI = LX1 - LX0
    U = lambda x: x - LX0
    con, con2, cond = C['conc'], C['conc2'], C['concd']
    # upper floor: front
    bw = (U(G0), U(G1), GZ0, GZ1)
    panels('concrete', T['front'], [0, U(G0), U(X(567)), U(G1), WI], [ZB, GZ0, GZ1, ZT - .05], [bw], -wt, 0, con, ties=True)
    # right side (the plaza's): its painted ledge, a small window, a high one
    hr2 = [(1.15, 2.35, 5.55, 6.55), (4.3, 5.2, 5.75, 6.65)]
    hr1 = [(1.3, 1.9, 1.55, 2.75), (4.05, 5.0, .39, 2.45)]
    panels('concrete', T['right'], [wt, 1.6, 3.2, 4.7, D - wt], [ZB, 4.30, 5.55, 6.75, ZT - .05], hr2, -wt, 0, con2, ties=True)
    panels('concrete', TG['right'], [wt, 1.6, 3.2, 4.7, D - .24 - wt], [PAVE - .3, .45, 1.95, ZB], hr1, -wt, 0, cond, ties=True)
    hb2 = [(.5, 2.0, 5.2, 6.7), (3.3, 4.5, 4.42, 6.55)]
    hb1 = [(.55, 1.4, .39, 2.45), (2.6, 4.4, 1.35, 2.5)]
    panels('concrete', T['back'], [0, 1.4, 2.8, 4.1, WI], [ZB, 4.30, 5.55, 6.75, ZT - .05], hb2, -wt, 0, con2, ties=True)
    panels('concrete', T['back'], [0, 1.4, 2.8, 4.1, WI], [PAVE - .3, .45, 1.95, ZB], hb1, -wt, 0, cond, ties=True)
    hl2 = [(1.2, 2.2, 5.6, 6.5), (4.0, 4.6, 5.6, 6.5)]
    hl1 = [(1.6, 2.6, 1.7, 2.5)]
    panels('concrete', T['left'], [wt, 1.6, 3.2, 4.7, D - wt], [ZB, 4.30, 5.55, 6.75, ZT - .05], hl2, -wt, 0, con2, ties=True)
    panels('concrete', TG['left'], [wt, 1.6, 3.2, 4.7, D - wt - .24], [PAVE - .3, .45, 1.95, ZB], hl1, -wt, 0, cond, ties=True)
    # ground floor's front: shutter and door
    s0, s1, sz1 = X(509.5, GY), X(563.5, GY), Z(586, GY)
    d0, d1, dz0, dz1 = X(572.5, GY), X(591.5, GY), Z(636, GY), Z(576.5, GY)
    TF = TG['front']
    panels('concrete', TF, [0, U(s0), U(s1), U(d0), U(d1), WI], [PAVE - .3, dz0, sz1, dz1, ZB], [(U(s0), U(s1), PAVE - .3, sz1), (U(d0), U(d1), dz0, dz1)], -wt, 0, cond, ties=True)
    box('concrete', LX0 + .02, LX1 - .02, YF + .02, YB - .02, 3.42, 3.62, cond, .01)       # the slab (its underside is the overhang's)
    box('metal', LX0, LX1, YF - .012, YF + .03, ZB - .035, ZB + .012, C['cap'], .004)     # the drip edge
    # parapet's coping, the two flashing seams
    for a, b_, c, d in ((LX0 - .06, LX1 + .06, YF - .06, YF + .26), (LX0 - .06, LX1 + .06, YB - .26, YB + .06)):
        k = 3
        for i in range(k): box('metal', a + (b_ - a) * i / k + .002, a + (b_ - a) * (i + 1) / k - .002, c, d, ZT - .055, ZT, C['cap'], .01)
    for a, b_ in ((LX0 - .06, LX0 + .26), (LX1 - .26, LX1 + .06)):
        for i in range(3): box('metal', a, b_, YF + .26 + (D - .52) * i / 3 + .002, YF + .26 + (D - .52) * (i + 1) / 3 - .002, ZT - .055, ZT, C['cap'], .01)
    # --- the study's window: its lintel, reveal, dark frame, mullion, sill
    y = YF
    box('wood', G0 - .10, G1 + .10, y - .05, y + .16, GZ1, Z(498), lin('#3a2620'), .01)
    box('metal', G0 - .12, G1 + .12, y - .075, y - .03, Z(498), Z(498) + .025, C['cap'], .004)
    f = .085
    for a, b_, c, d in ((G0, G1, GZ1 - f, GZ1), (G0, G1, GZ0, GZ0 + f), (G0, G0 + f, GZ0 + f, GZ1 - f), (G1 - f, G1, GZ0 + f, GZ1 - f)):
        box('metal', a, b_, y + .03, y + .15, c, d, C['frame'], .008)
    mu0, mu1 = X(566.3), X(568.6)
    box('metal', mu0, mu1, y + .02, y + .15, GZ0 + f, GZ1 - f, C['frame'], .008)
    for a, b_ in ((G0 + f, mu0), (mu1, G1 - f)):
        bars(T['front'], U(a), U(b_), GZ0 + f, GZ1 - f, -.115, -.075, .028, C['cap'], b=.004); glass(T['front'], U(a) + .02, U(b_) - .02, GZ0 + f + .02, GZ1 - f - .02, -.095)
    box('metal', mu1 + .02, mu1 + .045, y + .055, y + .08, 5.2, 5.45, C['steel'], .006)       # the sliding pane's pull
    box('concrete', G0 - .10, G1 + .10, y - .075, y + .06, GZ0 - .075, GZ0, C['conc'], .01)    # the sill, its drip
    for q in (G0 + .02, G1 - .02): box('concrete', q - .03, q + .03, y - .06, y, GZ0 - .13, GZ0 - .075, con2, .008)
   
   
    # --- the shutter: guides, box, slats, bottom bar, lock, handles
    y = GY
    box('metal', s0 - .03, s1 + .03, y - .04, y + .2, Z(591, GY), sz1 + .02, C['shutd'], .012)
    box('metal', s0 - .05, s1 + .05, y - .055, y + .0, sz1 + .02, sz1 + .05, C['cap'], .006)
    for q in (s0, s1 - .07): box('metal', q, q + .07, y - .035, y + .12, PAVE, Z(591, GY), C['steel'], .010); [cyl('metal', (q + .035, y - .034, z_), (q + .035, y - .042, z_), .010, C['galv'], 8) for z_ in (.5, 1.2, 1.9, 2.4)]
    z = PAVE + .13; sh = .0775
    while z < Z(591, GY) - .005:                            # each slat rounded: a face, a curled foot
        zz = min(z + sh, Z(591, GY)); q = rng.uniform(-.004, .004)
        obox('metal', ID, ((s0 + s1) / 2, y + .05 + q, (z + zz) / 2 + .004), (s1 - s0 - .12, .018, zz - z - .012), tuple(a_ * (1 - k_) + b_ * k_ for a_, b_ in zip(C['shut'], C['rust']) for k_ in (max(0, .55 - (z - PAVE) * 1.1),)), .006, .16, Matrix.Rotation(.10 + rng.uniform(-.03, .03), 4, 'X') @ Matrix.Rotation(rng.uniform(-.0015, .0015), 4, 'Y'))
        box('metal', s0 + .06, s1 - .06, y + .034, y + .054, z - .006, z + .008, C['shutd'], .005)
        z += sh
    box('metal', s0 + .06, s1 - .06, y + .005, y + .075, PAVE + .01, PAVE + .135, C['galv'], .012)
    for _ in range(26): a = rng.uniform(s0 + .1, s1 - .3); z_ = PAVE + .14 + rng.random() ** 2 * 1.3; obox('metal', ID, (a, y + .037, z_), (rng.uniform(.04, .22), .003, rng.uniform(.006, .02)), rng.choice([C['rust'], C['shutd'], C['alu']]), .001, .3, Matrix.Rotation(rng.uniform(-.12, .12), 4, 'Y'))
    box('rubber', s0 + .06, s1 - .06, y + .03, y + .065, PAVE - .005, PAVE + .012, C['ink'], .004)
    m = (s0 + s1) / 2
    box('metal', m - .10, m + .10, y - .012, y + .02, PAVE + .22, PAVE + .28, C['steel'], .006); cyl('metal', (m, y + .03, PAVE + .36), (m, y + .005, PAVE + .36), .030, C['brass'], 14)
    for q in (m - .6, m + .6): tube('metal', [(q - .06, y + .02, PAVE + .06), (q - .06, y - .01, PAVE + .06), (q + .06, y - .01, PAVE + .06), (q + .06, y + .02, PAVE + .06)], .009, C['steel'], 8)
    for k in range(9): box('metal', rng.uniform(s0 + .1, s1 - .3), 0, 0, 0, 0, 0, C['rust']) if False else None
    # --- the wooden door: a reveal, the leaf of upright boards, its handle, hinges, sill, lamp over the reveal
    rz = lambda r: Z(r, GY)
    for q0, q1 in ((d0, d0 + .05), (d1 - .05, d1)): box('wood', q0, q1, y - .02, y + .18, dz0, dz1, C['doord'], .006)
    box('wood', d0 + .05, d1 - .05, y - .02, y + .18, dz1 - .055, dz1, C['doord'], .006)
    d_strip[:] = [d0 + .05, X(576.4, GY) - .03]
    l0, l1 = X(576.4, GY), d1 - .055                                 # the fixed lit strip left of the leaf, then the leaf
    box('wood', l0 - .03, l0, y + .06, y + .17, dz0, dz1 - .055, C['doord'], .005)
    glass(ID, 0, 0, 0, 0, 0) if False else box('glass', d0 + .045, l0 - .025, y + .117, y + .123, dz0 + .02, dz1 - .05, (.8, .85, .95), .001, 0)
    for zz in (.9, 1.7, 2.5): box('wood', d0 + .05, l0 - .03, y + .10, y + .14, dz0 + zz, dz0 + zz + .02, C['doord'], .003)
    k = 6
    for i in range(k):
        a, b_ = l0 + (l1 - l0) * i / k, l0 + (l1 - l0) * (i + 1) / k
        box('wood', a + .001, b_ - .001, y + .10, y + .145, dz0 + .02, dz1 - .07, C['door'], .006, .22)
    for zz in (dz0 + .09, dz0 + 2.18): box('wood', l0 + .01, l1 - .01, y + .088, y + .104, zz, zz + .10, C['door'], .006)
    hx, hz = X(588, GY), rz(608.5)
    box('metal', hx - .025, hx + .025, y + .082, y + .1, hz - .10, hz + .09, C['brass'], .006)
    tube('metal', [(hx, y + .09, hz), (hx, y + .04, hz), (hx - .012, y + .03, hz), (hx - .13, y + .03, hz)], .011, C['brass'], 8)
    cyl('metal', (hx, y + .084, hz - .06), (hx, y + .072, hz - .06), .013, C['brass'], 12)
    for zz in (dz0 + .3, dz0 + 1.3, dz0 + 2.3): cyl('metal', (l1 + .0, y + .09, zz), (l1 + .0, y + .09, zz + .10), .011, C['brass'], 10)
    box('metal', d0 + .04, d1 - .04, y + .0, y + .19, dz0 - .02, dz0 + .015, C['steel'], .005)
    box('concrete', d0 - .12, d1 + .12, y - .20, y + .1, PAVE - .05, dz0 - .02, cond, .015)                 # the step
    box('rubber', d0 + .06, d1 - .06, y - .19, y - .02, dz0 - .022, dz0 - .008, C['ink'], .006)             # its mat
    lamp('door', ((d0 + l0) / 2 + .06, y - .13, dz1 - .12), 24, '#ff8a55', .05)
    cyl('metal', ((d0 + d1) / 2, y - .12, ZB), ((d0 + d1) / 2, y - .12, ZB - .02), .06, C['cap'], 18); cyl('glow', ((d0 + d1) / 2, y - .12, ZB - .02), ((d0 + d1) / 2, y - .12, ZB - .026), .045, tuple(q * 1.5 for q in lin('#ffb27a')), 18)
    # letterbox, intercom, number, on the pier
    box('metal', X(594.2), X(598.8), y - .07, y, 1.45, 1.75, C['cap'], .01); box('metal', X(594.8), X(598.2), y - .078, y - .06, 1.66, 1.70, C['steel'], .004)
    box('plastic', X(595.4), X(597.4), y - .03, y, 1.95, 2.10, C['alu'], .006); cyl('plastic', (X(596.4), y - .03, 1.99), (X(596.4), y - .036, 1.99), .012, C['ink'], 10)
    # --- the right side: ledge, windows, meter, pipes, door
    TR, TRG = T['right'], TG['right']
    box('metal', .02, D, 4.255, 4.30, -.02, .05, C['cap'], .008, T=TR)
    window(TR, *hr2[0], tint=C['frame'], hood=False); window(TR, *hr2[1], sash=1, tint=C['frame'])
    window(TRG, *hr1[0], sash=1, tint=C['frame'], grille=True)
    door_plain(TRG, *hr1[1])
    meterbox(TRG, 2.35, 1.45); meterbox(TRG, 2.80, 1.55, .26, .36, .12)
    pipe(TRG, [(2.5, 1.95, .05), (2.5, 3.2, .05)], .022); pipe(TRG, [(2.93, 1.91, .04), (2.93, 2.6, .04), (3.4, 2.6, .04), (3.4, 3.35, .04)], .016)
    pipe(TR, [(5.75, .2, .07), (5.75, ZT - .55, .07)], .042, C['cap']); box('metal', 5.62, 5.88, ZT - .62, ZT - .36, .0, .12, C['cap'], .012, T=TR)
    pipe(TRG, [(2.25, .15, .03), (2.25, .9, .03), (2.44, .9, .03), (2.44, 1.45, .03)], .018, C['galv'])
    ventcap(TR, 3.0, 6.4); ventcap(TR, 3.45, 6.4, .06); ventcap(TRG, 3.5, 2.9, .06)
    ventcap(TR, 3.68, 4.75, .05)
    # --- the back: balcony door, windows, stair down to the yard, its lamps
    TB = T['back']
    window(TB, *hb2[0], hood=True); window(TB, *hb2[1], sash=2, sill=False)
    window(TB, *hb1[1], sash=2, grille=True, hood=True); door_plain(TB, *hb1[0], tint=C['shut'])
    bx0, bx1 = 2.75, WI - .1                                 # the back balcony
    box('concrete', bx0, bx1, 4.22, 4.38, 0, 1.0, con2, .012, T=TB); box('metal', bx0 - .02, bx1 + .02, 4.36, 4.40, .97, 1.02, C['cap'], .005, T=TB)
    for q0, q1, a in ((bx0, bx1, 'n'), (0, .97, 'l'), (0, .97, 'r')):
        n = int((q1 - q0) / .105)
        for i in range(n + 1):
            s = q0 + (q1 - q0) * i / n
            if a == 'n': box('metal', s - .008, s + .008, 4.44, 5.36, .952, .968, C['cap'], .003, T=TB)
            else: u = bx0 + .02 if a == 'l' else bx1 - .02; box('metal', u - .008, u + .008, 4.44, 5.36, s - .008, s + .008, C['cap'], .003, T=TB)
    for zz, r in ((5.38, .022), (4.45, .014)):
        box('metal', bx0, bx1, zz - r, zz + r, .935, .985, C['cap'], .006, T=TB)
        for u in (bx0 + .02, bx1 - .02): box('metal', u - .025, u + .025, zz - r, zz + r, 0, .935, C['cap'], .006, T=TB)
    acunit(TB, 4.55, 4.46, tint=C['white'])
    cyl('metal', TB @ Vector((3.0, 6.75, .55)), TB @ Vector((5.3, 6.75, .55)), .014, C['alu'], 10)          # the drying pole and a towel
    for u in (3.05, 5.25): box('metal', u - .012, u + .012, 6.73, 6.77, 0, .6, C['steel'], .004, T=TB)
    folds(TB, 4.55, 5.05, 5.9, 6.77, .565, lin('#7f93b8'), 2, .055, rows=14); folds(TB, 3.9, 4.35, 6.05, 6.77, .565, lin('#c79a92'), 2, .06, rows=14); [box('wood', u - .008, u + .008, 6.73, 6.80, .553, .58, C['oak'], .003, T=TB) for u in (3.95, 4.3, 4.6, 5.0)]
    pipe(TB, [(2.3, .2, .07), (2.3, ZT - .5, .07)], .045, C['cap']); box('metal', 2.18, 2.42, ZT - .52, ZT - .28, 0, .15, C['cap'], .012, T=TB); box('metal', 2.24, 2.36, ZT - .30, ZT - .2, -.02, .10, C['cap'], .008, T=TB); ventcap(TB, .25, 6.3); ventcap(TB, 1.75, 2.85)
    box('metal', 1.75, 2.15, 1.0, 1.75, 0, .22, C['white'], .02, T=TB); box('plastic', 1.82, 2.08, 1.5, 1.64, .21, .226, C['steel'], .006, T=TB)   # the water heater
    for i, u in enumerate((1.82, 1.92, 2.04)): pipe(TB, [(u, 1.0, .1), (u, .3 + .08 * i, .1), (u + .1, .3 + .08 * i, -.02)], .014, C['galv'], clips=False)
    box('concrete', .35, 1.6, PAVE - .05, .37, 0, .6, cond, .014, T=TB)
    for i, (u, r, h, t) in enumerate(((3.0, .13, .24, C['terra']), (3.35, .1, .18, C['stone']), (3.65, .15, .26, C['teald']))):
        p = TB @ Vector((u, PAVE, .35)); pot(p.x, p.y, p.z, r, h, t); crown((p.x, p.y, p.z + h + .14), .2, 170, [C['green'], C['greend'], lin('#6a7a40')], .08, flat=.9)
    for i in range(3): box('plastic', 4.55, 5.0, PAVE + .27 * i, PAVE + .27 * (i + 1) - .01, .1, .45, [lin('#8a3a34'), lin('#3c5a82'), lin('#a88a3a')][i], .015, T=TB); [box('plastic', 4.62 + .1 * j, 4.68 + .1 * j, PAVE + .27 * i + .06, PAVE + .27 * i + .19, .448, .456, C['ink'], .004, T=TB) for j in range(4)]
    lamp('back', TB @ Vector((.97, 2.75, .25)), 60, '#ffb877', .06); wall_light(TB, .97, 2.72)
   
    # --- the left side (the oden shop's alley)
    TL, TLG = T['left'], TG['left']
    window(TL, *hl2[0]); window(TL, *hl2[1], sash=1); window(TLG, *hl1[0], grille=True)
    lamp('side', T['right'] @ Vector((5.2, 3.1, .3)), 150, '#ffb070', .06); wall_light(T['right'], 5.2, 3.07); lamp('side2', TLG @ Vector((3.0, 3.2, .3)), 60, '#ffb070', .06); wall_light(TLG, 3.0, 3.17)
    pipe(TL, [(3.2, .2, .07), (3.2, ZT - .5, .07)], .042, C['cap']); box('metal', 3.08, 3.32, ZT - .52, ZT - .28, 0, .15, C['cap'], .012, T=TL); ventcap(TL, 2.8, 6.4); acunit(TLG, .4, .22, tint=C['white'])
    pipe(TL, [(.95, .5, .06), (.95, 5.2, .06), (.95, 5.2, -.02)], .026, C['white'], 'plastic')
    box('metal', 3.5, 4.0, 1.4, 1.9, 0, .16, C['alu'], .012, T=TLG); pipe(TLG, [(3.75, 1.9, .06), (3.75, 3.4, .06)], .02)
    pipe(TLG, [(5.1, .3, .05), (5.1, 2.2, .05), (4.6, 2.2, .05), (4.6, 3.3, .05)], .020, C['galv']); meterbox(TLG, 4.9, 1.1, .30, .36, .2, lin('#9a9a8a')); pipe(TL, [(.35, 3.6, .04), (.35, 7.9, .04), (2.4, 7.9, .04)], .012, C['ink']); ventcap(TLG, .9, 2.9, .09); window(TLG, 2.9 + .75, 2.9 + 1.3, 1.9, 2.5, sash=1) if False else None
    for i in range(4): box('metal', 1.55 + .5 * i, 1.58 + .5 * i, 7.60, 7.63, 0, .10, C['cap'], .003, T=TL)
    tube('rubber', [TL @ Vector((.2 + .25 * i, 7.64 - .05 * math.sin(i * math.pi / 2) ** 2, .09)) for i in range(20)], .010, C['ink'], 6)
    # --- the roof
    roof_garden()
    # --- inside: the floors, linings, rooms
    group('study_rooms')
    study_room()
    group('study_house')


def wall_light(T, u, v, col='#ffc890'):
    box('metal', u - .05, u + .05, v - .06, v + .06, 0, .02, C['cap'], .006, T=T); o = T @ Vector((u, v, .02)); q = T @ Vector((u, v, .1))
    cyl('metal', o, q, .012, C['cap'], 8); M = Matrix.Translation(T @ Vector((u, v - .10, .11)))
    lathe('glow', M, [(.03, 0), (.045, .02), (.045, .10), (.02, .12)], tuple(c * 1.3 for c in lin(col)), 14); lathe('metal', M, [(.075, .10), (.07, .115), (.02, .15), (.001, .155)], C['cap'], 16)


def door_plain(T, u0, u1, v0, v1, tint=None):
    """a back door: its frame, a leaf built round a real pane, a glazing bar, a kick plate, lever, hinges, sill"""
    t = tint or C['door']; bars(T, u0, u1, v0, v1, -.12, .012, .045, C['cap']); a, b_ = u0 + .05, u1 - .05; h = v1 - v0; g0, g1 = v0 + h * .50, v0 + h * .91
    box('wood', a, a + .12, v0 + .02, v1 - .05, -.075, -.035, t, .008, T=T); box('wood', b_ - .12, b_, v0 + .02, v1 - .05, -.075, -.035, t, .008, T=T)
    box('wood', a + .12, b_ - .12, g1, v1 - .05, -.075, -.035, t, .008, T=T); box('wood', a + .12, b_ - .12, v0 + .02, g0, -.075, -.035, t, .008, T=T)
    box('wood', a + .17, b_ - .17, v0 + .30, g0 - .10, -.040, -.026, tuple(q * .85 for q in t), .010, T=T); box('metal', a + .05, b_ - .05, v0 + .04, v0 + .22, -.036, -.030, C['brass'], .004, T=T)
    glass(T, a + .115, b_ - .115, g0 - .005, g1 + .005, -.055); box('wood', a + .12, b_ - .12, (g0 + g1) / 2 - .012, (g0 + g1) / 2 + .012, -.070, -.040, t, .004, T=T); box('wood', (a + b_) / 2 - .012, (a + b_) / 2 + .012, g0, g1, -.070, -.040, t, .004, T=T)
    for q in (0, 1):                                       # its lever, both sides
        n = -.030 if q == 0 else -.080; d = 1 if q == 0 else -1
        box('metal', b_ - .095, b_ - .045, v0 + .85, v0 + 1.05, min(n, n + .008 * d), max(n, n + .008 * d), C['steel'], .003, T=T); tube('metal', [T @ Vector(p_) for p_ in ((b_ - .07, v0 + .97, n), (b_ - .07, v0 + .97, n + .045 * d), (b_ - .085, v0 + .97, n + .052 * d), (b_ - .18, v0 + .97, n + .052 * d))], .009, C['steel'], 8)
    for q in (.2, .8): cyl('metal', T @ Vector((a, v0 + h * q, -.02)), T @ Vector((a, v0 + h * q + .1, -.02)), .01, C['steel'], 8)
    box('metal', u0, u1, v0 - .02, v0 + .015, -.12, .03, C['steel'], .005, T=T)


def roof_garden():
    group('study_roof')
    x0, x1, y0, y1 = LX0 + .2, LX1 - .2, YF + .2, YB - .2
    box('concrete', x0, x1, y0, y1, ZR - .16, ZR, C['conc2'], .01)
    k, m = 6, 7                                                                  # concrete slabs on the waterproofing
    for i in range(k):
        for j in range(m):
            a, b_ = x0 + (x1 - x0) * i / k, x0 + (x1 - x0) * (i + 1) / k; c, d = y0 + (y1 - y0) * j / m, y0 + (y1 - y0) * (j + 1) / m
            box('stone', a + .006, b_ - .006, c + .006, d - .006, ZR, ZR + .035 + rng.uniform(-.003, .003), C['stone'], .008, .16)
    gr = [lin('#5d7a5c'), lin('#4c6656'), lin('#7a8a58'), lin('#566070'), lin('#8c7a5c')]
    y = YF + .52
    for c0, c1 in ((490, 508.7), (512, 535.7), (540, 558.8), (562, 591.8)):       # the four planters and their hedges
        a, b_ = X(c0, y - .25), X(c1, y - .25); zt = Z(460, y - .25)
        for u0, u1, v0, v1 in ((a, b_, y - .25, y - .20), (a, b_, y + .25, y + .30), (a, a + .05, y - .2, y + .25), (b_ - .05, b_, y - .2, y + .25)): box('concrete', u0, u1, v0, v1, ZR + .1, zt, C['conc2'], .012)
        box('concrete', a - .015, b_ + .015, y - .27, y - .18, zt - .06, zt + .005, C['conc'], .012); box('concrete', a - .015, b_ + .015, y + .23, y + .32, zt - .06, zt + .005, C['conc'], .012)
        box('soil', a + .04, b_ - .04, y - .21, y + .26, zt - .12, zt - .04, C['soil'], .01)
        for q in (a + .12, b_ - .2): box('concrete', q, q + .08, y - .2, y + .25, ZR + .03, ZR + .1, C['concd'], .008)
        bush(a + .03, b_ - .03, y - .22, y + .25, zt - .10, Z(451.6 + rng.uniform(-1.3, 1.2), y), int(2600 * (b_ - a)), gr, .066)
    # the red maple in the last planter
    bx = X(576.5, y); zt = Z(451, y); tz = lambda r: Z(r, y)
    red = [lin('#b02c40'), lin('#90243c'), lin('#c4443e'), lin('#a02a36'), lin('#74223a')]
    root = Vector((bx + .05, y, zt - .3)); fork = Vector((bx - .02, y, tz(447)))
    tube('bark', [root, root + Vector((-.03, 0, .2)), fork], [.034, .028, .022], C['oakd'], 8)
    for (cx, rw, dy, r) in ((565.5, 440, .05, .32), (571, 436.5, -.05, .36), (579.5, 436.5, .06, .40), (586, 438.5, -.08, .30), (576, 442, .14, .24), (561.5, 437, 0, .20), (569, 443, -.12, .22), (583, 442, .1, .24)):
        e = Vector((X(cx, y), y + dy, tz(rw))); mid = fork.lerp(e, .5) + Vector((rng.uniform(-.05, .05), rng.uniform(-.05, .05), .05))
        tube('bark', [fork, mid, e], [.022, .015, .008], C['oakd'], 6)
        for _ in range(9): tube('bark', [e.lerp(mid, .3), e + rnddir() * r * .7], [.005, .002], C['oakd'], 5)
        crown(e, r, int(1150 * r), red, .075, flat=.58)
    # behind, out of the painting's sight: the tank on its stand, the stair hatch, a cooler, vents, an antenna, a bench
    tx, ty = LX1 - 1.05, YB - 1.25
    for a in (-.4, .4):
        box('metal', tx + a - .03, tx + a + .03, ty - .45, ty + .45, ZR + .04, ZR + .22, C['galv'], .006)
        for b_ in (-.4, .4): box('metal', tx + a - .025, tx + a + .025, ty + b_ - .025, ty + b_ + .025, ZR + .03, ZR + .24, C['galv'], .005)
    M = Matrix.Translation((tx, ty, ZR + .24)); prof = [(.42, 0), (.45, .02)]
    for i in range(4): prof += [(.45, .05 + .19 * i), (.465, .075 + .19 * i), (.465, .115 + .19 * i), (.45, .14 + .19 * i)]
    lathe('plastic', M, prof + [(.45, .80), (.38, .87), (.16, .92), (.15, .97), (.001, .975)], lin('#a9a6c0'), 28)
    for z_ in (.20, .62): lathe('metal', Matrix.Translation((tx, ty, ZR + .24 + z_)), [(.452, 0), (.474, .002), (.474, .03), (.452, .032)], C['steel'], 28, caps=False)
    cyl('metal', (tx - .2, ty - .44, ZR + .34), (tx - .2, ty - .54, ZR + .34), .022, C['brass'], 10); box('metal', tx - .24, tx - .16, ty - .55, ty - .53, ZR + .335, ZR + .375, C['red'], .004); box('paper', tx - .1, tx + .1, ty - .458, ty - .45, ZR + .72, ZR + .80, C['paper'], .001)
    tube('metal', [(tx + .3, ty + .32, ZR + .3), (tx + .3, ty + .62, ZR + .3), (tx + .3, ty + .62, ZR + .06), (tx + .3, YB - .22, ZR + .06)], .02, C['galv'], 8)
    for s in (-.09, .09): cyl('metal', (tx - .52, ty + s, ZR + .05), (tx - .47, ty + s, ZR + 1.15), .009, C['steel'], 8)
    for i in range(5): cyl('metal', (tx - .5, ty - .09, ZR + .2 + .2 * i), (tx - .5, ty + .09, ZR + .2 + .2 * i), .007, C['steel'], 8)
    hx, hy = LX0 + .55, YB - 1.75
    box('concrete', hx, hx + 1.0, hy, hy + 1.1, ZR, ZR + .42, C['conc2'], .015); box('metal', hx - .04, hx + 1.04, hy - .04, hy + 1.14, ZR + .42, ZR + .48, C['cap'], .012)
    box('metal', hx + .1, hx + .9, hy + .1, hy + 1.0, ZR + .48, ZR + .52, C['shut'], .012); tube('metal', [(hx + .4, hy + .2, ZR + .52), (hx + .4, hy + .2, ZR + .57), (hx + .6, hy + .2, ZR + .57), (hx + .6, hy + .2, ZR + .52)], .009, C['steel'], 8)
    acunit(frame((LX0 + .5, YF + 2.6, 0), (0, -1, 0), (0, 0, 1)) @ Matrix.Translation((0, 0, -1.5)), 0, ZR + .1, tint=C['white'])
    for q, h in ((-7.3, .42), (-7.0, .3)): cyl('metal', (q, YB - .8, ZR), (q, YB - .8, ZR + h), .05, C['galv'], 14); lathe('metal', Matrix.Translation((q, YB - .8, ZR + h)), [(.09, 0), (.09, .02), (.03, .07), (.001, .075)], C['cap'], 14)
    # a bench and a low table for the evenings
    bx, by = -8.0, YF + 2.1
    for i in range(3): box('wood', bx, bx + 1.4, by + .13 * i, by + .13 * i + .12, ZR + .43, ZR + .46, C['oak'], .006, .2)
    for q in (bx + .12, bx + 1.2): box('wood', q, q + .07, by + .03, by + .36, ZR + .03, ZR + .43, C['oakd'], .006)
    pot(bx + 1.75, by + .1, ZR + .035, .16, .26, C['terra']); crown((bx + 1.75, by + .1, ZR + .48), .24, 260, [C['green'], C['greend']], .08, flat=.9)
    cyl('metal', (LX0 + .4, YB - .35, ZR), (LX0 + .4, YB - .35, ZR + 1.1), .016, C['galv'], 8)
    for i in range(6): cyl('metal', (LX0 + .4 - .02, YB - .35 - .3 + .02 * i, ZR + .75 + .055 * i), (LX0 + .42, YB - .35 + .3 - .02 * i, ZR + .75 + .055 * i), .004, C['alu'], 6)
    box('metal', -7.6, -7.35, YB - .5, YB - .25, ZR + .035, ZR + .05, C['steel'], .004)                        # the drain
    for i in range(5): lathe('rubber', Matrix.Translation((LX1 - .75, YF + 1.75, ZR + .05 + .022 * i)), [(.20 + .012 * (i % 2), 0), (.212 + .012 * (i % 2), .011), (.20 + .012 * (i % 2), .022), (.188 + .012 * (i % 2), .011), (.20 + .012 * (i % 2), 0)], lin('#3f7a5c'), 24, caps=False)   # a hose
    tube('rubber', [(LX1 - .55, YF + 1.75, ZR + .06), (LX1 - .4, YF + 2.2, ZR + .05), (LX1 - .7, YF + 2.7, ZR + .05), (LX1 - .34, YF + 3.2, ZR + .05), (LX1 - .24, YF + 3.5, ZR + .3)], .011, lin('#3f7a5c'), 8); cyl('metal', (LX1 - .2, YF + 3.5, ZR + .32), (LX1 - .32, YF + 3.5, ZR + .32), .014, C['brass'], 10)
    for i, (dy, r_, h) in enumerate(((1.2, .14, .22), (1.62, .17, .27), (2.1, .12, .19), (3.9, .16, .25), (4.3, .13, .2))):
        q = (LX0 + (.42 if dy < 3 else 1.9 + .4 * (dy > 4)), YF + dy if dy < 3 else YB - .45); pot(*q, ZR + .035, r_, h, [C['terra'], C['teald'], C['stone']][i % 3]); crown((*q, ZR + .035 + h + .13), .16 + .04 * (i % 2), 240, [C['green'], C['greend'], lin('#6a7a40')] if i % 2 else [C['greend'], lin('#a04a68')], .06, flat=.9)
    cyl('metal', (-6.45, YF + 2.55, ZR + .035), (-6.45, YF + 2.55, ZR + .47), .02, C['cap'], 10); cyl('metal', (-6.45, YF + 2.55, ZR + .035), (-6.45, YF + 2.55, ZR + .055), .17, C['cap'], 20); cyl('metal', (-6.45, YF + 2.55, ZR + .47), (-6.45, YF + 2.55, ZR + .495), .30, C['shut'], 28)
    lathe('ceramic', Matrix.Translation((-6.4, YF + 2.5, ZR + .495)), [(.025, 0), (.035, .01), (.037, .08), (.03, .08), (.028, .012)], C['terra'], 12); lathe('glow', Matrix.Translation((-6.55, YF + 2.62, ZR + .51)), [(.03, 0), (.045, .03), (.045, .10), (.03, .13)], tuple(q * 1.6 for q in lin('#ffb060')), 14); lamp('terrace', (-6.55, YF + 2.45, ZR + .72), 30, '#ffb060', .05)
    for i in range(4): box('metal', LX0 + .26 + .45 * i, LX0 + .30 + .45 * i, YB - 3.0, YB - 2.94, ZR + .035, ZR + .08, C['galv'], .004)
    tube('rubber', [(LX0 + .2, YB - 2.97, ZR + .09), (LX0 + 1.7, YB - 2.97, ZR + .09), (LX0 + 1.9, YB - 2.6, ZR + .05), (LX0 + 1.6, YB - 1.9, ZR + .05)], .012, C['ink'], 8)
    box('metal', LX1 - .52, LX1 - .22, YF + 3.95, YF + 4.35, ZR + .5, ZR + .56 - .02, C['alu'], .01) if False else None
    group('study_house')


# ---- his study, as painted
YW = 49.85                                # the study's back wall


SCREEN = []
CHAIR_TURN = 10                            # degrees, its front towards the street, off the painted profile


def code_lines(w=512, h=288):
    """the waiting picture: an editor with some lines of code, rows from the bottom, as it should show (sRGB 0-1)"""
    q = random.Random(7); a = np.zeros((h, w, 3)) + np.array([12, 26, 48]) / 255; hx = lambda c: np.array([int(c[i:i + 2], 16) for i in (1, 3, 5)]) / 255; R = lambda x0, x1, y0, y1, c: a.__setitem__((slice(h - int(y1 * h), h - int(y0 * h)), slice(int(x0 * w), int(x1 * w))), hx(c))
    R(0, 1, 0, .05, '#1c4258'); R(.02, .16, .008, .05, '#2c5f78'); R(0, 1, .96, 1, '#1f5a68'); R(0, .06, .05, .96, '#10263c'); tok = ('#d8e4f4', '#f08c9a', '#8cd6ff', '#ffc890', '#b9a6ff', '#8ef0c0')
    for i, (ind, k) in enumerate(((0, 3), (1, 4), (1, 3), (2, 4), (2, 5), (3, 2), (2, 3), (1, 3), (1, 2), (0, 1), (0, 3), (1, 5), (2, 3), (2, 2), (1, 1), (0, 1))):
        y = .085 + .054 * i; u = .09 + .05 * ind; R(.02, .04, y, y + .02, '#5b7f96')
        for _ in range(k): d = q.uniform(.035, .12); R(u, u + d, y, y + .028, q.choice(tok)); u += d + .016
    return np.where(a > .5, a * .82, a)


def study_room():
    x0, x1 = X(515.3, YW), LX1 - .2
    y0 = YF + .2
    pl, wd = C['plas'], C['oak']
    B, Zr, Xc = box, (lambda r, y: Z(r, y)), (lambda c, y: X(c, y))
    # shell: floorboards, walls, ceiling, skirting; the closet between the room and the alley's wall
    n = 21
    for i in range(n):
        a, b_ = x0 + (x1 - x0) * i / n, x0 + (x1 - x0) * (i + 1) / n
        s = y0; 
        while s < YW - .01:
            e = min(YW, s + rng.uniform(.9, 1.7)); e = YW if YW - e < .4 else e
            B('wood', a + .001, b_ - .001, s, e - .002, FL - .03, FL, C['floor'], .003, .25); s = e
    B('concrete', LX0 + .2, LX1 - .2, YF + .2, YB - .2, FL - .24, FL - .031, C['concd'], .005)
    B('plaster', x0, x1, YW, YW + .1, FL, CE, pl, .003, 0)
    wy0, wy1, wz0, wz1 = YB - 4.6, YB - 4.0, 5.6, 6.5                                                # (the alley's window seen through the closet's depth)
    for a, b_, c, d in ((y0, wy0, FL, CE), (wy1, YW + .1, FL, CE), (wy0, wy1, FL, wz0), (wy0, wy1, wz1, CE)): B('plaster', x0 - .1, x0, a, b_, c, d, pl, .003, 0)
    for a, b_, c, d in ((wy0 - .03, wy0, wz0 - .03, wz1 + .03), (wy1, wy1 + .03, wz0 - .03, wz1 + .03), (wy0, wy1, wz0 - .03, wz0), (wy0, wy1, wz1, wz1 + .03)): B('wood', LX0 + .2, x0 + .012, a, b_, c, d, C['oak'], .004)
    pot(x0 - .28, (wy0 + wy1) / 2, wz0, .07, .11, C['terra']); crown((x0 - .28, (wy0 + wy1) / 2, wz0 + .19), .11, 90, [C['green'], C['greend']], .06, flat=1)
    B('plaster', x1 - .02, x1, y0, y0 + .95, FL, CE, pl, .003, 0); B('plaster', x1 - .02, x1, y0 + 2.15, YW, FL, CE, pl, .003, 0)
    B('plaster', x1 - .02, x1, y0 + .95, y0 + 2.15, FL, 5.55, pl, .003, 0); B('plaster', x1 - .02, x1, y0 + .95, y0 + 2.15, 6.55, CE, pl, .003, 0)
    B('plaster', LX0 + .2, LX1 - .2, y0, YB - .2, CE, CE + .06, C['plasd'], .003, 0); B('concrete', LX0 + .2, LX1 - .2, y0, YB - .2, CE + .06, ZR - .16, C['concd'], .003)
    for a, b_, c, d in ((x0, x1, YW - .015, YW), (x0, x0 + .015, y0, YW)): B('wood', a, b_, c, d, FL, FL + .09, C['oakd'], .004)
    B('wood', x0, x1, YW - .03, YW, CE - .07, CE, C['oakd'], .005)
    # the shelves: two boards on brackets, books, two figures, the little plant
    ys = YW - .26
    sx0, sx1 = Xc(517, ys), Xc(544.5, ys)
    cols = [lin(c) for c in ('#7a2f2c', '#94382c', '#3f5a5c', '#5f4a2c', '#6e3448', '#4a5660', '#2c2c3a', '#35506e')]
    cols2 = [lin(c) for c in ('#2f4c6c', '#3a5876', '#6c4a2a', '#263c58', '#8a3f28', '#8c9084', '#3c5634', '#2a3a4c')]
    s1, s2 = Zr(508.6, ys), Zr(519, ys)
    for z in (s1, s2):
        B('wood', sx0, sx1, ys, YW, z - .04, z, wd, .006)
        for q in (sx0 + .18, sx1 - .18): B('metal', q, q + .02, YW - .2, YW, z - .055, z - .04, C['ink'], .003); B('metal', q, q + .02, YW - .02, YW, z - .16, z - .04, C['ink'], .003)
    books(sx0 + .03, sx0 + .86, ys + .02, s1, (.27, .38), cols); figurine(sx0 + 1.1, ys + .11, s1, .40, lin('#3a3f58'), lin('#c08a48'))
    books(sx0 + .03, sx0 + .66, ys + .02, s2, (.25, .37), cols2); figurine(sx0 + .88, ys + .11, s2, .33, lin('#33343f'), lin('#b57f42'))
    pot(sx0 + 1.24, ys + .11, s2, .07, .10, C['terra']); 
    for _ in range(26): leaf('leaf', (sx0 + 1.24 + rng.uniform(-.03, .03), ys + .11 + rng.uniform(-.03, .03), s2 + .09), rnddir(.35), .13, C['green'], rnddir())
    # the headphones on their hook
    hx, hz, hy = Xc(522.6, YW), Zr(524.5, YW), YW - .06
    cyl('metal', (hx, YW, hz + .17), (hx, YW - .09, hz + .17), .008, C['steel'], 8)
    tube('plastic', [(hx + .145 * math.sin(a), hy, hz + .02 + .155 * math.cos(a)) for a in np.linspace(-1.75, 1.75, 16)], .016, C['ink'], 8)
    for s in (-1, 1):
        M, _ = axis((hx + s * .15, hy, hz - .07), (hx + s * .06, hy, hz - .075)); lathe('plastic', M, [(.05, 0), (.075, .012), (.078, .035), (.07, .04)], C['ink'], 18); lathe('cloth', M, [(.07, .04), (.082, .05), (.078, .075), (.05, .082), (.04, .06)], lin('#2a2830'), 18, caps=False)
    tube('plastic', [(hx - .15, hy, hz - .14), (hx - .16, hy + .01, hz - .4), (hx - .1, hy + .02, hz - .62)], .004, C['ink'], 5)
    # the whiteboard and its maths
    wx0, wx1, wz0, wz1 = Xc(546, YW), Xc(566.6, YW), Zr(525, YW), Zr(511, YW); TW = frame((wx0, YW, wz0), (1, 0, 0), (0, 0, 1))
    ww, wh = wx1 - wx0, wz1 - wz0
    bars(TW, 0, ww, 0, wh, 0, .03, .028, lin('#54433e')); B('plastic', wx0 + .02, wx1 - .02, YW - .018, YW, wz0 + .02, wz1 - .02, lin('#b3a294'), .003)
    ink = lin('#4a3f44')
    def stroke(pts, r=.0045): tube('plastic', [TW @ Vector((ww * a, wh * b_, .019)) for a, b_ in pts], r, ink, 5, 0)
    for q, u, v, z_ in (('div E = ρ/ε₀', .07, .80, .105), ('∂f/∂θ = 0', .56, .82, .085), ('Σ 1/n² = π²/6', .07, .58, .095), ('p(x|z) = N(Gz, σ²)', .07, .38, .072), ('∫ x² dx', .08, .16, .10)): text(TW @ Matrix.Translation((ww * u, wh * v, .0185)), q, z_, ink)
    stroke([(.60, .30), (.94, .30)]); stroke([(.66, .24), (.66, .68)]); stroke([(.62, .34), (.86, .60), (.86, .30)]); stroke([(.66, .52)] + [(.66 + .26 * t, .52 - .2 * t + .1 * math.sin(6 * t)) for t in np.linspace(.1, 1, 8)])
    B('metal', wx0 + .05, wx1 - .05, YW - .09, YW, wz0 - .02, wz0 + .005, lin('#54433e'), .004)
    for q, t in ((.14, C['ink']), (.22, C['red']), (.30, lin('#2c4a80'))): cyl('plastic', (wx0 + ww * q, YW - .06, wz0 + .016), (wx0 + ww * q + .11, YW - .055, wz0 + .016), .009, t, 8)
    B('plastic', wx0 + ww * .55, wx0 + ww * .7, YW - .075, YW - .03, wz0 + .005, wz0 + .045, C['ink'], .008); B('cloth', wx0 + ww * .76, wx0 + ww * .87, YW - .07, YW - .02, wz0 + .005, wz0 + .05, lin('#4c3a38'), .012)
    # the desk
    dy0, dy1 = YW - .80, YW - .03; yd = dy0
    mc_ = X(538.9, YW - .34)
    dx0, dx1 = x0 + .02, Xc(557, yd); dz = Zr(541.2, yd)
    for i in range(4): B('wood', dx0, dx1, dy0 + (dy1 - dy0) * i / 4 + .001, dy0 + (dy1 - dy0) * (i + 1) / 4 - .001, dz - .045, dz, C['oak'], .006, .15)
    B('wood', dx0 + .02, dx1 - .02, dy0 + .03, dy0 + .055, dz - .12, dz - .045, C['oakd'], .005)
    for a in (dx0 + .06, dx0 + .20, dx1 - .22):
        for b_ in ((dy0 + .04, dy1 - .10) if a != dx0 + .20 else (dy0 + .04,)): B('wood', a, a + .06, b_, b_ + .06, FL, dz - .045, C['oakd'], .006)
    B('wood', dx0 + .3, dx1 - .15, dy1 - .05, dy1 - .02, FL + .3, dz - .05, lin('#7a5a48'), .006);
    B('plastic', dx0 + .36, dx0 + .6, dy0 + .2, dy0 + .65, FL + .02, FL + .47, C['ink'], .012); B('glow', dx0 + .39, dx0 + .57, dy0 + .194, dy0 + .2, FL + .42, FL + .425, (.05, .5, .55), .001, 0)   # the tower
    # the monitor: dark navy, his code in coloured tokens
    ym = YW - .34; mx0, mx1, mz0, mz1 = Xc(529.6, ym), Xc(548.2, ym), Zr(537, ym), Zr(525.4, ym)
    B('plastic', mx0, mx1, ym, ym + .035, mz0, mz1, C['ink'], .008); B('plastic', mx0 + .15, mx1 - .15, ym + .03, ym + .075, mz0 + .1, mz1 - .1, C['ink'], .015)
    mw, mh = mx1 - mx0 - .05, mz1 - mz0 - .055; SCREEN[:] = [mx0 + .025, ym - .003, mz0 + .03, mw, mh]
    mc = (mx0 + mx1) / 2; B('plastic', mc - .04, mc + .04, ym + .04, ym + .07, dz + .01, mz0 + .15, C['ink'], .008); B('plastic', mc - .16, mc + .16, ym - .06, ym + .14, dz, dz + .014, C['ink'], .006)
    # keyboard, mouse, papers, mug, plant
    kx0, kx1, ky = Xc(534.5, dy0 + .2), Xc(547.6, dy0 + .2), dy0 + .10
    B('plastic', kx0, kx1, ky, ky + .20, dz, dz + .022, C['ink'], .006)
    for r in range(5):
        nk = 16
        for c in range(nk):
            if r == 0 and 4 <= c <= 9: continue
            a = kx0 + .012 + (kx1 - kx0 - .024) * c / nk; B('plastic', a + .002, a + (kx1 - kx0 - .024) / nk - .002, ky + .012 + .036 * r, ky + .044 + .036 * r, dz + .02, dz + .036 + .002 * r, lin('#6a7484') if (r + c) % 7 else C['teal'], .004, .12)
    B('plastic', kx0 + .175, kx0 + .40, ky + .012, ky + .044, dz + .02, dz + .036, lin('#7f8898'), .004)
    mxx = Xc(551.5, dy0 + .2); lathe('plastic', Matrix.Translation((mxx, dy0 + .2, dz)) @ Matrix.Diagonal((.75, 1.2, 1, 1)), [(.045, 0), (.05, .01), (.042, .028), (.02, .04), (.001, .042)], C['ink'], 16); tube('plastic', [(mxx, dy0 + .26, dz + .012), (mxx + .05, dy0 + .45, dz + .006), (mxx - .1, dy1 - .03, dz + .006)], .003, C['ink'], 5)
    for i in range(6): obox('paper', ID, (Xc(530.5, dy0) + .035 * i - .06, dy0 + .13 + .012 * i, dz + .003 + .004 * i), (.30, .21, .003), C['paper'], .0008, .06, Matrix.Rotation(.12 * (i - 2) + .1, 4, 'Z'))
    for i, (a_, b_, t_) in enumerate(((.16, .16, 0), (.38, .10, .3), (-.30, .12, -.2), (1.02, .17, .15))): obox('paper', ID, (Xc(531, dy0) + a_, dy0 + b_, dz + .004 + .003 * i), (.21, .29, .0025), C['paper'], .0008, .06, Matrix.Rotation(t_, 4, 'Z')); [obox('paint', ID, (Xc(531, dy0) + a_ + .02 * math.sin(j), dy0 + b_ + .09 - .025 * j, dz + .0062 + .003 * i), (.13, .004, .0008), C['ink'], .0002, 0, Matrix.Rotation(t_, 4, 'Z')) for j in range(7)]
    lathe('ceramic', Matrix.Translation((Xc(533.5, dy0 + .5), dy0 + .55, dz)), [(.036, 0), (.04, .005), (.04, .10), (.035, .10), (.035, .01)], C['teal'], 18); [cyl('plastic', (Xc(533.5, dy0 + .5) + .012 * math.cos(i), dy0 + .55 + .012 * math.sin(i), dz + .01), (Xc(533.5, dy0 + .5) + .035 * math.cos(i), dy0 + .55 + .035 * math.sin(i), dz + .17 + .01 * (i % 3)), .004, [C['red'], C['ink'], C['brass'], C['teal'], C['white']][i % 5], 6) for i in range(6)]
    B('cloth', dx1 - .44, dx1 - .24, dy0 + .46, dy0 + .74, dz, dz + .018, lin('#7a3a34'), .004); B('cloth', dx1 - .43, dx1 - .25, dy0 + .47, dy0 + .73, dz + .018, dz + .032, C['paper'], .003); cyl('plastic', (dx1 - .40, dy0 + .5, dz + .037), (dx1 - .28, dy0 + .68, dz + .037), .005, C['ink'], 8)
    tube('plastic', [(mc_ + .05, dy1 - .12, dz + .008), (mc_ + .32, dy1 - .06, dz + .006), (mc_ + .5, dy1 - .02, dz - .02), (mc_ + .5, dy1 - .0, FL + .5), (dx0 + .5, dy1 - .02, FL + .3)], .005, C['ink'], 6)
    for i in range(3): obox('cloth', ID, (Xc(519.5, dy0) + .01 * i, dy0 + .16, dz + .012 + .022 * i), (.27 - .02 * i, .19, .02), [lin('#4a5a66'), lin('#32465a'), lin('#8b8378')][i], .003, .1, Matrix.Rotation(.1 - .13 * i, 4, 'Z'))
    ux, uy = Xc(526.6, dy0 + .3), dy0 + .32
    lathe('ceramic', Matrix.Translation((ux, uy, dz)), [(.045, 0), (.058, .006), (.06, .15), (.057, .153), (.053, .148), (.052, .02), (.001, .018)], lin('#3b3f46'), 20); lathe('ceramic', Matrix.Translation((ux, uy, dz + .125)), [(.052, 0), (.001, .001)], lin('#2c1a12'), 20, caps=False)
    tube('ceramic', [(ux + .058 + .045 * math.sin(a), uy, dz + .08 + .045 * math.cos(a)) for a in np.linspace(.1, 3.04, 9)], .008, lin('#c8b8a4'), 8)
    px, py = Xc(519.8, dy1 - .2), dy1 - .22; pot(px, py, dz, .115, .25, lin('#a98a74'), mat='ceramic')
    for _ in range(420): d = rnddir(.1); leaf('leaf', Vector((px, py, dz + .24)) + d * rng.uniform(.02, .20), d, rng.uniform(.05, .10), rng.choice([C['green'], lin('#6d7c3c'), C['greend']]), rnddir())
    # the gaming chair, side on, facing the desk's screen (to the left)
    yc = YW - 1.18; cz = lambda r: Zr(r, yc); cx_ = lambda c: Xc(c, yc); tl, td = C['teal'], C['teald']
    TC = frame((0, yc, 0), (1, 0, 0), (0, 0, 1))
    PC = lambda q, k=5: curve([(cx_(a), cz(b_)) for a, b_ in q], k); seam = lin('#4f9a9c'); tl, td = lin('#33707c'), lin('#363c4a'); w3 = lambda a, b_, z_: Vector((cx_(a), yc - z_, cz(b_)))
    def piping(q, z_, r_=.006, t=seam): tube('cloth', [Vector((u, yc - z_, v)) for u, v in (lambda c_: c_ + c_[:1])(PC(q))], r_, t, 6, 0)
    _mk = {k: len(v.v) for k, v in BAGS.items()}
    sq = lambda q_: [(a, 545.9 + (b_ - 544.7) * .56) for a, b_ in q_]; bk = lambda q_: [(564.9 - (565.4 - a) * .74 + (540 - b_) * .055, b_) for a, b_ in q_]      # (the seat's depth, the back's depth and lean)
    seat = [(546.0, 548.2), (546.8, 546.4), (549, 545.7), (556, 546.0), (561.0, 547), (561.6, 548.6), (559.5, 549.8), (552, 550), (548, 549.8)]
    pad('leather', TC, PC(sq(seat)), -.17, .17, tl, .045)
    for q in (549.6, 552.4, 555.2): tube('leather', [w3(q, 546.42 - .1 * math.cos(z_ * 9), z_) for z_ in np.linspace(-.15, .15, 9)], .007, tl, 6, 0)                      # the seat's quilting
    side_ = [(544.9, 548.6), (545.5, 545.9), (548.6, 544.7), (556, 544.7), (561.6, 546), (562.6, 549), (560, 551), (552, 551.4), (547, 551)]
    for a, b_ in ((-.29, -.165), (.165, .29)): pad('leather', TC, PC(sq(side_)), a, b_, td, .035)
    for z_ in (.293, -.293): piping(sq([(546.6, 548.6), (547.2, 546.8), (549, 546.0), (556, 546), (560.6, 547), (561, 549), (559, 550), (552, 550.3), (548, 550)]), z_, .004)
    back = [(558.6, 548), (558.9, 540), (560.0, 533.5), (560.9, 529.6), (561.5, 526.4), (563.2, 525.2), (565.0, 526.4), (565.5, 531), (565.3, 538), (564.4, 545), (563.2, 549), (560.4, 549.6)]
    pad('leather', TC, PC(bk(back)), -.16, .16, td, .045); piping(bk([(561.4, 529.6), (562.1, 526.9), (563.3, 526.0), (564.6, 527), (565, 531), (564.8, 538), (563.9, 545), (562.6, 548)]), .163, .004)
    pad('leather', TC, PC(bk([(557.6, 547), (558.0, 539), (558.9, 534.6), (560.4, 533.4), (561.6, 535), (560.8, 542), (559.8, 548)])), -.115, .115, tl, .04)          # the padding between the wings
    for q in (536.0, 538.0, 540.0, 542.0, 544.0): tube('leather', [w3(bk([(557.75 + (544 - q) * .09, q)])[0][0], q, z_) for z_ in np.linspace(-.10, .10, 7)], .006, td, 6, 0)
    wing = [(556.2, 546.4), (556.6, 540), (557.0, 535), (558.4, 532), (561.2, 531.2), (562.9, 533.5), (562.4, 546), (559.4, 548.4)]
    for a, b_ in ((.115, .245), (-.245, -.115)): pad('leather', TC, PC(bk(wing)), a, b_, td, .05)
    for z_ in (.248, -.248): piping(bk([(557.3, 545.6), (557.6, 540), (558.0, 535.6), (559, 533.2), (561, 532.5), (562, 534.5), (561.5, 545), (559.6, 547.2)]), z_, .005)
    pad('leather', TC, PC(bk([(559.4, 531.4), (559.7, 528.4), (561.2, 527.2), (562.2, 528.6), (561.9, 531.6)])), -.12, .12, tl, .035); piping(bk([(559.9, 531), (560.1, 528.8), (561.2, 527.9), (561.8, 529), (561.6, 531.2)]), .122, .004)   # the neck cushion
    for z_ in (-.085, .085): tube('cloth', [*(w3(*bk([c_])[0], z_) for c_ in ((560.4, 527.9), (562, 525.0), (564.8, 526.2)))], .011, C['ink'], 6)
    for z_ in (-.05, .05): pad('plastic', TC, PC([(562.3, 527.9), (563.9, 527.9), (563.9, 529.2), (562.3, 529.2)], 3), .15, .166, C['ink'], .004) if z_ > 0 else None
    for z_ in (-.315, .315):                                                              # the armrests: a pad, a post, its bracket under the seat
        o = 0 if z_ > 0 else .8
        pad('leather', TC, PC([(547.6, 542.3 - o), (548.4, 541.9 - o), (555, 541.9 - o), (556.0, 542.3 - o), (555.4, 542.8 - o), (548.4, 542.8 - o)], 4), z_ - .05, z_ + .05, lin('#3a3336'), .014)
        B('plastic', cx_(551.6), cx_(552.8), yc - z_ - .018, yc - z_ + .018, cz(548.6), cz(543.0 - o), C['ink'], .008); B('metal', cx_(551.5), cx_(552.9), yc - z_ - .026, yc - z_ + .026, cz(546.3), cz(545.2), C['steel'], .004)
        B('plastic', cx_(551), cx_(553.4), min(yc - z_, yc) if z_ > 0 else yc - .1, yc + .1 if z_ > 0 else yc - z_, cz(550.2), cz(549.5), C['ink'], .006)
    cyl('plastic', w3(560.8, 548.4, .30), w3(560.8, 548.4, .325), .045, C['ink'], 18); tube('metal', [w3(557, 549.9, .1), w3(557, 550.1, .36)], .007, C['steel'], 6)   # the recliner's hinge, the lever
    q = cx_(554); cyl('metal', (q, yc, FL + .12), (q, yc, cz(549.6)), .024, C['steel'], 16); cyl('plastic', (q, yc, FL + .16), (q, yc, cz(553.2)), .040, C['ink'], 16); B('plastic', q - .14, q + .14, yc - .11, yc + .11, cz(550.5), cz(549.6), C['ink'], .012)
    for i in range(5):
        a = i * 1.2566 + .3; e = Vector((q + .32 * math.cos(a), yc + .32 * math.sin(a), FL + .085)); tube('plastic', [(q, yc, FL + .15), (q + .16 * math.cos(a), yc + .16 * math.sin(a), FL + .125), e], [.034, .028, .018], C['ink'], 8)
        for z_ in (-.022, .022): cyl('rubber', e + Vector((z_, -.012, -.05)), e + Vector((z_, .012, -.05)), .034, C['ink'], 14)
    _c = np.array([cx_(554), yc]); _t = math.radians(CHAIR_TURN); _R = np.array([[math.cos(_t), -math.sin(_t)], [math.sin(_t), math.cos(_t)]])
    for k, v in BAGS.items():
        for i in range(_mk.get(k, 0), len(v.v)): v.v[i][:, :2] = (v.v[i][:, :2] - _c) @ _R.T + _c
    # right pane: the tall plant, the floor lamp, the picture, the bed
    py = YW - .55; px = Xc(570.6, py)
    B('wood', px - .14, px + .14, py - .14, py + .14, FL, Zr(549.5, py), C['oak'], .01); B('soil', px - .12, px + .12, py - .12, py + .12, Zr(549.5, py) - .03, Zr(549.5, py) + .004, C['soil'], .004)
    zt = Zr(526, py); zb = Zr(549, py)
    for k in range(4):
        e = Vector((px + (-.15, .17, -.06, .12)[k], py + rng.uniform(-.12, .1), zt - .14 * k)); m_ = Vector((px + rng.uniform(-.03, .03), py, (zb + e.z) / 2)); tube('bark', [(px, py, zb), m_, e], [.012, .009, .004], C['oakd'], 6)
        for i in range(210):
            t = rng.uniform(.25, 1); p = Vector((px, py, zb)).lerp(m_, t * 2) if t < .5 else m_.lerp(e, t * 2 - 1); d = rnddir(-.2)
            leaf('leaf', p + d * rng.uniform(.02, .13), d, rng.uniform(.05, .10), rng.choice([lin('#6c7a3a'), C['green'], lin('#85803f')]), rnddir())
    ly = YW - .32; lx = Xc(577.2, ly); r0, r1 = Zr(511.6, ly), Zr(504.6, ly)
    cyl('metal', (lx, ly, FL), (lx, ly, FL + .025), .15, C['ink'], 24); cyl('metal', (lx, ly, FL + .02), (lx, ly, r0 + .1), .017, C['ink'], 12)
    lathe('shade', Matrix.Translation((lx, ly, r0)), [(.215, 0), (.19, (r1 - r0) * .5), (.165, r1 - r0)], lin('#ffcf86'), 32, 0, caps=False)
    for zz, r in ((r0 - .008, .218), (r1 - .004, .167)): lathe('metal', Matrix.Translation((lx, ly, zz)), [(r, 0), (r + .004, .006), (r, .012), (r - .006, .006), (r, 0)], C['oakd'], 32, caps=False)
    lathe('glow', Matrix.Translation((lx, ly, r0 + .08)), [(.02, 0), (.045, .05), (.045, .09), (.02, .12)], tuple(q * 7 for q in lin('#ffd9a0')), 14)
    tube('metal', [(lx + .05, ly, r0 + .06), (lx + .05, ly, r0 - .14)], .002, C['brass'], 5)
    lamp('floor_lamp', (lx, ly - .30, (r0 + r1) / 2 + .02), 125, '#ff9f58', .16); lamp('study_fill', (lx - 1.9, YF + 1.5, CE - .5), 15, '#bcd8c4', .3); lamp('floor_lamp_low', (lx - .02, ly - .26, r0 - .1), 34, '#ff9448', .12)
    lamp('screen', (mc, ym - .10, (mz0 + mz1) / 2), 130, '#8fe0e4', .2, 'AREA', (mw, mh), (0, -1, 0)); lamp('screen_back', (mc, ym + .15, (mz0 + mz1) / 2 + .05), 16, '#8fd8cc', .12)
    # the dusk landscape: sky, sun, mountains, lake, a cherry tree on its hill, a torii
    ax0, ax1, az0, az1 = Xc(583.6, YW), Xc(597.4, YW), Zr(532.6, YW), Zr(511, YW); TA = frame((ax0, YW, az0), (1, 0, 0), (0, 0, 1)); aw, ah = ax1 - ax0, az1 - az0
    bars(TA, 0, aw, 0, ah, 0, .035, .024, C['oakd'], 'wood'); B('paper', ax0 + .02, ax1 - .02, YW - .012, YW, az0 + .02, az1 - .02, lin('#e9d3c0'), .002)
    A = lambda poly, t, n=.012: prism('paint', TA, [(.035 + (aw - .07) * a, .035 + (ah - .07) * b_) for a, b_ in poly], .008, n, lin(t), .0006, 0)
    sky = ['#c35a78', '#d8607a', '#e96a70', '#f07c68', '#f59468']
    for i, t in enumerate(sky): A([(0, 1 - .1 * (i + 1)), (1, 1 - .1 * (i + 1)), (1, 1 - .1 * i), (0, 1 - .1 * i)], t)
    for i, (a, b_, w) in enumerate(((.05, .90, .5), (.45, .83, .5), (.1, .74, .35), (.6, .69, .35))): A([(a, b_), (a + w * .5, b_ - .012), (a + w, b_), (a + w * .5, b_ + .014)], '#f7a08c', .0126)
    A([(.45 + .17 * math.cos(q), .71 + .073 * math.sin(q)) for q in np.linspace(0, 6.283, 25)[:-1]], '#ffd992', .013)
    A([(0, .5), (1, .5), (1, .66), (.86, .72), (.72, .66), (.55, .63), (.4, .66), (.2, .61), (.0, .64)], '#7a5a8e', .0136); A([(0, .5), (1, .5), (1, .59), (.8, .62), (.6, .56), (.35, .57), (.15, .55), (0, .58)], '#54477e', .0142)
    for i, t in enumerate(('#9a6a9c', '#83609a', '#6d5490', '#5a4a84')): A([(0, .5 - .1 * (i + 1)), (1, .5 - .1 * (i + 1)), (1, .5 - .1 * i), (0, .5 - .1 * i)], t, .0125)
    for i in range(5): A([(.36 - .02 * i, .47 - .05 * i), (.58 + .02 * i, .47 - .05 * i), (.56, .478 - .05 * i), (.4, .478 - .05 * i)], '#f0a08c', .013)
    A([(0, 0), (1, 0), (1, .10), (.7, .12), (.45, .15), (.2, .18), (0, .16)], '#2a2c44', .0145); A([(.20, .16), (.24, .16), (.235, .27), (.21, .27)], '#4a2c3a', .015)
    for a, b_, r in ((.2, .33, .17), (.36, .32, .13), (.07, .31, .12), (.25, .39, .13)): A([(a + r * math.cos(q) if a + r * math.cos(q) > 0 else 0, b_ + r * .42 * math.sin(q)) for q in np.linspace(0, 6.283, 15)[:-1]], rng.choice(('#e88aa4', '#f2a0b0', '#d87496')), .0155)
    for a in (.68, .84): A([(a, .11), (a + .035, .11), (a + .035, .24), (a, .24)], '#b0383c', .015)
    A([(.62, .235), (.93, .235), (.95, .255), (.60, .255)], '#b0383c', .0154); A([(.65, .20), (.90, .20), (.90, .212), (.65, .212)], '#b0383c', .0154)
    # the bed: its head against the back wall, its foot toward the window
    b0, b1 = Xc(573.6, 48.4), x1 - .04; hy0 = YF + 1.35
    zt = Zr(541, 48.4)
    hz1 = Zr(534.7, YW)
    B('wood', Xc(581, YW), b1, YW - .09, YW - .03, FL, hz1, C['oak'], .012); B('wood', Xc(580.6, YW), b1 + .01, YW - .10, YW - .02, hz1 - .03, hz1 + .01, C['oak'], .008)
    b0f = Xc(574.8, hy0)
    B('wood', b0f, b1, hy0 - .04, hy0, FL + .14, FL + .32, C['oak'], .01); B('wood', b0f, b0f + .03, hy0, YW - .1, FL + .16, FL + .30, C['oak'], .008)
    for a in (b0f, b1 - .07):
        for b_ in (hy0 - .03, YW - .2): B('wood', a, a + .07, b_, b_ + .07, FL, FL + .18, C['oakd'], .008)
    B('cloth', b0f + .04, b1 - .02, hy0 + .02, YW - .1, FL + .28, zt - .055, lin('#c4b6a8'), .05)
    # the duvet: a cloth over the mattress, hanging over its foot and its near side, creased
    P = drape(b0f - .34, b1 - .02, hy0 - .27, YW - .58, zt - .045, [(b0f - .015, b1 + .02, hy0 - .055, YW - .05, FL + .1, zt - .05), (b1 + .02, b1 + .4, hy0 - 1, YW, FL, zt + .6)], 72, 76)
    a_ = np.array(P)
    for k_ in range(14):
        b_s = a_.copy(); b_s[1:-1, 1:-1] = (a_[:-2, 1:-1] + a_[2:, 1:-1] + a_[1:-1, :-2] + a_[1:-1, 2:]) / 4; b_s[0, 1:-1] = (a_[0, :-2] + a_[0, 2:]) / 2; b_s[-1, 1:-1] = (a_[-1, :-2] + a_[-1, 2:]) / 2; b_s[1:-1, 0] = (a_[:-2, 0] + a_[2:, 0]) / 2; b_s[1:-1, -1] = (a_[:-2, -1] + a_[2:, -1]) / 2; a_ = b_s
    P = a_.tolist()
    for k_ in range(3):                                                                            # (its edges hemmed straight)
        for e_ in (P[0], [q[0] for q in P]):
            n_ = [tuple((e_[max(i - 2, 0)][c] + e_[max(i - 1, 0)][c] + e_[i][c] + e_[min(i + 1, len(e_) - 1)][c] + e_[min(i + 2, len(e_) - 1)][c]) / 5 for c in range(3)) for i in range(len(e_))]
            if e_ is P[0]: P[0] = n_
            else:
                for i, v_ in enumerate(n_): P[i][0] = v_
    def fold(x, y, z):
        d_ = Vector((x * 2.6 + y * 1.5, y * .8 - x * .5, 2)); k_ = 1 - min(1, abs(noise.noise(d_)) * 3.6); dn = max(0, zt - .10 - z)
        return (x - (.05 * math.sin(y * 13 + 2 * math.sin(y * 5)) * min(1, dn * 4) if x < b0f + .05 else 0), y - (.05 * abs(math.sin(x * 8 + 1.5 * math.sin(x * 3))) ** 1.5 * min(1, dn * 5) if y < hy0 else 0), z + .045 * k_ ** 1.6 * max(0, 1 - dn * 12))
    P = [[fold(*q_) for q_ in q] for q in P]; a_ = np.array(P)
    for k_ in range(3): b_s = a_.copy(); b_s[1:-1, 1:-1] = (a_[:-2, 1:-1] + a_[2:, 1:-1] + a_[1:-1, :-2] + a_[1:-1, 2:]) / 4; b_s[0, 1:-1] = (a_[0, :-2] + a_[0, 2:]) / 2; b_s[-1, 1:-1] = (a_[-1, :-2] + a_[-1, 2:]) / 2; b_s[1:-1, 0] = (a_[:-2, 0] + a_[2:, 0]) / 2; b_s[1:-1, -1] = (a_[:-2, -1] + a_[2:, -1]) / 2; a_ = b_s
    a_[-1, :, 2] = a_[-3, :, 2].mean(); a_[-2, :, 2] = (a_[-1, :, 2] + a_[-3, :, 2]) / 2; P = a_.tolist()
    sheet('cloth', P, lin('#2f7480'), tone=0)
    tube('cloth', P[0], .011, lin('#2f7a84'), 6, 0); tube('cloth', [q[0] for q in P], .011, lin('#2f7a84'), 6, 0)      # its hem
    nx_, L_ = 40, b1 - b0f + .26; P = []                                                            # the sheet turned down over it, hanging at its side
    for i in range(9):
        row = []
        for j in range(nx_ + 1):
            d_ = L_ * j / nx_ - .26; x_ = b0f + max(d_, -.05 + .02 * math.sin(j)); z_ = zt + .012 + (.92 * min(0, d_ + .03)); w_ = math.sin(math.pi * i / 8)
            row.append((x_, YW - .74 + .30 * i / 8 + .012 * math.sin(j * .7 + i), z_ + .030 * w_ ** .5 + .006 * math.sin(j * .9 + i * 1.3)))
        P.append(row)
    sheet('cloth', P, lin('#d8cdbf'), tone=0)
    ax, ay, az = Xc(589.6, YW - .35), YW - .36, zt + .06                                          # the pillow
    P = []
    for i in range(13):
        a = -math.pi / 2 + math.pi * i / 12; row = []
        for j in range(25):
            b_ = 2 * math.pi * j / 24; g = lambda q, e: math.copysign(abs(q) ** e, q)
            row.append((ax + .05 + .35 * g(math.cos(a), .5) * g(math.cos(b_), .5), ay + .19 * g(math.cos(a), .5) * g(math.sin(b_), .5), az + .035 + .115 * g(math.sin(a), .9) + .014 * math.sin(4 * b_) - .020 * math.exp(-((b_ - 3.4) ** 2) * 2) * max(0, math.sin(a)) + .008 * noise.noise(Vector((3 * b_, 4 * a, 1)))))
        P.append(row)
    sheet('cloth', P, lin('#d9bfa4'), tone=0)
    # the string of small lamps along the ceiling (over the window's head, as his picture has it)
    pts = []
    for k in range(4):
        a, b_ = x0 + .1 + (x1 - x0 - .2) * k / 4, x0 + .1 + (x1 - x0 - .2) * (k + 1) / 4
        for i in range(9): t = i / 8; pts.append((a + (b_ - a) * t, YW - .05, CE - .10 - .16 * 4 * t * (1 - t)))
    tube('plastic', pts, .004, C['ink'], 5)
    for i, p in enumerate(pts):
        if i % 3 == 1: lathe('glow', Matrix.Translation((p[0], p[1] - .01, p[2] - .05)), [(.004, .04), (.02, .03), (.022, .012), (.002, 0)][::-1], tuple(q * 5 for q in lin('#ffb868')), 8)
    TW2 = frame((x0, YW, 0), (0, -1, 0), (0, 0, 1)); TW2 = frame((x0, y0, 0), (0, 1, 0), (0, 0, 1))      # the side wall: three small prints, hooks, a jacket
    for u, v, w, h, t in ((.14, 6.0, .42, .56, '#7a90a0'), (.72, 6.12, .32, .42, '#b08a6a'), (.72, 5.62, .32, .42, '#6a7a5c')):
        bars(TW2, u, u + w, v, v + h, 0, .022, .02, C['oakd'], 'wood', .003); B('paper', u + .015, u + w - .015, v + .015, v + h - .015, .002, .008, C['paper'], .001, T=TW2); B('paint', u + .06, u + w - .06, v + .08, v + h - .08, .008, .010, lin(t), .0006, T=TW2); prism('paint', TW2, [(u + .06, v + .08), (u + w - .06, v + .08), (u + w - .06, v + h * .32), (u + w * .62, v + h * .55), (u + w * .35, v + h * .36), (u + .06, v + h * .45)], .010, .012, tuple(q * .45 for q in lin(t)), .0005)
    B('wood', 2.06, 2.62, 6.15, 6.22, 0, .02, C['oak'], .005, T=TW2); [cyl('metal', TW2 @ Vector((q, 6.18, .02)), TW2 @ Vector((q, 6.20, .07)), .009, C['steel'], 8) for q in (2.14, 2.34, 2.54)]; folds(TW2, 2.18, 2.50, 5.25, 6.17, .055, lin('#4a5a70'), 3, .028, rows=10)
    # a rug, a low case under the window's right end, a cushion
    for i in range(14): B('cloth', Xc(553, 48) + .1 * i, Xc(553, 48) + .1 * i + .098, YF + .75, YF + 1.9, FL, FL + .012, [lin('#6a3a40'), lin('#8a5a4a'), lin('#3a4a5c')][i % 3], .003)
    # --- the room behind (upstairs, back): a kitchen; downstairs: the garage, the hall
    k0, k1 = YW + .1, YB - .2; ix0, ix1 = LX0 + .2, LX1 - .2
    for a in np.arange(k0, k1 - .05, .3): B('wood', ix0, ix1, a, min(k1, a + .298), FL - .03, FL, C['floor'], .003, .2)
    wl = walls(LX0, LX1, YF, YB); wg = walls(LX0, LX1, GY, YB); D_ = YB - YF
    for t_, u_, v_, h_ in ((wl['right'], (YW + .1 - YF, D_ - .2), (FL, CE), [(4.3, 5.2, 5.75, 6.65)]), (wl['left'], (.2, YB - YW - .1), (FL, CE), [(1.2, 2.2, 5.6, 6.5)]), (wl['back'], (.2, LX1 - LX0 - .2), (FL, CE), [(.5, 2.0, 5.2, 6.7), (3.3, 4.5, 4.42, 6.55)]), (wg['right'], (.2, YB - GY - .2), (.28, 3.42), [(1.3, 1.9, 1.55, 2.75), (4.05, 5.0, .28, 2.45)]), (wg['back'], (.2, 2.25), (.28, 3.42), [(.55, 1.4, .28, 2.45)])):
        panels('plaster', t_, list(u_), list(v_), h_, -.214, -.2, pl, .001, tone=0)
        for h0 in h_:
            for a, b_, c, d in ((h0[0] - .05, h0[0], h0[2] - .05, h0[3] + .05), (h0[1], h0[1] + .05, h0[2] - .05, h0[3] + .05), (h0[0], h0[1], h0[3], h0[3] + .05), (h0[0], h0[1], h0[2] - .05, h0[2])): box('wood', a, b_, max(c, v_[0]), d, -.236, -.2, C['oak'], .005, T=t_) if d > v_[0] + .02 else None
    # (cabinets along the partition, facing the back window)
    TK = frame((ix1, k0, FL), (-1, 0, 0), (0, 0, 1))
    B('metal', 2.75, 3.4, 0, 1.75, .02, .62, lin('#c9c6cc'), .02, T=TK); B('metal', 2.78, 3.37, 1.12, 1.13, .61, .625, C['steel'], .002, T=TK)
    for zz in (.7, 1.3): B('metal', 2.83, 2.85, zz, zz + .3, .62, .66, C['steel'], .005, T=TK)
    for i in range(4):
        B('wood', .1 + .64 * i, .1 + .64 * i + .63, .08, .86, .02, .56, C['oak'], .006, T=TK); B('metal', .3 + .64 * i, .5 + .64 * i, .76, .775, .56, .585, C['steel'], .003, T=TK)
        B('wood', .1 + .64 * i, .1 + .64 * i + .63, 1.55, 2.2, .02, .33, lin('#c9b49a'), .006, T=TK)
    B('stone', .08, 2.68, .86, .9, .0, .60, lin('#8f8a92'), .006, T=TK)
    for i in range(16):
        for j in range(4): B('ceramic', .08 + .1625 * i, .08 + .1625 * i + .158, .92 + .155 * j, .92 + .155 * j + .15, 0, .012, lin('#d4cabc'), .003, .1, T=TK)
    p = TK @ Vector((1.0, .9, .3)); lathe('metal', Matrix.Translation(p), [(.10, 0), (.11, .01), (.11, .12), (.02, .14), (.02, .16), (.001, .165)], C['red'], 18); cyl('metal', TK @ Vector((2.1, .9, .15)), TK @ Vector((2.1, 1.15, .15)), .012, C['steel'], 8)
    for i in range(5): q = TK @ Vector((1.35 + .1 * i, .9, .12)); cyl('ceramic', q, q + Vector((0, 0, rng.uniform(.1, .22))), .035, rng.choice([C['terra'], C['white'], C['teal'], C['brass']]), 12)
    skirt(LX0 + .214, LX1 - .214, YW + .1, YB - .214, FL, gaps=(('y1', -9.35, -8.0),)); kitchenware(TK, .15, 2.6, .9); fridge_notes(TK, 2.80, 1.35, .625)
    TF_ = frame((LX0 + .214, YW + .1, FL), (0, 1, 0), (0, 0, 1)); bars(TF_, .05, .42, 1.45, 1.95, 0, .02, .022, C['oakd'], 'wood', .003); B('paper', .065, .405, 1.465, 1.935, .002, .009, lin('#e0c8a0'), .001, T=TF_); [lathe('paint', TF_ @ Matrix.Translation((.235 + .07 * a_, 1.66 + .09 * b_, .009)), [(.045, 0), (.001, .002)], lin(t_), 16, 0, caps=False) for a_, b_, t_ in ((-1, 0, '#c8603c'), (1, .2, '#d8a040'), (0, 1.1, '#a84a3c'))]
    lamp('kitchen', ((ix0 + ix1) / 2 + .4, (k0 + k1) / 2 + .2, CE - .55), 150, '#ffb676', .12)
    for q in (0,): cyl('plastic', ((ix0 + ix1) / 2 + .4, (k0 + k1) / 2 + .2, CE), ((ix0 + ix1) / 2 + .4, (k0 + k1) / 2 + .2, CE - .3), .004, C['ink'], 6); lathe('metal', Matrix.Translation(((ix0 + ix1) / 2 + .4, (k0 + k1) / 2 + .2, CE - .45)), [(.17, 0), (.15, .05), (.05, .14), (.02, .16)], C['teald'], 20, caps=False)
    tx, ty = -8.6, YB - 1.0
    cyl('wood', (tx, ty, FL + .70), (tx, ty, FL + .735), .42, C['oak'], 28); cyl('wood', (tx, ty, FL), (tx, ty, FL + .70), .04, C['oakd'], 12); cyl('wood', (tx, ty, FL), (tx, ty, FL + .03), .24, C['oakd'], 20)
    for s in (-1, 1): cyl('cloth', (tx + s * .62, ty + .1, FL + .40), (tx + s * .62, ty + .1, FL + .45), .18, C['red'] if s > 0 else C['teal'], 20); [cyl('wood', (tx + s * .62 + .12 * a, ty + .1 + .12 * b_, FL), (tx + s * .62 + .10 * a, ty + .1 + .1 * b_, FL + .40), .014, C['oakd'], 8) for a in (-1, 1) for b_ in (-1, 1)]
    lathe('ceramic', Matrix.Translation((tx, ty, FL + .735)), [(.04, 0), (.13, .06), (.125, .062), (.04, .01)], lin('#c9b8a0'), 20); [lathe('leaf', Matrix.Translation((tx + a, ty + b_, FL + .775)), [(.001, 0), (.035, .02), (.038, .04), (.02, .068), (.001, .066)], lin('#c4572e'), 10) for a, b_ in ((-.04, 0), (.04, .03), (.01, -.045))]
    # downstairs
    gz = .28
    B('concrete', ix0, ix1, GY + .2, YB - .2, .0, gz, C['concd'], .006); [B('plaster', *q, gz, 3.42, C['plas'], .003, 0) for q in ((-6.42, -6.32, GY + .2, 47.65), (-7.10, -6.32, 47.60, 47.68), (-7.10, -7.02, 47.68, YB - .2), (-6.34, -5.0, 50.62, 50.70))]
    # garage: a bicycle's shelf, crates, a workbench, tins, tools on a board
    B('wood', ix0 + .1, ix0 + .75, 48.6, 51.4, gz + .85, gz + .9, C['ply'], .008)
    for a in (48.7, 51.2):
        for b_ in (ix0 + .15, ix0 + .62): B('wood', b_, b_ + .07, a, a + .07, gz, gz + .85, C['oakd'], .006)
    TS = frame((-9.9 + .6, YB - .2, gz), (1, 0, 0), (0, 0, 1))                 # steel shelves on the back wall
    for zz in (.1, .75): B('metal', .9, 2.6, zz, zz + .025, .02, .42, C['steel'], .004, T=TS)
    for i in range(6): B('plastic' if i % 2 else 'wood', .95 + .27 * i, 1.17 + .27 * i, .775, .775 + rng.uniform(.15, .28), .06, .36, rng.choice([C['red'], C['shut'], C['ply'], C['brass'], C['teal']]), .012, T=TS)
    B('wood', ix0, ix0 + .02, 49.0, 50.9, gz + 1.1, gz + 1.9 - .45, C['ply'], .004)
    for i in range(6): y_ = 49.15 + .3 * i; B('metal', ix0 + .02, ix0 + .035, y_, y_ + .025, gz + 1.12, gz + 1.12 + rng.uniform(.14, .3), C['steel'], .004); B('wood', ix0 + .02, ix0 + .045, y_ - .01, y_ + .035, gz + 1.3, gz + 1.42, C['red'], .006)
    for i in range(5): cyl('metal', (ix0 + .4, 48.85 + .19 * i, gz + .9), (ix0 + .4, 48.85 + .19 * i, gz + 1.06), .07, rng.choice([C['white'], C['red'], C['teal'], C['brass']]), 16)
    bicycle((-7.6, 49.3, gz), math.radians(82), lin('#3a7c86'))
    lamp('garage', (-8.2, 50.3, 3.1), 130, '#ffd0a0', .1); box('metal', -8.8, -7.6, 50.24, 50.36, 3.36, 3.42, C['white'], .01); box('glow', -8.75, -7.65, 50.27, 50.33, 3.345, 3.362, tuple(q * 3 for q in lin('#ffdcb0')), .004, 0)
    # the hall: tiles at the door, a step, a coat rail, a mirror, a shelf of keys, the stair up along the left
    B('stone', -6.3, -5.02, GY + .2, 47.55, gz - .01, gz + .012, C['stone'], .004); B('wood', -7.0, -5.02, 47.55, 50.6, gz, gz + .12, C['floor'], .010)
    for i in range(12): B('wood', -7.0, -6.1, 48.0 + .235 * i, 48.0 + .235 * (i + 1) + .03, gz + .12 + .265 * i + .225, gz + .12 + .265 * i + .265, C['oak'], .006); B('wood', -7.0, -6.1, 48.0 + .235 * i, 48.0 + .235 * i + .02, gz + .12 + .265 * i, gz + .12 + .265 * i + .225, lin('#cdbba4'), .003)
    for i in range(0, 12, 2): cyl('wood', (-6.14, 48.12 + .235 * i, gz + .38 + .265 * i), (-6.14, 48.12 + .235 * i, gz + 1.25 + .265 * i), .014, C['oakd'], 8)
    tube('wood', [(-6.14, 47.95, gz + 1.15), (-6.14, 50.6, gz + 1.15 + 2.65 / .235 * .265)], .026, C['oak'], 10)
    TH_ = frame((-5.02, 50.62, 0), (0, -1, 0), (0, 0, 1))                                    # (the plaza's wall, from inside: u runs back to the door)
    B('wood', .12, 1.25, 2.02, 2.10, .0, .03, C['oakd'], .006, T=TH_)
    for i, (t_, l_) in enumerate(((lin('#7a3a3a'), .95), (lin('#3c5a72'), 1.05), (lin('#8a7a50'), .80))): u_ = .26 + .34 * i; cyl('metal', TH_ @ Vector((u_, 2.06, .03)), TH_ @ Vector((u_, 2.09, .09)), .009, C['brass'], 8); folds(TH_, u_ - .14, u_ + .14, 2.06 - l_, 2.07, .085, t_, 3, .035, rows=10); B('cloth', u_ - .10, u_ + .10, 1.96, 2.06, .05, .12, t_, .03, T=TH_)
    TP = frame((-7.02, 47.7, 0), (0, 1, 0), (0, 0, 1)); bars(frame((-6.32, 46.95, 0), (0, 1, 0), (0, 0, 1)), .05, .50, 1.3, 2.3, .0, .03, .04, C['oak'], 'wood'); B('mirror', .08, .47, 1.33, 2.27, .004, .012, (.8, .8, .85), .001, 0, T=frame((-6.32, 46.95, 0), (0, 1, 0), (0, 0, 1)))
    B('wood', -5.30, -5.02, 47.75, 48.0 - .02, gz + .12, gz + 1.0, C['oakd'], .010); lathe('ceramic', Matrix.Translation((-5.16, 47.86, gz + 1.0)), [(.04, 0), (.09, .035), (.088, .04), (.04, .012)], C['teal'], 16)
    for i in range(3): [B('leather', -6.18 + .34 * i + q, -6.18 + .34 * i + q + .09, 47.18, 47.44, gz + .012, gz + .08, [C['ink'], C['red'], C['oak']][i], .025) for q in (0, .12)]
    lathe('shade', Matrix.Translation((-5.75, 48.3, 2.78)), [(.15, 0), (.15, .16), (.13, .19)], lin('#ffc890'), 20, 0, caps=False); cyl('plastic', (-5.75, 48.3, 2.95), (-5.75, 48.3, 3.42), .005, C['ink'], 6); lamp('hall', (-5.75, 48.3, 2.66), 85, '#ffa080', .1)
    folds(frame((d_strip[0], GY + .26, 0), (1, 0, 0), (0, 0, 1)), 0, d_strip[1] - d_strip[0], 1.05, 3.1, 0, lin('#e8a8a0'), 3, .022, 'sheer', rows=14)                   # a short blind over the strip of glass
    # the back hall under the stair's head: tiles, the washing machine, crates, umbrellas, its own lamp
    for i in range(9):
        for j in range(8): B('ceramic', -7.0 + .22 * i, -7.0 + .22 * (i + 1) - .004, 50.70 + .212 * j, 50.70 + .212 * (j + 1) - .004, gz - .005, gz + .012, lin('#b9b2a8') if (i + j) % 2 else lin('#7d8790'), .003, .08)
    B('plastic', -6.98, -6.38, 50.76, 51.36, gz + .02, gz + .90, C['white'], .03); A_, _ = axis((-6.38, 51.06, gz + .46), (-5, 51.06, gz + .46)); lathe('metal', A_, [(.21, 0), (.21, .02), (.17, .03), (.17, .004)], C['steel'], 28, caps=False); lathe('plastic', A_, [(.17, .008), (.001, .02)], lin('#2a3440'), 28, caps=False); B('plastic', -6.385, -6.372, 50.82, 51.30, gz + .76, gz + .86, C['steel'], .004)
    for i in range(3): B('wood', -6.98, -6.55, 51.5 + .0, 51.95, gz + .02 + .29 * i, gz + .29 + .29 * i, C['ply'], .012); [B('wood', -6.56, -6.54, 51.52, 51.93, gz + .05 + .29 * i + .08 * k_, gz + .11 + .29 * i + .08 * k_, C['oak'], .004) for k_ in range(3)]
    B('wood', -6.98, -6.0, 50.71, 50.95, 1.75, 1.79, C['oak'], .006); [flask((-6.88 + .145 * i, 50.83, 1.79), (.24, .17, .28, .15, .22, .26)[i], (.045, .05, .04, .05, .045, .038)[i], [lin('#4a7a9a'), C['white'], lin('#c8603c'), lin('#d8b048'), C['teal'], lin('#a85a7a')][i]) for i in range(6)]; [box('cloth', -6.5 + .0, -6.06, 50.74, 50.95, 2.22 + .05 * i, 2.265 + .05 * i, t_, .018) for i, t_ in enumerate((lin('#d8c8b8'), lin('#8aa0b0'), lin('#c08a80'), C['white']))]; B('wood', -6.98, -6.0, 50.71, 50.95, 2.18, 2.22, C['oak'], .006); folds(frame((-7.0, 51.4, 0), (0, 1, 0), (0, 0, 1)), .62, 1.0, 1.3, 2.05, .05, lin('#8a9aa8'), 4, .03, rows=10); cyl('wood', (-6.95, 51.95, 2.06), (-6.95, 52.38, 2.06), .010, C['oak'], 8); skirt(-7.02, -5.0, 50.7, 52.4, gz, gaps=(('y1', -6.25, -5.3), ('x1', 50.8, 51.75))); skirt(-7.02, -5.0, 47.68, 50.62, gz + .12); switch(frame((-5.35, 50.62, 0), (1, 0, 0), (0, 0, 1)), 0, 1.45)
    lathe('ceramic', Matrix.Translation((-5.95, 50.86, gz + .012)), [(.10, 0), (.12, .02), (.11, .42), (.12, .44), (.10, .44)], C['teald'], 18); [cyl('cloth', (-5.95 + a, 50.86, gz + .1), (-5.95 + a * 2, 50.88, gz + .84), .022, t_, 8) for a, t_ in ((-.04, C['red']), (.03, C['shut']), (.0, C['brass']))]
    B('wood', -5.05, -5.02, 51.95, 52.3, 1.9, 1.97, C['oakd'], .005); cyl('wood', (-5.2, 50.78, gz + .02), (-5.28, 50.74, 1.75), .012, C['oak'], 8); cyl('cloth', (-5.2, 50.78, gz + .02), (-5.2, 50.78, gz + .2), .05, C['brass'], 10, r1=.02)
    cyl('plastic', (-5.8, 51.5, 3.42), (-5.8, 51.5, 3.05), .005, C['ink'], 6); lathe('metal', Matrix.Translation((-5.8, 51.5, 2.9)), [(.17, 0), (.14, .07), (.03, .15)], C['red'], 20, caps=False); lathe('glow', Matrix.Translation((-5.8, 51.5, 2.86)), [(.01, 0), (.04, .03), (.03, .08)], tuple(q * 3 for q in lin('#ffdca8')), 12); lamp('back_hall', (-5.8, 51.5, 2.78), 60, '#ffc080', .08)


def kitchenware(T, u0, u1, v, n=.02):
    """what hangs and stands over a worktop at height v: a rail of tools, lidded jars with labels, a board, a kettle's trivet"""
    cyl('metal', T @ Vector((u0, v + .50, n + .05)), T @ Vector((u1, v + .50, n + .05)), .008, C['steel'], 8); k = int((u1 - u0) / .13)
    for q in (u0, u1): cyl('metal', T @ Vector((q, v + .50, n)), T @ Vector((q, v + .50, n + .05)), .008, C['steel'], 8)
    for i in range(k):
        u = u0 + .06 + .13 * i; L = rng.uniform(.18, .26); cyl('metal' if i % 3 else 'wood', T @ Vector((u, v + .50, n + .05)), T @ Vector((u, v + .50 - L, n + .05)), .007, C['steel'] if i % 3 else C['oak'], 8); q = T @ Vector((u, v + .48 - L, n + .05))
        if i % 3 == 0: box('wood', u - .03, u + .03, v + .41 - L, v + .50 - L, n + .043, n + .057, C['oak'], .006, T=T)
        elif i % 3 == 1: lathe('metal', Matrix.Translation(q), [(.001, -.035), (.030, -.025), (.042, 0), (.038, 0), (.026, -.02)], C['steel'], 16, caps=False)
        else: box('metal', u - .035, u + .035, v + .42 - L, v + .50 - L, n + .047, n + .053, C['steel'], .002, T=T)
    for i in range(int((u1 - u0) / .24)):
        u = u0 + .10 + .24 * i; h = rng.uniform(.10, .17); t = rng.choice([C['paper'], C['teal'], C['terra'], C['brass'], lin('#8a9a7a')]); q = Matrix.Translation(T @ Vector((u, v, n + .11))); lathe('ceramic', q, [(.045, 0), (.05, .008), (.05, h), (.044, h + .008)], t, 18); lathe('wood', q @ Matrix.Translation((0, 0, h + .006)), [(.047, 0), (.047, .016), (.014, .02), (.014, .034), (.001, .036)], C['oak'], 16); box('paper', u - .025, u + .025, v + h * .35, v + h * .7, n + .158, n + .161, C['paper'], .001, T=T)
    obox('wood', T, ((u0 + u1) / 2, v + .17, n + .04), (.26, .34, .018), C['oak'], .01, R=Matrix.Rotation(-.12, 4, 'X'))


def flask(p, h, r, t, lab=True):
    """a household bottle: shoulders, neck, cap, label"""
    M = Matrix.Translation(p); lathe('plastic', M, [(r * .85, 0), (r, .012), (r, h * .58), (r * .8, h * .70), (r * .34, h * .78), (r * .34, h * .86)], t, 18); lathe('plastic', M, [(r * .42, h * .85), (r * .42, h), (r * .3, h * 1.01), (.001, h * 1.01)], rng.choice([C['white'], C['red'], C['ink'], C['teal']]), 14)
    if lab: lathe('paper', M, [(r * 1.012, h * .16), (r * 1.012, h * .46)], rng.choice([C['paper'], lin('#e0c070'), lin('#a8c8c0')]), 18, caps=False, arc=.6)


def skirt(x0, x1, y0, y1, z, t=None, gaps=()):
    """a room's skirting, round its four walls; gaps: (wall, from, to) for its doors"""
    t = t or C['oakd']
    for w, a, b_ in (('y0', x0, x1), ('y1', x0, x1), ('x0', y0, y1), ('x1', y0, y1)):
        sp = [(a, b_)]
        for g, c, d in gaps:
            if g == w: sp = [q for p_, e in sp for q in ((p_, min(e, c)), (max(p_, d), e)) if q[1] - q[0] > .03]
        for p_, e in sp: box('wood', *((p_, e, y0, y0 + .016) if w == 'y0' else (p_, e, y1 - .016, y1) if w == 'y1' else (x0, x0 + .016, p_, e) if w == 'x0' else (x1 - .016, x1, p_, e)), z, z + .09, t, .003)


def switch(T, u, v):
    box('plastic', u - .035, u + .035, v - .06, v + .06, 0, .008, C['white'], .004, T=T); box('plastic', u - .013, u + .013, v - .025, v + .025, .008, .013, C['white'], .002, T=T)


def fridge_notes(T, u, v, n):
    """notes, magnets and a postcard on a fridge door"""
    for du, dv, w, h, t in ((.10, .05, .10, .13, C['paper']), (.25, .10, .13, .09, lin('#c9785a')), (.12, -.17, .08, .08, lin('#d8c060')), (.30, -.10, .09, .12, lin('#7a9ab0'))): obox('paper', T, (u + du + w / 2, v + dv + h / 2, n + .002), (w, h, .002), t, .0005, R=Matrix.Rotation(rng.uniform(-.12, .12), 4, 'Z')); cyl('plastic', T @ Vector((u + du + w / 2, v + dv + h - .015, n + .003)), T @ Vector((u + du + w / 2, v + dv + h - .015, n + .012)), .011, rng.choice([C['red'], C['teal'], C['brass']]), 12)


def bicycle(p, a, col):
    M = Matrix.Translation(p) @ Matrix.Rotation(a, 4, 'Z'); q = lambda x, y, z: M @ Vector((x, y, z)); r = .33
    for cx in (-.52, .52):
        A, _ = axis(q(cx, -.001, r), q(cx, 1, r))
        lathe('rubber', A, [(r, -.018), (r + .012, 0), (r, .018), (r - .02, .012), (r - .02, -.012), (r, -.018)], C['ink'], 32, caps=False); lathe('metal', A, [(r - .018, -.012), (r - .034, 0), (r - .018, .012)], C['alu'], 32, caps=False)
        cyl('metal', q(cx, -.05, r), q(cx, .05, r), .022, C['steel'], 12)
        for i in range(16): b_ = i * math.pi / 8; cyl('metal', q(cx, .02 * (-1) ** i, r), q(cx + (r - .03) * math.cos(b_), 0, r + (r - .03) * math.sin(b_)), .0018, C['alu'], 4)
        tube('metal', [q(cx + (r + .035) * math.cos(b_), 0, r + (r + .035) * math.sin(b_)) for b_ in np.linspace(.5, 2.9, 12)], .012, col, 6)
    bb, seat, head, h2 = (-.08, 0, .30), (-.24, 0, .80), (.36, 0, .82), (.385, 0, .70)
    for a_, b_, k in ((bb, seat, .016), (seat, head, .014), (bb, h2, .018), (bb, (-.52, 0, r), .011), (seat, (-.52, 0, r), .009), ((.34, 0, .92), (.52, 0, r), .013)): cyl('metal', q(*a_), q(*b_), k, col, 10)
    cyl('metal', q(*seat), q(-.28, 0, .92), .012, C['alu'], 10); box('leather', -.42, -.14, -.075, .075, .92, .97, C['ink'], .025, T=M)
    tube('metal', [q(.34, 0, .92), q(.33, 0, 1.0), q(.30, -.12, 1.03), q(.18, -.27, 1.02)], .011, C['alu'], 8); tube('metal', [q(.33, 0, 1.0), q(.30, .12, 1.03), q(.18, .27, 1.02)], .011, C['alu'], 8)
    for s in (-1, 1): cyl('rubber', q(.24, s * .2, 1.022), q(.16, s * .29, 1.02), .016, C['ink'], 10)
    A, _ = axis(q(bb[0], -.04, bb[2]), q(bb[0], 1, bb[2])); lathe('metal', A, [(.09, 0), (.09, .006), (.07, .006), (.07, 0)], C['steel'], 24)
    for s, d in ((-1, 1), (1, -1)): cyl('metal', q(bb[0], s * .05, bb[2]), q(bb[0] + d * .1, s * .06, bb[2] - d * .13), .009, C['steel'], 8); box('rubber', bb[0] + d * .1 - .045, bb[0] + d * .1 + .045, s * .1 - .035, s * .1 + .035, bb[2] - d * .13 - .01, bb[2] - d * .13 + .01, C['ink'], .005, T=M)
    for i in range(7): tube('metal', [q(.42, -.13 + .043 * i, .78), q(.70, -.13 + .043 * i, .78)], .003, C['steel'], 5)
    for zz in (.78, .9, 1.0): tube('metal', [q(.42, -.14, zz), q(.72, -.14, zz), q(.72, .14, zz), q(.42, .14, zz), q(.42, -.14, zz)], .005, C['steel'], 6)
    for i in range(10): tube('metal', [q(.42 + .03 * i, -.14, .78), q(.42 + .03 * i, -.14, 1.0)], .002, C['steel'], 4); tube('metal', [q(.42 + .03 * i, .14, .78), q(.42 + .03 * i, .14, 1.0)], .002, C['steel'], 4)
    tube('metal', [q(-.2, .06, .3), q(-.3, .16, .02)], .008, C['steel'], 6)


# ================================================================ the right house: dark wood, its gable to the street
RX0, RXC = X(768), X(834)
RX1 = 2 * RXC - RX0
OVF, OVB = .60, .55                        # the roof past the gables
YG = YF - OVF                              # the barge boards' plane
SL = math.atan((Z(446.5, YG) - Z(488, YG)) / (X(834, YG) - X(752, YG)))      # the roof's slope
APZ = Z(446.5, YG)                         # its top at the ridge (over the tiles)
RT = .13                                   # tiles and battens, square to the slope
F2 = 4.12                                  # the upper floor
C2 = 7.16                                  # its ceiling
PINK = ('#ff8468', '#ff9a78', '#f06a5c', '#a8405a', '#5a3560')


def roofz(x): return APZ - abs(x - RXC) * math.tan(SL)


def glowcol(k, base=None):
    """the household's light on a cloth or a paper: k 0 (its shade) to 1 (its lamp)"""
    st = [lin(c) for c in ('#2e2048', '#6a2a4e', '#bc464e', '#f07658', '#ffb488')]
    k = max(0, min(.999, k)) * 4; i = int(k); f = k - i
    return tuple((st[i][c] * (1 - f) + st[i + 1][c] * f) for c in range(3))


def pane(T, u0, u1, v0, v1, n): glass(T, u0, u1, v0, v1, n)


def dark_house():
    group('dark_house')
    D = YB - YF; WI = RX1 - RX0; T = walls(RX0, RX1, YF, YB); TF = T['front']
    U = lambda c: X(c) - RX0
    nv, nd, nl, ps = C['navy'], C['navyd'], C['navyl'], C['post']
    zf0, zs, zh = .39, Z(634), Z(577.5)
    top2 = roofz(RX0) - RT - .22                                           # the side walls' top plate
    # stone footing and the sills
    for t, w in ((TF, WI), (T['right'], D), (T['back'], WI), (T['left'], D)):
        k = int(w / .8)
        for i in range(k): box('stone', w * i / k + .003, w * (i + 1) / k - .003, PAVE - .3, zf0, -.16, .03, C['stone'], .02, .2, T=t)
        box('wood', 0, w, zf0, zs, -.12, .04, nd, .012, T=t)
    # openings
    fw = (U(775), U(802.6), Z(602.8), Z(580.5)); fd = (U(807.6), U(860.6), zs, zh); fs = (U(874.5), U(890), 1.75, 2.75)
    hf1 = [(fw[0], fw[1], Z(603.5), Z(579)), fd, fs]
    uw = (U(803), U(860.6), Z(531), Z(497.5)); bd = (U(873), U(893), F2 + .05, 6.05)
    hf2 = [uw, bd]
    hl1 = [(1.0, 2.6, 1.35, 2.75), (4.35, 5.1, 1.7, 2.6)]; hl2 = [(1.1, 2.5, 5.1, 6.4), (4.2, 5.0, 5.35, 6.35)]
    hr1 = [(1.2, 2.4, 1.45, 2.65), (4.2, 5.2, 1.7, 2.6)]; hr2 = [(1.4, 2.9, 5.1, 6.4), (4.3, 5.0, 5.35, 6.35)]
    hb1 = [(.75, 3.25, .49, 2.65), (4.3, 5.2, .49, 2.5)]; hb2 = [(1.0, 2.7, 4.95, 6.45), (4.1, 5.4, 5.1, 6.4)]
    group('dark_rooms')
    for t, w, h1, h2 in ((TF, WI, hf1, hf2), (T['right'], D, hr1, hr2), (T['back'], WI, hb1, hb2), (T['left'], D, hl1, hl2)):
        panels('plaster', t, [.0, w], [zf0, 3.55], h1, -.13, -.004, C['rose'], .001, tone=0); panels('plaster', t, [.0, w], [3.55, top2], h2, -.13, -.004, C['rose'], .001, tone=0)
    group('dark_house')
    # posts and beams
    pw = X(774.6) - X(768)
    for t, w, us in ((TF, WI, [0, WI - pw]), (T['back'], WI, [0, WI - pw]), (T['left'], D, [0, 2.95, D - .2]), (T['right'], D, [0, 2.95, D - .2])):
        for u in us: box('wood', u, u + (pw if w == WI else .2), zs, top2, -.05, .055, ps, .012, T=t)
        for z in (3.62, 6.85) if w == D else (3.62,): box('wood', 0, w, z, z + .2, -.05, .062, nd, .012, T=t)
    # --- ground floor front: head beam, window, jamb, doors, right part
    box('wood', U(774.6), WI - pw, zh, Z(571.6), -.05, .075, nl, .012, T=TF); box('wood', U(774.6), WI - pw, Z(571.4), Z(566.2), -.04, .05, nv, .01, T=TF)
    box('wood', U(774.6), WI - pw, zh - .03, zh + .003, -.03, .09, nd, .006, T=TF)
    w0, w1, w2, w3 = fw
    bars(TF, w0, w1, Z(603.5), Z(579), -.06, .05, .055, nl, 'wood', .008)
    mid = (w0 + w1) / 2
    for a, b_, n in ((w0 + .055, mid + .03, -.012), (mid - .03, w1 - .055, .016)):
        bars(TF, a, b_, w2 + .03, w3 - .03, n - .014, n + .014, .042, nl, 'wood', .005); zz = Z(591.2); box('wood', a + .042, b_ - .042, zz - .018, zz + .018, n - .012, n + .012, nl, .004, T=TF)
        pane(TF, a + .04, b_ - .04, w2 + .07, w3 - .07, n); box('wood', a, b_, w3 - .06, w3 + .02, n - .07, n - .02, nd, .003, T=TF); box('wood', a, b_, w2 - .02, w2 + .06, n - .07, n - .02, nd, .003, T=TF)
    box('wood', mid - .062, mid + .062, w2 + .03, w3 - .03, .028, .052, nl, .008, T=TF)
    box('wood', w0 - .03, w1 + .03, Z(606.2), Z(603.5), -.03, .12, nl, .01, T=TF); box('wood', w0, w1, Z(610.5), Z(606.2), -.03, .045, nd, .008, T=TF)
    for a, b_ in ((610.8, 617), (617, 624), (624, 634)): box('wood', w0, w1, Z(b_) + .009, Z(a) - .003, -.02, .024 + rng.uniform(0, .014), nv, .014, .38, T=TF)
    box('wood', w1, U(807.6), zs, zh, -.06, .085, ps, .012, T=TF)                                       # the jamb the lantern hangs by
    # the two latticed doors, the right one left open a little
    zm = Z(608.2)
    for c0, c1, n in ((807.8, 832.2, .035), (836.8, 860.6, -.012)):
        a, b_ = U(c0), U(c1); s = .085
        bars(TF, a, b_, zs + .02, zh - .02, n - .018, n + .018, s, nl, 'wood', .007); box('wood', a + s, b_ - s, zm - .06, zm + .06, n - .018, n + .018, nl, .007, T=TF)
        k = 8
        for i in range(k + 1): q = a + s + (b_ - a - 2 * s) * i / k; box('wood', q - .024, q + .024, zm + .06, zh - .02 - s, n - .004, n + .016, nd, .004, T=TF)
        for zz in (zm + .42, zh - .45): box('wood', a + s, b_ - s, zz - .009, zz + .009, n - .012, n - .002, nd, .003, T=TF)
        pane(TF, a + s - .01, b_ - s + .01, zm + .05, zh - .02 - s + .01, n - .013)
        for i in range(4): q0, q1 = a + s + (b_ - a - 2 * s) * i / 4, a + s + (b_ - a - 2 * s) * (i + 1) / 4; box('wood', q0 + .002, q1 - .002, zs + .02 + s, zm - .06, n - .01, n + .003 + .005 * (i % 2), lin('#5c688c'), .010, .34, T=TF)
        q = b_ - s * .5 if c0 < 820 else a + s * .5
        box('metal', q - .018, q + .018, zm - .02, zm + .14, n + .016, n + .022, C['brass'], .004, T=TF); box('metal', q - .009, q + .009, zm + .0, zm + .12, n + .0205, n + .0235, C['ink'], .003, T=TF)
    for n in (.035, -.012): box('metal', U(807.6), U(860.6), zs, zs + .018, n - .008, n + .008, C['brass'], .003, T=TF)
    # right of the doors: post, meter box, a small barred window, boards
    box('wood', U(860.6), U(866.5), zs, zh, -.06, .07, ps, .012, T=TF)
    boards(TF, U(866.5), WI - pw, zs, zh, [(fs[0] - .05, fs[1] + .05, fs[2] - .05, fs[3] + .05)], nv)
    bars(TF, fs[0] - .05, fs[1] + .05, fs[2] - .05, fs[3] + .05, -.03, .06, .05, nl, 'wood'); pane(TF, fs[0], fs[1], fs[2], fs[3], -.02)
    for i in range(7): q = fs[0] + (fs[1] - fs[0]) * (i + .5) / 7; box('wood', q - .014, q + .014, fs[2] - .02, fs[3] + .02, .0, .04, nd, .004, T=TF)
    meterbox(TF, U(865.2), Z(624.5), .33, 1.0, .16, C['steel']); pipe(TF, [(U(868.6), Z(603.5), .07), (U(868.6), 3.9, .07)], .02, C['steel'])
    # the plaque by the door (bronze, on the corner post), the bell
    box('metal', U(769.6), U(773.2), Z(605.4), Z(598), .055, .068, C['brass'], .004, T=TF)
    for i in range(5): box('metal', U(771), U(772), Z(599.6 + i * 1.0), Z(599.0 + i * 1.0), .068, .0705, C['ink'], .001, T=TF)
    # the paper lantern on its iron bracket
    lxu, lz0, lz1, ln = U(804.4), Z(587.4), Z(579.4), .23; lx = RX0 + lxu
    box('metal', lxu - .03, lxu + .03, Z(577.6), Z(573.6), .075, .09, C['ink'], .004, T=TF); tube('metal', [(lx, YF - .09, Z(575)), (lx, YF - ln, Z(575)), (lx, YF - ln, lz1 + .05)], .009, C['ink'], 8)
    tube('metal', [(lx, YF - .09, Z(577)), (lx, YF - .16, Z(576.6)), (lx, YF - ln + .02, Z(575))], .006, C['ink'], 6)
    M = Matrix.Translation((lx, YF - ln, lz0)); h = lz1 - lz0; prof = []
    for i in range(13): t = i / 12; prof.append((.135 * (.84 + .16 * math.sin(math.pi * t) ** .6) + (.006 if i % 2 else 0), h * t))
    b0 = len(BAGS)
    V, fs_, uv, ts = [], [], [], []
    for i, (r, z) in enumerate(prof):
        for a, b_ in ring(20, r): V.append((lx + a, YF - ln + b_, lz0 + z))
        if i:
            for j in range(20): q = (j + 1) % 20; fs_.append(((i - 1) * 20 + j, (i - 1) * 20 + q, i * 20 + q, i * 20 + j)); uv.append([(0, 0)] * 4); g = math.sin(math.pi * (i - .5) / 12); ts.append(tuple(v * (.55 + .75 * g) for v in lin('#ff7a34' if g < .8 else '#ff9a4c')))
    emit('glow', V, fs_, uv, ts, None, [True] * len(fs_), 0)
    for z0, z1 in ((lz0 - .035, lz0 + .006), (lz1 - .006, lz1 + .04)): cyl('wood', (lx, YF - ln, z0), (lx, YF - ln, z1), .095, C['black'], 20)
    for i in range(4): a_ = math.pi / 4 + i * math.pi / 2; tube('metal', [(lx + q * math.cos(a_), YF - ln + q * math.sin(a_), z_) for q, z_ in ((.10, lz1 + .02), (.15, lz1 - .02), (.15, lz0 + .02), (.10, lz0 - .02))], .008, C['ink'], 6)
    for z_ in (lz0 + .02, lz1 - .02): lathe('metal', Matrix.Translation((lx, YF - ln, z_ - .008)), [(.143, 0), (.156, .002), (.156, .014), (.143, .016)], C['ink'], 20, caps=False)
    tube('cloth', [(lx, YF - ln, lz0 - .03), (lx, YF - ln, lz0 - .14)], [.004, .013], C['red'], 6)
    lamp('lantern', (lx, YF - ln - .30, (lz0 + lz1) / 2 - .10), 62, '#ff7430', .13)
   
    # the step, the stones, pots by the unseen end
    for a, b_ in ((772, 803), (803, 834), (834, 866)): box('stone', X(a) + .004, X(b_) - .004, YF - .52, YF - .03, PAVE - .05, Z(636.2), C['stone'], .022, .16)
    # --- the balcony over the ground floor: joists, floor, boarded front with its posts, rail
    group('dark_balcony')
    P0 = .82; yb = YF - P0; ub = lambda c: X(c, yb) - RX0
    zr1, zr0, zfl = Z(546, yb), Z(563, yb), Z(565.3, yb)
    a0, a1 = ub(765.6), WI + .12
    for i in range(9): u = a0 + .06 + (a1 - a0 - .2) * i / 8; box('wood', u, u + .09, zfl - .12, zfl, -.05, P0 + .02, nd, .008, T=TF); prism('wood', frame(TF @ Vector((u + .075, zfl - .12, 0)), (0, -1, 0), (0, 0, 1)), [(0, -.45), (.05, -.45), (.5, -.05), (.5, 0), (0, 0)], 0, .06, nd, .006)
    for i in range(5): box('wood', a0, a1, zfl, zfl + .03, P0 * i / 5 + .003, P0 * (i + 1) / 5 - .003, nd, .005, .2, T=TF)
    box('wood', a0 - .02, a1 + .02, zfl - .03, zr0 + .03, P0 - .02, P0 + .035, C['navyd'], .01, T=TF)
    box('wood', a0 - .03, a1 + .03, zr1 - .045, zr1 + .02, P0 - .065, P0 + .05, nl, .012, T=TF)
    st = (9.57 * yb / F_PX); k = 0; u = ub(773.3)
    while u - st > a0: u -= st
    us = [a0 + .02]
    while u < a1 - .06: us.append(u); u += st
    us.append(a1 - .05)
    for u in us: box('wood', u - .022, u + .022, zr0, zr1 - .04, P0 - .03, P0 + .035, nl, .007, T=TF)
    box('wood', a0 + .03, a1 - .03, zr0, zr1 - .04, P0 - .040, P0 - .024, nd, .002, T=TF)
    k = int((a1 - a0) / .155)
    for i in range(k): a, b_ = a0 + (a1 - a0) * i / k, a0 + (a1 - a0) * (i + 1) / k; box('wood', a + .003, b_ - .003, zr0 + .01, zr1 - .05, P0 - .022, P0 - .004, nd, .004, .28, T=TF)
    for u in (a0, a1 - .05):                                                                       # its two ends
        box('wood', u, u + .05, zr1 - .045, zr1 + .02, 0, P0, nl, .01, T=TF); box('wood', u, u + .05, zfl - .03, zr0 + .03, 0, P0, nd, .01, T=TF)
        for i in range(5): n = P0 * (i + .5) / 5; box('wood', u + .012, u + .034, zr0, zr1 - .04, n - .07, n + .07, nd, .004, .25, T=TF)
    # the black banner: rod, ball, clamps, cloth with its torn foot, gold piping, a ring
    yr = P0 + .10; bu = lambda c: X(c, YF - yr) - RX0; bz = lambda r: Z(r, YF - yr); gold = lin('#ecc878'); blk = lin('#51474c')
    rz = bz(542.2); cyl('metal', TF @ Vector((bu(772.5), rz, yr)), TF @ Vector((bu(791.6), rz, yr)), .015, lin('#8a6a3c'), 10)
    for c in (772.2, 791.8): lathe('metal', Matrix.Translation(TF @ Vector((bu(c), rz - .035, yr))), [(.001, 0), (.028, .012), (.036, .035), (.028, .058), (.001, .07)], gold, 14)
    for c in (775.5, 788.5): box('metal', bu(c) - .02, bu(c) + .02, rz - .03, rz + .025, yr - .02, yr + .02, C['ink'], .005, T=TF); box('metal', bu(c) - .012, bu(c) + .012, zr1, rz, P0 - .0, P0 + .03, C['ink'], .004, T=TF); box('metal', bu(c) - .012, bu(c) + .012, rz - .03, rz - .006, P0, yr, C['ink'], .004, T=TF)
    c0, c1 = bu(774.6), bu(789.6); nu, nw = 22, 18
    foot = lambda t: bz(558.5 + 11.5 * t) + .025 * math.sin(t * 40) * (.5 + .5 * math.sin(t * 13))
    P = [[TF @ Vector((c0 + (c1 - c0) * j / nu, rz - .01 + (foot(j / nu) - rz) * i / nw - .035 * math.sin(math.pi * j / nu) * (1 - i / nw), yr + .046 * math.sin(j * .75 + .9 * math.sin(i * .25)) * (.30 + i / nw) + .012)) for j in range(nu + 1)] for i in range(nw + 1)]
    sheet('cloth', P, lambda i, j: gold if j in (1, nu - 2) and i > 0 else blk, tone=0)
    rcx, rcz = (bu(782.2)), bz(550.4)
    tube('metal', [TF @ Vector((rcx + .155 * math.cos(a), rcz + .155 * math.sin(a), yr + .078)) for a in np.linspace(0, 6.283, 29)], .012, gold, 6, 0); cyl('metal', TF @ Vector((rcx, rcz, yr + .05)), TF @ Vector((rcx, rcz, yr + .066)), .026, gold, 12)
    # --- upper floor front: boards, battens, the curtained window, its hood and railing
    group('dark_house')
    cl = lambda v: (RXC - RX0 - max(0, (APZ - RT - .1 - v) / math.tan(SL)), RXC - RX0 + max(0, (APZ - RT - .1 - v) / math.tan(SL)))
    fr2 = (uw[0] - .02, uw[1] + .02, uw[2] - .02, uw[3] + .02)
    boards(TF, pw, WI - pw, 3.82, APZ - RT - .12, [fr2, bd], nv, clip=cl)
    for c in (776, 789.4, 799.8, 863.6): box('wood', U(c) - .028, U(c) + .028, 3.82, min(7.61, APZ - RT - .16 - abs(U(c) - (RXC - RX0)) * math.tan(SL)), .012, .062, nl, .007, T=TF)
    q0, q1 = cl(7.72); box('wood', q0 + .1, q1 - .1, 7.60, 7.82, -.02, .085, nd, .012, T=TF); box('wood', q0 + .02, q1 - .02, 7.82, 7.87, -.02, .12, nl, .008, T=TF)     # the tie beam, its blocks
    k = 22
    for i in range(k): u = q0 + .25 + (q1 - q0 - .5) * i / (k - 1); box('wood', u - .035, u + .035, 7.87, 7.94, .0, .11, nl, .006, T=TF)
    gz = 8.42; gx = RXC - RX0                                                                      # the gable's louvred vent
    bars(TF, gx - .34, gx + .34, gz - .26, gz + .2, .0, .07, .045, nl, 'wood', .006); box('wood', gx - .3, gx + .3, gz - .22, gz + .16, .0, .012, C['black'], .002, T=TF)
    for i in range(6): obox('wood', TF, (gx, gz - .185 + .062 * i, .035), (.6, .05, .012), nv, .003, R=Matrix.Rotation(.7, 4, 'X'))
    u0, u1, v0, v1 = uw
    bars(TF, u0, u1, v0, v1, -.09, .07, .09, nl, 'wood', .01); m = (U(831) + U(833.6)) / 2
    for a, b_, n in ((u0 + .09, m + .05, -.045), (m - .05, u1 - .09, -.01)):
        bars(TF, a, b_, v0 + .09, v1 - .09, n - .015, n + .015, .05, nl, 'wood', .005); glass(TF, a + .04, b_ - .04, v0 + .13, v1 - .13, n)
    box('wood', m - .05, m + .05, v0 + .09, v1 - .09, -.03, .012, nl, .006, T=TF)
    def cur(fu, fv, s): return tuple(q * 1.0 for q in glowcol(min(1, .10 + 1.0 * min(1, fv * 1.45)) * (.70 + .30 * s) * (1.04 - .42 * abs(2 * fu - 1) ** 2.2)))
    cw = (u1 - u0) * .435; pk = lin('#f8bcb8')
    for a, b_ in ((u0 + .06, u0 + .06 + cw), (u1 - .06 - cw, u1 - .06)): folds(TF, a, b_, v0 - .25, v1 - .06, -.20, pk, 13, .042, 'sheer', rows=18)
    for i in range(14): lathe('metal', frame(TF @ Vector((u0 + .1 + (i % 7) * .09 + (cw * 3 - .05 if i > 6 else 0), v1 - .07, -.19)), (0, 1, 0), (0, 0, 1)), [(.014, -.003), (.019, 0), (.014, .003)], C['brass'], 10, caps=False)
    cyl('metal', TF @ Vector((u0 + .05, v1 - .07, -.15)), TF @ Vector((u1 - .05, v1 - .07, -.15)), .012, C['brass'], 8)
    box('wood', u0 - .14, u1 + .14, Z(493.5), Z(491.2), -.02, .30, nl, .01, T=TF); box('wood', u0 - .1, u1 + .1, Z(497.2), Z(493.5), -.02, .09, nd, .01, T=TF)
    for q in (u0 - .06, (u0 + u1) / 2, u1 + .06): prism('wood', frame(TF @ Vector((q + .03, Z(493.6), 0)), (0, -1, 0), (0, 0, 1)), [(0, -.24), (.04, -.24), (.26, -.03), (.26, 0), (0, 0)], 0, .055, nl, .006)
    rn = .34; yr2 = YF - rn; ru = lambda c: X(c, yr2) - RX0; rzz = lambda r: Z(r, yr2)               # the window's railing and its floor
    r0, r1 = ru(802.6), ru(861.4)
    box('wood', r0 - .05, r1 + .05, rzz(535.2), rzz(531.4), -.0, rn + .05, nl, .01, T=TF)
    for q in (r0 + .2, (r0 + r1) / 2, r1 - .2): prism('wood', frame(TF @ Vector((q + .03, rzz(535.2), 0)), (0, -1, 0), (0, 0, 1)), [(0, -.3), (.05, -.3), (.32, -.04), (.32, 0), (0, 0)], 0, .06, nd, .006)
    box('wood', ru(796.5), ru(868.5), rzz(519.3), rzz(517.6), rn - .035, rn + .035, nl, .009, T=TF); box('wood', r0, r1, rzz(528.8), rzz(527.6), rn - .018, rn + .018, nd, .006, T=TF)
    for c in (803.6, 860.4): box('wood', ru(c) - .032, ru(c) + .032, rzz(531.6), rzz(519), rn - .032, rn + .032, nl, .008, T=TF)
    for c in (813, 822.4, 832, 841.6, 851): box('wood', ru(c) - .013, ru(c) + .013, rzz(531.6), rzz(519), rn - .018, rn + .018, nd, .005, T=TF)
    for c in (798, 867): box('wood', ru(c) - .022, ru(c) + .022, rzz(519.4) - .05, rzz(519.4), 0, rn, nl, .006, T=TF)
    for s in (r0, r1):
        for v, h in ((rzz(518.4), .035), (rzz(528.2), .022)): box('wood', s - .02 + (.02 if s == r0 else -.02), s + .02 + (.02 if s == r0 else -.02), v - h, v + h, 0, rn, nl, .006, T=TF)
    window(TF, *bd, n=-.03, sash=2, tint=nl, mat='wood', fr=.06, sill=False); folds(TF, bd[0] + .05, bd[0] + .05 + (bd[1] - bd[0]) * .34, bd[2] + .05, bd[3] - .05, -.15, pk, 7, .035, 'sheer', rows=12); cyl('metal', TF @ Vector((bd[0], bd[3] - .05, -.15)), TF @ Vector((bd[1], bd[3] - .05, -.15)), .011, C['brass'], 8)
    # --- sides and back
    dark_sides(T, D, WI, top2, hl1, hl2, hr1, hr2, hb1, hb2)
    dark_roof()
    dark_rooms()


def dark_sides(T, D, WI, top2, hl1, hl2, hr1, hr2, hb1, hb2):
    nv, nd, nl, ps = C['navy'], C['navyd'], C['navyl'], C['post']; zs = Z(634)
    sv = lin('#5c5a74'); bk = lin('#4c516c')
    for side, h1, h2 in (('left', hl1, hl2), ('right', hr1, hr2)):
        t = T[side]
        g = [(a - .04, b_ + .04, c - .04, d + .04) for a, b_, c, d in h1 + h2]
        for a, b_ in ((.2, 2.95), (3.15, D - .2)): boards(t, a, b_, zs, 3.62, g, sv if side == 'left' else bk, studs=True); boards(t, a, b_, 3.82, 6.85, g, sv if side == 'left' else bk, studs=True)
        for u in (1.0 - .2, 4.0): 
            if side == 'left': box('wood', u - .025, u + .025, zs, 3.62, .012, .055, nl, .006, T=t); box('wood', u - .025, u + .025, 3.82, 6.85, .012, .055, nl, .006, T=t)
        for i, o in enumerate(h1 + h2): window(t, *o, n=0, sash=2 if o[1] - o[0] > 1 else 1, tint=nl, mat='wood', fr=.055, hood=i % 2 == 0, midrail=True)
        a, b_, c, d = h1[0]                                                                       # the front room's lattice
        for i in range(17): u = a + (b_ - a) * (i + .5) / 17; box('wood', u - .015, u + .015, c - .06, d + .06, .10, .135, nd, .005, T=t)
        for z in (c, (c + d) / 2, d): box('wood', a - .06, b_ + .06, z - .018, z + .018, .075, .10, nd, .005, T=t)
        for u in (a - .04, b_ + .01): box('wood', u, u + .03, c - .06, d + .06, 0, .135, nd, .005, T=t)
        # a skirt roof over the ground floor's windows
        if side == 'left': obox('wood', t, ((a + b_) / 2, d + .17, .17), (b_ - a + .4, .025, .34), nd, .006, .2, Matrix.Rotation(.3, 4, 'X')); [box('wood', u - .02, u + .02, d + .02, d + .15, 0, .26, nl, .005, T=t) for u in (a - .1, b_ + .1)]; continue
        for i in range(4): obox('wood', t, (D / 2, 3.18 - .055 * i + .06, .10 + .15 * i), (D - .5, .02, .19), nd, .005, .2, Matrix.Rotation(.36, 4, 'X'))
        for i in range(9): u = .35 + (D - .7) * i / 8; obox('wood', t, (u, 3.10, .32), (.045, .05, .66), nl, .006, R=Matrix.Rotation(.36, 4, 'X'))
        box('wood', .25, D - .25, 2.955, 3.01, .60, .65, nl, .007, T=t)
    for t, hs in ((T['left'], hl1[1:] + hl2), (T['right'], hr1 + hr2), (T['back'], hb1[:1] + hb2)):
        for i, (a, b_, c, d) in enumerate(hs):
            w = (b_ - a) * .24; q = [lin('#c9a48c'), lin('#a0706c'), lin('#8a9aa0')][i % 3]; folds(t, a, a + w, c + .04, d - .02, -.19, q, 6, .032, rows=12); folds(t, b_ - w, b_, c + .04, d - .02, -.19, q, 6, .032, rows=12); cyl('metal', t @ Vector((a - .05, d - .01, -.19)), t @ Vector((b_ + .05, d - .01, -.19)), .01, C['brass'], 8)
    TL, TR, TB = T['left'], T['right'], T['back']
    pipe(TL, [(5.75, .2, .10), (5.75, 6.2, .10), (5.75, 6.62, .55)], .04, ps); pipe(TR, [(.35, .2, .10), (.35, 6.2, .10), (.35, 6.62, .55)], .04, ps)
    meterbox(TL, 3.4, 1.5); pipe(TL, [(3.57, 2.0, .06), (3.57, 2.9, .06)], .02); ventcap(TL, 3.6, 5.9, tint=C['steel'])
    
    for i, (u, r, h) in enumerate(((.55, .15, .24), (.95, .12, .2), (1.4, .17, .28), (2.0, .13, .22), (2.45, .15, .25))):   # pots along the plaza's side
        p = TL @ Vector((u, PAVE, .32)); pot(p.x, p.y, p.z, r, h, [C['terra'], C['teald'], C['stone']][i % 3])
        crown((p.x, p.y, p.z + h + .16), .2 + .05 * (i % 2), 220, [C['green'], C['greend'], lin('#6a7a40')] if i % 2 else [C['green'], lin('#b0506a'), C['greend']], .075, flat=.95)
    bicycle(tuple(TR @ Vector((3.5, PAVE, .45))), math.radians(90), lin('#8a3a3c'))
    acunit(TR, 1.4, .24); acunit(TR, 2.35, .24); ventcap(TR, 3.6, 5.9, tint=C['steel'])
    for q, t in ((3.75, TL), (3.0, TR)): lamp('side%d' % (q * 100), t @ Vector((q, 3.3, .32)), 60, '#ffb070', .06); wall_light(t, q, 3.27)
   
    lamp('rail_light', TL @ Vector((.85, 2.75, .32)), 130, '#ffc8a8', .06); wall_light(TL, .85, 2.72)
    # the back
    pw = .3; g = [(a - .04, b_ + .04, c - .04, d + .04) for a, b_, c, d in hb1 + hb2]
    cl = lambda v: (RXC - RX0 - max(0, (APZ - RT - .1 - v) / math.tan(SL)), RXC - RX0 + max(0, (APZ - RT - .1 - v) / math.tan(SL)))
    boards(TB, pw, WI - pw, zs, 3.62, g, bk, studs=True); boards(TB, pw, WI - pw, 3.82, APZ - RT - .12, g, bk, clip=cl, studs=True)
    q0, q1 = cl(7.72); box('wood', q0 + .1, q1 - .1, 7.60, 7.82, -.02, .085, nd, .012, T=TB); box('wood', q0 + .02, q1 - .02, 7.82, 7.87, -.02, .12, nl, .008, T=TB)
    window(TB, *hb1[0], n=0, tint=nl, mat='wood', fr=.07, sill=False, midrail=True, hood=True); window(TB, *hb2[0], n=0, tint=nl, mat='wood', fr=.055, hood=True, midrail=True); window(TB, *hb2[1], n=0, tint=nl, mat='wood', fr=.055, hood=True)
    door_plain(TB, *hb1[1], tint=C['navy'])
    for i in range(5): box('wood', .55, 3.45, .40, .435, .06 + .17 * i, .22 + .17 * i, C['oakd'], .006, .2, T=TB)        # the engawa, its posts, the shoe stone
    for u in (.62, 2.0, 3.3): box('wood', u, u + .09, PAVE, .40, .78, .87, nd, .008, T=TB)
    box('stone', 1.5, 2.4, PAVE - .03, .27, 1.0, 1.45, C['stone'], .04, T=TB)
    for u in (3.62, 3.95):                                                                                       # two gas bottles, chained
        o = TB @ Vector((u, PAVE, .24)); lathe('metal', Matrix.Translation(o), [(.13, 0), (.145, .03), (.145, .95), (.11, 1.05), (.04, 1.08), (.04, 1.12)], C['galv'], 20); lathe('metal', Matrix.Translation(o + Vector((0, 0, 1.08))), [(.07, 0), (.07, .13), (.066, .13), (.066, 0)], C['steel'], 16, caps=False)
    tube('metal', [TB @ Vector((3.62, 1.3, .24)), TB @ Vector((3.75, 1.5, .1)), TB @ Vector((3.75, 1.95, .06))], .008, C['rust'], 6); box('metal', 3.65, 3.85, 1.95, 2.2, 0, .13, lin('#8a8c98'), .015, T=TB)
    box('metal', 3.4, 4.12, .85, .87, .02, .05, C['steel'], .003, T=TB)
    for t, u in ((TB, 3.45),):
        pipe(t, [(3.88, 3.55, .06), (3.88, 5.2, .06), (3.55, 5.2, .06), (3.55, 6.9, .06)], .016, C['galv']); box('metal', 3.72, 4.04, 4.35, 4.75, .0, .13, C['alu'], .01, T=t); cyl('metal', t @ Vector((3.3, 5.75, .04)), t @ Vector((3.3, 5.95, .28)), .014, C['steel'], 8)
        A_, _ = axis(t @ Vector((3.3, 5.95, .28)), t @ Vector((3.05, 6.1, .60))); lathe('enamel', A_, [(.001, 0), (.12, .015), (.21, .06), (.215, .062), (.12, .022), (.001, .008)], C['white'], 24, caps=False); cyl('metal', A_ @ Vector((.2, 0, .05)), A_ @ Vector((0, 0, .24)), .007, C['steel'], 6); cyl('plastic', A_ @ Vector((0, 0, .21)), A_ @ Vector((0, 0, .27)), .024, C['white'], 10)
    for i in range(4): obox('wood', TB, (4.75, 2.98 - .05 * i, .12 + .13 * i), (1.5, .02, .17), nd, .005, .2, Matrix.Rotation(.36, 4, 'X'))
    for u in (4.12, 5.34): box('wood', u, u + .05, 2.72, 3.02, .0, .06, nl, .006, T=TB); obox('wood', TB, (u + .025, 2.80, .25), (.04, .04, .55), nl, .005, R=Matrix.Rotation(.5, 4, 'X'))
    ventcap(TB, 5.75, 3.2, .10); lathe('metal', Matrix.Translation(TB @ Vector((5.75, PAVE, .4))), [(.17, 0), (.2, .02), (.21, .5), (.225, .52), (.20, .53)], C['shut'], 22)
    lamp('back2', TB @ Vector((5.62, 2.15, .30)), 60, '#ffb070', .06); wall_light(TB, 5.62, 2.12)
    cyl('wood', TB @ Vector((2.6, 6.75, .62)), TB @ Vector((5.6, 6.75, .62)), .017, lin('#8c9a58'), 10)                    # a bamboo pole, a futon airing
    for u in (2.7, 5.5): box('metal', u - .012, u + .012, 6.72, 6.76, 0, .66, C['steel'], .004, T=TB)
    folds(TB, 2.95, 3.75, 5.75, 6.775, .64, lin('#9a8fb8'), 3, .065, rows=16); folds(TB, 4.4, 4.75, 6.15, 6.775, .64, lin('#d0a890'), 2, .05, rows=14); [box('wood', u - .009, u + .009, 6.73, 6.81, .625, .66, C['oak'], .003, T=TB) for u in (3.0, 3.35, 3.7, 4.45, 4.7)]


def dark_roof():
    group('dark_roof')
    al = SL; c, s = math.cos(al), math.sin(al); y0, y1 = YG, YB + OVB
    ex = X(749.5, YG); run = (RXC - ex) / c                                  # slope length from the eave's tip to the ridge
    nv, nd, nl = C['navy'], C['navyd'], C['navyl']
    for sd in (-1, 1):
        ox = RXC + sd * (RXC - ex); oz = APZ - (RXC - ex) * math.tan(al)
        T = frame((ox, y1 if sd < 0 else y0, oz), (0, sd, 0) if sd > 0 else (0, -1, 0), (-sd * c, 0, s))
        L = y1 - y0
        # deck, rafters, fascia
        box('wood', .05, L - .05, .02, run - .02, -RT - .03, -RT, nd, .004, T=T)
        k = 17
        for i in range(k): u = .28 + (L - .56 - .07) * i / (k - 1); box('wood', u, u + .07, .05, run - .1, -RT - .12, -RT - .03, nd, .006, T=T)
        box('wood', .06, L - .06, .0, .035, -RT - .13, -RT + .04, nl, .007, T=T)
        # the tiles: courses from the eave up, each a curved piece laid on the one below
        tw, tl = .315, .285; nu = round((L - .10) / tw); tw = (L - .10) / nu; nc = round((run - .12) / tl); tl = (run - .12) / nc
        prof = [(.00, .020), (.08, .000), (.24, -.018), (.42, -.020), (.55, -.006), (.64, .032), (.73, .070), (.83, .086), (.93, .068), (1.0, .032), (1.04, .008)]
        for j in range(nc):
            for i in range(nu):
                u, v = .05 + i * tw, j * tl; q = rng.uniform(-.004, .004) + (.018 if rng.random() < .01 else 0); r = rng.uniform(-.004, .004); ts = C['tile'] if noise.noise(Vector((u * .9, v * .9, sd))) < .34 - .16 * (v < 1.2) or rng.random() < .5 else tuple(x * y_ for x, y_ in zip(C['tile'], (.74, .82, .64)))
                V = []; 
                for t, h in prof:
                    uu = u + t * tw
                    V += [(uu + r, v - .03, -.052 + h + q), (uu + r, v - .03, -.026 + h + q), (uu, v + tl + .03, -.060 + h + q)]
                fs, uv, ed = [], [], []
                for a in range(len(prof) - 1):
                    b_ = 3 * a; fs += [(b_ + 1, b_ + 4, b_ + 5, b_ + 2), (b_, b_ + 3, b_ + 4, b_ + 1)]; ed += [0, 1]
                    uv += [[(v, u + prof[a][0] * tw), (v, u + prof[a + 1][0] * tw), (v + tl, u + prof[a + 1][0] * tw), (v + tl, u + prof[a][0] * tw)], [(v, u), (v, u + .03), (v + .02, u + .03), (v + .02, u)]]
                M = np.array(T); emit('tile', np.array(V) @ M[:3, :3].T + M[:3, 3], fs, uv, ts, ed, [True] * len(fs), .20)
            if j == 0:                                                      # round ends along the eave
                for i in range(nu): p = T @ Vector((.05 + (i + .83) * tw, -.040, -.004)); d = T.to_3x3() @ Vector((0, 1, 0)); cyl('tile', p, p + d * .035, .062, C['tile'], 16, .008); cyl('tile', p - d * .006, p + d * .004, .036, C['tiled'], 12, .003)
        # the verges: heavy edge tiles over a wide barge board, on both gables
        for g, e in ((0, y0), (1, y1)):
            uu = (L - .02 if (sd < 0) == (g == 0) else .02); io = 1 if uu < L / 2 else -1
            m = 17
            for i in range(m):
                a, b_ = run * i / m, run * (i + 1) / m
                box('tile', uu - .02 * io, uu + .24 * io, a - .01, b_ + .012, -.02 + .004 * (i % 2), .055, C['tile'], .018, .12, T=T); box('tile', uu - .035 * io, uu + .01 * io, a + .004, b_ - .002, -.20, .045, C['tile'], .012, .12, T=T)
            for w, v0, v1, d, t in ((.075, -.52, -.20, .0, nl), (.05, -.70, -.50, .055, nd)):       # (square to the slope)
                box('wood', uu + d * io, uu + (d + w) * io, -.02 + (.10 if v0 < -.6 else 0), run - .02 + (.3 if v0 < -.6 else .15) * 0, v0, v1, t, .012, T=T)
            box('wood', uu - .008 * io, uu + .07 * io, .0, run, -.235, -.195, nl, .008, T=T)
            for v in np.arange(.5, run - .2, .8): p = T @ Vector((uu, v, -.36)); d = Vector((0, -1 if g == 0 else 1, 0)); cyl('metal', p - d * .01, p + d * .012, .022, C['ink'], 10)
        # purlins out to the barge boards
        for v in (.55, run * .5): 
            for g in (0, 1): e0, e1 = ((L - .62, L - .06) if (sd < 0) == (g == 0) else (.06, .62)); box('wood', e0, e1, v, v + .15, -RT - .30, -RT - .12, nd, .008, T=T)
        # gutter on its hooks, along the eave
        gz = oz - .19; gx = ox + sd * .035; Q = []
        for a in np.linspace(math.pi, 2 * math.pi, 8): Q.append([(gx + .062 * math.cos(a), y, gz + .062 * math.sin(a)) for y in (y0 + .08, y1 - .08)])
        sheet('metal', Q, C['post']); Q = [[(p[0] + (.006 * (1 if k > 3 else -1)), p[1], p[2] - .006) for p in r] for k, r in enumerate(Q)]; sheet('metal', Q, C['post'])
        for y in np.arange(y0 + .3, y1, .85): tube('metal', [(gx - sd * .07, y, gz + .10), (gx - sd * .066, y, gz)] + [(gx + .07 * math.cos(a), y, gz + .07 * math.sin(a)) for a in (np.linspace(math.pi, 2 * math.pi, 7) if sd > 0 else np.linspace(2 * math.pi, math.pi, 7))], .005, C['ink'], 5)
        cyl('metal', (gx, YB - .45 if sd < 0 else YF + .35, gz - .06), (gx - sd * .32, YB - .45 if sd < 0 else YF + .35, gz - .4), .035, C['post'], 10)
    # the ridge: courses of flat tiles, round caps, the two end tiles
    z = APZ - .02
    for i, (w, h) in enumerate(((.42, .05), (.36, .05), (.30, .05), (.25, .045))):
        k = 24
        for j in range(k): a, b_ = y0 + .02 + (y1 - y0 - .04) * j / k, y0 + .02 + (y1 - y0 - .04) * (j + 1) / k; box('tile', RXC - w / 2, RXC + w / 2, a + .001, b_ - .001, z, z + h - .006, C['tile'], .010, .24)
        z += h
    k = 25
    for j in range(k):
        a, b_ = y0 + (y1 - y0) * j / k, y0 + (y1 - y0) * (j + 1) / k; M, _ = axis((RXC, a, z - .02), (RXC, b_, z - .02)); lathe('tile', M, [(.10, 0), (.115, .004), (.115, .04), (.10, .046), (.10, b_ - a)], C['tile'], 16, .2)
    for y, d in ((y0, -1), (y1, 1)):
        Tg = frame((RXC, y, APZ), (1, 0, 0) if d < 0 else (-1, 0, 0), (0, 0, 1))
        h = Z(436.6, YG) - APZ
        cr = [(-.42, -.24), (-.33, -.28), (-.2, -.14), (0, -.06), (.2, -.14), (.33, -.28), (.42, -.24), (.40, -.10), (.29, .02), (.225, .16), (.215, h - .12), (.16, h - .05), (.06, h), (-.06, h), (-.16, h - .05), (-.215, h - .12), (-.225, .16), (-.29, .02), (-.40, -.10)]
        prism('tile', Tg, cr, -.10, .05, C['tile'], .02); prism('tile', Tg, [(a * .68, .04 + b_ * .68) for a, b_ in cr], .045, .075, C['tiled'], .012)
        p = Tg @ Vector((0, .20, .07)); q = Tg @ Vector((0, .20, .10)); cyl('tile', p, q, .085, C['tile'], 20, .012); cyl('tile', q, Tg @ Vector((0, .20, .115)), .04, C['tiled'], 14)
        # the pendant under the barge boards' meeting
        prism('wood', Tg, [(-.10, -.95), (0, -1.12), (.10, -.95), (.20, -.72), (.16, -.42), (-.16, -.42), (-.20, -.72)], .0, .06, C['navyl'], .012); cyl('metal', Tg @ Vector((0, -.70, .055)), Tg @ Vector((0, -.70, .075)), .045, C['brass'], 6)


def tatami(x0, x1, y0, y1, z):
    w, h = (x1 - x0) / 3, (y1 - y0) / 2
    for i in range(3):
        for j in range(2):
            a, b_, c, d = x0 + w * i, x0 + w * (i + 1), y0 + h * j, y0 + h * (j + 1); box('weave', a + .002, b_ - .002, c + .002, d - .002, z, z + .04, C['tatami'], .004, .12)
            for q in (a + .002, b_ - .037): box('cloth', q, q + .035, c + .002, d - .002, z + .03, z + .0425, C['greend'], .001)


def dark_rooms():
    group('dark_rooms')
    x0, x1, y0, y1 = RX0 + .13, RX1 - .13, YF + .13, YB - .13; B = box; ys = 49.6; xp = X(805) + .02; f1 = .49; pl = C['rose']
    B('wood', x0, x1, y0, y1, f1 - .1, f1, C['floor'], .004); [B('wood', x0, x1, y0 + .3 * i, min(y1, y0 + .3 * i + .298), 3.5, 3.56, C['oak'], .004, .2) for i in range(20)]
    B('wood', x0, x1, y0, y1, F2 - .06, F2, C['floor'], .004); [B('wood', x0, x1, y0 + .3 * i, min(y1, y0 + .3 * i + .298), C2, C2 + .04, C['oak'], .004, .2) for i in range(20)]
    B('plaster', x0, x1, ys, ys + .08, f1, 3.5, pl, .003); B('plaster', xp, xp + .08, y0, ys, f1, 3.5, pl, .003); B('plaster', x0, x1, ys, ys + .08, F2, C2, pl, .003)
    # the front room: tatami, a low table, cushions, a paper lamp, a chest, a scroll
    tatami(x0, xp, y0, ys, f1); z = f1 + .04
    cx, cy = (x0 + xp) / 2, 48.2
    B('wood', cx - .5, cx + .5, cy - .38, cy + .38, z + .30, z + .34, C['oak'], .012)
    for a in (-.42, .36):
        for b_ in (-.3, .24): B('wood', cx + a, cx + a + .06, cy + b_, cy + b_ + .06, z, z + .3, C['oakd'], .006)
    for a, b_, t in ((-.0, -.68, C['red']), (0, .68, C['teal']), ): B('cloth', cx + a - .26, cx + a + .26, cy + b_ - .24, cy + b_ + .24, z, z + .08, t, .035)
    lathe('ceramic', Matrix.Translation((cx - .1, cy, z + .34)), [(.04, 0), (.08, .03), (.085, .08), (.03, .12), (.012, .14), (.001, .145)], C['teald'], 16); [lathe('ceramic', Matrix.Translation((cx + .15, cy + q, z + .34)), [(.022, 0), (.033, .01), (.036, .07), (.03, .07), (.028, .012)], lin('#b7a78e'), 12) for q in (-.12, .12)]
    B('wood', x0 + .05, x0 + 1.0, ys - .45, ys - .02, z, z + .85, C['oakd'], .012)
    for i in range(3): B('wood', x0 + .08, x0 + .97, ys - .47, ys - .44, z + .05 + .265 * i, z + .29 + .265 * i, C['oak'], .008); [cyl('metal', (x0 + q, ys - .47, z + .17 + .265 * i), (x0 + q, ys - .49, z + .17 + .265 * i), .02, C['ink'], 10) for q in (.3, .75)]
    lathe('ceramic', Matrix.Translation((x0 + .3, ys - .24, z + .85)), [(.05, 0), (.10, .08), (.09, .18), (.035, .25), (.05, .29), (.04, .29)], lin('#6a86a8'), 18)
    B('paper', x0 + 1.12, x0 + 1.42, ys - .012, ys, z + 1.0, z + 2.1, C['paper'], .002); B('cloth', x0 + 1.09, x0 + 1.45, ys - .008, ys, z + .92, z + 2.18, lin('#5a4a6a'), .002); tube('paint', [(x0 + 1.2, ys - .015, z + 1.9), (x0 + 1.3, ys - .015, z + 1.7), (x0 + 1.22, ys - .015, z + 1.5), (x0 + 1.32, ys - .015, z + 1.25)], .008, C['ink'], 5)
    lathe('shade', Matrix.Translation((cx, cy, 2.86)), globe(.19, .34), lin('#ffb08c'), 28, 0); cyl('plastic', (cx, cy, 3.15), (cx, cy, 3.5), .005, C['ink'], 6)
    lamp('front_room', (cx, cy, 2.62), 200, '#ff8478', .2)
    TW_ = frame((xp, ys, 0), (0, -1, 0), (0, 0, 1))                                                # the wall it shares with the hall: posts, a beam, a scroll, fans, a cabinet with its radio lamp
    for u_ in (.0, 1.42, 2.84): B('wood', u_, u_ + .10, z, 3.5, 0, .028, C['oakd'], .005, T=TW_)
    B('wood', 0, 2.94, 2.55, 2.64, 0, .034, C['oakd'], .005, T=TW_); B('wood', 0, 2.94, z, z + .08, 0, .022, C['oakd'], .004, T=TW_)
    B('cloth', .50, .94, 1.15, 2.45, .002, .008, lin('#6a7a5c'), .001, T=TW_); B('paper', .55, .89, 1.35, 2.28, .008, .011, C['paper'], .001, T=TW_); [cyl('wood', TW_ @ Vector((.47, q, .016)), TW_ @ Vector((.97, q, .016)), .013, C['oakd'], 10) for q in (1.15, 2.46)]; [tube('paint', [TW_ @ Vector((.60 + a_, 1.5 + b_, .0125)) for a_, b_ in l_], .007, C['ink'], 5) for l_ in (((0, 0), (.05, .22), (.02, .45), (.08, .66)), ((.05, .22), (.14, .32), (.2, .30)), ((.02, .45), (.12, .55), (.22, .50)), ((.16, .05), (.24, .02)))]; crown(TW_ @ Vector((.74, 2.05, .02)), .09, 40, [lin('#d87a88')], .03, flat=.9) if False else None
    B('wood', 1.62, 2.72, z, z + .72, .03, .42, C['oakd'], .012, T=TW_); [B('wood', 1.65 + .53 * i, 2.16 + .53 * i, z + .05, z + .67, .41, .43, C['oak'], .008, T=TW_) for i in range(2)]; [cyl('metal', TW_ @ Vector((q, z + .38, .43)), TW_ @ Vector((q, z + .38, .455)), .014, C['brass'], 10) for q in (2.10, 2.24)]
    for i, (u_, h_, r_, t_) in enumerate(((1.78, .24, .055, '#6a86a8'), (1.98, .14, .07, '#b8785a'), (2.5, .19, .05, '#4c6a5c'))): lathe('ceramic', Matrix.Translation(TW_ @ Vector((u_, z + .72, .22))), [(r_ * .6, 0), (r_, h_ * .35), (r_ * .8, h_ * .75), (r_ * .45, h_), (r_ * .35, h_ * .98)], lin(t_), 18)
    bars(TW_, 1.80, 2.30, 1.75, 2.15, 0, .022, .022, C['oak'], 'wood', .004); B('paper', 1.82, 2.28, 1.77, 2.13, .002, .010, lin('#d8b49a'), .001, T=TW_); prism('paint', TW_, [(1.86, 1.81), (2.24, 1.81), (2.24, 1.90), (2.12, 2.02), (2.02, 1.92), (1.94, 1.97), (1.86, 1.90)], .010, .0125, lin('#56688c'), .0005)
    sx0_, sx1_ = X(776.5), X(801); B('wood', sx0_ - .05, sx1_ + .05, y0 + .01, y0 + .30, 1.88, 1.92, C['oak'], .006); [B('wood', q, q + .03, y0 + .01, y0 + .26, 1.72, 1.88, C['oakd'], .005) for q in (sx0_ + .1, sx1_ - .13)]      # a shelf under the sill: bottles, pots, plants
    pot(sx0_ + .16, y0 + .16, 1.92, .085, .14, C['terra']); crown((sx0_ + .16, y0 + .16, 2.26), .15, 210, [C['green'], lin('#6d7c3c'), C['greend']], .055, flat=1.15); _st = Vector((sx0_ + .16, y0 + .16, 2.04))
    for i in range(7): a_ = i * .9; e_ = _st + Vector((.10 * math.cos(a_), .07 * math.sin(a_), .16 + .045 * i)); tube('bark', [_st, _st.lerp(e_, .6) + Vector((0, 0, .03)), e_], [.006, .004, .003], C['green'], 5)
    for i, (dx_, r_, h_, t_) in enumerate(((.40, .036, .30, '#3c5a34'), (.49, .034, .25, '#7a4a28'), (.575, .030, .33, '#2f4a5c'), (.66, .038, .22, '#8c3a34'))): lathe('bottle', Matrix.Translation((sx0_ + dx_, y0 + .15 + .03 * (i % 2), 1.92)), [(r_ * .9, 0), (r_, .01), (r_, h_ * .6), (r_ * .36, h_ * .78), (r_ * .36, h_), (r_ * .42, h_)], lin(t_), 16); B('paper', sx0_ + dx_ - r_ * .7, sx0_ + dx_ + r_ * .7, y0 + .15 + .03 * (i % 2) - r_ - .002, y0 + .15 + .03 * (i % 2) - r_ * .7, 1.92 + h_ * .18, 1.92 + h_ * .42, C['paper'], .002)
    lathe('ceramic', Matrix.Translation((sx0_ + .84, y0 + .15, 1.92)), [(.05, 0), (.085, .04), (.088, .085), (.05, .12), (.02, .125), (.015, .145), (.001, .15)], C['teald'], 20); tube('ceramic', [(sx0_ + .76, y0 + .15, 1.97), (sx0_ + .70, y0 + .15, 2.0), (sx0_ + .68, y0 + .15, 2.03)], [.014, .010, .008], C['teald'], 8); tube('ceramic', [(sx0_ + .84 + .07 * math.cos(a_), y0 + .15, 2.03 + .07 * math.sin(a_)) for a_ in np.linspace(.3, 2.84, 9)], .005, C['oakd'], 6)
    pot(sx0_ + 1.03, y0 + .16, 1.92, .06, .09, C['stone']); [leaf('leaf', (sx0_ + 1.03 + rng.uniform(-.02, .02), y0 + .16, 2.0), rnddir(.3), .12, C['greend'], rnddir()) for _ in range(20)]
    B('wood', x0, xp, ys - .03, ys, 2.92, 3.02, C['oakd'], .006); B('wood', xp - 1.0, xp - .1, ys - .24, ys - .01, 2.08, 2.12, C['oak'], .006); [B('metal', q, q + .02, ys - .2, ys, 1.98, 2.08, C['ink'], .003) for q in (xp - .9, xp - .2)]
    B('wood', xp - .92, xp - .56, ys - .21, ys - .05, 2.12, 2.35, C['oak'], .02); B('cloth', xp - .90, xp - .73, ys - .215, ys - .205, 2.15, 2.32, C['brass'], .004); [cyl('metal', (xp - .65, ys - .21, z_), (xp - .65, ys - .23, z_), .024, C['brass'], 14) for z_ in (2.19, 2.28)]
    books(xp - .50, xp - .14, ys - .21, 2.12, (.16, .24), [C['red'], C['teal'], C['shut'], C['brass'], C['paper']]); A_ = frame((x0 + 2.0 - .28, ys - .005, 2.68), (1, 0, 0), (0, 0, 1)); lathe('wood', A_, [(.15, 0), (.15, .03), (.13, .035), (.13, .012)], C['oakd'], 28, caps=False); lathe('paper', A_, [(.13, .012), (.001, .013)], C['paper'], 28, caps=False); [B('metal', -.006, .006, 0, l_, .014, .017, C['ink'], .001, T=A_ @ Matrix.Rotation(a_, 4, 'Z')) for l_, a_ in ((.07, -.9), (.10, 1.2))]
    # the entrance hall: a step up, shoes, an umbrella stand, a runner
    B('stone', xp + .08, x1, y0, y0 + 1.1, f1 - .02, f1 + .005, C['stone'], .004); B('wood', xp + .08, x1, y0 + 1.1, ys, f1, f1 + .2, C['floor'], .012)
    cyl('wood', (5.95, y0 + 1.33, 3.21), (7.95, y0 + 1.33, 3.21), .016, C['oak'], 10); folds(frame((6.0, y0 + 1.33, 0), (1, 0, 0), (0, 0, 1)), 0, 1.9, 2.72, 3.2, 0, lin('#c87078'), 9, .035, 'sheer', rows=12)
    B('wood', x1 - .42, x1 - .02, y0 + .15, y0 + 1.05, f1, f1 + 1.0, C['oakd'], .012); [B('wood', x1 - .44, x1 - .41, y0 + .19 + .42 * i, y0 + .58 + .42 * i, f1 + .05, f1 + .95, C['oak'], .008) for i in range(2)]
    for i in range(3): [B('leather', 6.9 + .32 * i + q, 6.9 + .32 * i + q + .09, y0 + .72, y0 + .98, f1 + .005, f1 + .07, [C['ink'], C['red'], C['oak']][i], .025) for q in (0, .12)]
    lathe('ceramic', Matrix.Translation((xp + .3, y0 + .8, f1)), [(.10, 0), (.12, .02), (.11, .45), (.12, .47), (.10, .47)], C['teald'], 18); [cyl('cloth', (xp + .3 + a, y0 + .8, f1 + .1), (xp + .3 + a * 2.2, y0 + .82, f1 + .85), .022, t, 8) for a, t in ((-.04, C['red']), (.04, C['shut']))]
    B('cloth', 6.3, 7.1, y0 + 1.5, ys - .3, f1 + .2, f1 + .212, C['red'], .003); lamp('entrance', (7.9, 48.5, 2.80), 215, '#ff8a7c', .15); lamp('behind_paper', (7.3, ys - .28, 2.35), 210, '#ff8c84', .12)
    lathe('shade', Matrix.Translation((7.9, 48.5, 2.92)), globe(.15, .28), lin('#ffb090'), 24, 0)
    B('wood', 6.60, 7.24, ys - .36, ys - .04, f1 + .2, f1 + .88, C['oakd'], .01); B('wood', 6.56, 7.28, ys - .40, ys - .02, f1 + .88, f1 + .92, C['oak'], .008); [B('wood', 6.62 + .31 * i, 6.91 + .31 * i, ys - .38, ys - .35, f1 + .24, f1 + .85, C['oak'], .008) for i in range(2)]
    lathe('ceramic', Matrix.Translation((6.88, ys - .2, f1 + .92)), [(.05, 0), (.09, .07), (.08, .16), (.035, .22), (.045, .25), (.035, .25)], C['teal'], 18); crown((6.88, ys - .2, f1 + 1.32), .15, 70, [lin('#e08090'), lin('#f0b0a8'), C['green']], .07, flat=1.1)
    B('wood', 6.66, 7.10, ys - .02, ys, 2.1, 2.6, C['oakd'], .005); B('paper', 6.70, 7.06, ys - .026, ys - .018, 2.14, 2.56, C['paper'], .001);
    TH = frame((6.05, y0 + 2.45, 0), (1, 0, 0), (0, 0, 1))
    for i in range(3):
        a, b_ = .85 * i, .85 * (i + 1); bars(TH, a, b_, f1 + .2, 2.75, .0, .035, .045, C['oakd'], 'wood', .005); B('wood', a + .04, b_ - .04, f1 + .24, f1 + 1.0, .008, .024, C['oakd'], .004, .2, T=TH); B('wood', a + .04, b_ - .04, f1 + 1.0, f1 + 1.05, .0, .034, C['oakd'], .004, T=TH)
        B('washi', a + .04, b_ - .04, f1 + 1.05, 2.71, .010, .012, lin('#f0d8c8'), .0003, 0, T=TH); [B('wood', a + .045, b_ - .045, z_ - .006, z_ + .006, .012, .026, C['oakd'], .002, T=TH) for z_ in np.linspace(f1 + 1.05, 2.71, 7)[1:-1]]; [B('wood', u_ - .006, u_ + .006, f1 + 1.05, 2.71, .012, .026, C['oakd'], .002, T=TH) for u_ in np.linspace(a + .045, b_ - .045, 4)[1:-1]]
    B('wood', 6.05, 8.6, y0 + 2.41, y0 + 2.47, 2.75, 2.85, C['oakd'], .008); B('plaster', 6.05, 8.6, y0 + 2.43, y0 + 2.47, 2.85, 3.5, pl, .003, 0)
    B('wood', 6.12, 7.06, 47.36, 47.40, f1 + .03, 1.47, lin('#1a161c'), .006); [B('wood', q, q + .05, 47.30, 47.46, f1, 1.52, lin('#14121a'), .006) for q in (6.08, 7.05)]; B('wood', 6.06, 7.12, 47.35, 47.41, 1.47, 1.52, lin('#14121a'), .008)      # (it hides the lit hall under the horizon: the cat sits before it, y 46.70 to 47.25)
    TX = frame((xp + .08, y0 + .1, 0), (0, 1, 0), (0, 0, 1)); B('wood', .15, 1.15, 2.30, 2.38, 0, .03, C['oakd'], .006, T=TX)                       # coats on the hall's left wall
    for i, (t_, l_) in enumerate(((lin('#4a5a7a'), 1.0), (lin('#a86a4a'), .85))): u_ = .38 + .42 * i; cyl('metal', TX @ Vector((u_, 2.34, .03)), TX @ Vector((u_, 2.37, .10)), .009, C['brass'], 8); folds(TX, u_ - .17, u_ + .17, 2.34 - l_, 2.35, .10, t_, 3, .04, rows=10); B('cloth', u_ - .12, u_ + .12, 2.24, 2.34, .06, .14, t_, .03, T=TX)
    lathe('ceramic', Matrix.Translation((x1 - .22, y0 + .42, f1 + 1.0)), [(.05, 0), (.09, .08), (.08, .18), (.035, .25), (.05, .29), (.04, .29)], lin('#6a86a8'), 20)
    for i in range(6): e_ = Vector((x1 - .22 + rng.uniform(-.16, .12), y0 + .42 + rng.uniform(-.12, .12), f1 + 1.55 + rng.uniform(0, .22))); tube('bark', [(x1 - .22, y0 + .42, f1 + 1.25), e_], [.006, .003], C['oakd'], 5); crown(e_, .055, 26, [lin('#e890a0'), lin('#f4c0c0')], .03, flat=1)
    fx0, fx1 = X(874), X(890.5); B('wood', fx0, fx1, y0 + .01, y0 + .27, 1.70, 1.74, C['oak'], .006)                                                  # the small barred window's shelf: a beckoning cat, a bowl of keys, a lamp
    c_ = Vector(((fx0 + fx1) / 2 - .06, y0 + .14, 1.74)); M_ = Matrix.Translation(c_); w_ = lin('#e8dcd0')
    lathe('ceramic', M_, [(.05, 0), (.07, .02), (.072, .07), (.05, .125), (.04, .135)], w_, 20); lathe('ceramic', M_ @ Matrix.Translation((0, 0, .125)), [(.02, 0), (.052, .025), (.055, .055), (.035, .09), (.001, .10)], w_, 20)
    for sg in (-1, 1): prism('ceramic', frame(c_ + Vector((sg * .032, -.005, .205)), (1, 0, 0), (0, 0, 1)), [(-.018, 0), (.018, 0), (sg * .006, .035)], 0, .012, w_, .003)
    tube('ceramic', [c_ + Vector((.05, -.02, .08)), c_ + Vector((.075, -.03, .15)), c_ + Vector((.07, -.04, .215))], [.018, .017, .02], w_, 10); lathe('cloth', M_ @ Matrix.Translation((0, 0, .118)), [(.048, 0), (.052, .008), (.048, .016)], C['red'], 20, caps=False); cyl('metal', c_ + Vector((0, -.05, .112)), c_ + Vector((0, -.062, .112)), .013, C['brass'], 12)
    lathe('ceramic', Matrix.Translation((fx0 + .12, y0 + .14, 1.74)), [(.03, 0), (.065, .035), (.06, .036), (.03, .01)], C['teal'], 16); [B('metal', fx0 + .09 + .02 * i, fx0 + .13 + .02 * i, y0 + .12, y0 + .135, 1.765, 1.77, C['brass'], .001) for i in range(3)]
    lathe('ceramic', Matrix.Translation((fx1 - .13, y0 + .15, 1.74)), [(.045, 0), (.055, .02), (.02, .07), (.012, .12)], C['teald'], 16); lathe('shade', Matrix.Translation((fx1 - .13, y0 + .15, 1.86)), [(.085, 0), (.055, .11)], lin('#ffb880'), 20, 0, caps=False); lamp('shelf_lamp', (fx1 - .16, y0 + .32, 2.02), 9, '#ff9a68', .05)
    # the back: a kitchen and a table
    TK = frame((x1, ys + .08, f1), (-1, 0, 0), (0, 0, 1))
    for i in range(3): B('wood', .3 + .7 * i, .98 + .7 * i, .05, .85, .02, .56, C['oak'], .008, T=TK); B('metal', .55 + .7 * i, .75 + .7 * i, .74, .755, .56, .585, C['steel'], .003, T=TK); B('wood', .3 + .7 * i, .98 + .7 * i, 1.6, 2.25, .02, .33, C['oak'], .008, T=TK)
    B('metal', .28, 2.42, .85, .89, 0, .6, C['steel'], .006, T=TK); B('metal', 2.5, 3.12, 0, 1.7, .02, .62, lin('#b6c4c0'), .025, T=TK)
    for i in range(6): q = TK @ Vector((.5 + .3 * i, .89, .2)); cyl('ceramic', q, q + Vector((0, 0, rng.uniform(.12, .25))), rng.uniform(.04, .08), rng.choice([C['terra'], C['brass'], C['teal'], C['red']]), 14)
    skirt(x0, x1, ys + .08, y1, f1, gaps=(('y1', 4.4, 9.0),)); skirt(x0, x1, y0, ys, F2 + .04); skirt(x0, x1, ys + .08, y1, F2); kitchenware(TK, .32, 2.38, .89); fridge_notes(TK, 2.55, 1.25, .625); [cyl('metal', TK @ Vector((2.56, z_, .62)), TK @ Vector((2.56, z_ + .32, .62)), .012, C['steel'], 8) for z_ in (.55, 1.25)]; B('metal', 2.5, 3.12, 1.08, 1.09, .612, .626, C['steel'], .002, T=TK)
    for i in range(3): bars(frame((4.6 + .62 * i, ys + .08, 0), (-1, 0, 0), (0, 0, 1)), 0, .42, 1.75, 2.25, 0, .022, .022, C['oakd'], 'wood', .004); B('paper', 4.2 + .62 * i, 4.58 + .62 * i, ys + .08, ys + .088, 1.77, 2.23, [lin('#c98a6a'), lin('#6a8a92'), lin('#a8a070')][i], .001)
    cx, cy = 7.55, 51.55; tatami(6.3, 8.9, 50.95, 52.3, f1); B('wood', cx - .7, cx + .7, cy - .4, cy + .4, f1 + .68, f1 + .72, C['oak'], .012); [B('wood', cx + a, cx + a + .06, cy + b_, cy + b_ + .06, f1, f1 + .68, C['oakd'], .006) for a in (-.65, .59) for b_ in (-.34, .28)]
    for s in (-1, 1): B('wood', cx + s * .95 - .2, cx + s * .95 + .2, cy - .2, cy + .2, f1 + .40, f1 + .44, C['oakd'], .012); [B('wood', cx + s * .95 + a, cx + s * .95 + a + .04, cy + b_, cy + b_ + .04, f1, f1 + (.4 if a * s < 0 else .85), C['oakd'], .005) for a in (-.2, .16) for b_ in (-.2, .16)]; B('wood', cx + s * 1.13 - .015, cx + s * 1.13 + .015, cy - .2, cy + .2, f1 + .6, f1 + .85, C['oakd'], .008)
    lathe('shade', Matrix.Translation((cx, cy, 2.35)), [(.2, 0), (.12, .16), (.04, .2)], lin('#ffb880'), 24, 0, caps=False); cyl('plastic', (cx, cy, 2.55), (cx, cy, 3.5), .005, C['ink'], 6); lamp('kitchen2', (cx, cy, 2.28), 190, '#ffc89a', .15)
    lathe('ceramic', Matrix.Translation((cx, cy, f1 + .72)), [(.05, 0), (.06, .02), (.035, .14), (.045, .2), (.035, .2)], C['teal'], 16); crown((cx, cy, f1 + 1.06), .16, 90, [lin('#c86078'), C['green'], lin('#e09aa0')], .07, flat=1)
    # upstairs: the bedroom behind the curtains, a study corner behind
    tatami(x0, x1, y0, ys, F2); z = F2 + .04
    B('cloth', 4.0, 5.3, 47.2, 49.2, z, z + .12, C['paper'], .05); B('cloth', 3.96, 5.34, 47.1, 48.6, z + .10, z + .20, lin('#a8586a'), .05); B('cloth', 4.3, 5.0, 48.75, 49.1, z + .12, z + .24, C['white'], .05)
    B('wood', 7.2, 8.6, ys - .5, ys - .03, z, z + 1.7, C['oakd'], .012); [B('wood', 7.23 + .69 * i, 7.9 + .67 * i, ys - .52, ys - .49, z + .06, z + 1.64, C['oak'], .01) for i in range(2)]
    lathe('shade', Matrix.Translation((RXC - .5, 48.3, 6.60)), globe(.21, .32), tuple(q * .4 for q in lin('#ffac90')), 28, 0); cyl('plastic', (RXC - .5, 48.3, 6.90), (RXC - .5, 48.3, C2), .004, C['ink'], 6); lamp('bedroom', (RXC - .5, 48.3, 6.42), 20, '#ff9480', .22)
    group('paper_lamps')                                   # (two lanterns on stands under the window: their thin paper lets the lamp's light straight through)
    for lx_ in (6.02, 6.74): B('wood', lx_ - .17, lx_ + .17, 47.0 - .17, 47.0 + .17, z, z + 1.15, C['oakd'], .012); lathe('washi', Matrix.Translation((lx_, 47.0, z + 1.20)), [(.12 + .015 * math.sin(3 * t_), .55 * t_) for t_ in np.linspace(0, 1, 9)], lin('#f0d8c0'), 20, 0, caps=False); [lathe('wood', Matrix.Translation((lx_, 47.0, z + 1.15 + q)), [(.13, 0), (.14, .01), (.13, .03)], C['oakd'], 20) for q in (.03, .59)]; lamp('floor_paper%d' % (lx_ * 100), (lx_, 46.98, z + 1.50), 32, '#ff9a8c', .05)
    group('dark_rooms')
    TR_ = frame((x1, 47.0, 0), (0, 1, 0), (0, 0, 1)); TR_ = frame((x1, 49.0, 0), (0, -1, 0), (0, 0, 1)) @ Matrix.Diagonal((1, 1, 1, 1))                                       # by the balcony door: a chest, its lamp, a mirror, a print
    B('wood', x1 - .42, x1 - .01, 47.35, 48.55, z, z + .82, C['oakd'], .012); [[B('wood', x1 - .44, x1 - .41, 47.38 + .575 * j, 47.93 + .575 * j, z + .05 + .255 * i, z + .28 + .255 * i, C['oak'], .008), cyl('metal', (x1 - .44, 47.655 + .575 * j, z + .165 + .255 * i), (x1 - .465, 47.655 + .575 * j, z + .165 + .255 * i), .016, C['brass'], 10)] for i in range(3) for j in range(2)]
    lathe('ceramic', Matrix.Translation((x1 - .2, 48.3, z + .82)), [(.06, 0), (.08, .05), (.03, .16), (.015, .22)], C['teald'], 18); lathe('shade', Matrix.Translation((x1 - .2, 48.3, z + 1.03)), [(.13, 0), (.085, .17)], lin('#ffc090'), 22, 0, caps=False); lamp('chest_lamp', (x1 - .36, 48.3, z + 1.05), 16, '#ffb080', .06)
    B('wood', x1 - .03, x1, 47.45, 47.95, z + 1.15, z + 1.95, C['oak'], .01); B('mirror', x1 - .035, x1 - .029, 47.49, 47.91, z + 1.19, z + 1.91, (.8, .8, .85), .001, 0); B('wood', x1 - .025, x1, 48.15, 48.75, z + 1.45, z + 1.95, C['oakd'], .006); B('paper', x1 - .03, x1 - .024, 48.18, 48.72, z + 1.48, z + 1.92, C['paper'], .001); B('paint', x1 - .033, x1 - .029, 48.26, 48.64, z + 1.53, z + 1.87, lin('#4a6a86'), .0005); B('paint', x1 - .036, x1 - .032, 48.26, 48.64, z + 1.53, z + 1.66, lin('#c0564e'), .0005)
    for i, (t_, h_) in enumerate((('#b8505e', .10), ('#c9a05a', .07), ('#4a6a86', .13))): cyl('ceramic', (x1 - .22, 47.5 + .16 * i, z + .82), (x1 - .22, 47.5 + .16 * i, z + .82 + h_), .04, lin(t_), 14)
    B('wood', x0, x1, ys - .03, ys, 7.0 - .12, 7.0, C['oakd'], .006); [B('wood', q, q + .10, ys - .035, ys, F2, C2, C['oakd'], .006) for q in (5.52, 7.98)]
    bx_ = X(875); lathe('cloth', Matrix.Translation((bx_ + .35, 47.5, z)), [(.22, 0), (.27, .05), (.22, .11), (.001, .12)], lin('#b8505e'), 20)
    lathe('washi', Matrix.Translation((bx_ + .55, 48.9, z + .06)), [(.15 + .02 * math.sin(3 * t_), 1.1 * t_) for t_ in np.linspace(0, 1, 12)], lin('#f0d8c0'), 24, 0, caps=False); [lathe('wood', Matrix.Translation((bx_ + .55, 48.9, z + q)), [(.17, 0), (.18, .01), (.17, .03)], C['oakd'], 20) for q in (.04, 1.15)]; lamp('paper_lamp', (bx_ + .55, 48.9, z + .6), 24, '#ffa878', .08)
    cyl('wood', (7.25, 49.05, z + 1.72), (8.75, 49.05, z + 1.72), .018, C['oakd'], 10); [B('wood', q, q + .04, 49.02, 49.08, z, z + 1.75, C['oakd'], .005) for q in (7.25, 8.71)]
    for i, (t_, u_) in enumerate((('#7a4a72', 7.5), ('#4a6a8a', 8.0), ('#c06a6a', 8.45))): folds(frame((u_ - .2, 49.03, 0), (1, 0, 0), (0, 0, 1)), 0, .42, z + .35, z + 1.72, 0, lin(t_), 3, .035, rows=12)
    B('wood', 5.7, 7.9, ys - .24, ys - .02, 6.05, 6.09, C['oak'], .006); books(5.78, 6.5, ys - .20, 6.09, (.18, .28), [C['red'], C['teal'], C['shut'], C['brass'], C['paper']]); pot(7.65, ys - .13, 6.09, .07, .11, C['terra']); crown((7.65, ys - .13, 6.28), .11, 90, [C['green'], C['greend']], .06, flat=1); lathe('ceramic', Matrix.Translation((6.72, ys - .13, 6.09)), [(.05, 0), (.08, .06), (.04, .16), (.05, .2)], lin('#6a86a8'), 18)
    bars(frame((6.85, ys, 0), (1, 0, 0), (0, 0, 1)), 0, .7, 6.3, 6.85, 0, .025, .025, C['oakd'], 'wood'); B('paper', 6.87, 7.53, ys - .012, ys - .004, 6.32, 6.83, C['paper'], .001); prism('paint', frame((6.85, ys - .012, 0), (1, 0, 0), (0, 0, 1)), [(.05, 6.36), (.65, 6.36), (.65, 6.50), (.45, 6.66), (.33, 6.54), (.2, 6.60), (.05, 6.46)], 0, .003, lin('#4a5a8a'), .0005)
    for i in range(3): books(4.2, 5.6, ys + .1, F2 + .3 + .42 * i, (.2, .32), [C['red'], C['teal'], C['shut'], C['brass'], C['paper']]); B('wood', 4.15, 5.65, ys + .08, ys + .36, F2 + .27 + .42 * i, F2 + .30 + .42 * i, C['oak'], .005)
    for q in (4.13, 5.63): B('wood', q, q + .03, ys + .08, ys + .36, F2, F2 + 1.6, C['oak'], .005)
    B('wood', 6.6, 8.0, 50.2, 50.8, F2 + .68, F2 + .72, C['oak'], .01); [B('wood', 6.62 + a, 6.68 + a, 50.22, 50.78, F2, F2 + .68, C['oakd'], .006) for a in (0, 1.3)]; books(6.7, 7.2, 50.3, F2 + .72, (.18, .27), [C['red'], C['teal'], C['shut'], C['brass']])
    lamp('upstairs_back', (6.4, 51.2, 6.4), 170, '#ffc89a', .16); lathe('shade', Matrix.Translation((6.4, 51.2, 6.5)), [(.1, 0), (.18, .08), (.18, .2), (.1, .28)], lin('#ffb880'), 20, 0)
    group('dark_house')


# ================================================================ the railing, the ground the houses stand on
def railing():
    group('end_railing')
    t = C['rail']; y = YB; x0, x1 = LX1, RX0; z0, z1 = PAVE, Z(636, y)
    k = 8
    for i in range(k): a, b_ = x0 + (x1 - x0) * i / k, x0 + (x1 - x0) * (i + 1) / k; box('concrete', a + .003, b_ - .003, y - .13, y + .13, z0 - .3, z1 - .045, C['conc2'], .012); box('concrete', a + .003, b_ - .003, y - .16, y + .16, z1 - .045, z1, C['conc'], .014)
    zt, zm, zb = Z(623, y), Z(627.5, y), Z(632.5, y)
    cs = [609, 646.5, 684, 721.5, 760]; xs = [max(x0 + .05, X(c, y)) if i == 0 else min(x1 - .05, X(c, y)) for i, c in enumerate(cs)]
    for x in xs:
        box('enamel', x - .075, x + .075, y - .075, y + .075, z1, z1 + .014, t, .004)
        for a in (-.055, .055):
            for b_ in (-.055, .055): cyl('metal', (x + a, y + b_, z1 + .012), (x + a, y + b_, z1 + .028), .009, C['steel'], 6)
        box('enamel', x - .034, x + .034, y - .03, y + .03, z1 + .01, zt + .035, t, .01); box('enamel', x - .042, x + .042, y - .038, y + .038, zt + .035, zt + .05, t, .006)
        for z in (zt, zm, zb): box('enamel', x - .05, x + .05, y - .05, y - .024, z - .038, z + .038, t, .006); [cyl('metal', (x + q, y - .05, z), (x + q, y - .057, z), .008, C['steel'], 6) for q in (-.04, .04)]
    for z, r in ((zt, .038), (zm, .031), (zb, .031)):
        cyl('enamel', (x0, y - .055, z), (x1, y - .055, z), r, t, 14, .002)
        for a, b_ in zip(xs, xs[1:]): m = (a + b_) / 2; M, _ = axis((m - .05, y - .055, z), (m + .05, y - .055, z)); lathe('enamel', M, [(r, 0), (r + .004, .004), (r + .004, .096), (r, .1)], t, 14, caps=False)


def terrace():
    """the paving under and round them, the kerb, the wall behind (its own object: the ground's part may replace it)"""
    group('end_terrace')
    st = C['stone']; x0, x1, y0, y1 = LX0 - .7, RX1 + .7, 43.5, 54.0
    box('concrete', x0, x1, y0 + .16, YB + .16, -.25, .09, C['concd'], .01)
    for a, b_ in ((x0, LX1 + .25), (RX0 - .25, x1)): box('concrete', a, b_, YB + .162, y1, -.25, .09, C['concd'], .01)
    n = round((x1 - x0) / .6)
    for i in range(n):
        a = x0 + (x1 - x0) * i / n; box('concrete', a + .003, a + (x1 - x0) / n - .003, y0, y0 + .17, -.05, PAVE, C['conc2'], .025, .14)
    m = 19
    for j in range(m):
        c = y0 + .17 + (y1 - y0 - .17) * j / m; d = c + (y1 - y0 - .17) / m; o = (j % 2) * .3
        i = 0
        while True:
            a = x0 - o + .6 * i; b_ = a + .6; i += 1
            if a >= x1: break
            a, b_ = max(a, x0), min(b_, x1); mx, my = (a + b_) / 2, (c + d) / 2
            if b_ - a < .05 or (LX0 + .3 < mx < LX1 - .3 or RX0 + .3 < mx < RX1 - .3) and YF + .4 < my < YB - .2 or LX1 + .2 < mx < RX0 - .2 and my > YB + .1: continue
            box('stone', a + .004, b_ - .004, c + .004, d - .004, .06, PAVE + rng.uniform(-.004, .002), st, .010, .26)
    for i in range(34): a = LX1 + .15 + .24 * i; (box('metal', a, a + .225, 45.62, 45.86, PAVE - .02, PAVE + .006, C['cap'], .004), [box('metal', a + .02 + .034 * q, a + .034 + .034 * q, 45.65, 45.83, PAVE + .004, PAVE + .010, C['galv'], .001) for q in range(6)]) if a + .23 < RX0 - .1 else None
    cyl('metal', (-1.4, 48.6, PAVE - .01), (-1.4, 48.6, PAVE + .008), .33, lin('#4c4a5c'), 32); [cyl('metal', (-1.4 + .1 * i, 48.6 + .1 * j, PAVE + .006), (-1.4 + .1 * i, 48.6 + .1 * j, PAVE + .012), .03, C['galv'], 8) for i in range(-2, 3) for j in range(-2, 3) if i * i + j * j < 7]
    bicycle((LX1 + .48, 48.2, PAVE), math.radians(92), lin('#4a6a5a')); 
    for i in range(3): box('wood', LX1 + .30 + .13 * i, LX1 + .42 + .13 * i, 49.9, 51.3, PAVE + .42, PAVE + .455, C['oak'], .006, .2)
    for i in range(2): box('wood', LX1 + .22, LX1 + .25, 49.9, 51.3, PAVE + .58 + .15 * i, PAVE + .70 + .15 * i, C['oak'], .006, .2)
    for y_ in (50.05, 51.1): box('metal', LX1 + .20, LX1 + .66, y_, y_ + .04, PAVE + .38, PAVE + .42, C['cap'], .005); [box('metal', q, q + .04, y_, y_ + .04, PAVE, PAVE + (.84 if q < LX1 + .3 else .40), C['cap'], .005) for q in (LX1 + .20, LX1 + .62)]
    for x_, t_ in ():
        box('concrete', x_ - .33, x_ + .33, 51.85, 52.35, PAVE, PAVE + .40, C['conc2'], .02); box('soil', x_ - .29, x_ + .29, 51.89, 52.31, PAVE + .36, PAVE + .385, C['soil'], .005); bush(x_ - .29, x_ + .29, 51.9, 52.3, PAVE + .36, PAVE + .74, 700, [t_, C['greend'], lin('#8a5a50')], .055)
    for x_, y_, w_, d_ in ((-2.6, 46.2, .9, .62), (1.5, 50.2, .62, 1.2), (-.6, 51.4, .8, .5)): box('concrete', x_, x_ + w_, y_, y_ + d_, .06, PAVE + .004, C['concd'], .008)
    for a_, b_ in ((-3.9, -3.3), (2.1, 2.7)): box('metal', a_, b_, 44.1, 44.5, PAVE - .02, PAVE + .006, C['cap'], .006); [cyl('metal', (q, w, PAVE), (q, w, PAVE + .010), .018, C['galv'], 8) for q in (a_ + .06, b_ - .06) for w in (44.16, 44.44)]
    gw = [C['green'], C['greend'], lin('#7a8048')]
    for k in range(70):
        q = rng.choice(((LX1 + .06, rng.uniform(46.8, 52.4)), (RX0 - .06, rng.uniform(46.8, 52.4)), (rng.uniform(LX1 + .2, RX0 - .2), YB - .2), (rng.uniform(LX0, LX1 - 1.6), GY - .06), (rng.uniform(LX0, LX1), YB + .08), (rng.uniform(RX0, RX1), YB + .08)))
        for i in range(rng.randint(5, 12)): leaf('leaf', (q[0] + rng.uniform(-.05, .05), q[1] + rng.uniform(-.03, .03), PAVE), rnddir(.3), rng.uniform(.05, .15), rng.choice(gw), rnddir())
    for a, b_, y in ((LX1 + .2, RX0 - .2, YB + .16), (x0, LX1 + .2, y1), (RX0 - .2, x1, y1)):           # the retaining wall's courses
        for r in range(3):
            s = a - (r % 2) * .35
            while s < b_: e = min(b_, s + .7); q = max(a, s); s += .7; (box('stone', q + .006, e - .006, y - .1, y + .1 + rng.uniform(-.015, .015), -.25 - .4 * (r + 1) + .006 + .4, .09 - .4 * r - .35 + .35 - .006, st, .03, .3) if e - q > .06 else None)


# ---------------------------------------------------------------- materials: neutral grains over the pieces' own colours
def nodes(name):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name); m.use_nodes = True; m.node_tree.nodes.clear(); return m, m.node_tree


GRAIN = dict(  # kind: rough lo, hi, metallic, bump, wear, wear colour gain
    concrete=(.66, .95, 0, .45, .16), wood=(.38, .90, 0, .9, .62), trim=(.24, .55, 0, .3, .5), metal=(.34, .60, .35, .10, .22), plastic=(.32, .5, 0, .05, .15), enamel=(.35, .55, 0, .08, .0), cloth=(.85, .98, 0, .25, .05), leather=(.26, .58, 0, .8, .25),
    tile=(.14, .50, 0, .10, .5), plaster=(.85, .95, 0, .15, 0), leaf=(.5, .7, 0, 0, 0), stone=(.22, .92, 0, .3, .20), paper=(.85, .95, 0, .05, .05), paint=(.7, .8, 0, 0, 0), soil=(.95, 1, 0, .8, 0),
    bark=(.85, .95, 0, .5, 0), rubber=(.7, .9, 0, .1, .1), wet=(.5, .85, 0, .12, 0), ceramic=(.2, .35, 0, .03, .1), terra=(.75, .9, 0, .2, .2), weave=(.8, .9, 0, .4, 0), sheer=(.85, .95, 0, .2, 0), washi=(.8, .95, 0, .1, 0))


SOCK = {}


def make_materials():
    out = {}
    for kind, (r0, r1, met, bump, wear) in GRAIN.items():
        m, t = nodes('eh_' + kind); N = lambda k, **kw: _node(t, k, **kw); L = t.links.new
        o = N('ShaderNodeOutputMaterial'); b = N('ShaderNodeBsdfPrincipled'); L(b.outputs[0], o.inputs[0]); b.inputs['Metallic'].default_value = met
        ti = N('ShaderNodeVertexColor', layer_name='Tint'); fx = N('ShaderNodeVertexColor', layer_name='Fx'); sf = N('ShaderNodeSeparateColor'); L(fx.outputs[0], sf.inputs[0])
        uv = N('ShaderNodeUVMap', uv_map='UVMap'); geo = N('ShaderNodeNewGeometry')
        def noise(vec, sc, det=4, st=(1, 1, 1), rough=.6):
            mp = N('ShaderNodeMapping'); mp.inputs['Scale'].default_value = st; L(vec, mp.inputs[0]); n = N('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = sc; n.inputs['Detail'].default_value = det; n.inputs['Roughness'].default_value = rough; L(mp.outputs[0], n.inputs['Vector']); return n.outputs['Fac']
        def rng_(x, a, c, d, e):
            q = N('ShaderNodeMapRange'); q.inputs[1].default_value = a; q.inputs[2].default_value = c; q.inputs[3].default_value = d; q.inputs[4].default_value = e; L(x, q.inputs[0]); return q.outputs[0]
        def mul(a, c):
            q = N('ShaderNodeMath', operation='MULTIPLY'); L(a, q.inputs[0]); (L(c, q.inputs[1]) if hasattr(c, 'links') else setattr(q.inputs[1], 'default_value', c)); return q.outputs[0]
        U, P = uv.outputs[0], geo.outputs['Position']
        if kind in ('wood', 'bark'):                                        # rings, pores, a knot now and then, rain and sun
            kn = N('ShaderNodeTexVoronoi'); kp = N('ShaderNodeMapping'); kp.inputs['Scale'].default_value = (.9, 3.4, 1); L(U, kp.inputs[0]); kn.inputs['Scale'].default_value = 1.5; L(kp.outputs[0], kn.inputs['Vector']); kd = kn.outputs['Distance']
            cb = N('ShaderNodeCombineXYZ'); L(rng_(kd, .03, .30, .030, 0), cb.inputs[1]); va = N('ShaderNodeVectorMath', operation='ADD'); L(U, va.inputs[0]); L(cb.outputs[0], va.inputs[1]); G = va.outputs[0]          # (pushed aside near a knot)
            fine = noise(G, 13, 6, (.07, 26, 1), .62); big = noise(U, 1.6, 3, (.6, 3, 1)); wa = N('ShaderNodeTexWave', wave_type='BANDS', bands_direction='Y'); wa.inputs['Scale'].default_value = 7; wa.inputs['Distortion'].default_value = 5; wa.inputs['Detail'].default_value = 2; wa.inputs['Detail Scale'].default_value = .5
            wm = N('ShaderNodeMapping'); wm.inputs['Scale'].default_value = (.06, 1, 1); L(G, wm.inputs[0]); L(wm.outputs[0], wa.inputs['Vector']); crack = noise(G, 9, 3, (.10, 9, 1), .5)
            f = mul(mul(mul(rng_(fine, .38, .62, .72, 1.24), rng_(big, .3, .7, .78, 1.18)), rng_(noise(P, 1.7, 5, (2.4, 2.4, .16)), .36, .64, .84, 1.08)), mul(rng_(wa.outputs['Fac'], .0, .8, .88, 1.05), rng_(crack, .665, .69, 1.0, .32))); h = mul(mul(fine, rng_(crack, .665, .69, 1.0, .1)), rng_(kd, .03, .09, .4, 1))
            f = mul(f, rng_(kd, .035, .10, .30, 1)) if kind == 'wood' else f
        elif kind == 'trim': fine = noise(U, 9, 6, (.18, 16, 1), .72); big = noise(P, 2.6, 5); f = mul(mul(rng_(fine, .32, .68, .82, 1.12), rng_(big, .3, .7, .78, 1.16)), rng_(noise(P, 7, 6, (1, 1, 1), .75), .60, .68, 1.0, .55)); h = fine
        elif kind == 'concrete':                                             # clouds, pores, rain runs under the coping and the sills
            fine = noise(P, 14, 8, (1, 1, 1), .72); big = noise(P, .9, 6, (1.2, 1.2, .8), .62); st = noise(P, 2.0, 5, (2.0, 2.0, .12))
            f = mul(mul(rng_(fine, .3, .7, .84, 1.12), rng_(big, .34, .66, .62, 1.22)), rng_(st, .35, .68, .93, 1.03))
            vo = N('ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value = 34; L(P, vo.inputs['Vector']); f = mul(f, rng_(vo.outputs['Distance'], .05, .13, .62, 1))
            sz = N('ShaderNodeSeparateXYZ'); L(P, sz.inputs[0]); run = mul(rng_(noise(P, 6.5, 4, (2, 2, .035)), .53, .58, 0, 1), rng_(noise(P, .55, 3, (1, 1, .5)), .42, .60, 0, 1))
            for z0, z1, k_ in ((ZT, ZT - 1.3, .42), (GZ0 - .06, GZ0 - .85, .40), (ZB, ZB - .9, .45), (5.45, 4.5, .55), (1.35, .3, .55)):
                w0_ = rng_(sz.outputs[2], z1, z0, 0, 1); ab = N('ShaderNodeMath', operation='LESS_THAN'); L(sz.outputs[2], ab.inputs[0]); ab.inputs[1].default_value = z0 + .01; f = mul(f, rng_(mul(mul(run, w0_), ab.outputs[0]), 0, 1, 1, k_))
            sh_ = rng_(sz.outputs[2], ZB - 1.1, ZB - .02, 1.0, .50); up_ = N('ShaderNodeMath', operation='GREATER_THAN'); L(sz.outputs[2], up_.inputs[0]); up_.inputs[1].default_value = ZB - .005; mx_ = N('ShaderNodeMath', operation='MAXIMUM'); L(sh_, mx_.inputs[0]); L(up_.outputs[0], mx_.inputs[1]); f = mul(f, mx_.outputs[0])
            h = noise(P, 60, 6)
        elif kind in ('stone', 'tile', 'terra', 'soil'): fine = noise(P, 26, 7, (1, 1, 1), .7); big = noise(P, 2.0, 4); f = mul(rng_(fine, .3, .7, .74, 1.2), rng_(big, .3, .7, .74, 1.22)); pt_ = noise(P, .7, 7, (1, 1, 1), .7); f = mul(f, rng_(pt_, .40, .60, .52, 1.12)) if kind == 'stone' else mul(rng_(fine, .3, .7, .92, 1.07), rng_(big, .3, .7, .86, 1.10)) if kind == 'tile' else f; h = fine; big = pt_ if kind == 'stone' else big        # (the dark patches are the wet ones)
        elif kind == 'weave': fine = noise(U, 60, 2, (.12, 1, 1)); big = noise(P, 3, 3); f = mul(rng_(fine, .3, .7, .72, 1.22), rng_(big, .3, .7, .85, 1.12)); h = fine
        elif kind == 'cloth': fine = noise(U, 160, 2); big = noise(P, 5, 3); f = mul(rng_(fine, .3, .7, .86, 1.12), rng_(big, .3, .7, .85, 1.1)); h = fine
        elif kind == 'metal': fine = noise(P, 34, 6, (1, 1, .35), .7); big = noise(P, 2.4, 5, (1, 1, .35)); f = mul(rng_(fine, .3, .7, .86, 1.1), rng_(big, .3, .72, .76, 1.18)); h = fine
        elif kind == 'leather': fine = noise(P, 120, 4); big = noise(P, 7, 5); f = mul(rng_(fine, .3, .7, .80, 1.15), rng_(big, .3, .7, .74, 1.22)); h = fine
        else: fine = noise(P, 40, 4); big = noise(P, 3, 3); f = mul(rng_(fine, .3, .7, .92, 1.07), rng_(big, .3, .7, .88, 1.08)); h = fine
        SOCK[kind] = (m, f, big, h)
        if kind in ('concrete', 'wood', 'trim', 'metal', 'stone', 'tile', 'plastic', 'enamel'):                         # rain and dust gathered low and in the corners
            sx = N('ShaderNodeSeparateXYZ'); L(P, sx.inputs[0]); wv = N('ShaderNodeMath', operation='MULTIPLY_ADD'); L(noise(P, 4, 4, (1, 1, .3)), wv.inputs[0]); wv.inputs[1].default_value = -1.3; L(sx.outputs[2], wv.inputs[2]); low = rng_(wv.outputs[0], -.55, 1.15, .28, 1.0); f = mul(f, low)
            ao = N('ShaderNodeAmbientOcclusion', samples=4); ao.inputs['Distance'].default_value = .16; f = mul(f, rng_(ao.outputs['AO'], .25, .95, .55, 1.03))
        c = N('ShaderNodeMix', data_type='RGBA', blend_type='MULTIPLY'); c.inputs[0].default_value = 1; L(ti.outputs[0], c.inputs[6]); L(f, c.inputs[7]); col = c.outputs[2]
        if wear:                                                                                     # worn arrises: paler, broken by a noise
            w = mul(mul(sf.outputs[0], rng_(noise(P, 3.5, 9, (1, 1, 1), .82), .54, .60, 0, 1)), wear); g = N('ShaderNodeMix', data_type='RGBA', blend_type='MIX'); L(w, g.inputs[0]); L(col, g.inputs[6])
            a = N('ShaderNodeMix', data_type='RGBA', blend_type='ADD'); a.inputs[0].default_value = 1; L(col, a.inputs[6]); a.inputs[7].default_value = (.24, .23, .24, 1); L(a.outputs[2], g.inputs[7]); col = g.outputs[2]
        L(col, b.inputs['Base Color']); L(rng_(big, .3, .7, r0, r1), b.inputs['Roughness'])
        if bump: bp = N('ShaderNodeBump'); bp.inputs['Strength'].default_value = bump; bp.inputs['Distance'].default_value = .01; L(h, bp.inputs['Height']); L(bp.outputs[0], b.inputs['Normal'])
        if kind in ('leaf', 'sheer', 'washi'): tl_ = N('ShaderNodeBsdfTranslucent'); L(col, tl_.inputs[0]); ms_ = N('ShaderNodeMixShader'); ms_.inputs[0].default_value = dict(leaf=.42, sheer=.74, washi=.72)[kind]; L(b.outputs[0], ms_.inputs[1]); L(tl_.outputs[0], ms_.inputs[2]); L(ms_.outputs[0], o.inputs[0])
        out[kind] = m
    m, t = nodes('eh_bottle'); o = _node(t, 'ShaderNodeOutputMaterial'); ti = _node(t, 'ShaderNodeVertexColor', layer_name='Tint'); tr = _node(t, 'ShaderNodeBsdfTranslucent'); gl = _node(t, 'ShaderNodeBsdfGlossy'); gl.inputs['Roughness'].default_value = .08; df = _node(t, 'ShaderNodeBsdfDiffuse'); a_ = _node(t, 'ShaderNodeMixShader'); b_ = _node(t, 'ShaderNodeMixShader'); a_.inputs[0].default_value = .5; b_.inputs[0].default_value = .18; t.links.new(ti.outputs[0], tr.inputs[0]); t.links.new(ti.outputs[0], df.inputs[0]); t.links.new(df.outputs[0], a_.inputs[1]); t.links.new(tr.outputs[0], a_.inputs[2]); t.links.new(a_.outputs[0], b_.inputs[1]); t.links.new(gl.outputs[0], b_.inputs[2]); t.links.new(b_.outputs[0], o.inputs[0]); out['bottle'] = m
    m, t = nodes('eh_mirror'); o = _node(t, 'ShaderNodeOutputMaterial'); g_ = _node(t, 'ShaderNodeBsdfGlossy'); g_.inputs['Roughness'].default_value = .03; t.links.new(g_.outputs[0], o.inputs[0]); out['mirror'] = m
    for kind, k in (('glow', 1.0), ('screen', 1.0), ('shade', 1.35)):
        m, t = nodes('eh_' + kind); o = _node(t, 'ShaderNodeOutputMaterial'); e = _node(t, 'ShaderNodeEmission'); ti = _node(t, 'ShaderNodeVertexColor', layer_name='Tint'); t.links.new(ti.outputs[0], e.inputs[0]); nz = _node(t, 'ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 38; nz.inputs['Detail'].default_value = 5; g_ = _node(t, 'ShaderNodeNewGeometry'); t.links.new(g_.outputs['Position'], nz.inputs['Vector']); mr = _node(t, 'ShaderNodeMapRange'); mr.inputs[1].default_value = .3; mr.inputs[2].default_value = .7; mr.inputs[3].default_value = k * (.86 if kind == 'glow' else 1); mr.inputs[4].default_value = k * (1.12 if kind == 'glow' else 1); t.links.new(nz.outputs['Fac'], mr.inputs[0]); t.links.new(mr.outputs[0], e.inputs[1]); t.links.new(e.outputs[0], o.inputs[0]); out[kind] = m
    m, t = nodes('eh_glass'); o = _node(t, 'ShaderNodeOutputMaterial'); mx = _node(t, 'ShaderNodeMixShader'); tr = _node(t, 'ShaderNodeBsdfTransparent'); gl = _node(t, 'ShaderNodeBsdfGlossy'); lw = _node(t, 'ShaderNodeFresnel'); lw.inputs[0].default_value = 1.3
    tr.inputs[0].default_value = (.93, .95, .97, 1); gl.inputs['Roughness'].default_value = .04
    lp = _node(t, 'ShaderNodeLightPath'); mm = _node(t, 'ShaderNodeMath', operation='MULTIPLY'); gg = _node(t, 'ShaderNodeNewGeometry'); mb = _node(t, 'ShaderNodeMath', operation='SUBTRACT'); t.links.new(lp.outputs['Is Camera Ray'], mb.inputs[0]); t.links.new(gg.outputs['Backfacing'], mb.inputs[1]); mb.use_clamp = True
    t.links.new(lw.outputs[0], mm.inputs[0]); t.links.new(mb.outputs[0], mm.inputs[1])
    t.links.new(mm.outputs[0], mx.inputs[0]); t.links.new(tr.outputs[0], mx.inputs[1]); t.links.new(gl.outputs[0], mx.inputs[2]); t.links.new(mx.outputs[0], o.inputs[0]); out['glass'] = m
    return out


def _node(t, k, **kw):
    n = t.nodes.new(k)
    for a, b in kw.items(): setattr(n, a, b)
    return n


# ---------------------------------------------------------------- the meshes
_LUT = []


def shown(a):
    """colours as they should show on the screen -> what must be emitted for it through the kit's view (a table of its inverse)"""
    k = 9
    if not _LUT: _LUT.append(np.array([[[kit.display_to_scene((x, y, z)) for z in np.linspace(0, 1, k)] for y in np.linspace(0, 1, k)] for x in np.linspace(0, 1, k)]))
    a = np.asarray(a, float); hot = np.maximum(a.max(1, keepdims=True), 1); q = np.clip(to8(np.clip(a / hot, 0, 1)), 0, 1) * (k - 1.001); i = q.astype(int); f = q - i; o = np.zeros_like(q)
    for c in np.ndindex(2, 2, 2): o += np.prod(np.where(np.array(c) == 1, f, 1 - f), 1)[:, None] * _LUT[0][i[:, 0] + c[0], i[:, 1] + c[1], i[:, 2] + c[2]]
    return o * hot


def screen_panel(coll, raw):
    """screen_study: a single quad, its picture from (0, 0) at the bottom left to (1, 1), for the site's animations"""
    x, y, z, w, h = SCREEN; me = bpy.data.meshes.new('screen_study'); me.from_pydata([(x, y, z), (x + w, y, z), (x + w, y, z + h), (x, y, z + h)], [], [(0, 1, 2, 3)]); uv = me.uv_layers.new(name='UVMap')
    for i, c in enumerate(((0, 0), (1, 0), (1, 1), (0, 1))): uv.data[i].uv = c
    a = code_lines(); I = bpy.data.images.new('screen_study', a.shape[1], a.shape[0], float_buffer=not raw)
    if not raw: q = a.reshape(-1, 3); k, j = np.unique(q.round(4), axis=0, return_inverse=True); a = np.array([kit.display_to_scene(c) for c in k])[j.ravel()].reshape(a.shape); I.colorspace_settings.name = 'Non-Color'
    I.pixels.foreach_set(np.concatenate([a, np.ones((*a.shape[:2], 1))], 2).astype(np.float32).ravel()); I.pack()
    m = bpy.data.materials.new('screen_study'); m.use_nodes = True; t = m.node_tree; b = t.nodes['Principled BSDF']; n = _node(t, 'ShaderNodeTexImage', image=I); b.inputs['Base Color'].default_value = (0, 0, 0, 1); b.inputs['Roughness'].default_value = .3; b.inputs['Specular IOR Level'].default_value = .1; b.inputs['Emission Strength'].default_value = 1; t.links.new(n.outputs[0], b.inputs['Emission Color'])
    me.materials.append(m); o = bpy.data.objects.new('screen_study', me); coll.objects.link(o); return o


def flush(coll, raw=False):
    mats = make_materials(); objs = []
    for (g, mat), b in BAGS.items():
        me = bpy.data.meshes.new(f'{g}.{mat}'); V = np.concatenate(b.v); n = np.array([len(f) for f in b.f]); st = np.concatenate(([0], np.cumsum(n)[:-1]))
        me.vertices.add(len(V)); me.vertices.foreach_set('co', V.astype(np.float32).ravel()); me.loops.add(int(n.sum())); me.loops.foreach_set('vertex_index', np.concatenate([np.array(f) for f in b.f]).astype(np.int32))
        me.polygons.add(len(n)); me.polygons.foreach_set('loop_start', st.astype(np.int32)); me.polygons.foreach_set('use_smooth', np.array(b.sm))
        uv = me.uv_layers.new(name='UVMap'); uv.data.foreach_set('uv', np.array(b.uv, np.float32).ravel())
        t = np.array(b.t); t = t if raw or mat not in ('glow', 'screen', 'shade') else shown(t)
        for nm, a in (('Tint', t), ('Fx', np.repeat(np.array([(e, r, 0) for e, r in b.fx]), n, 0))):
            c = me.color_attributes.new(nm, 'FLOAT_COLOR', 'CORNER'); q = np.c_[a, np.ones(len(a))]; c.data.foreach_set('color', q.astype(np.float32).ravel())
        me.update(calc_edges=True); me.validate(); me.materials.append(mats[mat])
        o = bpy.data.objects.new(f'{g}.{mat}', me); coll.objects.link(o); objs.append(o)
    for o in objs: o.visible_shadow = o.name != 'paper_lamps.washi'
    for g, nm, p, w, col, r, kind, size, aim in LAMPS:
        l = bpy.data.lights.new(f'{g}.light.{nm}', kind); l.energy = w; l.color = col
        if kind == 'AREA': l.shape = 'RECTANGLE'; l.size, l.size_y = size
        else: l.shadow_soft_size = r
        o = bpy.data.objects.new(l.name, l); o.location = p; coll.objects.link(o); o.visible_glossy = o.visible_camera = False
        if aim: o.rotation_euler = Vector(aim).to_track_quat('-Z', 'Y').to_euler()
        objs.append(o)
    return objs


def build(collection, raw=False):
    """everything of this part, in the collection; its objects returned. raw: the lit colours as shown (for the glb), not as the
    kit's view needs them emitted"""
    BAGS.clear(); LAMPS.clear(); rng.seed(33)
    study_house(); dark_house(); railing(); terrace()
    return flush(collection, raw) + [screen_panel(collection, raw)]


# ---------------------------------------------------------------- the proofs: light, cameras
def dusk(): kit.evening_light()


def stage(coll):
    """the proofs' surroundings, never exported: the wet road before the houses, the lit town below the railing"""
    r = random.Random(5); BAGS.clear(); LAMPS.clear(); group('stage')
    box('wet', -60, 60, 24, 43.5, -.3, 0, lin('#121a34'), .01, 0); box('rubber', -400, 400, 43.5, 58, -2.2, -1.4, lin('#40324e'), .01, 0); box('rubber', -600, 600, 58, 110, -9, -7.5, lin('#4a3450'), .01, 0); box('rubber', -400, 400, 24, 43.4, -.32, -.02, lin('#23263c'), .01, 0)
    y = 104.0
    while y < 420:                                       # rows of small houses climbing into the haze
        g = -5.4 + (y - 104) * .180; x = -.80 * y - r.uniform(0, 5); f = min(1, (y - 90) / 260)
        m3 = lambda p, q: tuple(a * (1 - f) + b * f for a, b in zip(lin(p), lin(q)))
        while x < .80 * y:
            w, d, h = r.uniform(2.7, 5.2), r.uniform(3, 4), r.uniform(1.9, 2.5) + (2.0 if r.random() < .22 else 0); q = g + r.uniform(-.9, .9); yy = y + r.uniform(-1.5, 2.5)
            k = r.uniform(.8, 1.2); c = tuple(v * k for v in m3('#a0688a', '#a87890')); e = tuple(v * k for v in m3('#74506e', '#8a6680')); hi = m3('#a86a8a', '#94687e')
            box('plastic', x, x + w, yy, yy + d, q - 4, q + h, c, .05, .1)
            T = frame((x + w / 2, yy, q + h), (1, 0, 0), (0, 0, 1)); u = w / 2 + .45
            if r.random() < .45:
                a = u * .55; prism('plastic', T, [(-u, 0), (u, 0), (0, a)], -d - .5, .4, e, .05, .1)
                if y < 230: [obox('plastic', T, (sg * u / 2, a / 2 + .05, .42), (math.hypot(u, a), .13, .1), hi, .02, .1, Matrix.Rotation(-sg * math.atan2(a, u), 4, 'Z')) for sg in (-1, 1)]
            else:
                prism('plastic', T, [(-u, 0), (u, 0), (u - 1.0, 1.25), (-u + 1.0, 1.25)], -d * .5 - .3, .4, e, .05, .1); obox('plastic', T, (0, 1.27, .2), (2 * u - 1.9, .14, .3), hi, .02, .1); obox('plastic', T, (0, .02, .42), (2 * u, .12, .1), hi, .02, .1)
            for i in range(int(w / .85)):
                if r.random() < .5 - .1 * f: a = x + .3 + .83 * i; zz = q + r.choice((.8, 1.0)) + (1.9 if h > 4 and r.random() < .6 else 0); k = r.uniform(.25, .95); box('glow', a, a + .56, yy - .08, yy, zz, zz + .7, tuple(v * k for v in lin('#ff8050')), .01, 0); box('plastic', a + .25, a + .31, yy - .1, yy, zz, zz + .7, e, .01)
            x += w + r.uniform(-.2, 1.4)
        y += 3.7 + (y - 90) * .018
    for sd in (-1, 1):                                   # the street's own rows, dark, behind the painter's back
        y = 16.0
        while y > -90:
            w = r.uniform(5, 8); h = r.uniform(5.5, 9.5); a = sd * r.uniform(6.5, 7.2); x0, x1 = min(a, a + sd * 7), max(a, a + sd * 7); c = tuple(v * r.uniform(.8, 1.2) for v in lin('#3a3a5a'))
            box('plastic', x0, x1, y - w, y, 0, h, c, .05, .2); T = frame(((x0 + x1) / 2, y + .3, h), (-1, 0, 0), (0, 0, 1)); prism('plastic', T, [(-4, 0), (4, 0), (0, 2.0)], -w - .3, 0, tuple(v * .8 for v in c), .05, .1)
            for i in range(3):
                for z in (1.2, 4.0):
                    if r.random() < .6: q = (x0 + 1.2 + 1.9 * i); box('glow', q, q + 1.0, y, y + .05, z, z + 1.1, tuple(v * r.uniform(.3, .9) for v in lin('#ff9a60')), .02, 0); m = a - sd * .05; box('glow', min(a, m), max(a, m), y - w + .8 + 1.6 * i, y - w + 1.8 + 1.6 * i, z, z + 1.1, tuple(v * r.uniform(.3, .9) for v in lin('#ff9a60')), .02, 0) if w > 6 else None
            y -= w + r.uniform(.3, 1.5)
    box('wet', -4.2, 4.2, -90, 24, -.3, .0, lin('#121a34'), .01, 0); box('rubber', -60, 60, -95, 24, -.4, -.02, lin('#2a2a44'), .01, 0)
    for k in range(46):
        x = r.uniform(-60, 60)
        if abs(x) > 15: h = r.uniform(4, 9); y = r.uniform(-60, 8); box('plastic', x - 4, x + 4, y - 8, y, 0, h, lin('#33324e'), .05, .3); [box('glow', x - 3 + 2 * i, x - 2 + 2 * i, y, y + .05, 1.5 + 2.6 * (i % 2), 2.5 + 2.6 * (i % 2), tuple(v * .6 for v in lin('#ff9a60')), .02, 0) for i in range(3) if r.random() < .6]
    yy = 2500.0
    M_ = [(-6000, 530), (-900, 500), (120, 452), (370, 398), (470, 335), (600, 262), (625, 262), (700, 305), (830, 385), (960, 425), (2300, 500), (7000, 530), (7000, 1200), (-6000, 1200)]
    prism('glow', frame((0, yy, 0), (1, 0, 0), (0, 0, 1)), [(X(a, yy), Z(b_, yy)) for a, b_ in M_][::-1], -5, 0, lin('#5e4652'), 1, 0)
    prism('glow', frame((0, 870, 0), (1, 0, 0), (0, 0, 1)), [(-3500, -200), (3500, -200), (3500, 108), (1500, 112), (300, 101), (-60, 103), (-900, 106), (-3500, 110)], -5, 0, lin('#4a3444'), 1, 0)
    yy = 900.0                                           # the towers in the haze
    for c0, c1, t in ((604, 626, 491), (636, 650, 477), (667, 680, 481), (680, 692, 488), (699, 707, 456), (707, 722, 479), (722, 760, 490)):
        box('glow', X(c0, yy), X(c1, yy), yy, yy + 20, -20, Z(t, yy), lin('#4d3646'), .2, .08)
    for c in (700, 706.5): box('glow', X(c, yy) - .7, X(c, yy) + .7, yy - 2, yy, Z(456, yy), Z(454.6, yy), tuple(q * 1.2 for q in lin('#ff4a40')), .1, 0)
    for o in flush(coll): o.visible_shadow = '.wet' in o.name or '.rubber' in o.name


BOX = (490, 432, 890, 657)                                    # the poster's crop shown beside the render
VIEWS = dict(
    study=((-7.3, 41.9, 5.2), (-7.1, 48.5, 5.65), 46), door=((4.6, 41.3, 2.0), (5.6, 46.5, 2.25), 36),
    left34=((2.8, 33.0, 6.5), (-7.4, 49.0, 4.3), 45), right34=((-6.5, 34.5, 7.5), (6.4, 49.0, 4.6), 44),
    backs=((-1.0, 71.5, 12.0), (-.4, 50.0, 3.6), 40), top=((-16.5, 34, 19), (-1.5, 49.5, 3.6), 42), backleft=((-15.5, 62.5, 8.5), (-7.4, 50, 4.2), 44), backright=((14.5, 63.5, 9.0), (6.3, 50, 4.4), 44))
VIEWS.update(close=VIEWS['door'], back=VIEWS['backs'])
SIZES = dict(close=(1280, 960), study=(1280, 860), door=(1280, 960)); FINE = ('study', 'door', 'close')      # (close-ups: always whole, twice the samples)


def render(d, names, q=1.0, samples=64):
    sc = bpy.context.scene; os.makedirs(d, exist_ok=True)
    for n in names:
        f = os.path.join(d, n + '.png')
        if n == 'front':
            cam = kit.painting_camera(); sc.render.use_border = sc.render.use_crop_to_border = True; sc.render.border_min_x, sc.render.border_max_x = BOX[0] / W, BOX[2] / W; sc.render.border_min_y, sc.render.border_max_y = 1 - BOX[3] / H, 1 - BOX[1] / H
            kit.shot(f, cam, scale=4 * q, samples=samples); sc.render.use_border = False; compare(d); interior(d)
        elif n in SHEETS: sheet_of(d, n, q, max(12, samples // 2))
        else: l, t, k = VIEWS[n]; kit.shot(f, kit.view_camera(l, t, k), SIZES.get(n, (1440, 900)), 1 if n in FINE and q > .6 else q, samples * (2 if n in FINE and q > .6 else 1))


SHEETS = dict(                                                # (name, eye, target, lens): rooms through their windows at 45 degrees; from inside
    window_angle=(('study', (-3.6, 42.6, 5.3), (-7.2, 47.2, 5.8), 40), ('front room', (6.9, 44.1, 2.1), (4.7, 47.2, 2.2), 34), ('hall', (4.6, 44.0, 2.3), (7.0, 47.4, 2.1), 36), ('barred window', (10.0, 44.6, 2.4), (8.5, 47.3, 2.2), 42), ('bedroom', (3.9, 42.4, 6.6), (7.2, 47.6, 6.3), 42), ('balcony door', (7.6, 44.2, 5.9), (9.1, 48.0, 5.4), 40),
                  ('back of the house', (-8.6, 56.2, 5.9), (-6.4, 51.2, 5.4), 36), ('back hall', (-7.6, 55.0, 1.9), (-5.7, 51.6, 1.5), 34), ('dark house, kitchen', (9.9, 55.6, 1.9), (7.4, 51.6, 1.3), 34), ('dark house, back door', (3.4, 54.8, 1.9), (5.2, 51.6, 1.6), 34), ('hall from the plaza', (-2.6, 46.4, 2.2), (-5.9, 48.9, 1.9), 36), ('alley window', (-12.6, 46.6, 6.3), (-9.0, 48.9, 5.9), 40)),
    room=(('study', (-5.5, 47.1, 6.1), (-8.4, 49.6, 5.3), 20), ('study, to the street', (-9.1, 49.3, 6.0), (-6.2, 47.0, 5.3), 20), ('front room', (3.7, 49.3, 2.0), (4.9, 46.8, 1.5), 18), ('hall', (9.2, 48.9, 2.2), (6.0, 46.9, 1.5), 18), ('bedroom', (3.8, 46.9, 6.4), (7.6, 49.3, 5.2), 18), ('hall, left house', (-5.3, 47.0, 2.0), (-6.5, 50.0, 1.6), 18), ('back hall', (-5.2, 52.2, 2.1), (-6.7, 50.9, 1.0), 18), ('kitchen, left house', (-5.4, 52.1, 6.1), (-8.3, 50.2, 5.3), 18), ('kitchen, right house', (4.0, 52.2, 2.1), (8.4, 50.2, 1.3), 18)),
    views=tuple((str(a), (-.3 + 27 * math.sin(math.radians(a)), 49.4 - 27 * math.cos(math.radians(a)), z), (-.3, 49.4, 4.2), 40) for a, z in ((-35, 7), (30, 8), (75, 7), (120, 8), (165, 9), (-150, 8), (-90, 7))) + (('above', (-.3, 30, 26), (-.3, 49.6, 3.4), 44),))
OPENINGS = ((500, 488, 609, 567), (774, 578, 866, 637), (800, 494, 864, 536), (570, 574, 594, 637))


def sheet_of(d, name, q=1.0, samples=24):
    """several stills in one picture, three in a row"""
    t = []
    for i, (_, e, g, l) in enumerate(SHEETS[name]): f = os.path.join(d, '_s.png'); kit.shot(f, kit.view_camera(e, g, l), (720, 480), q, samples); t.append(kit.read_png(f)); os.remove(f)
    k = 4 if len(t) % 3 and len(t) % 4 == 0 else 3; w_ = np.ones_like(t[0]); t += [w_] * (-len(t) % k); kit.write_png(os.path.join(d, name + '.png'), np.concatenate([np.concatenate(t[i:i + k], 1) for i in range(0, len(t), k)], 0))


def interior(d):
    """interior.png: each opening of the painting beside the render's, from front.png"""
    a = kit.read_png(os.path.join(d, 'front.png')); P = kit.poster(); k = a.shape[1] / (BOX[2] - BOX[0]); rows = []
    for x0, y0, x1, y1 in OPENINGS:
        c = a[round((y0 - BOX[1]) * k):round((y1 - BOX[1]) * k), round((x0 - BOX[0]) * k):round((x1 - BOX[0]) * k)]; n = max(4, round(440 / (y1 - y0))); h, w = (y1 - y0) * n, (x1 - x0) * n
        c = c[np.arange(h) * c.shape[0] // h][:, np.arange(w) * c.shape[1] // w]; b = P[y0:y1, x0:x1].repeat(n, 0).repeat(n, 1); rows.append(np.concatenate([c, np.ones((h, 8, 3)), b], 1))
    w = max(q.shape[1] for q in rows); kit.write_png(os.path.join(d, 'interior.png'), np.concatenate([np.pad(q, ((0, 8), (0, w - q.shape[1]), (0, 0)), constant_values=1) for q in rows], 0))


def compare(d):
    """compare.png: the render, then the painting's same box"""
    P = bpy.data.images.load(os.path.join(ROOT, 'assets', 'poster_settled.webp')); a = np.zeros(W * H * 4, np.float32); P.pixels.foreach_get(a); a = a.reshape(H, W, 4)[H - BOX[3]:H - BOX[1], BOX[0]:BOX[2]]
    R = bpy.data.images.load(os.path.join(d, 'front.png')); w, h = R.size; q = np.zeros(w * h * 4, np.float32); R.pixels.foreach_get(q); q = q.reshape(h, w, 4)
    a = a[(np.arange(h) * a.shape[0] // h)][:, (np.arange(w) * a.shape[1] // w)]
    o = np.concatenate([q, np.ones((h, 12, 4), np.float32), a], 1); I = bpy.data.images.new('compare', o.shape[1], h); I.pixels.foreach_set(o.astype(np.float32).ravel()); I.filepath_raw = os.path.join(d, 'compare.png'); I.file_format = 'PNG'; I.save()


def args(): return sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []


def opt(a, k, d=None): return a[a.index(k) + 1] if k in a else d


# ---------------------------------------------------------------- the glb: the grains baked to small tiling textures
TILE = dict(wood=(2.0, 1024), trim=(2.0, 512), bark=(1.0, 256), concrete=(4.0, 1024), stone=(2.0, 1024), tile=(1.5, 512), metal=(1.5, 512), cloth=(.5, 512), weave=(.5, 256))   # (metres, pixels; else 1 m, 256)
GAIN = 1.6                                               # the grain's highest value: kept in 0-1, given back by COLOR_0


def to8(a): return np.where(a <= .0031308, a * 12.92, 1.055 * np.clip(a, 1e-9, None) ** (1 / 2.4) - .055)


def image(name, a, srgb):
    h, w = a.shape[:2]; I = bpy.data.images.new(name, w, h, alpha=False); I.colorspace_settings.name = 'sRGB' if srgb else 'Non-Color'
    I.pixels.foreach_set(np.concatenate([np.clip(a, 0, 1), np.ones((h, w, 1))], 2).astype(np.float32).ravel()); I.pack(); return I


def grain(kind, tmp):
    """a kind's grain on a flat square: its factor, roughness and height, made to tile by a cross-fade over its last fifth"""
    S, n = TILE.get(kind, (1.0, 256)); m = SOCK[kind][0]; N = round(n * 1.2); q = S * 1.2
    me = bpy.data.meshes.new('t'); me.from_pydata([(0, 0, 0), (q, 0, 0), (q, 0, q), (0, 0, q)], [], [(0, 1, 2, 3)]); uv = me.uv_layers.new(name='UVMap')
    for i, c in enumerate(((0, 0), (q, 0), (q, q), (0, q))): uv.data[i].uv = c
    mc = m.copy(); t = mc.node_tree; ref = lambda k: t.nodes[k.node.name].outputs[[x.identifier for x in k.node.outputs].index(k.identifier)]
    e = _node(t, 'ShaderNodeEmission'); cc = _node(t, 'ShaderNodeCombineColor')
    for i, k in enumerate(SOCK[kind][1:]): t.links.new(ref(k), cc.inputs[i])
    t.links.new(cc.outputs[0], e.inputs[0]); t.links.new(e.outputs[0], next(x for x in t.nodes if x.type == 'OUTPUT_MATERIAL').inputs[0]); me.materials.append(mc)
    o = bpy.data.objects.new('t', me); o.location.z = 20; sc = bpy.data.scenes.new('bake')      # (baked 20 m up, over the stains and shades that belong to a height)
    sc.collection.objects.link(o); c = bpy.data.cameras.new('t'); c.type = 'ORTHO'; c.ortho_scale = q; co = bpy.data.objects.new('t', c); co.location = (q / 2, -2, 20 + q / 2); co.rotation_euler = (math.pi / 2, 0, 0); sc.collection.objects.link(co)
    sc.camera = co; sc.render.engine = 'CYCLES'; sc.cycles.samples = 4; sc.cycles.use_denoising = False; sc.render.resolution_x = sc.render.resolution_y = N; sc.view_settings.view_transform = 'Raw'; sc.render.image_settings.file_format = 'OPEN_EXR'; sc.render.filepath = os.path.join(tmp, kind + '.exr')
    bpy.ops.render.render(write_still=True, scene=sc.name); I = bpy.data.images.load(sc.render.filepath); I.colorspace_settings.name = 'Non-Color'; a = np.zeros(N * N * 4, np.float32); I.pixels.foreach_get(a); a = a.reshape(N, N, 4)[..., :3]
    k = N - n; w = np.linspace(0, 1, k)
    b = a[:, :n].copy(); b[:, :k] = b[:, :k] * w[None, :, None] + a[:, n:] * (1 - w)[None, :, None]; d = b[:n].copy(); d[:k] = d[:k] * w[:, None, None] + b[n:] * (1 - w)[:, None, None]
    bpy.data.scenes.remove(sc); return d, S


MEAN = {}


def light_mat(kind, tints):
    """a glowing kind: its colours in a small palette, each face on its own texel"""
    g = {}; idx = []
    for t in np.round(np.clip(to8(np.clip(tints, 0, 1)) * 63, 0, 63)).astype(int).tolist(): idx.append(g.setdefault(tuple(t), len(g)))
    n = 1
    while n * n < len(g): n *= 2
    a = np.zeros((n, n, 3))
    for c, i in g.items(): a[i // n, i % n] = np.array(c) / 63
    idx = np.array(idx); return image('eh_' + kind + '_light', a, True), np.c_[(idx % n + .5) / n, (idx // n + .5) / n]


def export(path, objs):
    import tempfile
    sc = bpy.context.scene; kit.quality(samples=24); sc.world = sc.world or bpy.data.worlds.new('w'); sc.world.light_settings.distance = .45; sc.cycles.use_denoising = False
    vl = bpy.context.view_layer; mats = {}
    ms = [o for o in objs if o.type == 'MESH' and '.' in o.name]; solid = [o for o in ms if o.name.split('.')[1] not in ('glow', 'screen', 'shade', 'glass', 'mirror', 'bottle')]
    for o in solid:                                       # the corners' shade, baked on the vertices
        c = o.data.color_attributes.new('Col', 'BYTE_COLOR', 'CORNER'); o.data.color_attributes.active_color = c
    bpy.ops.object.select_all(action='DESELECT')
    for o in solid:
        o.select_set(True); vl.objects.active = o; bpy.ops.object.bake(type='AO', target='VERTEX_COLORS'); o.select_set(False)
    with tempfile.TemporaryDirectory() as tmp:
        for o in ms:
            g, kind = o.name.split('.')[:2]; me = o.data; nl = len(me.loops)
            if kind not in mats or kind in ('glow', 'screen', 'shade'):
                m = bpy.data.materials.new('end_houses_' + kind + ('_' + g if kind in ('glow', 'screen', 'shade') else '')); m.use_nodes = True; t = m.node_tree; b = t.nodes['Principled BSDF']; mats[kind] = m
                if kind in GRAIN:
                    a, S = grain(kind, tmp); MEAN[kind] = float(a[..., 0].mean()); print('grain', kind, round(MEAN[kind], 2)); r0, r1, met = GRAIN[kind][:3]; b.inputs['Metallic'].default_value = met
                    I = _node(t, 'ShaderNodeTexImage', image=image('eh_' + kind + '_grain', np.repeat(to8(np.clip(a[..., :1] / GAIN, 0, 1)), 3, 2), True)); t.links.new(I.outputs[0], b.inputs['Base Color'])
                    ro = r0 + (r1 - r0) * np.clip((a[..., 1:2] - .3) / .4, 0, 1); J = _node(t, 'ShaderNodeTexImage', image=image('eh_' + kind + '_rough', np.concatenate([np.ones_like(ro), ro, np.full_like(ro, met)], 2), False)); sp = _node(t, 'ShaderNodeSeparateColor'); t.links.new(J.outputs[0], sp.inputs[0]); t.links.new(sp.outputs[1], b.inputs['Roughness']); t.links.new(sp.outputs[2], b.inputs['Metallic'])
                    if GRAIN[kind][3] >= .1:
                        h = a[..., 2] * GRAIN[kind][3] * 5; dx, dy = np.roll(h, 1, 1) - np.roll(h, -1, 1), np.roll(h, 1, 0) - np.roll(h, -1, 0); q = np.dstack([dx, dy, np.ones_like(h)]); q /= np.linalg.norm(q, axis=2, keepdims=True)
                        K = _node(t, 'ShaderNodeTexImage', image=image('eh_' + kind + '_normal', q * .5 + .5, False)); nm = _node(t, 'ShaderNodeNormalMap'); t.links.new(K.outputs[0], nm.inputs['Color']); t.links.new(nm.outputs[0], b.inputs['Normal'])
                elif kind == 'mirror': b.inputs['Metallic'].default_value = 1; b.inputs['Roughness'].default_value = .03
                elif kind == 'bottle': b.inputs['Base Color'].default_value = (.06, .10, .06, 1); b.inputs['Roughness'].default_value = .1
                elif kind == 'glass': b.inputs['Base Color'].default_value = (.02, .025, .035, 1); b.inputs['Alpha'].default_value = .10; b.inputs['Roughness'].default_value = .05; m.surface_render_method = 'BLENDED'
            m = mats[kind]; n = np.zeros(len(me.polygons), np.int32); me.polygons.foreach_get('loop_total', n)
            tint = np.zeros(nl * 4, np.float32); me.color_attributes['Tint'].data.foreach_get('color', tint); tint = tint.reshape(-1, 4)[:, :3]
            if kind in ('glow', 'screen', 'shade'):
                st = np.concatenate(([0], np.cumsum(n)[:-1])); I, uv = light_mat(kind + '_' + g, np.add.reduceat(tint, st, 0) / n[:, None] * (1.35 if kind == 'shade' else 1)); b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (0, 0, 0, 1); b.inputs['Emission Strength'].default_value = 1
                J = _node(m.node_tree, 'ShaderNodeTexImage', image=I, interpolation='Closest'); m.node_tree.links.new(J.outputs[0], b.inputs['Emission Color']); me.uv_layers['UVMap'].data.foreach_set('uv', np.repeat(uv, n, 0).astype(np.float32).ravel())
            elif kind in GRAIN:
                S = TILE.get(kind, (1.0, 256))[0]; uv = np.zeros(nl * 2, np.float32); me.uv_layers['UVMap'].data.foreach_get('uv', uv); me.uv_layers['UVMap'].data.foreach_set('uv', uv / S)
                fx = np.zeros(nl * 4, np.float32); me.color_attributes['Fx'].data.foreach_get('color', fx); ed = fx.reshape(-1, 4)[:, :1]; ao = np.zeros(nl * 4, np.float32); me.color_attributes['Col'].data.foreach_get('color', ao); ao = ao.reshape(-1, 4)[:, :1]
                vi = np.zeros(nl, np.int32); me.loops.foreach_get('vertex_index', vi); co = np.zeros(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', co); z = co.reshape(-1, 3)[vi, 2:]
                if kind == 'concrete': ao = ao * np.where(z < ZB + .001, np.clip(1 - .55 * (z - ZB + 1.1) / 1.1, .45, 1), 1)
                c = tint * GAIN / max(.5, MEAN.get(kind, 1)) * (.72 + .30 * ao) * (.76 + .24 * np.clip((z - .1) / 1.0, 0, 1)); c = c + ed * GRAIN[kind][4] * (.07 + .22 * c)
                me.color_attributes['Col'].data.foreach_set('color', np.c_[np.clip(c, 0, 1), np.ones(nl)].astype(np.float32).ravel())
            for k in ('Tint', 'Fx'): me.color_attributes.remove(me.color_attributes[k])
            if kind in GRAIN: me.color_attributes.active_color = me.color_attributes['Col']; me.color_attributes.render_color_index = 0
            me.materials.clear(); me.materials.append(m)
        bpy.ops.object.select_all(action='DESELECT')
        for o in objs: o.select_set(True)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', use_selection=True, export_yup=True, export_lights=True, export_vertex_color='ACTIVE', export_all_vertex_colors=False, export_image_format='JPEG', export_image_quality=88, export_apply=False,
                                  export_draco_mesh_compression_enable=True, export_draco_mesh_compression_level=6, export_draco_position_quantization=16, export_draco_normal_quantization=8, export_draco_texcoord_quantization=14, export_draco_color_quantization=8)
    print('glb', path, round(os.path.getsize(path) / 1e6, 2), 'MB')


def orbit(d, n, a, b):
    """300 degrees round the pair, from the plaza's left round the front to the back"""
    os.makedirs(d, exist_ok=True)
    for i in range(a, min(b, n)):
        t = i / (n - 1); e = t * t * (3 - 2 * t) * .35 + t * .65; q = math.radians(-120 + 300 * e); R = 26.0 - 3.5 * math.cos(2 * q); p = Vector((-.3 + R * math.sin(q), 49.4 - R * math.cos(q), 6.2 + 3.2 * math.sin(math.pi * t + .4) ** 2 + 2.0 * t)); g = Vector((-.3, 49.4, 4.0))
        f = os.path.join(d, f'{i:04d}.png')
        if not os.path.exists(f): kit.shot(f, kit.view_camera(p, g, 30), (960, 540), 1, 18)


def main():
    a = args(); kit.new_scene()
    c = bpy.data.collections.new('end_houses'); bpy.context.scene.collection.children.link(c); objs = build(c, '--glb' in a)
    print('pieces:', len(objs), 'objects,', sum(len(o.data.polygons) for o in objs if o.type == 'MESH'), 'faces')
    if '--glb' in a: export(os.path.abspath(opt(a, '--glb')), objs); return
    if '--render' in a or '--orbit' in a:
        s = bpy.data.collections.new('stage'); bpy.context.scene.collection.children.link(s); stage(s); dusk()
        if '--orbit' in a: orbit(opt(a, '--orbit'), int(opt(a, '--frames', '120')), int(opt(a, '--from', '0')), int(opt(a, '--to', '9999'))); return
        render(opt(a, '--render'), opt(a, '--views', 'front,close,study,back,window_angle,room,views').split(','), float(opt(a, '--quality', '1')), int(opt(a, '--samples', '64')))


if __name__ == '__main__': main()
