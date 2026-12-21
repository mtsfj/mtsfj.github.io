#!/usr/bin/env python3
"""The oden's light box over its eave: its おでん re-inked by hand, pixel by pixel, on the box's own glow (a review of
the day street: the box's kana were the softest letters of the street, smeared and blotchy beside Ichiraku's crisp board
and the dagashi-ya's redrawn だがし; a font without antialias was too thin at this size, or closed its counters in bold).

    (a module: tools/redraw_zones.py's zone 'odensign', after 'oden', calls draw() on the street as the zones before it
    leave it: the face's pixels in both layers; and it writes the box's lit - off diffs, assets/oden_sign_dn.webp and
    assets/oden_sign_up.webp, which assets/street.js lays over ODEN.sign: the same bytes each time)
    python3 tools/oden_sign.py --zone          the zone alone, where tools/redraw_zones.py cannot run whole (zone())
    python3 tools/oden_sign.py --preview DIR   the box now and re-inked, lit and off, x8 (nothing written to the repository)
    python3 tools/oden_sign.py --before        once: its inputs as they were (tools/src/edits/odensign_before_*.webp)

What was there: a red box seen at a grazing angle on the oden's front (its face's top and bottom on rays to the street's
vanishing point), its face lit from inside (R ~205, a little dimmer to its top left), the painter's おでん on it in a dark
plum ink, tall and narrow as the face is foreshortened, each kana a step lower than the one before along the slope; its
strokes blotchy, their edges three or four tones deep.

Here:
- the face (FACE): the box's lit pixels in the painter's layer, less its rim (one pixel all round) and its last lit row
  (under it, its lip and its teeth of light, kept as painted);
- the old ink taken out: the face's pixels darker than its light by more than OLD_DROP (the kana and their soft rims),
  filled with the face's own light, the light of its clean pixels low-passed (a normalised gaussian, GLOW_SIGMA) plus his
  grain: the residual of one of those clean pixels, picked by a fixed hash of the place (GRAIN: so much of it);
- the new ink (GLYPHS): the three kana drawn here as character grids on the scene's pixels, in the painter's places
  and sizes and with his rhythm (heavy bar and dakuten, a solid loop to お, the strokes two pixels where they can be,
  the counters open), upright, each one lower than the last along the face, the bottoms on his; '#' his ink, '+' and ':'
  half and a quarter of it over the face (a stroke's end, a curve's inside corner), '.' the face;
- his ink (INK): the median of the old ink's darkest third, in each picture its own; a stroke's pixel that ink times the
  face's light there (BACKLIT: the light through the print) and a level or two of a fixed hash (the painter's hand);
- the three pictures done alike, each with its own light, grain and ink: the street layer (lit), the street with its
  power out (street_unlit: the box lit there too, street.js takes it down by the diff) and the box off (the layer less
  the diff before: dn_before, up_before); the diffs then the new lit less the new off (and the other way), on the pixels
  that changed; elsewhere as they were.

Needs Pillow, numpy, scipy."""
import os
import sys
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EDITS = os.path.join(ROOT, 'tools', 'src', 'edits')
ASSETS = os.path.join(ROOT, 'assets')
NAME = 'odensign'
SIGN = (452, 462, 68, 90)                     # (street.js ODEN.sign: the diffs' box, x, y, w, h)
BOX = (479, 488, 504, 530)                    # the zone (x0, y0, x1, y1): the face and its rim
# the face's interior, column by column (x, its first row, its last row): the box's lit pixels in the painter's layer
# (its red over 110, closed, its holes filled) less its rim (a pixel all round) and its last lit row (y = 520 + 0.4 (x -
# 480), rounded: under it, its lip and its teeth of light)
FACE = [(480, 495, 518), (481, 489, 519), (482, 489, 520), (483, 489, 520), (484, 489, 521), (485, 490, 521),
        (486, 491, 521), (487, 492, 522), (488, 493, 522), (489, 494, 523), (490, 494, 523), (491, 495, 523),
        (492, 495, 524), (493, 496, 524), (494, 497, 525), (495, 497, 525), (496, 498, 525), (497, 498, 526),
        (498, 499, 526), (499, 499, 527), (500, 500, 527), (501, 501, 527), (502, 505, 527)]
