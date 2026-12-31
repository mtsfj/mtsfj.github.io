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
FOOT, BANDS = .15, (81, 183, 215, 268, 313.5, 423.5)
# the lamp's head (tools/pole_lamp.py)
ZC, XH, AH, BH, YB, HN, HB = 8.885, 1.705, .27, .115, 5.63, .065, .105
XL, AL, BL, BULGE = 1.695, .215, .104, .042
COLLAR = (1.95, 2.02, .032, .05)


def mats():
    m = {}
    P = lambda k, *a, **kw: m.__setitem__(k, pbr('p_' + k, *a, **kw))
    P('concrete', (118, 114, 138), (84, 82, 106), scale=2.2, grain=85, grain_amt=.24, rough=.86, bump=.42, streak=.75, grime=.8,
      cracks=.22, spec=.2, tone=.04, stucco=.22)
    P('mortar', (112, 106, 112), (82, 78, 88), rough=.95, bump=.6, streak=0, grime=.7, wear=(150, 144, 146), cracks=.8)
    P('cap', (66, 74, 104), (48, 54, 82), wear=(120, 122, 148), rough=.45, metal=.2, streak=.3, bump=.05)
    P('band', (160, 160, 178), (122, 124, 146), wear=(206, 204, 212), rough=.32, metal=.8, streak=.35, bump=.03)
    P('galv', (128, 134, 156), (96, 102, 126), wear=(180, 182, 194), rough=.42, metal=.6, streak=.45, bump=.05)
    P('arm', (128, 134, 172), (98, 106, 146), wear=(156, 156, 176), rough=.42, metal=.35, streak=.4, bump=.04)
    P('hood', (122, 126, 164), (94, 98, 136), wear=(150, 150, 172), rough=.4, metal=.3, streak=.35, bump=.04)
    P('pvc', (104, 106, 124), (80, 84, 102), wear=(150, 150, 160), rough=.55, streak=.4, bump=.04)
    P('box', (150, 152, 158), (120, 124, 134), wear=(190, 188, 188), rough=.5, streak=.6, grime=.6, bump=.06)
    P('rubber', (24, 24, 30), rough=.7, streak=0, bump=.03)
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
    el[0].position, el[0].color = 0, (*lin((255, 246, 240)), 1); el[1].position, el[1].color = 1, (*lin((236, 104, 98)), 1)
    for q, c in ((.42, (255, 240, 232)), (.56, (255, 206, 184)), (.74, (248, 150, 130))):
        k = el.new(q); k.color = (*lin(c), 1)
    N.put(e.inputs[0], r.outputs[0]); e.inputs[1].default_value = 1.25; N.put(N.out.inputs[0], e.outputs[0])
    N.m['base'] = list(lin((255, 236, 226))); N.m['emit'] = 1.25; m['lens'] = N.m; m['rim'] = pc.glow('p_rim', (232, 108, 100), .85)
    return m


TURN = math.degrees(math.atan2(D, PX)) - 90                  # the eye sees it 20 degrees off the street's own axis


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


def shaft(g, M):
    """The concrete shaft: cast in a steel mould (its two seams), a hair of taper, its collar of mortar in the paving."""
    n = 60; seg = 72; rnd = g.rnd
    top = sz(61)
    g.grid(M['concrete'], lambda s, t: (PX + (R + .0006 * math.sin(s * 44 + t * 9)) * math.cos(2 * math.pi * s), D + (R + .0006 * math.sin(s * 44 + t * 9)) * math.sin(2 * math.pi * s),
                                        FOOT - .1 + (top - FOOT + .1) * t), seg, n, True, .5)
    for a in (150, 330):
        on(g, a, 0); g.box(M['concrete'], (-.004, FOOT, -.004), (.004, top, .0022), .0015, .45); g.pop()
    ring = []
    for i in range(48):
        a = 2 * math.pi * i / 48; r = R + .045 + .012 * math.sin(a * 3 + 1) + .006 * math.sin(a * 7)
        ring.append((PX + r * math.cos(a), D + r * math.sin(a)))
    g.prism(M['mortar'], ring, FOOT - .05, FOOT + .010, .007, smooth=True)
    g.lathe(M['mortar'], [[(R + .030, FOOT + .008), (R + .012, FOOT + .016), (R - .002, FOOT + .034)]], Matrix.Translation((PX, D, 0)), 48)
    for i in range(26):                                      # grit and tufts caught at the foot
        a = rnd.uniform(0, 360); r = R + rnd.uniform(.02, .12); s = rnd.uniform(.004, .010); p = around(a, r, FOOT + s * .4)
        g.rbox(M['mortar'], p, (s * 2, s * 1.6, s * 1.4), (rnd.random(), rnd.random(), rnd.random() * 3), s * .5)
    for a in (22, 48, 74, 108, 131, 196):
        for k in range(9):
            r = R + rnd.uniform(.03, .06); b = a + rnd.uniform(-6, 6); p = Vector(around(b, r, FOOT)); h = rnd.uniform(.05, .13); d = Vector((rnd.uniform(-.05, .05), rnd.uniform(-.05, .05), 0)); w = .003
            q = Vector((-math.sin(math.radians(b)), math.cos(math.radians(b)), 0)) * w
            g.add(M['grass'], [p - q, p + q, p + d * .4 + Vector((0, 0, h * .6)) + q * .8, p + d * .4 + Vector((0, 0, h * .6)) - q * .8, p + d + Vector((0, 0, h))], [(0, 1, 2, 3), (3, 2, 4)], [0, 0, .3, .3, 1])


