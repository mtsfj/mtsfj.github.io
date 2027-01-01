"""The dark building behind the street pole: a narrow three-storey house over a small coffee shop.

    blender -b --factory-startup -P tools/world/building_b.py -- --render DIR [--only front,close,...] [--samples N]
    blender -b --factory-startup -P tools/world/building_b.py -- --glb FILE

Its front stands on X = 4.62 m, from 12.89 m (behind the pole) to 18.39 m (the corner on the alley, poster column 941).
Read off the painting: the shop window (columns 957..998, rows 548..641), the two upper windows (963..1003), their
flower balconies 0.16 m out (953..1005), the shelves over them 0.18 m out, three string courses, the parapet at 8.85 m,
the stair house behind it (from column 994, its roof sloping back), the drain pipe at the corner (944), the entrance's
lit side wall (1005..1021). The rest (alley side, back with its steel stair, roof, rooms) is made up to go with it.
"""
import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pole_common as pc  # noqa: E402
from pole_common import Geo, arc, bend, cloth, glass, glow, light, pbr  # noqa: E402

X0, X1, Y0, Y1 = 4.62, 10.60, 12.89, 18.39
T = .20
G0, TOP, DECK = .15, 8.85, 8.30
FL = [.20, 3.20, 5.42]                      # the floors
CE = [3.00, 5.25, 8.05]                     # the ceilings
PX = 8.0                                    # the wall between the front and the back rooms


def U(y):
    """A depth on the front, as its frame's u (from the corner toward the eye)."""
    return Y1 - y


def mats():
    m = {}
    P = lambda k, *a, **kw: m.__setitem__(k, pbr('b_' + k, *a, **kw))
    P('plaster', (74, 82, 106), (57, 64, 86), wear=(100, 108, 136), wear_amt=.6, streak=.22, bump=.26, stucco=1.1, mottle=1.0, cracks=.35, crisp=(.28, .42), broad=.45, damp=.8, rough=.88, spec=.12, grain=90, grain_amt=.22, tone=.05, rise=(1.0, .88, 8.8, 1.75))
    P('plaster2', (74, 81, 104), (59, 65, 86), wear=(104, 110, 136), wear_amt=.5, streak=.22, bump=.26, stucco=1.1, mottle=1.0, cracks=.3, crisp=(.28, .42), broad=.6, rough=.88, spec=.12, grain=90, grain_amt=.22, tone=.05, rise=(1.0, .88, 8.8, 1.75))
    P('trim', (102, 102, 114), (84, 85, 99), wear=(168, 142, 160), wear_amt=.85, streak=.45, bump=.2, stucco=.6, rough=.82, spec=.12, grain=90, tone=.08, rise=(1.0, .88, 8.8, 1.75))
    P('concrete', (112, 112, 122), (84, 86, 98), wear=(156, 154, 156), grime=.6, streak=.4, bump=.3, rough=.85, cracks=.5)
    P('party', (94, 92, 104), (74, 73, 86), wear=(146, 144, 150), streak=.4, bump=.4, stucco=1.8, broad=.6, crisp=(.5, .36), rough=.92, cracks=.4, grain=90, grain_amt=.24, tone=.05, grime=1.0, damp=1.5)
    P('party2', (128, 118, 116), (98, 92, 96), wear=(140, 136, 140), streak=.5, bump=.5, stucco=1.2, rough=.92, cracks=.5, grain=90, grain_amt=.3)
    P('block', (146, 140, 140), (116, 112, 116), wear=(150, 146, 148), streak=.4, bump=.6, stucco=1.5, rough=.95, grain=120, grain_amt=.3, tone=.3)
    P('siding', (80, 86, 112), (60, 66, 90), wear=(136, 138, 158), wear_amt=1.0, tone=.28, streak=.55, rough=.6, wood='x', crisp=(.45, .8))
    P('corr', (84, 92, 116), (66, 74, 96), wear=(150, 100, 74), wear_amt=1.0, tone=.45, streak=.6, rough=.42, metal=.35, bump=.04, mottle=.35, crisp=(.5, .8))
    P('iron', (48, 52, 66), (36, 40, 52), wear=(96, 84, 86), wear_amt=.4, rough=.7, spec=.05, grain_amt=.1, bump=.05)
    P('frame', (38, 47, 54), (28, 35, 41), wear=(104, 104, 116), wear_amt=.5, rough=.7, spec=.05, grain_amt=.08, bump=.03)
    P('alu', (150, 152, 164), (118, 120, 134), wear=(196, 196, 204), rough=.36, metal=.75, grain_amt=.07, bump=.03)
    P('galv', (136, 142, 156), (100, 106, 122), wear=(180, 182, 190), rough=.42, metal=.65, streak=.45)
    P('pipe', (134, 140, 142), (108, 114, 118), wear=(156, 156, 166), rough=.5, metal=.1, streak=.5)
    P('white', (206, 204, 198), (178, 178, 178), wear=(226, 224, 218), rough=.5, streak=.35, grime=.6, bump=.05)
    P('rust', (128, 78, 58), (84, 52, 44), rough=.8, metal=.2, bump=.3)
    P('beige', (164, 160, 152), (142, 140, 136), wear=(196, 186, 172), rough=.6, streak=.25, bump=.08)
    P('plate', (84, 84, 82), (76, 76, 76), rough=.5, streak=.1, bump=.02); P('beigedoor', (76, 78, 78), (68, 70, 72), wear=(190, 186, 180), rough=.42, streak=.2, bump=.03, metal=.15)
    P('lip', (98, 102, 132), (62, 66, 90), wear=(140, 138, 164), rough=.5, streak=.5, bump=.05, spec=.3, mottle=1.0, scale=5)
    P('rubber', (22, 22, 26), rough=.8, bump=.05, streak=0)
    P('roofing', (116, 122, 140), (92, 98, 118), rough=.85, bump=.3, streak=0, grime=.6, cracks=.5)
    P('puddle', (82, 87, 104), (72, 77, 95), rough=.10, rough_var=.06, spec=.7, streak=0, grime=0, bump=.01, grain_amt=.05, ao=False)
    P('tin', (94, 108, 146), (76, 88, 124), wear=(144, 104, 88), rough=.6, metal=.1, spec=.1, streak=.4)
    for k, c, a in (('oak', (150, 104, 66), (122, 80, 50)), ('dark', (92, 58, 42), (66, 40, 30)),
                    ('pale', (194, 158, 114), (168, 132, 92))):
        for ax in 'xyz':
            P(k + ax, c, a, wood=ax, rough=.5, streak=0, grime=.2, wear=(200, 164, 122), wear_amt=.35, bump=.1, ao=False)
    P('wallrose', (170, 142, 142), (152, 126, 128), rough=.85, streak=0, grime=.15, bump=.08, ao=False)
    P('wallcream', (196, 126, 62), (172, 104, 48), rough=.85, streak=0, grime=.15, bump=.08, ao=False)
    P('wallblue', (118, 122, 158), (102, 106, 142), rough=.85, streak=0, grime=.15, bump=.08, ao=False)
    P('ceiling', (222, 212, 196), rough=.9, streak=0, grime=.1, bump=.05, ao=False)
    P('tatami', (170, 160, 104), (150, 138, 88), rough=.9, streak=0, grime=.1, wood='x', ao=False)
    P('ceramic', (222, 218, 208), (200, 196, 190), rough=.2, streak=0, grime=.15, bump=.02, ao=False)
    P('navycup', (48, 66, 118), rough=.25, streak=0, bump=.02, ao=False)
    P('print', (104, 84, 96), (88, 70, 84), rough=.8, streak=0, bump=.02, ao=False); P('print2', (158, 132, 138), (140, 116, 124), rough=.8, streak=0, bump=.02, ao=False)
    P('shade', (136, 112, 114), (114, 92, 96), rough=.6, streak=0, bump=.02); P('machine', (92, 88, 90), (74, 70, 74), wear=(140, 132, 130), rough=.5, streak=0, bump=.03)
    P('caseside', (128, 92, 92), (106, 76, 78), wood='z', rough=.6, streak=0, grime=.2, bump=.06, ao=False); P('casein', (88, 72, 74), (74, 60, 63), wood='x', rough=.7, streak=0, grime=.2, bump=.05, ao=False)
    P('bar', (92, 70, 72), (70, 54, 58), wood='z', rough=.55, streak=0, grime=.25, bump=.08, ao=False); P('bartop', (150, 112, 104), (122, 90, 86), wood='x', rough=.4, streak=0, grime=.2, bump=.05, ao=False)
    P('sheetold', (134, 122, 122), (118, 82, 70), scale=3.5, wear=(150, 92, 66), tone=.25, streak=.9, rough=.6, metal=.3, bump=.15); P('block2', (142, 132, 130), (112, 104, 108), wear=(170, 160, 156), streak=.3, bump=.7, stucco=1.5, rough=.95, grain=120, grain_amt=.3, tone=.3)
    P('doorred', (140, 66, 58), (116, 54, 50), wear=(178, 150, 138), wear_amt=.9, crisp=(.7, .9), rough=.6, streak=.5, grime=.8, bump=.08)
    P('doorgreen', (66, 96, 82), (54, 80, 70), wear=(150, 150, 138), wear_amt=.9, crisp=(.7, .9), rough=.6, streak=.5, grime=.8, bump=.08)
    P('ceilwarm', (222, 176, 120), (204, 156, 100), rough=.9, streak=0, grime=.1, bump=.05, ao=False); P('bare', (112, 110, 120), (90, 88, 102), rough=.95, bump=.5, streak=.2, stucco=1.2)
    P('repair', (88, 94, 115), (74, 80, 100), rough=.85, bump=.5, stucco=2.2, spec=.1, streak=.3, grain=90, grain_amt=.24, rise=(1.0, .88, 8.8, 1.75)); P('repair2', (92, 97, 115), (78, 83, 101), rough=.9, bump=.5, stucco=2.2, spec=.1, streak=.3, grain=90, grain_amt=.24, rise=(1.0, .88, 8.8, 1.75))
    P('lining', (150, 104, 66), (122, 80, 50), wood='z', rough=.5, streak=0, grime=.2, bump=.1, ao=False, emit=.07, emit_col=(196, 120, 70))
    P('canister', (70, 78, 76), (56, 64, 63), wear=(150, 156, 150), rough=.5, streak=0, bump=.03, ao=False); P('casebox', (150, 130, 126), (128, 110, 108), rough=.6, streak=0, bump=.02, ao=False)
    P('red', (176, 52, 48), (142, 38, 40), rough=.45, streak=.1, wear=(210, 120, 104), bump=.04)
    P('green', (58, 104, 78), (44, 82, 64), rough=.5, streak=.1, wear=(130, 160, 140), bump=.04)
    P('yellow', (214, 164, 62), (186, 134, 48), rough=.5, streak=.2, wear=(236, 206, 140), bump=.04)
    P('blueplas', (58, 96, 156), (44, 76, 132), rough=.45, streak=.1, wear=(130, 160, 196), bump=.04)
    P('terracotta', (168, 92, 64), (134, 70, 50), rough=.85, wear=(206, 150, 122), bump=.15)
    P('soil', (58, 44, 38), rough=.95, bump=.4, streak=0)
    P('leaf', (70, 122, 66), (44, 90, 58), rough=.55, tone=.5, streak=0, grime=.1, bump=.05, ao=False)
    P('leaf2', (112, 146, 76), (78, 116, 62), rough=.55, tone=.5, streak=0, grime=.1, bump=.05, ao=False)
    P('flower', (226, 116, 132), (200, 84, 112), rough=.6, tone=.4, streak=0, grime=0, bump=0, ao=False)
    P('paper', (226, 214, 190), (212, 198, 172), rough=.85, streak=0, grime=.1, bump=.03, ao=False)
    P('ink', (40, 34, 44), rough=.7, streak=0, bump=0, ao=False)
    P('chrome', (206, 206, 214), rough=.16, metal=1, streak=0, grime=.1, grain_amt=.03, bump=0, ao=False)
    P('brass', (196, 148, 80), (164, 118, 60), rough=.3, metal=.9, streak=0, grime=.2, bump=.02, ao=False)
    for i, c in enumerate([(156, 62, 58), (62, 92, 128), (206, 166, 92), (86, 122, 92), (120, 82, 118), (214, 200, 176)]):
        P(f'book{i}', c, rough=.7, streak=0, grime=.1, tone=.4, bump=.03, ao=False)
    m['bed'] = cloth('b_bed', (96, 108, 160), (78, 88, 140), .1)
    m['sheet'] = cloth('b_sheet', (222, 218, 214), (204, 200, 204), .35)
    m['curtain'] = cloth('b_curtain', (252, 206, 134), (238, 180, 104), .5)
    m['curtain3'] = cloth('b_curtain3', (176, 120, 104), (150, 98, 88), .45); m['curtain4'] = cloth('b_curtain4', (150, 170, 150), (126, 148, 130), .45)
    m['paperlamp'] = glow('b_paperlamp', (255, 232, 196), 1.0, (246, 204, 152)); m['pinkbulb'] = glow('b_pinkbulb', (255, 226, 214), 1.0, (240, 180, 160)); m['curtain2'] = cloth('b_curtain2', (196, 182, 200), (172, 158, 180), .4)
    m['towel'] = cloth('b_towel', (222, 132, 126), (206, 108, 108), .35)
    m['towel2'] = cloth('b_towel2', (126, 158, 200), (104, 138, 184), .35)
    m['sofa'] = cloth('b_sofa', (134, 74, 66), (112, 60, 56), .05)
    m['noren'] = cloth('b_noren', (52, 70, 128), (42, 58, 112), .3)
    m['awning'] = cloth('b_awning', (142, 70, 68), (112, 54, 56), .3); m['awn2'] = cloth('b_awn2', (182, 172, 162), (146, 136, 132), .3)
    m['pane'] = glass('b_pane', reflect=1.0)

    m['pane_cold'] = glass('b_pane_cold', tint=(186, 194, 222), reflect=.6, dust=.02, sky=(110, 128, 184))

    m['pane_shop'] = glass('b_pane_shop', reflect=.6, dust=.02)

    m['pane_lit'] = glass('b_pane_lit', reflect=.6, dust=.015)
    m['stain'] = pc.stain('b_stain', k=.55); m['ruststain'] = pc.stain('b_ruststain', (92, 54, 42), .6); m['pale'] = pc.stain('b_palestain', (150, 150, 164), .35)
    m['haze'] = glass('b_haze', dust=.015, reflect=.5)
    m['frost'] = glass('b_frost', frost=.20, reflect=.7)      # (obscured, but the room behind is seen through it)
    m['lit'] = glow('b_lit', (236, 178, 104), 1.0, (206, 134, 70))
    m['warm'] = glow('b_warm', (255, 222, 164), 2.0, (255, 178, 104))
    m['lampwhite'] = glow('b_lampwhite', (255, 218, 166), 1.0, (246, 168, 100))
    m['greenlight'] = glow('b_greenlight', (90, 236, 160), 1)
    m['screen'] = glow('b_screen', (120, 180, 220), .8)
    return m


# ------------------------------------------------------------------------------------------------------ parts of a house
def wall(g, m, u0, u1, v0, v1, holes=(), t=T, inner=None, cuts=()):
    """A wall with openings, in a wall's frame (its face at w 0); its inner face in another material."""
    us = sorted({u0, u1, *[c for h in holes for c in (h[0], h[2])]}); vs = sorted({v0, v1, *cuts, *[c for h in holes for c in (h[1], h[3])]})
    us = [u for u in us if u0 <= u <= u1]; vs = [v for v in vs if v0 <= v <= v1]
    hole = lambda u, v: any(h[0] < u < h[2] and h[1] < v < h[3] for h in holes)
    pv = .5
    for i in range(len(us) - 1):
        for j in range(len(vs) - 1):
            a, b, c, d = us[i], us[i + 1], vs[j], vs[j + 1]
            if hole((a + b) / 2, (c + d) / 2):
                continue
            g.add(m, [(a, c, 0), (b, c, 0), (b, d, 0), (a, d, 0)], [(0, 1, 2, 3)], pv=pv)
            g.add((inner((c + d) / 2) if callable(inner) else inner) or m, [(a, c, -t), (b, c, -t), (b, d, -t), (a, d, -t)], [(3, 2, 1, 0)], pv=pv)
    for (a, c, b, d), out in [((u0, v0, u1, v1), True)] + [(h, False) for h in holes]:
        q = [(a, c), (b, c), (b, d), (a, d)]
        for k in range(4):
            p, r = q[k], q[(k + 1) % 4]
            f = [(*p, 0), (*r, 0), (*r, -t), (*p, -t)]
            if not out or k == 2:                     # (the ends meet the next walls: only the top is closed)
                g.add(m, f, [(3, 2, 1, 0) if out else (0, 1, 2, 3)], pv=pv)


def window(g, M, u0, v0, u1, v1, frame='frame', pane='pane', set_=.10, panes=2, bars=0, rail=None, sill=True, lining=None, w=.045, k=1.0, fr=.035):
    """A sliding window in its opening: lining, outer frame, sashes on two tracks, beads, a lock, a sill with its drip."""
    f = M[frame]
    if lining:
        for a, b in (((u0, v0, -set_), (u0 + .025, v1, .012)), ((u1 - .025, v0, -set_), (u1, v1, .012)),
                     ((u0, v1 - .025, -set_), (u1, v1, .012))):
            g.box(M[lining], a, b, .004)
        u0 += .025; u1 -= .025; v1 -= .025
    z = -set_
    g.box(f, (u0, v0, z - .08 * k), (u0 + fr, v1, z + .012), .004); g.box(f, (u1 - fr, v0, z - .08 * k), (u1, v1, z + .012), .004)
    g.box(f, (u0, v1 - fr - .005, z - .08 * k), (u1, v1, z + .014), .004); g.box(f, (u0, v0, z - .08 * k), (u1, v0 + fr + .010, z + .02), .004)
    a0, a1, b0, b1 = u0 + fr, u1 - fr, v0 + fr + .010, v1 - fr - .005
    pw = (a1 - a0 + w * (panes - 1)) / panes
    for i in range(panes):
        s0 = a0 + i * (pw - w); s1 = s0 + pw; d = z - (.03 if i % 2 else .062) * k
        for p, q in (((s0, b0), (s0 + w, b1)), ((s1 - w, b0), (s1, b1)), ((s0 + w, b0), (s1 - w, b0 + w * 1.1)), ((s0 + w, b1 - w), (s1 - w, b1))):
            g.box(f, (*p, d), (*q, d + .026), .003)
        g.box(M['rubber'], (s0 + w - .004, b0 + w * 1.1 - .004, d + .008), (s1 - w + .004, b0 + w * 1.1 + .004, d + .02), .001)
        g.box(M[pane], (s0 + w - .003, b0 + w - .003, d + .010), (s1 - w + .003, b1 - w + .003, d + .015), 0)
        for k in range(bars):
            c = s0 + w + (s1 - s0 - 2 * w) * (k + 1) / (bars + 1)
            g.box(f, (c - .008, b0 + w, d + .004), (c + .008, b1 - w, d + .022), .002)
        if rail:
            c = b0 + (b1 - b0) * rail
            g.box(f, (s0 + w, c - .015, d), (s1 - w, c + .015, d + .026), .003)
        g.box(M['alu'], ((s0 if i % 2 else s1 - w) + .014, (b0 + b1) / 2 - .06, d + .025), ((s0 if i % 2 else s1 - w) + .03, (b0 + b1) / 2 + .06, d + .033), .002)
    if sill:
        g.box(M['alu'], (u0 - .03, v0 - .028, z), (u1 + .03, v0, .035), .004)
        g.box(M['alu'], (u0 - .03, v0 - .05, .027), (u1 + .03, v0 - .02, .035), .002)


def siding(g, m, u0, u1, v0, v1, holes, pitch=.165, t=.024):
    """Lapped boards, each its own piece, cut round the openings, butted here and there."""
    v = v0; r = g.rnd
    while v < v1 - .02:
        h = min(pitch, v1 - v); cuts = [(u0, u1)]
        for a, c, b, d in holes:
            if c < v + h and d > v:
                cuts = [q for s, e in cuts for q in ((s, min(e, a)), (max(s, b), e)) if q[1] - q[0] > .01]
        for s, e in cuts:
            x = s
            while x < e - .01:
                L = r.uniform(1.5, 2.8); n = e if e - x - L < .5 else x + L
                g.at((x + n) / 2, v + h / 2 + r.uniform(-.0015, .0015), t * .9 + r.uniform(0, .002), rx=-.20, rz=r.uniform(-.001, .001))
                g.box(m, (-(n - x) / 2 + .0015, -h / 2 - .012, -t / 2), ((n - x) / 2 - .0015, h / 2, t / 2), .003); g.pop()
                x = n
        v += h


def corrugated(g, m, u0, u1, v0, v1, holes, wave=.076, amp=.010, sheet=.76):
    """Wavy steel sheets, lapped, with their screws."""
    cuts = sorted({u0, u1, *[c for h in holes for c in (h[0], h[2]) if u0 < c < u1]})
    for a, b in zip(cuts, cuts[1:]):
        spans = [(v0, v1)]
        for h in holes:
            if h[0] < (a + b) / 2 < h[2]:
                spans = [q for s, e in spans for q in ((s, min(e, h[1])), (max(s, h[3]), e)) if q[1] - q[0] > .02]
        n = max(1, round((b - a) / sheet)); R = g.rnd
        for s, e in spans:
            cs = [s, e] if e - s < 1.9 else [s, s + (e - s) * .48, e]
            for c in range(len(cs) - 1):
                lo, hi = cs[c], cs[c + 1] + (.07 if c < len(cs) - 2 else 0)
                for i in range(n):
                    p, q = a + (b - a) * i / n, a + (b - a) * (i + 1) / n + (.03 if i < n - 1 else 0)
                    off = .016 + (i % 2) * .005 + (len(cs) - 2 - c) * 0 + c * .006; pv = R.random(); t_ = R.uniform(-.004, .004); d_ = (R.uniform(.2, .8), R.uniform(.2, .8), R.uniform(0, .006))
                    f = lambda k, t: (p + (q - p) * k + t_ * t, lo + (hi - lo) * t + (.004 if c else 0), off + amp * math.sin((p + (q - p) * k) * 2 * math.pi / wave) + .003 * k - d_[2] * math.exp(-((k - d_[0]) ** 2 + (t - d_[1]) ** 2) * 30))
                    g.grid(m, f, max(8, int((q - p) / wave * 8)), 5, True, pv)
                    g.tube(m, [f(x / 24, 0) for x in range(25)], .0016, 5, pv=pv)
                    for vv in [lo + .08, hi - .05] + ([(lo + hi) / 2] if hi - lo > 1 else []):
                        for uu in (p + .11, (p + q) / 2, q - .13):
                            uu = (round(uu / wave - .25) + .25) * wave
                            g.cyl(g_m['galv'], (uu, vv, off + amp - .002), (uu, vv, off + amp + .006), .008, seg=6, bev=.002); g.cyl(g_m['rubber'], (uu, vv, off + amp - .002), (uu, vv, off + amp + .001), .012, seg=10, bev=0)
                            if R.random() < .45:
                                g.run(g_m['ruststain'], uu - .018, uu + .018, vv, R.uniform(.12, .34), off + amp + .002)


g_m = {}


def clamp(g, m, u, v, w, r):
    """A pipe's bracket: a band round it, its two ears, their screws, its stem to the wall."""
    g.cyl(m, (u, v - .012, w), (u, v + .012, w), r + .004, seg=18, bev=.002)
    g.box(m, (u - r - .022, v - .012, w - .004), (u + r + .022, v + .012, w + .004), .002)
    g.box(m, (u - .008, v - .01, 0), (u + .008, v + .01, w - r + .003), .001)
    for s in (-1, 1):
        g.cyl(m, (u + s * (r + .013), v, w - .008), (u + s * (r + .013), v, w + .010), .005, seg=6, bev=.001)


def balcony(g, M, u0, u1, zs, zt, p=.16):
    """The flower rail under a window: a slab with its drip, a base rail, bars, a capped top rail, brackets."""
    g.box(M['trim'], (u0, zs - .06, 0), (u1, zs + .05, p + .01), .008)
    g.box(M['iron'], (u0 - .006, zs + .05, 0), (u1 + .006, zs + .062, p + .016), .003)
    g.box(M['trim'], (u0 + .04, zs - .085, 0), (u1 - .04, zs - .06, p - .05), .006)
    n = round((u1 - u0) / .16); b0, b1 = zs + .062, zt
    for z, h, d in ((b0 + .045, .012, .02),):
        g.box(M['iron'], (u0, z - h, p - d / 2 - .012), (u1, z + h, p + d / 2 - .012), .002)
    for i in range(n + 1):
        u = u0 + .012 + (u1 - u0 - .024) * i / n; k = .014 if i % n == 0 else .0098
        g.box(M['iron'], (u - k, b0, p - .012 - k), (u + k, b1, p - .012 + k), .002)
    for u in (u0 + .012, u1 - .012):
        g.box(M['iron'], (u - .008, b0 + .033, 0), (u + .008, b0 + .057, p), .002)
        g.box(M['iron'], (u - .008, b1 - .108, 0), (u + .008, b1 - .092, p), .002)
        for k in (.33, .66):
            g.box(M['iron'], (u - .006, b0, p * k - .006), (u + .006, b1, p * k + .006), .002)
        g.cyl(M['iron'], (u, b1 - .10, 0), (u, b1 - .10, .008), .028, seg=12)
    g.box(M['iron'], (u0 - .012, b1 - .01, p - .034), (u1 + .012, b1 + .02, p + .012), .006)
    g.box(M['lip'], (u0 - .008, b1 + .0195, p - .030), (u1 + .008, b1 + .0225, p + .010), .0012); g.box(M['lip'], (u0 - .008, b1 + .006, p + .0115), (u1 + .008, b1 + .017, p + .0132), .0006); g.box(M['lip'], (u0 + .004, zs + .030, p + .0095), (u1 - .004, zs + .045, p + .0112), .0006)      # (rubbed bright by hands, by rain)
    for u in (u0 - .012, u1 - .016):
        g.box(M['iron'], (u, b1 - .01, 0), (u + .028, b1 + .02, p), .006)


