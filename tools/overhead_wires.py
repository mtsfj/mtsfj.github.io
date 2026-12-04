#!/usr/bin/env python3
"""The overhead wires on the right pole (street.js WIRE): what stands in front of them and what is behind them, pixel by
pixel round their paths, written into assets/street.js (WIRE_M), and a check that none of them falls on a place they
must keep clear of.

    python3 tools/overhead_wires.py           (writes WIRE_M; again after any change to the wires (WIRE_D), the pole
                                               (COCC), the lamp (tools/pole_lamp.py), the cherry or the city layer)
    python3 tools/overhead_wires.py --check   (only checks: the wires at rest and swung 2 px either way)

The wires themselves (WIRE_D in street.js): 3D sags in the street's camera (the vanishing point 700, 615, f 959.5 px,
the eye 1.41 m up), the pole at X 3.183, Z 8.89 m (tools/pole_foot.py). street.js draws them 1 px on the grid; this
tool rasterizes them the same way (wire_px) and keeps a band 5 px round every place they can swing to. In that band,
one code a pixel (WIRE_M.rle: runs, a letter for the code, then the run's length, row by row over WIRE_M.box):
  a  open, light behind (the sky, the far city, the cherry's own light at 14 h): the wire dark
  b  open, dark behind (a wall, a roof: the city layer darker than 60): the wire's sheen, the sky on its top
  c, d, e  the cherry in front, its dark (c), its middle (d), its bright blossoms (e): they hide a wire going into the
     crown, the brightest first (from 1.4 m short of where it goes in, then 0.7, then all)
  f  the pole (tools/pole_cut.py's COCC): it hides what is behind its axis
  g  the street lamp's head, arm and straps (tools/pole_lamp.py's own coverage): in front of every wire
Needs Pillow, numpy, scipy.
"""
import json
import os
import re
import sys

import numpy as np
from PIL import Image
from scipy.ndimage import binary_dilation

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
JS = os.path.join(ROOT, 'assets', 'street.js')
IW, IH = 1456, 816
FAR_BOX = (376, 66)                     # (fuji_night, fuji_tree, fuji_front: 640 x 640 there; fuji_aux from x 320)
SWING = 2.0                             # (the most a wire swings at mid-span, px)
KEEP = {                                # the places to keep clear of (x0, y0, x1, y1), besides the mountain, the tower, the moon
    'Red and Pikachu': (885, 378, 950, 475), 'the name': (40, 40, 260, 180), 'the nav': (728, 0, IW, 60)}


def load(p, mode='RGBA'):
    return np.asarray(Image.open(os.path.join(ROOT, 'assets', p)).convert(mode)).astype(float)


def wire_data(js):
    return json.loads(re.search(r'const WIRE_D = (\{.*?\});', js).group(1))


def wire_pts(w, cam, n):
    """The wire's points, its sag a parabola (a catenary at such sags) in the vertical plane through its ends."""
    A, B = np.array(w['a'], float), np.array(w['b'], float)
    s = np.linspace(0, 1, n)[:, None]
    P = A + (B - A) * s
    P[:, 1] -= 4 * w['sag'] * np.hypot(B[0] - A[0], B[2] - A[2]) * s[:, 0] * (1 - s[:, 0])
    return P


def wire_px(w, cam, D=(0.0, 0.0), n=240):
    """Its pixels, as street.js draws them: the projected sag (swung by D px at mid-span), 3 samples a pixel, each pixel
    the first sample on it, then the corners of its stairs taken out (1 px). {(x, y): sample}."""
    VX, VY, F, EYE = cam
    P = wire_pts(w, cam, n); s = np.linspace(0, 1, n); b = 4 * s * (1 - s)
    x = VX + F * P[:, 0] / P[:, 2] + D[0] * b; y = VY - F * (P[:, 1] - EYE) / P[:, 2] + D[1] * b
    px = {}
    for i in range(n - 1):
        m = int(np.ceil(max(abs(x[i + 1] - x[i]), abs(y[i + 1] - y[i])) * 3)) + 1
        for j in range(m):
            t = j / m; k = (int(np.floor(x[i] + (x[i + 1] - x[i]) * t)), int(np.floor(y[i] + (y[i + 1] - y[i]) * t)))
            if k not in px: px[k] = i
    keys = set(px)
    for (yy, xx) in sorted((k[1], k[0]) for k in px):
        if (xx, yy) not in keys: continue
        h = ((xx - 1, yy) in keys) + ((xx + 1, yy) in keys); v = ((xx, yy - 1) in keys) + ((xx, yy + 1) in keys)
        if h and v and h + v == 2: keys.discard((xx, yy))
    return {k: px[k] for k in keys}, P


def far(p, x, y):
    a = np.zeros((IH, IW, 4)); im = load(p); h, w = im.shape[:2]
    a[y:y + h, x:x + w] = im[:IH - y, :IW - x]; return a


