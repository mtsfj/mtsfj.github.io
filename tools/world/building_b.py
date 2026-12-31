"""Building B: the dark three-storey building just behind the street pole on the right, a whole building in 3D.

    blender -b --factory-startup -P tools/world/building_b.py -- [--preview DIR] [--render DIR] [--samples N] [--frames N]

Builds the scene (the painting's camera, the evening sky, the pole's lamp as light), B into the collection 'building_b',
exports assets/world_parts/building_b.glb; --preview DIR writes quick looks for review (sheet.png); --render DIR the proofs:
front.png, compare.png, close.png, back.png and orbit.mp4.

Where it stands (the painting's camera, tools/zombie_sol.py; Blender axes: x right of the eye's line, y depth, z up):
- its front on the right fronts' plane x = 4.62, from its corner on the alley (18.4 m deep, column 941) to the tall narrow
  building C (12.1 m, column 1066), most of it behind the pole from column 1023; the alley's 3 m between it and the
  Pokemon Center's side (21.4 m); 8.4 m deep into the block (to x = 13.0);
- its heights read on the painting at those depths: its roof edge at 8.9 m (the coping, row 230 at the corner, 130 at
  column 995), a higher part from 15.0 m deep to C (its edge at column 995) up to 9.7 m; the ledge over the ground floor
  at 3.45 m; the ground floor's shop window (columns 957..998: 17.25 to 14.9 m deep, 1.05 to 2.47 m up) lit dimly, a
  pendant lamp in it; the pale entrance beside it (columns 1003..1022) up to 2.45 m; on the first floor a dark window (3.97
  to 5.24 m) behind a shallow balcony (its floor 3.5 m, its railing to 4.33); on the second a lit window (6.08 to 7.49 m)
  under a projecting hood, its balcony at 5.72 m; a downpipe down the corner; the bicycle at its foot (column 965, row 697:
  4.06 m right of the eye's line, 14.5 to 15.7 m deep, tools/zombie_sol.py's OBST).
What the painting does not show, built as such a building has it: the shop's room (counter, register, shelves of goods,
the pendant), the entrance hall and its letterboxes; the rooms behind the windows (a lit living room: shelves, a lamp, a
picture, a plant; a dark bedroom behind its curtain); on the alley side windows on every floor, AC units on brackets, a
service door, meters, a second downpipe; at the back deep balconies with railings, laundry poles, AC units and plants,
sliding windows, a back door, propane cylinders; on the roof the parapets' coping, the membrane, a water tank on its stand,
a TV antenna, vent stacks; on the wall against C, vents.
Colours: each surface's mean colour in assets/poster_settled.webp (SAMPLES), fitted channel by channel (FIT) so that the
painting's camera renders each surface at its sampled colour under the scene's light.
"""
import math
import os
import sys

import bmesh
import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402
import props as P  # noqa: E402

X0, YN, YC, XB = C.XR, 12.1, 18.4, 13.0        # the front's plane, its end at C, its corner on the alley, its back
Z_ROOF, Z_HIGH, Z_HIGH_Y = 8.75, 9.55, 15.0     # the roof edge (under the coping), the higher part and where it starts
LEDGE = 3.45
FLOORS = [(0.15, 3.3), (3.6, 5.6), (5.85, 8.25)]   # each storey's floor and ceiling
SHOP = (14.9, 17.25, 1.05, 2.47)                # the shop window: y from, to, z from, to
ENTRY = (13.55, 14.65, 0.15, 2.45)              # the pale entrance
WIN2 = (14.75, 16.75, 3.97, 5.24, 3.50)         # first floor: its window, and its balcony's floor
WIN3 = (14.65, 16.75, 6.10, 7.30, 5.75)         # second floor

SAMPLES = {
    'wall': (20, 24, 44),            # the front (x 947..1020, rows 240..680, round the windows)
    'coping': (33, 35, 63),          # the roof edge (x 985..1010, rows 150..175)
    'ledge': (10, 14, 26),           # the ledge over the ground floor (rows 496..503)
    'win3': (112, 77, 49),           # the lit window
    'win2': (14, 19, 36),            # the dark one
    'shop': (68, 51, 54),            # the shop window
    'entry': (51, 49, 52),           # the pale entrance
    'rail3': (62, 41, 33),           # the second floor's railing, lit by its window
}
FIT = {
    'wall': (95, 112, 172), 'coping': (150, 165, 225), 'ledge': (40, 50, 75),
}


