"""The Pokemon Center: the building at the end of the right side of the street, a whole building in 3D.

    blender -b --factory-startup -P tools/world/center.py -- [--preview DIR] [--render DIR] [--samples N] [--frames N]

Builds the scene (the painting's camera, the evening sky), the Center into the collection 'center', exports
assets/world_parts/center.glb; --preview DIR writes quick looks for review (sheet.png); --render DIR writes the proofs:
front.png, compare.png, close.png, back.png and orbit.mp4.

Where it stands (the painting's camera, tools/zombie_sol.py; Blender axes: x right of the eye's line, y depth, z up):
- its front on the right fronts' plane x = 4.62, from its near corner on the alley (21.4 m deep, column 907) to its far
  corner on the cross street (26.1 m, column 870); its side, face on to the eye, is the alley's far wall (y = 21.4); 10 m
  deep into the block (to x = 14.6);
- its heights read on the painting at those depths: the dark stone base to 0.55 m, the clad wall to 4.42 m, the red band
  to 4.87, the parapet to 5.29; the glazed door from 22.5 to 25.3 m deep (columns 897..875), up to 3.10 m, its dark transom
  at 2.28..2.45; the red awning over it from the wall at 3.90 m out 0.9 m to its lip at 3.30 (the lip's far end at column
  843, row 550); the round Poke Ball sign at 23.1 m, 4.09 m right of the eye's line (column 870), its middle 4.90 m up
  (row 470), 0.96 m across (40 px), on a bracket off the front and a stay to a post on the roof; the wall lamps either side
  of the door (columns 900 and 871); the green exit sign and the steel door on the side (column 937, 2.37 m).
What the painting does not show, built as such a building has it: the hall behind the glass (tiled floor, a red and white
counter with its machine and screen, shelves of goods, a bench, plants, ceiling lights) and a back room; on the cross
street two display windows; in the alley high windows, an AC unit, meters, downpipes; at the back a staff door under a
canopy, its light, a meter board, bins and crates; on the roof the parapet's coping, the membrane, two AC units on a frame,
vent stacks, a hatch, scuppers to the downpipes.
Colours: each surface's mean colour in assets/poster_settled.webp (SAMPLES), fitted channel by channel (FIT) so that the
painting's camera renders each surface at its sampled colour under the scene's evening light.
"""
import math
import os
import sys

import bmesh
import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402
import props as P  # noqa: E402

X0, YN, YF, XB = C.XR, 21.4, 26.1, 14.6        # the front's plane, the near (alley) and far (cross street) corners, the back
Z_BASE, Z_BAND0, Z_BAND1, Z_TOP, Z_ROOF = 0.55, 4.42, 4.87, 5.29, 4.95
Z_CEIL = 4.0                                    # the hall's ceiling
WALL = 0.25                                     # the walls' thickness (behind the cladding)
XP = 11.2                                       # the partition between the hall and the back room
DOOR = (22.5, 25.3, 3.10)                       # the glazed door: from, to (depth), its head
TRANSOM = (2.28, 2.45)
PANEL_T, GAP, COURSE = 0.05, 0.012, 0.51        # the cladding: its thickness, its joints, its courses
AWN = dict(y0=21.75, y1=25.4, z_wall=3.90, z_lip=3.30, out=0.90, valance=0.15)
BALL = dict(c=(4.09, 23.1, 4.90), r=0.48, half=0.13)
EXIT = (5.10, 5.95, 2.20)                       # the side's steel door: x from, to, its head
FAR_WINS = [(6.1, 7.7), (8.3, 9.9)]             # the cross street's display windows (x), 0.9 .. 2.8 m up
ALLEY_WINS = [(7.0, 8.2), (8.8, 10.0), (12.0, 13.2)]   # high windows in the alley (x), 2.7 .. 3.4 m up
BACK_DOOR = (22.2, 23.1, 2.15)                  # the staff door at the back (y), its head

# the painter's colours (sRGB means over each surface of poster_settled.webp)
SAMPLES = {
    'cladding': (58, 47, 75),        # the front over the awning (x 891..905, rows 488..498)
    'side': (35, 36, 59),            # the side, face on (x 910..925, rows 500..560): the same panels, in the alley's shade
    'band': (71, 20, 33),            # the red band on the side (x 910..935, rows 465..478)
    'coping': (37, 34, 67),          # the parapet over it (rows 446..456)
    'awning': (60, 19, 34),          # the awning (x 855..890, rows 522..535)
    'base': (17, 19, 29),            # the dark base (x 899..906, rows 650..660)
    'glass_lit': (113, 88, 95),      # the lit glass (x 877..887, rows 590..640)
    'ball_red': (203, 49, 72), 'ball_white': (149, 144, 185),
    'exit': (66, 168, 127),
}
# the colours the materials are given (SAMPLES fitted to this scene's light: measured on front.png, the ratio applied)
FIT = {
    'cladding': (145, 148, 205), 'band': (220, 25, 62), 'awning': (205, 55, 88), 'coping': (120, 115, 172),
    'base': (12, 16, 27),
}


def mats():
    return dict(
        clad=C.material('center_cladding', FIT['cladding'], rough=0.55, noise=0.08, scale=2.5, kind='paint', gain=1.0),
        core=C.material('center_wall_core', FIT['cladding'], rough=0.8, noise=0.1, kind='plaster', gain=1.0),
        plaster=C.material('center_back_plaster', (150, 148, 170), rough=0.85, noise=0.12, kind='plaster', gain=1.0),
        band=C.material('center_red_band', FIT['band'], rough=0.35, noise=0.05, kind='paint', gain=1.0, coat=0.4),
        coping=C.material('center_coping', FIT['coping'], rough=0.5, noise=0.08, kind='metal', metal=0.3, gain=1.0),
        base=C.material('center_base_stone', FIT['base'], rough=0.6, noise=0.25, scale=8, kind='concrete', gain=1.0),
        alu=C.material('center_frame_alu', (70, 72, 82), rough=0.3, metal=0.9, noise=0.03, kind='metal', gain=1.0),
        steel=C.material('center_steel', (130, 132, 145), rough=0.35, metal=0.9, noise=0.05, kind='metal', gain=1.0),
        roof=C.material('center_roof_membrane', (95, 98, 105), rough=0.85, noise=0.25, scale=3, kind='roof', gain=1.0),
        glass=C.glass('center_glass', (225, 228, 235), rough=0.02, ior=1.06),
        frost=C.material('center_frosted', (220, 220, 225), rough=0.4, transmission=1.0, ior=1.3, noise=0.0, gain=1.0),
    )


def build(col):
    M = mats()
    PM = P.mats()
    body(col, M)
    cladding(col, M)
    roof(col, M, PM)
    storefront(col, M)
    far_windows(col, M)
    alley(col, M, PM)
    back(col, M, PM)
    interior(col, M, PM)
    awning(col, M)
    ball_sign(col, M)
    lamps(col, M)


