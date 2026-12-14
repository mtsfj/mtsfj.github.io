"""Fuji's clouds (street.js FJCL): a cap cloud (笠雲 kasagumo) seated on the summit and banks along the flanks, their shapes
and tones from generated drafts in the painter's hand, brought down to the painting. Code only places, masks, lights and
moves them.

    python3 tools/fuji_clouds.py                rebuilds assets/fuji_clouds.webp from tools/src/edits/fuji_clouds_* (no call)
    python3 tools/fuji_clouds.py --ask N        asks the image service for draft N (the balance checked first: FLOOR, 2 $;
                                                the key from the environment or the proxy, never written)
    python3 tools/fuji_clouds.py --input PNG N  makes draft N's input (fuji_clouds_<N>_in.webp) from a 14 h render PNG
    python3 tools/fuji_clouds.py --preview DIR  writes DIR/clouds_pasted.png (the layers at rest on the 14 h input),
                                                DIR/clouds_mask.png and DIR/banks_whole.png (each bank whole, x3: what was seen at
                                                rest, what the drafts completed, the veil)
    python3 tools/fuji_clouds.py --plate PLATE BANKS REST  makes draft 5's input (fuji_clouds_5_in.webp) from three 14 h
                                                renders at rest (reduced motion): PLATE the far planes only (z <= -1.47: the sky,
                                                the mountain), BANKS the same with the banks, REST the street as it is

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
at 4 answer px a scene px (0.75 of the painting's scale, an exact 4 x 4 box), its base centre re-seated on the summit.

The banks whole (13/12 night): they drift along a hidden loop (street.js FJCL), so each must read as one whole cloud wherever
it is. Every pixel seen at rest stays as it was (« Garde les bancs »). What the rest place hid or cut is completed, never drawn
by code: the holes inside (where the draft matched the painting, so the mountain showed through and stood still while the cloud
moved) and bank2's top (cut flat along the monolith's plane, behind the mountain there) from draft 1's own pixels; what stood in
front at rest (the oden's grove and the wedge of Fuji's slope painted in the street's layer above it, the roof maple, the
cherry) from draft 5, a completion drawn on a clean plate (the sky and the mountain only, the banks as they are at rest, those
parts in flat grey), brought down to the banks' own tone families. The veil: the street's layer holds that wedge of slope and a
few stray specks in the sky over the loop; a bank is drawn a second time over the street there only, so it passes in front of
them while the grove, the house and the rest of the street stay in front of it."""
import base64, io, json, os, sys, urllib.request
import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EDITS = os.path.join(ROOT, 'tools', 'src', 'edits')
MODEL = 'openai/gpt-5.4-image-2'
FLOOR = 2.0                                       # (13/12 night: the night's floor)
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
    own_style = os.path.join(EDITS, f'fuji_clouds_{n}_style.txt')            # (draft 5: its own, for the clean plate)
    style = open(own_style if os.path.exists(own_style) else os.path.join(EDITS, 'fuji_clouds_style.txt')).read().strip()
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
CROP5 = (348, 200, 860, 541)                      # draft 5 (the completion): its crop, 512 x 341 as the others (x3)
GREY = 176                                        # its marks: flat grey (what hid the banks at rest)
REACH = 24                                        # a mark reaches this far (px) from a bank's pixels seen at rest into what hid them
D_LAB = 14                                        # a completed pixel lies within this (Lab) of one of the banks' tones,
D_ROCK = 4                                        # and this far from the draft's own rock round it (its noise: 1.7 at the 90th centile)
BAND = (331, 366, 941, 456)                       # the loop where a bank is seen: between the left house (opaque to x 330) and the
                                                  # right-hand buildings (from x 941), over the banks' rows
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


def asset(f, mode='RGBA'):
    return np.asarray(Image.open(os.path.join(ROOT, 'assets', f)).convert(mode)).astype(float)


def place(a, x, y):
    """An image laid on the scene (816 x 1456) at x, y."""
    o = np.zeros((816, 1456, a.shape[2])); h, w = a.shape[:2]
    x0, y0, x1, y1 = max(0, x), max(0, y), min(1456, x + w), min(816, y + h)
    o[y0:y1, x0:x1] = a[y0 - y:y1 - y, x0 - x:x1 - x]; return o


