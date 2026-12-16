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
    'house': ((744, 425, 950, 631), (1024, 1024)),
    'bpar': ((895, 40, 1035, 250), (1024, 1536)),
    'rtop': ((1016, 0, 1236, 330), (1024, 1536)),
    'atop': ((1236, 0, 1456, 330), (1024, 1536)),
    'ramen': ((1016, 300, 1456, 593), (1536, 1024)),
    'lean': ((1176, 210, 1456, 490), (1024, 1024)),                   # (the lean-to's sheet, redrawn: B8, the ramen's draft a quilt)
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


def register(name, win=None, R=14, scales=(0.985, 0.99, 0.995, 1.0, 1.005, 1.01, 1.015)):
    """The draft laid back on its input: the small scale and shift (answer px) that best match the painting's edges outside
    what the draft lightened (the snow). Returns the warped draft (answer size, RGB float), the transform and its score.
    win: the answer-px columns (a0, a1) whose edges alone are matched (one building of a crop the draft redrew a little
    narrower); R: the reach of the shift (answer px)."""
    from numpy.fft import rfft2, irfft2
    inp = np.asarray(Image.open(os.path.join(EDITS, f'snow_{name}_in.webp')).convert('RGB')).astype(float)
    dim = Image.open(os.path.join(EDITS, f'snow_{name}_draft.webp')).convert('RGB')
    H, W = inp.shape[:2]
    if dim.size != (W, H): dim = dim.resize((W, H), Image.LANCZOS)
    li = luma(inp)
    best = None
    for s in scales:
        # (scale about the centre: answer px u = s (x - c) + c)
        cx, cy = W / 2, H / 2
        wd = dim.transform((W, H), Image.AFFINE, (1 / s, 0, cx - cx / s, 0, 1 / s, cy - cy / s), Image.BILINEAR)
        d = np.asarray(wd).astype(float); ld = luma(d)
        keep = (ld - li) < 25                                             # (not the snow)
        gi = _grad(li) * keep; gd = _grad(ld) * keep
        if win is not None:
            cw = np.zeros(W, bool); cw[max(0, win[0]):min(W, win[1])] = True
            gi = gi * cw[None]; gd = gd * cw[None]
        gi -= gi.mean(); gd -= gd.mean()
        c = irfft2(rfft2(gi) * np.conj(rfft2(gd)), s=gi.shape)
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
         'naruto_end': (1299, 127, 1361, 190), 'naruto_end2': (1388, 116, 1424, 142),   # (his two end windows, their panes and sills:
         'naruto_tall': (1078, 285, 1114, 429), 'screen': (231, 407, 338, 549)}       # the AC unit's top under them is free)
# per crop: T the lightening (luma levels) that marks the snow; no: boxes the survey says NO to (sheltered, lit, vertical);
# up: how far snow may rise over the sky above its support (px); k: tone families; cut: the draft's pieces that lie on nothing
# (on a figure, a bicycle, a bare wall), taken off whole after the tones (the crop's families as they were: build); cold: no light
# lies on the crop's snow, so a lit family warmer than that (R - B) is the draft's painted reflection: its pixels take the family
# they lie in (build)
RULES = {
    'eaves': dict(T=30, up=11, k=6, no=[(0, 470, 140, 590), (140, 490, 232, 590), (300, 575, 392, 590),
                                        (184, 49, 197, 56)]),                       # (a speck off the gutter's end: it floats)
    'oden': dict(T=30, up=8, k=6, no=[(440, 548, 600, 640), (330, 545, 440, 640)],
                 thin=[((556, 400, 600, 448), 2, 'top'), ((488, 440, 604, 458), 2, 'top'),      # (the study building's roof, 30 px/m: the
                       ((488, 458, 560, 464), 1, 'cap'), ((488, 464, 615, 470), 2, 'cap')]),   # bonsai 5-8 cm, the shrubs, the planters' rims
                                                                                               # 3-5 cm, the coping; zones apart, no cap twice)
    'cherry': dict(T=26, up=8, k=6, no=[(843, 153, 921, 190), (1010, 72, 1020, 108)], thin=[((740, 40, 1020, 470), 2, 'tree')]),   # (its clusters: 21 px/m)
    'centre': dict(T=30, up=6, k=6, no=[(846, 445, 903, 503), (800, 600, 930, 700), (776, 596, 788, 610), (995, 550, 1003, 650),   # (a lit pane, moved; B's window frame;
                                        (952, 470, 1012, 500)],                                                                      # B's lower balcony: under the slab above)
                   cut=[(740, 636, 761, 646), (761, 619, 773, 624), (774, 611, 791, 614),      # (the road's end: a frame round the walk's edge, the
                        (954, 635, 1002, 690)],                                                # walk's own snow the ground's; a saucer on the dark
                                                                                               # wall; a strip on the door; B's bicycle, all of it: a
                                                                                               # slab beside its basket, wings on its fenders)
                   thin=[((748, 420, 840, 600), 4, 'all'), ((840, 420, 946, 600), 4, 'all')],     # (the back house, the Centre: 24-28 px/m, 12-19 cm)
                   sub=[(736, 845), (840, 1016)], reach=24, scales=(0.96, 0.97, 0.98, 0.99, 1.0, 1.01, 1.02, 1.03, 1.04),   # (each building
                   minpc=8, warm=((748, 420, 842, 600), 40), minbox=[((950, 630, 1026, 700), 12)]),   # registered on its own; no dashes, no lit-pane specks;
                                                                                                  # on B's bicycle, none under 12 px: B11)
    'house': dict(T=30, up=6, k=6, no=[(846, 445, 903, 503), (776, 596, 788, 610)],         # (the ball sign, bare by choice; the lantern)
                  cut=[(900, 440, 911, 457), (919, 453, 925, 457), (774, 572, 787, 578)],      # (a bar down Red's left shin, a lump between his
                                                                                               # feet; a lump on the back house's wall, no ledge)
                  thin=[((840, 500, 910, 560), 4, 'all')], cover=True,                         # (the awning: a cap on its curved top, not
                  minpc=8, warm=((748, 420, 842, 600), 40)),                                   # a slab over its face)
    'bpar': dict(T=26, up=8, k=4, no=[(1018, 72, 1022, 108)], cover=True),                 # (B's parapet: the pole's own face bare)
    'rtop': dict(T=30, up=10, k=6, no=[(1020, 72, 1024, 108)],                  # (down the pole's side, under its cap)
                 thin=[((1070, 210, 1120, 258), 4, 'all'), ((1050, 236, 1130, 300), 3, 'all')]),   # (C's sill and floor band: 3-5 cm at 85 px/m)
    'atop': dict(T=30, up=12, k=6, no=[(1356, 298, 1408, 316)],                 # (the stand's crossbar, sheltered by the unit)
                 cut=[(1297, 184, 1299, 188)],                                  # (a speck beside Naruto's end window, on no sill)
                 thin=[((1306, 276, 1330, 294), 2, 'all')]),                    # (the vent hood: a 2 px cap on its top)
    'ramen': dict(T=30, up=12, k=5, no=[(1110, 300, 1280, 326), [(1110, 326), (1236, 326), (1236, 470), (1110, 470)],   # (its sign box, sheltered by the balcony)
                                        [(1300, 404), (1456, 375), (1456, 470), (1300, 470)], (1090, 470, 1300, 600)],    # (the GAME sign under the gutter's edge; the shop's front)
                  thin=[((1060, 435, 1120, 475), 5, 'all')]),                   # (Ichiraku's side eave: 6 cm at 90 px/m)
    'lean': dict(T=30, up=12, k=5, cold=40, no=[[(1300, 404), (1456, 375), (1456, 470), (1300, 470)],   # (the GAME sign under its edge (the old
                                                                                               # board's; the taller one's pixels: build);
                                       (1236, 330, 1246, 372)]),                               # Ichiraku's sign box's end)
    'groundL': dict(T=30, L=82, up=4, k=6, no=[]),
    'groundM': dict(T=30, L=82, up=4, k=6, no=[]),
    'groundR': dict(T=30, L=82, up=4, k=6, no=[(1160, 728, 1232, 740),          # (Ichiraku's step: under the noren, warmed by the door,
                                                (1190, 738, 1240, 753)]),       # and swept to its end: an open shop clears its step)
}
# the tops stay on top (copings, caps, the lamp's housing, the lean-to's gutter): per column, the snow that reaches more than
# `lip` px below the painter's top edge (the first pixel of the street layer under the sky) is lifted onto it, its colours kept
# top to bottom, the painter's pixels back under the lip (crop: [(box, lip), ...])
RIDGE = 8   # a coping's ridge at most 8 px over its edge (10 cm at 85 px/m: the buildings review, B3)
LIFT = {'rtop': [((1060, 38, 1140, 160), 1, 'ridge'), ((1018, 30, 1068, 72), 1, 'ridge', 6)],   # ('ridge': a coping's straight
        'atop': [((1230, 28, 1456, 60), 1, 'ridge')],                                   # top, its line and tones evened along it,
                                                                                        # at most RIDGE px or the given height: the
                                                                                        # pole's dome 6, ~7 cm)
        'cherry': [((843, 125, 925, 156), 1)],
        'ramen': [((1236, 340, 1456, 412), 3)], 'lean': [((1236, 340, 1456, 412), 3)]}


