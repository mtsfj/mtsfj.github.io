"""Small things a street building carries, as real geometry (run inside Blender, through tools/world/common.py): outdoor AC
units with their fan grilles, meters, downpipes with rain heads and clips, vent stacks, roof hatches, potted plants, bins,
crates, wall lights, benches. Each takes a placement (origin, facing) and builds into a collection.

Facing: the direction the thing's front looks, one of '-x', '+x', '-y', '+y'. Local coordinates: u along the wall (to the
right when looking at the front), v out of the wall (toward the front), z up.
"""
import math

import bmesh
import bpy
from mathutils import Vector

import common as C

FACINGS = {'-x': ((0, -1), (-1, 0)), '+x': ((0, 1), (1, 0)), '-y': ((1, 0), (0, -1)), '+y': ((-1, 0), (0, 1))}


class Frame:
    """local (u, v, z) -> world, for an axis-aligned facing"""
    def __init__(self, origin, facing):
        self.o = Vector(origin)
        (ux, uy), (vx, vy) = FACINGS[facing]
        self.u = Vector((ux, uy, 0)); self.v = Vector((vx, vy, 0))

    def p(self, u, v, z):
        return tuple(self.o + self.u * u + self.v * v + Vector((0, 0, z)))

    def box(self, a, b):
        pa, pb = self.p(*a), self.p(*b)
        return tuple(min(pa[i], pb[i]) for i in range(3)), tuple(max(pa[i], pb[i]) for i in range(3))


def mats():
    return dict(
        unit=C.material('prop_unit_casing', (200, 200, 195), rough=0.45, metal=0.1, kind='paint', gain=1.0),
        grille=C.material('prop_grille', (40, 40, 45), rough=0.5, metal=0.7, kind='metal', gain=1.0),
        steel=C.material('prop_steel', (120, 125, 135), rough=0.4, metal=0.9, kind='metal', gain=1.0),
        dark=C.material('prop_dark', (35, 36, 40), rough=0.6, metal=0.2, kind='paint', gain=1.0),
        pot=C.material('prop_pot', (120, 70, 50), rough=0.7, kind='concrete', gain=1.0),
        soil=C.material('prop_soil', (40, 30, 25), rough=0.95, kind='concrete', gain=1.0),
        leaf=C.material('prop_leaf', (50, 95, 55), rough=0.6, kind='fabric', gain=1.0, noise=0.3),
        wood=C.material('prop_wood', (140, 100, 65), rough=0.65, kind='wood', gain=1.0, grain_axis='X'),
        bin=C.material('prop_bin', (60, 90, 120), rough=0.5, kind='paint', gain=1.0),
        pipe=C.material('prop_pipe', (90, 92, 100), rough=0.45, metal=0.2, kind='paint', gain=1.0),
        glow=C.emissive('prop_wall_light', (255, 225, 190), 8.0),
    )


