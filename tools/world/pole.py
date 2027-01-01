"""The street pole at 8.89 m with its curved arm and its lit street lamp.

    blender -b --factory-startup -P tools/world/pole.py -- --render DIR [--only front,close,...] [--samples N]

The pole's trace is COCC in assets/street.js (columns 1023..1064, rows 50..751), the arm and the head are
tools/pole_lamp.py's (its constants, in metres), the bands stand on the painted rows (81, 183, 215, 268, 313, 423). Behind,
where the painting does not see: the step bolts, the lamp's switch box, its risers, a rack of insulators, two plates.
"""
import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pole_common as pc  # noqa: E402
from pole_common import CX, CY, EYE, F, Geo, Net, bend, lin, light, pbr  # noqa: E402

D = 8.89
S = D / F                                                    # metres a pixel at the pole
sx = lambda c: (c - CX) * S
sz = lambda r: EYE + (CY - r) * S
PX, R = sx(1043.4), 20.4 * S                                 # its middle, its radius (0.19 m)
near = lambda r, k=.8: EYE + (CY - r) * (D - k * R) / F      # (a row read on its near side: k 1 the nearest line, 0 its edges)
FOOT, BANDS = .15, (81, 183, 215, 268, 313.5, 423.5)
# the lamp's head (tools/pole_lamp.py)
ZC, XH, AH, BH, YB, HN, HB = 8.885, 1.705, .27, .115, 5.63, .065, .105
XL, AL, BL, BULGE = 1.695, .215, .104, .042
COLLAR = (1.95, 2.02, .032, .05)


def rim_glow():
    """The flange round the lens, lit by it: peach against the glass, falling to a dull red at the hood."""
    N = Net('p_rim'); e = N.n('Emission'); r = N.n('ValToRGB'); N.put(r.inputs[0], N.attr('edge')); el = r.color_ramp.elements
    el[0].position, el[0].color = 0, (*pc.seen((168, 66, 66)), 1); el[1].position, el[1].color = 1, (*pc.seen((252, 150, 126)), 1)
    k = el.new(.55); k.color = (*pc.seen((234, 106, 92)), 1)
    N.put(e.inputs[0], N.mix(N.math('MULTIPLY', N.step(N.noise(60, 5, .7), .4, .7), .25), r.outputs[0], pc.seen((120, 56, 60)))); N.put(N.out.inputs[0], e.outputs[0])
    N.m['base'] = list(lin((232, 108, 100))); N.m['emit'] = 1.0
    return N.m


def mats():
    m = {}
    P = lambda k, *a, **kw: m.__setitem__(k, pbr('p_' + k, *a, **kw))
    P('concrete', (120, 108, 132), (86, 79, 98), scale=2.2, grain=85, grain_amt=.44, rough=.95, bump=.60, streak=1.0, grime=.55, damp=.9, wear=(124, 116, 130), wear_amt=.5, crisp=(.8, 1.01), rings=tuple(BZ.values()), mottle=.9, broad=.45,
      cracks=.60, rough_var=.40, spec=.10, tone=.04, stucco=.03, rise=(.5, .92, 6.5, 1.95), soot=(PX, D, D / math.hypot(PX, D), -PX / math.hypot(PX, D), .93),
      kiss=(PX, D, D / math.hypot(PX, D), -PX / math.hypot(PX, D), .140, .186, 5.45, 6.36, (212, 98, 60), 2.9))
    P('mend', (132, 122, 138), (100, 93, 108), rough=.95, bump=.7, stucco=.4, grain=70, grain_amt=.4, streak=.7, grime=.6, mottle=.8, rise=(.5, .88, 6.5, 1.7), soot=(PX, D, D / math.hypot(PX, D), -PX / math.hypot(PX, D), .93))
    P('mortar', (128, 120, 126), (94, 88, 98), rough=.95, bump=.6, streak=0, grime=.7, wear=(150, 144, 146), cracks=.8)
    P('cap', (62, 66, 88), (46, 50, 70), wear=(120, 122, 148), rough=.45, metal=.2, streak=.3, bump=.05)
    P('band', (172, 170, 196), (138, 138, 166), wear=(222, 220, 230), rough=.45, metal=.45, streak=.25, bump=.03)
    P('galv', (160, 162, 184), (126, 130, 154), wear=(180, 182, 194), rough=.42, metal=.6, streak=.45, bump=.05)
    P('arm', (130, 140, 172), (104, 114, 146), wear=(156, 156, 176), rough=.42, metal=.35, streak=.8, bump=.06, crisp=.5, rough_var=.35)
    P('hood', (104, 113, 142), (80, 88, 116), wear=(176, 168, 186), wear_amt=1.0, rough=.5, metal=.2, streak=.9, grime=1.1, bump=.10, mottle=1.0, scale=7, crisp=(.7, 2.2), rough_var=.35)
    P('pvc', (132, 136, 142), (104, 108, 116), wear=(150, 150, 160), rough=.55, streak=.4, bump=.04)
    P('box', (188, 178, 156), (160, 150, 132), wear=(190, 188, 188), rough=.5, streak=.6, grime=.6, bump=.06)
    P('rubber', (24, 24, 30), rough=.7, streak=0, bump=.03)
    P('cover', (128, 130, 154), (96, 98, 122), wear=(150, 110, 92), rough=.5, metal=.4, streak=.6); P('dim', (58, 58, 72), (44, 44, 58), rough=.6, streak=.3)
    P('joint', (56, 50, 56), rough=.95, bump=.4, streak=0); P('shoe', (140, 134, 154), (106, 102, 124), wear=(150, 98, 74), wear_amt=.9, rough=.55, metal=.3, streak=.5, grime=1.0, damp=1, bump=.12)
    P('rust', (138, 82, 60), (92, 54, 46), rough=.85, metal=.2, bump=.35)
    P('porcelain', (222, 218, 214), (190, 188, 192), rough=.18, streak=.4, bump=.02)
    P('yellow', (222, 172, 58), (190, 140, 44), rough=.55, streak=.35, wear=(170, 160, 150))
    P('blue', (46, 86, 160), (38, 72, 138), rough=.45, streak=.3, wear=(150, 160, 180))
    P('white', (220, 218, 214), (196, 194, 196), rough=.5, streak=.35, wear=(170, 160, 150))
    P('ink', (30, 30, 40), rough=.6, streak=0)
    P('paper', (204, 194, 174), (180, 168, 150), rough=.9, streak=.4, bump=.1)
    P('grass', (86, 118, 72), (62, 90, 58), rough=.7, tone=.4, streak=0, ao=False)
    P('brass', (190, 146, 84), (150, 110, 62), rough=.35, metal=.9, streak=0)
    N = Net('p_lens'); e = N.n('Emission'); t = N.attr('edge')
    r = N.n('ValToRGB'); N.put(r.inputs[0], t); el = r.color_ramp.elements
    el[0].position, el[0].color = 0, (*pc.seen((255, 250, 250)), 1); el[1].position, el[1].color = 1, (*pc.seen((240, 116, 100)), 1)
    for q, c in ((.24, (255, 240, 234)), (.33, (255, 212, 190)), (.50, (253, 182, 156)), (.60, (248, 140, 116))):
        k = el.new(q); k.color = (*pc.seen(c), 1)
    N.put(e.inputs[0], r.outputs[0]); e.inputs[1].default_value = 1.0; N.put(N.out.inputs[0], e.outputs[0])
    N.m['base'] = list(lin((255, 190, 158))); N.m['emit'] = 1.25; m['lens'] = N.m; m['stain'] = pc.stain('p_stain', (12, 12, 20), .5); m['ruststain'] = pc.stain('p_ruststain', (120, 62, 44), .75); m['pale'] = pc.stain('p_pale', (150, 142, 160), .18); m['damp'] = pc.stain('p_damp', (18, 16, 22), .6); m['rim'] = rim_glow()
    return m


