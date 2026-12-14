#!/usr/bin/env python3
"""Kirua's house's front, the red clapboard wall over the drinks canopy and the dagashi-ya, redrawn crisp from a generated
draft, in the painter's light: each board its lit lower edge over the thin shadow line under its lap, on the street's rays.

    python3 tools/left_facade.py                  (writes the wall into assets/layer_city_off.webp, street_unlit.webp,
                                                   street_sun.webp and night_far.webp, from the files below: no call;
                                                   run after tools/bake_retouches.py, as tools/dev/chain_twice.sh does)
    python3 tools/left_facade.py --preview DIR    (the same layers written into DIR, a x3 before / after of the wall)
    python3 tools/left_facade.py --prep RENDER    (once, on the street as it was: the painter's wall cut out, its masks,
                                                   and the in-context draft's input from RENDER, a 14 h render)
    python3 tools/left_facade.py --ask NAME       (one draft asked of the image API: tools/src/edits/facade_<NAME>_*)

What was there: the upper boards read, but between Kirua's lit window and the giant screen, round the screen and under it
the wall was a soft red mush with no board edge (an earlier pass had filled it by repeating a pair of the painter's boards
11 px apart, where his boards are 11.5 to 16 px apart along the house: the copies' laps fell between his), and the
window's lower edge soft.

The wall (tools/src/edits/facade_wall.png, 255: its pixels, behind the tree too) is the house's front from its near corner
to its far one (x 140..327), from the soffit's line on its ray (s 0.983) down to the dagashi-ya's drip cap and to the
canopy's flashing (s 0.18), the window's glass, the giant screen and its frame and the downpipe left out. The painter's
wall as it was, the four layers cut to BOX, is kept in tools/src/edits/facade_src_*.webp (8292864): every run starts
from them, so the tool gives the same bytes after any other tool. Its boards are on rays through the street's vanishing
point VP (700, 615): a ray keeps s = (615 - y) / (700 - x), the board's height over the eye over the front's distance
from the street's axis, so the laps are at even steps of s (his, measured: S_LAP, S_STEP; 20 cm boards).

The draft: tools/src/edits/facade_tex_draft.webp, a frontal sheet of the wood (old oxblood shitami-ita, 17 level laps,
asked with facade_tex_prompt.txt and nothing else). A first draft asked in context (facade_low_*: a crop of the street
repainted) gave crisp boards but laps off the street's rays by up to a board and flat faces: kept for the record, unused.

Drawing it:
1. The geometry is the street's, the wood the sheet's: each pixel the sheet's mean over 4 x 4 points of it (SS), each
   point carried onto the sheet by its plane: on the front its board from s, its place along the boards from its
   distance F / (700 - x); on the hip's end face, left of CORNER above END_Y, level boards at the front's laps at the
   corner. The sheet's laps found on it (the steep fall from its boards' lit edge into the shadow under it); its 16
   boards come round again shifted along (TEX_SHIFT), mirrored past its ends.
2. The painter's light (R2, R18, R29): in Lab, the wall's low frequencies (below SIGMA px) are his, each face's own (the
   front, the end face), measured on his wall where he painted it (under his old tree: his light at its nearest); the
   boards, their edges and their grain the sheet's (its detail above SIGMA, times CONTRAST, its colour's times CHROMA).
   His sill's shadow (a few rows, too thin for SIGMA) laid back from his own rows under the sill (sill_shade).
3. One hand: FAMILIES tone families over the wall (k-means in Lab), each pixel its family's colour.
4. The window's outer frame stays his (his lit edge, one colour, HILITE; his pink casing; his reveal's shade): from the
   hole the glass is in out to his lit edge on the head, TRIM px on the jambs, only the sill's 1 px lit edge under it;
   where his old tree hid a jamb, his jamb's nearest pixel up or down its column (trim_mask, compose). On the right
   jamb (JAMB), down its straight run, his reveal one tone and his casing one tone, each his own (its median there).
5. Written on the wall's pixels only, never under the tree in front (tools/src/left_tree_mask.png when it exists, 255:
   the tree; else the old tree's silhouette, tools/src/edits/facade_tree_mask.png): layer_city_off the new wall;
   street_unlit the new wall times the painter's own power-cut change there (per pixel, his sill's lit edge and the
   window's spill on the wall go out as his did; under his old tree, his wall's nearest); street_sun his low sun's mark
   on the wall (255 where his wall had none); night_far 0 (the street's). Every other byte as before, so it can run
   after any tool, again and again.
Needs Pillow, numpy and scipy.
"""
import base64, io, json, os, sys, time, urllib.request, urllib.error
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EDITS = os.path.join(ROOT, 'tools', 'src', 'edits')
ASSETS = os.path.join(ROOT, 'assets')
MODEL = 'openai/gpt-5.4-image-2'
IW, IH = 1456, 816
VP = (700.0, 615.0)
BOX = (130, 60, 340, 570)                        # the wall's box (x0, y0, x1, y1): the sources are cut to it
S_TOP, S_FLASH = 0.983, 0.18                     # the soffit's ray (tools/left_eaves.py) and the canopy's flashing's
S_LAP, S_STEP = 0.530, 0.0302                    # the painter's laps (his shadow lines, measured by his far corner)
CAP = ((140.0, 474.0), (228.0, 497.0))           # the dagashi-ya's drip cap's top, on its ray
NEAR, FAR = 140, 327                             # the front's near and far columns (its corners)
CORNER = 158                                     # the near corner under the roof (left of it, the hip's level end face)
CROPS = {'low': (120, 250, 352, 598)}           # the in-context draft's crop (x0, y0, x1, y1): 1024 x 1536 (unused)
ANS = (1024, 1536)
SIGMA = 10.0                                     # the painter's light kept below this scale (px)
CONTRAST = 1.0                                   # the sheet's detail over it (lightness), times this
CHROMA = 0.5                                     # (and its colour's)
SS = 4                                           # points per pixel side, each pixel the sheet's mean over them
F = 959.5                                        # the street's focal (px; tools/left_eaves.py)
END_Y = 300                                      # the hip's end face: left of CORNER, above this row (its lower part is
                                                 # behind the tree, the ground floor's front below it runs on to x 140)