def shelf_over(g, M, u0, u1, z0, z1, p=.18):
    """The thin concrete shelf over a window, tin on its top, a drip groove under its lip."""
    g.box(M['trim'], (u0, z0 + .02, 0), (u1, z1 - .015, p), .008)
    g.box(M['trim'], (u0, z0, p - .035), (u1, z0 + .03, p), .006)
    g.box(M['tin'], (u0 - .012, z1 - .022, 0), (u1 + .012, z1, p + .014), .004)
    g.box(M['tin'], (u0 - .012, z1 - .05, p + .004), (u1 + .012, z1 - .015, p + .014), .003)


def condenser(g, M, u, v, w0, W=.78, Hh=.56, D=.29):
    """An outdoor unit, its fan behind a round grille, its slats, feet, valves and lagged pipes."""
    c = M['white']
    g.box(c, (u, v + .03, w0), (u + W, v + Hh, w0 + D), .014)
    g.box(M['alu'], (u - .005, v + Hh - .012, w0 - .005), (u + W + .005, v + Hh + .008, w0 + D + .006), .006)
    cx, cy, r, z = u + W * .38, v + Hh * .52, Hh * .40, w0 + D
    g.cyl(M['rubber'], (cx, cy, z - .002), (cx, cy, z + .003), r, seg=32, bev=.001)
    for k in range(3):
        a = k * 2.0944 + .4
        g.at(cx, cy, z + .006, rz=a); g.prism(M['pipe'], [(.02, -.03), (r * .86, -.09), (r * .92, .05), (.03, .03)], 0, .005, .001); g.pop()
    for q in (.2, .36, .52, .68, .84, 1.0):
        n = 28; g.tube(M['iron'], [(cx + r * q * math.cos(6.2832 * i / n), cy + r * q * math.sin(6.2832 * i / n), z + .018) for i in range(n)],
                       .0035 if q < 1 else .008, 5, True)
    for k in range(8):
        a = k * math.pi / 4; g.tube(M['iron'], [(cx, cy, z + .021), (cx + r * math.cos(a), cy + r * math.sin(a), z + .018)], .0035, 5)
    g.cyl(M['iron'], (cx, cy, z + .012), (cx, cy, z + .026), .035, seg=16)
    for k in range(9):
        g.box(c, (u + W * .76, v + .10 + k * .045, z - .002), (u + W * .96, v + .118 + k * .045, z + .008), .002)
    g.box(M['iron'], (u + W * .78, v + Hh - .07, z), (u + W * .94, v + Hh - .045, z + .003), .001)
    for s in (.1, .82):
        g.box(M['iron'], (u + W * s, v, w0 - .02), (u + W * s + .05, v + .03, w0 + D + .02), .003)


def lagged(g, M, pts, r=.028):
    g.tube(M['white'], bend(pts, .08), r, 12)
    P = bend(pts, .08)
    for i in range(len(P) - 1):
        a, b = Vector(P[i]), Vector(P[i + 1]); L = (b - a).length
        for k in range(int(L / .16)):
            c = a.lerp(b, (k + .5) * .16 / L); d = (b - a).normalized() * .012
            g.cyl(M['white'], c - d, c + d, r + .003, seg=12, bev=.001)


def vent(g, M, u, v, r=.07):
    """A round steel hood on a wall."""
    g.cyl(M['galv'], (u, v, 0), (u, v, .012), r + .02, seg=24)
    g.cyl(M['galv'], (u, v, 0), (u, v, .09), r, seg=24, caps=False)
    g.at(u, v, .09); g.lathe(M['galv'], [[(r * math.cos(a), r * .55 * math.sin(a)) for a in (i * math.pi / 16 for i in range(9))]], None, 24, arc=(0, math.pi)); g.pop()
    for k in range(4):
        g.box(M['iron'], (u - r * .85, v - .012 - k * .015, .085), (u + r * .85, v - .008 - k * .015, .09), .001)


def leaves(g, m, c, r, n, size=.05, up=.5):
    """A bush: n folded leaves on a ball of radius r, each turned its own way."""
    R = g.rnd
    for _ in range(n):
        a, b = R.uniform(0, 6.283), math.asin(R.uniform(-.35, 1)); q = r * R.uniform(.45, 1)
        p = (c[0] + q * math.cos(a) * math.cos(b), c[1] + q * math.sin(a) * math.cos(b), c[2] + q * math.sin(b) * up * 1.6)
        s = size * R.uniform(.6, 1.3)
        g.at(*p, rx=R.uniform(-.7, .5), ry=R.uniform(-.6, .6), rz=a - math.pi / 2)
        g.add(m, [(0, 0, 0), (-s * .32, s * .5, s * .1), (0, s * .55, 0), (s * .32, s * .5, s * .1), (0, s * 1.15, -s * .12)],
              [(0, 2, 1), (0, 3, 2), (1, 2, 4), (2, 3, 4)], [0, 1, 0, 1, 1], False)
        g.pop()


def pot(g, M, c, r=.09, h=.16, plant='leaf', n=70, m='terracotta', bloom=0):
    g.at(*c)
    g.lathe(M[m], [[(0, 0), (r * .7, 0)], [(r * .7, 0), (r * .95, h * .82)], [(r * 1.08, h * .8), (r * 1.1, h)], [(r * 1.1, h), (r * .95, h)], [(r * .95, h), (r * .9, h * .8)]], None, 20)
    g.lathe(M['soil'], [[(0, h * .9), (r * .95, h * .86)]], None, 14)
    for k in range(5):
        a = g.rnd.uniform(0, 6.28); g.tube(M['darkz'], [(0, 0, h * .85), (r * .4 * math.cos(a), r * .4 * math.sin(a), h + r), (r * math.cos(a), r * math.sin(a), h + r * 2)], .004, 5)
    leaves(g, M[plant], (0, 0, h + r * 1.2), r * 1.9, n, r * .62)
    if bloom:
        leaves(g, M['flower'], (0, 0, h + r * 1.7), r * 1.7, bloom, r * .3)
    g.pop()


def books(g, M, a, b, y0, y1, z, top, along='x'):
    """A row of books standing from a to b."""
    x = a; R = g.rnd
    while x < b - .02:
        t = R.uniform(.014, .04); h = R.uniform(.6, .92) * top
        if R.random() < .06:
            x += R.uniform(.03, .09); continue
        mt = M[f'book{R.randrange(6)}']
        lo, hi = ((x, y0 + R.uniform(0, .02), z), (x + t, y1, z + h)) if along == 'x' else ((y0 + R.uniform(0, .02), x, z), (y1, x + t, z + h))
        g.box(mt, lo, hi, .002); x += t + .001


def jar(g, M, c, r, h, m='pane', fill='darkz', lid='palez'):
    g.at(*c)
    g.lathe(M[m], [[(0, 0), (r, 0)], [(r, .0), (r, h * .8), (r * .8, h * .92), (r * .8, h)]], None, 14)
    g.lathe(M[fill], [[(0, .004), (r * .93, .004)], [(r * .93, .004), (r * .93, h * .62)], [(r * .93, h * .62), (0, h * .65)]], None, 14)
    g.cyl(M[lid], (0, 0, h * .97), (0, 0, h * 1.1), r * .86, seg=14); g.pop()


def cup(g, M, c, m='ceramic', r=.036, h=.06):
    g.at(*c)
    g.lathe(M[m], [[(0, 0), (r * .6, 0), (r * .85, h * .35), (r, h)], [(r, h), (r * .9, h), (r * .75, h * .35), (0, h * .15)]], None, 16)
    g.tube(M[m], [(r * .9 + .018 * math.sin(t), 0, h * .55 + .017 * math.cos(t)) for t in (i * math.pi / 6 for i in range(7))], .004, 6)
    g.lathe(M[m], [[(0, -.004), (r * 1.7, .003), (r * 1.72, .006), (0, .001)]], None, 18); g.pop()


def stool(g, M, x, y, z, h=.62):
    g.at(x, y, z, rz=g.rnd.uniform(0, 1.5))
    g.cyl(M['sofa'], (0, 0, h - .04), (0, 0, h + .02), .165, seg=28, bev=.018)
    g.cyl(M['brass'], (0, 0, h - .055), (0, 0, h - .035), .172, seg=28)
    for k in range(4):
        a = k * math.pi / 2; g.beam(M['darkz'], (.11 * math.cos(a), .11 * math.sin(a), h - .05), (.18 * math.cos(a), .18 * math.sin(a), 0), .03, .03)
    g.tube(M['brass'], [(.155 * math.cos(6.283 * i / 20), .155 * math.sin(6.283 * i / 20), .2) for i in range(20)], .008, 8, True)
    g.pop()


def chair(g, M, x, y, z, rz=0):
    g.at(x, y, z, rz=rz)
    g.box(M['oakx'], (-.2, -.2, .43), (.2, .2, .46), .008); g.box(M['sofa'], (-.18, -.18, .46), (.18, .18, .49), .012)
    for sx in (-1, 1):
        g.beam(M['oakz'], (sx * .17, -.17, 0), (sx * .17, -.17, .43), .034, .034)
        g.beam(M['oakz'], (sx * .17, .19, 0), (sx * .17, .22, .84), .034, .03)
        g.box(M['oaky'], (sx * .17 - .01, -.16, .2), (sx * .17 + .01, .18, .225), .003)
    for h in (.62, .72, .8):
        g.box(M['oakx'], (-.17, .195, h - .02), (.17, .213, h + .02), .005)
    g.pop()


def pendant(g, M, x, y, top, z, r=.14, shade='shade'):
    g.cyl(M['iron'], (x, y, top - .03), (x, y, top), .05, seg=18)
    g.tube(M['rubber'], [(x, y, top), (x, y, z + r * 1.0)], .006, 8)
    g.at(x, y, z)
    g.lathe(M[shade], [[(.028, r * 1.05), (.034, r * .85), (r * .5, r * .52), (r * .97, .012)], ['e', (r * .97, .012), (r, .0)],
                       [(r, 0), (r * .93, .012), (r * .45, r * .48), (.02, r * .8)]], None, 28)
    g.cyl(M['brass'], (0, 0, r * .95), (0, 0, r * 1.2), .03, seg=14)
    g.pop()
    g.ball(M['pinkbulb'], (x, y, z + .010), .040, 16, 8); g.cyl(M['pinkbulb'], (x, y, z + .010), (x, y, z + .013), r * .80, seg=24, bev=.001)


def soft(g, m, c, size, rot=(0, 0, 0), e=.42, dent=.0):
    """A stuffed thing: cushion, pillow, folded quilt. size its full width, depth, height; dent: how far its middle has sunk."""
    sg = lambda v, k: math.copysign(abs(v) ** k, v); ph = g.rnd.uniform(0, 6)
    g.push(Matrix.Translation(c) @ Matrix.Rotation(rot[2], 4, 'Z') @ Matrix.Rotation(rot[1], 4, 'Y') @ Matrix.Rotation(rot[0], 4, 'X'))

    def f(s, t):
        u, v = 2 * math.pi * s, math.pi * (t - .5); x, y = sg(math.cos(v), e) * sg(math.cos(u), e), sg(math.cos(v), e) * sg(math.sin(u), e); r = min(1, math.hypot(x, y))
        z = sg(math.sin(v), .75) * (1 - .45 * r ** 3) * (1 + .05 * math.sin(5 * x + ph) + .05 * math.sin(6 * y + 2 * ph)) - (dent * (1 - r) if v > 0 else 0)
        return x * size[0] / 2, y * size[1] / 2, z * size[2] / 2
    g.grid(M_(m), f, 48, 20, True, .5)
    g.tube(M_(m), [f(i / 64, .5) for i in range(64)], .006, 7, True); g.pop()


def M_(m):
    return m if not isinstance(m, str) else g_m[m]


def garment(g, M, m, p, turn, L=.72, w=.42, sleeve=.52, flat=1.0, open_=False):
    """A shirt or a coat on its hanger, hooked at p: shoulders, a collar, two sleeves, folds running down to an uneven hem."""
    R = g.rnd; ph = R.uniform(0, 6); g.push(Matrix.Translation(p) @ Matrix.Rotation(turn, 4, 'Z'))
    g.tube(M['chrome'], [(.022 * math.sin(t), 0, -.022 + .022 * math.cos(t)) for t in (i * .42 for i in range(-2, 10))] + [(0, 0, -.075)], .0022, 7)
    for s_ in (-1, 1):
        g.tube(M['oakx'], bend([(0, 0, -.075), (s_ * .07, 0, -.088), (s_ * w * .46, 0, -.145)], .04), .009, 9)
    sm = lambda v: max(0, min(1, v)) ** 2 * (3 - 2 * max(0, min(1, v)))

    def body(s, t):
        a = 2 * math.pi * s; c, d = math.cos(a), math.sin(a); k = sm(t / .16)
        hw = (.055 + (w / 2 - .055) * k) * (1 - .06 * sm((t - .2) / .3) + .16 * sm((t - .45) / .5)); hd = (.040 + .030 * k + .030 * sm((t - .3) / .7)) * flat
        f = .016 * sm((t - .15) / .6) * (math.sin(9 * a + ph) + .6 * math.sin(5 * a + 2 * ph + 2 * t)); cx_ = .010 * math.sin(3 * t + ph)
        return cx_ + (hw + f) * math.copysign(abs(c) ** .8, c), (hd + f * .8) * math.copysign(abs(d) ** .8, d), -.072 - .075 * k * abs(c) ** 1.2 - (L - .05) * max(0, t - .05) - .012 * sm((t - .8) / .2) * math.sin(4 * a + ph)
    g.grid(M[m], body, 64, 26, True, .5)
    g.tube(M[m], [body(i / 64, 1.0) for i in range(64)], .0045, 6, True); g.tube(M[m], [(x * 1.04, y * 1.1, z + .012) for x, y, z in (body(i / 32, .02) for i in range(32))], .010, 8, True)      # the hem, the collar
    for s_ in (-1, 1):                                       # the sleeves, empty, hanging
        x0_ = s_ * (w / 2 - .025); q0 = R.uniform(-.02, .02)

        def sl(s, t, s_=s_, x0_=x0_, q0=q0):
            a = 2 * math.pi * s; r = .060 - .022 * t + .006 * math.sin(3 * a + 7 * t + ph); return x0_ + s_ * (.030 * sm(t / .25) + .015 * t) + r * .72 * math.cos(a), q0 * t + .020 * math.sin(2.5 * t + ph) * t + r * flat * math.sin(a), -.150 + .030 * math.cos(a) * s_ * -1 * (1 - sm(t / .2)) - sleeve * t
        g.grid(M[m], sl, 22, 18, True, .5); g.tube(M[m], [sl(i / 22, 1.0) for i in range(22)], .0065, 6, True)
    if open_:
        g.tube(M['ink'], [(body(.25, t)[0], body(.25, t)[1] * -1 - .002, body(.25, t)[2]) for t in (i / 20 for i in range(1, 21))], .0016, 5)
        for i in range(4):
            q = body(.75, .22 + .17 * i); g.cyl(M['ceramic'], (q[0] + .014, q[1] - .001, q[2]), (q[0] + .014, q[1] - .005, q[2]), .0065, seg=12)
    g.pop()


def curtain(g, m, a, b, z0, z1, x, amp=.028, folds=9, along='y', gather=0):
    R = g.rnd; ph = R.uniform(0, 6)
    n = int(folds * 10)

    def f(s, t):
        q = a + (b - a) * s; k = .65 + .35 * t
        w = amp * k * math.sin(s * folds * 6.283 + ph + .5 * math.sin(3 * t)) + .3 * amp * math.sin(s * folds * 2.3 * 6.283 + ph)
        v = z1 + (z0 - z1) * t + .008 * math.sin(s * folds * 6.283)
        return (x + w, q, v) if along == 'y' else (q, x + w, v)
    g.grid(m, f, n, 8)


def picture(g, M, u0, v0, u1, v1, art=0, frame='darkz'):
    """A framed print on a wall's frame."""
    g.box(M[frame], (u0, v0, 0), (u1, v1, .018), .005); g.box(M['paper'], (u0 + .02, v0 + .02, .016), (u1 - .02, v1 - .02, .021), .001)
    w, h = u1 - u0, v1 - v0; cx = (u0 + u1) / 2
    if art == 0:                                             # waves under a low moon: bands of sea, no figure in it
        n = 5
        for k in range(n):
            v = v0 + .035 + k * h * .105; A = h * .022
            top = [(u0 + .03 + (w - .06) * i / 12, v + h * .10 + A * math.sin(i * 1.1 + k * 2)) for i in range(13)]
            g.prism(M[('wallblue', 'navycup', 'blueplas', 'wallblue', 'book3')[k]], [(u0 + .03, v), (u1 - .03, v)] + top[::-1], .021, .0222 + .0004 * (n - k), 0)
        g.cyl(M['yellow'], (u0 + w * .74, v0 + h * .80, .021), (u0 + w * .74, v0 + h * .80, .0225), min(w, h) * .075, seg=24, bev=.0004)
    else:                                                    # a hand-lettered card: what the house serves
        head, rows = (('珈琲', ('ブレンド 420', 'アメリカン 400', 'カフェオレ 480', 'ココア 500')), ('軽食', ('トースト 350', 'たまごサンド 600', 'ナポリタン 850', 'カレー 900')), ('甘味', ('プリン 450', 'あんみつ 550', 'チーズケーキ 500', 'みつ豆 480')))[(art - 1) % 3]
        g.box(M[('red', 'green', 'navycup')[(art - 1) % 3]], (u0 + .02, v1 - .02 - h * .22, .021), (u1 - .02, v1 - .02, .0225), .0003)
        g.at(cx, v1 - .02 - h * .11, .0225); g.text(M['paper'], head, h * .15, .0006); g.pop()
        for k, t in enumerate(rows):
            g.at(cx, v1 - h * (.37 + k * .155), .021); g.text(M['ink'], t, min(h * .072, w * .105), .0005); g.pop()



def awning_small(g, M, u0, u1, v, d=.6, drop=.28):
    n = 9
    for i in range(n):
        a, b = u0 + (u1 - u0) * i / n, u0 + (u1 - u0) * (i + 1) / n
        g.grid(M['awning'] if i % 2 == 0 else M['awn2'], lambda s, t: (a + (b - a) * s, v - drop * t - .03 * math.sin(math.pi * t), .02 + d * t), 2, 6)
        g.grid(M['awning'] if i % 2 == 0 else M['awn2'], lambda s, t: (a + (b - a) * s, v - drop - t * (.09 + .03 * math.sin(math.pi * s)), .02 + d), 6, 1)
    for u in (u0, u1):
        g.tube(M['iron'], [(u, v, .01), (u, v - drop, d + .02)], .011, 8); g.tube(M['iron'], [(u, v - .5, .01), (u, v - drop, d + .02)], .009, 8)
        g.cyl(M['iron'], (u, v - .5, 0), (u, v - .5, .012), .03, seg=12)
    g.tube(M['iron'], [(u0, v - drop, d + .02), (u1, v - drop, d + .02)], .011, 8)


def door(g, M, u0, v0, u1, v1, m='tin', set_=.08, glassy=True, knob=1):
    """A door in its frame: rebated panels, a small wired pane, a lever, a lock, hinges, a kick plate, a closer."""
    f = M['frame']
    g.box(f, (u0, v0, -set_ - .07), (u0 + .045, v1, .01), .005); g.box(f, (u1 - .045, v0, -set_ - .07), (u1, v1, .01), .005)
    g.box(f, (u0, v1 - .045, -set_ - .07), (u1, v1, .01), .005); g.box(M['alu'], (u0, v0, -set_ - .07), (u1, v0 + .02, .02), .004)
    a0, a1, b0, b1 = u0 + .048, u1 - .048, v0 + .024, v1 - .048; z = -set_; w = a1 - a0
    if glassy:
        p, q, r, s = a0 + w * .22, b0 + 1.12, a1 - w * .22, b1 - .16
        for c, d in (((a0, b0), (a1, q)), ((a0, s), (a1, b1)), ((a0, q), (p, s)), ((r, q), (a1, s))):
            g.box(M[m], (*c, z - .04), (*d, z), .0, .5)
    else:
        g.box(M[m], (a0, b0, z - .04), (a1, b1, z), .006)
    g.box(M['alu'], (a0 + .03, b0 + .03, z), (a1 - .03, b0 + .22, z + .003), .001)
    if glassy:
        for c, d in (((p - .03, q - .03), (p, s + .03)), ((r, q - .03), (r + .03, s + .03)), ((p, q - .03), (r, q)), ((p, s), (r, s + .03))):
            g.box(f, (*c, z), (*d, z + .012), .003)
        g.box(M['haze'], (p, q, z - .024), (r, s, z - .019), 0)
        for c, d in (((p, q), (p + .012, s)), ((r - .012, q), (r, s)), ((p, q), (r, q + .012)), ((p, s - .012), (r, s))):
            g.box(M[m], (*c, z - .036), (*d, z - .012), .002)
        g.box(f, ((p + r) / 2 - .008, q, z), ((p + r) / 2 + .008, s, z + .010), .002); g.box(f, (p, (q + s) / 2 - .008, z), (r, (q + s) / 2 + .008, z + .009), .002)
    g.box(M[m], (a0 + w * .14, b0 + .32, z), (a1 - w * .14, b0 + .95, z + .008), .005)
    k = a1 - .07 if knob > 0 else a0 + .07; h = b0 + .98
    g.box(M['chrome'], (k - .022, h - .09, z), (k + .022, h + .09, z + .006), .002)
    g.tube(M['chrome'], bend([(k, h + .02, z), (k, h + .02, z + .05), (k - knob * .11, h + .02, z + .05)], .02), .009, 10)
    g.cyl(M['brass'], (k, h - .05, z + .004), (k, h - .05, z + .012), .011, seg=14)
    e = a0 if knob > 0 else a1
    for hv in (b0 + .2, (b0 + b1) / 2, b1 - .2):
        g.cyl(M['alu'], (e, hv - .05, z + .006), (e, hv + .05, z + .006), .009, seg=10)
    g.box(M['alu'], (e, b1 - .09, z), (e + knob * .22, b1 - .04, z + .045), .006)


def rooms_paint(M):
    """The rooms' wall colours, by height: for the outer walls' inner faces."""
    return dict(inner=lambda v: M['wallrose'] if v < 3.1 else M['wallblue'] if v < 5.34 else M['wallcream'] if v < 8.2 else M['plaster'], cuts=(3.1, 5.34, 8.2))


def dress(g, M, h, cloth_, side, things=()):
    """What one sees in a back window: a curtain drawn to one side, its rod, a board with a few things on it."""
    a, c, b, d = h; w = (b - a) * .27; lo, hi = (a - .05, a + w) if side < 0 else (b - w, b + .05); ph = g.rnd.uniform(0, 6)
    g.tube(M['brass'], [(a - .1, d + .04, -.27), (b + .1, d + .04, -.27)], .009, 8)
    g.grid(M[cloth_], lambda s, t: (lo + (hi - lo) * s, d + .03 - (d - c + .12) * t, -.27 + .024 * math.sin(s * 34 + ph) * (.6 + .4 * t)), 60, 6)
    g.box(M['palex'], (a - .04, c - .02, -.40), (b + .04, c + .005, -.20), .004)
    n = len(things)
    for i, k in enumerate(things):
        u = (b - .12 - i * .17) if side < 0 else (a + .12 + i * .17); g.push(Matrix.Translation((u, c + .005, -.30)) @ Matrix.Rotation(-math.pi / 2, 4, 'X'))
        if k == 'pot':
            pot(g, M, (0, 0, 0), .05, .08, 'leaf', 50, ('terracotta', 'ceramic')[i % 2], 8)
        elif k == 'jar':
            jar(g, M, (0, 0, 0), .045, .15, 'pane', ('red', 'palez', 'leaf')[i % 3])
        else:
            g.lathe(M[k], [[(0, 0), (.032, 0)], [(.032, 0), (.034, .14), (.013, .20), (.013, .26)], [(.015, .26), (.015, .275), (0, .275)]], None, 14)
        g.pop()


# -------------------------------------------------------------------------------------------------------------- the front
W3 = (U(16.86), 5.78, U(14.63), 7.33)
W2 = (U(16.86), 3.58, U(14.63), 5.12)
SHOP = (U(17.32), 1.03, U(14.93), 2.44)
SHOP_IN = (U(17.92), SHOP[1], SHOP[2], SHOP[3])
DOORWAY = (U(14.53), G0, U(13.10), 3.20)


