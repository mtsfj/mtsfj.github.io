#!/usr/bin/env python3
"""The karate dojo at the street's far left, as a whole building: its noren 空手道場, its two shoji doors lit from behind, its
wooden sign 心源流, its stone step, its hall (tatami, boards, weapon rack, scroll), the lodging upstairs, roof, sides, back.

    blender -b --factory-startup -P tools/world/dojo.py                      builds it, writes assets/world_parts/dojo.glb
    blender -b --factory-startup -P tools/world/dojo.py -- --render DIR      also the proofs, in DIR
        (--only front,close,...: some of them; --fast: small previews; --orbit i/k: every k-th frame of the round trip, from i;
         --join: those frames made into orbit.mp4)

Measured on assets/poster_settled.webp through the painting's camera (tools/zombie_sol.py, B): on the front's plane
(X = -5.65 m) a column x is at depth 5421 / (700 - x). The noren's slits: columns 21, 40.5, 60.5, 79; the panes 3..31.6 and
44..73, their bars at 1.90, 1.53, 1.18 and 0.83 m; the sign from column 80 to 97.5, from 1.52 to 2.62 m; the corner post
to 107.7; upstairs the red boards end at column 131 (X = -5.38), the dark corner post at 140, the eave's round tiles run to
column 183. All the rest (what the tree hides, the sides, the back, the inside) is made up for a house of its kind.

The lit paper of the two front doors is an object of its own, light_dojo_door, its UVs 0 to 1 over each leaf (the second leaf
mirrored, the glow between them), for the site's animation to change its material by name (tools/world/screens.py);
screen_dojo_tv is the television's picture upstairs.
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

OUT = os.path.join(C.ROOT, 'assets', 'world_parts', 'dojo.glb')
XF, XU, XK = -5.65, -5.38, -11.60          # the front downstairs, upstairs; the back
XH = -10.00                                # the hall's back wall; behind it the kitchen
D0, D1 = 3.90, 9.10                        # the near end, the far one
TR, FL, Z1 = 0.15, 0.50, 2.95              # the sidewalk, the hall's floor, the storey's top
ZE = 7.00                                  # the upper walls' top
XE, ZT = -4.95, 7.02                       # the eave's round tiles
PITCH = math.radians(25)
XR = (XF + XK) / 2 + .1                    # the ridge


def mats():
    m = material
    return {
        'post': m('post', (108, 80, 76), (50, 36, 40), 34, 2.2, .55, lines=0.42, rough=(.55, .8), bump=.45),
        'dark': m('dark', (108, 88, 98), (52, 44, 56), 30, 2.0, .6, lines=0.42, rough=(.55, .85), bump=.5, stain=(96, 82, 84), stain_at=.68),
        'yaki': m('yaki', (94, 92, 116), (44, 44, 62), 40, 3.0, .7, lines=0.42, rough=(.6, .9), bump=.7, stain=(92, 84, 96), stain_at=.69),
        'red': m('red', (184, 108, 106), (108, 60, 68), 26, 1.6, .55, lines=0.42, rough=(.55, .8), bump=.5, stain=(128, 62, 66), stain_at=.61),
        'cedar': m('cedar', (172, 130, 94), (106, 74, 54), 30, 1.6, .5, lines=0.42, rough=(.4, .6), bump=.25),
        'floor': m('floor', (164, 114, 78), (98, 64, 46), 22, 1.2, .5, rough=(.22, .4), bump=.15, coat=.25),
        'pale': m('pale', (224, 186, 136), (172, 126, 82), 30, 2.0, .45, lines=0.42, rough=(.45, .65), bump=.2),
        'signw': m('signw', (108, 90, 80), (62, 50, 48), 30, 1.8, .7, lines=0.42, rough=(.55, .8), bump=.5, stain=(120, 84, 70), stain_at=.64),
        'ink': m('ink', (48, 28, 30), None, 20, 20, .3, rough=(.5, .7)),
        'plaster': m('plaster', (168, 156, 186), (128, 116, 150), 9, 9, .35, .5, rough=(.85, .95), bump=.35, stain=(134, 122, 150), stain_at=.62),
        'wallin': m('wallin', (226, 206, 172), (190, 166, 130), 9, 9, .3, .4, rough=(.85, .95), bump=.2),
        'stone': m('stone', (178, 172, 190), (108, 104, 124), 60, 60, .8, .6, rough=(.45, .85), bump=.5, stain=(104, 104, 104), stain_at=.6),
        'stonel': m('stonel', (250, 236, 228), (176, 164, 172), 40, 40, .6, .5, rough=(.3, .6), bump=.3, emit=(168, 140, 130), emit_k=.5),
        'conc': m('conc', (128, 122, 134), (86, 82, 96), 24, 24, .6, .7, rough=(.7, .92), bump=.4, stain=(92, 92, 92), stain_at=.58),
        'tile': m('tile', (84, 96, 136), (46, 52, 84), 12, 8, .5, .6, rough=(.28, .5), bump=.2, stain=(104, 110, 124), stain_at=.67),
        'tilem': m('tilem', (88, 108, 104), (50, 68, 62), 14, 10, .7, .7, rough=(.5, .8), bump=.4),
        'copper': m('copper', (190, 100, 76), (118, 56, 50), 10, 4, .5, .6, rough=(.35, .6), bump=.12, metal=.35, stain=(84, 120, 112), stain_at=.68),
        'tinp': m('tinp', (132, 116, 122), (92, 66, 66), 9, 3, .7, .9, rough=(.45, .75), bump=.15, metal=.2, stain=(140, 74, 52), stain_at=.53),
        'pipe': m('pipe', (100, 126, 190), (54, 66, 106), 10, 4, .4, .5, rough=(.5, .75), bump=.12, stain=(104, 78, 78), stain_at=.56),
        'noren': m('noren', (8, 32, 84), (5, 20, 56), 4, 2, .18, .30, rough=(.85, .95), bump=.12, weave=90),
        'white': m('white', (238, 234, 226), (200, 194, 190), 30, 30, .3, .2, rough=(.7, .85), bump=.1),
        'letter': m('letter', (244, 242, 238), (214, 210, 210), 30, 30, .3, .2, rough=(.7, .85), bump=.1, emit=(240, 234, 222), emit_k=.66),
        'cloth': m('cloth', (232, 228, 222), (188, 184, 186), 12, 12, .3, .3, rough=(.85, .95), bump=.3, weave=60),
        'redcl': m('redcl', (176, 40, 44), (112, 24, 34), 12, 12, .4, .4, rough=(.75, .9), bump=.3, weave=60),
        'curtain': m('curtain', (240, 188, 152), (216, 152, 118), 10, 3, .3, .3, rough=(.85, .95), bump=.2, weave=50, through=.68, emit=(196, 104, 50), emit_k=.6),
        'tatami': m('tatami', (182, 188, 146), (138, 140, 100), 120, 5, .45, .7, rough=(.6, .8), bump=.35, stain=(164, 152, 112), stain_at=.60),
        'heri': m('heri', (34, 48, 62), None, 14, 14, .4, rough=(.8, .9), weave=60),
        'matred': m('matred', (172, 52, 48), (124, 34, 38), 12, 12, .4, .4, rough=(.6, .8), bump=.35, weave=26),
        'black': m('black', (44, 42, 48), (22, 22, 28), 14, 14, .4, .4, rough=(.4, .65), bump=.15),
        'steel': m('steel', (168, 172, 182), (118, 122, 136), 40, 4, .4, .5, rough=(.25, .45), bump=.08, metal=.8),
        'ac': m('ac', (206, 202, 192), (150, 146, 146), 8, 5, .5, .8, rough=(.45, .75), bump=.1, stain=(146, 98, 70), stain_at=.655),
        'leather': m('leather', (120, 52, 38), (70, 30, 26), 24, 24, .5, .5, rough=(.4, .6), bump=.4),
        'gold': m('gold', (222, 168, 78), (160, 108, 44), 10, 10, .4, .4, rough=(.25, .4), metal=.8),
        'green': m('green', (86, 124, 72), (44, 74, 50), 14, 14, .6, .5, rough=(.5, .75), bump=.3),
        'soil': m('soil', (84, 62, 50), None, 40, 40, .7, rough=(.9, .98), bump=.8),
        'pot': m('pot', (158, 96, 74), (104, 58, 50), 10, 10, .5, .5, rough=(.5, .75), bump=.2),
        'paperw': m('paperw', (240, 232, 212), (208, 194, 168), 14, 14, .3, .3, rough=(.8, .9)),
        'lampp': m('lampp', (244, 226, 190), (226, 200, 156), 40, 40, .3, .2, rough=(.8, .9), emit=(255, 214, 150), emit_k=1.1, grad=((230, 150, 84), .5, .5)),
        'mirror': m('mirror', (214, 222, 228), (200, 208, 216), 2, 2, .1, .1, rough=(.02, .06), metal=1.0, bump=0.0),
        'glass': m('glass', (150, 170, 190), rough=(.02, .05), alpha=.16),
        'shoji': m('shoji', (238, 178, 108), (216, 146, 80), 40, 40, .3, .2, rough=(.8, .9), emit=(212, 162, 88), emit_k=.90, grad=((150, 70, 32), 1.0, .58, (-.06, .90, .60), (116, 40, 28)), through=.72),
        'shojib': m('shojib', (238, 214, 172), (216, 186, 140), 40, 40, .3, .2, rough=(.8, .9), emit=(206, 146, 74), emit_k=.8, grad=((160, 84, 48), .5, .55), through=.72),
        'lamp': m('lamp', (255, 236, 200), rough=(.6, .7), emit=(255, 206, 134), emit_k=4.0),
        'rustm': m('rustm', (150, 82, 50), (84, 44, 34), 40, 40, .8, .5, rough=(.8, .95), bump=.5), 'bare': m('bare', (146, 122, 114), (104, 86, 84), 30, 4, .6, .5, rough=(.7, .9)),
        'dirt': m('dirtm', (62, 54, 56), (40, 36, 40), 20, 20, .5, .4, rough=(.85, .95)),
        'postn': m('postn', (60, 56, 70), (32, 30, 42), 34, 2.2, .55, lines=0.42, rough=(.6, .85), bump=.45),
        'bluep': m('bluep', (88, 118, 160), (54, 72, 108), 9, 5, .5, .8, rough=(.5, .8), bump=.12, stain=(128, 88, 72), stain_at=.62),
        'lampr': m('lampr', (255, 236, 200), rough=(.6, .7), emit=(255, 176, 96), emit_k=1.6),
        'screen': m('screen', (40, 44, 60), rough=(.1, .2), emit=(70, 110, 190), emit_k=.6),
    }


# ---------------------------------------------------------------- the joinery
def window(b, u0, u1, z0, z1, sash=2, bars=(1, 1), wood='dark', back=None, grille=False, y=0.0, sill=True, open_=0.0, depth=.10):
    """a sliding window set in a wall: its frame, sill and drip, its sashes on two tracks, glass, pulls; behind it, what is hung"""
    f = .055
    b.box(wood, (u0 - f, y - .035, z0 - f), (u0, y + depth, z1 + f), .006, grain=2)
    b.box(wood, (u1, y - .035, z0 - f), (u1 + f, y + depth, z1 + f), .006, grain=2)
    b.box(wood, (u0 - f - .02, y - .05, z1), (u1 + f + .02, y + depth, z1 + f), .006)
    b.box(wood, (u0 - f - .04, y - .075, z1 + f), (u1 + f + .04, y + .02, z1 + f + .02), .005)
    b.chips('bare', u0 - f, u0, z0 - f, z1 + f, y - .0356, 7, .006); b.chips('bare', u1, u1 + f, z0 - f, z1 + f, y - .0356, 7, .006)
    if sill:
        b.chips('bare', u0 - f, u1 + f, z0 - f, z0 - .012, y - .0856, 9, .006)
        b.box(wood, (u0 - f - .03, y - .085, z0 - f), (u1 + f + .03, y + depth, z0 - .008), .007)
    w = (u1 - u0) / sash
    s = .04
    for i in range(sash):
        a, c = u0 + i * w - (.02 if i else 0), u0 + (i + 1) * w + (.02 if i < sash - 1 else 0)
        if open_ and i == sash - 1:
            a, c = a - w * open_, c - w * open_
        t = y + (.012 if i % 2 else .046)
        for p, q in ((a, a + s), (c - s, c)):
            b.box(wood, (p, t, z0), (q, t + .03, z1), .004, 1.1, grain=2)
        for p, q in ((z0, z0 + s * 1.3), (z1 - s, z1)):
            b.box(wood, (a + s, t, p), (c - s, t + .03, q), .004, 1.1)
        for k in range(1, bars[1] + 1):
            zz = z0 + (z1 - z0) * k / (bars[1] + 1)
            b.box(wood, (a + s, t + .004, zz - .009), (c - s, t + .026, zz + .009), .002, 1.1)
        for k in range(1, bars[0]):
            uu = a + (c - a) * k / bars[0]
            b.box(wood, (uu - .009, t + .004, z0 + s), (uu + .009, t + .026, z1 - s), .002, 1.1, grain=2)
        b.box('glass', (a + s, t + .013, z0 + s), (c - s, t + .017, z1 - s), 0)
        b.box('steel', (a + s * .3, t - .004, (z0 + z1) / 2 - .04), (a + s * .7, t + .004, (z0 + z1) / 2 + .04), .002)
    if back == 'paper':
        for i in range(sash):
            a, c = u0 + i * w, u0 + (i + 1) * w
            pane(b, 'shojib', a, c, z0, z1, y + depth - .01)
            for k in range(1, 4):
                b.box(wood, (a, y + depth - .025, z0 + (z1 - z0) * k / 4 - .006), (c, y + depth - .012, z0 + (z1 - z0) * k / 4 + .006), .002)
            for k in range(1, 3):
                b.box(wood, (a + w * k / 3 - .006, y + depth - .025, z0), (a + w * k / 3 + .006, y + depth - .012, z1), .002, grain=2)
    for lo_, hi_ in (((u0 - .075, z0 - .075), (u0 + .004, z1 + .075)), ((u1 - .004, z0 - .075), (u1 + .075, z1 + .075)), ((u0, z1 - .004), (u1, z1 + .075)), ((u0, z0 - .075), (u1, z0 + .004))):
        b.box('cedar', (lo_[0], y + depth - .03, lo_[1]), (hi_[0], y + .155, hi_[1]), .006, .85)
    if back == 'cafe':                                             # (clear panes, a short curtain on its rod across the lower part)
        zm = z0 + (z1 - z0) * .36
        for q in range(2):
            hang(b, 'cloth' if grille else 'redcl', u0 + q * (u1 - u0) * .58, u0 + (u1 - u0) * (.42 + q * .58), z0 - .02, zm, y + depth + .03, .016, 5)
        b.cyl('gold', (u0 - .04, y + depth + .03, zm), (u1 + .04, y + depth + .03, zm), .006, n=8)
    if back == 'sheer':
        hang(b, 'curtain', u0 - .03, u0 + (u1 - u0) * .08, z0 - .05, z1 + .02, y + depth + .05, .030, 3); hang(b, 'curtain', u0 + (u1 - u0) * .47, u1 + .03, z0 - .05, z1 + .02, y + depth + .06, .020, 9)
        b.cyl('gold', (u0 - .08, y + depth + .055, z1 + .03), (u1 + .08, y + depth + .055, z1 + .03), .010)
    if back == 'curtain':
        for p, q in ((u0 - .03, u0 + (u1 - u0) * .36), (u1 - (u1 - u0) * .3, u1 + .03)):
            hang(b, 'curtain', p, q, z0 - .05, z1 + .02, y + depth + .05, .022, 6 * (q - p) / .3)
        b.cyl('gold', (u0 - .08, y + depth + .05, z1 + .03), (u1 + .08, y + depth + .05, z1 + .03), .010)
    if grille:
        for i in range(int((u1 - u0) / .09) + 1):
            u = u0 + (i + .5) * (u1 - u0) / (int((u1 - u0) / .09) + 1)
            b.cyl('steel', (u, y - .06, z0 - .03), (u, y - .06, z1 + .03), .006, n=8)
        for z in (z0 + .08, z1 - .08):
            b.box('steel', (u0 - .03, y - .068, z - .012), (u1 + .03, y - .060, z + .012), .002)


def backing(b, u0, u1, z0, z1, holes, y0=.014, y1=.07, mat='dark'):
    """the wall itself behind its boards: solid, open only at its windows and doors"""
    us = sorted({u0, u1, *[min(u1, max(u0, h[i])) for h in holes for i in (0, 2)]})
    zs = sorted({z0, z1, *[min(z1, max(z0, h[i])) for h in holes for i in (1, 3)]})
    for c, d in zip(zs, zs[1:]):
        run = None
        for a, e in list(zip(us, us[1:])) + [(u1, None)]:
            solid = e is not None and not any(h[0] < (a + e) / 2 < h[2] and h[1] < (c + d) / 2 < h[3] for h in holes)
            if solid:
                run = [run[0] if run else a, e]
            elif run:
                b.box(mat, (run[0], y0, c), (run[1], y1, d), 0, .7); run = None


def pane(b, mat, u0, u1, z0, z1, y, flip=False, n=5):
    us, zs = np.linspace(0, 1, n), np.linspace(0, 1, n)
    P = np.array([[(u0 + (u1 - u0) * u, y, z0 + (z1 - z0) * z) for u in us] for z in zs])
    uv = np.array([[((1 - u) if flip else u, z) for u in us] for z in zs])
    b.grid(mat, P, uv=uv, spread=0)


def hang(b, mat, u0, u1, z0, z1, y, amp, waves, thick=.004, top=.35, ph=None, warp=None, n=None, bulge=0.0, hem=False):
    """a cloth hanging: its folds open from the rod down"""
    ph = b.r.uniform(0, 6) if ph is None else ph
    n = n or max(9, int(waves * 7))
    us, zs = np.linspace(0, 1, n), np.linspace(0, 1, 9)
    P = np.zeros((9, n, 3))
    for i, z in enumerate(zs):
        k = (top + (1 - top) * (1 - z)) * (np.sqrt(np.clip(np.sin(math.pi * us), 0, 1)) if hem else 1)
        P[i, :, 0] = u0 + (u1 - u0) * us if not hem else (u0 + u1) / 2 + (u1 - u0) * (us - .5) * (1 - .085 * (1 - z) ** 2.2)
        P[i, :, 1] = y - amp * k * (np.sin(us * waves * 2 * math.pi + ph + .5 * z) + .35 * np.sin(us * waves * 4.4 * math.pi + 2 * ph)) - bulge * (1 - z) * np.sin(math.pi * us)
        P[i, :, 2] = z0 + (z1 - z0) * z + .006 * np.sin(us * 5 + ph) * (1 - z)
    if mat == 'curtain':                                          # (gathered by hand: folds of every width, the foot swinging a little)
        us2 = us + .055 * np.sin(us * 7.3 + ph) + .03 * np.sin(us * 15.1 + 2.1 * ph)
        for i, z in enumerate(zs):
            k = .45 + .75 * (1 - z)
            P[i, :, 1] = y - amp * k * (np.sin(us2 * waves * 1.55 * math.pi + ph + .9 * z) * (.75 + .45 * np.sin(us * 9 + ph)) + .2 * np.sin(us2 * waves * 4.1 * math.pi))
            P[i, :, 0] += .012 * (1 - z) * np.sin(3 * us + ph)
    fold = 1 + .34 * np.clip((y - P[:, :, 1]) / max(amp, 1e-4), -1, 1)
    b.grid(mat, P, thick=thick, col=fold)
    return P


def door(b, u0, u1, z0, z1, rails, y, flip, wood='post', mid=.83):
    """a sliding door of the front: its stiles, its rails, its lower boards, the lit paper behind the bars and its glass"""
    s = .073
    for a, c in ((u0, u0 + s), (u1 - s, u1)):
        b.box(wood, (a, y, z0), (c, y + .036, z1), .006, grain=2)
        b.box(wood, (a + s * .36, y - .004, z0 + .02), (a + s * .64, y + .002, z1 - .02), .002, .8, grain=2)   # (its moulding)
    b.box(wood, (u0 + s, y, z0), (u1 - s, y + .036, z0 + .035), .005); b.box('dark', (u0 + .01, y + .030, z0), (u1 - .01, y + .038, mid - .02), 0, .4)
    b.box(wood, (u0 + s, y, z1 - .07), (u1 - s, y + .036, z1), .005)
    b.box(wood, (u0 + s, y - .004, mid - .045), (u1 - s, y + .036, mid), .005, 1.1)
    vboards(b, wood, u0 + s, u1 - s, z0 + .035, mid - .045, .075, y + .024, .012, .62, gap=.005)
    for z in rails:
        b.box(wood, (u0 + s, y + .008, z - .009), (u1 - s, y + .026, z + .009), .002, .75)
    old, b.group = b.group, '=light_dojo_door'
    pane(b, 'shoji', u0 + s, u1 - s, mid, z1 - .07, y + .03, flip, 7)
    b.group = old


def bracket_lamp(b, u, z, y=0.0):
    b.lathe('black', [(.05, 0), (.05, .012), (.02, .02)], (u, y, z), (0, -1, 0), 16)
    b.tube('black', [(u, y - .01, z), (u, y - .16, z + .05), (u, y - .24, z + .02), (u, y - .24, z - .05)], .009, bend=.06)
    b.lathe('pipe', [(.02, .02), (.03, 0), (.115, -.055), (.118, -.062), (.11, -.056), (.03, -.006)], (u, y - .24, z - .05), (0, 0, 1), 24, False, smooth=False)
    b.ball('lamp', (u, y - .24, z - .10), .032, 12)


def ac_unit(b, u, z, y=0.0, ph=1.5):
    """an outdoor unit on its feet: louvres, the fan behind its ring, its pipes"""
    b.box('ac', (u, y - .34, z + .06), (u + .78, y - .06, z + .62), .012)
    for x in (u + .10, u + .60):
        b.box('black', (x, y - .36, z), (x + .08, y - .04, z + .06), .006)
    c = (u + .29, y - .342, z + .34)
    b.lathe('black', [(.225, 0), (.225, .006), (.0, .006)], c, (0, -1, 0), 32, False)
    for k in range(3):
        a = k * 2.094
        b.obox('ac', (c[0] + math.cos(a) * .10, c[1] - .008, c[2] + math.sin(a) * .10), (.19, .004, .085), Matrix.Rotation(-a, 3, 'Y') @ Matrix.Rotation(.18, 3, 'X'), .002, .55)
    for r in (.06, .10, .14, .18, .225):
        b.lathe('ac', [(r - .004, .016), (r - .004, .022), (r + .004, .022), (r + .004, .016)], c, (0, -1, 0), 28, False)
    for k in range(12):
        a = k * math.pi / 6
        b.beam('ac', (c[0], c[1] - .018, c[2]), (c[0] + math.cos(a) * .228, c[1] - .018, c[2] + math.sin(a) * .228), .005, .005, 0)
    b.cyl('ac', (c[0], c[1] - .014, c[2]), (c[0], c[1] - .03, c[2]), .04, n=18, bev=.006)
    for k in range(8):
        b.box('black', (u + .57, y - .343, z + .16 + k * .05), (u + .74, y - .338, z + .185 + k * .05), 0, .9)
    b.tube('cloth', [(u + .78, y - .18, z + .16), (u + .88, y - .18, z + .16), (u + .88, y - .05, z + .16), (u + .88, y - .05, z + ph), (u + .88, y + .06, z + ph)], .026, bend=.07, tint=.8)


def meter(b, u, z, y=0.0):
    b.box('dark', (u - .13, y - .025, z - .17), (u + .13, y, z + .17), .006)
    b.lathe('ac', [(.095, 0), (.095, .05), (.088, .06)], (u, y - .025, z + .03), (0, -1, 0), 24)
    b.lathe('glass', [(.088, .06), (.08, .10), (.05, .115), (0, .118)], (u, y - .025, z + .03), (0, -1, 0), 24, False)
    b.box('white', (u - .055, y - .092, z + .035), (u + .055, y - .088, z + .07), .001)
    b.text('black', '04827', (u, y - .093, z + .052), (1, 0, 0), (0, 0, 1), .028, .001, font='DejaVuSansMono.woff2')
    b.lathe('steel', [(.05, .062), (.05, .064), (0, .064)], (u, y - .025, z - .01), (0, -1, 0), 20, False)
    b.box('ac', (u - .06, y - .06, z - .15), (u + .06, y - .02, z - .075), .006)
    b.tube('pipe', [(u, y - .04, z - .15), (u, y - .04, TR + .25), (u, y + .05, TR + .25)], .016, bend=.05)
    b.tube('black', [(u - .04, y - .02, z + .17), (u - .04, y - .02, z + 1.2)], .008)


def gas(b, u, z, y=0.0):
    b.box('ac', (u - .12, y - .20, z), (u + .12, y - .03, z + .30), .018, .85)
    b.box('black', (u - .07, y - .205, z + .17), (u + .07, y - .198, z + .22), .002)
    b.text('white', '0391.6', (u, y - .2055, z + .195), (1, 0, 0), (0, 0, 1), .03, .001, font='DejaVuSansMono.woff2')
    for s in (-1, 1):
        b.tube('steel', [(u + s * .07, y - .11, z + .29), (u + s * .07, y - .11, z + .44), (u + s * .07, y - .03 if s > 0 else y - .11, z + .44 + (0 if s > 0 else .1)), (u + s * .07, y + .04 if s > 0 else y - .11, z + .44 + (0 if s > 0 else .2))], .014, bend=.05)
    b.tube('steel', [(u - .07, y - .11, z + .5), (u - .07, y - .03, z + .64), (u - .07, y + .03, z + .64)], .014, bend=.05)
    b.box('redcl', (u + .03, y - .15, z + .355), (u + .11, y - .135, z + .375), .003)


def shrub(b, c, r, n=140, mat='green'):
    for i in range(n):
        d = Vector((b.r.gauss(0, 1), b.r.gauss(0, 1), b.r.gauss(.3, 1))).normalized()
        p = Vector(c) + d * r * b.r.uniform(.55, 1.05)
        s = r * b.r.uniform(.16, .30)
        u = d.orthogonal().normalized() @ Matrix.Rotation(b.r.uniform(0, 6), 3, d)
        w = d.cross(u)
        t = b.r.uniform(.65, 1.15) * (1.0 if d.z > 0 else .7)
        P = [[p - u * s * .15, p + w * s * .0 + d * s * .1, p + u * s * .15], [p - u * s * .32 + w * s * .5 + d * .1 * s, p + w * s * .5, p + u * s * .32 + w * s * .5 + d * .1 * s],
             [p + w * s - u * s * .03 - d * s * .15, p + w * s - d * s * .15, p + w * s + u * s * .03 - d * s * .15]]
        P = np.array([[tuple(q) for q in row] for row in P])
        b.grid(mat, P, tint=t); b.grid(mat, P, tint=t * .8, flip=True)


def potted(b, x, y, z, h=.32, r=.13, bush=.24):
    b.lathe('pot', [(r * .7, 0), (r, h * .86), (r * 1.12, h * .88), (r * 1.12, h), (r * .95, h), (r * .92, h * .85)], (x, y, z), (0, 0, 1), 22)
    b.cyl('soil', (x, y, z + h * .80), (x, y, z + h * .86), r * .93, n=20)
    for k in range(5):
        a = k * 1.3
        b.cyl('post', (x, y, z + h * .85), (x + math.cos(a) * bush * .5, y + math.sin(a) * bush * .5, z + h + bush * .7), .008, .004, 6)
    shrub(b, (x, y, z + h + bush * .75), bush)


# ---------------------------------------------------------------- the front
def front(b):
    b.group = 'front'
    b.push((XF, 0, 0), rz=math.pi / 2)                          # x: the depth along the street; -y: out over the sidewalk
    # the plinth, its vents, the granite step
    b.box('conc', (D0, .0, .0), (D1, .16, .32), .01)
    for u in (4.6, 5.9):
        b.box('black', (u, -.006, .19), (u + .34, .02, .29), .003)
        for k in range(9):
            b.box('steel', (u + .02 + k * .036, -.012, .195), (u + .032 + k * .036, -.004, .285), .002, .7)
    b.box('stone', (6.86, -.23, .02), (9.03, .02, .275), .014, spread=.03, wear=1.5)
    b.skin('stone', 6.88, 9.01, .03, .255, -.2306, .05)
    b.box('stonel', (6.872, -.2318, .2635), (9.018, -.2225, .2752), .004, 1.0)
    b.box('stone', (7.55, -.02, .20), (8.98, .1, .305), .008, .9)
    # the timber frame
    sill = .32
    for a, c, y in ((D0, D0 + .12, -.03), (7.55, 7.70, -.03), (8.72, 8.765, -.012), (9.0, D1, -.03)):
        b.box('post', (a, y, .30), (c, .12, Z1), .008, grain=2, spread=.05)
    b.box('stone', (D0 - .07, -.06, .0), (D0 + .15, .14, .31), .014)
    b.box('stone', (8.97, -.055, .0), (D1 + .06, .14, .31), .014)
    b.box('post', (D0, -.045, 2.80), (D1, .12, 3.0), .01)                                  # (the beam under the upper floor)
    b.box('post', (7.70, -.02, 2.60), (8.72, .10, 2.80), .006, 1.05)                       # (the lintel over the doors)
    b.box('post', (7.70, -.01, sill - .03), (8.72, .10, .322), .004, 1.1)                  # (the doors' track)
    for y in (.012, .046):
        b.box('steel', (7.70, y, .320), (8.72, y + .006, .326), .001)
    door(b, 7.707, 8.19, .325, 2.62, (1.895, 1.53, 1.177), .0, False)
    door(b, 8.19, 8.72, .325, 2.62, (1.895, 1.53, 1.177), .0, True)
    # the sign's bay: plaster over boards, the sign hung proud of it
    b.box('plaster', (8.765, .012, .79), (9.0, .08, 2.80), .002, .92)
    b.box('post', (8.765, -.008, .74), (9.0, .06, .80), .005, .95)
    b.box('post', (8.765, -.008, .32), (9.0, .06, .37), .004, .95)
    vboards(b, 'post', 8.765, 9.0, .37, .74, .058, .03, .014, .8)
    b.box('post', (8.765, -.012, 2.66), (9.0, .06, 2.72), .005)
    b.box('signw', (8.735, -.024, 1.525), (8.972, .010, 2.625), .007, spread=0, wear=1.35, grain=2)
    for u0, u1, z0, z1 in ((8.735, 8.744, 1.525, 2.625), (8.963, 8.972, 1.525, 2.625), (8.735, 8.972, 1.525, 1.537), (8.735, 8.972, 2.613, 2.625)):
        b.box('post', (u0, -.029, z0), (u1, -.020, z1), .003, .9)
    for ch, z, s in (('心', 2.415, .30), ('源', 2.085, .285), ('流', 1.755, .285)):
        b.text('ink', ch, (8.853, -.025, z), (1, 0, 0), (0, 0, 1), s, .004, bold=.006, sx=.68)
    for z in (1.60, 2.56):
        b.ball('steel', (8.853, -.027, z), .006, 8)
    b.chips('dirt', 7.72, 8.70, .33, .37, -.0008, 24, .008, False, 1.2, .5)
    # the noren: a bamboo rod on two iron hooks, four cloths on their loops, the four letters sewn on
    rz, ry = 2.618, -.070
    b.cyl('pale', (7.60, ry, rz), (8.665, ry, rz + .003), .0135, n=14, tint=.8)
    for u in (7.625, 8.650):
        b.tube('black', [(u, .0, rz + .05), (u, ry - .004, rz + .045), (u, ry - .004, rz - .02), (u, ry + .03, rz - .022)], .005, bend=.03)
    for u in (7.80, 8.08, 8.42):
        b.lathe('pale', [(.0148, -.004), (.016, 0), (.0148, .004)], (u, ry, rz), (1, 0, 0), 14, False, .65)
    edge = (7.640, 7.882, 8.117, 8.374, 8.622)
    for i, ch in enumerate('空手道場'):
        a, c = edge[i] + .0015, edge[i + 1] - .0015
        zb = (2.090, 2.084, 2.089, 2.082)[i]
        P = hang(b, 'noren', a, c, zb, 2.560, ry + .002, .022, 1.15, .003, .35, n=27, bulge=.016, ph=(.6, 2.2, 4.1, 5.4)[i], hem=True)
        for k in (0, 1):
            u = a + (c - a) * (.16 + .68 * k)
            for q in range(2):
                b.box('noren', (u - .030, ry - .018 + q * .032, 2.550), (u + .030, ry - .015 + q * .032, rz + .003), .001, 1.1, grain=2)
            b.lathe('noren', [(.0175, -.030), (.0175, .030)], (u, ry, rz), (1, 0, 0), 14, False)
        b.box('noren', (a, ry - .017, 2.542), (c, ry + .012, 2.566), .003, 1.2)              # (the hem at the top)

        def onto(p, P=P, a=a, c=c, zb=zb):
            u = np.clip((p[:, 0] - a) / (c - a), 0, 1) * (P.shape[1] - 1)
            z = np.clip((p[:, 2] - zb) / (2.560 - zb), 0, 1) * (P.shape[0] - 1)
            i0, j0 = np.minimum(z.astype(int), P.shape[0] - 2), np.minimum(u.astype(int), P.shape[1] - 2)
            f, g = z - i0, u - j0
            Y = P[:, :, 1]
            y = (Y[i0, j0] * (1 - f) * (1 - g) + Y[i0 + 1, j0] * f * (1 - g) + Y[i0, j0 + 1] * (1 - f) * g + Y[i0 + 1, j0 + 1] * f * g)
            p = p.copy(); p[:, 1] = y - .0035 + (p[:, 1] - ry)
            return p
        b.text('letter', ch, ((a + c) / 2, ry, 2.334), (1, 0, 0), (0, 0, 1), .106, .002, bold=.010, sx=1.34, warp=onto)
    # the lit window of the hall: a lattice over paper, one leaf run back so that the hall is seen
    boards(b, 'yaki', D0 + .12, 7.55, .34, .95, .155, th=.02)
    b.box('post', (D0 + .12, -.03, .93), (7.55, .10, .99), .007)
    b.box('plaster', (D0 + .12, .02, 2.33), (7.55, .09, 2.80), .002)
    b.box('post', (D0 + .12, -.015, 2.27), (7.55, .10, 2.35), .006)
    for u in (5.78,):
        b.box('post', (u, -.02, .99), (u + .10, .10, 2.80), .006, grain=2)
    for a, c, op in ((4.02, 5.78, 0), (5.88, 7.55, 1)):
        n = int((c - a) / .062)
        for i in range(n):
            u = a + (i + .5) * (c - a) / n
            b.box('post', (u - .0125, -.018, .99), (u + .0125, .008, 2.27), .003, .95, grain=2, spread=.14)
        for z in (1.28, 1.63, 1.98):
            b.box('post', (a, .004, z - .013), (c, .02, z + .013), .003, .9)
        w = (c - a) / 2
        for i in range(2):
            s0 = a + (i if not (op and i) else .12) * w
            y = .05 + .02 * i
            pane(b, 'shojib', s0, s0 + w, .99, 2.27, y + .012, bool(i))
            for z in np.linspace(.99, 2.27, 6):
                b.box('pale', (s0, y, z - .006 if .99 < z < 2.27 else z - .02), (s0 + w, y + .010, z + .006 if .99 < z < 2.27 else z + .02), .001, .7)
            for k in range(5):
                u, h = s0 + w * k / 4, .007 if 0 < k < 4 else .018
                b.box('pale', (u - h, y - .002, .99), (u + h, y + .010, 2.27), .001, .7, grain=2)
        b.box('glass', (a, .032, .99), (c, .036, 2.27), 0)
    # what stands by the door: umbrellas in their stand, a pot, a notice board, a bell, a letter slot, a doormat
    for k in range(4):
        z = (.31, .42, .60, .72)[k]
        b.lathe('black', [(.105, 0), (.105, .012), (.097, .012), (.097, 0)], (7.16, -.13, z - .16 if k == 0 else z), (0, 0, 1), 20, False)
    for k in range(6):
        a = k * math.pi / 3
        b.cyl('black', (7.16 + math.cos(a) * .10, -.13 + math.sin(a) * .10, .15), (7.16 + math.cos(a) * .10, -.13 + math.sin(a) * .10, .73), .004, n=6)
    for k, (m, dx) in enumerate((('noren', -.03), ('redcl', .04), ('white', .0))):
        p, q = (7.16 + dx, -.13 + k * .02 - .02, .17), (7.16 + dx * 2.2, -.13 + (k - 1) * .05, .98 + k * .03)
        d = Vector(q) - Vector(p)
        b.lathe(m, [(.006, 0), (.018, d.length * .2), (.034, d.length * .7), (.012, d.length * .78), (.006, d.length * .8)], p, d, 24, smooth=True)
        b.cyl('steel', tuple(Vector(p) - d * .03), q, .0052, n=10); b.cyl('steel', tuple(Vector(p) - d * .05), p, .003, .006, n=10)
        for q_ in range(8):                                                     # (its folds, its strap)
            a_ = q_ * math.pi / 4
            e_ = d.normalized().orthogonal().normalized(); f_ = d.normalized().cross(e_)
            c_ = (e_ * math.cos(a_) + f_ * math.sin(a_))
            b.tube(m, [tuple(Vector(p) + d * .2 + c_ * .019), tuple(Vector(p) + d * .7 + c_ * .034), tuple(Vector(p) + d * .77 + c_ * .013)], .0035, 6, .7)
        b.lathe('black', [(.030, 0), (.031, .002), (.031, .022), (.030, .024)], tuple(Vector(p) + d * .5), d, 20, False)
        b.tube('post', [q, tuple(Vector(q) + Vector((0, 0, .06))), tuple(Vector(q) + Vector((.035, 0, .085))), tuple(Vector(q) + Vector((.07, 0, .05)))], .009, bend=.03)
    b.pop()
    b.push((XF, 0, 0), rz=math.pi / 2)
    b.push((0, -.20, -.95))
    b.box('cedar', (4.55, -.06, 1.36), (5.45, -.022, 2.0), .006, .8)
    b.box('green', (4.59, -.064, 1.40), (5.41, -.058, 1.96), .002, .8)
    b.box('cedar', (4.50, -.10, 2.0), (5.50, -.022, 2.025), .005, .8)
    for (u, z, w, h, m, t) in ((4.63, 1.62, .26, .31, 'paperw', '門下生\n募集'), (4.93, 1.66, .20, .27, 'paperw', '稽古\n月水金'), (5.17, 1.60, .21, .33, 'redcl', '大会'), (4.93, 1.43, .20, .19, 'paperw', '見学可'), (4.63, 1.43, .26, .15, 'pale', '休 日')):
        b.obox(m, (u + w / 2, -.067, z + h / 2), (w, .003, h), Matrix.Rotation(b.r.uniform(-.03, .03), 3, 'Y'), 0)
        b.text('white' if m == 'redcl' else 'ink', t, (u + w / 2, -.069, z + h / 2 + (.02 if h > .2 else 0)), (1, 0, 0), (0, 0, 1), .075 if '\n' in t else .062, .001, bold=.01)
        for s in (0, 1):
            b.ball('redcl' if s else 'gold', (u + .02 + s * (w - .04), -.071, z + h - .02), .007, 8)
    b.pop()
    for u in (4.60, 5.40):
        b.box('post', (u - .025, -.235, TR), (u + .025, -.195, .96), .005, grain=2); b.box('stone', (u - .07, -.30, TR), (u + .07, -.13, TR + .05), .012)
    potted(b, 6.62, -.17, TR, .27, .115, .19)
    potted(b, 4.25, -.18, TR, .24, .12, .22)
    b.box('steel', (7.60, -.036, 1.32), (7.655, -.028, 1.42), .004); b.ball('redcl', (7.627, -.037, 1.38), .010, 10)
    b.box('pipe', (7.585, -.055, 1.10), (7.67, -.03, 1.26), .008); b.box('black', (7.597, -.058, 1.21), (7.658, -.05, 1.222), .001)
    b.box('signw', (7.59, -.043, 1.52), (7.66, -.03, 1.78), .004)
    b.text('ink', '一', (7.625, -.044, 1.72), (1, 0, 0), (0, 0, 1), .05, .002); b.text('ink', '丁', (7.625, -.044, 1.65), (1, 0, 0), (0, 0, 1), .05, .002); b.text('ink', '目', (7.625, -.044, 1.58), (1, 0, 0), (0, 0, 1), .05, .002)
    bracket_lamp(b, 5.83, 2.50, -.03)
    # a lamp under the little roof, over the noren
    b.box('ac', (7.98, -.30, 2.845), (8.46, -.25, 2.885), .006)
    b.cyl('lampr', (8.0, -.275, 2.835), (8.44, -.275, 2.835), .012, n=10)
    b.pop()

    # the little tiled roof over the front, on its brackets
    b.group = 'pent'
    y0, y1 = D0 - .10, 8.92
    b.frame((-5.13, y0, 2.935), (0, 1, 0), (-math.cos(.42), 0, math.sin(.42)))
    b.box('cedar', (0, 0, -.045), (y1 - y0, .58, -.022), .003, .8)
    tiled_slope(b, 'tile', y1 - y0, .52, .25, .24, .045)
    b.box('dark', (0, -.012, -.085), (y1 - y0, .012, -.018), .004)
    b.pop()
    for u in np.linspace(D0 + .06, 8.85, 13):
        b.beam('post', (XF, u, 3.06), (-5.15, u, 2.87), .045, .055, .004)
    for u in (D0 + .06, 5.83, 7.625):
        b.beam('post', (XF + .01, u, 2.52), (-5.24, u, 2.86), .06, .06, .006)
        b.box('post', (XF, u - .04, 2.42), (XF + .06, u + .04, 2.88), .006, grain=2)
    for u in (y0 + .02, y1 - .04):
        b.prism('dark', [(-5.12, 2.93), (-5.12, 2.86), (XF + .02, 3.02), (XF + .02, 3.22)], 'xz', u, u + .025, bev=.003)
    b.box('tile', (XF + .0, y0, 3.13), (XF + .16, y1, 3.19), .012)
    b.beam('tile', (XF + .12, y0, 3.21), (XF + .12, y1, 3.21), .09, .05, .02)


# ---------------------------------------------------------------- upstairs, the ends, the back
WF = ((7.66, 4.92, 8.90, 6.05), (4.70, 4.92, 5.94, 6.05))        # the front's windows upstairs (u0, z0, u1, z1)


def upstairs(b):
    b.group = 'upper'
    b.push((XU, 0, 0), rz=math.pi / 2)
    b.box('dark', (D0, -.02, 2.98), (D1, .2, 3.24), .01)
    for u in np.linspace(D0 + .08, D1 - .1, 12):
        b.box('post', (u - .045, -.05, 3.02), (u + .045, .3, 3.14), .008)
    backing(b, D0 + .05, D1 - .05, 3.2, ZE, WF)
    boards(b, 'red', D0 + .10, D1 - .10, 3.24, ZE, .145, [(w[0] - .06, w[1] - .06, w[2] + .06, w[3] + .06) for w in WF], th=.024, lap=.027, nails=True, spread=.26)
    b.box('postn', (D1 - .13, -.085, 2.98), (D1, .10, ZE + .05), .01, grain=2)
    b.box('dark', (D0, -.085, 2.98), (D0 + .13, .10, ZE + .05), .01, grain=2)
    for w in WF:
        window(b, *[w[i] for i in (0, 2, 1, 3)], sash=2, bars=(1, 1), back='sheer', depth=.12, wood='postn')
        hz = w[3] - .28
        # its slim hood of dark sheet, seamed, on two irons; its balcony rail
        c0, c1 = w[0] - .38, w[2] + .10
        b.prism('postn', [(-.165, 6.045), (-.165, 6.115), (0, 6.175), (0, 6.10)], 'yz', c0, c1, bev=.004)
        for i in range(8):
            u = c0 + .02 + i * (c1 - c0 - .04) / 7
            b.beam('postn', (u, -.166, 6.122), (u, -.004, 6.180), .012, .016, .002, tint=1.2)
        b.box('postn', (c0 - .004, -.172, 6.038), (c1 + .004, -.160, 6.120), .003, 1.15)
        for u in (c0 + .12, c1 - .12):
            b.beam('postn', (u, -.004, 5.96), (u, -.15, 6.05), .014, .02, .002)
        z = w[1] - .12
        b.box('dark', (c0, -.30, z - .05), (c1, 0, z), .005)
        for u in np.linspace(c0 + .02, c1 - .02, 4):
            b.beam('dark', (u, 0, z - .24), (u, -.26, z - .05), .035, .035)
        for u in np.linspace(c0 + .015, c1 - .015, 15):
            b.box('dark', (u - .010, -.295, z), (u + .010, -.275, z + .40), .003, grain=2)
        for zz, h in ((z + .40, .035), (z + .06, .02)):
            b.box('dark', (c0 - .02, -.305, zz), (c1 + .02, -.265, zz + h), .005, 1.15)
        for u in (c0, c1):
            for zz in (z + .40, z + .06):
                b.box('dark', (u - .012, -.29, zz), (u + .012, 0, zz + .025), .004)
    b.box('postn', (D0 + .12, -.036, 4.22), (D1 - .12, -.006, 4.33), .006); b.box('postn', (D0 + .12, -.050, 4.33), (D1 - .12, -.004, 4.35), .003, 1.2)
    b.box('signw', (4.45, -.115, 3.52), (7.15, -.070, 4.08), .010, grain=0, wear=1.4)
    for lo, hi in (((4.41, 3.48), (7.19, 3.53)), ((4.41, 4.07), (7.19, 4.12)), ((4.41, 3.48), (4.46, 4.12)), ((7.14, 3.48), (7.19, 4.12))):
        b.box('postn', (lo[0], -.130, lo[1]), (hi[0], -.066, hi[1]), .006)
    for i, q in enumerate('心源流空手道'):
        b.text('ink', q, (4.78 + i * .408, -.116, 3.80), (1, 0, 0), (0, 0, 1), .40, .008, bold=.012)
    for u in (4.9, 5.8, 6.7):
        b.box('black', (u - .02, -.07, 3.60), (u + .02, 0, 3.64), .003); b.box('black', (u - .02, -.07, 3.96), (u + .02, 0, 4.00), .003)
    for u in (5.15, 6.45):
        bracket_lamp(b, u, 4.27, -.036)
    for w in WF:
        for u in np.linspace(w[0] - .20, w[2] + .08, 4):
            b.chips('rustm', u - .03, u + .03, w[1] - .95, w[1] - .36, -.0405, 7, .007, False, 9.0)
    pot_u = WF[1][0] + .3
    potted(b, pot_u, -.15, WF[1][1] - .12, .13, .065, .10); potted(b, pot_u + .3, -.15, WF[1][1] - .12, .12, .06, .08)
    b.pop()

    # the end walls: the far one toward the sweet shop, the near one with the hall open on its veranda
    for end in ('far', 'near'):
        b.group = end
        if end == 'far':
            b.push((0, D1, 0), rz=math.pi)
            u0, u1, U1 = -XF, -XK, -XU
            holes = [(7.2, 1.45, 8.1, 2.05), (10.35, 1.1, 11.20, 2.1), (7.0, 4.7, 8.2, 5.9), (9.6, 4.9, 10.4, 5.7)]
        else:
            b.push((0, D0, 0), rz=0)
            u0, u1, U1 = XK, XF, XU
            holes = [(-9.80, .42, -6.20, 2.42), (-10.4, 4.6, -8.6, 5.95), (-7.2, 4.9, -6.4, 5.7)]
        b.box('conc', (u0, 0, 0), (u1, .16, .34), .01)
        g = [(h[0] - .06, h[1] - .06, h[2] + .06, h[3] + .06) for h in holes]
        boards(b, 'yaki', u0, u1, .34, 2.98, .18, g, th=.024, lap=.024, nails=True, spread=.26)
        b.box('dark', (min(u0, -XU) if end == 'far' else u0, -.045, 2.94), (u1 if end == 'far' else XU, .05, 3.10), .008)
        a0, a1 = (-XU, u1) if end == 'far' else (u0, XU)
        backing(b, u0 + .02, u1 - .02, .34, 2.98, holes); backing(b, a0 + .02, a1 - .02, 2.98, ZE, holes)
        boards(b, 'red' if end == 'near' else 'yaki', a0, a1, 3.10, ZE, .16, g, th=.024, lap=.027, nails=True, spread=.26)
        hw = (XE - XR) * 1.0

        def gable(z, end=end):
            half = max(0, (ZR - .16 - z) / math.tan(PITCH))
            p, q = max(XK, XR - half), min(XU, XR + half)
            return (p, q) if end == 'near' else (-q, -p)
        boards(b, 'red' if end == 'near' else 'yaki', 0, 0, ZE, ZR - .18, .16, th=.024, lap=.027, top=gable)
        c = XR if end == 'near' else -XR
        b.box('dark', (c - .36, -.06, ZR - .95), (c + .36, .02, ZR - .55), .008)
        for k in range(9):
            b.obox('dark', (c, -.07, ZR - .91 + k * .04), (.64, .035, .008), Matrix.Rotation(-.6, 3, 'X'), .002, 1.2)
        for u in ((u0 + .06, u1 - .06) if end == 'near' else (u0 + .06, u1 - .06)):
            b.box('dark', (u - .06, -.05, .30), (u + .06, .05, 2.98), .008, grain=2)
        for u in ((u0 + .06,) if end == 'near' else (u1 - .06,)):
            b.box('dark', (u - .06, -.05, 2.98), (u + .06, .05, ZE), .008, grain=2)
        if end == 'far':
            window(b, *[holes[0][i] for i in (0, 2, 1, 3)], back='paper', grille=True)
            window(b, *[holes[1][i] for i in (0, 2, 1, 3)], back='cafe', bars=(1, 1))
            window(b, *[holes[2][i] for i in (0, 2, 1, 3)], back='curtain')
            window(b, *[holes[3][i] for i in (0, 2, 1, 3)], back='paper', bars=(1, 0))
            meter(b, 6.25, 1.75, -.03)
            b.tube('pipe', [(8.75, -.07, .16), (8.75, -.07, 6.32)], .035, n=12)
            b.lathe('steel', [(.040, 0), (.052, .01), (.052, .05), (.036, .06), (.036, .09), (.085, .10), (.088, .11), (.0, .17)], (8.75, -.07, 6.30), (0, 0, 1), 20)
            for z in (.7, 2.2, 3.7, 5.2):
                b.box('steel', (8.70, -.085, z), (8.80, -.02, z + .025), .003)
            extras_far(b)
            b.box('dark', (5.6, -.050, 4.50), (u1 - .1, -.008, 4.58), .006)
            for a_, c_, z_, e_ in ((6.55, 7.15, 3.42, 3.98), (10.2, 11.1, 3.72, 4.30)):                # (two patches of sheet over tired boards)
                nx_ = 60
                b.grid('tinp', np.array([[(a_ + (c_ - a_) * q_ / nx_, -.053 - .007 * math.sin((c_ - a_) / .038 * 2 * math.pi * q_ / nx_), zz_) for q_ in range(nx_ + 1)] for zz_ in np.linspace(z_, e_, 5)]), thick=.003, col=np.array([[.9 + .25 * math.sin((c_ - a_) / .038 * 2 * math.pi * q_ / nx_ + 1)] * 5 for q_ in range(nx_ + 1)]).T)
                b.box('yaki', (a_ - .03, -.064, e_ - .035), (c_ + .03, -.044, e_ + .03), .004, 1.1)
                for q_ in np.linspace(a_ + .03, c_ - .03, 5):
                    for r_ in (z_ + .03, e_ - .03):
                        b.lathe('rustm', [(.007, 0), (.006, .004), (0, .005)], (q_, -.060, r_), (0, -1, 0), 8)
                b.chips('rustm', a_, c_, z_, e_, -.0612, 20, .010, True, 2.4, .5); b.chips('rustm', a_ + .03, c_ - .03, z_ - .22, z_, -.040, 9, .008, False, 7.0)
        else:
            veranda(b, holes[0])
            window(b, *[holes[1][i] for i in (0, 2, 1, 3)], back='curtain')
            window(b, *[holes[2][i] for i in (0, 2, 1, 3)], back='paper', bars=(1, 0))
            b.box('dark', (u0 + .1, -.050, 4.06), (XU - .1, -.008, 4.15), .006)
            vent(b, -7.0, 3.55, -.02, .22); insulators(b, -11.0, 5.9, -.02)
        b.pop()

    b.group = 'back'
    for y_ in (D0, D1):
        q = 1 if y_ == D0 else -1
        b.box('stone', (XK - .09, y_ - q * .09, 0), (XK + .16, y_ + q * .16, .315), .014)
        b.box('dark', (XK - .062, y_ - q * .062, .31), (XK + .10, y_ + q * .10, ZE), .010, grain=2)
        b.box('dark', (XK - .070, y_ - q * .070, 2.93), (XK + .12, y_ + q * .12, 3.11), .008)
    b.push((XK, 0, 0), rz=-math.pi / 2)
    u0, u1 = -D1, -D0
    holes = [(-8.55, .36, -7.75, 2.32), (-7.1, 1.15, -6.0, 2.05), (-5.3, 1.6, -4.7, 2.15), (-8.75, 4.75, -7.55, 5.9), (-6.0, 4.75, -4.7, 5.9)]
    g = [(h[0] - .06, h[1] - .06, h[2] + .06, h[3] + .06) for h in holes]
    b.box('conc', (u0, 0, 0), (u1, .16, .34), .01)
    boards(b, 'yaki', u0 + .1, u1 - .1, .34, 2.95, .18, g, th=.024, lap=.024, nails=True, spread=.26)
    b.box('dark', (u0, -.05, 2.95), (u1, .05, 3.10), .008)
    backing(b, u0 + .05, u1 - .05, .34, ZE, holes)
    boards(b, 'red', u0 + .1, u1 - .1, 3.10, ZE, .16, g, th=.024, lap=.027, nails=True, spread=.26)
    for u in (u0 + .06, u1 - .06):
        b.box('dark', (u - .06, -.055, .30), (u + .06, .05, ZE), .008, grain=2)
    # the kitchen door under its tin awning, two steps
    h = holes[0]
    for a, c in ((h[0] - .06, h[0]), (h[2], h[2] + .06)):
        b.box('post', (a, -.04, .33), (c, .1, 2.38), .006, grain=2)
    b.box('post', (h[0] - .08, -.05, 2.32), (h[2] + .08, .1, 2.40), .006)
    for a, c in ((h[0] - .09, h[0] + .004), (h[2] - .004, h[2] + .09)):
        b.box('cedar', (a, .07, .38), (c, .125, 2.319), .006, .85, grain=2); b.box('cedar', (a if a < h[0] else h[2] - .004, .02, .38), (h[0] + .004 if a < h[0] else c, .08, 2.319), 0, .7, grain=2)
    b.box('cedar', (h[0] - .09, .02, 2.32), (h[2] + .09, .125, 2.41), .006, .85)
    vboards(b, 'bluep', h[0], h[2], .36, 1.25, .13, .03, .02)
    b.box('bluep', (h[0], -.004, 1.22), (h[2], .03, 1.32), .005); b.box('bluep', (h[0], -.004, 2.24), (h[2], .03, 2.32), .005)
    for a in (h[0], h[2] - .09, (h[0] + h[2]) / 2 - .02):
        b.box('bluep', (a, -.004, 1.32), (a + (.09 if a != (h[0] + h[2]) / 2 - .02 else .04), .03, 2.24), .005, grain=2)
    pane(b, 'shojib', h[0] + .05, h[2] - .05, 1.30, 2.26, .02)
    b.lathe('steel', [(.022, 0), (.022, .01), (.010, .016), (.010, .04), (.026, .05), (.028, .065), (.018, .078)], (h[2] - .06, -.004, 1.20), (0, -1, 0), 16)
    b.box('conc', (h[0] - .15, -.42, .0), (h[2] + .15, 0, .22), .012); b.box('conc', (h[0] - .15, -.75, .0), (h[2] + .15, -.42, .12), .012)
    b.frame((h[0] - .25, -.72, 2.50), (1, 0, 0), (0, math.cos(.3), math.sin(.3)))
    n = 28
    P = np.array([[((h[2] - h[0] + .5) * i / n, y, .012 * math.cos(i * math.pi / 1.0)) for i in range(n + 1)] for y in (0, .76)])
    b.grid('bluep', P, thick=.004)
    b.pop()
    for u in (h[0] - .15, h[2] + .15):
        b.beam('dark', (u, 0, 2.38), (u, -.62, 2.50), .035, .045); b.beam('dark', (u, 0, 2.68), (u, -.70, 2.485), .035, .035)
    bracket_lamp(b, h[0] - .22, 2.15, -.02)
    window(b, *[holes[1][i] for i in (0, 2, 1, 3)], back='cafe', grille=True)
    window(b, *[holes[2][i] for i in (0, 2, 1, 3)], back='cafe', bars=(1, 0))
    window(b, *[holes[3][i] for i in (0, 2, 1, 3)], back='curtain')
    window(b, *[holes[4][i] for i in (0, 2, 1, 3)], back='curtain')
    gas(b, -4.30, 1.50, -.02)
    b.box('conc', (-6.95, -.42, .0), (-5.95, 0, .16), .01)
    ac_unit(b, -6.85, .16, .0)
    # the water heater, its pipes, the kitchen's hood, a gas bottle, crates, a broom, the laundry pole upstairs
    b.box('ac', (-5.72, -.24, 1.15), (-5.38, -.02, 1.72), .012, .92)
    b.box('black', (-5.64, -.245, 1.56), (-5.46, -.235, 1.62), .002)
    for k in range(4):
        b.box('black', (-5.64, -.246, 1.24 + k * .022), (-5.46, -.238, 1.25 + k * .022), 0)
    for k, m in enumerate(('copper', 'steel', 'steel')):
        b.tube(m, [(-5.64 + k * .09, -.13, 1.15), (-5.64 + k * .09, -.13, .55 + k * .06), (-5.64 + k * .09, .03, .55 + k * .06)], .012, bend=.04)
    b.box('steel', (-5.36, -.20, 2.32), (-4.96, 0, 2.62), .01)
    b.frame((-5.36, -.20, 2.32), (1, 0, 0), (0, 0, 1))
    for k in range(5):
        b.box('steel', (.03, .03 + k * .05, .0), (.37, .055 + k * .05, .02), .002, .7)
    b.pop()
    b.lathe('ac', [(.15, 0), (.155, .03), (.155, .75), (.13, .86), (.07, .90), (.07, .96), (.085, .97), (.085, 1.05)], (-4.35, -.24, .15), (0, 0, 1), 24, smooth=False)
    b.tube('black', [(-4.35, -.24, 1.18), (-4.35, -.10, 1.32), (-4.35, .03, 1.32)], .012, bend=.05)
    b.box('steel', (-4.53, -.14, .60), (-4.17, -.115, .63), .002)
    for j in range(3):
        crate(b, (-5.25 + b.r.uniform(-.02, .02), -.40, .15 + j * .30), ('redcl', 'pipe', 'redcl')[j])
    b.cyl('pale', (-8.80, -.10, .17), (-8.86, -.04, 1.5), .012, n=10)
    b.obox('pale', (-8.80, -.11, .27), (.22, .05, .22), None, .02, .8)
    for i in (0, 1):
        b.cyl('steel', (-6.2 + i * 1.7, 0, 5.95 + .15), (-6.2 + i * 1.7, -.5, 6.18), .012)
    b.cyl('steel', (-6.45, -.46, 6.18), (-4.25, -.46, 6.18), .014)
    for k, (m, w) in enumerate((('cloth', .5), ('cloth', .45), ('noren', .3), ('cloth', .4))):
        u = -6.05 + k * .47
        hang(b, m, u, u + w * .8, 5.35 + .1 * (k % 2), 6.18, -.46, .034, 1.9, .004, .18, n=21)
        for q in (.04, w * .8 - .04):
            b.box('pale', (u + q - .006, -.475, 6.135), (u + q + .006, -.445, 6.205), .002)
    b.tube('pipe', [(-7.28, -.56, 6.86), (-7.28, -.56, 6.72), (-7.28, -.07, 6.42), (-7.28, -.07, .16)], .035, n=12, bend=.08)
    for z in (.7, 2.2, 3.7, 5.2):
        b.box('steel', (-7.33, -.085, z), (-7.23, -.02, z + .025), .003)
    ac_unit(b, -8.9, 3.30, -.12, .8)
    extras_back(b)
    for u in (-8.8, -8.25):
        b.beam('steel', (u, 0, 3.28), (u, -.48, 3.28), .03, .03); b.beam('steel', (u, 0, 3.02), (u, -.42, 3.27), .025, .025)
    b.pop()


def vent(b, u, z, y=0.0, w=.26):
    """a hooded vent on a wall"""
    b.box('steel', (u - w / 2, y - .02, z - w / 2), (u + w / 2, y, z + w / 2), .004)
    for k in range(5):
        b.obox('steel', (u, y - .035, z - w * .36 + k * w * .16), (w * .82, .04, .006), Matrix.Rotation(-.6, 3, 'X'), .001, .85)
    b.prism('steel', [(y, z + w * .62), (y - .16, z + w * .45), (y - .16, z + w * .38), (y, z + w * .5)], 'yz', u - w * .55, u + w * .55, bev=.003)


def insulators(b, u, z, y=0.0):
    """where the street's wires come to the house"""
    b.box('steel', (u - .30, y - .10, z), (u + .30, y - .05, z + .05), .004)
    for s in (-.2, 0, .2):
        b.lathe('white', [(.018, 0), (.034, .01), (.034, .03), (.02, .04), (.034, .05), (.034, .07), (.016, .085)], (u + s, y - .075, z + .05), (0, 0, 1), 14)
        b.tube('black', [(u + s, y - .075, z + .10), (u + s * .5, y - .07, z - .10), (u + .02 * s, y - .04, z - .45), (u, y - .04, 2.0 if z > 3 else z - 1)], .007, 6, bend=.08)


