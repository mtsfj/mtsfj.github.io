#!/usr/bin/env python3
"""The big tree on the left (tools/tree_bc.py's), its foliage redrawn from generated drafts: leaf masses that catch the dusk
sky on their tops, deep shade between them, where it was a near-black mass with its lower half a copy of its upper half.

    python3 tools/left_tree.py                  rewrites the tree's pixels in assets/layer_city_off.webp, street_unlit.webp and
                                                street_sun.webp from their before crops and the drafts in tools/src/edits (no
                                                call), every other pixel as it is in the layer now (a wall redrawn behind
                                                the tree since is kept); writes tools/src/left_tree_mask.png (1456 x 816,
                                                255: a pixel of the tree, in front of the house and its wall; 0 elsewhere)
    python3 tools/left_tree.py --preview DIR    writes the three layers and the mask to DIR instead
    python3 tools/left_tree.py --befores        (once, on main's layers) the before crops and the tree's mask
    python3 tools/left_tree.py --register       (once) each draft's scale and shift on its input, printed for REG

The tree: the crown tools/tree_bc.py drew (its drawing, tools/src/tree_bc.jpg, at its place, and its copy in shade under
it), the shaded fill it left in the old crown's outline (its dark cool pixels joined to the crown), minus the lit wall that
shows through, the pixels later tools painted over it and those a comp covers (the dojo's window, Kirua's bay window):
left_tree_mask.webp; and its enclosed gaps of at most SPECK px that no comp covers (lone specks of the lit wall, which in
the new deep shade read as nothing). Its outline, its other gaps and everything round it stay as they are. Put back since (16/12,
left_tree_back.webp, in the mask too): the painter's own leaves at the crown's edge that the mask had left out, where its
fill stopped at x 224 (the crown cut straight against Kirua's wall, y 409-433: his leaves as in the layer at 92e7d6b) and
where an earlier fill of the wall had covered them (x 190-206, y 308-344: as at 7c6a0a7, in the before crop): their own
ragged shapes, in the new tones (build()).

The draft: one, of the whole tree (left_tree_W_in.webp: the street at 14 h with the old tree, scene x 0-300, y 22-472, no
title, brought to the answer's 1024 x 1536 by nearest neighbour, x 3.41), sent with its prompt (left_tree_W_prompt.txt) and
the painter's oden tree further down the street (left_tree_ref.webp) for his pixel handling, through the images endpoint at
2:3. The answer: left_tree_W_draft.webp, same framing. (Two tiles asked first, left_tree_A_* and left_tree_B_*, kept: the
crown, then its lower half in context, its top quarter already redrawn; they gave a lower half of even leaves with no masses.
The whole tree asked at once reads as one. TILES = {'A': (0, 20, 240, 380), 'B': (0, 240, 240, 480)} and REG = {'A': (1.126,
-75, 29), 'B': (1.028, 1, 1)} rebuild that version.)

Bringing it down:
1. The draft laid on its input by the scale and shift found by --register (REG: input px = k draft px + shift; by the edges
   outside the tree), each scene pixel the mean of the 8 x 8 draft samples it covers. (With two tiles, build() joins them
   along a least-difference path through their overlap, the lower one's colours carried onto the upper's, fading over FADE
   rows.)
2. The outline kept: inside it, a pixel the draft painted as the wall, a window or the eave (nearer the draft's own
   background colours than its foliage's, and not dark) is no new hole: it stays foliage, the family whose lightness
   ranks among the new tree's as the old pixel's ranked among the old tree's (the old leaves' texture, in the new tones).
3. One hand: FAMILIES tone families for the whole tree (k-means in Lab), each pixel the family most of its samples are
   nearest to (VOTE); a lone pixel takes its neighbours' family.
4. The layers. layer_city_off: the new colours. street_unlit (the power cut): the new colours times the old tree's own
   change there, by place (smoothed over SIGMA px). street_sun (the dusk's warm key light, taken off at night by the hours'
   shader): each family's share of light over the deep shade (SUN_K), so its lit tops go with the dusk as the lit wall
   does. night_far unchanged (0: the street's plane).
Needs Pillow, numpy and scipy.
"""
import json, os, sys
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EDITS = os.path.join(ROOT, 'tools', 'src', 'edits')
MASK_PNG = os.path.join(ROOT, 'tools', 'src', 'left_tree_mask.png')   # the tree's pixels, for the tools that paint behind it
BACK = os.path.join(EDITS, 'left_tree_back.webp')   # 255: the painter's own leaves at the crown's edge, put back (build())
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cherry_crown import lab, lab2rgb, kmeans, seam            # (the cherry's: Lab, its inverse, k-means, the seam's path)