def ac_unit(col, name, origin, facing, w=0.8, h=0.6, d=0.28, stand=None, M=None):
    """An outdoor AC unit: its casing, a round fan grille with a hub and bars on its front, side fins, pipes into the wall;
    on two feet or on a wall bracket (stand='wall') or a roof frame (stand='frame')."""
    M = M or mats()
    F = Frame(origin, facing)
    C.box(name + '_casing', *F.box((0, 0.02, 0), (w, d, h)), M['unit'], col)
    fx, fz, fr = w * 0.38, h * 0.5, min(w, h) * 0.38
    # the grille: a dark recess disc, concentric rings and radial bars, a hub
    C.cylinder(name + '_fan', F.p(fx, d - 0.02, fz), F.p(fx, d + 0.003, fz), fr, M['grille'], col, seg=32)
    for k in range(8):
        a = math.pi * k / 8
        du, dz = math.cos(a) * fr, math.sin(a) * fr
        C.cylinder(name + '_bar', F.p(fx - du, d + 0.01, fz - dz), F.p(fx + du, d + 0.01, fz + dz), 0.004, M['steel'], col, seg=6)
    for k in range(1, 4):
        r = fr * k / 3.4
        torus(col, name + '_ringw', F.p(fx, d + 0.012, fz), F.v, r, 0.004, M['steel'])
    C.cylinder(name + '_hub', F.p(fx, d - 0.01, fz), F.p(fx, d + 0.02, fz), fr * 0.18, M['grille'], col, seg=20)
    # the fins on the right of the front (the coil's louvres)
    rects = []
    for k in range(10):
        z = 0.06 + k * (h - 0.12) / 10
        rects.append(F.box((w * 0.8, d, z), (w * 0.95, d + 0.012, z + 0.018)))
    C.boxes(name + '_louvres', rects, [M['unit']], col)
    # the pipes into the wall (insulated, taped) from its side
    C.cylinder(name + '_pipe', F.p(w + 0.04, d * 0.5, h * 0.3), F.p(w + 0.04, -0.02, h * 0.3), 0.025, M['unit'], col, seg=10)
    C.box(name + '_valves', *F.box((w, d * 0.3, h * 0.2), (w + 0.07, d * 0.7, h * 0.42)), M['steel'], col)
    if stand == 'wall':
        for u in (0.08, w - 0.12):
            C.box(name + '_bracket', *F.box((u, -0.05, -0.05), (u + 0.04, d + 0.05, 0.0)), M['steel'], col)
            C.box(name + '_strut', *F.box((u, -0.05, -0.4), (u + 0.04, 0.0, 0.0)), M['steel'], col)
    elif stand == 'frame':
        for u in (0.05, w - 0.09):
            C.box(name + '_rail', *F.box((u, -0.05, -0.12), (u + 0.04, d + 0.07, 0.0)), M['steel'], col)
    else:
        for u in (0.05, w - 0.15):
            C.box(name + '_foot', *F.box((u, 0.0, -0.06), (u + 0.1, d + 0.04, 0.0)), M['dark'], col)


def torus(col, name, centre, axis, r, t, mat):
    bm = bmesh.new()
    n, m = 32, 6
    ax = Vector(axis).normalized()
    a = ax.orthogonal().normalized(); b = ax.cross(a)
    rings = []
    for i in range(n):
        th = 2 * math.pi * i / n
        cdir = a * math.cos(th) + b * math.sin(th)
        rings.append([bm.verts.new(Vector(centre) + cdir * (r + t * math.cos(2 * math.pi * j / m)) + ax * t * math.sin(2 * math.pi * j / m))
                      for j in range(m)])
    for i in range(n):
        for j in range(m):
            bm.faces.new([rings[i][j], rings[(i + 1) % n][j], rings[(i + 1) % n][(j + 1) % m], rings[i][(j + 1) % m]])
    return C.mesh_object(name, bm, [mat], col, smooth=True)


def downpipe(col, name, x, y, z_top, z_bot, wall_axis, M=None, head=True, shoe='+'):
    """A downpipe: a rain head under the roof's scupper, the pipe, clips to the wall every 1.2 m, a shoe at its foot.
    wall_axis: the wall's outward normal ('-x', '+x', '-y', '+y'): clips run back to the wall."""
    M = M or mats()
    F = Frame((x, y, 0), wall_axis)
    if head:
        C.box(name + '_head', *F.box((-0.11, -0.08, z_top - 0.28), (0.11, 0.12, z_top)), M['pipe'], col)
    C.cylinder(name + '_pipe', (x, y, z_top - 0.25), (x, y, z_bot + 0.2), 0.045, M['pipe'], col)
    z = z_bot + 0.8
    while z < z_top - 0.4:
        C.box(name + '_clip', *F.box((-0.055, -0.14, z), (0.055, 0.0, z + 0.035)), M['steel'], col)
        z += 1.2
    p1 = F.p(0, 0, z_bot + 0.22); p2 = F.p(0, 0.18, z_bot + 0.06)
    C.cylinder(name + '_shoe', p1, p2, 0.045, M['pipe'], col)


