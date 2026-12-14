#!/usr/bin/env python3
"""The oden's tree (tools/tree_a.py's tree A, in the alley between the drinks corner and the oden), its foliage redrawn
from one generated draft of the whole tree: its own leaf masses lit by the sky on their tops, deep shade between them,
all the way down to the canopy, where its lower third was a darker copy of its crown (tree_a.py's DEEP) with two pale
sticks, over the soda corner's dark leaves.

    python3 tools/oden_tree.py                  rewrites the tree's pixels in assets/layer_city_off.webp and
                                                street_unlit.webp from their before crops and the draft in tools/src/edits
                                                (no call), every other pixel as it is in the layer now
    python3 tools/oden_tree.py --preview DIR    writes the two layers to DIR instead
    python3 tools/oden_tree.py --befores        (once, on the layers of 39bddf7) the before crops and the tree's mask
    python3 tools/oden_tree.py --register       (once) the draft's scale and shift on its input, printed for REG

The tree (oden_tree_mask.webp, BOX's crop, 255 the tree): the street layer's own opaque pixels of the street's plane
(night_far 0) joined to the crown, right of Kirua's downpipe (x 331); not the drinks canopy's tiles (under their top row),
the red lantern, the oden's eave, walls and noren (tools/redraw_zones.py's zone oden: x >= 420 from y 507, x >= 398 from
y 537), its blue roof (its slate, bluer than the leaves), its sign (x >= 475), nor the alley's old dark leaves round the
lantern under y 556 (KEEP_Y). Its outline against the sky, Fuji's flank and FJCL's banks (alpha, night_far) is the
layer's own and stays: no alpha changes.

The drafts, each of the whole tree in its 14 h context (oden_tree_<D>_in.webp: the street at 14 h, reduced motion, SEED
1212, no snow, scene x 248-548, y 375-575, brought to 1536 x 1024 by nearest neighbour, x 5.12), sent with its prompt
(oden_tree_<D>_prompt.txt) through the images endpoint at 3:2; the answers oden_tree_<D>_draft.webp, same framing, laid
at the identity (--register). W first: the crown's own round clusters all the way down, but as an even speckle of like
bumps, its lower third as lit as its top (kept: DRAFT = 'W', FALL k 0.3 rebuild it). V, laid (DRAFT): six to nine
masses of different sizes lit on their tops, the dark trunk and its boughs between the lower ones, the side by the house
and the lower third in the houses' shade.

Bringing it down (as tools/left_tree.py):
1. The draft laid on its input by the scale and shift found by --register (REG: input px = k draft px + shift; by the edges
   outside the tree), each scene pixel the mean of the SS x SS draft samples it covers.
2. The outline kept: inside it, a pixel the draft painted as what is round the tree (the sky, the roof, the eave: nearer
   the draft's own colours outside the tree than its foliage's, and not dark) is no new hole: it stays foliage, the leaf
   family whose lightness ranks among the new tree's as the old pixel's ranked among the old tree's.
3. One hand: FAMILIES tone families for the whole tree (k-means in Lab), each pixel the family most of its samples are
   nearest to (VOTE); single specks kept (LONE 0: the painter's blossoms are dotted).
4. The painter's palette (R2), from the old crown above REF_Y (tree_a's drawing, above its copy): the leaves' lightness
   LEAF_K of the way to the old crown's leaves (by rank), their chroma with it; the blossoms (the families redder than
   BLOSSOM_A) in the old crown's pinks: the brightest as his brightest, each one's hue and chroma his at its lightness.
   (FALL: the lower third darkened by snapping each pixel to the family of its kind nearest its shaded lightness; 0 for V,
   whose lower third is shaded in the draft.)
5. The layers. layer_city_off: the new colours. street_unlit (the power cut): the new colours times the old tree's own
   change there, by place (smoothed over SIGMA px). street_sun and night_far unchanged (0 on the tree, as tree_a.py set
   them: the hours grade it as before); alpha unchanged in both.
Needs Pillow, numpy and scipy.
"""
import json, os, sys
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EDITS = os.path.join(ROOT, 'tools', 'src', 'edits')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cherry_crown import lab, lab2rgb, kmeans            # (the cherry's: Lab, its inverse, k-means)

