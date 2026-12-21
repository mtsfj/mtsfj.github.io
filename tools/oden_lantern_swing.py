#!/usr/bin/env python3
"""The oden's red lantern in the wind, moved as one block: assets/oden_lantern.webp (lit) and assets/oden_lantern_off.webp.

    python3 tools/oden_lantern_swing.py                 writes both atlases (the same bytes each time)
    python3 tools/oden_lantern_swing.py --preview DIR   its frames over the street, lit and unlit, x1 and x6

street.js (ODEN.lantern, stepLantern) swings the lantern as a damped pendulum about its hook (410.31, 537.0) and shows one
frame of these atlases per half degree (ANGLES, -7.5 to 3.5: its foot to the right > 0), 46 x 56 each at the box (390,
528), side by side. Those frames used to be a drawing of their own, resampled at each half degree: at every change of
frame the paper's marks boiled, and the rest picture (the street layer's lantern) was not theirs. Now every frame is the
painter's lantern at rest itself, each of its rows moved sideways by a whole number of scene pixels, round(r sin a) (r: the
row's centre below the hook; 4 px at most, at its foot): no pixel resampled, no colour made, the same lantern in every
frame; at 0 and +-0.5 degrees no row moves. What a row leaves behind is the wall behind the lantern: each column of the
lantern takes the wall just under it (its planks run down), as tools/redraw_zones.py's oden_overlays() took it.

The lantern: its lit paper (red over blue, ODEN_LANTERN's box in redraw_zones.py) grown by a pixel and its holes filled
(its ribs, its dark outline, its marks), the one piece under the hook (not the noren's lit edge at x 421), and that
piece's convex hull (the marks that reach its left edge go with it). The cord above it (rows 536-540) never moves.

Lit (oden_lantern.webp, over the street): from layer_city_off.webp; a frame holds only the pixels that differ from the
layer (the rest frame and the +-0.5 degree ones empty: the street holds the lantern at rest). Unlit (oden_lantern_off.webp,
laid over the lit street as the lantern loses its light: the oden shut, the power cut): its rest frame is the unlit
lantern at rest as tools/redraw_zones.py leaves it (kept as it is: read from that atlas, never written over); each frame
is that rest frame, the same rows of the same lantern moved the same way, and what they leave the unlit wall under it
(the rest frame's own pixel there, else street_unlit.webp's). The two atlases hold the same lantern at the same place in
every frame. tools/redraw_zones.py (oden_overlays) writes both atlases its own way, from tools/src/edits/
oden_lantern*_before.webp: after it (and tools/bake_retouches.py), run this again. No image generated: the street's own
pixels. Needs numpy, scipy, Pillow.
"""
import os
import sys
import numpy as np
from PIL import Image
from scipy.ndimage import binary_dilation, binary_fill_holes, label
from scipy.spatial import ConvexHull

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIT, OFF = (os.path.join(ROOT, 'assets', n) for n in ('oden_lantern.webp', 'oden_lantern_off.webp'))
BOX = (390, 528, 46, 56)                               # a frame's box in the scene (street.js ODEN.lantern.box)
HOOK = (410.31, 537.0)                                 # the hook it swings about (street.js ODEN.lantern.hook)
ANGLES = [-7.5 + 0.5 * i for i in range(23)]           # a frame per half degree (street.js ODEN.lantern.angles)
REST = ANGLES.index(0.0)
WARM = (398, 536, 424, 573)                            # where its lit paper is (redraw_zones.py ODEN_LANTERN)


def load(path):
    return np.asarray(Image.open(path).convert('RGBA')).copy()


def lantern(city):
    """The lantern at rest in its box (bool, BOX's size): the lit paper grown by a pixel, its holes filled, the piece under
    the hook, its convex hull."""
    x0, y0, w, h = BOX
    c = city[y0:y0 + h, x0:x0 + w].astype(int)
    r = np.zeros((h, w), bool); r[WARM[1] - y0:WARM[3] - y0, WARM[0] - x0:WARM[2] - x0] = True
    paper = r & (c[..., 0] > 90) & (c[..., 0] > c[..., 2] + 30)
    k = binary_fill_holes(binary_dilation(paper, iterations=1)) & binary_dilation(r, iterations=1)
    lab, _ = label(k)
    piece = lab == lab[int(HOOK[1]) + 16 - y0, int(HOOK[0]) - x0]   # (its middle, 16 rows under the hook)
    ys, xs = np.nonzero(piece)
    E = ConvexHull(np.c_[xs, ys].astype(float)).equations
    gy, gx = np.mgrid[0:h, 0:w]
    return ((np.c_[gx.ravel(), gy.ravel()] @ E[:, :2].T + E[:, 2]) <= 1e-9).all(1).reshape(h, w)