def plant(col, name, loc, s=1.0, M=None):
    """A potted plant: a tapered pot, its soil, a rounded shrub of leaf clumps."""
    M = M or mats()
    x, y, z = loc
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=24, radius1=0.16 * s, radius2=0.21 * s, depth=0.38 * s)
    bmesh.ops.translate(bm, vec=(x, y, z + 0.19 * s), verts=bm.verts)
    C.mesh_object(name + '_pot', bm, [M['pot']], col, smooth=True)
    C.cylinder(name + '_rim', (x, y, z + 0.36 * s), (x, y, z + 0.4 * s), 0.215 * s, M['pot'], col, seg=24)
    C.cylinder(name + '_soil', (x, y, z + 0.37 * s), (x, y, z + 0.385 * s), 0.19 * s, M['soil'], col, seg=24)
    import random
    rnd = random.Random(hash(name) & 0xffff)
    for k in range(9):
        a = rnd.uniform(0, 2 * math.pi); r = rnd.uniform(0, 0.16) * s
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=2, radius=rnd.uniform(0.12, 0.2) * s)
        for v in bm.verts:
            v.co *= 1.0 + rnd.uniform(-0.12, 0.12)
        bmesh.ops.translate(bm, vec=(x + r * math.cos(a), y + r * math.sin(a), z + (0.5 + rnd.uniform(0, 0.35)) * s), verts=bm.verts)
        C.mesh_object(name + '_leaves', bm, [M['leaf']], col, smooth=True)


def bin_(col, name, loc, facing='-x', M=None, mat=None):
    """A wheeled bin: its body, lid, handle, two wheels."""
    M = M or mats()
    F = Frame(loc, facing)
    C.box(name + '_body', *F.box((-0.3, -0.35, 0.08), (0.3, 0.35, 1.0)), mat or M['bin'], col)
    C.box(name + '_lid', *F.box((-0.32, -0.4, 1.0), (0.32, 0.38, 1.06)), mat or M['bin'], col)
    C.cylinder(name + '_handle', F.p(-0.25, -0.42, 0.95), F.p(0.25, -0.42, 0.95), 0.015, M['dark'], col, seg=8)
    for u in (-0.24, 0.24):
        C.cylinder(name + '_wheel', F.p(u - 0.04, -0.3, 0.1), F.p(u + 0.04, -0.3, 0.1), 0.1, M['dark'], col, seg=16)


def crate(col, name, loc, s=(0.5, 0.35, 0.3), M=None, mat=None):
    """A plastic crate: open top, slotted sides (its rails as boxes)."""
    M = M or mats()
    x, y, z = loc; a, b, h = s
    m = mat or C.material('prop_crate', (60, 110, 160), rough=0.5, kind='paint', gain=1.0)
    r = [((x, y, z), (x + a, y + b, z + 0.03))]
    for k in range(4):
        zz = z + 0.03 + k * (h - 0.04) / 4
        r += [((x, y, zz), (x + a, y + 0.02, zz + 0.035)), ((x, y + b - 0.02, zz), (x + a, y + b, zz + 0.035)),
              ((x, y, zz), (x + 0.02, y + b, zz + 0.035)), ((x + a - 0.02, y, zz), (x + a, y + b, zz + 0.035))]
    for (cx, cy) in ((x, y), (x + a - 0.03, y), (x, y + b - 0.03), (x + a - 0.03, y + b - 0.03)):
        r.append(((cx, cy, z), (cx + 0.03, cy + 0.03, z + h)))
    C.boxes(name, r, [m], col)


def meter(col, name, origin, facing, M=None, kind='electric'):
    """A meter box on a wall: its grey case, a window with the dial, conduits up and down."""
    M = M or mats()
    F = Frame(origin, facing)
    C.box(name + '_case', *F.box((-0.16, 0, 0), (0.16, 0.14, 0.42)), M['unit'], col)
    C.box(name + '_window', *F.box((-0.1, 0.14, 0.2), (0.1, 0.145, 0.34)),
          C.material('prop_meter_glass', (30, 35, 45), rough=0.1, kind='plain', gain=1.0), col)
    C.cylinder(name + '_conduit', F.p(0, 0.05, 0.42), F.p(0, 0.05, 1.4 if kind == 'electric' else 0.9), 0.02, M['pipe'], col, seg=10)
    if kind == 'gas':
        C.cylinder(name + '_gas', F.p(0.08, 0.06, 0.0), F.p(0.08, 0.06, -0.6), 0.022, C.material('prop_gas_pipe', (190, 170, 60), rough=0.4, gain=1.0), col, seg=10)


