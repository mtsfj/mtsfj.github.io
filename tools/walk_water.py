#!/usr/bin/env python3
"""The two near sidewalks' water in steady rain, as tools/road_water.py did the road's: a film over the open paving, the
water that collects where it really collects (along the kerb's back, in the settled flags, at the eaves' drip line) and
real puddles that hold a near-still mirror of the fronts over them, in the wet ground's map (assets/wet.webp: R wetness
stored halved, G the share of the ground under the water hidden by it, B still water), which street.js's wet pass turns
into the live reflection.

    (a module: tools/redraw_zones.py's zone 'walkwater' calls draw() on the street as the zones before it leave it, last;
     it changes no layer: it writes assets/wet.webp on the sidewalks only, from its before crop)
    python3 tools/walk_water.py --befores        once: the zone's before copies (tools/src/edits/walkwater_before_{city,
                                                 unlit}.webp, the painter's pixels, as redraw_zones.py lays them back) and
                                                 the wet ground's (walkwater_wet_before.webp), from the assets as they are
    python3 tools/walk_water.py --preview DIR    the puddles over the street, x2, and the map's R, B and G (nothing written)
    python3 tools/walk_water.py --drops          the puddles' cells for street.js's RING_WALK (where the rain's rings land)

What was there: the sidewalks less wet than the road (R 36-45 of 255, a smooth mottle), almost no still water (B over
200 on 8-11 % of them, G 0-14, none on the near left stretch): at 14 h a damp grey paving with faint streaks.

How water sits on a Japanese residential sidewalk in steady rain (checked on photographs of such streets at dusk in the
rain, and on the road bureau's guides: the sidewalk falls toward the carriageway, 2 % across as the standard (MLIT; 1 %
or less on permeable paving, which then holds water for a while once its pores are clogged)): the rain runs off toward the
kerb, where the paving meets the kerb stone a little low it stands in a thin strip; settled flags and the patched paving at
a pole's foot hold puddles; under the eaves, the noren and the machines' canopy the ground stays drier, with a wetter line
where the eaves drip just beyond them. All of it from one surface on the sidewalk's plane in the street's camera (VP (700,
615), f 959.5 px; the eye 1.41 m over the road, the sidewalk's top 0.15 m up: 1.26 m over it; the kerb's top from its face
at |X| 2.80 m to its back at 2.97 m, tools/kerb_stones.py), in millimetres of water:
- along each kerb's back: the cross-fall (FALL mm a metre) under a level at the kerb that wanders along the street
  (KERBSIDE), so the strip comes and goes, 0 to 0.3 m wide;
- the fronts' feet as the wet pass knows them (assets/wet_mirror.webp: each column's line where the ground meets what
  stands on it): within EAVE of a foot the paving is under the eaves and holds no new water (its wetness left as it was,
  drier than the open paving now), at EAVE the drip line (DRIP: a wetter line, a small pool where it is patchy-low);
- a few settled patches (DIPS: before the dojo, the dagashi-ya, the drinks machines, the bench and the oden on the left;
  by the pole's foot, before Ichiraku's step, by the bikes and the Center on the right), warped so no two are alike; the
  two at Ichiraku's step one puddle along it, lobed by its flags' own unevenness (LOBE), its ends round and short of the
  pole's foot and of the last columns the wet pass mirrors (it was two offset slabs, ending in stair steps and cut
  square: 22/12), no lobe of it alone past its far end; the drip line thins out before Ichiraku's corner, where its
  eave ends (DRIP's end: its fringe ended square at the last columns the wet pass mirrors, 25/12);
- over all of it the paving's own unevenness (a fractal value noise, ROUGH mm, its mean LEVEL under the water line), so
  the shores are ragged, lobed, with islands: no ellipse anywhere.
Each pixel takes SUB x SUB points of the ground it covers and is water when half of them are under water: crisp on the
pixel grid. A puddle, as the road's: R 128, B near 255 (the wet pass mirrors it nearly as a mirror, rippled by the rain),
G the share of the paving under it the water hides (Fresnel at the angle the eye, 1.26 m up, meets it: street.js then
mirrors the dim things there too, so a puddle before a lit front carries that front, one before a dark wall reads dark).
The sidewalk's water lies on the plane the fronts stand on, so the wet pass mirrors it about their feet as they are (its
road-only shift does not reach it). Only the sidewalk's ground: past the kerb's back, under the line where the column's
front meets the ground (so never on a front, a step, the machines, the bench, the bikes or the pole), never where the map
was dry (what stands on the paving, 2 px round it too); the road, the kerbs and the cross street exactly as they were.
Seeded: the same bytes each time. Needs numpy, scipy, Pillow.
"""
import os
import sys
import numpy as np
from PIL import Image
from scipy import ndimage as nd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from road_water import vnoise, noise1, save, N_WATER   # (the road's water: the same noise, the same water)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EDITS = os.path.join(ROOT, 'tools', 'src', 'edits')
OUT = os.path.join(ROOT, 'assets')
BOX = (0, 646, 1456, 816)                        # the zone: both near sidewalks (only their pixels are written)
VPX, VPY, F, EYE = 700.0, 615.0, 959.5, 1.26     # the street's camera; the eye over the sidewalk's top (1.41 - 0.15)
KB = 2.97                                        # the kerb's top, its back edge (|X|, m): the paving starts past it
ZMAX = 25.5                                      # (the straight run: the corners past it as they were)
FALL = 20.0                                      # the cross-fall toward the road (mm a metre: 2 %)
KERBSIDE = dict(mean=0.5, amp=4.5, cell=2.4, seed=(31, 32))   # the water's level at the kerb's back (mm), its wander (m)
EAVE = 0.5                                       # (m from a front's foot: under the eaves, the noren, the machines' canopy)
DRIP = dict(w=0.07, depth=4.5, cell=0.8, cut=0.4, end=60.0)   # the drip line: its half-width (m), its pools' depth (mm), patches;
                                                 # (end: px over which it thins out before EDGE's ramp at a front's near
                                                 # corner, where its eave ends: Ichiraku's, no square end to its fringe)