def mats():
    return dict(
        wall=C.material('b_wall', FIT['wall'], rough=0.85, noise=0.15, scale=3, kind='plaster', gain=1.0),
        coping=C.material('b_coping', FIT['coping'], rough=0.5, noise=0.08, kind='metal', metal=0.3, gain=1.0),
        ledge=C.material('b_ledge', FIT['ledge'], rough=0.7, noise=0.12, kind='concrete', gain=1.0),
        frame=C.material('b_window_frame', (45, 48, 58), rough=0.35, metal=0.85, noise=0.03, kind='metal', gain=1.0),
        steel=C.material('b_steel', (70, 75, 95), rough=0.4, metal=0.85, noise=0.06, kind='metal', gain=1.0),
        rail_lit=C.material('b_rail_lit', (170, 120, 90), rough=0.45, metal=0.5, kind='metal', gain=1.0),
        roof=C.material('b_roof', (80, 82, 92), rough=0.9, noise=0.3, scale=3, kind='roof', gain=1.0),
        glass=C.glass('b_glass', (215, 220, 230), rough=0.02, ior=1.12),
        glass_dark=C.glass('b_glass_dark', (200, 205, 220), rough=0.02, ior=1.35),
        frost=C.material('b_frosted', (225, 222, 225), rough=0.6, noise=0.0, transmission=1.0, ior=1.15, gain=1.0),
        warm=C.material('b_room_warm', (215, 180, 135), rough=0.85, kind='plaster', gain=1.0, noise=0.05),
        dim=C.material('b_room_dim', (45, 50, 70), rough=0.9, kind='plaster', gain=1.0, noise=0.05),
        curtain_warm=C.material('b_curtain_warm', (225, 190, 130), rough=0.9, kind='fabric', gain=1.0, noise=0.1),
        curtain_dim=C.material('b_curtain_dim', (45, 52, 85), rough=0.95, kind='fabric', gain=1.0, noise=0.1),
        wood=C.material('b_wood', (125, 85, 55), rough=0.6, kind='wood', gain=1.0, grain_axis='Y'),
    )


def build(col):
    M = mats()
    PM = P.mats()
    shell(col, M)
    front(col, M, PM)
    side(col, M, PM)
    back(col, M, PM)
    roof(col, M, PM)


# ---------------------------------------------------------------- the shell
def shell(col, M):
    """The block, its two roofs' parapets and coping, the ledge, the base; every room pocket and opening cut."""
    body = C.box('b_body', (X0, YN, 0.0), (XB, YC, Z_ROOF), M['wall'], col, bevel=0)
    high = C.box('b_high', (X0, YN, Z_ROOF - 0.1), (XB, Z_HIGH_Y, Z_HIGH), M['wall'], col, bevel=0)
    cuts = [((X0 + 0.25, SHOP[0] - 0.6, 0.15), (X0 + 4.5, SHOP[1] + 0.4, 3.2)),          # the shop
            ((X0 + 0.25, ENTRY[0] - 0.05, 0.15), (X0 + 2.5, ENTRY[1] + 0.05, 3.0)),       # the entrance hall
            ((X0 + 0.25, WIN2[0] - 0.6, 3.62), (X0 + 4.0, WIN2[1] + 0.6, 5.6)),           # the first floor's room
            ((X0 + 0.25, WIN3[0] - 0.6, 5.84), (X0 + 4.0, WIN3[1] + 0.6, 8.2))]           # the second floor's
    for (y0, y1, z0, z1) in [SHOP[:4], ENTRY, WIN2[:4], WIN3[:4]]:
        cuts.append(((X0 - 0.1, y0, z0), (X0 + 0.3, y1, z1)))
    for k in SIDE_WINDOWS + BACK_WINDOWS:
        cuts += k_pocket(k)
    for i, (a, b) in enumerate(cuts):
        C.boolean(body, C.box('cut_%d' % i, a, b, M['wall'], col, bevel=0))
    for nm, (y0, y1, ztop, ob) in {'low': (Z_HIGH_Y, YC, Z_ROOF, body), 'high': (YN, Z_HIGH_Y, Z_HIGH, high)}.items():
        C.boolean(ob, C.box('cut_well_' + nm, (X0 + 0.2, y0 + 0.2, ztop - 0.5), (XB - 0.2, y1 - 0.2, ztop + 1), M['wall'], col, bevel=0))
        C.box('b_roof_' + nm, (X0 + 0.2, y0 + 0.2, ztop - 0.52), (XB - 0.2, y1 - 0.2, ztop - 0.48), M['roof'], col)
        cap = C.box('b_coping_' + nm, (X0 - 0.07, y0 - 0.07, ztop), (XB + 0.07, y1 + 0.07, ztop + 0.14), M['coping'], col, bevel=0)
        C.boolean(cap, C.box('cut_cap_' + nm, (X0 + 0.18, y0 + 0.18, ztop - 0.5), (XB - 0.18, y1 - 0.18, ztop + 1), M['wall'], col, bevel=0))
        C.bev(cap, 0.01)
    C.bev(body, 0.015); C.bev(high, 0.015)
    # the ledge over the ground floor, round the front and the alley side; the floor lines at the back; the base
    C.box('b_ledge', (X0 - 0.06, YN, LEDGE - 0.12), (X0 + 0.02, YC + 0.06, LEDGE), M['ledge'], col)
    C.box('b_ledge_side', (X0, YC - 0.02, LEDGE - 0.12), (XB + 0.06, YC + 0.06, LEDGE), M['ledge'], col)
    C.box('b_base', (X0 - 0.03, YN, 0.0), (X0 + 0.02, YC + 0.03, 0.4), M['ledge'], col)
    C.box('b_base_side', (X0, YC - 0.02, 0.0), (XB + 0.03, YC + 0.03, 0.4), M['ledge'], col)
    C.box('b_base_back', (XB - 0.02, YN, 0.0), (XB + 0.03, YC, 0.4), M['ledge'], col)
    # the floor lines: thin bands at each floor's level round the back and the wall against C (the slabs' edges)
    for z in (5.72, ):
        C.box('b_floor_band_side', (X0, YC - 0.02, z - 0.08), (XB + 0.04, YC + 0.04, z), M['ledge'], col)
    for z in (3.45, 5.72):
        C.box('b_floor_band_party', (X0, YN - 0.04, z - 0.08), (XB + 0.04, YN + 0.02, z), M['ledge'], col)
        C.box('b_floor_band_back', (XB - 0.02, YN - 0.04, z - 0.08), (XB + 0.04, YC + 0.04, z), M['ledge'], col)


