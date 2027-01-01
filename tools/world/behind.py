"""The street behind the painting's place (Y -1 to -46): what one sees on turning round. The road and the pavements are the
street's own (tools/world/street.py lays them down to Y -40); here stand the houses and the closed shops of both sides, the
garden wall and its pine, the second street lamp and the wires, and the small shrine that ends the way: its red torii, its
stone steps, its two lanterns, a cherry and a maple before a grove of cedars. Calmer and darker than the painted side.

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
    """the last house before the shrine, its gable to the street, one warm window under it"""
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


# ---------------------------------------------------------------- the shrine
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


def torii(b, p, w=3.7, h=4.25):
    """a myojin torii: leaning pillars on stone feet, the curved lintel under its black cap, the tie beam, the tablet, the rope"""
    M = T_(p) @ Rz(180)                                                          # (its front towards the street, +Y)
    lean = .10
    for s in (-1, 1):
        b.lathe([(.30, -.1), (.30, .20), (.26, .28), (.0, .28)], mat('granite'), 20, m=M @ T_((s * w / 2, 0, 0)))
        b.lathe([(.205, .28), (.215, .30), (.215, .66), (.205, .68)], mat('ink'), 20, m=M @ T_((s * (w / 2 - .0), 0, 0)))
        b.tube([(s * w / 2, 0, .28), (s * (w / 2 - lean * .5), 0, h * .5), (s * (w / 2 - lean), 0, h - .22)], [.19, .178, .165], mat('vermilion'), 20, m=M)
        b.lathe([(.20, 0), (.24, .02), (.24, .07), (.19, .09)], mat('vermilion'), 20, m=M @ T_((s * (w / 2 - lean), 0, h - .30)))
        for q in (-1, 1):                                                         # the wedges of the tie beam
            b.slab(s * (w / 2 - .08) + q * .20 - .03, s * (w / 2 - .08) + q * .20 + .03, -.12, .12, h - .93, h - .88, 'vermilion', M)
    L = w / 2 + .85
    up = lambda x: .16 * (abs(x) / L) ** 2.4
    for z0, z1, d, m_, e in ((h - .22, h + .02, .17, 'vermilion', .0), (h + .02, h + .24, .21, 'vermilion', .10), (h + .24, h + .32, .27, 'ink', .17)):
        n = 14
        xs = np.linspace(-L - e, L + e, n + 1)
        V, F = [], []
        for x in xs:
            sl = (x / L) * .05
            for y, z in ((-d, z0), (d, z0), (d, z1), (-d, z1)):
                V.append((x + sl * (z - z0) / .2, y, z + up(x)))
        for i in range(n):
            for j in range(4):
                F.append([i * 4 + j, (i + 1) * 4 + j, (i + 1) * 4 + (j + 1) % 4, i * 4 + (j + 1) % 4][::-1])
        F += [[0, 1, 2, 3], [n * 4 + 3, n * 4 + 2, n * 4 + 1, n * 4]]
        b.add(V, F, mat(m_), m=M, tone=.5)
    b.bar(-w / 2 - .48, w / 2 + .48, -.085, .085, h - 1.10, h - .86, 'vermilion', .010, m=M)
    b.bar(-.24, .24, -.11, .11, h - .86, h - .20, 'vermilion', .01, m=M)          # the tablet, 稲荷神社 (Inari shrine)
    for s in (-1, 1):
        b.bar(-.20, .20, *sorted((s * .11, s * .135)), h - .83, h - .23, 'ink', .008, m=M)
        b.text('稲荷', .20, mat('brass'), (0, -.135, h - .53), .006, 0, .002, vertical=True, m=M @ (Rz(180) if s > 0 else I4))
    # the straw rope across, thick in its middle, its paper streamers and tassels
    n = 24
    P = [(-w / 2 + .16 + (w - .32) * i / n, -.20, h - 1.22 - .26 * math.sin(math.pi * i / n)) for i in range(n + 1)]
    for k in range(3):
        b.tube([(x, y + .030 * math.cos(i * 1.1 + k * 2.09), z + .030 * math.sin(i * 1.1 + k * 2.09)) for i, (x, y, z) in enumerate(P)], [.020 + .022 * math.sin(math.pi * i / n) for i in range(n + 1)], mat('straw'), 6, m=M)
    for i in (4, 9, 15, 20):
        x, y, z = P[i]
        for j in range(4):                                                        # shide: folded white paper
            o = (.045 if j % 2 else -.02)
            b.poly([(x + o - .045, y - .01 - .015 * (j % 2), z - .06 - j * .095), (x + o + .045, y - .01 + .012 * (j % 2), z - .03 - j * .095), (x + o + .045, y + .012 * (j % 2), z - .145 - j * .095), (x + o - .045, y - .015 * (j % 2), z - .175 - j * .095)], 'linen', M, 1.0)
    for i in (7, 12, 17):
        x, y, z = P[i]
        b.lathe([(.0, -.34), (.055, -.34), (.045, -.12), (.018, -.05), (.03, 0), (0, .02)], mat('straw'), 9, m=M @ T_((x, y, z - .03)))


def hall(b, p):
    """the small shrine hall: its stone base and steps, its latticed doors with a light behind, its swept copper roof"""
    M = T_(p) @ Rz(180)
    b.bar(-1.75, 1.75, -1.5, 1.6, -.1, .40, 'granite', .02, m=M)
    for i in range(3):
        b.bar(-.75, .75, -1.5 - .28 * (3 - i), -1.5 - .28 * (2 - i) + .02, -.1, .10 * (i + 1), 'granite', .012, m=M)
    w, d = 2.4, 1.9
    for s in (-1, 1):
        for y in (-d / 2, d / 2):
            b.bar(s * w / 2 - .09, s * w / 2 + .09, y - .09, y + .09, .40, 2.75, 'vermilion', .012, m=M)
    b.bar(-w / 2 - .45, w / 2 + .45, -d / 2 - .55, d / 2 + .3, .78, .86, 'pale', .01, m=M)          # the gallery floor
    for x in np.linspace(-w / 2 - .35, w / 2 + .35, 5):
        b.slab(x - .05, x + .05, -d / 2 - .48, -d / 2 - .38, .40, .78, 'vermilion', M)
    for s in (-1, 1):
        for z in (1.02, 1.30):
            b.bar(*sorted((s * .62, s * (w / 2 + .42))), -d / 2 - .52, -d / 2 - .46, z, z + .06, 'vermilion', .006, m=M)
            b.bar(s * (w / 2 + .39) - .03, s * (w / 2 + .39) + .03, -d / 2 - .5, d / 2 + .25, z, z + .06, 'vermilion', .006, m=M)
        for x in (.62, w / 2 + .39):
            b.bar(s * x - .05, s * x + .05, -d / 2 - .54, -d / 2 - .44, .86, 1.50, 'vermilion', .008, m=M)
            b.lathe([(.045, 0), (.06, .03), (.05, .09), (0, .14)], mat('ink'), 10, m=M @ T_((s * x, -d / 2 - .49, 1.50)))
    for k, T in (('b', T_((0, d / 2, 0)) @ Rz(180)), ('l', T_((-w / 2, 0, 0)) @ Rz(-90)), ('r', T_((w / 2, 0, 0)) @ Rz(90))):
        L = w if k == 'b' else d
        al.wall(b, M @ T, -L / 2, L / 2, .86, 2.62, (), 'vert', 'pale')
    for z in (2.56, 1.02):
        b.bar(-w / 2 - .05, w / 2 + .05, -d / 2 - .06, -d / 2 + .06, z, z + .14, 'vermilion', .008, m=M)
    T = M @ T_((0, -d / 2, 0))
    for s in (-1, 1):                                                            # four latticed leaves, paper glowing behind
        for i in (0, 1):
            a, c = s * (.02 + .54 * i), s * (.02 + .54 * (i + 1))
            a, c = min(a, c) + .004, max(a, c) - .004
            for e in ((a, a + .05, 1.16, 2.56), (c - .05, c, 1.16, 2.56), (a, c, 1.16, 1.24), (a, c, 2.48, 2.56), (a, c, 1.56, 1.62)):
                b.bar(e[0], e[1], .0, .035, e[2], e[3], 'post', .004, m=T)
            for q in range(1, 6):
                x = a + (c - a) * q / 6
                b.slab(x - .009, x + .009, .005, .03, 1.62, 2.48, 'post', T, skip='z0 z1')
            for q in range(1, 9):
                z = 1.62 + .86 * q / 9
                b.slab(a + .05, c - .05, .010, .025, z - .008, z + .008, 'post', T, skip='x0 x1')
            b.slab(a + .04, c - .04, .012, .03, 1.24, 1.56, 'vermilion', T)
    b.slab(-.035, .035, -.02, .035, 1.16, 2.56, 'post', T)
    b.slab(-1.1, 1.1, .040, .046, 1.24, 2.5, 'washi', T, tone=.55)
    b.light(T @ Vector((0, -.45, 2.2)), 13, (1.0, .55, .25), .15)
    # the offering box, the bell and its rope
    b.bar(-.48, .48, -d / 2 - 1.35, -d / 2 - .85, .40, .92, 'brown', .012, m=M)
    for i in range(7):
        b.slab(-.44, .44, -d / 2 - 1.32 + i * .065, -d / 2 - 1.29 + i * .065, .92, .945, 'post', M)
    b.text('奉納', .17, mat('ink'), (0, -d / 2 - 1.35, .66), .004, 0, .002, m=M)
    b.lathe([(0, -.11), (.07, -.10), (.105, -.03), (.10, .04), (.05, .10), (0, .11)], mat('brass'), 14, m=M @ T_((0, -d / 2 - .65, 2.62)))
    for k in range(3):
        b.tube([(.03 * math.cos(i * .9 + k * 2.09), -d / 2 - .65 + .03 * math.sin(i * .9 + k * 2.09), 2.5 - i * .1) for i in range(15)], .022, mat(('curtain_r', 'linen', 'curtain_r')[k]), 5, m=M)
    # the roof: swept down long over the front, its ridge with the crossed finials and the billets
    W = w / 2 + .75
    zr = 3.95
    for s, run, rows in ((-1, d / 2 + 1.25, 11), (1, d / 2 + .75, 8)):
        f = lambda t: zr - 1.28 * (1 - (1 - t) ** 1.9) * (run / 2.2)
        for lay, th in ((0, 0.0), (1, .09)):
            pass
        for j in range(rows):
            t0, t1 = j / rows, (j + 1) / rows
            y0, y1, z0, z1 = s * run * t0, s * run * t1, f(t0), f(t1)
            n = 8
            for i in range(n):
                x0, x1 = -W + 2 * W * i / n, -W + 2 * W * (i + 1) / n
                q = lambda x: .10 * (abs(x) / W) ** 3
                v = [(x0 + .002, y1, z1 + .03 + q(x0)), (x1 - .002, y1, z1 + .03 + q(x1)), (x1 - .002, y0, z0 + q(x1)), (x0 + .002, y0, z0 + q(x0)), (x0, y1, z1 - .01 + q(x0)), (x1, y1, z1 - .01 + q(x1))]
                F = [[0, 1, 2, 3], [4, 5, 1, 0]]
                b.add(v, F if s < 0 else [g[::-1] for g in F], mat('copper'), m=M, edge=np.array([(0, FARV, FARV, FARV)] * 2 + [(FARV,) * 4] * 2 + [(0,) * 4] * 4, float))
        # the eave's thick edge, the underside
        q = lambda x: .10 * (abs(x) / W) ** 3
        xs = np.linspace(-W, W, 9)
        V, F = [], []
        for x in xs:
            V += [(x, s * run, f(1) + .0 + q(x)), (x, s * run, f(1) - .14 + q(x)), (x, 0, zr - .20)]
        for i in range(8):
            F += [[3 * i, 3 * i + 1, 3 * i + 4, 3 * i + 3], [3 * i + 1, 3 * i + 2, 3 * i + 5, 3 * i + 4]]
        b.add(V, F if s > 0 else [g[::-1] for g in F], mat('beam'), m=M)
        for e in (-1, 1):                                                        # the barge boards
            P = [(e * W, s * run * t, f(t) + .05 + .10) for t in np.linspace(0, 1, 7)]
            V = [(x, y, z) for x, y, z in P] + [(x, y, z - .24) for x, y, z in P] + [(x - e * .06, y, z) for x, y, z in P] + [(x - e * .06, y, z - .24) for x, y, z in P]
            F = []
            for i in range(6):
                F += [[i, i + 1, 8 + i, 7 + i], [14 + i, 21 + i, 22 + i, 15 + i], [i, 14 + i, 15 + i, i + 1], [7 + i, 8 + i, 22 + i, 21 + i]]
            F += [[6, 20, 27, 13]]
            b.add(V, F if e * s < 0 else [g[::-1] for g in F], mat('vermilion'), m=M)
    for e in (-1, 1):                                                            # the gables' boards
        P = [(e * (w / 2), -d / 2, 2.70), (e * (w / 2), d / 2, 2.70), (e * (w / 2), 0, zr - .12)]
        b.poly(P if e > 0 else P[::-1], 'pale', M)
        for s in (-1, 1):
            b.slab(e * (W - .12) - .03, e * (W - .12) + .03, -.055, .055, 0, 1.15, 'vermilion', M @ T_((0, 0, zr - .12)) @ Rx(38 * s))
    b.bar(-W + .05, W - .05, -.13, .13, zr - .02, zr + .16, 'copper', .01, m=M)
    for x in np.linspace(-.9, .9, 4):
        b.lathe([(0, -.34), (.075, -.34), (.095, -.17), (.10, 0), (.095, .17), (.075, .34), (0, .34)], mat('vermilion'), 12, 'Y', m=M @ T_((x, 0, zr + .25)))


FARV = 9.0


def shrine(col):
    """the end of the street: the forecourt over the road's last metres, the torii, the steps up, the hall before the grove"""
    b = B('behind_shrine', 31)
    y0, ys, n, tr, ri, zp = -26.6, -30.2, 8, .34, .175, WALK + 8 * .175
    yt = ys - n * tr
    al.kerb(b, (al.XL - .15, y0), (al.XR + .08, y0), WALK + .012)
    al.paving(b, -5.6, 4.7, ys - .1, y0 - .18, WALK + .012, .62, .9, 'paver')
    al.paving(b, -1.25, 1.25, ys - .1, y0 - .18, WALK + .022, .62, 1.2, 'granite')
    for i in range(n):
        y = ys - i * tr
        k = 4
        for j in range(k):
            b.bar(-2.2 + 4.4 * j / k + .002, -2.2 + 4.4 * (j + 1) / k - .002, y - tr - .03, y, WALK + i * ri - .06, WALK + (i + 1) * ri, 'granite', .014, jit=.003)
    for s in (-1, 1):                                                            # the steps' cheeks, their posts
        b.hexa([(s * 2.2, ys + .14, WALK - .1), (s * 2.5, ys + .14, WALK - .1), (s * 2.5, yt, WALK - .1), (s * 2.2, yt, WALK - .1),
                (s * 2.2, ys + .14, WALK + .34), (s * 2.5, ys + .14, WALK + .34), (s * 2.5, yt, zp + .28), (s * 2.2, yt, zp + .28)], 'granite', tone=.5)
        b.bar(s * 2.35 - .19, s * 2.35 + .19, yt - .26, yt + .12, zp - .1, zp + .95, 'granite', .02)
        b.lathe([(.20, 0), (.22, .04), (.0, .18)], mat('granite'), 4, m=T_((s * 2.35, yt - .07, zp + .95)) @ Rz(45), sharp=20)
        # the retaining wall of fitted stones, and the bank above it
        X0, X1 = 2.5, 13.0
        for r in range(4):
            x = X0
            z0, z1 = WALK + r * (zp - WALK) / 4, WALK + (r + 1) * (zp - WALK) / 4
            while x < X1 - .05:
                w = min(b.r.uniform(.42, .85), X1 - x)
                X, f = sorted((s * (x + .008), s * (x + w - .008))), ys - .18 - .07 * r + b.r.uniform(-.03, .02)
                g, e = .03, [b.r.uniform(-.012, .012) for _ in range(8)]          # (a fitted stone: its face, its four rounded sides)
                V = [(X[0], f - .10, z0), (X[1], f - .10, z0), (X[1], f - .10, z1), (X[0], f - .10, z1), (X[0] + g + e[0], f + e[1], z0 + g + e[2]), (X[1] - g + e[3], f + e[4], z0 + g + e[5]), (X[1] - g + e[0], f + e[6], z1 - g + e[7]), (X[0] + g + e[3], f + e[1], z1 - g + e[2])]
                b.add(V, [[q for q in t[::-1]] for t in ([4, 5, 6, 7], [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7])], mat('stone_dark'), smooth=False)
                x += w
        b.bar(*sorted((s * X0, s * X1)), ys - .85, ys - .38, zp - .03, zp + .09, 'stone', .015)
        for k in range(7):                                                       # the red fence along the bank's edge
            x = 2.9 + k * 1.6
            b.bar(s * x - .05, s * x + .05, ys - .68, ys - .58, zp + .05, zp + .92, 'vermilion', .008)
            b.slab(s * x - .065, s * x + .065, ys - .695, ys - .565, zp + .92, zp + .97, 'ink')
        for z in (.38, .74):
            b.bar(*sorted((s * 2.9, s * 12.5)), ys - .655, ys - .605, zp + z, zp + z + .07, 'vermilion', .006)
    bank = lambda u, v: (-13.5 + 27 * u, -47.5 + (47.5 + ys - .6) * v, zp - .03 + .9 * np.clip(np.abs(-13.5 + 27 * u) / 13.5 - .45, 0, 1) * (1 - v) + .05 * np.sin(u * 37 + v * 11) * np.sin(v * 23) * (np.abs(-13.5 + 27 * u) > 2.4))
    al.plate(b, -2.5, 2.5, yt - 1.2, yt + .05, zp - .008, 'moss')
    b.sheet(lambda u, v: tuple(np.where((np.abs(-13.5 + 27 * u) < 2.5) & (-47.5 + (47.5 + ys - .6) * v > yt - .1), q, q) if i < 2 else np.where((np.abs(-13.5 + 27 * u) < 2.45) & (-47.5 + (47.5 + ys - .6) * v > yt - .4), WALK - .2, q) for i, q in enumerate(bank(u, v))), 28, 16, mat('moss'), edge=False)
    for s in (-1, 1):                                                            # (the earth beside the steps, up to the bank)
        b.slab(*sorted((s * 2.45, s * 3.7)), yt - 1.0, ys - .45, .2, zp - .002, 'moss')
    al.flags(b, -.75, .75, yt - 4.6, yt - .25, zp + .03, .62, 'granite')
    torii(b, (0, -28.2, WALK + .02))
    hall(b, (0, -39.6, zp))
    ob = b.done(coll=col)
    b = B('behind_lanterns', 32)
    for s in (-1, 1):
        stone_lantern(b, (s * 3.25, -29.0, WALK), .92, 14)
        stone_lantern(b, (s * 1.95, -36.3, zp), .66, 4)
    b.done(coll=col)

    b = B('behind_cherry', 33)                                                   # the cherry leans over the steps
    al.tree(b, (-4.9, -33.0, zp - .05), 6.3, 3.0, 'blossom', 'bark_c', 4500, .132, (1.1, .9), .21, 8, seed=7, flat=.60, first=.36)
    q = np.random.default_rng(5)
    P = np.stack([q.normal(-2.9, 1.9, 420), q.normal(-31.0, 2.1, 420)], 1)
    Z = np.array([WALK + .02 if y > ys else (WALK + (math.floor((ys - y) / tr) + 1) * ri if y > yt else zp + .03) for x, y in P])
    ok = [(abs(x) < 2.15 or y > ys + .1) and -5.4 < x < 4.6 and y < -26.8 for x, y in P]
    b.leaves(np.column_stack([P, Z + .008])[ok], .035, 'blossom', .97)
    b.done(coll=col)
    b = B('behind_maple', 34)
    al.tree(b, (4.6, -33.2, zp - .05), 5.2, 2.3, 'maple', 'bark', 3200, .135, (-.7, .5), .15, 7, seed=12, flat=.42, first=.38)
    P = np.stack([q.normal(3.4, 1.3, 130), q.normal(-30.6, 1.5, 130)], 1)
    ok = [y > ys + .05 and y < -26.8 and x < 4.6 for x, y in P]
    b.leaves(np.column_stack([P, np.full(130, WALK + .03)])[ok], .05, 'maple', .97)
    b.done(coll=col)

    b = B('behind_grove', 35)                                                    # the cedars that close the view
    q = np.random.default_rng(9)
    for i, (x, y) in enumerate(((-3.4, -43.6), (.3, -45.2), (3.7, -43.4), (-6.6, -41.0), (6.7, -41.3), (-9.6, -43.6), (9.8, -43.0), (-9.4, -37.6), (9.3, -37.0), (-12.3, -34.6), (12.2, -34.2), (-6.6, -46.0), (6.8, -46.0))):
        al.cedar(b, (x + q.uniform(-.4, .4), y + q.uniform(-.4, .4), zp), q.uniform(8.4, 12.2), q.uniform(1.8, 2.4), 40 + i, 430 if i < 5 else 170, size=.33 if i < 5 else .58, base=q.uniform(.10, .2))
    for i, x in enumerate((-5.6, -3.0, -.4, 2.2, 4.9, 7.4, -8.1)):                # (the undergrowth that closes the view behind the hall)
        al.bush(b, (x, -43.2 - .5 * (i % 2), zp + .5), (1.65, .9, 1.35 + .25 * (i % 3)), 150, ('bushy', 'green', 'bushy')[i % 3], .20)
    for i in range(11):
        s = -1 if i % 2 else 1
        al.bush(b, (s * q.uniform(3.2, 11.5), q.uniform(-41.5, -32.6), zp + .15), (q.uniform(.5, .9),) * 2 + (q.uniform(.4, .7),), 60, ('bushy', 'green', 'azalea')[i % 3], .14)
    b.done(coll=col)
    return ob


