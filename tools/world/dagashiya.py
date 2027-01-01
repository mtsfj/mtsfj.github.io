"""The dagashi-ya (だがし) and the house it is the ground floor of (Kirua's: the red clapboard house on the street's
left), in 3D, whole: four walls, the hipped roof of kawara, the shop and its sweets, the room behind the bay window.
Built on the street's kit (tools/world/kit.py: its camera, its calibrated evening, its materials and generators).

    blender -b --factory-startup -P tools/world/dagashiya.py -- [--proofs DIR] [--final] [--glb]
        builds it; --proofs DIR: the stills (front.png, compare.png, close.png, interior.png, back.png, views.png: eight
        angles, one from above) in preview quality unless --final, and the exposure check of its main surfaces;
        --glb: assets/world_parts/dagashiya.glb (kit.export_glb: the web's light version)

Where (the painting's camera; tools/zombie_sol.py, tools/left_eaves.py, tools/kirua_bay_window.py): the shop's front 5.48 m
left of the eye's line (its navy post at column 140, its feet (140, 745), (225, 728)), the upper floor's front 5.35 m
(its corners at columns 158 and 325.5: 9.42 m and 13.71 m ahead), its eave 4.80 m out, the tiles' tops on the painter's
ray s 1.110 (6.74 m up), the wall's top under the soffit on s 0.983; the bay's opening between columns 219 and 307, its
lintel and sill on the rays 0.888 and 0.634; the big screen between columns 238 and 326 on the rays 0.436 and 0.1965; the
drinks canopy's fascia on the rays 0.168 and 0.1175 from column 300 to 382. The house runs 5 m back from the street.
Colours are poster boxes (the kit makes each surface look, under its evening, as that box of the painting).
The sides and the back are built as such a house's are: windows with curtains, a back door, its step and hood, outdoor
units, meters, pipes, a water heater, downpipes to the ground.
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


def D_at(x, X):
    return F * X / (x - CX)


def Y_at(row, D):
    return EYE + (CY - row) * D / F


def X_at(x, D):
    return (x - CX) * D / F


def ray_Z(s, X):
    return EYE + s * abs(X)


XS, XU, XB = -5.48, -5.35, -10.35                # the shop's front, the upper floor's front, the back wall
DN, DF = D_at(158.0, XU), D_at(325.5, XU)        # the end walls (9.42, 13.71 m)
YC, LEN = (DN + DF) / 2, DF - DN
Z1 = 2.80                                        # the ground floor's top
Z_ROOM = 3.95                                    # the upper room's floor
Z_WALL = ray_Z(0.983, XU)                        # 6.67
EAVE_X, EAVE_Z = -4.80, ray_Z(1.110, 4.80)       # 6.74
D0 = D_at(140.0, XS)                             # the shop's near post
D_DOOR0, D_MID, D_POST1, D_SHOP1 = D_at(146.0, XS), D_at(181.0, XS), D_at(225.0, XS), D_at(228.0, XS)
Z_HEAD = Y_at(537.0, D_at(150.0, XS))            # the shop door's head (2.16)
Z_FASCIA = ray_Z(0.2435, XS)                     # the fascia's top round the sign (2.74)
WIN = (D_at(219.0, XU), D_at(307.0, XU), ray_Z(0.634, XU), ray_Z(0.888, XU))
SCREEN_X = XU + 0.13
SCREEN = (D_at(238.0, SCREEN_X), D_at(326.0, SCREEN_X), ray_Z(0.1965, SCREEN_X), ray_Z(0.436, SCREEN_X))
CANOPY_X = -4.50
BOX = (110, 40, 400, 770)                        # the part in the painting (compare.png)

# the painting's colours (poster boxes)
C_WALL = (165, 150, 210, 230)                    # the clapboard
C_TRIM = (213, 185, 217, 300)                    # the bay's pink casing
C_NAVY = (141, 600, 145, 700)
C_PANEL = (150, 705, 175, 740)
C_SIGN = (175, 515, 220, 530)                    # the sign's peach (under its letters)
C_INK = (180, 495, 190, 505)
C_TILE = (250, 175, 320, 235)
C_SCREEN_FRAME = (235, 415, 242, 525)


def build(coll):
    rnd = random.Random(11)
    K = dict(coll=coll)
    boards = kit.painted_wood(kit.albedo(C_WALL, 1.25), under='#5a3a30', flakes=.05, wear=.3, tone=.12)
    boards_side = kit.painted_wood(kit.albedo(C_WALL, 1.1), under='#5a3a30', flakes=.05, wear=.3, tone=.12)
    trim = kit.painted_wood(C_TRIM, wear=.3)
    navy = kit.painted_wood(C_NAVY, under='#4a4a58', flakes=.12, wear=.4)
    parts = []
    P = parts.append

    # ================================================================ walls
    # -- the street: the shop's floor (the shop, the store door behind the drinks machines) and the upper floor (the bay)
    gh = Z1 - WALK
    store = (12.35, 13.15)
    ops = [(D0 - YC, 0, D_SHOP1 - YC, Z_FASCIA + .02 - WALK), (store[0] - YC, .23, store[1] - YC, 2.1)]
    P(kit.boards_wall(LEN, gh, mat=boards, direction='H', board=.19, openings=ops, at=(XS, YC, WALK), face='+X', seed=1, **K))
    uh = Z_WALL - Z1
    bay = (WIN[0] - .1 - YC, WIN[2] - .06 - Z1, WIN[1] + .1 - YC, WIN[3] + .1 - Z1)
    P(kit.boards_wall(LEN, uh, mat=boards, direction='H', board=.19, openings=[bay], at=(XU, YC, Z1), face='+X', seed=2, **K))
    b = kit.Build('dagashiya_belt', 3)
    b.box(-LEN / 2 - .05, LEN / 2 + .05, -.06, .18, -.06, .08, trim, .01)            # (the belt over the overhang)
    b.box(-LEN / 2, LEN / 2, 0, .14, -.09, -.06, kit.varnished_wood('#3a2420'), .004)
    P(b.done((XU, YC, Z1), '+X', coll))
    P(kit.wooden_door(.8, 1.87, mat=kit.painted_metal('#4a4c50', wear=.5), style='slit', at=(XS - .02, (store[0] + store[1]) / 2, WALK + .23),
                      face='+X', **K))
    # -- the near end wall (face on to the eye: in the gap by the dojo, over its roof), the far end, the back
    xc = (XU + XB) / 2
    xg = (XS + XB) / 2                                                         # (the ground storey's end walls stop at the
    wn = [(-.4, 4.7, .4, 5.6), (1.3, 4.7, 2.3, 5.6)]                           #  shop's front, the upper ones at their own)
    P(kit.boards_wall(XS - XB, Z1 - WALK, mat=boards_side, direction='H', board=.19, at=(xg, DN, WALK), face='-Y', seed=13, **K))
    P(kit.boards_wall(XU - XB, Z_WALL - Z1, mat=boards_side, direction='H', board=.19, openings=[(a, b_ - Z1 + WALK, c, d - Z1 + WALK)
                      for a, b_, c, d in wn], at=(xc, DN, Z1), face='-Y', seed=3, **K))
    for (x0, z0, x1, z1), cur in zip(wn, ('#c8a87a', '#8a9aa8')):
        P(kit.window(x1 - x0, z1 - z0, 2, 1, frame=trim, curtain=cur, lit='#e8a860', room=.04, at=(xc + (x0 + x1) / 2, DN - .02, WALK + z0),
                     face='-Y', **K))
    wf = [(-1.6, .85, -.6, 1.7), (-2.2, 4.65, -1.1, 5.75), (.6, 4.65, 1.6, 5.75)]
    sh_ = xg - xc                                                              # (from the upper wall's frame to the ground one's)
    far = kit.boards_wall(XS - XB, Z1 - WALK, mat=boards_side, direction='H', board=.19,
                          openings=[(a + sh_, b_, c + sh_, d) for a, b_, c, d in wf if b_ < Z1], at=(xg, DF, WALK), face='+Y', seed=4, **K)
    P(far)
    P(kit.boards_wall(XU - XB, Z_WALL - Z1, mat=boards_side, direction='H', board=.19, openings=[(a, b_ - Z1 + WALK, c, d - Z1 + WALK)
                      for a, b_, c, d in wf if b_ > Z1], at=(xc, DF, Z1), face='+Y', seed=14, **K))
    for (x0, z0, x1, z1), lit, cur in zip(wf, ('#d8a868', '#e0a060', None), ('#7a8a98', '#c8a87a', '#a8786a')):
        P(kit.window(x1 - x0, z1 - z0, 2, 1, frame=trim, curtain=cur, lit=lit, room=.04, at=(xc - (x0 + x1) / 2, DF + .02, WALK + z0),
                     face='+Y', hood=z0 > 3, **K))
    P(kit.ac_unit(stand='feet', **kit.on_wall(far, 1.9, .02)))
    P(kit.electric_meter(**kit.on_wall(far, .2, 1.55)))
    P(kit.vent(**kit.on_wall(far, -1.2, 3.25)))
    P(kit.pipes([[(0, -.05, 1.75), (0, -.05, 2.9), (-.4, -.05, 2.9), (-.4, -.05, 3.9)]], **kit.on_wall(far, 2.2, 0)))
    bd = (-1.3, 0, -.5, 2.05)
    wb = [(.6, 1.05, 1.6, 1.85), (-1.9, 4.65, -.6, 5.75), (.5, 4.65, 1.8, 5.75)]
    back = kit.boards_wall(LEN, Z_WALL - WALK, mat=boards_side, direction='H', board=.19, openings=[bd] + wb, at=(XB, YC, WALK),
                           face='-X', seed=5, **K)
    P(back)
    bx = lambda uu: YC - uu                                                     # (the back wall's u, its world y)
    P(kit.wooden_door(.8, 2.05, style='half', mat='#4a5a58', lit='#e8b070', at=(XB, bx(-.9), WALK), face='-X', **K))
    P(kit.step(1.0, .34, .14, at=(XB - .01, bx(-.9), WALK), face='-X', **K))
    P(kit.awning(1.1, .5, .16, '#5a3a44', at=(XB - .02, bx(-.9), WALK + 2.3), face='-X', valance=.08, **K))
    P(kit.wall_lamp('cone', **kit.on_wall(back, -.2, 2.2)))
    for (x0, z0, x1, z1), lit, cur in zip(wb, ('#e0b070', None, '#d8a060'), (None, '#c8a87a', '#8a5a4a')):
        P(kit.window(x1 - x0, z1 - z0, 2, 1, frame=trim, curtain=cur, lit=lit, room=.04, at=(XB - .02, bx((x0 + x1) / 2), WALK + z0),
                     face='-X', **K))
        if z0 > 3:
            P(kit.balcony(x1 - x0 + .2, .35, .8, slab=False, at=(XB - .02, bx((x0 + x1) / 2), WALK + z0 - .05), face='-X', **K))
    P(kit.ac_unit(stand='feet', **kit.on_wall(back, 1.1, .02)))
    P(kit.ac_unit(**kit.on_wall(back, -1.25, 3.2)))
    P(kit.electric_meter(**kit.on_wall(back, -2.0, 1.5)))
    b = kit.Build('dagashiya_heater', 6)                                       # (the water heater, its flue, its pipe)
    b.box(-.22, .22, -.26, 0, .55, 1.35, kit.painted_metal('#c8c4b8', wear=.4), .02)
    b.box(-.16, .16, -.265, -.26, .95, 1.15, kit.plastic('#3a3a3a'), .004)
    b.tube([(0, -.13, 1.35), (0, -.13, 1.55), (0, -.45, 1.55)], .04, kit.galvanised(), 12)
    b.tube([(-.12, -.05, .55), (-.12, -.05, .2), (-.12, -.25, .2), (-.12, -.25, .0)], .015, kit.bare_metal('#b87a4a'), 8)
    hw = kit.on_wall(back, 2.0, 0)
    P(b.done(hw['at'], hw['face'], coll))
    # -- floors, the base course
    b = kit.Build('dagashiya_floors', 7)
    fl = kit.varnished_wood('#4a2e1e', streaks=0)
    b.box(XB + .1, XU - .1, DN + .1, DF - .1, Z1 - .1, Z1, fl, 0)
    b.box(XB + .1, XU - .1, DN + .1, DF - .1, Z_ROOM - .08, Z_ROOM, fl, 0)
    b.box(XB + .1, XU - .1, DN + .1, DF - .1, Z_WALL - .05, Z_WALL, kit.plaster('#6a5a4a', streaks=0), 0)
    base = kit.concrete('#5a5258', splash=.6)
    b.box(XB - .04, XS + .02, DN - .04, DN + .1, WALK, WALK + .22, base, .01)
    b.box(XB - .04, XS + .02, DF - .1, DF + .04, WALK, WALK + .22, base, .01)
    b.box(XB - .04, XB + .1, DN, DF, WALK, WALK + .22, base, .01)
    P(b.done(coll=coll))

    # ================================================================ the eaves and the hipped roof (its own shape), gutters
    P(hip_roof(coll))
    ex1, ed0, ed1 = XB - .55, DN - .21, DF + .35
    P(kit.gutter(ed1 - ed0, 4.1, 1, setback=EAVE_X - XU, pipe_in=.38, at=(EAVE_X + .02, (ed0 + ed1) / 2, EAVE_Z - .07), face='+X', **K))
    P(kit.gutter(ed1 - ed0, 6.3, -1, setback=.55, pipe_in=.38, at=(ex1 - .02, (ed0 + ed1) / 2, EAVE_Z - .07), face='-X', **K))
    P(kit.gutter(EAVE_X - ex1, 6.3, 1, setback=.21, downpipe=False, at=((EAVE_X + ex1) / 2, ed0 - .02, EAVE_Z - .07), face='-Y', **K))
    P(kit.gutter(EAVE_X - ex1, 6.3, 1, setback=.35, downpipe=False, at=((EAVE_X + ex1) / 2, ed1 + .02, EAVE_Z - .07), face='+Y', **K))

    # ================================================================ the big screen
    sd0, sd1, sz0, sz1 = SCREEN
    b = kit.Build('dagashiya_screen', 8)
    fr = kit.painted_metal(C_SCREEN_FRAME, wear=.3)
    w_, h_ = sd1 - sd0, sz1 - sz0
    b.box(-w_ / 2, w_ / 2, -.07, 0, 0, h_, fr, .012)
    nb = 16                                                                  # (its rows of light: the painted screen's colours,
    for i in range(nb):                                                      #  row band by row band, grass to sky)
        r0 = 532 - (532 - 428) * (i + 1) / nb
        r1 = 532 - (532 - 428) * i / nb
        b.box(-w_ / 2 + .05, w_ / 2 - .05, -.075, -.07, .05 + (h_ - .1) * i / nb, .05 + (h_ - .1) * (i + 1) / nb,
              kit.emissive(kit.glow((262, int(r0), 312, max(int(r0) + 1, int(r1)))), .32), 0)
    for s in (-1, 1):
        for zz in (.25, h_ - .25):
            b.box(s * (w_ / 2 - .45) - .03, s * (w_ / 2 - .45) + .03, 0, SCREEN_X - XU + .02, zz - .06, zz + .06, kit.painted_metal('#2a2a2e'), .004)
    b.tube([(w_ / 2 - .2, 0, 0), (w_ / 2 - .2, .05, -.4), (w_ / 2 - .2, SCREEN_X - XU + .02, -.6)], .01, kit.rubber(), 6)
    P(b.done((SCREEN_X, (sd0 + sd1) / 2, sz0), '+X', coll))

    # ================================================================ the bay window and Kirua's room
    d0w, d1w, z0w, z1w = WIN
    P(kit.window(d1w - d0w, z1w - z0w, 2, 1, frame=trim, at=(XU, (d0w + d1w) / 2, z0w), face='+X', **K))
    P(kit.room(3.4, 2.7, 2.35, 'living', walls='#b08458', floor='#6a4428', watts=140, seed=3,
               at=(XU - .16, (d0w + d1w) / 2 + .1, Z_ROOM), face='+X', **K))
    P(kirua_desk(coll, d1w))

    # ================================================================ the shop
    P(shop(coll, navy, rnd))

    # ================================================================ the drinks canopy (a lean-to of kawara off the front)
    zf_t, zf_b = ray_Z(0.168, CANOPY_X), ray_Z(0.1175, CANOPY_X)
    cd0, cd1 = D_SHOP1 + .02, D_at(382.0, CANOPY_X)
    run = abs(XS - CANOPY_X)
    P(kit.kawara_roof(cd1 - cd0, run, 14, ridge=False, at=(CANOPY_X, (cd0 + cd1) / 2, zf_t - .02), face='+X', seed=9, **K))
    P(kit.gutter(cd1 - cd0, zf_t - WALK - .15, 1, setback=run, pipe_in=.15, at=(CANOPY_X - .02, (cd0 + cd1) / 2, zf_t - .06),
                 face='+X', **K))
    b = kit.Build('dagashiya_canopy_frame', 10)
    iron = kit.painted_metal('#2a2628', wear=.4)
    wd = kit.varnished_wood('#4a2a1e')
    b.box(CANOPY_X - .035, CANOPY_X, cd0, cd1, zf_b, zf_t - .03, wd, .006)       # (its fascia board)
    for i in range(3):
        d = cd0 + .25 + i * (cd1 - cd0 - .5) / 2
        b.tube([(XS + .02, d, zf_t + .1), (XS + .02, d, zf_t - .5), (CANOPY_X - .25, d, zf_t - .08)], .016, iron, 8)
    P(b.done(coll=coll))
    P(kit.wall_lamp('cone', at=(XS + .02, (cd0 + cd1) / 2, zf_t + .02), face='+X', **K))
    return parts


def screen_material():
    """the big screen lit: an image of its own (the painted screen's sky at its top, its grass below, the sea's band
    between: their colours), scan lines across; not the painting's picture"""
    m = bpy.data.materials.new('dagashiya_screen')
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes['Principled BSDF']
    tc = nt.nodes.new('ShaderNodeTexCoord')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(tc.outputs['Generated'], sep.inputs[0])
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    nt.links.new(sep.outputs['Z'], ramp.inputs['Fac'])
    cr = ramp.color_ramp
    col = lambda bx: tuple(kit.glow(bx)) + (1,)
    cr.elements[0].position, cr.elements[0].color = 0.0, col((250, 505, 320, 530))
    cr.elements[1].position, cr.elements[1].color = 0.42, col((250, 490, 320, 500))
    cr.elements.new(0.5).color = col((250, 470, 320, 482))
    cr.elements.new(0.75).color = col((250, 430, 320, 450))
    wv = nt.nodes.new('ShaderNodeTexWave')
    wv.bands_direction = 'Z'
    wv.inputs['Scale'].default_value = 60.0
    nt.links.new(tc.outputs['Generated'], wv.inputs['Vector'])
    mix = nt.nodes.new('ShaderNodeMix')
    mix.data_type = 'RGBA'
    ins = {s.identifier: s for s in mix.inputs}
    mf = nt.nodes.new('ShaderNodeMath')
    mf.operation = 'MULTIPLY'
    mf.inputs[1].default_value = 0.25
    nt.links.new(wv.outputs['Fac'], mf.inputs[0])
    nt.links.new(mf.outputs[0], ins['Factor_Float'])
    nt.links.new(ramp.outputs['Color'], ins['A_Color'])
    ins['B_Color'].default_value = (0, 0, 0, 1)
    nt.links.new({o.identifier: o for o in mix.outputs}['Result_Color'], b.inputs['Emission Color'])
    b.inputs['Emission Strength'].default_value = 1.0
    b.inputs['Base Color'].default_value = (0.02, 0.02, 0.02, 1)
    b.inputs['Roughness'].default_value = 0.15
    m['kit_emit'] = list(kit.glow((250, 430, 320, 530)))
    return m


