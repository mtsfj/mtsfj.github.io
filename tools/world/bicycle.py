"""The parked bicycle under the shop window: a small-wheeled city bicycle with its basket, on its stand.

    blender -b --factory-startup -P tools/world/bicycle.py -- --render DIR [--only front,close,...] [--samples N]

Where the painting has it: the back wheel on columns 952..959, the front one on 967..976 (rows 659..694), the saddle at 960,
646, the basket to column 982. On the pavement (0.15 m) that is X 4.2 m, the back hub 15.74 m deep, the front one 14.81, turned 2 degrees off the wall, wheels of 20 inches,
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

AT, LEAN, YAW = (4.19, 15.72, .15), math.radians(-1.2), math.radians(-2)
R, WB = .262, .93                                            # tyre radius, wheelbase
HUB = (Vector((0, 0, R)), Vector((WB, 0, R)))
BB = Vector((.372, 0, .268))
SEAT = Vector((.262, 0, .555))
HEAD0, HEAD1 = Vector((.767, 0, .56)), Vector((.722, 0, .685))
RING, COG, PITCH, CY = .0808, .0283, .0127, -.046            # chainring, cog, chain pitch, the chain's plane


def mats():
    m = {}
    P = lambda k, *a, **kw: m.__setitem__(k, pbr('k_' + k, *a, **{**dict(grime=.35, streak=0, damp=.4, dirt_scale=70), **kw}))
    P('paint', (116, 134, 174), (96, 113, 152), wear=(112, 58, 42), wear_amt=1.0, flecks=.0, crisp=(1.0, .24), rough=.30, rough_var=.45, bump=.010, grain_amt=.07, spec=.5, coat=.8, tone=.03, grime=.45, grime_col=(34, 32, 42), damp=.8, mottle=.7, streak=.2, dirt_scale=22)
    P('stand', (52, 58, 74), (38, 43, 58), wear=(120, 76, 56), flecks=.3, rough=.5, metal=.5, bump=.03, grain_amt=.14); P('rack', (98, 108, 130), (70, 79, 101), wear=(126, 72, 50), wear_amt=.8, flecks=.4, crisp=(1.0, .36), rough=.46, metal=.6, grain_amt=.14, dirt_scale=22)
    P('teal', (29, 40, 68), (23, 32, 58), wear=(138, 92, 74), wear_amt=.8, flecks=.1, crisp=(1.0, .36), rough=.34, rough_var=.3, bump=.015, grain_amt=.07, coat=.25, grime=.20, grime_col=(84, 74, 76), damp=.9, mottle=.7, streak=.25, dirt_scale=22)
    P('guard', (70, 78, 98), (52, 59, 80), wear=(150, 158, 182), wear_amt=.9, flecks=.05, crisp=(1.0, .36), rough=.30, rough_var=.28, metal=.45, bump=.012, grain_amt=.14, grime=.50, grime_col=(86, 88, 104), damp=.9, mottle=.7, streak=.35, coat=.4, dirt_scale=22)
    P('ring', (176, 180, 194), (120, 124, 138), wear=(118, 76, 58), flecks=.4, rough=.4, metal=.82, bump=.04, grain_amt=.14, grime=.7, damp=.9)
    P('grease', (44, 40, 42), (30, 28, 30), wear=(150, 146, 146), rough=.35, metal=.6, bump=.04)
    P('news', (104, 103, 110), (92, 91, 100), rough=.9, bump=.1, ao=False)
    P('chrome', (198, 206, 226), (150, 160, 184), wear=(112, 70, 54), wear_amt=.6, flecks=.25, rough=.30, rough_var=.25, metal=.82, bump=.01, grain_amt=.10, spec=.5, grime=.4, damp=.6, ao=False)
    P('spoke', (104, 113, 138), (78, 87, 112), rough=.35, metal=.8, bump=0, grain_amt=.06, streak=0, grime=.2, ao=False); P('rim', (124, 134, 160), (98, 107, 133), wear=(224, 228, 238), wear_amt=1, flecks=.15, rough=.30, rough_var=.35, metal=.85, bump=.02, grain_amt=.14, spec=.6, grime=.5, damp=.8, ao=False)
    P('bar', (150, 162, 194), (128, 140, 174), wear=(120, 84, 68), wear_amt=.5, flecks=.12, rough=.24, metal=.45, bump=.005, grain_amt=.05, spec=.6, ao=False)
    P('tote', (104, 104, 116), (90, 90, 104), rough=.95, bump=.25, grain=260, grain_amt=.2, wear=(150, 146, 150), ao=True); P('seam', (150, 144, 140), rough=.9, bump=0, ao=False)
    P('steel', (116, 120, 136), (84, 88, 104), wear=(122, 78, 58), flecks=.3, rough=.42, metal=.8, bump=.03, grain_amt=.14)
    P('chain', (74, 64, 62), (46, 42, 44), wear=(176, 168, 164), wear_amt=1, rough=.38, metal=.85, bump=.02)
    P('tyre', (32, 31, 37), (24, 23, 29), wear=(112, 102, 100), rough=.84, bump=.1, spec=.2, grime=.30, grime_col=(82, 78, 84), damp=.9, dirt_scale=22)
    P('wall', (84, 80, 84), (60, 58, 66), rough=.95, bump=.15, spec=.1, grain_amt=.3, grime=.4, grime_col=(92, 86, 90), damp=1.0, dirt_scale=22)
    P('rubber', (40, 38, 44), (30, 28, 34), rough=.75, bump=.05, spec=.2)
    P('saddle', (13, 13, 18), (9, 9, 13), wear=(104, 90, 86), wear_amt=.9, flecks=.10, rough=.40, rough_var=.35, spec=.32, bump=.22, grain=150, grain_amt=.14)
    P('grip', (20, 20, 25), (15, 15, 20), wear=(92, 84, 84), wear_amt=.3, flecks=0, spec=.15, rough=.7, bump=.05, grain_amt=.08)
    P('wire', (44, 50, 78), (32, 37, 60), wear=(122, 82, 66), wear_amt=.8, rough=.55, rough_var=.3, spec=.25, bump=.05, grain_amt=.2)
    P('red', (188, 46, 42), rough=.18, bump=0, grain_amt=.03, ao=False); P('amber', (72, 50, 38), rough=.18, bump=0, grain_amt=.03, ao=False)
    P('white', (168, 168, 172), rough=.4, bump=.01, ao=False); P('ink', (38, 40, 60), rough=.6, bump=0, ao=False)
    P('paper', (86, 84, 96), (68, 67, 80), rough=.9, bump=.15, ao=False); P('leek', (120, 158, 84), (78, 122, 66), rough=.5, bump=.05, ao=False)
    P('leekw', (230, 228, 206), rough=.45, bump=.03, ao=False); P('yellow', (226, 178, 70), rough=.5, bump=.02, ao=False)
    P('rust', (128, 74, 54), (92, 52, 42), rough=.9, bump=.2); P('decal', (146, 150, 160), (120, 124, 136), rough=.8, bump=0, ao=False); P('scuff', (88, 97, 116), (74, 82, 100), rough=.8, bump=0, ao=False)
    m['lens'] = glass('k_lens', dust=.02); m['cloth'] = cloth('k_cloth', (56, 62, 88), (42, 47, 70), .05)
    P('mirror', (150, 154, 168), (128, 132, 148), rough=.16, metal=.55, bump=0, grain_amt=.03, grime=0, ao=False); P('cable', (48, 74, 132), (38, 60, 110), rough=.4, bump=.02, grain_amt=.05, spec=.5, grime=.1, ao=False)
    P('sheet', (132, 130, 134), (112, 110, 118), rough=.9, bump=.1, grain_amt=.1, grime=.1, ao=False)
    m['bulb'] = glow('k_bulb', (150, 142, 138), .35)
    return m


def ring(c, r, n, a0=0.0, a1=360.0, y=0.0):
    return [(c.x + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)), y, c.z + r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + (0 if a1 - a0 == 360 else 1))]


def wheel(g, M, c, front):
    """Tyre with its tread and tan walls, rim with its brake track, 28 crossed spokes and their nipples, hub, axle, valve."""
    o_ = 0.0 if front else .0125                             # (the back axle passes the chain's case)
    g.push(Matrix.Translation(c) @ Matrix.Rotation(math.pi / 2, 4, 'X')); rt = .0195; rc = R - rt - .001
    arcp = lambda a0, a1, n, k=1.0: [(rc + rt * k * math.cos(math.radians(a0 + (a1 - a0) * i / n)), rt * k * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]
    g.lathe(M['tyre'], [arcp(-84, 84, 16)], None, 96, .5)
    g.lathe(M['wall'], [arcp(84, 146, 7)], None, 96, .5); g.lathe(M['wall'], [arcp(-146, -84, 7)], None, 96, .5)
    for s in (-1, 1):
        g.lathe(M['tyre'], [arcp(s * 82, s * 88, 2, 1.02)], None, 96, .4)
    for s in (-1, 1):
        for a in (96, 104, 134):
            q = math.radians(a); g.lathe(M['tyre'], [[(rc + rt * 1.0 * math.cos(q - .03), s * rt * math.sin(q - .03)), (rc + rt * 1.045 * math.cos(q), s * rt * 1.045 * math.sin(q)), (rc + rt * math.cos(q + .03), s * rt * math.sin(q + .03))]], None, 96, .8)
        for b in (0, 2.09, 4.19):                            # the size, moulded on the wall
            for i, ch in enumerate('20x1.75'):
                g.push(Matrix.Rotation(b + s * (3 - i) * .030, 4, 'Z') @ Matrix.Translation((rc + rt * math.cos(math.radians(120)), 0, s * rt * .885)) @ Matrix.Rotation(-math.pi / 2, 4, 'Z') @ (Matrix() if s > 0 else Matrix.Rotation(math.pi, 4, 'Y'))); g.text(M['news'], ch, .0075, .0012, 'DejaVuSansMono.woff2'); g.pop()
    n = 120
    for i in range(n):                                       # tread blocks
        a = 2 * math.pi * i / n
        for s, off in ((-1, 0), (1, .5), (-2.1, .5), (2.1, 0)):
            q = a + off * 2 * math.pi / n; t = math.radians(s * 17); rr = rc + rt * math.cos(t)
            g.push(Matrix.Rotation(q, 4, 'Z') @ Matrix.Translation((rr, 0, rt * math.sin(t))) @ Matrix.Rotation(-t, 4, 'Y') @ Matrix.Rotation(.35 * (1 if s > 0 else -1), 4, 'X'))
            g.box(M['tyre'], (-.002, -.0036, -.0034), (.0007, .0036, .0034), .0004); g.pop()
    r0, r1 = rc - .020, rc - .030                            # the rim: a hooked channel
    g.lathe(M['rim'], [[(r0 + .006, -.0135), (r0, -.0145), (r1 + .003, -.0130)], [(r1 + .003, -.0130), (r1, -.007), (r1 - .0015, 0), (r1, .007), (r1 + .003, .0130)],
                          [(r1 + .003, .0130), (r0, .0145), (r0 + .006, .0135)], [(r0 + .006, .0135), (r0 - .002, .009), (r0 - .002, -.009), (r0 + .006, -.0135)]], None, 96, .5)
    for s in (-1, 1):
        g.tube(M['bar'], [((r0 + .0055) * math.cos(i * math.pi / 48), (r0 + .0055) * math.sin(i * math.pi / 48), s * .0138) for i in range(96)], .0011, 5, True)      # its bright lip
    fl, hr = .031, .0215
    g.lathe(M['steel'], [[(.0065, -.052), (.0115, -.050), (.0115, -fl - .003)], [(.0115, -fl - .003), (hr + .004, -fl - .0015)], ['e', (hr + .004, -fl - .0015), (hr + .004, -fl + .0015)], [(hr + .004, -fl + .0015), (.0125, -fl + .005), (.0105, 0), (.0125, fl - .005), (hr + .004, fl - .0015)],
                         ['e', (hr + .004, fl - .0015), (hr + .004, fl + .0015)], [(hr + .004, fl + .0015), (.0115, fl + .003)], [(.0115, fl + .003), (.0115, .050), (.0065, .052)]], None, 28, .5)
    g.cyl(M['steel'], (0, 0, -.076 - o_), (0, 0, .076 + o_), .0048, seg=14)
    for s in (-1, 1):
        g.cyl(M['steel'], (0, 0, s * (.060 + o_)), (0, 0, s * (.069 + o_)), .0098, seg=6, bev=.0015); g.cyl(M['steel'], (0, 0, s * (.057 + o_)), (0, 0, s * (.060 + o_)), .0115, seg=18, bev=.0008)
        g.lathe(M['chrome'], [[(.0085, 0), (.0085, .004), (.006, .0085), (0, .0098)]], Matrix.Translation((0, 0, s * (.069 + o_))) @ (Matrix() if s > 0 else Matrix.Rotation(math.pi, 4, 'X')), 14)
    k = 14
    for s in (-1, 1):
        for i in range(k):
            lead = 1 if i % 2 else -1; b = 2 * math.pi * (i + (.5 if s > 0 else 0)) / k; e = b + lead * 1.18
            p = (hr * math.cos(e), hr * math.sin(e), s * (fl + .0018 * lead)); q = ((r1 + .001) * math.cos(b), (r1 + .001) * math.sin(b), s * .0035)
            g.tube(M['spoke'], [p, q], .00105, 6, caps=False)
            d = (Vector(p) - Vector(q)).normalized(); g.cyl(M['steel'], q, Vector(q) + d * .012, .0021, seg=8, bev=.0004)
            g.ball(M['steel'], (p[0], p[1], p[2] + s * .001), .0021, 8, 4)
    g.tube(M['steel'], [(r1, 0, 0), (r1 - .030, 0, 0)], .0028, 10); g.cyl(M['rubber'], (r1 - .028, 0, 0), (r1 - .038, 0, 0), .0038, .003, 12)
    for a in ((2.2,) if front else (4.4,)):                           # the amber reflectors in the spokes
        g.push(Matrix.Rotation(a, 4, 'Z') @ Matrix.Translation((.155, 0, 0)))
        g.prism(M['amber'], [(-.013, -.030), (.013, -.034), (.016, 0), (.013, .034), (-.013, .030), (-.016, 0)], -.006, .006, .002); g.box(M['white'], (-.004, -.036, -.007), (.004, .036, .007), .001); g.pop()
    g.pop()


def guard(g, m, c, a0, a1, r=None, w=.0265, hang=0.0):
    """A rolled steel mudguard: a curved section swept over the wheel, its two rolled edges, a rivet or two."""
    r = r or R + .0105; n = 40
    f = lambda s, t: (c.x + (r + .010 * math.cos((s - .5) * 2.4) - .010) * math.cos(math.radians(a0 + (a1 - a0) * t)), (s - .5) * 2 * w * math.sqrt(max(.0009, 1 - (1 - min(1, min(t, 1 - t) / .060)) ** 2)),
                      c.z + (r + .010 * math.cos((s - .5) * 2.4) - .010) * math.sin(math.radians(a0 + (a1 - a0) * t)))
    g.grid(m, f, 8, n, True, .5); f2 = lambda s, t: tuple(Vector(f(s, t)) + (c - Vector((f(s, t)[0], c.y, f(s, t)[2]))).normalized() * .0016)
    g.grid(m, f2, 8, n, True, .5)
    for s in (0, 1):
        g.tube(m, [f(s, i / 80) for i in range(81)], .0022, 9, pv=.5)
    g.tube(m, [f(.5, .03 + .94 * i / 60) for i in range(61)], .0024, 8, pv=.5)
    for t in (0, 1):
        g.tube(m, [f(i / 8, t) for i in range(9)], .0021, 8, pv=.5)


def stays(g, M, c, a, w=.0265, y=.0635):
    """A mudguard's wire stay, from the axle to its edge, both sides."""
    q = math.radians(a); rr = R + .006
    for s in (-1, 1):
        e = (c.x + rr * math.cos(q), s * (w + .001), c.z + rr * math.sin(q)); g.tube(M['chrome'], bend([(c.x, s * y, c.z), (c.x + .03 * math.cos(q), s * (y - .0015), c.z + .03 * math.sin(q)), e], .02), .0019, 8)
        g.cyl(M['rust'], (e[0], e[1] - s * .0005, e[2]), (e[0], e[1] + s * .0012, e[2]), .0074, seg=12, bev=.0003); g.cyl(M['steel'], (e[0], e[1] - s * .003, e[2]), (e[0], e[1] + s * .004, e[2]), .0042, seg=6, bev=.0008)


