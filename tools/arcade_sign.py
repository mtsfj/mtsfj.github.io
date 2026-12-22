#!/usr/bin/env python3
"""The game centre's sign on the arcade's front, between its tiled eave and its lit doorway (the owner: "j'aurais fait un
petit logo / devanture arcade animé"; then, of the lacquered board with GAME in neon that came of it: "un truc plus cool
réaliste genre une bannière détaillée").

    (a module: tools/redraw_zones.py's zone 'arcsign', the last over its box, calls draw() on the street as the zones
    before it leave it: the box as it is unlit, in the layers; and it writes the sign's light, assets/arcade_sign.webp and
    assets/arcade_sign_glow.webp, which assets/street.js lays on it: the same bytes each time)
    python3 tools/arcade_sign.py --zone            the zone alone where redraw_zones.py cannot run whole (zone())
    python3 tools/arcade_sign.py --glow            its glow alone (assets/arcade_sign_glow.webp: no layer, no atlas written)
    python3 tools/arcade_sign.py --ask NAME SRC    a drawing asked again (tools/src/arcade_sign/NAME_prompt.txt with SRC)
    python3 tools/arcade_sign.py --before          once: the zone's before crops (tools/src/edits/arcsign_before_*.webp)

What was there: the arcade's fascia, a flat navy band (12, 24, 44) under the eave's soffit (its top on the ray 0.343, the
roller shutter's box under it on 0.266: 2.55 to 2.88 m up), from the corner's downpipe to the frame's edge.

The sign itself is drawn by the image model (the owner's rule R28: a detailed thing generated, then pixelated into the
scene), face on, on a flat green, in tools/src/arcade_sign/ (each with its prompt): lit2a_model.webp (asked on
layout2.png: the long fascia signboard of a small Japanese game centre at night, switched on, as such signs are: an
internally lit acrylic light box in a brushed aluminium frame, a marquee of warm bulbs all round in its channel, its
printed face a deep violet, a crane game's claw holding a capsule on a pink panel, GAME in yellow block letters with an
orange-red depth, ゲームセンター in white on a cyan band with three pictograms: a joystick, a coin, a gift) and
unlit2a_model.webp (the same, its power off: the print dim in a dim street, the bulbs grey glass); the two share the box's
rectangle to a pixel (x 33..1376, y 125..674: keyed off the green). Design B, lit2b_model.webp (GAME as pink channel
letters on a dark steel panel, the invader, ゲームセンター in cyan neon), was asked beside it and not chosen; the first
board's drawings (lit, unlit, pose2: the dark lacquer, the invader, GAME in pink tubes) are kept.

Here it is put in the street's perspective (VP (700, 615), the eye 1.41 m up, f 959.5 px): a box 6 cm proud of the
fascia (4.30 m from the street's axis), as long as the fascia allows (1.07 m, from the camera to the frame's edge) and as
tall as it allows (30 cm, from 2.57 m up: the shutter's box under it, the soffit over it); each screen pixel's ray
followed onto it and the drawing averaged over that pixel's footprint (so it shortens toward the vanishing point as the
wall does, 9 to 13 drawing pixels a scene pixel across, 10 to 12 up: the drawing, taller for its length than the face
(2.4 to 1 against 3.6), is set on it whole, and the foreshortening brings it back near its own proportions on the
screen, 2.5 to 1). The marquee's
channel is one tone (its grime and the bulbs' halos read as gravel); the bulbs (56) found in the drawing and counted round
the box. In the layers: the unlit drawing brought to the street's night (x 0.42, a little blue), quantised to twelve
colours of its own; its underside and its end toward us (simple geometry) in the aluminium's tones in shade. Its light,
additive: the lit drawing (its bulbs out) over each footprint, quantised with the bulbs to eighteen colours, less the
layer: the atlas assets/arcade_sign.webp (the box's zone; rows: the face backlit, the same with the claw's panel faltering
(a quarter of its light: its tube), then the bulbs in the three steps of their chase, every third one bright and the
others at a third); and its glow, assets/arcade_sign_glow.webp: that light (the face's at 0.6, the bulbs' at 0.45) on the
wall round it, the eave's underside and its gutter, the shutter's box (a wide soft pool, no halo hugging the box), a
little on the box itself, never past the eave's tiles nor on the doorway's room.
Its band's ゲームセンター is re-inked by hand on the three pictures before they are written (tools/arcade_kana.py: the atlas's
face rows and the layers there; the glow as the drawing's face gives it).
"""
import os
import sys
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, label, binary_dilation

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EDITS = os.path.join(ROOT, 'tools', 'src', 'edits')
SRC = os.path.join(ROOT, 'tools', 'src', 'arcade_sign')
ASSETS = os.path.join(ROOT, 'assets')
VP = (700.0, 615.0)
F, EYE = 959.5, 1.41
XF, XB = 4.30, 4.24                            # the fascia's wall, the box's face (m from the street's axis: 6 cm proud)
XS = (1326, 1450)                              # its face's far and near ends (screen columns: the camera, the frame's edge)
ZF, ZN = F * XB / (XS[0] - VP[0]), F * XB / (XS[1] - VP[0])   # their depths (6.50, 5.42 m)
L = ZF - ZN                                    # its length along the street (1.07 m)
SOFFIT, SHBOX = 0.343, 0.266                   # the fascia's top (the soffit) and the shutter's box under it (rays on XF)
Y0, Y1 = 2.57, 2.872                           # its bottom and top (m up): the fascia's height (2.55..2.88 m) less ~1.5 cm
H = Y1 - Y0                                    # (0.30 m)
DRAW = ('lit2a', 'unlit2a')                    # the drawings (tools/src/arcade_sign/<name>_model.webp)
RECT = (33, 125, 1377, 675)                    # the box in them (x0, y0, x1, y1: keyed off their green)
PANEL = (130, 208, 395, 600)                   # the claw's panel in them (its own tube: it falters now and then)
CHANNEL = (27, 66)                             # the marquee's channel in them: this far in from the box's edge (px)
BOX = (1320, 356, 1456, 446)                   # the zone (redraw_zones.py 'arcsign')
GBOX = (1276, 326, 1456, 510)                  # the glow's box (down to where its own falloff ends on the wall left of the door,
                                               # y ~495; cut at 470 it stopped on a straight line, the blur's mirrored edge
                                               # piling light just above it)
