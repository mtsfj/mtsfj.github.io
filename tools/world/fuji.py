"""Mount Fuji all around (its ridge as painted at ~10 km, gullies, scoria, couloirs, the snow cap in the last light) and its
banks of clouds hanging before the flank.

    blender -b --factory-startup -P tools/world/fuji.py -- --render DIR [--only front,close,...]   (the proofs)
    blender -b --factory-startup -P tools/world/fuji.py -- --glb                                   (assets/world_parts/fuji.glb)

build(collection) adds everything (its own low sun, linked to these objects alone: it is part of the look).
The relief is a height field in polar coordinates about the summit, solved so that the ridge seen from the painting's eye
falls on fuji_night's own outline; the clouds are heaps of puffs packed inside fuji_clouds' outlines.
"""
import os
import sys
import math
import numpy as np
import bpy
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import far_common as fc
from far_common import noise2, fbm2, smooth, lin, rgba, em, glow

D0 = 10000.0                                     # the summit's depth
X0 = (606 - fc.CX) * D0 / fc.F                   # and its place to the side
RIM = 175.0                                      # the crater's radius
R_MAX = 8700.0
SUN = (math.radians(20), math.radians(12))       # behind the left shoulder by 20 deg, 12 deg up
# the ridge's rows on the poster (fuji_night's outline; the summit's flat 591-621)
RIDGE = [(376, 389), (396, 381), (416, 371), (436, 363), (456, 350), (476, 342), (496, 330), (516, 317), (536, 304), (556, 289),
         (566, 281), (576, 273), (586, 264), (591, 261), (621, 261), (626, 264), (636, 270), (656, 284), (676, 299), (696, 312),
         (716, 325), (736, 337), (756, 348), (776, 357), (796, 367), (816, 374), (836, 382), (856, 388)]       # (further right the cherry hides it)


# ---------------------------------------------------------------- the relief
def profiles():
    """the heights of the two sides by radius, from the ridge; beyond it a long exponential foot"""
    c = np.array(RIDGE, float); x = (c[:, 0] - fc.CX) * D0 / fc.F - X0; z = fc.EYE - (c[:, 1] - fc.CY) * D0 / fc.F
    r = np.linspace(0, 9000, 901)
    wide = np.exp(-0.5 * (np.arange(-60, 61) / 24.0) ** 2); wide /= wide.sum()
    def side(m):
        rr, zz = np.abs(x[m]), z[m]; o = np.argsort(rr); rr, zz = rr[o], zz[o]
        h = np.interp(r, rr, zz); far = r > rr[-1]
        sl = (np.interp(rr[-1] - 700, rr, zz) - zz[-1]) / 700; t = r[far] - rr[-1]
        h[far] = zz[-1] * np.exp(-t * sl / zz[-1] - (t / 4300.0) ** 2)      # on at its last slope, then down to the plain
        k = np.exp(-0.5 * (np.arange(-6, 7) / 2.5) ** 2); k /= k.sum()
        hs = np.convolve(np.pad(h, 6, 'edge'), k, 'valid')
        hs = np.where(r > 260, hs, h); hw = np.convolve(np.pad(hs, 60, 'edge'), wide, 'valid')      # (no crease where the painted ridge ends)
        k = smooth(2100, 3300, r)
        return hs * (1 - k) + hw * k
    return r, side(x < -140), side(x > 140)


def arete(r):
    """the angle of the great arete by radius: it leaves the rim well to the right and comes down to the left"""
    return 263 + 40 * np.exp(-np.maximum(r - 190, 0) / 150.0) + 3 * np.sin(np.log(np.maximum(r, 60) / 100) * 3)


def islands(u, q, h, deg):
    """the rock that breaks through the lit snow: long outcrops down the slope"""
    v = fbm2(u * 74 - q * 1.1, q * 2.6, 58, 0, 3) + 0.05 * (fbm2(u * 700, q * 30, 59, 700, 2) - 0.5)
    w = fbm2(u * 330 - q * 3.0, q * 13, 60, 0, 3); w = smooth(0.735, 0.785, w + 0.10 * (v - 0.5)) * smooth(3150, 2950, h) * (1 - 0.9 * smooth(196, 214, deg))      # small rocks, in strings
    v = v + 0.16 * (fbm2(u * 300, q * 48, 94, 300, 4) - 0.5)               # (ragged at the edges, as the rock is)
    return np.maximum(smooth(0.640, 0.70, v), w) * smooth(3380, 3040, h + 520 * (fbm2(u * 90, 0 * u + 3, 61, 90, 3) - 0.5)) * smooth(150, 200, deg) * smooth(262, 250, deg)


def relief(phi, r, prof):
    """height, gully depth (0 crest .. 1 bed) at the angle phi (0 right, -pi/2 towards us) and radius r"""
    rr, hl, hr = prof
    c, s = np.cos(phi), np.sin(phi)
    w = smooth(-0.75, 0.75, c)
    h = np.interp(r, rr, hl) * (1 - w) + np.interp(r, rr, hr) * w
    # towards us and away the foot falls faster than on the two sides the ridge shows
    side = np.abs(c) ** 1.5
    h = h * (1 - (1 - side) * (1 - np.exp(-(np.maximum(r - 900, 0) / 5200.0) ** 1.25)))
    u = phi / (2 * math.pi); u = u - np.floor(u)
    q = np.log(np.maximum(r, 60.0) / 100.0)
    q = q + 0.35 * (noise2(u * 57, 0 * u, 5, 57) + 0.5 * noise2(u * 211, 0 * u, 6, 211))     # no two gullies break at one height
    u = u + 0.010 * (fbm2(u * 9, q * 1.4, 3, 9, 3) - 0.5) * smooth(300, 1500, r) + 0.004 * (noise2(u * 40, q * 5, 8, 40) - 0.5)
    ridge = lambda f, k, sd: 1 - np.abs(2 * noise2(u * f, q * k + 7.3, sd, f) - 1)
    g1, g2, g3, g4 = ridge(34, 0.55, 11), ridge(83, 0.9, 12), ridge(190, 1.6, 13), ridge(420, 3.2, 14)
    bed = 1 - np.clip(0.42 * g1 + 0.30 * g2 + 0.18 * g3 + 0.10 * g4, 0, 1)
    bed = np.clip((bed - 0.18) / 0.62, 0, 1)
    A = 112 * smooth(130, 1100, r) * (1 - 0.60 * smooth(1300, 3200, r)) + 10
    dg = np.degrees(phi) % 360
    A = A * (1 - 0.96 * smooth(165, 200, dg) * smooth(266, 258, dg) * smooth(2600, 1900, r))     # the deep snow of the lit side fills them
    A = A * (1 - 0.85 * smooth(500, 1200, r) * np.maximum(smooth(305, 325, dg) + smooth(25, 5, dg), smooth(165, 180, dg) * smooth(235, 215, dg)))
    foot = smooth(R_MAX, 5200, r)
    dg = np.degrees(phi) % 360
    rough = (fbm2(u * 260, q * 22, 21, 260, 4) - 0.5) * 34 * (1 - 0.6 * smooth(500, 1200, r) * np.maximum(smooth(305, 325, dg), smooth(25, 5, dg))) * smooth(200, 900, r) * (0.35 + 0.65 * foot) * (1 - 0.5 * smooth(1200, 2000, r) * foot) * (1 - 0.6 * smooth(165, 200, dg) * smooth(262, 250, dg) * smooth(2600, 1900, r))
    hills = (fbm2(np.cos(phi) * r / 700 + 40, np.sin(phi) * r / 700 + 40, 31, 0, 4) - 0.42) * (300 + 260 * smooth(-0.55, 0.1, np.sin(phi))) * smooth(4600, 6600, r) - 90 * smooth(3200, 4800, r) * smooth(-0.75, -0.2, np.sin(phi)) * bed
    h = h - A * bed * foot + rough + hills
    clean = 1 - 0.9 * np.maximum(smooth(160, 176, dg) * smooth(232, 212, dg), np.maximum(smooth(312, 328, dg), smooth(28, 10, dg)))      # (the painted ridge stays as it is)
    spur = 0.62 * ridge(74, 0.7, 101) ** 1.8 + 0.28 * ridge(210, 1.5, 102) ** 1.5 + 0.10 * ridge(600, 4.0, 103); fans = smooth(0.40, 0.58, fbm2(u * 21, q * 1.3, 104, 21, 3))
    ravine = smooth(0.80, 0.97, ridge(19, 0.45, 105)) + 0.6 * smooth(0.84, 0.98, ridge(43, 0.8, 106))
    h = h + clean * ((spur - 0.34) * (26 + 58 * fans) - 46 * ravine) * smooth(420, 1150, r) * smooth(5600, 3300, r)
    # the great arete towards us on the left: the last light stops at it
    dg0 = dg; dg = dg - arete(r)
    h = h + smooth(190, 700, r) * smooth(3600, 2200, r) * (95 * np.exp(-(dg / 7.0) ** 2) - 70 * np.exp(-((dg - 17) / 10.0) ** 2))
    # on the lit side: outcrops standing out of the snow, drifts and shallow runnels between them
    side = smooth(212, 236, dg0) * smooth(262, 250, dg0) * smooth(200, 420, r) * smooth(2900, 2200, r)
    crag_ = fbm2(u * 300, q * 48, 94, 300, 4); shelf = 1 - np.abs(2 * fbm2(u * 110, q * 20, 95, 110, 3) - 1)
    near_ = smooth(200, 420, r) * smooth(3200, 2300, r)                    # seracs, shelves and broken rock, all round the cap
    near_ = near_ * (1 - 0.85 * np.maximum(smooth(160, 176, dg0) * smooth(238, 218, dg0), np.maximum(smooth(312, 328, dg0), smooth(28, 10, dg0))))      # (the painted ridge stays clean)
    h = h + near_ * (11 * (shelf - 0.62) + 10 * (crag_ - 0.5))
    h = h + side * (20 * islands(u, q, h, dg0) * (0.35 + 1.5 * crag_) + 10 * (fbm2(u * 120, q * 5, 91, 120, 4) - 0.5) + 13 * (ridge(260, 2.2, 92) - 0.5))
    # the crater: a notched rim, its bowl
    t = r / RIM
    notch = 14 * (fbm2(u * 9, 0 * u + 2, 41, 9, 3) - 0.6) - 34 * np.exp(-((u - 0.728) / 0.016) ** 2) - 20 * np.exp(-((u - 0.22) / 0.03) ** 2) - 62 * np.maximum(-s, 0)   # (lower towards us: the summit is seen flat)
    rim = np.interp(RIM, rr, hl) * (1 - w) + np.interp(RIM, rr, hr) * w
    k = smooth(1.9, 1.0, t)
    h = np.where(t < 1, rim + notch - 210 * (1 - smooth(0.12, 0.99, t)), h + notch * k)
    return h * smooth(R_MAX, 7300, r) - 14 * smooth(7800, R_MAX, r), bed