TEX_BASE = 30                                    # the sheet's board laid on the wall's board 0 (s S_LAP), counted up
TEX_SHIFT = 517.0                                # along the boards, each time the sheet's boards come round again (px)
FAMILIES = 18
HILITE = (178, 82, 99)                           # the painter's lit edge on the window's frame (one colour)
TRIM = (3.5, 9.5, 8.5)                           # the window's frame's width from its hole, left, top, right (px; his lit
                                                 # edge, his casing, his reveal's shade, as measured)
S_SILL = 0.618                                   # the window sill's ray
JAMB = (306, 311, 312)                           # the window's right jamb (columns): its reveal from, his lit edge, his
                                                 # casing (the reveal and the casing each one tone: compose)
TREE = os.path.join(ROOT, 'tools', 'src', 'left_tree_mask.png')
TREE_OWN = os.path.join(EDITS, 'facade_tree_mask.png')
LOG = os.environ.get('FACADE_LOG')               # (a file the calls are logged to, if set)


# ---- files ----
def load(p, mode='RGBA'):
    return np.asarray(Image.open(p).convert(mode)).astype(np.float64)


def save(a, p, mode):
    Image.fromarray(np.clip(np.round(a), 0, 255).astype(np.uint8), mode).save(p, 'WEBP', lossless=True, quality=100, method=6, exact=True)


def src(name, mode='RGBA'):
    return load(os.path.join(EDITS, f'facade_src_{name}.webp'), mode)


def grids():
    x0, y0, x1, y1 = BOX
    yy, xx = np.mgrid[y0:y1, x0:x1]
    return xx + 0.5, yy + 0.5


def ray_s(xc, yc):
    return (VP[1] - yc) / (VP[0] - xc)


def luma(a):
    return a[..., 0] * 0.299 + a[..., 1] * 0.587 + a[..., 2] * 0.114


def lab(c):
    """sRGB 0-255 -> CIE Lab (D65)."""
    a = np.clip(c, 0, 255) / 255.0; l = np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)
    xyz = l @ np.array([[0.4124564, 0.3575761, 0.1804375], [0.2126729, 0.7151522, 0.0721750], [0.0193339, 0.1191920, 0.9503041]]).T
    xyz = xyz / np.array([0.95047, 1.0, 1.08883]); f = np.where(xyz > (6 / 29) ** 3, np.cbrt(xyz), xyz / (3 * (6 / 29) ** 2) + 4 / 29)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)