def front(g, M):
    Wd = Y1 - Y0
    g.wall(X0, Y1, 0, '-x')
    wall(g, M['plaster'], 0, Wd, G0, TOP, [W3, W2, SHOP_IN, DOORWAY], **rooms_paint(M))
    g.box(M['plaster'], (SHOP_IN[0], SHOP[1], -.075), (SHOP[0], SHOP[3], 0), 0, .5)         # (inside, the opening runs on to the bar)
    # the pier by the entrance stands a little proud, its arris chamfered
    g.box(M['plaster2'], (U(14.53), 3.38, 0), (Wd, 5.50, .022), .008); g.box(M['plaster2'], (U(14.53), 5.68, 0), (Wd, 7.87, .022), .008)
    g.box(M['plaster2'], (0, 3.38, 0), (.30, 5.50, .012), .005); g.box(M['plaster2'], (0, 5.68, 0), (.30, 7.87, .012), .005)
    # the foot: a mortar plinth, its weathered top
    for a, b in ((0, DOORWAY[0]), (DOORWAY[2], Wd)):
        g.box(M['concrete'], (a, G0, -.02), (b, .34, .024), .008); g.box(M['concrete'], (a, G0, 0), (b, .185, .05), .008)
    # three string courses, each a moulding over a shadow gap
    for z0, z1, p in ((3.25, 3.39, .05), (5.50, 5.68, .05), (7.87, 8.05, .06)):
        g.box(M['trim'], (0, z0 + .035, -.01), (Wd, z1, p), .010); g.box(M['trim'], (0, z1 - .03, -.01), (Wd, z1 + .012, p + .022), .006)
        g.box(M['plaster'], (0, z0 - .012, -.01), (Wd, z0 + .035, p * .35), .004)
    # the parapet's cap: tin lengths with standing joints
    n = 5
    for i in range(n):
        a, b = Wd * i / n, Wd * (i + 1) / n
        g.box(M['tin'], (a + .002, TOP - .012, -.25), (b - .002, TOP + .022, .045), .005, jit=.001)
        g.box(M['tin'], (a + .002, TOP - .085, .030), (b - .002, TOP, .043), .004)
        g.box(M['tin'], (b - .014, TOP - .09, -.25), (b + .014, TOP + .032, .052), .004)
    # upper windows, their shelves and flower rails
    window(g, M, *W3, pane='pane_lit', set_=.012, lining='lining', panes=2, k=.7, w=.034)
    window(g, M, *W2, pane='pane_cold', set_=.012, lining='frame', panes=2, k=.7, w=.034)
    for h, mt in ((W3, 'wallcream'), (W2, 'wallblue'), (SHOP_IN, 'wallrose')):      # the rooms' paint turned into the openings
        g.box(M[mt], (h[0], h[1], -T - .005), (h[0] + .012, h[3], -.085), 0); g.box(M[mt], (h[2] - .012, h[1], -T - .005), (h[2], h[3], -.085), 0)
        g.box(M[mt], (h[0], h[3] - .012, -T - .005), (h[2], h[3], -.085), 0); g.box(M['palex'], (h[0] - .04, h[1] - .01, -T - .06), (h[2] + .04, h[1] + .015, -.085), .004)
    for z0, z1, y in ((7.38, 7.54, 13.2), (5.17, 5.33, 13.70)):
        shelf_over(g, M, U(16.88), U(y), z0, z1)
        for u in (U(16.82), U(15.75), U(14.70), U(y + .06)):
            g.push(Matrix.Translation((u, z0, 0)) @ Matrix.Rotation(-math.pi / 2, 4, 'Y')); g.prism(M['iron'], [(0, -.005), (.15, -.005), (.15, -.020), (.022, -.125), (0, -.125)], -.006, .006, .002); g.pop()
            g.box(M['iron'], (u - .020, z0 - .135, 0), (u + .020, z0, .006), .002)
            for v in (-.112, -.030):
                g.cyl(M['rust'], (u + .012, z0 + v, .005), (u + .012, z0 + v, .012), .005, seg=6)
            g.run(M['ruststain'], u - .018, u + .022, z0 - .13, .35, .024 if u > 3.9 else .0018)
    balcony(g, M, U(16.92), U(14.53), 5.71, 6.29); balcony(g, M, U(16.92), U(14.53), 3.52, 4.07)
    # the shop window: a heavy dark frame proud of the wall, a middle post, a sill
    a, c, b, d = SHOP; f = M['frame']
    for p, q in (((a - .038, c - .04, -.12), (a, d + .04, .020)), ((b, c - .04, -.12), (b + .038, d + .04, .020)),
                 ((a - .038, d, -.12), (b + .038, d + .045, .026)), ((a - .038, c - .04, -.12), (b + .038, c, .018))):
        g.box(f, p, q, .006)
    g.box(M['trim'], (a - .16, c - .095, 0), (b + .10, c - .055, .085), .008)
    g.box(M['tin'], (a - .10, d + .07, 0), (b + .10, d + .09, .075), .004)
    window(g, M, a, c, b, d, set_=.0, sill=False, w=.030, pane='pane_shop', k=.6, fr=.014)
    # the drain pipe at the corner, its hopper, its clamps, its shoe
    u, w, r = U(18.14), .052, .028
    g.tube(M['pipe'], [(u, 7.80, w), (u, .52, w)], r, 18)
    g.tube(M['pipe'], bend([(u, .53, w), (u, .30, w), (u - .02, .21, w + .10)], .08), r * .98, 18)
    g.box(M['pipe'], (u - .075, 7.62, .004), (u + .075, 7.82, .13), .012); g.box(M['pipe'], (u - .09, 7.80, .0), (u + .09, 7.84, .145), .006)
    g.prism(M['pipe'], [(u - .07, 7.62), (u - .036, 7.52), (u + .036, 7.52), (u + .07, 7.62)], .02, .115, .006)
    for z in (1.45, 2.65, 4.35, 6.35, 7.25):
        clamp(g, M['galv'], u, z, w, r)
    for z in (3.0, 5.15, .9):
        g.cyl(M['pipe'], (u, z - .035, w), (u, z + .035, w), r + .006, seg=18, bev=.003)
    # small things: an overflow pipe, hooks by the rails, a cable, a vent low on the pier, the house number
    for z in (5.98, 3.86):
        g.cyl(M['iron'], (U(14.45), z, .02), (U(14.45), z, .05), .018, seg=12); g.tube(M['iron'], arc((U(14.45), z - .02, .055), .02, 90, 330, 8, 'xy'), .004, 6)
    g.tube(M['pipe'], bend([(U(13.62), 8.4, -.01), (U(13.62), 8.4, .06), (U(13.62), 8.32, .075)], .02), .022, 12)
    g.tube(M['rubber'], [(U(14.42), 3.42, .032), (U(14.42), 5.48, .032)], .006, 8); g.tube(M['rubber'], [(U(14.42), 5.70, .032), (U(14.42), 7.86, .032)], .006, 8)
    for z in (3.6, 4.2, 4.8, 5.9, 6.5, 7.1):
        g.box(M['rubber'], (U(14.42) - .012, z, .022), (U(14.42) + .012, z + .01, .042), .001)
    vent(g, M, U(13.35), 6.9, .055); vent(g, M, U(13.35), 4.7, .055)
    g.box(M['iron'], (U(13.40), 3.02 + .55, .02), (U(13.15), 3.02 + .72, .03), .003)
    g.at(U(13.275), 3.655, .03); g.text(M['paper'], '3-12', .085, .002); g.pop()
    st = M['stain']
    for q in (W3, W2):                                       # run-off where water really runs: rail ends, sills, courses, the hopper
        for u in (U(16.92), U(14.53) - .10):
            g.run(st, u - .05, u + .16, q[1] - .13, .95)
        g.run(st, q[0] + .3, q[2] - .4, q[1] - .13, .42)
    g.run(st, SHOP[0] - .2, SHOP[0] + .12, SHOP[1] - .1, .7); g.run(st, SHOP[2] - .1, SHOP[2] + .14, SHOP[1] - .1, .75); g.run(st, SHOP[0] + .3, SHOP[2] - .3, SHOP[1] - .1, .35)
    for z in (3.24, 5.48, 7.86):
        for a, b, h in ((.10, .62, .8), (.9, 1.5, .5), (3.3, 3.9, .7), (4.1, 4.5, 1.0), (4.8, 5.4, .6)):
            if not (z < 3.3 and a > 3.7):
                g.run(st, a, b, z, h, .0245 if a > 3.8 else .0015)
    for y in (17.3, 15.2):
        g.run(st, U(y) - .10, U(y) + .10, 8.16, .30); g.run(M['pale'], U(y) - .05, U(y) + .05, 7.85, .9)
    for y, z in ((13.35, 6.85), (13.35, 4.65)):
        g.run(st, U(y) - .07, U(y) + .07, z, .7, .0245)
    for z in (1.45, 2.65, 4.35, 6.35):
        g.run(M['ruststain'], U(18.14) - .07, U(18.14) + .07, z, .3, .014 if z > 3.4 else .0015)
    chips(g, M, ((.012, 2.1, .022), (.014, 4.6, .020), (.012, 6.7, .026), (1.0, .36, .024), (2.2, .355, .020), (3.50, .36, .026), (.012, 8.35, .022), (3.845, 1.9, .018)))
    R = g.rnd

    def patch(u, v, a, b, m, w):
        """A trowelled repair: its edge wandering, feathered, a hair proud."""
        n_ = 64; f1, f2, f3 = (R.uniform(0, 6.28) for _ in range(3)); q = []
        for i in range(n_):
            t = 2 * math.pi * i / n_; k_ = 1 + .17 * math.sin(2 * t + f1) + .11 * math.sin(3 * t + f2) + .07 * math.sin(7 * t + f3) + R.uniform(-.045, .045)
            q.append((u + a * k_ * math.cos(t), v + b * k_ * math.sin(t)))
        g.prism(M[m], q, w - .001, w + .0035, .0030, .5)
        for i0, L_ in ((R.randrange(n_), 15), (R.randrange(n_), 9)):        # its border, opened by the years
            g.tube(M['ink'], [(*q[(i0 + j) % n_], w + .0006) for j in range(L_)], [max(.0005, .0022 * math.sin(math.pi * (j + .4) / L_)) for j in range(L_)], 5, flat=.5)

    def crack(u, v, a, L, w, d=0):
        """A crack wandering down the render, forking."""
        pts = [(u, v, w)]; r_ = []
        for i in range(int(L / .035)):
            a += R.gauss(0, .38); a = max(-2.5, min(-.6, a)); u += .035 * math.cos(a); v += .035 * math.sin(a); pts.append((u, v, w))
            if d < 2 and R.random() < .07:
                crack(u, v, a + R.choice((-.8, .8)), L * .4, w, d + 1)
        k_ = len(pts); g.tube(M['ink'], pts, [max(.0004, (.0019 - .0005 * d) * (1 - i / k_)) for i in range(k_)], 5, flat=.4)
    for u, v, a, L, w in ((3.80, 5.05, -1.2, 1.1, .0012), (1.45, 3.50, -2.0, .9, .0012), (3.52, 1.00, -1.0, .7, .0012), (5.0, 7.80, -1.8, 1.4, .0236), (4.25, 5.40, -1.3, 1.2, .0236), (.55, 7.80, -1.4, 1.3, .0012), (1.15, 2.42, -2.1, .8, .0012), (2.2, 8.75, -1.6, .6, .0012), (4.75, 8.80, -1.3, .7, .0012)):
        crack(u, v, a, L, w)
    for z_, p_ in ((3.39, .072), (5.68, .072), (8.05, .082)):  # the mouldings' lips knocked off in places, the pale render under
        for k in range(4):
            u = .5 + 1.32 * k + R.uniform(-.40, .40); w_ = R.uniform(.05, .13); n_ = 9
            lo_ = [(u + w_ * (.5 - i / n_), z_ + .004 - math.sin(math.pi * (i + .3) / (n_ + .6)) * R.uniform(.012, .034)) for i in range(n_ + 1)]
            g.prism(M['ink'], [(u - w_ * .56, z_ + .0134), (u + w_ * .56, z_ + .0134)] + [(x_ + (x_ - u) * .12, y_ - .0035) for x_, y_ in lo_], p_ - .012, p_ + .0008, .0)
            g.prism(M['bare'], [(u - w_ * .5, z_ + .0135), (u + w_ * .5, z_ + .0135)] + lo_, p_ - .012, p_ + .0014, .0006); g.run(st, u - w_ * .6, u + w_ * .6, z_ - .12, .30, .0245 if u > 3.9 else .0018)
    c0, w0 = U(14.06), .022                                    # the electric feed: a pipe with its saddles, a junction box, cables clipped under the mouldings; all painted over with the wall
    g.tube(M['trim'], bend([(c0, 3.44, w0 + .018), (c0, 4.98, w0 + .018), (c0, 5.02, w0 + .018), (c0, 5.06, -.01)], .03), .012, 12)
    for z_ in (3.75, 4.35, 4.95):
        g.box(M['trim'], (c0 - .026, z_ - .008, w0), (c0 + .026, z_ + .008, w0 + .003), .001); g.cyl(M['trim'], (c0, z_ - .008, w0 + .018), (c0, z_ + .008, w0 + .018), .0145, seg=14, bev=.001)
    g.box(M['trim'], (c0 - .055, 4.50, w0), (c0 + .055, 4.64, w0 + .055), .006); g.box(M['trim'], (c0 - .048, 4.507, w0 + .055), (c0 + .048, 4.633, w0 + .059), .002)
    for a_, b_ in ((-.036, 4.518), (.036, 4.622)):
        g.cyl(M['chrome'], (c0 + a_, b_, w0 + .058), (c0 + a_, b_, w0 + .062), .005, seg=8, bev=.001)
    g.run(M['ruststain'], c0 - .05, c0 + .05, 4.50, .5, w0 + .002)
    for z_, a_, b_ in ((5.462, .18, 5.3), (3.225, .2, 3.78)):  # cables clipped under the mouldings, sagging between clips
        k_ = int((b_ - a_) / .42); q_ = [(a_ + (b_ - a_) * i / (k_ * 6), z_ - .012 * abs(math.sin(math.pi * i / 6)) * (1 + .5 * math.sin(i * .7)), .034) for i in range(k_ * 6 + 1)]; g.tube(M['rubber'], q_, .0055, 7)
        for i in range(k_ + 1):
            u = a_ + (b_ - a_) * i / k_; g.box(M['trim'], (u - .008, z_ - .008, .0), (u + .008, z_ + .008, .041), .002)
    # scuppers through the parapet
    for y in (17.3, 15.2):
        g.box(M['galv'], (U(y) - .07, 8.16, -.02), (U(y) + .07, 8.27, .03), .004); g.box(M['rubber'], (U(y) - .055, 8.175, .0), (U(y) + .055, 8.255, .032), .002)
    g.pop()


def entrance(g, M, L):
    """The recess behind the front: a tiled floor, the side wall lit from its ledge, the front door, letter boxes."""
    y0, y1, xb, zc = 13.10, 14.53, 5.86, 2.46
    b = M['beige']
    # floor: a stone step and small tiles
    g.box(M['concrete'], (X0 - .03, y0, .05), (X0 + .30, y1, .20), .012)
    nx, ny = 6, 9
    for i in range(nx):
        for j in range(ny):
            x = X0 + .30 + (xb - X0 - .30) * i / nx; y = y0 + (y1 - y0) * j / ny
            g.box(M['terracotta' if (i + j) % 2 else 'beige'], (x + .003, y + .003, .1), (x + (xb - X0 - .3) / nx - .003, y + (y1 - y0) / ny - .003, .20), .003, jit=.0012)
    # the far side wall (it faces the street's near end: the painting shows it), the near one; dark boards over the ledge
    for y, s in ((y1, -1), (y0, 1)):
        if s > 0:
            g.box(b, (X0 + .012, y + s * .004, G0), (xb + .1, y - s * .10, 3.15), .0)
        else:                                                # (hollowed for the meters, behind their leaf)
            for p, q in (((X0 + .012, G0), (X0 + .05, 3.15)), ((X0 + .93, G0), (xb + .1, 3.15)), ((X0 + .05, G0), (X0 + .93, .35)), ((X0 + .05, 2.18), (X0 + .93, 3.15))):
                g.box(b, (p[0], y - .004, p[1]), (q[0], y + .10, q[1]), .0)
            g.box(M['galv'], (X0 + .05, y + .085, .35), (X0 + .93, y + .098, 2.18), 0)
            for i in range(2):
                xm = X0 + .28 + i * .40; g.box(M['white'], (xm - .11, y + .030, 1.35), (xm + .11, y + .086, 1.68), .010); g.cyl(M['pane'], (xm, y + .031, 1.56), (xm, y + .020, 1.56), .070, seg=28); g.cyl(M['ink'], (xm, y + .032, 1.56), (xm, y + .029, 1.56), .058, seg=24); g.tube(M['rubber'], [(xm, y + .06, 1.35), (xm, y + .06, .36)], .012, 8)
            g.box(M['beige'], (X0 + .20, y + .035, .80), (X0 + .78, y + .086, 1.10), .006)
            for i in range(8):
                g.box(M['ink'], (X0 + .25 + i * .062, y + .026, .90), (X0 + .285 + i * .062, y + .036, .99), .002)
        g.box(M['concrete'], (X0 + .02, y, G0), (xb, y + s * .014, .32), .004)
        for k in range(5):
            g.box(M['plaster'], (X0 + .03, y, zc + .05 + k * .14), (xb, y + s * .018, zc + .185 + k * .14), .004)
        g.box(M['frame'], (X0 + .035, y, zc - .005), (xb - .002, y + s * .07, zc + .035), .006)
    # the door leaf set in the side wall: a flush steel door to the meter cupboard, its plate and its two switches
    g.wall(X0, y1, 0, '-y')
    d = M['beigedoor']
    g.box(d, (.035, .33, .0), (.94, 2.20, .012), .004)
    g.box(d, (.004, .30, 0), (.032, 2.23, .018), .004); g.box(d, (.945, .30, 0), (.97, 2.23, .018), .004)
    g.box(M['alu'], (.045, .70, .012), (.93, .712, .017), .001)
    g.box(M['plate'], (.085, 1.445, .012), (.205, 1.690, .020), .004)
    for u in (.118, .152):
        g.box(M['frame'], (u, 1.545, .019), (u + .020, 1.585, .026), .002); g.box(M['alu'], (u, 1.495, .019), (u + .020, 1.535, .025), .002); g.box(M['frame'], (u + .006, 1.61, .019), (u + .014, 1.622, .022), .001)
    g.box(M['iron'], (.150, 1.465, .019), (.200, 1.476, .024), .001)
    g.tube(M['chrome'], bend([(.86, 1.12, .018), (.86, 1.12, .06), (.77, 1.12, .06)], .02), .009, 10); g.box(M['chrome'], (.838, 1.03, .018), (.882, 1.2, .024), .002)
    g.box(M['white'], (.30, 2.37, .028), (1.1, 2.41, .058), .004)
    g.box(M['alu'], (.03, 2.40, 0), (1.12, 2.45, .066), .004)
    g.pop()
    # the front door on the street, behind it the stairs: wood, a tall pane, a transom
    g.wall(xb, y1, 0, '-x')
    Wd = y1 - y0
    wall(g, b, 0, Wd, G0, 3.15, [(.18, .2, 1.18, 2.42)], t=.1, inner=M['wallcream'])
    for p, q in (((.18, .2), (.235, 2.42)), ((1.125, .2), (1.18, 2.42)), ((.235, 2.37), (1.125, 2.42)), ((.235, 2.06), (1.125, 2.11))):
        g.box(M['darkz' if q[1] - p[1] > 1 else 'darky'], (*p, -.10), (*q, .02), .006)
    g.box(M['pane'], (.235, 2.11, -.05), (1.125, 2.37, -.044), 0)
    a0, a1 = .24, 1.12
    for p, q, m in (((a0, .215), (a0 + .10, 2.055), 'darkz'), ((a1 - .10, .215), (a1, 2.055), 'darkz'), ((a0 + .1, .215), (a1 - .1, .46), 'darkx'),
                    ((a0 + .1, 1.93), (a1 - .1, 2.055), 'darkx'), ((a0 + .1, .98), (a1 - .1, 1.07), 'darkx')):
        g.box(M[m], (*p, -.07), (*q, -.025), .006)
    g.box(M['pane'], (a0 + .1, 1.07, -.05), (a1 - .1, 1.93, -.044), 0); g.box(M['darkz'], (a0 + .09, .45, -.06), (a1 - .09, .99, -.04), .003)
    for k in range(1, 5):
        u = a0 + .1 + (a1 - a0 - .2) * k / 5; g.box(M['darkz'], (u - .009, 1.07, -.056), (u + .009, 1.93, -.036), .003)
    g.tube(M['brass'], bend([(a1 - .05, .95, -.025), (a1 - .05, .95, .03), (a1 - .05, 1.35, .03), (a1 - .05, 1.35, -.025)], .03), .010, 10)
    g.box(M['paper'], (.52, 1.42, -.036), (.84, 1.62, -.030), .003); g.at(.68, 1.52, -.030); g.text(M['red'], '営業中', .092, .003); g.pop()
    g.tube(M['rubber'], [(.55, 1.62, -.03), (.68, 1.78, -.028), (.81, 1.62, -.03)], .002, 5)
    g.pop()
    g.wall(xb - .0, y0, 0, '+y')                           # on the near side wall (it faces the far end): letter boxes
    for i in range(2):
        for j in range(2):
            u, v = .12 + i * .33, 1.12 + j * .26
            g.box(M['alu'], (u, v, 0), (u + .31, v + .24, .13), .006); g.box(M['rubber'], (u + .04, v + .165, .125), (u + .27, v + .19, .132), .002)
            g.box(M['paper'], (u + .05, v + .06, .128), (u + .15, v + .10, .133), .001); g.cyl(M['chrome'], (u + .25, v + .08, .13), (u + .25, v + .08, .14), .011, seg=12)
    g.pop()
    g.box(M['plaster'], (X0 + .05, y0, 2.47), (X0 + .19, y1, 3.215), .008); g.box(M['trim'], (X0 + .035, y0, 2.45), (X0 + .20, y1, 2.50), .006)   # the lintel
    g.box(M['ceiling'], (X0 + .2, y0, 3.12), (xb, y1, 3.15), 0)
    g.cyl(M['white'], ((X0 + xb) / 2, (y0 + y1) / 2, 3.05), ((X0 + xb) / 2, (y0 + y1) / 2, 3.12), .11, seg=28, bev=.02)
    g.cyl(M['warm'], ((X0 + xb) / 2, (y0 + y1) / 2, 3.03), ((X0 + xb) / 2, (y0 + y1) / 2, 3.055), .09, seg=28, bev=.01)
    g.at(xb - .16, y1 - .17, .20)                          # an umbrella stand
    g.lathe(M['navycup'], [[(0, .01), (.07, .01)], [(.08, 0), (.095, .42)], [(.095, .42), (.088, .42), (.074, .02)]], None, 22)
    for k, c in enumerate(('red', 'blueplas', 'rubber')):
        a = k * 2.1; p = (.03 * math.cos(a), .03 * math.sin(a), .03); q = (.07 * math.cos(a), .07 * math.sin(a), .66)
        g.cyl(M[c], p, q, .012, .022, 12); e = Vector(q)
        g.tube(M['darkz'], [e, e + Vector((0, 0, .12))] + [e + Vector((.03 - .03 * math.cos(t), 0, .12 + .03 * math.sin(t))) for t in (.6, 1.2, 1.8, 2.4, 3.0)], .007, 8)
    g.pop()
    light(L, 'b_porch2', 'SPOT', (X0 + .3, 13.8, 2.4), 110, (252, 226, 192), .08, to=(X0 - .9, 13.8, 0), spot=110)
    light(L, 'b_porch', 'POINT', ((X0 + xb) / 2, 13.75, 2.85), 2.2, (244, 236, 214), .08); light(L, 'b_porch3', 'POINT', (X0 + .35, 13.55, 1.35), .9, (226, 234, 242), .25)
    light(L, 'b_ledge', 'AREA', (X0 + .6, 14.44, 2.35), 1.15, (230, 236, 240), .9, to=(X0 + .55, 14.52, .4), size_y=.05)