def shifts(deg):
    """Each row's move (whole scene px, > 0 to the right) at deg: round(r sin a), r its centre's depth under the hook."""
    y0, h = BOX[1], BOX[3]
    v = (np.arange(h) + y0 + 0.5 - HOOK[1]) * np.sin(np.deg2rad(deg))
    return (np.sign(v) * np.floor(np.abs(v) + 0.5)).astype(int)


def behind(src, lan, alt=None):
    """The wall behind the lantern (RGB, the box): each of its columns takes the wall just under it; from src, or where src
    is transparent there, from alt."""
    out = src[..., :3].copy()
    for x in np.nonzero(lan.any(0))[0]:
        ys = np.nonzero(lan[:, x])[0]; yb = min(ys[-1] + 1, lan.shape[0] - 1)
        px = src[yb, x, :3] if alt is None or src[yb, x, 3] else alt[yb, x, :3]
        out[ys, x] = px
    return out


def frame(base, lan, wall, deg):
    """base (RGBA, the box) with the lantern's rows moved by deg: where it was, its wall; where it is, its pixels."""
    f = base.copy(); s = shifts(deg); w = lan.shape[1]
    f[lan, :3] = wall[lan]; f[lan, 3] = 255
    for y in np.nonzero(lan.any(1))[0]:
        xs = np.nonzero(lan[y])[0]; xd = xs + s[y]
        assert xd.min() >= 0 and xd.max() < w, 'the lantern left its box'
        f[y, xd, :3] = base[y, xs, :3]; f[y, xd, 3] = 255
    return f


def build():
    x0, y0, w, h = BOX
    city, unlit, off = load(os.path.join(ROOT, 'assets', 'layer_city_off.webp')), load(os.path.join(ROOT, 'assets', 'street_unlit.webp')), load(OFF)
    assert off.shape[:2] == (h, w * len(ANGLES)), 'oden_lantern_off.webp: not 23 frames of 46 x 56'
    lan = lantern(city)
    c = city[y0:y0 + h, x0:x0 + w].copy(); c[..., 3] = 255
    u = unlit[y0:y0 + h, x0:x0 + w].copy(); u[..., 3] = 255
    r0 = off[:, REST * w:(REST + 1) * w].copy()        # the unlit lantern at rest (kept)
    assert r0[lan, 3].min() == 255, 'the unlit rest frame does not cover the lantern'
    wl, wu = behind(c, lan), behind(r0, lan, u)
    A, B = np.zeros((h, w * len(ANGLES), 4), np.uint8), np.zeros_like(off)
    for i, a in enumerate(ANGLES):
        f = frame(c, lan, wl, a); f[(f[..., :3] == c[..., :3]).all(-1)] = 0   # (lit: only what differs from the street)
        A[:, i * w:(i + 1) * w] = f
        B[:, i * w:(i + 1) * w] = frame(r0, lan, wu, a)   # (unlit: the rest frame whole, its hidden pixels too)
    return A, B, lan


def save(a, path):
    Image.fromarray(a, 'RGBA').save(path, 'WEBP', lossless=True, quality=100, method=6, exact=True)


def preview(d, A, B):
    os.makedirs(d, exist_ok=True)
    x0, y0, w, h = BOX
    city = load(os.path.join(ROOT, 'assets', 'layer_city_off.webp'))[y0:y0 + h, x0:x0 + w, :3]
    for name, S in (('lit', A), ('unlit', B)):
        row = []
        for i in range(len(ANGLES)):
            f = S[:, i * w:(i + 1) * w]
            row += [np.where(f[..., 3:] > 0, f[..., :3], city), np.full((h, 1, 3), 255, np.uint8)]
        im = Image.fromarray(np.hstack(row))
        im.save(os.path.join(d, f'oden_lantern_{name}_x1.png'))
        im.resize((im.width * 6, im.height * 6), Image.NEAREST).save(os.path.join(d, f'oden_lantern_{name}_x6.png'))


def main():
    A, B, lan = build()
    if '--preview' in sys.argv:
        preview(sys.argv[sys.argv.index('--preview') + 1], A, B); return
    save(A, LIT); save(B, OFF)
    moved = [int((A[:, i * BOX[2]:(i + 1) * BOX[2], 3] > 0).sum()) for i in range(len(ANGLES))]
    print('oden lantern:', int(lan.sum()), 'px moved as one block; lit pixels per frame', moved)


if __name__ == '__main__':
    main()
