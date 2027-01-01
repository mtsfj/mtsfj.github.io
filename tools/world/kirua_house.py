"""Kirua's red wooden house on the left of the street, in 3D: the whole building (both of its parts, all sides, the
roofs, the rooms), built with the street's kit (tools/world/kit.py, copied as it is from claude/world-kit at 05815ca).

    blender -b --factory-startup -P tools/world/kirua_house.py -- [--out DIR] [--preview] [--only front,close,...]

builds it under the painting's camera and the kit's dusk, exports assets/world_parts/kirua_house.glb and renders the
proofs in DIR (front, compare, close, back, views, orbit, and interior.png: each opening of the painting x4 beside the
same crop of the render).

THE GROUND FLOOR'S BOX (agreed with claude/world-left, which builds the dagashi-ya there): x -10.90 .. -5.40,
y 9.38 .. 13.70, z 0.15 .. 2.45. This house leaves it empty (a dark void under its first floor) and starts at z 2.45.

Measured on the painting (camera B, 1456 x 816, principal point (700, 615), f 959.5 px; a point (x, y, z) is seen at
column 700 + 959.5 x / y, row 615 - 959.5 (z - 1.41) / y):
- the lower (main) house: its street face x -5.35 (world-left's measure), its near end y 9.38 (its corner column 153;
  the 12 cm of its near end that the street sees, columns 140-153, as the wing's face is set back at x -5.47), its far
  end y 13.70 (column 325.5); the wall meets the soffit on the line (159, 84)-(326, 245): z 6.68; the eave's gutter on
  the line to (373, 263); the roof's return at the near end: a level eave and gutter at rows 62-80, columns 141-205;
- the wing (higher, nearer, off the frame on the left): its face x -5.47, its far end y 9.38 (the corner post and the
  downpipe at columns 133-143), its eave ending at (186, 48), its downpipe's elbow ending at (185, 45); a slate header
  board on the line (6, 3)-(88, 72) (z 6.25) and a small lit lattice at columns 57-78, rows 72-92;
- the big window: its opening from column 216 (y 10.61) to 312 (y 13.23), its sill on (216, 317)-(312, 376) (z 4.71),
  its head under the roof's line (z 6.33); a navy post at columns 227-231 and an ochre pleated curtain left of it; the
  outer trim light salmon, the right reveal plum-brown;
- the room seen through it: the far wall at y 13.40 (the ceiling's cove on row 260: ceiling z 6.37), the round ceiling
  lamp at (280, 254), the framed picture at columns 242-290, rows 271-315, the monitor (columns 231-270, rows 319-345;
  violet), the desk top on rows 350-354 (z 5.0) up to the right reveal, a speaker at columns 275-281, books and a sheet
  at columns 291-302, walnut drawers;
- the wall screen at columns 235-324, rows 415-541 (y 11.04-13.55, z 2.50-3.75): its casing slate navy, its picture a
  separate panel (kirua_house_screen_display), the clips' face;
- the far end's downpipe at column 329, its elbow a small box under the eave.
Colours: the kit's materials, from the painting's boxes (albedo: what looks, under the kit's dusk, as the poster does).
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy  # noqa: E402
import numpy as np  # noqa: E402
import kit  # noqa: E402

PART = 'kirua_house'
XW, XWING, XB = -5.35, -5.47, -10.90        # the lower house's street face, the wing's, the back
YN, YF, YW0 = 9.38, 13.70, 3.20             # the lower house's ends; the wing's near end (off the frame)
Z1, Z2, ZC, ZT = 2.45, 4.25, 6.37, 6.68     # first floor, second floor, the room's ceiling, the walls' top
XE, ZE = -4.75, 6.45                        # the lower house's street eave (on the line to (373, 263); its underside meets the wall at 6.68)
XEW, ZEW, ZTW = -5.22, 7.17, 7.28           # the wing's eave (to (186, 48)), its walls' top under its open eave
WIN = (10.61, 13.23, 4.71, 6.33)            # the big window: y0, y1, z0, z1
POST = 10.90                                # its navy post (columns 227-231)
SCREEN = (11.04, 13.55, 2.50, 3.75)
YR = 13.40                                  # the room's far wall
PITCH = 24.0


def depth_px(c, r, y):
    """the point at depth y seen at the painting's pixel (c, r)"""
    return ((c - kit.CX) * y / kit.F, y, kit.EYE + (kit.CY - r) * y / kit.F)


def mats():
    return dict(
        siding=kit.painted_wood('#d46a7c', under='#6a3a30', tone=.05, flakes=0, wear=.25, rough=.5, bump=.15, streaks=.12, splash=.5),
        siding_wing=kit.painted_wood('#e0807a', under='#6a3a30', tone=.05, flakes=0, wear=.25, rough=.5, bump=.15, streaks=.12, splash=.5),
        trim=kit.painted_wood('#f0b0b0', flakes=.05, wear=.35),
        post=kit.painted_wood('#1a1c2a', wear=.3),
        reveal=kit.plaster('#120a0e', grime=0, wear=0),
        navy=kit.painted_metal('#222a3a', wear=.3, rough=.3),
        black=kit.plaster('#050608', grime=0, wear=0),
        copper=kit.painted_metal('#6a3426', wear=.5, rough=.4),
        tile=kit.kawara('#4a5a78', rough=.28),
        soffit=kit.plaster('#06080a', grime=0, wear=0),
        slate=kit.painted_wood('#2a3040', wear=.3),
        corner=kit.painted_wood('#14161f', wear=.3),
        plinth=kit.concrete('#4a4650'),
        void=kit.plaster('#0c0c10', grime=0),
        room_wall=kit.plaster('#a8743e', grime=.25),
        ceiling=kit.plaster('#8a5a30', grime=.25),
        floor=kit.varnished_wood('#6a4630', wear=.3),
        walnut=kit.varnished_wood('#3a241a'),
        dark=kit.plastic('#060608', rough=.6),
        curtain=kit.fabric('#e0b884'),
        screen_case=kit.painted_metal('#232d3c', wear=.25),
    )


