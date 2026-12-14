#!/usr/bin/env python3
"""The far town above the near roofs, redrawn whole (street.js NRF: the near roofs' overlay, extended upward).

Before: the town climbing the far hillside between the near roofs (NRF, tools/near_roofs.py) and the skyline's towers
(scene x 610-760, y ~476-566) was the painter's original, a soft field of dots: 0.57 colours a pixel, 65 % of its steps
tiny, 3.9 % of them >= 24 levels, against 27.6 % in the near roofs just below; at x3 and on a phone (2.7 device px a scene
px) a mush right above crisp roofs, two hands one above the other at rows 556-564. Now the same town, from a generated
draft of the 14 h street framed round it (tools/src/edits/fartown_in.webp, the near roofs, the railing, the far house and
the left building as context; fartown_b_prompt.txt, fartown_b_draft.webp; the first draft, fartown_prompt.txt and
fartown_draft.webp, drew a sea of like roofs and is not used): houses and small blocks of every size stepping up the hill,
a lit and a shaded tone per roof plane, the haze laid as flat tone steps thickening upward (the draft's contrast kept
less and less with height, never blurred), its windows where the draft put them; brought down like the near roofs (the
scene's pixels, the painter's light below a scale, a palette of flat tones), so the two read as one hand, the near roofs
fading in over it as they faded in over the old town. The skyline (its towers' outline, which the cloud banks above were
cut against, and their red lights) stays as painted: the town fades in under the towers' feet. A snow day: the same town
with the snow its own draft laid on its roofs (fartown_b_snow_*: asked of the snow day's render with this town bare).

Writes (no image call; the same bytes on every run), the near roofs' band built in by tools/near_roofs.py's build:
  assets/nrf_roofs.webp   the overlay (RGBA, box 606-766 x 447-640; alpha 255 where the painting changes): its top half
                          lit (the windows in their dark state, FAR lights them), its bottom half with the power out
  assets/nrf_snow.webp    the same on a snow day (the town's snow from tools/src/edits/fartown_b_snow_draft.webp)
  assets/nrf_far_{ids,on,off,aux}[_snow].webp   the far city's window maps (161 x 191 at 610, 447) with the band's and
                          the town's windows moved onto the new walls (the same ids); street.js NRF swaps them in

  python3 tools/far_town.py                      build the assets (python3 tools/near_roofs.py does the same)
  python3 tools/far_town.py --input PNG [b_snow] write tools/src/edits/fartown[_b_snow]_in.webp from a 14 h render
  python3 tools/far_town.py --ask [b|b_snow]     one draft (about 0.23 $; the balance checked first, no call under 2 $)
"""
import base64, io, json, os, sys, urllib.request, urllib.error
import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import near_roofs as NR

EDITS, ASSETS = NR.EDITS, NR.ASSETS
CROP = (600, 436, 805, 641)        # the draft's input: scene box (x0, y0, x1, y1), sent at 5 x (1025 x 1025)
K = 5


def make_input(png, variant=''):
    """tools/src/edits/fartown[_b_snow]_in.webp: the crop of a 14 h render (reduced motion, the parked bus left out)."""
    tag = '_' + variant if variant else ''
    im = Image.open(png).convert('RGB').crop(CROP)
    im.save(os.path.join(EDITS, f'fartown{tag}_in.webp'), 'WEBP', lossless=True, quality=100, method=6, exact=True)
    print(f'fartown{tag}_in.webp', im.size)