VT = 0.411                                     # the eave tiles' top (tools/arcade_eave.py): no light above it
DOOR = lambda x: 456.0 - 24.0 * (x - 1356.0) / 100.0   # the doorway's top (street.js ARC: the room below it)
LUMA = np.array([0.299, 0.587, 0.114])
COVER = 0.28                                   # a scene pixel holds a bulb when the bulb covers this much of its footprint
K_OFF, K_LIT = 12, 18                          # the colours of the unlit face (the layers) and of its light (the atlas)
NIGHT = (0.42, (10.0, 11.0, 20.0))             # the unlit drawing into the street's night: x 0.42, + this
FALTER = 0.25                                  # the claw's panel while its tube falters (of its light)
GLOW = 0.60                                    # the face's light in the glow (the bulbs' at 0.45: as their mean)
EDGE = dict(under=(14, 14, 22), end=(24, 24, 34))   # (its underside, its end toward us: the box's aluminium in shade)


def rays(xs, ys):
    """Each pixel's ray from the eye (dz = 1: t is the depth)."""
    return (xs + 0.5 - VP[0]) / F, (VP[1] - (ys + 0.5)) / F


def board(box):
    """Over box: what of the board each pixel shows ('' none, 'face', 'under', 'end'), and on its face (u along it from its
    far end, v up from its bottom, m), and the face's pixels per metre across and up there."""
    x0, y0, x1, y1 = box
    ys, xs = np.mgrid[y0:y1, x0:x1].astype(float)
    dx, dy = rays(xs, ys)
    Z = XB / dx; Y = EYE + dy * Z                             # (on the face's plane)
    u, v = ZF - Z, Y - Y0
    face = (u >= 0) & (u <= L) & (v >= 0) & (v <= H)
    tu = (Y0 - EYE) / dy; Xu = dx * tu                       # (on the underside's plane)
    under = ~face & (Xu >= XB) & (Xu <= XF) & (tu >= ZN) & (tu <= ZF)
    Xe, Ye = dx * ZN, EYE + dy * ZN                           # (on the near end's plane)
    end = ~face & ~under & (Xe >= XB) & (Xe <= XF) & (Ye >= Y0) & (Ye <= Y1)
    what = np.where(face, 'face', np.where(under, 'under', np.where(end, 'end', '')))
    return what, u, v, F * XB / Z ** 2, F / Z


