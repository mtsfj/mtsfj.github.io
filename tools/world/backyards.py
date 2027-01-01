"""What stands behind the two rows of fronts and round the whole quarter: the small yards between the houses' backs and the
back lanes (X +-15.25 to 17.75), their fences, sheds and washing, the neighbours on the lanes' other side, the second row of
roofs, the planted slope under the belvedere, and single trees at the quarter's edge, the far town (far_ring.py) seen between.

    blender -b --factory-startup -P tools/world/backyards.py -- [--glb] [--render DIR [--views a,b] [--samples N]]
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
from around_lib import B, T_, Rx, Rz, mat  # noqa: E402

GL = .12
house = functools.partial(al.house, tw=.42, tl=.5, pent_=False, coarse=True, gutters=False, footing=.28)


# ---------------------------------------------------------------- small things of a yard
def shed(b, x, y, f, w=2.0, d=1.5, m_='tin'):
    """a shed of ribbed steel on blocks, its plank door"""
    M = T_((x, y, GL)) @ Rz(f)
    S = al.sides(w, d)
    for k, T in S.items():
        L = w if k in ('front', 'back') else d
        al.wall(b, M @ T, -L / 2, L / 2, .08, {'front': 2.15, 'back': 1.85}.get(k, 1.95), (), 'tin', m_)
        b.slab(-L / 2, L / 2, -.02, .10, -.1, .08, 'block', M @ T)
    b.slab(-w / 2 - .2, w / 2 + .2, 0, d + .42, 0, .03, 'tin_red', M @ T_((0, -.25, 2.20)) @ Rx(-8))
    for i in range(5):
        b.slab(-.45 + i * .18, -.275 + i * .18, -.05, -.02, .1, 1.95, 'grey', M, along=2)
    for z in (.4, 1.6):
        b.slab(-.45, .45, -.07, -.05, z - .04, z + .04, 'post', M)


def washing(b, x, y, f, L=2.6, n=4, seed=0):
    """two posts, their bamboo poles, what dries on them"""
    M = T_((x, y, GL)) @ Rz(f)
    r = kit.rng(('washing', seed))
    for s in (-1, 1):
        b.tube([(s * L / 2, 0, 0), (s * L / 2, 0, 1.95)], .025, mat('zinc'), 6, m=M)
        b.slab(s * L / 2 - .02, s * L / 2 + .02, -.28, .28, 1.86, 1.90, 'zinc', M)
        b.slab(s * L / 2 - .2, s * L / 2 + .2, -.2, .2, -.02, .08, 'block', M)
    for y_ in (-.24, .24):
        b.tube([(-L / 2 - .2, y_, 1.93), (L / 2 + .2, y_, 1.93)], .018, mat('bamboo'), 5, m=M)
    for i in range(n):
        u = -L / 2 + .2 + (L - .4) * i / n
        w, h = (L - .4) / n * r.uniform(.65, .9), r.uniform(.55, 1.0)
        m, y_ = r.choice(('linen', 'curtain_b', 'linen', 'indigo', 'curtain')), (-.24, .24)[i % 2]
        b.sheet(lambda a, v: (u + a * w, y_ + .03 * np.sin(a * 9 + i) * (1 - v) + .012, 1.94 - h + v * h), 5, 2, mat(m), m=M)


def yard(b, s, y0, y1, k):
    """one yard between a back wall and its fence on the lane: k chooses what is in it"""
    x0, x1 = sorted((s * 12.9, s * 14.8))
    xm, ym = (x0 + x1) / 2, (y0 + y1) / 2
    al.plate(b, x0, x1, y0 + .1, y1 - .1, GL + .006, ('gravel', 'moss', 'soil')[k % 3])
    if k % 4 == 0:
        shed(b, s * 13.9, y0 + 1.2, -90 * s + 180, 1.9, 1.4, ('tin', 'tin_green')[k % 2])
        washing(b, xm, y1 - 2.0, 90, 2.4, 4, k)
    elif k % 4 == 1:
        al.tree(b, (xm, ym, GL), 3.8, 1.5, ('green', 'maple', 'blossom')[k % 3], 'bark', 560, .21, trunk=.09, limbs=5, seed=100 + k)
        for i in range(3):
            al.bush(b, (xm + s * .3, y0 + .7 + i * .9, GL + .1), .36, 24, ('bushy', 'azalea', 'green')[i], .16)
    elif k % 4 == 2:
        washing(b, xm, ym, 90, 2.8, 5, k)
        for i in range(4):                                                        # rows of leeks and cabbages
            b.slab(x0 + .3, x1 - .3, y0 + .5 + i * .42, y0 + .72 + i * .42, GL, GL + .09, 'soil')
            al.grass(b, x0 + .35, x1 - .35, y0 + .52 + i * .42, y0 + .70 + i * .42, GL + .09, 9, 'green', .20)
    else:
        al.bush(b, (xm, y0 + 1.0, GL + .3), (.7, .7, .8), 70, 'bushy', .18)
        for i in range(3):                                                        # the wood pile under its sheet of steel
            for j in range(5):
                b.lathe([(0, 0), (.07, 0), (.07, .5), (0, .5)], mat(('pale', 'bark', 'grey')[(i + j) % 3]), 6, 'X', m=T_((xm - .25, y1 - 1.6 + j * .15, GL + .08 + i * .135)))
        b.slab(xm - .4, xm + .4, y1 - 1.8, y1 - .85, GL + .52, GL + .54, 'tin_red')


def fences(col):
    """the yards' fences along the two lanes, and what stands behind them"""
    b = B('yards', 1)
    styles = ('board', 'block', 'bamboo', 'board', 'block')
    for s, ys in ((-1, (-26.5, -20.2, -14.3, -7.7, -1.2, 4.6, 10.4)), (1, (-26.0, -19.0, -13.0, -7.3, -1.0, 5.2, 11.2, 17.6))):
        for i, (y0, y1) in enumerate(zip(ys, ys[1:])):
            F = T_((s * 15.02, 0, GL)) @ Rz(90 * s * -1)                        # (its front on the lane)
            u = lambda y: -y * s
            a, c = sorted((u(y0), u(y1)))
            st = styles[(i * 2 + (s > 0)) % 5]
            g = a + (c - a) * (.3 if i % 2 else .68)                             # the wicket in it
            if st == 'bamboo':
                st = 'board' if (c - a) > 7 else st
            for p, q in ((a + .03, g - .45), (g + .45, c - .03)):
                n = 1 if q - p < 3.4 else 2
                al.garden_wall(b, p, q, (1.55, 1.7, 1.45)[i % 3], st, F)
            for k in range(5):
                b.slab(g - .42 + k * .168, g - .42 + k * .168 + .16, 0, .025, .08, 1.5, ('grey', 'brown', 'green_wood')[i % 3], F, along=2)
            for e in (-.46, .46):
                b.slab(g + e - .05, g + e + .05, -.05, .06, -.1, 1.7, 'post', F, along=2)
            yard(b, s, y0, y1, i + (s > 0) * 2)
    # the lanes' own ends, towards the belvedere
    for s in (-1, 1):
        al.garden_wall(b, -1.4, 1.4, 1.9, 'board', T_((s * 16.5, -27.6, GL)) @ Rz(180))
    b.done(coll=col)
    b = B('lane_poles', 2)                                                       # a pole in each lane, its wires
    for s in (-1, 1):
        P = [al.street_pole(b, (s * 17.55, y, GL), 6.9, 0.9, 90 * s + 180, 420, box=False) for y in (-9,)]
        for i in (0, 3):
            al.wires(b, P[0](i), (s * 18.3, 15.0, 5.0), .8, n=7)
            al.wires(b, P[0](i), (s * 18.3, -20.0, 5.0), .5, n=5)
    b.done(coll=col)


