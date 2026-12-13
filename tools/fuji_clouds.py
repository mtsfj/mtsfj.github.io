"""Fuji's clouds (street.js FJCL): a cap cloud (笠雲 kasagumo) seated on the summit and banks along the flanks, their shapes
and tones from generated drafts in the painter's hand, brought down to the painting. Code only places, masks, lights and
moves them.

    python3 tools/fuji_clouds.py                rebuilds assets/fuji_clouds.webp from tools/src/edits/fuji_clouds_* (no call)
    python3 tools/fuji_clouds.py --ask N        asks the image service for draft N (the balance checked first: FLOOR, 4.5 $;
                                                the key from the environment or the proxy, never written)
    python3 tools/fuji_clouds.py --input PNG N  makes draft N's input (fuji_clouds_<N>_in.webp) from a 14 h render PNG
    python3 tools/fuji_clouds.py --preview DIR  writes DIR/clouds_pasted.png (the layers at rest on the 14 h input) and
                                                DIR/clouds_mask.png

The draft: the street at 14 h (reduced motion, the base 4e332e6, text hidden), the crop CROP scaled x3 by nearest neighbour
(each painter's pixel a 3 x 3 block, one row repeated at the bottom: 1536 x 1024), sent with the shared style text and the
draft's own prompt (fuji_clouds_style.txt + fuji_clouds_<n>_prompt.txt); its input and answer kept as
fuji_clouds_<n>_in.webp and fuji_clouds_<n>_draft.webp. Physics, survey and plan: the cap from the standing wave over the
summit (it forms windward and dissolves leeward, so it stays put: Weathernews 2/11/2026; storeys: Yamakei Online), lens-shaped
with well-defined outlines (WMO Cloud Atlas 2.2.2.2.8); the banks stratocumulus masses on flat bases (WMO 2.3.7.1); the cap in
the last sun above FJG's shadow line, the banks in the Earth's shadow, lit by the west sky only.

The cap (13/12, second pass): draft 4, drawn in a layout guide seated on the summit (fuji_clouds_4_in.webp: input 2 and the
guide in flat grey), a stack of laminae sitting on the summit like a hat. The draft drew it about 1.3 times the guide, so
wide that its right end would cross the moon's disc on its way down (19.5-22.25 h): it is not cut but brought down smaller,
at 4 answer px a scene px (0.75 of the painting's scale, an exact 4 x 4 box), its base centre re-seated on the summit."""
import base64, io, json, os, sys, urllib.request
import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EDITS = os.path.join(ROOT, 'tools', 'src', 'edits')
MODEL = 'openai/gpt-5.4-image-2'
FLOOR = 4.5
CROP = (352, 190, 864, 531)                       # scene box of the draft's input (512 x 341), x3 -> 1536 x 1023 (+1 row)
K = 3


def api_key():
    k = os.environ.get('OPENROUTER_API_KEY')
    if k: return k
    p = os.path.expanduser('~/.config/openrouter/key')
    return open(p).read().strip() if os.path.exists(p) else 'proxy-injected'


def credits():
    req = urllib.request.Request('https://openrouter.ai/api/v1/credits', headers={'Authorization': 'Bearer ' + api_key()})
    d = json.loads(urllib.request.urlopen(req, timeout=60).read())['data']
    return d['total_credits'] - d['total_usage']


def make_input(render, n):
    """The crop of the 14 h render, x3 by nearest neighbour, one row repeated at the bottom (1536 x 1024)."""
    x0, y0, x1, y1 = CROP
    im = Image.open(render).convert('RGB').crop((x0, y0, x1, y1))
    big = im.resize(((x1 - x0) * K, (y1 - y0) * K), Image.NEAREST)
    out = Image.new('RGB', (1536, 1024)); out.paste(big, (0, 0)); out.paste(big.crop((0, big.height - 1, 1536, big.height)), (0, big.height))
    out.save(os.path.join(EDITS, f'fuji_clouds_{n}_in.webp'), 'WEBP', lossless=True, quality=100, method=6)
    return out


