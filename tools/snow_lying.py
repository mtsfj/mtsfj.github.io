"""The snow lying on the street (street.js SNOWL, only on a snow day): its shapes from generated drafts, brought down to the
painting.

    python3 tools/snow_lying.py                  rebuilds assets/snow_lying.webp from tools/src/edits/snow_* (no call) and
                                                 rewrites street.js's SNOWL_D line (its tiles, its lights' hues, its lips)
    python3 tools/snow_lying.py --ask CROP       asks the image service for one crop's draft (the balance checked first:
                                                 SNOW_FLOOR, default 1.5 $; the key from the environment, never written)
    python3 tools/snow_lying.py --preview DIR    writes DIR/snow_pasted.png: the snow as kept, pasted on the 14 h input

Bringing a draft down: registered on its input (scale and shift from the edges outside the snow; residual reported), the
answer's pixels averaged to the scene's, the snow kept where the draft lightened the painting on a face that holds it (RULES:
the survey's no-boxes, the height over the sky, never the never-touch boxes), thinned to its real thickness on the far faces,
its tones a few families a crop (the ground's three drafts one surface: colours matched on their overlaps, seams where they
agree); under the comps: none behind their glass, over them on the rails and sills they paint (alpha 253).
The drafts: the street at 14 h (tools/src/edits/snow_in14.webp: reduced motion, every light on, no snow), cut into the crops
below, each scaled by nearest neighbour to the answer's size (snow_<crop>_in.webp) and sent with the shared style text and
the crop's own list (snow_style.txt + snow_<crop>_prompt.txt); the answer kept as snow_<crop>_draft.webp. Physics, survey and
plan: the day's check (thickness by exposure and slope, NRC CBD-193 and ASCE 7 Cs; what stays bare; the ground's snow on a
quiet unsalted side street, as Tokyo's on 6/1/2022 and 5/2/2024)."""
import base64, io, json, os, sys, urllib.request
import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EDITS = os.path.join(ROOT, 'tools', 'src', 'edits')
MODEL = 'openai/gpt-5.4-image-2'
IW, IH = 1456, 816

# crop: scene box (x0, y0, x1, y1), the answer's size (w, h)
CROPS = {
    'eaves': ((0, 0, 392, 588), (1024, 1536)),
    'oden': ((320, 330, 740, 610), (1536, 1024)),
    'cherry': ((740, 40, 1020, 460), (1024, 1536)),
    'centre': ((736, 420, 1016, 700), (1024, 1024)),
    'rtop': ((1016, 0, 1236, 330), (1024, 1536)),
    'atop': ((1236, 0, 1456, 330), (1024, 1536)),
    'ramen': ((1016, 300, 1456, 593), (1536, 1024)),
    'groundL': ((0, 470, 520, 817), (1536, 1024)),
    'groundM': ((468, 470, 988, 817), (1536, 1024)),
    'groundR': ((936, 470, 1456, 817), (1536, 1024)),
}


def load(p):
    return np.asarray(Image.open(p).convert('RGBA')).astype(np.float64)


def save(a, p, mode='RGBA'):
    Image.fromarray(np.clip(np.round(a), 0, 255).astype(np.uint8), mode).save(p, 'WEBP', lossless=True, quality=100, method=6, exact=True)


def crop_input(name):
    """The crop of the 14 h street, scaled by nearest neighbour to the answer's size."""
    (x0, y0, x1, y1), size = CROPS[name]
    im = Image.open(os.path.join(EDITS, 'snow_in14.webp')).convert('RGB')
    pad = Image.new('RGB', (IW, IH + 8)); pad.paste(im, (0, 0))      # (the ground crops run one row past the frame: its last row again)
    pad.paste(im.crop((0, IH - 1, IW, IH)).resize((IW, 8)), (0, IH))
    return pad.crop((x0, y0, x1, y1)).resize(size, Image.NEAREST)


def credits():
    req = urllib.request.Request('https://openrouter.ai/api/v1/credits', headers={'Authorization': 'Bearer ' + api_key()})
    d = json.loads(urllib.request.urlopen(req, timeout=60).read())['data']
    return d['total_credits'] - d['total_usage']


def api_key():
    k = os.environ.get('OPENROUTER_API_KEY')
    if k: return k
    p = os.path.expanduser('~/.config/openrouter/key')
    return open(p).read().strip() if os.path.exists(p) else 'proxy-injected'


def ask(name, floor):
    """One draft: its input and prompt written to tools/src/edits, the balance checked, the answer saved."""
    (_, size) = CROPS[name]
    inp = crop_input(name); inp.save(os.path.join(EDITS, f'snow_{name}_in.webp'), 'WEBP', lossless=True, quality=100, method=6)
    style = open(os.path.join(EDITS, 'snow_style.txt')).read().strip()
    own = open(os.path.join(EDITS, f'snow_{name}_prompt.txt')).read().strip()
    bal = credits()
    if bal < floor:
        sys.exit(f'balance {bal:.3f} $ under the floor {floor} $: no call')
    buf = io.BytesIO(); inp.save(buf, 'PNG')
    ar = '1:1' if size[0] == size[1] else ('3:2' if size[0] > size[1] else '2:3')
    body = {'model': MODEL, 'prompt': style + '\n\n' + own, 'aspect_ratio': ar, 'quality': 'high', 'n': 1, 'output_format': 'png',
            'input_references': [{'type': 'image_url', 'image_url': {'url': 'data:image/png;base64,' + base64.b64encode(buf.getvalue()).decode()}}]}
    req = urllib.request.Request('https://openrouter.ai/api/v1/images', data=json.dumps(body).encode(),
                                 headers={'Authorization': 'Bearer ' + api_key(), 'Content-Type': 'application/json'})
    try:
        d = json.loads(urllib.request.urlopen(req, timeout=900).read())
    except urllib.error.HTTPError as e:
        sys.exit(f'{name}: refused, {e.code}: {e.read()[:400]!r}; balance after {credits():.3f} $')
    im = Image.open(io.BytesIO(base64.b64decode(d['data'][0]['b64_json']))).convert('RGB')
    im.save(os.path.join(EDITS, f'snow_{name}_draft.webp'), 'WEBP', lossless=True, quality=100, method=6)
    after = credits()
    print(f'{name}: answer {im.size}, cost {d.get("usage", {}).get("cost")} $, balance {bal:.3f} -> {after:.3f} $')