def unlab(L):
    fy = (L[..., 0] + 16) / 116; fx = fy + L[..., 1] / 500; fz = fy - L[..., 2] / 200
    f = np.stack([fx, fy, fz], -1); d = 6 / 29
    xyz = np.where(f > d, f ** 3, 3 * d * d * (f - 4 / 29)) * np.array([0.95047, 1.0, 1.08883])
    l = xyz @ np.array([[3.2404542, -1.5371385, -0.4985314], [-0.9692660, 1.8760108, 0.0415560], [0.0556434, -0.2040259, 1.0572252]]).T
    l = np.clip(l, 0, 1); a = np.where(l <= 0.0031308, 12.92 * l, 1.055 * l ** (1 / 2.4) - 0.055)
    return a * 255.0


# ---- the painter's wall and its masks (--prep, once) ----
def prep(render):
    """The painter's wall as it is (the four layers cut to BOX), the wall's mask, the old tree's silhouette, the inputs."""
    x0, y0, x1, y1 = BOX
    if os.path.exists(os.path.join(EDITS, 'facade_src_city.webp')):     # (cut once, from the street as it was: the inputs only)
        r = load(render, 'RGB')
        for name in CROPS: make_input(name, r)
        return
    city = load(os.path.join(ASSETS, 'layer_city_off.webp'))
    for n, p, m in (('city', 'layer_city_off.webp', 'RGBA'), ('unlit', 'street_unlit.webp', 'RGBA'),
                    ('sun', 'street_sun.webp', 'RGB'), ('nf', 'night_far.webp', 'RGB')):
        save(load(os.path.join(ASSETS, p), m)[y0:y1, x0:x1], os.path.join(EDITS, f'facade_src_{n}.webp'), m)
    wall, tree = masks_from(city)
    Image.fromarray((wall * 255).astype(np.uint8)).save(os.path.join(EDITS, 'facade_wall.png'))
    Image.fromarray((tree * 255).astype(np.uint8)).save(TREE_OWN)
    print('wall', int(wall.sum()), 'px (behind the tree too); the old tree over it', int((wall & tree).sum()))
    r = load(render, 'RGB')
    for name in CROPS: make_input(name, r)


def masks_from(city):
    """The wall (its plane less the window's glass and reveals, the screen and its frame, the pipe) and the old tree's
    silhouette over it, in BOX."""
    x0, y0, x1, y1 = BOX
    c = city[y0:y1, x0:x1]; R, G, B = c[..., 0], c[..., 1], c[..., 2]; L = luma(c)
    xc, yc = grids(); xx = np.floor(xc).astype(int); yy = np.floor(yc).astype(int)
    red = (R - B > 8) & (R - G > 12)
    def full(a, x, y):
        z = np.zeros((y1 - y0, x1 - x0), bool); z[y - y0:y - y0 + a.shape[0], x - x0:x - x0 + a.shape[1]] = a; return z
    glass = full(load(os.path.join(ASSETS, 'win_z7_up.webp'))[..., 3] > 0, 216, 191)
    glass = ndi.binary_fill_holes(ndi.binary_closing(glass, np.ones((3, 3)), iterations=3))       # (its leaves' holes: glass behind them)
    scr = full(load(os.path.join(ASSETS, 'z7_bigscreen_naruto.webp'))[:, :86, 3] > 0, 241, 418)
    top = np.where(xx >= CORNER, yc >= VP[1] - S_TOP * (VP[0] - xc), yy >= 82)
    (cx0, cy0), (cx1, cy1) = CAP
    bot = np.where(xx < 228, yc < cy0 + (xc - cx0) * (cy1 - cy0) / (cx1 - cx0), yc < VP[1] - S_FLASH * (VP[0] - xc))
    poly = (xx >= NEAR) & (xx <= FAR) & top & bot
    # the old tree: dark leaves, not the wall's red, joined, its gaps closed (it is never touched: its silhouette)
    area = (yy > 60) & (yy < 500) & (((xx < 250) & top) | (xx < NEAR))
    dark = area & ~red & (L < 60) & ~ndi.binary_dilation(glass) & bot
    lb, n = ndi.label(dark); sz = ndi.sum(dark, lb, range(1, n + 1)); big = lb == 1 + int(np.argmax(sz))
    keep = np.unique(lb[ndi.binary_dilation(big, iterations=2) & dark]); tree = np.isin(lb, keep[keep > 0])
    tree = tree | (ndi.binary_fill_holes(ndi.binary_closing(tree, np.ones((3, 3)), iterations=2)) & ~glass & bot)
    # what is not the wall in its plane: the window's reveals by its glass, the screen's frame, the far corner's line
    nonred = poly & ~red & ~tree
    objs = (ndi.binary_dilation(glass, iterations=4) | ndi.binary_dilation(scr, iterations=8) | (xx >= FAR - 1)) & nonred
    lb, n = ndi.label(nonred & ~objs); sz = ndi.sum(nonred & ~objs, lb, range(1, n + 1))
    objs |= np.isin(lb, 1 + np.where(sz >= 40)[0])                     # (a big dark thing on the wall: not the wall)
    wall = poly & ~glass & ~scr & ~objs
    return wall, tree