TURN = math.degrees(math.atan2(D, PX)) - 90                  # the eye sees it 20 degrees off the street's own axis


BZ = {b: near(b + .3, .35) if b in (183, 215) else near(b, .55) for b in BANDS}      # (a hoop bows upward to an eye below: its mean stands on the painted row)


def around(a, r=R, z=0.0):
    """A point round the pole: a in degrees, 0 at its right edge as the painting sees it, 90 away from the eye, 270 toward it."""
    a = math.radians(a + TURN)
    return (PX + r * math.cos(a), D + r * math.sin(a), z)


def on(g, a, z, r=R):
    """A frame on the pole's face: u along it, v up, w out."""
    t = math.radians(a + TURN); n = Vector((math.cos(t), math.sin(t), 0)); u = Vector((0, 0, 1)).cross(n); p = around(a, r, z)
    return g.push(Matrix(((u.x, 0, n.x, p[0]), (u.y, 0, n.y, p[1]), (u.z, 1, n.z, p[2]), (0, 0, 0, 1))))


def nut(g, m, p, q, r=.011, washer=True):
    p, q = Vector(p), Vector(q); d = (q - p).normalized()
    if washer:
        g.cyl(m, p, p + d * .003, r * 1.5, seg=18, bev=.001)
    g.cyl(m, p + d * .003, p + d * .013, r, seg=6, bev=.0015); g.cyl(m, p + d * .013, q, r * .55, seg=12, bev=.0015)


def run(g, m, a0, a1, z, length, w=.0012):
    """Run-off down the shaft from height z, between two angles."""
    n = max(4, int(abs(a1 - a0) / 6)); vs, ed = [], []
    mid, hw = (a0 + a1) / 2, (a1 - a0) / 2; drift = g.rnd.uniform(-.25, .25); rows = ((0, 1, 1), (.14, .9, .92), (.34, .72, .66), (.60, .45, .42), (1, 0, .14))
    for t, k, wd in rows:
        for i in range(n + 1):
            vs.append(around(mid + hw * (drift * t + wd * (2 * i / n - 1)), R + w, z - length * t * (1 - .30 * abs(2 * i / n - 1)))); ed.append(k * (0 if i in (0, n) else 1))
    g.add(m, vs, [(r * (n + 1) + i, r * (n + 1) + i + 1, (r + 1) * (n + 1) + i + 1, (r + 1) * (n + 1) + i) for r in range(len(rows) - 1) for i in range(n)], ed, True)


def weather(g, M):
    """Rain and rust: under the bands, the cap, the bolts; the casting's joints; scraps of old notices; damp at the foot."""
    r = g.rnd
    for k, b in enumerate(BANDS):
        z = BZ[b] - .016
        for a in range(0, 360, 45):
            if r.random() < .8:
                q = a + r.uniform(-12, 12); run(g, M['ruststain'] if r.random() < .45 else M['stain'], q, q + r.uniform(16, 46), z, r.uniform(.25, .75))
        run(g, M['ruststain'], (100, 60, 60, 140, 75, 110)[k] - 12, (100, 60, 60, 140, 75, 110)[k] + 12, z, .5)
    for a in range(0, 360, 60):
        q = a + r.uniform(-20, 20); run(g, M['stain'], q, q + r.uniform(10, 40), near(63), r.uniform(.15, .6))
    for z in (3.62, 1.92):                                   # where one cast length met the next
        g.lathe(M['concrete'], [[(R + .0002, z - .005), (R + .0010, z - .002), (R + .0010, z + .002), (R + .0002, z + .005)]], Matrix.Translation((PX, D, 0)), 90, .5)
    for a in range(196, 292, 9):                             # long threads of rain down the lit side
        run(g, M['stain'], a + r.uniform(-3, 3), a + r.uniform(4, 9), r.uniform(2.2, 6.0), r.uniform(.9, 1.7), .0010)
    for a, z, w, h in ((206, 1.55, 20, .16), (222, 1.22, 14, .22), (196, .92, 26, .12), (238, .72, 16, .10), (188, 1.95, 18, .20), (330, 1.4, 16, .15), (20, 1.1, 22, .14), (60, .8, 26, .12), (214, 3.3, 22, .3), (228, 4.9, 16, .35)):
        run(g, M['pale'], a, a + w, z, h, .0014)             # rubbed places, what is left of old bills
    for a, z, w, h in ((20, 4.35, .13, .20), (118, 3.25, .16, .30), (300, 1.15, .12, .17), (70, 1.02, .17, .22)):
        on(g, a, z); g.warp = pc.bent(R); f = [r.uniform(0, 6.28) for _ in range(3)]; q = []
        for i in range(44):
            t = 2 * math.pi * i / 44; k = 1 + .16 * math.sin(2 * t + f[0]) + .10 * math.sin(3 * t + f[1]) + .05 * math.sin(7 * t + f[2]) + r.uniform(-.03, .03); q.append((w / 2 * k * math.cos(t), h / 2 * k * math.sin(t)))
        g.add(M['mend'], [(0, 0, .0016)] + [(x * .5, y * .5, .0016) for x, y in q] + [(x, y, .0013) for x, y in q] + [(x * 1.02, y * 1.02, -.001) for x, y in q], [(0, 1 + i, 1 + (i + 1) % 44) for i in range(44)] + [(1 + 44 * j + i, 1 + 44 * (j + 1) + i, 1 + 44 * (j + 1) + (i + 1) % 44, 1 + 44 * j + (i + 1) % 44) for j in (0, 1) for i in range(44)], None, True, .5)
        g.tube(M['ink'], [(x * 1.015, y * 1.015, .0008) for x, y in q[5:24]], .0011, 5, flat=.5); g.warp = None; g.pop(); run(g, M['stain'], a - 14, a + 12, z - h / 2, .42, .0018)
    for a in (205, 232, 258, 318, 344, 12):
        z = r.uniform(.55, .95)
        for k in range(3):
            run(g, M['pale'], a + k * 3.5, a + k * 3.5 + r.uniform(2.5, 5), z + r.uniform(-.06, .06), r.uniform(.05, .13), .0019)
    n = 40; vs, ed = [], []                                  # the wet ring round its foot
    for t, k in ((.205, 1), (.30, .8), (.52, 0)):
        for i in range(n):
            q = 2 * math.pi * i / n; vs.append((PX + t * math.cos(q) * (1 + .10 * math.sin(3 * q)), D + t * math.sin(q), FOOT + .0035)); ed.append(k)
    g.add(M['damp'], vs, [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(2) for i in range(n)], ed, True)


