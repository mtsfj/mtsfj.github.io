#!/usr/bin/env python3
"""assets/snow_caps.webp: where a light fall of snow has settled on the street, pixel for pixel, for the street's ?snow test
(assets/street.js, its SNOWC block). Nothing is drawn: it says, of the painter's own pixels, which are the tops a
dusting of wet snow would cover, how much of each pixel it covers, in what order it came, and which face it lies on.

    python3 tools/snow_caps.py                 (again after any change to the layers it reads)
    python3 tools/snow_caps.py --preview DIR   also writes DIR/caps_14h.png: the base render DIR/base.png (a 14 h still,
                                               1456 x 816) with the caps laid on as the street lays them at 14 h

What it reads: layer_city_off.webp (the street), night_far.webp (which of its pixels are far planes), fuji_tree.webp (the
cherry) at its place in the scene. No other image.

Where (the hand-checked list REGIONS, each a box on the street checked at 1:1 and x3, with its depth in px a metre; why
each is there or not: the SNOWC block's comment in street.js):
- an edge: the top of a silhouette against what is farther (the sky, the haze, the far layers), found column by column;
  each top pixel is kept only where the edge is level or gently sloped in the street's camera (VP (700, 615)): a line
  along the street keeps (615 - y) / (700 - x), a line across it is level; what departs from both is a slope, and the
  snow's depth there is scaled by the snow-load slope factor (full to 30 degrees, none from 70: NRC Canada CBD-193; the
  same limits as ASCE 7's Cs); the steps of the painter's tile rows (each disc's side) are steep and stay bare;
- a lip: the top of a thing against the same layer behind it (the tile canopy against the shop's wall, the outdoor
  unit's top against the wall), found by the painter's own colour step (his tile's blue under his wall's pink...);
- a crown: the cherry's blossom clusters, their brightest tops (a cluster pixel whose upper neighbour is a gap or a much
  darker, shaded pixel): snow lies on top of each cluster;
- a face seen from above (the arcade's lean-to): a veil on the painter's own lighter pixels of his tiles (the parts that
  face the sky), at most half a pixel's share, so his tiles show through;
- never: the sky, Fuji (the painter's snow), the moon, the road and the sidewalks (wet and warmer: snow melts on
  contact), the lamp, the neon tubes and the lit signs and windows, what is under an eave, Naruto's windows, balcony and
  roof terrace, his study's window, the giant screen (exclusion boxes, EXCL); Red, Pikachu and Kirua are drawn over it.
How much: a light fall leaves 1-3 cm on what holds it; at the depth's scale that is 1-3 px near (88-108 px a metre), under
a pixel far. Each edge's depth wanders along it (1.4-2.6 cm, two slow scales, as the wind leaves it) and tapers at its
ends; the cover of each pixel is the share of it the snow's top fills, from the painter's own edge (an edge pixel of his
at alpha a is filled a / 255 by the first centimetres), in quarters (sharp: no pixel half-blurred by code).

The texture (lossless, the caps' bounding box in the scene; street.js draws only its 16 px tiles that hold a cap): R the
cover (0..255, in quarters), G the order (1..255, a rank: the share of the fall after which this pixel's snow has come:
cold, thin, exposed things first, the blossoms and the metal, the eaves and the tiles after; within a run its middle
first, its ends last; a second row after the first), B the face (its two tones in the palette printed for street.js), 0
elsewhere. The palette: the snow as the painter's dusk lights it (the hue of his own snow on Fuji in the sky's light,
warm where it lies on one of his sun-lit rims, dimmer in the alley, the far ones in the valley's haze), a lit top and a
darker lip a face. Needs Pillow and numpy.
"""
import json
import os
import sys
import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
A = lambda f: os.path.join(ROOT, 'assets', f)
IW, IH = 1456, 816
VP = (700.0, 615.0)
FAR = (376, 66)                       # fuji_tree.webp's place