def dense(pts, step=.02):
    """The same line with a point every step or so."""
    out = [Vector(pts[0])]
    for a, b in zip(pts, pts[1:]):
        a, b = Vector(a), Vector(b); n = max(1, round((b - a).length / step)); out += [a.lerp(b, i / n) for i in range(1, n + 1)]
    return out


def frame(g, M):
    """The step-through frame: tubes, sleeves at every joint, drop-outs, the fork with its raked legs and crown."""
    m = M['paint']
    def lug(p, d, r, L):
        """A joint's sleeve, a rippled bead of brass weld under its paint at both ends."""
        p, d = Vector(p), Vector(d).normalized(); g.cyl(m, p - d * L / 2, p + d * L / 2, r, seg=26, bev=.002, pv=.5); a = d.orthogonal().normalized(); b = d.cross(a)
        for e in (-1, 1):
            g.tube(m, [p + d * e * (L / 2 + .0006) + (a * math.cos(t) + b * math.sin(t)) * (r - .0012) for t in (i * math.pi / 36 for i in range(72))], [.0019 + .0005 * (i % 3 == 0) for i in range(72)], 7, True, .5)

    T = lambda pts, r, seg=18, flat=1.0: g.tube(m, dense(pts), r, seg, pv=.5, flat=flat, ends=.085)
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
    lug(BB + Vector((.075, 0, .012)), (1, 0, .18), .0172, .020); lug(HEAD0 + Vector((-.024, 0, -.014)), (1, 0, 1.3), .0170, .016)
    lug(SEAT - sd.normalized() * .010, sd, .0170, .034); lug(BB + sd.normalized() * .025, sd, .0163, .012); lug((.302, 0, .452), sd, .0163, .03)
    for s in (-1, 1):                                        # chain stays, seat stays, their drop-outs
        hub = HUB[0] + Vector((0, s * .0555, 0))
        T(bend([BB + Vector((-.012, s * .016, 0)), (.270, s * .036, .268), hub + Vector((.028, 0, 0))], .06), .0085, 14)
        T(bend([SEAT + Vector((-.006, s * .014, -.018)), (.196, s * .036, .470), hub + Vector((.018, 0, .030))], .05), .0070, 14)
        g.push(Matrix.Translation(hub) @ Matrix.Rotation(math.pi / 2, 4, 'X')); g.cyl(M['steel'], (.026, .032, -.006), (.026, .032, .006), .0062, seg=6, bev=.001); g.prism(m, [(-.016, -.012), (.012, -.014), (.036, -.006), (.036, .006), (.026, .034), (.012, .036), (-.004, .016), (-.016, .012)], -.0025, .0025, .0008, .5); g.pop()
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
    p = BB.lerp(SEAT, .22); g.cyl(M['decal'], p, p + sd.normalized() * .024, .0146, seg=24, bev=.0003)


