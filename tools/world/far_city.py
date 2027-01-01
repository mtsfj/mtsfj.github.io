"""The town below the horizon: a hillside of small Japanese houses between the two end houses (165 m to 1.2 km), its lanes,
lamps, trees, a few blocks and chimneys on its crest.

    blender -b --factory-startup -P tools/world/far_city.py -- --render DIR [--only front,close,...]
    blender -b --factory-startup -P tools/world/far_city.py -- --glb

The houses by the fence are placed one by one where the painting has them (HERO: poster columns and rows, at the depth their
painted size gives); behind them some 1500 are dealt along the lanes that follow the hill, from ~50 different houses
(instances of shared meshes). The hill's height comes from the rows on which the painted houses stand.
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

# the hill's row by depth (the painted houses' feet; their size gives the depth), then over the crest
FEET = [(150, 653), (165, 650), (176, 634), (205, 611), (240, 592), (290, 575.5), (380, 557.5), (560, 540.5), (800, 525), (1080, 511.5), (1200, 506)]
HILL_D = np.array([40, 60, 110, 150] + [d for d, _ in FEET[1:]] + [1300, 1450, 1650, 1900], float)
HILL_Z = np.array([-9, -9, -8.2, -6.0] + [fc.EYE - (r - fc.CY) * d / fc.F for d, r in FEET[1:]] + [134, 96, 38, 2], float)
MID = lambda y: -0.016 * y                       # the town's middle: what the gap between the end houses shows


def hill(x, y):
    """the ground's height"""
    x, y = np.asarray(x, float), np.asarray(y, float)
    z = np.interp(y, HILL_D, HILL_Z)
    q = np.abs(x - MID(y)) / (150 + 0.17 * np.clip(y, 0, 1300))
    side = smooth(1.75, 0.80, q)
    z = z * side - 6 * (1 - side) + (fbm2(x / 170 + 9, y / 170 + 3, 5, 0, 3) - 0.5) * 9 * smooth(260, 520, y)
    return z


def lanes():
    """the climbing lanes: polylines (x, y); the first is the painted one, by the two lamps"""
    P = lambda c, r, D: ((c - fc.CX) * D / fc.F, D)
    a = [P(716, 0, 60), P(716, 0, 120), P(716, 0, 163), P(719, 0, 176), P(719.5, 0, 189), P(716.5, 0, 204), P(711.5, 0, 221), P(707, 0, 244), P(703, 0, 276),
         P(703, 0, 330), P(712, 0, 390), P(700, 0, 470), P(684, 0, 560), P(690, 0, 660), P(712, 0, 780), P(706, 0, 900), P(690, 0, 1040), P(694, 0, 1180)]
    b = [(-60, 140), (-58, 200), (-72, 270), (-64, 350), (-86, 450), (-92, 560), (-74, 680), (-104, 800), (-120, 950), (-100, 1120)]
    c = [(62, 140), (66, 210), (54, 280), (74, 370), (92, 470), (84, 590), (104, 720), (110, 860), (92, 1000), (104, 1160)]
    d = [(-150, 190), (-146, 300), (-172, 420), (-168, 560), (-196, 720), (-190, 900), (-210, 1080)]
    e = [(140, 200), (152, 320), (142, 440), (168, 580), (176, 740), (166, 900), (184, 1080)]
    out = []
    for L in (a, b, c, d, e):
        L = np.array(L, float); t = np.arange(len(L)); tt = np.linspace(0, len(L) - 1, len(L) * 14)
        # Catmull-Rom
        i = np.clip(tt.astype(int), 0, len(L) - 2); f = (tt - i)[:, None]
        p0, p1, p2, p3 = L[np.maximum(i - 1, 0)], L[i], L[i + 1], L[np.minimum(i + 2, len(L) - 1)]
        out.append(0.5 * (2 * p1 + (p2 - p0) * f + (2 * p0 - 5 * p1 + 4 * p2 - p3) * f ** 2 + (3 * p1 - p0 - 3 * p2 + p3) * f ** 3))
    return out


def near_lane(x, y, L):
    """the distance to the climbing lanes"""
    d = np.full(np.shape(x), 1e9)
    for P in L:
        for a, b in zip(P[:-1], P[1:]):
            v = b - a; t = np.clip(((x - a[0]) * v[0] + (y - a[1]) * v[1]) / (v @ v + 1e-9), 0, 1)
            d = np.minimum(d, np.hypot(x - a[0] - t * v[0], y - a[1] - t * v[1]))
    return d


def terrace(k):
    """the depth of the k-th lane across the hill"""
    return 250 + 8.4 * k + 0.052 * k * k


def wave(x, k):
    return 5.5 * np.sin(x / 46 + k * 0.9) + 3.0 * np.sin(x / 19 + k * 2.3)


# ---------------------------------------------------------------- a small modeller: boxes and planes with colours
WALL, TILE, LIT = 0, 1, 2


class Build:
    def __init__(self):
        self.v, self.f, self.m, self.c = [], [], [], []

    def face(self, pts, mat, col):
        i = len(self.v); self.v += [tuple(p) for p in pts]; self.f.append(tuple(range(i, i + len(pts)))); self.m.append(mat); self.c.append(tuple(col))

    def box(self, x0, x1, y0, y1, z0, z1, mat, col, skip=''):
        p = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
        for k, q in (('d', (0, 3, 2, 1)), ('u', (4, 5, 6, 7)), ('f', (0, 1, 5, 4)), ('r', (1, 2, 6, 5)), ('b', (2, 3, 7, 6)), ('l', (3, 0, 4, 7))):
            if k not in skip:
                self.face([p[i] for i in q], mat, col)

    def beam(self, a, b, w, h, mat, col, up=(0, 0, 1)):
        """a box from a to b, w wide, h high, standing on the line"""
        a, b = np.array(a, float), np.array(b, float); d = b - a; d /= np.linalg.norm(d)
        s = np.cross(d, up); s = s / np.linalg.norm(s) * w / 2; u = np.cross(s, d); u = u / np.linalg.norm(u) * h
        p = [a - s, a + s, a + s + u, a - s + u, b - s, b + s, b + s + u, b - s + u]
        for q in ((0, 1, 2, 3), (5, 4, 7, 6), (1, 5, 6, 2), (4, 0, 3, 7), (3, 2, 6, 7), (0, 4, 5, 1)):
            self.face([p[i] for i in q], mat, col)

    def add(self, o, x=0.0, y=0.0, z=0.0, yaw=0.0):
        c, s = math.cos(yaw), math.sin(yaw); i = len(self.v)
        self.v += [(x + a * c - b * s, y + a * s + b * c, z + q) for a, b, q in o.v]
        self.f += [tuple(j + i for j in f) for f in o.f]; self.m += o.m; self.c += o.c


EDGE = lin((196, 122, 124)) * 1.15              # the last light along the eaves and the ridges
EDGE0 = EDGE


def slope(B, rng, e0, e1, r0, r1, col, ribs, thick=0.14):
    """a roof's slope: the eave e0-e1, the ridge r0-r1 (r0 above e0): tiles in rows of round ribs"""
    e0, e1, r0, r1 = (np.array(p, float) for p in (e0, e1, r0, r1))
    n = np.cross(e1 - e0, r0 - e0 if np.linalg.norm(r0 - e0) > np.linalg.norm(r1 - e1) * 0.2 else r1 - e0); n /= np.linalg.norm(n)
    if n[2] < 0:
        n = -n
    col = np.array(col)
    pts = [e0, e1, r1, r0] if np.linalg.norm(r1 - r0) > 0.05 else [e0, e1, r1]
    B.face(pts, TILE, col * (0.55 if ribs > 0 else .85))
    B.face([p - n * thick for p in pts[::-1]], WALL, col * 0.45)
    B.beam(e0 - n * thick, e1 - n * thick, 0.10, thick * 1.3, WALL, col * 1.1 + EDGE * .8, up=n)          # the eave's edge
    if ribs <= 0:
        return
    L = np.linalg.norm(e1 - e0); u = (e1 - e0) / L; k = max(2, int(L / ribs)); base = r0 - e0
    up = base - (base @ u) * u; H = np.linalg.norm(up); up /= H
    a0, a1 = (r0 - e0) @ u, (r1 - e0) @ u
    for i in range(k + 1):
        s = min(max(i * L / k, 0.08), L - 0.08)
        t = 1.0
        if a0 > 0.01 and s < a0:
            t = s / a0
        if a1 < L - 0.01 and s > a1:
            t = min(t, (L - s) / (L - a1))
        if t < 0.06:
            continue
        w = ribs * 0.24; g = ribs * 0.26; a = e0 + u * s; b = a + up * H * t
        c = col * rng.uniform(0.94, 1.22)
        p = [a - u * w, a - u * w * 0.5 + n * g, a + u * w * 0.5 + n * g, a + u * w]; q = [z + (b - a) for z in p]
        for j in range(3):
            B.face([p[j], p[j + 1], q[j + 1], q[j]], TILE, c)
        B.face(p[::-1], TILE, c * 1.25)
        m = a + n * g * .35; r = ribs * .30; o = -up * .03                 # the round end tile
        B.face([m + o + u * r * math.cos(t_) + n * r * math.sin(t_) for t_ in np.linspace(0, 2 * math.pi, 7)[:-1]], TILE, c * 1.5 + EDGE * .5)


def cap(B, a, b, col, w=0.22, h=0.24, end=True):
    """a ridge's cap, with its end tiles"""
    B.beam(np.array(a) - (0, 0, 0.05), np.array(b) - (0, 0, 0.05), w, h, TILE, col)
    if end:
        for p, q in ((a, b), (b, a)):
            d = np.array(p, float) - np.array(q, float); d /= np.linalg.norm(d)
            B.beam(np.array(p) - d * 0.12 - (0, 0, 0.1), np.array(p) + d * 0.16 - (0, 0, 0.1), w * 1.5, h * 2.0, TILE, np.array(col) * 1.1)


def roof(B, rng, x0, x1, y0, y1, z, kind, pitch, col, ribs, eave=0.75, over=0.5, wall=(0.1, 0.05, 0.1)):
    """on the walls' rectangle at height z; kind: 'x' a gable with its ridge along x, 'y' along y, 'hip', 'iri' (a hip with a gable on top)"""
    if kind == 'y':
        b = Build(); roof(b, rng, y0, y1, -x1, -x0, 0, 'x', pitch, col, ribs, eave, over, wall)
        B.add(b, 0, 0, z, math.pi / 2); return
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2; half = (y1 - y0) / 2 + eave; rise = half * pitch; zr = z + rise - eave * pitch; ze = z - eave * pitch
    capc = np.array(col) * 1.2 + EDGE
    if kind == 'x':
        a, b = x0 - over, x1 + over
        for sy in (-1, 1):
            slope(B, rng, (a, cy + sy * half, ze), (b, cy + sy * half, ze), (a, cy, zr), (b, cy, zr), col, ribs)
            for x in (a, b):                                              # the verge's tiles
                B.beam((x, cy + sy * half, ze), (x, cy, zr), 0.16, 0.16, TILE, capc * 1.1)
        cap(B, (a - 0.05, cy, zr), (b + 0.05, cy, zr), capc)
        g = ((y1 - y0) / 2) * pitch
        for x, s in ((x0, -1), (x1, 1)):                                  # the gables, their boards and vent
            p = [(x, y0, z), (x, y1, z), (x, cy, z + g)]
            B.face(p if s > 0 else p[::-1], WALL, wall)
            if ribs > 0:
                B.box(*sorted((x, x + s * 0.06)), cy - 0.35, cy + 0.35, z + g * 0.35, z + g * 0.35 + 0.45, WALL, np.array(wall) * 0.45)
                B.box(*sorted((x, x + s * 0.09)), y0, y1, z - 0.08, z + 0.10, WALL, np.array(wall) * 0.6)
        return
    W = (x1 - x0) / 2 + eave
    if kind == 'hip' or half > W:
        t = 1.0
    else:
        t = 0.52
    ins = min(half * t, W - 0.4); zt = ze + ins * pitch
    c0 = [(cx - W, cy - half, ze), (cx + W, cy - half, ze), (cx + W, cy + half, ze), (cx - W, cy + half, ze)]
    ry = half - ins; c1 = [(cx - W + ins, cy - ry, zt), (cx + W - ins, cy - ry, zt), (cx + W - ins, cy + ry, zt), (cx - W + ins, cy + ry, zt)]
    for i in range(4):
        slope(B, rng, c0[i], c0[(i + 1) % 4], c1[i], c1[(i + 1) % 4], col, ribs)
        B.beam(c0[i], c1[i], 0.18, 0.18, TILE, capc)
    if t == 1.0:
        cap(B, (cx - W + ins, cy, zt), (cx + W - ins, cy, zt), capc)
    else:                                                                 # the small gable that finishes an irimoya
        a, b = cx - W + ins - 0.25, cx + W - ins + 0.25; zz = zt + ry * pitch
        for sy in (-1, 1):
            slope(B, rng, (a, cy + sy * ry, zt), (b, cy + sy * ry, zt), (a, cy, zz), (b, cy, zz), col, ribs)
            for x in (a, b):
                B.beam((x, cy + sy * ry, zt), (x, cy, zz), 0.2, 0.14, TILE, capc)
        cap(B, (a, cy, zz), (b, cy, zz), capc)
        for x, s in ((a + 0.2, -1), (b - 0.2, 1)):
            p = [(x, cy - ry, zt), (x, cy + ry, zt), (x, cy, zz)]; B.face(p if s > 0 else p[::-1], WALL, np.array(wall) * 0.8)


LITS = [(232, 146, 116), (244, 164, 130), (206, 120, 104), (250, 184, 150), (172, 98, 94)]
FRAME = lin((58, 38, 52))