# ---------------------------------------------------------------- the shell
def body(col, M):
    """The walls (0.25 m behind the cladding), the roof slab, the partition, every opening cut through."""
    b = C.box('center_body', (X0 + PANEL_T, YN + PANEL_T, 0.0), (XB, YF - PANEL_T, Z_ROOF), M['core'], col, bevel=0)
    cuts = [((X0 + PANEL_T + WALL, YN + PANEL_T + WALL, 0.15), (XB - WALL, YF - PANEL_T - WALL, Z_CEIL + 0.3)),   # inside
            ((X0 - 0.2, DOOR[0], 0.15), (X0 + 0.6, DOOR[1], DOOR[2])),                                      # front door
            ((EXIT[0], YN - 0.2, 0.15), (EXIT[1], YN + 0.6, EXIT[2])),                                      # alley door
            ((XB - 0.6, BACK_DOOR[0], 0.15), (XB + 0.2, BACK_DOOR[1], BACK_DOOR[2]))]                         # back door
    cuts += [((x0, YF - 0.6, 0.9), (x1, YF + 0.2, 2.8)) for x0, x1 in FAR_WINS]
    cuts += [((x0, YN - 0.2, 2.7), (x1, YN + 0.6, 3.4)) for x0, x1 in ALLEY_WINS]
    cuts += [((XB - 0.6, 24.3, 1.4), (XB + 0.2, 25.3, 2.2))]                                               # back window
    for i, (a, bb) in enumerate(cuts):
        C.boolean(b, C.box('cut_%d' % i, a, bb, M['core'], col, bevel=0))
    C.bev(b, 0.012)
    # the partition between the hall and the back room, its door opening
    part = C.box('center_partition', (XP, YN + 0.3, 0.15), (XP + 0.15, YF - 0.3, Z_CEIL + 0.3), M['plaster'], col, bevel=0)
    C.boolean(part, C.box('cut_pdoor', (XP - 0.1, 24.6, 0.15), (XP + 0.3, 25.5, 2.2), M['core'], col, bevel=0))
    C.bev(part, 0.01)


def cladding(col, M):
    """Panels in courses of 0.51 m from the base up, real gaps between them, cut round every opening; the dark stone base
    round the foot; the red band and the parapet round the top."""
    rects = []

    def face(axis, plane, outward, splits, cuts):
        zs = [Z_BASE]
        while zs[-1] + COURSE < Z_BAND0 - 0.05:
            zs.append(zs[-1] + COURSE)
        zs.append(Z_BAND0)
        for i in range(len(zs) - 1):
            for j in range(len(splits) - 1):
                pieces = [(splits[j] + GAP / 2, splits[j + 1] - GAP / 2, zs[i] + GAP / 2, zs[i + 1] - GAP / 2)]
                for (c0, c1, d0, d1) in cuts:
                    nxt = []
                    for (p0, p1, q0, q1) in pieces:
                        if p1 <= c0 or p0 >= c1 or q1 <= d0 or q0 >= d1:
                            nxt.append((p0, p1, q0, q1)); continue
                        if p0 < c0: nxt.append((p0, c0, q0, q1))
                        if p1 > c1: nxt.append((c1, p1, q0, q1))
                        if q1 > d1: nxt.append((max(p0, c0), min(p1, c1), d1, q1))
                        if q0 < d0: nxt.append((max(p0, c0), min(p1, c1), q0, d0))
                    pieces = nxt
                for (p0, p1, q0, q1) in pieces:
                    if p1 - p0 < 0.03 or q1 - q0 < 0.03:
                        continue
                    t0, t1 = sorted((plane, plane - outward * PANEL_T))
                    if axis == 'y':
                        rects.append(((t0, p0, q0), (t1, p1, q1)))
                    else:
                        rects.append(((p0, t0, q0), (p1, t1, q1)))

    m = 0.06
    face('y', X0, -1, [YN, DOOR[0], (DOOR[0] + DOOR[1]) / 2, DOOR[1], YF],
         [(DOOR[0] - m, DOOR[1] + m, 0.0, DOOR[2] + m)])
    side = sorted(set([X0] + [X0 + 0.5 + 1.5 * k for k in range(7)] + [XB]))
    face('x', YN, -1, side, [(EXIT[0] - m, EXIT[1] + m, 0.0, EXIT[2] + m)] +
         [(a - m, b + m, 2.7 - m, 3.4 + m) for a, b in ALLEY_WINS])
    face('x', YF, 1, side, [(a - m, b + m, 0.9 - m, 2.8 + m) for a, b in FAR_WINS])
    C.boxes('center_cladding', rects, [M['clad']], col, bevel=0.006)
    # the back: plaster, a plinth
    C.box('center_back_plinth', (XB - 0.01, YN, 0.0), (XB + 0.03, YF, 0.45), M['base'], col)
    # the stone base round the foot, broken by the doors
    C.boxes('center_base', [
        ((X0 - 0.02, YN - 0.02, 0.0), (X0 + PANEL_T, DOOR[0] - m, Z_BASE)),
        ((X0 - 0.02, DOOR[1] + m, 0.0), (X0 + PANEL_T, YF + 0.02, Z_BASE)),
        ((X0 - 0.02, YN - 0.02, 0.0), (EXIT[0] - m, YN + PANEL_T, Z_BASE)),
        ((EXIT[1] + m, YN - 0.02, 0.0), (XB, YN + PANEL_T, Z_BASE)),
        ((X0 - 0.02, YF - PANEL_T, 0.0), (XB, YF + 0.02, Z_BASE)),
    ], [M['base']], col, bevel=0.012)
    # the base's coping: a thin lit edge on its top
    C.boxes('center_base_cap', [
        ((X0 - 0.035, YN - 0.035, Z_BASE - 0.03), (X0 + 0.0, DOOR[0] - m, Z_BASE)),
        ((X0 - 0.035, DOOR[1] + m, Z_BASE - 0.03), (X0 + 0.0, YF + 0.035, Z_BASE)),
    ], [M['coping']], col)
    # the red band and the parapet round the whole top, the coping on it
    C.box('center_band', (X0 - 0.06, YN - 0.06, Z_BAND0), (XB + 0.06, YF + 0.06, Z_BAND1), M['band'], col, bevel=0.01)
    C.box('center_band_trim_lo', (X0 - 0.075, YN - 0.075, Z_BAND0 - 0.03), (XB + 0.075, YF + 0.075, Z_BAND0),
          M['coping'], col, bevel=0.008)
    par = C.box('center_parapet', (X0 - 0.03, YN - 0.03, Z_BAND1), (XB + 0.03, YF + 0.03, Z_TOP - 0.06), M['coping'], col, bevel=0)
    C.boolean(par, C.box('cut_well', (X0 + 0.22, YN + 0.22, Z_ROOF), (XB - 0.22, YF - 0.22, 6.0), M['core'], col, bevel=0))
    C.bev(par, 0.01)
    cap = C.box('center_coping_cap', (X0 - 0.07, YN - 0.07, Z_TOP - 0.06), (XB + 0.07, YF + 0.07, Z_TOP), M['steel'], col, bevel=0)
    C.boolean(cap, C.box('cut_cap', (X0 + 0.18, YN + 0.18, Z_TOP - 0.2), (XB - 0.18, YF - 0.18, 6.0), M['core'], col, bevel=0))
    C.bev(cap, 0.008)


