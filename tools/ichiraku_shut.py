#!/usr/bin/env python3
"""Ichiraku shut, its kitchen out: its shop front as the unlit street has it, under the shut glass.

    python3 tools/ichiraku_shut.py                 writes assets/ichiraku_shut.webp (the same bytes each time)
    python3 tools/ichiraku_shut.py --preview DIR   the front shut, before and after, x3 (nothing written)

The street's layer (layer_city_off) has Ichiraku open: its room lit behind the glass, its lattice transom over the door lit
from inside like the shop (the owner's V3, 12/11), their light on the frame round them. When the shop shuts its kitchen
goes out last and street.js lays assets/shop_off.webp over the front: the glass dark with the street's reflection, at 0.88,
and only partly over the transom (its slats left as they are). So all night the lit room still showed through the glass at
12 % and the transom's slats and frame kept their full light: a warm panel over a shut door, its source out.

This picture is the front where the two layers differ (the room, the transom, their light round them), as street_unlit has
it, the street's own front with the shop's light out; street.js lays it just under shop_off as the kitchen goes out (IRSH),
so the shut glass and its reflection are drawn over the dark room, not the lit one. Alpha 255 where the layers differ by
more than a trace, 0 elsewhere (the wall, the lamps and their fans, the sign are the layers' and their own sprites').
Needs numpy and Pillow.
"""
import os
import sys
import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BOX = (1112, 420, 1276, 768)                  # x0, y0, x1, y1 (shop_off's own box: the glass, the transom, the step)
TRACE = 3                                     # (a difference of the three channels' sum at most this: the same pixel)
OUT = os.path.join(ROOT, 'assets', 'ichiraku_shut.webp')


def shut(city, unlit):
    x0, y0, x1, y1 = BOX
    c, u = city[y0:y1, x0:x1].astype(int), unlit[y0:y1, x0:x1]
    m = np.abs(c - u).sum(2) > TRACE
    rgba = np.zeros((y1 - y0, x1 - x0, 4), np.uint8)
    rgba[..., :3] = u
    rgba[..., 3] = np.where(m, 255, 0)
    return rgba


def main():
    city = np.array(Image.open(os.path.join(ROOT, 'assets', 'layer_city_off.webp')).convert('RGB'))
    unlit = np.array(Image.open(os.path.join(ROOT, 'assets', 'street_unlit.webp')).convert('RGB'))
    rgba = shut(city, unlit)
    if len(sys.argv) > 2 and sys.argv[1] == '--preview':
        d = sys.argv[2]; os.makedirs(d, exist_ok=True)
        x0, y0, x1, y1 = BOX
        so = Image.open(os.path.join(ROOT, 'assets', 'shop_off.webp')).convert('RGBA')
        so = Image.fromarray((np.asarray(so).astype(np.float64) * [1, 1, 1, 0.88]).round().astype(np.uint8))
        before = Image.fromarray(city[y0:y1, x0:x1]).convert('RGBA'); before.alpha_composite(so)
        after = Image.fromarray(city[y0:y1, x0:x1]).convert('RGBA'); after.alpha_composite(Image.fromarray(rgba)); after.alpha_composite(so)
        for name, im in (('before', before), ('after', after)):
            im.convert('RGB').resize((im.width * 3, im.height * 3), Image.NEAREST).save(os.path.join(d, 'ichiraku_shut_' + name + '.png'))
        return
    Image.fromarray(rgba).save(OUT, lossless=True, quality=100, method=6, exact=True)
    print('wrote', OUT)


if __name__ == '__main__':
    main()
