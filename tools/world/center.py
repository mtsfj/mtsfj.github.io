"""The corner building at the end of the street's right side: the whole building in 3D, on the street's kit (kit.py).

  blender -b --factory-startup -P tools/world/center.py -- [--out DIR] [--only front,close,door,hall,sign,alley,back,roof,views]
                                                           [--preview] [--glb [FILE]] [--blend FILE]
  build(collection) puts the building alone in a collection (build(collection, True): with its pavers); context() is a stand-in street for the stills, never exported.

WHERE IT STANDS (metres: x right of the eye's line, y ahead, z up, the eye at (0, 0, 1.41), road 0, sidewalk 0.15)
  front (towards the road)  x = 4.62, from y = 21.31 (corner on the alley, column 908) to y = 26.08 (column 870)
  side (the alley's far wall, face on to the eye)  y = 21.31, from x = 4.62 to 12.80; back x = 12.80; far side y = 26.08
THE COPING, LEFT FREE FOR WHO SITS THERE: top z = 5.23, inner edge 0.30 behind its face; on the side y = 21.28 to 21.58, the seat
  seen at column 921 is x = 4.91 (free from x = 4.60 to 5.60); the red band under it (where the legs hang) is y = 21.29, z 4.35 to 4.95
GROUND: the pavers rise gently (a ramp, no step) from 0.15 to 0.255 against the walls, over 1.2 m before the front and 0.9 m in the alley

WHAT THE PAINTING SHOWS (poster column, row -> where it is built)
   1 round sign: middle (870.5, 470.7), 42.8 px across -> a ball, middle (4.016, 22.60, 4.81), radius 0.50; glossy red above, lavender
     below going blue underneath: two enamelled half shells on a navy core, a raised navy ring, an opal button with its lamp behind
   2 its bracket, hidden behind it -> an iron saddle, three straps, a braced arm to a bolted plate on the red band, a long stay
   3 flat roof, a blue-grey metal parapet (side rows 443..455) -> z 4.955 to 5.23
   4 red band (side rows 455..483), blotchy, a paler strip near the corner (900..908) -> z 4.346 to 4.955
   5 a dark shadow line under the band, row 484
   6 front over the awning: upright block joints at columns 875, 886, 897 -> y 25.27, 23.88, 22.44
   7 side: level joints at rows 539, 559, 581, 602, 623, 644 -> z 3.10, 2.645, 2.167, 1.70, 1.226, 0.757; an upright one at column 927
   8 rounded awning: from (907, 508) on the wall to its lip (873, 543) near and (844, 553) far -> y 21.45 to 25.74, 0.76 m out,
     z 3.05 to 3.81, deep red, its near end closed, a pale seam along its near edge
   9 its underside, brown, with four lit slots across it, hot in their middle (rows 542, 546, 549) -> y 21.75, 22.90, 24.10, 25.28
  10 the glazed front: columns 875..897, rows 544..658 -> y 22.51 to 25.33, z to 3.07; bars at 878, 885 (door only) and 891
  11 a dark band across it, rows 562..578 -> z 2.38 to 2.645
  12 warm pink orange behind it, things on shelves (real ones; the painted glints are left to the glass)
  13 a screen, blue and white, in a dark frame: columns 877..890, rows 601..610 -> screen_center, on a stand at y = 25.35
  14 a red ledge under it, then a grey case (rows 618..633) with a small white card on it (887..890), a dark red base
  15 red-brown lower panels in the door, a thin pale line across the foot of the panes
  16 two wall lamps, black shade, cream glass: (900, 559) and (870, 570); the near one washes the corner down to the plinth
  17 a grey box on the wall's far end: columns 865..870, rows 603..624
  18 dark plinth, to row 651
  19 the alley: green emergency light (934..941, 571..576), its halo on the wall, a dark teal door under it (from column 928, row 581),
     its small handle, a grey step (rows 662..668)
  20 orange light on the pavers before the door
Nothing else is put on what the painting shows; the alley beyond column 941, the far side, the back, the roof and the rooms are new.
THE NAMES: screen_center is a flat quad (UV 0..1 from its bottom left) facing the eye, for the site's own picture.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.dont_write_bytecode = True
import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402
import kit  # noqa: E402

X0, YN, YF, XB = 4.62, 21.31, 26.08, 12.80
ZP, ZB0, ZB1, ZT, ZR = .608, 4.346, 4.955, 5.23, 4.86          # plinth, red band, coping, roof deck
DY0, DY1, DZ1, HZ0, HZ1 = 22.51, 25.33, 3.07, 2.38, 2.645      # the glazed front, its dark band
BARS = (23.20, 24.02, 24.86)                                   # its bars
AY0, AY1, AX, AZ0, AZ1 = 21.45, 25.74, .76, 3.05, 3.81         # the awning
LAMPS = (21.78, 25.66)
FL, CEIL, XP = .265, 3.72, 9.45                                # the hall's floor, its ceiling, the partition
BOX = (828, 395, 950, 692)
COURSES = [.608, .757, 1.226, 1.70, 2.167, 2.645, 3.10, ZB0]
SIDE_V = [X0, 5.046, 5.92, 6.90, 7.88, 8.86, 9.84, 10.82, 11.80, XB]
V = Vector


def ramp(x, y):
    """the ground's height round the building"""
    dx, dy = max(X0 - x, x - XB, 0) / 1.2, max(YN - y, y - YF, 0) / .9
    t = max(0.0, 1 - math.hypot(dx, dy))
    return .15 + .105 * t


# ------------------------------------------------------------------------------------------------ materials
def tint(c, *k):
    return tuple(min(.8, v * q) for v, q in zip(c, k))


def cast(base, soot=1.0):
    return lambda g, b, p, d, c: _cast(g, b, p, d, c, base, soot)


def _cast(g, b, p, d, c, base, soot):
    """cast blocks: pores of two sizes, a fine sandy grain, patches worn smoother than others"""
    tn = g.n('ShaderNodeAttribute', attribute_name='ktone').outputs['Fac']
    wp = g.n('ShaderNodeNewGeometry').outputs['Position']
    z = g.sep(wp)[2]
    own = g.v('SCALE', base, g.m('ADD', .63, g.m('MULTIPLY', tn, .68)))       # each block its own cast, warmer or cooler
    own = g.mix(g.step(g.m('FRACT', g.m('MULTIPLY', tn, 7.3)), .2, .9, 0, .5), own, g.v('MULTIPLY', own, (1.16, 1.0, .84)))
    own = g.v('SCALE', own, g.step(g.noise(p, 55, 4, .7), .3, .7, .86, 1.12))
    col = g.mix(.22, own, c)
    edge = g.m('MULTIPLY', g.step(d, .075, .0), g.step(g.noise(wp, 7, 4, .65), .36, .66))       # dirt creeps in from the joints
    foot = g.m('MULTIPLY', g.step(g.m('ADD', z, g.m('MULTIPLY', g.noise(g.v('MULTIPLY', wp, (5, 5, 1.4)), 1.0, 5, .7), -.9)), .62, .12), .85)      # rain splash over the plinth
    head = g.m('MULTIPLY', g.step(g.m('ADD', z, g.m('MULTIPLY', g.noise(g.v('MULTIPLY', wp, (9, 9, .6)), 1.0, 4, .6), .9)), 4.52, 4.86), g.step(g.noise(g.v('MULTIPLY', wp, (.9, .9, 0)), 1.0, 2), .42, .60, .04, .85))
    dirt = g.m('MAXIMUM', g.m('MULTIPLY', edge, .62 * soot), g.m('MAXIMUM', g.m('MULTIPLY', foot, .5 + .5 * soot), g.m('MULTIPLY', head, .3 + .7 * soot)))
    col = g.mix(dirt, col, g.v('SCALE', base, .20))
    chip = g.m('MULTIPLY', g.step(g.noise(p, 23, 5, .75), .60, .635), g.step(d, .030, .012))    # corners knocked off, paler inside
    col = g.mix(chip, col, g.v('SCALE', base, 2.1))
    h = g.m('SUBTRACT', g.m('MULTIPLY', g.noise(p, 420, 2, .6), .35), g.m('MULTIPLY', chip, 2.2))
    for sc, lim, depth in ((34, .20, .75), (95, .24, .5)):
        vo = g.n('ShaderNodeTexVoronoi', {'Vector': p, 'Scale': float(sc)})
        pick = g.sep(vo.outputs['Color'])[0]
        pit = g.m('MULTIPLY', g.step(vo.outputs['Distance'], lim, lim * .55), g.step(pick, .55, .62))
        pit = g.m('MULTIPLY', pit, g.step(g.noise(p, 2.1, 3), .40, .62))
        col = g.mix(g.m('MULTIPLY', pit, depth), col, g.v('SCALE', col, .22))
        h = g.m('SUBTRACT', h, g.m('MULTIPLY', pit, 1.6))
    spk = g.step(g.noise(p, 260, 2, .5), .60, .72, 0, .35)
    col = g.mix(spk, col, g.v('SCALE', col, 1.9))
    polish = g.step(g.noise(p, 3.2, 4, .6), .42, .62)
    g.set(b.inputs['Base Color'], col)
    g.set(b.inputs['Roughness'], g.m('ADD', g.m('ADD', .34, g.m('MULTIPLY', g.m('FRACT', g.m('MULTIPLY', tn, 13.7)), .26)), g.m('MULTIPLY', polish, .26)))
    g.set(b.inputs['Normal'], g.n('ShaderNodeBump', {'Strength': .8, 'Distance': .0035, 'Height': h}).outputs[0])


def fine(base, grit=1.0, rough=None, keep=.18):
    """an even coat: fine grain only, its dirt kept to corners, edges and the height of hands and feet"""
    def go(g, b, p, d, c):
        tn = g.n('ShaderNodeAttribute', attribute_name='ktone').outputs['Fac']
        wp = g.n('ShaderNodeNewGeometry').outputs['Position']
        z = g.sep(wp)[2]
        ao = g.n('ShaderNodeAmbientOcclusion', {'Distance': .22}, samples=3).outputs['AO']
        own = g.v('SCALE', base, g.m('ADD', .93, g.m('MULTIPLY', tn, .12)))
        own = g.v('SCALE', own, g.step(g.noise(p, 160, 3, .6), .3, .7, 1 - .07 * grit, 1 + .06 * grit))
        own = g.v('SCALE', own, g.step(z, FL, FL + 1.1, .90, 1.0))
        own = g.mix(g.m('MULTIPLY', g.step(ao, .80, .25), .62), own, g.v('SCALE', base, .22))
        scuff = g.m('MULTIPLY', g.step(g.noise(g.v('MULTIPLY', p, (1, 9, 9)), 9, 4, .7), .66, .74), g.step(z, FL + .55, FL + .05, 0, .30))
        own = g.mix(scuff, own, g.v('SCALE', base, .35))
        g.set(b.inputs['Base Color'], g.mix(keep, own, c))
        if rough is not None:
            g.set(b.inputs['Roughness'], g.step(g.noise(p, 14, 4, .65), .3, .7, rough - .012, rough + .022))
        g.set(b.inputs['Normal'], g.n('ShaderNodeBump', {'Strength': .55 * min(1, grit), 'Distance': .0022 * grit, 'Height': g.noise(p, 130, 4, .65)}).outputs[0])
    return go


def canvas(g, b, p, d, c):
    weathered(g, b, p, d, c, False)


def weathered(g, b, p, d, c, weave=True):
    """awning canvas: bleached where the rain lies, dark along its lower hem, a coarse weave"""
    geo = g.n('ShaderNodeNewGeometry')
    up, z = g.sep(geo.outputs['Normal'])[2], g.sep(geo.outputs['Position'])[2]
    wp = geo.outputs['Position']
    blot = g.noise(g.v('MULTIPLY', wp, (2.2, 5.0, 2.2)), 1.0, 5, .65)
    run = g.noise(g.v('MULTIPLY', wp, (.8, 16, .8)), 1.0, 3, .6)
    f = g.m('MULTIPLY', g.step(up, .25, .9), g.step(blot, .38, .70, .05, .42))
    c = g.mix(f, c, g.v('ADD', g.v('SCALE', c, .8), (.060, .034, .036)))
    k = g.m('MULTIPLY', g.step(z, AZ0 + .34, AZ0 - .02), g.step(run, .40, .68, .15, .62))
    c = g.mix(k, c, g.v('SCALE', c, .22))
    q = g.sep(p)
    wv = g.m('MULTIPLY', g.m('SINE', g.m('MULTIPLY', q[0], 1100.0)), g.m('SINE', g.m('MULTIPLY', q[2], 1100.0))) if weave else g.noise(p, 500, 2)
    g.set(b.inputs['Base Color'], c)
    g.set(b.inputs['Normal'], g.n('ShaderNodeBump', {'Strength': .4, 'Distance': .0012, 'Height': g.m('ADD', wv, g.m('MULTIPLY', blot, 3.0))}).outputs[0])


def mats():
    if hasattr(mats, 'm') and mats.m:
        return mats.m
    k, al = kit, kit.albedo
    g = dict(wear=.45, streaks=.12, grime=.85, vary=.11, tone=.42, flakes=.07, scale=1.5, bump=.55, rough=.72, splash=.95, wear_width=.005)
    FR, SD = tint(al((876, 490, 896, 510)), 1.75, 2.7, 1.95), tint(al((910, 490, 926, 578)), 1.50, .98, 1.0)
    PI = tint(FR, 1.02, .86, .66)
    OT = tint(al((910, 490, 926, 578)), 1.85, 1.75, 1.25)
    mats.m = dict(
        front=k.concrete(FR, extra=cast(FR, .22), **g), pier=k.concrete(PI, extra=cast(PI, .22), **g), side=k.concrete(SD, extra=cast(SD, .22), **g),
        other=k.concrete(OT, extra=cast(OT), **g), joint=k.concrete('#15141c', streaks=0, grime=0),
        plinth=k.stone('#302f39', rough=.5, wear=.55, wear_col=k.hexcol('#3a3a48'), tone=.3, splash=.3),
        band_o=k.painted_metal('#86303a', grain='speckle', scale=.7, vary=.05, rough=.5, rough_var=.06, wear=.3, wear_width=.002, streaks=.06, grime=.45, flakes=0, wear_col=k.hexcol('#3a1a20'), wear_metal=0, tone=.05, coat=0, spec=.06, bump=.08), band=k.painted_metal('#f04a4e', grain='speckle', scale=.7, vary=.05, rough=.5, rough_var=.06, wear=.3, wear_width=.002, streaks=.06, grime=.45, flakes=0, wear_col=k.hexcol('#5a2a30'), wear_metal=0, tone=.05, coat=0, spec=.06, bump=.08),
        band_f=k.painted_metal('#dc4450', grain='speckle', scale=.7, vary=.05, rough=.5, rough_var=.06, wear=.3, wear_width=.002, streaks=.06, grime=.45, flakes=0, wear_col=k.hexcol('#5a2a30'), wear_metal=0, tone=.05, coat=0, spec=.06, bump=.08),
        band_hi=k.painted_metal('#e85068', grain='speckle', scale=.7, vary=.05, rough=.5, rough_var=.06, wear=.3, wear_width=.002, streaks=.06, grime=.45, flakes=0, wear_col=k.hexcol('#5a2a30'), wear_metal=0, tone=.05, coat=0, spec=.06, bump=.08),
        cope=k.painted_metal(tint(al((928, 445, 940, 453)), 2.0, 1.7, 1.3), wear=.3, wear_width=.003, wear_col=k.hexcol('#8a88a8'), streaks=.05, grime=.4, tone=.04, rough=.6, rough_var=.06, coat=0, spec=.06, vary=.05),
        cope_f=k.painted_metal(tint(al((893, 450, 900, 456)), 1.38, 1.72, 1.85), wear=.3, wear_width=.003, wear_col=k.hexcol('#a8a0c0'), streaks=.05, grime=.4, tone=.04, rough=.6, rough_var=.06, coat=0, spec=.06, vary=.05),
        cloth=k.fabric('#cc2640', extra=weathered, thin=.24, vary=.10, grime=.12, streaks=.35, rough=.9, sheen=0, spec=.08), cloth_end=k.fabric('#d84454', extra=canvas, thin=.24, vary=.10, grime=.12, streaks=.3, rough=.9, sheen=0, spec=.1),
        hem=k.fabric('#e06a78', thin=.1, vary=.2, sheen=0), soffit=k.painted_metal('#94706a', rough=.5, wear=.2, streaks=0, splash=0, vary=.2, tone=.3),
        lintel=k.surface('lintel', (.0022, .0018, .0032), rough=.9, spec=.05, bump=.1, wear=.15, grime=0, streaks=0, splash=0, wear_col=(.01, .009, .012)), frame=k.painted_metal('#0d0b10', wear=.25, wear_col=k.hexcol('#2c2830'), wear_metal=0, coat=0, spec=.06, rough=.6, streaks=.2, splash=.2), frame_in=k.painted_metal('#2c2026', wear=.3, rough=.4, streaks=0),
        steel=k.bare_metal('#a0a2aa', streaks=0, splash=0), dsteel=k.painted_metal('#262833', wear=.4), black=k.painted_metal('#0c0c11', wear=.3, rough=.35), galv=k.galvanised('#a4a8b4', metal=.35, rough=.55),
        red_wood=k.varnished_wood('#6e1e1a', wear=.5, wear_col=k.hexcol('#a8604a'), splash=.25, coat=.4, vary=.5), glass=k.glass((.97, .96, .95), kind='clear', dirt=.10), glass2=k.glass((.9, .93, .94), kind='clear', dirt=.15),
        box=k.painted_metal(tint(al((866, 605, 869, 620)), .22, .33, .5), wear=.5, streaks=.4), sdoor=k.painted_metal('#77727f', wear=.45, streaks=.5, grime=.7, vary=.16, tone=.1, rough=.5), sframe=k.painted_metal('#6f6a7c', wear=.5, streaks=.4),
        step=k.concrete('#6a6478', wear=.6, splash=.2),
        peach=k.plaster('#dc866a', extra=fine(k.hexcol('#dc866a'), 1.0), grain='speckle', scale=2.0, bump=.9, grime=.6, streaks=.06, splash=0, vary=.07), peach2=k.plaster('#cf8068', grime=.35, streaks=.1, splash=0), ceil=k.plaster('#c4ac9c', extra=fine(k.hexcol('#c4ac9c'), .8), grime=.2, streaks=0, splash=0),
        floor=k.ceramic('#a8a098', rough=.07, rough_var=.16, tone=.5, grime=.7, coat=.7, vary=.15), floor_r=k.ceramic('#8c2a28', rough=.25, tone=.3, grime=.5, coat=.5),
        skirt=k.varnished_wood('#4a1a16', extra=fine(k.hexcol('#4a1a16'), .3, .35), streaks=0, splash=0), red=k.enamel('#c42c34', extra=fine(k.hexcol('#c42c34'), .25, .24, .0), streaks=0, splash=.25, wear=.6, wear_width=.005, grime=.9, rough_var=.3, wear_col=k.hexcol('#6a3a34')), red_d=k.varnished_wood('#5a1418', extra=fine(k.hexcol('#5a1418'), .3, .35), streaks=0, splash=0, vary=.25), white=k.enamel('#d8d2ca', extra=fine(k.hexcol('#d8d2ca'), .2, .22, .0), streaks=0, splash=0, wear_col=k.hexcol('#8a8078')),
        ledge=k.enamel('#98222a', extra=fine(k.hexcol('#98222a'), .25, .3), streaks=0, splash=0, rough=.45, coat=.2), mauve=k.painted_metal('#82727e', streaks=0, splash=0, rough=.4, wear=.5), grey=k.painted_metal('#b4b2c2', streaks=0, splash=0, rough=.35, wear=.35), dark=k.plastic('#15151b', streaks=0, splash=0), cream=k.painted_wood('#cfc4b0', streaks=0, splash=.1, flakes=.05, tone=.15), wood=k.varnished_wood('#a06a3c', scale=2.4, vary=.3, streaks=0, splash=0), wood_d=k.varnished_wood('#5e351e', scale=2.4, vary=.3, streaks=0, splash=0),
        cush=k.fabric('#a82a30', extra=fine(k.hexcol('#a82a30'), 1.0, .5, .0), thin=0, grime=.5), cush2=k.fabric('#3a5470', thin=0), membrane=k.concrete('#737187', grain='speckle', streaks=0, splash=0, grime=.7, vary=.14, wear=.35, wet=.60, tone=.35), lap=k.concrete('#8e8ca2', streaks=0, splash=0, grime=.3, vary=.1, wear=.3), backw=k.plaster('#5d5a74', streaks=.8, grime=.7, vary=.16),
        paint_w=k.plaster('#cfc4b0', extra=fine(k.hexcol('#d8c8be'), 1.0), streaks=0, splash=0, vary=.03, grime=.3), ac=k.painted_metal('#8d8c9a', wear_col=(.10, .05, .03), wear_metal=0, streaks=.6), rub=k.rubber(), paper=k.cardboard('#c8bfae'),
        pave=k.stone('#4c4048', rough=.48, wet=.50, tone=.9, wear=.4, vary=.4), pave_bed=k.concrete('#15131a', streaks=0), warm=k.emissive('#ffdcb0', 1.0),
    )
    for n in mats.m['glass'].node_tree.nodes:
        if n.type == 'MATH' and n.operation == 'MULTIPLY' and abs(n.inputs[1].default_value - .55) < 1e-4:
            n.inputs[1].default_value = .13
    for n in mats.m['glass2'].node_tree.nodes:                                # (its mirror held back: one sees the street through it)
        if n.type == 'MATH' and n.operation == 'MULTIPLY' and abs(n.inputs[1].default_value - .55) < 1e-4:
            n.inputs[1].default_value = .05
    return mats.m


def node_mat(name, make, col, rough=.3, metal=0., emit=None):
    m = bpy.data.materials.new('center_' + name)
    m.use_nodes = True
    m.node_tree.nodes.clear()
    g = kit.Nodes(m.node_tree)
    m.node_tree.links.new(make(g), g.n('ShaderNodeOutputMaterial').inputs[0])
    m.diffuse_color = (*col, 1)
    m['kit_colour'], m['kit_rough'], m['kit_metal'] = tuple(col), rough, metal
    if emit:
        m['kit_emit'] = emit
    return m


def srgb(*c):
    return kit.display_to_scene([v / 255 for v in c])


def ball_mat(name, mid, rim, base, k=.62, low=None):
    """lacquer over a shell lit from inside: the painted tone in its middle, the painted rim at its edge; low: its foot's tone"""
    mid, rim = srgb(*mid), srgb(*rim)

    def make(g):
        face = g.n('ShaderNodeLayerWeight', {'Blend': .5}).outputs['Facing']
        p = g.sep(g.n('ShaderNodeAttribute', attribute_name='sph').outputs['Vector'])
        c = g.mix(g.step(face, .22, .74), mid, rim)
        dust = g.step(g.noise(g.v('MULTIPLY', g.n('ShaderNodeAttribute', attribute_name='sph').outputs['Vector'], (3, 3, 1.2)), 1.0, 5, .65), .42, .78, 0, .26)
        c = g.mix(dust, c, tuple(v * .45 for v in mid))
        if low:
            c = g.mix(g.step(p[2], -.30, -.92), c, srgb(*low))
        if not low:                                                          # its painted highlight, up and to the right
            h_ = g.v('DOT_PRODUCT', g.n('ShaderNodeAttribute', attribute_name='sph').outputs['Vector'], tuple(V((.46, -.66, .60)).normalized()))
            c = g.mix(g.step(h_, .955, .985, 0, .30), c, srgb(246, 150, 160))
        c = g.mix(g.step(face, .80, .97), c, srgb(40, 32, 92))
        b = g.n('ShaderNodeBsdfPrincipled', {'Base Color': kit.hexcol(base), 'Roughness': .22, 'Coat Weight': .9, 'Coat Roughness': .05, 'Emission Color': c, 'Emission Strength': k})
        return b.outputs[0]
    return node_mat(name, make, kit.hexcol(base), .22, 0, [v * k for v in mid])


def halo_mat(name, a, b, k=1.0, r0=.0, r1=1.0, spec=.5):
    """a lit lens, from a (its middle) to b (its edge), by the distance written in 'sph'.x"""
    a, b = (q if max(q) < 4 else srgb(*q) for q in (a, b))                   # (a painted colour, or a radiance when all under 4)

    def make(g):
        d = g.sep(g.n('ShaderNodeAttribute', attribute_name='sph').outputs['Vector'])[0]
        c = g.mix(g.step(d, r0, r1), a, b)
        return g.n('ShaderNodeBsdfPrincipled', {'Base Color': (.02, .02, .03), 'Roughness': .2 if spec else .9, 'Specular IOR Level': spec, 'Coat Weight': .2 if spec else 0, 'Emission Color': c, 'Emission Strength': k}).outputs[0]
    return node_mat(name, make, (.5, .5, .6), .2, 0, [v * k for v in a])