def roof(col, M, PM):
    """The roof: a membrane with its seams, scuppers through the parapet, two AC units on a steel frame, vent stacks, a
    hatch, the sign's post."""
    z = Z_ROOF
    C.box('center_roof_deck', (X0 + 0.2, YN + 0.2, z - 0.02), (XB - 0.2, YF - 0.2, z + 0.02), M['roof'], col)
    seams = []
    x = X0 + 1.2
    while x < XB - 0.4:
        seams.append(((x, YN + 0.22, z + 0.02), (x + 0.04, YF - 0.22, z + 0.035)))
        x += 1.0
    C.boxes('center_roof_seams', seams, [M['roof']], col)
    # an upstand round the well (the membrane turned up the parapet)
    C.boxes('center_roof_upstand', [
        ((X0 + 0.2, YN + 0.2, z), (XB - 0.2, YN + 0.26, z + 0.15)), ((X0 + 0.2, YF - 0.26, z), (XB - 0.2, YF - 0.2, z + 0.15)),
        ((X0 + 0.2, YN + 0.2, z), (X0 + 0.26, YF - 0.2, z + 0.15)), ((XB - 0.26, YN + 0.2, z), (XB - 0.2, YF - 0.2, z + 0.15))],
        [M['roof']], col)
    # scuppers: through the parapet to the downpipes (alley side at x 9.7 and 13.9; back at y 25.5)
    for (a, b) in [((9.6, YN - 0.12, z + 0.02), (9.8, YN + 0.3, z + 0.14)), ((13.8, YN - 0.12, z + 0.02), (14.0, YN + 0.3, z + 0.14)),
                   ((XB - 0.3, 25.4, z + 0.02), (XB + 0.12, 25.6, z + 0.14))]:
        C.box('center_scupper', a, b, M['steel'], col)
    # the AC units on a frame
    C.boxes('center_roof_frame', [((10.4, 22.2, z), (10.48, 25.4, z + 0.22)), ((11.4, 22.2, z), (11.48, 25.4, z + 0.22)),
                                  ((10.3, 22.2, z + 0.22), (11.6, 22.28, z + 0.28)), ((10.3, 25.3, z + 0.22), (11.6, 25.38, z + 0.28))],
            [M['steel']], col)
    P.ac_unit(col, 'center_roof_ac1', (10.4, 22.3, z + 0.28), '-x', w=0.95, h=0.75, d=0.34, stand='frame', M=PM)
    P.ac_unit(col, 'center_roof_ac2', (10.4, 23.8, z + 0.28), '-x', w=0.95, h=0.75, d=0.34, stand='frame', M=PM)
    # their pipes run along the roof in a covered duct to the wall
    C.box('center_roof_duct', (11.5, 22.6, z), (13.6, 22.78, z + 0.12), PM['unit'], col)
    for i, (x, y) in enumerate([(7.6, 24.9), (8.2, 25.2), (12.9, 25.0)]):
        P.vent_stack(col, 'center_vent_%d' % i, (x, y, z), h=0.55 + 0.15 * (i % 2), M=PM)
    P.roof_hatch(col, 'center_hatch', (12.7, 23.0, z), M=PM)
    # the Poke Ball's post (its stay comes up to it) on a base plate
    C.box('center_post_plate', (4.92, 23.0, z), (5.18, 23.2, z + 0.03), M['steel'], col)


def storefront(col, M):
    """The glazed door: an aluminium frame set 0.17 m into the wall, a dark transom, four leaves (the middle two slide, push
    bars and kick plates on them), a threshold, the reveal lined."""
    xg = X0 + 0.17
    y0, y1, top = DOOR[0], DOOR[1], DOOR[2]
    mull = [y0 + (y1 - y0) * k / 4 for k in range(5)]
    w = 0.055
    r = [((xg - 0.04, y0, 0.15), (xg + 0.04, y0 + w, top)), ((xg - 0.04, y1 - w, 0.15), (xg + 0.04, y1, top)),
         ((xg - 0.04, y0, top - w), (xg + 0.04, y1, top)), ((xg - 0.05, y0, 0.15), (xg + 0.05, y1, 0.26)),
         ((xg - 0.06, y0, TRANSOM[0]), (xg + 0.06, y1, TRANSOM[1]))]
    for mm in mull[1:-1]:
        r.append(((xg - 0.035, mm - 0.025, 0.15), (xg + 0.035, mm + 0.025, top)))
    for mm in (mull[1], mull[2], mull[3]):
        r.append(((xg - 0.07, mm - 0.04, 0.26), (xg - 0.03, mm + 0.04, TRANSOM[0])))
    C.boxes('center_door_frame', r, [M['alu']], col, bevel=0.006)
    # push bars and kick plates on the two sliding leaves
    for (ya, yb) in ((mull[1], mull[2]), (mull[2], mull[3])):
        C.box('center_kick_plate', (xg - 0.05, ya + 0.04, 0.27), (xg - 0.035, yb - 0.04, 0.5), M['steel'], col)
        yy = (ya + yb) / 2 + (0.18 if ya == mull[1] else -0.18)
        C.cylinder('center_door_handle', (xg - 0.12, yy, 0.85), (xg - 0.12, yy, 1.5), 0.014, M['steel'], col, seg=12)
        for zz in (0.9, 1.45):
            C.cylinder('center_handle_stem', (xg - 0.12, yy, zz), (xg - 0.04, yy, zz), 0.01, M['steel'], col, seg=8)
    C.boxes('center_door_glass', [((xg - 0.006, y0 + w, 0.26), (xg + 0.006, y1 - w, TRANSOM[0])),
                                  ((xg - 0.006, y0 + w, TRANSOM[1]), (xg + 0.006, y1 - w, top - w))], [M['glass']], col, bevel=0)
    # a vinyl strip across the glass at eye height (a safety band), a little white
    C.box('center_glass_band', (xg - 0.008, y0 + w, 1.15), (xg - 0.006, y1 - w, 1.2),
          C.material('center_vinyl', (230, 230, 235), rough=0.5, kind='plain', gain=1.0), col, bevel=0)
    C.boxes('center_door_reveal', [((X0, y0 - 0.06, 0.15), (xg - 0.04, y0, top + 0.06)),
                                   ((X0, y1, 0.15), (xg - 0.04, y1 + 0.06, top + 0.06)),
                                   ((X0, y0 - 0.06, top), (xg - 0.04, y1 + 0.06, top + 0.06))], [M['clad']], col)
    C.box('center_threshold', (X0 - 0.06, y0, 0.15), (xg + 0.06, y1, 0.175), M['alu'], col)
    C.box('center_doormat', (X0 - 0.75, y0 + 0.6, 0.15), (X0 - 0.1, y1 - 0.6, 0.165),
          C.material('center_mat', (60, 50, 55), rough=0.95, kind='fabric', gain=1.0), col)
    # a utility box low on the far corner (the painting's grey box by the left lamp)
    C.box('center_utility_box', (X0 - 0.22, 25.65, 0.15), (X0 - 0.02, 26.02, 0.95), M['plaster'], col)
    C.box('center_utility_door', (X0 - 0.225, 25.69, 0.2), (X0 - 0.22, 25.98, 0.9), M['alu'], col)


