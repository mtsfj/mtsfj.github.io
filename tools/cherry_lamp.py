#!/usr/bin/env python3
"""assets/cherry_lamp.webp: where the street lamp's light can fall on the painter's own cherry blossoms (夜桜, yozakura: the
cherry lit by the night lamps), and how much, pixel for pixel, for the street's YZK layer (assets/street.js). Nothing is
drawn: it only says, of the blossom pixels of the cherry's layer (fuji_tree.webp, which fuji_front.webp copies in front of
the city), which take the lamp's light and how strongly; street.js turns that into a few crisp tones, each pixel's tone set
by its own painted lightness.

    python3 tools/cherry_lamp.py             (again after any change to fuji_tree.webp, or to the lamp's place)
    python3 tools/cherry_lamp.py --preview DIR [--shot d14.png]   (the light's steps over a 14 h capture, x1 and x3)

The light: the lamp's drop lens (scene x 855..913, y 153..165, its centre at LAMP), a point a little in front of the crown
(DZ px toward the lens: the head hangs among the blossoms, a hand's breadth before them).
- Its falloff: the inverse square of the distance in three dimensions (so the nearest clusters are not infinitely bright).
- Its hood: the lens is shaded on top, so nothing above the horizontal through the lens's top (y 155); a few degrees of
  grazing light from its rim (the drop lens's side), none past CUT degrees.
- The clusters' facing: the blossoms read as a relief (their blossom-ness, blurred: the clusters' bodies high, the gaps
  low), each pixel's normal from that relief; the light is Lambert's cosine with a little wrap (petals are thin and let
  light through), raised to FACEP so the relief reads (a cluster's lit side a few steps over its far side): the sides
  and undersides turned to the lamp take it, the sides turned away keep the dusk.
- Who takes it: the cherry's opaque or half opaque pixels that are blossom (light enough, pink: red over blue); the deep
  gaps (dark, in a thin part of the relief), the twigs and the limbs (dark, grey) stay as painted.
The box: scene x 808..1016, y 66..386 (BOX), the crown round the lamp, all the light can reach.
R: log2 of the light's irradiance, (log2 E + 14) x 18, 1..255 (E 1: a cluster facing the lens at DZ px); A: 255 where the
pixel takes it (and the light there is not past any reach street.js can ask, E over 2^-10), else 0; G, B and the RGB of
the others 0.
Needs Pillow, numpy and scipy.
"""
import argparse, os
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PLANE = (376, 66)                 # fuji_tree.webp's place (640 x 640)
BOX = (808, 66, 208, 320)         # this texture's box in the scene: x, y, w, h (street.js: YZK)
LAMP = (884.0, 160.0)             # the lens's centre (lamp.webp's opaque glass: 855..913 x 153..165)
TOP = 155.0                       # the hood's lower lip: no light above the horizontal through it
DZ = 26.0                         # the lens before the crown (px at its depth)
CUT = 12.0                        # the lens's grazing light above that horizontal, degrees (none past it)
RELIEF = 2.2                      # the relief's blur (px) and its slope's scale
SLOPE = 14.0
WRAP = 0.12                       # Lambert's wrap (thin petals)
FACEP = 2.5                       # the facing's power (the clusters' relief: the higher, the rounder they read)
W = np.array([0.299, 0.587, 0.114])


def load():
    t = np.asarray(Image.open(os.path.join(ROOT, 'assets/fuji_tree.webp')).convert('RGBA')).astype(float)
    x0, y0, w, h = BOX
    return t[y0 - PLANE[1]:y0 - PLANE[1] + h, x0 - PLANE[0]:x0 - PLANE[0] + w]