# --------------------------------------------------------------------------------------------------- alley side, back, party
def alley(g, M, L):
    Wd = X1 - X0; ux = lambda x: X1 - x
    K = (ux(8.62), 1.20, ux(7.42), 2.12); S = (ux(7.05), 1.55, ux(6.40), 2.25); D = (.42, G0, 1.34, 2.20)
    A2, B2 = (.85, 3.95, 2.05, 4.98), (3.55, 3.95, 4.65, 4.98); A3, B3 = (.85, 6.36, 2.05, 7.25), (3.55, 6.12, 4.65, 7.25)
    H_ = [K, S, D, A2, B2, A3, B3]
    g.wall(X1, Y1, 0, '+y')
    wall(g, M['plaster'], 0, Wd, G0, TOP, H_, **rooms_paint(M))
    g.box(M['concrete'], (1.34, G0, -.02), (Wd, .34, .024), .008); g.box(M['concrete'], (0, G0, -.02), (.42, .34, .024), .008)
    grow = lambda h, e: (h[0] - e, h[1] - e, h[2] + e, h[3] + e)
    siding(g, M['siding'], .10, Wd - .10, 3.42, 7.86, [grow(h, .06) for h in H_[3:]])
    for u in (0, Wd - .10):
        g.box(M['trim'], (u, 3.40, 0), (u + .10, 7.87, .038), .005)
    for z0, z1, p in ((3.25, 3.40, .05), (7.87, 8.05, .06)):
        g.box(M['trim'], (0, z0 + .03, -.01), (Wd, z1, p), .010); g.box(M['trim'], (0, z1 - .03, -.01), (Wd, z1 + .012, p + .022), .006)
    for i in range(6):
        a, b = Wd * i / 6, Wd * (i + 1) / 6
        g.box(M['tin'], (a + .002, TOP - .012, -.25), (b - .002, TOP + .022, .045), .005, jit=.001); g.box(M['tin'], (a + .002, TOP - .085, .03), (b - .002, TOP, .043), .004)
        g.box(M['tin'], (b - .014, TOP - .09, -.25), (b + .014, TOP + .032, .052), .004)
    for h, pane, ln in ((A2, 'haze', None), (B2, 'pane', None), (A3, 'pane', 'oakz'), (B3, 'pane', 'oakz')):
        window(g, M, *h, pane=pane, set_=.06, lining=ln)
        e = .055
        for p, q in (((h[0] - e, h[1] - e), (h[0], h[3] + e)), ((h[2], h[1] - e), (h[2] + e, h[3] + e)), ((h[0], h[3]), (h[2], h[3] + e))):
            g.box(M['trim'], (*p, 0), (*q, .042), .005)
        g.box(M['tin'], (h[0] - .12, h[3] + .06, 0), (h[2] + .12, h[3] + .075, .22), .004)       # a tin hood
        g.box(M['tin'], (h[0] - .12, h[3] + .035, .21), (h[2] + .12, h[3] + .075, .22), .003)
        for u in (h[0] - .02, h[2] + .02):
            g.beam(M['iron'], (u, h[3] - .06, .04), (u, h[3] + .06, .20), .012, .012)
    window(g, M, *K, pane='haze', set_=.06, frame='alu'); window(g, M, *S, pane='pane', set_=.06, frame='alu')
    dress(g, M, A2, 'curtain4', -1); dress(g, M, B2, 'curtain2', 1, ('pot',)); dress(g, M, A3, 'curtain3', 1, ('green', 'jar', 'pot')); dress(g, M, B3, 'curtain', -1, ('pot', 'ceramic'))
    dress(g, M, K, 'curtain', 1, ('jar', 'green', 'jar'))
    for h in (K, S):                                       # steel grilles
        a, c, b, d = h; n = round((b - a) / .10)
        for z in (c + .06, (c + d) / 2, d - .06):
            g.box(M['alu'], (a - .05, z - .010, .045), (b + .05, z + .010, .057), .002)
        for i in range(n + 1):
            u = a + (b - a) * i / n; g.box(M['alu'], (u - .007, c - .03, .055), (u + .007, d + .03, .069), .002)
        for u in (a - .05, b + .05):
            for z in (c + .06, d - .06):
                g.box(M['alu'], (u - .012, z - .012, 0), (u + .012, z + .012, .057), .002)
    for h in H_:
        if h is not D:
            g.run(M['stain'], h[0] - .12, h[0] + .08, h[1] - .05, .9, .036 if h[1] > 3.3 else .0015); g.run(M['stain'], h[2] - .08, h[2] + .12, h[1] - .05, .8, .036 if h[1] > 3.3 else .0015)
    for a in (.2, 1.5, 3.3, 5.0):
        g.run(M['stain'], a, a + .6, 3.24, .6); g.run(M['stain'], a + .2, a + .7, 7.86, .5, .036); g.run(M['stain'], a, a + .5, 8.74, .55)
    # the service door, its step, awning and lamp
    door(g, M, *D, m='doorgreen'); g.box(M['concrete'], (D[0] - .12, .0, 0), (D[2] + .12, G0 + .02, .42), .012)
    awning_small(g, M, D[0] - .08, D[2] + .08, 2.86, .62, .30)
    lu, lv = D[2] + .26, 2.30
    g.cyl(M['iron'], (lu, lv, 0), (lu, lv, .018), .05, seg=18); g.tube(M['iron'], bend([(lu, lv, .01), (lu, lv + .10, .10), (lu, lv + .06, .20)], .06), .009, 8)
    g.at(lu, lv - .02, .20, rx=-math.pi / 2)
    g.lathe(M['green'], [[(.02, .09), (.035, .06), (.12, 0)], ['e', (.12, 0), (.122, -.008)], [(.122, -.008), (.03, .05)]], None, 24); g.pop()
    g.ball(M['warm'], (lu, lv - .02, .20), .042, 16, 8)
    # kitchen duct up the wall, meters, conduits
    du = 2.96
    g.box(M['galv'], (du - .13, 2.30, 0), (du + .13, 2.62, .24), .01)
    g.tube(M['galv'], bend([(du, 2.55, .14), (du, 9.35, .14)], .1), .085, 22)
    for z in (3.0, 3.9, 4.8, 5.7, 6.6, 7.5, 8.4, 9.2):
        g.cyl(M['galv'], (du, z - .018, .14), (du, z + .018, .14), .094, seg=22); g.box(M['galv'], (du - .012, z - .012, 0), (du + .012, z + .012, .07), .002)
    g.cyl(M['galv'], (du, 9.35, .14), (du, 9.42, .14), .10, seg=22); g.cyl(M['galv'], (du, 9.47, .14), (du, 9.56, .14), .17, .02, 22)
    for a in (0, 2.09, 4.19):
        g.cyl(M['galv'], (du + .08 * math.cos(a), 9.41, .14 + .08 * math.sin(a)), (du + .08 * math.cos(a), 9.49, .14 + .08 * math.sin(a)), .006, seg=6)
    for i in range(2):                                     # electricity meters
        u = 4.46 + i * .30
        g.box(M['concrete'], (u - .02, 1.52, 0), (u + .24, 1.98, .025), .004); g.box(M['white'], (u, 1.55, .025), (u + .22, 1.90, .12), .012)
        g.cyl(M['pane'], (u + .11, 1.77, .118), (u + .11, 1.77, .155), .08, seg=26, bev=.012); g.cyl(M['paper'], (u + .11, 1.77, .119), (u + .11, 1.77, .124), .074, seg=26)
        g.box(M['ink'], (u + .06, 1.775, .124), (u + .16, 1.80, .127), .001); g.cyl(M['alu'], (u + .11, 1.74, .126), (u + .11, 1.74, .129), .04, seg=20)
        g.box(M['iron'], (u + .05, 1.57, .12), (u + .17, 1.63, .126), .002)
        g.tube(M['pipe'], bend([(u + .11, 1.90, .06), (u + .11, 3.18, .06)], .03), .016, 12)
        for z in (2.15, 2.7):
            clamp(g, M['galv'], u + .11, z, .06, .016)
    g.box(M['white'], (4.52, .78, 0), (4.94, 1.36, .15), .012); g.box(M['alu'], (4.56, .82, .15), (4.90, 1.32, .156), .004); g.cyl(M['iron'], (4.87, 1.05, .155), (4.87, 1.05, .168), .014, seg=12)
    g.box(M['yellow'], (4.64, 1.12, .156), (4.78, 1.24, .158), .0005)
    g.tube(M['pipe'], [(4.73, 1.36, .06), (4.73, 1.52, .06)], .016, 10); g.tube(M['pipe'], [(4.73, .78, .06), (4.73, .15, .06)], .02, 10)
    # condensers: one on the ground, two on brackets, their lagged pipes
    condenser(g, M, 1.72, .30, .10)
    for u in (1.76, 2.34):
        g.box(M['concrete'], (u, G0 - .1, .08), (u + .14, .30, .42), .01)
    for v, uu in ((5.30, 2.35),):
        condenser(g, M, uu, v, .10)
        for s in (.12, .60):
            g.box(M['galv'], (uu + s, v - .02, .0), (uu + s + .04, v, .42), .003); g.beam(M['galv'], (uu + s + .02, v - .28, .02), (uu + s + .02, v - .02, .38), .03, .012)
            g.box(M['galv'], (uu + s, v - .36, 0), (uu + s + .04, v, .012), .002)
    lagged(g, M, [(2.42, .62, .24), (2.56, .62, .24), (2.56, .62, .06), (2.56, 3.05, .06), (2.56, 3.05, -.05)])
    lagged(g, M, [(3.10, 5.62, .24), (3.26, 5.62, .24), (3.26, 5.62, .09), (3.26, 5.98, .09), (3.26, 5.98, -.05)])
    # two gas cylinders on their stand, chained
    for i in range(2):
        u = 3.42 + i * .36
        g.at(u, .17, .24, rx=-math.pi / 2)
        g.lathe(M['galv'], [[(0, 0), (.14, .0)], [(.155, .02), (.158, .10), (.158, .86), (.14, .96), (.08, 1.02), (.045, 1.04)], [(.05, 1.04), (.05, 1.08)], [(.05, 1.08), (0, 1.08)]], None, 28)
        g.lathe(M['galv'], [[(.095, 1.0), (.095, 1.16)], [(.095, 1.16), (.088, 1.16)], [(.088, 1.16), (.088, 1.0)]], None, 24, arc=(.5, 5.8))
        g.cyl(M['brass'], (0, 0, 1.08), (0, 0, 1.13), .018, seg=12); g.cyl(M['red'], (0, 0, 1.13), (0, 0, 1.15), .035, seg=16); g.pop()
        g.at(u, .80, .40); g.text(M['red'], 'LPガス', .07, .001); g.pop()
        g.tube(M['rubber'], bend([(u, 1.27, .24), (u + .1, 1.32, .18), (3.64, 1.45, .08)], .05), .008, 8)
    g.box(M['iron'], (3.52, 1.41, 0), (3.72, 1.53, .09), .008); g.box(M['concrete'], (3.20, .05, .04), (4.00, .17, .46), .01)
    g.tube(M['galv'], [(3.2 + .8 * i / 14, .82 - .03 * math.sin(math.pi * i / 14), .245 + .16 * abs(math.sin(2 * math.pi * i / 14)) ** .5) for i in range(15)], .006, 6)
    g.tube(M['yellow'], bend([(3.72, 1.47, .05), (4.18, 1.47, .05), (4.18, 2.9, .05), (4.18, 2.9, -.05)], .04), .011, 10)
    # the far corner's pipe, cables, a tap and its bucket, crates, a bin
    pu = Wd - .22
    g.tube(M['pipe'], bend([(pu, 8.12, .02), (pu, 8.05, .11), (pu, 7.9, .075), (pu, .55, .062), (pu, .30, .062), (pu, .2, .16)], .08), .036, 16)
    for z in (1.0, 2.3, 4.0, 5.6, 7.1):
        clamp(g, M['galv'], pu, z, .062, .036)
    for k in range(3):
        g.tube(M['rubber'], [(Wd * i / 24, 3.17 - .012 * k - .012 * abs(math.sin(i * .9 + k)), .02 + .01 * k) for i in range(25)], .005, 6)
    for z in (4.42, 6.65):
        vent(g, M, .45, z, .06)
    vent(g, M, 2.66, 2.32 + .1, .05)
    g.pop()
    # props on the alley's ground, in world places
    crate(g, M, 6.05, 18.72, G0, 'blueplas'); crate(g, M, 6.07, 18.73, G0 + .30, 'yellow', .06); crate(g, M, 5.55, 18.70, G0, 'red', -.05)
    pot(g, M, (5.12, 18.62, G0), .12, .2, 'leaf2', 110); pot(g, M, (4.86, 18.58, G0), .09, .15, 'leaf', 80, 'navycup', 22)
    light(L, 'b_alley', 'POINT', (X1 - lu, Y1 + .26, 2.16), 210, (255, 196, 120), .05)


def crate(g, M, x, y, z, m, rz=0.0):
    """A slatted drinks crate with bottles in it."""
    g.at(x, y, z, rz=rz); w, d, h = .22, .17, .28; c = M[m]
    g.box(c, (-w, -d, 0), (w, d, .02), .003)
    for zz in (.03, .115, .20, .25):
        hh = .05 if zz < .2 else .03
        for s in (-1, 1):
            g.box(c, (-w, s * d - .008, zz), (w, s * d + .008, zz + hh), .003); g.box(c, (s * w - .008, -d, zz), (s * w + .008, d, zz + hh), .003)
    for sx in (-1, 0, 1):
        for sy in (-1, 1):
            g.box(c, (sx * w - .014, sy * d - .012, 0), (sx * w + .014, sy * d + .012, h), .003)
    for i in range(4):
        for j in range(3):
            p = (-w + .055 + i * .11, -d + .06 + j * .11, .02)
            g.at(*p); g.lathe(M['green' if (i + j) % 3 else 'darkz'], [[(0, 0), (.034, 0)], [(.034, 0), (.036, .15), (.014, .22), (.014, .28)], [(.017, .28), (.017, .295), (0, .295)]], None, 10); g.pop()
    g.pop()


def back(g, M, L):
    Wd = Y1 - Y0; yy = lambda y: y - Y0
    D1 = (yy(17.05), G0, yy(17.95), 2.2); D2 = (yy(16.42), 3.20, yy(17.22), 5.14); D3 = (yy(13.14), 5.42, yy(13.94), 7.40)
    K1 = (yy(15.2), 1.25, yy(16.4), 2.15); Wa = (yy(14.2), 3.95, yy(15.5), 4.95); Wb = (yy(15.3), 6.05, yy(16.9), 7.25)
    H_ = [D1, D2, D3, K1, Wa, Wb]
    g.wall(X1, Y0, 0, '+x')
    wall(g, M['plaster'], 0, Wd, G0, TOP, H_, **rooms_paint(M))
    grow = lambda h, e: (h[0] - e, h[1] - e, h[2] + e, h[3] + e)
    corrugated(g, M['corr'], .08, Wd - .08, 3.42, 7.86, [grow(h, .055) for h in (D2, D3, Wa, Wb)])
    g.box(M['concrete'], (0, G0, -.02), (D1[0], .34, .024), .008); g.box(M['concrete'], (D1[2], G0, -.02), (Wd, .34, .024), .008)
    for u in (0, Wd - .08):
        g.box(M['trim'], (u, 3.40, 0), (u + .08, 7.87, .045), .005)
    for z0, z1, p in ((3.25, 3.40, .05), (7.87, 8.05, .06)):
        g.box(M['trim'], (0, z0 + .03, -.01), (Wd, z1, p), .010); g.box(M['trim'], (0, z1 - .03, -.01), (Wd, z1 + .012, p + .022), .006)
    for i in range(5):
        a, b = Wd * i / 5, Wd * (i + 1) / 5
        g.box(M['tin'], (a + .002, TOP - .012, -.25), (b - .002, TOP + .022, .045), .005, jit=.001); g.box(M['tin'], (a + .002, TOP - .085, .03), (b - .002, TOP, .043), .004)
        g.box(M['tin'], (b - .014, TOP - .09, -.25), (b + .014, TOP + .032, .052), .004)
    for h in (D2, D3, Wa, Wb):
        e = .055
        for p, q in (((h[0] - e, h[1] - e), (h[0], h[3] + e)), ((h[2], h[1] - e), (h[2] + e, h[3] + e)), ((h[0], h[3]), (h[2], h[3] + e)), ((h[0], h[1] - e), (h[2], h[1]))):
            g.box(M['trim'], (*p, 0), (*q, .046), .005)
    window(g, M, *K1, pane='haze', set_=.06, frame='alu'); window(g, M, *Wa, pane='haze', set_=.06); window(g, M, *Wb, set_=.06, lining='oakz')
    dress(g, M, Wb, 'curtain3', -1, ('pot', 'jar', 'green', 'pot')); dress(g, M, Wa, 'curtain4', 1, ('ceramic', 'blueplas', 'pot')); dress(g, M, K1, 'curtain', -1, ('jar', 'green', 'red'))
    door(g, M, *D1, m='tin'); door(g, M, *D2, m='doorred', knob=-1); door(g, M, *D3, m='doorgreen')
    g.box(M['concrete'], (D1[0] - .1, 0, 0), (D1[2] + .1, G0 + .02, .5), .012)
    a, c, b, d = K1
    for i in range(13):
        u = a + (b - a) * i / 12; g.box(M['alu'], (u - .007, c - .03, .055), (u + .007, d + .03, .069), .002)
    for z in (c + .05, d - .05):
        g.box(M['alu'], (a - .04, z - .01, .0), (b + .04, z + .01, .057), .002)
    for h in (D2, D3, Wa, Wb, K1):
        g.run(M['stain'], h[0] - .1, h[0] + .1, h[1] - .05, .8, .030 if h[1] > 3.3 else .0015); g.run(M['stain'], h[2] - .1, h[2] + .1, h[1] - .05, .7, .030 if h[1] > 3.3 else .0015)
    for a in (.3, 1.7, 3.0, 4.6):
        g.run(M['stain'], a, a + .6, 3.24, .7); g.run(M['ruststain'], a + .3, a + .7, 7.80, .6, .030); g.run(M['stain'], a, a + .5, 8.74, .55)
    # the gutter's pipe, vents, a tap over a sink
    u = Wd - .16
    g.tube(M['pipe'], bend([(u, 8.1, .02), (u, 8.05, .11), (u, 7.9, .075), (u, .3, .062), (u, .2, .16)], .08), .036, 16)
    for z in (1.0, 2.3, 4.0, 5.6, 7.1):
        clamp(g, M['galv'], u, z, .062, .036)
    vent(g, M, yy(16.75), 2.55, .07); vent(g, M, yy(14.9), 5.2, .055); vent(g, M, yy(14.6), 7.35, .055)
    g.tube(M['pipe'], bend([(yy(14.75), .15, .05), (yy(14.75), 1.0, .05)], .03), .014, 10)
    g.tube(M['brass'], bend([(yy(14.75), .98, .05), (yy(14.75), .98, .15), (yy(14.75), .92, .16)], .03), .012, 10); g.cyl(M['brass'], (yy(14.75), 1.0, .09), (yy(14.75), 1.03, .09), .025, seg=8)
    for dd, w in ((D1, 1), (D2, -1), (D3, 1)):               # a lamp by each door
        lu = dd[2] + .22 if w > 0 else dd[0] - .2; lv = dd[1] + 1.72
        g.box(M['iron'], (lu - .05, lv - .09, 0), (lu + .05, lv + .09, .02), .006); g.box(M['warm'], (lu - .038, lv - .075, .02), (lu + .038, lv + .075, .075), .014)
        g.box(M['iron'], (lu - .048, lv + .07, .0), (lu + .048, lv + .09, .09), .006); g.box(M['iron'], (lu - .048, lv - .09, .0), (lu + .048, lv - .072, .085), .006)
        for k in (-.02, .02):
            g.box(M['iron'], (lu + k - .003, lv - .08, .07), (lu + k + .003, lv + .08, .082), .001)
        light(L, 'b_back', 'POINT', (X1 + .20, Y0 + lu, lv), 85, (255, 196, 120), .05)
    g.pop()
    stair(g, M)
    crate(g, M, 10.95, 15.65, G0, 'red', 1.57); crate(g, M, 10.96, 15.66, G0 + .30, 'yellow', 1.52)
    pot(g, M, (10.86, 18.18, G0), .13, .22, 'leaf', 130)


def stair(g, M):
    """The steel stair behind: up along the wall to the first floor, back outside it to the second."""
    R_ = g.rnd; I = M['iron']; xa, xb, xc, xd = 10.80, 11.52, 11.60, 12.32

    def flight(x0, x1, y0, z0, y1, z1, n):
        for x in (x0, x1):
            g.beam(I, (x, y0, z0 + .02), (x, y1, z1 - .08), .022, .20, bev=.004)
        for i in range(n):
            t = (i + .5) / n; y = y0 + (y1 - y0) * t; z = z0 + (z1 - z0) * (i + 1) / n; d = abs(y1 - y0) / n * .52
            g.box(M['galv'], (x0 + .012, y - d, z - .022), (x1 - .012, y + d, z), .003, jit=.001)
            g.box(I, (x0 + .012, y - d if y1 > y0 else y + d - .006, z - .04), (x1 - .012, y - d + .006 if y1 > y0 else y + d, z), .001)
            for k in range(7):                               # studs of the tread plate
                g.cyl(M['galv'], (x0 + .08 + k * (x1 - x0 - .16) / 6, y, z - .001), (x0 + .08 + k * (x1 - x0 - .16) / 6, y, z + .004), .012, seg=6, bev=.001)

    def rail(p, q, post=True, bars=True):
        p, q = Vector(p), Vector(q); L = (q - p).length; up = Vector((0, 0, 1))
        for h, r in ((1.02, .019), (.56, .010), (.12, .010)):
            g.tube(I, [p + up * h, q + up * h], r, 10)
        n = max(1, round(L / .9))
        for i in range(n + 1):
            c = p.lerp(q, i / n); g.box(I, (c.x - .015, c.y - .015, c.z - .06), (c.x + .015, c.y + .015, c.z + 1.02), .003)
        n = max(1, round(L / .13))
        for i in range(1, n):
            c = p.lerp(q, i / n); g.tube(I, [c + up * .12, c + up * .56], .006, 6)
    y0, ya, yb = 12.98, 16.10, 17.30
    flight(xa, xb, y0, G0, ya, 3.20, 15)
    g.box(I, (10.66, ya, 3.04), (xd, yb, 3.16), .006); g.box(M['galv'], (10.64, ya, 3.16), (xd + .02, yb, 3.20), .005)
    flight(xc, xd, ya, 3.20, 13.90, 5.42, 11)
    g.box(I, (10.66, 12.94, 5.26), (xd, 13.90, 5.38), .006); g.box(M['galv'], (10.64, 12.93, 5.38), (xd + .02, 13.90, 5.42), .005)
    rail((xb, y0, G0), (xb, ya, 3.20)); rail((xa, y0 + .5, G0 + .49), (xa, ya - .1, 3.1))
    rail((xd, ya, 3.20), (xd, 13.90, 5.42)); rail((xc, ya, 3.20), (xc, 13.90, 5.42))
    rail((xd, ya, 3.20), (xd, yb, 3.20)); rail((10.72, yb, 3.20), (xd, yb, 3.20))
    rail((xd, 12.97, 5.42), (xd, 13.90, 5.42)); rail((10.72, 12.97, 5.42), (xd, 12.97, 5.42)); rail((10.72, 13.87, 5.42), (xc, 13.87, 5.42))
    for x, y, z in ((xd, yb, 3.04), (xd, ya, 3.04), (10.72, yb, 3.04), (xd, 12.97, 5.26), (xd, 13.87, 5.26), (xc - .06, 12.97, 5.26)):
        g.box(I, (x - .04, y - .04, G0), (x + .04, y + .04, z), .006); g.box(M['concrete'], (x - .13, y - .13, 0), (x + .13, y + .13, G0 + .05), .012)
        g.box(I, (x - .08, y - .08, G0 + .05), (x + .08, y + .08, G0 + .062), .003)
        for a in (-1, 1):
            for b in (-1, 1):
                g.cyl(M['galv'], (x + a * .06, y + b * .06, G0 + .06), (x + a * .06, y + b * .06, G0 + .085), .009, seg=6)
    g.beam(I, (xd, yb, .4), (xd, ya, 2.9), .012, .04); g.beam(I, (xd, ya, .4), (xd, yb, 2.9), .012, .04)
    for z0_, z1_ in ((.4, 2.75), (2.85, 5.12)):              # the high landing's four legs, tied and crossed
        for y_ in (12.97, 13.87):
            g.beam(I, (xc - .06, y_, z1_ + .05), (xd, y_, z1_ + .05), .030, .05)
        g.beam(I, (xd + .006, 12.97, z0_), (xd + .006, 13.87, z1_), .010, .038); g.beam(I, (xd - .008, 13.87, z0_), (xd - .008, 12.97, z1_), .010, .038)
        g.beam(I, (xc - .06, 12.965, z0_), (xd, 12.965, z1_), .010, .038); g.beam(I, (xd, 12.985, z0_), (xc - .06, 12.985, z1_), .010, .038); g.beam(I, (xd, 12.97, z1_ + .05), (xd, 13.87, z1_ + .05), .030, .05)
        g.cyl(M['rust'], (xd + .012, 13.42, (z0_ + z1_) / 2), (xd + .020, 13.42, (z0_ + z1_) / 2), .030, seg=14, bev=.002)
    for y_, z_ in ((12.98, 5.26), (13.42, 5.26), (13.87, 5.26), (16.14, 3.04), (16.70, 3.04), (17.27, 3.04)):      # brackets to the wall, each on its bolted plate
        g.beam(I, (X1 + .03, y_, z_ - .50), (X1 + .52, y_, z_ - .01), .035, .035, bev=.003); g.box(I, (X1, y_ - .06, z_ - .62), (X1 + .034, y_ + .06, z_ - .02), .003); g.box(I, (X1 + .02, y_ - .025, z_ - .05), (xd, y_ + .025, z_), .003)
        for v_ in (-.57, -.38, -.12):
            for s_ in (-1, 1):
                g.cyl(M['rust'], (X1 + .034, y_ + s_ * .038, z_ + v_), (X1 + .046, y_ + s_ * .038, z_ + v_), .010, seg=6, bev=.001)
    for x, y, z in ((xd, yb, 3.04), (xd, ya, 3.04), (10.72, yb, 3.04), (xd, 12.97, 5.26), (xd, 13.87, 5.26), (xc - .06, 12.97, 5.26)):      # gussets at the head, rust at the foot
        for d_ in (-1, 1):
            g.beam(I, (x, y + d_ * .03, z - .22), (x, y + d_ * .20, z - .01), .012, .05)
        g.box(M['rust'], (x - .0425, y - .0425, G0 + .062), (x + .0425, y + .0425, G0 + .062 + R_.uniform(.05, .16)), .004)
    pot(g, M, (12.1, 17.1, 3.2), .1, .17, 'leaf2', 90); pot(g, M, (12.1, 13.1, 5.42), .09, .15, 'leaf', 70, 'navycup', 18)