def window(B, rng, side, a, z, w, h, at_, lit, kind='two', fine=True):
    """a window on a wall's plane: side 'f' (y = at_), 'b', 'l' (x = at_), 'r'; a: its middle along the wall"""
    s = {'f': -1, 'b': 1, 'l': -1, 'r': 1}[side]
    def P(u, o, zz):
        return (u, at_ + s * o, zz) if side in 'fb' else (at_ + s * o, u, zz)
    def pane(u0, u1, z0, z1, o, m, c):
        p = [P(u0, o, z0), P(u1, o, z0), P(u1, o, z1), P(u0, o, z1)]
        B.face(p if side in 'fr' else p[::-1], m, c)
    def bar(u0, u1, z0, z1, o, c):
        q0, q1 = P(u0, 0, z0), P(u1, o, z1)
        B.box(min(q0[0], q1[0]), max(q0[0], q1[0]), min(q0[1], q1[1]), max(q0[1], q1[1]), z0, z1, WALL, c, 'd')
    c = em(LITS[rng.integers(len(LITS))]) * rng.uniform(0.75, 1.1)
    if not lit:
        c = lin((52, 44, 74)) * rng.uniform(0.7, 1.3)
    m = LIT if lit else WALL
    half = w / 2
    if lit and fine:                                                      # its warmth on the wall around it
        for g_, k_ in ((.10, .045),):
            pane(a - half - g_, a + half + g_, z - g_, z + h + g_, .012 + .05 * k_, LIT, c * k_ * np.array([1.0, .55, .60]))
    if kind == 'two' and lit and rng.random() < 0.35:                     # a curtain half drawn
        pane(a - half, a, z, z + h, 0.03, m, c); pane(a, a + half, z, z + h, 0.03, m, c * 0.55)
    elif lit and fine:                                                    # the lamp in the room: brighter above
        pane(a - half, a + half, z, z + h * 0.45, 0.03, m, c * 0.62); pane(a - half, a + half, z + h * 0.45, z + h * .78, 0.03, m, c * 0.9); pane(a - half, a + half, z + h * 0.78, z + h, 0.03, m, c * 1.08)
    else:
        pane(a - half, a + half, z, z + h, 0.03, m, c)
    if not fine:
        return
    if lit and w > .9 and kind != 'shoji':                                # the room: curtains to the sides, a shelf, a plant, a hanging lamp
        sh = c * .30
        for sg in (-1, 1):
            if rng.random() < .55:
                pane(a + sg * half - (.16 if sg > 0 else 0), a + sg * half + (0 if sg > 0 else .16), z, z + h, .042, m, c * np.array([.72, .55, .55]))
        u = a + rng.uniform(-.25, .25) * w; k_ = rng.uniform(.18, .42); pane(u - k_ / 2, u + k_ / 2, z, z + h * rng.uniform(.18, .42), .038, m, sh)
        if rng.random() < .6:
            u = a + rng.uniform(-.3, .3) * w; pane(u - .012, u + .012, z + h * .78, z + h, .038, m, sh); pane(u - .13, u + .13, z + h * .66, z + h * .78, .038, m, c * 1.45)
        if rng.random() < .5:
            pane(a - half, a + half, z + h * .30, z + h * .33, .036, m, sh)
    t = 0.07
    for u0, u1, z0, z1 in ((a - half - t, a + half + t, z + h, z + h + t), (a - half - t, a - half, z, z + h), (a + half, a + half + t, z, z + h)):
        bar(u0, u1, z0, z1, 0.10, FRAME)
    bar(a - half - t * 1.6, a + half + t * 1.6, z - t, z, 0.16, FRAME * 1.6)
    n = {'two': 1, 'slat': max(3, int(w / 0.28)), 'shoji': max(1, int(w / 0.8) * 2 - 1), 'one': 0}[kind]
    for i in range(n):
        u = a - half + w * (i + 1) / (n + 1); bar(u - 0.028, u + 0.028, z, z + h, 0.07, FRAME)
    if kind == 'shoji':
        for k in (1, 2):
            bar(a - half, a + half, z + h * k / 3 - 0.02, z + h * k / 3 + 0.02, 0.06, FRAME)
    if kind == 'two' and rng.random() < 0.4:                              # its little awning
        q0, q1 = P(a - half - 0.2, 0, 0), P(a + half + 0.2, 0.55, 0)
        B.box(min(q0[0], q1[0]), max(q0[0], q1[0]), min(q0[1], q1[1]), max(q0[1], q1[1]), z + h + 0.18, z + h + 0.26, TILE, lin((70, 56, 84)))


WALLS = [(118, 84, 100), (176, 146, 150), (132, 94, 104), (92, 62, 72), (150, 108, 96), (160, 128, 138), (104, 100, 130), (120, 80, 78), (188, 160, 156), (96, 72, 88), (140, 104, 118)]
TILES = [(90, 66, 86), (80, 62, 84), (98, 68, 84), (76, 58, 78), (104, 70, 80), (84, 70, 94)]


def house(seed, W=9.0, L=7.5, floors=2, kind='x', pitch=0.52, fine=True, litp=0.45, skirt=None, wing=False, front='two'):
    """one house: its middle at the origin, its front towards -y, its ground at z = 0 (a stone footing goes down the slope)"""
    rng = np.random.default_rng(seed); B = Build()
    wall = lin(WALLS[rng.integers(len(WALLS))]) * rng.uniform(1.3, 1.9) * (1 if fine else 1.25); tile = lin(TILES[rng.integers(len(TILES))]) * rng.uniform(1.0, 1.5)
    global EDGE
    EDGE = EDGE0 * (1 if fine else .62); tile = tile * (1 if fine else 1.45)
    wood = lin((74, 48, 58)); ribs = 0.52 if fine else 0
    x0, x1, y0, y1 = -W / 2, W / 2, -L / 2, L / 2; fl = 2.75
    stone = lin((92, 74, 92)) * rng.uniform(0.7, 1.0)
    B.box(x0 - 0.25, x1 + 0.25, y0 - 0.25, y1 + 0.25, -5.0, 0.28, WALL, stone, 'd')
    if fine:                                                              # the footing's courses
        for i in range(4):
            B.box(x0 - 0.31, x1 + 0.31, y0 - 0.31, y1 + 0.31, -0.55 - i * 0.75, -0.49 - i * 0.75, WALL, stone * 0.6, 'd')
    H = 0.28 + fl * floors + 0.15
    up = (x0, x1, y0, y1)
    if floors == 2 and skirt:                                             # a set-back upper floor on a skirt of roof
        k = 0.9; up = (x0 + k, x1 - k, y0 + k, y1 - k * 0.6); z = 0.28 + fl
        B.box(x0, x1, y0, y1, 0.28, z, WALL, wall, 'du'); B.box(*up, z, H, WALL, wall * 1.08, 'du')
        zt = z + 0.62; e = 0.7
        o = [(x0 - e, y0 - e), (x1 + e, y0 - e), (x1 + e, y1 + e), (x0 - e, y1 + e)]; i_ = [(up[0], up[2]), (up[1], up[2]), (up[1], up[3]), (up[0], up[3])]
        for a in range(4):
            b = (a + 1) % 4
            slope(B, rng, (*o[a], z - 0.18), (*o[b], z - 0.18), (*i_[a], zt), (*i_[b], zt), tile * 1.05, ribs)
            B.beam((*o[a], z - 0.18), (*i_[a], zt), 0.22, 0.16, TILE, tile * 1.35 + EDGE * 0.8)
    else:
        B.box(x0, x1, y0, y1, 0.28, H, WALL, wall, 'du')
        if fine:                                                          # corner posts, the floor's band, the lower boards
            for x in (x0, x1):
                for y in (y0, y1):
                    B.box(x - 0.09, x + 0.09, y - 0.09, y + 0.09, 0.28, H, WALL, wood, 'du')
            if seed % 3 == 0:
                pl = wall * 1.5
                for f in range(floors):
                    for xx in np.linspace(x0, x1, int(W / 1.5) + 1)[1:-1]:
                        for yy, o in ((y0, -.05), (y1, .05)):
                            B.box(xx - .06, xx + .06, min(yy, yy + o), max(yy, yy + o), .28 + fl * f, .28 + fl * (f + 1), WALL, wood, 'du')
            for f in range(1, floors):
                B.box(x0 - 0.07, x1 + 0.07, y0 - 0.07, y1 + 0.07, 0.28 + fl * f - 0.1, 0.28 + fl * f + 0.08, WALL, wood)
            B.box(x0 - 0.045, x1 + 0.045, y0 - 0.045, y1 + 0.045, 0.28, 1.15, WALL, wood * 0.9, 'd')
    roof(B, rng, *up, H, kind, pitch, tile, ribs, 0.8, 0.55, wall)
    # windows on every side, a door in front
    for f in range(floors):
        X0, X1, Y0, Y1 = up if f == floors - 1 else (x0, x1, y0, y1)
        z = 0.28 + fl * f + (0.75 if fine else 0.6)
        for side, a0, a1, at_ in (('f', X0, X1, Y0), ('b', X0, X1, Y1), ('l', Y0, Y1, X0), ('r', Y0, Y1, X1)):
            n = max(1, int((a1 - a0) / 2.9))
            for i in range(n):
                a = a0 + (a1 - a0) * (i + 0.5) / n
                door = side == 'f' and f == 0 and i == (seed % n)
                if door:
                    window(B, rng, side, a, 0.34, 1.7, 2.0, at_, rng.random() < 0.5, 'slat', fine)
                    if fine:
                        s0 = at_ - 1.0
                        B.box(a - 1.3, a + 1.3, s0, at_, 2.55, 2.68, TILE, tile * 1.2); B.box(a - 1.2, a + 1.2, at_ - 0.8, at_, 0.0, 0.2, WALL, stone * 1.3)
                    continue
                if rng.random() < (0.12 if side in 'fb' else 0.35):
                    continue
                k = front if side == 'f' and f == 0 else ('two' if rng.random() < 0.6 else 'slat' if rng.random() < 0.5 else 'shoji')
                w = rng.uniform(1.2, 1.8) if fine else rng.uniform(0.9, 1.5)
                window(B, rng, side, a, z, min(w, (a1 - a0) / n - 0.5), rng.uniform(1.05, 1.35) * (1 if fine else 1.1), at_, rng.random() < litp, k, fine)
    if wing:                                                              # a lower wing, its gable to the front
        b = house(seed + 900, W * 0.46, L * 0.55, max(1, floors - 1), 'y', pitch, fine, litp)
        B.add(b, x0 + W * 0.16, y0 - L * 0.18)
    if fine:
        # a balcony, the gutters, an air conditioner, the aerial
        if floors == 2 and not skirt and rng.random() < 0.7:
            a = x0 + W * rng.uniform(0.3, 0.7); z = 0.28 + fl; w = 1.7
            B.box(a - w, a + w, y0 - 1.0, y0, z - 0.05, z + 0.07, WALL, wood * 1.3)
            for i in range(12):
                u = a - w + 2 * w * i / 11; B.box(u - 0.025, u + 0.025, y0 - 1.0, y0 - 0.95, z, z + 0.95, WALL, wood * 1.5, 'd')
            B.box(a - w, a + w, y0 - 1.03, y0 - 0.93, z + 0.92, z + 1.0, WALL, wood * 1.9)
            for u in (a - w, a + w):
                B.box(u - 0.03, u + 0.03, y0 - 1.0, y0, z + 0.92, z + 1.0, WALL, wood * 1.9)
        x = x1 - 0.18; B.box(x, x + 0.09, y0 - 0.15, y0 - 0.05, 0.3, H - 0.3, WALL, wood * 0.7, 'du')
        B.box(x1, x1 + 0.35, 0.2, 1.05, 0.4, 1.05, WALL, lin((150, 128, 140))); B.box(x1 + 0.35, x1 + 0.37, 0.35, 0.85, 0.5, 0.95, WALL, lin((70, 58, 74)))
        if rng.random() < 0.6 and kind != 'hip':
            z = H + L * 0.5 * pitch * 0.8 + 0.5; a = W * 0.2
            B.box(a - 0.025, a + 0.025, -0.025, 0.025, z - 1, z + 1.7, WALL, lin((84, 66, 80)))
            for i in range(4):
                B.box(a - 0.5, a + 0.5, -0.015, 0.015, z + 0.7 + i * 0.28, z + 0.73 + i * 0.28, WALL, lin((104, 82, 96)))
    return B


def flats(seed, W=13, L=9, floors=4, litp=0.35, fine=True):
    """a small block of flats: galleries, stairs, a water tank"""
    rng = np.random.default_rng(seed); B = Build(); wall = lin((176, 136, 152)) * rng.uniform(0.9, 1.2); fl = 2.8; H = fl * floors + 0.4
    x0, x1, y0, y1 = -W / 2, W / 2, -L / 2, L / 2
    B.box(x0, x1, y0, y1, -6, H, WALL, wall, 'd')
    for a in ((x0 - .12, x1 + .12, y0 - .12, y0 + .1), (x0 - .12, x1 + .12, y1 - .1, y1 + .12), (x0 - .12, x0 + .1, y0, y1), (x1 - .1, x1 + .12, y0, y1)):
        B.box(*a, H, H + 0.55, WALL, wall * 1.2, 'd')
    n = max(3, int(W / 3))
    for f in range(floors):
        z = 0.4 + fl * f
        B.box(x0, x1, y0 - 1.2, y0, z - 0.14, z, WALL, wall * 0.9); B.box(x0, x1, y0 - 1.2, y0 - 1.1, z, z + 0.95, WALL, wall * 1.12, 'd')
        for i in range(n):
            a = x0 + W * (i + 0.5) / n
            window(B, rng, 'f', a - 0.1, z + 0.25, W / n * 0.52, 1.9, y0, rng.random() < litp, 'two', fine)
            window(B, rng, 'b', a, z + 0.9, W / n * 0.4, 1.1, y1, rng.random() < litp, 'two', fine)
            if i:
                B.box(a - W / n / 2 - 0.05, a - W / n / 2 + 0.05, y0 - 1.15, y0, z, z + fl - 0.2, WALL, wall * 0.8)
        for s, at_ in (('l', x0), ('r', x1)):
            window(B, rng, s, 1.0, z + 0.9, 1.0, 1.1, at_, rng.random() < litp, 'one', fine)
    B.box(1, 4, -1, 2, H, H + 2.3, WALL, wall * 0.85, 'd'); B.box(-4, -2, 0, 2, H + 0.5, H + 2.1, WALL, wall * 1.2)
    for x in (-3.9, -2.1):
        for y in (0.1, 1.9):
            B.box(x - .06, x + .06, y - .06, y + .06, H, H + .5, WALL, wall * 0.5)
    return B