ROUGH = ((0.6, 0.9, 1.8), (0.25, 0.3, 1.1), (0.10, 0.12, 0.6), (0.045, 0.05, 0.35))   # the paving's unevenness: cells
                                                 # across, along (m), amplitude (mm)
LEVEL = 3.0                                      # (mm) the unevenness's mean under the water line
# the settled patches: X, Z (m), half-width across, half-length along (m), depth (mm)[, lobes (mm): LOBE]
DIPS = [(-3.75, 7.0, 0.5, 0.85, 8.0),           # before the dagashi-ya and the red machine
        (-3.4, 8.4, 0.45, 0.9, 8.0),            # before the drinks machines
        (-4.45, 6.5, 0.6, 0.6, 7.5),            # before the dojo (the frame's corner)
        (-3.75, 14.0, 0.55, 1.3, 7.0),          # before the bench
        (-3.9, 19.0, 0.5, 1.6, 6.5),            # before the oden
        (3.4, 7.8, 0.3, 0.75, 6.5, 2.2),        # by the pole's foot (its patched paving), on along Ichiraku's step (0.75:
                                                 # no lobe of it left alone past its far end, a dash by the pole: 25/12)
        (3.45, 7.28, 0.31, 0.4, 6.5, 2.2),      # before Ichiraku's step (with the one above: one puddle)
        (3.3, 11.0, 0.3, 0.9, 6.5),             # by the bikes
        (3.35, 13.8, 0.3, 1.4, 6.5),            # before the Center's side
        (3.45, 19.5, 0.35, 1.6, 6.0)]           # before the Center's corner
LOBE = (0.2, 0.25)                               # (the lobes' cells across, along, m: a flag's own unevenness under a patch)
EDGE = (24.0, 0.4)                               # (px from a column with no foot, mm lower a px nearer: no cut shore)
SUB = 4                                          # points a pixel, each way
FILM, SHEEN = 70.0, 64.0                         # the film on the open paving: R at least, B at least (the road's)
POOL_R, POOL_B = 128.0, (232.0, 255.0)          # a puddle: R, B (shallow -> deep); its G: hidden()
SHORE = (-1.0, 112.0, 150.0)                     # within this much (mm) of the water line: R, B at least
SEED = 61


