"""The street behind the painting's place (Y -1 to -50): what one sees on turning round. The road and the pavements are the
street's own (tools/world/street.py lays them down to Y -40); here stand the houses and the closed shops of both sides, the
garden wall and its pine, the second street lamp and the wires, and at the end, as at the painted end, a paved place and a
white railing over the far town (far_ring.py) and its hills. Calmer and darker than the painted side.

    blender -b --factory-startup -P tools/world/behind.py -- [--glb] [--render DIR [--views a,b] [--samples N]]

build(collection) fills the collection given. No lamp of it reaches past Y 3 (the painting's road starts at Y 6.7).
"""
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit  # noqa: E402
import around_lib as al  # noqa: E402
from around_lib import B, T_, Rx, Ry, Rz, I4, mat, WALK, XL, XR  # noqa: E402

GL = .12                                             # (the blocks' ground, the street's: street_ground)


# ---------------------------------------------------------------- the left row, in the last red of the sky
def old_house(col):
    """the long wooden townhouse: latticed bays below, plaster and an open-curtained room above"""
    def more(b, S, H):
        T = S['front']
        al.lamp(b, T, 1.02, 2.38, 13)
        al.meter(b, S['left'], -2.6, 1.5)
        al.ac(b, S['right'], 1.0, .30)
        al.vent(b, S['right'], -1.2, 2.1)
        al.gas(b, S['back'], 1.6)
        for i, (u, r, p) in enumerate(((-2.85, .15, .24), (-2.4, .12, .30), (.72, .14, .26))):
            al.pot(b, (u, -.24, -.02), r, None, p, ('terra', 'glaze', 'terra')[i], ('green', 'bushy', 'green')[i], 58, flowers='azalea' if i == 0 else None)
        b.bar(2.86, 3.00, -.06, -.04, 1.75, 2.20, 'pale', .005)              # the name plate by the door, 井上 (Inoue)
        b.text('井上', .13, mat('ink'), (2.93, -.06, 1.975), .003, 0, .001, vertical=True)
        for u in (-1.5, -.5):                                                 # the bench folded against the bay
            b.slab(u - .03, u + .03, -.34, -.28, .0, .36, 'post')
        b.bar(-1.7, -.3, -.42, -.08, .36, .40, 'pale', .008)
    return al.house(col, 'behind_old_house', (XL, -4.35, WALK), '+X', 6.1, 7.4, 2, 2.75, 2.15, 'x', 25, 'tile', ('vert', 'smoke'), {'front': ('plain', 'cream'), 'left': ('lap', 'smoke'), 'right': ('lap', 'smoke'), 'back': ('lap', 'smoke')},
                    front=[('koshi', -2.75, .18, -.05, 2.2), ('door', 1.25, .0, 2.75, 2.15), ('win', .35, 1.15, .85, 2.0, dict(sash=1, inside='frost', sill=False))],
                    front2=[('win', -2.3, .55, -.5, 1.75, dict(inside='lit', rail='post', kind=1, watts=24, cloth_='linen')), ('win', .6, .55, 2.3, 1.75, dict(inside='shoji', rail='post'))],
                    left2=[('win', -.6, .6, .7, 1.7, dict(inside='shoji'))],
                    right2=[('win', -2.0, .6, -.8, 1.7, dict(inside='curtain', cloth_='curtain_b'))],
                    back=[('door', -2.4, .0, -.8, 2.1), ('win', .5, .9, 2.0, 2.0, dict(inside='frost'))], back2=[('amado', -2.2, .2, .2, 1.9), ('win', 1.1, .6, 2.3, 1.7, dict(inside='curtain'))],
                    seed=11, timber_=True, more=more)