def hip_roof(coll, pitch=25.0):
    """the hipped roof: its deck on each slope, rows of round tiles down every slope (cut along the hips), the tiles'
    round ends along the eaves, the hips' and the ridge's caps; the fascia and the soffit all round"""
    b = kit.Build('dagashiya_roof', 12)
    tile = kit.kawara('#2c3044')
    deck = kit.kawara('#262a3c')
    wd = kit.painted_wood('#1c1e2c', wear=.3)
    xs, xb, d0, d1, z = EAVE_X, XB - .55, DN - .21, DF + .35, EAVE_Z - .06
    t = math.tan(math.radians(pitch))
    w, L = xs - xb, d1 - d0
    s = min(w, L) / 2
    h = s * t
    A, B_, C_, D_ = (xs, d0, z), (xs, d1, z), (xb, d1, z), (xb, d0, z)
    if L <= w:
        r1, r2 = (xs - s, (d0 + d1) / 2, z + h), (xb + s, (d0 + d1) / 2, z + h)
        slopes = [[A, B_, r1], [B_, C_, r2, r1], [C_, D_, r2], [D_, A, r1, r2]]
        hips = [(A, r1), (B_, r1), (C_, r2), (D_, r2), (r1, r2)]
    else:
        r1, r2 = ((xs + xb) / 2, d0 + s, z + h), ((xs + xb) / 2, d1 - s, z + h)
        slopes = [[A, B_, r2, r1], [B_, C_, r2], [C_, D_, r1, r2], [D_, A, r1]]
        hips = [(A, r1), (D_, r1), (B_, r2), (C_, r2), (r1, r2)]
    for f in slopes:
        v = np.array(f, float)
        b.add(v, [list(range(len(f)))], deck)
        b.add(v - [0, 0, .04], [list(range(len(f)))[::-1]], wd)
    eaves = [(A, B_, (1, 0)), (B_, C_, (0, 1)), (C_, D_, (-1, 0)), (D_, A, (0, -1))]
    for (P0, P1, nrm) in eaves:
        P0, P1 = np.array(P0, float), np.array(P1, float)
        e = P1 - P0
        Le = np.linalg.norm(e)
        eu = e / Le
        inward = -np.array([nrm[0], nrm[1], 0.0])
        n = int(Le / .26)
        for i in range(n):
            a = (i + .5) * Le / n
            run = min(a, Le - a, s) - .03
            if run <= .05:
                continue
            p0 = P0 + eu * a + [0, 0, .04]
            p1 = p0 + inward * run + [0, 0, run * t]
            b.tube([tuple(p0), tuple(p1)], .052, tile, 10)
            b.tube([tuple(p0 - inward * .04), tuple(p0 + inward * .005)], .06, tile, 12)
        q0, q1 = P0 - eu * .02, P1 + eu * .02                                   # (the fascia under this eave)
        b.add(np.array([q0 + [0, 0, -.2], q1 + [0, 0, -.2], q1 + [0, 0, .01], q0 + [0, 0, .01]]), [[0, 1, 2, 3]], wd)
    for p, q in hips:
        b.tube([tuple(np.array(p) + [0, 0, .07]), tuple(np.array(q) + [0, 0, .09])], .085, tile, 12)
        b.tube([tuple(np.array(p) + [0, 0, .14]), tuple(np.array(q) + [0, 0, .16])], .06, tile, 12)
    sof = kit.painted_wood('#1a1a26', wear=.2, streaks=0)
    zs = Z_WALL - .02
    for (x0, x1, y0, y1) in ((xs, XU, d0, d1), (XB, xb, d0, d1), (xs, xb, d0, DN), (xs, xb, DF, d1)):
        b.box(min(x0, x1), max(x0, x1), min(y0, y1), max(y0, y1), zs - .03, zs, sof, 0)
    for i in range(int(L / .45)):
        y = d0 + .2 + i * .45
        b.box(xs + .03, XU, y, y + .06, zs - .1, zs - .03, sof, .004)
    return b.done(coll=coll)


