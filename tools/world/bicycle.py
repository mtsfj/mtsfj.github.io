"""The parked bicycle under the shop window: a small-wheeled city bicycle with its basket, on its stand.

    blender -b --factory-startup -P tools/world/bicycle.py -- --render DIR [--only front,close,...] [--samples N]

Where the painting has it: the back wheel on columns 952..959, the front one on 967..976 (rows 659..694), the saddle at 960,
646, the basket to column 982. On the pavement (0.15 m) that is X 4.2 m, hubs 15.77 and 14.84 m deep, wheels of 20 inches,
a pale step-through frame, the front wheel toward the eye. Everything is built: spokes, chain, brakes, cables, wires.
Its own frame: x forward, y to the rider's left, z up, the ground under the back hub at the origin.
"""
import math
import os
import sys

import bpy  # noqa: F401
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pole_common as pc  # noqa: E402
from pole_common import Geo, bend, cloth, glass, glow, light, pbr  # noqa: E402

AT, LEAN = (4.17, 15.77, .15), math.radians(-4.5)
R, WB = .262, .93                                            # tyre radius, wheelbase
HUB = (Vector((0, 0, R)), Vector((WB, 0, R)))
BB = Vector((.372, 0, .268))
SEAT = Vector((.262, 0, .555))
HEAD0, HEAD1 = Vector((.767, 0, .56)), Vector((.722, 0, .685))
RING, COG, PITCH, CY = .0808, .0283, .0127, -.046            # chainring, cog, chain pitch, the chain's plane


def mats():
    m = {}
    P = lambda k, *a, **kw: m.__setitem__(k, pbr('k_' + k, *a, **{**dict(grime=.35, streak=0, damp=.4), **kw}))
    P('paint', (174, 180, 198), (156, 162, 184), wear=(120, 84, 72), wear_amt=.35, rough=.28, bump=.015, grain_amt=.05, spec=.5, coat=.5, tone=.03)
    P('teal', (74, 132, 136), (58, 110, 118), wear=(150, 160, 160), rough=.35, bump=.02, grain_amt=.06, coat=.3)
    P('chrome', (206, 204, 212), (176, 174, 186), wear=(150, 100, 78), wear_amt=.3, rough=.2, metal=1, bump=.01, grain_amt=.05, ao=False)
    P('steel', (150, 148, 156), (118, 116, 126), wear=(134, 92, 74), rough=.4, metal=.9, bump=.03, grain_amt=.1)
    P('chain', (112, 100, 96), (82, 72, 70), wear=(170, 160, 156), rough=.42, metal=.85, bump=.02)
    P('tyre', (44, 42, 48), (34, 32, 38), wear=(96, 90, 94), rough=.88, bump=.1, spec=.15)
    P('wall', (132, 110, 90), (112, 92, 76), rough=.85, bump=.08, spec=.15)
    P('rubber', (40, 38, 44), (30, 28, 34), rough=.75, bump=.05, spec=.2)
    P('saddle', (62, 56, 58), (46, 42, 46), wear=(136, 104, 84), wear_amt=.7, rough=.42, bump=.12)
    P('grip', (66, 58, 58), (50, 44, 46), wear=(136, 108, 90), rough=.55, bump=.12)
    P('wire', (62, 66, 88), (46, 50, 70), wear=(150, 140, 140), rough=.45, metal=.5, bump=.02)
    P('red', (188, 46, 42), rough=.18, bump=0, grain_amt=.03, ao=False); P('amber', (232, 148, 48), rough=.18, bump=0, grain_amt=.03, ao=False)
    P('white', (228, 226, 220), rough=.4, bump=.01, ao=False); P('ink', (38, 40, 60), rough=.6, bump=0, ao=False)
    P('paper', (190, 154, 112), (168, 132, 94), rough=.9, bump=.15, ao=False); P('leek', (120, 158, 84), (78, 122, 66), rough=.5, bump=.05, ao=False)
    P('leekw', (230, 228, 206), rough=.45, bump=.03, ao=False); P('yellow', (226, 178, 70), rough=.5, bump=.02, ao=False)
    m['lens'] = glass('k_lens', dust=.02); m['cloth'] = cloth('k_cloth', (92, 116, 170), (74, 96, 150), .1)
    m['bulb'] = glow('k_bulb', (214, 196, 176), .5)
    return m


def ring(c, r, n, a0=0.0, a1=360.0, y=0.0):
    return [(c.x + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)), y, c.z + r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + (0 if a1 - a0 == 360 else 1))]