def shaft(g, M):
    """The concrete shaft: cast in a steel mould (its two seams), a hair of taper, its collar of mortar in the paving."""
    n = 60; seg = 72; rnd = g.rnd
    top = near(60)
    g.grid(M['concrete'], lambda s, t: (PX + (R + .0006 * math.sin(s * 44 + t * 9)) * math.cos(2 * math.pi * s), D + (R + .0006 * math.sin(s * 44 + t * 9)) * math.sin(2 * math.pi * s),
                                        FOOT - .1 + (top - FOOT + .1) * t), seg, n, True, .5)
    for a in (150, 330):
        on(g, a, 0); g.box(M['concrete'], (-.004, FOOT, -.004), (.004, top, .0022), .0015, .45); g.pop()
    def ring(r0, amp, k=160):
        return [(PX + (r0 + amp * (math.sin(3 * t + 1) + .5 * math.sin(7 * t) + .35 * math.sin(17 * t + 2))) * math.cos(t), D + (r0 + amp * (math.sin(3 * t + 1) + .5 * math.sin(7 * t) + .35 * math.sin(17 * t + 2))) * math.sin(t))
                for t in (2 * math.pi * i / k for i in range(k))]
    g.prism(M['joint'], ring(R + .030, .002), FOOT - .05, FOOT + .0025, .001, smooth=True)            # the paving cut round, its joint, the poured collar
    g.prism(M['mortar'], ring(R + .022, .002), FOOT - .05, FOOT + .006, .004, smooth=True)
    T_ = Matrix.Translation((PX, D, 0))                       # a steel shoe in two halves, flanged and bolted
    g.lathe(M['shoe'], [['e', (R + .008, FOOT + .004), (R + .009, FOOT + .008)], [(R + .009, FOOT + .008), (R + .009, FOOT + .165)], ['e', (R + .009, FOOT + .165), (R + .007, FOOT + .170)], [(R + .007, FOOT + .170), (R - .001, FOOT + .172)]], T_, 96, .5)
    for a in range(8):
        on(g, 22 + 45 * a, FOOT + .145, R + .012); g.cyl(M['rust'], (0, 0, .0005), (0, 0, .0016), .0125, seg=14, bev=.0003); nut(g, M['galv'], (0, 0, .001), (0, 0, .014), .0068, False); g.pop()
    for a in (0, 180):
        on(g, a + 12, FOOT + .10, R + .012)
        for s in (-1, 1):
            g.box(M['shoe'], (s * .003 - .002, -.062, 0), (s * .003 + .002, .062, .022), .001)
        for v in (-.036, .036):
            g.cyl(M['galv'], (-.014, v, .012), (.014, v, .012), .0055, seg=6); g.cyl(M['galv'], (-.020, v, .012), (.020, v, .012), .0032, seg=10)
        g.pop()
    for i in range(26):                                      # grit and tufts caught at the foot
        a = rnd.uniform(0, 360); r = R + rnd.uniform(.09, .30); s = rnd.uniform(.002, .006); p = around(a, r, FOOT + s * .4)
        g.rbox(M['mortar'], p, (s * 2, s * 1.6, s * 1.4), (rnd.random(), rnd.random(), rnd.random() * 3), s * .5)
    for a in (22, 48, 74, 108, 131, 196):
        for k in range(9):
            r = R + .026 + rnd.uniform(-.005, .005); b = a + rnd.uniform(-6, 6); p = Vector(around(b, r, FOOT)); h = rnd.uniform(.05, .13); d = Vector((rnd.uniform(-.05, .05), rnd.uniform(-.05, .05), 0)); w = .003
            q = Vector((-math.sin(math.radians(b)), math.cos(math.radians(b)), 0)) * w
            g.add(M['grass'], [p - q, p + q, p + d * .4 + Vector((0, 0, h * .6)) + q * .8, p + d * .4 + Vector((0, 0, h * .6)) - q * .8, p + d + Vector((0, 0, h))], [(0, 1, 2, 3), (3, 2, 4)], [0, 0, .3, .3, 1])


def splat(g, M, p, s):
    """A dropping, dried: a flat blot, two drops by it."""
    for dx, dy, k in ((0, 0, 1), (1.5, .4, .32), (-.7, 1.4, .24)):
        q = [(p[0] + s * dx + s * k * g.rnd.uniform(.65, 1.15) * math.cos(t), p[1] + s * dy + s * k * g.rnd.uniform(.65, 1.15) * math.sin(t)) for t in (2 * math.pi * i / 14 for i in range(14))]; g.prism(M['white'], q, p[2] - .004, p[2] + .0012, .0006)


def cap(g, M):
    """The domed steel cap: a skirt with its rolled lip, three set screws, a low dome."""
    z0, zs, zt = near(61.4), near(55.4), near(49.5); r = R - .004
    dome = [(r * math.cos(a), zs + (zt - zs) * math.sin(a)) for a in (math.pi / 2 * i / 10 for i in range(11))]
    g.lathe(M['cap'], [['e', (r + .006, z0), (r + .016, z0 + .001), (r + .018, z0 + .006), (r + .017, z0 + .014), (r + .004, z0 + .022)], [(r + .004, z0 + .022), (r, zs - .006)],
                       ['e', (r, zs - .006), (r - .004, zs + .002)], [(max(a - .004, 0), b + .002) for a, b in dome]], Matrix.Translation((PX, D, 0)), 64)
    g.lathe(M['rubber'], [[(R + .0006, z0 - .020), (R + .0030, z0 - .016), (R + .0035, z0 + .002)]], Matrix.Translation((PX, D, 0)), 64)
    g.cyl(M['band'], (PX, D, zt - .002), (PX, D, zt + .006), .022, seg=6, bev=.002); g.tube(M['galv'], [(PX + .020 * math.cos(q), D, zt + .010 + .026 * math.sin(q)) for q in (math.pi * i / 12 for i in range(13))], .0042, 9)
    for a, q_, s_ in ((70, .75, .016), (82, .62, .010), (230, .9, .012)):
        splat(g, M, Vector(around(a, r * math.cos(q_), zs + (zt - zs) * math.sin(q_) + .0022)), s_)
    for a in (15, 135, 195, 255):
        nut(g, M['band'], around(a, r + .001, z0 + .035), around(a, r + .018, z0 + .035), .008)