def ask(n):
    inp = Image.open(os.path.join(EDITS, f'fuji_clouds_{n}_in.webp')).convert('RGB')
    style = open(os.path.join(EDITS, 'fuji_clouds_style.txt')).read().strip()
    own = open(os.path.join(EDITS, f'fuji_clouds_{n}_prompt.txt')).read().strip()
    bal = credits()
    if bal < FLOOR:
        sys.exit(f'balance {bal:.3f} $ under the floor {FLOOR} $: no call')
    buf = io.BytesIO(); inp.save(buf, 'PNG')
    body = {'model': MODEL, 'prompt': style + '\n\n' + own, 'aspect_ratio': '3:2', 'quality': 'high', 'n': 1, 'output_format': 'png',
            'input_references': [{'type': 'image_url', 'image_url': {'url': 'data:image/png;base64,' + base64.b64encode(buf.getvalue()).decode()}}]}
    req = urllib.request.Request('https://openrouter.ai/api/v1/images', data=json.dumps(body).encode(),
                                 headers={'Authorization': 'Bearer ' + api_key(), 'Content-Type': 'application/json'})
    try:
        d = json.loads(urllib.request.urlopen(req, timeout=900).read())
    except urllib.error.HTTPError as e:
        sys.exit(f'draft {n}: refused, {e.code}: {e.read()[:400]!r}; balance after {credits():.3f} $')
    im = Image.open(io.BytesIO(base64.b64decode(d['data'][0]['b64_json']))).convert('RGB')
    im.save(os.path.join(EDITS, f'fuji_clouds_{n}_draft.webp'), 'WEBP', lossless=True, quality=100, method=6)
    after = credits()
    print(f'draft {n}: answer {im.size}, cost {d.get("usage", {}).get("cost")} $, balance {bal:.3f} -> {after:.3f} $')


# ---- bringing the drafts down ----
W0, H0 = CROP[2] - CROP[0], CROP[3] - CROP[1]
BANKS = dict(draft=1, ref=1, rows=(352, 462), x0=354)          # the banks: draft 1 against its own input
CAP = dict(draft=4, ref=2, guide=4, reach=40, rows=(236, 274), scale=0.75, at=(605, 272), to=(601, 269))   # the cap: draft 4
# (drawn in a guide) against input 2: cut out within reach (scene px) of its guide and those rows, brought down at
# scale (K / scale answer px a scene px), the draft's base centre `at` set at `to` (scene px)
CAP_ON = False                                    # 13/12, the owner: « Non le nuage sur le fuji oublie » (the cap dropped; the banks kept)
MOON_GAP = 4                                      # the cap's least distance to the moon's disc at any hour (px)
T_DE = 16                                         # a cloud pixel: the draft departs from the painting by this much (max channel)
MIN_PART = 100                                    # (smaller pieces dropped)
HIDE_REACH = 10                                   # a bank carried on behind what stands in front, this far (its drift and more)
K_CAP, K_BANK = 6, 7                              # tone families


def load(p):
    return np.asarray(Image.open(p).convert('RGBA')).astype(np.float64)


def painting(n):
    """The painter's own pixels of input n (the centre of each 3 x 3 block)."""
    a = np.asarray(Image.open(os.path.join(EDITS, f'fuji_clouds_{n}_in.webp')).convert('RGB')).astype(float)
    return a[1:H0 * K:K, 1:W0 * K:K]


def luma(a):
    return a[..., 0] * 0.299 + a[..., 1] * 0.587 + a[..., 2] * 0.114


