"""The dagashi-ya (だがし) and the house it is the ground floor of (Kirua's: the red clapboard house on the street's
left), in 3D, whole: all four walls, the hipped roof of kawara, the shop and its sweets, the room behind the bay window.

    blender -b --factory-startup -P tools/world/dagashiya.py -- [--render DIR] [--preview DIR] [--no-orbit]
        builds it with the painting's camera and the evening, exports assets/world_parts/dagashiya.glb; --preview DIR:
        quick looks (the painting's camera, four views round it, a close-up); --render DIR: front.png (the painting's
        camera, 1456 x 816), compare.png (beside the painting, x2), close.png, back.png, orbit.mp4 (10 s, 300 degrees)

Where (the painting's camera, tools/zombie_sol.py; tools/left_eaves.py; tools/kirua_bay_window.py): the shop's front
5.48 m left of the eye's line (its navy post at column 140, its feet (140, 745), (225, 728)), the upper floor's front
5.35 m (its corners at columns 158 and 325.5: 9.42 m and 13.71 m ahead), its eave 4.80 m out, the tiles' tops on the
painter's ray s 1.110 (6.74 m up), the wall's top under the soffit on s 0.983; the bay window's opening between columns
219 and 307, its lintel and sill on the rays 0.888 and 0.634; the big screen between columns 238 and 326 on the rays
0.436 and 0.1965; the drinks canopy's fascia on the rays 0.168 (its tiles) and 0.1175 (its foot) from column 300 to 382.
The house runs 5 m back from the street.

Every colour is the painting's (a median or a quantile of that surface's pixels in assets/poster_settled.webp); the
materials procedural (wood grain, worn paint, plaster, concrete, metal, glazed tiles, glass, fabric) with grime in the
creases. The sides and the back the painting does not show are built as such a house's are (its windows with curtains,
a back door and its step, the outdoor units, meters, the water heater, downpipes to the ground).
"""
import math
import os
import random
import sys

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import left_common as C                                              # noqa: E402

OUT = os.path.join(C.ROOT, 'assets', 'world_parts', 'dagashiya.glb')

XS, XU, XB = -5.48, -5.35, -10.35                # the shop's front, the upper floor's front, the back wall
DN, DF = C.D_at(158.0, XU), C.D_at(325.5, XU)    # the house's near and far end walls (9.42, 13.71 m)
Z1 = 2.80                                        # the ground floor's top (the upper floor's overhang over the shop)
Z_ROOM = 3.95                                    # the upper room's floor (its window's sill 0.85 m over it)
Z_WALL = C.ray_Y(0.983, XU)                      # the wall's top under the soffit (6.67 m)
EAVE_X, EAVE_Z = -4.80, C.ray_Y(1.110, 4.80)     # the eave's front, its tiles' tops (6.74 m)
D_SHOP1 = C.D_at(228.0, XS)                      # the shop's last post (11.14 m): the drinks corner after it
Z_HEAD = C.Y_at(537.0, C.D_at(150.0, XS))        # the shop door's head
Z_FASCIA = C.ray_Y(0.2435, XS)                   # the fascia's top round the sign (its ray s 0.2435)
WIN = (C.D_at(219.0, XU), C.D_at(307.0, XU), C.ray_Y(0.634, XU), C.ray_Y(0.888, XU))   # the bay's opening (d0, d1, z0, z1)
SCREEN_X = XU + 0.13
SCREEN = (C.D_at(238.0, SCREEN_X), C.D_at(326.0, SCREEN_X), C.ray_Y(0.1965, SCREEN_X), C.ray_Y(0.436, SCREEN_X))
CANOPY_X = -4.50                                 # the drinks canopy's fascia