def model(name):
    return np.asarray(Image.open(os.path.join(SRC, f'{name}_model.webp')).convert('RGB')).astype(float)


def kmeans(X, k, it=20):
    """k colours for the rows of X (deterministic: started on the luma's quantiles)."""
    lum = X @ [0.299, 0.587, 0.114]
    C = np.array([X[np.argsort(lum, kind='stable')[int((i + 0.5) / k * (len(X) - 1))]] for i in range(k)])
    for _ in range(it):
        a = np.argmin(((X[:, None] - C[None]) ** 2).sum(-1), 1)
        C = np.array([X[a == j].mean(0) if (a == j).any() else C[j] for j in range(k)])
    return C


def quantise(img, mask, k):
    """img's pixels in mask to k colours of their own."""
    if mask.sum() < k: return img
    C = kmeans(img[mask], k); out = img.copy()
    out[mask] = C[np.argmin(((img[mask][:, None] - C[None]) ** 2).sum(-1), 1)]
    return out


class Footprint:
    """Means of a drawing over each scene pixel's footprint on the board (a summed-area table)."""
    def __init__(self, what, u, v, sx, sy):
        bw, bh = RECT[2] - RECT[0], RECT[3] - RECT[1]
        hu, hv = 0.5 / sx, 0.5 / sy
        f = lambda a, lo, hi: np.clip(np.round(a), lo, hi).astype(int)
        self.x0 = f(RECT[0] + (u - hu) / L * bw, RECT[0], RECT[2] - 1)
        self.x1 = np.maximum(f(RECT[0] + (u + hu) / L * bw, RECT[0], RECT[2]), self.x0 + 1)
        self.y0 = f(RECT[3] - (v + hv) / H * bh, RECT[1], RECT[3] - 1)
        self.y1 = np.maximum(f(RECT[3] - (v - hv) / H * bh, RECT[1], RECT[3]), self.y0 + 1)
        self.face = what == 'face'

    def mean(self, a):
        """a: (h, w) or (h, w, c), the drawing's size: its mean over each face pixel's footprint (0 elsewhere)."""
        S = np.pad(np.cumsum(np.cumsum(a, 0), 1), [(1, 0), (1, 0)] + [(0, 0)] * (a.ndim - 2))
        x0, x1, y0, y1 = self.x0, self.x1, self.y0, self.y1
        s = S[y1, x1] - S[y0, x1] - S[y1, x0] + S[y0, x0]
        n = ((x1 - x0) * (y1 - y0)).astype(float)
        out = s / (n[..., None] if a.ndim == 3 else n)
        out[~self.face] = 0
        return out