def solve(prof):
    """the two profiles moved until the ridge seen from the eye is the painted one"""
    rr, hl, hr = prof
    cols = np.array([c for c, _ in RIDGE], float); rows = np.array([q for _, q in RIDGE], float)
    want = np.arange(378, 854, 2.0); wrow = np.interp(want, cols, rows)
    phi = np.linspace(-math.pi, math.pi, 1100, endpoint=False)
    r = np.concatenate([np.linspace(0, 400, 60), np.linspace(410, 5200, 420)])
    P, R = np.meshgrid(phi, r, indexing='ij')
    for it in range(9):
        h, _ = relief(P, R, (rr, hl, hr))
        c, q = fc.seen(np.stack([X0 + R * np.cos(P), D0 + R * np.sin(P), h], -1))
        b = np.round((c - 377) / 2).astype(int); ok = (b >= 0) & (b < len(want))
        top = np.full(len(want), 1e9); np.minimum.at(top, b[ok], q[ok])
        err = np.where(top < 1e8, top - wrow, 0.0)                         # > 0: too low
        kk = np.ones(9) / 9; e = 0.9 * np.convolve(np.pad(err, 4, 'edge'), kk, 'valid')
        rad = (want - 606) * D0 / fc.F; dz = e * D0 / fc.F
        l = rad < 0
        o = np.argsort(-rad[l]); hl = hl + np.interp(rr, -rad[l][::-1], dz[l][::-1]) * smooth(60, 200, rr) * smooth(7500, 2600, rr)
        hr = hr + np.interp(rr, rad[~l], dz[~l]) * smooth(60, 200, rr) * smooth(7500, 2600, rr)
    print('ridge error px: mean %.2f max %.2f' % (np.abs(err).mean(), np.abs(err).max()))
    return rr, hl, hr


SNOW = [(0, 2480, 760), (25, 2500, 560), (60, 2450, 460), (90, 2500, 460), (135, 2300, 400), (165, 2230, 400), (190, 2150, 400),
        (215, 2020, 430), (230, 2030, 480), (243, 2080, 520), (253, 2230, 600), (261, 2560, 700), (268, 3080, 860), (274, 3230, 900), (288, 3130, 1000),
        (310, 2900, 1050), (335, 2660, 950), (360, 2480, 760)]            # by angle: the snow's line, how far the beds carry it down


# the couloirs on the shaded side as the painter drew them, each a tapering line: (column, row, half its width) on the poster
STREAKS = [[(613, 274, 1.2), (609, 285, 2.6), (612, 295, 1.5), (615, 304, .3)], [(620, 270, .8), (624, 290, 2.2), (628, 300, 1.2), (635, 313, .3)],
           [(621, 266, .8), (632, 285, 2.3), (640, 298, 2.4), (649, 309, .5)], [(640, 304, .5), (645, 318, 1.9)],
           [(641, 317, .5), (650, 332, .9), (658, 341, 2.2), (664, 347, 1.4), (672, 355, .6), (682, 363, .3)],
           [(624, 264, .8), (640, 282, 1.9), (655, 299, 3.1), (663, 310, 2.8), (670, 321, .9), (683, 332, 1.4), (700, 345, .6), (718, 357, .3)],
           [(626, 262, .8), (645, 280, 1.8), (662, 298, 3.2), (673, 310, 1.5), (685, 321, 1.1), (700, 331, .8), (719, 344, .6), (735, 354, .5), (754, 366, .4)],
           [(630, 264, .8), (655, 285, 1.5), (675, 301, 2.0), (692, 317, 1.7), (707, 328, 1.0), (722, 340, 1.7), (738, 348, 1.9), (760, 361, 1.0), (778, 370, .8)],
           [(640, 272, .8), (652, 281, 1.6), (667, 293, 1.8), (676, 300, .5)]]
CREAM = [[(611, 261, 6.5), (607, 270, 6.0), (603, 279, 4.6), (600, 284, 2.5)], [(602, 287, 2.3), (604, 297, 2.2), (606, 306, 2.0), (609, 313, 1.2)]]      # the summit's lit patch, its tongue
# the lit face as he cut it: its lower edge (column, row), the rock that breaks through, the lilac streaks under it
LOWER = [(462, 344), (466, 351), (470, 354), (480, 351), (481, 359), (486, 358), (492, 353), (500, 350), (508, 347), (512, 349), (518, 349), (522, 346), (527, 347), (532, 349), (538, 344), (545, 340), (552, 338),
         (556, 339), (561, 335), (566, 333), (570, 333), (575, 330), (578, 325), (580, 317), (584, 312), (590, 305), (592, 300), (594, 296), (597, 291), (600, 286), (603, 281)]
ROCKS = [[(581, 278, .3), (574, 281, .9), (567, 287, 1.3), (564, 293, .8), (560, 300, .7), (557, 306, 1.5), (551, 312, 1.6), (546, 318, 1.8), (541, 321, .4)], [(560, 294, .4), (555, 299, 1.1), (552, 306, .9)],
         [(548, 300, .9), (545, 305, 1.8), (543, 311, .8), (544, 316, .5)], [(576, 306, 1.0), (574, 312, 1.5), (571, 320, 1.1)], [(569, 315, .5), (566, 322, .4)], [(533, 316, .5), (529, 321, 1.3), (526, 324, .5)],
         [(523, 326, .4), (517, 332, 1.3), (509, 339, .6)], [(493, 342, .7), (487, 348, 1.4), (480, 351, .5)], [(528, 337, .5), (523, 341, .4)], [(536, 340, .6), (532, 344, .3)], [(565, 320, .2), (560, 329, .35), (554, 336, .2)], [(492, 350, .5), (486, 354, .5)]]
LILAC = [[(463, 346, 1.5), (458, 352, 3.0), (455, 357, 2.0)], [(520, 349, 1.8), (505, 354, 2.1), (490, 361, 1.4), (470, 370, .5), (461, 374, .2)], [(535, 350, 1.4), (520, 358, 1.1), (500, 365, .9), (485, 370, .9), (470, 376, .5), (463, 379, .2)],
         [(503, 352, 1.4), (487, 358, 1.1), (475, 363, .9), (461, 370, .4)], [(476, 353, 1.4), (465, 358, 1.4), (455, 363, .5), (447, 369, .2)], [(555, 340, 1.4), (553, 348, .9)], [(547, 341, 1.4), (535, 349, .9)],
         [(558, 345, .3), (554, 355, .3), (552, 360, .2)], [(550, 362, .2), (546, 370, .2)]]
NOTCH = [[(600, 260, 3.4), (599, 268, 2.4), (597, 278, .6)]]


def drawn(c, r, lines, rag=0.0):
    """0..1: how much the points seen at (c, r) lie on the lines"""
    out = np.zeros(c.shape)
    for L in lines:
        for (x0, y0, w0), (x1, y1, w1) in zip(L[:-1], L[1:]):
            dx, dy = x1 - x0, y1 - y0; t = np.clip(((c - x0) * dx + (r - y0) * dy) / (dx * dx + dy * dy), 0, 1); d = np.hypot(c - x0 - t * dx, r - y0 - t * dy)
            out = np.maximum(out, smooth(.45, -.35, d - (w0 + (w1 - w0) * t) + rag))
    return out