# windows on the alley side (y = YC, facing +y; u = x) and the back (x = XB, facing +x; u = y): u0, u1, z0, z1, lit
SIDE_WINDOWS = [('side', 9.2, 10.2, 1.4, 2.2, 'frost'), ('side', 11.2, 12.0, 1.5, 2.1, 'frost'),
                ('side', 9.2, 10.4, 4.0, 5.1, 'lit'), ('side', 11.3, 12.3, 4.1, 5.0, 'dim'),
                ('side', 9.2, 10.4, 6.3, 7.4, 'dim'), ('side', 11.3, 12.3, 6.4, 7.3, 'lit')]
BACK_WINDOWS = [('back', 13.2, 14.4, 3.65, 5.55, 'lit'), ('back', 15.6, 16.8, 3.65, 5.55, 'dim'),
                ('back', 13.2, 14.4, 5.9, 7.95, 'dim'), ('back', 15.6, 16.8, 5.9, 7.95, 'lit'),
                ('back', 15.4, 16.4, 1.2, 2.2, 'frost')]


def k_pocket(k):
    """the cuts for a window on the side or the back: the opening and a room pocket 1.6 m deep behind it"""
    face, u0, u1, z0, z1, _ = k
    pz0, pz1 = z0 - 0.5, z1 + 0.45
    if face == 'side':
        return [((u0 - 0.6, YC - 1.6, pz0), (u1 + 0.6, YC - 0.2, pz1)), ((u0, YC - 0.3, z0), (u1, YC + 0.1, z1))]
    return [((XB - 1.6, u0 - 0.6, pz0), (XB - 0.2, u1 + 0.6, pz1)), ((XB - 0.3, u0, z0), (XB + 0.1, u1, z1))]


def liner(col, name, a, b, mat, open_side='x0'):
    """A room's inner skin: its ceiling, floor and walls, so that what a window shows is the room's own surfaces; open on
    the window's side (x0: a front window; y1: one on the alley side)."""
    (x0, y0, z0), (x1, y1, z1) = a, b
    t = 0.02
    walls = {'x0': ((x0, y0, z0), (x0 + t, y1, z1)), 'x1': ((x1 - t, y0, z0), (x1, y1, z1)),
             'y0': ((x0, y0, z0), (x1, y0 + t, z1)), 'y1': ((x0, y1 - t, z0), (x1, y1, z1))}
    r = [((x0, y0, z1 - t), (x1, y1, z1)), ((x0, y0, z0), (x1, y1, z0 + t))] + [v for k, v in walls.items() if k != open_side]
    C.boxes(name, r, [mat], col, bevel=0)