# the never-touch boxes (x0, y0, x1, y1), scene px
EXCL = {
    'study window': (505, 495, 604, 560), 'giant screen': (236, 412, 333, 546), 'Pokeball sign': (846, 447, 902, 502),
    'Naruto window': (1186, 54, 1281, 302),
    'Naruto balcony': (1146, 200, 1286, 330), 'Naruto roof terrace': (1120, 26, 1252, 150), 'Naruto end windows': (1296, 114, 1428, 192),
    'lamp': (840, 130, 924, 190), 'moon': (528, 38, 626, 136), 'outdoor unit fan': (1356, 216, 1396, 312),
}


def load():
    city = np.asarray(Image.open(A('layer_city_off.webp')).convert('RGBA')).astype(float)
    nf = np.asarray(Image.open(A('night_far.webp')).convert('RGB'))[:, :, 0].astype(int)
    tree = np.zeros((IH, IW, 4))
    t = np.asarray(Image.open(A('fuji_tree.webp')).convert('RGBA')).astype(float)
    h, w = t.shape[:2]; x0, y0 = FAR
    h = min(h, IH - y0); w = min(w, IW - x0)
    tree[y0:y0 + h, x0:x0 + w] = t[:h, :w]
    return city, nf, tree


def lum(c):
    return c[..., 0] * 0.299 + c[..., 1] * 0.587 + c[..., 2] * 0.114


def hnoise(x, seed):                  # a smooth 1-D wander in -1..1 (two scales), the same for the same x and seed
    def v(xx, s, k):
        i = np.floor(xx / s); f = xx / s - i; f = f * f * (3 - 2 * f)
        h = lambda n: (np.sin(n * 12.9898 + k * 78.233 + seed * 37.719) * 43758.5453) % 1.0
        return (h(i) * (1 - f) + h(i + 1) * f) * 2 - 1
    return 0.65 * v(x, 23.0, 1.0) + 0.35 * v(x, 7.0, 2.0)


def vnoise2(x, y, sc, seed):         # a smooth 2-D wander in -1..1 at the scale sc (px)
    xx, yy = x / sc, y / sc; i, j = np.floor(xx), np.floor(yy); fx, fy = xx - i, yy - j
    fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    h = lambda a, b: (np.sin(a * 127.1 + b * 311.7 + seed * 74.7) * 43758.5453) % 1.0
    v = (h(i, j) * (1 - fx) + h(i + 1, j) * fx) * (1 - fy) + (h(i, j + 1) * (1 - fx) + h(i + 1, j + 1) * fx) * fy
    return v * 2 - 1


def cs(theta):                        # the slope factor: 1 to 30 degrees, 0 from 70 (CBD-193; ASCE 7 Cs)
    return float(np.clip((70.0 - theta) / 40.0, 0.0, 1.0))


def pxm_at(R, x):
    p = R['pxm']
    if isinstance(p, (int, float)): return float(p)
    xa, pa, xb, pb = p
    return pa + (pb - pa) * np.clip((x - xa) / (xb - xa), 0, 1)


def inbox(x, y, b):
    return b[0] <= x < b[2] and b[1] <= y < b[3]


def excluded(x, y):
    return any(inbox(x, y, b) for b in EXCL.values())


def tops_edge(S, R):
    """The top pixel of S in each column of the box (the first, or all with 'all'), as (x, y)."""
    x0, y0, x1, y1 = R['box']; out = []
    for x in range(x0, x1):
        col = S[y0:y1, x]
        prev = S[y0 - 1, x] if y0 > 0 else False
        for j in range(y1 - y0):
            if col[j] and not (prev if j == 0 else col[j - 1]):
                out.append((x, y0 + j))
                if not R.get('all'): break
    return out


def slope_ok(tops, R):
    """Keep the tops where the edge is level in the street's camera, or gently sloped; give each its slope factor."""
    by = {}
    for x, y in tops: by.setdefault(x, []).append(y)
    keep = []
    for x, y in tops:
        ds = []
        for dx in (-2, -1, 1, 2):
            ys = [yy for yy in by.get(x + dx, []) if abs(yy - y) <= 3 * abs(dx) + 1]
            if ys: ds.append((min(ys, key=lambda yy: abs(yy - y)) - y) / dx)
        s = float(np.median(ds)) if ds else 0.0
        ray = (VP[1] - y) / (VP[0] - x) if abs(VP[0] - x) > 1 else 0.0
        refs = R.get('refs', ('level', 'ray'))
        th = 90.0
        for r in refs:
            rs = 0.0 if r == 'level' else ray
            th = min(th, abs(np.degrees(np.arctan(s) - np.arctan(rs))))
        # a step of the painter's (a disc's side, a jamb): the next column is far up or down: no snow on that pixel's side
        k = cs(th)
        if k > 0: keep.append((x, y, k, s))
    return keep


