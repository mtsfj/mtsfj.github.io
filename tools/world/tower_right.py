"""The tall dark building over Ichiraku and the arcade (zone5's D), with the bicycle, as a real 3D model.

    blender -b --factory-startup -P tools/world/tower_right.py -- [--render DIR]
        builds it in a scene with the painting's camera and the evening (Ichiraku and the arcade beside it for the
        proofs), writes assets/world_parts/tower_right.glb; with --render: DIR/front.png, compare.png, orbit.mp4

build(collection) makes: its storey over the shops (floor slab, walls, the roof slab and its parapet with a lit cap
line), the loggia cut into its near corner (its glass wall with four frames, the lit room behind it: the framed
picture, the shelf, the plant, the ceiling lamp), the balcony on it (slab, railing along the street and square to it,
bars), the small window and the vent on its end wall, the outdoor unit of the air conditioner on the arcade's roof
(its fan grille, legs, pipe), the roof garden as painted (cloud-pruned bonsai in red and dark green, the parasol with
its small lantern, planters, a low fence) and the bicycle parked against B (zombie_sol.OBST: X 4.06, 14.5..15.7 m).

Where (measured on the painting, tools/world/right_common.py's camera): the street front on X = 4.62 from its corner
at column 1245 (8.13 m) to C's at 1124 (10.45 m); its end wall face on at 8.13 m; its roof 6.3 m up (the roof edge's
painted diagonal, (1124, 165) to (1238, 38), is that level line seen in perspective; the end wall's top, row 44, the
same); the loggia's glass face on at 9.0 m between columns 1192 and 1267, its opening on the end wall to column 1278
(4.90 m); the balcony's rail top 4.80 m, its slab 4.30..4.40 m; the roof garden 0.4 m behind the parapet.
"""
import math
import os
import sys

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import right_common as rc                                     # noqa: E402
from right_common import XR, TR, EYE, F, CX, CY, on_x, on_d, d_of_col, sample, mat  # noqa: E402

PREFIX = 'tower_'
D_END = d_of_col(1245)                  # 8.13: the end wall, face on
D_C = d_of_col(1124)                    # 10.45: C's corner
X_BACK = 9.0
FLOOR, ROOF = 4.05, 6.30
LOG_FLOOR, LOG_TOP = 4.40, 6.18         # the loggia's floor and ceiling
D_GLASS = 9.0
X_GLASS = (on_d(1192, 0, D_GLASS).x, on_d(1267, 0, D_GLASS).x)    # 4.61 .. 5.32
X_OPEN = on_d(1278, 0, D_END).x         # 4.90: the opening's edge on the end wall