def drive(g, M):
    """Cranks, chainring with its teeth, cog, pedals; the chain, link by link, along its two runs; its guard."""
    c0, c1 = Vector((BB.x, CY, BB.z)), Vector((0, CY, R)); st = M['steel']
    fr = lambda c: Matrix.Translation(c) @ Matrix.Rotation(math.pi / 2, 4, 'X')

    def gear(c, r, n, spider):
        g.push(fr(c)); pts = []; rg = M['ring'] if spider else M['grease']
        for i in range(n):
            for k, q in ((0, -.0034), (.14, -.0026), (.30, .0008), (.42, .0032), (.5, .0036), (.58, .0032), (.70, .0008), (.86, -.0026)):
                a = 2 * math.pi * (i + k) / n; pts.append(((r + q) * math.cos(a), (r + q) * math.sin(a)))
        inner = .66 if spider else .30
        for i in range(len(pts)):                            # a toothed ring, open in its middle
            j = (i + 1) % len(pts); a, b = pts[i], pts[j]; ia, ib = [tuple(v * inner * r / math.hypot(*q) for v in q) for q in (a, b)]
            g.prism(rg, [ia, ib, b, a], -.0014, .0014, 0, .5)
        g.lathe(rg, [[(r - .010, .0014), (r - .012, .0030), (inner * r + .006, .0030), (inner * r + .003, .0018)], [(r - .010, -.0014), (r - .012, -.0030), (inner * r + .006, -.0030), (inner * r + .003, -.0018)], [(inner * r, -.0018), (inner * r + .003, -.0018)], [(inner * r, .0018), (inner * r + .003, .0018)], [(inner * r, -.0018), (inner * r, .0018)]], None, 40, .5)
        if spider:
            for k in range(5):
                a = 2 * math.pi * k / 5; g.push(Matrix.Rotation(a, 4, 'Z')); g.box(rg, (.012, -.0065, -.003), (r * .72, .0065, .0045), .0018); g.cyl(M['chrome'], (r * .70, 0, .003), (r * .70, 0, .006), .0045, seg=12, bev=.0008); g.pop()
        g.cyl(st, (0, 0, -.006), (0, 0, .008), .019 if spider else .012, seg=24); g.pop()
    gear(c0, RING, 40, True); gear(c1, COG, 14, False)
    g.push(fr(Vector((0, .050, R)))); g.cyl(M['steel'], (0, 0, -.008), (0, 0, .010), .046, seg=40, bev=.003); g.cyl(M['chrome'], (0, 0, -.0125), (0, 0, -.008), .036, seg=36); g.pop()       # the band brake's drum
    # the chain's path: two tangents, two arcs
    L = c0.x - c1.x; dz = c0.z - c1.z; base = math.atan2(dz, L); D_ = math.hypot(L, dz); t = math.acos((COG - RING) / D_)
    path = []
    P = lambda c, r, a: Vector((c.x + r * math.cos(a), CY, c.z + r * math.sin(a)))
    p_top1, p_top0 = P(c1, COG, base + t), P(c0, RING, base + t); p_bot0, p_bot1 = P(c0, RING, base - t), P(c1, COG, base - t)
    n = 60; path += [p_top1.lerp(p_top0, i / n) for i in range(n)]
    span = 2 * t; path += [P(c0, RING, base + t - span * i / 120) for i in range(120)]
    path += [p_bot0.lerp(p_bot1, i / n) - Vector((0, 0, .0025 * math.sin(math.pi * i / n))) for i in range(n)]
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
    # the half case: over the top run and the ring, a round tapered tail at the cog, a lower lip just over the lower run; its rim rolled, its brackets
    y = CY - .0165; r0, r1 = RING + .017, COG + .014; t2 = math.acos((r1 - r0) / D_); nf, nb = 30, 16
    out = [P(c0, r0, base + t2 - 2 * t2 * i / nf) for i in range(nf + 1)] + [P(c1, r1, base - t2 - (2 * math.pi - 2 * t2) * i / nb) for i in range(nb + 1)]
    fr2 = Matrix.Translation((0, y, 0)) @ Matrix.Rotation(math.pi / 2, 4, 'X'); g.push(fr2); g.prism(M['teal'], [(v.x, v.z) for v in out], 0, .0022, .0009, .5)
    g.prism(M['teal'], [(c0.x + .058 * math.cos(a), c0.z + .058 * math.sin(a)) for a in (i * math.pi / 24 for i in range(48))], .0018, .0050, .0014, .5, smooth=True)      # a raised dish round the axle
    g.prism(M['white'], [(c0.x + .044 * math.cos(a), c0.z + .044 * math.sin(a)) for a in (i * math.pi / 24 for i in range(48))], .0046, .0054, .0003, .5, smooth=True)
    g.prism(M['teal'], [(c0.x + .041 * math.cos(a), c0.z + .041 * math.sin(a)) for a in (i * math.pi / 24 for i in range(48))], .0046, .0060, .0004, .5, smooth=True); g.pop()
    e = out + out[:1]; g.tube(M['teal'], [(v.x, y - .0010, v.z) for v in e], .0034, 10, pv=.5)
    vs = [(v.x, yy, v.z) for v in out + out[:1] for yy in (y, y + .024)]; k_ = len(out) + 1; g.add(M['teal'], vs, [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(k_ - 1)], None, True, .5)
    g.tube(M['teal'], [(v.x, y + .024, v.z) for v in out], .0016, 8, True, pv=.5)
    for a_, b_ in ((.16, .84),):                              # a pressed rib along it
        q0, q1 = c1.lerp(c0, a_), c1.lerp(c0, b_ - .06); g.tube(M['teal'], [(q0.x, y - .0014, q0.z + .010), (q1.x, y - .0014, q1.z + .018)], .0030, 8, pv=.5)
    g.push(Matrix.Translation((.150, y - .0023, R - .002)) @ Matrix.Rotation(math.pi / 2, 4, 'X')); g.text(M['decal'], '東町自転車', .0150, .0003); g.pop()      # the shop's decal
    R_ = g.rnd
    for k in range(26):                                      # where shoes and walls have rubbed it, most round the crank and along the foot
        u = c0 + Vector((R_.gauss(0, .045), 0, R_.gauss(-.030, .030))) if k < 16 else c1.lerp(c0, R_.uniform(.2, .9)) + Vector((0, 0, -.030 - .022 * R_.random()))
        dx_ = (u.x - c0.x) / r0; low_ = c0.z - r0 * math.sqrt(max(0, 1 - dx_ * dx_)) if u.x > c0.x - .01 else c1.z - r1 + (c0.z - r0 - c1.z + r1) * u.x / c0.x
        if u.z < low_ + .014 or u.x > c0.x + r0 - .034:       # (never off its edge)
            continue
        a_ = R_.uniform(-.5, .5); l_ = R_.uniform(.006, .028); e_ = Vector((math.cos(a_), 0, math.sin(a_))) * l_
        g.tube(M['scuff' if R_.random() < .7 else 'rust'], [(u.x, y - .0023, u.z), (u.x + e_.x * .5, y - .0024, u.z + e_.z * .5 + .0008), (u.x + e_.x, y - .0023, u.z + e_.z)], R_.uniform(.0003, .0007), 5)
    for x, z in ((.075, R + .004), (.260, R + .006)):
        g.cyl(M['chrome'], (x, y - .0024, z), (x, y - .0056, z), .0052, seg=14, bev=.0008); g.box(st, (x - .006, y + .002, z - .006), (x + .006, -.030, z - .003), .0008)
    # cranks and pedals
    for s, a in ((-1, math.radians(-38)), (1, math.radians(142))):
        d = Vector((math.cos(a), 0, math.sin(a))); b = BB + Vector((0, s * (.078 if s < 0 else .058), 0)); e = b + d * .140 + Vector((0, s * .012, 0))
        ax_ = [b.lerp(e, i / 10) for i in range(11)]; g.tube(M['chrome'], ax_, [.0135 - .0032 * i / 10 for i in range(11)], 18, flat=.60); g.cyl(M['chrome'], e - Vector((0, s * .007, 0)), e + Vector((0, s * .007, 0)), .0125, seg=22, bev=.003)
        g.cyl(M['chrome'], b + Vector((0, -s * .012, 0)), b + Vector((0, s * .010, 0)), .0145, seg=22, bev=.002); g.cyl(M['steel'], b + Vector((0, s * .010, 0)), b + Vector((0, s * .013, 0)), .008, seg=6)
        g.cyl(M['steel'], e, e + Vector((0, s * .092, 0)), .0050, seg=14)
        g.push(Matrix.Translation(e + Vector((0, s * .052, 0))) @ Matrix.Rotation(.12 * s, 4, 'Y'))
        for x in (-.036, .036):
            g.box(M['rubber'], (x - .0125, -.038, -.0105), (x + .0125, .038, .0105), .004)
            for k in range(7):
                g.box(M['rubber'], (x - .013, -.034 + k * .0105, -.0118), (x + .013, -.030 + k * .0105, .0118), .001)
            g.box(M['amber'], (x + math.copysign(.0125, x), -.022, -.006), (x + math.copysign(.0150, x), .022, .006), .001)
        for yy in (-.041, .041):
            g.box(st, (-.049, yy - .0020, -.008), (.049, yy + .0020, .008), .0018)
        g.cyl(st, (0, -.042, 0), (0, .042, 0), .0085, seg=16); g.pop()