def ground_mask():
    """The street's ground: the pixels the wet pass treats as ground (wet.webp's R, rows 600-816)."""
    w = np.asarray(Image.open(os.path.join(ROOT, 'assets', 'wet.webp')).convert('RGB')).astype(float)
    g = np.zeros((IH, IW), bool); g[600:] = w[..., 0] > 0.5
    return g


def kerb_mask():
    """The kerbs' faces (the band of non-ground rows between a walk and the road, per column, x 250-600 and 800-1110) and, in
    it, where snow may lie: a lip of 3 px over the face's top (the walk's snow rounding over the arris) and the face's buried
    foot (the road's 5 cm against it: 0.05 m x 959.5 / Z px, Z the road's depth at its row), a row of stone always left
    between them (no dotted line where the rounding takes it all on one column, not the next)."""
    g = ground_mask(); face = np.zeros((IH, IW), bool); ok = np.zeros((IH, IW), bool)
    for x in list(range(250, 600)) + list(range(800, 1110)):
        col = g[:, x]; d = np.diff(np.r_[0, col.astype(int), 0]); st, en = np.nonzero(d == 1)[0], np.nonzero(d == -1)[0]
        gaps = list(zip(en[:-1], st[1:]))                                   # (a gap between two runs of ground; at the frame's foot,
        if len(en) and IH - en[-1] <= 22 and x < 330: gaps.append((en[-1], IH + 99))   # left, the face runs out of the frame)
        for e, s2 in gaps:
            if s2 > IH:                                                     # (its road off the frame: the lip only)
                if e >= 646: face[e:, x] = True; ok[e:e + 3, x] = True
                continue
            if e < 646 or s2 - e > 22 or s2 - e < 3: continue
            face[e:s2, x] = True
            b = int(round(0.05 * 959.5 * (s2 - 615) / 1352.9))
            lp = min(3, s2 - e - 1); b = min(b, max(0, s2 - e - lp - 1))
            ok[e:e + lp, x] = True; ok[s2 - b:s2, x] = True
    return face, ok


def owner():
    """Which crop's snow is kept at each scene pixel (seams on sky or plain wall; the ground split at x 494 and 962)."""
    o = np.full((IH, IW), '', object)
    def put(n, x0, y0, x1, y1): o[y0:y1, x0:x1] = n
    put('eaves', 0, 0, 392, 600)
    put('oden', 392, 300, 740, 640); put('oden', 330, 395, 392, 548)          # (the oden's tree, both sides of x 392)
    put('cherry', 740, 0, 1020, 460); put('centre', 740, 460, 1020, 700)
    put('rtop', 1020, 0, 1236, 330); put('atop', 1236, 0, 1456, 300)
    put('ramen', 1020, 330, 1456, 640); put('ramen', 1236, 300, 1456, 330)
    put('lean', 1236, 300, 1456, 430)                                   # (the lean-to's sheet from its own draft)
    city = support_mask(True)[2]
    hb = np.zeros((IH, IW), bool); hb[425:600, 744:946] = True           # (the back house and the Centre, from their own tighter
    up6 = city.copy()                                                   # draft: their buildings and 6 px of air over their tops)
    for k in range(1, 7): up6[:-k] |= city[k:]
    o[hb & up6] = 'house'
    for x in range(942, 1020):                                          # (B's parapet, its own draft: per column, 8 px over the
        col = city[:, x]; y = 40                                        # building's top edge (its first pixel with 12 under it,
        while y < 300 and not (col[y] and col[y:y + 12].all()): y += 1  # not the lamp's arm) to 5 under it)
        if y < 300: o[max(0, y - 8):y + 6, x] = 'bpar'
    g = ground_mask(); xx = np.arange(IW)[None, :].repeat(IH, 0)
    o[g & (xx < 494)] = 'groundL'; o[g & (xx >= 494) & (xx < 962)] = 'groundM'; o[g & (xx >= 962)] = 'groundR'
    return o


def support_mask(full=False):
    """What snow can rest on: the street layer's own pixels and the cherry's (the far planes and the sky cannot hold it).
    full: also the street layer itself (no far planes) and the cherry's alpha."""
    city = np.asarray(Image.open(os.path.join(ROOT, 'assets', 'layer_city_off.webp')).convert('RGBA'))[..., 3] > 0
    nf = np.asarray(Image.open(os.path.join(ROOT, 'assets', 'night_far.webp')).convert('RGB'))[..., 0]
    tree = np.zeros((IH, IW), bool); ta = np.zeros((IH, IW))
    fa = np.asarray(Image.open(os.path.join(ROOT, 'assets', 'fuji_tree.webp')).convert('RGBA'))[..., 3].astype(float)
    ta[66:66 + 640, 376:376 + 640] = fa[:min(640, IH - 66)]
    aux = np.zeros((IH, IW), bool)                                          # (its lower crown, rows 375-480, is painted in the far
    ax = np.asarray(Image.open(os.path.join(ROOT, 'assets', 'fuji_aux.webp')).convert('RGB'))[..., 0] > 128   # layers, fuji_night:
    aux[66:66 + 640, 320:320 + 696] = ax[:min(640, IH - 66)]                # fuji_aux R marks the cherry's pixels there; the tree
    ta[aux & (ta == 0)] = 255; tree = ta > 0                                # holds snow down to its last clusters, not to row 390)
    far = (nf > 60) & (nf < 200)                                            # (night_far: 80 the sky, 160 the mountain in the street layer)
    if full: return (city & ~far) | tree, tree, city & ~far, ta
    return (city & ~far) | tree, tree


def thin(m, Dd, zone, t, kind, x0, y0, sup, S):
    """Real thickness where the draft overdid it (far surfaces: check.md 1.6): each column's run of snow in the zone kept
    t px tall, its colours resampled top to bottom (its lit top, its shaded lip), on what it rests on: lowered past any
    air under it. 'tree': only the runs that rest on the far tree itself, not on the street layer in front of it (the lamp's
    housing keeps its pillow); a touch of 1 px, 2 where the draft's clump was 6 px or more, in the run's lightest colour (no
    two-tone scallops). 'cap': t px laid on the support's own top pixels (nothing over the sky beside a small far crown), all
    in the run's lightest colour (one lit tone). 'top': one such cap a column, on the topmost support pixel in the zone."""
    a0, b0, a1, b1 = zone; H, W = m.shape
    m = m.copy(); Dd = Dd.copy()
    tree = S['tree'][y0:y0 + H, x0:x0 + W] if 'tree' in S else np.zeros_like(m)
    city = S['city'][y0:y0 + H, x0:x0 + W] if 'city' in S else np.zeros_like(m)
    if kind == 'top':                                                   # (one cap a column, on the topmost pixel of what it covers:
        caps = {}                                                       # a shrub's or a crown's top, no halo down its sides)
        y = max(0, b0 - y0); ye = min(H, b1 - y0)
        for x in range(max(0, a0 - x0), min(W, a1 - x0)):
            ys = np.nonzero(m[y:ye, x])[0]
            if not len(ys): continue
            top = Dd[y + ys, x][np.argmax(luma(Dd[y + ys, x]))].copy()
            cz = city[y:ye, x] if city.any() else sup[y:ye, x]          # (the street layer's own top: not the cherry sprite's faint
            st = [r for r in np.nonzero(cz)[0] if r >= ys[0] - 3 and (r == 0 or not cz[r - 1])]   # alpha round it; the first top
            m[y:ye, x] = False                                          # at or under the draft's snow, not a crown above a shrub)
            if len(st): caps[x] = (y + st[0], top)
        for x, (s0, top) in caps.items():                               # (on its own top pixels, none over the sky; none where the
            nb = [caps[u][0] for u in (x - 1, x + 1) if u in caps]      # top falls more than 2 px a column: steeper than 63 deg,
            if nb and max(abs(s0 - v) for v in nb) > 2: continue        # it sheds: ASCE 7, curved roofs)
            n1 = min(ye, s0 + t); m[s0:n1, x] = True; Dd[s0:n1, x] = top
        return m, Dd
    for x in range(max(0, a0 - x0), min(W, a1 - x0)):
        y = max(0, b0 - y0); ye = min(H, b1 - y0)
        while y < ye:
            if not m[y, x]: y += 1; continue
            r0 = y
            while y < ye and m[y, x]: y += 1
            r1 = y - 1; h = r1 - r0 + 1
            if kind == 'tree':
                if not (r1 + 1 < H and tree[r1 + 1, x] and not city[r1 + 1, x]): continue
                tt = 2 if h >= 6 else 1
                if h <= tt: continue
                top = Dd[r0:r1 + 1, x][np.argmax(luma(Dd[r0:r1 + 1, x]))].copy()
                cols = np.repeat(top[None], tt, 0)
                n0 = r0
                while n0 + tt <= r1 and not sup[n0 + tt, x]: n0 += 1
                m[r0:r1 + 1, x] = False; m[n0:n0 + tt, x] = True; Dd[n0:n0 + tt, x] = cols
                continue
            if kind == 'cap':
                top = Dd[r0:r1 + 1, x][np.argmax(luma(Dd[r0:r1 + 1, x]))].copy()
                cs = city if city.any() else sup
                n0 = r0
                while n0 + t < ye and not cs[n0 + t - 1, x]: n0 += 1          # (its lowest pixel on the support's top, in the zone)
                if not cs[min(ye - 1, n0 + t - 1), x]: m[r0:r1 + 1, x] = False; continue
                m[r0:r1 + 1, x] = False; m[n0:n0 + t, x] = True; Dd[n0:n0 + t, x] = top
                continue
            if h <= t: continue
            cols = Dd[[r0 + int(round(i * (h - 1) / max(t - 1, 1))) for i in range(t)], x].copy()
            n0 = r0
            while n0 + t <= r1 and not sup[n0 + t, x]: n0 += 1             # (no air between the cap and its surface)
            m[r0:r1 + 1, x] = False; m[n0:n0 + t, x] = True; Dd[n0:n0 + t, x] = cols
    return m, Dd


