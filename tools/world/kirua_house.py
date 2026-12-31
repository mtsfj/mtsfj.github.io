"""Kirua's red wooden house, on the left of the street: the whole building in 3D (its four walls, its rooms, its roof,
its shop on the ground floor), the side the street sees matching the painting from the painting's camera.

    blender -b --factory-startup -P tools/world/kirua_house.py -- [--render DIR] [--views DIR] [--no-orbit] [--orbit-only] [--fast]

builds it in a scene with the painting's camera and the evening, exports assets/world_parts/kirua_house.glb; --render
writes DIR/front.png, compare.png (the render's crop beside the painting's, x2), close.png, back.png and orbit.mp4;
--views DIR writes quick previews (the painting's view and four around). Another script can call build(collection).

Measured on the painting (camera B, tools/zombie_sol.py; wlib.wall_point: the point of a vertical plane at a pixel):
- the street wall is the plane x = -5.40 m (the dagashi-ya's front under it has its feet at x -5.43..-5.30, columns
  140-225); its far end column 330 (y 14.0 m); its foot over the shop row 545 there (z 2.42); under the eaves z 6.40;
- the eave runs to the vanishing point (row 262 at column 372): horizontal, z 6.61 at x -4.85, its tip at y 14.2;
- the nearer, taller part (its gutter on row 45 at column 185, its downpipe at column 137) ends at y 8.9, eave z 6.78;
- the big window: columns 216-310 (y 10.7-13.3), its head z 6.24 (row 182 at column 216), its sill z 4.55; the room
  behind: the far wall at y 13.25 with the framed picture (columns 242-290, rows 270-315), the monitor (columns
  232-270, rows 320-345: z 5.10-5.44) on the desk, so the floor at z 4.25;
- the giant screen: columns 235-325, rows 415-542 (y 11.05-13.75, z 2.50-3.80), its display a separate object
  (kirua_house_screen_display: the face the clips go on);
- the street side's downpipe at column 329 (y 13.75).
What the painting cannot show (the back, the far end, the rooms, the shop's inside) is built as such a house has it: the
back with its windows, a laundry balcony, the outdoor unit of the air conditioner, the meters, a back door under a small
canopy; the rooms furnished; the shop (shelves of sweets and toys, a counter, its lights). Colours: each surface's mean
in assets/poster_settled.webp (wlib.sample) where the painting shows it; procedural grain, wear and grime everywhere.
"""
import os
import sys
import math
import random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import wlib as L
from wlib import sample

PART = 'kirua_house'
XW, XB = -5.40, -10.90     # the street wall's face, the back wall's face
Y0, Y1 = 8.90, 14.00       # the main part's ends
GF, ZF, Z2, ZT = 0.15, 2.42, 4.25, 6.40   # the ground floor, the first floor, the second floor, the walls' top
XE, ZE = -4.85, 6.61       # the street eave's edge
YE1 = 14.20                # the eave's far tip
PITCH = math.radians(28)
NX, NY0, NZT, NXE, NZE = -5.25, 3.60, 6.55, -4.72, 6.78   # the nearer part: street face, near end, top, eave
WIN = (10.70, 13.30, 4.55, 6.24)
SCREEN = (11.05, 13.75, 2.50, 3.80)
TH = 0.14                  # wall thickness


def mats():
    clap = sample(250, 380, 300, 410)
    m = dict(
        clap=L.material('kirua_clapboard', clap, 'paint', rough=0.7, gain=1.15, grime=0.3),
        trim=L.material('kirua_trim', sample(310, 272, 316, 360), 'paint', rough=0.55, gain=1.2),
        corner=L.material('kirua_corner_boards', tuple(v * 0.7 for v in clap), 'paint', rough=0.7, gain=1.25),
        tile=L.material('kirua_roof_tiles', sample(296, 175, 304, 192), 'tile', rough=0.35, metal=0.15, gain=1.3, scale=30),
        fascia=L.material('kirua_fascia', sample(296, 190, 304, 200), 'paint', rough=0.6, gain=1.3),
        gutter=L.material('kirua_gutter', sample(352, 252, 372, 262), 'metal', rough=0.35, metal=0.6, gain=1.6),
        pipe=L.material('kirua_downpipe', sample(326, 300, 332, 500), 'metal', rough=0.4, metal=0.6, gain=1.3),
        glass=L.material('kirua_glass', (220, 228, 238), 'glass'),
        plaster=L.material('kirua_plaster', sample(292, 282, 306, 326), 'plaster', rough=0.9, gain=1.0, grime=0.15),
        plaster_cool=L.material('kirua_plaster_cool', (196, 186, 170), 'plaster', rough=0.9),
        floorwood=L.material('kirua_floor_wood', (132, 92, 62), 'wood', rough=0.5, scale=4),
        wood=L.material('kirua_furniture_wood', (90, 60, 45), 'wood', rough=0.5, scale=3),
        dark=L.material('kirua_dark_wood', (48, 34, 32), 'wood', rough=0.5, scale=3),
        picture=L.material('kirua_picture', sample(262, 290, 274, 300), 'plain', rough=0.8),
        black=L.material('kirua_black', (22, 20, 26), 'plain', rough=0.35),
        monitor=L.material('kirua_monitor_glow', sample(236, 323, 266, 338), 'emit', emit=sample(236, 323, 266, 338), emit_strength=3.0),
        lamp=L.material('kirua_lamp', (255, 225, 180), 'emit', emit=(255, 210, 150), emit_strength=12.0),
        screen_frame=L.material('kirua_screen_frame', (34, 34, 42), 'metal', rough=0.4, metal=0.5),
        screen=L.material('kirua_screen_display', sample(245, 425, 320, 530), 'emit', emit=sample(245, 425, 320, 530), emit_strength=1.0),
        beam=L.material('kirua_floor_beam', tuple(v * 0.6 for v in clap), 'wood', rough=0.7, gain=1.2),
        soffit=L.material('kirua_soffit', (60, 46, 54), 'wood', rough=0.8),
        concrete=L.material('kirua_foundation', (92, 86, 92), 'concrete', rough=0.85, grime=0.35),
        metal=L.material('kirua_metal', (150, 150, 158), 'metal', rough=0.4, metal=0.8),
        unit=L.material('kirua_ac_unit', (205, 204, 196), 'plain', rough=0.5, grime=0.3),
        curtain=L.material('kirua_curtain', (215, 170, 120), 'fabric', rough=0.9, sheen=0.4),
        curtain2=L.material('kirua_curtain_blue', (90, 110, 150), 'fabric', rough=0.9, sheen=0.4),
        bed=L.material('kirua_bedding', (110, 125, 160), 'fabric', rough=0.9, sheen=0.3),
        rug=L.material('kirua_rug', (150, 70, 60), 'fabric', rough=0.95),
        plant=L.material('kirua_leaves', (52, 92, 48), 'fabric', rough=0.7),
        pot=L.material('kirua_pot', (150, 80, 55), 'concrete', rough=0.7),
        shopfloor=L.material('kirua_shop_floor', (110, 100, 95), 'concrete', rough=0.6, grime=0.3),
        tube=L.material('kirua_shop_tube', (255, 240, 215), 'emit', emit=(255, 235, 200), emit_strength=10.0),
        doorpaint=L.material('kirua_back_door', (80, 70, 78), 'paint', rough=0.5),
    )
    # the shop's goods: colours picked from the painted dagashi-ya's shelves
    goods = []
    for k, (x, y) in enumerate([(152, 560), (170, 575), (190, 600), (205, 620), (160, 640), (185, 655), (200, 580), (175, 690)]):
        goods.append(L.material(f'kirua_goods_{k}', sample(x, y, x + 4, y + 4), 'plain', rough=0.5, gain=1.3, grime=0.1))
    m['goods'] = goods
    return m