# ---- bringing a draft down ----
def luma(a):
    return a[..., 0] * 0.299 + a[..., 1] * 0.587 + a[..., 2] * 0.114


def _grad(l):
    gx = np.zeros_like(l); gy = np.zeros_like(l)
    gx[:, 1:-1] = l[:, 2:] - l[:, :-2]; gy[1:-1] = l[2:] - l[:-2]
    return np.hypot(gx, gy)


def register(name):
    """The draft laid back on its input: the small scale and shift (answer px) that best match the painting's edges outside
    what the draft lightened (the snow). Returns the warped draft (answer size, RGB float), the transform and its score."""
    from numpy.fft import rfft2, irfft2
    inp = np.asarray(Image.open(os.path.join(EDITS, f'snow_{name}_in.webp')).convert('RGB')).astype(float)
    dim = Image.open(os.path.join(EDITS, f'snow_{name}_draft.webp')).convert('RGB')
    H, W = inp.shape[:2]
    if dim.size != (W, H): dim = dim.resize((W, H), Image.LANCZOS)
    li = luma(inp)
    best = None
    for s in (0.985, 0.99, 0.995, 1.0, 1.005, 1.01, 1.015):
        # (scale about the centre: answer px u = s (x - c) + c)
        cx, cy = W / 2, H / 2
        wd = dim.transform((W, H), Image.AFFINE, (1 / s, 0, cx - cx / s, 0, 1 / s, cy - cy / s), Image.BILINEAR)
        d = np.asarray(wd).astype(float); ld = luma(d)
        keep = (ld - li) < 25                                             # (not the snow)
        gi = _grad(li) * keep; gd = _grad(ld) * keep
        gi -= gi.mean(); gd -= gd.mean()
        c = irfft2(rfft2(gi) * np.conj(rfft2(gd)), s=gi.shape)
        R = 14
        sub = np.concatenate([np.concatenate([c[-R:, -R:], c[-R:, :R + 1]], 1), np.concatenate([c[:R + 1, -R:], c[:R + 1, :R + 1]], 1)], 0)
        iy, ix = np.unravel_index(np.argmax(sub), sub.shape); dy, dx = iy - R, ix - R
        sc = sub[iy, ix] / (np.sqrt((gi ** 2).sum() * (gd ** 2).sum()) + 1e-9)
        if best is None or sc > best[0]: best = (sc, s, dx, dy, wd)
    sc, s, dx, dy, wd = best
    d = np.asarray(wd).astype(float)
    d = np.roll(d, (dy, dx), (0, 1))                                    # (the edges held: the rolled-in rows are the draft's own edge)
    if dy > 0: d[:dy] = d[dy:dy + 1]
    if dy < 0: d[dy:] = d[dy - 1:dy]
    if dx > 0: d[:, :dx] = d[:, dx:dx + 1]
    if dx < 0: d[:, dx:] = d[:, dx - 1:dx]
    return d, dict(scale=s, dx=int(dx), dy=int(dy), score=round(float(sc), 3))


def down(a, size):
    """Area mean to the scene's pixels (each the mean of the answer's pixels it covers)."""
    return np.asarray(Image.fromarray(np.clip(np.round(a), 0, 255).astype(np.uint8)).resize(size, Image.BOX)).astype(float)


def painting(name):
    (x0, y0, x1, y1), _ = CROPS[name]
    im = np.asarray(Image.open(os.path.join(EDITS, 'snow_in14.webp')).convert('RGB')).astype(float)
    pad = np.concatenate([im, np.repeat(im[-1:], 8, 0)], 0)
    return pad[y0:y1, x0:x1]


# ---- what is kept of each draft ----
# never touched (brief, check §1.5): his study window and its sill, Naruto's terrace, window, balcony and end windows, the
# giant screen with its frame (scene boxes x0, y0, x1, y1)
NEVER = {'study': (500, 488, 609, 567), 'naruto_terrace': (1118, 24, 1254, 162), 'naruto_window': (1144, 52, 1292, 334),
         'naruto_end': (1294, 112, 1430, 196), 'naruto_tall': (1078, 285, 1114, 429), 'screen': (231, 407, 338, 549)}