def bulbs(lit, unlit):
    """The marquee's bulbs in the drawing (bright warm discs, lit and grey unlit, in the dark channel inside the frame),
    counted round the board as it reads: each pixel's step in the chase (0, 1, 2; -1 none), a bulb with its rim."""
    yy, xx = np.mgrid[0:lit.shape[0], 0:lit.shape[1]]
    d = np.minimum.reduce([xx - RECT[0], RECT[2] - xx, yy - RECT[1], RECT[3] - yy])
    m = (lit @ LUMA > 190) & ((lit - unlit) @ LUMA > 50) & (d >= 25) & (d < 85) & (lit[..., 0] >= lit[..., 2])
    lab, n = label(m)
    cx, cy, bw, bh = (RECT[0] + RECT[2]) / 2, (RECT[1] + RECT[3]) / 2, RECT[2] - RECT[0], RECT[3] - RECT[1]
    ang, ids = [], []
    for i in range(1, n + 1):
        ys, xs = np.nonzero(lab == i)
        if len(ys) < 120 or not (12 <= np.ptp(xs) <= 32 and 12 <= np.ptp(ys) <= 32): continue   # (a disc, not a rim)
        ids.append(i); ang.append(np.arctan2((ys.mean() - cy) / bh, (xs.mean() - cx) / bw))
    assert len(ids) == 56, len(ids)                                   # (22 along the top and the bottom, 6 up each end)
    grown, _ = label(binary_dilation(lab > 0, iterations=4))           # (each bulb with its rim)
    step = np.full(lab.shape, -1)
    for rank, j in enumerate(np.argsort(ang, kind='stable')):
        i = ids[j]; g = np.unique(grown[lab == i]); step[np.isin(grown, g[g > 0])] = rank % 3
    return step


def channel(a, isb):
    """The marquee's channel round the face, but its bulbs, in one tone (its median): the drawing's grime and the bulbs'
    halos on it, averaged over the footprints, read as gravel at this size."""
    yy, xx = np.mgrid[0:a.shape[0], 0:a.shape[1]]
    d = np.minimum.reduce([xx - RECT[0], RECT[2] - xx, yy - RECT[1], RECT[3] - yy])
    m = (d >= CHANNEL[0]) & (d < CHANNEL[1]) & ~binary_dilation(isb, iterations=2)
    out = a.copy(); out[m] = np.median(a[m], 0)
    return out


def design(box):
    """The sign over box from the drawings: what each pixel shows, the unlit face, its lit look (the face backlit, the
    bulbs off in it), the claw's panel's share of each pixel, the bulbs (their lit colour, where they are, their steps)."""
    what, u, v, sx, sy = board(box)
    FP = Footprint(what, u, v, sx, sy)
    lit, unlit = model(DRAW[0]), model(DRAW[1])
    step = bulbs(lit, unlit); isb = step >= 0
    lit, unlit = channel(lit, isb), channel(unlit, isb)
    face = FP.face
    off = quantise(FP.mean(unlit) * NIGHT[0] + np.array(NIGHT[1]), face, K_OFF)
    look = FP.mean(np.where(isb[..., None], unlit, lit))              # (lit, its bulbs out: they are the chase's)
    covb = FP.mean(isb.astype(float)); bon = (covb >= COVER) & face
    bcol = FP.mean(lit * isb[..., None]) / np.maximum(covb, 1e-6)[..., None]
    ph = FP.mean(np.stack([(step == k).astype(float) for k in range(3)], -1)).argmax(-1)
    yy, xx = np.mgrid[0:lit.shape[0], 0:lit.shape[1]]
    pan = FP.mean(((xx >= PANEL[0]) & (xx < PANEL[2]) & (yy >= PANEL[1]) & (yy < PANEL[3])).astype(float)) > 0.5
    lm = face & ~bon
    allL = np.concatenate([look, bcol], 0); m2 = np.concatenate([lm, bon], 0)
    q = quantise(allL, m2, K_LIT); hh = off.shape[0]
    return dict(what=what, off=off, look=np.where(lm[..., None], despeckle(np.where(lm[..., None], q[:hh], 0)), 0),
                bulb=np.where(bon[..., None], q[hh:], 0), step=ph, panel=pan & face)


