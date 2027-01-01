"""The two trees of the street's left side, whole (Blender 5.3): the big dark evergreen on the sidewalk before the dojo, its
trunk out of the painted frame, and the rhododendron in flower behind the drinks machines.

    blender -b --factory-startup -P tools/world/trees_left.py -- --tree dojo|machines [--preview] [--only front,...] [--out DIR]
    blender -b --factory-startup -P tools/world/trees_left.py -- --glb

dojo: the crown is made of cushions of small pointed leaves, those of the painting set where it shows them (CUSHIONS, poster
pixels), the others closing a whole crown that leans from the dojo's front over the road.
machines: a round crown of rosettes, long narrow leaves spread in a star round a truss of pink flowers.
The growing, the skins and the instances are cherry.py's.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy  # noqa: E402
import numpy as np  # noqa: E402

import cherry as C  # noqa: E402
import kit  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
F, CX, CY, EYE = kit.F, kit.CX, kit.CY, kit.EYE
WALK = kit.WALK


def leaf_mat(name, tones, tint=(1, 1, 1), emit=.5, rough=.42, thin=.25, scale=1.0, part=.26, fan=0.0, size=.35, glow=.22):
    """foliage in flat touches: each sprig one tone (its 'tone'), each leaf a little apart (its 'kp' 0..1), a midrib"""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.node_tree.nodes.clear()
    g = kit.Nodes(m.node_tree)
    tone = g.n('ShaderNodeAttribute', attribute_name='tone', attribute_type='INSTANCER').outputs['Fac']
    kp = g.n('ShaderNodeAttribute', attribute_name='kp').outputs['Fac']
    t = g.m('ADD', tone, g.m('MULTIPLY', g.m('SUBTRACT', kp, .5), part), clamp=not fan)
    if fan:                                                                     # (where the leaf is in its fan: lit at the crest, black at the foot)
        d = g.v('SUBTRACT', g.n('ShaderNodeNewGeometry').outputs['Position'], g.n('ShaderNodeObjectInfo').outputs['Location'])
        t = g.m('ADD', t, g.m('MULTIPLY', g.step(g.m('DIVIDE', g.v('DOT_PRODUCT', d, (.48, -.22, .85)), size), -.9, .9, -1.0, 1.0), fan), clamp=True)
    c = g.ramp(t, [(p, kit.hexcol(h)) for p, h in tones])
    col = g.mix(1.0, c, tuple(scale * v for v in tint), 'MULTIPLY')
    b = g.n('ShaderNodeBsdfPrincipled', {'Base Color': col, 'Roughness': rough, 'Specular IOR Level': .35})
    tr = g.n('ShaderNodeBsdfTranslucent', {'Color': col})
    mx = g.n('ShaderNodeMixShader', {0: thin, 1: b.outputs[0], 2: tr.outputs[0]})
    to = g.v('DOT_PRODUCT', g.n('ShaderNodeNewGeometry').outputs['Incoming'], tuple(-v for v in C.unit(np.array([.62, 1.0, .16]))))
    to = g.m('MULTIPLY', g.m('POWER', g.m('MAXIMUM', to, 0.0), 7.0), g.step(t, .42, .95))   # (against the sunset, its light comes through the outer leaves only)
    em = g.n('ShaderNodeEmission', {'Color': g.mix(g.m('MULTIPLY', to, .35), c, g.mix(t, kit.hexcol('#1c0a10'), kit.hexcol('#b04a44'))), 'Strength': g.m('ADD', emit, g.m('MULTIPLY', to, glow))})
    ad = g.n('ShaderNodeAddShader', {0: mx.outputs[0], 1: em.outputs[0]})
    m.cycles.emission_sampling = 'NONE'
    g.nt.links.new(ad.outputs[0], g.n('ShaderNodeOutputMaterial').inputs[0])
    return m


def blade(L, w, fold=.25, droop=.15, seg=3, point=1.0, oval=False):
    """one leaf along +X from the origin, its face +Z: folded on its midrib, pointed, drooping. (vertices, triangles)"""
    V, T = [], []
    t = np.linspace(0, 1, seg + 2)
    for i, x in enumerate(t):
        h = w * .5 * ((math.sqrt(max(0, 1 - (2 * x - 1) ** 2)) ** .85 if oval else math.sin(math.pi * x ** (.72 * point)) ** .85) if 0 < x < 1 else 0)
        z = -droop * L * x * x
        if 0 < i < seg + 1:
            V += [(x * L, -h, z + fold * h), (x * L, 0, z), (x * L, h, z + fold * h)]
        else:
            V.append((x * L, 0, z))
    T += [(0, 2, 1), (0, 3, 2)]
    for i in range(seg - 1):
        a = 1 + 3 * i
        T += [(a, a + 1, a + 4), (a, a + 4, a + 3), (a + 1, a + 2, a + 5), (a + 1, a + 5, a + 4)]
    a, e = 1 + 3 * (seg - 1), 3 * seg + 1
    T += [(a, a + 1, e), (a + 1, a + 2, e)]
    return np.array(V), np.array(T)


def shades(n, seg, lo=0.0, hi=1.0, rib=.16):
    """a blade's shade by its vertices: lo at its foot to hi at its tip, the midrib paler, its edges darker"""
    t = np.linspace(0, 1, seg + 2)
    k = [lo]
    for x in t[1:-1]:
        v = lo + (hi - lo) * x ** 1.3
        k += [v - rib * .5, v + rib, v - rib * .5]
    return np.clip(np.array(k + [hi])[:n], 0, 1)


def turn_to(V, along, up):
    """V, built along +X with its face +Z, turned along `along`, its face as near `up` as can be"""
    x = C.unit(np.asarray(along, float))
    y = C.unit(np.cross(up, x) + 1e-9)
    return V @ np.array([x, y, np.cross(x, y)])


def sprig(name, mat, twig, seed, n=8, L=.034, w=.0235, stem=.036):
    """a twig's end, +Z along it: small pointed leaves all round it, a tuft at its tip"""
    r = np.random.default_rng(seed)
    Vs, Ts, Ks, Ms, base = [], [], [], [], 0

    def add(V, T, k, m=0):
        nonlocal base
        Vs.append(V)
        Ts.append(T + base)
        Ks.append(np.broadcast_to(k, len(V)).astype(float))
        Ms.append(np.full(len(T), m))
        base += len(V)
    for i in range(n):
        h = stem * (1 - (i / n) ** 1.3)
        a = i * 2.399 + r.normal(0, .3)
        e = (1.15 if h < stem * .7 else .55) * r.uniform(.75, 1.25)
        d = np.array([math.cos(a) * math.sin(e), math.sin(a) * math.sin(e), math.cos(e)])
        V, T = blade(L * r.uniform(.55, 1.2), w * r.uniform(.75, 1.15), r.uniform(.1, .45), r.uniform(.10, .40), 3, 1, True)
        V = turn_to(V, d, np.array([-d[0] * .6, -d[1] * .6, 1.0]) + r.normal(0, .25, 3)) + np.array([0, 0, h]) + d * .006
        add(V, T, np.clip(r.uniform(0, 1) + shades(len(V), 3, 0, 0, .18) - .05, 0, 1))
    q = np.array([(math.cos(a) * .0022, math.sin(a) * .0022, 0) for a in (0, 2.1, 4.2)])
    add(np.vstack([q, q * .5 + [0, 0, stem]]), np.array([(a, (a + 1) % 3, a + 3) for a in range(3)] + [((a + 1) % 3, (a + 1) % 3 + 3, a + 3) for a in range(3)]), .2, 1)
    return C.mesh(name, np.vstack(Vs), [np.vstack(Ts)], [mat, twig], {'kp': np.concatenate(Ks)}, smooth=False, face_mat=np.concatenate(Ms))


def light_leaf(name, mat, L=.055, w=.029, seed=0):
    """a fallen leaf"""
    V, T = blade(L, w, .3, -.25, 2)
    V = V - [L / 2, 0, 0]
    V[:, 2] += .003 - V[:, 2].min()
    return C.mesh(name, V, [T], [mat], {'kp': np.full(len(V), .5)}, smooth=False)


def caps(name, items, mat, coll, seed=0, thick=.03, reach=1.0, off=.04):
    """snow: on each (centre, radii, axis, relief of the ground below) one smooth, thick cap, its edge scalloped and dripping"""
    Vs, Qs, base = [], [], 0
    nr, ns = 9, 84
    for m, (c, r, ax, relief) in enumerate(items):
        ph = np.linspace(0, 2 * np.pi, ns, endpoint=False)
        ring = np.c_[np.cos(ph), np.sin(ph), ph * 0]
        e = reach * (.98 + .30 * C.gnoise(ring * 1.3 + m * 3.1, seed) + .18 * C.gnoise(ring * 3.6 + m * 1.7, seed + 1) + .24 * C.gnoise(ring * 11 + m * 2.3, seed + 2))
        e = np.clip(e, .45 * reach, 1.25 * reach)
        x = C.unit(np.cross(ax, [.1, 1, .2]))
        y = np.cross(ax, x)
        for k in range(nr):
            s = k / (nr - 1)
            th = e * s ** .9
            n = np.sin(th)[:, None] * (np.cos(ph)[:, None] * x + np.sin(ph)[:, None] * y) + np.cos(th)[:, None] * ax
            t = thick * (1 - s ** 3.2) * (1 + .35 * C.gnoise(n * 2.2 + m, seed + 2)) - .35 * thick * (s > .97)
            Vs.append(c + n * r * (1 + off + relief(n, c))[:, None] + n * .4 * t[:, None] + np.array([0, 0, .8]) * t[:, None])
        i, j = np.meshgrid(np.arange(nr - 1), np.arange(ns), indexing='ij')
        j2 = (j + 1) % ns
        Qs.append(np.stack([i * ns + j, (i + 1) * ns + j, (i + 1) * ns + j2, i * ns + j2], -1).reshape(-1, 4) + base)
        base += nr * ns
    return C.mesh(name, np.vstack(Vs), [np.vstack(Qs)], [mat], coll=coll)


