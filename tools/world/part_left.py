#!/usr/bin/env python3
"""The street's LEFT side as 3D geometry (camera projection mapping): every front, roof, eave, sign, machine, tree crown
and figure left of column ~504, from the sidewalk up into the sky, at its measured depth, its edges on the painting's.

    blender -b -P tools/world/part_left.py                     builds the region, writes assets/world_parts/left.glb
    blender -b -P tools/world/part_left.py -- --proof DIR      also the proof: the object-ID render from the painting's
                                                               camera, its edges on poster_settled (x3), the edge-match
                                                               numbers, and renders of the projected painting from eyes
                                                               moved +-0.11 m sideways and +-0.06 m up and down (images
                                                               and numbers in DIR; nothing in the repository)

The camera (tools/zombie_sol.py, camera B; not pitched: the horizon is the vanishing point's row): principal point
(700, 615) from the image's top left (1456 x 816), f = 959.5 px, the eye 1.41 m over the road, the sidewalks 0.15 m up.
A point X m right of the eye's line, D m ahead, Y m up is seen at column 700 + f X / D, row 615 - f (Y - 1.41) / D.

The contract: glTF binary, metres, y up, the eye at (0, 1.41, 0) looking along -Z (Blender: x = X, y = D, z = Y, the
exporter's +Y up turns it), one mesh per object named left_*, extras {"kind": "solid" | "card" | "backdrop"}.

How each thing is made. Nothing natural is drawn by code: every outline that is not a straight line of a building
comes from the painting's own pixels (the street layer's alpha against the sky, the poster's pixels against the sky for
Kirua and the snow, tools/src/left_tree_mask.png for the big tree): a mask is traced along its pixels' edges, simplified
within PX_TOL px, and laid back on the object's plane through the painting's camera, so its edge is on the painting's
edge by construction. A front is a plane parallel to the street (its X, from its feet: zombie_sol.py), an end wall, a
machine's face or a card is a plane facing the eye (its D); each is given its thickness away from the eye or into the
house. The straight edges (corners, sills, the canopy) are the measured pixels below (PX), each back-projected.
Needs Blender 5.3 (its numpy, mathutils, the glTF exporter). Same bytes each run.
"""
import os
import sys
import math
import json
from collections import deque, defaultdict

import numpy as np

try:
    import bpy
    import bmesh
    from mathutils import Vector, geometry
except ImportError:                                    # (the masks alone can be checked outside Blender)
    bpy = None

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
A = lambda p: os.path.join(ROOT, 'assets', p)
OUT = A(os.path.join('world_parts', 'left.glb'))

# ---- the camera (tools/zombie_sol.py, B)
W, H = 1456, 816
F, CX, CY, EYE, TR = 959.5, 700.0, 615.0, 1.41, 0.15
PX_TOL = 0.6                                           # a traced outline stays within this many px of the pixels' edge
X_LIMIT = 504                                          # the region: columns left of this (the oden's corner)


def sx(X, D):
    return CX + F * X / D


def sy(Y, D):
    return CY - F * (Y - EYE) / D


def on_X(x, y, X):
    """the point seen at pixel (x, y) on the plane parallel to the street at X: (X, D, Y)"""
    D = F * X / (x - CX)
    return (X, D, EYE + (CY - y) * D / F)


def on_D(x, y, D):
    """the point seen at pixel (x, y) on the plane facing the eye at depth D"""
    return ((x - CX) * D / F, D, EYE + (CY - y) * D / F)


def D_at(x, X):
    """the depth where the plane at X is seen at column x"""
    return F * X / (x - CX)


def row_ground(D, G=TR):
    return CY + F * (EYE - G) / D


# ---------------------------------------------------------------- the measurements (scene px, metres)
# the fronts' planes (X, from their feet: zombie_sol.py's PEINT; the upper walls from tools/left_eaves.py's eaves)
X_DOJO = -5.52                     # the dojo's ground floor (its sill: (0, 775), (103, 750))
X_DOJO_UP = -5.09                  # its upper floor (under its eave: left_eaves D['xw'])
X_KIRUA = -5.35                    # Kirua's house over the drinks machines (the brief, 5.35 m)
X_DAGASHI = -5.40                  # the dagashi-ya's front under it (its feet (140, 745), (225, 728))
X_ODEN = -5.00                     # the oden's front (its feet (405, 676) .. (500, 666))
D_DOJO_POST = D_at(107.5, X_DOJO)  # the dojo's corner post (tools/dojo_gap.py: 8.91 m on 5.5)
D_K_NEAR = D_at(158.0, X_KIRUA)    # Kirua's house, its near corner upstairs (column 158) ...
D_K_FAR = D_at(325.5, X_KIRUA)     # ... and its far corner (325.5): 13.7 m
D_GAP_WALL = D_K_NEAR              # Kirua's near end wall, face on, seen in the gap and over the dojo's roof
D_TREE = 6.8                       # the big tree's crown (its trunk off the frame)
D_MACH = 11.3                      # the drinks machines' faces (their feet)
D_CHERRY = 16.0                    # the tree behind them, in the alley before the oden
D_KIRUA_FIG = 14.0                 # Kirua on his roof's far corner
D_ODEN_NEAR = D_at(398.0, X_ODEN)  # the oden's near end wall (the alcove's back wall, its floor on row 690: 16.1 m)
D_ODEN_FAR = D_at(504.0, X_ODEN)   # its corner (the region's edge)
D_NEAR = 5.6                       # the left fronts start this near (off the frame's edge: the moved eyes see them)

