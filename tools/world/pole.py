"""The street pole on the right, with its lamp: a real 3D model.

    blender -b --factory-startup -P tools/world/pole.py -- [--render DIR] [--samples N] [--frames N]

Builds the scene (the painting's camera, the evening), the pole into the collection 'pole', exports
assets/world_parts/pole.glb; with --render, writes DIR/front.png, DIR/compare.png and DIR/orbit.mp4.

Where it stands (the painting's camera; Blender axes: x right of the eye's line, y depth, z up):
- the pole: its foot on the right sidewalk 8.89 m down the street (tools/zombie_sol.py's OBST, its foot at row 751), its
  axis 3.19 m right of the eye's line (column 1044, the middle of its trace COCC in assets/street.js); a tapered spun
  concrete pole, 0.43 m across at the foot (46 px) to 0.38 m at the top (41 px), its top 6.65 m up (row 50) under a domed
  cap; its joints and bands where the painting draws them (rows 80, 267, 312, 422), a cable conduit up its face, a bolt;
- the lamp (tools/pole_lamp.py's constants, the same camera): its arm a 4.3 cm steel tube in the plane of the pole's axis
  square to the view, up from its foot (column 1010.5, row 227: 2.88 m right, 5.00 m up) to a bend, then rising 12
  degrees to the head's collar (column 918.3, row 153.6: 2.02 m, 5.68 m); two flat straps from it round the pole's two
  bands (rows 183 and 215); the head a pressed-steel hood 0.54 x 0.23 m, a stadium in plan, its rim 5.63 m up, its crown
  6.5 cm at the nose to 10.5 at the back, a milky lens 0.43 x 0.21 m bulging 4 cm under it, lit; a collar where the arm
  goes in.
Colours: the painting's (pole_lamp.py's palette: the hood's and arm's steel, the concrete's mean), fitted to the render.
"""
import math
import os
import sys

import bmesh
import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402

PX, PY = 3.19, 8.89                               # the pole's axis
R_FOOT, R_TOP, Z_TOP = 0.215, 0.19, 6.65
DF = 8.885 / C.F_PX                               # metres a pixel at the lamp's depth
ZC = 8.885                                        # the lamp's plane (its depth)


def sx(col):
    return (col - C.PPX) * DF


def sz(row):
    return C.EYE + (C.PPY - row) * DF


def pole_r(z):
    return R_FOOT + (R_TOP - R_FOOT) * z / Z_TOP


SAMPLES = {'concrete': (52, 56, 92), 'hood': (50, 54, 90), 'arm': (50, 54, 90), 'lens': (243, 120, 112)}
FIT = {'concrete': (110, 115, 160), 'steel': (110, 118, 165)}