IW, IH = 1456, 816
BOX = (326, 380, 492, 575)                 # the tree and what is round it (x0, y0, x1, y1)
TILES = {'W': (248, 375, 548, 575), 'V': (248, 375, 548, 575)}   # each draft's crop of the street (scene px)
ANS = 1536                                 # the input's width (px)
REG = {'W': (1.0, 0, 0), 'V': (1.0, 0, 0)}   # input px = k draft px + (dx, dy): --register
DRAFT = 'V'                                # the draft laid
SS = 8                                     # samples a scene pixel, each way
FAMILIES = 18
VOTE = True                                # each pixel the family most of its samples are nearest to (crisp leaf edges)
BG_LSTAR = 14.0                            # a pixel of the draft's background inside the outline: only a light one matters
LONE = 0                                   # passes giving a lone pixel its neighbours' family (0: the painter's single
                                           # specks kept, his blossoms are dotted)
SIGMA = 6.0                                # the power cut's change, smoothed
REF_Y = 465                                # the old crown above this: the painter's handling (its copy is under it)
BLOSSOM_A = 19.0                           # a family redder than this (a*): blossom
BLOSSOM_OLD = True                         # the blossoms in the old crown's pinks (else as drafted)
LEAF_K = 0.8                               # the leaves' lightness, this share of the way to the old crown's
FALL = (470, 548, 0.0)                     # the lower third in the houses' shade: from y, to y, how much darker at the foot
KEEP_Y = 556                               # the alley's old dark leaves round the lantern, below this, kept
LAYERS = (('city', 'layer_city_off.webp', 'RGBA'), ('unlit', 'street_unlit.webp', 'RGBA'))


def load(p, mode='RGBA'):
    return np.asarray(Image.open(p).convert(mode)).astype(np.float64)


def save(a, p, mode):
    Image.fromarray(np.clip(np.round(a), 0, 255).astype(np.uint8), mode).save(p, 'WEBP', lossless=True, quality=100, method=6, exact=True)


def luma(c):
    return c @ np.array([0.299, 0.587, 0.114])


def canopy_top(x):
    """The drinks canopy's top row (its tile ends' tops), at column x."""
    return 550 + 0.216 * (x - 332)


def befores():
    """The layers' crops in BOX as they are, and the tree's mask (see the docstring)."""
    x0, y0, x1, y1 = BOX
    for k, f, mode in LAYERS:
        save(load(os.path.join(ROOT, 'assets', f), mode)[y0:y1, x0:x1], os.path.join(EDITS, f'oden_tree_before_{k}.webp'), mode)
    city = load(os.path.join(ROOT, 'assets', 'layer_city_off.webp'))
    nf = load(os.path.join(ROOT, 'assets', 'night_far.webp'), 'RGB')[..., 0]
    yy, xx = np.mgrid[0:IH, 0:IW]
    r, g, b, a = (city[..., i] for i in range(4)); L = luma(city[..., :3])
    box = (xx >= 331) & (xx < 480) & (yy >= 380) & (yy < KEEP_Y)
    lantern = (r > 110) & (r > g + 50) & (abs(xx - 409) < 16) & (abs(yy - 552) < 22)
    lantern = ndi.binary_fill_holes(ndi.binary_closing(ndi.binary_dilation(lantern), iterations=2))
    oden = ((xx >= 420) & (yy >= 507)) | ((xx >= 398) & (yy >= 537))
    roof = (xx >= 440) & (yy >= 480) & (b - r >= 18) & (L >= 16)
    roof = ndi.binary_closing(roof) & (xx >= 440) & (yy >= 480)
    m = (a == 255) & (nf == 0) & box & ~(yy >= canopy_top(xx)) & ~lantern & ~oden & ~roof & ~(xx >= 475)
    lb, n = ndi.label(m, np.ones((3, 3)))
    m = lb == 1 + np.argmax(ndi.sum(m, lb, range(1, n + 1)))
    save(m[y0:y1, x0:x1] * 255.0, os.path.join(EDITS, 'oden_tree_mask.webp'), 'L')
    print('tree px', int(m.sum()))