def register(n, ref, full=False):
    """Draft n laid back on its input: the scale and shift (answer px) that best match the edges outside what it changed.
    Returns the draft brought down to scene px (each pixel the mean of the 3 x 3 it covers) and the fit (full: and the
    registered draft at its own resolution)."""
    from numpy.fft import rfft2, irfft2
    inp = np.asarray(Image.open(os.path.join(EDITS, f'fuji_clouds_{ref}_in.webp')).convert('RGB')).astype(float)
    dim = Image.open(os.path.join(EDITS, f'fuji_clouds_{n}_draft.webp')).convert('RGB')
    H, W = inp.shape[:2]
    li = luma(inp); best = None
    gr = lambda l: np.hypot(np.pad(l[:, 2:] - l[:, :-2], ((0, 0), (1, 1))), np.pad(l[2:] - l[:-2], ((1, 1), (0, 0))))
    for s in (0.99, 0.995, 1.0, 1.005, 1.01):
        cx, cy = W / 2, H / 2
        wd = dim.transform((W, H), Image.AFFINE, (1 / s, 0, cx - cx / s, 0, 1 / s, cy - cy / s), Image.BILINEAR) if s != 1.0 else dim
        d = np.asarray(wd).astype(float); ld = luma(d); keep = np.abs(ld - li) < 20
        gi = gr(li) * keep; gd = gr(ld) * keep; gi -= gi.mean(); gd -= gd.mean()
        c = irfft2(rfft2(gi) * np.conj(rfft2(gd)), s=gi.shape); R = 9
        sub = np.concatenate([np.concatenate([c[-R:, -R:], c[-R:, :R + 1]], 1), np.concatenate([c[:R + 1, -R:], c[:R + 1, :R + 1]], 1)], 0)
        iy, ix = np.unravel_index(np.argmax(sub), sub.shape)
        sc = sub[iy, ix] / (np.sqrt((gi ** 2).sum() * (gd ** 2).sum()) + 1e-9)
        if best is None or sc > best[0]: best = (sc, s, ix - R, iy - R, wd)
    sc, s, dx, dy, wd = best
    d = np.roll(np.asarray(wd).astype(float), (dy, dx), (0, 1))
    dn = np.asarray(Image.fromarray(np.clip(np.round(d), 0, 255).astype(np.uint8)).crop((0, 0, W0 * K, H0 * K)).resize((W0, H0), Image.BOX)).astype(float)
    res = np.abs(dn - painting(ref)).max(2)
    fit = dict(scale=s, dx=int(dx), dy=int(dy), score=round(float(sc), 3), residual=round(float(np.median(res)), 1))
    return (dn, fit, d) if full else (dn, fit)


def scene_masks():
    """What stands in front of Fuji (the street, the cherry, the tower, the far spire), the mountain, and the setting
    moon's path (its lit limb, 19.5-22.25 h, outside the mountain): scene px over the crop."""
    A = lambda f: np.asarray(Image.open(os.path.join(ROOT, 'assets', f)).convert('RGBA')).astype(float)
    def place(a, x, y):
        o = np.zeros((816, 1456, a.shape[2])); h, w = a.shape[:2]
        x0, y0, x1, y1 = max(0, x), max(0, y), min(1456, x + w), min(816, y + h)
        o[y0:y1, x0:x1] = a[y0 - y:y1 - y, x0 - x:x1 - x]; return o
    aux = np.asarray(Image.open(os.path.join(ROOT, 'assets', 'fuji_aux.webp')).convert('RGB')).astype(float)
    front = (A('layer_city_off.webp')[..., 3] > 127) | (place(A('fuji_tree.webp'), 376, 66)[..., 3] > 127) \
        | (place(aux, 320, 66)[..., 0] > 127) | (place(A('tower.webp'), 378, 104)[..., 3] > 60) | (place(A('e33_monolith.webp'), 753, 280)[..., 3] > 127)
    mtn = place(A('fuji_night.webp'), 376, 66)[..., 3] > 127
    mo = A('moon.webp'); lit = mo[..., :3].mean(2) * mo[..., 3] / 255 > 40; ys, xs = np.nonzero(lit)
    moon = np.zeros((816, 1456), bool)
    for mu in np.linspace(0, 0.97, 777):                          # (street.js skyHours: mu 0 .. 1 from 19.5 h to 22.25 h, dark from 0.9)
        dd = 360 * mu; moon[ys + 42 + round(0.819 * dd), xs + 532 + round(0.574 * dd)] = True
    moon &= ~mtn
    x0, y0, x1, y1 = CROP; sl = (slice(y0, y1), slice(x0, x1))
    return front[sl], mtn[sl], moon[sl]


def moon_disc():
    """Every scene pixel the moon's disc covers at some hour: street.js skyHours moves it from its place (mu 0, 19.5 h) to
    its setting (mu 1, 22.25 h; the red night and the finale bring it back along the same line): dd = 360 mu,
    mx = round(0.574 dd), my = round(0.819 dd), moon.webp (92 px) on a 90 x 90 plane at (532 + mx, 42 + my)."""
    a = np.asarray(Image.open(os.path.join(ROOT, 'assets', 'moon.webp')).convert('RGBA').resize((90, 90), Image.BILINEAR))[..., 3] > 0
    ys, xs = np.nonzero(a); disc = np.zeros((816, 1456), bool)
    for dd in np.linspace(0, 360, 3601):
        mx, my = int(np.floor(0.574 * dd + 0.5)), int(np.floor(0.819 * dd + 0.5))
        y, x = ys + 42 + my, xs + 532 + mx; k = (y < 816) & (x < 1456); disc[y[k], x[k]] = True
    return disc


