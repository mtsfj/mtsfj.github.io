"""The left arm of the crossing road (X -11 to -75, Y 24 to 53): its pavements, low houses and garden walls on both sides, a
street lamp, and the double bend planted with trees that ends the view; 7.3 m of road clear all along.

    blender -b --factory-startup -P tools/world/crossing_left.py -- [--glb] [--render DIR [--views a,b] [--samples N]]
"""
import functools
import os
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit  # noqa: E402
import around_lib as al  # noqa: E402
from around_lib import B, T_, Rz, WALK, YN, YF_, mat  # noqa: E402

GL = .12
house = functools.partial(al.house, tw=.38, tl=.52)         # (broader tiles: one walks here less)


def grey_house(col):
    """near row, by the lane: weatherboards, a latticed door, a room lit upstairs"""
    def more(b, S, H):
        al.lamp(b, S['front'], 2.3, 2.34, 10)
        al.ac(b, S['left'], -1.0, .0 + .30)
        al.meter(b, S['left'], 2.3, 1.5)
        al.pot(b, (-2.5, -.25, -.02), .15, None, .28, 'terra', 'green', 42, flowers='azalea')
        al.antenna(b, (1.0, 3.2, H + 1.4), 1.5)
    house(col, 'left_grey_house', (-21.5, YN, WALK), '+Y', 5.9, 6.6, 2, 2.7, 2.2, 'x', 26, 'tile', ('lap', 'grey'),
             front=[('door', .9, 0, 2.1, 2.1), ('koshi', -2.1, .6, .1, 2.05)], front2=[('win', -2.0, .6, -.4, 1.75, dict(inside='lit', rail='post', kind=0, watts=22)), ('win', .7, .6, 2.1, 1.75, dict(inside='curtain'))],
             left=[('win', -1.7, .9, -.3, 1.9, dict(inside='frost', hood='beam')), ('pdoor', .9, 0, 1.75, 2.0)], right2=[('win', -1.2, .6, .2, 1.7, dict(inside='curtain', cloth_='curtain_b'))], left2=[('win', -.6, .6, .8, 1.7, dict(inside='shoji'))],
             back=[('pdoor', 1.2, 0, 2.0, 2.0), ('win', -1.8, .8, -.2, 1.9, dict(inside='curtain'))], back2=[('win', -1.6, .6, .2, 1.7, dict(inside='curtain'))], seed=51, more=more)


def ochre_house(col):
    """near row: a low plaster house under a brown roof, its porch on two posts"""
    def more(b, S, H):
        T = S['front']
        al.slope(b, T_((1.4, -1.15, 2.30)) @ al.Rx(16), 2.5, 1.2, 'tile_brown', .29, .29, 4, True, .5)
        for u in (.35, 2.45):
            b.bar(u - .05, u + .05, -1.06, -.96, -.02, 2.36, 'post', .008, m=T)
        al.chochin(b, T, .45, 2.05, -.30, .34, .12, watts=8)
        al.gas(b, S['right'], -1.8)
        al.pot(b, (-2.3, -.25, -.02), .16, None, .34, 'glaze', 'bushy', 42)
    house(col, 'left_ochre_house', (-28.2, YN - .4, WALK), '+Y', 6.0, 6.0, 1, 2.7, 0, 'x', 28, 'tile_brown', ('plain', 'ochre'), front=[('door', .8, 0, 2.1, 2.1), ('win', -2.2, .7, -.4, 2.0, dict(inside='shoji', hood='beam'))],
             left=[('win', -.8, .9, .6, 1.9, dict(inside='curtain'))], back=[('win', -1.8, .7, .2, 2.0, dict(inside='curtain'))], seed=52, pent_=False, timber_=True, more=more)


def cycle_shop(col):
    """near row, the last before the bend: a bicycle shop of ribbed steel, closed"""
    def more(b, S, H):
        T = S['front']
        al.sign(b, T, -.6, 2.66, 3.2, .46, '自転車', 'navy', 'in_cream', -.05, .36)
        al.pipe(b, S['left'], [(-1.0, -.06, .1), (-1.0, -.06, 4.9)], .035, 'steel')
        al.ac(b, S['left'], 1.2, .30)
    house(col, 'left_cycle_shop', (-41.0, YN, WALK), '+Y', 5.8, 6.0, 2, 2.75, 2.1, 'y', 18, 'tin_red', ('tin', 'tin'), ('tin', 'tin'), front=[('shutter', -2.4, 0, 1.2, 2.4, dict(m_='shutter_b')), ('pdoor', 1.6, 0, 2.4, 2.05, dict(m_='navy'))],
             front2=[('win', -1.4, .6, 1.4, 1.7, dict(inside='curtain', sash=3, m_='steel', rail='iron'))], left=[('win', .5, 1.0, 1.6, 1.9, dict(inside='frost', m_='steel'))], right2=[('win', -.6, .6, .8, 1.7, dict(inside='curtain', m_='steel'))], right=[('win', -.6, 1.0, .8, 1.9, dict(inside='frost', m_='steel'))],
             seed=53, pent_=False, more=more, corner='steel', og=.25, oe=.3, footing=.2)