def build(coll):
    P = rc.Part(PREFIX, coll)
    wall = mat('tower_wall', sample((1290, 180, 1340, 260), 1.3), rough=0.85, noise=0.2)
    side = mat('tower_side_wall', sample((1135, 170, 1150, 260), 1.3), rough=0.85, noise=0.2)
    cap = mat('tower_parapet_cap', sample((1250, 44, 1300, 47), 1.0), rough=0.6)
    dark = mat('tower_soffit', sample((1180, 92, 1260, 102), 1.0), rough=0.9)
    frame = mat('tower_window_frame', (0.04, 0.035, 0.04), rough=0.4, metal=0.6)
    glass = mat('tower_glass', (0.9, 0.85, 0.75), rough=0.0, transmission=1.0)
    glass.node_tree.nodes['Principled BSDF'].inputs['IOR'].default_value = 1.05
    room = mat('tower_room_wall', sample((1240, 120, 1262, 150), 1.3), rough=0.9, noise=0.15)
    ceiling = mat('tower_room_ceiling', sample((1215, 112, 1240, 125), 1.0), rough=0.9)
    pic = mat('tower_picture', sample((1208, 150, 1232, 166), 1.0), rough=0.7)
    pic_frame = mat('tower_picture_frame', (0.25, 0.12, 0.05), rough=0.6)
    shelf = mat('tower_shelf', (0.45, 0.25, 0.12), rough=0.6, wave=(8.0, 'Z'), noise=0.25)
    plant = mat('tower_plant', (0.05, 0.35, 0.1), rough=0.8)
    lamp = mat('tower_ceiling_lamp', (1.0, 0.9, 0.7), emit=(1.0, 0.85, 0.6), strength=2.0)
    rail = mat('tower_railing', sample((1240, 214, 1276, 230), 1.4), rough=0.4, metal=0.7)
    slab = mat('tower_balcony_slab', sample((1160, 300, 1230, 315), 1.4), rough=0.8)
    win_dark = mat('tower_window_dark', (0.02, 0.025, 0.05), rough=0.05, metal=0.3)
    ac_body = mat('tower_ac_body', sample((1395, 220, 1435, 270), 1.0), rough=0.5, noise=0.1)
    ac_dark = mat('tower_ac_grille', (0.08, 0.08, 0.12), rough=0.5, metal=0.5)
    foliage_red = mat('tower_bonsai_red', (0.2, 0.025, 0.04), rough=0.9, noise=0.35, noise_scale=25)
    foliage_green = mat('tower_bonsai_green', (0.015, 0.035, 0.03), rough=0.9, noise=0.35,
                        noise_scale=25)
    bark = mat('tower_bark', (0.12, 0.07, 0.05), rough=0.9)
    canopy = mat('tower_parasol', sample((1185, 40, 1215, 48), 1.2), rough=0.8)
    pot = mat('tower_planter', (0.12, 0.1, 0.12), rough=0.7)
    lantern = mat('tower_lantern', (1.0, 0.8, 0.5), emit=(1.0, 0.75, 0.45), strength=1.5)
    bike = mat('tower_bicycle', sample((960, 660, 975, 670), 2.0), rough=0.4, metal=0.6)
    tyre = mat('tower_bicycle_tyre', (0.03, 0.03, 0.035), rough=0.8)

    # ---- the storey: floor slab, the walls round the loggia, the roof slab and its parapet
    P.box('floor_slab', XR, X_BACK, D_END, D_C, FLOOR, LOG_FLOOR, wall)
    P.box('wall_street', XR, XR + 0.05, D_GLASS, D_C, LOG_FLOOR, LOG_TOP, side)
    P.hexa('wall_end', [(X_OPEN, D_END, LOG_FLOOR), (X_BACK, D_END, LOG_FLOOR), (X_BACK, D_END, LOG_TOP),
                        (X_OPEN, D_END, LOG_TOP)],
           [(X_GLASS[1], D_GLASS, LOG_FLOOR), (X_BACK, D_END + 0.25, LOG_FLOOR), (X_BACK, D_END + 0.25, LOG_TOP),
            (X_GLASS[1], D_GLASS, LOG_TOP)], wall)
    P.box('body', X_GLASS[1] + 0.25, X_BACK, D_END + 0.25, D_C, LOG_FLOOR, LOG_TOP, wall)
    P.box('roof_slab', XR, X_BACK, D_END, D_C, LOG_TOP, ROOF, wall)
    P.box('soffit', XR + 0.001, X_GLASS[1], D_END + 0.001, D_GLASS, LOG_TOP - 0.06, LOG_TOP, dark)
    P.box('parapet_street', XR - 0.03, XR + 0.15, D_END - 0.03, D_C, ROOF, ROOF + 0.12, wall)
    P.box('parapet_end', XR - 0.03, X_BACK, D_END - 0.03, D_END + 0.15, ROOF, ROOF + 0.12, wall)
    P.box('parapet_cap_street', XR - 0.05, XR + 0.17, D_END - 0.05, D_C, ROOF + 0.12, ROOF + 0.15, cap)
    P.box('parapet_cap_end', XR - 0.05, X_BACK, D_END - 0.05, D_END + 0.17, ROOF + 0.12, ROOF + 0.15, cap)
    # the wall under the storey on the end face, down to the arcade's roof (3.34 m)
    P.box('end_wall_low', XR + 0.3, X_BACK, D_END, D_END + 0.25, 3.3, FLOOR, wall)

    # ---- the loggia's glass wall (face on at 9.0 m): sill, head, four frames, the panes
    g0, g1 = X_GLASS
    P.box('glass_sill', g0, g1, D_GLASS - 0.02, D_GLASS + 0.06, LOG_FLOOR, LOG_FLOOR + 0.06, frame)
    P.box('glass_head', g0, g1, D_GLASS - 0.02, D_GLASS + 0.06, LOG_TOP - 0.1, LOG_TOP - 0.04, frame)
    for k, col in enumerate((1192, 1213, 1236, 1258, 1267)):
        x = on_d(col, 0, D_GLASS).x
        P.box('glass_mullion_%d' % k, x - 0.018, x + 0.018, D_GLASS - 0.02, D_GLASS + 0.06, LOG_FLOOR + 0.06,
              LOG_TOP - 0.1, frame)
    P.box('glass_pane', g0, g1, D_GLASS + 0.015, D_GLASS + 0.025, LOG_FLOOR + 0.06, LOG_TOP - 0.1, glass)
    # the room behind it (walls turned in), its picture, shelf, plant and lamp, its warm light
    rv = [(x, d, h) for h in (LOG_FLOOR, LOG_TOP) for d in (D_GLASS + 0.03, D_GLASS + 1.4) for x in (XR + 0.05, g1 + 1.2)]
    o = P.mesh('room', rv, [[0, 1, 3, 2], [4, 6, 7, 5], [2, 3, 7, 6], [0, 2, 6, 4], [1, 5, 7, 3]], room)
    for poly in o.data.polygons:
        poly.flip()
    o.data.materials.append(ceiling)
    o.data.polygons[1].material_index = 1
    pc = on_d(1220, 158, D_GLASS + 1.35)
    P.box('picture_frame', pc.x - 0.32, pc.x + 0.32, D_GLASS + 1.32, D_GLASS + 1.37, pc.z - 0.2, pc.z + 0.2, pic_frame)
    P.box('picture', pc.x - 0.28, pc.x + 0.28, D_GLASS + 1.31, D_GLASS + 1.32, pc.z - 0.16, pc.z + 0.16, pic)
    sh = on_d(1225, 200, D_GLASS + 1.2)
    P.box('shelf', XR + 0.1, g1 + 0.8, D_GLASS + 1.1, D_GLASS + 1.4, sh.z - 0.03, sh.z, shelf)
    for i in range(5):
        x = XR + 0.15 + i * 0.3
        P.box('shelf_item_%d' % i, x, x + 0.12, D_GLASS + 1.2, D_GLASS + 1.35, sh.z, sh.z + 0.1 + 0.05 * (i % 2), shelf)
    pl = on_d(1200, 205, D_GLASS + 0.6)
    P.cylinder('plant_pot', (pl.x, pl.y), 0.08, LOG_FLOOR, LOG_FLOOR + 0.25, pot, seg=12)
    P.cylinder('plant', (pl.x, pl.y), 0.14, LOG_FLOOR + 0.25, LOG_FLOOR + 0.6, plant, seg=10, r1=0.03)
    P.cylinder('ceiling_lamp', (g0 + 0.5, D_GLASS + 1.0), 0.25, LOG_TOP - 0.08, LOG_TOP - 0.02, lamp, seg=24)
    P.light('room_light', 'AREA', (g0 + 0.5, D_GLASS + 1.0, LOG_TOP - 0.15), 260.0, (1.0, 0.72, 0.45), size=1.2)

    # ---- the balcony: its slab, the railing along the street (X 4.54, from the corner to column 1152) and square to it
    xb, db0 = XR - 0.08, D_END - 0.08
    db1 = d_of_col(1152, xb)
    P.box('balcony_slab', xb - 0.02, X_OPEN + 0.3, db0 - 0.02, db1, 4.30, LOG_FLOOR, slab)
    rail_top = 4.80
    P.box('rail_top_street', xb - 0.02, xb + 0.02, db0, db1, rail_top - 0.03, rail_top, rail)
    P.box('rail_bottom_street', xb - 0.015, xb + 0.015, db0, db1, LOG_FLOOR + 0.05, LOG_FLOOR + 0.07, rail)
    P.box('rail_top_end', xb, X_OPEN, db0 - 0.02, db0 + 0.02, rail_top - 0.03, rail_top, rail)
    P.box('rail_bottom_end', xb, X_OPEN, db0 - 0.015, db0 + 0.015, LOG_FLOOR + 0.05, LOG_FLOOR + 0.07, rail)
    n = int((db1 - db0) / 0.11)
    for i in range(n + 1):
        d = db0 + (db1 - db0) * i / n
        P.box('rail_bar_s%02d' % i, xb - 0.008, xb + 0.008, d - 0.008, d + 0.008, LOG_FLOOR, rail_top, rail)
    for i in range(4):
        x = xb + (X_OPEN - xb) * (i + 1) / 4
        P.box('rail_bar_e%d' % i, x - 0.008, x + 0.008, db0 - 0.008, db0 + 0.008, LOG_FLOOR, rail_top, rail)

    # ---- the end wall's small window (columns 1302..1355, rows 110..165) and its vent (1395..1410, 98..116)
    a, b = on_d(1302, 165, D_END), on_d(1355, 110, D_END)
    P.box('small_window_frame', a.x, b.x, D_END - 0.05, D_END + 0.02, a.z, b.z, frame)
    P.box('small_window_glass', a.x + 0.04, b.x - 0.04, D_END - 0.06, D_END - 0.05, a.z + 0.04, b.z - 0.04, win_dark)
    m = 0.5 * (a.x + b.x)
    P.box('small_window_bar', m - 0.012, m + 0.012, D_END - 0.07, D_END - 0.05, a.z, b.z, frame)
    P.box('small_window_sill', a.x - 0.04, b.x + 0.04, D_END - 0.1, D_END, a.z - 0.04, a.z, cap)
    v0, v1 = on_d(1395, 116, D_END), on_d(1410, 98, D_END)
    P.box('vent', v0.x, v1.x, D_END - 0.06, D_END, v0.z, v1.z, cap)
    w0, w1 = on_d(1300, 300, D_END), on_d(1325, 285, D_END)
    P.box('wall_box', w0.x, w1.x, D_END - 0.12, D_END, w0.z, w1.z, ac_dark)

    # ---- the air conditioner's outdoor unit on the arcade's roof: its fan face along the street (columns 1360..1387),
    # its side face on to 1443, its top row 195, its body's foot row 300, legs to the roof (3.34 m)
    roof_h = EYE + 0.4167 * XR
    xa = XR - 0.02
    d_front, d_back = d_of_col(1387, xa), d_of_col(1360, xa)
    x_right = on_d(1443, 0, d_front).x
    top = EYE + (CY - 195) * d_front / F
    foot = EYE + (CY - 300) * d_front / F
    P.box('ac_body', xa, x_right, d_front, d_back, foot, top, ac_body)
    fc = ((d_front + d_back) / 2, (foot + top) / 2)
    for k, r in enumerate((0.11, 0.085, 0.06, 0.035)):
        P.cylinder('ac_grille_%d' % k, fc, r, xa - 0.01 - 0.004 * k, xa - 0.006 * k, ac_dark if k % 2 == 0 else ac_body,
                   seg=24, axis='X')
    P.cylinder('ac_fan_hub', fc, 0.02, xa - 0.03, xa, ac_body, seg=12, axis='X')
    for k, (x, d) in enumerate(((xa + 0.03, d_front + 0.03), (x_right - 0.03, d_front + 0.03), (xa + 0.03, d_back - 0.03),
                                (x_right - 0.03, d_back - 0.03))):
        P.box('ac_leg_%d' % k, x - 0.015, x + 0.015, d - 0.015, d + 0.015, roof_h, foot, ac_dark)
    P.cylinder('ac_pipe', (x_right - 0.05, (foot + top) / 2), 0.015, d_back, D_END, ac_dark, seg=8, axis='Y')

    # ---- the roof garden, as painted: cloud-pruned bonsai (red pads over dark green), the parasol and its lantern
    xg = XR + 0.4
    def at(col, row, x=xg):
        return on_x(col, row, x)

    for k, (col, row, rx, rz) in enumerate([(1160, 66, 0.32, 0.11), (1180, 58, 0.26, 0.1), (1145, 78, 0.24, 0.09),
                                            (1170, 86, 0.28, 0.1), (1192, 80, 0.2, 0.08), (1150, 96, 0.22, 0.08)]):
        c = at(col, row)
        o = P.cylinder('bonsai_pad_%d' % k, (c.x, c.y), rx, c.z - rz, c.z + rz * 0.6, foliage_red, seg=16, r1=rx * 0.55)
        o.modifiers.new('round', 'SUBSURF').levels = 2
    for k, (col, row, rx, rz) in enumerate([(1140, 120, 0.25, 0.12), (1160, 128, 0.3, 0.13), (1150, 106, 0.2, 0.1)]):
        c = at(col, row)
        o = P.cylinder('bonsai_green_%d' % k, (c.x, c.y), rx, c.z - rz, c.z + rz, foliage_green, seg=16, r1=rx * 0.6)
        o.modifiers.new('round', 'SUBSURF').levels = 2
    base = at(1160, 140)
    P.cylinder('bonsai_trunk', (base.x, base.y), 0.06, ROOF, at(1165, 70).z, bark, seg=8, r1=0.025)
    P.box('planter_1', xg - 0.25, xg + 0.25, base.y - 0.6, base.y + 0.6, ROOF, ROOF + 0.3, pot)
    pp = at(1200, 95)
    P.cylinder('parasol_pole', (pp.x, pp.y), 0.02, ROOF, at(1200, 40).z, bark, seg=8)
    cc = at(1200, 44)
    P.cylinder('parasol_canopy', (cc.x, cc.y), 0.5, cc.z - 0.12, cc.z + 0.06, canopy, seg=16, r1=0.03)
    lc = at(1181, 62)
    P.cylinder('parasol_lantern', (lc.x, lc.y), 0.05, lc.z - 0.06, lc.z + 0.06, lantern, seg=10)
    P.box('planter_2', xg - 0.2, xg + 0.2, pp.y - 0.5, pp.y + 0.3, ROOF, ROOF + 0.35, pot)
    for k, (col, row) in enumerate([(1205, 75), (1215, 85), (1222, 70)]):
        c = at(col, row)
        o = P.cylinder('shrub_%d' % k, (c.x, c.y), 0.13, c.z - 0.12, c.z + 0.1, foliage_green, seg=12, r1=0.07)
        o.modifiers.new('round', 'SUBSURF').levels = 2
    for i in range(12):
        d = D_END + 0.3 + i * 0.18
        P.box('roof_fence_%02d' % i, xg - 0.22, xg - 0.2, d - 0.01, d + 0.01, ROOF, ROOF + 0.4, rail)
    P.box('roof_fence_rail', xg - 0.23, xg - 0.19, D_END + 0.3, D_END + 0.3 + 11 * 0.18, ROOF + 0.38, ROOF + 0.41, rail)

    # ---- the bicycle against B (wheels 37 px on the painting: 0.57 m; its rear wheel's centre column 958, its front
    # 978; a basket on its handlebar), along the street at X 4.06
    xk = 4.06
    rw = 0.285
    dr, df = d_of_col(958, xk), d_of_col(978, xk)
    for name, d in (('rear', dr), ('front', df)):
        o = P.cylinder('bicycle_%s_tyre' % name, (d, TR + rw), rw, xk - 0.02, xk + 0.02, tyre, seg=32, axis='X')
        P.cylinder('bicycle_%s_hub' % name, (d, TR + rw), 0.03, xk - 0.04, xk + 0.04, bike, seg=10, axis='X')
    hz = TR + rw
    seat = (dr - 0.12 * (dr - df) / abs(dr - df), TR + 0.85)
    bar = (df + 0.05 * (dr - df) / abs(dr - df), TR + 0.95)
    crank = ((dr + df) / 2, hz)
    for k, (p, q) in enumerate([((dr, hz), crank), (crank, seat), ((dr, hz), seat), (seat, bar), (crank, bar),
                                (bar, (df, hz))]):
        n_ = 6
        for i in range(n_):
            a_ = (p[0] + (q[0] - p[0]) * i / n_, p[1] + (q[1] - p[1]) * i / n_)
            b_ = (p[0] + (q[0] - p[0]) * (i + 1) / n_, p[1] + (q[1] - p[1]) * (i + 1) / n_)
            P.box('bicycle_tube_%d_%d' % (k, i), xk - 0.015, xk + 0.015, min(a_[0], b_[0]) - 0.012,
                  max(a_[0], b_[0]) + 0.012, min(a_[1], b_[1]) - 0.012, max(a_[1], b_[1]) + 0.012, bike)
    P.box('bicycle_saddle', xk - 0.06, xk + 0.06, seat[0] - 0.12, seat[0] + 0.1, seat[1], seat[1] + 0.05, tyre)
    P.box('bicycle_handlebar', xk - 0.25, xk + 0.25, bar[0] - 0.02, bar[0] + 0.02, bar[1], bar[1] + 0.03, bike)
    bd = bar[0] + 0.15 * (df - dr) / abs(df - dr)
    P.box('bicycle_basket', xk - 0.17, xk + 0.17, min(bd, bar[0]) - 0.1, max(bd, bar[0]) + 0.1, bar[1] - 0.2, bar[1] + 0.02,
          bike)
    P.light('street_fill', 'AREA', (0.5, 8.0, 4.5), 150.0, (0.55, 0.5, 0.8), size=5.0, rot=(0, -math.pi / 2, 0))
    return P


if __name__ == '__main__':
    sc, cam, coll = rc.scene_setup()
    build(coll)
    rc.export(coll, 'tower_right')
    import arcade                                     # (its neighbours, for the proofs only)
    import ichiraku
    ctx = bpy.data.collections.new('context')
    sc.collection.children.link(ctx)
    ichiraku.build(ctx)
    arcade.build(ctx)
    out = rc.args()
    if out:
        rc.render_proofs(sc, cam, coll, (930, 20, 1456, 720), out, center=(5.5, 9.5, 4.0), radius=8.0,
                         frames=0 if '--front' in sys.argv else 240)
