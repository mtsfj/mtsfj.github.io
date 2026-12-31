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
        'timber': m('timber', (112, 78, 72), (54, 38, 42), 34, 2.2, .6, rough=(.55, .8), bump=.5),
        'dark': m('dark', (82, 64, 72), (38, 32, 42), 30, 2, .6, rough=(.55, .85), bump=.5),
        'clad': m('clad', (178, 82, 98), (116, 48, 70), 24, 1.6, .5, rough=(.55, .8), bump=.45, stain=(136, 66, 84), stain_at=.62),
        'tile': m('tile', (112, 114, 134), (62, 64, 82), 12, 8, .5, .6, rough=(.28, .5), bump=.2, stain=(104, 110, 124), stain_at=.67),
        'navy': m('navy', (54, 62, 128), (30, 34, 78), 14, 3, .5, .5, rough=(.4, .65), bump=.2, stain=(110, 84, 82), stain_at=.70),
        'conc': m('conc', (128, 122, 134), (86, 82, 96), 24, 24, .6, .7, rough=(.7, .92), bump=.4, stain=(92, 92, 92), stain_at=.58),
        'frame': m('frame', (104, 118, 130), (58, 70, 82), 6, 3, .4, .7, rough=(.42, .7), bump=.10, spec=.3, stain=(124, 90, 74), stain_at=0.67),
        'blackm': m('blackm', (46, 46, 54), (24, 24, 30), 14, 14, .4, .4, rough=(.35, .6), bump=.12),
        'inner': m('inner', (58, 40, 40), (34, 24, 26), 10, 3, .4, .4, rough=(.5, .7), bump=.1),
        'red': m('red', (214, 40, 28), (146, 18, 18), 6, 3, .4, .7, rough=(.22, .45), bump=.10, spec=.3, stain=(120, 52, 44), stain_at=0.7),
        'redd': m('redd', (150, 26, 28), (104, 16, 22), 6, 3, .3, .4, rough=(.25, .4), bump=.05, coat=.3),
        'cream': m('cream', (240, 226, 198), (196, 178, 150), 6, 3, .4, .7, rough=(.25, .5), bump=.10, spec=.3, stain=(176, 128, 96), stain_at=0.68),
        'steel': m('steel', (176, 180, 190), (128, 132, 146), 40, 4, .4, .5, rough=(.2, .42), bump=.06, metal=.85),
        'blue': m('blue', (28, 92, 138), (16, 50, 82), 6, 3, .4, .7, rough=(.42, .7), bump=.10, spec=.3, stain=(110, 84, 72), stain_at=0.665),
        'green': m('green', (62, 146, 112), (34, 92, 74), 6, 3, .4, .7, rough=(.42, .7), bump=.10, spec=.3, stain=(120, 96, 76), stain_at=0.665),
        'rust': m('rust', (142, 88, 54), (92, 52, 36), 6, 3, .4, .7, rough=(.42, .7), bump=.10, spec=.3, stain=(84, 56, 48), stain_at=0.68),
        'wine': m('wine', (138, 30, 38), (84, 14, 24), 6, 3, .4, .7, rough=(.42, .7), bump=.10, spec=.3, stain=(96, 60, 52), stain_at=0.68),
        'void': m('void', (16, 14, 18), None, 10, 10, .3, rough=(.8, .95), spec=.1, bump=0),
        'flank': m('flank', (150, 18, 20), (96, 8, 14), 6, 3, .4, .7, rough=(.35, .6), bump=.08, spec=.35, stain=(96, 44, 40), stain_at=.69),
        'creamd': m('creamd', (186, 172, 150), (140, 124, 106), 6, 4, .3, .5, rough=(.35, .6), spec=.35),
        'white': m('white', (236, 234, 228), (200, 198, 196), 10, 10, .3, .4, rough=(.4, .6), bump=.05),
        'paper': m('paper', (238, 230, 212), (208, 196, 172), 14, 14, .3, .4, rough=(.8, .9)),
        'ink': m('ink', (44, 34, 40), None, 14, 14, .3, rough=(.4, .6)),
        'rubber': m('rubber', (40, 40, 46), (24, 24, 28), 14, 14, .4, rough=(.6, .8), bump=.15),
        'plastic': m('plastic', (70, 96, 168), (44, 62, 118), 10, 10, .4, .5, rough=(.4, .6), bump=.1),
        'glass': m('glass', (150, 170, 190), rough=(.02, .05), alpha=.14),
        'back': m('back', (120, 130, 150), rough=(.5, .6), emit=(170, 188, 232), emit_k=.9),
        'tube': m('tube', (240, 244, 255), rough=(.5, .6), emit=(222, 232, 255), emit_k=3.0),
        'warmt': m('warmt', (255, 236, 210), rough=(.5, .6), emit=(255, 206, 150), emit_k=3.0),
        'neon': m('neon', (255, 90, 60), rough=(.4, .5), emit=(255, 44, 26), emit_k=1.15),
        'disc': m('disc', (120, 112, 90), rough=(.4, .5), emit=(214, 190, 156), emit_k=.8),
        'dred': m('dred', (120, 24, 20), rough=(.3, .5), emit=(150, 26, 20), emit_k=.8),
        'slot': m('slot', (150, 140, 120), rough=(.4, .5), emit=(214, 198, 158), emit_k=.85),
        'hg': m('hg', (60, 90, 60), rough=(.3, .5), emit=(96, 150, 106), emit_k=.45), 'ha': m('ha', (100, 70, 30), rough=(.3, .5), emit=(184, 124, 48), emit_k=.45),
        'hr': m('hr', (110, 30, 30), rough=(.3, .5), emit=(180, 50, 50), emit_k=.5),
        'hgl': m('hgl', (90, 130, 90), rough=(.3, .5), emit=(136, 186, 136), emit_k=.5), 'hal': m('hal', (140, 100, 50), rough=(.3, .5), emit=(220, 164, 80), emit_k=.5),
        'hrl': m('hrl', (150, 50, 50), rough=(.3, .5), emit=(214, 84, 74), emit_k=.5),
        'led': m('led', (60, 200, 90), rough=(.4, .5), emit=(90, 255, 130), emit_k=1.6), 'ledr': m('ledr', (200, 60, 50), rough=(.4, .5), emit=(255, 84, 60), emit_k=1.6),
        'ledb': m('ledb', (60, 120, 220), rough=(.4, .5), emit=(90, 160, 255), emit_k=1.5),
        'info': m('info', (120, 120, 128), (92, 92, 102), 8, 8, .3, .4, rough=(.2, .4), emit=(150, 146, 156), emit_k=.18),
    }
    for k, c in CANS.items():
        M[k] = m(k, c, tuple(v * .7 for v in c), 20, 8, .2, .2, rough=(.18, .32), bump=.03, coat=.4)
    M['pet'] = m('pet', (150, 170, 190), rough=(.02, .05), alpha=.25)
    return M


