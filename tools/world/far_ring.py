"""The far town carried on all round: far_city.py's town fills the painting's sector; this one takes it up on both its flanks and
goes round by the sides and the back, the same small houses, tiled roofs, lanes, lamps and haze, down below the quarter and up
to the hills. A river winds through the valley behind, with its bridges; dark parks and temple woods break the rows.

    blender -b --factory-startup -P tools/world/far_ring.py -- --render DIR [--only rail,left,joint,above,river] [--samples N]
    blender -b --factory-startup -P tools/world/far_ring.py -- --glb

far_city.py and far_common.py are the accepted ones (4a6dada), used as they stand: their houses, yards, trees, materials and the
height of their hill. The painting's own sector (q < 1.15, below) is left alone: nothing of this part stands there.
Polar places: r metres from the street's origin, a the heading from +Y, clockwise (x = r sin a, y = r cos a).
"""
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import far_common as fc  # noqa: E402
import far_city as city  # noqa: E402
from far_common import noise2, fbm2, smooth, lin, glow  # noqa: E402

WALL, TILE, LIT = city.WALL, city.TILE, city.LIT
TONE = dict(lights=.12, haze=.6, near=40.0, far=600.0, colour=(80, 60, 88))      # (scene.py's TOWN, which it lays on far_city's materials only)
R0, R1 = 128.0, 1330.0                                                          # the first row of houses, the last
RIVER = np.array([(-1750, -420), (-1300, -470), (-900, -360), (-600, -250), (-360, -265), (-170, -345), (40, -395), (260, -350), (470, -395), (700, -560), (1000, -640), (1400, -900), (1800, -980)], float)
RW = 15.0                                                                       # half the river's width
LANES = [math.radians(d) for d in (40, 51, 62, 74, 86, 97, 109, 121, 132, 143, 154, 165, 176, 187, 198, 209, 220, 231, 242, 254, 266, 277, 288, 299, 310, 321)]


def spline(P, n=14):
    out = []
    for i in range(len(P) - 1):
        a, b, c, d = P[max(i - 1, 0)], P[i], P[i + 1], P[min(i + 2, len(P) - 1)]
        for t in np.arange(n) / n:
            out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return np.array(out + [P[-1]])


RIV = spline(RIVER)


def d_river(x, y):
    """the distance to the river's middle"""
    x, y = np.asarray(x, float), np.asarray(y, float)
    d = np.full(np.broadcast(x, y).shape, 1e9)
    for a, b in zip(RIV[:-1], RIV[1:]):
        v = b - a
        t = np.clip(((x - a[0]) * v[0] + (y - a[1]) * v[1]) / (v @ v), 0, 1)
        d = np.minimum(d, np.hypot(x - a[0] - t * v[0], y - a[1] - t * v[1]))
    return d


def sector(x, y):
    """how far aside of the painted town's middle, in its own half widths (1: its edge); large behind"""
    x, y = np.asarray(x, float), np.asarray(y, float)
    q = np.abs(x - city.MID(y)) / (118 + .125 * np.clip(y, 0, 1300))
    return np.where(y < 40, np.maximum(q, 1.2 + smooth(40, -60, y) * 2), q)


def lane_at(a0, r):
    return a0 + .035 * np.sin(r / 95 + a0 * 7) + .02 * np.sin(r / 37 + a0 * 3) * smooth(1200, 300, r)


def land(x, y, dr=None):
    """the ground's height: far_city's own at the joints, then a long rise to the hills' foot, flat along the river"""
    x, y = np.asarray(x, float), np.asarray(y, float)
    r, a = np.hypot(x, y), np.arctan2(x, y)
    w = smooth(1.15, 3.3, sector(x, y))
    amp = .80 + .32 * np.sin(a * 3 + 1.1) + .16 * np.sin(a * 7 + .4)
    rise = np.interp(r, [150, 230, 340, 500, 720, 980, 1240, 1420, 1700], [0, 2.5, 9, 23, 45, 72, 97, 92, 20]) * amp
    dr = d_river(x, y) if dr is None else dr
    rise = rise * (.06 + .94 * smooth(20, 330, dr))
    z = city.hill(x, y) + w * (rise + (fbm2(x / 150 + 31, y / 150 + 17, 205, 0, 3) - .5) * 7 * smooth(190, 420, r) * smooth(20, 120, dr) + .7)
    z = z - 3.2 * smooth(RW + 9, RW - 1, dr)
    # the quarter's own hill: from the street's ground down to the valley (the belvedere's side is another part's)
    out = np.hypot(np.maximum(np.abs(x) - 80, 0), np.maximum(np.maximum(-50 - y, y - 52), 0))
    k = smooth(46, 0, out + 5 * np.sin(x / 13 + y / 17)) * smooth(56, 50, y)
    return z * (1 - k) + k * -.5


def open_ground():
    """the flat stretch that fuji.py's nearest range of hills leaves at height 0 under the quarter and round it (its bare plain, which
    would lie over this town's valley) lowered under the plain. Nothing of it is seen from the painting's place. To be called
    once in the scene where fuji stands; returns how many of its points moved"""
    ob = bpy.data.objects.get('fuji_range_0')
    if ob is None:
        return 0
    v = fc.coords(ob)
    low = (np.hypot(v[:, 0], v[:, 1]) < 4200) & (v[:, 2] < 4.0) & (v[:, 2] > -29.5)
    v[low, 2] = -29.5
    ob.data.vertices.foreach_set('co', v.ravel())
    ob.data.update()
    return int(low.sum())