# per crop: T the lightening (luma levels) that marks the snow; no: boxes the survey says NO to (sheltered, lit, vertical);
# up: how far snow may rise over the sky above its support (px); k: tone families
RULES = {
    'eaves': dict(T=30, up=11, k=6, no=[(0, 470, 140, 590), (140, 490, 232, 590), (300, 575, 392, 590),
                                        (184, 49, 197, 56)]),                       # (a speck off the gutter's end: it floats)
    'oden': dict(T=30, up=8, k=6, no=[(440, 548, 600, 640), (330, 545, 440, 640)],
                 thin=[((488, 400, 615, 470), 3, 'all')]),                                       # (the study building's roof: 30 px/m)
    'cherry': dict(T=26, up=8, k=6, no=[(843, 153, 921, 190), (1010, 72, 1020, 108)], thin=[((740, 40, 1020, 470), 2, 'tree')]),   # (its clusters: 21 px/m)
    'centre': dict(T=30, up=6, k=6, no=[(846, 445, 903, 503), (800, 600, 930, 700), (776, 596, 788, 610), (995, 550, 1003, 650)],   # (a lit pane, moved; B's window frame)
                   thin=[((748, 420, 840, 600), 2, 'all'), ((840, 420, 946, 600), 3, 'all')]),     # (the back house, the Centre: 24-28 px/m)
    'rtop': dict(T=30, up=10, k=6, no=[(1020, 72, 1024, 108)]),                 # (down the pole's side, under its cap)
    'atop': dict(T=30, up=12, k=6, no=[]),
    'ramen': dict(T=30, up=12, k=7, no=[(1110, 300, 1280, 326), [(1110, 326), (1236, 326), (1236, 470), (1110, 470)],   # (its sign box, sheltered by the balcony)
                                        [(1296, 394), (1456, 365), (1456, 470), (1296, 470)], (1090, 470, 1300, 600)]),   # (the GAME sign under the gutter's edge; the shop's front)
    'groundL': dict(T=30, L=82, up=4, k=6, no=[]),
    'groundM': dict(T=30, L=82, up=4, k=6, no=[]),
    'groundR': dict(T=30, L=82, up=4, k=6, no=[]),
}


def ground_mask():
    """The street's ground: the pixels the wet pass treats as ground (wet.webp's R, rows 600-816)."""
    w = np.asarray(Image.open(os.path.join(ROOT, 'assets', 'wet.webp')).convert('RGB')).astype(float)
    g = np.zeros((IH, IW), bool); g[600:] = w[..., 0] > 0.5
    return g


def owner():
    """Which crop's snow is kept at each scene pixel (seams on sky or plain wall; the ground split at x 494 and 962)."""
    o = np.full((IH, IW), '', object)
    def put(n, x0, y0, x1, y1): o[y0:y1, x0:x1] = n
    put('eaves', 0, 0, 392, 600)
    put('oden', 392, 300, 740, 640); put('oden', 330, 395, 392, 548)          # (the oden's tree, both sides of x 392)
    put('cherry', 740, 0, 1020, 460); put('centre', 740, 460, 1020, 700)
    put('rtop', 1020, 0, 1236, 330); put('atop', 1236, 0, 1456, 300)
    put('ramen', 1020, 330, 1456, 640); put('ramen', 1236, 300, 1456, 330)
    g = ground_mask(); xx = np.arange(IW)[None, :].repeat(IH, 0)
    o[g & (xx < 494)] = 'groundL'; o[g & (xx >= 494) & (xx < 962)] = 'groundM'; o[g & (xx >= 962)] = 'groundR'
    return o


def support_mask():
    """What snow can rest on: the street layer's own pixels and the cherry's (the far planes and the sky cannot hold it)."""
    city = np.asarray(Image.open(os.path.join(ROOT, 'assets', 'layer_city_off.webp')).convert('RGBA'))[..., 3] > 0
    nf = np.asarray(Image.open(os.path.join(ROOT, 'assets', 'night_far.webp')).convert('RGB'))[..., 0]
    tree = np.zeros((IH, IW), bool)
    ft = np.asarray(Image.open(os.path.join(ROOT, 'assets', 'fuji_tree.webp')).convert('RGBA'))[..., 3] > 0
    tree[66:66 + 640, 376:376 + 640] = ft[:min(640, IH - 66)]
    far = (nf > 60) & (nf < 200)                                            # (night_far: 80 the sky, 160 the mountain in the street layer)
    return (city & ~far) | tree, tree


def thin(m, Dd, zone, t, kind, x0, y0, sup, S):
    """Real thickness where the draft overdid it (far surfaces: check.md 1.6): each column's run of snow in the zone kept
    t px tall, its colours resampled top to bottom (its lit top, its shaded lip), on what it rests on: lowered past any
    air under it ('tree': only the runs that rest on the far tree, not on a building)."""
    a0, b0, a1, b1 = zone; H, W = m.shape
    m = m.copy(); Dd = Dd.copy()
    tree = S['tree'][y0:y0 + H, x0:x0 + W] if 'tree' in S else np.zeros_like(m)
    for x in range(max(0, a0 - x0), min(W, a1 - x0)):
        y = max(0, b0 - y0); ye = min(H, b1 - y0)
        while y < ye:
            if not m[y, x]: y += 1; continue
            r0 = y
            while y < ye and m[y, x]: y += 1
            r1 = y - 1; h = r1 - r0 + 1
            if h <= t: continue
            if kind == 'tree' and not (r1 + 1 < H and tree[r1 + 1, x]): continue
            cols = Dd[[r0 + int(round(i * (h - 1) / max(t - 1, 1))) for i in range(t)], x].copy()
            n0 = r0
            while n0 + t <= r1 and not sup[n0 + t, x]: n0 += 1             # (no air between the cap and its surface)
            m[r0:r1 + 1, x] = False; m[n0:n0 + t, x] = True; Dd[n0:n0 + t, x] = cols
    return m, Dd