def wheel(g, M, c, front):
    """Tyre with its tread and tan walls, rim with its brake track, 28 crossed spokes and their nipples, hub, axle, valve."""
    g.push(Matrix.Translation(c) @ Matrix.Rotation(math.pi / 2, 4, 'X')); rt = .0215; rc = R - rt - .001
    arcp = lambda a0, a1, n, k=1.0: [(rc + rt * k * math.cos(math.radians(a0 + (a1 - a0) * i / n)), rt * k * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]
    g.lathe(M['tyre'], [arcp(-84, 84, 16)], None, 96, .5)
    g.lathe(M['wall'], [arcp(84, 146, 7)], None, 96, .5); g.lathe(M['wall'], [arcp(-146, -84, 7)], None, 96, .5)
    for s in (-1, 1):
        g.lathe(M['tyre'], [arcp(s * 82, s * 88, 2, 1.02)], None, 96, .4)
    n = 84
    for i in range(n):                                       # tread blocks
        a = 2 * math.pi * i / n
        for s, off in ((-1, 0), (1, .5), (-2.1, .5), (2.1, 0)):
            q = a + off * 2 * math.pi / n; t = math.radians(s * 17); rr = rc + rt * math.cos(t)
            g.push(Matrix.Rotation(q, 4, 'Z') @ Matrix.Translation((rr, 0, rt * math.sin(t))) @ Matrix.Rotation(-t, 4, 'Y') @ Matrix.Rotation(.35 * (1 if s > 0 else -1), 4, 'X'))
            g.box(M['tyre'], (-.002, -.0058, -.0040), (.0016, .0058, .0040), .0007); g.pop()
    r0, r1 = rc - .020, rc - .034                            # the rim: a hooked channel
    g.lathe(M['chrome'], [[(r0 + .006, -.0135), (r0, -.0145), (r1 + .003, -.0130)], [(r1 + .003, -.0130), (r1, -.007), (r1 - .0015, 0), (r1, .007), (r1 + .003, .0130)],
                          [(r1 + .003, .0130), (r0, .0145), (r0 + .006, .0135)], [(r0 + .006, .0135), (r0 - .002, .009), (r0 - .002, -.009), (r0 + .006, -.0135)]], None, 96, .5)
    fl, hr = .031, .0215
    g.lathe(M['steel'], [[(.0065, -.052), (.0115, -.050), (.0115, -fl - .003)], [(.0115, -fl - .003), (hr + .004, -fl - .0015)], ['e', (hr + .004, -fl - .0015), (hr + .004, -fl + .0015)], [(hr + .004, -fl + .0015), (.0125, -fl + .005), (.0105, 0), (.0125, fl - .005), (hr + .004, fl - .0015)],
                         ['e', (hr + .004, fl - .0015), (hr + .004, fl + .0015)], [(hr + .004, fl + .0015), (.0115, fl + .003)], [(.0115, fl + .003), (.0115, .050), (.0065, .052)]], None, 28, .5)
    g.cyl(M['steel'], (0, 0, -.076), (0, 0, .076), .0048, seg=14)
    for s in (-1, 1):
        g.cyl(M['steel'], (0, 0, s * .060), (0, 0, s * .069), .0098, seg=6, bev=.0015); g.cyl(M['steel'], (0, 0, s * .057), (0, 0, s * .060), .0115, seg=18, bev=.0008)
        g.lathe(M['chrome'], [[(.0085, 0), (.0085, .004), (.006, .0085), (0, .0098)]], Matrix.Translation((0, 0, s * .069)) @ (Matrix() if s > 0 else Matrix.Rotation(math.pi, 4, 'X')), 14)
    k = 14
    for s in (-1, 1):
        for i in range(k):
            lead = 1 if i % 2 else -1; b = 2 * math.pi * (i + (.5 if s > 0 else 0)) / k; e = b + lead * 1.18
            p = (hr * math.cos(e), hr * math.sin(e), s * (fl + .0018 * lead)); q = ((r1 + .001) * math.cos(b), (r1 + .001) * math.sin(b), s * .0035)
            g.tube(M['chrome'], [p, q], .00115, 6, caps=False)
            d = (Vector(p) - Vector(q)).normalized(); g.cyl(M['steel'], q, Vector(q) + d * .012, .0021, seg=8, bev=.0004)
            g.ball(M['steel'], (p[0], p[1], p[2] + s * .001), .0021, 8, 4)
    g.tube(M['steel'], [(r1, 0, 0), (r1 - .030, 0, 0)], .0028, 10); g.cyl(M['rubber'], (r1 - .028, 0, 0), (r1 - .038, 0, 0), .0038, .003, 12)
    for a in (2.2, 2.2 + math.pi):                           # the amber reflectors in the spokes
        g.push(Matrix.Rotation(a, 4, 'Z') @ Matrix.Translation((.155, 0, 0)))
        g.prism(M['amber'], [(-.013, -.030), (.013, -.034), (.016, 0), (.013, .034), (-.013, .030), (-.016, 0)], -.006, .006, .002); g.box(M['white'], (-.004, -.036, -.007), (.004, .036, .007), .001); g.pop()
    g.pop()


def guard(g, m, c, a0, a1, r=None, w=.0265, hang=0.0):
    """A rolled steel mudguard: a curved section swept over the wheel, its two rolled edges, a rivet or two."""
    r = r or R + .014; n = 40
    f = lambda s, t: (c.x + (r + .010 * math.cos((s - .5) * 2.4) - .010) * math.cos(math.radians(a0 + (a1 - a0) * t)), (s - .5) * 2 * w,
                      c.z + (r + .010 * math.cos((s - .5) * 2.4) - .010) * math.sin(math.radians(a0 + (a1 - a0) * t)))
    g.grid(m, f, 8, n, True, .5); f2 = lambda s, t: tuple(Vector(f(s, t)) + (c - Vector((f(s, t)[0], c.y, f(s, t)[2]))).normalized() * .0016)
    g.grid(m, f2, 8, n, True, .5)
    for s in (0, 1):
        g.tube(m, [f(s, i / n) for i in range(n + 1)], .0021, 8, pv=.5)
    for t in (0, 1):
        g.tube(m, [f(i / 8, t) for i in range(9)], .0021, 8, pv=.5)


def stays(g, M, c, a, w=.0265):
    """A mudguard's wire stay, from the axle to its edge, both sides."""
    q = math.radians(a); rr = R + .006
    for s in (-1, 1):
        e = (c.x + rr * math.cos(q), s * (w + .001), c.z + rr * math.sin(q)); g.tube(M['chrome'], bend([(c.x, s * .0635, c.z), (c.x + .03 * math.cos(q), s * .062, c.z + .03 * math.sin(q)), e], .02), .0019, 8)
        g.cyl(M['steel'], (e[0], e[1] - s * .003, e[2]), (e[0], e[1] + s * .004, e[2]), .0042, seg=6, bev=.0008)


def frame(g, M):
    """The step-through frame: tubes, sleeves at every joint, drop-outs, the fork with its raked legs and crown."""
    m = M['paint']
    lug = lambda p, d, r, L: g.cyl(m, Vector(p) - Vector(d).normalized() * L / 2, Vector(p) + Vector(d).normalized() * L / 2, r, seg=22, bev=.002, pv=.5)
    T = lambda pts, r, seg=18, flat=1.0: g.tube(m, pts, r, seg, pv=.5, flat=flat)
    T([BB, SEAT], .0142); T(bend([HEAD0 + Vector((-.004, 0, .022)), (.668, 0, .405), (.520, 0, .302), BB], .16, 12), .0155, 20)
    T(bend([HEAD1 + Vector((.004, 0, -.028)), (.640, 0, .505), (.500, 0, .432), (.302, 0, .452)], .16, 12), .0115)
    g.cyl(m, HEAD0, HEAD1, .0180, seg=24, bev=.003, pv=.5); ax = HEAD1 - HEAD0
    for p, k in ((HEAD0, -1), (HEAD1, 1)):
        g.cyl(M['chrome'], p, p + ax.normalized() * k * .011, .0195, .016, 24)
    lug(HEAD0 + ax * .16, ax, .0198, .020); lug(HEAD0 + ax * .84, ax, .0198, .020)
    g.push(Matrix.Translation(BB) @ Matrix.Rotation(math.pi / 2, 4, 'X')); g.cyl(m, (0, 0, -.036), (0, 0, .036), .0205, seg=26, bev=.002, pv=.5)
    for s in (-1, 1):
        g.cyl(M['steel'], (0, 0, s * .036), (0, 0, s * .041), .0185, seg=20, bev=.001)
    g.pop(); sd = SEAT - BB
    lug(SEAT - sd.normalized() * .010, sd, .0170, .034); lug(BB + sd.normalized() * .025, sd, .0163, .012); lug((.302, 0, .452), sd, .0163, .03)
    for s in (-1, 1):                                        # chain stays, seat stays, their drop-outs
        hub = HUB[0] + Vector((0, s * .057, 0))
        T(bend([BB + Vector((-.012, s * .016, 0)), (.270, s * .036, .268), hub + Vector((.028, 0, 0))], .06), .0085, 14)
        T(bend([SEAT + Vector((-.006, s * .014, -.018)), (.196, s * .036, .470), hub + Vector((.018, 0, .030))], .05), .0070, 14)
        g.push(Matrix.Translation(hub) @ Matrix.Rotation(math.pi / 2, 4, 'X')); g.prism(m, [(-.016, -.012), (.012, -.014), (.036, -.006), (.036, .006), (.026, .034), (.012, .036), (-.004, .016), (-.016, .012)], -.0025, .0025, .0008, .5); g.pop()
    T([(.306, -.030, .268), (.306, .030, .268)], .006, 12); T([(.203, -.033, .478), (.203, .033, .478)], .0055, 12)
    d = ax.normalized(); cr = HEAD0 - d * .024               # the fork
    g.cyl(m, cr - d * .012, HEAD0 - d * .010, .0165, seg=22, pv=.5); g.box(m, (cr.x - .014, -.043, cr.z - .012), (cr.x + .014, .043, cr.z + .010), .006, .5)
    for s in (-1, 1):
        a = Vector((cr.x, s * .037, cr.z)); hub = HUB[1] + Vector((0, s * .055, 0)); k = a - d * .17
        pts = [a * (1 - t) ** 2 + k * 2 * t * (1 - t) + hub * t * t for t in (i / 16 for i in range(17))]
        g.tube(m, pts, [.0098 - .0030 * i / 16 for i in range(17)], 14, pv=.5)
        g.push(Matrix.Translation(hub) @ Matrix.Rotation(math.pi / 2, 4, 'X')); g.prism(m, [(-.013, -.010), (.010, -.012), (.013, .008), (.002, .022), (-.012, .024)], -.0025, .0025, .0008, .5); g.pop()
    # the head badge, a maker's band (no name), the town's registration sticker
    g.push(Matrix.Translation(HEAD0 + ax * .5 + Vector((.0178, 0, .004))) @ Matrix.Rotation(math.pi / 2 - .34, 4, 'Y')); g.prism(M['teal'], [(.013 * math.cos(t), .009 * math.sin(t)) for t in (i * math.pi / 10 for i in range(20))], 0, .002, .0006); g.pop()
    for t in (.40, .48):
        p = BB.lerp(SEAT, t); g.cyl(M['teal'], p, p + sd.normalized() * .010, .0147, seg=24, bev=.0004)
    p = BB.lerp(SEAT, .22); g.cyl(M['yellow'], p, p + sd.normalized() * .024, .0146, seg=24, bev=.0003)


def drive(g, M):
    """Cranks, chainring with its teeth, cog, pedals; the chain, link by link, along its two runs; its guard."""
    c0, c1 = Vector((BB.x, CY, BB.z)), Vector((0, CY, R)); st = M['steel']
    fr = lambda c: Matrix.Translation(c) @ Matrix.Rotation(math.pi / 2, 4, 'X')

    def gear(c, r, n, spider):
        g.push(fr(c)); pts = []
        for i in range(n):
            for k, q in ((0, -.0040), (.28, .0008), (.42, .0040), (.58, .0040), (.72, .0008)):
                a = 2 * math.pi * (i + k) / n; pts.append(((r + q) * math.cos(a), (r + q) * math.sin(a)))
        inner = .66 if spider else .30
        for i in range(len(pts)):                            # a toothed ring, open in its middle
            j = (i + 1) % len(pts); a, b = pts[i], pts[j]; ia, ib = [tuple(v * inner * r / math.hypot(*q) for v in q) for q in (a, b)]
            g.prism(st, [ia, ib, b, a], -.0011, .0011, 0, .5)
        g.lathe(st, [[(inner * r, -.0018), (inner * r + .003, -.0018)], [(inner * r, .0018), (inner * r + .003, .0018)], [(inner * r, -.0018), (inner * r, .0018)]], None, 40, .5)
        if spider:
            for k in range(5):
                a = 2 * math.pi * k / 5; g.push(Matrix.Rotation(a, 4, 'Z')); g.box(st, (.012, -.006, -.003), (r * .72, .006, .003), .0015); g.cyl(M['chrome'], (r * .70, 0, .003), (r * .70, 0, .006), .0045, seg=12, bev=.0008); g.pop()
        g.cyl(st, (0, 0, -.006), (0, 0, .008), .019 if spider else .012, seg=24); g.pop()
    gear(c0, RING, 40, True); gear(c1, COG, 14, False)
    g.push(fr(Vector((0, .050, R)))); g.cyl(M['steel'], (0, 0, -.008), (0, 0, .010), .046, seg=40, bev=.003); g.cyl(M['chrome'], (0, 0, -.0125), (0, 0, -.008), .036, seg=36); g.pop()       # the band brake's drum
    # the chain's path: two tangents, two arcs
    L = c0.x - c1.x; dz = c0.z - c1.z; base = math.atan2(dz, L); D_ = math.hypot(L, dz); t = math.acos((RING - COG) / D_)
    path = []
    P = lambda c, r, a: Vector((c.x + r * math.cos(a), CY, c.z + r * math.sin(a)))
    p_top1, p_top0 = P(c1, COG, base + t), P(c0, RING, base + t); p_bot0, p_bot1 = P(c0, RING, base - t), P(c1, COG, base - t)
    n = 60; path += [p_top1.lerp(p_top0, i / n) for i in range(n)]
    span = 2 * t; path += [P(c0, RING, base + t - span * i / 120) for i in range(120)]
    path += [p_bot0.lerp(p_bot1, i / n) - Vector((0, 0, .006 * math.sin(math.pi * i / n))) for i in range(n)]
    span2 = 2 * math.pi - 2 * t; path += [P(c1, COG, base - t - span2 * i / 60) for i in range(61)]
    acc = [0.0]
    for a, b in zip(path, path[1:]):
        acc.append(acc[-1] + (b - a).length)
    N = round(acc[-1] / PITCH / 2) * 2; step = acc[-1] / N; pins = []; j = 0
    for i in range(N):
        s = i * step
        while acc[j + 1] < s:
            j += 1
        pins.append(path[j].lerp(path[j + 1], (s - acc[j]) / max(acc[j + 1] - acc[j], 1e-9)))
    for i in range(N):
        p, q = pins[i], pins[(i + 1) % N]; d = q - p; a = math.atan2(d.z, d.x); l = d.length
        g.push(Matrix.Translation(p) @ Matrix.Rotation(math.pi / 2, 4, 'X') @ Matrix.Rotation(a, 4, 'Z'))
        h = .0040; pl = [(h * math.cos(w), h * math.sin(w)) for w in (math.pi / 2 + k * math.pi / 4 for k in range(5))] + [(l * .5, -h * .62)] + [(l + h * math.cos(w), h * math.sin(w)) for w in (-math.pi / 2 + k * math.pi / 4 for k in range(5))] + [(l * .5, h * .62)]
        o = .0033 if i % 2 else .0021
        for s in (-1, 1):
            g.prism(M['chain'], pl, s * o - .0006, s * o + .0006, .0002)
        g.cyl(M['chain'], (0, 0, -.0044), (0, 0, .0044), .0014, seg=8, bev=.0003); g.cyl(M['chain'], (0, 0, -.0017), (0, 0, .0017), .0036, seg=10, bev=.0003); g.pop()
    # the guard over the top run: a pressed strip, its slot, its clips
    th = base + t; off = lambda c, r, k=0: P(c, r + .013, th + k); y = CY - .010
    top = [off(c1, COG, .5), off(c1, COG), off(c0, RING), off(c0, RING, -.35), off(c0, RING, -.7), off(c0, RING, -1.05), off(c0, RING, -1.4)]
    low = [P(c0, RING - .010, th - 1.4), P(c0, RING - .010, th - 1.05), P(c0, RING - .010, th - .7), P(c0, RING - .010, th - .35), P(c0, RING - .010, th), P(c1, COG - .010, th), P(c1, COG - .010, th + .5)]
    g.push(Matrix.Translation((0, y, 0)) @ Matrix.Rotation(math.pi / 2, 4, 'X')); g.prism(M['teal'], [(v.x, v.z) for v in top + low], 0, .0018, .0006); g.pop()
    g.tube(M['teal'], [(v[0], y - .0006, v[2]) for v in bend([tuple(v) for v in top], .02)], .0026, 8)
    for x in (.09, .28):
        z = c1.z + COG + (RING - COG) * x / L; g.cyl(M['chrome'], (x, y - .0022, z), (x, y - .0050, z), .0045, seg=12, bev=.0008); g.box(st, (x - .005, y, z - .004), (x + .005, -.036, z + .001), .0008)
    # cranks and pedals
    for s, a in ((-1, math.radians(-38)), (1, math.radians(142))):
        d = Vector((math.cos(a), 0, math.sin(a))); b = BB + Vector((0, s * .058, 0)); e = b + d * .140 + Vector((0, s * .012, 0))
        g.beam(M['chrome'], b - d * .012, e + d * .012, .010, .021, up=(d.z, 0, -d.x), bev=.004)
        g.cyl(M['chrome'], b + Vector((0, -s * .012, 0)), b + Vector((0, s * .010, 0)), .0145, seg=22, bev=.002); g.cyl(M['steel'], b + Vector((0, s * .010, 0)), b + Vector((0, s * .013, 0)), .008, seg=6)
        g.cyl(M['steel'], e, e + Vector((0, s * .092, 0)), .0050, seg=14)
        g.push(Matrix.Translation(e + Vector((0, s * .052, 0))) @ Matrix.Rotation(.12 * s, 4, 'Y'))
        for x in (-.036, .036):
            g.box(M['rubber'], (x - .0125, -.038, -.0105), (x + .0125, .038, .0105), .004)
            for k in range(7):
                g.box(M['rubber'], (x - .013, -.034 + k * .0105, -.0118), (x + .013, -.030 + k * .0105, .0118), .001)
            g.box(M['amber'], (x + math.copysign(.0125, x), -.022, -.006), (x + math.copysign(.0150, x), .022, .006), .001)
        for yy in (-.041, .041):
            g.box(st, (-.049, yy - .0016, -.008), (.049, yy + .0016, .008), .001)
        g.cyl(st, (0, -.042, 0), (0, .042, 0), .0085, seg=16); g.pop()


def saddle(g, M):
    """The sprung leather saddle, its rails and coils, the post and its clamp, a little tool bag."""
    d = (SEAT - BB).normalized(); top = SEAT + d * .118
    g.cyl(M['chrome'], SEAT - d * .02, top, .0122, seg=20); g.cyl(M['steel'], SEAT - d * .002, SEAT + d * .013, .0182, seg=22, bev=.002)
    g.cyl(M['steel'], SEAT + d * .005 + Vector((-.024, -.014, 0)), SEAT + d * .005 + Vector((-.024, .014, 0)), .004, seg=10); g.box(M['steel'], (SEAT.x - .032, -.006, SEAT.z + .0), (SEAT.x - .012, .006, SEAT.z + .012), .002)
    x0, z0 = top.x + .010, top.z + .048; L = .250

    def skin(s, t, k=0.0):
        """t from the nose (0) to the back (1), s across."""
        u = (s - .5) * 2; w = .017 + .060 * max(0, (t - .30) / .70) ** 1.25 - .010 * max(0, t - .9) * 10 * .35; w = w * (1 - .55 * max(0, .06 - t) / .06)
        x = x0 + .135 - L * t; h = -.013 * math.sin(math.pi * min(1, t * 1.05)) + .022 * t ** 2.2 + .006
        drop = (.036 + .022 * t) * abs(u) ** 3.0; return (x - (.012 * abs(u) ** 2 if t > .9 else 0) * (t - .9) * 10 + 0, u * (w - k), z0 + h - drop - k)
    g.grid(M['saddle'], skin, 18, 34, True, .5); g.grid(M['saddle'], lambda s, t: skin(s, t, .004), 18, 34, True, .4)
    rim_ = [skin(0, i / 34) for i in range(35)] + [skin(i / 18, 1) for i in range(1, 19)] + [skin(1, 1 - i / 34) for i in range(1, 35)]
    g.tube(M['saddle'], rim_, .0032, 8, pv=.3)
    for q in (.2, .35, .5, .65, .8):                         # the rivets along its back, the stitched line round its edge
        g.ball(M['chrome'], Vector(skin(q, .955)) + Vector((0, 0, .0008)), .0036, 12, 6)
    for q in (.035, .965):
        for i in range(26):
            p, r = Vector(skin(q, .08 + .034 * i)), Vector(skin(q, .098 + .034 * i)); o = Vector((0, math.copysign(.0012, q - .5), 0)); g.tube(M['wall'], [p + o, r + o], .0009, 5)
    for s in (-1, 1):
        g.tube(M['chrome'], bend([(x0 + .118, s * .006, z0 - .010), (x0 + .05, s * .016, z0 - .034), (x0 - .04, s * .030, z0 - .036), (x0 - .072, s * .034, z0 - .046)], .03), .0030, 10)
        cx, cy = x0 - .074, s * .034; n = 90                 # the coil springs
        g.tube(M['chrome'], [(cx + .0125 * math.cos(i * .42), cy + .0125 * math.sin(i * .42), z0 - .050 + .046 * i / n) for i in range(n + 1)], .0021, 7)
        for z in (z0 - .053, z0 - .006):
            g.cyl(M['steel'], (cx, cy, z), (cx, cy, z + .003), .0155, seg=18, bev=.0008)
    g.box(M['steel'], (top.x - .016, -.022, top.z - .012), (top.x + .016, .022, top.z + .016), .005)
    for s in (-1, 1):
        g.cyl(M['steel'], (top.x, s * .022, top.z + .002), (top.x, s * .030, top.z + .002), .0075, seg=6, bev=.001)


def bars(g, M):
    """The stem, the swept handlebar, grips, levers, bell, the cables; the lamp and its bracket."""
    d = (HEAD1 - HEAD0).normalized(); s0 = HEAD1 + d * .010; s1 = HEAD1 + d * .082
    g.cyl(M['steel'], HEAD1 + d * .010, HEAD1 + d * .019, .0165, seg=8, bev=.001); g.cyl(M['chrome'], s0, s1, .0108, seg=20)
    cl = s1 + Vector((.020, 0, .004)); g.tube(M['chrome'], bend([tuple(s1 - d * .010), tuple(s1 + d * .006), tuple(cl)], .012), .0112, 16); g.cyl(M['chrome'], cl + Vector((0, -.021, 0)), cl + Vector((0, .021, 0)), .0165, seg=22, bev=.002)
    g.cyl(M['steel'], cl + Vector((.012, 0, -.018)), cl + Vector((.012, 0, -.008)), .004, seg=6)
    half = [(cl.x, 0, cl.z), (cl.x + .006, .060, cl.z + .002), (cl.x + .008, .135, cl.z + .030), (cl.x - .040, .215, cl.z + .042), (cl.x - .165, .252, cl.z + .026)]
    pts = [(x, -y, z) for x, y, z in half[:0:-1]] + half; P = bend(pts, .055, 8); g.tube(M['chrome'], P, .0108, 16)
    for s in (-1, 1):
        a, b = Vector((cl.x - .062, s * .2215, cl.z + .0392)), Vector((cl.x - .172, s * .2540, cl.z + .0252)); v = (b - a).normalized()
        g.cyl(M['grip'], a, b, .0158, .0165, 22, .003)
        for k in range(9):
            q = a.lerp(b, .08 + .10 * k); g.cyl(M['grip'], q, q + v * .004, .0172, seg=22, bev=.0014)
        g.cyl(M['chrome'], b, b + v * .004, .0165, seg=20, bev=.0015)
        c = a - v * .018; g.cyl(M['steel'], c - v * .008, c + v * .008, .0142, seg=18)                 # the lever, its pivot, its cable
        piv = c + Vector((.024, 0, -.008)); g.beam(M['steel'], c, piv, .014, .010); g.cyl(M['steel'], piv + Vector((0, 0, -.006)), piv + Vector((0, 0, .006)), .005, seg=10)
        g.tube(M['chrome'], bend([tuple(piv), tuple(piv + v * .035 + Vector((.012, 0, -.006))), tuple(piv + v * .110 + Vector((.010, 0, -.010)))], .03), [.0052] * len(bend([tuple(piv), tuple(piv + v * .035 + Vector((.012, 0, -.006))), tuple(piv + v * .110 + Vector((.010, 0, -.010)))], .03)), 10, flat=.55)
        if s < 0:                                            # right hand: the front brake
            e = (HEAD0.x + .030, -.012, HEAD0.z - .022); mid = [(piv.x + .055, s * .17, cl.z + .060), (cl.x + .075, s * .06, cl.z + .020), (HEAD0.x + .055, -.020, HEAD0.z + .055)]
        else:                                                # left: the back one, along the frame
            e = (.055, .062, R + .044); mid = [(piv.x + .055, s * .17, cl.z + .058), (cl.x + .062, s * .055, cl.z + .008), (HEAD1.x - .015, .024, HEAD1.z - .040), (.640, .016, .488), (.500, .015, .418), (.330, .020, .430), (.215, .040, .420)]
        g.tube(M['rubber'], bend([tuple(piv + Vector((.004, 0, 0)))] + mid + [e], .07, 8), .0027, 8)
    for t in ((.640, .0, .505), (.500, 0, .432), (.380, 0, .444)):
        g.cyl(M['chrome'], (t[0] - .004, 0, t[2]), (t[0] + .004, 0, t[2]), .0128, seg=18, bev=.0008)
    b = Vector((cl.x + .008, .100, cl.z + .034)); g.cyl(M['steel'], b - Vector((0, 0, .016)), b, .004, seg=8)                       # the bell
    g.push(Matrix.Translation(b)); g.lathe(M['chrome'], [[(.0225, 0), (.0225, .006), (.019, .014), (.010, .0195), (0, .021)], [(.0225, 0), (.020, 0)]], None, 28); g.ball(M['steel'], (0, 0, .021), .0032, 10, 6)
    g.box(M['steel'], (-.030, -.004, .001), (-.014, .004, .004), .001); g.pop()
    lx = HEAD0.x + .054; lz = HEAD0.z - .018                 # the lamp, low on the crown, under the basket
    g.beam(M['steel'], (HEAD0.x + .012, 0, HEAD0.z - .026), (lx + .004, 0, lz - .020), .016, .003); g.push(Matrix.Translation((lx, 0, lz)) @ Matrix.Rotation(math.pi / 2 + .10, 4, 'Y'))
    g.lathe(M['chrome'], [[(0, -.022), (.012, -.020), (.022, -.008), (.0265, .010), (.0275, .022)], ['e', (.0275, .022), (.0285, .024), (.0275, .027), (.025, .027)], [(.025, .027), (.018, .008), (0, .001)]], None, 28); g.ball(M['bulb'], (0, 0, .010), .0052, 12, 8)
    g.lathe(M['lens'], [[(.0252, .0255), (.016, .029), (0, .0305)]], None, 28); g.pop()


def brakes(g, M):
    """The front caliper with its blocks, the back band brake's arm, the ring lock, the stand, the rack, the lamps' wire."""
    st = M['steel']; c = Vector((HEAD0.x + .020, 0, HEAD0.z - .030)); rimz = R + (R - .058)
    g.cyl(M['chrome'], c + Vector((-.02, 0, 0)), c + Vector((.014, 0, 0)), .004, seg=10)
    q = (Vector((c.x, 0, c.z)) - HUB[1]).normalized(); pad = HUB[1] + q * (R - .040)
    for s in (-1, 1):
        arm = bend([(c.x + .004, -s * .010, c.z + .016), (c.x + .004, s * .034, c.z + .004), (pad.x + .004, s * .036, pad.z + .018), (pad.x, s * .024, pad.z)], .016); g.tube(M['chrome'], arm, .0052, 10, flat=.7)
        g.push(Matrix.Translation((pad.x, s * .0195, pad.z)) @ Matrix.Rotation(math.atan2(q.x, q.z), 4, 'Y')); g.box(M['rubber'], (-.024, -.005, -.0055), (.024, .005, .0055), .002); g.pop()
    g.cyl(M['chrome'], c + Vector((.014, 0, 0)), c + Vector((.020, 0, 0)), .0085, seg=6, bev=.001)
    g.beam(M['chrome'], (.012, .058, R + .046), (.150, .046, R + .018), .003, .014); g.beam(st, (.052, .062, R + .044), (.030, .060, R + .010), .003, .012)
    # the ring lock on the seat stays, its key
    m = SEAT.lerp(HUB[0] + Vector((.018, 0, .03)), .42); up = (HUB[0] - m).normalized()
    fr = Matrix.Translation(m + up * .004) @ Matrix.Rotation(math.atan2(-up.x, -up.z), 4, 'Y'); g.push(fr)
    pts = [(0, .043 * math.sin(a), -.030 + .052 * math.cos(a) * .8) for a in (math.radians(-142 + 284 * i / 24) for i in range(25))]; g.tube(st, pts, .0072, 12)
    g.box(M['rubber'], (-.012, .034, -.052), (.012, .056, .004), .004); g.cyl(M['chrome'], (0, .056, -.022), (0, .060, -.022), .006, seg=16); g.box(M['teal'], (-.0012, .060, -.030), (.0012, .084, -.014), .001); g.pop()
    # the side stand, down on the left
    g.box(st, (.268, .010, .238), (.300, .044, .256), .003); p = [(.284, .046, .250), (.268, .066, .238), (.205, .1165, .020), (.196, .128, .006)]; g.tube(M['chrome'], bend(p, .02), .0062, 12); g.cyl(M['rubber'], (.201, .121, .013), (.191, .133, .002), .0085, seg=12)
    n = 26; g.tube(st, [Vector((.279, .056, .246)).lerp(Vector((.250, .078, .160)), i / n) + Vector((.0065 * math.cos(i * 1.5), .0065 * math.sin(i * 1.5), 0)) for i in range(n + 1)], .0013, 5)
    # the rack over the back wheel: its loop, cross wires, legs, the spring clip, a folded strap
    zr = 2 * R + .046
    loop = bend([(.150, -.055, zr), (-.150, -.055, zr + .004), (-.178, 0, zr + .004), (-.150, .055, zr + .004), (.150, .055, zr), (.172, 0, zr), (.150, -.055, zr)], .035); g.tube(M['chrome'], loop, .0048, 12)
    for x in (-.110, -.035, .040, .110):
        g.tube(M['chrome'], [(x, -.055, zr + .001), (x, .055, zr + .001)], .0032, 8)
    for y in (-.018, .018):
        g.tube(M['chrome'], [(-.172, y, zr + .003), (.166, y, zr - .001)], .0032, 8)
    for s in (-1, 1):
        for x in (-.085, .055):
            g.tube(M['chrome'], bend([(x, s * .055, zr), (x * .8, s * .062, zr - .06), (.0, s * .066, R + .012)], .04), .0036, 10)
        g.tube(M['chrome'], [(.165, s * .030, zr), (.212, s * .026, .500)], .0036, 8)
        g.cyl(st, (0, s * .064, R + .012), (0, s * .072, R + .012), .006, seg=6, bev=.001)
    g.tube(M['chrome'], bend([(.120, -.040, zr + .004), (.118, -.040, zr + .018), (-.080, -.030, zr + .016), (-.080, .030, zr + .016), (.118, .040, zr + .018), (.120, .040, zr + .004)], .012), .0028, 8)
    for y in (-.040, .040):
        g.tube(st, [(.120 + .006 * math.cos(i * .9), y * (.75 + .25 * i / 30), zr + .006 + .006 * math.sin(i * .9)) for i in range(31)], .0012, 5)
    # the back reflector, the wire to the lamp
    a = math.radians(158); p = HUB[0] + Vector((math.cos(a), 0, math.sin(a))) * (R + .016)
    g.push(Matrix.Translation(p) @ Matrix.Rotation(-(math.pi - a) - math.pi / 2, 4, 'Y')); g.cyl(M['chrome'], (0, 0, .0), (0, 0, .010), .024, seg=28, bev=.002); g.cyl(M['red'], (0, 0, .009), (0, 0, .015), .0215, seg=28, bev=.004)
    for k in range(3):
        g.tube(M['red'], [((.005 + .006 * k) * math.cos(t), (.005 + .006 * k) * math.sin(t), .015) for t in (i * math.pi / 10 for i in range(20))], .0010, 5, True)
    g.pop()


def basket(g, M):
    """The wire basket: a rolled rim, a mesh of real wires, tapered; its stay to the axle; bread, leeks and a cloth in it."""
    x0, x1, hw, z0, z1 = .802, 1.062, .168, .568, .775; k = .80; cx = (x0 + x1) / 2; W_ = M['wire']

    def side(u, t):
        """u round the basket (0..4, a corner each), t up."""
        f = k + (1 - k) * t; i = int(u) % 4; r = u - int(u); c = [(x0, -hw), (x1, -hw), (x1, hw), (x0, hw)]; a, b = c[i], c[(i + 1) % 4]
        return (cx + (a[0] + (b[0] - a[0]) * r - cx) * f, (a[1] + (b[1] - a[1]) * r) * f, z0 + (z1 - z0) * t)
    rd = lambda t, r=.03: bend([side(.5, t), side(1, t), side(2, t), side(3, t), side(4, t), side(.5, t)], r, 6)
    g.tube(M['chrome'], rd(1.0), .0044, 10)
    for i in range(1, 10):
        g.tube(W_, rd(i / 10), .0021 if i not in (6,) else .0032, 7)
    g.tube(W_, rd(0.0), .0032, 8)
    nx, ny = 11, 14
    for i in range(nx + 1):
        for s0 in (0, 2):
            u = s0 + .10 + .80 * i / nx; g.tube(W_, [side(u, 0), side(u, 1)], .0017, 6)
    for i in range(ny + 1):
        for s0 in (1, 3):
            u = s0 + .08 + .84 * i / ny; g.tube(W_, [side(u, 0), side(u, 1)], .0017, 6)
    for i in range(12):
        y = -hw * k * .92 + 2 * hw * k * .92 * i / 11; g.tube(W_, [(cx - (x1 - x0) / 2 * k, y, z0), (cx + (x1 - x0) / 2 * k, y, z0)], .0019, 6)
    for i in range(9):
        x = cx - (x1 - x0) / 2 * k * .9 + (x1 - x0) * k * .9 * i / 8; g.tube(W_, [(x, -hw * k, z0 - .002), (x, hw * k, z0 - .002)], .0019, 6)
    for s in (-1, 1):                                        # stays to the front axle, the bracket on the stem
        g.tube(M['chrome'], bend([(cx + .035, s * .060, z0 - .003), (WB + .022, s * .066, z0 - .06), (WB, s * .064, R)], .05), .0040, 10); g.cyl(M['steel'], (WB, s * .060, R), (WB, s * .067, R), .0085, seg=16)
    g.box(M['steel'], (.790, -.035, .655), (.796, .035, .690), .002); g.beam(M['steel'], (.740, 0, .676), (.794, 0, .676), .020, .004)
    g.box(M['teal'], (x1 - .004, -.055, .688), (x1 + .004, .055, .728), .003); g.at(x1 + .004, 0, .708, ry=math.pi / 2, rz=0); g.push(Matrix.Rotation(math.pi / 2, 4, 'Z')); g.text(M['white'], '東町 24', .024, .001); g.pop(); g.pop()
    # shopping: a folded cloth, a bag of bread, two leeks lying across
    n = 14
    g.grid(M['cloth'], lambda s, t: (cx + (s - .5) * .19, (t - .5) * .25, z0 + .012 + .010 * math.sin(s * 9) * math.sin(t * 7) + .012 * math.sin(s * 4 + t * 5)), n, n)

    def sack(s, t):
        a = 2 * math.pi * s; r = 1 + .05 * math.sin(a * 5 + t * 6) + .03 * math.sin(a * 9 - t * 9); q = .060 * (1 - .12 * t); e = .8
        c, d = math.cos(a), math.sin(a); return (cx - .012 + math.copysign(abs(c) ** e, c) * q * r, -.050 + math.copysign(abs(d) ** e, d) * q * 1.1 * r, z0 + .010 + .150 * t + .006 * math.sin(a * 6))
    g.grid(M['paper'], sack, 48, 14, True, .5)
    for i, (y, dz) in enumerate(((-.075, .150), (-.030, .158))):
        g.push(Matrix.Translation((cx - .010 + .01 * i, y, z0 + dz)) @ Matrix.Rotation(.12, 4, 'Y')); g.lathe(M['saddle' if i else 'paper'], [[(.022 * math.sin(a), -.045 * math.cos(a)) for a in (i_ * math.pi / 10 for i_ in range(11))]], None, 16); g.pop()
    for i, (x, r) in enumerate(((cx + .020, .010), (cx + .044, .0085))):
        a, b = Vector((x, .020, z0 + .035 + .012 * i)), Vector((x - .015, .142, z0 + .196 + .015 * i)); g.cyl(M['leekw'], a, a.lerp(b, .55), r, r * .92, 12); g.cyl(M['leek'], a.lerp(b, .55), b, r * .92, r * 1.05, 12)
        for q in range(4):
            v = Vector((.012 * (q - 1.5), .030 + .010 * q, .060 - .012 * abs(q - 1.5))); e = b + v
            g.add(M['leek'], [b + Vector((-.006, 0, 0)), b + Vector((.006, 0, 0)), b.lerp(e, .6) + Vector((.007, 0, .008)), b.lerp(e, .6) + Vector((-.007, 0, .008)), e], [(0, 1, 2, 3), (3, 2, 4)], [0, 0, .5, .5, 1], True)


def build(collection):
    """The bicycle in collection, on its stand on the pavement."""
    M = mats(); g = Geo('bicycle', 4)
    g.push(Matrix.Translation(AT) @ Matrix.Rotation(-math.pi / 2, 4, 'Z') @ Matrix.Rotation(LEAN, 4, 'X'))
    wheel(g, M, HUB[0], False); wheel(g, M, HUB[1], True)
    guard(g, M['paint'], HUB[0], 28, 196); guard(g, M['paint'], HUB[1], -6, 146)
    stays(g, M, HUB[0], 172); stays(g, M, HUB[0], 110); stays(g, M, HUB[1], 12)
    g.box(M['rubber'], (HUB[0].x - R - .018, -.022, R - .125), (HUB[0].x - R - .014, .022, R - .062), .0015)     # the back guard's flap
    frame(g, M); drive(g, M); saddle(g, M); bars(g, M); brakes(g, M); basket(g, M)
    g.pop()
    return g.lay(collection)


VIEWS = {'orbit': ((4.17, 15.28, .60), 2.25, (.95, 1.45), 38, 200), 'side': ((2.35, 15.05, 1.0), (4.17, 15.32, .56), 46), 'close': ((3.05, 14.0, 1.15), (4.15, 15.25, .60), 44), 'back': ((4.75, 17.25, 1.15), (4.15, 15.30, .56), 40),
         'drive': ((3.42, 15.45, .62), (4.16, 15.48, .42), 40), 'bars': ((3.45, 14.35, 1.28), (4.17, 14.95, .84), 42), 'left': ((6.0, 15.0, 1.0), (4.17, 15.32, .56), 46)}


def main():
    coll = pc.fresh(); build(coll)
    if '--glb' in pc.args():
        import pole_export; pole_export.write(coll, pc.opt('--glb')); return
    pc.ground((2.65, 6.5, 12.5, 18)); pc.kit.evening_light()
    c = bpy.context.scene.collection                         # the shop window's light, which falls on it in the street
    lamps = [light(c, 'window', 'AREA', (4.9, 16.0, 1.9), 26, (255, 190, 140), 1.6, to=(4.1, 15.4, .5), size_y=1.0),
             light(c, 'street', 'AREA', (1.7, 13.2, 3.4), 105, (255, 206, 176), .5, to=(4.17, 15.3, .5))]
    pc.views(coll, VIEWS, (935, 540, 1025, 715), (960, 720), ('building_b', 'pole'), lamps)


if __name__ == '__main__':
    main()