def rose_house(col):
    """far row: two plastered floors under blue tiles, its back to the drop"""
    def more(b, S, H):
        T = S['front']
        al.lamp(b, T, -1.15, 2.34, 10)
        al.ac(b, S['left'], .6, .30)
        al.meter(b, S['right'], -1.5, 1.5)
        al.awning(b, T, .1, 2.5, 2.60, .5, .2, 'curtain_b', 'linen')
        al.pot(b, (-2.75, -.25, -.02), .15, None, .30, 'terra', 'bushy', 42)
        al.pot(b, (-.55, -.25, -.02), .13, None, .24, 'glaze', 'green', 42, flowers='azalea')
    house(col, 'left_rose_house', (-21.2, YF_, WALK), '-Y', 6.1, 5.4, 2, 2.75, 2.3, 'x', 25, 'tile_blue', ('plain', 'rose'), front=[('door', -2.5, 0, -1.3, 2.1), ('win', .2, .55, 2.4, 2.15, dict(inside='lit', kind=1, watts=24, sash=2, cloth_='curtain'))],
             front2=[('win', -2.1, .7, -.7, 1.85, dict(inside='curtain', rail='iron')), ('win', .5, .7, 2.1, 1.85, dict(inside='curtain', rail='iron'))], left2=[('win', -.6, .7, .8, 1.8, dict(inside='curtain'))],
             right=[('win', .4, .9, 1.6, 1.9, dict(inside='curtain'))], back=[('win', -2.0, .5, -.2, 2.0, dict(inside='curtain')), ('pdoor', 1.2, 0, 2.0, 2.0)], back2=[('win', -1.8, .5, .2, 1.8, dict(inside='curtain', rail='iron'))], seed=54, pent_=False, timber_=True, more=more)


def smoke_house(col):
    """far row: one dark floor, its storm shutters drawn"""
    def more(b, S, H):
        al.ac(b, S['right'], .6, .30)
        al.pot(b, (.05, -.25, -.02), .15, None, .28, 'terra', 'green', 42)
        b.bar(-2.4, -.2, -.55, -.08, .34, .39, 'pale', .008)
        for u in (-2.3, -.3):
            b.bar(u - .04, u + .04, -.50, -.42, -.02, .34, 'post', .006)
    house(col, 'left_smoke_house', (-27.9, YF_ + .3, WALK), '-Y', 6.0, 5.2, 1, 2.7, 0, 'x', 29, 'tile', ('vert', 'smoke'), front=[('amado', -2.4, .1, -.2, 2.1), ('door', .8, 0, 2.2, 2.1)], left=[('win', -.6, .9, .8, 1.9, dict(inside='curtain'))],
             back=[('amado', -2.2, .1, .2, 2.1)], seed=55, pent_=False, more=more, batten='post')


def navy_house(col):
    """far row, before the bend: its gable to the road"""
    def more(b, S, H):
        al.lamp(b, S['front'], .55, 2.34, 9)
        al.meter(b, S['left'], -1.6, 1.5)
        al.ac(b, S['left'], .8, .30)
    house(col, 'left_navy_house', (-41.4, YF_, WALK), '-Y', 6.0, 5.6, 2, 2.7, 2.2, 'y', 27, 'tile', ('lap', 'navy'), front=[('door', .9, 0, 2.2, 2.1), ('koshi', -2.3, .6, -.4, 2.0)], front2=[('win', -.9, .55, .9, 1.75, dict(inside='shoji', rail='post', hood='beam'))],
             left=[('win', .6, .9, 1.9, 1.9, dict(inside='curtain'))], left2=[('win', -.7, .6, .7, 1.7, dict(inside='curtain', cloth_='curtain_r'))], right=[('win', -.6, .9, .8, 1.9, dict(inside='frost'))], right2=[('win', -.7, .6, .7, 1.7, dict(inside='curtain'))], back2=[('win', -.8, .6, .8, 1.7, dict(inside='curtain'))],
             seed=56, more=more)


