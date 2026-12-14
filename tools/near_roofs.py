#!/usr/bin/env python3
"""The far city's nearest roofs, just past the belvedere's railing at the street's end (street.js NRF).

Before: the band of the far city just behind and above the railing (scene x 612-748, y 575-638, the vanishing point at
(700, 615)) was a purple smear with a few orange blocks, where the eye ends, all of it in the phone's frame; the
nearest part of a town a few hundred metres off should keep more form than its skyline (aerial perspective), the
painting had the opposite. Now: low roofs stepping down the far hillside into the valley, from a generated draft of the
street at 14 h in the painter's hand (tools/src/edits/nrf_in.webp, nrf_prompt.txt, nrf_draft.webp), brought down to the
scene's pixels and laid on the painter's own light (his low frequencies kept: the haze and its colour; the draft's
structure only), its contrast fading upward into the town as painted; the far city's living windows re-placed on the
new walls (the same ids, so their hours, floors and houses live as before); nothing on the railing, the far house or the
red sign and the lanterns (they keep their flicker).

Writes (no image call; the same bytes on every run):
  assets/nrf_roofs.webp   the roofs (RGBA, the box only; alpha 255 where the painting changes): its top half lit (the
                          windows in their dark state, FAR lights them), its bottom half the same with the power out
  assets/nrf_snow.webp    the same roofs on a snow day (if tools/src/edits/nrf_snow_draft.webp exists), the same halves
  assets/nrf_far_ids.webp, nrf_far_on.webp, nrf_far_off.webp, nrf_far_aux.webp
                          the far city's window maps (far_ids / far_on / far_off / far_aux, 161 x 191 at (610, 447)) with
                          the box's windows moved onto the new roofs; street.js NRF swaps them in

  python3 tools/near_roofs.py                 build the assets from the saved draft(s); with the far town's draft
                                              (tools/src/edits/fartown_b_draft.webp) tools/far_town.py builds them: the
                                              overlay then holds the town above the band too (box 606-766 x 447-640)
  python3 tools/near_roofs.py --preview DIR   also write before/after crops (x1, x4) into DIR
  python3 tools/near_roofs.py --input PNG     write tools/src/edits/nrf_in.webp from a 14 h render (the street.js still)
  python3 tools/near_roofs.py --ask [snow]    one draft (about 0.2 $; the balance checked first, no call under 2 $)
"""
import base64, io, json, os, sys, urllib.request, urllib.error
import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EDITS = os.path.join(ROOT, 'tools', 'src', 'edits')
ASSETS = os.path.join(ROOT, 'assets')
MODEL = 'openai/gpt-5.4-image-2'
CROP = (598, 478, 854, 649)        # the draft's input: scene box (x0, y0, x1, y1), sent at 1536 x 1024
SEND = (1536, 1024)
BOX = (606, 544, 766, 640)         # the overlay's box (x0, y0, x1, y1): the band and a margin
FAR_BOX = (610, 447, 161, 191)     # far_*.webp's box (street.js FAR.box)


def load(p, mode='RGBA'):
    return np.array(Image.open(p).convert(mode))


def save(a, p):
    Image.fromarray(np.clip(np.round(a), 0, 255).astype(np.uint8)).save(p, 'WEBP', lossless=True, quality=100, method=6, exact=True)


def credits():
    req = urllib.request.Request('https://openrouter.ai/api/v1/credits', headers={'Authorization': 'Bearer ' + api_key()})
    d = json.loads(urllib.request.urlopen(req, timeout=60).read())['data']
    return d['total_credits'] - d['total_usage']


def api_key():
    k = os.environ.get('OPENROUTER_API_KEY')
    if k: return k
    p = os.path.expanduser('~/.config/openrouter/key')
    return open(p).read().strip() if os.path.exists(p) else 'proxy-injected'


def make_input(png):
    """tools/src/edits/nrf_in.webp: the crop of a 14 h render (reduced motion, no snow) the draft is asked of."""
    im = Image.open(png).convert('RGB').crop(CROP)
    im.save(os.path.join(EDITS, 'nrf_in.webp'), 'WEBP', lossless=True, quality=100, method=6, exact=True)
    print('nrf_in.webp', im.size)