# the eaves (tools/left_eaves.py: the disc tops on the ray s_top, X the eave's front)
K_EAVE = dict(X=-4.80, s_top=1.110, D0=F * 4.80 / (CX - 200.0), D1=D_K_FAR + 0.35)
K_EAVE['ytop'] = EYE + K_EAVE['s_top'] * 4.80       # 6.738
K_EAVE['ybot'] = K_EAVE['ytop'] - 0.06 - 0.075 - 0.045   # the gutter's bottom (6.558)
K_WALL_TOP = EYE + 0.983 * 5.35                         # the front's top under the soffit (the painter's ray s 0.983)
D_EAVE = dict(X=-4.83, s_top=1.134, D1=F * 4.83 / (CX - 183.5))
D_EAVE['ytop'] = EYE + D_EAVE['s_top'] * 4.83           # 6.887
D_EAVE['ybot'] = D_EAVE['ytop'] - 0.18                  # 6.707
PITCH = math.tan(math.radians(25.0))                    # the roofs' slope behind their eaves (out of the eye's sight)

KIND = {}                                               # name -> kind (glTF extras)


# ---------------------------------------------------------------- images
def load_rgba(name):
    """an image of assets/ as float32 (H, W, 4), row 0 at the top"""
    path = A(name)
    if bpy is not None:
        img = bpy.data.images.load(path, check_existing=True)
        img.colorspace_settings.name = 'Non-Color'
        a = np.empty(img.size[0] * img.size[1] * 4, np.float32)
        img.pixels.foreach_get(a)
        a = a.reshape(img.size[1], img.size[0], 4)[::-1]
        bpy.data.images.remove(img)
        return a.copy()
    from PIL import Image
    return np.asarray(Image.open(path).convert('RGBA'), np.float32) / 255.0


def load_mask_png(rel):
    path = os.path.join(ROOT, rel)
    if bpy is not None:
        img = bpy.data.images.load(path, check_existing=True)
        img.colorspace_settings.name = 'Non-Color'
        a = np.empty(img.size[0] * img.size[1] * 4, np.float32)
        img.pixels.foreach_get(a)
        a = a.reshape(img.size[1], img.size[0], 4)[::-1]
        bpy.data.images.remove(img)
        return a[..., 0] > 0.5
    from PIL import Image
    return np.asarray(Image.open(path).convert('L')) > 127


def poly_mask(pts, shape=(H, W)):
    """the pixels whose centres are inside the polygon (scene px)"""
    m = np.zeros(shape, bool)
    P = np.asarray(pts, float)
    ys = np.arange(shape[0]) + 0.5
    x0, y0 = P[:, 0], P[:, 1]
    x1, y1 = np.roll(x0, -1), np.roll(y0, -1)
    for r, yc in enumerate(ys):
        c = (y0 > yc) != (y1 > yc)
        if not c.any():
            continue
        xs = np.sort(x0[c] + (yc - y0[c]) * (x1[c] - x0[c]) / (y1[c] - y0[c]))
        for a, b in zip(xs[0::2], xs[1::2]):
            i0, i1 = int(math.ceil(a - 0.5)), int(math.floor(b - 0.5))
            i0, i1 = max(i0, 0), min(i1, shape[1] - 1)
            if i1 >= i0:
                m[r, i0:i1 + 1] = True
    return m


def components(mask):
    """4-connected labels of a mask: (labels, sizes)"""
    lab = np.zeros(mask.shape, np.int32)
    sizes = [0]
    h, w = mask.shape
    for r, c in zip(*np.nonzero(mask)):
        if lab[r, c]:
            continue
        n = len(sizes)
        lab[r, c] = n
        q = deque([(r, c)])
        k = 0
        while q:
            a, b = q.popleft()
            k += 1
            for da, db in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                u, v = a + da, b + db
                if 0 <= u < h and 0 <= v < w and mask[u, v] and not lab[u, v]:
                    lab[u, v] = n
                    q.append((u, v))
        sizes.append(k)
    return lab, np.array(sizes)


def clean(mask, min_area=12, max_hole=40):
    """drops specks, fills small holes (a card's outline is its outer edge and its large gaps)"""
    lab, sz = components(mask)
    keep = sz >= min_area
    keep[0] = False
    m = keep[lab]
    inv = ~m
    lab, sz = components(inv)
    border = set(np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]])))
    small = (sz <= max_hole)
    small[0] = False
    for b in border:
        small[b] = False
    m |= small[lab]
    return m