# ------------------------------------------------------------------------------------------------ walls
def siding(w, h, mat, openings=(), course=0.115, lean=20.0, thick=0.14, corners=True, at=(0, 0, 0), face='-Y', coll=None, seed=0, name='siding'):
    """lapped siding (下見板): one board per course, the whole width (no butt joints), each leaning out over the one
    under it so that its foot casts a dark line and its top edge catches the light; a dark core behind, the same boards
    inside. In the kit's frame: front towards -Y, x from -w/2, z from 0; openings [(x0, z0, x1, z1)]."""
    b = kit.Build(name, seed)
    core = kit.painted_metal((0.02, 0.018, 0.02), wear=0)
    shadow = kit.plaster('#2a0c16', grime=0, wear=0)
    lip = kit.painted_wood('#f0a0a0', wear=0, flakes=0)
    for xs, za, zb in kit._cells(w, h, [tuple(o) for o in openings]):
        b.box(xs[0] + 0.002, xs[1] - 0.002, 0.024, thick - 0.024, za, zb, core, 0)
    n = max(1, round(h / course)); bw = h / n
    for side in (0, 1):
        y0 = 0.0 if side == 0 else thick - 0.024
        for i in range(n):
            p = i * bw
            cuts = [(o[0], o[2]) for o in openings if o[1] < p + bw - 0.01 and o[3] > p + 0.01]
            m = kit.Matrix.Translation((0, y0 + (0.024 if side else 0), p)) @ kit.xform(rx=(lean if side == 0 else -lean))
            yy = (-0.024, 0) if side == 0 else (0, 0.024)
            for xa, xb in kit._spans(-w / 2, w / 2, cuts):
                b.box(xa + 0.001, xb - 0.001, yy[0], yy[1], 0, bw + 0.014, mat, 0.003, 0.001, 0, m=m)
                if side == 0 and i > 0:
                    # the painted rhythm: a dark shadow line under the board's foot, a lit lip on its edge
                    b.box(xa + 0.001, xb - 0.001, -0.03, -0.026, 0.0, 0.032, shadow, 0, m=m)
                    b.box(xa + 0.001, xb - 0.001, -0.0315, -0.0295, 0.032, 0.045, lip, 0, m=m)
    for sx in ((-1, 1) if corners else ()):
        x = sx * w / 2
        b.box(x - 0.05, x + 0.05, -0.085, thick + 0.085, 0, h, mat, 0.006, 0.001, 2)
    return b.done(at, face, coll)