def extract(name, S=None):
    """The snow of one crop, in scene px: (mask, colours) over the whole scene, and the registration's numbers."""
    (x0, y0, x1, y1), _ = CROPS[name]; R = RULES[name]
    d, info = register(name)
    Dd = down(d, (x1 - x0, y1 - y0)); P = painting(name)
    h = min(y1, IH) - y0; Dd, P = Dd[:h], P[:h]
    ld, ch = luma(Dd), Dd.max(2) - Dd.min(2)
    m = (ld - luma(P)) >= R['T']
    if name.startswith('ground'):                                       # (the ground: the draft's own white, wherever it is not a rut,
        from scipy import ndimage as nd0                                # a footprint's wet bottom or a light's reflection in the water;
        w = (ld >= R['L']) | m                                          # its warm-lit snow kept where snow surrounds it, not a
        m = w & (ch <= 70)                                              # reflection in a rut)
        wl, wn = nd0.label(w & (ch > 70), np.ones((3, 3)))              # (each warm patch kept when snow rings it, not the rut's dark)
        if wn:
            ring = nd0.binary_dilation(wl > 0, np.ones((5, 5))) & ~(wl > 0)
            near = nd0.grey_dilation(wl, size=(5, 5)) * ring
            tot = nd0.sum(np.ones_like(m), near, range(1, wn + 1)); sn = nd0.sum(m, near, range(1, wn + 1))
            ok = np.zeros(wn + 1, bool); ok[1:] = sn >= 0.5 * np.maximum(tot, 1)
            m |= ok[wl]
        m = nd0.median_filter(m.astype(np.uint8), 3).astype(bool) | (m & nd0.binary_erosion(m, np.ones((2, 2))))
    own = (S['own'][y0:y0 + h, x0:x1] == name)
    m &= own
    for bx in list(NEVER.values()) + R['no']:
        if isinstance(bx, list):                                        # (a polygon, scene px: a face that is not square to the frame)
            from PIL import ImageDraw
            pm = Image.new('L', (x1 - x0, h), 0); ImageDraw.Draw(pm).polygon([(px - x0, py - y0) for px, py in bx], fill=1)
            m &= ~np.asarray(pm, bool)
        else:
            a0, b0, a1, b1 = bx; m[max(0, b0 - y0):max(0, b1 - y0), max(0, a0 - x0):max(0, a1 - x0)] = False
    sup = S['sup'][y0:y0 + h, x0:x1]
    # over the sky, the snow rises at most `up` px above the support below it (in its column): no floating flakes
    below = np.full(sup.shape, 10 ** 6)
    nxt = np.full(sup.shape[1], 10 ** 6)
    for y in range(h - 1, -1, -1):
        nxt = np.where(sup[y], y, nxt); below[y] = nxt - y
    m &= sup | (below <= R['up'])
    from scipy import ndimage as nd
    lab, n = nd.label(m, np.ones((3, 3)))
    if n:
        sz = nd.sum(np.ones_like(m), lab, range(1, n + 1))
        touch = nd.maximum(nd.binary_dilation(sup, np.ones((3, 3))) & m, lab, range(1, n + 1))
        keep = np.zeros(n + 1, bool); keep[1:] = (sz >= 4) & (touch > 0)
        m = keep[lab]
    holes = nd.binary_fill_holes(m) & ~m
    hl, hn = nd.label(holes)
    if hn:
        hs = nd.sum(np.ones_like(holes), hl, range(1, hn + 1)); small = np.zeros(hn + 1, bool); small[1:] = hs < 4
        m |= small[hl]
    for zone, t, kind in R.get('thin', []):
        m, Dd = thin(m, Dd, zone, t, kind, x0, y0, sup, S)
    resid = float(np.abs(Dd - P)[~m & own].mean()) if (~m & own).any() else 0.0
    info.update(resid=round(resid, 2), px=int(m.sum()))
    M = np.zeros((IH, IW), bool); C = np.zeros((IH, IW, 3))
    M[y0:y0 + h, x0:x1] = m; C[y0:y0 + h, x0:x1] = Dd
    return M, C, info


# ---- tones, light, the asset ----
# the lights a snow pixel can take (street.js SNOWL.src, same order): the ground's from the street's ground-light layers
# (GL, assets/gl_*.webp: what each source adds to the ground alone), the rest by the survey's light column. 1-7 may also be a
# pixel's second source (3 bits)
SOURCES = ['', 'lamp', 'oden', 'z7_vending', 'win_z4_shop', 'win_z7_shop', 'z4_emblem', 'win_z9_lantern',
           'ramen', 'win_z1_warm', 'dojo', 'z7_dagsign', 'win_z7_up', 'win_c_top', 'win_z1_top', 'win_dojo', 'win_z9_window',
           'win_b_shop', 'ramen_neon', 'game_cyan', 'game_pink']
# above the ground, each surface's own light (scene box, source), the first that holds a pixel wins (survey, "its light")
SRC_BOXES = [((955, 282, 1010, 302), ''), ((760, 545, 880, 553), ''), ((760, 560, 880, 570), ''), ((0, 440, 140, 478), 'dojo'), ((125, 450, 236, 492), 'z7_dagsign'), ((205, 318, 335, 382), 'win_z7_up'),
             ((44, 58, 96, 112), 'win_dojo'), ((294, 530, 392, 582), 'z7_vending'), ((440, 455, 575, 552), 'oden'),
             ((330, 470, 440, 552), 'oden'), ((952, 250, 1022, 322), 'win_z1_top'), ((1084, 212, 1142, 264), 'win_c_top'),
             ((1076, 425, 1124, 462), 'ramen_neon'), ((1236, 262, 1330, 420), 'ramen_neon'), ((1330, 262, 1372, 420), 'game_cyan'),
             ((1372, 262, 1456, 420), 'game_pink'), ((766, 550, 842, 580), 'win_z9_lantern'), ((800, 520, 870, 545), 'win_z9_window'),
             ((832, 585, 940, 612), 'win_z4_shop'), ((950, 636, 1026, 700), 'win_b_shop')]
# where each source's colour is read in the 14 h painting (its brightest tenth)
HUE_BOXES = {'z7_dagsign': (140, 490, 228, 535), 'win_z7_up': (222, 200, 305, 370), 'win_c_top': (1080, 130, 1108, 250),
             'win_z1_top': (966, 230, 1004, 360), 'win_dojo': (53, 67, 83, 98), 'win_z9_window': (806, 499, 859, 530),
             'win_b_shop': (952, 552, 1002, 660), 'ramen_neon': (1125, 330, 1275, 420), 'game_cyan': (1325, 395, 1375, 445),
             'game_pink': (1380, 375, 1450, 430)}
