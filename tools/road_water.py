#!/usr/bin/env python3
"""The road's water in steady rain: a film over the whole carriageway, the water that collects where it really collects
(along both kerbs, in the wheel ruts, in a few shallow dips, before the far crossing) and real puddles that hold a near-still
mirror of the street, in the wet ground's map (assets/wet.webp: R wetness stored halved, G the share of the ground under
the water hidden by it, B still water), which street.js's wet pass turns into the live reflection.

    (a module: tools/redraw_zones.py's zone 'roadwater' calls draw() on the street as the zones before it leave it, last;
     it changes no layer: it writes assets/wet.webp on the road, from its before crop)
    python3 tools/road_water.py --befores        once: the zone's before copies (tools/src/edits/roadwater_before_{city,
                                                 unlit}.webp: the painter's pixels, as redraw_zones.py lays every zone's
                                                 before copies back) and the wet ground's (roadwater_wet_before.webp),
                                                 from the assets as they are
    python3 tools/road_water.py --preview DIR    the map's R, B and G on the road before and after, x2 (nothing written)
    python3 tools/road_water.py --drops          the puddles' cells for street.js's RING_PUD (where the rain's rings land)

What was there: between the kerbs the road was barely wet (R 10-67 of 255, a smooth mottle) and held no still water at
all but for the painter's ten small puddles (B 255, smooth ovals): at 14 h a dull damp asphalt, the reflections only on
the sidewalks.

How a street drains in steady rain (checked on photographs of Japanese residential streets at dusk in the rain, and on
the drainage manuals: a paved road is crowned, 1.5-2 % across, so the rain runs to both edges and stands in a strip along
the kerb's foot; the wheels wear two shallow ruts in each lane that hold long narrow pools; settled patches hold puddles;
water stands before a crossing, where the street's fall meets the cross street's crown): all of it from one surface on
the ground plane in the street's camera (VP (700, 615), f 959.5 px, the eye 1.41 m; the kerbs' faces at |X| 2.80 m,
tools/kerb_stones.py; the wheel paths at +-0.55 and +-2.05 m, tools/zebra_crossing.py), in millimetres of water:
- along each kerb: the crown's fall (CROWN mm a metre) under a water level at the kerb that wanders along the street
  (GUTTER: 3 to 13 mm, its own noise each side, less the asphalt's unevenness), so the strip is 0 to 0.45 m wide,
  wider in the low stretches and where the painter put his gutter puddles (DIPS);
- in each wheel path: a rut (RUT: its width, its depth wandering along the street, so it holds a pool here and is dry
  there);
- a few shallow dips (DIPS: where the painter put his puddles, and a few more in the lanes and by the kerbs), warped so no
  two are alike;
- before the far crossing, between the stop line and the zebra and just before the line (POND), patchy;
- over all of it the asphalt's own unevenness (a fractal value noise in metres, ROUGH mm), so the shores are ragged,
  lobed, with islands: no ellipse anywhere.
Each pixel takes SUB x SUB points of the ground it covers: it is water when at least half of them are under water
(crisp on the pixel grid, the far ones flattened and thin by the perspective itself, a far pixel 30 cm long). A puddle:
B near 255 (still water: the wet pass mirrors nearly as a mirror, rippled by the rain), R 128 (as wet as the painter's
puddles), G the share of the lit asphalt under it the water hides (Fresnel: (1 - R)^2 of its light comes back through the
surface, half of it at the frame's foot, 90 % by the crossing; street.js then mirrors the dim things there too, not only
the lights, since that mirror is all one sees there: a puddle under a dark wall reads dark, one under a lit front
carries its light, one in the middle Fuji's flank and the far city); a point just short of being under water (its shore,
a rut's damp sheen) smoother and wetter;
everywhere else the film: R at least FILM (the painter's mottle over it), B at least SHEEN (a rough mirror: the wet pass
draws its lights out in streaks). The paint (the lines, 止まれ, the zebra: lighter than the asphalt by PAINT in the
layer) stands proud of the water: its wet ground as the paint tools wrote it, the film's wetness at least a little
under the asphalt's. The kerbs, the sidewalks and the cross street's far kerb are left as they were; in the crossing
between the two corners the film only. Seeded: the same bytes each time. Needs numpy, scipy, Pillow.
"""
import os
import sys
import numpy as np
from PIL import Image
from scipy import ndimage as nd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EDITS = os.path.join(ROOT, 'tools', 'src', 'edits')
OUT = os.path.join(ROOT, 'assets')
BOX = (330, 647, 1080, 816)                      # the zone: the road between the kerbs, from the far crossing down
VPX, VPY, F, EYE = 700.0, 615.0, 959.5, 1.41     # the street's ground model
KERB = 2.80                                      # the kerbs' faces (|X|, m): the road's edge
ZMAX = 26.3                                      # the kerbs' straight run ends (the corners past it as they were)
CROSS = (601, 800)                               # between the corners (columns): the crossing's film, rows 647-666
CROWN = 18.0                                     # the crown's fall toward each kerb (mm a metre: 1.8 %)
GUTTER = dict(mean=8.0, amp=5.0, cell=2.6, seed=(11, 12))      # the water's depth at each kerb (mm), its wander along (m)
WHEELS, RUT = (-2.05, -0.55, 0.55, 2.05), dict(w=0.13, depth=9.5, cell=1.7, cut=0.45)   # the ruts (m; mm; m; dry share)
POND = dict(z=(17.6, 22.9), depth=8.5, cell=(0.9, 0.7), cut=0.4)   # before the far crossing (Z m), its depth (mm), its patches
ROUGH = ((0.55, 0.8, 2.2), (0.24, 0.32, 1.3), (0.10, 0.13, 0.75), (0.045, 0.055, 0.4))   # the asphalt's unevenness:
                                                 # cells across, along (m), amplitude (mm)