def window_k(col, M, PM, k, i):
    """A window on the side or the back: frame, sash, glass (clear, or frosted on the ground floor), a sill, its pocket
    lined, a curtain, a light in it if lit."""
    face, u0, u1, z0, z1, kind = k
    name = 'b_%s_win_%d' % (face, i)
    g = M['frost'] if kind == 'frost' else (M['glass'] if kind == 'lit' else M['glass_dark'])
    room = M['warm'] if kind == 'lit' else M['dim']
    um = (u0 + u1) / 2
    w = 0.05
    if face == 'side':
        yc = YC - 0.12
        C.boxes(name + '_frame', [((u0, yc - 0.03, z0), (u0 + w, yc + 0.03, z1)), ((u1 - w, yc - 0.03, z0), (u1, yc + 0.03, z1)),
                                  ((u0, yc - 0.03, z0), (u1, yc + 0.03, z0 + w)), ((u0, yc - 0.03, z1 - w), (u1, yc + 0.03, z1)),
                                  ((um - 0.02, yc - 0.04, z0), (um + 0.02, yc + 0.0, z1))], [M['frame']], col)
        C.box(name + '_glass', (u0 + w, yc - 0.005, z0 + w), (u1 - w, yc + 0.005, z1 - w), g, col, bevel=0)
        C.box(name + '_sill', (u0 - 0.05, YC - 0.02, z0 - 0.05), (u1 + 0.05, YC + 0.08, z0), M['ledge'], col)
        liner(col, name + '_room', (u0 - 0.58, YC - 1.58, z0 - 0.48), (u1 + 0.58, YC - 0.22, z1 + 0.43), room, open_side='y1')
        if kind != 'frost':
            for j in range(10):
                x = u0 + 0.06 + j * 0.05
                C.box(name + '_curtain', (x, yc - 0.2 - 0.02 * (j % 2), z0 + 0.03), (x + 0.05, yc - 0.17 - 0.02 * (j % 2), z1 - 0.03),
                      M['curtain_warm' if kind == 'lit' else 'curtain_dim'], col, bevel=0.005)
        lp = (um, YC - 0.9, z1 + 0.3)
    else:
        xc = XB - 0.12
        C.boxes(name + '_frame', [((xc - 0.03, u0, z0), (xc + 0.03, u0 + w, z1)), ((xc - 0.03, u1 - w, z0), (xc + 0.03, u1, z1)),
                                  ((xc - 0.03, u0, z0), (xc + 0.03, u1, z0 + w)), ((xc - 0.03, u0, z1 - w), (xc + 0.03, u1, z1)),
                                  ((xc, um - 0.02, z0), (xc + 0.04, um + 0.02, z1))], [M['frame']], col)
        C.box(name + '_glass', (xc - 0.005, u0 + w, z0 + w), (xc + 0.005, u1 - w, z1 - w), g, col, bevel=0)
        C.box(name + '_sill', (XB - 0.02, u0 - 0.05, z0 - 0.05), (XB + 0.08, u1 + 0.05, z0), M['ledge'], col)
        r = room
        (x0, y0, zz0), (x1, y1, zz1) = (XB - 1.58, u0 - 0.58, z0 - 0.48), (XB - 0.22, u1 + 0.58, z1 + 0.43)
        C.boxes(name + '_room', [((x0, y0, zz1 - 0.02), (x1, y1, zz1)), ((x0, y0, zz0), (x1, y1, zz0 + 0.02)),
                                 ((x0, y0, zz0), (x1, y0 + 0.02, zz1)), ((x0, y1 - 0.02, zz0), (x1, y1, zz1)),
                                 ((x0, y0, zz0), (x0 + 0.02, y1, zz1))], [r], col, bevel=0)
        if kind != 'frost':
            for j in range(10):
                y = u0 + 0.06 + j * 0.05
                C.box(name + '_curtain', (xc - 0.2 - 0.02 * (j % 2), y, z0 + 0.03), (xc - 0.17 - 0.02 * (j % 2), y + 0.05, z1 - 0.03),
                      M['curtain_warm' if kind == 'lit' else 'curtain_dim'], col, bevel=0.005)
        lp = (XB - 0.9, um, z1 + 0.3)
    if kind == 'lit':
        C.point_light(name + '_light', lp, 90.0, (255, 195, 130), col, radius=0.2)
    elif kind == 'frost':
        C.point_light(name + '_light', lp, 15.0, (220, 220, 230), col, radius=0.2)


# ---------------------------------------------------------------- the street front
def front(col, M, PM):
    shop(col, M, PM)
    entry(col, M, PM)
    window(col, M, 'b_win2', WIN2, lit=False)
    window(col, M, 'b_win3', WIN3, lit=True)
    balcony(col, M, 'b_bal2', WIN2)
    balcony(col, M, 'b_bal3', WIN3, lit=True)
    hood(col, M, WIN3, depth=0.12)
    hood(col, M, WIN2, depth=0.08)
    # the downpipe down the corner (just round it, on the alley side: the painting's line down column 944)
    P.downpipe(col, 'b_dp_corner', X0 + 0.12, YC + 0.11, Z_ROOF - 0.05, 0.0, '+y', M=PM)
    # the bicycle at its foot, parked along the wall
    P.bicycle(col, 'b_bicycle', (4.06, 15.62, 0.15), (4.06, 14.55, 0.15), M=PM)


def frame_of(col, name, y0, y1, z0, z1, x, frame, mullions=(), w=0.05):
    r = [((x - 0.04, y0, z0), (x + 0.04, y0 + w, z1)), ((x - 0.04, y1 - w, z0), (x + 0.04, y1, z1)),
         ((x - 0.04, y0, z0), (x + 0.04, y1, z0 + w)), ((x - 0.04, y0, z1 - w), (x + 0.04, y1, z1))]
    for m in mullions:
        r.append(((x - 0.04, m - w / 2, z0), (x + 0.04, m + w / 2, z1)))
    C.boxes(name, r, [frame], col, bevel=0.004)