def scene_masks():
    """What stands in front of Fuji (the street, the cherry, the tower, the far spire), the mountain, and the setting
    moon's path (its lit limb, 19.5-22.25 h, outside the mountain): scene px over the crop. (What the banks seen at rest were
    cut by: kept as it was, so they stay as they were; scene_full() says what is really in front.)"""
    A = asset
    aux = asset('fuji_aux.webp', 'RGB')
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


def scene_full():
    """What is really drawn round the banks (scene px): the street's layer, the cherry tree (its plane and its pixels in the
    mountain's layer, skCherry), Ho-Oh's tower, fuji_front, the monolith and the mountain."""
    aux = place(asset('fuji_aux.webp', 'RGB'), 320, 66)
    return dict(city=asset('layer_city_off.webp'), tree=place(asset('fuji_tree.webp'), 376, 66)[..., 3],
                tower=place(asset('tower.webp'), 378, 104)[..., 3], cherry=aux[..., 0] > 127,
                ffront=place(asset('fuji_front.webp'), 376, 66)[..., 3], mono=place(asset('e33_monolith.webp'), 753, 280)[..., 3] > 127,
                mtn=place(asset('fuji_night.webp'), 376, 66)[..., 3] > 127)


def veil(S):
    """The street's layer holds pixels over the banks' loop that are not the street's: the wedge of Fuji's left slope above
    the oden's grove (the mountain's layer starts at x 376, so that end of the slope, x 331-377, was painted in the street's)
    and stray specks in the sky (isolated, 8 px at most). A bank passes in front of them: drawn a second time over the street,
    there only, the grove's leaves, the house and the rest of the street staying in front of it. Never where the cherry, its
    pixels in the mountain's layer or the tower stand. Returns (under, over, wedge): those fuji_front does not hold (drawn over
    the street's shades) and those it holds too (drawn over it)."""
    from scipy import ndimage as nd
    c = S['city']; op = c[..., 3] > 0
    x0, y0, x1, y1 = BAND; band = np.zeros(op.shape, bool); band[y0:y1, x0:x1] = True
    lab, k = nd.label(op, np.ones((3, 3))); n = nd.sum(op, lab, range(1, k + 1)); speck = np.zeros(op.shape, bool)
    for i, o in enumerate(nd.find_objects(lab)):
        if n[i] <= 8 and band[o].all(): speck[o] |= lab[o] == i + 1
    L = lab_space(c[..., :3])
    rock = op & band & ((L[..., 0] >= 45) | ((L[..., 0] >= 26) & (L[..., 1] <= 22)))   # (the slope's rock and its lit rim; the leaves
    rock[:, 380:] = False                                                               #  darker, the flowers crimson; only where the
    lr, kr = nd.label(rock); open_above = np.zeros(op.shape, bool); open_above[1:] = ~op[:-1]   # mountain's layer does not reach)
    wedge = np.zeros(op.shape, bool)
    for i in range(1, kr + 1):
        m = lr == i
        if m.sum() >= 50 and (m & open_above).sum() >= 10: wedge |= m                   # (the slope, open to the sky above it)
    v = (wedge | speck) & band & (S['tree'] <= 127) & (S['tower'] <= 60) & ~S['cherry']
    over = v & (S['ffront'] > 0)
    return v & ~over, over, wedge & v


def hiders(S):
    """What hid the banks at rest (as scene_masks() took it, the monolith's plane aside: behind the mountain there, it only
    cut bank2's top, which draft 1 completes)."""
    return (S['city'][..., 3] > 127) | (S['tree'] > 127) | S['cherry'] | (S['tower'] > 60)


def marks(V, hid):
    """Draft 5's marks for each bank: what hid it at rest, within REACH of its pixels seen then, from its top row to 3 under
    its base, inside draft 5's crop (4 px in)."""
    from scipy import ndimage as nd
    every = np.any(list(V.values()), 0); out = {}
    for name, m in V.items():
        z = (nd.distance_transform_edt(~m) <= REACH) & hid & ~every
        r = np.nonzero(m.any(1))[0]; z[:r[0]] = False; z[r[-1] + 4:] = False
        x0, y0, x1, y1 = CROP5; z[:, :x0 + 4] = False; z[:, x1 - 4:] = False; z[:y0 + 4] = False; z[y1 - 4:] = False
        out[name] = z
    return out