def mountain(col, na=2600, nr=900):
    prof = solve(profiles())
    phi = np.linspace(-math.pi, math.pi, na, endpoint=False) if not fc.PLAIN else np.concatenate([np.linspace(-math.pi - .14, .1, na - 150, endpoint=False), np.linspace(.1, math.pi - .14, 150, endpoint=False)])      # (the page: fine where the street sees it)
    t = np.linspace(0, 1, nr)
    r = 30 + (R_MAX - 30) * (0.40 * t + 0.60 * t ** 2.6)
    P, R = np.meshgrid(phi, r, indexing='ij')
    h, bed = relief(P, R, prof)
    x, y = X0 + R * np.cos(P), D0 + R * np.sin(P)
    # the small side cones on its flanks
    rg = np.random.default_rng(5)
    for i in range(22):
        t = math.radians(rg.uniform(-40, 220)); r_ = rg.uniform(3300, 6900); rr_ = rg.uniform(170, 420); d_ = np.hypot(x - X0 - r_ * math.cos(t), y - D0 - r_ * math.sin(t)) / rr_
        if (d_ < 1).any():
            h = h + rr_ * 0.50 * (smooth(1.0, 0.22, d_) - 0.55 * smooth(0.26, 0.0, d_))
    # the lakes round the foot, on three sides, and the lights of their shores
    lake = np.zeros(h.shape); shore = np.zeros(h.shape)
    for deg_, r_, a_, b_ in ((26, 5900, 900, 330), (60, 6300, 640, 260), (100, 6000, 1050, 330), (136, 6300, 720, 340), (168, 5900, 820, 280), (208, 5900, 900, 330), (322, 5900, 820, 320), (350, 6500, 560, 260), (118, 7300, 700, 260), (232, 7000, 620, 260)):
        t = math.radians(deg_); dx, dy = x - X0 - r_ * math.cos(t), y - D0 - r_ * math.sin(t); u_, v_ = -dx * math.sin(t) + dy * math.cos(t), dx * math.cos(t) + dy * math.sin(t)
        e = np.sqrt((u_ / a_) ** 2 + (v_ / b_) ** 2) + 1.25 * (fbm2(x / 480, y / 480, 71, 0, 5) - 0.5); m = smooth(1.03, 0.94, e); near = e < 1.6
        if near.any():
            lv = np.percentile(h[e < 1.0], 12); k = smooth(1.55, 1.0, e); h = h * (1 - k) + lv * k; lake = np.maximum(lake, m); shore = np.maximum(shore, smooth(1.5, 1.06, e) * (1 - m))
    # the slope, for the scree and where snow holds
    dr = np.gradient(h, r, axis=1)
    sn = np.array(SNOW, float); deg = np.degrees(P) % 360
    line, carry = np.interp(deg, sn[:, 0], sn[:, 1]), np.interp(deg, sn[:, 0], sn[:, 2])
    u = (P / (2 * math.pi)) % 1.0; q = np.log(R / 100.0)
    streak = fbm2(u * 150, q * 2.2, 51, 150, 4) - 0.5                     # drawn out down the slope
    patch = fbm2(u * 46, q * 6.0, 52, 46, 5) - 0.5
    grain = fbm2(u * 700, q * 60, 53, 700, 2) - 0.5
    s = h + carry * (bed - 0.52) * 1.5 + 780 * streak + 520 * patch + 170 * grain - line
    snow = smooth(-26, 26, s)
    # the couloirs: long thin tongues down the shaded side, each its own length
    uu = u + 0.0035 * (fbm2(u * 30, q * 1.6, 55, 30, 2) - 0.5)
    for f, sd, wd in ((46, 56, 0.90), (97, 57, 0.925)):
        cw = 1 - np.abs(2 * noise2(uu * f, 0 * u + 0.5, sd, f) - 1)
        end = line - carry * (0.1 + 1.35 * noise2(uu * f * 2, 0 * u + 9.5, sd + 4, f * 2))
        side = smooth(250, 268, deg) + smooth(28, 10, deg) + 0.5 * smooth(195, 215, deg) * smooth(262, 250, deg)
        body = smooth(wd - 0.10, wd - 0.02, cw - 0.10 * smooth(end + 700, end, h) + 0.22 * streak + 0.05 * grain) * smooth(end - 60, end + 60, h + 300 * grain)
        snow = np.maximum(snow, body * np.clip(side, 0, 1))
    snow = np.where(R < RIM * 1.02, np.maximum(snow, smooth(0.35, 0.75, 0.5 + patch + 0.2 * grain)), snow)
    snow = snow * (1 - smooth(0.25, 0.55, islands(u, q, h, deg)))
    # towards the street, past the arete, the painter's own: lilac couloirs, the lit patch by the notch and its tongue
    c_, r_ = fc.seen(np.stack([x, y, h], -1)); rag = 2.2 * streak + 1.3 * grain; zone = smooth(-3, 2, deg - arete(R)) * (y < D0 + 60) * smooth(250, 262, deg)
    snow = snow * (1 - zone) + np.maximum(drawn(c_, r_, STREAKS, rag), 0) * zone
    tg = drawn(c_, r_, CREAM, 1.5 * rag) * (y < D0) * smooth(240, 250, deg) * (R > RIM * .97); snow = np.maximum(snow, tg); notch_ = drawn(c_, r_, NOTCH, rag) * (y < D0) * (R > RIM * .97)
    full = np.maximum(snow, smooth(2380, 2700, h + 700 * streak + 260 * patch) * smooth(6, -1, deg - arete(R) + 10 * streak) * smooth(150, 195, deg) * (1 - smooth(0.25, 0.55, islands(u, q, h, deg))))
    gk = np.exp(-0.5 * (np.arange(-20, 21) / 9.0) ** 2); gk /= gk.sum(); hs = sum(w_ * np.roll(h, i_ - 20, 0) for i_, w_ in enumerate(gk)); k_ = 0.88 * smooth(0.25, 0.9, full) * smooth(260, 480, R); h = h * (1 - k_) + (hs + 7.0) * k_
    # how each slope turns to the glow low in the west
    # the last light on the snow (the painter's flat peach against the violet of the shade): what faces it, up to the arete
    vx = np.gradient(x, axis=0), np.gradient(y, axis=0), np.gradient(h, axis=0)
    wx = np.gradient(x, axis=1), np.gradient(y, axis=1), np.gradient(h, axis=1)
    nx, ny, nz = vx[1] * wx[2] - vx[2] * wx[1], vx[2] * wx[0] - vx[0] * wx[2], vx[0] * wx[1] - vx[1] * wx[0]
    nl = np.sqrt(nx ** 2 + ny ** 2 + nz ** 2) * np.sign(nz)
    d2 = np.array([-.80, .10, .36]); d2 /= np.linalg.norm(d2); turn = np.clip(0.5 + 0.5 * (nx * d2[0] + ny * d2[1] + nz * d2[2]) / nl, 0, 1)
    az, el = math.radians(-4), math.radians(17)
    face = (-nx * math.cos(az) * math.cos(el) + ny * math.sin(az) * math.cos(el) + nz * math.sin(el)) / nl
    lit = smooth(-0.02, 0.08, face + 0.25 * streak + 0.10 * grain) * smooth(5, -4, deg - arete(R) + 26 * streak) * smooth(75, 120, deg)
    crown = smooth(520, 380, R) * smooth(3, -3, deg - arete(R) + 14 * streak) * smooth(150, 180, deg)      # the summit's broad white shoulder
    lit = np.maximum(lit, crown * smooth(-0.25, -0.05, face)); snow = np.maximum(snow, crown)
    lit = np.maximum(lit, tg * 0.92) * (1 - notch_)
    lit = lit * smooth(1950, 2350, h + 900 * streak); pocket = smooth(0.60, 0.69, fbm2(u * 64, q * 3.4, 107, 64, 3)) * smooth(3300, 2900, h) * smooth(400, 700, R)
    # one broad field of snow under the summit, ragged only below
    field = smooth(2380, 2700, h + 700 * streak + 260 * patch) * smooth(6, -1, deg - arete(R) + 10 * streak) * smooth(150, 195, deg) * (1 - smooth(0.25, 0.55, islands(u, q, h, deg)))
    snow = np.maximum(snow, field); lit = np.maximum(lit, field * smooth(-0.40, -0.16, face + 0.2 * streak)) * (1 - .9 * notch_)
    lit = lit * (1 - 0.75 * pocket)
    # towards the street nothing is left to chance: the face as painted
    front = smooth(168, 180, deg) * (y < D0 + 260); lc = np.array(LOWER, float); cut = np.interp(c_, lc[:, 0], lc[:, 1]); rg_ = 3.0 * grain + 2.0 * streak
    day = smooth(.5, -.5, r_ - cut + rg_) * smooth(461, 463, c_) * smooth(604, 602, c_) * (1 - drawn(c_, r_, ROCKS, .5 * rg_)) * (1 - notch_); day = np.maximum(day, tg)
    vio = np.maximum(np.maximum(drawn(c_, r_, LILAC, .5 * rg_), drawn(c_, r_, STREAKS, .5 * rg_)), notch_)
    snow = snow * (1 - front) + np.maximum(day, vio) * front; lit = lit * (1 - front) + day * front
    h = h + 15.0 * snow * smooth(200, 400, R)                              # its thickness: an edge that throws a shadow
    # cool shade along the drifts' edges; away from the painter's side the light is plainer
    k_ = np.exp(-0.5 * (np.arange(-4, 5) / 2.0) ** 2); k_ /= k_.sum(); bl = sum(w_ * np.roll(snow, i_ - 4, 0) for i_, w_ in enumerate(k_)); bl = sum(w_ * np.roll(bl, i_ - 4, 1) for i_, w_ in enumerate(k_))
    c_edge = smooth(0.04, 0.45, bl) * (1 - snow); lit = lit * (1 - 0.72 * smooth(0.97, 0.68, bl) * smooth(0.5, 0.8, snow)) * (0.66 + 0.34 * smooth(188, 226, deg))
    # rock: dark basalt, red scoria high up, grey scree in the beds, then the forest's skirt
    n1 = fbm2(u * 60, q * 9, 61, 60, 4); n2 = fbm2(u * 300, q * 3, 62, 300, 3)
    basalt, scoria, scree = lin((108, 76, 90)), lin((122, 74, 82)), lin((158, 116, 120))
    n5 = fbm2(u * 520, q * 5, 66, 520, 3); c = basalt * (0.42 + 0.72 * n2[..., None] + 0.45 * n5[..., None])
    a = (smooth(0.45, 0.72, n1) * smooth(1500, 2600, h) * 0.6)[..., None]; c = c * (1 - a) + scoria * a
    a = (smooth(0.5, 0.9, bed) * 0.45)[..., None]; c = c * (1 - a) + scree * a
    belt = fbm2(u * 70, q * 2.2, 81, 70, 4); wood = smooth(40, -40, h - 1640 + 1500 * (belt - 0.5) - 260 * (bed - 0.4) + 300 * (n2 - 0.5)); glade = smooth(0.60, 0.64, fbm2(x / 520, y / 520, 82, 0, 4)) * smooth(900, 1200, h); wood = wood * (1 - 0.85 * glade)

    n3 = np.clip(0.55 * fbm2(x / 70, y / 70, 63, 0, 3) + 0.75 * fbm2(x / 420, y / 420, 65, 0, 3) - 0.15 - 0.22 * bed, 0, 1)[..., None]
    c = c * (1 - wood[..., None]) + (lin((84, 88, 104)) * (0.02 + 3.1 * n3 ** 1.7)) * wood[..., None]
    field = smooth(720, 420, h) * smooth(0.50, 0.55, fbm2(x / 620, y / 620, 64, 0, 4))
    c = c * (1 - field[..., None]) + lin((150, 108, 104)) * (0.6 + 0.8 * n3) * field[..., None]
    sh_ = (shore ** 3 * .55)[..., None]; c = c * (1 - sh_) + lin((186, 134, 130)) * sh_
    c = c * (1 - lake[..., None]) + lin((150, 92, 110)) * lake[..., None]
    c = c * (1 + 0.55 * smooth(2300, 1500, h))[..., None]                   # (the land under it catches the whole sky)
    fresh, old = lin((250, 236, 232)), lin((226, 192, 196))
    a = np.clip(0.5 * smooth(3000, 2300, h) + 0.6 * smooth(0.45, 0.8, 0.5 + patch), 0, 1)[..., None]
    sc = (fresh * (1 - a) + old * a) * (np.array([0.80, 0.70, 0.90]) * (1 - lit[..., None]) + lit[..., None])                    # (packed and blue on the shaded side)
    c = c * (1 - 0.5 * c_edge)[..., None]                                   # (the rock in the shadow of the drift)
    c = c * (1 - snow[..., None]) + sc * snow[..., None]
    v = np.stack([x, y, h], -1).reshape(-1, 3)
    i = np.arange(na)[:, None] * nr + np.arange(nr - 1)[None]; j = (np.arange(na)[:, None] + 1) % na * nr + np.arange(nr - 1)[None]
    f = np.stack([i, i + 1, j + 1, j], -1).reshape(-1, 4)
    # the crater's floor
    k = len(v); v = np.vstack([v, [[X0, D0, h[:, 0].mean()]]])
    c = np.vstack([c.reshape(-1, 3), c[:, 0].mean(0)[None]])
    ii = np.arange(na) * nr; jj = (np.arange(na) + 1) % na * nr
    ob = _with_fan(col, v, f, k, ii, jj)
    if fc.PLAIN:                                                          # the glb is shown as it is: the last light and the haze of the painting's eye in its colours
        L_ = lambda q: np.append(q.ravel(), q.ravel()[:nr].mean())[:, None]
        tn, sn_, lt, zz = L_(smooth(.30, .95, turn)), L_(snow), L_(lit), L_(h); d_ = L_(np.sqrt(x ** 2 + y ** 2 + h ** 2))
        g_ = (c @ np.array([.3, .5, .2]))[:, None]; rel = np.clip(g_ / np.median(g_[zz[:, 0] < 2400]), .45, 1.9) ** .55
        rock = lin((74, 53, 68)) * (.36 + 1.02 * tn) * rel; shade = lin((142, 106, 136)) * (.55 + .9 * tn)
        glow_ = lin((246, 200, 166)) * smooth(1900, 3000, zz) + lin((236, 158, 148)) * (1 - smooth(1900, 3000, zz)); k = smooth(.15, .8, lt)
        c = rock * (1 - sn_) + (shade * (1 - k) + glow_ * (.72 + .36 * tn) * k) * sn_
        a = 1 - np.exp(-2.6e-5 * d_); c = c * (1 - a) + lin((126, 78, 94)) * a
        a = smooth(2500, 350, zz) ** 1.25 * (1 - np.exp(-4.2e-4 * np.minimum(d_, 6500))); c = c * (1 - a) + lin((112, 87, 103)) * a
    fc.set_colour(ob, c)
    fc.set_value(ob, np.append(snow.ravel(), 1.0), 'snow'); fc.set_value(ob, np.append(lit.ravel(), 0.0), 'lit'); fc.set_value(ob, np.append(turn.ravel(), 0.5), 'turn')
    fc.set_value(ob, np.append(np.maximum(wood * (1 - field) * (1 - lake), 0).ravel(), 0.0), 'wood'); fc.set_value(ob, np.append(lake.ravel(), 0.0), 'lake'); fc.set_value(ob, np.append(shore.ravel(), 0.0), 'shore')
    ob.data.materials.append(rock_material())
    ob['kind'] = 'solid'
    return ob, prof