def saddle(g, M):
    """The sprung leather saddle, its rails and coils, the post and its clamp, a little tool bag."""
    d = (SEAT - BB).normalized(); top = SEAT + d * .172
    g.cyl(M['chrome'], SEAT - d * .02, top, .0128, seg=20); g.cyl(M['steel'], SEAT - d * .002, SEAT + d * .013, .0182, seg=22, bev=.002)
    g.cyl(M['steel'], SEAT + d * .005 + Vector((-.024, -.014, 0)), SEAT + d * .005 + Vector((-.024, .014, 0)), .004, seg=10); g.box(M['steel'], (SEAT.x - .032, -.006, SEAT.z + .0), (SEAT.x - .012, .006, SEAT.z + .012), .002)
    x0, z0 = top.x, top.z + .034; L = .258; nt, nr = 44, 36
    sm = lambda v: max(0.0, min(1.0, v)) ** 2 * (3 - 2 * max(0.0, min(1.0, v)))

    def skin(s, t, k=0.0):
        """A padded city saddle: t from the nose (0) to the tail (1), s round its section."""
        e = min(1.0, math.sqrt(max(0.0, 1 - (1 - min(t, .10) / .10) ** 2))) * min(1.0, math.sqrt(max(0.0, 1 - ((max(t, .86) - .86) / .14) ** 2)) + 1e-3)
        w = (.021 + .060 * sm((t - .22) / .60)) * (.25 + .75 * e) + k; th = (.036 + .016 * t) * (.35 + .65 * e) + k
        zt = z0 + .040 - .006 * math.sin(math.pi * t) + .008 * sm((t - .6) / .4); tf = .036 + .016 * t + k; a = 2 * math.pi * s; c, d = math.cos(a), math.sin(a)
        y = math.copysign(abs(c) ** .78, c) * w; z = math.copysign(abs(d) ** .80, d) * th / 2
        z -= .010 * (abs(y) / max(w, 1e-4)) ** 2 + (.0035 * math.exp(-(y / .006) ** 2) * sm((t - .3) / .2) * sm((.98 - t) / .1) if d > 0 else 0)
        return (x0 + .145 - L * t, y, zt - tf / 2 + z - .004 * (1 - e))
    g.grid(M['saddle'], skin, nr, nt, True, .5)
    for t in (0, 1):
        g.add(M['saddle'], [skin(i / nr, t) for i in range(nr)], [tuple(range(nr))], None, True, .5)
    for q, o in ((.0, 1), (.5, 1)):                          # the welt between its top and its skirt, both sides, and round the tail
        g.tube(M['rubber'], [skin(q, .02 + .96 * i / 40, .0010) for i in range(41)], .0024, 8)
    for t in (.44, .72):                                     # the panels' seams over it
        g.tube(M['rubber'], [skin(.02 + .46 * i / 24, t, .0002) for i in range(25)], .0009, 6)
    for q in (.055, .445):
        for i in range(34):
            t = .10 + .024 * i; g.tube(M['wall'], [skin(q, t, .0004), skin(q, t + .012, .0004)], .0007, 5)
    zb = z0 - .010; g.prism(M['steel'], [(x0 - .098, -.056), (x0 - .050, -.050), (x0 + .070, -.012), (x0 + .110, -.010), (x0 + .110, .010), (x0 + .070, .012), (x0 - .050, .050), (x0 - .098, .056)], zb + .004, zb + .008, .001)
    for s in (-1, 1):
        g.tube(M['chrome'], bend([(x0 + .112, s * .006, zb + .004), (x0 + .080, s * .012, zb - .018), (x0 - .030, s * .022, zb - .024), (x0 - .084, s * .040, zb - .040)], .02), .0036, 12)
        cx, cy = x0 - .084, s * .040; n = 80                 # its coil springs, seated between two cups
        g.tube(M['chrome'], [(cx + .0120 * math.cos(i * .47), cy + .0120 * math.sin(i * .47), zb - .038 + .040 * i / n) for i in range(n + 1)], .0024, 8)
        for z in (zb - .043, zb + .001):
            g.cyl(M['steel'], (cx, cy, z), (cx, cy, z + .004), .0155, seg=20, bev=.001)
    g.box(M['steel'], (top.x - .016, -.022, top.z - .012), (top.x + .016, .022, top.z + .016), .005)
    for s in (-1, 1):
        g.cyl(M['steel'], (top.x, s * .022, top.z + .002), (top.x, s * .030, top.z + .002), .0075, seg=6, bev=.001)


