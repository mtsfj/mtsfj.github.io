#!/usr/bin/env python3
"""The cherry's crown redrawn crisp from generated drafts, in the painter's hand: assets/fuji_tree.webp, fuji_night.webp and
fuji_front.webp rebuilt from their before copies and the drafts kept in tools/src/edits (no call).

    python3 tools/cherry_crown.py               (writes the three layers; then python3 tools/fuji_aux.py, which must give the
                                                 same fuji_aux.webp: the outline and every alpha are kept)
    python3 tools/cherry_crown.py --preview DIR (writes them to DIR instead)

The crown is every visible pixel of the cherry (fuji_aux R, not under the street layer or shown by the page all the same:
cherry_crown_seen.webp, a 14 h render with the crown keyed green, its share of each pixel): its upper part in fuji_tree, its
lower part painted with the mountain in fuji_night (below Fuji's right flank), the copies fuji_front holds in front of the
city. It was a soft, continuous-tone texture (0.64 colours per pixel); it is now clumps of blossom 6-14 px with crisp
edges, lit on top by the dusk, lilac under, the painter's limbs between them (0.08 colours per pixel).

The drafts: three tiles of the street at 14 h (cherry_crown_<T>_in.webp: the crown's pixels its raw layers, so neither the
lamp's lit air nor Red in front of it; 186 x 186 scene px brought to 1024 x 1024 by nearest neighbour), sent with its prompt
(cherry_crown_<T>_prompt.txt), A and B with the painter's oden's tree as a reference of his pixel handling
(cherry_crown_ref.webp), C in context instead (its input carries the crown above row 372 already redrawn from A and B, its
prompt asks for the same handling: alone, its clumps came out larger and rounder, a step at the seam); the answer kept as
cherry_crown_<T>_draft.webp. They overlap by 42 and 92 rows.

Bringing them down:
1. Each draft registered on its input (a scale about the centre and a shift, by the edges outside the crown's inside), then
   averaged to the scene's pixels (each the mean of the answer's pixels it covers). R17, per tile: the painter's limbs dark
   in the draft (within 1 px), the fixed pixels' residual.
2. The painter's light (R2, R18): in Lab, each tile's low frequencies (below SIGMA px, over the crown's opaque pixels)
   replaced by the painter's: the dusk from the upper left and every large light stay his, as light and as pink, the
   clumps are the draft's; no tile is lighter or pinker than the next.
3. One crown: the tiles joined along least-difference paths through their overlaps (one row step a column at most).
4. One hand: FAMILIES tone families for the whole crown (k-means in Lab), each pixel its family's colour; a lone pixel
   takes its neighbours' family, a dark one-pixel twig stays. Every pixel of the painter's limbs stays dark (his branches,
   where he drew them; the rustle's spots on them), in LIMB_FAMILIES tones of his own limbs' colours, the one nearest his.
5. The light through the crown: his veiled gaps (alpha 153, the salmon specks at dusk) and his specks of sky (within GAP_DE
   of the sky behind, 3 px or more inside the outline) stay exactly; where a draft opens the crown onto the sky (within
   GAP_DE of it, 3 x 3 majority, 4 px or more, off the outline, above the flank) a new
   gap is veiled by tools/cherry_gaps.py's rule (the sky's own colour at 60 %). Every other alpha is kept, so the outline,
   fuji_aux, the lightning's rims (fuji_flash_tree), the lamp's lit air (AIR.sky) and the snow's support do not move; on the
   soft edge (partial alpha) a pixel the draft leaves as sky takes the sky's colour, the others the clump's.
6. Written: fuji_tree (the upper crown), fuji_night (the lower crown's RGB only), fuji_front (its copies in the crown take
   the new colours, their alpha kept), except where the street's layer in front of them is B or the right pole's lamp
   (FRONT_B, FRONT_LAMP): the cherry grows behind the Pokemon Centre, tens of metres back, and is never in front of the
   block whose top was raised on 14/11 (tools/building_tops.py) nor of the lamp's head and arm; fuji_front is cleared
   there (alpha 0), its copies had left pink specks on B's dark top and over the lamp's arm. The crown's pixels wholly
   hidden 3 px under the street take their nearest visible neighbour's colour (the rustle moves pixels by up to 2-3 px).
   Every other byte as before.
7. What reads the crown's colours keeps its verdicts: street.js gldCherry() (the gliders go behind fuji_night's pixels that
   are above the flank, bright or pink) and tools/fuji_aux.py (run on the new layers in a scratch folder, it must give the
   committed fuji_aux.webp over the far layers' box, its R, G and B). A redrawn pixel that changes either takes the nearest
   family that does not, else stays the painter's (pinned); the rock's pockets in the canopy (the mountain's foot seen
   through the crown, fuji_aux.MASKS on the before layers) are not the crown and stay his. fuji_aux is run again until it
   gives the same (a nudge of its rock's colour field moves a pixel 15 px away across its test's line).
Needs Pillow, numpy and scipy.
"""
import json, os, sys
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EDITS = os.path.join(ROOT, 'tools', 'src', 'edits')
IW, IH = 1456, 816
PL = (376, 66)                       # the far layers' place (640 x 640)
AUXX = 320                           # fuji_aux.webp's left
SKY = (-160, -160, 1776, 1136)       # the sky's plane, its image stretched over it (tools/cherry_gaps.py)
TILES = {'A': (838, 52, 1024, 238), 'B': (790, 196, 976, 382), 'C': (760, 290, 946, 476)}
ANS = 1024                           # the answer's side
SIGMA = 16                           # the painter's light kept below this scale (R2, R18)
CONTRAST = 1.0                       # the draft's own detail above it, times this
FAMILIES = 28
LIMB_FAMILIES = 6
VEIL = 0.6
GAP_DE = 6.0                         # a draft's pixel within this Delta E of the sky behind it: the sky shows there
GLD_BOX = (760, 330, 1016, 706)      # street.js gldCherry(): fuji_night's pixels there that pass its test hide the gliders
FRONT_B = 940                        # right of this column the street's layer, where opaque, is B (its raised top, its edge)
FRONT_LAMP = (843, 128, 1022, 192)   # the right pole's lamp, its head and arm to the pole (x0, y0, x1, y1): its metal there
FRONT_OPAQUE = 200                   # (the street's layer that opaque covers the crown: fuji_front cleared over it)