OLD_DROP = 12.0                               # (old ink: a face pixel's red this far under the face's light there)
INK_EDGE = 0.86                               # (and the ink's core: under 0.86 of the brightest round it, 9 x 9)
GLOW_SIGMA = 2.0                              # (the face's light: its clean pixels low-passed)
GRAIN = 0.9                                   # (his grain in the fill: so much of a clean pixel's residual)
BACKLIT = 0.12                                # (the ink's share of the face's light round its mean)
WOBBLE = 6.0                                  # (the ink's levels: +-3 by a fixed hash)
LEVELS = {'#': 1.0, '+': 0.55, ':': 0.28, '.': 0.0}
# おでん, each kana a grid at its top left corner (scene px); the face's interior runs x 480-502
GLYPHS = [
    (480, 494, [        # お  x 480-487, y 494-516: its stem two pixels, the bar across it, the dot over its end, the arch
        "..+#....",     # into the belly, the loop at the stem's foot solid but for its eye
        "..##....",
        "..##..#.",
        "..##..##",
        "..##..+#",
        "######..",
        "+#####..",
        "..##....",
        "..##....",
        "..##....",
        "..##.##.",
        "..###.##",
        "..##..##",
        ".+##..##",
        ".###..##",
        "####..##",
        "##.#..##",
        "##.#..##",
        "##.#..##",
        "####.##+",
        ".###.##.",
        ".+##+#..",
        "..##:...",
    ]),
    (489, 497, [        # で  x 489-497, y 497-519: the dakuten two ticks, the bar three rows, the stroke a C under it
        ".........",
        ".......#.",
        ".....#.+#",
        ".....+#..",
        ":####....",
        "######...",
        "######+..",
        "..###....",
        ".###.....",
        ".##......",
        "##.......",
        "##.......",
        "##.......",
        "##.......",
        "##.......",
        "##.......",
        "##.......",
        ".##......",
        ".##......",
        ".###.....",
        "..####...",
        "....##...",
        ".....:...",
    ]),
    (496, 503, [        # ん  x 496-502, y 503-521: the long stroke down to the left, the arch off it, its tail rising
        "...##..",
        "...##..",
        "...#...",
        "..##...",
        "..#....",
        "..#....",
        ".##....",
        ".###...",
        ".####..",
        "##..#..",
        "##..#..",
        "#...#..",
        "#...#..",
        "#...#..",
        "#...#.#",
        "#...#.#",
        "#...#.#",
        "#...+#.",
        "+......",
    ]),
]


def load(p, mode='RGBA'):
    return np.asarray(Image.open(p).convert(mode)).astype(float)


def save(a, p, mode='RGBA'):
    Image.fromarray(np.clip(np.round(a), 0, 255).astype(np.uint8), mode).save(p, 'WEBP', lossless=True, quality=100,
                                                                            method=6, exact=True)


def hashu(x, y, k):
    """A fixed hash of a place, 0..1 (arrays of ints)."""
    h = (x.astype(np.uint64) * np.uint64(374761393) + y.astype(np.uint64) * np.uint64(668265263) + np.uint64(k * 2654435761)) & np.uint64(0xFFFFFFFF)
    h = ((h ^ (h >> np.uint64(13))) * np.uint64(1274126177)) & np.uint64(0xFFFFFFFF)
    return ((h ^ (h >> np.uint64(16))) & np.uint64(0xFFFFFF)).astype(float) / float(0x1000000)


def grid():
    x0, y0, x1, y1 = BOX
    return np.mgrid[y0:y1, x0:x1]


def face(sub):
    """The face's interior over BOX (FACE), and its old ink, from the painter's pixels."""
    R = sub[..., 0]; ys, xs = grid()
    inner = np.zeros(R.shape, bool)
    for x, a, b in FACE:
        inner[:, x - BOX[0]] = (ys[:, 0] >= a) & (ys[:, 0] <= b)
    core = inner & (R < INK_EDGE * ndi.grey_dilation(np.where(inner, R, 0), size=(9, 9)))
    light = glow(sub, inner & ~ndi.binary_dilation(core))
    old = inner & (((light[..., 0] - R) > OLD_DROP) | core)
    darkest = core & (R <= np.percentile(R[core], 33))
    return inner, old, darkest


def glow(sub, clean):
    """The face's own light: its clean pixels low-passed, filled across the rest."""
    w = ndi.gaussian_filter(clean.astype(float), GLOW_SIGMA)
    return np.stack([ndi.gaussian_filter(np.where(clean, sub[..., c], 0), GLOW_SIGMA) for c in range(3)], -1) / np.maximum(w, 1e-3)[..., None]


def plate(inner):
    """The kana's levels over BOX (0 the face .. 1 the ink)."""
    x0, y0, x1, y1 = BOX
    P = np.zeros((y1 - y0, x1 - x0))
    for gx, gy, rows in GLYPHS:
        for j, r in enumerate(rows):
            for i, ch in enumerate(r):
                if LEVELS[ch]:
                    P[gy + j - y0, gx + i - x0] = max(P[gy + j - y0, gx + i - x0], LEVELS[ch])
    if ((P > 0) & ~inner).any():
        sys.exit('oden_sign: a kana pixel off the face')
    return P