def raw_mesh(name, verts, faces, mat, coll, attr=None, uv=None, smooth=True):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts], [], faces)
    me.materials.append(mat)
    me.polygons.foreach_set('use_smooth', [smooth] * len(faces))
    if attr is not None:
        me.attributes.new('sph', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', np.asarray(attr, np.float32).ravel())
    if uv is not None:
        me.uv_layers.new(name='UVMap').data.foreach_set('uv', np.asarray(uv, np.float32).ravel())
    me.update()
    o = bpy.data.objects.new(name, me)
    coll.objects.link(o)
    return o


# ------------------------------------------------------------------------------------------------ walls
def drips(c):
    """where the water really runs: soft dark streaks under the coping's laps, the sills, the brackets; each a thin film on the wall"""
    def make(g):
        p = g.n('ShaderNodeAttribute', attribute_name='sph').outputs['Vector']
        u, v, s = g.sep(p)[:3]
        q = g.n('ShaderNodeCombineXYZ', {0: g.m('MULTIPLY', u, 5.5), 1: g.m('MULTIPLY', v, .55), 2: s}).outputs[0]
        a = g.step(g.noise(q, 1.0, 4, .6), .40, .72)
        a = g.m('MULTIPLY', a, g.m('POWER', g.m('SUBTRACT', 1.0, v, clamp=True), 1.3))
        a = g.m('MULTIPLY', g.m('MULTIPLY', a, g.step(u, 0, .22)), g.m('MULTIPLY', g.step(u, 1, .78), .62))
        d = g.n('ShaderNodeBsdfDiffuse', {'Color': (.020, .018, .024)}).outputs[0]
        return g.n('ShaderNodeMixShader', {0: a, 1: g.n('ShaderNodeBsdfTransparent').outputs[0], 2: d}).outputs[0]
    mt = node_mat('drip', make, (.05, .05, .06), .9)
    P, A, F = [], [], []
    def one(ax, pl, out, a, z, w, h, rust=False):
        P, A, F = (PR_, AR_, FR_) if rust else (P0_, A0_, F0_)
        k, s = len(P), len(P) * 3.17
        for u, v in ((0, 1), (1, 1), (1, 0), (0, 0)):
            q, d = a + (u - .5) * w, pl + out * .0032
            P.append((q, d, z - h * v) if ax == 'x' else (d, q, z - h * v)), A.append((u, v, s))
        F.append((k, k + 1, k + 2, k + 3))
    P0_, A0_, F0_, PR_, AR_, FR_ = P, A, F, [], [], []
    import random
    q = random.Random(5)
    for ax, pl, out, a0, a1 in (('x', YN, -1, X0, XB), ('x', YF, 1, X0, XB), ('y', X0, -1, YN, YF), ('y', XB, 1, YN, YF)):
        a = a0 + .3
        while a < a1 - .25:
            one(ax, pl, out, a, ZB0 - .005, q.uniform(.12, .42), q.uniform(.25, 1.0) if ax == 'x' or out > 0 else q.uniform(.15, .4)); a += q.uniform(.35, 1.1)
    for w_, pl, out in ((SWIN, YN, -1), (FWIN, YF, 1)):
        for x0, z0, x1, z1 in w_:
            for x in (x0 - .02, x1 + .02, (x0 + x1) / 2):
                one('x', pl, out, x, z0 - .06, q.uniform(.12, .26), q.uniform(.4, .8))
    for q0, r0, q1, r1 in BWIN:
        for y in (q0, q1):
            one('y', XB, 1, y, r0 - .06, .2, .6)
    for x, z, w, h in ((9.1, 2.25, .25, 1.1), (9.6, 2.25, .2, .7), (9.3, 3.3, .3, .5), (6.35, 1.6, .2, .6)):
        one('x', YN, -1, x, z, w, h)
    for y, z in ((23.1, 2.95), (23.6, 2.95)):
        one('y', XB, 1, y, z, .24, .9)
    for x, z, w, h in ((9.02, 2.26, .07, .9), (9.68, 2.26, .06, .7), (9.21, 3.30, .05, .5), (9.40, 3.30, .05, .35), (6.30, 1.55, .05, .5), (6.66, 1.55, .05, .4), (11.6, 2.98, .09, .8), (6.9, 2.10, .08, .6), (8.7, 2.10, .08, .8), (10.0, 1.86, .07, .5), (11.1, 1.86, .07, .7)):
        one('x', YN, -1, x, z, w, h, True)
    for x, z, w, h in ((12.05, 3.22, .05, .5), (12.34, 3.22, .05, .7), (5.68, .88, .08, .25), (7.37, .88, .08, .25), (10.28, 1.27, .08, .5), (11.92, 1.27, .08, .6), (11.1, 3.06, .12, .5), (5.21, 2.36, .06, .35)):
        one('x', YF, 1, x, z, w, h, True)
    for y, z, w, h in ((23.05, 2.97, .06, .9), (23.64, 2.97, .06, 1.1), (23.95, 1.16, .07, .5), (25.45, 1.16, .07, .5)):
        one('y', XB, 1, y, z, w, h, True)
    def rusty(g):
        p = g.n('ShaderNodeAttribute', attribute_name='sph').outputs['Vector']
        u, v, s = g.sep(p)[:3]
        q_ = g.n('ShaderNodeCombineXYZ', {0: g.m('MULTIPLY', u, 2.5), 1: g.m('MULTIPLY', v, .8), 2: s}).outputs[0]
        a = g.m('MULTIPLY', g.m('POWER', g.m('SUBTRACT', 1.0, v, clamp=True), 1.5), g.step(g.noise(q_, 1.0, 4, .6), .30, .62))
        a = g.m('MULTIPLY', g.m('MULTIPLY', a, g.step(u, 0, .45)), g.m('MULTIPLY', g.step(u, 1, .55), .75))
        return g.n('ShaderNodeMixShader', {0: a, 1: g.n('ShaderNodeBsdfTransparent').outputs[0], 2: g.n('ShaderNodeBsdfDiffuse', {'Color': (.16, .052, .020)}).outputs[0]}).outputs[0]
    raw_mesh('center_rust', PR_, FR_, node_mat('rust', rusty, (.16, .05, .02), .9), c, AR_, smooth=False).visible_shadow = False
    o = raw_mesh('center_drips', P, F, mt, c, A, smooth=False)
    o.visible_shadow = False                                                 # (else the wall's own dirt takes the film for a crease)
    return o


def rects(a0, a1, z0, z1, holes):
    """a rectangle less its holes, as rectangles"""
    R = [(a0, a1, z0, z1)]
    for h0, hz0, h1, hz1 in holes:
        n = []
        for p, q, r, s in R:
            if h1 <= p or h0 >= q or hz1 <= r or hz0 >= s:
                n.append((p, q, r, s))
                continue
            if h0 > p: n.append((p, h0, r, s))
            if h1 < q: n.append((h1, q, r, s))
            x, y = max(p, h0), min(q, h1)
            if hz0 > r: n.append((x, y, r, hz0))
            if hz1 < s: n.append((x, y, hz1, s))
        R = n
    return [r for r in R if r[1] - r[0] > .006 and r[3] - r[2] > .006]


def wbox(b, ax, pl, out, a0, a1, z0, z1, d0, d1, mat, **kw):
    """a box on a wall: ax 'x' or 'y' is where the wall runs, pl its plane, out its outward sign; from d0 inside to d1 outside"""
    p, q = pl + out * d0, pl + out * d1
    if ax == 'x':
        b.box(a0, a1, p, q, z0, z1, mat, **kw)
    else:
        b.box(p, q, a0, a1, z0, z1, mat, **kw)


def blocks(b, ax, pl, out, vs, zs, holes, mat, thick=.035, gap=.005, gapv=None, bevel=.005, back=None, bond=0):
    """cladding blocks between the joints vs and zs, cut round the holes, over a dark bed"""
    for i, (a0, a1) in enumerate(zip(vs, vs[1:])):
        for z0, z1 in zip(zs, zs[1:]):
            t = b.r.random()
            for r in rects(a0 + (gapv or gap), a1 - (gapv or gap), z0 + gap, z1 - gap, holes):
                e = b.r.uniform(-.0015, .0015)
                wbox(b, ax, pl, out, *r, -thick, e, mat, bevel=bevel, tone=t, along=0 if ax == 'x' else 1)
    for a0, a1 in zip(vs, vs[1:]):                                           # two fixings a side on each large block
        for z0, z1 in zip(zs, zs[1:]):
            for fa in (a0 + .07, a1 - .07):
                for fz in (z0 + .07, z1 - .07):
                    if z1 - z0 > .3 and a1 - a0 > .5 and not (ax == 'y' and out < 0) and not (ax == 'x' and out < 0 and a0 < 5.9) and not any(h0 - .03 < fa < h1 + .03 and hz0 - .03 < fz < hz1 + .03 for h0, hz0, h1, hz1 in holes):
                        p = (fa, pl + out * .0005, fz) if ax == 'x' else (pl + out * .0005, fa, fz)
                        TT_ = Matrix.Translation(p) @ V((0, out, 0) if ax == 'x' else (out, 0, 0)).to_track_quat('Z', 'Y').to_matrix().to_4x4()
                        b.lathe([(.014, 0), (.0135, .0012), (.0105, .0012), (.010, .0004), (0, .0004)], mats()['joint'], 14, m=TT_)
                        b.lathe([(.0085, .0004), (.008, .0035), (0, .004)], mats()['galv'], 6, m=TT_, sharp=20)
    for r in rects(vs[0] + .034, vs[-1] - .034, zs[0], zs[-1], holes):
        wbox(b, ax, pl, out, *r, -thick - (back or .12), -.007, mats()['joint'], bevel=0)


# ------------------------------------------------------------------------------------------------ the shell
SWIN = [(6.95, 2.20, 8.65, 2.95), (10.05, 1.95, 11.05, 2.85)]                   # the alley side's windows (hidden from the eye by the next house)
FWIN = [(5.70, .95, 7.35, 2.75), (7.75, .95, 9.15, 2.75), (10.3, 1.35, 11.9, 2.6)]   # the far side's
BWIN = [(23.95, 1.25, 25.45, 2.55)]
BDOOR = (21.95, .15, 22.95, 2.36)
SDOOR = (5.08, .36, 5.84, 2.167)


def shell(c):
    m = mats()
    b = kit.Build('center_walls', 1)
    fh = [(DY0, 0, DY1, DZ1)]
    # the front: uprights over the awning, courses on the piers
    lowv = [YN, DY0]
    blocks(b, 'y', X0, -1, [YN, DY0 - .02], COURSES[:6], fh, m['pier'], back=.10)
    blocks(b, 'y', X0, -1, [DY1 + .02, YF], COURSES[:6], fh, m['front'], back=.012)
    blocks(b, 'y', X0, -1, [YN, 22.44, 23.88, 25.27, YF], [2.645, ZB0], fh, m['front'], back=.012, gapv=.022)
    blocks(b, 'x', YN, -1, SIDE_V, COURSES, [(SDOOR[0], 0, SDOOR[2], SDOOR[3])] + SWIN, m['side'])
    blocks(b, 'x', YF, 1, SIDE_V, COURSES[:-1] + [3.72, ZB0], FWIN, m['other'])
    blocks(b, 'y', XB, 1, [YN, 22.45, 23.60, 24.70, YF], COURSES[:-1] + [3.72, ZB0], [(BDOOR[0], 0, BDOOR[2], BDOOR[3])] + BWIN, m['other'])
    # corner beads, where two claddings meet
    for x, y in ((X0, YN), (X0, YF), (XB, YN), (XB, YF)):
        sx, sy = (1 if x == X0 else -1), (1 if y == YN else -1)
        b.box(x + sx * .002, x + sx * .034, y + sy * .002, y + sy * .034, ZP, ZB0, m['front'] if x == X0 and y == YN else m['other'], .007)
    # plinth: stones of its own
    def plinth(ax, pl, out, cuts, holes):
        for a0, a1 in zip(cuts, cuts[1:]):
            for r in rects(a0 + .002, a1 - .002, .05, ZP, holes):
                wbox(b, ax, pl, out, *r, -.10, .028, m['plinth'], bevel=.010)
    plinth('y', X0, -1, [YN - .028, 21.95, DY0 - .02], [])
    plinth('y', X0, -1, [DY1 + .02, YF + .028], [])
    plinth('x', YN, -1, [X0 - .028, 5.046], [])
    plinth('x', YN, -1, [5.90, 6.9, 7.9, 8.9, 9.9, 10.9, 11.9, XB + .028], [])
    plinth('x', YF, 1, [X0 - .028, 5.8, 6.9, 7.9, 8.9, 9.9, 10.9, 11.9, XB + .028], [])
    plinth('y', XB, 1, [YN - .028, BDOOR[0]], [])
    plinth('y', XB, 1, [BDOOR[2], 23.9, 25.0, YF + .028], [])
    # the shadow gap, the red band and its joints, the paler sheet at the front's corner
    for ax, pl, out, a0, a1 in (('x', YN, -1, X0, XB), ('x', YF, 1, X0, XB), ('y', X0, -1, YN, YF), ('y', XB, 1, YN, YF)):
        wbox(b, ax, pl, out, a0, a1, ZB0 - .016, ZB0 + .004, -.10, -.012, m['joint'], bevel=0)
        wbox(b, ax, pl, out, a0 - .01, a1 + .01, ZB0 + .0, ZB0 + .030, -.06, .034, m['black'], bevel=.004)
        wbox(b, ax, pl, out, a0 - .0, a1 + .0, ZB1 - .012, ZB1 + .002, -.06, .008, m['joint'], bevel=0)
    sheets = lambda ax, pl, out, vs, ms: [wbox(b, ax, pl, out, p + .002, q - .002, ZB0 + .026, ZB1 - .010, -.10, .020, mt, bevel=.004) for (p, q), mt in zip(zip(vs, vs[1:]), ms)]
    sheets('y', X0, -1, list(np.linspace(YN - .02, YF + .02, 6)), [m['band_hi']] + [m['band_f']] * 4)
    xs = list(np.linspace(X0 - .018, XB + .018, 9))
    sheets('x', YN, -1, xs, [m['band']] * 8)
    sheets('x', YF, 1, xs, [m['band_o']] * 8)
    sheets('y', XB, 1, list(np.linspace(YN - .018, YF + .018, 6)), [m['band_o']] * 5)
    for ax, pl, out, a0, a1, n in (('x', YN, -1, X0, XB, 9), ('x', YF, 1, X0, XB, 9), ('y', X0, -1, YN, YF, 5), ('y', XB, 1, YN, YF, 5)):       # its rivets
        for i in range(n * 3):
            a = a0 + .12 + (a1 - a0 - .24) * i / (n * 3 - 1)
            for z in (ZB0 + .055, ZB1 - .035):
                p = (a, pl + out * .019, z) if ax == 'x' else (pl + out * .019, a, z)
                b.lathe([(.008, 0), (.0065, .003), (0, .0045)], m['dsteel'], 8, axis='Z', m=Matrix.Translation(p) @ V((0, out, 0) if ax == 'x' else (out, 0, 0)).to_track_quat('Z', 'Y').to_matrix().to_4x4())
    # the parapet: a folded metal coping in lengths, lapped joints, a drip, its inner side
    T = .30
    def coping(ax, pl, out, a0, a1, n, mt):
        L = (a1 - a0) / n
        for i in range(n):
            p, q = a0 + L * i, a0 + L * (i + 1)
            e = b.r.uniform(-.001, .001)
            wbox(b, ax, pl, out, p + .0015, q - .0015, ZB1, ZT - .026, -.05, .024 + e, mt, bevel=.004)
            wbox(b, ax, pl, out, p, q - .0015, ZT - .030, ZT, -T, .036 + e, mt, bevel=.007)
            wbox(b, ax, pl, out, p, q, ZR - .02, ZT - .028, -T + .02, -T + .07, mt, bevel=.004)
            wbox(b, ax, pl, out, p - .03, p + .03, ZT - .036, ZT + .0015, -T - .002, .0385 + e, mt, bevel=.003) if i else None
        wbox(b, ax, pl, out, a0, a1, ZB1 - .01, ZT - .03, -T + .06, -.04, m['joint'], bevel=0)
    coping('x', YN, -1, X0 + .301, XB - .301, 7, m['cope'])
    coping('x', YF, 1, X0 + .301, XB - .301, 7, m['cope'])
    coping('y', X0, -1, YN + .301, YF - .301, 4, m['cope_f'])
    coping('y', XB, 1, YN + .301, YF - .301, 4, m['cope'])
    for x, a in ((X0, -1), (XB, 1)):                                         # its corner pieces
        for y, q in ((YN, -1), (YF, 1)):
            b.box(x + a * .024, x - a * .299, y + q * .024, y - q * .299, ZB1, ZT - .032, m['cope'], .004)
            b.box(x + a * .037, x - a * .300, y + q * .037, y - q * .300, ZT - .030, ZT + .001, m['cope'], .007)
    # inner leaf of the walls, behind the cladding
    for r in rects(X0 + .16, XB - .16, .15, ZR, [(SDOOR[0], 0, SDOOR[2], SDOOR[3])] + SWIN):
        b.box(r[0], r[1], YN + .15, YN + .20, r[2], r[3], m['peach'], 0)
    for r in rects(X0 + .05, XB - .16, .15, ZR, FWIN):
        b.box(r[0], r[1], YF - .20, YF - .15, r[2], r[3], m['peach'], 0)
    for r in rects(XP + .12, XB - .16, .15, ZR, SWIN):                       # the back rooms are plain cream
        b.box(r[0], r[1], YN + .198, YN + .206, r[2], r[3], m['paint_w'], 0)
    for r in rects(XP + .12, XB - .16, .15, ZR, FWIN):
        b.box(r[0], r[1], YF - .206, YF - .198, r[2], r[3], m['paint_w'], 0)
    for r in rects(YN + .2, YF - .2, .15, ZR, [(24.95, 0, 25.72, 2.42)]):
        b.box(XP + .12, XP + .126, r[0], r[1], r[2], r[3], m['paint_w'], 0)
    for r in rects(YN + .2, YF - .2, .15, ZR, [BDOOR] + BWIN):
        b.box(XB - .166, XB - .16, r[0], r[1], r[2], r[3], m['paint_w'], 0)
    b.box(X0 + .0472, X0 + .0495, DY1 + .026, YF - .2, .15, ZR, m['peach'], 0)
    b.box(X0 + .10, X0 + .16, YN + .15, DY0 - .03, .15, ZR, m['peach'], 0)
    b.box(X0 + .045, X0 + .16, DY0 - .03, DY1 + .03, DZ1 + .05, ZR, m['peach'], 0)
    for W_, y_, s_ in ((SWIN, YN, 1), (FWIN, YF, -1)):                        # boards lining the windows' reveals
        for p, q0, q, q1 in W_:
            ya, yb = sorted((y_ + s_ * .118, y_ + s_ * .212))
            for bx_ in ((p - .01, p + .012, q0, q1), (q - .012, q + .01, q0, q1), (p, q, q1 - .012, q1 + .01), (p - .03, q + .03, q0 - .02, q0 + .012)):
                b.box(bx_[0], bx_[1], ya, yb + (.02 if bx_[3] < q0 + .05 and s_ > 0 else 0), bx_[2], bx_[3], m['cream'], .002)
    for p, q0, q, q1 in BWIN:
        for bx_ in ((p - .01, p + .012, q0, q1), (q - .012, q + .01, q0, q1), (p, q, q1 - .012, q1 + .01), (p, q, q0 - .02, q0 + .012)):
            b.box(XB - .172, XB - .118, bx_[0], bx_[1], bx_[2], bx_[3], m['cream'], .002)
    return b.done(coll=c)


# ------------------------------------------------------------------------------------------------ awning, door, lamps
def awning(c):
    m = mats()
    b = kit.Build('center_awning', 2)
    n = 6
    ell = lambda t, s=1.0: (X0 - AX * s * np.cos(t * np.pi / 2), AZ0 + (AZ1 - AZ0) * (1 - (1 - s) * .9) * np.sin(t * np.pi / 2))
    Ls = (AY1 - AY0) / n
    for i in range(n):                                                     # the cloth, one width between two hoops, a little slack
        y0 = AY0 + Ls * i
        t = b.r.uniform(.3, .7)
        def f(u, v, y0=y0, k=i):
            sag = .017 * np.sin(u * np.pi) ** .8 * np.sin(v * np.pi) ** .7 + .0035 * np.sin((u - v) * 24 + k) * np.exp(-7 * np.minimum(u, 1 - u)) + .0025 * np.sin(v * 21 + k * 2) * np.sin(u * np.pi) + .003 * np.sin(u * 17 + v * 9 + k)
            x, z = ell(v)
            return x + sag * np.cos(v * np.pi / 2), y0 + Ls * u, z - sag * np.sin(v * np.pi / 2)
        b.sheet(f, 16, 26, m['cloth'], .004, tone=t)
        b.light((X0 - AX * .45, y0 + Ls / 2, AZ0 + .16), 2.2, (1.0, .46, .26), .08)          # the tubes' light inside, through the cloth
        for q_ in (-.016, .016) if i else ():                                 # two rows of stitches by each seam
            for t_ in np.linspace(.02, .97, 74):
                xa, za = ell(t_)
                xb_, zb_ = ell(t_ + .007)
                b.tube([(float(xa) - .005 * math.cos(t_ * 1.57), y0 + q_, float(za) + .005 * math.sin(t_ * 1.57)), (float(xb_) - .005 * math.cos(t_ * 1.57), y0 + q_, float(zb_) + .005 * math.sin(t_ * 1.57))], .0011, m['hem'], 4)
        if i:
            b.sheet(lambda u, v, y0=y0: (ell(v)[0] - .0035 * np.cos(v * 1.57), y0 - .011 + .022 * u, ell(v)[1] + .0035 * np.sin(v * 1.57)), 1, 26, m['cloth'], .002, tone=.5)
    for y, s in ((AY0, -1), (AY1, 1)):                                     # its closed ends, their hem
        b.sheet(lambda u, v, y=y, s=s: (X0 - (X0 - ell(u)[0]) * v, y + s * .002 - s * .010 * np.sin(u * 3.1) * np.sin(v * 3.1) + .002 * np.sin(u * 20 + v * 5), AZ0 + (ell(u)[1] - AZ0) * v), 24, 12, m['cloth_end'], .004)
        P = [(float(ell(t)[0]), y + s * .003, float(ell(t)[1])) for t in np.linspace(0, 1, 26)]
        b.tube(P, .0095, m['hem'], 8)
    b.box(X0 - AX - .008, X0 - AX + .010, AY0 - .004, AY1 + .004, AZ0 - .050, AZ0 + .012, m['cloth'], .003)     # the lip, its stitched hem
    b.box(X0 - AX - .0105, X0 - AX - .006, AY0, AY1, AZ0 - .050, AZ0 - .036, m['hem'], .001)
    b.box(X0 - .020, X0, AY0, AY1, AZ1 - .012, AZ1 + .012, m['dsteel'], .003)                                   # the head rail on the wall
    for y in np.arange(AY0 + .2, AY1, .55):
        b.cyl((X0 - .026, y, AZ1), .007, .008, m['steel'], axis='X', seg=8)
    for i in range(1, n):                                                  # hoops and struts behind the cloth
        y = AY0 + Ls * i
        b.tube([(float(ell(t, .975)[0]), y, float(ell(t, .975)[1])) for t in np.linspace(0, 1, 16)], .011, m['dsteel'], 8)
    # the underside: slats, and four lit slots across it
    zs, slots = AZ0 + .014, (21.75, 22.90, 24.10, 25.28)
    xs = np.linspace(X0 - AX + .012, X0 - .012, 7)
    cuts = [AY0 + .01] + [v for s in slots for v in (s - .055, s + .055)] + [AY1 - .01]
    for y0, y1 in zip(cuts[::2], cuts[1::2]):
        k = max(1, round((y1 - y0) / .17))
        for i in range(k):
            b.box(xs[0], xs[-1], y0 + (y1 - y0) * i / k + .002, y0 + (y1 - y0) * (i + 1) / k - .002, zs, zs + .012, m['soffit'], .002, along=0)
    hot = halo_mat('slot', (255, 234, 224), (150, 90, 88), 1.4, .0, .6)
    for s in slots:
        for q in (-1, 1):
            b.box(xs[0], xs[-1], s + q * .055 - .006, s + q * .055 + .006, zs + .0005, zs + .02, m['soffit'], .002)
        P, A, F = [], [], []
        for i in range(25):
            u = i / 24 * 2 - 1
            for q in (-1, 1):
                P.append((X0 - AX / 2 + u * (AX / 2 - .03), s + q * .048, zs + .0015))
                A.append((abs(u), 0, 0))
        F = [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(24)]
        o = raw_mesh('center_slot', P, [f[::-1] for f in F], hot, c, A)
        b.light((X0 - AX * .5, s, zs - .03), {21.75: 5, 22.9: 60, 24.1: 165, 25.28: 290}[s], (1.0, .48, .26), (.07, .5), 'AREA', to=(-.5, .1, -1), spread=80)
    # the cut valance along the wall side: its scallops throw the painted shadow
    sc = []
    n2 = 22
    y0, y1 = DY0 - .10, DY1 + .12
    for i in range(n2):
        for t in np.linspace(0, np.pi, 7)[:-1]:
            sc.append((y0 + (y1 - y0) * (i + .5 - .5 * math.cos(t)) / n2, -.030 - .038 * math.sin(t)))
    poly = [(y0, 0)] + sc + [(y1, -.03), (y1, 0)]
    b.prism(poly, .004, m['cloth_end'], .001, m=Matrix.Translation((X0 - .028, 0, zs)) @ Matrix(((0, 1, 0, 0), (1, 0, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1))))
    return b.done(coll=c)


def door(c):
    """the glazed front: its frame, its dark band (the sliding doors' gear), two sliding leaves between two fixed panes"""
    m = mats()
    b = kit.Build('center_door', 3)
    f, x = m['frame'], X0
    bx = lambda y0, y1, z0, z1, d0=.10, d1=-.014, mt=f, bv=.004: b.box(x + d1, x + d0, y0, y1, z0, z1, mt, bv)
    bx(DY0 - .025, DY0 + .030, .12, DZ1 + .03, .16, -.008)
    bx(DY1 - .012, DY1 + .025, .12, DZ1 + .03, .010, -.008)
    for z0_, z1_ in ((.44, HZ0), (HZ1 + .01, DZ1 - .04)):                     # the far reveal, in the hall's plaster
        b.box(x + .011, x + .047, DY1 - .004, DY1 + .004, z0_, z1_, m['peach'], .001)
    bx(DY0 - .025, DY1 + .025, DZ1 - .035, DZ1 + .03, .16, -.020)
    bx(DY0 + .02, DY1 - .02, HZ0, HZ1, .16, -.050, mt=m['lintel'], bv=.008)
    bx(DY0 + .02, DY1 - .02, HZ0 + .018, HZ0 + .022, .0, -.052, m['joint'], 0)
    for y in (22.9, 23.9, 24.9):
        bx(y, y + .003, HZ0 + .02, HZ1 - .004, .0, -.052, m['joint'], 0)
    bx(24.0, 24.05, HZ0 + .05, HZ0 + .085, .0, -.066, m['dark'], .006)      # the door's eye
    bx(DY0 - .025, DY1 + .025, .10, .292, .30, -.020, m['plinth'], .008)    # the sill
    bx(DY0 + .03, DY1 - .03, .292, .300, .10, .012, m['steel'], .002)       # its track
    for y, w in ((BARS[0], .028), (BARS[2], .022)):
        bx(y - w, y + w, .30, DZ1 - .03, .028, -.004)
    gl = lambda y0, y1, z0, z1, d: b.box(x + d, x + d + .006, y0, y1, z0, z1, m['glass'], 0)
    for y0, y1 in ((DY0 + .03, BARS[0] - .03), (BARS[0] + .03, BARS[2] - .026), (BARS[2] + .026, DY1 - .03)):
        gl(y0, y1, HZ1, DZ1 - .035, .012)
        for z0, z1 in ((HZ1, HZ1 + .014), (DZ1 - .049, DZ1 - .035)):
            bx(y0, y1, z0, z1, .026, .004, m['frame_in'], .002)
    for y0, y1 in ((DY0 + .03, BARS[0] - .03), (BARS[2] + .026, DY1 - .03)):   # the fixed panes
        gl(y0, y1, .42, HZ0, .012)
        bx(y0, y1, .30, .425, .035, .004)
        bx(y0, y1, .425, .437, .024, .004, m['hem'], .002)
    for y0, y1, d in ((BARS[0] + .012, BARS[1], .010), (BARS[1], BARS[2] - .008, .010)):    # the leaves
        s, t = .020, .018
        lf = lambda a0, a1, z0, z1, mt=f, e=0, bv=.003: b.box(x + d - e, x + d + t + e, a0, a1, z0, z1, mt, bv)
        lf(y0, y0 + s, .305, HZ0 + .02), lf(y1 - s, y1, .305, HZ0 + .02)
        lf(y0 + s, y1 - s, HZ0 - .03, HZ0 + .02), lf(y0 + s, y1 - s, .305, .40)
        lf(y0 + s, y1 - s, .935, .965, m['frame'])
        b.box(x + d + .007, x + d + .011, y0 + s, y1 - s, .39, .94, m['red_wood'], .002, along=2)
        k = 4
        for i in range(k):                                                   # upright red-brown boards, in a frame of their own
            p = y0 + s + .03 + (y1 - y0 - 2 * s - .06) * i / k
            b.box(x + d + .002, x + d + .016, p + .002, p + (y1 - y0 - 2 * s - .06) / k - .002, .45, .885, m['red_wood'], .006, along=2)
        for z0, z1 in ((.40, .45), (.885, .935)):
            b.box(x + d + .0005, x + d + .0175, y0 + s, y1 - s, z0, z1, m['red_wood'], .004)
        for a0, a1 in ((y0 + s, y0 + s + .03), (y1 - s - .03, y1 - s)):
            b.box(x + d + .0005, x + d + .0175, a0, a1, .45, .885, m['red_wood'], .004, along=2)
        gl(y0 + s, y1 - s, .96, HZ0 - .025, d + .006)
        bx(y0 + s, y1 - s, .965, .975, .0275, .0105, m['hem'], .001)
    for y in (BARS[1] - .055, BARS[1] + .055):                               # flat pulls, both faces
        for xa, xb in ((x + .002, x + .011), (x + .027, x + .036)):
            b.box(xa, xb, y - .012, y + .012, 1.04, 1.40, m['steel'], .003)
            b.box(xa - .0005, xb + .0005, y - .005, y + .005, 1.08, 1.36, m['dark'], .001)
    ob = b.done(coll=c)
    return ob


def wall_lights(c):
    m = mats()
    b = kit.Build('center_lamps', 4)
    for i, y in enumerate(LAMPS):
        x, z = X0 - .088, 2.69
        b.box(X0 - .012, X0 + .002, y - .035, y + .035, z + .03, z + .16, m['black'], .004)
        b.box(x - .01, X0, y - .012, y + .012, z + .088, z + .112, m['black'], .003)
        prof = [(.078, -.004), (.086, 0), (.084, .008), (.046, .118), (.040, .128), (0, .131)]
        b.lathe(prof, m['black'], 28, m=Matrix.Translation((x, y, z)), sharp=30)
        g = kit.emissive('#f4dfca', 1.1, .15)
        b.lathe([(0, -.088), (.056, -.087), (.064, -.078), (.068, -.02), (.067, .004), (0, .006)], g, 28, m=Matrix.Translation((x, y, z)), sharp=40)
        b.light((x - .16, y, z - .13), (7, 1)[i], (1.0, .60, .18), .16, 'SPOT', to=(.21, 0, -1), spread=74)
        b.light((x - .30, y, z - .10), (23, 1.5)[i], (1.0, .56, .17), .16, 'SPOT', to=(.18, 0, -1), spread=56)
        b.light((x - .09, y, z - .20), (1.4, .4)[i], (1.0, .62, .22), .10)
        b.light((x - .05, y, z - .07), .35, (1.0, .62, .36), .06)
    # the letter box on the front's far end
    y0, y1, z0, z1, xo = 25.72, 26.00, 1.17, 1.73, X0 - .165
    b.box(xo, X0 + .002, y0, y1, z0, z1, m['box'], .012)
    b.box(xo - .008, xo, y0 + .02, y1 - .02, z0 + .05, z1 - .17, m['box'], .006)
    b.box(xo - .012, xo + .01, y0 + .04, y1 - .04, z1 - .115, z1 - .095, m['dark'], .002)
    b.box(xo - .020, xo, y0 + .03, y1 - .03, z1 - .092, z1 - .080, m['box'], .003)
    b.cyl((xo - .013, (y0 + y1) / 2, z0 + .12), .010, .008, m['steel'], axis='X', seg=14)
    b.box(xo - .01, X0, y0 - .006, y1 + .006, z1 - .004, z1 + .014, m['box'], .005)
    b.box(X0 - .15, X0 - .02, y0 - .0045, y0 + .01, z0 + .06, z1 - .06, m['box'], .004)
    return b.done(coll=c)


# ------------------------------------------------------------------------------------------------ the round sign
def enamel_mat(name, base, rim, glow, k, low=None):
    """vitreous enamel on a steel shell: a plain deep colour under a hard gloss, darker where it turns away; a little of its own light, so that it
    holds the painted tone at dusk. low: what the colour falls to underneath (given by 'sph'.z)"""
    base, rim, glow = kit.hexcol(base), kit.hexcol(rim), srgb(*glow)

    def make(g):
        face = g.n('ShaderNodeLayerWeight', {'Blend': .5}).outputs['Facing']
        z = g.sep(g.n('ShaderNodeAttribute', attribute_name='sph').outputs['Vector'])[2]
        c, e = base, glow
        if low:
            t = g.step(z, -.12, -.92)
            c, e = g.mix(t, base, kit.hexcol(low[0])), g.mix(t, glow, srgb(*low[1]))
        turn = g.step(face, .45, .97)                                       # the edge goes dark: an outline, not a halo
        c = g.mix(turn, c, rim)
        e = g.v('SCALE', e, g.m('MULTIPLY', k, g.step(face, .30, .95, 1.0, .10)))
        return g.n('ShaderNodeBsdfPrincipled', {'Base Color': c, 'Roughness': .34, 'Specular IOR Level': .06, 'Coat Weight': .45, 'Coat Roughness': .03,
                                                'Coat IOR': 1.35, 'Emission Color': e, 'Emission Strength': 1.0}).outputs[0]
    return node_mat(name, make, base, .15, 0, [v * k for v in glow])


def milk_glass(name):
    """opal glass: it takes its light from the lamp behind it, and a small gloss from outside"""
    def make(g):
        q = g.sep(g.n('ShaderNodeAttribute', attribute_name='sph').outputs['Vector'])[0]
        col = g.mix(g.step(q, .10, .95), (.95, .94, 1.0), (.12, .21, .62))       # flashed with blue towards its rim
        t = g.n('ShaderNodeBsdfTranslucent', {'Color': col}).outputs[0]
        d = g.n('ShaderNodeBsdfDiffuse', {'Color': col}).outputs[0]
        m1 = g.n('ShaderNodeMixShader', {0: .28, 1: t, 2: d}).outputs[0]
        gl = g.n('ShaderNodeBsdfGlossy', {'Color': (1, 1, 1), 'Roughness': .04}).outputs[0]
        return g.n('ShaderNodeMixShader', {0: g.m('MULTIPLY', g.n('ShaderNodeFresnel', {'IOR': 1.35}).outputs[0], .5), 1: m1, 2: gl}).outputs[0]
    return node_mat(name, make, (.8, .86, .95), .1, 0, [.55, .72, 1.1])


def sign(c):
    """two enamelled half shells on a navy core, a raised navy ring, an opal button with its lamp behind, an iron bracket"""
    m = mats()
    C, R = V((4.016, 22.60, 4.81)), .498
    look = ((V((0, 0, 1.41)) - C).normalized() + V((0, 0, .040))).normalized()
    zax = (V((0, 0, 1)) - look * look.z).normalized()
    M = Matrix((zax.cross(-look) * -1, -look, zax)).transposed().to_4x4()     # x right as one faces it, y away, z up
    M.translation = C
    red = enamel_mat('ball_red', '#a80c18', '#2a0614', (204, 36, 58), .68)
    low = enamel_mat('ball_low', '#d4cede', '#2c2c62', (182, 172, 204), .80, low=('#7a7ac0', (92, 98, 170)))
    navy = kit.surface('sign_navy', kit.hexcol('#44287c'), rough=.45, spec=.15, coat=.15, coat_rough=.08, bump=0, wear=0, grime=0, streaks=0, splash=0, vary=.04, tone=0)
    iron = kit.surface('sign_iron', kit.hexcol('#1c1b22'), rough=.55, spec=.35, bump=.5, wear=.5, wear_col=kit.hexcol('#4a4650'), grime=.4, streaks=0, splash=0, vary=.2, tone=.1)
    half, rr, lip = .084, .365, .016                                         # the groove's half height, the ring, the shells' rolled edge (of the radius)

    def shell(mt, sgn, name):
        prof = [(.935, half)] + [(math.sqrt(1 - (half + lip) ** 2) - lip + lip * math.sin(t), half + lip - lip * math.cos(t)) for t in np.linspace(0, math.pi / 2, 7)]
        a0 = math.asin(half + lip)
        prof += [(math.cos(a), math.sin(a)) for a in np.linspace(a0, math.pi / 2, 52)[1:-1]]
        n, P, A = 128, [], []
        for q, h in prof:
            for j in range(n):
                t = 2 * math.pi * j / n
                v = V((q * math.cos(t), q * math.sin(t), sgn * h))
                P.append(M @ (v * R)), A.append(v)
        P.append(M @ V((0, 0, sgn * R))), A.append((0, 0, sgn))
        F = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(len(prof) - 1) for j in range(n)]
        F += [((len(prof) - 1) * n + j, (len(prof) - 1) * n + (j + 1) % n, len(P) - 1) for j in range(n)]
        F = [f for f in F if not all(A[i][1] < 0 and math.hypot(A[i][0], A[i][2]) < .315 for i in f)]        # open behind the button
        return raw_mesh(name, P, [f if sgn > 0 else f[::-1] for f in F], mt, c, A)
    shells = [shell(red, 1, 'center_ball_red'), shell(low, -1, 'center_ball_low')]
    for o in shells:
        o.visible_diffuse = False                                            # (their own light stays on them: no stain of colour on the band)
    b = kit.Build('center_sign', 5)
    b.lathe([(R * .90, -R * (half + .03)), (R * .955, -R * half * .8), (R * .955, R * half * .8), (R * .90, R * (half + .03))], navy, 128, m=M, sharp=50, arc=(-71, 251))     # the core, seen in the groove
    F = M @ Matrix.Rotation(math.pi / 2, 4, 'X')                              # z towards the eye
    zf = lambda q: math.sqrt(max(0, R * R - q * q))
    r0, r1, zr = R * rr, R * .268, zf(R * rr)
    ring = [(r0 + .004, zr - .03), (r0 + .002, zr + .006)] + [(r0 - .008 + .010 * math.cos(t), zr + .018 + .010 * math.sin(t)) for t in np.linspace(0, math.pi / 2, 7)]
    ring += [(r1 + .010 - .008 * math.sin(t), zr + .020 + .008 * math.cos(t)) for t in np.linspace(0, math.pi / 2, 7)] + [(r1 + .002, zr - .075)]
    b.lathe(ring, navy, 96, m=F, sharp=60)
    b.lathe([(r1 + .002, zr - .075), (0, zr - .075)], kit.plaster('#5c7ed2', streaks=0, splash=0, grime=0), 64, m=F)          # the white cup behind the glass
    b.done(coll=c)
    dome = [(r1 * math.sin(t) / math.sin(.72), zr + .004 + .050 * (math.cos(t) - math.cos(.72)) / (1 - math.cos(.72))) for t in np.linspace(0, .72, 16)]
    n, P, A = 72, [F @ V((0, 0, dome[0][1]))], [(0, 0, 0)]
    for q, h in dome[1:]:
        for j in range(n):
            t = 2 * math.pi * j / n
            P.append(F @ V((q * math.cos(t), q * math.sin(t), h))), A.append((q / r1, 0, 0))
    Q = [(0, 1 + j, 1 + (j + 1) % n) for j in range(n)] + [(1 + i * n + j, 1 + (i + 1) * n + j, 1 + (i + 1) * n + (j + 1) % n, 1 + i * n + (j + 1) % n) for i in range(len(dome) - 2) for j in range(n)]
    raw_mesh('center_button', P, Q, milk_glass('opal'), c, A)
    ld = bpy.data.lights.new('center_button_lamp', 'POINT')                  # the button's own lamp, in its cup
    ld.energy, ld.color, ld.shadow_soft_size = .80, (.74, .78, 1.0), .030
    lo = bpy.data.objects.new('center_button_lamp', ld)
    lo.location = F @ V((0, 0, zr - .030))
    c.objects.link(lo)
    # a street lamp's share of light, for the sign alone: it models the shells and leaves one small sharp glint
    ld = bpy.data.lights.new('center_ball_key', 'POINT')
    ld.energy, ld.color, ld.shadow_soft_size = 46, (1.0, .93, .90), .035
    lo = bpy.data.objects.new('center_ball_key', ld)
    lo.location = C + M.to_3x3() @ V((.95, -.62, 1.35))
    c.objects.link(lo)
    rc = bpy.data.collections.new('center_ball_receivers')
    for o in shells:
        rc.objects.link(o)
    lo.light_linking.receiver_collection = rc
    # the bracket: an iron saddle and two straps under the ball, a square arm and a strut to a bolted plate, a long stay down the front
    b = kit.Build('center_bracket', 52)
    N = M.to_3x3()
    on = lambda az, el, k=1.0: M @ (V((math.cos(el) * math.sin(az), math.cos(el) * math.cos(az), math.sin(el))) * R * k)       # from the ball's back
    b.lathe([(R * .29, zf(R * .29) + .001), (R * .30, zf(R * .30) + .014), (R * .16, zf(R * .16) + .020), (.062, R + .026), (.055, R + .080), (0, R + .080)], iron, 64, m=M @ Matrix.Rotation(-math.pi / 2, 4, 'X'), sharp=35)
    Mn = np.array(M)
    for phi in (-math.pi / 2 - .62, -math.pi / 2 + .62, math.pi / 2):        # three flat arms out of the saddle, bent to the shells, each bolted at its foot
        out, side = np.array((math.cos(phi), 0, math.sin(phi))), np.array((-math.sin(phi), 0, math.cos(phi)))
        L = 1.02 if phi < 0 else .88
        def strap(u, v, out=out, side=side, L=L):
            t, k = .16 + u * L, R * 1.010
            w_ = (v - .5) * (.062 - .014 * u)
            p = (np.sin(t) * k)[None] * out[:, None, None] + (np.cos(t) * k)[None] * np.array((0, 1.0, 0))[:, None, None] + side[:, None, None] * w_
            return tuple((Mn[:3, :3] @ p.reshape(3, -1) + Mn[:3, 3:4]).reshape(3, *u.shape))
        b.sheet(strap, 30, 2, iron, .011)
        t = .16 + L - .07
        p = M @ (V(out * math.sin(t)) * R + V((0, math.cos(t) * R, 0))) * 1.0
        p = C + (p - C) * 1.018
        b.lathe([(.017, 0), (.017, .004), (.012, .005), (.012, .012), (0, .015)], m['steel'], 6, m=Matrix.Translation(p) @ (p - C).to_track_quat('Z', 'Y').to_matrix().to_4x4(), sharp=20)
    hub = M @ V((0, R + .07, 0))
    wall = V((X0 - .020, 23.80, 4.79))
    b.box(X0 - .034, X0 - .016, 23.57, 24.03, 4.605, 4.935, iron, .006)
    for y_ in (23.62, 23.98):
        for z_ in (4.66, 4.885):
            b.lathe([(.022, 0), (.022, .004), (.015, .005), (.015, .017), (.012, .020), (0, .020)], m['steel'], 6, m=Matrix.Translation((X0 - .034, y_, z_)) @ Matrix.Rotation(-math.pi / 2, 4, 'Y'), sharp=20)
    sq = lambda p, q, w: b.box(-w / 2, w / 2, 0, (q - p).length, -w / 2, w / 2, iron, .005, along=1, m=Matrix.Translation(p) @ (q - p).to_track_quat('Y', 'Z').to_matrix().to_4x4())
    sq(hub, wall + V((0, 0, .06)), .052)
    top = wall + V((0, 0, .06))
    sq(hub.lerp(top, .42), wall + V((0, .0, -.14)), .034)                     # the knee brace
    sq(hub + V((0, .02, 0)), V((X0 - .03, 25.02, 4.82)), .034)
    b.box(X0 - .032, X0 - .016, 24.92, 25.12, 4.70, 4.93, iron, .005)
    for z_ in (4.745, 4.885):
        b.lathe([(.018, 0), (.018, .004), (.013, .005), (.013, .015), (0, .018)], m['steel'], 6, m=Matrix.Translation((X0 - .032, 25.02, z_)) @ Matrix.Rotation(-math.pi / 2, 4, 'Y'), sharp=20)
    b.tube(kit.smooth_path([hub + V((.03, .0, .03)), hub + V((.12, .20, .07)), V((X0 - .10, 23.70, 4.93)), V((X0 - .03, 23.80, 4.945))], 8), .007, m['rub'], 8)
    return b.done(coll=c)