def shop(col, M, PM):
    """The ground floor's shop window: two panes in a dark frame set into the wall, a sill; the room behind it lit low: a
    counter with its register, shelves of goods, a pendant lamp, a plant, a poster."""
    y0, y1, z0, z1 = SHOP
    x = X0 + 0.14
    ym = (y0 + y1) / 2
    frame_of(col, 'b_shop_frame', y0, y1, z0, z1, x, M['frame'], mullions=[ym], w=0.06)
    C.box('b_shop_glass', (x - 0.006, y0 + 0.05, z0 + 0.05), (x + 0.006, y1 - 0.05, z1 - 0.05), M['glass'], col, bevel=0)
    C.box('b_shop_sill', (X0 - 0.08, y0 - 0.05, z0 - 0.06), (x, y1 + 0.05, z0), M['ledge'], col)
    room = C.material('b_shop_room', (175, 150, 140), rough=0.8, kind='plaster', gain=1.0, noise=0.05)
    floor = C.material('b_shop_floor', (130, 95, 70), rough=0.5, kind='wood', gain=1.0, grain_axis='Y')
    rx = X0 + 0.25
    liner(col, 'b_shop_liner', (rx, y0 - 0.6, 0.13), (rx + 4.25, y1 + 0.4, 3.2), room)
    C.box('b_shop_floor', (rx, y0 - 0.6, 0.15), (rx + 4.25, y1 + 0.4, 0.17), floor, col, bevel=0)
    C.box('b_shop_counter', (rx + 1.6, y0 + 0.2, 0.17), (rx + 2.2, y1 - 0.4, 0.95), M['wood'], col)
    C.box('b_shop_counter_top', (rx + 1.55, y0 + 0.15, 0.95), (rx + 2.25, y1 - 0.35, 1.0),
          C.material('b_counter_top', (190, 180, 165), rough=0.3, kind='paint', gain=1.0), col)
    C.box('b_register', (rx + 1.75, y0 + 0.35, 1.0), (rx + 2.05, y0 + 0.7, 1.15), PM['dark'], col)
    C.box('b_register_screen', (rx + 1.75, y0 + 0.4, 1.15), (rx + 1.78, y0 + 0.65, 1.3),
          C.emissive('b_register_glow', (150, 220, 170), 1.5), col)
    goods = [C.material('b_good_%d' % i, c, rough=0.5, kind='paint', gain=1.0)
             for i, c in enumerate([(200, 80, 70), (220, 190, 120), (90, 130, 170), (230, 225, 210), (110, 150, 90)])]
    for zi, z in enumerate((0.5, 1.1, 1.7, 2.3)):
        C.box('b_shop_shelf', (rx + 3.6, y0 - 0.5, z), (rx + 4.0, y1 + 0.3, z + 0.04), M['wood'], col)
        yy = y0 - 0.45
        k = zi
        while yy < y1 + 0.15:
            w = 0.1 + 0.06 * ((k * 7) % 3)
            h = 0.12 + 0.06 * ((k * 5) % 4)
            C.box('b_shop_item', (rx + 3.65, yy, z + 0.04), (rx + 3.95, yy + w, z + 0.04 + h), goods[k % 5], col)
            yy += w + 0.04; k += 1
    for yy in (y0 - 0.5, y1 + 0.26):
        C.box('b_shop_upright', (rx + 3.6, yy, 0.17), (rx + 4.0, yy + 0.04, 2.6), M['wood'], col)
    # the pendant: a cord, a cone shade, a warm bulb under it
    px, py = rx + 1.2, ym + 0.35
    C.cylinder('b_shop_cord', (px, py, 3.2), (px, py, 2.35), 0.006, M['frame'], col, seg=6)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=False, segments=24, radius1=0.2, radius2=0.04, depth=0.16)
    bmesh.ops.translate(bm, vec=(px, py, 2.27), verts=bm.verts)
    shade = C.mesh_object('b_shop_shade', bm, [C.material('b_shade', (210, 200, 195), rough=0.5, kind='paint', gain=1.0)],
                          col, smooth=True)
    sol = shade.modifiers.new('solid', 'SOLIDIFY'); sol.thickness = 0.01
    C.cylinder('b_shop_bulb', (px, py, 2.22), (px, py, 2.17), 0.05, C.emissive('b_bulb', (255, 220, 180), 10.0), col)
    C.point_light('b_shop_light', (px, py, 2.1), 70.0, (255, 200, 170), col, radius=0.05)
    C.area_light('b_shop_fill', (rx + 2.0, ym, 3.1), 2.5, 140.0, (255, 210, 200), col)
    P.plant(col, 'b_shop_plant', (rx + 0.4, y1 + 0.1, 0.17), s=0.9, M=PM)
    C.box('b_shop_poster', (rx + 4.22, y0 + 0.2, 1.2), (rx + 4.24, y0 + 0.8, 2.0),
          C.material('b_poster', (210, 120, 90), rough=0.6, kind='plain', gain=1.0), col)