def wmats(M):
    return dict(frame=M['trim'], sill=M['trim'], glass=M['glass'])


# ------------------------------------------------------------------------------------------------ the shell
def shell(coll, M):
    walls = L.Batch(f'{PART}_walls', coll)
    boards = L.Batch(f'{PART}_clapboard', coll, bev=0.0)
    trims = L.Batch(f'{PART}_trims', coll)
    wm = wmats(M)
    # openings, per wall: (u0, u1, z0, z1)
    street_main = [(WIN[0], WIN[1], WIN[2], WIN[3]), (9.35, 10.25, 3.05, 3.95)]
    back_main = [(9.4, 10.6, 3.0, 3.95), (12.2, 13.4, 3.0, 3.95), (9.5, 11.1, Z2, 6.05), (12.3, 13.4, 4.75, 5.95),
                 (11.6, 12.5, GF, 2.15)]
    far_end = [(-7.2, -6.2, 3.05, 3.85), (-9.6, -8.7, 4.85, 5.85)]
    near_street = [(5.0, 6.1, 3.05, 3.95), (5.0, 6.1, 4.75, 5.85), (7.0, 8.1, 4.75, 5.85)]
    near_back = [(4.6, 5.8, 3.0, 3.95), (6.8, 8.0, 4.75, 5.85), (4.2, 5.2, 0.9, 1.9)]
    near_end = [(-7.0, -6.0, 3.1, 3.9), (-9.6, -8.4, 4.8, 5.8), (-9.4, -8.6, GF, 2.1)]
    # the main part: the street wall (its ground floor is the shop front, open between posts), the back, the far end
    L.wall(walls, 'x', XW, +1, Y0, Y1, ZF, ZT, street_main, M['plaster'], TH)
    L.clapboard(boards, 'x', XW, +1, Y0, Y1, ZF + 0.02, ZT, street_main, M['clap'])
    L.wall(walls, 'x', XB, -1, Y0, Y1, GF, ZT, back_main, M['plaster'], TH)
    L.clapboard(boards, 'x', XB, -1, Y0, Y1, 0.45, ZT, back_main, M['clap'])
    L.wall(walls, 'y', Y1, +1, XB, XW, GF, ZT, far_end, M['plaster'], TH)
    L.clapboard(boards, 'y', Y1, +1, XB, XW, 0.45, ZT, far_end, M['clap'])
    # the nearer part: its street wall (0.15 further out), back, near end
    L.wall(walls, 'x', NX, +1, NY0, Y0, ZF, NZT, near_street, M['plaster'], TH)
    L.clapboard(boards, 'x', NX, +1, NY0, Y0, ZF + 0.02, NZT, near_street, M['clap'])
    L.wall(walls, 'x', XB, -1, NY0, Y0, GF, NZT, near_back, M['plaster'], TH)
    L.clapboard(boards, 'x', XB, -1, NY0, Y0, 0.45, NZT, near_back, M['clap'])
    L.wall(walls, 'y', NY0, -1, XB, NX, GF, NZT, near_end, M['plaster'], TH)
    L.clapboard(boards, 'y', NY0, -1, XB, NX, 0.45, NZT, near_end, M['clap'])
    walls.box((NX, Y0 - TH, ZF), (XW, Y0, NZT), M['plaster'])                     # the step between the two street faces
    # the gables: the far end's and the near end's triangles, the near part's over the main roof; boarded
    for (yy, out, x0, x1, xe, ze, zt) in ((Y1, +1, XB, XW, XE, ZE, ZT), (NY0, -1, XB, NX, NXE, NZE, NZT), (Y0, +1, XB, NX, NXE, NZE, NZT)):
        xb = XB - 0.45; xr = (xe + xb) / 2; zr = ze + (xe - xr) * math.tan(PITCH)
        zx = lambda x: ze + (min(xe - x, x - xb)) * math.tan(PITCH) - 0.06
        poly = [(x1, yy, zt), (x0, yy, zt), (x0, yy, zx(x0)), (xr, yy, zr - 0.06), (x1, yy, zx(x1))]
        walls.poly(poly + [(p[0], yy - out * TH, p[2]) for p in poly],
                   [(4, 3, 2, 1, 0), (5, 6, 7, 8, 9), (0, 1, 6, 5), (1, 2, 7, 6), (2, 3, 8, 7), (3, 4, 9, 8), (4, 0, 5, 9)], M['plaster'])
        z = zt
        while z < zr - 0.1:
            zt2 = z + 0.19
            xa = xr - (zr - 0.06 - zt2) / math.tan(PITCH); xbb = xr + (zr - 0.06 - zt2) / math.tan(PITCH)
            xa, xbb = max(xa, x0), min(xbb, x1)
            if xbb - xa > 0.05:
                boards.box((xa, yy, z), (xbb, yy + out * 0.022, zt2 - 0.004), M['clap'])
            z = zt2
    # corner boards, the floor beam over the shop, the foundation, the shop front's posts
    for (x, y) in ((XW, Y1), (XB, Y1), (XB, NY0), (NX, NY0), (XB, Y0), (NX, Y0)):
        sx = 1 if x > -8 else -1; sy = 1 if y > 9 else -1
        trims.box((x - sx * 0.04, y - sy * 0.04, GF if (x == XB or y == NY0) else ZF), (x + sx * 0.05, y + sy * 0.05, ZT if y > 9 else NZT), M['corner'])
    trims.box((XW, Y0, ZF - 0.2), (XW + 0.07, Y1 + 0.05, ZF + 0.02), M['beam'])
    trims.box((NX, NY0, ZF - 0.2), (NX + 0.07, Y0, ZF + 0.02), M['beam'])
    trims.box((XB - 0.06, NY0 - 0.06, 0.0), (XB + 0.1, Y1 + 0.06, 0.45), M['concrete'])
    trims.box((XB, Y1 - 0.1, 0.0), (XW, Y1 + 0.06, 0.45), M['concrete'])
    trims.box((XB, NY0 - 0.06, 0.0), (NX, NY0 + 0.1, 0.45), M['concrete'])
    for y in (Y0 + 0.05, 10.75, 12.4, Y1 - 0.1):
        trims.box((XW - 0.02, y - 0.06, GF), (XW + 0.1, y + 0.06, ZF - 0.2), M['beam'])
    for y in (NY0 + 0.1, 6.3, Y0 - 0.1):
        trims.box((NX - 0.02, y - 0.06, GF), (NX + 0.1, y + 0.06, ZF - 0.2), M['beam'])
    # windows
    L.window(trims, 'x', XW, +1, *street_main[1], wm, mullions=1)
    L.window(trims, 'x', XW, +1, *WIN, wm, mullions=0, depth=0.16, t=0.07)               # Kirua's (its frame as painted)
    for o in back_main[:4]:
        L.window(trims, 'x', XB, -1, *o, wm, mullions=1)
    for o in far_end:
        L.window(trims, 'y', Y1, +1, *o, wm, mullions=1)
    for o in near_street:
        L.window(trims, 'x', NX, +1, *o, wm, mullions=1)
    for o in near_back[:2]:
        L.window(trims, 'x', XB, -1, *o, wm, mullions=1)
    L.window(trims, 'x', XB, -1, *near_back[2], wm, mullions=0, transoms=1)
    for o in near_end[:2]:
        L.window(trims, 'y', NY0, -1, *o, wm, mullions=1)
    # the nearer part's ground floor: a closed shop, its roll shutter (corrugated slats) in its box under the beam
    sh = L.Batch(f'{PART}_shutter', coll, bev=0.0)
    z = GF
    while z < ZF - 0.45:
        sh.box((NX + 0.02, NY0 + 0.15, z), (NX + 0.05, Y0 - 0.15, z + 0.07), M['metal'])
        sh.box((NX + 0.05, NY0 + 0.15, z + 0.02), (NX + 0.065, Y0 - 0.15, z + 0.05), M['metal'])
        z += 0.075
    sh.box((NX, NY0 + 0.1, ZF - 0.5), (NX + 0.22, Y0 - 0.1, ZF - 0.2), M['screen_frame'])
    for y in (NY0 + 0.15, Y0 - 0.15):
        sh.box((NX, y - 0.04, GF), (NX + 0.08, y + 0.04, ZF - 0.5), M['screen_frame'])
    sh.box((NX + 0.06, (NY0 + Y0) / 2 - 0.1, GF + 0.04), (NX + 0.08, (NY0 + Y0) / 2 + 0.1, GF + 0.08), M['black'])
    sh.done()
    # the near end's side door: frame, door, handle
    x0d, x1d = -9.4, -8.6
    trims.box((x0d - 0.07, NY0 - 0.06, GF), (x0d, NY0 + 0.02, 2.17), M['trim']); trims.box((x1d, NY0 - 0.06, GF), (x1d + 0.07, NY0 + 0.02, 2.17), M['trim'])
    trims.box((x0d - 0.07, NY0 - 0.06, 2.1), (x1d + 0.07, NY0 + 0.02, 2.17), M['trim'])
    trims.box((x0d, NY0 - 0.05, GF), (x1d, NY0 - 0.01, 2.1), M['doorpaint'])
    trims.box((x1d - 0.12, NY0 - 0.1, 1.0), (x1d - 0.08, NY0 - 0.05, 1.1), M['metal'])
    # louvred vents high in the gables
    for (yy, out, xe) in ((Y1, +1, XE), (NY0, -1, NXE)):
        xr = (xe + XB - 0.45) / 2; z0 = (ZT if yy == Y1 else NZT) + 0.55
        trims.box((xr - 0.32, yy, z0), (xr + 0.32, yy + out * 0.06, z0 + 0.5), M['trim'])
        for k in range(6):
            trims.box((xr - 0.27, yy + out * 0.02, z0 + 0.05 + k * 0.07), (xr + 0.27, yy + out * 0.08, z0 + 0.09 + k * 0.07), M['corner'])
    walls.done(); boards.done(); trims.done()
    return dict(back_main=back_main, near_back=near_back, near_end=near_end)