# ------------------------------------------------------------------------------------------------ the alley
def running_man(b, M, s, mt, d=.002):
    """the little man who runs out of a door: drawn here, `s` high"""
    def limb(p, q, w):
        p, q = V(p) * s, V(q) * s
        n = V((-(q - p).y, (q - p).x)).normalized() * w * s / 2
        b.prism([tuple(p + n), tuple(q + n), tuple(q - n), tuple(p - n)], d, mt, .0003, m=M)
    b.prism([(.13 * s * math.cos(t / 8 * math.pi) * .75 + .10 * s, .84 * s + .10 * s * math.sin(t / 8 * math.pi)) for t in range(16)], d, mt, .0003, m=M)
    for p, q, w in (((.02, .72), (-.06, .40), .20), ((.04, .68), (.24, .52), .09), ((.24, .52), (.36, .62), .08), ((-.02, .70), (-.24, .62), .09), ((-.24, .62), (-.30, .46), .08),
                    ((-.03, .42), (.18, .28), .12), ((.18, .28), (.14, .04), .10), ((-.08, .42), (-.20, .20), .12), ((-.20, .20), (-.42, .16), .10)):
        limb(p, q, w)


def alley(c):
    m = mats()
    b = kit.Build('center_alley', 6)
    x0, z0, x1, z1 = SDOOR
    y = YN
    for p, q in ((x0, x0 + .045), (x1 - .045, x1)):                          # the service door, its frame, its step
        b.box(p, q, y - .016, y + .15, z0, z1, m['sframe'], .004)
    b.box(x0, x1, y - .018, y + .15, z1 - .05, z1, m['sframe'], .004)
    b.box(x0 - .02, x1 + .02, y - .030, y + .02, z1 - .002, z1 + .016, m['sframe'], .003)
    a, e = x0 + .048, x1 - .048
    b.box(a, e, y + .020, y + .062, z0 + .008, z1 - .053, m['sdoor'], .003)
    for p, q, r, s in ((a + .09, e - .09, 1.48, z1 - .16), (a + .09, e - .09, z0 + .12, 1.20)):       # its two pressed panels
        b.box(p, q, y + .017, y + .03, r, s, m['sdoor'], .003)
        b.box(p + .035, q - .035, y + .015, y + .03, r + .035, s - .035, m['sdoor'], .002)
    hx = a + .05                                                             # the handle and its plate (column 932, row 618)
    b.box(hx - .020, hx + .020, y + .014, y + .022, 1.27, 1.42, m['sframe'], .003)
    b.tube(kit.smooth_path([(hx, y + .02, 1.355), (hx, y - .030, 1.355), (hx + .03, y - .034, 1.355), (hx + .115, y - .030, 1.35)], 5), .008, m['steel'], 10)
    for z in (.62, 1.95):
        b.cyl((e + .002, y + .012, z), .008, .09, m['dsteel'], seg=10)
    b.box(x0 - .034, x1 + .06, y - .22, y + .10, .10, z0, m['step'], .012, .003)
    b.box(x0 - .03, x1 + .05, y - .225, y - .205, z0 - .03, z0 + .003, m['galv'], .003)
    # the emergency light
    ex0, ex1, ez0, ez1 = 5.195, 5.665, 2.268, 2.392
    b.box(ex0 - .012, ex1 + .012, y - .050, y + .002, ez0 - .012, ez1 + .012, m['dsteel'], .005)
    gr = halo_mat('exit', (0, .46, .115), (0, .46, .115), 1.0, spec=0)        # (the greenest that the view transform can show near the painted one)
    b.box(ex0, ex1, y - .058, y - .046, ez0, ez1, gr, .003)
    w = halo_mat('exit_man', (150, 226, 196), (150, 226, 196), 1.0, spec=0)
    M = Matrix.Translation((5.375, y - .058, ez0 + .012))
    running_man(b, M, .100, w)
    b.prism([(5.52, ez0 + .05), (5.58, ez0 + .05), (5.58, ez0 + .028), (5.632, ez0 + .062), (5.58, ez0 + .096), (5.58, ez0 + .074), (5.52, ez0 + .074)], .002, w, .0003, m=Matrix.Translation((0, y - .058, 0)))
    b.light((5.43, y - .16, 2.33), 3.0, (.05, 1.0, .50), .12)
    b.light((5.43, y - .55, 2.25), 1.8, (.05, 1.0, .52), .25)
    b.light((5.43, y - .22, 2.24), 9, (.05, 1.0, .46), .05, 'SPOT', to=(0, .07, -1), spread=64)
    b.light((5.43, y - .34, 2.2), 26, (.05, 1.0, .46), .05, 'SPOT', to=(0, -.16, -1), spread=58)
    b.light((5.43, y - .10, 2.20), 3.0, (.05, 1.0, .46), .10, 'SPOT', to=(0, .22, -1), spread=150)
    ob = b.done(coll=c)
    for x0, z0, x1, z1 in SWIN:                                              # what the blinds let out
        b2 = kit.Build('center_spill', 18)
        b2.cyl((0, .1, 0), .002, .002, m['dark'], seg=4)
        b2.light((0, -.05, .25), 9, (1.0, .52, .24), (x1 - x0 - .2, .3), 'AREA', to=(0, -1, -.9), spread=140)
        b2.done(((x0 + x1) / 2, y, z0), '-Y', c)
    s = dict(coll=c, face='-Y')
    for x0, z0, x1, z1 in SWIN:                                              # further in, where the next house hides it
        kit.window(x1 - x0, z1 - z0, 3 if x1 - x0 > 1.2 else 2, 1, frame=m['dsteel'], glass_mat=m['glass'], at=((x0 + x1) / 2, y, z0), hood=True, **s)
        bl, k_ = kit.Build('center_blind', 9), int((z1 - z0 - .12) / .036)
        for i in range(k_):
            zz = z1 - .09 - i * .036
            bl.box(x0 + .05, x1 - .05, -.014, .014, -.0008, .0008, kit.painted_metal('#cfc2b0', streaks=0, splash=0), .0004, m=Matrix.Translation((0, y + .165, zz)) @ Matrix.Rotation(-.62 if i < k_ * .8 else -.2, 4, 'X'))
        for x in (x0 + .18, (x0 + x1) / 2, x1 - .18):
            bl.box(x - .008, x + .008, y + .149, y + .151, z0 + .06, z1 - .06, m['cush2'], 0)
        bl.box(x0 + .045, x1 - .045, y + .145, y + .185, z1 - .085, z1 - .05, m['white'], .004)
        bl.done(coll=c)
    kit.ac_unit(colour=m['ac'], at=(9.35, y, 2.30), seed=3, **s)
    g = kit.Build('center_ladder', 19)                                       # a caged ladder to the roof, far down the alley
    lx, ly = 11.95, y - .20
    for q in (-.21, .21):
        g.tube(kit.bend_path([(lx + q, ly, .62), (lx + q, ly, 6.05), (lx + q, ly + .62, 6.05), (lx + q, ly + .62, ZT + .01)], .12), .020, m['galv'], 12)
        for z in (.9, 2.1, 3.3, 4.15):
            g.box(lx + q - .018, lx + q + .018, ly, y, z, z + .035, m['galv'], .003)
            g.box(lx + q - .05, lx + q + .05, y - .008, y + .001, z - .035, z + .07, m['galv'], .003)
    for i in range(16):
        g.tube([(lx - .21, ly, .80 + i * .30), (lx + .21, ly, .80 + i * .30)], .0125, m['galv'], 10)
    for z in (2.55, 3.35, 4.15, 4.95, 5.75):
        g.tube([(lx + .36 * math.cos(t), ly - .30 - .36 * math.sin(t) if 0 < t < math.pi else ly, z) for t in np.linspace(0, math.pi, 17)] , .011, m['galv'], 8)
        for q in (-1, 1):
            g.tube([(lx + q * .36, ly - .30, z), (lx + q * .21, ly, z)], .011, m['galv'], 8)
    for t in np.linspace(.15, math.pi - .15, 5):
        g.tube([(lx + .36 * math.cos(t), ly - .30 - .36 * math.sin(t), 2.50), (lx + .36 * math.cos(t), ly - .30 - .36 * math.sin(t), 5.80)], .009, m['galv'], 8)
    g.done(coll=c)
    kit.electric_meter(conduit=2.02, at=(6.35, y - .002, 1.72), **s)
    kit.electric_meter(conduit=2.02, at=(6.62, y - .002, 1.72), seed=2, **s)
    kit.vent(.3, .3, at=(9.3, y - .002, 3.45), **s)
    kit.vent(.2, .2, 'hood', at=(11.25, y - .002, 3.3), **s)
    downpipe(c, 9.90, y, '-Y')
    kit.pipes([[(-.5, -.04, 3.9), (4.3, -.04, 3.9), (4.3, -.04, 2.9)], [(2.25, -.04, 3.9), (2.25, -.04, 2.9)]], r=.014, at=(7.0 - .2, y, 0), **s)
    return ob