# ---------------------------------------------------------------- outlines
def trace(mask):
    """the mask's outlines along its pixels' edges: loops of pixel-corner points (x, y), the region on their right"""
    m = np.pad(mask, 1)
    out = defaultdict(list)
    r, c = np.nonzero(m[1:-1, 1:-1])
    for rr, cc in zip(r, c):
        R, C = rr + 1, cc + 1
        if not m[R - 1, C]:
            out[(cc, rr)].append((cc + 1, rr))
        if not m[R, C + 1]:
            out[(cc + 1, rr)].append((cc + 1, rr + 1))
        if not m[R + 1, C]:
            out[(cc + 1, rr + 1)].append((cc, rr + 1))
        if not m[R, C - 1]:
            out[(cc, rr + 1)].append((cc, rr))
    loops = []
    for start in sorted(out):
        while out[start]:
            loop = [start]
            prev = start
            cur = out[start].pop(0)
            while cur != start:
                loop.append(cur)
                cand = out[cur]
                d = (cur[0] - prev[0], cur[1] - prev[1])
                if len(cand) > 1:                      # (a pinch: turn right, toward the region, keeping pixels apart)
                    right = (-d[1], d[0])
                    pick = [n for n in cand if (n[0] - cur[0], n[1] - cur[1]) == right]
                    nxt = pick[0] if pick else cand[0]
                    cand.remove(nxt)
                else:
                    nxt = cand.pop()
                prev, cur = cur, nxt
            loops.append(loop)
    return loops


def simplify(loop, tol=PX_TOL):
    """Douglas-Peucker on a closed loop (corners kept where the outline turns more than tol)"""
    P = np.array(loop, float)
    n = len(P)
    if n < 4:
        return P
    # (start at the point farthest from the first one, so the loop's split is stable)
    i0 = 0
    i1 = int(np.argmax(((P - P[0]) ** 2).sum(1)))

    def dp(a, b):
        idx = np.arange(a, b + 1) % n if b >= a else np.r_[np.arange(a, n), np.arange(0, b + 1)]
        pts = P[idx]
        s, e = pts[0], pts[-1]
        v = e - s
        L = math.hypot(*v)
        if L < 1e-9:
            d = np.hypot(*(pts - s).T)
        else:
            d = np.abs(v[0] * (pts[:, 1] - s[1]) - v[1] * (pts[:, 0] - s[0])) / L
        k = int(np.argmax(d))
        if d[k] > tol and len(pts) > 2:
            m = idx[k]
            return dp(a, m)[:-1] + dp(m, b)
        return [a, b]
    sys.setrecursionlimit(100000)
    keep = dp(i0, i1)[:-1] + dp(i1, n + i0 if i1 > i0 else i0)[:-1]
    keep = [k % n for k in keep]
    out = []
    for k in keep:
        if not out or out[-1] != k:
            out.append(k)
    return P[out]


def area(P):
    x, y = P[:, 0], P[:, 1]
    return 0.5 * float(np.dot(x, np.roll(y, -1)) - np.dot(np.roll(x, -1), y))


# ---------------------------------------------------------------- meshes
def new_object(name, verts, faces, kind):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(map(float, v)) for v in verts], [], [tuple(f) for f in faces])
    me.validate()
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    ob['kind'] = kind
    KIND[name] = kind
    return ob


def tess(loops2d):
    """triangles of the polygon with holes (lists of 2D points): (points, triangles)"""
    vl = [[Vector((float(x), float(y), 0.0)) for x, y in L] for L in loops2d]
    tris = geometry.tessellate_polygon(vl)
    pts = [p for L in loops2d for p in L]
    return pts, tris


def prism_px(name, loops, lift, offset, kind='solid'):
    """a slab whose face toward the eye is the image region bounded by `loops` (scene px) laid on a plane by `lift`
    ((x, y) -> (X, D, Y)), its back face moved by `offset` (X, D, Y); sides along every outline"""
    loops = [np.asarray(L, float) for L in loops if len(L) >= 3]
    if not loops:
        return None
    pts, tris = tess(loops)
    front = [lift(x, y) for x, y in pts]
    n = len(front)
    off = np.asarray(offset, float)
    verts = [tuple(v) for v in front] + [tuple(np.asarray(v) + off) for v in front]
    faces = []
    for a, b, c in tris:
        faces.append((a, b, c))
        if np.any(off):
            faces.append((c + n, b + n, a + n))
    if np.any(off):
        k = 0
        for L in loops:
            m = len(L)
            for i in range(m):
                a, b = k + i, k + (i + 1) % m
                faces.append((a, b, b + n, a + n))
            k += m
    return new_object(name, verts, faces, kind)


def mask_loops(mask, min_area=3.0):
    loops = []
    for L in trace(mask):
        P = simplify(L)
        if len(P) >= 3 and abs(area(P)) >= min_area:
            loops.append(P)
    return loops


def card(name, mask, D, thick=0.0, kind='card'):
    """a cut-out facing the eye at depth D, its outline the mask's"""
    return prism_px(name, mask_loops(mask), lambda x, y: on_D(x, y, D), (0, thick, 0), kind)


def street_slab(name, mask, X, thick, kind='solid'):
    """a cut-out on the plane parallel to the street at X, `thick` into the house (toward -X)"""
    return prism_px(name, mask_loops(mask), lambda x, y: on_X(x, y, X), (-thick, 0, 0), kind)