def strap(g, M, z, w=.0135, buckle=100, lug=None):
    """A steel band round the pole: rolled edges, a doubled tail, its screw buckle; rust under it."""
    t = .0035; r = R + .0075
    g.lathe(M['band'], [['e', (r, z - w / 2), (r + t, z - w / 2 + .003)], [(r + t, z - w / 2 + .003), (r + t * .6, z), (r + t, z + w / 2 - .003)],
                        ['e', (r + t, z + w / 2 - .003), (r, z + w / 2)]], Matrix.Translation((PX, D, 0)), 72)
    a0 = math.radians(buckle)
    g.lathe(M['band'], [['e', (r + t, z - w * .38), (r + 2 * t, z - w * .34)], [(r + 2 * t, z - w * .34), (r + 2 * t, z + w * .34)], ['e', (r + 2 * t, z + w * .34), (r + t, z + w * .38)]],
            Matrix.Translation((PX, D, 0)), 14, arc=(a0, a0 + .75))
    on(g, buckle, z, r + t)
    g.box(M['galv'], (-.030, -w * .62, 0), (.030, w * .62, .016), .004); g.cyl(M['galv'], (-.048, 0, .014), (.044, 0, .014), .0085, seg=16)
    g.cyl(M['galv'], (.044, 0, .014), (.056, 0, .014), .011, seg=6)
    for k in range(9):
        g.cyl(M['galv'], (-.045 + k * .006, 0, .014), (-.042 + k * .006, 0, .014), .0098, seg=12, bev=.001)
    g.pop()


def arm(g, M):
    """The arm: one tube on its painted line, up from its cap, over, out to the head; two brackets hold it to the bands."""
    ra = 2.3 * S; P = lambda c, r: (sx(c), D, sz(r))
    pts = [P(1010.5, 227), P(1010.5, 192)]
    b = [Vector(P(*q)) for q in ((1010.5, 192), (1010.5, 173), (994, 169.98), (976, 166.2))]
    for i in range(1, 19):
        t = i / 18; pts.append(tuple(b[0] * (1 - t) ** 3 + b[1] * 3 * t * (1 - t) ** 2 + b[2] * 3 * t * t * (1 - t) + b[3] * t ** 3))
    pts.append(P(947, 159.9)); pts.append((COLLAR[0] + .05, ZC, YB + COLLAR[3]))
    g.tube(M['arm'], pts, ra, 24)
    g.cyl(M['cap'], P(1010.5, 228.4), P(1010.5, 225.6), ra + .004, seg=24, bev=.003)
    q, r_ = Vector(P(968, 164.5)), Vector(P(965, 163.9)); g.cyl(M['arm'], q, r_, ra + .004, seg=24, bev=.002); g.cyl(M['rust'], q + (q - r_) * .10, q, ra + .0015, seg=24, bev=.0005); nut(g, M['band'], q.lerp(r_, .5) - Vector((0, ra + .003, 0)), q.lerp(r_, .5) - Vector((0, ra + .016, 0)), .006, False)
    for c_, r2_ in ((990, 169.4),):              # two clips, the cable they once held painted over
        w_ = Vector(P(c_, r2_)); u_ = (Vector(P(c_ + 3, r2_ + (1.0 if c_ > 980 else .65))) - w_).normalized(); g.cyl(M['band'], w_ - u_ * .007, w_ + u_ * .007, ra + .0028, seg=22, bev=.001); g.cyl(M['rust'], w_ + u_ * .007, w_ + u_ * .020, ra + .0006, ra + .0002, 22, 0)      # the joint's sleeve
    for row in (183, 215):
        z = BZ[row]; x = sx(1010.5); h = .023
        # two half clamps round the tube, bolted; a flat bar on each side to the band's lug
        g.cyl(M['band'], (x, D, z - h * 1.15), (x, D, z + h * 1.15), ra + .010, seg=24, bev=.003); g.box(M['band'], (x - ra - .020, D - ra - .012, z - h * .95), (x + ra + .020, D - ra - .005, z + h * .95), .002)
        for s in (-1, 1):
            g.box(M['band'], (x - ra - .010, D + s * (ra + .004) - .003, z - h / 2), (PX - R + .010, D + s * (ra + .004) + .003, z + h / 2), .002)
        for xx in (x - ra - .003, x + ra + .016, PX - R - .012):
            nut(g, M['band'], (xx, D - ra - .008, z), (xx, D - ra - .020, z), .0058); nut(g, M['band'], (xx, D + ra + .008, z), (xx, D + ra + .020, z), .0058)
            g.cyl(M['band'], (xx, D - ra, z), (xx, D + ra, z), .005, seg=10)
        on(g, 180 - TURN, z); g.box(M['band'], (-.036, -.013, .002), (.036, .013, .010), .003); g.pop()
    # its cable: out of the tube's foot, back round the pole to the riser
    f = P(1010.5, 227)
    g.tube(M['rubber'], bend([(f[0], D + ra, sz(222)), (f[0], D + .07, sz(223)), (f[0] + .02, D + .15, sz(226)), around(140, R + .02, sz(229)), around(118, R + .024, sz(236))], .05), .006, 10)
    g.cyl(M['pvc'], (f[0], D + ra - .002, sz(222)), (f[0], D + ra + .016, sz(222)), .012, seg=6)


