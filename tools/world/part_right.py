"""The street's right side as 3D geometry, matched to the painting's camera (camera projection mapping).

    blender -b -P tools/world/part_right.py        writes assets/world_parts/right.glb (the same bytes each run)

The camera is tools/zombie_sol.py's model B: the eye 1.41 m over the road, principal point = vanishing point (700, 615)
in the 1456 x 816 picture, f 959.5 px, no pitch, no roll (the horizon is the row of the vanishing point: a level camera
with a shifted lens). A point X m right of the eye's line, D m ahead, H m up is seen at column 700 + f X / D, row
615 - f (H - 1.41) / D. The right fronts stand on the plane X = 4.62 (zombie_sol.XR, the shops' feet).

Blender axes here: X right, Y ahead (Y = D), Z up; the glTF exporter turns them into three.js's (x right, y up, the eye
looking along -z): x = X, y = Z, z = -Y. The eye is at (0, 1.41, 0) in the glTF.

Every outline comes from the painting: an object's face is a polygon of picture points (from the street layer's alpha,
assets/street_unlit.webp, against the sky; from colour masks of the painting, assets/poster_settled.webp, for signs and
cards; from the pole's trace COCC in assets/street.js) put back on the plane the object stands on, then extruded to its
depth. Only the planes (the depths) are numbers: each is derived from a measured column or row, written next to it.
"""
import json
import math
import os
import re
import sys

import bmesh
import bpy
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
A = lambda p: os.path.join(ROOT, 'assets', p)
OUT = A('world_parts/right.glb')

# ---- the camera (zombie_sol.py, model B)
F, CX, CY, EYE, TR = 959.5, 700.0, 615.0, 1.41, 0.15
W, H = 1456, 816
XR = 4.62                                   # the right fronts' plane (zombie_sol.XR)


def on_x(x, y, xp):
    """the picture point (x, y) on the plane X = xp"""
    d = F * xp / (x - CX)
    return (xp, d, EYE - (y - CY) * d / F)


def on_d(x, y, dp):
    """the picture point (x, y) on the frontal plane D = dp"""
    return ((x - CX) * dp / F, dp, EYE - (y - CY) * dp / F)


def on_h(x, y, hp):
    """the picture point (x, y) on the level plane H = hp"""
    d = F * (hp - EYE) / (CY - y)
    return ((x - CX) * d / F, d, hp)


def col_at(xp, d):
    return CX + F * xp / d


def row_at(d, h):
    return CY - F * (h - EYE) / d


def d_of_col(x, xp=XR):
    return F * xp / (x - CX)


# ---- the painting's layers
def load(name):
    img = bpy.data.images.load(A(name), check_existing=False)
    w, h = img.size
    px = np.array(img.pixels[:], dtype=np.float32).reshape(h, w, 4)[::-1]
    bpy.data.images.remove(img)
    return px


UNLIT = load('street_unlit.webp')
ALPHA = UNLIT[:, :, 3] > 0.5                # the street against the sky
POSTER = load('poster_settled.webp')[:, :, :3]
SNOW = load('poster_snow_settled.webp')[:, :, :3]
SKY = load('layer_sky.webp')


def top_rows(x0, x1, mask=ALPHA, below=0):
    """per column x0..x1-1: the first row of the mask from `below` down"""
    out = []
    for x in range(x0, x1):
        c = np.nonzero(mask[below:, x])[0]
        out.append(int(c[0]) + below if len(c) else H)
    return out


def rdp(pts, eps):
    """Ramer-Douglas-Peucker on a polyline of picture points"""
    pts = [tuple(p) for p in pts]
    if len(pts) < 3:
        return pts
    a, b = np.array(pts[0]), np.array(pts[-1])
    ab = b - a
    n = np.hypot(*ab)
    best, bi = -1.0, 0
    for i in range(1, len(pts) - 1):
        p = np.array(pts[i])
        dist = abs(ab[0] * (p - a)[1] - ab[1] * (p - a)[0]) / n if n > 0 else np.hypot(*(p - a))
        if dist > best:
            best, bi = dist, i
    if best <= eps:
        return [pts[0], pts[-1]]
    return rdp(pts[:bi + 1], eps)[:-1] + rdp(pts[bi:], eps)


def stair(x0, tops):
    """the staircase outline of per-column tops (pixel edges), left to right"""
    pts = []
    for i, t in enumerate(tops):
        pts += [(x0 + i, t), (x0 + i + 1, t)]
    return rdp(pts, 0.45)


