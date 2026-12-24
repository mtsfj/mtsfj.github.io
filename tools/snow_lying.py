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
    'canopy': ((204, 480, 414, 620), (1536, 1024)),                   # (the drinks awning, its top drawn as seen from above: 16/12)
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
# his yes on Naruto's edges (16/12, « fais comme tu sens du moment que ça rend bien »): snow on the terrace's sloping parapet,
# the balcony's top rail and floor edge and the end windows' sills only, never on his windows, the balcony's or the terrace's
# floor or the roof garden: RULES' free polygons lift the boxes there (the lines measured on the 14 h painting)
NAR_L = lambda x: round(136 - (x - 1150) * 1.011)      # (the terrace parapet's top edge: 1150 -> 136 ... 1240 -> 45)
NAR_R = lambda x: round(271 - 0.767 * (x - 1156))      # (the balcony's top rail, its side: 1156 -> 271 ... 1235 -> 211)
NAR_F = lambda x: round(263 - 0.72 * (x - 1236))       # (the balcony floor's front edge, its side)
# per crop: T the lightening (luma levels) that marks the snow; no: boxes the survey says NO to (sheltered, lit, vertical);
# up: how far snow may rise over the sky above its support (px); k: tone families; cut: the draft's pieces that lie on nothing
# (on a figure, a bicycle, a bare wall), taken off whole after the tones (the crop's families as they were: build); cold: no light
# lies on the crop's snow, so a lit family warmer than that (R - B) is the draft's painted reflection: its pixels take the family
# they lie in (build); free: polygons where the never-touch boxes are lifted (his yes, scene px)
RULES = {
    'eaves': dict(T=30, up=11, k=6, no=[[(0, 458), (100, 481), (140, 490), (140, 590), (0, 590)],   # (the dojo's front and the
                                        [(140, 482), (230, 500), (232, 590), (140, 590)],       # dagashi-ya's, under the eave's and the
                                        (300, 575, 392, 590),                                   # sign box's top edges: their caps whole)
                                        (184, 49, 197, 56)],                        # (a speck off the gutter's end: it floats)
                  chroma=[((10, 452, 104, 484), 50)],     # (the dojo's eave: its pillow over the lit edge, ~5 cm at 105 px/m)
                  cut=[[(226, 534), (301, 549), (301, 592), (226, 592)],              # (the drinks canopy, above the eye line: no
                       [(300, 549.5), (393, 564.5), (393, 592), (300, 592)]]),         # slab on its near end's verge, no teeth hanging
                                                                                        # between the tile ends: its ridge on their tops)
    'oden': dict(T=30, up=8, k=6, no=[(440, 548, 600, 640), (330, 545, 440, 640)],
                 thin=[((556, 400, 600, 448), 2, 'top'), ((488, 448, 600, 464), 3, 'mound'),    # (the study building's roof, 30 px/m: the
                       ((488, 464, 602, 470), 2, 'cap'), ((602, 464, 618, 488), 2, 'top'),     # bonsai 5-8 cm, each planter's shrubs a mound
                                                                                               # of the draft's, 10 cm at most, thinner down
                                                                                               # their shoulders, no outline, no stripe on
                                                                                               # their rims seen from below; the coping, and
                                                                                               # round the corner where the roof's side
                                                                                               # recedes (above his study); zones apart)
                       ((330, 390, 470, 476), 5, 'head'), ((330, 476, 420, 535), 5, 'head')],   # (the oden's tree, 54 px/m: its clumps 5 px,
                                                                                               # as the near left tree's 9 at 105 px/m)
                 tone=[((330, 390, 470, 476), (424, 478, 500, 545)), ((330, 476, 420, 535), (424, 478, 500, 545)),   # (its caps'
                       ((602, 464, 618, 488), (488, 464, 600, 470))],                          # tops as light as the roof's snow below them;
                                                                                               # the coping's corner as its front)
                 chroma=[((600, 464, 618, 488), 20)],                                          # (the corner's cap, faint in the draft)
                 cut=[(358, 510, 396, 536),           # (the tree's lowest clump, on a dark branch under the crown: it floated)
                      (486, 438, 606, 448)]),         # (over the planters, under the bonsai's crown: nothing floats)
    'canopy': dict(T=30, up=4, k=8, no=[],                             # (the drinks awning, 90 px/m: its sloped boards and the strip
                   own=[[(226, 530), (393, 558), (393, 565), (300, 553), (300, 563), (260, 555), (226, 546)]],   # behind its tile ends,
                   never_ok=['screen'],                                 # its tile ends' tops: its own pixels only, under the screen's
                   knee=False, litv=(0.5, 0.14, 0), soften=[((297, 551, 301, 553), 2)]),   # frame, none of the frame's; the eaves' snow there no longer.
                                                                        # 16/12: the draft's lightness and tone steps kept, rounded
                                                                        # over the boards, a cap on each tile; its lit families toward
                                                                        # lavender-white, not a salmon plank against the pink siding;
                                                                        # 17/12: the dark notch where its roll meets the tile ends, softened)
    'cherry': dict(T=26, up=8, k=6, no=[(843, 153, 921, 190), (1010, 72, 1020, 108), (843, 135, 860, 156), (911, 140, 914, 156)],   # (17/12: the
                                                                                            # lamp head's rounded end and the joint's shoulder: they shed)
                   thin=[((740, 40, 1020, 470), 2, 'tree'),                                                  # (its clusters: 21 px/m;
                                                                                            ((914, 120, 922, 156), 3, 'edge'),        # the lamp's arm, 7 px: a cap,
                                                                                            ((990, 80, 1020, 145), 6, 'edge')]),      # not a pillow; B's steep top)
    'centre': dict(T=30, up=6, k=6, no=[(846, 445, 903, 503), (800, 600, 930, 700), (776, 596, 788, 610), (995, 550, 1003, 650),   # (a lit pane, moved; B's window frame;
                                        (952, 470, 1012, 500)],                                                                      # B's lower balcony: under the slab above)
                   cut=[(740, 636, 761, 646), (761, 619, 773, 624), (774, 611, 791, 614),      # (the road's end: a frame round the walk's edge, the
                        (954, 647, 1002, 690), (979, 640, 1002, 647)],                         # walk's own snow the ground's; a saucer on the dark
                                                                                               # wall; a strip on the door; B's bicycle under its
                                                                                               # tops: the drafts' frost on its basket and frame,
                                                                                               # wings on its fenders)
                   alt=[((950, 630, 1002, 650), 'groundR')],                                   # (B's shop sill and the bicycle's tops: this draft
                                                                                               # draws them 9 px low, the ground's in place)
                   thin=[((748, 420, 840, 600), 4, 'all'), ((840, 420, 946, 600), 4, 'all'),      # (the back house, the Centre: 24-28 px/m, 12-19 cm;
                         ((950, 630, 995, 642), ('win_b_shop', 1), 'over'),                           # B's sill and bicycle by the walk, 16 px/m, over
                         ((956, 642, 963, 648), ('win_b_shop', 2), 'over'),                           # the edges its shop's light paints: the sill at the
                         ((963, 642, 980, 647), ('win_b_shop', 2), 'over')],                          # eye line, a 1 px lip; the saddle, the crate's rim, 2)
                   sub=[(736, 845), (840, 1016)], reach=24, scales=(0.96, 0.97, 0.98, 0.99, 1.0, 1.01, 1.02, 1.03, 1.04),   # (each building
                   minpc=8, warm=((748, 420, 842, 600), 40), minbox=[((950, 630, 1026, 700), 12)],    # registered on its own; no dashes, no lit-pane specks;
                   neutral=[(950, 630, 1002, 650)]),                                              # on B's bicycle, none under 12 px: B11; its tops and
                                                                                                  # the sill, the lit snow's tone, not the shop's warmth)
    'house': dict(T=30, up=6, k=6, no=[('comp', 'z4_emblem', 456), (776, 596, 788, 610), (772, 545, 792, 570),         # (the ball sign but its cap; the lantern; the banner's face;
                                       (744, 480, 754, 512), (754, 486, 788, 490), (754, 490, 788, 512), (827, 425, 830, 483), (836, 425, 840, 483),   # 17/12: the
                                       (788, 483, 870, 500), (792, 540, 842, 552)],            # eave's end face and underside, the crest's steep flanks: they
                                                                                               # shed; the beam under the gable's overhang and the lattice's
                                                                                               # top rail under the balcony: sheltered)
                  cut=[(900, 440, 911, 457), (919, 453, 925, 457), (774, 572, 787, 578), (790, 486, 799, 497), (853, 491, 870, 494),
                       (861, 487, 870, 491), (878, 484, 907, 500), (907, 483, 946, 489), (866, 500, 882, 511),
                       (889, 444, 902, 456)],                                                  # (17/12: the ball's bracket: its 1 px line against the
                                                                                               # ball's top read as a leftover of its old ring; a bar down Red's left shin,
                                                                                               # a lump between his feet; a lump on the back house's wall, no ledge; the hood's
                                                                                               # curled end, its lip under the ball, the eave's end behind the ball's rim; under
                                                                                               # the Centre's red band, its shadow: it overhangs)
                  thin=[((744, 425, 788, 512), 'tones', 'roof'), ((744, 512, 788, 536), 3, 'foot'),   # (the back house's verges: their tones for the ledges, their caps LIFT's,
                        ((744, 536, 788, 556), 2, 'ledge'), ((744, 556, 788, 570), 2, 'ledge'), ((744, 570, 788, 600), 3, 'foot'),   # its pent roof and the door's hood
                        ((788, 536, 792, 556), 2, 'ledge'), ((788, 570, 842, 600), 3, 'foot'),   # 2 px, 3 where the draft's lumps (the pent roof: LIFT's;
                        ((788, 500, 842, 536), 3, 'foot'), ((853, 425, 946, 480), 3, 'edge'),   # the banner's bar to its end; the gable's beam: bare);
                        ((870, 480, 946, 500), 3, 'foot'),                                     # its sills, the Centre's coping: far, over the eye line, a 2-3 px profile)
                        ((853, 440, 894, 470), ('z4_emblem', 40, 0), 'sphere'),                # (the Pokéball sign: bare, the owner's call of 16/12: T0 0)
                        ((840, 500, 910, 560), (170, 4), 'face')], cover=True,  # (the awning: the painting draws its shell seen from
                  minpc=8, warm=((748, 420, 842, 600), 40, [(788, 556, 842, 570)]), over=[(788, 556, 842, 570)], unlit=[(760, 554, 880, 560)],   # above: snow over its lit top, not its steep front;
                  neutral=[(846, 440, 896, 458), ((846, 440, 887, 460), 40)]),                 # the pent roof over the lantern's glow: its snow kept,
                                                                                               # drawn over the glow, the roof's tones;
                                                                                               # the ball's cap and the verge beside it in the lit tone)
    'bpar': dict(T=26, up=8, k=4, no=[(1018, 72, 1022, 108)], cover=True),               # (B's parapet: the pole's own face bare;
                                                                                # its cap: LIFT's, 17/12)
    'rtop': dict(T=30, up=10, k=6, no=[(1020, 72, 1024, 108)],                  # (down the pole's side, under its cap)
                 thin=[((1070, 210, 1120, 258), 4, 'all'), ((1050, 236, 1130, 300), 3, 'all')],   # (C's sill and floor band: 3-5 cm at 85 px/m;
                                                                                # Naruto's parapet: its cap, LIFT's)
                 free=[[(1118, 24), (1131, 24), (1131, NAR_L(1131) - 9), (1236, NAR_L(1236) - 9), (1236, NAR_L(1236) + 3),
                        (1118, NAR_L(1118) + 3)],                               # (the parapet's top, C's top to its corner)
                       [(1148, NAR_R(1148) - 6), (1236, NAR_R(1236) - 6), (1236, NAR_R(1236) + 4), (1148, NAR_R(1148) + 4)],
                       [(1148, NAR_F(1148) - 5), (1236, NAR_F(1236) - 5), (1236, NAR_F(1236) + 6), (1148, NAR_F(1148) + 6)],
                       [(1131, 56), (1143, 56), (1143, 70), (1131, 70)]]),
    'atop': dict(T=30, up=12, k=6, no=[(1356, 298, 1408, 316)],                 # (the stand's crossbar, sheltered by the unit)
                 cut=[(1304, 276, 1310, 296), (1323, 276, 1332, 296),           # (the vent hood's sides, under its cap; the end block's post
                      (1236, 28, 1239, 33), (1320, 182, 1357, 183)],                         # kept 2 px (its notch: the coping's cap), the
                                                                                # room sill's loose top pixels)
                 thin=[((1236, 24, 1239, 40), 2, 'all'), ((1236, 24, 1248, 52), 4, 'all'),       # (Naruto's edges: the parapet's end
                       ((1236, 203, 1284, 216), 3, 'all'), ((1236, 259, 1284, 272), 3, 'all'),   # block and its post, the balcony's rail
                       ((1294, 178, 1364, 192), 4, 'all')],                                       # and floor edge, the room's sill)
                 seat=[((1356, 180, 1446, 226), 5),                             # (the outdoor unit: a 5 px cap standing on its top edge, 5-6 cm)
                       ((1310, 274, 1323, 294), 2, 11, 'one')],                 # (the vent hood, dim at 14 h: 2 px on its top edge, one tone, none down its sides)
                 free=[[(1236, 24), (1254, 24), (1254, 52), (1236, 52)],        # (the parapet's end block; the balcony's top rail and floor
                       [(1236, 203), (1284, 203), (1284, 215), (1236, 215)], [(1236, 259), (1284, 259), (1284, 272), (1236, 272)],
                       [(1294, 180), (1364, 180), (1364, 192), (1294, 192)], [(1384, 133), (1430, 133), (1430, 144), (1384, 144)]]),
                                                                                # edge, its front; the two end windows' sills)
    'ramen': dict(T=30, up=12, k=5, cold=40, no=[(1152, 300, 1280, 326), [(1152, 326), (1236, 326), (1236, 470), (1152, 470)],   # (its sign box
                                        [(1110, 399), (1152, 377), (1152, 470), (1110, 470)],   # under the balcony from x 1152, where its shelter
                                        [(1300, 404), (1456, 375), (1456, 470), (1300, 470)], (1115, 470, 1300, 600)],    # starts; left of it its top
                  thin=[((1060, 435, 1120, 475), 5, 'all'), ((1072, 396, 1112, 430), 3, 'base'),     # only, not its face; the GAME sign
                        ((1142, 355, 1152, 400), 0, 'taper')],                                       # (17/12: its cap's last 10 px
                                                                                               # thinning to its top row under the
                                                                                               # balcony's edge: no square end)
                  free=[[(1074, 418), (1108, 401), (1108, 410), (1074, 427)]]),   # under the gutter's edge;
                                                                                # the shop's front, from x 1115: the side door's hood keeps its
                                                                                # cap; cold: the sign top's red underside the draft's, the sign
                                                                                # lights no snow. Ichiraku's side eave: 6 cm at 90 px/m; the
                                                                                # tall window's sill, its cap 3 px, 3.5 cm: an edge, not his
                                                                                # pane, his yes of 16/12 on the sills, the box lifted there;
                                                                                # unlit: its dim pane would not light it like C's top one)
    'lean': dict(T=30, up=12, k=5, cold=40, sub=[(1236, 1456)], reach=24, scales=(0.99, 1.0, 1.01),   # (17/12: the light snow's draft, its
                                                                                               # sheet 5-6 px off: registered on the sheet's
                                                                                               # columns, a longer reach)
                 no=[(1356, 298, 1408, 316), [(1300, 404), (1456, 375), (1456, 470), (1300, 470)],   # (the stand's crossbar, as atop's;
                                                                                               # the GAME sign under its edge (the old
                                                                                               # board's; the taller one's pixels: build);
                                       (1236, 330, 1246, 372),                                 # Ichiraku's sign box's end; the gutter's
                                       [(1236, 407), (1456, 321), (1456, 470), (1236, 470)]]), # face, under its lit top lip: the snow
                                                                                               # stops on the lip, the face stays dark)
    'groundL': dict(T=30, L=82, up=4, k=6, no=[],
                    own=[[(350, 632), (399, 632), (399, 668), (350, 668)]],    # (the bench by the oden and its pot: their rails' and
                    bars=[((350, 633, 387, 643), 2), ((350, 644, 385, 651), 2),     # rim's snow from this draft, above the ground; 5 cm
                          ((350, 653, 383, 665), 3), ((383, 650, 400, 664), 1),     # on a rail, its seat's 3 px, 1 on the flowers, 2 on
                          ((382, 664, 400, 669), 2)]),                              # the pot's rim: two tones, soft ends)
    'groundM': dict(T=30, L=82, up=4, k=6, no=[]),
    'groundR': dict(T=30, L=82, up=4, k=6, no=[(1160, 728, 1232, 740),          # (Ichiraku's step: under the noren, warmed by the door,
                                                (1190, 738, 1240, 753)],        # and swept to its end: an open shop clears its step;
                    drop=[((1110, 725, 1275, 778), 400)]),                      # 17/12, the light snow's draft: the strip the eave, the
                                                                                # balcony and the lean-to shelter along the walls, bare,
                                                                                # its drip line the draft's; its islands on the step's
                                                                                # face and at the column's foot dropped)
}
# (17/12, the right side's review) B's shop window: the draft's line under its lintel, on the glass side, lies on nothing
RULES['centre']['cut'] = RULES['centre']['cut'] + [(954, 549, 1000, 562)]
# B's lower balcony, under the upper one's slab, its handrail too, and the bands under each balcony (the string course
# from the pole down to B's corner, the band under the lower slab): sheltered, bare, no thin even line
RULES['cherry']['no'] = RULES['cherry']['no'] + [(956, 434, 1006, 462), [(1008, 343), (1018, 343), (958, 401), (948, 401)], (1004, 324, 1022, 340)]
RULES['centre']['no'] = RULES['centre']['no'] + [(946, 462, 1018, 516)]
# the tops stay on top (copings, caps, the lamp's housing, the lean-to's gutter): per column, the snow that reaches more than
# `lip` px below the painter's top edge (the first pixel of the street layer under the sky) is lifted onto it, its colours kept
# top to bottom, the painter's pixels back under the lip (crop: [(box, lip), ...])
RD_A, RD_B = 7, 5
RIDGE = 8   # a coping's ridge at most 8 px over its edge (10 cm at 85 px/m: the buildings review, B3)
# (17/12, the owner on the right buildings' top edges: « mal fait juste », a thin even stroke read as an outline drawn on the
# edge. Their caps now a layer: the front coping 6-8 px (7-9 cm at 87 px/m, the nearest top), C's top 4-6, Naruto's sloping
# parapet 3-5 far to 5-6 near on its freed band, its tones those of C's sloping roof beside it; each a lit top, a body and a
# shaded underside, its lumps the draft's)
CAP = dict(under=1, span=(1, 1), lumps=31)
NAR_A = (1124, 164, 1232, 49)       # (the parapet's lit arris, measured on the 14 h painting: 1124 -> 164 ... 1232 -> 49)
NAR_H = (4, 7)                      # (its cap far, near: the guard holds it on the freed band, 6 at most there)
# (17/12, the back house's roof behind the Poké Ball, 24-28 px/m: a grey stroke of one tone, 3-4 px end to end. Its two verges
# and the crest's top now a layer: 3 px, 4 where the draft's lit top thickens, 2 on the crest, the lit tone over a soft shaded
# underside, the draft's other specks over the edge dropped; its end rounding on the eave's corner, none down the end's face.
# Its pent roof the same layer, 2-4 px, end to end over the lantern's glow; the beam under the gable's overhang and the lattice's
# rail under the balcony bare: five light strokes stacked on the façade, now three)
HCAP = dict(CAP, span=(0, 1), gap=1, q=(0.85, 0.8, 0.7), lit=1, same='house', core=200, only=1)
# (17/12, the street lamp's head, alone on the sky at the top right of the phone at rest: a 1 px light line between two dark rows,
# looping down its rounded left end to the glass, an outline. Now a cap on its top only, 3-4 px at about 80 px/m (4-5 cm), the
# draft's lit top over a shaded underside, never its pillow; its ends rounding on the top's corners, nothing down its end)
LCAP = dict(CAP, span=(0, 1), gap=1, q=(0.8, 0.7, 0.5), lit=1, core=190, only=1, ends=(3, 2))
C_SLOPE = [(1109, 80), (1120, 66), (1121, 66), (1121, 80)]   # (17/12: C's sloping band runs up into its top's cap: its snow
                                    # kept to the corner, no more cut short in a rounded end where that cap's box ends)