def box(name, X0, X1, D0, D1, Y0, Y1, kind='solid'):
    v = [(X0, D0, Y0), (X1, D0, Y0), (X1, D1, Y0), (X0, D1, Y0),
         (X0, D0, Y1), (X1, D0, Y1), (X1, D1, Y1), (X0, D1, Y1)]
    f = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    return new_object(name, v, f, kind)


def section_along(name, sec, D0, D1, kind='solid'):
    """a prism along the street: its cross-section `sec` [(X, Y), ...] (convex or not, one loop) from D0 to D1"""
    pts, tris = tess([sec])
    n = len(sec)
    verts = [(X, D0, Y) for X, Y in sec] + [(X, D1, Y) for X, Y in sec]
    faces = [tuple(t) for t in tris] + [(c + n, b + n, a + n) for a, b, c in tris]
    for i in range(n):
        j = (i + 1) % n
        faces.append((i, j, j + n, i + n))
    return new_object(name, verts, faces, kind)


def section_across(name, sec, X0, X1, kind='solid'):
    """a prism across the street: its section [(D, Y), ...] from X0 to X1"""
    pts, tris = tess([sec])
    n = len(sec)
    verts = [(X0, D, Y) for D, Y in sec] + [(X1, D, Y) for D, Y in sec]
    faces = [tuple(t) for t in tris] + [(c + n, b + n, a + n) for a, b, c in tris]
    for i in range(n):
        j = (i + 1) % n
        faces.append((i, j, j + n, i + n))
    return new_object(name, verts, faces, kind)


def cylinder(name, X, D, Y0, Y1, r, n=8, kind='solid'):
    v = []
    for k in range(n):
        a = 2 * math.pi * k / n
        v.append((X + r * math.cos(a), D + r * math.sin(a), Y0))
    for k in range(n):
        a = 2 * math.pi * k / n
        v.append((X + r * math.cos(a), D + r * math.sin(a), Y1))
    f = [tuple(range(n - 1, -1, -1)), tuple(range(n, 2 * n))]
    for k in range(n):
        j = (k + 1) % n
        f.append((k, j, j + n, k + n))
    return new_object(name, v, f, kind)


# ---------------------------------------------------------------- the masks from the painting
def painting_masks():
    city = load_rgba('layer_city_off.webp')
    poster = load_rgba('poster_settled.webp')[..., :3]
    snowp = load_rgba('poster_snow_settled.webp')[..., :3]
    opaque = city[..., 3] >= 0.5                         # the street layer against the sky
    sky = ~opaque
    # Kirua (a sprite of the street, not in its layer): the poster's pixels unlike their row's sky, in the sky
    kir = np.zeros((H, W), bool)
    x0, y0, x1, y1 = 285, 130, 360, 228
    for y in range(y0, y1):
        ref = np.median(poster[y, 365:420], 0)
        d = np.abs(poster[y, x0:x1] - ref).sum(-1) * 255
        kir[y, x0:x1] = (d > 40) & sky[y, x0:x1]
    kir = clean(kir, 20, 20)
    # the snow caps that rise into the sky on a snow day (brighter than the plain poster there)
    ds = np.abs(snowp - poster).sum(-1) * 255
    snow = sky & (ds > 60) & (snowp.sum(-1) > poster.sum(-1)) & ~kir
    snow[:, X_LIMIT:] = False
    tree = load_mask_png('tools/src/left_tree_mask.png')
    return dict(opaque=opaque, sky=sky, kirua=kir, snow=snow, tree=tree, poster=poster)