def despeckle(a):
    """A lit pixel unlike all its lit neighbours (four), three of which agree, takes theirs (the core's stipple inside a
    tube's stroke, from the footprints' mixes)."""
    out = a.copy(); h, w = a.shape[:2]; lit = a.max(-1) > 0
    for y in range(1, h - 1):
        for x in range(1, w - 1):
            if not lit[y, x]: continue
            nb = [tuple(a[y + dy, x + dx]) for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)) if lit[y + dy, x + dx]]
            me = tuple(a[y, x])
            if len(nb) >= 3 and me not in nb:
                c = max(set(nb), key=nb.count)
                if nb.count(c) >= 3: out[y, x] = c
    return out


def off_picture(D, base):
    """The board unlit over base (RGB floats): its face the drawing's, its underside and its thickness."""
    out = base.copy(); w = D['what']
    out[w == 'face'] = D['off'][w == 'face']
    for k in ('under', 'end'): out[w == k] = EDGE[k]
    return out


def lights(D, off):
    """The sign's light (additive: each lit pixel's colour less the layer's there): the face backlit, the same with the
    claw's panel faltering, the bulbs in each step of their chase (the step's bulbs bright, the others at a third)."""
    face = np.maximum(D['look'] - off, 0) * (D['look'].max(-1, keepdims=True) > 0)
    rows = [face, np.where(D['panel'][..., None], FALTER * face, face)]
    on = D['bulb'].max(-1) > 0
    for k in range(3):
        b = D['bulb'] * np.where(D['step'] == k, 1.0, 0.33)[..., None]
        rows.append(np.where(on[..., None], np.maximum(b - off, 0), 0))
    return rows


def glow(D, off):
    """The sign's light on what is round it (the wall, the eave's underside, its gutter, the shutter's box, a little on
    the box): its face's light and its bulbs (at their mean) spread wide and soft; nothing above the eave's tiles, nothing
    on the doorway's room."""
    gx0, gy0, gx1, gy1 = GBOX; bx0, by0, bx1, by1 = BOX
    src = np.zeros((gy1 - gy0, gx1 - gx0, 3))
    src[by0 - gy0:by1 - gy0, bx0 - gx0:bx1 - gx0] = GLOW * lights(D, off)[0] + 0.45 * D['bulb']
    g = np.stack([0.5 * gaussian_filter(src[..., c], 8.0) + 2.4 * gaussian_filter(src[..., c], 22.0) for c in range(3)], -1)
    ys, xs = np.mgrid[gy0:gy1, gx0:gx1].astype(float)
    ok = (ys > VP[1] - VT * (xs + 0.5 - VP[0]) + 2) & ~((xs >= 1356) & (ys >= DOOR(xs)))
    k = ok.astype(float)
    k[by0 - gy0:by1 - gy0, bx0 - gx0:bx1 - gx0][D['what'] != ''] *= 0.12   # (the box lights itself: a little of it)
    return np.clip(g * k[..., None], 0, 255)


def rgba(a):
    """An additive picture: alpha 255 wherever it adds anything."""
    q = np.clip(np.round(a), 0, 255).astype(np.uint8)
    return np.dstack([q, ((q.max(-1) > 0) * 255).astype(np.uint8)])


def textures(D, off, rows=None):
    """assets/arcade_sign.webp (the board's box, five rows: rows, else lights()) and assets/arcade_sign_glow.webp (the glow's
    box: from the drawing's face as lights() gives it)."""
    rows = [rgba(a) for a in (rows if rows is not None else lights(D, off))]
    Image.fromarray(np.concatenate(rows, 0), 'RGBA').save(os.path.join(ASSETS, 'arcade_sign.webp'), 'WEBP', lossless=True,
                                                           quality=100, method=6, exact=True)
    Image.fromarray(rgba(glow(D, off)), 'RGBA').save(os.path.join(ASSETS, 'arcade_sign_glow.webp'), 'WEBP', lossless=True,
                                                quality=100, method=6, exact=True)