def build(col):
    concrete = C.material('pole_concrete', FIT['concrete'], rough=0.85, noise=0.3, scale=5, kind='concrete', gain=1.0)
    steel = C.material('pole_steel', FIT['steel'], rough=0.4, metal=0.85, noise=0.06, kind='metal', gain=1.0)
    band = C.material('pole_band', (120, 125, 150), rough=0.35, metal=0.9, noise=0.05, kind='metal', gain=1.0)
    dark = C.material('pole_dark', (40, 42, 55), rough=0.5, metal=0.6, noise=0.05, kind='metal', gain=1.0)

    # ---- the pole: a tapered shaft (its foot into the sidewalk), its domed cap
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=40, radius1=R_FOOT, radius2=R_TOP, depth=Z_TOP + 0.2)
    bmesh.ops.translate(bm, vec=(PX, PY, (Z_TOP - 0.2) / 2), verts=bm.verts)
    C.mesh_object('pole_shaft', bm, [concrete], col, smooth=True)
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=40, v_segments=16, radius=R_TOP + 0.012)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < -0.001], context='VERTS')
    for v in bm.verts:
        v.co.z *= 0.45
    bmesh.ops.translate(bm, vec=(PX, PY, Z_TOP), verts=bm.verts)
    C.mesh_object('pole_cap', bm, [steel], col, smooth=True)
    C.cylinder('pole_cap_rim', (PX, PY, Z_TOP - 0.06), (PX, PY, Z_TOP + 0.005), R_TOP + 0.014, steel, col, seg=40)
    # its joints (thin raised rings) and the two bands the bracket clamps to
    for row in (80, 267, 312, 422):
        z = sz(row) if row != 80 else 6.36
        z = min(z, Z_TOP - 0.25)
        C.cylinder('pole_joint', (PX, PY, z - 0.012), (PX, PY, z + 0.012), pole_r(z) + 0.006, band, col, seg=40)
    for row in (183, 215):
        z = sz(row) - 0.02
        C.cylinder('pole_band', (PX, PY, z - 0.025), (PX, PY, z + 0.025), pole_r(z) + 0.01, band, col, seg=40)
    # a cable conduit up its face (toward the street and the eye), its saddles, and a bolt
    ang = math.atan2(-PY, -PX) - 0.22               # (a little left of the face toward the eye: column 1039)
    def on_face(z, off=0.012):
        r = pole_r(z) + off
        return (PX + r * math.cos(ang), PY + r * math.sin(ang), z)
    C.cylinder('pole_conduit', on_face(0.4), on_face(Z_TOP - 0.35), 0.014, steel, col, seg=12)
    for z in (1.0, 2.2, 3.4, 4.6, 5.8):
        a, b = on_face(z - 0.03, -0.01), on_face(z + 0.03, 0.03)
        C.box('pole_saddle', (min(a[0], b[0]) - 0.01, min(a[1], b[1]) - 0.01, z - 0.03),
              (max(a[0], b[0]) + 0.01, max(a[1], b[1]) + 0.01, z + 0.03), band, col)
    zb = sz(330)
    ab = math.atan2(-PY, -PX) - 0.15
    C.cylinder('pole_bolt', (PX + pole_r(zb) * math.cos(ab), PY + pole_r(zb) * math.sin(ab), zb),
               (PX + (pole_r(zb) + 0.025) * math.cos(ab), PY + (pole_r(zb) + 0.025) * math.sin(ab), zb), 0.018, dark, col, seg=8)
    # a footing ring where it enters the sidewalk
    C.cylinder('pole_foot', (PX, PY, 0.0), (PX, PY, 0.2), R_FOOT + 0.05, concrete, col, seg=40)
    # its number plate (on the side toward the sidewalk), riveted, its lettering modelled
    pa = math.atan2(-PY, -PX) + 0.9
    zp = 1.9
    rp = pole_r(zp) + 0.006
    cx, cy = PX + rp * math.cos(pa), PY + rp * math.sin(pa)
    plate = C.material('pole_plate', (205, 205, 200), rough=0.45, metal=0.3, kind='paint', gain=1.0)
    ink = C.material('pole_plate_ink', (30, 40, 90), rough=0.5, kind='plain', gain=1.0)
    ob = C.box('pole_plate', (-0.07, -0.006, -0.16), (0.07, 0.006, 0.16), plate, col, bevel=0.004)
    ob.location = (cx, cy, zp); ob.rotation_euler = (0, 0, pa + math.pi / 2)
    for k, txt in enumerate(('東', '12')):
        t = C.text('pole_plate_text_%d' % k, txt, 'Noto Sans CJK Regular.woff2' if k == 0 else 'Inter.woff2', 0.085, ink, col,
                   extrude=0.002, loc=(0, 0, 0), rot=(math.radians(90), 0, 0))
        t.parent = ob
        t.location = (0, -0.009, 0.06 - 0.12 * k)
        t.rotation_euler = (math.radians(90), 0, 0)
    # step bolts, staggered, high enough to be out of reach, as on any Japanese pole
    for k in range(6):
        z = 2.4 + 0.45 * k
        a = math.atan2(-PY, -PX) + (1.4 if k % 2 else -1.4) + math.pi
        r0 = pole_r(z)
        C.cylinder('pole_step', (PX + r0 * math.cos(a), PY + r0 * math.sin(a), z),
                   (PX + (r0 + 0.16) * math.cos(a), PY + (r0 + 0.16) * math.sin(a), z), 0.011, steel, col, seg=8)

    lamp(col, steel, band)