def lift(m, Dd, box, lip, x0, y0, sup, kind='', hmax=RIDGE):
    """The snow on a top stays on top: per column, the painter's top edge t (the first support pixel under the sky); a run
    that reaches more than `lip` px below t is lifted by the excess (its colours kept top to bottom), so it sits on the edge
    and hangs over it by `lip` px at most; the painter's pixels come back below."""
    a0, b0, a1, b1 = box; H, W = m.shape
    m = m.copy(); Dd = Dd.copy(); edge = {}
    for x in range(max(0, a0 - x0), min(W, a1 - x0)):
        ys, ye = max(0, b0 - y0), min(H, b1 - y0)
        col = sup[ys:ye, x]
        if not col.any(): continue
        t = ys + int(np.argmax(col))
        if t == ys and sup[max(0, ys - 1), x] and ys > 0: continue          # (no sky above it in the box: not a top)
        y = ys
        while y < ye:
            if not m[y, x]: y += 1; continue
            r0 = y
            while y < ye and m[y, x]: y += 1
            r1 = y - 1
            if r1 < t or r0 > t + 12: continue                               # (a run that does not reach the edge)
            k = r1 - t + 1
            if k <= lip: edge[x] = (t, r0); continue
            s = k - lip; seg = Dd[r0:r1 + 1, x].copy()
            n0 = max(0, r0 - s)
            m[r0:r1 + 1, x] = False; m[n0:n0 + len(seg), x] = True; Dd[n0:n0 + len(seg), x] = seg[:len(range(n0, n0 + len(seg)))]
            edge[x] = (t, n0)
    if kind != 'ridge' or not edge: return m, Dd
    # a ridge (a coping): its top line a gentle swell, not a comb of lifted columns nor a post at an end: each column's height
    # over the edge the mean of its 7 neighbours', kept within 2 px of the ridge's median, trimmed off the top or grown by its
    # own top colour
    xs = sorted(edge)
    hh = np.array([edge[x][0] - edge[x][1] for x in xs], float); Hg = min(np.median(hh), hmax)
    for i, x in enumerate(xs):
        nb = [min(max(hh[j], Hg - 2), Hg + 2) for j in range(max(0, i - 3), min(len(xs), i + 4)) if abs(xs[j] - x) <= 3]
        Hm = int(round(min(max(np.mean(nb), Hg - 2), Hg + 2))); t, top = edge[x]; h = t - top
        if h > Hm:
            m[top:t - Hm, x] = False
        elif 1 <= h < Hm:
            n0 = max(0, t - Hm); Dd[n0:top, x] = Dd[top, x]; m[n0:top, x] = True
    # and one tone profile along it (its lit top, its shaded lip): each pixel the median colour of its depth in the ridge
    # (no stripes of columns lifted by different amounts)
    runs_ = []
    for x in xs:
        t, _ = edge[x]; y = t + lip
        while y >= 0 and not m[y, x]: y -= 1
        if y < 0: continue
        b = y
        while y >= 0 and m[y, x]: y -= 1
        runs_.append((x, y + 1, b))
    if runs_:
        NB = 6; acc = [[] for _ in range(NB)]
        for x, a, b in runs_:
            for y in range(a, b + 1): acc[min(NB - 1, int(NB * (y - a) / (b - a + 1)))].append(Dd[y, x])
        prof = [np.median(np.array(v), 0) if v else None for v in acc]
        for x, a, b in runs_:
            for y in range(a, b + 1):
                c = prof[min(NB - 1, int(NB * (y - a) / (b - a + 1)))]
                if c is not None: Dd[y, x] = c
    return m, Dd


def extract(name, S=None):
    """The snow of one crop, in scene px: (mask, colours) over the whole scene, and the registration's numbers."""
    (x0, y0, x1, y1), size = CROPS[name]; R = RULES[name]
    if R.get('sub'):                                                    # (each building of the crop registered on its own)
        k = size[0] / (x1 - x0); parts = []
        for a0, a1 in R['sub']:
            dd, ii = register(name, (int((a0 - x0) * k), int((a1 - x0) * k)), R.get('reach', 14), R.get('scales', (0.985, 0.99, 0.995, 1.0, 1.005, 1.01, 1.015)))
            parts.append((a0, a1, dd, ii))
        d = parts[0][2].copy()
        for a0, a1, dd, ii in parts[1:]:
            c0 = int((a0 - x0) * k); d[:, c0:] = dd[:, c0:]
        info = {'sub': [dict(ii, x=[a0, a1]) for a0, a1, dd, ii in parts]}
    else:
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
    if name.startswith('ground') and 'kerb' in S:                       # (on a kerb's face: its lip and its buried foot only, where the
        kf, ko = S['kerb'][0][y0:y0 + h, x0:x1], S['kerb'][1][y0:y0 + h, x0:x1]   # draft lightened it)
        m = np.where(kf, ((ld - luma(P)) >= R['T']) & ko, m)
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
    if name.startswith('ground') and 'kerb' in S: holes &= ~S['kerb'][0][y0:y0 + h, x0:x1]   # (a kerb's stone is no gash)
    hl, hn = nd.label(holes)
    if hn:                                                              # (on the ground, a bare speck under 40 px is a misregistered
        hs = nd.sum(np.ones_like(holes), hl, range(1, hn + 1)); small = np.zeros(hn + 1, bool)   # gash, not a rut or the gutter)
        small[1:] = hs < (40 if name.startswith('ground') else 4)
        m |= small[hl]
    if R.get('warm'):                                                   # (a lit pane's or a lantern's warm speck the loose draft moved)
        (a0, b0, a1, b1), dw = R['warm']; z = np.zeros_like(m); z[max(0, b0 - y0):b1 - y0, max(0, a0 - x0):a1 - x0] = True
        m &= ~(z & ((Dd[..., 0] - Dd[..., 2]) > dw))
    for zone, t, kind in R.get('thin', []):
        m, Dd = thin(m, Dd, zone, t, kind, x0, y0, sup, S)
    top = S['city'][y0:y0 + h, x0:x1] if 'city' in S else sup           # (the painter's top edge: the street layer's, not the cherry
    for box, lp, *kd in LIFT.get(name, []):                             # sprite's behind the lamp)
        m, Dd = lift(m, Dd, box, lp, x0, y0, top, *kd)
    if R.get('cover') and 'city' in S:                                  # (no painter's outline left over the snow: the street layer's
        cty = S['city'][y0:y0 + h, x0:x1]                               # last 1-2 px above a run, under the sky or the tree, covered by
        for k in (1, 2):                                                # the run's top colour)
            for y in range(k + 1, h):
                xs = np.nonzero(m[y] & ~m[y - 1])[0]
                if not len(xs): continue
                ok = np.all(cty[y - k:y, xs], 0) & ~cty[y - k - 1, xs] & ~np.any(m[y - k:y, xs], 0)
                xs = xs[ok]
                for j in range(1, k + 1): m[y - j, xs] = True; Dd[y - j, xs] = Dd[y, xs]
    if 'tree' in S:                                                     # (on a far crown: only on its opaque body and lighter than the
        ta = S['treea'][y0:y0 + h, x0:x1]; city = S['city'][y0:y0 + h, x0:x1]   # blossom it covers; no grey contour over the sky)
        far = m & ~city & ~(sup & ~S['tree'][y0:y0 + h, x0:x1])
        rest = np.zeros_like(m)
        for x in range(m.shape[1]):                                       # (a run resting on the tree, not on a building)
            ys = np.nonzero(m[:, x])[0]
            for y in ys:
                yy = y + 1
                while yy < h and m[yy, x]: yy += 1
                rest[y, x] = yy < h and S['tree'][y0 + yy, x0 + x] and not city[yy, x]
        bad = far & rest & ((ta < 200) | ((luma(Dd) - luma(P)) < 20))
        m &= ~bad; info['tree_cut'] = int(bad.sum())
    if R.get('minpc'):                                                  # (no dashes: pieces under minpc px dropped)
        lab, n = nd.label(m, np.ones((3, 3)))
        if n:
            sz = nd.sum(np.ones_like(m), lab, range(1, n + 1)); ok = np.zeros(n + 1, bool); ok[1:] = sz >= R['minpc']; m = ok[lab]
    for (a0, b0, a1, b1), mp in R.get('minbox', []):                     # (in a box, pieces under mp px dropped)
        z = np.zeros_like(m); z[max(0, b0 - y0):max(0, b1 - y0), max(0, a0 - x0):max(0, a1 - x0)] = True
        lab, n = nd.label(m & z, np.ones((3, 3)))
        if n:
            sz = nd.sum(np.ones_like(m), lab, range(1, n + 1)); bad = np.zeros(n + 1, bool); bad[1:] = sz < mp; m &= ~bad[lab]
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
           'win_b_shop', 'ramen_neon', 'game_sign', 'game_pink']