# ---------------------------------------------------------------- the drinks
def can(b, c, body, band, h=.115, r=.030):
    x, y, z = c
    t = 1.0
    b.lathe('steel', [(r * .84, 0), (r * .94, .004)], c, n=14, caps=False)
    b.lathe(body, [(r * .94, .004), (r, .012), (r, h * .34)], c, n=14, caps=False, spread=0)
    b.lathe(band, [(r, h * .34), (r, h * .62)], c, n=14, caps=False, spread=0)
    b.lathe(body, [(r, h * .62), (r, h - .014), (r * .86, h - .005)], c, n=14, caps=False, spread=0)
    b.lathe('steel', [(r * .86, h - .005), (r * .86, h), (r * .78, h), (r * .78, h - .003), (0, h - .003)], c, n=14, caps=False)
    ic = b.r.random()                                             # (its mark, on the side one sees)
    if ic < .4:
        b.lathe('cw', [(.011, 0), (.011, .001)], (x, y - r - .0004, z + h * .48), (0, -1, 0), 12)
    elif ic < .7:
        b.box('cy', (x - .012, y - r - .001, z + h * .40), (x + .012, y - r + .004, z + h * .56), 0)
    else:
        b.text('ck' if band in ('cw', 'cy') else 'cw', b.r.choice('茶水麦桃蜜柚氷涼'), (x, y - r - .001, z + h * .48), (1, 0, 0), (0, 0, 1), .034, .001, bold=.02)