def tower(seed, W, L, H, step=3.0, litp=0.10, crown=True):
    """a taller building of the crest"""
    rng = np.random.default_rng(seed); B = Build(); wall = lin((92, 66, 84)); x0, x1, y0, y1 = -W / 2, W / 2, -L / 2, L / 2
    B.box(x0, x1, y0, y1, -12, H, WALL, wall, 'd')
    for s, a0, a1, at_ in (('f', x0, x1, y0), ('b', x0, x1, y1), ('l', y0, y1, x0), ('r', y0, y1, x1)):
        n = max(2, int((a1 - a0) / 2.6))
        for f in range(int(H / step) - 1):
            for i in range(n):
                window(B, rng, s, a0 + (a1 - a0) * (i + 0.5) / n, 1 + f * step, (a1 - a0) / n * 0.6, 1.5, at_, rng.random() < litp, 'one', False)
    for z in np.arange(1.0 + step * 0.72, H, step):
        B.box(x0 - .15, x1 + .15, y0 - .15, y1 + .15, z, z + 0.3, WALL, wall * 1.22)
    for z in np.arange(1.0, H - step, step):                              # balconies on two faces, their rails and partitions
        for s_, at_ in ((-1, y0), (1, y1)):
            B.box(x0 + .5, x1 - .5, *sorted((at_, at_ + s_ * 1.0)), z - .25, z - .1, WALL, wall * 1.1); B.box(x0 + .5, x1 - .5, *sorted((at_ + s_ * .92, at_ + s_ * 1.0)), z - .1, z + .85, WALL, wall * rng.uniform(1.25, 1.55))
            for xx in np.arange(x0 + .5, x1 - .4, 2.6):
                B.box(xx - .05, xx + .05, *sorted((at_, at_ + s_ * 1.0)), z - .1, z + step - .4, WALL, wall * .9)
    B.box(x0 - 3, x1 + 3, y0 - 3.5, y1 + 3, -12, 3.4, WALL, lin((150, 116, 128)), 'd'); B.box(x0 - 3.3, x1 + 3.3, y0 - 3.8, y1 + 3.3, 3.4, 3.8, WALL, lin((120, 90, 104)))      # its lower floors
    for xx in np.arange(x0 - 2, x1 + 2, 2.6):
        window(B, rng, 'f', xx + 1.2, .6, 1.9, 2.0, y0 - 3.5, rng.random() < .6, 'two', False); window(B, rng, 'b', xx + 1.2, .6, 1.9, 2.0, y1 + 3, rng.random() < .5, 'two', False)
    if crown:
        B.box(-1.6, 1.6, -1.4, 1.4, H + .9, H + 3.4, WALL, wall * 1.3); B.box(-.05, .05, -.05, .05, H + 3.4, H + 8, WALL, wall)
        B.box(x0 - .4, x1 + .4, y0 - .4, y1 + .4, H, H + 0.9, WALL, wall * 0.9)
        for i in range(max(3, int(W / 2.2))):                             # the plant on its roof
            u = x0 + 0.8 + (W - 1.6) * rng.random(); h = rng.uniform(0.8, 2.2); w = rng.uniform(0.5, 1.1); y = rng.uniform(y0 + 1, y1 - 1)
            B.box(u - w, u + w, y - w, y + w, H + 0.9, H + 0.9 + h, WALL, wall * rng.uniform(0.7, 1.1), 'd')
    return B


def chimneys(H1=45, gap=5.5):
    """the pair of tall stacks with their red lights"""
    B = Build(); c = lin((92, 62, 80))
    B.box(-4.2, 4.2, -4, 4, -12, H1 * 0.86, WALL, c, 'd')
    for z in np.arange(2, H1 * 0.86, 4.0):
        B.box(-4.35, 4.35, -4.15, 4.15, z, z + 0.35, WALL, c * 1.25)
    for s in (-1, 1):
        x = s * gap / 2
        B.box(x - 1.35, x + 1.35, -1.6, 1.6, H1 * 0.86, H1, WALL, c * 1.05, 'd')
        for z in (H1 * 0.90, H1 * 0.95):
            B.box(x - 1.5, x + 1.5, -1.75, 1.75, z, z + 0.4, WALL, lin((132, 84, 92)))
        B.box(x - 1.0, x + 1.0, -1.0, 1.0, H1, H1 + 1.9, LIT, em((255, 62, 44)) * 1.6)
        B.box(x - 1.25, x + 1.25, -1.25, 1.25, H1 - 0.15, H1 + 0.1, WALL, c * 0.6)
    return B


def lamp(h=5.6):
    """a lane's lamp on its pole"""
    B = Build(); c = lin((96, 70, 84))
    for i in range(6):
        a, b = 2 * math.pi * i / 6, 2 * math.pi * (i + 1) / 6
        B.face([(0.10 * math.cos(a), 0.10 * math.sin(a), -2), (0.10 * math.cos(b), 0.10 * math.sin(b), -2), (0.07 * math.cos(b), 0.07 * math.sin(b), h), (0.07 * math.cos(a), 0.07 * math.sin(a), h)], WALL, c)
    B.box(-0.05, 0.05, -0.75, 0.05, h - 0.1, h, WALL, c); pass
    B.box(-0.19, 0.19, -0.86, -0.48, h - 0.56, h - 0.06, LIT, em((255, 190, 146)) * 0.80)
    for x_ in (-.22, .22):                                                # an iron lantern: its bars, its base, its hat
        for y_ in (-.89, -.45):
            B.box(x_ - .025, x_ + .025, y_ - .025, y_ + .025, h - .68, h, WALL, c * .8)
    B.box(-.33, .33, -.99, -.35, h - .70, h - .62, WALL, c * .9); B.face([(-.45, -1.1, h), (.45, -1.1, h), (0, -.67, h + .38)], WALL, c * 1.3); B.face([(.45, -.24, h), (-.45, -.24, h), (0, -.67, h + .38)], WALL, c)
    B.face([(.45, -1.1, h), (.45, -.24, h), (0, -.67, h + .38)], WALL, c * 1.1); B.face([(-.45, -.24, h), (-.45, -1.1, h), (0, -.67, h + .38)], WALL, c * 1.1)
    B.box(-.16, .16, -.16, .16, -2, .5, WALL, c * .7)
    return B


def pole(h=9.0):
    B = Build(); c = lin((70, 54, 68))
    B.box(-0.13, 0.13, -0.13, 0.13, -2, h, WALL, c, 'd')
    for z in (h - 0.6, h - 1.4):
        B.box(-1.1, 1.1, -0.06, 0.06, z, z + 0.12, WALL, c * 1.2)
        for u in (-1, -0.35, 0.35, 1):
            B.box(u - 0.06, u + 0.06, -0.06, 0.06, z + 0.12, z + 0.32, WALL, lin((150, 130, 142)))
    B.box(-0.3, 0.3, -0.75, -0.13, h - 3.2, h - 2.1, WALL, c * 1.4)
    return B


def vending():
    B = Build()
    B.box(-1.0, 1.0, -0.8, 0, 0, 2.1, WALL, lin((150, 30, 62))); B.box(-0.85, 0.85, -0.83, -0.8, 1.0, 1.95, LIT, em((255, 90, 120)) * 0.8)
    B.box(-0.85, 0.85, -0.84, -0.8, 0.2, 0.5, WALL, lin((60, 20, 40)))
    B.box(1.15, 2.6, -0.5, 0, 0.25, 2.45, LIT, em((255, 132, 48)) * 1.0); B.box(1.05, 2.7, -0.55, 0.02, 2.45, 2.55, WALL, FRAME); B.box(1.05, 2.7, -0.55, 0.02, 0.15, 0.25, WALL, FRAME)
    B.box(1.84, 1.90, -0.55, -0.5, 0.25, 2.45, WALL, FRAME)
    return B


def props(seed):
    """what lines a lane: crates, planters, a drain, a meter box, a blank lit sign, a drinks machine, bins, a hand cart"""
    rng = np.random.default_rng(seed); B = Build(); wood = lin((150, 100, 92)); x = -3.2
    B.box(-4.5, 4.5, -1.35, -1.15, -.02, .10, WALL, lin((170, 134, 148)))                                       # the kerb and its gutter
    for i in range(12):
        B.box(-4.4 + i * .75, -4.0 + i * .75, -1.62, -1.38, .0, .035, WALL, lin((58, 46, 60)))
    a = np.linspace(0, 2 * math.pi, 13)
    for i in range(12):                                                   # a manhole
        B.face([(0.6, -2.9, .045), (0.6 + .42 * math.cos(a[i]), -2.9 + .42 * math.sin(a[i]), .045), (0.6 + .42 * math.cos(a[i + 1]), -2.9 + .42 * math.sin(a[i + 1]), .045)], WALL, lin((92, 76, 92)) * (1 + .3 * (i % 2)))
    while x < 3.4:
        k = rng.integers(7)
        if k == 0:                                                        # crates, one on another
            for j in range(rng.integers(1, 4)):
                o = rng.normal() * .06; B.box(x + o, x + o + .6, -.75, -.30, j * .36, j * .36 + .33, WALL, wood * rng.uniform(.7, 1.3))
                for z in (.10, .22):
                    B.box(x + o - .01, x + o + .61, -.77, -.75, j * .36 + z, j * .36 + z + .03, WALL, wood * .4)
            x += .9
        elif k in (1, 5):                                                 # a planter and its flowers
            w = rng.uniform(.7, 1.3); B.box(x, x + w, -.7, -.35, 0, .34, WALL, lin((156, 104, 98)))
            for _ in range(46):
                u, y, z = x + rng.uniform(0, w), rng.uniform(-.75, -.3), .34 + rng.uniform(0, .42); m = rng.uniform(.05, .10); c = lin((108, 92, 98)) * rng.uniform(.6, 1.7) if rng.random() < .75 else lin((226, 130, 150))
                d = rng.normal(size=(2, 3)) * m; o = np.array([u, y, z]); B.face([o - d[0], o + d[1], o + d[0], o - d[1]], WALL, c)
            x += w + .3
        elif k == 2:                                                      # a drinks machine
            B.box(x, x + 1.0, -.85, -.1, 0, 1.9, WALL, lin([(170, 52, 66), (120, 116, 160)][rng.integers(2)])); B.box(x + .1, x + .9, -.88, -.85, .95, 1.75, LIT, em((236, 176, 150)) * .38)
            for i in range(5):
                for z in (1.0, 1.27, 1.54):
                    B.box(x + .15 + i * .15, x + .25 + i * .15, -.90, -.88, z, z + .17, WALL, lin([(190, 70, 70), (210, 180, 130), (90, 110, 160)][(i + int(z * 10)) % 3]))
            B.box(x + .1, x + .9, -.89, -.85, .25, .5, WALL, lin((50, 40, 54))); x += 1.35
        elif k == 3:                                                      # a standing sign, lit, blank but for its bars
            B.box(x, x + .55, -.75, -.5, .1, 1.35, WALL, lin((92, 72, 86))); B.box(x + .05, x + .5, -.78, -.75, .2, 1.3, LIT, em((240, 150, 110)) * .5)
            for z in (.45, .7, .95):
                B.box(x + .15, x + .4, -.80, -.78, z, z + .10, WALL, lin((120, 40, 50)))
            x += .9
        elif k == 4:                                                      # bins
            for i in range(2):
                B.box(x + i * .5, x + i * .5 + .42, -.7, -.28, 0, .72, WALL, lin((110, 104, 140)) * rng.uniform(.8, 1.2)); B.box(x + i * .5 - .03, x + i * .5 + .45, -.73, -.25, .72, .79, WALL, lin((140, 130, 160)))
            x += 1.3
        else:
            x += rng.uniform(.5, 1.4)
    return B