def walls(c, M):
    """the four walls of both parts, as lapped siding on their own boards, with their openings"""
    o = []
    mid = (YN + YF) / 2
    loc = lambda y: y - mid                                   # (u along the street wall from its middle; face '+X')
    win = (loc(WIN[0]), WIN[2] - Z1, loc(WIN[1]), WIN[3] - Z1)
    o.append(siding(YF - YN, ZT - Z1, mat=M['siding'], thick=.14, openings=[win],
                             at=(XW, mid, Z1), face='+X', coll=c, seed=1, name=PART + '_street_wall'))
    # the back (face -X: u runs towards -Y), from the ground: a back door, windows on both floors of both parts
    bmid = (YW0 + YF) / 2
    bl = lambda y: -(y - bmid)
    back_ops = [(12.55, 11.65, 0.15, 2.20), (13.3, 12.2, 3.05, 4.0), (10.9, 9.8, 3.05, 4.0), (11.4, 9.9, 4.75, 6.0),
                (13.2, 12.3, 4.85, 5.9), (8.3, 7.2, 3.1, 4.05), (6.2, 5.0, 4.8, 5.95), (5.4, 4.4, 0.85, 1.85)]
    back_ops = [(min(bl(a), bl(b)), z0 - 0.15, max(bl(a), bl(b)), z1 - 0.15) for a, b, z0, z1 in back_ops]
    o.append(siding(YF - YW0, ZT - 0.15, mat=M['siding'], thick=.14, openings=back_ops,
                             at=(XB, bmid, 0.15), face='-X', coll=c, seed=2, name=PART + '_back_wall'))
    # the far end (face +Y: u runs towards -X)
    fmid = (XB + XW) / 2
    fl = lambda x: -(x - fmid)
    far_ops = [(-6.4, -7.4, 3.05, 3.9), (-8.6, -9.6, 4.8, 5.8)]
    far_ops = [(min(fl(a), fl(b)), z0 - Z1, max(fl(a), fl(b)), z1 - Z1) for a, b, z0, z1 in far_ops]
    o.append(siding(XW - XB, ZT - Z1, mat=M['siding'], thick=.14, openings=far_ops,
                             at=(fmid, YF, Z1), face='+Y', coll=c, seed=3, name=PART + '_far_wall'))
    # the 12 cm of the lower house's near end the street sees: boards round the corner
    o.append(siding(XW - XWING - 0.01, ZT - Z1, mat=M['siding'], thick=.10, corners=False,
                             at=((XW + XWING) / 2, YN, Z1), face='-Y', coll=c, seed=4, name=PART + '_near_strip'))
    # the wing: its street wall (the lattice, two windows), its near end (a side door), its far end over the lower roof
    wmid = (YW0 + YN) / 2
    wl = lambda y: y - wmid
    wing_ops = [(wl(8.16), 5.89 - Z1, wl(8.44), 6.14 - Z1), (wl(4.6), 3.1 - Z1, wl(5.8), 4.0 - Z1), (wl(4.6), 4.8 - Z1, wl(5.8), 5.6 - Z1)]
    o.append(siding(YN - YW0, ZTW - Z1, mat=M['siding_wing'], thick=.14, openings=wing_ops,
                             at=(XWING, wmid, Z1), face='+X', coll=c, seed=5, name=PART + '_wing_street_wall'))
    nmid = (XB + XWING) / 2
    near_ops = [(-7.4, -6.3, 3.1, 4.0), (-9.6, -8.6, 4.8, 5.7), (-8.6, -7.7, 0.15, 2.2)]
    near_ops = [(x0 - nmid, z0 - 0.15, x1 - nmid, z1 - 0.15) for x0, x1, z0, z1 in near_ops]
    o.append(siding(XWING - XB, ZTW - 0.15, mat=M['siding_wing'], thick=.14, openings=near_ops,
                             at=(nmid, YW0, 0.15), face='-Y', coll=c, seed=6, name=PART + '_wing_near_wall'))
    o.append(siding(XWING - XB, ZTW - ZT + 0.1, mat=M['siding_wing'], thick=.12,
                             at=((XB + XWING) / 2, YN, ZT - 0.1), face='+Y', coll=c, seed=7, name=PART + '_wing_far_wall'))
    # the frame: the ground floor's box left to the dagashi-ya (a dark void), the first floor's beam, plinths, posts,
    # the wing's slate header
    b = kit.Build(PART + '_frame', 1)
    b.box(XB + 0.15, XW - 0.4, YN + 0.05, YF - 0.05, 0.15, Z1 - 0.22, M['void'], 0)
    b.box(XB, XW + 0.02, YN - 0.02, YF + 0.02, Z1 - 0.22, Z1, M['soffit'], .01)
    b.box(XB - 0.05, XWING + 0.05, YW0 - 0.05, YN, 0.0, 0.42, M['plinth'], .01)
    b.box(XB - 0.05, XB + 0.1, YN, YF + 0.05, 0.0, 0.42, M['plinth'], .01)
    b.box(XWING - 0.02, XWING + 0.04, YN - 0.06, YN, Z1 - 0.2, ZTW, M['siding_wing'], .006)
    b.box(XW - 0.02, XW + 0.06, YF - 0.08, YF + 0.02, Z1 - 0.2, ZT, M['corner'], .006)
    b.box(XB - 0.06, XB + 0.02, YF - 0.08, YF + 0.02, 0.15, ZT, M['corner'], .006)
    b.box(XB - 0.06, XB + 0.02, YW0 - 0.02, YW0 + 0.06, 0.15, ZTW, M['corner'], .006)
    b.box(XWING - 0.02, XWING + 0.06, YW0 - 0.02, YW0 + 0.06, 0.15, ZTW, M['corner'], .006)
    b.box(XWING, XWING + 0.07, YW0, YN - 0.1, 6.17, 6.33, M['slate'], .01)
    for z in (Z1 - 0.02, Z2 - 0.06):                                                      # belt boards between the floors
        b.box(XB - 0.09, XB, YW0, YF, z, z + 0.1, M['slate'], .01)
        b.box(XB, XW, YF, YF + 0.09, z, z + 0.1, M['slate'], .01)
        b.box(XB, XWING, YW0 - 0.09, YW0, z, z + 0.1, M['slate'], .01)
    b.box(XB - 0.06, XB, YW0, YF, 0.42, 0.5, M['slate'], .008)                            # the skirting over the plinth
    o.append(b.done(coll=c))
    o.append(kit.shutter(YN - YW0 - 0.6, 2.05, colour='#3a3c48', down=1.0, at=(XWING, wmid, 0.15), face='+X', coll=c, name=PART + '_wing_shutter'))
    return o