def bars(g, M):
    """The stem, the swept handlebar, grips, levers, bell, the cables; the lamp and its bracket."""
    d = (HEAD1 - HEAD0).normalized(); s0 = HEAD1 + d * .010; s1 = HEAD1 + d * .094
    g.cyl(M['steel'], HEAD1 + d * .010, HEAD1 + d * .019, .0165, seg=8, bev=.001); g.cyl(M['chrome'], s0, s1, .0108, seg=20)
    cl = s1 + Vector((.020, 0, .004)); g.tube(M['chrome'], bend([tuple(s1 - d * .010), tuple(s1 + d * .006), tuple(cl)], .012), .0112, 16); g.cyl(M['chrome'], cl + Vector((0, -.021, 0)), cl + Vector((0, .021, 0)), .0165, seg=22, bev=.002)
    g.cyl(M['steel'], cl + Vector((.012, 0, -.018)), cl + Vector((.012, 0, -.008)), .004, seg=6)
    half = [(cl.x, 0, cl.z), (cl.x + .006, .048, cl.z + .002), (cl.x + .010, .098, cl.z + .010), (cl.x - .012, .154, cl.z + .014), (cl.x - .098, .184, cl.z - .030)]
    pts = [(x, -y, z) for x, y, z in half[:0:-1]] + half; P = bend(pts, .055, 8); g.tube(M['bar'], P, .0112, 16)
    for s in (-1, 1):
        a, b = Vector((cl.x - .024, s * .1590, cl.z + .0065)), Vector((cl.x - .112, s * .1895, cl.z - .0345)); v = (b - a).normalized()
        g.cyl(M['grip'], a, b, .0158, .0165, 22, .003)
        for k in range(9):
            q = a.lerp(b, .08 + .10 * k); g.cyl(M['grip'], q, q + v * .004, .0172, seg=22, bev=.0014)
        g.cyl(M['chrome'], b, b + v * .004, .0165, seg=20, bev=.0015)
        c = a - v * .018; g.cyl(M['steel'], c - v * .009, c + v * .009, .0148, seg=22)                 # the lever: clamp, its screw, pivot, a curved blade, the barrel its cable leaves by
        piv = c + Vector((.026, 0, -.009)); g.beam(M['steel'], c, piv + Vector((.006, 0, 0)), .016, .012, bev=.003); g.cyl(M['chrome'], piv + Vector((0, 0, -.009)), piv + Vector((0, 0, .009)), .0062, seg=14); g.cyl(M['chrome'], c + Vector((-.010, 0, -.016)), c + Vector((-.010, 0, .016)), .0032, seg=8)
        lv = bend([tuple(piv), tuple(piv + v * .030 + Vector((.018, 0, -.004))), tuple(piv + v * .085 + Vector((.016, 0, -.010))), tuple(piv + v * .128 + Vector((.024, 0, -.012)))], .035, 8)
        g.tube(M['bar'], lv, [.0068 - .0016 * i / len(lv) for i in range(len(lv))], 12, flat=.5); g.ball(M['bar'], lv[-1], .0072, 12, 8)
        br = piv - v * .014 + Vector((.006, 0, .002)); g.cyl(M['chrome'], br, br - v * .016, .0050, seg=12); g.cyl(M['steel'], br - v * .016, br - v * .022, .0040, seg=12)
        if s < 0:                                            # right hand: the front brake
            e = (HEAD0.x + .030, -.012, HEAD0.z - .022); mid = [(piv.x + .055, s * .115, cl.z + .014), (cl.x + .075, s * .06, cl.z - .004), (HEAD0.x + .055, -.020, HEAD0.z + .055)]
        else:                                                # left: the back one, along the frame
            e = (.055, .062, R + .044); mid = [(piv.x + .055, s * .115, cl.z + .012), (cl.x + .062, s * .055, cl.z - .010), (HEAD1.x - .015, .024, HEAD1.z - .040), (.640, .016, .488), (.500, .015, .418), (.330, .020, .430), (.215, .040, .420)]
        cab = bend([tuple(br - v * .020)] + mid + [e], .07, 8); g.tube(M['rubber'], cab, .0027, 8); q0, q1 = Vector(cab[-2]), Vector(cab[-1]); dv = (q1 - q0).normalized(); g.cyl(M['chrome'], q1 - dv * .004, q1 + dv * .012, .0042, seg=12); g.tube(M['chrome'], [q1, q1 + dv * .034], .0011, 6)
    for t in ((.640, .0, .505), (.500, 0, .432), (.380, 0, .444)):
        g.cyl(M['chrome'], (t[0] - .004, 0, t[2]), (t[0] + .004, 0, t[2]), .0128, seg=18, bev=.0008)
    b = Vector((cl.x + .010, .076, cl.z + .019)); g.cyl(M['steel'], b - Vector((0, 0, .016)), b, .004, seg=8)                       # the bell
    g.push(Matrix.Translation(b)); g.lathe(M['chrome'], [[(.0225, 0), (.0225, .006), (.019, .014), (.010, .0195), (0, .021)], [(.0225, 0), (.020, 0)]], None, 28); g.ball(M['steel'], (0, 0, .021), .0032, 10, 6)
    g.box(M['steel'], (-.030, -.004, .001), (-.014, .004, .004), .001); g.pop()
    lx, ly, lz = .872, -.082, .432                           # the lamp on the right leg of the fork: a chromed shell, its ribbed glass, its bracket and wire
    g.beam(M['steel'], (.812, -.046, .418), (.812, -.082, .418), .018, .004); g.beam(M['steel'], (.806, -.082, .420), (.858, -.082, .424), .016, .004); g.cyl(M['steel'], (.812, -.046, .418), (.812, -.054, .418), .008, seg=6)
    g.push(Matrix.Translation((lx, ly, lz)) @ Matrix.Rotation(math.pi / 2 + .07, 4, 'Y') @ Matrix.Scale(.94, 4))
    g.lathe(M['chrome'], [[(0, -.030), (.010, -.028), (.020, -.016), (.0262, .004), (.0275, .022)], ['e', (.0275, .022), (.0292, .024), (.0282, .028), (.025, .028)]], None, 32); g.lathe(M['mirror'], [[(.0252, .0268), (.0225, .016), (.0165, .0075), (.008, .0035), (0, .003)]], None, 32); g.ball(M['bulb'], (0, 0, .010), .0052, 12, 8)
    g.lathe(M['lens'], [[(.0252, .0265), (.016, .030), (0, .0315)]], None, 32)
    for k in range(-3, 4):
        w_ = math.sqrt(.024 ** 2 - (k * .0066) ** 2); g.tube(M['lens'], [(k * .0066, -w_, .0290), (k * .0066, 0, .0318), (k * .0066, w_, .0290)], .0007, 5)
    g.pop()
    g.tube(M['rubber'], bend([(lx - .040, ly, lz), (.80, -.060, .47), (.782, -.030, .535), (HEAD0.x + .02, -.016, HEAD0.z + .03)], .04), .0020, 7)