def gardens(col):
    """the ground, the garden walls between the houses and what grows over them, the lamp, the bend"""
    b = B('left_ground', 57)
    al.arm_ground(b, -1)
    b.done(coll=col)
    b = B('left_walls', 58)
    T = T_((0, YF_, WALK))
    al.garden_wall(b, -17.9, -11.3, 1.6, 'block', T)                            # far row: a garden of concrete blocks
    al.pine(b, (-14.6, 47.6, GL), 4.6, 1.6, 3, 650, .13, .5)
    al.hedge(b, -17.6, -16.2, 46.2, 46.9, GL, 1.9, 'bushy', 40, .16)
    al.bush(b, (-12.5, 47.0, GL + .3), (.8, .7, .9), 80, 'azalea', .18)
    al.garden_wall(b, -38.2, -36.4, 1.8, 'plaster', T, seg=3)                   # a walled garden and its gate
    al.garden_wall(b, -34.2, -31.2, 1.8, 'plaster', T, seg=3)
    al.gate(b, T @ T_((-35.3, .05, 0)), 1.8, 2.15)
    al.tree(b, (-33.0, 48.4, GL), 5.2, 2.0, 'maple', 'bark', 1200, .25, (.3, -.5), .13, 6, seed=21, flat=.5)
    al.bush(b, (-37.2, 47.6, GL + .3), (.8, .8, .8), 80, 'bushy', .19)
    N = T_((0, YN, WALK)) @ Rz(180)                                              # near row: a bamboo fence and a tree
    al.garden_wall(b, 31.7, 37.8, 1.65, 'bamboo', N)
    al.tree(b, (-35.2, 23.6, GL), 6.0, 2.3, 'green', 'bark', 1300, .27, (-.3, .5), .15, 6, seed=22, flat=.65)
    al.bush(b, (-32.8, 24.8, GL + .3), (.8, .7, .8), 80, 'azalea', .19)
    al.garden_wall(b, 24.55, 25.1, 1.8, 'board', N @ T_((0, .3, 0)))
    al.garden_wall(b, 18.0, 18.5, 1.8, 'board', N @ T_((0, .3, 0)))
    al.garden_wall(b, -24.85, -24.3, 1.8, 'board', T @ T_((0, .3, 0)))
    b.done(coll=col)
    b = B('left_corner', 65)                                                      # the last garden before the bend, its fence
    al.garden_wall(b, 45.2, 61.0, 1.7, 'board', T_((0, YN + .1, WALK)) @ Rz(180))
    al.plate(b, -61.0, -45.2, YN - 7, YN, GL + .008, 'moss')
    for x, r, m_ in ((47.4, .9, 'bushy'), (51.5, .8, 'azalea'), (57.0, 1.0, 'green')):
        al.bush(b, (-x, YN - 1.3, GL + .6), (r, r * .8, r * 1.2), 70, m_, .22)
    b.done(coll=col)
    b = B('left_verges', 64)
    al.verges(b, col, -1, 61)
    b.done(coll=col)
    b = B('left_bend', 59)
    al.bend(b, -1, 61)
    b.done(coll=col)
    b = B('left_pole', 60)
    A = al.street_pole(b, (-25.3, 28.2, WALK), 7.4, 1.2, 180, 900, box=True)
    C = al.street_pole(b, (-44.0, 28.1, WALK), 7.2, None, 180, box=False)
    for i in range(4):
        al.wires(b, A(i), C(i), .5)
    al.wires(b, A(0, 1), (-21.0, 25.9, 5.2), .2, .008)
    al.wires(b, A(3, 1), (-27.0, 45.6, 3.6), .5, .008)
    b.done(coll=col)


def build(collection):
    al.LIGHT[0] = True
    for f in (grey_house, ochre_house, cycle_shop, rose_house, smoke_house, navy_house, gardens):
        f(collection)
    al.LIGHT[0] = False
    for o in collection.all_objects:
        o['kind'] = 'solid'
    return list(collection.all_objects)


VIEWS = {'arm': ((-6, 36, 1.6), (-50, 36, 2.4), 24), 'near': ((-24, 40, 1.6), (-31, 26, 2.3), 24), 'far': ((-20, 31, 1.6), (-30, 46, 2.3), 24), 'bend': ((-34, 37, 1.6), (-60, 36, 2.6), 24)}
if __name__ == '__main__':
    al.main('crossing_left', build, VIEWS)