def tree_mask():
    """255: the tree in front (day16a's, when it is there; else the old tree's silhouette), in BOX."""
    x0, y0, x1, y1 = BOX
    if os.path.exists(TREE):
        m = np.asarray(Image.open(TREE).convert('L')) > 127
        return m[y0:y1, x0:x1] if m.shape == (IH, IW) else m
    return np.asarray(Image.open(TREE_OWN).convert('L')) > 127


def wall_mask():
    return np.asarray(Image.open(os.path.join(EDITS, 'facade_wall.png')).convert('L')) > 127


def hole(wall):
    """The hole in the wall the window's glass is in (its glass, its reveals, its sill's lit edge)."""
    x0, y0 = BOX[:2]
    glass = np.zeros(wall.shape, bool); a = load(os.path.join(ASSETS, 'win_z7_up.webp'))[..., 3] > 0
    glass[191 - y0:191 - y0 + a.shape[0], 216 - x0:216 - x0 + a.shape[1]] = a
    lb, _ = ndi.label(~wall); k = np.unique(lb[glass]); return np.isin(lb, k[k > 0])


def sill_shade(wall, seen, L):
    """The sill's shadow on the boards under it, as the painter has it: per row under the sill (1 to 8), his mean lightness
    there over his mean 7 and 8 rows under it, along the sill (where its bottom is on the sill's ray); 1 elsewhere."""
    core = hole(wall); xc, yc = grids(); h = wall.shape[0]
    below = np.zeros(wall.shape, int)
    for x in range(wall.shape[1]):
        c = np.nonzero(core[:, x])[0]
        if len(c) and abs(ray_s(xc[0, x], yc[c.max(), 0]) - S_SILL) < 0.015:
            b = c.max(); below[b + 1:min(b + 9, h), x] = np.arange(1, min(b + 9, h) - b)
    out = np.ones(wall.shape); r = seen & (below >= 7)
    if r.sum() < 10: return out
    ref = L[r].mean()
    for d in range(2, 7):
        m = seen & (below == d)
        if m.sum() > 10: out[below == d] = min(1.0, L[m].mean() / ref)
    return out


def trim_mask(wall):
    """The window's outer frame, the painter's (his lit edge, his pink casing, his reveal's shade): from the window's hole
    out to his lit edge (its one colour, HILITE) on the head, TRIM px on the jambs (left, top's sides, right: as measured
    on his), and under the sill only its 1 px lit edge, the boards running up to it."""
    core = hole(wall); xc, yc = grids()                                                        # (less the sill's thin lit line, on its ray: the
    body = core & ~(core & ~ndi.binary_opening(core, np.ones((3, 3))) & (ray_s(xc, yc) < S_SILL + 0.01))   # frame's foot
    d, (iy, ix) = ndi.distance_transform_edt(~body, return_indices=True)    # ends with the hole's corner)
    yy, xx = np.mgrid[0:wall.shape[0], 0:wall.shape[1]]
    dy, dx = yy - iy, xx - ix                                               # (from its nearest hole pixel)
    side = np.where(dy > 0.3 * d, 0, np.where(dy < -0.3 * d, 1, np.where(dx < 0, 2, 3)))   # (under, top, left, right)
    jambs = ((side == 2) & (d <= TRIM[0])) | ((side == 3) & (d <= TRIM[2]))
    lit = (src('city')[..., :3] == HILITE).all(-1) & (d <= 16)
    head = wall & ~lit & (side == 1) & (d <= 16) & (dx >= -TRIM[0]) & (dx <= TRIM[2])
    lb, _ = ndi.label(head | body); k = np.unique(lb[body]); head &= np.isin(lb, k[k > 0])   # (up to his lit edge)
    head |= lit & ndi.binary_dilation(head, np.ones((3, 3))) & (side != 0)
    return wall & (head | jambs | (ndi.distance_transform_edt(~core) <= 1))