# above the ground, each surface's own light (scene box, source), the first that holds a pixel wins (survey, "its light"; the
# bicycle by B's shop: its tops face the sky, the window's light on its back, B11)
SRC_BOXES = [((950, 640, 1006, 700), ''), ((955, 282, 1010, 302), ''), ((760, 545, 880, 553), ''), ((760, 560, 880, 570), ''), ((0, 440, 140, 478), 'dojo'), ((125, 450, 236, 492), 'z7_dagsign'), ((205, 318, 335, 382), 'win_z7_up'),
             ((44, 58, 96, 112), 'win_dojo'), ((294, 530, 392, 582), 'z7_vending'), ((440, 455, 575, 552), 'oden'),
             ((330, 470, 440, 552), 'oden'), ((952, 250, 1022, 322), 'win_z1_top'), ((1084, 212, 1142, 264), 'win_c_top'),
             ((1076, 425, 1124, 462), ''), ((1236, 262, 1456, 420), ''),
             ((766, 550, 842, 580), 'win_z9_lantern'), ((800, 520, 870, 545), 'win_z9_window'),
             ((832, 585, 940, 612), 'win_z4_shop'), ((950, 636, 1026, 700), 'win_b_shop')]
# where each source's colour is read in the 14 h painting (its brightest tenth)
HUE_BOXES = {'z7_dagsign': (140, 490, 228, 535), 'win_z7_up': (222, 200, 305, 370), 'win_c_top': (1080, 130, 1108, 250),
             'win_z1_top': (966, 230, 1004, 360), 'win_dojo': (53, 67, 83, 98), 'win_z9_window': (806, 499, 859, 530),
             'win_b_shop': (952, 552, 1002, 660), 'ramen_neon': (1125, 330, 1275, 420),
             'game_pink': (1360, 700, 1456, 760),          # (the arcade's magenta, read off the floor it lights: the walk's only)
             'z7_vending': (288, 575, 345, 640), 'win_z7_shop': (150, 570, 225, 690),   # (13/12: the machines' cold white, the shop's amber,
             'dojo': (0, 530, 110, 700), 'win_z9_lantern': (790, 590, 815, 625),        # the dojo's shoji, the paper lantern, the Centre's glass
             'win_z4_shop': (830, 560, 900, 640), 'z4_emblem': (849, 450, 899, 499)}   # door, its white sign: read off the source itself, not
# off its light on the pink wet asphalt)
HUE_FIX = {'lamp': (1.24, 0.97, 0.62),   # the lamp: a warm-white LED (3000 K; its head is painted near white, its pool on the asphalt amber:
                                         # hue 24-27 in gl_lamp, so a touch less yellow than 1.18, 1, 0.62, which read olive on the violet snow)
           'oden': (1.55, 0.88, 0.40)}   # the oden: its lit front and noren, amber, with the red lantern's share (a pool hue near 30)
HUE_GAIN = {'lamp': 1.4}  # (13/12, night) the lamp's pool on the snow as clear as the shops': its layer on the wet asphalt is faint (+47 at
                          # most, a broad and dim map), so at dusk its warm white lost to the sky's violet (a pink pool, hue 340)
# (B's balcony rail, the back house's rail and eave over the lantern: lit from above, not by the glass or the lantern under them)
LEAN = (1236, 262, 1456, 420)   # the lean-to over the ramen and the arcade: its snow under the sky alone
LEAN_SRC = []   # (its lip: no light. Ichiraku's neon lit it to x 1325, its side eave too: a red reflection on the snow, which the
                # owner refused, 15/12: « les reflets sont moches ». ramen_neon stays defined, lighting nothing, as SIGN below)
# the game centre's sign (street.js ASGN: a backlit light box on the arcade's fascia, 6 cm proud, under the lean-to's gutter): no
# reflection of it on the snow (the owner, 15/12: « Non les reflets sont moches », of its warm white on the lip): the lip over it is
# the lean-to's plain unlit edge (SRC_BOXES ''). The source stays defined, lighting nothing (its index, its hue and its hours in
# street.js unchanged): to give it a surface again, a LEAN_SRC entry (9999, SIGN). Its light then read off its own assets, not
# the 14 h painting (drawn before it): what lights, its face's brighter half (assets/arcade_sign.webp, its first row: the face
# lit) at its box; its colour, its glow's (arcade_sign_glow.webp) above its top edge (a warm white). Its magenta floor
# (game_pink, on the walk before the arcade) is gone too: the source stays defined, lighting nothing
SIGN = 'game_sign'
RR_MIN = 0.5        # a surface's own light: at most half its snow's brightness in the 14 h drafts (the sky lights the rest)
UG = 3.3            # snow under a light: the light the street's ground-light layer adds to the wet asphalt, times this (display space;
                    # fresh snow's albedo ~0.9 against wet asphalt's ~0.1: NASA Earthdata)
GLD = 1.0           # the drafts' own: their ground snow lifts by that layer's light, taken off whole
# above the ground, a light reaches the snow near it by real proximity: I = I0 exp(-d / r), d the scene-px distance to the
# source's lit pixels, r about 0.6 m at its depth (959.5 / Z px a metre), whole on a run's lowest 3 px (the lip faces the
# street and the light), 0.35 on its top; only inside that source's SRC_BOXES (the surfaces at its depth)
LIT_BOXES = {'oden': [(475, 485, 505, 533), (400, 541, 420, 568), (420, 535, 460, 560)], 'dojo': [(40, 470, 100, 520)],
             'win_z9_lantern': [(790, 590, 815, 625)], 'z4_emblem': [(849, 450, 899, 499)], 'win_z4_shop': [(830, 560, 900, 640)],
             'win_z1_warm': [(1081, 288, 1111, 426)], 'ramen': [(1150, 470, 1240, 560)]}
PROX_R = {'oden': 36, 'ramen_neon': 54, 'z7_dagsign': 57, 'z7_vending': 57, 'game_sign': 66, 'dojo': 58,
          'win_dojo': 60, 'win_z7_up': 51, 'win_c_top': 51, 'win_z1_top': 54, 'win_z9_window': 15, 'win_z9_lantern': 15,
          'win_z4_shop': 17, 'z4_emblem': 17, 'win_b_shop': 57, 'win_z1_warm': 54, 'ramen': 54}
PROX_I0 = 34.0      # (at the source's edge, on a lip: with UG, about +0.4 of white in the source's colour at 14 h)
PROX_TOP = 0.35