def garden(col):
    """a garden behind its earthen wall: the roofed gate, the pine over the coping, the lit paper of a low house at the back"""
    b = B('behind_garden', 12)
    x = XL + .10
    F = T_((x, -11.0, WALK)) @ Rz(90)                                        # (along the street, u towards +Y)
    al.garden_wall(b, -3.15, -.05, 1.85, 'plaster', F)
    al.garden_wall(b, 2.05, 3.15, 1.85, 'plaster', F)
    al.gate(b, F @ T_((1.0, .05, 0)), 1.9, 2.2)
    b.bar(.25, 1.75, -.42, -.10, -.02, .07, 'stone', .015, m=F)
    al.chochin(b, F, 2.22, 1.92, -.30, .36, .12, watts=7)
    b.bar(2.16, 2.28, -.17, -.145, 1.2, 1.6, 'pale', .005, m=F)
    b.text('森', .10, mat('ink'), (2.22, -.17, 1.44), .003, 0, .001, m=F)
    al.plate(b, x - 7.5, x - .15, -14.1, -7.9, GL + .01, 'moss')
    al.flags(b, -.45, .45, .5, 5.0, .03, .66, 'stone', F @ T_((1.0, 0, 0)))
    al.pine(b, (x - 1.35, -12.5, GL), 5.0, 1.75, 5, 1150, .15, .75)
    al.bush(b, (x - 1.2, -10.2, GL + .25), (.62, .62, .5), 330, 'bushy')
    al.bush(b, (x - 1.9, -11.2, GL + .2), (.5, .5, .42), 240, 'azalea')
    al.bush(b, (x - 1.1, -13.5, GL + .25), (.55, .5, .5), 240, 'green')
    for c, s in (((-2.5, -12.0), .34), ((-2.9, -12.5), .22), ((-.9, -9.0), .26)):   # garden stones
        b.lathe([(s, 0), (s * 1.05, s * .5), (s * .7, s * .95), (0, s * 1.1)], mat('stone_dark'), 9, m=T_((x + c[0], c[1], GL - .05)), rib=lambda t, z: 1 + .16 * math.sin(3 * t + z * 9))
    stone_lantern(b, (x - 2.3, -8.9, GL), .72, 0)
    ob = b.done(coll=col)

    al.LIGHT[0] = True

    def more(b, S, H):
        al.slope(b, T_((0, -1.55, 2.28)) @ Rx(14), 5.6, 1.6, 'tile', .33, .36, 3, True, .5)
        for u in (-2.6, 0, 2.6):
            b.bar(u - .05, u + .05, -1.45, -1.35, 0, 2.38, 'post', .008)
        b.bar(-2.8, 2.8, -1.05, .0, .34, .39, 'pale', .008)
        b.bar(.5, 1.5, -1.5, -1.12, .0, .16, 'stone', .02)
    al.house(col, 'behind_garden_house', (XL - 5.3, -11.0, GL), '+X', 5.8, 4.6, 1, 2.55, 0, 'x', 27, 'tile', ('plain', 'ochre'),
             front=[('hole', -2.5, .06, 1.0, 2.05), ('win', 1.5, .9, 2.5, 1.9, dict(inside='curtain'))], left=[('win', -.6, .9, .6, 1.9, dict(inside='frost'))], right=[('win', -.6, .9, .6, 1.9, dict(inside='curtain'))],
             back=[('pdoor', -2.3, 0, -1.5, 2.0), ('win', 0, .9, 1.4, 1.9, dict(inside='frost'))], seed=13, pent_=False, timber_=True, tw=.46, tl=.58,
             more=lambda b, S, H: (more(b, S, H), al.frame(b, S['front'], (-2.5, .38, 1.0, 2.37), 'post'), al.shoji(b, S['front'], (-2.45, .40, .95, 2.34), .05, 'post', 4, 5, True, 'washi'),
                                   b.light((-.7, -.9, 1.2), 9, (1.0, .55, .25), .5)))
    al.LIGHT[0] = False
    return ob


def tofu_shop(col):
    """the tofu maker's, closed for the night: its shutter down, its board, its tub and crates"""
    def more(b, S, H):
        T = S['front']
        al.sign(b, T, -.55, 2.90, 2.3, .46, '豆腐店', 'pale', 'ink', -.055, .33)
        al.awning(b, T, -2.05, .95, 2.46, .55, .22, 'indigo', 'linen')
        for x in (-1.45, .35):
            b.lathe([(.0, 0), (.10, 0), (.115, .012), (.05, .06), (.02, .08), (0, .08)], mat('ink'), 12, m=T @ T_((x, -.40, 3.52)))
            b.tube([(x, -.03, 3.46), (x, -.24, 3.68), (x, -.40, 3.60)], .010, mat('ink'), 5, m=T)
            b.light(T @ Vector((x, -.42, 3.48)), 7, (1.0, .66, .40), .05)
        for i, (x, y, z) in enumerate(((1.95, -.28, -.02), (1.95, -.28, .27), (1.50, -.26, -.02))):    # crates
            for q in range(3):
                b.slab(x - .2, x + .2, y - .15, y - .135, z + .02 + q * .09, z + .08 + q * .09, 'in_blue', T)
                b.slab(x - .2, x + .2, y + .135, y + .15, z + .02 + q * .09, z + .08 + q * .09, 'in_blue', T)
                b.slab(x - .2, x - .185, y - .135, y + .135, z + .02 + q * .09, z + .08 + q * .09, 'in_blue', T)
                b.slab(x + .185, x + .2, y - .135, y + .135, z + .02 + q * .09, z + .08 + q * .09, 'in_blue', T)
            b.slab(x - .19, x + .19, y - .14, y + .14, z, z + .02, 'in_blue', T)
        b.lathe([(0, .02), (.23, .02), (.24, 0), (.27, .44), (.285, .45), (.285, .48), (.25, .48), (.24, .10), (0, .10)], mat('new'), 20, m=T @ T_((-2.42, -.33, -.02)))
        for z in (.10, .34):
            b.lathe([(.262, 0), (.272, .0), (.275, .035), (.264, .035)], mat('bamboo'), 20, m=T @ T_((-2.42, -.33, -.02 + z)))
        al.ac(b, S['left'], -1.6, .30)
        al.pipe(b, S['left'], [(1.0, -.05, .2), (1.0, -.05, 3.2), (1.4, -.05, 3.2), (1.4, -.05, 5.2)])
        al.meter(b, S['left'], 2.2, 1.5)
        b.tube([(-1.1, 5.4, H + 1.0), (-1.1, 5.4, H + 2.1)], .09, mat('zinc'), 10)
        b.lathe([(.05, .0), (.17, .04), (.0, .16)], mat('zinc'), 10, m=T_((-1.1, 5.4, H + 2.12)))
    return al.house(col, 'behind_tofu_shop', (XL, -17.35, WALK), '+X', 5.5, 7.0, 2, 2.95, 2.2, 'y', 27, 'tile_blue', {'front': ('plain', 'mist'), 'left': ('lap', 'grey'), 'right': ('lap', 'grey'), 'back': ('lap', 'grey')}, ('lap', 'navy'),
                    front=[('shutter', -2.05, .0, .95, 2.4, dict(m_='shutter_g')), ('pdoor', 1.4, .0, 2.3, 2.05, dict(m_='green_wood'))],
                    front2=[('win', -1.5, .65, .1, 1.85, dict(inside='curtain', rail='iron', cloth_='curtain_b', hood='beam')), ('win', .8, .75, 1.7, 1.7, dict(inside='frost', sash=1))],
                    left=[('win', .4, 1.0, 1.5, 1.9, dict(inside='frost'))], left2=[('win', -1.2, .6, .4, 1.7, dict(inside='curtain', hood='beam'))], right2=[('win', -.6, .6, .8, 1.7, dict(inside='curtain'))],
                    back=[('pdoor', -1.9, 0, -1.0, 2.0), ('win', .3, .9, 1.7, 1.9, dict(inside='frost'))], back2=[('win', -.8, .6, .8, 1.7, dict(inside='curtain'))], seed=14, pent_=False, more=more, og=.5, oe=.55)