def wall_light(col, name, origin, facing, M=None, watts=12.0):
    """A small bulkhead light: a base plate, a glass dome with a cage, its light."""
    M = M or mats()
    F = Frame(origin, facing)
    C.box(name + '_base', *F.box((-0.12, 0, -0.08), (0.12, 0.04, 0.08)), M['dark'], col)
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=20, v_segments=10, radius=0.09)
    for v in bm.verts:
        v.co.y *= 0.6
    c = F.p(0, 0.04, 0)
    for v in bm.verts:
        w = F.u * v.co.x + F.v * abs(v.co.y) + Vector((0, 0, v.co.z))
        v.co = Vector(c) + w
    C.mesh_object(name + '_dome', bm, [M['glow']], col, smooth=True)
    C.point_light(name + '_light', F.p(0, 0.2, -0.02), watts, (255, 215, 175), col, radius=0.05)


def vent_stack(col, name, loc, h=0.7, r=0.06, M=None):
    """A vent pipe through the roof with its rain cap and flashing."""
    M = M or mats()
    x, y, z = loc
    C.cylinder(name + '_flash', (x, y, z), (x, y, z + 0.05), r + 0.06, M['dark'], col, seg=20)
    C.cylinder(name + '_pipe', (x, y, z), (x, y, z + h), r, M['steel'], col, seg=20)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=20, radius1=r * 2.0, radius2=0.01, depth=r * 1.2)
    bmesh.ops.translate(bm, vec=(x, y, z + h + r * 0.9), verts=bm.verts)
    C.mesh_object(name + '_cap', bm, [M['steel']], col, smooth=True)
    for k in range(3):
        a = 2 * math.pi * k / 3
        C.cylinder(name + '_leg', (x + r * math.cos(a), y + r * math.sin(a), z + h),
                   (x + r * 1.5 * math.cos(a), y + r * 1.5 * math.sin(a), z + h + r * 0.4), 0.006, M['steel'], col, seg=6)


def roof_hatch(col, name, loc, s=(0.9, 0.9), M=None):
    """A roof hatch: its upstand, a lid with a lip and a handle, hinges."""
    M = M or mats()
    x, y, z = loc
    C.box(name + '_curb', (x, y, z), (x + s[0], y + s[1], z + 0.3), M['dark'], col)
    C.box(name + '_lid', (x - 0.04, y - 0.04, z + 0.3), (x + s[0] + 0.04, y + s[1] + 0.04, z + 0.36), M['steel'], col)
    C.cylinder(name + '_handle', (x + s[0] * 0.3, y - 0.07, z + 0.33), (x + s[0] * 0.7, y - 0.07, z + 0.33), 0.012, M['dark'], col, seg=8)
    for u in (0.2, s[0] - 0.3):
        C.box(name + '_hinge', (x + u, y + s[1] + 0.03, z + 0.28), (x + u + 0.1, y + s[1] + 0.07, z + 0.36), M['dark'], col)


def bench(col, name, loc, length=1.4, facing='-x', M=None, cushion=None):
    """A bench: a wooden seat and back on steel legs (a cushion on it if given)."""
    M = M or mats()
    F = Frame(loc, facing)
    C.box(name + '_seat', *F.box((0, -0.2, 0.42), (length, 0.2, 0.47)), M['wood'], col)
    C.box(name + '_back', *F.box((0, -0.22, 0.55), (length, -0.18, 0.85)), M['wood'], col)
    for u in (0.08, length - 0.12):
        C.box(name + '_leg', *F.box((u, -0.2, 0.0), (u + 0.04, 0.18, 0.42)), M['steel'], col)
        C.box(name + '_legb', *F.box((u, -0.22, 0.0), (u + 0.04, -0.18, 0.85)), M['steel'], col)
    if cushion:
        C.box(name + '_cushion', *F.box((0.05, -0.17, 0.47), (length - 0.05, 0.17, 0.53)), cushion, col, bevel=0.025)