def lamp(col, steel, band):
    """The street lamp: its arm (a bent tube), the bracket's straps, the head (hood, lens, collar) and its light."""
    # the arm: up from its capped foot, a bend, then rising gently to the collar; points on the screen to 3D
    foot = (1010.5, 227.0)
    bend = [(1010.5, 192.0), (1010.5, 173.0), (994.0, 169.98), (976.0, 166.2)]
    end = (918.3, 153.6)
    pts = []
    # the vertical run
    for t in range(0, 6):
        pts.append((foot[0], foot[1] + (bend[0][1] - foot[1]) * t / 5))
    # the bend (a cubic Bezier through the given controls)
    p0, p1, p2, p3 = bend
    for k in range(1, 13):
        t = k / 12
        u = 1 - t
        pts.append((u ** 3 * p0[0] + 3 * u * u * t * p1[0] + 3 * u * t * t * p2[0] + t ** 3 * p3[0],
                    u ** 3 * p0[1] + 3 * u * u * t * p1[1] + 3 * u * t * t * p2[1] + t ** 3 * p3[1]))
    for k in range(1, 7):
        t = k / 6
        pts.append((p3[0] + (end[0] - p3[0]) * t, p3[1] + (end[1] - p3[1]) * t))
    path = [(sx(x), ZC, sz(y)) for x, y in pts]
    r = 2.3 * DF
    circle = [(r * math.cos(u * math.pi / 8), r * math.sin(u * math.pi / 8)) for u in range(16)]
    C.sweep('lamp_arm', circle, path, steel, col)
    C.cylinder('lamp_arm_cap', (sx(foot[0]), ZC, sz(foot[1]) - 0.015), (sx(foot[0]), ZC, sz(foot[1]) + 0.01), r + 0.006,
               steel, col, seg=16)
    # the bracket: two flat straps from the arm to the pole's bands, a collar round the arm at each
    ax = sx(foot[0])
    for row in (184.5, 216.5):
        z = sz(row) - 0.02
        pr = pole_r(z) + 0.01
        # the strap: a flat bar from the arm to the pole, then round the pole as a band (the band itself)
        C.box('lamp_strap', (ax, ZC - 0.012, z - 0.018), (PX - pr * 0.9, ZC + 0.012, z + 0.018), band, col)
        C.cylinder('lamp_strap_collar', (ax, ZC, z - 0.025), (ax, ZC, z + 0.025), r + 0.008, band, col, seg=16)
        C.cylinder('lamp_strap_bolt', (ax - 0.02, ZC - 0.03, z), (ax - 0.02, ZC + 0.03, z), 0.006, band, col, seg=6)
    head(col, steel)