def storehouse(col):
    """the white storehouse: thick plaster over black boards, its heavy shuttered window"""
    def more(b, S, H):
        for k in ('front', 'left', 'right', 'back'):
            L = 4.9 if k in ('front', 'back') else 5.6
            b.bar(-L / 2 - .07, L / 2 + .07, -.085, .0, 2.16, 2.30, 'white', .012, m=S[k])      # the plaster's drip course
            n = round(L / .9)
            for i in range(n + 1):
                u = -L / 2 + L * i / n
                b.slab(u - .035, u + .035, -.03, 0, .32, 2.16, 'post', S[k], along=2)
        for T, u, z in ((S['front'], 0, 3.55), (S['left'], .4, 3.45), (S['back'], 0, 3.5)):        # the window, its two thick plaster leaves
            b.bar(u - .52, u + .52, -.12, 0, z - .10, z, 'white', .02, m=T)
            b.bar(u - .48, u + .48, -.08, 0, z + .88, z + .98, 'white', .02, m=T)
            b.slab(u - .36, u + .36, .0, .02, z + .02, z + .86, 'ink', T)
            for i in range(6):
                b.slab(u - .30 + i * .12 - .012, u - .30 + i * .12 + .012, -.03, -.01, z, z + .88, 'iron', T)
            for s in (-1, 1):
                M = T @ T_((u + s * .38, -.03, z)) @ Rz(-28 * s)
                for q in range(3):
                    b.bar(*sorted((s * .0, s * (.44 - .05 * q))), -.05 - .035 * q, -.035 * q, .02 + .03 * q, .86 - .03 * q, 'white', .012, m=M)
        T = S['front']
        for s in (-1, 1):                                                        # the door's leaves, their ironwork
            for i in range(5):
                b.slab(s * .02 + s * .145 * i + (.002 if s > 0 else -.002), s * .02 + s * .145 * (i + 1), -.03, .0, .34, 2.06, 'smoke', T, along=2)
            for z in (.5, 1.2, 1.9):
                b.bar(*sorted((s * .03, s * .74)), -.05, -.03, z - .035, z + .035, 'iron', .004, m=T)
        b.bar(-.16, .16, -.085, -.05, 1.14, 1.26, 'iron', .006, m=T)
        b.bar(-.9, .9, -.55, -.08, -.02, .22, 'stone', .025, m=T)
        al.pipe(b, S['right'], [(2.4, -.06, .1), (2.4, -.06, 4.4)], .035, 'steel')
    return al.house(col, 'behind_storehouse', (XL - .35, -23.2, WALK), '+X', 4.9, 5.6, 2, 1.9, 2.5, 'x', 30, 'tile', ('vert', 'smoke'), ('plain', 'white'), corner='post', front=(), seed=15, pent_=False, more=more, og=.38, oe=.45, footing=.34)