def head(g, M):
    """The head: a pressed hood (a stadium in plan), its ribs, latch, hinge and screws; the milky lens bowl under it."""
    smooth = lambda t: max(0, min(1, t)) ** 2 * (3 - 2 * max(0, min(1, t)))
    crown = lambda x: HN + (HB - HN) * smooth((x - (XH - AH)) / (2 * AH))

    def plan(s, p, xc, a, b):
        """A point of the stadium: s round it (0..1), p from its middle line (0) to its edge (1)."""
        L, q = 2 * (a - b), math.pi * b; T = 2 * L + 2 * q; u = (s % 1) * T
        if u < L:
            return xc - L / 2 + u, ZC - b * p
        u -= L
        if u < q:
            t = -math.pi / 2 + u / b; return xc + L / 2 + b * p * math.cos(t), ZC + b * p * math.sin(t)
        u -= q
        if u < L:
            return xc + L / 2 - u, ZC + b * p
        t = math.pi / 2 + (u - L) / b
        return xc - L / 2 + b * p * math.cos(t), ZC + b * p * math.sin(t)

    def hood(s, t):
        p = math.sin(t * math.pi / 2) ** .8; x, y = plan(s, p, XH, AH, BH)
        return x, y, YB + .010 + (crown(x) - .010) * max(0, 1 - p ** 6) ** (1 / 6)
    n = 96
    g.grid(M['hood'], hood, n, 22, True, .5)
    for s_ in (-1, 1):                                       # its pressed shoulder, where the sky catches it
        g.tube(M['band'], [(x, ZC + s_ * BH * .80, YB + .010 + (crown(x) - .010) * (1 - .80 ** 6) ** (1 / 6) + .0012) for x in (XH - AH * .58 + AH * 1.18 * i / 30 for i in range(31))], .0020, 6, False, .5)
    # the rolled rim, the gasket, the underside's flange with its screws
    rim = lambda o, z: [(plan(i / n, 1 + o / BH, XH, AH, BH) + (z,)) for i in range(n)]
    g.tube(M['hood'], rim(-.002, YB + .006), .0065, 10, True, .6)
    fa = [Vector((*plan(i / n, .99, XH, AH, BH), YB + .001)) for i in range(n)]; fb = [Vector((*plan(i / n, 1.0, XL, AL, BL), YB + .003)) for i in range(n)]
    vs = [a.lerp(b, t / 4) for t in range(5) for a, b in zip(fa, fb)]
    g.add(M['rim'], [tuple(v) for v in vs], [(t * n + i, t * n + (i + 1) % n, (t + 1) * n + (i + 1) % n, (t + 1) * n + i) for t in range(4) for i in range(n)], [t / 4 for t in range(5) for _ in range(n)], True)
    g.tube(M['rubber'], [(plan(i / n, 1.0, XL, AL, BL) + (YB + .001,)) for i in range(n)], .0035, 8, True)
    # the lens: its colour goes by its own distance from the middle; ribbed across
    n = 240; vs, fs, ed = [], [], []; k = 20
    for j in range(k + 1):
        p = max(j / k, 1e-3)
        for i in range(n):
            x, y = plan(i / n, p, XL, AL, BL); rib = math.sin((x - XL) * 2 * math.pi / .020); vs.append((x, y, YB - BULGE * math.sqrt(max(0, 1 - p * p)) - .0006 * rib * (1 - p ** 4))); ed.append(min(1, max(0, p ** 1.35 + .035 * rib * (1 - p ** 4))))
    for j in range(k):
        for i in range(n):
            a, b = j * n + i, j * n + (i + 1) % n; fs.append((a, a + n, b + n, b))
    g.add(M['lens'], vs, fs, ed, True)
    for x in (XH - .19, XH - .06, XH + .07, XH + .19):          # ribs pressed over the hood
        c = crown(x); pts = []
        for i in range(13):
            y = -1 + 2 * i / 12; p = abs(y) * .97; pts.append((x, ZC + y * BH * .97, YB + .010 + (c - .010) * max(0, 1 - p ** 6) ** (1 / 6) + .0006))
        g.tube(M['hood'], pts, .0028, 6, False, .75)
    top_ = lambda x, y: YB + .010 + (crown(x) - .010) * max(0, 1 - (abs(y) / BH) ** 6) ** (1 / 6)
    for x, y in ((XH - .155, -.050), (XH - .155, .050), (XH + .125, -.055), (XH + .125, .055)):      # the lid's four screws, rust round them
        z_ = top_(x, y); g.cyl(M['rust'], (x, y + ZC, z_ - .001), (x, y + ZC, z_ + .0012), .0105, seg=14, bev=.0004); nut(g, M['band'], (x, y + ZC, z_), (x, y + ZC, z_ + .011), .0058, False)
    for x, y, s_ in ((XH - .02, .022, .013), (XH + .085, -.030, .010), (XH - .105, -.012, .008)):
        splat(g, M, Vector((x, ZC + y, top_(x, y) + .0008)), s_)
    g.tube(M['rubber'], rim(.0005, YB + .024), .0016, 6, True)                                            # where the lid closes on the pan
    for s_ in (-1, 1):
        g.cyl(M['band'], (XH + AH - .030, ZC + s_ * .050 - .018, YB + .028), (XH + AH - .030, ZC + s_ * .050 + .018, YB + .028), .0060, seg=14); g.box(M['band'], (XH + AH - .040, ZC + s_ * .050 - .016, YB + .030), (XH + AH - .012, ZC + s_ * .050 + .016, YB + .034), .001)
    g.box(M['galv'], (XH - .05, ZC + BH - .006, YB + .034), (XH + .05, ZC + BH + .0015, YB + .052), .001); g.push(Matrix.Translation((XH, ZC + BH + .0016, YB + .043)) @ Matrix.Rotation(math.pi, 4, 'Z') @ Matrix.Rotation(math.pi / 2, 4, 'X')); g.text(M['ink'], '街24 200V', .013, .0006); g.pop()
    g.box(M['band'], (XH - AH - .004, ZC - .018, YB + .002), (XH - AH + .012, ZC + .018, YB + .030), .003)     # the latch at the nose
    g.cyl(M['band'], (XH - AH - .003, ZC - .022, YB + .006), (XH - AH - .003, ZC + .022, YB + .006), .004, seg=10)
    for s in (-1, 1):
        g.cyl(M['band'], (XH + AH - .07, ZC + s * (BH + .001), YB + .008), (XH + AH - .045, ZC + s * (BH + .001), YB + .008), .006, seg=12)
        for x in (XH - .12, XH + .03):
            nut(g, M['band'], (x, ZC + s * (BH - .003), YB + .022), (x, ZC + s * (BH + .009), YB + .022), .005)
    # the collar the arm goes into, its two set screws
    x0, x1, r, h = COLLAR
    g.cyl(M['hood'], (x0 - .03, ZC, YB + h), (x1, ZC, YB + h - .003), r + .004, r, 28, .004); g.cyl(M['hood'], (x1 - .012, ZC, YB + h - .003), (x1 + .004, ZC, YB + h - .003), r + .004, seg=28, bev=.003)
    g.cyl(M['arm'], (x1 + .006, ZC, YB + h - .004), (x1 + .016, ZC, YB + h - .006), .046, seg=28, bev=.003); g.cyl(M['arm'], (x1 - .006, ZC, YB + h - .003), (x1 + .004, ZC, YB + h - .004), .046, seg=28, bev=.003)      # the flange, its four bolts
    for a in range(4):
        q = math.radians(45 + 90 * a); yy, zz = .036 * math.cos(q), .036 * math.sin(q); nut(g, M['band'], (x1 + .016, ZC + yy, YB + h - .005 + zz), (x1 + .032, ZC + yy, YB + h - .006 + zz), .0065, False); g.cyl(M['band'], (x1 - .016, ZC + yy, YB + h - .003 + zz), (x1 - .006, ZC + yy, YB + h - .004 + zz), .0062, seg=6)
    for x in (x0 + .012, x0 + .042):
        nut(g, M['band'], (x, ZC - r + .001, YB + h), (x, ZC - r - .014, YB + h), .006)


