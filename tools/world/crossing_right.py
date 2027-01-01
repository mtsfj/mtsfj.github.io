"""The right arm of the crossing road (X 11 to 75, Y 24 to 64): the low wall and the lawn under the great cherry, houses, a
barber's and a storehouse, garden walls, a street lamp, and the double bend planted with trees that ends the view; 7.3 m of
road clear all along.

    blender -b --factory-startup -P tools/world/crossing_right.py -- [--glb] [--render DIR [--views a,b] [--samples N]]
"""
import functools
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit  # noqa: E402
import around_lib as al  # noqa: E402
from around_lib import B, T_, Rx, Rz, WALK, YN, YF_, FARK, mat  # noqa: E402

GL = .12
house = functools.partial(al.house, tw=.38, tl=.52)         # (broader tiles: one walks here less)


def barber(col):
    """near row, by the lane: a small barber's of plaster, closed, its striped pole still"""
    def more(b, S, H):
        T = S['front']
        al.sign(b, T, -.6, 2.50, 2.0, .48, '理髪店', 'white_metal', 'in_blue', -.04, .33, frame_='steel')
        for z in (1.15, 2.05):                                                    # the pole: its two caps, its drum, its bands
            b.lathe([(0, -.05), (.10, -.05), (.10, .05), (0, .05)], mat('zinc'), 12, m=T @ T_((-2.55, -.20, z)))
        b.lathe([(.075, 1.2), (.075, 2.0)], mat('linen'), 12, m=T @ T_((-2.55, -.20, 0)), tone=1.0)
        for k, c in enumerate(('in_red', 'in_blue')):
            for j in range(2):
                b.tube([(.077 * math.cos(a), .077 * math.sin(a), 1.22 + .76 * i / 16) for i in range(17) for a in (i * .62 + math.pi * (k / 2 + j),)], .022, mat(c), 4, m=T @ T_((-2.55, -.20, 0)), caps=False)
        b.slab(-2.58, -2.52, -.14, 0, 1.12, 1.18, 'zinc', T)
        b.slab(-2.58, -2.52, -.14, 0, 2.02, 2.08, 'zinc', T)
        al.ac(b, S['left'], .9, .30)
        al.meter(b, S['left'], -1.8, 1.5)
        al.pot(b, (.75, -.25, -.02), .15, None, .30, 'terra', 'bushy', 42)
    house(col, 'right_barber', (21.4, YN, WALK), '+Y', 5.9, 6.2, 2, 2.7, 2.25, 'x', 0, 'tile', ('plain', 'cream'), ('plain', 'cream'), corner='steel', flat=True, pent_=False,
          front=[('win', -2.1, .55, .4, 2.1, dict(inside='curtain', cloth_='linen', m_='steel', sash=3)), ('pdoor', 1.1, 0, 2.0, 2.1, dict(m_='white_metal', light=True))], front2=[('win', -2.0, .7, -.4, 1.85, dict(inside='curtain', m_='steel', rail='iron')), ('win', .5, .7, 2.0, 1.85, dict(inside='lit', m_='steel', kind=0, watts=20, cloth_='curtain_b'))],
          left=[('win', -.5, 1.0, .5, 1.9, dict(inside='frost', m_='steel'))], left2=[('win', -.8, .7, .8, 1.8, dict(inside='curtain', m_='steel'))], right=[('win', -.5, 1.0, .5, 1.9, dict(inside='frost', m_='steel'))], right2=[('win', -.8, .7, .8, 1.8, dict(inside='curtain', m_='steel'))],
          back=[('pdoor', 1.2, 0, 2.0, 2.0), ('win', -1.8, .8, -.2, 1.9, dict(inside='curtain', m_='steel'))], back2=[('win', -1.6, .6, .2, 1.7, dict(inside='curtain', m_='steel'))], seed=71, more=more, footing=.2)