def kirua_desk(coll, d1w):
    """on the room's far wall, face on to the street's eye through the bay: the framed poster of the mountain, the desk
    and its monitor lit, the chair's back, a lamp"""
    b = kit.Build('dagashiya_kirua_desk', 13)
    rd1 = d1w + .4
    wood = kit.varnished_wood('#6a4428')
    dark = kit.plastic('#141416')
    pz0, pz1 = Y_at(300.0, rd1), Y_at(268.0, rd1)
    px0, px1 = X_at(240.0, rd1), X_at(290.0, rd1)
    b.box(px0, px1, rd1 - .03, rd1, pz0, pz1, kit.varnished_wood('#1e1410'), .006)
    b.box(px0 + .04, px1 - .04, rd1 - .035, rd1 - .03, pz0 + .04, pz1 - .04, kit.cardboard((250, 280, 280, 295)), .001)
    b.prism([(px0 + .1, pz0 + .06), (px1 - .1, pz0 + .06), ((px0 + px1) / 2, pz1 - .1)], .004, kit.cardboard('#e8e4ec'), 0,
            m=Matrix.Translation((0, rd1 - .036, 0)))
    dz = Z_ROOM + .74
    b.box(-5.6, -7.1, rd1 - .62, rd1 - .02, dz - .04, dz, wood, .01)
    b.box(-6.55, -7.05, rd1 - .58, rd1 - .05, Z_ROOM, dz - .04, wood, .008)
    for i in range(3):
        b.box(-6.78, -6.82, rd1 - .6, rd1 - .58, Z_ROOM + .15 + i * .22, Z_ROOM + .18 + i * .22, kit.bare_metal('#b8925a'), .003)
    b.box(-5.62, -5.67, rd1 - .58, rd1 - .06, Z_ROOM, dz - .04, wood, .004)
    mx0, mx1 = X_at(232.0, rd1 - .3), X_at(266.0, rd1 - .3)
    b.box(mx0, mx1, rd1 - .3, rd1 - .27, dz + .12, dz + .5, dark, .006)
    b.box(mx0 + .02, mx1 - .02, rd1 - .305, rd1 - .3, dz + .14, dz + .48, kit.emissive((232, 322, 265, 342), 1.0), 0)
    b.box((mx0 + mx1) / 2 - .03, (mx0 + mx1) / 2 + .03, rd1 - .27, rd1 - .22, dz, dz + .13, dark, .004)
    b.box(mx0 + .05, mx1 - .05, rd1 - .5, rd1 - .38, dz, dz + .02, dark, .004)
    b.cyl((-6.2, rd1 - .95, Z_ROOM + .42), .22, .06, dark)
    b.box(-6.35, -6.05, rd1 - 1.18, rd1 - 1.12, Z_ROOM + .5, Z_ROOM + 1.05, dark, .02)
    b.cyl((-6.2, rd1 - .95, Z_ROOM + .05), .025, .37, kit.bare_metal())
    b.cyl((-5.75, rd1 - .15, dz), .012, .4, kit.bare_metal())
    b.cyl((-5.75, rd1 - .15, dz + .36), .12, .12, kit.fabric('#e8c890'), r1=.07)
    b.light((-5.75, rd1 - .15, dz + .33), 25.0, (1.0, .7, .4), .05)
    return b.done(coll=coll)