def ask(name='', floor=2.0, budget_left=None):
    """One draft: the input and the prompt as saved in tools/src/edits, the balance checked, the answer saved."""
    tag = '_' + name if name else ''
    src = os.path.join(EDITS, f'nrf{tag}_in.webp')
    if not os.path.exists(src): src = os.path.join(EDITS, 'nrf_in.webp')
    inp = Image.open(src).convert('RGB').resize(SEND, Image.NEAREST)
    prompt = open(os.path.join(EDITS, f'nrf{tag}_prompt.txt')).read().strip()
    bal = credits()
    if bal < floor: sys.exit(f'balance {bal:.3f} $ under the floor {floor} $: no call')
    buf = io.BytesIO(); inp.save(buf, 'PNG')
    body = {'model': MODEL, 'prompt': prompt, 'aspect_ratio': '3:2', 'quality': 'high', 'n': 1, 'output_format': 'png',
            'input_references': [{'type': 'image_url', 'image_url': {'url': 'data:image/png;base64,' + base64.b64encode(buf.getvalue()).decode()}}]}
    req = urllib.request.Request('https://openrouter.ai/api/v1/images', data=json.dumps(body).encode(),
                                 headers={'Authorization': 'Bearer ' + api_key(), 'Content-Type': 'application/json'})
    try:
        d = json.loads(urllib.request.urlopen(req, timeout=900).read())
    except urllib.error.HTTPError as e:
        sys.exit(f'nrf{tag}: refused, {e.code}: {e.read()[:400]!r}; balance after {credits():.3f} $')
    im = Image.open(io.BytesIO(base64.b64decode(d['data'][0]['b64_json']))).convert('RGB')
    im.save(os.path.join(EDITS, f'nrf{tag}_draft.webp'), 'WEBP', lossless=True, quality=100, method=6)
    print(f'nrf{tag}: answer {im.size}, cost {d.get("usage", {}).get("cost")} $, balance {bal:.3f} -> {credits():.3f} $')


# ---- bringing the draft down ----
TOP, FADE, BOT = 546, 20, 638      # the band the draft changed (rows TOP..BOT-1), its structure fading in over FADE rows
X_L, X_R = 609, 762                # the far city's opening between the left building and the far house
SIGMA = 5.0                        # the painter's light is kept below this scale (px): the haze and its colour (R2, R18)
FOG = 0.95                         # the skyline's haze quad (street.js fogs[0]) takes 5 % of the contrast at 14 h: given back


def draft_px(path):
    """The draft at the scene's pixels over CROP: each pixel the mean of the inner part of the cell it covers (its 1 px
    rim left out: the draft's own edges between its pixel blocks), so its edges stay crisp."""
    d = load(path, 'RGB').astype(float)
    H, W = CROP[3] - CROP[1], CROP[2] - CROP[0]
    sy, sx = d.shape[0] / H, d.shape[1] / W
    out = np.zeros((H, W, 3))
    for y in range(H):
        a, b = round(y * sy), round((y + 1) * sy); a, b = (a + 1, b - 1) if b - a >= 4 else (a, b)
        for x in range(W):
            c, e = round(x * sx), round((x + 1) * sx); c, e = (c + 1, e - 1) if e - c >= 4 else (c, e)
            out[y, x] = d[a:b, c:e].reshape(-1, 3).mean(0)
    return out


def blur_m(a, m, s):
    """A gaussian blur of a over the mask m only (what is outside m neither given nor taken)."""
    from scipy import ndimage as nd
    w = nd.gaussian_filter(m.astype(float), s)
    o = np.stack([nd.gaussian_filter(a[..., i] * m, s) for i in range(a.shape[-1])], -1)
    return o / np.maximum(w, 1e-6)[..., None]


def lum(a):
    return a[..., 0] * 0.299 + a[..., 1] * 0.587 + a[..., 2] * 0.114


def layers():
    """The street's layers over the scene (float RGBA): layer_city_off, street_unlit; night_far's far-city mask; the far
    city's aux lights (the red sign, the lanterns) as a scene mask."""
    city = load(os.path.join(ASSETS, 'layer_city_off.webp')).astype(float)
    unl = load(os.path.join(ASSETS, 'street_unlit.webp')).astype(float)
    far = load(os.path.join(ASSETS, 'night_far.webp'), 'RGB')[..., 0] == 255
    aux = load(os.path.join(ASSETS, 'far_aux.webp'))
    fx, fy, fw, fh = FAR_BOX
    lights = np.zeros(far.shape, bool); lights[fy:fy + fh, fx:fx + fw] = aux[..., 1] > 0
    return city, unl, far, lights


NCOL = 40                          # the band's palette: flat tones (k-means, a fixed seed: the same bytes every run)