# ------------------------------------------------------------------------------------------------ the roof
def roof(coll, M, name, xe, ze, y0, y1):
    """a gable roof over xe..XB-0.45 (its ridge along y), from y0 to y1: sheathing, kawara courses and ribs, the round
    tile ends on both eaves, the ridge and its end tiles, the verge boards on the gables, fascias, gutters, soffits"""
    xb = XB - 0.45; xr = (xe + xb) / 2; half = (xe - xb) / 2; zr = ze + half * math.tan(PITCH); th = 0.08
    b = L.Batch(f'{PART}_{name}', coll, bev=0.0)
    c = math.cos(PITCH); s = math.sin(PITCH)
    for side in (+1, -1):
        e = xe if side > 0 else xb
        V = [(e, y0, ze), (xr, y0, zr), (xr, y1, zr), (e, y1, ze)]
        V += [(p[0], p[1], p[2] + th) for p in V]
        b.poly(V, [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)], M['tile'])
        n = int(half / c / 0.28)
        for k in range(n):                       # the courses: a step every 0.28 m up the slope
            d = 0.06 + k * 0.28
            x = e - side * d * c; z = ze + th + d * s
            b.box((x, y0, z), (x - side * 0.05 * c, y1, z + 0.035), M['tile'])
        yy = y0 + 0.12
        while yy < y1 - 0.08:                    # the round tiles down the slope, their ends along the eave
            b.cyl((e + side * 0.02, yy, ze + th + 0.02), (xr, yy, zr + th + 0.02), 0.045, M['tile'], n=8)
            b.cyl((e, yy, ze + th + 0.02), (e + side * 0.05, yy, ze + th + 0.02), 0.07, M['tile'], n=10)
            yy += 0.27
        b.box((e, y0, ze - 0.16), (e + side * 0.035, y1, ze + th), M['fascia'])
        b.cyl((e + side * 0.11, y0 - 0.02, ze - 0.08), (e + side * 0.11, y1 + 0.02, ze - 0.08), 0.065, M['gutter'], n=12)
        for k in range(int((y1 - y0) / 0.9)):
            yy = y0 + 0.3 + k * 0.9
            b.box((e, yy - 0.012, ze - 0.03), (e + side * 0.17, yy + 0.012, ze - 0.015), M['gutter'])
        w = XW if side > 0 else XB
        b.box((w, y0, ze - 0.03), (e, y1, ze), M['soffit'])
    b.box((xr - 0.14, y0 - 0.02, zr + th - 0.02), (xr + 0.14, y1 + 0.02, zr + th + 0.14), M['tile'])
    b.cyl((xr, y0 - 0.02, zr + th + 0.17), (xr, y1 + 0.02, zr + th + 0.17), 0.08, M['tile'], n=12)
    for yy in (y0, y1):
        b.box((xr - 0.22, yy - 0.08, zr + th - 0.05), (xr + 0.22, yy + 0.08, zr + th + 0.36), M['tile'])
        for side in (+1, -1):                    # the verge boards (破風)
            e = xe if side > 0 else xb
            V = [(e, yy - 0.03, ze - 0.17), (xr, yy - 0.03, zr - 0.17), (xr, yy - 0.03, zr + th + 0.06), (e, yy - 0.03, ze + th + 0.06)]
            V += [(p[0], yy + 0.03, p[2]) for p in V]
            b.poly(V, [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)], M['fascia'])
    b.done()
    return xr, zr + th


