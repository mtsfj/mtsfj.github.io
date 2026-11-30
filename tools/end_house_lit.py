#!/usr/bin/env python3
"""The far house's ground floor lived in: its front room's window and its entrance's lattice doors lit from inside.

    python3 tools/end_house_lit.py                 writes assets/win_z9_room.webp, assets/win_z9_hall.webp and their
                                                   boxes in street.js's ASSETS.comps (the same bytes each time)
    python3 tools/end_house_lit.py --preview DIR   the ground floor dark and lit, x1 and x6 (nothing written)

The house at the street's end (tools/end_house.py) had its upstairs window lit (win_z9_window, a home on its hours) and
its ground floor always dark: the front room's window (two sliding sashes of frosted glass, x 778-800, y 581-602) and
the entrance's two sliding doors (a lattice over frosted glass, x 808-860, y 581-605; the right leaf open a little, the
gap x 832-836). As in any Japanese house at dusk, a light inside shows through the frosted glass: the panes glow, the
lattice's slats stand dark against the glass behind them (格子戸), the gap of the open leaf shows the lit hall, its foot
the dark of the entrance's floor (where the cat sits: street.js CAT).

Two comps, two lights of one household (street.js, two 'home's on their own spells and bedtimes): the front room
(win_z9_room) and the entrance hall (win_z9_hall). Their geometry is end_house.py's own (its _front(): each pixel's
kind, 5 the window's glass, 3 the dark behind a lattice, 4 the gap); only those pixels are written, the frames, the
glazing bar, the slats and the rails stay the painter's (the lantern's light on them kept: its comp under these). Their
colours are the household's light as the painter lit the floor above (the lit curtains of win_z9_window, its tones by
brightness: one tone family), each pixel the tone its light reaches, no blend: a lamp in the middle of the room behind
the glass (each pane a little brighter at its top, darker toward the window's ends), the hall's lamp further in (dimmer,
falling toward the doors' foot and their outer stiles). No image generated: light only, on the painter's own drawing.
Needs numpy, Pillow and scipy (end_house.py's).
"""
import os
import re
import sys
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import end_house as EH                                  # noqa: E402  (the ground floor's geometry: _front, SASH, LEAVES, GAP)

ASSETS = os.path.join(ROOT, 'assets')
ROOM = ('win_z9_room', (777, 580, 802, 604))           # its comp's box (x0, y0, x1, y1: exclusive ends), the sashes
HALL = ('win_z9_hall', (808, 578, 861, 634))           # the two leaves and the gap between them
TONES = 16                                             # the floor above's lit tones (its curtains by brightness)
ROOM_K = (0.97, 0.62)                                  # the room's glass: at its panes' tops in the middle, at their feet
ROOM_END = 0.20                                        # (less toward the window's ends)
HALL_K = (0.78, 0.45)                                  # the hall's glass behind the lattice: under the head, at the mid rail
HALL_END = 0.18                                        # (less toward the leaves' outer stiles)
GAP_K = 0.42                                           # the hall seen through the gap, under the head (dimmer than the glass);
GAP_FOOT = (606, 621)                                  # the floor's dark from row 606 down to 621 (the cat's rows under it untouched)
GRAIN = 0.05                                           # the frosted glass's mottle (a fixed noise, 1-2 px)


def tones():
    """The household's light: the floor above's lit curtains (win_z9_window), their colours by brightness, TONES of them."""
    w = np.array(Image.open(os.path.join(ASSETS, 'win_z9_window.webp')).convert('RGBA')).astype(float)
    px = w[..., :3][w[..., 3] > 0]
    lum = px @ np.array([0.299, 0.587, 0.114])
    px = px[lum > np.percentile(lum, 20)]               # (the lit cloth and its shade, not the frame nor the railing)
    px = px[np.argsort(px @ np.array([0.299, 0.587, 0.114]), kind='stable')]
    return np.array([np.median(b, 0) for b in np.array_split(px, TONES)])