def tree_mask():
    return load(os.path.join(EDITS, 'oden_tree_mask.webp'), 'L') > 127


def samples(t, k, dx, dy, cover=False):
    """The draft sampled SS x SS times in each of BOX's pixels: one BOX-sized picture per sample position (and, with cover,
    whether it falls inside the draft)."""
    x0, y0, x1, y1 = TILES[t]; S = ANS / (x1 - x0)
    dr = load(os.path.join(EDITS, f'oden_tree_{t}_draft.webp'), 'RGB'); h, w = dr.shape[:2]
    bx0, by0, bx1, by1 = BOX
    Y, X = np.mgrid[by0:by1, bx0:bx1].astype(np.float64)
    for a in (np.arange(SS) + 0.5) / SS:
        for b in (np.arange(SS) + 0.5) / SS:
            u = ((X + a - x0) * S - dx) / k; v = ((Y + b - y0) * S - dy) / k
            s = dr[np.clip(v.astype(int), 0, h - 1), np.clip(u.astype(int), 0, w - 1)]
            yield (s, (u >= 0) & (u < w) & (v >= 0) & (v < h)) if cover else s


def scene_of(t, k, dx, dy):
    """The draft in BOX's pixels (each the mean of its SS x SS samples) and where it covers them whole."""
    acc = 0; ok = True
    for s, c in samples(t, k, dx, dy, cover=True):
        acc = acc + s; ok = ok & c
    return acc / SS ** 2, ok


def register(t, k0=None, reach=0.03, step=0.002):
    """The draft on its input: the scale k and the shift (dx, dy) (input px = k draft px + shift) whose edges best match the
    input's outside the tree (around REG's, or a wide search with no guess)."""
    x0, y0, x1, y1 = TILES[t]
    inp = load(os.path.join(EDITS, f'oden_tree_{t}_in.webp'), 'RGB'); H, W = inp.shape[:2]
    dr = Image.open(os.path.join(EDITS, f'oden_tree_{t}_draft.webp')).convert('RGB')
    m = np.zeros((IH, IW), bool); bx0, by0, bx1, by1 = BOX
    m[by0:by1, bx0:bx1] = tree_mask()
    M = np.asarray(Image.fromarray(ndi.binary_dilation(m[y0:y1, x0:x1], iterations=3).astype(np.uint8) * 255).resize((W, H), Image.NEAREST)) > 0
    def edges(a, keep):
        g = ndi.gaussian_filter(luma(a), 2.0); e = np.hypot(ndi.sobel(g, 0), ndi.sobel(g, 1)); e[~keep] = 0
        return (e - e[keep].mean()) / e[keep].std() * keep
    E0 = edges(inp, ~M); best = None; R = 120
    ks = np.arange(0.94, 1.08, 0.005) if k0 is None else np.arange(k0 - reach, k0 + reach + 1e-9, step)
    for k in ks:
        w, h = int(round(dr.width * k)), int(round(dr.height * k))
        a = np.zeros((max(H, h) + 2 * R, max(W, w) + 2 * R, 3)); a[:h, :w] = np.asarray(dr.resize((w, h), Image.BILINEAR))
        keep = np.zeros(a.shape[:2], bool); keep[:h, :w] = True
        E = edges(a, keep); P = np.zeros_like(E); P[:H, :W] = E0
        F = np.fft.irfft2(np.fft.rfft2(P) * np.conj(np.fft.rfft2(E)), s=E.shape)
        sub = np.roll(np.roll(F, R, 0), R, 1)[:2 * R + 1, :2 * R + 1]
        iy, ix = np.unravel_index(np.argmax(sub), sub.shape); v = sub[iy, ix] / (H * W)
        if best is None or v > best[0]: best = (float(v), round(float(k), 3), int(ix - R), int(iy - R))
    return best