def sprout(sk, rng, rmax, per, tip=True):
    """(points on the thin wood, the wood's direction there)"""
    R, par = sk.R, sk.parent
    thin = np.where((R < rmax) & (par >= 0))[0]
    cnt = rng.poisson(per, len(thin))
    src = np.repeat(thin, cnt)
    t = rng.uniform(0, 1, (len(src), 1))
    P, d = sk.P[par[src]] * (1 - t) + sk.P[src] * t, sk.dir[src]
    if tip:
        e = np.array([i for i in thin if not sk.kids[i]])
        P, d = np.vstack([P, sk.P[e]]), np.vstack([d, sk.dir[e]])
    return P, d, len(src)


# =====================================================================================================================
# 1. the big dark tree before the dojo
# =====================================================================================================================
DOJO_ROOT = np.array([-4.15, 4.70, WALK])
DOJO_BOX = (0, 0, 250, 490)
# the painted cushions of leaves: column, row, half width, half height in pixels; metres ahead
CUSHIONS = [(28, 66, 40, 30, 6.0), (101, 94, 31, 25, 6.6), (62, 112, 28, 17, 6.5), (24, 132, 38, 17, 5.9), (36, 170, 47, 28, 6.0), (114, 172, 32, 27, 6.5), (150, 180, 31, 27, 6.7), (92, 204, 28, 20, 6.4),
            (186, 218, 26, 28, 7.0), (26, 246, 40, 28, 5.8), (74, 244, 36, 30, 6.05), (142, 262, 36, 30, 6.5), (207, 262, 24, 30, 7.0), (168, 304, 36, 30, 6.7), (212, 306, 20, 26, 7.0), (36, 326, 40, 29, 5.6), (76, 344, 38, 31, 5.85),
            (128, 358, 38, 28, 6.2), (203, 366, 29, 32, 6.8), (170, 396, 34, 24, 6.5), (86, 420, 36, 29, 5.8), (126, 428, 38, 29, 6.05), (28, 412, 38, 28, 5.5), (200, 424, 26, 26, 6.6), (158, 446, 34, 16, 6.3), (40, 452, 44, 17, 5.6)]
LEAF_TONES = [(0.0, '#03050a'), (.26, '#070a14'), (.42, '#0e1122'), (.58, '#1b1b38'), (.74, '#2d2850'), (.86, '#40325e'), (.94, '#5f4066'), (1.0, '#8a5a78')]
LEADERS = [[(-4.25, 5.6, 2.9), (-4.50, 6.5, 3.6), (-4.60, 7.0, 4.7)], [(-4.40, 5.0, 3.1), (-4.75, 5.1, 4.3), (-4.60, 5.1, 5.7)],
           [(-3.90, 4.2, 2.9), (-3.45, 3.7, 3.7), (-3.30, 3.6, 4.7)], [(-4.55, 4.0, 3.0), (-5.00, 3.2, 3.8), (-5.20, 2.9, 4.8)]]
DOJO_C, DOJO_R = np.array([-4.25, 4.90, 4.20]), np.array([1.75, 2.40, 2.05])      # the crown's middle and reach, round the trunk


def dojo_mask():
    """the painted crown: what is neither red boards, nor window, nor eave inside its outline"""
    p = kit.poster()
    r, g, b = p[..., 0], p[..., 1], p[..., 2]
    m = (r - b < .10) & (p.max(2) < .62)
    yy, xx = np.mgrid[0:kit.H, 0:kit.W]
    edge = np.interp(yy, [28, 40, 70, 74, 130, 150, 180, 195, 232, 262, 300, 330, 345, 372, 400, 430, 455, 470, 474],
                     [32, 62, 74, 128, 133, 168, 178, 205, 222, 232, 234, 233, 224, 232, 231, 231, 205, 160, 110], left=-1, right=-1)
    return m & (xx <= edge)


def dojo_hits(P):
    """inside the dojo's front or its eave (its walls stand from 3.9 to 9.1 m ahead)"""
    return (P[:, 0] < -5.42) & (P[:, 1] > 3.7) & (P[:, 2] < 7.1)