def bottle(b, c, liquid, label, cap, h=.150, r=.029):
    x, y, z = c
    b.lathe(liquid, [(r * .8, 0), (r, .010), (r, h * .28)], c, n=14, caps=True, spread=0)
    b.lathe(label, [(r * 1.02, h * .28), (r * 1.02, h * .60)], c, n=14, caps=False, spread=0)
    b.lathe(liquid, [(r, h * .60), (r * .98, h * .68), (r * .5, h * .86), (r * .42, h * .88)], c, n=14, caps=False, spread=0, smooth=True)
    b.lathe(cap, [(r * .5, h * .88), (r * .5, h * .99), (r * .4, h)], c, n=12, spread=0)
    for i, q in enumerate(b.r.choice(('お茶', '天然', '柚子', '桃水', '麦茶', '林檎'))):
        b.text('ck' if label in ('cw', 'cy') else 'cw', q, (x, y - r * 1.02 - .001, z + h * (.52 - .15 * i)), (1, 0, 0), (0, 0, 1), .021, .001, bold=.02)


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
    b.box('inner', (.02, .20, z0 + .10), (w - .02, .215, z1 - .03), 0)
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
    b.box(header, (.030, .008, 1.575), (w - .030, .02, 1.80), .002, spread=0)
    b.box(frame, (.030, .004, 1.530), (w - .030, .02, 1.575), .003, .7)
    b.text('cw', ('つめた〜い', 'あったか〜い', 'つめた〜い')[k], (w / 2, .003, 1.552), (1, 0, 0), (0, 0, 1), .030, .001, bold=.015)
    icons = [[('cg', .13), ('cw', .22), ('cw', .29), ('cg', .40)], [('cn', .13), ('co', .27), ('cy', .36), ('co', .43)], [('cw', .13), ('cr', .23), ('cw', .32), ('cr', .42)]][k]
    b.prism(('cg', 'cn', 'redd')[k], [(.032, 1.577), (w - .032, 1.577), (w - .032, 1.615), (.40, 1.650), (.27, 1.622), (.16, 1.662), (.032, 1.618)], 'xz', .004, .0085, spread=0)
    for i in range(14):                                                                  # (a burst of rays behind the drinks)
        a = math.pi * (i + .5) / 14
        ray = lambda t, r_: (min(w - .034, max(.034, w / 2 + r_ * math.cos(t))), min(1.796, 1.63 + r_ * math.sin(t)))
        if i % 2:
            b.prism(('hgl', 'hal', 'hrl')[k], [ray(a - .07, .05), ray(a - .07, .27), ray(a + .07, .27), ray(a + .07, .05)], 'xz', .0066, .0082, spread=0)
    for i, (c, x) in enumerate(icons):
        h = (.125, .150, .112, .140)[(i + k) % 4]
        o = (x, -.004 - .003 * (i % 2), 1.592)
        lab = 'cw' if c != 'cw' else ('cg', 'co', 'cr')[k]
        if (i + k) % 2:
            prof = [(.021, 0), (.024, .008), (.024, h * .55), (.018, h * .68), (.010, h * .82), (.010, h * .93)]
            b.lathe(c, prof, o, n=14, caps=False, smooth=True, spread=0); b.lathe('steel', [(.012, h * .92), (.012, h), (0, h)], o, n=12)
        else:
            b.lathe(c, [(.022, 0), (.027, .008), (.027, h - .012), (.021, h)], o, n=16, caps=False, spread=0); b.lathe('steel', [(.022, h - .001), (.022, h + .002), (0, h)], o, n=14)
        b.lathe(lab, [(.0275 if not (i + k) % 2 else .0245, h * .22), (.0275 if not (i + k) % 2 else .0245, h * .50)], o, n=16, caps=False, spread=0)
        b.text('ink' if lab == 'cw' else 'cw', '茶水桃柚麦珈'[(i + 2 * k) % 6], (x, o[1] - .028, 1.592 + h * .36), (1, 0, 0), (0, 0, 1), .030, .0006, bold=.02)
    for i in range(7):
        b.ball('cw', (.06 + .425 * b.r.random(), .004, 1.70 + .085 * b.r.random()), b.r.uniform(.003, .008), 8, sz=1)
    b.text('ink', ('さわやか', 'ほかほか', 'しゅわっ')[k], (.105, .0045, 1.772), (1, 0, 0), (0, 0, 1), .032, .002, bold=.03)
    # the window: its lit back, three glass shelves of dummies, tubes up both sides, the panes
    x0, x1, q0, q1 = .030, w - .030, .998, 1.500
    b.box('back', (x0, .138, q0), (x1, .144, q1), 0)
    for a in (x0 - .001, x1 - .003):
        b.box('white', (a, .030, q0), (a + .004, .14, q1), 0)
    b.box('white', (x0, .03, q1 - .004), (x1, .14, q1), 0)
    for a in (x0 + .010, x1 - .010):
        b.cyl('tube', (a, .032, q0 + .03), (a, .032, q1 - .03), .0055, n=8)
    pitch = (q1 - q0) / 3
    for r in range(3):
        z = q0 + r * pitch
        b.box('white', (x0, .022, z), (x1, .138, z + .008), .002)
        b.box('steel', (x0, .008, z - .002), (x1, .024, z + .030), .003, 1.1)
        n = 6
        for i in range(n):
            x = x0 + .026 + (i + .5) * (x1 - x0 - .052) / n
            g = pal[r][i % len(pal[r])]
            if g[0] == 'b':
                bottle(b, (x, .075, z + .008), *g[1:], h=.140)
            else:
                can(b, (x, .072, z + .010), g[1], g[2], h=.110 if (i + r) % 5 else .095)
            # price and button under each
            b.box('paper', (x - .024, .005, z + .012), (x + .024, .009, z + .027), .001)
            b.text('ink' if b.r.random() < .8 else 'cr', b.r.choice(('120', '130', '110', '150', '100')), (x, .0045, z + .0195), (1, 0, 0), (0, 0, 1), .0145, .0008, font='Inter.woff2', bold=.03)
            sold = b.r.random() < .12
            b.box('ledr' if sold else ('ledb', 'led', 'ledb')[k] if b.r.random() < .85 else 'ledr', (x - .021, .001, z), (x + .021, .009, z + .009), .002)
    b.box('glass', (x0, .010, q0 + .03), (x1, .013, q1), 0)
    b.box('steel', (x0, .004, q1 - .006), (x1, .014, q1), .001); b.box('steel', (x0 - .002, .002, q0), (x0 + .004, .014, q1), .001, grain=2); b.box('steel', (x1 - .004, .002, q0), (x1 + .002, .014, q1), .001, grain=2)
    # the lower door: its sheet, the lit notice, the coin plate, the tray
    lo = body if k == 0 else frame if k == 1 else body
    b.box(lo, (.028, .004, .245), (w - .028, .036, .945), .004, spread=.03)
    b.skin(lo, .034, w - .034, .25, .94, .0034, .045)
    b.box('steel', (.036, -.004, .650), (.300, .010, .925), .004)
    b.box('info', (.046, -.006, .660), (.290, .0, .915), .001)
    m0 = ('cb', 'co', 'cr')[k]
    b.lathe(m0, [(.056, 0), (.056, .002)], (.115, -.006, .845), (0, -1, 0), 24); b.text('cw', ('冷', '温', '旨')[k], (.115, -.009, .845), (1, 0, 0), (0, 0, 1), .075, .001, bold=.02)
    b.text('ink', ('ひんやり', 'ほっと', 'しゅわっと')[k], (.231, -.0065, .850), (1, 0, 0), (0, 0, 1), .021, .001, bold=.01)
    for i in range(4):
        b.box('ink', (.065, -.0068, .765 - i * .024), (.065 + b.r.uniform(.12, .20), -.006, .770 - i * .024), 0)
    b.box(m0, (.060, -.0068, .800), (.276, -.006, .806), 0)
    x = .338
    b.box('blackm', (x, -.006, .655), (w - .040, .010, .930), .005, 1.1)
    b.box('steel', (x + .008, -.009, .800), (w - .048, .0, .858), .003); b.box('ink', (x + .035, -.0105, .826), (x + .085, -.008, .831), 0)
    b.lathe('steel', [(.013, 0), (.013, .008), (.010, .010)], (w - .068, -.009, .829), (0, -1, 0), 16); b.box('ink', (w - .0695, -.0205, .820), (w - .0665, -.0185, .838), 0)
    b.box('blackm', (x + .012, -.012, .880), (w - .052, .0, .918), .002); b.text('led', ('120', '000', '130')[k], (x + .075, -.0125, .899), (1, 0, 0), (0, 0, 1), .028, .001, font='DejaVuSansMono.woff2')
    b.box('steel', (x + .012, -.010, .735), (w - .052, .0, .782), .004); b.box('ink', (x + .024, -.0115, .757), (w - .064, -.009, .763), 0); b.box('ledb', (x + .024, -.0112, .769), (x + .050, -.009, .773), 0)
    b.obox('steel', (x + .035, -.014, .700), (.034, .010, .012), Matrix.Rotation(.35, 3, 'Y'), .003)
    b.lathe('steel', [(.010, 0), (.010, .006), (.007, .007)], (w - .075, -.006, .700), (0, -1, 0), 14); b.box('ink', (w - .076, -.0135, .694), (w - .074, -.0125, .706), 0)
    # coins' cup
    b.box('steel', (x + .055, -.006, .350), (w - .045, .008, .425), .005); b.box('ink', (x + .064, -.007, .358), (w - .054, .0, .412), .003)
    b.obox('pet', (x + .108, -.010, .388), (.086, .002, .045), Matrix.Rotation(.2, 3, 'X'), 0)
    # the tray: a dark mouth, its flap ajar, a drink left in it
    a0, a1, t0, t1 = .046, .330, .278, .462
    for lo_, hi_ in (((a0, t0), (a0 + .014, t1)), ((a1 - .014, t0), (a1, t1)), ((a0, t1 - .014), (a1, t1)), ((a0, t0), (a1, t0 + .014))):
        b.box('steel', (lo_[0], -.012, lo_[1]), (hi_[0], .010, hi_[1]), .004)
    b.box('void', (a0 + .012, .0, t0 + .012), (a1 - .012, .004, t1 - .012), 0, .6)
    b.obox('void', ((a0 + a1) / 2, -.010, (t0 + t1) / 2 + .012), (a1 - a0 - .034, .005, t1 - t0 - .045), Matrix.Rotation(-.10, 3, 'X'), .002, 1.15)
    b.box('white', (a0 + .10, -.016, t1 - .058), (a1 - .10, -.012, t1 - .044), .001)
    b.text('cw', '取出口', ((a0 + a1) / 2, -.0145, t0 + .06), (1, 0, 0), (0, 0, 1), .026, .001)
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
    b.tube('rubber', [(w - .08, d - .01, .28), (w - .08, d + .035, .25), (w - .05, d + .045, .20), (w + .01, d + .045, .175)], .006, 6, bend=.03)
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
    b.box('glass', (-5.192, f + .018, .350), (-4.629, f + .022, 1.741), 0)
    for x in (-5.196, -4.634):
        b.box('rubber', (x, f + .008, .350), (x + .008, f + .02, 1.741), .002, grain=2)
    for x, z in ((-5.21, .32), (-4.592, .32), (-5.21, 1.785), (-4.592, 1.785)):
        b.lathe('steel', [(.008, 0), (.008, .003), (.005, .005)], (x, f, z), (0, -1, 0), 10)
    b.box('steel', (-4.612, f - .010, .98), (-4.596, f + .002, 1.12), .004); b.cyl('blackm', (-4.604, f - .013, 1.02), (-4.604, f - .008, 1.02), .005, n=12)
    for i in range(9):
        b.box('ink', (-5.15 + i * .06, f + .0125, .20), (-5.115 + i * .06, f + .017, .235), .001)
    b.box('blackm', (-5.18, f + .04, 1.722), (-4.66, f + .055, 1.742), .003)
    b.cyl('warmt', (-5.16, f + .07, 1.733), (-4.70, f + .07, 1.733), .006, n=8)
    # the neon badge
    c = (-4.884, f + .045, 1.594)
    b.lathe('red', [(.140, -.03), (.140, 0), (.134, .006), (.108, .006), (.104, 0)], c, (0, -1, 0), 40, False)
    for q in (.140, .112):
        b.lathe('neon', [(q + .006, 0), (q + .0042, .0042), (q, .006), (q - .0042, .0042), (q - .006, 0)], (c[0], c[1] - .008, c[2]), (0, -1, 0), 40, False, smooth=True)
    b.lathe('disc', [(.106, 0), (0, .004)], c, (0, -1, 0), 40, False)
    sh = [(-.050, .046), (-.026, .054), (0, .048), (.026, .054), (.050, .046), (.050, -.006), (.040, -.032), (0, -.062), (-.040, -.032), (-.050, -.006)]
    b.prism('dred', [(c[0] + u, c[2] + v) for u, v in sh], 'xz', c[1] - .012, c[1] - .003, bev=.003)
    b.text('disc', '泡', (c[0], c[1] - .0125, c[2] - .002), (1, 0, 0), (0, 0, 1), .074, .002, bold=.02)
    b.cyl('blackm', (c[0], c[1] + .03, c[2]), (c[0], k - .03, c[2]), .05, n=16)
    # the cooler: a rounded steel chest, cream above, red below, its left cheek turned to us
    p = lambda e: [(-4.634, f + .06 - e), (-5.010, f + .06 - e), (-5.034, f + .066 - e), (-5.046, f + .080 - e), (-5.190, f + .150), (-5.190, k - .04), (-4.72, k - .04)]
    b.prism('red', p(0), 'xy', .376, 1.150, bev=.010, spread=0)
    for z0_, z1_, e in ((1.157, 1.372, 0), (1.370, 1.398, .0), (1.396, 1.416, -.010), (1.414, 1.430, -.026), (1.428, 1.437, -.050)):
        q = [(x + (-e if x < -5 else e), y + (-e if y < f + .2 else 0)) for x, y in p(0)]
        b.prism('cream', q, 'xy', z0_, z1_, bev=.007, spread=0, wear=1.05)
    for z0_, z1_ in ((1.146, 1.159), (.356, .378), (.392, .398)):
        b.prism('steel', p(.004), 'xy', z0_, z1_, bev=.002)
    b.cyl('steel', (-5.036, f + .0655, .40), (-5.036, f + .0655, 1.146), .0045, n=8)
    ea, eb = Vector((-5.050, f + .0835, 0)), Vector((-5.186, f + .1475, 0))                # (the flank, its own darker paint)
    fd = (ea - eb).normalized()
    fn = Vector((fd.y, -fd.x, 0))
    b.frame(eb + fn * .0015, fd, (0, 0, 1))
    Lf = (ea - eb).length
    for m_, z0_, z1_ in (('flank', .40, 1.142), ('creamd', 1.163, 1.392)):
        n = 14
        b.grid(m_, np.array([[(x, z, 0) for x in np.linspace(.004, Lf - .004, 5)] for z in np.linspace(z0_, z1_, n)]), spread=0)
    # the name, written by hand up the flank
    k_ = .062
    M = lambda X, Y: (Lf * .60 - Y * k_, .435 + X * k_ * 1.42, .003)
    for st in ([(0, 0), (.15, .9), (.3, 1.9), (.38, 1.6), (.55, .5), (.75, .05), (.9, .9), (1.05, 1.9), (1.2, 2.0)],
               [(1.1, .3), (1.3, 1), (1.35, .6), (1.4, .1), (1.6, .1), (1.95, 1), (1.95, 0), (1.8, -.75), (1.55, -.75), (1.7, -.3), (2.1, .2), (2.42, 1), (2.47, .5), (2.55, .1), (2.75, .1), (2.95, .5)],
               [(3.3, .35), (3.55, 0), (3.9, .15), (4.0, .6), (3.7, 1.0), (3.55, 1.5), (3.8, 1.95), (4.1, 1.8), (4.12, 1.5)],
               [(4.85, .85), (4.6, 1.0), (4.36, .6), (4.45, .1), (4.75, .1), (4.9, .6), (4.8, .95), (5.1, .85)],
               [(5.7, .85), (5.4, 1.0), (5.15, .6), (5.25, .1), (5.55, .1), (5.75, .9), (5.9, 2.0), (5.76, .7), (5.8, .12), (6.0, .15), (6.15, .4)],
               [(6.7, .85), (6.4, 1), (6.15, .6), (6.25, .1), (6.5, .1), (6.72, .85), (6.7, .3), (6.85, .08), (7.1, .3), (7.4, .8)],
               [(.4, -.55), (1.2, -.42)], [(2.3, -.42), (4.5, -.32), (6.2, -.42), (7.3, -.15)]):
        b.tube('cream', [tuple(q) for q in C.kit.smooth_path([M(*q) for q in st], 5)], .0042, 7, spread=0)
    for x_, y_ in ((1.42, 1.5), (2.06, 1.5), (2.5, 1.5)):
        b.ball('cream', M(x_, y_), .0062, 8)
    b.pop()
    y = f + .06
    # the tall window of bottles' necks, chromed bars, its red frame
    a0, a1, t0, t1 = -4.985, -4.838, .625, 1.350
    b.box('red', (a0, y - .016, t0), (a1, y + .01, t1), .008, .9)
    for lo_, hi_ in (((a0 + .014, t0 + .014), (a0 + .020, t1 - .014)), ((a1 - .020, t0 + .014), (a1 - .014, t1 - .014)), ((a0 + .014, t1 - .020), (a1 - .014, t1 - .014)), ((a0 + .014, t0 + .014), (a1 - .014, t0 + .020))):
        b.box('steel', (lo_[0], y - .023, lo_[1]), (hi_[0], y - .014, hi_[1]), .002)
    b.box('redd', (a0 + .018, y - .019, t0 + .018), (a1 - .018, y - .014, t1 - .018), .002)
    b.box('slot', (a0 + .024, y - .021, t0 + .026), (a1 - .024, y - .017, t1 - .030), 0)
    n = 13
    for i in range(n):
        z = t0 + .045 + i * (t1 - t0 - .08) / (n - 1)
        b.box('steel', (a0 + .022, y - .027, z - .004), (a1 - .022, y - .020, z + .000), .002)
        b.lathe('cream', [(.010, 0), (.010, .004), (.007, .006)], ((a0 + a1) / 2 - .003, y - .021, z + .022), (0, -1, 0), 12)
        b.lathe('redd', [(.005, .006), (0, .007)], ((a0 + a1) / 2 - .003, y - .021, z + .022), (0, -1, 0), 10, False)
    b.tube('steel', [(-4.815, y, 1.085), (-4.815, y - .030, 1.075), (-4.815, y - .030, .955), (-4.815, y, .945)], .007, 10, bend=.02)
    # the pay door on the right: a swelling with lever, slot, price
    b.box('red', (-4.776, y - .030, .615), (-4.640, y + .01, 1.166), .024, .8, spread=0)
    b.box('red', (-4.766, y - .033, .628), (-4.644, y, 1.153), .030, 1.05, spread=0, wear=1.1)
    b.box('redd', (-4.746, y - .0365, .675), (-4.652, y - .030, 1.12), .008, 1.1, spread=0)
    b.box('steel', (-4.735, y - .041, 1.075), (-4.655, y - .034, 1.115), .003); b.text('ink', '10円', (-4.695, y - .042, 1.095), (1, 0, 0), (0, 0, 1), .034, .001, bold=.02)
    b.lathe('steel', [(.020, 0), (.020, .010), (.014, .014)], (-4.690, y - .037, .955), (0, -1, 0), 18)
    b.beam('steel', (-4.690, y - .054, .955), (-4.655, y - .062, 1.000), .012, .010, .003); b.ball('blackm', (-4.652, y - .063, 1.004), .011, 12)
    b.box('blackm', (-4.706, y - .044, .820), (-4.674, y - .034, .885), .003); b.box('ink', (-4.692, y - .0455, .835), (-4.688, y - .043, .870), 0)
    b.box('steel', (-4.735, y - .043, .690), (-4.655, y - .034, .760), .004); b.box('ink', (-4.726, y - .044, .698), (-4.664, y - .036, .750), .002)
    # badges and letters
    b.text('dred', 'きりっと', (-4.748, y - .002, 1.366), (1, 0, 0), (0, 0, 1), .030, .002, bold=.02)
    b.text('dred', 'NIJI', (-4.748, y - .002, 1.305), (1, 0, 0), (0, 0, 1), .064, .004, font='Inter.woff2', bold=.035, sx=1.0)
    b.text('dred', 'Soda', (-4.748, y - .002, 1.230), (1, 0, 0), (0, 0, 1), .060, .004, font='Inter.woff2', bold=.035)
    b.lathe('cream', [(.050, 0), (.050, .004), (.044, .006)], (-4.910, y, .545), (0, -1, 0), 28); b.lathe('dred', [(.041, .006), (.041, .007)], (-4.910, y, .545), (0, -1, 0), 28)
    b.text('cream', '10', (-4.910, y - .007, .545), (1, 0, 0), (0, 0, 1), .056, .002, font='Inter.woff2', bold=.04)
    b.text('cream', 'ICE COLD DRINKS', (-4.835, y - .001, .428), (1, 0, 0), (0, 0, 1), .034, .002, font='Inter.woff2', bold=.02, shear=.2)
    # its bare side toward the street, its back
    e = Vector((r(k) - r(f), k - f, 0)).normalized()
    b.frame((x1, f, 0), e, (0, 0, 1))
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
    b.tube('rubber', [(-.20, .0, .24), (-.20, -.05, .20), (-.26, -.06, .17), (-.40, -.05, .17)], .007, 6, bend=.03)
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
    tiled_slope(b, 'tile', Y1 - Y0, L + .01, .196, .165, .050, .02)
    for u in (-.005, Y1 - Y0 - .05):
        for i in range(5):
            b.box('tile', (u, i * L / 5, -.02), (u + .055, i * L / 5 + L / 5 + .012, .075), .012, b.r.uniform(.9, 1.1))
    b.pop()
    # the front beam, the rake boards, rafters
    b.box('timber', (Y0, yf - .02, 1.942), (Y1 - .01, yf + .035, 2.062), .007, 1.1, grain=0)
    b.box('timber', (Y0 - .002, yf - .026, 1.935), (Y0 + .05, yf + .045, 2.068), .006, 1.15)
    for u in (Y0, Y1 - .035):
        b.prism('timber', [(yf - .01, 2.060), (yf - .01, 1.955), (0, 2.215), (0, 2.330)], 'yz', u, u + .035, bev=.005)
    for u in np.linspace(Y0 + .25, Y1 - .25, 7):
        b.beam('dark', (u, 0, 2.26), (u, yf + .02, 2.025), .035, .05)
    b.box('tile', (Y0, -.07, 2.355), (Y1, .0, 2.41), .012); b.box('steel', (Y0, -.075, 2.405), (Y1, .0, 2.412), .002, .8)
    # the wall's band of boards behind, on its own posts and rails; its other face
    boards(b, 'clad', Y0 + .05, Y1 - .04, 1.60, 2.42, .098, th=.016, lap=.010, joint=1.3)
    b.box('dark', (Y0, -.03, 2.412), (Y1, .07, 2.46), .006)
    for u in (Y0, 12.10, Y1 - .07):
        b.box('dark', (u, -.012 if u != 12.10 else .012, TR), (u + .07, .058, 2.42), .007, grain=2)
        b.box('conc', (u - .04, -.05, TR - .02), (u + .11, .10, TR + .09), .012)
    for z in (1.60, 1.98, 2.35):
        b.box('timber', (Y0 + .07, .014, z), (Y1 - .07, .050, z + .06), .004)
    b.box('timber', (Y0 + .07, .020, .42), (Y1 - .07, .052, .50), .004)
    boards(b, 'clad', 12.80, Y1 - .07, TR + .06, 1.60, .098, th=.016, lap=.010, joint=2, y=.004)
    b.box('timber', (12.80, -.18, .98), (Y1 - .06, -.02, 1.005), .004); b.beam('dark', (12.92, -.02, .84), (12.92, -.16, .98), .025, .03); b.beam('dark', (13.38, -.02, .84), (13.38, -.16, .98), .025, .03)
    for i, m_ in enumerate(('cg', 'cn', 'cb', 'cg', 'cy')):
        b.lathe(m_, [(.030, 0), (.034, .01), (.034, .12), (.013, .17), (.012, .21), (.015, .212), (.015, .222)], (12.90 + i * .115, -.10, 1.005), n=14, tint=.8)
    b.box('paper', (12.96, -.022, 1.20), (13.30, -.018, 1.52), 0, .9); b.text('cr', '夏祭り', (13.13, -.0225, 1.43), (1, 0, 0), (0, 0, 1), .085, .001, bold=.03); b.lathe('cr', [(.052, 0), (.052, .001)], (13.13, -.022, 1.30), (0, -1, 0), 20)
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
    b.box('white', (11.35, -.62, 2.030), (12.05, -.57, 2.062), .005); b.cyl('tube', (11.38, -.595, 2.018), (12.02, -.595, 2.018), .010, n=10)
    b.tube('rubber', [(11.35, -.595, 2.05), (11.2, -.595, 2.09), (11.2, -.05, 2.23), (11.2, .03, 2.23), (11.2, .03, 1.40)], .006, 6, bend=.05)
    b.pop()
    # the back's own things: the meter box, the wires to each machine, a vent, a hose
    b.group = 'behind'
    b.push((XW - .05, 0, 0), rz=-math.pi / 2)
    b.box('frame', (-12.42, -.11, 1.12), (-12.06, -.005, 1.56), .008); b.box('frame', (-12.39, -.118, 1.15), (-12.09, -.11, 1.53), .004, 1.12)
    b.box('steel', (-12.13, -.128, 1.30), (-12.11, -.117, 1.38), .002); b.box('cy', (-12.30, -.1195, 1.40), (-12.18, -.118, 1.49), .001); b.text('ink', '電', (-12.24, -.12, 1.445), (1, 0, 0), (0, 0, 1), .07, .0006, bold=.02)
    b.tube('steel', [(-12.24, -.05, 1.56), (-12.24, -.05, 2.22), (-12.24, .06, 2.22)], .013, 10, bend=.05)
    for i, u in enumerate((-11.45, -12.0, -12.55)):
        b.tube('rubber', [(-12.36 + i * .05, -.05, 1.12), (-12.36 + i * .05, -.05, .60 - .04 * i), (u + .28, -.055, .56 - .04 * i), (u + .28, .0, .22), (u + .23, .02, .18)], .006, 6, bend=.05)
        b.box('white', (-12.375 + i * .05, -.07, 1.00), (-12.345 + i * .05, -.03, 1.06), .004)
    b.tube('steel', [(-13.40, -.03, TR), (-13.40, -.03, 2.40)], .014, 10); b.box('steel', (-13.44, -.05, 1.0), (-13.36, -.005, 1.03), .002)
    b.box('paper', (-11.20, -.022, 1.76), (-10.98, -.018, 2.04), 0); b.text('ink', '貼紙\n禁止', (-11.09, -.023, 1.90), (1, 0, 0), (0, 0, 1), .08, .001, bold=.01)
    b.lathe('white', [(.05, 0), (.05, .012), (.02, .02)], (-11.75, -.02, 2.30), (0, -1, 0), 16)
    b.tube('blackm', [(-11.75, -.03, 2.30), (-11.75, -.22, 2.36), (-11.75, -.34, 2.32), (-11.75, -.34, 2.24)], .010, 8, bend=.07)
    b.lathe('green', [(.03, .02), (.04, 0), (.15, -.06), (.153, -.068), (.145, -.06), (.03, -.004)], (-11.75, -.34, 2.24), (0, 0, 1), 26, False); b.ball('warmt', (-11.75, -.34, 2.19), .032, 12)
    b.pop()
    # the slab, the bin for the empties, crates, a bucket, a mop
    b.group = 'about'
    b.box('conc', (-5.31, 10.94, TR - .02), (XM + .05, 12.62, TR + .012), .006)
    bin_(b, (-5.27, 12.86, TR))
    for i in range(3):
        crate(b, (-5.30, 13.52, TR + i * .27), ('redd', 'plastic', 'cy')[i], i == 2)
    b.lathe('plastic', [(.10, 0), (.135, .24), (.145, .245), (.145, .26), (.13, .26)], (-4.93, 13.42, TR), (0, 0, 1), 22)
    b.tube('steel', [(-5.07, 13.42, TR + .25), (-4.93, 13.36, TR + .39), (-4.79, 13.42, TR + .25)], .004, 6, bend=.08)