def lines(g, M):
    """What runs up the shaft: the two thin wire covers on the eye's side, the riser on the right, the lamp's riser behind."""
    for c, w, r0, m in ((1038.4, .0048, 83, 'cover'), (1052, .0030, 83, 'dim')):
        off = sx(c) - PX; a = 360 - math.degrees(math.acos(off * math.cos(math.radians(TURN)) / R)); on(g, a, 0)
        z = FOOT + .02
        while z < sz(r0) - .05:                                # lengths of cover, butted
            e = min(z + 1.6, sz(r0)); g.box(M[m], (-w, z + .001, -.004), (w, e - .001, .0045), .0018, jit=.0003); z = e
        for zz in [FOOT + .25 + .55 * i + g.rnd.uniform(-.11, .11) for i in range(11)]:
            if zz < sz(90) and g.rnd.random() < .8:
                g.box(M[m], (-w - .008, zz - .006, -.003), (w + .008, zz + .006, .0056), .0015)
                for s in (-1, 1):
                    g.cyl(M['band'], (s * (w + .005), zz, .0050), (s * (w + .005), zz, .0070), .0025, seg=8, bev=.0008)
        g.pop()
    # the riser: a plastic pipe on the right, from the ground box to 2.9 m, its bends going round behind
    r = .0205; off = R + r + .002
    pts = [around(62, off, .33), around(40, off, .40), around(18, off, .45), around(8, off, .52), around(8, off, sz(462)), around(20, off, sz(452)), around(52, off, sz(444)), around(78, off, sz(436))]
    g.tube(M['pvc'], bend(pts, .09, 8), r, 18)
    for z in (.75, 1.35, 1.95, 2.55):
        on(g, 8, z, R); g.box(M['galv'], (-.040, -.013, 0), (.040, .013, .004), .0015); g.cyl(M['galv'], (0, -.013, r + .002), (0, .013, r + .002), r + .003, seg=20, bev=.001)
        for s in (-1, 1):
            nut(g, M['band'], (s * .032, 0, .003), (s * .032, 0, .014), .005)
        g.pop()
    for z in (1.05, 2.2):
        p = around(8, off, z); g.cyl(M['pvc'], (p[0], p[1], z - .035), (p[0], p[1], z + .035), r + .003, seg=20, bev=.003)
    e = around(80, R, sz(436)); on(g, 80, sz(436)); g.box(M['pvc'], (-.045, -.045, 0), (.045, .045, .050), .008); g.box(M['pvc'], (-.038, -.038, .050), (.038, .038, .054), .003)      # the box it goes into
    for u in (-.028, .028):
        for v in (-.028, .028):
            g.cyl(M['band'], (u, v, .053), (u, v, .057), .005, seg=10, bev=.001)
    g.cyl(M['rubber'], (0, .045, .025), (0, .075, .025), .010, .007, 12); g.tube(M['rubber'], bend([(0, .07, .025), (0, .30, .014), (-.03, .9, .010), (-.03, 1.85, .010)], .1), .005, 8); g.box(M['pvc'], (-.062, 1.83, 0), (.002, 1.92, .040), .006); g.box(M['pvc'], (-.056, 1.836, .040), (-.004, 1.914, .043), .002); g.cyl(M['rubber'], (-.03, 1.80, .012), (-.03, 1.835, .014), .009, .007, 12); g.pop()
    # behind: the switch box's riser up to the arm
    g.cyl(M['pvc'], around(118, R + .016, 1.955), around(118, R + .016, 2.03), .0165, seg=18, bev=.003)
    p = [around(118, R + .016, 1.98), around(118, R + .016, sz(238))]; g.tube(M['pvc'], p, .013, 14)
    for z in (2.1, 2.8, 3.5, 4.1, 4.5, 4.9):
        on(g, 118, z); g.box(M['galv'], (-.026, -.009, 0), (.026, .009, .003), .001); g.cyl(M['galv'], (0, -.009, .016), (0, .009, .016), .0155, seg=16, bev=.001); g.pop()
    g.cyl(M['rubber'], (*p[1][:2], p[1][2] - .02), (*p[1][:2], p[1][2] + .03), .016, .009, 14)