def _with_fan(col, v, quads, k, ii, jj):
    """quads and the crater's fan of triangles in one mesh"""
    me = bpy.data.meshes.new('fuji')
    nq, nt = len(quads), len(ii)
    loops = np.concatenate([quads.ravel(), np.stack([np.full(nt, k), ii, jj], -1).ravel()]).astype(np.int32)
    me.vertices.add(len(v)); me.vertices.foreach_set('co', v.astype(np.float32).ravel())
    me.loops.add(len(loops)); me.loops.foreach_set('vertex_index', loops)
    me.polygons.add(nq + nt)
    me.polygons.foreach_set('loop_start', np.concatenate([np.arange(nq) * 4, nq * 4 + np.arange(nt) * 3]).astype(np.int32))
    me.update(calc_edges=True)
    me.polygons.foreach_set('use_smooth', np.ones(nq + nt, bool))
    ob = bpy.data.objects.new('fuji', me); col.objects.link(ob)
    return ob


def haze(n, surface, low=(112, 87, 103), high=(126, 78, 94), k=1.0):
    """the aerial haze: thin with distance everywhere, thick in the basin (its top at ~1.9 km), none from close by"""
    z = n.sep(n.pos())[2]; d = fc.distance(n)
    air = n.math('SUBTRACT', 1.0, n.math('EXPONENT', n.math('MULTIPLY', d, -2.6e-5 * k)))
    # from above, the ray crosses less of the basin's haze
    zc = n.math('ADD', z, n.math('MULTIPLY', n.sep(n.new('ShaderNodeNewGeometry').outputs['Incoming'])[2], d))
    f = n.math('DIVIDE', n.math('MAXIMUM', n.math('SUBTRACT', 1900.0, z), 1.0), n.math('MAXIMUM', n.math('ABSOLUTE', n.math('SUBTRACT', zc, z)), 1.0))
    f = n.mix(n.smooth(300.0, 1500.0, zc), (1.0, 1.0, 1.0, 1.0), n.comb(*[n.math('MULTIPLY', n.math('MINIMUM', f, 1.0), 0.46)] * 3))
    seen = n.sep(f)[0]
    basin = n.math('MULTIPLY', n.math('POWER', n.smooth(2500.0, 350.0, z), 1.25),
                   n.math('SUBTRACT', 1.0, n.math('EXPONENT', n.math('MULTIPLY', n.math('MULTIPLY', n.math('MINIMUM', d, 6500.0), seen), -4.2e-4 * k))))
    pool = n.smooth(0.50, 0.70, n.noise(n.pos(), 1 / 1500.0, 6, 0.62, 0.6)); pool = n.math('MULTIPLY', n.math('MULTIPLY', pool, n.smooth(820.0, 260.0, z)), n.smooth(900.0, 2600.0, zc))
    surface = n.mixs(n.math('MULTIPLY', pool, 0.62), surface, n.emit(glow((166, 108, 124))))
    s = n.mixs(air, surface, n.emit(glow(high)))
    return n.mixs(basin, s, n.emit(glow(low)))