def bin_(b, o):
    """the box for cans and bottles, two round mouths, its bag showing, a can on top"""
    b.push(o, rz=math.pi / 2)
    w, d, h = .52, .36, .86
    b.box('plastic', (0, -d, .04), (w, 0, h), .018)
    b.box('white', (-.008, -d - .008, h - .22), (w + .008, .008, h + .02), .016, .95)
    b.box('white', (.02, -d - .003, .20), (w - .02, -d + .01, h - .28), .004, .9)
    b.skin('white', .024, w - .024, .204, h - .284, -d - .0036, .03); b.skin('plastic', .01, w - .01, .06, .19, -d - .0006, .03)
    b.box('cy', (.05, -d - .006, .215), (w - .05, -d - .003, .265), .001); b.text('ink', 'きれいな街に', (w / 2, -d - .0065, .240), (1, 0, 0), (0, 0, 1), .034, .0006, bold=.01)
    for x_, m_, t_ in ((.09, 'cr', -.2), (.42, 'ct', .15)):
        b.obox(m_, (x_, -d - .005, h - .27), (.07, .002, .035), Matrix.Rotation(t_, 3, 'Y'), 0)
    for i, (m, t) in enumerate((('cb', 'カン'), ('cg', 'ビン'))):
        x = .14 + i * .24
        b.lathe(m, [(.085, 0), (.085, .012), (.066, .014), (.062, .004)], (x, -d - .008, h - .10), (0, -1, 0), 26, False); b.lathe('ink', [(.064, .002), (0, .002)], (x, -d - .008, h - .10), (0, -1, 0), 24, False, .5)
        b.text(m, t, (x, -d - .0045, h - .36), (1, 0, 0), (0, 0, 1), .080, .001, bold=.03)
        for k in range(3):
            a = k * 2.094 + .5
            b.beam(m, (x + .05 * math.cos(a), -d - .004, .365 + .05 * math.sin(a)), (x + .05 * math.cos(a + 1.95), -d - .004, .365 + .05 * math.sin(a + 1.95)), .013, .002, 0, up=(0, 1, 0))
    for x in (.05, w - .05):
        for y in (-d + .05, -.05):
            b.cyl('rubber', (x, y, 0), (x, y, .05), .024, n=12)
    can(b, (.40, -.12, h + .02), 'co', 'cw'); can(b, (.31, -.20, h + .02), 'cb', 'cy')
    b.pop()