def polar(r, a):
    return r * np.sin(a), r * np.cos(a)


def tone(mats):
    """the finish that scene.py gives far_city's town (its own code, its own figures), so that both towns are one"""
    haze = tuple(fc.kit.display_to_scene(np.array(TONE['colour']) / 255.0))
    for m in mats:
        nt = m.node_tree
        if 'lit' in m.name:
            for n in nt.nodes:
                if n.type == 'EMISSION':
                    n.inputs['Strength'].default_value *= TONE['lights']
        out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL')
        src = out.inputs['Surface'].links[0].from_socket
        g = fc.Nodes(nt)
        f = g.new('ShaderNodeMapRange', clamp=True)
        nt.links.new(fc.distance(g), f.inputs['Value'])
        f.inputs['From Min'].default_value, f.inputs['From Max'].default_value = TONE['near'], TONE['far']
        f.inputs['To Min'].default_value, f.inputs['To Max'].default_value = 0.0, TONE['haze']
        nt.links.new(g.mixs(f.outputs['Result'], src, g.emit(haze + (1,))), out.inputs['Surface'])


def ground_material():
    """far_city's ground as it makes it, its edges melting at this town's own (made on a small piece, which is thrown away)"""
    tmp = bpy.data.collections.new('ring_tmp')
    had = set(bpy.data.materials)
    ob = city.ground(tmp, city.lanes(), np.array([[0.0, 300.0]]))
    m = next(q for q in bpy.data.materials if q not in had)
    me = ob.data
    bpy.data.objects.remove(ob)
    bpy.data.meshes.remove(me)
    bpy.data.collections.remove(tmp)
    m.name = 'ring_ground'
    nt = m.node_tree
    out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL')
    last = out.inputs['Surface'].links[0].from_node
    n = fc.Nodes(nt)
    p = n.pos()
    x, y, z = n.sep(p)
    r = n.math('SQRT', n.math('ADD', n.math('POWER', x, 2.0), n.math('POWER', y, 2.0)))
    q = n.math('MULTIPLY', n.math('SUBTRACT', n.noise(p, .006, 3, .5), .5), 260.0)
    nt.links.new(n.smooth(1420.0, 1640.0, n.math('ADD', r, q)), last.inputs[0])
    return m


def radii():
    """the rings of the ground's points, closer where the town is near"""
    return np.concatenate([[1.0, 20.0], np.arange(40, 150, 5.5), np.arange(150, 360, 2.6), np.arange(360, 700, 5), np.arange(700, 1300, 9), np.arange(1300, 1700, 28), [1700.]])


def ground(col, lamps, rows):
    a = np.linspace(math.radians(13), math.radians(347), 1380)
    r = radii()
    A, R = np.meshgrid(a, r, indexing='ij')
    X, Y = polar(R, A)
    dr = d_river(X, Y)
    Z = land(X, Y, dr)
    q = sector(X, Y)
    Z = Z - 2.5 * smooth(1.34, 1.16, q)                                          # (it comes up out of far_city's own ground at the joints)
    road = np.zeros(X.shape)
    for a0 in LANES:
        road = np.maximum(road, smooth(1.95, 1.45, np.abs(A - lane_at(a0, R)) * R) * (R > 132))
    for i, rk in enumerate(rows):
        if i % 8 == 6:
            road = np.maximum(road, smooth(2.8, 2.2, np.abs(R - rk - rowwave(A, rk, i))))
    quay = smooth(RW + 9, RW + 7, dr) * smooth(RW + 3.5, RW + 5, dr)
    road = np.maximum(road, quay) * smooth(RW + 1, RW + 4, dr) * smooth(1.25, 1.8, q)
    n = fbm2(X / 9, Y / 9, 71, 0, 4)[..., None]
    w = fbm2(X / 60, Y / 60, 72, 0, 3)[..., None]
    c = lin((96, 66, 88)) * (.5 + .9 * n)
    gr = smooth(.50, .62, fbm2(X / 5, Y / 5, 74, 0, 4))[..., None] * .75
    c = c * (1 - gr) + lin((78, 80, 78)) * (.5 + 1.1 * n) * gr
    wood = lin((46, 38, 56)) * (.5 + 1.0 * n) * (.8 + .5 * w)
    t = (smooth(1300, 1240, R) * smooth(118, 132, R) * (1 - park(X, Y)) * smooth(1.18, 1.9, q))[..., None]
    c = wood * (1 - t) + c * t
    c = c * (1 - road[..., None]) + lin((150, 108, 128)) * (.8 + .35 * n) * road[..., None]
    warm = np.zeros(X.shape)
    for lx, ly in lamps:
        la, lr = math.atan2(lx, ly) % (2 * math.pi), math.hypot(lx, ly)
        i0, i1 = np.searchsorted(a, (la - 15 / lr, la + 15 / lr))
        j0, j1 = np.searchsorted(r, (lr - 15, lr + 15))
        warm[i0:i1, j0:j1] += np.exp(-((X[i0:i1, j0:j1] - lx) ** 2 + (Y[i0:i1, j0:j1] - ly) ** 2) / 34.0)
    warm = np.minimum(warm, 1.2) * (.25 + .60 * road) * smooth(1.2, 1.7, q)
    if fc.PLAIN:
        c = c + warm[..., None] * lin((214, 92, 74)) * .8
    na, nr = X.shape
    i = (np.arange(na - 1)[:, None] * nr + np.arange(nr - 1)[None]).ravel()
    F = np.stack([i, i + nr, i + nr + 1, i + 1], 1)[:, ::-1]
    keep = (q > 1.15).ravel()[F].all(1) | ((Y.ravel()[F] < 50).all(1))
    j = np.flatnonzero(r[1:] < 48)                                               # (closed ahead, under the street)
    F = np.concatenate([F, np.stack([(na - 1) * nr + j, j, j + 1, (na - 1) * nr + j + 1], 1)[:, ::-1]])
    keep = np.concatenate([keep, np.ones(len(j), bool)])
    ob = fc.mesh('ring_ground', np.stack([X, Y, Z], -1).reshape(-1, 3), F[keep], col)
    fc.set_colour(ob, c.reshape(-1, 3))
    fc.set_value(ob, warm.ravel(), 'lit')
    fc.set_value(ob, road.ravel(), 'road')
    return ob


