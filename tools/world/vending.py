#!/usr/bin/env python3
"""The drinks corner: the red cooler in its glass case, the three narrow machines beside it (blue and green, amber, red) under
their little tiled lean-to, each a real machine: dummies behind lit glass, prices, buttons, coins, tray, vents, back.

    blender -b --factory-startup -P tools/world/vending.py                      builds it, writes assets/world_parts/vending.glb
    blender -b --factory-startup -P tools/world/vending.py -- --render DIR      also the proofs, in DIR (options as in dojo.py)

Measured on assets/poster_settled.webp through the painting's camera (tools/zombie_sol.py, B): the case faces the eye, from
column 227 to 286, its feet on row 730 (D = 10.60 m); the machines face the street on X = -4.68 m, their edges at columns
288, 308, 326 and 343 (D = 10.95 to 12.6 m), their tops on rows 578 to 582 (1.83 m over the road); the lean-to's front beam at
X = -4.50 m from column 300 to 381, from 1.94 to 2.06 m, its round tiles to 2.17 m; the navy post at columns 343 to 352. The
drinks, their names and the badges are made up.

What moves or blinks on the site is an object of its own, its UVs 0 to 1 over its face, its name fixed (tools/world/screens.py
puts an animated material on it by this name; the one it has here is the still):
    screen_vending_red      the glass of the case, the whole red face: keep what is laid on it see-through, the cooler behind is real
    light_vending_logo      the round badge's lit disc
    light_vending_1, _2, _3 the lit backs of the three windows, from the nearest machine on (green and blue, amber, red)
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.dont_write_bytecode = True
import bpy
import numpy as np
from mathutils import Matrix, Vector
import craft as C
from craft import Bench, boards, material, tiled_slope, vboards

OUT = os.path.join(C.ROOT, 'assets', 'world_parts', 'vending.glb')
TR = .15
XM, WM, DM = -4.68, .545, .62                # the machines' fronts, their width, their depth
YM = (10.95, 11.50, 12.05)
XW, XL = -5.36, -4.50                        # the wall behind, the lean-to's front
Y0, Y1 = 10.80, 13.54

CANS = {'cr': (196, 44, 46), 'cb': (44, 92, 178), 'cg': (52, 132, 84), 'co': (226, 128, 48), 'cw': (232, 230, 224), 'cn': (110, 66, 48),
        'cy': (232, 190, 70), 'cp': (206, 96, 130), 'ct': (70, 168, 180), 'ck': (48, 44, 54)}


def mats():
    m = material
    M = {
        'timber': m('timber', (136, 98, 90), (70, 50, 54), 34, 2.2, .6, lines=0.42, rough=(.55, .8), bump=.5),
        'dark': m('dark', (82, 64, 72), (38, 32, 42), 30, 2, .6, lines=0.42, rough=(.55, .85), bump=.5),
        'clad': m('clad', (178, 82, 98), (116, 48, 70), 24, 1.6, .5, lines=0.42, rough=(.55, .8), bump=.45, stain=(136, 66, 84), stain_at=.62),
        'tile': m('tile', (100, 104, 128), (56, 58, 78), 12, 8, .5, .6, rough=(.28, .5), bump=.2, stain=(104, 110, 124), stain_at=.67),
        'tilem': m('tilem', (96, 114, 98), (56, 72, 62), 14, 10, .7, .7, rough=(.5, .8), bump=.4),
        'navy': m('navy', (76, 82, 150), (44, 48, 98), 14, 3, .5, .5, lines=0.42, rough=(.4, .65), bump=.2, stain=(110, 84, 82), stain_at=.70),
        'conc': m('conc', (128, 122, 134), (86, 82, 96), 24, 24, .6, .7, rough=(.7, .92), bump=.4, stain=(92, 92, 92), stain_at=.58),
        'frame': m('frame', (134, 148, 158), (78, 90, 102), 6, 3, .4, .7, rough=(.42, .7), bump=.10, spec=.3, stain=(124, 90, 74), stain_at=0.67),
        'blackm': m('blackm', (78, 80, 92), (44, 46, 56), 14, 14, .4, .4, rough=(.35, .6), bump=.12),
        'inner': m('inner', (58, 40, 40), (34, 24, 26), 10, 3, .4, .4, rough=(.5, .7), bump=.1),
        'red': m('red', (214, 40, 28), (146, 18, 18), 6, 3, .4, .7, rough=(.22, .45), bump=.10, spec=.3, stain=(120, 52, 44), stain_at=0.7),
        'redd': m('redd', (150, 26, 28), (104, 16, 22), 6, 3, .3, .4, rough=(.25, .4), bump=.05, coat=.3),
        'cream': m('cream', (240, 226, 198), (196, 178, 150), 6, 3, .4, .7, rough=(.25, .5), bump=.10, spec=.3, stain=(176, 128, 96), stain_at=0.68),
        'steel': m('steel', (176, 180, 190), (128, 132, 146), 40, 4, .4, .5, rough=(.2, .42), bump=.06, metal=.85),
        'blue': m('blue', (38, 72, 96), (22, 42, 60), 6, 3, .4, .7, rough=(.42, .7), bump=.10, spec=.3, stain=(110, 84, 72), stain_at=0.665),
        'green': m('green', (62, 146, 112), (34, 92, 74), 6, 3, .4, .7, rough=(.42, .7), bump=.10, spec=.3, stain=(120, 96, 76), stain_at=0.665),
        'rust': m('rust', (100, 66, 46), (64, 40, 30), 6, 3, .4, .7, rough=(.42, .7), bump=.10, spec=.3, stain=(84, 56, 48), stain_at=0.68),
        'wine': m('wine', (62, 26, 30), (40, 14, 20), 6, 3, .4, .7, rough=(.42, .7), bump=.10, spec=.3, stain=(96, 60, 52), stain_at=0.68),
        'void': m('void', (16, 14, 18), None, 10, 10, .3, fine=-.25, rough=(.8, .95), spec=.1, bump=0),
        'flank': m('flank', (160, 24, 22), (104, 12, 14), 6, 3, .4, .7, rough=(.35, .6), bump=.08, spec=.35, stain=(96, 44, 40), stain_at=.69),
        'creamd': m('creamd', (186, 172, 150), (140, 124, 106), 6, 4, .3, .5, rough=(.35, .6), spec=.35),
        'white': m('white', (236, 234, 228), (200, 198, 196), 10, 10, .3, .4, rough=(.4, .6), bump=.05),
        'paper': m('paper', (238, 230, 212), (208, 196, 172), 14, 14, .3, .4, rough=(.8, .9)),
        'ink': m('ink', (44, 34, 40), None, 14, 14, .3, rough=(.4, .6)),
        'rubber': m('rubber', (40, 40, 46), (24, 24, 28), 14, 14, .4, rough=(.6, .8), bump=.15),
        'plastic': m('plastic', (70, 96, 168), (44, 62, 118), 10, 10, .4, .5, rough=(.4, .6), bump=.1),
        'glass': m('glass', (150, 170, 190), rough=(.02, .05), alpha=.14),
        'back': m('back', (120, 130, 150), rough=(.5, .6), emit=(168, 182, 214), emit_k=.95),
        'tube': m('tube', (240, 244, 255), rough=(.5, .6), emit=(222, 232, 255), emit_k=3.0),
        'warmt': m('warmt', (255, 236, 210), rough=(.5, .6), emit=(255, 206, 150), emit_k=3.0),
        'neon': m('neon', (255, 90, 60), rough=(.4, .5), emit=(255, 44, 26), emit_k=1.15),
        'disc': m('disc', (120, 112, 90), rough=(.4, .5), emit=(240, 216, 174), emit_k=1.0),
        'dred': m('dred', (120, 24, 20), rough=(.3, .5), emit=(150, 26, 20), emit_k=.8),
        'slot': m('slot', (150, 140, 120), rough=(.4, .5), emit=(216, 208, 178), emit_k=.95),
        'hg': m('hg', (60, 90, 60), rough=(.3, .5), emit=(112, 152, 108), emit_k=1.0), 'ha': m('ha', (100, 70, 30), rough=(.3, .5), emit=(158, 108, 46), emit_k=1.0),
        'hr': m('hr', (110, 30, 30), rough=(.3, .5), emit=(156, 54, 50), emit_k=1.0),
        'hgl': m('hgl', (90, 130, 90), rough=(.3, .5), emit=(140, 168, 130), emit_k=1.0), 'hal': m('hal', (140, 100, 50), rough=(.3, .5), emit=(182, 134, 70), emit_k=1.0),
        'hrl': m('hrl', (150, 50, 50), rough=(.3, .5), emit=(178, 78, 72), emit_k=1.0),
        'shelf': m('shelf', (190, 200, 224), (160, 168, 196), 20, 4, .3, .3, rough=(.3, .5), emit=(136, 152, 192), emit_k=.8),
        'bare': m('bare', (170, 168, 172), (120, 104, 98), 30, 30, .6, .4, rough=(.35, .6), metal=.5), 'rustm': m('rustm', (150, 82, 50), (84, 44, 34), 40, 40, .8, .5, rough=(.8, .95), bump=.5),
        'dirt': m('dirtm', (62, 54, 56), (40, 36, 40), 20, 20, .5, .4, rough=(.85, .95)),
        'cap': m('cap', (122, 124, 144), (76, 78, 98), 20, 20, .6, .6, rough=(.4, .65), bump=.25, stain=(120, 122, 126), stain_at=.62),
        'case': m('case', (50, 20, 20), (30, 12, 14), 10, 8, .25, .3, rough=(.75, .9), spec=.15, bump=.05),
        'halo': m('halo', (2, 1, 1), (1, 1, 1), fine=-.25, rough=(.9, .95), spec=.0, bump=0, emit=(205, 34, 20), emit_k=1.0, grad=((1, 1, 1), .5, .5, (.20, .42, .0))),
        'led': m('led', (60, 200, 90), rough=(.4, .5), emit=(90, 255, 130), emit_k=1.6), 'ledr': m('ledr', (200, 60, 50), rough=(.4, .5), emit=(255, 84, 60), emit_k=1.6),
        'ledb': m('ledb', (60, 120, 220), rough=(.4, .5), emit=(90, 160, 255), emit_k=1.5),
        'alu': m('alu', (222, 226, 234), (190, 196, 208), 30, 30, .3, .3, rough=(.18, .3), bump=.02, metal=.65),
        'infol': m('infol', (176, 172, 180), (150, 146, 156), 10, 10, .3, .3, rough=(.4, .6)),
        'edge': m('edge', (226, 228, 236), (200, 204, 214), 20, 4, .3, .3, rough=(.25, .5), emit=(170, 168, 178), emit_k=.7),
        'info': m('info', (132, 130, 138), (84, 82, 92), 160, 3, .7, .8, rough=(.2, .4), emit=(150, 146, 156), emit_k=.18),
    }
    M['drink'] = m('drink', (232, 232, 232), (214, 214, 214), 20, 8, .15, .1, rough=(.16, .26), bump=.0, coat=.5, metal=.14)
    M['smoke'] = m('smoke', (60, 64, 76), rough=(.02, .05), alpha=.62)
    M['pet'] = m('pet', (150, 170, 190), rough=(.02, .05), alpha=.25)
    return M


# ---------------------------------------------------------------- the drinks
def round_(x, y, r):
    """what is printed flat, rolled on a can"""
    def f(p):
        a = (p[:, 0] - x) / r
        q = r + np.maximum(0, (y - r) - p[:, 1]) + .0002
        return np.stack([x + q * np.sin(a), y - q * np.cos(a), p[:, 2]], 1)
    return f


def patch(b, mat, x, y, r, u, z, w, h, lift=.0004, disc=False, n=22):
    """a piece of print lying on a can's side: a disc or a band, `u` along the girth from the side one sees"""
    q = np.linspace(-1, 1, n)
    P = []
    for v in np.linspace(-1, 1, n if disc else 4):
        k = math.sqrt(max(0, 1 - v * v)) if disc else 1
        a = (u + q * k * w / 2) / r
        P.append(np.stack([x + (r + lift) * np.sin(a), y - (r + lift) * np.cos(a), np.full(n, z + v * h / 2)], 1))
    b.grid(mat, np.array(P), spread=0)