def rock_material():
    m, n = fc.material('fuji_rock_snow')
    col, snow = n.attr('Col'), n.attr('snow', 'Fac')
    p = n.pos()
    near = n.math('MULTIPLY', n.smooth(7000.0, 3200.0, fc.distance(n)), n.smooth(1250.0, 2000.0, n.sep(p)[2])); px, py, pz = n.sep(p); ox, oy = n.math('SUBTRACT', px, X0), n.math('SUBTRACT', py, D0); rr = n.math('SQRT', n.math('ADD', n.math('MULTIPLY', ox, ox), n.math('MULTIPLY', oy, oy)))
    wob = n.math('MULTIPLY', n.math('SUBTRACT', n.noise(p, 0.0045, 4, 0.6), 0.5), 0.10)
    def down(k, kz, det):                                                 # spurs and gullies that run down from the summit, whatever the side
        t = n.new('ShaderNodeTexNoise', noise_type='RIDGED_MULTIFRACTAL'); t.inputs['Scale'].default_value = 1.0; t.inputs['Detail'].default_value = det; t.inputs['Roughness'].default_value = 0.55; t.inputs['Offset'].default_value = 1.0
        n.put(t.inputs['Vector'], n.comb(n.math('MULTIPLY', n.math('ADD', n.math('DIVIDE', ox, rr), wob), k), n.math('MULTIPLY', n.math('ADD', n.math('DIVIDE', oy, rr), wob), k), n.math('MULTIPLY', pz, kz))); return n.math('MULTIPLY_ADD', t.outputs[0], 0.69, -0.2, clamp=True)
    spur, rill = down(9.0, 0.0016, 5), down(34.0, 0.0050, 4)
    chip = n.new('ShaderNodeTexVoronoi', feature='F1'); n.put(chip.inputs['Vector'], n.vmath('MULTIPLY', p, (1.0, 1.0, 1.6))); chip.inputs['Scale'].default_value = 1 / 26.0; stone = n.sep(chip.outputs['Color'])[0]
    crumb = n.math('MULTIPLY_ADD', spur, 0.54, n.math('MULTIPLY_ADD', rill, 0.34, n.math('MULTIPLY', stone, 0.12)))          # what only shows from near by
    fine = n.noise(p, 0.022, 6, 0.65); veins = n.noise(p, 0.006, 5, 0.6, 1.2)
    broken = n.smooth(0.44, 0.56, n.math('MULTIPLY_ADD', n.math('SUBTRACT', fine, 0.5), 0.30, snow))
    soft = n.math('MULTIPLY_ADD', snow, 0.84, n.math('MULTIPLY_ADD', fine, 0.45, n.math('MULTIPLY_ADD', rill, -0.10, -0.075)))
    crisp = n.smooth(0.50, 0.545, soft); broken = n.math('ADD', n.math('MULTIPLY', broken, n.math('SUBTRACT', 1.0, near)), n.math('MULTIPLY', crisp, near))      # near by, a sharp edge of snow lying between the ribs
    c = n.mix(1.0, col, n.ramp(fine, [(0.25, (150, 150, 150)), (0.75, (255, 255, 255))]), 'MULTIPLY')
    c = n.mix(n.math('MULTIPLY', n.smooth(0.55, 0.7, veins), n.math('SUBTRACT', 0.5, n.math('MULTIPLY', snow, 0.45))), c, rgba((150, 104, 104)))
    # the woods, crown by crown; the clearings' lanes
    wood = n.attr('wood', 'Fac'); tr = n.new('ShaderNodeTexVoronoi'); n.put(tr.inputs['Vector'], p); tr.inputs['Scale'].default_value = 1 / 34.0; big = n.noise(p, 1 / 520.0, 4, 0.65)
    crown = n.ramp(n.math('MULTIPLY_ADD', tr.outputs['Distance'], -0.7, n.math('MULTIPLY_ADD', big, 1.5, 0.05)), [(0.20, (92, 82, 128)), (0.42, (190, 166, 190)), (0.60, (255, 236, 226)), (0.80, (255, 255, 240))])
    c = n.mix(wood, c, n.mix(1.0, c, crown, 'MULTIPLY'))
    z_ = n.math('MULTIPLY_ADD', n.sep(p)[2], 1 / 36.0, n.math('MULTIPLY', veins, 7.0)); st = n.smooth(0.0, 0.5, n.math('ABSOLUTE', n.math('SUBTRACT', n.math('FRACT', z_), 0.5))); bare = n.math('MULTIPLY', n.math('SUBTRACT', 1.0, broken), n.smooth(1500.0, 2100.0, n.sep(p)[2])); sk = n.math('MULTIPLY_ADD', n.math('MULTIPLY', st, n.math('MULTIPLY', bare, n.math('SUBTRACT', 1.0, wood))), -0.38, 1.10)
    c = n.mix(1.0, c, n.comb(sk, sk, sk), 'MULTIPLY')                       # beds of lava, one on another
    b = n.new('ShaderNodeBump'); n.put(b.inputs['Strength'], n.math('MULTIPLY_ADD', near, 0.25, 0.75)); b.inputs['Distance'].default_value = 26.0
    n.put(b.inputs['Height'], n.math('ADD', n.math('ADD', fine, n.math('MULTIPLY_ADD', broken, 0.25, n.math('MULTIPLY', n.math('MULTIPLY', st, bare), -0.30))), n.math('MULTIPLY', n.noise(n.vmath('MULTIPLY', p, (1.0, 1.0, 3.2)), 0.045, 4, 0.7, 0.8), 0.55)))
    hh = b.inputs['Height'].links[0].from_socket; n.put(b.inputs['Height'], n.math('MULTIPLY_ADD', n.math('MULTIPLY', n.math('MULTIPLY', crumb, near), n.math('SUBTRACT', 1.0, n.math('MULTIPLY', broken, 0.96))), 1.7, hh))
    face = n.ramp(crumb, [(0.26, (132, 120, 150)), (0.42, (178, 164, 182)), (0.58, (220, 208, 214)), (0.76, (255, 250, 244))]); c = n.mix(n.math('MULTIPLY', near, n.math('SUBTRACT', 1.0, n.math('MULTIPLY', broken, 0.75))), c, n.mix(1.0, n.mix(0.4, c, rgba((150, 118, 128))), face, 'MULTIPLY'))
    s = n.new('ShaderNodeBsdfPrincipled')
    n.put(s.inputs['Base Color'], c); n.put(s.inputs['Normal'], b.outputs[0])
    n.put(s.inputs['Roughness'], n.math('SUBTRACT', 0.95, n.math('MULTIPLY', broken, 0.35)))
    s.inputs['Specular IOR Level'].default_value = 0.15
    # the snow's own relief: runnels, wind ripples, small shelves, turned to or from the light
    lit = n.vmath('DOT_PRODUCT', b.outputs[0], tuple(Vector((-0.86, -0.28, 0.42)).normalized()), out=1); lit = n.math('MULTIPLY_ADD', n.smooth(0.02, 0.62, lit), n.math('MULTIPLY_ADD', near, 0.56, 0.16), n.math('MULTIPLY_ADD', near, -0.50, 0.95))
    g = n.mix(n.smooth(3000.0, 1900.0, n.sep(p)[2]), glow((245, 198, 162)), glow((236, 156, 148)))
    g = n.mix(1.0, g, n.ramp(n.math('MULTIPLY_ADD', n.noise(n.vmath('MULTIPLY', p, (1.0, 1.0, 0.25)), 0.012, 5, 0.7), 0.6, n.math('MULTIPLY', fine, 0.4)), [(0.36, (188, 150, 172)), (0.50, (246, 236, 236)), (0.66, (255, 255, 255))]), 'MULTIPLY')
    g = n.mix(n.math('MULTIPLY', n.math('MULTIPLY_ADD', near, 0.22, 0.10), n.smooth(0.62, 0.34, n.math('MULTIPLY_ADD', rill, 0.55, n.math('MULTIPLY', spur, 0.45)))), g, glow((150, 104, 148)))      # cool in the hollows
    a = n.new('ShaderNodeAddShader'); n.t.links.new(s.outputs[0], a.inputs[0])
    n.t.links.new(n.emit(g, n.math('MULTIPLY', n.math('MULTIPLY', n.math('MULTIPLY', n.attr('lit', 'Fac'), broken), lit), 1.24)), a.inputs[1])
    nd = n.vmath('DOT_PRODUCT', b.outputs[0], tuple(Vector((-.80, .10, .36)).normalized()), out=1); nd = n.math('MULTIPLY_ADD', nd, 0.55, n.math('MULTIPLY_ADD', n.attr('turn', 'Fac'), 0.75, -0.02))
    tone = n.ramp(nd, [(0.34, glow((40, 30, 58))) , (0.56, glow((74, 52, 82))) , (0.76, glow((124, 80, 98))) , (0.96, glow((176, 110, 112))) ])
    dusk = n.emit(n.mix(1.0, tone, face, 'MULTIPLY'), n.math('MULTIPLY', n.math('MULTIPLY', near, 0.78), n.math('SUBTRACT', 1.0, broken)))
    a2 = n.new('ShaderNodeAddShader'); n.t.links.new(a.outputs[0], a2.inputs[0]); n.t.links.new(dusk, a2.inputs[1]); a = a2      # the whole sky lights the rock
    # the lakes keep the sky's last colour; windows along their shores
    sky = fc.sky_of(n, n.vmath('REFLECT', fc.view_dir(n), (0.0, 0.0, 1.0)))
    w = n.mixs(n.attr('lake', 'Fac'), a.outputs[0], n.emit(n.mix(n.math('MULTIPLY_ADD', n.noise(n.vmath('MULTIPLY', p, (0.004, 0.02, 0.0)), 1.0, 3), 0.45, 0.42), glow((116, 80, 108)), sky), n.math('MULTIPLY_ADD', n.smooth(0.3, 1.0, n.attr('lake', 'Fac')), -0.35, 1.25)))
    v = n.new('ShaderNodeTexVoronoi'); n.put(v.inputs['Vector'], p); v.inputs['Scale'].default_value = 1 / 60.0
    dot = n.math('MULTIPLY', n.smooth(0.17, 0.09, v.outputs['Distance']), n.math('MULTIPLY', n.smooth(0.25, 0.5, n.attr('shore', 'Fac')), n.math('GREATER_THAN', n.sep(v.outputs['Color'])[0], 0.62)))
    q = n.new('ShaderNodeAddShader'); n.t.links.new(w, q.inputs[0]); n.t.links.new(n.emit(glow((255, 168, 104)), n.math('MULTIPLY', dot, 2.2)), q.inputs[1])
    # the plain's far edge melts into the evening air
    x, y, z = n.sep(p); r = n.math('SQRT', n.math('ADD', n.math('POWER', n.math('SUBTRACT', x, X0), 2.0), n.math('POWER', n.math('SUBTRACT', y, D0), 2.0)))
    edge = n.smooth(7300.0, 8600.0, n.math('ADD', r, n.math('MULTIPLY', n.math('SUBTRACT', big, 0.5), 1500.0)))
    n.out(n.mixs(edge, haze(n, q.outputs[0]), n.new('ShaderNodeBsdfTransparent').outputs[0]))
    return m