IW, IH = 1456, 816
BOX = (0, 0, 260, 500)                     # the tree and what is round it (x0, y0, x1, y1)
TILES = {'W': (0, 22, 300, 472)}         # each draft's crop of the street (scene px)
ANS = 1024                                 # the input's width (px)
REG = {'W': (1.0, 0, 0)}                   # input px = k draft px + (dx, dy): --register
SS = 8                                     # samples a scene pixel, each way
FADE = 40                                  # rows over which B's colour offset to A fades out under the overlap
FAMILIES = 20
VOTE = True                                # each pixel the family most of its samples are nearest to (crisp leaf edges)
BG_LSTAR = 14.0                            # a pixel of the draft's background inside the outline: only a light one matters
SIGMA = 6.0                                # the power cut's change, smoothed
SUN_K = 1.0                                # street_sun: a family's light over the deep shade, times this
LAYERS = (('city', 'layer_city_off.webp', 'RGBA'), ('unlit', 'street_unlit.webp', 'RGBA'), ('sun', 'street_sun.webp', 'RGB'))
COMPS = ('win_dojo', 'win_z7_up')          # comps over the tree's box: their pixels are not the tree's
SPECK = 3                                  # an enclosed gap of at most this many px (the wall as a lone speck): the tree's


def load(p, mode='RGBA'):
    return np.asarray(Image.open(p).convert(mode)).astype(np.float64)


def save(a, p, mode):
    Image.fromarray(np.clip(np.round(a), 0, 255).astype(np.uint8), mode).save(p, 'WEBP', lossless=True, quality=100, method=6, exact=True)


def luma(c):
    return c @ np.array([0.299, 0.587, 0.114])


def befores():
    """The layers' crops in BOX as they are, and the tree's mask (see the docstring)."""
    import tree_bc as T
    x0, y0, x1, y1 = BOX
    for k, f, mode in LAYERS:
        save(load(os.path.join(ROOT, 'assets', f), mode)[y0:y1, x0:x1], os.path.join(EDITS, f'left_tree_before_{k}.webp'), mode)
    city = load(os.path.join(ROOT, 'assets', 'layer_city_off.webp'))
    yy, xx = np.mgrid[0:IH, 0:IW]
    src, fg = T.drawing(); sc, cx, cy = T.CROWN
    rgb, al = T.part(src, fg, slice(0, T.CROWN_ROWS), sc)
    cm = np.zeros((IH, IW), bool); T.put(cm, np.zeros((IH, IW, 3)), rgb, al, cx, cy)
    dm = np.zeros((IH, IW), bool); T.put(dm, np.zeros((IH, IW, 3)), rgb, al, cx + T.DEEP[0], cy + T.DEEP[1])
    keep = (yy >= 476) & (yy < 560) & (xx < 240); cm &= (xx < T.X_MAX) & ~keep
    low = np.where(cm.any(0), IH - 1 - np.argmax(cm[::-1], 0), 0)
    dm &= (xx < T.X_MAX) & ~keep & ~cm & (yy <= np.maximum(low[None, :], 0))
    r, g, b, a = (city[..., i] for i in range(4)); L = luma(city[..., :3])
    cool = (b >= r - 1) & (g >= r - 3) & (L < 48) & (a > 200)
    lb, n = ndi.label(cool & (xx < 250) & (yy >= 10) & (yy < 485), np.ones((3, 3)))
    crown = lb == 1 + np.argmax(ndi.sum(lb > 0, lb, range(1, n + 1)))
    fill = crown & ~cm & ~dm & (yy >= 50) & ~((xx >= 128) & (xx <= 142) & (yy < 160)) & ~(xx >= 224) & (yy < 470)
    m = (cm | dm | fill) & ~((r > b + 12) & (L > 25))                   # (not the lit wall that shows through)
    m &= ~comp_cover()
    save(m[y0:y1, x0:x1] * 255.0, os.path.join(EDITS, 'left_tree_mask.webp'), 'L')
    print('tree px', int(m.sum()), '| its crown', int(cm.sum()), '| the copy in shade', int(dm.sum()), '| the fill', int((fill & m).sum()))