def load(p):
    return np.asarray(Image.open(p).convert('RGBA')).astype(np.float64)


def save(a, p):
    Image.fromarray(np.clip(np.round(a), 0, 255).astype(np.uint8), 'RGBA').save(p, 'WEBP', lossless=True, quality=100, method=6, exact=True)


def scene(a, x, y):
    out = np.zeros((IH, IW, a.shape[2])); h, w = a.shape[:2]; y1, x1 = min(IH, y + h), min(IW, x + w)
    out[y:y1, x:x1] = a[:y1 - y, :x1 - x]; return out


def lab(c):
    """sRGB 0-255 -> CIE Lab (D65)."""
    a = np.clip(c, 0, 255) / 255.0; l = np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)
    xyz = l @ np.array([[0.4124564, 0.3575761, 0.1804375], [0.2126729, 0.7151522, 0.0721750], [0.0193339, 0.1191920, 0.9503041]]).T
    xyz = xyz / np.array([0.95047, 1.0, 1.08883]); f = np.where(xyz > (6 / 29) ** 3, np.cbrt(xyz), xyz / (3 * (6 / 29) ** 2) + 4 / 29)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)


def luma(c):
    return c @ np.array([0.2126, 0.7152, 0.0722])


def maps():
    """The before layers in the scene, the sky behind them, the street's cover, and the crown's classes."""
    tree, night, front = (scene(load(os.path.join(EDITS, f'cherry_crown_before_{n}.webp')), *PL) for n in ('tree', 'night', 'front'))
    aux = scene(load(os.path.join(ROOT, 'assets', 'fuji_aux.webp')), AUXX, PL[1])
    city = load(os.path.join(ROOT, 'assets', 'layer_city_off.webp'))
    sk = load(os.path.join(ROOT, 'assets', 'layer_sky.webp'))[..., :3]
    yy, xx = np.mgrid[0:IH, 0:IW]
    sx = np.clip(((xx + 0.5 - SKY[0]) / SKY[2] * sk.shape[1]).astype(int), 0, sk.shape[1] - 1)
    sy = np.clip(((yy + 0.5 - SKY[1]) / SKY[3] * sk.shape[0]).astype(int), 0, sk.shape[0] - 1)
    sky = sk[sy, sx]
    an = night[..., 3:4] / 255; bg = night[..., :3] * an + sky * (1 - an)          # what is behind fuji_tree
    at = tree[..., 3:4] / 255; raw = tree[..., :3] * at + bg * (1 - at)
    af = front[..., 3:4] / 255; rawf = front[..., :3] * af + raw * (1 - af)
    R = aux[..., 0] > 127
    street = city[..., 3] >= 5
    F = R & (front[..., 3] >= 5)                                                   # fuji_front's copies of the crown (drawn over the street)
    seen = scene(np.asarray(Image.open(os.path.join(EDITS, 'cherry_crown_seen.webp')).convert('L'))[..., None].astype(float), *PL)[..., 0] / 255
    M = (R & ~street) | F | (R & (seen > 0.5))                                     # every visible pixel of the crown
    hidden = R & street & (seen < 0.03)                                            # (under the street, all of it)
    a = tree[..., 3]
    inner = ndi.binary_erosion(ndi.binary_fill_holes(R), iterations=3)               # (3 px off the outline)
    lights = M & inner & (np.linalg.norm(lab(rawf) - lab(sky), axis=-1) < GAP_DE) & (a != 153)   # his specks of sky in the crown
    # B and the lamp in front of the crown (step 6): the street's layer opaque there, right of FRONT_B (B), or the lamp's
    # metal (bluer than red) in its box; fuji_front is cleared over them
    lx0, ly0, lx1, ly1 = FRONT_LAMP; cr, cb = city[..., 0], city[..., 2]
    lamp = (xx >= lx0) & (xx < lx1) & (yy >= ly0) & (yy < ly1) & (cb > cr)
    infront = (city[..., 3] >= FRONT_OPAQUE) & ((xx > FRONT_B) | lamp)
    return dict(tree=tree, night=night, front=front, sky=sky, bg=bg, raw=raw, rawf=rawf, R=R, street=street, F=F, M=M, hidden=hidden, lights=lights, infront=infront,
                up=M & (a > 0), lo=M & (a == 0), veil=M & (a == 153), soft=M & (a > 0) & (a < 255) & (a != 153),
                opaque=M & (a == 255))