def draw(city, unlit, box):
    """The zone's tool: the board unlit, in place, on the street and its power cut (RGBA floats, whole), the latter times
    the painter's darkening there; writes the sign's light. Returns the mask of what changed."""
    x0, y0, x1, y1 = box
    O, U = city[y0:y1, x0:x1, :3], unlit[y0:y1, x0:x1, :3]
    D = design(box)
    new = off_picture(D, O)
    mask = np.abs(new - O).max(-1) > 0
    dark = np.stack([(gaussian_filter(U[..., c], 4.0) + 1.0) / (gaussian_filter(O[..., c], 4.0) + 1.0) for c in range(3)], -1)
    unew = np.clip(new * np.clip(dark, 0, 1.5), 0, 255)
    rows = lights(D, new)                      # (its ゲームセンター re-inked by hand: tools/arcade_kana.py, on the face lit,
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # unlit and in the power cut; its light the new lit less
    import arcade_kana as K                    # the new unlit there, in the face's two rows; the glow as the drawing gives it)
    kn, kch = K.reink(box, dict(lit=np.clip(new + rows[0], 0, 255), off=new, unlit=unew))
    assert not (D['panel'] & kch).any() and not any((r[kch] > 0).any() for r in rows[2:])
    rows[0] = np.where(kch[..., None], np.maximum(kn['lit'] - kn['off'], 0), rows[0]); rows[1] = np.where(kch[..., None], rows[0], rows[1])
    textures(D, new, rows)
    new = np.where(kch[..., None], kn['off'], new); unew = np.where(kch[..., None], kn['unlit'], unew); mask |= kch
    city[y0:y1, x0:x1, :3][mask] = new[mask]; unlit[y0:y1, x0:x1, :3][mask] = unew[mask]
    return mask


def _load(p):
    return np.asarray(Image.open(p).convert('RGBA')).astype(float)


def before():
    """The zone's before crops: the layers in its box as tools/redraw_zones.py's first pass leaves them without this zone
    (each zone's before crop laid back, in its order, on the layers as they are)."""
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import redraw_zones as RZ
    outs = [os.path.join(EDITS, f'arcsign_before_{t}.webp') for t in ('city', 'unlit')]
    if any(os.path.exists(p) for p in outs): sys.exit('arcade_sign: the before crops exist already (made once)')
    city, unlit = _load(os.path.join(ASSETS, 'layer_city_off.webp')), _load(os.path.join(ASSETS, 'street_unlit.webp'))
    for nm, cfg in RZ.ZONES.items():
        if nm == 'arcsign': continue
        a, b, c, d = cfg['box']
        city[b:d, a:c] = _load(os.path.join(EDITS, f'{nm}_before_city.webp'))
        unlit[b:d, a:c] = _load(os.path.join(EDITS, f'{nm}_before_unlit.webp'))
    x0, y0, x1, y1 = BOX
    for a, p in zip((city, unlit), outs):
        Image.fromarray(np.clip(np.round(a[y0:y1, x0:x1]), 0, 255).astype(np.uint8), 'RGBA').save(
            p, 'WEBP', lossless=True, quality=100, method=6, exact=True)
    print('arcade_sign: before crops written', BOX)