def bicycle(col, name, rear, front, M=None, basket=True):
    """A city bicycle (mamachari) standing on its kickstand: two wheels (tyre, rim, spokes, hub), a step-through frame, a
    saddle, upright bars, a front basket, mudguards, a chain guard."""
    M = M or mats()
    frame_m = C.material('prop_bike_frame', (170, 175, 185), rough=0.35, metal=0.6, kind='metal', gain=1.0)
    tyre = C.material('prop_tyre', (25, 25, 28), rough=0.8, kind='plain', gain=1.0)
    R = 0.33
    rx, ry, rz = rear; fx, fy, fz = front
    ax = Vector((fx - rx, fy - ry, 0)).normalized()
    side = Vector((-ax.y, ax.x, 0))
    rh = Vector((rx, ry, rz + R)); fh = Vector((fx, fy, fz + R))
    for nm, hub in (('rear', rh), ('front', fh)):
        torus(col, name + '_tyre_' + nm, tuple(hub), tuple(side), R - 0.02, 0.022, tyre)
        torus(col, name + '_rim_' + nm, tuple(hub), tuple(side), R - 0.05, 0.008, M['steel'])
        C.cylinder(name + '_hub_' + nm, tuple(hub - side * 0.05), tuple(hub + side * 0.05), 0.025, M['steel'], col, seg=12)
        for k in range(16):
            a = 2 * math.pi * k / 16
            d = ax * math.cos(a) + Vector((0, 0, 1)) * math.sin(a)
            off = side * (0.03 if k % 2 else -0.03)
            C.cylinder(name + '_spoke', tuple(hub + off), tuple(hub + d * (R - 0.055)), 0.0025, M['steel'], col, seg=4, cap=False)
        # mudguard: an arc over the wheel
        pts = []
        for k in range(9):
            a = math.radians(20 + 140 * k / 8)
            pts.append(tuple(hub + (ax * math.cos(a) + Vector((0, 0, 1)) * math.sin(a)) * (R + 0.03)))
        C.sweep(name + '_guard_' + nm, [(-0.03, 0.0), (0.03, 0.0), (0.03, 0.006), (-0.03, 0.006)], pts, frame_m, col)
    bb = rh + ax * 0.42 + Vector((0, 0, -0.05))            # the bottom bracket
    seat = rh + ax * 0.22 + Vector((0, 0, 0.5))
    head = fh - ax * 0.12 + Vector((0, 0, 0.42))
    tube = lambda a, b, r=0.016: C.cylinder(name + '_tube', tuple(a), tuple(b), r, frame_m, col, seg=10)
    tube(bb, seat); tube(rh, bb, 0.012); tube(rh, seat - Vector((0, 0, 0.06)), 0.011)
    low = bb + (head - bb) * 0.35 + Vector((0, 0, -0.08))
    tube(bb, low, 0.02); tube(low, head - Vector((0, 0, 0.15)), 0.02)
    tube(head - Vector((0, 0, 0.18)), head + Vector((0, 0, 0.05)), 0.02)       # the head tube
    tube(head - Vector((0, 0, 0.18)), fh, 0.013)                                # the fork
    bar_c = head + Vector((0, 0, 0.18)) - ax * 0.08
    tube(head, bar_c, 0.012)
    C.cylinder(name + '_bars', tuple(bar_c - side * 0.28 - ax * 0.1), tuple(bar_c + side * 0.28 - ax * 0.1), 0.011, frame_m, col, seg=10)
    tube(bar_c - side * 0.05, bar_c - side * 0.25 - ax * 0.1, 0.011); tube(bar_c + side * 0.05, bar_c + side * 0.25 - ax * 0.1, 0.011)
    for s in (-1, 1):
        g = bar_c + side * 0.28 * s - ax * 0.1
        C.cylinder(name + '_grip', tuple(g - side * 0.06 * s), tuple(g + side * 0.04 * s), 0.016, tyre, col, seg=10)
    C.box(name + '_saddle', tuple(seat + Vector((-0.12, -0.1, 0.02))), tuple(seat + Vector((0.12, 0.1, 0.08))), tyre, col)
    C.cylinder(name + '_post', tuple(seat - Vector((0, 0, 0.1))), tuple(seat + Vector((0, 0, 0.03))), 0.012, M['steel'], col, seg=8)
    # the chain guard (a plate by the rear wheel), the crank
    cg = (rh + bb) / 2
    C.box(name + '_chainguard', tuple(cg + side * 0.04 + Vector((-0.25, -0.02, -0.06))), tuple(cg + side * 0.055 + Vector((0.25, 0.02, 0.06))),
          frame_m, col)
    C.cylinder(name + '_crank', tuple(bb - side * 0.08), tuple(bb + side * 0.08), 0.06, M['steel'], col, seg=16)
    if basket:
        bc = fh + Vector((0, 0, 0.45)) + ax * 0.12
        r = []
        w, d, h = 0.36, 0.26, 0.24
        for k in range(7):
            t = -w / 2 + k * w / 6
            p = bc + side * t
            r.append(((p.x - 0.004, p.y - 0.004, bc.z - h / 2), (p.x + 0.004, p.y + 0.004, bc.z + h / 2)))
        basket_m = C.material('prop_basket', (150, 155, 165), rough=0.4, metal=0.8, kind='metal', gain=1.0)
        C.boxes(name + '_basket_wires', r, [basket_m], col, bevel=0)
        for z in (-h / 2, 0, h / 2):
            for sgn in (-1, 1):
                a_ = bc + ax * d / 2 * sgn + Vector((0, 0, z))
                C.cylinder(name + '_basket_ring', tuple(a_ - side * w / 2), tuple(a_ + side * w / 2), 0.005, basket_m, col, seg=6)
            for sgn in (-1, 1):
                a_ = bc + side * w / 2 * sgn + Vector((0, 0, z))
                C.cylinder(name + '_basket_ring', tuple(a_ - ax * d / 2), tuple(a_ + ax * d / 2), 0.005, basket_m, col, seg=6)
        C.cylinder(name + '_basket_stay', tuple(bc - Vector((0, 0, h / 2))), tuple(fh), 0.008, basket_m, col, seg=6)
    # the kickstand
    C.cylinder(name + '_stand', tuple(rh - Vector((0, 0, 0.05)) + side * 0.06), tuple(rh - Vector((0, 0, R)) + side * 0.12 + ax * 0.05),
               0.01, M['steel'], col, seg=6)