def comp_cover():
    """Where COMPS have pixels (scene px): not the tree's, whatever the layer holds under them."""
    js = open(os.path.join(ROOT, 'assets', 'street.js')).read(); i = js.index('const ASSETS = ') + len('const ASSETS = ')
    comps = json.JSONDecoder().raw_decode(js[i:])[0]['comps']; m = np.zeros((IH, IW), bool)
    for c in COMPS:
        q = comps[c]; ca = load(os.path.join(ROOT, comps[c]['src'].split('?')[0]))[..., 3]
        m[q['y']:q['y'] + ca.shape[0], q['x']:q['x'] + ca.shape[1]] |= ca > 0
    return m


def tree_mask(specks=True, back=True):
    """The tree's pixels in BOX: left_tree_mask.webp, and its enclosed gaps of at most SPECK px that no comp covers (a lone
    speck of lit wall in the new deep shade reads as nothing: it is foliage). back=False: less the leaves put back (BACK)."""
    bx0, by0, bx1, by1 = BOX
    T = load(os.path.join(EDITS, 'left_tree_mask.webp'), 'L') > 127
    if not back and os.path.exists(BACK): T &= ~(load(BACK, 'L') > 127)
    if not specks: return T
    holes = ndi.binary_fill_holes(T) & ~T & ~comp_cover()[by0:by1, bx0:bx1]
    lb, n = ndi.label(holes); sz = ndi.sum(holes, lb, range(1, n + 1))
    return T | np.isin(lb, 1 + np.nonzero(sz <= SPECK)[0])


def samples(t, k, dx, dy, cover=False):
    """Tile t's draft sampled SS x SS times in each of BOX's pixels: one BOX-sized picture per sample position (and, with
    cover, whether it falls inside the draft)."""
    x0, y0, x1, y1 = TILES[t]; S = ANS / (x1 - x0)
    dr = load(os.path.join(EDITS, f'left_tree_{t}_draft.webp'), 'RGB'); h, w = dr.shape[:2]
    bx0, by0, bx1, by1 = BOX
    Y, X = np.mgrid[by0:by1, bx0:bx1].astype(np.float64)
    for a in (np.arange(SS) + 0.5) / SS:
        for b in (np.arange(SS) + 0.5) / SS:
            u = ((X + a - x0) * S - dx) / k; v = ((Y + b - y0) * S - dy) / k
            s = dr[np.clip(v.astype(int), 0, h - 1), np.clip(u.astype(int), 0, w - 1)]
            yield (s, (u >= 0) & (u < w) & (v >= 0) & (v < h)) if cover else s


def scene_of(t, k, dx, dy):
    """Tile t's draft in BOX's pixels (each the mean of its SS x SS samples) and where it covers them whole."""
    acc = 0; ok = True
    for s, c in samples(t, k, dx, dy, cover=True):
        acc = acc + s; ok = ok & c
    return acc / SS ** 2, ok