def zone():
    """The zone alone, where tools/redraw_zones.py cannot run whole (a shallow clone: some of its zones read old commits):
    its input, the street as the zones before it leave it, is the layers as they are but on the board's place, which those
    zones do not reach (there the painter's own pixels: its before crops); draw() on it; the finished layers written, and
    every patch over its box (tools/src/retouches/: this zone's whole, its neighbours' where their boxes overlap it) cut
    from them as redraw_zones.py cuts its patches, so tools/bake_retouches.py lays what is there."""
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import redraw_zones as RZ
    paths = dict(city=os.path.join(ASSETS, 'layer_city_off.webp'), unlit=os.path.join(ASSETS, 'street_unlit.webp'))
    lay = {t: _load(p) for t, p in paths.items()}
    x0, y0, x1, y1 = BOX
    w = board(BOX)[0] != ''
    for t in lay:
        lay[t][y0:y1, x0:x1][w] = _load(os.path.join(EDITS, f'arcsign_before_{t}.webp'))[w]
    draw(lay['city'], lay['unlit'], BOX)
    for t, p in paths.items():
        q = np.clip(np.round(lay[t]), 0, 255).astype(np.uint8)
        Image.fromarray(q, 'RGBA').save(p, 'WEBP', lossless=True, quality=100, method=6, exact=True)
        for nm, cfg in RZ.ZONES.items():
            a, b, c, d = cfg['box']
            ix0, iy0, ix1, iy1 = max(a, x0), max(b, y0), min(c, x1), min(d, y1)
            if ix0 >= ix1 or iy0 >= iy1: continue
            pp = os.path.join(RZ.OUT, f'{nm}_{t}.webp')
            P = np.array(Image.open(pp).convert('RGBA'))
            new = P.copy(); new[iy0 - b:iy1 - b, ix0 - a:ix1 - a] = q[iy0:iy1, ix0:ix1]
            if (new != P).any():
                Image.fromarray(new, 'RGBA').save(pp, 'WEBP', lossless=True, quality=100, method=6, exact=True)
                print(f'{nm}_{t}.webp:', int((new != P).any(-1).sum()), 'pixels of its patch from the finished layer')
    print('arcade_sign: the zone redrawn,', int(w.sum()), 'pixels of board; its light and glow written')


def glow_only():
    """assets/arcade_sign_glow.webp alone, as textures() writes it (the glow reads only the drawings: the board's face light
    is its look less its unlit face, both from design()); the layers and the atlas untouched."""
    D = design(BOX)
    off = off_picture(D, np.zeros((BOX[3] - BOX[1], BOX[2] - BOX[0], 3)))
    Image.fromarray(rgba(glow(D, off)), 'RGBA').save(os.path.join(ASSETS, 'arcade_sign_glow.webp'), 'WEBP', lossless=True,
                                                quality=100, method=6, exact=True)
    print('arcade_sign: its glow written', GBOX)


def ask(name, src):
    """A drawing asked of the image model as tools/redraw_zones.py's call() asks (its model, the key from the environment's
    vault or OPENROUTER_API_KEY): tools/src/arcade_sign/<name>_prompt.txt with the picture <src> (a layout, or the drawing
    an edit starts from); saved as <name>_model.webp."""
    import base64, io, json, urllib.request
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import redraw_zones as RZ
    buf = io.BytesIO(); Image.open(os.path.join(SRC, src)).convert('RGB').save(buf, 'PNG')
    body = {"model": RZ.MODEL, "modalities": ["image", "text"], "usage": {"include": True}, "messages": [{"role": "user", "content": [
        {"type": "text", "text": open(os.path.join(SRC, f'{name}_prompt.txt')).read().strip()},
        {"type": "image_url", "image_url": {"url": "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()}}]}]}
    key = os.environ.get('OPENROUTER_API_KEY', 'proxy-injected')
    req = urllib.request.Request('https://openrouter.ai/api/v1/chat/completions', data=json.dumps(body).encode(),
                                 headers={'Authorization': 'Bearer ' + key, 'Content-Type': 'application/json'})
    d = json.loads(urllib.request.urlopen(req, timeout=600).read())
    url = d['choices'][0]['message']['images'][0]['image_url']['url']
    Image.open(io.BytesIO(base64.b64decode(url.split(',', 1)[1]))).convert('RGB').save(
        os.path.join(SRC, f'{name}_model.webp'), 'WEBP', lossless=True, quality=100, method=6)
    print(name, 'drawing saved; cost', d.get('usage', {}).get('cost'), '$')


if __name__ == '__main__':
    if '--before' in sys.argv: before()
    elif '--zone' in sys.argv: zone()
    elif '--glow' in sys.argv: glow_only()
    elif '--ask' in sys.argv: ask(*sys.argv[sys.argv.index('--ask') + 1:][:2])
    else: print(__doc__)