def chips(g, M, spots, w=.0012):
    """Places where the paint and the skin of the render have gone: a paler, rough scab in a dark lip."""
    R = g.rnd
    for u, v, r in spots:
        n = 13; q = [(r * R.uniform(.6, 1.1) * math.cos(6.283 * i / n), r * R.uniform(.7, 1.5) * math.sin(6.283 * i / n)) for i in range(n)]
        g.prism(M['iron'], [(u + a * 1.12, v + b * 1.10 - r * .06) for a, b in q], w - .001, w, 0); g.prism(M['trim'], [(u + a, v + b) for a, b in q], w, w + .0012, .0006)


def ragged(g, m, u0, v0, u1, v1, depth, w):
    """The torn edge of a render round a hole (u0, v0, u1, v1): teeth of it left standing over the hole."""
    R = g.rnd
    for lay_, ((ax, bx), (nx, ny)) in enumerate(((((u0, v0), (u1, v0)), (0, 1)), (((u1, v0), (u1, v1)), (-1, 0)), (((u1, v1), (u0, v1)), (0, -1)), (((u0, v1), (u0, v0)), (1, 0)))):
        L = math.hypot(bx[0] - ax[0], bx[1] - ax[1]); n = max(3, int(L / .07)); pts = []
        for i in range(n + 1):
            t = i / n; d = depth * (.35 + .65 * R.random()) * (1 + .7 * math.sin(t * 7 + ax[0]))
            pts.append((ax[0] + (bx[0] - ax[0]) * t + nx * abs(d), ax[1] + (bx[1] - ax[1]) * t + ny * abs(d)))
        for i in range(n):
            t0, t1 = i / n, (i + 1) / n
            q0 = (ax[0] + (bx[0] - ax[0]) * t0 - nx * .02, ax[1] + (bx[1] - ax[1]) * t0 - ny * .02); q1 = (ax[0] + (bx[0] - ax[0]) * t1 - nx * .02, ax[1] + (bx[1] - ax[1]) * t1 - ny * .02)
            g.prism(m, [q0, q1, pts[i + 1], pts[i]], -.03, w - .0009 * lay_, .0, .5)
    if depth:
        for cu, cv, sx, sy in ((u0, v0, 1, 1), (u1, v0, -1, 1), (u1, v1, -1, -1), (u0, v1, 1, -1)):      # the corners never square
            k = R.uniform(.16, .30); h = R.uniform(.12, .24); g.prism(m, [(cu - sx * .02, cv - sy * .02), (cu + sx * k, cv - sy * .02), (cu + sx * k * .8, cv + sy * h * .22), (cu + sx * k * .42, cv + sy * h * .42), (cu + sx * k * .25, cv + sy * h * .85), (cu - sx * .02, cv + sy * h)], -.034, w - .0045, .0, .5)


def party(g, M):
    """The side on the neighbour: rough mortar, its light wells each their own, the ghost of an older roof against it, blocks bared low."""
    g.wall(X0, Y0, 0, '-y'); Wd = X1 - X0
    A, B, C_, E, G_ = (1.35, 3.95, 2.15, 4.95), (4.05, 4.15, 4.55, 4.75), (1.6, 6.25, 2.3, 7.2), (3.75, 6.3, 4.85, 7.05), (4.35, 1.5, 5.05, 2.15)
    bare = ((.62, .42, 2.05, 1.50), (3.05, 5.62, 3.08, 5.65))
    H_ = [A, B, C_, E, G_]
    wall(g, M['party'], 0, Wd, G0, TOP, H_ + list(bare), **rooms_paint(M))
    for (a, c, b, d) in bare:                                # hollow blocks laid in mortar, the render gone from them
        g.box(M['concrete'], (a - .03, c - .03, -T), (b + .03, d + .03, -.078), 0); v, row = c - .02, 0
        while v < d:
            u = a - .02 - (.195 if row % 2 else 0)
            while u < b:
                p, q = max(u, a - .02), min(u + .385, b + .02)
                if q - p > .03:
                    g.box(M['block'], (p, v, -.15), (q, min(v + .185, d + .02), -.062), .010, jit=.0015)
                u += .395
            v += .195; row += 1
        ragged(g, M['party2' if c < 2 else 'party'], a, c, b, d, .085 if b - a > .5 else .0, .0036 if b - a > .5 else -.0006)
    for h, fr in ((A, 'alu'), (C_, 'frame'), (E, 'alu')):
        window(g, M, *h, pane='haze', set_=.09, frame=fr, sill=True)
    window(g, M, *B, pane='haze', set_=.09, frame='alu', panes=1); window(g, M, *G_, pane='haze', set_=.09, frame='frame', bars=1)
    dress(g, M, A, 'curtain2', 1, ('pot',)); dress(g, M, C_, 'curtain3', -1, ('pot', 'green')); dress(g, M, E, 'curtain', 1, ('jar', 'ceramic', 'pot')); dress(g, M, G_, 'curtain4', -1, ('jar', 'green'))
    for h in (A, G_, B):                                     # bars before three of them
        a, c, b, d = h; n = round((b - a) / .11)
        for i in range(n):
            u = a + (b - a) * (i + .5) / n; g.cyl(M['iron'], (u, c, -.02), (u, d, -.02), .007, seg=8)
    a, c, b, d = E                                           # a tin shutter half down over the fourth
    for k in range(9):
        z = d - .02 - k * .055; g.box(M['tin'], (a + .02, z - .052, -.055), (b - .02, z, -.040), .004)
    g.box(M['alu'], (a - .02, d, -.02), (b + .02, d + .10, .05), .008)
    for h in H_:
        g.run(M['stain'], h[0] - .1, h[0] + .1, h[1] - .05, 1.0); g.run(M['stain'], h[2] - .1, h[2] + .1, h[1] - .05, .9); g.run(M['ruststain'], h[0] + .1, h[2] - .1, h[1] - .05, .6)
    # the old neighbour, gone: under its roof's scar the wall keeps another render, paler; the scar's torn mortar, what is left of the flashing, sawn beams
    scar = lambda u: 3.80 - .165 * u
    n = 100; holes = [G_, bare[0]]
    for i in range(n):
        p, q = Wd * i / n, Wd * (i + 1) / n; spans = [(.40, None)]
        cut = sorted([(h[1] - (.06 if h is G_ else 0), h[3] + (.02 if h is G_ else 0)) for h in holes if h[0] - (.06 if h is G_ else 0) < (p + q) / 2 < h[2] + (.06 if h is G_ else 0)]); lo = .40
        for c0, c1 in cut + [(None, None)]:
            t0, t1 = (scar(p), scar(q)) if c0 is None else (c0, c0)
            g.add(M['party2'], [(p, lo, .004), (q, lo, .004), (q, t1, .004), (p, t0, .004)], [(0, 1, 2, 3)], pv=.5)
            lo = c1
    R = g.rnd; k = 74; e = [R.uniform(.02, .075) * (1 + .5 * math.sin(i * .5)) for i in range(k + 1)]; f = [R.uniform(.015, .06) for i in range(k + 1)]
    for i in range(k):
        p, q = Wd * i / k, Wd * (i + 1) / k
        if 44 < i < 49:
            continue
        g.prism(M['block2'], [(p, scar(p) - f[i]), (q, scar(q) - f[i + 1]), (q, scar(q) + e[i + 1]), (p, scar(p) + e[i])], -.002, .055 + .035 * R.random(), .010, .3 + .4 * R.random())
    for i in (0, 1, 3, 5):
        p, q = .02 + i * .92, .90 + i * .92
        g.prism(M['sheetold'], [(p, scar(p) + .02 + R.uniform(-.01, .02)), (q, scar(q) + .02), (q - .03, scar(q) + .15 + R.uniform(-.02, .02)), (p + .02, scar(p) + .16)], .050, .057 + .006 * (i % 2), .003); g.tube(M['sheetold'], [(p, scar(p) + .02, .058), ((p + q) / 2, scar((p + q) / 2) + .015, .076), (q, scar(q) + .02, .056)], .008, 6); g.run(M['ruststain'], p + .1, q - .1, scar((p + q) / 2) - .03, .5, .0055)
        for t in (.1, .5, .9):
            u = p + (q - p) * t; g.cyl(M['rust'], (u, scar(u) + .085, .018), (u, scar(u) + .085, .030), .010, seg=8)
    for u in (.55, 1.75, 2.95, 4.15, 5.35):
        v = scar(u) - .27; g.box(M['darkz'], (u, v, -.01), (u + .13, v + .17, .045), .006); g.prism(M['concrete'], [(u - .03, v - .03), (u + .16, v - .025), (u + .165, v + .20), (u - .035, v + .195)], .003, .010, .004); g.run(M['ruststain'], u - .01, u + .14, v - .02, .7, .0055)
    # a hole once, now under a sheet of corrugated steel
    g.at(2.62, 5.50, 0); corrugated(g, M['sheetold'], 0, .84, 0, .92, [], amp=.016); g.box(M['oakx'], (-.04, .92, 0), (.88, .97, .045), .006); g.box(M['oakx'], (-.04, -.05, 0), (.88, 0, .045), .006); g.pop(); g.run(M['ruststain'], 2.66, 3.42, 5.49, .9)
    # an old vent stack, a drain's trap, what grows and gathers at the foot of the wall
    g.tube(M['pipe'], bend([(.32, .30, .045), (.32, 3.35, .045), (.32, 3.35, -.02)], .05), .036, 16)
    for v in (.8, 1.7, 2.6):
        clamp(g, M['galv'], .32, v, .045, .036); g.run(M['ruststain'], .24, .40, v, .4, .0055)
    g.box(M['galv'], (2.55, 1.05, 0), (2.95, 1.55, .06), .008); g.box(M['iron'], (2.59, 1.09, .06), (2.91, 1.51, .066), .003); g.cyl(M['brass'], (2.86, 1.3, .066), (2.86, 1.3, .074), .012, seg=12); g.tube(M['pipe'], [(2.75, 1.05, .03), (2.75, .2, .03)], .018, 12)
    for i in range(26):
        u = R.uniform(.1, Wd - .1); g.push(Matrix.Translation((u, G0 - .005, .045)) @ Matrix.Rotation(-math.pi / 2, 4, 'X')); leaves(g, M['leaf2' if i % 3 else 'leaf'], (0, 0, .02), .035, 9, .05, .8); g.pop()
    # a cable run on clips, a riser with its box, the courses, the pipe, damp at the foot
    pts = [(.12, 7.6), (.12, 5.26), (3.70, 5.20), (5.7, 5.26), (5.7, 1.2)]
    g.tube(M['pipe'], bend([(u, v, .010) for u, v in pts], .06), .008, 8); g.tube(M['galv'], bend([(u + .022, v - .022, .010) for u, v in pts], .06), .005, 8)
    for (a0, b0), (a1, b1) in zip(pts, pts[1:]):
        L = math.hypot(a1 - a0, b1 - b0)
        for k in range(1, int(L / .4)):
            t = k * .4 / L; u, v = a0 + (a1 - a0) * t, b0 + (b1 - b0) * t; g.box(M['galv'], (u - .02, v - .02, 0), (u + .035, v + .012, .017), .003)
    g.box(M['galv'], (5.60, .95, 0), (5.84, 1.25, .09), .006); g.box(M['galv'], (5.61, .96, .09), (5.83, 1.24, .096), .002)
    for z, h in ((7.87, .12),):
        g.box(M['concrete'], (0, z, -.01), (Wd, z + h, .02), .008); g.run(M['stain'], .4, 1.3, z, .6); g.run(M['stain'], 2.4, 3.1, z, .9); g.run(M['stain'], 4.6, 5.5, z, .7)
    g.box(M['concrete'], (0, G0, -.02), (Wd, .4, .022), .008)
    for i in range(6):
        a, b = Wd * i / 6, Wd * (i + 1) / 6
        g.box(M['tin'], (a + .002, TOP - .012, -.25), (b - .002, TOP + .022, .03), .005, jit=.001); g.box(M['tin'], (a + .002, TOP - .085, .015), (b - .002, TOP, .028), .004); g.run(M['stain'], a, a + .6, TOP - .09, .5 + .1 * (i % 3))
    g.tube(M['pipe'], bend([(5.35, 8.2, -.02), (5.35, 8.2, .045), (5.35, .3, .045)], .05), .03, 14)
    for z in (1.0, 2.6, 4.4, 5.9, 7.4):
        clamp(g, M['galv'], 5.35, z, .045, .03); g.run(M['ruststain'], 5.28, 5.42, z, .35)
    for u, z, k in ((3.3, 2.35, .09), (.7, 6.9, .06), (3.2, 7.55, .08)):
        g.box(M['galv'], (u - k, z - k, 0), (u + k, z + k, .02), .005); g.run(M['stain'], u - k, u + k, z - k, .7, .0055)
        for i in range(5):
            g.box(M['rubber'], (u - k * .8, z - k * .72 + i * k * .33, .017), (u + k * .8, z - k * .55 + i * k * .33, .022), .001)
    g.pop()


# ----------------------------------------------------------------------------------------------------------------- the roof
def party_things(g, M, L):
    """What the years hung on the blind wall: a duct from the kitchen, cables in a bundle, a lamp over the passage, a rusted bracket or two."""
    g.wall(X0, Y0, 0, '-y'); u = .86
    for k in range(5):                                       # the duct: lengths with their beads, straps, an elbow out of the wall, a hat above
        z0 = 2.42 + k * 1.02; g.box(M['galv'], (u - .13, z0, .05), (u + .13, z0 + 1.012, .27), .008, jit=.001); g.box(M['galv'], (u - .142, z0 + .985, .040), (u + .142, z0 + 1.030, .282), .004)
        g.box(M['iron'], (u - .17, z0 + .45, .0), (u + .17, z0 + .48, .006), .002); g.box(M['iron'], (u - .140, z0 + .45, .0), (u - .131, z0 + .48, .28), .001); g.box(M['iron'], (u + .131, z0 + .45, .0), (u + .140, z0 + .48, .28), .001); g.run(M['ruststain'], u - .18, u - .08, z0 + .44, .5, .0030); g.run(M['ruststain'], u + .09, u + .19, z0 + .44, .4, .0030)
    g.box(M['galv'], (u - .14, 2.20, -.02), (u + .14, 2.44, .28), .010); g.box(M['galv'], (u - .17, 7.55, .03), (u + .17, 7.60, .33), .004)
    for i in range(4):
        g.box(M['rubber'], (u - .10, 2.235 + i * .045, .279), (u + .10, 2.258 + i * .045, .2815), .001)
    for j in range(4):                                       # cables, sagging from hook to hook
        q = [(.35 + 4.85 * i / 60, 5.72 - .018 * j - (.05 + .012 * j) * abs(math.sin(math.pi * i / 12)), .062 + .010 * (j % 2)) for i in range(61)]; g.tube(M[('rubber', 'rubber', 'iron', 'pipe')[j]], q, .0075 - .001 * (j % 2), 7)
    for i in range(6):
        g.box(M['rust'], (.34 + .97 * i, 5.64, 0), (.37 + .97 * i, 5.76, .085), .003)
    lu, lv = 2.75, 2.95; g.cyl(M['iron'], (lu, lv, 0), (lu, lv, .02), .055, seg=20, bev=.003); g.tube(M['iron'], bend([(lu, lv, .01), (lu, lv + .10, .14), (lu, lv + .06, .30), (lu, lv - .02, .32)], .05), .011, 10)
    g.push(Matrix.Translation((lu, lv - .02, .32)) @ Matrix.Rotation(math.pi / 2, 4, 'X')); g.lathe(M['doorgreen'], [[(.02, -.06), (.05, -.03), (.13, .05)], [(.127, .05), (.045, -.025)]], None, 28); g.ball(M['warm'], (0, 0, .025), .034, 16, 10); g.pop(); g.run(M['ruststain'], lu - .05, lu + .05, lv - .05, .5)
    for u_, v_, h_ in ((1.05, 3.4, 1.0), (3.3, 6.1, .9), (4.55, 4.05, .8), (2.0, 7.7, 1.1), (4.9, 7.8, .9)):
        g.run(M['stain'], u_, u_ + .22, v_, h_)
    g.pop(); light(L, 'b_plot', 'POINT', (X0 + lu, Y0 - .40, lv - .13), 120, (255, 194, 122), .05)


