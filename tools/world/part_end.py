"""The street's end and everything far, as 3D shapes for the painting's camera: assets/world_parts/end.glb.

    blender -b --factory-startup -P tools/world/part_end.py              (builds and exports; the same bytes each run)
    blender -b --factory-startup -P tools/world/part_end.py -- --blend X  (also saves the scene to X, for the checks)

The camera (tools/zombie_sol.py, camera B; not pitched: the horizon is the principal point's row): principal point
(700, 615) in the 1456 x 816 picture, f = 959.5 px, the eye 1.41 m over the road, the sidewalks and the far plaza 0.15 m
up. A point X m right of the eye's line, Y m up, D m ahead is seen at column 700 + f X / D, row 615 + f (1.41 - Y) / D.
Every shape here starts from pixels: a silhouette traced along the painting's pixel edges (an alpha, a column range of
it), placed at its measured depth by the inverse of that projection, so that from the painting's eye each outline falls
exactly on the painted one. A solid is extruded backwards ALONG THE EYE'S RAYS (its sides are edge-on from the painting's
eye, as the painter drew the end houses flat, with no side showing); a card is the silhouette alone.

What is here (three.js axes in the file: y up, the eye at (0, 1.41, 0) looking along -z, metres):
- end_house_study: the owner's study building, left of the end (columns 488-610 of street_unlit's alpha), its front at
  46.5 m (its foot on the plaza, row 641: tools/far_end.py), 7 m deep; end_house_study_tanks: the four roof tanks (rows
  449-467) set 1 m back on its roof; end_house_study_bonsai: the little red maple on the roof (traced from its red: no layer
  holds it), a card.
- end_house_right: the dark wooden house right of the end, its gable end to us (wall from column 761, the eave over
  the far town from 749 down to its underside; columns to 853, its roof's slope carried on behind the
  Pokemon Center's sign to column 885), front at 46.5 m, 7 m deep.
- end_railing_wall, end_railing_posts, end_railing_rails: the belvedere's guard fence at 52.6 m (its posts at columns 609,
  646.5, 684, 722.5, 760; its rails on rows 623, 627.5, 632.5; its low wall 636-638) and end_plaza between the houses'
  line (46.5 m) and the fence, at 0.15 m.
- end_city_slope: the far town's hillside as a sheet, from just under the fence (row 646, ~170 m) up to row 520 (~1 km),
  its depth by row from the painted size of its roofs; end_city_skyline: the hill's top and its towers against the sky
  (street_unlit's alpha between the houses), a card at 1050 m.
- end_cherry: the great cherry behind the right house, its crown's outline from fuji_tree, fuji_front's promoted leaves
  and its lower canopy painted in the far layers (fuji_aux's R, outside the street's alpha), at 55 m.
- end_tower (the pagoda left of Fuji) at 3 km, end_monolith (right of Fuji) at 4 km, end_cloud_bank1..3 (fuji_clouds'
  three banks, whole, at their resting places) at 7 km, end_fuji (its ridge from fuji_night's alpha, its flanks carried on
  beyond the layer, true scale: the summit 3.7 km up at 10 km), end_moon (a disc, 29 km) and end_sky (a dome, 30 km: a far plane of 35 km or more is needed).
Snow: the snow day's caps that rise into the sky (poster_snow_settled against poster_settled, where no layer had a pixel)
are added to the silhouette they sit on.
glTF extras on each mesh (and node): {"kind": "solid" | "card" | "backdrop"}. No materials.
"""
import os
import sys
import math
import numpy as np
import bpy
import bmesh
from mathutils import Vector, geometry

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
A = lambda p: os.path.join(ROOT, 'assets', p)
OUT = A(os.path.join('world_parts', 'end.glb'))

W, H = 1456, 816
F, EYE, CX, CY, TR = 959.5, 1.41, 700.0, 615.0, 0.15
D_HOUSE = 959.5 * (EYE - TR) / (641.0 - CY)      # 46.5 m: the end houses' feet on the plaza, row 641
D_RAIL = 959.5 * (EYE - TR) / (638.0 - CY)       # 52.6 m: the fence's low wall's foot, row 638
D_CHERRY = 55.0
CHERRY_PUFF = 2.5                                # its crown's middle that much nearer than its outline (m)
FUJI_FRONT = 2500.0                              # its flanks' front, 200 px under the ridge and lower: 2.5 km nearer
D_SKYLINE, D_TOWER, D_MONO, D_CLOUD, D_FUJI, R_SKY = 1050.0, 3000.0, 4000.0, 7000.0, 10000.0, 30000.0