# ---------------------------------------------------------------- the clouds
# where street.js rests its three banks: (scene x, y, w, h, the sheet's x)
BANKS = dict(b1=(356, 372, 285, 75, 0), b2=(669, 365, 180, 88, 287), b3=(635, 418, 55, 20, 469))
LOW1 = [(33, 60), (43, 59), (55, 51), (68, 48), (79, 41), (90, 33), (110, 33), (123, 37), (126, 46), (138, 44), (150, 49), (160, 59), (190, 63)]
LOW2 = [(155, 47), (170, 41), (187, 36), (200, 28), (213, 33), (227, 38), (247, 45), (280, 52)]
LOW3 = [(1, 80), (23, 74), (36, 67), (46, 64), (56, 54), (67, 51), (82, 54), (96, 47), (112, 54, ), (118, 51), (136, 42), (152, 42), (166, 50), (180, 59)]


def cloud_masks():
    sheet = fc.pixels(os.path.join(fc.ROOT, 'assets', 'fuji_clouds.webp'))
    im = bpy.data.images.load(os.path.join(fc.ROOT, 'assets', 'fuji_clouds.webp')); w, h = im.size
    a = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(a); bpy.data.images.remove(im)
    a = a.reshape(h, w, 4)[::-1, :, 3] >= 0.5
    out = []
    def under(m, line):
        l = np.array(line, float); x = np.arange(m.shape[1]) + 0.5
        t = np.interp(x, l[:, 0], l[:, 1], left=1e9, right=1e9)
        return m & (np.arange(m.shape[0])[:, None] + 0.5 >= t[None])
    cut = {k: a[:hh, sx:sx + ww].copy() for k, (x, y, ww, hh, sx) in BANKS.items()}
    def shift(k, m, dy=0):
        x, y = BANKS[k][:2]; r, c = np.nonzero(m); return np.stack([c + x + 0.5, r + y + 0.5], 1)
    m1, m2 = cut['b1'], cut['b2']
    c, d, f = under(m1, LOW1), under(m1, LOW2), under(m2, LOW3)
    yy = np.arange(75)[:, None]
    base1 = np.interp(np.arange(285), [0, 20, 40, 75, 100, 150, 225, 284], [42, 51, 56, 54, 47, 43, 36, 34])
    up1 = m1 & (yy < base1[None]) & ~(d & (yy > base1[None] - 3))
    base2 = np.interp(np.arange(180), [0, 40, 100, 130, 180], [50, 53, 55, 50, 43])
    up2 = (m2 & (np.arange(88)[:, None] < base2[None]))
    return [('upper_left', shift('b1', up1), 1.0), ('lower_left', shift('b1', c), 0.90), ('lower_mid', shift('b1', d), 0.92),
            ('upper_right', shift('b2', up2), 1.0), ('lower_right', shift('b2', f), 0.90), ('small', shift('b3', cut['b3']), 0.94)]


def inside(P, h, w, x0, y0):
    m = np.zeros((h + 2, w + 2), bool); ij = np.round(P - 0.5).astype(int); m[ij[:, 1] - y0 + 1, ij[:, 0] - x0 + 1] = True
    return m


def pack(P, rng):
    """discs inside the outline (its pixels' centres P) that fill it: (x, y, radius), biggest first; and the distance map"""
    x0, y0 = np.floor(P.min(0)).astype(int); w, h = np.ceil(P.max(0)).astype(int) - (x0, y0)
    m = inside(P, h, w, x0, y0)
    edge = np.zeros_like(m)
    for ax, s in ((0, 1), (0, -1), (1, 1), (1, -1)):
        edge |= np.roll(m, s, ax) & ~m
    E = np.argwhere(edge)[:, ::-1].astype(float); Q = np.argwhere(m)[:, ::-1].astype(float)
    d = np.concatenate([np.sqrt(((q[:, None] - E[None]) ** 2).sum(-1)).min(1) for q in np.array_split(Q, 40)]) - 0.35
    left = np.ones(len(Q), bool); discs = []
    while left.any() and len(discs) < 900:
        i = int(np.argmax(np.where(left, d + rng.random(len(d)) * 0.4, -1)))
        if d[i] < 0.6:
            break
        # a painted cumulus is a heap of round heads, not one big ball: keep the discs under 13 px
        r = min(d[i], 13.0); discs.append((*Q[i], r))
        left &= ((Q - Q[i]) ** 2).sum(1) > (0.80 * r) ** 2
    dm = np.zeros(m.shape); qi = Q.astype(int); dm[qi[:, 1], qi[:, 0]] = d
    off = np.array([x0 - 0.5, y0 - 0.5])
    return np.array(discs), dm, off


def flank_depth(prof, col_, row):
    """how deep the eye's ray meets the mountain"""
    D = np.linspace(2500, 9800, 1460)
    x, y, z = (col_ - fc.CX) * D / fc.F, D, fc.EYE - (row - fc.CY) * D / fc.F
    h, _ = relief(np.arctan2(y - D0, x - X0), np.hypot(x - X0, y - D0), prof)
    k = np.nonzero(h > z)[0]
    return D[k[0]] if len(k) else 9800.0


def clouds(col, prof):
    rng = np.random.default_rng(7); obs = []
    ico = _ico(2)
    mat = cloud_material()
    for name, P, near in cloud_masks():
        discs, dm, off = pack(P, rng)
        q = P[:: max(1, len(P) // 60)]
        D = min(flank_depth(prof, a, b) for a, b in q)
        rad = np.percentile(discs[:, 2], 99)
        D = min(D * 0.97, 7000.0) * near
        px = D / fc.F
        balls = []
        look_r = lambda x, y: dm[int(np.clip(round(y), 0, dm.shape[0] - 1)), int(np.clip(round(x), 0, dm.shape[1] - 1))]
        for x, y, r in discs:
            balls.append((x, y, 0.0, r))
            if r > 2.2:
                for _ in range(4):                                        # its depth: it rolls on behind and before, never in rows
                    dz = rng.uniform(-2.9, 2.9) * r; rr = r * (1.05 - 0.19 * abs(dz) / r) * rng.uniform(0.75, 1.1)
                    jx, jy = x + rng.uniform(-.6, .6) * r, y + rng.uniform(0, .45) * r; rr = min(rr, look_r(jx, jy))
                    if rr > 1.4:
                        balls.append((jx, jy, dz, rr))
        B = np.array(balls); B[:, 0] += off[0]; B[:, 1] += off[1]
        v, f = ico; k = len(v)
        V = (v[None] * B[:, 3, None, None] + np.stack([B[:, 0], B[:, 2], -B[:, 1]], 1)[:, None]).reshape(-1, 3)   # in px, z up
        T = (f[None] + (np.arange(len(B)) * k)[:, None, None]).reshape(-1, 3)
        tmp = fc.mesh('tmp', V, T, col)
        md = tmp.modifiers.new('r', 'REMESH'); md.mode = 'VOXEL'; md.voxel_size = 0.42 if __name__ == '__main__' else 0.7
        sm = tmp.modifiers.new('s', 'SMOOTH'); sm.factor = 0.5; sm.iterations = 6
        t1 = bpy.data.textures.new('puffs', 'VORONOI'); t1.noise_scale = 9.0; t3 = bpy.data.textures.new('puffs', 'VORONOI'); t3.noise_scale = 4.3; t4 = bpy.data.textures.new('puffs', 'VORONOI'); t4.noise_scale = 2.1
        t2 = bpy.data.textures.new('wisps', 'CLOUDS'); t2.noise_scale = 2.2; t2.noise_depth = 4
        for t, s, mid in ((t1, -3.4, 0.42), (t3, -1.5, 0.45), (t4, -0.45, 0.48), (t2, 0.18, 0.5)):
            dd = tmp.modifiers.new('d', 'DISPLACE'); dd.texture = t; dd.strength = s; dd.mid_level = mid
        dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(tmp.evaluated_get(dg))
        bpy.data.objects.remove(tmp)
        n = len(me.vertices); a = np.empty(n * 3, np.float32); me.vertices.foreach_get('co', a); a = a.reshape(-1, 3)
        nn = np.empty(n * 3, np.float32); me.vertices.foreach_get('normal', nn); nn = nn.reshape(-1, 3)
        # the light on it: from the upper left; the under side in the blue of the shade
        top, bot = a[:, 2].max(), a[:, 2].min()
        lx = np.interp(a[:, 0], *local(a, 'top')); lb = np.interp(a[:, 0], *local(a, 'bot'))
        t = np.clip((a[:, 2] - lb) / np.maximum(lx - lb, 3.0), 0, 1)
        l = np.array([-0.62, -0.18, 0.76]); l /= np.linalg.norm(l)
        k = 0.5 + 0.5 * (0.40 * nn + 0.60 * calm(a, nn)) @ l
        big = np.clip((lx - lb) / 40.0, 0.35, 1.0)
        g = 0.56 * k ** 1.5 + 0.52 * t ** 1.5 - 0.06 + 0.07 * (1 - big)
        # its side to the right turns away from the last light
        w = (a[:, 0] - a[:, 0].min()) / np.ptp(a[:, 0]); g -= 0.10 * smooth(0.45, 1.0, w)
        fc_row = -a[:, 2]
        out = np.stack([(a[:, 0] - fc.CX) * (D + a[:, 1] * px) / fc.F, D + a[:, 1] * px, fc.EYE - (fc_row - fc.CY) * (D + a[:, 1] * px) / fc.F], 1)
        me.vertices.foreach_set('co', out.astype(np.float32).ravel()); me.name = 'fuji_cloud_' + name
        ob = bpy.data.objects.new('fuji_cloud_' + name, me); col.objects.link(ob)
        me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool)); me.update()
        st = CLOUD_RAMP
        cc = np.stack([np.interp(g, [s[0] for s in st], [em(s[1])[j] for s in st]) for j in range(3)], 1)
        fc.set_colour(ob, cc); fc.set_value(ob, t, 'height')
        ob.data.materials.clear(); ob.data.materials.append(mat); ob['kind'] = 'solid'; ob['depth_m'] = round(D)
        print(name, 'depth %d m,' % D, len(balls), 'puffs,', len(me.polygons), 'faces')
        obs.append(ob)
    return obs