LEVEL = 5.0                                      # (mm) the unevenness's mean under the water line: shallow hollows stay dry
# the dips: X, Z (m), half-width across, half-length along (m), depth (mm); the first ten where the painter put his
# puddles (his ovals read at their centres), the rest settled patches in the lanes
DIPS = [(-2.63, 12.3, 0.45, 1.2, 9.0), (-2.68, 15.5, 0.35, 1.3, 8.0), (-2.65, 8.6, 0.55, 1.0, 9.0), (2.62, 8.3, 0.6, 1.1, 10.0),
        (2.54, 18.5, 0.4, 1.6, 8.0), (2.66, 13.1, 0.5, 1.3, 9.0), (1.84, 9.2, 0.45, 0.9, 8.0), (0.27, 7.6, 0.4, 0.55, 7.0),
        (-1.79, 15.9, 0.35, 1.0, 7.0), (-1.37, 24.8, 0.4, 1.1, 6.0),
        (-0.75, 10.4, 0.5, 0.85, 8.0), (1.15, 12.0, 0.55, 1.2, 8.0), (-0.35, 18.8, 0.6, 1.4, 6.5), (0.95, 16.0, 0.4, 1.1, 7.0),
        (-1.55, 8.2, 0.5, 0.7, 8.0), (2.05, 21.5, 0.5, 1.5, 6.5), (1.05, 8.0, 0.55, 0.8, 9.0), (-2.55, 10.5, 0.4, 1.4, 9.0),
        (2.55, 11.0, 0.45, 1.5, 9.0), (0.6, 13.6, 0.35, 1.2, 8.0)]
SUB = 4                                          # points a pixel, each way
FILM, SHEEN = 70.0, 64.0                         # the film: R at least (wet 0.55), B at least (a rough mirror)
POOL_R, POOL_B = 128.0, (232.0, 255.0)          # a puddle: R, B (shallow -> deep); its G: hidden()
N_WATER = 1.333                                  # (water's index: the Fresnel reflectance of the puddles' surface)
SHORE = (-1.2, 112.0, 150.0)                     # within this much (mm) of the water line: R, B at least
PAINT = 30.0                                     # the paint: this much lighter than the row's asphalt (luminance)
PAINT_FILM = 0.8                                 # (its film's wetness: this share of the asphalt's)
SEED = 53
LUMA = np.array([0.299, 0.587, 0.114])