def gas_cylinders(col, name, loc, facing, M=None):
    """Two propane cylinders against a wall, chained, their regulators and the pipe to the meter."""
    M = M or mats()
    F = Frame(loc, facing)
    gm = C.material('prop_gas_bottle', (170, 170, 175), rough=0.4, metal=0.5, kind='paint', gain=1.0)
    for u in (0.0, 0.42):
        c = F.p(u + 0.18, 0.2, 0)
        C.cylinder(name + '_bottle', (c[0], c[1], c[2]), (c[0], c[1], c[2] + 1.05), 0.17, gm, col, seg=24)
        bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=8, radius=0.17)
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < 0], context='VERTS')
        for v in bm.verts:
            v.co.z *= 0.5
        bmesh.ops.translate(bm, vec=(c[0], c[1], c[2] + 1.05), verts=bm.verts)
        C.mesh_object(name + '_dome', bm, [gm], col, smooth=True)
        C.cylinder(name + '_valve', (c[0], c[1], c[2] + 1.12), (c[0], c[1], c[2] + 1.22), 0.03, M['steel'], col, seg=10)
        C.cylinder(name + '_collar', (c[0], c[1], c[2] + 1.1), (c[0], c[1], c[2] + 1.2), 0.1, M['steel'], col, seg=20)
    a, b = F.p(-0.05, 0.38, 0.75), F.p(0.85, 0.38, 0.75)
    C.cylinder(name + '_chain', a, b, 0.006, M['steel'], col, seg=6)
    C.cylinder(name + '_pipe', F.p(0.4, 0.05, 1.25), F.p(0.4, 0.05, 1.6), 0.012, M['steel'], col, seg=8)


