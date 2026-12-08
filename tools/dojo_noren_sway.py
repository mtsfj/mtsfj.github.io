#!/usr/bin/env python3
"""The dojo's noren in the wind: what street.js needs to move its four panels (assets/dojo_noren_sway.webp).

    python3 tools/dojo_noren_sway.py                 writes assets/dojo_noren_sway.webp (the same bytes each time)
    python3 tools/dojo_noren_sway.py --preview DIR   the curtain at rest and blown (a gust's swing), x1 and x6

The dojo's noren (空手道場, four panels of navy cloth under its lintel, x 0-79, y 452-540) hung still in every gust, while
the rain slants, Kirua's hem lifts and the roof garden sways. street.js (NSW) swings each panel from its rail in the
gusts, its hem most, a pixel's lift as it blows out, each panel on its own spring; what a panel uncovers is what is
behind it: the doorway's two sliding doors run up to the lintel (tools/dojo_noren.py's construction, the painter's own
panels one rail up), lit as the dojo is lit (the city layer) and dark as the unlit layer has it (the power cut).

The sheet: five blocks of the box (84 x 110 at x 0, y 452), one under the other: 0 what is behind, lit; 1 what is behind,
unlit; 2 the cloth, lit (the city layer's); 3 the cloth, unlit (street_unlit's); 4 the cloth's map: R its panel (1-4, 0
none). The cloth is each panel's columns from their top to their hem, whole (its letters and their soft edges with it),
not the slits between the panels (the doors' light shows there as the panels part). No image generated: the street's
own pixels. Needs numpy, Pillow (and tools/dojo_noren.py).
"""
import os
import sys
import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dojo_noren as DN                                # noqa: E402  (the curtain's mask, the doorway behind it)

OUT = os.path.join(ROOT, 'assets', 'dojo_noren_sway.webp')
PANELS = [(0, 19), (22, 39), (42, 59), (61, 78)]       # each panel's columns in the box (inclusive), the slits between
MIN_COL = 30                                           # (a column of cloth: at least this many of the curtain's pixels)


def sheet():
    city = np.array(Image.open(os.path.join(ROOT, 'assets', 'layer_city_off.webp')).convert('RGB'))
    unlit = np.array(Image.open(os.path.join(ROOT, 'assets', 'street_unlit.webp')).convert('RGB'))
    x0, y0, x1, y1 = DN.BOX; W, H = x1 - x0, y1 - y0
    m = DN.curtain(city[y0:y1, x0:x1]); m[:, 80:] = False
    pid = np.zeros((H, W), np.uint8)
    for p, (a, b) in enumerate(PANELS, 1):
        for i in range(a, b + 1):
            r = np.nonzero(m[:, i])[0]
            if len(r) >= MIN_COL: pid[r.min():r.max() + 1, i] = p
    lit, dark = DN.taken_in(city, city), DN.taken_in(city, unlit)
    out = np.zeros((5 * H, W, 4), np.uint8)
    out[0:H] = lit; out[H:2 * H] = dark
    cl = pid > 0
    out[2 * H:3 * H, :, :3][cl] = city[y0:y1, x0:x1][cl]; out[2 * H:3 * H, :, 3][cl] = 255
    out[3 * H:4 * H, :, :3][cl] = unlit[y0:y1, x0:x1][cl]; out[3 * H:4 * H, :, 3][cl] = 255
    out[4 * H:5 * H, :, 0] = pid; out[4 * H:5 * H, :, 3] = 255
    return out, city[y0:y1, x0:x1], (W, H)


def blown(sh, base, W, H, swing, lift):
    """The curtain with each panel swung (px at its hem) and lifted, as street.js draws it (for the preview)."""
    pid = sh[4 * H:5 * H, :, 0]; img = base.copy()
    for y in range(H):
        s = min(1.0, max(0.0, (y + DN.BOX[1] - 470) / 67.0))
        d = [(int(np.floor(swing[p] * s ** 1.5 + 0.5)), int(np.floor(-lift[p] * s * s + 0.5))) for p in range(4)]
        for x in range(W):
            c = None
            for p in range(4):
                dx, dy = d[p]; X, Y = x - dx, y - dy
                if (dx or dy) and 0 <= X < W and 0 <= Y < H and pid[Y, X] == p + 1: c = sh[2 * H + Y, X, :3]; break
            if c is None and pid[y, x] and d[pid[y, x] - 1] != (0, 0):
                c = sh[y, x, :3] if sh[y, x, 3] else base[y, x]
            if c is not None: img[y, x] = c
    return img


def main():
    sh, base, (W, H) = sheet()
    if len(sys.argv) > 2 and sys.argv[1] == '--preview':
        d = sys.argv[2]; os.makedirs(d, exist_ok=True)
        for tag, sw, li in (('rest', [0] * 4, [0] * 4), ('gust', [-2, -3, -2, -1], [1, 1, 2, 1])):
            im = Image.fromarray(blown(sh, base, W, H, sw, li).astype(np.uint8))
            im.save(os.path.join(d, 'noren_%s_x1.png' % tag)); im.resize((W * 6, H * 6), Image.NEAREST).save(os.path.join(d, 'noren_%s_x6.png' % tag))
        return
    Image.fromarray(sh).save(OUT, lossless=True, quality=100, method=6, exact=True)
    print('wrote', OUT, sh.shape)


if __name__ == '__main__':
    main()
