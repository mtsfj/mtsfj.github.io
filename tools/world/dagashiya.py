"""The dagashi-ya (だがし): the ground floor of Kirua's house on the street's left, in 3D, whole: its walls on every side,
its service doors, the shop front (the navy frame, the sign, the sliding glass doors) and the shop inside as the painting
shows it through the door, object by object; its back room. Built on the street's kit (tools/world/kit.py, copied as it
is from claude/world-kit). The floors above, the roof, Kirua's room and the big screen are claude/world-end's
(kirua_house.py); the tiled canopy and the drinks machines are claude/world-dojo's.

    blender -b --factory-startup -P tools/world/dagashiya.py -- [--proofs DIR] [--final] [--glb]
        --proofs DIR: front, compare, interior (the door's crop of the painting x4 beside the render's), close, back,
        views (eight angles, one from above), in preview quality unless --final; the exposure of the main surfaces
        --glb: assets/world_parts/dagashiya.glb (kit.export_glb)

THE BOX (agreed with claude/world-end): x -10.90 .. -5.40, y 9.38 .. 13.70, z 0.15 .. 2.45; the shop's front on
x = -5.42 (its feet (140, 745), (225, 728)); over it only the fascia round the sign rises to z 2.76 on x = -5.33, proud
of the siding above (the painter's navy band, rows 480..540).
Inside, for the people and the merge (metres, the kit's axes: x right, y ahead, z up):
- the floor: z 0.17 (boards over the sidewalk's level), from the front to the back room's partition at x -8.70;
- the counter: its front at y 12.55, from x -7.30 to -6.22, its top z 0.88 (row 655 of the painting);
- the seat behind it (the grandmother's, claude/world-people's): a stool at (x -6.75, y 13.00), its seat z 0.48;
  she is seen at columns 184-223, rows 617-655: at y 13.0, x -6.99 .. -6.48, her head at z 1.40;
- the far wall's shelves, face on to the street's eye: y 13.25 .. 13.55, x -5.60 .. -8.60, boards at z 0.89, 1.06,
  1.30, 1.54, 1.79; framed pictures over them, masks and toys hung at the top; the bare bulb at (x -6.40, y 12.0,
  z 2.14); the ball crate at y 12.2 (columns 205-219); the little lit showcase at y 12.6 (columns 146-156).
Every object seen through the door takes the painting's colour at the pixel where the painting's camera sees it.
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402
import kit  # noqa: E402

F, CX, CY, EYE, WALK = kit.F, kit.CX, kit.CY, kit.EYE, kit.WALK
OUT = os.path.join(kit.ROOT, 'assets', 'world_parts', 'dagashiya.glb')
PART = 'dagashiya'


def D_at(x, X):
    return F * X / (x - CX)


def Y_at(row, D):
    return EYE + (CY - row) * D / F


def X_at(x, D):
    return (x - CX) * D / F


XS, XB = -5.42, -10.90                           # the shop's front, the back wall
YN, YF = 9.38, 13.70                             # the house's ends
ZT = 2.45                                        # the ground floor's top (the first floor's over it)
YC, LEN = (YN + YF) / 2, YF - YN
D0 = max(YN, D_at(140.0, XS))                    # the near post
D_DOOR0, D_MID, D_POST1, D_SHOP1 = D_at(146.0, XS), D_at(181.0, XS), D_at(225.0, XS), D_at(228.0, XS)
Z_HEAD = Y_at(537.0, D_at(150.0, XS))            # the door's head (2.16)
Z_FASCIA = 2.76
XF_SIGN = -5.33                                  # the fascia's face round the sign, proud of the siding above
ZFL = 0.17                                       # the shop's floor
X_PART = -8.70                                   # the back room's partition
Y_WALL = 13.55                                   # the far wall (the shelves' back)
SHELF_Z = (0.89, 1.06, 1.30, 1.54, 1.79)
COUNTER = dict(y=12.55, x0=-7.30, x1=-6.22, z=0.88)
STOOL = (-6.75, 13.00, 0.48)
BULB = (-6.40, 12.00, 2.14)
BOX = (110, 440, 250, 770)
DOOR = (140, 560, 226, 735)

C_WALL = (165, 150, 210, 230)
C_NAVY = (141, 600, 145, 700)
C_SIGN = (175, 515, 220, 530)


LIFT = 1.6                                       # (the painted inside is its lit colour: the albedo a little over it)


def clear_glass(name='dagashiya_clear_glass', rough=0.0):
    """a thin pane seen straight through, which lets the lamps' light through too (Cycles does not send direct light
    through refracting glass: jars of it would keep their sweets in the dark): mostly transparent, a little gloss"""
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    tr = nt.nodes.new('ShaderNodeBsdfTransparent')
    gl = nt.nodes.new('ShaderNodeBsdfGlossy')
    gl.inputs['Roughness'].default_value = rough
    mx = nt.nodes.new('ShaderNodeMixShader')
    mx.inputs[0].default_value = 0.07                                          # (a constant sheen: no Fresnel on a pane's back face)
    nt.links.new(tr.outputs[0], mx.inputs[1])
    nt.links.new(gl.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], out.inputs['Surface'])
    m['kit_glass'] = 'clear'
    m.diffuse_color = (.9, .95, .95, .25)
    return m


def pcol(p, r=1, k=1.0, q=None):
    """the painting's colour where the painting's camera sees the point p (a (2r+1) square; q: the pixel at that
    lightness quantile of it, for a thing lit in front of its dark surroundings), linear"""
    x, y = kit.to_px(p)
    bx = (x - r, y - r, x + r + 1, y + r + 1)
    if q is None:
        c = kit.sample_colour(bx)
    else:
        px = kit.srgb_to_lin(kit._box(bx))
        c = px[np.argsort(px @ np.array([.3, .59, .11]))[int(q * (len(px) - 1))]]
    return tuple(min(.9, float(v) * k) for v in c)


def lamp(name, loc, watts, col, size, coll, parent, kind='POINT'):
    """a lamp the camera does not see (only its light)"""
    ld = bpy.data.lights.new(name, kind)
    ld.energy, ld.color = watts, col
    if kind == 'POINT':
        ld.shadow_soft_size = size
    else:
        ld.size = size
    ob = bpy.data.objects.new(name, ld)
    coll.objects.link(ob)
    ob.location = loc
    ob.visible_camera = ob.visible_glossy = False                          # (small: no sphere seen through the glass)
    ob.parent = parent
    ob.matrix_parent_inverse = parent.matrix_world.inverted()
    return ob


def seen(p):
    """is p seen through the door (columns 146-225, rows 537-735)?"""
    x, y = kit.to_px(p)
    return 146 <= x <= 225 and 537 <= y <= 735


def build(coll):
    rnd = random.Random(11)
    K = dict(coll=coll)
    boards = kit.painted_wood(C_WALL, under='#5a3a30', flakes=.05, wear=.3, tone=.12)
    navy = kit.painted_wood(C_NAVY, under='#4a4a58', flakes=.12, wear=.4)
    parts = []
    P = parts.append
    h = ZT - WALK

    # ================================================================ the outer walls (the ground floor's), the service doors
    ops = [(D0 - YC, 0, D_SHOP1 - YC, h)]
    P(kit.boards_wall(LEN, h, mat=boards, direction='H', board=.19, openings=ops, corners=False, at=(XS, YC, WALK), face='+X', seed=1, **K))
    xg = (XS + XB) / 2
    P(kit.boards_wall(XS - XB, h, mat=boards, direction='H', board=.19, openings=[(1.2, .9, 2.0, 1.75)], corners=False, at=(xg, YN, WALK),
                      face='-Y', seed=2, **K))
    P(kit.window(.8, .85, 2, 1, frame='#3a2c2a', glass_mat=kit.glass(kind='frosted'), lit='#c89060', room=.04,
                 at=(xg + 1.6, YN - .02, WALK + .9), face='-Y', **K))
    sd = (-1.9, 0, -1.05, 2.0)                                               # (the side service door, at the far end)
    far = kit.boards_wall(XS - XB, h, mat=boards, direction='H', board=.19, openings=[sd], at=(xg, YF, WALK), face='+Y', seed=3, **K)
    P(far)
    P(kit.wooden_door(.85, 2.0, style='slit', mat=kit.painted_metal('#3a4048', wear=.5), at=(xg + 1.475, YF, WALK), face='+Y', **K))
    P(kit.step(1.0, .3, .12, at=(xg + 1.475, YF + .01, WALK), face='+Y', **K))
    P(kit.electric_meter(**kit.on_wall(far, .6, 1.5)))
    P(kit.pipes([[(0, -.05, 0), (0, -.05, 1.2), (.3, -.05, 1.2)]], **kit.on_wall(far, 1.6, 0)))
    bd, bw = (.3, 0, 1.15, 2.05), (-1.5, 1.0, -.5, 1.8)
    back = kit.boards_wall(LEN, h, mat=boards, direction='H', board=.19, openings=[bd, bw], at=(XB, YC, WALK), face='-X', seed=4, **K)
    P(back)
    P(kit.wooden_door(.85, 2.05, style='half', mat='#4a5a58', lit='#e8b070', at=(XB, YC - .725, WALK), face='-X', **K))
    P(kit.step(1.05, .34, .14, at=(XB - .01, YC - .725, WALK), face='-X', **K))
    P(kit.wall_lamp('cone', **kit.on_wall(back, -.1, 2.2)))
    P(kit.window(1.0, .8, 2, 1, frame='#3a2c2a', glass_mat=kit.glass(kind='frosted'), lit='#d8a060', room=.04,
                 at=(XB - .02, YC + 1.0, WALK + 1.0), face='-X', **K))
    P(kit.ac_unit(stand='feet', **kit.on_wall(back, 1.6, .02)))
    P(kit.crate(kind='plastic', mat='#3a5a8a', at=(XB - .35, YC - 1.5, WALK), face='-X', **K))
    P(kit.crate(kind='plastic', mat='#8a3a34', at=(XB - .35, YC - 1.5, WALK + .3), face=-84, **K))
    P(kit.potted_plant(.55, .12, at=(XB - .3, YC + 1.9, WALK), seed=4, **K))
    b = kit.Build('dagashiya_base', 5)
    base = kit.concrete('#5a5258', splash=.6)
    for (x0, x1, y0, y1) in ((XB - .04, XS, YN - .04, YN + .08), (XB - .04, XS, YF - .08, YF + .04), (XB - .04, XB + .08, YN, YF),
                             (XS - .08, XS + .02, D_SHOP1, YF)):
        b.box(x0, x1, y0, y1, WALK, WALK + .2, base, .01)
    b.box(XB + .1, XS - .1, YN + .1, YF - .1, ZT - .05, ZT, kit.varnished_wood('#2a1a12', streaks=0), 0)     # (its ceiling)
    P(b.done(coll=coll))

    # ================================================================ the shop's front: frame, fascia, sign, doors
    P(front(coll, navy))
    # ================================================================ the shop inside, as the painting shows it
    P(inside(coll, rnd))
    return parts


def front(coll, navy):
    b = kit.Build('dagashiya_front', 6)
    XF = XS
    alu = kit.bare_metal('#a8a8ac')
    panel = kit.painted_wood('#0c1020', under='#3a3a48', wear=.3)
    b.box(XF + .02, XF - .12, YN - .06, D_DOOR0, WALK, Z_HEAD, navy, .008)
    b.box(XF - .12, XB + .2, YN - .06, YN, WALK, Z_HEAD, navy, .004)          # (the corner's navy casing, round the end)
    b.box(XF + .02, XF - .12, D_POST1, D_SHOP1, WALK, Z_HEAD, navy, .008)
    b.box(XF + .02, XF - .16, D0, D_SHOP1, Z_HEAD, Z_HEAD + .06, navy, .006)
    b.box(XF_SIGN, XF - .10, D0, D_SHOP1, Z_HEAD + .06, Z_FASCIA, navy, .006)               # (the navy band round the sign)
    b.box(XF_SIGN + .03, XF - .10, D0 - .02, D_SHOP1 + .02, Z_FASCIA, Z_FASCIA + .04, navy, .008)
    b.box(XF, XF - .14, D_DOOR0, D_POST1, WALK, WALK + .035, alu, .003)
    for dx in (-.05, -.10):
        b.box(XF + dx + .006, XF + dx - .006, D_DOOR0, D_POST1, WALK + .035, WALK + .05, alu, .002)

    def sdoor(x, d0, d1, glass_):
        t, w = .035, .045
        b.box(x, x - t, d0, d0 + w, WALK + .04, Z_HEAD, navy, .004)
        b.box(x, x - t, d1 - w, d1, WALK + .04, Z_HEAD, navy, .004)
        b.box(x, x - t, d0, d1, Z_HEAD - .06, Z_HEAD, navy, .004)
        zp = Y_at(690.0, (d0 + d1) / 2)                                     # (the panel's top: row 690)
        b.box(x, x - t, d0, d1, zp, zp + .05, navy, .004)
        b.box(x - .008, x - t + .008, d0 + w, d1 - w, WALK + .04, zp, panel, .003)
        for (c0, r0, c1, r1) in ((148, 690, 160, 718), (166, 692, 175, 712)):              # (its two squares, the painter's)
            ya, yb = D_at(c0, XS), D_at(c1, XS)
            b.box(x + .006, x - .006, ya, yb, Y_at(r1, ya), Y_at(r0, ya), kit.painted_wood('#1c2448', wear=.3), .006)
        if glass_:
            b.box(x - .015, x - .019, d0 + w, d1 - w, zp + .05, Z_HEAD - .06, clear_glass(), 0)
        b.box(x + .004, x - .004, d1 - .1, d1 - .07, .95, 1.15, alu, .003)
    sdoor(XF - .04, D_DOOR0, D_MID + .02, True)
    sdoor(XF - .085, D_DOOR0 + .02, D_MID + .04, False)                     # (its twin, slid open behind it)
    ob = b.done(coll=coll)
    Zs = (2.21, 2.68)
    sg = kit.sign_box(D_SHOP1 - D0 - .2, Zs[1] - Zs[0], .09, body=navy, face_mat=kit.lightbox(kit.glow(C_SIGN), 1.9), trim=navy,
                      text_='だがし', text_mat=kit.plastic('#4a1a10'), text_h=.28, brackets='wall',
                      at=(XF_SIGN + .01, (D0 + D_SHOP1) / 2 + .02, sum(Zs) / 2), face='+X', coll=coll)
    sg.parent = ob
    sg.matrix_parent_inverse = ob.matrix_world.inverted()
    return ob


def inside(coll, rnd):
    """the shop seen through the door: the floor's golden boards, the walls, the ceiling and its joists, the far wall's
    five tight shelves packed with jars, boxes and packets, the framed pictures over them, masks and toys hung at the
    top, the lucky cat and the daruma; the counter of slats and the grandmother's stool; the crate of balls; the little
    lit showcase; the bare bulb; the back room through its noren"""
    b = kit.Build('dagashiya_inside', 7)
    fl = kit.varnished_wood(tuple(v * LIFT for v in kit.sample_colour((186, 705, 200, 725))), wear=.2)
    wall = kit.plaster('#5a3a2a', streaks=0, splash=0, grime=.4)
    wood = kit.varnished_wood('#4a2a18')
    x_in = X_PART
    y0, y1 = YN + .12, YF - .12
    n = int((y1 - y0) / .14)
    for i in range(n):                                                      # (the floor's boards, along the shop)
        ya = y0 + i * (y1 - y0) / n
        b.box(XS - .02, x_in, ya + .002, ya + (y1 - y0) / n - .002, ZFL - .04, ZFL, fl, .002, along=0)
    b.box(XS - .02, x_in, Y_WALL, Y_WALL + .06, ZFL, ZT - .05, wall, 0)
    b.box(XS - .12, x_in, y0, y0 + .06, ZFL, ZT - .05, wall, 0)
    b.box(XS - .12, XS - .06, D_SHOP1, Y_WALL, ZFL, ZT - .05, wall, 0)       # (the street wall's inside, behind the machines)
    for i in range(7):
        x = XS - .25 - i * .45
        b.box(x, x - .07, y0, Y_WALL, ZT - .14, ZT - .05, kit.varnished_wood('#2a1a12'), .004)
    # -- the partition to the back room, its doorway and noren
    b.box(x_in, x_in - .08, y0, 10.9, ZFL, ZT - .05, wall, 0)
    b.box(x_in, x_in - .08, 11.75, Y_WALL, ZFL, ZT - .05, wall, 0)
    b.box(x_in, x_in - .08, 10.9, 11.75, 2.05, ZT - .05, wall, 0)
    kids = [kit.noren(.85, .6, 2, colour='#2a3a5a', at=(x_in + .06, 11.325, 2.02), face='+X', coll=coll)]
    # -- the far wall's shelves (face on to the eye), every item the painting's colour where it is seen
    sh = kit.varnished_wood(tuple(v * .9 for v in kit.sample_colour((186, 585, 225, 592))))
    glass_ = clear_glass('dagashiya_jar_glass', .05)
    lid_mats = {}
    xa, xb_ = -5.60, -8.60
    yb_, yf_ = Y_WALL, Y_WALL - .30
    for x in (xa, X_at(180.0, Y_WALL - .3), xb_):                              # (the middle one behind the door's stile)
        b.box(x + .015, x - .015, yf_, yb_, ZFL, SHELF_Z[-1] + .45, sh, .004)
    b.box(xa, xb_, yb_ - .02, yb_, ZFL, SHELF_Z[-1] + .45, kit.varnished_wood('#2a160e'), 0)      # (its back boards)
    cmat = {}

    def mat_for(p, kind, k=1.0):
        k *= 1.15
        c = pcol(p, 2, k, .55) if seen(p) else pcol((rnd.uniform(-7.7, -6.8), Y_WALL - .2, rnd.uniform(1.1, 1.7)), 2, k, .55)
        mu = sum(c) / 3
        c = tuple(min(.85, mu + (v - mu) * 1.3) for v in c)
        key = (kind, tuple(round(v, 2) for v in c))
        if key not in cmat:
            cmat[key] = kit.plastic(c) if kind == 'plastic' else kit.cardboard(tuple(v * .75 for v in c), vary=.3)
        return cmat[key]

    cand = {}

    def candy(p):
        """sweets heaped in a jar: the painting's two tones where the jar is seen (its light and its dark), speckled"""
        hi = pcol(p, 2, 1.0, .65) if seen(p) else pcol((rnd.uniform(-7.7, -6.8), Y_WALL - .2, rnd.uniform(1.1, 1.7)), 2, 1.0, .65)
        mu = sum(hi) / 3
        hi = tuple(min(.85, mu + (v - mu) * 1.35) for v in hi)
        lo = tuple(v * .35 for v in hi)
        key = tuple(round(v, 2) for v in hi)
        if key not in cand:
            m = bpy.data.materials.new('dagashiya_candy')
            m.use_nodes = True
            nt = m.node_tree
            bs = nt.nodes['Principled BSDF']
            vo = nt.nodes.new('ShaderNodeTexVoronoi')
            vo.inputs['Scale'].default_value = 90.0
            tc = nt.nodes.new('ShaderNodeTexCoord')
            nt.links.new(tc.outputs['Object'], vo.inputs['Vector'])
            rp = nt.nodes.new('ShaderNodeValToRGB')
            rp.color_ramp.elements[0].color = lo + (1,)
            rp.color_ramp.elements[1].color = hi + (1,)
            rp.color_ramp.elements[0].position, rp.color_ramp.elements[1].position = .35, .65
            nt.links.new(vo.outputs['Distance'], rp.inputs['Fac'])
            nt.links.new(rp.outputs['Color'], bs.inputs['Base Color'])
            bs.inputs['Roughness'].default_value = .35
            bs.inputs['Coat Weight'].default_value = .3
            m['kit_colour'] = list(hi)
            cand[key] = m
        return cand[key]

    for j, z in enumerate(SHELF_Z):
        b.box(xa, xb_, yf_, yb_, z - .022, z, sh, .004)
        b.box(xa, xb_, yf_ - .012, yf_, z - .035, z + .008, sh, .003)
        top = (SHELF_Z[j + 1] - .02) if j + 1 < len(SHELF_Z) else z + .2
        x = xa - .02
        while x > xb_ + .06:
            kind = rnd.random()
            yy = yf_ + .1
            if kind < .72:                                                  # a jar of sweets: glass, its contents, its lid
                r = rnd.uniform(.042, .052)
                hh = top - z - rnd.uniform(.025, .05)
                c = (x - r, yy, z + hh * .5)
                m = candy(c)
                M = Matrix.Translation((x - r, yy, z))
                b.lathe([(0, 0), (r, 0), (r + .002, .01), (r + .002, hh - .02), (r * .8, hh - .005), (r * .8, hh)], glass_, 16, m=M)
                b.lathe([(0, .004), (r - .004, .004), (r - .004, hh * .78), (0, hh * .8)], m, 14, m=M)
                lc = rnd.choice([(.78, .74, .66), (.78, .74, .66), (.55, .06, .04), (.6, .42, .12)])
                lk = tuple(round(v, 2) for v in lc)
                lid_mats.setdefault(lk, kit.painted_metal(lc, wear=.3))
                b.cyl((x - r, yy, z + hh - .004), r * .85, .022, lid_mats[lk], seg=14)
                x -= 2 * r + rnd.uniform(.01, .018)
            elif kind < .92:                                                 # a box, standing
                w = rnd.uniform(.07, .12)
                hh = min(top - z - .02, rnd.uniform(.09, .16))
                b.box(x, x - w, yy - .06, yy + .06, z, z + hh, mat_for((x - w / 2, yy - .06, z + hh / 2), 'card'), .004)
                x -= w + rnd.uniform(.002, .006)
            else:                                                            # packets, leaning one behind the other
                w = rnd.uniform(.08, .12)
                hh = min(top - z - .02, rnd.uniform(.1, .15))
                m = mat_for((x - w / 2, yy - .08, z + hh / 2), 'plastic')
                for q in range(3):
                    b.box(x - q * .01, x - w - q * .01, yy - .08 + q * .03, yy - .07 + q * .03, z, z + hh, m, .003)
                x -= w + .03
    # -- the framed pictures over them, the masks and toys hung at the top
    zp0 = SHELF_Z[-1] + .2
    x = xa - .05
    while x > xb_ + .1:
        w = rnd.uniform(.09, .16)
        hh = rnd.uniform(.12, .2)
        zc = zp0 + rnd.uniform(.02, .12)
        p = (x - w / 2, yb_ - .03, zc)
        b.box(x, x - w, yb_ - .03, yb_ - .02, zc - hh / 2, zc + hh / 2, kit.varnished_wood('#2a1810'), .004)
        b.box(x - .012, x - w + .012, yb_ - .032, yb_ - .03, zc - hh / 2 + .012, zc + hh / 2 - .012, mat_for(p, 'card'), .001)
        x -= w + rnd.uniform(.02, .05)
    x = xa - .06
    while x > xb_ + .1:
        zc = rnd.uniform(2.22, 2.36)
        p = (x, yb_ - .06, zc)
        if rnd.random() < .45:                                              # (a mask: a shallow face, its eyes)
            m = mat_for(p, 'plastic', 1.0)
            b.lathe([(0, -.07), (.05, -.06), (.062, 0), (.05, .06), (0, .072)], m, 16,
                    m=Matrix.Translation(p) @ Matrix.Rotation(math.pi / 2, 4, 'X') @ Matrix.Diagonal((1, 1, .35, 1)))
            for s in (-1, 1):
                b.box(p[0] + s * .022 - .008, p[0] + s * .022 + .008, p[1] - .03, p[1] - .02, zc + .005, zc + .02, kit.plastic('#1a0c08'), .002)
        else:                                                               # (a toy in its bag, hung on a nail)
            w = rnd.uniform(.07, .1)
            b.box(x - w / 2, x + w / 2, yb_ - .05, yb_ - .02, zc - .09, zc + .05, mat_for(p, 'plastic'), .006)
            b.tube([(x, yb_ - .02, zc + .05), (x, yb_ - .03, zc + .09)], .002, kit.bare_metal(), 4)
        x -= rnd.uniform(.12, .17)
    # -- the lucky cat and the daruma on the top shelf, behind the left glass (the painter's places)
    zt = SHELF_Z[-1]
    cat = (X_at(147.0, yf_ + .12), yf_ + .12)
    b.lathe([(0, 0), (.035, 0), (.04, .05), (.03, .1), (0, .11)], kit.ceramic('#f0ece4'), 16, m=Matrix.Translation((cat[0], cat[1], zt)))
    b.lathe([(0, 0), (.035, .01), (.036, .04), (0, .065)], kit.ceramic('#f0ece4'), 16, m=Matrix.Translation((cat[0], cat[1], zt + .1)))
    b.box(cat[0] + .015, cat[0] + .035, cat[1] - .04, cat[1] - .02, zt + .09, zt + .14, kit.ceramic('#f0ece4'), .006)
    b.box(cat[0] - .03, cat[0] + .03, cat[1] - .04, cat[1] - .035, zt + .04, zt + .07, kit.ceramic('#c83a2a'), .003)
    dar = (X_at(155.0, yf_ + .12), yf_ + .12)
    b.lathe([(0, 0), (.05, .005), (.065, .05), (.055, .1), (.03, .13), (0, .135)], kit.ceramic(pcol((dar[0], dar[1], zt + .07)), coat=.5), 20,
            m=Matrix.Translation((dar[0], dar[1], zt)))
    b.box(dar[0] - .03, dar[0] + .03, dar[1] - .06, dar[1] - .045, zt + .06, zt + .1, kit.ceramic('#f0e0c8'), .01)
    # -- the counter of slats, its top, the register; the grandmother's stool
    c = COUNTER
    cw = kit.varnished_wood(tuple(v * LIFT for v in kit.sample_colour((186, 660, 212, 690))), wear=.3)
    b.box(c['x0'], c['x1'], c['y'] + .02, c['y'] + .5, ZFL, c['z'] - .04, cw, .006)
    b.box(c['x0'] - .03, c['x1'] + .03, c['y'] - .03, c['y'] + .53, c['z'] - .04, c['z'], kit.varnished_wood((170, 652, 220, 657)), .008)
    k = int((c['x1'] - c['x0']) / .06)
    for i in range(k):
        x = c['x0'] + (i + .5) * (c['x1'] - c['x0']) / k
        b.box(x - .024, x + .024, c['y'], c['y'] + .02, ZFL + .03, c['z'] - .05, cw, .004, along=2)
    b.box(-6.95, -6.7, c['y'] + .15, c['y'] + .35, c['z'], c['z'] + .12, kit.plastic('#2a2a2e'), .01)
    sx, sy, sz = STOOL
    b.cyl((sx, sy, sz - .03), .17, .03, kit.varnished_wood('#3a2014'))
    for a in range(4):
        q = math.radians(45 + 90 * a)
        b.tube([(sx + .12 * math.cos(q), sy + .12 * math.sin(q), ZFL), (sx + .1 * math.cos(q), sy + .1 * math.sin(q), sz - .03)], .013,
               kit.varnished_wood('#3a2014'), 6)
    # -- the crate of balls against the right post (the painter's: x 205-219, rows 687-715, at 12.2 m)
    yc = 12.2
    cx0, cx1 = X_at(205.0, yc), X_at(219.0, yc)
    cz1 = Y_at(687.0, yc)
    crate = kit.varnished_wood('#b0662a', wear=.4)
    for (p, q) in ((cx0, cx0 + .015), (cx1 - .015, cx1)):
        b.box(p, q, yc - .14, yc + .14, ZFL, cz1, crate, .003)
    for zz in np.linspace(ZFL + .02, cz1 - .06, 4):
        b.box(cx0, cx1, yc - .15, yc - .135, zz, zz + .06, crate, .003)
        b.box(cx0, cx1, yc + .135, yc + .15, zz, zz + .06, crate, .003)
    bp = tuple(kit.on_depth(209, 679, yc - .05))
    wedges = ['#fbc209', '#e94819', '#f2ead8', '#526d90', '#b49021', '#fbc209', '#e94819', '#f2ead8']
    for i, col in enumerate(wedges):                                        # (the beach ball: eight wedges, a pale cap)
        a0 = 360.0 * i / 8 - 90 - 22.5
        b.lathe([(0, -.075), (.04, -.064), (.066, -.037), (.075, 0), (.066, .037), (.04, .064), (0, .075)], kit.plastic(col), 6,
                m=Matrix.Translation(bp) @ Matrix.Rotation(math.pi / 2, 4, 'X'), arc=(a0, a0 + 45))
    b.lathe([(0, .076), (.025, .072), (.03, .068), (0, .07)], kit.plastic('#f4ecdc'), 16, m=Matrix.Translation(bp) @ Matrix.Rotation(math.pi / 2, 4, 'X'))
    p2 = tuple(kit.on_depth(215.5, 684, yc - .12))
    for i in range(6):
        b.lathe([(0, -.045), (.04, -.02), (.045, 0), (.04, .02), (0, .045)], kit.plastic('#f090a8' if i % 2 else '#f4ecdc'), 6,
                m=Matrix.Translation(p2) @ Matrix.Rotation(math.pi / 2, 4, 'X'), arc=(60 * i, 60 * (i + 1)))
    p3 = tuple(kit.on_depth(217.5, 674, yc + .08))
    b.lathe([(0, -.05), (.043, -.025), (.05, 0), (.043, .025), (0, .05)], kit.plastic('#c8281c'), 16, m=Matrix.Translation(p3))
    b.lathe([(0, .044), (.02, .048), (0, .052)], kit.plastic('#4a8a3a'), 12, m=Matrix.Translation(p3))
    # -- the little lit showcase, bottom left behind the glass (columns 146-156, rows 648-690)
    ys = 12.6
    sx0, sx1 = X_at(146.0, ys), X_at(157.0, ys)
    sz0, sz1 = Y_at(690.0, ys), Y_at(648.0, ys)
    b.box(sx0, sx1, ys - .1, ys + .12, ZFL, sz0, kit.painted_wood('#2a3038'), .006)
    b.box(sx0, sx1, ys - .1, ys + .12, sz0, sz1, kit.glass(dirt=.1), .004)
    b.box(sx0 + .01, sx1 - .01, ys - .02, ys + .1, sz0 + .01, sz1 - .01, kit.emissive(kit.glow((147, 652, 155, 688)), .6), .002)
    for zz in np.linspace(sz0 + .06, sz1 - .06, 4):
        b.box(sx0 + .015, sx1 - .015, ys - .08, ys - .06, zz, zz + .03, kit.cardboard(pcol((sx0, ys, zz))), .002)
    # -- the bare bulb, its cord; its light, warm, the shop's only one (and a faint one from the back room)
    bx, by, bz = BULB
    b.tube([(bx, by, ZT - .05), (bx, by, bz + .07)], .003, kit.rubber(), 6)
    b.cyl((bx, by, bz + .04), .014, .035, kit.bare_metal('#8a7a5a'))
    b.lathe([(0, -.04), (.022, -.03), (.03, -.005), (.02, .02), (.013, .04)], kit.emissive('#ffd890', 6.0), 16, m=Matrix.Translation((bx, by, bz)))
    ob = b.done(coll=coll)
    lamp('dagashiya_bulb', (bx, by, bz - .01), 950.0, (1.0, .62, .30), .02, coll, ob)
    lamp('dagashiya_fill', (-7.0, 12.3, 2.3), 300.0, (1.0, .6, .3), .03, coll, ob)
    lamp('dagashiya_floor_glow', (-6.3, 11.0, .9), 60.0, (1.0, .62, .3), .03, coll, ob)      # (the bulb's light off the counter)
    lamp('dagashiya_back_glow', (x_in - .6, 11.3, 2.0), 20.0, (1.0, .6, .32), .2, coll, ob)
    for c_ in kids:
        c_.parent = ob
        c_.matrix_parent_inverse = ob.matrix_world.inverted()
    # -- the back room: shelves of stock, cartons, a table
    bb = kit.Build('dagashiya_back_room', 8)
    for x in (-9.2, -10.2):
        bb.box(x, x - .4, YN + .3, YN + 2.0, ZFL, 1.9, wood, .006)
        for z in (.5, 1.0, 1.5):
            bb.box(x, x - .4, YN + .3, YN + 2.0, z, z + .02, wood, .004)
    bb.box(-9.5, -10.4, 12.2, 13.0, .7, .74, wood, .008)
    bb.light((-9.8, 11.5, 2.2), 25.0, (1.0, .65, .35), .2)
    ob2 = bb.done(coll=coll)
    for i in range(6):
        kit.carton(.34, .26, .24, at=(-9.4 - (i % 2) * .5, YN + .6 + (i // 2) * .5, .5 + .02 + .5 * (i % 3 == 0)), face='+X', seed=i,
                   coll=coll).parent = ob2
    return ob


def proofs(part, out, final=False):
    kit.render_proofs(part, out, BOX, preview=not final, openings=[DOOR],
                      only={'front', 'interior', 'close', 'back', 'views'})
    for bx in ((190, 595, 222, 615), (150, 595, 175, 640), (185, 700, 205, 730), (195, 520, 220, 530)):
        kit.check_exposure(os.path.join(out, 'front.png'), bx)


def main():
    a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    kit.new_scene()
    kit.painting_camera()
    kit.evening_light()
    coll = bpy.data.collections.new(PART)
    bpy.context.scene.collection.children.link(coll)
    build(coll)
    if '--glb' in a:
        kit.export_glb(coll, OUT)
    if '--proofs' in a:
        proofs(coll, a[a.index('--proofs') + 1], '--final' in a)


if __name__ == '__main__':
    main()