def roof(g, M, L):
    xi0, xi1, yi0, yi1 = X0 + T, X1 - T, Y0 + T, Y1 - T
    g.box(M['roofing'], (X0 + .02, Y0 + .02, CE[2]), (X1 - .02, Y1 - .02, DECK), 0)
    n = n_s = 5                                              # sheets of roofing with lapped seams
    for i in range(n):
        a, b = xi0 + (xi1 - xi0) * i / n, xi0 + (xi1 - xi0) * (i + 1) / n
        g.box(M['roofing'], (a, yi0, DECK), (b + .06 if i < n - 1 else b, yi1, DECK + .010 + .004 * (i % 2)), .003)
    for a, b in (((xi0, yi0), (xi1, yi0 + .07)), ((xi0, yi1 - .07), (xi1, yi1)), ((xi0, yi0), (xi0 + .07, yi1)), ((xi1 - .07, yi0), (xi1, yi1))):
        g.box(M['roofing'], (*a, DECK), (*b, DECK + .09), .03)
    # the stair house, its roof sloping back: standing seams, a fascia, gutter, a door, a window
    px0, px1, py0, py1, zt, sl = 5.42, 8.15, 15.60, 17.58, 10.36, .20
    zat = lambda x: zt - (x - px0) * sl
    S = lambda y, s: [(px0, y, DECK), (px1, y, DECK), (px1, y, zat(px1)), (px0, y, zat(px0))]
    m = M['plaster']
    dx0, dx1, dz0, dz1 = px0 + .55, px0 + 1.32, DECK + .16, 10.10
    for mt, e_ in ((m, 0), (M['wallcream'], .07)):           # the outer skin, the inner one
        x0_, x1_, y0_, y1_ = px0 + e_, px1 - e_, py0 + e_, py1 - e_; lid = .0 if not e_ else .03
        Q = lambda xa, xb, za, zb, y: [(xa, y, za), (xb, y, za), (xb, y, (zat(xb) - lid) if zb is None else zb), (xa, y, (zat(xa) - lid) if zb is None else zb)]
        for xa, xb, za, zb in ((x0_, dx0, DECK, None), (dx1, x1_, DECK, None), (dx0, dx1, DECK, dz0), (dx0, dx1, dz1, None)):
            g.add(mt, Q(xa, xb, za, zb, y0_), [(0, 1, 2, 3) if not e_ else (3, 2, 1, 0)])
        g.add(mt, Q(x0_, x1_, DECK, None, y1_), [(3, 2, 1, 0) if not e_ else (0, 1, 2, 3)])
        g.add(mt, [(x0_, y0_, DECK), (x0_, y1_, DECK), (x0_, y1_, zat(x0_) - lid), (x0_, y0_, zat(x0_) - lid)], [(3, 2, 1, 0) if not e_ else (0, 1, 2, 3)])
        for ya_, yb_, za, zb in ((y0_, py0 + .6, DECK, None), (py0 + 1.4, y1_, DECK, None), (py0 + .6, py0 + 1.4, DECK, 8.95), (py0 + .6, py0 + 1.4, 9.55, None)):
            zt_ = zat(x1_) - lid if zb is None else zb; g.add(mt, [(x1_, ya_, za), (x1_, yb_, za), (x1_, yb_, zt_), (x1_, ya_, zt_)], [(0, 1, 2, 3) if not e_ else (3, 2, 1, 0)])
    for a_, b_ in (((dx0 - .03, py0 + .03, DECK), (dx0, py0 + .075, dz1)), ((dx1, py0 + .03, DECK), (dx1 + .03, py0 + .075, dz1)), ((dx0 - .03, py0 + .03, dz1), (dx1 + .03, py0 + .075, dz1 + .03)), ((px1 - .075, py0 + .57, 8.92), (px1 - .01, py0 + .60, 9.58)), ((px1 - .075, py0 + 1.40, 8.92), (px1 - .01, py0 + 1.43, 9.58)), ((px1 - .075, py0 + .57, 8.92), (px1 - .01, py0 + 1.43, 8.95)), ((px1 - .075, py0 + .57, 9.55), (px1 - .01, py0 + 1.43, 9.58))):
        g.box(M['oakz'], a_, b_, .003)
    for i in range(14):                                      # boards, the hatch over the stair with its ring, a ladder rail
        q_ = px0 + .07 + (px1 - px0 - .14) * i / 14; g.box(M['oaky'], (q_ + .001, py0 + .07, DECK + .004), (q_ + (px1 - px0 - .14) / 14 - .001, py1 - .07, DECK + .024), .002)
    g.box(M['darkx'], (6.55, 16.15, DECK + .024), (7.45, 16.95, DECK + .052), .005); g.tube(M['iron'], [(7.32 + .045 * math.cos(t), 16.55 + .045 * math.sin(t), DECK + .060) for t in (math.pi * k / 10 for k in range(20))], .006, 7, True)
    for y_ in (16.15, 16.95):
        g.tube(M['iron'], bend([(6.50, y_, DECK + .02), (6.50, y_, DECK + .85), (7.50, y_, DECK + .85), (7.50, y_, DECK + .02)], .08), .014, 9)
    for z_ in (.50, .95, 1.36):                              # shelves at the back: paint, jars, pots, a crate, a basket
        g.box(M['palex'], (px0 + .12, py1 - .42, DECK + z_), (px1 - .15, py1 - .08, DECK + z_ + .025), .004)
        for i in range(9):
            x_ = px0 + .28 + i * .27 + g.rnd.uniform(-.05, .05); k_ = g.rnd.choice((0, 1, 1, 2, 3, 3, 4)); q1 = g.rnd.uniform(.75, 1.25)
            if z_ > 1.2 and x_ > px1 - .7:
                continue
            if k_ == 0:
                g.cyl(M[g.rnd.choice(('red', 'yellow', 'blueplas', 'white', 'machine'))], (x_, py1 - .25, DECK + z_ + .025), (x_, py1 - .25, DECK + z_ + .025 + .15 * q1), .068 * q1, seg=22, bev=.005); g.cyl(M['alu'], (x_, py1 - .25, DECK + z_ + .025 + .15 * q1), (x_, py1 - .25, DECK + z_ + .032 + .15 * q1), .070 * q1, seg=22, bev=.002)
            elif k_ == 1:
                jar(g, M, (x_, py1 - .25, DECK + z_ + .025), .05, .16, 'pane', ('palez', 'darkz', 'leaf')[i % 3])
            elif k_ == 2:
                g.box(M[g.rnd.choice(('palex', 'casebox', 'beige'))], (x_ - .09 * q1, py1 - .36, DECK + z_ + .025), (x_ + .09 * q1, py1 - .14, DECK + z_ + .025 + .14 * q1), .006); g.box(M['paper'], (x_ - .04, py1 - .3615, DECK + z_ + .07), (x_ + .04, py1 - .360, DECK + z_ + .11), .0005)
            elif k_ == 3:
                for j in range(g.rnd.choice((1, 2, 3))):     # pots, one in another
                    g.lathe(M['terracotta'], [[(.056 * q1, 0), (.080 * q1, .12 * q1)], [(.086 * q1, .12 * q1), (.088 * q1, .15 * q1), (.076 * q1, .15 * q1)], [(.076 * q1, .15 * q1), (.050 * q1, .01)]], Matrix.Translation((x_, py1 - .25, DECK + z_ + .025 + .035 * j)), 24)
            else:                                            # a coil of rope
                g.tube(M['palez'], [(x_ + .075 * math.cos(t), py1 - .25 + .075 * math.sin(t), DECK + z_ + .036 + .0028 * t) for t in (q * math.pi / 10 for q in range(80))], .009, 7)
    for x_ in (px0 + .13, (px0 + px1) / 2, px1 - .16):
        g.box(M['palez'], (x_ - .02, py1 - .42, DECK + .02), (x_ + .02, py1 - .38, DECK + 1.39), .003)
    crate(g, M, px0 + .40, 16.55, DECK + .024, 'blueplas', .3); g.cyl(M['oakz'], (7.95, 15.85, DECK + .1), (8.02, 16.0, DECK + 1.35), .012, seg=10); g.lathe(M['palez'], [[(.02, .22), (.05, .16), (.10, 0), (0, .01)]], Matrix.Translation((7.945, 15.84, DECK + .03)), 14)
    hx, hy = 6.75, 16.45; hz = zat(hx) - .05; g.tube(M['rubber'], [(hx, hy, hz), (hx, hy, hz - .22)], .005, 6); g.cyl(M['iron'], (hx, hy, hz - .27), (hx, hy, hz - .21), .020, seg=14); g.ball(M['warm'], (hx, hy, hz - .305), .035, 18, 10)
    light(L, 'b_store', 'POINT', (hx, hy, hz - .40), 46, (255, 206, 140), .05)
    for (x, y) in ((px0, py0), (px0, py1), (px1, py0), (px1, py1)):
        g.box(M['trim'], (x - .012 if x == px0 else x - .08, y - .012 if y == py0 else y - .08, DECK), (x + .08 if x == px0 else x + .012, y + .08 if y == py0 else y + .012, zat(x) - .01), .005)
    for c, d in (((px0 - .03, py0 - .03), (px1 + .03, py0 + .06)), ((px0 - .03, py1 - .06), (px1 + .03, py1 + .03)), ((px0 - .03, py0 + .06), (px0 + .06, py1 - .06)), ((px1 - .06, py0 + .06), (px1 + .03, py1 - .06))):
        g.box(M['concrete'], (*c, DECK), (*d, DECK + .16), .012)
    ov = .05; k = 11; ya, yb = py0 - .02, py1 + .04
    a = math.atan(sl); LL = (px1 + .22 - (px0 - ov)) / math.cos(a)
    g.at(px0 - ov, 0, zat(px0 - ov) + .0, ry=a)
    g.box(M['trim'], (0, ya, 0), (LL, yb, .035), .004)
    for i in range(k):
        c, d = ya + (yb - ya) * i / k, ya + (yb - ya) * (i + 1) / k
        g.box(M['tin'], (-.01, c + .002, .035), (LL + .01, d - .002, .042), .002, jit=.0008); g.box(M['tin'], (-.012, d - .010, .035), (LL + .012, d + .010, .068), .004)
    g.box(M['tin'], (-.022, ya - .01, -.05), (-.010, yb + .01, .05), .003)
    for y in (ya, yb):
        g.box(M['tin'], (-.02, y - .012, -.05), (LL + .02, y + .012, .072), .004)
    g.pop()
    gx, gz = px1 + .24, zat(px1 + .22) - .03
    g.at(gx, 0, gz); g.push(Matrix.Rotation(-math.pi / 2, 4, 'X'))
    g.lathe(M['pipe'], [[(.05, ya - .02), (.05, yb + .02)], [(.046, yb + .02), (.046, ya - .02)]], None, 12, arc=(0, math.pi)); g.pop(); g.pop()
    g.tube(M['pipe'], bend([(gx, py1 - .1, gz - .04), (gx, py1 - .1, gz - .2), (px1 + .05, py1 - .1, gz - .4), (px1 + .05, py1 - .1, DECK + .1)], .06), .024, 12)
    g.wall(px0, py0, 0, '-y'); door(g, M, .55, DECK + .16, 1.32, 10.10, m='doorgreen', set_=-.045); vent(g, M, 1.85, 9.35, .06)
    g.box(M['concrete'], (.45, DECK, 0), (1.42, DECK + .14, .3), .01); g.pop()
    light(L, 'b_roof', 'POINT', (px0 + 1.62, py0 - .22, 9.72), 60, (255, 200, 130), .05)
    g.box(M['warm'], (px0 + 1.56, py0 - .10, 9.70), (px0 + 1.68, py0 - .02, 9.86), .012); g.box(M['iron'], (px0 + 1.54, py0 - .11, 9.86), (px0 + 1.70, py0, 9.88), .004)
    g.wall(px1, py0, 0, '+x'); window(g, M, .6, 8.95, 1.4, 9.55, pane='frost', set_=-.03); g.pop()
    # the water tank on its legs, a ladder up it, pipes
    tx, ty, tz = 9.62, 17.50, DECK + .62
    for sx in (-1, 1):
        for sy in (-1, 1):
            g.box(M['iron'], (tx + sx * .40 - .025, ty + sy * .40 - .025, DECK), (tx + sx * .40 + .025, ty + sy * .40 + .025, tz), .004)
            g.box(M['concrete'], (tx + sx * .40 - .1, ty + sy * .40 - .1, DECK), (tx + sx * .40 + .1, ty + sy * .40 + .1, DECK + .08), .01)
        g.beam(M['iron'], (tx + sx * .40, ty - .4, DECK + .1), (tx + sx * .40, ty + .4, tz - .08), .008, .035); g.beam(M['iron'], (tx + sx * .40, ty + .4, DECK + .1), (tx + sx * .40, ty - .4, tz - .08), .008, .035)
        g.beam(M['iron'], (tx - .4, ty + sx * .40, DECK + .1), (tx + .4, ty + sx * .40, tz - .08), .008, .035)
    g.box(M['iron'], (tx - .47, ty - .47, tz), (tx + .47, ty + .47, tz + .05), .006)
    g.at(tx, ty, tz + .05)
    pr = [(.46, 0)]
    for i in range(7):
        z = .06 + i * .15; pr += [(.46, z), (.475, z + .02), (.475, z + .05), (.46, z + .07)]
    pr += [(.46, 1.16)]
    g.lathe(M['galv'], [pr, [(.46, 1.16), (.44, 1.22), (.30, 1.30), (.10, 1.34), (0, 1.345)]], None, 40)
    g.cyl(M['galv'], (.12, 0, 1.31), (.12, 0, 1.37), .14, seg=24)
    for s in (-.13, .13):
        g.tube(M['iron'], bend([(-.52, s, -.6), (-.52, s, 1.36), (-.30, s, 1.36)], .08), .012, 8)
    for i in range(7):
        g.tube(M['iron'], [(-.52, -.13, -.35 + i * .26), (-.52, .13, -.35 + i * .26)], .009, 8)
    g.tube(M['pipe'], bend([(.2, -.38, 0), (.2, -.38, -.3), (.2, -1.1, -.3), (.2, -1.1, -.55)], .06), .022, 10); g.pop()
    # washing on its poles
    lx0, lx1, ly0, ly1 = 8.75, 10.15, 15.05, 16.15
    for y in (ly0, ly1):
        for x in (lx0, lx1):
            g.tube(M['alu'], [(x, y, DECK), (x, y, DECK + 1.72)], .016, 10); g.cyl(M['concrete'], (x, y, DECK), (x, y, DECK + .12), .16, .13, 20, .01)
        g.tube(M['blueplas'], [(lx0 - .15, y, DECK + 1.68), (lx1 + .15, y, DECK + 1.68)], .013, 10)
    for y, items in ((ly0, (('sheet', 8.85, 9.65, 1.15), ('towel', 9.74, 10.05, .65))), (ly1, (('towel2', 8.86, 9.2, .7), ('curtain', 9.28, 9.6, .62), ('sheet', 9.7, 10.08, .8)))):
        for mt, a_, b_, h in items:
            ph = g.rnd.uniform(0, 6)
            def f(s, t, a_=a_, b_=b_, h=h, y=y, ph=ph):      # hung over the pole between its pegs: it sags, folds, blows a little
                d = abs(t - .5) * 2; sd = 1 if t < .5 else -1; sag = .030 * abs(math.sin(math.pi * 2.5 * (s - .1)))
                fold = (.030 + .030 * d) * math.sin(s * 15 + ph + .8 * d) * d ** .6 + .018 * math.sin(s * 31 + 2 * ph) * d
                return (a_ + (b_ - a_) * (s + .035 * math.sin(4 * d + ph) * d) + .02 * math.sin(s * 9 + ph) * d, y + sd * .015 + fold + .11 * d * d * (.6 + .4 * math.sin(ph)), DECK + 1.695 - sag * (1 - .6 * d) - h * d * (1 if sd > 0 else .86) + .022 * math.sin(s * 7 + ph) * d)
            g.grid(M[mt], f, 48, 32)
            for q in (.1, .5, .9):
                g.box(M['yellow'], (a_ + (b_ - a_) * q - .006, y - .024, DECK + 1.64), (a_ + (b_ - a_) * q + .006, y + .024, DECK + 1.72), .003)
    # a string of bulbs over the bench and the pots, from the stair house to two posts
    for (x0, y0, z0), (x1, y1, z1) in (((5.55, 15.56, 9.70), (5.35, 13.35, 8.98)), ((8.05, 15.56, 9.60), (9.75, 13.35, 9.20)), ((5.35, 13.35, 8.98), (9.75, 13.35, 9.20))):
        n = 24; q = [(x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n, z0 + (z1 - z0) * i / n - .22 * math.sin(math.pi * i / n)) for i in range(n + 1)]; g.tube(M['rubber'], q, .005, 6)
        for i in range(2, n, 4):
            a, b, c = q[i]; g.cyl(M['iron'], (a, b, c - .05), (a, b, c), .014, seg=10); g.ball(M['warm'], (a, b, c - .078), .028, 14, 8)
        for i in (6, 18):
            light(L, 'b_bulbs', 'POINT', (q[i][0], q[i][1], q[i][2] - .14), 30, (255, 190, 116), .05)
    for x, y, z in ((5.35, 13.35, 8.98), (9.75, 13.35, 9.20)):
        g.tube(M['iron'], [(x, y, DECK), (x, y, z + .02)], .016, 10); g.cyl(M['concrete'], (x, y, DECK), (x, y, DECK + .10), .14, .12, 18, .01)
    # condensers, vents, a skylight, pots, a bench, the antenna
    g.at(X1 - 1.6, 13.45, DECK, rz=math.pi, rx=0); g.push(Matrix.Rotation(math.pi / 2, 4, 'X'))
    condenser(g, M, 0, .05, -.15); condenser(g, M, -1.0, .05, -.15); g.pop(); g.pop()
    for x, y in ((6.1, 13.7), (7.0, 13.6)):
        g.box(M['concrete'], (x - .16, y - .16, DECK), (x + .16, y + .16, DECK + .14), .01); g.cyl(M['galv'], (x, y, DECK + .14), (x, y, DECK + .30), .10, seg=28); g.cyl(M['galv'], (x, y, DECK + .14), (x, y, DECK + .155), .135, seg=28, bev=.003)
        for z_ in (.20, .295, .485):                         # a louvred turret: seams, slats, a ribbed hat, rust at its rivets
            g.cyl(M['galv'], (x, y, DECK + z_), (x, y, DECK + z_ + .010), .106, seg=28, bev=.003)
        g.cyl(M['ink'], (x, y, DECK + .30), (x, y, DECK + .49), .080, seg=24)
        for i in range(5):
            g.lathe(M['galv'], [[(.088, .012), (.122, -.010), (.122, -.013), (.088, .009)]], Matrix.Translation((x, y, DECK + .325 + i * .035)), 28)
        for i in range(6):
            q_ = i * math.pi / 3; g.box(M['galv'], (x + .100 * math.cos(q_) - .006, y + .100 * math.sin(q_) - .006, DECK + .30), (x + .100 * math.cos(q_) + .006, y + .100 * math.sin(q_) + .006, DECK + .49), .001); g.cyl(M['rust'], (x + .104 * math.cos(q_), y + .104 * math.sin(q_), DECK + .245), (x + .108 * math.cos(q_), y + .108 * math.sin(q_), DECK + .245), .007, seg=8)
            g.beam(M['galv'], (x + .03 * math.cos(q_), y + .03 * math.sin(q_), DECK + .592), (x + .17 * math.cos(q_), y + .17 * math.sin(q_), DECK + .522), .004, .006)
        g.lathe(M['galv'], [[(.0, .085), (.03, .082), (.185, .012)], [(.185, .012), (.190, 0), (.182, -.004)], [(.182, -.004), (.0, .04)]], Matrix.Translation((x, y, DECK + .51)), 32); g.cyl(M['rust'], (x, y, DECK + .588), (x, y, DECK + .603), .016, seg=8, bev=.002)
    for i in range(1, n_s):                                  # the roofing's laps, sealed by hand; where the water stands
        x = xi0 + (xi1 - xi0) * i / n_s + .06; g.tube(M['ink'], [(x + .006 * math.sin(j * 1.7 + i), yi0 + .1 + (yi1 - yi0 - .2) * j / 40, DECK + .0135) for j in range(41)], .009, 6, flat=.3)
    for y in (14.55, 16.35):
        g.tube(M['ink'], [(xi0 + .1 + (xi1 - xi0 - .2) * j / 50, y + .006 * math.sin(j * 2.1), DECK + .0140) for j in range(51)], .007, 6, flat=.3)
    for x, y, a_, b_ in ((8.35, 14.15, .52, .25), (9.95, 14.75, .28, .46), (7.45, 15.15, .34, .15)):
        q = [(x + a_ * (1 + .2 * math.sin(2 * t + x) + .1 * math.sin(5 * t + y)) * math.cos(t), y + b_ * (1 + .2 * math.sin(3 * t + y) + .08 * math.sin(6 * t)) * math.sin(t)) for t in (2 * math.pi * i / 48 for i in range(48))]; g.prism(M['puddle'], q, DECK + .0140, DECK + .0168, .0010)
    for i, (x, y, r_) in enumerate(((9.15, 13.72, .125), (9.42, 13.60, .11))):      # buckets, a broom, a hose in its coils, a crate, two bricks
        g.lathe(M[('blueplas', 'galv')[i]], [[(0, .012), (r_ * .74, .012)], [(r_ * .76, 0), (r_, .24)], [(r_ + .006, .24), (r_ + .006, .255), (r_ - .006, .255), (r_ * .72, .02)]], Matrix.Translation((x, y, DECK + .016)), 28); g.tube(M['galv'], [(x + r_ * math.cos(t), y + .04 * math.sin(t), DECK + .262 - .10 * math.sin(t)) for t in (math.pi * k / 16 for k in range(17))], .0035, 6)
    g.tube(M['green'], [(8.75 + (.20 + .012 * math.sin(t * .9)) * math.cos(t), 14.0 + (.18 + .012 * math.cos(t * .7)) * math.sin(t), DECK + .028 + .0035 * t / 2) for t in (i * math.pi / 14 for i in range(112))] + [(8.9, 13.7, DECK + .03), (8.95, 13.45, DECK + .03)], .011, 8)
    g.cyl(M['oakz'], (8.02, 13.62, DECK + .18), (8.12, 13.30, DECK + 1.28), .012, seg=10); g.box(M['yellow'], (7.90, 13.60, DECK + .02), (8.14, 13.68, DECK + .20), .012)
    crate(g, M, 10.12, 15.58, DECK + .016, 'yellow', .2); crate(g, M, 10.13, 15.60, DECK + .30, 'red', .05)
    for i, y in enumerate((14.3, 14.68, 15.06)):
        pot(g, M, (5.18, y, DECK + .01), .13, .2, ('leaf', 'leaf2', 'leaf')[i], 120, ('terracotta', 'navycup', 'terracotta')[i], (0, 24, 0)[i])
    for i in range(4):
        g.box(M['oaky'], (6.35 + i * .095, 14.2, DECK + .42), (6.35 + i * .095 + .085, 15.3, DECK + .445), .005, jit=.002)
    for y in (14.32, 15.18):
        g.box(M['oakx'], (6.35, y - .025, DECK + .38), (6.72, y + .025, DECK + .42), .004)
        for x in (6.40, 6.68):
            g.box(M['oakz'], (x - .022, y - .022, DECK + .01), (x + .022, y + .022, DECK + .38), .004)
    cup(g, M, (6.52, 14.6, DECK + .449), 'navycup')
    ax, ay = 7.95, 17.40
    g.tube(M['alu'], [(ax, ay, 9.7), (ax, ay, 11.35)], .014, 10)
    for z, d, w in ((11.25, .55, .28), (10.95, .42, .40)):
        g.tube(M['alu'], [(ax - d, ay, z), (ax + d, ay, z)], .008, 8)
        for i in range(8):
            x = ax - d + .04 + i * (2 * d - .08) / 7; ww = w * (.55 + .45 * i / 7); g.tube(M['alu'], [(x, ay - ww, z), (x, ay + ww, z)], .004, 6)
    g.tube(M['rubber'], bend([(ax, ay, 10.9), (ax + .03, ay, 10.0), (ax + .02, ay - .02, 9.86), (px1 - .3, py0 - .02, 9.4)], .05), .004, 6)


# ---------------------------------------------------------------------------------------------------------------- the rooms
def rooms(g, M, L):
    xi0, xi1, yi0, yi1 = X0 + T, X1 - T, Y0 + T, Y1 - T; e = .012

    def shell(x0, x1, y0, y1, z0, z1, wm, floor, ax='y', skip=()):
        """A room's own faces, a hair inside the walls; boards for its floor; a skirting."""
        if 'floor' not in skip:
            w = .12 if floor != 'tatami' else .9; n = max(1, round(((x1 - x0) if ax == 'y' else (y1 - y0)) / w))
            for i in range(n):
                if ax == 'y':
                    a, b = x0 + (x1 - x0) * i / n, x0 + (x1 - x0) * (i + 1) / n; g.box(M[floor], (a + .0008, y0, z0 - .02), (b - .0008, y1, z0), .0015)
                else:
                    a, b = y0 + (y1 - y0) * i / n, y0 + (y1 - y0) * (i + 1) / n; g.box(M[floor], (x0, a + .0008, z0 - .02), (x1, b - .0008, z0), .0015)
        g.box(M['ceilwarm' if z1 > 7 else 'ceiling'], (x0, y0, z1 - .012), (x1, y1, z1), 0)
    # slabs and the wall between front and back rooms (a doorway in it), on each floor
    for i, (z0, z1, wm) in enumerate(((G0, CE[0], 'wallrose'), (FL[1] - .02, CE[1], 'wallblue'), (FL[2] - .02, CE[2], 'wallcream'))):
        g.wall(PX, yi1, 0, '-x')
        wall(g, M[wm], 0, yi1 - yi0, z0, z1, [(1.95, z0, 2.80, z0 + 2.0)] + ([(yi1 - 14.05, z0, yi1 - yi0, z1)] if i < 2 else []), t=.10); g.pop()      # (and, under the roof floor, the stair's own way through)
        if i < 2:
            g.box(M['darkz'], (PX - .02, 14.045, z0), (PX + .12, 14.085, z1), .004)
        g.box(M['darkz'], (PX - .02, yi1 - 1.95, z0), (PX + .12, yi1 - 1.90, z0 + 2.04), .004); g.box(M['darkz'], (PX - .02, yi1 - 2.85, z0), (PX + .12, yi1 - 2.80, z0 + 2.04), .004)
        g.box(M['darky'], (PX - .02, yi1 - 2.85, z0 + 1.99), (PX + .12, yi1 - 1.90, z0 + 2.05), .004)
        # paint on the inside of the outer walls: thin sheets with the windows' holes left open
    for z0, z1 in ((CE[0], FL[1] - .02), (CE[1], FL[2] - .02)):
        g.box(M['concrete'], (X0 + .195, 14.10, z0), (X1 - .02, Y1 - .02, z1), 0); g.box(M['concrete'], (X0 + .195, Y0 + .02, z0), (7.2, 14.10, z1), 0)
    shell(xi0, PX, 14.63, yi1, FL[0], CE[0], '', 'oaky'); shell(PX + .1, xi1, yi0, yi1, FL[0], CE[0], '', 'beige', 'x')
    shell(xi0 + 1.04, PX, yi0, 14.55, FL[0], CE[0], '', 'oaky')
    shell(xi0, PX, yi0, yi1, FL[1], CE[1], '', 'palex', 'x'); shell(PX + .1, xi1, 14.1, yi1, FL[1], CE[1], '', 'beige', 'x')
    shell(xi0, PX, yi0, yi1, FL[2], CE[2], '', 'oaky'); shell(PX + .1, xi1, 14.1, yi1, FL[2], CE[2], '', 'palex', 'x')
    g.box(M['wallrose'], (xi0, 14.55, G0), (PX, 14.63, CE[0]), 0)
    for y in (14.63, yi1 - .014):
        g.box(M['darkx'], (xi0, y, FL[0]), (PX, y + .014, FL[0] + .09), .003)

    shop(g, M, L); living(g, M, L); bedroom(g, M, L); behind(g, M, L)


def shop(g, M, L):
    """A small coffee shop: the bar before the far wall, its cupboard, prints, lamps, stools, a table by the window."""
    z = FL[0]; yw = Y1 - T
    # the far wall's things (its face looks at the eye)
    g.wall(X0, yw, 0, '-y')
    g.box(M['caseside'], (.385, 1.665, 0), (.580, 2.025, .010), .002); g.box(M['print'], (.392, 1.672, .010), (.573, 2.018, .012), .0005)      # the faded print: hills under slanting cloud
    for k in range(4):
        v = 1.70 + k * .072; g.prism(M['print2'], [(.396, v), (.569, v + .060), (.569, v + .092), (.396, v + .030)], .012, .0128, 0)
    g.prism(M['caseside'], [(.396, 1.676), (.569, 1.676), (.569, 1.735), (.51, 1.765), (.46, 1.72), (.396, 1.75)], .0125, .0135, 0)
    g.box(M['wallrose'], (.36, 1.648, 0), (.62, 1.656, .03), .002)
    g.pop()
    # the cupboard: a tall case with open shelves, cups and jars, doors under
    a, b, y0, y1, t = 5.31, 6.34, yw - .30, yw - .01, z + 1.78
    for p, q in (((a, y0, z), (a + .028, y1, t)), ((b - .03, y0, z), (b, y1, t)), (((a + b) / 2 - .015, y0 + .01, z), ((a + b) / 2 + .015, y1, t))):
        g.box(M['caseside'], p, q, .004)
    g.box(M['casein'], (a - .02, y0 - .02, t), (b + .02, y1, t + .035), .006); g.box(M['casein'], (a, y1 - .012, z), (b, y1, t), 0)
    for zz in (.80, 1.13, 1.40, 1.585):
        g.box(M['casein'], (a + .03, y0 + .01, z + zz), (b - .03, y1, z + zz + .022), .003)
        for i in range(8):
            x = a + .10 + i * .15
            if abs(x - (a + b) / 2) < .05:
                continue
            if zz == 1.13:
                g.box(M['ceramic' if i % 3 else 'print2'], (x - .055, y0 + .015, z + zz + .022), (x + .055, y0 + .16, z + zz + .13 + .02 * (i % 2)), .006)
            elif zz == 1.40:
                g.box(M['bar'], (x - .06, y0 + .02, z + zz + .022), (x + .05, y0 + .16, z + zz + .08 + .03 * (i % 2)), .006)
            elif (i + int(zz * 10)) % 3 == 0:
                jar(g, M, (x, y0 + .07, z + zz + .022), .045, .15, 'pane', ('casein', 'bartop', 'bar')[i % 3], 'machine')
            else:
                for q in range(2):
                    cup(g, M, (x, y0 + .05 + q * .1, z + zz + .028), ('ceramic', 'navycup')[(i + q) % 2], .036, .06)
    # the bar: planks, a thick top, a foot rail
    bx0, bx1, by0, by1, bh = 4.85, 7.45, 17.08, 17.72, 1.11
    n = 19
    for i in range(n):
        p, q = bx0 + (bx1 - bx0) * i / n, bx0 + (bx1 - bx0) * (i + 1) / n
        g.box(M['bar'], (p + .001, by0 + .05, z + .08), (q - .001, by0 + .07, z + bh), .003, jit=.001)
    g.box(M['bar'], (bx0, by0 + .06, z), (bx1, by1, z + .08), .004); g.box(M['bar'], (bx0, by0 + .035, z + bh - .09), (bx1, by0 + .055, z + bh - .02), .004)
    g.box(M['bartop'], (bx0 - .03, by0, z + bh), (bx1 + .03, by1 + .04, z + bh + .030), .010)
    g.box(M['bar'], (bx0, by0 + .05, z + .08), (bx0 + .02, by1, z + bh), .003); g.box(M['bar'], (bx1 - .02, by0 + .05, z + .08), (bx1, by1, z + bh), .003)
    g.tube(M['brass'], [(bx0 + .05, by0 - .06, z + .2), (bx1 - .05, by0 - .06, z + .2)], .014, 12)
    for x in (bx0 + .2, (bx0 + bx1) / 2, bx1 - .2):
        g.tube(M['brass'], [(x, by0 + .06, z + .2), (x, by0 - .06, z + .2)], .010, 10)
    zt = z + bh + .030
    # on it: the grinder, the machine, cups, a cake under glass, the till
    g.at(4.94, 17.56, zt)                                    # the squat grey canister, its lid and knob, its band
    g.box(M['canister'], (-.070, -.060, 0), (.070, .060, .165), .012); g.box(M['canister'], (-.074, -.064, .165), (.074, .064, .182), .006); g.box(M['canister'], (-.040, -.036, .182), (.040, .036, .212), .010)
    g.box(M['machine'], (-.072, -.062, .040), (.072, .062, .052), .002); g.box(M['casebox'], (-.030, -.0615, .075), (.030, -.060, .125), .001); g.pop()

    g.at(6.55, 17.30, zt)
    g.box(M['chrome'], (-.28, -.16, .03), (.28, .17, .08), .01); g.box(M['chrome'], (-.28, .0, .08), (.28, .17, .40), .014); g.box(M['red'], (-.29, -.16, .30), (.29, .17, .42), .02)
    for s in (-.14, .14):
        g.cyl(M['iron'], (s, -.08, .24), (s, -.08, .30), .034, seg=18); g.beam(M['darky'], (s, -.10, .25), (s, -.25, .24), .024, .02); cup(g, M, (s, -.08, .085))
    for s in range(5):
        cup(g, M, (-.2 + s * .1, .05, .425))
    g.pop()
    for k in range(3):                                       # a stack of saucers, a folded cloth by it
        g.cyl(M['ceramic'], (5.17, 17.22, zt + k * .009), (5.17, 17.22, zt + .007 + k * .009), .055 - .004 * k, seg=22)
    g.box(M['sheet'], (5.02, 17.14, zt), (5.09, 17.26, zt + .022), .006)
    for i, x in enumerate((5.38, 5.33, 5.45, 5.95)):
        cup(g, M, (x, 17.2 + .1 * (i % 2), zt + .004), ('ceramic', 'navycup')[i % 2])
    g.at(5.72, 17.26, zt)
    g.lathe(M['ceramic'], [[(0, 0), (.06, 0), (.02, .02), (.02, .08), (.13, .10), (.13, .108), (0, .10)]], None, 24); g.cyl(M['book2'], (0, 0, .108), (0, 0, .165), .09, seg=24, bev=.01); g.cyl(M['red'], (0, 0, .165), (0, 0, .185), .02, seg=10)
    g.ball(M['pane'], (0, 0, .11), .118, 24, 8, lo=0); g.pop()
    pendant(g, M, 5.12, 16.98, CE[0], 2.13, .14); pendant(g, M, 6.15, 16.98, CE[0], 2.13, .14); pendant(g, M, 7.15, 16.98, CE[0], 2.13, .14)
    for x in (5.45, 6.05, 6.65, 7.2):
        stool(g, M, x, 16.72, z, .70)
    # the table by the window, the back wall's shelf, a plant, the noren to the kitchen
    for tx, ty in ((5.42, 15.45), (7.25, 15.35)):
        g.cyl(M['oakx'], (tx, ty, z + .69), (tx, ty, z + .72), .33, seg=40, bev=.008); g.cyl(M['iron'], (tx, ty, z + .03), (tx, ty, z + .69), .028, seg=16); g.cyl(M['iron'], (tx, ty, z), (tx, ty, z + .035), .22, .19, 30, .01)
        chair(g, M, tx + .02, ty - .52, z, math.pi); chair(g, M, tx - .02, ty + .55, z, 0); cup(g, M, (tx + .1, ty - .1, z + .724)); cup(g, M, (tx - .12, ty + .09, z + .724), 'navycup')
        jar(g, M, (tx - .02, ty - .02, z + .72), .03, .09, 'pane', 'leaf2', 'brass')
    g.wall(PX, yw, 0, '-x')
    for v in (1.55, 1.92):
        g.box(M['darkx'], (3.0, v, 0), (3.5, v + .02, .16), .004)
        for i in range(6):
            g.push(Matrix.Translation((3.05 + i * .08, v + .02, .08)) @ Matrix.Rotation(-math.pi / 2, 4, 'X')); q = g.rnd.uniform(.85, 1.1)
            g.lathe(M[('green', 'darkz', 'machine', 'red')[(i + int(v * 7)) % 4]], [[(0, 0), (.028, 0)], [(.028, 0), (.030, .14 * q), (.011, .19 * q), (.011, .24 * q)], [(.013, .24 * q), (.013, .255 * q), (0, .255 * q)]], None, 14); g.pop()
    for i in range(3):
        picture(g, M, .35 + i * .5, 1.45, .72 + i * .5, 1.98, 1 + i)
    g.box(M['darkx'], (1.9, 2.19, .03), (2.85, 2.21, .05), .004)
    for i in range(3):
        a_ = 1.97 + i * .28
        g.grid(M['noren'], lambda s, t: (a_ + .27 * s, 2.18 - .55 * t, .04 + .015 * math.sin(s * 5 + i) * t), 10, 6)
    g.pop()
    pot(g, M, (7.7, 14.92, z), .15, .28, 'leaf', 150, 'navycup')
    for x, w in ((5.12, 46), (6.15, 54), (7.15, 50)):
        light(L, 'b_shop', 'POINT', (x, 16.98, 2.08), w, (255, 206, 180), .06)
    for z_, e_ in ((7.26, 240), (2.42, 10)):                   # what the lit panes throw down their sills, slabs and rails
        light(L, 'b_sill', 'AREA', (X0 - .085, 15.74 if z_ > 5 else 16.12, z_), e_, (255, 180, 104) if z_ > 5 else (255, 200, 160), 2.0, to=(X0 - .11, 15.74 if z_ > 5 else 16.12, 0), size_y=.13, spread=70)
    light(L, 'b_spill', 'AREA', (X0 - .10, 16.05, 2.1), 110, (255, 196, 148), 2.0, to=(X0 - 1.5, 16.0, 0), size_y=.6)
    light(L, 'b_case', 'POINT', (5.62, 17.70, 1.93), 6, (255, 214, 190), .05)
    light(L, 'b_shop_fill', 'AREA', (6.3, 16.2, 2.9), 12, (255, 206, 186), 1.6, to=(6.3, 16.2, 0))