def vnoise(u, v, seed):
    """value noise on a lattice of unit cells (smooth between them), 0..1"""
    G = np.random.default_rng(seed).random((256, 256))
    i0, j0 = np.floor(u).astype(int), np.floor(v).astype(int); fu, fv = u - i0, v - j0
    fu, fv = fu * fu * (3 - 2 * fu), fv * fv * (3 - 2 * fv)
    g = lambda i, j: G[np.mod(j, 256), np.mod(i, 256)]
    return (g(i0, j0) * (1 - fu) + g(i0 + 1, j0) * fu) * (1 - fv) + (g(i0, j0 + 1) * (1 - fu) + g(i0 + 1, j0 + 1) * fu) * fv


def noise1(z, cell, seed):
    """a smooth noise along the street (Z, m), 0..1"""
    return vnoise(z / cell, np.zeros_like(z) + 0.5, seed)


def ground(box=BOX):
    """the ground points of each pixel: X, Z (m), shape (rows, cols, SUB*SUB); rows under the horizon only"""
    x0, y0, x1, y1 = box
    o = (np.arange(SUB) + 0.5) / SUB
    ys = (np.arange(y0, y1)[:, None] + o[None, :]).reshape(-1)       # sub-rows
    xs = (np.arange(x0, x1)[:, None] + o[None, :]).reshape(-1)       # sub-columns
    Z = F * EYE / (ys - VPY)
    X = (xs[None, :] - VPX) * Z[:, None] / F
    Zg = np.broadcast_to(Z[:, None], X.shape)
    h, w = y1 - y0, x1 - x0
    split = lambda a: a.reshape(h, SUB, w, SUB).transpose(0, 2, 1, 3).reshape(h, w, SUB * SUB)
    return split(X), split(Zg)


def water(X, Z):
    """the water's depth (mm; under 0: that far over the water line) at ground points X, Z (m)"""
    rough = np.zeros_like(X)
    for k, (cx, cz, a) in enumerate(ROUGH):
        rough += a * (vnoise(X / cx + 17.3, Z / cz, SEED + k) * 2 - 1)
    rough = rough + LEVEL
    ax = np.abs(X)
    # along each kerb: the crown's fall under the water's level at the kerb
    lv = np.where(X < 0, noise1(Z, GUTTER['cell'], GUTTER['seed'][0]), noise1(Z, GUTTER['cell'], GUTTER['seed'][1]))
    lv = GUTTER['mean'] + GUTTER['amp'] * (lv * 2 - 1)
    D = lv - CROWN * (KERB - ax)
    # the ruts
    for i, xw in enumerate(WHEELS):
        n = noise1(Z, RUT['cell'], SEED + 20 + i)
        d = RUT['depth'] * np.clip((n - RUT['cut']) / (1 - RUT['cut']), 0, 1) ** 0.8
        D = np.maximum(D, d * np.exp(-0.5 * ((X - xw) / RUT['w']) ** 2))
    # the dips, warped
    for k, (dx, dz, a, b, d) in enumerate(DIPS):
        wu = (vnoise(X / 0.35 + 5.1 * k, Z / 0.45, SEED + 40 + k) - 0.5) * 0.7 * a
        wv = (vnoise(X / 0.35 + 9.7 * k, Z / 0.45, SEED + 70 + k) - 0.5) * 0.7 * b
        r2 = ((X + wu - dx) / a) ** 2 + ((Z + wv - dz) / b) ** 2
        D = np.maximum(D, d * (1 - r2))
    # before the far crossing: a shallow, patchy sheet across the road
    z0, z1 = POND['z']
    env = np.clip(np.minimum(Z - z0, z1 - Z) / 0.8, 0, 1)
    pat = vnoise(X / POND['cell'][0] + 3.3, Z / POND['cell'][1], SEED + 90)
    D = np.maximum(D, POND['depth'] * env * np.clip((pat - POND['cut']) / (1 - POND['cut']), 0, 1))
    return D - rough


def road_mask(box=BOX):
    """the road's pixels in the box (by their centres): between the kerbs' faces up to the corners, then the crossing
    between them"""
    x0, y0, x1, y1 = box
    yc, xc = np.mgrid[y0:y1, x0:x1] + 0.5
    Z = F * EYE / (yc - VPY); X = (xc - VPX) * Z / F
    near = (np.abs(X) < KERB - 0.02) & (Z <= ZMAX)
    cross = (yc < VPY + F * EYE / ZMAX) & (xc >= CROSS[0]) & (xc < CROSS[1])
    return near, cross