def materials():
    S, L = C.sample, C.lift
    P = C.pbr
    M = {}
    M['clap'] = P('k_clap', 'paint', L(S((165, 150, 210, 230), q=0.6), 1.05), under=L(S((165, 150, 210, 230), q=0.2), 1.0))
    M['clap_side'] = P('k_clap_side', 'paint', L(S((165, 150, 210, 230), q=0.5), 0.95))
    M['trim'] = P('k_trim', 'paint', L(S((213, 185, 217, 300)), 1.1))
    M['trim_dark'] = P('k_trim_dark', 'paint', L(S((300, 270, 307, 370), q=0.5), 1.1))
    M['sheet'] = P('k_sheet', 'plaster', L(S((140, 100, 158, 140), q=0.3), 1.0))
    M['base'] = P('k_base', 'concrete', L(S((10, 748, 90, 760), q=0.5), 1.3))
    M['tile'] = P('k_tile', 'tile', L(S((240, 150, 330, 230), q=0.25), 2.2, 1.1))
    M['kawara'] = P('k_kawara', 'kawara', L(S((240, 150, 330, 230), q=0.25), 2.0, 1.1))
    M['ridge'] = P('k_ridge', 'tile', L(S((240, 150, 330, 230), q=0.15), 2.0, 1.1))
    M['soffit'] = P('k_soffit', 'wood', L(S((230, 170, 300, 215), q=0.3), 2.0))
    M['gutter'] = P('k_gutter', 'metal', L(S((326, 280, 331, 400), q=0.6), 1.3), rough=0.35)
    M['navy'] = P('k_navy', 'paint', L(S((141, 600, 145, 700)), 1.3, 1.1), under=(0.25, 0.22, 0.2))
    M['panel'] = P('k_panel', 'paint', L(S((150, 705, 175, 740)), 1.3, 1.1))
    M['sign'] = P('k_sign', 'paint', L(S((150, 490, 226, 533), q=0.6), 0.9, 1.35), emit=0.22,
                  emit_color=L(S((150, 490, 226, 533), q=0.6), 1.0, 1.4), grime=0.2)
    M['ink'] = P('k_ink', 'plastic', L(S((150, 490, 226, 533), q=0.04), 1.6, 1.2))
    M['glass'] = P('k_glass', 'glass', (0.92, 0.94, 0.96))
    M['glass_frost'] = P('k_glass_frost', 'glass', (0.9, 0.9, 0.88), rough=0.35)
    M['alu'] = P('k_alu', 'metal', (0.6, 0.6, 0.62), rough=0.3)
    M['steel'] = P('k_steel', 'paint', (0.32, 0.33, 0.33), under=(0.35, 0.2, 0.12))
    M['floor'] = P('k_floor', 'wood', L(S((186, 705, 200, 725)), 1.2), scale=2.0)
    M['wood'] = P('k_wood', 'wood', L(S((186, 660, 212, 690)), 1.2), scale=1.5)
    M['shelf'] = P('k_shelf', 'wood', L(S((186, 585, 225, 592), q=0.5), 1.2), scale=2.0)
    M['in_wall'] = P('k_in_wall', 'plaster', L(S((150, 540, 225, 650), q=0.12), 1.6))
    M['ceil'] = P('k_ceil', 'wood', L(S((150, 537, 225, 545), q=0.3), 1.4))
    M['paper'] = P('k_paper', 'paper', L(S((147, 650, 157, 690), q=0.85), 1.1))
    M['mask'] = P('k_mask', 'plastic', L(S((205, 537, 225, 560), q=0.9), 1.0))
    M['bulb'] = P('k_bulb', 'emit', (1.0, 0.8, 0.5), emit=25.0, emit_color=(1.0, 0.72, 0.4))
    M['shade'] = P('k_shade', 'metal', L(S((183, 548, 192, 552), q=0.3), 1.5), metal=0.6)
    M['goods'] = [P('k_goods_%d' % i, 'plastic', L(c, 1.8, 1.6), grime=0.2, emit=0.15, emit_color=L(c, 1.8, 1.6))
                  for i, c in enumerate(C.palette((150, 590, 225, 650), k=10))]
    M['lid'] = P('k_lid', 'metal', L(S((150, 590, 225, 650), q=0.6), 1.2), metal=0.5)
    M['jar'] = P('k_jar', 'glass', (0.93, 0.95, 0.95), rough=0.05)
    M['room_wall'] = P('k_room_wall', 'plaster', L(S((228, 230, 300, 262), q=0.5), 0.9))
    M['room_floor'] = P('k_room_floor', 'wood', L(S((270, 345, 300, 360), q=0.5), 1.2))
    M['curtain'] = P('k_curtain', 'fabric', L(S((219, 200, 226, 330), q=0.7), 1.0))
    M['poster'] = P('k_poster', 'paper', L(S((245, 272, 285, 297)), 1.2), emit=0.3)
    M['monitor'] = P('k_monitor', 'emit', S((232, 322, 265, 342), q=0.7), emit=4.0)
    M['dark'] = P('k_dark', 'plastic', (0.03, 0.03, 0.035))
    M['plant'] = P('k_plant', 'fabric', (0.07, 0.16, 0.05))
    M['pot'] = P('k_pot', 'concrete', (0.35, 0.18, 0.1))
    M['screen'] = screen_material()
    M['screen_frame'] = P('k_screen_frame', 'metal', C.lift(C.sample((235, 415, 242, 525), q=0.3), 1.5), metal=0.4)
    M['unit'] = P('k_unit', 'paint', (0.72, 0.72, 0.68), under=(0.45, 0.4, 0.33))
    M['grille'] = P('k_grille', 'metal', (0.15, 0.15, 0.15), rough=0.5)
    M['meter'] = P('k_meter', 'plastic', (0.75, 0.75, 0.72))
    M['cable'] = P('k_cable', 'plastic', (0.02, 0.02, 0.02))
    M['warm'] = P('k_warm', 'emit', (1.0, 0.75, 0.45), emit=3.0)
    return M


def screen_material():
    """the big screen lit: a soft image of its own (the painted screen's sky at its top, its grass below, its sea's
    band between: their colours sampled), scan lines across; not the painting's picture"""
    m = bpy.data.materials.new('k_screen')
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes['Principled BSDF']
    tc = nt.nodes.new('ShaderNodeTexCoord')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(tc.outputs['Generated'], sep.inputs[0])
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    nt.links.new(sep.outputs['Z'], ramp.inputs['Fac'])
    cr = ramp.color_ramp
    cr.elements[0].position, cr.elements[0].color = 0.0, C.sample((250, 505, 320, 530)) + (1,)
    cr.elements[1].position, cr.elements[1].color = 0.42, C.sample((250, 490, 320, 500)) + (1,)
    e = cr.elements.new(0.5)
    e.color = C.sample((250, 470, 320, 482)) + (1,)
    e = cr.elements.new(0.75)
    e.color = C.sample((250, 430, 320, 450)) + (1,)
    wv = nt.nodes.new('ShaderNodeTexWave')
    wv.bands_direction = 'Z'
    wv.inputs['Scale'].default_value = 60.0
    nt.links.new(tc.outputs['Generated'], wv.inputs['Vector'])
    scan = C._mix(nt, C._math(nt, 'MULTIPLY', wv.outputs['Fac'], 0.25), ramp.outputs['Color'], (0.0, 0.0, 0.0))
    nt.links.new(scan, b.inputs['Emission Color'])
    b.inputs['Emission Strength'].default_value = 1.6
    b.inputs['Base Color'].default_value = (0.02, 0.02, 0.02, 1)
    b.inputs['Roughness'].default_value = 0.15
    return m


def sheet(name, wall, u0, u1, z0, z1, holes, t, mat, coll):
    """a wall's core: a slab `t` thick behind its face, open where the holes are (cut into rectangles)"""
    us = sorted({u0, u1} | {h[0] for h in holes} | {h[1] for h in holes})
    zs = sorted({z0, z1} | {h[2] for h in holes} | {h[3] for h in holes})
    us = [u for u in us if u0 <= u <= u1]
    zs = [z for z in zs if z0 <= z <= z1]
    k = 0
    for a, b in zip(us, us[1:]):
        for c, d in zip(zs, zs[1:]):
            mu, mz = (a + b) / 2, (c + d) / 2
            if any(h[0] < mu < h[1] and h[2] < mz < h[3] for h in holes):
                continue
            wall.box('%s_%d' % (name, k), a, b, c, d, -t, 0.0, mat, coll, bev=0.0)
            k += 1