def green_house(col):
    """near row: green painted boards, the gable to the road"""
    def more(b, S, H):
        al.lamp(b, S['front'], -.95, 2.34, 10)
        al.gas(b, S['left'], .6)
        al.pot(b, (2.5, -.25, -.02), .16, None, .32, 'glaze', 'green', 42, flowers='azalea')
        al.antenna(b, (.0, 3.2, H + 1.45), 1.4)
    house(col, 'right_green_house', (28.9, YN, WALK), '+Y', 5.8, 6.4, 2, 2.65, 2.15, 'y', 28, 'tile', ('lap', 'green_wood'), front=[('door', -2.3, 0, -1.1, 2.1), ('koshi', .1, .6, 2.2, 2.0)], front2=[('win', -.95, .55, .95, 1.75, dict(inside='curtain', rail='post', hood='beam', cloth_='curtain_r'))],
          left=[('win', -1.6, .9, -.3, 1.9, dict(inside='frost'))], left2=[('win', -.7, .6, .7, 1.7, dict(inside='curtain'))], right=[('win', .4, .9, 1.7, 1.9, dict(inside='curtain'))], right2=[('win', -.7, .6, .7, 1.7, dict(inside='shoji'))],
          back=[('win', -1.8, .8, -.2, 1.9, dict(inside='frost'))], back2=[('win', -.8, .6, .8, 1.7, dict(inside='curtain'))], seed=72, more=more)


def white_store(col):
    """near row, before the bend: a storehouse, white plaster over black boards"""
    def more(b, S, H):
        for k in ('front', 'left', 'right', 'back'):
            L = 5.0 if k in ('front', 'back') else 5.8
            b.slab(-L / 2 - .07, L / 2 + .07, -.085, .0, 2.16, 2.28, 'white', S[k])
        for T in (S['front'], S['right'], S['left']):
            b.slab(-.50, .50, -.10, 0, 3.38, 3.48, 'white', T)
            b.slab(-.36, .36, .0, .02, 3.5, 4.3, 'ink', T)
            for i in range(5):
                b.slab(-.25 + i * .125 - .012, -.25 + i * .125 + .012, -.03, -.01, 3.48, 4.32, 'iron', T)
            for s in (-1, 1):
                b.slab(*sorted((0, s * .42)), -.08, 0, .02, .84, 'white', T @ T_((s * .38, -.03, 3.48)) @ Rz(-25 * s))
        T = S['front']
        for s in (-1, 1):
            for i in range(4):
                b.slab(s * (.01 + .17 * i) + s * .002, s * (.01 + .17 * (i + 1)), -.03, .0, .34, 2.02, 'brown', T, along=2)
            for z in (.55, 1.25, 1.85):
                b.slab(*sorted((s * .02, s * .69)), -.045, -.03, z - .03, z + .03, 'iron', T)
        b.bar(-.85, .85, -.5, -.08, -.02, .20, 'stone', .02, m=T)
    house(col, 'right_white_store', (40.7, YN - .3, WALK), '+Y', 5.0, 5.8, 2, 1.9, 2.45, 'y', 30, 'tile', ('vert', 'smoke'), ('plain', 'white'), seed=73, pent_=False, more=more, og=.36, oe=.42)


def brown_house(col):
    """far row, past the cherry's lawn: a broad low roof, one warm window"""
    def more(b, S, H):
        T = S['front']
        al.slope(b, T_((-1.55, -1.15, 2.28)) @ Rx(16), 2.3, 1.2, 'tile', .33, .33, 3, True, .5)
        for u in (-2.5, -.6):
            b.bar(u - .05, u + .05, -1.06, -.96, -.02, 2.34, 'post', .008, m=T)
        al.lamp(b, T, -.60, 2.1, 9)
        al.ac(b, S['right'], -.6, .30)
        al.pot(b, (2.55, -.25, -.02), .16, None, .34, 'terra', 'bushy', 42)
    house(col, 'right_brown_house', (28.6, YF_ + .35, WALK), '-Y', 6.2, 5.3, 1, 2.65, 0, 'x', 29, 'tile_brown', ('lap', 'brown'), front=[('door', -2.1, 0, -.95, 2.1), ('win', .2, .5, 2.2, 2.0, dict(inside='lit', kind=1, watts=22, hood='beam', cloth_='linen'))], left=[('win', -.6, .9, .8, 1.9, dict(inside='curtain'))],
          right=[('win', .6, .9, 1.9, 1.9, dict(inside='frost'))], back=[('amado', -2.0, .1, .4, 2.1)], seed=74, pent_=False, more=more)