def runs_of(pts):
    """Group (x, y, ...) tops into runs: neighbours in x (gap <= 2) whose y is within 4."""
    pts = sorted(pts); runs = []; cur = []
    for p in pts:
        if cur and p[0] - cur[-1][0] <= 2 and abs(p[1] - cur[-1][1]) <= 4: cur.append(p)
        else:
            if cur: runs.append(cur)
            cur = [p]
    if cur: runs.append(cur)
    return runs


def segments(run):
    """A run's teeth: it breaks where the edge steps by 2 px or more (a tile disc's side, a jamb)."""
    seg = [[run[0]]]
    for p in run[1:]:
        if abs(p[1] - seg[-1][-1][1]) >= 2 or p[0] - seg[-1][-1][0] > 1: seg.append([p])
        else: seg[-1].append(p)
    return seg


def lay(cov, order, face, alpha_of, run, R, fi, seed, lit_of=None, li=0):
    """Lay the snow of one run: its depth along it (the wind's wander, its ends tapering, each tooth a little pillow,
    thickest in its middle), each pixel's cover from the painter's own edge down, row by row."""
    xs = np.array([p[0] for p in run], float); n = len(run)
    f = (xs - xs[0]) / max(1.0, xs[-1] - xs[0])
    taper = np.clip(np.minimum(f, 1 - f) / R.get('taper', 0.12), 0, 1) if n > 6 else np.full(n, 0.6)
    pil = np.ones(n); i0 = 0
    crown = R['kind'] == 'crown'
    if crown: taper[:] = 1.0                                       # (a crown's tops: each cluster's own; no run to taper)
    for sg in (segments(run) if not crown else []):
        m = len(sg)
        if 3 <= m <= 30:
            g = np.arange(m) / (m - 1.0); pil[i0:i0 + m] = 0.55 + 0.45 * (1 - (2 * g - 1) ** 2)
        elif m < 3: pil[i0:i0 + m] = 0.6
        i0 += m
    cm = R.get('cm', 2.0) * (1 + 0.3 * hnoise(xs, seed)) * (0.4 + 0.6 * taper) * pil
    cls = R.get('first', 0.5)                                      # when this kind of surface takes snow (0 first .. 1 last)
    late = 0.5 + 0.5 * hnoise(xs * 1.7 + 11.0, seed + 7)            # a slow wander of the order along the run
    for i, p in enumerate(run):
        x, y, k = p[0], p[1], p[2]
        if excluded(x, y): continue
        t = cm[i] / 100.0 * pxm_at(R, x) * k * R.get('gain', 1.0)   # the snow's depth here, px
        a = alpha_of(x, y); e = 1.0 - a                            # the painter's edge inside his top pixel
        for j in range(R.get('rows', 3)):
            yy = y + j
            if yy >= IH: break
            c = max(0.0, min(j + 1.0, e + t) - max(float(j), e))   # the share of row j the snow fills
            c = min(1.0, np.floor(c * 4 + 0.35) / 4)               # (in quarters)
            if c < 0.25: continue
            if c > cov[yy, x]:
                f0 = li if (li and lit_of is not None and lit_of(x, y)) else fi    # (where his own top pixel is sun-lit: the lit face)
                cov[yy, x] = c; face[yy, x] = 2 * f0 - 1 if j == 0 else 2 * f0
                # the order: its kind of surface, its place in the run (the middle first, the ends last), a slow wander,
                # each row after the one above it
                order[yy, x] = cls + 0.3 * (1 - taper[i]) + 0.2 * late[i] + 0.12 * (1 - pil[i]) + 0.25 * j