NAR_LUMPS = ('eaves', (236, 60, 372, 270), 15, 87 / 105)   # (17/12, still a ruler: its lumps those of the left roof's draft
                                    # snow at 105 px/m, brought to 87, its lit top as deep as that draft's; its low end
                                    # thinning: C's slope beside it, the same draft, has no lumps to lend: ±1 px over 50)
LIFT = {'rtop': [((1060, 38, 1065, 160), 1, 'ridge'), ((1065, 38, 1143, 80), 1, 'ridge_x', RD_B, dict(CAP, keep=[C_SLOPE])), ((1018, 30, 1068, 72), 1, 'ridge_s', 4),
                 ((1124, 24, 1237, 175), 1, 'ridge_x', NAR_H[1], dict(CAP, under=0, line=NAR_A, h0=NAR_H[0], ref=(1063, 76, 1113, 152), guard=1,
                                                                       relief=NAR_LUMPS, taper=12))],
        'atop': [((1230, 28, 1248, 60), 1, 'ridge', 5), ((1248, 28, 1456, 60), 1, 'ridge_d', RD_A, CAP)],                          # ('ridge': a coping's straight
                                                                                        # top, its line and tones evened along it,
                                                                                        # at most RIDGE px or the given height: the
                                                                                        # pole's dome 4 (squeezed, its lit top
                                                                                        # kept: 'ridge_s'); 16/12: « gradient
                                                                                        # profondeur taille des objets »; the
                                                                                        # caps' heights 17/12: above)
        'cherry': [((860, 120, 911, 156), 1, 'ridge_d', 3, LCAP), ((914, 125, 925, 156), 1)],
        'house': [((754, 425, 827, 488), 1, 'ridge_d', 3, dict(HCAP, ends=(3, 0))), ((830, 425, 836, 483), 1, 'ridge_d', 2, dict(HCAP, span=(0, 0))),
                  ((840, 425, 853, 483), 1, 'ridge_d', 3, HCAP),
                  ((788, 556, 880, 570), 1, 'ridge_d', 3, dict(HCAP, span=(1, 1), core=140, only=0, line=(788, 562, 880, 562), win=(4, 4)))],
        'ramen': [((1236, 340, 1456, 412), 3)], 'lean': [((1236, 340, 1456, 412), 3)]}
# (17/12, the right side's review) B's coping left of the pole, above the lamp's arm: a level top seen in recession, its cap
# a layer standing on its lit arris, no more a flat pink band down its face; the bpar draft's own cap laid row by row
# (steeper than 45 degrees): 5 px wide near the pole, 4 at the step at x 994, the draft's snow down the face beside it and
# on the step's face dropped. Under the arm, the draft's own lumpy cap as it was
B_TOP = (996, 122, 1021, 80)       # (its lit arris' inner edge over the arm, measured on the 14 h painting)
RULES['bpar']['no'] = RULES['bpar']['no'] + [[(997, 122), (1022, 80), (1030, 80), (1030, 148), (997, 148)], (986, 126, 999, 143)]
LIFT['bpar'] = [((986, 74, 1024, 126), 1, 'ridge_x', 4, dict(CAP, under=0, line=B_TOP, h0=5, rows=1))]
# Naruto's balcony: a rounded cap on its top rail, side and front, 3 px at the wall to 4 at the corner, and on its slab's
# front nose, 4 px with the draft's drips (no more a 1-2 px stroke round it: the balcony read as outlined), each standing
# on its edge, from the rtop and atop drafts, on their freed bands only; the side nose as it was (a cap over it would
# stand on his window)
RULES['atop']['thin'] = [z for z in RULES['atop']['thin'] if z[0] not in ((1236, 203, 1284, 216), (1236, 259, 1284, 272))]
NAR_RAIL = dict(CAP, ref=(1063, 76, 1113, 152), guard=1, relief=NAR_LUMPS)   # (its tones C's slope's as the parapet's, the
                                                                            # front's the roofline's above it)
LIFT['rtop'] = LIFT['rtop'] + [((1150, 200, 1236, 282), 1, 'ridge_x', 4, dict(NAR_RAIL, line=(1160, 268, 1220, 223), h0=3))]
LIFT['atop'] = LIFT['atop'] + [((1236, 200, 1282, 216), 1, 'ridge_x', 4, dict(NAR_RAIL, ref=(1250, 28, 1456, 52), line=(1236, 211, 1281, 211))),
                               ((1236, 250, 1283, 272), 4, 'ridge_d', 4, dict(CAP, guard=1, ref=(1250, 28, 1456, 52), line=(1236, 262, 1282, 262), near=8))]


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
    yy, xx = np.mgrid[0:IH, 0:IW]                                       # (and its back right of the outdoor unit, over y 300: the
    o[(xx >= 1405) & (yy >= 270) & (yy < 300) & (yy >= 278 + 0.39 * (1456 - xx))] = 'lean'   # sheet one draft, no seam)
    city = support_mask(True)[2]
    hb = np.zeros((IH, IW), bool); hb[425:600, 744:946] = True           # (the back house and the Centre, from their own tighter
    up6 = city.copy()                                                   # draft: their buildings and 6 px of air over their tops)
    for k in range(1, 7): up6[:-k] |= city[k:]
    o[hb & up6] = 'house'
    for x in range(942, 1020):                                          # (B's parapet, its own draft: per column, 8 px over the
        col = city[:, x]; y = 40                                        # building's top edge (its first pixel with 12 under it,
        while y < 300 and not (col[y] and col[y:y + 12].all()): y += 1  # not the lamp's arm) to 5 under it)
        if y < 300: o[max(0, y - 8):(min(y + 26, 146) if x >= 990 else y + 6), x] = 'bpar'   # (its steep top: 26 under, the face bare)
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