def can(b, c, body, band, h=.115, r=.030, mark=True):
    """a drawn can: its neck and its rim of bare metal, its print in flat bands, a mark and small writing rolled with it"""
    x, y, z = c
    n = 34 if mark else 16
    L = lambda m, pr, k=n: b.lathe(m, pr, c, n=k, caps=False, spread=0)
    if not mark:                                                  # (those behind: the same can, its print left plain)
        b.lathe(body, [(r * .95, .004), (r, .014), (r, h * .34)], c, n=n, caps=False, spread=0, smooth=True); L(band, [(r, h * .34), (r, h * .66)])
        b.lathe(body, [(r, h * .66), (r, h - .016), (r * .88, h - .005)], c, n=n, caps=False, spread=0, smooth=True); L('alu', [(r * .88, h - .005), (r * .88, h + .001), (r * .78, h - .002), (0, h - .002)])
        return
    L('alu', [(r * .84, 0), (r * .93, .003), (r * .96, .007)])
    b.lathe(body, [(r * .955, .006), (r * .99, .010), (r, .015), (r, h * .34)], c, n=n, caps=False, spread=0, smooth=True)
    L(band, [(r, h * .34), (r, h * .66)])
    b.lathe(body, [(r, h * .66), (r, h - .017), (r * .97, h - .011), (r * .88, h - .005)], c, n=n, caps=False, spread=0, smooth=True)
    L('alu', [(r * .87, h - .006), (r * .90, h - .002), (r * .895, h + .001), (r * .86, h + .002), (r * .80, h + .001), (r * .79, h - .003), (0, h - .003)], max(16, n // 2))
    lite = CANS.get(band) or tuple(int(band[i:i + 2], 16) for i in (1, 3, 5)) if band in CANS or band[0] == '#' else (230, 230, 230)
    lite = '#%02x%02x%02x' % tuple(int(q * .45 + 140) for q in lite)
    for z0_, z1_, m_ in ((.325, .340, 'cw'), (.655, .672, lite), (.12, .135, lite)):
        L(m_, [(r * 1.004, h * z0_), (r * 1.004, h * z1_)])
    if not mark:
        return
    T = lambda m, s_, u, z_, k_, bd=.02: b.text(m, s_, (x + u, y - r - .0005, z + z_), (1, 0, 0), (0, 0, 1), k_, .0002, bold=bd, warp=round_(x, y, r + .0004))
    ic = b.r.random()
    dark = sum(CANS.get(band) or tuple(int(band[i:i + 2], 16) for i in (1, 3, 5))) < 400 if band in CANS or band[0] == '#' else False
    w_ = 'cw' if dark else 'ck'
    if ic < .30:                                                  # (a disc with its one letter)
        patch(b, b.r.choice(('cy', 'cw', 'cr')), x, y, r, 0, z + h * .50, .037, .037, disc=True)
        T('ck', b.r.choice('茶麦桃柚'), 0, h * .50, .022)
    elif ic < .55:                                                # (a label going half round, a line under the name)
        patch(b, b.r.choice(('cw', 'cw', lite)), x, y, r, 0, z + h * .50, .056, h * .25)
        T(b.r.choice(('cr', 'ck', 'cb')), b.r.choice(('麦茶', '天然', '桃水', '珈琲', '緑茶')), 0, h * .53, .018)
        patch(b, b.r.choice(('cr', 'cb', 'cg')), x, y, r, 0, z + h * .41, .034, .0026, .0007)
    elif ic < .72:                                                # (rising stripes, a star)
        for q in range(3):
            patch(b, ('cw', lite, 'cy')[q], x, y, r, -.018 + q * .018, z + h * (.43 + .05 * q), .012, h * (.14 + .09 * q))
        T(w_, 'SODA', 0, h * .78, .011)
    else:                                                         # (the name down the side)
        for q, t in enumerate(b.r.choice(('柚子', '蜜柑', '林檎', '氷水', '涼風'))):
            T(w_, t, 0, h * (.58 - .17 * q), .019)
    for q in range(3):                                            # (the small print)
        patch(b, lite, x, y, r, -.003 * (q % 2), z + h * (.285 - q * .028), (.030, .022, .026)[q], .0011, .0006, n=8)


def bottle(b, c, liquid, label, cap, h=.150, r=.029, mark=True):
    x, y, z = c
    n = 36 if mark else 14
    b.lathe(liquid, [(r * .8, 0), (r * .96, .005), (r, .012), (r, h * .28)], c, n=n, caps=False, spread=0, smooth=True)
    b.lathe(label, [(r * 1.015, h * .28), (r * 1.015, h * .60)], c, n=n, caps=False, spread=0)
    pale = CANS.get(liquid) or tuple(int(liquid[i:i + 2], 16) for i in (1, 3, 5))
    pale = '#%02x%02x%02x' % tuple(int(q * .62 + 92) for q in pale)
    b.lathe(pale, [(r, h * .60), (r * .98, h * .68), (r * .80, h * .76), (r * .5, h * .86), (r * .42, h * .88)], c, n=n, caps=False, spread=0, smooth=True)
    b.lathe(cap, [(r * .5, h * .88), (r * .5, h * .99), (r * .4, h)], c, n=18, spread=0)
    b.lathe('cw', [(r * 1.022, h * .575), (r * 1.022, h * .590)], c, n=n, caps=False, spread=0)
    if not mark:
        return
    R = r * 1.015
    patch(b, 'cw', x, y, R, 0, z + h * .435, .030, h * .24)
    for i, q in enumerate(b.r.choice(('お茶', '天然', '柚子', '桃水', '麦茶', '林檎'))):
        b.text(b.r.choice(('ck', 'cg', 'cr')), q, (x, y - R - .0005, z + h * (.49 - .115 * i)), (1, 0, 0), (0, 0, 1), .0165, .0002, bold=.02, warp=round_(x, y, R + .0006))


# ---------------------------------------------------------------- one narrow machine
def machine(b, y, body, frame, header, pal, k):
    b.group = f'machine{k}'
    b.push((XM, y, 0), rz=math.pi / 2)                               # x along the street, -y out to it
    w, d, z0, z1 = WM, DM, TR + .012, 1.835
    # the sheet body: sides, top, back; the door's frame
    for x in (.004, w - .026):
        b.box(body, (x, .035, z0 + .06), (x + .022, d, z1 - .012), .006, grain=2, spread=.03)
    b.box(body, (.004, .03, z1 - .03), (w - .004, d, z1), .008, spread=.03)
    b.box('blackm', (.02, .04, z0 + .05), (w - .02, d - .02, z0 + .10), .002)
    b.box('inner', (.02, .375, z0 + .10), (w - .02, .215, z1 - .03), 0)
    b.box('frame', (.022, d - .035, .75), (w - .022, d - .025, z1 - .03), .002, 1.1)
    for x in (.06, w - .06):
        for yy in (.07, d - .07):
            b.cyl('rubber', (x, yy, TR - .002), (x, yy, z0 + .06), .022, n=14, bev=.003); b.cyl('steel', (x, yy, z0 + .02), (x, yy, z0 + .055), .012, n=8)
    F = -.0
    door = lambda a, c, e, f, mt=frame, bv=.006, pr=0: b.box(mt, (a, F - pr, c), (e, .036, f), bv, spread=.03)
    door(.004, .245, .028, z1); door(w - .028, .245, w - .004, z1)                          # (the door's stiles)
    door(.028, 1.800, w - .028, z1); door(.028, 1.500, w - .028, 1.530)
    door(.028, .945, w - .028, .998, pr=.004)
    # the header: a lit picture in its frame, a dark band with the word
    b.box(header, (.030, .205, 1.605), (w - .030, .215, 1.80), 0, spread=0)
    for lo_, hi_ in (((.030, .012, 1.605), (.033, .205, 1.80)), ((w - .033, .012, 1.605), (w - .030, .205, 1.80)), ((.030, .012, 1.797), (w - .030, .205, 1.80))):
        b.box(header, lo_, hi_, 0, spread=0)
    b.box(('cg', 'cn', 'redd')[k], (.030, .012, 1.604), (w - .030, .205, 1.612), .002, .7)
    b.cyl('tube', (.06, .030, 1.790), (w - .06, .030, 1.790), .005, n=8); b.box('steel', (.05, .018, 1.782), (w - .05, .024, 1.799), .001)
    b.box('glass', (.031, .009, 1.606), (w - .031, .011, 1.799), 0)
    b.box(frame, (.030, .004, 1.530), (w - .030, .02, 1.605), .003, .55)
    b.text('cw', ('つめた〜い', 'あったか〜い', 'つめた〜い')[k], (w / 2, .003, 1.566), (1, 0, 0), (0, 0, 1), .036, .001, bold=.015)
    for i in range(14):                                                                  # (a burst of rays behind the drinks)
        a = math.pi * (i + .5) / 14
        ray = lambda t, r_: (min(w - .034, max(.034, w / 2 + r_ * math.cos(t))), min(1.796, 1.645 + r_ * math.sin(t)))
        if i % 2:
            b.prism(('hgl', 'hal', 'hrl')[k], [ray(a - .07, .05), ray(a - .07, .27), ray(a + .07, .27), ray(a + .07, .05)], 'xz', .2030, .2046, spread=0)
    for h_, y_ in ((.040, .150), (.022, .095)):                                            # (two hills cut one before the other)
        b.prism(('cg', 'cn', 'redd')[k], [(.034, 1.610), (w - .034, 1.610)] + [(w - .034 - (w - .068) * q / 12, 1.612 + h_ * (.55 + .45 * math.sin(q * .9 + h_ * 90))) for q in range(13)], 'xz', y_, y_ + .008, .6 if y_ > .1 else .45, bev=.001, spread=0)
    # (a row of five across the front, each turned a little to the street)
    pics = [[('c', '#3c8a3c', '#2c6428', .074), ('b', '#b4bcb8', '#2f5a3c', .118), ('c', '#a4b0a4', '#3c6c44', .070), ('b', '#6cae74', '#dfe6d8', .108), ('c', '#345c3c', '#4c7c54', .078)],
            [('c', '#4a2c20', '#6c4630', .078), ('b', '#5c4018', '#8c6c30', .104), ('c', '#a08838', '#7c6420', .066), ('c', '#d09a40', '#6c3c18', .078), ('b', '#8c5a20', '#e0c080', .112)],
            [('c', '#c05860', '#7c1c24', .078), ('c', '#a82c38', '#c88088', .064), ('b', '#c83c4c', '#f0d0cc', .112), ('c', '#8c1c28', '#e09090', .078), ('c', '#5c1418', '#a86064', .088)]][k]
    for i, (sh, c, lab, h) in enumerate(pics):
        b.push((.082 + i * (w - .164) / 4, (.060, .082, .054, .086, .058)[i], 1.612), rz=-.62, sc=1.14)
        if sh == 'b':
            bottle(b, (0, 0, 0), c, lab, 'cw', h=h * 1.12, r=.028)
        else:
            can(b, (0, 0, 0), c, lab, h=h * 1.12, r=.031)
        b.pop()
    if k == 0:
        for q, t in ((.445, .5), (.480, -.4), (.462, .1)):
            b.prism('#2f6b34', [(q + .022 * math.sin(t), 1.742), (q + .011, 1.720), (q, 1.690), (q - .011, 1.720)], 'xz', .075, .083, bev=.001)
    if k == 1:                                                                           # (the amber one's orange burst, its cup's steam)
        for i in range(9):
            a = i * 2 * math.pi / 9
            b.lathe(('#d0701c', '#c8941c')[i % 2], [(.017, 0), (.014, .006), (0, .008)], (.420 + .030 * math.cos(a), .070, 1.688 + .034 * math.sin(a)), (0, -1, 0), 12, smooth=True)
        b.lathe('#a8a040', [(.022, 0), (.018, .008), (0, .010)], (.420, .066, 1.688), (0, -1, 0), 16, smooth=True)
    for i in range(6):
        b.ball('cw', (.06 + .425 * b.r.random(), .04 + .12 * b.r.random(), 1.745 + .045 * b.r.random()), b.r.uniform(.002, .005), 8)
    # the window: its lit back, three glass shelves of dummies, tubes up both sides, the panes
    x0, x1, q0, q1 = .030, w - .030, .998, 1.500
    b.panel(f'light_vending_{k + 1}', 'back', ((x0, .360, q0), (x1, .360, q0), (x1, .360, q1), (x0, .360, q1)))
    b.box('white', (x0, .3615, q0), (x1, .366, q1), 0)
    for a in (x0 - .001, x1 - .003):
        b.box('white', (a, .014, q0), (a + .004, .36, q1), 0)
    b.box('white', (x0, .014, q1 - .004), (x1, .36, q1), 0)
    b.cyl('tube', (x0 + .02, .026, q1 - .010), (x1 - .02, .026, q1 - .010), .005, n=8)
    for r, z in enumerate((1.355, 1.190, 1.040)):
        b.box('white', (x0, .022, z), (x1, .358, z + .008), .002)
        b.box('shelf', (x0, .008, z - .020), (x1, .024, z + .010), .003, 1.0)
        n = 6
        for i in range(n):
            x = x0 + .034 + (i + .5) * (x1 - x0 - .068) / n
            g = pal[r][i]
            hh = (.146 if g[0] == 'b' else .122 if r == 0 else .116) * (.92, 1, .97, 1, .95, 1)[(i * 2 + r + k) % 6]
            b.box('steel', (x - (x1 - x0 - .068) / n / 2 - .0008, .030, z + .008), (x - (x1 - x0 - .068) / n / 2 + .0008, .34, z + .030), 0)        # (the lanes' rails)
            for q, (dx, yy) in enumerate([] if (k, r, i) in ((1, 1, 4), (0, 2, 2)) else [(0, .058)] + [(b.r.uniform(-.003, .003), .058 + .068 * (q_ + 1)) for q_ in range(3)]):          # (four to a lane, one behind the other; two lanes sold out)
                c_ = (x + dx, yy, z + .008)
                if g[0] == 'b':
                    bottle(b, c_, g[1], g[2], ('cw', g[2], 'cw', 'cr')[(i + r) % 4], h=hh, r=.0300, mark=q == 0)
                else:
                    can(b, c_, g[1], g[2], h=hh, r=.0312, mark=q == 0)
            if k == 0 and r == 0 and i == 1:                              # (the blue tag across the second and the third)
                b.obox('#2f8fd0', (x + .034, .0195, z + .118), (.046, .0016, .017), Matrix.Rotation(-.45, 3, 'Y'), .0006); b.text('cw', '新発売', (x + .034, .0182, z + .118), (math.cos(.45), 0, math.sin(.45)), (-math.sin(.45), 0, math.cos(.45)), .0125, .0006, bold=.02)
            z -= .020
            # price and button under each
            b.box('paper', (x - .024, .005, z + .012), (x + .024, .009, z + .027), .001)
            b.text('ink' if b.r.random() < .8 else 'cr', b.r.choice(('120', '130', '110', '150', '100')), (x, .0045, z + .0195), (1, 0, 0), (0, 0, 1), .0145, .0008, font='Inter.woff2', bold=.03)
            z += .0005
            sold = b.r.random() < .12
            b.box('ledr' if sold else ('ledb', 'led', 'ledb')[k] if b.r.random() < .85 else 'ledr', (x - .021, .001, z), (x + .021, .009, z + .009), .002)
            z += .0195
    b.box('glass', (x0, .010, q0 + .03), (x1, .013, q1), 0)
    b.box('steel', (x0, .004, q1 - .006), (x1, .014, q1), .001); b.box('steel', (x0 - .002, .002, q0), (x0 + .004, .014, q1), .001, grain=2); b.box('steel', (x1 - .004, .002, q0), (x1 + .002, .014, q1), .001, grain=2)
    # the lower door: its sheet, the lit notice, the coin plate, the tray
    lo = body if k == 0 else frame if k == 1 else body
    for p_, q_ in (((.028, .245), (w - .028, .292)), ((.028, .448), (w - .028, .945)), ((.028, .292), (.060, .448)), ((.316, .292), (w - .028, .448))):
        b.box(lo, (p_[0], .004, p_[1]), (q_[0], .036, q_[1]), .002, spread=0)
    for p_, q_ in (((.034, .25), (w - .034, .288)), ((.034, .452), (w - .034, .94)), ((.332, .288), (w - .034, .452))):
        b.skin(lo, p_[0], q_[0], p_[1], q_[1], .0034, .045)
    b.box('frame', (.036, -.004, .650), (.306, .010, .925), .004, .9)
    b.box('info', (.046, -.006, .662), (.292, .0, .915), .001)                           # (a frosted plate, its bright edges)
    b.box('steel', (.292, -.007, .658), (.296, .0, .918), .001, 1.2, grain=2); b.box('steel', (.046, -.007, .657), (.296, .0, .661), .001, 1.2)
    b.lathe('infol', [(.050, 0), (.050, .0012), (.043, .0012), (.043, 0)], (.112, -.006, .850), (0, -1, 0), 26, False)
    b.text('infol', ('冷', '温', '旨')[k], (.112, -.007, .850), (1, 0, 0), (0, 0, 1), .058, .001, bold=.01)
    b.text('infol', ('ひんやり', 'ほっと', 'しゅわっ')[k], (.222, -.0065, .850), (1, 0, 0), (0, 0, 1), .024, .001, bold=.01)
    for i in range((4, 0, 2)[k]):
        b.box('infol', (.065, -.0068, .765 - i * .024), (.065 + b.r.uniform(.12, .20), -.006, .769 - i * .024), 0)
    if k == 1:                                                                           # (here a small drawing: a steaming cup; there a list of prices)
        b.lathe('infol', [(.036, 0), (.030, .0008)], (.120, -.006, .735), (0, -1, 0), 24, a0=0, a1=2 * math.pi)
        for q in range(3):
            b.tube('infol', [(.20 + q * .018, -.0065, .690), (.208 + q * .018, -.0065, .715), (.196 + q * .018, -.0065, .745), (.204 + q * .018, -.0065, .775)], .0022, 5)
    if k == 2:
        for q in range(3):
            b.text('infol', ('100', '120', '150')[q], (.235, -.0065, .770 - q * .034), (1, 0, 0), (0, 0, 1), .022, .0008, font='Inter.woff2', bold=.01); b.box('infol', (.065, -.0068, .768 - q * .034), (.17, -.006, .772 - q * .034), 0)
    x = .345
    b.box('blackm', (x, -.004, .655), (w - .038, .010, .930), .005, 1.1)
    b.box('steel', (x + .006, -.009, .665), (w - .044, .0, .850), .005, .85)
    b.box('blackm', (x + .010, -.010, .866), (w - .050, .0, .918), .003); b.text(('ledr', 'ledr', 'ledr')[k], ('120', '000', '130')[k], (x + .070, -.0105, .893), (1, 0, 0), (0, 0, 1), .028, .001, font='DejaVuSansMono.woff2')
    b.box('ink', (x + .030, -.0105, .824), (x + .080, -.008, .829), 0); b.box('steel', (x + .022, -.0115, .814), (x + .088, -.008, .839), .003, 1.1); b.box('ink', (x + .032, -.0125, .824), (x + .078, -.0105, .829), 0)
    b.lathe('steel', [(.013, 0), (.013, .008), (.010, .010)], (w - .064, -.009, .826), (0, -1, 0), 16); b.box('ink', (w - .0655, -.0205, .817), (w - .0625, -.0185, .835), 0)
    b.box('blackm', (x + .014, -.011, .738), (w - .052, .0, .782), .003); b.box('edge', (x + .026, -.012, .757), (w - .066, -.010, .763), 0); b.box('ledb', (x + .026, -.0120, .770), (x + .050, -.010, .774), 0)
    b.obox('steel', (x + .038, -.014, .702), (.034, .010, .012), Matrix.Rotation(.35, 3, 'Y'), .003)
    b.lathe('steel', [(.010, 0), (.010, .006), (.007, .007)], (w - .070, -.009, .702), (0, -1, 0), 14); b.box('ink', (w - .071, -.0165, .696), (w - .069, -.0155, .708), 0)
    # coins' cup
    b.box('steel', (x + .055, -.006, .350), (w - .045, .008, .425), .005); b.lathe('blackm', [(.030, -.002), (.026, .0), (.024, -.030), (0, -.032)], ((x + w + .010) / 2, -.0065, .385), (0, -1, 0), 20, False, .7)
    b.obox('pet', (x + .108, -.010, .388), (.086, .002, .045), Matrix.Rotation(.2, 3, 'X'), 0)
    # the tray: a dark mouth, its flap ajar, a drink left in it
    a0, a1, t0, t1 = .046, .330, .278, .462
    for lo_, hi_ in (((a0, t0), (a0 + .014, t1)), ((a1 - .014, t0), (a1, t1)), ((a0, t1 - .014), (a1, t1)), ((a0, t0), (a1, t0 + .014))):
        b.box('steel', (lo_[0], -.012, lo_[1]), (hi_[0], .010, hi_[1]), .004)
    b.box('blackm', (.058, .300, .285), (.318, .306, .455), 0, .6); b.box('blackm', (.054, .01, .285), (.060, .30, .455), 0, .7); b.box('blackm', (.316, .01, .285), (.322, .30, .455), 0, .7); b.box('blackm', (.058, .01, .448), (.318, .30, .454), 0, .6)
    b.obox('steel', (.188, .155, .310), (.258, .295, .006), Matrix.Rotation(.12, 3, 'X'), .001, .8)
    b.push((.10 + .05 * k, .060, .340), ry=math.pi / 2); can(b, (0, 0, 0), ('cb', 'cn', 'cr')[k], 'cw', h=.116, r=.030); b.pop()
    b.obox('smoke', ((a0 + a1) / 2, .004, (t0 + t1) / 2 + .012), (a1 - a0 - .034, .005, t1 - t0 - .045), Matrix.Rotation((-.03, -.09, -.02)[k], 3, 'X'), .002, .7)
    b.box('infol', (a0 + .10, -.004, t1 - .034), (a1 - .10, .002, t1 - .024), .001, .8)
    b.text('infol', '取出口', ((a0 + a1) / 2, -.0035, t0 + .05), (1, 0, 0), (0, 0, 1), .026, .001)
    # the apron with its arch, the hinges, the lock, stickers
    n = 12
    arch = [(.004, z0), (.07, z0)] + [(.07 + (w - .14) * i / n, z0 + .055 * math.sin(math.pi * i / n) ** .6) for i in range(1, n)] + [(w - .07, z0), (w - .004, z0), (w - .004, .245), (.004, .245)]
    b.prism(frame, arch, 'xz', -.004, .030, bev=.004, tint=1.05)
    b.box('ink', (.02, .032, z0), (w - .02, .036, .245), 0)
    for z in (.40, 1.10, 1.70):
        b.cyl('steel', (.001, .012, z - .035), (.001, .012, z + .035), .006, n=10)
    b.box('steel', (w - .026, -.006, 1.18), (w - .008, .002, 1.30), .003); b.cyl('blackm', (w - .017, -.009, 1.21), (w - .017, -.004, 1.21), .005, n=12)
    b.box('cy', (w - .13, .0032, .56), (w - .045, .006, .62), .001); b.text('ink', '20歳未満不可' if k == 9 else '故障の時は', (w - .0875, .003, .603), (1, 0, 0), (0, 0, 1), .014, .0006); b.text('ink', '0120-00', (w - .0875, .003, .578), (1, 0, 0), (0, 0, 1), .018, .0006, font='Inter.woff2')
    b.box('cw', (.05, .0032, .56), (.10, .006, .61), .001); b.lathe('cg', [(.018, 0), (.018, .0008)], (.075, .0032, .585), (0, -1, 0), 14)
    # (its years in the street: flakes at the edges, scuffs round the tray and the slots, rust from the feet, a run under each lock)
    b.chips('bare', .032, w - .032, .25, .94, .0030, 26, .007); b.chips('rustm', .032, w - .032, .25, .94, .0027, 16, .008, foot=.7)
    b.chips('bare', .004, w - .004, .215, .245, -.0046, 12, .007); b.chips('rustm', .004, .07, z0 + .002, .24, -.0047, 9, .010, foot=.6); b.chips('rustm', w - .07, w - .004, z0 + .002, .24, -.0047, 9, .010, foot=.6)
    b.chips('bare', .028, w - .028, .950, .994, -.0046, 9, .005); b.chips('bare', .004, .028, .25, 1.82, -.0006, 14, .005); b.chips('bare', w - .028, w - .004, .25, 1.82, -.0006, 16, .005)
    b.chips('dirt', .05, .33, .468, .50, .0029, 10, .010, False, 1.6); b.chips('dirt', .06, .32, .25, .272, .0029, 12, .010, False)
    b.chips('dirt', .36, .50, .945, .95, .0029, 3, .004, False)
    for x_, z_, t_, m_ in [((.150, .600, .1, 'cr'), (.255, .575, -.15, 'cy')), ((.095, .545, .3, 'ct'),), ((.130, .575, -.2, 'cy'), (.190, .612, .1, 'cw'), (.42, .30, .15, 'cb'))][k]:
        b.obox(m_, (x_, .0026, z_), (.046, .001, .030), Matrix.Rotation(t_, 3, 'Y'), 0); b.obox('cw', (x_, .0021, z_ + .003), (.034, .001, .010), Matrix.Rotation(t_, 3, 'Y'), 0)
    # the sides: pressed panels, louvres, a rating plate
    for x, s in ((.004, -1), (w - .004, 1)):
        for a, c in ((.95, 1.72), (.55, .90)):
            for q in ((.10, a, .106, c), (d - .10, a, d - .094, c), (.10, a, d - .094, a + .006), (.10, c - .006, d - .094, c)):
                b.box(body, (x, q[0], q[1]), (x + s * .004, q[2], q[3]), .0015, 1.12)
        for i in range(9):
            b.obox(body, (x + s * .005, d * .52, .27 + i * .026), (.012, .34, .006), Matrix.Rotation(s * .7, 3, 'Y'), .001, 1.15)
            b.box('ink', (x - .001, d * .52 - .17, .262 + i * .026), (x + s * .0015, d * .52 + .17, .268 + i * .026), 0)
    b.box('white', (.000, .14, .58), (.004, .26, .66), .001)
    # the back: the coil on its rack, the compressor behind its grille, labels, the lead
    b.box('blackm', (.03, d - .02, .27), (w - .03, d + .0, .74), .004, .9)
    for i in range(16):
        b.box('ink', (.05, d - .001, .30 + i * .026), (w - .05, d + .002, .312 + i * .026), 0, .5)
    for i in range(17):
        b.obox('blackm', (w / 2, d + .004, .294 + i * .026), (w - .09, .010, .005), Matrix.Rotation(.5, 3, 'X'), .001, 1.4)
    pts = []
    for i in range(13):
        z = .84 + i * .07
        pts += [(.07, d + .018, z), (w - .07, d + .018, z)] if i % 2 == 0 else [(w - .07, d + .018, z), (.07, d + .018, z)]
    b.tube('steel', pts, .0055, 8, .8, bend=.03)
    for i in range(20):
        b.cyl('steel', (.09 + i * (w - .18) / 19, d + .025, .82), (.09 + i * (w - .18) / 19, d + .025, 1.70), .0018, n=5, caps=False, tint=.9)
    for z in (.86, 1.66):
        b.box('steel', (.05, d - .025, z), (.07, d + .022, z + .03), .002); b.box('steel', (w - .07, d - .025, z), (w - .05, d + .022, z + .03), .002)
    b.push((w / 2, d - .0, 0), rz=math.pi)
    b.box('cy', (-.20, -.0045, 1.735), (-.06, 0, 1.79), .001); b.text('ink', '高電圧注意', (-.13, -.005, 1.762), (1, 0, 0), (0, 0, 1), .024, .0006, bold=.01)
    b.box('white', (.04, -.0045, 1.735), (.20, 0, 1.79), .001)
    for i in range(4):
        b.box('ink', (.05, -.005, 1.744 + i * .010), (.05 + b.r.uniform(.08, .14), -.0042, 1.747 + i * .010), 0)
    b.pop()
    b.tube('rubber', [(.40, d - .005, .62), (.40, d + .045, .60), (.34, d + .08, .46), (.25, d + .12, .46), (.22, d + .165, .55)], .0065, 8, bend=.06)
    b.box('blackm', (.37, d - .002, .59), (.43, d + .014, .65), .004)
    b.tube('steel', [(.10, d + .018, .84), (.10, d + .018, .76), (.10, d - .01, .72)], .006, 8, .9, bend=.02)
    b.pop()


# ---------------------------------------------------------------- the red cooler in its glass case
def case(b):
    b.group = 'cooler'
    f, k = 10.60, 10.92
    x0, x1, z0, z1 = -5.225, -4.574, TR, 1.824
    r = lambda y: x1 - (y - f) * .42                                # (its right side leans away with the look, as painted)

    def slab(mat, a, c, y0, y1, bv=.006, left=x0, t=1.0, inset=0.0):
        b.prism(mat, [(left, y0), (r(y0) - inset, y0), (r(y1) - inset, y1), (left, y1)], 'xy', a, c, bev=bv, tint=t)
    slab('blackm', z0, .283, f + .015, k, .008, x0 + .008, .8, .01)                          # the dark foot
    slab('frame', .283, .350, f, k, .008)
    slab('frame', 1.741, z1, f, k, .010)
    slab('blackm', z1, z1 + .02, f + .04, k - .03, .006, x0 + .05, 1, .05)
    b.box('frame', (x0, f, .350), (-5.192, k, 1.741), .006, grain=2)
    b.prism('frame', [(-4.629, f), (x1, f), (r(k), k), (r(k) - .03, k), (-4.655, f + .06), (-4.629, f + .05)], 'xy', .350, 1.741, bev=.004)
    b.box('frame', (x0, k - .02, .350), (r(k) - .002, k, 1.741), .003, .9)
    b.box('blackm', (-5.192, k - .028, .350), (r(k) - .03, k - .02, 1.741), 0)
    b.box('frame', (-5.192, f + .012, 1.520), (-4.629, f + .034, 1.548), .003, 1.1)          # (the rail across the glass)
    b.panel('screen_vending_red', 'glass', ((-5.192, f + .002, .350), (-4.629, f + .002, .350), (-4.629, f + .002, 1.741), (-5.192, f + .002, 1.741)))
    for lo_, hi_ in (((-5.1905, .356), (-5.1885, 1.738)), ((-4.6325, .356), (-4.6305, 1.738)), ((-5.19, 1.7365), (-4.631, 1.7385))):      # (the pane's cut edges, catching the light)
        b.box('edge', (lo_[0], f + .0002, lo_[1]), (hi_[0], f + .0016, hi_[1]), 0, .7)
    for x in (-5.196, -4.634):
        b.box('rubber', (x, f + .008, .350), (x + .008, f + .02, 1.741), .002, grain=2)
    for x, z in ((-5.21, .32), (-4.592, .32), (-5.21, 1.785), (-4.592, 1.785)):
        b.lathe('steel', [(.008, 0), (.008, .003), (.005, .005)], (x, f, z), (0, -1, 0), 10)
    b.box('steel', (-4.612, f - .010, .98), (-4.596, f + .002, 1.12), .004); b.cyl('blackm', (-4.604, f - .013, 1.02), (-4.604, f - .008, 1.02), .005, n=12)
    for i in range(9):
        b.box('ink', (-5.15 + i * .06, f + .0125, .20), (-5.115 + i * .06, f + .017, .235), .001)
    b.box('blackm', (-5.18, f + .04, 1.722), (-4.66, f + .055, 1.742), .003)
    b.cyl('warmt', (-5.16, f + .07, 1.733), (-4.70, f + .07, 1.733), .006, n=8)
    b.box('void', (-5.194, f + .024, .352), (-5.1905, k - .022, 1.739), 0)
    b.prism('void', [(-4.661, f + .063), (-4.657, f + .063), (r(k - .03) - .033, k - .03), (r(k - .03) - .037, k - .03)], 'xy', .40, 1.739); b.box('void', (-5.19, f + .05, 1.736), (-4.66, k - .03, 1.740), 0)
    b.box('case', (-5.190, k - .034, .352), (-4.70, k - .029, 1.739), 0)
    b.chips('bare', x0 + .004, x1 - .004, .288, .346, f - .0006, 16, .008); b.chips('rustm', x0 + .004, x1 - .004, .288, .346, f - .0005, 12, .009, foot=.6)
    b.chips('bare', x0 + .004, x1 - .004, 1.746, z1 - .012, f - .0006, 14, .008); b.chips('bare', x0 + .004, -5.196, .36, 1.73, f - .0006, 14, .006); b.chips('bare', -4.626, x1 - .004, .36, 1.73, f - .0006, 18, .006)
    # the neon badge
    c = (-4.884, f + .034, 1.594)
    b.lathe('red', [(.140, -.012), (.140, 0), (.134, .006), (.108, .006), (.104, 0)], c, (0, -1, 0), 40, False)
    for q in (.140, .112):
        b.lathe('neon', [(q + .006, 0), (q + .0042, .0042), (q, .006), (q - .0042, .0042), (q - .006, 0)], (c[0], c[1] - .008, c[2]), (0, -1, 0), 40, False, smooth=True)
    b.group = '=light_vending_logo'
    b.grid('disc', np.array([[(c[0] + q * .106 * math.cos(t), c[1] - .004 * (1 - q), c[2] + q * .106 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 41)] for q in np.linspace(.002, 1, 6)]),
           uv=np.array([[(.5 + .5 * q * math.cos(t), .5 + .5 * q * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 41)] for q in np.linspace(.002, 1, 6)]), spread=0, flip=True)
    b.group = 'cooler'
    sh = [(1.32 * u, 1.32 * v) for u, v in ((-.050, .046), (-.026, .054), (0, .048), (.026, .054), (.050, .046), (.050, -.006), (.040, -.032), (0, -.062), (-.040, -.032), (-.050, -.006))]
    b.prism('dred', [(c[0] + u, c[2] + v) for u, v in sh], 'xz', c[1] - .012, c[1] - .003, bev=.003)
    b.text('disc', '泡', (c[0], c[1] - .0125, c[2] - .002), (1, 0, 0), (0, 0, 1), .088, .002, bold=.045)
    b.cyl('blackm', (c[0], c[1] + .03, c[2]), (c[0], f + .099, c[2]), .05, n=16)
    # the cooler: a rounded steel chest, cream above, red below, its left cheek turned to us
    p = lambda e: [(-4.6305, f + .030 - e), (-5.012, f + .030 - e), (-5.030, f + .032 - e), (-5.044, f + .037 - e), (-5.052, f + .042 - e), (-5.1915, f + .050), (-5.1905, k - .04), (-4.72, k - .04)]
    b.prism('red', p(0), 'xy', .376, 1.150, bev=.010, spread=0)
    b.prism('cream', p(0), 'xy', 1.157, 1.364, bev=.004, spread=0, wear=1.02)
    pts = [p(0)[-1]] + p(0)[:-1]                                                         # (its swelling top: the outline drawn in as it rises)
    ring = []
    for q0, q1 in zip(pts[1:-2], pts[2:-1]):
        m_ = max(2, int(math.hypot(q1[0] - q0[0], q1[1] - q0[1]) / .03))
        ring += [(q0[0] + (q1[0] - q0[0]) * i / m_, q0[1] + (q1[1] - q0[1]) * i / m_) for i in range(m_)]
    ring = [pts[-1]] if False else ring + [pts[-2]]
    cx, cy = -4.91, k - .06
    G = []
    for j in range(9):
        t_ = j / 8 * math.pi / 2
        ins = .060 * (1 - math.cos(t_))
        G.append([(cx + (x - cx) * (1 - ins / .28), cy + (yy - cy) * (1 - ins / .24), 1.3635 + .073 * math.sin(t_) - max(0, -5.06 - x) * .22) for x, yy in ring])
    G_ = np.array(G)[:, ::-1]
    b.grid('cream', G_, spread=0, col=1 - .36 * C.ramp(-G_[:, :, 0], 5.052, 5.075))
    b.prism('cream', [(max(x, -5.045), y_) for x, y_, _ in G[-1]] + [(cx, k - .045)], 'xy', 1.430, 1.4366, bev=.001, spread=0)
    for z0_, z1_ in ((1.146, 1.159), (.356, .378), (.392, .398)):
        b.prism('steel', p(.004), 'xy', z0_, z1_, bev=.002)
    for m_, z0_, z1_ in (('red', .378, 1.146), ('cream', 1.158, 1.3655)):
        b.lathe(m_, [(.030, 0), (.030, z1_ - z0_)], (-5.036, f + .0585, z0_), (0, 0, 1), 32, False, 1.05, 0)
    b.cyl('steel', (-5.0695, f + .0365, .40), (-5.0695, f + .0365, 1.146), .0030, n=8)
    ea, eb = Vector((-5.056, f + .0420, 0)), Vector((-5.1912, f + .0498, 0))                # (the flank, its own darker paint)
    fd = (ea - eb).normalized()
    fn = Vector((fd.y, -fd.x, 0))
    b.frame(eb + fn * .0015, fd, (0, 0, 1))
    Lf = (ea - eb).length
    n = 14
    b.grid('flank', np.array([[(x, z, 0) for x in np.linspace(.004, Lf - .016, 5)] for z in np.linspace(.40, 1.142, n)]), spread=0, col=np.array([[.9, 1, 1.05, 1, .8]] * n))
    b.grid('cream', np.array([[(x, 1.160 + (1.338 + .030 * x / Lf - 1.160) * v, 0) for x in np.linspace(.001, Lf - .012, 5)] for v in np.linspace(0, 1, 5)]), spread=0, tint=.62, col=np.array([[.86, .95, 1, 1.02, .95]] * 5))
    # the name, written by hand up the flank
    b.M = b.M @ Matrix(((1, 0, 0, 0), (0, 0, 1, 0), (0, -1, 0, 0), (0, 0, 0, 1)))            # (the flank as an x-z plane facing us)
    k_ = .0505
    M = lambda X, Y: (Lf * .645 - (Y + .10) * k_, .452 + (X + .22 * Y) * k_ * 1.50)
    for st in ([(-.1, .25), (.05, 0), (.2, .1), (.45, 1.1), (.62, 1.95), (.70, 1.5), (.85, .5), (1.0, .0), (1.2, .7), (1.4, 1.75), (1.62, 2.05)],
               [(1.42, .30), (1.72, 1.0), (1.76, .5), (1.84, .05), (2.03, .06), (2.38, 1.0), (2.38, .2), (2.28, -.75), (2.02, -.95), (1.95, -.65), (2.3, -.05), (2.72, .6), (2.90, 1.0), (2.94, .5), (3.02, .05), (3.2, .06), (3.45, .42)],
               [(3.75, .35), (3.95, .0), (4.3, .05), (4.5, .45), (4.3, .9), (4.05, 1.3), (4.15, 1.8), (4.5, 2.0), (4.75, 1.75), (4.65, 1.5)],
               [(5.35, .85), (5.1, 1.0), (4.9, .6), (4.95, .1), (5.25, .0), (5.45, .4), (5.38, .88), (5.6, .74), (5.85, .80)],
               [(6.35, .85), (6.05, 1.0), (5.85, .6), (5.9, .1), (6.15, .02), (6.4, .5), (6.62, 2.05), (6.5, 1.2), (6.42, .3), (6.5, .02), (6.7, .1), (6.95, .5)],
               [(7.4, .85), (7.1, 1.0), (6.92, .6), (6.97, .1), (7.2, .02), (7.42, .5), (7.5, .95), (7.42, .3), (7.52, .02), (7.75, .15), (8.05, .7)],
               [(3.3, -.52), (5.2, -.34), (7.0, -.46), (8.1, -.16)]):
        Q = [(q[0], q[1]) for q in C.kit.smooth_path([(*M(*q), 0) for q in st], 9)]
        b.nib('cream', Q, .0150, 20, .20, .0020)
    for x_, y_ in ((1.80, 1.50), (2.46, 1.50), (2.98, 1.50)):
        u_, v_ = M(x_, y_)
        b.lathe('cream', [(.0052, 0), (.0052, .0020), (0, .0022)], (u_, 0, v_), (0, -1, 0), 14)
    b.pop()
    y = f + .030
    b.box('flank', (-5.1935, f + .006, .40), (-5.1905, f + .055, 1.142), 0); b.box('creamd', (-5.1935, f + .006, 1.160), (-5.1905, f + .055, 1.37), 0)
    # the tall window of bottles' necks, chromed bars, its red frame
    a0, a1, t0, t1 = -4.985, -4.838, .625, 1.350
    b.box('red', (a0, y - .016, t0), (a1, y + .01, t1), .008, .9)
    for lo_, hi_ in (((a0 + .014, t0 + .014), (a0 + .020, t1 - .014)), ((a1 - .020, t0 + .014), (a1 - .014, t1 - .014)), ((a0 + .014, t1 - .020), (a1 - .014, t1 - .014)), ((a0 + .014, t0 + .014), (a1 - .014, t0 + .020))):
        b.box('steel', (lo_[0], y - .023, lo_[1]), (hi_[0], y - .014, hi_[1]), .002)
    b.box('redd', (a0 + .018, y - .019, t0 + .018), (a1 - .018, y - .014, t1 - .018), .002)
    b.box('slot', (a0 + .024, y - .021, t0 + .026), (a1 - .024, y - .017, t1 - .030), 0)
    n = 15                                                                               # (one to a shelf, on thin enamelled shelves)
    dz = (t1 - t0 - .060) / n
    for i in range(n):
        z = t0 + .028 + (i + .5) * dz
        b.obox('cream', ((a0 + a1) / 2, y - .0260, z - dz / 2 + .002), (a1 - a0 - .050, .016, .0045), None, .001, .80)
        xl, tn_ = a0 + .027, ('#dfe2c4', '#e6dfc2', '#d3dcc0')[i % 3]                     # (each bottle on its side, its neck to the right, as they roll out)
        b.lathe(tn_, [(.010, 0), (.0165, .002), (.0175, .006), (.0175, .054), (.0125, .066), (.0078, .076), (.0074, .086)], (xl, y - .024, z + .001), (1, 0, 0), 20, caps=False, smooth=True, spread=.03)
        b.lathe('cream' if i % 5 != 2 else 'cr', [(.0088, .083), (.0092, .084), (.0092, .091), (.0070, .093), (0, .093)], (xl, y - .024, z + .001), (1, 0, 0), 16, caps=False, spread=0)
        b.lathe(('cr', 'cream', 'cr')[i % 3], [(.0178, .022), (.0178, .040)], (xl, y - .024, z + .001), (1, 0, 0), 20, caps=False, spread=0, tint=.9) if i % 3 != 1 else None
    for x_ in (a0 + .024, a1 - .026):
        b.box('steel', (x_ - .002, y - .029, t0 + .024), (x_ + .003, y - .016, t1 - .024), .001, grain=2)
    b.tube('steel', [(-4.815, y, 1.085), (-4.815, y - .030, 1.075), (-4.815, y - .030, .955), (-4.815, y, .945)], .007, 10, bend=.02)
    # the pay door on the right: a swelling with lever, slot, price
    def rr(x0_, z0_, x1_, z1_, r_, o_=0):
        out = []
        for cx_, cz_, a_ in ((x1_ - r_, z1_ - r_, 0), (x0_ + r_, z1_ - r_, 90), (x0_ + r_, z0_ + r_, 180), (x1_ - r_, z0_ + r_, 270)):
            out += [(cx_ + (r_ + o_) * math.cos(math.radians(a_ + i * 15)), cz_ + (r_ + o_) * math.sin(math.radians(a_ + i * 15))) for i in range(7)]
        return [(min(-4.6302, x), z) for x, z in out]
    b.prism('void', rr(-4.772, .618, -4.590, 1.162, .045, .0035), 'xz', y - .0012, y, spread=0)
    G = []
    for j in range(8):                                                                   # (its rim rolls over from the body to the face)
        t_ = j / 7 * math.pi / 2
        G.append([(x, y - .0245 * math.sin(t_), z) for x, z in rr(-4.772, .618, -4.590, 1.162, .045, -.020 * (1 - math.cos(t_)))])
    G = np.array(G); G = np.concatenate([G, G[:, :1]], 1)
    b.grid('red', G[:, ::-1], tint=1.06, spread=0, col=np.repeat(np.linspace(.50, 1.18, 8)[:, None], G.shape[1], 1))
    b.prism('red', rr(-4.772, .618, -4.590, 1.162, .045, -.0199), 'xz', y - .0246, y - .02, tint=1.06, spread=0)
    b.box('cream', (-4.752, y - 0.0315, 1.062), (-4.655, y - 0.0245, 1.118), .003, .85); b.text('ink', '10円', (-4.695, y - 0.0325, 1.095), (1, 0, 0), (0, 0, 1), .034, .001, bold=.02)
    b.lathe('steel', [(.020, 0), (.020, .010), (.014, .014)], (-4.690, y - 0.0275, .955), (0, -1, 0), 18)
    b.beam('steel', (-4.690, y - 0.0445, .955), (-4.655, y - 0.0525, 1.000), .012, .010, .003); b.ball('blackm', (-4.652, y - 0.0535, 1.004), .011, 12)
    b.box('blackm', (-4.706, y - 0.0345, .820), (-4.674, y - 0.0245, .885), .003); b.box('ink', (-4.692, y - 0.0360, .835), (-4.688, y - 0.0335, .870), 0)
    b.box('steel', (-4.735, y - 0.0335, .690), (-4.655, y - 0.0245, .760), .004); b.box('ink', (-4.726, y - 0.0345, .698), (-4.664, y - 0.0265, .750), .002)
    b.chips('bare', -5.03, -4.80, .40, 1.14, y - .0012, 7, .005); b.chips('dirt', -5.03, -4.66, .380, .398, y - .0012, 8, .007, False)
    # badges and letters
    b.text('dred', 'きりっと', (-4.748, y - .002, 1.366), (1, 0, 0), (0, 0, 1), .030, .002, bold=.02)
    b.text('dred', 'NIJI', (-4.748, y - .002, 1.305), (1, 0, 0), (0, 0, 1), .062, .004, font='Inter.woff2', bold=.018, sx=1.05, shear=.24)
    b.text('dred', 'Soda', (-4.748, y - .002, 1.230), (1, 0, 0), (0, 0, 1), .058, .004, font='Inter.woff2', bold=.018, sx=1.05, shear=.24)
    b.lathe('cream', [(.050, 0), (.050, .004), (.044, .006)], (-4.910, y, .545), (0, -1, 0), 28); b.lathe('dred', [(.041, .006), (.041, .007)], (-4.910, y, .545), (0, -1, 0), 28)
    b.text('cream', '10', (-4.910, y - .007, .545), (1, 0, 0), (0, 0, 1), .056, .002, font='Inter.woff2', bold=.04)
    b.text('cream', 'ICE COLD DRINKS', (-4.835, y - .001, .428), (1, 0, 0), (0, 0, 1), .034, .002, font='Inter.woff2', bold=.02, shear=.2)
    # its bare side toward the street, its back
    e = Vector((r(k) - r(f), k - f, 0)).normalized()
    b.push((x1, f, 0), rz=math.atan2(e.y, e.x))
    Ls = math.hypot(r(k) - r(f), k - f)
    b.box('frame', (.030, -.006, .40), (Ls - .025, .002, 1.70), .004, 1.05, spread=0)
    b.box('frame', (.044, -.009, .76), (Ls - .040, -.004, 1.67), .003, .92, spread=0)
    b.skin('frame', .046, Ls - .042, .765, 1.665, -.0094, .04)
    for z in (.42, .60, .74, 1.0, 1.35, 1.68):
        for u in (.036, Ls - .031):
            b.lathe('steel', [(.006, 0), (.006, .002), (.003, .004)], (u, -.006, z), (0, -1, 0), 8)
    # (the old enamel plate on its flank: red, a cream moon, a bottle, the name from top to bottom)
    u0_, u1_, m_ = .058, Ls - .054, (Ls + .004) / 2
    b.box('cream', (u0_, -.0125, .80), (u1_, -.009, 1.63), .002, .9); b.box('red', (u0_ + .010, -.0135, .812), (u1_ - .010, -.012, 1.618), 0, .85)
    b.lathe('cream', [((u1_ - u0_) * .40, 0), ((u1_ - u0_) * .40, .0008), (0, .0008)], (m_, -.0135, 1.475), (0, -1, 0), 40, False, .95)
    b.text('dred', '泡', (m_, -.0144, 1.475), (1, 0, 0), (0, 0, 1), (u1_ - u0_) * .50, .0008, bold=.03)
    for q_, t_ in enumerate('ニジソーダ'.replace('ー', '｜')):
        b.text('cream', t_, (m_ + .045, -.0136, 1.285 - q_ * .098), (1, 0, 0), (0, 0, 1), .088, .0008, bold=.03)
    for pr_, mm_ in (([(-.030, .84), (.030, .84), (.030, 1.03), (.012, 1.12), (.012, 1.20), (-.012, 1.20), (-.012, 1.12), (-.030, 1.03)], 'green'), ([(-.030, .90), (.030, .90), (.030, .99), (-.030, .99)], 'cream'), ([(-.014, 1.20), (.014, 1.20), (.014, 1.222), (-.014, 1.222)], 'cream')):
        b.prism(mm_, [(m_ - .065 + p_[0], p_[1]) for p_ in pr_], 'xz', -.0146 if mm_ == 'cream' else -.0140, -.013, spread=0)
    b.chips('rustm', u0_, u1_, .80, 1.63, -.0148, 46, .012, True, 1.8, .25); b.chips('bare', u0_, u1_, .80, 1.63, -.0150, 18, .007)
    for u_ in (u0_ + .012, u1_ - .012):
        for z_ in (.815, 1.615):
            b.lathe('rustm', [(.006, 0), (.005, .002), (0, .003)], (u_, -.0135, z_), (0, -1, 0), 10)
    b.chips('rustm', .034, Ls - .03, .41, 1.69, -.0098, 18, .008, True, 1.6, .5); b.chips('bare', .034, Ls - .03, .41, 1.69, -.0100, 14, .006)
    b.pop()
    for i in range(10):
        z = .42 + i * .03
        yy = f + .17
        b.obox('frame', (r(yy) + .002, yy, z), (.012, .16, .006), Matrix.Rotation(-math.atan(.42) * -1, 3, 'Z') @ Matrix.Rotation(.6, 3, 'Y'), .001, 1.2)
    b.push((-4.96, k, 0), rz=math.pi)
    for i in range(12):
        b.obox('blackm', (0, -.004, .42 + i * .03), (.42, .010, .006), Matrix.Rotation(-.5, 3, 'X'), .001, 1.3); b.box('ink', (-.21, -.001, .41 + i * .03), (.21, .001, .425 + i * .03), 0)
    b.box('cy', (-.12, -.003, 1.55), (.12, 0, 1.63), .001); b.text('ink', '高電圧注意', (0, -.0035, 1.59), (1, 0, 0), (0, 0, 1), .038, .0006, bold=.01)
    b.box('frame', (-.24, -.006, .90), (.24, 0, 1.45), .003, 1.1)
    for u in (-.225, .225):
        for z in (.915, 1.435):
            b.lathe('steel', [(.007, 0), (.007, .003)], (u, -.006, z), (0, -1, 0), 8)
    b.tube('rubber', [(-.20, .0, .24), (-.20, -.05, .20), (-.28, -.06, .24), (-.28, -.12, .46), (-.24, -.50, .535)], .007, 6, bend=.03)
    b.pop()


# ---------------------------------------------------------------- the lean-to and what stands about
def leanto(b):
    b.group = 'roof'
    b.push((XW, 0, 0), rz=math.pi / 2)                              # x along the street, y = 0 the wall, out to the street negative
    yf = -(XL - XW)
    a = math.atan2(.26, -yf)
    L = -yf / math.cos(a)
    b.frame((Y0, yf - .04, 2.105), (1, 0, 0), (0, math.cos(a), math.sin(a)))
    vboards(b, 'timber', 0, 0.001, 0, 0.001, 1)
    n = 9
    for i in range(n):
        b.box('timber', (0, i * (L + .02) / n, -.045), (Y1 - Y0, (i + 1) * (L + .02) / n - .003, -.027), .002, .9)
    tiled_slope(b, 'tile', Y1 - Y0, L + .01, .178, .150, .048, .005, 'cap')
    nv = 7
    for u in (-.012, Y1 - Y0 - .070):                                                    # (the verge: each tile turned down over the rake, a roll on top, its lip on the next)
        for i in range(nv):
            y_, l_, t_ = i * L / nv, L / nv + .030, b.r.uniform(.86, 1.14)
            R_ = Matrix.Rotation(-.10, 3, 'X')
            b.obox('tile', (u + .041, y_ + l_ / 2 - .014, .050), (.082, l_, .014), R_, .004, t_)
            b.obox('tile', (u + (.006 if u < 0 else .076) + (.0016 * (i % 2) * (-1 if u < 0 else 1)), y_ + l_ / 2 - .014, .010), (.014, l_, .082), R_, .004, t_ * .92)
            b.lathe('tile', [(.040, 0), (.044, .004), (.044, .020), (.037, .024), (.036, l_)], (u + .041, y_ - .016, .064), (0, 1, -.10), 18, False, t_ * 1.06)
            b.lathe('tile', [(0, .004), (.030, .004), (.040, 0)], (u + .041, y_ - .016, .064), (0, 1, -.10), 18, False, t_ * 1.15)
    b.pop()
    # the front beam, the rake boards, rafters
    b.box('timber', (Y0, yf - .02, 1.942), (Y1 - .01, yf + .035, 2.062), .007, 1.05, 1.9, 0)
    b.box('timber', (Y0 - .002, yf - .026, 1.935), (Y0 + .05, yf + .045, 2.068), .006, 1.15)
    for u in (Y0, Y1 - .035):
        b.prism('timber', [(yf - .01, 2.060), (yf - .01, 1.955), (0, 2.215), (0, 2.330)], 'yz', u, u + .035, bev=.005, grain=0)
    for u in np.linspace(Y0 + .25, Y1 - .25, 7):
        b.beam('dark', (u, 0, 2.26), (u, yf + .02, 2.025), .035, .05)
    for i in range(11):
        u_, L_ = Y0 - .02 + i * (Y1 - Y0 + .04) / 11, (Y1 - Y0 + .04) / 11
        b.box('tile', (u_ + .002, -.13, 2.335), (u_ + L_ - .002, .06, 2.375), .010, b.r.uniform(.85, 1.12)); b.box('tile', (u_ - .05 * (i > 0) + .002, -.105, 2.375), (u_ + L_ - .052, .07, 2.412), .010, b.r.uniform(.85, 1.12))
        b.lathe('tile', [(.060, 0), (.060, .035), (.051, .037), (.051, L_)], (u_, -.01, 2.435), (1, 0, 0), 16, False, b.r.uniform(.92, 1.15))
    for u_, s_ in ((Y0 - .03, -1), (Y1 + .03, 1)):
        b.lathe('cap', [(.064, 0), (.064, .012), (.052, .014), (.046, .006), (0, .006)], (u_, -.01, 2.435), (s_, 0, 0), 22, False)
    # the wall's band of boards behind, on its own posts and rails; its other face
    boards(b, 'clad', Y0 + .05, Y1 - .04, 1.60, 2.42, .098, th=.016, lap=.010, joint=1.3, spread=.22, nails=True)
    b.box('dark', (Y0, -.03, 2.395), (Y1, .07, 2.42), .006)
    for u in (Y0, 12.10, Y1 - .07):
        b.box('dark', (u, -.012 if u != 12.10 else .012, TR), (u + .07, .058, 2.42), .007, grain=2)
        b.box('conc', (u - .04, -.05, TR - .02), (u + .11, .10, TR + .09), .012)
    for z in (1.60, 1.98, 2.35):
        b.box('timber', (Y0 + .07, .014, z), (Y1 - .07, .050, z + .06), .004)
    b.box('timber', (Y0 + .07, .020, .42), (Y1 - .07, .052, .50), .004)
    boards(b, 'clad', 12.80, Y1 - .07, TR + .06, 1.60, .098, th=.016, lap=.010, joint=2, y=.004, spread=.22)
    b.box('timber', (12.80, -.18, .98), (Y1 - .06, -.02, 1.005), .004); b.beam('dark', (12.92, -.02, .84), (12.92, -.16, .98), .025, .03); b.beam('dark', (13.38, -.02, .84), (13.38, -.16, .98), .025, .03)
    for i, (m_, u_, v_, k_, lv) in enumerate((('cg', 12.885, -.11, 1.0, .0), ('cn', 12.985, -.085, 1.12, .35), ('cb', 13.10, -.115, .82, .0), ('cg', 13.175, -.07, 1.0, .6), ('cn', 13.32, -.10, .95, .15))):      # (empties left on the ledge: glass, a little still in some)
        o_ = (u_, v_, 1.005)
        pr = lambda e: [(r_ * k_ - e, z_ * k_) for r_, z_ in ((.030, 0), (.034, .01), (.034, .12), (.026, .145), (.013, .17), (.012, .21))]
        b.lathe('pet', pr(0), o_, n=26, caps=False, smooth=True); b.lathe(m_, [(r_ * .96, z_ + .002) for r_, z_ in pr(.001)], o_, n=24, caps=False, smooth=True, tint=.62, spread=0)
        b.lathe('pet', [(.012 * k_, .208 * k_), (.0155 * k_, .212 * k_), (.0155 * k_, .222 * k_), (.011 * k_, .222 * k_)], o_, n=18, caps=False)
        b.lathe(('cw', 'ct', 'cw', 'cr', 'cw')[i], [(.0348 * k_, .045 * k_), (.0348 * k_, .100 * k_)], o_, n=26, caps=False); b.lathe(('cr', 'cb', 'cg', 'ck', 'cr')[i], [(.0351 * k_, .064 * k_), (.0351 * k_, .078 * k_)], o_, n=26, caps=False)
        if i in (1, 4):
            b.lathe('cy', [(.0165 * k_, .210 * k_), (.0165 * k_, .228 * k_), (0, .230 * k_)], o_, n=16)
    b.box('paper', (12.96, -.022, 1.20), (13.30, -.018, 1.52), 0, .9); b.box('cb', (12.965, -.0225, 1.205), (13.295, -.0215, 1.40), 0, .8)
    for i, (x_, z_, r_, m_) in enumerate(((13.05, 1.35, .036, 'cy'), (13.21, 1.33, .044, 'cp'), (13.14, 1.27, .026, 'cw'))):          # (fireworks over the river)
        for j in range(12):
            a_ = j * math.pi / 6
            b.beam(m_, (x_ + r_ * .3 * math.cos(a_), -.0232, z_ + r_ * .3 * math.sin(a_)), (x_ + r_ * math.cos(a_), -.0232, z_ + r_ * math.sin(a_)), .003, .001, 0, up=(0, 1, 0))
    b.prism('ink', [(12.965, 1.205), (13.295, 1.205), (13.295, 1.228), (13.2, 1.236), (13.12, 1.226), (13.03, 1.24), (12.965, 1.23)], 'xz', -.0236, -.0226)
    b.text('cr', '夏祭り', (13.13, -.0225, 1.476), (1, 0, 0), (0, 0, 1), .072, .001, bold=.03); b.text('ink', '八月十五日', (13.13, -.0225, 1.418), (1, 0, 0), (0, 0, 1), .019, .001)
    # knee braces with their struts, bolts
    for u in (10.93, 11.98, 13.02):
        b.box('dark', (u - .03, -.075, 1.78), (u + .03, -.02, 2.24), .005, grain=2)
        b.beam('dark', (u, -.06, 1.855), (u, yf + .06, 2.035), .050, .055, .006)
        for q, z in ((-.10, 1.872), (yf + .10, 2.024)):
            b.cyl('steel', (u - .030, q, z), (u + .030, q, z), .009, n=8)
    # the navy post, its flat side board
    b.box('navy', (12.68, -.755, TR), (12.76, -.675, 1.945), .008, grain=2)
    b.box('conc', (12.65, -.785, TR - .01), (12.79, -.645, TR + .06), .012)
    vboards(b, 'navy', 12.70, 12.74, .22, 1.90, .04, -.60, .02)
    for z in (.55, 1.2, 1.75):
        b.box('navy', (12.705, -.68, z), (12.735, -.02, z + .05), .004)
    for i in range(7):
        b.box('navy', (12.735, -.67 + i * .092, .22), (12.752, -.67 + i * .092 + .086, 1.90), .004, .9, grain=2)
    # a tube under the roof, wires, the switch box, plugs
    b.box('white', (11.35, -.62, 2.030), (12.05, -.57, 2.062), .005); b.cyl('tube', (11.40, -.595, 2.018), (12.00, -.595, 2.018), .010, n=10); b.box('white', (11.352, -.612, 1.998), (11.40, -.578, 2.034), .004, .7); b.box('white', (12.00, -.612, 1.998), (12.048, -.578, 2.034), .004, .7)
    b.tube('rubber', [(11.35, -.595, 2.05), (11.2, -.595, 2.09), (11.2, -.05, 2.23), (11.2, .03, 2.23), (11.2, .03, 1.40)], .006, 6, bend=.05)
    b.pop()
    b.group = 'roof'
    b.push((XW, 0, 0), rz=-math.pi / 2)
    for z0_, z1_ in ((1.665, 1.975), (2.045, 2.345)):
        boards(b, 'clad', -Y1 + .08, -Y0 - .075, z0_, z1_, .10, th=.014, lap=.009, joint=1.2, y=-.012, nails=True, spread=.22)
    boards(b, 'clad', -Y1 + .08, -12.66, TR + .10, 1.595, .10, th=.014, lap=.012, joint=2, y=-.012, nails=True, spread=.22)
    b.pop()
    # the back's own things: the meter box, the wires to each machine, a vent, a hose
    b.group = 'behind'
    b.push((XW - .05, 0, 0), rz=-math.pi / 2)
    b.box('frame', (-12.42, -.11, 1.12), (-12.06, -.005, 1.56), .008); b.box('frame', (-12.39, -.118, 1.15), (-12.09, -.11, 1.53), .004, 1.12)
    b.box('steel', (-12.13, -.128, 1.30), (-12.11, -.117, 1.38), .002); b.box('cy', (-12.30, -.1195, 1.40), (-12.18, -.118, 1.49), .001); b.text('ink', '電', (-12.24, -.12, 1.445), (1, 0, 0), (0, 0, 1), .07, .0006, bold=.02)
    b.tube('steel', [(-12.24, -.05, 1.56), (-12.24, -.05, 2.22), (-12.24, .06, 2.22)], .013, 10, bend=.05)
    for i, u in enumerate((-11.45, -12.0, -12.55)):
        b.box('white', (u + .20, -.075, .50), (u + .36, -.03, .60), .006); b.box('ink', (u + .225, -.078, .535), (u + .245, -.074, .565), 0); b.box('blackm', (u + .262, -.100, .525), (u + .298, -.074, .575), .006)
        b.tube('rubber', [(-12.36 + i * .05, -.05, 1.12), (-12.36 + i * .05, -.055, .66 - .02 * i), (u + .26, -.055, .66 - .02 * i), (u + .26, -.05, .59)], .006, 6, bend=.03)
        b.box('white', (-12.375 + i * .05, -.07, 1.00), (-12.345 + i * .05, -.03, 1.06), .004)
    b.tube('steel', [(-13.40, -.12, TR + .05), (-13.40, -.06, TR + .10), (-13.40, -.045, TR + .22), (-13.40, -.045, 2.24), (-13.40, -.06, 2.33), (-13.40, .02, 2.40)], .018, 10, bend=.05); b.box('steel', (-13.44, -.05, 1.0), (-13.36, -.005, 1.03), .002)
    b.box('paper', (-11.20, -.022, 1.76), (-10.98, -.018, 2.04), 0); b.chips('rustm', -12.42, -12.06, 1.12, 1.56, -.1186, 24, .010, foot=.4); b.text('ink', '貼紙\n禁止', (-11.09, -.023, 1.90), (1, 0, 0), (0, 0, 1), .08, .001, bold=.01)
    b.lathe('white', [(.05, 0), (.05, .012), (.02, .02)], (-11.75, -.02, 2.30), (0, -1, 0), 16)
    b.tube('blackm', [(-11.75, -.03, 2.30), (-11.75, -.22, 2.36), (-11.75, -.34, 2.32), (-11.75, -.34, 2.24)], .010, 8, bend=.07)
    b.lathe('green', [(.03, .02), (.04, 0), (.15, -.06), (.153, -.068), (.145, -.06), (.03, -.004)], (-11.75, -.34, 2.24), (0, 0, 1), 26, False); b.ball('warmt', (-11.75, -.34, 2.19), .032, 12)
    b.pop()
    # the slab, the bin for the empties, crates, a bucket, a mop
    b.group = 'about'
    b.box('conc', (-5.31, 10.94, TR - .02), (XM + .05, 12.62, TR + .012), .006)
    bin_(b, (-5.27, 12.84, TR))
    b.cyl('timber', (-4.70, 13.33, TR + .11), (-5.0, 13.46, TR + 1.25), .012, n=9)
    for i in range(3):
        crate(b, (-5.30, 13.52, TR + i * .27), ('redd', 'plastic', 'cy')[i], i == 2)
    b.lathe('steel', [(.10, 0), (.135, .24), (.143, .245), (.143, .256), (.132, .258), (.128, .24), (.108, .10), (0, .10)], (-4.72, 13.30, TR), (0, 0, 1), 26, False, .8)
    for z_ in (.07, .17):
        b.lathe('steel', [(.1005 + z_ * .146, 0), (.104 + z_ * .146, .003), (.104 + z_ * .146, .009), (.1020 + z_ * .146, .012)], (-4.72, 13.30, TR + z_), (0, 0, 1), 26, False, 1.1)
    b.chips('rustm', 0, 0.001, 0, 0.001, -9, 0)
    b.tube('steel', [(-4.86, 13.30, TR + .25), (-4.72, 13.22, TR + .37), (-4.58, 13.30, TR + .25)], .004, 6, bend=.08)


def bin_(b, o):
    """the box for cans and bottles, two round mouths, its bag showing, a can on top"""
    b.push(o, rz=math.pi / 2)
    w, d, h = .52, .36, .86
    b.box('plastic', (0, -d, .04), (w, 0, h - .24), .012)
    zt, zb = h + .012, h - .235
    C.plate_with_holes(b, 'white', -.004, w + .004, zb, zt, -d - .007, ((.14, h - .10, .066), (.38, h - .10, .066)), tint=.95)
    for lo_, hi_ in (((-.008, -d - .006, zb), (.004, .008, zt)), ((w - .004, -d - .006, zb), (w + .008, .008, zt)), ((-.008, -.004, zb), (w + .008, .008, zt)), ((-.008, -d - .008, zt - .004), (w + .008, .008, zt + .010)), ((-.008, -d - .010, zb - .010), (w + .008, .008, zb + .004))):
        b.box('white', lo_, hi_, .005, .95, spread=0)
    for x_ in (.14, .38):                                                     # (the bags, their cans)
        b.lathe('glass', [(.10, 0), (.105, .05), (.09, .08)], (x_, -d / 2, zb), (0, 0, 1), 16, False)
        for q_ in range(7):
            b.push((x_ + b.r.uniform(-.05, .05), -d / 2 + b.r.uniform(-.09, .05), zb + .03 + .012 * q_), rx=b.r.uniform(0, 3), ry=b.r.uniform(0, 3))
            can(b, (0, 0, -.05), b.r.choice(('cr', 'cb', 'cg', 'co', 'cw')), b.r.choice(('cw', 'cy')), h=.105, r=.029); b.pop()
    b.box('white', (.02, -d - .003, .20), (w - .02, -d + .01, h - .28), .004, .9)
    b.skin('white', .024, w - .024, .204, h - .284, -d - .0036, .03); b.skin('plastic', .01, w - .01, .06, .19, -d - .0006, .03)
    b.box('cy', (.05, -d - .006, .215), (w - .05, -d - .003, .265), .001); b.text('ink', 'きれいな街に', (w / 2, -d - .0065, .240), (1, 0, 0), (0, 0, 1), .034, .0006, bold=.01)
    for x_, m_, t_ in ((.09, 'cr', -.2), (.42, 'ct', .15)):
        b.obox(m_, (x_, -d - .005, h - .27), (.07, .002, .035), Matrix.Rotation(t_, 3, 'Y'), 0)
    for i, (m, t) in enumerate((('cb', 'カン'), ('cg', 'ビン'))):
        x = .14 + i * .24
        b.lathe(m, [(.085, 0), (.085, .012), (.066, .014), (.062, .004)], (x, -d - .008, h - .10), (0, -1, 0), 26, False)
        b.text(m, t, (x, -d - .0045, h - .36), (1, 0, 0), (0, 0, 1), .080, .001, bold=.03)
        b.text(m, '♻', (x, -d - .0045, .365), (1, 0, 0), (0, 0, 1), .105, .001, font='NotoSansSymbols-VariableFont_wght.woff2')
    for x in (.05, w - .05):
        for y in (-d + .05, -.05):
            b.cyl('rubber', (x, y, 0), (x, y, .05), .024, n=12)
    b.chips('dirt', .024, w - .024, .204, .26, -d - .0040, 10, .006, True, 1.0, .8); b.chips('dirt', .02, w - .02, .05, .12, -d - .0010, 16, .010, False, 1.0, .9)
    for i in (0, 1):
        b.chips('dirt', .08 + i * .24, .20 + i * .24, h - .235, h - .19, -d - .0086, 7, .006, False, 5.0)
    can(b, (.40, -.12, h + .02), 'co', 'cw'); can(b, (.31, -.20, h + .02), 'cb', 'cy')
    b.pop()


def crate(b, o, mat, full):
    b.push(o, rz=-math.pi / 2)
    w, d, h = .40, .30, .25
    for z, hh in ((0, .05), (.10, .03), (.21, .04)):
        b.box(mat, (0, 0, z), (w, .012, z + hh), .003); b.box(mat, (0, d - .012, z), (w, d, z + hh), .003)
        b.box(mat, (0, 0, z), (.012, d, z + hh), .003); b.box(mat, (w - .012, 0, z), (w, d, z + hh), .003)
    for u in (0, w - .034):
        for y in (0, d - .034):
            b.box(mat, (u + .0015, y + .0015, .001), (u + .0325, y + .0325, h - .001), .005, .9)
    for u in np.linspace(0, w - .03, 5):
        for y in (.002, d - .012):
            b.box(mat, (u, y, 0), (u + .03, y + .010, h), .003)
    b.box(mat, (0, 0, 0), (w, d, .01), .002)
    for z_ in (.0, .10, .21):
        b.chips('dirt', .004, w - .004, z_ + .002, z_ + .032, -.0004, 9, .008); b.chips('bare', .004, w - .004, z_ + .002, z_ + .032, -.0006, 6, .005)
    if full:
        for i in range(4):
            for j in range(3):
                if b.r.random() < .85:
                    b.lathe(b.r.choice(['cg', 'cn', 'cn']), [(.034, 0), (.036, .01), (.036, .14), (.014, .20), (.013, .25), (.016, .252), (.016, .262)], (.06 + i * .093, .06 + j * .09, .012), n=12)
    b.pop()


# the drinks as the painting shows them, machine by machine, shelf by shelf from the top, left to right (its window is 18
# columns wide: a drink every three): (its shape, its colour, its label's), the colours read on the painting
PAL = [
    [[('b', '#46705a', '#8a7456'), ('c', '#8fa6e0', '#3f6fb8'), ('c', '#3f9cd0', '#1f6f9c'), ('b', '#c08a6a', '#d8ac90'), ('b', '#b87888', '#7c4a58'), ('b', '#4c9a78', '#86c0a0')],
     [('c', '#74745a', '#5c5a4c'), ('c', '#a4b4dc', '#2f5a94'), ('c', '#a8a070', '#d0bc70'), ('c', '#a87070', '#c89482'), ('c', '#4a6a68', '#5c8c74'), ('c', '#86ba90', '#a8b488')],
     [('c', '#2f4a86', '#405c90'), ('c', '#3a68a8', '#90b4dc'), ('c', '#74706e', '#8c887c'), ('c', '#46546e', '#34425c'), ('c', '#a4a8c8', '#8088a4'), ('c', '#2a6cb0', '#235494')]],
    [[('b', '#8a4e50', '#6e4446'), ('b', '#a4686c', '#c0949c'), ('c', '#5c7470', '#6e807c'), ('c', '#50506e', '#3e4256'), ('c', '#aca898', '#8c887c'), ('c', '#a07a80', '#6c4458')],
     [('c', '#885250', '#6e5c50'), ('c', '#ac8890', '#c0a0a8'), ('c', '#6a4c60', '#5a4654'), ('c', '#4c505c', '#5c6460'), ('c', '#aca094', '#847470'), ('c', '#a88488', '#64444c')],
     [('c', '#4c506c', '#6a7080'), ('c', '#8ca49c', '#b0b8bc'), ('c', '#545460', '#6c6870'), ('c', '#585864', '#4a4a56'), ('c', '#a8a498', '#c4c0ac'), ('c', '#6c4c68', '#5a5266')]],
    [[('b', '#c0405c', '#dc6c84'), ('b', '#2c6c60', '#3c5a5c'), ('b', '#54a084', '#80c0a4'), ('b', '#b48864', '#d0a888'), ('c', '#94b0e0', '#7c94c0'), ('b', '#3460a8', '#28487c')],
     [('c', '#b83c54', '#cc7484'), ('c', '#3f5c74', '#4c6884'), ('c', '#346064', '#406c6c'), ('c', '#6c9c74', '#88a488'), ('c', '#c08c64', '#d0b090'), ('c', '#90a8c8', '#607c94')],
     [('c', '#b43c58', '#a04c60'), ('c', '#3c5464', '#345c60'), ('c', '#3f7458', '#548464'), ('c', '#b0a070', '#cca880'), ('c', '#4c6478', '#7c94ac'), ('c', '#94b4d0', '#5c7cb0')]],
]




def lit(h):                                                     # (behind the lit glass every colour is washed a little)
    v_ = [int(h[i:i + 2], 16) for i in (1, 3, 5)]; g_ = sum(v_) / 3
    h = '#%02x%02x%02x' % tuple(int(max(0, min(255, g_ + (q - g_) * 1.45))) for q in v_)
    return '#%02x%02x%02x' % tuple(min(255, int(int(h[i:i + 2], 16) * 1.24 + 8)) for i in (1, 3, 5))


PAL = [[[(q[0], lit(q[1]), lit(q[2])) for q in shelf] for shelf in m_] for m_ in PAL]


def grime(v):
    x, y, z = v[:, 0], v[:, 1], v[:, 2]
    u, vn, ramp = x + y, C.vnoise, C.ramp
    k = .92 + .26 * vn(u * 2.1 + 3, z * 1.7) + .12 * (vn(u * 13, z * 11) - .5)
    run = ramp(vn(u * 17, z * .9 + 9), .52, .85)
    for top, L in ((.93, .5), (.46, .3), (1.80, .35), (2.40, .9), (1.60, 1.1)):
        k = k * (1 - .55 * run * ramp(z, top - L, top - .03) * (z < top))
    k = k * (1 - .55 * ramp(z, .50, .15) * (.35 + .8 * vn(u * 9, z * 8)))
    lit = (x > XM - .37) & (x < XM - .008) & (z > .99) & (z < 1.5)              # (the drinks behind the glass stay clean)
    return np.where(lit, 1.0, k)


def build(coll):
    """the drinks corner in `coll`: its meshes, and the lamps that light it"""
    M = mats()
    b = Bench(11)
    b.grime = grime
    b.alias = CANS
    b.extra = {'tilem'}
    case(b)
    for k, (body, frame, head) in enumerate((('blue', 'green', 'hg'), ('rust', 'rust', 'ha'), ('wine', 'wine', 'hr'))):
        machine(b, YM[k], body, frame, head, PAL[k], k)
    leanto(b)
    obs = b.flush(coll, M, 'vending')
    L = lambda *a, **k: C.light(coll, *a, **k)
    for y in YM:
        L('AREA', (XM - .075, y + .036, 1.25), 1.9, (236, 240, 255), .10, (XM - .075, y + .30, 1.25), .46, name='vending_window')
        L('AREA', (XM - .10, y + WM / 2, 1.492), 3.2, (226, 234, 255), .44, (XM - .12, y + WM / 2, 1.0), .16, name='vending_window')
        L('AREA', (XM + .85, y + WM / 2 - .35, .35), 1.7, (196, 214, 255), .5, (XM, y + WM / 2, .85), .3, name='vending_bounce')
        L('AREA', (XM + .03, y + WM / 2, 1.25), 7.0, (190, 208, 255), .45, (XM + 1, y + WM / 2, .7), .45, name='vending_spill')
    for y in YM:
        L('AREA', (XM - .05, y + WM / 2, 1.785), .8, (255, 246, 226), .42, (XM - .12, y + WM / 2, 1.6), .03, name='vending_sign')
    L('POINT', (-4.884, 10.66, 1.594), 15.0, (255, 36, 18), .10, name='vending_halo')
    L('POINT', (-4.884, 10.618, 1.44), 1.3, (255, 40, 20), .03, name='vending_neon')
    L('AREA', (-4.90, 10.52, .275), 2.0, (255, 70, 48), .5, (-4.84, 10.05, .15), .05, name='vending_redpool')
    L('AREA', (XW - 1.1, 12.0, .9), 14, (255, 214, 180), 1.6, (XW, 12.0, 1.1), 1.0, name='vending_back')
    L('POINT', (XW - .39, 11.75, 2.06), 16, (255, 206, 150), .04, name='vending_back')
    L('AREA', (-4.92, 10.66, 1.71), 2.6, (255, 240, 224), .45, (-4.92, 10.70, .6), .05, name='vending_case')
    L('AREA', (-4.90, 9.75, 1.0), 5.0, (255, 226, 208), .9, (-4.90, 10.7, .92), 1.2, name='vending_front')
    L('AREA', (-4.62, 12.0, 1.93), 2.6, (255, 176, 196), 2.2, (XW, 12.0, 2.12), .10, name='vending_eave')
    L('AREA', (-4.75, 11.7, 2.0), 3.0, (225, 232, 255), .6, (-4.70, 11.7, 1), .05, name='vending_tube')
    return obs


def stage(coll):
    m = {'walk': material('walk', (138, 92, 104), (78, 52, 68), 26, 2, .6, .6, rough=(.10, .38), bump=.25),
         'dirt': material('dirt', (96, 78, 84), (60, 46, 58), 8, 30, .7, .6, rough=(.85, .95), bump=.8)}
    b = Bench(3)
    b.group = 'stage'
    y = 14.9
    C.planks(b, 'walk', -6.6, -2.9, 9.3, 14.9)
    b.box('dirt', (-6.58, 9.32, -.25), (-2.92, y - .03, .06), .01)
    return b.flush(coll, m, 'stage')


def around(coll):
    """only for the painting's view: rough stand-ins for the neighbours (the red house's wall, the dark alley and its lamp)"""
    m = {'wall': material('wall', (170, 74, 92), (110, 44, 66), 24, 1.6, .5, rough=(.55, .8), bump=.45),
         'alley': material('alley', (62, 58, 104), (36, 34, 66), 20, 2, .5, rough=(.6, .8), bump=.4),
         'leaf': material('leaf', (50, 44, 74), (24, 22, 40), 20, 20, .5, rough=(.6, .8)),
         'lamp': material('lamp', (255, 220, 170), rough=(.5, .6), emit=(255, 214, 160), emit_k=3)}
    b = Bench(5)
    b.group = 'around'
    b.push((-5.44, 0, 0), rz=math.pi / 2)
    boards(b, 'wall', 10.9, 13.72, .15, 4.2, .13, th=.02, lap=.014)
    b.pop()
    b.box('alley', (-5.52, 13.62, .15), (-5.36, 13.74, 5), .01)
    b.push((0, 16.2, 0))
    vboards(b, 'alley', -8.5, -4.95, .15, 3.4, .13)
    b.pop()
    b.push((-4.95, 0, 0), rz=math.pi / 2); vboards(b, 'alley', 16.2, 21, .15, 3.4, .13); b.pop()
    b.box('alley', (-9, 16.25, .0), (-4.95, 16.4, 4), 0); b.box('alley', (-5.1, 16.2, 0), (-4.96, 22, 4), 0)
    b.box('alley', (-8.5, 13.75, .0), (-2.9, 22, .148), 0)
    for x, z, r in ((-6.2, 4.3, 1.5), (-4.9, 4.9, 1.2), (-7.4, 4.0, 1.4)):
        C.leaves(b, 'leaf', (x, 17.6, z), (r, .8, r), 5000, .10)
    b.cyl('lamp', (-5.62, 16.05, 1.80), (-5.46, 16.05, 1.80), .012, n=8)
    C.light(coll, 'POINT', (-5.54, 15.95, 1.72), 9, (255, 190, 140), .05)
    return b.flush(coll, m, 'around')


def main():
    a = C.args()
    d = a[a.index('--render') + 1] if '--render' in a else None
    fast, mid = '--fast' in a, '--mid' in a
    only = a[a.index('--only') + 1].split(',') if '--only' in a else None
    want = lambda k: d and (only is None or k in only)
    C.fresh()
    coll = bpy.data.collections.new('vending'); bpy.context.scene.collection.children.link(coll)
    obs = build(coll)
    print('pieces', len(obs), 'verts', sum(len(o.data.vertices) for o in obs), 'polys', sum(len(o.data.polygons) for o in obs))
    if '--noglb' not in a:
        C.export_glb(obs, OUT)
    if not d:
        return
    os.makedirs(d, exist_ok=True)
    P = lambda n: os.path.join(d, n)
    st = bpy.data.collections.new('stage'); bpy.context.scene.collection.children.link(st)
    stage(st)
    C.kit.evening_light()
    s = 12 if fast else 28 if mid else 96
    crop = (215, 520, 395, 745)
    if want('front'):
        ar = bpy.data.collections.new('around'); bpy.context.scene.collection.children.link(ar)
        around(ar)
        C.shoot(C.painting_camera(), P('front.png'), samples=s * 2, crop=crop, up=4 if fast else 6)
        ar.hide_render = True
        C.compare(P('front.png'), crop, P('compare.png'))
        C.openings(P('front.png'), crop, ((286, 577, 346, 657), (227, 582, 286, 715), (286, 655, 346, 727)), P('interior.png'))
        C.measure(P('front.png'), crop, {'blue door': (289, 684, 306, 696), 'brown door': (310, 682, 325, 692), 'red door': (329, 680, 342, 690), 'green head': (289, 580, 306, 598), 'amber head': (310, 581, 325, 598), 'red head': (329, 583, 342, 598), 'cooler red': (264, 690, 280, 706), 'cooler cream': (247, 614, 253, 634), 'case frame': (230, 578, 280, 583), 'wall': (240, 548, 262, 556), 'beam': (305, 560, 370, 566), 'caps': (304, 547, 340, 556), 'post': (344, 600, 351, 700)})
    r = (720, 540) if fast else (1120, 840) if mid else (1600, 1200)
    views = {'close': ((-3.15, 11.0, 1.40), (-4.75, 11.65, 1.17), 30), 'back': ((-8.3, 14.5, 2.3), (-5.2, 12.0, 1.15), 34),
             'street': ((-1.6, 14.6, 2.0), (-4.9, 11.9, 1.10), 34), 'side': ((-3.6, 8.2, 1.7), (-4.95, 11.4, 1.15), 34),
             'macro': ((-4.02, 11.18, 1.42), (-4.74, 11.90, 1.26), 30), 'window_angle': ((-4.18, 11.27, 1.42), (-4.76, 11.80, 1.20), 30), 'room': ((-4.50, 11.08, 1.33), (-4.80, 11.30, 1.22), 24)}
    for k, (e, t, l) in views.items():
        if want(k):
            C.shoot(C.look_camera(e, t, l), P(k + '.png'), (800, 600) if k[:4] in ('room', 'wind') and not fast else r, min(s, 22) if k[:4] in ('room', 'wind') else s, exposure=.4 if k in ('close', 'macro') else .85)
    if want('views'):
        c, R = (-4.95, 12.1, 1.15), 4.6
        sh = [((c[0] + R * math.cos(math.radians(d)), c[1] + R * math.sin(math.radians(d)), 1.9), c, 32) for d in (0, 45, 90, 135, 180, 225, 290)]
        C.views(P('views.png'), sh + [((c[0] + .3 * R, c[1] - .3 * R, c[2] + 1.15 * R), c, 34)], (400, 300) if fast else (640, 480), 12 if fast else 24, .9)
    tmp = os.path.join(os.environ.get('TMPDIR', '/tmp'), 'orbit_vending')
    if '--orbit' in a:
        i, k = map(int, a[a.index('--orbit') + 1].split('/'))
        C.orbit(None, (-4.95, 12.0, 1.18), 4.3, 2.1, -130, part=(i, k), tmp=tmp, exposure=.45)
    if '--join' in a:
        C.join_orbit(tmp, P('orbit.mp4'))


if __name__ == '__main__':
    main()