def crown_tops(img, vis, R):
    """The lit tops of a crown's clusters: a visible crown pixel under a gap or a darker (shaded) pixel, on its lit half."""
    x0, y0, x1, y1 = R['box']
    L = lum(img); out = []
    sub = L[y0:y1, x0:x1][vis[y0:y1, x0:x1]]
    if not sub.size: return out
    lo = np.percentile(sub, R.get('pct', 55))
    for y in range(y0, y1):
        for x in range(x0, x1):
            if not vis[y, x] or L[y, x] < lo: continue
            up = vis[y - 1, x]
            if not up or L[y, x] - L[y - 1, x] >= R.get('jump', 22):
                out.append((x, y, 1.0, 0.0))
    return out


def lay_face(cov, order, face, img, vis, R, fi):
    """A face seen from above (a lean-to's tiles): a dusting whose share of each pixel follows the painter's own shading
    of it (his lighter pixels are the parts of his tiles that face the sky, where the snow lies; his darker ones, the
    troughs' sides and the joints, stay bare), so his tiles show through it; at most a share gmax of a pixel."""
    x0, y0, x1, y1 = R['box']
    L = lum(img); sub = L[y0:y1, x0:x1][vis[y0:y1, x0:x1]]
    lo, hi = np.percentile(sub, R.get('lo', 55)), np.percentile(sub, R.get('hi', 97))
    for y in range(y0, y1):
        for x in range(x0, x1):
            if not vis[y, x] or excluded(x, y) or any(inbox(x, y, b) for b in R.get('skip', ())): continue
            w = (L[y, x] - lo) / max(1.0, hi - lo)
            if w <= 0: continue
            n = vnoise2(x, y, R.get('hsc', 7.0), R.get('hseed', 3))          # (for its order only: no patches of code)
            c = np.clip(w, 0, 1) * R.get('gmax', 0.5)
            c = min(1.0, np.floor(c * 4 + 0.35) / 4)
            if c < 0.25 or c <= cov[y, x]: continue
            cov[y, x] = c; face[y, x] = 2 * fi - 1
            order[y, x] = R.get('first', 0.5) + 0.35 * (1 - min(1.0, w)) + 0.15 * (0.5 - 0.5 * n)


def blue_tile(c):                     # the canopy's tile row: the painter's grey-navy (blue over red), not his pink wall or the black
    L = lum(c[:, :, :3]); return (c[:, :, 2] >= c[:, :, 0]) & (L >= 24)


def ac_body(c):                       # the outdoor unit: its grey-lavender casing and its lit (warm) rim, not the wall's near-black
    L = lum(c[:, :, :3]); return L >= 40


def lit_face(c):                      # a roof's face: all of it (lay_face keeps the painter's lighter pixels of it)
    return np.ones(c.shape[:2], bool)


def rim(c):                           # a slab's painted top rim and its face, not the near-black wall behind
    return lum(c[:, :, :3]) >= 20


# the faces' tones at the painter's dusk (14 h), (top, lip): the snow's hue from his own snow on Fuji in the sky's light
# (its shaded streaks, (116, 74, 101): mauve), lifted to a pink lavender on the near caps (the sky's pink-gold on their tops);
# 'lit': where a cap lies on one of his sun-lit rims (the outdoor unit's), the low sun's peach; the lip a step darker (the
# cap's own shade under its rounded front); far, the valley's haze over it; 'edge_dim': in the alley (less sky reaches it);
# 'coping': the long flat copings, a softer step (a cap, not a drawn line)
FACES = {
    'edge_near': ((196, 166, 192), (134, 114, 152)),
    'edge_far': ((176, 150, 184), (150, 126, 162)),
    'face_near': ((172, 152, 194), (132, 116, 160)),
    'crown_far': ((228, 204, 218), (206, 180, 198)),
    'lit': ((246, 204, 180), (196, 156, 164)),
    'edge_dim': ((128, 116, 156), (96, 88, 124)),
    'coping': ((172, 146, 180), (122, 104, 142)),
}