def plot(seed):
    """an upper house's ground, plainer: its walls, its shrubs, a shed"""
    rng = np.random.default_rng(seed); B = Build(); W, L = 9.4, 8.6; wall = lin((150, 116, 130)) * rng.uniform(.7, 1.15); leaf = lin((92, 78, 92))
    B.box(-W / 2, W / 2, -L / 2, L / 2, -2.5, .04, WALL, lin((122, 92, 106)) * rng.uniform(.7, 1.1), 'd'); g = rng.uniform(-2, 2)
    for x0, x1, y0, y1 in ((-W / 2, g - .9, -L / 2, -L / 2 + .2), (g + .9, W / 2, -L / 2, -L / 2 + .2), (-W / 2, -W / 2 + .2, -L / 2, L / 2), (W / 2 - .2, W / 2, -L / 2, L / 2)):
        B.box(x0, x1, y0, y1, 0, 1.5, WALL, wall, 'd'); B.box(x0 - .12, x1 + .12, y0 - .12, y1 + .12, 1.5, 1.66, TILE, lin((150, 112, 124)))
    for _ in range(9):
        x, y, r = rng.choice([-1, 1]) * rng.uniform(3.6, 4.3), rng.uniform(-4, 4), rng.uniform(.4, .9); k = 6; h = r * rng.uniform(1.4, 2.6)
        for i in range(k):
            a, b = 2 * math.pi * i / k, 2 * math.pi * (i + 1) / k; B.face([(x + r * math.cos(a), y + r * math.sin(a), 0), (x + r * math.cos(b), y + r * math.sin(b), 0), (x + r * .8 * math.cos(b), y + r * .8 * math.sin(b), h * .7), (x + r * .8 * math.cos(a), y + r * .8 * math.sin(a), h * .7)], WALL, leaf * rng.uniform(.5, .9))
            B.face([(x + r * .8 * math.cos(a), y + r * .8 * math.sin(a), h * .7), (x + r * .8 * math.cos(b), y + r * .8 * math.sin(b), h * .7), (x, y, h)], WALL, leaf * rng.uniform(.9, 1.5))
    return B


def garden(seed):
    """a small kitchen garden between two houses: beds, stakes, stones, a low fence"""
    rng = np.random.default_rng(seed); B = Build(); W, L = rng.uniform(3.2, 5.2), rng.uniform(3, 4.6); earth = lin((96, 66, 74)); pal = [lin(q_) for q_ in ((118, 124, 98), (96, 108, 92), (140, 120, 96), (122, 96, 108))]; bloom = lin([(232, 150, 168), (240, 212, 190), (214, 110, 120), (200, 170, 220)][seed % 4])
    B.box(-W / 2, W / 2, -L / 2, L / 2, -1.5, .05, WALL, earth * .8, 'd')
    for i in range(int(L / .75)):
        y = -L / 2 + .45 + i * .75; B.box(-W / 2 + .2, W / 2 - .2, y - .2, y + .2, .04, .16, WALL, earth * rng.uniform(.9, 1.3), 'd'); tall = rng.random() < .35; leaf = pal[rng.integers(4)]
        for _ in range(int(W * 22)):
            x = rng.uniform(-W / 2 + .25, W / 2 - .25); z = .16 + rng.uniform(0, 1.2 if tall else .34); d = rng.normal(size=(2, 3)) * rng.uniform(.05, .11); o = np.array([x, y + rng.uniform(-.2, .2), z])
            B.face([o - d[0], o + d[1], o + d[0], o - d[1]], WALL, leaf * rng.uniform(.7, 1.7) if rng.random() < .86 else bloom)
        if tall:
            for x in np.arange(-W / 2 + .4, W / 2 - .3, .7):
                B.box(x - .02, x + .02, y - .02, y + .02, 0, 1.5, WALL, lin((166, 128, 118)), 'd')
    for x0, y0, x1, y1 in ((-W / 2, -L / 2, W / 2, -L / 2), (-W / 2, -L / 2, -W / 2, L / 2), (W / 2, -L / 2, W / 2, L / 2)):
        n = int(math.hypot(x1 - x0, y1 - y0) / .28)
        for i in range(n + 1):
            x, y = x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n; B.box(x - .05, x + .05, y - .05, y + .05, 0, rng.uniform(.62, .78), WALL, lin((150, 112, 112)) * rng.uniform(.6, 1.1), 'd')
        for z in (.25, .55):
            B.box(min(x0, x1) - .02, max(x0, x1) + .02, min(y0, y1) - .02, max(y0, y1) + .02, z, z + .06, WALL, lin((130, 94, 98)))
    for _ in range(5):
        x, y, r = rng.uniform(-W / 2, W / 2), L / 2 + rng.uniform(.1, .5), rng.uniform(.06, .17); B.box(x - r, x + r, y - r * .7, y + r * .7, -.2, r * .9, WALL, lin((140, 118, 134)) * rng.uniform(.7, 1.1))
    return B


def tufts(seed):
    """grass, weeds and a few stones on the open ground"""
    rng = np.random.default_rng(seed); B = Build(); g = [lin((104, 104, 88)), lin((124, 108, 98)), lin((88, 92, 84))]
    for _ in range(150):
        a, r = rng.uniform(0, 6.28), 2.4 * math.sqrt(rng.random()); x, y = r * math.cos(a), r * math.sin(a); h = rng.uniform(.10, .42); d = rng.normal(size=2) * .16; w = rng.uniform(.02, .05); t = rng.uniform(0, 3.14)
        B.face([(x - w * math.cos(t), y - w * math.sin(t), -.05), (x + w * math.cos(t), y + w * math.sin(t), -.05), (x + d[0], y + d[1], h)], WALL, g[rng.integers(3)] * rng.uniform(.6, 1.7))
    for _ in range(7):
        a, r = rng.uniform(0, 6.28), 2.3 * math.sqrt(rng.random()); q = rng.uniform(.06, .2); x, y = r * math.cos(a), r * math.sin(a); B.box(x - q, x + q, y - q * .7, y + q * .7, -.1, q, WALL, lin((140, 120, 134)) * rng.uniform(.7, 1.2))
    return B


def halo(col, x, y, z, r=1.5):
    """the air lit around a lamp"""
    me = bpy.data.meshes.get('lamp_halo')
    if not me:
        import far_sky
        v, f = far_sky.sphere(24, 12); me = bpy.data.meshes.new('lamp_halo'); me.from_pydata(v.tolist(), [], f); me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool))
        m, n = fc.material('town_halo'); lw = n.new('ShaderNodeLayerWeight'); k = n.math('POWER', n.math('SUBTRACT', 1.0, lw.outputs['Facing']), 4.5); a = n.new('ShaderNodeAddShader')
        g = n.new('ShaderNodeNewGeometry'); k = n.math('MULTIPLY', k, n.math('SUBTRACT', 1.0, g.outputs['Backfacing']))
        n.t.links.new(n.emit(glow((214, 104, 76)), n.math('MULTIPLY', k, 0.17)), a.inputs[0]); n.t.links.new(n.new('ShaderNodeBsdfTransparent').outputs[0], a.inputs[1]); n.out(a.outputs[0]); me.materials.append(m)
    o = bpy.data.objects.new('town_halo', me); col.objects.link(o); o.location = (x, y, z); o.scale = (r, r, r)
    for k in ('visible_shadow', 'visible_diffuse', 'visible_glossy'):
        setattr(o, k, False)


def grove(seed):
    """a dozen trees of the woods in one"""
    rng = np.random.default_rng(seed + 60); B = Build(); T = [tree(70 + seed * 3 + i, 'round' if i else 'cypress', 0) for i in range(3)]
    for _ in range(11):
        t = T[0 if rng.random() < 0.3 else 1 + rng.integers(2)]; k = rng.uniform(0.75, 1.3); b = Build(); b.v = [(x * k, y * k, z * k) for x, y, z in t.v]; b.f, b.m, b.c = t.f, t.m, [tuple(np.array(c) * rng.uniform(.98, 1.02)) for c in t.c]
        a, r = rng.uniform(0, 6.28), 9.5 * math.sqrt(rng.random()); B.add(b, r * math.cos(a), r * math.sin(a), 0, rng.uniform(0, 6))
    return B


def yard(seed, W, L):
    """what stands about a house of the near rows: its garden wall and gate, hedge, shrubs, pots, washing, gas bottles, a bicycle"""
    rng = np.random.default_rng(seed); B = Build(); x0, x1, y0, y1 = -W / 2 - 0.9, W / 2 + 0.9, -L / 2 - 2.3, L / 2 + 0.9
    wall = lin((150, 118, 128)) * rng.uniform(0.7, 1.2); capc = lin((104, 78, 94)); leaf = lin((104, 88, 96)); g = x0 + (x1 - x0) * rng.uniform(0.3, 0.7)
    B.box(x0, x1, y0, y1, -3.0, 0.06, WALL, lin((128, 96, 112)) * rng.uniform(0.8, 1.1), 'd')                    # the paved plot on its terrace
    for i in range(int((x1 - x0) / 0.9)):
        B.box(x0 + i * 0.9, x0 + i * 0.9 + 0.03, y0, -L / 2, 0.05, 0.07, WALL, lin((76, 56, 72)), 'd')
    def run(xa, ya, xb, yb, h):
        kind = rng.random()
        if kind < 0.62:                                                   # block wall, tiled on top
            B.box(min(xa, xb) - .08, max(xa, xb) + .08, min(ya, yb) - .08, max(ya, yb) + .08, 0, h, WALL, wall, 'd')
            B.box(min(xa, xb) - .19, max(xa, xb) + .19, min(ya, yb) - .19, max(ya, yb) + .19, h, h + .10, TILE, capc)
            B.box(min(xa, xb) - .10, max(xa, xb) + .10, min(ya, yb) - .10, max(ya, yb) + .10, h + .10, h + .20, TILE, capc * 1.3)
            for z in np.arange(0.35, h, 0.35):
                B.box(min(xa, xb) - .09, max(xa, xb) + .09, min(ya, yb) - .09, max(ya, yb) + .09, z, z + .025, WALL, wall * .6)
        else:                                                             # a clipped hedge
            n = max(2, int(math.hypot(xb - xa, yb - ya) / 0.36))
            for i in range(n):
                t = (i + .5) / n; r = rng.uniform(.26, .36); x, y = xa + (xb - xa) * t, ya + (yb - ya) * t
                bush(x, y, 0, r * 1.3, h * rng.uniform(.8, 1.05))
    def bush(x, y, z, r, h):
        """a dark heart and its leaves, lighter above"""
        c = leaf * rng.uniform(0.7, 1.4); k = 6; P = [[(x + r * q * math.cos(2 * math.pi * i / k), y + r * q * math.sin(2 * math.pi * i / k), z + h * t) for i in range(k)] for q, t in ((.6, 0), (.85, .4), (.7, .8), (.2, .95))]
        for a in range(3):
            for i in range(k):
                j = (i + 1) % k; B.face([P[a][i], P[a][j], P[a + 1][j], P[a + 1][i]], WALL, c * 0.4)
        for _ in range(int(62 * min(1.5, r / 0.3))):
            t, w = rng.uniform(0.05, 1.05), rng.uniform(0, 2 * math.pi); q = r * (0.72 + 0.42 * math.sin(math.pi * min(t, .97)) ** .6) * rng.uniform(.8, 1.12); m = rng.uniform(.09, .17)
            o = np.array([x + q * math.cos(w) * (1 if t < .85 else .5), y + q * math.sin(w) * (1 if t < .85 else .5), z + h * t]); d = rng.normal(size=(2, 3)); u = d[0] / np.linalg.norm(d[0]) * m; v = d[1] / np.linalg.norm(d[1]) * m
            B.face([o - u, o + v * .6, o + u, o - v * .6], WALL, c * (0.7 + 1.7 * t) * rng.uniform(.6, 1.7))
    h = rng.uniform(1.1, 1.6)
    run(x0, y0, g - 0.8, y0, h); run(g + 0.8, y0, x1, y0, h); run(x0, y0, x0, y1, h); run(x1, y0, x1, y1, h)
    for s in (-1, 1):                                                     # the gate's posts, its lamp, its plate
        B.box(g + s * .95 - .14, g + s * .95 + .14, y0 - .14, y0 + .14, 0, h + .45, WALL, wall * 1.15, 'd'); B.box(g + s * .95 - .2, g + s * .95 + .2, y0 - .2, y0 + .2, h + .45, h + .55, TILE, capc * 1.3)
    if rng.random() < .5:
        B.box(g + .95 - .1, g + .95 + .1, y0 - .1, y0 + .1, h + .55, h + .85, LIT, em((255, 160, 96)))
    for i in range(4):                                                    # stepping stones to the door
        B.box(g - .4, g + .4, y0 + .35 + i * .55, y0 + .72 + i * .55, .05, .12, WALL, lin((166, 132, 146)))
    for _ in range(4):
        bush(rng.uniform(x0 + .5, x1 - .5), rng.uniform(y0 + .5, -L / 2 - .5), 0.05, rng.uniform(.3, .55), rng.uniform(.5, 1.2))
    for _ in range(4):                                                    # pots
        x = rng.uniform(-W / 2, W / 2); B.box(x - .14, x + .14, -L / 2 - .5, -L / 2 - .22, .05, .33, WALL, lin((150, 84, 80)), 'd'); bush(x, -L / 2 - .36, .3, .2, .42)
    for i in range(2):                                                    # gas bottles
        B.box(W / 2 + .1 + i * .34, W / 2 + .38 + i * .34, -.6, -.32, .06, 1.2, WALL, lin((156, 146, 160)))
    if rng.random() < .6:                                                 # the washing
        xa, xb, y = -W / 2 + .4, -W / 2 + 3.0, -L / 2 - 1.2
        for x in (xa, xb):
            B.box(x - .03, x + .03, y - .03, y + .03, 0, 2.0, WALL, capc, 'd')
        B.box(xa, xb, y - .02, y + .02, 1.95, 1.99, WALL, capc * 1.6)
        for i in range(4):
            c = lin([(196, 168, 186), (150, 92, 104), (112, 104, 150), (210, 184, 176)][rng.integers(4)]); B.box(xa + .2 + i * .6, xa + .66 + i * .6, y - .015, y + .015, 1.95 - rng.uniform(.6, 1.0), 1.95, WALL, c)
    if rng.random() < .5:                                                 # a bicycle against the wall
        x, y = g - 2.0, y0 - .32
        for u in (-.5, .5):
            for i in range(10):
                a, b = 2 * math.pi * i / 10, 2 * math.pi * (i + 1) / 10
                B.beam((x + u + .32 * math.cos(a), y, .34 + .32 * math.sin(a)), (x + u + .32 * math.cos(b), y, .34 + .32 * math.sin(b)), .04, .04, WALL, lin((60, 48, 62)), up=(0, 1, 0))
        for a, b in (((-.5, .34), (-.1, .8)), ((-.1, .8), (.38, .85)), ((.5, .34), (.36, 1.0)), ((-.1, .8), (0, .34)), ((0, .34), (.4, .8))):
            B.beam((x + a[0], y, a[1]), (x + b[0], y, b[1]), .05, .05, WALL, lin((160, 70, 80)), up=(0, 1, 0))
        B.box(x - .24, x, y - .07, y + .07, .86, .93, WALL, lin((60, 44, 50)))
    return B