def limbs(S):
    """The painter's limbs and twigs in the crown: dark lines (raw luminance 16 under its surroundings' and in the crown's
    darkest fifth), 4 px long or more."""
    L = luma(S['rawf']); M = S['M']
    w = ndi.gaussian_filter(M.astype(float), 6); loc = ndi.gaussian_filter(L * M, 6) / np.maximum(w, 1e-6)
    dark = M & (L < loc - 16) & (L < np.percentile(L[M], 22))
    lb, n = ndi.label(dark, np.ones((3, 3))); keep = np.zeros(n + 1, bool)
    for i, s in enumerate(ndi.find_objects(lb), 1):
        if s is not None and max(s[0].stop - s[0].start, s[1].stop - s[1].start) >= 4: keep[i] = True
    return keep[lb]


def register(t, S):
    """One tile's draft laid back on its input and brought to the scene's pixels; its R17 numbers."""
    x0, y0, x1, y1 = TILES[t]; w, h = x1 - x0, y1 - y0; K = ANS / w
    ix = load(os.path.join(EDITS, f'cherry_crown_{t}_in.webp'))[..., :3]
    dim = Image.open(os.path.join(EDITS, f'cherry_crown_{t}_draft.webp')).convert('RGB')
    if dim.size != (ANS, ANS): dim = dim.resize((ANS, ANS), Image.LANCZOS)
    dr = np.asarray(dim).astype(np.float64)
    M = S['M'][y0:y1, x0:x1]
    keep = ~np.asarray(Image.fromarray(ndi.binary_erosion(M, iterations=3).astype(np.uint8) * 255).resize((ANS, ANS), Image.NEAREST)).astype(bool)

    def edges(a):
        g = ndi.gaussian_filter(luma(a), K / 2); return np.hypot(ndi.sobel(g, 0), ndi.sobel(g, 1)) * keep

    def warp(a, s, dx, dy):
        c = (ANS - 1) / 2
        return np.stack([ndi.affine_transform(a[..., k], [s, s], offset=[c - c * s + dy, c - c * s + dx], order=1, mode='nearest') for k in range(3)], -1)
    E0 = edges(ix); E0 = (E0 - E0.mean()) / E0.std(); best = None; R = 14
    for s in np.arange(0.985, 1.0151, 0.005):
        E = edges(warp(dr, s, 0, 0)); E = (E - E.mean()) / E.std()
        Fc = np.fft.irfft2(np.conj(np.fft.rfft2(E0)) * np.fft.rfft2(E), s=E0.shape)
        sub = np.concatenate([np.concatenate([Fc[-R:, -R:], Fc[-R:, :R + 1]], 1), np.concatenate([Fc[:R + 1, -R:], Fc[:R + 1, :R + 1]], 1)], 0)
        iy, ixx = np.unravel_index(np.argmax(sub), sub.shape)
        v = sub[iy, ixx] / E0.size
        if best is None or v > best[0]: best = (v, round(float(s), 3), int(ixx - R), int(iy - R))
    v, s, dx, dy = best
    reg = warp(dr, s, dx, dy)
    down = lambda a: np.asarray(Image.fromarray(np.clip(np.round(a), 0, 255).astype(np.uint8)).resize((w, h), Image.BOX)).astype(np.float64)
    ds = down(reg); inp = down(ix)
    far = ~ndi.binary_dilation(M, iterations=3)
    info = dict(corr=round(float(v), 3), scale=s, shift=[dx, dy], fixed=round(float(np.abs(ds - inp).mean(-1)[far].mean()), 2))
    lm = S['limbs'][y0:y1, x0:x1]; Ld = luma(ds)
    dd = M & (Ld < np.percentile(Ld[M], 25)); info['limbs_kept'] = round(float(ndi.binary_dilation(dd, np.ones((3, 3)))[lm].mean()), 3)
    return ds, info