def water(col):
    """the river: the dusk lying on it, a slow grain of ripples, lost in the haze"""
    d = np.gradient(RIV, axis=0)
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    nn = np.stack([-d[:, 1], d[:, 0]], 1)
    P = [RIV + nn * s * (RW + 3) for s in (-1, 0, 1)]
    v = np.concatenate([np.column_stack([p, np.full(len(p), -9.6)]) for p in P])
    k = len(RIV)
    f = np.array([(j * k + i, j * k + i + 1, (j + 1) * k + i + 1, (j + 1) * k + i) for j in range(2) for i in range(k - 1)])[:, ::-1]
    ob = fc.mesh('ring_river', v, f, col)
    fc.set_colour(ob, np.tile(lin((104, 68, 92)), (len(v), 1)))
    m, n = fc.material('ring_river')
    p = n.pos()
    b = n.new('ShaderNodeBsdfPrincipled')
    b.inputs['Base Color'].default_value = fc.rgba((40, 32, 52))
    b.inputs['Roughness'].default_value = .16
    u = n.new('ShaderNodeBump')
    u.inputs['Strength'].default_value, u.inputs['Distance'].default_value = .25, .06
    n.put(u.inputs['Height'], n.noise(n.vmath('MULTIPLY', p, (.5, 1.6, 1.0)), .9, 4, .6))
    n.put(b.inputs['Normal'], u.outputs[0])
    sh = n.new('ShaderNodeAddShader')
    streak = n.noise(n.vmath('MULTIPLY', p, (.02, .09, 1.0)), 1.0, 4, .6)
    n.t.links.new(b.outputs[0], sh.inputs[0])
    n.t.links.new(n.emit(n.ramp(streak, [(.35, glow((70, 46, 72))), (.65, glow((150, 84, 98)))])), sh.inputs[1])
    n.out(city.town_haze(n, sh.outputs[0]))
    ob.data.materials.append(m)
    return ob, m


def rowwave(a, r, i):
    return 4.5 * np.sin(a * r / 46 + i * .9) + 2.4 * np.sin(a * r / 19 + i * 2.3)


def park(x, y):
    """1 in the dark parks and temple woods, 0 in the streets"""
    return smooth(.66, .72, noise2(np.asarray(x) / 105 + 40, np.asarray(y) / 105 + 12, 211)) * smooth(150, 190, np.hypot(x, y))


def bridge(B, i, rng):
    """a bridge over the river at the i-th point of its course: its deck, piers, rails and lamps"""
    p = RIV[i]
    d = RIV[i + 1] - RIV[i - 1]
    d = d / np.linalg.norm(d)
    n = np.array([-d[1], d[0]])
    L = RW + 10
    g = lambda s, o, z: np.array([*(p + n * s + d * o), z])
    z = -5.2
    c = lin((150, 118, 132))
    N = 10
    arch = lambda t: z + 1.6 * (1 - (t * 2 - 1) ** 2)
    for k in range(N):
        t0, t1 = k / N, (k + 1) / N
        B.beam(g(-L + 2 * L * t0, 0, arch(t0) - .6), g(-L + 2 * L * t1, 0, arch(t1) - .6), 6.5, .6, WALL, c * rng.uniform(.9, 1.1))
        for s in (-3.1, 3.1):
            B.beam(g(-L + 2 * L * t0, s, arch(t0) + .95), g(-L + 2 * L * t1, s, arch(t1) + .95), .16, .14, WALL, lin((196, 96, 84)))
            B.beam(g(-L + 2 * L * t0, s, arch(t0)), g(-L + 2 * L * t0, s, arch(t0) + 1.05), .18, .18, WALL, lin((196, 96, 84)), up=(d[0], d[1], 0))
    for s in (-8, 8):
        B.beam(g(s, -2.4, -12), g(s, -2.4, z + .9), 1.1, 1.1, WALL, c * .8, up=(d[0], d[1], 0))
        B.beam(g(s, 2.4, -12), g(s, 2.4, z + .9), 1.1, 1.1, WALL, c * .8, up=(d[0], d[1], 0))
    return [g(s, o, 0)[:2] for s, o in ((-L, 3.4), (L, -3.4), (0, 3.4))], math.atan2(d[1], d[0])