def far_maps():
    """far_ids / far_on / far_off / far_aux as arrays (161 x 191 at FAR_BOX), the ids as ints, the scene's old windows."""
    ids = load(os.path.join(ASSETS, 'far_ids.webp')); on = load(os.path.join(ASSETS, 'far_on.webp'))
    off = load(os.path.join(ASSETS, 'far_off.webp')); aux = load(os.path.join(ASSETS, 'far_aux.webp'))
    idv = ids[..., 0].astype(int) + 256 * ids[..., 1].astype(int); idv[ids[..., 3] < 128] = 0
    return ids, on, off, aux, idv


def quantize(a, sel, k=NCOL, seed=0):
    from scipy.cluster.vq import kmeans2
    np.random.seed(seed)
    C, lab = kmeans2(a[sel], k, minit='++', seed=seed, iter=30)
    q = a.copy(); q[sel] = C[lab]
    return np.round(q)


def compose(variant=''):
    """The band as the painter would have painted it from the draft: his light (the layer's low frequencies over the far
    city), the draft's structure on it (its high frequencies, the fog's loss given back), in a palette of flat tones,
    fading in from TOP over FADE rows (over the painting with its far windows dark: they no longer live there). Returns
    the new band (scene size, before the fade), the weight w (0 where the painting is kept), the draft at scene px, the
    band's mask, the layers and the old painting with its windows dark."""
    from scipy import ndimage as nd
    city, unl, far, lights = layers()
    H, W = city.shape[:2]
    keep = nd.binary_dilation(lights, iterations=1)                      # the sign and the lanterns: as painted
    m = far.copy(); m[:TOP] = False; m[BOT:] = False; m[:, :X_L] = False; m[:, X_R:] = False; m &= ~keep
    cx0, cy0, cx1, cy1 = CROP
    tag = '_' + variant if variant else ''
    dr = np.zeros((H, W, 3)); dr[cy0:cy1, cx0:cx1] = draft_px(os.path.join(EDITS, f'nrf{tag}_draft.webp'))
    fm = far & ~keep; fm[:cy0] = False; fm[cy1:] = False; fm[:, :cx0] = False; fm[:, cx1:] = False
    low = blur_m(city[..., :3], fm, SIGMA)
    det = (dr - blur_m(dr, fm, SIGMA)) / FOG
    y = np.arange(H)[:, None] * np.ones((1, W))
    w = np.clip((y - TOP) / FADE, 0, 1); w = w * w * (3 - 2 * w); w = w * m
    if variant:                                   # (the snow: its whitening is the draft's own light, not structure alone: the
        din = np.zeros((H, W, 3)); din[cy0:cy1, cx0:cx1] = load(os.path.join(EDITS, f'nrf{tag}_in.webp'), 'RGB')   # draft's low
        low = low + (blur_m(dr, fm, SIGMA) - blur_m(din, fm, SIGMA)) / FOG        # frequencies against its input's, added)
    new = quantize(np.clip(low + det, 0, 255), m)
    ids, on, off, aux, idv = far_maps()
    fx, fy, fw, fh = FAR_BOX
    dark = city[..., :3].copy(); sub = dark[fy:fy + fh, fx:fx + fw]; wm = idv > 0
    sub[wm] = off[..., :3][wm]                                            # (the old painting with its far windows dark)
    return new, w, dr, m, city, unl, dark


def windows(dr, new, m, w):
    """The draft's lit windows on the new walls (warm, bright against their surroundings, compact: not a lit ridge), and
    its street lamps (the brightest); each window: its pixels, its lit colour (the band's), its dark one (its wall's,
    darker: the painter's dark panes)."""
    from scipy import ndimage as nd
    L = lum(dr)
    warm = (dr[..., 0] - dr[..., 2] > 60) & (dr[..., 1] - dr[..., 2] > 18) & (L - nd.uniform_filter(L, 5) > 10) & (L > 95)
    warm &= m & (w > 0.5)
    lab, n = nd.label(warm)
    wins, lamps = [], []
    for i in range(1, n + 1):
        ys, xs = np.nonzero(lab == i)
        h, wd = ys.max() - ys.min() + 1, xs.max() - xs.min() + 1
        if len(ys) >= 3 and len(ys) / (h * wd) < 0.5: continue          # (a lit ridge or eave: a line, not a pane)
        if max(h, wd) >= 4 and min(h, wd) == 1: continue
        px = (ys, xs)
        ring = nd.binary_dilation(lab == i, iterations=2) & ~nd.binary_dilation(lab == i, iterations=1) & m & ~warm
        wall = np.median(new[ring], 0) if ring.any() else new[px].mean(0)
        if L[px].max() > 185: lamps.append({'px': px, 'wall': wall}); continue
        wins.append({'px': px, 'lit': new[px], 'dark': np.minimum(new[px], np.round(wall * DARK)),
                     'c': (xs.mean(), ys.mean())})
    return wins, lamps