def scene_of(a, crop):
    """A crop's array laid on the scene."""
    o = np.zeros((816, 1456) + a.shape[2:], a.dtype); x0, y0, x1, y1 = crop; o[y0:y1, x0:x1] = a; return o


def make_plate(plate_png, banks_png, rest_png, V, wedge, M):
    """Draft 5's input: a clean plate, from three 14 h renders at rest (reduced motion): the far planes only (PLATE: the
    sky, the mountain, nothing nearer), the same with the banks (BANKS), the street as it is (REST). The plate: PLATE, with the
    wedge of slope the street's layer holds as REST shows it, the slope carried on behind the grove (left of the mountain's
    layer: its first columns mirrored), the cherry's pixels in the mountain's layer taken out (the sky over the flank's line
    carried on from its right, the rock under it from its left). The input: the plate, the banks' pixels seen at rest as BANKS
    shows them, the marks in flat grey; the crop x3 (one row repeated: 1536 x 1024)."""
    rd = lambda f: np.asarray(Image.open(f).convert('RGB')).astype(float)
    P, B, R = rd(plate_png), rd(banks_png), rd(rest_png)
    S = scene_full(); out = P.copy(); out[wedge] = R[wedge]
    ys, xs = np.nonzero(wedge); top = {x: ys[xs == x].min() for x in np.unique(xs)}
    k = np.polyfit(list(top.keys()), list(top.values()), 1)                     # (the slope's line over the grove)
    for x in range(CROP5[0], 378):                                                # (the layer's first two columns are its soft edge)
        for y in range(int(np.ceil(np.polyval(k, x))), CROP5[3]):
            if not wedge[y, x]: out[y, x] = P[y, 755 - x]
    ck = S['cherry'].copy(); ck[:, :CROP5[0]] = False; ck[:, CROP5[2]:] = False; ck[:CROP5[1]] = False; ck[CROP5[3]:] = False
    mt = S['mtn'] & ~ck; cols = range(700, 790)
    k2 = np.polyfit(list(cols), [np.nonzero(mt[:, x])[0][0] for x in cols], 1)   # (the right flank's line)
    for y, x in sorted(zip(*np.nonzero(ck)), key=lambda q: (q[1], q[0])):       # (column by column, left to right)
        if y < np.polyval(k2, x):
            s = np.nonzero(~ck[y] & ~S['mtn'][y])[0]; s = s[s > x]
            out[y, x] = P[y, s[0]] if len(s) else P[y, x]
        else:
            out[y, x] = out[y, x - 64]                                          # (the rock's own texture, from 64 px to its left)
    x0, y0, x1, y1 = CROP5; sl = (slice(y0, y1), slice(x0, x1))
    every = np.any(list(V.values()), 0); out[every] = B[every]
    out[np.any(list(M.values()), 0)] = GREY
    im = Image.fromarray(np.round(out[sl]).astype(np.uint8)); big = im.resize(((x1 - x0) * K, (y1 - y0) * K), Image.NEAREST)
    o = Image.new('RGB', (1536, 1024)); o.paste(big, (0, 0)); o.paste(big.crop((0, big.height - 1, 1536, big.height)), (0, big.height))
    o.save(os.path.join(EDITS, 'fuji_clouds_5_in.webp'), 'WEBP', lossless=True, quality=100, method=6)


def nearest_family(rgb, pal):
    """Each colour's tone family: the nearest of the banks' tones in Lab, and how near."""
    L, C = lab_space(rgb), lab_space(pal)
    d = np.sqrt(((L[:, None] - C[None]) ** 2).sum(-1))
    return np.argmin(d, 1), d.min(1)


def rest_layers():
    """The layers as they were at rest (13/12): the banks cut from draft 1 against its own input, the cap from draft 4."""
    from scipy import ndimage as nd
    front, mtn, moon = scene_masks()
    yy, xx = np.mgrid[0:H0, 0:W0]; ys, xs = yy + CROP[1], xx + CROP[0]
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
    return dict(layers=layers, palb=palb, palc=palc, dn=dn, ref=ref, mb=mb, mc=mc, moon=moon, front=front)