def hidden(box=BOX):
    """the share of the asphalt under a puddle that the water hides (G, 0..255), row by row: the light that reaches the
    bottom and comes back passes the surface twice, (1 - R)^2 of it, R the unpolarised Fresnel reflectance of water at
    the angle the eye (1.41 m up) meets the ground there (78 deg at the frame's foot, 87 deg by the crossing)"""
    x0, y0, x1, y1 = box
    Z = F * EYE / (np.arange(y0, y1) + 0.5 - VPY)
    ci = EYE / np.hypot(Z, EYE); si = Z / np.hypot(Z, EYE)
    ct = np.sqrt(1 - (si / N_WATER) ** 2)
    R = 0.5 * (((ci - N_WATER * ct) / (ci + N_WATER * ct)) ** 2 + ((ct - N_WATER * ci) / (ct + N_WATER * ci)) ** 2)
    return np.broadcast_to((255 * (1 - (1 - R) ** 2))[:, None], (y1 - y0, x1 - x0))


def paint_mask(V, road):
    """the paint's pixels (lines, 止まれ, the zebra): lighter than the asphalt round them by PAINT (the asphalt: the lower
    quartile of the road's pixels within 3 rows, so the stop line, which fills its rows, is read against the rows by it)"""
    L = V @ LUMA
    h = L.shape[0]
    lo = np.array([np.percentile(L[max(r - 3, 0):r + 4][road[max(r - 3, 0):r + 4]], 25) if road[max(r - 3, 0):r + 4].any() else 0
                   for r in range(h)])
    return road & (L > lo[:, None] + PAINT)


def plan(V, wet, box=BOX):
    """the new wet ground in the box (R, G, B) from its before crop and the layer's pixels; and the masks"""
    near, cross = road_mask(box)
    road = near | cross
    paint = paint_mask(V, road)
    X, Z = ground(box)
    Wd = water(X, Z)
    cov = (Wd > 0).mean(-1)
    depth = np.where(Wd > 0, Wd, 0).sum(-1) / np.maximum((Wd > 0).sum(-1), 1)
    top = Wd.max(-1)
    pool = near & (cov >= 0.5) & ~paint
    shore = near & ~pool & (top > SHORE[0]) & ~paint
    out = wet.copy()
    R, G, B = out[..., 0], out[..., 1], out[..., 2]
    # the film, over all the road (the painter's mottle over it); the paint a little less wet, its smoothness its own
    asph = road & ~paint
    R[asph] = np.maximum(R[asph], FILM); B[asph] = np.maximum(B[asph], SHEEN)
    R[paint] = np.maximum(R[paint], FILM * PAINT_FILM)
    # the shore and the damp ruts: wetter, smoother
    R[shore] = np.maximum(R[shore], SHORE[1]); B[shore] = np.maximum(B[shore], SHORE[2])
    # the puddles: still water
    k = np.clip(depth / 4.0, 0, 1)
    R[pool] = np.maximum(R[pool], POOL_R)
    B[pool] = np.maximum(B[pool], POOL_B[0] + (POOL_B[1] - POOL_B[0]) * k[pool])
    G[pool] = np.maximum(G[pool], hidden(box)[pool])
    return dict(new=out, road=road, pool=pool, shore=shore, paint=paint)


def save(a, path, mode='RGBA'):
    Image.fromarray(np.clip(np.round(a), 0, 255).astype(np.uint8), mode).save(path, 'WEBP', lossless=True, quality=100, method=6, exact=True)


def wet_before():
    return np.asarray(Image.open(os.path.join(EDITS, 'roadwater_wet_before.webp')).convert('RGB')).astype(float)