# ---------------------------------------------------------------- the right row, in the cool shade
def plaster_house(col):
    """a plaster house under tiles: the lit room behind its lattice, its porch lamp"""
    def more(b, S, H):
        T = S['front']
        al.lamp(b, T, -1.05, 2.32, 11)
        al.ac(b, S['right'], -.8, .30)
        al.ac(b, T @ T_((0, 0, 0)), 2.25, 3.25, feet=False)
        for x in (1.95, 2.5):
            b.slab(x - .02, x + .02, -.40, 0, 3.20, 3.25, 'zinc', T)
        al.meter(b, S['left'], 2.3, 1.5)
        al.pipe(b, S['left'], [(-.6, -.05, .2), (-.6, -.05, 2.95), (.2, -.05, 2.95), (.2, -.05, 4.8)])
        al.vent(b, S['left'], 1.0, 2.2)
        al.antenna(b, (1.4, 3.6, H + 1.45), 1.7)
        for i, (u, r, p) in enumerate(((.3, .16, .30), (.75, .12, .22), (2.55, .15, .34))):
            al.pot(b, (u, -.24, -.02), r, None, p, ('glaze', 'terra', 'terra')[i], ('bushy', 'green', 'green')[i], 58, flowers='azalea' if i == 1 else None)
        b.bar(-.95, -.67, -.13, 0, 1.15, 1.45, 'tin_red', .012, m=T)               # the letter box
        b.slab(-.92, -.70, -.135, -.13, 1.36, 1.38, 'ink', T)
        for u in (-.95, -.67):
            b.slab(u - .01, u + .01, -.10, -.08, 0, 1.15, 'ink', T)
    return al.house(col, 'behind_plaster_house', (XR, -4.25, WALK), '-X', 5.9, 7.0, 2, 2.7, 2.4, 'x', 27, 'tile', ('plain', 'mist'), ('plain', 'cream'),
                    front=[('door', -2.6, .0, -1.2, 2.1), ('koshi', .25, .62, 2.55, 2.05, dict(back='lit', pitch=.11))],
                    front2=[('win', -2.2, .75, -.6, 1.95, dict(inside='curtain', rail='iron', cloth_='curtain_r')), ('win', .5, .75, 1.6, 1.95, dict(inside='shoji', hood='beam'))],
                    left=[('win', -2.2, 1.0, -1.1, 2.0, dict(inside='frost'))], left2=[('win', -.9, .7, .5, 1.9, dict(inside='curtain', hood='beam'))],
                    right2=[('win', -1.6, .7, -.4, 1.9, dict(inside='frost'))],
                    back=[('pdoor', 1.5, 0, 2.35, 2.0), ('win', -2.1, .5, -.3, 2.05, dict(inside='curtain'))], back2=[('win', -2.0, .6, -.4, 1.9, dict(inside='curtain', rail='iron')), ('win', .9, .8, 1.9, 1.8, dict(inside='frost'))],
                    seed=21, timber_=True, more=more)


def cleaner(col):
    """the cleaner's: a small concrete shop of the sixties, its shutter down, its plain sign, linen behind the upper panes"""
    def more(b, S, H):
        T = S['front']
        b.bar(-2.3, 2.3, -.20, 0, 2.62, 3.20, 'white_metal', .02, m=T)
        b.slab(-2.3, 2.3, -.205, -.20, 2.62, 2.68, 'in_blue', T)
        b.slab(-2.3, 2.3, -.205, -.20, 3.14, 3.20, 'in_blue', T)
        b.text('クリーニング', .30, mat('in_blue'), (0, -.20, 2.91), .012, 0, .004, m=T)
        b.slab(-2.35, 2.35, -.62, 0, 2.50, 2.56, 'concrete', T)
        al.ac(b, S['right'], -1.5, .30)
        al.pipe(b, S['right'], [(2.3, -.07, .1), (2.3, -.07, H - .1)], .045, 'pvc')
        al.meter(b, S['right'], 1.6, 1.5)
        b.lathe([(0, 0), (.50, 0), (.52, .03), (.52, .80), (.44, .98), (.16, 1.04), (0, 1.04)], mat('white_metal'), 18, m=T_((.9, 3.9, H + .62)))     # the water tank on the roof
        for x in (.5, 1.3):
            for y in (3.5, 4.3):
                b.slab(x - .03, x + .03, y - .03, y + .03, H, H + .62, 'zinc')
        b.slab(.4, 1.4, 3.4, 4.4, H + .58, H + .62, 'zinc')
        for i in range(8):                                                       # the drying racks' rails
            b.slab(-2.2 + i * .3, -2.18 + i * .3, 2.0, 2.02, H, H + 1.5, 'zinc') if i in (0, 7) else None
        b.slab(-2.2, -.08, 2.0, 2.02, H + 1.46, H + 1.5, 'zinc')
        al.pot(b, (-2.05, -.24, -.02), .15, None, .30, 'terra', 'bushy', 58)
        al.pot(b, (1.75, -.24, -.02), .13, None, .24, 'glaze', 'green', 58)
        b.bar(-1.35, 1.35, -.30, .02, -.14, .04, 'concrete', .012, m=T)
    return al.house(col, 'behind_cleaner', (XR, -10.35, WALK), '-X', 4.9, 6.2, 2, 2.75, 2.35, 'x', 0, 'tile', ('plain', 'concrete'), ('plain', 'rose'), corner='concrete', flat=True,
                    front=[('shutter', -1.35, .0, 1.35, 2.15, dict(m_='shutter', box=.0001 + .24)), ('pdoor', 1.55, .0, 2.3, 2.05, dict(m_='navy'))],
                    front2=[('win', -2.05, .65, .05, 1.85, dict(inside='curtain', cloth_='linen', m_='steel', sash=3)), ('win', .7, .65, 2.0, 1.85, dict(inside='curtain', cloth_='linen', m_='steel'))],
                    left2=[('win', -1.0, .7, .4, 1.8, dict(inside='curtain', m_='steel'))], right2=[('win', -1.0, .7, .4, 1.8, dict(inside='curtain', m_='steel', cloth_='curtain_b'))],
                    back=[('pdoor', -1.8, 0, -1.0, 2.0), ('win', .2, .9, 1.6, 1.9, dict(inside='frost', m_='steel'))], back2=[('win', -1.6, .6, .0, 1.8, dict(inside='curtain', m_='steel'))], seed=22, pent_=False, more=more, footing=.20)


