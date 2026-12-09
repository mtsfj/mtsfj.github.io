#!/usr/bin/env python3
"""assets/tower_light.webp: the spring light-up of Ho-Oh's tower (the Bell Tower), floodlights hidden in the mist at its foot,
for the street's TLU layer (assets/street.js). Nothing is drawn: it only says, of the painter's own pixels of the tower
(assets/tower.webp, 163 x 234, its place in the scene 378, 104), how much warm light each one sends back, and street.js adds
it over the tower (additive, at the tower's depth).

    python3 tools/tower_lightup.py                 writes assets/tower_light.webp (the same bytes each time)
    python3 tools/tower_lightup.py --map           prints the per-row map (width, the mist's t, what the row is)
    python3 tools/tower_lightup.py --preview DIR CAPTURE.png   the tower at 1:1 and x3 over a 1:1 desktop capture, at each
                                                   strength (nothing written)
    python3 tools/tower_lightup.py --k 0.30        writes it at another strength (to try the restrained and strong ones in
                                                   the street; the shipped one is K)

Floodlights at a pagoda's foot light it from below. By Lambert's cosine law a face gets light only if it faces the lamp:
the eaves' undersides and their bracket sets (facing down and out) catch it most, the fascia under the eave's edge and the
upper wall a step less, the roofs' upper faces (facing up) none, and each roof casts its shadow up the foot of the storey
above it (its railing and the wall's lowest row). The painter's silhouette gives the rows: the width flares out to each
eave's widest row (the roof's upper face, from the storey's railing down to it), then narrows back to the wall (the
underside: first the fascia, still nearly as wide, then the soffit and brackets), then the wall, then the railing of the
storey below, in the shadow of the next roof. Each lit pixel's light is its face's share of the light (soffit 1, fascia
.5, upper wall .3) times its own lightness (the painter's mottling carried: a lighter stroke sends back more), in four
whole steps (a lit face's darkest strokes keep the first: less light, never none), times the pixel's own alpha: the painter's mist (Koschmieder: what is seen is the object times t plus the
air times 1 - t; the tower's alpha falls from 1 at row 259 to nothing at its foot, so the light added through the mist is
the light at the tower times t, the lower tiers fainter, the upper ones clear). The colour: a warm floodlight, about
3000 K (halogen-gold), at the strength K. The spire stays as painted (in the top roof's shadow from the foot).
RGB: the light to add (0..255), A: 255 where there is any, 0 elsewhere. street.js splits it in three banks of rows
(BANKS, printed): the upper two tiers, the middle two, the lower three in the mist; their splits fall in the dark roofs.
Needs Pillow and numpy.
"""
import os
import sys
import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PLANE = (378, 104)                      # tower.webp's place in the scene (street.js: towerMesh)
WALL = 40                               # the storeys' wall, its width in px (the painter's 38-42)
SHADOW = 6                              # rows above each roof's upper face in its shadow: the railing and the wall's lowest row
FACE = {'fascia': 0.5, 'soffit': 1.0, 'wall': 0.3}   # each face's share of the light from below
STEPS = 4                               # the light's whole steps
GOLD = np.array([1.0, 0.72, 0.42])      # a 3000 K floodlight (halogen-gold), sRGB, its brightest channel 1
K = 0.40                                # the light's strength: the brightest step adds K x GOLD (restrained .30, strong .52)
BANKS = [(0, 121), (121, 166), (166, 234)]   # texture rows: tiers 1-2, 3-4, 5-7 (the splits in the roofs' upper faces)


def load():
    a = np.asarray(Image.open(os.path.join(ROOT, 'assets/tower.webp')).convert('RGBA')).astype(float)
    return a[..., :3] / 255.0, a[..., 3] / 255.0