def roofs(coll, M):
    roof(coll, M, 'roof', XE, ZE, Y0 - 0.05, YE1)
    xr, zr = roof(coll, M, 'near_roof', NXE, NZE, NY0 - 0.35, Y0 + 0.3)
    b = L.Batch(f'{PART}_antenna', coll, bev=0.0)          # a TV antenna on the near ridge
    b.cyl((xr, 6.0, zr + 0.2), (xr, 6.0, zr + 1.9), 0.02, M['metal'], n=8)
    for k, z in enumerate((zr + 1.3, zr + 1.55, zr + 1.8)):
        b.cyl((xr - 0.5 + k * 0.08, 6.0, z), (xr + 0.6 - k * 0.08, 6.0, z), 0.008, M['metal'], n=6)
        for j in range(6):
            b.cyl((xr - 0.4 + j * 0.18, 5.88, z), (xr - 0.4 + j * 0.18, 6.12, z), 0.005, M['metal'], n=5)
    b.done()


# ------------------------------------------------------------------------------------------------ outside details
def outside(coll, M):
    b = L.Batch(f'{PART}_outside', coll)
    L.pipe(f'{PART}_downpipe_street', [(XE + 0.11, 13.75, ZE - 0.1), (XW + 0.08, 13.75, ZE - 0.45), (XW + 0.08, 13.75, 0.2), (XW + 0.25, 13.75, 0.17)], 0.04, M['pipe'], coll)
    L.pipe(f'{PART}_downpipe_near', [(NXE + 0.11, Y0 + 0.15, NZE - 0.1), (NX + 0.08, Y0 + 0.15, NZE - 0.45), (NX + 0.08, Y0 + 0.15, ZF - 0.2)], 0.04, M['pipe'], coll)
    for y in (9.1, 13.8, 4.0):
        ze = ZE if y > 8 else NZE
        L.pipe(f'{PART}_downpipe_back_{y}', [(XB - 0.56, y, ze - 0.1), (XB - 0.08, y, ze - 0.45), (XB - 0.08, y, 0.2), (XB - 0.25, y, 0.17)], 0.04, M['pipe'], coll)
    for (side, y) in ((+1, 13.75), (-1, 9.1), (-1, 13.8)):
        w = XW if side > 0 else XB
        for z in (5.6, 4.0, 2.8, 1.4):
            b.box((w, y - 0.05, z - 0.02), (w + side * 0.13, y + 0.05, z + 0.02), M['pipe'])
    # the giant screen: its frame out from the wall, its bezel, its brackets; its display apart (the clips' face)
    y0, y1, z0, z1 = SCREEN
    b.box((XW, y0, z0), (XW + 0.16, y1, z1), M['screen_frame'])
    for lo, hi in (((XW + 0.16, y0, z0), (XW + 0.19, y0 + 0.06, z1)), ((XW + 0.16, y1 - 0.06, z0), (XW + 0.19, y1, z1)),
                   ((XW + 0.16, y0, z0), (XW + 0.19, y1, z0 + 0.06)), ((XW + 0.16, y0, z1 - 0.06), (XW + 0.19, y1, z1))):
        b.box(lo, hi, M['screen_frame'])
    for yy in (y0 + 0.4, y1 - 0.4):
        b.box((XW, yy - 0.04, z0 - 0.15), (XW + 0.14, yy + 0.04, z0), M['metal'])
    L.box(f'{PART}_screen_display', (XW + 0.16, y0 + 0.06, z0 + 0.06), (XW + 0.17, y1 - 0.06, z1 - 0.06), M['screen'], coll, kind='card', bev=0)
    L.cylinder(f'{PART}_screen_cable', (XW + 0.05, y1 - 0.2, z0), (XW + 0.05, y1 - 0.2, ZF - 0.15), 0.012, M['black'], coll, n=6)
    # the back: the air conditioner's outdoor unit on its bracket, its fan grille, its fins, its pipe into the wall
    ux, uy, uz = XB - 0.32, 11.0, 3.15
    b.box((ux - 0.15, uy - 0.42, uz), (ux + 0.15, uy + 0.42, uz + 0.6), M['unit'])
    for k in range(9):
        r = 0.04 + k * 0.023
        for j in range(16):
            a0 = 2 * math.pi * j / 16
            b.box((ux - 0.16, uy - 0.12 + r * math.cos(a0) - 0.004, uz + 0.3 + r * math.sin(a0) - 0.004),
                  (ux - 0.15, uy - 0.12 + r * math.cos(a0) + 0.004, uz + 0.3 + r * math.sin(a0) + 0.004), M['black'])
    b.box((ux - 0.152, uy - 0.34, uz + 0.08), (ux - 0.151, uy + 0.1, uz + 0.52), M['black'])
    for j in range(14):
        b.box((ux - 0.16, uy + 0.18, uz + 0.06 + j * 0.035), (ux - 0.15, uy + 0.38, uz + 0.075 + j * 0.035), M['metal'])
    for yy in (uy - 0.3, uy + 0.3):
        b.box((ux - 0.2, yy - 0.02, uz - 0.05), (XB, yy + 0.02, uz), M['metal'])
        b.box((XB - 0.04, yy - 0.02, uz - 0.4), (XB, yy + 0.02, uz), M['metal'])
    L.pipe(f'{PART}_ac_pipe', [(ux + 0.15, uy + 0.35, uz + 0.2), (XB - 0.05, uy + 0.55, uz + 0.2), (XB - 0.05, uy + 0.55, uz + 0.75), (XB + 0.1, uy + 0.55, uz + 0.75)], 0.035, M['unit'], coll)
    # the meters: electricity (a box with a window), gas (with its pipe)
    b.box((XB - 0.12, 10.9, 1.5), (XB, 11.2, 1.85), M['unit']); b.box((XB - 0.125, 10.95, 1.62), (XB - 0.12, 11.15, 1.78), M['glass'])
    b.box((XB - 0.16, 12.95, 0.6), (XB, 13.25, 0.95), M['metal'])
    L.pipe(f'{PART}_gas_pipe', [(XB - 0.08, 13.1, 0.6), (XB - 0.08, 13.1, 0.3), (XB - 0.08, 13.6, 0.3), (XB - 0.08, 13.6, 0.0)], 0.02, M['metal'], coll)
    # the back door: frame, door, handle, kick plate; its canopy on brackets; the lamp over it; the step
    y0d, y1d = 11.6, 12.5
    b.box((XB - 0.06, y0d - 0.07, GF), (XB + 0.02, y0d, 2.22), M['trim']); b.box((XB - 0.06, y1d, GF), (XB + 0.02, y1d + 0.07, 2.22), M['trim'])
    b.box((XB - 0.06, y0d - 0.07, 2.15), (XB + 0.02, y1d + 0.07, 2.22), M['trim'])
    b.box((XB - 0.05, y0d, GF), (XB - 0.01, y1d, 2.15), M['doorpaint'])
    b.box((XB - 0.06, y0d + 0.05, GF + 0.02), (XB - 0.05, y1d - 0.05, GF + 0.25), M['metal'])
    b.cyl((XB - 0.06, y1d - 0.1, 1.0), (XB - 0.12, y1d - 0.1, 1.0), 0.018, M['metal'], n=8)
    b.box((XB - 0.75, y0d - 0.25, 2.42), (XB, y1d + 0.25, 2.47), M['tile'])
    for yy in (y0d - 0.2, y1d + 0.2):
        b.box((XB - 0.7, yy - 0.02, 2.36), (XB, yy + 0.02, 2.42), M['metal'])
        b.box((XB - 0.04, yy - 0.02, 2.05), (XB, yy + 0.02, 2.42), M['metal'])
    b.box((XB - 0.5, y0d - 0.1, 0.0), (XB, y1d + 0.1, GF + 0.02), M['concrete'])
    L.cylinder(f'{PART}_back_lamp', (XB - 0.1, y1d + 0.35, 2.15), (XB - 0.1, y1d + 0.35, 2.3), 0.06, M['lamp'], coll, n=10)
    L.point_light(f'{PART}_back_lamp_light', (XB - 0.25, y1d + 0.35, 2.1), 25.0, (255, 200, 140), coll, radius=0.05)
    # the laundry balcony at the back of the second floor: slab, posts, rails, bars, the pole and a few things drying
    by0, by1, bd = 9.3, 11.3, 0.85
    b.box((XB - bd, by0, Z2 - 0.12), (XB, by1, Z2), M['concrete'])
    for yy in (by0 + 0.03, by1 - 0.03):
        b.box((XB - bd, yy - 0.025, Z2), (XB - bd + 0.05, yy + 0.025, Z2 + 1.0), M['metal'])
        b.box((XB - bd, yy - 0.025, Z2 + 0.97), (XB, yy + 0.025, Z2 + 1.02), M['metal'])
    b.box((XB - bd, by0, Z2 + 0.97), (XB - bd + 0.05, by1, Z2 + 1.02), M['metal'])
    b.box((XB - bd, by0, Z2 + 0.08), (XB - bd + 0.04, by1, Z2 + 0.11), M['metal'])
    yy = by0 + 0.12
    while yy < by1 - 0.06:
        b.box((XB - bd + 0.01, yy - 0.008, Z2 + 0.11), (XB - bd + 0.03, yy + 0.008, Z2 + 0.97), M['metal'])
        yy += 0.11
    b.cyl((XB - 0.5, by0, Z2 + 1.55), (XB - 0.5, by1, Z2 + 1.55), 0.015, M['metal'], n=8)
    for k, yy in enumerate((9.6, 9.95, 10.4)):
        b.box((XB - 0.51, yy - 0.15, Z2 + 1.0), (XB - 0.49, yy + 0.15, Z2 + 1.55), [M['curtain'], M['curtain2'], M['bed']][k])
    for (yy, h) in ((y1d + 0.7, 0.55), (y1d + 1.05, 0.4)):          # potted plants by the back door
        b.cyl((XB - 0.35, yy, 0.0), (XB - 0.35, yy, 0.3), 0.15, M['pot'], n=12)
        for j in range(7):
            a = j * 2.4
            b.box((XB - 0.35 + 0.08 * math.cos(a) - 0.05, yy + 0.08 * math.sin(a) - 0.05, 0.3),
                  (XB - 0.35 + 0.08 * math.cos(a) + 0.05, yy + 0.08 * math.sin(a) + 0.05, 0.3 + h * (0.6 + 0.2 * (j % 3))), M['plant'])
    b.done()