def extras_far(b):
    ac_unit(b, 8.95, 3.34, -.02, .9)
    for u in (9.05, 9.62):
        b.beam('steel', (u, 0, 3.32), (u, -.40, 3.32), .03, .03); b.beam('steel', (u, 0, 3.05), (u, -.34, 3.31), .025, .025)
    b.chips('rustm', 8.96, 9.72, 3.41, 3.95, -.3605, 26, .011, True, 1.6, .35)
    for z in (4.15, 4.28):                                                              # (the cables that run along the wall)
        b.tube('black', [(5.55, -.035, z + .05), (6.3, -.035, z), (8.0, -.035, z + .01), (8.72, -.035, z), (8.72, -.035, 5.6), (11.4, -.035, 5.62)], .007, 6, bend=.06)
    for u in (6.2, 7.4, 8.4, 9.6, 10.8):
        z = 4.20 if u < 8.5 else 5.60
        b.box('steel', (u - .012, -.046, z - .05), (u + .012, -.02, z + .10), .002)
    bracket_lamp(b, 7.0, 2.62, -.02)
    vent(b, 9.0, 2.55, -.02); vent(b, 10.75, 5.4, -.02, .22)
    insulators(b, 6.25, 5.7, -.02)
    b.tube('steel', [(10.9, -.06, .2), (10.9, -.06, 2.5), (10.9, .05, 2.5)], .014, bend=.05)
    b.tube('black', [(5.6, -.03, 2.86), (8.6, -.03, 2.86), (8.6, -.03, 1.2)], .008, 6, bend=.05)
    b.box('ac', (8.52, -.09, .98), (8.68, -.02, 1.22), .008); b.box('black', (8.55, -.094, 1.07), (8.65, -.088, 1.09), .001)
    # a rain barrel, a leaning ladder, firewood, a hose on its hook
    b.lathe('bluep', [(.24, 0), (.27, .06), (.28, .4), (.28, .42), (.27, .44), (.265, .78), (.285, .80), (.285, .83), (.25, .83)], (8.35, -.36, .15), (0, 0, 1), 28, tint=.9)
    b.lathe('dark', [(.27, 0), (.27, .02)], (8.35, -.36, .98), (0, 0, 1), 28); b.box('dark', (8.20, -.40, 1.0), (8.50, -.32, 1.03), .006)
    for s in (0, .38):
        b.beam('pale', (9.02 + s * .8, -.62, .15), (9.02 + s * .8, -.05, 2.35), .035, .06, tint=.75)
    for k in range(7):
        z = .42 + k * .3
        b.cyl('pale', (9.02, -.62 + .57 * (z - .15) / 2.35, z), (9.324, -.62 + .57 * (z - .15) / 2.35, z), .014, n=10, tint=.7)
    for r in range(5):
        for k in range(9 - r % 2):
            b.cyl(b.r.choice(['cedar', 'dark', 'post']), (10.05 + r % 2 * .055 + k * .115, -.44, .21 + r * .10), (10.05 + r % 2 * .055 + k * .115, -.04, .21 + r * .10), b.r.uniform(.046, .056), n=9, tint=b.r.uniform(.7, 1))
    b.box('steel', (6.75, -.10, 1.0), (6.95, -.02, 1.03), .004)
    for k in range(4):
        b.lathe('green', [(.15 + .012 * (k % 2) + .013, 0), (.15 + .012 * (k % 2), .013), (.15 + .012 * (k % 2) - .013, 0), (.15 + .012 * (k % 2), -.013), (.15 + .012 * (k % 2) + .013, 0)], (6.85, -.045 - .024 * k, .88), (0, -1, 0), 26, False, smooth=True)