# ---------------------------------------------------------------- the region
def build():
    M = painting_masks()
    op = M['opaque']

    # -- the dojo (the far left): its ground floor on its sill's plane, its upper floor under its eave, its eave
    box('left_dojo_ground', X_DOJO, X_DOJO - 4.0, D_NEAR, D_DOJO_POST, TR, 2.95)
    D_DOJO_UP_END = D_at(131.5, X_DOJO_UP)              # (its upper wall's corner, x 131)
    box('left_dojo_upper', X_DOJO_UP, X_DOJO - 4.0, D_NEAR, D_DOJO_UP_END, 2.95, D_EAVE['ybot'])
    e = D_EAVE
    section_along('left_dojo_eave', [(e['X'], e['ybot']), (X_DOJO_UP - 0.01, e['ybot']), (X_DOJO - 4.0, e['ybot']),
                                     (X_DOJO - 4.0, e['ytop'] + PITCH * (abs(X_DOJO - 4.0) - abs(e['X']))),
                                     (e['X'], e['ytop'])], D_NEAR, e['D1'])
    # the dojo's noren and its standing sign 心源流, proud of its front
    nor = poly_mask([(0, 468), (82, 468), (82, 541), (0, 541)])
    street_slab('left_dojo_noren', nor, X_DOJO + 0.06, 0.05, 'card')
    sg = poly_mask([(86, 476), (101, 476), (101, 608), (86, 608)])
    street_slab('left_dojo_signboard', sg, X_DOJO + 0.05, 0.05, 'card')

    # -- the gap between the dojo and the dagashi-ya: Kirua's house's end wall, face on (tools/dojo_gap.py)
    gx0 = on_D(107.5, 0, D_GAP_WALL)[0]
    box('left_gap_wall', X_DOJO - 3.0, X_KIRUA, D_GAP_WALL, D_GAP_WALL + 0.2, TR, K_WALL_TOP)

    # -- Kirua's house: the dagashi-ya under it, its upper floor, its eave and hipped roof, its downpipe, the screen
    D_DAG0 = D_at(132.0, X_DAGASHI)
    box('left_dagashi_front', X_DAGASHI, X_KIRUA - 4.0, D_DAG0, D_at(227.0, X_DAGASHI), TR, 2.82)
    box('left_kirua_house', X_KIRUA, X_KIRUA - 4.0, D_K_NEAR, D_K_FAR, 2.82, K_WALL_TOP)
    box('left_kirua_ground_back', X_KIRUA - 0.6, X_KIRUA - 4.0, D_at(227.0, X_DAGASHI), D_K_FAR, TR, 2.82)
    k = K_EAVE
    # its eave's front face: the painting's own silhouette against the sky (the tiles' ends, the gutter), on X 4.80
    band = poly_mask([(196, 615 - 1.22 * (CX - 196)), (380, 615 - 1.22 * (CX - 380)), (380, 270), (196, 75)])
    band &= op
    band &= ~poly_mask([(0, 0), (190, 0), (190, 56), (0, 56)])
    street_slab('left_kirua_eave', band, k['X'], abs(X_KIRUA - k['X']) + 0.05)
    xr = X_KIRUA - 4.0
    section_along('left_kirua_roof', [(k['X'] - 0.02, k['ytop'] - 0.02), (xr, k['ytop'] + PITCH * (abs(xr) - 4.8)),
                                      (xr, k['ytop'] - 0.15), (X_KIRUA, k['ytop'] - 0.15)], k['D0'], k['D1'])
    # the near hip's level eave (x 140..200, its row on the painting), face on at its corner
    ret = poly_mask([(138, 54), (205, 54), (205, 80), (138, 80)]) & op
    card('left_kirua_eave_return', ret, k['D0'], 0.5, 'solid')
    cylinder('left_kirua_downpipe', -5.20, F * 5.20 / (CX - 328.5), 1.0, 6.25, 0.034)
    scr = poly_mask([(237, 417), (328, 417), (328, 541), (237, 541)])
    street_slab('left_kirua_screen', scr, X_KIRUA + 0.10, 0.10)
    dag = poly_mask([(148, 488), (228, 488), (228, 536), (148, 536)])
    street_slab('left_dagashi_sign', dag, X_DAGASHI + 0.05, 0.05)

    # -- the drinks corner: the canopy over the machines (a lean-to off the house's front), the machines face on
    Dc = D_at(230.0, X_KIRUA)
    wall = on_D(230, 536, Dc)
    tip_t = on_D(300, 548, Dc)
    tip_b = on_D(300, 578, Dc)
    section_along('left_drinks_canopy', [(X_KIRUA - 0.2, wall[2]), (X_KIRUA, wall[2]), (tip_t[0], tip_t[2]),
                                         (tip_b[0], tip_b[2]), (X_KIRUA, tip_b[2] + 0.1)], Dc, F * abs(tip_t[0]) / (CX - 383.0))
    mach = poly_mask([(227, 577), (346, 577), (346, 724), (227, 724)])
    card('left_drinks_machines', mach, D_MACH, 0.75, 'solid')

    # -- the oden: its near end wall (the alcove's back), its front, its roof; its lantern, noren and sign box
    top = 3.66
    box('left_oden_house', X_ODEN, X_ODEN - 4.0, D_ODEN_NEAR, D_ODEN_FAR + 0.3, TR, top)
    section_along('left_oden_roof', [(X_ODEN + 0.4, top), (X_ODEN - 4.0, top), (X_ODEN - 4.0, top + PITCH * 4.4)],
                  D_ODEN_NEAR - 0.2, D_ODEN_FAR + 0.3)
    lan = poly_mask([(400, 539), (419, 539), (419, 567), (400, 567)])
    card('left_oden_lantern', lan, D_at(410.0, X_ODEN + 0.5), 0.3, 'solid')
    sign = poly_mask([(478, 484), (506, 484), (506, 533), (478, 533)])
    card('left_oden_signbox', sign, D_at(492.0, X_ODEN + 0.6), 0.12, 'solid')

    # -- the trees and Kirua: cut-outs at their depths, their outlines the painting's
    card('left_tree_big', clean(M['tree'], 30, 60), D_TREE)
    cher = poly_mask([(326, 378), (472, 378), (472, 486), (430, 506), (400, 532), (330, 548), (326, 548)]) & op
    card('left_tree_cherry', clean(cher, 30, 60), D_CHERRY)
    card('left_kirua_figure', M['kirua'], D_KIRUA_FIG)
    # (the snow caps of a snow day: on their eaves' planes or the cherry's)
    sn = clean(M['snow'], 4, 10)
    kcap = sn & poly_mask([(130, 40), (390, 40), (390, 275), (130, 275)])
    street_slab('left_snow_kirua_eave', kcap, k['X'] - 0.01, 0.3, 'card')
    ccap = sn & poly_mask([(326, 370), (500, 370), (500, 500), (326, 500)])
    card('left_snow_cherry', ccap, D_CHERRY - 0.05)
    dcap = sn & poly_mask([(90, 0), (200, 0), (200, 40), (90, 40)])
    street_slab('left_snow_dojo_eave', dcap, D_EAVE['X'] - 0.01, 0.3, 'card')


