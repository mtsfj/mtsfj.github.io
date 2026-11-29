#!/usr/bin/env python3
"""Ichiraku's emblem unlit: the round milky disc on its sign board (a ramen bowl in red, its chopsticks and steam), out.

    python3 tools/ichiraku_emblem.py                 writes assets/ichiraku_emblem_off.webp (the same bytes each time)
    python3 tools/ichiraku_emblem.py --preview DIR   the disc lit and unlit, x8 (nothing written)

The disc is a light: lit from inside with the neon beside it on the same board. Both layers have it lit (its cream face at
~(130, 118, 78), identical in layer_city_off and street_unlit), so when Ichiraku shuts at 2 h, in the power cut and in the
finale's blackout the neon went out and the disc stayed lit on the dark board. street.js lays this picture over it at
one minus the neon's level (EMB).

Unlit, the disc takes the street's own unlit milky sign face: the dagashi-ya's box as it shows shut (tools/dagashi_sign.py,
its OFF greys, their mean), the cool grey of milky plastic in the dusk. One transform for every pixel of the disc and its
soft edge: each channel times the ratio of that grey to the disc's lit face's mean, so its painted shading, its red bowl
(a dark red now) and its glyphs keep their places and their order of tones. Only the disc and its edge are written (alpha
255 there, 0 elsewhere): the board and its rim are the layer's. Needs numpy and Pillow.
"""
import os
import sys
import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BOX = (1116, 394, 1143, 422)                  # x0, y0, x1, y1 (the disc and the board round it)
OFF = np.array([(50.0, 53.0, 71.0), (55.0, 58.0, 76.0), (60.0, 63.0, 81.0), (65.0, 68.0, 86.0)]).mean(0)   # (dagashi_sign.OFF)
OUT = os.path.join(ROOT, 'assets', 'ichiraku_emblem_off.webp')


def disc(c):
    """The disc's pixels: its cream face, its red strokes, and the soft edge one pixel round them (lighter than the board)."""
    R, G, B = c[..., 0], c[..., 1], c[..., 2]; L = c.mean(2)
    face = (R > 85) & (G > 70) & (R - B > 15)
    ink = (R > G + 30) & (R > 60)
    core = face | ink
    edge = np.zeros_like(core)
    edge[1:] |= core[:-1]; edge[:-1] |= core[1:]; edge[:, 1:] |= core[:, :-1]; edge[:, :-1] |= core[:, 1:]
    return face, core | (edge & (L > 30))


def unlit(city):
    x0, y0, x1, y1 = BOX
    c = city[y0:y1, x0:x1].astype(np.float64)
    face, m = disc(c)
    f = OFF / c[face].mean(0)                     # (per channel: the lit face's mean to the unlit milky grey)
    out = np.clip(np.round(c * f), 0, 255).astype(np.uint8)
    rgba = np.zeros((c.shape[0], c.shape[1], 4), np.uint8)
    rgba[..., :3] = out
    rgba[..., 3] = np.where(m, 255, 0)
    return rgba


def main():
    city = np.array(Image.open(os.path.join(ROOT, 'assets', 'layer_city_off.webp')).convert('RGB'))
    rgba = unlit(city)
    if len(sys.argv) > 2 and sys.argv[1] == '--preview':
        d = sys.argv[2]; os.makedirs(d, exist_ok=True)
        x0, y0, x1, y1 = BOX
        before = Image.fromarray(city[y0:y1, x0:x1])
        a = before.convert('RGBA'); a.alpha_composite(Image.fromarray(rgba))
        for name, im in (('lit', before), ('unlit', a.convert('RGB'))):
            im.resize((im.width * 8, im.height * 8), Image.NEAREST).save(os.path.join(d, 'emblem_' + name + '.png'))
        return
    Image.fromarray(rgba).save(OUT, lossless=True, quality=100, method=6, exact=True)
    print('wrote', OUT)


if __name__ == '__main__':
    main()
