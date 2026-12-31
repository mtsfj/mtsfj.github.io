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
X_ODEN = -5.07                     # the oden's front (its feet (405, 676) .. (500, 666); its near corner over the alcove's floor)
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
    me['kind'] = kind
    KIND[name] = kind
    return ob


def join(name, parts, kind='solid'):
    """one object from several (one physical thing built in parts)"""
    parts = [o for o in parts if o is not None]
    bm = bmesh.new()
    for o in parts:
        bm.from_mesh(o.data)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for o in parts:
        KIND.pop(o.name, None)
        m = o.data
        bpy.data.objects.remove(o)
        bpy.data.meshes.remove(m)
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    ob['kind'] = kind
    me['kind'] = kind
    KIND[name] = kind
    return ob


def tess(loops2d):
    """triangles of the polygon with holes (lists of 2D points): (points, triangles)"""
    vl = [[Vector((float(x), float(y), 0.0)) for x, y in L] for L in loops2d]
    tris = geometry.tessellate_polygon(vl)
    pts = [p for L in loops2d for p in L]
    return pts, tris


def prism_px(name, loops, lift, depth_of, thick, kind='solid'):
    """a slab whose face toward the eye is the image region bounded by `loops` (scene px) laid on a plane by `lift`
    ((x, y) -> (X, D, Y)); its back face that one pushed `thick` m further along the eye's rays (`depth_of(v)`: the
    coordinate it is measured in), so from the painting's eye its sides are edge-on and its outline is the traced one"""
    loops = [np.asarray(L, float) for L in loops if len(L) >= 3]
    if not loops:
        return None
    pts, tris = [], []
    for L in loops:                                  # (each loop on its own: the tessellator takes no holes)
        p_, t_ = tess([L])
        tris += [(a + len(pts), b + len(pts), c + len(pts)) for a, b, c in t_]
        pts += list(p_)
    E = np.array([0.0, 0.0, EYE])
    front = [np.array(lift(x, y)) for x, y in pts]
    n = len(front)
    verts = [tuple(v) for v in front]
    faces = [tuple(t) for t in tris]
    if thick > 0:
        k = (abs(depth_of(front[0])) + thick) / abs(depth_of(front[0]))
        verts += [tuple(E + (v - E) * k) for v in front]
        faces += [(c + n, b + n, a + n) for a, b, c in tris]
        k0 = 0
        for L in loops:
            m = len(L)
            for i in range(m):
                a, b = k0 + i, k0 + (i + 1) % m
                faces.append((a, b, b + n, a + n))
            k0 += m
    return new_object(name, verts, faces, kind)