# ---------------------------------------------------------------- the proof (--proof DIR: nothing in the repository)
PROOF_EYES = [('center', 0.0, 0.0), ('left', -0.11, 0.0), ('right', 0.11, 0.0), ('up', 0.0, 0.06), ('down', 0.0, -0.06)]
D_KEEP = 8.89                      # the moved eyes keep the plane at the pole's depth fixed (an off-axis window)


def camera(dx=0.0, dy=0.0):
    """the painting's camera, or an eye moved by (dx, dy) m with its frame shifted so the plane at D_KEEP stays put"""
    cam = bpy.data.objects.get('proof_cam')
    if cam is None:
        cam = bpy.data.objects.new('proof_cam', bpy.data.cameras.new('proof_cam'))
        bpy.context.scene.collection.objects.link(cam)
    c = cam.data
    c.sensor_fit = 'HORIZONTAL'
    c.sensor_width = 36.0
    c.lens = F * 36.0 / W
    c.clip_start, c.clip_end = 0.05, 2000.0
    cx = CX + F * dx / D_KEEP
    cy = CY - F * dy / D_KEEP
    c.shift_x = (W / 2.0 - cx) / W
    c.shift_y = (cy - H / 2.0) / W
    cam.location = (dx, 0.0, EYE + dy)
    cam.rotation_euler = (math.pi / 2, 0.0, 0.0)          # (looking along +y, z up)
    bpy.context.scene.camera = cam
    return cam


def setup_render(sc):
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = 1
    sc.cycles.use_denoising = False
    sc.cycles.max_bounces = 0
    sc.cycles.filter_width = 0.01
    sc.cycles.seed = 0
    sc.render.resolution_x, sc.render.resolution_y = W, H
    sc.render.resolution_percentage = 100
    sc.render.film_transparent = False
    sc.view_settings.view_transform = 'Standard'
    sc.view_settings.look = 'None'
    sc.view_settings.exposure = 0.0
    sc.view_settings.gamma = 1.0
    if sc.world is None:
        sc.world = bpy.data.worlds.new('proof_world')
    sc.world.use_nodes = True
    bg = sc.world.node_tree.nodes.get('Background')
    bg.inputs[0].default_value = (0, 0, 0, 1)


def emission_material(name, build_color):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    em = nt.nodes.new('ShaderNodeEmission')
    em.inputs['Strength'].default_value = 1.0
    nt.links.new(em.outputs[0], out.inputs['Surface'])
    build_color(nt, em.inputs['Color'])
    return mat


def assign(mat_for):
    for ob in bpy.context.scene.objects:
        if ob.type != 'MESH':
            continue
        ob.data.materials.clear()
        ob.data.materials.append(mat_for(ob))


def render_exr(path):
    sc = bpy.context.scene
    sc.render.image_settings.file_format = 'OPEN_EXR'
    sc.render.image_settings.color_depth = '32'
    sc.render.image_settings.exr_codec = 'ZIP'
    sc.view_settings.view_transform = 'Raw' if 'Raw' in [t.identifier for t in
                                                          type(sc.view_settings).bl_rna.properties['view_transform'].enum_items] else 'Standard'
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    img = bpy.data.images.load(path)
    a = np.empty(img.size[0] * img.size[1] * 4, np.float32)
    img.pixels.foreach_get(a)
    a = a.reshape(img.size[1], img.size[0], 4)[::-1].copy()
    bpy.data.images.remove(img)
    sc.view_settings.view_transform = 'Standard'
    return a


def render_png(path):
    sc = bpy.context.scene
    sc.render.image_settings.file_format = 'PNG'
    sc.render.image_settings.color_mode = 'RGB'
    sc.render.image_settings.color_depth = '8'
    sc.view_settings.view_transform = 'Standard'
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)


def save_png(path, rgb):
    """rgb: uint8 (h, w, 3), row 0 at the top"""
    h, w = rgb.shape[:2]
    img = bpy.data.images.new(os.path.basename(path), w, h, alpha=False)
    a = np.concatenate([rgb[::-1].astype(np.float32) / 255.0, np.ones((h, w, 1), np.float32)], -1)
    img.pixels.foreach_set(a.ravel())
    img.filepath_raw = path
    img.file_format = 'PNG'
    img.save()
    bpy.data.images.remove(img)