def window_unit(col, name, a, b, axis, M, glass=None, sill=True, mullion=None):
    """A window in an opening: an aluminium frame round it, a mullion, glass, and a sill outside. axis: the wall's outward
    normal ('-y', '+y', '+x'); a, b: the opening's corners."""
    (x0, y0, z0), (x1, y1, z1) = a, b
    g = glass or M['glass']
    w = 0.05
    if axis in ('-y', '+y'):
        yc = (y0 + y1) / 2
        r = [((x0, yc - 0.03, z0), (x0 + w, yc + 0.03, z1)), ((x1 - w, yc - 0.03, z0), (x1, yc + 0.03, z1)),
             ((x0, yc - 0.03, z0), (x1, yc + 0.03, z0 + w)), ((x0, yc - 0.03, z1 - w), (x1, yc + 0.03, z1))]
        if mullion:
            r.append(((mullion - w / 2, yc - 0.03, z0), (mullion + w / 2, yc + 0.03, z1)))
        C.boxes(name + '_frame', r, [M['alu']], col)
        C.box(name + '_glass', (x0 + w, yc - 0.005, z0 + w), (x1 - w, yc + 0.005, z1 - w), g, col, bevel=0)
        if sill:
            s = -1 if axis == '-y' else 1
            yo = y0 if axis == '-y' else y1
            C.box(name + '_sill', (x0 - 0.06, min(yo, yo + s * 0.09), z0 - 0.05), (x1 + 0.06, max(yo, yo + s * 0.09), z0),
                  M['steel'], col)
    else:
        xc = (x0 + x1) / 2
        r = [((xc - 0.03, y0, z0), (xc + 0.03, y0 + w, z1)), ((xc - 0.03, y1 - w, z0), (xc + 0.03, y1, z1)),
             ((xc - 0.03, y0, z0), (xc + 0.03, y1, z0 + w)), ((xc - 0.03, y0, z1 - w), (xc + 0.03, y1, z1))]
        C.boxes(name + '_frame', r, [M['alu']], col)
        C.box(name + '_glass', (xc - 0.005, y0 + w, z0 + w), (xc + 0.005, y1 - w, z1 - w), g, col, bevel=0)
        if sill:
            C.box(name + '_sill', (x1 - 0.01, y0 - 0.06, z0 - 0.05), (x1 + 0.08, y1 + 0.06, z0), M['steel'], col)


def far_windows(col, M):
    """The cross street's two display windows into the hall, and over them a round emblem on the wall (the sign's ball,
    flat, lit from a little lamp over it)."""
    for i, (x0, x1) in enumerate(FAR_WINS):
        window_unit(col, 'center_far_win_%d' % i, (x0, YF - 0.25, 0.9), (x1, YF - 0.05, 2.8), '+y', M,
                    mullion=(x0 + x1) / 2)
    ex, ez, r = 9.0 - 0.0, 3.6, 0.42
    red = bpy.data.materials.get('center_ball_red') or C.emissive('center_ball_red', (225, 45, 70), 1.7, base=(200, 40, 60))
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=48, radius1=r, radius2=r, depth=0.05)
    for f in bm.faces:
        f.material_index = 0 if f.calc_center_median().z > 0 else 1
    bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=__import__('mathutils').Matrix.Rotation(math.radians(90), 3, 'X'), verts=bm.verts)
    for f in bm.faces:
        f.material_index = 0 if f.calc_center_median().z > 0 else 1
    bmesh.ops.translate(bm, vec=(ex, YF + 0.03, ez), verts=bm.verts)
    C.mesh_object('center_emblem', bm, [C.material('center_emblem_red', (215, 40, 60), rough=0.35, kind='paint', gain=1.0),
                                         C.material('center_emblem_white', (235, 235, 240), rough=0.35, kind='paint', gain=1.0)],
                  col)
    dark = C.material('center_emblem_band', (30, 30, 45), rough=0.35, kind='plain', gain=1.0)
    C.box('center_emblem_band', (ex - r, YF + 0.05, ez - 0.035), (ex + r, YF + 0.065, ez + 0.035), dark, col, bevel=0)
    C.cylinder('center_emblem_ring', (ex, YF + 0.05, ez), (ex, YF + 0.075, ez), 0.14, dark, col, seg=40)
    C.cylinder('center_emblem_button', (ex, YF + 0.07, ez), (ex, YF + 0.085, ez), 0.09, bpy.data.materials['center_emblem_white'], col, seg=40)
    P.wall_light(col, 'center_emblem_light', (ex, YF, ez + 0.62), '+y', watts=8.0)


def alley(col, M, PM):
    """The side in the alley: the steel exit door and its sign, a bulkhead light, high frosted windows, an AC unit on its
    bracket, the electric and gas meters, two downpipes."""
    door = C.material('center_exit_door', (90, 95, 115), rough=0.45, metal=0.6, noise=0.1, kind='metal', gain=1.0)
    x0, x1, top = EXIT
    C.boxes('center_exit_frame', [((x0 - 0.04, YN + 0.08, 0.15), (x0 + 0.02, YN + 0.2, top + 0.04)),
                                  ((x1 - 0.02, YN + 0.08, 0.15), (x1 + 0.04, YN + 0.2, top + 0.04)),
                                  ((x0 - 0.04, YN + 0.08, top - 0.02), (x1 + 0.04, YN + 0.2, top + 0.04))], [M['steel']], col)
    C.box('center_exit_leaf', (x0 + 0.02, YN + 0.12, 0.17), (x1 - 0.02, YN + 0.15, top - 0.02), door, col)
    C.box('center_exit_kick', (x0 + 0.05, YN + 0.115, 0.19), (x1 - 0.05, YN + 0.12, 0.42), M['steel'], col)
    C.cylinder('center_exit_handle', (x1 - 0.12, YN + 0.12, 1.0), (x1 - 0.12, YN + 0.05, 1.0), 0.012, M['steel'], col, seg=8)
    C.box('center_exit_lever', (x1 - 0.26, YN + 0.04, 0.99), (x1 - 0.1, YN + 0.06, 1.015), M['steel'], col)
    C.box('center_exit_closer', (x0 + 0.1, YN + 0.08, top - 0.18), (x0 + 0.42, YN + 0.12, top - 0.1), M['alu'], col)
    C.box('center_exit_step', (x0 - 0.1, YN - 0.3, 0.0), (x1 + 0.1, YN + 0.12, 0.17), M['base'], col)
    sign = C.emissive('center_exit_sign', (70, 230, 150), 6.0, base=(40, 160, 100))
    C.box('center_exit_box', (5.14, YN - 0.08, 2.30), (5.44, YN, 2.44), M['steel'], col)
    C.box('center_exit_face', (5.155, YN - 0.085, 2.315), (5.425, YN - 0.08, 2.425), sign, col, bevel=0)
    C.point_light('center_exit_light', (5.29, YN - 0.3, 2.37), 2.0, (80, 255, 160), col, radius=0.1)
    # (a running man on the sign: a little white figure)
    fig = C.emissive('center_exit_fig', (235, 255, 240), 6.0)
    C.box('center_exit_fig_body', (5.22, YN - 0.088, 2.34), (5.245, YN - 0.085, 2.395), fig, col, bevel=0)
    C.box('center_exit_fig_door', (5.36, YN - 0.088, 2.33), (5.40, YN - 0.085, 2.41), fig, col, bevel=0)
    P.wall_light(col, 'center_alley_light', (6.4, YN, 2.6), '-y', M=PM, watts=6.0)
    for i, (a, b) in enumerate(ALLEY_WINS):
        window_unit(col, 'center_alley_win_%d' % i, (a, YN + 0.05, 2.7), (b, YN + 0.25, 3.4), '-y', M, glass=M['frost'])
    P.ac_unit(col, 'center_alley_ac', (12.0, YN, 1.4), '-y', stand='wall', M=PM)
    P.meter(col, 'center_meter_e', (10.7, YN, 1.3), '-y', M=PM)
    P.meter(col, 'center_meter_g', (11.15, YN, 1.1), '-y', M=PM, kind='gas')
    P.downpipe(col, 'center_dp_alley1', 9.7, YN - 0.12, Z_BAND0 - 0.05, 0.0, '-y', M=PM)
    P.downpipe(col, 'center_dp_alley2', 13.9, YN - 0.12, Z_BAND0 - 0.05, 0.0, '-y', M=PM)