# ------------------------------------------------------------------------------------------------ inside
def floors(coll, M):
    b = L.Batch(f'{PART}_floors', coll, bev=0.0)
    for z in (ZF, Z2):
        b.box((XB + TH, NY0 + TH, z - 0.16), (XW - TH, Y1 - TH, z), M['beam'])
        b.box((XB + TH, NY0 + TH, z), (XW - TH, Y1 - TH, z + 0.02), M['floorwood'])
        b.box((XB + TH, NY0 + TH, z - 0.18), (XW - TH, Y1 - TH, z - 0.16), M['plaster_cool'])
    b.box((XB + TH, NY0 + TH, ZT - 0.02), (XW - TH, Y1 - TH, ZT), M['plaster_cool'])
    b.box((XB, NY0, 0.0), (XW, Y1, GF), M['shopfloor'])
    b.box((XB + TH, 10.52, ZF), (XW - TH, 10.62, Z2 - 0.18), M['plaster'])        # partitions across the house
    b.box((XB + TH, 10.52, Z2), (XW - TH, 10.62, ZT), M['plaster'])
    b.box((-8.45, Y0, GF), (-8.35, Y1 - TH, ZF - 0.18), M['plaster'])               # the shop's back room
    b.box((XB + TH, Y0 - 0.05, GF), (XW - TH, Y0 + 0.05, ZT), M['plaster'])
    for z in (ZF + 0.02, Z2 + 0.02):                                                 # skirting
        b.box((XB + TH, Y1 - TH - 0.02, z), (XW - TH, Y1 - TH, z + 0.08), M['wood'])
        b.box((XB + TH, 10.62, z), (XB + TH + 0.02, Y1 - TH, z + 0.08), M['wood'])
    b.done()