def lane_floor(col):
    """what lies on the two lanes' tar: the covered drain along the houses, a long trench made good, mends of other years,
    a cement step patch and a round cover, so that no stretch of it is bare"""
    b = B('lane_floor', 4)
    q = np.random.default_rng(44)
    for s in (-1, 1):
        al.paving(b, *sorted((s * 17.24, s * 17.72)), -27.4, 26.8, .137, sx=.48, sy=1.2, m_='concrete', bond=False)
        y = -26.0
        while y < 25:                                                            # (a trench down the middle, mended in lengths)
            L = q.uniform(3.5, 7.5)
            x, w = s * 16.35 + q.uniform(-.06, .06), q.uniform(.26, .36)
            b.poly([(x - w, y, .1262), (x + w, y + .04, .1262), (x + w, y + L, .1262), (x - w, y + L - .05, .1262)], ('asphalt', 'stone_dark', 'asphalt')[int(q.integers(3))])
            y += L + q.choice([0.0, 1.6, 3.0])
        for k in range(9):                                                       # (older mends, each of its own outline)
            cx, cy, r = s * q.uniform(15.75, 16.85), -25 + k * 5.7 + q.uniform(-1, 1), q.uniform(.45, .85)
            a = np.linspace(0, 2 * np.pi, 8)[:-1] + q.uniform(-.25, .25, 7)
            X = np.clip(cx + np.cos(a) * r * q.uniform(.75, 1.1, 7), *sorted((s * 15.27, s * 17.22)))
            b.poly([(float(u), float(cy + math.sin(t) * r * 1.5), .1240 + k % 2 * .0008) for u, t in zip(X, a)], ('stone_dark', 'asphalt', 'concrete')[k % 3])
        b.lathe([(.33, .0), (.33, .012), (.30, .014), (0, .013)], mat('steel'), 14, m=T_((s * 15.9, 3.0 * s, .122)))
    b.done(coll=col)