# ---------------------------------------------------------------- poles, wires, small things
def line(col):
    """the second street lamp and the wires, pole to pole, down to the shrine"""
    b = B('behind_poles', 41)
    P = [al.street_pole(b, (3.16, -.75, WALK), 7.4, None, -90), al.street_pole(b, (3.16, -12.95, WALK), 7.4, 1.15, -90, 1150, box=False), al.street_pole(b, (3.16, -25.6, WALK), 7.2, None, -90)]
    ob = b.done(coll=col)
    b = B('behind_wires', 42)
    for k in (0, 1):
        for i in range(4):
            al.wires(b, P[k](i), P[k + 1](i), .42)
        for i in (0, 3):
            al.wires(b, P[k](i, 1), P[k + 1](i, 1), .50, .014)
    for a, c in ((P[0](1, 1), (XR + 2.2, -2.6, 3.1)), (P[0](0, 1), (XL - 3.2, -3.4, 2.9)), (P[1](0, 1), (XL - .2, -10.4, 4.95)), (P[1](1, 1), (XL - .2, -15.3, 5.05)), (P[1](2, 1), (XR - .1, -9.4, 5.1)), (P[2](1, 1), (XR + .3, -23.9, 5.0))):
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
ROW = ((garden, 6.65), (old_house, -6.55), (tofu_shop, 0), (storehouse, 0), (low_house, 11.95), (plaster_house, -5.85), (cleaner, -5.6), (red_house, 0), (shrine, 0), (line, 0))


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
    'shrine': ((1.3, -22.5, 1.6), (-.2, -33, 2.3), 24), 'back_up': ((-.5, -24, 1.7), (0, 8, 2.2), 24), 'left': ((1.9, -6.5, 1.6), (-6, -12.5, 2.2), 24),
    'right': ((-2.0, -6.0, 1.6), (6, -11.0, 2.2), 24), 'hall': ((.9, -33.6, 3.1), (0, -40, 3.1), 24), 'above': ((2, 12, 13), (0, -24, 0), 24),
}
if __name__ == '__main__':
    al.main('behind', build, VIEWS)