def kirua_room(coll, M):
    """the second floor's street room (the lit window): the picture on its far wall and the monitor on the desk where the
    painting has them, a chair, a bookcase, a bed, a rug, curtains drawn to the window's sides, the ceiling lamp"""
    b = L.Batch(f'{PART}_kirua_room', coll, bev=0.0)
    yf = Y1 - TH
    p0 = L.depth_point(242, 315, yf - 0.02); p1 = L.depth_point(290, 270, yf - 0.02)
    b.box((p0[0], yf - 0.04, p0[2]), (p1[0], yf, p1[2]), M['dark'])
    b.box((p0[0] + 0.05, yf - 0.045, p0[2] + 0.05), (p1[0] - 0.05, yf - 0.04, p1[2] - 0.05), M['picture'])
    m0 = L.depth_point(232, 345, yf - 0.35); m1 = L.depth_point(270, 320, yf - 0.35)
    dz = m0[2] - 0.06
    b.box((m0[0] - 0.5, yf - 0.7, dz - 0.04), (XW - TH - 0.05, yf, dz), M['wood'])
    for xx in (m0[0] - 0.45, XW - TH - 0.12):
        b.box((xx - 0.03, yf - 0.66, Z2 + 0.02), (xx + 0.03, yf - 0.04, dz - 0.04), M['wood'])
    b.box((m0[0], yf - 0.4, m0[2]), (m1[0], yf - 0.34, m1[2]), M['black'])
    b.box((m0[0] + 0.02, yf - 0.405, m0[2] + 0.02), (m1[0] - 0.02, yf - 0.4, m1[2] - 0.02), M['monitor'])
    b.box(((m0[0] + m1[0]) / 2 - 0.03, yf - 0.36, dz), ((m0[0] + m1[0]) / 2 + 0.03, yf - 0.3, m0[2]), M['black'])
    b.box((m0[0] + 0.05, yf - 0.62, dz), (m1[0] - 0.05, yf - 0.5, dz + 0.02), M['black'])
    b.box((XW - TH - 0.3, yf - 0.3, dz), (XW - TH - 0.18, yf - 0.18, dz + 0.22), M['black'])
    cx, cy = (m0[0] + m1[0]) / 2, yf - 1.05
    b.box((cx - 0.24, cy - 0.24, Z2 + 0.45), (cx + 0.24, cy + 0.24, Z2 + 0.52), M['black'])
    b.box((cx - 0.24, cy - 0.3, Z2 + 0.52), (cx + 0.24, cy - 0.24, Z2 + 1.05), M['black'])
    b.cyl((cx, cy, Z2 + 0.08), (cx, cy, Z2 + 0.45), 0.03, M['metal'], n=8)
    for k in range(5):
        a = 2 * math.pi * k / 5
        b.box((cx + 0.25 * math.cos(a) - 0.02, cy + 0.25 * math.sin(a) - 0.02, Z2 + 0.02), (cx + 0.25 * math.cos(a) + 0.02, cy + 0.25 * math.sin(a) + 0.02, Z2 + 0.08), M['black'])
    bx0, by0 = XB + TH, 11.0
    b.box((bx0, by0, Z2 + 0.02), (bx0 + 0.32, by0 + 0.9, Z2 + 1.8), M['wood'])
    rnd = random.Random(7)
    for sh in range(5):
        z = Z2 + 0.08 + sh * 0.35
        b.box((bx0 + 0.02, by0 + 0.02, z), (bx0 + 0.34, by0 + 0.88, z + 0.02), M['dark'])
        y = by0 + 0.04
        while y < by0 + 0.84:
            w = rnd.uniform(0.025, 0.05); hgt = rnd.uniform(0.2, 0.3)
            b.box((bx0 + 0.06, y, z + 0.02), (bx0 + 0.3, y + w, z + 0.02 + hgt), M['goods'][rnd.randrange(len(M['goods']))])
            y += w + 0.004
    b.box((XB + TH + 0.6, 10.65, Z2 + 0.02), (XB + TH + 2.6, 11.65, Z2 + 0.35), M['wood'])
    b.box((XB + TH + 0.62, 10.67, Z2 + 0.35), (XB + TH + 2.58, 11.63, Z2 + 0.5), M['bed'])
    b.box((XB + TH + 2.15, 10.8, Z2 + 0.5), (XB + TH + 2.5, 11.5, Z2 + 0.6), M['plaster_cool'])
    b.box((-8.6, 11.6, Z2 + 0.02), (-6.6, 12.9, Z2 + 0.03), M['rug'])
    b.done()
    L.cylinder(f'{PART}_kirua_lamp', (-7.2, 12.0, ZT - 0.02), (-7.2, 12.0, ZT - 0.07), 0.16, M['lamp'], coll, n=20)   # flush, as painted
    L.area_light(f'{PART}_kirua_light', (-7.2, 12.0, ZT - 0.45), 1.6, 700.0, (255, 195, 130), coll, size_y=2.0)
    L.point_light(f'{PART}_kirua_fill', (-6.4, 12.9, Z2 + 1.6), 60.0, (255, 170, 110), coll, radius=0.08)
    for (u0, u1) in ((WIN[0] - 0.05, WIN[0] + 0.3),):
        L.curtain(f'{PART}_kirua_curtain_{u0:.1f}', 'x', XW - TH - 0.05, +1, u0, u1, WIN[2] - 0.1, WIN[3] + 0.05, M['curtain'], coll, folds=3, amp=0.04)