def make_input(name, render):
    """The crop at 14 h, the old tree's leaves over the wall taken out: each such pixel the wall's nearest pixel on its own
    ray (its board), either way; nearest-neighbour up to the answer's size."""
    cx0, cy0, cx1, cy1 = CROPS[name]; x0, y0 = BOX[:2]
    img = render.copy()
    city = src('city')
    wall = wall_mask(); tree = np.asarray(Image.open(TREE_OWN).convert('L')) > 127
    wb = np.zeros((IH, IW), bool); tb = np.zeros((IH, IW), bool)
    wb[y0:BOX[3], x0:BOX[2]] = wall; tb[y0:BOX[3], x0:BOX[2]] = tree
    # (the wall in the render is the layer's at 14 h; under the title the layer's own)
    img[y0:BOX[3], x0:BOX[2]][wall & ~tree] = city[..., :3][wall & ~tree]
    lb, _ = ndi.label(~wall); win = (lb == lb[270 - y0, 260 - x0]) | (lb == lb[480 - y0, 285 - x0])   # (the window's trims and
    near = np.zeros((IH, IW), bool)                                                                     # the screen's shade: no board)
    near[y0:BOX[3], x0:BOX[2]] = ndi.binary_dilation(~wall, iterations=5) | ndi.binary_dilation(win, iterations=12)
    need = wb & tb; seen = wb & ~tb & ~near                            # (the boards, not the trims or the wall's edges)
    for y, x in zip(*np.where(need)):
        dx, dy = VP[0] - x, VP[1] - y; nrm = np.hypot(dx, dy); dx, dy = dx / nrm, dy / nrm
        hit = None
        for t in range(1, 90):
            for tt in (t, -t):
                sx, sy = int(round(x + dx * tt)), int(round(y + dy * tt))
                if 0 <= sx < IW and 0 <= sy < IH and seen[sy, sx]: hit = (sy, sx); break
            if hit: break
        if not hit:                                                     # (else the same place on a board above or below)
            s0 = ray_s(x + 0.5, y + 0.5)
            for k in (1, -1, 2, -2, 3, -3, 4, -4, 5, -5, 6, -6, 8, -8, 10, -10):
                sy = int(np.floor(VP[1] - (s0 + k * S_STEP) * (VP[0] - x - 0.5)))
                if 0 <= sy < IH and seen[sy, x]: hit = (sy, x); break
        if hit: img[y, x] = img[hit]
    crop = img[cy0:cy1, cx0:cx1]
    im = Image.fromarray(np.clip(np.round(crop), 0, 255).astype(np.uint8)).resize(ANS, Image.NEAREST)
    im.save(os.path.join(EDITS, f'facade_{name}_in.webp'), 'WEBP', lossless=True, quality=100, method=6)
    print(name, 'input', im.size, 'from', CROPS[name], '| tree pixels filled', int(need[cy0:cy1, cx0:cx1].sum()))


# ---- the boards: the texture sheet laid on the wall's rays ----
def tex_laps(t):
    """The sheet's laps: for each of its dark shadow lines (rows of its row profile, level across it), the row where the lit
    edge of the board above meets the shadow (the steepest fall just over the line's darkest row), sub-pixel."""
    L = luma(t); prof = L.mean(1); med = np.median(prof)
    mins = [r for r in range(3, len(prof) - 3) if prof[r] == prof[r - 3:r + 4].min() and prof[r] < med - 15]
    laps = []
    for r in mins:
        d = prof[r - 8:r + 1]; g = d[:-1] - d[1:]; i = int(np.argmax(g)); laps.append(r - 8 + i + 0.5)
    return np.array(laps)


