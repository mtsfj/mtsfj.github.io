"""Ichiraku (一楽ラーメン), the ramen shop on the street's right side: the whole building in 3D.

    blender -b --factory-startup -P tools/world/ichiraku.py -- [--render DIR [--quick | --stills]]
        builds it in a scene with the painting's camera and the evening, writes assets/world_parts/ichiraku.glb;
        with --render: DIR/front.png (the painting's camera), compare.png (its crop beside the painting's, x2),
        close.png (the door bay), back.png (its back), left.png, right.png, roof.png, inside.png, orbit.mp4 (10 s,
        300 degrees round it); --quick: low samples, no orbit (the previews of the review loop); --stills: no orbit

build(collection) makes the whole building, a one-storey shop (the tall building stands on its roof):
- its front as painted: vertical cedar boards with gaps on a concrete plinth, the door bay set back (posts, head
  beam, two sliding doors: frames, glass, slatted lower panels, pulls, kick plates), the stone step, the lit lattice
  transom (slats over washi), the noren on its rod and brackets (three folded cloth panels, 一 and 楽), the sign
  (a dark box with a trim, its mounting brackets, the bowl-and-chopsticks logo, 一楽ラーメン in neon tubes), the two
  wall lanterns (plate, curved arm, hood, glass bell, bulb);
- its party walls (plaster over the concrete; it is shut in by the arcade's hall and by C): toward the arcade a wall
  slanting along the arcade door's sight line (the painting sees the arcade's cabinets through that door, behind
  Ichiraku), two downpipes, a conduit, a vent;
- its roof (membrane, parapets and metal coping all round, the drain, the kitchen's exhaust stack and its rain cap,
  the air conditioner's outdoor unit on its stand, the gas water heater, a vent stack, the hatch);
- its interior: tiled floor, wainscot and plaster walls, a boarded ceiling, the counter along the front (four
  stools), the kitchen behind it (stove, stock pots, noodle boiler, extractor hood and duct, fridge, shelves of
  bowls), menu plaques, pendant lamps, its warm light.

Where: the front on X = 4.62 (zombie_sol.XR) from column 1115 (10.68 m; C's door ends there) to 1266 (7.83 m; the
arcade's plain wall begins); 2 m deep (to X 6.62), its side toward the arcade slanting (X = 0.68 D); the
door bay between columns 1153 and 1235, the sign's face on the painted corners (1113, 381) (1247, 333) (1237, 402)
(1113, 433), the noren on rows 505..592, the lanterns at (1131, 509) and (1241, 480). Colours: each surface's mean
colour in the painting.
"""
import math
import os
import sys

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import right_common as rc                                                    # noqa: E402
from right_common import XR, TR, on_x, d_of_col, sample, pbr, glass_mat, emit_mat  # noqa: E402
from mathutils import Vector                                                 # noqa: E402

PREFIX = 'ichiraku_'
D_FAR, D_NEAR = d_of_col(1115), d_of_col(1266)     # 10.68, 7.83
X_BACK = XR + 2.0                                   # 6.62
SLANT = 0.68                                        # the party wall toward the arcade: X = 0.68 D
X_SL, D_SL = SLANT * d_of_col(1266), X_BACK / SLANT   # (5.32, 7.83) .. (6.62, 9.74)
TOP = 4.05                                          # the storey (its roof slab on it)
WALL = 0.18
XI = XR + WALL                                      # the front's inner face
FLOOR = TR + 0.05
CEIL = 2.9
BAY = (d_of_col(1235), d_of_col(1153))              # the door bay: 8.29 .. 9.79 m
BAY_TOP = 2.66                                      # under the lit lattice
LAT_TOP = 3.02
XD = XR + 0.17                                      # the doors' plane, in the bay