def build(t=None, verbose=True):
    """The new tree in BOX: its mask, the pixels redrawn, their colours, their families and the palette (steps 1-4)."""
    t = t or DRAFT
    bx0, by0, bx1, by1 = BOX; h, w = by1 - by0, bx1 - bx0
    city = load(os.path.join(EDITS, 'oden_tree_before_city.webp')); old = city[..., :3]
    T = tree_mask(); yy = np.mgrid[by0:by1, bx0:bx1][0]
    d, c = scene_of(t, *REG[t])                                   # (step 1)
    done = T & c
    # the outline kept (step 2): the draft's background inside it
    rng = np.random.default_rng(16)
    from scipy.spatial import cKDTree
    Ld = lab(d); fg_s = ndi.binary_erosion(T, iterations=5) & c; bg_s = ~ndi.binary_dilation(T, iterations=4) & c
    pick = lambda m: Ld[m][rng.choice(int(m.sum()), min(5000, int(m.sum())), replace=False)]
    tf, tb = cKDTree(pick(fg_s)), cKDTree(pick(bg_s))
    q = Ld[done]; df, _ = tf.query(q); db, _ = tb.query(q)
    hit = (db < 0.7 * df) & (q[:, 0] > BG_LSTAR)
    bg = np.zeros((h, w), bool); ys, xs = np.nonzero(done); bg[ys[hit], xs[hit]] = True
    # one hand (step 3): the families from the pixels' means, each pixel the family most of its samples are nearest to
    body = done & ~bg
    cen, lb_ = kmeans(Ld[body], FAMILIES)
    fam = np.full((h, w), -1); fam[body] = lb_
    if VOTE:
        votes = np.zeros((h, w, FAMILIES), np.int16); ii, jj = np.mgrid[0:h, 0:w]
        for s in samples(t, *REG[t]):
            f = (lab(s)[body][:, None] - cen[None]) ** 2
            np.add.at(votes, (ii[body], jj[body], f.sum(2).argmin(1)), 1)
        fam[body] = votes[body].argmax(1)
    # the painter's palette (step 4): the blossoms as drafted, the leaves' lightness LEAF_K of the way to the old crown's
    # (by rank: the new crown top's leaves onto the old crown top's), their chroma with it
    pink = lambda p: (p[..., 0] > p[..., 2] + 12) & (p[..., 0] > p[..., 1] + 20) & (p[..., 0] > 60)
    blossom = cen[:, 1] > BLOSSOM_A
    ref = T & (yy < REF_Y) & body; Lo = lab(old[T & (yy < REF_Y)]); po = pink(old[T & (yy < REF_Y)])
    leafn = ref & ~blossom[np.maximum(fam, 0)]
    qs = np.linspace(0, 100, 101); qn = np.percentile(cen[fam[leafn], 0], qs); qo = np.percentile(Lo[~po, 0], qs)
    qn, iu = np.unique(qn, return_index=True)
    Lleaf = np.interp(cen[:, 0], qn, qo[iu])
    newL = np.where(blossom, cen[:, 0], cen[:, 0] + LEAF_K * (Lleaf - cen[:, 0]))
    pc = cen.copy(); pc[:, 0] = newL
    pc[:, 1:] *= np.where(blossom, 1.0, np.clip(newL / np.maximum(cen[:, 0], 1e-3), 0, 1) ** 0.5)[:, None]
    if BLOSSOM_OLD:                                               # the blossoms in the old crown's pinks: its brightest as his
        Lp = Lo[po]; top = np.percentile(Lp[:, 0], 99)            # brightest, each one's hue and chroma the old pinks' at its
        bl = np.nonzero(blossom)[0]; s = min(1.0, top / pc[bl, 0].max()); pc[bl, 0] *= s          # lightness
        bins = np.linspace(Lp[:, 0].min(), Lp[:, 0].max(), 12); idx = np.digitize(Lp[:, 0], bins)
        cs = np.array([Lp[idx == k, 0].mean() for k in range(1, 13) if (idx == k).sum() >= 6])
        ab = np.array([Lp[idx == k, 1:].mean(0) for k in range(1, 13) if (idx == k).sum() >= 6])
        for i in bl: pc[i, 1:] = [np.interp(pc[i, 0], cs, ab[:, j]) for j in range(2)]
        newL = pc[:, 0]
    # the lower third in the houses' shade: each pixel the family of its kind (blossom, leaf) nearest its lightness times
    # the shade there (few tones kept, no gradient)
    y0f, y1f, k = FALL
    if k > 0:
        Lt = newL[np.maximum(fam, 0)] * (1 - k * np.clip((yy - y0f) / (y1f - y0f), 0, 1))
        for grp in (np.nonzero(blossom)[0], np.nonzero(~blossom)[0]):
            m = body & np.isin(fam, grp)
            fam[m] = grp[np.abs(Lt[m][:, None] - newL[grp][None]).argmin(1)]
    # (the outline's own leaves, where the draft left what is round the tree: the old pixel's rank in the old tree's
    # lightness, taken to the same rank in the new one, the leaf family nearest that lightness)
    leaves = np.nonzero(~blossom)[0]
    Lold = lab(old[T])[:, 0]; Lnew = newL[fam[body]]
    Lt2 = np.interp(lab(old[bg])[:, 0], np.percentile(Lold, qs), np.percentile(Lnew, qs))
    fam[bg] = leaves[np.abs(Lt2[:, None] - newL[leaves][None]).argmin(1)]
    # (what the draft does not cover: its nearest neighbour's family)
    edge = T & ~done; _, (iy, ix) = ndi.distance_transform_edt(~done, return_indices=True)
    fam[edge] = fam[iy[edge], ix[edge]]; done = done | edge
    for _ in range(LONE):                                         # (a lone pixel: its neighbours' family)
        pad = np.pad(fam, 1, constant_values=-1)
        nb = np.stack([pad[1 + dy:h + 1 + dy, 1 + dx:w + 1 + dx] for dy in (-1, 0, 1) for dx in (-1, 0, 1) if dy or dx], -1)
        lone = done & ((nb == fam[..., None]).sum(-1) == 0)
        for j, i in zip(*np.nonzero(lone)):
            v = nb[j, i][nb[j, i] >= 0]
            if len(v): fam[j, i] = np.bincount(v).argmax()
    pal = np.clip(np.round(lab2rgb(pc)), 0, 255)
    col = old.copy(); col[done] = pal[fam[done]]
    info = dict(draft=t, tree=int(T.sum()), redrawn=int(done.sum()), from_neighbours=int(edge.sum()), outline_kept=int(bg.sum()),
                families=FAMILIES, blossoms=int(blossom.sum()), palette=[pal[i].astype(int).tolist() for i in np.argsort(newL)])
    if verbose: print(json.dumps(info))
    return T, done, col, fam, pal