def tri_area(pts, tris):
    t = np.asarray(tris, int)
    p = np.asarray(pts, float)
    a, b, c = p[t[:, 0]], p[t[:, 1]], p[t[:, 2]]
    return float(np.abs((b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (c[:, 0] - a[:, 0]) * (b[:, 1] - a[:, 1])).sum() / 2)


def pieces(sub):
    """the mask cut into pieces without holes (a piece with a hole is cut along the column through it), as loops"""
    lab, sz = components(sub)
    for i in range(1, len(sz)):
        comp = lab == i
        raw = trace(comp)
        if len(raw) == 1:
            yield raw[0]
            continue
        holes = [L for L in raw if area(np.array(L, float)) < 0]
        cx = int(round(np.mean([p[0] for p in holes[0]])))
        cols = np.arange(sub.shape[1])[None, :]
        for part in (comp & (cols < cx), comp & (cols >= cx)):
            if part.any():
                yield from pieces(part)


def mask_loops(mask, min_area=3.0):
    """the mask's outlines, simplified: pieces without holes, each checked (its triangles must cover its area: a
    simplified sliver can cross itself; then that piece is simplified less, down to its exact pixel edges)"""
    lab, sz = components(mask)
    out = []
    for i in range(1, len(sz)):
        if sz[i] < min_area:
            continue
        r, c = np.nonzero(lab == i)
        sub = np.zeros((r.max() - r.min() + 3, c.max() - c.min() + 3), bool)
        sub[r - r.min() + 1, c - c.min() + 1] = True
        for raw in pieces(sub):
            exact = abs(area(np.array(raw, float)))
            for tol in (PX_TOL, 0.45, 0.3, 0.05):
                L = simplify(raw, tol)
                if len(L) < 3:
                    break
                pts, tris = tess([L])
                if tris and abs(tri_area(pts, tris) - exact) <= 0.005 * exact + 1.0:
                    break
            if len(L) >= 3:
                out.append(L + np.array([c.min() - 1, r.min() - 1], float))
    return out


def card(name, mask, D, thick=0.0, kind='card'):
    """a cut-out facing the eye at depth D, its outline the mask's"""
    return prism_px(name, mask_loops(mask), lambda x, y: on_D(x, y, D), lambda v: v[1], thick, kind)


def street_slab(name, mask, X, thick, kind='solid'):
    """a cut-out on the plane parallel to the street at X, `thick` into the house (toward -X)"""
    return prism_px(name, mask_loops(mask), lambda x, y: on_X(x, y, X), lambda v: v[0], thick, kind)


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


def hip_roof(name, Xf, Xb, D0, D1, Y, pitch=PITCH, open_near=False, kind='solid'):
    """a hipped roof over the rectangle X in [Xb, Xf] (Xf the street's side), D in [D0, D1], its eaves at Y, every slope
    `pitch` (so from the street the slopes stay behind their eaves); open_near: no hip at D0 (it goes on off the frame)"""
    w, L = abs(Xf - Xb), D1 - D0
    t = pitch
    if open_near:
        Xm, h = (Xf + Xb) / 2, w / 2 * t
        Dr = D1 - w / 2
        v = [(Xf, D0, Y), (Xf, D1, Y), (Xb, D1, Y), (Xb, D0, Y), (Xm, D0, Y + h), (Xm, Dr, Y + h)]
        f = [(0, 1, 5, 4), (1, 2, 5), (2, 3, 4, 5), (3, 0, 4), (0, 3, 2, 1)]
        return new_object(name, v, f, kind)
    if L <= w:
        h, Dm = L / 2 * t, (D0 + D1) / 2
        r1, r2 = (Xf - (L / 2) * np.sign(Xf - Xb), Dm, Y + h), (Xb + (L / 2) * np.sign(Xf - Xb), Dm, Y + h)
        v = [(Xf, D0, Y), (Xf, D1, Y), (Xb, D1, Y), (Xb, D0, Y), r1, r2]
        f = [(0, 1, 4), (1, 2, 5, 4), (2, 3, 5), (3, 0, 4, 5), (0, 3, 2, 1)]
    else:
        h, Xm = w / 2 * t, (Xf + Xb) / 2
        r1, r2 = (Xm, D0 + w / 2, Y + h), (Xm, D1 - w / 2, Y + h)
        v = [(Xf, D0, Y), (Xf, D1, Y), (Xb, D1, Y), (Xb, D0, Y), r1, r2]
        f = [(0, 1, 5, 4), (1, 2, 5), (2, 3, 4, 5), (3, 0, 4), (0, 3, 2, 1)]
    return new_object(name, v, f, kind)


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
    # the snow on the big tree's crown where it reaches past the crown's plain outline (over the dojo's wall): whitish,
    # brighter than the plain poster, beside the crown
    white = (snowp.min(-1) * 255 > 150) & (ds > 60)
    near = np.zeros_like(tree)
    for dy in range(-6, 7):
        for dx in range(-6, 7):
            near |= np.roll(np.roll(tree, dy, 0), dx, 1)
    tsnow = white & near & ~tree
    tsnow[:, 260:] = False
    tsnow[480:] = False
    return dict(opaque=opaque, sky=sky, kirua=kir, snow=snow, tree=tree, tree_snow=tsnow, poster=poster)


# ---------------------------------------------------------------- the region
def ray_row(s, x):
    """the row of a line along the street on the ray s = (615 - y) / (700 - x) (its height over the eye / its X)"""
    return CY - s * (CX - x)


def band(x0, x1, s_top, s_bot):
    """the image region between two rays along the street, from column x0 to x1"""
    return poly_mask([(x0, ray_row(s_top, x0)), (x1, ray_row(s_top, x1)), (x1, ray_row(s_bot, x1)), (x0, ray_row(s_bot, x0))])


def rect(x0, y0, x1, y1):
    return poly_mask([(x0, y0), (x1, y0), (x1, y1), (x0, y1)])


def colour(P, box, test):
    """the pixels of a box whose colour passes `test(r, g, b)` (0..255)"""
    m = np.zeros((H, W), bool)
    x0, y0, x1, y1 = box
    c = P[y0:y1, x0:x1] * 255.0
    m[y0:y1, x0:x1] = test(c[..., 0], c[..., 1], c[..., 2])
    return m


# the Kirua house's measured rays (s = (615 - y) / (700 - x)) and columns
S_K_WALL = 0.983                   # its front's top under the soffit (the painter's ray)
S_K_GUTTER = (K_EAVE['ybot'] - EYE) / 4.80      # its gutter's bottom (1.0725)
S_WIN_LINTEL, S_WIN_SILL = 0.888, 0.634         # the bay window's opening: its lintel and its sill (inside the casing)
X_WIN = (219.0, 307.0)                          # its jambs (the opening; the casing 213..311)
S_SCREEN = (0.436, 0.1965)                      # the big screen's frame: its top and bottom
X_SCREEN = (238.0, 326.0)
S_DAGASHI_TOP = 0.2435                          # the dagashi-ya's top: its navy fascia round the sign (rows 480 at x 150, 500 at x 225)
Y_DAGASHI_TOP = EYE + S_DAGASHI_TOP * 5.40
CHERRY_POLY = [(318, 378), (474, 378), (474, 486), (463, 488), (445, 505), (430, 525), (420, 545), (318, 545)]
                                                # (the cherry's crown: the sky's edge above, the oden's roof and the alcove
                                                #  under it, where the painter's dark runs on: its lower edge there)
X_PIPE_K = (-5.20, 328.5)                       # Kirua's downpipe (tools/left_eaves.py KP): X, its axis column


def build():
    M = painting_masks()
    op = M['opaque']
    P = M['poster']
    XB = -9.5                                       # (the houses' backs: out of every eye's sight)

    # -- the dojo (the far left): its ground floor on its sill's plane, its upper floor under its eave, its eave
    box('left_dojo_ground', X_DOJO, XB, D_NEAR, D_DOJO_POST, TR, 2.95)
    D_DOJO_UP_END = D_at(131.5, X_DOJO_UP)              # (its upper wall's corner, x 131)
    box('left_dojo_upper', X_DOJO_UP, XB, D_NEAR, D_DOJO_UP_END, 2.95, D_EAVE['ybot'])
    e = D_EAVE
    s_dtop, s_dbot = (e['ytop'] - EYE) / abs(e['X']), (e['ybot'] - EYE) / abs(e['X'])
    eave = band(-20, 192, s_dtop + 0.25, s_dbot) & op
    neck = op & rect(133, 45, 192, 61) & ~eave            # (the gutter's end box and swan neck to the shared downpipe)
    neck = clean(neck, 8, 8)
    eave = clean(eave, 6, 20)
    join('left_dojo_eave', [
        street_slab('t_de', eave, e['X'], 0.04),
        section_along('t_ds', [(e['X'] - 0.04, e['ybot'] + 0.01), (XB, e['ybot'] + 0.01), (XB, e['ytop'] - 0.03),
                               (e['X'] - 0.04, e['ytop'] - 0.03)], D_NEAR, e['D1'] - 0.01),
        hip_roof('t_dr', e['X'] - 0.03, XB - 0.4, D_NEAR, e['D1'] - 0.02, e['ytop'] - 0.03, open_near=True)])
    card('left_dojo_gutter_neck', neck, e['D1'] - 0.05, 0.08, 'solid')
    pipe = rect(132, 56, 140, 747)
    card('left_dojo_downpipe', pipe, F * 5.15 / (CX - 139.0), 0.07, 'solid')
    nor = colour(P, (0, 466, 84, 545), lambda r, g, b: (b > r + 10) | ((r + g + b) > 420))
    nor = clean(nor & rect(0, 466, 84, 545), 20, 200)
    street_slab('left_dojo_noren', nor, X_DOJO + 0.08, 0.03, 'card')
    sg = rect(86, 476, 101, 608)
    street_slab('left_dojo_signboard', sg, X_DOJO + 0.05, 0.05, 'card')

    # -- Kirua's house's near end wall, face on: in the gap by the dojo and over the dojo's roof (tools/dojo_gap.py)
    box('left_kirua_end_near', -8.0, X_KIRUA - 0.02, D_K_NEAR, D_K_NEAR + 0.2, TR, K_WALL_TOP)
    # its near hip's level eave, face on at its corner (x 136..201, rows 58..82)
    ret = rect(120, 50, 201, int(round(CY - (K_WALL_TOP - EYE) * F / D_K_NEAR))) & op & ~neck
    k_ret = card('t_kr', clean(ret, 6, 20), K_EAVE['D0'], 0.03, 'solid')

    # -- Kirua's house: its front wall (its bay window open on the lit room), the dagashi-ya under it
    D_far = D_K_FAR
    top_n, top_f = ray_row(S_K_WALL, 158.0), ray_row(S_K_WALL, 325.5)
    foot_f = row_ground(D_far)
    D_dag1 = D_at(227.5, X_KIRUA)
    s_dtop_ = S_DAGASHI_TOP
    wall = poly_mask([(158.0, top_n), (325.5, top_f), (325.5, foot_f), (227.5, row_ground(D_dag1)),
                      (227.5, ray_row(s_dtop_, 227.5)), (158.0, ray_row(s_dtop_, 158.0))])
    win = poly_mask([(X_WIN[0], ray_row(S_WIN_LINTEL, X_WIN[0])), (X_WIN[1], ray_row(S_WIN_LINTEL, X_WIN[1])),
                     (X_WIN[1], ray_row(S_WIN_SILL, X_WIN[1])), (X_WIN[0], ray_row(S_WIN_SILL, X_WIN[0]))])
    street_slab('left_kirua_wall', wall & ~win, X_KIRUA, 0.15)
    # the room behind the bay (tools/kirua_bay_window.py: its far end wall face on at the far jamb)
    D_room = D_at(X_WIN[1], X_KIRUA)
    D_room0 = D_at(X_WIN[0] - 30, X_KIRUA)
    y_floor = EYE + (CY - ray_row(S_WIN_SILL, X_WIN[1])) * D_room / F
    y_ceil = EYE + (CY - 258.0) * D_room / F
    Xr = X_KIRUA - 2.4
    room = [((X_KIRUA - 0.15, D_room, y_floor), (Xr, D_room, y_floor), (Xr, D_room, y_ceil), (X_KIRUA - 0.15, D_room, y_ceil)),
            ((X_KIRUA - 0.15, D_room0, y_floor), (Xr, D_room0, y_floor), (Xr, D_room, y_floor), (X_KIRUA - 0.15, D_room, y_floor)),
            ((X_KIRUA - 0.15, D_room0, y_ceil), (X_KIRUA - 0.15, D_room, y_ceil), (Xr, D_room, y_ceil), (Xr, D_room0, y_ceil)),
            ((Xr, D_room0, y_floor), (Xr, D_room0, y_ceil), (Xr, D_room, y_ceil), (Xr, D_room, y_floor))]
    vs, fs = [], []
    for q in room:
        fs.append(tuple(range(len(vs), len(vs) + 4)))
        vs += list(q)
    new_object('left_kirua_room', vs, fs, 'solid')
    # the house's far end wall and back (out of the painting's sight; they close the house for a moved eye)
    box('left_kirua_end_far', -9.5, X_KIRUA - 0.15, D_far - 0.15, D_far, TR, K_WALL_TOP)
    box('left_kirua_back', XB, XB + 0.2, D_K_NEAR, D_far, TR, K_WALL_TOP)
    # the dagashi-ya's front under the house (its corner behind the dojo's downpipe, x 139.5)
    D_dag0, D_dag1 = D_at(139.5, X_DAGASHI), D_at(227.5, X_DAGASHI)
    box('left_dagashi_front', X_DAGASHI, X_KIRUA - 0.15, D_dag0, D_dag1, TR, Y_DAGASHI_TOP)
    dag = colour(P, (146, 486, 230, 538), lambda r, g, b: (r > 150) & (g > 90))
    dag = clean(dag, 30, 400)
    street_slab('left_dagashi_sign', dag, X_DAGASHI + 0.05, 0.05)
    # the big screen on the wall
    scr = band(X_SCREEN[0], X_SCREEN[1], S_SCREEN[0], S_SCREEN[1])
    street_slab('left_kirua_screen', scr, X_KIRUA + 0.10, 0.10)

    # -- its eave: the tiles' ends and gutter against the sky (traced), the soffit to the wall, the hipped roof
    k = K_EAVE
    s_ktop = k['s_top']
    front = band(199.0, 376.5, s_ktop + 0.2, S_K_GUTTER) & op
    k_front = street_slab('t_kf', clean(front, 6, 20), k['X'], 0.06)
    xr = XB
    y_rb = K_WALL_TOP + 0.03                         # (the roof's base, over the soffit: no two faces in one plane)
    k_soff = section_along('t_ks', [(k['X'] - 0.06, k['ybot'] + 0.01), (X_KIRUA, K_WALL_TOP), (xr, K_WALL_TOP),
                                    (xr, y_rb), (k['X'] - 0.06, y_rb)], k['D0'] + 0.03, k['D1'] - 0.09)
    hip_roof('left_kirua_roof', k['X'] - 0.03, xr - 0.4, k['D0'] + 0.03, k['D1'] - 0.03, y_rb + 0.005)
    # the far hip's fascia under the gutter's end (level, row 264), face on
    farhip = poly_mask([(325.5, ray_row(S_K_GUTTER, 325.5)), (380.0, ray_row(S_K_GUTTER, 380.0)), (380.0, 264.5),
                        (325.5, 264.5)]) & op
    k_end = card('t_ke', clean(farhip, 4, 10), k['D1'] - 0.08, 0.08, 'solid')
    join('left_kirua_eave', [k_front, k_ret, k_soff, k_end])
    # its downpipe down the far corner and the swan neck under the gutter's end
    cylinder('left_kirua_downpipe', X_PIPE_K[0], F * abs(X_PIPE_K[0]) / (CX - X_PIPE_K[1]), 2.35, 6.56, 0.035)
    kneck = rect(330, 262, 349, 277) & op & ~rect(325, 0, 400, 264)
    card('left_kirua_pipe_neck', clean(kneck, 4, 4), D_at(330.0, X_PIPE_K[0]), 0.06, 'solid')

    # -- the drinks corner: the canopy over the machines (a lean-to off the house's front), the machines face on
    Xf = -4.50                                       # (the canopy's fascia: along the street on its two rays)
    s_ft, s_fb, s_tile = 0.168, 0.1175, 0.173
    Dc0, Dc1 = D_at(300.0, Xf), D_at(382.0, Xf)
    section_along('left_drinks_canopy', [(Xf, EYE + s_fb * abs(Xf)), (Xf, EYE + s_tile * abs(Xf)),
                                         (X_KIRUA, EYE + s_tile * abs(Xf) + 0.24), (X_KIRUA, EYE + s_fb * abs(Xf) + 0.30)],
                  Dc0, Dc1)
    mach = rect(227.5, 577, 351, 724)
    card('left_drinks_machines', mach, D_MACH, 0.20, 'solid')

    # -- the oden: its near end wall (the alcove's back), its front up to its eave, its eave's band, roof, sign, lantern
    y_eave = lambda x: 513.0 + (x - 453.0) * (30.0 / 54.0)     # (its lit eave's edge, (453, 513) .. (507, 543))
    D0o, D1o = D_ODEN_NEAR, D_ODEN_FAR + 0.3
    ofront = poly_mask([(398.0, y_eave(398.0)), (506.0, y_eave(506.0)), (506.0, row_ground(D_at(506.0, X_ODEN))),
                        (398.0, row_ground(D0o))])
    street_slab('left_oden_front', ofront, X_ODEN, 0.15)
    box('left_oden_end_near', XB, X_ODEN - 0.02, D0o, D0o + 0.2, TR, 3.4)
    box('left_oden_back', XB, XB + 0.2, D0o, D1o, TR, 3.4)
    cher_poly = poly_mask(CHERRY_POLY)
    oband = poly_mask([(398.0, 470.0), (470.0, 470.0), (507.0, 480.0), (507.0, y_eave(507.0)), (398.0, y_eave(398.0))]) & op
    oband &= ~cher_poly                              # (the cherry in front of it, 16 m)
    sign = colour(P, (476, 482, 507, 536), lambda r, g, b: (r > 140) & (r > g + 50)) & op
    sign = clean(sign, 30, 200)
    street_slab('left_oden_eave', clean(oband & ~sign, 6, 20), X_ODEN + 0.35, 0.35)
    card('left_oden_signbox', sign, D_at(492.0, X_ODEN + 0.6), 0.12, 'solid')
    lan = colour(P, (396, 534, 424, 572), lambda r, g, b: (r > 110) & (r > b + 50)) & op
    lan = clean(lan, 20, 100)
    card('left_oden_lantern', lan, D_at(410.0, X_ODEN + 0.5), 0.3, 'solid')
    onor = colour(P, (428, 520, 466, 586), lambda r, g, b: (r > 120) & (r > b + 60))
    street_slab('left_oden_noren', clean(onor, 30, 300), X_ODEN + 0.10, 0.02, 'card')

    # -- the trees and Kirua: cut-outs at their depths, their outlines the painting's
    tree = M['tree'] & colour(P, (0, 0, 260, 480), lambda r, g, b: (b + 12 >= r) & (r + g + b < 420))
    card('left_tree_big', clean(tree, 30, 60), D_TREE)
    cher = poly_mask(CHERRY_POLY) & op
    card('left_tree_cherry', clean(cher, 30, 60), D_CHERRY)
    card('left_kirua_figure', M['kirua'], D_KIRUA_FIG)
    # (the snow caps of a snow day, where they rise into the sky: on their eaves' planes or the cherry's)
    sn = clean(M['snow'], 4, 10)
    kcap = sn & rect(190, 40, 390, 275)
    street_slab('left_snow_kirua_eave', kcap, k['X'] - 0.01, 0.3, 'card')
    rcap = sn & rect(130, 40, 190, 70)
    card('left_snow_kirua_return', rcap, K_EAVE['D0'] - 0.01)
    ccap = sn & rect(318, 370, 500, 500)
    card('left_snow_cherry', ccap, D_CHERRY - 0.05)
    tcap = clean(M['tree_snow'], 4, 10) & ~M['snow']
    card('left_snow_tree_big', tcap, D_TREE - 0.01)
    dcap = sn & rect(90, 0, 200, 40)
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
    res = {}
    # the snow day: its caps' silhouettes against the sky (the snow poster's)
    ids_s, _ = id_and_pos(names, 0.0, 0.0, tmp)
    sk = edges_of_labels((M['opaque'] | M['kirua'] | M['snow']).astype(np.int32))
    sk[:, X_LIMIT:] = False
    sk[:, :2] = False
    res['snow_day_sky_edge_within_1px'] = round(float((sk & dilate(edges_of_labels(ids_s), 1)).sum()) / max(1, sk.sum()), 4)
    for ob in bpy.context.scene.objects:            # (a plain day from here on: the snow caps hidden)
        if ob.name.startswith('left_snow'):
            ob.hide_render = True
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