def light():
    """Each pixel's light (0..1) on the front's rows: the room's panes, the hall's glass and gap; -1 where none."""
    rel, part, kind = EH._front()
    X0, Y0 = EH.FRONT[0], EH.ROWS[0]; h, w = kind.shape
    X = np.arange(X0, X0 + w)[None, :] + np.zeros((h, 1)); Y = np.arange(Y0, Y0 + h)[:, None] + np.zeros((1, w))
    L = np.full((h, w), -1.0)
    # the room: each pane its own top to foot, the window's middle brightest
    sa, sb = EH.SASH['x']; mid = (sa + sb) / 2.0
    for ya, yb in EH.SASH['rows']:
        v = (Y - ya) / float(yb - ya)
        m = (kind == 5) & (Y >= ya) & (Y <= yb)
        k = ROOM_K[0] + (ROOM_K[1] - ROOM_K[0]) * v - ROOM_END * np.abs(X - mid) / ((sb - sa) / 2.0)
        k = np.where(Y == ya, k * 0.86, k)              # (each pane's top row in its rail's shadow)
        L[m] = k[m]
    # the hall: behind both leaves' lattice, from the head (581) to the mid rail (605); its lamp behind the gap
    g = (EH.GAP[0] + EH.GAP[1]) / 2.0; ya, yb = 581, EH.MID[0] - 1
    v = (Y - ya) / float(yb - ya)
    k = HALL_K[0] + (HALL_K[1] - HALL_K[0]) * v - HALL_END * np.abs(X - g) / 26.0
    m = kind == 3; L[m] = k[m]
    # the gap: the hall's back seen through it, then the entrance floor's dark at its foot
    m = kind == 4
    kg = np.where(Y < GAP_FOOT[0], GAP_K - 0.16 * (Y - 578) / (GAP_FOOT[0] - 578),
                  (GAP_K - 0.16) * np.clip(1 - (Y - GAP_FOOT[0]) / float(GAP_FOOT[1] - GAP_FOOT[0]), 0, 1))
    m2 = m & (Y <= GAP_FOOT[1]) & (Y >= 578) & (kg > 0.04); L[m2] = kg[m2]
    # the frosted glass's mottle: a fixed noise of 1-2 px on the glass (not the gap's open view)
    rng = np.random.default_rng(9); n = gaussian_filter(rng.standard_normal(L.shape), 0.8); n /= n.std()
    g = (kind == 5) | (kind == 3); L[g] = L[g] + GRAIN * n[g]
    return L, kind, (X0, Y0)


def comps():
    """The two comps (RGBA, their boxes): each lit pixel the tone its light reaches, clear elsewhere."""
    T = tones(); L, kind, (X0, Y0) = light()
    city = np.array(Image.open(os.path.join(ASSETS, 'layer_city_off.webp')).convert('RGB')).astype(float)
    out = {}
    for name, (x0, y0, x1, y1), kinds in ((ROOM[0], ROOM[1], (5,)), (HALL[0], HALL[1], (3, 4))):
        c = np.zeros((y1 - y0, x1 - x0, 4), np.uint8)
        for y in range(y0, y1):
            for x in range(x0, x1):
                i, j = y - Y0, x - X0
                if not (0 <= i < L.shape[0] and 0 <= j < L.shape[1]) or kind[i, j] not in kinds or L[i, j] < 0: continue
                t = int(np.clip(np.floor(L[i, j] * TONES), 0, TONES - 1))
                col = np.maximum(T[t], city[y, x])      # (never darker than the painter's pixel there)
                c[y - y0, x - x0, :3] = np.round(col).astype(np.uint8); c[y - y0, x - x0, 3] = 255
        out[name] = (c, (x0, y0, x1, y1))
    return out


def street_js(boxes):
    """Their boxes in street.js's ASSETS.comps (their versions kept), after the floor above's window."""
    path = os.path.join(ASSETS, 'street.js')
    s = open(path, encoding='utf-8').read(); s0 = s
    for name, (x0, y0, x1, y1) in boxes:
        m = re.search(r', "%s": \{"src": "assets/%s\.webp\?v=(\w+)", "x": \d+, "y": \d+, "w": \d+, "h": \d+\}' % (name, name), s)
        ent = ', "%s": {"src": "assets/%s.webp?v=%s", "x": %d, "y": %d, "w": %d, "h": %d}' % (name, name, m.group(1) if m else '1', x0, y0, x1 - x0, y1 - y0)
        if m: s = s[:m.start()] + ent + s[m.end():]
        else:
            m2 = re.search(r', "win_b_shop": \{[^}]*\}', s); s = s[:m2.end()] + ent + s[m2.end():]
    if s != s0: open(path, 'w', encoding='utf-8').write(s)


def preview(d):
    os.makedirs(d, exist_ok=True)
    city = np.array(Image.open(os.path.join(ASSETS, 'layer_city_off.webp')).convert('RGBA'))
    lan = Image.open(os.path.join(ASSETS, 'win_z9_lantern.webp')).convert('RGBA')
    box = (760, 560, 870, 646)
    base = Image.fromarray(city).crop(box); base.alpha_composite(lan, (775 - box[0], 559 - box[1]))
    lit = base.copy()
    for name, (c, (x0, y0, x1, y1)) in comps().items(): lit.alpha_composite(Image.fromarray(c), (x0 - box[0], y0 - box[1]))
    for tag, im in (('dark', base), ('lit', lit)):
        im.convert('RGB').save(os.path.join(d, 'z9ground_%s_x1.png' % tag))
        im.convert('RGB').resize((im.width * 6, im.height * 6), Image.NEAREST).save(os.path.join(d, 'z9ground_%s_x6.png' % tag))


def main():
    if len(sys.argv) > 2 and sys.argv[1] == '--preview':
        preview(sys.argv[2]); return
    boxes = []
    for name, (c, b) in comps().items():
        Image.fromarray(c).save(os.path.join(ASSETS, name + '.webp'), lossless=True, quality=100, method=6, exact=True)
        boxes.append((name, b)); print('wrote', name, int((c[..., 3] > 0).sum()), 'px')
    street_js(boxes)


if __name__ == '__main__':
    main()