DARK = np.array([0.85, 0.84, 0.88])  # a pane out: a little darker than its wall (the painter's far ones are the wall's own
                                    # tone; these are nearer and keep more contrast), a touch cooler
UNLIT = None                        # the power cut's darkening of the far city, per channel (measured in build)


def assign(wins, idv, w, m, cut=0.85, lit_share=0.8):
    """Each new window an id of the far city's (FAR): the ids whose old panes lay in the band (their mean weight at least
    cut: those in the fade above it go on living where they were) are taken off and given to the new windows, nearest
    first, so the windows keep living (their hours, their floors, their houses) where the eye now reads walls; most of
    them (lit_share, a fixed draw) an id painted lit, as the draft drew them, the others one painted dark that lights up
    now and then. More windows than ids: the nearest id again (one room)."""
    fx, fy, fw, fh = FAR_BOX
    ww = w[fy:fy + fh, fx:fx + fw]
    d = far_def()
    free = []
    for i in np.unique(idv[idv > 0]):
        ys, xs = np.nonzero(idv == i)
        if ww[ys, xs].mean() >= cut: free.append((int(i), xs.mean() + fx, ys.mean() + fy, d[i - 1] == '1'))
    left = list(free); used = []
    for n, W in enumerate(sorted(wins, key=lambda W: (W['c'][1], W['c'][0]))):
        want = ((n * 0.6180339887) % 1.0) < lit_share
        pool = [p for p in left if p[3] == want] or left or used
        k = min(range(len(pool)), key=lambda k: abs(pool[k][1] - W['c'][0]) + 1.6 * abs(pool[k][2] - W['c'][1]))
        p = pool[k]; W['id'] = p[0]
        if p in left: left.remove(p); used.append(p)
    return [p[0] for p in free]


def build(variant='', write=True, base=None):
    """One day's sheet and window maps: '' the street as it is, 'snow' a snow day (its own draft: the same town under snow,
    its windows where that draft has them, the same freed ids). base: the far town under the band (tools/far_town.py:
    lit, power out, scene size), the band fading in over it instead of over the old painting."""
    from scipy import ndimage as nd
    tag = '_' + variant if variant else ''
    new, w, dr, m, city, unl, dark = compose(variant)
    wins, lamps = windows(dr, new, m, w)
    ids, on, off, aux, idv = far_maps()
    freed = assign(wins, idv, w, m)
    fx, fy, fw, fh = FAR_BOX
    # the band lit, its windows dark (FAR lights them), the lamps as drawn; then with the power out
    lit_new = new.copy()
    for W in wins: lit_new[W['px']] = W['dark']
    ref = m & (w > 0.5)
    cu = city[..., :3][ref & ~nd.binary_dilation(np.pad(idv > 0, ((fy, city.shape[0] - fy - fh), (fx, city.shape[1] - fx - fw))), iterations=2)]
    uu = unl[..., :3][ref & ~nd.binary_dilation(np.pad(idv > 0, ((fy, city.shape[0] - fy - fh), (fx, city.shape[1] - fx - fw))), iterations=2)]
    k = np.median(uu, 0) / np.maximum(np.median(cu, 0), 1)                   # (the far city with its power out: its glows gone)
    unl_new = np.round(lit_new * k)
    for L in lamps: unl_new[L['px']] = np.round(L['wall'] * k * DARK)           # (a lamp out: its glass in its wall's dark)
    under, under_unl = base if base is not None else (dark, unl[..., :3])
    lit = under + w[..., None] * (lit_new - under)
    unl3 = under_unl + w[..., None] * (unl_new - under_unl)
    x0, y0, x1, y1 = BOX
    a = (w[y0:y1, x0:x1] > 0) * 255.0
    sheet = np.concatenate([np.dstack([lit[y0:y1, x0:x1], a]), np.dstack([unl3[y0:y1, x0:x1], a])], 0)
    # the far city's window maps: the freed ids' old panes off, the new windows in, the band's old lights' shimmer off
    nid, non, noff, naux = ids.copy(), on.copy(), off.copy(), aux.copy()
    for i in freed:
        z = idv == i; nid[z] = 0; non[z] = 0; noff[z] = 0
    band = (w[fy:fy + fh, fx:fx + fw] > 0.5) & m[fy:fy + fh, fx:fx + fw]
    naux[band] = 0
    for W in wins:
        ys, xs = W['px'][0] - fy, W['px'][1] - fx
        nid[ys, xs] = [W['id'] & 255, W['id'] >> 8, 255, 255]
        non[ys, xs, :3] = W['lit']; non[ys, xs, 3] = 255
        noff[ys, xs, :3] = W['dark']; noff[ys, xs, 3] = 255
        naux[ys, xs] = 0
    for j, L in enumerate(lamps):                                             # the lane's lamps: lights of the far city
        ys, xs = L['px'][0] - fy, L['px'][1] - fx                             # (the lower lanterns' kind: their hours,
        naux[ys, xs] = [0, 3, 60 + 90 * j, 150]                               # their breath, out with the power)
    print(f'near roofs{tag}: {int((w > 0).sum())} px ({int((w > 0.5).sum())} full), {len(wins)} windows on {len(set(W["id"] for W in wins))} '
          f'of the {len(freed)} ids freed, {len(lamps)} lamps; power cut x {np.round(k, 3)}')
    if write:
        save(sheet, os.path.join(ASSETS, 'nrf_snow.webp' if variant else 'nrf_roofs.webp'))
        for n, a in (('ids', nid), ('on', non), ('off', noff), ('aux', naux)):
            save(a, os.path.join(ASSETS, f'nrf_far_{n}{tag}.webp'))
    return dict(lit=lit, unl=unl3, w=w, wins=wins, lamps=lamps, city=city, unl_old=unl, new=new, freed=freed,
                maps=(nid, non, noff, naux))