def bookcase(g, M, u0, u1, z, h, deep=.30, bays=2, rows=6, wood='dark'):
    """A tall case of books and small things against a wall, in the wall's frame."""
    a = M[wood + 'z']; b = M[wood + 'x']; R = g.rnd
    for i in range(bays + 1):
        u = u0 + (u1 - u0) * i / bays; g.box(a, (u - .014, z, 0), (u + .014, z + h, deep), .004)
    g.box(b, (u0 - .02, z + h, 0), (u1 + .02, z + h + .035, deep + .02), .006); g.box(b, (u0, z, 0), (u1, z + h, .012), 0)
    for k in range(rows):
        v = z + .06 + k * (h - .06) / rows; g.box(b, (u0, v, 0), (u1, v + .022, deep), .003); top = (h - .06) / rows - .05
        for i in range(bays):
            u, e = u0 + (u1 - u0) * i / bays + .03, u0 + (u1 - u0) * (i + 1) / bays - .03; e -= R.uniform(0, .22) if (i + k) % 3 else .4 * (e - u)
            while u < e:
                t = R.uniform(.016, .042); q = R.uniform(.62, .95) * top; g.box(M[f'book{R.randrange(6)}'], (u, v + .022, .03), (min(u + t, e + .02), v + .022 + q, deep - R.uniform(.03, .08)), .002); u += t + .001
            if (i + k) % 3 == 0:
                g.push(Matrix.Translation((e + .11, v + .022, deep * .55)) @ Matrix.Rotation(-math.pi / 2, 4, 'X')); pot(g, M, (0, 0, 0), .045, .08, 'leaf', 40, ('ceramic', 'navycup')[k % 2]); g.pop()


def living(g, M, L):
    """The lit room at the top: cream curtains, a paper lamp, a wall of books, a sofa, a low table."""
    z = FL[2]; yw = Y1 - T
    g.tube(M['brass'], [(X0 + T + .07, 14.5, 7.52), (X0 + T + .07, 18.0, 7.52)], .012, 10)
    for y in (14.5, 18.0):
        g.ball(M['brass'], (X0 + T + .07, y, 7.52), .025, 12, 8)
    curtain(g, M['curtain'], 16.83, 15.93, 5.80, 7.31, X0 + .125, .017, 10); g.tube(M['brass'], [(X0 + .125, 16.84, 7.30), (X0 + .125, 14.65, 7.30)], .007, 8); curtain(g, M['curtain'], 14.78, 14.55, z + .03, 7.50, X0 + T + .07, .03, 3)
    # the far wall, as the painting shows it: a rail at the height of the lintel, darker below, a shelf with flowers, the round lamp close to it
    g.box(M['oakx'], (X0 + T, yw - .022, 7.63), (PX, yw, 7.665), .004); g.box(M['oakx'], (X0 + T, yw - .012, 7.610), (PX, yw, 7.625), .003)
    n = 26; h0, h1, hz0, hz1 = X1 - 4.65, X1 - 3.55, 6.12, 7.25      # (the alley's window opens in this wall: boards, then its casing)
    for i in range(n):
        p, q = X0 + T + (PX - X0 - T) * i / n, X0 + T + (PX - X0 - T) * (i + 1) / n
        for xa, xb_, cut in ((p, min(q, h0), 0), (max(p, h0), min(q, h1), 1), (max(p, h1), q, 0)):
            if xb_ - xa > .004:
                for za, zb in (((z, hz0), (hz1, 7.612)) if cut else ((z, 7.612),)):
                    g.box(M['palez'], (xa + .001, yw - .010, za), (xb_ - .001, yw, zb), .002)
    for c, d in (((h0 - .05, hz0 - .05), (h0, hz1 + .05)), ((h1, hz0 - .05), (h1 + .05, hz1 + .05)), ((h0, hz1), (h1, hz1 + .05)), ((h0, hz0 - .05), (h1, hz0))):
        g.box(M['oakx'], (c[0], yw - .026, c[1]), (d[0], yw - .008, d[1]), .003)
    g.box(M['darkx'], (5.36, yw - .20, 6.90), (5.89, yw, 6.925), .004)
    for x in (5.44, 5.81):
        g.beam(M['darkz'], (x, yw - .01, 6.76), (x, yw - .17, 6.90), .02, .015)
    pot(g, M, (5.70, yw - .09, 6.925), .050, .09, 'leaf', 46, 'ceramic', 30)      # flowers in a white pot, small bottles, a box, books: the bright little things by the rail
    for i, (mt, x, h) in enumerate((('red', 5.46, .19), ('ceramic', 5.52, .13), ('blueplas', 5.565, .21), ('yellow', 5.62, .10), ('green', 5.80, .22), ('ceramic', 5.86, .15))):
        g.at(x, yw - .10 + .02 * (i % 2), 6.925); g.lathe(M[mt], [[(0, 0), (.020, 0)], [(.020, 0), (.023, h * .55), (.010, h * .78), (.010, h)], [(.013, h), (.013, h + .012), (0, h + .012)]], None, 14); g.pop()
    lx, ly = 5.584, 17.86
    g.cyl(M['darkz'], (lx, ly, CE[2] - .02), (lx, ly, CE[2]), .05, seg=24); g.cyl(M['brass'], (lx, ly, 7.98), (lx, ly, CE[2] - .02), .010, seg=10); g.ball(M['paperlamp'], (lx, ly, 7.922), .128, 36, 14, .56); g.cyl(M['brass'], (lx, ly, 7.982), (lx, ly, 7.992), .03, seg=18)
    lx2, ly2 = 6.8, 15.0
    g.tube(M['rubber'], [(lx2, ly2, CE[2]), (lx2, ly2, 7.6)], .005, 6); g.ball(M['lampwhite'], (lx2, ly2, 7.48), .20, 32, 14, .7)
    # the sofa, cushions, table, rug, a picture
    g.box(M['sofa'], (6.0, 13.22, z + .12), (7.7, 14.0, z + .40), .05); g.box(M['sofa'], (6.0, 13.16, z + .12), (7.7, 13.42, z + .82), .06)
    for x in (5.9, 7.62):
        g.box(M['sofa'], (x, 13.16, z + .12), (x + .18, 14.02, z + .58), .05)
    for x in (6.1, 7.6):
        for y in (13.3, 13.9):
            g.box(M['darkz'], (x - .03, y - .03, z), (x + .03, y + .03, z + .13), .004)
    soft(g, 'curtain', (6.35, 13.52, z + .60), (.42, .14, .38), (-.25, 0, .1)); soft(g, 'bed', (7.2, 13.52, z + .60), (.42, .14, .38), (-.25, 0, -.1))
    g.box(M['oakx'], (6.2, 14.65, z + .33), (7.4, 15.2, z + .37), .01)
    for x in (6.28, 7.32):
        for y in (14.72, 15.13):
            g.box(M['oakz'], (x - .025, y - .025, z), (x + .025, y + .025, z + .33), .004)
    cup(g, M, (6.6, 14.9, z + .374)); g.box(M['book0'], (6.9, 14.8, z + .37), (7.12, 15.0, z + .395), .003); g.box(M['book1'], (6.93, 14.82, z + .395), (7.12, 14.98, z + .415), .003)
    g.box(M['towel'], (5.9, 14.3, z), (7.7, 15.6, z + .012), .005)
    g.wall(PX, yw, 0, '-x'); 
    bookcase(g, M, 3.0, 4.75, z, 2.25)
    g.cyl(M['darkz'], (2.38, 7.68, 0), (2.38, 7.68, .03), .15, seg=36, bev=.006); g.cyl(M['paper'], (2.38, 7.68, .03), (2.38, 7.68, .034), .13, seg=36)      # the clock over the door
    for a_, l_, w_ in ((.55, .07, .006), (2.7, .105, .004)):
        g.beam(M['ink'], (2.38, 7.68, .038), (2.38 + l_ * math.sin(a_), 7.68 + l_ * math.cos(a_), .038), w_, .003, up=(0, 0, 1))
    for i in range(12):
        q = i * math.pi / 6; g.beam(M['ink'], (2.38 + .105 * math.sin(q), 7.68 + .105 * math.cos(q), .036), (2.38 + .122 * math.sin(q), 7.68 + .122 * math.cos(q), .036), .005, .002)
    g.pop()
    pot(g, M, (5.12, 14.2, z), .15, .3, 'leaf', 170, 'terracotta')
    n = 26; q = [(5.95 + 1.0 * math.cos(2 * math.pi * i / 48), 16.35 + .78 * math.sin(2 * math.pi * i / 48)) for i in range(48)]; g.prism(M['towel2'], q, z, z + .012, .004); g.tube(M['sheet'], [(x, y, z + .010) for x, y in q], .012, 6, True)
    g.at(5.62, 16.72, z, rz=-2.45)
    for x in (-.30, .30):
        for y in (-.28, .28):
            g.cyl(M['oakz'], (x * .95, y * .95, 0), (x, y, .24), .016, .022, 12)
    g.box(M['oakx'], (-.34, -.32, .23), (.34, .32, .28), .012); soft(g, 'sofa', (0, -.02, .36), (.62, .62, .20), e=.3, dent=.1); soft(g, 'sofa', (0, .30, .66), (.64, .20, .66), (-.20, 0, 0), .32)
    for x in (-.36, .36):
        soft(g, 'sofa', (x, .0, .47), (.13, .66, .16), e=.3); g.box(M['oakz'], (x - .03, -.28, .28), (x + .03, .28, .41), .01)
    soft(g, 'curtain', (.02, .17, .60), (.38, .13, .34), (-.28, 0, .12), .5); g.pop()
    g.cyl(M['oakx'], (6.35, 16.95, z + .50), (6.35, 16.95, z + .525), .24, seg=40, bev=.006)
    for i in range(3):
        a_ = i * 2.094; g.cyl(M['oakz'], (6.35 + .20 * math.cos(a_), 16.95 + .20 * math.sin(a_), z), (6.35 + .10 * math.cos(a_), 16.95 + .10 * math.sin(a_), z + .50), .012, .016, 10)
    cup(g, M, (6.30, 16.88, z + .529), 'navycup'); g.box(M['book1'], (6.36, 16.96, z + .525), (6.50, 17.06, z + .55), .003)
    for a_ in range(3):                                      # a plant hung by the window
        q = a_ * 2.094; g.tube(M['paper'], [(5.12, 14.72, CE[2]), (5.12, 14.72, 7.42), (5.12 + .075 * math.cos(q), 14.72 + .075 * math.sin(q), 7.12)], .003, 5)
    pot(g, M, (5.12, 14.72, 7.00), .075, .12, 'leaf2', 120, 'ceramic')
    g.tube(M['iron'], [(7.66, 16.45, 7.12), (7.66, 17.95, 7.12)], .012, 10)      # clothes on a rail along the inner wall
    for y in (16.46, 17.94):
        g.tube(M['iron'], [(7.66, y, z + .03), (7.66, y, 7.12)], .012, 10); g.tube(M['iron'], [(7.42, y, z + .02), (7.90, y, z + .02)], .012, 8)
    g.tube(M['iron'], [(7.66, 16.46, z + .22), (7.66, 17.94, z + .22)], .009, 8)
    for i, (mt, L_, sl_) in enumerate((('bed', .98, .54), ('sheet', .70, .50), ('towel', .66, .22), ('towel2', .74, .52), ('sofa', 1.02, .55), ('curtain4', .68, .24))):
        garment(g, M, mt, (7.66, 16.66 + i * .215 + .02 * (i % 2), 7.145), .12 * math.sin(i * 2.3), L_, .40 + .03 * (i % 3), sl_, 1.0, i % 2 == 0)
    for i, mt in enumerate(('darkx', 'navycup')):
        for k in (-.06, .06):
            soft(g, mt, (7.62, 16.85 + i * .5 + k, z + .05), (.27, .095, .09), (0, .06, 0), .6)
    light(L, 'b_living', 'POINT', (lx - .05, ly - .35, 7.55), 7, (255, 166, 84), .15)
    light(L, 'b_shelf', 'POINT', (5.85, 17.72, 7.35), 2.2, (255, 208, 150), .06)
    light(L, 'b_halo', 'POINT', (lx, ly + .10, 7.74), 4.5, (255, 190, 112), .05)
    light(L, 'b_curtain', 'POINT', (5.35, 16.55, 6.9), 130, (255, 216, 160), .20)
    for y_, z_ in ((16.4, 6.35), (15.4, 6.05)):              # what leaks out over the lining, the slab and the rail
        light(L, 'b_leak', 'POINT', (X0 - .02, y_, z_), 9, (255, 160, 84), .08); light(L, 'b_living2', 'POINT', (lx2, ly2, 7.15), 32, (255, 176, 92), .15)


def bedroom(g, M, L):
    """The dark room: pale curtains half drawn, a bed, a desk with its small lamp turned low."""
    z = FL[1]; yw = Y1 - T
    g.tube(M['alu'], [(X0 + T + .115, 14.5, 5.17), (X0 + T + .115, 18.0, 5.17)], .010, 8)
    curtain(g, M['curtain2'], 17.98, 16.9, z + .03, 5.16, X0 + T + .115, .022, 5); curtain(g, M['curtain2'], 15.15, 14.6, z + .03, 5.16, X0 + T + .115, .028, 4)
    g.box(M['oakx'], (5.9, 16.2, z + .15), (7.9, 17.6, z + .32), .01); soft(g, 'sheet', (6.9, 16.9, z + .41), (2.0, 1.38, .22), e=.16)
    def quilt(s, t):                                         # the quilt, thrown over, hanging at both sides and at the foot
        x, v = 5.84 + 1.42 * s, (t - .5) * 1.86; o = max(0, abs(v) - .71); q = max(0, .10 - s) / .10
        return (x + .03 * math.sin(7 * t) * s, 16.9 + math.copysign(min(abs(v), .71) + .03 * min(1, o * 9), v), z + .545 - o * 1.0 - .18 * q * q + .016 * math.sin(11 * s + 3 * t) * math.sin(9 * t) + .010 * math.sin(23 * s + 8 * t))
    g.grid(M['bed'], quilt, 50, 60); g.grid(M['sheet'], lambda s, t: (7.17 + .22 * s, quilt(.94, .13 + .74 * t)[1], quilt(.94, .13 + .74 * t)[2] + .012 + .012 * math.sin(math.pi * s)), 8, 60)
    g.box(M['oakz'], (7.88, 16.18, z), (7.95, 17.62, z + .9), .01); soft(g, 'sheet', (7.55, 16.6, z + .57), (.42, .6, .14), (0, -.2, 0)); soft(g, 'sheet', (7.55, 17.22, z + .57), (.42, .6, .14), (0, -.2, 0))
    for x in (5.95, 7.85):
        for y in (16.25, 17.55):
            g.box(M['oakz'], (x - .03, y - .03, z), (x + .03, y + .03, z + .16), .004)
    g.box(M['palex'], (5.9, 13.12, z + .70), (7.3, 13.7, z + .735), .006)
    for x in (5.95, 7.25):
        g.box(M['palez'], (x - .02, 13.15, z), (x + .02, 13.67, z + .70), .004)
    g.box(M['iron'], (6.4, 13.25, z + .735), (6.75, 13.4, z + .745), .003); g.box(M['iron'], (6.3, 13.28, z + .82), (6.86, 13.31, z + 1.16), .006); g.box(M['iron'], (6.55, 13.28, z + .74), (6.61, 13.31, z + .85), .003)
    chair(g, M, 6.6, 14.0, z, 0); books(g, M, 6.95, 7.27, 13.15, 13.32, z + .735, .24)
    g.at(6.08, 13.35, z + .735); g.cyl(M['green'], (0, 0, 0), (0, 0, .02), .07, seg=20); g.tube(M['green'], bend([(0, 0, .02), (-.02, 0, .22), (.08, .05, .34)], .04), .007, 8)
    g.at(.10, .06, .31, ry=.5); g.lathe(M['green'], [[(.02, .06), (.03, .04), (.065, 0)], [(.063, 0), (.02, .045)]], None, 18); g.pop(); g.ball(M['warm'], (.10, .06, .315), .022, 12, 6); g.pop()
    g.wall(PX, yw, 0, '-x'); bookcase(g, M, 3.0, 4.2, z, 1.95, rows=5, wood='pale'); picture(g, M, 1.1, 4.25, 1.75, 4.8, 0, 'palez'); g.pop()
    curtain(g, M['curtain2'], 16.44, 16.02, 3.62, 5.09, X0 + .125, .022, 5)
    def tied(s, t):                                          # the right-hand one drawn aside by its cord: its edge falls slantwise over the dark
        q = min(1, t / .66); q = q * q * (3 - 2 * q) * .55 + q * .45; yl = 15.44 - .26 * q + .04 * max(0, t - .66) / .34
        return X0 + .100 + .020 * math.sin(s * 44 + 1.5 * t) * (.7 + .5 * q), yl + (14.66 - yl) * s, 5.09 - 1.47 * t
    g.grid(M['curtain2'], tied, 90, 26); g.tube(M['curtain2'], [(X0 + .100 + .030 * math.cos(a_), 14.92 + .25 * math.sin(a_), 4.12 + .02 * math.sin(a_)) for a_ in (i * math.pi / 12 for i in range(24))], .008, 8, True)
    g.box(M['towel2'], (5.25, 14.28, z), (7.1, 15.75, z + .012), .005)
    g.box(M['oakx'], (7.55, 15.72, z), (7.95, 16.10, z + .46), .008); g.box(M['oakz'], (7.542, 15.75, z + .24), (7.552, 16.07, z + .43), .003); g.ball(M['brass'], (7.535, 15.91, z + .335), .012, 12, 8)
    g.lathe(M['ceramic'], [[(0, 0), (.05, 0)], [(.05, 0), (.058, .05), (.030, .12), (.012, .15), (.012, .19)]], Matrix.Translation((7.76, 15.91, z + .46)), 26); g.lathe(M['paper'], [[(.055, .31), (.100, .16)], [(.098, .16), (.053, .31)]], Matrix.Translation((7.76, 15.91, z + .46)), 30); g.ball(M['warm'], (7.76, 15.91, z + .675), .026, 14, 8)
    g.box(M['book2'], (7.60, 15.76, z + .46), (7.70, 15.90, z + .485), .003); light(L, 'b_bedside', 'POINT', (7.76, 15.91, z + .80), 9, (255, 190, 120), .05); g.tube(M['alu'], [(X0 + .125, 16.84, 5.09), (X0 + .125, 14.65, 5.09)], .006, 8)
    light(L, 'b_moon', 'AREA', (5.75, 15.6, 4.95), 11, (190, 176, 232), .9, to=(X0 + .1, 15.5, 4.1)); light(L, 'b_desk', 'POINT', (6.2, 13.45, z + 1.0), 12, (255, 190, 120), .03); light(L, 'b_night', 'AREA', (6.4, 15.6, 5.1), 80, (186, 178, 222), 1.5, to=(6.4, 15.6, 0))