def lane_houses(col):
    """the neighbours on the other side of the lanes: simple, closed, each its own colour and roof"""
    W = lambda *q, **k: ('win', *q, {**dict(inside='curtain', sash=1), **k})
    H = [
        # (side, y, w, d, floors, axis, roof, lower wall, upper wall, front openings, upstairs)
        (-1, 15.6, 6.2, 6.4, 2, 'y', 'tile', ('lap', 'grey'), None, [('pdoor', 1.4, 0, 2.2, 2.0), W(-1.9, .9, -.3, 2.0, inside='frost')], [W(-.9, .6, .9, 1.7)]),
        (-1, 7.9, 6.0, 6.0, 1, 'x', 'tile_brown', ('plain', 'ochre'), None, [('pdoor', -2.2, 0, -1.4, 2.0), W(.2, .8, 2.0, 2.0, inside='shoji')], []),
        (-1, .2, 6.4, 6.2, 2, 'x', 'tile', ('plain', 'mist'), ('lap', 'navy'), [W(-2.2, .9, -.6, 2.0), ('pdoor', 1.3, 0, 2.1, 2.0)], [W(-1.8, .6, -.4, 1.7), W(.8, .6, 1.9, 1.7, inside='shoji')]),
        (-1, -8.1, 5.8, 6.2, 1, 'x', 'tile', ('vert', 'smoke'), None, [('amado', -2.0, .2, .2, 2.0), ('pdoor', 1.3, 0, 2.1, 2.0)], []),
        (-1, -16.2, 6.2, 6.4, 2, 'y', 'tile_blue', ('plain', 'cream'), None, [W(-2.0, .9, -.6, 2.0, inside='frost'), ('pdoor', 1.2, 0, 2.0, 2.0)], [W(-1.0, .6, 1.0, 1.8, cloth_='curtain_r')]),
        (1, 15.0, 6.2, 6.2, 2, 'x', 'tile', ('plain', 'rose'), None, [('pdoor', -2.2, 0, -1.4, 2.0), W(-.2, .9, 1.6, 2.0)], [W(-1.8, .6, -.4, 1.7), W(.6, .6, 1.8, 1.7)]),
        (1, 7.2, 5.8, 6.0, 1, 'x', 'tin_green', ('tin', 'tin'), None, [('shutter', -2.3, 0, .6, 2.2, dict(m_='shutter_g')), ('pdoor', 1.3, 0, 2.1, 2.0)], []),
        (1, -.6, 6.4, 6.4, 2, 'y', 'tile', ('lap', 'brown'), None, [W(-2.2, .9, -.6, 2.0, inside='frost'), ('pdoor', 1.0, 0, 1.8, 2.0)], [W(-.9, .6, .9, 1.7, inside='shoji')]),
        (1, -8.8, 6.0, 6.0, 1, 'x', 'tile', ('lap', 'green_wood'), None, [('pdoor', -2.0, 0, -1.2, 2.0), W(.2, .8, 2.0, 2.0)], []),
        (1, -16.8, 6.2, 6.4, 2, 'x', 'tile_brown', ('plain', 'cream'), None, [W(-2.0, .9, -.4, 2.0), ('pdoor', 1.2, 0, 2.0, 2.0)], [W(-1.6, .6, .0, 1.7, cloth_='curtain_b'), W(1.0, .7, 1.9, 1.6, inside='frost')]),
    ]
    for i, (s, y, w, d, fl, ax, roof, w1, w2, f1, f2) in enumerate(H):
        if i in (4, 9):                                                          # (the lanes' far ends: seen from afar)
            b = B('lane_house_%d' % i, 200 + i)
            al.neighbour(b, (s * 18.15, y, GL), '-X' if s > 0 else '+X', w, d, fl, ax, 'cream', roof, 27, 240 + i)
            b.done(coll=col)
            continue
        def more(b, S, h, i=i, w=w):
            if i % 2:
                al.meter(b, S['front'], .9 if i != 1 else -.6, 1.5)
            if i % 3 == 0:
                al.pot(b, (w / 2 - .5, -.3, -.02), .15, None, .3, 'terra', 'green', 26)
        side = [W(-.7, .9, .6, 1.9, inside='frost')]
        house(col, 'lane_house_%d' % i, (s * 18.15, y, GL), '-X' if s > 0 else '+X', w, d, fl, 2.6, 2.15, ax, 27, roof, w1, w2, front=f1, front2=f2, left=side, right=side, back=(), seed=200 + i, more=more)