def mask_outline(mask):
    """the outer boundary of a 4-connected pixel mask as a closed loop of pixel corners (largest loop)"""
    m = np.pad(mask, 1)
    h, w = m.shape
    edges = {}
    # directed boundary edges, mask on the left when walking (y down picture coords: we keep a consistent orientation)
    ys, xs = np.nonzero(m)
    for y, x in zip(ys, xs):
        if not m[y - 1, x]:
            edges[(x + 1, y)] = (x, y)
        if not m[y + 1, x]:
            edges[(x, y + 1)] = (x + 1, y + 1)
        if not m[y, x - 1]:
            edges[(x, y)] = (x, y + 1)
        if not m[y, x + 1]:
            edges[(x + 1, y + 1)] = (x + 1, y)
    loops = []
    seen = set()
    for s in list(edges):
        if s in seen:
            continue
        loop, p = [], s
        while p not in seen and p in edges:
            seen.add(p)
            loop.append(p)
            p = edges[p]
        if len(loop) > 2:
            loops.append(loop)
    loop = max(loops, key=len)
    return [(x - 1, y - 1) for x, y in loop]


# ---- meshes
OBJS = []


def mesh(name, verts, faces, kind):
    me = bpy.data.meshes.new('right_' + name)
    me.from_pydata([tuple(map(float, v)) for v in verts], [], faces)
    me.validate()
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.triangulate(bm, faces=bm.faces[:], quad_method='BEAUTY', ngon_method='EAR_CLIP')
    bm.to_mesh(me)
    bm.free()
    me['kind'] = kind
    ob = bpy.data.objects.new('right_' + name, me)
    ob['kind'] = kind
    bpy.context.scene.collection.objects.link(ob)
    OBJS.append(ob)
    return ob


def prism(poly, off):
    """a closed solid: the planar polygon poly (3D points) and its copy moved by off"""
    n = len(poly)
    v = [tuple(p) for p in poly] + [tuple(np.add(p, off)) for p in poly]
    f = [list(range(n))[::-1], list(range(n, 2 * n))]
    for i in range(n):
        j = (i + 1) % n
        f.append([i, j, n + j, n + i])
    return v, f


def prism_ray(poly, k):
    """a closed solid whose back is the polygon pushed away from the eye along its rays (scaled by k about the eye):
    from the painting's eye its outline is the polygon's, exactly"""
    e = np.array((0.0, 0.0, EYE))
    back = []
    for p in poly:
        q = e + (np.array(p) - e) * k
        if p[2] <= TR + 1e-6:               # (a foot stays on the walk: pushed back level, hidden behind the face)
            q[2] = p[2]
        back.append(tuple(q))
    return _prism_pts(poly, back)


def _prism_pts(front_, back_):
    n = len(front_)
    v = [tuple(p) for p in front_] + [tuple(p) for p in back_]
    f = [list(range(n))[::-1], list(range(n, 2 * n))]
    for i in range(n):
        j = (i + 1) % n
        f.append([i, j, n + j, n + i])
    return v, f


def merge(parts):
    v, f = [], []
    for pv, pf in parts:
        o = len(v)
        v += pv
        f += [[i + o for i in face] for face in pf]
    return v, f


def box(x0, x1, d0, d1, h0, h1):
    poly = [(x0, d0, h0), (x1, d0, h0), (x1, d0, h1), (x0, d0, h1)]
    return prism(poly, (0, d1 - d0, 0))


def card_runs(mask, plane, name, kind='card'):
    """a flat card from a pixel mask: one quad per run of pixels, merged down the rows where the run repeats"""
    v, f = [], []
    ys, = np.nonzero(mask.any(axis=1))
    open_runs = {}
    rects = []
    for y in range(ys.min(), ys.max() + 2):
        row = mask[y] if y < mask.shape[0] else np.zeros(mask.shape[1], bool)
        runs = set()
        x = 0
        idx = np.nonzero(row)[0]
        if len(idx):
            br = np.nonzero(np.diff(idx) > 1)[0]
            starts = np.r_[idx[0], idx[br + 1]]
            ends = np.r_[idx[br], idx[-1]] + 1
            runs = set(zip(starts.tolist(), ends.tolist()))
        for r in list(open_runs):
            if r not in runs:
                rects.append((r[0], open_runs.pop(r), r[1], y))
        for r in runs:
            if r not in open_runs:
                open_runs[r] = y
    for x0, y0, x1, y1 in rects:
        o = len(v)
        v += [plane(x0, y1), plane(x1, y1), plane(x1, y0), plane(x0, y0)]
        f.append([o, o + 1, o + 2, o + 3])
    return mesh(name, v, f, kind)