def tree(seed, kind='round', leaves=460):
    """a crown of leafy heads on its trunk, or a cypress"""
    rng = np.random.default_rng(seed); import bmesh
    B = Build(); lo, hi = lin((44, 34, 62)), lin((104, 66, 96))
    def leafy(co, r, sub, rough, stretch=1.0):
        bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1.0)
        for v in bm.verts:
            v.co = Vector((v.co.x, v.co.y, v.co.z * stretch)) * float(r * rng.uniform(1 - rough, 1 + rough)) + Vector(co)
        for f in bm.faces:
            up = 0.5 + 0.5 * f.normal.z; t = np.clip(0.55 * up + 0.45 * smooth(2.0, 7.0, f.calc_center_median().z), 0, 1)
            B.face([v.co[:] for v in f.verts], WALL, (lo + (hi - lo) * t ** 1.6) * rng.uniform(0.78, 1.22))
        bm.free()
    if kind == 'round':
        leafy((0, 0, 4.4), 1.9, 2, 0.12)
        for i in range(15):
            a, e = rng.uniform(0, 6.28), rng.uniform(-0.35, 1.3); r = 1.75
            leafy((r * math.cos(a) * math.cos(e) * 1.15, r * math.sin(a) * math.cos(e) * 1.15, 4.5 + r * math.sin(e) * 0.95), rng.uniform(0.75, 1.15), 1, 0.16, 0.85)
    else:
        for i in range(8):
            t = i / 7; leafy((rng.normal() * 0.08, rng.normal() * 0.08, 1.5 + 5.6 * t), 1.35 * (1 - t) ** 0.8 + 0.28, 1, 0.16, 1.25)
    V = np.array(B.v); ctr = np.array([0, 0, 4.4])
    for _ in range(leaves):                                               # sprays of leaves breaking its outline
        o = V[rng.integers(len(V))]; o = o + (o - ctr * (0, 0, 1 if kind == 'round' else 0) * 1.0) * rng.uniform(-.06, .16) * (1, 1, .6 if kind == 'round' else 0); d = rng.normal(size=(2, 3)); d = d / np.linalg.norm(d, axis=1, keepdims=True) * rng.uniform(.14, .32)
        t = np.clip((o[2] - 2) / 5.5, 0, 1); B.face([o - d[0], o + d[1] * .6, o + d[0], o - d[1] * .6], WALL, (lo + (hi - lo) * t ** 1.3) * rng.uniform(.7, 1.7))
    B.box(-0.18, 0.18, -0.18, 0.18, -2, 3.2, WALL, lin((62, 42, 52)), 'du')
    for a_ in (0.4, 2.3, 4.4):
        B.beam((0, 0, 2.2), (1.2 * math.cos(a_), 1.2 * math.sin(a_), 3.7), .14, .14, WALL, lin((62, 42, 52)))
    return B


# ---------------------------------------------------------------- the materials
def materials():
    """walls, tiles, lit panes; each keeps its colour by corner ('Col'), the haze over it"""
    out = []
    for name in ('town_wall', 'town_tile', 'town_lit'):
        m, n = fc.material(name); c = n.attr('Col'); p = n.new('ShaderNodeTexCoord').outputs['Object']
        r = n.new('ShaderNodeObjectInfo').outputs['Random']
        if name == 'town_lit':
            s = n.emit(c, n.math('MULTIPLY_ADD', r, 0.35, 0.55))
        else:
            tint = n.ramp(r, [(0.0, (176, 180, 226)), (0.25, (255, 240, 246)), (0.5, (226, 176, 176)), (0.75, (255, 226, 206)), (1.0, (196, 186, 236))])
            c = n.mix(1.0, c, tint, 'MULTIPLY')
            x, y, z = n.sep(p)
            if name == 'town_wall':                                       # boards, stains under the eaves
                up = n.math('GREATER_THAN', r, 0.45)                          # some boarded upright, some lying
                boards = n.math('FRACT', n.sep(n.mix(up, n.comb(n.math('MULTIPLY', z, 3.4), 0.0, 0.0), n.comb(n.math('MULTIPLY', n.math('ADD', x, y), 3.0), 0.0, 0.0)))[0])
                stain = n.noise(n.vmath('MULTIPLY', p, (2.2, 2.2, 0.35)), 1.0, 4, 0.7); c = n.mix(1.0, c, n.ramp(stain, [(0.32, (168, 150, 168)), (0.62, (255, 255, 255))]), 'MULTIPLY')
                g = n.noise(p, 1.3, 5, 0.65); k = n.math('MULTIPLY_ADD', n.smooth(0.0, 0.16, boards), 0.36, 0.64)
                c = n.mix(1.0, c, n.ramp(g, [(0.3, (196, 186, 200)), (0.7, (255, 255, 255))]), 'MULTIPLY')
                c = n.mix(1.0, c, n.comb(k, k, k), 'MULTIPLY'); rough = 0.85
            else:                                                         # the tiles' courses, a lichen here and there
                course = n.math('FRACT', n.math('MULTIPLY', z, 3.6)); k = n.math('MULTIPLY_ADD', n.smooth(0.0, 0.25, course), 0.66, 0.42)
                g = n.noise(p, 2.2, 4, 0.7); run = n.noise(n.vmath('MULTIPLY', p, (3.0, 3.0, 0.4)), 1.0, 4, 0.7); moss = n.smooth(0.60, 0.74, n.noise(p, 0.55, 5, 0.7)); c = n.mix(n.math('MULTIPLY', moss, 0.5), c, (*lin((92, 92, 92)), 1)); c = n.mix(1.0, c, n.ramp(run, [(0.34, (176, 166, 190)), (0.58, (255, 255, 255))]), 'MULTIPLY')
                c = n.mix(1.0, c, n.comb(k, k, k), 'MULTIPLY')
                c = n.mix(1.0, c, n.ramp(g, [(0.3, (190, 186, 206)), (0.7, (255, 250, 255))]), 'MULTIPLY'); rough = 0.60
            b = n.new('ShaderNodeBsdfPrincipled'); n.put(b.inputs['Base Color'], c); b.inputs['Roughness'].default_value = rough
            b.inputs['Specular IOR Level'].default_value = 0.35
            lift = n.new('ShaderNodeAddShader'); n.t.links.new(b.outputs[0], lift.inputs[0])                       # the dusk's own mauve in every shadow
            n.t.links.new(n.emit(n.mix(1.0, c, (0.62, 0.42, 0.66, 1), 'MULTIPLY'), 0.21), lift.inputs[1]); s = lift.outputs[0]
        n.out(town_haze(n, s, 1.5 if name == 'town_lit' else 1.0)); out.append(m)
    return out


def town_haze(n, s, k=1.0):
    d = fc.distance(n)
    f = n.math('SUBTRACT', 1.0, n.math('EXPONENT', n.math('MULTIPLY', n.math('POWER', n.math('DIVIDE', d, 1000.0), 1.35), -k))); z = n.sep(n.pos())[2]; low = n.math('MULTIPLY', n.smooth(166.0, 124.0, z), n.smooth(700.0, 1080.0, d)); f = n.math('MINIMUM', n.math('ADD', f, n.math('MULTIPLY', low, 0.16)), n.math('MULTIPLY_ADD', low, 0.24, 0.49))
    up = n.math('MULTIPLY', n.sep(n.new('ShaderNodeNewGeometry').outputs['Incoming'])[2], d); f = n.math('MULTIPLY', f, n.math('MULTIPLY_ADD', n.smooth(70.0, 300.0, up), -0.62, 1.0))
    c = n.mix(n.smooth(300.0, 1100.0, d), glow((102, 69, 98)), glow((114, 87, 105)))
    return n.mixs(f, s, n.emit(c))


def paving(n, p):
    """slabs in courses, each its own grey, open joints"""
    b = n.new('ShaderNodeTexBrick'); n.put(b.inputs['Vector'], n.vmath('MULTIPLY', p, (1.0, 1.0, 0.0))); b.inputs['Scale'].default_value = 1.0
    b.inputs['Brick Width'].default_value = .85; b.inputs['Row Height'].default_value = .5; b.inputs['Mortar Size'].default_value = .035; b.inputs['Mortar Smooth'].default_value = .3
    b.inputs['Color1'].default_value = rgba((255, 244, 246)); b.inputs['Color2'].default_value = rgba((186, 170, 186)); b.inputs['Mortar'].default_value = rgba((92, 80, 98)); b.offset = .5
    return b.outputs[0]


def to_mesh(name, B, mats):
    me = bpy.data.meshes.new(name); me.from_pydata(B.v, [], B.f); me.update()
    for m in mats:
        me.materials.append(m)
    me.polygons.foreach_set('material_index', np.array(B.m, np.int32))
    a = me.color_attributes.new('Col', 'FLOAT_COLOR', 'CORNER')
    n = np.array([len(f) for f in B.f]); c = np.ones((n.sum(), 4), np.float32); c[:, :3] = np.repeat(np.array(B.c), n, 0)
    a.data.foreach_set('color', c.ravel())
    return me


# ---------------------------------------------------------------- the ground
def ground(col, L, lamps):
    def axis(stops):
        out = []
        for a, b, s in stops:
            out += list(np.arange(a, b, s))
        return np.array(out + [stops[-1][1]], float)
    xs = axis([(-900, -260, 20), (-260, -60, 5), (-60, 60, 1.6), (60, 260, 5), (260, 900, 20)]); ys = axis([(54, 160, 4), (160, 320, 1.6), (320, 700, 4), (700, 1250, 6), (1250, 1950, 25)])
    X, Y = np.meshgrid(xs, ys, indexing='ij'); Z = hill(X, Y)
    e = np.minimum(np.minimum(smooth(900, 780, np.abs(X)), smooth(54, 80, Y)), smooth(1950, 1800, Y)); Z = Z - 5 * (1 - e)
    d = near_lane(X, Y, L); road = smooth(1.65, 1.2, d)
    town = smooth(1.35, 1.0, np.abs(X - MID(Y)) / (128 + 0.13 * Y)) * smooth(158, 164, Y) * smooth(1350, 1300, Y)
    for k in range(92):                                                   # the lanes across
        y = terrace(k) + (0 if k % 8 == 6 else 4.2) + wave(X, k); road = np.maximum(road, (smooth(3.1, 2.5, np.abs(Y - y)) if k % 8 == 6 else 0.8 * smooth(1.2, 0.8, np.abs(Y - y)) * (k % 3 == 1)) * town)
    road = np.maximum(road, smooth(2.9, 2.4, np.abs(Y - 168.5 + 2 * np.sin(X / 40))) * smooth(170, 120, np.abs(X)))      # the street under the fence
    road = road * np.maximum(town, smooth(1.65, 1.2, d) * smooth(140, 165, Y))
    n = fbm2(X / 9, Y / 9, 71, 0, 4)[..., None]; w = fbm2(X / 60, Y / 60, 72, 0, 3)[..., None]
    c = lin((96, 66, 88)) * (0.5 + 0.9 * n); gr = smooth(.50, .62, fbm2(X / 5, Y / 5, 74, 0, 4))[..., None] * .75; c = c * (1 - gr) + lin((78, 80, 78)) * (.5 + 1.1 * n) * gr; wood = lin((46, 38, 56)) * (0.5 + 1.0 * n) * (0.8 + 0.5 * w)
    c = wood * (1 - town[..., None]) + c * town[..., None]
    c = c * (1 - road[..., None]) + lin((150, 108, 128)) * (0.8 + 0.35 * n) * road[..., None]
    warm = np.zeros(X.shape)
    for lx, ly in lamps:                                                  # each lamp's pool of light
        i0, i1 = np.searchsorted(xs, (lx - 16, lx + 16)); j0, j1 = np.searchsorted(ys, (ly - 16, ly + 16))
        warm[i0:i1, j0:j1] += np.exp(-((X[i0:i1, j0:j1] - lx) ** 2 + (Y[i0:i1, j0:j1] - ly) ** 2) / 34.0)
    warm = np.minimum(warm, 1.2) * (0.35 + 0.65 * road)
    if fc.PLAIN:
        c = c + warm[..., None] * lin((214, 92, 74)) * 0.8
    v = np.stack([X, Y, Z], -1).reshape(-1, 3); nx, ny = X.shape
    i = (np.arange(nx - 1)[:, None] * ny + np.arange(ny - 1)[None]).ravel(); f = np.stack([i, i + ny, i + ny + 1, i + 1], 1)
    ob = fc.mesh('town_ground', v, f, col); fc.set_colour(ob, c.reshape(-1, 3)); fc.set_value(ob, warm.ravel(), 'lit'); fc.set_value(ob, road.ravel(), 'road')
    m, n = fc.material('town_ground'); p = n.pos(); q = n.noise(p, 0.8, 5, 0.65)
    b = n.new('ShaderNodeBsdfPrincipled')
    v = n.new('ShaderNodeTexVoronoi', feature='DISTANCE_TO_EDGE'); n.put(v.inputs['Vector'], p); v.inputs['Scale'].default_value = 3.4      # setts and cracks
    k = n.math('MULTIPLY_ADD', n.smooth(0.0, 0.09, v.outputs[0]), 0.26, 0.74)
    n.put(b.inputs['Base Color'], n.mix(1.0, n.mix(1.0, n.mix(1.0, n.attr('Col'), n.comb(k, k, k), 'MULTIPLY'), n.mix(n.attr('road', 'Fac'), (1.0, 1.0, 1.0, 1.0), paving(n, p)), 'MULTIPLY'), n.ramp(q, [(0.3, (170, 164, 180)), (0.7, (255, 255, 255))]), 'MULTIPLY'))
    wet = n.noise(p, 0.16, 4, 0.6); n.put(b.inputs['Roughness'], n.mix(n.math('MULTIPLY', n.smooth(0.50, 0.60, wet), n.attr('road', 'Fac')), (0.72, 0.72, 0.72, 1), (0.34, 0.34, 0.34, 1)))        # still wet in the hollows
    b.inputs['Specular IOR Level'].default_value = 0.6
    u = n.new('ShaderNodeBump'); u.inputs['Strength'].default_value = 0.35; u.inputs['Distance'].default_value = 0.05; n.put(u.inputs['Height'], n.math('MULTIPLY', n.math('ADD', k, n.noise(p, 9.0, 4, 0.7)), n.smooth(0.60, 0.48, wet))); n.put(b.inputs['Normal'], u.outputs[0])
    lampl = n.new('ShaderNodeAddShader'); n.t.links.new(b.outputs[0], lampl.inputs[0])
    n.t.links.new(n.emit(n.mix(1.0, glow((196, 84, 78)), n.ramp(q, [(0.3, (170, 164, 180)), (0.7, (255, 255, 255))]), 'MULTIPLY'), n.math('MULTIPLY', n.attr('lit', 'Fac'), 0.55)), lampl.inputs[1])
    # its edges melt into the evening mist
    x, y, z = n.sep(p); q = n.math('MULTIPLY', n.math('SUBTRACT', n.noise(p, 0.006, 3, 0.5), 0.5), 420.0)
    r = n.math('SQRT', n.math('ADD', n.math('POWER', x, 2.0), n.math('POWER', n.math('MULTIPLY', n.math('SUBTRACT', y, 760.0), 0.72), 2.0)))
    out = n.math('MULTIPLY', n.smooth(560.0, 820.0, n.math('ADD', r, q)), n.smooth(100.0, 400.0, n.math('ABSOLUTE', x))); out = n.math('MAXIMUM', out, n.smooth(1650.0, 1900.0, n.math('ADD', y, q)))
    n.out(n.mixs(out, town_haze(n, lampl.outputs[0]), n.new('ShaderNodeBsdfTransparent').outputs[0])); ob.data.materials.append(m); ob['kind'] = 'solid'
    return ob


