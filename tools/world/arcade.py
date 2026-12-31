"""The GAME arcade (ゲームセンター) at the right edge of the street: the whole building in 3D.

    blender -b --factory-startup -P tools/world/arcade.py -- [--render DIR [--quick | --stills | --orbit]]
        builds it in a scene with the painting's camera and the evening (Ichiraku beside it for the proofs), writes
        assets/world_parts/arcade.glb; with --render: front.png, compare.png, close.png, back.png, left.png, roof.png,
        inside.png, orbit.mp4

build(collection) makes a one-storey hall, L-shaped round Ichiraku (its front on the street from past the picture's
edge to Ichiraku, its back wing behind Ichiraku), with:
- its front as painted: painted steel panels over a dark plinth, the wide door (its steel frame, the dark band of its
  far jamb, the threshold, the shutter box), the downpipe, the small lamp under the awning, the tiled awning (round
  tile courses, joints, ridge, a round gutter with its caps and hangers, its end), the GAME sign (a box with a steel
  frame, mounting arms, bulbs round it, GAME and ゲームセンター modelled, the pink panel with its capsule and claw);
- its other sides: the end wall (an emergency door under a lamp and its exit sign, a meter box, a conduit), the back
  (a ribbed loading door, a barred window, two outdoor units and their pipes, a downpipe), the roof (membrane,
  parapet and coping, vents, the outdoor unit the painting shows over the awning, on its legs);
- its room: a glossy dark floor, purple walls, a ceiling with light panels, the pink neon tube, the claw machine
  (glass case, posts, prizes, cable and claw), a row of five cabinets on the oblique line the painting shows (each its
  marquee, screen in a bezel, control panel with stick and buttons, coin door and lights), the change machine, a
  bench, the posters and the fuse box.

Where (tools/world/right_common.py's camera; measured on the painting): its front on X = 4.62 from 4.4 m to 7.83 m
(column 1266, Ichiraku's end); the door's far jamb at column 1362 (6.70 m), its lintel 2.50 m, its sill 5 cm over the
walk; the awning on the lines its tiles run along, to the vanishing point (its gutter at X 4.32, 3.06 m up; its root
on the front at 3.34 m; its end at 7.70 m); the sign's face on its painted corners (1326, 398) (1448, 357) (1449, 403)
(1327, 443); the cabinets' feet on the floor line (1365, 733)..(1456, 727): the hall's back part turned 21 degrees.
"""
import math
import os
import sys

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import right_common as rc                                                             # noqa: E402
from right_common import XR, TR, EYE, F, CX, CY, on_x, d_of_col, sample, pbr, glass_mat, emit_mat  # noqa: E402
from mathutils import Vector                                                          # noqa: E402

PREFIX = 'arcade_'
D_END = 4.4                                         # its near end (past the picture's edge)
D_ICHI = d_of_col(1266)                             # 7.83: Ichiraku's side
X_ICHI = XR + 2.0                                   # Ichiraku's back (6.62)
ROOT_H = EYE + 0.4167 * XR                          # the awning's root on the front (3.34 m)
XG = 4.32
GUTTER_H = EYE + 0.3825 * XG                        # its gutter (3.06 m)
EAVE_END = d_of_col(1238.5, XG)                     # 7.70 m
JAMB = d_of_col(1362)                               # 6.70 m
LINTEL = 2.50
SILL = TR + 0.049
WALL = 0.06                                         # the front's steel skin round the door (the reveal: 6 cm)
TOP = ROOT_H + 0.02
CEIL = 3.0
X_BACK, D_BACK = 10.4, 11.8                         # the hall's back wing
X_SL, D_SL = 0.68 * D_ICHI, X_ICHI / 0.68           # Ichiraku's slanting party wall: (5.32, 7.83) .. (6.62, 9.74)
D_C = d_of_col(1115)                                # 10.68: Ichiraku's far side (C beyond)
# the hall's plan (clockwise): along the street, round Ichiraku's party walls, the back wing
PLAN = [(XR, D_END - 0.2), (XR, D_ICHI), (X_SL, D_ICHI), (X_ICHI, D_SL), (X_ICHI, D_BACK), (X_BACK, D_BACK),
        (X_BACK, D_END - 0.2)]


def on_h(x, y, hp):
    d = F * (hp - EYE) / (CY - y)
    return Vector(((x - CX) * d / F, d, hp))


