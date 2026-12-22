#!/usr/bin/env python3
"""The game centre's sign: its ゲームセンター re-inked by hand, pixel by pixel, on the cyan band under GAME (a review of
the street on a desktop at 1:1 and on the phone glided to the arcade: the band's katakana were barely legible, the white
of the drawing's bold gothic averaged over each pixel's footprint and quantised with the rest of the face into blots of
white and pale cyan; done as the oden's light box was re-inked, tools/oden_sign.py).

    (a module: tools/arcade_sign.py's draw() calls reink() on the board's three pictures (lit, unlit, power out) before it
    writes them, so its zone, python3 tools/arcade_sign.py --zone, gives the same bytes each time)
    python3 tools/arcade_kana.py --preview DIR   the band now and re-inked, lit and off, x8 (nothing written to the repository)

What was there: under GAME, the drawing's cyan band (its lit drawing in tools/src/arcade_sign/) put in the facade's
perspective by tools/arcade_sign.py: eight pixels tall, rising a pixel every three or four columns toward us; on it the
drawing's seven kana, six pixels tall and seven wide, nearly touching, then its three pictograms (a joystick, a coin, a
gift) in their violet discs. The kana were two or three tones (the face's cream white, a pale cyan, the band's cyan
between), their strokes the width of the band's own steps.

Here, on the band only (BAND, column by column: its pixels between its top and bottom edges, x 1357-1410: the kana, not the
pictograms):
- the old ink taken out: a band pixel more than OLD_DROP off the band's tone in any picture (the kana and their pale rims),
  filled with the band's own light, its clean pixels low-passed (a normalised gaussian, GLOW_SIGMA), plus its grain: the
  residual of one of those clean pixels, picked by a fixed hash of the place (GRAIN; the band is one tone of the face's
  palette, so the fill is that tone);
- the new ink (GLYPHS): the seven kana drawn as character grids on the scene's pixels, in the drawing's places, sizes and
  rhythm (seven columns each, the gaps where it has them, the long vowel's bars at its height), upright, each one a step or
  two higher than the last as the band rises, centred on the band where it is; their strokes one pixel, two where the
  drawing's are heaviest and the shape keeps its counters open (ゲ's and ム's sweeps, ン's arc, タ's turns); ゲ's dakuten two
  points over the end of its bar; '#' ink, '.' the band;
- the ink: in each picture its own, the median of its old ink's brightest third (lit: the face's cream white, the very
  tone of GAME's highlights; unlit and in the power cut: the print's grey in the dark), one tone, as a print is.
The face lit is the layer plus the atlas's first row (arcade_sign.py's lights()); re-inked, its light is the new lit less
the new unlit there, in the atlas's first two rows (the claw's panel, which the second row dims, is not on the band); the
bulbs' rows and the glow are not touched (the glow stays as the drawing's face gives it).

Needs Pillow, numpy, scipy."""
import os
import sys
import numpy as np
from scipy import ndimage as ndi

# the band's pixels, column by column (x, its first row, its last row): its cyan and the kana on it in the lit face, between
# its edges (the face's violet or the band's own darker rim over and under it)
BAND = [(1357, 420, 427), (1358, 420, 427), (1359, 420, 427), (1360, 420, 426), (1361, 419, 426), (1362, 419, 426),
        (1363, 419, 426), (1364, 418, 425), (1365, 418, 425), (1366, 418, 425), (1367, 417, 424), (1368, 417, 424),
        (1369, 417, 424), (1370, 417, 424), (1371, 416, 423), (1372, 416, 423), (1373, 416, 423), (1374, 415, 422),
        (1375, 415, 422), (1376, 415, 422), (1377, 414, 422), (1378, 414, 421), (1379, 414, 421), (1380, 414, 421),
        (1381, 413, 420), (1382, 413, 420), (1383, 413, 420), (1384, 412, 420), (1385, 412, 419), (1386, 412, 419),
        (1387, 412, 419), (1388, 411, 418), (1389, 411, 418), (1390, 411, 418), (1391, 410, 418), (1392, 410, 417),
        (1393, 410, 417), (1394, 409, 417), (1395, 409, 417), (1396, 409, 416), (1397, 409, 416), (1398, 408, 416),
        (1399, 408, 415), (1400, 408, 415), (1401, 407, 415), (1402, 407, 415), (1403, 407, 414), (1404, 406, 414),
        (1405, 406, 414), (1406, 406, 413), (1407, 406, 413), (1408, 405, 413), (1409, 405, 413), (1410, 405, 412)]
OLD_DROP = 12.0                               # (old ink: a band pixel this far off the band's tone, any channel)
GLOW_SIGMA = 2.0                              # (the band's light: its clean pixels low-passed)
GRAIN = 0.9                                   # (its grain in the fill: so much of a clean pixel's residual)
# ゲームセンター, each kana a grid at its top left corner (scene px, its first row the dakuten's); the band runs x 1357-1410
GLYPHS = [
    (1358, 419, [       # ゲ  x 1358-1364: the short stroke into the bar, the long sweep off it, the dakuten over its end
        "....#.#",
        "..#....",
        ".#####.",
        "##..#..",
        "....#..",
        "...##..",
        "..##...",
    ]),
    (1365, 417, [       # ー  x 1365-1370
        "......",
        "......",
        "......",
        "......",
        "######",
    ]),
    (1372, 415, [       # ム  x 1372-1378: the stroke down to the left and along the foot, the tick over its end
        ".......",
        "..##...",
        "..#....",
        ".##....",
        ".#..#..",
        "##...#.",
        "#######",
    ]),
    (1379, 413, [       # セ  x 1379-1385: the bar across the stem, its hook; the stem's foot turning along the bottom
        ".......",
        "..#....",
        "#######",
        "..#...#",
        "..#..#.",
        "..#....",
        "...####",
    ]),
    (1387, 411, [       # ン  x 1387-1393: the dot, the arc rising from the foot
        ".......",
        "#......",
        ".##..##",
        ".....#.",
        "....##.",
        "..###..",
        "##.....",
    ]),
    (1395, 409, [       # タ  x 1395-1401: the short stroke, the bar turning down into the sweep, the inner stroke
        ".......",
        ".##....",
        ".#####.",
        "##...#.",
        "..#.##.",
        "...##..",
        ".##....",
    ]),
    (1403, 406, [       # ー  x 1403-1408
        "......",
        "......",
        "......",
        "......",
        "######",
    ]),
]
LUMA = np.array([0.299, 0.587, 0.114])