def crate(b, o, mat, full):
    b.push(o, rz=-math.pi / 2)
    w, d, h = .40, .30, .25
    for z, hh in ((0, .05), (.10, .03), (.21, .04)):
        b.box(mat, (0, 0, z), (w, .012, z + hh), .003); b.box(mat, (0, d - .012, z), (w, d, z + hh), .003)
        b.box(mat, (0, 0, z), (.012, d, z + hh), .003); b.box(mat, (w - .012, 0, z), (w, d, z + hh), .003)
    for u in np.linspace(0, w - .03, 5):
        for y in (.002, d - .012):
            b.box(mat, (u, y, 0), (u + .03, y + .010, h), .003)
    b.box(mat, (0, 0, 0), (w, d, .01), .002)
    if full:
        for i in range(4):
            for j in range(3):
                if b.r.random() < .85:
                    b.lathe(b.r.choice(['cg', 'cn', 'cn']), [(.034, 0), (.036, .01), (.036, .14), (.014, .20), (.013, .25), (.016, .252), (.016, .262)], (.06 + i * .093, .06 + j * .09, .012), n=12)
    b.pop()


PAL = [
    [[('b', 'cg', 'cw', 'cg'), ('b', 'cg', 'cy', 'cw'), ('c', 'cw', 'cb'), ('b', 'co', 'cr', 'cw'), ('b', 'cp', 'cw', 'cr'), ('b', 'cg', 'cw', 'cg')],
     [('c', 'cg', 'cw'), ('c', 'cb', 'cw'), ('b', 'cr', 'cw', 'cr'), ('c', 'cr', 'cy'), ('b', 'cg', 'cy', 'cg'), ('c', 'cw', 'cg')],
     [('c', 'cb', 'cw'), ('c', 'ck', 'cy'), ('c', 'cb', 'cy'), ('c', 'ck', 'cw'), ('c', 'cw', 'ct'), ('c', 'cb', 'cw')]],
    [[('b', 'cr', 'cw', 'cr'), ('b', 'cp', 'cw', 'cr'), ('b', 'cn', 'cy', 'cw'), ('c', 'ck', 'cw'), ('c', 'cn', 'cy'), ('c', 'cp', 'cw')],
     [('c', 'cr', 'cy'), ('c', 'cp', 'cw'), ('c', 'cn', 'cw'), ('c', 'ck', 'cr'), ('c', 'cn', 'cy'), ('c', 'cr', 'cw')],
     [('c', 'ck', 'cy'), ('c', 'cn', 'cw'), ('c', 'ck', 'cw'), ('c', 'cn', 'co'), ('c', 'ck', 'cy'), ('c', 'cw', 'cn')]],
    [[('b', 'cr', 'cw', 'cr'), ('b', 'ct', 'cw', 'ct'), ('b', 'cg', 'cw', 'cg'), ('b', 'cy', 'cw', 'cr'), ('c', 'cb', 'cw'), ('c', 'cb', 'cy')],
     [('c', 'cr', 'cw'), ('c', 'ct', 'cw'), ('c', 'cg', 'cy'), ('c', 'cw', 'cy'), ('c', 'co', 'cr'), ('c', 'cb', 'cw')],
     [('c', 'cr', 'cy'), ('c', 'ct', 'cw'), ('c', 'cg', 'cw'), ('c', 'cy', 'cg'), ('c', 'cw', 'cr'), ('c', 'cb', 'cw')]],
]