def cap_layer(front):
    """The cap: the draft's cloud cut out at the draft's own resolution (where it departs from the painting, within reach
    of the guide it was drawn in), filled down each column (a lens is whole), then brought down at CAP's scale: each scene
    pixel the mean of the f x f answer pixels it covers (f = K / scale), solid from half covered; the draft's base centre
    `at` lands on `to`. Its mask and colours over the crop, and the fit."""
    from scipy import ndimage as nd
    _, fit, d = register(CAP['draft'], CAP['ref'], full=True)
    p = np.asarray(Image.open(os.path.join(EDITS, f'fuji_clouds_{CAP["ref"]}_in.webp')).convert('RGB')).astype(float)
    dE = nd.uniform_filter(np.abs(d - p).max(2), 3)
    g = np.abs(painting(CAP['guide']) - painting(CAP['ref'])).max(2) > 0          # (the guide drawn into the draft's input)
    z = np.kron(nd.binary_dilation(g, iterations=CAP['reach']), np.ones((K, K), bool))
    z = np.pad(z, ((0, d.shape[0] - z.shape[0]), (0, d.shape[1] - z.shape[1])))
    v = np.arange(d.shape[0])[:, None] / K + CROP[1]
    z &= (v >= CAP['rows'][0]) & (v < CAP['rows'][1])
    m = nd.binary_closing((dE >= T_DE) & z, np.ones((5, 5))) & z
    m = nd.binary_fill_holes(m)
    lab, k = nd.label(m); m = lab == 1 + int(np.argmax(nd.sum(m, lab, range(1, k + 1))))
    for u in np.nonzero(m.any(0))[0]:
        r = np.nonzero(m[:, u])[0]; m[r[0]:r[-1] + 1, u] = True
    f = int(round(K / CAP['scale'])); (ax, ay), (tx, ty) = CAP['at'], CAP['to']
    u0, v0 = K * (ax - CROP[0]) - f * (tx - CROP[0]), K * (ay - CROP[1]) - f * (ty - CROP[1])   # (the crop's pixel 0, 0: its box's corner)
    def down(a):
        o = np.zeros((H0 * f, W0 * f) + a.shape[2:])
        y0, x0 = max(0, -v0), max(0, -u0); y1, x1 = min(H0 * f, a.shape[0] - v0), min(W0 * f, a.shape[1] - u0)
        o[y0:y1, x0:x1] = a[y0 + v0:y1 + v0, x0 + u0:x1 + u0]
        return o.reshape((H0, f, W0, f) + a.shape[2:]).mean((1, 3))
    cov = down(m.astype(float)); col = down(d * m[..., None]) / np.maximum(cov, 1e-9)[..., None]
    return (cov >= 0.5) & ~front, col, fit


def extract(dn, ref, zone, front):
    """The draft's cloud: where it departs from the painting, on what is not in front, inside its zone; closed, its small
    holes filled, its specks dropped."""
    from scipy import ndimage as nd
    dE = np.abs(dn - ref).max(2)
    c = (dE >= T_DE) & zone & ~front
    c = nd.binary_closing(c, np.ones((3, 3))) & zone & ~front
    hl, hk = nd.label(~c)
    small = np.isin(hl, 1 + np.nonzero(nd.sum(~c, hl, range(1, hk + 1)) < 40)[0])
    c = (c | small) & ~front
    lab, k = nd.label(c, np.ones((3, 3)))
    sz = nd.sum(c, lab, range(1, k + 1))
    return np.isin(lab, 1 + np.nonzero(sz >= MIN_PART)[0])


def lab_space(rgb):
    c = rgb / 255.0; c = np.where(c > 0.04045, ((c + 0.055) / 1.055) ** 2.4, c / 12.92)
    M = np.array([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]])
    xyz = c @ M.T / np.array([0.9505, 1.0, 1.089])
    f = np.where(xyz > 0.008856, np.cbrt(xyz), 7.787 * xyz + 16 / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)


def families(px, k, seed=0):
    """k tone families of a layer's colours (k-means in Lab, seeded by lightness quantiles), sorted dark to light: their
    mean colours, and each pixel's family."""
    L = lab_space(px); order = np.argsort(L[:, 0])
    cen = np.array([L[order[int((i + 0.5) / k * len(order))]] for i in range(k)])
    for _ in range(40):
        lab = np.argmin(((L[:, None] - cen[None]) ** 2).sum(-1), 1)
        cen = np.array([L[lab == i].mean(0) if (lab == i).any() else cen[i] for i in range(k)])
    rgb = np.array([px[lab == i].mean(0) for i in range(k)])
    o = np.argsort(cen[:, 0]); inv = np.empty(k, int); inv[o] = np.arange(k)
    return rgb[o], inv[lab]