def back(g, M):
    """The side the painting never sees."""
    # step bolts, right and left of the back line, kept inside the pole's own width
    z, s = 2.95, 1
    while z < 6.2:
        a = 90 + s * 27
        if not (4.55 < z < 5.35 and s > 0):
            p, q = Vector(around(a, R - .01, z)), Vector(around(a + g.rnd.uniform(-3, 3), R + g.rnd.uniform(.120, .138), z - g.rnd.choice((0, 0, .004, .018)))); mt = M['rust' if g.rnd.random() < .3 else 'galv']; d = (q - p).normalized()
            g.cyl(mt, p, q, .009, seg=14); g.cyl(mt, q - d * .006, q + d * .006, .017, seg=14, bev=.003)
            g.cyl(M['galv'], p + d * .009, p + d * .019, .017, seg=6, bev=.002); g.tube(M['galv'], [q - d * .004, q - d * .004 + Vector((0, 0, .028))], .006, 8)
            g.lathe(M['rust'], [[(.012, 0), (.024, .0004)]], Matrix.Translation(p + d * .0105) @ d.to_track_quat('Z', 'Y').to_matrix().to_4x4(), 14)
            run(g, M['ruststain'], a - 7, a + 7, z - .015, .35)
        z += .44; s = -s
    # the lamp's switch box: a case, a door with its rebate, hinges, a lock, a hood, a label, glands
    on(g, 90, 1.30, R)
    g.box(M['galv'], (-.10, -.02, 0), (.10, .03, .02), .003); g.box(M['galv'], (-.10, .34, 0), (.10, .39, .02), .003)
    g.box(M['box'], (-.135, 0, .018), (.135, .37, .150), .008); g.box(M['box'], (-.125, .012, .150), (.125, .352, .160), .006); g.box(M['box'], (-.145, .366, .010), (.145, .380, .178), .005)
    for v in (.07, .29):
        g.cyl(M['band'], (-.130, v - .025, .156), (-.130, v + .025, .156), .006, seg=12)
    g.cyl(M['band'], (.098, .185, .160), (.098, .185, .168), .014, seg=20); g.box(M['ink'], (.0955, .177, .168), (.1005, .193, .1686), .0002)
    g.prism(M['yellow'], [(-.045, .215), (.045, .215), (0, .293)], .160, .162, .0008); g.at(0, .241, .162); g.prism(M['ink'], [(.004, .028), (-.012, -.002), (-.001, -.002), (-.005, -.026), (.012, .006), (.001, .006)], 0, .0006, .0001); g.pop()
    g.box(M['white'], (-.07, .125, .160), (.05, .185, .1615), .0006); g.at(-.01, .155, .1615); g.text(M['ink'], '街路灯 24', .026, .0005); g.pop()
    for i in range(4):
        g.box(M['rubber'], (-.075, .040 + i * .014, .1595), (.035, .046 + i * .014, .1612), .0006)
    g.cyl(M['rubber'], (.06, 0, .08), (.06, -.03, .08), .018, .014, 16); g.cyl(M['rubber'], (-.06, .37, .08), (-.06, .42, .08), .018, .014, 16)
    g.pop()
    b0 = around(90, R + .08); g.tube(M['pvc'], bend([(b0[0] - .06, b0[1], 1.27), (b0[0] - .06, b0[1], .6), around(75, R + .022, .4), around(62, R + .0225, .33), around(62, R + .0225, .1)], .09), .013, 14)
    g.tube(M['pvc'], bend([(b0[0] + .06, b0[1], 1.70), (b0[0] + .06, b0[1], 1.80), around(118, R + .016, 1.86), around(118, R + .016, 2.0)], .05), .012, 12)
    # plates, bent to the shaft: the pole's number, the school road sign, a neighbour's notice
    def plate(a, z, w, h, m, k):
        on(g, a, z, R); g.warp = pc.bent(R); n = 14
        for d in (.0035, .0060):
            g.grid(M[m], lambda s, t: ((s - .5) * w, (t - .5) * h, d), n, 6, True, .5)
        e = [(-w / 2 + w * i / 14, h / 2, .005) for i in range(15)] + [(w / 2, h / 2 - h * i / 8, .005) for i in range(1, 9)] + [(w / 2 - w * i / 14, -h / 2, .005) for i in range(1, 15)] + [(-w / 2, -h / 2 + h * i / 8, .005) for i in range(1, 9)]
        g.tube(M[k], e, .0024, 6, True)
        for u in (-w / 2 + .012, w / 2 - .012):
            for v in (-h / 2 + .012, h / 2 - .012):
                g.cyl(M['rust'], (u, v, .006), (u, v, .0095), .0042, seg=10, bev=.001)
    plate(152, 2.28, .10, .32, 'blue', 'white')
    for i, t in enumerate(('東', '町', '12')):
        g.at(0, .094 - i * .092, .0078); g.text(M['white'], t, .066, .0006); g.pop()
    g.warp = None; g.pop(); run(g, M['ruststain'], 146, 158, 2.12, .3)
    plate(168, 3.02, .085, .20, 'white', 'galv')             # on the street's side: the lamp's number, scraps of old bills, a stencil
    for i, t in enumerate(('街灯', '24', '7')):
        g.at(0, .058 - i * .058, .0078); g.text(M['ink'], t, (.030, .040, .040)[i], .0005); g.pop()
    g.warp = None; g.pop(); run(g, M['ruststain'], 160, 176, 2.92, .4)
    for a_, z_, w_, h_ in ((172, 1.62, .11, .15), (160, 1.36, .08, .10), (176, 1.20, .07, .12), (166, 2.02, .06, .05)):
        on(g, a_, z_, R); g.warp = pc.bent(R); f1, f2 = g.rnd.uniform(0, 6), g.rnd.uniform(0, 6); q = []
        for i in range(26):
            t = 2 * math.pi * i / 26; c_, s__ = math.cos(t), math.sin(t); k_ = 1 - .30 * max(0, math.sin(2 * t + f1)) - .16 * max(0, math.sin(5 * t + f2)) + g.rnd.uniform(-.06, .06)
            q.append((w_ / 2 * k_ * math.copysign(abs(c_) ** .45, c_), h_ / 2 * k_ * math.copysign(abs(s__) ** .45, s__)))
        g.add(M['paper'], [(0, 0, .0016)] + [(x, y, .0014) for x, y in q], [(0, 1 + i, 1 + (i + 1) % 26) for i in range(26)], None, True, .5); g.warp = None; g.pop()
    plate(66, 2.46, .21, .36, 'yellow', 'ink')
    for v in (-.158, .158):
        g.box(M['ink'], (-.094, v - .002, .0062), (.094, v + .002, .0068), 0)
    for i, t in enumerate('通学路'):
        g.at(0, .100 - i * .100, .0074); g.text(M['ink'], t, .088, .0008); g.pop()
    g.warp = None; g.pop(); run(g, M['ruststain'], 38, 60, 2.28, .35); run(g, M['ruststain'], 74, 96, 2.28, .25)
    on(g, 34, 1.50, R); g.warp = pc.bent(R)
    lift = lambda x, y: .0012 + .016 * max(0, x / .085 + y / .115 - 1.35) ** 1.5 + .010 * max(0, -x / .085 - y / .115 - 1.5) ** 1.5
    g.grid(M['paper'], lambda s, t: ((s - .5) * .17 * (1 - .03 * math.sin(t * 9)), (t - .5) * .23 + .004 * math.sin(s * 13), lift((s - .5) * .17, (t - .5) * .23)), 20, 20)
    for txt, y, h in (('迷い猫', .072, .040), ('さがしています', .036, .017), ('白と茶の三毛 赤い首輪', -.046, .0115), ('見かけた方は町内会まで', -.068, .0115)):
        g.at(0, y, .0014); g.text(M['ink'], txt, h, .0004); g.pop()
    g.prism(M['ink'], [(-.022, -.026), (.020, -.026), (.024, -.010), (.016, .004), (.012, .002), (.012, .014), (.006, .008), (-.001, .008), (-.006, .014), (-.007, .001), (-.018, -.008)], .0014, .0018, 0)
    for x in (-.074, .066):
        g.box(M['white'], (x - .012, .098, .0014), (x + .020, .112, .0022), 0)
    g.warp = None; g.pop()
    # the rack: three porcelain spools on a galvanised upright, their bolts
    on(g, 90, 5.78, R)
    g.box(M['galv'], (-.022, -.10, .012), (.022, .48, .020), .002)
    for s in (-1, 1):
        g.box(M['galv'], (s * .022 - .002, -.10, .012), (s * .022 + .002, .48, .045), .001)
    for k in range(3):
        v = .0 + k * .19
        for dv in (-.045, .045):
            g.box(M['galv'], (-.018, v + dv - .003, .018), (.018, v + dv + .003, .105), .002)
        g.cyl(M['band'], (0, v - .062, .080), (0, v + .066, .080), .007, seg=12); g.cyl(M['band'], (0, v + .060, .080), (0, v + .072, .080), .013, seg=6)
        g.push(Matrix.Translation((0, v - .038, .080)) @ Matrix.Rotation(-math.pi / 2, 4, 'X'))
        g.lathe(M['porcelain'], [[(.012, 0), (.030, .002), (.036, .010), (.036, .020), (.024, .030), (.022, .038), (.024, .046), (.036, .056), (.036, .066), (.030, .074), (.012, .076)]], None, 28); g.pop()
        g.tube(M['rubber'], [(.024 * math.cos(t), v + .0006 * i, .080 + .024 * math.sin(t)) for i, t in enumerate(j * math.pi / 8 for j in range(40))], .003, 6)
    g.pop()
    for k in range(3):                                       # the service wires: off each spool, taped, down into the riser's cap
        a0 = Vector(around(90, R + .080 + .024, 5.78 + k * .19)); e = Vector(around(118, R + .016 + .002 * (k - 1), sz(238) + .02))
        g.tube(M['rubber'], bend([a0, Vector(around(100 + 2 * k, R + .088 - .01 * k, 5.70 + k * .17)), Vector(around(112 + 2 * k, R + .045 + .012 * k, 5.35)), Vector(around(120, R + .030, 5.05 + .02 * k)), e], .10, 6), .0036, 7)
        t0 = Vector(around(82, R + .080, 5.78 + k * .19)); g.tube(M['rubber'], bend([t0, t0 + Vector((.03, .03, .01)), t0 + Vector((.05, .045, -.05 - .02 * k))], .02), .0036, 7); g.cyl(M['brass'], t0 + Vector((.05, .045, -.05 - .02 * k)), t0 + Vector((.052, .046, -.062 - .02 * k)), .0016, seg=6, bev=0)
    # the light's own eye (it lights the lamp at dusk), on a small bent bracket
    on(g, 150, 5.60, R)
    g.box(M['galv'], (-.014, -.03, 0), (.014, .03, .004), .001); g.box(M['galv'], (-.014, .026, 0), (.014, .030, .07), .001)
    g.push(Matrix.Translation((0, .030, .052)) @ Matrix.Rotation(-math.pi / 2, 4, 'X')); g.lathe(M['ink'], [['e', (.022, 0), (.024, .003)], [(.024, .003), (.024, .022)]], None, 22)
    g.lathe(M['porcelain'], [[(.022 * math.cos(a), .022 + .018 * math.sin(a)) for a in (i * math.pi / 16 for i in range(9))]], None, 22); g.pop(); g.pop()
    # a few old bolts and their rust; the one the painting shows (1031, 330)
    for a, z in ((360 - math.degrees(math.acos((sx(1031.5) - PX) * .94 / R)), sz(330)), (20, 3.9), (75, 3.5), (190, 2.7), (165, 1.2)):
        p, q = around(a, R - .004, z), around(a, R + .018, z); nut(g, M['rust'], p, q, .012)
        on(g, a, z); g.prism(M['rust'], [(-.006, 0), (.006, 0), (.004, -.05), (.001, -.11), (-.003, -.06)], -.002, .0008, .0004); g.pop()