B_FAR = 941                                 # B's far corner on the roji (the alley), its vertical edge

# =====================================================================================================================
# the pole (its trace COCC in street.js: rows and the columns it covers; its foot on the sidewalk at 8.89 m)
JS = open(A('street.js'), encoding='utf-8').read()
i = JS.index('const COCC = ') + len('const COCC = ')
COCC = json.JSONDecoder().raw_decode(JS[i:])[0]['pole']
POLE_D = F * (EYE - TR) / (751 - CY)        # its foot, row 751 on the sidewalk: 8.89 m
rings = []
for y0, y1, xl, xr in COCC['runs']:
    rings.append((y0, xl, xr + 1))
    rings.append((y1 + 1, xl, xr + 1))
pv, pf = [], []
SEG = 24
POLE_RD = 0.025         # the section's half depth: a flattened round (an ellipse), so its cap stays level on the painted cap
for y, xl, xr in rings:
    # the pole as a stack of round sections: each its trace's columns at the axis' depth (a silhouette tangent ray
    # meets a circle of radius r at depth d where r = d sin(a), a its angle off the centre ray)
    xc = 0.5 * (xl + xr)
    ac, al = math.atan((xc - CX) / F), math.atan((xl - CX) / F)
    ar = math.atan((xr - CX) / F)
    dist = POLE_D / math.cos(ac)
    r = dist * math.sin(0.5 * (ar - al))
    cxw = POLE_D * math.tan(ac)
    # the row at the depth of the silhouette (the axis' depth)
    hh = EYE - (y - CY) * (POLE_D - POLE_RD) / F     # (its near edge on the row)
    # (the ellipse's half width across the ray must be r: a^2 cos^2 + b^2 sin^2 = r^2, the ray at angle ac)
    ra = math.sqrt(max(r * r - (POLE_RD * math.sin(ac)) ** 2, 1e-6)) / math.cos(ac)
    for k in range(SEG):
        t = 2 * math.pi * k / SEG
        pv.append((cxw + ra * math.cos(t), POLE_D + POLE_RD * math.sin(t), hh))
nr = len(rings)
for a in range(nr - 1):
    for k in range(SEG):
        k2 = (k + 1) % SEG
        pf.append([a * SEG + k, a * SEG + k2, (a + 1) * SEG + k2, (a + 1) * SEG + k])
pf.append(list(range(SEG))[::-1])
pf.append([(nr - 1) * SEG + k for k in range(SEG)])
mesh('pole', pv, pf, 'solid')

# the lamp's arm, its bracket and its head: a card in the pole's frontal plane. Left of B's far corner the street
# layer's alpha (rows 135..200: only the lamp is against the sky there); over B, the arm and its straps as
# tools/pole_lamp.py draws them (its constants read from it): a tube of ARM_R px along its axis, two straps
LAMP_SRC = open(os.path.join(ROOT, 'tools', 'pole_lamp.py'), encoding='utf-8').read()


def lamp_const(name):
    return eval(re.search(r'^%s = (.*?)(?:\s+#.*)?$' % name, LAMP_SRC, re.M).group(1))


ARM_R, ARM_FOOT, ARM_BEND, ARM_END = (lamp_const(k) for k in ('ARM_R', 'ARM_FOOT', 'ARM_BEND', 'ARM_END'))
STRAPS, STRAP_X = lamp_const('STRAPS'), lamp_const('STRAP_X')
axis = [ARM_FOOT]
p0, p1, p2, p3 = (np.array(q) for q in ARM_BEND)
for t in np.linspace(0, 1, 40):
    axis.append(tuple((1 - t) ** 3 * p0 + 3 * (1 - t) ** 2 * t * p1 + 3 * (1 - t) * t * t * p2 + t ** 3 * p3))
axis.append(ARM_END)
axis = np.array(axis)
gy, gx = np.mgrid[135:240, 900:1023]
cx_, cy_ = gx + 0.5, gy + 0.5
dmin = np.full(cx_.shape, 1e9)
for a, b in zip(axis[:-1], axis[1:]):
    ab = b - a
    t = np.clip(((cx_ - a[0]) * ab[0] + (cy_ - a[1]) * ab[1]) / max(1e-9, ab @ ab), 0, 1)
    dmin = np.minimum(dmin, np.hypot(cx_ - a[0] - t * ab[0], cy_ - a[1] - t * ab[1]))