def id_and_pos(names, dx, dy, tmp):
    """per pixel: the object's index (0: nothing) and the world point seen (from the eye moved by dx, dy)"""
    camera(dx, dy)
    idx = {n: i + 1 for i, n in enumerate(names)}

    def mat_id(ob):
        i = idx[ob.name]
        return emission_material('id_%d' % i, lambda nt, inp: inp.__setattr__('default_value', (i / 1024.0, 0, 0, 1)))
    assign(mat_id)
    a = render_exr(os.path.join(tmp, 'id.exr'))
    ids = np.rint(a[..., 0] * 1024.0).astype(np.int32)

    def pos(nt, inp):
        g = nt.nodes.new('ShaderNodeNewGeometry')
        add = nt.nodes.new('ShaderNodeVectorMath')
        add.operation = 'ADD'
        add.inputs[1].default_value = (100.0, 100.0, 100.0)
        nt.links.new(g.outputs['Position'], add.inputs[0])
        nt.links.new(add.outputs[0], inp)
    pm = emission_material('pos', pos)
    assign(lambda ob: pm)
    p = render_exr(os.path.join(tmp, 'pos.exr'))[..., :3] - 100.0
    return ids, p


def projected(path, dx, dy):
    """the painting (poster_settled) projected from the painting's camera onto the region, seen from the moved eye"""
    camera(dx, dy)
    img = bpy.data.images.load(A('poster_settled.webp'), check_existing=True)

    def proj(nt, inp):
        g = nt.nodes.new('ShaderNodeNewGeometry')
        sep = nt.nodes.new('ShaderNodeSeparateXYZ')
        nt.links.new(g.outputs['Position'], sep.inputs[0])
        def m(op, a, b):
            n = nt.nodes.new('ShaderNodeMath')
            n.operation = op
            for k, v in enumerate((a, b)):
                if isinstance(v, (int, float)):
                    n.inputs[k].default_value = v
                else:
                    nt.links.new(v, n.inputs[k])
            return n.outputs[0]
        # u = (CX + F X / D) / W ; v = 1 - (CY - F (Z - EYE) / D) / H
        u = m('DIVIDE', m('ADD', m('MULTIPLY', m('DIVIDE', sep.outputs[0], sep.outputs[1]), F), CX), W)
        v = m('SUBTRACT', 1.0, m('DIVIDE', m('SUBTRACT', CY, m('MULTIPLY', m('DIVIDE', m('SUBTRACT', sep.outputs[2], EYE),
                                                                                   sep.outputs[1]), F)), H))
        comb = nt.nodes.new('ShaderNodeCombineXYZ')
        nt.links.new(u, comb.inputs[0])
        nt.links.new(v, comb.inputs[1])
        tex = nt.nodes.new('ShaderNodeTexImage')
        tex.image = img
        tex.interpolation = 'Closest'
        tex.extension = 'CLIP'
        nt.links.new(comb.outputs[0], tex.inputs[0])
        nt.links.new(tex.outputs[0], inp)
    pm = emission_material('proj', proj)
    assign(lambda ob: pm)
    render_png(path)


def dilate(m, r):
    out = m.copy()
    for _ in range(r):
        o = out.copy()
        o[1:] |= out[:-1]; o[:-1] |= out[1:]; o[:, 1:] |= out[:, :-1]; o[:, :-1] |= out[:, 1:]
        out = o
    return out


def edges_of_labels(lab):
    """pixels beside a change of label (right or below), both sides"""
    e = np.zeros(lab.shape, bool)
    h = lab[:, 1:] != lab[:, :-1]
    v = lab[1:] != lab[:-1]
    e[:, 1:] |= h; e[:, :-1] |= h; e[1:] |= v; e[:-1] |= v
    return e


def edges_of_image(rgb, t):
    """pixels beside a strong step of colour (sum of |dRGB| over 0..765 above t)"""
    e = np.zeros(rgb.shape[:2], bool)
    h = np.abs(rgb[:, 1:] - rgb[:, :-1]).sum(-1) * 255 > t
    v = np.abs(rgb[1:] - rgb[:-1]).sum(-1) * 255 > t
    e[:, 1:] |= h; e[:, :-1] |= h; e[1:] |= v; e[:-1] |= v
    return e