def build(coll):
    P = rc.Part(PREFIX, coll)
    # ---- materials (colours from the painting; procedural)
    cedar = pbr('ichiraku_cedar', sample((1238, 530, 1262, 700), 1.15), 'wood', grime=0.5)
    cedar_lit = pbr('ichiraku_cedar_door', sample((1226, 600, 1234, 720), 1.1), 'wood', grime=0.4)
    panel = pbr('ichiraku_door_panel', sample((1170, 670, 1220, 725), 1.3), 'wood', grime=0.4)
    conc = pbr('ichiraku_concrete', (0.028, 0.03, 0.045), 'concrete', grime=0.6)
    plaster = pbr('ichiraku_plaster', sample((1290, 180, 1340, 260), 1.6), 'plaster', grime=0.5)
    stone = pbr('ichiraku_step', sample((1170, 738, 1225, 748), 0.9), 'stone', grime=0.5)
    steel = pbr('ichiraku_steel', (0.05, 0.05, 0.055), 'metal')
    galv = pbr('ichiraku_galvanised', (0.18, 0.18, 0.19), 'metal')
    paint_metal = pbr('ichiraku_painted_metal', (0.08, 0.075, 0.09), 'painted_metal')
    glass = glass_mat('ichiraku_glass')
    amber = glass_mat('ichiraku_amber_glass', tint=(1.0, 0.7, 0.4), rough=0.3)
    frosted = glass_mat('ichiraku_frosted', rough=0.35)
    noren_c = pbr('ichiraku_noren', sample((1155, 530, 1220, 585), 1.15), 'fabric', axis='Y', grime=0.2,
                  emit=sample((1155, 530, 1220, 585), 1.0), strength=0.3)
    ink = pbr('ichiraku_noren_ink', (0.8, 0.62, 0.6), 'fabric', grime=0.0)
    washi = emit_mat('ichiraku_washi_lit', (1.0, 0.42, 0.13), 2.6)
    board = pbr('ichiraku_sign_board', (0.03, 0.02, 0.022), 'painted_wood', grime=0.3)
    trim = pbr('ichiraku_sign_trim', (0.1, 0.06, 0.04), 'painted_wood')
    neon = emit_mat('ichiraku_neon', (1.0, 0.2, 0.06), 6.0)
    logo = emit_mat('ichiraku_logo', (1.0, 0.78, 0.42), 1.6)
    bowl = pbr('ichiraku_logo_bowl', (0.45, 0.06, 0.03), 'ceramic', emit=(0.5, 0.08, 0.03), strength=0.6)
    bell = emit_mat('ichiraku_lantern_glass', (1.0, 0.5, 0.2), 1.6)
    roofm = pbr('ichiraku_roof_membrane', (0.06, 0.06, 0.065), 'roof', grime=0.4)
    tile = pbr('ichiraku_floor_tiles', (0.1, 0.08, 0.07), 'stone')
    inner = pbr('ichiraku_inner_plaster', (0.4, 0.24, 0.12), 'plaster', grime=0.4)
    wains = pbr('ichiraku_wainscot', (0.3, 0.15, 0.06), 'wood', scale=20.0)
    ceiling = pbr('ichiraku_ceiling_boards', (0.35, 0.2, 0.1), 'wood', axis='Y')
    counter = pbr('ichiraku_counter', (0.5, 0.27, 0.11), 'wood', axis='X', scale=28.0)
    red = pbr('ichiraku_stool_seat', (0.45, 0.03, 0.02), 'plastic')
    chrome = pbr('ichiraku_chrome', (0.6, 0.6, 0.62), 'metal')
    stainless = pbr('ichiraku_stainless', (0.45, 0.45, 0.47), 'metal')
    bowls = pbr('ichiraku_bowls', (0.8, 0.75, 0.68), 'ceramic')
    bowls_red = pbr('ichiraku_bowls_red', (0.4, 0.05, 0.03), 'ceramic')
    fridge_m = pbr('ichiraku_fridge', (0.28, 0.29, 0.29), 'painted_metal')
    plaque = pbr('ichiraku_menu_plaque', (0.6, 0.45, 0.25), 'wood')
    plaque_ink = pbr('ichiraku_menu_ink', (0.02, 0.02, 0.02), 'plastic')
    lamp_e = emit_mat('ichiraku_lamp', (1.0, 0.7, 0.4), 4.0)
    shade = pbr('ichiraku_lamp_shade', (0.08, 0.05, 0.03), 'painted_metal')
    bin_m = pbr('ichiraku_bin', (0.05, 0.12, 0.08), 'plastic')
    crate = pbr('ichiraku_crate', (0.35, 0.05, 0.04), 'plastic')
    potm = pbr('ichiraku_pot', (0.25, 0.12, 0.07), 'ceramic')
    leaf = pbr('ichiraku_leaves', (0.03, 0.12, 0.04), 'fabric')
    gas = pbr('ichiraku_gas_cylinder', (0.3, 0.31, 0.33), 'painted_metal')
    kitchen_win = emit_mat('ichiraku_kitchen_window', (1.0, 0.62, 0.32), 0.8)
    bottle = pbr('ichiraku_bottle', (0.15, 0.07, 0.02), 'ceramic')
    stain = pbr('ichiraku_grease_stain', (0.03, 0.025, 0.02), 'concrete')
    tape = pbr('ichiraku_pipe_tape', (0.6, 0.6, 0.55), 'plastic')

    # =================================================================================================== the shell
    # its plan: the front on the street; toward the arcade a party wall slanting along the arcade door's sight line
    # (the painting sees the arcade's cabinets through that door, behind Ichiraku: X/D = 0.68), its back and its far
    # side party walls too (the arcade's hall behind, C beside); walls of concrete, plaster outside, a concrete base
    FP = [(XR, D_NEAR), (XR, D_FAR), (X_BACK, D_FAR), (X_BACK, D_SL), (X_SL, D_NEAR)]      # (clockwise)
    EDGES = [('far', FP[1], FP[2]), ('back', FP[2], FP[3]), ('slant', FP[3], FP[4]), ('near', FP[4], FP[0])]
    P.box('wall_front_far', XR + 0.02, XI, BAY[1], D_FAR, TR, TOP, conc)
    P.box('wall_front_near', XR + 0.02, XI, D_NEAR, BAY[0], TR, TOP, conc)
    P.box('wall_front_over', XR + 0.02, XI, BAY[0], BAY[1], LAT_TOP, TOP, conc)
    for name, a, b in EDGES:
        P.wall('wall_' + name, a, b, TR, TOP, WALL, conc, inward=-1)
        P.wall('plaster_' + name, a, b, TR + 0.25, TOP + 0.15, 0.012, plaster, inward=1, bevel=0.003)
        P.wall('base_' + name, a, b, TR, TR + 0.25, 0.02, conc, inward=1, bevel=0.004)
    P.slab('floor_slab', FP, TR - 0.05, FLOOR, tile)
    P.slab('roof_slab', FP, TOP, TOP + 0.15, conc)

    # ==================================================================================================== the front
    # the cedar boards (as painted: vertical, with gaps), returning round the corners, on a concrete plinth
    P.box('plinth_far', XR - 0.03, XR + 0.02, BAY[1], D_FAR + 0.02, TR, 0.32, conc)
    P.box('plinth_near', XR - 0.03, XR + 0.02, D_NEAR - 0.02, BAY[0], TR, 0.32, conc)
    pw, gap = 0.115, 0.012
    k = 0
    for d0, d1, h0, h1 in ((BAY[1], D_FAR, 0.32, TOP), (D_NEAR, BAY[0], 0.32, TOP), (BAY[0], BAY[1], LAT_TOP, TOP)):
        n = max(1, round((d1 - d0) / (pw + gap)))
        step = (d1 - d0) / n
        for i in range(n):
            P.box('board_%02d' % k, XR - 0.022, XR + 0.02, d0 + i * step + gap / 2, d0 + (i + 1) * step - gap / 2,
                  h0, h1, cedar, bevel=0.004)
            k += 1
    for name, d in (('near', D_NEAR - 0.022), ('far', D_FAR)):
        for i in range(3):
            P.box('board_return_%s_%d' % (name, i), XR + i * 0.115 + 0.006, XR + (i + 1) * 0.115 - 0.006, d,
                  d + 0.022, 0.32, TOP, cedar, bevel=0.004)
    P.box('fascia', XR - 0.05, XR + 0.02, D_NEAR - 0.05, D_FAR + 0.05, TOP - 0.05, TOP + 0.15, trim)

    # the lit lattice transom over the door: its frame, slats, the lit washi behind
    P.box('lattice_sill', XR - 0.05, XI, BAY[0], BAY[1], BAY_TOP, BAY_TOP + 0.05, cedar_lit)
    P.box('lattice_head', XR - 0.05, XI, BAY[0], BAY[1], LAT_TOP - 0.05, LAT_TOP, cedar_lit)
    P.box('lattice_washi', XR + 0.08, XR + 0.09, BAY[0], BAY[1], BAY_TOP + 0.05, LAT_TOP - 0.05, washi, bevel=0)
    n = 26
    for i in range(n + 1):
        d = BAY[0] + (BAY[1] - BAY[0]) * i / n
        P.box('lattice_slat_%02d' % i, XR + 0.035, XR + 0.05, d - 0.009, d + 0.009, BAY_TOP + 0.05, LAT_TOP - 0.05,
              cedar_lit, bevel=0.003)
    P.box('lattice_rail', XR + 0.03, XR + 0.05, BAY[0], BAY[1], 2.83, 2.845, cedar_lit, bevel=0.003)

    # the door bay: its reveals, head beam, posts; the two sliding doors; the step
    P.box('bay_reveal_far', XR, XD, BAY[1] - 0.02, BAY[1], TR, BAY_TOP, cedar_lit, bevel=0.004)
    P.box('bay_reveal_near', XR, XD, BAY[0], BAY[0] + 0.02, TR, BAY_TOP, cedar_lit, bevel=0.004)
    P.box('bay_head', XR - 0.04, XD, BAY[0], BAY[1], 2.36, BAY_TOP, cedar_lit)
    post_far, post_near = (d_of_col(1163), BAY[1]), (BAY[0], d_of_col(1224))
    P.box('bay_post_far', XR - 0.03, XD + 0.06, post_far[0], post_far[1], TR, 2.36, cedar_lit)
    P.box('bay_post_near', XR - 0.03, XD + 0.06, post_near[0], post_near[1], TR, 2.36, cedar_lit)
    P.box('door_track', XD - 0.02, XD + 0.08, post_near[1], post_far[0], TR, FLOOR + 0.02, steel)
    P.box('door_head_track', XD - 0.02, XD + 0.08, post_near[1], post_far[0], 2.30, 2.36, steel)
    g0, g1 = post_near[1], post_far[0]
    mid = 0.5 * (g0 + g1)
    for j, (a, b, x) in enumerate(((g0, mid + 0.02, XD), (mid - 0.02, g1, XD + 0.035))):
        nm = 'door_%d_' % (j + 1)
        P.box(nm + 'stile_a', x, x + 0.03, a, a + 0.045, FLOOR + 0.02, 2.30, cedar_lit, bevel=0.005)
        P.box(nm + 'stile_b', x, x + 0.03, b - 0.045, b, FLOOR + 0.02, 2.30, cedar_lit, bevel=0.005)
        P.box(nm + 'rail_bottom', x, x + 0.03, a, b, FLOOR + 0.02, 0.28, cedar_lit, bevel=0.005)
        P.box(nm + 'rail_mid', x - 0.005, x + 0.035, a, b, 0.98, 1.04, cedar_lit, bevel=0.005)
        P.box(nm + 'rail_top', x, x + 0.03, a, b, 2.25, 2.30, cedar_lit, bevel=0.005)
        P.box(nm + 'panel', x + 0.01, x + 0.02, a + 0.04, b - 0.04, 0.28, 0.98, panel, bevel=0)
        m = max(2, int((b - a) / 0.06))
        for i in range(1, m):
            d = a + (b - a) * i / m
            P.box(nm + 'slat_%02d' % i, x - 0.006, x + 0.01, d - 0.009, d + 0.009, 0.3, 0.96, cedar_lit, bevel=0.003)
        P.box(nm + 'glass', x + 0.012, x + 0.018, a + 0.04, b - 0.04, 1.04, 2.25, glass, bevel=0)
        P.box(nm + 'kick_plate', x - 0.004, x + 0.002, a + 0.05, b - 0.05, FLOOR + 0.03, 0.2, stainless, bevel=0.002)
        pd = b - 0.09 if j == 0 else a + 0.09
        P.box(nm + 'pull', x - 0.012, x + 0.002, pd - 0.018, pd + 0.018, 1.1, 1.3, steel, bevel=0.004)
    P.box('step', XR - 0.26, XD, BAY[0] - 0.06, BAY[1] + 0.06, TR, 0.21, stone, bevel=0.02)
    P.light('bay_light', 'SPOT', (XR + 0.06, 9.04, 2.33), 45.0, (1.0, 0.58, 0.28), size=0.1, spot=(math.radians(130), 0.6))
    P.light('door_glow', 'AREA', (XR - 0.45, 9.03, 0.8), 18.0, (1.0, 0.58, 0.28), size=0.6, rot=(0, -math.pi / 2, 0))

    # the noren: its rod on two brackets, three folded cloth panels (rows 505..592), 一 and 楽
    xn = XR - 0.06
    nd0, nd1 = d_of_col(1224, xn), d_of_col(1150, xn)
    n_top, n_bot = 2.34, 1.63
    P.cylinder('noren_rod', (xn, 2.37), 0.013, nd0 - 0.08, nd1 + 0.08, steel, seg=10, axis='Y')
    for name, d in (('a', nd0 - 0.05), ('b', nd1 + 0.05)):
        P.tube('noren_bracket_' + name, [(XR - 0.02, d, 2.45), (xn, d, 2.45), (xn, d, 2.37)], 0.008, steel)
    for kk in range(3):
        a, b = nd0 + (nd1 - nd0) * kk / 3 + 0.007, nd0 + (nd1 - nd0) * (kk + 1) / 3 - 0.007
        nu, nv = 24, 10
        v, f = [], []
        for j in range(nv + 1):
            h = n_top - (n_top - n_bot) * j / nv
            for i in range(nu + 1):
                d = a + (b - a) * i / nu
                fold = 0.02 * math.sin(i / nu * math.pi * 5 + kk) * (0.35 + 0.65 * j / nv)
                v.append((xn + fold + 0.01 * (j / nv) ** 2, d, h - 0.006 * math.sin(i / nu * math.pi) * (j / nv)))
        for j in range(nv):
            for i in range(nu):
                q = j * (nu + 1) + i
                f.append([q, q + 1, q + nu + 2, q + nu + 1])
        o = P.mesh('noren_%d' % (kk + 1), v, f, noren_c, smooth=True)
        o.modifiers.new('cloth', 'SOLIDIFY').thickness = 0.006
        P.cylinder('noren_%d_loops' % (kk + 1), (xn, 2.36), 0.02, a + 0.01, b - 0.01, noren_c, seg=10, axis='Y')
    P.text('noren_ichi', '一', 0.40, ink, on_x(1177, 568, xn - 0.03), extrude=0.002)
    P.text('noren_raku', '楽', 0.40, ink, on_x(1204, 568, xn - 0.03), extrude=0.002)

    # the sign: a dark box (its face's painted corners), a trim, two mounting brackets, the logo, the neon
    xs = XR - 0.25
    face = [on_x(1113.3, 433.3, xs), on_x(1236.7, 401.7, xs), on_x(1247.0, 333.0, xs), on_x(1113.3, 381.0, xs)]
    P.hexa('sign_box', face, [(XR - 0.03, p.y, p.z) for p in face], board, bevel=0.015)
    for i in range(4):
        pa, pb = face[i], face[(i + 1) % 4]
        P.tube('sign_trim_%d' % i, [(xs - 0.005, pa.y, pa.z), (xs - 0.005, pb.y, pb.z)], 0.014, trim, seg=8)
    for i, u in enumerate((0.15, 0.85)):
        top = face[3].lerp(face[2], u)
        P.tube('sign_bracket_%d' % i, [(XR - 0.02, top.y, top.z + 0.25), (xs + 0.08, top.y, top.z + 0.02),
                                        (xs + 0.08, top.y, top.z - 0.02)], 0.01, steel)
        P.box('sign_bracket_plate_%d' % i, XR - 0.03, XR - 0.015, top.y - 0.05, top.y + 0.05, top.z + 0.18,
              top.z + 0.32, steel, bevel=0.003)
    lc = on_x(1130, 411, xs - 0.01)
    P.cylinder('sign_logo', (lc.y, lc.z), 0.14, xs - 0.035, xs, logo, seg=40, axis='X', bevel=0.006)
    P.cylinder('sign_logo_ring', (lc.y, lc.z), 0.15, xs - 0.03, xs - 0.005, trim, seg=40, axis='X')
    # the bowl: a half disc of a bowl's profile, a little proud of the logo; two chopsticks over it
    v, f = [], []
    seg, rings = 24, 6
    for j in range(rings + 1):
        t = math.pi / 2 * j / rings
        for i in range(seg):
            a = math.pi * i / (seg - 1)
            rr = 0.085 * math.cos(t)
            v.append((xs - 0.04 - 0.02 * math.sin(t), lc.y + rr * math.cos(a), lc.z - 0.005 - 0.075 * math.sin(a) *
                      math.cos(t)))
    for j in range(rings):
        for i in range(seg - 1):
            q = j * seg + i
            f.append([q, q + 1, q + seg + 1, q + seg])
    P.mesh('sign_logo_bowl', v, f, bowl, smooth=True).modifiers.new('t', 'SOLIDIFY').thickness = 0.01
    for i, dd in enumerate((0.0, 0.03)):
        P.tube('sign_logo_chopstick_%d' % i, [(xs - 0.045, lc.y - 0.02 + dd, lc.z - 0.01),
                                               (xs - 0.045, lc.y + 0.06 + dd, lc.z + 0.12)], 0.006, bowls_red, seg=6)
    P.text('sign_neon', '一楽ラーメン', 0.85, neon, on_x(1145, 428, xs - 0.025), extrude=0.008,
           tilt=math.radians(5.0), spacing=1.05, bevel=0.006)

    # the two wall lanterns: a plate, a curved arm, a hood, a glass bell round a bulb (centres (1131, 509), (1241, 480))
    for kk, (cx, cy) in enumerate([(1131.0, 509.0), (1241.0, 480.0)]):
        c = on_x(cx, cy, XR - 0.32)
        nm = 'lantern_%d_' % (kk + 1)
        P.box(nm + 'plate', XR - 0.035, XR - 0.022, c.y - 0.05, c.y + 0.05, c.z + 0.12, c.z + 0.3, steel, bevel=0.004)
        arc = [(XR - 0.03, c.y, c.z + 0.2)]
        for i in range(1, 9):
            u = i / 8
            arc.append((XR - 0.03 - (XR - 0.03 - c.x) * u, c.y, c.z + 0.2 + 0.12 * math.sin(math.pi * u) - 0.12 * u))
        arc.append((c.x, c.y, c.z + 0.06))
        P.tube(nm + 'arm', arc, 0.009, steel)
        P.cylinder(nm + 'hood', (c.x, c.y), 0.07, c.z + 0.045, c.z + 0.08, steel, seg=20, r1=0.012)
        P.cylinder(nm + 'bell', (c.x, c.y), 0.052, c.z - 0.075, c.z + 0.045, amber, seg=20, r1=0.035)
        P.cylinder(nm + 'bulb', (c.x, c.y), 0.025, c.z - 0.05, c.z + 0.02, bell, seg=12, r1=0.018)
        P.cylinder(nm + 'bottom', (c.x, c.y), 0.054, c.z - 0.085, c.z - 0.075, steel, seg=20)
        P.light(nm + 'light', 'POINT', (c.x, c.y, c.z - 0.015), 4.0, (1.0, 0.55, 0.25), size=0.03)

    # ================================================================================ its party walls (arcade, C)
    # (shut in by the arcade's hall and by C: a downpipe and a conduit run down the slanting wall, a vent in it)
    sl_a, sl_b = Vector((*FP[3], 0)), Vector((*FP[4], 0))
    t_ = (sl_b - sl_a).normalized()
    n_ = Vector((t_.y, -t_.x, 0))                       # (outward, toward the arcade)
    for k, u in enumerate((0.25, 0.75)):
        q = sl_a.lerp(sl_b, u) + n_ * 0.06
        P.cylinder('party_downpipe_%d' % k, (q.x, q.y), 0.04, TR, TOP + 0.2, galv, seg=14)
    q = sl_a.lerp(sl_b, 0.5) + n_ * 0.03
    P.tube('party_conduit', [(q.x, q.y, TOP + 0.2), (q.x, q.y, 2.2)], 0.014, galv)
    q = sl_a.lerp(sl_b, 0.45) + n_ * 0.02
    P.box('party_vent', q.x - 0.15, q.x + 0.15, q.y - 0.15, q.y + 0.15, 2.6, 2.85, galv, bevel=0.004)

    # ===================================================================================================== the roof
    # membrane, parapets and their metal coping all round, the drain; the kitchen's exhaust stack with its rain cap,
    # the outdoor unit of the shop's air conditioner on its stand, the gas water heater, a vent stack, the hatch
    P.slab('roof_membrane', FP, TOP + 0.15, TOP + 0.17, roofm)
    for name, a_, b_ in [('front', FP[0], FP[1])] + EDGES:
        P.wall('parapet_' + name, a_, b_, TOP + 0.15, TOP + 0.33, 0.12, conc, inward=-1)
        P.wall('coping_' + name, a_, b_, TOP + 0.33, TOP + 0.36, 0.14, galv, inward=-1, bevel=0.005)
    P.box('roof_drain', X_BACK - 0.25, X_BACK - 0.12, D_FAR - 0.25, D_FAR - 0.12, TOP + 0.17, TOP + 0.2, steel)
    P.cylinder('exhaust_stack', (6.2, 9.97), 0.13, TOP + 0.17, TOP + 1.2, galv, seg=20)
    P.cylinder('exhaust_stack_cap', (6.2, 9.97), 0.24, TOP + 1.3, TOP + 1.42, galv, seg=20, r1=0.04)
    for k in range(3):
        a = 2 * math.pi * k / 3
        P.tube('exhaust_stack_stay_%d' % k, [(6.2 + 0.12 * math.cos(a), 9.97 + 0.12 * math.sin(a), TOP + 1.18),
                                              (6.2 + 0.2 * math.cos(a), 9.97 + 0.2 * math.sin(a), TOP + 1.32)], 0.008, galv)
    P.box('roof_stain', 6.0, 6.45, 9.75, 10.2, TOP + 0.17, TOP + 0.172, stain, bevel=0)
    ac = (5.2, 10.1)
    P.box('roof_ac_stand', ac[0] - 0.42, ac[0] + 0.42, ac[1] - 0.2, ac[1] + 0.2, TOP + 0.17, TOP + 0.3, galv, bevel=0.01)
    P.box('roof_ac_body', ac[0] - 0.4, ac[0] + 0.4, ac[1] - 0.15, ac[1] + 0.15, TOP + 0.3, TOP + 0.86, fridge_m,
          bevel=0.02)
    for i, r in enumerate((0.2, 0.15, 0.1, 0.05)):
        P.cylinder('roof_ac_grille_%d' % i, (ac[0] - 0.12, TOP + 0.58), r, ac[1] - 0.16 - 0.004 * i,
                   ac[1] - 0.15 - 0.004 * i, steel if i % 2 == 0 else fridge_m, seg=28, axis='Y')
    P.cylinder('roof_ac_hub', (ac[0] - 0.12, TOP + 0.58), 0.03, ac[1] - 0.2, ac[1] - 0.15, galv, seg=12, axis='Y')
    for i in range(6):
        P.box('roof_ac_louvre_%d' % i, ac[0] + 0.15, ac[0] + 0.36, ac[1] - 0.165, ac[1] - 0.15, TOP + 0.38 + i * 0.07,
              TOP + 0.4 + i * 0.07, steel, bevel=0.002)
    P.tube('roof_ac_pipes', [(ac[0] + 0.42, ac[1], TOP + 0.6), (ac[0] + 0.6, ac[1], TOP + 0.6),
                             (ac[0] + 0.6, ac[1], TOP + 0.17)], 0.02, tape)
    wh = (6.3, 10.45)
    P.box('water_heater', wh[0] - 0.2, wh[0] + 0.2, wh[1] - 0.12, wh[1] + 0.12, TOP + 0.17, TOP + 0.9, gas, bevel=0.02)
    P.box('water_heater_vent', wh[0] - 0.1, wh[0] + 0.1, wh[1] - 0.16, wh[1] - 0.12, TOP + 0.7, TOP + 0.82, steel,
          bevel=0.004)
    P.tube('water_heater_pipes', [(wh[0] - 0.1, wh[1], TOP + 0.17), (wh[0] - 0.1, wh[1], TOP + 0.1)], 0.015, galv)
    P.cylinder('roof_vent_stack', (5.6, 8.9), 0.05, TOP + 0.17, TOP + 0.75, galv, seg=14)
    P.cylinder('roof_vent_cap', (5.6, 8.9), 0.1, TOP + 0.75, TOP + 0.85, galv, seg=14, r1=0.02)
    P.box('roof_hatch', 5.0, 5.6, 9.2, 9.8, TOP + 0.17, TOP + 0.4, galv, bevel=0.02)

    # ================================================================================================= the interior
    P.slab('inner_floor_tiles', FP, FLOOR, FLOOR + 0.005, tile)
    P.slab('inner_ceiling', FP, CEIL, CEIL + 0.02, ceiling)
    for name, a_, b_ in EDGES:                                   # (the plaster and the wainscot on their inner faces)
        av, bv = Vector((*a_, 0)), Vector((*b_, 0))
        t_ = (bv - av).normalized()
        off = Vector((t_.y, -t_.x, 0)) * WALL                   # (inward: to the edge's right)
        P.wall('inner_plaster_' + name, av + off, bv + off, 1.0, CEIL, 0.01, inner, inward=-1, bevel=0)
        P.wall('inner_wainscot_' + name, av + off, bv + off, FLOOR, 1.0, 0.015, wains, inward=-1, bevel=0)
    # the counter along the front, the stools before it
    cx0, cx1, cd0, cd1 = 5.38, 5.72, 8.45, D_FAR - 0.25
    P.box('counter_body', cx0, cx1, cd0 + 0.05, cd1 - 0.05, FLOOR, 1.0, wains)
    span = cd1 - cd0 - 0.1
    for i in range(10):
        d = cd0 + 0.05 + i * span / 10
        P.box('counter_board_%02d' % i, cx0 - 0.012, cx0, d + 0.005, d + span / 10 - 0.005, FLOOR + 0.05, 0.98,
              counter, bevel=0.003)
    P.box('counter_top', cx0 - 0.12, cx1 + 0.02, cd0, cd1, 1.0, 1.06, counter, bevel=0.012)
    P.box('counter_ledge', cx1 - 0.08, cx1 + 0.05, cd0, cd1, 1.06, 1.22, counter, bevel=0.01)
    for i, d in enumerate((8.6, 9.1, 9.6, 10.1)):
        sx = 5.08
        P.cylinder('stool_%d_seat' % i, (sx, d), 0.17, 0.66, 0.73, red, seg=28, bevel=0.025)
        P.cylinder('stool_%d_stem' % i, (sx, d), 0.028, FLOOR, 0.66, chrome, seg=12)
        P.cylinder('stool_%d_foot' % i, (sx, d), 0.18, FLOOR, FLOOR + 0.025, chrome, seg=24, bevel=0.008)
        ring = [(sx + 0.15 * math.cos(2 * math.pi * t / 16), d + 0.15 * math.sin(2 * math.pi * t / 16), 0.42)
                for t in range(17)]
        P.tube('stool_%d_footring' % i, ring, 0.01, chrome, seg=8)
        for t, (cx, cd) in enumerate(((0.15, 0), (-0.15, 0), (0, 0.15), (0, -0.15))):
            P.tube('stool_%d_spoke_%d' % (i, t), [(sx, d, 0.42), (sx + cx, d + cd, 0.42)], 0.007, chrome, seg=6)
        P.cylinder('counter_bowl_%d' % i, (5.5, d), 0.06, 1.06, 1.12, bowls, seg=16, r1=0.09)
    # the kitchen behind the counter: the stove and its stock pots, the noodle baskets, the extractor hood (its duct up
    # through the roof), shelves of bowls and jars on the far wall
    kx0, kx1 = 6.0, X_BACK - WALL
    kd0 = D_SL + 0.1
    P.box('kitchen_bench', kx0, kx1, kd0, D_FAR - WALL - 0.02, FLOOR, 0.9, stainless, bevel=0.01)
    for i, d in enumerate((kd0 + 0.25, kd0 + 0.66)):
        P.cylinder('stock_pot_%d' % i, (6.22, d), 0.18, 0.9, 1.28, stainless, seg=28, bevel=0.01)
        P.cylinder('stock_pot_%d_lid' % i, (6.22, d), 0.185, 1.28, 1.31, stainless, seg=28, bevel=0.008)
        P.cylinder('stock_pot_%d_knob' % i, (6.22, d), 0.03, 1.31, 1.35, steel, seg=10)
        P.cylinder('burner_%d' % i, (6.22, d), 0.15, 0.9, 0.92, steel, seg=20)
    for i in range(3):
        P.cylinder('noodle_basket_%d' % i, (5.85, 9.0 + i * 0.12), 0.05, 1.0, 1.25, steel, seg=12)
        P.tube('noodle_basket_handle_%d' % i, [(5.85, 9.0 + i * 0.12, 1.25), (5.85, 9.0 + i * 0.12, 1.4)], 0.006, steel)
    P.box('extractor_hood', 5.92, kx1, kd0, D_FAR - WALL - 0.05, 2.15, 2.55, stainless, bevel=0.015)
    P.cylinder('extractor_duct', (6.2, 9.97), 0.13, 2.55, TOP + 0.2, stainless, seg=16)
    for j, h in enumerate((1.5, 1.9)):
        P.box('shelf_%d' % j, 4.95, 5.9, D_FAR - WALL - 0.28, D_FAR - WALL, h - 0.03, h, counter, bevel=0.006)
        for i in range(4):
            x = 5.0 + i * 0.1
            for s_ in range(3):
                P.cylinder('bowl_%d_%d_%d' % (j, i, s_), (x, D_FAR - WALL - 0.14), 0.045, h + s_ * 0.045,
                           h + s_ * 0.045 + 0.04, bowls if (i + j) % 2 else bowls_red, seg=14, r1=0.075)
        for i in range(4):
            x = 5.5 + i * 0.1
            P.cylinder('jar_%d_%d' % (j, i), (x, D_FAR - WALL - 0.14), 0.045, h, h + 0.16 + 0.04 * (i % 2),
                       glass if i % 2 else bowls, seg=12, bevel=0.005)
    # the menu plaques over the shelves, toward the counter
    for i, word in enumerate(('醤油', '味噌', '塩', '豚骨', '餃子')):
        x = 4.95 + i * 0.18
        P.box('menu_plaque_%d' % i, x - 0.07, x + 0.07, D_FAR - WALL - 0.03, D_FAR - WALL - 0.01, 2.0, 2.45, plaque,
              bevel=0.004)
        for kk, ch in enumerate(word):
            P.text('menu_text_%d_%d' % (i, kk), ch, 0.3, plaque_ink, (x - 0.045, D_FAR - WALL - 0.032, 2.33 - kk * 0.1),
                   extrude=0.001, facing='-Y')
    # the pendant lamps over the counter, the warm light of the room
    for i, d in enumerate((8.75, 9.4, 10.05)):
        P.cylinder('pendant_%d_cord' % i, (5.55, d), 0.005, 2.25, CEIL, steel, seg=6)
        P.cylinder('pendant_%d_shade' % i, (5.55, d), 0.17, 2.1, 2.25, shade, seg=24, r1=0.04, caps=False)
        P.cylinder('pendant_%d_bulb' % i, (5.55, d), 0.05, 2.08, 2.16, lamp_e, seg=12)
        P.light('pendant_%d_light' % i, 'POINT', (5.55, d, 2.05), 12.0, (1.0, 0.6, 0.3), size=0.05)
    P.light('room_light', 'AREA', (5.5, 9.4, CEIL - 0.05), 35.0, (1.0, 0.62, 0.35), size=1.2)
    return P


if __name__ == '__main__':
    sc, cam, coll = rc.scene_setup()
    build(coll)
    rc.export(coll, 'ichiraku')
    out, quick, stills, orbit = rc.args()
    if out:
        views = {'close': ((3.2, 7.6, 1.7), (4.7, 9.1, 1.9), 30),
                 'back': ((9.5, 13.0, 7.0), (5.8, 9.4, 3.2), 26),
                 'left': ((2.0, 4.5, 3.2), (5.4, 9.2, 2.0), 24),
                 'right': ((2.5, 14.5, 2.8), (5.4, 9.2, 2.0), 24),
                 'roof': ((3.0, 6.0, 7.5), (5.6, 9.3, 3.6), 24),
                 'inside': ((4.95, 8.1, 1.5), (6.3, 10.2, 1.2), 18)}
        rc.render_proofs(sc, cam, out, (1090, 320, 1280, 770), (5.6, 9.25, 2.0), radius=6.0, height=3.0, views=views,
                         quick=quick, stills_only=stills, orbit_only=orbit)