def shop(coll, navy, rnd):
    """the shop: its navy frame, the sign, the sliding glass doors (one shut, its twin slid open behind), the track;
    inside: the floor's boards, the walls, the far wall's shelves packed with jars and boxes, masks and cards hung over
    them, the counter of slats, the register, a crate of toys, the pendant lamp"""
    K = dict(coll=coll)
    b = kit.Build('dagashiya_shop', 14)
    XF = XS
    glass_ = kit.glass()
    alu = kit.bare_metal('#a8a8ac')
    panel = kit.painted_wood('#0a0e1c', under='#3a3a48', wear=.3)
    b.box(XF + .02, XF - .12, D0, D_DOOR0, WALK, Z_HEAD, navy, .008)
    b.box(XF + .02, XF - .12, D_POST1, D_SHOP1, WALK, Z_HEAD, navy, .008)
    b.box(XF + .02, XF - .16, D0, D_SHOP1, Z_HEAD, Z_HEAD + .06, navy, .006)
    b.box(XF + .02, XF - .10, D0, D_SHOP1, Z_HEAD + .06, Z_FASCIA, navy, .006)
    b.box(XF + .05, XF - .10, D0 - .02, D_SHOP1 + .02, Z_FASCIA, Z_FASCIA + .04, navy, .008)
    b.box(XF, XF - .14, D_DOOR0, D_POST1, WALK, WALK + .035, alu, .003)
    for dx in (-.05, -.10):
        b.box(XF + dx + .006, XF + dx - .006, D_DOOR0, D_POST1, WALK + .035, WALK + .05, alu, .002)

    def sdoor(x, d0, d1):
        t, w = .035, .045
        b.box(x, x - t, d0, d0 + w, WALK + .04, Z_HEAD, navy, .004)
        b.box(x, x - t, d1 - w, d1, WALK + .04, Z_HEAD, navy, .004)
        b.box(x, x - t, d0, d1, Z_HEAD - .06, Z_HEAD, navy, .004)
        b.box(x, x - t, d0, d1, .80, .86, navy, .004)
        b.box(x - .008, x - t + .008, d0 + w, d1 - w, WALK + .04, .80, panel, .003)
        for k, (a, c) in enumerate(((.12, .27), (.36, .51))):
            dd = d0 + w + .06 + k * .30
            b.box(x + .004, x - .008, dd, dd + .2, WALK + a, WALK + c + .08, navy, .006)
        b.box(x - .015, x - .021, d0 + w, d1 - w, .86, Z_HEAD - .06, glass_, 0)
        b.box(x + .004, x - .004, d1 - .1, d1 - .07, .95, 1.15, alu, .003)
    sdoor(XF - .04, D_DOOR0, D_MID + .02)
    sdoor(XF - .085, D_DOOR0 + .03, D_MID + .05)
    b.box(XF - .035, XF - .038, D_DOOR0 + .05, D_DOOR0 + .16, .95, 1.36, kit.cardboard('#e8e0d0'), .001)
    # (inside)
    d_in, d_far, x_in = max(D0, DN) + .13, D_SHOP1 - .04, -9.0
    fl = kit.varnished_wood((186, 705, 200, 725))
    n = int((d_far - D0) / .15)
    for i in range(n):
        y0 = D0 + .05 + i * (d_far - D0 - .05) / n
        b.box(XF - .02, x_in, y0 + .002, y0 + (d_far - D0 - .05) / n - .002, WALK - .02, WALK + .02, fl, .002, along=0)
    wl = kit.plaster('#6a4a38', streaks=0, splash=0)
    b.box(XF - .05, x_in, d_far, d_far + .06, WALK, Z1 - .1, wl, 0)
    b.box(XF - .12, x_in, d_in, d_in + .06, WALK, Z1 - .1, wl, 0)
    b.box(x_in, x_in - .06, d_in, d_far, WALK, Z1 - .1, wl, 0)
    b.box(XF - .05, x_in, d_in, d_far, Z1 - .12, Z1 - .1, kit.varnished_wood('#3a2418', streaks=0), 0)
    for i in range(7):
        x = XF - .3 - i * .45
        b.box(x, x - .06, d_in, d_far, Z1 - .2, Z1 - .12, kit.varnished_wood('#2a1a12'), .004)
    sh = kit.varnished_wood((186, 585, 225, 592))
    d_back, d_front = d_far, d_far - .26
    shelf_z = (.85, 1.11, 1.45, 1.73)
    for x in (-5.49, -7.25, -8.25):
        b.box(x, x - .03, d_front, d_back, WALK, shelf_z[-1] + .04, sh, .004)
    kids = []
    goods = [kit.albedo((x, y, x + 5, y + 4), 1.0) for x in range(152, 222, 9) for y in range(594, 648, 11)]   # (the painted shelves')
    for j, z in enumerate(shelf_z):
        b.box(-5.51, -8.28, d_front, d_back, z - .025, z, sh, .004)
        top = shelf_z[j + 1] - .03 if j + 1 < len(shelf_z) else z + .24
        x = -5.58
        while x > -8.2:
            if rnd.random() < .6:
                r = rnd.uniform(.045, .06)
                h = min(top - z - .04, rnd.uniform(.15, .21))
                kids.append(kit.jar(h, r, [rnd.choice(goods) for _ in range(2)], rnd.choice(['#a83028', '#c8a040', '#305a7a']),
                                    at=(x - r, d_front + .12, z), face='-Y', seed=rnd.random(), **K))
                x -= 2 * r + .01
            else:
                w = rnd.uniform(.08, .14)
                kids.append(kit.carton(w, .16, min(top - z - .02, rnd.uniform(.08, .18)), rnd.choice(goods), tape=False,
                                       at=(x - w / 2, d_front + .12, z), face='-Y', seed=rnd.random(), **K))
                x -= w + .01
    for k in range(18):
        x = -5.56 - k * .15 - rnd.uniform(0, .03)
        z = rnd.uniform(1.88, 2.4)
        if k % 3 == 0:
            b.lathe([(0, -.075), (.06, -.06), (.075, 0), (.06, .06), (0, .075)], kit.ceramic('#ece4d8'), 16,
                    m=Matrix.Translation((x, d_far - .02, z)) @ Matrix.Rotation(math.pi / 2, 4, 'X') @ Matrix.Diagonal((1, 1, .35, 1)))
        else:
            b.box(x, x - rnd.uniform(.1, .15), d_far - .012, d_far, z - .09, z + .09, kit.cardboard(rnd.choice(goods)), .002)
    c0, c1 = 10.45, 10.75
    cw = kit.varnished_wood((186, 660, 212, 690))
    b.box(-5.62, -7.0, c0 + .02, c1, WALK, .92, cw, .006)
    b.box(-5.59, -7.03, c0 - .02, c1 + .02, .92, .96, sh, .008)
    for i in range(19):
        x = -5.64 - i * .072
        b.box(x, x - .055, c0, c0 + .02, WALK + .03, .9, cw, .004, along=2)
    b.box(-6.5, -6.8, c0 + .05, c0 + .25, .96, 1.08, kit.plastic('#2a2a2e'), .01)
    for i in range(3):
        kids.append(kit.jar(.17, .055, [goods[i], goods[i + 3]], at=(-5.8 - i * .18, c0 + .13, .96), face='-Y', seed=i, **K))
    kids.append(kit.crate(.32, .22, .44, at=(-5.72, 10.28, WALK), face='+X', seed=3, **K))
    b.lathe([(0, -.075), (.075, 0), (0, .075)], kit.plastic('#d04a3a'), 16, m=Matrix.Translation((-5.66, 10.26, .7)))
    lx, ld = -5.68, 10.15
    b.tube([(lx, ld, Z1 - .12), (lx, ld, 2.18)], .004, kit.rubber(), 6)
    b.lathe([(.10, 0), (.1, .004), (.05, .05), (.02, .08), (0, .085)], kit.enamel('#26403c'), 24, m=Matrix.Translation((lx, ld, 2.1)))
    b.lathe([(0, -.012), (.022, -.004), (.030, .018), (.02, .045), (0, .05)], kit.emissive('#ffe6b8', 4.0), 14,
            m=Matrix.Translation((lx, ld, 2.08)))
    b.light((lx, ld, 2.04), 30.0, (1.0, .66, .36), .05)
    b.light((-6.4, 10.4, Z1 - .25), 140.0, (1.0, .7, .42), .3)
    b.light((-5.9, 10.6, 1.6), 40.0, (1.0, .72, .45), .2)
    ob = b.done(coll=coll)
    for c in kids:
        c.parent = ob
        c.matrix_parent_inverse = ob.matrix_world.inverted()
    Zs = (2.21, 2.68)
    sg = kit.sign_box(D_SHOP1 - D0 - .2, Zs[1] - Zs[0], .09, body=navy, face_mat=kit.lightbox(kit.glow(C_SIGN), 1.9), trim=navy,
                      text_='だがし', text_mat=kit.plastic('#4a1a10'), text_h=.28, brackets='wall',
                      at=(XF + .02, (D0 + D_SHOP1) / 2 + .02, sum(Zs) / 2), face='+X', **K)
    sg.parent = ob
    sg.matrix_parent_inverse = ob.matrix_world.inverted()
    return ob