# ---------------------------------------------------------------- the whole
# the painted houses by the fence: (column of the middle, depth, the foot's row or None for the ground, yaw in degrees, the house)
HERO = [
    (671, 181, 0.0, 621.0, dict(seed=1, W=11.3, L=5.6, floors=1, kind='hip', pitch=0.75, litp=0.8)),           # the broad tiled roof in front
    (676, 213, -7.0, 598.0, dict(seed=22, W=8.4, L=6.0, floors=2, kind='x', pitch=0.62, litp=0.55)),
    (655, 208, 0.0, 600.5, dict(seed=23, W=4.4, L=7.0, floors=2, kind='y', pitch=0.92, litp=0.75)),
    (617, 196, 8.0, 611.0, dict(seed=3, W=9.4, L=5.4, floors=1, kind='hip', pitch=0.55, litp=0.3)),
    (628, 232, 0.0, 591.5, dict(seed=14, W=4.5, L=6.0, floors=2, kind='y', pitch=0.94, litp=0.9)),
    (626, 213, 0.0, 600.5, dict(seed=5, W=6.4, L=4.4, floors=1, kind='hip', pitch=0.72, litp=0.4)),
    (609, 216, 0.0, 594.0, dict(seed=6, W=6.0, L=5.0, floors=2, kind='x', pitch=0.55, litp=0.6)),
    (645, 254, 0.0, 581.5, dict(seed=16, W=4.8, L=6.0, floors=2, kind='y', pitch=0.72, litp=0.9)),
    (681, 246, 10.0, 579.5, dict(seed=27, W=6.2, L=4.6, floors=2, kind='x', pitch=0.52, litp=0.95)),
    (660, 240, -14.0, 585.0, dict(seed=28, W=5.6, L=5.0, floors=2, kind='x', pitch=0.52, litp=0.95)),
    (690, 222, 9.0, 591.5, dict(seed=8, W=5.0, L=5.0, floors=2, kind='x', pitch=0.52, litp=0.95)),
    # right of the lane, turned to it: tall houses, their gables lit by the lamps
    (747.5, 188, 33.0, 611.5, dict(seed=9, W=7.6, L=4.6, floors=2, kind='x', pitch=0.95, litp=1.0, front='slat')),
    (733.5, 207, 38.0, 599.5, dict(seed=30, W=6.0, L=3.9, floors=2, kind='x', pitch=0.98, litp=1.0, front='slat')),
    (763, 204, 8.0, 604.0, dict(seed=11, W=6.0, L=5.0, floors=2, kind='x', pitch=0.72, litp=1.0)),
    (740.5, 224, 6.0, 590.5, dict(seed=32, W=5.0, L=6.0, floors=2, kind='y', pitch=0.92, litp=1.0)),
    (757, 228, -10.0, 589.0, dict(seed=12, W=6.4, L=5.6, floors=2, kind='x', pitch=0.64, litp=0.9)),
    (724, 229, 24.0, 588.0, dict(seed=44, W=5.4, L=4.4, floors=2, kind='x', pitch=0.80, litp=1.0)),
    (748, 250, 12.0, 580.5, dict(seed=13, W=6.4, L=5.6, floors=2, kind='iri', pitch=0.62, litp=0.8)),
    (732, 249, -12.0, 581.0, dict(seed=34, W=5.6, L=5.4, floors=2, kind='x', pitch=0.66, litp=1.0)),
    # and on its left, by the two lamps
    (702.5, 197, -14.0, 608.0, dict(seed=41, W=3.6, L=5.0, floors=1, kind='y', pitch=0.84, litp=1.0, front='slat')),
    (699.5, 212, -10.0, 596.5, dict(seed=42, W=4.6, L=6.0, floors=2, kind='y', pitch=0.80, litp=1.0, front='slat')),
]