def head(col, steel):
    """The head, as pole_lamp.py casts it: a stadium hood (its crown higher at the back), the lens bowl under its rim, the
    collar at its back; lit."""
    XH, AH, BH, YB, HN, HB = 1.705, 0.27, 0.115, 5.63, 0.065, 0.105
    XL, AL, BL, BULGE = 1.695, 0.215, 0.104, 0.042
    hood = C.material('lamp_hood', (95, 105, 150), rough=0.35, metal=0.7, noise=0.05, kind='metal', gain=1.0)
    lens = C.emissive('lamp_lens', (255, 214, 190), 9.0, base=(230, 210, 220))
    rim = C.emissive('lamp_lens_rim', (243, 120, 112), 4.0, base=(160, 110, 130))

    def stadium(a, b, n):
        """points round a stadium (half length a, half width b) centred at 0"""
        out = []
        for k in range(n):
            t = 2 * math.pi * k / n
            x = (a - b) * (1 if math.cos(t) >= 0 else -1) + b * math.cos(t)
            out.append((x, b * math.sin(t)))
        return out

    def smooth(t):
        t = max(0.0, min(1.0, t)); return t * t * (3 - 2 * t)

    # the hood: rings from the rim up to the crown, each a stadium shrinking, the crown height from nose to back
    n, rings = 48, 7
    bm = bmesh.new()
    vs = []
    for i in range(rings + 1):
        f = i / rings
        sc = math.cos(f * math.pi / 2) ** 0.35 if i < rings else 0.0
        ring = []
        for (u, v) in stadium(AH, BH, n):
            x = XH + u * max(sc, 0.02)
            crown = HN + (HB - HN) * smooth((x - (XH - AH)) / (2 * AH))
            z = YB + crown * math.sin(f * math.pi / 2)
            ring.append(bm.verts.new((x, ZC + v * max(sc, 0.02), z)))
        vs.append(ring)
    for i in range(rings):
        for k in range(n):
            bm.faces.new([vs[i][k], vs[i][(k + 1) % n], vs[i + 1][(k + 1) % n], vs[i + 1][k]])
    # its rim: a thin skirt down 1.5 cm and the underside ring in to the lens
    skirt = [bm.verts.new((XH + u * 1.0, ZC + v * 1.0, YB - 0.015)) for (u, v) in stadium(AH, BH, n)]
    for k in range(n):
        bm.faces.new([skirt[k], skirt[(k + 1) % n], vs[0][(k + 1) % n], vs[0][k]])
    inner = [bm.verts.new((XL + u, ZC + v, YB - 0.015)) for (u, v) in stadium(AL + 0.01, BL + 0.008, n)]
    for k in range(n):
        bm.faces.new([inner[k], inner[(k + 1) % n], skirt[(k + 1) % n], skirt[k]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    C.mesh_object('lamp_hood', bm, [hood], col, smooth=True)
    # the lens: a shallow bowl under the rim
    bm = bmesh.new()
    lr = 6
    lv = []
    for i in range(lr + 1):
        f = i / lr
        sc = math.cos(f * math.pi / 2)
        ring = []
        for (u, v) in stadium(AL, BL, n):
            ring.append(bm.verts.new((XL + u * max(sc, 0.02), ZC + v * max(sc, 0.02), YB - 0.015 - BULGE * math.sin(f * math.pi / 2))))
        lv.append(ring)
    for i in range(lr):
        for k in range(n):
            bm.faces.new([lv[i][k], lv[i + 1][k], lv[i + 1][(k + 1) % n], lv[i][(k + 1) % n]])
    top = bm.faces.new(lv[0])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    C.mesh_object('lamp_lens', bm, [lens], col, smooth=True)
    # the lens's rim ring (its warm edge)
    bm = bmesh.new()
    a = [bm.verts.new((XL + u * 1.0, ZC + v * 1.0, YB - 0.016)) for (u, v) in stadium(AL + 0.01, BL + 0.008, n)]
    b = [bm.verts.new((XL + u * 1.0, ZC + v * 1.0, YB - 0.02)) for (u, v) in stadium(AL, BL, n)]
    for k in range(n):
        bm.faces.new([a[k], b[k], b[(k + 1) % n], a[(k + 1) % n]])
    C.mesh_object('lamp_lens_rim', bm, [rim], col, smooth=True)
    # the collar where the arm goes in
    x0, x1, r, h = 1.95, 2.02, 0.032, 0.05
    C.cylinder('lamp_collar', (x0, ZC, YB + h), (x1 + 0.01, ZC, YB + h), r, steel, col, seg=20)
    # the light: down and out over the street
    l = bpy.data.lights.new('lamp_light', 'SPOT'); l.energy = 650.0; l.color = C.srgb_lin((255, 222, 200))
    l.spot_size = math.radians(140); l.spot_blend = 0.5; l.shadow_soft_size = 0.18
    ob = bpy.data.objects.new('lamp_light', l); ob.location = (XL, ZC, YB - 0.07); col.objects.link(ob)
    C.point_light('lamp_glow', (XL, ZC, YB - 0.1), 12.0, (255, 214, 200), col, radius=0.15)


VIEW = dict(pivot=(2.6, 8.89, 3.4), radius=7.5, height=1.8, lens=24,
            close=((0.6, 6.2, 5.0), (1.9, 8.89, 5.55), 30),               # the lamp's head, its arm and bracket
            back=((7.0, 13.0, 2.5), (3.19, 8.89, 3.0), 26))               # from the buildings' side

if __name__ == '__main__':
    C.main(build, 'pole', VIEW, crop=(840, 30, 1090, 770))