def build(coll):
    M = materials()
    rnd = random.Random(11)
    B = lambda n, *a, **k: C.box('dagashiya_' + n, *a, coll=coll, **k)
    front_g, front_u = C.Wall('front', XS), C.Wall('front', XU)
    near, far, back = C.Wall('near', DN), C.Wall('far', DF), C.Wall('back', XB)
    D0 = C.D_at(140.0, XS)                                                  # the shop's near post
    D_DOOR0, D_MID, D_POST1 = C.D_at(146.0, XS), C.D_at(181.0, XS), C.D_at(225.0, XS)

    # ================================================================ the house: walls, floors, roof
    B('base_near', XB, XS, DN - 0.03, DN + 0.12, C.TR, 0.38, M['base'])
    B('base_far', XB, XS, DF - 0.12, DF + 0.03, C.TR, 0.38, M['base'])
    B('base_back', XB - 0.03, XB + 0.12, DN, DF, C.TR, 0.38, M['base'])
    B('base_front', XS + 0.03, XS - 0.12, D_SHOP1, DF, C.TR, 0.38, M['base'])
    B('slab_upper', XB + 0.1, XU - 0.1, DN + 0.1, DF - 0.1, Z1 - 0.1, Z1 + 0.05, M['ceil'], bev=0.0)
    B('slab_room', XB + 0.1, XU - 0.1, DN + 0.1, DF - 0.1, Z_ROOM - 0.08, Z_ROOM, M['room_floor'], bev=0.0)
    B('ceiling_top', XB + 0.1, XU - 0.1, DN + 0.1, DF - 0.1, Z_WALL - 0.05, Z_WALL, M['ceil'], bev=0.0)

    # -- the street's front: the shop's (ground) and the upper floor's, its overhang and belt
    holes_g = [(D0, D_SHOP1, C.TR, Z_FASCIA + 0.02), (12.35, 13.15, C.TR + 0.23, 2.25)]
    sheet('dagashiya_core_front_g', front_g, DN, DF, C.TR, Z1, holes_g, 0.12, M['sheet'], coll)
    C.clad('dagashiya_clap_front_g', front_g, D_SHOP1, DF, 0.38, Z1, M['clap'], coll, holes=holes_g[1:])
    holes_u = [(WIN[0] - 0.08, WIN[1] + 0.08, WIN[2] - 0.05, WIN[3] + 0.08)]
    sheet('dagashiya_core_front_u', front_u, DN, DF, Z1, Z_WALL, holes_u, 0.12, M['sheet'], coll)
    C.clad('dagashiya_clap_front_u', front_u, DN, DF, Z1 + 0.1, Z_WALL, M['clap'], coll, holes=holes_u)
    B('belt', XU + 0.04, XS - 0.05, DN - 0.04, DF + 0.04, Z1 - 0.02, Z1 + 0.1, M['trim'])
    B('overhang_soffit', XU, XS, DN, DF, Z1 - 0.06, Z1 - 0.02, M['soffit'], bev=0.0)
    for n, (x0, x1, d0, d1) in {'nf': (XU + 0.03, XU - 0.1, DN - 0.03, DN + 0.1), 'ff': (XU + 0.03, XU - 0.1, DF - 0.1, DF + 0.03),
                                'nb': (XB - 0.03, XB + 0.1, DN - 0.03, DN + 0.1), 'fb': (XB - 0.03, XB + 0.1, DF - 0.1, DF + 0.03)}.items():
        B('corner_' + n, x0, x1, d0, d1, Z1 if n[1] == 'f' else 0.38, Z_WALL, M['trim'])
    C.door('dagashiya_store_door', front_g, 12.35, 13.15, C.TR + 0.23, 2.25, coll, M['steel'], M['trim'], M['alu'],
           panels=2)

    # -- the near end wall (face on to the eye: seen in the gap by the dojo and over its roof)
    win_n, win_n2 = (6.4, 7.2, 4.85, 5.75), (8.6, 9.6, 4.85, 5.75)
    sheet('dagashiya_core_near', near, -XS, -XB, C.TR, Z_WALL, [win_n, win_n2], 0.12, M['sheet'], coll)
    C.clad('dagashiya_clap_near', near, -XU, -XB, 0.38, Z_WALL, M['clap_side'], coll, holes=[win_n, win_n2])
    C.window('dagashiya_win_near2', near, *win_n2, coll, M['trim'], M['glass'], mullions=(0.5,), curtain=M['curtain'],
             room_color=M['room_wall'])
    C.window('dagashiya_win_near', near, *win_n, coll, M['trim'], M['glass'], curtain=M['curtain'],
             room_color=M['room_wall'], light=(25.0, (1.0, 0.7, 0.45)))

    # -- the far end wall: a frosted window downstairs, a window upstairs, the meters, the outdoor unit
    win_f1, win_f2, win_f3 = (6.3, 7.3, 1.0, 1.85), (7.6, 8.8, 4.8, 5.9), (5.9, 6.8, 4.8, 5.9)
    sheet('dagashiya_core_far', far, -XS, -XB, C.TR, Z_WALL, [win_f1, win_f2, win_f3], 0.12, M['sheet'], coll)
    C.clad('dagashiya_clap_far', far, -XU, -XB, 0.38, Z_WALL, M['clap_side'], coll, holes=[win_f1, win_f2, win_f3])
    C.window('dagashiya_win_far3', far, *win_f3, coll, M['trim'], M['glass'], curtain=M['curtain'],
             room_color=M['room_wall'], light=(18.0, (1.0, 0.72, 0.45)))
    C.window('dagashiya_win_far1', far, *win_f1, coll, M['trim'], M['glass_frost'], mullions=(0.5,),
             room_color=M['in_wall'], light=(15.0, (1.0, 0.75, 0.5)))
    C.window('dagashiya_win_far2', far, *win_f2, coll, M['trim'], M['glass'], mullions=(0.5,), curtain=M['curtain'],
             room_color=M['room_wall'])
    far.box('dagashiya_meter_box', 8.2, 8.55, 1.25, 1.75, 0.0, 0.16, M['meter'], coll)
    far.box('dagashiya_meter_glass', 8.25, 8.5, 1.45, 1.68, 0.16, 0.17, M['glass'], coll, bev=0.0)
    far.box('dagashiya_gas_meter', 9.2, 9.5, 0.55, 0.9, 0.0, 0.18, M['unit'], coll)
    C.tube('dagashiya_gas_pipe', [far.P(9.35, 0.55, 0.09), far.P(9.35, 0.4, 0.09), far.P(9.35, 0.4, 0.3), far.P(9.35, C.TR, 0.3)],
           0.015, M['alu'], coll)
    far.box('dagashiya_ac_stand', 7.25, 8.05, C.TR, 0.32, 0.05, 0.4, M['steel'], coll)
    far.box('dagashiya_ac', 7.2, 8.1, 0.32, 0.92, 0.05, 0.36, M['unit'], coll)
    for i in range(7):
        far.box('dagashiya_ac_bar%d' % i, 7.33, 7.83, 0.4 + i * 0.07, 0.42 + i * 0.07, 0.36, 0.38, M['grille'], coll, bev=0.004)
    C.tube('dagashiya_ac_pipe', [far.P(8.0, 0.75, 0.2), far.P(8.3, 0.75, 0.12), far.P(8.3, 2.3, 0.06), far.P(8.3, 2.3, -0.05)],
           0.022, M['unit'], coll)

    # -- the back: the back door and its step and hood, a window downstairs, two upstairs, the water heater, a unit
    bdoor, bw1, bw2, bw3 = (12.4, 13.2, 0.38, 2.4), (10.2, 11.2, 1.1, 1.9), (10.0, 11.4, 4.8, 5.95), (11.9, 13.3, 4.8, 5.95)
    sheet('dagashiya_core_back', back, DN, DF, C.TR, Z_WALL, [bdoor, bw1, bw2, bw3], 0.12, M['sheet'], coll)
    C.clad('dagashiya_clap_back', back, DN, DF, 0.38, Z_WALL, M['clap_side'], coll, holes=[bdoor, bw1, bw2, bw3])
    C.door('dagashiya_back_door', back, *bdoor, coll, M['steel'], M['trim'], M['alu'], glass=M['glass_frost'])
    back.box('dagashiya_back_step', bdoor[0] - 0.15, bdoor[1] + 0.15, C.TR, 0.38, 0.0, 0.45, M['base'], coll)
    back.box('dagashiya_back_hood', bdoor[0] - 0.2, bdoor[1] + 0.2, 2.55, 2.6, 0.0, 0.6, M['alu'], coll)
    for i, u in enumerate((bdoor[0] - 0.15, bdoor[1] + 0.15)):
        C.tube('dagashiya_hood_stay%d' % i, [back.P(u, 2.57, 0.58), back.P(u, 2.95, 0.02)], 0.01, M['alu'], coll, n=6)
    back.box('dagashiya_back_lamp', 13.35, 13.45, 2.2, 2.35, 0.0, 0.1, M['warm'], coll)
    C.window('dagashiya_win_back1', back, *bw1, coll, M['trim'], M['glass_frost'], mullions=(0.5,),
             room_color=M['in_wall'])
    C.window('dagashiya_win_back2', back, *bw2, coll, M['trim'], M['glass'], mullions=(0.5,), curtain=M['curtain'],
             room_color=M['room_wall'], light=(30.0, (1.0, 0.72, 0.45)))
    C.window('dagashiya_win_back3', back, *bw3, coll, M['trim'], M['glass'], mullions=(0.5,), curtain=M['curtain'],
             room_color=M['room_wall'])
    for k, (a, b) in enumerate((bw2[:2], bw3[:2])):
        back.box('dagashiya_rail%d_top' % k, a - 0.05, b + 0.05, bw2[2] + 0.62, bw2[2] + 0.65, 0.12, 0.16, M['alu'], coll)
        nb = int((b - a) / 0.11)
        for i in range(nb + 1):
            u = a + i * (b - a) / nb
            back.box('dagashiya_rail%d_bar%d' % (k, i), u - 0.008, u + 0.008, bw2[2] - 0.05, bw2[2] + 0.62, 0.13, 0.15,
                     M['alu'], coll, bev=0.003)
    back.box('dagashiya_heater', 10.4, 10.9, 0.55, 1.4, 0.0, 0.25, M['unit'], coll)
    C.tube('dagashiya_heater_flue', [back.P(10.65, 1.4, 0.12), back.P(10.65, 1.62, 0.12), back.P(10.65, 1.62, 0.3)],
           0.04, M['alu'], coll)
    back.box('dagashiya_ac_back', 11.5, 12.3, 0.4, 0.98, 0.05, 0.36, M['unit'], coll)
    for i in range(7):
        back.box('dagashiya_acb_bar%d' % i, 11.62, 12.1, 0.47 + i * 0.065, 0.485 + i * 0.065, 0.36, 0.38, M['grille'],
                 coll, bev=0.004)
    C.tube('dagashiya_cable_in', [back.P(13.6, 6.3, 0.05), back.P(13.55, 5.0, 0.03), back.P(13.55, 3.3, 0.03),
                                  back.P(13.45, 3.25, -0.05)], 0.01, M['cable'], coll, n=6)

    # -- the eaves: the soffit all round, the fascia; the hipped roof of kawara, its gutters and downpipes
    ex0, ex1, ed0, ed1 = EAVE_X, XB - 0.55, DN - 0.21, DF + 0.35
    zs = Z_WALL
    for n, (a, b, c, d) in {'s': (ex0, XU, ed0, ed1), 'b': (XB, ex1, ed0, ed1), 'n': (ex0, ex1, ed0, DN), 'f': (ex0, ex1, DF, ed1)}.items():
        B('soffit_' + n, a, b, c, d, zs - 0.04, zs, M['soffit'], bev=0.0)
    for n, (a, b, c, d) in {'s': (ex0 + 0.03, ex0, ed0, ed1), 'b': (ex1, ex1 - 0.03, ed0, ed1), 'n': (ex0, ex1, ed0, ed0 - 0.03),
                            'f': (ex0, ex1, ed1, ed1 + 0.03)}.items():
        B('fascia_' + n, a, b, c, d, zs - 0.06, EAVE_Z - 0.06, M['soffit'])
    for i in range(int((ed1 - ed0) / 0.45)):
        d = ed0 + 0.2 + i * 0.45
        B('rafter%d' % i, ex0 + 0.03, XU, d, d + 0.06, zs - 0.11, zs - 0.04, M['soffit'])
    C.hip_roof('dagashiya_roof', ex0, ex1, ed0, ed1, EAVE_Z - 0.06, coll, M['tile'], M['ridge'], gutter=M['gutter'],
               deck=M['kawara'])
    px, pd = -5.20, C.D_at(328.5, -5.20)
    C.downpipe('dagashiya_downpipe_front', [(ex0 + 0.07, ed1 - 0.1, EAVE_Z - 0.16), (ex0 + 0.07, ed1 - 0.1, 6.35),
                                            (px, pd, 6.2), (px, pd, 2.5), (px + 0.12, pd, 2.38)], coll, M['gutter'])
    C.downpipe('dagashiya_downpipe_back', [(ex1 - 0.07, ed1 - 0.1, EAVE_Z - 0.16), (ex1 - 0.07, ed1 - 0.1, 6.35),
                                           (XB - 0.05, DF - 0.15, 6.2), (XB - 0.05, DF - 0.15, 0.25),
                                           (XB - 0.2, DF - 0.15, 0.17)], coll, M['gutter'])
    C.downpipe('dagashiya_downpipe_back2', [(ex1 - 0.07, ed0 + 0.1, EAVE_Z - 0.16), (ex1 - 0.07, ed0 + 0.1, 6.35),
                                            (XB - 0.05, DN + 0.15, 6.2), (XB - 0.05, DN + 0.15, 0.25),
                                            (XB - 0.2, DN + 0.15, 0.17)], coll, M['gutter'])

    # -- belts between the floors on the sides and the back, vents, the service cable's entry at the front corner
    for n, w_, u0, u1 in (('near', near, -XU, -XB), ('far', far, -XU, -XB), ('back', back, DN, DF)):
        for k, z in enumerate((Z1, Z_ROOM - 0.1)):
            w_.box('dagashiya_belt_%s%d' % (n, k), u0, u1, z - 0.03, z + 0.06, 0.0, 0.05, M['trim'], coll)
    for n, w_, u, z in (('far1', far, 9.6, 3.3), ('back1', back, 11.6, 3.3), ('near1', near, 9.4, 3.3)):
        C.cylinder('dagashiya_vent_' + n, 0, 0, 0, 0.1, 0.08, M['alu'], coll, n=16)
        ob = bpy.data.objects['dagashiya_vent_' + n]
        p0 = w_.P(u, z, 0.0)
        ob.location = p0
        ob.rotation_euler = {'far': (math.radians(-90), 0, 0), 'near': (math.radians(90), 0, 0),
                             'back': (0, math.radians(-90), 0)}[w_.side]
        w_.box('dagashiya_vent_hood_' + n, u - 0.11, u + 0.11, z + 0.02, z + 0.13, 0.0, 0.14, M['alu'], coll, bev=0.006)
    for k, z in enumerate((6.05, 6.2)):
        C.cylinder('dagashiya_insulator%d' % k, -5.30, DF - 0.25, z, z + 0.05, 0.02, M['meter'], coll, n=10)
    C.tube('dagashiya_service_run', [(-5.28, DF - 0.25, 6.05), (-5.30, DF - 0.25, 5.2), (-5.40, DF - 0.25, 5.15)],
           0.01, M['cable'], coll, n=6)

    # ================================================================ the big screen on the front
    sd0, sd1, sz0, sz1 = SCREEN
    B('screen_back', XU - 0.01, SCREEN_X - 0.06, sd0 + 0.08, sd1 - 0.08, sz0 + 0.08, sz1 - 0.08, M['screen_frame'])
    B('screen_frame', SCREEN_X - 0.06, SCREEN_X, sd0, sd1, sz0, sz1, M['screen_frame'], bev=0.015)
    B('screen_panel', SCREEN_X, SCREEN_X + 0.005, sd0 + 0.05, sd1 - 0.05, sz0 + 0.05, sz1 - 0.05, M['screen'], bev=0.0)
    for i, d in enumerate((sd0 + 0.4, sd1 - 0.4)):
        for j, z in enumerate((sz0 + 0.25, sz1 - 0.25)):
            B('screen_bracket%d%d' % (i, j), XU, SCREEN_X - 0.06, d - 0.03, d + 0.03, z - 0.06, z + 0.06, M['steel'])

    # ================================================================ the bay window and the room behind it
    d0w, d1w, z0w, z1w = WIN
    C.window('dagashiya_bay', front_u, d0w, d1w, z0w, z1w, coll, M['trim'], M['glass'], sill=M['trim'], depth=0.14,
             mullions=(0.93,), trim=0.1)
    xr = -8.2
    rd0, rd1 = 10.25, d1w + 0.25
    B('room_far', XU - 0.14, xr, rd1, rd1 + 0.08, Z_ROOM, Z_WALL - 0.1, M['room_wall'], bev=0.0)
    B('room_back', xr, xr - 0.08, rd0, rd1, Z_ROOM, Z_WALL - 0.1, M['room_wall'], bev=0.0)
    B('room_near', XU - 0.14, xr, rd0 - 0.08, rd0, Z_ROOM, Z_WALL - 0.1, M['room_wall'], bev=0.0)
    B('room_ceiling', XU - 0.14, xr, rd0, rd1, 6.3, 6.34, M['room_wall'], bev=0.0)
    pz0, pz1 = C.Y_at(300.0, rd1), C.Y_at(268.0, rd1)
    px0, px1 = C.X_at(240.0, rd1), C.X_at(290.0, rd1)
    B('poster_frame', px0, px1, rd1 - 0.03, rd1, pz0, pz1, M['dark'])
    B('poster', px0 + 0.04, px1 - 0.04, rd1 - 0.035, rd1 - 0.03, pz0 + 0.04, pz1 - 0.04, M['poster'], bev=0.0)
    C.prism('dagashiya_poster_fuji', [(px0 + 0.1, pz0 + 0.06), (px1 - 0.1, pz0 + 0.06), ((px0 + px1) / 2, pz1 - 0.1)],
            'y', rd1 - 0.04, rd1 - 0.036, M['mask'], coll, bev=0.0)
    dz = Z_ROOM + 0.74
    B('desk_top', -5.6, -7.2, rd1 - 0.62, rd1 - 0.02, dz - 0.04, dz, M['wood'])
    B('desk_drawers', -6.6, -7.15, rd1 - 0.58, rd1 - 0.05, Z_ROOM, dz - 0.04, M['wood'])
    for i in range(3):
        B('drawer_knob%d' % i, -6.86, -6.9, rd1 - 0.6, rd1 - 0.58, Z_ROOM + 0.15 + i * 0.22, Z_ROOM + 0.18 + i * 0.22,
          M['alu'], bev=0.003)
    B('desk_leg', -5.62, -5.67, rd1 - 0.58, rd1 - 0.06, Z_ROOM, dz - 0.04, M['wood'])
    mx0, mx1 = C.X_at(232.0, rd1 - 0.3), C.X_at(266.0, rd1 - 0.3)
    B('monitor', mx0, mx1, rd1 - 0.3, rd1 - 0.27, dz + 0.12, dz + 0.5, M['dark'], bev=0.006)
    B('monitor_face', mx0 + 0.02, mx1 - 0.02, rd1 - 0.305, rd1 - 0.3, dz + 0.14, dz + 0.48, M['monitor'], bev=0.0)
    B('monitor_stand', (mx0 + mx1) / 2 - 0.03, (mx0 + mx1) / 2 + 0.03, rd1 - 0.27, rd1 - 0.22, dz, dz + 0.13, M['dark'])
    B('keyboard', mx0 + 0.05, mx1 - 0.05, rd1 - 0.5, rd1 - 0.38, dz, dz + 0.02, M['dark'], bev=0.005)
    C.cylinder('dagashiya_chair_seat', -6.2, rd1 - 0.95, Z_ROOM + 0.42, Z_ROOM + 0.48, 0.22, M['dark'], coll, n=16)
    B('chair_back', -6.35, -6.05, rd1 - 1.18, rd1 - 1.12, Z_ROOM + 0.5, Z_ROOM + 1.05, M['dark'], bev=0.02)
    C.cylinder('dagashiya_chair_post', -6.2, rd1 - 0.95, Z_ROOM + 0.05, Z_ROOM + 0.42, 0.025, M['alu'], coll, n=8)
    B('bookshelf', -7.7, -8.15, rd0 + 0.3, rd1 - 0.2, Z_ROOM, Z_ROOM + 1.9, M['wood'])
    for j in range(5):
        z = Z_ROOM + 0.1 + j * 0.37
        B('bshelf%d' % j, -7.72, -8.1, rd0 + 0.32, rd1 - 0.22, z, z + 0.025, M['shelf'])
        d = rd0 + 0.35
        while d < rd1 - 0.3:
            w = rnd.uniform(0.03, 0.06)
            B('book%d_%d' % (j, int(d * 100)), -7.75, -8.05, d, d + w, z + 0.025, z + rnd.uniform(0.2, 0.3),
              rnd.choice(M['goods']), bev=0.003)
            d += w + 0.004
    C.cylinder('dagashiya_pot', -7.6, rd0 + 0.4, Z_ROOM, Z_ROOM + 0.3, 0.14, M['pot'], coll, n=16, r1=0.11)
    for i in range(6):
        C.sphere('dagashiya_leaf%d' % i, (-7.6 + rnd.uniform(-0.15, 0.15), rd0 + 0.4 + rnd.uniform(-0.15, 0.15),
                                          Z_ROOM + 0.45 + rnd.uniform(0, 0.35)), 0.13, M['plant'], coll, seg=10, rings=6)
    C.cylinder('dagashiya_lamp_post', -5.75, rd1 - 0.15, dz, dz + 0.4, 0.012, M['alu'], coll, n=8)
    C.cylinder('dagashiya_lamp_hat', -5.75, rd1 - 0.15, dz + 0.36, dz + 0.48, 0.12, M['curtain'], coll, n=16, r1=0.07)
    C.point_light('dagashiya_desk_light', (-5.75, rd1 - 0.15, dz + 0.33), 25.0, (1.0, 0.7, 0.4), coll, radius=0.05)
    for i, d in enumerate((11.4, 12.4)):
        C.cylinder('dagashiya_spot%d' % i, -6.4, d, 6.22, 6.3, 0.05, M['bulb'], coll, n=12)
        C.spot_light('dagashiya_spotl%d' % i, (-6.4, d, 6.2), 400.0, (1.0, 0.75, 0.48), coll, rot=(0, 0, 0), angle=1.4)
    n, verts = 20, []
    for iz, z in enumerate((z0w + 0.05, 6.28)):
        for i in range(n + 1):
            d = d0w + 0.02 + 0.55 * i / n
            verts.append((XU - 0.3 - 0.04 * math.sin(i * math.pi / 2.5), d, z))
    ob = C.mesh_object('dagashiya_room_curtain', verts, [(i, i + 1, n + 2 + i, n + 1 + i) for i in range(n)], M['curtain'],
                       coll, smooth=True)
    ob.modifiers.new('solid', 'SOLIDIFY').thickness = 0.004
    C.area_light('dagashiya_room_fill', (-6.8, 11.8, 6.2), 1.5, 650.0, (1.0, 0.72, 0.45), coll)

    # ================================================================ the shop
    XF = XS
    Zs = (2.21, 2.68)
    B('post_near', XF + 0.02, XF - 0.12, D0, D_DOOR0, C.TR, Z_HEAD, M['navy'])
    B('post_far', XF + 0.02, XF - 0.12, D_POST1, D_SHOP1, C.TR, Z_HEAD, M['navy'])
    B('head', XF + 0.02, XF - 0.16, D0, D_SHOP1, Z_HEAD, Z_HEAD + 0.06, M['navy'])
    B('fascia', XF + 0.02, XF - 0.10, D0, D_SHOP1, Z_HEAD + 0.06, Z_FASCIA, M['navy'])
    B('fascia_cap', XF + 0.05, XF - 0.1, D0 - 0.02, D_SHOP1 + 0.02, Z_FASCIA, Z_FASCIA + 0.04, M['navy'])
    B('sill', XF, XF - 0.14, D_DOOR0, D_POST1, C.TR, C.TR + 0.035, M['alu'])
    for i, dx in enumerate((-0.05, -0.10)):
        B('rail%d' % i, XF + dx + 0.006, XF + dx - 0.006, D_DOOR0, D_POST1, C.TR + 0.035, C.TR + 0.05, M['alu'], bev=0.002)
    xs = XF + 0.09
    B('sign_box', xs, xs - 0.08, D0 + 0.14, D_SHOP1 - 0.05, Zs[0], Zs[1], M['navy'])
    B('sign_face', xs + 0.004, xs - 0.01, D0 + 0.17, D_SHOP1 - 0.08, Zs[0] + 0.03, Zs[1] - 0.03, M['sign'], bev=0.004)
    C.text('dagashiya_sign_text', 'だがし', 0.30, (xs + 0.006, (D0 + D_SHOP1) / 2 + 0.03, sum(Zs) / 2 + 0.01), '+x',
           M['ink'], coll, extrude=0.006, bev=0.001)
    for i, d in enumerate((D0 + 0.3, D_SHOP1 - 0.25)):
        B('sign_bracket%d' % i, xs - 0.08, XF, d - 0.02, d + 0.02, Zs[1] - 0.06, Zs[1] - 0.02, M['steel'], bev=0.004)
    C.point_light('dagashiya_sign_glow', (xs + 0.25, (D0 + D_SHOP1) / 2, sum(Zs) / 2), 8.0, (1.0, 0.7, 0.5), coll, 0.3)

    def sdoor(n, x, d0, d1):
        t, w = 0.035, 0.045
        B(n + '_stile0', x, x - t, d0, d0 + w, C.TR + 0.04, Z_HEAD, M['navy'])
        B(n + '_stile1', x, x - t, d1 - w, d1, C.TR + 0.04, Z_HEAD, M['navy'])
        B(n + '_top', x, x - t, d0, d1, Z_HEAD - 0.06, Z_HEAD, M['navy'])
        B(n + '_mid', x, x - t, d0, d1, 0.80, 0.86, M['navy'])
        B(n + '_panel', x - 0.008, x - t + 0.008, d0 + w, d1 - w, C.TR + 0.04, 0.80, M['panel'])
        for k, (a, b) in enumerate(((0.12, 0.27), (0.36, 0.51))):
            dd = d0 + w + 0.06 + k * 0.30
            B(n + '_sq%d' % k, x + 0.004, x - 0.008, dd, dd + 0.2, C.TR + a, C.TR + b + 0.08, M['navy'], bev=0.006)
        B(n + '_glass', x - 0.015, x - 0.021, d0 + w, d1 - w, 0.86, Z_HEAD - 0.06, M['glass'], bev=0.0)
        B(n + '_pull', x + 0.004, x - 0.004, d1 - 0.1, d1 - 0.07, 0.95, 1.15, M['alu'], bev=0.003)
    sdoor('door', XF - 0.04, D_DOOR0, D_MID + 0.02)
    sdoor('door_open', XF - 0.085, D_DOOR0 + 0.03, D_MID + 0.05)
    B('notice', XF - 0.035, XF - 0.038, D_DOOR0 + 0.05, D_DOOR0 + 0.16, 0.95, 1.36, M['paper'], bev=0.0)

    d_far, x_in = D_SHOP1 - 0.04, -9.0
    d_in = max(D0, DN) + 0.13                                                # (inside the house's end wall)
    B('shop_floor', XF - 0.02, x_in, D0 + 0.05, d_far, C.TR - 0.02, C.TR + 0.02, M['floor'], bev=0.0)
    for i in range(int((d_far - D0) / 0.15)):
        d = D0 + 0.1 + i * 0.15
        B('floor_seam%d' % i, XF - 0.03, x_in, d, d + 0.006, C.TR + 0.02, C.TR + 0.021, M['wood'], bev=0.0)
    B('shop_wall_far', XF - 0.05, x_in, d_far, d_far + 0.06, C.TR, Z1 - 0.1, M['in_wall'], bev=0.0)
    B('shop_wall_near', XF - 0.12, x_in, d_in, d_in + 0.06, C.TR, Z1 - 0.1, M['in_wall'], bev=0.0)
    B('shop_wall_back', x_in, x_in - 0.06, d_in, d_far, C.TR, Z1 - 0.1, M['in_wall'], bev=0.0)
    B('shop_ceiling', XF - 0.05, x_in, d_in, d_far, Z1 - 0.12, Z1 - 0.1, M['ceil'], bev=0.0)
    for i in range(7):
        x = XF - 0.3 - i * 0.45
        B('ceil_joist%d' % i, x, x - 0.06, d_in, d_far, Z1 - 0.2, Z1 - 0.12, M['wood'])
    d_back, d_front = d_far, d_far - 0.26
    shelf_z = (0.85, 1.11, 1.45, 1.73)
    for i, x in enumerate((-5.49, -7.25, -8.25)):                         # (the near end behind the far post)
        B('upright%d' % i, x, x - 0.03, d_front, d_back, C.TR, shelf_z[-1] + 0.04, M['shelf'])
    for j, z in enumerate(shelf_z):
        B('board%d' % j, -5.51, -8.28, d_front, d_back, z - 0.025, z, M['shelf'])
        B('board_edge%d' % j, -5.51, -8.28, d_front - 0.01, d_front, z - 0.04, z, M['shelf'], bev=0.004)
        top = shelf_z[j + 1] - 0.03 if j + 1 < len(shelf_z) else z + 0.24
        x, k = -5.56, 0
        while x > -8.2:
            g = rnd.choice(M['goods'])
            if rnd.random() < 0.55:
                r = rnd.uniform(0.045, 0.06)
                h = min(top - z - 0.04, rnd.uniform(0.15, 0.22))
                C.cylinder('dagashiya_jar%d_%d' % (j, k), x - r, d_front + 0.11, z, z + h, r, M['jar'], coll, n=12)
                C.cylinder('dagashiya_candy%d_%d' % (j, k), x - r, d_front + 0.11, z + 0.01, z + h * 0.8, r * 0.85, g, coll,
                           n=12)
                C.cylinder('dagashiya_lid%d_%d' % (j, k), x - r, d_front + 0.11, z + h, z + h + 0.025, r * 0.9, M['lid'],
                           coll, n=12, bev=0.004)
                x -= 2 * r + 0.006
            else:
                w = rnd.uniform(0.06, 0.12)
                h = min(top - z - 0.02, rnd.uniform(0.08, 0.2))
                B('box%d_%d' % (j, k), x, x - w, d_front + 0.04, d_front + 0.04 + rnd.uniform(0.1, 0.18), z, z + h, g,
                  bev=0.005)
                x -= w + 0.004
            k += 1
    for k in range(18):
        x = -5.54 - k * 0.15 - rnd.uniform(0, 0.03)
        z = rnd.uniform(1.86, 2.4)
        if k % 3 == 0:
            C.sphere('dagashiya_mask%d' % k, (x, d_far - 0.025, z), 0.075, M['mask'], coll, scale=(0.85, 0.3, 1.0))
        else:
            B('card%d' % k, x, x - rnd.uniform(0.1, 0.15), d_far - 0.012, d_far, z - 0.09, z + 0.09, rnd.choice(M['goods']),
              bev=0.002)
    c0, c1 = 10.55, 10.80
    B('counter', -5.62, -7.0, c0 + 0.02, c1, C.TR, 0.92, M['wood'])
    B('counter_top', -5.59, -7.03, c0 - 0.02, c1 + 0.02, 0.92, 0.96, M['shelf'])
    for i in range(19):
        x = -5.64 - i * 0.072
        B('slat%d' % i, x, x - 0.055, c0, c0 + 0.02, C.TR + 0.03, 0.9, M['wood'], bev=0.005)
    for i in range(3):
        x = -5.8 - i * 0.18
        C.cylinder('dagashiya_cjar%d' % i, x, c0 + 0.13, 0.96, 1.12, 0.055, M['jar'], coll, n=12)
        C.cylinder('dagashiya_ccandy%d' % i, x, c0 + 0.13, 0.965, 1.08, 0.047, M['goods'][(i + 2) % 10], coll, n=12)
        C.cylinder('dagashiya_clid%d' % i, x, c0 + 0.13, 1.12, 1.145, 0.05, M['lid'], coll, n=12, bev=0.004)
    B('register', -6.5, -6.8, c0 + 0.05, c0 + 0.25, 0.96, 1.08, M['dark'], bev=0.01)
    B('crate', -5.56, -5.88, 10.18, 10.38, C.TR, 0.58, M['wood'])
    for i, z in enumerate((0.25, 0.37, 0.49)):
        B('crate_slat%d' % i, -5.555, -5.885, 10.175, 10.385, z, z + 0.02, M['shelf'], bev=0.004)
    C.sphere('dagashiya_ball', (-5.66, 10.26, 0.66), 0.075, M['goods'][1], coll)
    C.sphere('dagashiya_doll_head', (-5.78, 10.31, 0.76), 0.05, M['mask'], coll)
    C.cylinder('dagashiya_doll_body', -5.78, 10.31, 0.58, 0.72, 0.05, M['goods'][3], coll, n=12)
    lx, ld = -5.68, 10.15
    C.cylinder('dagashiya_lamp_cord', lx, ld, 2.18, Z1 - 0.12, 0.006, M['dark'], coll, n=6)
    C.cylinder('dagashiya_lamp_shade', lx, ld, 2.10, 2.18, 0.1, M['shade'], coll, n=20, r1=0.03)
    C.sphere('dagashiya_lamp_bulb', (lx, ld, 2.09), 0.035, M['bulb'], coll)
    C.point_light('dagashiya_lamp_light', (lx, ld, 2.04), 35.0, (1.0, 0.72, 0.42), coll, radius=0.04)
    C.area_light('dagashiya_ceiling_light', (-6.6, 10.3, Z1 - 0.22), 1.2, 260.0, (1.0, 0.76, 0.48), coll)
    C.area_light('dagashiya_shelf_light', (-5.7, 10.4, 1.6), 0.6, 90.0, (1.0, 0.75, 0.45), coll,
                 rot=(math.radians(-90), 0.0, 0.0))
    C.area_light('dagashiya_spill', (XF + 0.3, 10.2, 2.0), 1.0, 40.0, (1.0, 0.7, 0.45), coll,
                 rot=(0.0, math.radians(60), 0.0))

    # ================================================================ the drinks canopy (a tiled lean-to off the front)
    zf_t, zf_b = C.ray_Y(0.168, CANOPY_X), C.ray_Y(0.1175, CANOPY_X)
    cd0, cd1 = D_SHOP1 + 0.02, C.D_at(382.0, CANOPY_X)
    zw = zf_t + 0.26
    C.prism('dagashiya_canopy_deck', [(XS, zw), (XS, zw - 0.07), (CANOPY_X + 0.02, zf_t - 0.07), (CANOPY_X + 0.02, zf_t)],
            'y', cd0, cd1, M['soffit'], coll)
    B('canopy_fascia', CANOPY_X + 0.035, CANOPY_X - 0.0, cd0 - 0.02, cd1 + 0.02, zf_b, zf_t - 0.01, M['wood'])
    B('canopy_end_near', CANOPY_X + 0.02, XS, cd0 - 0.03, cd0, zf_t - 0.08, zw, M['wood'])
    n_rows = int((cd1 - cd0) / 0.105)
    for i in range(n_rows):
        d = cd0 + 0.06 + i * (cd1 - cd0 - 0.12) / (n_rows - 1)
        C.cylinder_between('dagashiya_canopy_row%d' % i, (CANOPY_X + 0.04, d, zf_t + 0.005), (XS, d, zw + 0.005), 0.052,
                           M['tile'], coll, n=10)
        C.cylinder_between('dagashiya_canopy_end%d' % i, (CANOPY_X + 0.075, d, zf_t + 0.008), (CANOPY_X + 0.04, d, zf_t + 0.006),
                           0.056, M['ridge'], coll, n=12)
    C.cylinder_between('dagashiya_canopy_ridge', (XS - 0.02, cd0, zw + 0.04), (XS - 0.02, cd1, zw + 0.04), 0.06, M['ridge'],
                       coll, n=10)
    for i in range(3):                                                      # (its brackets: little knee braces)
        d = cd0 + 0.25 + i * (cd1 - cd0 - 0.5) / 2
        C.prism('dagashiya_canopy_brace%d' % i, [(XS, zw - 0.07), (XS, zw - 0.45), (XS + 0.06, zw - 0.45),
                                                (CANOPY_X - 0.25, zf_t - 0.08), (CANOPY_X - 0.05, zf_t - 0.07)],
                'y', d - 0.025, d + 0.025, M['steel'], coll, bev=0.004)
    C.half_round('dagashiya_canopy_gutter', (CANOPY_X + 0.1, cd0, zf_t - 0.04), (CANOPY_X + 0.1, cd1, zf_t - 0.04), 0.045,
                 M['gutter'], coll)
    C.point_light('dagashiya_canopy_lamp', (XS + 0.25, (cd0 + cd1) / 2, zw - 0.2), 20.0, (1.0, 0.85, 0.7), coll, 0.05)