def mist_house(col):
    """far row, before the bend: pale plaster over boards, an open gallery upstairs"""
    def more(b, S, H):
        T, z = S['front'], .32 + 2.7
        b.slab(-2.7, 2.7, -.85, 0, z - .10, z - .02, 'beam', T)
        b.bar(-2.75, 2.75, -.88, -.80, z + .78, z + .86, 'post', .008, m=T)
        b.slab(-2.7, 2.7, -.86, -.82, z + .06, z + .11, 'post', T)
        for i in range(25):
            u = -2.66 + 5.32 * i / 24
            b.slab(u - .016, u + .016, -.855, -.825, z + .1, z + .78, 'post', T, skip='z0 z1')
        for u in (-2.65, 0, 2.65):
            b.slab(u - .05, u + .05, -.86, -.76, -.02, z - .1, 'post', T, along=2)
        al.meter(b, S['left'], -1.3, 1.5)
        al.ac(b, S['left'], .8, .30)
    house(col, 'right_mist_house', (40.9, YF_ + .5, WALK), '-Y', 6.0, 5.0, 2, 2.7, 2.3, 'x', 25, 'tile_blue', ('lap', 'smoke'), ('plain', 'mist'), front=[('door', 1.0, 0, 2.3, 2.1), ('koshi', -2.3, .6, -.1, 2.05)], front2=[('win', -2.2, .1, -.2, 1.9, dict(inside='shoji', sill=False)), ('win', .4, .1, 2.2, 1.9, dict(inside='curtain', sill=False))],
          left=[('win', -.6, .9, .8, 1.9, dict(inside='frost'))], left2=[('win', -.7, .6, .7, 1.7, dict(inside='curtain'))], right=[('win', -.6, .9, .8, 1.9, dict(inside='curtain'))], right2=[('win', -.7, .6, .7, 1.7, dict(inside='curtain', cloth_='curtain_r'))], back2=[('win', -1.0, .5, 1.0, 1.8, dict(inside='curtain'))],
          seed=75, pent_=False, timber_=True, more=more)


