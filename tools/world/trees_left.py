"""The two trees of the street's left side, whole (Blender 5.3): the big dark evergreen on the sidewalk before the dojo, its
trunk out of the painted frame, and the rhododendron in flower behind the drinks machines.

    blender -b --factory-startup -P tools/world/trees_left.py -- --tree dojo|machines [--preview] [--only front,...] [--out DIR] [--glb]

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


def leaf_mat(name, tones, tint=(1, 1, 1), emit=.5, rough=.42, thin=.25, scale=1.0, part=.26):
    """foliage in flat touches: each sprig one tone (its 'tone'), each leaf a little apart (its 'kp' 0..1), a midrib"""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.node_tree.nodes.clear()
    g = kit.Nodes(m.node_tree)
    tone = g.n('ShaderNodeAttribute', attribute_name='tone', attribute_type='INSTANCER').outputs['Fac']
    kp = g.n('ShaderNodeAttribute', attribute_name='kp').outputs['Fac']
    t = g.m('ADD', tone, g.m('MULTIPLY', g.m('SUBTRACT', kp, .5), part), clamp=True)
    c = g.ramp(t, [(p, kit.hexcol(h)) for p, h in tones])
    col = g.mix(1.0, c, tuple(scale * v for v in tint), 'MULTIPLY')
    b = g.n('ShaderNodeBsdfPrincipled', {'Base Color': col, 'Roughness': rough, 'Specular IOR Level': .35})
    tr = g.n('ShaderNodeBsdfTranslucent', {'Color': col})
    mx = g.n('ShaderNodeMixShader', {0: thin, 1: b.outputs[0], 2: tr.outputs[0]})
    em = g.n('ShaderNodeEmission', {'Color': c, 'Strength': emit})
    ad = g.n('ShaderNodeAddShader', {0: mx.outputs[0], 1: em.outputs[0]})
    m.cycles.emission_sampling = 'NONE'
    g.nt.links.new(ad.outputs[0], g.n('ShaderNodeOutputMaterial').inputs[0])
    return m


def blade(L, w, fold=.25, droop=.15, seg=3, point=1.0):
    """one leaf along +X from the origin, its face +Z: folded on its midrib, pointed, drooping. (vertices, triangles)"""
    V, T = [], []
    t = np.linspace(0, 1, seg + 2)
    for i, x in enumerate(t):
        h = w * .5 * (math.sin(math.pi * x ** (.72 * point)) ** .85 if 0 < x < 1 else 0)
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


def sprig(name, mat, twig, seed, n=8, L=.030, w=.0245, stem=.042):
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
        V, T = blade(L * r.uniform(.7, 1.15), w * r.uniform(.85, 1.1), r.uniform(.1, .5), r.uniform(.05, .35), 2)
        V = turn_to(V, d, np.array([-d[0] * .6, -d[1] * .6, 1.0]) + r.normal(0, .25, 3)) + np.array([0, 0, h]) + d * .006
        add(V, T, np.clip(r.uniform(.1, .9) + shades(len(V), 2, 0, 0, .14) - .04, 0, 1))
    q = np.array([(math.cos(a) * .0022, math.sin(a) * .0022, 0) for a in (0, 2.1, 4.2)])
    add(np.vstack([q, q * .5 + [0, 0, stem]]), np.array([(a, (a + 1) % 3, a + 3) for a in range(3)] + [((a + 1) % 3, (a + 1) % 3 + 3, a + 3) for a in range(3)]), .2, 1)
    return C.mesh(name, np.vstack(Vs), [np.vstack(Ts)], [mat, twig], {'kp': np.concatenate(Ks)}, smooth=False, face_mat=np.concatenate(Ms))


def light_leaf(name, mat, L=.055, w=.029, seed=0):
    """a fallen leaf"""
    V, T = blade(L, w, .3, -.25, 2)
    V = V - [L / 2, 0, 0]
    V[:, 2] += .003 - V[:, 2].min()
    return C.mesh(name, V, [T], [mat], {'kp': np.full(len(V), .5)}, smooth=False)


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
DOJO_ROOT = np.array([-4.42, 4.55, WALK])
DOJO_BOX = (0, 0, 250, 490)
# the painted cushions of leaves: column, row, half width, half height in pixels; metres ahead
CUSHIONS = [(28, 66, 40, 30, 6.0), (101, 94, 31, 25, 6.6), (62, 112, 28, 17, 6.5), (24, 132, 38, 17, 5.9), (36, 170, 47, 28, 6.0), (114, 172, 32, 27, 6.5), (150, 180, 31, 27, 6.7), (92, 204, 28, 20, 6.4),
            (186, 218, 26, 28, 7.0), (26, 246, 40, 28, 5.8), (74, 244, 36, 30, 6.05), (142, 262, 36, 30, 6.5), (207, 262, 24, 30, 7.0), (168, 304, 36, 30, 6.7), (212, 306, 20, 26, 7.0), (36, 326, 40, 29, 5.6), (76, 344, 38, 31, 5.85),
            (128, 358, 38, 28, 6.2), (203, 366, 29, 32, 6.8), (170, 396, 34, 24, 6.5), (86, 420, 36, 29, 5.8), (126, 428, 38, 29, 6.05), (28, 412, 38, 28, 5.5), (200, 424, 26, 26, 6.6), (158, 446, 34, 16, 6.3), (40, 452, 44, 17, 5.6)]
LEAF_TONES = [(0.0, '#020406'), (.26, '#05080e'), (.42, '#0c0f1e'), (.58, '#1b1b38'), (.74, '#2d2850'), (.86, '#40325e'), (.94, '#5f4066'), (1.0, '#8a5a78')]
LEADERS = [[(-4.35, 5.5, 2.8), (-4.62, 6.5, 3.5), (-4.72, 7.1, 4.6)], [(-4.6, 5.0, 3.0), (-4.95, 5.2, 4.2), (-4.7, 5.5, 5.8)],
           [(-4.0, 4.2, 2.8), (-3.5, 4.0, 3.6), (-3.3, 4.2, 4.6)], [(-4.7, 3.9, 2.9), (-5.0, 3.2, 3.9), (-5.2, 3.0, 5.0)]]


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


def dojo_tree(seed=3, log=True):
    rng = np.random.default_rng(seed)
    coll = bpy.data.collections.new('tree_dojo')
    bpy.context.scene.collection.children.link(coll)
    vis = dojo_mask()
    near = C.dilate(vis, 1)

    def may(P, m=near):
        u, v = C.project(P)
        inside = (u >= -1) & (u < kit.W) & (v >= 0) & (v < kit.H)
        above = (v < 12) & (u > 34 + .6 * np.maximum(0, -v))                                              # (over the frame the outline goes on leaning left)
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
    # the rest of the crown: cushions over an ellipsoid that the frame and the dojo cut
    n, tries = 0, 0
    c0, rr = np.array([-4.10, 5.15, 4.45]), np.array([2.0, 2.85, 2.1])
    while n < 170 and tries < 9000:
        tries += 1
        d = C.unit(rng.normal(size=3))
        if d[2] < -.80:
            continue
        c = c0 + d * rr * (rng.uniform(.12, .62) if n % 3 == 0 else rng.uniform(.68, 1.0)) * (1 + .15 * C.gnoise(d * 1.7, 8))
        pu, pv = C.project(c[None])
        w = rng.uniform(.38, .62) if rng.uniform() < .6 else rng.uniform(.22, .36)
        if (pu[0] + 1.25 * w * F / c[1] > 0 and pv[0] > -60 and c[1] < 7.2) or c[2] < 2.6 or c[1] > 7.75 or not may(c[None])[0] or min(np.linalg.norm((c - q[0]) / [1, 1, .62]) for q in pads) < .40:
            continue
        pads.append((c, np.array([w, w, w * rng.uniform(.52, .7)])))
        n += 1
    A = []
    for Y in np.arange(4.6, 7.5, .36):                                           # (the seam along the frame's edge: one crown, not two)
        for Z in np.arange(2.95, 6.3, .42):
            e = ((Y - 5.9) / 1.75) ** 2 + ((Z - 4.55) / 1.85) ** 2
            if e < 1 + .2 * C.gnoise(np.array([[Y * 1.3, Z * 1.3, 0]]), 6)[0]:
                w = rng.uniform(.27, .36)
                c = np.array([-CX / F * Y - 1.12 * w - rng.uniform(.02, .12), Y + rng.normal(0, .08), Z + rng.normal(0, .08)])
                if c[0] > -5.35 or c[1] < 3.7:
                    pads.append((c, np.array([w, w, w * .66])))
    for L in LEADERS:                                                            # (no limb bare beyond the fork)
        for q in C.spline(L, .5)[2:]:
            c = np.array(q) + rng.normal(0, .16, 3) + [0, 0, .12]
            if may(c[None])[0]:
                pads.append((c, np.array([.42, .42, .27])))
    drawn = [tuple(q[0]) for q in pads[:len(CUSHIONS)]]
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
    for c_, r_, k_ in zip(Pc, Pr, [tuple(q[0]) in drawn for q in pads]):         # every cushion a dome of shoots, close like tiles
        n_ = C.unit(rng.normal(size=(int((6200 if k_ else 3000) * r_[0] * r_[0]), 3)))
        n_ = n_[n_[:, 2] > -.45 + .25 * C.gnoise(n_ * 2 + c_, 3)]
        rag = 1 + .13 * C.gnoise(n_ * 2.2 + c_ * 3, 7) + .05 * C.gnoise(n_ * 6 + c_, 8)
        P = np.vstack([P, c_ + n_ * r_ * (rag * rng.uniform(.84, 1.0, len(n_)))[:, None]])
        ax = np.vstack([ax, C.unit(n_ / r_ * r_.min() + [0, 0, .25] + rng.normal(0, .22, n_.shape))])
    c = P + ax * .030
    ok = may(c, vis)
    P, ax, c = P[ok], ax[ok], c[ok]
    ci = np.concatenate([(((c[i:i + 3000, None] - Pc[None]) / Pr[None]) ** 2).sum(2).argmin(1) for i in range(0, len(c), 3000)])
    own = (c - Pc[ci]) / Pr[ci]                                                  # (where it is in its cushion)
    lit = C.sunlight(c, [((-.1, -.35, 1.0), 1.0), ((.55, -.75, .45), .55), ((.75, .5, .4), .35)], cell=.085, reach=7, dens=.55)
    q = np.argsort(np.argsort(lit)) / len(lit)
    up_ = own @ C.unit(np.array([.34, -.30, .89]))                               # (every cushion: its crest in the last light, then down to black)
    up_ = up_ / np.maximum(np.linalg.norm(own, axis=1), .55) + .10 * C.gnoise(c * 6, 41)
    cap = np.clip((up_ + .18) / .95, 0, 1)
    crest = np.clip((up_ - .80) / .16, 0, 1) * np.clip(1.6 * q - .2, 0, 1)
    tone = .14 + cap ** 1.1 * (.46 + .14 * q) + .17 * crest + rng.normal(0, .045, len(c))
    # from the painting's eye, only the painted cushions catch the light: what shows between them is nearly black
    mine = np.array([tuple(q[0]) in drawn for q in pads])[ci]
    pu, pv = C.project(c)
    seen = (pu > -6) & (pv > 0)
    back = seen & (c[:, 1] < 7.3) & (~mine | (np.linalg.norm(own, axis=1) > 1.28))
    tone = np.where(back, tone * np.interp(c[:, 1], [6.75, 7.0], [.34, .80]), tone)
    tone = np.clip((np.floor(np.clip(tone, 0, .999) * 8) + .5) / 8, 0, 1)
    lm = leaf_mat('dojo_leaf', LEAF_TONES, emit=.50, scale=1.2, tint=(.82, 1.04, 1.06), part=.42)
    kinds = [sprig('k%d' % i, lm, twig, i, n) for i, n in enumerate((8, 9, 7, 10, 7))]
    C.scatter('dojo_leaves', P, ax, rng.uniform(.8, 1.3, len(P)), tone, rng.integers(0, 5, len(P)), kinds, coll)
    foot(coll, G, rng, lm, bark, u_, seed, wood=[stem, great])
    # ---- the snow day
    sn = C.snow_mat('dojo_snow')
    snow = [C.snow_on_wood(sk, 'dojo_snow_wood', sn, coll, .30, seed, u=u_)]
    sky = C.sunlight(c, [((0, 0, 1), 1)], cell=.085, reach=7, dens=1.0)
    T_, N_ = [], []
    for m_, (c_, r_) in enumerate(pads):                                         # a thick quilt draped on each cushion's crest, scalloped at its edge
        n_ = C.unit(rng.normal(size=(int(5200 * r_[0] * r_[0]), 3)))
        e_ = n_ @ C.unit(np.array([.12, -.10, 1.0]))
        n_ = n_[e_ > .50 + .20 * C.gnoise(n_ * 2.0 + c_, 3) + .10 * C.gnoise(n_ * 6.5 + c_, 4)]
        T_.append(c_ + n_ * r_ * (1.03 + .10 * n_[:, 2:] ** 3))
        N_.append(n_)
    T_, N_ = np.vstack(T_), np.vstack(N_)
    cover = C.sunlight(np.vstack([T_, c]), [((0, 0, 1), 1)], cell=.12, reach=6, dens=.8)[:len(T_)]
    k = np.where((cover > .30) & C.look(C.dilate(vis, 3), T_, True) & may(T_, C.dilate(near, 3)))[0]
    snow.append(C.scatter('dojo_snow_leaves', T_[k], C.unit(N_[k] + [0, 0, .6]), rng.uniform(.75, 1.3, len(k)), np.ones(len(k)), rng.integers(0, 5, len(k)),
                          [C.clump('dc%d' % i, sn, i, .046, .75) for i in range(5)], coll))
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
MACH_ROOT = np.array([-5.35, 16.4, WALK])
MACH_BOX = (318, 380, 480, 565)
MACH_C, MACH_R = np.array([-5.34, 16.3, 3.47]), np.array([1.50, 1.42, 1.58])
# the painted trusses of flowers: column, row, half width in pixels
TRUSSES = [(384, 411, 7), (362, 421, 4), (374, 423, 5), (351, 416, 4), (339, 429, 7), (399, 434, 8), (407, 415, 5), (432, 435, 9), (375, 452, 9), (427, 460, 10), (445, 455, 5),
           (341, 462, 8), (396, 486, 9), (428, 489, 7), (454, 487, 6), (457, 469, 5), (350, 492, 7), (401, 527, 7), (369, 524, 6), (436, 501, 4), (420, 423, 3), (410, 505, 4)]
RHODO_TONES = [(0.0, '#03050a'), (.30, '#070911'), (.50, '#14131c'), (.68, '#282431'), (.84, '#3d3341'), (1.0, '#65485e')]
PINKS = [(0.0, '#1c0c18'), (.28, '#4a2238'), (.50, '#7c3c54'), (.70, '#a8586e'), (.88, '#c87c88'), (1.0, '#e0a4a8')]


def dome(name, mat, twig, seed, R=.34, L=.125, w=.031):
    """a cushion of leaves round a truss, +Z outwards: rings of short leaves that all point away from its middle, each ring
    over the next like tiles"""
    r = np.random.default_rng(seed)
    Vs, Ts, Ks, base = [], [], [], 0
    for k, n in enumerate((9, 14, 19, 24, 28, 31, 32)):
        th = .14 + .235 * k
        for i in range(n):
            a = 2 * np.pi * (i + .5 * (k % 2)) / n + r.normal(0, .07)
            t = th + r.normal(0, .05)
            o = np.array([math.sin(t) * math.cos(a), math.sin(t) * math.sin(a), math.cos(t)])
            e = np.array([math.cos(t) * math.cos(a), math.cos(t) * math.sin(a), -math.sin(t)])
            V, T = blade(L * r.uniform(.8, 1.2), w * r.uniform(.85, 1.15), r.uniform(.2, .6), r.uniform(.05, .3), 3, 1.1)
            V = turn_to(V, e + o * r.uniform(.25, .6), o + r.normal(0, .12, 3)) + o * R * (1 - .012 * k) * [1, 1, .72] - [0, 0, R * .55]
            Vs.append(V)
            Ts.append(T + base)
            Ks.append(shades(len(V), 3, 0, r.uniform(.75, 1.05)))                 # (dark where it goes under the ring above, pale at its tip)
            base += len(V)
    return C.mesh(name, np.vstack(Vs), [np.vstack(Ts)], [mat], {'kp': np.concatenate(Ks)}, smooth=False)


def rosette(name, mat, twig, seed, n=30, L=.135, w=.032):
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
        th, ph = math.acos(1 - 1.05 * q) + r.normal(0, .08), i * 2.39996 + r.normal(0, .15)
        d = np.array([math.sin(th) * math.cos(ph), math.sin(th) * math.sin(ph), math.cos(th)])
        V, T, K = bell(.043 * r.uniform(.85, 1.15) * (.62 if r.uniform() < .15 else 1), seed * 41 + i)
        x = C.unit(np.cross(d, [.3, .7, .2]))
        V = V @ np.array([x, np.cross(d, x), d]) + d * R * r.uniform(.45, .75)
        Vs.append(V)
        Ts.append(T + base)
        Ks.append(np.clip(K * r.uniform(.75, 1.1), 0, 1))
        base += len(V)
    return C.mesh(name, np.vstack(Vs), [np.vstack(Ts)], [mat], {'kp': np.concatenate(Ks)}, smooth=False)


def machines_mask():
    """the painted crown's outline (its left is behind the red house), its dark mass filled in"""
    p = kit.poster()
    yy, xx = np.mgrid[0:kit.H, 0:kit.W]
    right = np.interp(yy, [396, 399, 404, 411, 420, 430, 441, 452, 463, 472, 482, 492, 500, 506, 512, 520, 530, 540, 548, 556],
                      [352, 384, 398, 412, 428, 438, 447, 453, 458, 462, 463, 461, 458, 452, 444, 436, 431, 424, 412, 404], left=-1, right=-1)
    left = np.interp(yy, [396, 404, 410, 415], [372, 356, 342, 331], left=999, right=331)
    m = (xx <= right) & (xx >= left)
    edge = m & ~(C.dilate(~m, 4) == False)                                       # (at its edge, the painter's own teeth: what is dark there)
    lum = p @ np.array([.3, .59, .11])
    return m & (~edge | (lum < .34))