def brakes(g, M):
    """The front caliper with its blocks, the back band brake's arm, the ring lock, the stand, the rack, the lamps' wire."""
    st = M['steel']; c = Vector((HEAD0.x + .020, 0, HEAD0.z - .030)); rimz = R + (R - .058)
    g.cyl(M['chrome'], c + Vector((-.02, 0, 0)), c + Vector((.014, 0, 0)), .004, seg=10)
    q = (Vector((c.x, 0, c.z)) - HUB[1]).normalized(); pad = HUB[1] + q * (R - .040)
    for s in (-1, 1):
        arm = bend([(c.x + .004, -s * .010, c.z + .016), (c.x + .004, s * .034, c.z + .004), (pad.x + .004, s * .036, pad.z + .018), (pad.x, s * .024, pad.z)], .016); g.tube(M['bar'], arm, .0070, 12, flat=.65)
        g.push(Matrix.Translation((pad.x, s * .0195, pad.z)) @ Matrix.Rotation(math.atan2(q.x, q.z), 4, 'Y')); g.box(M['rubber'], (-.024, -.005, -.0055), (.024, .005, .0055), .002); g.pop()
    g.cyl(M['chrome'], c + Vector((.014, 0, 0)), c + Vector((.020, 0, 0)), .0085, seg=6, bev=.001)
    g.beam(M['chrome'], (.012, .058, R + .046), (.150, .046, R + .018), .003, .014); g.beam(st, (.052, .062, R + .044), (.030, .060, R + .010), .003, .012)
    # the ring lock on the seat stays, its key
    m = SEAT.lerp(HUB[0] + Vector((.018, 0, .03)), .42); up = (HUB[0] - m).normalized()
    fr = Matrix.Translation(m + up * .004) @ Matrix.Rotation(math.atan2(-up.x, -up.z), 4, 'Y'); g.push(fr)
    pts = [(0, .043 * math.sin(a), -.030 + .052 * math.cos(a) * .8) for a in (math.radians(-142 + 284 * i / 24) for i in range(25))]; g.tube(st, pts, .0072, 12)
    g.box(M['rubber'], (-.012, .034, -.052), (.012, .056, .004), .004); g.cyl(M['chrome'], (0, .056, -.022), (0, .060, -.022), .006, seg=16); g.box(M['teal'], (-.0012, .060, -.030), (.0012, .084, -.014), .001); g.pop()
    # the stand: two legs off the back axle, a bar between their feet, its plates, its spring, its catch
    for sd in (-1, 1):
        a, b, c_ = Vector((.004, sd * .0835, R)), Vector((-.030, sd * .088, R - .120)), Vector((-.066, sd * .092, .010)); g.tube(M['stand'], bend([tuple(a), tuple(b), tuple(c_)], .05), .0078, 14)
        g.push(Matrix.Translation(a) @ Matrix.Rotation(math.pi / 2, 4, 'X')); g.prism(M['stand'], [(.018 * math.cos(q), .018 * math.sin(q)) for q in (i * math.pi / 12 for i in range(24))], -.0045, .0045, .001, smooth=True); g.pop()
        g.cyl(M['rubber'], c_ + Vector((-.026, 0, -.002)), c_ + Vector((.020, 0, -.002)), .0098, seg=16, bev=.003)
    g.tube(M['stand'], [(-.047, -.091, .072), (-.047, .091, .072)], .0062, 12)
    p0, p1 = Vector((.075, .070, R + .012)), Vector((-.020, .094, R - .085)); dd = (p1 - p0).normalized(); nx_ = dd.orthogonal().normalized(); ny_ = dd.cross(nx_)
    g.tube(M['chrome'], [tuple(p0.lerp(p1, i / 160) + (nx_ * math.cos(i * .95) + ny_ * math.sin(i * .95)) * .0052) for i in range(161)], .0011, 5)
    # the rack over the back wheel: its loop, cross wires, legs, the spring clip, a folded strap
    zr = 2 * R + .046
    loop = bend([(.150, -.055, zr), (-.150, -.055, zr + .004), (-.178, 0, zr + .004), (-.150, .055, zr + .004), (.150, .055, zr), (.172, 0, zr), (.150, -.055, zr)], .035); g.tube(M['rack'], loop, .0048, 12)
    for x in (-.110, -.035, .040, .110):
        g.tube(M['rack'], [(x, -.055, zr + .001), (x, .055, zr + .001)], .0032, 8)
    for y in (-.018, .018):
        g.tube(M['rack'], [(-.172, y, zr + .003), (.166, y, zr - .001)], .0032, 8)
    for s in (-1, 1):
        for x in (-.085, .055):
            g.tube(M['rack'], bend([(x, s * .055, zr), (x * .8, s * .062, zr - .06), (.0, s * .080, R + .012)], .04), .0036, 10)
        g.tube(M['rack'], [(.165, s * .030, zr), (.212, s * .026, .500)], .0036, 8)
        g.cyl(st, (0, s * .077, R + .012), (0, s * .085, R + .012), .006, seg=6, bev=.001)
    g.tube(M['rack'], bend([(.120, -.040, zr + .004), (.118, -.040, zr + .018), (-.080, -.030, zr + .016), (-.080, .030, zr + .016), (.118, .040, zr + .018), (.120, .040, zr + .004)], .012), .0028, 8)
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
    x0, x1, hw, z0, z1 = .802, 1.026, .145, .580, .775; k = .80; cx = (x0 + x1) / 2; W_ = M['wire']

    def side(u, t):
        """u round the basket (0..4, a corner each), t up."""
        f = k + (1 - k) * t; i = int(u) % 4; r = u - int(u); c = [(x0, -hw), (x1, -hw), (x1, hw), (x0, hw)]; a, b = c[i], c[(i + 1) % 4]
        b_ = .024 * math.exp(-((u - 1.30) / .22) ** 2 - ((t - .72) / .34) ** 2) - .004 * math.exp(-((u - 2.5) / .35) ** 2 - ((t - .6) / .3) ** 2)      # knocked in at the front, pushed out on one side
        return (cx - b_ + (a[0] + (b[0] - a[0]) * r - cx) * f, (a[1] + (b[1] - a[1]) * r) * f, z0 + (z1 - z0) * t)
    rd = lambda t, r=.03: bend([side(.5, t), side(1, t), side(2, t), side(3, t), side(4, t), side(.5, t)], r, 6)
    g.tube(M['steel'], rd(1.0), .0044, 10)
    for t in (.16, .36, .58, .80):
        g.tube(W_, rd(t + g.rnd.uniform(-.004, .004)), .0015 if t != .58 else .0028, 7)
    g.tube(W_, rd(0.0), .0032, 8)
    nx, ny = 10, 13

    def wire(u):
        """An upright: not quite straight, welded to the hoops, curled over the rim."""
        q = g.rnd.uniform(-.012, .012); b = g.rnd.uniform(-.012, .012) if g.rnd.random() < .15 else 0
        pts = [side(u + q * t + b * math.sin(math.pi * t), t) for t in (i / 6 for i in range(7))]; g.tube(W_, pts, .0016, 7)
        for t in (.16, .36, .58, .80, 1.0):
            g.ball(M['rust'] if g.rnd.random() < (.75 if t == .16 else .22) else W_, side(u + q * t + b * math.sin(math.pi * t), t), .0024, 6, 4)
    for i in range(nx + 1):
        for s0 in (0, 2):
            u = s0 + .10 + .80 * i / nx; wire(u)
    for i in range(ny + 1):
        for s0 in (1, 3):
            u = s0 + .08 + .84 * i / ny; wire(u)
    for i in range(12):
        y = -hw * k * .92 + 2 * hw * k * .92 * i / 11; g.tube(W_, [(cx - (x1 - x0) / 2 * k, y, z0), (cx + (x1 - x0) / 2 * k, y, z0)], .0015, 6)
    for i in range(9):
        x = cx - (x1 - x0) / 2 * k * .9 + (x1 - x0) * k * .9 * i / 8; g.tube(W_, [(x, -hw * k, z0 - .002), (x, hw * k, z0 - .002)], .0015, 6)
    for s in (-1, 1):                                        # stays to the front axle, the bracket on the stem
        g.tube(M['chrome'], bend([(cx + .035, s * .060, z0 - .003), (WB + .022, s * .066, z0 - .06), (WB, s * .064, R)], .05), .0040, 10); g.cyl(M['steel'], (WB, s * .060, R), (WB, s * .067, R), .0085, seg=16)
    for s in (-1, 1):                                        # two flat arms from the bar's clamp to its rim, bolted
        a, b = Vector((.742, s * .030, .762)), Vector((x0 - .002, s * .052, z1 - .022)); g.beam(M['chrome'], a, b, .0026, .014); g.cyl(M['steel'], b + Vector((-.004, 0, 0)), b + Vector((.007, 0, 0)), .0062, seg=6, bev=.001); g.cyl(M['rust'], b + Vector((-.0042, 0, 0)), b + Vector((-.0034, 0, 0)), .0085, seg=12)
    xb = side(.0, .5)[0]                                     # the carrier: a clamp round the head tube, its arm, a plate bolted to the basket's back; a cross-piece under the floor
    g.cyl(M['steel'], (.7285, 0, .664), (.7218, 0, .686), .0222, seg=24, bev=.002); g.beam(M['steel'], (.738, 0, .675), (xb - .004, 0, .675), .024, .007, bev=.001); g.beam(M['steel'], (.744, 0, .640), (xb - .010, 0, .668), .018, .005, bev=.001)
    g.box(M['steel'], (xb - .0065, -.052, .650), (xb - .0025, .052, .702), .0015)
    for s in (-1, 1):
        for z_ in (.662, .690):
            g.cyl(M['rust'], (xb - .0072, s * .040, z_), (xb - .0064, s * .040, z_), .0082, seg=14); g.cyl(M['chrome'], (xb - .012, s * .040, z_), (xb + .006, s * .040, z_), .0050, seg=6, bev=.001)
    g.box(M['steel'], (cx + .026, -.078, z0 - .009), (cx + .044, .078, z0 - .004), .0015)
    # in it, only the lock: a cable in three loose coils, its barrel, its two keys on a ring
    lx_, ly_ = cx + .010, -.062
    g.tube(M['cable'], [(lx_ + (.050 + .004 * math.sin(t * .7)) * math.cos(t), ly_ + (.046 + .004 * math.cos(t * .9)) * math.sin(t), z0 + .010 + .0056 * t / 2 + .002 * math.sin(t * 2.3)) for t in (i * math.pi / 14 for i in range(88))], .0062, 10)
    g.cyl(M['steel'], (lx_ + .038, ly_ - .030, z0 + .036), (lx_ + .050, ly_ + .026, z0 + .038), .0105, seg=20, bev=.002); g.cyl(M['decal'], (lx_ + .0455, ly_ + .006, z0 + .0375), (lx_ + .0475, ly_ + .014, z0 + .0378), .0109, seg=20, bev=.0005)
    g.push(Matrix.Translation((cx - .002, .034, z0 + .010)) @ Matrix.Rotation(.10, 4, 'Z') @ Matrix.Rotation(.10, 4, 'X'))      # the evening paper folded in four, by the lock
    for i in range(5):                                       # its leaves, round at the fold, loose at the other edge
        zf = .0035 + i * .0072; w_ = .074 - .0015 * (i % 2)
        g.grid(M['sheet'], lambda s_, t: ((t - .5) * .166, (w_ * 2 * s_ / .46 - w_) if s_ < .46 else (w_ + .0032 * math.sin((s_ - .46) / .08 * math.pi)) if s_ < .54 else (w_ - w_ * 2 * (s_ - .54) / .46), zf + (0 if s_ < .46 else .0064 * (s_ - .46) / .08 if s_ < .54 else .0064) + .0016 * math.sin(7 * t + i) * (1 - s_)), 40, 10, True, .5)
    zt = .0035 + 4 * .0072 + .0072
    g.box(M['ink'], (-.078, .040, zt), (-.010, .060, zt + .0006), 0); g.box(M['news'], (.004, .010, zt), (.078, .060, zt + .0006), 0)
    for i in range(9):
        y_ = .030 - i * .0105
        for xa, xb_ in ((-.078, -.042), (-.037, -.001)) + (((.004, .078),) if y_ < .004 else ()):
            g.box(M['news'], (xa, y_, zt), (xb_ - .004 * ((i * 7) % 3), y_ + .0045, zt + .0005), 0)
    g.pop()
    for a_ in (.3, .9):
        g.push(Matrix.Translation((lx_ + .036, ly_ - .034, z0 + .034)) @ Matrix.Rotation(a_, 4, 'Z')); g.box(M['chrome'], (-.030, -.0035, -.0006), (-.006, .0035, .0006), .0003); g.cyl(M['teal'], (-.004, 0, -.001), (-.004, 0, .001), .008, seg=16, bev=.0004); g.pop()