def entry(col, M, PM):
    """The pale entrance: a frosted glass door in a recess, a lit hall behind with letterboxes; an intercom by it."""
    y0, y1, z0, z1 = ENTRY
    x = X0 + 0.10
    frame_of(col, 'b_entry_frame', y0, y1, z0, z1, x, M['frame'], w=0.06)
    C.box('b_entry_glass', (x - 0.01, y0 + 0.06, z0 + 0.1), (x + 0.01, y1 - 0.06, z1 - 0.06), M['frost'], col, bevel=0)
    C.box('b_entry_kick', (x - 0.02, y0 + 0.06, z0 + 0.02), (x - 0.008, y1 - 0.06, z0 + 0.3), PM['steel'], col)
    C.cylinder('b_entry_handle', (x - 0.06, y0 + 0.18, 0.9), (x - 0.06, y0 + 0.18, 1.3), 0.012, PM['steel'], col, seg=8)
    C.box('b_entry_step', (X0 - 0.15, y0, 0.0), (x, y1, 0.18), M['ledge'], col)
    hall = C.material('b_hall', (200, 195, 190), rough=0.8, kind='plaster', gain=1.0)
    liner(col, 'b_hall_liner', (X0 + 0.25, y0 - 0.05, 0.13), (X0 + 2.5, y1 + 0.05, 3.0), hall)
    C.point_light('b_hall_light', (X0 + 1.6, (y0 + y1) / 2, 2.6), 160.0, (235, 230, 225), col, radius=0.1)
    C.box('b_hall_lamp', (X0 + 1.1, (y0 + y1) / 2 - 0.1, 2.95), (X0 + 1.3, (y0 + y1) / 2 + 0.1, 2.98),
          C.emissive('b_hall_lamp_glow', (240, 235, 230), 6.0), col)
    for j in range(3):
        for i in range(2):
            C.box('b_letterbox', (X0 + 0.8 + 0.3 * j, y1 + 0.02 - 0.25, 1.1 + 0.25 * i), (X0 + 1.08 + 0.3 * j, y1 + 0.02, 1.32 + 0.25 * i),
                  PM['steel'], col)
    # the intercom panel on the pier between the shop window and the door
    C.box('b_intercom', (X0 - 0.03, 14.7, 1.3), (X0, 14.82, 1.5), PM['unit'], col)
    C.cylinder('b_intercom_button', (X0 - 0.035, 14.76, 1.36), (X0 - 0.03, 14.76, 1.36), 0.012, PM['dark'], col, seg=8)


def window(col, M, name, spec, lit):
    """A front window set into the wall: its frame, a sash bar, glass; behind, a room (lit warm and furnished, or dark with
    its curtain)."""
    y0, y1, z0, z1, _ = spec
    x = X0 + 0.16
    frame_of(col, name + '_frame', y0, y1, z0, z1, x, M['frame'], mullions=[y0 + (y1 - y0) * 0.55], w=0.06)
    C.box(name + '_glass', (x - 0.006, y0 + 0.05, z0 + 0.05), (x + 0.006, y1 - 0.05, z1 - 0.05),
          M['glass'] if lit else M['glass_dark'], col, bevel=0)
    rx = X0 + 0.25
    if lit:
        liner(col, name + '_liner', (rx, y0 - 0.6, z0 - 0.24), (rx + 3.75, y1 + 0.6, z1 + 0.71), M['warm'])
        for i in range(14):
            yy = y0 + 0.08 + i * 0.045
            xx = x + 0.12 + 0.03 * (i % 2)
            C.box(name + '_curtain', (xx, yy, z0 + 0.02), (xx + 0.03, yy + 0.05, z1 - 0.02), M['curtain_warm'], col, bevel=0.005)
        C.box(name + '_shelf', (rx + 3.3, y0 + 0.3, z0 - 0.24), (rx + 3.73, y1 - 0.5, z0 + 1.0), M['wood'], col)
        for k in range(6):
            yy = y0 + 0.35 + k * 0.17
            C.box(name + '_book', (rx + 3.35, yy, z0 + 0.4), (rx + 3.68, yy + 0.1, z0 + 0.66 + 0.04 * (k % 3)),
                  bpy.data.materials['b_good_%d' % (k % 5)], col)
        C.box(name + '_picture', (rx + 3.71, y0 + 0.9, z0 + 0.4 + 0.75), (rx + 3.73, y0 + 1.4, z0 + 1.2 + 0.25),
              C.material('b_picture', (70, 60, 45), rough=0.6, kind='plain', gain=1.0), col)
        C.cylinder(name + '_lamp', (rx + 1.6, (y0 + y1) / 2, z1 + 0.68), (rx + 1.6, (y0 + y1) / 2, z1 + 0.6), 0.18,
                   C.emissive('b_room_lamp', (255, 220, 170), 8.0), col)
        C.area_light(name + '_light', (rx + 1.6, (y0 + y1) / 2, z1 + 0.55), 1.5, 1300.0, (255, 196, 115), col)
        P.plant(col, name + '_plant', (rx + 0.35, y1 - 0.25, z0 - 0.24), s=0.7)
    else:
        liner(col, name + '_liner', (rx, y0 - 0.6, z0 - 0.35), (rx + 3.75, y1 + 0.6, z1 + 0.36), M['dim'])
        for i in range(int((y1 - y0) / 0.05)):
            yy = y0 + 0.06 + i * 0.05
            xx = x + 0.12 + 0.025 * (i % 2)
            C.box(name + '_curtain', (xx, yy, z0 + 0.03), (xx + 0.025, min(yy + 0.055, y1 - 0.06), z1 - 0.03),
                  M['curtain_dim'], col, bevel=0.005)


