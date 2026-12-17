#!/usr/bin/env python3
"""assets/fuji_night.webp: the cherry's lower crown behind Red's seat on the Centre's coping, its blue stain the crown's own.

    python3 tools/cherry_lap.py      (once, after tools/cherry_crown.py; then tools/fuji_aux.py, which must give the same
                                      fuji_aux.webp)

Where Red sits (street.js CRD), the lower crown painted into fuji_night holds a patch of blue at his lap's height, just over
the coping (the holes the squeezed building left, filled with the roji on 14/11, blue there, before he sat on them). Hidden
behind him most of the day, it showed when he is away (17/12, the owner: « pb de calque quand pas là »): his jeans left on
the tree, beside him too when he moves (dozing, tossing his ball). Its blue pixels (blue over red by more than 5 levels, over
the coping: rows to 440), there where he covers the tree at rest (his frame 'idle'), take the crown's own pixels CLONE away
(12 px up, 8 right, or 8 left by the nearer building's corner: its shaded clusters under the limb, none blue; recoloured in
place, the patch kept the seams of a pair of jeans). The gliders' verdict on each (street.js gldCherry,
cherry_crown.gld_test) is kept, and fuji_aux.py still reads them as the tree. He hides every one of them at rest: the street with him seated there is the same to the pixel. Needs Pillow,
numpy and scipy.
"""
import json, os, re, sys
import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
from cherry_crown import gld_test                                  # noqa: E402

A = lambda p: os.path.join(ROOT, 'assets', p)
PL = (376, 66)                         # the far layers' place in the scene (640 x 640)
BOX = (918, 428, 941, 441)             # the patch (scene x0, y0, x1, y1): over the coping, at his lap
CLONE = [(8, -12), (-8, -12)]          # (dx, dy): where each of its pixels is taken from, the first that is the crown's
CORNER = 941                           # (the nearer building's corner: the crown seen left of it)


def red_rest():
    """What Red covers whole (alpha 255) seated at rest (his frame 'idle'), in scene px."""
    D = json.loads(re.search(r'const CRD = (\{.*?\});', open(A('street.js')).read()).group(1))
    al = np.asarray(Image.open(A('center_red.webp')).convert('RGBA').getchannel('A'))
    sx, sy, w, h, ox, oy = D['cells']['idle']; x, y = D['x'] - ox, D['y'] - oy; w = min(w, D['clip'] - x)
    out = np.zeros((816, 1456), bool); out[y:y + h, x:x + w] = al[sy:sy + h, sx:sx + w] == 255
    return out


def main():
    fn = np.asarray(Image.open(A('fuji_night.webp')).convert('RGBA')).astype(float)
    H, W = fn.shape[:2]; yy, xx = np.mgrid[0:H, 0:W]; X, Y = xx + PL[0], yy + PL[1]
    op = fn[..., 3] >= 128; br = fn[..., 2] - fn[..., 0]
    inb = (X >= BOX[0]) & (X < BOX[2]) & (Y >= BOX[1]) & (Y < BOX[3])
    blue = op & (br > 5) & inb & red_rest()[PL[1]:PL[1] + H, PL[0]:PL[0] + W]
    ys, xs = np.nonzero(blue); out = fn.copy()
    for y, x in zip(ys, xs):
        src = [(y + dy, x + dx) for dx, dy in CLONE if op[y + dy, x + dx] and br[y + dy, x + dx] <= 5 and not blue[y + dy, x + dx] and X[y, x + dx] < CORNER]
        assert src, 'no crown pixel to take'
        out[y, x, :3] = fn[src[0][0], src[0][1], :3]
    v0 = gld_test(fn[ys, xs, :3], X[ys, xs], Y[ys, xs]); v1 = gld_test(out[ys, xs, :3], X[ys, xs], Y[ys, xs])
    assert np.array_equal(v0, v1), 'a glider verdict moved'
    Image.fromarray(out.astype(np.uint8), 'RGBA').save(A('fuji_night.webp'), 'WEBP', lossless=True, quality=100, method=6, exact=True)
    back = np.asarray(Image.open(A('fuji_night.webp')).convert('RGBA')).astype(float)
    assert np.array_equal(back, out), 'no round trip'
    print('blue px given the crown\'s:', len(ys), 'scene box', (int(X[ys, xs].min()), int(Y[ys, xs].min()), int(X[ys, xs].max()), int(Y[ys, xs].max())) if len(ys) else None)


if __name__ == '__main__':
    main()