def ask(variant='', floor=2.0):
    """One draft: the input and the prompt as saved in tools/src/edits, the balance checked, the answer saved."""
    tag = '_' + variant if variant else ''
    src = os.path.join(EDITS, f'fartown{tag}_in.webp')
    if not os.path.exists(src): src = os.path.join(EDITS, 'fartown_in.webp')
    src = Image.open(src).convert('RGB')
    inp = src.resize((src.width * K, src.height * K), Image.NEAREST)
    prompt = open(os.path.join(EDITS, f'fartown{tag}_prompt.txt')).read().strip()
    if os.path.exists(os.path.join(EDITS, f'fartown{tag}_draft.webp')): sys.exit(f'fartown{tag}_draft.webp exists: no call')
    bal = NR.credits()
    if bal < floor: sys.exit(f'balance {bal:.3f} $ under the floor {floor} $: no call')
    buf = io.BytesIO(); inp.save(buf, 'PNG')
    body = {'model': NR.MODEL, 'prompt': prompt, 'aspect_ratio': '1:1', 'quality': 'high', 'n': 1, 'output_format': 'png',
            'input_references': [{'type': 'image_url', 'image_url': {'url': 'data:image/png;base64,' + base64.b64encode(buf.getvalue()).decode()}}]}
    req = urllib.request.Request('https://openrouter.ai/api/v1/images', data=json.dumps(body).encode(),
                                 headers={'Authorization': 'Bearer ' + NR.api_key(), 'Content-Type': 'application/json'})
    try:
        d = json.loads(urllib.request.urlopen(req, timeout=900).read())
    except urllib.error.HTTPError as e:
        sys.exit(f'fartown{tag}: refused, {e.code}: {e.read()[:400]!r}; balance after {NR.credits():.3f} $')
    im = Image.open(io.BytesIO(base64.b64decode(d['data'][0]['b64_json']))).convert('RGB')
    out = os.path.join(EDITS, f'fartown{tag}_draft.webp')
    im.save(out, 'WEBP', lossless=True, quality=100, method=6)
    print(f'fartown{tag}: answer {im.size}, cost {d.get("usage", {}).get("cost")} $, balance {bal:.3f} -> {NR.credits():.3f} $')


# ---- bringing the draft down (as the near roofs: tools/near_roofs.py) ----
DRAFT = 'b'                        # the draft kept: fartown_b (the town varied; fartown, the first, a sea of like roofs)
SHIFT = (0, 1)                     # its registration on its input (dy, dx), from the context round the town: correlation 0.94
TOP0, TOP1 = 486, 500              # the town fades in under the painted towers over these rows (the haze's top steps)
BOT = 572                          # under the near roofs' band from here (NRF: whole from row 566)
SIGMA = 6.0                        # the painter's light kept below this scale (px): his haze and its colour (R2, R18)
C_TOP, C_MID = 0.75, 1.0           # the draft's contrast kept at the top rows and at row 546 (and below): the
                                   # haze thickening upward in flat steps (aerial perspective), no blur
NCOL = 44                          # the town's palette: flat tones (k-means, a fixed seed)


def draft_px(path):
    """The draft at the scene's pixels over CROP (each pixel the mean of the inner part of the cell it covers), registered."""
    d = NR.load(path, 'RGB').astype(float)
    H, W = CROP[3] - CROP[1], CROP[2] - CROP[0]
    sy, sx = d.shape[0] / H, d.shape[1] / W
    out = np.zeros((H, W, 3))
    for y in range(H):
        a, b = round(y * sy), round((y + 1) * sy); a, b = (a + 1, b - 1) if b - a >= 4 else (a, b)
        for x in range(W):
            c, e = round(x * sx), round((x + 1) * sx); c, e = (c + 1, e - 1) if e - c >= 4 else (c, e)
            out[y, x] = d[a:b, c:e].reshape(-1, 3).mean(0)
    return np.roll(np.roll(out, SHIFT[0], 0), SHIFT[1], 1)


def haze_alpha(H=816, W=1456):
    """The skyline's haze (street.js fogs[0]: 420 x 190 at (675, 540), z 0.7, over this overlay) as it veils the town at
    14 h, its radial mean only (its streaks and stipple left out): the share of the town's contrast it takes."""
    y, x = np.mgrid[0:H, 0:W].astype(float)
    r = np.hypot((x - 675 + 210 + 0.5) / 420 * 256 - 128, (y - 540 + 95 + 0.5) / 190 * 256 - 128)
    t = np.clip((r - 10) / 116, 0, 1)
    a = np.where(t < 0.55, 0.5 - 0.26 * t / 0.55, 0.24 * (1 - (t - 0.55) / 0.45))
    return np.clip(a, 0, 0.5) * 0.46