def layers(T, done, col):
    """The two layers' crops in BOX (step 5)."""
    city = load(os.path.join(EDITS, 'oden_tree_before_city.webp'))
    unlit = load(os.path.join(EDITS, 'oden_tree_before_unlit.webp'))
    wt = ndi.gaussian_filter(T.astype(float), SIGMA)
    ratio = np.stack([ndi.gaussian_filter(np.where(T, (unlit[..., c] + 1) / (city[..., c] + 1), 0), SIGMA) for c in range(3)], -1)
    ratio = np.where(wt[..., None] > 0.02, np.clip(ratio / np.maximum(wt, 1e-6)[..., None], 0.3, 1.0), 1.0)
    c2, u2 = city.copy(), unlit.copy()
    c2[done, :3] = col[done]
    u2[done, :3] = col[done] * ratio[done]
    return c2, u2


def write(done, c2, u2, out):
    """The tree's pixels only into each layer as it is now (what is round the tree kept); alpha untouched."""
    bx0, by0, bx1, by1 = BOX
    os.makedirs(out, exist_ok=True)
    for (k, f, mode), a in zip(LAYERS, (c2, u2)):
        full = load(os.path.join(ROOT, 'assets', f), mode)
        full[by0:by1, bx0:bx1][done] = a[done]
        save(full, os.path.join(out, f), mode)


def main():
    a = sys.argv[1:]
    if a and a[0] == '--befores': return befores()
    if a and a[0] == '--register':
        for t in TILES:
            print(t, register(t, None if len(a) < 2 else REG[t][0]))
        return
    T, done, col, fam, pal = build()
    out = a[1] if a and a[0] == '--preview' else os.path.join(ROOT, 'assets')
    write(done, *layers(T, done, col), out)


if __name__ == '__main__':
    main()