def low_house(col):
    """a low wooden house set back behind a board fence and a hedge"""
    def more(b, S, H):
        T = S['front']
        al.lamp(b, T, -.55, 2.25, 9)
        b.slab(-2.25, -.45, -1.0, -.02, 2.56, 2.60, 'tin', T @ T_((0, 0, 0)) @ Rx(0))
        for u in (-2.2, -.5):
            b.bar(u - .04, u + .04, -.96, -.88, -.02, 2.56, 'post', .006, m=T)
        al.ac(b, S['right'], .8, .30)
        al.gas(b, S['left'], .8)
        al.antenna(b, (-1.2, 2.6, H + 1.1), 1.3)
    ob = al.house(col, 'behind_low_house', (XR + 1.9, -15.95, GL), '-X', 5.4, 5.4, 1, 2.65, 0, 'x', 28, 'tile_brown', ('lap', 'brown'),
                  front=[('door', -2.1, .0, -.7, 2.05), ('win', .1, .55, 2.2, 2.0, dict(inside='shoji', hood='beam', sash=2))], left=[('win', -1.0, .9, .2, 1.9, dict(inside='frost'))], right=[('win', -1.2, .9, .2, 1.9, dict(inside='curtain', hood='beam'))],
                  back=[('pdoor', -1.9, 0, -1.1, 2.0), ('win', .2, .9, 1.7, 1.9, dict(inside='curtain'))], seed=23, pent_=False, more=more)
    b = B('behind_low_garden', 24)
    F = T_((XR + .14, -15.95, WALK)) @ Rz(-90)
    al.garden_wall(b, -2.72, -2.15, 1.55, 'board', F)
    al.garden_wall(b, -.55, 2.72, 1.25, 'board', F)
    for s in (-2.10, -.60):
        b.bar(s - .06, s + .06, -.06, .06, -.1, 1.75, 'post', .01, m=F)
    for i in range(9):                                                            # the low wicket
        u = -2.0 + 1.3 * i / 8
        b.slab(u - .03, u + .03, .0, .02, .1, 1.05 + .10 * math.sin(math.pi * i / 8), 'brown', F, along=2)
    for z in (.25, .85):
        b.bar(-2.04, -.66, .02, .05, z - .03, z + .03, 'post', .005, m=F)
    al.hedge(b, XR + .32, XR + .95, -18.6, -15.5, GL, 1.55, 'bushy', 76, .12)
    al.plate(b, XR + .2, XR + 1.9, -18.7, -13.2, GL + .008, 'gravel')
    al.flags(b, -.38, .38, .35, 1.9, .03, .6, 'stone', F @ T_((-1.35, 0, 0)))
    al.pot(b, (XR + 1.4, -13.9, GL), .17, None, .36, 'glaze', 'green', 130)
    b.done(coll=col)
    return ob


def red_house(col):
    """a red house, its gable to the street, one warm window under it"""
    def more(b, S, H):
        T = S['front']
        al.lamp(b, T, 1.0, 2.36, 9)
        al.ac(b, S['left'], .3, .30)
        al.meter(b, S['left'], -2.0, 1.5)
        al.vent(b, S['left'], 2.2, 2.1)
        al.pot(b, (-.3, -.26, -.02), .16, None, .30, 'terra', 'green', 58, flowers='azalea')
        b.lathe([(0, 0), (.24, 0), (.27, .75), (.285, .76), (.285, .80), (.25, .80), (.24, .72), (0, .72)], mat('glaze'), 18, m=T @ T_((-2.45, -.36, -.02)))   # the rain jar
        b.lathe([(0, .0), (.30, 0), (.30, .03), (0, .05)], mat('grey'), 16, m=T @ T_((-2.45, -.36, .785)))
    return al.house(col, 'behind_red_house', (XR, -22.1, WALK), '-X', 5.8, 6.6, 2, 2.7, 2.25, 'y', 28, 'tile', ('lap', 'rust'), ('lap', 'rust'),
                    front=[('koshi', -2.2, .55, -.5, 2.0, dict(back='shoji')), ('door', 1.2, .0, 2.55, 2.1)],
                    front2=[('win', -.95, .6, .95, 1.8, dict(inside='lit', rail='post', kind=2, watts=22, cloth_='curtain_r', hood='beam'))],
                    left=[('win', .9, .95, 2.2, 1.95, dict(inside='curtain', hood='beam'))], left2=[('win', -1.0, .7, .3, 1.8, dict(inside='curtain'))], right=[('win', -.5, .95, .9, 1.95, dict(inside='frost'))], right2=[('win', -.4, .7, .9, 1.8, dict(inside='shoji'))],
                    back=[('pdoor', 1.2, 0, 2.0, 2.0), ('win', -1.9, .9, -.4, 1.9, dict(inside='frost'))], back2=[('amado', -1.0, .5, 1.0, 1.8)], seed=25, more=more)


