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
    return prism(poly, None) if False else _prism_pts(poly, [tuple(e + (np.array(p) - e) * k) for p in poly])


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
POLE_RD = 0.06          # the section's half depth: a flattened round, so its cap's near edge stays on the painted cap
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
    for k in range(SEG):
        t = 2 * math.pi * k / SEG
        pv.append((cxw + r * math.cos(t), POLE_D + POLE_RD * math.sin(t), hh))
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


def front(name, x0, x1, tops, h0=TR, thick=WALL):
    """a block on the plane X = XR from column x0 to x1, its top the picture outline `tops` (left to right, picture
    points), its foot at height h0"""
    top3 = [on_x(x, y, XR) for x, y in tops]
    d0, d1 = d_of_col(x0), d_of_col(x1)
    poly = [(XR, d0, h0)] + top3 + [(XR, d1, h0)]
    v, f = prism_ray(poly, 1.0 + thick / XR)
    return mesh(name, v, f, 'solid')


tops = top_rows(B_FAR, POLE_L, mask=ALPHA & ~LAMP)
b_out = stair(B_FAR, tops)
# behind the pole: B's roof line runs on to C's top (nothing of it is seen there)
c_tops = top_rows(POLE_R, C_NEAR)
front('bldg_B', B_FAR, (POLE_L + POLE_R) // 2, b_out + [((POLE_L + POLE_R) // 2, 0.5 * (tops[-1] + c_tops[0]))])
front('bldg_C', (POLE_L + POLE_R) // 2, C_NEAR, [((POLE_L + POLE_R) // 2, 0.5 * (tops[-1] + c_tops[0]))] + stair(POLE_R, c_tops))
# D's front: its roof's edge the diagonal from (1124, 165) to (1238, 38) (measured at x5), then the parapet's end; the
# roof garden over it (bonsai, a parasol, their pots: the alpha above that line, holes kept) a card set back on the roof
D_DIAG = [(1124.0, 165.0), (1238.0, 38.0)]
D_GARDEN_X = XR + 1.0
dtop = top_rows(C_NEAR, D_CORNER)
diag = [D_DIAG[0][1] + (D_DIAG[1][1] - D_DIAG[0][1]) * (x + 0.5 - D_DIAG[0][0]) / (D_DIAG[1][0] - D_DIAG[0][0])
        for x in range(C_NEAR, D_CORNER)]
GARDEN_TO = 1228
front('bldg_D', C_NEAR, D_CORNER, stair(C_NEAR, [max(t, round(d)) if x < GARDEN_TO else t
                                                  for x, t, d in zip(range(C_NEAR, D_CORNER), dtop, diag)]))
gm = np.zeros((H, W), bool)
for x, d in zip(range(C_NEAR, GARDEN_TO), diag):
    gm[:round(d), x] = ALPHA[:round(d), x]
card_runs(gm, lambda x, y: on_x(x, y, D_GARDEN_X), 'roof_garden')

# D's end wall, face on at its near corner, from the corner to past the picture's edge
xe = (XN - CX) * D_END / F + 1.0
h_end = EYE + (CY - D_TOP) * D_END / F
v, f = prism_ray([(XR, D_END, TR), (xe, D_END, TR), (xe, D_END, h_end), (XR, D_END, h_end)], 1.0 + 8.0 / D_END)
mesh('bldg_D_end', v, f, 'solid')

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
v, f = box(XR, XR + 8.0, d_of_col(XN), DE, TR, arc_h)
mesh('arcade', v, f, 'solid')
# its far bay, from the eave's end to D's corner: its top under the eave's end line
x_e = col_at(XR, DE)
front('arcade_far', D_CORNER, x_e, [(D_CORNER, along(EAVE_END, D_CORNER) + 1), (x_e, along(EAVE_END, x_e))])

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