def lowpass(img, m, s):
    w = ndi.gaussian_filter(m.astype(float), s)
    return np.stack([ndi.gaussian_filter(img[..., c] * m, s) for c in range(3)], -1) / np.maximum(w, 1e-6)[..., None]


def seam(da, db, M, xr, yr):
    """The least-difference path y(x) across a horizontal overlap (rows yr, columns xr): one row step a column at most; above
    it the upper tile, from it down the lower one."""
    x0, x1 = xr; y0, y1 = yr
    cost = np.abs(da[y0:y1, x0:x1] - db[y0:y1, x0:x1]).sum(-1) * M[y0:y1, x0:x1]
    acc = cost[:, 0].copy(); back = []
    for x in range(1, x1 - x0):
        pad = np.concatenate([[1e12], acc, [1e12]]); st = np.stack([pad[:-2], pad[1:-1], pad[2:]], 0)
        k = st.argmin(0); back.append(k - 1); acc = st.min(0) + cost[:, x]
    y = int(acc.argmin()); path = [y]
    for k in reversed(back): y = int(np.clip(y + k[y], 0, y1 - y0 - 1)); path.append(y)
    return np.array(path[::-1]) + y0, float(acc.min())


def kmeans(X, k, it=20):
    L = X[:, 0]; q = np.linspace(0, 100, k + 1)
    c = np.array([X[(L >= np.percentile(L, a)) & (L <= np.percentile(L, b))].mean(0) for a, b in zip(q[:-1], q[1:])])
    for _ in range(it):
        lb = np.concatenate([((X[i:i + 20000, None, :] - c[None]) ** 2).sum(2).argmin(1) for i in range(0, len(X), 20000)])
        for j in range(k):
            if (lb == j).any(): c[j] = X[lb == j].mean(0)
    return c, lb