# ------------------------------------------------------------------------------------------------ the big window and its room
def big_window(c, M):
    o = []
    y0, y1, z0, z1 = WIN
    b = kit.Build(PART + '_big_window', 2)
    t = 0.085
    # the outer trim (light salmon, thin), the reveals (plum-brown), the sill, the navy post and head rail
    b.box(XW, XW + 0.09, y0 - t, y0, z0 - t, z1 + t, M['trim'], .006)
    b.box(XW, XW + 0.09, y1, y1 + t, z0 - t, z1 + t, M['trim'], .006)
    b.box(XW, XW + 0.09, y0, y1, z1, z1 + t, M['trim'], .006)
    b.box(XW - 0.02, XW + 0.10, y0 - t, y1 + t, z0 - 0.045, z0, M['trim'], .006)
    b.box(XW - 0.17, XW + 0.09, y1 - 0.02, y1 + 0.01, z0, z1, M['reveal'], .003)
    b.box(XW - 0.17, XW + 0.09, y0 - 0.01, y0 + 0.02, z0, z1, M['reveal'], .003)
    b.box(XW - 0.17, XW + 0.09, y0, y1, z1 - 0.02, z1, M['reveal'], .003)
    b.box(XW - 0.17, XW + 0.09, y0, y1, z0, z0 + 0.02, M['reveal'], .003)
    b.box(XW - 0.06, XW + 0.02, POST - 0.03, POST + 0.03, z0, z1, M['post'], .003)

    def pleat(u, v):                                          # the ochre curtain between the left jamb and the post
        return (XW - 0.09 - 0.012 * (1 + np.sin(u * 6 * np.pi)), y0 + 0.03 + u * (POST - y0 - 0.06), z0 + 0.02 + v * (z1 - z0 - 0.06))
    b.sheet(pleat, 96, 6, M['curtain'], thick=0.004)
    o.append(b.done(coll=c))
    # the room: floor and its planks, ceiling and its cove, ochre walls, the round lamp and its light
    r = kit.Build(PART + '_room', 3)
    xi, xr = XW - 0.15, -9.0
    yi0 = y0 - 0.25
    r.box(xr, xi, yi0, YR, Z2 - 0.02, Z2, M['floor'], .002)
    r.box(xr, xi, yi0, YR, ZC, ZC + 0.03, M['ceiling'], .002)
    r.box(xr, xi, YR, YR + 0.05, Z2, ZC, M['room_wall'], .002)
    r.box(xr - 0.05, xr, yi0, YR, Z2, ZC, M['room_wall'], .002)
    r.box(xr, xi, yi0 - 0.05, yi0, Z2, ZC, M['room_wall'], .002)
    r.box(xr, xi, YR - 0.05, YR, ZC - 0.04, ZC, M['walnut'], .002)
    for k in range(12):
        x = xr + 0.3 + k * 0.3
        r.box(x, x + 0.004, yi0, YR, Z2, Z2 + 0.002, M['walnut'], 0)
    lp = depth_px(280, 254, 13.18)
    r.cyl((lp[0], lp[1], ZC - 0.025), 0.06, 0.025, kit.emissive('#e8b040', 0.9), seg=20)
    r.light((lp[0], lp[1], ZC - 0.12), 45, (1.0, 0.66, 0.32), size=0.25)
    r.light((-7.0, 12.2, ZC - 0.25), 60, (1.0, 0.60, 0.28), size=0.8)
    r.light((XW - 0.8, 11.6, ZC - 0.5), 30, (1.0, 0.62, 0.30), size=0.6)
    r.light((XW - 1.2, 12.9, 5.3), 35, (1.0, 0.64, 0.32), size=0.8)
    r.light((XW - 0.45, 13.1, 5.6), 20, (1.0, 0.64, 0.32), size=0.3)
    r.light((XW - 0.6, POST - 0.15, 5.6), 12, (1.0, 0.60, 0.28), size=0.2)
    r.light((XW - 0.25, (y0 + y1) / 2, 5.0), 15, (1.0, 0.62, 0.30), size=0.8)
    # the picture on the far wall: near-black frame, ochre mat, a painted mountain with its snow, clouds, trees
    pa = depth_px(242, 315, YR - 0.01); pb = depth_px(290, 271, YR - 0.01)
    r.box(pa[0], pb[0], YR - 0.05, YR, pa[2], pb[2], M['dark'], .006)
    cx0, cx1, cz0, cz1 = pa[0] + 0.045, pb[0] - 0.045, pa[2] + 0.045, pb[2] - 0.045
    yy = YR - 0.052

    def flat(poly, mat, dy):
        V = np.array([(cx0 + u * (cx1 - cx0), yy - dy, cz0 + v * (cz1 - cz0)) for u, v in poly])
        r.add(V, [list(range(len(V)))[::-1]], mat)
    r.box(cx0, cx1, yy - 0.001, yy, cz0, cz1, kit.plaster('#3a2630', grime=0), 0)
    flat([(0.0, 0.5), (0.3, 0.47), (0.7, 0.53), (1.0, 0.48), (1.0, 0.6), (0.6, 0.64), (0.25, 0.58), (0.0, 0.62)], kit.emissive('#a8582a', 0.18), 0.0015)
    for (u, v, w) in ((0.15, 0.78, 0.3), (0.55, 0.85, 0.45), (0.85, 0.74, 0.25)):
        flat([(u - w / 2, v - 0.05), (u + w / 2, v - 0.04), (u + w / 2.3, v + 0.05), (u, v + 0.08), (u - w / 2.3, v + 0.05)], kit.plaster('#4a3a48', grime=0), 0.0035)

    flat([(0.0, 0.0), (0.0, 0.18), (0.25, 0.4), (0.5, 0.64), (0.56, 0.6), (0.78, 0.38), (1.0, 0.25), (1.0, 0.0)], kit.plaster('#2a1c20', grime=0), 0.002)
    flat([(0.45, 0.56), (0.5, 0.64), (0.56, 0.6), (0.53, 0.55), (0.5, 0.58)], kit.plaster('#c8b8b0', grime=0), 0.003)
    flat([(0.0, 0.72), (0.3, 0.68), (0.55, 0.78), (0.8, 0.7), (1.0, 0.76), (1.0, 1.0), (0.0, 1.0)], kit.plaster('#2a2028', grime=0), 0.004)
    rg = np.random.default_rng(9)
    for k in range(14):
        u = 0.03 + k * 0.07 + rg.uniform(-0.02, 0.02)
        h = rg.uniform(0.12, 0.3)
        flat([(u - 0.04, 0.0), (u + 0.04, 0.0), (u + 0.02, h * 0.6), (u, h), (u - 0.025, h * 0.55)], kit.plaster('#141410', grime=0), 0.005)
    # the desk (up to the right reveal), its drawers, the monitor, a speaker, books and a sheet
    dz = 5.0
    da = depth_px(225, 352, 13.0)
    r.box(da[0], xi - 0.03, 12.55, YR - 0.02, dz - 0.04, dz, kit.varnished_wood('#8a5a38'), .004)
    r.box(da[0] + 0.15, da[0] + 0.65, 12.6, YR - 0.05, Z2, dz - 0.04, M['walnut'], .004)
    r.box(da[0], xi - 0.03, 12.55, 12.58, Z2, dz - 0.04, M['walnut'], .003)
    for k in range(3):
        zz = Z2 + 0.06 + k * 0.22
        r.box(da[0] + 0.17, da[0] + 0.63, 12.57, 12.6, zz, zz + 0.2, M['walnut'], .003)
        r.box(da[0] + 0.36, da[0] + 0.44, 12.555, 12.57, zz + 0.09, zz + 0.11, kit.bare_metal('#9a9aa0'), .002)
    r.box(da[0] + 0.05, da[0] + 0.1, 12.6, YR - 0.05, Z2, dz - 0.04, M['walnut'], .004)
    ma = depth_px(229, 347, 13.05); mb = depth_px(274, 315, 13.05)
    r.box(ma[0], mb[0], 13.05, 13.10, ma[2], mb[2], M['dark'], .006)
    sx0, sx1, sz0, sz1 = ma[0] + 0.025, mb[0] - 0.025, ma[2] + 0.025, mb[2] - 0.025
    r.box(sx0, sx1, 13.045, 13.05, sz0, sz1, kit.emissive('#6a28e8', 1.0), 0)
    r.box(sx0, sx1, 13.043, 13.045, sz0 + 0.30 * (sz1 - sz0), sz0 + 0.42 * (sz1 - sz0), kit.emissive('#c030b0', 1.0), 0)
    rng = np.random.default_rng(3)
    x = sx0
    while x < sx1 - 0.02:
        w = rng.uniform(0.02, 0.05); h = rng.uniform(0.05, 0.4) * (sz1 - sz0)
        r.box(x, min(sx1, x + w), 13.041, 13.043, sz0, sz0 + h, kit.emissive('#3a1a80', 1.2), 0)
        x += w
    r.box((ma[0] + mb[0]) / 2 - 0.03, (ma[0] + mb[0]) / 2 + 0.03, 13.07, 13.12, dz, ma[2], M['dark'], .004)
    sp = depth_px(278, 340, 12.9)
    r.box(sp[0] - 0.04, sp[0] + 0.04, 12.85, 12.95, dz, dz + 0.2, M['dark'], .006)
    bx = depth_px(296, 345, 12.8)[0]
    r.box(bx - 0.13, bx + 0.13, 12.75, 12.93, dz, dz + 0.035, M['dark'], .004)                 # a flat black device
    # what the painting does not show: a chair, the bed with its duvet and pillow, a rug, a loaded shelf, a wardrobe
    r.box(-7.4, -6.9, 12.0, 12.5, Z2 + 0.42, Z2 + 0.48, M['dark'], .01)
    r.box(-7.4, -6.9, 11.95, 12.0, Z2 + 0.48, Z2 + 1.0, M['dark'], .01)
    for dx, dy in ((-7.35, 12.05), (-6.95, 12.05), (-7.35, 12.45), (-6.95, 12.45)):
        r.box(dx - 0.015, dx + 0.015, dy - 0.015, dy + 0.015, Z2, Z2 + 0.42, kit.bare_metal(), .003)
    r.box(-8.95, -7.0, 10.4, 11.4, Z2, Z2 + 0.32, kit.varnished_wood('#5a3a28'), .01)
    r.box(-8.9, -7.05, 10.45, 11.35, Z2 + 0.32, Z2 + 0.5, kit.fabric('#6a7aa0'), .05)
    r.box(-8.85, -8.45, 10.55, 11.25, Z2 + 0.5, Z2 + 0.6, kit.fabric('#e0dcd0'), .04)
    r.box(-8.2, -6.4, 11.6, 12.8, Z2, Z2 + 0.012, kit.fabric('#8a3a30'), .002)
    r.box(-8.98, -8.7, 11.7, 12.9, Z2, Z2 + 1.9, M['walnut'], .01)
    for k in range(5):
        zz = Z2 + 0.1 + k * 0.38
        r.box(-8.97, -8.71, 11.72, 12.88, zz, zz + 0.02, M['walnut'], .003)
        x = 11.75
        while x < 12.85:
            w = rng.uniform(0.03, 0.06)
            r.box(-8.95, -8.75, x, x + w, zz + 0.02, zz + 0.02 + rng.uniform(0.18, 0.3),
                  kit.cardboard('#%02x%02x%02x' % tuple(int(v) for v in rng.integers(40, 160, 3))), .002)
            x += w + 0.005
    r.box(-8.98, -8.4, 10.67, 11.57, Z2, Z2 + 1.85, kit.varnished_wood('#6a4a34'), .01)
    for dy in (11.07, 11.17):
        r.box(-8.4, -8.37, dy - 0.01, dy + 0.01, Z2 + 0.9, Z2 + 1.1, kit.bare_metal(), .003)
    o.append(r.done(coll=c))
    return o