def grime(v):
    x, y, z = v[:, 0], v[:, 1], v[:, 2]
    u, vn, ramp = x + y, C.vnoise, C.ramp
    k = .92 + .26 * vn(u * 2.1 + 3, z * 1.7) + .12 * (vn(u * 13, z * 11) - .5)
    run = ramp(vn(u * 17, z * .9 + 9), .52, .85)
    for top, L in ((.93, .5), (.46, .3), (1.80, .35), (2.40, .8)):
        k = k * (1 - .34 * run * ramp(z, top - L, top - .03) * (z < top))
    k = k * (1 - .55 * ramp(z, .50, .15) * (.35 + .8 * vn(u * 9, z * 8)))
    lit = (x > XM - .16) & (x < XM - .02) & (z > .99) & (z < 1.5)              # (the drinks behind the glass stay clean)
    return np.where(lit, 1.0, k)


def build(coll):
    """the drinks corner in `coll`: its meshes, and the lamps that light it"""
    M = mats()
    b = Bench(11)
    b.grime = grime
    case(b)
    for k, (body, frame, head) in enumerate((('blue', 'green', 'hg'), ('rust', 'rust', 'ha'), ('wine', 'wine', 'hr'))):
        machine(b, YM[k], body, frame, head, PAL[k], k)
    leanto(b)
    obs = b.flush(coll, M, 'vending')
    L = lambda *a, **k: C.light(coll, *a, **k)
    for y in YM:
        L('AREA', (XM - .045, y + WM / 2, 1.485), .9, (214, 226, 255), .44, (XM - .085, y + WM / 2, 1.0), .03, name='vending_window')
        L('AREA', (XM + .85, y + WM / 2 - .35, .35), 2.2, (196, 214, 255), .5, (XM, y + WM / 2, .85), .3, name='vending_bounce')
        L('AREA', (XM + .03, y + WM / 2, 1.25), 1.6, (190, 208, 255), .45, (XM + 1, y + WM / 2, .7), .45, name='vending_spill')
    L('POINT', (-4.884, 10.618, 1.44), .55, (255, 40, 20), .03, name='vending_neon')
    L('POINT', (-4.884, 10.80, 1.62), 1.2, (255, 40, 20), .05, name='vending_neon')
    L('AREA', (-4.90, 10.45, .42), 1.6, (255, 226, 200), .5, (-4.90, 10.68, .62), .1, name='vending_foot')
    L('AREA', (XW - 1.1, 12.0, .9), 7, (255, 214, 180), 1.6, (XW, 12.0, 1.1), 1.0, name='vending_back')
    L('POINT', (XW - .39, 11.75, 2.06), 16, (255, 206, 150), .04, name='vending_back')
    L('AREA', (-4.92, 10.66, 1.71), 4.0, (255, 226, 190), .45, (-4.92, 10.70, .6), .05, name='vending_case')
    L('AREA', (-4.90, 10.30, 1.15), 1.5, (255, 236, 214), .5, (-4.90, 10.7, .95), 1.2, name='vending_front')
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
        C.shoot(C.painting_camera(), P('front.png'), samples=s * 2, crop=crop, up=4 if fast or mid else 6)
        ar.hide_render = True
        C.compare(P('front.png'), crop, P('compare.png'))
    r = (720, 540) if fast else (1120, 840) if mid else (1600, 1200)
    views = {'close': ((-3.15, 11.0, 1.40), (-4.75, 11.65, 1.17), 30), 'back': ((-8.3, 14.5, 2.3), (-5.2, 12.0, 1.15), 34),
             'street': ((-1.6, 14.6, 2.0), (-4.9, 11.9, 1.10), 34), 'side': ((-3.6, 8.2, 1.7), (-4.95, 11.4, 1.15), 34),
             'macro': ((-3.95, 11.35, 1.30), (-4.68, 11.75, 1.16), 32)}
    for k, (e, t, l) in views.items():
        if want(k):
            C.shoot(C.look_camera(e, t, l), P(k + '.png'), r, s, exposure=.45)
    tmp = os.path.join(os.environ.get('TMPDIR', '/tmp'), 'orbit_vending')
    if '--orbit' in a:
        i, k = map(int, a[a.index('--orbit') + 1].split('/'))
        C.orbit(None, (-4.95, 12.0, 1.18), 4.3, 2.1, -130, part=(i, k), tmp=tmp, exposure=.45)
    if '--join' in a:
        C.join_orbit(tmp, P('orbit.mp4'))


if __name__ == '__main__':
    main()