def other_rooms(coll, M, ops):
    """the rooms behind the other windows: curtains, warm lamps"""
    for k, (u0, u1, z0, z1) in enumerate(ops['back_main'][:4] + ops['near_back'][:2]):
        L.curtain(f'{PART}_curtain_back_{k}', 'x', XB + TH + 0.06, -1, u0 - 0.05, u1 + 0.05, z0 - 0.05, z1 + 0.05,
                  M['curtain'] if k % 2 == 0 else M['curtain2'], coll, folds=5)
    lights = [((-9.6, 10.0, 3.6), 60.0), ((-9.6, 12.8, 3.6), 40.0), ((-9.4, 10.2, 5.6), 70.0), ((-9.4, 6.0, 3.6), 50.0),
              ((-9.4, 6.5, 5.6), 45.0), ((-7.0, 13.2, 3.5), 40.0), ((-6.4, 5.5, 3.5), 40.0), ((-6.4, 6.5, 5.5), 40.0)]
    for k, (p, e) in enumerate(lights):
        L.point_light(f'{PART}_room_light_{k}', p, e, (255, 190, 130), coll, radius=0.2)
    for k, (u0, u1, z0, z1) in enumerate([(-7.2, -6.2, 3.05, 3.85), (-9.6, -8.7, 4.85, 5.85)]):
        L.curtain(f'{PART}_curtain_far_{k}', 'y', Y1 - TH - 0.06, +1, u0 - 0.05, u1 + 0.05, z0 - 0.05, z1 + 0.05, M['curtain2'], coll, folds=4)