def layer_data(mask, idx, pal, k):
    """A layer's data: R its tone's rank (dark 0 .. light 255), G how much of the warm light it holds (its family's warmth
    and lightness), B its underside (the rows nearest its base: where the far city's glow reaches it at night)."""
    from scipy import ndimage as nd
    warm = pal[:, 0] - pal[:, 2]; wn = np.clip((warm - warm.min()) / max(1e-6, warm.max() - warm.min()), 0, 1)
    rank = np.arange(k) / (k - 1)
    D = np.zeros(mask.shape + (3,))
    fam = np.full(mask.shape, -1); fam[mask] = idx
    D[mask, 0] = 255 * rank[idx]
    D[mask, 1] = 255 * (wn[idx] * np.sqrt(rank[idx]))
    under = np.zeros(mask.shape)
    for r, w in ((1, 1.0), (2, 0.75), (3, 0.5), (4, 0.25)):     # (open below within r rows)
        below = np.zeros(mask.shape, bool); below[:-r] = ~mask[r:]; below[-r:] = True
        under = np.maximum(under, w * (mask & below))
    D[mask, 2] = 255 * under[mask]
    return D


def carry_behind(col, dat, mask, front):
    """A bank carried on behind what stands in front of it, along its rows, by its nearest seen pixel (only where it is
    hidden at rest: shown only as it drifts)."""
    m = mask.copy(); col = col.copy(); dat = dat.copy()
    for _ in range(HIDE_REACH):
        for sh in (1, -1):
            src = np.roll(m, sh, 1); src[:, 0 if sh == 1 else -1] = False
            new = src & ~m & front
            if not new.any(): continue
            col[new] = np.roll(col, sh, 1)[new]; dat[new] = np.roll(dat, sh, 1)[new]; m |= new
    return col, dat, m


