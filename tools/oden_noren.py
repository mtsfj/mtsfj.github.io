#!/usr/bin/env python3
"""The oden's noren taken in at night: its door with the curtain gone, as the street shows the oden shut.

    python3 tools/oden_noren.py                 writes assets/oden_noren_in.webp (the same bytes each time)
    python3 tools/oden_noren.py --preview DIR   the door before and after, x8 (nothing written)

A noren hangs out while a place is open and is taken in when it shuts (暖簾をしまう): the oden's (おでん in pale letters on
red cloth, over the upper half of its lattice door, painted in both layers) hung there all night, after the oden had shut
at 1 h. street.js shows this picture over the door while the oden is shut (HRS.k.oden out, the street's unlit picture
there): the curtain gone, the door's lattice run up to its head as the street_unlit layer has it below the hem.

The curtain (its wide red panel and the narrow one left of it with its small letters, the rod and loops they hang by) is
found column by column in the unlit layer: from under the eave's lamp down to its hem, its last reddish row (the door's
lattice below is grey-blue). Each of its rows takes the door's own row a whole number of lattice periods (PERIOD) lower,
past the hem's fringe, the nearest row, no blend, so the panes and their bars go on up to the head. The lamp over it, the
door's frame right of it and the lantern left of it are the layer's. Only the curtain's rows are written (alpha 255 there, 0
elsewhere). Needs numpy and Pillow.
"""
import os
import sys
import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BOX = (418, 532, 462, 592)                    # x0, y0, x1, y1 (the curtain, its top and its hem, the rows round them)
CLOTH = (421, 536, 460, 579)                  # (where the curtain hangs: x0, its top, x1 (excl.), its hem at most a row lower)
LAMP = (434, 453)                             # (the columns under the eave's lamp, where its top is a row higher)
FRINGE = 3                                    # (the hem's fringe and shadow under it: rows skipped)
PERIOD = 8                                    # (the door's lattice: a pane and its bar, rows)
OUT = os.path.join(ROOT, 'assets', 'oden_noren_in.webp')


def curtain(unlit):
    """The curtain's rows in the box, column by column: from under the lamp (its loops and its rod included) down to its
    hem, the last of its reddish rows (red over green in the unlit layer; the lattice below it is grey-blue)."""
    x0, y0, x1, y1 = BOX
    c = unlit.astype(int); m = np.zeros((y1 - y0, x1 - x0), bool)
    for x in range(CLOTH[0], CLOTH[2]):
        red = [y for y in range(CLOTH[1], CLOTH[3] + 2) if c[y, x, 0] - c[y, x, 1] >= 6]
        if not red: continue
        top = CLOTH[1] + (0 if LAMP[0] <= x < LAMP[1] else 1)
        m[top - y0:CLOTH[3] + 2 - y0, x - x0] = True   # (down to the hem's dark edge, the lowest of its panels')
    return m


def taken_in(unlit):
    x0, y0, x1, y1 = BOX
    m = curtain(unlit)
    out = unlit[y0:y1, x0:x1].copy()
    for i in range(m.shape[1]):
        r = np.nonzero(m[:, i])[0]
        if not len(r): continue
        hem = r.max()
        for row in r:                          # (each row the door's own a whole number of periods lower, past the hem's fringe)
            k = row + PERIOD * int(np.ceil((hem + 1 + FRINGE - row) / PERIOD))
            out[row, i] = unlit[y0 + k, x0 + i]
    rgba = np.zeros((out.shape[0], out.shape[1], 4), np.uint8)
    rgba[..., :3] = out
    rgba[..., 3] = np.where(m, 255, 0)
    return rgba


def main():
    unlit = np.array(Image.open(os.path.join(ROOT, 'assets', 'street_unlit.webp')).convert('RGB'))
    rgba = taken_in(unlit)
    if len(sys.argv) > 2 and sys.argv[1] == '--preview':
        d = sys.argv[2]; os.makedirs(d, exist_ok=True)
        x0, y0, x1, y1 = (BOX[0] - 14, BOX[1] - 10, BOX[2] + 10, BOX[3] + 20)
        before = Image.fromarray(unlit[y0:y1, x0:x1])
        a = before.convert('RGBA'); a.alpha_composite(Image.fromarray(rgba), (BOX[0] - x0, BOX[1] - y0))
        g = lambda im: Image.fromarray(np.clip(255 * (np.asarray(im.convert('RGB')) / 255.0) ** 0.5 * 1.3, 0, 255).astype(np.uint8))
        for name, im in (('before', before), ('after', a)):
            g(im).resize((im.width * 8, im.height * 8), Image.NEAREST).save(os.path.join(d, 'oden_noren_' + name + '.png'))
        return
    Image.fromarray(rgba).save(OUT, lossless=True, quality=100, method=6, exact=True)
    print('wrote', OUT)


if __name__ == '__main__':
    main()