def extras_back(b):
    b.tube('steel', [(-4.56, -.02, .92), (-4.53, -.30, .90), (-4.35, -.405, .89), (-4.17, -.30, .90), (-4.14, -.02, .92)], .006, 6, bend=.10)
    c_ = (-4.35, -.24)                                                                  # (the gas bottle's collar, valve, hose)
    b.lathe('ac', [(.085, 1.06), (.095, 1.07), (.095, 1.20), (.088, 1.20)], (c_[0], c_[1], .12), (0, 0, 1), 20, False, a0=.5, a1=5.6)
    b.cyl('gold', (*c_, 1.17), (*c_, 1.25), .016, n=10); b.cyl('gold', (c_[0], c_[1], 1.21), (c_[0] + .05, c_[1], 1.21), .010, n=8)
    b.lathe('green', [(.030, 0), (.034, .006), (.030, .014)], (*c_, 1.25), (0, 0, 1), 8)
    b.tube('steel', [(-5.91, -.45, .55), (-5.90, -.52, .78), (-5.70, -.56, .84), (-5.50, -.52, .78), (-5.49, -.45, .55)], .005, 6, bend=.05)
    for k in range(16):
        b.cyl('pale', (-8.89 + k * .012, -.115 + .01 * (k % 3), .17), (-8.865 + k * .009, -.105, .29), .004, .003, 5, tint=b.r.uniform(.6, 1))
    for u, z in ((-6.85, .16), (-8.9, 3.30)):
        y_ = 0 if u > -7 else -.12
        b.chips('rustm', u + .01, u + .77, z + .07, z + .61, y_ - .3405, 34, .011, True, 1.6, .35)
        b.box('white', (u + .58, y_ - .3425, z + .565), (u + .74, y_ - .3400, z + .605), .001); b.text('noren', '冷暖房', (u + .66, y_ - .343, z + .585), (1, 0, 0), (0, 0, 1), .028, .0006)
    b.chips('rustm', -5.715, -5.385, 1.155, 1.715, -.2406, 26, .009, True, 1.8, .35); b.chips('rustm', -5.66, -5.44, 1.16, 1.24, -.2468, 12, .006, True, 2.0)
    b.chips('rustm', -4.415, -4.185, 1.52, 1.78, -.2206, 12, .007)
    for z in (.30, .55, .93):
        b.lathe('steel' if z > .9 else 'rustm', [(.1555, 0), (.157, .003), (.157, .010 if z < .9 else .03), (.1555, .013 if z < .9 else .033)], (-4.35, -.24, z if z < .9 else .86), (0, 0, 1), 24, False)
    b.box('redcl', (-4.42, -.3985, .62), (-4.28, -.385, .78), .002); b.text('white', 'LP\nガス', (-4.35, -.3995, .70), (1, 0, 0), (0, 0, 1), .058, .001, bold=.02)
    b.chips('dirt', -8.50, -7.80, .38, .80, .0072, 24, .012, False, 1.6, .5); b.chips('bare', -8.50, -7.80, .38, 1.22, .0070, 20, .010)
    vent(b, -5.5, 2.62, -.02, .2); vent(b, -6.6, 4.1, -.02)
    insulators(b, -4.35, 6.1, -.02)
    b.tube('steel', [(-6.9, -.05, .2), (-6.9, -.05, 2.75), (-4.2, -.05, 2.75)], .012, bend=.05)
    b.box('ac', (-7.72, -.10, 1.55), (-7.46, -.02, 1.95), .008, .9); b.box('black', (-7.70, -.105, 1.62), (-7.48, -.098, 1.64), .001)
    b.lathe('bluep', [(.17, 0), (.21, .40), (.225, .41), (.225, .44), (.2, .44)], (-6.0 + .30, -.45, .15), (0, 0, 1), 24)
    b.lathe('bluep', [(.23, 0), (.23, .03), (.20, .06), (.05, .08), (.04, .11), (.0, .11)], (-6.0 + .30, -.45, .59), (0, 0, 1), 24)


