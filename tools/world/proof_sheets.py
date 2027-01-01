#!/usr/bin/env python3
"""The world's proofs, region by region, from tools/world/proof_render.py's images: how its edges sit on the painting's,
how deep each region stands, what the painting's camera cannot see once the eye moves.

    python3 tools/world/proof_sheets.py --renders DIR --poster POSTER.png --out OUT [--eyes "0,0;0.11,0;..."]

An object's region is its name's prefix (ground_, left_, right_, end_). Writes in OUT (and prints) report.txt:
- edges: for each painted silhouette (the painting's own masks: the street against the sky, the trees, the cherry, the
  pole and its lamp, Kirua, Red, the drinks machines, the far city, Fuji, the pagoda), the share of its edge that has an
  object edge of the world within 1 px (seen from the painting's eye), and its worst unmatched stretches (length, box,
  region): this does not depend on how a region names its meshes;
- ground: the kerbs' arrises found on the poster row by row against the world's sidewalk / kerb edge (px);
- depth: per region, the world's depth (from the painting's eye) against the street's blockout (tools/depth_layers.py:
  the measured depth of each front, the ground by its row): the median ratio and where it strays by more than 1.5x;
- hidden: per eye, the area the painting does not show (magenta), per object and per region; nothing: green;
- head-on: the projected poster from the painting's eye against the poster.
Images: ids_overlay_x3_<crop>.png (the poster with the world's object edges in yellow, the painted silhouettes' in cyan,
both in white), moved_<i>.png and moved_<i>_x3_<crop>.png (the projected poster from eye i, magenta, green).
Needs Pillow, numpy, scipy.
"""
import argparse
import json
import math
import os
import sys

import numpy as np
from PIL import Image
from scipy import ndimage as nd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
sys.path.insert(0, HERE)

CROPS = {                                    # x0, y0, x1, y1 (scene px), and the region each shows most
    'kirua_house': ((120, 40, 420, 300), 'left'),
    'left_trees': ((0, 300, 300, 560), 'left'),
    'oden_alcove': ((300, 430, 560, 700), 'left'),
    'pole_lamp_cherry': ((820, 40, 1080, 300), 'right'),
    'game_arcade': ((1200, 260, 1456, 520), 'right'),
    'street_end': ((470, 420, 900, 680), 'end'),
    'kerbs': ((240, 640, 1160, 816), 'ground'),
}
REGIONS = ('ground', 'left', 'right', 'end')


def load(p, mode='RGB'):
    return np.asarray(Image.open(p).convert(mode))


def region_of(name):
    r = name.split('_', 1)[0]
    return r if r in REGIONS else '?'


def ids_of(img, legend):
    """object index per pixel (-1: nothing) from the flat-colour render"""
    names = sorted(legend)
    key = img[..., 0].astype(np.int64) * 65536 + img[..., 1].astype(np.int64) * 256 + img[..., 2]
    out = np.full(img.shape[:2], -1, np.int32)
    for i, n in enumerate(names):
        r, g, b = legend[n]
        out[key == r * 65536 + g * 256 + b] = i
    return out, names


def edge_map(lab):
    e = np.zeros(lab.shape, bool)
    e[:, 1:] |= lab[:, 1:] != lab[:, :-1]
    e[:, :-1] |= lab[:, 1:] != lab[:, :-1]
    e[1:, :] |= lab[1:, :] != lab[:-1, :]
    e[:-1, :] |= lab[1:, :] != lab[:-1, :]
    return e


def painted_masks(m):
    import world_geom as WG
    # (the far planes painted in the street's layer: Fuji's flank left of x 380, the cherry's right of 900)
    sky = m['sky'] | m['nf_far'] & ((m['xx'] < 380) | (m['xx'] > 900))
    cherry = m['cherry'] & ~(m['city'] & ~m['nf_far'])
    return {
        'the street against the sky': sky & ~m['kirua'] & ~m['red'] & ~cherry,
        'big tree': m['tree_l'],
        'cherry': cherry & sky,
        'pole and lamp': m['pole'],
        'Kirua': m['kirua'],
        'Red and Pikachu': m['red'],
        'tree behind the machines': WG.tree_a_mask(m),
        'drinks machines': m['vend'],
        'far city': m['farcity'] & m['city'],
        'Fuji': (m['fuji'] & m['sky'] | m['nf_far'] & (m['xx'] < 380)) & ~m['cherry'],
        'pagoda': m['tower'] & m['sky'] & ~m['fuji'],
    }


def region_map(lab, names):
    reg = np.full(lab.shape, '?', object)
    for i, n in enumerate(names):
        reg[lab == i] = region_of(n)
    return reg