# ------------------------------------------------------------------------------------------------ the screen
def screen(c, M):
    y0, y1, z0, z1 = SCREEN
    b = kit.Build(PART + '_screen', 4)
    d = 0.15
    b.box(XW, XW + d, y0, y1, z0, z1, M['screen_case'], .02)
    for lo in ((y0, y0 + 0.07, z0, z1), (y1 - 0.07, y1, z0, z1), (y0, y1, z0, z0 + 0.07), (y0, y1, z1 - 0.07, z1)):
        b.box(XW + d - 0.005, XW + d + 0.02, lo[0], lo[1], lo[2], lo[3], M['screen_case'], .008)
    for k in range(8):
        zz = z0 + 0.3 + k * 0.08
        b.box(XW + 0.03, XW + 0.12, y1 - 0.002, y1 + 0.003, zz, zz + 0.03, M['dark'], 0)
        b.box(XW + 0.03, XW + 0.12, y0 - 0.003, y0 + 0.002, zz, zz + 0.03, M['dark'], 0)
    b.tube([(XW + 0.05, y1 - 0.3, z0 + 0.05), (XW + 0.05, y1 - 0.3, z0 - 0.25), (XW + 0.01, y1 - 0.3, z0 - 0.35)], 0.012, M['dark'], 8)
    o = [b.done(coll=c)]
    s = kit.Build(PART + '_screen_display', 5)       # the clips' face: fine horizontal scanlines, a soft bluish glow
    sy0, sy1, sz0, sz1 = y0 + 0.07, y1 - 0.07, z0 + 0.07, z1 - 0.07
    s.box(XW + d + 0.001, XW + d + 0.006, sy0, sy1, sz0, sz1, kit.emissive('#6a88a8', 0.45), 0)
    z = sz0
    while z < sz1:
        s.box(XW + d + 0.006, XW + d + 0.007, sy0, sy1, z, z + 0.003, kit.emissive('#3a4a60', 0.35), 0)
        z += 0.012
    o.append(s.done(coll=c))
    return o