m = np.zeros((H, W), bool)
m[135:240, 900:1023] = dmin <= ARM_R
for r0, n in STRAPS:
    m[r0:r0 + n, STRAP_X[0]:STRAP_X[1] + 1] = True
m[135:200, 850:B_FAR] |= ALPHA[135:200, 850:B_FAR]
card_runs(m, lambda x, y: on_d(x, y, POLE_D), 'pole_lamp')
LAMP = m

# =====================================================================================================================
# the fronts on X = 4.62, each building between its corner columns, its top the street's silhouette against the sky
XN = 1456 + 60                              # past the picture's right edge (the near end, for moved eyes)
POLE_L, POLE_R = 1023, 1069                 # the pole's columns (B and C behind it)
C_NEAR = 1124                               # C's near corner (its planks end, Ichiraku's building begins)
D_CORNER = 1245                             # the big dark building's (D) near corner: its end wall faces the street
D_END = d_of_col(D_CORNER)                  # 8.13 m
D_TOP = 44                                  # the end wall's top, a level edge against the sky


WALL = 0.3                                  # a front's thickness (the blocks behind start there)


def front(name, x0, x1, tops, h0=TR, thick=WALL, left=(), right=()):
    """a block on the plane X = XR from column x0 to x1, its top the picture outline `tops` (left to right, picture
    points), its foot at height h0; left: its far side's picture points from its foot up (when not one column), right:
    its near side's from the top down (its foot then at the last one's column)"""
    xl = left[0][0] if left else x0
    xr = right[-1][0] if right else x1
    pts = [on_x(x, y, XR) for x, y in list(left) + list(tops) + list(right)]
    poly = [(XR, d_of_col(xl), h0)] + pts + [(XR, d_of_col(xr), h0)]
    v, f = prism_ray(poly, 1.0 + thick / XR)
    return mesh(name, v, f, 'solid')