# ---------------------------------------------------------------- the end of the street
def stone_lantern(b, p, k=1.0, watts=9.0, glow=True):
    """a stone lantern on its steps, its fire box lit behind paper"""
    M = T_(p) @ Matrix.Diagonal((k, k, k, 1))
    six = lambda r, z0, z1, r1=None, tone=None: b.lathe([(0, z0), (r, z0), (r1 or r, z1), (0, z1)], mat('granite'), 6, m=M, tone=tone, sharp=20)
    six(.46, -.1, .16)
    six(.36, .16, .30, .30)
    b.lathe([(.17, .30), (.145, .36), (.135, .80), (.155, .84), (.155, .90), (.135, .94), (.14, 1.38), (.18, 1.44)], mat('granite'), 16, m=M)
    b.lathe([(.18, 1.44), (.36, 1.56), (.38, 1.58), (.38, 1.66), (0, 1.66)], mat('granite'), 6, m=M, sharp=20)
    for i in range(6):
        a = math.radians(60 * i)
        b.slab(-.045, .045, -.045, .045, 1.66, 2.02, 'granite', M @ T_((.235 * math.cos(a), .235 * math.sin(a), 0)) @ Rz(60 * i))
    b.lathe([(.185, 1.67), (.185, 2.01)], mat('washi') if glow else mat('ink'), 6, m=M, tone=.9)
    b.lathe([(0, 2.0), (.26, 2.0), (.56, 2.05), (.58, 2.10), (.40, 2.20), (.20, 2.33), (.12, 2.38), (0, 2.38)], mat('granite'), 6, m=M, sharp=20)
    for i in range(6):                                                            # the roof's upturned tips
        a = math.radians(60 * i)
        b.lathe([(0, -.04), (.05, 0), (.045, .06), (0, .10)], mat('granite'), 7, m=M @ T_((.545 * math.cos(a), .545 * math.sin(a), 2.12)))
    b.lathe([(.09, 2.38), (.13, 2.42), (.07, 2.47), (.115, 2.54), (.10, 2.62), (.04, 2.70), (0, 2.74)], mat('granite'), 12, m=M)
    if watts:
        for a in (30, 150, 270):
            b.light(M @ Vector((.42 * math.cos(math.radians(a)), .42 * math.sin(math.radians(a)), 1.84)), watts / 3, (1.0, .52, .22), .08)


YR = -49.55                                          # the railing's line; the quarter's ground ends at Y -50


def white_railing(b, x0, x1, y):
    """the painted railing's twin (end_houses.py's: three white tubes on white posts, a low concrete kerb), towards the town behind"""
    L = x1 - x0
    k = round(L / 1.0)
    for i in range(k):
        b.slab(x0 + L * i / k + .003, x0 + L * (i + 1) / k - .003, y - .13, y + .13, -.15, .215, 'concrete')
        b.bar(x0 + L * i / k + .003, x0 + L * (i + 1) / k - .003, y - .16, y + .16, .215, .26, 'concrete', .012)
    n = round(L / 2.05)
    for i in range(n + 1):
        x = x0 + .06 + (L - .12) * i / n
        b.slab(x - .075, x + .075, y - .075, y + .075, .26, .274, 'rail_white')
        b.bar(x - .034, x + .034, y - .03, y + .03, .27, 1.005, 'rail_white', .008)
        b.bar(x - .042, x + .042, y - .038, y + .038, 1.005, 1.02, 'rail_white', .005)
        for z in (.97, .72, .45):
            b.slab(x - .05, x + .05, y + .024, y + .05, z - .038, z + .038, 'rail_white')
    for z, r in ((.97, .038), (.72, .031), (.45, .031)):
        b.tube([(x0, y + .055, z), (x1, y + .055, z)], r, mat('rail_white'), 10)
        for i in range(n):
            x = x0 + .06 + (L - .12) * (i + .5) / n
            b.tube([(x - .05, y + .055, z), (x + .05, y + .055, z)], r + .004, mat('rail_white'), 7)


def bench(b, x, y, f):
    """a slatted bench on iron legs, looking along -y turned by f"""
    M = T_((x, y, WALK)) @ Rz(f)
    for i in range(4):
        b.bar(-.85, .85, -.24 + i * .125, -.13 + i * .125, .42, .455, 'pale', .008, m=M)
    for i in range(2):
        b.bar(-.85, .85, .27, .30, .58 + .16 * i, .70 + .16 * i, 'pale', .008, m=M)
    for u in (-.68, .68):
        b.bar(u - .02, u + .02, -.24, .28, .38, .42, 'iron', .005, m=M)
        b.bar(u - .02, u + .02, -.22, -.18, .0, .38, 'iron', .005, m=M)
        b.bar(u - .02, u + .02, .25, .29, .0, .88, 'iron', .005, m=M)