# (B's balcony rail, the back house's rail and eave over the lantern: lit from above, not by the glass or the lantern under them)
LEAN = (1236, 262, 1456, 420)   # the lean-to over the ramen and the arcade: its snow under the sky, the signs' light on its lip
RR_MIN = 0.5        # a surface's own light: at most half its snow's brightness in the 14 h drafts (the sky lights the rest)
UG = 1.6            # snow under a light: the light the street's ground-light layer adds to the wet asphalt, times this (display space)
GLD = 0.75          # the drafts' own: their ground snow lifts by 0.75 of that layer's light (median luma by bins of it), taken off


def gl_layers():
    """The street's ground-light layers as street.js lists them: name -> (scene RGB light, its box)."""
    import re
    js = open(os.path.join(ROOT, 'assets', 'street.js')).read()
    out = {}
    for m in re.finditer(r"\{ src: '(\w+)', url: '(assets/gl_\w+\.webp)\?v=\d+', box: \[(\d+), (\d+), (\d+), (\d+)\]", js):
        n, url = m.group(1), m.group(2); x, y, w, h = map(int, m.group(3, 4, 5, 6))
        a = load(os.path.join(ROOT, url)); E = np.zeros((IH, IW, 3))
        E[y:y + h, x:x + w] += a[:IH - y, :, :3] * a[:IH - y, :, 3:] / 255.0
        n = 'ramen' if n == 'ramen_wet' else n
        out[n] = out.get(n, 0) + E
    return out


def kmeans(X, k, it=16):
    L = luma(X); c = np.array([X[(L >= np.percentile(L, q0)) & (L <= np.percentile(L, q1))].mean(0)
                               for q0, q1 in zip(np.linspace(0, 100, k + 1)[:-1], np.linspace(0, 100, k + 1)[1:])])
    for _ in range(it):
        lab = ((X[:, None, :] - c[None]) ** 2).sum(2).argmin(1)
        for j in range(k):
            if (lab == j).any(): c[j] = X[lab == j].mean(0)
    return c, ((X[:, None, :] - c[None]) ** 2).sum(2).argmin(1)


def mode3(q, k, it=2):
    """No lone pixel: a snow pixel whose family no 8-neighbour shares takes its neighbours' commonest family."""
    from scipy import ndimage as nd
    for _ in range(it):
        cnt = np.stack([nd.uniform_filter((q == j).astype(float), 3) * 9 for j in range(k)], 0)
        own = np.take_along_axis(cnt, np.clip(q, 0, k - 1)[None], 0)[0]
        lone = (q >= 0) & (own < 1.5)
        q = np.where(lone, cnt.argmax(0), q)
    return q


def seams(raw, g, infos):
    """The ground's three drafts as one: each side draft's colours matched to the middle one's on their overlap (the same
    snow, the model's white balance aside), then a seam down each overlap where the two agree best (a path, one column at
    most a row), each pixel kept from the draft on its side."""
    mL, cL = raw['groundL']; mM, cM = raw['groundM']; mR, cR = raw['groundR']
    for side, (ms, cs), band in (('groundL', (mL, cL), (468, 520)), ('groundR', (mR, cR), (936, 988))):
        both = ms & mM
        both[:, :band[0]] = False; both[:, band[1]:] = False
        a, b = cs[both], cM[both]
        sd = np.clip(b.std(0) / np.maximum(a.std(0), 1e-3), 0.8, 1.25)
        cs[ms] = (cs[ms] - a.mean(0)) * sd + b.mean(0)
        infos[side]['match'] = [round(float(v), 1) for v in (b.mean(0) - a.mean(0))]
    cut = {}
    for side, (ms, cs), (c0, c1) in (('L', (mL, cL), (468, 520)), ('R', (mR, cR), (936, 988))):
        cost = np.where(ms[:, c0:c1] & mM[:, c0:c1], np.abs(cs[:, c0:c1] - cM[:, c0:c1]).sum(2),
                        np.where(ms[:, c0:c1] ^ mM[:, c0:c1], 90.0, 0.0))
        cost[~g[:, c0:c1]] = 0
        rows = range(600, IH); W = c1 - c0
        acc = cost[600].copy(); back = []
        for y in list(rows)[1:]:
            pad = np.concatenate([[1e9], acc, [1e9]]); st = np.stack([pad[:-2], pad[1:-1], pad[2:]], 0)
            k = st.argmin(0); back.append(k - 1); acc = st.min(0) + cost[y]
        x = int(acc.argmin()); path = [x]
        for k in reversed(back): x = int(np.clip(x + k[x], 0, W - 1)); path.append(x)
        cut[side] = np.array(path[::-1]) + c0
    xx = np.arange(IW)[None, :]
    yy = np.arange(600, IH)
    sl = np.zeros((IH, IW), bool); sr = np.zeros((IH, IW), bool)
    sl[600:] = xx < cut['L'][:, None]; sr[600:] = xx >= cut['R'][:, None]
    sm = ~sl & ~sr; sm[:600] = False
    for n, keep in (('groundL', sl), ('groundM', sm), ('groundR', sr)):
        m, c = raw[n]; raw[n] = (m & keep & g, c)
        infos[n]['px'] = int(raw[n][0].sum())
    infos['groundM']['seams'] = [int(cut['L'].min()), int(cut['L'].max()), int(cut['R'].min()), int(cut['R'].max())]