def cap(g, M):
    """The domed steel cap: a skirt with its rolled lip, three set screws, a low dome."""
    z0, zs, zt = sz(61.2), sz(54.6), sz(50); r = R - .004
    dome = [(r * math.cos(a), zs + (zt - zs) * math.sin(a)) for a in (math.pi / 2 * i / 10 for i in range(11))]
    g.lathe(M['cap'], [['e', (r + .006, z0), (r + .008, z0 + .004), (r + .008, z0 + .010), (r + .002, z0 + .015)], [(r + .002, z0 + .015), (r, zs - .006)],
                       ['e', (r, zs - .006), (r - .004, zs + .002)], [(max(a - .004, 0), b + .002) for a, b in dome]], Matrix.Translation((PX, D, 0)), 64)
    g.lathe(M['rubber'], [[(R + .001, z0 - .010), (R + .003, z0 - .006), (R + .001, z0 + .002)]], Matrix.Translation((PX, D, 0)), 64)
    for a in (15, 135, 195, 255):
        nut(g, M['band'], around(a, r + .001, z0 + .035), around(a, r + .018, z0 + .035), .008)


def strap(g, M, z, w=.028, buckle=100, lug=None):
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
    q, r_ = Vector(P(968, 164.5)), Vector(P(965, 163.9)); g.cyl(M['arm'], q, r_, ra + .003, seg=24, bev=.002)      # the joint's sleeve
    for row in (183, 215):
        z = sz(row + .3); x = sx(1010.5); h = .034
        # two half clamps round the tube, bolted; a flat bar on each side to the band's lug
        g.cyl(M['galv'], (x, D, z - h / 2), (x, D, z + h / 2), ra + .007, seg=24, bev=.002)
        for s in (-1, 1):
            g.box(M['galv'], (x - ra - .012, D + s * (ra + .004) - .004, z - h / 2), (PX - R + .010, D + s * (ra + .004) + .004, z + h / 2), .002)
        for xx in (x - ra - .003, x + ra + .016, PX - R - .012):
            nut(g, M['band'], (xx, D - ra - .008, z), (xx, D - ra - .028, z), .0085); nut(g, M['band'], (xx, D + ra + .008, z), (xx, D + ra + .028, z), .0085)
            g.cyl(M['band'], (xx, D - ra, z), (xx, D + ra, z), .005, seg=10)
        on(g, 180 - TURN, z); g.box(M['galv'], (-.052, -.030, .002), (.052, .030, .012), .004); g.pop()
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
    # the rolled rim, the gasket, the underside's flange with its screws
    rim = lambda o, z: [(plan(i / n, 1 + o / BH, XH, AH, BH) + (z,)) for i in range(n)]
    g.tube(M['hood'], rim(-.002, YB + .006), .0065, 10, True, .6)
    fl = lambda s, t: (*[plan(s, 1 - .01, XH, AH, BH), plan(s, 1.0, XL, AL, BL)][0 if t < .5 else 1], YB + (.001 if t < .5 else .003))
    g.grid(M['rim'], fl, n, 1, False, .4)
    g.tube(M['rubber'], [(plan(i / n, 1.0, XL, AL, BL) + (YB + .001,)) for i in range(n)], .0035, 8, True)
    # the lens: its colour goes by its own distance from the middle
    vs, fs, ed = [], [], []; k = 16
    for j in range(k + 1):
        p = max(j / k, 1e-3)
        for i in range(n):
            x, y = plan(i / n, p, XL, AL, BL); vs.append((x, y, YB - BULGE * math.sqrt(max(0, 1 - p * p)))); ed.append(p ** 1.6)
    for j in range(k):
        for i in range(n):
            a, b = j * n + i, j * n + (i + 1) % n; fs.append((a, a + n, b + n, b))
    g.add(M['lens'], vs, fs, ed, True)
    for x in (XH - .19, XH - .06, XH + .07, XH + .19):          # ribs pressed over the hood
        c = crown(x); pts = []
        for i in range(13):
            y = -1 + 2 * i / 12; p = abs(y) * .97; pts.append((x, ZC + y * BH * .97, YB + .010 + (c - .010) * max(0, 1 - p ** 6) ** (1 / 6) + .0006))
        g.tube(M['hood'], pts, .0028, 6, False, .75)
    g.box(M['band'], (XH - AH - .004, ZC - .018, YB + .002), (XH - AH + .012, ZC + .018, YB + .030), .003)     # the latch at the nose
    g.cyl(M['band'], (XH - AH - .003, ZC - .022, YB + .006), (XH - AH - .003, ZC + .022, YB + .006), .004, seg=10)
    for s in (-1, 1):
        g.cyl(M['band'], (XH + AH - .07, ZC + s * (BH + .001), YB + .008), (XH + AH - .045, ZC + s * (BH + .001), YB + .008), .006, seg=12)
        for x in (XH - .12, XH + .03):
            nut(g, M['band'], (x, ZC + s * (BH - .003), YB + .022), (x, ZC + s * (BH + .009), YB + .022), .005)
    # the collar the arm goes into, its two set screws
    x0, x1, r, h = COLLAR
    g.cyl(M['hood'], (x0 - .03, ZC, YB + h), (x1, ZC, YB + h - .003), r + .004, r, 28, .004); g.cyl(M['hood'], (x1 - .012, ZC, YB + h - .003), (x1 + .004, ZC, YB + h - .003), r + .004, seg=28, bev=.003)
    for x in (x0 + .012, x0 + .042):
        nut(g, M['band'], (x, ZC - r + .001, YB + h), (x, ZC - r - .014, YB + h), .006)