REGIONS = [
    # the left houses' tiled eaves (kawara, tools/left_eaves.py): level along the street, their discs' steps steep
    dict(name='dojo eave', kind='edge', box=(140, 0, 194, 50), pxm=100, first=0.25, face='edge_near'),
    dict(name="Kirua's eave", kind='edge', box=(186, 50, 374, 262), pxm=(190, 96, 370, 74), first=0.25, face='edge_near'),
    # the small tiled canopy over the drinks machines (its tile row against the shop's wall and the dark behind)
    dict(name='drinks canopy', kind='lip', box=(298, 542, 386, 566), pxm=95, first=0.3, pred=blue_tile, face='edge_near'),
    # the study building's parapet and its roof planters, far (about 30 px a metre: under a pixel)
    dict(name='study roof', kind='edge', box=(492, 424, 612, 478), pxm=30, first=0.35, all=True, face='edge_far'),
    # the far house's gable: its verges (32 degrees, frontal) and its ridge
    dict(name='far house', kind='edge', box=(748, 432, 882, 505), pxm=24, first=0.4, refs=('level',), face='edge_far'),
    # the Pokemon Center's parapet (Red sits on it, over the snow)
    dict(name='Center parapet', kind='edge', box=(878, 436, 946, 462), pxm=28, first=0.2, face='edge_far'),
    # B's parapet along the street, the pole's cap, C's coping, Naruto's coping (east of his roof terrace)
    dict(name='B parapet', kind='edge', box=(988, 70, 1024, 150), pxm=90, first=0.2, face='edge_near'),
    dict(name='pole cap', kind='edge', box=(1022, 44, 1064, 64), pxm=107, first=0.1, face='edge_near'),
    # (the long flat copings: the wind scours them (CBD-193), a thinner cap, a softer tone: a cap, not a drawn line)
    dict(name='C coping', kind='edge', box=(1062, 60, 1134, 72), pxm=85, first=0.15, cm=1.4, face='coping'),
    dict(name='Naruto coping', kind='edge', box=(1252, 38, 1456, 50), pxm=80, first=0.15, cm=1.4, face='coping'),
    # Ichiraku's side eave over the alley door, the part the sign box does not shelter
    dict(name='Ichiraku eave', kind='lip', box=(1084, 436, 1114, 456), pxm=90, first=0.25, pred=rim, face='edge_dim'),
    # the outdoor unit on the arcade's lean-to (its top against the wall), the lean-to's tiles
    dict(name='outdoor unit', kind='lip', box=(1358, 186, 1446, 216), pxm=110, first=0.1, pred=ac_body, face='edge_near'),
    dict(name='lean-to', kind='face', box=(1244, 286, 1456, 404), pxm=110, first=0.3, pred=lit_face, face='face_near',
         skip=((1356, 186, 1446, 294), (1284, 278, 1314, 298))),               # (the outdoor unit's casing stands on it; the wall's vent hood: warm air)
    # the cherry (its far layers, where they show), its lit clusters' tops
    dict(name='cherry', kind='crown', layer='tree', box=(780, 60, 1010, 470), pxm=21, first=0.0, pct=72, jump=26, face='crown_far'),
]