def foot():
    """each column's foot (wet_mirror.webp's line: where the ground meets what stands on it) as |X| on the sidewalk's
    plane (m), NaN where the line is no front's foot (the far end's, the frame's foot)"""
    m = np.asarray(Image.open(os.path.join(OUT, 'wet_mirror.webp')).convert('RGB')).astype(float)[0]
    ym = 560 + m[:, 0] + m[:, 1] / 256
    zf = F * EYE / np.maximum(ym - VPY, 1e-3)
    xf = np.abs(np.arange(1456) + 0.5 - VPX) * zf / F
    return ym, np.where((ym > 650) & (ym < 815), xf, np.nan)


def ground(box=BOX):
    """the ground points of each pixel: X, Z (m), shape (rows, cols, SUB*SUB)"""
    x0, y0, x1, y1 = box
    o = (np.arange(SUB) + 0.5) / SUB
    ys = (np.arange(y0, y1)[:, None] + o[None, :]).reshape(-1)
    xs = (np.arange(x0, x1)[:, None] + o[None, :]).reshape(-1)
    Z = F * EYE / (ys - VPY)
    X = (xs[None, :] - VPX) * Z[:, None] / F
    Zg = np.broadcast_to(Z[:, None], X.shape)
    h, w = y1 - y0, x1 - x0
    split = lambda a: a.reshape(h, SUB, w, SUB).transpose(0, 2, 1, 3).reshape(h, w, SUB * SUB)
    return split(X), split(Zg)


def water(X, Z, dist, edge, corner=None):
    """the water's depth (mm; under 0: that far over the water line) at ground points X, Z (m), dist (m) from the front,
    edge (px) from the nearest column with no front's foot (the wet pass mirrors nothing there: the water ends short of it),
    corner (px) from the next one on the near side (away from the VP: a front's near corner; None: none)"""
    rough = np.zeros_like(X)
    for k, (cx, cz, a) in enumerate(ROUGH):
        rough += a * (vnoise(X / cx + 41.7, Z / cz, SEED + k) * 2 - 1)
    rough = rough + LEVEL
    s = np.abs(X) - KB
    # along the kerb's back: the cross-fall under the water's level there
    lv = np.where(X < 0, noise1(Z, KERBSIDE['cell'], KERBSIDE['seed'][0]), noise1(Z, KERBSIDE['cell'], KERBSIDE['seed'][1]))
    D = KERBSIDE['mean'] + KERBSIDE['amp'] * (lv * 2 - 1) - FALL * s
    # the drip line, just past the eaves
    n = vnoise(Z / DRIP['cell'] + 7.7, np.sign(X) * 3.0 + 0.5, SEED + 10)
    d = DRIP['depth'] * np.clip((n - DRIP['cut']) / (1 - DRIP['cut']), 0, 1)
    if corner is not None: d = d * np.clip((corner - EDGE[0]) / DRIP['end'], 0, 1)   # (thinning out as its eave ends)
    D = np.maximum(D, d * np.exp(-0.5 * ((dist - EAVE) / DRIP['w']) ** 2))
    # the settled patches, warped (lobed: their shores in bays and lobes, as the flags under them settle unevenly)
    for k, dip in enumerate(DIPS):
        dx, dz, a, b, dd = dip[:5]
        wu = (vnoise(X / 0.3 + 5.3 * k, Z / 0.4, SEED + 40 + k) - 0.5) * 0.8 * a
        wv = (vnoise(X / 0.3 + 9.1 * k, Z / 0.4, SEED + 70 + k) - 0.5) * 0.8 * b
        r2 = ((X + wu - dx) / a) ** 2 + ((Z + wv - dz) / b) ** 2
        p = dd * (1 - r2)
        if len(dip) > 5:
            p = p + dip[5] * (vnoise(X / LOBE[0] + 2.9 * k, Z / LOBE[1], SEED + 200 + k) * 2 - 1) * np.clip(1.5 - r2, 0, 1)
        D = np.maximum(D, p)
    D = D - rough - EDGE[1] * np.clip(EDGE[0] - edge, 0, None)
    return np.where(dist < EAVE - DRIP['w'], np.minimum(D, -5.0), D)   # (under the eaves: no standing water)