def belvedere(col):
    """the end of the street behind, as its other end: a paved place, a white railing, and the town going down on the other side"""
    b = B('behind_belvedere', 31)
    y0 = -39.7
    al.kerb(b, (-13.0, y0), (13.0, y0), WALK + .004)
    al.paving(b, -13.0, 13.0, YR + .16, y0 - .002, WALK + .004, .80, .95, 'paver')
    white_railing(b, -13.2, 13.2, YR)
    for s in (-1, 1):                                                            # on either side a hedge, and the wall under it all
        al.hedge(b, *sorted((s * 13.3, s * 21.0)), YR - .15, YR + .55, GL, 1.0, 'bushy', 38, .155)
    for r in range(4):
        x = -21.0 - (r % 2) * .4
        while x < 21.0:
            w = .8
            a, c = max(-21.0, x), min(21.0, x + w)
            x += w
            if c - a > .06:
                b.slab(a + .006, c - .006, -50.14 + b.r.uniform(-.015, .015), -49.9, .10 - .42 * (r + 1) + .006, .10 - .42 * r, 'stone_dark', skip='y1')
    b.bar(-21.0, 21.0, -50.18, -49.72, .09, .125, 'stone', .01)
    bench(b, -3.4, -47.3, 0)
    bench(b, 3.2, -47.5, 4)
    for x, y, r, h, l, f in ((-5.6, -47.9, .30, .46, 'bushy', 'azalea'), (5.6, -48.0, .28, .44, 'green', None), (-12.0, -48.2, .32, .5, 'green', 'azalea'), (11.8, -48.3, .3, .46, 'bushy', None)):
        al.pot(b, (x, y, WALK), r, h, .52, 'concrete', l, 150, flowers=f)
    b.lathe([(0, 0), (.33, 0), (.33, .012), (0, .012)], mat('iron'), 24, m=T_((1.6, -43.4, WALK + .002)))
    b.done(coll=col)
    # the last plots before it: a garden under its cherry on the left, a maple behind a board fence on the right
    b = B('behind_last_plots', 32)
    L, R_ = T_((XL + .12, 0, WALK)) @ Rz(90), T_((XR + .12, 0, WALK)) @ Rz(-90)
    al.garden_wall(b, -38.9, -26.4, 1.15, 'block', L)
    al.garden_wall(b, 32.6, 39.0, 1.25, 'board', R_)
    al.plate(b, -13.0, XL - .05, -39.4, -26.1, GL + .008, 'moss')
    al.plate(b, XR + .2, 13.0, -39.4, -32.4, GL + .008, 'moss')
    for x, y, r, m_ in ((-6.5, -28.2, .7, 'azalea'), (-6.4, -36.9, .6, 'bushy'), (-9.5, -30.6, .8, 'green'), (6.0, -37.6, .65, 'azalea'), (8.6, -36.2, .8, 'bushy'), (-10.6, -37.6, .8, 'bushy')):
        al.bush(b, (x, y, GL + .25), (r, r, r * .85), 210, m_, .10)
    al.grass(b, -12.6, XL - .4, -39.0, -26.6, GL, 160)
    b.done(coll=col)
    b = B('behind_cherry', 33)
    al.tree(b, (-7.9, -33.4, GL - .05), 6.2, 3.1, 'blossom', 'bark_c', 6350, .108, (1.3, -.5), .21, 9, seed=7, flat=.60, first=.36)
    q = np.random.default_rng(5)
    P = np.stack([q.normal(-5.0, 2.2, 420), q.normal(-34.5, 3.4, 420)], 1)
    Z = np.where((P[:, 0] > -2.8), .012, WALK + .006)
    ok = (P[:, 0] < 1.5) & ((P[:, 0] > -2.6) | (P[:, 0] < -3.0) & (P[:, 0] > -5.1)) & (P[:, 1] > -39.4)
    b.leaves(np.column_stack([P, Z])[ok], .035, 'blossom', .97)
    b.done(coll=col)
    b = B('behind_maple', 34)
    al.tree(b, (7.4, -35.4, GL - .05), 5.0, 2.3, 'maple', 'bark', 4200, .113, (-.6, .3), .15, 8, seed=12, flat=.46, first=.38)
    b.done(coll=col)


def last_house(col):
    """a low house by the place, its porch lamp lit"""
    def more(b, S, H):
        al.lamp(b, S['front'], 1.05, 2.3, 9)
        al.ac(b, S['left'], .5, .30)
        al.pot(b, (-2.35, -.25, -.02), .15, None, .30, 'terra', 'green', 70, flowers='azalea')
        b.bar(-2.2, -.5, -.50, -.08, .34, .39, 'pale', .008)
        for u in (-2.1, -.6):
            b.bar(u - .03, u + .03, -.46, -.38, -.02, .34, 'post', .006)
    return al.house(col, 'behind_last_house', (XR, -29.0, WALK), '-X', 5.9, 6.0, 1, 2.65, 0, 'x', 28, 'tile', ('lap', 'grey'), front=[('door', 1.3, .0, 2.6, 2.1), ('amado', -2.3, .15, .6, 2.05)], left=[('win', -1.0, .9, .4, 1.9, dict(inside='curtain', hood='beam'))],
                    right=[('win', -.8, .9, .8, 2.0, dict(inside='curtain', hood='beam', cloth_='curtain_r'))], back=[('pdoor', 1.2, 0, 2.0, 2.0), ('win', -1.9, .9, -.4, 1.9, dict(inside='frost'))], seed=26, pent_=False, more=more)