def contrast(H=816):
    """The draft's contrast kept by row: C_TOP at TOP1, C_MID at 546, 1 from the near roofs' full rows (566) down."""
    y = np.arange(H, dtype=float)
    c = np.interp(y, [TOP1, 546, 566], [C_TOP, C_MID, 1.0])
    return c[:, None]


def compose():
    """The town as the painter would have painted it from the draft: his light (the layer's low frequencies over the far
    city), the draft's structure on it at the contrast the haze leaves by row (given back for the haze quad over it), in
    a palette of flat tones; under the painted towers from TOP0. Returns the new town (scene size), its weight, the
    draft at scene px and the town's mask."""
    from scipy import ndimage as nd
    city, unl, far, lights = NR.layers()
    H, W = city.shape[:2]
    keep = nd.binary_dilation(lights, iterations=1)
    full = far & (city[..., 3] == 255)
    m = full.copy(); m[:TOP0] = False; m[BOT:] = False; m[:, :NR.X_L] = False; m[:, NR.X_R:] = False; m &= ~keep
    cx0, cy0, cx1, cy1 = CROP
    dr = np.zeros((H, W, 3)); dr[cy0:cy1, cx0:cx1] = draft_px(os.path.join(EDITS, f'fartown_{DRAFT}_draft.webp'))
    fm = full & ~keep; fm[:cy0] = False; fm[cy1:] = False; fm[:, :cx0] = False; fm[:, cx1:] = False
    fm[:TOP0 - 8] = False                                            # (the towers' light is not the town's)
    low = NR.blur_m(city[..., :3], fm, SIGMA)
    det = (dr - NR.blur_m(dr, fm, SIGMA)) * contrast(H)[..., None] / (1 - haze_alpha(H, W))[..., None]
    new = NR.quantize(np.clip(low + det, 0, 255), m, k=NCOL)
    y = np.arange(H)[:, None] * np.ones((1, W))
    w = np.clip((y - TOP0) / (TOP1 - TOP0), 0, 1); w = w * w * (3 - 2 * w); w = w * m
    return new, w, dr, m, city, unl


DARK = np.array([0.9, 0.89, 0.93])  # a pane out: a little darker and cooler than its wall (in the haze, less than the near
                                    # roofs' 0.85)
BOX = (606, 447, 766, 640)          # the overlay's box (street.js NRF.box): the town and the near roofs' band