# ------------------------------------------------------------------------------------------------ the ground
def ground(c):
    m = mats()
    b = kit.Build('center_ground', 7)
    def paver(x0, x1, y0, y1):
        for r in rects(x0, x1, y0, y1, [(X0 + .02, YN - .0, XB - .02, YF + .0)]):
            a0, a1, q0, q1 = r
            if min(a1 - a0, q1 - q0) < .03:
                continue
            b.box(a0 + .005, a1 - .005, q0 + .005, q1 - .005, -.055, b.r.uniform(-.002, .002), m['pave'], .006, .001, 1)
            v = b.V[-1]
            v[:, 2] += [ramp(px, py) for px, py in v[:, :2]]
    w, l = .20, .46
    for i in range(int((XB + 1.4 - 3.42) / w) + 1):
        x0 = 3.42 + i * w
        for j in range(-1, int((27.2 - 18.3) / l) + 1):
            y0 = 18.3 + (j + (i % 3) / 3) * l
            p, q = max(18.3, y0), min(27.2, y0 + l)
            if q - p > .03:
                paver(x0, min(x0 + w, XB + 1.4), p, q)
    for x0, x1, y0, y1 in ((3.42, X0, 18.3, 27.2), (X0, XB + 1.4, 18.3, YN), (X0, XB + 1.4, YF, 27.2), (XB, XB + 1.4, YN, YF)):
        b.box(x0, x1, y0, y1, .0, .10, m['pave_bed'], 0)
    rn, PT, FT = np.random.default_rng(8), [], []                            # fallen petals, more of them along the walls and in the gutter
    for i in range(900):
        x_, y_ = rn.uniform(3.45, XB + 1.3), rn.uniform(18.4, 27.1)
        if i % 2:
            x_, y_ = ((X0 - abs(rn.normal(0, .18)) - .05, rn.uniform(20, 27)), (rn.uniform(5.95, XB), YN - abs(rn.normal(0, .2)) - .05), (rn.uniform(X0, XB), YF + abs(rn.normal(0, .2)) + .05))[i // 2 % 3]
        if X0 - .04 < x_ < XB + .04 and YN - .04 < y_ < YF + .04:
            continue
        a_, q_, k_ = rn.random() * 6.3, rn.uniform(.010, .017), len(PT)
        for dx, dy in ((-1, 0), (-.2, .62), (.9, .35), (.9, -.35), (-.2, -.62)):
            PT.append((x_ + q_ * (dx * math.cos(a_) - dy * math.sin(a_)), y_ + q_ * (dx * math.sin(a_) + dy * math.cos(a_)), ramp(x_, y_) + .006 + rn.uniform(0, .005)))
        FT.append(tuple(range(k_, k_ + 5))[::-1])
    raw_mesh('center_petals_ground', PT, FT, kit.fabric('#c87c8c', thin=.3, grime=0), c, smooth=False)
    for i in range(7):                                                       # a drain in the alley
        b.box(7.9 + i * .05, 7.93 + i * .05, 19.6, 19.95, .146, .156, m['galv'], .002)
    return b.done(coll=c)


# ------------------------------------------------------------------------------------------------ inside
def screen(c):
    """screen_center: a lit picture of ours, as painted (blue, a white panel at its left, a pale foot); the site plugs its own"""
    h, w = 72, 96
    a = np.ones((h, w, 3)) * (150, 200, 232)
    a[:] = a * (1.02 - .10 * np.linspace(0, 1, h)[:, None, None])
    a[8:52, 6:44] = (222, 232, 240)
    a[16:20, 12:34] = (70, 84, 150)
    a[26:29, 12:38] = a[34:37, 12:30] = (150, 170, 205)
    a[10:50, 52:90] = (138, 196, 232)
    yy, xx = np.mgrid[0:h, 0:w]
    a[(yy - 30) ** 2 + (xx - 71) ** 2 < 130] = (206, 230, 240)
    a[58:68, 4:92] = (214, 230, 240)
    px = np.ones((h, w, 4), np.float32)
    u, ix = np.unique(a.round().reshape(-1, 3), axis=0, return_inverse=True)
    px[..., :3] = np.array([srgb(*q) for q in u], np.float32)[ix.ravel()].reshape(h, w, 3)[::-1]
    im = bpy.data.images.new('screen_center', w, h, float_buffer=True)
    im.colorspace_settings.name = 'Non-Color'
    im.pixels.foreach_set(px.ravel())
    im.pack()
    by = bpy.data.images.new('center_screen_byte', w, h)                      # (the same for the web version)
    px[..., :3] = np.clip(a / 255, 0, 1)[::-1]
    by.pixels.foreach_set(px.ravel())
    by.pack()

    def make(g):
        t = g.n('ShaderNodeTexImage', {'Vector': g.n('ShaderNodeTexCoord').outputs['UV']})
        t.image = im
        return g.n('ShaderNodeBsdfPrincipled', {'Base Color': (.02, .02, .03), 'Roughness': .2, 'Emission Color': t.outputs[0], 'Emission Strength': 1.15}).outputs[0]
    mt = node_mat('screen', make, (.3, .5, .6), .2, 0, [.5, .9, 1.2])
    x0, x1, z0, z1, y = 4.690, 5.008, 1.545, 1.775, 25.335
    return raw_mesh('screen_center', [(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)], [(0, 1, 2, 3)], mt, c, uv=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)


def sheet_picture(name, a, emit=0.0):
    """a drawn sheet of ours (an array of 0..255 colours) as a material read by UV"""
    h, w = a.shape[:2]
    px = np.ones((h, w, 4), np.float32)
    px[..., :3] = (a / 255)[::-1]
    im = bpy.data.images.new('center_' + name, w, h)
    im.pixels.foreach_set(px.ravel())
    im.pack()

    def make(g):
        t = g.n('ShaderNodeTexImage', {'Vector': g.n('ShaderNodeTexCoord').outputs['UV']})
        t.image = im
        return g.n('ShaderNodeBsdfPrincipled', {'Base Color': t.outputs[0], 'Roughness': .55}).outputs[0]
    return node_mat(name, make, tuple((a.reshape(-1, 3).mean(0) / 255) ** 2.2), .5)


def posters():
    """four drawings of ours: a hill at dusk, a leaf, a first-aid sheet, a small card"""
    y, x = np.mgrid[0:96, 0:68]
    hill = np.zeros((96, 68, 3))
    hill[:] = np.array((236, 120, 84)) + (np.array((250, 196, 130)) - np.array((236, 120, 84))) * (y / 96)[..., None]
    hill[(x - 44) ** 2 + (y - 40) ** 2 < 150] = (255, 238, 190)
    hill[y > 62 + 9 * np.sin(x / 11)] = (150, 54, 64)
    hill[y > 76 + 6 * np.sin(x / 7 + 2)] = (84, 32, 52)
    leaf = np.ones((96, 68, 3)) * (238, 222, 196)
    for k in range(5):
        cx, cy, s = 34 + (-1) ** k * 11, 80 - k * 13, 12 - k
        leaf[((x - cx) * .55 + (y - cy) * .9) ** 2 + ((x - cx) * 1.5 - (y - cy) * .5) ** 2 * .9 < s * s * .7] = ((96, 130, 84), (120, 150, 92))[k % 2]
    leaf[(abs(x - 34) < 1) & (y > 16) & (y < 88)] = (88, 92, 66)
    leaf[6:12, 10:58] = (176, 60, 54)
    aid = np.ones((96, 68, 3)) * (232, 214, 204)
    aid[:20] = (190, 48, 52)
    aid[6:9, 8:48] = aid[12:14, 8:36] = (246, 226, 212)
    aid[30:58, 29:39] = aid[39:49, 20:48] = (206, 60, 60)
    for r in range(64, 90, 5):
        aid[r:r + 2, 9:58 - (r * 7) % 17] = (140, 116, 120)
    card = np.ones((40, 28, 3)) * (226, 222, 214)
    card[3:11, 4:24] = (214, 180, 70)
    card[15:29, 10:19] = (52, 50, 58)
    card[18:22, 12:17] = (120, 176, 130)
    card[32:34, 5:23] = (150, 146, 146)
    y, x = np.mgrid[0:104, 0:160]                                            # a walkers' map: water, woods, paths, three marks
    ch = np.ones((104, 160, 3)) * (206, 214, 168)
    ch[(y > 60 + 14 * np.sin(x / 19)) & (x < 90 + 9 * np.sin(y / 9))] = (122, 176, 198)
    ch[((x - 118) / 30) ** 2 + ((y - 30) / 20) ** 2 < 1 + .25 * np.sin(x / 3) * np.cos(y / 4)] = (122, 158, 100)
    ch[((x - 36) / 22) ** 2 + ((y - 26) / 15) ** 2 < 1 + .25 * np.sin(x / 3 + 1)] = (140, 168, 108)
    ch[abs(y - 48 - 10 * np.sin(x / 23 + 1)) < 1.6] = ch[abs(x - 84 - 12 * np.sin(y / 15)) < 1.4] = (236, 222, 190)
    for cx, cy in ((84, 46), (128, 62), (40, 50)):
        ch[(x - cx) ** 2 + (y - cy) ** 2 < 22] = (196, 52, 48)
        ch[(x - cx) ** 2 + (y - cy) ** 2 < 4] = (246, 240, 226)
    ch[(x < 4) | (x > 155) | (y < 4) | (y > 99)] = (240, 232, 214)
    return {k: sheet_picture(k, v) for k, v in dict(hill=hill, leafy=leaf, aid=aid, card=card, chart=ch).items()}


# ------------------------------------------------------------------------------------------------ printed things
# (letters of 3 x 5 dots, rows as octal digits)
GLYPH = {k: [int(x) for x in v] for k, v in dict(A='25755', B='65656', C='34443', D='65556', E='74647', F='74644', G='34553', H='55755', I='72227', J='11152', K='55655', L='44447', M='57755', N='65555',
         O='25552', P='65644', Q='25573', R='65655', S='34216', T='72222', U='55557', V='55552', W='55775', X='55255', Y='55222', Z='71247').items()}
GLYPH.update({k: [int(x) for x in v] for k, v in {'0': '75557', '1': '26227', '2': '61247', '3': '61216', '4': '55711', '5': '74616', '6': '34757', '7': '71222', '8': '75757', '9': '75716', '.': '00002', '-': '00700', ':': '02020', '+': '02720'}.items()})


class Prints:
    """one sheet of small drawings of ours (labels, notices, papers, screens), and the quads that carry them"""
    N, CELL = 8, 128

    def __init__(s):
        s.img, s.at, s.P, s.F, s.UV = np.ones((s.N * s.CELL, s.N * s.CELL, 3)) * 200, {}, [], [], []
        s.draw()

    def new(s, name, w, h, bg):
        i = len(s.at)
        y, x = (i // s.N) * s.CELL, (i % s.N) * s.CELL
        a = s.img[y:y + h, x:x + w]
        a[:] = bg
        s.at[name] = (x, y, w, h)
        return a

    @staticmethod
    def word(a, t, x, y, k, col, centre=True):
        L = len(t) * 4 * k - k
        x = int(x - L / 2) if centre else x
        for c in t:
            for j, row in enumerate(GLYPH.get(c, [0] * 5)):
                for i in range(3):
                    if row >> (2 - i) & 1:
                        a[y + j * k:y + (j + 1) * k, x + i * k:x + (i + 1) * k] = col
            x += 4 * k

    def lines(s, a, x0, x1, y0, y1, col, step=5, k=2, seed=0):
        q = np.random.default_rng(seed)
        for y in range(y0, y1, step):
            a[y:y + k, x0:int(x1 - q.uniform(0, .45) * (x1 - x0))] = col

    def draw(s):
        W = s.word
        pal = [('TEA', '#4a7a5a', '#efe6d0'), ('MINT', '#5aa08a', '#f2efe0'), ('HONEY', '#e0a03c', '#5a3018'), ('BERRY', '#b03a5a', '#f6e2d8'), ('OATS', '#d8c49a', '#6a4426'), ('SALVE', '#e8e2d6', '#b8382e'),
               ('GAUZE', '#f0ece4', '#3a7a98'), ('SOAP', '#9ac0c8', '#2e4a66'), ('COCOA', '#6a3a26', '#f0d8b0'), ('BROTH', '#c8582e', '#f8e6c8'), ('RICE', '#f2eee2', '#4a6a3a'), ('PLUM', '#6a4a80', '#f0e0e8'),
               ('CEDAR', '#8a5a34', '#f0e2c4'), ('SALT', '#3a5a88', '#f0f0ea'), ('SEEDS', '#7a9a4a', '#f6f0d8'), ('TONIC', '#2e6a70', '#f0e6c0')]
        rgb = lambda h: np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], float)
        yy, xx = np.mgrid[0:96, 0:72]
        for i, (n, bg, ink) in enumerate(pal):
            b_, c = rgb(bg), rgb(ink)
            a = s.new('label%d' % i, 72, 96, b_)
            k = i % 4
            if k == 0:                                                      # a disc with a sprig
                a[(xx - 36) ** 2 + (yy - 40) ** 2 < 500] = c
                for q in range(4):
                    a[((xx - 36 - (-1) ** q * 8) / 9) ** 2 + ((yy - 28 - q * 8) / 5) ** 2 < 1] = b_ * .8
                a[24:60, 35:37] = b_ * .8
            elif k == 1:                                                    # slanting bands
                a[((xx + yy) // 9 % 2 == 0) & (yy > 14) & (yy < 58)] = c
                a[30:46, 14:58] = b_
            elif k == 2:                                                    # a hill and a sun
                a[12:60, 8:64] = b_ * .5 + 127 * .5
                a[(xx - 48) ** 2 + (yy - 28) ** 2 < 70] = c
                a[(yy > 44 + 7 * np.sin(xx / 9)) & (yy < 60) & (xx > 7) & (xx < 64)] = c
            else:                                                           # petals
                for q in range(6):
                    t = q * math.pi / 3
                    a[(xx - 36 - 14 * math.cos(t)) ** 2 + (yy - 36 - 14 * math.sin(t)) ** 2 < 75] = c
                a[(xx - 36) ** 2 + (yy - 36) ** 2 < 50] = b_ * .6
            W(a, n, 36, 66, 3, c)
            s.lines(a, 14, 58, 86, 94, c * .6 + b_ * .4, 4, 1, i)
            a[:4] = a[-3:] = c
        ink, red = (52, 48, 58), (184, 52, 46)
        for i, (t, t2, bg) in enumerate((('OPEN', '9-20', '#efe8da'), ('WASH', 'HANDS', '#c8dcdc'), ('LOST', 'CAT', '#f2e2b8'), ('REST', 'HERE', '#dce4c8'), ('RAIN', 'TODAY', '#c8d0e0'), ('FAIR', 'JUNE 9', '#f0d0c0'))):
            a = s.new('note%d' % i, 84, 116, rgb(bg))
            W(a, t, 42, 8, 5, red if i % 2 else ink), W(a, t2, 42, 38, 3, ink)
            if i == 2:
                y2, x2 = np.mgrid[0:116, 0:84]
                a[((x2 - 42) / 17) ** 2 + ((y2 - 76) / 13) ** 2 < 1] = (70, 62, 70)
                for q in (30, 46):
                    a[(y2 > 56) & (y2 < 68) & (abs(x2 - q - 4) < (y2 - 54) * .5)] = (70, 62, 70)
                a[72:76, 34:38] = a[72:76, 47:51] = (232, 196, 90)
                s.lines(a, 10, 76, 98, 112, ink, 6, 2, i)
            else:
                s.lines(a, 10, 76, 60, 110, (110, 104, 112), 7, 2, i)
        for i, (bg, c1, c2) in enumerate((('#a8402e', '#e8a070', '#5a1e1c'), ('#c86a48', '#7a2a24', '#f0c090'), ('#8a3830', '#d87a54', '#f2d0a8'))):
            a = s.new('red%d' % i, 84, 116, rgb(bg)); y2, x2 = np.mgrid[0:116, 0:84]
            a[((x2 - 42) ** 2 + (y2 - 44) ** 2 < 620) & ((x2 + y2 * (i - 1)) // 7 % 2 == 0)] = rgb(c1); a[(y2 > 78 + 6 * np.sin(x2 / (6 + 3 * i)))] = rgb(c2); W(a, ('SPRING', 'WALK', 'TRAIL')[i], 42, 8, 3, rgb('#f6e0c0'))
        for i, (bg, c1, c2) in enumerate((('#dc8060', '#9a3026', '#f2b48c'), ('#e0906c', '#b8402e', '#6a241e'), ('#d47456', '#f4c8a0', '#8c2a24'))):
            a = s.new('sal%d' % i, 84, 116, rgb(bg)); y2, x2 = np.mgrid[0:116, 0:84]
            a[np.sin(x2 / 9.0 + y2 / 14.0 + i) + np.sin(y2 / 8.0 - x2 / 17.0 + 2 * i) > .30] = rgb(c1)
            a[((x2 - 30 - 12 * i) ** 2 + (y2 - 36) ** 2 < 210)] = rgb(c2); a[y2 > 92] = rgb(c1) * .8; s.lines(a, 10, 74, 96, 112, rgb(c2), 6, 2, i)
        y2, x2 = np.mgrid[0:128, 0:104]                                      # the mural behind the stand: branches and leaves, red and brown on salmon
        a = s.new('mural', 104, 128, rgb('#d06848')); a[:] = a * (1.06 - .22 * (y2 / 128))[..., None]
        q = np.random.default_rng(12)
        for i in range(7):
            x_, y_, t_ = q.uniform(0, 104), 128.0, q.uniform(-1.9, -1.2)
            for k in range(150):
                x_ += math.cos(t_); y_ += math.sin(t_); t_ += q.normal(0, .09)
                w_ = 2.6 * (1 - k / 170)
                if 0 <= x_ < 104 and 0 <= y_ < 128: a[max(0, int(y_ - w_)):int(y_ + w_) + 1, max(0, int(x_ - w_)):int(x_ + w_) + 1] = rgb('#6a2420')
                if k > 30 and q.random() < .16:
                    cx, cy, r_ = x_ + q.normal(0, 7), y_ + q.normal(0, 7), q.uniform(2.5, 5.5)
                    a[((x2 - cx) * 1.0) ** 2 + ((y2 - cy) * 1.4) ** 2 < r_ * r_] = rgb(('#a8342a', '#8a2a24', '#f0a880', '#b84830')[q.integers(0, 4)])
        a = s.new('frieze', 120, 60, rgb('#d8704e')); y3, x3 = np.mgrid[0:60, 0:120]
        a[((x3 + y3 * .8) // 11) % 3 == 0] = rgb('#e89874'); a[((x3 + y3 * .8) // 11) % 7 == 2] = rgb('#a8402e'); a[:4] = a[-4:] = rgb('#7a2a22')
        a = s.new('menu', 124, 70, (44, 40, 46)); a[:3] = a[-3:] = a[:, :3] = a[:, -3:] = (150, 104, 62)
        for i, (t, n) in enumerate((('CARE', '0'), ('REST', '0'), ('TEA', '120'), ('SOUP', '300'))):
            W(a, t, 30, 10 + i * 14, 2, (240, 226, 200), False); W(a, n, 98, 10 + i * 14, 2, (236, 170, 80), False); a[10 + i * 14:20 + i * 14, 14:24] = rgb(('#c8402e', '#5a88a0', '#7aa060', '#d8a04a')[i])
        a = s.new('menu2', 124, 70, (44, 40, 46)); a[:3] = a[-3:] = a[:, :3] = a[:, -3:] = (150, 104, 62); W(a, 'TODAY', 62, 8, 3, (236, 170, 80)); W(a, 'PLUM BROTH', 62, 30, 2, (240, 226, 200)); W(a, 'AND RICE', 62, 43, 2, (240, 226, 200)); W(a, '240', 62, 56, 2, (232, 110, 84))
        a = s.new('calendar', 100, 124, (240, 236, 226))
        a[:34] = (184, 62, 52); W(a, 'JUNE', 50, 8, 5, (246, 238, 222))
        for d in range(30):
            W(a, str(d + 1), 10 + (d % 7) * 13 + 2, 42 + (d // 7) * 16, 1 if False else 2 if d < 9 else 1, red if d % 7 == 6 else ink)
        a = s.new('paper', 88, 124, (236, 232, 222)); W(a, 'NEWS', 44, 6, 5, ink); a[36:38, 6:82] = ink; s.lines(a, 6, 42, 44, 118, (120, 116, 122), 5, 2, 3); a[44:74, 48:82] = (150, 146, 156); s.lines(a, 48, 82, 80, 118, (120, 116, 122), 5, 2, 4)
        a = s.new('form', 88, 124, (240, 238, 230)); W(a, 'VISIT', 30, 8, 3, red); a[30:31, 8:80] = ink
        for q in range(6): s.lines(a, 8, 34, 38 + q * 14, 40 + q * 14, ink, 5, 2, q); a[44 + q * 14, 40:80] = (150, 150, 158); a[36 + q * 14:43 + q * 14, 72:79] = (176, 180, 190)
        a = s.new('tag', 40, 24, (244, 238, 220)); W(a, '120', 20, 7, 2, red)
        for i, t in enumerate(('UP', 'DRY', 'NO 7')):                          # what is printed on cartons
            a = s.new('carton%d' % i, 84, 84, (168, 124, 82)); W(a, t, 42, 58, 4, (74, 44, 30))
            y2, x2 = np.mgrid[0:84, 0:84]
            if i == 0:
                for q in (26, 58): a[(y2 > 10) & (y2 < 28) & (abs(x2 - q) < (y2 - 9) * .7)] = a[(y2 >= 28) & (y2 < 48) & (abs(x2 - q) < 5)] = (74, 44, 30)
            elif i == 1: a[((x2 - 42) ** 2 + (y2 - 32) ** 2 < 420) & (y2 < 32)] = a[30:50, 40:44] = (74, 44, 30)
            else: a[12:48, 14:70] = (222, 208, 180); s.lines(a, 20, 62, 18, 44, (74, 44, 30), 6, 2, 9)
        a = s.new('machine', 124, 88, (30, 66, 84))                           # the machine's screen
        for q in range(6):
            x_, y_ = 20 + (q % 3) * 30, 24 + (q // 3) * 30
            y2, x2 = np.mgrid[0:88, 0:124]
            d = (x2 - x_) ** 2 + (y2 - y_) ** 2
            a[(d < 120) & (y2 < y_)] = (226, 84, 74); a[(d < 120) & (y2 >= y_)] = (232, 232, 226); a[(d < 120) & (abs(y2 - y_) < 2)] = (30, 40, 54); a[d < 12] = (250, 250, 244)
        for q in range(5): a[12 + q * 13:18 + q * 13, 100:100 + (20, 14, 18, 9, 20)[q]] = (120, 214, 170) if q != 3 else (236, 170, 80)
        W(a, 'READY', 50, 74, 2, (200, 236, 236))
        a = s.new('office', 124, 76, (206, 214, 222)); a[:10] = (70, 96, 130); a[14:72, 4:34] = (232, 236, 240); s.lines(a, 8, 30, 18, 68, (120, 140, 168), 6, 2, 5)
        for q in range(5): a[22 + q * 9:28 + q * 9, 40:118] = (238, 240, 242); a[23 + q * 9:27 + q * 9, 42:50] = ((208, 84, 70), (90, 150, 120))[q % 2]; a[24 + q * 9:26 + q * 9, 54:100 - q * 6] = (130, 140, 156)
        a = s.new('boat', 124, 88, (232, 190, 150)); y2, x2 = np.mgrid[0:88, 0:124]
        a[y2 > 50] = (74, 110, 134); a[(y2 > 50) & ((y2 + (x2 // 9) % 3) % 7 == 0)] = (120, 156, 170); a[(x2 - 92) ** 2 + (y2 - 30) ** 2 < 90] = (250, 228, 176)
        a[(y2 > 16) & (y2 < 50) & (x2 > 46) & (x2 < 46 + (y2 - 14) * .8)] = (244, 236, 222); a[(y2 > 50) & (y2 < 60) & (x2 > 34 + (y2 - 50)) & (x2 < 82 - (y2 - 50))] = (140, 52, 46)

    def quad(s, name, o, u, v):
        """the drawing `name` on the parallelogram o (bottom left as read), u (to the right), v (up)"""
        o, u, v = V(o), V(u), V(v)
        k = len(s.P)
        s.P += [o, o + u, o + u + v, o + v]
        s.F.append((k, k + 1, k + 2, k + 3))
        s.UV += s.uv(name, ((0, 0), (1, 0), (1, 1), (0, 1)))

    def uv(s, name, q):
        x, y, w, h = s.at[name]
        n = s.N * s.CELL
        return [((x + .5 + a * (w - 1)) / n, 1 - (y + h - .5 - b * (h - 1)) / n) for a, b in q]

    def wrap(s, name, c, rad, z0, z1, facing, span=2.1, n=8):
        """round a jar, its middle turned to `facing` (degrees)"""
        k, f = len(s.P), math.radians(facing)
        for i in range(n + 1):
            t = f + span * (i / n - .5)
            s.P += [V((c[0] + rad * math.cos(t), c[1] + rad * math.sin(t), z)) for z in (z0, z1)]
        for i in range(n):
            s.F.append((k + 2 * i, k + 2 * i + 2, k + 2 * i + 3, k + 2 * i + 1))
            s.UV += s.uv(name, ((i / n, 0), ((i + 1) / n, 0), ((i + 1) / n, 1), (i / n, 1)))

    def done(s, c):
        mt = sheet_picture('prints', s.img)
        o = raw_mesh('center_prints', s.P, s.F, mt, c, uv=s.UV, smooth=False)
        n = s.N * s.CELL
        return o


def stock(b, pr, q, axis, a0, a1, wall, z, out, hmax):
    """a shelf kept full: packets, jars and bottles two deep, each with its own label, price tags on the edge. axis 'x' or 'y' is where
    the shelf runs, from a0 to a1, its back at `wall`, facing `out`"""
    face = {('x', 1): 90, ('x', -1): -90, ('y', 1): 0, ('y', -1): 180}[(axis, out)]
    at = lambda a, d: (a, wall + out * d) if axis == 'x' else (wall + out * d, a)
    flip = (axis == 'x' and out > 0) or (axis == 'y' and out < 0)
    a = a0 + .015
    last = 0
    while a < a1 - .06:
        i = q.randrange(16)
        kind, h = q.random(), q.uniform(.55, .95) * hmax
        pal = ('#4a7a5a', '#5aa08a', '#e0a03c', '#b03a5a', '#d8c49a', '#e8e2d6', '#f0ece4', '#9ac0c8', '#6a3a26', '#c8582e', '#f2eee2', '#6a4a80', '#8a5a34', '#3a5a88', '#7a9a4a', '#2e6a70')
        w = q.uniform(.055, .095)
        run = q.choice((1, 2, 2, 3))
        for _ in range(run):
            if a + w > a1 - .01:
                break
            j = q.uniform(-.006, .006)
            if kind < .5:
                for d0, d1, hh in ((.02, .085, h), (.095 + j, .165 + j, h * .98)):
                    x0, y0 = at(a, d0); x1, y1 = at(a + w, d1)
                    b.box(x0, x1, y0, y1, z, z + hh, kit.cardboard(pal[i]), .0025, tone=.5)
                x, y = at(a + (w if flip else 0), .1655 + j)
                u = ((-w if flip else w), 0, 0) if axis == 'x' else (0, (-w if flip else w), 0)
                pr.quad('label%d' % i, (x, y, z + h * .02), u, (0, 0, h * .94))
            else:
                R_ = w * .47
                x, y = at(a + w / 2, .115 + j)
                glassy = kind > .78
                top = [(R_, h * .58), (R_ * .42, h * .74), (R_ * .42, h * .92), (0, h * .92)] if glassy else [(R_, h * .62), (R_ * .9, h * .66), (0, h * .66)]
                b.lathe([(0, 0), (R_ * .96, 0), (R_, .004)] + top, kit.ceramic(pal[i] if glassy else '#e2d8c8'), 18, m=Matrix.Translation((x, y, z)))
                b.lathe([(R_ * (.46 if glassy else .93), 0), (R_ * (.46 if glassy else .93), .016), (0, .016)], kit.ceramic(pal[(i + 5) % 16]), 16, m=Matrix.Translation((x, y, z + h * (.90 if glassy else .655))))
                pr.wrap('label%d' % i, (x, y), R_ + .0008, z + h * .08, z + h * .54, face)
            a += w + .003
        if a - last > .22:
            x, y = at(a - w + (.05 if flip else 0), .2515)
            pr.quad('tag', (x, y, z - .023), ((-.05 if flip else .05), 0, 0) if axis == 'x' else (0, (-.05 if flip else .05), 0), (0, 0, .024))
            last = a
        a += q.uniform(.0, .012) if q.random() < .74 else q.uniform(.04, .15)


def quad(c, name, mt, o, u, v):
    o, u, v = V(o), V(u), V(v)
    return raw_mesh(name, [o, o + u, o + u + v, o + v], [(0, 1, 2, 3)], mt, c, uv=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)


def framed(b, c, mt, axis, at, w, h, out):
    """a framed sheet on an inside wall: axis 'x' or 'y' is where it runs, `at` its bottom middle, out its facing sign"""
    m = mats()
    x, y, z = at
    for p, q, r, s in ((-w / 2 - .018, -w / 2, 0, h), (w / 2, w / 2 + .018, 0, h), (-w / 2 - .018, w / 2 + .018, -.018, 0), (-w / 2 - .018, w / 2 + .018, h, h + .018)):
        wbox(b, axis, (y if axis == 'x' else x), out, (x if axis == 'x' else y) + p, (x if axis == 'x' else y) + q, z + r, z + s, 0, .022, m['wood_d'], bevel=.003)
    d = .008
    if axis == 'x':
        o, u = ((x - w / 2, y + out * d, z), (w, 0, 0)) if out < 0 else ((x + w / 2, y + out * d, z), (-w, 0, 0))
    else:
        o, u = ((x + out * d, y + w / 2, z), (0, -w, 0)) if out < 0 else ((x + out * d, y - w / 2, z), (0, w, 0))
    quad(c, 'center_picture', mt, o, u, (0, 0, h))


PRINTS = []


def goods(b, x0, x1, y, z, out, seed, big=1.0):
    import random
    stock(b, PRINTS[0], random.Random(seed), 'x', x0, x1, y - out * .115, z, out, .17 * big)


def stadium(b, cx, cy0, cy1, rr, z0, z1, mt, bv):
    """a long block with round ends, truly smooth, its edges rounded"""
    n, D = 48, []
    for t in np.linspace(0, math.pi, n + 1): D.append((cx + rr * 0, cy1, math.cos(t), math.sin(t)))
    for t in np.linspace(math.pi, 2 * math.pi, n + 1): D.append((cx, cy0, math.cos(t), math.sin(t)))
    bv = min(bv, (z1 - z0) * .45)
    prof = [(rr - bv, z0, 0, -1), (rr - bv * .3, z0 + bv * .3, .7, -.7), (rr, z0 + bv, 1, 0), (rr, z1 - bv, 1, 0), (rr - bv * .3, z1 - bv * .3, .7, .7), (rr - bv, z1, 0, 1)]
    v, nn, k, s = [], [], [], 0
    for i, (px, py, cs, sn) in enumerate(D):
        s += rr * math.pi / n if i != n + 1 else cy1 - cy0
        for r_, z, nr, nz in prof:
            v.append((px + r_ * cs, py + r_ * sn, z)), nn.append((nr * cs, nr * sn, nz)), k.append((s, r_, z))
    q, N = len(prof), len(D)
    fs = [[i * q + j, (i + 1) % N * q + j, (i + 1) % N * q + j + 1, i * q + j + 1] for i in range(N) for j in range(q - 1)]
    fs += [[i * q + q - 1 for i in range(N)], [i * q for i in range(N)][::-1]]
    b.add(v, fs, mt, [nn[a] for f in fs for a in f], k)


def emblem(b, M, R, d=.012):
    """the sign's own figure, flat: a red half, a white half, a dark band, a ring and its white heart; M looks along its z"""
    m = mats()
    en = lambda n, h: kit.surface('enam_' + n, kit.hexcol(h), rough=.22, rough_var=.02, spec=.4, coat=.6, coat_rough=.05, bump=0, wear=.25, wear_width=.0015, wear_col=kit.hexcol('#1a1014'), grime=.25, streaks=0, splash=0, vary=.03, tone=0)
    red, white, navy = en('red', '#b01220'), en('white', '#d6d2e0'), en('navy', '#15133e')
    flat_ = lambda pts, mt, h: b.prism(pts, h, mt, min(.004, h * .3), m=M @ Matrix.Rotation(-math.pi / 2, 4, 'X'))
    g_ = .080                                                                # the groove's half height, as on the ball
    def part_(s_):
        a0 = math.asin(g_)
        return [(R * math.cos(t), s_ * R * math.sin(t)) for t in np.linspace(a0, math.pi - a0, 64)]
    b.lathe([(R * 1.05, 0), (R * 1.05, d * .9), (R * 1.035, d * 1.1), (R * 1.012, d * 1.1), (R * 1.004, d * .45), (0, d * .45)], navy, 96, m=M, sharp=30)
    flat_(part_(-1), white, d), flat_(part_(1), red, d)
    b.lathe([(R * .345, d * .3), (R * .345, d * 1.35), (R * .325, d * 1.6), (R * .28, d * 1.6), (R * .262, d * 1.35), (R * .262, d * .9), (0, d * .9)], navy, 72, m=M, sharp=30)
    b.lathe([(R * .255, d * .8), (R * .255, d * 1.3), (R * .20, d * 1.55), (0, d * 1.7)], white, 72, m=M, sharp=40)


def hall(c):
    m = mats()
    b = kit.Build('center_hall', 8)
    x0, x1, y0, y1 = X0 + .16, XP, YN + .20, YF - .20
    # floor tiles with a red ring, skirting, rail, ceiling panels
    t = .40
    b.box(X0 + .05, XB - .16, y0, y1, .12, FL - .012, m['pave_bed'], 0)
    for i in range(int((x1 - X0) / t) + 1):
        for j in range(int((y1 - y0) / t) + 1):
            a, q = X0 + .06 + i * t, y0 + j * t
            a1, q1 = min(a + t, x1), min(q + t, y1)
            if a1 - a < .03 or q1 - q < .03:
                continue
            d = math.hypot((a + a1) / 2 - 6.6, (q + q1) / 2 - 23.75)
            b.box(a + .0015, a1 - .0015, q + .0015, q1 - .0015, FL - .02, FL, m['floor'], .002)
    M = Matrix.Translation((6.35, 23.75, FL - .006)) @ Matrix.Rotation(-math.pi / 2, 4, 'Z')   # the round inlay in the floor, flush
    emblem(b, M, .92, .0085)
    b.box(X0 + .11, X0 + .62, 23.15, 24.9, FL, FL + .012, m['rub'], .005)        # the mat
    for i in range(14):
        b.box(X0 + .15 + i * .034, X0 + .168 + i * .034, 23.19, 24.86, FL + .010, FL + .017, m['dark'], .002)
    for w0, _, w1, _ in FWIN[:2]:                                            # lower boards under the far windows
        n_ = round((w1 - w0) / .30)
        for k_ in range(n_):
            b.box(w0 + (w1 - w0) * k_ / n_ + .001, w0 + (w1 - w0) * (k_ + 1) / n_ - .001, y1 - .012, y1 - .004, FL + .12, .92, m['cream'], .003, along=2)
    for p, q, r, s in ((x0, x1, y0, y0 + .018), (x0 + .1, x1, y1 - .018, y1), (x0, x0 + .018, y0, DY0 - .06), (x1 - .018, x1, y0, y1)):
        b.box(p, q, r, s, FL, FL + .12, m['skirt'], .004)
        for p_, q_ in ([(p, q)] if r < 23 or p > 6 else [(x0 + .1, 5.64), (7.41, 7.69), (9.21, x1)]):
            b.box(p_, q_, r, s, 1.18, 1.235, m['skirt'], .004)
        L = max(q - p, s - r)
        for k_ in range(round(L / .30)):                                     # cream boards under the rail
            u0, u1 = k_ / round(L / .30), (k_ + 1) / round(L / .30)
            if q - p > s - r:
                if (p + (q - p) * u0 > 5.33 and not any(w0 - .12 < p + (q - p) * u1 and p + (q - p) * u0 < w1 + .12 for w0, _, w1, _ in FWIN)) or r < 23:
                    if not (r < 23 and p + (q - p) * u0 < SDOOR[2] + .05 and p + (q - p) * u1 > SDOOR[0] - .05):
                        b.box(p + (q - p) * u0 + .001, p + (q - p) * u1 - .001, r + (.004 if r < 23 else .006), s - (.006 if r < 23 else .004), FL + .12, 1.18, m['cream'], .003, along=2)
            elif p > 6 and r + (s - r) * u1 < 24.98:
                b.box(p + .006, q - .004, r + (s - r) * u0 + .001, r + (s - r) * u1 - .001, FL + .12, 1.18, m['cream'], .003, along=2)
    b.box(x1, x1 + .12, YN + .19, 24.95, .15, CEIL + .02, m['peach'], 0)                  # the partition and its doorway
    b.box(x1, x1 + .12, 24.95, YF - .19, 2.42, CEIL + .02, m['peach'], 0)
    b.box(x1, x1 + .12, 25.72, YF - .15, .15, 2.42, m['peach'], 0)
    b.box(X0 + .05, XB - .15, YN + .15, YF - .15, CEIL + .004, CEIL + .03, m['ceil'], 0)
    for i in range(8):
        for j in range(8):
            p, q = X0 + .05 + i * .60, y0 + j * .60
            lit = (i, j) in ((1, 1), (1, 3), (1, 5), (4, 1), (4, 3), (4, 5), (6, 3))
            p1, q1 = min(p + .60, x1), min(q + .60, y1)
            if p1 - p < .05 or q1 - q < .05:
                continue
            b.box(p + .004, p1 - .004, q + .004, q1 - .004, CEIL - .012 + (.006 if lit else 0), CEIL + .006, kit.emissive('#8a705c', .4) if lit else m['ceil'], .004)
            if lit:
                b.light(((p + p1) / 2, (q + q1) / 2, CEIL - .05), .15, (1.0, .78, .58), (.5, .5), 'AREA', to=(0, 0, -1), spread=170)
    # the stand seen through the panes: screen, red ledge, grey case with its card, dark red base
    Y = 25.35
    b.box(4.668, 5.040, Y - .006, Y + .05, 1.505, 1.812, m['dark'], .016)
    b.box(4.690, 5.008, Y - .0125, Y - .005, 1.770, 1.7785, m['dark'], .001)
    b.box(4.80, 4.90, Y + .04, Y + .12, 1.48, 1.72, m['dsteel'], .006)
    b.box(4.668, 5.215, Y - .055, Y + .44, 1.318, 1.500, m['ledge'], .018)
    b.box(4.668, 5.215, Y - .0575, Y - .05, 1.405, 1.415, m['red_d'], .001)
    b.box(4.690, 5.150, Y + .01, Y + .44, .925, 1.337, m['mauve'], .008)
    b.box(4.712, 5.130, Y - .004, Y + .012, .955, 1.300, m['mauve'], .006)
    for q0, q1, q2, q3 in ((4.700, 4.718, .945, 1.310), (5.124, 5.142, .945, 1.310), (4.700, 5.142, .940, .958), (4.700, 5.142, 1.296, 1.312)):
        b.box(q0, q1, Y - .014, Y + .01, q2, q3, m['dsteel'], .003)
    b.box(4.762, 4.895, Y - .010, Y - .002, .985, 1.10, m['grey'], .004)
    for k_ in range(7):                                                      # its side: a louvred panel, screws, a maker's plate, a cable to the wall
        b.box(5.1495, 5.153, Y + .10, Y + .34, 1.02 + k_ * .026, 1.032 + k_ * .026, m['dark'], .0008)
    b.box(5.1485, 5.1515, Y + .05, Y + .39, .96, 1.28, m['mauve'], .001)
    b.box(5.117, 5.121, Y + .05, Y + .38, FL + .14, .86, m['red'], .002)
    for y_, z_ in ((Y + .065, .975), (Y + .375, .975), (Y + .065, 1.265), (Y + .375, 1.265)):
        b.cyl((5.1505, y_, z_), .006, .004, m['steel'], axis='X', seg=8)
    b.box(5.1505, 5.1535, Y + .17, Y + .27, 1.215, 1.250, m['steel'], .001)
    b.tube(kit.smooth_path([(5.15, Y + .36, .99), (5.20, Y + .37, .80), (5.19, Y + .40, .45), (5.24, Y + .43, FL + .10), (5.45, Y + .435, FL + .14), (5.60, Y + .44, FL + .30)], 6), .007, m['rub'], 8)
    b.box(5.56, 5.64, y1 - .014, y1 - .002, FL + .28, FL + .36, m['white'], .004)
    b.box(4.69, 5.11, Y - .040, Y - .022, 1.306, 1.318, kit.emissive('#e8a888', .8), .002)
    b.light((4.93, Y - .05, 1.300), .8, (1.0, .74, .62), (.44, .02), 'AREA', to=(0, .35, -1), spread=170)
    b.box(4.668, 5.118, Y - .035, Y + .44, FL + .08, .926, m['red_d'], .010)
    b.box(4.68, 5.105, Y - .01, Y + .44, FL, FL + .08, m['dark'], .004)
    b.box(4.70, 5.09, Y - .039, Y - .034, .40, .88, m['red_d'], .004)
    return b


def furnish(c, b):
    """the rest of the hall: posters, shelves, counter, benches, plants; then the two back rooms"""
    m = mats()
    P = posters()
    pr = Prints()
    PRINTS[:] = [pr]
    y0, y1, x1 = YN + .20, YF - .20, XP
    quad(c, 'center_card', P['card'], (4.955, 25.3425, .975), (.125, 0, 0), (0, 0, .185))
    # above the stand: a shelf and its things (rows 585..598), a tall reddish banner at its right (892..896)
    framed(b, c, P['hill'], 'x', (5.56, y1, 1.45), .24, .42, -1)
    # two small spots over the stand
    for x, t_ in ((5.06, (-.03, 1, -1.05)), (5.34, (-.10, 1, -2.05)), (5.70, (-.35, 1, -1.2))):
        q0 = V((x, 24.35, CEIL - .16))
        b.tube([(x, 24.35, CEIL), (x, 24.35, CEIL - .12)], .008, m['dark'], 8)
        R_ = V(t_).normalized().to_track_quat('Z', 'Y').to_matrix().to_4x4()
        b.lathe([(.025, -.06), (.045, -.05), (.048, .06), (.042, .062), (.040, .03), (0, .03)], m['dark'], 20, m=Matrix.Translation(q0) @ R_)
        b.lathe([(0, .034), (.039, .034)], kit.emissive('#fff0d8', 2.0), 20, m=Matrix.Translation(q0) @ R_)
        b.light(tuple(q0 + V(t_).normalized() * .09), {5.06: 260, 5.34: 560, 5.70: 300}[x], (1.0, .50, .36), .05, 'SPOT', to=t_, spread=66)
    for z_, s_ in ((1.925, 4), (2.80, 23)):                    # three real shelves of goods over the stand, up to the transom
        b.box(4.69, 5.44, y1 - .23, y1, z_, z_ + .022, m['wood'], .003)
        for x_ in (4.74, 5.38):
            b.box(x_ - .008, x_ + .008, y1 - .20, y1, z_ - .09, z_, m['dsteel'], .002)
        stock(b, pr, __import__('random').Random(s_), 'x', 4.70, 5.43, y1 - .003, z_ + .022, -1, .20)
        b.light((5.07, y1 - .21, z_ - .01), 2.2, (1.0, .58, .42), (.70, .02), 'AREA', to=(0, .5, -1), spread=170)      # a strip under each
    # the near wall: a bench, two pictures, a plant at each end
    for x0, x2 in ((5.75, 7.15), (7.35, 8.75)):
        def pad(cx, cy, cz, sx, sy, sz, e1=.22):                              # a stuffed cushion, a little sunk in its middle
            pw = lambda q, k: np.sign(q) * np.abs(q) ** k
            def f(u, v):
                a_, b_ = (v - .5) * np.pi, u * 2 * np.pi
                ca = pw(np.cos(a_), .42)
                px, py, pz = ca * pw(np.cos(b_), e1), ca * pw(np.sin(b_), e1), pw(np.sin(a_), .55)
                dip = .10 * np.clip(1 - px ** 2, 0, 1) * np.clip(1 - py ** 2, 0, 1)
                wr = .010 * np.sin(px * 7 + py * 4) * (1 - np.abs(px)) * 8 * .12
                return cx + sx * px, cy + sy * py, cz + sz * (pz * (1 - dip) + wr)
            b.sheet(f, 64, 28, m['cush'])
        for i_ in range(4):
            w_ = (x2 - x0) / 4
            pad(x0 + w_ * (i_ + .5), y0 + .255, FL + .412, w_ / 2 - .003, .215, .058)
            pad(x0 + w_ * (i_ + .5), y0 + .072, FL + .655, w_ / 2 - .003, .052, .185)
        b.box(x0 + .02, x2 - .02, y0 + .03, y0 + .46, FL + .325, FL + .362, m['wood'], .005)
        for i_ in range(4):                                                  # piping round each cushion, a button in each back
            w_ = (x2 - x0) / 4
            xa, xb_ = x0 + w_ * i_ + .012, x0 + w_ * (i_ + 1) - .012
            b.tube(kit.bend_path([(xa, y0 + .06, FL + .412), (xa, y0 + .468, FL + .412), (xb_, y0 + .468, FL + .412), (xb_, y0 + .06, FL + .412)], .03), .005, m['red_d'], 8)
            b.lathe([(.013, 0), (.011, .004), (0, .006)], m['red_d'], 12, m=Matrix.Translation(((xa + xb_) / 2, y0 + .118, FL + .66)) @ Matrix.Rotation(-math.pi / 2, 4, 'X'))
        for x in (x0 + .10, x2 - .10):
            for y in (y0 + .08, y0 + .40):
                b.tube([(x, y, FL + .33), (x, y, FL)], .016, m['steel'], 12)
    framed(b, c, P['leafy'], 'x', (9.02, y0, 1.60), .40, .54, 1)
    framed(b, c, P['hill'], 'x', (8.35, y0, 1.50), .46, .62, 1)
    b.lathe([(0, 0), (.19, 0), (.19, .012), (.02, .02), (.02, .40), (.24, .405), (.25, .415), (.25, .43), (0, .432)], m['wood'], 30, m=Matrix.Translation((6.50, y0 + .84, FL)))
    # the shelves between the far windows, and under them
    for x0, x2 in ((7.38, 7.72),):
        for z in (.62, .98, 1.34, 1.70, 2.06, 2.42):
            b.box(x0, x2, y1 - .26, y1, z, z + .022, m['wood'], .003)
            goods(b, x0, x2, y1 - .12, z + .022, -1, int(z * 50), 1.1)
        for x in (x0, x2):
            b.box(x - .012, x + .012, y1 - .27, y1, FL, 2.60, m['wood'], .003)
    for x0, x2 in ((5.72, 7.33), (7.77, 9.12)):
        b.box(x0, x2, y1 - .34, y1, FL + .05, FL + .58, m['red'], .008)
        b.box(x0 - .01, x2 + .01, y1 - .36, y1, FL + .58, FL + .615, m['white'], .006)
        b.box(x0 + .02, x2 - .02, y1 - .31, y1, FL, FL + .05, m['dark'], .002)
        n = round((x2 - x0) / .5)
        for i in range(n):
            a = x0 + (x2 - x0) * i / n
            b.box(a + .012, a + (x2 - x0) / n - .012, y1 - .352, y1 - .33, FL + .08, FL + .55, m['red'], .005)
            hx = a + (x2 - x0) / n / 2
            b.tube(kit.bend_path([(hx - .07, y1 - .35, FL + .48), (hx - .07, y1 - .375, FL + .48), (hx + .07, y1 - .375, FL + .48), (hx + .07, y1 - .35, FL + .48)], .01), .005, m['steel'], 8)
            b.box(a + .002, a + .010, y1 - .345, y1 - .33, FL + .07, FL + .57, m['dark'], .001)
            b.box(a + .05, a + (x2 - x0) / n - .05, y1 - .3535, y1 - .349, FL + .12, FL + .43, m['red'], .002)
    # the counter: a round-ended desk, red, a white top, a light under its edge, its till, its lamp
    cx, cy0, cy1, r, h = 7.95, 22.55, 24.55, .34, 1.02
    def desk(rr, z0, z1, mt, bv=.008):
        return stadium(b, cx, cy0, cy1, rr, z0, z1, mt, bv)

    desk(r - .05, FL, FL + .10, m['dark'])
    desk(r, FL + .10, FL + h - .05, m['white'], .004)
    desk(r + .006, FL + .10, FL + .30, m['red'], .004)
    desk(r + .006, FL + h - .19, FL + h - .07, m['red'], .004)
    for s_ in (-1, 1):                                                       # its flutes
        for y in np.arange(cy0 + .02, cy1, .058):
            if not (s_ < 0 and abs(y - 23.55) < .33):
                b.cyl((cx + s_ * r, y, FL + .30), .014, h - .49, m['white'], seg=10)
    for t in np.linspace(.085, math.pi - .085, 18):
        for yc, q_ in ((cy1, 1), (cy0, -1)):
            b.cyl((cx + r * math.cos(t), yc + q_ * r * math.sin(t), FL + .30), .014, h - .49, m['white'], seg=10)
    emblem(b, Matrix.Translation((cx - r - .004, 23.55, FL + .565)) @ Matrix.Rotation(-math.pi / 2, 4, 'Z') @ Matrix.Rotation(math.pi / 2, 4, 'X'), .245, .022)
    desk(r + .05, FL + h - .05, FL + h, m['white'])
    desk(r + .012, FL + h - .068, FL + h - .052, kit.emissive('#ffd8a8', 1.2), .001)
    zt = FL + h
    b.box(7.86, 8.16, 23.75, 24.06, zt, zt + .07, m['dark'], .012)
    b.box(7.90, 7.925, 23.76, 24.05, zt + .07, zt + .30, m['dark'], .008, m=None)
    b.box(8.00, 8.13, 23.80, 24.01, zt + .07, zt + .10, m['grey'], .006)
    b.lathe([(0, 0), (.055, 0), (.055, .008), (.010, .014), (.010, .02)], m['dsteel'], 20, m=Matrix.Translation((8.05, 23.28, zt)))
    b.tube(kit.smooth_path([(8.05, 23.28, zt + .015), (8.06, 23.28, zt + .30), (7.98, 23.28, zt + .42), (7.88, 23.28, zt + .40)], 6), .008, m['dsteel'], 10)
    b.lathe([(.075, 0), (.070, .03), (.03, .075), (0, .08)], m['red'], 24, m=Matrix.Translation((7.86, 23.28, zt + .33)))
    b.lathe([(0, -.005), (.03, .0), (.03, .03), (0, .035)], kit.emissive('#ffe6b8', 2.5), 12, m=Matrix.Translation((7.86, 23.28, zt + .33)))
    b.light((7.86, 23.28, zt + .30), 9, (1, .70, .40), .03)
    b.box(7.69, 7.93, 23.45, 23.63, zt, zt + .012, m['wood_d'], .002)
    # behind it: a cabinet and shelves on the partition, a clock over them
    b.box(x1 - .36, x1, 22.1, 24.7, FL + .0, FL + .88, m['white'], .006)
    for i in range(5):
        a = 22.1 + .52 * i
        b.box(x1 - .375, x1 - .35, a + .01, a + .51, FL + .06, FL + .85, m['red'] if i % 2 else m['white'], .005)
        b.tube([(x1 - .39, a + .26 - .06, FL + .76), (x1 - .39, a + .26 + .06, FL + .76)], .006, m['steel'], 8)
    b.box(x1 - .39, x1, 22.08, 24.72, FL + .88, FL + .915, m['wood'], .005)
    import random
    q = random.Random(3)
    for z in (1.62, 1.98, 2.34):
        b.box(x1 - .24, x1, 22.1, 24.7, z, z + .024, m['wood'], .003)
        b.box(x1 - .235, x1 - .225, 22.12, 24.68, z - .012, z - .002, kit.emissive('#ffd09a', 1.2), .001)
        b.light((x1 - .22, 23.4, z - .02), 15, (1.0, .70, .40), (2.4, .03), 'AREA', to=(.25, 0, -1), spread=170)
        for p_, q_ in ((22.115, 23.385), (23.415, 24.685)):
            stock(b, pr, q, 'y', p_, q_, x1 - .005, z + .024, -1, .27 if z < 2.3 else .24)
    for y in (22.1, 23.4, 24.7):
        b.box(x1 - .245, x1, y - .012, y + .012, FL + .915, 2.60, m['wood'], .003)
    M = Matrix.Translation((x1 - .002, 22.30, 3.02)) @ Matrix.Rotation(-math.pi / 2, 4, 'Y')
    b.lathe([(.19, 0), (.20, .008), (.20, .035), (.185, .042), (.18, .03)], m['red'], 40, m=M)
    b.lathe([(.182, .012), (0, .014)], m['white'], 40, m=M)
    for a, l, w in ((.6, .10, .012), (2.4, .145, .008)):
        b.box(x1 - .028, x1 - .024, -w / 2, w / 2, -.02, l, m['dark'], .001, m=Matrix.Translation((0, 22.30, 3.02)) @ Matrix.Rotation(a, 4, 'X'))
    for k in range(12):
        b.box(x1 - .022, x1 - .018, -.004, .004, .145, .168, m['dark'], .0005, m=Matrix.Translation((0, 22.30, 3.02)) @ Matrix.Rotation(k * math.pi / 6, 4, 'X'))
    # the back rooms: an office towards the alley, a store towards the cross street
    yp = 23.72
    b.box(x1 + .12, XB - .16, yp, yp + .10, .15, CEIL, m['paint_w'], 0)
    for i in range(20):                                                      # the back rooms' floorboards
        a_ = y0 + (y1 - y0) * i / 20
        b.box(x1 + .12, XB - .16, a_ + .001, a_ + (y1 - y0) / 20 - .001, FL - .02, FL, kit.varnished_wood('#6a4a34', streaks=0, splash=0, scale=2.2, vary=.25, tone=.5), .002, along=0)
    for p, q_ in ((x1 + .1, 11.2), (11.2, XB - .16)):
        b.box(p + .01, q_ - .01, yp - .008, yp, FL, FL + .9, m['wood_d'], .003)
    b.box(10.0, 11.9, y0 + .02, y0 + .62, FL + .70, FL + .735, m['wood'], .006)
    for x in (10.02, 11.3, 11.86):
        b.box(x, x + .03, y0 + .03, y0 + .60, FL, FL + .70, m['wood'], .003)
    for k in range(3):
        b.box(11.335, 11.855, y0 + .60, y0 + .625, FL + .08 + k * .205, FL + .27 + k * .205, m['wood'], .004)
        b.cyl((11.6, y0 + .625, FL + .175 + k * .205), .009, .016, m['steel'], axis='Y', seg=10)
    goods(b, 10.1, 10.9, y0 + .14, FL + .735, 1, 21, 1.2)
    b.box(10.25, 10.75, y0 + .20, y0 + .23, FL + .84, FL + 1.16, m['dark'], .008)     # the desk: a monitor, its keys, papers, a mug, a lamp
    im_ = pr.at['office']
    a_ = pr.img[im_[1]:im_[1] + im_[3], im_[0]:im_[0] + im_[2]]
    sm = sheet_picture('office_screen', a_)
    for n_ in sm.node_tree.nodes:
        if n_.type == 'BSDF_PRINCIPLED':
            sm.node_tree.links.new(n_.inputs['Base Color'].links[0].from_socket, n_.inputs['Emission Color'])
            n_.inputs['Emission Strength'].default_value = .8
    quad(c, 'center_office_screen', sm, (10.73, y0 + .2325, FL + .86), (-.46, 0, 0), (0, 0, .28))
    b.light((10.5, y0 + .30, FL + 1.0), 1.2, (.6, .8, 1.0), (.4, .25), 'AREA', to=(0, 1, -.1), spread=170)
    b.box(10.46, 10.54, y0 + .16, y0 + .20, FL + .73, FL + .95, m['dark'], .004)
    b.box(10.28, 10.70, y0 + .36, y0 + .50, FL + .735, FL + .755, m['grey'], .004)
    for i in range(3):
        b.box(11.0 + i * .01, 11.22 + i * .01, y0 + .26, y0 + .55, FL + .735 + i * .012, FL + .746 + i * .012, kit.cardboard(('#d8d0c0', '#b8382e', '#e0d8c8')[i]), .001)
    b.lathe([(0, 0), (.036, 0), (.038, .09), (.034, .09), (.032, .008), (0, .008)], m['red'], 20, m=Matrix.Translation((10.86, y0 + .42, FL + .735)))
    framed(b, c, sheet_picture('boat', pr.img[pr.at['boat'][1]:pr.at['boat'][1] + 88, pr.at['boat'][0]:pr.at['boat'][0] + 124]), 'y', (x1 + .127, 22.75, 1.52), .74, .52, 1)
    pr.quad('calendar', (9.95, y0 + .009, 1.42), (-.27, 0, 0), (0, 0, .335))
    b.cyl((9.815, y0 + .004, 1.765), .006, .012, m['dark'], axis='Y', seg=8)
    for k_ in range(3):
        pr.quad('note%d' % ((k_ * 2 + 1) % 6), (11.62 - k_ * .17, y0 + .009, 1.44 + .03 * (k_ % 2)), (-.13, 0, 0), (0, 0, .18))
    for p, qq, r_, s_ in ((x1 + .12, XB - .16, y0, y0 + .018), (x1 + .12, x1 + .138, y0, yp), (x1 + .12, XB - .16, yp - .018, yp), (x1 + .12, XB - .16, yp + .10, yp + .118), (x1 + .12, XB - .16, y1 - .018, y1)):
        b.box(p, qq, r_, s_, FL, FL + .11, m['skirt'], .004)
    for p, qq, r_, s_ in ((x1 + .126, XB - .166, y0, y0 + .03), (x1 + .126, x1 + .156, y0, yp), (x1 + .126, XB - .166, yp - .03, yp), (x1 + .126, XB - .166, yp + .10, yp + .13), (x1 + .126, XB - .166, y1 - .03, y1), (x1 + .126, x1 + .156, yp + .1, y1)):
        b.box(p, qq, r_, s_, CEIL - .07, CEIL, m['wood_d'], .006)              # a cornice; pipes along the top of the store; a high shelf of boxes
    for dz in (0, .09):
        b.tube(kit.bend_path([(x1 + .13, yp + .16, 3.38 + dz), (12.3, yp + .16, 3.38 + dz), (12.3, yp + .16, CEIL)], .06), .022, m['galv'] if dz else m['red_d'], 12)
    for x_ in (10.0, 11.0, 12.0):
        b.box(x_ - .012, x_ + .012, yp + .10, yp + .185, 3.34, 3.50, m['dsteel'], .003)
    b.box(x1 + .126, x1 + .46, 24.90, 25.84, 2.74, 2.765, m['wood'], .003)
    for y_ in (25.0, 25.74):
        b.box(x1 + .126, x1 + .40, y_ - .012, y_ + .012, 2.62, 2.74, m['dsteel'], .003)
    for y_, w_, h_, cc in ((24.95, .30, .22, '#8a9098'), (25.29, .22, .34, '#b07a4c'), (25.55, .26, .18, '#7a4a38')):
        b.box(x1 + .15, x1 + .43, y_, y_ + w_, 2.765, 2.765 + h_, kit.cardboard(cc), .006)
        pr.quad('carton2', (x1 + .4315, y_ + .05, 2.79), (0, .12, 0), (0, 0, .12))
    for x_ in (9.82, 11.95):                                                 # sockets
        b.box(x_ - .04, x_ + .04, y0, y0 + .012, FL + .30, FL + .38, m['white'], .004)
        for d_ in (-.012, .012):
            b.cyl((x_ + d_, y0 + .011, FL + .34), .004, .0025, m['dark'], axis='Y', seg=8)
    b.tube(kit.smooth_path([(10.5, y0 + .18, FL + .74), (10.38, y0 + .04, FL + .70), (10.0, y0 + .03, FL + .46), (9.83, y0 + .02, FL + .35)], 6), .004, m['rub'], 6)
    b.lathe([(0, 0), (.075, 0), (.072, .014), (.012, .02), (0, .02)], m['dark'], 24, m=Matrix.Translation((11.42, y0 + .20, FL + .735)))      # a desk lamp, a pot of pens, a tray, a bin, a shelf of files
    b.tube(kit.bend_path([(11.42, y0 + .20, FL + .75), (11.52, y0 + .18, FL + 1.06), (11.28, y0 + .30, FL + 1.24)], .02), .008, m['steel'], 10)
    b.lathe([(.062, 0), (.058, .03), (.022, .085), (.0, .09)], m['red'], 24, m=Matrix.Translation((11.25, y0 + .32, FL + 1.16)))
    b.lathe([(0, .012), (.024, .02), (.024, .04), (0, .05)], kit.emissive('#ffe0b0', 2.2), 14, m=Matrix.Translation((11.25, y0 + .32, FL + 1.16)))
    b.light((11.25, y0 + .32, FL + 1.15), 30, (1.0, .68, .38), .03, 'SPOT', to=(-.1, .1, -1), spread=120)
    b.lathe([(0, 0), (.034, 0), (.034, .10), (.030, .10), (.030, .01), (0, .01)], m['dsteel'], 18, m=Matrix.Translation((11.58, y0 + .36, FL + .735)))
    for i in range(5):
        b.tube([(11.58 + .008 * (i - 2), y0 + .36, FL + .75), (11.58 + .016 * (i - 2), y0 + .36 + .010 * (i % 3 - 1), FL + .87 + .01 * (i % 2))], .0035, kit.plastic(('#b8382e', '#3a5470', '#d8a04a', '#2a2a30', '#5a8a5a')[i]), 6)
    b.lathe([(0, 0), (.11, 0), (.135, .28), (.14, .285), (.128, .285), (.105, .012), (0, .012)], m['dsteel'], 26, m=Matrix.Translation((11.98, y0 + .50, FL)))
    for i in range(3):
        b.lathe([(0, -.035), (.03, -.02), (.036, .0), (.028, .022), (0, .034)], m['paper'], 9, m=Matrix.Translation((11.95 + .035 * i, y0 + .47 + .04 * (i % 2), FL + .26 + .02 * i)))
    for z_ in (1.98,):
        b.box(x1 + .126, x1 + .33, 21.62, 23.62, z_ + .22, z_ + .245, m['wood'], .003)
        for y_ in (21.8, 22.62, 23.44):
            b.box(x1 + .126, x1 + .30, y_ - .01, y_ + .01, z_ + .12, z_ + .22, m['dsteel'], .003)
        yy = 21.66
        while yy < 23.5:
            w_ = .045 + .03 * abs(math.sin(yy * 91))
            if int(yy * 50) % 9:
                b.box(x1 + .14, x1 + .32, yy, yy + w_ - .004, z_ + .245, z_ + .245 + .27, kit.cardboard(('#8a3a34', '#3a5470', '#d8c8a8', '#4a6a58', '#c89048')[int(yy * 37) % 5]), .003)
                b.box(x1 + .3195, x1 + .3212, yy + .010, yy + w_ - .014, z_ + .40, z_ + .47, kit.cardboard('#eee6d6'), 0)
            yy += w_
    pr.quad('form', (11.06, y0 + .56, FL + .7735), (-.20, .02, 0), (-.03, -.27, 0))
    b.box(x1 + .14, x1 + .58, 22.95, 23.40, FL, FL + 1.02, m['grey'], .008)  # a filing cabinet, a plant on it, a coat on its hook
    for k_ in range(3):
        b.box(x1 + .575, x1 + .595, 22.965, 23.385, FL + .03 + k_ * .33, FL + .345 + k_ * .33, m['grey'], .004)
        b.tube(kit.bend_path([(x1 + .59, 23.11, FL + .26 + k_ * .33), (x1 + .615, 23.11, FL + .26 + k_ * .33), (x1 + .615, 23.24, FL + .26 + k_ * .33), (x1 + .59, 23.24, FL + .26 + k_ * .33)], .008), .005, m['steel'], 8)
        b.box(x1 + .594, x1 + .597, 23.13, 23.22, FL + .29 + k_ * .33, FL + .325 + k_ * .33, m['paper'], .0005)
    # a desk chair on five castors
    M = Matrix.Translation((10.62, y0 + 1.02, FL)) @ Matrix.Rotation(.5, 4, 'Z')
    for k_ in range(5):
        t = k_ * 2 * math.pi / 5
        b.tube([(0, 0, .11), (.24 * math.cos(t), .24 * math.sin(t), .075)], [.022, .014], m['dark'], 8, m=M)
        b.cyl((.24 * math.cos(t) - .012, .24 * math.sin(t), .028), .028, .024, m['rub'], axis='X', seg=14, m=M)
    b.cyl((0, 0, .09), .026, .32, m['steel'], seg=16, m=M)
    b.box(-.23, .23, -.22, .22, .42, .50, m['cush2'], .035, m=M)
    b.sheet(lambda u, v: ((u - .5) * .42, .235 + .05 * (1 - (2 * u - 1) ** 2) + .05 * (v - .3) ** 2 * 2, .60 + v * .46), 14, 10, m['cush2'], .045, m=M)
    b.tube(kit.smooth_path([(0, .12, .41), (0, .30, .44), (0, .315, .62), (0, .305, .80)], 5), .016, m['dark'], 8, m=M)
    for s_ in (-1, 1):
        b.tube(kit.bend_path([(s_ * .22, .06, .44), (s_ * .29, .06, .46), (s_ * .29, .06, .66)], .03), .012, m['dark'], 8, m=M)
        b.box(s_ * .29 - .025, s_ * .29 + .025, -.10, .14, .66, .685, m['dark'], .010, m=M)
    b.box(10.05, 11.55, yp - .03, yp - .002, 1.50, 2.25, m['wood'], .005), b.box(10.09, 11.51, yp - .034, yp - .028, 1.54, 2.21, kit.cardboard('#a5805a'), .001)
    import random as _r
    q_ = _r.Random(9)
    for i in range(14):
        x_, z_, w_ = 10.14 + (i % 7) * .19, 1.58 + (i // 7) * .32, q_.uniform(.10, .16)
        b.box(x_, x_ + w_, yp - .037, yp - .034, z_, z_ + q_.uniform(.15, .26), kit.cardboard(q_.choice(['#e4dccb', '#d8a04a', '#c8584a', '#7a9aa0', '#e4dccb'])), .0005)
    for s_, w_ in ((9.72, .34),):                                            # a low shelf of files
        b.box(s_ - .12, s_ + w_, y0 + .05, y0 + .40, FL, FL + .05, m['wood_d'], .003)
        for zz in (.05, .42, .79):
            b.box(s_ - .12, s_ + w_, y0 + .03, y0 + .40, FL + zz, FL + zz + .02, m['wood'], .003)
            for i in range(6):
                if zz < .7 and q_.random() < .85:
                    b.box(s_ - .11 + i * .072, s_ - .045 + i * .072, y0 + .10, y0 + .37, FL + zz + .02, FL + zz + .31, kit.cardboard(q_.choice(['#8a3a34', '#3a5470', '#d8c8a8', '#4a6a58'])), .003)
    b.box(12.0, 12.6, yp - .42, yp - .02, FL, FL + 1.75, m['grey'], .006)
    for i in range(2):
        b.box(12.01 + i * .295, 12.285 + i * .30, yp - .432, yp - .415, FL + .03, FL + 1.72, m['grey'], .004)
        b.box(12.05 + i * .295, 12.20 + i * .295, yp - .436, yp - .43, FL + 1.50, FL + 1.60, m['dark'], .001)
    for lx, ly, lz in ((10.72, 22.50, 2.20), (10.95, 24.74, 2.24)):          # a hanging lamp in each back room
        b.tube([(lx, ly, CEIL), (lx, ly, lz + .15)], .005, m['dark'], 8)
        b.lathe([(.055, 0), (.045, -.03), (0, -.03)][::-1], m['dark'], 20, m=Matrix.Translation((lx, ly, CEIL)))
        M = Matrix.Translation((lx, ly, lz))
        b.lathe([(.205, -.004), (.208, .0), (.14, .065), (.05, .12), (.026, .16), (0, .165)], m['red'], 40, m=M, sharp=50)
        b.lathe([(0, .112), (.048, .108), (.137, .058), (.203, -.003)], m['cream'], 40, m=M, sharp=50)
        b.lathe([(0, -.01), (.03, .0), (.042, .03), (.03, .07), (0, .09)], kit.emissive('#ffe2b4', 2.2), 20, m=M)
        b.light((lx, ly, lz - .03), 62, (1.0, .80, .60), .06, 'SPOT', to=(0, 0, -1), spread=158)
        b.light((lx, ly, lz - .05), 14, (1.0, .84, .68), .10)
    for x0, x2 in ((10.25, 11.95),):                                         # the store's racks
        for x in (x0 + .02, (x0 + x2) / 2, x2 - .02):
            for y in (y1 - .40, y1 - .04):
                b.box(x - .014, x + .014, y - .014, y + .014, FL, 1.12, m['galv'], .002)
        for z in (.45, 1.05):
            b.box(x0, x2, y1 - .42, y1 - .02, z, z + .022, m['galv'], .002)
        goods(b, x0, x2, y1 - .2, .472, -1, 31, 1.5)
        goods(b, x0, x2, y1 - .2, 1.072, -1, 32, 1.0)
    for k, z in enumerate((.45, 1.0, 1.55, 2.1)):
        b.box(x1 + .15, x1 + .55, 23.9, 24.85, z, z + .022, m['galv'], .002)
        y_ = 23.94
        for j in range(3):
            w_, h_, d_ = (.28, .22, .30)[(j + k) % 3], (.27, .36, .20)[(j * 2 + k) % 3], (.32, .26, .30)[(j + k * 2) % 3]
            M = Matrix.Translation((x1 + .36, y_ + w_ / 2, z + .022)) @ Matrix.Rotation(((j * 7 + k * 5) % 5 - 2) * .075, 4, 'Z')
            cb = kit.cardboard(('#a8805a', '#8a6244', '#c09a6e', '#9a8a78', '#8c7048')[(j * 2 + k * 3) % 5], vary=.06, tone=.3)
            b.box(-d_ / 2, d_ / 2, -w_ / 2, w_ / 2, 0, h_, cb, .005, m=M)
            b.box(-d_ / 2 - .0008, d_ / 2 + .0008, -.026, .026, h_ * .72, h_ + .0009, kit.plastic('#c8a878'), .0005, m=M)     # tape over its lid
            b.box(-d_ / 2, d_ / 2, -.0012, .0012, h_ - .001, h_ + .0003, m['dark'], 0, m=M)
            s_ = min(w_, h_) * .52
            pr.quad('carton%d' % ((j + k) % 3), M @ V((d_ / 2 + .0012, -s_ / 2, h_ * .08)), M.to_3x3() @ V((0, s_, 0)), (0, 0, s_))
            y_ += w_ + .02
    for y_ in (23.91, 24.84):                                                # the rack's posts
        for x_ in (x1 + .16, x1 + .54):
            b.box(x_ - .014, x_ + .014, y_ - .014, y_ + .014, FL, 2.55, m['galv'], .002)
    for i, n_ in enumerate(('form', 'note4', 'paper')):
        pr.quad(n_, (10.76 - i * .27, yp + .1035, 1.45 + .02 * (i % 2)), (-.2, 0, 0), (0, 0, .27))
    b.box(10.85, 11.95, yp + .10, yp + .122, 1.80, 1.87, m['wood_d'], .004)   # a rail of pegs: a broom, a dustpan, keys, a coil of rope, a torch
    for x_ in np.linspace(10.95, 11.85, 6):
        b.tube([(x_, yp + .12, 1.835), (x_, yp + .165, 1.842)], .007, m['steel'], 10)
    b.tube([(11.85, yp + .16, 1.90), (11.85, yp + .16, .62)], .012, m['wood'], 10)
    b.box(11.72, 11.98, yp + .135, yp + .185, .56, .63, m['red'], .010)
    for i in range(26):
        x_ = 11.728 + i * .0097
        b.tube([(x_, yp + .145 + .012 * (i % 3), .57), (x_ + .012 * math.sin(i * 1.7), yp + .15 + .014 * (i % 3), .43)], .0035, kit.plastic('#c8a860'), 5)
    b.prism([(11.56, 1.36), (11.78, 1.36), (11.745, 1.56), (11.595, 1.56)], .006, m['red'], .002, m=Matrix.Translation((0, yp + .128, 0)))          # the dustpan: a flared tray, its rolled sides, its round handle
    for q0, q1 in (((11.56, 1.36), (11.595, 1.56)), ((11.78, 1.36), (11.745, 1.56)), ((11.595, 1.56), (11.745, 1.56))):
        b.tube([(q0[0], yp + .136, q0[1]), (q1[0], yp + .150, q1[1])], .011, m['red'], 10)
    b.tube([(11.67, yp + .145, 1.555), (11.67, yp + .150, 1.70), (11.67, yp + .145, 1.80)], [.010, .014, .011], m['red'], 12)
    b.tube([(11.67 + .016 * math.cos(t), yp + .148, 1.818 + .022 * math.sin(t)) for t in np.linspace(0, 6.283, 17)[:-1]], .0035, m['steel'], 6, closed=True)
    for k_ in range(7):
        b.tube([(11.49 + .085 * math.cos(t), yp + .140 + .006 * k_ % .03, 1.735 + .10 * math.sin(t) - .004 * k_) for t in np.linspace(0, 2 * math.pi, 25)[:-1]], .0065, m['paper'], 6, closed=True)
    for k_ in range(3):
        b.lathe([(.011, 0), (.015, .001), (.015, .002), (.011, .003)], m['steel'], 16, axis='Y', m=Matrix.Translation((11.31, yp + .15 + .004 * k_, 1.815)))
        b.box(11.300 + .008 * k_, 11.308 + .008 * k_, yp + .150 + .004 * k_, yp + .153 + .004 * k_, 1.735, 1.80, m['steel'], .001)
    b.cyl((11.13, yp + .15, 1.62), .018, .15, m['red'], seg=16), b.cyl((11.13, yp + .15, 1.58), .027, .045, m['dark'], r1=.020, seg=16)
    b.box(10.35, 11.85, y1 - .012, y1 + .01, 2.60, 2.66, m['white'], .006)     # a roller blind, a third down
    b.sheet(lambda u, v: (10.36 + u * 1.48, y1 - .010 + .002 * np.sin(u * 9), 2.17 + v * .45), 12, 6, kit.fabric('#c8b890', thin=.5, grime=.2), .002)
    b.box(10.36, 11.84, y1 - .018, y1 - .002, 2.155, 2.175, m['wood'], .004)
    b.lathe([(0, 0), (.13, 0), (.155, .26), (.165, .265), (.165, .28), (.15, .28), (.125, .02), (0, .02)], kit.plastic('#3a6a7a'), 26, m=Matrix.Translation((12.3, 25.35, FL)))      # a bucket, its mop, a ladder
    b.tube([(12.3, 25.38, FL + .05), (12.48, 25.72, FL + 1.45)], .011, m['wood'], 8)
    for s_ in (-.17, .17):
        b.tube([(12.15 + s_, 23.98, FL), (12.15 + s_ * .8, 23.86, FL + 1.75)], .015, m['galv'], 8)
    for i in range(6):
        b.box(11.99 + i * .004, 12.31 - i * .004, 23.955 - i * .019, 23.985 - i * .019, FL + .24 + i * .27, FL + .262 + i * .27, m['galv'], .003)
    b.box(10.9, 11.5, 24.76, 24.84, CEIL - .07, CEIL - .01, kit.emissive('#fff0d0', 1.6), .01)
    # the machine on the counter: a console with six lit balls in their wells, its dome light and its dial
    b.box(7.70, 8.18, 22.58, 23.08, zt, zt + .10, m['white'], .022)
    b.box(8.06, 8.18, 22.58, 23.08, zt + .08, zt + .46, m['white'], .022)
    b.box(8.050, 8.064, 22.62, 23.04, zt + .145, zt + .425, m['dark'], .004)
    pr.quad('machine', (8.0485, 23.02, zt + .160), (0, -.38, 0), (0, 0, .25))
    b.light((7.98, 22.83, zt + .29), 2.6, (.45, .85, 1.0), (.3, .2), 'AREA', to=(-1, 0, -.2), spread=170)
    b.box(7.70, 8.182, 22.577, 23.083, zt + .048, zt + .051, m['dark'], .0005)      # its seams, buttons, lamps, its cable
    b.box(8.058, 8.182, 22.577, 23.083, zt + .118, zt + .121, m['dark'], .0005)
    for j in range(5):
        b.cyl((7.715 + .012, 22.66 + j * .035, zt + .098), .010, .009, m[('red', 'grey', 'grey', 'dark', 'grey')[j]], seg=14)
        b.box(7.696, 7.701, 22.86 + j * .035, 22.875 + j * .035, zt + .015, zt + .024, kit.emissive(('#7ae0a0', '#7ae0a0', '#f0b060', '#7ae0a0', '#e06a5a')[j], 1.0), .0005)
    for z_ in (.16, .20, .24, .28, .32):
        b.box(8.178, 8.184, 22.66, 23.0, zt + z_, zt + z_ + .014, m['dark'], .001)
    b.tube(kit.smooth_path([(8.17, 22.70, zt + .05), (8.24, 22.68, zt + .012), (8.27, 22.60, zt + .008), (8.335, 22.55, zt - .03), (8.335, 22.54, zt - .30)], 6), .006, m['rub'], 8)
    b.box(7.695, 7.705, 22.64, 23.02, zt + .03, zt + .07, m['red'], .002)
    b.lathe([(.045, 0), (.042, .03), (.025, .052), (0, .058)], kit.emissive('#f0705c', 1.1), 24, m=Matrix.Translation((8.12, 22.83, zt + .46)))
    for i in range(2):
        for j in range(3):
            M = Matrix.Translation((7.79 + i * .125, 22.68 + j * .145, zt + .135))
            a_ = np.linspace(-math.pi / 2, math.pi / 2, 21)
            hb = [(.042 * math.cos(t), .042 * math.sin(t)) for t in a_]
            b.lathe([(.052, -.036), (.052, -.030), (.044, -.030)], m['steel'], 24, m=M)
            b.lathe(hb[:10] , m['white'], 24, m=M, sharp=80), b.lathe(hb[9:12], m['dark'], 24, m=M, sharp=80), b.lathe(hb[11:], m['red'], 24, m=M, sharp=80)
    # drawn sheets over the cabinet side and small notices, price cards on the shelves
    framed(b, c, P['aid'], 'y', (x1 - .001, 21.80, 1.62), .32, .46, -1)
    framed(b, c, P['chart'], 'x', (7.40, y0, 1.50), .92, .60, 1)
    for y in (22.75, 23.55, 24.35):                                          # three opal globes over the counter
        b.lathe([(0, 0), (.05, 0), (.045, .03), (.012, .04), (0, .04)][::-1] and [(.05, 0), (.045, -.03), (.012, -.04), (0, -.04)][::-1], m['dark'], 20, m=Matrix.Translation((7.95, y, CEIL)))
        b.tube([(7.95, y, CEIL - .03), (7.95, y, 3.22)], .004, m['dark'], 6)
        b.lathe([(0, -.13)] + [(.13 * math.cos(a), .13 * math.sin(a)) for a in np.linspace(-1.45, 1.25, 16)] + [(.036, .128), (0, .128)], kit.emissive('#ffd09a', 1.0, .15), 28, m=Matrix.Translation((7.95, y, 3.06)), sharp=80)
        b.light((7.95, y, 2.90), 125, (1.0, .64, .36), .10, 'SPOT', to=(0, 0, -1), spread=132)
        b.light((7.95, y, 2.88), 15, (1.0, .66, .38), .12)
        b.lathe([(.040, .115), (.042, .15), (.012, .17), (0, .17)], m['steel'], 20, m=Matrix.Translation((7.95, y, 3.06)))
    for x_, w_ in ((6.52, 1.5), (8.45, 1.3)):                                # the last of the dusk through the two windows
        b.light((x_, y1 - .02, 1.9), 4, (.42, .44, 1.0), (w_, 1.6), 'AREA', to=(0, -1, -.25), spread=150)
    b.light((X0 + .2, 23.9, 1.8), 3, (.62, .44, .95), (2.4, 1.8), 'AREA', to=(1, 0, -.35), spread=140)
    # a round duct under the ceiling, its straps and mouths; a cornice; a board over the near bench
    b.tube([(5.5, y1 - .30, 3.42), (x1, y1 - .30, 3.42)], .15, m['galv'], 28)
    for x in np.arange(5.9, x1, .85):
        b.lathe([(.151, 0), (.157, .003), (.157, .032), (.151, .035)], m['steel'], 28, axis='X', m=Matrix.Translation((x, y1 - .30, 3.42)))
        b.cyl((x + .017, y1 - .30, 3.56), .005, CEIL - 3.56, m['dark'], seg=8)
    b.lathe([(.15, 0), (.165, .01), (.165, .03), (.14, .03), (.13, .005), (0, .005)], m['galv'], 28, axis='X', m=Matrix.Translation((5.49, y1 - .30, 3.42)) @ Matrix.Diagonal((-1, 1, 1, 1)))
    for x in (6.5, 8.2):
        b.box(x - .16, x + .16, y1 - .36, y1 - .24, 3.245, 3.285, m['dsteel'], .004)
        for i in range(6):
            b.box(x - .15, x + .15, y1 - .352 + i * .019, y1 - .346 + i * .019, 3.238, 3.25, m['galv'], .001)
    for p_, q_, r_, s_ in ((X0 + .17, x1, y0, y0 + .035), (X0 + .17, x1, y1 - .035, y1), (x1 - .035, x1, y0, y1), (X0 + .16, X0 + .195, y0, y1)):
        b.box(p_, q_, r_, s_, CEIL - .075, CEIL - .005, m['cream'], .010)
    b.light((5.05, y1 - .42, CEIL - .03), 15, (1.0, .50, .36), (.7, .12), 'AREA', to=(0, .55, -1), spread=165)      # a slot of light over the stand's wall
    b.box(4.72, 5.38, y1 - .47, y1 - .37, CEIL - .020, CEIL - .010, kit.emissive('#f0b890', 1.0), .003)
    b.box(5.10, 5.82, y0 - .035, y0 - .010, FL, 2.14, kit.painted_metal('#7a7684', streaks=0, splash=0), .004)      # the service door from inside: leaf, frame, push bar, closer, plate
    for p_, q_, r_, s_ in ((5.04, 5.10, FL, 2.20), (5.82, 5.88, FL, 2.20), (5.04, 5.88, 2.14, 2.20)):
        b.box(p_, q_, y0 - .04, y0 + .018, r_, s_, m['skirt'], .004)
    b.tube([(5.16, y0 + .045, 1.12), (5.76, y0 + .045, 1.12)], .015, m['red'], 12)
    for x_ in (5.17, 5.75):
        b.box(x_ - .022, x_ + .022, y0 - .012, y0 + .05, 1.07, 1.17, m['dark'], .005)
    b.box(5.16, 5.76, y0 - .012, y0 - .004, FL + .03, FL + .22, m['steel'], .002)
    b.box(5.50, 5.72, y0 - .012, y0 + .03, 2.04, 2.10, m['dsteel'], .005)
    b.box(5.28, 5.64, y0, y0 + .035, 2.28, 2.41, halo_mat('exit2', (0, .22, .06), (0, .22, .06), 1.0, spec=0), .004)
    running_man(b, Matrix.Translation((5.50, y0 + .035, 2.295)) @ Matrix.Rotation(math.pi, 4, 'Z'), .10, halo_mat('exit_man2', (120, 190, 160), (120, 190, 160), .7, spec=0))
    M = Matrix.Translation((6.02, y0 + .10, FL + .42))                      # an extinguisher on its hook, by the service door
    b.lathe([(0, 0), (.070, 0), (.078, .015), (.078, .36), (.060, .42), (.022, .45), (.022, .48), (0, .48)], m['red'], 26, m=M)
    b.lathe([(.0785, .14), (.0785, .28)], kit.cardboard('#e8dcc8'), 26, m=M)
    b.box(-.016, .016, -.05, .05, .49, .515, m['dark'], .004, m=M)
    b.tube(kit.smooth_path([(.03, .02, .48), (.10, .03, .44), (.11, .03, .20), (.095, .02, .08)], 6), .010, m['rub'], 8, m=M)
    M = Matrix.Translation((4.98, 22.22, FL))                                # the umbrella stand
    b.lathe([(0, 0), (.12, 0), (.12, .46), (.112, .46), (.112, .02), (0, .02)], m['dsteel'], 28, m=M)
    for a, t_, col in ((.3, .07, '#31506a'), (2.3, .08, '#a83a34'), (4.2, .06, '#d8c8a8')):
        d_ = V((math.cos(a) * t_, math.sin(a) * t_, .78))
        b.lathe([(.006, 0), (.030, .30), (.026, .52), (.010, .60), (.007, .78)], kit.fabric(col, thin=0), 12, m=M @ Matrix.Translation((-d_.x * .4, -d_.y * .4, .03)) @ d_.to_track_quat('Z', 'Y').to_matrix().to_4x4(), rib=lambda t, z: 1 + .12 * math.cos(6 * t))
        b.tube(kit.smooth_path([d_ * 1.0 + V((-d_.x * .4, -d_.y * .4, .03)), d_ * 1.07 + V((-d_.x * .4, -d_.y * .4, .05)), d_ * 1.06 + V((.05, 0, .04)), d_ * 1.0 + V((.055, 0, .0))], 5), .008, m['wood'], 8, m=M)
    b.box(6.2, 6.8, 24.9, 25.5, CEIL - .020, CEIL - .006, m['white'], .006)     # the ceiling's air grille
    for i in range(9):
        b.box(6.24, 6.76, 24.95 + i * .058, 24.985 + i * .058, CEIL - .026, CEIL - .018, m['dark'], .001)
    for i_ in range(2):                                                      # the board over the shelves, its two little lamps
        pr.quad(('menu', 'menu2')[i_], (x1 - .022, 24.55 - i_ * .86, 2.76), (0, -.84, 0), (0, 0, .47))
    b.box(x1 - .020, x1, 22.83, 24.57, 2.74, 3.25, m['wood_d'], .006)
    for y_ in (23.28, 24.13):
        b.tube(kit.smooth_path([(x1, y_, 3.33), (x1 - .10, y_, 3.40), (x1 - .20, y_, 3.36)], 5), .006, m['dark'], 8)
        b.lathe([(.035, 0), (.030, .03), (.012, .06), (0, .062)], m['dark'], 16, m=Matrix.Translation((x1 - .205, y_, 3.315)))
        b.light((x1 - .20, y_, 3.30), 6, (1.0, .70, .42), .03, 'SPOT', to=(.35, 0, -1), spread=100)
    for x_ in (6.80, 8.04):                                                  # two sconces on the near wall: a pool above, a pool below
        b.box(x_ - .035, x_ + .035, y0 - .002, y0 + .016, 2.02, 2.16, m['steel'], .006)
        b.tube([(x_, y0 + .01, 2.09), (x_, y0 + .075, 2.09)], .009, m['steel'], 10)
        b.lathe([(.050, -.085), (.052, -.08), (.052, .08), (.050, .085)], m['red'], 28, m=Matrix.Translation((x_, y0 + .085, 2.09)), sharp=40)
        for s_ in (-1, 1):
            b.lathe([(0, s_ * .070), (.047, s_ * .070)][::s_], kit.emissive('#ffdca8', 2.0), 20, m=Matrix.Translation((x_, y0 + .085, 2.09)))
            b.light((x_, y0 + .095, 2.09 + s_ * .09), 13, (1.0, .64, .36), .03, 'SPOT', to=(0, -.16, s_), spread=104)
    b.light((X0 + .30, 23.9, 2.25), 34, (1.0, .50, .30), (2.3, .3), 'AREA', to=(-1, 0, -.95), spread=110)      # the hall's glow through the glass, on the paving
    for q_ in ((11.0, 24.6), (11.0, 22.9)):                                  # a little warmth under the back rooms' ceilings
        b.light((*q_, 3.25), 7, (1.0, .78, .70), .2)
    # papers
    cs, sn = math.cos(.3), math.sin(.3)
    o = V((6.50, y0 + .84, FL + .434))
    M = Matrix.Translation(o) @ Matrix.Rotation(.3, 4, 'Z')
    b.box(-.105, .105, -.145, .145, 0, .008, kit.cardboard('#e4ded0'), .002, m=M)
    pr.quad('paper', M @ V((-.1, -.14, .0086)), M.to_3x3() @ V((.2, 0, 0)), (M.to_3x3() @ V((0, .28, 0))))
    b.lathe([(0, 0), (.034, 0), (.040, .075), (.036, .075), (.031, .006), (0, .006)], m['white'], 22, m=Matrix.Translation(o + V((-.155, .05, 0))))
    pr.quad('form', (7.70, 23.62, zt + .0125), (0, -.16, 0), (.22, 0, 0))
    for i, (x, z) in enumerate(((6.72, 1.50), (6.56, 1.53), (6.40, 1.49), (6.64, 1.74), (6.47, 1.72))):
        pr.quad('note%d' % (i % 6), (x, y0 + .005, z), (-.135, 0, 0), (0, 0, .187))
        b.cyl((x - .067, y0 + .002, z + .178), .005, .006, m['red'], axis='Y', seg=8)
    pr.done(c)
    ob = b.done(coll=c)
    for o in ob.children:                                                    # the stand's spots light their wall and nothing else: no fill in the room
        if o.type == 'LIGHT' and (o.data.energy in (260.0, 560.0, 300.0, 15.0)):
            o.data.cycles.max_bounces = 0
    f = dict(coll=c)
    kit.potted_plant(1.05, .17, kind='bush', pot='#c8bcae', at=(5.34, y0 + .52, FL), seed=3, **f)
    kit.potted_plant(1.15, .18, kind='bush', pot='#8a3a30', at=(8.98, y0 + .50, FL), seed=8, **f)
    kit.potted_plant(.46, .085, kind='bush', pot='#4a6a6a', at=(x1 + .36, 23.17, FL + 1.02), seed=21, **f)
    kit.potted_plant(.42, .08, kind='bush', pot='#d8ccc0', at=(8.10, 24.42, zt), seed=12, **f)
    kit.potted_plant(.40, .08, kind='bonsai', pot='#3a4a5a', at=(6.1, y1 - .17, FL + .615), seed=5, **f)
    kit.potted_plant(.50, .09, kind='bush', pot='#c8a070', flowers='#e07a7a', at=(6.95, y1 - .17, FL + .615), seed=6, **f)
    kit.potted_plant(.45, .09, kind='tall', pot='#b85a48', at=(8.5, y1 - .17, FL + .615), seed=7, **f)
    kit.wooden_door(.74, 2.12, style='half', mat=m['red_wood'], glass_mat=kit.glass(kind='frosted'), at=(x1, 25.335, FL), face='-X', **f)
    return ob


# ------------------------------------------------------------------------------------------------ far side, back, roof
def downpipe(c, x, y, face):
    """a rain pipe with its hopper under the band, its offset and its shoe"""
    m = mats()
    kit.pipes([[(0, -.075, 4.06), (0, -.075, .42), (0, -.17, .30)]], r=.045, mat=m['galv'], at=(x, y, 0), face=face, coll=c)
    g = kit.Build('center_hopper', 15)
    g.prism([(-.13, 4.30), (.13, 4.30), (.13, 4.20), (.055, 4.05), (-.055, 4.05), (-.13, 4.20)], .16, m['galv'], .006)
    g.box(-.14, .14, -.17, 0, 4.285, 4.31, m['galv'], .005)
    g.box(-.05, .05, -.11, .0, 4.305, 4.375, m['galv'], .006)
    for z in (1.1, 2.3, 3.5):
        g.box(-.065, .065, -.03, 0, z, z + .03, m['dsteel'], .004)
    g.done((x, y, 0), face, c)


def far_and_back(c):
    m = mats()
    f = dict(coll=c, face='+Y')
    for x0, z0, x1, z1 in FWIN:
        kit.window(x1 - x0, z1 - z0, 2 if x1 - x0 < 1.62 else 3, 1, frame=m['frame'], glass_mat=m['glass2'], at=((x0 + x1) / 2, YF, z0), sliding=False, curtain=None, **f)
    for x0, z0, x1, z1 in FWIN:
        b2 = kit.Build('center_spill', 18)
        b2.cyl((0, .1, 0), .002, .002, m['dark'], seg=4)
        b2.light((0, -.10, .7), 20 if x0 < 10 else 9, (1.0, .56, .28), (x1 - x0 - .2, 1.1), 'AREA', to=(0, -1, -.55), spread=120)
        b2.done(((x0 + x1) / 2, YF, z0), '+Y', c)
    kit.awning(3.75, .5, .22, '#7a1a28', at=(7.42, YF + .002, 2.86), valance=.12, seed=2, **f)
    downpipe(c, 9.72, YF, '+Y')
    kit.vent(.32, .32, at=(12.2, YF + .002, 3.4), **f)
    g = kit.Build('center_far_sign', 13)
    nw = kit.concrete('#86808a', vary=.08, grime=.3, streaks=.1, splash=0)       # one block newer than its neighbours
    g.box(7.885, 8.855, YF - .01, YF + .0035, 3.105, 3.715, nw, .004)
    emblem(g, Matrix.Translation((11.1, YF + .03, 3.52)) @ Matrix.Rotation(math.pi, 4, 'Z') @ Matrix.Rotation(math.pi / 2, 4, 'X'), .42, .035)
    g.box(11.0, 11.2, YF, YF + .035, 3.35, 3.7, m['dsteel'], .004)
    g.box(4.98, 5.44, YF + .002, YF + .06, 1.30, 1.96, m['dsteel'], .008)        # a glazed notice case
    g.box(5.02, 5.40, YF + .055, YF + .064, 1.34, 1.92, kit.cardboard('#9a8a70'), .002)
    pf = Prints()
    for i, (x_, z_, w_) in enumerate(((5.20, 1.655, .145), (5.375, 1.665, .135), (5.19, 1.385, .13), (5.38, 1.37, .15), (5.215, 1.60, .0))):
        if w_:
            pf.quad('note%d' % (5 - i), (x_, YF + .0665 + .001 * i, z_), (-w_, 0, .006 * (-1) ** i), (.006 * (-1) ** i, 0, w_ * 1.38))
            g.cyl((x_ - w_ / 2, YF + .066, z_ + w_ * 1.30), .006, .006, m['red'], axis='Y', seg=8)
    pf.done(c)
    g.box(5.02, 5.40, YF + .072, YF + .076, 1.34, 1.92, m['glass2'], 0)
    g.done(coll=c)
    kit.wall_lamp('cone', at=(5.21, YF + .002, 2.45), watts=42, **f)
    kit.wall_lamp('cone', at=(11.1, YF + .002, 4.18), watts=15, reach=.30, **f)
    kit.pipes([[(3.49, -.035, 4.02), (-2.4, -.035, 4.02), (-2.4, -.035, 4.15)], [(3.49, -.035, 4.02), (3.49, -.035, 2.6)]], r=.012, at=(8.7, YF, 0), **f)
    b = dict(coll=c, face='+X')
    y0, z0, y1, z1 = BDOOR
    kit.wooden_door(y1 - y0, z1 - .26, style='half', mat=kit.painted_metal('#4a3038', streaks=.5), glass_mat=m['glass2'], at=(XB, (y0 + y1) / 2, .26), **b)
    g = kit.Build('center_door_curtain', 17)
    g.sheet(lambda u, v: ((u - .5) * .74, .075 + .012 * np.sin(u * 46) * (1 - .5 * v), 1.05 + v * .78), 60, 6, kit.fabric('#d8c8a8', thin=.5), .0015)
    g.tube([(-.40, .075, 1.835), (.40, .075, 1.835)], .005, m['steel'], 8)
    g.done((XB, (y0 + y1) / 2, .26), '+X', c)
    kit.step(1.25, .42, .13, at=(XB, (y0 + y1) / 2, .135), **b)
    kit.wall_lamp('cone', at=(XB + .002, y1 + .25, 2.5), watts=14, **b)
    for q0, r0, q1, r1 in BWIN:
        kit.window(q1 - q0, r1 - r0, 2, 1, frame=m['dsteel'], glass_mat=m['glass'], at=(XB, (q0 + q1) / 2, r0), curtain='#8a5a4a', hood=True, **b)
    kit.awning(1.25, .6, .18, '#7a1a28', at=(XB + .002, (y0 + y1) / 2, 2.72), valance=.10, **b)
    kit.ac_unit(colour=m['ac'], stand='feet', at=(XB + .08, 24.45, .20), seed=5, **b)
    kit.ac_unit(.72, .5, .28, colour=m['ac'], at=(XB, 23.35, 3.0), seed=6, **b)
    kit.pipes([[(0, -.05, .5), (0, -.05, 1.0), (.72, -.05, 1.0), (.72, -.05, 3.9)], [(.10, -.05, .5), (.10, -.05, .92), (.80, -.05, .92), (.80, -.05, 3.9)]], r=.02, mat=m['galv'], at=(XB, 24.95, 0), **b)
    downpipe(c, XB, YN + .25, '+X')
    kit.pipes([[(0, -.14, 2.62), (0, -.14, 4.9), (0, .1, 5.15), (0, .1, 5.55)]], r=.085, elbow=.18, mat=m['galv'], at=(XB, 25.85, 0), **b)
    kit.electric_meter(at=(XB + .002, 23.55, 1.75), **b)
    g = kit.Build('center_duct', 16)                                         # the duct's box on the wall, its flange, its straps
    g.box(-.17, .17, -.27, 0, 2.28, 2.60, m['galv'], .010)
    g.lathe([(.086, 0), (.125, .002), (.125, .012), (.090, .014), (.088, .05)], m['galv'], 26, m=Matrix.Translation((0, -.14, 2.598)))
    for q_ in (-.13, .13):
        for z_ in (2.32, 2.56):
            g.cyl((q_, -.272, z_), .009, .006, m['steel'], axis='Y', seg=6)
    for i_ in range(7):
        g.box(-.12, .12, -.276, -.268, 2.345 + i_ * .028, 2.357 + i_ * .028, m['dark'], .001)
    for z_ in (3.0, 3.9, 4.25):
        g.lathe([(.086, 0), (.092, .002), (.092, .028), (.086, .030)], m['dsteel'], 26, m=Matrix.Translation((0, -.14, z_)))
        g.box(-.02, .02, -.06, 0, z_, z_ + .03, m['dsteel'], .003)
    g.done((XB, 25.85, 0), '+X', c)
    for i, (y, h, s) in enumerate(((23.35, .0, 1), (23.35, .275, 2), (23.82, 0, 3))):
        kit.crate(kind='plastic', mat=('#8a3a34', '#3a4a6a', '#8a7a3a')[i], at=(XB + .32, y, .19 + h), seed=s, **b)
    g = kit.Build('center_bins', 11)
    for i, col in enumerate(('#2e4a44', '#3a3f58')):
        M = Matrix.Translation((XB + .42, 25.35 + i * .52 - .1, .17))
        mt = kit.plastic(col, grime=.9, wear=.4, streaks=.4)
        g.lathe([(0, 0), (.17, 0), (.175, .02), (.215, .58), (.225, .59), (.225, .62), (.21, .62)], mt, 26, m=M)
        g.lathe([(.235, .60), (.238, .625), (.20, .665), (.06, .69), (.0, .69)], mt, 26, m=M)
        g.tube(kit.smooth_path([(-.07, 0, .685), (-.05, 0, .725), (.05, 0, .725), (.07, 0, .685)], 4), .009, mt, 8, m=M)
    g.done(coll=c)


def roof(c):
    m = mats()
    b = kit.Build('center_roof', 12)
    x0, x1, y0, y1 = X0 + .22, XB - .22, YN + .22, YF - .22
    b.box(x0, x1, y0, y1, CEIL + .05, ZR - .02, m['joint'], 0)
    n = 8
    for i in range(n):                                                       # felt in lapped lengths, turned up at its edges
        a0, a1 = x0 + (x1 - x0) * i / n, x0 + (x1 - x0) * (i + 1) / n
        b.box(a0 - .03, a1, y0, y1, ZR - .03 + .004 * (i % 2), ZR + .004 * (i % 2), m['membrane'], .003, along=1)
    for p, q, r, s in ((x0, x1, y0 + .05, y0 + .09), (x0, x1, y1 - .09, y1 - .05), (x0 + .05, x0 + .09, y0, y1), (x1 - .09, x1 - .05, y0, y1)):
        b.box(p, q, r, s, ZR - .01, ZR + .13, m['lap'], .012)
        b.box(p, q, r - .004, s + .004, ZR + .125, ZR + .14, m['galv'], .002)
    # the hatch, its kerb and ladder rail
    hx, hy = 10.9, 22.6
    b.box(hx - .45, hx + .45, hy - .45, hy + .45, ZR, ZR + .30, m['membrane'], .012)
    b.box(hx - .49, hx + .49, hy - .49, hy + .49, ZR + .30, ZR + .37, m['galv'], .010)
    b.box(hx - .40, hx + .40, hy - .40, hy + .40, ZR + .36, ZR + .40, m['galv'], .012)
    b.tube(kit.smooth_path([(hx - .1, hy - .5, ZR + .33), (hx - .1, hy - .55, ZR + .33), (hx + .1, hy - .55, ZR + .33), (hx + .1, hy - .5, ZR + .33)], 3), .008, m['steel'], 8)
    for q in (-.40, .40):
        b.tube(kit.bend_path([(hx + .55, hy + q, ZR), (hx + .55, hy + q, ZR + .95), (hx - .1, hy + q, ZR + .95), (hx - .1, hy + q, ZR + .40)], .1), .017, m['galv'], 10)
    for x, y in ((9.3, 24.9), (6.4, 24.6)):                                  # two soil pipes with their cowls
        b.lathe([(.09, 0), (.06, .03), (.045, .05), (.045, .42), (.08, .43), (.085, .47), (.05, .52), (0, .53)], m['galv'], 20, m=Matrix.Translation((x, y, ZR)))
    b.lathe([(.26, 0), (.26, .03), (.17, .05), (.17, .24), (.30, .27), (.31, .33), (.20, .43), (0, .46)], m['galv'], 28, m=Matrix.Translation((8.2, 22.3, ZR)))
    for x in np.arange(6.95, 8.9, .62):                                      # sleepers under the units, their pipes in a tray
        for y in (23.45, 24.05):
            b.box(x - .05, x + .05, y - .05, y + .35, ZR, ZR + .09, m['step'], .008)
    for yy in np.arange(y0 + .5, y1, .9):                                    # the felt's laps, sealed
        b.box(x0, x1, yy, yy + .045, ZR + .004, ZR + .0115, m['lap'], .002)
    b.tube(kit.bend_path([(9.0, 24.3, ZR + .05), (9.0, 25.5, ZR + .05), (10.2, 25.5, ZR + .05), (10.2, 25.5, ZR - .02)], .08), .020, m['galv'], 10)
    for p in ((9.0, 24.7), (9.0, 25.2), (9.5, 25.5)):
        b.box(p[0] - .05, p[0] + .05, p[1] - .05, p[1] + .05, ZR, ZR + .032, m['step'], .005)
    b.cyl((5.9, y1 - .24, ZR), .09, .012, m['dsteel'], seg=20)
    for cx_, cy_, rx_, ry_, ph in ((6.15, y1 - .46, .95, .42, .3), (11.7, y0 + .45, .7, .34, 1.9)):       # puddles round the drains, a dirt ring at their edge
        for k_, mt_, zz in ((1.07, kit.surface('silt', (.060, .052, .056), rough=.95, spec=.1, bump=.3, wear=0, grime=0, streaks=0, splash=0), .0125),
                            (1.0, kit.surface('roof_water', (.55, .52, .60), rough=.04, rough_var=.02, spec=.9, metal=.75, bump=0, wear=0, grime=0, streaks=0, splash=0, vary=.05), .0135)):
            pts = [(cx_ + rx_ * k_ * math.cos(t) * (1 + .16 * math.sin(3 * t + ph) + .08 * math.sin(7 * t + ph * 2)), cy_ + ry_ * k_ * math.sin(t) * (1 + .14 * math.sin(2 * t + ph) + .07 * math.sin(5 * t))) for t in np.linspace(0, 2 * math.pi, 73)[:-1]]
            pts = [(min(max(px, x0 + .1), x1 - .1), min(max(py, y0 + .1), y1 - .1), ZR + zz) for px, py in pts]
            b.add(pts, [list(range(len(pts)))], mt_)
    rn = np.random.default_rng(3)                                            # grit and fallen petals gathered along the parapet
    stones = [m['step'], m['lap'], kit.stone('#4a4448')]
    for i in range(520):
        side = rn.integers(0, 4)
        t_, o_ = rn.random(), abs(rn.normal(0, .13)) + .11
        px, py = ((x0 + t_ * (x1 - x0), y0 + o_), (x0 + t_ * (x1 - x0), y1 - o_), (x0 + o_, y0 + t_ * (y1 - y0)), (x1 - o_, y0 + t_ * (y1 - y0)))[side]
        q_ = rn.uniform(.006, .017)
        b.box(-q_, q_, -q_ * .8, q_ * .8, 0, q_ * 1.1, stones[i % 3], q_ * .4, jit=q_ * .3, m=Matrix.Translation((px, py, ZR + .006)) @ Matrix.Rotation(rn.random() * 6, 4, 'Z'))
    PT, FT = [], []
    for i in range(1100):
        if i % 3:
            side = rn.integers(0, 4)
            t_, o_ = rn.random(), abs(rn.normal(0, .22)) + .10
            px, py = ((x0 + t_ * (x1 - x0), y0 + o_), (x0 + t_ * (x1 - x0), y1 - o_), (x0 + o_, y0 + t_ * (y1 - y0)), (x1 - o_, y0 + t_ * (y1 - y0)))[side]
        else:
            px, py = rn.uniform(x0 + .1, x1 - .1), rn.uniform(y0 + .1, y1 - .1)
        a_, q_ = rn.random() * 6.3, rn.uniform(.011, .019)
        k_ = len(PT)
        for dx, dy in ((-1, 0), (-.2, .62), (.9, .35), (.9, -.35), (-.2, -.62)):
            PT.append((px + q_ * (dx * math.cos(a_) - dy * math.sin(a_)), py + q_ * (dx * math.sin(a_) + dy * math.cos(a_)), ZR + .0165 + rn.uniform(0, .005)))
        FT.append(tuple(range(k_, k_ + 5))[::-1])
    raw_mesh('center_petals', PT, FT, kit.fabric('#d88a98', thin=.3, grime=0), c, smooth=False)
    for dx_ in (0, .055):                                                    # the units' lagged pipes, side by side, to a sleeve
        b.tube(kit.bend_path([(7.02, 24.30 + dx_, ZR + .30), (6.86 - dx_, 24.30 + dx_, ZR + .30), (6.86 - dx_, 24.30 + dx_, ZR + .055), (6.86 - dx_, 22.75, ZR + .055), (10.05, 22.75 - dx_, ZR + .055), (10.05, 22.75 - dx_, ZR - .01)], .07), .021, m['rub'] if dx_ else m['ac'], 10)
    b.box(9.95, 10.16, 22.60, 22.86, ZR, ZR + .13, m['galv'], .012)
    for p in ((6.83, 23.9), (6.83, 23.2), (7.4, 22.72), (8.9, 22.72), (9.6, 22.72)):
        b.box(p[0] - .09, p[0] + .09, p[1] - .09, p[1] + .09, ZR, ZR + .032, m['step'], .006)
    b.cyl((11.9, y0 + .28, ZR), .09, .012, m['dsteel'], seg=20)
    ob = b.done(coll=c)
    f = dict(coll=c)
    kit.ac_unit(.92, .72, .34, colour=m['ac'], stand=None, at=(7.35, 24.12, ZR + .09), face='-Y', seed=7, **f)
    kit.ac_unit(.92, .72, .34, colour=m['ac'], stand=None, at=(8.42, 24.12, ZR + .09), face='-Y', seed=8, **f)
    kit.pipes([[(7.9, 24.0, ZR + .25), (8.0, 24.3, ZR + .25), (8.0, 24.3, ZR + .05), (9.0, 24.3, ZR + .05)]], r=.018, mat=m['galv'], **f)
    return ob


def build(collection, ground_too=False):
    """the building alone, in the collection given: its objects, materials and lamps, no camera, sky, people nor ground.
    ground_too: also its ramp of pavers and the alley's ground (x 3.42 to 14.2, y 18.3 to 27.2)"""
    c = collection
    mats.m = None                                                            # (a scene emptied since the last call has lost them)
    shell(c), drips(c), awning(c), door(c), wall_lights(c), sign(c), alley(c), screen(c)
    furnish(c, hall(c))
    far_and_back(c), roof(c)
    if ground_too:
        ground(c)
    return c


# ------------------------------------------------------------------------------------------------ the stand-in street, for the stills
def context(front):
    """the neighbours, roughly: for the light they stop and the painted view they close. Never exported."""
    c = bpy.data.collections.new('context_front' if front else 'context_free')
    bpy.context.scene.collection.children.link(c)
    b = kit.Build('ctx', 20)
    pv = mats()['pave']
    w, l = .20, .46
    for i in range(2):
        for j in range(-20 if front else -6, int((9.0) / l) + 1):
            y0 = 18.3 + (j + (i % 3) / 3) * l
            b.box(2.97 + i * .225 + .003, 2.97 + (i + 1) * .225 - .003, y0 + .003, y0 + l - .003, .09, .15, pv, .006, .001, 1)
    for j in range(-14 if front else -4, 10):
        b.box(2.80, 2.965, 18.3 + j * .9 + .003, 19.2 + j * .9 - .003, 0, .153, kit.concrete('#4c4656', wet=.5), .016, .002)
    kb = kit.concrete('#4c4656', wet=.4)                                    # the kerb round the block
    for i in range(13):
        b.box(2.80 + i * .9, 3.70 + i * .9 - .006, 27.2, 27.36, 0, .153, kb, .016, .002)
        if not front:
            b.box(14.2, 14.36, 15.5 + i * .9, 16.4 + i * .9 - .006, 0, .153, kb, .016, .002)
    b.box(2.9, 3.42, 6 if front else 14.5, 27.2, 0, .09, mats()['pave_bed'], 0)
    if front:
        for i in range(5):
            for j in range(-20, 0):
                y0 = 18.3 + (j + (i % 3) / 3) * l
                b.box(3.42 + i * w + .003, 3.42 + (i + 1) * w - .003, y0 + .003, min(18.3, y0 + l) - .003, .09, .15, pv, .006, .001, 1)
        b.box(3.42, 5, 6, 18.3, 0, .09, mats()['pave_bed'], 0)
        nb = kit.plaster('#3a4258', streaks=.5)
        b.box(4.62, 12, 10.5, 18.19, .0, 9.0, nb, .01)
        b.tube([(4.60, 18.14, .15), (4.60, 18.14, 9)], .035, kit.painted_metal('#4a4e62'), 10)
        D = 31.0                                                             # the house across the cross street, read on the painting
        q = lambda px, py, d=D: kit.on_depth(px, py, d)
        hs, hd = kit.aged_boards('#3a3e58', wear=.2), kit.painted_wood('#23263c')
        def bar(x0, y0, x1, y1, mt, d0=.0, d1=.10):
            a_, b_ = q(x0, y1), q(x1, y0)
            b.box(a_.x, b_.x, D - d1, D - d0, a_.z, b_.z, mt, .004)
        for i in range(40):
            z_ = .15 + i * .155
            b.box(-3.5, 9.5, D, D + .1, z_, z_ + .149, hs, .004)
        b.box(-3.5, 9.5, D + .05, D + 4, .1, 6.3, hd, 0)
        ap = q(832, 437)
        for s_ in (-1, 1):                                                   # its gable and tiled verge
            b.prism([(ap.x, 6.2), (ap.x + s_ * 4.6, 6.2), (ap.x, ap.z)], .1, hs, .003, m=Matrix.Translation((0, D + .1, 0)))
            b.tube([(ap.x, D - .25, ap.z), (ap.x + s_ * 2.1, D - .25, ap.z - 1.02), (ap.x + s_ * 4.6, D - .25, ap.z - 2.0)], .11, kit.kawara('#5a6088'), 10)
        pane = kit.emissive((838, 515, 856, 532), 1.0)
        bar(806, 494, 860, 536, hd), bar(808, 499, 857, 533, pane, .1, .12)
        for px in (808, 831, 856):
            bar(px, 496, px + 2, 535, hd, .1, .16)
        for px in range(810, 858, 5):
            bar(px, 500, px + 1.4, 533, kit.emissive('#a84a48', .9), .12, .125)
        for py in (517, 531):
            bar(800, py, 866, py + 1.4, kit.painted_wood('#3c4468'), .5, .56)
        for px in range(802, 866, 6):
            bar(px, 518, px + 1, 532, kit.painted_wood('#3c4468'), .5, .56)
        bar(790, 545, 870, 547, kit.painted_wood('#3c4468'), .6, .7)
        for px in range(794, 870, 9):
            bar(px, 546, px + 2, 562, kit.painted_wood('#343a5c'), .6, .7)
        bar(780, 562, 870, 568, hd, .2, .9), bar(780, 574, 870, 578, hd, .1, .3)
        bar(839, 580, 860, 607, kit.emissive((840, 585, 858, 604), 1.0), .1, .12)
        for px in range(838, 862, 3):
            bar(px + 1.5, 580, px + 2.9, 607, kit.emissive('#7a4a62', .9) if px % 2 else hd, .12, .15)
        bar(838, 607, 862, 634, kit.painted_wood('#2c3050'), .1, .16), bar(780, 634, 871, 641, hd, .1, .3), bar(780, 642, 871, 643.2, kit.painted_wood('#6a6080'), .1, .4)
        b.box(-4, 9, 29.3, 30.6, 0, .30, kit.concrete('#3a3e58', streaks=0), .02)
        rn = np.random.default_rng(4)                                        # the blossom behind the roof: petals in clumps
        N = 9000
        cl = np.stack([rn.uniform(.5, 14, 170), rn.uniform(33, 36, 170), rn.uniform(5.2, 14, 170)], 1)
        ctr = cl[rn.integers(0, 170, N)] + rn.normal(0, 1, (N, 3)) * (.50, .3, .34)
        u_, w_ = rn.normal(0, 1, (N, 3)), rn.normal(0, 1, (N, 3))
        u_ /= np.linalg.norm(u_, axis=1)[:, None]
        w_ = np.cross(u_, w_)
        w_ /= np.linalg.norm(w_, axis=1)[:, None]
        sz = rn.uniform(.05, .13, (N, 1))
        P_ = np.stack([ctr + sz * (i * u_ + j * w_) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))], 1)
        for k_, col in enumerate(('#a8505e', '#64304a', '#cc6a72', '#4a2840')):
            p_ = P_[k_::4].reshape(-1, 3)
            raw_mesh('ctx_petals', p_, [tuple(range(4 * i, 4 * i + 4)) for i in range(len(p_) // 4)], kit.emissive(col, .6), c, smooth=False)
        b.box(-2, 16, 36.8, 36.9, 3, 16, kit.emissive('#3c2238', .7), 0)
        for i in range(9):
            x_ = 1 + i * 1.4
            b.tube(kit.smooth_path([(x_, 35, 4), (x_ + .5, 34.6, 7), (x_ + 1.6, 34.4, 8.6), (x_ + 2.9, 34.3, 11)], 5), .09, kit.emissive('#1c121e', .5), 6)
    else:                                                                    # dark roofs far round it, a few lit panes
        import random
        q = random.Random(12)
        ms, wn = [kit.plaster(h_, splash=0) for h_ in ('#4a4060', '#5a4668', '#3c3654')], kit.emissive('#d08a5a', .7)
        for i in range(70):
            a_, R_ = i / 70 * 2 * math.pi + q.uniform(-.03, .03), q.choice((30, 36, 44)) + q.uniform(-2, 2)
            w_, h_ = q.uniform(4, 7.5), q.uniform(3, 6)
            M = Matrix.Translation((8.7 + R_ * math.cos(a_), 23.7 + R_ * math.sin(a_), 0)) @ Matrix.Rotation(a_ - math.pi / 2, 4, 'Z')
            b.box(-w_ / 2, w_ / 2, 0, 3, 0, h_, ms[i % 3], .02, m=M)
            b.prism([(-w_ / 2 - .3, h_), (w_ / 2 + .3, h_), (q.uniform(-.5, .5), h_ + 1.5)], 3.4, ms[i % 3], .02, m=M @ Matrix.Translation((0, 3.2, 0)))
            for k_ in range(3):
                if q.random() < .4:
                    x_ = q.uniform(-w_ / 2 + .5, w_ / 2 - .8)
                    b.box(x_, x_ + .5, -.02, .0, h_ * .55, h_ * .55 + .6, wn, 0, m=M)
    b.done(coll=c)
    if front:
        kit.road(130, 130, wet=.25, puddles=.05, at=(8, -42, -.004), coll=c)
    else:
        g = kit.Build('ctx_road', 21)
        g.sheet(lambda u, v: ((u - .5) * 130 + 8, (v - .5) * 130 + 23, 0 * u - .004), 1, 1, kit.surface('ctx_asphalt', kit.hexcol('#34323e'), rough=.62, rough_var=.2, spec=.35, bump=.5, wear=0, grime=0, streaks=0, splash=0, vary=.4, wet=.55), edge=False)
        g.done(coll=c)
        for y_ in range(-2, 6):
            kit.marking(.13, 4.4, at=(1.9, 14.5 + y_ * 4.5 if y_ < 3 else 200, 0), coll=c)
        for x_ in range(6):
            kit.marking(.42, 2.6, at=(-2.2 + x_ * .82, 29.4, 0), coll=c)
    return c


# ------------------------------------------------------------------------------------------------ the light web version
def export(part, path):
    """the .glb: the kit's plain colours, with our drawn sheets and the screen kept as pictures, each object under its own name; without the films
    of dirt, the glints and the small litter, which only the render can show"""
    skip = ('center_drips', 'center_rust', 'center_glints', 'center_petals', 'center_petals_ground')
    obs = [o for o in kit._objects(part) if o.name.split('.')[0] not in skip]
    pic = {}
    for m in {m for o in obs if o.type == 'MESH' for m in o.data.materials if m}:
        t = [n for n in m.node_tree.nodes if n.type == 'TEX_IMAGE' and n.image]
        if t:
            pic[m.name] = bpy.data.images.get('center_screen_byte') if t[0].image.name == 'screen_center' else t[0].image
    lit = {n for n in pic if 'screen' in n}
    made = {}

    def simple(m):
        if m.name in made:
            return made[m.name]
        q = made[m.name] = bpy.data.materials.new(m.name.replace('kit_', 'web_') + '_w')
        q.use_nodes = True
        g = kit.Nodes(q.node_tree)
        b = next(n for n in q.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
        b.inputs['Roughness'].default_value, b.inputs['Metallic'].default_value = m.get('kit_rough', .6), m.get('kit_metal', 0.0)
        if m.name in pic:
            t = g.n('ShaderNodeTexImage')
            t.image = pic[m.name]
            if m.name in lit:
                b.inputs['Base Color'].default_value = (.02, .02, .03, 1)
                g.set(b.inputs['Emission Color'], t.outputs[0])
                b.inputs['Emission Strength'].default_value = 1.0
            else:
                g.set(b.inputs['Base Color'], t.outputs[0])
            return q
        em = m.get('kit_emit')
        if em is not None and len(em):
            k = max(max(em), 1e-3)
            b.inputs['Emission Color'].default_value, b.inputs['Emission Strength'].default_value = (*[v / k for v in em], 1), k
        if m.get('kit_glass'):
            b.inputs['Alpha'].default_value = .18
        g.set(b.inputs['Base Color'], g.mix(1.0, tuple(m.get('kit_colour') or m.diffuse_color[:3]), g.n('ShaderNodeVertexColor', layer_name='Color').outputs['Color'], 'MULTIPLY'))
        return q
    bpy.ops.object.select_all(action='DESELECT')
    names, twin = {o: o.name for o in obs}, {}
    for o in obs:
        o.name = 'src_' + o.name
    for o in obs:
        c = o.copy()
        bpy.context.scene.collection.objects.link(c)
        c.name, twin[o] = names[o], c
        if o.type == 'MESH':
            me = c.data = o.data.copy()
            me.name = names[o]
            n = len(me.vertices)
            if 'ktone' in me.attributes:
                t = np.empty(n, np.float32)
                me.attributes['ktone'].data.foreach_get('value', t)
                k = .72 + .28 * t
                me.color_attributes.new('Color', 'FLOAT_COLOR', 'POINT').data.foreach_set('color', np.stack([k, k, k, np.ones_like(k)], 1).astype(np.float32).ravel())
            for nm in ('kc', 'ktone', 'kon', 'kedge', 'sph'):
                if nm in me.attributes:
                    me.attributes.remove(me.attributes[nm])
            for i, m in enumerate(me.materials):
                if m:
                    me.materials[i] = simple(m)
        c.select_set(True)
    for o, c in twin.items():
        if o.parent in twin:
            c.parent, c.matrix_parent_inverse = twin[o.parent], o.matrix_parent_inverse
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=os.path.abspath(path), export_format='GLB', use_selection=True, export_yup=True, export_lights=True)
    for c in twin.values():
        bpy.data.objects.remove(c)
    for o, n in names.items():
        o.name = n
    slim(path)


def slim(path):
    """colours and normals from floats to bytes, read without any decoder (KHR_mesh_quantization)"""
    import json
    import struct
    b = open(path, 'rb').read()
    n = struct.unpack('<I', b[12:16])[0]
    g, B = json.loads(b[20:20 + n]), b[28 + n:]
    col = {p['attributes']['COLOR_0'] for m in g['meshes'] for p in m['primitives'] if 'COLOR_0' in p['attributes']}
    data = [B[v.get('byteOffset', 0):v.get('byteOffset', 0) + v['byteLength']] for v in g['bufferViews']]
    for i in col:
        a = g['accessors'][i]
        w = 3 if a['type'] == 'VEC3' else 4
        if a['componentType'] != 5126:
            continue
        x = np.frombuffer(data[a['bufferView']], np.float32).reshape(-1, w)[:, :3]
        x = np.concatenate([x, np.ones((len(x), 1))], 1)
        data[a['bufferView']] = np.clip(np.round(x * 255), 0, 255).astype(np.uint8).tobytes()
        a.update(type='VEC4', componentType=5121, normalized=True)
        a.pop('min', None), a.pop('max', None)
    for i in {p['attributes']['NORMAL'] for m in g['meshes'] for p in m['primitives']}:
        a = g['accessors'][i]                                   # (the normals in bytes: KHR_mesh_quantization, read without any decoder)
        x = np.frombuffer(data[a['bufferView']], np.float32).reshape(-1, 3)
        q = np.zeros((len(x), 4), np.int8)
        q[:, :3] = np.clip(np.round(x * 127), -127, 127)
        data[a['bufferView']] = q.tobytes()
        g['bufferViews'][a['bufferView']]['byteStride'] = 4
        a.update(componentType=5120, normalized=True)
        a.pop('min', None), a.pop('max', None)
    for k in ('extensionsUsed', 'extensionsRequired'):
        g[k] = sorted(set(g.get(k, [])) | {'KHR_mesh_quantization'})
    out = b''
    for v, d in zip(g['bufferViews'], data):
        out += b'\0' * (-len(out) % 4)
        v['byteOffset'], v['byteLength'] = len(out), len(d)
        out += d
    out += b'\0' * (-len(out) % 4)
    g['buffers'] = [{'byteLength': len(out)}]
    j = json.dumps(g, separators=(',', ':'), ensure_ascii=False).encode()
    j += b' ' * (-len(j) % 4)
    with open(path, 'wb') as f:
        f.write(struct.pack('<4sII', b'glTF', 2, 28 + len(j) + len(out)) + struct.pack('<I4s', len(j), b'JSON') + j + struct.pack('<I4s', len(out), b'BIN\0') + out)


SHOTS = {  # name: (eye, target, lens, size)
    'close': ((1.0, 17.6, 1.75), (5.25, 23.0, 2.85), 26, (1280, 960)),
    'door': ((2.35, 22.1, 1.62), (5.6, 24.2, 1.62), 24, (1280, 960)),
    'hall': ((4.95, 22.0, 1.95), (8.4, 24.4, 1.35), 19, (1280, 900)),
    'hall2': ((9.15, 25.5, 2.1), (5.6, 22.6, 1.30), 19, (1280, 900)),
    'window_angle': ((3.05, 22.05, 1.60), (5.75, 24.75, 1.55), 21, (1280, 900)),      # through the door's glass, at 45 degrees
    'room': ((8.95, 21.95, 2.30), (5.9, 24.5, 1.20), 19, (1280, 900)),
    'ball1': ((.6, 14.5, 1.62), (4.016, 22.6, 4.72), 130, (960, 960)),         # the sign from three places along the street
    'ball2': ((2.9, 20.5, 1.62), (4.15, 22.75, 4.62), 50, (960, 960)),
    'ball3': ((1.0, 29.5, 1.62), (4.15, 22.8, 4.72), 105, (960, 960)),
    'plaque': ((10.6, 31.0, 1.7), (11.1, 26.1, 3.5), 75, (960, 960)),
    'cross': ((-1.5, 31.0, 1.65), (6.2, 24.2, 2.9), 30, (1280, 900)),
    'rail': ((-5.0, 13.5, 1.65), (5.6, 23.2, 3.0), 42, (1280, 900)),
    'office': ((11.95, 23.5, 1.95), (10.45, 21.9, 1.42), 15, (1120, 800)),
    'store': ((12.5, 24.85, 1.85), (10.0, 24.72, 1.42), 15, (1120, 800)),
    'sign': ((2.05, 20.1, 3.5), (4.35, 22.9, 4.35), 34, (1280, 960)),
    'alley': ((4.45, 18.5, 1.65), (5.75, 21.3, 1.75), 24, (960, 960)),
    'back': ((19.0, 17.0, 4.6), (10.4, 23.4, 2.35), 32, (1280, 900)),
    'far': ((3.6, 32.3, 2.4), (8.3, 25.6, 2.3), 27, (1280, 900)),
    'roof': ((2.2, 16.3, 9.6), (8.0, 23.6, 4.4), 32, (1280, 900)),
}


def crop_shot(path, scale, samples):
    """the painting's camera, only the box round the building, `scale` times the poster's pixels"""
    sc = bpy.context.scene
    kit.painting_camera()
    kit.quality(False, samples)
    r = sc.render
    r.resolution_x, r.resolution_y, r.resolution_percentage = kit.W, kit.H, 100 * scale
    r.use_border, r.use_crop_to_border = True, True
    r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = BOX[0] / kit.W, BOX[2] / kit.W, 1 - BOX[3] / kit.H, 1 - BOX[1] / kit.H
    r.image_settings.file_format, r.filepath = 'PNG', os.path.abspath(path)
    bpy.ops.render.render(write_still=True)
    r.use_border = r.use_crop_to_border = False
    r.resolution_percentage = 100


def compare(out, hi=4):
    """compare.png: the render at the poster's own pixels (x8), then the poster, then the render itself at x4 (shown x8)"""
    a = kit.read_png(os.path.join(out, '_hi.png'))
    x0, y0, x1, y1 = BOX
    w, h = x1 - x0, y1 - y0
    a = a[:h * hi, :w * hi]
    lo = a.reshape(h, hi, w, hi, 3).mean((1, 3))
    p = kit.poster()[y0:y1, x0:x1]
    up = lambda q, k: q.repeat(k, 0).repeat(k, 1)
    gap = np.ones((h * 4, 8, 3), np.float32)
    kit.write_png(os.path.join(out, 'compare.png'), np.concatenate([a if hi == 4 else up(lo, 4), gap, up(p, 4), gap, up(lo, 4)], 1))
    q0, q1, q2, q3 = 830 - x0, 430 - y0, 930 - x0, 510 - y0                     # ball.png: the sign's crop beside the poster's, x8
    kit.write_png(os.path.join(out, 'ball.png'), np.concatenate([up(a[q1 * hi:q3 * hi, q0 * hi:q2 * hi], 8 // hi), np.ones((640, 8, 3), np.float32), up(p[q1:q3, q0:q2], 8)], 1))
    lum = lambda q: float(q @ np.array((.3, .59, .11)))
    for n, bx in PATCH.items():
        q = tuple(int(v) for v in bx)
        r_, s_ = lo[q[1] - y0:q[3] - y0, q[0] - x0:q[2] - x0].reshape(-1, 3).mean(0) * 255, p[q[1] - y0:q[3] - y0, q[0] - x0:q[2] - x0].reshape(-1, 3).mean(0) * 255
        k = lum(r_) / max(1, lum(s_))
        print('patch %-10s render %3d %3d %3d  poster %3d %3d %3d  x%.2f %s' % (n, *r_, *s_, k, '' if .8 <= k <= 1.2 else '<--'))


PATCH = dict(side_hi=(912, 490, 925, 530), side_mid=(912, 562, 925, 578), side_low=(912, 605, 925, 620), front_up1=(887, 496, 896, 505), front_up2=(876, 505, 884, 512), front_near=(899, 490, 906, 506),
             band_side=(912, 460, 938, 480), band_front=(886, 490, 893, 495), band_near=(901, 460, 907, 478), cope_side=(928, 445, 940, 453), cope_front=(893, 450, 900, 456), awn_cap=(880, 518, 903, 536), awn_top=(860, 525, 870, 535),
             awn_lip=(846, 545, 852, 550), soffit=(868, 543, 880, 547), lamp=(898, 560, 903, 563), glow1=(899, 566, 906, 578), glow2=(899, 585, 906, 600), glow3=(899, 605, 906, 622), glow4=(899, 630, 906, 645), plinth=(910, 653, 924, 664),
             transom=(880, 548, 890, 562), pane_near=(892, 576, 896, 590), pane_low=(894, 620, 896, 655), pane_hi=(880, 578, 889, 598), screen=(879, 602, 888, 608), ledge=(880, 612, 890, 617), case=(880, 620, 884, 632), base=(880, 636, 890, 652),
             header=(877, 566, 895, 572), exit=(934, 572, 938, 575), exit_halo=(932, 565, 940, 569), sdoor_hi=(930, 585, 940, 595), sdoor_mid=(930, 605, 940, 620), sdoor_lo=(930, 640, 940, 660), step=(928, 664, 940, 667), box=(866, 605, 869, 620),
             pave_or=(842, 662, 860, 668), pave_mid=(880, 664, 895, 668), pave_dark=(900, 672, 930, 690), pave_l=(842, 672, 870, 685), ball_red=(862, 455, 880, 460), ball_rim=(851, 462, 856, 467), ball_low=(864, 482, 880, 486), ball_foot=(862, 488, 878, 490), button=(869, 468, 873, 473))


def main():
    a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    val = lambda f, d=None: a[a.index(f) + 1] if f in a and len(a) > a.index(f) + 1 and not a[a.index(f) + 1].startswith('--') else d
    out = val('--out', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'proofs', 'center'))
    os.makedirs(out, exist_ok=True)
    only = (val('--only') or 'front,close,ball1,ball2,ball3,plaque,cross,rail,door,hall,hall2,window_angle,room,office,store,sign,alley,back,far,roof').split(',')
    pre = '--preview' in a
    kit.new_scene()
    mats.m = None
    kit.painting_camera()
    part = bpy.data.collections.new('center')
    bpy.context.scene.collection.children.link(part)
    build(part, True)
    print('bounds', *kit.bounds(part))
    if '--glb' in a:
        export(part, val('--glb', os.path.join(kit.ASSETS, 'world_parts', 'center.glb')))
    sc = bpy.context.scene
    hide = lambda col, v: [setattr(o, 'hide_render', v) for o in col.all_objects]
    cf = cn = None
    if 'front' in only:
        kit.evening_light()
        cf = context(True)
        crop_shot(os.path.join(out, '_hi.png'), 2 if pre else 4, 32 if pre else 40)
        compare(out, 2 if pre else 4)
        os.remove(os.path.join(out, '_hi.png'))
        hide(cf, True)
    rest = [n for n in only if n in SHOTS]
    if rest:
        kit.evening_light(.92, 1.3, 1.1, bloom=.5)
        cn = context(False)
        for n in rest:
            e, t, l, s = SHOTS[n]
            kit.shot(os.path.join(out, n + '.png'), kit.view_camera(e, t, l), s, .5 if pre else .875, samples=16 if pre else 28, preview=True)
    if val('--blend'):
        bpy.ops.wm.save_as_mainfile(filepath=val('--blend'))


if __name__ == '__main__':
    main()