def gardens(col):
    """the ground, the cherry's lawn behind its low wall, the garden walls, the lamp, the bend"""
    b = B('right_ground', 77)
    al.arm_ground(b, 1)
    b.done(coll=col)
    b = B('right_walls', 78)
    T = T_((0, YF_, WALK))
    # the lawn of the great cherry (its own bed of earth lies at X 9.3 to 23.5, Y 48 to 62): a low stone wall, a rail, two benches
    lawn = lambda u, v: (10.9 + 14.2 * u, 46.1 + 19 * v, .125 + .05 * np.sin(u * 9) * np.sin(v * 7) - 2.2 * np.clip((v - .84) / .16, 0, 1) ** 2)
    b.sheet(lawn, 12, 14, mat('moss'), edge=False)
    for (x0, x1) in ((11.3, 16.6), (18.8, 24.9)):
        n = round((x1 - x0) / .75)
        for i in range(n):
            b.bar(x0 + (x1 - x0) * i / n + .004, x0 + (x1 - x0) * (i + 1) / n - .004, -.02, .32, -.1, .42, 'stone_dark', .03, m=T, jit=.012)
        b.bar(x0 - .03, x1 + .03, -.05, .35, .42, .50, 'stone', .015, m=T)
        for i in range(round((x1 - x0) / 1.2) + 1):
            u = x0 + .1 + (x1 - x0 - .2) * i / round((x1 - x0) / 1.2)
            b.slab(u - .035, u + .035, .11, .18, .5, 1.02, 'post', T, along=2)
        for z in (.72, .96):
            b.tube([(x0 + .05, .145, z), (x1 - .05, .145, z)], .028, mat('bamboo'), 6, m=T)
    for s in (16.65, 18.75):                                                      # the way in, between two posts
        b.bar(s - .13, s + .13, .0, .26, -.1, 1.25, 'granite', .02, m=T)
        b.lathe([(.17, 0), (0, .12)], mat('granite'), 4, m=T @ T_((s, .13, 1.25)) @ Rz(45))
    al.flags(b, 17.1, 18.3, .5, 3.9, .0, .62, 'stone', T)
    for x in (13.6, 21.6):
        M = T @ T_((x, 1.7, -.03))
        for y in (-.14, 0, .14):
            b.slab(-.8, .8, y - .055, y + .055, .40, .44, 'pale', M)
        for u in (-.6, .6):
            b.slab(u - .05, u + .05, -.18, .18, 0, .40, 'granite', M)
    al.hedge(b, 24.3, 24.95, 46.5, 51.8, GL, 1.5, 'bushy', 34, .17)
    al.grass(b, 11.5, 24.0, 46.6, 50.0, .12, 260, size=.13)
    P = np.random.default_rng(3)
    b.leaves(np.stack([P.uniform(11.5, 24.5, 260), P.uniform(43.9, 49.5, 260), np.full(260, WALK + .03)], 1), .045, 'blossom', .97)
    al.garden_wall(b, 32.2, 37.4, 1.75, 'plaster', T, seg=3)                     # a long garden wall, a pine over it
    al.pine(b, (35.4, 47.7, GL), 5.0, 1.8, 8, 750, .14, .6)
    al.bush(b, (33.2, 47.1, GL + .5), (.9, .7, 1.2), 130, 'bushy', .17)
    N = T_((0, YN, WALK)) @ Rz(180)                                              # near row: blocks, and a hedge with its tree
    al.garden_wall(b, -37.9, -32.1, 1.6, 'block', N)
    al.tree(b, (35.6, 23.4, GL), 5.4, 2.3, 'blossom', 'bark_c', 3600, .10, (.3, .4), .15, 6, seed=31, flat=.62)
    al.bush(b, (33.4, 24.8, GL + .3), (.9, .8, .9), 130, 'green', .17)
    al.garden_wall(b, -25.9, -24.5, 1.8, 'board', N @ T_((0, .3, 0)))
    al.garden_wall(b, 24.95, 25.4, 1.8, 'board', T @ T_((0, .4, 0)))
    b.done(coll=col)
    b = B('right_corner', 83)                                                      # the last garden before the bend, its fence
    al.garden_wall(b, -61.0, -45.2, 1.7, 'board', T_((0, YN + .1, WALK)) @ Rz(180))
    al.plate(b, 45.2, 61.0, YN - 7, YN, GL + .008, 'moss')
    for x, r, m_ in ((47.4, .9, 'bushy'), (51.5, .8, 'azalea'), (57.0, 1.0, 'green')):
        al.bush(b, (x, YN - 1.3, GL + .6), (r, r * .8, r * 1.2), 70, m_, .22)
    b.done(coll=col)
    b = B('right_verges', 82)
    al.verges(b, col, 1, 91, (26.5, 42.0), (26.6, 40.5))
    b.done(coll=col)
    b = B('right_bend', 79)
    al.bend(b, 1, 91, ('green', 'cedar'))
    b.done(coll=col)
    b = B('right_pole', 80)
    A = al.street_pole(b, (25.4, 28.2, WALK), 7.4, 1.2, 180, 900, box=True)
    C = al.street_pole(b, (44.2, 28.1, WALK), 7.2, None, 180, box=False)
    for i in range(4):
        al.wires(b, A(i), C(i), .5)
    al.wires(b, A(3, 1), (21.6, 25.9, 5.4), .2, .008)
    al.wires(b, A(0, 1), (28.2, 46.1, 3.4), .5, .008)
    b.done(coll=col)


def build(collection):
    al.LIGHT[0] = True
    for f in (barber, green_house, white_store, brown_house, mist_house, gardens):
        f(collection)
    al.LIGHT[0] = False
    for o in collection.all_objects:
        o['kind'] = 'solid'
    return list(collection.all_objects)


VIEWS = {'arm': ((6, 36, 1.6), (50, 36, 2.4), 24), 'near': ((24, 40, 1.6), (31, 26, 2.3), 24), 'far': ((20, 31, 1.6), (30, 46, 2.3), 24), 'bend': ((34, 37, 1.6), (60, 36, 2.6), 24)}
if __name__ == '__main__':
    al.main('crossing_right', build, VIEWS)