def whole(R, S):
    """Each bank whole, on the scene: its mask, colours, data, and where each pixel comes from (1 seen at rest, 2 draft 1 at
    bank2's top, 3 draft 5's completion, 4 a hole filled). Draft 5 absent: no completion."""
    from scipy import ndimage as nd
    pal = R['palb']; banks = [(n, c, d, m) for n, c, d, m, drift in R['layers'] if drift]
    V = {n: scene_of(m, CROP) for n, c, d, m in banks}
    col0, dat0 = scene_of(banks[0][1], CROP), scene_of(banks[0][2], CROP)
    hid = hiders(S); M = marks(V, hid); every = np.any(list(V.values()), 0)
    d1 = scene_of(R['dn'], CROP); dE1 = scene_of(np.abs(R['dn'] - R['ref']).max(2), CROP)
    in1 = scene_of(np.ones((H0, W0), bool), CROP)
    have5 = os.path.exists(os.path.join(EDITS, 'fuji_clouds_5_draft.webp'))
    if have5:
        d5, fit5 = register(5, 5); print('completion: draft 5', fit5)
        d5 = scene_of(d5, CROP5); in5 = scene_of(np.ones((H0, W0), bool), CROP5)
        L5 = lab_space(d5); mk = np.any(list(M.values()), 0); g = lambda a: nd.gaussian_filter(a, 6.0)
        sky = in5 & (L5[..., 0] > 50) & (L5[..., 2] > 15) & ~every & ~mk       # (its sky, and its mountain round the marks: the draft repaints
        rock = in5 & ~sky & ~every & ~mk & (np.arange(816)[:, None] > 300)    #  both in its own tones, so a completed pixel is told from them
        bg = lambda w: np.stack([g(L5[..., i] * w) for i in range(3)], -1) / np.maximum(g(w.astype(float)), 1e-6)[..., None]
        BR, BS = bg(rock), bg(sky)                                            #  by its distance to them there, not to the plate)
        dRock, dSky = np.sqrt(((L5 - BR) ** 2).sum(-1)), np.sqrt(((L5 - BS) ** 2).sum(-1))
        clear = nd.distance_transform_edt(~sky) > 7                            # (off the flank's rim, which the draft relit)
        core = mk & in5 & clear & (dSky >= 12) & (dRock >= 2 * D_ROCK)         # (then the rock again, now with what it painted inside the
        rock |= mk & in5 & ~sky & ~nd.binary_dilation(core | every, iterations=6)   #  marks away from its plain clouds: it paints
        BR = bg(rock); dRock = np.sqrt(((L5 - BR) ** 2).sum(-1))              #  the slope there a shade darker than round it)
        base = ((dRock >= 2.5) & (L5[..., 0] <= BR[..., 0] + 1)) | (BR[..., 2] - L5[..., 2] >= 3)   # (a base: no lighter than the rock, or bluer)
        src, dst = d5[every & in5], col0[every & in5]                          # (its tones brought to the banks': each channel's mean
        est = (d5 - src.mean(0)) / src.std(0) * dst.std(0) + dst.mean(0)      #  and spread matched on what it kept of them)
        f5, n5 = np.full((816, 1456), -1), np.full((816, 1456), 1e9)
        f5[in5], n5[in5] = nearest_family(est[in5], pal)
    f1 = np.full((816, 1456), -1); f1[in1] = nearest_family(d1[in1], pal)[0]
    fam = np.full((816, 1456), -1); fam[every] = nearest_family(col0[every], pal)[0]
    out = {}
    for n, m in V.items():
        src_ = np.zeros((816, 1456), int); src_[m] = 1
        near = nd.distance_transform_edt(~m) <= 12
        top = (dE1 >= T_DE) & in1 & S['mono'] & S['mtn'] & ~hid & near & ~every    # (bank2's top: the draft's cloud the monolith's plane cut)
        top = nd.binary_closing(top | m, np.ones((3, 3))) & ~m & S['mono'] & in1 & near
        lb, _ = nd.label(m | top, np.ones((3, 3))); top &= np.isin(lb, np.unique(lb[m]))
        src_[top] = 2; fam[top] = f1[top]
        if have5:
            ok = M[n] & in5 & clear & (dSky >= 12) & (n5 <= D_LAB)
            body = ok & (dRock >= D_ROCK); over_it = body | m | top; under = np.zeros_like(body)
            for s in range(1, 6): under[s:] |= over_it[:-s]                     # (a base lies under a body, within 5 rows)
            c = body | (ok & base & under)                                       # (the bodies, and their bases, joined to the bank)
            lb, _ = nd.label(m | top | c, np.ones((3, 3))); c &= np.isin(lb, np.unique(lb[m]))
            c = (nd.binary_closing(c | m | top, np.ones((3, 3))) & M[n] & in5 & clear) | c
            c &= nd.binary_opening(c | m | top, np.ones((2, 2)))                # (no 1 px streak or spur)
            lb, _ = nd.label(m | top | c, np.ones((3, 3))); c &= np.isin(lb, np.unique(lb[m]))
            src_[c] = 3; fam[c] = f5[c]
        w = src_ > 0
        hole = nd.binary_fill_holes(w) & ~w
        h5 = hole & hid & (f5 >= 0) if have5 else np.zeros_like(hole)
        if have5: fam[h5] = f5[h5]
        h1 = hole & ~h5 & (f1 >= 0); fam[h1] = f1[h1]
        src_[h5 | h1] = 4; w = src_ > 0
        col = np.zeros((816, 1456, 3)); col[w] = pal[fam[w]]
        dat = layer_data(w, fam[w], pal, K_BANK); dat[m] = dat0[m]; col[m] = col0[m]
        out[n] = dict(mask=w, col=col, dat=dat, src=src_, mark=M[n])
    return out