# ---------------------------------------------------------------- pictures
def picture(name):
    """an asset as uint8 RGBA, top row first, its raw values"""
    im = bpy.data.images.load(A(name), check_existing=True)
    im.colorspace_settings.name = 'Non-Color'
    w, h = im.size
    px = np.empty(w * h * 4, np.float32)
    im.pixels.foreach_get(px)
    a = np.round(px.reshape(h, w, 4)[::-1] * 255).astype(np.uint8)
    bpy.data.images.remove(im)
    return a


def layer(name, x, y):
    """a layer placed as street.js places it (its top-left at scene (x, y)), on the whole scene"""
    a = picture(name)
    out = np.zeros((H, W, 4), np.uint8)
    h, w = a.shape[:2]
    out[y:y + h, x:x + w] = a[:max(0, min(h, H - y)), :max(0, min(w, W - x))]
    return out


# ---------------------------------------------------------------- tracing
def trace(mask, eps=0.6, min_area=2.0):
    """the mask's outlines along its pixels' edges: closed loops of (x, y) in its pixel-corner coordinates (y down), the
    filled side on the right; collinear points dropped, then Douglas-Peucker within eps px"""
    m = np.pad(mask.astype(bool), 1)
    out = {}

    def add(sx, sy, ex, ey):
        for a, b, c, d in zip(sx.tolist(), sy.tolist(), ex.tolist(), ey.tolist()):
            out.setdefault((a, b), []).append((c, d))

    r, c = np.nonzero(m[1:-1, 1:-1] & ~m[:-2, 1:-1]); add(c, r, c + 1, r)              # top
    r, c = np.nonzero(m[1:-1, 1:-1] & ~m[2:, 1:-1]); add(c + 1, r + 1, c, r + 1)       # bottom
    r, c = np.nonzero(m[1:-1, 1:-1] & ~m[1:-1, :-2]); add(c, r + 1, c, r)              # left
    r, c = np.nonzero(m[1:-1, 1:-1] & ~m[1:-1, 2:]); add(c + 1, r, c + 1, r + 1)       # right
    loops = []
    for start in sorted(out):
        while out.get(start):
            loop = [start]
            cur = start
            prev_d = None
            while True:
                nxt = out[cur]
                if len(nxt) > 1 and prev_d is not None:       # a saddle: turn right (the pixels' 4-connectivity)
                    rd = (-prev_d[1], prev_d[0])
                    k = next((i for i, n in enumerate(nxt) if (n[0] - cur[0], n[1] - cur[1]) == rd), 0)
                else:
                    k = 0
                n = nxt.pop(k)
                prev_d = (n[0] - cur[0], n[1] - cur[1])
                cur = n
                if cur == start:
                    break
                loop.append(cur)
            P = np.array(loop, float)
            area = 0.5 * np.sum(P[:, 0] * np.roll(P[:, 1], -1) - np.roll(P[:, 0], -1) * P[:, 1])
            if abs(area) >= min_area:
                loops.append(simplify(P, eps))
    return loops


def simplify(P, eps):
    # drop collinear
    d1 = P - np.roll(P, 1, 0); d2 = np.roll(P, -1, 0) - P
    keep = np.abs(d1[:, 0] * d2[:, 1] - d1[:, 1] * d2[:, 0]) > 1e-9
    P = P[keep]
    if eps <= 0 or len(P) < 8:
        return P
    # Douglas-Peucker on the closed loop: split at the point farthest from the first
    i1 = int(np.argmax(((P - P[0]) ** 2).sum(1)))
    def dp(Q):
        keepq = np.zeros(len(Q), bool); keepq[0] = keepq[-1] = True
        stack = [(0, len(Q) - 1)]
        while stack:
            a, b = stack.pop()
            if b <= a + 1:
                continue
            s, e = Q[a], Q[b]
            v = e - s; L = math.hypot(v[0], v[1])
            seg = Q[a + 1:b] - s
            dist = np.abs(seg[:, 0] * v[1] - seg[:, 1] * v[0]) / L if L > 0 else np.hypot(seg[:, 0], seg[:, 1])
            j = int(np.argmax(dist))
            if dist[j] > eps:
                keepq[a + 1 + j] = True
                stack += [(a, a + 1 + j), (a + 1 + j, b)]
        return Q[keepq]
    A1 = dp(np.vstack([P[:i1 + 1]]))
    A2 = dp(np.vstack([P[i1:], P[:1]]))
    return np.vstack([A1[:-1], A2[:-1]])