def crate(b, o, mat, w=.42, d=.30, h=.28):
    b.push(o)
    for z, hh in ((0, .05), (.11, .03), (.20, .03), (h - .04, .04)):
        b.box(mat, (0, 0, z), (w, .012, z + hh), .003); b.box(mat, (0, d - .012, z), (w, d, z + hh), .003)
        b.box(mat, (0, 0, z), (.012, d, z + hh), .003); b.box(mat, (w - .012, 0, z), (w, d, z + hh), .003)
    for u in np.linspace(0, w - .03, 5):
        for y in (0.002, d - .012):
            b.box(mat, (u, y, 0), (u + .03, y + .010, h), .003)
    b.box(mat, (0, 0, 0), (w, d, .01), .002)
    b.pop()


def veranda(b, h):
    """the near side: the hall's sliding glass doors run open, and the plank veranda before them"""
    u0, z0, u1, z1 = h
    for a, c in ((u0 - .09, u0), (u1, u1 + .09)):
        b.box('post', (a, -.05, .30), (c, .12, 2.6), .008, grain=2)
    b.box('post', (u0 - .12, -.06, z1), (u1 + .12, .12, z1 + .14), .008)
    b.box('post', (u0 - .09, -.05, z0 - .10), (u1 + .09, .12, z0), .006)
    w = (u1 - u0) / 4
    for i, s in enumerate((0, .12, 2.88, 3)):
        a = u0 + s * w
        y = .015 if i in (1, 2) else .055
        for p, q in ((a, a + .055), (a + w - .055, a + w)):
            b.box('post', (p, y, z0), (q, y + .032, z1), .004, 1.1, grain=2)
        for p, q in ((z0, z0 + .09), (z1 - .06, z1), (z0 + .62, z0 + .67), (z0 + 1.3, z0 + 1.32)):
            b.box('post', (a + .055, y, p), (a + w - .055, y + .032, q), .004, 1.1)
        b.box('post', (a + w / 2 - .01, y + .004, z0 + .67), (a + w / 2 + .01, y + .028, z1 - .06), .002, 1.1, grain=2)
        vboards(b, 'post', a + .055, a + w - .055, z0 + .09, z0 + .62, .09, y + .024, .012)
        b.box('glass', (a + .055, y + .014, z0 + .67), (a + w - .055, y + .018, z1 - .06), 0)
    n = 6
    for k in range(n):
        for e, f in ((u0 - .25, (u0 + u1) / 2 - .3), ((u0 + u1) / 2 - .297, u1 + .25)):
            b.box('cedar', (e, -.14 - (k + 1) * .125, .42), (f, -.14 - k * .125 - .004, .452), .005, .82)
    b.box('post', (u0 - .22, -.86, .33), (u1 + .22, -.80, .42), .006)
    b.box('post', (u0 - .22, -.24, .33), (u1 + .22, -.18, .42), .006)
    for u in np.linspace(u0 - .15, u1 + .15, 4):
        b.box('post', (u - .045, -.88, .17), (u + .045, -.79, .33), .006, grain=2)
        b.box('stone', (u - .10, -.94, .0), (u + .10, -.73, .17), .02)
        b.box('post', (u - .045, -.86, .45), (u + .045, -.78, 2.62), .007, grain=2)
    b.obox('stone', (u0 + 1.9, -1.15, .10), (.85, .36, .20), None, .05)
    for k in (-1, 1):                                                                   # (two pairs of sandals on the stone)
        for j in range(2):
            c = (u0 + 1.9 + k * .20 + j * .10, -1.13, .205)
            b.obox('pale', c, (.075, .22, .016), None, .006, .8)
            b.tube('redcl' if k > 0 else 'black', [(c[0] - .03, c[1], c[2] + .008), (c[0], c[1] + .06, c[2] + .034), (c[0] + .03, c[1], c[2] + .008)], .006, bend=.02)
    # its own roof
    L = u1 - u0 + .8
    b.frame((u0 - .4, -1.10, 2.62), (1, 0, 0), (0, math.cos(.30), math.sin(.30)))
    b.box('cedar', (0, 0, -.045), (L, 1.12, -.022), .003, .85)
    tiled_slope(b, 'tile', L, 1.08, .26, .25, .045)
    b.pop()
    b.box('dark', (u0 - .4, -1.115, 2.54), (u1 + .4, -1.09, 2.63), .005)
    b.box('post', (u0 - .3, -.87, 2.55), (u1 + .3, -.77, 2.66), .007)
    for u in np.linspace(u0 - .34, u1 + .34, 13):
        b.beam('post', (u, 0, 2.895), (u, -1.08, 2.562), .04, .05)
    b.box('tile', (u0 - .4, -.10, 2.94), (u1 + .4, 0, 3.0), .012)
    # a wind bell, a washing pole of belts, a striking post in the yard
    b.tube('white', [(u0 + .6, -.82, 2.55), (u0 + .6, -.82, 2.42)], .002, n=5)
    b.lathe('glass', [(.045, 0), (.05, .03), (.035, .07), (.004, .085)], (u0 + .6, -.82, 2.33), (0, 0, 1), 18, False)
    b.box('redcl', (u0 + .58, -.821, 2.14), (u0 + .62, -.819, 2.28), 0)


ZR = ZT + (XE - XR) * math.tan(PITCH)