def build(preview=None):
    from scipy import ndimage as nd
    R = rest_layers(); S = scene_full()
    under, over, wedge = veil(S)
    W = whole(R, S)
    cells, x = [], 0                              # the sheet: each bank's box (its pixels, 1 px round), side by side; colour over data,
    for name, b in W.items():                     # then the veil (the street's pixels a bank passes in front of: alpha, R 1 over fuji_front)
        m = b['mask']; ys, xs = np.nonzero(m)
        bx = (xs.min() - 1, ys.min() - 1, xs.max() + 2, ys.max() + 2)
        cells.append((name, bx, x, b)); x += bx[2] - bx[0] + 2
    SW, SH = x, max(b[3] - b[1] for _, b, *_ in cells)
    vm = under | over; ys, xs = np.nonzero(vm); vb = (xs.min(), ys.min(), xs.max() + 1, ys.max() + 1)
    VW, VH = vb[2] - vb[0], vb[3] - vb[1]; SW = max(SW, VW)
    sheet = np.zeros((SH * 2 + VH, SW, 4))
    for name, (bx0, by0, bx1, by1), sx, b in cells:
        w, h = bx1 - bx0, by1 - by0; sl = (slice(by0, by1), slice(bx0, bx1))
        sheet[:h, sx:sx + w, :3] = b['col'][sl]; sheet[:h, sx:sx + w, 3] = 255 * b['mask'][sl]
        sheet[SH:SH + h, sx:sx + w, :3] = b['dat'][sl]; sheet[SH:SH + h, sx:sx + w, 3] = 255
    vs = (slice(vb[1], vb[3]), slice(vb[0], vb[2]))
    sheet[2 * SH:, :VW, 0] = 255 * over[vs]; sheet[2 * SH:, :VW, 3] = 255 * vm[vs]
    Image.fromarray(np.clip(np.round(sheet), 0, 255).astype(np.uint8), 'RGBA').save(os.path.join(ROOT, 'assets', 'fuji_clouds.webp'), 'WEBP', lossless=True, quality=100, method=6, exact=True)
    L = {name: [int(bx0), int(by0), int(bx1 - bx0), int(by1 - by0), int(sx)] for name, (bx0, by0, bx1, by1), sx, _ in cells}
    palc = R['palc']; shade = palc[np.argsort(palc[:, 0] - palc[:, 2])[:2]]       # (the cap's two coolest tones: its shade)
    shade = shade[np.argsort(luma(shade))]
    D = dict(sheet=[int(SW), int(SH), int(2 * SH + VH)], layers=L, shade=[[round(float(v) / 255, 4) for v in c] for c in shade],
             veil=[int(vb[0]), int(vb[1]), int(VW), int(VH), int(2 * SH)])
    line = 'const FJCL_D = ' + json.dumps(D, separators=(',', ':')) + ';   // (tools/fuji_clouds.py writes this line)'
    js = os.path.join(ROOT, 'assets', 'street.js'); t = open(js).read()
    import re
    if re.search(r'^  const FJCL_D = .*$', t, re.M):
        t = re.sub(r'^  const FJCL_D = .*$', '  ' + line, t, count=1, flags=re.M); open(js, 'w').write(t)
    print('layers', {k: v[:4] for k, v in L.items()})
    for n, b in W.items():
        s = b['src']; print(n, {k: int((s == i).sum()) for i, k in ((1, 'seen at rest'), (2, 'top, draft 1'), (3, 'draft 5'), (4, 'holes'))}, 'marked', int(b['mark'].sum()))
    print('veil', int(under.sum()), '+', int(over.sum()), 'px (the wedge', int(wedge.sum()), ')')
    print('bank tones', R['palb'].round().astype(int).tolist())
    print('on the moon path', int(((R['mb'] | R['mc']) & R['moon']).sum()), 'px; sheet', SW, 'x', 2 * SH + VH)
    if preview:
        os.makedirs(preview, exist_ok=True)
        base = painting(BANKS['ref']).copy()
        for name, col, dat, m, drift in R['layers']:
            base[m] = col[m]
        Image.fromarray(base.astype(np.uint8)).save(os.path.join(preview, 'clouds_pasted.png'))
        mk = np.zeros((H0, W0, 3)); mk[R['mb']] = [255, 200, 0]; mk[R['mc']] = [0, 220, 255]; mk[R['moon']] = mk[R['moon']] * 0.5 + [120, 0, 0]
        Image.fromarray(mk.astype(np.uint8)).save(os.path.join(preview, 'clouds_mask.png'))
        rows = []
        for n, b in W.items():                    # each bank whole x3: its colours; beside it, where each pixel came from
            ys, xs = np.nonzero(b['mask'] | b['mark']); sl = (slice(ys.min() - 2, ys.max() + 3), slice(xs.min() - 2, xs.max() + 3))
            c = np.full(b['col'][sl].shape, 40.0); c[b['mask'][sl]] = b['col'][sl][b['mask'][sl]]
            k = np.full(c.shape, 40.0); k[b['mark'][sl]] = [90, 90, 90]
            for i, rgb in ((1, (200, 150, 170)), (2, (80, 200, 255)), (3, (255, 200, 0)), (4, (0, 220, 90))): k[b['src'][sl] == i] = rgb
            vv = (under | over)[sl]; k[vv] = k[vv] * 0.5 + [127, 0, 0]
            rows.append(np.concatenate([c, np.full((c.shape[0], 4, 3), 255.0), k], 1))
        wmax = max(r.shape[1] for r in rows)
        im = np.concatenate([np.pad(r, ((0, 4), (0, wmax - r.shape[1]), (0, 0)), constant_values=255) for r in rows], 0)
        Image.fromarray(im.astype(np.uint8)).resize((im.shape[1] * 3, im.shape[0] * 3), Image.NEAREST).save(os.path.join(preview, 'banks_whole.png'))


if __name__ == '__main__':
    a = sys.argv[1:]
    if a[:1] == ['--input']:
        make_input(a[1], a[2]); print('input written')
    elif a[:1] == ['--ask']:
        ask(a[1])
    elif a[:1] == ['--plate']:
        R = rest_layers(); S = scene_full(); under, over, wedge = veil(S)
        V = {n: scene_of(m, CROP) for n, c, d, m, drift in R['layers'] if drift}
        make_plate(a[1], a[2], a[3], V, wedge, marks(V, hiders(S))); print('draft 5: input written')
    else:
        build(a[1] if a[:1] == ['--preview'] else None)