def lines(g, M):
    """What runs up the shaft: the two thin wire covers on the eye's side, the riser on the right, the lamp's riser behind."""
    for c, w, r0, m in ((1038.4, .0075, 83, 'galv'), (1052, .0055, 83, 'pvc')):
        off = sx(c) - PX; a = 360 - math.degrees(math.acos(off * math.cos(math.radians(TURN)) / R)); on(g, a, 0)
        z = FOOT + .02
        while z < sz(r0) - .05:                                # lengths of cover, butted
            e = min(z + 1.6, sz(r0)); g.box(M[m], (-w, z + .001, -.004), (w, e - .001, .0065), .003, jit=.0003); z = e
        for zz in [FOOT + .25 + .55 * i for i in range(11)]:
            if zz < sz(90):
                g.box(M[m], (-w - .008, zz - .006, -.003), (w + .008, zz + .006, .0078), .002)
                for s in (-1, 1):
                    g.cyl(M['band'], (s * (w + .005), zz, .0068), (s * (w + .005), zz, .0092), .0025, seg=8, bev=.0008)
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
    # behind: the switch box's riser up to the arm
    p = [around(118, R + .016, 1.72), around(118, R + .016, sz(238))]; g.tube(M['pvc'], p, .013, 14)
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
            p, q = Vector(around(a, R - .01, z)), Vector(around(a, R + .135, z)); d = (q - p).normalized()
            g.cyl(M['galv'], p, q, .009, seg=14); g.cyl(M['galv'], q - d * .006, q + d * .006, .017, seg=14, bev=.003)
            g.cyl(M['galv'], p + d * .009, p + d * .019, .017, seg=6, bev=.002); g.tube(M['galv'], [q - d * .004, q - d * .004 + Vector((0, 0, .028))], .006, 8)
            g.lathe(M['rust'], [[(.012, 0), (.024, .0004)]], Matrix.Translation(p + d * .0105) @ d.to_track_quat('Z', 'Y').to_matrix().to_4x4(), 14)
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
    # plates: the pole's number, the school road sign, an old notice under tape
    on(g, 128, 2.28, R + .006)
    g.box(M['blue'], (-.05, -.15, 0), (.05, .15, .003), .001)
    for i, t in enumerate(('東', '町', '12')):
        g.at(0, .10 - i * .088, .003); g.text(M['white'], t, .066, .0006); g.pop()
    g.pop()
    on(g, 60, 2.46, R + .012)
    g.prism(M['yellow'], [(-.10, -.18), (.10, -.18), (.112, -.168), (.112, .168), (.10, .18), (-.10, .18), (-.112, .168), (-.112, -.168)], 0, .003, .001)
    g.box(M['ink'], (-.098, -.166, .003), (.098, -.160, .0036), .0001); g.box(M['ink'], (-.098, .160, .003), (.098, .166, .0036), .0001)
    for i, t in enumerate('通学路'):
        g.at(0, .10 - i * .10, .003); g.text(M['ink'], t, .092, .0008); g.pop()
    g.pop()
    for v in (2.33, 2.59):
        on(g, 60, v, R + .014); nut(g, M['band'], (0, 0, 0), (0, 0, .012), .006); g.pop()
    on(g, 40, 1.52, R + .001)
    g.grid(M['paper'], lambda s, t: ((s - .5) * .17, (t - .5) * .23, -.5 * ((s - .5) * .17) ** 2 / R + .0015 + .012 * max(0, s + t - 1.6) ** 2), 12, 8)
    for i, w in enumerate((.10, .12, .07, .12, .09)):
        g.box(M['ink'], (-.06, .07 - i * .030, .0004), (-.06 + w, .078 - i * .030, .0024), 0)
    g.pop()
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
    shaft(g, M); cap(g, M); lines(g, M)
    for r, b in zip(BANDS, (100, 60, 60, 140, 75, 110)):
        strap(g, M, sz(r + .3), buckle=b)
    arm(g, M); head(g, M); back(g, M)
    light(collection, 'p_lamp', 'SPOT', (XL, ZC, YB - .06), 420, (255, 196, 160), .10, to=(XL, ZC, 0), spot=150)
    light(collection, 'p_lamp_side', 'POINT', (XL, ZC, YB - .09), 9, (255, 170, 140), .10)
    return g.lay(collection)