# ---------------------------------------------------------------- geometry
def to3(x, y, D):
    """scene pixel (x, y) at depth D: Blender coordinates (x right, y ahead, z up)"""
    return ((x - CX) * D / F, D, EYE - (y - CY) * D / F)


def tess(loops, inner=()):
    """the loops' inside (holes by parity), triangulated: a constrained Delaunay (its points, its triangles); inner:
    points inside, for a surface that is not flat"""
    pts, faces, o = [], [], 0
    for L in loops:
        pts += [Vector((float(p[0]), float(p[1]))) for p in L]
        faces.append(list(range(o, o + len(L)))); o += len(L)
    pts += [Vector((float(p[0]), float(p[1]))) for p in inner]
    v, _, f, _, _, _ = geometry.delaunay_2d_cdt(pts, [], faces, 3, 1e-6)   # (triangles; holes by parity omitted)
    used = sorted({i for t in f for i in t}); ix = {j: k for k, j in enumerate(used)}
    return [(v[j][0], v[j][1]) for j in used], [tuple(ix[i] for i in t) for t in f]


def depth_in(mask, n):
    """each pixel's distance inside the mask, in px (a chamfer, 4- and 8-steps), up to n"""
    d = np.zeros(mask.shape, np.float32); cur = mask.copy()
    for _ in range(n):
        d += cur
        e = cur.copy()
        e[1:] &= cur[:-1]; e[:-1] &= cur[1:]; e[:, 1:] &= cur[:, :-1]; e[:, :-1] &= cur[:, 1:]
        cur = e
        if not cur.any():
            break
    return d


def inner_points(mask, step, margin=3):
    """grid points (pixel centres, every step px) at least margin px inside the mask"""
    d = depth_in(mask, margin + 1)
    ys, xs = np.mgrid[step // 2:mask.shape[0]:step, step // 2:mask.shape[1]:step]
    ok = d[ys, xs] > margin
    return list(zip((xs[ok] + 0.5).tolist(), (ys[ok] + 0.5).tolist()))


def new_object(name, verts, faces, kind):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(round(c, 5) for c in v) for v in verts], [], faces)
    me.validate(clean_customdata=False)
    bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me)
    ob['kind'] = kind; me['kind'] = kind
    bpy.context.scene.collection.objects.link(ob)
    return ob


def card(name, loops, D, kind='card', depth_of=None, inner=()):
    """the silhouette alone at depth D (or at depth_of(x, y) per vertex: its outline must stay at D, on the painted
    rays, while its inside comes nearer)"""
    pts, tris = tess(loops, inner)
    dd = (lambda x, y: D) if depth_of is None else depth_of
    verts = [to3(p[0], p[1], dd(p[0], p[1])) for p in pts]
    return new_object(name, verts, tris, kind)


def solid(name, loops, D, L, kind='solid'):
    """the silhouette at D, extruded back along the eye's rays to D + L (closed)"""
    pts, tris = tess(loops)
    n = len(pts)
    verts = [to3(p[0], p[1], D) for p in pts] + [to3(p[0], p[1], D + L) for p in pts]
    faces = tris + [tuple(i + n for i in reversed(t)) for t in tris]
    for Lp in loops:                                   # the sides, along the outlines (merged with the faces' points)
        k = len(Lp); o = len(verts)
        verts += [to3(p[0], p[1], D) for p in Lp] + [to3(p[0], p[1], D + L) for p in Lp]
        faces += [(o + i, o + (i + 1) % k, o + k + (i + 1) % k, o + k + i) for i in range(k)]
    return new_object(name, verts, faces, kind)