def build():
    city, nf, tree = load()
    a_city = city[:, :, 3] / 255.0
    near = (city[:, :, 3] >= 96) & (nf == 0)
    tvis = (tree[:, :, 3] >= 128) & ~near
    cov = np.zeros((IH, IW)); order = np.zeros((IH, IW)); face = np.zeros((IH, IW), int)
    faces = []
    L = lum(city[:, :, :3]); warm = (city[:, :, 0] - city[:, :, 2] >= 60) & (L >= 80)   # his sun-lit rims (the west's low light)
    lit_of = lambda x, y: bool(warm[y, x] or warm[min(IH - 1, y + 1), x])
    for ri, R in enumerate(REGIONS):
        if R['face'] not in faces: faces.append(R['face'])
        fi = faces.index(R['face']) + 1
        if R['kind'] == 'edge':
            S = near.copy()
            if 'pred' in R: S &= R['pred'](city)
            pts = slope_ok(tops_edge(S, R), R)
            alpha_of = lambda x, y: a_city[y, x]
        elif R['kind'] == 'lip':
            S = R['pred'](city) & near
            pts = slope_ok(tops_edge(S, R), R)
            alpha_of = lambda x, y: 1.0
        elif R['kind'] == 'face':
            lay_face(cov, order, face, city[:, :, :3], near & R['pred'](city), R, fi)
            continue
        else:
            vis = tvis if R.get('layer') == 'tree' else near & R['pred'](city)
            img = tree if R.get('layer') == 'tree' else city
            pts = crown_tops(img[:, :, :3], vis, R)
            alpha_of = lambda x, y: 1.0
        li = 0
        if R.get('layer') != 'tree':
            if 'lit' not in faces: faces.append('lit')
            li = faces.index('lit') + 1
        for k, run in enumerate(runs_of(pts)):
            lay(cov, order, face, alpha_of, run, R, fi, ri * 101 + k, lit_of, li)
    return cov, order, face, faces


def main():
    cov, order, face, faces = build()
    on = cov > 0
    ys, xs = np.nonzero(on)
    x0, y0, x1, y1 = int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1
    # the order as a rank (0..1 over the cap's pixels, ties broken by place): street.js lays the pixels whose rank is under its
    # cover (0.6 at load, 1 after 3-4 min of snowfall)
    o = order[on] + 1e-6 * (xs * 0.37 + ys * 0.71 % 1.0)
    rank = np.empty(o.size); rank[np.argsort(o, kind='stable')] = (np.arange(o.size) + 1) / o.size
    out = np.zeros((IH, IW, 3), np.uint8)
    out[..., 0] = np.round(cov * 255).astype(np.uint8)
    g = np.zeros((IH, IW)); g[on] = np.maximum(1, np.round(rank * 255)); out[..., 1] = g.astype(np.uint8)
    out[..., 2] = np.where(on, face, 0).astype(np.uint8)
    crop = out[y0:y1, x0:x1]
    dst = A('snow_caps.webp')
    Image.fromarray(crop, 'RGB').save(dst, 'WEBP', lossless=True, quality=100, method=6, exact=True)
    back = np.asarray(Image.open(dst).convert('RGB'))
    assert (back == crop).all(), 'the webp is not lossless'
    pal = [[0, 0, 0]]
    for f in faces: pal += [list(FACES[f][0]), list(FACES[f][1])]
    # the 16 px tiles of the box that hold a cap pixel, as runs along each row [row, first tile, count, ...]: street.js draws
    # only those (a twelfth of the box: no fragment work on the empty sky and walls)
    T = 16; h, w = (y1 - y0 + T - 1) // T, (x1 - x0 + T - 1) // T
    pad = np.zeros((h * T, w * T), bool); pad[:y1 - y0, :x1 - x0] = crop[..., 0] > 0
    tl = pad.reshape(h, T, w, T).any(axis=(1, 3)); runs = []
    for i in range(h):
        j = 0
        while j < w:
            if tl[i, j]:
                k = j
                while k < w and tl[i, k]: k += 1
                runs += [i, j, k - j]; j = k
            else: j += 1
    print('cap pixels', int(on.sum()), 'faces', faces, '->', dst, os.path.getsize(dst), 'bytes;', len(runs) // 3, 'runs of tiles,', int(tl.sum()) * T * T, 'px drawn')
    print('street.js SNOWC.D:', json.dumps({'box': [x0, y0, x1 - x0, y1 - y0], 'pal': pal, 'runs': runs}, separators=(',', ':')))
    if '--preview' in sys.argv:
        d = sys.argv[sys.argv.index('--preview') + 1]
        base = np.asarray(Image.open(os.path.join(d, 'base.png')).convert('RGB')).astype(float)
        P = np.array(pal, float)
        o = base * (1 - cov[..., None]) + P[face] * cov[..., None]
        Image.fromarray(o.clip(0, 255).astype(np.uint8)).save(os.path.join(d, 'caps_14h.png'))
        np.save(os.path.join(d, 'cov.npy'), cov)


if __name__ == '__main__':
    main()