def back(col, M, PM):
    """The back: the staff door under a little canopy, its light, a frosted window, the meter board, a downpipe, bins and
    crates against the wall."""
    y0, y1, top = BACK_DOOR
    door = C.material('center_back_door', (150, 150, 160), rough=0.5, metal=0.4, kind='metal', gain=1.0)
    C.boxes('center_back_frame', [((XB - 0.2, y0 - 0.04, 0.15), (XB - 0.08, y0 + 0.02, top + 0.04)),
                                  ((XB - 0.2, y1 - 0.02, 0.15), (XB - 0.08, y1 + 0.04, top + 0.04)),
                                  ((XB - 0.2, y0 - 0.04, top - 0.02), (XB - 0.08, y1 + 0.04, top + 0.04))], [M['steel']], col)
    C.box('center_back_leaf', (XB - 0.16, y0 + 0.02, 0.17), (XB - 0.13, y1 - 0.02, top - 0.02), door, col)
    C.cylinder('center_back_knob', (XB - 0.13, y1 - 0.12, 1.0), (XB - 0.06, y1 - 0.12, 1.0), 0.025, M['steel'], col, seg=12)
    C.box('center_back_step', (XB - 0.1, y0 - 0.2, 0.0), (XB + 0.45, y1 + 0.2, 0.17), M['base'], col)
    # the canopy: a steel plate on two brackets
    C.box('center_back_canopy', (XB, y0 - 0.3, top + 0.25), (XB + 0.7, y1 + 0.3, top + 0.3), M['steel'], col)
    for yy in (y0 - 0.25, y1 + 0.2):
        C.cylinder('center_back_canopy_tie', (XB, yy + 0.025, top + 0.75), (XB + 0.68, yy + 0.025, top + 0.3), 0.01,
                   M['steel'], col, seg=8)
    P.wall_light(col, 'center_back_light', (XB, (y0 + y1) / 2, top + 0.12), '+x', M=PM, watts=10.0)
    window_unit(col, 'center_back_win', (XB - 0.25, 24.3, 1.4), (XB - 0.05, 25.3, 2.2), '+x', M, glass=M['frost'])
    # the meter board, its conduits
    C.box('center_back_board', (XB, 23.5, 1.0), (XB + 0.18, 24.0, 1.8), PM['unit'], col)
    C.box('center_back_board_door', (XB + 0.18, 23.53, 1.03), (XB + 0.185, 23.97, 1.77), M['alu'], col, bevel=0)
    C.cylinder('center_back_conduit', (XB + 0.08, 23.75, 1.8), (XB + 0.08, 23.75, Z_BAND0 - 0.05), 0.025, PM['pipe'], col, seg=10)
    P.downpipe(col, 'center_dp_back', XB + 0.12, 25.5, Z_BAND0 - 0.05, 0.0, '+x', M=PM)
    P.bin_(col, 'center_bin1', (XB + 0.5, 24.0 - 0.4, 0.0), '+x', M=PM)
    P.bin_(col, 'center_bin2', (XB + 0.5, 24.75 - 0.4, 0.0), '+x', M=PM,
           mat=C.material('prop_bin_green', (60, 110, 70), rough=0.5, kind='paint', gain=1.0))
    P.crate(col, 'center_crate1', (XB + 0.1, 25.55, 0.0), M=PM)
    P.crate(col, 'center_crate2', (XB + 0.1, 25.55, 0.3), M=PM)
    P.crate(col, 'center_crate3', (XB + 0.65, 25.6, 0.0), M=PM,
            mat=C.material('prop_crate_y', (200, 170, 60), rough=0.5, kind='paint', gain=1.0))