def dojo_tree(seed=3, log=True, collection=None):
    rng = np.random.default_rng(seed)
    coll = C.target(collection, 'tree_dojo')
    vis = dojo_mask()
    near = C.dilate(vis, 1)

    def may(P, m=near):
        u, v = C.project(P)
        inside = (u >= -1) & (u < kit.W) & (v >= 0) & (v < kit.H)
        above = (v < 0) & ((u > 34 + .30 * np.maximum(0, -v)) | (v > -8) & (u > 34) | ((((P - DOJO_C) / DOJO_R) ** 2).sum(1) > 1.35))   # (over the frame: the crown's own dome)
        return (~inside | C.look(m, P, True)) & ~above & ~dojo_hits(P)
    u_ = 4.5
    sk = C.Skeleton()
    G = DOJO_ROOT
    tp = C.spline([G, G + [.07, .02, .50], G + [-.06, .11, 1.15], G + [.08, .18, 1.85]], .10)
    ids = sk.chain(tp, -1, (.29, .17))
    lead = []
    for k, L in enumerate(LEADERS):
        b0 = (-1, -4, -2, -6)[k]
        m = C.spline([tp[b0 - 4], tp[b0 - 2], tp[b0]] + L, .11)                   # (they rise inside the trunk before they part)
        m = m[int(np.linalg.norm(m - tp[b0], axis=1).argmin()):]
        m[3:] += .05 * C.noise3(m[3:] * 1.6, 30 + k)
        lead += sk.chain(m[1:], ids[b0], ((.115, .12, .10, .10)[k], .018))[5:]
    pads = []
    for x, y, rx, ry, D in CUSHIONS:
        c = np.array(kit.on_depth(x, y, D))
        pads.append((c, np.array([rx, rx * .95, ry]) * D / F * 1.12))
    # the rest of the crown, round its trunk: shelves of cushions, as in the painting, a gap of sky under each
    c0 = DOJO_C
    for z in (2.95, 3.55, 4.15, 4.75, 5.35, 5.90):
        s_ = math.sqrt(max(.06, 1 - ((z - c0[2]) / DOJO_R[2] * (.80 if z < c0[2] else 1)) ** 2))
        for lay, far in ((1.0, .88), (.50, .46)):
            n = max(3, int(round(2 * np.pi * 2.05 * s_ * lay / .70)))
            a0 = rng.uniform(0, 6.28)
            for i in range(n):
                if rng.uniform() < .12:                                         # (a bough missing here and there)
                    continue
                a = a0 + 2 * np.pi * (i + rng.uniform(-.25, .25)) / n
                w = rng.choice([.38, .50, .64], p=[.3, .4, .3]) * rng.uniform(.9, 1.1)
                c = np.r_[c0[:2] + DOJO_R[:2] * [math.cos(a), math.sin(a)] * s_ * far * rng.uniform(.84, 1.10), z + rng.normal(0, .17) - (.10 if lay == 1 else 0)]
                pu, pv = C.project(c[None])
                if (pu[0] + 1.25 * w * F / c[1] > 0 and pv[0] > -60 and c[1] < 7.2) or c[1] > 7.75 or not may(c[None])[0] or (z < 3.3 and np.linalg.norm(c[:2] - DOJO_ROOT[:2]) < .85):
                    continue
                pads.append((c, np.array([w, w, w * rng.uniform(.50, .74)])))
    for Y in np.arange(4.3, 7.4, .46):                                           # (the seam along the frame's edge: one crown, not two)
        for Z in np.arange(2.95, 6.3, .50):
            if ((Y - 5.7) / 1.9) ** 2 + ((Z - 4.35) / 1.9) ** 2 < 1:
                w = rng.uniform(.30, .44)
                c = np.array([-CX / F * Y - 1.12 * w - rng.uniform(.0, .12), Y + rng.normal(0, .12), Z + rng.normal(0, .14)])
                if c[0] > -5.35 and not (Z < 3.3 and np.linalg.norm(c[:2] - DOJO_ROOT[:2]) < .7):
                    pads.append((c, np.array([w, w, w * rng.uniform(.52, .72)])))
    for x in range(12, 226, 30):                                                 # (the back of the painted cushions, full too: the eye does not see it)
        for y in range(75, 455, 38):
            c = np.array(kit.on_depth(x + rng.uniform(-8, 8), y + rng.uniform(-8, 8), rng.uniform(7.15, 7.75)))
            w = rng.uniform(.30, .44)
            if C.look(~C.dilate(~vis, 22), c[None], False)[0] and not dojo_hits(c[None])[0]:
                pads.append((c, np.array([w, w, w * rng.uniform(.55, .75)])))
    A = []
    for L in LEADERS:                                                            # (no limb bare beyond the fork)
        for q in C.spline(L, .5)[2:]:
            c = np.array(q) + rng.normal(0, .16, 3) + [0, 0, .12]
            if may(c[None])[0]:
                pads.append((c, np.array([.42, .42, .27])))
    drawn = {tuple(q[0]) for q in pads[:len(CUSHIONS)]}
    pads.sort(key=lambda q: np.linalg.norm(q[0] - tp[-1]))
    for c, r in pads:
        P = np.array(sk.p)
        L = P[lead]
        s = lead[int((np.linalg.norm(L - c, axis=1) + 2.2 * np.maximum(0, L[:, 2] - c[2] + .30 * np.linalg.norm(L[:, :2] - c[:2], axis=1))).argmin())]
        a = sk.p[s]
        e = c + [0, .22 if c[1] > 5.7 else 0, -r[2] * .5]                          # (the limb behind the leaves that the eye sees)
        m = C.spline([a, a * .5 + e * .5 + [0, 0, .02 + .10 * np.linalg.norm(e - a)], e], .11)
        m[1:] += .035 * C.noise3(m[1:] * 2.4, 61)
        if not may(m[1:]).all() and not any(np.allclose(c, kit.on_depth(x[0], x[1], x[4])) for x in CUSHIONS):
            continue
        q = sk.chain(m[1:], s, (.022, .010))
        lead += q[2:-2]
        k = rng.poisson(4.2 * r.prod() / .085 ** 3 * .42)
        d = C.unit(rng.normal(size=(k, 3))) * rng.uniform(0, 1, (k, 1)) ** (1 / 3.4)
        d[:, 2] = np.where(d[:, 2] < 0, d[:, 2] * .55, d[:, 2])
        A.append(c + d * r)
    for x in range(4, 226, 17):                                                 # (behind the painted cushions, so that no sky comes through)
        for y in range(60, 462, 17):
            A.append(np.array([kit.on_depth(x + rng.uniform(-9, 9), y + rng.uniform(-9, 9), rng.uniform(6.7, 7.35)) for _ in range(12)]))
    other, own_ = rng, np.random.default_rng(99)                                # (the painted cushions have their own chance: what changes elsewhere leaves them)
    lumps, mine_ = [], []                                                       # (a cushion is a handful of clumps that overlap, of one scale all round)
    for c, r in pads:
        d_ = tuple(c) in drawn
        rng = own_ if d_ else other
        k = 0 if r[0] < .17 else 4 if r[0] < .21 else 6 if r[0] < .34 else 9 if r[0] < .52 else 14
        for i in range(k):
            a = 2 * np.pi * (i + rng.uniform(-.25, .25)) / k
            if d_:
                e = np.array([math.cos(a) * .58, -abs(math.sin(a)) * .50, math.sin(a) * .48 + .06])
                w = rng.uniform(.44, .62)
            else:
                z = 1 - 1.5 * (i + .5) / k
                a = i * 2.39996
                e = np.array([math.cos(a) * math.sqrt(1 - z * z), math.sin(a) * math.sqrt(1 - z * z), z]) * .62
                w = np.clip(.19 / r[0], .36, .62) * rng.uniform(.85, 1.2)
            lumps.append((c + e * r, r * np.array([w, w, w * 1.12])))
            mine_.append(d_)
        lumps.append((c - [0, 0, r[2] * .1], r * (.74 if k else 1)))
        mine_.append(d_)
    pads, rng = lumps, other
    A = np.vstack(A)
    A = A[may(A)]
    fixed = len(sk.p)
    opt = dict(gnarl=.4, pull=(0, 0, .06), scale=4.0, allowed=may)
    sk.grow(A, step=.085, kill=.115, reach=1.2, **opt)
    for gap in (3, 2, 2):                                                       # the painted outline, filled
        P = np.array(sk.p)
        u, v = C.project(P)
        cov = np.zeros((kit.H, kit.W), bool)
        ok = (v >= 0) & (v < kit.H) & (u >= 0) & (u < kit.W)
        cov[v[ok].astype(int), u[ok].astype(int)] = True
        yy, xx = np.where(vis & ~C.dilate(cov, gap * 3))
        if not len(yy):
            break
        s = rng.choice(len(yy), max(1, len(yy) // 60))
        E = [kit.on_depth(xx[i] + .5, yy[i] + .5, P[((u - xx[i]) ** 2 + (v - yy[i]) ** 2).argmin(), 1] + rng.normal(0, .05)) for i in s]
        sk.grow(np.array(E), kill=.05, reach=.9, **dict(opt, step=.06))
    sk.finish(tip=.0032, power=2.5, smooth=1, fixed=fixed)
    bark = C.bark_mat('dojo_bark', dark='#332a35', light='#75667a', moss=.5, cracked=1.0, high=((.35, .33, .42), 2.2, 3.4))
    twig = C.bark_mat('dojo_twig', dark='#100c16', light='#221b2b', twig=True)
    nt = len(ids)
    sk.chains = [c[max(0, nt - 3):] if c[0] == 0 else c for c in sk.chains]
    _, great = C.skin(sk, 'dojo_wood', [bark, twig], coll, seed=seed, u=u_, great=.20)
    up = C.unit(sk.P[nt - 1] - sk.P[nt - 3])
    stem = C.trunk(sk, np.vstack([sk.P[:nt], sk.P[nt - 1] + np.outer([.08, .15, .21, .24], up)]), np.r_[sk.R[:nt] * .94, .13, .09, .045, .01], 'dojo_stem', bark, coll,
            seed=seed, ground=WALK, u=u_, lobes=7, flare=1.15, burls=3)
    # ---- the leaves
    P, d, _ = sprout(sk, rng, .0095, 3.6)
    ax = C.unit(d * .55 + C.unit(rng.normal(size=d.shape)) * .75 + [0, 0, .55])
    Pc, Pr = np.array([q[0] for q in pads]), np.array([q[1] for q in pads])
    for c_, r_, k_ in zip(Pc, Pr, mine_):         # every cushion a dome of shoots, close like tiles
        n_ = C.unit(rng.normal(size=(int((6600 if k_ else 4200) * r_[0] * r_[0]), 3)))
        n_ = n_[n_[:, 2] > -.55 + .30 * C.gnoise(n_ * 2 + c_, 3)]
        lean = (c_ - c0) * [1, 1, 0] * .22                                      # (its rim hangs outwards)
        rag = 1 + .24 * C.gnoise(n_ * 2.0 + c_ * 3, 7) + .10 * C.gnoise(n_ * 5 + c_, 8)
        q_ = n_ * r_ * (rag * rng.uniform(.84, 1.0, len(n_)))[:, None]
        if not k_:
            q_[:, 2] -= q_ @ lean * .9
        P = np.vstack([P, c_ + q_])
        ax = np.vstack([ax, C.unit(n_ / r_ * r_.min() + [0, 0, .25] + rng.normal(0, .22, n_.shape))])
    c = P + ax * .030
    gap = ~vis & C.dilate(~C.dilate(~C.dilate(vis, 7), 7), 0)                    # (the gaps of the painted crown stay open: the lit window, the wall)
    ok = may(c, vis & ~C.dilate(gap, 2))
    P, ax, c = P[ok], ax[ok], c[ok]
    ci = np.concatenate([(((c[i:i + 3000, None] - Pc[None]) / Pr[None]) ** 2).sum(2).argmin(1) for i in range(0, len(c), 3000)])
    own = (c - Pc[ci]) / Pr[ci]                                                  # (where it is in its cushion)
    lit = C.sunlight(c, [((-.1, -.35, 1.0), 1.0), ((.55, -.75, .45), .55), ((.75, .5, .4), .35)], cell=.085, reach=7, dens=.55)
    q = np.argsort(np.argsort(lit)) / len(lit)
    up_ = own @ C.unit(np.array([.34, -.30, .89]))                               # (every cushion: its crest in the last light, then down to black)
    lump = C.gnoise(c * 4.2, 43) - C.gnoise((c + [.02, -.03, .09]) * 4.2, 43)    # (the clumps in a cushion, each with its own small shadow)
    up_ = up_ / np.maximum(np.linalg.norm(own, axis=1), .55) + .10 * C.gnoise(c * 6, 41) + .30 * lump
    cap = np.clip((up_ + .02) / .85, 0, 1)
    pu, pv = C.project(c)
    sink = np.where((pu > -6) & (pv > 0), 1 - .42 * np.clip((pv - 180) / 220, 0, 1) * np.clip((170 - pu) / 150, 0, 1), 1)   # (the painting goes dark towards its lower left)
    edge = C.sunlight(c, [((.55, .25, 1.0), 1.0)], cell=.055, reach=4, dens=1.3)                        # (the last light: a thin rim on the topmost leaves)
    edge = np.clip((np.argsort(np.argsort(edge)) / len(edge) - .80) / .12, 0, 1) * np.clip((up_ - .45) / .25, 0, 1)
    # the great masses first: the crown's top and its side to the sunset, then each clump, then a few leaves of its rim
    mid = c.mean(0)
    big = np.clip(.5 + .5 * C.unit((c - mid) / [1.9, 2.4, 1.7]) @ C.unit(np.array([.35, -.15, .92])), 0, 1)
    here = (pu > -6) & (pv > 0)
    amp = np.where(here, 1, .45 + .60 * big)
    q = np.where(here, .62, q)                                                  # (the painted shelves are lit alike, whatever stands over the frame)
    tone = (.17 + cap ** .85 * (.46 + .12 * q) * amp) * sink + .10 * edge * sink * np.where(here, 1, .25 + .5 * big) + rng.normal(0, .035, len(c))
    # from the painting's eye, only the painted cushions catch the light: what shows between them is nearly black
    mine = np.array(mine_)[ci]
    seen = (pu > -6) & (pv > 0)
    back = seen & (c[:, 1] < 7.3) & (~mine | (np.linalg.norm(own, axis=1) > 1.28))
    tone = np.minimum(tone, .88)
    back &= ~(pv < 130)
    tone = np.where(back, tone * np.interp(c[:, 1], [6.75, 7.0], [.74, .90]), tone)
    tone = np.clip((np.floor(np.clip(tone, 0, .999) * 8) + .5) / 8, 0, 1)
    lm = leaf_mat('dojo_leaf', LEAF_TONES, emit=.50, scale=1.2, tint=(.82, 1.06, 1.16), part=.50, rough=.30, thin=.35)
    kinds = [sprig('k%d' % i, lm, twig, i, n) for i, n in enumerate((9, 10, 8, 11, 7))]
    C.scatter('dojo_leaves', P, ax, rng.uniform(.8, 1.3, len(P)), tone, rng.integers(0, 5, len(P)), kinds, coll)
    foot(coll, G, rng, lm, bark, u_, seed, wood=[stem, great])
    # ---- the snow day
    sn = C.snow_mat('dojo_snow', .60, cool=True)
    snow = [C.snow_on_wood(sk, 'dojo_snow_wood', sn, coll, .30, seed, u=u_)]
    sky = C.sunlight(c, [((0, 0, 1), 1)], cell=.085, reach=7, dens=1.0)
    sel = np.array([may(np.array([c_ + [0, 0, r_[2]], c_ + [r_[0] * .8, 0, r_[2] * .5]]), C.dilate(near, 1)).all() for c_, r_ in pads])
    top = np.array([c_ + [0, 0, r_[2] * 1.15] for c_, r_ in pads])
    cover = C.sunlight(np.vstack([top, c]), [((0, 0, 1), 1)], cell=.12, reach=6, dens=.8)[:len(top)]
    k = np.where(sel & (cover > .07))[0]
    snow.append(caps('dojo_snow_caps', [(pads[i][0], pads[i][1], np.array([0, 0, 1.0]), lambda n_, c_: .24 * C.gnoise(n_ * 2.0 + c_ * 3, 7)) for i in k], sn, coll, seed, .034, 1.0, .14))
    for q in snow:
        q.hide_render = q.hide_viewport = True
    if log:
        print('cushions %d nodes %d sprigs %d snow %d' % (len(pads), len(sk.P), len(P), len(k)))
    return dict(coll=coll, vis=vis, snow=snow, box=DOJO_BOX, hid=np.zeros_like(vis), at=G, shots={
        'street': ((.9, .6, 1.75), (-4.3, 5.0, 3.5), 30), 'side': ((-.2, 10.2, 2.1), (-4.4, 4.9, 3.5), 30),
        'leaves': ((-2.05, 4.9, 3.5), (-3.75, 6.1, 3.72), 42), 'trunk': ((-2.3, 2.6, 1.35), (-4.4, 4.6, 1.15), 32)})


# =====================================================================================================================
# 2. the rhododendron behind the drinks machines
# =====================================================================================================================
MACH_ROOT = np.array([-6.45, 14.50, WALK])                                      # in the alley between the red house and the oden bar
MACH_BOX = (318, 380, 480, 565)
MACH_C, MACH_R = np.array([-5.60, 14.80, 3.45]), np.array([1.85, 1.15, 1.52])
EYE_C, EYE_R = np.array([-4.95, 14.80, 3.37]), np.array([1.33, .90, 1.54]) * .86  # the part of it that the painting shows
# the painted fans of leaves: column, row, radius in pixels; how wide their flowers are (0..1), how much light they get (0..1)
FANS = [(375, 453, 23, .9, .8), (427, 462, 23, 1, .85), (397, 488, 24, .95, .7), (400, 434, 18, .8, .9), (385, 414, 18, .75, .95), (431, 437, 17, 1, 1), (341, 430, 18, .8, .8), (343, 463, 20, .8, .6),
        (434, 496, 17, .7, .55), (452, 487, 11, .9, .85), (409, 414, 12, .6, 1), (403, 526, 20, .6, .25), (371, 524, 19, .5, .15), (348, 494, 20, .7, .25), (364, 423, 13, .7, .9), (452, 469, 11, .7, 1),
        (350, 416, 11, .6, .9), (420, 506, 15, .4, .3),
        (444, 449, 12, .8, 1), (451, 461, 11, .7, 1), (419, 423, 12, .7, 1), (438, 481, 14, .5, .7), (456, 478, 9, .9, 1)]
RHODO_TONES = [(0.0, '#03050a'), (.30, '#070911'), (.50, '#14131c'), (.68, '#282431'), (.82, '#40333f'), (.93, '#664455'), (1.0, '#96606e')]
PINKS = [(0.0, '#1c0c18'), (.28, '#4a2238'), (.50, '#7c3c54'), (.70, '#a8586e'), (.88, '#c87c88'), (1.0, '#e0a4a8')]


def dome(name, mat, twig, seed, R=.34, L=.118, w=.044):
    """a fan of broad leathery leaves round a truss, +Z outwards: rings that all point away from its middle, each over the
    next like tiles"""
    r = np.random.default_rng(seed)
    Vs, Ts, Ks, base = [], [], [], 0
    for k, n in enumerate((9, 14, 19, 24, 28, 30, 30, 0, 30, 34)):
        th = .10 + .205 * k if k < 7 else (.55, 1.0, 1.45)[k - 7]
        inn = 1.0 if k < 7 else .60                                              # (the last rings fill its heart)
        for i in range(n):
            a = 2 * np.pi * (i + .5 * (k % 2)) / n + r.normal(0, .08)
            t = th + r.normal(0, .05)
            o = np.array([math.sin(t) * math.cos(a), math.sin(t) * math.sin(a), math.cos(t)])
            e = np.array([math.cos(t) * math.cos(a), math.cos(t) * math.sin(a), -math.sin(t)])
            V, T = blade(L * r.uniform(.8, 1.2), w * r.uniform(.85, 1.15), r.uniform(.15, .45), r.uniform(.10, .38), 4, .85)
            V = turn_to(V, e + o * (r.uniform(.15, .5) + .11 * min(k, 6)), o + r.normal(0, .2, 3)) + o * R * inn * r.uniform(.90, 1.06) * [1, 1, .72] - [0, 0, R * .55 * inn]
            Vs.append(V)
            Ts.append(T + base)
            Ks.append(shades(len(V), 4, .05, r.uniform(.60, 1.0) * (1 if k < 7 else .35), .20))  # (dark where it goes under the ring above, pale at its tip)
            base += len(V)
    return C.mesh(name, np.vstack(Vs), [np.vstack(Ts)], [mat], {'kp': np.concatenate(Ks)}, smooth=False)


def rosette(name, mat, twig, seed, n=30, L=.118, w=.036):
    """a shoot's end, +Z along it: three whorls of long narrow leaves, spread in a star, the lowest hanging"""
    r = np.random.default_rng(seed)
    Vs, Ts, Ks, Ms, base = [], [], [], [], 0
    for i in range(n):
        q = i / n
        a = i * 2.39996 + r.normal(0, .12)
        el = (1.25 - 1.05 * q) * r.uniform(.85, 1.12) - .18                      # (the first ones rise, the last ones droop)
        V, T = blade(L * r.uniform(.78, 1.12) * (.72 + .38 * q), w * r.uniform(.85, 1.15), r.uniform(.2, .6), r.uniform(.12, .42), 4, 1.15)
        d = np.array([math.cos(a) * math.cos(el), math.sin(a) * math.cos(el), math.sin(el)])
        V = turn_to(V, d, np.array([-d[0], -d[1], 1.2]) + r.normal(0, .15, 3)) + np.array([0, 0, .05 - .07 * q])
        Vs.append(V)
        Ts.append(T + base)
        Ks.append(shades(len(V), 4, 0, r.uniform(.5, 1.0)))
        Ms.append(np.zeros(len(T), int))
        base += len(V)
    V, Q, _, _ = C.tube(np.array([(0, 0, -.06), (0, 0, 0), (0, 0, .05)]), np.array([.006, .006, .003]), 5)
    Vs.append(V)
    Ts.append(np.vstack([Q[:, :3], Q[:, [0, 2, 3]]]) + base)
    Ks.append(np.full(len(V), .2))
    Ms.append(np.ones(len(Q) * 2, int))
    return C.mesh(name, np.vstack(Vs), [np.vstack(Ts)], [mat, twig], {'kp': np.concatenate(Ks)}, smooth=False, face_mat=np.concatenate(Ms))


def bell(L=.055, seed=0):
    """one rhododendron flower, its mouth +Z: a tube that opens in five frilled lobes, long stamens"""
    r = np.random.default_rng(seed)
    V, T, K = [(0, 0, 0)], [], [.0]
    n = 25
    rows = ((.34, .17, .10), (.68, .32, .30), (.90, .56, .62), (1.0, .80, .95))
    for k, (z, q, t) in enumerate(rows):
        for i in range(n):
            a = 2 * np.pi * i / n
            s5 = abs(math.sin(2.5 * a))                                          # (0 in the notch between two lobes, 1 on a lobe)
            lobe = (1, 1, .84 + .18 * s5 ** .5, .62 + .42 * s5 ** .45)[k]
            m = L * q * lobe * (1 + (r.normal(0, .035) if k == 3 else 0))
            V.append((math.cos(a) * m, math.sin(a) * m, L * (z + (0, 0, .03 * s5, -.10 * s5 + r.normal(0, .025))[k])))
            K.append(t * (1 - .30 * (k > 1) * (s5 < .35)))
    for i in range(n):
        j = (i + 1) % n
        T.append((0, 1 + j, 1 + i))
        for k in range(3):
            a, b, c, d = 1 + k * n + i, 1 + k * n + j, 1 + (k + 1) * n + j, 1 + (k + 1) * n + i
            T += [(a, b, c), (a, c, d)]
    for i in range(4):
        a = r.uniform(0, 6.28)
        b, q = len(V), L * .22
        t = np.array([math.cos(a) * q, math.sin(a) * q, L * r.uniform(1.0, 1.2)])
        V += [(0, 0, L * .2), tuple(t - [L * .02, 0, 0]), tuple(t + [L * .02, 0, 0]), tuple(t + [0, 0, L * .07])]
        K += [.9, 1, 1, 1]
        T += [(b, b + 1, b + 2), (b + 1, b + 3, b + 2)]
    return np.array(V, float), np.array(T), np.array(K)


def truss(name, mat, green, seed, n=15, R=.080):
    """a dome of flowers on a shoot's end, loose at its edge, a few buds"""
    r = np.random.default_rng(seed)
    Vs, Ts, Ks, base = [], [], [], 0
    for i in range(n):
        q = (i + .5) / n
        th, ph = math.acos(1 - .96 * q) + r.normal(0, .09), i * 2.39996 + r.normal(0, .15)
        d = np.array([math.sin(th) * math.cos(ph), math.sin(th) * math.sin(ph), math.cos(th)])
        V, T, K = bell(.043 * r.uniform(.85, 1.15) * (.62 if r.uniform() < .15 else 1), seed * 41 + i)
        x = C.unit(np.cross(d, [.3, .7, .2]))
        V = V @ np.array([x, np.cross(d, x), d]) + d * R * (r.uniform(.60, .80) if r.uniform() < .66 else r.uniform(.85, 1.5)) * [1, 1, .7]
        Vs.append(V)
        Ts.append(T + base)
        Ks.append(np.clip(K * r.uniform(.75, 1.1), 0, 1))
        base += len(V)
    return C.mesh(name, np.vstack(Vs), [np.vstack(Ts)], [mat], {'kp': np.concatenate(Ks)}, smooth=False)


def machines_solid(P, m=0.0):
    """what stands round the alley, m metres thicker: the red house, the machines' lean-to, the oden bar with its eave and the
    little roof over the bench (read on oden.py and vending.py)"""
    x, y, z = P[:, 0], P[:, 1], P[:, 2]
    roof = 3.46 + 1.045 * np.where(x > -7.77, -4.88 - x, 2.89 - (-7.77 - x))
    return ((x < -5.42 + m) & (y < 13.80 + m)) | ((y < 13.60 + m) & (x < -4.38 + m) & (z < 2.52 + m)) | ((y > 15.18 - m) & (x < -5.27 + m) & (z < 3.02 + m)) \
        | ((y > 15.62 - m) & (x < -4.68 + m) & (z < roof + .06 + m)) | (z < .12)


def machines_mask():
    """the painted crown's outline (its left is behind the red house), its dark mass filled in"""
    p = kit.poster()
    yy, xx = np.mgrid[0:kit.H, 0:kit.W]
    right = np.interp(yy, [396, 399, 404, 411, 420, 430, 441, 452, 463, 472, 482, 492, 500, 506, 512, 520, 530, 540, 548, 556],
                      [352, 384, 398, 412, 428, 438, 447, 453, 458, 462, 462, 456, 446, 438, 426, 414, 399, 398, 398, 398], left=-1, right=-1)
    left = np.interp(yy, [396, 404, 410, 415], [372, 356, 342, 331], left=999, right=331)
    m = (xx <= right) & (xx >= left) & (yy <= 549) & ~((yy > 533) & (xx > 393))      # (the lantern hangs free, before it)
    edge = m & ~(C.dilate(~m, 4) == False)                                       # (at its edge, the painter's own teeth: what is dark there)
    lum = p @ np.array([.3, .59, .11])
    return m & (~edge | (lum < .34))


def machines_tree(seed=5, log=True, collection=None):
    rng = np.random.default_rng(seed)
    coll = C.target(collection, 'tree_machines')
    vis = machines_mask()
    yy, xx = np.mgrid[0:kit.H, 0:kit.W]
    hid = xx < 331                                                               # (behind the red house; everywhere else only the painted crown may show)
    near = C.dilate(vis, 1) | hid

    def free(P, m=0.0):
        return C.look(near, P, True) & ~machines_solid(P, m)

    def clear(q, ra):
        """a fan there touches no wall and no roof"""
        return not machines_solid(q + np.array([[0, 0, 0], [1, 0, 0], [-1, 0, 0], [0, 1, 0], [0, -1, 0], [0, 0, 1], [0, 0, -1], [.7, .7, 0], [-.7, .7, 0], [.7, -.7, 0], [-.7, -.7, 0]]) * ra * 1.15).any()
    u_ = 6.0
    G = MACH_ROOT
    sk = C.Skeleton()
    ids = []
    fork = G + [.02, 0, .55]
    tp = C.spline([G, G + [.03, .02, .28], fork], .07)
    ids = sk.chain(tp, -1, (.165, .12))
    lead, skirt = [], []
    for k in range(4):                                                           # it forks low: four crooked stems, each forking again twice
        a = k * 2 * np.pi / 4 + rng.uniform(-.35, .35)
        e = np.array([math.cos(a), math.sin(a), 0])
        h = (.55, .98, .74, 1.12)[k]
        knee = fork + e * (.34 + .12 * h) + [0, 0, h]
        m = C.spline([fork, fork + e * .24 + [0, 0, .36 * h], knee], .07)
        m[2:] += .05 * C.noise3(m[2:] * 2.0, 20 + k) + .018 * C.noise3(m[2:] * 7, 30 + k)
        q = sk.chain(m[1:], ids[-1], ((.070, .060, .066, .056)[k], .046))
        for w, (b, up_) in enumerate(((a - rng.uniform(.35, .6), 1.15), (a + rng.uniform(.3, .6), .80))):
            f = np.array([math.cos(b), math.sin(b), 0])
            o = sk.p[q[-1 - w]]
            tip = MACH_C + f * [1.35, .62, 0] * (.80 if w else .55) + [.25, 0, .55 if not w else .05]
            n_ = C.spline([o, np.r_[o[:2] * .78 + tip[:2] * .22, o[2] * .40 + tip[2] * .60], tip], .08)         # (they rise first, then lean out over the alley)
            n_[1:] += .05 * C.noise3(n_[1:] * 2.6, 40 + k * 2 + w) * np.minimum(1, np.arange(1, len(n_)) / 4)[:, None]
            g = sk.chain(n_[1:], q[-1 - w], (.040 - .006 * w, .014))
            lead += g[2:]
            t_ = g[len(g) // 2]                                                   # (a third fork, outwards: it carries the crown's skirt)
            b += rng.choice([-1, 1]) * rng.uniform(.5, .9)
            f = np.array([math.cos(b), math.sin(b), 0])
            tip = MACH_C + f * [1.35, .62, 0] * rng.uniform(.80, .98) + [0, 0, rng.uniform(-.85, -.45)]
            if not C.look(~C.dilate(~near, 12), tip[None], True)[0]:
                continue
            n_ = C.spline([sk.p[t_], sk.p[t_] * .5 + tip * .5 + [0, 0, .08], tip], .08)
            if not free(n_).all():
                continue
            lead += sk.chain(n_[1:], t_, (.024, .010))[1:]
            skirt.append(tip)
    # ---- the fans: those of the painting where it shows them, then others all round, of every size, some further out
    Fc, Fd, Fr, Ff, Fl = [], [], [], [], []
    o = np.array([0, 0, EYE])
    for x, y, rp, fl, li in FANS:
        v = np.array([(x - CX) / F, 1.0, (CY - y) / F])
        a, b = v / EYE_R, (o - EYE_C) / EYE_R
        A, B, Q = a @ a, a @ b, b @ b - 1
        q = o + v * ((-B - math.sqrt(max(B * B - A * Q, 0))) / A)
        d = C.unit((q - EYE_C) / EYE_R)
        Fc.append(q + C.unit(o - q) * .07)
        Fd.append(C.unit(d * .55 + C.unit(o - q) * .75 + [0, 0, .28]))           # (turned a little to the eye, as painted)
        Fr.append(rp * q[1] / F / .345)
        Ff.append(fl)
        Fl.append(li)
    painted_ = len(Fc)
    ang = np.linspace(0, 2 * np.pi, 12, endpoint=False)

    def fits(q, ra):
        """a fan of radius ra there stays inside the painted outline, and hides no painted one"""
        u, v = C.project(q[None])
        px = ra * F / q[1]
        k = np.c_[u + np.cos(ang) * px, v + np.sin(ang) * px]
        ij = np.clip(k[:, ::-1].astype(int), 0, [kit.H - 1, kit.W - 1])
        if not near[ij[:, 0], ij[:, 1]].all() or not clear(q, ra):
            return False
        return q[1] > MACH_C[1] - .25 or not any(math.hypot(u[0] - x, v[0] - y) < .95 * rp + .74 * px for x, y, rp, _, _ in FANS)
    for tip in skirt:
        ra = rng.uniform(.26, .36)
        if fits(tip, ra * .8):
            Fc.append(tip), Fd.append(C.unit(np.r_[(tip - MACH_C)[:2], .35])), Fr.append(ra / .36), Ff.append(rng.choice([0, .7])), Fl.append(.45)
    for ra_, n in ((.50, 900), (.38, 1500), (.27, 2200), (.20, 2500)):
        for _ in range(n):
            d = C.unit(rng.normal(size=3))
            if d[2] < -.74 + .45 * C.gnoise(d[None] * 2.3, 9)[0]:                # (its underside is uneven)
                continue
            ra = ra_ * rng.uniform(.88, 1.12)
            q = MACH_C + d * MACH_R * (.90 + (.11 if d[1] < -.2 else .42) * C.gnoise(d[None] * 1.5, 4)[0] + rng.uniform(-.05, .05)) - d * (ra - .36) * .6
            if min(np.linalg.norm(q - c) / (ra + .36 * rr) for c, rr in zip(Fc, Fr)) < .56 or not fits(q, ra * .58):
                continue
            Fc.append(q)
            Fd.append(C.unit(d + [0, 0, .18] + rng.normal(0, .10, 3)))
            Fr.append(ra / .36)
            Ff.append(rng.uniform(.6, 1) if rng.uniform() < (.78 if ra > .25 else .35) else 0)
            Fl.append(np.clip(.50 + .40 * d[2] + .22 * d[0], .10, 1))
    ball = len(Fc)
    # ---- the low boughs: stems of their own from the foot, each with its handful of fans, at every height, where the street hides them
    rb = np.random.default_rng(12)
    for j, (a, z, R_) in enumerate(((.15, 2.0, .45), (.9, 1.2, .55), (1.9, 2.0, .60), (2.7, 1.1, 1.0), (3.0, 1.9, 1.45), (3.4, 1.35, 1.30), (3.8, 2.3, 1.10), (4.5, 1.1, .50), (5.6, 1.5, .55))):
        e = np.array([math.cos(a), math.sin(a), 0])
        R_ *= 1.06
        tip = G + e * R_ + [0, 0, z]
        m = C.spline([G + e * .05 + [0, 0, .10], G + e * .24 * R_ + [0, 0, .36 * z], G + e * .62 * R_ + [0, 0, .80 * z], tip], .07)
        m[2:] += .05 * C.noise3(m[2:] * 2.2, 60 + j) + .018 * C.noise3(m[2:] * 7, 70 + j)
        if not free(m).all():
            continue
        sk.chain(m[1:], ids[1], (rb.uniform(.036, .052), .014))
        for q, ra in ((tip, .36), (tip + e * .22 + [0, 0, -.20], .28), (tip - e * .30 + [0, 0, .26], .32)):   # (each ends in its own fans)
            if fits(q, ra * .8):
                Fc.append(q), Fd.append(C.unit(e + [0, 0, .5])), Fr.append(ra / .36), Ff.append(rb.choice([0, .8])), Fl.append(.30 + .12 * z)
    for _ in range(5200):                                                       # one uneven skirt of fans from the crown down to the knees, open here and there on the stems
        a, z = rb.uniform(0, 2 * np.pi), rb.uniform(.62, 2.75)
        e = np.array([math.cos(a), math.sin(a), 0])
        lob = C.gnoise(np.array([[math.cos(a) * 1.5, math.sin(a) * 1.5, z * .55]]), 31)[0]
        if lob < .10 - .26 * (z - 1.5):                                        # (the lower, the more open)
            continue
        q = G * [1, 1, 0] + e * [1.1, .55, 0] * np.interp(z, [.6, 1.1, 1.8, 2.7], [1.05, 1.28, 1.42, 1.46]) * (.84 + .55 * lob) + [0, 0, z + WALK]
        ra = rb.choice([.24, .32, .42], p=[.35, .4, .25]) * rb.uniform(.9, 1.1)
        if not fits(q, ra * .8) or min(np.linalg.norm(q - c) / (ra + .36 * rr) for c, rr in zip(Fc, Fr)) < .60:
            continue
        Fc.append(q)
        Fd.append(C.unit(e + [0, 0, rb.uniform(.2, .8)] + rb.normal(0, .18, 3)))
        Fr.append(ra / .36)
        Ff.append(rb.uniform(.6, 1) if rb.uniform() < .55 else 0)
        Fl.append(np.clip(.30 + .12 * z + .2 * math.cos(a) * .8, .15, .75))
    Fc, Fd, Fr, Ff, Fl = (np.array(q) for q in (Fc, Fd, Fr, Ff, Fl))
    m = (np.linalg.norm((Fc - MACH_C) / MACH_R, axis=1) < 1.16) | (np.arange(len(Fc)) < painted_) | (np.arange(len(Fc)) >= ball)
    Fc, Fd, Fr, Ff, Fl = Fc[m], Fd[m], Fr[m], Ff[m], Fl[m]
    eye, ball_ = np.array([0, 0, 1.41]), C.unit(np.random.default_rng(3).normal(size=(160, 3)))

    def whole(q, r):
        return not machines_solid(np.vstack([q[None], q + ball_ * .47 * r, q + ball_ * .25 * r])).any()
    for i in range(len(Fc)):                                                     # a fan whose tips would enter a wall or a roof comes a little forward on its line of sight (the picture stays
        for k in range(61):                                                      # the same); if that is not enough, it is a smaller one
            s_ = 1 - .003 * min(k, 16)
            q, r = eye + (Fc[i] - eye) * s_, Fr[i] * s_ * .97 ** max(k - 16, 0)
            if whole(q, r):
                break
        Fc[i], Fr[i] = q, r
    m = np.array([whole(c, r) for c, r in zip(Fc, Fr)])
    Fc, Fd, Fr, Ff, Fl = Fc[m], Fd[m], Fr[m], Ff[m], Fl[m]
    fu, fv = C.project(Fc)
    low = (fv < 560) * np.clip((fv - 455) / 80, 0, 1) * np.clip((450 - fu) / 60, 0, 1) * (Fc[:, 1] < MACH_C[1])
    Fl = Fl * (1 - .75 * low)                                                    # (the painting sinks in the dark towards its lower left)
    # ---- small stars between and behind them, in the dark
    S, D_ = [], []
    inner = ~C.dilate(~near, 4)
    for i in range(2600):
        d = C.unit(rng.normal(size=3))
        if d[2] < -.66 + .35 * C.gnoise(d[None] * 2.3, 9)[0]:
            continue
        q = MACH_C + d * MACH_R * rng.uniform(.20, .84)
        if C.look(inner, q[None], True)[0] and clear(q, .13):
            S.append(q)
            D_.append(d)
    S, D_ = np.array(S), np.array(D_)
    m = np.array([np.linalg.norm(Fc - s_ - d_ * .10, axis=1).min() for s_, d_ in zip(S, D_)]) < .46      # (none alone, away from the fans)
    S, D_ = S[m], D_[m]
    fixed = len(sk.p)
    ends = np.vstack([Fc - Fd * .16, S - D_ * .05])
    sk.grow(ends, step=.07, kill=.05, reach=2.5, gnarl=.45, scale=3.5, pull=(0, 0, .05), rng=rng, allowed=lambda p: free(p, .03))
    for s_, d in zip(ends, np.vstack([Fd, D_])):                                 # (every shoot is joined to its wood)
        sk.chain([s_ + d * .05, s_ + d * .10], sk.nearest(s_), 0)
    sk.finish(tip=.005, power=2.3, smooth=1, fixed=fixed)
    bark = C.bark_mat('rhodo_bark', dark='#3a2c34', light='#8a7280', moss=.7, cracked=.6, high=((.4, .38, .45), 1.4, 2.6))
    twig = C.bark_mat('rhodo_twig', dark='#1a1418', light='#352a30', twig=True)
    nt = len(ids)
    sk.chains = [c_[max(0, nt - 3):] if c_[0] == 0 else c_ for c_ in sk.chains]
    _, great = C.skin(sk, 'rhodo_wood', [bark, twig], coll, seed=seed, u=u_, great=.20)
    up = np.array([0, 0, 1.0])
    stem = C.trunk(sk, np.vstack([tp, tp[-1] + np.outer([.05, .09, .13], up)]), np.r_[np.linspace(.16, .125, len(tp)), .11, .07, .01], 'rhodo_stem', bark, coll, seed=seed, ground=WALK,
                   u=u_, lobes=6, flare=1.0, burls=3)
    lm = leaf_mat('rhodo_leaf', RHODO_TONES, emit=.72, scale=1.2, rough=.38, tint=(.92, .95, 1.08), part=.50, fan=.24)
    C.scatter('rhodo_cushions', Fc, Fd, Fr, .20 + .50 * Fl, rng.integers(0, 4, len(Fc)), [dome('do%d' % i, lm, twig, i) for i in range(4)], coll)
    k = np.repeat(np.arange(len(Fc)), 4)                                         # (and under every fan, so that none is hollow)
    S = np.vstack([S, Fc[k] - Fd[k] * (.13 * Fr[k])[:, None] + rng.normal(0, .085, (len(k), 3)) * Fr[k][:, None]])
    D_ = np.vstack([D_, C.unit(Fd[k] + rng.normal(0, .55, (len(k), 3)))])
    m = free(S + D_ * .06, .12) & ((np.array([(((s_ - MACH_C) / MACH_R) ** 2).sum() for s_ in S]) < .80) | (S[:, 2] < 2.3))
    S, D_ = S[m], D_[m]
    D_ = C.unit(D_ * .6 + [0, 0, .5])
    C.scatter('rhodo_leaves', S, C.unit(D_ + [0, 0, .2] + rng.normal(0, .15, D_.shape)), rng.uniform(.85, 1.2, len(S)), np.clip(rng.uniform(.10, .30, len(S)) + .14 * D_[:, 2], .04, .5), rng.integers(0, 5, len(S)),
              [rosette('ro%d' % i, lm, twig, i, n_) for i, n_ in enumerate((26, 22, 28, 20, 24))], coll)
    # ---- the flowers, ragged, wider than high, and loose ones that trail off over the leaves
    pm = leaf_mat('rhodo_flower', PINKS, emit=.36, scale=.58, rough=.55, thin=.4, tint=(.85, 1, 1.15), part=.62)
    f = np.where(Ff > 0)[0]
    top = Fc[f] + Fd[f] * (.075 * Fr[f])[:, None]
    sz = np.clip(Ff[f] * Fr[f], .35, 1.1)[:, None] * np.c_[rng.uniform(1.0, 1.5, len(f)), rng.uniform(.8, 1.2, len(f)), rng.uniform(.55, .8, len(f))] * .98
    ft = np.clip(.10 + .52 * Fl[f] + rng.normal(0, .04, len(f)), .05, 1)
    C.scatter('rhodo_flowers', top, Fd[f], sz, ft, rng.integers(0, 6, len(f)), [truss('tr%d' % i, pm, twig, i, n_) for i, n_ in enumerate((32, 36, 29, 34, 26, 38))], coll, spin=rng.normal(0, .35, len(f)))
    k = np.repeat(f, rng.poisson(6 * Ff[f] + .5))
    off = C.unit(np.cross(Fd[k], rng.normal(size=(len(k), 3)))) * rng.uniform(.34, .80, len(k))[:, None]
    th = np.linalg.norm(off, axis=1)
    n_ = C.unit(Fd[k] * np.cos(th)[:, None] + C.unit(off) * np.sin(th)[:, None])
    sp = Fc[k] + (n_ * .36 - Fd[k] * (.36 * .28 * np.cos(th) + .187)[:, None]) * Fr[k][:, None] + n_ * .035
    e = rng.choice(np.where(Fd[:, 0] * .8 + Fd[:, 2] * .6 > .42)[0], 90)         # (many small ones on the side of the last light)
    w = C.unit(Fd[e] + .75 * rng.normal(size=(90, 3)) + [.35, 0, .2])
    sp = np.vstack([sp, Fc[e] + (w * .36 - Fd[e] * (.36 * .28 * (w * Fd[e]).sum(1) + .187)[:, None]) * Fr[e][:, None] + w * .03])
    k, n_ = np.r_[k, e], np.vstack([n_, w])
    m = free(sp, .03)
    C.scatter('rhodo_singles', sp[m], C.unit(n_[m] + rng.normal(0, .25, (m.sum(), 3))), rng.uniform(.7, 1.15, m.sum()), np.clip(.05 + .52 * Fl[k[m]] + rng.normal(0, .1, m.sum()), .05, 1),
              rng.integers(0, 3, m.sum()), [truss('si%d' % i, pm, twig, 20 + i, n_i, .045) for i, n_i in enumerate((1, 1, 2))], coll)
    foot(coll, G, rng, lm, bark, u_, seed, 1.0, name='rhodo', petals=pm, wood=[stem, great], room=(-8.6, -4.6, 13.9, 15.1))
    # ---- the snow day: a cap on each star that looks up
    sn = C.snow_mat('rhodo_snow', .56, cool=True)
    snow = [C.snow_on_wood(sk, 'rhodo_snow_wood', sn, coll, .26, seed, u=u_)]
    top = Fc + [0, 0, .42] * Fr[:, None]                                        # (a smooth bow of snow over the brow of every fan)
    cover = C.sunlight(np.vstack([top, Fc + [0, 0, .1]]), [((0, 0, 1), 1)], cell=.16, reach=6, dens=.8)[:len(top)]
    k = np.where(((cover > .50) | ((np.arange(len(Fc)) < painted_) & (Fl > .4))) & C.look(C.dilate(near, 2), Fc + [0, 0, .30] * Fr[:, None], True) & C.look(near, Fc + [.26, 0, .1] * Fr[:, None], True))[0]
    snow.append(caps('rhodo_snow_caps', [(Fc[i] - Fd[i] * .187 * Fr[i], np.array([.375, .375, .31]) * Fr[i], C.unit([0, .30, 1.0] + .25 * Fd[i]), lambda n_, c_: .05 * C.gnoise(n_ * 2.5 + c_ * 3, 7)) for i in k],
                     sn, coll, seed, .028, .80))
    for w in snow:
        w.hide_render = w.hide_viewport = True
    if log:
        print('fans %d in flower %d stars %d nodes %d' % (len(Fc), len(f), len(S), len(sk.P)))
    return dict(coll=coll, vis=vis, snow=snow, box=MACH_BOX, hid=hid, at=G, shots={
        'street': ((-1.2, 9.6, 1.75), (-5.7, 14.8, 2.6), 36), 'side': ((-1.2, 19.4, 2.0), (-5.7, 14.8, 2.5), 36),
        'leaves': ((-3.1, 12.3, 3.5), (-4.8, 14.4, 3.55), 50), 'trunk': ((-4.3, 12.0, 1.2), (-6.4, 14.5, 1.1), 40)})


def foot(coll, G, rng, lm, bark, u_, seed, w=1.15, name='dojo', petals=None, wood=(), room=(-5.5, -2.9, -99, 99)):
    """its pit in the sidewalk: a stone kerb, earth, roots that lift it, grass, fallen leaves"""
    b = kit.Build('pit', seed)
    st = kit.stone('#6a6474')
    h, x, y, z = w / 2, G[0], G[1], G[2]
    for a in range(4):
        for s in (-1, 1):
            o, t = h + .05, s * (h / 2 + .03)
            q = [(x + t, y - o), (x + o, y + t), (x + t, y + o), (x - o, y + t)][a]
            dx, dy = ((h / 2 + .02, .05), (.05, h / 2 + .02))[a % 2]
            e = rng.uniform(-.006, .006)
            b.box(q[0] - dx, q[0] + dx, q[1] - dy, q[1] + dy, z - .04, z + .055 + e, st, .012)
    ob = b.done(coll=coll)
    ob.name = name + '_pit'
    zf = lambda p: z + .035 + .05 * np.exp(-np.linalg.norm(p - G[:2], axis=1) ** 2 / .12) + .012 * C.gnoise(np.c_[p * 9, p[:, :1] * 0], 3)
    n = 40
    g = np.linspace(-h, h, n)
    X, Y = np.meshgrid(x + g, y + g)
    p = np.c_[X.ravel(), Y.ravel()]
    i, j = np.meshgrid(np.arange(n - 1), np.arange(n - 1), indexing='ij')
    Q = np.stack([i * n + j, i * n + j + 1, (i + 1) * n + j + 1, (i + 1) * n + j], -1).reshape(-1, 4)
    earth = kit.surface('pit_earth', kit.hexcol('#3a2e30'), grain='blotch', vary=.5, rough=.9, bump=.8, wear=0, grime=0, streaks=0, splash=0, scale=3)
    C.mesh(name + '_earth', np.c_[p, zf(p)], [Q], [earth], coll=coll)
    rt = C.roots(name + '_roots', G + [0, 0, .03], .19, bark, coll, n=8, reach=.42, seed=seed, lift=.02, u=u_)
    C.fuse([o for o in wood if o] + [rt], name + '_trunk', bark, coll, .055 / u_, 6, .018 / u_, seed, u_)
    p = G[:2] + rng.uniform(-h + .03, h - .03, (150, 2))
    p = p[np.linalg.norm(p - G[:2], axis=1) > .26]
    C.scatter(name + '_grass', np.c_[p, zf(p) - .005], np.c_[rng.normal(0, .2, (len(p), 2)), np.ones(len(p))], rng.uniform(.25, .7, len(p)), rng.uniform(size=len(p)),
              rng.integers(0, 3, len(p)), [C.grass(name + 'g%d' % i, kit.leaf('#46543a'), i) for i in range(3)], coll)
    a, d = rng.uniform(0, 2 * np.pi, 420), .2 + 2.0 * rng.beta(1.3, 2.4, 420)
    p = G[:2] + np.c_[np.cos(a) * d, np.sin(a) * d]
    p = p[(p[:, 0] > room[0]) & (p[:, 0] < room[1]) & (p[:, 1] > room[2]) & (p[:, 1] < room[3])]
    inp = np.abs(p - G[:2]).max(1)
    zz = np.where(inp < h, zf(p), np.where(inp < h + .1, z + .062, z + .004))
    C.scatter(name + '_fallen', np.c_[p, zz], np.c_[rng.normal(0, .15, (len(p), 2)), np.ones(len(p))], rng.uniform(.7, 1.1, len(p)), rng.uniform(.3, .9, len(p)),
              np.zeros(len(p), int), [light_leaf(name + 'f', lm)], coll)
    if petals:                                                                  # (the flowers it has dropped)
        a, d = rng.uniform(0, 2 * np.pi, 130), .25 + 1.7 * rng.beta(1.3, 2.2, 130)
        p = G[:2] + np.c_[np.cos(a) * d, np.sin(a) * d * (.35 if room[2] > 0 else 1)]
        inp = np.abs(p - G[:2]).max(1)
        C.scatter(name + '_petals', np.c_[p, np.where(inp < h, zf(p), np.where(inp < h + .1, z + .062, z + .004)) + .012], C.unit(rng.normal(size=(130, 3)) * [.28, .28, 0] + np.c_[np.zeros((130, 2)), rng.choice([-1, 1], 130)]), rng.uniform(.7, 1, 130),
                  rng.uniform(.3, .85, 130), rng.integers(0, 2, 130), [truss(name + 'q%d' % i, petals, None, 60 + i, 1, .0) for i in range(2)], coll)


def proofs(t, out, only, preview):
    os.makedirs(out, exist_ok=True)
    o = lambda n: os.path.join(out, n + '.png')
    k = .6 if preview else 1.0
    x0, y0, x1, y1 = t['box']
    sc = bpy.context.scene
    sc.cycles.filter_width = 1.0
    frame = (max(0, x0 - 2), max(0, y0 - 2), x1 + 2, y1 + 2)
    if {'quick', 'front'} & set(only):
        cut = C.tree_alpha(o('_a'), 110 if 'front' in only else 40, True)        # (the tree alone, without any sky behind it)
        a = cut[..., 3]
        os.remove(o('_a'))
        seen = np.zeros_like(t['vis'])
        seen[y0:y1, x0:x1] = True
        seen &= ~t['hid']
        m, v = (a > .5) & seen, t['vis'] & seen
        print('overlap with the painted crown: %.3f' % ((m & v).sum() / (m | v).sum()))
    extra = t['stage']()
    std = {'close', 'back', 'views'} & set(only)
    if std:
        kit.render_proofs(t['coll'], out, t['box'], preview=preview, only=std)
    if {'quick', 'front'} & set(only):
        if 'front' not in only:
            C.fine(o('front'), 90, frame)
        else:
            C.fine(o('front'))
        im, po = kit.read_png(o('front')), kit.poster()
        q = v & m
        for nm, p in (('render', im[q]), ('poster', po[q])):
            p = p[np.argsort(p @ (.3, .59, .11))] * 255
            print(nm, ' '.join('(%3.0f %3.0f %3.0f)' % tuple(p[int(len(p) * f) - 40:int(len(p) * f) + 40].mean(0)) for f in (.05, .2, .4, .6, .8, .95)))
        C.pair(o('front'), t['box'], o('compare'), 3)
        # in its place: the painting, its own tree taken out (painted over with what is next to it), the rendered one put in
        b = (slice(y0, y1), slice(x0, x1))
        bg = po.copy()
        hole = C.dilate(t['vis'], 1)
        ys, xs = np.where(hole & seen)
        wy, wx = np.where(~C.dilate(hole, 1) & seen & C.dilate(hole, 30))       # (each pixel takes the nearest one that is not the tree's)
        for i in range(0, len(ys), 1500):
            j = ((ys[i:i + 1500, None] - wy[None]) ** 2 + (xs[i:i + 1500, None] - wx[None]) ** 2).argmin(1)
            bg[ys[i:i + 1500], xs[i:i + 1500]] = po[wy[j], wx[j]]
        al = a[..., None] * ~t['hid'][..., None]
        bg = bg * (1 - al) + cut[..., :3] * al
        kit.write_png(o('in_place'), np.concatenate([bg[b], np.ones((y1 - y0, 4, 3), np.float32), po[b]], 1).repeat(3, 0).repeat(3, 1))
    for n, (e, g, l) in t['shots'].items():
        if n in only:
            kit.shot(o(n), kit.view_camera(e, g, l), (1200, 1000), k, preview=preview)
    if 'snow' in only or 'snow_near' in only:
        for q in t['snow']:
            q.hide_render = q.hide_viewport = False
        if 'snow' in only:
            C.fine(o('_s'), 90 if preview else 160, frame)
            im, po = kit.read_png(o('_s')), C.snow_poster()
            os.remove(o('_s'))
            b = (slice(y0, y1), slice(x0, x1))
            kit.write_png(o('snow'), np.concatenate([im[b], np.ones((y1 - y0, 4, 3), np.float32), po[b]], 1).repeat(3, 0).repeat(3, 1))
        if 'snow_near' in only:
            e, g, l = t['shots']['street']
            kit.shot(o('snow_near'), kit.view_camera(e, g, l), (1200, 1000), k, preview=preview)
        for q in t['snow']:
            q.hide_render = q.hide_viewport = True
    for q in extra:
        bpy.data.objects.remove(q)


def build(collection=None):
    """the street's contract: the two trees and their hidden *_snow_* objects, put in `collection` and nowhere else"""
    return [dojo_tree(collection=collection), machines_tree(collection=collection)]


def in_street(t, out, parts, box=(325, 380, 525, 700), k=4):
    """the tree with its neighbours' own scripts (paths of oden.py, vending.py) in the scene, beside the painting"""
    import importlib.util
    for p in parts:
        sys.path.insert(0, os.path.dirname(p))
        sp = importlib.util.spec_from_file_location(os.path.basename(p)[:-3], p)
        m = importlib.util.module_from_spec(sp)
        sp.loader.exec_module(m)
        c = bpy.data.collections.new(sp.name)
        bpy.context.scene.collection.children.link(c)
        m.build(c)
        sys.path.pop(0)
    os.makedirs(out, exist_ok=True)
    f = os.path.join(out, 'in_street.png')
    C.fine(f, 140, box)
    C.pair(f, box, f, k)


def dojo_stage():
    """the sidewalk and the road under it, for the proofs"""
    return [kit.paving(9, 2.65, at=(-kit.KERB, 4.9, 0), face='+X', name='paving'), kit.road(70, 70, wet=0, puddles=0, at=(-4, 5, 0))]


def machines_stage():
    return [kit.paving(6, 5.2, at=(-kit.KERB, 14.5, 0), face='+X', name='paving'), kit.road(70, 70, wet=0, puddles=0, at=(-5, 14.5, 0))]


if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    val = lambda f, d=None: a[a.index(f) + 1] if f in a else d
    kit.new_scene()
    kit.painting_camera()
    kit.evening_light()
    which = val('--tree', 'dojo')
    if '--glb' in a:                                                             # assets/world_parts/trees_left.glb: the two trees and their snow
        T = [dojo_tree(), machines_tree()]
        wood = ((.030, .024, .034), .85, 0, None)
        col = {k + '_' + n: v for k in ('dojo', 'rhodo') for n, v in (('twig', wood), ('bark', ((.09, .07, .09), .85, 0, None)), ('snow', C.SNOW_WEB))}
        col.update({'dojo_leaf': C.web(LEAF_TONES, .55, .4), 'rhodo_leaf': C.web(RHODO_TONES, .55, .4), 'rhodo_flower': C.web(PINKS, .6, .35), 'kit_leaf': ((.05, .07, .035), .7, 0, None),
                    'kit_pit_earth': ((.035, .024, .026), .95, 0, None), 'kit_stone': ((.12, .11, .14), .8, 0, None)})
        C.write_glb(os.path.join(kit.ASSETS, 'world_parts', 'trees_left.glb'), [o for t in T for o in t['coll'].all_objects if o.type == 'MESH'], col)
        sys.exit()
    T = dojo_tree() if which == 'dojo' else machines_tree()
    T['stage'] = dojo_stage if which == 'dojo' else machines_stage
    if '--with' in a:
        in_street(T, val('--out', os.path.join(HERE, 'proofs', 'trees_left', which)), val('--with').split(','))
        sys.exit()
    proofs(T, val('--out', os.path.join(HERE, 'proofs', 'trees_left', which)), val('--only', 'front,close,back,views,street,side,leaves,trunk,snow,snow_near').split(','), '--preview' in a)