def reink(sub, inner, old, darkest, P):
    """One picture of the face (BOX, RGB): the old ink filled with its light and grain, the kana in its ink."""
    ys, xs = grid()
    clean = inner & ~old
    light = glow(sub, clean)
    res = (sub - light)[clean]                                   # his grain: the clean pixels' residuals
    fill = light + GRAIN * res[(hashu(xs, ys, 7) * len(res)).astype(int)]
    base = np.where(old[..., None], fill, sub)
    ink = np.median(sub[darkest], axis=0)
    inkpx = ink * (1 - BACKLIT + BACKLIT * light / light[clean].mean(0)) + (hashu(xs, ys, 11)[..., None] - 0.5) * WOBBLE
    a = P[..., None]
    return np.clip(np.round(np.where(a > 0, base * (1 - a) + inkpx * a, base)), 0, 255)


def pictures(city, unlit):
    """The face's three pictures now (lit, power out, off) over BOX, and the diffs before over SIGN."""
    x0, y0, x1, y1 = BOX; sx, sy, sw, sh = SIGN
    dn = load(os.path.join(EDITS, f'{NAME}_before_dn.webp'), 'RGB'); up = load(os.path.join(EDITS, f'{NAME}_before_up.webp'), 'RGB')
    off = city[sy:sy + sh, sx:sx + sw, :3] - dn + up
    return dict(city=city[y0:y1, x0:x1, :3], unlit=unlit[y0:y1, x0:x1, :3], off=off[y0 - sy:y1 - sy, x0 - sx:x1 - sx]), dn, up


def redraw(city, unlit):
    """The three pictures re-inked; the diffs. Returns (new pictures over BOX, dn, up, changed over BOX)."""
    now, dn, up = pictures(city, unlit)
    inner, old, darkest = face(now['city'])
    P = plate(inner)
    new = {t: reink(a, inner, old, darkest, P) for t, a in now.items()}
    ch = inner & ((new['city'] != now['city']).any(-1) | (new['off'] != now['off']).any(-1) | (new['unlit'] != now['unlit']).any(-1))
    x0, y0, x1, y1 = BOX; sx, sy = SIGN[:2]
    dn2, up2 = dn.copy(), up.copy()
    d, u = dn2[y0 - sy:y1 - sy, x0 - sx:x1 - sx], up2[y0 - sy:y1 - sy, x0 - sx:x1 - sx]
    d[ch] = np.clip(new['city'] - new['off'], 0, 255)[ch]; u[ch] = np.clip(new['off'] - new['city'], 0, 255)[ch]
    return new, dn2, up2, ch


def draw(city, unlit, box=BOX):
    """Zone 'odensign': the face re-inked in both layers (in place); the diffs written where their pixels change.
    Returns what changed over box."""
    new, dn, up, ch = redraw(city, unlit)
    x0, y0, x1, y1 = BOX
    for t, a in (('city', city), ('unlit', unlit)):
        a[y0:y1, x0:x1, :3][ch] = new[t][ch]
    for nm, a in (('dn', dn), ('up', up)):
        p = os.path.join(ASSETS, f'oden_sign_{nm}.webp')
        if not (load(p, 'RGB') == a).all():
            save(a, p, 'RGB'); print(f'oden_sign_{nm}.webp written')
    full = np.zeros(city.shape[:2], bool); full[y0:y1, x0:x1] = ch
    return full[box[1]:box[3], box[0]:box[2]]


def before():
    """Its inputs as they were, once: the zone's before crops (the layers in BOX as tools/redraw_zones.py's first pass
    leaves them without this zone: each zone's before crop laid back, in its order, on the layers as they are) and the
    box's diffs (assets/oden_sign_dn.webp, _up.webp as the painter's lit and off pictures gave them)."""
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import redraw_zones as RZ
    outs = [os.path.join(EDITS, f'{NAME}_before_{t}.webp') for t in ('city', 'unlit', 'dn', 'up')]
    if any(os.path.exists(p) for p in outs): sys.exit('oden_sign: the before crops exist already (made once)')
    city, unlit = load(os.path.join(ASSETS, 'layer_city_off.webp')), load(os.path.join(ASSETS, 'street_unlit.webp'))
    for nm, cfg in RZ.ZONES.items():
        if nm == NAME: continue
        a, b, c, d = cfg['box']
        city[b:d, a:c] = load(os.path.join(EDITS, f'{nm}_before_city.webp'))
        unlit[b:d, a:c] = load(os.path.join(EDITS, f'{nm}_before_unlit.webp'))
    x0, y0, x1, y1 = BOX
    for a, p in zip((city, unlit), outs):
        save(a[y0:y1, x0:x1], p)
    for nm, p in zip(('dn', 'up'), outs[2:]):
        save(load(os.path.join(ASSETS, f'oden_sign_{nm}.webp'), 'RGB'), p, 'RGB')
    print('oden_sign: before crops written', BOX)