def antenna(col, name, loc, h=2.2, M=None):
    """A TV antenna: its mast on a base plate with guy wires, a yagi boom with elements."""
    M = M or mats()
    x, y, z = loc
    C.box(name + '_base', (x - 0.15, y - 0.15, z), (x + 0.15, y + 0.15, z + 0.04), M['steel'], col)
    C.cylinder(name + '_mast', (x, y, z), (x, y, z + h), 0.02, M['steel'], col, seg=10)
    zt = z + h - 0.15
    C.cylinder(name + '_boom', (x - 0.6, y, zt), (x + 0.6, y, zt), 0.01, M['steel'], col, seg=8)
    for k in range(9):
        xx = x - 0.55 + k * 0.135
        half = 0.28 - k * 0.012
        C.cylinder(name + '_element', (xx, y - half, zt), (xx, y + half, zt), 0.004, M['steel'], col, seg=6)
    for (dx, dy) in ((1.0, 0.8), (-1.0, 0.8), (0.0, -1.2)):
        C.cylinder(name + '_guy', (x, y, z + h * 0.7), (x + dx, y + dy, z + 0.02), 0.002, M['steel'], col, seg=4, cap=False)


def water_tank(col, name, loc, r=0.55, h=1.2, M=None):
    """A rooftop water tank: a ribbed cylinder on a steel stand, its lid, a ladder, its pipes."""
    M = M or mats()
    x, y, z = loc
    tm = C.material('prop_tank', (180, 185, 175), rough=0.5, kind='paint', gain=1.0)
    st = 0.6
    for (dx, dy) in ((-r * 0.7, -r * 0.7), (r * 0.7, -r * 0.7), (-r * 0.7, r * 0.7), (r * 0.7, r * 0.7)):
        C.box(name + '_leg', (x + dx - 0.03, y + dy - 0.03, z), (x + dx + 0.03, y + dy + 0.03, z + st), M['steel'], col)
    C.box(name + '_deck', (x - r * 0.8, y - r * 0.8, z + st), (x + r * 0.8, y + r * 0.8, z + st + 0.05), M['steel'], col)
    C.cylinder(name + '_body', (x, y, z + st + 0.05), (x, y, z + st + 0.05 + h), r, tm, col, seg=36)
    for k in range(1, 4):
        zz = z + st + 0.05 + h * k / 4
        torus(col, name + '_rib', (x, y, zz), (0, 0, 1), r + 0.005, 0.012, tm)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=36, radius1=r + 0.02, radius2=0.12, depth=0.18)
    bmesh.ops.translate(bm, vec=(x, y, z + st + 0.05 + h + 0.09), verts=bm.verts)
    C.mesh_object(name + '_roof', bm, [tm], col, smooth=True)
    C.cylinder(name + '_lid', (x, y, z + st + h + 0.23), (x, y, z + st + h + 0.29), 0.18, tm, col, seg=24)
    C.cylinder(name + '_pipe_out', (x + r * 0.5, y, z + st + 0.05), (x + r * 0.5, y, z + 0.05), 0.025, M['steel'], col, seg=10)
    for k in range(6):
        zz = z + 0.15 + k * 0.28
        C.cylinder(name + '_rung', (x - r - 0.03, y - 0.15, zz), (x - r - 0.03, y + 0.15, zz), 0.008, M['steel'], col, seg=6)
    for dy in (-0.15, 0.15):
        C.cylinder(name + '_ladder', (x - r - 0.03, y + dy, z), (x - r - 0.03, y + dy, z + st + h), 0.01, M['steel'], col, seg=6)