def roof(b):
    b.group = 'roof'
    y0, y1 = 3.62, 9.24
    c, s = math.cos(PITCH), math.sin(PITCH)
    run = (XE - XR) / c - .10
    for side in (1, -1):
        xe = XE if side > 0 else 2 * XR - XE
        o = (xe, y0 if side > 0 else y1, ZT - .06)
        b.frame(o, (0, side, 0), (-side * c, 0, s))
        b.box('cedar', (.02, .0, -.052), (y1 - y0 - .02, run + .08, -.024), .003, .55)
        tiled_slope(b, 'tile', y1 - y0, run, .268, .262, .055)
        # the verge tiles down both ends, the snow guards
        for k in range(int(run / .262)):
            for u in (-.02, y1 - y0 - .04):
                b.box('tile', (u, k * .262, -.06), (u + .06, k * .262 + .27, .075), .012, b.r.uniform(.9, 1.1))
        for i in range(10):
            u = .4 + i * (y1 - y0 - .8) / 9
            b.tube('black', [(u, .62, .03), (u, .60, .10), (u, .50, .06)], .006, bend=.03)
        # rafters, fascia, bargeboards
        for i in range(17):
            u = .10 + i * (y1 - y0 - .20) / 16
            b.box('dark', (u - .026, .03, -.115), (u + .026, 1.15 if .3 < u < y1 - y0 - .3 else run, -.052), .005, .9)
        b.box('dark', (0, -.005, -.13), (y1 - y0, .022, -.022), .005, .95)
        for u in (0, y1 - y0 - .035):
            b.box('dark', (u, -.01, -.22), (u + .035, run + .06, -.022), .006, 1.05)
        # the gutter: a half-round of copper on its irons
        gy, gz = -.075, -.085
        b.pop()
        gx, gzz = xe + side * .062, ZT - .115
        an = np.linspace(math.pi, 2 * math.pi, 9)
        for r, fl in ((.055, False), (.051, True)):
            P = np.array([[(gx + r * math.cos(a), y, gzz + r * math.sin(a)) for a in an] for y in np.linspace(y0 - .05, y1 + .02, 12)])
            b.grid('pipe' if side > 0 else 'copper', P, flip=not fl)
        for y in (y0 - .05, y1 + .02):
            b.prism('pipe' if side > 0 else 'copper', [(gx + .055 * math.cos(a), gzz + .055 * math.sin(a)) for a in an], 'xz', y - .003, y + .003)
        for y in np.linspace(y0 + .2, y1 - .2, 9):
            b.tube('black', [(gx + side * .058, y, gzz), (gx, y, gzz - .058), (gx - side * .058, y, gzz), (gx - side * .06, y, gzz + .05)], .005, bend=.03, n=6)
    # the ridge: three courses, the round caps, an ogre tile at each end
    for k, (w, h) in enumerate(((.30, .05), (.25, .045), (.21, .045))):
        z = ZR - .035 + k * .05
        n = 14
        for i in range(n):
            a = y0 + .03 + i * (y1 - y0 - .06) / n
            b.box('tile', (XR - w / 2, a + .002, z), (XR + w / 2, a + (y1 - y0 - .06) / n, z + h), .009, b.r.uniform(.88, 1.1))
    n = 20
    for i in range(n):
        a = y0 + .02 + i * (y1 - y0 - .04) / n
        L = (y1 - y0 - .04) / n
        b.lathe('tile', [(.098, 0), (.098, L * .15), (.088, L * .16), (.088, L)], (XR, a, ZR + .115), (0, 1, 0), 12, False, b.r.uniform(.92, 1.1), a0=0, a1=2 * math.pi)
    for y, s in ((y0, -1), (y1, 1)):
        b.push((XR, y, ZR + .06), rz=0 if s < 0 else math.pi)
        pts = [(-.30, -.16), (-.26, .0), (-.20, .06), (-.21, .16), (-.12, .20), (-.08, .32), (0, .36), (.08, .32), (.12, .20), (.21, .16), (.20, .06), (.26, .0), (.30, -.16), (.12, -.12), (0, -.05), (-.12, -.12)]
        b.prism('tile', pts, 'xz', -.05, .03, bev=.012)
        b.lathe('tile', [(.085, 0), (.085, .02), (.066, .022), (.06, .012), (.0, .014)], (0, -.05, .13), (0, -1, 0), 20, False, 1.1)
        b.text('tile', '心', (0, -.062, .13), (1, 0, 0), (0, 0, 1), .085, .012, bold=.02, tint=1.3)
        # the gable's pendant
        b.prism('dark', [(-.09, -.28), (.09, -.28), (.10, -.44), (.05, -.52), (0, -.62), (-.05, -.52), (-.10, -.44)], 'xz', -.03, .015, bev=.008)
        b.pop()
    # an aerial on the ridge, its stays; a dish
    b.group = 'aerial'
    q = (XR - .2, 5.0)
    b.cyl('steel', (*q, ZR), (*q, ZR + 1.9), .016, n=10); b.cyl('steel', (q[0], q[1] - .6, ZR + 1.75), (q[0], q[1] + .6, ZR + 1.75), .011, n=8)
    for k in range(9):
        w = .17 + .02 * k
        b.cyl('steel', (q[0] - w, q[1] - .55 + k * .135, ZR + 1.765), (q[0] + w, q[1] - .55 + k * .135, ZR + 1.765), .005, n=6)
    for k in range(3):
        a = k * 2.094 + .5
        e = (q[0] + 1.1 * math.cos(a), q[1] + 1.1 * math.sin(a))
        b.tube('steel', [(*q, ZR + 1.2), (*e, ZR - abs(e[0] - XR) * math.tan(PITCH) + .05)], .003, 5)
    b.tube('black', [(q[0], q[1], ZR + 1.7), (q[0] + .02, q[1], ZR + .1), (q[0] - .25, q[1] + .1, ZR - .02), (q[0] - 1.6, q[1] + .3, ZR - .66)], .006, 5, bend=.05)
    # the painted downpipe: the box under the eave's end, the copper arm back to the wall, then down the corner to the walk
    px, py = -5.30, 9.02
    b.group = 'pipe'
    b.box('copper', (XE + .02, 9.13, ZT - .245), (XE + .09, 9.21, ZT - .155), .006)
    b.tube('copper', [(XE + .055, 9.17, ZT - .235), (px + .07, 9.11, ZT - .40), (px, py + .02, ZT - .46), (px, py + .02, ZT - .85)], .019, 12, bend=.04)
    b.tube('copper', [(px, py + .02, ZT - .80), (px, py + .02, ZT - 1.25)], .021, 12)
    b.tube('pipe', [(px, py, ZT - 1.2), (px, py, .15)], .034, 14)
    b.lathe('steel', [(.030, 0), (.044, .006), (.046, .050), (.040, .060), (.024, .075)], (px, py + .01, ZT - 1.245), (0, 0, 1), 18, False, .7)        # (the joint: copper above, painted iron below)
    for z in (5.4, 4.2, 3.2, 1.9, .8):
        b.lathe('pipe', [(.036, 0), (.041, .004), (.041, .024), (.036, .028)], (px, py, z), (0, 0, 1), 14, False, 1.25)
        b.box('black', (px - .10, py - .01, z + .006), (px - .03, py + .01, z + .022), .002)