def zone():
    """The zone alone, where tools/redraw_zones.py cannot run whole (a clone without the old commits some of its zones
    read): its input, the street as the zones before it leave it, is the layers as they are but on the face, which those
    zones do not reach (there the painter's own pixels: its before crops); draw() on it; the finished layers written, and
    every patch over its box (tools/src/retouches/: this zone's whole, its neighbours' where their boxes overlap it) cut
    from them as redraw_zones.py cuts its patches, so tools/bake_retouches.py lays what is there."""
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import redraw_zones as RZ
    paths = dict(city=os.path.join(ASSETS, 'layer_city_off.webp'), unlit=os.path.join(ASSETS, 'street_unlit.webp'))
    lay = {t: load(p) for t, p in paths.items()}
    x0, y0, x1, y1 = BOX
    bef = {t: load(os.path.join(EDITS, f'{NAME}_before_{t}.webp')) for t in lay}
    inner = face(bef['city'][..., :3])[0]
    for t in lay:
        lay[t][y0:y1, x0:x1][inner] = bef[t][inner]
    ch = draw(lay['city'], lay['unlit'], BOX)
    for t, p in paths.items():
        q = np.clip(np.round(lay[t]), 0, 255).astype(np.uint8)
        if not (np.asarray(Image.open(p).convert('RGBA')) == q).all():
            Image.fromarray(q, 'RGBA').save(p, 'WEBP', lossless=True, quality=100, method=6, exact=True); print(os.path.basename(p), 'written')
        for nm, cfg in RZ.ZONES.items():
            a, b, c, d = cfg['box']
            ix0, iy0, ix1, iy1 = max(a, x0), max(b, y0), min(c, x1), min(d, y1)
            if ix0 >= ix1 or iy0 >= iy1: continue
            pp = os.path.join(RZ.OUT, f'{nm}_{t}.webp')
            P = np.array(Image.open(pp).convert('RGBA')) if os.path.exists(pp) else np.zeros((d - b, c - a, 4), np.uint8)
            new = P.copy(); new[iy0 - b:iy1 - b, ix0 - a:ix1 - a] = q[iy0:iy1, ix0:ix1]
            if not os.path.exists(pp) or (new != P).any():
                Image.fromarray(new, 'RGBA').save(pp, 'WEBP', lossless=True, quality=100, method=6, exact=True)
                print(f'{nm}_{t}.webp:', int((new != P).any(-1).sum()), 'pixels of its patch from the finished layer')
    print('oden_sign: the zone redrawn,', int(ch.sum()), 'pixels of the face')


def preview(od):
    """The box now and re-inked, lit and off, x8 side by side (od/odensign_preview.png); the repository untouched."""
    os.makedirs(od, exist_ok=True)
    city, unlit = load(os.path.join(ASSETS, 'layer_city_off.webp')), load(os.path.join(ASSETS, 'street_unlit.webp'))
    bef = {t: load(os.path.join(EDITS, f'{NAME}_before_{t}.webp')) for t in ('city', 'unlit')}
    x0, y0, x1, y1 = BOX
    inner = face(bef['city'][..., :3])[0]
    for t, a in (('city', city), ('unlit', unlit)):
        a[y0:y1, x0:x1][inner] = bef[t][inner]
    now = pictures(city, unlit)[0]
    new = redraw(city, unlit)[0]
    S = 8
    tiles = [Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).resize(((x1 - x0) * S, (y1 - y0) * S), Image.NEAREST)
             for a in (now['city'], new['city'], now['off'], new['off'])]
    out = Image.new('RGB', (sum(t.width + 8 for t in tiles), tiles[0].height), (24, 24, 28)); x = 0
    for t in tiles:
        out.paste(t, (x, 0)); x += t.width + 8
    out.save(os.path.join(od, 'odensign_preview.png')); print('oden_sign: preview written to', od)


if __name__ == '__main__':
    if '--before' in sys.argv: before()
    elif '--zone' in sys.argv: zone()
    elif '--preview' in sys.argv: preview(sys.argv[sys.argv.index('--preview') + 1])
    else: print(__doc__)