# ---------------------------------------------------------------- proofs (stills only)
def proofs(part, out, final=False):
    pv = not final
    kit.render_proofs(part, out, BOX, preview=pv, only={'front'})
    for bx in ((285, 385, 320, 410), (195, 520, 220, 530), (330, 240, 370, 258), (150, 700, 175, 740)):
        kit.check_exposure(os.path.join(out, 'front.png'), bx)
    c = Vector((-7.8, 11.6, 3.2))
    k = 1.0 if final else .5
    kit.shot(os.path.join(out, 'close.png'), kit.view_camera((-3.0, 9.0, 2.0), (-5.6, 10.3, 1.6), 35), (1600, 1000), k, preview=pv)
    kit.shot(os.path.join(out, 'interior.png'), kit.view_camera((-5.2, 9.75, 1.45), (-6.8, 10.95, 1.35), 22), (1600, 1000), k, preview=pv)
    kit.shot(os.path.join(out, 'back.png'), kit.view_camera((-17.0, 17.0, 4.0), c, 32), (1600, 1000), k, preview=pv)
    tiles = []
    for a, up in ((-60, 1.0), (-20, 1.0), (20, 1.0), (60, 1.0), (110, 1.0), (160, 1.0), (230, 1.0), (40, 12.0)):
        r = math.radians(a)
        R = 13.0 if up < 5 else 6.0
        eye = (c.x + R * math.cos(r), c.y + R * math.sin(r), c.z + up)
        kit.shot(os.path.join(out, '_v.png'), kit.view_camera(eye, c, 30), (640, 400), 1.0, preview=True)
        tiles.append(kit.read_png(os.path.join(out, '_v.png')))
    os.remove(os.path.join(out, '_v.png'))
    kit.write_png(os.path.join(out, 'views.png'), np.concatenate([np.concatenate(tiles[:4], 1), np.concatenate(tiles[4:], 1)], 0))


def main():
    a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    kit.new_scene()
    kit.painting_camera()
    kit.evening_light()
    coll = bpy.data.collections.new('dagashiya')
    bpy.context.scene.collection.children.link(coll)
    build(coll)
    if '--glb' in a:
        kit.export_glb(coll, OUT)
    if '--proofs' in a:
        proofs(coll, a[a.index('--proofs') + 1], '--final' in a)


if __name__ == '__main__':
    main()