def build(tiles=None, verbose=True):
    S = maps(); S['limbs'] = limbs(S)
    M, bg, rawf = S['M'], S['bg'], S['rawf']
    tiles = [t for t in (tiles or TILES) if os.path.exists(os.path.join(EDITS, f'cherry_crown_{t}_draft.webp'))]
    ref = M & ~S['veil'] & ~S['soft']                                                  # the crown's opaque pixels: his light
    T = {}; info = {}
    for t in tiles:
        x0, y0, x1, y1 = TILES[t]; ds, inf = register(t, S)
        full = np.zeros((IH, IW, 3)); full[y0:y1, x0:x1] = ds; cov = np.zeros((IH, IW), bool); cov[y0:y1, x0:x1] = True
        skyd = cov & S['up'] & (np.linalg.norm(lab(full) - lab(bg), axis=-1) < GAP_DE)
        r = ref & cov & ~skyd
        Lr, Ld = lab(rawf), lab(full); lo_d = lowpass(Ld, r, SIGMA)                    # the painter's light (step 2), in Lab
        T[t] = (lab2rgb(lowpass(Lr, r, SIGMA) + CONTRAST * (Ld - lo_d)), cov); info[t] = inf
        if verbose: print('tile', t, inf)
    # one crown (step 3): who owns each pixel; the seams down the overlaps
    own = np.full((IH, IW), '', object)
    order = [t for t in ('A', 'B', 'C') if t in T]
    for t in order:
        x0, y0, x1, y1 = TILES[t]; own[y0 + 2:y1 - 2, x0 + 2:x1 - 2] = t                # (later tiles over earlier ones, then the seams)
    cuts = {}
    for a, b in (('A', 'B'), ('B', 'C')):
        if a not in T or b not in T: continue
        ax0, ay0, ax1, ay1 = TILES[a]; bx0, by0, bx1, by1 = TILES[b]
        xr = (max(ax0, bx0) + 4, min(ax1, bx1) - 4); yr = (by0 + 4, ay1 - 4)
        path, c = seam(T[a][0], T[b][0], M, xr, yr); cuts[a + b] = (xr, path)
        for i, x in enumerate(range(*xr)): own[yr[0]:path[i], x] = a; own[path[i]:yr[1], x] = b
        info[a + b] = dict(rows=[int(path.min()), int(path.max())], cost_per_px=round(c / (xr[1] - xr[0]) / 3, 1))
        if verbose: print('seam', a + b, info[a + b])
    new = rawf.copy(); done = np.zeros((IH, IW), bool)
    for t in order:
        m = M & (own == t); new[m] = T[t][0][m]; done |= m
    # tree or sky (step 5): the draft's openings onto the sky in the upper crown, off the outline, above the flank
    full_ds = new
    skyb = S['up'] & done & (np.linalg.norm(lab(full_ds) - lab(bg), axis=-1) < GAP_DE)
    maj = ndi.uniform_filter(skyb.astype(float), 3) > 0.5
    ring = S['M'] & ~ndi.binary_erosion(S['tree'][..., 3] > 0, iterations=2)          # (the outline's 2 px: kept)
    gap = skyb & maj & ~ring & (S['night'][..., 3] <= 128)
    lb, n = ndi.label(gap); sz = ndi.sum(gap, lb, range(1, n + 1)); gap = np.isin(lb, 1 + np.nonzero(sz >= 4)[0])
    newgap = gap & S['opaque']; softsky = skyb & S['soft']
    body = done & ~S['veil'] & ~newgap & ~softsky                                       # the blossom: its families (step 4)
    X = lab(new[body]); cen, lb = kmeans(X, FAMILIES)
    fam = np.full((IH, IW), -1); fam[body] = lb
    Lc = cen[:, 0]; darkf = Lc < np.percentile(Lc, 25)
    for _ in range(2):                                                                  # (lone pixels: none of its 8 neighbours in its family)
        pad = np.pad(fam, 1, constant_values=-1)
        nb = np.stack([pad[1 + dy:IH + 1 + dy, 1 + dx:IW + 1 + dx] for dy in (-1, 0, 1) for dx in (-1, 0, 1) if dy or dx], -1)
        same = (nb == fam[..., None]).sum(-1)
        isd = (fam >= 0) & darkf[np.maximum(fam, 0)]; nbd = ((nb >= 0) & darkf[np.maximum(nb, 0)]).sum(-1)
        lone = body & (same == 0) & ~(isd & (nbd >= 1))
        for j, i in zip(*np.nonzero(lone)):
            v = nb[j, i][nb[j, i] >= 0]
            if len(v): fam[j, i] = np.bincount(v).argmax()
    # his limbs stay dark: a limb pixel the draft left light takes the darkest family nearest his own colour
    lm = S['limbs'] & body
    light = lm & (Lc[np.maximum(fam, 0)] > np.percentile(Lc, 35))
    if light.any():
        dk = np.nonzero(Lc <= np.percentile(Lc, 30))[0]
        Xr = lab(rawf[light]); fam[light] = dk[((Xr[:, None, :] - cen[dk][None]) ** 2).sum(2).argmin(1)]
    Xb = lab(new)                                                                       # each family its members' mean (the lone pixels
    for j in range(len(cen)):                                                           # moved and the limbs kept dark aside): the crown
        m = (fam == j) & body & ~light                                                  # as light as the drafts brought to his light
        if m.any(): cen[j] = Xb[m].mean(0)
    pal = np.clip(np.round(lab2rgb(cen)), 0, 255)
    col = rawf.copy(); col[body] = pal[fam[body]]
    # his limbs in his own tones: LIMB_FAMILIES of his limbs' colours, each limb pixel the one nearest his (the crown's
    # families, blossom and limb together, lift his darkest strokes: luma 12-20 went to 23)
    lmb = S['limbs'] & body
    if lmb.any():
        lc, ll = kmeans(lab(rawf[lmb]), LIMB_FAMILIES); col[lmb] = np.clip(np.round(lab2rgb(lc)), 0, 255)[ll]
    # B's front, the lamp: a crown pixel by the street that the draft gave their dark navy takes its inner neighbour's family
    near = body & ndi.binary_dilation(S['street'], iterations=2)
    navy = near & (new[..., 2] > new[..., 0] + 6)
    if navy.any():
        src = body & ~navy; _, (iy, ixx) = ndi.distance_transform_edt(~src, return_indices=True)
        col[navy] = col[iy[navy], ixx[navy]]
    S['new'], S['body'] = new, body                                                   # (for the checks)
    info['crown'] = dict(px=int(M.sum()), redrawn=int(done.sum()), new_gaps=int(newgap.sum()), soft_to_sky=int(softsky.sum()),
                         limb_px=int(S['limbs'].sum()), limbs_relit_dark=int(light.sum()), limb_families=LIMB_FAMILIES, navy_fixed=int(navy.sum()), families=FAMILIES)
    return S, col, done, newgap, softsky, info