def build(coll):
    P = rc.Part(PREFIX, coll)
    panel = pbr('arcade_front_panels', sample((1300, 440, 1355, 470), 1.25), 'painted_metal', grime=0.5)
    panel_low = pbr('arcade_front_low', sample((1275, 600, 1295, 760), 1.3), 'painted_metal', grime=0.5)
    conc = pbr('arcade_concrete', (0.03, 0.032, 0.05), 'concrete', grime=0.6)
    plaster = pbr('arcade_plaster', sample((1290, 180, 1340, 260), 1.7), 'plaster', grime=0.5)
    steel = pbr('arcade_steel', (0.035, 0.035, 0.045), 'metal')
    galv = pbr('arcade_galvanised', (0.18, 0.18, 0.2), 'metal')
    pipe = pbr('arcade_pipe', sample((1300, 500, 1304, 700), 1.3), 'painted_metal')
    tile = pbr('arcade_tiles', sample((1330, 320, 1440, 350), 1.4), 'roof', grime=0.5)
    roofm = pbr('arcade_roof_membrane', (0.05, 0.05, 0.06), 'roof')
    board = pbr('arcade_sign_board', (0.09, 0.03, 0.22), 'painted_metal', emit=(0.09, 0.03, 0.22), strength=0.6)
    sframe = pbr('arcade_sign_frame', sample((1440, 360, 1447, 400), 1.6), 'metal')
    bulb = emit_mat('arcade_bulb', (1.0, 0.85, 0.6), 2.0)
    yellow = emit_mat('arcade_game_letters', (1.0, 0.72, 0.1), 1.6)
    orange = pbr('arcade_game_letters_side', (0.9, 0.35, 0.02), 'plastic')
    cyan = emit_mat('arcade_sign_strip', (0.05, 0.55, 0.85), 1.2)
    white = emit_mat('arcade_kana', (0.95, 0.97, 1.0), 1.4)
    pink = emit_mat('arcade_pink_panel', (1.0, 0.15, 0.45), 1.2)
    floor = pbr('arcade_floor', (0.06, 0.03, 0.08), 'ceramic')
    roomwall = pbr('arcade_room_wall', sample((1385, 470, 1450, 520), 1.6), 'plaster', grime=0.4)
    ceilm = pbr('arcade_ceiling', (0.1, 0.06, 0.14), 'plaster')
    light_panel = emit_mat('arcade_ceiling_light', (0.85, 0.75, 1.0), 2.0)
    neon = emit_mat('arcade_neon', (1.0, 0.25, 0.75), 8.0)
    cab = pbr('arcade_cabinet', sample((1380, 735, 1430, 765), 2.2), 'painted_metal')
    bezel = pbr('arcade_bezel', (0.02, 0.02, 0.03), 'plastic')
    screens = [emit_mat('arcade_screen_teal', (0.03, 0.55, 0.55), 1.0), emit_mat('arcade_screen_magenta', (0.6, 0.08, 0.5),
                                                                              1.0)]
    sprite = [emit_mat('arcade_sprite_white', (0.8, 1.0, 0.9), 1.6), emit_mat('arcade_sprite_yellow', (1.0, 0.7, 0.2), 1.6)]
    marquee = [emit_mat('arcade_marquee_a', (0.85, 0.25, 0.7), 1.0), emit_mat('arcade_marquee_b', (0.2, 0.45, 0.95), 1.0)]
    claw_glow = emit_mat('arcade_claw_glow', (1.0, 0.35, 0.65), 2.5)
    claw_body = pbr('arcade_claw_body', (0.55, 0.08, 0.3), 'plastic', emit=(0.9, 0.2, 0.5), strength=1.5)
    prize = [pbr('arcade_prize_%d' % i, c, 'fabric') for i, c in enumerate(((0.9, 0.7, 0.2), (0.3, 0.7, 0.9),
                                                                              (0.9, 0.4, 0.6), (0.5, 0.9, 0.4)))]
    glass = glass_mat('arcade_glass')
    red = emit_mat('arcade_button_red', (0.95, 0.08, 0.08), 1.2)
    blue = emit_mat('arcade_button_blue', (0.1, 0.4, 1.0), 1.2)
    poster_a = pbr('arcade_poster_rocket', sample((1405, 525, 1425, 570), 1.6), 'plastic')
    poster_b = pbr('arcade_poster_invader', sample((1362, 482, 1378, 508), 1.6), 'plastic')
    fuse = pbr('arcade_fuse_box', sample((1377, 560, 1386, 578), 1.4), 'painted_metal')
    amber = emit_mat('arcade_lamp', (1.0, 0.85, 0.6), 3.0)
    unit = pbr('arcade_outdoor_unit', sample((1395, 220, 1435, 270), 1.6), 'painted_metal')
    bench = pbr('arcade_bench', (0.3, 0.05, 0.1), 'plastic')
    exit_green = emit_mat('arcade_exit_sign', (0.1, 0.9, 0.3), 2.0)
    tape = pbr('arcade_pipe_tape', (0.6, 0.6, 0.55), 'plastic')

    # ================================================================================================ the shell
    # the L of the hall: its front (round the door), its end, its back wing round Ichiraku; the roof slab
    P.box('front_over_door', XR, XR + WALL, D_END, JAMB, LINTEL, TOP, panel)
    P.box('front_pier', XR, XR + WALL, JAMB, D_ICHI, TR, TOP, panel_low)
    P.box('front_end_pier', XR, XR + 0.25, D_END, D_END + 0.4, TR, LINTEL, panel_low)
    P.box('wall_end', XR, X_BACK, D_END - 0.2, D_END, TR, TOP, conc)
    P.box('wall_back', X_BACK - 0.2, X_BACK, D_END, D_BACK, TR, TOP, conc)
    P.box('wall_far', X_ICHI, X_BACK, D_BACK - 0.2, D_BACK, TR, TOP, conc)
    P.box('wall_party_c', X_ICHI, X_ICHI + 0.15, D_C, D_BACK, TR, TOP, conc)    # (beside C; Ichiraku's own walls before)
    P.slab('roof_slab', PLAN, TOP, TOP + 0.18, conc)
    P.slab('floor_slab', PLAN, TR - 0.05, SILL, floor)
    # plaster on the end, the back and the far side; the front's panel seams and bands; the plinths
    P.box('plaster_end', XR + 0.25, X_BACK + 0.012, D_END - 0.212, D_END - 0.2, TR + 0.3, TOP + 0.18, plaster)
    P.box('plaster_back', X_BACK, X_BACK + 0.012, D_END - 0.2, D_BACK, TR + 0.3, TOP + 0.18, plaster)
    P.box('plaster_far', X_ICHI, X_BACK + 0.012, D_BACK, D_BACK + 0.012, TR + 0.3, TOP + 0.18, plaster)
    for name, (x0, x1, d0, d1) in (('end', (XR, X_BACK + 0.02, D_END - 0.22, D_END - 0.2)),
                                   ('back', (X_BACK, X_BACK + 0.02, D_END - 0.22, D_BACK + 0.02)),
                                   ('far', (X_ICHI, X_BACK + 0.02, D_BACK, D_BACK + 0.02))):
        P.box('base_' + name, x0, x1, d0, d1, TR, TR + 0.3, conc)
    P.box('plinth', XR - 0.03, XR + 0.01, JAMB, D_ICHI, TR, 0.32, steel)
    for i in range(6):
        d = JAMB + 0.06 + i * (D_ICHI - JAMB - 0.1) / 5
        P.box('front_seam_%d' % i, XR - 0.008, XR + 0.001, d - 0.006, d + 0.006, 0.32, TOP - 0.05, steel, bevel=0.002)
    for i in range(4):
        h = LINTEL + 0.2 + i * 0.2
        P.box('front_band_%d' % i, XR - 0.006, XR + 0.001, D_END, JAMB, h, h + 0.012, steel, bevel=0.002)

    # the door: its far jamb and the dark band of its frame (columns 1320..1362), the lintel, the threshold
    P.box('door_jamb', XR - 0.02, XR + 0.02, JAMB - 0.03, JAMB, SILL, LINTEL, steel)
    P.box('door_frame', XR - 0.04, XR + 0.005, JAMB, d_of_col(1320), TR, LINTEL + 0.1, steel)
    P.box('door_lintel', XR - 0.04, XR + WALL, D_END + 0.4, JAMB, LINTEL - 0.08, LINTEL, steel)
    P.box('threshold', XR - 0.05, XR + WALL, D_END + 0.4, JAMB, TR, SILL, galv, bevel=0.005)
    P.box('shutter_box', XR - 0.12, XR, D_END + 0.4, JAMB, LINTEL, LINTEL + 0.2, galv)
    # the downpipe (column 1302) from the gutter down the front, its brackets
    dp = d_of_col(1302, XR - 0.06)
    P.tube('downpipe', [(XG - 0.04, dp, GUTTER_H - 0.06), (XR - 0.06, dp, GUTTER_H - 0.3), (XR - 0.06, dp, 0.35),
                        (XR - 0.2, dp, TR + 0.05)], 0.035, pipe)
    for h in (0.8, 1.6, 2.4):
        P.box('downpipe_bracket_%d' % int(h * 10), XR - 0.1, XR, dp - 0.045, dp + 0.045, h, h + 0.03, galv, bevel=0.003)
    # the small lamp under the awning (the painted white dot at (1305, 393))
    lp = on_x(1305, 393, XR - 0.12)
    P.box('awning_lamp_plate', XR - 0.03, XR, lp.y - 0.05, lp.y + 0.05, lp.z - 0.05, lp.z + 0.05, steel, bevel=0.004)
    P.cylinder('awning_lamp', (lp.y, lp.z), 0.035, XR - 0.12, XR - 0.03, amber, seg=14, axis='X')
    P.light('awning_lamp_light', 'SPOT', (XR - 0.15, lp.y, lp.z - 0.05), 15.0, (1.0, 0.85, 0.65), size=0.03,
            spot=(math.radians(100), 0.5))

    # ==================================================================================================== the awning
    sl = [(XG, D_END - 0.3, GUTTER_H), (XG, EAVE_END, GUTTER_H), (XR, EAVE_END, ROOT_H), (XR, D_END - 0.3, ROOT_H)]
    P.hexa('awning_deck', sl, [(x + 0.04, d, h - 0.06) for x, d, h in sl], tile)
    nx, nh = -(ROOT_H - GUTTER_H), (XR - XG)
    ln = math.hypot(nx, nh)
    for i in range(5):                              # the round tiles' courses along the street
        u_ = (i + 0.35) / 5
        x, h = XG + (XR - XG) * u_, GUTTER_H + (ROOT_H - GUTTER_H) * u_
        P.cylinder('awning_course_%d' % i, (x + 0.035 * nx / ln, h + 0.035 * nh / ln), 0.04, D_END - 0.3, EAVE_END,
                   tile, seg=12, axis='Y')
    n = int((EAVE_END - D_END + 0.3) / 0.26)
    for i in range(n + 1):                          # the tiles' joints, down the slope
        d = D_END - 0.3 + i * 0.26
        P.tube('awning_joint_%02d' % i, [(XG + 0.01, d, GUTTER_H + 0.05), (XR, d, ROOT_H + 0.04)], 0.012, tile, seg=6)
    P.cylinder('awning_ridge', (XR + 0.02, ROOT_H + 0.03), 0.05, D_END - 0.3, EAVE_END, tile, seg=12, axis='Y')
    P.cylinder('gutter', (XG - 0.05, GUTTER_H - 0.04), 0.065, D_END - 0.3, EAVE_END + 0.02, pipe, seg=16, axis='Y')
    for k, d in enumerate((D_END - 0.3, EAVE_END + 0.02)):
        P.cylinder('gutter_cap_%d' % k, (XG - 0.05, GUTTER_H - 0.04), 0.07, d - 0.01, d + 0.01, pipe, seg=16, axis='Y')
    for i in range(5):
        d = D_END + i * 0.8
        P.tube('gutter_hanger_%d' % i, [(XG - 0.12, d, GUTTER_H - 0.04), (XG - 0.12, d, GUTTER_H + 0.03),
                                         (XG + 0.05, d, GUTTER_H + 0.04)], 0.006, galv, seg=6)
    P.hexa('awning_end', [(XG - 0.1, EAVE_END, GUTTER_H - 0.08), (XG - 0.1, EAVE_END + 0.04, GUTTER_H - 0.08),
                          (XR, EAVE_END + 0.04, ROOT_H + 0.06), (XR, EAVE_END, ROOT_H + 0.06)],
           [(XR, EAVE_END, ROOT_H - 0.3), (XR, EAVE_END + 0.04, ROOT_H - 0.3), (XR + 0.01, EAVE_END + 0.04, ROOT_H + 0.06),
            (XR + 0.01, EAVE_END, ROOT_H + 0.06)], tile)

    # ================================================================================================= the sign
    xs = XR - 0.15
    face = [on_x(1327.3, 443.3, xs), on_x(1449.3, 403.3, xs), on_x(1448.3, 357.3, xs), on_x(1326.0, 398.3, xs)]
    P.hexa('sign_box', face, [(XR - 0.02, p.y, p.z) for p in face], sframe, bevel=0.01)
    inner = [on_x(1333, 437, xs - 0.01), on_x(1443, 400, xs - 0.01), on_x(1442, 362, xs - 0.01),
             on_x(1332, 403, xs - 0.01)]
    P.hexa('sign_panel', inner, [(xs, p.y, p.z) for p in inner], board, bevel=0.004)
    for i in range(4):
        pa, pb = face[i], face[(i + 1) % 4]
        P.tube('sign_frame_%d' % i, [(xs - 0.008, pa.y, pa.z), (xs - 0.008, pb.y, pb.z)], 0.012, sframe, seg=8)
    for i, u_ in enumerate((0.2, 0.8)):
        q = face[3].lerp(face[2], u_)
        P.tube('sign_arm_%d' % i, [(XR - 0.01, q.y, q.z + 0.2), (xs + 0.04, q.y, q.z + 0.02)], 0.012, steel)
    for i in range(10):
        u_ = (i + 0.5) / 10
        for top, (pa, pb) in ((0, (face[0], face[1])), (1, (face[3], face[2]))):
            q = pa.lerp(pb, u_)
            z = q.z + (0.032 if top == 0 else -0.032)
            P.cylinder('bulb_%d_%d' % (i, top), (q.y, z), 0.014, xs - 0.025, xs - 0.008, bulb, seg=10, axis='X')
    for top, pt in ((0, face[0].lerp(face[3], 0.5)), (1, face[1].lerp(face[2], 0.5))):
        P.cylinder('bulb_side_%d' % top, (pt.y, pt.z), 0.014, xs - 0.025, xs - 0.008, bulb, seg=10, axis='X')
    pk = [on_x(1335, 436, xs - 0.02), on_x(1352, 431, xs - 0.02), on_x(1352, 398, xs - 0.02), on_x(1335, 403, xs - 0.02)]
    P.hexa('sign_pink', pk, [(xs - 0.01, p.y, p.z) for p in pk], pink, bevel=0.003)
    cc = on_x(1343.5, 418, xs - 0.03)
    P.cylinder('sign_capsule_top', (cc.y, cc.z + 0.02), 0.06, xs - 0.04, xs - 0.02, white, seg=20, axis='X')
    P.cylinder('sign_capsule_bottom', (cc.y, cc.z - 0.03), 0.06, xs - 0.04, xs - 0.02, red, seg=20, axis='X')
    P.tube('sign_capsule_claw', [(xs - 0.035, cc.y, cc.z + 0.18), (xs - 0.035, cc.y, cc.z + 0.09),
                                 (xs - 0.035, cc.y - 0.04, cc.z + 0.06)], 0.006, white, seg=6)
    tilt = math.atan2(on_x(1440, 360, xs).z - on_x(1356, 388, xs).z, on_x(1356, 388, xs).y - on_x(1440, 360, xs).y)
    run = (on_x(1358, 411, xs) - on_x(1440, 383, xs)).length
    P.text('sign_game', 'GAME', 0.3, yellow, on_x(1358, 411, xs - 0.035), extrude=0.02, font='Inter.woff2', tilt=tilt,
           length=run, height=0.15, bevel=0.004)
    P.text('sign_game_shadow', 'GAME', 0.3, orange, on_x(1359, 413, xs - 0.015), extrude=0.01, font='Inter.woff2',
           tilt=tilt, length=run, height=0.15)
    st = [on_x(1355, 432, xs - 0.02), on_x(1440, 405, xs - 0.02), on_x(1440, 395, xs - 0.02), on_x(1355, 421, xs - 0.02)]
    P.hexa('sign_strip', st, [(xs - 0.01, p.y, p.z) for p in st], cyan, bevel=0.002)
    P.text('sign_kana', 'ゲームセンター', 0.2, white, on_x(1358, 429, xs - 0.03), extrude=0.004, tilt=tilt,
           length=(on_x(1358, 429, xs) - on_x(1410, 413, xs)).length)
    for i, col in enumerate((1418, 1427, 1436)):
        q = on_x(col, 406 - 0.33 * (col - 1418), xs - 0.03)
        P.cylinder('sign_icon_%d' % i, (q.y, q.z), 0.035, xs - 0.035, xs - 0.025, white, seg=16, axis='X')
    P.light('sign_light', 'AREA', (XR - 0.8, 6.3, 2.95), 25.0, (1.0, 0.85, 0.65), size=1.2, rot=(0, -math.pi / 2, 0))

    # ===================================================================================== the end, the back, the roof
    xe = XR + 0.8
    P.box('exit_door_frame', xe - 0.05, xe + 1.0, D_END - 0.26, D_END - 0.2, TR, 2.2, steel)
    P.box('exit_door', xe, xe + 0.95, D_END - 0.24, D_END - 0.2, SILL, 2.15,
          pbr('arcade_door_paint', (0.25, 0.27, 0.3), 'painted_metal'))
    P.box('exit_door_bar', xe + 0.1, xe + 0.85, D_END - 0.3, D_END - 0.26, 1.0, 1.06, galv, bevel=0.005)
    P.box('exit_sign', xe + 0.3, xe + 0.65, D_END - 0.26, D_END - 0.2, 2.3, 2.45, exit_green, bevel=0.004)
    P.cylinder('exit_lamp', (xe + 1.25, D_END - 0.3), 0.06, 2.5, 2.6, amber, seg=14)
    P.light('exit_lamp_light', 'POINT', (xe + 1.25, D_END - 0.4, 2.45), 10.0, (1.0, 0.85, 0.6), size=0.05)
    P.box('end_meter', xe + 1.6, xe + 1.9, D_END - 0.36, D_END - 0.2, 1.3, 1.8, galv, bevel=0.01)
    P.tube('end_conduit', [(xe + 1.75, D_END - 0.24, 1.8), (xe + 1.75, D_END - 0.24, TOP + 0.3)], 0.016, galv)
    xb = X_BACK + 0.012
    P.box('loading_door', xb, xb + 0.06, 6.2, 8.0, TR, 2.6, galv, bevel=0.01)
    for i in range(14):
        P.box('loading_door_rib_%d' % i, xb + 0.06, xb + 0.075, 6.25, 7.95, TR + 0.1 + i * 0.17, TR + 0.12 + i * 0.17,
              steel, bevel=0.002)
    P.box('back_window_frame', xb, xb + 0.05, 9.2, 10.4, 1.4, 2.2, steel, bevel=0.005)
    P.box('back_window_glass', xb + 0.01, xb + 0.06, 9.25, 10.35, 1.45, 2.15, glass_mat('arcade_frosted', rough=0.4),
          bevel=0)
    for i in range(8):
        P.cylinder('back_window_bar_%d' % i, (xb + 0.09, 9.3 + i * 0.14), 0.008, 1.38, 2.22, galv, seg=8)
    for i, d in enumerate((4.9, 5.8)):
        P.box('back_unit_%d' % i, xb + 0.05, xb + 0.35, d - 0.4, d + 0.4, TR + 0.1, TR + 0.7, unit, bevel=0.02)
        for k, r in enumerate((0.2, 0.14, 0.08)):
            P.cylinder('back_unit_%d_grille_%d' % (i, k), (d - 0.1, TR + 0.4), r, xb + 0.35 + 0.004 * k,
                       xb + 0.36 + 0.004 * k, steel if k % 2 == 0 else unit, seg=24, axis='X')
        P.box('back_unit_%d_feet' % i, xb + 0.05, xb + 0.35, d - 0.38, d + 0.38, TR, TR + 0.1, steel)
        P.tube('back_unit_%d_pipes' % i, [(xb + 0.2, d + 0.4, TR + 0.5), (xb + 0.02, d + 0.5, TR + 0.5),
                                          (xb + 0.02, d + 0.5, 2.8)], 0.018, tape)
    P.cylinder('back_downpipe', (xb + 0.08, D_BACK - 0.15), 0.04, TR + 0.1, TOP + 0.15, galv, seg=14)
    # the roof: membrane, parapet and coping, vents; the outdoor unit over the awning (the painted one: its fan face
    # along the street, columns 1360..1387, its side to 1443, its top row 195) on its legs
    P.slab('roof_membrane', PLAN, TOP + 0.18, TOP + 0.2, roofm)
    for name, (x0, x1, d0, d1) in (('end', (XR + 0.3, X_BACK, D_END - 0.2, D_END - 0.08)),
                                   ('back', (X_BACK - 0.12, X_BACK, D_END - 0.2, D_BACK)),
                                   ('far', (X_ICHI, X_BACK, D_BACK - 0.12, D_BACK))):
        P.box('parapet_' + name, x0, x1, d0, d1, TOP + 0.18, TOP + 0.45, conc)
        P.box('coping_' + name, x0 - 0.02, x1 + 0.02, d0 - 0.02, d1 + 0.02, TOP + 0.45, TOP + 0.48, galv, bevel=0.005)
    for i, (x, d) in enumerate(((8.5, 6.0), (9.4, 9.5))):
        P.cylinder('roof_vent_%d' % i, (x, d), 0.12, TOP + 0.2, TOP + 0.7, galv, seg=18)
        P.cylinder('roof_vent_%d_cap' % i, (x, d), 0.2, TOP + 0.7, TOP + 0.82, galv, seg=18, r1=0.03)
    xa = XR - 0.02
    d_front, d_back = d_of_col(1387, xa), d_of_col(1360, xa)
    x_right = rc.on_d(1443, 0, d_front).x
    top = EYE + (CY - 195) * d_front / F
    foot = EYE + (CY - 300) * d_front / F
    P.box('roof_unit', xa, x_right, d_front, d_back, foot, top, unit, bevel=0.015)
    fc = ((d_front + d_back) / 2, (foot + top) / 2)
    for k, r in enumerate((0.11, 0.085, 0.06, 0.035)):
        P.cylinder('roof_unit_grille_%d' % k, fc, r, xa - 0.012 - 0.004 * k, xa - 0.004 * k,
                   steel if k % 2 == 0 else unit, seg=28, axis='X')
    for k in range(4):
        a = math.pi / 4 + k * math.pi / 2
        P.tube('roof_unit_blade_%d' % k, [(xa - 0.02, fc[0], fc[1]),
                                           (xa - 0.02, fc[0] + 0.09 * math.cos(a), fc[1] + 0.09 * math.sin(a))],
               0.012, steel, seg=6)
    for k, (x, d) in enumerate(((xa + 0.03, d_front + 0.03), (x_right - 0.03, d_front + 0.03),
                                (xa + 0.03, d_back - 0.03), (x_right - 0.03, d_back - 0.03))):
        P.box('roof_unit_leg_%d' % k, x - 0.015, x + 0.015, d - 0.015, d + 0.015, ROOT_H, foot, steel, bevel=0.003)
    P.tube('roof_unit_pipe', [(x_right - 0.05, d_back, (foot + top) / 2), (x_right - 0.05, D_ICHI - 0.3, (foot + top) / 2),
                              (x_right + 0.3, D_ICHI - 0.3, TOP + 0.2)], 0.018, tape)

    # ================================================================================================= the room
    P.slab('room_floor', PLAN, SILL, SILL + 0.004, floor)
    P.slab('room_ceiling', PLAN, CEIL, CEIL + 0.02, ceilm)
    for i, (x, d) in enumerate(((5.6, 5.6), (7.8, 6.2), (8.2, 8.8), (9.4, 7.0))):
        P.box('ceiling_light_%d' % i, x - 0.3, x + 0.3, d - 0.3, d + 0.3, CEIL - 0.02, CEIL, light_panel, bevel=0)
    # the cabinets' line, the end wall behind them (an inner wall, turned with them)
    p1, p2 = on_h(1365.0, 733.0, SILL), on_h(1456.0, 727.0, SILL)
    u = (p2 - p1).normalized()
    nrm = Vector((u.y, -u.x, 0))                        # their fronts face it (toward the door)
    back = 0.75
    wa, wb = p1 + u * 0.1 - nrm * back, p1 + u * 3.6 - nrm * back       # (from Ichiraku's back wall)
    wq = [wa, wb, wb - nrm * 0.15, wa - nrm * 0.15]
    P.hexa('room_end_wall', [(p.x, p.y, SILL) for p in wq], [(p.x, p.y, CEIL) for p in wq], roomwall)
    # (the room's finish on Ichiraku's party walls: its near side, its slanting wall, its back)
    for k, (a_, b_) in enumerate((((XR + WALL, D_ICHI - 0.025), (X_SL - 0.02, D_ICHI - 0.025)),
                                  ((X_SL + 0.02, D_ICHI - 0.03), (X_ICHI + 0.02, D_SL - 0.03)),
                                  ((X_ICHI + 0.025, D_SL), (X_ICHI + 0.025, D_BACK - 0.2)))):
        P.wall('room_wall_ichiraku_%d' % k, a_, b_, SILL, CEIL, 0.02, roomwall, inward=1, bevel=0)
    na, nb = p1 + u * 0.2 - nrm * (back - 0.12), p1 + u * 3.2 - nrm * (back - 0.12)
    P.tube('neon_tube', [(na.x, na.y, CEIL - 0.22), (nb.x, nb.y, CEIL - 0.22)], 0.015, neon)

    def obox(name, c0, w, dpt, h0, h1, mtl, out=0.0, bevel=0.008):
        a = c0 + nrm * out
        q = [a, a + u * w, a + u * w - nrm * dpt, a - nrm * dpt]
        return P.hexa(name, [(p.x, p.y, h0) for p in q], [(p.x, p.y, h1) for p in q], mtl, bevel=bevel)

    cw = 0.52
    for i in range(5):
        c0 = p1 + u * (i * cw + 0.02)
        nm = 'cabinet_%d_' % i
        obox(nm + 'body', c0, cw - 0.04, 0.7, SILL, 0.95, cab)
        obox(nm + 'upper', c0 + u * 0.01 - nrm * 0.12, cw - 0.06, 0.55, 0.95, 1.6, cab)
        obox(nm + 'marquee', c0 + u * 0.03, cw - 0.1, 0.02, 1.38, 1.56, marquee[i % 2], out=-0.11, bevel=0.003)
        obox(nm + 'bezel', c0 + u * 0.03, cw - 0.1, 0.02, 1.02, 1.36, bezel, out=-0.11, bevel=0.004)
        obox(nm + 'screen', c0 + u * 0.06, cw - 0.16, 0.01, 1.06, 1.32, screens[i % 2], out=-0.1, bevel=0)
        for r_ in range(3):                         # (its game: rows of little sprites)
            for c_ in range(4):
                if (r_ + c_ + i) % 3:
                    sp = c0 + u * (0.11 + 0.07 * c_)
                    obox(nm + 'sprite_%d_%d' % (r_, c_), sp, 0.035, 0.005, 1.2 - 0.05 * r_, 1.23 - 0.05 * r_,
                         sprite[(i + r_) % 2], out=-0.093, bevel=0)
        for k in range(4):                          # (its marquee's diagonal stripes)
            obox(nm + 'stripe_%d' % k, c0 + u * (0.06 + 0.09 * k), 0.04, 0.005, 1.4, 1.54, marquee[(i + 1) % 2],
                 out=-0.103, bevel=0)
        obox(nm + 'panel', c0 + u * 0.01, cw - 0.06, 0.3, 0.92, 1.0, cab, out=0.12)
        st = c0 + u * 0.14 + nrm * 0.03
        P.cylinder(nm + 'stick', (st.x, st.y), 0.008, 1.0, 1.08, steel, seg=8)
        P.cylinder(nm + 'stick_ball', (st.x, st.y), 0.022, 1.08, 1.12, red, seg=12)
        for k in range(3):
            bc = c0 + u * (0.26 + 0.07 * k) + nrm * 0.03
            P.cylinder(nm + 'button_%d' % k, (bc.x, bc.y), 0.017, 1.0, 1.02, red if k % 2 else blue, seg=10)
        obox(nm + 'coin_door', c0 + u * 0.18, 0.14, 0.02, 0.4, 0.62, steel, out=0.01, bevel=0.003)
        for k in range(2):
            obox(nm + 'coin_light_%d' % k, c0 + u * (0.2 + 0.06 * k), 0.03, 0.01, 0.55, 0.6, red, out=0.02, bevel=0)
    # the claw machine by the jamb (its pink glow from column 1362 to 1380, rows 540..765), the change machine, a bench
    cm = (4.8, 5.17, 7.3, 7.8)
    P.box('claw_base', cm[0], cm[1], cm[2], cm[3], SILL, 0.9, claw_body, bevel=0.015)
    P.box('claw_case_glass', cm[0] + 0.02, cm[1] - 0.02, cm[2] + 0.02, cm[3] - 0.02, 0.9, 1.85, glass, bevel=0)
    for i, (x, d) in enumerate(((cm[0], cm[2]), (cm[1], cm[2]), (cm[0], cm[3]), (cm[1], cm[3]))):
        P.box('claw_post_%d' % i, x - 0.02, x + 0.02, d - 0.02, d + 0.02, 0.9, 1.85, claw_body, bevel=0.004)
    P.box('claw_top', cm[0], cm[1], cm[2], cm[3], 1.85, 2.02, claw_glow, bevel=0.012)
    for i in range(9):
        x = cm[0] + 0.06 + (i % 3) * 0.12
        d = cm[2] + 0.08 + (i // 3) * 0.15
        P.cylinder('claw_prize_%d' % i, (x, d), 0.05, 0.9, 0.98 + 0.03 * (i % 2), prize[i % 4], seg=12, bevel=0.02)
    cc2 = ((cm[0] + cm[1]) / 2, (cm[2] + cm[3]) / 2)
    P.tube('claw_cable', [(cc2[0], cc2[1], 1.85), (cc2[0], cc2[1], 1.45)], 0.004, steel, seg=6)
    for k in range(3):
        a = 2 * math.pi * k / 3
        P.tube('claw_finger_%d' % k, [(cc2[0], cc2[1], 1.45),
                                      (cc2[0] + 0.05 * math.cos(a), cc2[1] + 0.05 * math.sin(a), 1.38),
                                      (cc2[0] + 0.03 * math.cos(a), cc2[1] + 0.03 * math.sin(a), 1.32)], 0.006, steel,
               seg=6)
    P.box('claw_glow_strip', cm[0] + 0.02, cm[1] - 0.02, cm[2] - 0.005, cm[2], 0.88, 0.9, claw_glow, bevel=0)
    # more of the hall, out of the painting's sight line through the door: a row of claw machines along the end wall,
    # a photo booth with its curtain, a drinks machine, a bin
    for k in range(3):
        x0 = 6.1 + k * 0.85
        nm = 'claw_row_%d_' % k
        P.box(nm + 'base', x0, x0 + 0.7, D_END + 0.1, D_END + 0.8, SILL, 0.9, claw_body, bevel=0.015)
        P.box(nm + 'glass', x0 + 0.03, x0 + 0.67, D_END + 0.13, D_END + 0.77, 0.9, 1.85, glass, bevel=0)
        P.box(nm + 'top', x0, x0 + 0.7, D_END + 0.1, D_END + 0.8, 1.85, 2.05, claw_glow, bevel=0.012)
        for i in range(6):
            P.cylinder(nm + 'prize_%d' % i, (x0 + 0.15 + (i % 3) * 0.2, D_END + 0.3 + (i // 3) * 0.25), 0.07, 0.9,
                       1.0 + 0.03 * (i % 2), prize[(i + k) % 4], seg=12, bevel=0.025)
        P.tube(nm + 'cable', [(x0 + 0.35, D_END + 0.45, 1.85), (x0 + 0.35, D_END + 0.45, 1.5)], 0.004, steel, seg=6)
    P.box('photo_booth', 8.8, 10.0, 6.4, 8.0, SILL, 2.3, pbr('arcade_booth', (0.85, 0.75, 0.9), 'plastic',
                                                             emit=(0.5, 0.35, 0.6), strength=0.4), bevel=0.03)
    nu = 12
    v, f = [], []
    for j in range(2):
        for i in range(nu + 1):
            d = 6.6 + 1.2 * i / nu
            v.append((8.78 - 0.03 * math.sin(i * math.pi / 2), d, 0.6 if j == 0 else 2.1))
    for i in range(nu):
        f.append([i, i + 1, nu + 2 + i, nu + 1 + i])
    P.mesh('photo_booth_curtain', v, f, pbr('arcade_curtain', (0.6, 0.1, 0.4), 'fabric'), smooth=True)
    P.box('drinks_machine', 9.55, 10.15, 8.4, 9.3, SILL, 1.85, pbr('arcade_drinks', (0.8, 0.8, 0.82), 'painted_metal'),
          bevel=0.02)
    P.box('drinks_window', 9.53, 9.55, 8.5, 9.2, 1.0, 1.7, emit_mat('arcade_drinks_lit', (0.9, 0.95, 1.0), 1.2), bevel=0)
    for r_ in range(3):
        for c_ in range(5):
            P.cylinder('drinks_can_%d_%d' % (r_, c_), (9.6, 8.6 + c_ * 0.13), 0.03, 1.08 + r_ * 0.2, 1.2 + r_ * 0.2,
                       prize[(r_ + c_) % 4], seg=10)
    P.cylinder('bin', (9.2, 9.6), 0.2, SILL, 0.75, pbr('arcade_bin', (0.1, 0.1, 0.12), 'plastic'), seg=20, bevel=0.01)
    P.box('change_machine', 9.6, 10.15, 5.0, 5.5, SILL, 1.7, pbr('arcade_change', (0.6, 0.6, 0.65), 'painted_metal'),
          bevel=0.02)
    P.box('change_machine_panel', 9.58, 9.6, 5.1, 5.4, 1.0, 1.5, bezel, bevel=0.003)
    P.box('bench', 7.0, 7.4, 4.8, 6.2, 0.4, 0.46, bench, bevel=0.02)
    for k, d in enumerate((4.9, 6.1)):
        P.box('bench_leg_%d' % k, 7.05, 7.35, d - 0.03, d + 0.03, SILL, 0.4, steel, bevel=0.005)

    # the posters and the fuse box on the end wall (where the painting shows them), the invader poster by the door
    def on_wall(x, y):
        r = Vector(((x - CX) / F, 1.0, -(y - CY) / F))
        t = (wa - Vector((0, 0, EYE))).dot(nrm) / r.dot(nrm)
        return Vector((0, 0, EYE)) + r * t

    for name, box, m in (('poster_rocket', (1405, 520, 1426, 570), poster_a), ('fuse_box', (1376, 552, 1387, 580), fuse)):
        a, b = on_wall(box[0], box[3]), on_wall(box[2], box[3])
        topz = on_wall(box[0], box[1]).z
        q = [a + nrm * 0.02, b + nrm * 0.02, b + nrm * 0.05, a + nrm * 0.05]
        P.hexa(name, [(p.x, p.y, a.z) for p in q], [(p.x, p.y, topz) for p in q], m, bevel=0.003)
    fb = on_wall(1381, 566)
    P.tube('fuse_conduit', [(fb.x + nrm.x * 0.04, fb.y + nrm.y * 0.04, fb.z + 0.15),
                            (fb.x + nrm.x * 0.04, fb.y + nrm.y * 0.04, CEIL)], 0.012, galv)
    pv = on_x(1370, 495, XR + WALL + 0.62)
    P.box('poster_invader', pv.x - 0.01, pv.x + 0.01, pv.y - 0.2, pv.y + 0.2, pv.z - 0.25, pv.z + 0.25, poster_b, bevel=0)
    P.light('room_light', 'AREA', (7.5, 7.5, CEIL - 0.05), 160.0, (0.8, 0.5, 1.0), size=3.0)
    P.light('room_light_front', 'AREA', (5.5, 5.8, CEIL - 0.05), 60.0, (0.9, 0.6, 1.0), size=1.5)
    return P


if __name__ == '__main__':
    sc, cam, coll = rc.scene_setup()
    build(coll)
    rc.export(coll, 'arcade')
    import ichiraku                                   # (its neighbour, for the proofs only)
    ctx = bpy.data.collections.new('context')
    sc.collection.children.link(ctx)
    ichiraku.build(ctx)
    out, quick, stills, orbit = rc.args()
    if out:
        views = {'close': ((3.2, 4.8, 1.8), (4.7, 6.3, 2.2), 30),
                 'back': ((13.5, 13.5, 3.0), (9.0, 8.0, 1.6), 26),
                 'left': ((1.5, 2.0, 3.4), (5.5, 6.0, 2.2), 24),
                 'roof': ((2.5, 2.5, 8.0), (7.0, 7.5, 3.6), 24),
                 'inside': ((5.0, 5.2, 1.6), (8.0, 10.0, 1.1), 20)}
        rc.render_proofs(sc, cam, out, (1236, 280, 1456, 816), (7.3, 7.8, 1.8), radius=8.0, height=3.4, views=views,
                         quick=quick, stills_only=stills, orbit_only=orbit)