def main():
    a = C.args()
    sc = C.setup(samples=128)
    coll = bpy.data.collections.new('dagashiya')
    sc.collection.children.link(coll)
    build(coll)
    C.export(coll, OUT)
    center = (-7.8, 11.6, 3.0)
    rc = bpy.data.collections.new('render_only')
    sc.collection.children.link(rc)
    C.ground(rc, 6.0, 18.0, x0=-14.0)
    if '--preview' in a:
        out = a[a.index('--preview') + 1]
        C.previews(out, center, 11.0, 1.5, close=((-3.0, 9.0, 2.0), (-5.5, 10.2, 1.6)))
    if '--render' in a:
        out = a[a.index('--render') + 1]
        os.makedirs(out, exist_ok=True)
    if '--render' in a and '--orbit-only' not in a:
        C.render_front(out)
        C.compare(out, (110, 40, 400, 770))
        C.render_view(os.path.join(out, 'close.png'), (-3.2, 9.0, 1.9), (-5.6, 10.3, 1.5), samples=256, lens=35.0)
        C.render_view(os.path.join(out, 'back.png'), (-16.5, 17.5, 4.5), center, samples=128)
    if '--render' in a and '--no-orbit' not in a:
        C.orbit(out, center, 10.5, -40.0, 260.0, 1.6, samples=12)


if __name__ == '__main__':
    main()