def far_def():
    """FAR.def from street.js: each far window's painted state (1 lit)."""
    import re
    return re.search(r'"def":"([01]+)"', open(os.path.join(ASSETS, 'street.js')).read()).group(1)


def with_far(base, maps, idv_w=None):
    """The street's layer as the page shows it by day: the far city's windows (FAR) in their painted states over it."""
    ids, on, off, aux = maps
    d = far_def(); fx, fy, fw, fh = FAR_BOX
    idv = ids[..., 0].astype(int) + 256 * ids[..., 1].astype(int)
    lit = np.array([False] + [c == '1' for c in d])
    o = base.copy(); sub = o[fy:fy + fh, fx:fx + fw]
    win = ids[..., 3] > 127
    st = lit[np.clip(idv, 0, len(lit) - 1)] & win
    sub[win] = off[..., :3][win]; sub[st] = on[..., :3][st]
    return o


def preview(d, variant=''):
    """Before and after at 14 h as FAR draws them (its windows in their painted states, no fog), and the power cut;
    x1 and x4."""
    os.makedirs(d, exist_ok=True)
    B = build(variant, write=False)
    ids, on, off, aux, idv = far_maps()
    w = B['w'][..., None] > 0
    city = with_far(B['city'][..., :3], (ids, on, off, aux))
    after = with_far(np.where(w, B['lit'], B['city'][..., :3]), B['maps'])
    x0, y0, x1, y1 = 560, 520, 800, 660
    big = lambda a, k: np.kron(a, np.ones((k, k, 1)))
    a, b, u0, u1 = city[y0:y1, x0:x1], after[y0:y1, x0:x1], B['unl_old'][y0:y1, x0:x1, :3], np.where(w, B['unl'], B['unl_old'][..., :3])[y0:y1, x0:x1]
    t = '_' + variant if variant else ''
    save(np.concatenate([np.concatenate([a, b], 1), np.concatenate([u0, u1], 1)], 0), os.path.join(d, f'nrf{t}_1x.png'))
    save(big(np.concatenate([a, b], 0)[:, 40:210], 4), os.path.join(d, f'nrf{t}_x4.png'))
    return city, after


if __name__ == '__main__':
    a = sys.argv[1:]
    if not a and os.path.exists(os.path.join(EDITS, 'fartown_b_draft.webp')):   # (the far town above: its tool writes
        import far_town; far_town.main(); sys.exit()                             # the whole overlay, this band in it)
    if a and a[0] == '--input': make_input(a[1]); sys.exit()
    if a and a[0] == '--ask': ask(a[1] if len(a) > 1 else ''); sys.exit()
    if a and a[0] == '--preview': preview(a[1], a[2] if len(a) > 2 else ''); sys.exit()
    build()
    if os.path.exists(os.path.join(EDITS, 'nrf_snow_draft.webp')): build('snow')