# ---------------------------------------------------------------- poles, wires, small things
def line(col):
    """the second street lamp and the wires, pole to pole, down to the belvedere"""
    b = B('behind_poles', 41)
    P = [al.street_pole(b, (3.16, -.75, WALK), 7.4, None, -90), al.street_pole(b, (3.16, -12.95, WALK), 7.4, 1.15, -90, 1150, box=False), al.street_pole(b, (3.16, -25.6, WALK), 7.2, None, -90), al.street_pole(b, (3.16, -38.4, WALK), 7.0, 1.0, -90, 620, box=False)]
    ob = b.done(coll=col)
    b = B('behind_wires', 42)
    for k in (0, 1, 2):
        for i in range(4):
            al.wires(b, P[k](i), P[k + 1](i), .42)
        for i in (0, 3):
            al.wires(b, P[k](i, 1), P[k + 1](i, 1), .50, .014)
    for a, c in ((P[0](1, 1), (XR + 2.2, -2.6, 3.1)), (P[0](0, 1), (XL - 3.2, -3.4, 2.9)), (P[1](0, 1), (XL - .2, -10.4, 4.95)), (P[1](1, 1), (XL - .2, -15.3, 5.05)), (P[1](2, 1), (XR - .1, -9.4, 5.1)), (P[2](1, 1), (XR + .3, -23.9, 5.0)), (P[3](0, 1), (XR + .2, -31.0, 3.1))):
        al.wires(b, a, c, .22, .008)
    b.done(coll=col)
    b = B('behind_small', 43)
    # the two passages beside the painting's first walls, closed by board fences
    al.garden_wall(b, -1.5, 1.5, 1.8, 'board', T_((XL - 1.6, .9, GL)) @ Rz(90))
    al.garden_wall(b, -1.75, 1.75, 1.8, 'board', T_((XR + 1.8, .85, GL)) @ Rz(-90))
    for x, y, n in ((XL - .7, 1.0, 60), (XR + .9, .4, 60)):
        al.grass(b, x - .6, x + .6, y - 1.0, y + 1.0, GL, n)
    al.bush(b, (XL - 1.0, 1.9, GL + .2), (.45, .5, .5), 170, 'green', .08)
    # passages between the houses: fences, a bin, a broom
    for x, y, w, f in ((XL - .6, -7.68, .34, 90), (XR + .7, -6.94, .42, -90), (XR + .5, -13.28, .44, -90), (XL - .5, -14.28, .62, 90), (XL - .6, -20.45, .62, 90), (XR + .6, -18.8, .78, -90)):
        al.garden_wall(b, -w / 2, w / 2, 1.9, 'board', T_((x, y, GL)) @ Rz(f))
    b.done(coll=col)
    if hasattr(kit, 'puddle'):                                                   # standing rain, as on the painted side
        for i, (x, y, w, d, z) in enumerate(((-1.3, -5.6, 1.5, .8, .008), (1.2, -12.2, 1.7, .9, .008), (1.5, -23.6, 1.3, .7, .008), (-3.9, -9.6, .8, .6, WALK + .004))):
            o = kit.puddle(w, d, seed=i + 3, at=(x, y, z), coll=col, name='behind_puddle')
            o.visible_shadow = False
    return ob


# who stands where along the street: each was drawn round its own place, then moved by so many metres. The low ones come first
# (the garden on the left, the low house on the right): two floors so near the painting's place would take from its walls and
# its pavement the light of the sky behind it
ROW = ((garden, 6.65), (old_house, -6.55), (tofu_shop, 0), (storehouse, 0), (low_house, 11.95), (plaster_house, -5.85), (cleaner, -5.6), (red_house, 0), (last_house, 0), (belvedere, 0), (line, 0))


def build(collection):
    for f, dy in ROW:
        had = set(collection.objects)
        f(collection)
        for o in collection.objects:
            if dy and o not in had and o.parent is None:
                o.location.y += dy
    for o in collection.all_objects:
        o['kind'] = 'solid'
    return list(collection.all_objects)


VIEWS = {
    'turn_round': ((0, 1.5, 1.6), (0, -30, 2.0), 24), 'from_m6': ((.6, -6, 1.6), (-.5, -30, 2.2), 24), 'from_m14': ((-.5, -14, 1.6), (0, -34, 2.4), 24),
    'back_up': ((-.5, -24, 1.7), (0, 8, 2.2), 24), 'left': ((1.9, -6.5, 1.6), (-6, -12.5, 2.2), 24),
    'right': ((-2.0, -6.0, 1.6), (6, -11.0, 2.2), 24), 'place': ((-1.5, -37, 1.6), (.5, -50, 1.3), 24), 'above': ((2, 12, 13), (0, -24, 0), 24),
}
if __name__ == '__main__':
    al.main('behind', build, VIEWS)