def build(collection):
    """The pole, its arm, its lamp (and the light it gives) in collection."""
    M = mats(); g = Geo('pole', 11)
    shaft(g, M); weather(g, M); cap(g, M); lines(g, M)
    for r, b in zip(BANDS, (100, 60, 60, 172, 75, 164)):
        k = 0 if r in (183, 215) else g.rnd.uniform(-.012, .012); g.push(Matrix.Translation((PX, D, BZ[r])) @ Matrix.Rotation(k, 4, Vector((math.cos(r), math.sin(r), 0))) @ Matrix.Translation((-PX, -D, -BZ[r]))); strap(g, M, BZ[r], buckle=b); g.pop()
    arm(g, M); head(g, M); back(g, M)
    o = light(collection, 'p_lamp', 'SPOT', (XL, ZC, YB - .06), 5200, (255, 158, 116), .05, to=(XL - 1.45, ZC - .2, 0), spot=46); o.data.spot_blend = .95      # (thrown on the road, clear of the shaft)
    light(collection, 'p_lamp_side', 'POINT', (XL, ZC, YB - .09), 5, (255, 170, 140), .10)
    q = around(52, 1.0, 5.70)
    light(collection, 'p_edge', 'AREA', q, .9, (255, 104, 62), .10, to=(PX, D, 5.75), size_y=1.3, spread=80)     # the painted warm edge
    light(collection, 'p_neck', 'POINT', (2.10, ZC - .03, 5.53), .8, (255, 158, 118), .05)
    light(collection, 'p_face', 'POINT', (2.62, D - .42, 5.28), 1.1, (255, 148, 112), .10)
    light(collection, 'p_spill', 'POINT', (2.20, D - .16, 5.36), 3.6, (255, 150, 104), .05)
    return g.lay(collection)


VIEWS = {'orbit': ((2.75, 8.9, 3.45), 9.2, (3.2, 5.6), 30, 170), 'close': ((.2, 6.6, 5.0), (2.55, 8.95, 5.6), 36), 'back': ((5.0, 11.8, 3.2), (3.1, 8.9, 2.7), 28),
         'base': ((2.0, 6.7, 1.25), (3.2, 8.9, .75), 34), 'behind': ((4.3, 10.9, 2.4), (3.2, 8.95, 1.95), 34), 'top': ((4.9, 11.1, 6.9), (3.05, 8.9, 5.65), 38), 'lamp': ((1.1, 7.6, 4.9), (1.85, 8.9, 5.62), 38)}
BOX = (845, 30, 1085, 770)


def main():
    a = pc.args(); coll = pc.fresh(); build(coll)
    if '--glb' in a:
        import pole_export; pole_export.write(coll, pc.opt('--glb'), .07); return
    pc.kit.evening_light(); pc.ground((2.65, 5.0, 6.5, 11.5)); pc.proofs(coll, VIEWS, BOX, ('building_b', 'bicycle'), street=(2.65, 13.6, 5.5, 21.4), vsize=(480, 640), sky=(1.65, .48))


if __name__ == '__main__':
    main()