def register(t, k0=None, reach=0.03, step=0.002):
    """Tile t's draft on its input: the scale k and the shift (dx, dy) (input px = k draft px + shift) whose edges best match
    the input's outside the tree (around REG's, or a wide search with no guess)."""
    x0, y0, x1, y1 = TILES[t]
    inp = load(os.path.join(EDITS, f'left_tree_{t}_in.webp'), 'RGB'); H, W = inp.shape[:2]
    dr = Image.open(os.path.join(EDITS, f'left_tree_{t}_draft.webp')).convert('RGB')
    m = np.zeros((IH, IW), bool); bx0, by0, bx1, by1 = BOX
    m[by0:by1, bx0:bx1] = tree_mask()
    M = np.asarray(Image.fromarray(ndi.binary_dilation(m[y0:y1, x0:x1], iterations=3).astype(np.uint8) * 255).resize((W, H), Image.NEAREST)) > 0
    def edges(a, keep):
        g = ndi.gaussian_filter(luma(a), 2.0); e = np.hypot(ndi.sobel(g, 0), ndi.sobel(g, 1)); e[~keep] = 0
        return (e - e[keep].mean()) / e[keep].std() * keep
    E0 = edges(inp, ~M); best = None; R = 120
    ks = np.arange(0.90, 1.62, 0.01) if k0 is None else np.arange(k0 - reach, k0 + reach + 1e-9, step)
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