def behind(g, M, L):
    """The back rooms: the kitchens, the inner stair, stores."""
    x0, x1, yw = PX + .1, X1 - T, Y1 - T
    for z, warm in ((FL[0], 90), (FL[2], 110)):                 # a kitchen run under the alley's windows
        g.box(M['white'], (x0 + .1, yw - .6, z + .08), (x1 - (1.15 if z < 1 else .1), yw - .02, z + .86), .006); g.box(M['chrome'], (x0 + .08, yw - .63, z + .86), (x1 - (1.13 if z < 1 else .08), yw - .02, z + .89), .005)
        n = 3 if z > 1 else 2; w = (x1 - x0 - (1.25 if z < 1 else .2)) / n
        for i in range(n):
            g.box(M['palez'], (x0 + .11 + i * w, yw - .62, z + .11), (x0 + .09 + (i + 1) * w, yw - .60, z + .83), .004); g.box(M['chrome'], (x0 + .11 + i * w + .06, yw - .645, z + .76), (x0 + .09 + (i + 1) * w - .06, yw - .63, z + .775), .003)
        for i in range(14):                                  # a tiled splash, a hanging row of tools, a board, a kettle, a table and two chairs
            for j in range(3):
                xa = x0 + .10 + i * .15
                if xa < x1 - (1.2 if z < 1 else .15) and not ((7.38 if z < 1 else 8.48) - .15 < xa < (8.66 if z < 1 else 9.80)):
                    g.box(M['ceramic'], (xa + .002, yw - .012, z + .90 + j * .10), (xa + .148, yw - .002, z + .998 + j * .10), .002, jit=.0006)
        g.box(M['oaky'], (x0 + 1.45, yw - .30, z + .89), (x0 + 1.47, yw - .06, z + 1.18), .004); tx, ty = x1 - .62, 15.55 if z > 1 else 15.2
        g.box(M['oakx'], (tx - .40, ty - .34, z + .69), (tx + .40, ty + .34, z + .72), .008)
        for a_ in (-.35, .35):
            for b_ in (-.29, .29):
                g.box(M['oakz'], (tx + a_ - .022, ty + b_ - .022, z), (tx + a_ + .022, ty + b_ + .022, z + .69), .004)
        chair(g, M, tx - .02, ty + .52, z, 0); cup(g, M, (tx - .15, ty + .05, z + .724)); g.lathe(M['ceramic'], [[(0, .005), (.06, 0), (.11, .05), (.105, .052), (.055, .008)]], Matrix.Translation((tx + .12, ty - .04, z + .72)), 28)
        for a_, mt in ((0, 'red'), (2.1, 'yellow'), (4.2, 'red')):
            g.ball(M[mt], (tx + .12 + .045 * math.cos(a_), ty - .04 + .045 * math.sin(a_), z + .775), .038, 18, 12)
        g.cyl(M['navycup'], (x0 + .4, yw - .33, z + .90), (x0 + .4, yw - .33, z + 1.03), .10, seg=24); g.tube(M['iron'], [(x0 + .4, yw - .43, z + .99), (x0 + .4, yw - .62, z + 1.0)], .010, 8)
        g.tube(M['chrome'], bend([(x0 + .95, yw - .1, z + .89), (x0 + .95, yw - .1, z + 1.12), (x0 + .95, yw - .3, z + 1.12), (x0 + .95, yw - .3, z + 1.05)], .06), .011, 10)
        g.box(M['white'], (x0 + .05, 15.55, z + .04), (x0 + .60, 16.15, z + 1.65), .02); g.box(M['rubber'], (x0 + .598, 15.565, z + .06), (x0 + .612, 16.135, z + 1.64), .003); g.box(M['rubber'], (x0 + .08, 15.58, z), (x0 + .58, 16.12, z + .05), .004)
        for za, zb in ((.07, 1.10), (1.115, 1.645)):         # two doors, their handles, what is stuck on them
            g.box(M['white'], (x0 + .610, 15.555, z + za), (x0 + .655, 16.145, z + zb), .014); g.tube(M['chrome'], bend([(x0 + .655, 15.62, z + (.72 if za < 1 else 1.20)), (x0 + .690, 15.62, z + (.72 if za < 1 else 1.20)), (x0 + .690, 15.62, z + (1.04 if za < 1 else 1.46)), (x0 + .655, 15.62, z + (1.04 if za < 1 else 1.46))], .02), .008, 9)
        for y_, z_, w_, h_, mt in ((15.86, 1.30, .11, .15, 'paper'), (16.02, 1.36, .07, .07, 'yellow'), (15.92, .86, .10, .07, 'curtain2')):
            g.box(M[mt], (x0 + .6555, y_ - w_ / 2, z + z_ - h_ / 2), (x0 + .6568, y_ + w_ / 2, z + z_ + h_ / 2), 0); g.cyl(M['red'], (x0 + .656, y_, z + z_ + h_ / 2 - .015), (x0 + .664, y_, z + z_ + h_ / 2 - .015), .011, seg=14)
        g.box(M['ink'], (x0 + .90, yw - .52, z + .890), (x0 + 1.38, yw - .14, z + .897), .002) if z > 1 else None      # the hob, a pan rail, a clock, switches, a calendar, a skirting
        for q in ((.0, .13), (.24, -.0)) if z > 1 else ():
            g.tube(M['iron'], [(x0 + 1.02 + q[0] + .075 * math.cos(t), yw - .33 + .0 * q[1] + .075 * math.sin(t), z + .905) for t in (i * math.pi / 12 for i in range(24))], .007, 7, True)
        g.wall(PX + .1, Y0, 0, '+x'); uc = 17.35 - Y0
        g.box(M['paper'], (uc - .15, z + 1.32, 0), (uc + .15, z + 1.74, .006), .001); g.box(M['bed' if z > 1 else 'towel'], (uc - .14, z + 1.54, .006), (uc + .14, z + 1.73, .007), 0)
        for i in range(7):
            for j in range(4):
                g.box(M['red' if i == 0 else 'ink'], (uc - .128 + i * .038, z + 1.49 - j * .04, .006), (uc - .114 + i * .038, z + 1.505 - j * .04, .0068), 0)
        for u_, v_ in ((16.36 - Y0, 1.18), (16.62 - Y0, .28)):
            g.box(M['ceramic'], (u_ - .037, z + v_ - .06, 0), (u_ + .037, z + v_ + .06, .009), .003); g.box(M['ceramic'], (u_ - .012, z + v_ - .022, .009), (u_ + .012, z + v_ + .022, .014), .002)
        for a_, b_ in ((14.15, 15.34), (16.29, 18.15)):
            g.box(M['oakx'], (a_ - Y0, z, 0), (b_ - Y0, z + .08, .014), .003)
        g.pop(); g.box(M['oaky'], (x1 - .014, 14.15, z), (x1, 16.95, z + .08), .003)
        g.box(M['palex'], (x1 - .32, 14.3, z + 1.2), (x1 - .02, 15.1, z + 1.225), .004)
        for i in range(6):
            jar(g, M, (x1 - .17 + .02 * (i % 2), 14.38 + i * .125, z + 1.225), (.045, .036, .050, .040, .034, .048)[i], (.15, .10, .18, .12, .21, .09)[i], 'pane', ('red', 'palez', 'darkz', 'leaf', 'yellow', 'casein')[i], ('palez', 'chrome', 'brass')[i % 3])
        g.cyl(M['white'], ((x0 + x1) / 2, 16.4, z + 2.4 if z > 1 else 2.92), ((x0 + x1) / 2, 16.4, z + 2.46 if z > 1 else 2.98), .22, seg=30, bev=.02); g.cyl(M['warm'], ((x0 + x1) / 2, 16.4, (z + 2.385) if z > 1 else 2.905), ((x0 + x1) / 2, 16.4, (z + 2.41) if z > 1 else 2.925), .19, seg=30, bev=.01)
        light(L, 'b_kitchen', 'POINT', ((x0 + x1) / 2, 16.4, z + 2.2), warm * (1.5 if z < 1 else .9), (255, 232, 204), .12)
    z = FL[1]                                                # first floor: a small study on the yard
    g.box(M['towel2'], (x0 + .45, 15.55, z), (x1 - .35, 17.15, z + .012), .005); g.box(M['oakx'], (x0 + .75, 16.0, z + .33), (x1 - .65, 16.75, z + .37), .012)
    for x in (x0 + .82, x1 - .72):
        for y in (16.07, 16.68):
            g.box(M['oakz'], (x - .03, y - .03, z), (x + .03, y + .03, z + .33), .004)
    cup(g, M, (x0 + 1.0, 16.25, z + .374)); cup(g, M, (x1 - .95, 16.5, z + .374), 'navycup'); g.cyl(M['green'], (x0 + 1.25, 16.45, z + .37), (x0 + 1.25, 16.45, z + .47), .075, .065, 26, .012); g.tube(M['green'], bend([(x0 + 1.32, 16.45, z + .42), (x0 + 1.40, 16.45, z + .47)], .01), .012, 8)
    g.box(M['book3'], (x1 - 1.05, 16.15, z + .37), (x1 - .85, 16.32, z + .39), .003); g.box(M['book0'], (x1 - 1.03, 16.16, z + .39), (x1 - .86, 16.31, z + .408), .003)
    for x, y, c in ((x0 + .55, 16.4, 'bed'), (x1 - .45, 16.3, 'sofa'), ((x0 + x1) / 2, 15.72, 'towel')):
        soft(g, c, (x, y, z + .07), (.50, .50, .14), (0, 0, g.rnd.uniform(-.3, .3)), .36, .25)
    g.wall(PX + .1, yw, 0, '-x'); g.pop(); g.wall(PX + .1, Y0, 0, '+x'); bookcase(g, M, 16.55 - Y0, 18.1 - Y0, z, 1.85, bays=2, rows=5, wood='pale'); picture(g, M, 14.45 - Y0, 4.3, 15.15 - Y0, 4.85, 0, 'palez'); g.pop()
    g.box(M['oakx'], (x0 + .75, yw - .48, z), (x1 - .25, yw - .02, z + .58), .008)      # a chest under the window, on it a radio, a plant, a lamp
    for i in range(3):
        for j in range(2):
            xa = x0 + .78 + i * (x1 - x0 - 1.04) / 3; g.box(M['oaky'], (xa, yw - .492, z + .05 + j * .26), (xa + (x1 - x0 - 1.04) / 3 - .02, yw - .476, z + .28 + j * .26), .004); g.ball(M['brass'], (xa + (x1 - x0 - 1.10) / 6, yw - .50, z + .165 + j * .26), .013, 12, 8)
    g.box(M['red'], (x0 + .9, yw - .36, z + .58), (x0 + 1.2, yw - .22, z + .76), .018); g.cyl(M['paper'], (x0 + .98, yw - .362, z + .67), (x0 + .98, yw - .366, z + .67), .05, seg=24); pot(g, M, (x1 - .55, yw - .25, z + .58), .085, .14, 'leaf', 110, 'ceramic')
    g.box(M['white'], (x0 + .05, 14.22, z), (x0 + .65, 14.82, z + .86), .025); g.cyl(M['chrome'], (x0 + .65, 14.52, z + .44), (x0 + .675, 14.52, z + .44), .205, seg=40, bev=.006); g.cyl(M['ink'], (x0 + .672, 14.52, z + .44), (x0 + .680, 14.52, z + .44), .155, seg=36); g.box(M['machine'], (x0 + .645, 14.26, z + .74), (x0 + .656, 14.78, z + .83), .002); g.cyl(M['chrome'], (x0 + .655, 14.70, z + .785), (x0 + .675, 14.70, z + .785), .024, seg=18)
    g.lathe(M['palez'], [[(0, .01), (.16, .01)], [(.17, 0), (.21, .30)], [(.215, .30), (.215, .32), (.20, .32), (.165, .02)]], Matrix.Translation((x0 + .36, 14.52, z + .86)), 24); soft(g, 'towel', (x0 + .36, 14.52, z + 1.15), (.34, .34, .16)); soft(g, 'sheet', (x0 + .42, 14.46, z + 1.21), (.24, .20, .12))
    g.box(M['oaky'], (x1 - .60, 14.22, z + .70), (x1 - .03, 15.30, z + .735), .006)
    for x in (x1 - .57, x1 - .08):
        for y in (14.26, 15.26):
            g.box(M['oakz'], (x - .02, y - .02, z), (x + .02, y + .02, z + .70), .004)
    books(g, M, 14.26, 14.52, x1 - .26, x1 - .06, z + .735, .22, 'y'); g.box(M['paper'], (x1 - .48, 14.72, z + .735), (x1 - .27, 15.02, z + .739), .001); jar(g, M, (x1 - .16, 15.16, z + .735), .035, .10, 'pane', 'red', 'brass'); chair(g, M, x1 - .78, 14.76, z, -math.pi / 2)
    for i, c in enumerate(('sheet', 'bed', 'sheet')):        # futons folded in the corner
        soft(g, c, (x1 - .42, 17.15 + .0, z + .09 + i * .15), (.66, .50, .18), (0, 0, .04 * (i - 1)), .22)
    lx_, ly_ = (x0 + x1) / 2, 16.35; g.tube(M['rubber'], [(lx_, ly_, CE[1]), (lx_, ly_, z + 1.72)], .005, 6); g.lathe(M['paper'], [[(.05, .20), (.16, .08), (.21, 0)], [(.207, 0), (.157, .078), (.05, .195)]], Matrix.Translation((lx_, ly_, z + 1.52)), 32); g.ball(M['warm'], (lx_, ly_, z + 1.56), .042, 18, 10)
    for px_, py_, z_, c_, e_ in ((9.86, 17.40, FL[0], CE[0], 34), (x1 - .62, 15.55, FL[2], CE[2], 22)):      # a lamp on its cord in each kitchen
        pendant(g, M, px_, py_, c_, z_ + 1.72, .15, 'doorred' if z_ < 1 else 'doorgreen'); light(L, 'b_cord', 'POINT', (px_, py_, z_ + 1.60), e_, (255, 206, 146), .05)
    garment(g, M, 'towel', (x1 - .10, 17.48, FL[0] + 1.66), math.pi / 2, .86, .36, .20, .8)      # an apron behind the yard door, a cap shelf by it, baskets
    g.box(M['oakx'], (x1 - .30, 16.52, FL[0] + 1.42), (x1 - .01, 16.98, FL[0] + 1.445), .004)
    for i, c in enumerate(('yellow', 'green', 'red')):
        g.cyl(M[c], (x1 - .15, 16.60 + i * .15, FL[0] + 1.445), (x1 - .15, 16.60 + i * .15, FL[0] + 1.58 + .03 * (i % 2)), .052, seg=22, bev=.005)
    for z_ in (FL[2],):                                      # the top kitchen's wall: a shelf of plates, pans on their hooks, two prints, a tall plant
        g.wall(PX + .1, Y0, 0, '+x'); picture(g, M, 14.35 - Y0, z_ + 1.25, 14.95 - Y0, z_ + 1.70, 0, 'palez'); g.box(M['oakx'], (16.34 - Y0, z_ + 1.38, 0), (17.10 - Y0, z_ + 1.405, .20), .004)
        for i in range(5):
            q_ = 16.42 - Y0 + i * .145; g.push(Matrix.Translation((q_, z_ + 1.405 + .085, .07)) @ Matrix.Rotation(-.22, 4, 'X')); g.cyl(M[('ceramic', 'bed', 'ceramic', 'casebox', 'ceramic')[i]], (0, 0, 0), (0, 0, .010), .080 - .008 * (i % 2), seg=28, bev=.003); g.pop()
        for i in range(4):
            q_ = 16.44 - Y0 + i * .19; g.cyl(M['brass'], (q_, z_ + 1.33, 0), (q_, z_ + 1.33, .035), .005, seg=8); g.cyl(M['iron'], (q_, z_ + 1.14, .012), (q_, z_ + 1.14, .040), .070 - .010 * (i % 2), seg=26, bev=.004); g.box(M['iron'], (q_ - .008, z_ + 1.18, .016), (q_ + .008, z_ + 1.34, .024), .002)
        g.pop(); pot(g, M, (8.42, 14.42, z_), .15, .28, 'leaf', 170, 'navycup')
    g.cyl(M['iron'], (9.15, 14.02, 2.02), (9.15, 14.02, 2.10), .018, seg=12); g.ball(M['warm'], (9.15, 14.02, 1.985), .034, 16, 10); light(L, 'b_under', 'POINT', (9.15, 13.98, 1.86), 26, (255, 212, 158), .05)      # a bulb under the stair, a shelf of bottles, brooms
    g.box(M['palex'], (8.75, 13.62, 1.02), (9.75, 13.92, 1.045), .004)
    for i in range(6):
        jar(g, M, (8.84 + i * .165, 13.77, 1.045), (.045, .036, .050, .040, .046, .038)[i], (.17, .12, .20, .14, .10, .22)[i], 'pane', ('red', 'yellow', 'leaf', 'palez', 'darkz', 'casein')[i], ('palez', 'brass')[i % 2])
    light(L, 'b_study', 'POINT', (lx_, ly_, z + 1.46), 210, (255, 200, 136), .08)
    hx, hy = 6.35, 13.85                                     # the hall behind the street door: shoes, a chest, a mirror, coats, a runner, a lamp
    g.box(M['towel'], (5.98, 13.45, FL[0]), (6.95, 14.15, FL[0] + .012), .004); g.box(M['oakx'], (6.02, 14.22, FL[0]), (6.98, 14.53, FL[0] + .92), .008)
    for i in range(2):
        g.box(M['oakz'], (6.04 + i * .475, 14.205, FL[0] + .05), (6.49 + i * .475, 14.222, FL[0] + .88), .004); g.ball(M['brass'], (6.44 + i * .13, 14.196, FL[0] + .5), .012, 12, 8)
    pot(g, M, (6.22, 14.38, FL[0] + .92), .065, .12, 'leaf', 90, 'navycup', 14); g.lathe(M['ceramic'], [[(0, .005), (.05, 0), (.085, .035), (.08, .037), (.045, .008)]], Matrix.Translation((6.72, 14.36, FL[0] + .92)), 24)
    for i, c in enumerate(('red', 'darkx', 'navycup', 'darkx')):      # two pairs of shoes side by side
        x = 6.12 + i * .13 + .06 * (i // 2); g.rbox(M[c], (x, 13.95, FL[0] + .045), (.085, .25, .065), (0, 0, 0), .03)
    g.wall(X0, 14.55, 0, '-y'); picture(g, M, 1.55, 1.52, 2.15, 2.12, 0); picture(g, M, 2.55, 1.60, 2.95, 1.95, 0, 'palez'); g.pop()
    g.wall(X0, Y0 + T, 0, '+y'); g.pop(); g.box(M['darkx'], (6.05, Y0 + T, FL[0] + 1.62), (6.95, Y0 + T + .025, FL[0] + 1.72), .004)
    for i, (c, L_) in enumerate((('bed', .95), ('curtain3', .72), ('towel2', .84))):
        x = 6.20 + i * .34; g.tube(M['brass'], bend([(x, Y0 + T + .02, FL[0] + 1.68), (x, Y0 + T + .10, FL[0] + 1.66), (x, Y0 + T + .10, FL[0] + 1.71)], .015), .007, 8)
        garment(g, M, c, (x, Y0 + T + .10, FL[0] + 1.70), .08 * (i - 1), L_, .34, .50, .85, i == 0)
    g.lathe(M['ceramic'], [[(0, .01), (.07, .01)], [(.08, 0), (.095, .44)], [(.095, .44), (.086, .44), (.074, .02)]], Matrix.Translation((6.02, 13.24, FL[0])), 24)
    for k, c in enumerate(('navycup', 'yellow')):
        g.cyl(M[c], (6.02 + .03 * k, 13.22, FL[0] + .03), (6.06 + .05 * k, 13.27, FL[0] + .70), .012, .024, 12); g.cyl(M['darkz'], (6.06 + .05 * k, 13.27, FL[0] + .70), (6.07 + .05 * k, 13.28, FL[0] + .84), .010, seg=10)
    g.tube(M['rubber'], [(hx, hy, CE[0]), (hx, hy, 2.52)], .005, 6); g.ball(M['paperlamp'], (hx, hy, 2.38), .14, 30, 14, .8); light(L, 'b_hall', 'POINT', (hx, hy, 2.16), 44, (255, 208, 150), .08)
    for z0, z1, xe, m in ((FL[0], FL[1], 9.72, 15), (FL[1], FL[2], 9.36, 12)):      # the inner stair, two flights, a landing at each head
        xs = 7.0
        for i in range(m):
            x = xs + (i + .5) * (xe - xs) / m; zz = z0 + (z1 - z0) * (i + 1) / m; h = (xe - xs) / m / 2
            g.box(M['oaky'], (x - h - .02, Y0 + T, zz - .03), (x + h, 14.02, zz), .004); g.box(M['darky'], (x - h, Y0 + T, zz - (z1 - z0) / m), (x - h + .015, 14.02, zz - .03), .002)
            g.tube(M['iron'], [(x, 14.0, zz), (x, 14.0, zz + .9)], .008, 6)
        g.beam(M['darkx'], (xs, 14.03, z0 + .1), (xe, 14.03, z1 - .06), .03, .22); g.tube(M['darkx'], [(xs + .1, 14.0, z0 + 1.08), (xe - .1, 14.0, z1 + .82)], .024, 10)
        g.box(M['concrete'], (xe, Y0 + T, z1 - .17), (x1, 14.12, z1 - .02), 0); k_ = 6
        for i in range(k_):
            a_ = xe + (x1 - xe) * i / k_; g.box(M['oaky'], (a_ + .001, Y0 + T, z1 - .02), (a_ + (x1 - xe) / k_ - .001, 14.12, z1), .002)
        g.box(M['darky'], (xe - .012, Y0 + T, z1 - .18), (xe + .004, 14.02, z1 + .002), .002)
    z = FL[2]                                                # the top landing: a mat, boots, a broom, a lamp; its rail over the well
    g.tube(M['darkx'], [(7.25, 14.06, z + .92), (9.30, 14.06, z + .92)], .024, 10)
    for i in range(15):
        g.tube(M['iron'], [(7.30 + i * .142, 14.06, z), (7.30 + i * .142, 14.06, z + .91)], .008, 6)
    g.box(M['bed'], (9.85, 13.25, z), (10.32, 13.85, z + .012), .004)
    for y in (13.20, 13.32):
        g.box(M['rubber'], (9.48, y - .04, z), (9.74, y + .04, z + .06), .02); g.cyl(M['green'], (9.53, y, z + .05), (9.53, y, z + .30), .042, .050, 18, .004)
    g.cyl(M['warm'], (9.9, 13.5, CE[2] - .07), (9.9, 13.5, CE[2] - .03), .10, seg=26, bev=.012); g.cyl(M['white'], (9.9, 13.5, CE[2] - .035), (9.9, 13.5, CE[2]), .125, seg=26, bev=.006); light(L, 'b_top', 'POINT', (9.9, 13.5, CE[2] - .22), 40, (255, 216, 168), .08)
    g.cyl(M['warm'], (9.3, 13.3, CE[1] - .30), (9.3, 13.3, CE[1] - .24), .06, seg=20, bev=.02); g.tube(M['iron'], [(9.3, Y0 + T, CE[1] - .22), (9.3, 13.3, CE[1] - .22)], .008, 8); light(L, 'b_well', 'POINT', (9.3, 13.34, CE[1] - .42), 60, (255, 212, 160), .06)


def build(collection):
    """The whole building in collection (its lamps too)."""
    global g_m
    M = mats(); g_m = M; g = Geo('b', 7)
    front(g, M); entrance(g, M, collection); alley(g, M, collection); back(g, M, collection); party(g, M); party_things(g, M, collection)
    roof(g, M, collection); rooms(g, M, collection)
    z = FL[1]; me = bpy.data.meshes.new('screen_b_desk')     # the monitor's face in the bedroom, by itself (it may show something one day)
    me.from_pydata([(6.84, 13.3135, z + .84), (6.32, 13.3135, z + .84), (6.32, 13.3135, z + 1.14), (6.84, 13.3135, z + 1.14)], [], [(0, 1, 2, 3)]); uv = me.uv_layers.new(name='UVMap')
    for i, c in enumerate(((0, 0), (1, 0), (1, 1), (0, 1))):
        uv.data[i].uv = c
    me.materials.append(M['screen']); collection.objects.link(bpy.data.objects.new('screen_b_desk', me))
    return g.lay(collection)


# ----------------------------------------------------------------------------------------------------------------- renders
VIEWS = {'window_angle': [((2.0, 13.5, 1.75), (5.7, 17.2, 1.45), 30), ((1.6, 13.0, 6.5), (5.5, 16.9, 6.6), 34), ((1.6, 13.0, 4.2), (5.5, 16.9, 4.25), 34),      # the street; the alley; the yard; the next plot; the roof
                          ((6.3, 21.0, 1.75), (8.9, 17.9, 1.72), 34), ((4.2, 20.9, 6.8), (7.0, 17.9, 6.7), 36), ((12.0, 21.3, 6.9), (8.6, 17.9, 6.6), 36), ((6.6, 20.9, 4.6), (9.4, 17.9, 4.4), 36),
                          ((11.56, 13.35, 4.75), (10.2, 15.05, 4.35), 22), ((11.56, 15.95, 4.80), (10.25, 16.95, 4.5), 22), ((13.6, 13.6, 7.3), (10.0, 16.7, 6.55), 34), ((12.3, 15.2, 1.85), (10.3, 17.5, 1.65), 30),
                          ((3.6, 9.9, 4.9), (6.4, 13.1, 4.5), 36), ((3.6, 9.9, 7.0), (6.3, 13.1, 6.7), 36), ((6.3, 9.9, 6.9), (9.2, 13.1, 6.65), 34), ((3.6, 12.6, 9.7), (6.6, 16.6, 9.2), 34), ((4.30, 13.22, 1.62), (5.95, 14.0, 1.48), 22), ((8.35, 19.85, 1.75), (9.72, 18.3, 1.62), 30), ((7.5, 11.0, 2.2), (9.4, 13.1, 1.85), 34)],
         'room': [((7.75, 14.9, 1.75), (5.0, 17.7, 1.20), 20), ((7.45, 13.55, 7.05), (5.75, 17.6, 6.15), 21), ((7.75, 14.25, 4.75), (5.2, 17.2, 3.75), 20), ((10.25, 14.25, 4.75), (8.5, 18.0, 3.9), 20), ((10.25, 14.35, 7.1), (8.5, 18.0, 6.3), 20), ((7.8, 13.35, 1.9), (5.9, 14.3, 1.2), 20), ((7.35, 15.75, 9.85), (6.3, 17.5, 8.9), 18), ((8.30, 14.75, 7.15), (10.35, 13.2, 6.0), 18), ((9.95, 17.9, 2.0), (8.4, 14.2, 1.1), 18)],
         'orbit': ((7.6, 15.6, 4.7), 17.5, (7.5, 13.0), 34, 60), 'close': ((-1.2, 13.2, 4.6), (4.7, 16.0, 4.9), 34), 'back': ((21.5, 22.5, 9.0), (8.0, 15.6, 4.7), 36),
         'shop': ((1.4, 14.2, 1.7), (4.8, 15.7, 1.7), 26), 'alley': ((5.6, 26.2, 3.6), (7.6, 18.4, 2.9), 32), 'party': ((8.6, 3.6, 4.4), (7.6, 12.9, 4.0), 30), 'roof': ((4.2, 10.6, 13.6), (7.7, 15.4, 8.6), 32)}


def main():
    a = pc.args(); coll = pc.fresh(); build(coll)
    if '--glb' in a:
        import pole_export; pole_export.write(coll, pc.opt('--glb'), .16); return
    pc.kit.evening_light(); pc.ground((2.65, 13.6, 9.5, 21.4))
    pc.proofs(coll, VIEWS, (930, 40, 1070, 720), ('pole', 'bicycle'), sky=(1.8, 1.5), zoom=4, openings=((956, 232, 1008, 336), (956, 366, 1008, 480), (950, 542, 1004, 646), (1000, 540, 1024, 700)))


if __name__ == '__main__':
    main()