def gld_test(c, X, Y):
    """street.js gldCherry()'s test on an opaque fuji_night pixel at scene (X, Y): the cherry's, a glider goes behind it."""
    f = 357 + (X + 0.5 - 776) * 0.58; Yc = Y + 0.5
    r, g, b = c[..., 0] / 255, c[..., 1] / 255, c[..., 2] / 255
    return (X + 0.5 > GLD_BOX[0]) & ((Yc < f - 0.5) | (0.299 * r + 0.587 * g + 0.114 * b > 0.42) | ((Yc > f + 2.5) & (r > b + 0.047) & (r > g + 0.086)))


def gld_px(S, m):
    """The pixels of m that the glider's test reads (fuji_night's opaque pixels in its box)."""
    x0, y0, x1, y1 = GLD_BOX; box = np.zeros((IH, IW), bool); box[y0:y1, x0:x1] = True
    return m & box & (S['night'][..., 3] >= 128)


def nearest(S, m, X, pal, Xp):
    """For the pixels m, the palette colour nearest X (Lab), the glider's verdict on fuji_night's pixels kept as before;
    None where no colour keeps it."""
    ys, xs = np.nonzero(m); d = ((X[:, None, :] - Xp[None]) ** 2).sum(2)
    g = gld_px(S, m)[ys, xs]
    if g.any():
        want = gld_test(S['night'][ys[g], xs[g], :3], xs[g], ys[g])
        ok = gld_test(pal[None].astype(float), xs[g][:, None], ys[g][:, None]) == want[:, None]
        dd = d[g]; dd[~ok] = np.inf; d[g] = dd
    return pal[d.argmin(1)], np.isfinite(d.min(1))


def glider(S, col, done, newgap, softsky):
    """Step 7: the gliders go behind the cherry's lower half where street.js reads fuji_night's pixel as the cherry's (a
    colour test: above the flank, or bright, or pink); a redrawn pixel keeps the painter's verdict, by the nearest family that
    does (else his pixel, pinned)."""
    lo = gld_px(S, done & S['lo'] & ~S['veil'] & ~newgap & ~softsky)
    ys, xs = np.nonzero(lo)
    bad = np.zeros((IH, IW), bool)
    bad[ys, xs] = gld_test(col[ys, xs], xs, ys) != gld_test(S['night'][ys, xs, :3], xs, ys)
    pal = np.unique(col[done & ~S['veil'] & ~newgap & ~softsky], axis=0); Xp = lab(pal)
    col = col.copy(); pin = np.zeros((IH, IW), bool)
    if bad.any():
        c, ok = nearest(S, bad, lab(col[bad]), pal, Xp); col[bad] = c
        ys, xs = np.nonzero(bad); pin[ys[~ok], xs[~ok]] = True
    return col, pin, dict(refamilied=int(bad.sum()), pinned=int(pin.sum()))