def edge_cover(lab, names, masks):
    """each painted silhouette's edge: the share with a world edge within 1 px, its worst unmatched stretches"""
    ew = nd.binary_dilation(edge_map(lab), structure=np.ones((3, 3), bool))
    reg = region_map(lab, names)
    lines = ['edges (seen from the painting\'s eye): painted silhouette | its edge px | with a world edge within 1 px | '
             'worst unmatched stretches (px, box x0-x1 y0-y1, region)']
    for title, mask in masks.items():
        edge = mask & nd.binary_dilation(~mask) | ~mask & nd.binary_dilation(mask)
        edge &= np.pad(np.ones((mask.shape[0] - 2, mask.shape[1] - 2), bool), 1)      # (not the frame's own edge)
        miss = edge & ~ew
        lab_m, n = nd.label(miss, structure=np.ones((3, 3)))
        stretches = []
        if n:
            sizes = nd.sum(miss, lab_m, range(1, n + 1))
            for k in np.argsort(-sizes)[:4]:
                ys, xs = np.where(lab_m == k + 1)
                rr = reg[ys, xs].tolist()
                stretches.append((int(sizes[k]), xs.min(), xs.max(), ys.min(), ys.max(), max(set(rr), key=rr.count)))
        tot = int(edge.sum())
        lines.append('%s | %d | %.1f %% | %s' % (title, tot, 100.0 * (tot - miss.sum()) / max(tot, 1),
                                                '; '.join('%d (%d-%d, %d-%d, %s)' % s for s in stretches) or '-'))
    return lines


def kerb_check(poster, lab, names):
    """the kerbs: the painted arris (the sidewalk's lit top against the kerb's face) found on each row, against the
    world's edge between the sidewalk and the kerb's face on that row"""
    L = poster.astype(float).mean(-1)
    out = []
    for side, s_name, k_name in (('left', 'ground_sidewalk_l', 'ground_kerb_l'),
                                 ('right', 'ground_sidewalk_r', 'ground_kerb_r')):
        if s_name not in names or k_name not in names:
            continue
        si, ki = names.index(s_name), names.index(k_name)
        d = []
        for y in range(662, 816, 2):
            xe = 700 + (-2.8 if side == 'left' else 2.8) * (y + 0.5 - 615) / 1.26
            xs = np.arange(int(xe) - 6, int(xe) + 7)
            g = (L[y, xs[:-1]] - L[y, xs[1:]]) if side == 'left' else np.abs(L[y, xs[1:]] - L[y, xs[:-1]])
            xp = xs[int(np.argmax(g))] + 1
            row = lab[y]
            cols = np.where(((row[:-1] == si) & (row[1:] == ki)) | ((row[:-1] == ki) & (row[1:] == si)))[0]
            if not cols.size:
                continue
            xw = cols[np.argmin(np.abs(cols + 1 - xe))] + 1
            d.append((y, int(xp), int(xw)))
        if d:
            dd = np.array([abs(a - b) for _, a, b in d])
            w = d[int(np.argmax(dd))]
            out.append('ground: the %s kerb\'s arris on %d rows (662-815): |painted - world| max %d px, mean %.2f; worst '
                       'row %d (painted x %d, world x %d)' % (side, len(d), dd.max(), dd.mean(), w[0], w[1], w[2]))
    return out


def depth_check(depth_png, lab, names, m):
    import depth_layers as DL
    a = np.asarray(Image.open(depth_png)).astype(float)
    Dw = np.exp(a / 65535.0 * math.log(40000.0))
    _, dep, part = DL.blockout(m)
    reg = region_map(lab, names)
    out = ['depth (from the painting\'s eye), against the street\'s blockout (tools/depth_layers.py), where it gives one '
           '(< 60 m): region | px | median world / blockout | px off by more than 1.5x | the largest such patch (box)']
    for r in REGIONS:
        # (where the blockout gives the far planes a backdrop's step, not a depth: the far city, Fuji's painted flank)
        sel = (reg == r) & np.isfinite(dep) & (dep < 60) & ~m['farcity'] & ~m['nf_far']
        if not sel.any():
            continue
        q = Dw[sel] / dep[sel]
        off = sel.copy()
        off[sel] = (q > 1.5) | (q < 1 / 1.5)
        lab_o, n = nd.label(off)
        big = '-'
        if n:
            sizes = nd.sum(off, lab_o, range(1, n + 1))
            k = int(np.argmax(sizes))
            ys, xs = np.where(lab_o == k + 1)
            big = '%d px (%d-%d, %d-%d), world %.1f m / blockout %.1f m' % (
                sizes[k], xs.min(), xs.max(), ys.min(), ys.max(), np.median(Dw[ys, xs]), np.median(dep[ys, xs]))
        out.append('%s | %d | %.2f | %d | %s' % (r, sel.sum(), np.median(q), off.sum(), big))
    far = (reg == 'end') & ~np.isfinite(dep)
    if far.any():
        out.append('end, the backdrop (the sky\'s layer): world depth median %.0f m, min %.0f m' % (
            np.median(Dw[far]), Dw[far].min()))
    return out