# ---------------------------------------------------------------- inside
def interior(col, M, PM):
    """The hall: tiled floor, cream walls over a red dado, ceiling panels and downlights; the counter (red, its white top),
    the machine with its six wells and its screen behind; shelves of goods, a bench with cushions, plants, a screen and a
    poster by the door. The back room: shelving, boxes, a desk, a lamp."""
    xi0, yi0, yi1 = X0 + PANEL_T + WALL, YN + PANEL_T + WALL, YF - PANEL_T - WALL
    floor = C.material('center_floor_tiles', (225, 215, 200), rough=0.25, kind='tile', tile=0.4, gain=1.0, noise=0.05)
    wall = C.material('center_inner_wall', (235, 225, 210), rough=0.8, kind='plaster', gain=1.0, noise=0.05)
    dado = C.material('center_dado', (200, 45, 60), rough=0.45, kind='paint', gain=1.0)
    red = C.material('center_counter_red', (205, 40, 55), rough=0.35, kind='paint', gain=1.0, coat=0.3)
    white = C.material('center_counter_white', (240, 238, 232), rough=0.3, kind='paint', gain=1.0)
    ceil = C.material('center_ceiling', (235, 232, 228), rough=0.85, kind='plaster', gain=1.0)
    panel = C.emissive('center_ceiling_light', (255, 236, 215), 7.0)
    C.box('center_floor', (xi0, yi0, 0.13), (XB - WALL, yi1, 0.16), floor, col, bevel=0)
    C.box('center_ceiling', (xi0, yi0, Z_CEIL), (XB - WALL, yi1, Z_CEIL + 0.04), ceil, col, bevel=0)
    # the walls' inner skins: cream over a red dado 0.9 m high, a white rail on it; open where the doors and windows are
    t = 0.02
    alley_cuts = [(EXIT[0], EXIT[1], 0.0, EXIT[2])] + [(a_, b_, 2.7, 3.4) for a_, b_ in ALLEY_WINS]
    far_cuts = [(a_, b_, 0.9, 2.8) for a_, b_ in FAR_WINS]
    part_cuts = [(24.6, 25.5, 0.0, 2.2)]
    front_cuts = [(DOOR[0], DOOR[1], 0.0, DOOR[2])]
    for nm, (lo, hi, mat) in {'skin': (0.94, Z_CEIL, wall), 'dado': (0.16, 0.9, dado), 'rail': (0.9, 0.94, white)}.items():
        d = 2 * t if nm == 'dado' else (0.05 if nm == 'rail' else t)
        r = (C.wall_rects('x', yi0, yi0 + d, (xi0, XP, lo, hi), alley_cuts) +
             C.wall_rects('x', yi1 - d, yi1, (xi0, XP, lo, hi), far_cuts) +
             C.wall_rects('y', XP - d, XP, (yi0, yi1, lo, hi), part_cuts) +
             C.wall_rects('y', xi0, xi0 + d, (yi0, yi1, lo, hi), front_cuts))
        C.boxes('center_inner_' + nm, r, [mat], col, bevel=0 if nm != 'rail' else None)
    # ceiling: light panels in a grid and downlights near the door
    for y in (22.2, 23.6, 25.0):
        for x in (5.6, 7.4, 9.2):
            C.box('center_ceiling_panel', (x, y - 0.3, Z_CEIL - 0.03), (x + 1.2, y + 0.3, Z_CEIL), panel, col, bevel=0.005)
    C.area_light('center_hall_light_a', (6.5, 23.75, Z_CEIL - 0.08), 2.5, 600.0, (255, 214, 185), col, size_y=3.0)
    C.area_light('center_hall_light_b', (9.4, 23.75, Z_CEIL - 0.08), 2.5, 500.0, (255, 214, 185), col, size_y=3.0)
    C.point_light('center_door_glow', (5.3, 23.9, 2.2), 450.0, (255, 190, 160), col, radius=0.3)
    # the counter: parallel to the front, open at both ends, its top overhanging, a white band, a kick recess
    cx0, cx1, cy0, cy1 = 8.4, 9.1, 22.4, 25.0
    C.box('center_counter_body', (cx0 + 0.05, cy0, 0.22), (cx1, cy1, 1.0), red, col)
    C.box('center_counter_kick', (cx0 + 0.12, cy0 + 0.05, 0.15), (cx1 - 0.05, cy1 - 0.05, 0.22),
          C.material('center_kick', (40, 35, 40), rough=0.6, gain=1.0), col)
    C.box('center_counter_band', (cx0 + 0.04, cy0 - 0.005, 0.72), (cx0 + 0.06, cy1 + 0.005, 0.8), white, col)
    C.box('center_counter_top', (cx0 - 0.06, cy0 - 0.06, 1.0), (cx1 + 0.04, cy1 + 0.06, 1.06), white, col, bevel=0.012)
    # the machine on it: a white base with six round wells, a curved red hood behind them
    mx, my = cx0 + 0.3, 24.0
    C.box('center_machine_base', (mx - 0.22, my - 0.3, 1.06), (mx + 0.22, my + 0.3, 1.16), white, col, bevel=0.02)
    for i in range(6):
        wy = my - 0.2 + (i % 3) * 0.2; wx = mx - 0.08 + (i // 3) * 0.16
        C.cylinder('center_machine_well', (wx, wy, 1.14), (wx, wy, 1.17), 0.06,
                   C.material('center_well', (60, 60, 70), rough=0.3, metal=0.5, gain=1.0), col, seg=20)
        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=10, radius=0.045)
        for f in bm.faces:
            f.material_index = 0 if f.calc_center_median().z > 0 else 1
        bmesh.ops.translate(bm, vec=(wx, wy, 1.19), verts=bm.verts)
        C.mesh_object('center_machine_ball', bm, [C.material('center_mini_red', (220, 40, 50), rough=0.3, gain=1.0),
                                                   C.material('center_mini_white', (240, 240, 240), rough=0.3, gain=1.0)],
                      col, smooth=True)
    C.box('center_machine_hood', (mx + 0.16, my - 0.32, 1.06), (mx + 0.26, my + 0.32, 1.55), red, col, bevel=0.03)
    C.box('center_machine_screen', (mx + 0.155, my - 0.22, 1.25), (mx + 0.16, my + 0.22, 1.48),
          C.emissive('center_machine_glow', (140, 220, 255), 3.0), col, bevel=0)
    # a monitor and a bell along the counter
    C.box('center_monitor', (cx0 + 0.25, 22.8, 1.2), (cx0 + 0.29, 23.3, 1.52), PM['dark'], col)
    C.box('center_monitor_glow', (cx0 + 0.245, 22.83, 1.23), (cx0 + 0.25, 23.27, 1.49),
          C.emissive('center_monitor_screen', (170, 200, 255), 2.0), col, bevel=0)
    C.box('center_monitor_stand', (cx0 + 0.26, 23.0, 1.06), (cx0 + 0.32, 23.1, 1.2), PM['dark'], col)
    C.cylinder('center_bell', (cx0 + 0.1, 24.7, 1.06), (cx0 + 0.1, 24.7, 1.1), 0.04, PM['steel'], col, seg=16)
    # behind the counter, on the partition: a long shelf of goods and a red banner panel
    C.box('center_back_panel', (XP - 0.06, 22.3, 1.3), (XP - 0.04, 25.2, 3.4), red, col)
    C.box('center_back_panel_ball', (XP - 0.065, 23.45, 2.6), (XP - 0.06, 24.05, 3.2), white, col)
    goods(col, 'center_goods_back', (XP - 0.4, 22.3), (XP - 0.06, 24.4), [0.25, 0.9], white)
    # shelves of goods along the far wall and the alley wall
    goods(col, 'center_goods_far', (5.9, yi1 - 0.45), (10.8, yi1 - 0.02), [0.2, 0.75, 1.3, 1.85], white, between=FAR_WINS)
    goods(col, 'center_goods_alley', (6.3, yi0 + 0.02), (8.0, yi0 + 0.45), [0.2, 0.75, 1.3, 1.85], white)
    # the bench by the alley wall near the door, its cushions, two plants
    P.bench(col, 'center_bench', (8.15, yi0 + 0.35, 0.15), length=1.6, facing='+y', M=PM,
            cushion=C.material('center_cushion', (210, 60, 70), rough=0.9, kind='fabric', gain=1.0))
    P.plant(col, 'center_plant1', (5.45, 25.45, 0.15), s=1.1, M=PM)
    P.plant(col, 'center_plant2', (10.6, 25.3, 0.15), s=1.2, M=PM)
    # a screen hung just behind the glass (the painting's blue light in the door) and a poster under it
    screen = C.emissive('center_screen', (120, 190, 255), 5.0, base=(20, 30, 50))
    C.box('center_screen_case', (4.88, 24.92, 1.60), (4.94, 25.24, 1.90), M['alu'], col)
    C.box('center_screen', (4.875, 24.95, 1.63), (4.88, 25.21, 1.87), screen, col, bevel=0)
    C.cylinder('center_screen_rod', (4.91, 25.08, 1.90), (4.91, 25.08, Z_CEIL), 0.008, M['alu'], col, seg=6)
    C.box('center_board', (4.92, 24.45, 0.25), (4.96, 24.95, 1.20), white, col)
    C.box('center_board_print', (4.915, 24.55, 0.70), (4.92, 24.85, 1.05),
          C.material('center_poster_print', (60, 160, 90), rough=0.6, kind='plain', gain=1.0), col, bevel=0)
    # a rug in the middle
    C.box('center_rug', (6.0, 22.6, 0.16), (7.8, 24.9, 0.175), C.material('center_rug', (170, 60, 70), rough=0.95,
          kind='fabric', gain=1.0), col, bevel=0.005)
    # the back room: shelving, boxes, a desk with a lamp, a ceiling lamp
    for i in range(3):
        z = 0.3 + i * 0.6
        C.box('center_store_shelf', (XB - 0.7, YN + 0.4, z), (XB - WALL - 0.02, 23.6, z + 0.04), PM['steel'], col)
        for k in range(4):
            y = YN + 0.5 + k * 0.5
            C.box('center_store_box', (XB - 0.65, y, z + 0.04), (XB - 0.3, y + 0.4, z + 0.32 + 0.05 * (k % 2)),
                  C.material('center_cardboard', (170, 130, 85), rough=0.8, kind='paint', gain=1.0), col)
    C.box('center_desk', (12.0, 24.4, 0.75), (13.2, 25.4, 0.79), PM['wood'], col)
    for (x, y) in ((12.05, 24.45), (13.1, 24.45), (12.05, 25.3), (13.1, 25.3)):
        C.box('center_desk_leg', (x, y, 0.15), (x + 0.05, y + 0.05, 0.75), PM['steel'], col)
    C.area_light('center_store_light', (12.8, 23.7, Z_CEIL - 0.05), 1.2, 120.0, (255, 235, 215), col)
    C.box('center_store_lamp', (12.4, 23.4, Z_CEIL - 0.04), (13.2, 24.0, Z_CEIL), panel, col)