def lab2rgb(b):
    fy = (b[..., 0] + 16) / 116; fx = fy + b[..., 1] / 500; fz = fy - b[..., 2] / 200
    f = np.stack([fx, fy, fz], -1); xyz = np.where(f > 6 / 29, f ** 3, 3 * (6 / 29) ** 2 * (f - 4 / 29)) * np.array([0.95047, 1.0, 1.08883])
    l = xyz @ np.linalg.inv(np.array([[0.4124564, 0.3575761, 0.1804375], [0.2126729, 0.7151522, 0.0721750], [0.0193339, 0.1191920, 0.9503041]])).T
    l = np.clip(l, 0, 1); return np.where(l <= 0.0031308, 12.92 * l, 1.055 * l ** (1 / 2.4) - 0.055) * 255


def write(S, col, done, newgap, softsky, out, pin=None):
    """The three layers, every byte outside the redrawn crown (and at the pinned pixels, step 7) as before (step 6)."""
    tree, night, front = S['tree'].copy(), S['night'].copy(), S['front'].copy()
    pin = np.zeros((IH, IW), bool) if pin is None else pin
    sky = S['sky']; body = done & ~S['veil'] & ~newgap & ~softsky & ~pin
    up = body & S['up']; lo = body & S['lo']
    tree[up, :3] = col[up]
    tree[newgap, :3] = sky[newgap]; tree[newgap, 3] = round(VEIL * 255)
    tree[softsky, :3] = sky[softsky]
    night[lo, :3] = col[lo]
    fm = S['F'] & done & ~pin; front[fm, :3] = col[fm]
    front[S['infront'] & (front[..., 3] > 0)] = 0                                        # (never over B or the lamp)
    # the crown hidden 3 px under the street (the rustle can pull it out by a pixel or two): its nearest redrawn pixel's colour
    hid = S['hidden'] & ~S['F'] & ndi.binary_dilation(done, iterations=3) & ~done & ~pin
    _, (iy, ix) = ndi.distance_transform_edt(~body, return_indices=True)
    hu = hid & (S['tree'][..., 3] == 255); hl = hid & (S['tree'][..., 3] == 0) & (S['night'][..., 3] == 255)
    ys, xs = np.nonzero(hl); fill = col[iy[hl], ix[hl]]
    g = gld_px(S, hl)[ys, xs]; keep = np.zeros(len(ys), bool)
    keep[g] = gld_test(fill[g], xs[g], ys[g]) != gld_test(S['night'][ys[g], xs[g], :3], xs[g], ys[g])
    hl[ys[keep], xs[keep]] = False; fill = fill[~keep]                                    # (the glider's verdict: his pixel)
    tree[hu, :3] = col[iy[hu], ix[hu]]; night[hl, :3] = fill
    os.makedirs(out, exist_ok=True)
    for n, a in (('tree', tree), ('night', night), ('front', front)):
        save(a[PL[1]:PL[1] + 640, PL[0]:PL[0] + 640], os.path.join(out, f'fuji_{n}.webp'))
    return dict(hidden_filled=int((hu | hl).sum()))