def catalogue(mats):
    """the houses dealt over the hill: the near ones with their ribs and frames, the far ones plainer; (mesh, width, depth)"""
    near, far = [], []
    kinds = ['x', 'hip', 'x', 'iri', 'x', 'hip', 'x', 'iri', 'y', 'x']
    for i in range(18):
        W = 5.6 + (i * 1.7) % 3.6; L = 5.2 + (i * 0.9) % 1.5
        a = dict(W=W, L=L, floors=1 + i % 2, kind=kinds[i % 10], pitch=0.50 + 0.03 * (i % 5), litp=(0.85 if (i // 2) % 2 else 0.50), skirt=i % 3 == 1, wing=i % 6 == 2)
        near.append((to_mesh('house_%02d' % i, house(100 + i, **a), mats), W, L + (2 if a['wing'] else 0), to_mesh('yard_%02d' % i, yard(500 + i, W, L + (1.6 if a['wing'] else 0)), mats)))
    for i in range(30):
        W = 6.0 + (i * 1.9) % 4.6; L = 5.4 + (i * 0.7) % 1.6
        a = dict(W=W, L=L, floors=1 + i % 2, kind=kinds[i % 10], pitch=0.50 + 0.03 * (i % 6), litp=(0.85 if (i // 2) % 2 else 0.55), skirt=i % 4 == 1, fine=False)
        far.append((to_mesh('house_far_%02d' % i, house(300 + i, **a), mats), W, L, None))
    return near, far


def build(collection):
    rng = np.random.default_rng(20260); col = collection; L = lanes(); mats = materials(); objs = []
    def put(name, me, x, y, z=None, yaw=0.0, s=1.0, sz=None):
        o = bpy.data.objects.new('%s.%05dx' % (name, len(objs)), me); col.objects.link(o)
        o.location = (x, y, float(hill(x, y)) if z is None else z); o.rotation_euler = (0, 0, yaw); o.scale = (s, s, sz or s)
        o['kind'] = 'solid'; objs.append(o); return o
    taken, trees, houses, shrubs = [], [], [], []
    # -- the painted ones
    for i, (c, D, yaw, er, a) in enumerate(HERO):                          # (er: the row of its front eave)
        me = to_mesh('hero_%02d' % i, house(**{'fine': True, **a}), mats); x = (c - fc.CX) * D / fc.F
        De = D - a['L'] / 2 - 0.8; He = 0.43 + 2.75 * a['floors'] - 0.8 * a['pitch']
        put('town_hero_%02d' % i, me, x, D, fc.EYE - (er - fc.CY) * De / fc.F - He, math.radians(yaw)); taken.append((x, D, max(a['W'], a['L']) / 2 + 1.0))
        if i in (0, 3, 11):                                               # (their yards on the street in front)
            put('town_yard', to_mesh('hero_yard_%02d' % i, yard(700 + i, a['W'], a['L']), mats), x, D, fc.EYE - (er - fc.CY) * De / fc.F - He, math.radians(yaw))
    v = to_mesh('vending', vending(), mats); x = (626 - fc.CX) * 184 / fc.F
    put('town_vending', v, x, 187.5, float(hill(x, 186)) + 0.1); taken.append((x, 187, 3))
    # -- the lamps, the poles along the lanes, their light
    lp, po = to_mesh('lamp', lamp(), mats), to_mesh('pole', pole(), mats); lights = []
    for c, D in ((704, 180), (713.8, 212)):
        x = (c - fc.CX) * D / fc.F; put('town_lamp', lp, x, D); lights.append((x, D - 0.6, 5.0, 1.0)); taken.append((x, D, 0.8))
    wires = []; pr = [to_mesh('props_%d' % i, props(40 + i), mats) for i in range(8)]
    for j, P in enumerate(L):
        s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(P, axis=0).T))]); last = None
        for k, t in enumerate(np.arange(130 if j == 0 else 20, s[-1], 30.0)):
            x, y = np.interp(t, s, P[:, 0]), np.interp(t, s, P[:, 1]); x2, y2 = np.interp(t + 1, s, P[:, 0]), np.interp(t + 1, s, P[:, 1])
            nx, ny = -(y2 - y), x2 - x; side = 1 if k % 2 else -1
            if 166 < y < 470:                                             # both kerbs, dressed
                for sd in (-1, 1):
                    a_ = math.atan2(y2 - y, x2 - x) + (math.pi if sd > 0 else 0); w_ = 2.15
                    for off in (0, 10, 20):
                        xx, yy = np.interp(t + off, s, P[:, 0]), np.interp(t + off, s, P[:, 1])
                        put('town_props', pr[rng.integers(8)], xx + nx * w_ * sd, yy + ny * w_ * sd, yaw=a_)
            if y > 150 and (j == 0 or abs(x) > 16 + .085 * y):                # (one lit lane in the painting's gap)
                put('town_lamp', lp, x + nx * 2.0 * side, y + ny * 2.0 * side, yaw=math.atan2(-ny * side, -nx * side) + math.pi / 2)
                if y < 520 and (k % 2 == 0 or y < 330) and y > 225:
                    lights.append((x + nx * 2.4 * side, y + ny * 2.4 * side, 5.0, 1.0))
                q = (x - nx * 3.4, y - ny * 3.4)
                if y < 560 and not (j == 0 and y < 225):
                    put('town_pole', po, *q, yaw=math.atan2(ny, nx)); top = np.array([*q, float(hill(*q)) + 8.5])
                    if last is not None:
                        wires.append((last, top))
                    last = top
    K = Build(); stone, white = lin((186, 148, 160)), lin((206, 178, 190))                                   # kerbs, gutters and worn white lines along the lanes
    for j, P in enumerate(L):
        s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(P, axis=0).T))]); ts = np.arange(8, s[-1], 1.25); q = np.stack([np.interp(ts, s, P[:, 0]), np.interp(ts, s, P[:, 1])], 1)
        q = q[(q[:, 1] > 164) & (q[:, 1] < 560)]; d = np.gradient(q, axis=0); d /= np.linalg.norm(d, axis=1, keepdims=True); nn = np.stack([-d[:, 1], d[:, 0]], 1)
        G = lambda c: np.array([c[0], c[1], float(hill(*c))])
        for i in range(len(q) - 1):
            for sd in (-1, 1):
                a, b = G(q[i] + nn[i] * 1.50 * sd), G(q[i + 1] + nn[i + 1] * 1.50 * sd); K.beam(a, a + (b - a) * .97, .22, .16, WALL, stone * rng.uniform(.75, 1.15))
                if rng.random() < .82:
                    a, b = G(q[i] + nn[i] * 1.12 * sd), G(q[i + 1] + nn[i + 1] * 1.12 * sd); K.beam(a + (0, 0, .015), b + (0, 0, .015), .11, .025, WALL, white * rng.uniform(.5, 1.0))
                a, b = G(q[i] + nn[i] * 1.30 * sd), G(q[i + 1] + nn[i + 1] * 1.30 * sd); K.beam(a + (0, 0, .01), b + (0, 0, .01), .24, .02, WALL, lin((62, 48, 62)) * (1 if i % 4 else 2.0))
    for i in range(6):                                                    # a crossing where the lane meets the street
        x = float(np.interp(171.5, L[0][:, 1], L[0][:, 0])) - 2.0 + i * .8; K.box(x, x + .42, 170.4, 172.6, float(hill(x, 171.5)) - .3, float(hill(x, 171.5)) + .06, WALL, white * rng.uniform(.6, .95))
    for x in np.arange(-60, 60, 1.6):
        y = 168.5 - 2 * math.sin(x / 40)
        for o in (-2.9, 2.9):
            K.box(x, x + 1.55, y + o - .12, y + o + .12, float(hill(x, y + o)) - .3, float(hill(x, y + o)) + .15, WALL, stone * rng.uniform(.75, 1.15))
        if int(x / 1.6) % 3 == 0:
            K.box(x, x + 1.5, y - .07, y + .07, float(hill(x, y)) - .3, float(hill(x, y)) + .05, WALL, white * rng.uniform(.5, .9))
    put('town_kerbs', to_mesh('kerbs', K, mats), 0, 0, 0)
    W = Build()
    for a, b in wires:
        for off in (-0.9, 0.0, 0.9):
            pts = [a + (b - a) * t - np.array([-off, 0, 1.1 * 4 * t * (1 - t)]) for t in np.linspace(0, 1, 9)]
            for p, q in zip(pts[:-1], pts[1:]):
                W.beam(p, q, 0.035, 0.035, WALL, lin((60, 44, 58)))
    put('town_wires', to_mesh('wires', W, mats), 0, 0, 0)
    for i, (px_, py_, a_) in enumerate(((-13.5, 176.4, 0), (-3, 176.0, 0), (8.5, 186.5, 30), (-9, 203.5, 0), (4.5, 200, 90), (12, 173, 0), (-24, 172.5, 0), (24, 173, 0))):
        put('town_props', pr[i], px_, py_, yaw=math.radians(a_))
    # -- the crest
    P = lambda c, D: (c - fc.CX) * D / fc.F
    def crest(name, B, c0, c1, row, D, H, yaw=0):
        """built H m high, set so that its top is on the painted row"""
        x = P((c0 + c1) / 2, D); top = fc.EYE - (row - fc.CY) * D / fc.F
        put(name, to_mesh(name, B, mats), x, D, top - H, math.radians(yaw)); taken.append((x, D, (c1 - c0) * D / fc.F / 2 + 3))
    crest('town_block_a', tower(1, 14.6, 12, 40), 637, 650.5, 477, 1120, 41.5)
    crest('town_stacks', chimneys(56), 700.2, 707.6, 457.2, 1130, 56)
    crest('town_block_c', tower(3, 16.5, 12, 32), 707.5, 722, 480.5, 1130, 33.5)
    crest('town_block_d', tower(4, 7.5, 9, 22, crown=False), 723, 729, 489.5, 1120, 22)
    crest('town_block_e', tower(5, 9, 9, 24), 750, 757, 488.5, 1125, 25.5)
    for i, (x, D, H, w) in enumerate(((-190, 1090, 30, 12), (-165, 1130, 44, 11), (112, 1120, 36, 13), (150, 1080, 26, 15), (-240, 1010, 24, 13), (205, 1030, 30, 11))):
        put('town_far_block', to_mesh('town_far_block_%d' % i, tower(20 + i, w, 11, H), mats), x, D); taken.append((x, D, 11))
    fl = [(to_mesh('flats_%d' % i, flats(50 + i, 11 + i * 2.2, 8, 3 + i % 3, 0.3 + .05 * i, i < 2), mats), 11 + i * 2.2, 10) for i in range(4)]
    crest('town_flats_white', flats(61, 9.5, 8, 5, 0.3), 667.5, 680.5, 520.5, 640, 16.6, -8)
    # -- a few larger roofs among the small ones: temples, a school, the bath house and its chimney
    te = [to_mesh('temple_%d' % i, house(800 + i, W=15 + 2 * i, L=11, floors=1, kind='iri', pitch=.78, litp=.7, front='shoji'), mats) for i in range(3)]
    for i, (c, D, yw) in enumerate(((652, 395, 10), (728, 455, -12), (585, 520, 20), (800, 380, -15), (690, 760, 5), (560, 330, 8), (850, 560, 0), (520, 700, 25))):
        x = P(c, D); put('town_temple', te[i % 3], x, D, yaw=math.radians(yw), s=.85); taken.append((x, D, 8.5)); trees += [(x + 10, D + 3), (x - 10, D + 4), (x + 3, D + 9), (x - 5, D + 9)]
    for c, D in ((600, 610), (775, 690)):
        x = P(c, D); put('town_school', to_mesh('school', flats(90, 30, 9, 3, .35), mats), x, D, yaw=.1, s=.9); taken.append((x, D, 15))
    x = P(745, 330); B_ = Build(); ring_ = [(1.0, 0), (.75, 17)]
    for i in range(12):
        a, b = 2 * math.pi * i / 12, 2 * math.pi * (i + 1) / 12
        for z0, z1 in ((-3, 5.5), (5.5, 11), (11, 16), (16, 17)):
            r0, r1 = 1 - .015 * z0, 1 - .015 * z1; B_.face([(r0 * math.cos(a), r0 * math.sin(a), z0), (r0 * math.cos(b), r0 * math.sin(b), z0), (r1 * math.cos(b), r1 * math.sin(b), z1), (r1 * math.cos(a), r1 * math.sin(a), z1)], WALL, lin((150, 104, 110) if z0 != 11 else (176, 130, 138)))
    put('town_bath_chimney', to_mesh('bath_chimney', B_, mats), x, 334, s=.8); taken.append((x, 334, 2))
    # -- the houses dealt along the lanes across
    near, far = catalogue(mats); plots = [to_mesh('plot_%d' % i, plot(960 + i), mats) for i in range(6)]
    tr = [to_mesh('tree_%d' % i, tree(i, 'round' if i % 3 else 'cypress'), mats) for i in range(7)]
    cells, seen_n = {}, [0]                                               # what is taken, by squares of 8 m
    def T(x, y, r):
        for a, b, c in taken[seen_n[0]:]:
            for i in range(int((a - c - 7) // 8), int((a + c + 7) // 8) + 1):
                for j in range(int((b - c - 7) // 8), int((b + c + 7) // 8) + 1):
                    cells.setdefault((i, j), []).append((a, b, c))
        seen_n[0] = len(taken)
        return any((x - a) ** 2 + (y - b) ** 2 < (r + c) ** 2 for a, b, c in (cells.get((int(x // 8), int(y // 8)), ()) if r <= 7 else taken))
    laneP = np.concatenate(L); count = 0
    clear = lambda x, y, r: np.min((laneP[:, 0] - x) ** 2 + (laneP[:, 1] - y) ** 2) > (r + 1.3) ** 2
    rows = [(terrace(k), k) for k in range(92) if terrace(k) < 1285] + [(174.5, -5), (186.0, -1), (197.0, -6), (208.0, -2), (219.0, -3), (230.0, -4), (241.0, -7)] + [((terrace(k) + terrace(k + 1)) / 2, k) for k in range(0, 91) if terrace(k) < 1250 and k % 8 not in (5, 6)]
    for D, k in rows:
        if k % 8 == 6:                                                    # a street runs here
            continue
        half = 118 + 0.125 * D; lobe = lambda sd: 0.50 + 0.85 * noise2(D / 150, 0.5, sd) + 0.32 * noise2(D / 46, 1.5, sd); x = MID(D) - half * lobe(33) + rng.uniform(0, 6); end = MID(D) + half * lobe(34)
        while x < end:
            cat = near if D < 430 else far; me, w, l, yd = cat[min(len(cat) - 2, 4 * rng.integers(len(cat) // 4) + (2 if noise2(x / 62 + 3, D / 62, 37) + .12 * rng.normal() > .48 else 0)) + ((k + (rng.random() < 0.15)) % 2)]    # (low and high rows by turns: the windows show over the roofs before them)
            blk = rng.random() < (0.006 if D < 700 else 0.014) and 330 < D < 960 and (D > 620 or not -0.13 < x / D < 0.09)
            if blk:
                me, w, l = fl[rng.integers(4)]; yd = None
            sc = float(np.interp(D, [186, 238, 275, 420, 900], [0.62, 0.54, 0.47, 0.47, 0.60])) * (1 if yd or not blk else 1.15); w, l = w * sc, l * sc
            cx = x + w / 2 + 0.4; cy = D + (wave(cx, k) if k >= 0 else 1.5 * math.sin(cx / 7)) + rng.normal() * (2.3 if k >= 0 else .6)
            q = abs(cx - MID(D)) / half
            if rng.random() < smooth(0.86, 1.30, q) * 0.72 or (k > 0 and noise2(cx / 38, D / 38, 91) > 0.87):      # gardens and fields between, and more of them outwards
                if rng.random() < .45:
                    trees.append((cx, cy))
                x += rng.uniform(4, 9); continue
            r = max(w, l) / 2 - 0.4
            blk = blk and me is not None
            if k < 0 and abs(cx + 3) < 18 + (D - 186) * 0.1:
                x += 4; continue
            if T(cx, cy, r * 0.92) or not clear(cx, cy, r * 0.95):
                if rng.random() < 0.12:
                    trees.append((cx, cy))
                x += 5.0; continue
            if rng.random() < 0.025:
                trees += [(cx, cy), (cx + 4, cy + 2)]; x += 8; continue
            yaw = rng.choice([0, math.pi, math.pi / 2 if abs(w - l) < 2.2 else 0], p=[.55, .37, .08]) + rng.normal() * (0.26 if k >= 0 else 0.13) + (rng.choice([-.6, .6]) if k >= 0 and rng.random() < .10 else 0) - math.atan(5.5 / 46 * math.cos(cx / 46 + max(k, 0) * 0.9)) * -1
            hs = rng.uniform(0.90, 1.10) * sc; houses.append((cx, cy, r * .95)); put('town_house', me, cx, cy, yaw=yaw, s=hs, sz=sc * rng.uniform(0.95, 1.25) * (1.30 if k % 2 and D > 330 else 1.0)); count += 1
            if not yd and rng.random() < .93:
                put('town_plot', plots[rng.integers(6)], cx, cy, yaw=yaw, s=sc * max(w / sc, l / sc + 2) / 9.2)
            if yd:
                put('town_yard', yd, cx, cy, yaw=yaw, s=hs)
            for _ in range(2):
                shrubs.append((cx + rng.uniform(-.7, .7) * w, cy + rng.choice([-1, 1]) * (l / 2 + rng.uniform(.6, 1.6))))
            if rng.random() < 0.30:
                trees.append((cx + w / 2 + rng.uniform(-1, 1.5), cy + rng.choice([-1, 1]) * (l / 2 + 1.8)))
            x += w + rng.choice([0.3, 0.5, 0.9, 1.5, 3.0], p=[.3, .3, .2, .12, .08])
    # -- the open plots by the fence and along the near lanes: gardens
    taken += [q for q in houses if q[1] < 440]
    ga = [to_mesh('garden_%d' % i, garden(30 + i), mats) for i in range(7)]; g_ = 0; F_ = []
    for _ in range(9000):
        x, y = rng.uniform(-75, 75), rng.uniform(172, 420)
        if T(x, y, 2.1) or not clear(x, y, 2.6) or noise2(x / 14, y / 14, 92) < .10:
            continue
        put('town_garden', ga[rng.integers(7)], x, y, yaw=rng.choice([0, math.pi / 2, math.pi]) + rng.normal() * .1, s=rng.uniform(.75, 1.05)); taken.append((x, y, 1.9)); g_ += 1
        if rng.random() < .3:
            trees.append((x + 2, y + 2.2))
    tu = [to_mesh('tufts_%d' % i, tufts(10 + i), mats) for i in range(5)]; sh_ = [to_mesh('shed_%d' % i, house(880 + i, W=2.6, L=2.0, floors=1, kind='x', pitch=.45, litp=.2, fine=False), mats) for i in range(3)]
    for _ in range(5200):
        x, y = rng.uniform(-85, 85), rng.uniform(158, 400)
        if clear(x, y, 1.6) and not T(x, y, .6) and (y > 174 or y < 163):
            put('town_tufts', tu[rng.integers(5)], x, y, yaw=rng.uniform(0, 6.28), s=rng.uniform(.6, 1.2))
            if rng.random() < .05 and not T(x, y, 1.6):
                put('town_shed', sh_[rng.integers(3)], x, y, yaw=rng.choice([0, 1.57]) + rng.normal() * .1, s=.8); taken.append((x, y, 1.6))
    for x, y in shrubs:
        if clear(x, y, .6) and not T(x, y, .2) if y < 440 else True:
            put('town_shrub', tr[rng.integers(len(tr))], x, y, yaw=rng.uniform(0, 6.28), s=rng.uniform(.16, .32))
    f_ = 0                                                                # the fields and farms of the fringe
    for _ in range(1500):
        y = rng.uniform(175, 1380); q = rng.choice([-1, 1]) * rng.uniform(.98, 1.5); x = MID(y) + q * (118 + .125 * y)
        if noise2(x / 60, y / 60, 97) < .42 or T(x, y, 4) or any((x - a) ** 2 + (y - b) ** 2 < 150 for a, b in F_):
            continue
        F_.append((x, y)); put('town_field', ga[rng.integers(7)], x, y, yaw=rng.normal() * .3, s=rng.uniform(1.8, 3.2), sz=1.0); f_ += 1
        if rng.random() < .22:
            me = far[rng.integers(len(far))][0]; put('town_house', me, x + 9, y + 4, yaw=rng.uniform(-.5, .5), s=.75); trees += [(x + 13, y + 7), (x + 5, y + 9)]
    print('gardens', g_, 'fields', f_)
    # -- trees: gardens, the crest, the woods on the flanks and under the fence
    GR = [to_mesh('grove_%d' % i, grove(i), mats) for i in range(4)]; groves = 0       # the woods round the town, in groves
    for _ in range(5200):
        y = rng.uniform(90, 1720); x = MID(y) + rng.uniform(-1, 1) * (260 + 0.42 * min(y, 1300)); half = 134 + 0.13 * y; g = max(abs(x) - 60, 0)
        if (abs(x - MID(y)) > half or y > 1330 or (y < 146 and (x < -40 or x > 32))) and noise2(x / 75 + 5, y / 75, 81) > 0.30 and abs(x) < 780:
            put('town_grove', GR[rng.integers(4)], x, y, yaw=rng.uniform(0, 6.28), s=rng.uniform(0.8, 1.35)); groves += 1
    for _ in range(2200):
        y = rng.uniform(70, 1500); x = MID(y) + rng.uniform(-1, 1) * (215 + 0.36 * y); half = 124 + 0.13 * y
        if -30 < x < 24 and y < 175:
            continue
        if abs(x - MID(y)) > half or y < 158 or y > 1295:
            if y > 1295 or clear(x, y, 1.5):
                trees.append((x, y))
    for c, row in ((614, 495), (619, 494), (624, 499), (630, 497), (634, 495), (655, 499), (660, 498), (672, 482), (678, 486), (682, 487), (686, 489), (691, 489), (695, 492), (699, 491), (731, 495), (736, 497), (741, 499), (746, 497)):
        D = 1135 + rng.uniform(-8, 8); trees.append((P(c, D), D, fc.EYE - (row - fc.CY) * D / fc.F))
    for t in trees:
        x, y = t[:2]
        if y < 540 and len(t) == 2 and not clear(x, y, 1.6):              # (no crown against a lamp)
            continue
        s = rng.uniform(0.5, 0.8) if y < 330 else rng.uniform(0.6, 1.0) if y < 1200 else rng.uniform(0.9, 1.6)
        if len(t) == 3:
            for i in range(22):                                           # a clump, its top on the painted row
                q = rng.uniform(0.9, 1.5) if i < 2 else rng.uniform(1.4, 2.1); top = t[2] - (0 if i == 0 else 3.2 * i if i < 5 else rng.uniform(8, 22))
                put('town_tree', tr[(1, 2, 4, 5)[rng.integers(4)]], x + (rng.uniform(-1.6, 1.6) * min(i, 3) if i else 0), y + rng.normal() * 3, top - 7.0 * q, rng.uniform(0, 6), q)
            continue
        if -20 < x < -9 and y < 189:                                     # (the painted red sign stays in sight)
            continue
        if -36 < x < 22 and 158 <= y < 430:                               # (nothing tall before the painted roofs)
            s *= 0.42
        put('town_tree', tr[rng.integers(len(tr))], x, y, yaw=rng.uniform(0, 6.28), s=s)
    # -- the lamps of the lanes across, then the ground, warmed about every lamp
    for D, k in rows:
        if k >= 0 and (k % 8 == 6 or k % 8 == 2):
            for x in np.arange(MID(D) - 105 - 0.11 * D, MID(D) + 105 + 0.11 * D, 21.0 if k % 8 == 6 else 60.0):
                xx = x + rng.uniform(-3, 3); yy = D + (2.6 if k % 8 == 6 else 4.2) + wave(xx, k)
                if not T(xx, yy, 0.3) and abs(xx) > 16 + .085 * yy:
                    put('town_lamp', lp, xx, yy)
    objs.append(ground(col, L, np.array([o.location[:2] for o in objs if o.name.startswith('town_lamp')])))
    if False:                                                             # (no glow in the air: the painter's lamps are points)
        for o in []:
            halo(col, o.location.x + .67 * math.sin(o.rotation_euler.z), o.location.y - .67 * math.cos(o.rotation_euler.z), o.location.z + 5.3)
    print('houses', count + len(HERO), 'trees', len(trees), 'groves', groves, 'lamps lit', len(lights))
    # -- the light: the lamps on their lanes, the violet of the dusk from the left
    only = bpy.data.collections.new('town_lit')
    for o in objs:
        only.objects.link(o)
    for i, (x, y, h, k) in enumerate(lights):
        l = bpy.data.lights.new('town_lamp_light', 'POINT'); l.color = tuple(lin((255, 124, 88))); l.energy = 1500 * k * (1.7 if i < 2 else 1 if y < 245 else .22); l.shadow_soft_size = 0.35
        o = bpy.data.objects.new('town_lamp_light', l); col.objects.link(o); o.location = (x, y, float(hill(x, y)) + h); o.light_linking.receiver_collection = only
    l = bpy.data.lights.new('town_dusk', 'SUN'); l.energy = 2.3; l.color = tuple(lin((255, 158, 160))); l.angle = 0.25
    o = bpy.data.objects.new('town_dusk', l); col.objects.link(o)
    o.rotation_euler = Vector((-0.80, 0.25, 0.42)).to_track_quat('Z', 'Y').to_euler(); o.light_linking.receiver_collection = only
    l = bpy.data.lights.new('town_sky', 'SUN'); l.energy = 1.25; l.color = tuple(lin((206, 154, 184))); l.angle = 1.2     # the high sky on the roofs
    o = bpy.data.objects.new('town_sky', l); col.objects.link(o)
    o.rotation_euler = Vector((-0.25, -0.45, 0.85)).to_track_quat('Z', 'Y').to_euler(); o.light_linking.receiver_collection = only
    return objs


def crown(seed, n, sub, kind='round'):
    """a tree of a few heads only, for the page"""
    import bmesh
    rng = np.random.default_rng(seed); B = Build(); lo, hi = lin((44, 34, 62)), lin((104, 66, 96))
    for i in range(n):
        if kind == 'round':
            a = 6.28 * i / max(n - 1, 1) + rng.normal() * .3; c = (0, 0, 5.1) if i == 0 else (1.35 * math.cos(a), 1.35 * math.sin(a), 4.1 + rng.uniform(-.4, .6)); r = (1.75 if i == 0 else 1.45) * rng.uniform(.9, 1.1); st = .9
        else:
            c = (0, 0, 2.2 + 3.6 * i / max(n - 1, 1)); r = 1.25 - .65 * i / max(n - 1, 1); st = 1.7
        bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1.0)
        for f in bm.faces:
            p = [(v.co.x * r + c[0], v.co.y * r + c[1], v.co.z * r * st + c[2]) for v in f.verts]; t = np.clip(.35 + .4 * f.normal.z + .08 * (c[2] - 4), 0, 1)
            B.face(p, WALL, (lo + (hi - lo) * t ** 1.4) * rng.uniform(.75, 1.25))
        bm.free()
    for a, b in ((0, 2.1), (2.1, 4.2)):                                   # its trunk
        B.face([(.2 * math.cos(a), .2 * math.sin(a), -2), (.2 * math.cos(b), .2 * math.sin(b), -2), (.14 * math.cos(b), .14 * math.sin(b), 3.6), (.14 * math.cos(a), .14 * math.sin(a), 3.6)], WALL, lin((62, 42, 52)))
    return B


def lighten(objs, mats):
    """the same town for a browser: by distance, the faces too small to be seen from the street left out, the trees and the woods in a few heads"""
    def prune(me, least):
        me = me.copy(); n = len(me.polygons); a = np.empty(n, np.float32); me.polygons.foreach_get('area', a); import bmesh
        m = np.empty(n, np.int32); me.polygons.foreach_get('material_index', m); bad = a < np.where(m == LIT, least * .5, least)
        bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table(); bmesh.ops.delete(bm, geom=[bm.faces[i] for i in np.flatnonzero(bad)], context='FACES'); bm.to_mesh(me); bm.free(); return me
    cache = {}; out = []; far_t = [to_mesh('far_tree_%d' % i, crown(i, 3, 1 if i < 4 else 1, 'round' if i % 3 else 'cypress'), mats) for i in range(4)]; near_t = [to_mesh('near_tree_%d' % i, crown(10 + i, 4, 2, 'round' if i % 3 else 'cypress'), mats) for i in range(4)]
    bush = [to_mesh('bush_%d' % i, crown(30 + i, 1, 1), mats) for i in range(3)]; woods = []
    for i in range(4):
        rng = np.random.default_rng(50 + i); B = Build()
        for _ in range(9):
            a, r = rng.uniform(0, 6.28), 9.5 * math.sqrt(rng.random()); B.add(crown(rng.integers(99), 1, 1), r * math.cos(a), r * math.sin(a), rng.uniform(-3.2, -1.0), rng.uniform(0, 6))
        woods.append(to_mesh('wood_%d' % i, B, mats))
    for i, o in enumerate(objs):
        nm, y = o.name.split('.')[0], o.location.y; seen_ = abs(o.location.x) < 14 + .085 * y                                # (what the painting's gap shows)
        if nm in ('town_shrub', 'town_tufts') and (y > 300 or not seen_):
            continue
        if nm == 'town_shrub':
            o.data = bush[i % 3]; o.location.z += -1.2 * o.scale[2]
        elif nm == 'town_tree':
            o.data = near_t[i % 4] if y < 330 and seen_ or y > 1120 and seen_ else far_t[i % 4]
        elif nm == 'town_grove':
            o.data = woods[i % 4]
        elif nm in ('town_yard', 'town_plot', 'town_garden', 'town_field', 'town_props', 'town_house', 'town_shed', 'town_temple', 'town_lamp', 'town_pole'):
            k = 0 if y < 235 and seen_ else 1 if y < 420 and seen_ else 2 if y < 620 and seen_ else 3
            if nm in ('town_plot', 'town_props', 'town_garden', 'town_field') and k >= 2 and i % 3:
                continue
            least = dict(town_yard=(.02, .12, .6, 1.2), town_house=(.012, .07, .42, 1.1), town_temple=(.02, .07, .3, 1.0), town_garden=(.02, .1, .5, .8), town_field=(.05, .2, 1.0, 1.0), town_plot=(.05, .2, .7, 1.0), town_lamp=(0, .01, .03, .03)).get(nm, (.01, .05, .2, .3))[k]
            if (o.data.name, k) not in cache:
                cache[(o.data.name, k)] = prune(o.data, least)
            o.data = cache[(o.data.name, k)]
            if not len(o.data.polygons):
                continue
        out.append(o)
    return out


CROP = (604, 440, 768, 640)


def main():
    a, g = fc.args(); col = fc.fresh(); objs = build(col)
    if '--glb' in a:
        mats = [bpy.data.materials[n] for n in ('town_wall', 'town_tile', 'town_lit')]; objs = lighten(objs, mats)
        fc.write_glb(objs, os.path.join(fc.ROOT, 'assets', 'world_parts', 'far_city.glb'), unlit=('lit',), smooth_=('ground',)); return
    if '--render' in a:
        d = os.path.abspath(g('--render')); os.makedirs(d, exist_ok=True); only = g('--only', 'front,close,a1,a2,a3,a4').split(',')
        fc.dome(col); fc.ambient(); fc.setup(int(g('--samples', 24))); cam = fc.camera(); free = fc.camera('free'); j = lambda n: os.path.join(d, n + '.png')
        if '--alone' in a:
            veil = backdrop(col)
        else:                                                             # the land behind it, as it stands in the world
            import fuji; fuji.build(col); veil = None
        if 'front' in only:
            fc.shoot(cam, j('front'), (fc.W, fc.H), CROP, scale=int(g('--scale', 400))); fc.compare(j('front'), CROP, j('compare'))
        if veil:
            veil.hide_render = True
        V = dict(close=((12, 151, 7.5), (-3, 205, 2), 30), a1=((-190, 120, 90), (0, 420, 20), 30), a2=((330, 260, 130), (0, 600, 40), 30),
                 a3=((250, 1330, 250), (0, 600, 40), 30), a4=((-330, 760, 190), (0, 480, 20), 30))
        for k, (e, t, l) in V.items():
            if k in only:
                fc.look(free, e, t, l); fc.shoot(free, j(k), (1280, 720))
        if 'views' in only:                                               # round the town, then from above, then down in a street
            v = []
            for i, p in enumerate(math.radians(-110 + 360 * i / 6) for i in range(6)):
                x, y = -10 + 330 * math.cos(p), 560 + 560 * math.sin(p); v.append(((x, y, max(float(hill(x, y)), 0) + 105 + 20 * (i % 3)), (x * .25, 560 + (y - 560) * .25, float(hill(0, 560 + (y - 560) * .25))), 30))
            fc.views(free, j('views'), v + [((-5, 330, 480), (-5, 480, 30), 32), ((26, 236, 20), (-14, 330, 8), 28)])
        if 'orbit' in only:
            poses = []
            for i in range(120):
                p = math.radians(-90 + 360 * i / 120); poses.append(((-10 + 420 * math.cos(p), 560 + 640 * math.sin(p), 125 + 95 * math.sin(math.pi * i / 120) ** 2), (-5, 520, 25), 28))
            fc.film(free, os.path.join(d, 'orbit.mp4'), poses, g('--tmp', '/tmp/city_frames'))


def backdrop(col):
    """for the proofs: the haze of Fuji's foot behind the town, as fuji.py shows it"""
    v = [(-9000, 6000, -400), (9000, 6000, -400), (9000, 6000, 1100), (-9000, 6000, 1100)]
    o = fc.mesh('proof_haze', v, [(0, 1, 2, 3)], col, False); m, n = fc.material('proof_haze')
    z = n.sep(n.pos())[2]; n.out(n.emit(n.mix(n.smooth(560.0, 1150.0, z), glow((118, 91, 107)), glow((97, 74, 86))))); o.data.materials.append(m)
    return o


if __name__ == '__main__':
    main()