def balcony(col, M, name, spec, lit=False):
    """A shallow balcony across the window: a slab on the wall, a railing of flat bars, its top rail."""
    y0, y1, _, _, zf = spec
    d = 0.16
    ya, yb = y0 - 0.25, y1 + 0.25
    C.box(name + '_slab', (X0 - d, ya, zf - 0.12), (X0, yb, zf), M['ledge'], col)
    rail = M['rail_lit'] if lit else M['steel']
    h = 0.85
    r = [((X0 - d + 0.01, ya, zf + h - 0.04), (X0 - d + 0.06, yb, zf + h)),
         ((X0 - d + 0.02, ya, zf + 0.06), (X0 - d + 0.05, yb, zf + 0.09))]
    for yy in (ya, yb - 0.04):
        r.append(((X0 - d + 0.01, yy, zf), (X0, yy + 0.04, zf + h)))
        r.append(((X0 - d + 0.01, yy, zf + h - 0.04), (X0, yy + 0.04, zf + h)))
    n = int((yb - ya) / 0.2)
    for i in range(1, n):
        yy = ya + i * (yb - ya) / n
        r.append(((X0 - d + 0.02, yy - 0.012, zf + 0.06), (X0 - d + 0.05, yy + 0.012, zf + h - 0.04)))
    C.boxes(name + '_railing', r, [rail], col, bevel=0.004)


def hood(col, M, spec, depth=0.12):
    """A shallow hood over the window and its cheeks: the projecting surround the painting shows."""
    y0, y1, z0, z1, _ = spec
    C.box('b_hood', (X0 - depth, y0 - 0.3, z1 + 0.05), (X0, y1 + 0.3, z1 + 0.17), M['ledge'], col)
    for yy in (y0 - 0.3, y1 + 0.2):
        C.box('b_hood_cheek', (X0 - depth, yy, z0 - 0.1), (X0, yy + 0.1, z1 + 0.05), M['ledge'], col)


# ---------------------------------------------------------------- the alley side and the back
def side(col, M, PM):
    """The alley side: windows on every floor, AC units on brackets, a service door, meters, a second downpipe."""
    for i, k in enumerate(SIDE_WINDOWS):
        window_k(col, M, PM, k, i)
    P.ac_unit(col, 'b_side_ac1', (10.7, YC, 3.9), '+y', stand='wall', M=PM)
    P.ac_unit(col, 'b_side_ac2', (8.0, YC, 6.2), '+y', stand='wall', M=PM)
    P.meter(col, 'b_side_meter_e', (7.4, YC, 1.3), '+y', M=PM)
    P.meter(col, 'b_side_meter_g', (7.9, YC, 1.1), '+y', M=PM, kind='gas')
    # a service door near the back
    door = C.material('b_service_door', (110, 112, 125), rough=0.5, metal=0.5, kind='metal', gain=1.0)
    C.boxes('b_service_frame', [((12.0, YC - 0.05, 0.15), (12.05, YC + 0.05, 2.15)), ((12.85, YC - 0.05, 0.15), (12.9, YC + 0.05, 2.15)),
                                ((12.0, YC - 0.05, 2.1), (12.9, YC + 0.05, 2.15))], [PM['steel']], col)
    C.box('b_service_leaf', (12.05, YC - 0.02, 0.17), (12.85, YC + 0.01, 2.1), door, col)
    C.cylinder('b_service_knob', (12.75, YC + 0.01, 1.0), (12.75, YC + 0.07, 1.0), 0.025, PM['steel'], col, seg=12)
    C.box('b_service_step', (11.95, YC, 0.0), (12.95, YC + 0.35, 0.16), M['ledge'], col)
    P.wall_light(col, 'b_service_light', (12.45, YC, 2.4), '+y', M=PM, watts=6.0)
    P.downpipe(col, 'b_dp_side', 12.7, YC + 0.11, Z_ROOF - 0.05, 0.0, '+y', M=PM)