def machines_tree(seed=5, log=True):
    rng = np.random.default_rng(seed)
    coll = bpy.data.collections.new('tree_machines')
    bpy.context.scene.collection.children.link(coll)
    vis = machines_mask()
    yy, xx = np.mgrid[0:kit.H, 0:kit.W]
    hid = (xx < 331) | (yy > 556) | ((yy > 482) & ~vis)                          # (the red house, the machines' roof, the oden's)
    near = C.dilate(vis, 1) | (xx < 331) | (yy > 556)
    u_ = 6.0
    G = MACH_ROOT
    sk = C.Skeleton()
    ids = []
    fork = G + [.02, 0, .55]
    tp = C.spline([G, G + [.03, .02, .28], fork], .07)
    ids = sk.chain(tp, -1, (.135, .11))
    lead, skirt = [], []
    for k in range(4):                                                           # it forks low: four crooked stems, each forking again twice
        a = k * 2 * np.pi / 4 + rng.uniform(-.35, .35)
        e = np.array([math.cos(a), math.sin(a), 0])
        h = rng.uniform(.62, 1.0)
        knee = fork + e * (.34 + .12 * h) + [0, 0, h]
        m = C.spline([fork, fork + e * .24 + [0, 0, .36 * h], knee], .07)
        m[2:] += .05 * C.noise3(m[2:] * 2.0, 20 + k) + .018 * C.noise3(m[2:] * 7, 30 + k)
        q = sk.chain(m[1:], ids[-1], ((.070, .060, .066, .056)[k], .046))
        for w, (b, up_) in enumerate(((a - rng.uniform(.35, .6), 1.15), (a + rng.uniform(.3, .6), .80))):
            f = np.array([math.cos(b), math.sin(b), 0])
            o = sk.p[q[-1 - w]]
            tip = MACH_C + f * (.80 if w else .55) + [0, 0, .55 if not w else -.15]
            n_ = C.spline([o, o * .6 + tip * .4 + f * .10 + [0, 0, -.06], tip], .08)
            n_[1:] += .05 * C.noise3(n_[1:] * 2.6, 40 + k * 2 + w) * np.minimum(1, np.arange(1, len(n_)) / 4)[:, None]
            g = sk.chain(n_[1:], q[-1 - w], (.040 - .006 * w, .014))
            lead += g[2:]
            t_ = g[len(g) // 2]                                                   # (a third fork, outwards: it carries the crown's skirt)
            b += rng.choice([-1, 1]) * rng.uniform(.5, .9)
            f = np.array([math.cos(b), math.sin(b), 0])
            tip = MACH_C + f * rng.uniform(1.0, 1.2) + [0, 0, rng.uniform(-.75, -.1)]
            n_ = C.spline([sk.p[t_], sk.p[t_] * .5 + tip * .5 + [0, 0, .08], tip], .08)
            lead += sk.chain(n_[1:], t_, (.024, .010))[1:]
            skirt.append(tip)
    # the shoots' ends: where the painting shows a truss, then evenly over a round, slightly lumpy crown
    Rk = lambda d: 1 + .045 * C.gnoise(d * 1.9, 4) + .04 * C.gnoise(d * 4.5, 5)
    S, D_, T_ = [], [], []

    def on_crown(x, y):
        """where the eye's ray meets the crown's skin"""
        o = np.array([0, 0, EYE])
        v = np.array([(x - CX) / F, 1.0, (CY - y) / F])
        a, b = v / MACH_R, (o - MACH_C) / MACH_R
        A, B, Q = a @ a, a @ b, b @ b - .88
        t = B * B - A * Q
        return o + v * ((-B - math.sqrt(max(t, 0))) / A)
    for x, y, r in TRUSSES:
        q = on_crown(x, y)
        S.append(q)
        D_.append(C.unit((q - MACH_C) / MACH_R))
        T_.append(r / 8.0)
    n = 560
    for i in range(n):
        z = 1 - 2 * (i + .5) / n
        a = i * 2.39996
        d = C.unit(np.array([math.cos(a) * math.sqrt(1 - z * z), math.sin(a) * math.sqrt(1 - z * z), z]) + rng.normal(0, .07, 3))
        if d[2] < -.72 + .30 * C.gnoise(d[None] * 2.3, 9)[0]:                    # (its underside is uneven)
            continue
        for lay in (1.0, .84, .66, .50) if i % 2 else (1.0, .76, .58):
            q = MACH_C + d * MACH_R * lay * Rk(d[None])[0] * rng.uniform(.95, 1.02)
            if lay == 1.0 and min(np.linalg.norm(q - w) for w in S) < .11:
                continue
            S.append(q)
            D_.append(d)
            T_.append(0.0 if lay < 1 else -1.0)
    for tip in skirt:                                                            # (the low limbs end in a bunch of stars)
        for _ in range(9):
            d = C.unit(rng.normal(size=3) + [0, 0, .5])
            S.append(tip + d * [.26, .26, .17] * rng.uniform(.5, 1))
            D_.append(d)
            T_.append(0.0)
    S, D_, T_ = np.array(S), np.array(D_), np.array(T_)
    inner = ~C.dilate(~near, 4)                                                 # (the leaves' tips, not their stars' hearts, make the outline)
    ok = C.look(inner, S, True)
    S, D_, T_ = S[ok], D_[ok], T_[ok]
    fixed = len(sk.p)
    sk.grow(S - D_ * .05, step=.07, kill=.05, reach=2.5, gnarl=.45, scale=3.5, pull=(0, 0, .05), rng=rng)
    P = np.array(sk.p)                                                          # every shoot is joined to its wood
    for s, d in zip(S, D_):
        j = sk.nearest(s - d * .05)
        sk.chain([s - d * .02, s], j, 0)
    sk.finish(tip=.005, power=2.3, smooth=1, fixed=fixed)
    bark = C.bark_mat('rhodo_bark', dark='#3a2c34', light='#8a7280', moss=.7, cracked=.6, high=((.4, .38, .45), 1.4, 2.6))
    twig = C.bark_mat('rhodo_twig', dark='#1a1418', light='#352a30', twig=True)
    nt = len(ids)
    sk.chains = [c_[max(0, nt - 3):] if c_[0] == 0 else c_ for c_ in sk.chains]
    _, great = C.skin(sk, 'rhodo_wood', [bark, twig], coll, seed=seed, u=u_, great=.20)
    up = np.array([0, 0, 1.0])
    stem = C.trunk(sk, np.vstack([tp, tp[-1] + np.outer([.05, .09, .13], up)]), np.r_[np.linspace(.13, .125, len(tp)), .11, .07, .01], 'rhodo_stem', bark, coll, seed=seed, ground=WALK,
            u=u_, lobes=5, flare=.7, burls=2)
    # ---- the leaves, in stars
    ax = C.unit(D_ + [0, 0, .25] + rng.normal(0, .12, D_.shape))
    lit = C.sunlight(S, [((0, -.1, 1.0), 1.0), ((.8, .25, .5), .6), ((.1, -1, .3), .35)], cell=.22, reach=5, dens=.75)
    q = np.argsort(np.argsort(lit)) / len(lit)
    v_, h_ = D_[:, 2], D_[:, 0]
    tone = np.clip(.10 + .26 * q + .16 * (v_ + .35) + .12 * h_ + rng.normal(0, .06, len(S)), 0, 1)
    lm = leaf_mat('rhodo_leaf', RHODO_TONES, emit=.55, scale=1.1, rough=.45, tint=(.8, .95, 1.1), part=.72)
    # ---- the cushions of leaves round the big trusses
    big = np.where((T_ > .8) | (T_ == -1))[0]
    keep = []
    for i in big:                                                                # (far enough from one another)
        if T_[i] > 0 or (all(np.linalg.norm(S[i] - S[j]) > .46 for j in keep) and v_[i] > -.5):
            keep.append(i)
    keep = np.array(keep)
    under = np.array([min([np.linalg.norm(S[i] - S[j]) for j in keep]) < .27 and T_[i] != 0 and i not in keep for i in range(len(S))])   # (shoots that a cushion covers)
    view = np.abs(D_ @ C.unit(MACH_C - [0, 0, EYE]))
    out_ = .11 - .17 * (1 - view) ** .7 * np.where(D_[:, 2] > .75, .55, 1)                                          # (those seen from the side stay within the painted outline)
    C.scatter('rhodo_cushions', S[keep] + D_[keep] * out_[keep][:, None], C.unit(D_[keep] + [0, 0, .12]), np.where(T_[keep] > 0, rng.uniform(.9, 1.05, len(keep)), rng.uniform(.75, 1.05, len(keep))),
              np.clip(.34 + .30 * (v_[keep] + .6) + .20 * tone[keep], .18, .80), rng.integers(0, 4, len(keep)), [dome('do%d' % i, lm, twig, i) for i in range(4)], coll)
    m = ~under & ~np.isin(np.arange(len(S)), keep)                               # (small stars fill what the cushions leave)
    C.scatter('rhodo_leaves', S[m], ax[m], rng.uniform(.85, 1.2, m.sum()), np.clip(tone[m] + .14 * np.clip(v_[m] + .1, 0, 1), 0, 1), rng.integers(0, 5, m.sum()), [rosette('ro%d' % i, lm, twig, i, n_) for i, n_ in enumerate((34, 30, 38, 28, 32))], coll)
    T_[keep[T_[keep] < 0]] = np.where(rng.uniform(size=(T_[keep] < 0).sum()) < .8, .01, -1)  # (most of the hidden ones flower too)
    # ---- the flowers: the painted trusses, as many again on the sides one does not see, single ones between
    pm = leaf_mat('rhodo_flower', PINKS, emit=.36, scale=.58, rough=.55, thin=.4, tint=(.85, 1, 1.15), part=.62)
    u, v = C.project(S)
    seen = C.look(vis, S, False) & (S[:, 1] < MACH_C[1] + .3)
    pick = (T_ > 0) | (~seen & (T_ < 0) & (v_ > -.35) & (rng.uniform(size=len(S)) < .12))
    f = np.where(pick)[0]
    sz = np.where(T_[f] > .1, np.clip(T_[f], .5, 1.25), rng.uniform(.6, 1.15, len(f))) * 1.15
    ft = np.clip(.30 + .46 * (v_[f] + .25) + .20 * h_[f] + rng.normal(0, .05, len(f)), .08, 1)
    C.scatter('rhodo_flowers', S[f] + D_[f] * np.where(np.isin(f, keep), out_[f] + .03, .05)[:, None], ax[f], sz[:, None] * np.c_[rng.uniform(1.1, 1.45, len(f)), rng.uniform(.95, 1.25, len(f)), rng.uniform(.5, .7, len(f))], ft, rng.integers(0, 4, len(f)), [truss('tr%d' % i, pm, twig, i, n_) for i, n_ in enumerate((19, 23, 16, 21))], coll)
    k = np.where((T_ < 0) & ~np.isin(np.arange(len(S)), f) & (v_ > -.3) & (v_ < .72))[0]
    k = np.repeat(k, 1)[rng.uniform(size=len(k)) < .30]
    k = np.r_[k, np.repeat(f[T_[f] > .1], 7)]                                    # (and loose ones all round the painted trusses)
    off = C.unit(rng.normal(size=(len(k), 3))) * .07
    off[len(k) - 7 * (T_[f] > .1).sum():] *= rng.uniform(1.6, 3.4, (7 * (T_[f] > .1).sum(), 1))
    off -= D_[k] * (off * D_[k]).sum(1)[:, None]                                 # (they lie on the leaves, none hovers)
    sp = S[k] + D_[k] * (out_[k] + .02)[:, None] + off - D_[k] * (np.linalg.norm(off, axis=1) ** 2 * 1.5)[:, None]
    m = C.look(vis | hid, sp, True)
    k, off, sp = k[m], off[m], sp[m]
    C.scatter('rhodo_singles', sp, C.unit(ax[k] + off * 4), rng.uniform(.75, 1.25, len(k)), np.clip(.36 + .42 * v_[k] + .22 * h_[k] + rng.normal(0, .1, len(k)), .06, 1),
              rng.integers(0, 3, len(k)), [truss('si%d' % i, pm, twig, 20 + i, n_, .05) for i, n_ in enumerate((1, 2, 3))], coll)
    foot(coll, G, rng, lm, bark, u_, seed, 1.25, name='rhodo', petals=pm, wood=[stem, great])
    # ---- the snow day: a cap on each star that looks up
    sn = C.snow_mat('rhodo_snow')
    snow = [C.snow_on_wood(sk, 'rhodo_snow_wood', sn, coll, .22, seed, u=u_)]
    sn_n = []
    top = []                                                                     # (a bow of snow on the brow of every cushion)
    for i in keep:
        n_ = C.unit(rng.normal(size=(420, 3)))
        m = (n_[:, 2] > .52 + .14 * C.gnoise(n_ * 2.0 + i, 3)) & (n_ @ D_[i] < .80) & (n_ @ D_[i] > -.1)
        top.append(S[i] + D_[i] * (out_[i] - .19) + n_[m] * [.40, .40, .34])
        sn_n.append(n_[m])
    k = np.where((v_ > .5) & (T_ != 0) & ~under & ~np.isin(np.arange(len(S)), keep))[0]
    top.append(np.repeat(S[k] + ax[k] * .07, 4, 0) + rng.normal(0, .05, (len(k) * 4, 3)) * [1, 1, .2])
    sn_n.append(np.tile([0, 0, 1.0], (len(k) * 4, 1)))
    sn_n = np.vstack(sn_n)
    top = np.vstack(top)
    m = C.look(C.dilate(near, 2), top, True)
    snow.append(C.scatter('rhodo_snow_leaves', top[m], C.unit(sn_n[m] + [0, 0, .5]), rng.uniform(.7, 1.35, m.sum()), np.ones(m.sum()), rng.integers(0, 5, m.sum()),
                          [C.clump('rc%d' % i, sn, i, .046, .55) for i in range(5)], coll))
    for w in snow:
        w.hide_render = w.hide_viewport = True
    if log:
        print('shoots %d trusses %d nodes %d' % (len(S), len(f), len(sk.P)))
    return dict(coll=coll, vis=vis, snow=snow, box=MACH_BOX, hid=hid, at=G, shots={
        'street': ((-1.6, 11.4, 1.75), (-5.3, 16.3, 2.7), 38), 'side': ((-1.0, 20.6, 2.0), (-5.3, 16.4, 2.5), 38),
        'leaves': ((-3.6, 13.7, 3.7), (-5.0, 15.9, 3.75), 50), 'trunk': ((-3.4, 14.0, 1.1), (-5.35, 16.4, 1.0), 42)})


def foot(coll, G, rng, lm, bark, u_, seed, w=1.15, name='dojo', petals=None, wood=()):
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
    p = p[(p[:, 0] > -5.5) & (p[:, 0] < -2.9)]
    inp = np.abs(p - G[:2]).max(1)
    zz = np.where(inp < h, zf(p), np.where(inp < h + .1, z + .062, z + .004))
    C.scatter(name + '_fallen', np.c_[p, zz], np.c_[rng.normal(0, .15, (len(p), 2)), np.ones(len(p))], rng.uniform(.7, 1.1, len(p)), rng.uniform(.3, .9, len(p)),
              np.zeros(len(p), int), [light_leaf(name + 'f', lm)], coll)
    if petals:                                                                  # (the flowers it has dropped)
        a, d = rng.uniform(0, 2 * np.pi, 130), .25 + 1.7 * rng.beta(1.3, 2.2, 130)
        p = G[:2] + np.c_[np.cos(a) * d, np.sin(a) * d]
        inp = np.abs(p - G[:2]).max(1)
        C.scatter(name + '_petals', np.c_[p, np.where(inp < h, zf(p), np.where(inp < h + .1, z + .062, z + .004)) + .012], C.unit(rng.normal(size=(130, 3)) * [1, 1, .4] + [0, 0, .2]), rng.uniform(.7, 1, 130),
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
        # in its place: the painting, its own tree taken out (painted over with the wall's mean colour there), the rendered one put in
        b = (slice(y0, y1), slice(x0, x1))
        bg = po.copy()
        hole = C.dilate(t['vis'], 1)
        ys, xs = np.where(hole & seen)
        wall = ~hole & seen
        for y in np.unique(ys):
            w = np.where(wall[y, x0:x1])[0]
            if len(w):
                bg[y, xs[ys == y]] = np.median(po[y, x0:x1][w[:25]], 0)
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


def dojo_stage():
    """the sidewalk and the road under it, for the proofs"""
    return [kit.paving(9, 2.65, at=(-kit.KERB, 4.9, 0), face='+X', name='paving'), kit.road(70, 70, wet=0, puddles=0, at=(-4, 5, 0))]


def machines_stage():
    return [kit.paving(6, 5.2, at=(-kit.KERB, 16.4, 0), face='+X', name='paving'), kit.road(70, 70, wet=0, puddles=0, at=(-5, 16, 0))]


if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    val = lambda f, d=None: a[a.index(f) + 1] if f in a else d
    kit.new_scene()
    kit.painting_camera()
    kit.evening_light()
    which = val('--tree', 'dojo')
    T = dojo_tree() if which == 'dojo' else machines_tree()
    T['stage'] = dojo_stage if which == 'dojo' else machines_stage
    if '--glb' in a:
        wood = ((.030, .024, .034), .85, 0, None)
        col = {k + '_' + n: v for k in ('dojo', 'rhodo') for n, v in (('twig', wood), ('bark', ((.09, .07, .09), .85, 0, None)), ('snow', C.SNOW_WEB))}
        col.update({'dojo_leaf': C.web(LEAF_TONES, .55, .4), 'rhodo_leaf': C.web(RHODO_TONES, .55, .4), 'rhodo_flower': C.web(PINKS, .6, .35), 'kit_leaf': ((.05, .07, .035), .7, 0, None),
                    'kit_pit_earth': ((.035, .024, .026), .95, 0, None), 'kit_stone': ((.12, .11, .14), .8, 0, None)})
        C.write_glb(os.path.join(kit.ASSETS, 'world_parts', 'tree_%s.glb' % which), [o for o in T['coll'].all_objects if o.type == 'MESH'], col)
    proofs(T, val('--out', os.path.join(HERE, 'proofs', 'tree_' + which)), val('--only', 'front,close,back,views,street,side,leaves,trunk,snow,snow_near').split(','), '--preview' in a)