def scene_maps(js):
    """Per pixel: the cherry in front (and its lightness), the dark behind, the pole, the lamp; the mountain, the tower."""
    import pole_lamp as PL
    city = load('layer_city_off.webp'); ca = city[..., 3] > 128
    front, tree, night = far('fuji_front.webp', *FAR_BOX), far('fuji_tree.webp', *FAR_BOX), far('fuji_night.webp', *FAR_BOX)
    aux = np.zeros((IH, IW, 3)); a = load('fuji_aux.webp', 'RGB'); aux[66:66 + a.shape[0], 320:320 + a.shape[1]] = a[:IH - 66]
    fa, ta, na = front[..., 3] > 128, tree[..., 3] > 128, night[..., 3] > 128
    cherry = fa | ((ta | ((aux[..., 0] > 128) & na)) & ~ca)
    src = np.where(fa[..., None], front, np.where(ta[..., None], tree, night))
    lum = lambda im: im[..., :3] @ np.array([0.299, 0.587, 0.114])
    q = np.where(lum(src) < 84, 0, np.where(lum(src) < 100, 1, 2))
    dark = ca & ~fa & (lum(city) < 60)
    pole = np.zeros((IH, IW), bool)
    for r0, r1, c0, c1 in json.loads(re.search(r'const COCC = (\{.*?\]\]\}\});', js).group(1))['pole']['runs']:
        pole[r0:r1 + 1, c0:c1 + 1] = True
    lamp = np.zeros((IH, IW), bool); x0, y0, x1, y1 = PL.BOX
    m = (PL.render_head(PL.BOX)[0] > 0) | (PL.render_arm(PL.BOX, True)[0] > 0) | (PL.render_straps(PL.BOX, True)[0] > 0)
    lamp[y0:y1, x0:x1] = m
    mount = na & ~cherry & ~ca                     # (the mountain: fuji_night's own, not the canopy painted into it)
    tw = np.zeros((IH, IW), bool); t = load('tower.webp')[..., 3] > 128; tw[104:104 + t.shape[0], 378:378 + t.shape[1]] = t
    yy, xx = np.mgrid[0:IH, 0:IW]; moon = np.hypot(xx - 577, yy - 87) < 45
    sky = ~ca & ~na & ~ta & ~fa
    return dict(cherry=cherry, q=q, dark=dark, pole=pole, lamp=lamp, mount=mount, tower=tw, moon=moon, sky=sky)


def codes(M):
    c = np.where(M['dark'], 1, 0)
    c = np.where(M['cherry'], 2 + M['q'], c)
    c = np.where(M['pole'], 5, c)
    return np.where(M['lamp'], 6, c).astype(np.uint8)


def swings():
    return [(dx, dy) for dx in (-SWING, -1.0, 0.0, 1.0, SWING) for dy in (-1.2, -0.6, 0.0)]


def hidden(code, Z, zin, pz):
    if code == 6: return True
    if code == 5: return Z > pz + 0.16
    if 2 <= code <= 4: return Z > zin - 0.7 * (code - 2)
    return False


def main(check_only):
    js = open(JS, encoding='utf-8').read(); D = wire_data(js); cam = D['cam']; M = scene_maps(js); C = codes(M)
    band = np.zeros((IH, IW), bool); bad = {}; vis = 0
    for wi, w in enumerate(D['w']):
        for sw in swings():
            px, P = wire_px(w, cam, sw)
            for (x, y), i in px.items():
                for r in ((y, y + 1) if w['k'] == 'tel' else (y,)):
                    band[r, x] = True
                    if hidden(C[r, x], P[i, 2], w['zin'], D['pole'][1]): continue
                    if sw == (0.0, 0.0): vis += 1
                    hit = [k for k, (a, b, c, d) in KEEP.items() if a <= x <= c and b <= r <= d]
                    if M['mount'][r, x]: hit.append('the mountain')
                    if M['tower'][r, x]: hit.append('the tower')
                    if M['moon'][r, x]: hit.append('the moon')
                    if M['sky'][r, x] and x < 835: hit.append('the sky over the mountain')
                    for h in hit: bad[(wi, h)] = bad.get((wi, h), 0) + 1
    print(f'{vis} px of wire at rest, visible;', 'clear of every place to keep' if not bad else 'ON: ' + ', '.join(f'wire {w} on {h} ({n} px)' for (w, h), n in bad.items()))
    if check_only: return 1 if bad else 0
    band = binary_dilation(band, iterations=5)
    ys, xs = np.nonzero(band); x0, y0, x1, y1 = xs.min(), ys.min(), xs.max() + 1, ys.max() + 1
    sub = np.where(band, C, 0)[y0:y1, x0:x1].ravel()
    runs, i = [], 0
    while i < len(sub):
        j = i
        while j < len(sub) and sub[j] == sub[i]: j += 1
        runs.append('abcdefg'[sub[i]] + str(j - i)); i = j
    line = 'const WIRE_M = ' + json.dumps({'box': [int(x0), int(y0), int(x1 - x0), int(y1 - y0)], 'rle': ''.join(runs)}, separators=(',', ':')) + ';'
    js2, n = re.subn(r'const WIRE_M = \{.*?\};', lambda m: line, js, count=1)
    if not n: sys.exit('no WIRE_M in street.js')
    open(JS, 'w', encoding='utf-8').write(js2)
    print(f'WIRE_M: box {x0},{y0} {x1 - x0}x{y1 - y0}, {len(runs)} runs, {len(line)} chars')
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main('--check' in sys.argv))