def goods(col, name, a, b, levels, mat, between=None):
    """A shelf unit from a to b (in plan) with boards at the given heights and colourful goods on each: boxes, plush balls,
    tins."""
    import random
    rnd = random.Random(hash(name) & 0xffff)
    (x0, y0), (x1, y1) = a, b
    palette = [(220, 60, 70), (240, 200, 60), (80, 150, 220), (240, 240, 235), (120, 200, 120), (240, 140, 60),
               (180, 110, 200)]
    gm = [C.material('center_good_%d' % i, c, rough=0.45, kind='paint', gain=1.0, noise=0.05) for i, c in enumerate(palette)]
    ub = C.material('center_shelf_wood', (200, 170, 130), rough=0.6, kind='wood', gain=1.0, grain_axis='Y')
    along_x = (x1 - x0) > (y1 - y0)
    spans = [(x0, x1)] if not between or not along_x else []
    if between and along_x:
        cur = x0
        for (w0, w1) in between:
            spans.append((cur, w0 - 0.05)); cur = w1 + 0.05
        spans.append((cur, x1))
    for (s0, s1) in spans if along_x else [(y0, y1)]:
        if s1 - s0 < 0.3:
            continue
        top = levels[-1] + 0.45
        if along_x:
            C.boxes(name + '_unit', [((s0, y0, 0.15), (s0 + 0.03, y1, top)), ((s1 - 0.03, y0, 0.15), (s1, y1, top))] +
                    [((s0, y0, z), (s1, y1, z + 0.03)) for z in levels + [top - 0.03]], [ub], col)
        else:
            C.boxes(name + '_unit', [((x0, s0, 0.15), (x1, s0 + 0.03, top)), ((x0, s1 - 0.03, 0.15), (x1, s1, top))] +
                    [((x0, s0, z), (x1, s1, z + 0.03)) for z in levels + [top - 0.03]], [ub], col)
        for z in levels:
            p = s0 + 0.06
            while p < s1 - 0.12:
                w = rnd.uniform(0.08, 0.2); h = rnd.uniform(0.1, 0.3)
                if p + w > s1 - 0.05:
                    break
                m = gm[rnd.randrange(len(gm))]
                if rnd.random() < 0.25:
                    r = min(w, h) / 2
                    c = (p + r, (y0 + y1) / 2, z + 0.03 + r) if along_x else ((x0 + x1) / 2, p + r, z + 0.03 + r)
                    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=14, v_segments=8, radius=r)
                    bmesh.ops.translate(bm, vec=c, verts=bm.verts)
                    C.mesh_object(name + '_plush', bm, [m], col, smooth=True)
                    p += 2 * r + 0.03
                else:
                    d0, d1 = (y0 + 0.05, y1 - 0.05) if along_x else (x0 + 0.05, x1 - 0.05)
                    if along_x:
                        C.box(name + '_item', (p, d0, z + 0.03), (p + w, d1, z + 0.03 + h), m, col)
                    else:
                        C.box(name + '_item', (d0, p, z + 0.03), (d1, p + w, z + 0.03 + h), m, col)
                    p += w + 0.02