def sign_light():
    """The game centre's sign as a source on the snow: (its lit pixels, scene mask; its colour, luma 1; its board's opaque
    pixels, scene mask), from ASGN's boxes in street.js and the sign's own atlas and glow."""
    import re
    js = open(os.path.join(ROOT, 'assets', 'street.js')).read()
    m = re.search(r'const ASGN = \{ box: \[(\d+), (\d+), (\d+), (\d+)\], rows: (\d+), glow: \[(\d+), (\d+), (\d+), (\d+)\]', js)
    x, y, w, h, rows, gx, gy, gw, gh = map(int, m.groups())
    a = load(os.path.join(ROOT, 'assets', 'arcade_sign.webp'))
    board = np.zeros((IH, IW), bool)
    for r in range(rows): board[y:y + h, x:x + w] |= a[r * h:(r + 1) * h, :, 3] > 0     # (the frame and its bulbs, every row)
    f = a[:h, :, :3] * a[:h, :, 3:] / 255.0; L = luma(f); on = a[:h, :, 3] > 0
    lit = np.zeros((IH, IW), bool); lit[y:y + h, x:x + w] = on & (L >= np.percentile(L[on], 50))
    g = load(os.path.join(ROOT, 'assets', 'arcade_sign_glow.webp')); E = np.zeros((IH, IW, 3))
    E[gy:gy + gh, gx:gx + gw] = g[..., :3] * g[..., 3:] / 255.0
    top = np.full(IW, IH); cols = np.nonzero(board.any(0))[0]
    top[cols] = board[:, cols].argmax(0)
    yy = np.arange(IH)[:, None]
    above = (yy < top[None, :]) & (yy >= 340) & board.any(0)[None, :]                # (over the board, up to the lip's band)
    c = E[above]; wl = luma(c); c = (c * wl[:, None]).sum(0) / max(wl.sum(), 1e-9)
    return lit, c / max(luma(c), 1e-9), board


def gl_layers(sigma=4.0, clean=False):
    """The street's ground-light layers as street.js lists them: name -> scene RGB light, smoothed (sigma px): what falls on
    the snow, not the painted asphalt's own pattern (its paint, its paving lines took more of it: under 5 cm of even snow the
    letters and the joints would show through). clean: the sources in CLEAN also lose what the smoothing leaves of it (see
    clean_light)."""
    from scipy import ndimage as nd
    import re
    js = open(os.path.join(ROOT, 'assets', 'street.js')).read()
    out = {}
    for m in re.finditer(r"\{ src: '(\w+)', url: '(assets/gl_\w+\.webp)\?v=\d+', box: \[(\d+), (\d+), (\d+), (\d+)\]", js):
        n, url = m.group(1), m.group(2); x, y, w, h = map(int, m.group(3, 4, 5, 6))
        a = load(os.path.join(ROOT, url)); E = np.zeros((IH, IW, 3))
        E[y:y + h, x:x + w] += a[:IH - y, :, :3] * a[:IH - y, :, 3:] / 255.0
        if n == 'ramen_wet': n = 'ramen'; E = E * 0.5                   # (its panes' light on the paving, without the wet sheen in it)
        out[n] = out.get(n, 0) + E
    if clean:
        for n in CLEAN:
            if n in out: out[n] = clean_light(out[n], *CLEAN[n])
    if sigma:
        for n in out: out[n] = np.stack([nd.gaussian_filter(out[n][..., i], sigma) for i in range(3)], -1)
    return out


# the lamp's light on the snow is a smooth round pool (5.5 m up, 3000 K): its layer on the wet asphalt (gl_lamp) also holds what
# the asphalt does with it, the 止まれ's paint and the lane line lighter, the puddles' mirrors dark ovals, the pole's shadow box,
# which the sigma-4 smoothing leaves as a warm letter and dark holes in its pool on the snow (13/12, night). Per source: (the closing's
# element, the opening's), rows x columns per px below the horizon (perspective: a puddle 0.5 m deep is 19 rows at row 770, 2 at
# 650): the paint's strokes opened away, then the holes closed, its light kept (the cleaned field scaled to the same mean)
CLEAN = {'lamp': ((0.16, 0.36), (0.08, 0.16))}


def clean_light(E, kc, ko, band=4):
    """A ground light without the asphalt's pattern: its luma opened (bright strokes thinner than ko x depth go) then closed
    (dark holes smaller than kc x depth fill), row band by row band, the element scaled to the band's distance below the
    horizon (615); its colour the light's own, smoothed; its mean over where it falls kept."""
    from scipy import ndimage as nd
    L = luma(E); out = L.copy(); ys = np.nonzero(L.max(1) > 0)[0]
    if not len(ys): return E
    for y0 in range(max(616, int(ys.min())), int(ys.max()) + 1, band):
        d = (y0 + band / 2) - 615
        hc, wc = max(1, int(round(kc[0] * d))), max(1, int(round(kc[1] * d)))
        ho, wo = max(1, int(round(ko[0] * d))), max(1, int(round(ko[1] * d)))
        a0, a1 = max(0, y0 - hc - ho - 2), min(IH, y0 + band + hc + ho + 2)
        sub = nd.grey_closing(nd.grey_opening(L[a0:a1], size=(ho, wo)), size=(hc, wc))
        out[y0:y0 + band] = sub[y0 - a0:y0 - a0 + band]
    out = nd.gaussian_filter(out, 2)
    col = np.stack([nd.gaussian_filter(E[..., i], 8) for i in range(3)], -1)
    hue = col / np.maximum(luma(col), 1e-6)[..., None]
    on = L > 0.5
    if on.any() and out[on].mean() > 0: out *= L[on].mean() / out[on].mean()
    return hue * out[..., None]


def kmeans(X, k, it=16):
    L = luma(X); c = np.array([X[(L >= np.percentile(L, q0)) & (L <= np.percentile(L, q1))].mean(0)
                               for q0, q1 in zip(np.linspace(0, 100, k + 1)[:-1], np.linspace(0, 100, k + 1)[1:])])
    for _ in range(it):
        lab = ((X[:, None, :] - c[None]) ** 2).sum(2).argmin(1)
        for j in range(k):
            if (lab == j).any(): c[j] = X[lab == j].mean(0)
    return c, ((X[:, None, :] - c[None]) ** 2).sum(2).argmin(1)


def mode3(q, k, it=2, win=3, need=1.5):
    """No lone pixel: a snow pixel whose family fewer than `need` pixels of its win x win window share (itself counted)
    takes the window's commonest family (5 x 5: the grain merged into clusters)."""
    from scipy import ndimage as nd
    for _ in range(it):
        cnt = np.stack([nd.uniform_filter((q == j).astype(float), win) * win * win for j in range(k)], 0)
        own = np.take_along_axis(cnt, np.clip(q, 0, k - 1)[None], 0)[0]
        lone = (q >= 0) & (own < need)
        q = np.where(lone, cnt.argmax(0), q)
    return q


# ---- the snow under his dusk (13/12 reviews: brighter than the sky that lights it, a daytime blue in its shade) ----
# Snow lit by the sky alone cannot be brighter than that sky: horizontal snow takes 0.8-0.9 of it, less in a street canyon;
# his own shaded snow on Fuji is (89, 62, 94), L* ~33 and violet (HSV hue 291), his zenith hue 282. So: the shade families
# turn toward his violet, a soft knee holds the sky-lit tops under the glow (Fuji's sun-lit flank stays the brightest snow),
# the ground (the largest pale mass) a step lower, and the far faces fade into the haze as his far walls do.
VIOLET, VMIX, VSAT, VLUMA = 290.0, 0.6, 0.36, 115     # the shade families: HSV hue toward 290, saturation at most 0.36
KNEE, KSLOPE, KSUN = 62.0, 0.35, 76.0                  # above L* 62, 0.35 of the rest; his sun-lit faces capped at L* 76
GK = 0.75                                               # the ground's sky-lit snow: its median near luma 90 at 14 h, as his shaded snow on
                                                        # Fuji (the lights' pools then stand out of it)
HAZE = [((748, 420, 946, 600), 0.6), ((488, 400, 615, 470), 0.6)]   # the back house and the Centre, the study's roof: c' = h + 0.6 (c - h)
TREES = [(0, 30, 240, 470), (330, 390, 480, 545)]       # the left tree and the oden's: no navy fringe, no grey ghost clumps
WB = {'oden': 'eaves'}                                  # a crop's lit families matched to another's white (the same sky, 15 m apart)


def _lin(c): c = np.clip(c / 255.0, 0, 1); return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
def _srgb(l): l = np.clip(l, 0, 1); return 255.0 * np.where(l <= 0.0031308, 12.92 * l, 1.055 * l ** (1 / 2.4) - 0.055)
def _Y(c): l = _lin(c); return l[..., 0] * 0.2126 + l[..., 1] * 0.7152 + l[..., 2] * 0.0722
def Lstar(c): y = _Y(c); return np.where(y > 0.008856, 116 * np.cbrt(y) - 16, 903.3 * y)
def _Yof(L): return np.where(L > 8, ((L + 16) / 116) ** 3, L / 903.3)


def setL(c, L):
    """The colours c with their L* set to L, their chromaticity kept (linear RGB scaled)."""
    y0 = np.maximum(_Y(c), 1e-6); return _srgb(_lin(c) * (_Yof(L) / y0)[..., None])