def overlay(poster, lab, masks, out):
    e_world = edge_map(lab)
    e_paint = np.zeros(lab.shape, bool)
    for mask in masks.values():
        e_paint |= mask & nd.binary_dilation(~mask)
    img = (poster.astype(np.float32) * 0.55).astype(np.uint8)
    for name, ((x0, y0, x1, y1), _) in CROPS.items():
        c = img[y0:y1, x0:x1].repeat(3, 0).repeat(3, 1).copy()
        em = e_world[y0:y1, x0:x1].repeat(3, 0).repeat(3, 1)
        ep = e_paint[y0:y1, x0:x1].repeat(3, 0).repeat(3, 1)
        thin = np.zeros_like(em)
        thin[1::3, :] = True
        thin |= np.tile(np.arange(em.shape[1]) % 3 == 1, (em.shape[0], 1))
        both = em & ep
        c[ep & ~both & thin] = (0, 230, 255)
        c[em & ~both & thin] = (255, 230, 0)
        c[both & thin] = (255, 255, 255)
        Image.fromarray(c).save(os.path.join(out, 'ids_overlay_x3_%s.png' % name))


def moved(renders, i, legend, out):
    pr = load(os.path.join(renders, 'proj_%d.png' % i)).astype(np.int32)
    vi = load(os.path.join(renders, 'vis_%d.png' % i), 'L')
    lab, names = ids_of(load(os.path.join(renders, 'ids_%d.png' % i)), legend)
    hole = lab < 0
    hidden = (vi == 0) & ~hole
    comp = pr.copy()
    comp[hidden] = (255, 0, 255)
    comp[hole] = (0, 255, 0)
    comp = comp.astype(np.uint8)
    Image.fromarray(comp).save(os.path.join(out, 'moved_%d.png' % i))
    for name, ((x0, y0, x1, y1), _) in CROPS.items():
        Image.fromarray(comp[y0:y1, x0:x1].repeat(3, 0).repeat(3, 1)).save(
            os.path.join(out, 'moved_%d_x3_%s.png' % (i, name)))
    per = {n: int((hidden & (lab == k)).sum()) for k, n in enumerate(names)}
    return int(hidden.sum()), int(hole.sum()), per


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--renders', required=True)
    ap.add_argument('--poster', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--eyes', default='0,0;0.11,0;-0.11,0;0,0.06;0,-0.06')
    o = ap.parse_args()
    os.makedirs(o.out, exist_ok=True)
    import world_geom as WG
    m = WG.load_masks()
    poster = load(o.poster)
    legend = json.load(open(os.path.join(o.renders, 'ids_legend.json')))
    lab, names = ids_of(load(os.path.join(o.renders, 'ids_0.png')), legend)
    masks = painted_masks(m)
    rep = ['regions: ' + ', '.join('%s %d meshes' % (r, sum(region_of(n) == r for n in names)) for r in REGIONS)]
    rep += [''] + edge_cover(lab, names, masks)
    rep += [''] + kerb_check(poster, lab, names)
    if os.path.exists(os.path.join(o.renders, 'depth_0.png')):
        rep += [''] + depth_check(os.path.join(o.renders, 'depth_0.png'), lab, names, m)
    overlay(poster, lab, masks, o.out)
    pr = load(os.path.join(o.renders, 'proj_0.png')).astype(np.int32)
    d = np.abs(pr - poster.astype(np.int32)).max(-1)
    rep += ['', 'head-on (the painting\'s eye): %d px differ from the poster (max %d), %d px with no surface' % (
        (d > 0).sum(), d.max(), (lab < 0).sum())]
    for i, e in enumerate(o.eyes.split(';')):
        if i == 0 or not os.path.exists(os.path.join(o.renders, 'proj_%d.png' % i)):
            continue
        tot, holes, per = moved(o.renders, i, legend, o.out)
        byreg = {r: sum(v for n, v in per.items() if region_of(n) == r) for r in REGIONS}
        top = sorted(per.items(), key=lambda kv: -kv[1])
        rep.append('eye %s m: hidden %d px (%.2f %%), nothing %d px; by region: %s; by object: %s' % (
            e, tot, 100.0 * tot / poster.shape[0] / poster.shape[1], holes,
            ', '.join('%s %d' % (r, byreg[r]) for r in REGIONS), ', '.join('%s %d' % kv for kv in top if kv[1] > 0)))
    open(os.path.join(o.out, 'report.txt'), 'w').write('\n'.join(rep) + '\n')
    print('\n'.join(rep))


if __name__ == '__main__':
    main()