def aux_stable(S, col, done, newgap, softsky, pin):
    """Step 7: tools/fuji_aux.py run on the new layers gives the committed fuji_aux.webp over the far layers' box. Where it
    would not (its rock test: a crown pixel within 16 a channel of the rock's colour round it, joined to the rock, goes to the
    rock; the hidden fill's dark twigs by the foot), the pixel first takes the family nearest the painter's own colour there,
    then, if that is not enough, his pixel as it was (pinned). Repeated until fuji_aux gives the same R, G and B."""
    import contextlib, io, shutil, tempfile
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import fuji_aux
    ref = np.asarray(Image.open(os.path.join(ROOT, 'assets', 'fuji_aux.webp')).convert('RGBA'))
    h, w = ref.shape[:2]; cmp = np.zeros((IH, IW), bool); cmp[PL[1]:PL[1] + h, PL[0]:AUXX + w] = True
    pal = np.unique(col[done & ~S['veil'] & ~newgap & ~softsky], axis=0); Xp = lab(pal)
    tmp = tempfile.mkdtemp(); os.makedirs(os.path.join(tmp, 'assets'))
    for n in ('layer_city_off', 'night_far'):
        shutil.copy(os.path.join(ROOT, 'assets', n + '.webp'), os.path.join(tmp, 'assets'))
    col = col.copy(); tried = np.zeros((IH, IW), bool); pin = pin.copy(); root = fuji_aux.ROOT
    try:
        # the rock's pockets in the canopy (fuji_aux on the before layers: the mountain's foot seen through the crown, painted
        # as the rock) are not the crown: they stay as he painted them, holes in it as before
        for n in ('tree', 'night', 'front'):
            shutil.copy(os.path.join(EDITS, f'cherry_crown_before_{n}.webp'), os.path.join(tmp, 'assets', f'fuji_{n}.webp'))
        fuji_aux.ROOT = tmp
        with contextlib.redirect_stdout(io.StringIO()): fuji_aux.main()
        sc = lambda m: np.pad(m, ((PL[1], IH - PL[1] - 640), (PL[0], IW - PL[0] - 640)))
        pk = sc(fuji_aux.MASKS['pockets']); rock0 = sc(fuji_aux.MASKS['rock'])
        pin |= pk & (done | S['R'])
        for it in range(1, 41):
            write(S, col, done, newgap, softsky, os.path.join(tmp, 'assets'), pin)
            fuji_aux.ROOT = tmp
            with contextlib.redirect_stdout(io.StringIO()): fuji_aux.main()
            got = np.asarray(Image.open(os.path.join(tmp, 'assets', 'fuji_aux.webp')).convert('RGBA'))
            d = np.zeros((IH, IW), bool); d[PL[1]:PL[1] + h, AUXX:AUXX + w] = (got[..., :3] != ref[..., :3]).any(-1)
            d &= cmp
            if not d.any(): break
            # the differing pixels, the pixels its rock now holds or lets go (the rock's colour round a pixel is read from
            # them: a nudge of it moves a pixel 15 px away across the test's line), and the crown's pixels round them (the
            # rock is told by its 3 x 3 grain): wider when all of them are already as the painter left them
            rd = (sc(fuji_aux.MASKS['rock']) != rock0) & cmp
            for rad in range(1, 24):
                near = ndi.binary_dilation(d | rd, iterations=rad) & (done | S['R'])
                if (near & ~pin).any(): break
            first = near & done & ~tried & ~pin
            if first.any():
                c, ok = nearest(S, first, lab(S['rawf'][first]), pal, Xp); col[first] = c
                ys, xs = np.nonzero(first); pin[ys[~ok], xs[~ok]] = True; tried |= first
            pin |= near & ~first
        left = int(d.sum()); rad = locals().get('rad', 0)
    finally:
        fuji_aux.ROOT = root; shutil.rmtree(tmp, ignore_errors=True)
    return col, pin, dict(iterations=it, widest=rad, pockets_kept=int((pk & done).sum()), recoloured=int((tried & ~pin).sum()), pinned=int((pin & done).sum()),
                          pinned_hidden=int((pin & ~done).sum()), aux_px_differing=left)


def main():
    a = sys.argv[1:]
    S, col, done, newgap, softsky, info = build()
    out = a[1] if a and a[0] == '--preview' else os.path.join(ROOT, 'assets')
    col, pin, info['glider'] = glider(S, col, done, newgap, softsky)
    pin |= S['lights'] & done & ~newgap & ~softsky; info['glider']['his_lights_kept'] = int((S['lights'] & done).sum())
    col, pin, info['aux'] = aux_stable(S, col, done, newgap, softsky, pin)
    info['written'] = write(S, col, done, newgap, softsky, out, pin)
    print(json.dumps(info['crown']), json.dumps(info['glider']), json.dumps(info['aux']), json.dumps(info['written']))


if __name__ == '__main__':
    main()