# ------------------------------------------------------------------------------------------------ roofs, eaves, gutters, pipes
def roofs(c, M):
    o = []
    run = (XE - (XB - (XW - XE))) / 2
    mid = (YN + YF + 0.35) / 2
    b = kit.Build(PART + '_eaves', 6)                # the soffits under the street eaves: dark boards, rafter tails
    for (x0, x1, ya, yb, z) in ((XW, XE, YN, YF + 0.35, ZE), (XWING, XEW, YW0 - 0.35, YN - 0.05, ZEW)):
        b.box(x1 - 0.06, x1 + 0.06, ya, yb, z - 0.40, z + 0.10, M['black'], .012)         # the heavy dark fascia
        zt = z + (x1 - x0) * 0.445
        b.add(np.array([(x0, ya, zt - 0.02), (x1, ya, z - 0.02), (x1, yb, z - 0.02), (x0, yb, zt - 0.02)]), [[0, 1, 2, 3]], M['soffit'])
    # the lower roof's return at the near corner: a level fascia and its gutter (rows 62-80, columns 141-205)
    b.box(XWING + 0.02, XE + 0.05, YN - 0.41, YN - 0.385, ZE + 0.04, ZE + 0.12, M['navy'], .004)
    b.tube([(XWING + 0.06, YN - 0.47, ZE + 0.05), (XE + 0.08, YN - 0.47, ZE + 0.05)], 0.04, M['copper'], 10)
    o.append(b.done(coll=c))
    o.append(kit.kawara_roof(YF + 0.35 - YN, run, PITCH, mat=M['tile'], both=True, gable=M['siding'], overhang=0.35,
                             at=(XE, mid, ZE), face='+X', coll=c, seed=11, name=PART + '_roof'))
    wrun = (XEW - (XB - (XWING - XEW))) / 2
    o.append(kit.kawara_roof(YN - YW0 + 0.35, wrun, PITCH, mat=M['tile'], both=True, gable=M['siding_wing'], overhang=0.35,
                             at=(XEW, (YW0 - 0.35 + YN) / 2, ZEW), face='+X', coll=c, seed=13, name=PART + '_wing_roof'))
    o.append(kit.pipes([[(XE + 0.06, YF + 0.05, ZE - 0.18), (XE + 0.06, YF + 0.05, ZE - 0.3), (XW + 0.09, YF - 0.1, ZE - 0.42), (XW + 0.09, YF - 0.1, Z1 - 0.15), (XW - 0.05, YF - 0.1, Z1 - 0.15)]],
                       r=0.04, mat=M['navy'], elbow=0.08, clips=0.9, coll=c, name=PART + '_downpipe_street'))
    hb2 = kit.Build(PART + '_street_hopper', 11)
    hb2.box(XE - 0.03, XE + 0.15, YF - 0.05, YF + 0.15, ZE - 0.2, ZE - 0.04, M['navy'], .01)
    o.append(hb2.done(coll=c))
    o.append(kit.gutter(YF + 0.35 - YN, ZE - 0.2, 1, mat=M['navy'], downpipe=False,
                        at=(XE + 0.06, mid, ZE - 0.02), face='+X', coll=c, name=PART + '_gutter'))
    o.append(kit.gutter(YN - YW0 + 0.35, ZEW - 0.2, 1, mat=M['navy'], downpipe=False,
                        at=(XEW + 0.06, (YW0 - 0.35 + YN) / 2, ZEW - 0.02), face='+X', coll=c, name=PART + '_wing_gutter'))
    o.append(kit.gutter(YF + 0.35 - YN, ZE - 0.2, -1, mat=M['navy'], setback=XW - XE,
                        at=(XB - (XW - XE) - 0.06, (YN + YF + 0.35) / 2, ZE - 0.02), face='-X', coll=c, name=PART + '_back_gutter'))
    o.append(kit.gutter(YN - YW0 + 0.35, ZEW - 0.2, 1, mat=M['navy'], setback=XWING - XEW,
                        at=(XB - (XWING - XEW) - 0.06, (YW0 - 0.35 + YN) / 2, ZEW - 0.02), face='-X', coll=c, name=PART + '_wing_back_gutter'))
    # the wing's downpipe down its far corner from its elbow at (185, 45); the far end's hopper box under the eave
    xp = XWING + 0.07
    o.append(kit.pipes([[(XEW + 0.07, YN - 0.42, ZEW - 0.07), (xp, YN - 0.12, ZEW - 0.32), (xp, YN - 0.12, 0.3), (xp + 0.2, YN - 0.12, 0.2)]],
                       r=0.032, mat=M['copper'], elbow=0.09, coll=c, name=PART + '_downpipe_wing'))
    hb = kit.Build(PART + '_wing_hopper', 10)
    hb.box(XEW - 0.02, XEW + 0.14, YN - 0.5, YN - 0.36, ZEW - 0.2, ZEW - 0.04, M['copper'], .01)
    o.append(hb.done(coll=c))
    return o


# ------------------------------------------------------------------------------------------------ the back and the sides
def cased(w, h, at, face, coll, name, casing='#c8a0a0', **kw):
    """kit.window, plus a proud casing round its opening (covering the boards' cut ends) and a sloped sill"""
    ob = kit.window(w, h, at=at, face=face, coll=coll, name=name, **kw)
    b = kit.Build(name + '_casing', 21)
    m = kit.painted_wood(casing, wear=.4, flakes=.05)
    t, d = 0.065, 0.085
    b.box(-w / 2 - t, -w / 2, -d, 0.0, 0.0, h + t, m, .006)
    b.box(w / 2, w / 2 + t, -d, 0.0, 0.0, h + t, m, .006)
    b.box(-w / 2 - t, w / 2 + t, -d, 0.0, h, h + t, m, .006)
    b.box(-w / 2 - t - 0.03, w / 2 + t + 0.03, -0.07, 0.0, -0.05, 0.0, m, .006)
    b.done(at=at, face=face, coll=coll)
    return ob