def windows(dr, new, m, w):
    """The draft's lit windows on the new walls: warmer and lighter than round them, compact (a lit eave or ridge, a line,
    is not a pane), a lit floor wider than 3 px cut into panes of 2; each: its pixels, its lit colour (the town's), its
    dark one (its wall's, a little darker)."""
    from scipy import ndimage as nd
    rb, L = dr[..., 0] - dr[..., 2], NR.lum(dr)
    rbl, Ll = rb - nd.uniform_filter(rb, 5), L - nd.uniform_filter(L, 5)
    cand = m & (w > 0.5) & (rbl > 7) & (Ll > 2.5) & (rb > 5)
    lab, n = nd.label(cand)
    wins = []
    for i, sl in enumerate(nd.find_objects(lab), 1):
        z = lab[sl] == i; h, wd = z.shape; npx = int(z.sum())
        if npx >= 3 and npx / (h * wd) < 0.5: continue                 # (a lit eave or ridge: a line, not a pane)
        if h >= 3 and wd == 1: continue                                  # (a lit corner)
        ys, xs = np.nonzero(z); ys = ys + sl[0].start; xs = xs + sl[1].start
        cuts = [np.ones(len(xs), bool)] if wd <= 3 else [(xs - xs.min()) // 2 == k for k in range((wd + 1) // 2)]
        ring = nd.binary_dilation(lab == i, iterations=2) & ~nd.binary_dilation(lab == i, iterations=1) & m & ~cand
        wall = np.median(new[ring], 0) if ring.any() else new[ys, xs].mean(0)
        for c in cuts:
            if not c.any(): continue
            px = (ys[c], xs[c])
            wins.append({'px': px, 'lit': new[px], 'dark': np.minimum(new[px], np.round(wall * DARK)), 'c': (px[1].mean(), px[0].mean())})
    return wins


SNOW_SHIFT = (0, 0)                 # the snow draft's registration on its input (dy, dx)
NSNOW = 12                          # the snow's own flat tones


def snow(new, wins, m, w):
    """A snow day: the same town (its pixels, its windows) with the snow the snow draft laid on its roofs. The snow draft
    (fartown_b_snow_draft.webp) was asked of the snow day's render with this town bare (fartown_b_snow_in.webp): where it
    turned a roof lighter and whiter, the snow lies; its tone is the draft's change, given back for the haze over it, laid
    on the town and brought to a few flat tones of its own. A pane under snow is no longer a pane. Without that draft the
    town stays bare (the near roofs' band carries its own snow)."""
    from scipy import ndimage as nd
    path = os.path.join(EDITS, f'fartown_{DRAFT}_snow_draft.webp')
    if not os.path.exists(path): return new, wins
    H, W = new.shape[:2]
    cx0, cy0, cx1, cy1 = CROP
    global SHIFT
    keep, SHIFT = SHIFT, SNOW_SHIFT
    ds = np.zeros((H, W, 3)); ds[cy0:cy1, cx0:cx1] = draft_px(path)
    SHIFT = keep
    di = np.zeros((H, W, 3)); di[cy0:cy1, cx0:cx1] = NR.load(os.path.join(EDITS, f'fartown_{DRAFT}_snow_in.webp'), 'RGB')
    diff = ds - di
    dl = NR.lum(diff)
    cool = diff[..., 2] - diff[..., 0]                                   # (snow is whiter: its blue rises at least as its red)
    sn = m & (w > 0.5) & (dl > 9) & (cool > -14)
    sn = nd.binary_opening(sn, np.ones((1, 2))) | (sn & nd.binary_opening(sn, np.ones((2, 1))))   # (no lone speck)
    out = new.copy()
    lay = np.clip(new + diff / (1 - haze_alpha(H, W))[..., None], 0, 255)
    out[sn] = NR.quantize(lay, sn, k=NSNOW, seed=1)[sn]
    kept = []
    for Wn in wins:
        z = ~sn[Wn['px']]
        if z.sum() == 0: continue
        Wn = dict(Wn, px=(Wn['px'][0][z], Wn['px'][1][z]), lit=Wn['lit'][z], dark=Wn['dark'][z]); kept.append(Wn)
    print(f'far town snow: {int(sn.sum())} px under snow, {len(wins) - len(kept)} panes under it')
    return out, kept


def ids_of(maps):
    nid = maps[0]
    v = nid[..., 0].astype(int) + 256 * nid[..., 1].astype(int); v[nid[..., 3] < 128] = 0
    return v


def build(variant='', write=True):
    """The whole overlay for one day ('' or 'snow'): the far town, the near roofs' band fading in over it (near_roofs.build
    with this town as its base), the far city's window maps with the town's windows re-placed (the same ids)."""
    from scipy import ndimage as nd
    tag = '_' + variant if variant else ''
    new, wf, dr, m, city, unl = compose()
    wins = windows(dr, new, m, wf)
    if variant: new, wins = snow(new, wins, m, wf)
    ids, on, off, aux, idv = NR.far_maps()
    fx, fy, fw, fh = NR.FAR_BOX
    H, W = city.shape[:2]
    dark = city[..., :3].copy(); sub = dark[fy:fy + fh, fx:fx + fw]; sub[idv > 0] = off[..., :3][idv > 0]
    lit_ft = new.copy()
    for Wn in wins: lit_ft[Wn['px']] = Wn['dark']
    old = np.zeros((H, W), bool); old[fy:fy + fh, fx:fx + fw] = idv > 0
    ref = m & (wf > 0.5) & ~nd.binary_dilation(old, iterations=2)
    k = np.median(unl[..., :3][ref], 0) / np.maximum(np.median(city[..., :3][ref], 0), 1)    # (the town with its power out)
    unl_ft = np.round(lit_ft * k)
    base = (dark + wf[..., None] * (lit_ft - dark), unl[..., :3] + wf[..., None] * (unl_ft - unl[..., :3]))
    B = NR.build(variant, write=False, base=base)
    wn = B['w']
    nid, non, noff, naux = [a.copy() for a in B['maps']]
    vis = (wf * (1 - wn))[fy:fy + fh, fx:fx + fw]                        # (where the town shows, over the band's fade)
    nidv = ids_of((nid,))
    d = NR.far_def()
    used_nrf = {Wn['id'] for Wn in B['wins']}
    freed = [int(i) for i in np.unique(nidv[nidv > 0]) if i not in used_nrf and vis[nidv == i].mean() >= 0.5]
    for i in freed:
        z = nidv == i; nid[z] = 0; non[z] = 0; noff[z] = 0
    pool = sorted(set(freed) | (set(B['freed']) - used_nrf))
    wins = [Wn for Wn in wins if vis[Wn['px'][0] - fy, Wn['px'][1] - fx].mean() > 0.5]
    # each new pane an id: the nearest freed one, most of them (a fixed draw) one painted lit, as the draft drew them
    pos = {}
    for i in pool:
        z = idv == i
        if z.any(): ys, xs = np.nonzero(z); pos[i] = (xs.mean() + fx, ys.mean() + fy)
        else: pos[i] = (fx + fw / 2, fy + fh / 2)
    left = [(i, pos[i][0], pos[i][1], d[i - 1] == '1') for i in pool]; used = []
    for n, Wn in enumerate(sorted(wins, key=lambda Wn: (Wn['c'][1], Wn['c'][0]))):
        want = ((n * 0.6180339887) % 1.0) < 0.75
        cand = [p for p in left if p[3] == want] or left or used
        j = min(range(len(cand)), key=lambda j: abs(cand[j][1] - Wn['c'][0]) + 1.6 * abs(cand[j][2] - Wn['c'][1]))
        p = cand[j]; Wn['id'] = p[0]
        if p in left: left.remove(p); used.append(p)
    for Wn in wins:
        ys, xs = Wn['px'][0] - fy, Wn['px'][1] - fx
        nid[ys, xs] = [Wn['id'] & 255, Wn['id'] >> 8, 255, 255]
        non[ys, xs, :3] = Wn['lit']; non[ys, xs, 3] = 255
        noff[ys, xs, :3] = Wn['dark']; noff[ys, xs, 3] = 255
        naux[ys, xs] = 0
    town = (vis > 0.5) & m[fy:fy + fh, fx:fx + fw]
    naux[town & (naux[..., 1] == 0)] = 0                                 # (the old town's lights' shimmer off)
    x0, y0, x1, y1 = BOX
    a = ((wf + wn)[y0:y1, x0:x1] > 0) * 255.0
    sheet = np.concatenate([np.dstack([B['lit'][y0:y1, x0:x1], a]), np.dstack([B['unl'][y0:y1, x0:x1], a])], 0)
    lit_px = sum(len(Wn['px'][0]) for Wn in wins)
    print(f'far town{tag}: {int((wf > 0).sum())} px ({int((wf > 0.5).sum())} full), {len(wins)} panes ({lit_px} px) on '
          f'{len(set(Wn["id"] for Wn in wins))} ids of the {len(pool)} free; power cut x {np.round(k, 3)}')
    if write:
        NR.save(sheet, os.path.join(ASSETS, 'nrf_snow.webp' if variant else 'nrf_roofs.webp'))
        for nm, arr in (('ids', nid), ('on', non), ('off', noff), ('aux', naux)):
            NR.save(arr, os.path.join(ASSETS, f'nrf_far_{nm}{tag}.webp'))
    return dict(lit=B['lit'], unl=B['unl'], w=np.maximum(wf, wn), wf=wf, wn=wn, wins=wins, city=city, unl_old=unl,
                maps=(nid, non, noff, naux), new=new, sheet=sheet)


def main():
    build()
    build('snow')


if __name__ == '__main__':
    a = sys.argv[1:]
    if a and a[0] == '--input': make_input(a[1], a[2] if len(a) > 2 else ''); sys.exit()
    if a and a[0] == '--ask': ask(a[1] if len(a) > 1 else ''); sys.exit()
    main()