# more banks all around the flank, behind it from the painting's eye: (which one, angle about the summit, radius, height, scale, turn)
CLOUD_RAMP = [(0.0, (76, 61, 88)), (0.28, (86, 67, 95)), (0.46, (106, 76, 103)), (0.64, (132, 86, 109)), (0.80, (174, 104, 117)), (1.0, (204, 120, 126))]


def billow(col, name, seed, L=520.0, W=230.0, H=150.0, vox=5.0):
    """a bank of cumulus for the sides no painting shows: great billows on a flat base, smaller and smaller towards its rim"""
    rng = np.random.default_rng(seed); b = []
    for i in range(9):                                                    # the great lobes, tallest in the middle, lower and smaller to the ends
        x = -0.78 + 1.56 * (i + rng.uniform(.1, .9)) / 9; k = (1 - abs(x) ** 2.2) * rng.uniform(.30, 1.25); r = H * (.26 + .50 * k); b.append((x * L, rng.normal() * W * .22, H * .10 + H * .42 * k, r))
        for _ in range(3):
            a, t = rng.uniform(0, 6.28), rng.uniform(-.1, 1.1); q = r * rng.uniform(.45, .72); b.append((x * L + r * .7 * math.cos(a) * math.cos(t), b[-1][1] * .3 + W * .45 * math.sin(a) * math.cos(t), H * .12 + H * .42 * k + r * .62 * math.sin(t), q))
    for i in range(16):                                                   # the low shelf it stands on, thinning to its rim
        a = 6.28 * i / 16 + rng.normal() * .15; k = rng.uniform(.62, .92); b.append((L * k * math.cos(a), W * .8 * k * math.sin(a), H * .06, H * rng.uniform(.16, .30)))
    b = np.array(b); v, f = _ico(2); V = (v[None] * b[:, 3, None, None] + b[:, None, :3]).reshape(-1, 3); low = V[:, 2] < 0; V[low, 2] *= .22       # the flat base
    T = (f[None] + (np.arange(len(b)) * len(v))[:, None, None]).reshape(-1, 3); o = fc.mesh('tmp', V, T, col)
    m = o.modifiers.new('r', 'REMESH'); m.mode = 'VOXEL'; m.voxel_size = vox; m = o.modifiers.new('s', 'SMOOTH'); m.factor = .5; m.iterations = 7
    for kind, sc, st in (('CLOUDS', 130, 46), ('VORONOI', 74, -44), ('VORONOI', 36, -17), ('VORONOI', 17, -5), ('CLOUDS', 8, 2)):
        t = bpy.data.textures.new('billow', kind); t.noise_scale = sc
        if kind == 'CLOUDS':
            t.noise_depth = 4
        m = o.modifiers.new('d', 'DISPLACE'); m.texture = t; m.strength = st; m.mid_level = .5
    me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(o); me.name = name
    n = len(me.vertices); nn = np.empty(n * 3, np.float32); me.vertices.foreach_get('normal', nn); nn = nn.reshape(-1, 3); co = np.empty(n * 3, np.float32); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3); co[:, 2] = np.where(co[:, 2] < 6, 6 + (co[:, 2] - 6) * .22, co[:, 2]); me.vertices.foreach_set('co', co.ravel())
    l = np.array([-.62, -.18, .76]); l /= np.linalg.norm(l); k = np.clip(.5 + .5 * (.45 * nn + .55 * calm(co / 8.0, nn)) @ l, 0, 1); t = np.clip(co[:, 2] / (H * 1.05), 0, 1)
    g = np.clip(.60 * k ** 1.5 + .50 * t ** 1.1 - .03, 0, 1); q = np.ones((n, 4), np.float32); q[:, :3] = np.stack([np.interp(g, [w[0] for w in CLOUD_RAMP], [em(w[1])[j] for w in CLOUD_RAMP]) for j in range(3)], 1)
    a = me.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT'); a.data.foreach_set('color', q.ravel()); a = me.attributes.new('height', 'FLOAT', 'POINT'); a.data.foreach_set('value', np.clip(co[:, 2] / 60 + .12, 0, 1).astype(np.float32))
    me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool)); me.materials.clear(); me.materials.append(bpy.data.materials.get('fuji_cloud') or cloud_material()); me.update()
    return me


def banks_around():
    rng = np.random.default_rng(17); out = []
    for deg, r, z, n, s in [(rng.uniform(-28, 205), rng.uniform(6800, 10500), rng.uniform(260, 520), 1, rng.uniform(.5, 1.5)) for _ in range(20)] + list(((152, 4500, 1230, 2, 1.0), (112, 4300, 1330, 2, 1.1), (66, 4600, 1200, 2, 1.0), (40, 5600, 760, 2, 1.0), (92, 6000, 640, 3, 1.2), (138, 6300, 560, 2, 1.1),
                            (20, 6900, 430, 2, 1.1), (170, 6500, 520, 2, 1.0), (118, 7300, 330, 2, 1.2), (62, 7200, 360, 2, 1.2),
                            (205, 5200, 860, 2, 1.0), (222, 6300, 560, 2, 1.1), (240, 7600, 330, 2, 1.1), (322, 5900, 700, 2, 1.05), (342, 5000, 960, 2, 1.0), (306, 7300, 380, 2, 1.1))):
        for i in range(n):
            out.append((int(rng.integers(5)), deg + (i - (n - 1) / 2) * 1900 / r * 57.3 + rng.normal() * 2.5, r + rng.normal() * 850, z + rng.normal() * 90, s * rng.choice([.8, 1.5, 2.2, 3.2], p=[.25, .3, .27, .18]) * rng.uniform(.85, 1.15), rng.uniform(-28, 28) + 180 * rng.integers(2)))
        for _ in range(2):
            out.append((int(rng.integers(5)), deg + rng.normal() * 14, r + rng.normal() * 600, z + rng.uniform(-120, 160), rng.uniform(.5, 1.1), rng.uniform(-40, 40)))
        out.append((int(rng.integers(5)), deg + rng.normal() * 11, r + rng.normal() * 500, z + rng.uniform(-200, -40), rng.uniform(1.6, 2.6), rng.uniform(-25, 25), .30))      # a long thin shred
    return out


def hidden(deg, r, z, half=1500):
    """out of the painting's open sky: behind the mountain, or behind the street's houses on either side"""
    x, y = X0 + r * math.cos(math.radians(deg)), D0 + r * math.sin(math.radians(deg)); c = fc.seen(np.array([x, y, z]))[0]; w = half * fc.F / y
    return math.sin(math.radians(deg)) > 0.25 or c + w < 330 or c - w > 960


def around(col, obs):
    vox = 24.0 if fc.PLAIN else 5.0 if __name__ == '__main__' else 7.0
    shapes = [billow(col, 'fuji_bank_%d' % i, 200 + i, 420 + 70 * (i % 3), 200 + 50 * (i % 2), 130 + 25 * (i % 3), vox) for i in range(5)]; out = []
    for i, (k, deg, r, z, s, turn, *flat) in enumerate(banks_around()):
        if not hidden(deg, r, z) or fc.PLAIN and D0 + r * math.sin(math.radians(deg)) < 5600:      # (none over the street on the page)
            continue
        o = bpy.data.objects.new('fuji_bank', shapes[k]); col.objects.link(o); a = math.radians(deg)
        o.location = (X0 + r * math.cos(a), D0 + r * math.sin(a), z); o.rotation_euler = (0, 0, math.radians(deg - 90 + turn)); o.scale = (s * (.8 + .5 * ((i * 7) % 5) / 4), s * (.8 if flat else 1.0 + .8 * ((i * 3) % 7) / 6), s * (flat[0] if flat else 1)); o['kind'] = 'solid'; out.append(o)
    return out


def calm(a, nn, cell=1.6, reach=2.4):
    """the normals of the heap's big heads: averaged about each point (a grid, a blur), unit again"""
    o = a.min(0) - 4 * cell; ij = (a - o) / cell; n = np.ceil(ij.max(0)).astype(int) + 6
    g = np.zeros((*n, 3)); i0 = np.round(ij).astype(int)
    for c in range(3):
        np.add.at(g[..., c], (i0[:, 0], i0[:, 1], i0[:, 2]), nn[:, c])
    q = np.exp(-0.5 * (np.arange(-5, 6) / reach) ** 2)
    for ax in range(3):
        g = np.apply_along_axis(lambda v: np.convolve(v, q, 'same'), ax, g)
    m = g[i0[:, 0], i0[:, 1], i0[:, 2]]
    return m / np.maximum(np.linalg.norm(m, axis=1, keepdims=True), 1e-9)