def build(collection):
    rng = np.random.default_rng(40417)
    col = collection
    mats = city.materials()
    for m, k in zip(mats, ('ring_wall', 'ring_tile', 'ring_lit')):
        m.name = k
    objs = []

    def put(name, me, x, y, z, yaw=0.0, s=1.0, sz=None):
        o = bpy.data.objects.new('%s.%05dr' % (name, len(objs)), me)
        col.objects.link(o)
        o.location, o.rotation_euler, o.scale = (x, y, z), (0, 0, yaw), (s, s, sz or s)
        o['kind'] = 'solid'
        objs.append(o)
        return o
    M = lambda n, B: city.to_mesh(n, B, mats)
    near, far = city.catalogue(mats)
    plots = [M('ring_plot_%d' % i, city.plot(1960 + i)) for i in range(5)]
    flats = [(M('ring_flats_%d' % i, city.flats(1050 + i, 11 + i * 2.2, 8, 3 + i % 3, .3 + .05 * i, i < 2)), 11 + i * 2.2, 10) for i in range(4)]
    temple = [M('ring_temple_%d' % i, city.house(1800 + i, W=15 + 2 * i, L=11, floors=1, kind='iri', pitch=.78, litp=.7, front='shoji')) for i in range(3)]
    school = M('ring_school', city.flats(1090, 30, 9, 3, .35))
    trees = [M('ring_tree_%d' % i, city.tree(1000 + i, 'round' if i % 3 else 'cypress', 160)) for i in range(5)]
    groves = [M('ring_grove_%d' % i, city.grove(20 + i)) for i in range(4)]
    lamp, pole = M('ring_lamp', city.lamp()), M('ring_pole', city.pole())
    props = [M('ring_props_%d' % i, city.props(1040 + i)) for i in range(5)]

    # ---- the rows, round the quarter
    rows, r = [], R0
    while r < R1:
        rows.append(r)
        r += float(np.interp(r, [130, 260, 420, 650, 1300], [8.0, 8.4, 10.6, 15.5, 23.0]))
    H = []                                                                       # x, y, yaw, mesh, scale, height scale, yard
    big = []
    a_lo, a_hi = math.radians(16), math.radians(344)
    # the larger things first: temples in their woods, schools, blocks of flats
    for a, r_, k in ((70, 300, 't'), (118, 420, 't'), (150, 230, 't'), (205, 560, 't'), (233, 290, 't'), (284, 380, 't'), (301, 620, 't'), (96, 700, 't'), (172, 820, 't'),
                     (84, 520, 's'), (137, 640, 's'), (219, 430, 's'), (262, 560, 's'), (190, 250, 'f'), (244, 760, 's'), (107, 250, 'f'), (270, 230, 'f'), (160, 520, 'f'), (78, 860, 'f'), (292, 800, 'f'), (226, 900, 'f'), (128, 960, 'f'), (180, 640, 'f')):
        x, y = polar(r_, math.radians(a))
        if d_river(x, y) < RW + 24:
            continue
        me, s, rad = (temple[len(big) % 3], .85, 12) if k == 't' else (school, .9, 17) if k == 's' else (flats[len(big) % 4][0], .72 if r_ < 300 else 1.0, 9)
        big.append((x, y, rad))
        put('ring_' + {'t': 'temple', 's': 'school', 'f': 'flats'}[k], me, x, y, float(land(x, y)), -math.radians(a) + rng.normal() * .15, s)
    big_ = np.array(big)
    X, TR = [], []
    for i, rk in enumerate(rows):
        street = i % 8 == 6
        if street:
            continue
        w_ = smooth(150, 330, rk)
        base = float(np.interp(rk, [130, 260, 450, 800, 1300], [.66, .58, .66, .86, 1.02]))
        a = a_lo + rng.uniform(0, 6) / rk
        cat = near if rk < 330 else far
        while a < a_hi:
            me, w, l, yd = cat[int(min(len(cat) - 2, 4 * rng.integers(len(cat) // 4) + (2 if noise2(a * rk / 62 + 3, rk / 62, 237) + .12 * rng.normal() > .48 else 0)) + ((i + (rng.random() < .15)) % 2))]
            sc = base * rng.uniform(.92, 1.08)
            wa = (w * sc + .4) / rk
            ac = a + wa / 2
            X.append((ac, rk + float(rowwave(ac, rk, i)) + rng.normal() * 1.3, me, sc, w * sc / 2, l * sc / 2, i, yd, rng.random(), rng.random()))
            a += wa + (rng.choice([.5, .9, 1.6, 3.2, 7.0], p=[.38, .32, .18, .08, .04]) * (1 + 1.2 * smooth(500, 1200, rk))) / rk
    ac, rr = np.array([q[0] for q in X]), np.array([q[1] for q in X])
    hw = np.array([max(q[4], q[5]) for q in X])
    x, y = polar(rr, ac)
    dr, q = d_river(x, y), sector(x, y)
    ok = (q > 1.18 + .25 * noise2(x / 40, y / 40, 219)) & (dr > RW + 11 + hw)
    for a0 in LANES:
        ok &= np.abs(ac - lane_at(a0, rr)) * rr > hw + 2.9
    out = np.hypot(np.maximum(np.abs(x) - 80, 0), np.maximum(-50 - y, 0))        # (off the quarter's own hillside)
    ok &= out > 44
    pk = park(x, y)
    lone = np.array([q_[8] for q_ in X])
    thin = .02 + .80 * smooth(820, 1330, rr + 260 * (noise2(x / 130, y / 130, 223) - .5)) + .25 * smooth(1.7, 1.2, q)
    ok &= (pk < .3) & (lone > thin)
    for bx, by, rad in big_:
        ok &= np.hypot(x - bx, y - by) > rad + hw
    z = land(x, y, dr)
    idx = np.flatnonzero(ok)
    for j in idx:
        a, _, me, sc, w2, l2, i, yd, _, u = X[j]
        yaw = -a + (math.pi if u < .34 else math.pi / 2 if u < .41 and abs(w2 - l2) < 1.1 else 0) + rng.normal() * .16
        put('ring_house', me, x[j], y[j], z[j], yaw, sc, sc * rng.uniform(.95, 1.25) * (1.22 if i % 2 and rr[j] > 240 else 1))
        if rr[j] < 300 and rng.random() < .8:
            if yd:
                put('ring_yard', yd, x[j], y[j], z[j], yaw, sc)
        elif rr[j] < 620 and rng.random() < .6:
            put('ring_plot', plots[rng.integers(5)], x[j], y[j], z[j], yaw, sc * 2 * max(w2, l2 + 1) / sc / 9.2)
        if rng.random() < (.30 if rr[j] < 700 else .16):
            o = (w2 + rng.uniform(.6, 2.0)) * rng.choice([-1, 1])
            TR.append((x[j] + o * math.cos(a), y[j] - o * math.sin(a) + rng.normal()))
    lost = np.flatnonzero(~ok & (q > 1.25) & (dr > RW + 10) & (out > 44) & (pk < .3) & (rng.random(len(ok)) < .16))
    TR += [(x[j], y[j]) for j in lost if min(abs(ac[j] - float(lane_at(a0, rr[j]))) * rr[j] for a0 in LANES) > 3.5]
    # ---- the woods: the parks, the quarter's hillside, the hills' foot, the quays' rows of trees
    G = []
    for _ in range(9500):
        a, r_ = rng.uniform(a_lo, a_hi), math.sqrt(rng.uniform(92 ** 2, 1560 ** 2))
        G.append((*polar(r_, a), r_))
    for _ in range(9000):                                                         # (the near parks, close planted)
        a, r_ = rng.uniform(a_lo, a_hi), math.sqrt(rng.uniform(140 ** 2, 820 ** 2))
        gx, gy = polar(r_, a)
        if park(gx, gy) > .35:
            G.append((gx, gy, r_))
    G = np.array(G)
    gd, gq = d_river(G[:, 0], G[:, 1]), sector(G[:, 0], G[:, 1])
    rim = smooth(1180, 1400, G[:, 2] + 240 * (noise2(G[:, 0] / 130, G[:, 1] / 130, 223) - .5))
    keep = (gq > 1.5) & (gd > RW + 20) & ((park(G[:, 0], G[:, 1]) > .55) | (rng.random(len(G)) < rim * .85)) | (gq > 1.13) & (gq < 1.75) & (G[:, 2] < 520) & (rng.random(len(G)) < .55) & (gd > RW + 20)
    G = G[keep]
    for _ in range(520):                                                          # (the hillside, thinner to its top: the town is seen over it)
        a, r_ = rng.uniform(math.radians(58), math.radians(302)), rng.uniform(60, 150)
        gx, gy = polar(r_, a)
        o = math.hypot(max(abs(gx) - 80, 0), max(-50 - gy, 0))
        if 16 < o < 44 and gy < 46 and rng.random() < smooth(8, 34, o):
            G = np.vstack([G, (gx, gy, -1)])
    gz = land(G[:, 0], G[:, 1])
    for (gx, gy, r_), z_ in zip(G, gz):
        if not len(big_) or np.min(np.hypot(big_[:, 0] - gx, big_[:, 1] - gy) - big_[:, 2]) > 6:
            put('ring_grove', groves[rng.integers(4)], gx, gy, z_ - (1.2 if r_ < 0 else 0), rng.uniform(0, 6.28), rng.uniform(.38, .55) if r_ < 0 else rng.uniform(.75, 1.25))
    for bx, by, rad in big:
        for k in range(7):
            t = rng.uniform(0, 6.28)
            TR.append((bx + (rad + 2) * math.cos(t), by + (rad + 2) * math.sin(t)))
    d = np.gradient(RIV, axis=0)
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(RIV, axis=0).T))])
    for t in np.arange(0, s[-1], 11.0):
        p = np.array([np.interp(t, s, RIV[:, k]) for k in (0, 1)])
        e = np.array([np.interp(t, s, d[:, k]) for k in (0, 1)])
        for sd in (-1, 1):
            g = p + np.array([-e[1], e[0]]) * sd * (RW + 8.6)
            if np.hypot(*g) < 1250 and rng.random() < .8:
                TR.append(tuple(g))
    TR = np.array([t for t in TR])
    tz = land(TR[:, 0], TR[:, 1])
    for (tx, ty), z_ in zip(TR, tz):
        R_ = math.hypot(tx, ty)
        put('ring_tree', trees[rng.integers(5)], tx, ty, z_, rng.uniform(0, 6.28), rng.uniform(.5, .85) if R_ < 400 else rng.uniform(.65, 1.15))
    # ---- lamps and poles, on the lanes and the streets across
    L = []
    for a0 in LANES:
        for k, r_ in enumerate(np.arange(140, 1240, 30.0)):
            a = float(lane_at(a0, r_)) + (2.4 if k % 2 else -2.4) / r_
            L.append((*polar(r_, a), -a + (math.pi / 2 if k % 2 else -math.pi / 2), r_))
    for i, rk in enumerate(rows):
        if i % 8 == 6:
            for a in np.arange(a_lo, a_hi, (24.0 if rk < 500 else 44.0) / rk):
                r_ = rk + float(rowwave(a, rk, i)) + 3.1
                L.append((*polar(r_, a), -a, r_))
    B, ends = city.Build(), []
    for i in (30, 48, 62, 78, 96, 112):
        e, yw = bridge(B, i, rng)
        ends += [(*p, yw, 300) for p in e[:2]]
    put('ring_bridges', M('ring_bridges', B), 0, 0, 0)
    L = np.array(L + ends)
    ok = (sector(L[:, 0], L[:, 1]) > 1.3) & (d_river(L[:, 0], L[:, 1]) > RW + 5) & (np.hypot(np.maximum(np.abs(L[:, 0]) - 80, 0), np.maximum(-50 - L[:, 1], 0)) > 40) & (park(L[:, 0], L[:, 1]) < .9)
    L = L[ok]
    for (lx, ly, yw, r_), z_ in zip(L, land(L[:, 0], L[:, 1])):
        put('ring_lamp', lamp, lx, ly, z_, yw)
        if r_ < 420 and rng.random() < .45:
            put('ring_pole', pole, lx + 1.4, ly + .8, z_, yw)
        if r_ < 330 and rng.random() < .5:
            put('ring_props', props[rng.integers(5)], lx + .5, ly + 1.0, z_, yw)
    g = ground(col, L[:, :2], rows)
    gm = ground_material()
    g.data.materials.append(gm)
    g['kind'] = 'solid'
    w, wm = water(col)
    w['kind'] = 'solid'
    objs += [g, w]
    if not fc.PLAIN:
        tone(mats + [gm, wm])
    # ---- the same last light as the painted town's, on this one only
    only = bpy.data.collections.new('ring_lit')
    for o in objs:
        only.objects.link(o)
    for name, e, c, ang, to in (('ring_dusk', 2.3, (255, 158, 160), .25, (-.80, .25, .42)), ('ring_sky', 1.25, (206, 154, 184), 1.2, (-.25, -.45, .85))):
        l = bpy.data.lights.new(name, 'SUN')
        l.energy, l.color, l.angle = e, tuple(lin(c)), ang
        o = bpy.data.objects.new(name, l)
        col.objects.link(o)
        o.rotation_euler = Vector(to).to_track_quat('Z', 'Y').to_euler()
        o.light_linking.receiver_collection = only
    open_ground()                                                                # (when fuji is already in the same scene)
    print('far_ring: %d houses, %d trees, %d groves, %d lamps, %d objects' % (len(idx), len(TR), len(G), len(L), len(objs)))
    return objs