def hidden(box=BOX):
    """the share of the paving under a puddle the water hides (G, 0..255), row by row: (1 - R)^2 of the light comes back
    through the surface, R water's unpolarised Fresnel reflectance at the angle the eye (1.26 m up) meets the sidewalk"""
    x0, y0, x1, y1 = box
    Z = F * EYE / (np.arange(y0, y1) + 0.5 - VPY)
    ci = EYE / np.hypot(Z, EYE); si = Z / np.hypot(Z, EYE)
    ct = np.sqrt(1 - (si / N_WATER) ** 2)
    R = 0.5 * (((ci - N_WATER * ct) / (ci + N_WATER * ct)) ** 2 + ((ct - N_WATER * ci) / (ct + N_WATER * ci)) ** 2)
    return np.broadcast_to((255 * (1 - (1 - R) ** 2))[:, None], (y1 - y0, x1 - x0))


def plan(wet, box=BOX):
    """the new wet ground in the box (R, G, B) from its before crop; and the masks"""
    x0, y0, x1, y1 = box
    ym, xf = foot()
    yc, xc = np.mgrid[y0:y1, x0:x1] + 0.5
    Zc = F * EYE / (yc - VPY); Xc = (xc - VPX) * Zc / F
    # (a foot at the kerb is the pole's, not a front's: there the fronts' line on either side of it)
    pole = np.isfinite(xf) & (xf < KB + 0.6); ok = np.isfinite(xf) & ~pole; xd = xf.copy()
    xd[pole] = np.interp(np.nonzero(pole)[0], np.nonzero(ok)[0], xf[ok])
    dist_c = xd[x0:x1][None, :] - np.abs(Xc)                       # (from the column's front, m; NaN: no front)
    dry = nd.binary_dilation(wet[..., 0] == 0, iterations=2)       # (what stands on the paving, and 2 px round it)
    walk = (np.abs(Xc) >= KB + 0.03) & (Zc <= ZMAX) & (yc >= ym[x0:x1][None, :] + 1.5) & np.isfinite(dist_c) & ~dry
    X, Z = ground(box)
    dist = np.where(np.isfinite(dist_c), dist_c, -1.0)[..., None] + 0 * X
    edge = nd.distance_transform_edt(np.isfinite(xf))[x0:x1][None, :, None] + 0 * X
    # (a front's near corner: the next column with no foot away from the VP; on the left none, the frame's edge)
    c = np.arange(len(xf)); gap = np.where(np.isfinite(xf), np.inf, c)
    right = np.minimum.accumulate(gap[::-1])[::-1] - c; left = c - np.maximum.accumulate(np.where(np.isfinite(gap), gap, -np.inf))
    corner = np.where(c + 0.5 >= VPX, right, left)[x0:x1][None, :, None] + 0 * X
    Wd = water(X, Z, dist, edge, corner)
    cov = (Wd > 0).mean(-1)
    depth = np.where(Wd > 0, Wd, 0).sum(-1) / np.maximum((Wd > 0).sum(-1), 1)
    top = Wd.max(-1)
    pool = walk & (cov >= 0.5)
    shore = walk & ~pool & (top > SHORE[0])
    out = wet.copy()
    R, G, B = out[..., 0], out[..., 1], out[..., 2]
    # the film on the open paving, coming in over the eaves' edge (its edge ragged as the rain blows)
    jit = (vnoise(Xc / 0.2 + 3.1, Zc / 0.3, SEED + 99) - 0.5) * 0.12
    k = np.clip((np.nan_to_num(dist_c, nan=-1.0) - EAVE + 0.05 + jit) / 0.15, 0, 1) * walk
    R[:] = np.maximum(R, R + (FILM - R) * k); B[:] = np.maximum(B, B + (SHEEN - B) * k)
    R[shore] = np.maximum(R[shore], SHORE[1]); B[shore] = np.maximum(B[shore], SHORE[2])
    kd = np.clip(depth / 4.0, 0, 1)
    R[pool] = np.maximum(R[pool], POOL_R)
    B[pool] = np.maximum(B[pool], POOL_B[0] + (POOL_B[1] - POOL_B[0]) * kd[pool])
    G[pool] = np.maximum(G[pool], hidden(box)[pool])
    return dict(new=out, walk=walk, pool=pool, shore=shore)