def build(collection):
    """The bicycle in collection, on its stand on the pavement."""
    M = mats(); g = Geo('bicycle', 4)
    g.push(Matrix.Translation(AT) @ Matrix.Rotation(-math.pi / 2 + YAW, 4, 'Z') @ Matrix.Rotation(LEAN, 4, 'X'))
    wheel(g, M, HUB[0], False); wheel(g, M, HUB[1], True)
    guard(g, M['guard'], HUB[0], 28, 188, w=.0235); guard(g, M['guard'], HUB[1], 46, 178, w=.0205); g.box(M['rubber'], (HUB[1].x - R - .016, -.018, R - .055), (HUB[1].x - R - .012, .018, R + .012), .0015); stays(g, M, HUB[1], 166, .0215)
    stays(g, M, HUB[0], 172, w=.0235, y=.076); stays(g, M, HUB[0], 110, w=.0235, y=.076); stays(g, M, HUB[1], 52, .0215)
    g.box(M['rubber'], (HUB[0].x - R - .016, -.022, R - .100), (HUB[0].x - R - .012, .022, R - .030), .0015)     # the back guard's flap
    a_ = math.radians(172); g.push(Matrix.Translation(HUB[0] + Vector((math.cos(a_), 0, math.sin(a_))) * (R + .017)) @ Matrix.Rotation(-math.pi / 2 - .14, 4, 'Y') @ Matrix.Rotation(-math.pi / 2, 4, 'Z'))
    g.box(M['white'], (-.020, -.013, 0), (.020, .013, .0016), .0006); g.at(0, 0, .0017); g.text(M['ink'], '東町24', .0105, .0003); g.pop(); g.pop()
    frame(g, M); drive(g, M); saddle(g, M); bars(g, M); brakes(g, M); basket(g, M)
    g.pop(); out = g.lay(collection)
    only = bpy.data.collections.new('k_only')
    for o in out:
        only.objects.link(o)
    for nm, loc, e, col in (('k_rim', (2.9, 18.2, 2.3), 26, (150, 178, 255)), ('k_rim2', (4.35, 17.9, 2.9), 12, (160, 182, 255))):
        o = light(collection, nm, 'AREA', loc, e, col, .7, to=(4.17, 15.2, .55)); o.light_linking.receiver_collection = only
    return out