def rows(A):
    """Each row's width (columns at half its strongest alpha or more), the mist's t (its strongest alpha) and its kind."""
    H = A.shape[0]
    amax = A.max(1)
    w = np.array([(A[y] >= 0.5 * amax[y]).sum() if amax[y] > 0.03 else 0 for y in range(H)])
    peaks = [y for y in range(1, H - 1) if w[y] >= 60 and w[y] >= w[y - 1] and w[y] > w[y + 1]]   # each eave's widest row
    kind = ['spire'] * H
    tiers = []
    for p in peaks:
        f0 = p
        while f0 - 1 >= 0 and w[f0 - 1] > WALL + 5 and w[f0 - 1] <= w[f0] + 3: f0 -= 1      # the upper face, up to the railing
        u1 = p + 1
        while u1 < H and w[u1] > WALL + 4 and u1 - p <= 6: u1 += 1                           # the underside, down to the wall
        tiers.append((f0, p, u1))
    for i, (f0, p, u1) in enumerate(tiers):
        for y in range(f0, p): kind[y] = 'face'
        kind[p] = 'eave'
        for y in range(p + 1, u1): kind[y] = 'fascia' if w[y] >= 0.9 * w[p] else 'soffit'
        if i + 1 < len(tiers):
            nf = tiers[i + 1][0]
            for y in range(u1, nf): kind[y] = 'shadow' if y >= nf - SHADOW else 'wall'
    return w, amax, kind, tiers


def light(k=K):
    rgb, A = load()
    w, amax, kind, tiers = rows(A)
    L = rgb @ np.array([0.299, 0.587, 0.114])
    E = np.array([FACE.get(c, 0.0) for c in kind])
    lit = (E[:, None] > 0) & (A > 0.02)
    ref = np.percentile(L[lit & (E[:, None] >= 1.0)], 90)              # the soffits' lighter strokes: the full step
    v = E[:, None] * np.clip(L / ref, 0, 1)
    q = np.clip(np.floor(v * STEPS + 0.5), 1, STEPS) / STEPS           # whole steps, by the pixel's own lightness (a lit face's
    # darkest strokes keep the first step: less light, never none)
    add = q[..., None] * GOLD * k * A[..., None]                        # through the painter's mist (the pixel's alpha)
    add[~lit] = 0
    return add, (lit & (q > 0)), (w, amax, kind, tiers)


def write(k=K):
    add, lit, (w, amax, kind, tiers) = light(k)
    out = np.zeros(add.shape[:2] + (4,), np.uint8)
    out[..., :3] = np.clip(np.round(add * 255), 0, 255).astype(np.uint8)
    out[..., 3] = np.where(lit & (out[..., :3].max(2) > 0), 255, 0)
    out[out[..., 3] == 0, :3] = 0
    Image.fromarray(out, 'RGBA').save(os.path.join(ROOT, 'assets/tower_light.webp'), lossless=True, quality=100, method=6, exact=True)
    print('assets/tower_light.webp: %d lit px; tiers (face from, eave, underside to): %s; banks %s'
          % ((out[..., 3] > 0).sum(), [(f + PLANE[1], p + PLANE[1], u + PLANE[1]) for f, p, u in tiers], BANKS))


def show_map():
    rgb, A = load()
    w, amax, kind, tiers = rows(A)
    for y in range(len(w)):
        print('%d  w %2d  t %.2f  %s' % (y + PLANE[1], w[y], amax[y], kind[y]))


def preview(d, cap):
    os.makedirs(d, exist_ok=True)
    base = np.asarray(Image.open(cap).convert('RGB')).astype(float) / 255.0
    x0, y0 = PLANE
    for tag, k in (('restrained', 0.30), ('medium', K), ('strong', 0.52)):
        add, lit, _ = light(k)
        o = base.copy(); h, ww = add.shape[:2]
        o[y0:y0 + h, x0:x0 + ww] = np.clip(o[y0:y0 + h, x0:x0 + ww] + add, 0, 1)
        im = Image.fromarray(np.round(o * 255).astype(np.uint8))
        im.crop((370, 95, 550, 345)).save(os.path.join(d, 'tower_%s_x1.png' % tag))
        im.crop((370, 95, 550, 345)).resize((540, 750), Image.NEAREST).save(os.path.join(d, 'tower_%s_x3.png' % tag))


def main():
    if '--map' in sys.argv: show_map(); return
    if len(sys.argv) > 3 and sys.argv[1] == '--preview': preview(sys.argv[2], sys.argv[3]); return
    write(float(sys.argv[2]) if len(sys.argv) > 2 and sys.argv[1] == '--k' else K)


if __name__ == '__main__':
    main()