# ---------------------------------------------------------------- inside
def inside(b):
    b.group = 'hall'
    xi0, xi1, yi0, yi1 = XH, XF - .10, D0 + .12, D1 - .12
    # the bare structure: floors, ceiling, plaster between posts
    b.box('conc', (XK + .1, D0 + .1, .1), (XF - .02, D1 - .1, .30), 0)
    b.box('pale', (XK + .08, yi0 - .1, ce0 := Z1 - .09), (XH - .001, yi1 + .1, ce0 + .02), 0, .8)
    n = int((yi1 - yi0) / .12)
    for i in range(n):
        y = yi0 + (yi1 - yi0) * i / n
        xe = xi1 if y + .06 < 7.45 else -6.75
        cut = [xi0, xi0 + b.r.uniform(1.2, 2.6), xi0 + b.r.uniform(3.0, 4.2), xe]
        for a, c in zip(cut, cut[1:]):
            b.box('floor', (a + .0015, y + .001, FL - .03), (c - .0015, y + (yi1 - yi0) / n - .001, FL), .002, spread=.10)
    b.box('stone', (-6.75, 7.45, .28), (xi1, yi1, .345), .002)
    b.box('cedar', (-6.79, 7.45, .30), (-6.72, yi1, FL + .004), .006); b.box('cedar', (-6.72, 7.39, .30), (xi1, 7.46, FL + .004), .006)
    ce = Z1 - .09
    b.box('pale', (xi0, yi0 - .1, ce), (xi1 + .1, yi1 + .1, ce + .02), 0, .9)
    for y in np.linspace(yi0 + .4, yi1 - .4, 6):
        b.box('cedar', (xi0, y - .05, ce - .13), (xi1, y + .05, ce), .008, .8)
    for x in (xi0 + 1.45, xi0 + 2.9):
        b.box('cedar', (x - .035, yi0, ce - .06), (x + .035, yi1, ce), .006, .8)

    def dado(o, rz, u0, u1, holes=(), lattice=False):
        """an inner wall: boards to 1.05, plaster above, posts and a rail"""
        b.push(o, rz=rz)
        us = [u0] + [v for h in holes for v in (h[0], h[2])] + [u1]
        for a, c in zip(us[::2], us[1::2]):
            if c - a > .05:
                b.box('dark', (a, .012, .32), (c, .034, ce), 0, .8)
                vboards(b, 'cedar', a, c, FL, FL + .95, .115, 0, .012, .72)
                b.box('cedar', (a, -.022, FL + .95), (c, 0, FL + 1.0), .004, .7)
                b.box('wallin', (a, -.004, FL + 1.0), (c, .01, ce), 0)
                b.box('cedar', (a, -.022, FL), (c, 0, FL + .10), .004, .6)
        b.box('cedar', (u0, -.045, ce - .075), (u1, .034, ce + .02), .006, .75)
        for h in holes:
            b.box('wallin', (h[0], -.004, h[3]), (h[2], .01, ce), 0)
            if h[1] > FL + .1:
                b.box('cedar', (h[0], -.004, FL), (h[2], .01, h[1]), 0, .7)
            if h[1] > 1.0 and lattice:                              # (the window's inner paper leaf, framed and barred)
                for p, q, z0, z1 in ((h[0] - .05, h[0], h[1] - .05, h[3] + .05), (h[2], h[2] + .05, h[1] - .05, h[3] + .05), (h[0], h[2], h[1] - .06, h[1] + .03), (h[0], h[2], h[3] - .03, h[3] + .05), ((h[0] + h[2]) / 2 - .025, (h[0] + h[2]) / 2 + .025, h[1], h[3])):
                    b.box('cedar', (p, -.035, z0), (q, .03, z1), .005, .7)
                for k in range(1, 5):
                    z = h[1] + (h[3] - h[1]) * k / 5
                    b.box('cedar', (h[0], -.008, z - .007), (h[2], .006, z + .007), .002, .75)
                for k in range(1, 6):
                    if k != 3:
                        x = h[0] + (h[2] - h[0]) * k / 6
                        b.box('cedar', (x - .007, -.008, h[1]), (x + .007, .006, h[3]), .002, .75, grain=2)
        for a in (u0, u1):
            e_ = .0015 * (rz + 2)                                     # (two walls' posts meet in a corner: one just proud of the other)
            b.box('cedar', (a - .05 - e_, -.05 - e_, FL), (a + .05 + e_, .02, ce), .006, .80, grain=2)
        b.pop()
    dado((xi0, 0, 0), math.pi / 2, yi0, yi1, [(7.75, .3, 8.55, 2.35)])
    b.push((xi0, 0, 0), rz=math.pi / 2)
    b.box('dark', (7.70, .006, .32), (8.60, .034, 2.42), 0, .8); vboards(b, 'pale', 7.75, 8.55, .38, 2.35, .13, 0, .02, .8); b.lathe('steel', [(.022, 0), (.022, .01), (.010, .016), (.010, .035), (.024, .045), (.026, .06), (.0, .07)], (8.47, -.03, 1.35), (0, -1, 0), 16)
    for p, q, z0, z1 in ((7.70, 7.77, .38, 2.349), (8.53, 8.60, .38, 2.349), (7.70, 8.60, 2.35, 2.42), (7.77, 8.53, 1.28, 1.38), (7.77, 8.53, .38, .52)):
        b.box('post', (p, -.036, z0), (q, .0, z1), .005, 1.1)
    b.pop()
    dado((0, yi1, 0), 0, xi0, xi1, [(-8.1, 1.45, -7.2, 2.05)], True)
    dado((0, yi0, 0), math.pi, -xi1, -xi0, [(6.2, .4, 9.8, 2.42)])
    dado((xi1, 0, 0), -math.pi / 2, -yi1, -yi0, [(-8.72, .3, -7.70, 2.62), (-7.5, .99, -4.02, 2.27)])
    # the mats: eight tatami with their dark hems, a red border
    tx, ty, mw, ml = -9.70, 4.75, .91, 1.82
    lay = []
    for r, k in ((0, 0), (1, 0), (2, 0), (3, 0)):
        lay += [(k * ml, r * mw, ml, mw), ((k + 1) * ml, r * mw, ml, mw)] if r % 2 == 0 or True else []
    lay = [(0, 0, ml, mw), (ml, 0, mw, ml), (0, mw, ml, mw), (0, 2 * mw, mw, ml), (mw, 2 * mw, ml, mw), (mw, 3 * mw, ml, mw)]
    for x, y, w, h in lay:
        a = (tx + x, ty + y)
        b.box('tatami', (a[0] + .002, a[1] + .002, FL), (a[0] + w - .002, a[1] + h - .002, FL + .035), .005, b.r.uniform(.80, 1.08), grain=1 if w > h else 0)
        b.push((0, 0, FL + .0353), rx=-math.pi / 2); b.pop()
        if w > h:
            for q in (a[1] + .002, a[1] + h - .034):
                b.box('heri', (a[0] + .002, q, FL + .034), (a[0] + w - .002, q + .032, FL + .0365), 0)
        else:
            for q in (a[0] + .002, a[0] + w - .034):
                b.box('heri', (q, a[1] + .002, FL + .034), (q + .032, a[1] + h - .002, FL + .0365), 0)
    e = .16
    for lo, hi in (((tx - e, ty - e), (tx + 3 * mw + e, ty)), ((tx - e, ty + 4 * mw), (tx + 3 * mw + e, ty + 4 * mw + e)), ((tx - e, ty), (tx, ty + 4 * mw)), ((tx + 3 * mw, ty), (tx + 3 * mw + e, ty + 4 * mw))):
        b.box('matred', (*lo, FL), (*hi, FL + .033), .006)
    # the place of honour on the back wall: a raised recess, the scroll, flowers, a sword on its stand, the little shrine
    b.push((xi0, 0, 0), rz=math.pi / 2)
    b.box('cedar', (5.60, -.42, FL), (7.20, 0, FL + .16), .010, .75)
    b.box('floor', (5.62, -.41, FL + .16), (7.18, 0, FL + .185), .004)
    for u in (5.58, 7.22):
        b.cyl('post', (u, -.38, FL), (u, -.38, ce), .055, n=14, tint=1.15)
    b.box('post', (5.55, -.42, 2.46), (7.25, -.34, 2.58), .008, 1.1)
    b.box('paperw', (6.12, -.024, 1.10), (6.68, -.018, 2.44), 0, .82)
    b.box('noren', (6.12, -.028, 1.10), (6.68, -.022, 1.24), 0); b.box('noren', (6.12, -.028, 2.30), (6.68, -.022, 2.44), 0)
    b.box('white', (6.20, -.030, 1.27), (6.60, -.026, 2.27), 0)
    b.text('ink', '心', (6.40, -.031, 2.07), (1, 0, 0), (0, 0, 1), .30, .002, bold=.03)
    b.text('ink', '技', (6.40, -.031, 1.76), (1, 0, 0), (0, 0, 1), .28, .002, bold=.03)
    b.text('ink', '体', (6.40, -.031, 1.46), (1, 0, 0), (0, 0, 1), .28, .002, bold=.03)
    b.cyl('post', (6.08, -.03, 1.09), (6.72, -.03, 1.09), .016, n=12, bev=.004); b.cyl('post', (6.10, -.028, 2.45), (6.70, -.028, 2.45), .009, n=10)
    b.tube('redcl', [(6.25, -.03, 2.45), (6.40, -.03, 2.56), (6.55, -.03, 2.45)], .003, n=5)
    b.lathe('pot', [(.04, 0), (.075, .05), (.08, .10), (.04, .17), (.035, .20), (.045, .22)], (6.95, -.20, FL + .185), (0, 0, 1), 20, smooth=True, tint=.8)
    for k in range(6):
        a = b.r.uniform(-1, 1)
        p = (6.95 + a * .14, -.20 + b.r.uniform(-.1, .1), FL + .60 + b.r.uniform(0, .2))
        b.tube('green', [(6.95, -.20, FL + .38), (6.95 + a * .05, -.20, FL + .5), p], .004, n=5)
        shrub(b, p, .05, 14, 'redcl' if k % 2 else 'green')
    for s in (5.80, 6.02):                                                               # (the sword stand)
        b.prism('black', [(-.30, FL + .185), (-.10, FL + .185), (-.14, FL + .24), (-.17, FL + .52), (-.19, FL + .50), (-.22, FL + .50), (-.23, FL + .24)], 'yz', s - .012, s + .012)
    for k in range(2):
        z = FL + .34 + k * .14
        b.tube('black' if k else 'redcl', [(5.66, -.245, z + .02), (5.90, -.245, z), (6.12, -.245, z), (6.28, -.245, z + .01)], .013, 10)
        b.lathe('gold', [(.032, 0), (.032, .006)], (6.12, -.245, z), (1, 0, .02), 14)
        b.tube('cloth', [(6.13, -.245, z), (6.28, -.245, z + .012)], .014, 10, .7)
    b.box('pale', (5.95, -.26, 2.62), (6.85, 0, 2.645), .004)                             # (the shrine shelf)
    b.push((6.40, -.13, 2.645))
    b.box('pale', (-.12, -.06, 0), (.12, .06, .02), .003); b.box('pale', (-.09, -.04, .02), (.09, .05, .12), .003, .9)
    b.box('paperw', (-.035, -.043, .03), (.035, -.039, .11), 0)
    b.pop()
    # the pupils' names on wooden tags, rows of them; a drum on its stand; a board of the rules
    b.box('cedar', (4.10, -.03, 1.62), (5.42, 0, 2.52), .006, .6)
    for r in range(3):
        b.box('cedar', (4.13, -.05, 2.42 - r * .28), (5.39, -.028, 2.45 - r * .28), .003, .75)
        for k in range(15):
            if r == 2 and k > 10:
                continue
            u = 4.16 + k * .083
            t = b.r.uniform(-.02, .02)
            b.obox('pale', (u + .033, -.036, 2.32 - r * .28), (.066, .010, .20), Matrix.Rotation(t, 3, 'Y'), .003, spread=.12)
            s = ('山田', '佐藤', '森', '中村', '小林', '林', '石川', '青木', '原', '井上', '松本', '木村', '清水', '西', '大野')[(k + r * 4) % 15]
            for j, q in enumerate(s):
                b.text('ink' if r else 'redcl' if k < 3 else 'ink', q, (u + .033, -.0415, 2.355 - r * .28 - j * .062), (1, 0, 0), (0, 0, 1), .05, .001)
    b.pop()
    drum(b, (-9.50, 8.30, FL))
    # the far wall: the long rack of staves and wooden swords, a mirror, belts on pegs, the clock
    b.push((0, yi1, 0), rz=0)
    b.box('mirror', (-9.32, -.028, 1.0), (-8.24, -.022, 2.35), .003)
    for lo, hi in (((-9.37, 1.0), (-9.32, 2.35)), ((-8.24, 1.0), (-8.19, 2.35)), ((-9.37, .95), (-8.19, 1.0)), ((-9.37, 2.35), (-8.19, 2.40))):
        b.box('post', (lo[0], -.04, lo[1]), (hi[0], 0, hi[1]), .005)
    b.pop()
    b.push((0, yi1, 0), rz=0)
    for k, (u, w_, h_) in enumerate(((-7.02, .34, .26), (-6.55, .34, .26))):          # (diplomas, a team's photograph)
        z = 2.28
        b.box('post', (u - w_ / 2, -.030, z - h_ / 2), (u + w_ / 2, 0, z + h_ / 2), .005, .8); b.box('paperw', (u - w_ / 2 + .022, -.033, z - h_ / 2 + .022), (u + w_ / 2 - .022, -.028, z + h_ / 2 - .022), 0)
        for i in range(4):
            b.box('ink', (u - w_ * .28, -.0336, z - .07 + i * .030), (u + w_ * b.r.uniform(.05, .28), -.0328, z - .066 + i * .030), 0)
        b.text('redcl', '賞' if k % 2 == 0 else '証', (u, -.0336, z + h_ / 2 - .065), (1, 0, 0), (0, 0, 1), .05, .001, bold=.01); b.box('gold', (u + w_ * .28, -.0338, z - h_ / 2 + .035), (u + w_ * .28 + .03, -.0328, z - h_ / 2 + .065), 0)
    b.pop()
    rack(b, (-7.55, yi1 - .02, FL + .02))
    b.push((0, yi1, 0), rz=0)
    b.lathe('post', [(.15, 0), (.15, .03), (.13, .035), (.128, .02)], (-7.65, -.0, 2.42), (0, -1, 0), 28, False)
    b.lathe('paperw', [(.13, .02), (0, .02)], (-7.65, 0, 2.42), (0, -1, 0), 28, False)
    for k in range(12):
        a = k * math.pi / 6
        b.beam('ink', (-7.65 + .098 * math.cos(a), -.022, 2.42 + .098 * math.sin(a)), (-7.65 + .118 * math.cos(a), -.022, 2.42 + .118 * math.sin(a)), .006, .003, 0)
    b.beam('ink', (-7.65, -.025, 2.42), (-7.60, -.025, 2.48), .009, .003, 0); b.beam('ink', (-7.65, -.027, 2.42), (-7.65, -.027, 2.325), .006, .003, 0)
    b.box('cedar', (-9.92, -.03, 2.12), (-9.42, 0, 2.03), .005, .8)
    for k, m in enumerate(('white', 'gold', 'green', 'noren', 'black', 'redcl', 'black')):
        u = -9.87 + k * .066
        b.cyl('pale', (u, -.03, 2.07), (u, -.10, 2.085), .008, n=8)
        for q in (-1, 1):
            b.tube(m, [(u, -.075, 2.09), (u + q * .012, -.07, 1.99), (u + q * .015, -.06, 1.35 + b.r.uniform(-.1, .1))], .010, 6, bend=.05)
    b.pop()
    # the shoes' shelf by the entrance and its slippers, a bench, the heavy bag, the striking post, folded suits
    b.push((-6.06, 7.32, FL), rz=0)
    b.pop()
    b.push((-6.68, yi1 - .02, .345), rz=0)
    for z in (0, .26, .52, .78):
        b.box('cedar', (.0, -.30, z), (.80, 0, z + .022), .004, .85)
    for u in (0, .39, .78):
        b.box('cedar', (u, -.30, 0), (u + .02, 0, .80), .004, .85, grain=2)
    for r in range(3):
        for k in range(4):
            if b.r.random() < .8:
                x = .04 + k * .19
                m = b.r.choice(['black', 'white', 'redcl', 'pipe', 'leather'])
                for q in (0, .078):
                    b.obox(m, (x + .035 + q, -.16, r * .26 + .05), (.062, .24, .05), None, .02)
                    b.obox('white', (x + .035 + q, -.16, r * .26 + .027), (.066, .245, .012), None, .004)
    for k in range(3):
        b.lathe('gold', [(.035, 0), (.035, .012), (.008, .02), (.008, .06), (.035, .10), (.042, .15), (.038, .15), (.03, .105)], (.14 + k * .24, -.14, .80), (0, 0, 1), 16)
        b.box('black', (.10 + k * .24, -.18, .802), (.18 + k * .24, -.10, .84), .004)
    b.pop()
    bx, by = -8.3 + 1.35, 5.1
    b.tube('steel', [(bx, by, ce - .02), (bx, by, 2.35)], .006, 6)
    for k in range(4):
        a = k * math.pi / 2
        b.tube('steel', [(bx, by, 2.35), (bx + .13 * math.cos(a), by + .13 * math.sin(a), 2.12)], .004, 6)
    b.lathe('leather', [(.06, 0), (.15, .02), (.165, .06), (.165, .94), (.15, 1.0), (.06, 1.02)], (bx, by, 1.10), (0, 0, 1), 26)
    for z in (1.30, 1.60, 1.90):
        b.lathe('black', [(.167, 0), (.169, .004), (.169, .036), (.167, .04)], (bx, by, z), (0, 0, 1), 26, False)
    b.push((-7.02, 4.55 + .0, FL))
    b.pop()
    b.push((-9.55, 4.36, FL), rz=math.radians(20))                                        # (the makiwara)
    b.box('cedar', (-.18, -.18, 0), (.18, .18, .05), .006); b.box('cedar', (-.05, -.018, .05), (.05, .018, 1.15), .005, grain=2)
    for k in range(13):
        b.lathe('pale', [(.052, 0), (.058, .006), (.058, .012), (.052, .018)], (0, 0, .82 + k * .0215), (0, 0, 1), 12, False, .9)
    b.pop()
    b.box('cedar', (-7.15, 6.0, FL + .36), (-6.80, 7.2, FL + .40), .007)
    for y in (6.08, 7.08):
        b.box('cedar', (-7.12, y, FL), (-6.83, y + .05, FL + .36), .006, .85)
    for k in range(3):
        y = 6.13 + k * .36
        gi(b, (-6.98, y + .12, FL + .40), ('black', 'gold', 'redcl')[k], b.r.uniform(-.12, .12))
    clutter(b)
    # three round paper lamps under the beams
    for x, y in ((-9.0, 6.55), (-7.4, 6.55), (-6.5, 5.1)):
        b.tube('black', [(x, y, ce), (x, y, 2.66)], .004, 6)
        b.ball('lampr', (x, y, 2.53), .13, 20, sz=.85)
        for k in range(-3, 4):
            r = .1305 * math.sqrt(1 - (k / 4.2) ** 2)
            b.lathe('pale', [(r, -.002), (r + .002, 0), (r, .002)], (x, y, 2.53 + k * .028), (0, 0, 1), 24, False, .6)
        b.cyl('black', (x, y, 2.415), (x, y, 2.43), .045, n=16); b.cyl('black', (x, y, 2.632), (x, y, 2.65), .045, n=16)

    kitchen(b)
    andon(b, (-5.97, 8.19, .345))
    b.tube('black', [(-6.35, 8.30, ce), (-6.35, 8.30, 2.56)], .004, 6); b.ball('lampr', (-6.35, 8.30, 2.47), .085, 18)
    # (the long paper lantern hung just behind the meeting stiles)
    lx, ly = XF - .20, 8.215
    b.tube('black', [(lx, ly, ce), (lx, ly, 1.98)], .004, 6)
    b.lathe('lampp', [(.045, 1.36)] + [(.074 - .006 * (q % 2), 1.38 + q * .028) for q in range(21)] + [(.045, 1.96)], (lx, ly, 0), (0, 0, 1), 24, False)
    for z_ in (1.345, 1.955):
        b.lathe('black', [(.048, 0), (.050, .004), (.050, .024), (.046, .028)], (lx, ly, z_), (0, 0, 1), 20)

    # upstairs: the master's room
    b.group = 'room'
    b.box('cedar', (XK + .1, D0 + .1, 3.02), (XU - .1, D1 - .1, 3.16), 0, .7)
    f2, x0, x1 = 3.16, XK + .10, XU - .16
    k = 0
    for i in range(3):
        for j in range(5):
            b.box('tatami', (x0 + .1 + i * 1.95, 4.05 + j * .97, f2), (x0 + .1 + i * 1.95 + 1.94, 4.05 + j * .97 + .965, f2 + .03), .004)
            b.box('heri', (x0 + .1 + i * 1.95, 4.05 + j * .97, f2 + .029), (x0 + .1 + i * 1.95 + 1.94, 4.08 + j * .97, f2 + .032), 0)
    b.box('pale', (x0, D0 + .1, 6.45), (x1, D1 - .1, 6.47), 0, .8)
    P = lambda lo, hi: b.box('wallin', lo, hi, 0)
    for o_, rz_, a_, c_, hs in (((0, D1, 0), math.pi, -x1, -x0, [(7.0, 4.7, 8.2, 5.9), (9.6, 4.9, 10.4, 5.7)]), ((0, D0, 0), 0, x0, x1, [(-10.4, 4.6, -8.6, 5.95), (-7.2, 4.9, -6.4, 5.7)]),
                                ((XK, 0, 0), -math.pi / 2, -D1 + .1, -D0 - .1, [(-8.75, 4.75, -7.55, 5.9), (-6.0, 4.75, -4.7, 5.9)])):
        b.push(o_, rz=rz_)
        backing(b, a_, c_, f2, 6.45, hs, .105, .125, 'wallin')
        b.box('cedar', (a_, .095, 5.98 if rz_ else 6.02), (c_, .135, 6.05), .004, .7); b.box('cedar', (a_, .095, f2), (c_, .135, f2 + .09), .004, .7)
        b.pop()
    for h, (a, bb, ax) in ((WF, (D0 + .1, D1 - .1, 'x')),):
        us = [a] + sorted(v for w in h for v in (w[0], w[2])) + [bb]
        for p, q in zip(us[::2], us[1::2]):
            P((x1, p, f2), (x1 + .02, q, 6.45))
        for w in h:
            P((x1, w[0], f2), (x1 + .02, w[2], w[1])); P((x1, w[0], w[3]), (x1 + .02, w[2], 6.45))
    b.box('cedar', (-10.9, 8.6, f2), (-8.3, 8.95, f2 + 1.9), .008, .8)
    for r in range(4):
        b.box('dark', (-10.85, 8.585, f2 + .08 + r * .45), (-8.35, 8.62, f2 + .48 + r * .45), .003, .8)
        x = -10.8
        while x < -8.45:
            w = b.r.uniform(.025, .055)
            hh = b.r.uniform(.22, .33)
            b.box(b.r.choice(['redcl', 'noren', 'paperw', 'green', 'leather', 'black']), (x, 8.55, f2 + .09 + r * .45), (x + w * .93, 8.60, f2 + .09 + r * .45 + hh), .003, grain=2)
            x += w + (b.r.uniform(.1, .3) if b.r.random() < .06 else 0)
    b.box('cedar', (-8.6, 5.9, f2 + .30), (-7.4, 7.1, f2 + .345), .01)
    for x in (-8.55, -7.51):
        for y in (5.95, 6.99):
            b.box('cedar', (x, y, f2 + .03), (x + .06, y + .06, f2 + .30), .006, .8, grain=2)
    b.box('cedar', (-8.56, 5.94, f2 + .245), (-7.44, 7.06, f2 + .30), .005, .75)
    for x, y, m in ((-8.95, 6.5, 'redcl'), (-7.05, 6.5, 'noren'), (-8.0, 5.5, 'matred')):
        b.obox(m, (x, y, f2 + .065), (.50, .50, .07), Matrix.Rotation(b.r.uniform(-.2, .2), 3, 'Z'), .028)
    b.push((-9.6, 7.75, f2 + .03), rz=.5)                                            # (the bedding rolled and tied)
    for k, m in enumerate(('cloth', 'redcl')):
        b.cyl(m, (-.48, k * .05, .16 + k * .20), (.48, k * .05, .16 + k * .20), .155 - k * .04, n=22, bev=.03)
        for q in (-.25, .25):
            b.lathe('black', [(.158 - k * .04, 0), (.158 - k * .04, .03)], (q, k * .05, .16 + k * .20), (1, 0, 0), 22, False)
    b.pop()
    b.lathe('pot', [(.05, 0), (.09, .03), (.10, .08), (.06, .13), (.03, .14)], (-8.0, 6.4, f2 + .345), (0, 0, 1), 20, smooth=True)
    for k in range(3):
        b.lathe('white', [(.02, 0), (.035, .01), (.04, .05), (.036, .05), (.03, .012)], (-8.3 + k * .3, 6.75 - .4 * (k == 1), f2 + .345), (0, 0, 1), 14)
    b.lathe('dark', [(.13, 0), (.15, .012), (.15, .018), (.13, .010), (0, .010)], (-8.0, 6.4, f2 + .3455), (0, 0, 1), 24)          # (on the table: a tray, an open book, a dish of tangerines)
    for s_ in (-1, 1):
        b.obox('paperw', (-7.72 + s_ * .072, 6.72, f2 + .353), (.14, .20, .008), Matrix.Rotation(s_ * -.06, 3, 'Y'), .002)
        for q in range(7):
            b.box('ink', (-7.72 + s_ * .072 - .052, 6.64 + q * .022, f2 + .3605), (-7.72 + s_ * .072 + .048 - .03 * (q == 2), 6.644 + q * .022, f2 + .3615), 0)
    b.lathe('white', [(.05, 0), (.11, .035), (.105, .035), (.045, .006)], (-8.28, 6.15, f2 + .345), (0, 0, 1), 22)
    for q in range(4):
        b.ball('gold', (-8.28 + .04 * math.cos(q * 2.1) * (q < 3), 6.15 + .04 * math.sin(q * 2.1) * (q < 3), f2 + .375 + .045 * (q == 3)), .032, 12)
    for x, y in ((-8.0, 6.5), (-6.5, 5.2)):
        b.tube('black', [(x, y, 6.45), (x, y, 6.05)], .004, 6)
        b.lathe('paperw', [(.05, .12), (.24, 0), (.236, 0), (.046, .118)], (x, y, 5.94), (0, 0, 1), 26, False); b.ball('lamp', (x, y, 5.96), .06, 14)
    b.push((XK, 0, 0), rz=-math.pi / 2)                                       # (on the walls: pictures, a clock, a shelf with a clock and dolls)
    for u, z, w_, h_, m in ((-7.15, 5.2, .55, .42, 'green'), (-6.45, 5.25, .36, .48, 'redcl')):
        b.box('post', (u - w_ / 2, .082, z - h_ / 2), (u + w_ / 2, .104, z + h_ / 2), .005); b.box('paperw', (u - w_ / 2 + .03, .078, z - h_ / 2 + .03), (u + w_ / 2 - .03, .084, z + h_ / 2 - .03), 0)
        b.prism(m, [(u - w_ * .36, z - h_ * .28), (u + w_ * .36, z - h_ * .28), (u + w_ * .12, z + h_ * .12), (u, z + h_ * .02), (u - w_ * .14, z + h_ * .24)], 'xz', .075, .079)
    b.pop()
    b.push((0, D1, 0), rz=math.pi)
    b.box('cedar', (8.55, -.02, 5.05), (9.35, .105, 5.08), .004)
    for k, (m, h_) in enumerate((('redcl', .16), ('white', .12), ('gold', .20), ('noren', .14))):
        b.lathe(m, [(.045, 0), (.05, h_ * .5), (.02, h_ * .62), (.035, h_ * .8), (0, h_)], (8.66 + k * .19, .035, 5.08), (0, 0, 1), 16, smooth=True)
    b.pop()
    # (a tall chest, the bedding folded on it, a low desk with its lamp, papers, a radio, a hanging scroll, a plant, a robe on its rail)
    # (near the street's windows: a suit airing on its hanger, a tall stand with a cup and a fan on it)
    sx, sy, sz = -6.15, 5.05, 5.78
    b.cyl('pale', (sx, 4.35, sz + .12), (sx, 7.35, sz + .12), .012, n=8)
    for yy in (4.40, 7.30):
        b.tube('black', [(sx, yy, 6.45), (sx, yy, sz + .12)], .003, 5)
    b.push((sx, sy, 0), rz=math.pi / 2)
    b.tube('black', [(0, 0, sz + .13), (0, 0, sz + .05), (.24, 0, sz - .03), (-.24, 0, sz - .03), (0, 0, sz + .05)], .006, 6)
    hang(b, 'cloth', -.25, .25, sz - .82, sz, 0, .026, 2.2, .010, .5); hang(b, 'cloth', -.42, -.23, sz - .50, sz - .02, 0, .016, 1.1, .008, .6); hang(b, 'cloth', .23, .42, sz - .50, sz - .02, 0, .016, 1.1, .008, .6)
    for s_ in (-1, 1):
        b.beam('cloth', (s_ * .11, -.036, sz - .01), (-s_ * .07, -.044, sz - .60), .05, .012, .004, tint=1.05)
    b.box('black', (-.26, -.040, sz - .62), (.26, -.026, sz - .575), .004)
    b.pop()
    b.box('cedar', (-6.10, 7.95, f2 + 1.80), (-5.72, 8.35, f2 + 1.84), .006)
    for xx in (-6.08, -5.77):
        for yy in (7.97, 8.30):
            b.box('cedar', (xx, yy, f2 + .03), (xx + .03, yy + .03, f2 + 1.80), .004, .85, grain=2)
    b.box('cedar', (-6.07, 7.98, f2 + .9), (-5.75, 8.32, f2 + .93), .004)
    b.lathe('gold', [(.06, 0), (.06, .03), (.014, .06), (.014, .14), (.06, .20), (.075, .34), (.068, .34), (.05, .21)], (-5.92, 8.20, f2 + 1.84), (0, 0, 1), 22); b.lathe('noren', [(.05, 0), (.07, .05), (.03, .16), (.035, .20)], (-5.92, 8.04, f2 + 1.84), (0, 0, 1), 18, smooth=True)
    for k in range(5):
        b.box('cedar', (-11.35, 6.25, f2 + .04 + k * .235), (-10.90, 7.35, f2 + .265 + k * .235), .008, .85)
        for y in (6.5, 7.1):
            b.lathe('black', [(.028, 0), (.028, .005), (.018, .008)], (-10.90, y, f2 + .155 + k * .235), (1, 0, 0), 12)
    for k, m in enumerate(('cloth', 'noren', 'cloth', 'redcl')):
        b.obox(m, (-11.12, 6.8, f2 + 1.27 + k * .085), (.42, .95, .08), None, .035)
    b.box('post', (-10.55, 4.15, f2 + .33), (-9.35, 4.72, f2 + .37), .008)
    for x in (-10.5, -9.44):
        b.box('post', (x, 4.2, f2 + .03), (x + .05, 4.66, f2 + .33), .005)
    b.lathe('black', [(.08, 0), (.08, .015), (.012, .02)], (-10.35, 4.4, f2 + .37), (0, 0, 1), 18); b.tube('black', [(-10.35, 4.4, f2 + .39), (-10.33, 4.4, f2 + .70), (-10.16, 4.45, f2 + .82)], .008, 8, bend=.08)
    b.lathe('green', [(.03, .06), (.085, -.02), (.08, -.02), (.025, .05)], (-10.12, 4.46, f2 + .80), (-.2, 0, 1), 20, False); b.ball('lamp', (-10.12, 4.46, f2 + .79), .03, 10)
    for k in range(3):
        b.obox('paperw', (-9.9 + k * .12, 4.42 + .03 * k, f2 + .374 + k * .003), (.21, .29, .002), Matrix.Rotation(.2 * k - .1, 3, 'Z'), 0)
    b.box('leather', (-9.62, 4.25, f2 + .37), (-9.38, 4.38, f2 + .53), .012); b.lathe('gold', [(.045, 0), (.045, .004)], (-9.55, 4.38, f2 + .45), (0, 1, 0), 16)
    b.box('paperw', (x1 - .012, 6.55, f2 + .95), (x1 - .004, 6.95, f2 + 2.15), 0); b.cyl('post', (x1 - .015, 6.50, f2 + .94), (x1 - .015, 7.0, f2 + .94), .012, n=8)
    for i, q in enumerate('静心'):
        b.text('ink', q, (x1 - .014, 6.75, f2 + 1.80 - i * .42), (0, -1, 0), (0, 0, 1), .30, .001, bold=.02)
    potted(b, -5.85, 8.55, f2 + .03, .30, .15, .34)
    b.cyl('pale', (-6.9, 8.72, f2 + 1.62), (-6.0, 8.72, f2 + 1.62), .012, n=8)
    hang(b, 'noren', -6.8, -6.15, f2 + .55, f2 + 1.60, 8.72, .03, 2.0, .006, .4)
    b.box('cedar', (-7.35, 4.10, f2 + .03), (-6.25, 4.52, f2 + .42), .010, .85)
    for k in (0, 1):
        b.box('post', (-7.30 + k * .51, 4.515, f2 + .08), (-6.83 + k * .51, 4.535, f2 + .37), .005); b.ball('gold', (-7.07 + k * .51, 4.545, f2 + .22), .012, 8)
    b.box('post', (-7.18, 4.14, f2 + .42), (-6.50, 4.54, f2 + .95), .025)                    # (the set: its wooden case, the bulged glass over a flat picture, knobs, aerial)
    b.box('black', (-7.15, 4.535, f2 + .45), (-6.66, 4.552, f2 + .92), .012)
    b.panel('screen_dojo_tv', 'screen', ((-6.70, 4.556, f2 + .49), (-7.11, 4.556, f2 + .49), (-7.11, 4.556, f2 + .88), (-6.70, 4.556, f2 + .88)))
    P = np.array([[(-6.69 - .43 * u, 4.559 + .016 * (1 - (2 * u - 1) ** 2) * (1 - (2 * v - 1) ** 2), f2 + .48 + .41 * v) for u in np.linspace(0, 1, 9)] for v in np.linspace(0, 1, 9)])
    b.grid('glass', P)
    for k in range(2):
        b.lathe('steel', [(.026, 0), (.026, .012), (.018, .018), (0, .018)], (-6.58, 4.54, f2 + .84 - k * .09), (0, 1, 0), 16)
    for k in range(6):
        b.box('black', (-6.63, 4.538, f2 + .50 + k * .03), (-6.53, 4.543, f2 + .512 + k * .03), 0)
    for s_ in (-1, 1):
        b.tube('steel', [(-6.84, 4.34, f2 + .95), (-6.84 + s_ * .22, 4.34, f2 + 1.38)], .003, 6)
    for k, h_ in enumerate((.26, .34, .22)):                                                     # (cups won, along the chest)
        b.lathe('gold', [(.04, 0), (.04, .02), (.010, .04), (.010, h_ * .4), (.045, h_ * .6), (.055, h_), (.050, h_), (.038, h_ * .62)], (-5.98 + .0, 4.18 + k * .17, f2 + .78), (0, 0, 1), 18)
    b.box('cedar', (-6.10, 4.08, f2 + .03), (-5.66, 4.66, f2 + .78), .010, .9)