def puddles(pool, box=BOX, cell=(12, 4)):
    """the drops' landing boxes in the puddles for street.js (RING_PUD: centre x, y, half-sizes on screen): the puddles cut in
    cells of cell px, each cell mostly still water one box (its water's centre, the cell's half-sizes)"""
    x0, y0 = box[:2]; cw, ch = cell; out = []
    h, w = pool.shape
    for r in range(0, h - ch + 1, ch):
        for c in range(0, w - cw + 1, cw):
            m = pool[r:r + ch, c:c + cw]
            if m.mean() >= 0.7:
                yy, xx = np.nonzero(m)
                out.append((int(round(x0 + c + xx.mean() + 0.5)), int(round(y0 + r + yy.mean() + 0.5)), cw // 2, ch // 2))
    return out


def draw(city, unlit, box=BOX):
    """The zone: the wet ground written on the road (no layer changes); returns what changed in the layers (nothing)."""
    x0, y0, x1, y1 = box
    H, W = city.shape[:2]
    wet = wet_before()
    P = plan(np.asarray(city[y0:y1, x0:x1, :3], float), wet, box)
    w = np.asarray(Image.open(os.path.join(OUT, 'wet.webp')).convert('RGB')).astype(float).copy()
    w[y0 - 600:y1 - 600, x0:x1] = P['new']
    save(w, os.path.join(OUT, 'wet.webp'), 'RGB')
    lab, n = nd.label(P['pool'])
    print('roadwater: the road %d px, still water %d px in %d pools, shore %d px, paint kept %d px' % (
        int(P['road'].sum()), int(P['pool'].sum()), n, int(P['shore'].sum()), int(P['paint'].sum())))
    return np.zeros((H, W), bool)


def befores():
    """the zone's before copies: the layers as redraw_zones.py leaves them once it has laid every zone's before copies back
    (the painter's pixels; this zone's own left out), the wet ground's from the asset as it is"""
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import redraw_zones as rz
    x0, y0, x1, y1 = BOX
    for tag, f in (('city', 'layer_city_off'), ('unlit', 'street_unlit')):
        a = np.asarray(Image.open(os.path.join(ROOT, 'assets', f + '.webp')).convert('RGBA')).copy()
        for name, cfg in rz.ZONES.items():
            if name == 'roadwater': continue
            bx0, by0, bx1, by1 = cfg['box']
            a[by0:by1, bx0:bx1] = np.asarray(Image.open(os.path.join(EDITS, f'{name}_before_{tag}.webp')).convert('RGBA'))
        save(a[y0:y1, x0:x1], os.path.join(EDITS, f'roadwater_before_{tag}.webp')); print('roadwater_before_' + tag)
    w = np.asarray(Image.open(os.path.join(ROOT, 'assets', 'wet.webp')).convert('RGB'))
    save(w[y0 - 600:y1 - 600, x0:x1], os.path.join(EDITS, 'roadwater_wet_before.webp'), 'RGB'); print('roadwater_wet_before')


def preview(d):
    """the map's R (x2) and B on the road before and after, x2; the drops' boxes (nothing written in assets/)"""
    x0, y0, x1, y1 = BOX
    city = np.asarray(Image.open(os.path.join(ROOT, 'assets', 'layer_city_off.webp')).convert('RGB')).astype(float)
    wb = wet_before()
    P = plan(city[y0:y1, x0:x1], wb)
    os.makedirs(d, exist_ok=True)
    def sheet(a):
        r = np.clip(a[..., 0] * 2, 0, 255); b = a[..., 2]; g = np.clip(a[..., 1] * 4, 0, 255)
        return np.concatenate([np.stack([r] * 3, -1), np.stack([b] * 3, -1), np.stack([g] * 3, -1)], 0)
    img = np.concatenate([sheet(wb), sheet(P['new'])], 1)
    Image.fromarray(img.astype(np.uint8)).resize((img.shape[1] * 2, img.shape[0] * 2), Image.NEAREST).save(os.path.join(d, 'roadwater_maps_x2.png'))
    lab, n = nd.label(P['pool'])
    print('still water %d px in %d pools; shore %d; paint %d; drops boxes %d' % (P['pool'].sum(), n, P['shore'].sum(), P['paint'].sum(), len(puddles(P['pool']))))


if __name__ == '__main__':
    if '--befores' in sys.argv:
        befores()
    elif '--preview' in sys.argv:
        preview(sys.argv[sys.argv.index('--preview') + 1])
    elif '--drops' in sys.argv:
        x0, y0, x1, y1 = BOX
        city = np.asarray(Image.open(os.path.join(ROOT, 'assets', 'layer_city_off.webp')).convert('RGB')).astype(float)
        print(','.join('[%d,%d,%d,%d]' % b for b in puddles(plan(city[y0:y1, x0:x1], wet_before())['pool'])))