def render():
    """The wall drawn from the sheet over BOX: each pixel the mean of the sheet over 4 x 4 points of it, each point carried
    onto the sheet by its plane (the front: its board from s, its place along the boards from the distance F / (700 - x); the
    hip's end face left of CORNER above END_Y: level boards at the front's laps at the corner, along x). Returns RGB."""
    t = load(os.path.join(EDITS, 'facade_tex_draft.webp'), 'RGB')
    laps = tex_laps(t); nb = len(laps) - 1; ptex = float(np.median(np.diff(laps)))
    x0, y0, x1, y1 = BOX; h, w = y1 - y0, x1 - x0
    acc = np.zeros((h, w, 3)); n = SS * SS
    yy, xx = np.mgrid[y0:y1, x0:x1].astype(float)
    for j in range(SS):
        for i in range(SS):
            X = xx + (i + 0.5) / SS; Y = yy + (j + 0.5) / SS
            end = (X < CORNER) & (Y < END_Y)
            sv = np.where(end, (VP[1] - Y) / (VP[0] - CORNER), (VP[1] - Y) / (VP[0] - X))
            f = (sv - S_LAP) / S_STEP; k = np.floor(f); ph = f - k               # (its board, and where on it: 0 its foot, 1 its top)
            ib = (TEX_BASE - k.astype(int)) % nb + 1; wrap = (TEX_BASE - k.astype(int) - 1) // nb
            row = laps[ib] - ph * (laps[ib] - laps[ib - 1])
            z = np.where(end, (CORNER - X) / (S_STEP * (VP[0] - CORNER)), F / (VP[0] - X) / S_STEP)   # (in board heights)
            u = z * ptex + wrap * TEX_SHIFT
            u = np.abs(((u % (2 * t.shape[1] - 2)) + 2 * t.shape[1] - 2) % (2 * t.shape[1] - 2))
            u = np.where(u > t.shape[1] - 1, 2 * (t.shape[1] - 1) - u, u)         # (mirrored past the sheet's edge)
            for c in range(3):
                acc[..., c] += ndi.map_coordinates(t[..., c], [row, u], order=1, mode='nearest')
    return acc / n


def smooth_in(v, m, sigma):
    """v's mean over m below the scale sigma (normalised: the mask's edge not darkened)."""
    w = ndi.gaussian_filter(m.astype(float), sigma)
    return np.stack([ndi.gaussian_filter(np.where(m, v[..., c], 0), sigma) for c in range(v.shape[-1])], -1) / np.maximum(w, 1e-6)[..., None]


def kmeans(X, k, it=30, seed=0):
    C = X[np.argsort(X[:, 0])[np.linspace(0, len(X) - 1, k).astype(int)]].copy()
    for _ in range(it):
        d = ((X[:, None, :] - C[None]) ** 2).sum(-1); lb = d.argmin(1)
        for j in range(k):
            if (lb == j).any(): C[j] = X[lb == j].mean(0)
    d = ((X[:, None, :] - C[None]) ** 2).sum(-1)
    return C, d.argmin(1)


def new_wall():
    """The wall's new colours over BOX (the city layer's RGB) and its mask: the sheet's boards, in the painter's light."""
    wall = wall_mask()
    P = src('city')[..., :3]
    seen = wall & ~(np.asarray(Image.open(TREE_OWN).convert('L')) > 127)    # (the painter's wall where he painted it)
    xc, yc = grids(); end = (xc < CORNER) & (yc < END_Y)
    T = lab(render())
    N = np.zeros_like(T)
    for plane in (end, ~end):                                               # (each face its own light: R29)
        m, sm = wall & plane, seen & plane
        if not m.any(): continue
        Pl = smooth_in(lab(P), sm, SIGMA)
        far = m & ~ndi.binary_dilation(sm, iterations=int(2 * SIGMA))       # (under the old tree, far from his wall: his
        if far.any():                                                       # wall's light at its nearest)
            _, (iy, ix) = ndi.distance_transform_edt(~sm, return_indices=True)
            Pl = np.where(far[..., None], smooth_in(lab(P), sm, 2 * SIGMA)[iy, ix], Pl)
        Tl = smooth_in(T, m, SIGMA)
        d = T - Tl; d[..., 0] *= CONTRAST; d[..., 1:] *= CHROMA
        N = np.where(m[..., None], Pl + d, N)
    N[..., 0] *= sill_shade(wall, seen, lab(P)[..., 0])                    # (the sill's shadow: below the light's scale)
    X = N[wall]; C, lb = kmeans(X, FAMILIES)
    q = np.full(wall.shape, -1); q[wall] = lb
    out = P.copy(); out[wall] = unlab(C[q[wall]])
    return out, wall, {}


