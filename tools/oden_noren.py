#!/usr/bin/env python3
"""The oden's red noren under its eave: its おでん re-inked by hand, pixel by pixel, on the cloth's own red (a review of
the day street: beside the light box over it, whose kana were re-inked crisp, the noren's kana were pale, soft blots
three or four tones deep, smeared into the cloth).

    (a module: tools/redraw_zones.py's zone 'odennoren', after 'odensign', calls draw() on the street as the zones
    before it leave it: the noren's pixels in both layers; the same bytes each time)
    python3 tools/oden_noren.py --zone          the zone alone, where tools/redraw_zones.py cannot run whole (zone())
    python3 tools/oden_noren.py --preview DIR   the noren now and re-inked, lit and unlit, x8 (nothing written to the
                                                repository)
    python3 tools/oden_noren.py --before        once: its inputs as they were (tools/src/edits/odennoren_before_*.webp)

What was there: a short red noren hung from the eave over the oden's door (x 432-458, y 539-578), lit from above by the
lamp under the eave (brighter at its top middle), vertical folds in it (a darker line here and there), its edges in
shade; on it the painter's おでん, one kana a panel, tall and narrow, each a little lower than the one before, in the
cloth's undyed cream (pale on the red, lit as the red is); their strokes soft, three or four tones deep, smeared.

Here:
- the old kana taken out (OLD): the cloth's pixels in the kana's rows (LETTERS) paler than the dyed red (green over red
  above PALE, and lit: red over LIT), and a pixel round them (their soft rims), filled with the cloth's own red: the
  light of its clean pixels low-passed, along the folds (a normalised gaussian, tall and narrow: FOLD_SIGMA, wider where
  a stroke hid a whole run of a fold) plus its grain (the residual of one of those clean pixels, picked by a fixed hash
  of the place: GRAIN);
- the new kana (GLYPHS): drawn here as character grids on the scene's pixels, in the painter's places, sizes and
  rhythm, the same hand as the light box over it (tools/oden_sign.py: the loop of お solid, the dakuten two ticks,
  strokes two pixels where they can be, the counters open), upright, each lower than the last; '#' the cream, '+' and
  ':' half and a quarter of it over the red, '.' the red;
- the cream: his own, where he laid it (his kana's cores low-passed: CREAM_SIGMA, so yellower under the lamp, pinker
  in the shade on the left, as he had it), taken part of the way toward his palest (CREAM_K: the median of his cores'
  palest third over that of all of them; the blur had diluted it), in each picture its own, and a level of a fixed
  hash (the hand);
- the two plaques either side of it (dark boards, a column of pale marks on each) are left as painted, outside the
  box: their marks are already two-toned, and crisped they read no better at the phone's size;
- the two pictures done alike, each with its own light, grain and cream, on the same places: the street layer (lit)
  and the street with its power out (street_unlit). Nothing in street.js moves the noren: the layers carry it.

Needs Pillow, numpy, scipy."""
import os
import sys
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EDITS = os.path.join(ROOT, 'tools', 'src', 'edits')
ASSETS = os.path.join(ROOT, 'assets')
NAME = 'odennoren'
BOX = (431, 538, 460, 577)                    # the zone (x0, y0, x1, y1): the noren, but for its hem's last rows
CLOTH = (432, 539, 459, 576)                  # the cloth (x0, y0, x1, y1; its hem's last rows, under the door's quad, left)
LETTERS = (432, 552, 459, 576)                # the rows of its kana
CLOTH_R = 95.0                                # (the cloth: its red over this; under, its shaded edges and the folds' dark lines)
PALE, LIT = 0.36, 120.0                       # (old kana: green / red over PALE, red over LIT)
FOLD_SIGMA = (2.5, 0.8)                       # (the cloth's light: its clean pixels low-passed, along the folds (y, x))
WIDE_SIGMA = (4.0, 2.5)                       # (and wider where the narrow one has too little weight)
GRAIN = 0.9                                   # (its grain in the fill: so much of a clean pixel's residual,
GRAIN_MAX = 10.0                              # of those within this much of the light: not a fold's dark line or an edge)
CREAM_SIGMA = 3.0                             # (the painter's cream, where he laid it: his kana's cores low-passed)
CREAM_K = 0.5                                 # (and toward his palest by so much: the blur took a part of it)
WOBBLE = 4.0                                  # (the cream's levels: +-2 by a fixed hash)
LUMA = np.array([0.299, 0.587, 0.114])
LEVELS = {'#': 1.0, '+': 0.55, ':': 0.28, '.': 0.0}
# おでん, each kana a grid at its top left corner (scene px)
GLYPHS = [
    (432, 553, [        # お  x 432-439, y 553-572
        "..+#....",
        "..##..#.",
        "..##..##",
        "..##..+#",
        "######..",
        "+#####..",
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
        "####.##+",
        ".###.##.",
        ".+##+#..",
        "..##:...",
    ]),
    (441, 555, [        # で  x 441-449, y 555-574 (its dakuten two whole ticks: on the lamp-lit red a half tone is lost)
        ".....#.#.",
        ".....#.#.",
        "......#.#",
        ".........",
        ".+#####+.",
        "########.",
        "...##....",
        "..##.....",
        ".##......",
        ".##......",
        ".##......",
        ".##......",
        ".##......",
        ".##......",
        ".##......",
        "..##.....",
        "..###....",
        "...####..",
        ".....##..",
        "......:..",
    ]),
    (451, 557, [        # ん  x 451-458, y 557-575
        "...##...",
        "...##...",
        "...##...",
        "..##....",
        "..##....",
        "..#.....",
        ".##.....",
        ".###....",
        ".####...",
        "##..##..",
        "##...#..",
        "#....#..",
        "#....#..",
        "#....#.#",
        "#....#.#",
        "#....#.#",
        "#....+#.",
        "+.......",
        "........",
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


def inrect(r):
    ys, xs = grid()
    return (xs >= r[0]) & (xs < r[2]) & (ys >= r[1]) & (ys < r[3])


def cloth(sub):
    """The cloth over BOX, its old kana, their cores (from the lit picture)."""
    R, G = sub[..., 0], sub[..., 1]
    cl = inrect(CLOTH) & (R >= CLOTH_R)
    core = inrect(LETTERS) & (R >= LIT) & (G >= PALE * R)
    old = inrect(LETTERS) & ndi.binary_dilation(core, np.ones((3, 3), bool))
    return cl, old, core


def lowpass(sub, clean, sig):
    w = ndi.gaussian_filter(clean.astype(float), sig)
    v = np.stack([ndi.gaussian_filter(np.where(clean, sub[..., c], 0), sig) for c in range(3)], -1)
    return v, w


def light(sub, clean):
    """The cloth's own light: its clean pixels low-passed along the folds, wider where they are too few."""
    v1, w1 = lowpass(sub, clean, FOLD_SIGMA)
    v2, w2 = lowpass(sub, clean, WIDE_SIGMA)
    a = np.clip(w1 / 0.25, 0, 1)[..., None]
    return a * v1 / np.maximum(w1, 1e-4)[..., None] + (1 - a) * v2 / np.maximum(w2, 1e-4)[..., None]


def plate():
    """The kana's levels over BOX (0 the red .. 1 the cream)."""
    x0, y0, x1, y1 = BOX
    P = np.zeros((y1 - y0, x1 - x0))
    for gx, gy, rows in GLYPHS:
        for j, r in enumerate(rows):
            for i, ch in enumerate(r):
                if LEVELS[ch]:
                    P[gy + j - y0, gx + i - x0] = max(P[gy + j - y0, gx + i - x0], LEVELS[ch])
    if ((P > 0) & ~inrect(LETTERS)).any():
        sys.exit('oden_noren: a kana pixel off the cloth')
    return P


def reink(sub, cl, old, core, P):
    """One picture of the noren (BOX, RGB): the old kana filled with its red and grain, the new ones in its cream."""
    ys, xs = grid()
    clean = cl & ~old
    L = light(sub, clean)
    res = (sub - L)[clean]                                       # its grain: the clean pixels' residuals
    res = res[np.abs(res @ LUMA) <= GRAIN_MAX]
    fill = L + GRAIN * res[(hashu(xs, ys, 7) * len(res)).astype(int)]
    base = np.where(old[..., None], fill, sub)
    v, w = lowpass(sub, core, CREAM_SIGMA)                       # his cream where he laid it
    v2, w2 = lowpass(sub, core, 2 * CREAM_SIGMA)
    a = np.clip(w / 0.15, 0, 1)[..., None]
    cream = a * v / np.maximum(w, 1e-4)[..., None] + (1 - a) * v2 / np.maximum(w2, 1e-4)[..., None]
    c = sub[core]; g = c[:, 1]
    gain = np.median(c[g >= np.percentile(g, 67)], 0) / np.median(c, 0)
    inkpx = cream * (1 + CREAM_K * (gain - 1)) + (hashu(xs, ys, 11)[..., None] - 0.5) * WOBBLE
    a = P[..., None]
    out = np.where(a > 0, base * (1 - a) + inkpx * a, base)
    return np.clip(np.round(out), 0, 255)


def redraw(city, unlit):
    """Both pictures re-inked. Returns (new pictures over BOX, the pictures now, changed over BOX)."""
    x0, y0, x1, y1 = BOX
    now = dict(city=city[y0:y1, x0:x1, :3].copy(), unlit=unlit[y0:y1, x0:x1, :3].copy())
    cl, old, core = cloth(now['city'])
    P = plate()
    new = {t: reink(a, cl, old, core, P) for t, a in now.items()}
    ch = (new['city'] != now['city']).any(-1) | (new['unlit'] != now['unlit']).any(-1)
    return new, now, ch


def draw(city, unlit, box=BOX):
    """Zone 'odennoren': the noren re-inked in both layers (in place). Returns what changed over box."""
    new, now, ch = redraw(city, unlit)
    x0, y0, x1, y1 = BOX
    for t, a in (('city', city), ('unlit', unlit)):
        a[y0:y1, x0:x1, :3][ch] = new[t][ch]
    full = np.zeros(city.shape[:2], bool); full[y0:y1, x0:x1] = ch
    return full[box[1]:box[3], box[0]:box[2]]


def before():
    """Its inputs as they were, once: the zone's before crops, the layers in BOX as tools/redraw_zones.py's first pass
    leaves them without this zone (no other zone reaches the box but oden, before it: the layers as they are)."""
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import redraw_zones as RZ
    outs = [os.path.join(EDITS, f'{NAME}_before_{t}.webp') for t in ('city', 'unlit')]
    if any(os.path.exists(p) for p in outs): sys.exit('oden_noren: the before crops exist already (made once)')
    x0, y0, x1, y1 = BOX
    late = [nm for nm, cfg in list(RZ.ZONES.items())[list(RZ.ZONES).index(NAME) + 1:]
            if cfg['box'][0] < x1 and cfg['box'][2] > x0 and cfg['box'][1] < y1 and cfg['box'][3] > y0]
    if late: sys.exit(f'oden_noren: zones after it reach its box: {late}')
    for f, p in zip(('layer_city_off.webp', 'street_unlit.webp'), outs):
        save(load(os.path.join(ASSETS, f))[y0:y1, x0:x1], p)
    print('oden_noren: before crops written', BOX)


def zone():
    """The zone alone, where tools/redraw_zones.py cannot run whole (a clone without the old commits some of its zones
    read): its input, the street as the zones before it leave it, is the layers as they are but in its box, which no
    zone after it reaches (there its before crops); draw() on it; the finished layers written, and every patch over its
    box (tools/src/retouches/: this zone's whole, its neighbours' where their boxes overlap it) cut from them as
    redraw_zones.py cuts its patches, so tools/bake_retouches.py lays what is there."""
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import redraw_zones as RZ
    paths = dict(city=os.path.join(ASSETS, 'layer_city_off.webp'), unlit=os.path.join(ASSETS, 'street_unlit.webp'))
    lay = {t: load(p) for t, p in paths.items()}
    x0, y0, x1, y1 = BOX
    for t in lay:
        lay[t][y0:y1, x0:x1] = load(os.path.join(EDITS, f'{NAME}_before_{t}.webp'))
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
    print('oden_noren: the zone redrawn,', int(ch.sum()), 'pixels of the noren')


def preview(od):
    """The noren now and re-inked, lit and unlit, x8 side by side (od/odennoren_preview.png); the repository untouched."""
    os.makedirs(od, exist_ok=True)
    city, unlit = load(os.path.join(ASSETS, 'layer_city_off.webp')), load(os.path.join(ASSETS, 'street_unlit.webp'))
    x0, y0, x1, y1 = BOX
    for t, a in (('city', city), ('unlit', unlit)):
        a[y0:y1, x0:x1] = load(os.path.join(EDITS, f'{NAME}_before_{t}.webp'))
    new, now, ch = redraw(city, unlit)
    S = 8
    tiles = [Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).resize(((x1 - x0) * S, (y1 - y0) * S), Image.NEAREST)
             for a in (now['city'], new['city'], now['unlit'], new['unlit'])]
    out = Image.new('RGB', (sum(t.width + 8 for t in tiles), tiles[0].height), (24, 24, 28)); x = 0
    for t in tiles:
        out.paste(t, (x, 0)); x += t.width + 8
    out.save(os.path.join(od, 'odennoren_preview.png'))
    for t in ('city', 'unlit'):
        Image.fromarray(new[t].astype(np.uint8)).save(os.path.join(od, f'new_{t}.png'))
        Image.fromarray(now[t].astype(np.uint8)).save(os.path.join(od, f'now_{t}.png'))
    print('oden_noren: preview written to', od, int(ch.sum()), 'pixels')


if __name__ == '__main__':
    if '--before' in sys.argv: before()
    elif '--zone' in sys.argv: zone()
    elif '--preview' in sys.argv: preview(sys.argv[sys.argv.index('--preview') + 1])
    else: print(__doc__)