def andon(b, o):
    """a standing paper lamp, on the entrance's stone floor just behind the doors: the light in their paper is its own"""
    b.push(o)
    for x in (-.11, .11):
        for y in (-.11, .11):
            b.box('black', (x - .009, y - .009, 0), (x + .009, y + .009, 1.32), .002, grain=2)
    for z in (.10, .62, 1.30):
        b.box('black', (-.12, -.12, z), (.12, .12, z + .016), .003)
    for z in (.78, .95, 1.12):
        for s in (-1, 1):
            b.box('black', (-.11, s * .112 - .003, z), (.11, s * .112 + .003, z + .007), 0); b.box('black', (s * .112 - .003, -.11, z), (s * .112 + .003, .11, z + .007), 0)
    for a in range(4):
        b.push((0, 0, 0), rz=a * math.pi / 2)
        pane(b, 'lampp', -.11, .11, .636, 1.30, -.108)
        b.pop()
    b.ball('lamp', (0, 0, .96), .035, 12)
    b.pop()


def kitchen(b):
    """the kitchen behind the hall, seen through the back's windows and its glazed door: sink and stove under the window, the
    fridge, shelves of jars and bowls, a table, a calendar, a lamp"""
    b.group = 'kitchen'
    x0, x1, y0, y1, f = XK + .12, XH - .04, D0 + .12, D1 - .12, .38
    nx, ny = 5, 18
    for i in range(nx):
        for j in range(ny):
            b.box('pale' if (i + j) % 2 else 'cedar', (x0 + i * (x1 - x0) / nx + .002, y0 + j * (y1 - y0) / ny + .002, f - .03), (x0 + (i + 1) * (x1 - x0) / nx - .002, y0 + (j + 1) * (y1 - y0) / ny - .002, f), .003)
    b.box('wallin', (x1 - .02, y0, f), (x1 + .03, 7.72, 2.86), 0); b.box('wallin', (x1 - .02, 8.58, f), (x1 + .03, y1, 2.86), 0); b.box('wallin', (x1 - .02, 7.72, 2.40), (x1 + .03, 8.58, 2.86), 0)
    for o_, rz_, a_, c_, hs in (((XK, 0, 0), -math.pi / 2, -D1 + .1, -D0 - .1, [(-8.55, .36, -7.75, 2.32), (-7.1, 1.15, -6.0, 2.05), (-5.3, 1.6, -4.7, 2.15)]),
                                ((0, D1, 0), math.pi, 10.0, 11.5, [(10.35, 1.1, 11.20, 2.1)]), ((0, D0, 0), 0, -11.5, -10.0, [])):
        b.push(o_, rz=rz_); backing(b, a_, c_, f, 2.86, hs, .075, .10, 'wallin'); b.pop()
    b.push((x1 - .02, 0, 0), rz=-math.pi / 2)                         # (the partition's kitchen face: x = -depth)
    for a, c, z0_, z1_ in ((-8.64, -8.56, f, 2.399), (-7.74, -7.66, f, 2.399), (-8.64, -7.66, 2.38, 2.46)):        # (the hall door's casing on this side, its rail, its pull)
        b.box('cedar', (a, -.022, z0_ if z0_ == f else 2.40), (c, .050, z1_), .005, .85, grain=2 if z0_ == f else 0)
    vboards(b, 'pale', -8.56, -7.74, f, 2.40, .13, .012, .02, .8); b.box('cedar', (-8.56, -.004, 1.28), (-7.74, .02, 1.38), .004, .8); b.box('black', (-7.84, -.006, 1.15), (-7.80, .014, 1.27), .003)
    b.box('cedar', (-y1, -.030, 2.80), (-5.46, .01, 2.858), .005, .8)
    for a, c in ((-7.66, -y0),):
        b.box('cedar', (a, -.02, f), (c, 0, f + .10), .004, .7)
    for z in (1.42, 1.80, 2.16):                                         # (three long shelves)
        b.box('cedar', (-7.55, -.26, z), (-5.25, 0, z + .026), .004, .9)
        for u in (-7.45, -6.4, -5.35):
            b.beam('dark', (u, 0, z - .14), (u, -.20, z - .005), .022, .022)
        u = -7.48
        while u < -5.38:
            k = b.r.random(); w = b.r.uniform(.05, .075)
            if k < .45:
                m = b.r.choice(['leather', 'green', 'redcl', 'gold', 'pale'])
                h = b.r.uniform(.12, .22)
                b.lathe(m, [(w * .86, .004), (w * .88, h * .78)], (u, -.13, z + .026), (0, 0, 1), 16); b.lathe('glass', [(w, 0), (w, h * .88), (w * .8, h)], (u, -.13, z + .026), (0, 0, 1), 16, False); b.lathe('black', [(w * .84, h), (w * .84, h + .022)], (u, -.13, z + .026), (0, 0, 1), 16)
            elif k < .75:
                for q in range(b.r.randint(2, 5)):
                    b.lathe(b.r.choice(['white', 'noren', 'white', 'pot']), [(w * .5, 0), (w * .95, .03), (w * 1.05, .055), (w, .055), (w * .5, .012)], (u, -.13, z + .027 + q * .017), (0, 0, 1), 16)
            else:
                h = b.r.uniform(.20, .28)
                b.lathe(b.r.choice(['green', 'leather', 'black']), [(w * .6, 0), (w * .62, h * .6), (w * .25, h * .78), (w * .22, h)], (u, -.13, z + .026), (0, 0, 1), 14)
            u += w * 2 + b.r.uniform(.03, .08)
    b.box('paperw', (-5.10, -.012, 1.55), (-4.72, -.006, 2.10), 0); b.box('redcl', (-5.10, -.014, 1.95), (-4.72, -.007, 2.10), 0); b.text('ink', '七月', (-4.91, -.015, 2.03), (1, 0, 0), (0, 0, 1), .10, .001)
    for r in range(4):
        for c in range(6):
            b.box('ink', (-5.07 + c * .058, -.0135, 1.60 + r * .075), (-5.04 + c * .058, -.0125, 1.625 + r * .075), 0)
    b.box('ac', (-5.95, -.66, f), (-5.28, -.03, f + .82), .02, .95); b.box('ac', (-5.95, -.66, f + .83), (-5.28, -.03, f + 1.0), .015, .95) if False else None
    b.pop()
    # the counter along the back wall, its sink under the window, its stove, what hangs over it
    cx = x0 + .56
    for a, c in ((6.05, 6.8), (6.805, 7.45)):
        b.box('bluep', (x0, a, f + .08), (cx - .03, c, f + .80), .006, 1.1); b.box('steel', (cx - .03, (a + c) / 2 - .05, f + .70), (cx - .012, (a + c) / 2 + .05, f + .715), .003)
    b.box('steel', (x0, 5.48, f + .80), (cx, 6.25, f + .84), .006); b.box('steel', (x0, 6.95, f + .80), (cx, 7.47, f + .84), .006); b.box('steel', (x0, 6.25, f + .80), (x0 + .08, 6.95, f + .84), .004); b.box('steel', (cx - .07, 6.25, f + .80), (cx, 6.95, f + .84), .004)
    b.box('steel', (x0 + .08, 6.25, f + .62), (cx - .07, 6.95, f + .64), 0, .8)
    for lo, hi in (((x0 + .07, 6.25), (x0 + .085, 6.95)), ((cx - .075, 6.25), (cx - .06, 6.95)), ((x0 + .08, 6.245), (cx - .07, 6.26)), ((x0 + .08, 6.94), (cx - .07, 6.955))):
        b.box('steel', (*lo, f + .62), (*hi, f + .82), 0, .9)
    b.tube('steel', [(x0 + .05, 6.6, f + .84), (x0 + .05, 6.6, f + 1.10), (x0 + .24, 6.6, f + 1.12), (x0 + .24, 6.6, f + 1.03)], .011, 10, bend=.05)
    b.box('black', (x0, 5.49, f), (cx, 6.04, f + .78), .008); b.box('black', (x0 + .03, 5.51, f + .84), (cx - .03, 6.02, f + .865), .004)
    for y in (5.64, 5.89):
        b.lathe('steel', [(.09, 0), (.095, .012), (.07, .014)], (x0 + .30, y, f + .865), (0, 0, 1), 20, False)
    b.lathe('steel', [(.08, 0), (.115, .015), (.12, .09), (.085, .16), (.03, .175), (.022, .20)], (x0 + .30, 5.64, f + .88), (0, 0, 1), 22, smooth=True)
    b.tube('black', [(x0 + .30, 5.56, f + 1.02), (x0 + .30, 5.59, f + 1.14), (x0 + .30, 5.69, f + 1.14), (x0 + .30, 5.72, f + 1.02)], .008, 8, bend=.04)
    b.lathe('redcl', [(.10, 0), (.11, .01), (.11, .12), (.115, .125), (.10, .125)], (x0 + .30, 5.89, f + .88), (0, 0, 1), 22)
    for k, m in enumerate(('white', 'noren', 'white', 'pot')):                # (plates draining in their rack, the bottles by the sink)
        b.lathe(m, [(.080, -.004), (.083, 0), (.055, .010), (0, .011)], (x0 + .30, 7.05 + k * .062, f + .945), (.05, 1, .10), 24, False)
        b.lathe(m, [(0, -.004), (.080, -.004)], (x0 + .30, 7.05 + k * .062, f + .945), (.05, 1, .10), 24, False)
    for k in range(5):
        b.tube('steel', [(x0 + .18, 7.02 + k * .062, f + .86), (x0 + .18, 7.02 + k * .062, f + .93), (x0 + .42, 7.02 + k * .062, f + .93), (x0 + .42, 7.02 + k * .062, f + .86)], .003, 5)
    b.box('steel', (x0 + .16, 7.02, f + .845), (x0 + .44, 7.28, f + .86), .003)
    for y, m, h in ((7.40, 'green', .26), (6.14, 'redcl', .17), (7.33, 'gold', .20)):
        b.lathe(m, [(.033, 0), (.035, h * .6), (.014, h * .8), (.013, h)], (x0 + .12, y, f + .84), (0, 0, 1), 14)
    # a table, two stools, a basket of oranges; the fridge; the far end's dresser
    # the washroom at the near end, behind a wall with a curtained opening: basin and mirror, towels, a washing machine, a suit drying
    b.box('wallin', (x0 - .06, 5.40, f), (-11.02, 5.46, 2.86), 0); b.box('wallin', (-10.40, 5.40, f), (x1, 5.46, 2.86), 0); b.box('wallin', (-11.02, 5.40, 2.18), (-10.40, 5.46, 2.86), 0)
    hang(b, 'noren', -11.01, -10.74, 1.25, 2.15, 5.48, .018, 2); hang(b, 'noren', -10.69, -10.42, 1.25, 2.15, 5.48, .018, 2); b.cyl('pale', (-11.06, 5.48, 2.16), (-10.36, 5.48, 2.16), .012, n=8)
    b.lathe('white', [(.10, 0), (.07, .10), (.06, .60), (.12, .68), (.23, .74), (.25, .82), (.235, .82), (.18, .74), (.05, .70), (0, .70)], (x0 + .30, 4.98, f), (0, 0, 1), 26, smooth=True)
    b.tube('steel', [(x0 + .08, 4.98, f + .80), (x0 + .08, 4.98, f + .95), (x0 + .22, 4.98, f + .96), (x0 + .22, 4.98, f + .90)], .010, 8, bend=.04)
    b.box('post', (x1 - .05, 4.62, 1.25), (x1 - .02, 5.14, 1.95), .006); b.box('mirror', (x1 - .056, 4.66, 1.29), (x1 - .048, 5.10, 1.91), .001)
    b.box('ac', (x1 - .58, 4.06, f), (x1 - .04, 4.58, f + .88), .025, .95); b.lathe('steel', [(.17, 0), (.17, .012), (.14, .018), (.135, .006)], (x1 - .58, 4.32, f + .48), (-1, 0, 0), 26, False); b.lathe('glass', [(.14, .004), (.08, .03), (0, .036)], (x1 - .58, 4.32, f + .48), (-1, 0, 0), 22, False)
    b.cyl('steel', (x0 + .02, 4.40, 2.34), (x1 - .02, 4.40, 2.34), .012, n=8)                            # (the pole; the karate suit on its hanger, its belt beside it)
    b.tube('black', [(-11.05, 4.40, 2.35), (-11.05, 4.40, 2.27), (-10.85, 4.40, 2.19), (-11.25, 4.40, 2.19), (-11.05, 4.40, 2.27)], .006, 6)
    hang(b, 'cloth', -11.28, -10.82, 1.42, 2.20, 4.40, .024, 2.2, .010, .5); hang(b, 'cloth', -11.42, -11.24, 1.72, 2.18, 4.40, .016, 1.1, .008, .6); hang(b, 'cloth', -10.86, -10.68, 1.72, 2.18, 4.40, .016, 1.1, .008, .6)
    for s_ in (-1, 1):
        b.beam('cloth', (-11.05 + s_ * .10, 4.365, 2.18), (-11.05 - s_ * .07, 4.355, 1.62), .05, .012, .004, tint=1.05)
    hang(b, 'black', -10.60, -10.55, 1.35, 2.34, 4.40, .006, .8, .006)
    b.cyl('steel', (x0 + .06, 4.10, 1.55), (x0 + .06, 4.62, 1.55), .009, n=8)
    for a, m in ((4.13, 'redcl'), (4.37, 'cloth')):
        b.push((x0 + .075, 0, 0), rz=-math.pi / 2); hang(b, m, -a - .21, -a, 1.02, 1.56, 0, .012, 1.6, .008, .6); b.pop()
    b.tube('black', [(-10.75, 4.75, 2.86), (-10.75, 4.75, 2.66)], .004, 6); b.ball('lampr', (-10.75, 4.75, 2.58), .08, 16)
    # a low fridge under the shelves, a table with its stools and a basket; the far end's dresser
    b.box('ac', (x1 - .58, 5.54, f), (x1 - .04, 6.10, f + .92), .02, .95); b.box('steel', (x1 - .605, 6.02, f + .45), (x1 - .58, 6.05, f + .72), .005); b.box('dark', (x1 - .582, 5.56, f + .34), (x1 - .578, 6.08, f + .345), 0)
    b.box('cedar', (-11.25, y1 - .40, f), (-10.30, y1 - .02, f + .68), .008, .9)                          # (below the far window)
    for k in range(3):
        b.box('post', (-11.22 + k * .31, y1 - .415, f + .06), (-10.94 + k * .31, y1 - .395, f + .62), .004); b.ball('gold', (-10.98 + k * .31, y1 - .42, f + .36), .012, 8)
    b.lathe('pale', [(.10, 0), (.17, .06), (.165, .06), (.09, .01)], (-10.62, y1 - .2, f + .68), (0, 0, 1), 20)
    for k in range(6):
        b.ball('#e07818' if False else 'gold', (-10.62 + .07 * math.cos(k * 1.2), y1 - .2 + .07 * math.sin(k * 1.2), f + .77 + .03 * (k == 5)), .038, 12)
    potted(b, -11.02, y1 - .2, f + .68, .12, .065, .11)
    # the lamp: an enamel shade on its cord
    b.tube('black', [(-10.75, 6.5, 2.86), (-10.75, 6.5, 2.42)], .004, 6); b.lathe('bluep', [(.03, .12), (.06, .10), (.17, .0), (.165, .0), (.05, .095)], (-10.75, 6.5, 2.32), (0, 0, 1), 26, False); b.ball('lamp', (-10.75, 6.5, 2.33), .045, 12)


def gi(b, o, belt, rz):
    """a folded suit: rounded folds of cloth, its crossed collar, its belt knotted round it"""
    b.push(o, rz=rz)
    for j, (w, d) in enumerate(((.30, .28), (.292, .27), (.283, .262), (.27, .25))):
        z = .004 + j * .026
        n = 12
        a = np.linspace(-math.pi / 2, math.pi / 2, 7)
        pf = [(-w / 2, z)] + [(w / 2 - .012 + .012 * math.cos(t), z + .013 + .012 * math.sin(t)) for t in a] + [(-w / 2, z + .025)]
        P = np.array([[(x + .003 * math.sin(9 * v + j), v * (1 + .03 * math.sin(3 * j + x * 9)), q + .007 * math.sin(v * 17 + j * 2 + x * 8) * (q > z + .01)) for v in np.linspace(-d / 2, d / 2, n)] for x, q in pf])
        b.grid('cloth', P, tint=b.r.uniform(.86, 1.06)); b.grid('cloth', P, tint=.8, flip=True)
        b.box('cloth', (-w / 2, -d / 2 + .003, z), (w / 2 - .01, d / 2 - .003, z + .021), .006, .9)
    z = .112
    for s in (-1, 1):
        b.beam('cloth', (-.12, s * .075, z), (.09, -s * .018, z + .002), .034, .010, .004, tint=1.05)
    b.obox(belt, (.0, 0, .062), (.034, .268, .122), None, .005)
    b.obox(belt, (.0, .0, .127), (.036, .036, .020), Matrix.Rotation(.4, 3, 'Z'), .008, 1.1)
    for s in (-1, 1):
        b.tube(belt, [(.0, 0, .131), (.05, s * .035, .130), (.10, s * .07, .118), (.135, s * .085, .070)], .0085, 6, bend=.03)
    b.pop()


def clutter(b):
    """what the last lesson left: kick pads, gloves, a sports bag, a towel, a kettle and cups, a broom, a stack of cushions"""
    for k, (x, y, r) in enumerate(((-7.02, 4.62, .2), (-7.10, 5.06, -.3))):
        b.push((x, y, FL + (.0 if k == 0 else .0)), rz=r)
        b.box(('leather', 'black')[k], (-.10, -.18, .0), (.03, .18, .60), .035); b.box('white', (-.105, -.11, .20), (-.098, .11, .42), .003)
        b.text('redcl', '蹴', (-.106, 0, .31), (0, -1, 0), (0, 0, 1), .15, .002, bold=.03)
        for z in (.18, .40):
            b.tube('black', [(.03, -.10, z), (.075, -.05, z), (.075, .05, z), (.03, .10, z)], .014, 8, bend=.03)
        b.pop()
    b.push((-6.35, 5.05, FL + .12), rz=.3)
    b.lathe('noren', [(.0, -.29), (.10, -.285), (.125, -.24), (.13, 0), (.125, .24), (.10, .285), (.0, .29)], (0, 0, 0), (0, 1, 0), 20, False, smooth=True)
    for s in (-1, 1):
        b.lathe('white', [(.131, 0), (.133, .004), (.133, .03), (.131, .034)], (0, s * .13 - .015, 0), (0, 1, 0), 20, False)
        b.tube('white', [(s * .06, -.115, .11), (s * .05, -.07, .21), (s * .05, .07, .21), (s * .06, .115, .11)], .009, 7, bend=.05)
    b.pop()
    for k in range(5):
        b.obox(('noren', 'matred', 'noren', 'heri', 'matred')[k], (-9.52, 5.10 + .0, FL + .035 + k * .062), (.46, .46, .058), Matrix.Rotation(b.r.uniform(-.12, .12), 3, 'Z'), .024)
    b.push((-7.02, 7.28, FL + .0))
    b.lathe('steel', [(.07, 0), (.105, .02), (.11, .08), (.08, .14), (.035, .155), (.03, .17), (.0, .172)], (0, .22, 0), (0, 0, 1), 22, False, smooth=True)
    b.tube('black', [(0, .13, .13), (0, .15, .22), (0, .29, .22), (0, .31, .13)], .007, 7, bend=.04)
    b.pop()
    hang(b, 'cloth', -7.72, -7.42, 1.02, 1.54, D1 - .20, .012, 1.5, .004, .5)
    b.cyl('pale', (-7.80, D1 - .20, 1.55), (-7.36, D1 - .20, 1.55), .012, n=10)
    b.cyl('cedar', (-9.84, 7.45, FL), (-9.96, 7.45, FL + 1.35), .012, n=8)
    b.box('pale', (-9.92, 7.32, FL), (-9.82, 7.58, FL + .10), .02, .8)