def box(name, x0, x1, y0, y1, z0, z1, kind='solid', into=None):
    """an axis box (Blender coordinates); appended to into (verts, faces) when given"""
    v = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
    f = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    if into is not None:
        o = len(into[0]); into[0].extend(v); into[1].extend(tuple(i + o for i in q) for q in f); return None
    return new_object(name, v, f, kind)


# ---------------------------------------------------------------- the painting's masks
def masks():
    unlit = picture('street_unlit.webp')[..., 3] >= 128
    night = layer('fuji_night.webp', 376, 66)[..., 3] >= 128
    tree = layer('fuji_tree.webp', 376, 66)[..., 3] >= 128
    front = layer('fuji_front.webp', 376, 66)[..., 3] >= 128
    tower = layer('tower.webp', 378, 104)[..., 3] >= 24    # (its misty foot is faint: from 24)
    aux = layer('fuji_aux.webp', 320, 66)[..., 0] == 255  # the cherry's pixels in the far layers (fuji_aux R, tools/fuji_aux.py)
    mono = layer('e33_monolith.webp', 753, 280)[..., 3] >= 128
    p = picture('poster_settled.webp')[..., :3].astype(int)
    q = picture('poster_snow_settled.webp')[..., :3].astype(int)
    occ = unlit | night | tree | front | tower | mono
    caps = (np.abs(p - q).max(-1) > 30) & ~occ
    caps[641:] = False
    maple = np.zeros((H, W), bool)                   # the roof's red maple: in no layer's alpha; its red against Fuji's flank
    maple[424:450, 552:598] = (p[424:450, 552:598, 0] - p[424:450, 552:598, 2]) > 25
    lum = p @ np.array([0.299, 0.587, 0.114])
    return dict(lum=lum, maple=maple, unlit=unlit, night=night, tree=tree | (front & (np.arange(W)[None] >= 600)) | (aux & ~unlit), tower=tower, mono=mono,
                caps=caps)


def with_caps(m, caps, reach=3):
    """a silhouette and the snow caps that touch it (within reach px)"""
    g = m.copy()
    for _ in range(reach):
        g = g | np.roll(g, 1, 0) | np.roll(g, -1, 0) | np.roll(g, 1, 1) | np.roll(g, -1, 1)
    return m | (caps & g)


def cols(m, c0, c1, r0=0, r1=H):
    out = np.zeros_like(m); out[r0:r1, c0:c1 + 1] = m[r0:r1, c0:c1 + 1]; return out


def fill_down(m, r1):
    """each column filled from its first pixel down to row r1"""
    out = np.zeros_like(m)
    has = m.any(0); top = np.argmax(m, 0)
    for c in np.nonzero(has)[0]:
        if top[c] < r1:
            out[top[c]:r1, c] = True
    return out