VIEWS = {'close': ((.55, 6.9, 5.0), (2.42, 8.95, 5.62), 34), 'left': ((-1.6, 4.4, 4.3), (2.75, 8.9, 3.35), 30), 'right': ((7.9, 5.2, 4.6), (2.9, 8.9, 3.4), 30),
         'back': ((5.2, 13.9, 4.3), (2.85, 8.9, 3.4), 30), 'base': ((2.1, 6.9, 1.15), (3.2, 8.9, .75), 32), 'behind': ((4.2, 10.7, 2.3), (3.2, 8.95, 1.75), 34),
         'top': ((4.6, 10.6, 7.2), (3.0, 8.9, 5.75), 34)}
BOX = (845, 30, 1085, 770)


def main():
    a = pc.args(); coll = pc.fresh(); build(coll)
    out = pc.opt('--render', '.'); os.makedirs(out, exist_ok=True); pc.dusk(); pc.plinth((.7, 4.6, 7.1, 10.7), 2.44)
    pc.setup(int(pc.opt('--samples', 24)), tuple(int(v) for v in pc.opt('--size', '720x900').split('x')))
    c = bpy.context.scene.collection
    light(c, 'key', 'AREA', (-7, 11, 8), 2100, (186, 172, 240), 3.5, to=(3, 9, 4)); light(c, 'rim', 'AREA', (8.4, 9.0, 6.2), 420, (255, 116, 84), 1.4, to=(3.2, 9, 5))
    light(c, 'behind', 'AREA', (7, 14, 8), 1100, (176, 182, 240), 4, to=(3, 9, 3.5))
    print('verts', sum(len(o.data.vertices) for o in coll.objects if o.type == 'MESH'))
    for v in (pc.opt('--only') or 'front,close,left,right,back,base,behind,top').split(','):
        pc.shoot(pc.painting_camera() if v == 'front' else pc.camera(*VIEWS[v]), os.path.join(out, v + '.png'), BOX if v == 'front' else None, 2)


if __name__ == '__main__':
    main()