def light_house(me, k):
    """a house of the catalogue for the page, its front (-y) towards the quarter: its own size, its own colours, its own lit panes.
    k 0: near, all round, with eaves (some 26 triangles); 1: front, sides and roof; 2: its front and its roof (6 to 8)"""
    n = len(me.polygons)
    co = np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get('co', co)
    co = co.reshape(-1, 3)
    mi, ar, ce, no = np.empty(n, np.int32), np.empty(n, np.float32), np.empty(n * 3, np.float32), np.empty(n * 3, np.float32)
    me.polygons.foreach_get('material_index', mi)
    me.polygons.foreach_get('area', ar)
    me.polygons.foreach_get('center', ce)
    me.polygons.foreach_get('normal', no)
    ce, no = ce.reshape(-1, 3), no.reshape(-1, 3)
    st = np.empty(n, np.int32)
    me.polygons.foreach_get('loop_start', st)
    c = np.empty(len(me.loops) * 4, np.float32)
    me.color_attributes['Col'].data.foreach_get('color', c)
    c = c.reshape(-1, 4)[st, :3]
    mean = lambda q: (c[q] * ar[q, None]).sum(0) / max(ar[q].sum(), 1e-6) if q.any() else lin((90, 64, 84))
    wall, tile = mean((mi == WALL) & (np.abs(no[:, 2]) < .3) & (ar > .15)), mean((mi == TILE) & (no[:, 2] > .3))
    x0, x1 = np.percentile(co[:, 0], (3, 97))
    y0, y1 = np.percentile(co[:, 1], (3, 97))
    zt = float(co[:, 2].max())
    q = (mi == TILE) & (no[:, 2] > .3)
    ze = float(np.percentile(ce[q, 2], 12)) if q.any() else zt * .65
    ze = min(ze, zt - 1.0)
    w, d, m = (x1 - x0) * .46, (y1 - y0) * .44, ((x0 + x1) / 2, (y0 + y1) / 2)
    B = city.Build()
    P = lambda x, y, z: (m[0] + x, m[1] + y, z)
    B.face([P(-w, -d, -2), P(w, -d, -2), P(w, -d, ze), P(-w, -d, ze)], WALL, wall)
    e, o = (.5, .35) if k < 2 else (.3, .3)
    B.face([P(-w - o, -d - e, ze - .2), P(w + o, -d - e, ze - .2), P(w + o, 0, zt), P(-w - o, 0, zt)], TILE, tile * 1.08)
    if k < 2:
        for s_ in (-1, 1):
            g = [P(s_ * w, -d, -2), P(s_ * w, d, -2), P(s_ * w, d, ze), P(s_ * w, 0, zt - .25), P(s_ * w, -d, ze)]
            B.face(g if s_ > 0 else g[::-1], WALL, wall * .85)
        B.face([P(w + o, d + e, ze - .2), P(-w - o, d + e, ze - .2), P(-w - o, 0, zt), P(w + o, 0, zt)], TILE, tile * .8)
    if k == 0:
        B.face([P(w, d, -2), P(-w, d, -2), P(-w, d, ze), P(w, d, ze)], WALL, wall * .7)
        B.face([P(-w - o, -d - e, ze - .32), P(w + o, -d - e, ze - .32), P(w + o, -d - e, ze - .2), P(-w - o, -d - e, ze - .2)], TILE, city.EDGE)
    lum = c @ np.array([.4, .5, .1])
    lit = np.flatnonzero((mi == LIT) & (np.abs(no[:, 2]) < .5) & (ar > .05) & (lum > .12))       # (its lit panes, the front's first)
    lit = lit[np.argsort(no[lit, 1] * 2 - ar[lit])]
    took = []
    for i in lit:
        if len(took) >= (4, 2, 1)[k]:
            break
        x, z = (ce[i, 0] - m[0] if abs(no[i, 1]) > .6 else ce[i, 1] - m[1]), ce[i, 2]
        if any(abs(x - a) < 1.0 and abs(z - b_) < 1.0 for a, b_ in took) or abs(x) > w - .3 or z > ze - .2:
            continue
        took.append((x, z))
        h = .48 if k < 2 else .62
        B.face([P(x - h, -d - .05, z - h), P(x + h, -d - .05, z - h), P(x + h, -d - .05, z + h), P(x - h, -d - .05, z + h)], LIT, c[i])
    return B