# ---------------------------------------------------------------- the build
def build():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    M = masks()
    U, caps = M['unlit'], M['caps']

    # -- the end houses (front at 46.5 m)
    study = fill_down(cols(U, 488, 610), 642)
    study = with_caps(study, caps)
    block = study.copy(); block[:467] = False
    tanks = with_caps(fill_down(cols(U, 488, 610, 449, 467), 467), caps)   # (their own pixels only: the gaps between them open)
    bonsai = cols(U, 488, 610, 0, 449) | M['maple']   # (as painted: not filled down, Fuji's flank shows under its crown)
    solid('end_house_study', trace(block), D_HOUSE, 7.0)
    solid('end_house_study_tanks', trace(tanks), D_HOUSE + 1.0, 1.4)
    card('end_house_study_bonsai', trace(bonsai), D_HOUSE + 1.6)

    # its front is a gable (the ridge runs away from us), so its outline extruded back is its two roof slopes; its wall's
    # left edge is column 761, and left of it only the eave overhangs: down to its underside, the far town under it
    right = fill_down(cols(U, 761, 853), 642)
    lum = M['lum']
    for c in range(744, 761):                        # the eave's tip: its dark run (the town around it is lighter)
        dark = lum[470:530, c] < 45
        best, run = (0, 0), None
        for i, d in enumerate(list(dark) + [False]):
            if d and run is None:
                run = i
            elif not d and run is not None:
                if i - run > best[1] - best[0]:
                    best = (run, i)
                run = None
        if best[1] - best[0] >= 3:
            right[470 + best[0]:470 + best[1], c] = True
    for c in range(854, 886):                        # its roof's slope carried on behind the Pokemon Center's sign
        right[int(round(453 + (c - 852) * 0.58)):642, c] = True
    right = with_caps(right, caps)
    solid('end_house_right', trace(right), D_HOUSE, 6.0)

    # -- the plaza and the fence (52.6 m)
    xl, xr = (611 - CX) * D_HOUSE / F - 0.3, (748 - CX) * D_HOUSE / F + 0.3
    vf = ([], [])
    box(None, xl, xr, D_HOUSE, D_RAIL + 0.25, -0.02, TR, into=vf)
    new_object('end_plaza', *vf, 'solid')
    zr = lambda row, D=D_RAIL: EYE - (row - CY) * D / F
    xs = lambda col, D=D_RAIL: (col - CX) * D / F
    vf = ([], []); box(None, xs(605), xs(765), D_RAIL - 0.1, D_RAIL + 0.1, TR, zr(636), into=vf)
    new_object('end_railing_wall', *vf, 'solid')
    vf = ([], [])
    for c in (609, 646.5, 684, 722.5, 760):
        box(None, xs(c - 1), xs(c + 1), D_RAIL - 0.03, D_RAIL + 0.03, zr(636), zr(622.5), into=vf)
    new_object('end_railing_posts', *vf, 'card')
    vf = ([], [])
    for r0, r1 in ((622.5, 624), (627, 629), (632, 634)):
        box(None, xs(609), xs(761), D_RAIL - 0.025, D_RAIL + 0.025, zr(r1), zr(r0), into=vf)
    new_object('end_railing_rails', *vf, 'card')

    # -- the far town: its skyline (a card at 1050 m) and its hillside (a sheet)
    sky_m = fill_down(cols(U, 611, 747, 430, 520), 520)
    for c in list(range(560, 611)) + list(range(748, 801)):
        sky_m[505:520, c] = True                      # (behind the houses: the hill's line carried on, flat)
    card('end_city_skyline', trace(sky_m), D_SKYLINE, 'backdrop')
    rows = np.array([520, 560, 590, 615, 641, 650.0]); deps = np.array([D_SKYLINE, 700, 520, 380, 200, 170.0])
    Dr = lambda r: float(np.interp(r, rows, deps))
    cs = list(range(560, 801, 8)); rs = list(range(520, 651, 4)) + [650]
    rs = sorted(set(rs))
    verts = [to3(c, r, Dr(r)) for r in rs for c in cs]
    nc = len(cs)
    faces = [(j * nc + i, j * nc + i + 1, (j + 1) * nc + i + 1, (j + 1) * nc + i) for j in range(len(rs) - 1) for i in range(nc - 1)]
    new_object('end_city_slope', verts, faces, 'solid')

    # -- the cherry (55 m)
    tree = with_caps(M['tree'], caps)
    dt = depth_in(tree, 40)
    card('end_cherry', trace(tree), D_CHERRY, depth_of=lambda x, y: D_CHERRY - CHERRY_PUFF * min(1.0, dt[min(H - 1, int(y)), min(W - 1, int(x))] / 40.0),
         inner=inner_points(tree, 12))

    # -- far: the tower, the monolith, the cloud banks, Fuji
    card('end_tower', trace(M['tower']), D_TOWER, 'backdrop')
    card('end_monolith', trace(M['mono']), D_MONO, 'backdrop')
    sheet = picture('fuji_clouds.webp')[..., 3] >= 128
    for nm, (x, y, w, h, sx) in (('bank1', (356, 372, 285, 75, 0)), ('bank2', (669, 365, 180, 88, 287)),
                                 ('bank3', (635, 418, 55, 20, 469))):
        m = np.zeros((H, W), bool); m[y:y + h, x:x + w] = sheet[:h, sx:sx + w]
        card('end_cloud_' + nm, trace(m), D_CLOUD, 'backdrop')
    fuji()
    sky()