def shop(coll, M):
    """the ground floor's shop (its street front open under the floor beam, between the posts): shelves of sweets and
    toys, jars on a table, the counter and its till, the ceiling's tubes, the back room behind its curtain"""
    b = L.Batch(f'{PART}_shop', coll, bev=0.0)
    rnd = random.Random(3)

    def shelf(x0, x1, y0, y1, z1, rows, axis):
        b.box((x0, y0, GF), (x1, y1, z1), M['wood'])
        for r in range(rows):
            z = GF + 0.3 + r * (z1 - GF - 0.35) / rows
            if axis == 'y':
                b.box((x0 + 0.02, y0, z), (x1 + 0.08, y1, z + 0.025), M['dark'])
                y = y0 + 0.03
                while y < y1 - 0.05:
                    w = rnd.uniform(0.06, 0.16); h = rnd.uniform(0.08, 0.22)
                    b.box((x1 - 0.02, y, z + 0.025), (x1 + 0.08 + rnd.uniform(0, 0.06), y + w, z + 0.025 + h), M['goods'][rnd.randrange(8)])
                    y += w + 0.01
            else:
                b.box((x0, y1 - 0.02, z), (x1, y1 + 0.08, z + 0.025), M['dark'])
                x = x0 + 0.03
                while x < x1 - 0.05:
                    w = rnd.uniform(0.06, 0.16); h = rnd.uniform(0.08, 0.22)
                    b.box((x, y1 - 0.02, z + 0.025), (x + w, y1 + 0.08 + rnd.uniform(0, 0.06), z + 0.025 + h), M['goods'][rnd.randrange(8)])
                    x += w + 0.01
    shelf(-8.35, -8.1, Y0 + 0.2, 12.2, 2.0, 5, 'y')
    shelf(-8.3, -5.7, Y0, Y0 + 0.3, 2.0, 5, 'x')
    b.box((-7.3, 10.0, GF), (-6.3, 11.0, GF + 0.7), M['wood'])
    for j in range(6):
        for i in range(3):
            x, y = -7.15 + j * 0.16, 10.2 + i * 0.3
            b.cyl((x, y, GF + 0.7), (x, y, GF + 0.92), 0.065, M['glass'], n=10)
            b.cyl((x, y, GF + 0.71), (x, y, GF + 0.82), 0.055, M['goods'][(i * 6 + j) % 8], n=10)
            b.cyl((x, y, GF + 0.92), (x, y, GF + 0.95), 0.068, M['goods'][(i + j) % 8], n=10)
    b.box((-8.1, 12.6, GF), (-6.0, 13.3, GF + 0.85), M['wood'])
    b.box((-8.12, 12.58, GF + 0.85), (-5.98, 13.32, GF + 0.9), M['dark'])
    b.box((-7.6, 12.8, GF + 0.9), (-7.25, 13.1, GF + 1.08), M['black'])
    b.done()
    L.curtain(f'{PART}_shop_noren', 'x', -8.42, +1, 12.25, Y1 - TH - 0.05, 1.2, ZF - 0.2, M['curtain2'], coll, folds=4, amp=0.02)
    t = L.Batch(f'{PART}_shop_lights', coll, bev=0.0)
    for y in (9.8, 11.6, 13.0):
        t.cyl((-7.6, y - 0.6, ZF - 0.24), (-7.6, y + 0.6, ZF - 0.24), 0.02, M['tube'], n=8)
        t.box((-7.65, y - 0.65, ZF - 0.22), (-7.55, y + 0.65, ZF - 0.19), M['metal'])
    t.done()
    for y in (9.8, 11.6, 13.0):
        L.area_light(f'{PART}_shop_light_{y}', (-7.0, y, ZF - 0.3), 1.0, 120.0, (255, 225, 180), coll, size_y=1.2)


def build(coll):
    M = mats()
    ops = shell(coll, M)
    roofs(coll, M)
    outside(coll, M)
    floors(coll, M)
    kirua_room(coll, M)
    other_rooms(coll, M, ops)
    shop(coll, M)


def main():
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    sc = L.reset()
    cam = L.painting_camera()
    L.evening(sc)
    coll = bpy.data.collections.new(PART); sc.collection.children.link(coll)
    build(coll)
    L.export(coll, os.path.join(L.ROOT, 'assets', 'world_parts', PART + '.glb'))
    L.stage(sc)
    fast = '--fast' in argv
    target = (-8.0, 8.8, 3.6)
    close = ((-2.6, 9.6, 5.6), (-5.6, 12.2, 4.6))
    back = ((-19.0, 15.5, 5.0), (-9.0, 9.5, 3.6))
    if '--views' in argv:
        out = argv[argv.index('--views') + 1]
        os.makedirs(out, exist_ok=True)
        L.render_view(sc, cam, os.path.join(out, 'front.png'), samples=24, w=728, h=408)
        for n, p in (('v1', (6.0, -6.0, 3.0)), ('v2', (-2.0, 22.0, 6.0)), ('v3', (-22.0, 14.0, 7.0)), ('v4', (-18.0, -4.0, 5.0))):
            L.render_view(sc, L.look_camera(sc, n, p, target, lens=26), os.path.join(out, n + '.png'), samples=24, w=640, h=360)
        L.render_view(sc, L.look_camera(sc, 'close', *close, lens=30), os.path.join(out, 'close.png'), samples=24, w=640, h=360)
    if '--render' in argv and '--orbit-only' not in argv:
        out = argv[argv.index('--render') + 1]
        L.render_front(sc, cam, out, (90, 0, 390, 600), samples=16 if fast else 128)
        L.render_view(sc, L.look_camera(sc, 'close', *close, lens=30), os.path.join(out, 'close.png'), samples=16 if fast else 256)
        L.render_view(sc, L.look_camera(sc, 'back', *back, lens=28), os.path.join(out, 'back.png'), samples=16 if fast else 256)
    if '--render' in argv and '--no-orbit' not in argv:
        out = argv[argv.index('--render') + 1]
        if True:
            L.render_orbit(sc, target, 13.5, out, height=4.5, start=-45.0, sweep=300.0, samples=6 if fast else 12)


if __name__ == '__main__':
    main()