VIEWS = {'orbit': ((4.17, 15.17, .58), 2.25, (.95, 1.45), 38, 200), 'side': ((2.2, 14.90, .95), (4.17, 15.17, .57), 43), 'close': ((3.0, 13.82, 1.15), (4.15, 15.12, .60), 42), 'back': ((4.9, 16.95, 1.15), (4.15, 15.17, .56), 42),
         'drive': ((3.42, 15.30, .62), (4.16, 15.35, .42), 40), 'bars': ((3.40, 14.15, 1.30), (4.17, 14.86, .84), 42), 'left': ((6.05, 14.85, 1.0), (4.17, 15.17, .57), 43)}


def main():
    coll = pc.fresh(); build(coll)
    if '--glb' in pc.args():
        import pole_export; pole_export.write(coll, pc.opt('--glb'), .012); return
    pc.ground((2.65, 6.5, 12.5, 18)); pc.kit.evening_light()
    c = bpy.context.scene.collection                         # the shop window's light, which falls on it in the street
    lamps = [light(c, 'window', 'AREA', (4.9, 16.0, 1.9), 26, (255, 190, 140), 1.6, to=(4.1, 15.4, .5), size_y=1.0),
             light(c, 'street', 'AREA', (1.7, 13.2, 3.4), 125, (255, 206, 176), .5, to=(4.17, 15.3, .5)),
             light(c, 'sky', 'AREA', (2.6, 16.6, 3.0), 95, (176, 190, 255), 2.2, to=(4.17, 15.2, .5)),
             light(c, 'sunset', 'AREA', (2.3, 18.3, 1.15), 105, (255, 124, 92), .9, to=(4.17, 15.3, .55), size_y=.5), light(c, 'low', 'AREA', (6.6, 14.9, .75), 42, (168, 182, 255), 1.4, to=(4.17, 15.2, .4), size_y=.6),
             light(c, 'dusk', 'AREA', (6.0, 17.6, 1.5), 48, (255, 138, 110), .8, to=(4.17, 15.2, .55), size_y=.5)]
    floor = bpy.data.collections.new('floor')                # each lamp twice: one seen in the bicycle's metal, its like for the paving, which must not mirror it
    for o in [o for o in bpy.data.objects if o.type == 'MESH' and o.name not in coll.objects]:
        floor.objects.link(o)
    for o in list(lamps):
        q = o.copy(); q.data = o.data.copy(); c.objects.link(q); lamps.append(q); q.visible_glossy = False; q.data.energy *= 1.25 if o.name.startswith('street') else .40; q.light_linking.receiver_collection = floor
        o.visible_glossy = o.name.split('.')[0] in ('window', 'street', 'sky'); o.light_linking.receiver_collection = coll
    pc.proofs(coll, VIEWS, (935, 630, 995, 705), ('building_b', 'pole'), lamps, (1.6, .11), street=(2.65, 13.6, 7.5, 21.4), zoom=10)


if __name__ == '__main__':
    main()