_ROOF = {}   # (a roof's two tones, read off its first zone and kept for its others: thin() 'roof')


def thin(m, Dd, zone, t, kind, x0, y0, sup, S):
    """Real thickness where the draft overdid it (far surfaces: check.md 1.6): each column's run of snow in the zone kept
    t px tall, its colours resampled top to bottom (its lit top, its shaded lip), on what it rests on: lowered past any
    air under it. 'tree': only the runs that rest on the far tree itself, not on the street layer in front of it (the lamp's
    housing keeps its pillow); a touch of 1 px, 2 where the draft's clump was 6 px or more, in the run's lightest colour (no
    two-tone scallops). 'cap': t px laid on the support's own top pixels (nothing over the sky beside a small far crown), all
    in the run's lightest colour (one lit tone). 'top': one such cap a column, on the topmost support pixel in the zone. 'base':
    the run's colours squeezed into its last t px (on the edge it stands on, whatever is behind it)."""
    a0, b0, a1, b1 = zone; H, W = m.shape
    m = m.copy(); Dd = Dd.copy()
    if kind == 'crown':                                                 # ('crown': t px on each column's top edge in the zone, where
        cz = np.asarray(Image.open(os.path.join(ROOT, 'assets', 'layer_city_off.webp')).convert('RGBA'))[..., 3] > 0   # the street
        cz = cz[y0:y0 + H, x0:x0 + W]                                   # layer's drawn pixels start under the air (a planter's
        y = max(0, b0 - y0); ye = min(H, b1 - y0); caps = {}            # shrubs; not under a trunk), in the lightest colour the draft
        for x in range(max(0, a0 - x0), min(W, a1 - x0)):               # painted in that column, or its nearest column's: a whole cap
            st = [r for r in range(y, ye) if cz[r, x] and r > 0 and not cz[r - 1, x]]   # on each top where the draft combed it; all
            ys = np.nonzero(m[y:ye, x])[0]; m[y:ye, x] = False          # else there dropped)
            if st: caps[x] = (st[0], Dd[y + ys, x][np.argmax(luma(Dd[y + ys, x]))].copy() if len(ys) else None)
        have = [x for x in caps if caps[x][1] is not None]
        for x, (s0, top) in caps.items():
            nb = [caps[u][0] for u in (x - 1, x + 1) if u in caps]
            if (nb and max(abs(s0 - v) for v in nb) > 2) or not have: continue   # (none where the top falls steeper than 2 px a column)
            if top is None: top = caps[min(have, key=lambda u: abs(u - x))][1]
            m[s0:min(ye, s0 + t), x] = True; Dd[s0:min(ye, s0 + t), x] = top
        return m, Dd
    if kind == 'mound':                                                 # ('mound': the draft's own snow on each top edge (the street
        cz = np.asarray(Image.open(os.path.join(ROOT, 'assets', 'layer_city_off.webp')).convert('RGBA'))[..., 3] > 0   # layer's, as
        cz = cz[y0:y0 + H, x0:x0 + W]; md = m.copy()                    # 'crown'), from at most 2 px over it (its lumpy top) to t px
        y = max(0, b0 - y0); ye = min(H, b1 - y0); tops = {}            # into it where the top is flat, 2 where it falls 1 px a
        for x in range(max(0, a0 - x0), min(W, a1 - x0)):               # column, 1 where 2, none steeper: a mound on a shrub, thinner
            st = [r for r in range(y, ye) if cz[r, x] and r > 0 and not cz[r - 1, x]]   # down its rounded shoulders, no outline down
            m[y:ye, x] = False                                          # its sides; only where the draft has snow (its lumpy lower
            if st: tops[x] = st[0]                                      # edge), none under a trunk)
        for x, s0 in tops.items():
            nb = [tops[u] for u in (x - 1, x + 1) if u in tops]
            fall = max(abs(s0 - v) for v in nb) if nb else 9
            tt = t if fall == 0 else (min(t, 2) if fall <= 1 else (1 if fall <= 2 else 0))
            if not tt: continue
            r0, r1 = max(y, s0 - 2), min(ye, s0 + tt)
            m[r0:r1, x] = md[r0:r1, x]
        return m, Dd
    tree = S['tree'][y0:y0 + H, x0:x0 + W] if 'tree' in S else np.zeros_like(m)
    city = S['city'][y0:y0 + H, x0:x0 + W] if 'city' in S else np.zeros_like(m)
    if kind == 'face':                                                  # (a surface the painting draws seen from above, an awning's
        lt, tt = t                                                      # shell, its dark red: the draft's snow over it where the draft
        im = np.asarray(Image.open(os.path.join(EDITS, 'snow_in14.webp')).convert('RGB')).astype(float)   # lit it, luma lt or
        im = np.concatenate([im, np.repeat(im[-1:], 8, 0)], 0)[y0:y0 + H, x0:x0 + W]             # more (its top), not where it
        sh = (im[..., 0] - im[..., 2] > 12) & (luma(im) < 110)          # shaded it (the pillow's rounded front, the steep part:
        z = np.zeros_like(m); z[max(0, b0 - y0):max(0, b1 - y0), max(0, a0 - x0):max(0, a1 - x0)] = True   # thinner as it steepens,
        keep = m & z & sh & (luma(Dd) >= lt); kc = Dd[keep].copy()      # to nothing); the rest as 'all', tt px: its profile, the
        m, Dd = thin(m, Dd, zone, tt, 'all', x0, y0, sup, S)            # ledges behind it)
        m[keep] = True; Dd[keep] = kc
        return m, Dd
    if kind == 'roof' and t == 'tones':                                 # ('tones': the roof's two tones only, read as its first zone's
        thin(m, Dd, zone, 'slope', 'roof', x0, y0, sup, S); return m, Dd   # caps would be, for its ledges; its snow left to ridge_d)
    if kind == 'roof':                                                  # (a far roof's verge seen from below, its top edge under the
        mode = t                                                        # sky: the draft's snow on it, its lit core only, not its thick
        y_, ye_ = max(0, b0 - y0), min(H, b1 - y0)                      # shaded pillow (the slab). Per column: its rise over the
        L = luma(Dd)                                                    # silhouette where the draft's snow starts (its own top contour,
        def prof(x):                                                    # 1-2 px), its depth on the verge where the draft stays lit
            col = city[y_:ye_, x]                                       # (luma 200: 2-3 px); both a median over 5 columns, no teeth.
            if not col.any(): return None                               # 'crest': a ridge ornament, the top 2 px of its flat top only,
            s = y_ + int(np.argmax(col))                                # none down its flanks (vertical: they shed)
            if s == y_ and y_ > 0 and city[y_ - 1, x]: return None
            dt = next((y for y in range(max(0, s - 4), min(H, s + 3)) if L[y, x] >= 175 and Dd[y, x, 1] >= 140), s)
            c = 0
            while s + c < H and L[s + c, x] >= 200: c += 1
            return s, s - dt, c
        P_ = {x: prof(x) for x in range(max(0, a0 - x0 - 2), min(W, a1 - x0 + 2))}
        caps = {}
        for x in range(max(0, a0 - x0), min(W, a1 - x0)):
            pr = P_.get(x)
            if pr is None: continue
            s = pr[0]
            has = m[max(y_, s - 3):min(ye_, s + 7), x].any()
            m[y_:ye_, x] = False
            if not has: continue
            nb = [P_[u] for u in range(x - 2, x + 3) if P_.get(u) is not None and abs(P_[u][0] - s) <= 3]
            hh = int(min(max(np.median([q[1] for q in nb]), 1), 2)); dd = int(min(max(np.median([q[2] for q in nb]), 2), 3))
            if mode == 'crest': hh, dd = 1, 1
            caps[x] = (s, hh, dd)
        if mode == 'crest' and caps:
            top = min(v[0] for v in caps.values())
            caps = {x: v for x, v in caps.items() if v[0] <= top + 1}
        if (x0, y0) not in _ROOF and caps:                              # (its two tones, one sky over both verges: the lightest of the
            cs = np.concatenate([Dd[s:s + 4, x] for x, (s, hh, dd) in caps.items()])   # draft's core on the roof's first zone, and
            lc = luma(cs); sh = cs[(lc >= 185) & (lc < 200)]                # its first shade under it (the median of luma 185-200), the
            _ROOF[(x0, y0)] = (cs[np.argmax(lc)].copy(), np.median(sh, 0) if len(sh) else cs[np.argmax(lc)].copy())   # same on the others)
        lit, shade = _ROOF.get((x0, y0), (None, None))
        if mode != 'crest':                                             # (steeper than 63 deg: it sheds, as 'edge'; a stub of under 4
            st = {x for x, (s, hh, dd) in caps.items()                  # columns left at a curled end goes with it)
                  if any(u in caps and abs(s - caps[u][0]) > 2 for u in (x - 1, x + 1))}
            caps = {x: v for x, v in caps.items() if x not in st}
            xs = sorted(caps); seg = []
            for x in xs + [None]:
                if seg and (x is None or x != seg[-1] + 1):
                    if len(seg) < 4:
                        for u in seg: caps.pop(u)
                    seg = []
                if x is not None: seg.append(x)
        for x, (s, hh, dd) in caps.items():
            n0, n1 = s - hh, s + dd
            m[n0:n1, x] = True; Dd[n0:n1, x] = lit
            if dd >= 2 and L[n1 - 1, x] < 205: Dd[n1 - 1, x] = shade    # (its lower row in the shade where the draft's shading starts
        return m, Dd                                                    # there: never a dark lip)
    if kind == 'ledge':                                                 # (a ledge on a wall (a pent roof, a hood, a beam under an eave),
        y_, ye_ = max(0, b0 - y0), min(H, b1 - y0)                      # far, over the eye line: t px on the foot of the draft's lit
        L = luma(Dd); info = {}                                         # body (its px lit 125 or more), that foot the median of its
        for x in range(max(0, a0 - x0), min(W, a1 - x0)):               # ledge's (a straight edge); 1 px more where the draft's lit
            rs = []                                                     # top rises t + 2 over it (its lumps, 2 columns or more;
            for yy in np.nonzero(m[y_:ye_, x])[0] + y_:                 # none on a 1 px line); its lit tone over the draft's own shade
                if rs and yy - rs[-1][1] <= 3: rs[-1][1] = yy           # at its foot, never a dark lip)
                else: rs.append([yy, yy])
            best = None
            for r0, r1 in rs:
                lit = [yy for yy in range(r0, r1 + 1) if m[yy, x] and L[yy, x] >= 125]
                if lit and (best is None or len(lit) > len(best[2])): best = (r0, r1, lit)
            if best is None and t == 1 and rs:                          # (a 1 px line in a shadow, the beam behind the ball sign: its
                r0, r1 = max(rs, key=lambda r: r[1] - r[0])             # longest run, lit or not)
                best = (r0, r1, [yy for yy in range(r0, r1 + 1) if m[yy, x]])
            if best is not None:
                r0, r1, lit = best; lt = r0 + int(np.argmax(L[r0:r1 + 1, x] * m[r0:r1 + 1, x]))
                info[x] = (lit[0], lit[-1], Dd[lt, x].copy())
            m[y_:ye_, x] = False
        fs = {}
        for x, (tp, ft, lc) in info.items():
            nb = [info[u][1] for u in info if abs(info[u][1] - ft) <= 2]
            fs[x] = int(np.median(nb))
        lump = {x: t > 1 and info[x][0] <= fs[x] - t - 1 for x in info}  # (the draft's lit top a px over its foot + t: a lump)
        for _ in range(2):                                              # (a 1-column gap in a lump closed, a 1-column lump dropped)
            for x in info:
                l, r = lump.get(x - 1), lump.get(x + 1)
                if _ == 0 and not lump[x] and l and r: lump[x] = True
                if _ == 1 and lump[x] and not l and not r: lump[x] = False
        lit, shade = _ROOF.get((x0, y0), (None, None))                  # (its tones the roof's: one sky over the roof and its ledges;
        for x, (tp, ft, lc) in info.items():                            # a 1 px line, sheltered under an eave, its shade alone)
            f = fs[x]; n0 = f - t + 1 - int(lump[x])
            m[n0:f + 1, x] = True; Dd[n0:f + 1, x] = lc if lit is None else lit
            if shade is not None: Dd[f, x] = shade
        return m, Dd
    if kind == 'over':                                                  # (on an edge a comp paints in its light (B's shop: its sill,
        cn, n = t                                                       # the bicycle's saddle and crate rim): n px right over the top
        cf = comp_mask(cn)[y0:y0 + H, x0:x0 + W]                        # of the comp's lowest run in the zone, a column, where the
        y_, ye_ = max(0, b0 - y0), min(H, b1 - y0)                      # draft has snow by it (from 2 px over its top to its foot);
        caps = {}                                                       # its lightest tone. None on the comp: the light on the edge
        for x in range(max(0, a0 - x0), min(W, a1 - x0)):               # stays under the snow. A cap of 2 or more: its top level, the
            ys = np.nonzero(m[y_:ye_, x])[0] + y_                       # snow's own surface, its foot on the edge (1 px over a post's
            cs = np.nonzero(cf[y_:ye_, x])[0] + y_                      # top); a lip of 1, right over the edge)
            m[y_:ye_, x] = False
            if not len(ys) or not len(cs): continue
            c = cs[-1]
            while c - 1 in cs: c -= 1
            if not ys[0] - 2 <= c - n <= ys[-1]: continue
            caps[x] = (c, Dd[ys, x][np.argmax(luma(Dd[ys, x]))].copy())
        ct = int(np.median([c - n for c, _ in caps.values()])) if n > 1 and caps else None
        for x, (c, top) in caps.items():
            n0 = c - n if ct is None else min(max(ct, c - n), c - 1)
            m[n0:c, x] = True; Dd[n0:c, x] = top
        return m, Dd
    if kind == 'sphere':                                                # (a sphere's top, a comp's (the Poke Ball sign): the draft's
        cn, deg, T0 = t                                                 # rim round it kept only where snow stays on a sphere, within
        cf = comp_mask(cn); cy_, cx_ = np.nonzero(cf)                   # deg of its top, laid on its outline (its top px down, inside
        cx = (cx_.min() + cx_.max()) / 2; r = (cx_.max() - cx_.min() + 1) / 2   # it: no halo over the sky round it), deepest at
        cm = cf[y0:y0 + H, x0:x0 + W]                                   # its top and fading out: T0 (1 - (th / deg)^2) px, at least
        y_, ye_ = max(0, b0 - y0), min(H, b1 - y0)                      # 1, at most the draft's own rim there; none down its sides)
        for x in range(max(0, a0 - x0), min(W, a1 - x0)):
            col = cm[y_:ye_, x]
            if not col.any(): continue
            tt = y_ + int(np.argmax(col)); r0, r1 = max(y_, tt - 4), min(ye_, tt + 5)
            run = np.nonzero(m[r0:r1, x])[0]
            if not len(run): continue
            top = Dd[r0 + run, x][np.argmax(luma(Dd[r0 + run, x]))].copy()
            m[r0:r1, x] = False
            th = np.degrees(np.arcsin(min(1.0, abs(x0 + x + 0.5 - cx - 0.5) / r)))
            if th > deg or T0 <= 0: continue                           # (T0 0: no cap at all, the sphere bare)
            d = min(len(run), max(1, int(round(T0 * (1 - (th / deg) ** 2)))))
            m[tt:tt + d, x] = True; Dd[tt:tt + d, x] = top
        return m, Dd
    if kind == 'end':                                                   # (the cap's rounded end over an eave's corner: the draft's
        lt = t                                                          # px lit lt or more, in the box, joined to the cap above)
        z = np.zeros_like(m); z[max(0, b0 - y0):max(0, b1 - y0), max(0, a0 - x0):max(0, a1 - x0)] = True
        k = z & (luma(Dd) >= lt)
        gap = z & ~k & ~m; gap[1:-1] &= (k | m)[:-2] & (k | m)[2:]; gap[[0, -1]] = False   # (a 1 px notch in a column closed)
        k |= gap
        from scipy import ndimage as nd
        lab, n = nd.label(k | (m & z), np.ones((3, 3)))
        if n:
            ok = np.zeros(n + 1, bool); ok[1:] = nd.maximum(m & z, lab, range(1, n + 1)) > 0
            m |= k & ok[lab]
    if kind == 'taper':                                                 # (17/12: a cap thinning into a shelter's edge at the zone's
        for x in range(max(0, a0 - x0), min(W, a1 - x0)):               # right end: each column's run its top rows only, as many as
            y = max(0, b0 - y0); ye = min(H, b1 - y0)                   # its length times the share of the zone still to its right,
            while y < ye:                                               # down to its top row: the draft's own top edge, no square end)
                if not m[y, x]: y += 1; continue
                r0 = y
                while y < ye and m[y, x]: y += 1
                keep = max(1, int(np.ceil((y - r0) * (a1 - x0 - x) / (a1 - a0) - 1e-9)))
                m[r0 + keep:y, x] = False
        return m, Dd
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
    if kind in ('edge', 'foot'):                                        # (a far cap at its depth, t px, one run a column where the
        tops = {}
        for x in range(max(0, a0 - x0), min(W, a1 - x0)):               # draft left a gap of 2 px or less (its painted tile courses):
            ys_, ye = max(0, b0 - y0), min(H, b1 - y0)                  # 'edge', on a silhouette (a verge, a coping), on the street
            rs = []                                                     # layer's own top, a pixel over it; 'foot', on a ledge
            for yy in range(ys_, ye):                                   # against a wall (a hood, a sill), at the run's foot, its lip
                if not m[yy, x]: continue                               # on the ledge's edge; its lit tone, its lip one step down
                if rs and yy - rs[-1][1] <= 3: rs[-1][1] = yy           # (the run's median tone))
                else: rs.append([yy, yy])
            for r0, r1 in rs:
                h = r1 - r0 + 1
                if h <= t:                                              # (short: whole, its gaps in its lightest tone)
                    gp = ~m[r0:r1 + 1, x]; lt = r0 + int(np.argmax(luma(Dd[r0:r1 + 1, x]) * m[r0:r1 + 1, x]))
                    Dd[r0:r1 + 1, x][gp] = Dd[lt, x]; m[r0:r1 + 1, x] = True; continue
                lt = r0 + int(np.argmax(luma(Dd[r0:r1 + 1, x]) * m[r0:r1 + 1, x]))
                rest = np.array(list(range(lt + 1, r1 + 1)) or [lt])
                lp = rest[np.argsort(luma(Dd[rest, x]))[len(rest) // 2]]  # (its lip: the run's median tone under its lightest, not a
                cols = Dd[[lt] * (t - 1) + [lp], x].copy()             # painter's dark line the draft kept)
                if kind == 'foot': n0 = r1 - t + 1
                else:                                                   # (on the edge's own top: its first pixel under the sky, at
                    n0 = r0                                             # most 3 over the draft's or down to it)
                    while n0 <= r1 and not city[n0, x]: n0 += 1
                    k = 0
                    while n0 > 0 and city[n0 - 1, x] and k < 3: n0 -= 1; k += 1
                    if n0 > 0 and city[n0 - 1, x]: n0 = r0
                    elif n0 > 0: n0 -= 1                                # (a pixel over the edge: the cap's own profile)
                m[r0:r1 + 1, x] = False; m[n0:n0 + t, x] = True; Dd[n0:n0 + t, x] = cols
                if kind == 'edge':                                      # (one cap a column: below it, the draft's dashes on the
                    for q0, q1 in rs[rs.index([r0, r1]) + 1:]: m[q0:q1 + 1, x] = False   # verge's face go)
                    tops[x] = (n0, rs[0][0] if rs else n0)
                    break
        if kind == 'edge':                                              # (where the edge falls more than 2 px a column, steeper than
            for x, (n0, _) in tops.items():                             # 63 deg, it sheds: the gable's curled end; ASCE 7, as 'top')
                nb = [tops[u][0] for u in (x - 1, x + 1) if u in tops]
                if len(nb) == 2 and min(abs(n0 - v) for v in nb) > 2 or len(nb) == 1 and abs(n0 - nb[0]) > 2:
                    m[n0:n0 + t, x] = False
        return m, Dd
    for x in range(max(0, a0 - x0), min(W, a1 - x0)):
        y = max(0, b0 - y0); ye = min(H, b1 - y0)
        while y < ye:
            if not m[y, x]: y += 1; continue
            r0 = y
            while y < ye and m[y, x]: y += 1
            r1 = y - 1; h = r1 - r0 + 1
            if kind == 'head':                                          # ('head': a clump's own top t px as the draft painted them, its
                if h > t: m[r0 + t:r1 + 1, x] = False                   # lit top and its body; the shaded underside below them dropped)
                continue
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
            if kind == 'base':                                          # ('base': the t px at the run's foot, on the edge it stands on,
                m[r0:r1 + 1, x] = False; m[r1 - t + 1:r1 + 1, x] = True; Dd[r1 - t + 1:r1 + 1, x] = cols   # the garden behind it no
                continue                                                # air: a parapet's top seen from below)
            n0 = r0
            while n0 + t <= r1 and not sup[n0 + t, x]: n0 += 1             # (no air between the cap and its surface)
            m[r0:r1 + 1, x] = False; m[n0:n0 + t, x] = True; Dd[n0:n0 + t, x] = cols
    return m, Dd


_CAPT = {}   # (ridge_d's tones under a 'same' key)


def ridge_d(m, Dd, box, lip, x0, y0, sup, h, opts=None):
    """A coping's cap from the draft's own snow there ('ridge_d', 17/12: the ridge's stripes, five tones evened along 200 px,
    read as a ruler): per column the draft's run that reaches the edge t, its colours top to bottom resampled into h-1 to h
    px by its length against the median run's (its top's lumps the draft's), its foot on the edge, hanging lip px over it
    plus its own lower edge's lumps under the median (0 to 2 px; the draft's other runs down the face dropped). Two tones,
    the lit top's and the body's: the medians of the draft's pixels over the luma midpoint of its brightest and darkest
    tenths, and of those under it but its dark fringe (its darkest 30 %); each column lit from its top pixel down by the
    share of the draft's run lit from its top (at least its top pixel, its last pixel the body's). The lengths, the lower
    edge and the lit depth a running median then mean of 5 columns along it (the draft's lumps, not single columns: no
    comb).
    opts (opt-in, 17/12: the right buildings' top edges): 'line' (xa, ya, xb, yb), a sloped coping's edge (a parapet
    receding over the eye line, a garden behind it): t on that line, not the first pixel under the sky, the draft's run there
    the lowest one ending at most `near` px over it; 'h0', the height at the box's left (far) end, h at its right (near) end,
    linear between (its depth); 'span' (below, above), the heights the draft's lumps may take round it; 'lumps', the window
    of the running median its lengths are read against (its own lumps, not its depth); 'under', the cap's lowest pixel in
    the median of the draft's dark fringe (its shaded underside), a cap of 3 px or more; 'ref' (box), its tones by depth those
    of the draft's snow in that box, top to bottom (a coping the draft drew as a dim line, lit as the roof beside it under
    the same sky). With opts, no lone column's top, foot or lit depth over or under both its neighbours' (no tooth where the
    edge steps); along a 'line', a gap of one or two bare columns between the draft's runs closed."""
    a0, b0, a1, b1 = box; H, W = m.shape; o = opts or {}
    m = m.copy(); Dd = Dd.copy(); rs = {}
    ln = o.get('line'); near = o.get('near', 5)
    for x in range(max(0, a0 - x0), min(W, a1 - x0)):
        if ln:                                                          # (a sloped coping: its edge on the measured line, the
            xa, ya, xb, yb = ln; t = int(round(ya + (yb - ya) * (x + x0 - xa) / (xb - xa))) - y0   # draft's other runs along the
            wu, wd = o.get('win', (16, 3)); ys, ye = max(0, t - wu), min(H, t + wd)   # slope there dropped; 'win': the rows
                                                                        # over and under the line its runs are read in)
            if ys >= ye: continue
            y = ys; runs_ = []
            while y < ye:
                if not m[y, x]: y += 1; continue
                r0 = y
                while y < ye and m[y, x]: y += 1
                runs_.append((r0, y - 1))
            ok = [r for r in runs_ if r[1] >= t - near]
            if ok:
                rs[x] = (t,) + ok[-1]
                for q0, q1 in runs_:
                    if (q0, q1) != ok[-1]: m[q0:q1 + 1, x] = False
            continue
        ys, ye = max(0, b0 - y0), min(H, b1 - y0)
        col = sup[ys:ye, x]
        if not col.any(): continue
        t = ys + int(np.argmax(col))
        if t == ys and ys > 0 and sup[ys - 1, x]: continue              # (no sky above it in the box: not a top)
        y = ys; gp = o.get('gap', 0)
        while y < ye:
            if not m[y, x]: y += 1; continue
            r0 = y
            while y < ye and (m[y, x] or (gp and m[y + 1:min(ye, y + gp + 1), x].any())): y += 1   # ('gap': a run across the draft's
            if y - 1 >= t and r0 <= t + 12:                                                    # gaps of gp px or less, one run)
                if x not in rs: rs[x] = (t, r0, y - 1)                  # (the run that reaches the edge; the draft's others
                else: m[r0:y, x] = False                                 # down the face under it dropped)
        if o.get('only'):                                               # ('only': the box's column holds that run alone, the
            keep = m[rs[x][1]:rs[x][2] + 1, x].copy() if x in rs else None   # draft's specks over the edge dropped too)
            m[ys:ye, x] = False
            if keep is not None: m[rs[x][1]:rs[x][2] + 1, x] = keep
    if not rs: return m, Dd
    if ln:                                                              # (a column or two the draft left bare along the slope, between
        for x in sorted(rs):                                            # two of its runs: its left neighbour's run, at its own edge)
            for g in (1, 2):
                if x + g + 1 in rs and all(x + k not in rs for k in range(1, g + 1)):
                    for k in range(1, g + 1):
                        t0, r0, r1 = rs[x]; t = int(round(ln[1] + (ln[3] - ln[1]) * (x + k + x0 - ln[0]) / (ln[2] - ln[0]))) - y0
                        rs[x + k] = (t, r0 + t - t0, r1 + t - t0); Dd[r0 + t - t0:r1 + t - t0 + 1, x + k] = Dd[r0:r1 + 1, x]
                    break
    from scipy import ndimage as nd
    xs = sorted(rs); kl = np.array([rs[x][2] - rs[x][1] + 1 for x in xs], float); bl = np.array([rs[x][2] - rs[x][0] for x in xs], float)
    kk = np.median(kl); bb = np.median(bl)
    if o.get('lumps'): kk = nd.median_filter(kl, o['lumps'], mode='nearest'); bb = nd.median_filter(bl, o['lumps'], mode='nearest')
    kl = nd.uniform_filter1d(nd.median_filter(kl, 5, mode='nearest'), 5, mode='nearest')    # (its lumps, not a comb of columns)
    bl = nd.uniform_filter1d(nd.median_filter(bl, 5, mode='nearest'), 5, mode='nearest')
    kk = np.broadcast_to(np.asarray(kk, float), kl.shape); bb = np.broadcast_to(np.asarray(bb, float), bl.shape)
    lo_, hi_ = o.get('span', (1, 0))
    hx = [h if o.get('h0') is None else int(round(o['h0'] + (h - o['h0']) * (x + x0 - a0) / max(a1 - a0 - 1, 1))) for x in xs]
    nn = [int(min(max(int(kl[i] * (hx[i] - 0.5) / kk[i] + 0.5), hx[i] - lo_), hx[i] + hi_)) for i in range(len(xs))]
    if o.get('core'):                                                   # ('core' thr: the heights from the draft's lit top, not the
        cr = []                                                         # pillow's whole length: its rows lit thr or more from the
        for x in xs:                                                    # run's top (one dim row over them allowed), a median of 3
            lc = luma(Dd[rs[x][1]:rs[x][2] + 1, x]); j = 1 if len(lc) > 1 and lc[0] < o['core'] else 0   # columns, as h against
            k = 0                                                       # their median: a thin layer's lumps where the draft's lit
            while j + k < len(lc) and lc[j + k] >= o['core']: k += 1   # top thickens or thins)
            cr.append(max(k, 1))
        cr = nd.median_filter(np.array(cr, float), 3, mode='nearest'); cm = np.median(cr)
        el, er = o.get('ends', (0, 0))                                  # ('ends' (left, right): over that many columns at the box's
        nn = [int(min(max(round(cr[i] * hx[i] / cm), 1 if i < el or i >= len(xs) - er else hx[i] - lo_), hx[i] + hi_))   # ends, the
              for i in range(len(xs))]                                  # draft's own thinning kept down to 1 px,
    el, er = o.get('ends', (0, 0))
    for i in range(len(xs) if el or er else 0):                         # (and at most k + 1 px at the k-th column from that end:
        k = min(i if i < el else 99, len(xs) - 1 - i if len(xs) - 1 - i < er else 99)   # its rounded end stops on the top's
        if k < 99: nn[i] = max(1, min(nn[i], k + 1))                    # corner, none down the face under it)
    dn = [int(min(max(round(bl[i] - bb[i]), 0), 2)) for i in range(len(xs))]
    if o:
        tt = [rs[x][0] + lip - 1 for x in xs]
        for i in range(1, len(xs) - 1):
            if xs[i + 1] - xs[i - 1] != 2: continue
            bm, bi, bp = tt[i - 1] + dn[i - 1], tt[i] + dn[i], tt[i + 1] + dn[i + 1]
            if bm == bp != bi and 0 <= bm - tt[i] <= 2: dn[i] = bm - tt[i]
            um, uc, up_ = bm - nn[i - 1] + 1, tt[i] + dn[i] - nn[i] + 1, bp - nn[i + 1] + 1
            if um == up_ != uc: nn[i] = max(1, tt[i] + dn[i] - um + 1)
    caps = {}; segs = {}
    for i, x in enumerate(xs):
        t, r0, r1 = rs[x]; k = r1 - r0 + 1; segs[x] = Dd[r0:r1 + 1, x].copy()
        n = nn[i]; b = t + lip - 1 + dn[i]; a = b - n + 1
        seg = Dd[r0:r1 + 1, x].copy(); m[r0:r1 + 1, x] = False
        m[a:b + 1, x] = True; Dd[a:b + 1, x] = seg[[int(round(i * (k - 1) / max(n - 1, 1))) for i in range(n)]]; caps[x] = (a, b)
    allc = np.concatenate([segs[x] for x in xs]); L = luma(allc)
    mid = 0.5 * (np.percentile(L, 90) + np.percentile(L, 10))
    body = (L < mid) & (L >= np.percentile(L, 30))
    hi = np.median(allc[L >= mid], 0); lo = np.median(allc[body], 0) if body.any() else hi
    fr = (L < np.percentile(L, 30)) & (L >= np.percentile(L, 5)); sh = np.median(allc[fr], 0) if fr.any() else lo
    if o.get('q'):                                                      # ('q' (hi, lo, sh): the lit top, the body and the shaded
        qa, qb, qc = (np.percentile(L, 100 * v) for v in o['q'])        # underside the medians of the draft's pixels in those luma
        hi = np.median(allc[L >= qa], 0); lo = np.median(allc[(L >= qb) & (L < qa)], 0)   # quantile bands, top down: a thin
        sh = np.median(allc[(L >= qc) & (L < qb)], 0)                   # cap's three rows from a thick pillow's lit half)
    if o.get('same'):                                                   # ('same' key: the tones of the first box under that key,
        if o['same'] not in _CAPT: _CAPT[o['same']] = (hi, lo, sh)      # kept for the others: one roof, one sky over its slopes
        hi, lo, sh = _CAPT[o['same']]                                   # and its crest)
    jl = []
    for x in xs:
        a, b = caps[x]; lc = luma(segs[x]); j = 0
        while j < len(lc) and lc[j] >= mid: j += 1
        jl.append(j * (b - a + 1) / len(lc))                            # (the draft's lit share of its run, on the cap)
    jl = nd.uniform_filter1d(nd.median_filter(np.array(jl, float), 5, mode='nearest'), 5, mode='nearest')
    jj = [int(min(max(round(jl[i]), 1), caps[x][1] - caps[x][0])) for i, x in enumerate(xs)]
    if o.get('lit'):                                                    # ('lit' k: a thin cap lit down to its last k rows, its
        jj = [max(1, caps[x][1] - caps[x][0] + 1 - o['lit']) for x in xs]   # underside only in the shade)
    elif o:
        for i in range(1, len(jj) - 1):
            if jj[i - 1] == jj[i + 1] != jj[i] and xs[i + 1] - xs[i - 1] == 2: jj[i] = min(jj[i - 1], caps[xs[i]][1] - caps[xs[i]][0])
    prof = None
    if o.get('ref'):                                                    # (the median colour of each sixth of that snow's runs of
        u0, v0, u1, v1 = o['ref']; NB = 6; acc = [[] for _ in range(NB)]   # 4 px or more, top to bottom)
        for x in range(max(0, u0 - x0), min(W, u1 - x0)):
            y = max(0, v0 - y0); ye = min(H, v1 - y0)
            while y < ye:
                if not m[y, x]: y += 1; continue
                r0 = y
                while y < ye and m[y, x]: y += 1
                if y - r0 >= 4:
                    for yy in range(r0, y): acc[min(NB - 1, int(NB * (yy - r0) / (y - r0)))].append(Dd[yy, x])
        if all(acc): prof = [np.median(np.array(v), 0) for v in acc]
    for i, x in enumerate(xs):
        a, b = caps[x]; j = jj[i]
        if prof is not None:
            for yy in range(a, b + 1): Dd[yy, x] = prof[min(len(prof) - 1, int(len(prof) * (yy - a) / (b - a + 1)))]
        else: Dd[a:a + j, x] = hi; Dd[a + j:b + 1, x] = lo
        if o.get('under') and b - a + 1 >= (2 if o.get('lit') else 3): Dd[b, x] = sh   # (a thin lit cap: its underside from 2 px)
    return m, Dd


def lift(m, Dd, box, lip, x0, y0, sup, kind='', hmax=RIDGE, opts=None):
    """The snow on a top stays on top: per column, the painter's top edge t (the first support pixel under the sky); a run
    that reaches more than `lip` px below t is lifted by the excess (its colours kept top to bottom), so it sits on the edge
    and hangs over it by `lip` px at most; the painter's pixels come back below."""
    if kind == 'ridge_d': return ridge_d(m, Dd, box, lip, x0, y0, sup, hmax, opts)
    if kind == 'ridge_x': return ridge_x(m, Dd, box, lip, x0, y0, sup, hmax, opts)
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
    if kind not in ('ridge', 'ridge_s') or not edge: return m, Dd
    # a ridge (a coping): its top line a gentle swell, not a comb of lifted columns nor a post at an end: each column's height
    # over the edge the mean of its 7 neighbours', kept within 2 px of the ridge's median, trimmed off the top or grown by its
    # own top colour ('ridge_s': a column over the height squeezed instead, its colours resampled top to bottom: its lit top kept)
    xs = sorted(edge)
    hh = np.array([edge[x][0] - edge[x][1] for x in xs], float); Hg = min(np.median(hh), hmax)
    for i, x in enumerate(xs):
        nb = [min(max(hh[j], Hg - 2), Hg + 2) for j in range(max(0, i - 3), min(len(xs), i + 4)) if abs(xs[j] - x) <= 3]
        Hm = int(round(min(max(np.mean(nb), Hg - 2), Hg + 2))); t, top = edge[x]; h = t - top
        if h > Hm and kind == 'ridge_s':
            seg = Dd[top:t, x].copy(); m[top:t - Hm, x] = False
            Dd[t - Hm:t, x] = seg[[int(round(i * (h - 1) / max(Hm - 1, 1))) for i in range(Hm)]]
        elif h > Hm:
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


def ridge_x(m, Dd, box, lip, x0, y0, sup, h, opts):
    """ridge_d's cap, then opt-in passes (17/12, the right side's review: a cap still as even as a ruler, a slope's snow cut
    short where a cap's box ends):
    'keep' [polygon, ...] (scene px): the draft's snow there as it was before the cap, kept where the cap left it bare (a
    slope's snow running up into the coping's cap);
    'relief' (crop, (u0, v0, u1, v1), hp, k), along a sloped coping ('line'): each column's height the far-to-near one plus
    the lumps of that crop's draft on a sloped roof in the box (the top edge of its snow, the run nearest the last column's,
    less its running mean over hp px), brought to this depth (k: this box's px/m over the source's, on the lumps' heights
    and lengths), a mean of 3 columns (lumps, not single teeth); its lit top as deep as that draft's lit share there, in the
    lightest tone of the 'ref' snow (1 px at least; the rest the cap's own tones top to bottom, its underside last);
    'taper' n: its far end's n columns thinning to 2 px (no square end);
    'rows': a coping steeper than 45 degrees, its cap laid row by row (the arrays transposed: 'line' and the box as given,
    each row's run to the left of the silhouette, 'h0' at the box's top end): a band as wide as the draft's at its depth,
    its foot over the silhouette's outline, not a stripe of column ends down the face."""
    if opts.get('rows'):
        a0, b0, a1, b1 = box; xa, ya, xb, yb = opts['line']; o = dict(opts, line=(ya, xa, yb, xb)); o.pop('rows')
        mt, Dt = ridge_x(m.T.copy(), Dd.transpose(1, 0, 2).copy(), (b0, a0, b1, a1), lip, y0, x0, sup.T.copy(), h, o)
        return mt.T.copy(), Dt.transpose(1, 0, 2).copy()
    o = {k: v for k, v in opts.items() if k not in ('keep', 'relief', 'taper')}
    m0, D0 = m, Dd
    m, Dd = ridge_d(m, Dd, box, lip, x0, y0, sup, h, o)
    H, W = m.shape
    if opts.get('relief') and o.get('line'):
        from scipy import ndimage as nd
        crop, (u0, v0, u1, v1), hp, k = opts['relief']
        (c0, d0, c1, d1), _ = CROPS[crop]
        if crop not in _ALT: _ALT[crop] = down(register(crop)[0], (c1 - c0, d1 - d0))
        hh = min(d1, IH) - d0; Ds = _ALT[crop][:hh]; ms = (luma(Ds) - luma(painting(crop)[:hh])) >= RULES[crop]['T']
        tops, rr, prev = [], [], None
        for u in range(u0, u1):
            col = ms[v0 - d0:v1 - d0, u - c0]; ys = np.nonzero(col)[0]
            if not len(ys): tops.append(np.nan); rr.append(None); continue
            st = ys[np.r_[True, np.diff(ys) > 1]]
            s = int(st[0] if prev is None else st[np.argmin(np.abs(st - prev))]); e = s
            while e + 1 < len(col) and col[e + 1]: e += 1
            prev = s; tops.append(s + v0); rr.append((s + v0 - d0, e + v0 - d0, u - c0))
        tops = np.array(tops, float); ok = ~np.isnan(tops)
        tops = np.interp(np.arange(len(tops)), np.nonzero(ok)[0], tops[ok])
        lump = nd.uniform_filter1d(tops, hp, mode='nearest') - tops            # (a bump up: positive)
        L = luma(np.concatenate([Ds[r0:r1 + 1, c] for r0, r1, c in [r for r in rr if r]]))
        mid = 0.5 * (np.percentile(L, 90) + np.percentile(L, 10)); share = []
        for r in rr:
            if r is None: share.append(np.nan); continue
            l = luma(Ds[r[0]:r[1] + 1, r[2]]); j = 0
            while j < len(l) and l[j] >= mid: j += 1
            share.append(j / len(l))
        share = np.array(share); ok = ~np.isnan(share); share = np.interp(np.arange(len(share)), np.nonzero(ok)[0], share[ok])
        r0_, s0_, r1_, s1_ = o['ref']; z = np.zeros_like(m0); z[max(0, s0_ - y0):max(0, s1_ - y0), max(0, r0_ - x0):max(0, r1_ - x0)] = True
        px = D0[m0 & z]; Lr = luma(px); lit = np.median(px[Lr >= np.percentile(Lr, 90)], 0) if len(px) else None
        xa, ya, xb, yb = o['line']; a0, b0, a1, b1 = box
        xs = list(range(max(0, a0 - x0), min(W, a1 - x0))); si = np.arange(len(xs)) / k
        lu = nd.uniform_filter1d(np.interp(si, np.arange(len(lump)), lump) * k, 3, mode='nearest')
        sr = np.interp(si, np.arange(len(share)), share); tp = opts.get('taper', 0); h0 = o.get('h0', h)
        for i, x in enumerate(xs):
            t = int(round(ya + (yb - ya) * (x + x0 - xa) / (xb - xa))) - y0
            b = next((y for y in range(min(H - 1, t + 3), max(-1, t - 2), -1) if m[y, x]), None)
            if b is None: continue
            a = b
            while a - 1 >= 0 and m[a - 1, x]: a -= 1
            old = Dd[a:b + 1, x].copy(); n0 = len(old)
            hx = h0 + (h - h0) * (x + x0 - a0) / max(a1 - a0 - 1, 1)
            n = int(round(hx + lu[i]))
            if i < tp: n = min(n, int(round(2 + (hx - 2) * i / tp)))
            n = max(2, n); j = int(min(max(round(sr[i] * n), 1), max(n - 2, 1))); rest = n - j
            body = [old[int(round(q * (n0 - 1) / (rest - 1)))] for q in range(rest)] if rest > 1 else [old[n0 // 2]]
            m[a:b + 1, x] = False; m[b - n + 1:b + 1, x] = True
            Dd[b - n + 1:b - n + 1 + j, x] = old[0] if lit is None else lit; Dd[b - rest + 1:b + 1, x] = body
    for poly in opts.get('keep', []):
        from PIL import ImageDraw
        pm = Image.new('L', (W, H), 0); ImageDraw.Draw(pm).polygon([(px_ - x0, py_ - y0) for px_, py_ in poly], fill=1)
        kz = np.asarray(pm, bool) & m0 & ~m; m[kz] = True; Dd[kz] = D0[kz]
    return m, Dd


_ALT = {}   # (a crop's registered draft at scene px, for another crop's 'alt' box)

SEAT_L = 32   # (seat: an object's own pixels in the 14 h painting, luma over this; the wall behind it is darker)


def seat(m, Dd, zone, t, x0, y0, P, lum=SEAT_L, tone=''):
    """A cap laid on an object's own top edge (RULES' seat, opt-in): per column of the zone, the edge is the first pixel of the
    painting there lighter than SEAT_L or the entry's own threshold (the object over the dark wall behind it, which the support
    mask cannot tell from it); the draft's snow in that column (its colours top to bottom) is resampled to t px standing on
    the edge, the rest of the column's snow in the zone dropped (no air under the cap, none down the object's face, none past
    its ends). tone 'one': the whole cap in the draft's commonest colour there (a small object's cap reads as one tone)."""
    a0, b0, a1, b1 = zone; H, W = m.shape
    m = m.copy(); Dd = Dd.copy(); L = luma(P); cap = np.zeros_like(m)
    for x in range(max(0, a0 - x0), min(W, a1 - x0)):
        ys, ye = max(0, b0 - y0), min(H, b1 - y0)
        run = np.nonzero(m[ys:ye, x])[0] + ys
        e = np.nonzero(L[ys:ye, x] > lum)[0]
        m[ys:ye, x] = False
        if not len(run) or not len(e): continue
        e = ys + int(e[0]); r = run[run < e]
        if not len(r): r = run[run <= e + 2]                            # (the draft's snow laid over the edge's own first rows)
        if not len(r) or e - t < 0: continue
        cols = Dd[[r[0] + int(round(i * (len(r) - 1) / max(t - 1, 1))) for i in range(t)], x].copy()
        m[e - t:e, x] = True; Dd[e - t:e, x] = cols; cap[e - t:e, x] = True
    if tone == 'one' and cap.any():
        c, n = np.unique(Dd[cap].reshape(-1, Dd.shape[-1]), axis=0, return_counts=True); Dd[cap] = c[np.argmax(n)]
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
    for (a0, b0, a1, b1), other in R.get('alt', []):                    # (a box the crop's draft draws out of place: another
        (u0, v0, u1, v1), _ = CROPS[other]                              # crop's draft there, registered on its own, the same
        if other not in _ALT: _ALT[other] = down(register(other)[0], (u1 - u0, v1 - v0))   # test on it)
        Dd[b0 - y0:b1 - y0, a0 - x0:a1 - x0] = _ALT[other][b0 - v0:b1 - v0, a0 - u0:a1 - u0]
    h = min(y1, IH) - y0; Dd, P = Dd[:h], P[:h]
    ld, ch = luma(Dd), Dd.max(2) - Dd.min(2)
    m = (ld - luma(P)) >= R['T']
    for bx, thr in R.get('chroma', []):                                 # (a draft's pillow over a lit edge it is no lighter than: kept
        z = np.zeros_like(m); a0, b0, a1, b1 = bx                       # where its colour moved that far, in its box)
        z[max(0, b0 - y0):max(0, b1 - y0), max(0, a0 - x0):max(0, a1 - x0)] = True
        m |= z & (np.abs(Dd - P).max(2) >= thr)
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
    free = np.zeros_like(m)                                             # (free: the never-touch boxes lifted on these polygons)
    for poly in R.get('free', []):
        from PIL import ImageDraw
        pm = Image.new('L', (x1 - x0, h), 0); ImageDraw.Draw(pm).polygon([(px - x0, py - y0) for px, py in poly], fill=1)
        free |= np.asarray(pm, bool)
    for nk, (a0, b0, a1, b1) in NEVER.items():                          # (never_ok: a crop that owns only a surface the box
        if nk in R.get('never_ok', []): continue                        # overlaps, not the face it guards)
        z = np.zeros_like(m); z[max(0, b0 - y0):max(0, b1 - y0), max(0, a0 - x0):max(0, a1 - x0)] = True; m &= ~(z & ~free)
    for bx in R['no']:
        if isinstance(bx, tuple) and bx[0] == 'comp':                  # (a comp's own pixels, from row y down: the Pokéball sign's
            cm = comp_mask(bx[1]); cm[:bx[2]] = False; m &= ~cm[y0:y0 + h, x0:x1]   # sides and bottom, its top left to its cap)
            continue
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
    for (a0, b0, a1, b1), mx in R.get('drop', []):                      # (a draft's small islands inside a zone, whole: snow on a
        lab2, n2 = nd.label(m, np.ones((3, 3)))                         # step's face or a wall's foot under a shelter, cut off from
        if n2:                                                          # the walk's by the strip: the draft's own outline kept)
            sz2 = nd.sum(np.ones_like(m), lab2, range(1, n2 + 1))
            for k, sl in enumerate(nd.find_objects(lab2), 1):
                if sl is None or sz2[k - 1] >= mx: continue
                if sl[1].start >= a0 - x0 and sl[1].stop <= a1 - x0 and sl[0].start >= b0 - y0 and sl[0].stop <= b1 - y0:
                    m[sl] &= lab2[sl] != k
    if R.get('warm'):                                                   # (a lit pane's or a lantern's warm speck the loose draft moved)
        (a0, b0, a1, b1), dw, *wx = R['warm']; z = np.zeros_like(m); z[max(0, b0 - y0):b1 - y0, max(0, a0 - x0):a1 - x0] = True
        for c0, d0, c1, d1 in (wx[0] if wx else []): z[max(0, d0 - y0):d1 - y0, max(0, c0 - x0):c1 - x0] = False   # (its boxes
                                                                        # apart: a draft's snow there tinted by a light under it, its
                                                                        # tones taken from elsewhere)
        m &= ~(z & ((Dd[..., 0] - Dd[..., 2]) > dw))
    for zone, t, kind in R.get('thin', []):
        m, Dd = thin(m, Dd, zone, t, kind, x0, y0, sup, S)
    top = S['city'][y0:y0 + h, x0:x1] if 'city' in S else sup           # (the painter's top edge: the street layer's, not the cherry
    for box, lp, *kd in LIFT.get(name, []):                             # sprite's behind the lamp)
        m, Dd = lift(m, Dd, box, lp, x0, y0, top, *kd)
        if len(kd) > 2 and kd[2].get('guard'):                          # (guard: a cap over a never-touch box only on its freed polygons)
            for nk, (a0, b0, a1, b1) in NEVER.items():
                z = np.zeros_like(m); z[max(0, b0 - y0):max(0, b1 - y0), max(0, a0 - x0):max(0, a1 - x0)] = True; m &= ~(z & ~free)
    for zone, t, *lm in R.get('seat', []):                              # (a cap on an object's own top edge: seat; a dim object's
        m, Dd = seat(m, Dd, zone, t, x0, y0, P, *lm)                    # edge threshold given after t)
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
# (16/12: no light lies on a snow top its source sits under or behind: the dojo's eave over its doors, the drinks canopy
# over its machines, the oden's roof and the sign box standing on it, its tree, the study's roof above it: '' boxes)
# above the ground, each surface's own light (scene box, source), the first that holds a pixel wins (survey, "its light"; the
# bicycle by B's shop: its tops face the sky, the window's light on its back, B11; the sill's lip over it, its front edge
# under the frame: the sky's alone, as the walk's)
SRC_BOXES = [((950, 630, 1006, 700), ''), ((950, 282, 1022, 322), ''), ((760, 545, 880, 553), ''), ((760, 560, 880, 570), ''), ((0, 440, 140, 478), ''), ((125, 450, 236, 492), 'z7_dagsign'), ((205, 318, 335, 382), 'win_z7_up'),
             ((44, 58, 96, 112), 'win_dojo'), ((294, 530, 392, 582), ''), ((440, 455, 575, 552), ''),
             ((330, 470, 440, 552), ''), ((952, 250, 1022, 322), 'win_z1_top'), ([(1070, 250), (1114, 208), (1114, 215), (1070, 257)], ''),
             ((1076, 425, 1124, 462), ''), ((1236, 262, 1456, 420), ''),
             ((766, 550, 842, 580), 'win_z9_lantern'), ((800, 520, 870, 545), 'win_z9_window'),
             ((832, 585, 940, 612), 'win_z4_shop'), ((950, 636, 1026, 700), 'win_b_shop')]
# (B's balcony rail, its top over the lit glass, '' to its last row: lit from above; C's top window's sill, a polygon along it
# (an entry's box may be a polygon, scene px): unlit, as the tall window's under it (17/12: its window's apricot on it, the same
# at 9, 14 and 20 h, read as a lit tube among the lavender sills; no coloured light on the snow). win_c_top stays defined, its
# index, hue and hours in street.js unchanged, lighting nothing)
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
WB = {'oden': 'eaves'}                                      # a crop's lit families matched to another's white (the same sky, 15 m apart)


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


RED_CAP = (908, 440, 941, 443)   # (the Centre's coping under Red: its cap's three rows, from the bracket to the corner)


def red_mask(every=False):
    """Red on the Centre's coping (street.js CRD, assets/center_red.webp): his body in any of his frames (alpha 128 and over,
    not his soft shadow), cut at the nearer building's corner (CRD.clip); every: what he covers whole in every frame."""
    import re
    js = open(os.path.join(ROOT, 'assets', 'street.js')).read()
    D = json.loads(re.search(r'const CRD = (\{.*?\});', js).group(1))
    al = np.asarray(Image.open(os.path.join(ROOT, 'assets', 'center_red.webp')).convert('RGBA').getchannel('A'))
    out = np.zeros((IH, IW), bool); all_ = None
    for sx, sy, w, h, ox, oy in D['cells'].values():
        x, y = D['x'] - ox, D['y'] - oy; w = min(w, D['clip'] - x)
        out[y:y + h, x:x + w] |= al[sy:sy + h, sx:sx + w] >= 128
        f = np.zeros((IH, IW), bool); f[y:y + h, x:x + w] = al[sy:sy + h, sx:sx + w] == 255
        all_ = f if all_ is None else all_ & f
    return all_ if every else out


def red_fix(M, C, G, H):
    """Red's place on the Centre's coping, after the tones (17/12, the owner: « pb de calque quand pas là »). The drafts were
    made on the 14 h street with him seated there (from 9:30, then 8:30, to 0:30): their snow on his cap, his lap and his shins,
    over the coping, floated in the air when he is not there; the coping's cap under him was broken, the cherry's crown behind
    him bare. Every piece of snow over the coping that touches his body (red_mask) goes, whole (he holds none: his drawing is
    his own); the coping's cap under him its three rows end to end (RED_CAP), each bare pixel the nearest column's on its row
    (the draft's tones along it); the crown behind him (what he covers in every frame: he hides it) its arcs as round him, on
    its clusters' lit tops (a cluster's top pixel, the one over it darker), as many to its pixels as round him, the strongest
    tops first, 4 px apart, at most 7 px long, each pixel the tone of the arc round him over the nearest blossom lightness.
    Nothing else changes."""
    from scipy import ndimage as nd
    body = red_mask(); a0, b0, a1, b1 = RED_CAP
    ys, xs = np.nonzero(body); win = np.zeros((IH, IW), bool); win[ys.min() - 8:b0, xs.min() - 8:xs.max() + 9] = True
    over = M & ~G & ~H & win
    lab, n = nd.label(over, np.ones((3, 3)))
    hit = np.unique(lab[body & over]); hit = hit[hit > 0]
    gone = np.isin(lab, hit); M = M & ~gone
    fill = 0
    for y in range(b0, b1):
        have = [x for x in range(a0, a1) if M[y, x] and not G[y, x] and not H[y, x]]
        if not have: continue
        for x in range(a0, a1):
            if M[y, x]: continue
            src = min(have, key=lambda u: (abs(u - x), u > x))
            M[y, x] = True; C[y, x] = C[y, src]; fill += 1
    far = np.zeros((IH, IW, 4))                                         # (the crown: the far layers, as the cherry's snow lies on them)
    for f in ('fuji_night', 'fuji_tree'):
        a = load(os.path.join(ROOT, 'assets', f + '.webp'))[:IH - 66]; o = a[..., 3:] / 255.0
        far[66:66 + a.shape[0], 376:376 + a.shape[1]] = a * o + far[66:66 + a.shape[0], 376:376 + a.shape[1]] * (1 - o)
    _, _, city, _ = support_mask(True)
    Y = luma(far[..., :3]); loc = nd.uniform_filter(Y, 9)
    zone = red_mask(True) & ~city & (far[..., 3] > 0); zone[b0 - 4:] = False
    ring = win & ~city & (far[..., 3] > 0) & ~body; ring[b0 - 4:] = False   # (round him: the crown in his window, not him)
    near = M & ~G & ~H & ring; share = near.sum() / max(1, ring.sum())
    K = Y >= loc + 4; E = K.copy(); E[1:] &= ~K[:-1]; E &= zone & ~M
    lab, n = nd.label(E, np.ones((3, 3))); cand = []
    for k, sl in enumerate(nd.find_objects(lab), 1):
        py, px = np.nonzero(lab[sl] == k); py = py + sl[0].start; px = px + sl[1].start
        if len(px) < 2: continue
        o = np.argsort(px, kind='stable')[:7]
        cand.append((-float((Y[py, px] - Y[py - 1, px]).mean()), int(py[o][0]), int(px[o][0]), list(zip(py[o].tolist(), px[o].tolist()))))
    cand.sort()
    want = int(round(share * zone.sum())); arcs = []; got = 0
    ty, tx = np.nonzero(near); tl = Y[ty, tx]
    for _, _, _, pts in cand:
        if got >= want or not len(ty): break
        if any(min(abs(y - v) + abs(x - u) for y, x in pts for v, u in q) < 4 for q in arcs): continue
        arcs.append(pts); got += len(pts)
        for y, x in pts:
            j = int(np.argmin(np.abs(tl - Y[y, x]))); M[y, x] = True; C[y, x] = C[ty[j], tx[j]]
    return M, C, G, H, {'gone': int(gone.sum()), 'filled': fill, 'crown': got}


def comp_mask(name):
    """One comp's opaque pixels in the scene (any frame of an atlas)."""
    import re
    js = open(os.path.join(ROOT, 'assets', 'street.js')).read()
    c = json.loads(re.search(r'const ASSETS = (\{.*?\});', js).group(1))['comps'][name]
    x, y, w, h = c['x'], c['y'], c['w'], c['h']
    al = np.asarray(Image.open(os.path.join(ROOT, c['src'].split('?')[0])).convert('RGBA').getchannel('A'))
    al = al.reshape(h, al.shape[1] // w, w).max(1) if (al.shape[1] % w == 0 and al.shape[0] == h) else np.asarray(Image.fromarray(al).resize((w, h), Image.NEAREST))
    out = np.zeros((IH, IW), bool); out[y:y + h, x:x + w] = al[:IH - y] > 0
    return out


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
FOOT = [(1024, 745, 1036, 750), (1036, 747, 1065, 752)]   # the big pole's foot (its last 5 rows, its two steps): buried 5 cm as
                                    # a kerb's (5 px at its depth): the walk's snow meets it higher up
FOOT_D = 3                          # (17/12: under the light snow, 3 cm a face's median, its top the groundR draft's own contour
FOOT_DRAFT = (1023, 1054)           # round its pole, the draft's pole's columns stretched to the painting's, against each face's
                                    # median (1 to 5 px: no straight band); its lights the walk's just under it, as its colour:
                                    # no grey sock on the pole in the walk's amber, the street light's pool there)
FILL = [(930, 745, 1100, 816)]      # the right lane line's gash: a draft's bare strip a few px off the paint (no rut, no gutter
                                    # there, and paint does not melt snow: G11)
# an object standing in front of a snowy surface, in the painting itself: its pixels (by their colours, in a box) take no snow
# but on their top row (its own cap); the surface's snow behind it stops at its edges (the lamp's arm before B's coping, D2)
FRONT = [((960, 150, 1012, 185), [(50, 54, 90), (60, 59, 91), (74, 73, 110), (84, 78, 111), (50, 45, 75)])]
# the ground's own snow cut after its tones, whole boxes (scene px): a ground draft's piece where the walk holds none (24/12:
# at the road's far end, the walk's lone top row x 753-762 under the rail's end: a step up on the band just before its
# stairs down to the building's corner, read as a bump on the phone; the band's top now level up to them)
GCUT = [(753, 637, 763, 638)]
# a sprite drawn over the street's faces (z 1.1) that the snow passes in front of: the snow there drawn over it (alpha 253, with
# the snow on the comps' rails): the wall camera under the arcade's gutter, behind the lip hanging over the eave (R6C, D7)
OVER = [(1308, 384, 1323, 401)]
ARCADE = (1356, 798)                # the arcade's pillar foot: the walk's snow runs on before its opening, its edge along the
                                    # street (toward the vanishing point), not up the picture (G8: a vertical cut at x 1356);
                                    # drawn over the doorway's sill (alpha 253, with the snow on the comps' rails). 17/12: from
                                    # the sheltered strip's drip line at the pillar (y 798, the groundR draft's), not y 790
ARC_DRAFT = 12                      # (17/12: its edge the groundR draft's own drip line before the opening, each column's snow
                                    # from the draft's first two snow pixels down, at most 12 px over the line: no straight
                                    # edge across the walk; a column the draft leaves bare stays bare)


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


def foot_rows(gw):
    """FOOT's rows, column by column, from the groundR draft's snow gw (scene mask): the top of its snow round its pole (going
    up each of FOOT_DRAFT's columns from under the pole's foot), the pole's columns stretched to FOOT's; each face buried
    FOOT_D px at its median, less the draft's contour's depth against it (1 to FOOT_D + 2 px)."""
    d0, d1 = FOOT_DRAFT; c = {}
    yb = max(b[3] for b in FOOT) + 8
    for xd in range(d0, d1):
        y = yb
        while y > yb - 30 and gw[y - 1, xd]: y -= 1
        c[xd] = y
    X0, X1 = min(b[0] for b in FOOT), max(b[2] for b in FOOT); out = {}
    for fx0, fy0, fx1, fy1 in FOOT:
        cm = [c[int(round(d0 + (x - X0) * (d1 - 1 - d0) / (X1 - 1 - X0)))] for x in range(fx0, fx1)]; md = np.median(cm)
        for x, cv in zip(range(fx0, fx1), cm): out[x] = (fy1 - int(min(max(FOOT_D - (cv - md), 1), FOOT_D + 2)), fy1)
    return out


def ground_fill(M, C, G, kerb, g, arcw=None):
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
    if arcw is not None:                                                  # (a pole's foot: its last rows, as a kerb's buried foot;
        for x, (y0, y1) in foot_rows(arcw).items(): low[y0:y1, x] |= ~U[y0:y1, x]   # its top the groundR draft's contour)
    else:
        for x0, y0, x1, y1 in FOOT:
            z = np.zeros((IH, IW), bool); z[y0:y1, x0:x1] = True; low |= z & ~U
    for y, x in zip(*np.nonzero(bot)):                                    # (the gutter: the bare ground right under the face, a
        yy = y + 1                                                        # run of at most GUTTER rows)
        while yy < IH and yy <= y + GUTTER and g[yy, x] and not U[yy, x]: low[yy, x] = True; yy += 1
    gash = np.zeros((IH, IW), bool)
    for x0, y0, x1, y1 in FILL:
        z = np.zeros((IH, IW), bool); z[y0:y1, x0:x1] = True; gash |= z & g & ~face & ~U & ~low
    ys, xs = np.mgrid[0:IH, 0:IW]; ax, ay = ARCADE; s = (ay - 615) / (ax - 700)
    arc = (xs >= ax) & (ys >= np.ceil(615 + s * (xs - 700))) & ~U
    if arcw is not None:                                                  # (the draft's own drip line there: ARC_DRAFT)
        lim = np.ceil(615 + s * (xs - 700)) - ARC_DRAFT; arc = np.zeros((IH, IW), bool)
        for x in range(ax, IW):
            r = np.nonzero(arcw[:-1, x] & arcw[1:, x] & (np.arange(IH - 1) >= lim[0, x]))[0]
            if len(r): arc[r[0]:, x] = True
        arc &= ~U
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


def bars(mm, q, zone, mr, lt, md):
    """What stands on the ground (RULES' bars: a bench's rails and seat, a pot's rim): its snow in each column at most mr px
    from its top, the top pixel in the ground's lightest family, the rest in its commonest (two tones, not one flat bar); each
    piece's last column only its top pixel and the next two at most (soft ends, not square)."""
    from scipy import ndimage as nd
    a0, b0, a1, b1 = zone; z = np.zeros_like(mm); z[b0:b1, a0:a1] = True
    sel = mm & z; keep = np.zeros_like(mm)
    for x in range(a0, a1):
        ys = np.nonzero(sel[b0:b1, x])[0]
        if not len(ys): continue
        r = r0 = b0 + ys[0]
        while r < b1 and sel[r, x] and r - r0 < mr: keep[r, x] = True; r += 1
    lab, n = nd.label(keep, np.ones((3, 3)))
    for i in range(1, n + 1):
        cols = sorted(set(np.nonzero(lab == i)[1]))
        for j, x in enumerate(cols):
            e = min(j, len(cols) - 1 - j); lim = 1 if e == 0 else (2 if e == 1 else mr)
            ys = np.nonzero(lab[:, x] == i)[0]
            keep[ys[lim:], x] = False
    mm = mm & ~(sel & ~keep); q = q.copy()
    for x in range(a0, a1):
        ys = np.nonzero(keep[:, x])[0]
        if len(ys): q[ys, x] = md; q[ys[0], x] = lt
    return mm, q


def tone(mm, C, zone, ref, tt=2, k=0.6):
    """A crown's caps lit as the roof under the same sky: in each cap (a piece of snow in the zone) its top tt px a column take
    the roof's lit L* (its snow's 90th percentile in ref) at their median, their texture kept at k of its contrast, in the roof's
    own tones (its snow's colours as a ramp by L*: no new hue, no light's); below them the shift fades to none at the run's lowest
    pixel, the draft's own shade there."""
    from scipy import ndimage as nd
    L = Lstar(C); rm = np.zeros_like(mm); a0, b0, a1, b1 = ref; rm[b0:b1, a0:a1] = True; rm &= mm
    if not rm.any(): return C
    Lr, Lx = np.percentile(L[rm], 90), L[rm].max()
    cs, cn = np.unique(np.round(C[rm]), axis=0, return_counts=True); cs = cs[cn >= 5]
    cs = cs[np.argsort(Lstar(cs))]; rl, rc = Lstar(cs), _lin(cs)                  # (the roof's tones, darkest first)
    ramp = lambda l: _srgb(np.stack([np.interp(l, rl, rc[:, j]) for j in range(3)], -1))
    z = np.zeros_like(mm); a0, b0, a1, b1 = zone; z[b0:b1, a0:a1] = True; z &= mm
    d = np.zeros(mm.shape, int); hh = np.zeros(mm.shape, int)
    for x in range(a0, a1):
        y = b0
        while y < b1:
            if not z[y, x]: y += 1; continue
            r0 = y
            while y < b1 and z[y, x]: y += 1
            d[r0:y, x] = np.arange(y - r0); hh[r0:y, x] = y - r0
    w = np.where(d < tt, 1.0, (hh - 1 - d) / np.maximum(hh - tt, 1))
    lab, n = nd.label(z, np.ones((3, 3))); Ln = L.copy()
    for i in range(1, n + 1):
        sel = lab == i; top = sel & (d < tt); Lm = np.median(L[top])
        T = np.minimum(Lr + k * (L[sel] - Lm), Lx)
        Ln[sel] = L[sel] + w[sel] * (T - L[sel])
    own, rp = setL(C[z], Ln[z]), setL(ramp(Ln[z]), Ln[z])
    out = C.copy(); out[z] = own + w[z][:, None] * (rp - own); return out


def build(names=None, verbose=True):
    """All the crops brought down, their tones, their light; returns the scene arrays (cover, colour, sources)."""
    from scipy import ndimage as nd
    own = owner(); sup, tree, city, ta = support_mask(True); kerb = kerb_mask()
    M = np.zeros((IH, IW), bool); C = np.zeros((IH, IW, 3)); G = np.zeros((IH, IW), bool); infos = {}
    names = names or [n for n in CROPS if os.path.exists(os.path.join(EDITS, f'snow_{n}_draft.webp'))]
    for n in names:                                                     # (RULES' own: a crop's own surface, its pixels taken from
        for poly in RULES[n].get('own', []):                            # the crop that held them, when its draft is there)
            from PIL import ImageDraw
            pm = Image.new('L', (IW, IH), 0); ImageDraw.Draw(pm).polygon(poly, fill=1); own[np.asarray(pm, bool)] = n
    St = {'own': own, 'sup': sup, 'tree': tree, 'city': city, 'treea': ta, 'kerb': kerb}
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
    og = np.zeros((IH, IW), bool)                                       # (a ground crop's own polygons: things standing on the ground,
    for n in gn:                                                        # their snow kept through the seams)
        for poly in RULES[n].get('own', []):
            from PIL import ImageDraw
            pm = Image.new('L', (IW, IH), 0); ImageDraw.Draw(pm).polygon(poly, fill=1); og |= np.asarray(pm, bool)
    if len(gn) == 3: seams(raw, g | kerb[0] | og, infos, surfaces(kerb))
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
            cen, _ = kmeans(X[neu & ~og[mm]], k)                        # the family of its luma; not from what stands on the ground)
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
        if RULES[grp[0]].get('litv'):                                   # (RULES' litv (mix, sat, keep): its lit families too toward his
            mx, st, kp = RULES[grp[0]]['litv']                          # violet, their saturation capped (snow under this sky, not a
            import colorsys                                             # peach board); the kp brightest kept as drawn)
            lit = [i for i in np.argsort(-luma(cen)) if luma(cen[i]) >= VLUMA][kp:]
            for i in lit:
                h, sa, v = colorsys.rgb_to_hsv(*(np.clip(cen[i], 0, 255) / 255.0))
                d = ((VIOLET / 360.0 - h + 0.5) % 1.0) - 0.5
                cen[i] = np.array(colorsys.hsv_to_rgb((h + mx * d) % 1.0, min(sa, st), v)) * 255.0
        q = np.zeros((IH, IW), int) - 1; q[mm] = lab
        if gr and og.any():                                             # (what stands on the ground: its grain merged apart from the
            qo = np.where(og, q, -1); q[og] = -1                        # ground's, neither one's families moved by the other)
            q = mode3(q, len(cen), 3, 5, 4.5); qo = mode3(qo, len(cen), 3, 5, 4.5); q[og & mm] = qo[og & mm]
            lt = int(np.argmax(luma(cen))); md = int(np.bincount(q[mm & ~og], minlength=len(cen)).argmax())
            for n in grp:
                for zone, mr in RULES[n].get('bars', []): mm, q = bars(mm, q, zone, mr, lt, md)
        else:
            q = mode3(q, len(cen), 3, 5, 4.5) if gr else mode3(q, len(cen))
        for nb_ in RULES[grp[0]].get('neutral', []):                    # (a box whose snow the draft tinted by the paint under it, the
            (a0, b0, a1, b1), nt = (nb_, 20) if len(nb_) == 4 else nb_  # Pokéball's red: its untinted lit family, as the sky lights
            z = np.zeros((IH, IW), bool); z[b0:b1, a0:a1] = True        # its top; nt: the warmth allowed, the sky's own pink-gold, 40,
            nf = np.nonzero((cen[:, 0] - cen[:, 2]) < nt)[0]            # not the red's)
            sel = z & (q >= 0)
            if len(nf) and sel.any():                                   # (a cap on a sphere's top: one lit tone, as 'cap')
                q[sel] = nf[np.argmax(luma(cen[nf]))]
        for (a0, b0, a1, b1), kd in RULES[grp[0]].get('soften', []):     # (RULES' soften: in a box, its kd darkest families take the
            od = np.argsort(luma(cen)); z = np.zeros((IH, IW), bool); z[b0:b1, a0:a1] = True   # next lighter one: a dark notch the
            q[z & np.isin(q, od[:kd])] = od[kd]                         # draft shaded where two of its surfaces meet)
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
        for n in grp if gr else []:                                     # (RULES' own on a ground crop: a thing standing on the ground,
            for poly in RULES[n].get('own', []):                        # its snow above it, in the ground's sky-lit tones)
                from PIL import ImageDraw
                pm = Image.new('L', (IW, IH), 0); ImageDraw.Draw(pm).polygon(poly, fill=1); G &= ~np.asarray(pm, bool)
        else: fam[grp[0]] = (mm, cen)
    if len(gn) == 3:
        arcw = None
        if ARC_DRAFT and 'groundR' in raw:                              # (the groundR draft's snow, as its extract reads the ground's)
            (a0, b0, a1, b1), _ = CROPS['groundR']; Rg = RULES['groundR']; hh = min(b1, IH) - b0
            cr = raw['groundR'][1][b0:b0 + hh, a0:a1]; ld = luma(cr)
            w = ((ld >= Rg['L']) | ((ld - luma(painting('groundR')[:hh])) >= Rg['T'])) & ((cr.max(2) - cr.min(2)) <= 70)
            w = nd.median_filter(w.astype(np.uint8), 3).astype(bool) | (w & nd.binary_erosion(w, np.ones((2, 2))))
            arcw = np.zeros((IH, IW), bool); arcw[b0:b0 + hh, a0:a1] = w
        infos['ground_fill'] = ground_fill(M, C, G, kerb, g, arcw)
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
    nk = np.zeros((IH, IW), bool)                                       # (RULES' knee False: a crop whose draft's lightness is kept,
    for n in names:                                                     # its tone steps as drawn)
        if RULES[n].get('knee', True) is False: nk |= raw[n][0]
    up = M & ~G & ~nk; C[up] = knee(C[up], sun[up])
    for n in names:                                                     # (RULES' tone: the caps of a crown lit as the roof beside it,
        for zone, ref in RULES[n].get('tone', []):                      # under the same sky)
            C = tone(raw[n][0] & M & ~G, C, zone, ref)
    # under the comps: none behind the glass drawn at 0.6 (its snow there was the draft's, on the panes), none on the ground
    # under a machine; over the 1.1 comps' frames (a rail, a sill, a ledge they paint too), drawn over them (H, 1.1005)
    lo, hi = comp_cover()
    rm = M & (lo | (hi & G))
    ov = np.zeros((IH, IW), bool)                                       # (RULES' over: a crop's snow on a roof a low comp's glow
    for n in names:                                                     # reaches, kept and drawn over that comp, its light not on
        for a0, b0, a1, b1 in RULES[n].get('over', []): ov[b0:b1, a0:a1] |= raw[n][0][b0:b1, a0:a1]   # it: the pent roof over
                                                                        # the lantern)
    rm &= ~ov
    M &= ~rm; G &= M
    st = streaks(M, G); M &= ~st; G &= M
    fr = front_mask(); M &= ~fr; G &= M                                 # (an object in front cuts the snow behind it: FRONT)
    bd = sign_light()[2]; infos['sign_cut'] = int((M & bd).sum())       # (the game centre's light box, sheltered under the gutter and
    M &= ~bd; G &= M                                                    # warm: none on any of its pixels; the drafts, drawn on the old
                                                                        # lower board, took its bulbs for snow. After the tones: the
                                                                        # lean-to's families as they were)
    cut = np.zeros((IH, IW), bool)                                      # (RULES' cut: a draft's pieces on nothing, whole, above the
    for n in names:                                                     # ground (its snow there the ground crops'); after the tones,
        for bx in RULES[n].get('cut', []):                              # the streaks and the comps: nothing else changes; a polygon,
            z = np.zeros((IH, IW), bool)                                # scene px: a face not square to the frame)
            if isinstance(bx, list):
                from PIL import ImageDraw
                pm = Image.new('L', (IW, IH), 0); ImageDraw.Draw(pm).polygon(bx, fill=1); z = np.asarray(pm, bool)
            else:
                a0, b0, a1, b1 = bx; z[b0:b1, a0:a1] = True
            cut |= z & raw[n][0] & M & ~G
    infos['cut'] = int(cut.sum()); M &= ~cut
    for a0, b0, a1, b1 in GCUT: M[b0:b1, a0:a1] &= ~G[b0:b1, a0:a1]; G &= M   # (GCUT: the ground's, after its tones)
    H = M & (hi | (ov & lo)) & ~G
    for a0, b0, a1, b1 in OVER:                                         # (the snow in front of a sprite drawn over the street's faces;
        z = np.zeros((IH, IW), bool); z[b0:b1, a0:a1] = True            # a 1 px gap in a row of it closed: no light of the sprite's
        gap = z & ~M; gap[:, 1:-1] &= M[:, :-2] & M[:, 2:]; gap[:, [0, -1]] = False   # peeking through the lip)
        yy, xx = np.nonzero(gap); M[yy, xx] = True; C[yy, xx] = C[yy, xx - 1]
        H |= M & ~G & z
    ys, xs = np.mgrid[0:IH, 0:IW]; ax, ay = ARCADE; s = (ay - 615) / (ax - 700)   # (the walk's snow before the arcade's opening:
    H |= M & G & (xs >= ax) & (ys >= np.ceil(615 + s * (xs - 700)) - ARC_DRAFT)   # its doorway's mesh, 0.82, paints its sill there;
                                                                                  # the draft's drip line over the line too: ARC_DRAFT)
    M, C, G, H, infos['red'] = red_fix(M, C, G, H)                    # (Red's place on the Centre's coping: red_fix)
    infos['comps'] = {'removed': int(rm.sum()), 'over': int(H.sum()), 'streaks': int(st.sum())}
    if verbose: print('comps', infos['comps'], 'off the sign', infos['sign_cut'], 'cut', infos['cut'], 'red', infos['red'])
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
    for fx0, fy0, fx1, fy1 in FOOT:                                     # (the pole's foot: the walk's lights just under it, as its
        for x in range(fx0, fx1):                                       # colour; the layers' own there hold the pole's shadow)
            y = fy1
            while y < IH and not (G[y, x] and M[y, x]): y += 1
            if y >= IH: continue
            ft = [r for r in range(fy1 - FOOT_D - 2, fy1) if G[r, x] and M[r, x]]
            for r in ft: s1[r, x], I1[r, x], s2[r, x], I2[r, x] = s1[y, x], I1[y, x], s2[y, x], I2[y, x]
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
    def zone(bx):                                                       # (a box, or a polygon: a face not square to the frame)
        z = np.zeros((IH, IW), bool)
        if isinstance(bx, list):
            from PIL import ImageDraw
            pm = Image.new('L', (IW, IH), 0); ImageDraw.Draw(pm).polygon(bx, fill=1); return np.asarray(pm, bool)
        x0, y0, x1, y1 = bx; z[y0:y1, x0:x1] = True; return z
    for bx, n in reversed(SRC_BOXES): srcmap[zone(bx)] = SOURCES.index(n)
    for bx in [b for R_ in RULES.values() for b in R_.get('unlit', [])]: srcmap[zone(bx)] = 0   # (RULES' unlit: a crop's tops a
                                                                        # light under them cannot reach: the pent roof over the lantern)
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
        for bx, m2 in SRC_BOXES:
            if m2 == n: reach |= zone(bx)[ys, xs]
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