def hashu(x, y, k):
    """A fixed hash of a place, 0..1 (arrays of ints)."""
    h = (x.astype(np.uint64) * np.uint64(374761393) + y.astype(np.uint64) * np.uint64(668265263) + np.uint64(k * 2654435761)) & np.uint64(0xFFFFFFFF)
    h = ((h ^ (h >> np.uint64(13))) * np.uint64(1274126177)) & np.uint64(0xFFFFFFFF)
    return ((h ^ (h >> np.uint64(16))) & np.uint64(0xFFFFFF)).astype(float) / float(0x1000000)


def band(box):
    """The band's pixels over box (x0, y0, x1, y1)."""
    x0, y0, x1, y1 = box
    m = np.zeros((y1 - y0, x1 - x0), bool)
    for x, a, b in BAND:
        m[a - y0:b + 1 - y0, x - x0] = True
    return m


def plate(box):
    """The kana's ink over box (bool)."""
    x0, y0, x1, y1 = box
    P = np.zeros((y1 - y0, x1 - x0), bool)
    for gx, gy, rows in GLYPHS:
        for j, r in enumerate(rows):
            for i, ch in enumerate(r):
                if ch == '#': P[gy + j - y0, gx + i - x0] = True
    if (P & ~band(box)).any():
        sys.exit('arcade_kana: a kana pixel off the band')
    return P


def glow(sub, clean):
    """The band's own light: its clean pixels low-passed, filled across the rest."""
    w = ndi.gaussian_filter(clean.astype(float), GLOW_SIGMA)
    return np.stack([ndi.gaussian_filter(np.where(clean, sub[..., c], 0), GLOW_SIGMA) for c in range(3)], -1) / np.maximum(w, 1e-3)[..., None]


def reink(box, pics):
    """pics: {name: RGB floats over box} (the face lit, unlit, in the power cut). Returns the same re-inked (rounded) and the
    mask of the pixels that changed."""
    x0, y0, x1, y1 = box
    ys, xs = np.mgrid[y0:y1, x0:x1]
    inner, P = band(box), plate(box)
    tone = {t: np.median(a[inner], axis=0) for t, a in pics.items()}            # (the band's tone: most of its pixels)
    own = {t: inner & (np.abs(a - tone[t]).max(-1) > OLD_DROP) for t, a in pics.items()}
    old = np.logical_or.reduce(list(own.values()))
    clean = inner & ~old
    out = {}
    for t, a in pics.items():
        light = glow(a, clean)
        res = (a - light)[clean]
        fill = light + GRAIN * res[(hashu(xs, ys, 7) * len(res)).astype(int)]
        o = own[t] & (a @ LUMA >= np.percentile((a @ LUMA)[own[t]], 67))
        ink = np.median(a[o], axis=0)                                           # (its old ink's brightest third)
        new = np.where(old[..., None], fill, a)
        out[t] = np.clip(np.round(np.where(P[..., None], ink, new)), 0, 255)
    ch = inner & np.logical_or.reduce([(out[t] != np.round(a)).any(-1) for t, a in pics.items()])
    return out, ch


def preview(od):
    """The band now and re-inked, lit and off, x8 (od/arcade_kana_preview.png); the repository untouched (the board drawn
    again as tools/arcade_sign.py draws it, in memory: about half a minute)."""
    from PIL import Image
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import arcade_sign as A
    os.makedirs(od, exist_ok=True)
    box = A.BOX; D = A.design(box)
    city = np.asarray(Image.open(os.path.join(A.ASSETS, 'layer_city_off.webp')).convert('RGB')).astype(float)
    off = A.off_picture(D, city[box[1]:box[3], box[0]:box[2]])
    lit = np.clip(off + A.lights(D, off)[0], 0, 255)
    new = reink(box, dict(lit=lit, off=off))[0]
    bx0, by0, bx1, by1 = 1352, 398, 1416, 432
    S = 8; cut = lambda a: a[by0 - box[1]:by1 - box[1], bx0 - box[0]:bx1 - box[0]]
    tiles = [Image.fromarray(cut(a).astype(np.uint8)).resize(((bx1 - bx0) * S, (by1 - by0) * S), Image.NEAREST)
             for a in (np.round(lit), new['lit'], np.round(off), new['off'])]
    out = Image.new('RGB', (tiles[0].width * 2 + 8, tiles[0].height * 2 + 8), (24, 24, 28))
    for i, t in enumerate(tiles):
        out.paste(t, ((i % 2) * (t.width + 8), (i // 2) * (t.height + 8)))
    out.save(os.path.join(od, 'arcade_kana_preview.png')); print('arcade_kana: preview written to', od)


if __name__ == '__main__':
    if '--preview' in sys.argv: preview(sys.argv[sys.argv.index('--preview') + 1])
    else: print(__doc__)