def back(col, M, PM):
    """The back: deep balconies on the two floors with railings, laundry poles, AC units and plants; sliding windows; the
    back door and a window on the ground floor; propane cylinders; a downpipe."""
    for i, k in enumerate(BACK_WINDOWS):
        window_k(col, M, PM, k, i)
    for fl, zf in (('2', 3.55), ('3', 5.8)):
        name = 'b_back_bal' + fl
        d = 0.95
        C.box(name + '_slab', (XB, YN + 0.4, zf - 0.15), (XB + d, YC - 0.4, zf), M['ledge'], col)
        h = 1.05
        # a solid lower panel and a rail over it, as Japanese flats have
        C.box(name + '_panel', (XB + d - 0.05, YN + 0.4, zf), (XB + d, YC - 0.4, zf + 0.7),
              C.material('b_balcony_panel', (75, 82, 112), rough=0.6, kind='paint', gain=1.0), col)
        for yy in (YN + 0.4, YC - 0.45):
            C.box(name + '_end', (XB, yy, zf), (XB + d, yy + 0.05, zf + 0.7), M['ledge'], col)
        r = [((XB + d - 0.05, YN + 0.4, zf + h - 0.04), (XB + d + 0.02, YC - 0.4, zf + h)),
             ((XB, YN + 0.4, zf + h - 0.04), (XB + d, YN + 0.44, zf + h)), ((XB, YC - 0.44, zf + h - 0.04), (XB + d, YC - 0.4, zf + h))]
        yy = YN + 0.55
        while yy < YC - 0.5:
            r.append(((XB + d - 0.035, yy, zf + 0.7), (XB + d - 0.015, yy + 0.02, zf + h - 0.04))); yy += 0.15
        C.boxes(name + '_rail', r, [M['steel']], col, bevel=0.004)
        # the laundry pole on its two hangers, a towel and a shirt on it
        for yy in (YN + 0.6, YC - 0.6):
            C.box(name + '_hanger', (XB + 0.2, yy - 0.015, zf + 1.6), (XB + 0.24, yy + 0.015, zf + 2.05), PM['steel'], col)
        C.cylinder(name + '_pole', (XB + 0.22, YN + 0.5, zf + 1.62), (XB + 0.22, YC - 0.5, zf + 1.62), 0.017, PM['steel'], col, seg=10)
        cloth = C.material('b_laundry_' + fl, (210, 200, 185) if fl == '2' else (140, 170, 200), rough=0.9, kind='fabric', gain=1.0)
        C.box(name + '_towel', (XB + 0.2, 13.6, zf + 1.05), (XB + 0.24, 14.2, zf + 1.6), cloth, col)
        C.box(name + '_shirt', (XB + 0.2, 16.6, zf + 1.0), (XB + 0.24, 17.1, zf + 1.6), cloth, col)
        P.ac_unit(col, name + '_ac', (XB + 0.08, 17.25, zf), '+x', w=0.75, h=0.55, d=0.26, M=PM)
        P.plant(col, name + '_plant', (XB + 0.6, YN + 0.75, zf), s=0.8, M=PM)
    # the ground floor: the back door under a hood, its light, the propane cylinders, a downpipe
    door = C.material('b_back_door', (100, 105, 120), rough=0.5, metal=0.5, kind='metal', gain=1.0)
    C.boxes('b_back_door_frame', [((XB - 0.05, 13.4, 0.15), (XB + 0.05, 13.45, 2.15)), ((XB - 0.05, 14.25, 0.15), (XB + 0.05, 14.3, 2.15)),
                                  ((XB - 0.05, 13.4, 2.1), (XB + 0.05, 14.3, 2.15))], [PM['steel']], col)
    C.box('b_back_door_leaf', (XB - 0.02, 13.45, 0.17), (XB + 0.01, 14.25, 2.1), door, col)
    C.cylinder('b_back_door_knob', (XB + 0.01, 14.15, 1.0), (XB + 0.07, 14.15, 1.0), 0.025, PM['steel'], col, seg=12)
    C.box('b_back_door_step', (XB, 13.3, 0.0), (XB + 0.4, 14.4, 0.16), M['ledge'], col)
    P.wall_light(col, 'b_back_light', (XB, 13.85, 2.4), '+x', M=PM, watts=6.0)
    P.gas_cylinders(col, 'b_propane', (XB, 17.0, 0.0), '+x', M=PM)
    P.downpipe(col, 'b_dp_back', XB + 0.11, YN + 0.3, Z_HIGH - 0.05, 0.0, '+x', M=PM)
    # the wall against C: a few vents
    for (x, z) in ((7.0, 2.6), (9.5, 5.0), (11.0, 7.2)):
        C.box('b_party_vent', (x - 0.12, YN - 0.04, z - 0.12), (x + 0.12, YN, z + 0.12), PM['steel'], col)


def roof(col, M, PM):
    """On the roofs: the water tank on its stand (the high part), the TV antenna, vent stacks, an AC unit, a roof drain."""
    zl, zh = Z_ROOF - 0.48, Z_HIGH - 0.48
    P.water_tank(col, 'b_tank', (9.5, 13.6, zh), M=PM)
    P.antenna(col, 'b_antenna', (11.5, 17.2, zl), M=PM)
    P.vent_stack(col, 'b_vent1', (7.0, 17.5, zl), M=PM)
    P.vent_stack(col, 'b_vent2', (6.2, 13.2, zh), h=0.5, M=PM)
    P.ac_unit(col, 'b_roof_ac', (7.5, 15.6, zl + 0.08), '+y', M=PM)
    C.cylinder('b_roof_drain', (12.4, 17.9, zl), (12.4, 17.9, zl + 0.05), 0.08, PM['dark'], col, seg=16)


VIEW = dict(pivot=(8.8, 15.25, 4.4), radius=17.5, height=6.0, lens=24,
            close=((2.6, 12.8, 1.6), (4.6, 15.6, 1.6), 28),            # the shop window, the entrance and the bicycle
            back=((21.0, 8.5, 5.5), (13.0, 15.25, 4.8), 26))            # the back, its balconies

if __name__ == '__main__':
    C.main(build, 'building_b', VIEW, crop=(925, 60, 1075, 700), lamp=True)