tops = top_rows(B_FAR, POLE_L, mask=ALPHA & ~LAMP)
b_out = stair(B_FAR, tops)
# behind the pole: B's roof line runs on to C's top (nothing of it is seen there)
c_tops = top_rows(POLE_R, C_NEAR)
front('bldg_B', B_FAR, (POLE_L + POLE_R) // 2, b_out + [((POLE_L + POLE_R) // 2, 0.5 * (tops[-1] + c_tops[0]))])
# C and Ichiraku: their meeting a step, C's planks to column 1124 above Ichiraku's sign (its top row 381), Ichiraku's
# planked front from column 1115 under it (C's recessed door, its frames white, ends there)
C_STEP = [(C_NEAR, 381.0), (1115.0, 381.0)]
front('bldg_C', (POLE_L + POLE_R) // 2, C_NEAR, [((POLE_L + POLE_R) // 2, 0.5 * (tops[-1] + c_tops[0]))] + stair(POLE_R, c_tops),
      right=C_STEP + [(1115.0, 700.0)])
# D's front: its roof's edge the diagonal from (1124, 165) to (1238, 38) (measured at x5), then the parapet's end; the
# roof garden over it (bonsai, a parasol, their pots: the alpha above that line, holes kept) a card set back on the roof
D_DIAG = [(1124.0, 165.0), (1238.0, 38.0)]
D_GARDEN_X = XR + 1.0
dtop = top_rows(C_NEAR, D_CORNER)
diag = [D_DIAG[0][1] + (D_DIAG[1][1] - D_DIAG[0][1]) * (x + 0.5 - D_DIAG[0][0]) / (D_DIAG[1][0] - D_DIAG[0][0])
        for x in range(C_NEAR, D_CORNER)]
GARDEN_TO = 1228
ICHI_R = 1266                               # Ichiraku's planks end (the arcade's plain wall from there)
D_BAY = [(D_CORNER, 387.0), (ICHI_R, 376.0)]          # Ichiraku's bay past D's corner, under the eave's end
front('bldg_D', C_NEAR, D_CORNER, stair(C_NEAR, [max(t, round(d)) if x < GARDEN_TO else t
                                                  for x, t, d in zip(range(C_NEAR, D_CORNER), dtop, diag)]),
      left=[(1115.0, 700.0)] + C_STEP[::-1], right=D_BAY + [(ICHI_R, 700.0)])
gm = np.zeros((H, W), bool)
for x, d in zip(range(C_NEAR, GARDEN_TO), diag):
    gm[:round(d), x] = ALPHA[:round(d), x]
card_runs(gm, lambda x, y: on_x(x, y, D_GARDEN_X), 'roof_garden')


# the arcade (GAME): a one-storey block under its tiled eave, from past the picture's right edge to the eave's far end;
# beyond it to D's corner, its front under the eave's end. The eave (measured at x4): its gutter's lower edge from
# (1238.5, 402.5) to (1456, 327.5); its far end, face on, from the gutter's tip up to its root on the front at
# (1311, 352); the root then runs to the vanishing point along the front (where the tiles meet the wall)
EAVE_FOOT = [(1238.5, 402.5), (1456.0, 327.5)]
EAVE_END = [(1238.5, 390.0), (1311.0, 352.0)]
EAVE_T = 0.10                               # its thickness under the tiles


def along(seg, x):
    (xa, ya), (xb, yb) = seg
    return ya + (yb - ya) * (x - xa) / (xb - xa)


r_far = on_x(EAVE_END[1][0], EAVE_END[1][1], XR)          # the root's far end, on the front
DE = r_far[1]                                              # 7.26 m: the eave's end, face on
g_far = on_d(EAVE_FOOT[0][0], EAVE_FOOT[0][1], DE)        # the gutter's tip at that depth: its overhang
xg = g_far[0]
g_near = on_x(XN, along(EAVE_FOOT, XN), xg)
r_near = (XR, g_near[1], r_far[2])                         # the root is level, along the street
eave = [g_far, g_near, r_near, r_far]
v, f = prism(eave, (0, 0, -EAVE_T))
mesh('arcade_eave', v, f, 'solid')
arc_h = r_far[2]
# D's end wall, face on at its near corner, from the corner to past the picture's edge, from the arcade's roof (the
# eave's root) up: the arcade's room runs on under it
xe = (XN - CX) * D_END / F + 1.0
h_end = EYE + (CY - D_TOP) * D_END / F
v, f = prism_ray([(XR, D_END, arc_h), (xe, D_END, arc_h), (xe, D_END, h_end), (XR, D_END, h_end)], 1.0 + 8.0 / D_END)
mesh('bldg_D_end', v, f, 'solid')

# its front, round its door: the door's far jamb at column 1362 (x4), its lintel from (1362, 455) to (1456, 440), its
# sill (the room's floor, 5 cm over the walk) from (1356, 790): the opening runs on past the picture's edge
JAMB = 1362.0
lin_a, lin_b = on_x(JAMB, 455.0, XR), on_x(1456.0, 440.0, XR)
sill_h = on_x(1356.0, 790.0, XR)[2]
d_j, d_n = d_of_col(JAMB), d_of_col(XN)


def lintel_h(d):
    return lin_a[2] + (lin_b[2] - lin_a[2]) * (d - lin_a[1]) / (lin_b[1] - lin_a[1])


afront = [(XR, DE, TR), (XR, d_n, TR), (XR, d_n, sill_h), (XR, d_j, sill_h), (XR, d_j, lintel_h(d_j)),
          (XR, d_n, lintel_h(d_n)), (XR, d_n, arc_h), (XR, DE, arc_h)]
v, f = prism_ray(afront, 1.0 + 0.15 / XR)
mesh('arcade', v, f, 'solid')
# the room behind the door (seen from inside: its faces turned in): its floor at the sill, its end wall square to
# the floor line the painting shows under the machines, (1365, 733) to (1456, 727): an oblique wall (the room turned
# about 21 degrees, as tools/arcade_room.py's -24), its ceiling 3 m up
p1, p2 = on_h(1365.0, 733.0, sill_h), on_h(1456.0, 727.0, sill_h)
dir_ = np.subtract(p2, p1)[:2] / np.hypot(*np.subtract(p2, p1)[:2])
w_a = np.array(p1[:2]) + dir_ * (XR + 0.15 - p1[0]) / dir_[0]
w_b = np.array(p1[:2]) + dir_ * (12.0 - p1[0]) / dir_[0]
plan = [(XR + 0.15, d_n - 0.5), (XR + 0.15, w_a[1]), (12.0, w_b[1]), (12.0, d_n - 0.5)]
ROOM_TOP = 3.0
rv = [(x, d, sill_h) for x, d in plan] + [(x, d, ROOM_TOP) for x, d in plan]
rf = [[0, 1, 2, 3], [4, 7, 6, 5], [1, 5, 6, 2], [2, 6, 7, 3], [3, 7, 4, 0]]    # no face on the street's side
ROOM = mesh('arcade_room', rv, rf, 'solid')
# its far bay, from the eave's end to D's corner: its top under the eave's end line
x_e = col_at(XR, DE)
front('arcade_far', ICHI_R, x_e, [(ICHI_R, along(EAVE_END, ICHI_R) + 1), (x_e, along(EAVE_END, x_e))])

# the air conditioner's outdoor unit on the arcade's roof, behind the eave: its fan face along the street (from column
# 1360, its far edge, to 1387, its near corner), its side face on to 1443; its foot on the roof at the root's height,
# seen at row 336 under its corner (its legs), its top row 195
AC_FAR, AC_CORNER, AC_RIGHT, AC_FOOT_ROW, AC_TOP = 1360, 1387, 1443, 336, 195
ac_d = F * (r_near[2] - EYE) / (CY - AC_FOOT_ROW)          # the foot's depth under the far edge
ac_x = (AC_FAR - CX) * ac_d / F
ac_d0, ac_d1 = d_of_col(AC_CORNER, ac_x), d_of_col(AC_FAR, ac_x)
ac_x1 = (AC_RIGHT - CX) * ac_d0 / F
v, f = box(ac_x, ac_x1, ac_d0, ac_d1, r_near[2], EYE + (CY - AC_TOP) * ac_d0 / F)
mesh('ac_unit', v, f, 'solid')

# =====================================================================================================================
# the roji (the alley) between B and the Pokemon Center; its far wall the Center's side, face on at the Center's near
# corner (column 907 on the plane of the fronts)
CEN_NEAR, CEN_FAR = 907, 870
D_CN, D_CF = d_of_col(CEN_NEAR), d_of_col(CEN_FAR)
side_top = min(top_rows(CEN_NEAR + 2, B_FAR, below=300))       # its coping, a level edge (row 441)
h_side = EYE + (CY - side_top) * D_CN / F
v, f = prism_ray([(XR, D_CN, TR), (XR + 6.0, D_CN, TR), (XR + 6.0, D_CN, h_side), (XR, D_CN, h_side)], 1.0 + 6.0 / D_CN)
mesh('center_side', v, f, 'solid')
# the alley's floor and B's side wall (unseen from the painting's eye: they close the gap for moved eyes)
v, f = box(XR + 0.0, XR + 6.0, d_of_col(B_FAR), D_CN, TR - 0.02, TR)
mesh('roji_floor', v, f, 'solid')
# the Poke Ball sign: a disc face on, hung at the Center's front (its right edge on the front's plane: 23.1 m); its
# outline measured at x5: columns 849..892, rows 450..491
BALL = (870.5, 470.5, 21.5, 20.5)           # centre, radii (px)
gy, gx = np.mgrid[0:H, 0:W]
ball = ((gx + 0.5 - BALL[0]) / BALL[2]) ** 2 + ((gy + 0.5 - BALL[1]) / BALL[3]) ** 2 <= 1.0
D_BALL = d_of_col(BALL[0] + BALL[2])
card_runs(ball, lambda x, y: on_d(x, y, D_BALL), 'center_ball')
# the Center's front, its top the street's silhouette (the ball's columns: the coping's line carried under it)
ctops = top_rows(CEN_FAR, CEN_NEAR, mask=ALPHA & ~ball, below=300)
front('center_front', CEN_FAR, CEN_NEAR, stair(CEN_FAR, ctops))

# Red and Pikachu, seated on the Center's coping at its near corner, legs over its side: a card a little in front of
# the side wall, its outline the union of his seated cells (street.js CRD, assets/center_red.webp), clipped at B's corner
i = JS.index('const CRD = ') + len('const CRD = ')
CRD = json.JSONDecoder().raw_decode(JS[i:])[0]
sheet = load('center_red.webp')[:, :, 3] > 0.5
red = np.zeros((H, W), bool)
for sx, sy, cw, ch, ax, ay in CRD['cells'].values():
    x0, y0 = CRD['x'] - ax, CRD['y'] - ay
    red[y0:y0 + ch, x0:x0 + cw] |= sheet[sy:sy + ch, sx:sx + cw]
red[:, CRD['clip']:] = False
card_runs(red, lambda x, y: on_d(x, y, D_CN - 0.25), 'center_red')

# =====================================================================================================================
# what stands out of the fronts: each its outline (corners measured on the painting at x3..x5, picture points) put on
# the plane it stands in, a thin solid (or a card) at its depth
def poly_mask(pts):
    """the pixels whose centres are inside a picture polygon"""
    pts = np.array(pts, float)
    x0, y0 = np.floor(pts.min(0)).astype(int)
    x1, y1 = np.ceil(pts.max(0)).astype(int)
    gy, gx = np.mgrid[y0:y1 + 1, x0:x1 + 1] + 0.5
    ins = np.zeros(gx.shape, bool)
    n = len(pts)
    for i in range(n):
        (xa, ya), (xb, yb) = pts[i], pts[(i + 1) % n]
        c = ((ya > gy) != (yb > gy)) & (gx < (xb - xa) * (gy - ya) / (yb - ya + 1e-12) + xa)
        ins ^= c
    m = np.zeros((H, W), bool)
    m[y0:y1 + 1, x0:x1 + 1] = ins
    return m


def board(name, pts, xp, depth, kind='solid'):
    """a board on the plane X = xp (parallel to the street), its face the picture polygon pts, depth thick toward the
    front (pushed along the eye's rays, so its outline stays the painted one)"""
    face = [on_x(x, y, xp) for x, y in pts]
    v, f = prism_ray(face, 1.0 + depth / xp)
    return mesh(name, v, f, kind)


# Ichiraku: its sign, a dark board along the front (its corners), 0.25 m out; its noren in the door, 5 cm out; its two
# wall lanterns, cards face on where their arms hold them, 0.3 m out
board('ichiraku_sign', [(1113.3, 381.0), (1247.0, 333.0), (1236.7, 401.7), (1113.3, 433.3)], XR - 0.25, 0.25)
noren = [(1150.0, 526.0), (1223.75, 505.5), (1223.75, 590.0), (1152.0, 592.5)]
board('ichiraku_noren', noren, XR - 0.05, 0.02)
for k, (x0, y0, x1, y1) in enumerate([(1125.0, 496.0, 1138.0, 521.0), (1233.0, 464.0, 1248.0, 493.0)]):
    xl = XR - 0.30
    dl = d_of_col(0.5 * (x0 + x1), xl)
    card_runs(poly_mask([(x0, y0), (x1, y0), (x1, y1), (x0, y1)]), lambda x, y, dl=dl: on_d(x, y, dl),
              'ichiraku_lantern_%d' % (k + 1))

# C's door: the canopy over its recessed entrance (at x3: (1070, 463)..(1113, 443) its top, 5 px thick), 0.3 m out
board('bldg_C_canopy', [(1068.0, 463.5), (1114.0, 442.5), (1114.0, 448.0), (1068.0, 469.0)], XR - 0.30, 0.30)

# GAME: its sign, a board on the arcade's front (its corners), 0.15 m out
board('arcade_sign', [(1326.0, 398.3), (1448.3, 357.3), (1449.3, 403.3), (1327.3, 443.3)], XR - 0.15, 0.10)

# the balconies: B's two (their railings and slabs as one receding panel, 0.16 m out: window_depth.PROJ), D's at its
# loggia (its railing along the street, then square to it from the corner, column 1235, to the end wall)
board('bldg_B_balcony_1', [(953.0, 337.0), (1006.0, 291.0), (1006.0, 336.0), (953.0, 373.0)], XR - 0.16, 0.04)
board('bldg_B_balcony_2', [(955.0, 461.7), (1005.0, 438.3), (1005.0, 476.7), (955.0, 486.7)], XR - 0.16, 0.04)
board('bldg_D_balcony', [(1151.7, 274.3), (1235.0, 212.7), (1235.0, 267.0), (1155.0, 318.0)], XR - 0.10, 0.04)
dbal = d_of_col(1235.0, XR - 0.10)
v, f = prism([on_d(1235.0, 212.7, dbal), on_d(1278.3, 212.7, dbal), on_d(1278.3, 270.0, dbal), on_d(1235.0, 267.0, dbal)],
             (0, 0.04, 0))
mesh('bldg_D_balcony_end', v, f, 'solid')

# the bicycle against B's front (zombie_sol.OBST: X 4.06, 14.5..15.7 m): a card along the street, its outline round
# its wheels and frame
card_runs(poly_mask([(952, 668), (957, 650), (975, 645), (980, 648), (983, 660), (983, 694), (972, 694), (965, 684),
                     (958, 694), (952, 690)]), lambda x, y: on_x(x, y, 4.06), 'bicycle')

# the Center's red awning over its door: a card along its front, 0.5 m out (its outline at x5)
card_runs(poly_mask([(844.0, 540.0), (906.0, 508.0), (907.0, 540.0), (850.0, 556.0), (844.0, 553.0)]),
          lambda x, y: on_x(x, y, XR - 0.5), 'center_awning')

# =====================================================================================================================
# the snow day's caps: what rises over the roofs into the sky on assets/poster_snow_settled.webp (a pixel of the normal
# day's sky, within 8 rows over the street's silhouette, that differs from the snow day's sky 8 rows above it), each a
# card on the plane of what it lies on (named right_snow_*, for the runtime to show on snowy days only)
up = np.roll(SNOW, 8, axis=0)
snow = (np.abs(SNOW - up).sum(2) * 255 > 60) & ~ALPHA
near = np.zeros_like(ALPHA)
for k in range(1, 9):
    near |= np.roll(ALPHA, -k, axis=0)
snow &= near
snow[:, :CEN_FAR] = False
gy, gx = np.mgrid[0:H, 0:W]
lamp_near = np.zeros_like(LAMP)
for k in range(1, 9):
    lamp_near |= np.roll(LAMP, -k, axis=0)
OWN = [('lamp', snow & lamp_near & (gx < POLE_L), lambda x, y: on_d(x, y, POLE_D)),
       ('pole', snow & (gx >= POLE_L) & (gx < POLE_R) & (gy < 70), lambda x, y: on_d(x, y, POLE_D)),
       ('center', snow & (gx < CEN_NEAR) & (gy > 300), lambda x, y: on_x(x, y, XR)),
       ('center_side', snow & (gx >= CEN_NEAR) & (gx < B_FAR) & (gy > 300), lambda x, y: on_d(x, y, D_CN)),
       ('bldg_B', snow & ~lamp_near & (gx >= B_FAR) & (gx < POLE_L) & (gy > 70), lambda x, y: on_x(x, y, XR)),
       ('bldg_C', snow & (gx >= POLE_R) & (gx < C_NEAR), lambda x, y: on_x(x, y, XR)),
       ('roof_garden', snow & (gx >= C_NEAR) & (gx < GARDEN_TO), lambda x, y: on_x(x, y, D_GARDEN_X)),
       ('bldg_D', snow & (gx >= GARDEN_TO) & (gx < D_CORNER), lambda x, y: on_x(x, y, XR)),
       ('bldg_D_end', snow & (gx >= D_CORNER), lambda x, y: on_d(x, y, D_END))]
for name, m, plane in OWN:
    if m.any():
        card_runs(m, plane, 'snow_' + name)

# ---- faces turned the right way (a runtime may cull back faces): solids outward, cards toward the eye, the arcade's
# room inward (it is seen from inside)
EYE_P = np.array((0.0, 0.0, EYE))
for ob in OBJS:
    me = ob.data
    bm = bmesh.new()
    bm.from_mesh(me)
    closed = all(e.is_manifold for e in bm.edges)
    if ob is ROOM:
        mid = np.mean([np.array(v.co) for v in bm.verts], axis=0)
        for fa in bm.faces:
            if np.dot(np.array(fa.normal), mid - np.array(fa.calc_center_median())) < 0:
                fa.normal_flip()
    elif closed:
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    else:
        for fa in bm.faces:
            c = np.array(fa.calc_center_median())
            if np.dot(np.array(fa.normal), EYE_P - c) < 0:
                fa.normal_flip()
    bm.to_mesh(me)
    bm.free()

print('right part: %d objects' % len(OBJS))

# ---- export
os.makedirs(os.path.dirname(OUT), exist_ok=True)
bpy.ops.object.select_all(action='DESELECT')
for ob in OBJS:
    ob.select_set(True)
for ob in list(bpy.data.objects):
    if ob not in OBJS:
        bpy.data.objects.remove(ob)
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', use_selection=True, export_extras=True,
                          export_apply=True, export_materials='NONE', export_normals=False,
                          export_texcoords=False, export_yup=True)
print('wrote', OUT, os.path.getsize(OUT))