def field(c):
    x0, y0, w, h = BOX
    rgb, a = c[:, :, :3] / 255.0, c[:, :, 3] / 255.0
    L = rgb @ W
    pink = rgb[:, :, 0] - rgb[:, :, 2]
    bl = a * np.clip((L - 0.12) / 0.3, 0, 1) * np.clip((pink + 0.02) / 0.08, 0, 1)   # blossom-ness: light and pink
    hgt = ndi.gaussian_filter(bl, RELIEF)
    gy, gx = np.gradient(hgt)
    n = np.dstack([-SLOPE * gx, -SLOPE * gy, np.ones_like(gx)])                    # (x right, y down, z to the eye)
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    ys, xs = np.mgrid[y0:y0 + h, x0:x0 + w].astype(float) + 0.5
    lx, ly, lz = LAMP[0] - xs, LAMP[1] - ys, np.full_like(xs, DZ)
    d = np.sqrt(lx * lx + ly * ly + lz * lz)
    face = np.clip(((n[:, :, 0] * lx + n[:, :, 1] * ly + n[:, :, 2] * lz) / d + WRAP) / (1 + WRAP), 0, 1)
    up = TOP - ys                                                                   # above the hood's lip
    elev = np.degrees(np.arctan2(np.maximum(up, 0), np.sqrt((xs - LAMP[0]) ** 2 + DZ * DZ)))
    hood = np.where(up <= 0, 1.0, np.clip(1 - elev / CUT, 0, 1) ** 2)
    E = (DZ / d) ** 2 * face ** FACEP * hood
    dens = ndi.gaussian_filter(bl, 3.0)
    take = (a > 0.05) & (pink > -0.01) & ((L >= 0.24) | ((L >= 0.15) & (dens >= 0.45))) & (E > 2.0 ** -10)
    return dict(L=L, a=a, E=E, take=take, face=face, hood=hood)


def write(f):
    x0, y0, w, h = BOX
    out = np.zeros((h, w, 4), np.uint8)
    lg = np.log2(np.maximum(f['E'], 2.0 ** -14))
    out[:, :, 0] = np.clip(np.round((lg + 14) * 18), 1, 255)
    out[:, :, 3] = np.where(f['take'], 255, 0)
    out[~f['take'], :3] = 0
    Image.fromarray(out, 'RGBA').save(os.path.join(ROOT, 'assets/cherry_lamp.webp'), lossless=True, quality=100, method=6, exact=True)
    print('assets/cherry_lamp.webp: %d px take the light' % f['take'].sum())


def tones(n=7, lo=0.55, hi=0.93):
    """the light's tones: the painter's lightest blossom (195, 105, 124) toward the lens's core (252, 235, 232), at evenly
    spaced lightnesses (each a step)"""
    base, white = np.array([195, 105, 124]) / 255.0, np.array([252, 235, 232]) / 255.0
    Lb, Lw = base @ W, white @ W
    out = []
    for L in np.linspace(lo, hi, n):
        f = (L - Lb) / (Lw - Lb)
        out.append(np.round((base + f * (white - base)) * 255))
    return np.array(out)


def preview(f, d, shot, gain, B=16.0, cmax=6.0, n=7):
    """the tone each pixel would take (as street.js picks it) over a capture at 14 h, x1 and x3"""
    x0, y0, w, h = BOX
    s = np.asarray(Image.open(shot).convert('RGB')).astype(float)
    lg = np.round((np.log2(np.maximum(f['E'], 2.0 ** -14)) + 14) * 18) / 18 - 14
    t = np.floor(np.minimum(lg + gain, cmax) + B * (f['L'] - 0.5))
    T = tones(n)
    crop = s[y0:y0 + h, x0:x0 + w].copy()
    m = f['take'] & (t >= 0)
    ti = np.clip(t, 0, n - 1).astype(int)
    tones_ = T
    a = f['a'][:, :, None]
    crop[m] = (tones_[ti] * a + crop * (1 - a))[m]
    s2 = s.copy(); s2[y0:y0 + h, x0:x0 + w] = crop
    os.makedirs(d, exist_ok=True)
    Image.fromarray(np.clip(s2, 0, 255).astype(np.uint8)).save(os.path.join(d, 'cherry_lamp_x1.png'))
    c3 = Image.fromarray(np.clip(s2[90:340, 780:1016], 0, 255).astype(np.uint8))
    c3.resize((c3.width * 3, c3.height * 3), Image.NEAREST).save(os.path.join(d, 'cherry_lamp_x3.png'))
    print('tones:', [(int(k), int(((t == k) & f['take']).sum())) for k in range(-1, n + 1)], 'lit px', int(m.sum()))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--preview', metavar='DIR')
    ap.add_argument('--shot')
    ap.add_argument('--gain', type=float, default=6.0)
    ap.add_argument('--B', type=float, default=16.0)
    ap.add_argument('--cmax', type=float, default=6.0)
    a = ap.parse_args()
    f = field(load())
    if a.preview:
        preview(f, a.preview, a.shot, a.gain, a.B, a.cmax)
    else:
        write(f)


if __name__ == '__main__':
    main()