def knee(c, sun):
    """The soft knee: L* over KNEE keeps KSLOPE of its excess; on his sun-lit faces (sun) L* at most KSUN."""
    L = Lstar(c); Ln = np.where(sun, np.minimum(L, KSUN), np.where(L > KNEE, KNEE + KSLOPE * (L - KNEE), L))
    return np.where((Ln < L)[..., None], setL(c, Ln), c)


def violet(cen):
    """The shade families (luma under VLUMA) turned toward his violet: HSV hue mixed toward VIOLET, saturation capped."""
    import colorsys
    out = cen.copy()
    for i, c in enumerate(cen):
        if luma(c) >= VLUMA: continue
        h, sa, v = colorsys.rgb_to_hsv(*(np.clip(c, 0, 255) / 255.0))
        d = ((VIOLET / 360.0 - h + 0.5) % 1.0) - 0.5
        h = (h + VMIX * d) % 1.0; sa = min(sa, VSAT)
        out[i] = np.array(colorsys.hsv_to_rgb(h, sa, v)) * 255.0
    return out


def surfaces(kerb):
    """The ground's two surfaces: 1 a walk (above its kerb's face in its column, and beyond the kerbs' ends), 0 the road."""
    face = kerb[0]; sf = np.ones((IH, IW), int)
    for x in range(IW):
        if x < 330 or x >= 1060: continue
        if 600 <= x < 800: sf[:, x] = 0; continue
        r = np.nonzero(face[:, x])[0]
        if len(r): sf[r.min():, x] = 0
        elif 330 <= x < 600: sf[:, x] = 1
    return sf