def compose(dst=None):
    """The four layers written on the wall's pixels not under the tree in front: the boards, and the window's frame as the
    painter drew it (where his old tree hid it, his frame's nearest pixel up or down its column: its jambs are upright)."""
    x0, y0, x1, y1 = BOX
    rgb, wall, info = new_wall()
    draw = wall & ~tree_mask()
    P = src('city'); U = src('unlit'); S = src('sun', 'RGB')
    seen = wall & ~(np.asarray(Image.open(TREE_OWN).convert('L')) > 127)
    _, (iy, ix) = ndi.distance_transform_edt(~seen, return_indices=True)   # (under his old tree: his wall's nearest)
    ratio = np.where(P[..., :3] > 0, (U[..., :3] + 0.5) / (P[..., :3] + 0.5), 1.0)[iy, ix]
    unl = np.clip(rgb * ratio, 0, 255)
    sun = np.where(S[..., :1] > 0, S, 255.0)[iy, ix]                        # (his low sun's mark: the wall's, 255 where it had none)
    frame = trim_mask(wall)
    fy, fx = np.mgrid[0:wall.shape[0], 0:wall.shape[1]]
    for x in np.unique(np.nonzero(frame & ~seen)[1]):                       # (his frame, where hidden: up or down its column)
        have = np.nonzero(frame[:, x] & seen[:, x])[0]
        for y in np.nonzero(frame[:, x] & ~seen[:, x])[0]:
            if len(have): fy[y, x] = have[np.argmin(np.abs(have - y))]
    rgb = rgb.copy(); rgb[frame] = P[..., :3][fy, fx][frame]
    unl[frame] = U[..., :3][fy, fx][frame]; sun[frame] = S[fy, fx][frame]
    # the right jamb (the owner's review: a soft mottled strip): where its reveal, his lit edge and his casing run straight
    # down, the reveal one tone and the casing one tone (each his own, its median there), his lit edge between them; in
    # the power cut his change there (the rows' mean, smoothed down the jamb: the window's spill near the sill goes out)
    a_, l_, c_ = (x - x0 for x in JAMB)
    rows = frame[:, a_:c_ + 2].all(1) & (rgb[:, l_] == HILITE).all(-1)
    for cols in (slice(a_, l_), slice(c_, c_ + 1)):
        t_ = np.round(np.median(rgb[rows, cols].reshape(-1, 3), 0))
        r_ = ((unl[:, cols] + 0.5) / (rgb[:, cols] + 0.5)).mean(1) * rows[:, None]
        r_ = ndi.gaussian_filter1d(r_, 3.0, axis=0) / np.maximum(ndi.gaussian_filter1d(rows * 1.0, 3.0)[:, None], 1e-6)
        rgb[rows, cols] = t_; unl[rows, cols] = np.clip(t_[None, None] * r_[rows][:, None], 0, 255)
    paths = {'city': 'layer_city_off.webp', 'unlit': 'street_unlit.webp', 'sun': 'street_sun.webp', 'nf': 'night_far.webp'}
    for key, p in paths.items():
        mode = 'RGBA' if key in ('city', 'unlit') else 'RGB'
        a = load(os.path.join(ASSETS, p), mode).copy(); sub = a[y0:y1, x0:x1]
        if key == 'city': sub[..., :3][draw] = rgb[draw]; sub[..., 3][draw] = 255
        if key == 'unlit': sub[..., :3][draw] = unl[draw]; sub[..., 3][draw] = 255
        if key == 'sun': sub[draw] = sun[draw]
        if key == 'nf': sub[draw] = 0
        out = os.path.join(dst, p) if dst else os.path.join(ASSETS, p)
        old = np.asarray(Image.open(out).convert(mode)) if os.path.exists(out) else None
        if old is not None and (old == np.clip(np.round(a), 0, 255).astype(np.uint8)).all():
            print(p, 'already has it'); continue
        save(a, out, mode); print(p, 'written')
    print('drafts', json.dumps(info), '| wall drawn', int(draw.sum()), 'px (its frame', int((draw & frame).sum()),
          '); under the tree', int((wall & ~draw).sum()))
    return rgb, wall, draw