def drum(b, o):
    """a taiko on its stand"""
    b.push(o, rz=math.radians(-35))
    b.lathe('leather', [(.27, -.30), (.32, -.12), (.33, 0), (.32, .12), (.27, .30)], (0, 0, .72), (0, 1, 0), 30, False, smooth=True, tint=1.1)
    for s in (-1, 1):
        b.lathe('paperw', [(.285, 0), (.285, .035), (.27, .05), (.0, .052)] if s > 0 else [(.0, .052), (.27, .05), (.285, .035), (.285, 0)][::-1], (0, s * .29, .72), (0, s, 0), 30, False)
        for k in range(24):
            a = k * math.pi / 12
            b.ball('black', (.288 * math.cos(a), s * .305, .72 + .288 * math.sin(a)), .010, 6)
    for x in (-.24, .24):
        for y in (-.2, .2):
            b.beam('post', (x * 1.35, y, 0), (x * .9, y, .52), .05, .05)
        b.beam('post', (x * 1.0, -.28, .47), (x * 1.0, .28, .47), .05, .06)
    b.beam('post', (-.38, 0, .10), (.38, 0, .10), .05, .05)
    b.pop()


def rack(b, o):
    """the weapon rack: staves, wooden swords, tonfa, sai, nunchaku"""
    b.push(o)
    W_ = 1.45
    for u in (-W_ / 2, W_ / 2 - .05):
        b.box('post', (u, -.32, 0), (u + .05, 0, .05), .006); b.box('post', (u, -.10, 0), (u + .05, -.03, 1.75), .006, grain=2)
    for z in (.42, .74, 1.06, 1.38):
        b.box('post', (-W_ / 2 + .05, -.085, z), (W_ / 2 - .05, -.045, z + .07), .005, 1.05)
        for u in (-.52, .48):
            b.box('post', (u - .012, -.17, z + .01), (u + .012, -.085, z + .035), .003); b.box('post', (u - .012, -.18, z + .01), (u + .012, -.16, z + .065), .003)
    for k, z in enumerate((.42, .74, 1.06, 1.38)):
        m = ('cedar', 'post', 'pale', 'leather')[k]
        pts = [(-.70, -.135, z + .055), (-.2, -.135, z + .055), (.3, -.135, z + .06), (.68, -.135, z + .085)]
        b.tube(m, pts, .015, 10, 1.1)
        if k != 2:
            b.lathe('black', [(.03, 0), (.03, .007)], (-.44, -.135, z + .055), (1, 0, 0), 14); b.tube('cloth', [(-.68, -.135, z + .055), (-.45, -.135, z + .055)], .0165, 10, .5)
    for k in range(3):                                                                    # (staves standing at the end)
        b.cyl('pale', (.60 + k * .06, -.24, .0), (.64 + k * .05, -.05, 1.95 - k * .05), .014, n=12, tint=(.8, 1, .65)[k])
    for u in (-.45, -.32):
        b.cyl('post', (u, -.09, 1.62), (u, -.09, 1.18 + .0), .013, n=10); b.cyl('post', (u, -.09, 1.55), (u, -.19, 1.55), .012, n=10)
    for u in (.02, .16):
        b.tube('steel', [(u, -.105, 1.70), (u, -.105, 1.24)], .006, 8); b.tube('steel', [(u - .05, -.105, 1.50), (u - .04, -.105, 1.57), (u, -.105, 1.585), (u + .04, -.105, 1.57), (u + .05, -.105, 1.50)], .005, 8)
        b.tube('redcl', [(u, -.105, 1.70), (u, -.105, 1.59)], .010, 8)
    b.box('post', (-W_ / 2, -.09, 1.66), (W_ / 2, -.04, 1.74), .006)
    b.cyl('post', (.32, -.11, 1.63), (.30, -.11, 1.33), .013, n=10); b.cyl('post', (.38, -.11, 1.63), (.40, -.11, 1.33), .013, n=10)
    b.tube('steel', [(.32, -.11, 1.63), (.33, -.11, 1.665), (.37, -.11, 1.665), (.38, -.11, 1.63)], .004, 6, bend=.01)
    b.pop()


# what sheds water on the walls: (the wall: front, back, near end, far end; from, to; its height; how far it runs)
SILLS = (('f', 7.66, 8.90, 4.82, 1.3), ('f', 4.70, 5.94, 4.82, 1.3), ('n', -10.4, -8.6, 4.55, 1.5), ('n', -7.2, -6.4, 4.85, 1.2),
         ('e', -8.2, -7.0, 4.65, 1.5), ('e', -10.4, -9.6, 4.85, 1.2), ('e', -8.1, -7.2, 1.40, .8), ('e', -11.2, -10.35, 1.05, .7),
         ('b', 7.55, 8.75, 4.70, 1.3), ('b', 4.7, 6.0, 4.70, 1.5), ('b', 6.0, 7.1, 1.10, .7), ('b', 4.7, 5.3, 1.55, .9), ('b', 8.1, 8.9, 3.30, .4),
         ('b', 6.45, 6.75, 4.0, .8), ('e', -9.15, -8.85, 2.4, .8), ('e', -6.55, -5.95, 5.7, 1.4))


def grime(v):
    """the weather on the outside: splashes at the foot, rain running down from the sills and the eaves, soot in the shelter
    of the roof, the boards bleached between"""
    x, y, z = v[:, 0], v[:, 1], v[:, 2]
    u = x + y
    vn, ramp = C.vnoise, C.ramp
    out = (x > XF - .06) | (x < XK + .02) | (y < D0 + .05) | (y > D1 - .05)
    k = .92 + .30 * vn(u * .9 + 3, z * .8) + .14 * (vn(u * 5, z * 6) - .5)
    fine = vn(u * 9, z * .35 + 9)
    k *= 1 - .30 * ramp(fine, .55, .9) * ramp(z, ZE - 2.4, ZE) * (z < ZE + .1)
    for side, lo, hi, top, L in SILLS:                              # (under each sill the rain has run)
        c = y if side in 'fb' else x
        on = {'f': x > XF - .1, 'b': x < XK + .1, 'n': y < D0 + .1, 'e': y > D1 - .1}[side]
        edge = ramp(c, lo - .12, lo + .06) * ramp(-c, -hi - .12, -hi + .06)
        end = np.maximum(np.exp(-((c - lo) / .09) ** 2), np.exp(-((c - hi) / .09) ** 2))
        k *= 1 - on * edge * (z < top) * ramp(z, top - L, top) * np.clip(.62 * ramp(fine, .38, .8) + .45 * end, 0, .72)
    k *= 1 - .16 * ramp(z, ZE - .45, ZE + .1) * (z < 7.4)
    k *= 1 - .52 * ramp(z, .85, .16) * (.45 + .75 * vn(u * 3.1, z * 3))
    return np.where(out & (z < 7.05), k, np.where(z >= 7.05, .92 + .2 * vn(x * 2 + 5, y * 2), 1.0))


def build(coll):
    """the whole dojo in `coll`: its meshes, and the lamps that light it"""
    M = mats()
    b = Bench(7)
    b.grime = grime
    b.extra = {'tilem'}
    front(b); upstairs(b); roof(b); inside(b)
    obs = b.flush(coll, M, 'dojo')
    w = (255, 190, 118)
    L = lambda *a, **k: C.light(coll, *a, **k)
    L('AREA', (XF + .29, 8.2, 2.81), 2.4, (255, 160, 84), .5, (XF + .02, 8.2, 2.3), .06, name='dojo_door')
    L('AREA', (XF + .165, 8.15, .38), .7, (255, 160, 84), 1.1, (XF + .155, 8.15, .1), .05, name='dojo_spill')
    L('AREA', (-3.0, 9.6, 4.4), 60, (255, 170, 158), 2.0, (XU, 7.8, 6.2), 1.8, name='dojo_ember')
    L('AREA', (-3.3, 7.6, 2.0), 5, (206, 196, 236), 1.4, (XF, 8.7, 1.7), 1.4, name='dojo_fill')
    L('AREA', (-5.05, 6.4, 5.2), 9, (255, 176, 120), 4.6, (-5.16, 6.4, 6.9), .1, name='dojo_eave')
    L('POINT', (XF + .27, 5.83, 2.33), 16, w, .03, name='dojo_bracket')
    for x, y in ((-9.0, 6.55), (-7.4, 6.55), (-6.5, 5.1)):
        L('POINT', (x, y, 2.32), 70 if x < -7 else 32, (255, 214, 160), .07, name='dojo_hall')
    L('POINT', (-6.35, 8.30, 2.34), 5, (255, 214, 130), .08, name='dojo_entry')
    L('AREA', (XF - .115, 8.215, 1.66), .8, (255, 210, 116), .10, (XF, 8.215, 1.66), .56, name='dojo_lantern')
    L('POINT', (XF - .42, 8.215, 1.66), 8, (255, 214, 118), .05, name='dojo_lantern2')
    L('POINT', (-5.97, 8.19, 1.31), 6, (255, 190, 104), .05, name='dojo_andon')
    L('POINT', (-6.05, 8.30, 5.55), 34, (255, 200, 140), .08, name='dojo_room2')
    L('POINT', (-10.75, 6.5, 2.24), 60, (255, 206, 142), .06, name='dojo_kitchen')
    L('POINT', (-10.75, 4.75, 2.44), 22, (255, 214, 160), .08, name='dojo_washroom')
    L('POINT', (-10.75, 8.1, 2.45), 24, (255, 206, 142), .06, name='dojo_kitchen2')
    L('POINT', (-10.12, 4.50, 3.90), 5, (255, 206, 142), .03, name='dojo_desk')
    L('AREA', (-8.0, D0 + .06, 1.5), 9, (140, 160, 255), 3.2, (-8.0, 7, .9), 1.7, name='dojo_dusk')
    for x, y in ((-8.0, 6.5), (-6.5, 5.2)):
        L('POINT', (x, y, 5.85), 85, (255, 226, 194), .08, name='dojo_room')
    L('POINT', (-7.0, D1 + .27, 2.45), 30, w, .03, name='dojo_sidelamp')
    L('POINT', (-8.0, D0 - .55, 2.40), 16, w, .06, name='dojo_veranda')
    for y in (5.15, 6.45):
        L('POINT', (XU + .29, y, 4.10), 12, w, .03, name='dojo_signlamp')
    L('POINT', (XK - .30, 8.77, 2.0), 26, w, .03, name='dojo_backlamp')
    return obs


def stage(coll):
    """only for the proofs: a wet walk, a road, a yard"""
    m = {'walk': material('walk', (130, 94, 108), (74, 54, 72), 26, 2, .6, .6, rough=(.10, .38), bump=.25),
         'road': material('road', (74, 72, 94), (46, 46, 66), 50, 50, .7, .5, rough=(.2, .5), bump=.4),
         'dirt': material('dirt', (96, 78, 84), (60, 46, 58), 8, 30, .7, .6, rough=(.85, .95), bump=.8),
         'yard': material('yard', (120, 108, 118), (76, 68, 84), 40, 40, .7, .7, rough=(.8, .95), bump=.6)}
    b = Bench(3)
    b.group = 'stage'
    C.planks(b, 'walk', -5.62, -2.98, 1.0, 20.8)
    for i in range(12):
        b.box('walk', (-2.97, 1 + i * 1.6, -.05), (-2.80, 1 + i * 1.6 + 1.59, .155), .015, 1.15)
    # (a cut slab of the ground under it all, as under a scale model)
    a0, a1 = 1.0, 20.8
    b.box('road', (-2.8, a0, -.35), (2.6, a1, 0), .01)
    b.box('yard', (-15.2, a0, .02), (-5.62, a1, .148), .01)
    b.box('dirt', (-15.18, a0 + .02, -.6), (2.58, a1 - .02, .05 - .1), .01)
    for i in range(24):
        w, h = b.r.uniform(.5, .8), b.r.uniform(.4, .6)
        b.obox('walk', (-12.9 + b.r.uniform(-.1, .1), 1.6 + i * .8, .155), (w, h, .09), Matrix.Rotation(b.r.uniform(-.2, .2), 3, 'Z'), .02, 1.1)
    return b.flush(coll, m, 'stage')


def around(coll):
    """only for the painting's view: rough stand-ins for what stands round it (the big tree before it, the sweet shop's end)"""
    m = {'wall': material('wall', (176, 80, 96), (112, 48, 70), 24, 1.6, .5, rough=(.55, .8), bump=.45),
         'black': material('blk', (42, 44, 72), (22, 24, 44), 24, 2, .5, rough=(.6, .8), bump=.45),
         'leaf': material('leaf', (74, 68, 118), (34, 32, 60), 20, 20, .5, rough=(.5, .7)),
         'bark': material('bark', (60, 50, 60), (34, 28, 38), 20, 3, .7, rough=(.8, .9), bump=.8)}
    b = Bench(5)
    b.group = 'around'
    b.push((0, 9.5, 0))
    boards(b, 'black', -8, -5.38, .15, 3.0, .16)
    boards(b, 'wall', -8, -5.30, 3.0, 5.6, .15)
    b.pop()
    b.push((-5.30, 0, 0), rz=math.pi / 2)
    b.box('black', (9.40, -.06, .15), (9.52, .05, 5.6), .008)
    boards(b, 'wall', 9.5, 14, 2.9, 5.6, .15); boards(b, 'black', 9.5, 14, .15, 2.9, .16)
    b.pop()
    # (clumps along the crown's outline, in poster pixels at 6.8 m)
    D = 6.8
    for x, y, r in ((10, 86, 28), (100, 82, 15), (64, 118, 19), (32, 84, 23), (94, 93, 13), (68, 109, 13), (108, 112, 27), (30, 170, 55), (100, 190, 48), (150, 180, 30), (190, 220, 28), (60, 260, 60), (140, 260, 48),
                    (200, 310, 30), (40, 350, 60), (120, 345, 55), (190, 380, 36), (60, 420, 48), (130, 430, 38), (175, 425, 28), (20, 440, 36), (95, 450, 22)):
        C.leaves(b, 'leaf', ((x - 700) * D / C.F, D + b.r.uniform(-.25, .25), C.EYE + (C.CY - y) * D / C.F), (r * D / C.F, .32, r * D / C.F * .8), int(r * r * 1.6), .030)
    return b.flush(coll, m, 'around')


def main():
    a = C.args()
    d = a[a.index('--render') + 1] if '--render' in a else None
    fast = '--fast' in a
    only = a[a.index('--only') + 1].split(',') if '--only' in a else None
    want = lambda k: d and (only is None or k in only)
    C.fresh()
    coll = bpy.data.collections.new('dojo'); bpy.context.scene.collection.children.link(coll)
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
    s = 12 if fast else 28 if "--mid" in a else 96
    crop = (0, 0, 200, 816)
    if want('front'):
        ar = bpy.data.collections.new('around'); bpy.context.scene.collection.children.link(ar)
        around(ar)
        C.shoot(C.painting_camera(), P('front.png'), samples=s, crop=crop, up=3 if fast else 4)
        ar.hide_render = True
        if '--bare' in a:
            C.shoot(C.painting_camera(), P('bare.png'), samples=s, crop=(0, 0, 150, 140), up=4)
        C.compare(P('front.png'), crop, P('compare.png'))
        C.openings(P('front.png'), crop, ((0, 530, 80, 755), (0, 460, 108, 545), (40, 55, 100, 100)), P('interior.png'))
        C.measure(P('front.png'), crop, {'upper boards': (100, 12, 128, 60), 'door foot': (6, 700, 72, 735), 'noren': (3, 480, 70, 490), 'sign': (82, 545, 95, 560), 'plaster': (82, 612, 95, 675), 'post': (99, 540, 106, 700), 'step': (10, 752, 60, 760), 'gap': (110, 520, 130, 720), 'pipe': (134, 520, 138, 720), 'upper post': (133, 70, 137, 130), 'window lit': (60, 76, 68, 90)})
    r = (720, 540) if fast else (1120, 840) if '--mid' in a else (1600, 1200)
    views = {'close': ((-2.7, 7.0, 1.7), (-5.7, 8.05, 1.62), 34), 'back': ((-21.0, 14.8, 6.2), (-8.9, 6.4, 4.3), 34),
             'street': ((5.2, 15.6, 4.6), (-8.0, 6.4, 4.3), 33), 'side': ((-2.2, -6.6, 4.8), (-8.4, 5.6, 4.2), 33),
             'room': ((-6.0, 6.2, 1.95), (-10.0, 6.7, 1.35), 18), 'room_kitchen': ((-10.35, 8.75, 1.75), (-11.0, 5.3, 1.25), 18), 'room_up': ((-6.55, 5.0, 5.15), (-10.3, 8.1, 4.05), 18),
             'window_angle': ((-4.75, 7.55, 1.75), (-7.0, 5.55, 1.30), 24), 'window_back': ((-12.75, 5.45, 1.95), (-10.6, 7.3, 1.45), 24), 'window_up': ((-3.9, 6.5, 5.15), (-6.6, 9.2, 5.25), 24), 'window_end': ((-9.0, 10.5, 5.4), (-7.2, 7.6, 5.05), 24)}
    for k, (e, t, l) in views.items():
        if want(k):
            C.shoot(C.look_camera(e, t, l), P(k + '.png'), (800, 600) if k[:4] in ('room', 'wind') and not fast else r, min(s, 22) if k[:4] in ('room', 'wind') else s, exposure=0 if k[:4] == 'room' else .2 if k == 'close' or k[:6] == 'window' else .9)
    for a_, parts in (('room.png', ('room.png', 'room_kitchen.png', 'room_up.png')), ('window_angle.png', ('window_angle.png', 'window_back.png', 'window_up.png', 'window_end.png'))):
        if all(os.path.exists(P(q)) for q in parts) and want(parts[1][:-4]):
            C.strip([P(q) for q in parts], P(a_))
    if want('views'):
        c, R = (-8.5, 6.4, 4.0), 14.5
        sh = [((c[0] + R * math.cos(math.radians(d)), c[1] + R * math.sin(math.radians(d)), 5.2), c, 32) for d in (0, 45, 90, 135, 180, 225, 290)]
        C.views(P('views.png'), sh + [((c[0] + .3 * R, c[1] - .3 * R, c[2] + 1.15 * R), c, 34)], (400, 300) if fast else (640, 480), 12 if fast else 24, .95)
    tmp = os.path.join(os.environ.get('TMPDIR', '/tmp'), 'orbit_dojo')
    if '--orbit' in a:
        i, k = map(int, a[a.index('--orbit') + 1].split('/'))
        C.orbit(None, (-8.6, 6.4, 3.3), 12.5, 4.6, -100, part=(i, k), tmp=tmp, exposure=.55)
    if '--join' in a:
        C.join_orbit(tmp, P('orbit.mp4'))


if __name__ == '__main__':
    main()