# ---------------------------------------------------------------- the street's details
def awning(col, M):
    """The red awning: a quarter-round of canvas from the wall out to its lip, soft folds, a scalloped valance, closed ends,
    a steel frame under it and two downlights lighting the door."""
    a = AWN
    cloth = C.material('center_awning', FIT['awning'], rough=0.85, noise=0.12, scale=6, kind='fabric', gain=1.0)
    ny, nt = 96, 18
    bm = bmesh.new()
    grid = []
    prof = []
    for k in range(nt + 1):
        t = k / nt * (math.pi / 2)
        prof.append((X0 - a['out'] * math.sin(t), a['z_lip'] + (a['z_wall'] - a['z_lip']) * math.cos(t), math.sin(t)))
    prof.append((X0 - a['out'], a['z_lip'] - a['valance'], 1.0))
    for i in range(ny + 1):
        y = a['y0'] + (a['y1'] - a['y0']) * i / ny
        row = []
        for k, (x, z, s) in enumerate(prof):
            fold = 0.018 * math.sin(2 * math.pi * (y - a['y0']) / 0.46) * s
            zz = z
            if k == len(prof) - 1:          # the valance's scallops
                ph = ((y - a['y0']) / 0.3) % 1.0
                zz = z + 0.05 * (1 - math.sin(math.pi * ph))
            row.append(bm.verts.new((x - fold, y, zz)))
        grid.append(row)
    for i in range(ny):
        for k in range(len(prof) - 1):
            bm.faces.new([grid[i][k], grid[i + 1][k], grid[i + 1][k + 1], grid[i][k + 1]])
    for i, sgn in ((0, -1), (ny, 1)):
        y = a['y0'] + (a['y1'] - a['y0']) * i / ny
        hub = bm.verts.new((X0, y, a['z_lip'] - a['valance']))
        ring = grid[i]
        for k in range(len(prof) - 1):
            bm.faces.new([hub, ring[k], ring[k + 1]] if sgn > 0 else [hub, ring[k + 1], ring[k]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ob = C.mesh_object('center_awning', bm, [cloth], col, smooth=True)
    sol = ob.modifiers.new('solid', 'SOLIDIFY'); sol.thickness = 0.02; sol.offset = 0
    # a white piping along the lip
    C.cylinder('center_awning_piping', (X0 - a['out'] - 0.005, a['y0'], a['z_lip'] + 0.005),
               (X0 - a['out'] - 0.005, a['y1'], a['z_lip'] + 0.005), 0.012,
               C.material('center_piping', (230, 225, 225), rough=0.7, kind='fabric', gain=1.0), col, seg=10)
    circle = [(0.012 * math.cos(u * math.pi / 4), 0.012 * math.sin(u * math.pi / 4)) for u in range(8)]
    for y in (a['y0'] + 0.05, (a['y0'] + a['y1']) / 2, a['y1'] - 0.05):
        pts = []
        for k in range(9):
            t = k / 8 * (math.pi / 2)
            pts.append((X0 - (a['out'] - 0.03) * math.sin(t), y, a['z_lip'] - 0.02 + (a['z_wall'] - a['z_lip'] - 0.03) * math.cos(t)))
        C.sweep('center_awning_rib', circle, pts, M['steel'], col)
        C.box('center_awning_mount', (X0 - 0.02, y - 0.05, a['z_wall'] - 0.08), (X0, y + 0.05, a['z_wall'] + 0.02), M['steel'], col)
    C.cylinder('center_awning_rail', (X0 - a['out'] + 0.03, a['y0'], a['z_lip'] - 0.02),
               (X0 - a['out'] + 0.03, a['y1'], a['z_lip'] - 0.02), 0.015, M['steel'], col, seg=10)
    lamp = C.emissive('center_downlight', (255, 220, 190), 12.0)
    for y in (22.9, 24.9):
        C.cylinder('center_downlight', (X0 - 0.35, y, a['z_lip'] + 0.12), (X0 - 0.35, y, a['z_lip'] + 0.09), 0.05, lamp, col)
        C.point_light('center_awning_light', (X0 - 0.35, y, a['z_lip'] + 0.05), 30.0, (255, 200, 160), col, radius=0.05)


def ball_sign(col, M):
    """The round sign: a lens-shaped Poke Ball, its red top and white bottom lit from within, the dark band round its
    middle, its button lit; on a bracket off the front and a stay to a post on the roof."""
    b = BALL
    cx, cy, cz = b['c']; r = b['r']
    red = C.emissive('center_ball_red', (225, 45, 70), 1.7, base=(200, 40, 60))
    white = C.emissive('center_ball_white', (140, 150, 230), 0.75, base=(200, 200, 230))
    dark = C.material('center_ball_band', (30, 30, 45), rough=0.35, metal=0.3, kind='plain', gain=1.0)
    btn = C.emissive('center_ball_button', (150, 185, 255), 1.3)
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=48, v_segments=32, radius=r)
    for v in bm.verts:
        v.co.y *= b['half'] / r
    for f in bm.faces:
        f.material_index = 0 if f.calc_center_median().z > 0 else 1
    bmesh.ops.translate(bm, vec=(cx, cy, cz), verts=bm.verts)
    C.mesh_object('center_ball', bm, [red, white], col, smooth=True)
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=48, v_segments=64, radius=r * 1.012)
    for v in bm.verts:
        v.co.y *= b['half'] / r
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if abs(f.calc_center_median().z) > 0.05], context='FACES')
    bmesh.ops.translate(bm, vec=(cx, cy, cz), verts=bm.verts)
    band = C.mesh_object('center_ball_band', bm, [dark], col, smooth=True)
    sol = band.modifiers.new('solid', 'SOLIDIFY'); sol.thickness = 0.01
    C.cylinder('center_ball_ring', (cx, cy - b['half'] - 0.02, cz), (cx, cy + b['half'] + 0.02, cz), 0.23, dark, col, seg=48)
    C.cylinder('center_ball_button', (cx, cy - b['half'] - 0.045, cz), (cx, cy + b['half'] + 0.045, cz), 0.16, btn, col, seg=48)
    P.torus(col, 'center_ball_button_rim', (cx, cy - b['half'] - 0.045, cz), (0, 1, 0), 0.16, 0.012, M['steel'])
    P.torus(col, 'center_ball_button_rim2', (cx, cy + b['half'] + 0.045, cz), (0, 1, 0), 0.16, 0.012, M['steel'])
    C.box('center_ball_plate', (X0 - 0.03, cy - 0.12, cz - 0.12), (X0, cy + 0.12, cz + 0.12), M['steel'], col)
    for dz in (-0.08, 0.08):
        C.cylinder('center_ball_plate_bolt', (X0 - 0.04, cy - 0.08, cz + dz), (X0 - 0.03, cy - 0.08, cz + dz), 0.012, M['steel'], col, seg=8)
        C.cylinder('center_ball_plate_bolt', (X0 - 0.04, cy + 0.08, cz + dz), (X0 - 0.03, cy + 0.08, cz + dz), 0.012, M['steel'], col, seg=8)
    C.cylinder('center_ball_arm', (X0 - 0.01, cy, cz), (cx + r - 0.02, cy, cz), 0.03, M['steel'], col, seg=12)
    top = (cx + r * 0.62, cy, cz + r * 0.78)
    post = (5.05, cy + 0.0, Z_TOP + 0.32)
    C.cylinder('center_ball_post', (5.05, cy + 0.0, Z_ROOF), post, 0.035, M['steel'], col, seg=12)
    C.cylinder('center_ball_post_cap', post, (5.05, cy, post[2] + 0.03), 0.045, M['steel'], col, seg=12)
    C.cylinder('center_ball_stay', top, post, 0.022, M['steel'], col, seg=10)
    C.cylinder('center_ball_cable', (cx + r * 0.7, cy + 0.05, cz + r * 0.6), (X0 - 0.01, cy + 0.05, cz + 0.25), 0.008,
               C.material('center_cable', (20, 20, 25), rough=0.6, kind='plain', gain=1.0), col, seg=6)
    C.point_light('center_ball_glow', (cx, cy - 0.5, cz), 8.0, (255, 150, 160), col, radius=0.3)


def lamps(col, M):
    """The two wall lamps either side of the door: a plate, a short arm, a little shade with a lit glass."""
    glow = C.emissive('center_lamp_glass', (255, 230, 200), 10.0)
    shade = C.material('center_lamp_shade', (40, 40, 48), rough=0.4, metal=0.8, kind='metal', gain=1.0)
    for y, z in ((22.03, 2.65), (25.95, 2.68)):
        C.box('center_lamp_plate', (X0 - 0.02, y - 0.06, z + 0.02), (X0, y + 0.06, z + 0.22), shade, col)
        C.cylinder('center_lamp_arm', (X0 - 0.02, y, z + 0.12), (X0 - 0.14, y, z + 0.12), 0.012, shade, col, seg=8)
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=True, segments=20, radius1=0.08, radius2=0.035, depth=0.09)
        bmesh.ops.translate(bm, vec=(X0 - 0.16, y, z + 0.1), verts=bm.verts)
        C.mesh_object('center_lamp_shade', bm, [shade], col, smooth=True)
        C.cylinder('center_lamp_bulb', (X0 - 0.16, y, z + 0.05), (X0 - 0.16, y, z + 0.02), 0.06, glow, col, seg=16)
        C.point_light('center_lamp_light', (X0 - 0.16, y, z - 0.02), 18.0, (255, 210, 170), col, radius=0.04)


VIEW = dict(pivot=(9.4, 23.75, 2.4), radius=13.5, height=5.5, lens=24,
            close=((2.3, 19.6, 2.6), (4.6, 23.4, 3.3), 30),           # the door, the awning and the sign from the sidewalk
            back=((20.5, 18.5, 3.2), (13.0, 24.5, 2.2), 26))          # the back, from the far side of the block

if __name__ == '__main__':
    C.main(build, 'center', VIEW, crop=(820, 420, 960, 680))