# ---- the call (--ask) ----
def api_key():
    k = os.environ.get('OPENROUTER_API_KEY')
    if k: return k
    p = os.path.expanduser('~/.config/openrouter/key')
    return open(p).read().strip() if os.path.exists(p) else 'proxy-injected'


def credits():
    req = urllib.request.Request('https://openrouter.ai/api/v1/credits', headers={'Authorization': 'Bearer ' + api_key()})
    d = json.loads(urllib.request.urlopen(req, timeout=60).read())['data']
    return d['total_credits'] - d['total_usage']


def log(msg):
    print(msg)
    if LOG: open(LOG, 'a').write(time.strftime('%H:%M:%S ') + msg + '\n')


def ask(name, floor=2.0):
    """One draft: 'tex' the texture sheet, from its prompt alone (facade_tex_prompt.txt, landscape); a crop's name, its input
    with facade_style.txt and its own prompt."""
    if name == 'tex':
        prompt = open(os.path.join(EDITS, 'facade_tex_prompt.txt')).read().strip(); ar = '3:2'; refs = []
    else:
        inp = Image.open(os.path.join(EDITS, f'facade_{name}_in.webp')).convert('RGB')
        style = open(os.path.join(EDITS, 'facade_style.txt')).read().strip()
        prompt = style + '\n\n' + open(os.path.join(EDITS, f'facade_{name}_prompt.txt')).read().strip()
        buf = io.BytesIO(); inp.save(buf, 'PNG')
        ar = '1:1' if inp.size[0] == inp.size[1] else ('3:2' if inp.size[0] > inp.size[1] else '2:3')
        refs = [{'type': 'image_url', 'image_url': {'url': 'data:image/png;base64,' + base64.b64encode(buf.getvalue()).decode()}}]
    bal = credits()
    log(f'{name}: {CROPS.get(name, "texture sheet")}, balance before {bal:.4f} $')
    if bal < floor: sys.exit(f'balance {bal:.3f} $ under the floor {floor} $: no call')
    body = {'model': MODEL, 'prompt': prompt, 'aspect_ratio': ar, 'quality': 'high', 'n': 1, 'output_format': 'png'}
    if refs: body['input_references'] = refs
    req = urllib.request.Request('https://openrouter.ai/api/v1/images', data=json.dumps(body).encode(),
                                 headers={'Authorization': 'Bearer ' + api_key(), 'Content-Type': 'application/json'})
    try:
        d = json.loads(urllib.request.urlopen(req, timeout=900).read())
    except urllib.error.HTTPError as e:
        log(f'{name}: refused, {e.code}: {e.read()[:300]!r}; balance after {credits():.4f} $'); sys.exit(1)
    im = Image.open(io.BytesIO(base64.b64decode(d['data'][0]['b64_json']))).convert('RGB')
    im.save(os.path.join(EDITS, f'facade_{name}_draft.webp'), 'WEBP', lossless=True, quality=100, method=6)
    log(f'{name}: answer {im.size}, cost {d.get("usage", {}).get("cost")} $, balance {bal:.4f} -> {credits():.4f} $')


def preview(dst):
    os.makedirs(dst, exist_ok=True)
    rgb, wall, draw = compose(dst)
    P = src('city')[..., :3]; b = P.copy(); a = P.copy(); a[draw] = rgb[draw]
    Image.fromarray(np.concatenate([b, a], 1).astype(np.uint8)).resize((b.shape[1] * 6, b.shape[0] * 3), Image.NEAREST).save(os.path.join(dst, 'wall_x3.png'))


if __name__ == '__main__':
    if '--prep' in sys.argv: prep(sys.argv[sys.argv.index('--prep') + 1])
    elif '--ask' in sys.argv: ask(sys.argv[sys.argv.index('--ask') + 1])
    elif '--preview' in sys.argv: preview(sys.argv[sys.argv.index('--preview') + 1])
    else: compose()