def back(c, M):
    o = []
    fr = kit.varnished_wood('#3a2430')
    for (y0, y1, z0, z1, lit, cur) in ((12.2, 13.3, 3.05, 4.0, '#c88a48', '#c8a070'), (9.8, 10.9, 3.05, 4.0, None, '#7a5a8a'),
                                       (9.9, 11.4, 4.75, 6.0, '#b87a40', '#a07040'), (12.3, 13.2, 4.85, 5.9, None, '#5a6a7a'),
                                       (7.2, 8.3, 3.1, 4.05, None, '#8a6040'), (5.0, 6.2, 4.8, 5.95, '#a87040', '#b09070')):
        o.append(cased(y1 - y0, z1 - z0, cols=2, rows=1, frame=fr, curtain=cur, lit=lit, room=0.35 if lit else 0.0, hood=True,
                            at=(XB, (y0 + y1) / 2, z0), face='-X', coll=c, name=PART + f'_back_window_{y0:.1f}_{z0:.1f}'))
    o.append(cased(1.0, 1.0, cols=1, rows=1, frame=fr, curtain='#7a8a9a', at=(XB, 4.9, 0.85), face='-X', coll=c, name=PART + '_wing_back_window'))
    for (x0, x1, z0, z1) in ((-7.4, -6.4, 3.05, 3.9), (-9.6, -8.6, 4.8, 5.8)):
        o.append(cased(x1 - x0, z1 - z0, cols=2, rows=1, frame=fr, curtain='#8a6a50', at=((x0 + x1) / 2, YF, z0), face='+Y', coll=c,
                            name=PART + f'_far_window_{z0:.1f}'))
    for (x0, x1, z0, z1) in ((-7.4, -6.3, 3.1, 4.0), (-9.6, -8.6, 4.8, 5.7)):
        o.append(cased(x1 - x0, z1 - z0, cols=2, rows=1, frame=fr, curtain='#a08060', at=((x0 + x1) / 2, YW0, z0), face='-Y', coll=c,
                            name=PART + f'_near_window_{z0:.1f}'))
    for (y0, y1, z0, z1) in ((4.6, 5.8, 3.1, 4.0), (4.6, 5.8, 4.8, 5.6)):
        o.append(cased(y1 - y0, z1 - z0, cols=2, rows=1, frame=fr, curtain='#9a7050', at=(XWING, (y0 + y1) / 2, z0), face='+X', coll=c,
                            name=PART + f'_wing_window_{z0:.1f}'))
    lw = kit.Build(PART + '_wing_lit_room', 12)
    lw.box(XWING - 0.2, XWING - 0.03, 8.14, 8.46, 5.87, 6.16, kit.emissive('#ffb860', 2.0), 0)
    lw.light((XWING - 0.25, 8.3, 6.0), 6, (1.0, 0.62, 0.3), size=0.1)
    o.append(lw.done(coll=c))
    lw2 = kit.Build(PART + '_wing_window_frame', 13)
    for (ya, yb, za, zb) in ((8.13, 8.16, 5.86, 6.17), (8.44, 8.47, 5.86, 6.17), (8.13, 8.47, 5.86, 5.89), (8.13, 8.47, 6.14, 6.17), (8.295, 8.315, 5.89, 6.14)):
        lw2.box(XWING - 0.02, XWING + 0.05, ya, yb, za, zb, kit.varnished_wood('#2a1a20'), .003)
    o.append(lw2.done(coll=c))
    o.append(kit.wooden_door(0.9, 2.05, mat='#4a3a44', style='panel', at=(XB, 12.1, 0.15), face='-X', coll=c, name=PART + '_back_door'))
    o.append(kit.step(1.1, 0.34, 0.15, at=(XB, 12.1, 0.0), face='-X', coll=c, name=PART + '_back_step'))
    o.append(kit.wall_lamp('cone', at=(XB, 12.85, 2.35), face='-X', coll=c, name=PART + '_back_lamp'))
    o.append(kit.awning(1.2, 0.55, 0.15, '#3a3a4a', at=(XB, 12.1, 2.38), valance=0.06, face='-X', coll=c, name=PART + '_back_canopy'))
    o.append(kit.wooden_door(0.9, 2.05, mat='#3a4a4a', style='half', lit='#d89850', at=(-8.15, YW0, 0.15), face='-Y', coll=c, name=PART + '_side_door'))
    o.append(kit.step(1.0, 0.32, 0.15, at=(-8.15, YW0, 0.0), face='-Y', coll=c, name=PART + '_side_step'))
    o.append(kit.ac_unit(at=(XB, 11.1, 2.55), face='-X', coll=c, name=PART + '_ac'))
    o.append(kit.pipes([[(0.3, -0.05, 0.3), (0.3, -0.05, 1.2), (0.3, 0.05, 1.2)]], r=0.025, mat='#d8d4cc',
                       at=(XB, 11.1, 2.55), face='-X', coll=c, name=PART + '_ac_pipes'))
    o.append(kit.electric_meter(at=(XB, 10.4, 1.6), face='-X', coll=c, name=PART + '_meter'))
    gb = kit.Build(PART + '_gas', 7)
    for k in range(2):
        gb.cyl((XB - 0.35, 13.0 + k * 0.42, 0.0), 0.17, 1.0, kit.painted_metal('#b8b2a8', wear=.5), seg=20)
        gb.cyl((XB - 0.35, 13.0 + k * 0.42, 1.0), 0.06, 0.12, kit.bare_metal(), seg=12)
    gb.tube([(XB - 0.35, 13.0, 1.12), (XB - 0.35, 13.0, 1.3), (XB - 0.04, 13.0, 1.3)], 0.014, kit.bare_metal(), 8)
    gb.box(XB - 0.32, XB, 9.9, 10.35, 1.2, 2.0, kit.painted_metal('#cfcac0', wear=.4), .02)
    gb.tube([(XB - 0.16, 10.0, 1.2), (XB - 0.16, 10.0, 0.6), (XB - 0.02, 10.0, 0.6)], 0.016, kit.bare_metal('#b07040'), 8)
    gb.tube([(XB - 0.16, 10.25, 1.2), (XB - 0.16, 10.25, 0.7), (XB - 0.02, 10.25, 0.7)], 0.016, kit.bare_metal('#b07040'), 8)
    o.append(gb.done(coll=c))
    o.append(kit.vent(kind='hood', at=(XB, 9.6, 5.2), face='-X', coll=c, name=PART + '_vent'))
    o.append(kit.pipes([[(0.0, -0.03, 0.4), (0.0, -0.03, 3.0)]], r=0.015, mat='#5a5a60', at=(XB, 10.15, 0.15), face='-X', coll=c, name=PART + '_conduit'))
    o.append(kit.balcony(1.9, 0.85, at=(XB, 10.65, Z2), face='-X', coll=c, name=PART + '_balcony'))
    lb = kit.Build(PART + '_laundry', 8)
    pole = XB - 0.55
    lb.cyl((pole, 9.7, Z2 + 1.6), 0.016, 1.9, kit.bare_metal(), seg=10, axis='Y')
    for k, (yy, w, col) in enumerate(((9.85, 0.42, '#e8e2d6'), (10.35, 0.36, '#6a8ab0'), (10.85, 0.5, '#d0a080'), (11.3, 0.3, '#e0d0d8'))):
        def cloth(u, v, yy=yy, w=w, k=k):
            return (pole + 0.02 * np.sin(u * 9.0 + v * 2.0), yy - w / 2 + u * w, Z2 + 1.58 - v * (0.55 + 0.1 * (k % 2)))
        lb.sheet(cloth, 10, 6, kit.fabric(col), thick=0.003)
        for pu in (0.1, 0.9):
            lb.box(pole - 0.01, pole + 0.01, yy - w / 2 + pu * w - 0.006, yy - w / 2 + pu * w + 0.006, Z2 + 1.55, Z2 + 1.65, kit.plastic('#3a8ad0'), .002)
    o.append(lb.done(coll=c))
    o.append(kit.potted_plant(0.75, 0.15, at=(XB - 0.35, 12.35, 0.0), flowers='#d05a6a', face='-X', coll=c, name=PART + '_plant1'))
    o.append(kit.potted_plant(0.55, 0.12, kind='tall', at=(XB - 0.35, 12.75, 0.0), face='-X', coll=c, seed=3, name=PART + '_plant2'))
    o.append(kit.crate(kind='plastic', at=(XB - 0.4, 9.4, 0.0), face='-X', coll=c, name=PART + '_crate1'))
    o.append(kit.crate(at=(XB - 0.4, 9.45, 0.29), face='-X', coll=c, seed=2, name=PART + '_crate2'))
    return o