def coarse_ground(ob, step_a, step_r, nr):
    """every so many of the ground's points, for the page"""
    v = fc.coords(ob)
    c = np.empty(len(v) * 4, np.float32)
    ob.data.color_attributes['Col'].data.foreach_get('color', c)
    na = len(v) // nr
    ia = np.unique(np.append(np.arange(0, na, step_a), na - 1))
    ir = np.unique(np.concatenate([np.arange(0, 4), np.arange(4, nr, step_r), [nr - 1]]))
    c = c.reshape(na, nr, 4)
    for ax, k in ((0, step_a), (1, step_r)):                                     # (each point the mean of those it stands for)
        c = sum(np.roll(c, t, ax) for t in range(-(k // 2), k // 2 + 1)) / (2 * (k // 2) + 1)
    V, C = v.reshape(na, nr, 3)[np.ix_(ia, ir)], c[np.ix_(ia, ir)]
    m, n = V.shape[:2]
    i = (np.arange(m - 1)[:, None] * n + np.arange(n - 1)[None]).ravel()
    F = np.stack([i, i + n, i + n + 1, i + 1], 1)[:, ::-1]
    P = V.reshape(-1, 3)
    keep = (sector(P[:, 0], P[:, 1]) > 1.1)[F].all(1) | (P[:, 1] < 52)[F].all(1)
    o = fc.mesh('ring_ground_page', P, F[keep], ob.users_collection[0])
    fc.set_colour(o, C.reshape(-1, 4)[:, :3])
    o.data.materials.append(ob.data.materials[0])
    o['kind'] = 'solid'
    return o


def prune(me, least):
    """a mesh without its faces under `least` square metres"""
    import bmesh
    me = me.copy()
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.calc_area() < least], context='FACES')
    bm.to_mesh(me)
    bm.free()
    return me


def lighten(objs, mats, nr):
    """the same town for the page, in 150 000 triangles drawn: each house a light one of its own size, colours and lit panes, its
    front turned to the quarter (the only place it is seen from); the woods in plain heads; no lamp, no pole, no yard"""
    M = lambda n, B: city.to_mesh(n, B, mats)
    lo, hi = lin((44, 34, 62)), lin((104, 66, 96))
    heads = []
    for i in range(8):                                                           # the side seen from the quarter: a near wood has three
        rng, B = np.random.default_rng(150 + i), city.Build()                    # heads, a far one two, a tree one
        one = i >= 6
        for h in range(1 if one else 3 if i < 3 else 2):
            cx, cy = (0, 0) if one else ((h - .9) * 5.2 + rng.uniform(-1, 1), rng.uniform(-3, 3))
            R, z1, zb = (2.1, 6.6, 1.6) if one else (rng.uniform(4.6, 6.4), rng.uniform(6.2, 8.8), -.6)
            a = [math.radians(d) for d in (172, 238, 302, 368)]
            ring = [(cx + R * math.cos(t), cy + R * math.sin(t), zb + (z1 - zb) * (.42 + .08 * (q % 2))) for q, t in enumerate(a)]
            for t, (p, q) in enumerate(zip(ring, ring[1:])):
                B.face([p, q, (cx, cy, z1)], WALL, lo + (hi - lo) * (.85, .65, .45)[t])
                B.face([(cx + R * .25 * (t - 1), cy - R * .3, zb - 1), q, p], WALL, lo * (1.1, .95, .8)[t])
        heads.append(M('ring_wood_%d' % i, B))
    dome = []
    for i in range(3):                                                           # (the hillside's own, close to the eye: round heads)
        rng, B = np.random.default_rng(170 + i), city.Build()
        for h in range(3):
            cx, cy, R = (h - 1) * 5.0 + rng.uniform(-1, 1), rng.uniform(-3.5, 3.5), rng.uniform(4.2, 5.8)
            H_ = rng.uniform(6.6, 9.0)
            pr = [(.70, 0), (1.0, .38), (.72, .80), (0, 1.0)]
            a = [math.radians(d) for d in (165, 216, 270, 324, 375)]
            g = [[(cx + R * q * rng.uniform(.9, 1.1) * math.cos(t), cy + R * q * math.sin(t), -.5 + H_ * (z_ + (rng.uniform(-.05, .05) if 0 < z_ < 1 else 0))) for t in a] for q, z_ in pr]
            for u in range(3):
                for t in range(4):
                    col_ = (lo + (hi - lo) * ((.10, .45, .85)[u] + (.12, .05, -.05, -.12)[t])) * rng.uniform(.88, 1.12)
                    B.face([g[u][t], g[u][t + 1], g[u + 1][t + 1], g[u + 1][t]] if u < 2 else [g[u][t], g[u][t + 1], g[3][0]], WALL, col_)
        dome.append(M('ring_near_wood_%d' % i, B))
    rng, cache, out = np.random.default_rng(9), {}, []
    for i, o in enumerate(objs):
        nm, r = o.name.split('.')[0], math.hypot(o.location.x, o.location.y)
        if nm in ('ring_yard', 'ring_plot', 'ring_props', 'ring_pole', 'ring_lamp', 'ring_river', 'ring_bridges'):
            if nm in ('ring_river', 'ring_bridges'):
                if nm == 'ring_bridges':
                    o.data = prune(o.data, 1.2)
                out.append(o)
            continue
        if nm == 'ring_ground':
            out.append(coarse_ground(o, 11, 5, nr))
            continue
        if nm in ('ring_tree', 'ring_grove'):
            if rng.random() > ((.6 if r < 400 else .14) if nm == 'ring_tree' else (.62 if r < 450 else .34)):
                continue
            o.data = heads[(i % 3) + (3 if r > 450 else 0)] if nm == 'ring_grove' else heads[6 + i % 2]
            o.rotation_euler = (0, 0, -math.atan2(o.location.x, o.location.y) + rng.uniform(-.2, .2))
            if nm == 'ring_grove' and r < 205:
                o.data = dome[i % 3]
            if nm == 'ring_grove':
                o.scale = [v * (1.55 if r > 450 else 1.2) for v in o.scale]
            out.append(o)
            continue
        k = 0 if r < 215 else 1 if r < 400 else 2
        if nm == 'ring_house' and k == 2 and rng.random() < .40:
            continue
        key = (o.data.name, k)
        if key not in cache:
            cache[key] = M('light_%s_%d' % key, light_house(o.data, k))
        o.data = cache[key]
        o.rotation_euler = (0, 0, -math.atan2(o.location.x, o.location.y) + (.12 if i % 3 else -.10))
        out.append(o)
    return out


VIEWS = {'rail': ((0, -45, 1.7), (0, -200, 8), 24), 'left': ((-82, 36, 3), (-300, 30, 0), 24), 'joint': ((60, 40, 30), (260, 260, 0), 26), 'above': ((0, -45, 40), (60, -420, 0), 28), 'river': ((-60, -260, 45), (60, -420, -9), 30)}


def main():
    """--render DIR: the ring alone under the far sky's dome, its views; --glb: assets/world_parts/far_ring.glb"""
    a, g = fc.args()
    col = fc.fresh()
    objs = build(col)
    u = {}
    for o in objs:
        u.setdefault(o.data, []).append(o)
    n = {me: sum(len(p.vertices) - 2 for p in me.polygons) for me in u}
    print('triangles: %d in %d meshes, %d shown by instances' % (sum(n.values()), len(n), sum(n[m] * len(v) for m, v in u.items())))
    if '--glb' in a:
        mats = [bpy.data.materials[k] for k in ('ring_wall', 'ring_tile', 'ring_lit')]
        nr = len(radii())
        fc.write_glb(lighten(objs, mats, nr), os.path.join(fc.ROOT, 'assets', 'world_parts', 'far_ring.glb'), unlit=('lit',), smooth_=('ground', 'river'))
    elif g('--render'):
        d = os.path.abspath(g('--render'))
        os.makedirs(d, exist_ok=True)
        fc.dome(col)
        fc.ambient()
        fc.setup(int(g('--samples', 16)))
        cam = fc.camera('free')
        for k in (g('--only') or ','.join(VIEWS)).split(','):
            fc.look(cam, *VIEWS[k])
            fc.shoot(cam, os.path.join(d, k + '.png'), (1280, 720))


if __name__ == '__main__':
    main()