def comp_cover():
    """Where the street's comps (its lit windows, signs, machines: street.js ASSETS.comps) have pixels: those drawn at 0.6
    (zones 9 and 5, the Centre's and B's shops: glass), and the rest, at 1.1."""
    import re
    js = open(os.path.join(ROOT, 'assets', 'street.js')).read()
    comps = json.loads(re.search(r'const ASSETS = (\{.*?\});', js).group(1))['comps']
    lo = np.zeros((IH, IW), bool); hi = np.zeros((IH, IW), bool)
    for n, c in comps.items():
        p = os.path.join(ROOT, c['src'].split('?')[0])
        if not os.path.exists(p): continue
        x, y, w, h = c['x'], c['y'], c['w'], c['h']
        al = np.asarray(Image.open(p).convert('RGBA').getchannel('A'))
        if al.shape[1] % w == 0 and al.shape[0] == h:                   # (an atlas: its frames side by side, any of them shown)
            al = al.reshape(h, al.shape[1] // w, w).max(1)
        else:
            al = np.asarray(Image.fromarray(al).resize((w, h), Image.NEAREST))
        a = al[:IH - y] > 0
        low = n.startswith('win_z9') or n.startswith('z5_') or n in ('win_z4_shop', 'win_b_shop')
        (lo if low else hi)[y:y + h, x:x + w] |= a
    return lo, hi


def streaks(M, G):
    """Snow standing in a thin upright line (a frame's side, a pipe's, a pole's: a draft's edge a pixel off): none holds there."""
    from scipy import ndimage as nd
    up = M & ~G; w = np.zeros((IH, IW), int)
    for y in range(IH):
        d = np.diff(np.r_[0, up[y].astype(int), 0]); s, e = np.nonzero(d == 1)[0], np.nonzero(d == -1)[0]
        for a, b in zip(s, e): w[y, a:b] = b - a
    th = up & (w <= 3)
    lab, n = nd.label(th, np.ones((3, 3))); out = np.zeros((IH, IW), bool)
    for i, s in enumerate(nd.find_objects(lab)):
        h, wd = s[0].stop - s[0].start, s[1].stop - s[1].start
        if h >= 6 and wd <= 4 and h >= 2 * wd: out[s] |= lab[s] == i + 1
    return out


def build(names=None, verbose=True):
    """All the crops brought down, their tones, their light; returns the scene arrays (cover, colour, sources)."""
    from scipy import ndimage as nd
    own = owner(); sup, tree = support_mask(); St = {'own': own, 'sup': sup, 'tree': tree}
    M = np.zeros((IH, IW), bool); C = np.zeros((IH, IW, 3)); G = np.zeros((IH, IW), bool); infos = {}
    names = names or [n for n in CROPS if os.path.exists(os.path.join(EDITS, f'snow_{n}_draft.webp'))]
    raw = {}
    g = ground_mask()
    for n in names:
        S = St
        if n.startswith('ground'):                                      # (a ground crop: all the ground it covers, the seams below)
            (x0, y0, x1, y1), _ = CROPS[n]; o2 = own.copy(); box = np.zeros((IH, IW), bool); box[y0:y1, x0:x1] = True
            o2[g & box] = n; S = {'own': o2, 'sup': sup, 'tree': tree}
        m, c, info = extract(n, S); infos[n] = info; raw[n] = (m, c)
        if verbose: print(n, info)
    gn = [n for n in ('groundL', 'groundM', 'groundR') if n in raw]
    if len(gn) == 3: seams(raw, g, infos)
    # tones: a few families per crop (the ground's three crops pooled: no seam between them), each pixel its family's colour
    groups = [[n] for n in names if not n.startswith('ground')] + [[n for n in names if n.startswith('ground')]]
    for grp in groups:
        if not grp: continue
        mm = np.zeros((IH, IW), bool); cc = np.zeros((IH, IW, 3))
        for n in grp: mm |= raw[n][0]; cc[raw[n][0]] = raw[n][1][raw[n][0]]
        if not mm.any(): continue
        k = RULES[grp[0]]['k'] + (2 if grp[0].startswith('ground') else 0)
        X = cc[mm]
        if grp[0].startswith('ground'):                                 # (the ground's tones from its sky-lit snow only: the lights'
            X = X - GLD * sum(gl_layers().values())[mm]                 # lift taken off (the street adds it by hour, light(): UG); the
            neu = (X.max(1) - X.min(1)) <= 70                           # families from the neutral snow, a still-tinted pixel takes
            cen, _ = kmeans(X[neu], k)                                  # the family of its luma)
            lab = ((X[:, None, :] - cen[None]) ** 2).sum(2).argmin(1)
            lab[~neu] = np.abs(luma(X[~neu])[:, None] - luma(cen)[None]).argmin(1)
        else:
            cen, lab = kmeans(X, k)
            dark = (cen[:, 0] - cen[:, 2] > 25) & (luma(cen) < 120)      # (a dark warm family: a lit pane's or a frame's, moved by
            if dark.any():                                              # a draft that sits loose (the centre's): no snow's colour)
                keep = ~dark[lab]; ys, xs = np.nonzero(mm); mm[ys[~keep], xs[~keep]] = False
                X = X[keep]; lab = lab[keep]
        q = np.zeros((IH, IW), int) - 1; q[mm] = lab
        q = mode3(q, len(cen))
        M |= mm; C[mm] = cen[q[mm]]
        if grp[0].startswith('ground'): G |= mm
    # under the comps: none behind the glass drawn at 0.6 (its snow there was the draft's, on the panes), none on the ground
    # under a machine; over the 1.1 comps' frames (a rail, a sill, a ledge they paint too), drawn over them (H, 1.1005)
    lo, hi = comp_cover()
    rm = M & (lo | (hi & G))
    M &= ~rm; G &= M
    st = streaks(M, G); M &= ~st; G &= M
    H = M & hi & ~G
    infos['comps'] = {'removed': int(rm.sum()), 'over': int(H.sum()), 'streaks': int(st.sum())}
    if verbose: print('comps', infos['comps'])
    return M, C, G, H, infos


def light(M, C, G):
    """Each snow pixel's base (lit by the sky alone) and its local lights: up to two sources and how much of each."""
    from scipy import ndimage as nd
    base = C.copy(); s1 = np.zeros((IH, IW), int); s2 = np.zeros((IH, IW), int); I1 = np.zeros((IH, IW)); I2 = np.zeros((IH, IW))
    # the ground: the draft's snow is the sky's; each ground-light layer adds its light, times UG; the two strongest kept
    E = gl_layers(); names = [n for n in E if n in SOURCES]
    lum = np.stack([luma(E[n]) for n in names], 0)
    order = np.argsort(-lum, 0)
    a, b = order[0], order[1]
    la = np.take_along_axis(lum, a[None], 0)[0]; lb = np.take_along_axis(lum, b[None], 0)[0]
    ia = np.array([SOURCES.index(n) for n in names])[a]; ib = np.array([SOURCES.index(n) for n in names])[b]
    g = G & (la > 0.4)
    s1[g] = ia[g]; I1[g] = la[g]
    ok2 = g & (lb > 0.4) & (ib <= 7)
    s2[ok2] = ib[ok2]; I2[ok2] = lb[ok2]
    # above it: the surface's own light, by the ratio of the street with its power out to the lit street under the snow's
    # support (the first non-snow pixel below it, low-passed): what that light adds is taken off the base
    lit = np.asarray(Image.open(os.path.join(EDITS, 'snow_in14.webp')).convert('RGB')).astype(float)
    unl = load(os.path.join(ROOT, 'assets', 'street_unlit.webp'))
    r = np.clip((unl[..., :3] + 4) / (lit + 4), 0.15, 1.0)
    r = np.stack([nd.uniform_filter(r[..., i], 3) for i in range(3)], -1)
    up = M & ~G
    ys, xs = np.nonzero(up)
    sy = ys.copy()
    for k in range(1, 18):                                              # (its support: the first non-snow pixel under it)
        yy = np.minimum(ys + k, IH - 1); free = ~M[yy, xs] & (sy == ys)
        sy[free] = yy[free]
    rr = np.maximum(r[sy, xs], RR_MIN)
    hue = source_hues()
    hv = np.array([[1.0, 1.0, 1.0]] + [hue[n] for n in SOURCES[1:]])
    srcmap = np.zeros((IH, IW), int)
    for (x0, y0, x1, y1), n in reversed(SRC_BOXES): srcmap[y0:y1, x0:x1] = SOURCES.index(n)
    sid = srcmap[ys, xs]

    def give(c, frac, i):
        """What a light took off a snow colour, given back in its own colour only (the 14 h street then shows the draft's
        colour exactly): its luma t (the most of its colour that fits in what it took) and the base under it."""
        f = frac if frac.ndim == 2 else frac[:, None]                   # (per channel, or one share for all three)
        h = hv[i]; t = np.maximum(np.min(c * f / np.maximum(h, 1e-3), axis=1), 0.0)
        return c - t[:, None] * h, t

    has = sid > 0
    b, t = give(C[ys[has], xs[has]], 1 - rr[has], sid[has])
    base[ys[has], xs[has]] = b
    s1[ys[has], xs[has]] = sid[has]
    I1[ys[has], xs[has]] = t / UG
    # the lean-to: the signs hang under its edge, they light its lip (3 px) and not its top (the support's own colour, the
    # pink letters, the cyan invader, would tint the base: box by box it went green)
    x0, y0, x1, y1 = LEAN
    inl = (xs >= x0) & (xs < x1) & (ys >= y0) & (ys < y1)
    lip = inl & (sy > ys) & (sy - ys <= 3) & (ys >= 340)
    top = inl & ~lip
    base[ys[top], xs[top]] = C[ys[top], xs[top]]; s1[ys[top], xs[top]] = 0; I1[ys[top], xs[top]] = 0
    rl = np.clip((luma(unl[sy[lip], xs[lip], :3]) + 4) / (luma(lit[sy[lip], xs[lip]]) + 4), 0.5, 1.0)
    si = np.where(xs[lip] < 1300, SOURCES.index('ramen_neon'), SOURCES.index('game_pink'))
    b, t = give(C[ys[lip], xs[lip]], 1 - rl, si)
    base[ys[lip], xs[lip]] = b; s1[ys[lip], xs[lip]] = si; I1[ys[lip], xs[lip]] = t / UG
    return base, s1, s2, np.clip(np.round(I1), 0, 255), np.clip(np.round(I2), 0, 255)


def source_hues():
    """Each source's colour, its luma 1: the ground-light layers' own; the others read on the 14 h painting."""
    out = {}
    for n, E in gl_layers().items():
        w = luma(E); c = (E * w[..., None]).sum((0, 1)) / max(w.sum(), 1e-9); out[n] = c / max(luma(c), 1e-9)
    lit = np.asarray(Image.open(os.path.join(EDITS, 'snow_in14.webp')).convert('RGB')).astype(float)
    for n, (x0, y0, x1, y1) in HUE_BOXES.items():
        a = lit[y0:y1, x0:x1].reshape(-1, 3); L = luma(a); c = a[L >= np.percentile(L, 90)].mean(0); out[n] = c / max(luma(c), 1e-9)
    for n in SOURCES[1:]:
        out.setdefault(n, np.array([1.0, 1.0, 1.0]))
    return {n: [round(float(v), 3) for v in out[n]] for n in SOURCES[1:]}


def runs(mask, T=16):
    """The 16 px tiles that hold snow, row by row: [row, first, count, ...] (street.js draws only those)."""
    H, W = (IH + T - 1) // T, (IW + T - 1) // T
    t = np.zeros((H, W), bool)
    ys, xs = np.nonzero(mask); t[ys // T, xs // T] = True
    out = []
    for r in range(H):
        c = 0
        while c < W:
            if t[r, c]:
                s = c
                while c < W and t[r, c]: c += 1
                out += [r, s, c - s]
            else: c += 1
    return out


# where a clump can slide off in a gust (street.js SNOWL's puffs): the lips of the near eaves, trees, sills and caps
LIP_BOXES = [(0, 0, 392, 470), (330, 395, 470, 545), (1020, 0, 1236, 330), (1236, 150, 1456, 412)]
LIP_TREE = (760, 60, 940, 430)      # (the cherry's crown, the lamp's head and B's wall left out)


def lips(M, G, n=24, gap=28):
    """Up to n lips (scene x, y: the run's lowest pixel), 4 px of snow or more over air or a lower face, gap px apart."""
    up = M & ~G
    for bx in NEVER.values():
        a0, b0, a1, b1 = bx; up[b0:b1, a0:a1] = False
    edge = up.copy(); edge[:-1] &= ~up[1:]
    for k in (1, 2, 3): edge[k:] &= up[:-k]
    inb = np.zeros_like(up)
    for a0, b0, a1, b1 in LIP_BOXES: inb[b0:b1, a0:a1] = True
    ys, xs = np.nonzero(edge & inb)
    rng = np.random.default_rng(13); order = rng.permutation(len(xs)); out = []
    for i in order:
        if all(abs(xs[i] - a) + abs(ys[i] - b) >= gap for a, b in out): out.append((int(xs[i]), int(ys[i])))
        if len(out) == n: break
    # the cherry: its caps thinned to 2 px, a branch's puff in a gust (the phone's middle view has no eave): 6, its own tree under
    _, tree = support_mask()
    e2 = up.copy(); e2[:-1] &= ~up[1:]; e2[1:] &= up[:-1]; e2[:-1] &= tree[1:]
    x0, y0, x1, y1 = LIP_TREE; inb2 = np.zeros_like(up); inb2[y0:y1, x0:x1] = True
    ys, xs = np.nonzero(e2 & inb2)
    rng = np.random.default_rng(14); order = rng.permutation(len(xs)); out2 = []
    for i in order:
        if all(abs(xs[i] - a) + abs(ys[i] - b) >= 40 for a, b in out2): out2.append((int(xs[i]), int(ys[i])))
        if len(out2) == 6: break
    return [v for p in sorted(out + out2) for v in p]


def write(M, C, G, H, verbose=True):
    base, s1, s2, I1, I2 = light(M, C, G)
    A = np.zeros((IH * 2, IW, 4))
    A[:IH, :, :3][M] = base[M]; A[:IH, :, 3][M] = 255; A[:IH, :, 3][G & M] = 254; A[:IH, :, 3][H & M] = 253
    A[IH:, :, 3] = 255
    A[IH:, :, 0][M] = (s1 + 32 * s2)[M]; A[IH:, :, 1][M] = I1[M]; A[IH:, :, 2][M] = I2[M]
    save(A, os.path.join(ROOT, 'assets', 'snow_lying.webp'))
    back = load(os.path.join(ROOT, 'assets', 'snow_lying.webp'))
    assert np.array_equal(back, np.clip(np.round(A), 0, 255)), 'the asset does not round-trip'
    hue = source_hues()
    D = {'src': SOURCES, 'hue': [[0, 0, 0]] + [hue[n] for n in SOURCES[1:]], 'ug': UG, 'up': runs(M & ~G & ~H), 'gr': runs(M & G), 'hi': runs(H), 'lip': lips(M, G)}
    if verbose:
        print('snow px', int(M.sum()), 'ground', int((M & G).sum()), 'over the comps', int(H.sum()), 'tile runs', len(D['up']) // 3, len(D['gr']) // 3, len(D['hi']) // 3)
        for k, (x0, y0, x1, y1) in NEVER.items(): print('  never-touch', k, int(M[y0:y1, x0:x1].sum()))
    return D


MARK = '  const SNOWL_D = '                     # (street.js: the line this tool rewrites, the tiles and the sources' hues)


def preview(M, C, d):
    """The snow pasted on the 14 h painting (as drawn, before the street's light): one whole picture and the input."""
    os.makedirs(d, exist_ok=True)
    lit = np.asarray(Image.open(os.path.join(EDITS, 'snow_in14.webp')).convert('RGB')).astype(float)
    out = lit.copy(); out[M] = C[M]
    Image.fromarray(np.clip(np.round(out), 0, 255).astype(np.uint8)).save(os.path.join(d, 'snow_pasted.png'))
    Image.fromarray(lit.astype(np.uint8)).save(os.path.join(d, 'snow_input.png'))


def main():
    a = sys.argv[1:]
    if a and a[0] == '--ask':
        return ask(a[1], float(os.environ.get('SNOW_FLOOR', '1.5')))
    M, C, G, H, infos = build()
    if a and a[0] == '--preview':
        return preview(M, C, a[1])
    D = write(M, C, G, H)
    D['crops'] = infos
    js = os.path.join(ROOT, 'assets', 'street.js'); s = open(js).read()
    i = s.find(MARK)
    if i < 0:
        print('street.js has no SNOWL_D line: tiles not written'); return
    j = s.index('\n', i)
    row = MARK + json.dumps({k: D[k] for k in ('src', 'hue', 'ug', 'up', 'gr', 'hi', 'lip')}, separators=(',', ':')) + ';   // (tools/snow_lying.py)'
    open(js, 'w').write(s[:i] + row + s[j:])
    print('street.js: SNOWL_D written,', len(row), 'chars')


if __name__ == '__main__':
    main()
