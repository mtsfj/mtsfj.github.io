#!/usr/bin/env python3
"""assets/fuji_glow.webp: where the last sunlight can fall on the painter's snow of Fuji (紅富士, the alpenglow), pixel for
pixel, for the street's FJG layer (assets/street.js). Nothing is drawn: it only says, of the painter's own pixels, which
are the snow's lit facets and how high each sits for the Earth's shadow climbing the cone.

    python3 tools/fuji_glow.py       (again after any change to fuji_night.webp or fuji_aux.webp)

The box: scene x 376..832, y 256..396 (456 x 140), the upper cone with all its snow. Opaque (A 255) on the lit facets
only: the snow the painter lit from the left (light: luminance over .30, and warm: red over blue by more than .12), not
the cherry's pixels (fuji_aux R), not lone specks (a facet of fewer than 4 px stays as painted); the gullies, the shaded
right-hand facets, the rock and the sky are transparent (0, left as painted).
R: the pixel's height for the shadow line, 1..255 = (h - 210) x 1.25. h is its row, raised where the lit facets are broad
   (a ridge, a tongue of snow: it keeps the light longer) and lowered where they break up (a gully loses it first), by up
   to 11 px; raised on the painter's lighter strokes (they face the sun a little more), up to 4 px; and a smooth wander of
   the terrain (two scales, 13 x 9 and 41 x 30 px, a few px): the shadow's edge follows the painted ridges and gullies and
   changes its shape as it climbs, never a ruler.
G: how broad the lit facet is round the pixel (its share of lit snow within ~1.5 px, 0..255): the light is fuller in the
   middle of a facet, a step lower by a gully's edge.
B: 255 the snow's face; 128 the slope's rim (fuji_aux G: the dusk sky's light on the silhouette): lit in the band, but
   left as painted under it (it is the sky's light, not the sun's).
Needs Pillow, numpy and scipy.
"""
import os
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PLANE = (376, 66)                     # fuji_night.webp's place (640 x 640)
AUXX = 320                            # fuji_aux.webp's left (its box: 320, 66, 696 x 640)
BOX = (376, 256, 456, 140)            # this texture's box in the scene: x, y, w, h (street.js: FJG)


def main():
    fn = np.asarray(Image.open(os.path.join(ROOT, 'assets/fuji_night.webp')).convert('RGBA')).astype(float)
    aux = np.asarray(Image.open(os.path.join(ROOT, 'assets/fuji_aux.webp')).convert('RGB')).astype(float)
    x0, y0, w, h = BOX
    c = fn[y0 - PLANE[1]:y0 - PLANE[1] + h, x0 - PLANE[0]:x0 - PLANE[0] + w]
    ax = aux[y0 - PLANE[1]:y0 - PLANE[1] + h, x0 - AUXX:x0 - AUXX + w]
    rgb, a = c[:, :, :3] / 255.0, c[:, :, 3]
    L = rgb @ np.array([0.299, 0.587, 0.114]); warm = rgb[:, :, 0] - rgb[:, :, 2]
    ys = np.mgrid[y0:y0 + h, x0:x0 + w][0].astype(float)
    lit = (a > 250) & (L > 0.30) & (warm > 0.12) & (ax[:, :, 0] < 128) & (ys < 392)
    lab, n = ndi.label(lit, structure=np.ones((3, 3)))
    size = ndi.sum(lit, lab, index=np.arange(1, n + 1))
    lit &= np.isin(lab, 1 + np.nonzero(size >= 4)[0])                 # (lone specks: as painted)
    rim = ax[:, :, 1] > 0
    T = ndi.gaussian_filter(lit.astype(float), 2.5)                    # the facets' breadth: ridges and tongues keep the light
    lf = lit.astype(float)                                              # the painter's strokes in the snow: a lighter stroke faces the
    Ls = ndi.gaussian_filter(np.where(lit, L, 0), 0.8) / np.maximum(ndi.gaussian_filter(lf, 0.8), 1e-3)   # sun a little more, it keeps
    Lw = ndi.gaussian_filter(np.where(lit, L, 0), 6) / np.maximum(ndi.gaussian_filter(lf, 6), 1e-3)       # the light a little lower
    stroke = np.clip((Ls - Lw) / 0.02, -1.5, 1.5)
    rs = np.random.RandomState(7)
    def wander(sx, sy):                                                 # a smooth noise of the scene px, its knots sx x sy apart
        gy, gx = np.arange(y0 - 2 * sy, y0 + h + 3 * sy, sy), np.arange(x0 - 2 * sx, x0 + w + 3 * sx, sx)
        k = rs.rand(len(gy), len(gx))
        yy, xx = np.mgrid[y0:y0 + h, x0:x0 + w].astype(float)
        n = ndi.map_coordinates(k, [(yy - gy[0]) / sy, (xx - gx[0]) / sx], order=3, mode='nearest')
        return (n - n.mean()) / (n.std() + 1e-6)
    hgt = ys - 22.0 * (T - 0.5) - 3.0 * stroke + 3.0 * wander(13, 9) + 2.5 * wander(41, 30)
    T2 = ndi.gaussian_filter(lit.astype(float), 1.5)
    out = np.zeros((h, w, 4), np.uint8)
    out[:, :, 0] = np.clip(np.round((hgt - 210.0) * 1.25), 1, 255)
    out[:, :, 1] = np.clip(np.round(T2 * 255), 0, 255)
    out[:, :, 2] = np.where(rim, 128, 255)
    out[:, :, 3] = np.where(lit, 255, 0)
    out[~lit, :3] = 0
    Image.fromarray(out, 'RGBA').save(os.path.join(ROOT, 'assets/fuji_glow.webp'), lossless=True, quality=100, method=6, exact=True)
    print('assets/fuji_glow.webp: %d lit px (%d on the rim)' % (lit.sum(), (lit & rim).sum()))


if __name__ == '__main__':
    main()