def build(verbose=True):
    bx0, by0, bx1, by1 = BOX; h, w = by1 - by0, bx1 - bx0
    city = load(os.path.join(EDITS, 'left_tree_before_city.webp'))
    T = tree_mask(back=False); T0 = tree_mask(False, back=False)   # (the leaves put back, BK: below, the families kept)
    BK = tree_mask(False) & ~T0
    old = city[..., :3]
    D = {t: scene_of(t, *REG[t]) for t in TILES}
    off, fade, path, cost = np.zeros(3), np.zeros((h, w)), None, 0.0
    if len(TILES) == 1:                    # one draft for the whole tree
        (t0, (d0, c0)), = D.items()
        own = np.where(c0, t0, '').astype(object); new = old.copy(); done = T & c0; new[done] = d0[done]
        bk = BK & c0; new[bk] = d0[bk]
    else:                                  # two tiles, one crown (step 1): A over its rows, B under the seam
        (dA, cA), (dB, cB) = D['A'], D['B']
        rowsA = np.nonzero(cA.any(1))[0]; ov0, ov1 = TILES['B'][1] - by0 + 4, rowsA.max() - 4
        xr = (0, w); path, cost = seam(dA, dB, T, xr, (ov0, ov1))
        own = np.where(cA, 'A', np.where(cB, 'B', '')).astype(object)
        for x in range(w): own[path[x]:, x] = np.where(cB[path[x]:, x], 'B', own[path[x]:, x])
        band = T & (np.arange(h)[:, None] >= ov0) & (np.arange(h)[:, None] < ov1) & cA & cB
        off = lab(dA[band]).mean(0) - lab(dB[band]).mean(0)
        yy = np.arange(h)[:, None].repeat(w, 1); fade = np.clip(1 - (yy - path[None, :]) / FADE, 0, 1)
        LB = lab(dB) + off * fade[..., None]
        new = old.copy(); a_ = T & (own == 'A'); b_ = T & (own == 'B')
        new[a_] = dA[a_]; new[b_] = lab2rgb(LB[b_])
        done = a_ | b_
        ba = BK & (own == 'A'); bb = BK & (own == 'B'); new[ba] = dA[ba]; new[bb] = lab2rgb(LB[bb]); bk = ba | bb
    done &= T0                             # (the specks: their neighbours' family, below)
    # the outline kept (step 2): the draft's background inside it
    rng = np.random.default_rng(16)
    bg = np.zeros((h, w), bool); bgk = np.zeros((h, w), bool)
    from scipy.spatial import cKDTree
    for t, (d, c) in D.items():
        Ld = lab(d); fg_s = ndi.binary_erosion(T0, iterations=5) & c; bg_s = ~ndi.binary_dilation(T0, iterations=4) & c
        pick = lambda m: Ld[m][rng.choice(int(m.sum()), min(5000, int(m.sum())), replace=False)]
        tf, tb = cKDTree(pick(fg_s)), cKDTree(pick(bg_s))
        mine = done & (own == t); q = Ld[mine]
        df, _ = tf.query(q); db, _ = tb.query(q)
        hit = (db < 0.7 * df) & (lab(new[mine])[:, 0] > BG_LSTAR)
        ys, xs = np.nonzero(mine); bg[ys[hit], xs[hit]] = True
        mine = bk & (own == t)             # (the leaves put back: the same test, apart)
        if mine.any():
            q = Ld[mine]; df, _ = tf.query(q); db, _ = tb.query(q)
            hit = (db < 0.7 * df) & (lab(new[mine])[:, 0] > BG_LSTAR)
            ys, xs = np.nonzero(mine); bgk[ys[hit], xs[hit]] = True
    # one hand (step 3): the families from the pixels' means, each pixel the family most of its samples are nearest to
    body = done & ~bg
    cen, lb_ = kmeans(lab(new[body]), FAMILIES)
    fam = np.full((h, w), -1); fam[body] = lb_
    bodk = bk & ~bgk                       # (the leaves put back where the draft has leaves: no part in the families)
    fk = (((lab(new[bodk])[:, None] - cen[None]) ** 2).sum(-1)).argmin(1)
    if VOTE:
        votes = np.zeros((h, w, FAMILIES), np.int16); ii, jj = np.mgrid[0:h, 0:w]
        for t in TILES:
            mine = (body | bodk) & (own == t); shift = (off * fade[..., None]) if t == 'B' else np.zeros((h, w, 3))
            for s in samples(t, *REG[t]):
                f = ((lab(s)[mine] + shift[mine])[:, None] - cen[None]) ** 2
                np.add.at(votes, (ii[mine], jj[mine], f.sum(2).argmin(1)), 1)
        fam[body] = votes[body].argmax(1); fk = votes[bodk].argmax(1)
    # (the outline's own leaves, where the draft left the wall: the old pixel's rank in the old tree's lightness, taken to the
    # same rank in the new one, the family nearest that lightness: the outline keeps its leaves, lit as the crown round it)
    Lold = lab(old[T0])[:, 0]; Lnew = lab(new[body])[:, 0]; qs = np.linspace(0, 100, 201)
    Lt = np.interp(lab(old[bg])[:, 0], np.percentile(Lold, qs), np.percentile(Lnew, qs))
    fam[bg] = np.abs(Lt[:, None] - cen[None, :, 0]).argmin(1)
    # (what no draft covers, the frame's first column under A, and the specks: their nearest neighbour's family)
    edge = T & ~done; _, (iy, ix) = ndi.distance_transform_edt(~done, return_indices=True)
    fam[edge] = fam[iy[edge], ix[edge]]; done = done | edge
    for _ in range(2):
        pad = np.pad(fam, 1, constant_values=-1)
        nb = np.stack([pad[1 + dy:h + 1 + dy, 1 + dx:w + 1 + dx] for dy in (-1, 0, 1) for dx in (-1, 0, 1) if dy or dx], -1)
        lone = done & ((nb == fam[..., None]).sum(-1) == 0)
        for j, i in zip(*np.nonzero(lone)):
            v = nb[j, i][nb[j, i] >= 0]
            if len(v): fam[j, i] = np.bincount(v).argmax()
    # (the painter's own leaves at the crown's edge, put back, BK: where the mask first cut the crown straight at x 224,
    # and where an earlier fill of the wall had covered them, x 190-206, their old pixels in the before crop. Each as the
    # crown's: the draft's leaves there, the family its samples vote for; where the draft left the wall, step 2's family.
    # A lone one its neighbours'; a gap they close, or one no draft covers, its nearest leaf's. The families, and every
    # other pixel, as without them)
    back = tree_mask() & ~T
    if back.any():
        fam[bodk] = fk
        Lb = np.interp(lab(old[bgk])[:, 0], np.percentile(Lold, qs), np.percentile(Lnew, qs))
        fam[bgk] = np.abs(Lb[:, None] - cen[None, :, 0]).argmin(1)
        for _ in range(2):
            pad = np.pad(np.where(done | bk, fam, -1), 1, constant_values=-1)
            nb = np.stack([pad[1 + dy:h + 1 + dy, 1 + dx:w + 1 + dx] for dy in (-1, 0, 1) for dx in (-1, 0, 1) if dy or dx], -1)
            for j, i in zip(*np.nonzero(bk & ((nb == fam[..., None]).sum(-1) == 0))):
                v = nb[j, i][nb[j, i] >= 0]
                if len(v): fam[j, i] = np.bincount(v).argmax()
        gap = back & ~bk; _, (iy, ix) = ndi.distance_transform_edt(~(done | bk), return_indices=True)
        fam[gap] = fam[iy[gap], ix[gap]]; done = done | back
    pal = np.clip(np.round(lab2rgb(cen)), 0, 255)
    col = old.copy(); col[done] = pal[fam[done]]
    info = dict(tree=int(T.sum()), redrawn=int(done.sum()), from_neighbours=int(edge.sum()), outline_kept=int(bg.sum()),
                put_back=int(back.sum()),
                seam_rows=None if path is None else [int(path.min()) + by0, int(path.max()) + by0], seam_cost=round(cost / w / 3, 1),
                offset_B_to_A=[round(float(o), 2) for o in off], families=FAMILIES,
                palette_Lstar=[round(float(v), 1) for v in np.sort(cen[:, 0])])
    if verbose: print(json.dumps(info))
    return T, done, col, fam, cen, pal, info