def build(preview=None):
    from scipy import ndimage as nd
    front, mtn, moon = scene_masks()
    yy, xx = np.mgrid[0:H0, 0:W0]; ys, xs = yy + CROP[1], xx + CROP[0]
    out = []
    # the banks
    dn, fit = register(BANKS['draft'], BANKS['ref']); print('banks: draft', BANKS['draft'], fit)
    ref = painting(BANKS['ref'])
    zb = (ys >= BANKS['rows'][0]) & (ys <= BANKS['rows'][1]) & (xs >= BANKS['x0']) & ~moon
    mb = extract(dn, ref, zb, front)
    lab0, _ = nd.label(mb, np.ones((3, 3)))       # (13/12 night, review D4: a piece cut by the zone's left edge read as a pale rectangle:
    cut = np.unique(lab0[mb & (xs == BANKS['x0'])]); dropped = np.isin(lab0, cut[cut > 0])   # left out of the layers, the tones unchanged)
    # the cap, and the moon's disc kept clear of it at every hour
    mc, dc, fitc = cap_layer(front); print('cap: draft', CAP['draft'], fitc)
    gap = nd.distance_transform_edt(~moon_disc()[CROP[1]:CROP[3], CROP[0]:CROP[2]])[mc].min()
    print(f'cap: closest to the moon disc {gap:.1f} px')
    if gap < MOON_GAP: sys.exit(f'the cap comes within {gap:.1f} px of the moon (under {MOON_GAP}): smaller, not cut')
    # the banks' slices: each piece by where it lies (the left belt, the right belt, the low middle bank)
    lab, k = nd.label(mb, np.ones((3, 3)))
    sl = np.zeros(mb.shape, int)
    for i, o in enumerate(nd.find_objects(lab)):
        cx = (o[1].start + o[1].stop) / 2 + CROP[0]; top = o[0].start + CROP[1]
        sl[lab == i + 1] = 1 if cx < 600 and top < 410 or cx < 520 else (2 if top < 410 else 3)
    palb, idxb = families(dn[mb], K_BANK); palc, idxc = families(dc[mc], K_CAP)
    colb = np.zeros((H0, W0, 3)); colb[mb] = palb[idxb]; colc = np.zeros((H0, W0, 3)); colc[mc] = palc[idxc]
    datb = layer_data(mb, idxb, palb, K_BANK); datc = layer_data(mc, idxc, palc, K_CAP)
    layers = [('cap', colc, datc, mc, False)] if CAP_ON else []
    for s in (1, 2, 3):
        m = mb & (sl == s) & ~dropped
        if m.any(): layers.append((f'bank{s}', colb, datb, m, True))
    # the sheet: each layer's box (its pixels, plus the drift's reach for a bank), side by side; colour over data
    cells, x = [], 0
    for name, col, dat, m, drift in layers:
        c, d = col * m[..., None], dat * m[..., None]
        if drift: c, d, m = carry_behind(c, d, m, front)
        yy0, yy1 = np.nonzero(m.any(1))[0][[0, -1]]; xx0, xx1 = np.nonzero(m.any(0))[0][[0, -1]]
        pad = HIDE_REACH if drift else 1
        bx = (max(0, xx0 - pad), yy0, min(W0, xx1 + 1 + pad), yy1 + 1)
        cells.append((name, bx, x, c, d, m)); x += bx[2] - bx[0] + 2
    SW, SH = x, max(b[3] - b[1] for _, b, *_ in cells)
    sheet = np.zeros((SH * 2, SW, 4))
    for name, (bx0, by0, bx1, by1), sx, c, d, m in cells:
        w, h = bx1 - bx0, by1 - by0
        sheet[:h, sx:sx + w, :3] = c[by0:by1, bx0:bx1]; sheet[:h, sx:sx + w, 3] = 255 * m[by0:by1, bx0:bx1]
        sheet[SH:SH + h, sx:sx + w, :3] = d[by0:by1, bx0:bx1]; sheet[SH:SH + h, sx:sx + w, 3] = 255
    Image.fromarray(np.clip(np.round(sheet), 0, 255).astype(np.uint8), 'RGBA').save(os.path.join(ROOT, 'assets', 'fuji_clouds.webp'), 'WEBP', lossless=True, quality=100, method=6, exact=True)
    L = {name: [int(bx0 + CROP[0]), int(by0 + CROP[1]), int(bx1 - bx0), int(by1 - by0), int(sx)] for name, (bx0, by0, bx1, by1), sx, *_ in cells}
    shade = palc[np.argsort(palc[:, 0] - palc[:, 2])[:2]]                         # (the cap's two coolest tones: its shade)
    shade = shade[np.argsort(luma(shade))]
    D = dict(sheet=[int(SW), int(SH)], layers=L, shade=[[round(float(v) / 255, 4) for v in c] for c in shade])
    line = 'const FJCL_D = ' + json.dumps(D, separators=(',', ':')) + ';   // (tools/fuji_clouds.py writes this line)'
    js = os.path.join(ROOT, 'assets', 'street.js'); t = open(js).read()
    import re
    if re.search(r'^  const FJCL_D = .*$', t, re.M):
        t = re.sub(r'^  const FJCL_D = .*$', '  ' + line, t, count=1, flags=re.M); open(js, 'w').write(t)
    print('layers', {k: v[:4] for k, v in L.items()}, 'px', {n: int(m.sum()) for n, _, _, m, _ in layers})
    print('cap tones', palc.round().astype(int).tolist()); print('bank tones', palb.round().astype(int).tolist())
    print('on the moon path', int(((mb | mc) & moon).sum()), 'px; sheet', SW, 'x', SH * 2)
    if preview:
        os.makedirs(preview, exist_ok=True)
        base = painting(BANKS['ref']).copy()
        for name, (bx0, by0, bx1, by1), sx, c, d, m in cells:
            vis = m & ~front; base[vis] = c[vis]
        Image.fromarray(base.astype(np.uint8)).save(os.path.join(preview, 'clouds_pasted.png'))
        mk = np.zeros((H0, W0, 3)); mk[mb] = [255, 200, 0]; mk[mc] = [0, 220, 255]; mk[moon] = mk[moon] * 0.5 + [120, 0, 0]
        Image.fromarray(mk.astype(np.uint8)).save(os.path.join(preview, 'clouds_mask.png'))


if __name__ == '__main__':
    a = sys.argv[1:]
    if a[:1] == ['--input']:
        make_input(a[1], a[2]); print('input written')
    elif a[:1] == ['--ask']:
        ask(a[1])
    else:
        build(a[1] if a[:1] == ['--preview'] else None)