def wet_before():
    return np.asarray(Image.open(os.path.join(EDITS, 'walkwater_wet_before.webp')).convert('RGB')).astype(float)


def puddles(pool, box=BOX, cell=(12, 4)):
    """the drops' landing boxes in the puddles (RING_WALK: centre x, y, half-sizes on screen), as road_water.puddles()"""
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
    """The zone: the wet ground written on the sidewalks (no layer changes); returns what changed in the layers (nothing)."""
    x0, y0, x1, y1 = box
    H, W = city.shape[:2]
    P = plan(wet_before(), box)
    w = np.asarray(Image.open(os.path.join(OUT, 'wet.webp')).convert('RGB')).astype(float).copy()
    sub = w[y0 - 600:y1 - 600, x0:x1]
    sub[P['walk']] = P['new'][P['walk']]
    save(w, os.path.join(OUT, 'wet.webp'), 'RGB')
    lab, n = nd.label(P['pool'])
    print('walkwater: the sidewalks %d px, still water %d px in %d pools, shore %d px' % (
        int(P['walk'].sum()), int(P['pool'].sum()), n, int(P['shore'].sum())))
    return np.zeros((H, W), bool)


def befores():
    """the zone's before copies, as road_water.befores() makes its own"""
    import redraw_zones as rz
    x0, y0, x1, y1 = BOX
    for tag, f in (('city', 'layer_city_off'), ('unlit', 'street_unlit')):
        a = np.asarray(Image.open(os.path.join(ROOT, 'assets', f + '.webp')).convert('RGBA')).copy()
        for name, cfg in rz.ZONES.items():
            if name == 'walkwater': continue
            bx0, by0, bx1, by1 = cfg['box']
            a[by0:by1, bx0:bx1] = np.asarray(Image.open(os.path.join(EDITS, f'{name}_before_{tag}.webp')).convert('RGBA'))
        save(a[y0:y1, x0:x1], os.path.join(EDITS, f'walkwater_before_{tag}.webp')); print('walkwater_before_' + tag)
    w = np.asarray(Image.open(os.path.join(ROOT, 'assets', 'wet.webp')).convert('RGB'))
    save(w[y0 - 600:y1 - 600, x0:x1], os.path.join(EDITS, 'walkwater_wet_before.webp'), 'RGB'); print('walkwater_wet_before')


def preview(d):
    """the puddles (cyan), shores (blue) and film's reach (a tint) over the street, x2; the maps before and after"""
    x0, y0, x1, y1 = BOX
    city = np.asarray(Image.open(os.path.join(ROOT, 'assets', 'layer_city_off.webp')).convert('RGB')).astype(float)[y0:y1, x0:x1]
    wb = wet_before(); P = plan(wb)
    os.makedirs(d, exist_ok=True)
    o = city.copy()
    o[P['walk']] = o[P['walk']] * 0.8 + np.array([40, 30, 0]) * 0.2 * 4
    o[P['shore']] = [40, 80, 200]; o[P['pool']] = [0, 230, 255]
    img = np.concatenate([city, o], 0)
    Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).resize((img.shape[1] * 2, img.shape[0] * 2), Image.NEAREST).save(os.path.join(d, 'walkwater_x2.png'))
    def sheet(a):
        r = np.clip(a[..., 0] * 2, 0, 255); b = a[..., 2]; g = np.clip(a[..., 1] * 2, 0, 255)
        return np.concatenate([np.stack([r] * 3, -1), np.stack([b] * 3, -1), np.stack([g] * 3, -1)], 0)
    Image.fromarray(np.concatenate([sheet(wb), sheet(P['new'])], 1).astype(np.uint8)).save(os.path.join(d, 'walkwater_maps.png'))
    lab, n = nd.label(P['pool'])
    print('sidewalks %d px; still water %d px in %d pools; shore %d; drops boxes %d' % (
        P['walk'].sum(), P['pool'].sum(), n, P['shore'].sum(), len(puddles(P['pool']))))


if __name__ == '__main__':
    if '--befores' in sys.argv:
        befores()
    elif '--preview' in sys.argv:
        preview(sys.argv[sys.argv.index('--preview') + 1])
    elif '--drops' in sys.argv:
        print(','.join('[%d,%d,%d,%d]' % b for b in puddles(plan(wet_before())['pool'])))