def layers(T, done, col, fam, cen, pal):
    """The three layers' crops in BOX (step 4)."""
    city = load(os.path.join(EDITS, 'left_tree_before_city.webp'))
    unlit = load(os.path.join(EDITS, 'left_tree_before_unlit.webp'))
    sun = load(os.path.join(EDITS, 'left_tree_before_sun.webp'), 'RGB')
    wt = ndi.gaussian_filter(T.astype(float), SIGMA)
    ratio = np.stack([ndi.gaussian_filter(np.where(T, (unlit[..., c] + 1) / (city[..., c] + 1), 0), SIGMA) for c in range(3)], -1)
    ratio = np.where(wt[..., None] > 0.02, np.clip(ratio / np.maximum(wt, 1e-6)[..., None], 0.3, 1.0), 1.0)
    c2, u2, s2 = city.copy(), unlit.copy(), sun.copy()
    c2[done, :3] = col[done]; c2[done, 3] = 255
    u2[done, :3] = col[done] * ratio[done]; u2[done, 3] = 255
    Y = lambda c: np.clip(c / 255.0, 0, 1) ** 2.2 @ np.array([0.2126, 0.7152, 0.0722])
    y = Y(pal); y0 = y.min(); share = np.clip(SUN_K * (y - y0) / np.maximum(y, 1e-6), 0, 1)
    s2[done] = (255 * share[fam[done]])[:, None]
    return c2, u2, s2


def write(done, c2, u2, s2, out, mask):
    """The tree's pixels only into each layer as it is now (what is round the tree, redrawn since or not, kept), and the
    tree's mask for the tools that paint behind it (MASK_PNG: the scene's size, 255 the tree's pixels, 0 elsewhere)."""
    bx0, by0, bx1, by1 = BOX
    os.makedirs(out, exist_ok=True)
    for (k, f, mode), a in zip(LAYERS, (c2, u2, s2)):
        full = load(os.path.join(ROOT, 'assets', f), mode)
        full[by0:by1, bx0:bx1][done] = a[done]
        save(full, os.path.join(out, f), mode)
    m = np.zeros((IH, IW), np.uint8); m[by0:by1, bx0:bx1][done] = 255
    Image.fromarray(m, 'L').save(mask)


def main():
    a = sys.argv[1:]
    if a and a[0] == '--befores': return befores()
    if a and a[0] == '--register':
        for t in TILES:
            print(t, register(t, None if len(a) < 2 else REG[t][0]))
        return
    T, done, col, fam, cen, pal, info = build()
    out = a[1] if a and a[0] == '--preview' else os.path.join(ROOT, 'assets')
    mask = os.path.join(out, 'left_tree_mask.png') if a and a[0] == '--preview' else MASK_PNG
    write(done, *layers(T, done, col, fam, cen, pal), out, mask)


if __name__ == '__main__':
    main()