def seams(raw, g, infos, sf=None):
    """The ground's three drafts as one: each side draft's colours matched to the middle one's on their overlap (the same
    snow, each draft's own white balance aside), per surface (walk, road: each has its own light) and per band of 16 rows (the
    light falls off down the street: medians, smoothed over three bands), then a seam down each overlap where the two agree
    best (a path, one column at most a row), the two drafts blended over 16 px across it (no step)."""
    mL, cL = raw['groundL']; mM, cM = raw['groundM']; mR, cR = raw['groundR']
    if sf is None: sf = np.ones((IH, IW), int)
    rows = np.arange(IH)[:, None].repeat(IW, 1); bands = (IH - 600 + 15) // 16
    for side, (ms, cs), band in (('groundL', (mL, cL), (468, 520)), ('groundR', (mR, cR), (936, 988))):
        both = ms & mM
        both[:, :band[0]] = False; both[:, band[1]:] = False
        a, b = cs[both], cM[both]
        glob = np.clip(np.median(b, 0) / np.maximum(np.median(a, 0), 1), 0.8, 1.25)
        gain = np.tile(glob, (2, bands, 1))
        for su in (0, 1):
            raw_g = np.full((bands, 3), np.nan)
            for k in range(bands):
                sel = both & (sf == su) & (rows >= 600 + 16 * k) & (rows < 616 + 16 * k)
                if sel.sum() >= 30: raw_g[k] = np.clip(np.median(cM[sel], 0) / np.maximum(np.median(cs[sel], 0), 1), 0.8, 1.25)
            ok = ~np.isnan(raw_g[:, 0])
            if ok.any():
                idx = np.nonzero(ok)[0]
                for k in range(bands): raw_g[k] = raw_g[idx[np.abs(idx - k).argmin()]]
                sm = raw_g.copy()
                for k in range(bands): sm[k] = raw_g[max(0, k - 1):k + 2].mean(0)
                gain[su] = sm
        sel = ms.copy(); sel[:600] = False
        ys, xs = np.nonzero(sel); bk = np.clip((ys - 600) // 16, 0, bands - 1)
        cs[ys, xs] = cs[ys, xs] * gain[sf[ys, xs], bk]
        infos[side]['match'] = [round(float(v), 3) for v in glob]
    cut = {}
    for side, (ms, cs), (c0, c1) in (('L', (mL, cL), (468, 520)), ('R', (mR, cR), (936, 988))):
        cost = np.where(ms[:, c0:c1] & mM[:, c0:c1], np.abs(cs[:, c0:c1] - cM[:, c0:c1]).sum(2),
                        np.where(ms[:, c0:c1] ^ mM[:, c0:c1], 90.0, 0.0))
        cost[~g[:, c0:c1]] = 0
        rws = range(600, IH); W = c1 - c0
        acc = cost[600].copy(); back = []
        for y in list(rws)[1:]:
            pad = np.concatenate([[1e9], acc, [1e9]]); st = np.stack([pad[:-2], pad[1:-1], pad[2:]], 0)
            k = st.argmin(0); back.append(k - 1); acc = st.min(0) + cost[y]
        x = int(acc.argmin()); path = [x]
        for k in reversed(back): x = int(np.clip(x + k[x], 0, W - 1)); path.append(x)
        cut[side] = np.array(path[::-1]) + c0
    xx = np.arange(IW)[None, :]
    sl = np.zeros((IH, IW), bool); sr = np.zeros((IH, IW), bool)
    sl[600:] = xx < cut['L'][:, None]; sr[600:] = xx >= cut['R'][:, None]
    sm = ~sl & ~sr; sm[:600] = False
    # the blend: within 8 px of each cut, where both drafts have snow, the colour goes from one to the other
    for side, (ms, cs), ct, sgn in (('L', (mL, cL), cut['L'], 1), ('R', (mR, cR), cut['R'], -1)):
        d = (xx - ct[:, None]) * sgn                                         # (> 0 on the middle draft's side)
        w = np.clip((d + 8) / 16.0, 0, 1)[..., None]
        z = np.zeros((IH, IW), bool); z[600:] = np.abs(d) < 8; z &= ms & mM
        W3 = np.zeros((IH, IW, 1)); W3[600:] = w
        blend = cs * (1 - W3) + cM * W3
        cs[z] = blend[z]; cM[z] = blend[z]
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


# ---- the ground's own rules over its drafts (13/12, night: what they left bare where nothing would keep it bare) ----
GUTTER = 6                          # under a kerb's face, the bare rows the road's snow covers against it (its buried foot runs on)
FILL = [(930, 745, 1100, 816)]      # the right lane line's gash: a draft's bare strip a few px off the paint (no rut, no gutter
                                    # there, and paint does not melt snow: G11)
# an object standing in front of a snowy surface, in the painting itself: its pixels (by their colours, in a box) take no snow
# but on their top row (its own cap); the surface's snow behind it stops at its edges (the lamp's arm before B's coping, D2)
FRONT = [((960, 150, 1012, 185), [(50, 54, 90), (60, 59, 91), (74, 73, 110), (84, 78, 111), (50, 45, 75)])]
# a sprite drawn over the street's faces (z 1.1) that the snow passes in front of: the snow there drawn over it (alpha 253, with
# the snow on the comps' rails): the wall camera under the arcade's gutter, behind the lip hanging over the eave (R6C, D7)
OVER = [(1308, 384, 1323, 401)]
ARCADE = (1356, 790)                # the arcade's pillar foot: the walk's snow runs on before its opening, its edge along the
                                    # street (toward the vanishing point), not up the picture (G8: a vertical cut at x 1356);
                                    # drawn over the doorway's sill (alpha 253, with the snow on the comps' rails)


def front_mask():
    """FRONT's objects: their pixels in the 14 h painting (each colour within 6), less each column's top row."""
    lit = np.asarray(Image.open(os.path.join(EDITS, 'snow_in14.webp')).convert('RGB')).astype(int)
    out = np.zeros((IH, IW), bool)
    for (a0, b0, a1, b1), cols in FRONT:
        P = lit[b0:b1, a0:a1]; o = np.zeros(P.shape[:2], bool)
        for c in cols: o |= np.abs(P - np.array(c)).max(2) <= 6
        top = o.copy(); top[1:] &= ~o[:-1]                              # (its top row: the snow on it)
        out[b0:b1, a0:a1] = o & ~top
    return out


def ground_fill(M, C, G, kerb, g):
    """The ground's snow where its drafts left it bare against the physics (M, C, G changed in place, after the tones): each
    kerb's lip (3 px over its face's top) and buried foot (5 cm), and the bare gutter under it (the face's middle stays the
    painter's); the FILL boxes' bare ground; the walk before the arcade's opening. Their tones are the snow's next to them,
    its grain kept (no colour smeared along a column or a row): a foot and its gutter the road's just under them, moved up by
    the run's height in each column, a lip the walk's just above, a gash the road's just left of it on its row, the arcade's
    walk the walk's left of x 1356 mirrored about it (each row its own pixels, the rows in step)."""
    from scipy import ndimage as nd
    face, ok = kerb; U = M & G
    lip = np.zeros((IH, IW), bool); low = np.zeros((IH, IW), bool)
    top = face & ~np.vstack([np.zeros((1, IW), bool), face[:-1]])          # (each face's first row, in its column)
    bot = face & ~np.vstack([face[1:], np.zeros((1, IW), bool)])           # (its last)
    for k in range(3): lip |= np.vstack([np.zeros((k, IW), bool), top[:IH - k]])
    lip &= ok & ~U
    low |= ok & face & ~lip & ~U
    for y, x in zip(*np.nonzero(bot)):                                    # (the gutter: the bare ground right under the face, a
        yy = y + 1                                                        # run of at most GUTTER rows)
        while yy < IH and yy <= y + GUTTER and g[yy, x] and not U[yy, x]: low[yy, x] = True; yy += 1
    gash = np.zeros((IH, IW), bool)
    for x0, y0, x1, y1 in FILL:
        z = np.zeros((IH, IW), bool); z[y0:y1, x0:x1] = True; gash |= z & g & ~face & ~U & ~low
    ys, xs = np.mgrid[0:IH, 0:IW]; ax, ay = ARCADE; s = (ay - 615) / (ax - 700)
    arc = (xs >= ax) & (ys >= np.ceil(615 + s * (xs - 700))) & ~U
    _, (iy, ix) = nd.distance_transform_edt(~U, return_indices=True)
    out = C.copy(); n = {'lip': 0, 'foot_gutter': 0, 'gash': 0, 'arcade': 0}
    def put(y, x, sy, sx, key):
        if 0 <= sy < IH and 0 <= sx < IW and U[sy, sx]: out[y, x] = C[sy, sx]
        else: out[y, x] = C[iy[y, x], ix[y, x]]
        n[key] += 1
    for sel, step, key in ((low, 1, 'foot_gutter'), (lip, -1, 'lip')):   # (per column, each run copied from beyond it)
        for x in np.nonzero(sel.any(0))[0]:
            col = sel[:, x]; d = np.diff(np.r_[0, col.astype(int), 0]); st, en = np.nonzero(d == 1)[0], np.nonzero(d == -1)[0]
            for a, b in zip(st, en):
                h = b - a
                for y in range(a, b): put(y, x, y + step * h, x, key)
    for y in np.nonzero(gash.any(1))[0]:                                 # (per row, each run copied from its left)
        row = gash[y]; d = np.diff(np.r_[0, row.astype(int), 0]); st, en = np.nonzero(d == 1)[0], np.nonzero(d == -1)[0]
        for a, b in zip(st, en):
            for x in range(a, b): put(y, x, y, x - (b - a), 'gash')
    for y, x in zip(*np.nonzero(arc)): put(y, x, y, 2 * ax - 1 - x, 'arcade')
    for sel in (low, lip, gash, arc):
        C[sel] = out[sel]; M |= sel; G |= sel
    return n


def build(names=None, verbose=True):
    """All the crops brought down, their tones, their light; returns the scene arrays (cover, colour, sources)."""
    from scipy import ndimage as nd
    own = owner(); sup, tree, city, ta = support_mask(True); kerb = kerb_mask()
    St = {'own': own, 'sup': sup, 'tree': tree, 'city': city, 'treea': ta, 'kerb': kerb}
    M = np.zeros((IH, IW), bool); C = np.zeros((IH, IW, 3)); G = np.zeros((IH, IW), bool); infos = {}
    names = names or [n for n in CROPS if os.path.exists(os.path.join(EDITS, f'snow_{n}_draft.webp'))]
    raw = {}; fam = {}
    g = ground_mask()
    for n in names:
        S = St
        if n.startswith('ground'):                                      # (a ground crop: all the ground it covers, the seams below)
            (x0, y0, x1, y1), _ = CROPS[n]; o2 = own.copy(); box = np.zeros((IH, IW), bool); box[y0:y1, x0:x1] = True
            o2[(g | kerb[0]) & box] = n; S = dict(St, own=o2)
        m, c, info = extract(n, S); infos[n] = info; raw[n] = (m, c)
        if verbose: print(n, info)
    gn = [n for n in ('groundL', 'groundM', 'groundR') if n in raw]
    if len(gn) == 3: seams(raw, g | kerb[0], infos, surfaces(kerb))
    # tones: a few families per crop (the ground's three crops pooled: no seam between them), each pixel its family's colour
    groups = [[n] for n in names if not n.startswith('ground')] + [[n for n in names if n.startswith('ground')]]
    for grp in groups:
        if not grp: continue
        mm = np.zeros((IH, IW), bool); cc = np.zeros((IH, IW, 3))
        for n in grp: mm |= raw[n][0]; cc[raw[n][0]] = raw[n][1][raw[n][0]]
        if not mm.any(): continue
        k = RULES[grp[0]]['k']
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
        gr = grp[0].startswith('ground')
        if gr:                                                          # (the prints: the darkest family, if near black, softened into
            o = np.argsort(luma(cen))                                   # the next lighter one)
            if luma(cen[o[0]]) < 60: lab = np.where(lab == o[0], o[1], lab)
        cen = violet(cen)
        q = np.zeros((IH, IW), int) - 1; q[mm] = lab
        q = mode3(q, len(cen), 3, 5, 4.5) if gr else mode3(q, len(cen))
        cold = RULES[grp[0]].get('cold')
        if cold is not None:                                            # (a warm lit family on snow no light reaches: the draft's
            for f in np.nonzero((cen[:, 0] - cen[:, 2] > cold) & (luma(cen) >= VLUMA))[0]:   # reflection, painted in; its pixels
                sel = q == f; nb = []                                   # take the family most of their neighbours have)
                for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
                    sh = np.full_like(q, -1); sh[max(0, dy):IH + min(0, dy), max(0, dx):IW + min(0, dx)] = q[max(0, -dy):IH + min(0, -dy), max(0, -dx):IW + min(0, -dx)]
                    nb.append(sh[sel])
                nb = np.concatenate(nb); nb = nb[(nb >= 0) & (nb != f)]
                if len(nb):
                    to = int(np.bincount(nb, minlength=len(cen)).argmax()); q[sel] = to
                    infos.setdefault(grp[0], {})['cold'] = [int(sel.sum()), [int(v) for v in np.round(cen[f])], [int(v) for v in np.round(cen[to])]]
        if not gr and grp[0] in ('eaves', 'oden'):                      # (on the trees: the darkest family is the painter's foliage
            tz = np.zeros((IH, IW), bool)                               # lightened, not snow; a clump with no lit pixel is a ghost)
            for a0, b0, a1, b1 in TREES: tz[b0:b1, a0:a1] = True
            dk = np.argsort(luma(cen))[0]
            if luma(cen[dk]) < 60: q[tz & (q == dk)] = -1
            mm &= q >= 0
            lab2, n2 = nd.label(mm & tz, np.ones((3, 3)))
            if n2:
                lq = luma(cen)[np.clip(q, 0, len(cen) - 1)] * (q >= 0)
                mx = nd.maximum(lq, lab2, range(1, n2 + 1)); sl = nd.find_objects(lab2)
                wd = np.array([s_[1].stop - s_[1].start for s_ in sl])
                ghost = np.zeros(n2 + 1, bool); ghost[1:] = (wd < 25) & (mx < 110)
                mm &= ~ghost[lab2]
            infos.setdefault(grp[0], {})['tree_clean'] = int((tz & ~mm & (q >= 0)).sum())
        M |= mm; C[mm] = cen[q[mm]]
        if gr: G |= mm; C[mm] *= GK
        else: fam[grp[0]] = (mm, cen)
    if len(gn) == 3:
        infos['ground_fill'] = ground_fill(M, C, G, kerb, g)
        if verbose: print('ground fill', infos['ground_fill'])
    # the tops: one white balance (the oden's lit families to the eaves'), haze on the far faces, the knee under the sky
    for n, ref in WB.items():
        if n in fam and ref in fam:
            mm, cen = fam[n]; cr = fam[ref][1]; lit = cr[luma(cr) >= 140]
            if len(lit):
                tgt = lit[np.argmax(luma(lit))]
                for c in cen[luma(cen) >= 140]:
                    gn = np.clip(tgt / np.maximum(c, 1) * luma(c) / max(luma(tgt), 1), 0.9, 1.25)
                    sel = mm & np.all(np.abs(C - c) < 0.5, 2); C[sel] = np.clip(C[sel] * gn, 0, 255)
    lit14 = np.asarray(Image.open(os.path.join(EDITS, 'snow_in14.webp')).convert('RGB')).astype(float)
    for (a0, b0, a1, b1), kz in HAZE:
        z = np.zeros((IH, IW), bool); z[b0:b1, a0:a1] = True
        wall = lit14[z & ~M]; wall = wall[luma(wall) < 80]
        if len(wall):
            hz = np.median(wall, 0); sel = z & M & ~G; C[sel] = hz + kz * (C[sel] - hz)
    sun = np.asarray(Image.open(os.path.join(ROOT, 'assets', 'street_sun.webp')).convert('RGB'))[..., 0] > 60
    up = M & ~G; C[up] = knee(C[up], sun[up])
    # under the comps: none behind the glass drawn at 0.6 (its snow there was the draft's, on the panes), none on the ground
    # under a machine; over the 1.1 comps' frames (a rail, a sill, a ledge they paint too), drawn over them (H, 1.1005)
    lo, hi = comp_cover()
    rm = M & (lo | (hi & G))
    M &= ~rm; G &= M
    st = streaks(M, G); M &= ~st; G &= M
    fr = front_mask(); M &= ~fr; G &= M                                 # (an object in front cuts the snow behind it: FRONT)
    bd = sign_light()[2]; infos['sign_cut'] = int((M & bd).sum())       # (the game centre's light box, sheltered under the gutter and
    M &= ~bd; G &= M                                                    # warm: none on any of its pixels; the drafts, drawn on the old
                                                                        # lower board, took its bulbs for snow. After the tones: the
                                                                        # lean-to's families as they were)
    cut = np.zeros((IH, IW), bool)                                      # (RULES' cut: a draft's pieces on nothing, whole, above the
    for n in names:                                                     # ground (its snow there the ground crops'); after the tones,
        for a0, b0, a1, b1 in RULES[n].get('cut', []):                  # the streaks and the comps: nothing else changes)
            z = np.zeros((IH, IW), bool); z[b0:b1, a0:a1] = True; cut |= z & raw[n][0] & M & ~G
    infos['cut'] = int(cut.sum()); M &= ~cut
    H = M & hi & ~G
    for a0, b0, a1, b1 in OVER:                                         # (the snow in front of a sprite drawn over the street's faces;
        z = np.zeros((IH, IW), bool); z[b0:b1, a0:a1] = True            # a 1 px gap in a row of it closed: no light of the sprite's
        gap = z & ~M; gap[:, 1:-1] &= M[:, :-2] & M[:, 2:]; gap[:, [0, -1]] = False   # peeking through the lip)
        yy, xx = np.nonzero(gap); M[yy, xx] = True; C[yy, xx] = C[yy, xx - 1]
        H |= M & ~G & z
    ys, xs = np.mgrid[0:IH, 0:IW]; ax, ay = ARCADE; s = (ay - 615) / (ax - 700)   # (the walk's snow before the arcade's opening:
    H |= M & G & (xs >= ax) & (ys >= np.ceil(615 + s * (xs - 700)))               # its doorway's mesh, 0.82, paints its sill there)
    infos['comps'] = {'removed': int(rm.sum()), 'over': int(H.sum()), 'streaks': int(st.sum())}
    if verbose: print('comps', infos['comps'], 'off the sign', infos['sign_cut'], 'cut', infos['cut'])
    return M, C, G, H, infos


def light(M, C, G):
    """Each snow pixel's base (lit by the sky alone) and its local lights: up to two sources and how much of each."""
    from scipy import ndimage as nd
    base = C.copy(); s1 = np.zeros((IH, IW), int); s2 = np.zeros((IH, IW), int); I1 = np.zeros((IH, IW)); I2 = np.zeros((IH, IW))
    # the ground: the draft's snow is the sky's; each ground-light layer adds its light, times UG; the two strongest kept
    E = gl_layers(clean=True); names = [n for n in E if n in SOURCES]
    lum = np.stack([luma(E[n]) for n in names], 0)
    order = np.argsort(-lum, 0)
    a, b = order[0], order[1]
    la = np.take_along_axis(lum, a[None], 0)[0]; lb = np.take_along_axis(lum, b[None], 0)[0]
    ia = np.array([SOURCES.index(n) for n in names])[a]; ib = np.array([SOURCES.index(n) for n in names])[b]
    g = G & (la > 0.4)
    s1[g] = ia[g]; I1[g] = la[g]
    ok2 = g & (lb > 0.4) & (ib <= 7)
    s2[ok2] = ib[ok2]; I2[ok2] = lb[ok2]
    # (none of the arcade's magenta on the walk before its open front, game_pink: no coloured reflection on the snow, 15/12)
    # above it: each light by real proximity to its lit pixels, on the surfaces at its depth (SRC_BOXES; a '' box takes none:
    # lit from above, not by the glass or the lantern under it), whole on a run's lip, a third on its top; the lean-to's top
    # under the sky only, its lip by whatever LEAN_SRC names (nothing now: no neon's or sign's light on the snow)
    lit = np.asarray(Image.open(os.path.join(EDITS, 'snow_in14.webp')).convert('RGB')).astype(float)
    up = M & ~G
    ys, xs = np.nonzero(up)
    sy = ys.copy()
    for k in range(1, 18):                                              # (its support: the first non-snow pixel under it)
        yy = np.minimum(ys + k, IH - 1); free = ~M[yy, xs] & (sy == ys)
        sy[free] = yy[free]
    lipm = (sy > ys) & (sy - ys <= 3)
    srcmap = np.full((IH, IW), -1)
    for (x0, y0, x1, y1), n in reversed(SRC_BOXES): srcmap[y0:y1, x0:x1] = SOURCES.index(n)
    sid = srcmap[ys, xs]
    x0, y0, x1, y1 = LEAN
    inl = (xs >= x0) & (xs < x1) & (ys >= y0) & (ys < y1)
    lx = 1236; leanbox = {}
    for xe, n in LEAN_SRC: leanbox[n] = (lx, min(xe, x1)); lx = xe
    names = sorted({n for _, n in SRC_BOXES if n})
    cand = np.zeros((len(names), len(ys)))
    for k, n in enumerate(names):
        lm = np.zeros((IH, IW), bool)
        if n == SIGN: lm = sign_light()[0]
        if n in HUE_BOXES:
            a0, b0, a1, b1 = HUE_BOXES[n]; L = luma(lit[b0:b1, a0:a1]); lm[b0:b1, a0:a1] = L >= np.percentile(L, 70)
        for a0, b0, a1, b1 in LIT_BOXES.get(n, []):
            L = luma(lit[b0:b1, a0:a1]); lm[b0:b1, a0:a1] |= L >= np.percentile(L, 50)
        if not lm.any(): continue
        d = nd.distance_transform_edt(~lm)[ys, xs]
        reach = np.zeros(len(ys), bool)
        for (a0, b0, a1, b1), m2 in SRC_BOXES:
            if m2 == n: reach |= (xs >= a0) & (xs < a1) & (ys >= b0) & (ys < b1)
        reach &= ~inl
        if n in leanbox:
            reach |= inl & lipm & (ys >= 340) & (xs >= leanbox[n][0]) & (xs < leanbox[n][1])
        reach &= sid != 0
        cand[k] = np.where(reach, PROX_I0 * np.exp(-d / PROX_R.get(n, 50)) * np.where(lipm, 1.0, PROX_TOP), 0.0)
    if len(names):
        o = np.argsort(-cand, 0); ka, kb = o[0], o[1] if len(names) > 1 else o[0]
        va = cand[ka, np.arange(len(ys))]; vb = cand[kb, np.arange(len(ys))]
        ia = np.array([SOURCES.index(n) for n in names])[ka]; ib = np.array([SOURCES.index(n) for n in names])[kb]
        on = va >= 0.5
        s1[ys[on], xs[on]] = ia[on]; I1[ys[on], xs[on]] = va[on]
        o2 = on & (vb >= 0.5) & (ib <= 7)
        s2[ys[o2], xs[o2]] = ib[o2]; I2[ys[o2], xs[o2]] = vb[o2]
    return base, s1, s2, np.clip(np.round(I1), 0, 255), np.clip(np.round(I2), 0, 255)


def source_hues():
    """Each source's colour, its luma 1: the ground-light layers' own; the others read on the 14 h painting."""
    out = {}
    for n, E in gl_layers().items():
        w = luma(E); c = (E * w[..., None]).sum((0, 1)) / max(w.sum(), 1e-9); out[n] = c / max(luma(c), 1e-9)
    lit = np.asarray(Image.open(os.path.join(EDITS, 'snow_in14.webp')).convert('RGB')).astype(float)
    for n, (x0, y0, x1, y1) in HUE_BOXES.items():
        a = lit[y0:y1, x0:x1].reshape(-1, 3); L = luma(a); c = a[L >= np.percentile(L, 90)].mean(0); out[n] = c / max(luma(c), 1e-9)
    out[SIGN] = sign_light()[1]
    for n, c in HUE_FIX.items():
        c = np.array(c, float); out[n] = c / max(luma(c), 1e-9)
    for n, k in HUE_GAIN.items():
        if n in out: out[n] = out[n] * k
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