def local(a, which):
    """the cloud's own top (or base) by column, smoothed"""
    x = a[:, 0]; b = np.floor(x - x.min()).astype(int); n = b.max() + 1
    v = np.full(n, -1e9 if which == 'top' else 1e9)
    (np.maximum if which == 'top' else np.minimum).at(v, b, a[:, 2])
    k = np.exp(-0.5 * (np.arange(-9, 10) / (3.5 if which == 'top' else 6.0)) ** 2); k /= k.sum()
    return np.arange(n) + x.min() + 0.5, np.convolve(np.pad(v, 9, 'edge'), k, 'valid')


def _ico(sub):
    import bmesh
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1.0)
    v = np.array([p.co[:] for p in bm.verts]); f = np.array([[q.index for q in t.verts] for t in bm.faces]); bm.free()
    return v, f


def cloud_material():
    m, n = fc.material('fuji_cloud')
    c = n.attr('Col'); p = n.pos()
    s = n.noise(p, 0.05, 3, 0.6)                                          # the painter's speckle
    c = n.mix(1.0, c, n.ramp(s, [(0.3, (222, 222, 232)), (0.7, (255, 255, 255))]), 'MULTIPLY')
    d = n.new('ShaderNodeBsdfDiffuse'); n.put(d.inputs[0], n.mix(0.45, c, (0, 0, 0, 1)))
    a = n.new('ShaderNodeAddShader')
    n.t.links.new(n.emit(c, 0.84), a.inputs[0]); n.t.links.new(d.outputs[0], a.inputs[1])
    dist = fc.distance(n)
    f = n.math('SUBTRACT', 1.0, n.math('EXPONENT', n.math('MULTIPLY', dist, -1.1e-5)))
    # its edges thin out into wisps, its flat base into the haze
    lw = n.new('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = 0.5; w = n.noise(p, 0.03, 4, 0.65)
    soft = n.smooth(0.55, 0.98, n.math('MULTIPLY_ADD', w, 0.55, n.math('SUBTRACT', lw.outputs['Facing'], 0.27)))
    soft = n.math('MAXIMUM', n.math('MULTIPLY', soft, 0.85), n.math('MULTIPLY', n.smooth(0.16, 0.0, n.attr('height', 'Fac')), 0.45))
    n.out(n.mixs(soft, n.mixs(f, a.outputs[0], n.emit(glow((120, 80, 100)))), n.new('ShaderNodeBsdfTransparent').outputs[0]))
    return m


# ---------------------------------------------------------------- the land beyond
def beyond(col):
    """the plain on past the mountain's foot and three ranges of hills in the evening haze, all round (the nearest stops short of the street)"""
    out = []; a = np.radians(np.linspace(-90, 270, 720)); u = np.linspace(0, 1, 720)
    def strip(name, rows, cols):
        v = np.array([(X0 + r * math.cos(t), D0 + r * math.sin(t), z) for (rr, zz) in rows for t, r, z in zip(a, rr, zz)]); n = len(a)
        f = np.array([(j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i) for j in range(len(rows) - 1) for i in range(n - 1)]); o = fc.mesh(name, v, f, col)
        fc.set_colour(o, np.repeat(np.stack([em(c) for c in cols]), n, 0)); o['kind'] = 'backdrop'; out.append(o)
        m = bpy.data.materials.get('fuji_beyond')
        if not m:
            m, q = fc.material('fuji_beyond'); c = q.attr('Col'); p = q.pos(); rad = q.vmath('LENGTH', q.vmath('SUBTRACT', p, (X0, D0, 0.0)), out=1); g = q.noise(p, 0.0016, 5, 0.65); w = q.math('MULTIPLY_ADD', g, 0.9, 0.55); q.out(q.mixs(q.smooth(19500.0, 25500.0, rad), q.emit(q.mix(1.0, c, q.comb(w, w, w), 'MULTIPLY')), q.new('ShaderNodeBsdfTransparent').outputs[0]))
        o.data.materials.append(m)
        for k in ('visible_shadow', 'visible_diffuse', 'visible_glossy'):
            setattr(o, k, False)
    one = np.ones(720)
    strip('fuji_plain', [(7600 * one, -26 * one), (11000 * one, -26 * one), (16000 * one, -26 * one), (26000 * one, -26 * one)], [(84, 62, 76), (94, 70, 86), (118, 82, 98), (150, 96, 108)])
    for i, (r, h, c0, c1) in enumerate(((10800, 620, (74, 55, 78), (96, 70, 90)), (14200, 950, (98, 70, 92), (118, 82, 100)), (18500, 1300, (126, 84, 102), (140, 92, 106)))):
        k = 26 - 5 * i; z = h * np.clip(0.25 + 1.5 * (fbm2(u * k, 0 * u + i, 300 + i, k, 6, .55) - .38), 0.02, 2) * (smooth(.10, .20, u) * smooth(.90, .80, u) if i == 0 else 1); w = 900 * (fbm2(u * 14, 0 * u + 5, 310 + i, 14, 3) - .5)
        strip('fuji_range_%d' % i, [(r - 1500 + w, -30 * one), (r - 700 + w, z * .46), (r + w, z), (r + 1100 + w, z * .35)], [c1, c0, c0, c1])
    return out


# ---------------------------------------------------------------- the light and the whole
def sun(col, lit):
    az, el = SUN
    l = bpy.data.lights.new('fuji_last_light', 'SUN'); l.energy = 2.9; l.color = tuple(lin((255, 180, 150))); l.angle = math.radians(1.2)
    o = bpy.data.objects.new('fuji_last_light', l); col.objects.link(o)
    d = Vector((-math.cos(az) * math.cos(el), math.sin(az) * math.cos(el), math.sin(el)))
    o.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()
    only = bpy.data.collections.new('fuji_lit')
    for q in lit:
        only.objects.link(q)
    o.light_linking.receiver_collection = only; o.light_linking.blocker_collection = only
    return o


def build(collection):
    f, prof = mountain(collection, *((950, 330) if fc.PLAIN else (1400, 480) if __name__ != '__main__' else (2600, 900)))
    cs = clouds(collection, prof)
    cs += around(collection, cs)
    sun(collection, [f] + cs)
    return [f] + cs + beyond(collection)


CROP = (376, 230, 860, 520)


def main():
    a, g = fc.args()
    col = fc.fresh(); obs = build(col)
    if '--glb' in a:
        done = set()
        for o in obs[1:]:
            if o.data not in done and 'cloud' in o.name:
                fc.decimate(o, 0.045); done.add(o.data)
        fc.write_glb(obs, os.path.join(fc.ROOT, 'assets', 'world_parts', 'fuji.glb'), unlit=('cloud', 'beyond', 'rock'), smooth_=('rock', 'cloud')); return
    if '--render' in a:
        d = os.path.abspath(g('--render')); os.makedirs(d, exist_ok=True)
        only = g('--only', 'front,compare,close,a1,a2,a3,a4').split(',')
        fc.dome(col); fc.ambient(); fc.setup(int(g('--samples', 24)))
        k = int(g('--scale', 200)); cam = fc.camera(); free = fc.camera('free')
        j = lambda n: os.path.join(d, n + '.png')
        T = (X0, D0, 1050)
        if 'full' in only:
            fc.shoot(cam, j('full'), (fc.W, fc.H))
        if 'front' in only:
            fc.shoot(cam, j('front'), (fc.W, fc.H), CROP, scale=k)
            fc.compare(j('front'), CROP, j('compare'))
        def orbit(name, deg, R, z, lens=35, target=T, size=(1280, 720)):
            p = math.radians(deg); fc.look(free, (X0 + R * math.cos(p), D0 + R * math.sin(p), z), target, lens)
            fc.shoot(free, j(name), size)
        if 'close' in only:
            fc.look(free, (X0 - 1900, D0 - 3700, 2050), (X0 - 260, D0, 2560), 31); fc.shoot(free, j('close'), (1280, 720), samples=40)
        for n_, deg, R, z in (('a1', -52, 12600, 4900), ('a2', 20, 12800, 5000), ('a3', 115, 12800, 5200), ('a4', 205, 12400, 4700)):
            if n_ in only:
                orbit(n_, deg, R, z)
        if 'views' in only:                                               # seven round it, one from above
            v = [((X0 + 12500 * math.cos(p), D0 + 12500 * math.sin(p), 4200 + 500 * (i % 3)), T, 35) for i, p in enumerate(math.radians(-75 + 360 * i / 7) for i in range(7))]
            fc.views(free, j('views'), v + [((X0 - 300, D0 - 3200, 15500), (X0, D0, 0), 32)])
        if 'orbit' in only:
            n = 120; poses = []
            for i in range(n):
                p = math.radians(-90 + 360 * i / n); R = 12400 - 2300 * math.sin(math.pi * i / n) ** 2; z = 3300 + 1700 * math.sin(math.pi * i / n) ** 2
                poses.append(((X0 + R * math.cos(p), D0 + R * math.sin(p), z), (X0, D0, 1750), 35))
            fc.film(free, os.path.join(d, 'orbit.mp4'), poses, g('--tmp', '/tmp/fuji_frames'))


if __name__ == '__main__':
    main()