def second_row(col):
    """the roofs behind: twelve plain houses, no two alike, and the trees between them"""
    b = B('second_row', 3)
    r = kit.rng('second_row')
    walls, roofs = ('grey', 'cream', 'mist', 'rose', 'brown', 'navy', 'ochre', 'smoke', 'white'), ('tile', 'tile_blue', 'tile', 'tile_brown', 'tile', 'tin_red')
    i = 0
    for s in (-1, 1):
        for x, ys in ((30.5, (17.0, 3.5, -11.0)), (43.0, (9.0, -12.5)), (55.5, (-1.5,))):
            for y in ys:
                w, d, f = r.uniform(6.2, 8.4), r.uniform(5.6, 7.2), 1 if r.random() < .3 else 2
                al.neighbour(b, (s * (x + r.uniform(-1.2, 1.2)), y + r.uniform(-1, 1), GL), r.choice(('-X', '+X', '-Y', '+Y', 7, -84)), w, d, f, 'xy'[i % 2], walls[(i * 4 + (s > 0)) % 9], roofs[(i * 5 + 1) % 6], r.uniform(23, 30), i)
                i += 1
    b.done(coll=col)


def slope_and_wood(col):
    """the belvedere's parapet beyond the end houses, the planted slope under it, the wood round the quarter"""
    b = B('belvedere_slope', 4)
    for x0, x1 in ((-76, -11.3), (25.3, 76)):
        n = round((x1 - x0) / 4.2)
        for i in range(n):
            a, c = x0 + (x1 - x0) * i / n, x0 + (x1 - x0) * (i + 1) / n
            b.slab(a + .005, c - .005, 52.35, 52.55, -.4, 1.02, 'concrete')
            b.slab(a, c, 52.30, 52.60, 1.02, 1.10, 'concrete')
    q = np.random.default_rng(17)

    def land(u, v):
        x, y = -84 + 168 * u, 52.5 + 42 * v
        dip = np.where(np.abs(x - 1) < 12, 1.5, np.where((x > 10) & (x < 26), .0, .3))
        y2 = np.where((x > 10) & (x < 26), y + 9 * (1 - v), y)
        return x, y2, .05 - dip - 11.5 * v ** .8 + .5 * np.sin(x * .31) * np.sin(y * .4) * v
    b.sheet(land, 32, 6, mat('moss'), edge=False)
    at = lambda x, y: float(land((x + 84) / 168, (y - 52.5) / 42)[2])
    k = 0
    for y, n, h in ((56.5, 15, 4.8), (64.0, 13, 6.2)):
        for i in range(n):
            x = -80 + 160 * (i + q.uniform(.2, .8)) / n
            if 12 < x < 30 and y < 66:                                           # (the painting's gap and the great cherry's own ground)
                continue
            lim = -1.2 - at(x, y) if -10 < x < 12 else 99
            hh = min(h * q.uniform(.8, 1.15), lim)
            if hh < 2:
                al.bush(b, (x, y, at(x, y) + .2), (1.3, 1.1, 1.0), 16, 'bushy', .6, sides_=5)
                continue
            al.far_tree(b, (x, y + q.uniform(-1.5, 1.5), at(x, y)), hh, 1.7 + hh * .17, 300 + k, ('green', 'bushy', 'green', 'maple', 'cedar')[k % 5], 260, .44)
            k += 1
    b.done(coll=col)
    b = B('wood', 5)
    k = 0
    P = [(x, 47.8) for x in (48.0, 56, 66)] + [(50.0, 21.0), (60, 19.5), (70, 8), (69, -14), (60, -33), (33, -35)]
    kinds = {m_: [] for m_ in ('green', 'maple', 'blossom')}
    low = {m_: [] for m_ in kinds}
    for s in (-1, 1):                                                            # (single trees: between them one sees the town)
        for x, y in P:
            kinds[('green', 'green', 'maple', 'green', 'blossom')[k % 5]].append((s * x + q.uniform(-2, 2), y + q.uniform(-1.5, 1.5), GL, q.uniform(.80, 1.15)))
            k += 1
        for i, (x, y, z, h) in enumerate(((9, -66, -3.0, 2.6), (15, -61, -2.0, 2.3), (23, -69, -3.8, 4.0), (31, -60, -1.9, 3.2), (42, -66, -3.0, 4.4), (55, -62, -2.2, 4.2))):
            low[('green', 'green', 'maple', 'green', 'blossom', 'green')[i]].append((s * x + q.uniform(-2, 2), y, z, h / 3.5))      # (on the slope under the railing, low: one sees over them)
        # a low hedge along the quarter's edge, and the fence at the back of the last gardens
        al.thicket(b, *sorted((s * 77.5, s * 79.0)), -48, 50, GL, 1.1, 40, 'bushy', 700 + (s > 0))
        al.thicket(b, *sorted((s * 22.0, s * 78)), -49.4, -48.2, GL, 1.1, 40, 'green', 710 + (s > 0))
    b.done(coll=col)
    for i, m_ in enumerate(kinds):                                               # (one shape of each kind, set at its places)
        pink = m_ == 'blossom'
        al.grove(col, 'edge_' + m_, lambda t: al.far_tree(t, (0, 0, 0), 6.8, 2.7, 400 + i, m_, *((2600, .17) if pink else (3600, .25))), kinds[m_], 430 + i)
        al.grove(col, 'slope_' + m_, lambda t: al.far_tree(t, (0, 0, 0), 3.5, 1.8, 450 + i, m_, *((1300, .14) if pink else (1700, .21))), low[m_], 470 + i)


def build(collection):
    al.LIGHT[0] = True
    for f in (fences, lane_floor, lane_houses, second_row, slope_and_wood):
        f(collection)
    al.LIGHT[0] = False
    for o in collection.all_objects:
        o['kind'] = 'solid'
        if o.name in ('wood', 'second_row'):                            # (so far off, they take no sky from the painted street)
            o.visible_diffuse = o.visible_glossy = False
    return list(collection.all_objects)


VIEWS = {'lane_left': ((-16.5, 26, 1.6), (-16.5, 0, 1.6), 24), 'lane_right': ((16.5, 26, 1.6), (16.5, 0, 1.6), 24), 'above': ((0, -2, 14), (-30, 10, 0), 20), 'slope': ((-20, 50, 6), (-40, 75, -6), 22)}
if __name__ == '__main__':
    al.main('backyards', build, VIEWS)
