"""Ichiraku (一楽ラーメン), the ramen shop on the street's right side, as a real 3D model.

    blender -b --factory-startup -P tools/world/ichiraku.py -- [--render DIR]
        builds it in a scene with the painting's camera and the evening, writes assets/world_parts/ichiraku.glb;
        with --render: DIR/front.png (the painting's camera), compare.png (its crop beside the painting's, x2),
        orbit.mp4 (10 s circling it)

build(collection) makes its objects: the planked front with its door bay, the stone step, the door (glass over a
slatted panel) in its frame, the noren (three cloth panels with folds, 一 and 楽), the lit lattice over the door, the
sign (a dark box, the bowl logo, 一楽ラーメン in neon), the two wall lanterns, and the room seen through the glass (its
counter, three stools, shelves with bowls and jars, its warm light).

Where things are: the front on X = 4.62 (zombie_sol.XR) from column 1115 (10.68 m; C's door ends there) to 1266 (7.83 m;
the arcade's plain wall begins); every part's outline from the painting's picture points (tools/world/right_common.py
puts them back on their plane), its depth set from the front. Colours: each surface's mean colour in the painting.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import right_common as rc                                   # noqa: E402
from right_common import XR, TR, on_x, d_of_col, sample, mat  # noqa: E402

PREFIX = 'ichiraku_'
D_FAR, D_NEAR = d_of_col(1115), d_of_col(1266)     # 10.68, 7.83
TOP = 4.05                                          # the shop's storey (the tall building stands on it)
WALL = 0.30
BAY = (d_of_col(1235), d_of_col(1153))              # the door bay: 8.29 .. 9.79 m
BAY_TOP = 2.66                                      # under the lit lattice (rows 475..486)
LAT_TOP = 3.02                                      # the lattice's top (rows 445..454)
INSET = 0.15                                        # the door's plane behind the front


def build(coll):
    P = rc.Part(PREFIX, coll)
    # ---- materials, sampled on the painting
    planks = mat('ichiraku_planks', sample((1238, 530, 1262, 700), 1.0), rough=0.8, wave=(6.0, 'Z'), noise=0.35)
    wall = mat('ichiraku_wall', sample((1118, 540, 1146, 700), 1.2), rough=0.9, noise=0.2)
    frame = mat('ichiraku_frame', sample((1226, 600, 1234, 720), 1.0), rough=0.6, wave=(10.0, 'Z'), noise=0.3)
    panel = mat('ichiraku_door_panel', sample((1170, 670, 1220, 725), 1.6), rough=0.6, wave=(14.0, 'Z'), noise=0.3)
    glass = mat('ichiraku_glass', (0.8, 0.75, 0.7), rough=0.05, transmission=1.0)
    stone = mat('ichiraku_step', sample((1170, 738, 1225, 748), 0.8), rough=0.9, noise=0.3)
    noren = mat('ichiraku_noren', sample((1155, 530, 1220, 585), 1.2), rough=0.95, noise=0.25, noise_scale=12.0,
                emit=sample((1155, 530, 1220, 585), 1.0), strength=0.6)
    noren_ink = mat('ichiraku_noren_ink', (0.75, 0.55, 0.55), rough=0.9, emit=(0.6, 0.4, 0.4), strength=0.4)
    lattice = mat('ichiraku_lattice', sample((1165, 458, 1215, 478), 0.5), rough=0.6)
    glow = mat('ichiraku_glow', (1.0, 0.55, 0.25), emit=(1.0, 0.62, 0.3), strength=14.0)
    board = mat('ichiraku_sign_board', sample((1150, 410, 1230, 425), 1.0), rough=0.7, noise=0.2)
    neon = mat('ichiraku_neon', (1.0, 0.25, 0.1), emit=(1.0, 0.22, 0.06), strength=1.4)
    logo = mat('ichiraku_logo', (1.0, 0.85, 0.5), emit=(1.0, 0.75, 0.4), strength=0.9)
    bowl = mat('ichiraku_logo_bowl', (0.5, 0.08, 0.03), rough=0.5, emit=(0.6, 0.1, 0.03), strength=0.5)
    steel = mat('ichiraku_lantern_steel', (0.05, 0.05, 0.06), rough=0.4, metal=0.8)
    lamp = mat('ichiraku_lantern_glass', (1.0, 0.8, 0.6), emit=(1.0, 0.6, 0.3), strength=0.9)
    room = mat('ichiraku_room_wall', (0.55, 0.32, 0.16), rough=0.9, noise=0.25)
    wood = mat('ichiraku_counter', (0.45, 0.24, 0.1), rough=0.5, wave=(8.0, 'Y'), noise=0.3)
    red = mat('ichiraku_stool', (0.5, 0.05, 0.03), rough=0.5)
    cream = mat('ichiraku_bowls', (0.85, 0.8, 0.7), rough=0.3)
    jar = mat('ichiraku_jars', (0.35, 0.15, 0.06), rough=0.3)

    # ---- the front: the wall (with its door bay cut out), its planks
    P.box('wall_far', XR, XR + WALL, BAY[1], D_FAR, TR, TOP, wall)
    P.box('wall_near', XR, XR + WALL, D_NEAR, BAY[0], TR, TOP, wall)
    P.box('wall_over', XR, XR + WALL, BAY[0], BAY[1], LAT_TOP, TOP, wall)
    pw, gap, t = 0.11, 0.012, 0.02
    for zone, (d0, d1, h0, h1) in enumerate([(BAY[1], D_FAR, TR, TOP), (D_NEAR, BAY[0], TR, TOP),
                                            (BAY[0], BAY[1], LAT_TOP, TOP)]):
        n = max(1, int((d1 - d0) / (pw + gap)))
        step = (d1 - d0) / n
        for i in range(n):
            P.box('plank_%d_%02d' % (zone, i), XR - t, XR, d0 + i * step + gap / 2, d0 + (i + 1) * step - gap / 2,
                  h0, h1, planks)

    # ---- the lit lattice over the door: a frame, slats, light behind them
    P.box('lattice_frame_top', XR - 0.04, XR + 0.05, BAY[0], BAY[1], LAT_TOP - 0.04, LAT_TOP, frame)
    P.box('lattice_frame_bottom', XR - 0.04, XR + 0.05, BAY[0], BAY[1], BAY_TOP, BAY_TOP + 0.04, frame)
    P.box('lattice_glow', XR + 0.06, XR + 0.08, BAY[0], BAY[1], BAY_TOP, LAT_TOP, glow)
    n = 26
    for i in range(n + 1):
        d = BAY[0] + (BAY[1] - BAY[0]) * i / n
        P.box('lattice_slat_%02d' % i, XR - 0.02, XR + 0.03, d - 0.012, d + 0.012, BAY_TOP, LAT_TOP, lattice)

    # ---- the door bay: its head, its posts, the door (glass over a slatted panel), the step
    P.box('bay_head', XR - 0.03, XR + INSET, BAY[0], BAY[1], 2.36, BAY_TOP, frame)
    post_far = (d_of_col(1163), BAY[1])
    post_near = (BAY[0], d_of_col(1224))
    P.box('bay_post_far', XR - 0.03, XR + INSET + 0.05, post_far[0], post_far[1], TR, 2.36, frame)
    P.box('bay_post_near', XR - 0.03, XR + INSET + 0.05, post_near[0], post_near[1], TR, 2.36, frame)
    xd = XR + INSET
    g0, g1 = post_near[1], post_far[0]
    P.box('door_rail_bottom', xd, xd + 0.05, g0, g1, 0.20, 0.26, frame)
    P.box('door_panel', xd + 0.01, xd + 0.04, g0, g1, 0.26, 0.98, panel)
    for i in range(1, 12):
        d = g0 + (g1 - g0) * i / 12
        P.box('door_panel_slat_%02d' % i, xd - 0.005, xd + 0.01, d - 0.008, d + 0.008, 0.30, 0.95, frame)
    P.box('door_rail_mid', xd - 0.01, xd + 0.05, g0, g1, 0.98, 1.04, frame)
    P.box('door_glass', xd + 0.02, xd + 0.03, g0, g1, 1.04, 2.30, glass)
    P.box('door_rail_top', xd, xd + 0.05, g0, g1, 2.30, 2.36, frame)
    P.box('door_stile', xd - 0.01, xd + 0.05, 0.5 * (g0 + g1) - 0.02, 0.5 * (g0 + g1) + 0.02, 0.26, 2.30, frame)
    P.box('step', XR - 0.25, XR + INSET, BAY[0] - 0.06, BAY[1] + 0.06, TR, 0.21, stone)

    # ---- the noren: three cloth panels under a rod, folded, 一 and 楽 on them (painted at rows 505..592)
    xn = XR - 0.05
    nd0, nd1 = d_of_col(1224, xn), d_of_col(1150, xn)
    n_top, n_bot = 2.34, 1.63
    P.cylinder('noren_rod', (xn, 2.36), 0.012, nd0 - 0.05, nd1 + 0.05, steel, seg=8, axis='Y')   # (centre (X, H), along D)
    for k in range(3):
        a, b = nd0 + (nd1 - nd0) * k / 3 + 0.006, nd0 + (nd1 - nd0) * (k + 1) / 3 - 0.006
        nu, nv = 14, 8
        v, f = [], []
        for j in range(nv + 1):
            h = n_top - (n_top - n_bot) * j / nv
            for i in range(nu + 1):
                d = a + (b - a) * i / nu
                fold = 0.018 * math.sin(i / nu * math.pi * 4) * (0.4 + 0.6 * j / nv)
                v.append((xn + fold, d, h))
        for j in range(nv):
            for i in range(nu):
                q = j * (nu + 1) + i
                f.append([q, q + 1, q + nu + 2, q + nu + 1])
        o = P.mesh('noren_%d' % (k + 1), v, f, noren, smooth=True)
        sol = o.modifiers.new('cloth', 'SOLIDIFY')
        sol.thickness = 0.006
    P.text('noren_ichi', '一', 0.40, noren_ink, on_x(1177, 568, xn - 0.03), extrude=0.003, align='LEFT')
    P.text('noren_raku', '楽', 0.40, noren_ink, on_x(1204, 568, xn - 0.03), extrude=0.003, align='LEFT')

    # ---- the sign: a dark box out of the front (its face's corners at x3: (1113, 381) (1247, 333) (1237, 402)
    # (1113, 433)), the bowl logo, the neon lettering
    xs = XR - 0.25
    face = [on_x(1113.3, 433.3, xs), on_x(1236.7, 401.7, xs), on_x(1247.0, 333.0, xs), on_x(1113.3, 381.0, xs)]
    back = [(XR, p.y, p.z) for p in face]
    P.hexa('sign_box', face, back, board)
    lc = on_x(1130, 411, xs - 0.01)
    P.cylinder('sign_logo', (lc.y, lc.z), 0.14, xs - 0.03, xs, logo, seg=32, axis='X')
    P.cylinder('sign_logo_bowl', (lc.y, lc.z - 0.025), 0.065, xs - 0.045, xs - 0.03, bowl, seg=24, axis='X', r1=0.05)
    P.text('sign_neon', '一楽ラーメン', 0.85, neon, on_x(1145, 428, xs - 0.02), extrude=0.02, tilt=math.radians(5.0),
           spacing=1.05)

    # ---- the two wall lanterns: a curved arm from the front, a hood, a warm glass bell (centres (1131, 509), (1241, 480))
    for k, (cx, cy) in enumerate([(1131.0, 509.0), (1241.0, 480.0)]):
        c = on_x(cx, cy, XR - 0.32)
        P.cylinder('lantern_%d_bell' % (k + 1), (c.x, c.y), 0.05, c.z - 0.07, c.z + 0.05, lamp, seg=16, r1=0.035)
        P.cylinder('lantern_%d_hood' % (k + 1), (c.x, c.y), 0.065, c.z + 0.05, c.z + 0.09, steel, seg=16, r1=0.015)
        pts = []
        for i in range(9):
            u = i / 8
            pts.append((c.x + (XR - c.x) * min(1, u * 1.3), c.y, c.z + 0.09 + 0.18 * math.sin(u * math.pi * 0.8)))
        for i in range(8):
            (x0, d0, z0), (x1, d1, z1) = pts[i], pts[i + 1]
            P.box('lantern_%d_arm_%d' % (k + 1, i), min(x0, x1) - 0.008, max(x0, x1) + 0.008, d0 - 0.008, d0 + 0.008,
                  min(z0, z1) - 0.008, max(z0, z1) + 0.008, steel)
        P.light('lantern_%d_light' % (k + 1), 'POINT', (c.x, c.y, c.z - 0.01), 10.0, (1.0, 0.7, 0.4), size=0.04)

    # ---- the room behind the glass: walls turned in, the counter, three stools, shelves with bowls and jars
    rx0, rx1, rd0, rd1, rh = XR + WALL, 5.95, 8.4, 10.6, 2.8      # (a narrow shop: the arcade's room is beside it)
    v = [(x, d, h) for h in (TR, rh) for d in (rd0, rd1) for x in (rx0, rx1)]
    f = [[0, 2, 3, 1], [4, 5, 7, 6], [0, 1, 5, 4], [2, 6, 7, 3], [1, 3, 7, 5]]       # open toward the street
    o = P.mesh('room', v, f, room)
    for poly in o.data.polygons:                                                     # (turned in)
        poly.flip()
    # (seen through the glass: the counter across the room, face on, the stools before it, the shelves behind)
    P.box('counter', rx0 + 0.05, rx1 - 0.05, 9.85, 10.15, TR, 1.0, wood)
    P.box('counter_top', rx0 + 0.02, rx1 - 0.02, 9.78, 10.2, 1.0, 1.05, wood)
    for i, x in enumerate((5.15, 5.6)):
        P.cylinder('stool_%d_seat' % (i + 1), (x, 9.5), 0.17, 0.62, 0.68, red, seg=20)
        P.cylinder('stool_%d_leg' % (i + 1), (x, 9.5), 0.03, TR, 0.62, steel, seg=8)
        P.cylinder('stool_%d_foot' % (i + 1), (x, 9.5), 0.14, TR, TR + 0.02, steel, seg=16)
    for j, h in enumerate((1.45, 1.85)):
        P.box('shelf_%d' % (j + 1), rx0 + 0.1, rx1 - 0.1, rd1 - 0.3, rd1, h - 0.03, h, wood)
        for i in range(5):
            x = rx0 + 0.15 + i * 0.2
            if (i + j) % 3:
                P.cylinder('bowl_%d_%d' % (j, i), (x, rd1 - 0.15), 0.08, h, h + 0.07, cream, seg=14, r1=0.1)
            else:
                P.cylinder('jar_%d_%d' % (j, i), (x, rd1 - 0.15), 0.06, h, h + 0.18, jar, seg=12)
    P.cylinder('pendant_cord', (5.3, 9.9), 0.006, 2.35, rh, steel, seg=6)
    P.cylinder('pendant_shade', (5.3, 9.9), 0.16, 2.25, 2.35, lamp, seg=20, r1=0.05)
    P.light('room_light', 'AREA', (5.4, 9.4, rh - 0.05), 90.0, (1.0, 0.62, 0.32), size=1.2)
    P.light('sign_glow', 'AREA', (XR - 0.6, 9.0, 3.5), 8.0, (1.0, 0.35, 0.15), size=1.5,
            rot=(0, -math.pi / 2, 0))
    return P


if __name__ == '__main__':
    sc, cam, coll = rc.scene_setup()
    build(coll)
    rc.export(coll, 'ichiraku')
    out = rc.args()
    if out:
        rc.render_proofs(sc, cam, coll, (1090, 320, 1280, 770), out, center=(4.7, 9.2, 1.9), radius=6.5,
                         frames=0 if '--front' in sys.argv else 240)