def proof(out):
    os.makedirs(out, exist_ok=True)
    tmp = os.path.join(out, 'tmp')
    os.makedirs(tmp, exist_ok=True)
    sc = bpy.context.scene
    setup_render(sc)
    names = sorted(KIND)
    M = painting_masks()
    poster = M['poster']
    ids, pos = id_and_pos(names, 0.0, 0.0, tmp)
    ours = ids > 0
    region = dilate(ours, 2)
    region[:, X_LIMIT + 2:] = False
    medge = edges_of_labels(ids) & region
    pedge = edges_of_image(poster, 60.0) & region
    # (the sky's edge: the street layer's alpha and Kirua, where the left side meets the sky)
    skylab = (M['opaque'] | M['kirua']).astype(np.int32)
    sedge = edges_of_labels(skylab)
    sedge[:, X_LIMIT:] = False
    sedge[:, :2] = False
    m1, p1 = dilate(medge, 1), dilate(pedge, 1)
    res = {}
    res['sky_edge_px'] = int(sedge.sum())
    res['sky_edge_within_1px'] = round(float((sedge & m1).sum()) / max(1, sedge.sum()), 4)
    res['painting_edges_px'] = int(pedge.sum())
    res['painting_edges_within_1px_of_model'] = round(float((pedge & m1).sum()) / max(1, pedge.sum()), 4)
    res['model_edges_px'] = int(medge.sum())
    res['model_edges_within_1px_of_painting'] = round(float((medge & p1).sum()) / max(1, medge.sum()), 4)
    # the worst: model edges more than 2 px from any strong edge of the painting, grouped
    bad = medge & ~dilate(pedge, 2)
    lab, sz = components(dilate(bad, 1))
    worst = []
    for i in np.argsort(-sz)[:15]:
        if i == 0 or sz[i] < 6:
            continue
        r, c = np.nonzero(lab == i)
        objs = sorted({names[j - 1] for j in np.unique(ids[r, c]) if j > 0})
        worst.append(dict(px=int(sz[i]), box=[int(c.min()), int(r.min()), int(c.max()), int(r.max())], objects=objs))
    res['worst_model_edges'] = worst
    missed = sedge & ~m1
    lab, sz = components(dilate(missed, 1))
    res['worst_sky_misses'] = [dict(px=int(sz[i]), box=[int(np.nonzero(lab == i)[1].min()), int(np.nonzero(lab == i)[0].min()),
                                                          int(np.nonzero(lab == i)[1].max()), int(np.nonzero(lab == i)[0].max())])
                               for i in np.argsort(-sz)[:10] if i and sz[i] >= 3]
    # the overlay, x3 (the poster, the model's edges cyan, those far from the painting's red, missed sky edges yellow)
    k = 3
    base = (poster * 255).astype(np.uint8)[:, :560]
    big = np.repeat(np.repeat(base, k, 0), k, 1).copy()
    hz = ids[:, 1:560] != ids[:, :559]
    vt = ids[1:, :560] != ids[:-1, :560]
    for (yy, xx) in zip(*np.nonzero(hz)):
        col = (255, 40, 40) if bad[yy, xx] or bad[yy, xx + 1] else (0, 255, 255)
        big[yy * k:(yy + 1) * k, (xx + 1) * k] = col
    for (yy, xx) in zip(*np.nonzero(vt)):
        col = (255, 40, 40) if bad[yy, xx] or bad[yy + 1, xx] else (0, 255, 255)
        big[(yy + 1) * k, xx * k:(xx + 1) * k] = col
    for (yy, xx) in zip(*np.nonzero(missed[:, :560])):
        big[yy * k + 1, xx * k + 1] = (255, 255, 0)
    save_png(os.path.join(out, 'overlay_x3.png'), big)
    # the ID image itself (colours by object)
    rng = np.random.RandomState(7)
    pal = rng.randint(40, 255, (len(names) + 1, 3)).astype(np.uint8)
    pal[0] = 0
    save_png(os.path.join(out, 'ids.png'), pal[ids])
    # the moved eyes: the projected painting, and what the painting's camera cannot see (per object)
    depth0 = np.where(ours, pos[..., 1], np.inf)
    hidden = {}
    for tag, dx, dy in PROOF_EYES:
        projected(os.path.join(out, 'proj_%s.png' % tag), dx, dy)
        if tag == 'center':
            continue
        idm, pm = id_and_pos(names, dx, dy, tmp)
        has = idm > 0
        X, D, Y = pm[..., 0], pm[..., 1], pm[..., 2]
        with np.errstate(divide='ignore', invalid='ignore'):
            u = CX + F * X / D
            v = CY - F * (Y - EYE) / D
        ui = np.clip(np.floor(u).astype(np.int64), 0, W - 1)
        vi = np.clip(np.floor(v).astype(np.int64), 0, H - 1)
        inframe = (u >= 0) & (u < W) & (v >= 0) & (v < H)
        d0 = depth0[vi, ui]
        seen = inframe & (D <= d0 * 1.01 + 0.03)
        hid = has & ~seen
        cnt = {}
        for j in np.unique(idm[hid]):
            cnt[names[j - 1]] = int((idm[hid] == j).sum())
        hidden[tag] = dict(total=int(hid.sum()), per_object=dict(sorted(cnt.items(), key=lambda t: -t[1])))
        vis = np.zeros((H, W, 3), np.uint8)
        vis[has] = (60, 60, 60)
        vis[hid] = (255, 0, 255)
        save_png(os.path.join(out, 'hidden_%s.png' % tag), vis[:, :600])
    res['hidden_px'] = hidden
    with open(os.path.join(out, 'proof.json'), 'w') as f:
        json.dump(res, f, indent=1)
    print(json.dumps(res, indent=1))


def export():
    for ob in bpy.context.scene.objects:
        ob.select_set(ob.type == 'MESH')
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', use_selection=True, export_extras=True,
                              export_yup=True, export_apply=False, export_materials='NONE', export_normals=False,
                              export_texcoords=False, export_attributes=False)


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def main():
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    reset()
    build()
    export()
    n = sum(len(o.data.polygons) for o in bpy.context.scene.objects if o.type == 'MESH')
    print('left.glb: %d objects, %d faces, %d bytes' % (len(KIND), n, os.path.getsize(OUT)))
    if '--proof' in argv:
        proof(argv[argv.index('--proof') + 1])


if __name__ == '__main__' and bpy is not None:
    main()