def fuji():
    """the ridge from fuji_night's alpha (each column's first pixel), its flanks carried on beyond the layer's box as the
    lines its last 40 columns make, down to row 660 (467 m under the eye's level at 10 km)"""
    night = layer('fuji_night.webp', 376, 66)[..., 3] >= 128
    has = night[:600].any(0); top = np.argmax(night[:600], 0).astype(float)
    c_in = np.nonzero(has)[0]
    c0, c1 = int(c_in.min()), int(c_in.max())
    X0, X1, BOT = -400, W + 400, 660
    mm = np.zeros((BOT + 1, X1 - X0), bool)
    pl = np.polyfit(np.arange(c0, c0 + 40), top[c0:c0 + 40], 1)
    pr = np.polyfit(np.arange(c1 - 39, c1 + 1), top[c1 - 39:c1 + 1], 1)
    for c in range(X0, X1):
        if c0 <= c <= c1:
            t = top[c]
        elif c < c0:
            t = np.polyval(pl, c)
        else:
            t = np.polyval(pr, c)
        t = int(round(min(t, BOT - 5)))
        mm[t:BOT, c - X0] = True
    loops = [L + np.array([X0, 0.0]) for L in trace(mm)]
    tops = np.argmax(mm, 0)
    def dep(x, y):                                   # the ridge on its plane; the flanks below it come nearer, as a cone's
        t = tops[int(min(max(x - X0, 0), mm.shape[1] - 1))]
        return D_FUJI - FUJI_FRONT * min(1.0, max(0.0, y - t) / 200.0)
    inner = [(x + X0, y) for x, y in inner_points(mm, 24)]
    card('end_fuji', loops, D_FUJI, 'backdrop', depth_of=dep, inner=inner)


def sky():
    """a dome about the eye, 30 km, from 6 degrees under the horizon to the zenith; the moon a disc just inside it"""
    bm = bmesh.new()
    nu, nv = 64, 20
    el = [math.radians(-6 + (96.0 * j / nv)) for j in range(nv + 1)]
    ring = []
    for j, e in enumerate(el):
        if j == nv:
            ring.append([bm.verts.new((0, 0, EYE + R_SKY))]); continue
        ring.append([bm.verts.new((R_SKY * math.cos(e) * math.sin(2 * math.pi * i / nu), R_SKY * math.cos(e) * math.cos(2 * math.pi * i / nu),
                                   EYE + R_SKY * math.sin(e))) for i in range(nu)])
    for j in range(nv - 1):
        for i in range(nu):
            bm.faces.new((ring[j][i], ring[j][(i + 1) % nu], ring[j + 1][(i + 1) % nu], ring[j + 1][i]))
    for i in range(nu):
        bm.faces.new((ring[nv - 1][i], ring[nv - 1][(i + 1) % nu], ring[nv][0]))
    me = bpy.data.meshes.new('end_sky'); bm.to_mesh(me); bm.free()
    verts = [tuple(v.co) for v in me.vertices]; faces = [tuple(p.vertices) for p in me.polygons]
    bpy.data.meshes.remove(me)
    new_object('end_sky', verts, faces, 'backdrop')
    # the moon: street.js's MOONP (532, 42, 90 px): a disc of 45 px about (577, 87), 29 km from the eye (inside the dome)
    cx, cy, r = 577.0, 87.0, 45.0
    D = 29000.0 / math.sqrt(1 + ((cx - CX) / F) ** 2 + ((cy - CY) / F) ** 2)
    loop = [np.array([(cx + r * math.cos(2 * math.pi * k / 48), cy - r * math.sin(2 * math.pi * k / 48)) for k in range(48)])]
    card('end_moon', loop, D, 'backdrop')


def export():
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_extras=True, export_yup=True,
                              export_apply=False, export_materials='NONE', export_normals=False,
                              export_texcoords=False, use_selection=False)


if __name__ == '__main__':
    build()
    export()
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    if '--blend' in argv:
        bpy.ops.wm.save_as_mainfile(filepath=argv[argv.index('--blend') + 1])
    print('end.glb:', os.path.getsize(OUT), 'bytes,', sum(len(o.data.polygons) for o in bpy.data.objects), 'faces')