def build(coll=None):
    c = coll
    if c is None:
        c = bpy.data.collections.new(PART)
        bpy.context.scene.collection.children.link(c)
    M = mats()
    walls(c, M)
    big_window(c, M)
    screen(c, M)
    roofs(c, M)
    back(c, M)
    return c


def interior_proof(out):
    """interior.png: each opening of the painting (the big window, the wing's lattice) x4 beside the same crop of the
    render (render left, painting right)"""
    f = os.path.join(out, 'front.png')
    if not os.path.exists(f):
        return
    r = kit.read_png(f)
    p = kit.read_png(os.path.join(kit.ASSETS, 'poster_settled.webp'))
    rows = []
    for (x0, y0, x1, y1) in ((205, 160, 330, 400), (45, 60, 100, 105)):
        a, b = r[y0:y1, x0:x1, :3], p[y0:y1, x0:x1, :3]
        gap = np.full((y1 - y0, 4, 3), 0.1, np.float32)
        rows.append(np.repeat(np.repeat(np.concatenate([a, gap, b], 1), 4, 0), 4, 1))
    w = max(x.shape[1] for x in rows)
    rows = [np.concatenate([x, np.zeros((x.shape[0], w - x.shape[1], 3), np.float32)], 1) for x in rows]
    kit.write_png(os.path.join(out, 'interior.png'), np.concatenate(rows, 0))


def main():
    a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    val = lambda f, d=None: a[a.index(f) + 1] if f in a else d
    kit.new_scene()
    kit.painting_camera()
    kit.evening_light(afterglow=1.5, fill=0.8)
    c = build()
    for o in bpy.context.scene.objects:
        o.select_set(False)
    for o in c.all_objects:
        if o.type in ('MESH', 'CURVE', 'FONT'):
            o.select_set(True)
            o['kind'] = 'solid'
    bpy.ops.export_scene.gltf(filepath=os.path.join(kit.ROOT, 'assets', 'world_parts', PART + '.glb'), export_format='GLB',
                              use_selection=True, export_extras=True, export_yup=True, export_apply=True,
                              export_materials='EXPORT', export_lights=False, export_cameras=False,
                              export_draco_mesh_compression_enable=True, export_draco_mesh_compression_level=6)
    out = val('--out')
    if out:
        only = val('--only')
        g = kit.paving(9.0, 12.5, wet=0.15, kerb=False, at=(-8.0, 2.4, -0.15), name='proof_ground')   # (the proofs' ground, not of the part)
        kit.render_proofs([c, g], out, (40, 0, 400, 600), preview='--preview' in a, only=set(only.split(',')) if only else None, face='+X', ground=False)
        interior_proof(out)


if __name__ == '__main__':
    main()
