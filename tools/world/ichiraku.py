"""Ichiraku, the ramen shop on the street's right side, as a whole building (Blender 5.3.1, tools/world/kit.py).

  blender -b --factory-startup -P tools/world/ichiraku.py -- [--out DIR] [--only front,close,door,sign,room,cook,back,yard,roof,views]
                                          [--scale 1] [--spp 48] [--street FILE.blend] [--glb FILE]
  build(collection) puts the building alone into a collection.
  --street: a file holding the neighbours (the tall building, the arcade's front), for the painted view only.

World axes: X right, D (= y) ahead, H (= z) up, metres; the painting's eye at (0, 0, 1.41), road 0, sidewalk 0.15.

FREE PLACES FOR THE TWO PEOPLE (made elsewhere)
  customer   on the stool at X 4.87, D 9.42: seat H 0.72, radius 0.16; facing the counter (+D); seen at column 1196
  cook       standing on the floor at X 5.50, D 10.25 (free: X 5.34..5.68, D 10.06..10.44); seen at column 1212
  counter    top H 1.157, D 9.71..10.05, X 4.70..5.74; on it, plates at X 4.72..4.82, a dish of gyoza at 4.90..5.00,
             a saucer at 5.08..5.17; bare before them, D 9.71..9.75
  floor      H 0.20

PLAN  front on X 4.62, D 7.83..10.68; 0.70 deep as far as D 9.25, then 1.66 deep (to X 6.28): nothing stands beyond
  X = 0.68 D, the line along which the painting looks into the arcade. A little yard fills the step.
  The arcade's rear hall must leave this ground free: X 4.62..6.70, D 7.83..10.80 up to H 4.3.
TOP   coping at H 3.93; on the roof nothing above 3.95 before D 8.27, nor above 4.28 behind.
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

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
F, CX, CY, EYE = kit.F, kit.CX, kit.CY, kit.EYE
XF, W0, FL = 4.62, .15, .20
D0, D1 = 7.83, 10.68                    # the front's near and far ends
XA, DS, XB = 5.32, 9.25, 6.28           # the stepped back
DECK, TOP, CEIL = 3.72, 3.93, 3.06
BAY0, BAY1, BAYT = 8.305, 9.785, 3.19   # the door's bay
XS = 4.37                               # the sign's face
STOOL, COOK = (4.87, 9.42, .50), (5.50, 10.25, FL)
CT, CF, CB = 1.157, 9.71, 10.05         # the counter: its top, its front and back edges

T = Matrix.Translation
Rz = lambda d: Matrix.Rotation(math.radians(d), 4, 'Z')
Rx = lambda d: Matrix.Rotation(math.radians(d), 4, 'X')
Ry = lambda d: Matrix.Rotation(math.radians(d), 4, 'Y')
dcol = lambda c, x=XF: F * x / (c - CX)                     # the depth at which a column meets the plane X = x
hrow = lambda r, d: EYE - (r - CY) * d / F                  # the height of a row at a depth
FRONT = T((XF, 0, 0)) @ Rz(-90)                             # the front's own frame: u = -D, y = out (-) / in (+), z


WEB = False                                              # (set while the web file is built)


# =====================================================================================================================
# materials
# =====================================================================================================================
def raw(name, make):
    """a material of our own, made once"""
    return kit._cached('ichi_' + name, 0, make)


def out(g, mt, sh, col, rough=.5, metal=0.0, emit=None):
    g.nt.links.new(sh, g.n('ShaderNodeOutputMaterial').inputs[0])
    mt.diffuse_color = (*[min(1, v) for v in col], 1)
    mt['kit_colour'], mt['kit_rough'], mt['kit_metal'] = tuple(col), rough, metal
    if emit:
        mt['kit_emit'] = list(emit)


def lit_paper(mt, g):
    """the transom's paper: deeper to the far end and under its head, a soft hot run in the middle"""
    p = g.sep(g.n('ShaderNodeNewGeometry').outputs['Position'])
    wp = g.n('ShaderNodeNewGeometry').outputs['Position']
    a, b = kit.emit_colour('#f8c088'), kit.emit_colour('#a85226')
    k = g.m('MULTIPLY', g.step(p[1], 9.86, 8.60), g.step(p[2], 3.03, 2.78, .08, 1.06))
    k = g.m('MULTIPLY', k, g.step(g.noise(wp, 5, 4, .6), .3, .7, .72, 1.05))
    k = g.m('MULTIPLY', k, g.step(g.noise(g.v('MULTIPLY', wp, (60, 60, 9)), 1, 3), .3, .7, .88, 1.04))
    bs = g.n('ShaderNodeBsdfPrincipled', {'Base Color': (.5, .36, .22), 'Roughness': .9, 'Emission Color': g.mix(k, b, a), 'Emission Strength': .56})
    out(g, mt, bs.outputs[0], (.6, .4, .25), .9, 0, a)


def bell_glass(mt, g):
    """the lamps' frosted glass: hot over the bulb, rosier to the rim and the flutes' sides"""
    f = g.n('ShaderNodeLayerWeight', {'Blend': .5}).outputs['Facing']
    k = g.step(f, .42, .02)
    hot, rim = kit.emit_colour('#ffd2a6'), kit.emit_colour('#c87a4c')
    em = g.n('ShaderNodeBsdfPrincipled', {'Base Color': (.6, .5, .42), 'Roughness': .28, 'Emission Color': g.mix(k, rim, hot),
                                          'Emission Strength': g.m('ADD', .62, g.m('MULTIPLY', k, .48))})
    sh = g.n('ShaderNodeMixShader', {0: .22, 1: em.outputs[0], 2: g.n('ShaderNodeBsdfTransparent').outputs[0]})
    out(g, mt, sh.outputs[0], (.8, .65, .5), .3, 0, hot)


def door_glass(mt, g):
    """thin clean panes, seen at a slant: a faint mirror, a little kitchen haze on the edges"""
    p, d, tn, has = kit._coords(g)
    fr = g.n('ShaderNodeFresnel', {'IOR': 1.45}).outputs[0]
    gl = g.n('ShaderNodeBsdfGlossy', {'Color': (1, 1, 1), 'Roughness': .03}).outputs[0]
    tr = g.n('ShaderNodeBsdfTransparent', {'Color': (.97, .95, .92)}).outputs[0]
    sh = g.n('ShaderNodeMixShader', {0: g.m('MULTIPLY', fr, .30), 1: tr, 2: gl}).outputs[0]
    hz = g.m('MULTIPLY', g.step(g.m('ADD', d, g.m('MULTIPLY', g.noise(p, 14, 4, .7), -.06)), .05, -.03), .10)
    sh = g.n('ShaderNodeMixShader', {0: hz, 1: sh, 2: g.n('ShaderNodeBsdfDiffuse', {'Color': (.30, .22, .16)}).outputs[0]}).outputs[0]
    out(g, mt, sh, (.05, .045, .04), .05)
    mt['kit_glass'] = 'clear'


def crimson(mt, g):
    """the noren: dyed cotton, sooty at its head, letting the room's light through lower down"""
    p, d, tn, has = kit._coords(g)
    wp = g.n('ShaderNodeNewGeometry').outputs['Position']
    z = g.sep(wp)[2]
    c = kit.hexcol('#8a162e')
    weave = g.noise(g.v('MULTIPLY', p, (1, 1, 1)), 420, 2, .6)
    cl = g.noise(wp, 7, 4, .6)
    col = g.mix(g.step(weave, .3, .7), kit.shade(c, .70), kit.shade(c, 1.18))
    col = g.v('SCALE', col, g.step(cl, .25, .75, .80, 1.12))
    col = g.mix(g.step(z, 2.02, 2.36, 0, .62), col, (.030, .004, .010))
    ao = g.n('ShaderNodeAmbientOcclusion', {'Distance': .05}, samples=4).outputs['AO']
    col = g.mix(g.step(ao, .80, .25, 0, .85), col, (.012, .002, .005))
    bp = g.n('ShaderNodeBump', {'Strength': .35, 'Distance': .0015, 'Height': weave}).outputs[0]
    b = g.n('ShaderNodeBsdfPrincipled', {'Base Color': col, 'Roughness': .92, 'Specular IOR Level': .15, 'Sheen Weight': .15, 'Normal': bp})
    # some folds stand before the lamps and take their light, the others keep it out
    y = g.sep(wp)[1]
    k = .58
    for c_, w_, h_ in ((9.53, .034, 2.7), (9.41, .026, 1.8), (9.29, .018, 1.3), (8.97, .040, .65), (8.85, .042, 1.7), (8.71, .028, .6)):
        d_ = g.m('ABSOLUTE', g.m('SUBTRACT', y, c_))
        k = g.m('ADD', k, g.step(d_, w_ * 2.4, 0, 0, h_))
    k = g.m('MULTIPLY', k, g.step(g.noise(wp, 22, 3, .6), .25, .75, .7, 1.15))
    # (the same wave as cloth(): the crests shine, the valleys stay dark)
    x = g.m('MULTIPLY', y, -1.0)
    t = g.m('DIVIDE', g.m('SUBTRACT', 2.317, z), .71)
    w = g.m('ADD', g.m('MULTIPLY', x, 2 * math.pi / .108), g.m('ADD', g.m('MULTIPLY', g.m('SINE', g.m('MULTIPLY', x, 11.0)), 1.05), g.m('MULTIPLY', g.m('SINE', g.m('ADD', g.m('MULTIPLY', t, 3.0), g.m('MULTIPLY', x, 7.0))), .35)))
    k = g.m('MULTIPLY', k, g.step(g.m('SINE', w), -.95, .55, .30, 1.10))
    k = g.m('MULTIPLY', k, g.step(z, 2.16, 1.64, .28, 1.0))
    tr = g.n('ShaderNodeBsdfTranslucent', {'Color': g.v('SCALE', g.mix(.5, g.v('SCALE', col, 2.4), (.37, .040, .155)), k)})
    sh = g.n('ShaderNodeMixShader', {0: .45, 1: b.outputs[0], 2: tr.outputs[0]}).outputs[0]
    # the lamps within gild the hem here and there
    gold = 0.0
    for c_, w_ in ((8.90, .11), (8.53, .12), (9.60, .045)):
        gold = g.m('ADD', gold, g.step(g.m('ABSOLUTE', g.m('SUBTRACT', y, c_)), w_, w_ * .4))
    gold = g.m('MULTIPLY', gold, g.step(z, 1.630, 1.612))
    t2 = g.step(z, 2.08, 1.61)
    brk = g.step(g.noise(g.v('MULTIPLY', wp, (1, 9, 26)), 1.0, 4, .7), g.m('SUBTRACT', .40, g.m('MULTIPLY', t2, .55)), g.m('SUBTRACT', .54, g.m('MULTIPLY', t2, .55)))
    gold = g.m('MULTIPLY', gold, g.step(g.noise(wp, 17, 3, .6), .30, .62, .25, 1.0))
    for c_, w_, h_ in ((8.787, .0040, 1.0), (9.235, .0024, .85)):                          # (and the slits' edges)
        ww = g.m('MULTIPLY', w_, g.m('ADD', .55, g.m('MULTIPLY', g.m('POWER', t2, 12.0), 1.1)))
        d_ = g.m('ABSOLUTE', g.m('SUBTRACT', y, c_))
        gold = g.m('MAXIMUM', gold, g.m('MULTIPLY', g.m('MULTIPLY', g.step(d_, g.m('MULTIPLY', ww, 1.5), g.m('MULTIPLY', ww, .4)), brk), g.m('MULTIPLY', g.step(z, 2.115, 2.06), g.step(t2, .0, .40, .48, h_))))
    sh = g.n('ShaderNodeMixShader', {0: gold, 1: sh, 2: g.n('ShaderNodeEmission', {'Color': g.mix(t2, kit.emit_colour('#c8642c'), kit.emit_colour('#ffc468'))}).outputs[0]}).outputs[0]
    out(g, mt, sh, c, .9, 0, (.060, .003, .008))


def dyed_out(mt, g):
    """the undyed cotton of the signs: the room's light comes through it"""
    wp = g.n('ShaderNodeNewGeometry').outputs['Position']
    w = g.noise(wp, 300, 2, .6)
    p = g.sep(wp)
    x = g.m('MULTIPLY', p[1], -1.0)
    a_ = g.m('ADD', g.m('MULTIPLY', x, 2 * math.pi / .108), g.m('ADD', g.m('MULTIPLY', g.m('SINE', g.m('MULTIPLY', x, 11.0)), 1.05), .25))
    sh_ = g.m('MULTIPLY', g.step(g.m('SINE', a_), -.9, .5, .36, 1.05), g.step(g.noise(wp, 38, 4, .7), .25, .7, .72, 1.08))
    b = g.n('ShaderNodeBsdfPrincipled', {'Base Color': (.72, .60, .54), 'Roughness': .9, 'Emission Color': kit.emit_colour('#c0a09a'),
                                         'Emission Strength': g.m('MULTIPLY', sh_, g.step(w, .2, .8, .22, .40))})
    out(g, mt, b.outputs[0], (.72, .6, .54), .9)


def bamboo(mt, g):
    """the rod: pale polished bamboo which catches the near lamp at its near end"""
    p = g.sep(g.n('ShaderNodeNewGeometry').outputs['Position'])
    b = g.n('ShaderNodeBsdfPrincipled', {'Base Color': (.42, .27, .12), 'Roughness': .28, 'Coat Weight': .5, 'Emission Color': kit.emit_colour('#ffe2a0'),
                                         'Emission Strength': g.m('MULTIPLY', g.step(p[1], 9.25, 8.45, 0, .75), g.step(p[2], 2.335, 2.345))})
    out(g, mt, b.outputs[0], (.45, .3, .14), .3)


def curtained(mt, g):
    """a small high window at night: a drawn curtain with the lamp behind it, a gap where the room shows"""
    p = g.sep(g.n('ShaderNodeNewGeometry').outputs['Position'])
    fold = g.m('ADD', .72, g.m('MULTIPLY', g.m('SINE', g.m('ADD', g.m('MULTIPLY', p[0], 190.0), g.m('MULTIPLY', g.m('SINE', g.m('MULTIPLY', p[0], 47.0)), 1.6))), .28))
    k = g.m('MULTIPLY', fold, g.step(p[2], 2.76, 3.24, .45, 1.0))
    gap = g.step(g.m('ABSOLUTE', g.m('SUBTRACT', p[0], 5.60)), .045, .030)
    sill = g.m('MULTIPLY', g.step(g.m('ABSOLUTE', g.m('SUBTRACT', p[0], 5.69)), .040, .030), g.step(p[2], 2.93, 2.90))
    k = g.m('MULTIPLY', g.m('ADD', k, g.m('MULTIPLY', gap, .5)), g.m('SUBTRACT', 1.0, g.m('MULTIPLY', sill, .8)))
    e = g.n('ShaderNodeEmission', {'Color': g.mix(k, kit.emit_colour('#5e3c2a'), kit.emit_colour('#d9a878')), 'Strength': g.m('MULTIPLY', k, .85)})
    out(g, mt, e.outputs[0], (.6, .4, .25), .4, 0, kit.emit_colour('#b07a48'))


def fading(col, k_, sx=26.0):
    """a stain: full along its first edge (v = 0), gone at the other, torn in streaks by the rain"""
    def make(mt, g):
        e = g.n('ShaderNodeAttribute', attribute_name='kedge')
        v0, v1 = g.sep(e.outputs['Vector'])[2], e.outputs['Alpha']
        u0, u1 = g.sep(e.outputs['Vector'])[0], g.sep(e.outputs['Vector'])[1]
        t = g.m('DIVIDE', v0, g.m('MAXIMUM', g.m('ADD', v0, v1), 1e-4))
        wp = g.n('ShaderNodeNewGeometry').outputs['Position']
        n = g.noise(g.v('MULTIPLY', wp, (sx, sx, 1.3)), 1.0, 5, .62, .3)
        n2 = g.noise(wp, 5.0, 3, .6)
        a = g.step(g.m('ADD', t, g.m('MULTIPLY', g.m('SUBTRACT', .5, n), 1.5)), .85, -.15)
        a = g.m('MULTIPLY', g.m('MULTIPLY', a, g.step(t, 1.0, .55)), g.step(n2, .25, .65, .35, 1.0))
        a = g.m('MULTIPLY', a, g.m('MULTIPLY', g.step(u0, 0, .006), g.step(u1, 0, .006)))
        b = g.n('ShaderNodeBsdfDiffuse', {'Color': col, 'Roughness': .6}).outputs[0]
        out(g, mt, g.n('ShaderNodeMixShader', {0: g.m('MULTIPLY', a, k_), 1: g.n('ShaderNodeBsdfTransparent').outputs[0], 2: b}).outputs[0], col, .8)
        mt['kit_glass'] = 'frosted'
    return make


def steam(mt, g):
    wp = g.n('ShaderNodeNewGeometry').outputs['Position']
    e = g.n('ShaderNodeAttribute', attribute_name='kedge')
    q = g.sep(e.outputs['Vector'])
    side = g.m('MULTIPLY', g.step(q[0], 0, .06), g.step(q[1], 0, .06))
    up = g.m('MULTIPLY', g.step(q[2], 0, .05), g.step(e.outputs['Alpha'], 0, .30))
    n = g.step(g.noise(g.v('MULTIPLY', wp, (16, 16, 6)), 1.0, 4, .55, 1.6), .44, .72)
    a = g.m('MULTIPLY', g.m('MULTIPLY', side, up), g.m('MULTIPLY', n, .34))
    out(g, mt, g.n('ShaderNodeMixShader', {0: a, 1: g.n('ShaderNodeBsdfTransparent').outputs[0], 2: g.n('ShaderNodeBsdfTranslucent', {'Color': (.9, .88, .84)}).outputs[0]}).outputs[0], (.9, .9, .9), .9)
    mt['kit_glass'] = 'clear'


def frost(mt, g):
    """a frosted pane lit from a room: hot by the lamp, what stands on the sill behind it in soft shapes"""
    wp = g.n('ShaderNodeNewGeometry').outputs['Position']
    p = g.sep(wp)
    k = g.step(p[2], 1.10, 1.98, .05, 1.12)
    for c_, w_, h_ in ((8.32, .045, 1.52), (8.43, .030, 1.44), (8.62, .055, 1.40), (8.74, .035, 1.56), (9.60, .050, 1.42), (9.72, .028, 1.56), (9.93, .045, 1.36)):
        s = g.m('MULTIPLY', g.step(g.m('ABSOLUTE', g.m('SUBTRACT', p[1], c_)), w_ * 1.3, w_ * .6), g.step(p[2], h_ + .03, h_ - .04))
        k = g.m('MULTIPLY', k, g.m('SUBTRACT', 1.0, g.m('MULTIPLY', s, .74)))
    k = g.m('MULTIPLY', k, g.step(g.noise(wp, 160, 2), .2, .8, .86, 1.08))
    b = g.n('ShaderNodeBsdfPrincipled', {'Base Color': (.3, .24, .18), 'Roughness': .35, 'Emission Color': g.mix(k, kit.emit_colour('#8a4a22'), kit.emit_colour('#efb878')), 'Emission Strength': g.m('MULTIPLY', k, .9)})
    out(g, mt, b.outputs[0], (.6, .4, .25), .35, 0, kit.emit_colour('#c88a50'))


def wet_walk(mt, g):
    """the walk's slabs after rain: each its tone, damp in clouds, a thin film in the low places which mirrors the street,
    its shore soft, the largest where the painting has it"""
    p, d, tn, has = kit._coords(g)
    wp = g.n('ShaderNodeNewGeometry').outputs['Position']
    q = g.sep(wp)
    fine, mid, big = g.noise(wp, 210, 3, .65), g.noise(wp, 22, 5, .65), g.noise(wp, 1.6, 4, .55)
    c = g.mix(g.step(fine, .32, .70), (.095, .080, .078), (.235, .200, .188))
    c = g.v('SCALE', c, g.m('ADD', .62, g.m('MULTIPLY', tn, .62)))
    c = g.v('SCALE', c, g.step(mid, .3, .7, .84, 1.10))
    c = g.mix(g.step(d, .014, .0, 0, .55), c, (.030, .026, .028))
    dx = g.m('DIVIDE', g.m('SUBTRACT', q[0], 3.48), .44)
    dy = g.m('DIVIDE', g.m('SUBTRACT', q[1], 7.92), .80)
    r2 = g.m('ADD', g.m('MULTIPLY', dx, dx), g.m('MULTIPLY', dy, dy))
    low = g.m('ADD', g.m('SUBTRACT', big, .5), g.step(r2, 1.5, .1, -.02, .22))
    low = g.m('ADD', low, g.m('MULTIPLY', g.m('SUBTRACT', mid, .5), .16))
    damp, film = g.step(low, -.10, .06), g.step(low, .05, .14)
    up = g.step(g.sep(g.n('ShaderNodeNewGeometry').outputs['Normal'])[2], .8, .97)
    c = g.v('SCALE', c, g.m('SUBTRACT', 1.0, g.m('ADD', g.m('MULTIPLY', damp, .34), g.m('MULTIPLY', film, .34))))
    rg = g.m('SUBTRACT', g.m('SUBTRACT', .60, g.m('MULTIPLY', damp, .26)), g.m('MULTIPLY', g.m('MULTIPLY', film, up), .27))
    rg = g.m('ADD', rg, g.m('MULTIPLY', g.m('SUBTRACT', fine, .5), .10), clamp=True)
    nr = g.n('ShaderNodeBump', {'Strength': g.m('SUBTRACT', .55, g.m('MULTIPLY', film, .50)), 'Distance': .0018, 'Height': g.m('ADD', fine, mid)}).outputs[0]
    b = g.n('ShaderNodeBsdfPrincipled', {'Base Color': c, 'Roughness': rg, 'Normal': nr, 'Coat Weight': g.m('MULTIPLY', film, .7), 'Coat Roughness': .05})
    out(g, mt, b.outputs[0], (.16, .14, .135), .5)


def lit_post(mt, g):
    """the door's near post: the room's light takes its inner edge, and goes to brown across it and down it"""
    wp = g.n('ShaderNodeNewGeometry').outputs['Position']
    q = g.sep(wp)
    fib = g.noise(g.v('MULTIPLY', wp, (70, 70, 3.2)), 1.0, 5, .62, .4)
    c = g.mix(g.step(fib, .32, .68), (.115, .048, .027), (.290, .140, .078))
    c = g.v('SCALE', c, g.step(q[1], 8.335, 8.412, .16, 1.15))
    c = g.v('SCALE', c, g.step(q[2], .75, 1.45, .45, 1.0))
    c = g.v('SCALE', c, g.step(g.noise(wp, 4.0, 4, .6), .28, .72, .72, 1.12))
    bp = g.n('ShaderNodeBump', {'Strength': .4, 'Distance': .0015, 'Height': fib}).outputs[0]
    b = g.n('ShaderNodeBsdfPrincipled', {'Base Color': c, 'Roughness': .62, 'Specular IOR Level': .25, 'Normal': bp})
    out(g, mt, b.outputs[0], (.20, .11, .07), .6)


def granite(mt, g):
    """speckled grey-violet stone under a film of water"""
    wp = g.n('ShaderNodeNewGeometry').outputs['Position']
    p, d, tn, has = kit._coords(g)
    s1 = g.sep(g.n('ShaderNodeTexVoronoi', {'Vector': wp, 'Scale': 260.0}).outputs['Color'])[0]
    s2 = g.noise(wp, 120, 4, .7)
    big = g.noise(wp, 5, 4, .6)
    c = g.mix(g.step(s1, .15, .85), (.055, .045, .068), (.100, .083, .118))
    c = g.mix(g.step(s2, .56, .72), c, (.145, .122, .158))
    c = g.v('SCALE', c, g.step(big, .3, .7, .62, 1.15))
    wet = g.noise(g.v('MULTIPLY', wp, (16, 5, 1)), 1.0, 5, .62, .4)                     # (the wet comes in broken streaks)
    nn = g.sep(g.n('ShaderNodeNewGeometry').outputs['Normal'])
    c = g.v('SCALE', c, g.step(nn[0], -.9, -.3, 1.2, 1.25))
    c = g.mix(g.step(nn[1], -.3, -.9), c, g.v('MULTIPLY', c, (2.3, 1.7, 1.5)))
    up = g.step(g.sep(g.n('ShaderNodeNewGeometry').outputs['Normal'])[2], .4, .9)
    c = g.v('SCALE', c, g.m('ADD', g.m('SUBTRACT', 1.0, up), g.m('MULTIPLY', up, g.step(wet, .36, .66, .62, 1.6))))
    film = g.m('MULTIPLY', up, g.step(big, .42, .56))
    r = g.m('SUBTRACT', .46, g.m('MULTIPLY', film, .28))
    bp = g.n('ShaderNodeBump', {'Strength': g.m('SUBTRACT', .55, g.m('MULTIPLY', film, .35)), 'Distance': .0016, 'Height': g.m('ADD', s1, s2)}).outputs[0]
    # the lit room lying on the wet stone, in streaks across it
    q = g.sep(wp)
    e1 = g.m('DIVIDE', g.m('SUBTRACT', q[1], 8.66), .42)
    e2 = g.m('DIVIDE', g.m('SUBTRACT', q[0], 4.48), .15)
    r2 = g.m('ADD', g.m('MULTIPLY', e1, e1), g.m('MULTIPLY', e2, e2))
    mir = g.m('MULTIPLY', g.step(r2, 1.0, .0), g.step(g.noise(g.v('MULTIPLY', wp, (15, 10, 1)), 1.0, 2, .45, .0), .36, .64, .42, 1.05))
    cell = g.sep(g.n('ShaderNodeTexVoronoi', {'Vector': g.v('MULTIPLY', wp, (19, 13, 1)), 'Scale': 1.0}, distance='CHEBYCHEV').outputs['Color'])[0]
    mir = g.m('MULTIPLY', g.m('MULTIPLY', mir, up), g.m('MULTIPLY', g.step(s2, .25, .7, .75, 1.1), g.step(cell, .1, .9, .45, 1.45)))
    b = g.n('ShaderNodeBsdfPrincipled', {'Base Color': c, 'Roughness': r, 'Normal': bp, 'Coat Weight': g.m('MULTIPLY', film, .6), 'Coat Roughness': .12,
                                         'Emission Color': kit.emit_colour('#f29a3e'), 'Emission Strength': g.m('MULTIPLY', mir, .90)})
    out(g, mt, b.outputs[0], (.12, .11, .14), .5)


def palette():
    k = kit
    M = dict(
        plank=[k.painted_wood(c, under='#5b5358', flakes=.16, wear=.35, grime=.75, streaks=.55, splash=.9, tone=.85, vary=.27, rough=.84, rough_var=.16, spec=.22, bump=.55)
               for c in ('#50433e', '#403633', '#5c4b42', '#493e39', '#53413b')],
        back=[k.painted_wood(c, under='#6b5f58', flakes=.28, wear=.5, grime=.8, streaks=.9, splash=.9, tone=.5, vary=.34, bump=.9)
              for c in ('#3d3a3e', '#35343a', '#433d3e', '#47403d', '#393a40')],
        dark=k.painted_metal((.012, .011, .014), wear=0), post=k.varnished_wood('#7c4430', grime=.5, streaks=.3, vary=.35),
        beam=k.aged_boards('#42352b', grime=.9, streaks=.7, wear=.4, tone=.5, vary=.55), beam2=k.aged_boards('#493729', grime=.8, streaks=.5, wear=.5, tone=.4, vary=.5),
        slat=k.varnished_wood('#5d1f14', grime=.2, streaks=0), door=k.varnished_wood('#85402a', grime=.35, streaks=0, splash=.25, coat=.35),
        rib=k.varnished_wood('#84492c', grime=.45, streaks=.1, splash=.7, tone=.55, coat=.35), pale=k.varnished_wood('#7a4438', grime=.2, streaks=0),
        iron=k.painted_metal('#1b1c20', wear=.35), steel=k.bare_metal('#8b8c92'), zinc=k.galvanised('#767c84'), nail=k.rusty_metal('#3a3330', wear=0),
        lacq=k.painted_wood('#0b0c19', under='#4a1c16', flakes=0, wear=.25, coat=0, rough=.62, bump=.16, vary=.3, grime=.3, streaks=.25, tone=.15),
        edge=k.painted_wood('#2a1411', under='#5a2c22', flakes=.03, wear=.5, coat=.3, rough=.4, grime=.3, streaks=.1),
        conc=k.concrete('#5b5862'), membrane=k.rubber('#3c3e46', rough=.7), coping=k.painted_metal('#4a4e56', wear=.8, streaks=1.0, grime=1.0, vary=.35, flakes=.12, wear_col=(.15, .075, .045), wear_metal=0), pipe=k.painted_metal('#565a62', streaks=.7),
        # the room
        iwall=k.varnished_wood('#653440', streaks=0, splash=0, grime=.6, tone=.6, coat=.15, vary=.28), iwall2=k.plaster('#ab8558', streaks=.4, splash=0, grime=.9, vary=.08, scale=2.0),
        floor=k.concrete('#5d4438', rough=.45, streaks=0, splash=0), wood=k.varnished_wood('#8f4f2a', streaks=0, splash=0, grime=.5), woodd=k.varnished_wood('#4e2819', streaks=0, splash=0, grime=.5),
        ctop=k.varnished_wood('#b9783f', streaks=0, splash=0, grime=.7, coat=.45, rough=.38, rough_var=.34, vary=.20, scale=1.6, bump=.12, wear=.55, wear_width=.008), cpan=k.varnished_wood('#b8796a', streaks=0, splash=0, grime=.5, tone=.35, vary=.12, scale=1.8, bump=.10),
        cfr=k.varnished_wood('#8a4636', streaks=0, splash=0, grime=.4, vary=.18, scale=1.8), ink=k.fabric('#3a100c', thin=0, grime=0), brass=k.bare_metal('#b88a44'),
        cop=k.bare_metal('#6e2c18', rough=.36), black=k.painted_metal('#2a1b1b', wear=.35), inox=k.bare_metal('#a9a7a4', rough=.28), hood=k.bare_metal('#8f8c88', grain='blotch', vary=.10, rough=.40, grime=1.0, streaks=.5, bump=.06), white=k.ceramic('#ece4d6', grime=.1),
        rope=k.fabric('#a88a5c', thin=0), noren=raw('crimson', crimson), glass=raw('glass', door_glass), paper=raw('paper', lit_paper), bell=raw('bell', bell_glass), granite=raw('granite', granite),
        red=k.ceramic('#a8281c', grime=.2), cord=k.rubber('#0e0d0f'))
    return M


M = {}


def B(name, seed=0, frame=None):
    b = kit.Build('ichiraku_' + name, seed)
    if frame is not None:
        b.M = frame.copy()
    return b


# =====================================================================================================================
# shared pieces
# =====================================================================================================================
def nail(b, u, y, z, r=.0048):
    b.lathe([(r, 0), (r * .9, .0018), (0, .0028)], M['nail'], 8, m=T((u, y, z)) @ Rx(90))


def planks(b, u0, u1, z0, z1, holes, mats, rails=(.40, 1.45, 2.55, 3.55), thick=.07, lo=.10, hi=.14, top=None, shade=0, butt=.35, toward=None, calm=False):
    """upright boards, each its width, thickness, tone and lean; a dark core behind the open joints; nails on the rails"""
    for xs, za, zb in kit._cells(u1 - u0, z1 - z0, [(h[0] - (u0 + u1) / 2, h[1] - z0, h[2] - (u0 + u1) / 2, h[3] - z0) for h in holes]):
        b.box(xs[0] + (u0 + u1) / 2, xs[1] + (u0 + u1) / 2, .022, thick, za + z0, zb + z0, M['dark'], 0)
    cuts = sorted({u0, u1} | {h[i] for h in holes for i in (0, 2) if u0 < h[i] < u1})
    for a, c in zip(cuts, cuts[1:]):
        ws, s = [], 0
        while s < c - a:
            ws.append(b.r.uniform(lo, hi))
            s += ws[-1]
        if len(ws) > 1 and s - (c - a) > ws[-1] * .5:
            s -= ws.pop()
        k, x = (c - a) / s, a
        for w in ws:
            w *= k
            g, d = (b.r.uniform(.0035, .0045), b.r.uniform(0, .0018)) if calm else (b.r.uniform(.005, .008), b.r.uniform(0, .008))
            mt, tn = b.r.choice(mats), b.r.random()
            for za, zb in kit._spans(z0, z1, [(h[1], h[3]) for h in holes if h[0] < x + w - .01 and h[2] > x + .01]):
                lean = T(((x + w / 2), 0, za)) @ Ry(b.r.uniform(-.06, .06)) @ T((-(x + w / 2), 0, -za))
                # a long board is sometimes two, butted
                brk = [za, zb]
                if zb - za > 2.4 and b.r.random() < butt:
                    brk = [za, za + b.r.uniform(1.0, 2.2), zb]
                for p, q in zip(brk, brk[1:]):
                    b.box(x + g / 2, x + w - g / 2, -d, .024, p + .0012, q - .0012, mt, .0042, .0012, 2, m=lean, tone=min(1, max(0, tn + b.r.uniform(-.1, .1))))
                    if toward is not None:
                        b.T[-1] = b.T[-1] * .7 - .85 * min(1, max(0, 1 - abs(x - toward) / 1.15)) ** 1.3
                    if shade:
                        b.T[-1] = b.T[-1] + .30 - shade * np.clip((b.V[-1][:, 2] - W0) / 3.7, 0, 1)
                    gx = x + w * b.r.uniform(.46, .54)                                # (each is ploughed down its middle)
                    b.box(gx - .0022, gx + .0022, -d - .0006, -d + .002, p + .001, q - .001, M['dark'], 0, 0, 2, m=lean)
                    # a shallow bead down one side catches the light
                    b.box(x + w - g / 2 - .010, x + w - g / 2 - .004, -d - .0022, -d + .002, p + .002, q - .002, mt, .0012, 0, 2, m=lean, tone=tn)
                for z in rails:
                    if za + .04 < z < zb - .04:
                        for q in (.24, .76):
                            nail(b, x + w * q + b.r.uniform(-.006, .006), -d, z + b.r.uniform(-.012, .012))
            x += w


def strip(b, x, z, s, y=0.0, h=.30, w=.075, mat='#ead2a0', size=None, m=None, tilt=0):
    """a paper menu strip, pinned, its words one sign under the other"""
    q = (m or Matrix()) @ T((x, y, z)) @ Ry(tilt)
    b.sheet(lambda u, v: ((u - .5) * w, -.002 - .004 * (1 - v) ** 2 - .0015 * np.sin(v * 5 + x * 9), (v - 1) * h), 3, 8, kit.cardboard(mat, grime=.2), .0008, m=q)
    b.text(s, size or min(w * .72, h * .80 / len(s)), M['ink'], (0, -.0075, -h * .5), .0008, 0, .0008, vertical=True, m=q)
    b.cyl((0, -.006, -.012), .004, .005, M['red'], axis='Y', seg=8, m=q)


def things(b, kind, x, y, z, s=1.0):
    """one small thing standing at (x, y, z), its front to -D; returns its width"""
    r, k = b.r, kit
    at = T((x, y, z)) @ Rz(r.uniform(-14, 14))
    L = lambda p, mt, seg=18, **q: b.lathe([(a * s, c * s) for a, c in p], mt, seg, m=at, **q)
    if kind in ('sake', 'shoyu', 'jug'):
        c = {'sake': r.choice(('#2f5a36', '#5a2a16', '#c9c0a8', '#27455e')), 'shoyu': '#2a120c', 'jug': r.choice(('#6a3a20', '#d8cdb8'))}[kind]
        gm = k._bottle_glass(c)
        p = {'sake': [(0, 0), (.032, 0), (.035, .008), (.035, .15), (.026, .18), (.012, .205), (.011, .245), (.015, .247), (.015, .256), (0, .256)],
             'shoyu': [(0, 0), (.026, 0), (.028, .006), (.028, .075), (.016, .10), (.012, .115), (.012, .128), (0, .128)],
             'jug': [(0, 0), (.040, 0), (.046, .010), (.052, .07), (.046, .13), (.020, .17), (.016, .19), (.020, .196), (.020, .204), (0, .204)]}[kind]
        L(p, gm)
        t = p[-1][1]
        L([(.0155, t - .006), (.0155, t + .008), (0, t + .010)], M['red'] if r.random() < .6 else M['brass'], 12)
        if kind != 'jug':
            w = p[2][0]
            L([(w * 1.01, .03), (w * 1.02, .031), (w * 1.02, t * .42), (w * 1.01, t * .42 + .001)], k.cardboard(r.choice(('#e9d6a8', '#d9a24a', '#c23a24'))))
            L([(w * 1.025, .05), (w * 1.03, .051), (w * 1.03, .062), (w * 1.025, .063)], k.cardboard('#7a2018'))
        return max(a for a, _ in p) * 2 * s + .012
    if kind in ('bowls', 'bowlsr', 'plates', 'cups'):
        mt = {'bowls': M['white'], 'bowlsr': M['red'], 'plates': M['white'], 'cups': k.ceramic(r.choice(('#3c5a6a', '#8a5a34', '#d9cdb4')))}[kind]
        n = r.randint(3, 5)
        R, hh, dz = {'bowls': (.056, .045, .017), 'bowlsr': (.056, .045, .017), 'plates': (.064, .014, .008), 'cups': (.027, .05, .024)}[kind]
        for i in range(n):
            q = T((r.uniform(-.0025, .0025), r.uniform(-.0025, .0025), i * dz * s))
            b.lathe([(a * s, c * s) for a, c in [(0, .002), (R * .45, 0), (R * .48, hh * .10), (R * .80, hh * .45), (R, hh), (R * .95, hh), (R * .72, hh * .5), (R * .3, hh * .22), (0, hh * .2)]], mt, 24, m=at @ q)
        return 2 * R * s + .012
    if kind == 'jar':
        c = r.choice(('#8f2e1c', '#a8642a', '#6e6a34', '#b89c6c', '#5e2430'))
        L([(0, 0), (.036, 0), (.040, .006), (.040, .080), (.032, .095)], k.ceramic(c, rough=r.choice((.14, .34, .5)), coat=r.choice((1, .4, 0)), grime=.5, vary=.35))
        L([(.034, .094), (.036, .096), (.036, .112), (0, .114)], r.choice((M['red'], M['brass'], M['woodd'])))
        L([(.0405, .025), (.041, .026), (.041, .055), (.0405, .056)], k.cardboard('#c6a071'))
        return .092 * s
    if kind in ('tin', 'box'):
        w, d, h = r.uniform(.045, .085) * s, .055 * s, r.uniform(.07, .14) * s
        c = r.choice(('#b8452a', '#c98a34', '#54707a', '#d8c49a', '#7c2f38', '#4e6440'))
        b.box(-w / 2, w / 2, -d / 2, d / 2, 0, h, k.painted_metal(c, wear=.3) if kind == 'tin' else k.cardboard(c), .003, .001, m=at)
        b.box(-w * .36, w * .36, -d / 2 - .0012, -d / 2 + .001, h * .25, h * .70, k.cardboard('#cfae80'), .0005, m=at)
        b.box(-w * .24, w * .24, -d / 2 - .0020, -d / 2, h * .42, h * .52, k.cardboard('#7a2018'), .0004, m=at)
        return w + .012
    if kind == 'canister':
        mt = r.choice((M['inox'], M['cop'], k.painted_metal('#3d5a56'), k.painted_metal('#a33a26')))
        h = r.uniform(.08, .13)
        L([(0, 0), (.034, 0), (.036, .004), (.036, h), (.038, h + .001), (.038, h + .018), (.030, h + .024), (.008, h + .026), (.009, h + .036), (0, h + .040)], mt)
        return .088 * s
    if kind == 'teapot':
        mt = r.choice((M['black'], k.ceramic('#7a3a24'), k.ceramic('#4a6a62')))
        L([(0, 0), (.032, 0), (.050, .018), (.054, .040), (.042, .064), (.022, .072), (.022, .076), (.008, .080), (.009, .090), (0, .093)], mt, 24)
        b.tube([tuple(v * s for v in p) for p in ((.045, 0, .030), (.072, 0, .046), (.084, 0, .070))], [.010 * s, .007 * s, .005 * s], mt, 8, m=at)
        b.tube(kit.smooth_path([tuple(v * s for v in p) for p in ((-.034, 0, .066), (-.030, 0, .112), (.030, 0, .112), (.034, 0, .066))], 6), .004 * s, mt, 8, m=at)
        return .15 * s
    if kind == 'pot':
        mt = r.choice((M['black'], M['inox'], M['black']))
        L([(0, 0), (.060, 0), (.066, .008), (.066, .085), (.071, .088), (.071, .094), (.040, .106), (.010, .108), (.012, .122), (0, .125)], mt, 26)
        for q in (-1, 1):
            b.tube(kit.bend_path([tuple(v * s for v in p) for p in ((q * .064, -.018, .066), (q * .088, -.018, .066), (q * .088, .018, .066), (q * .064, .018, .066))], .01, 4), .005 * s, mt, 8, m=at)
        return .17 * s
    if kind == 'daruma':
        L([(0, 0), (.030, .002), (.046, .022), (.047, .044), (.036, .072), (.018, .084), (0, .087)], k.ceramic('#b3261a', grime=.1), 24, rib=lambda a, h: 1 - .10 * max(0, -math.sin(a)) ** 6 * (1 if h > .035 * s else 0))
        b.lathe([(.020 * s, 0), (.019 * s, .003 * s), (0, .005 * s)], k.ceramic('#ead3b0'), 16, m=at @ T((0, -.0395 * s, .050 * s)) @ Rx(90))
        for q in (-1, 1):
            b.lathe([(.0045 * s, 0), (0, .002 * s)], M['black'], 10, m=at @ T((q * .008 * s, -.0445 * s, .054 * s)) @ Rx(90))
        return .102 * s
    if kind == 'sticks':
        L([(0, 0), (.022, 0), (.026, .004), (.028, .070), (.025, .070), (.022, .01), (0, .01)], k.ceramic(r.choice(('#3f5f70', '#8a3424'))), 18)
        for i in range(9):
            a, t = r.uniform(0, 6.28), r.uniform(.05, .16)
            b.tube([tuple(v * s for v in (.008 * math.cos(a), .008 * math.sin(a), .012)), tuple(v * s for v in (.020 * math.cos(a) + t * .12 * math.cos(a), .020 * math.sin(a), .155 + r.uniform(-.012, .012)))], [.002 * s, .003 * s], r.choice((M['woodd'], M['ctop'], M['red'])), 6, m=at)
        return .068 * s
    if kind == 'plant':
        L([(0, 0), (.026, 0), (.036, .050), (.039, .050), (.039, .058), (.030, .058), (.026, .05), (0, .05)], k.ceramic(r.choice(('#7a4630', '#5f4a40', '#6a5a50')), coat=0, rough=.8, grime=.9), 18)
        lf = k.leaf(r.choice(('#55743a', '#6d8444', '#3f6440', '#7a8050')))
        kd_ = r.random() < .5
        for i in range(34 if kd_ else 18):
            a, t, h = r.uniform(0, 6.28), r.uniform(.015, .075 if kd_ else .055), r.uniform(.02, .10) if kd_ else r.uniform(.05, .12)
            b.sheet(lambda u, v, a=a, t=t, h=h: ((t * u + 0) * math.cos(a) * s - (v - .5) * .020 * s * np.sin(np.pi * np.clip(u, .02, .98)) * math.sin(a),
                                                 t * u * math.sin(a) * s + (v - .5) * .020 * s * np.sin(np.pi * np.clip(u, .02, .98)) * math.cos(a),
                                                 (.055 + h * np.sin(u * 1.7)) * s), 5, 2, lf, .0006, m=at)
        return .088 * s
    if kind == 'cat':                                    # the beckoning cat
        mt = k.ceramic('#efe6d4', grime=.1)
        L([(0, 0), (.028, 0), (.034, .012), (.032, .040), (.022, .060), (.018, .062)], mt, 20)
        b.lathe([(0, -.022 * s), (.016 * s, -.016 * s), (.024 * s, 0), (.017 * s, .016 * s), (0, .021 * s)], mt, 20, m=at @ T((0, -.004 * s, .077 * s)))
        for q in (-1, 1):
            b.lathe([(.008 * s, 0), (0, .018 * s)], mt, 8, m=at @ T((q * .013 * s, -.003 * s, .091 * s)))
            b.lathe([(.0025 * s, 0), (0, .0012 * s)], M['black'], 8, m=at @ T((q * .009 * s, -.0265 * s, .080 * s)) @ Rx(90))
        b.tube([tuple(v * s for v in p) for p in ((.024, -.014, .046), (.032, -.020, .074), (.028, -.024, .098))], [.008 * s, .008 * s, .010 * s], mt, 10, m=at)
        L([(.0215, .058), (.0235, .061), (.0215, .064)], M['red'], 18)
        b.lathe([(0, -.005 * s), (.005 * s, 0), (0, .005 * s)], M['brass'], 10, m=at @ T((0, -.022 * s, .057 * s)))
        return .08 * s
    return .05


def shelf(b, x0, x1, y, z, dep, kinds, s=1.0, mat='wood', brackets=True):
    """a board on its irons, its back at y, and what stands on it"""
    b.box(x0, x1, y - dep, y, z - .018, z, M[mat], .003, .0008, 0)
    b.box(x0, x1, y - dep - .006, y - dep + .004, z - .022, z + .010, M['woodd'], .002, .0005, 0)
    if brackets:
        for x in np.linspace(x0 + .07, x1 - .07, max(2, round((x1 - x0) / .5))):
            b.box(x - .006, x + .006, y - .006, y, z - .11, z - .018, M['iron'], .001)
            b.tube([(x, y - dep * .85, z - .020), (x, y - .006, z - .10)], .004, M['iron'], 6)
    x, i = x0 + .012, 0
    while True:
        kd = kinds[i % len(kinds)]
        i += 1
        n0, l0 = len(b.V), b.nv
        st = b.r.getstate()
        # its width is known once it is made: made at the left edge, then moved on by half of it
        mark = (len(b.V), len(b.Fc), b.nv)
        w = things(b, kd, 0, y - dep * .52, z, s)
        if x + w > x1:
            n_ = len(b.V)
            for k_, q in vars(b).items():                         # (every list the builder keeps piece by piece)
                if isinstance(q, list) and k_ not in ('mats', 'lights') and len(q) == n_:
                    del q[mark[0]:]
            b.nv = mark[2]
            break
        for v in b.V[mark[0]:]:
            v[:, 0:3] += np.array(b.M.to_3x3() @ Vector((x + w / 2, 0, 0)))
        x += w + b.r.uniform(.001, .011)


def pan(b, x, y, z, r, mat, handle=.16, m=None, lid=False):
    """a round pan hung by its handle, its bottom to us; z: its hook"""
    q = (m or Matrix()) @ T((x, y, z)) @ Ry(b.r.uniform(-9, 9)) @ Rx(b.r.uniform(-5, 2))
    c = T((0, 0, -handle - r))
    b.lathe([(r, 0), (r * 1.03, .002), (r * .98, .008), (r * .86, .032), (r * .80, .036), (0, .036)], mat, 30, m=q @ c @ Rx(90))
    b.lathe([(r * .66, .0362), (r * .64, .0372), (0, .0372)], kit.painted_metal('#351a14', wear=0, rough=.62, coat=0, vary=.35), 26, m=q @ c @ Rx(90))             # the fire's black
    if b.r.random() < .5:
        k_ = b.r.uniform(.30, .50)
        b.lathe([(r * k_, .0374), (r * k_, .0384), (r * (k_ - .05), .0384), (r * (k_ - .05), .0374)], mat, 26, m=q @ c @ Rx(90))
    b.tube([(r * 1.02 * math.cos(t), -.003, r * 1.02 * math.sin(t)) for t in np.linspace(0, 6.283, 33)[:-1]], .0028, M['brass'] if mat is M['cop'] else M['steel'], 6, closed=True, m=q @ c)
    b.box(-.011, .011, -.012, -.006, -handle - .012, -.014, M['woodd'] if lid else mat, .003, m=q)
    b.tube([(.007 * math.cos(t), -.009, -.008 + .007 * math.sin(t)) for t in np.linspace(0, 6.28, 13)[:-1]], .0022, M['iron'], 6, closed=True, m=q)
    b.tube([(0, .010, .010), (0, -.006, .012), (0, -.016, .002), (0, -.012, -.006)], .0026, M['iron'], 6, m=q)


def ladle(b, x, y, z, L=.24, r=.030, mat='inox', skim=False):
    q = T((x, y, z)) @ Ry(b.r.uniform(-5, 5))
    b.tube([(0, 0, 0), (0, -.006, -.02), (0, -.006, -L)], [.0035, .005, .004], M[mat], 8, m=q)
    b.lathe([(r, 0), (r * 1.04, .002), (r * .9, .018 if not skim else .004), (r * .5, .028 if not skim else .006), (0, .031 if not skim else .006)], M[mat], 20, m=q @ T((0, .004, -L - r * .9)) @ Rx(90))


def globe(b, x, y, z, r, top, watts, col=(1, .70, .44), hexa='#f3b549'):
    """a small yellow glass globe on its cord"""
    def yolk(mt, g):
        f = g.step(g.n('ShaderNodeLayerWeight', {'Blend': .5}).outputs['Facing'], .80, .0)
        out(g, mt, g.n('ShaderNodeEmission', {'Color': g.mix(f, kit.emit_colour('#e08a2c'), kit.emit_colour('#ffe09a')), 'Strength': 1.15}).outputs[0], (.9, .7, .3), .4, 0, kit.emit_colour('#f6c860'))
    g_ = B('globe', x)                                   # (an object of its own: its lamp, in its middle, shines through it)
    g_.lathe([(0, -r)] + [(r * math.cos(t), r * math.sin(t)) for t in np.linspace(-1.35, 1.25, 12)], raw('globe', yolk), 26, m=T((x, y, z)), sharp=80)
    b.lathe([(r * .40, r * .90), (r * .46, r * .92), (r * .46, r * 1.25), (r * .2, r * 1.45), (0, r * 1.5)], M['brass'], 18, m=T((x, y, z)))
    b.tube([(x, y, z + r * 1.4), (x, y, top)], .0028, M['cord'], 6)
    b.lathe([(.030, 0), (.028, -.012), (0, -.016)][::-1], M['brass'], 16, m=T((x, y, top)))
    if watts:
        b.light((x, y, z), watts, col, r * .6)
    o_ = g_.done(coll=b.coll)
    o_.visible_shadow = o_.visible_diffuse = False


# =====================================================================================================================
# the front
# =====================================================================================================================
def front(c):
    b = B('front', 3, FRONT)
    bay = (-BAY1, W0, -BAY0, BAYT)
    planks(b, -D1, -D0, W0, TOP - .03, [bay], M['plank'], rails=(.34, 2.72), shade=1.0, butt=0, lo=.094, hi=.102, calm=True)
    # the corner boards
    for u0, u1 in ((-D1 - .004, -D1 + .030), (-D0 - .030, -D0 + .004)):
        b.box(u0, u1, -.016, .07, W0, TOP - .03, M['plank'][1], .006, .001, 2)
    b.done(coll=c)

    b = B('bay', 4, FRONT)
    P, A = M['post'], M['beam']
    jb = -BAY0 - .112                                         # the near post's inner side (column 1224)
    b.box(-BAY1, -BAY1 + .050, -.020, .034, 2.612, BAYT - .165, A, .003, .0006, 2)
    b.box(-BAY1, -BAY1 + .108, -.020, .034, W0, 2.613, P, .005, .0015, 2, tone=.35)
    b.box(-BAY1 + .107, -BAY1 + .112, -.012, .040, W0, 2.61, M['dark'], .001)
    b.box(-BAY1 + .012, -BAY1 + .020, -.0225, -.018, W0 + .15, BAYT - .17, A, .001)
    for u0, u1 in ((-BAY1 - .012, -BAY1 + .004), (-BAY0 - .004, -BAY0 + .012)):
        b.box(u0, u1, -.028, .03, W0, BAYT - .01, A, .004, .001, 2)
    b.box(-BAY1 - .012, -BAY0 + .012, -.026, .10, BAYT - .165, BAYT - .035, A, .006, .0015, 0)
    b.box(-BAY1 - .020, -BAY0 + .020, -.036, .10, BAYT - .035, BAYT, M['beam2'], .005, .001, 0)
    # ---- the transom: a thick frame, thin square bars, the lit paper set back
    t0, t1, z0, z1 = -9.712, -8.396, 2.716, 3.004
    for u0, u1 in ((-BAY1 + .106, t0), (t1, jb + .002)):
        if u1 > u0:
            b.box(u0, u1, -.014, .06, z0 - .03, z1 + .02, A, .004)
    b.box(t1, -BAY0 - .002, -.010, .06, z0 - .03, z1 + .02, A, .004)
    b.box(-BAY1 + .106, -BAY0, -.032, .06, z1, BAYT - .163, A, .004, 0, 0)
    b.box(-BAY1 + .01, -BAY0 - .004, -.030, .06, z0 - .050, z0, M['beam2'], .004, 0, 0)
    b.box(-BAY1 - .006, -BAY0 + .006, -.040, .06, 2.624, 2.660, M['beam2'], .006, .0012, 0)       # its ledge
    for q0, q1, r0, r1 in ((t0, t1, z1 - .010, z1), (t0, t1, z0, z0 + .010), (t0, t0 + .010, z0, z1), (t1 - .010, t1, z0, z1)):
        b.box(q0, q1, -.010, .014, r0, r1, M['slat'], .002)
    n = 18
    for i in range(1, n):
        u = t0 + .008 + (t1 - t0 - .016) * i / n
        b.box(u - .0080, u + .0080, -.010, -.002, z0 + .004, z1 - .004, M['slat'], .0012, .0004, 2)
    b.box(t0 - .01, t1 + .01, .016, .019, z0 - .01, z1 + .01, M['paper'], 0)
    b.box(t0 - .03, t1 + .03, .022, .06, z0 - .04, z1 + .03, M['dark'], 0)
    # ---- the head board behind the noren's rod, the door's head
    zh = 2.13
    for i, (q0, q1) in enumerate(((2.525, 2.612), (2.44, 2.523), (2.35, 2.438))):
        b.box(-BAY1 + .106, jb + .002, .004 + .002 * i, .06, q0, q1, A, .003, .0012, 0, tone=(.8, .3, .6)[i])
    b.box(-BAY1 + .106, jb + .002, -.004, .10, zh, 2.348, M['beam2'], .005, .001, 0)
    b.done(coll=c)
    # the near post stands apart: a lamp of its own warms it
    b = B('jamb', 5, FRONT)
    b.box(-BAY0 - .056, -BAY0, -.016, .10, 2.612, BAYT - .165, M['beam'], .003, .0006, 2)
    b.box(jb, -BAY0, -.024, .10, .92, 2.613, raw('post', lit_post), .003, .0005, 2, tone=.6)
    b.box(jb, -BAY0, -.024, .10, W0, .9205, raw('post', lit_post), .003, .0005, 2, tone=.6)
    b.box(jb + .004, jb + .012, -.0275, -.02, W0 + .15, 2.60, raw('post', lit_post), .002, .0005, 2)
    for T_, V_ in zip(b.T, b.V):                                  # (sooted to its foot)
        T_ -= 1.1 * np.clip((1.05 - V_[:, 2]) / .9, 0, 1)
    jamb = b.done(coll=c)

    # ---- the sliding doors
    b = B('door', 6, FRONT)
    Dm, Rb = M['door'], M['rib']
    zs, zr0, zr1, zp = .300, .920, .996, .372
    uL, uM, uR = -BAY1 + .108, -9.395, jb
    b.box(uL - .01, uR + .01, -.030, .115, W0 - .01, zs - .012, M['woodd'], .005, .001, 0)            # the sill, its two rails
    for y in (.022, .054):
        b.box(uL, uR, y - .003, y + .003, zs - .014, zs - .002, M['brass'], .001)

    def leaf(u0, u1, y, s0, s1, pale, th=.030):
        b.box(u0, u0 + s0, y, y + .024, zs, zr0 + .002, Dm, .0035, .0006, 2)
        b.box(u0, u0 + s0, y, y + .012, zr0, zh + .01, pale, .0035, .0006, 2)
        b.box(u1 - s1, u1, y, y + th, zs, zh + .01, Dm, .0035, .0006, 2)
        a, e = u0 + s0, u1 - s1
        b.box(a, e, y - .004, y + .030, zr0, zr1, Dm, .004, .0006, 0)                                  # the mid rail
        b.box(a, e, y, y + .030, zs, zp, Dm, .004, .0006, 0)
        b.box(a, e, y, y + .030, zh - .03, zh + .01, Dm, .004, .0006, 0)
        b.box(a, e, y + .012, y + .016, zr1 - .004, zh - .026, M['glass'], 0)
        b.box(a, e, y + .016, y + .022, zp, zr0, M['post'], 0, 0, 2, tone=-.6)
        for q0, q1 in ((zp, zp + .008), (zr0 - .008, zr0)):
            b.box(a, e, y + .002, y + .016, q0, q1, M['woodd'], .002, 0, 0)
        k = max(2, round((e - a) / .029))
        for i in range(k):                                                                           # the ribs
            x = a + (e - a) * (i + .5) / k
            w = .0102 * b.r.uniform(.55, 1.18)
            b.box(x - w, x + w, y + .0035 + b.r.uniform(0, .0012), y + .018, zp + .008, zr0 - .008, Rb, .003, .0004, 2)
            b.T[-1] = np.maximum(-1.24, b.T[-1] * 1.2 + .46 - 2.5 * (1 - np.clip((b.V[-1][:, 2] - zp) / (zr0 - zp), 0, 1)) - .55 * min(1, max(0, (-8.95 - x) / .55)))
        for q in (a, e - .007):                                                                      # the glass beads
            b.box(q, q + .007, y + .005, y + .014, zr1, zh - .03, Dm, .002)
        b.box(a, e, y + .005, y + .014, zr1, zr1 + .008, Dm, .002)
    leaf(uL - .005, uM - .010, .036, .010, .010, Dm, .010)
    leaf(uM - .015, uR + .045, .008, .030, .044, M['pale'])
    for T_, V_ in zip(b.T, b.V):
        T_ -= .85 * np.clip((.82 - V_[:, 2]) / .50, 0, 1) + .45 * np.clip((V_[:, 1] - 9.0) / .6, 0, 1) * np.clip((1.0 - V_[:, 2]) / .5, 0, 1)
        np.maximum(T_, -1.24, out=T_)
    return jamb, b.done(coll=c)


def cloth(x, z):
    """the noren's pleats: how far the cloth stands out at (u, z); tight by the rod, opening to the hem"""
    t = np.clip((2.317 - z) / .71, 0, 1.05)
    w = x * 2 * math.pi / .108 + 1.05 * np.sin(x * 11) + .35 * np.sin(t * 3 + x * 7)
    s = np.sin(w)
    fold = np.sign(s) * np.abs(s) ** .55 * .5 + .5                      # flat crests, quick dark valleys
    fine = .5 + .5 * np.sin(w * 2.9 + 1.3 + np.sin(x * 23))
    for u_, w_ in ((-8.525, .185), (-8.995, .15)):                         # (the cloth lies flatter where it is written on)
        fl = np.exp(-((x - u_) / w_) ** 6) * np.exp(-((z - 1.93) / .22) ** 6)
        fold, fine = fold * (1 - .74 * fl) + .45 * fl, fine * (1 - .7 * fl)
    return -(.008 + (.017 + .016 * t) * (1 + .5 * np.sin(x * 5.3 + 1)) * fold + .0035 * fine * (1 - .4 * t) + .010 * t * np.sin(x * 4.1 + 1))


def noren(c):
    b = B('noren', 7, T((4.565 - XF, 0, 0)) @ FRONT)
    u0, u1, zt, zb = -9.705, -8.335, 2.313, 1.606
    cuts = [u0, -9.235, -8.787, u1]
    zsl = 2.085
    for i in range(3):
        a, e = cuts[i], cuts[i + 1]
        lo = zb + (.004, -.004, .006)[i]
        sg = (-1 if i else 0, 1 if i < 2 else 0)

        def f(u, v, a=a, e=e, lo=lo, sg=sg, i=i):
            z = zt + (lo - zt) * (1 - v)
            op = np.clip((zsl - z) / (zsl - lo), 0, 1)
            # the slits open downward: each panel's edge draws away
            x = a + (e - a) * u + .0004 * op ** .8 * ((1 - u) ** 2 * (-sg[0]) - u ** 2 * sg[1])
            z = z - .010 * np.sin(u * 5 + i) * (1 - v) - .006 * np.sin(u * 19 + i * 2) * (1 - v)
            return x, cloth(x, z) - .002 * op * (u ** 6 * sg[1] * .8 + (1 - u) ** 6 * (-sg[0]) * .5), z
        b.sheet(f, 130, 26, M['noren'], .0016)
        b.sheet(lambda u, v: (f(u, .035 * v)[0], f(u, .035 * v)[1] - .0016, f(u, .035 * v)[2]), 130, 1, M['noren'], .0012)          # the hem
    # the rod, its two irons, the loops
    rod = raw('rod', bamboo)
    b.tube([(u0 - .045, 0, 2.337), (u1 + .045, 0, 2.337)], .0125, rod, 14)
    for s, u in ((-1, u0 - .045), (1, u1 + .045)):
        b.lathe([(.0125, 0), (.018, .004), (.018, .012), (0, .020)], M['iron'], 14, 'X', m=T((u, 0, 2.337)) @ Rz(0 if s > 0 else 180))
        b.tube(kit.bend_path([(u - s * .02, .06, 2.362), (u - s * .02, -.004, 2.362), (u - s * .02, -.018, 2.337), (u - s * .02, 0, 2.321)], .008, 4), .0045, M['iron'], 8)
    m = 11
    for i in range(m):
        x = u0 + (u1 - u0) * (i + .5) / m
        y = float(cloth(np.array(x), np.array(2.313)))
        b.sheet(lambda u, v: (x - .020 + .040 * v, np.where(u < .5, -.0150, .0150) * np.minimum(1, np.abs(u - .5) * 5) + (y + .015) * np.clip(1 - u * 3, 0, 1),
                              2.303 + np.sin(np.pi * np.clip(u, 0, 1)) ** .5 * .050), 12, 1, M['noren'], .0016)
    # 一 and 楽, each set where it is painted
    ink = raw('ink', dyed_out)

    def level(v, uc, zc):
        """the signs on the cloth, each drawn level for the painting's eye, as they are painted"""
        u_, z_ = v[:, 0] + uc, v[:, 2] + zc
        dc = np.where(u_ < -8.80, 9.0, 8.525)
        z_ = EYE + (z_ - EYE) * (1 + .9 * (-u_ / dc - 1))
        return np.stack([u_, cloth(u_, z_) - .0030 + np.where(v[:, 1] > -.0002, .0004, 0), z_], 1)
    im, px, lo = kit._letters('ichiraku_noren')
    at, k = kit._TEXT[('letters_at', 'ichiraku_noren')], (4.565 - .025) / 4.62
    h, L = (im.shape[1] - 7) * px * k, (im.shape[0] - 7) * px * k
    uc, zc = -at[1] * k, EYE + (at[2] - EYE) * k
    if WEB:
        v_, f_ = kit._text_mesh('@ichiraku_noren', h, .0006, 0, -.0016, None, L, False, 1.0, False)
        b.add(level(v_, uc, zc) - (0, .004, 0), f_, ink)
    else:
        b.text('@ichiraku_noren', h, ink, (0, 0, 0), .0006, 0, -.0016, length=L,
           warp=lambda v: level(v, uc, zc))
    return b.done(coll=c)


def sign(c):
    b = B('sign', 8, FRONT)
    f = XS - XF                                                   # its face: 25 cm out
    u0, u1, z0, z1 = -dcol(1113.2, XS), -dcol(1265.2, XS), 3.218, 3.760
    um, zm = (u0 + u1) / 2, (z0 + z1) / 2
    L, E = M['lacq'], M['edge']
    b.box(u0 + .006, u1 - .006, f + .014, f + .078, z0 + .006, z1 - .006, L, .005, 0, 0)          # the shallow tray which is seen
    b.box(u0 + .50, u1 - .50, f + .07, .0, z0 + .05, z1 - .05, L, .006, 0, 0)                       # and its deep case behind
    # the bevelled frame: a broad dark moulding, a thin red-brown bead on each of its edges
    w = .034
    for s, z in ((1, z1), (-1, z0)):
        b.box(u0, u1, f - .004, f + .082, *sorted((z, z - s * w)), L, .007, .0005, 0)
        b.box(u0 + .004, u1 - .004, f - .0075, f + .002, *sorted((z - s * .002, z - s * .0065)), E, .0015, 0, 0)
        b.box(u0 + w, u1 - w, f - .003, f + .012, *sorted((z - s * w, z - s * (w + .0060))), E, .0018, 0, 0)
    for s, u in ((1, u1), (-1, u0)):
        b.box(*sorted((u, u - s * w)), f - .0045, f + .0815, z0 + w - .002, z1 - w + .002, L, .007, .0005, 2)
        b.box(*sorted((u - s * .002, u - s * .0065)), f - .008, f + .002, z0 + .004, z1 - .004, E, .0015, 0, 2)
        b.box(*sorted((u - s * w, u - s * (w + .0060))), f - .0035, f + .012, z0 + w, z1 - w, E, .0018, 0, 2)
    # a little sheet-metal drip over it, a row of pins
    b.box(u0 - .006, u1 + .006, f - .010, f + .10, z1, z1 + .005, M['coping'], .001, 0, 0)
    for i in range(7):
        for z in (z0 + .017, z1 - .017):
            b.lathe([(.005, 0), (.0045, .002), (0, .003)], M['steel'], 10, m=T((u0 + .08 + (u1 - u0 - .16) * i / 6, f - .004, z)) @ Rx(90))
    b.box(u0 + .012, u1 - .012, f + .076, f + .084, z0 + .012, z1 - .012, kit.painted_metal('#4a3a3a', streaks=1.0, grime=.8, wear=.9, wear_col=(.16, .06, .03), wear_metal=0), .002)
    b.tube(kit.bend_path([(u1 - .26, f + .13, zm + .09), (u1 - .26, f + .13, z1 - .06), (u1 - .52, f + .13, z1 - .06), (u1 - .52, -.03, z1 - .06), (u1 - .52, -.03, z1 + .12)], .03), .010, M['zinc'], 10)
    for i in range(6):                                                                 # its back: ribs, the transformer, its leads
        u = u0 + .12 + (u1 - u0 - .24) * i / 5
        b.box(u - .016, u + .016, f + .078, f + .104, z0 + .03, z1 - .03, M['zinc'], .002)
    for z in (z0 + .09, z1 - .09):
        b.box(u0 + .03, u1 - .03, f + .078, f + .092, z - .014, z + .014, M['zinc'], .002)
    hb_ = kit.painted_metal('#57483f', streaks=1.0, grime=1.0, wear=1.0, flakes=.15, wear_col=(.17, .065, .03), wear_metal=0)
    b.box(u1 - .40, u1 - .14, f + .084, f + .150, zm - .13, zm + .13, hb_, .006)                                  # the transformer's case: a hatch, hinges, a catch
    b.box(u1 - .385, u1 - .155, f + .150, f + .156, zm - .115, zm + .115, hb_, .003)
    for z in (zm - .07, zm + .07):
        b.cyl((u1 - .388, f + .154, z - .018), .006, .036, M['zinc'], seg=10)
    b.box(u1 - .185, u1 - .165, f + .155, f + .166, zm - .015, zm + .015, M['zinc'], .002)
    for i in range(5):
        b.box(u1 - .34, u1 - .22, f + .1555, f + .158, zm + .040 + i * .012, zm + .045 + i * .012, M['dark'], 0)
    b.box(u1 - .30, u1 - .24, f + .1555, f + .158, zm - .075, zm - .045, kit.painted_metal('#b08a2c', wear=1.0, grime=.8), .0005)
    rs_ = raw('rust_run', fading((.110, .042, .018), .85, 60.0))
    for i in range(6):
        for z_ in (z1 - .09, z0 + .20):
            u = u0 + .12 + (u1 - u0 - .24) * i / 5 + b.r.uniform(-.01, .01)
            b.sheet(lambda a, v, u=u, z_=z_: (u - (a - .5) * .06, f + .0865 + 0 * a, z_ - v * .17), 1, 1, rs_, 0)
    b.tube(kit.smooth_path([(u1 - .26, f + .13, zm - .09), (u1 - .30, f + .15, z0 + .06), (u1 - .48, f + .14, z0 + .08), (u1 - .52, f + .12, zm)], 8), .005, M['cord'], 8)
    # two steel brackets, a strut under each; the cable and its gland
    for u in (um - .80, um + .80):
        b.box(u - .028, u + .028, -.030, -.008, z0 - .10, z1 - .02, M['steel'], .002)
        b.box(u - .020, u + .020, f + .03, -.008, z0 - .016, z0 - .004, M['steel'], .002)
        b.tube([(u, f + .05, z0 - .016), (u, -.030, z0 - .088)], .008, M['steel'], 10)
        for z in (z0 - .07, z0 - .035):
            b.lathe([(.008, 0), (.008, .005), (0, .006)], M['zinc'], 6, m=T((u, -.030, z)) @ Rx(90))
    G = kit.painted_metal('#2b2a2f', wear=.5, streaks=.6, grime=.8, wear_col=(.07, .035, .022), wear_metal=0)
    ue = -D0 - .42                                                               # its frame: two channels from the wall, rails which run past the corner, a cross
    for z in (z0 + .075, z1 - .085):
        for u in (ue, -D0 - .06):
            b.box(u - .022, u + .022, f + .10, -.010, z - .022, z + .022, G, .004)
            b.box(u - .050, u + .050, -.018, -.006, z - .060, z + .060, G, .002)
            for dz in (-.042, .042):
                b.lathe([(.008, 0), (.008, .006), (0, .007)], M['zinc'], 6, m=T((u, -.018, z + dz)) @ Rx(90))
        b.box(ue - .10, u1 - .06, f + .100, f + .135, z - .028, z + .028, G, .004)
    for a_, c_ in ((z0 + .10, z1 - .11), (z1 - .11, z0 + .10)):
        b.tube([(-D0 + .0, f + .128, a_), (u1 - .09, f + .128, c_)], .013, G, 10)
    b.box(-D0 - .50, u1 - .05, f + .020, f + .060, z0 - .030, z0 - .002, G, .004)                                     # a shoe under it, and the stay to the wall
    b.tube([(u1 - .10, f + .05, z0 - .028), (-D0 - .04, -.03, z0 - .34)], .019, G, 12)
    b.box(u1 - .30, u1 - .20, f + .02, f + .09, z0 - .040, z0 - .028, M['steel'], .002)
    b.tube([(u1 - .25, f + .06, z0 - .010), (-D0 - .04, -.03, z0 - .32)], .015, M['steel'], 10)
    b.box(-D0 - .070, -D0 - .012, -.030, -.014, z0 - .40, z0 - .27, G, .002)
    for z in (z0 + .05, z1 - .06):                                                    # the arms which carry its near end past the corner
        b.box(-D0 - .05, u1 - .10, -.045, -.020, z - .016, z + .016, M['steel'], .002)
        b.tube([(u1 - .12, f + .09, z), (-D0 - .03, -.012, z)], .019, M['steel'], 10)
    b.tube(kit.smooth_path([(u0 + .30, f + .075, z1 - .12), (u0 + .28, f + .15, z1 - .17), (u0 + .30, -.05, z1 - .07), (u0 + .33, -.02, z1 + .03), (u0 + .33, .01, z1 + .06)], 8), .0055, M['cord'], 8)
    b.cyl((u0 + .30, f + .072, z1 - .12), .010, .02, M['steel'], axis='Y', seg=12)
    # ---- the neon: the painted letters, thin glass tubes
    im, px, lo = kit._letters('ichiraku')
    at = kit._TEXT[('letters_at', 'ichiraku')]
    k = (XS - .024) / 4.55
    h, ln = (im.shape[1] - 7) * px * k, (im.shape[0] - 7) * px * k
    tube, halo = raw('neon', neon_glass), raw('halo', neon_halo)
    hb = B('halo', 8, FRONT)
    A = Vector((-at[1] * k, f + .012, EYE + (at[2] - EYE) * k))
    runs = kit.strokes('@ichiraku', h, length=ln)
    raku = [q_ for q_ in runs if all(-.62 * k < x < -.34 * k for x, z in q_)]
    rx = [x for q_ in raku for x, z in q_]
    rz = [z for q_ in raku for x, z in q_]
    bx0, bx1, bz0, bz1 = min(rx), max(rx), min(rz), max(rz)
    seg = lambda *q_: [tuple(Vector(a_).lerp(Vector(b_), t_ / 4)) for a_, b_ in zip(q_, q_[1:]) for t_ in range(4)] + [q_[-1]]
    hand = [seg((.53, 1.0), (.46, .90)), seg((.31, .88), (.69, .88), (.69, .52), (.31, .52), (.31, .88)), seg((.33, .70), (.67, .70)),
            seg((.06, .92), (.20, .79)), seg((.03, .53), (.21, .65)), seg((.95, .93), (.81, .79)), seg((.79, .66), (.98, .53)),
            seg((.0, .40), (1.0, .40)), seg((.50, .50), (.50, .0)), seg((.45, .37), (.05, .07)), seg((.55, .37), (.95, .07))]
    runs = [(q_, .0054, 2) for q_ in runs if q_ not in raku] + [([(bx0 + (bx1 - bx0) * u, bz0 + (bz1 - bz0) * v) for u, v in q_], .0046, 0) for q_ in hand]
    for ln_, tr_, sm_ in runs:
        pt = [A + Vector((x, -.016, z)) for x, z in ln_]
        for _ in range(sm_):                                                         # (bent by hand, not by pixel)
            if len(pt) > 4:
                pt = [pt[0]] + [pt[i - 1] * .25 + pt[i] * .5 + pt[i + 1] * .25 for i in range(1, len(pt) - 1)] + [pt[-1]]
        for t_ in ((.28, .72) if len(pt) > 6 else ()):
            p = pt[int(t_ * (len(pt) - 1))]
            b.cyl((p.x, p.y + .004, p.z), .0032, .013, kit.ceramic('#8a8078'), axis='Y', seg=8, bevel=0)
        cl = (pt[0] - pt[-1]).length < h * .03 and len(pt) > 5
        ln5 = kit.smooth_path(pt[:-1] if cl else pt, 5, cl) if sm_ else (pt[:-1] if cl else pt)
        b.tube(ln5, tr_, tube, 12, closed=cl)
        hb.tube(ln5, .019, halo, 14, closed=cl, caps=False)
        for p, p_ in ([] if cl else ((ln5[0], ln5[1]), (ln5[-1], ln5[-2]))):
            p, p_ = Vector(p), Vector(p_)
            qd = T(p) @ (p - p_).normalized().to_track_quat('Z', 'Y').to_matrix().to_4x4()
            b.lathe([(tr_ * math.cos(t), tr_ * math.sin(t)) for t in np.linspace(0, 1.57, 5)], tube, 12, m=qd, sharp=80)
            hb.lathe([(.019 * math.cos(t), .019 * math.sin(t)) for t in np.linspace(0, 1.57, 6)], halo, 14, m=qd, sharp=80)
            b.cyl((p.x, p.y + tr_ * .8, p.z), .0050, .013, M['dark'], axis='Y', seg=10, bevel=.001)
    zc_ = A.z - h * .5 - .035
    b.tube([(A.x - .93, f + .006, zc_), (A.x + .93, f + .006, zc_)], .0042, M['cord'], 8)
    for q_, tr_, sm_ in runs:
        x_, z_ = min(q_, key=lambda p_: p_[1])
        if z_ < -.02:
            b.tube([(A.x + x_, f + .007, A.z + z_), (A.x + x_, f + .006, zc_)], .0024, M['cord'], 6)
    for i in range(9):
        b.box(A.x - .90 + i * .225 - .006, A.x - .90 + i * .225 + .006, f + .0005, f + .013, zc_ - .008, zc_ + .008, M['steel'], .001)
    b.light((A.x, A.y - .09, A.z), 3.0, (1, .09, .035), (1.8, .2), 'AREA', to=(0, 1, 0))
    b.light((A.x, f + .10, z0 - .02), .8, (1, .12, .05), (1.9, .05), 'AREA', to=(0, .25, -1))
    ho = hb.done(coll=c)
    ho.visible_diffuse = ho.visible_glossy = ho.visible_shadow = ho.visible_transmission = False
    # ---- the emblem: a cream disc, a red bowl, its noodles, two sticks, three curls of steam
    De = dcol(1129, XS - .012)
    ue, ze, a, e = -De, hrow(411, De), .205, .152
    cream = kit.emissive('#f9d896', 1.0)
    rim = kit.emissive('#eca858', .9)
    ring = lambda s, n=48: [(s * a * math.cos(t), s * e * math.sin(t)) for t in np.linspace(0, 2 * math.pi, n + 1)[:-1]]
    q = T((ue, f + .013, ze))
    b.prism(ring(1.0), .016, rim, .003, m=q)
    b.prism(ring(.95), .019, cream, .002, m=q)
    dk = kit.emissive('#7d1712', .9)
    br = kit.emissive('#5a140f', .8)
    dk['kit_colour'], br['kit_colour'] = (.16, .012, .010), (.08, .008, .006)
    S = lambda P: [(x * a, z * e) for x, z in P]
    bw = [(.70 * math.cos(t), -.10 + .60 * math.sin(t)) for t in np.linspace(math.pi, 2 * math.pi, 22)]
    bw = [(x, max(z, -.66)) for x, z in bw]
    b.prism(S(bw), .024, dk, .002, m=q)
    b.prism(S([(-.34, -.66), (.34, -.66), (.28, -.76), (-.28, -.76)]), .024, dk, .002, m=q)
    b.prism(S([(-.76, -.02), (.76, -.02), (.74, -.10), (-.74, -.10)]), .027, dk, .002, m=q)
    nd = kit.emissive('#fff0c0', 1.05)
    for i in range(7):                                                                         # noodles over the rim
        x = -.52 + i * .155
        b.tube([((x + .07 * j) * a, -.024, (.00 + .085 * math.sin(j * 1.55)) * e) for j in range(3)], .0034, nd, 6, m=q)
    for dx in (0, .17):
        b.tube([((-.02 + dx) * a, -.026, .02 * e), ((.50 + dx * 1.15) * a, -.026, (.70 - dx * .6) * e)], .0042, br, 8, m=q)
    for x in (-.46, -.27, -.08):
        b.tube(kit.smooth_path([((x + .035 * math.sin(j * 1.9)) * a, -.024, (.17 + .105 * j) * e) for j in range(5)], 4), .0032, br, 6, m=q)
    b.light((ue, f - .12, ze), .08, (1, .75, .42), .12)
    b.done(coll=c)


def neon_glass(mt, g):
    """a lit tube: pale salmon where it faces us, red-orange on its sides"""
    f = g.n('ShaderNodeLayerWeight', {'Blend': .5}).outputs['Facing']
    k = g.step(f, .50, .06)
    a, b = kit.emit_colour('#ffb47c'), kit.emit_colour('#ff480e')
    bs = g.n('ShaderNodeBsdfPrincipled', {'Base Color': (.5, .2, .12), 'Roughness': .2, 'Emission Color': g.mix(k, b, a), 'Emission Strength': 1.0})
    out(g, mt, bs.outputs[0], (1, .45, .25), .2, 0, kit.emit_colour('#ff8a5a'))


def neon_halo(mt, g):
    """the red air round a tube: clear, glowing where one looks through its middle"""
    f = g.n('ShaderNodeLayerWeight', {'Blend': .5}).outputs['Facing']
    k = g.m('POWER', g.m('SUBTRACT', 1.0, f, clamp=True), 3.2)
    e = g.n('ShaderNodeEmission', {'Color': (1.0, .070, .018), 'Strength': g.m('MULTIPLY', k, .44)}).outputs[0]
    sh = g.n('ShaderNodeAddShader', {0: e, 1: g.n('ShaderNodeBsdfTransparent').outputs[0]}).outputs[0]
    out(g, mt, sh, (1, .2, .1))


def lamp_halo(mt, g):
    f = g.n('ShaderNodeLayerWeight', {'Blend': .5}).outputs['Facing']
    k = g.m('POWER', g.m('SUBTRACT', 1.0, f, clamp=True), 7.0)
    e = g.n('ShaderNodeEmission', {'Color': (1.0, .36, .13), 'Strength': g.m('MULTIPLY', k, .11)}).outputs[0]
    out(g, mt, g.n('ShaderNodeAddShader', {0: e, 1: g.n('ShaderNodeBsdfTransparent').outputs[0]}).outputs[0], (1, .5, .3))


def lamps(c):
    """two goosenecks: dark iron, a fluted frosted bell, the bulb in it, its pool on the planks"""
    for i, col_row in enumerate(((1131, 511), (1241, 483))):
        x = 4.515
        d = dcol(col_row[0], x)
        z = hrow(col_row[1], d)
        b = B('lamp_%d' % i, 9 + i, FRONT)
        u, y, I = -d, x - XF, M['iron']
        zp = z + .150
        b.lathe([(.029, 0), (.029, .004), (.025, .008), (.014, .011), (.011, .018), (0, .020)], I, 26, m=T((u, -.007, zp)) @ Rx(90))
        for s in (-1, 1):
            b.lathe([(.0035, 0), (.003, .002), (0, .003)], M['brass'], 8, m=T((u + s * .020, -.013, zp)) @ Rx(90))
        path = kit.smooth_path([(u, -.02, zp), (u, -.055, zp + .012), (u, y * .72, zp + .026), (u, y * .94, zp + .012), (u, y, zp - .020), (u, y, zp - .062)], 7)
        b.tube(path, .0048, I, 12)
        q = T((u, y, zp - .058))
        b.lathe([(.027, -.052), (.030, -.050), (.030, -.040), (.022, -.030), (.017, -.016), (.015, -.004), (.010, .004), (0, .005)], I, 24, m=q)
        b.lathe([(.031, -.046), (.033, -.044), (.031, -.042)], M['brass'], 24, m=q)
        # the bell: 14 flutes which deepen to a scalloped lip
        rib = lambda a, h: 1 + .075 * math.cos(a * 14) * min(1, max(0, (-.050 - h) / .07)) ** 1.1
        r = .047
        b.lathe([(r * 1.00, -.140), (r * 1.10, -.139), (r * 1.08, -.131), (r * 1.00, -.120), (r * .96, -.100), (r * .93, -.078), (r * .84, -.062), (r * .62, -.053), (.026, -.047)], M['bell'], 84, m=q, rib=rib, sharp=80)
        b.lathe([(0, -.126), (.012, -.123), (.020, -.110), (.021, -.098), (.014, -.080), (.010, -.066), (.010, -.05)], kit.emissive('#ffe8cc', 1.6), 18, m=q)
        h_ = B('halo_lamp_%d' % i, 9 + i, FRONT)
        h_.lathe([(.19 * math.cos(t), .19 * math.sin(t)) for t in np.linspace(-1.57, 1.57, 18)], raw('halo_lamp', lamp_halo), 30, m=q @ T((0, 0, -.095)), sharp=80)
        h_ = h_.done(coll=c)
        h_.visible_diffuse = h_.visible_glossy = h_.visible_shadow = h_.visible_transmission = False
        b.cyl((0, 0, -.150), .003, .03, M['brass'], m=q, seg=8, bevel=.001)
        p = q @ Vector((0, .012, -.158))
        warm = (1, .47, .22)
        b.light(tuple(p), 7.5, warm, .035, 'SPOT', to=(0, .36, -1), spread=112)
        b.light(tuple(q @ Vector((0, .035, -.172))), (3.4, 2.5)[i], warm, .03, 'SPOT', to=(0, .36, -1), spread=86)
        b.light(tuple(q @ Vector((0, .015, -.34))), (14, 10.5)[i], warm, .05, 'SPOT', to=(0, .13, -1), spread=50)          # (it runs on down the boards)
        b.light(tuple(q @ Vector((0, -.03, -.17))), .12, warm, .05)
        b.done(coll=c)


def step(c):
    """one solid slab of granite against the wall, its four corners where they are painted (top at H 0.25: a 15 cm rise
    from the walk to the sill, 10 of them in the stone), its edges a little chipped"""
    b = B('step', 11)
    P = [(4.64, 9.94), (4.345, 9.94), (4.336, 8.335), (4.64, 8.335)]
    pts = []
    for i, (p, q) in enumerate(zip(P, P[1:] + P[:1])):
        p, q = Vector(p), Vector(q)
        n = max(2, int((q - p).length / .035))
        d = (q - p).normalized()
        nr = Vector((-d.y, d.x))                                 # inward
        cen = Vector((4.49, 9.15))
        if nr.dot(cen - p) < 0:
            nr = -nr
        for k in range(n):
            ch = b.r.random()
            o = (b.r.uniform(.006, .016) if ch < .05 and i != 1 else b.r.uniform(0, .0022)) if i in (0, 1, 2) and 0 < k else 0
            pts.append([p.lerp(q, k / n), nr, o, k])
    for i, q in enumerate(pts):                                  # (the corners draw in along their bisector)
        if q[3] == 0:
            s = q[1] + pts[i - 1][1]
            q[1] = s / max(.3, s.dot(pts[i - 1][1]))
    pts = [tuple(q[:3]) for q in pts]
    n = len(pts)
    bev = .010
    H = .25
    rings = []
    for z, ins, ck in ((W0 - .04, 0, 0), (H - .020, 0, 0), (H - bev * .75, .0015, .35), (H - bev * .2, .005, .8), (H, bev, 1.0)):
        rings.append([(p.x + nr.x * (ins + o * ck), p.y + nr.y * (ins + o * ck), z - (o * .55 if .3 < ck < .9 else 0)) for p, nr, o in pts])
    V = [v for r in rings for v in r]
    fs = [[r * n + i, r * n + (i + 1) % n, (r + 1) * n + (i + 1) % n, (r + 1) * n + i] for r in range(len(rings) - 1) for i in range(n)]
    o = (len(rings) - 1) * n
    a = np.array(V[o:])
    V.append((4.49, 9.15, H + .0005))
    fs += [[o + i, o + (i + 1) % n, o + n] for i in range(n)]
    if np.cross(a, np.roll(a, -1, 0)).sum(0)[2] < 0:
        fs = [f[::-1] for f in fs]
    b.add(V, fs, M['granite'])
    st = b.done(coll=c)
    return st


def paving(c):
    """the wet slabs in front of the shop, jointed, with their kerb"""
    b = B('paving', 12)
    mats = [raw('walk', wet_walk)]
    b.box(2.84, 4.64, 7.2, 11.4, 0, W0 - .012, kit.concrete('#1c1a1e'), 0)
    rows = 6
    for j in range(rows):                                        # courses along the street, broken joints
        x0, x1 = 2.96 + (4.63 - 2.96) * j / rows, 2.96 + (4.63 - 2.96) * (j + 1) / rows
        y = 7.2 - (.21 if j % 2 else 0)
        while y < 11.4:
            a, e = max(7.2, y), min(11.4, y + .42)
            if e - a > .03:
                dz = b.r.uniform(-.0030, .0012)
                b.box(x0 + .003, x1 - .003, a + .003, e - .003, W0 - .05, W0 + dz, b.r.choice(mats), .005, .0015, 1)
            y += .42
    for i in range(5):
        b.box(2.80, 2.955, 7.2 + .84 * i + .003, 7.2 + .84 * (i + 1) - .003, -.02, W0 + .002, kit.concrete('#5c5866', wet=.4, splash=0, streaks=.2), .014, .002)
    return b.done(coll=c)


# =====================================================================================================================
# the room
# =====================================================================================================================
def room(c):
    b = B('room', 20)
    b.coll = c
    xi, xa, xb, y0, yd, ys = XF + .07, XA - .08, XB - .08, D0 + .08, D1 - .08, DS + .0
    R, W = b.r, M['iwall']
    # the floor: small square tiles; the ceiling: boards on dark joists
    b.box(xi - .02, XA - .02, y0 - .02, yd + .02, .02, FL - .010, M['conc'], 0)
    b.box(XA - .03, XB - .03, DS + .03, yd + .02, .02, FL - .010, M['conc'], 0)
    for i in range(11):
        for j in range(18):
            x, y = xi + i * .15, y0 + j * .15
            if x + .15 > (xa if y < ys + .06 else xb) + .10 or y > yd:
                continue
            b.box(x + .0015, x + .1485, y + .0015, min(y + .1485, yd), FL - .015, FL + R.uniform(-.001, .0005), kit.ceramic(('#7a3c28', '#5e3024')[(i + j) % 2], coat=.3, rough=.4, grime=.6), .0015)
    for i in range(22):
        y = y0 + (yd - y0) * i / 22
        b.box(xi - .02, xa if y < ys else xb, y + .001, y + (yd - y0) / 22 - .001, CEIL, CEIL + .018, M['woodd'], .002, .0005, 0)
    for y in (8.30, 8.85, 9.45, 9.98):
        b.box(xi - .02, xa if y < ys else xb, y - .030, y + .030, CEIL - .085, CEIL + .002, M['woodd'], .004, .001, 0)

    def lining(x0, x1, m, z0=FL, z1=CEIL, holes=(), up=True):
        """upright boards inside, a rail and a darker dado"""
        if up:
            for p, q, za, zb in [(a_, b_, za, zb) for (a_, b_), za, zb in kit._cells(x1 - x0, z1 - 1.16, [(h[0] - (x0 + x1) / 2, h[1] - 1.16, h[2] - (x0 + x1) / 2, h[3] - 1.16) for h in holes])]:
                b.box(p + (x0 + x1) / 2, q + (x0 + x1) / 2, -.004, .03, za + 1.16, zb + 1.16, M['iwall2'], 0, m=m, tone=.5)
            for p, q in kit._spans(x0, x1, [(h[0], h[2]) for h in holes if h[1] < 1.1]):
                b.box(p, q, -.022, .0, 1.135, 1.168, M['woodd'], .004, 0, 0, m=m)
            z1 = 1.15
        n = max(1, round((x1 - x0) / .095))
        for i in range(n):
            a, e = x0 + (x1 - x0) * i / n, x0 + (x1 - x0) * (i + 1) / n
            tn = R.random()
            for za, zb in kit._spans(z0, z1, [(h[1], h[3]) for h in holes if h[0] < e - .01 and h[2] > a + .01]):
                b.box(a + .0008, e - .0008, -.010 - R.uniform(0, .0015), .03, za, zb, W, .002, .0004, 2, m=m, tone=tn)
    far = T((0, yd, 0))
    near = T((0, y0, 0)) @ Rz(180)
    lining(xi - .02, xb + .01, far, up=False)
    lining(-xa - .01, -xi + .02, near)
    ra = T((xa, 0, 0)) @ Rz(-90)                                  # faces -X, u = -D
    rb = T((xb, 0, 0)) @ Rz(-90)
    lining(-ys - .07, -y0, ra, holes=[(-8.86, 1.22, -8.22, 1.94)])
    lining(-yd, -ys, rb, holes=[(-10.13, FL, -9.39, 2.16)])
    lining(xa, xb, T((xa + xb, ys + .08, 0)) @ Rz(180))
    lining(y0 - .02, 8.40, T((xi, 0, 0)) @ Rz(90))                # the street wall's inside
    lining(9.80, yd, T((xi, 0, 0)) @ Rz(90))
    for z in (1.02,):
        b.box(xi, xb, yd - .026, yd - .008, z, z + .03, M['woodd'], .003, 0, 0)

    # ---- the far wall, which the painting sees: a narrow dresser, a shelf with pots, a rail of pans, three shelves over it
    bx1 = 5.34
    b.box(xi, bx1, yd - .15, yd - .01, FL, 1.055, M['cfr'], .004)
    for i in range(3):
        a = xi + .03 + i * (bx1 - xi - .03) / 3
        b.box(a, a + .185, yd - .160, yd - .148, FL + .08, .80, M['wood'], .004)
        b.box(a, a + .185, yd - .160, yd - .148, .825, 1.03, M['wood'], .004)
        b.lathe([(.008, 0), (.011, .006), (.009, .012), (0, .014)], M['brass'], 12, m=T((a + .092, yd - .160, .925)) @ Rx(90))
    b.box(xi, bx1 + .01, yd - .165, yd - .01, 1.055, 1.080, M['ctop'], .004, 0, 0)
    for x in (xi + .02, 5.02, 5.70):
        b.box(x, x + .018, yd - .13, yd - .01, 1.08, 1.172, M['woodd'], .002)
    shelf(b, xi + .01, 5.74, yd - .008, 1.190, .130, ('shoyu', 'jar', 'shoyu', 'bowlsr', 'canister', 'shoyu', 'jar', 'shoyu', 'jar', 'sticks', 'shoyu', 'jar', 'canister', 'shoyu', 'bowlsr', 'jar', 'shoyu'), 1.12, brackets=False)
    shelf(b, xi + .01, 5.74, yd - .008, 1.362, .145, ('pot', 'teapot', 'jar', 'pot', 'shoyu', 'pot', 'canister', 'pot', 'jar', 'cups', 'pot'), .92)
    rail = 1.700
    b.tube([(xi + .02, yd - .060, rail), (5.73, yd - .060, rail)], .006, M['brass'], 10)
    for x in (xi + .05, 5.18, 5.64):
        b.tube([(x, yd - .01, rail), (x, yd - .060, rail)], .005, M['brass'], 8)
    hung = [(4.750, .050, 'cop'), (4.820, .032, 'brass'), (4.880, .060, 'black'), (4.955, .036, 'cop'), (5.010, .052, 'cop'), (5.085, .068, 'black'), (5.150, .034, 'brass'), (5.205, .058, 'cop'),
            (5.275, .040, 'black'), (5.335, .066, 'cop'), (5.400, .036, 'inox'), (5.455, .056, 'cop'), (5.525, .046, 'black'), (5.585, .060, 'cop'), (5.655, .038, 'brass'), (5.700, .050, 'black')]
    for i, (x, r, mt) in enumerate(hung):
        pan(b, x, yd - .060 - .010 * (i % 2), rail - .012, r, M[mt], .058 + .016 * (i % 3), lid=i % 3 == 1)
    for i, x in enumerate((4.81, 4.90, 4.995, 5.09, 5.195, 5.29, 5.38, 5.475, 5.57, 5.65)):
        ladle(b, x, yd - .058, rail - .006, .15 + .03 * (i % 3), .020 + .004 * (i % 2), ('inox', 'cop', 'brass')[i % 3], i % 3 == 2)
    shelf(b, xi + .01, 5.68, yd - .008, 1.850, .150, ('sake', 'jar', 'sake', 'bowls', 'tin', 'daruma', 'cat', 'jug', 'box', 'shoyu'), .95)
    shelf(b, xi + .01, 5.68, yd - .008, 2.135, .150, ('tin', 'bowlsr', 'jar', 'jar', 'plates', 'canister', 'box', 'teapot', 'plant', 'tin'), .95)
    for i, s in enumerate(('味噌', '塩', '醤油', '餃子', '麦酒', '替玉', '焼飯', '煮玉子')):
        strip(b, xi + .09 + i * .118, 2.79, s, yd - .016, .255, .078, ('#ecd3a0', '#e6c58c', '#f0dcb4')[i % 3], tilt=R.uniform(-2, 2))
    for x_, w_, cc in ((5.60, .17, '#5d7478'), (5.455, .07, '#6a4438')):                       # the cook's cloths, over the shelf's edge
        b.sheet(lambda a, v, x_=x_, w_=w_: (x_ + (a - .5) * w_ + .004 * np.sin(v * 5), yd - .166 - .006 * np.sin(a * 14) * v, 1.372 - v * (.22 if w_ > .1 else .15)), 20, 10, kit.fabric(cc, thin=0, grime=.5), .003)
    # a long paper lamp over the counter: what glows yellow through the noren's slit (column 1197)
    q = T((5.18, 10.0, 1.755))                                        # its paper on thin hoops which hardly show, as seen close by
    h2, r0, pm_ = .150, .050, kit.washi('#ffa836', 1.0, (.10, .40), .75)
    rad = lambda t_: r0 * (1 - .40 * abs(t_) ** 3.0)
    b.lathe([(rad(t_) * (1 - .050 * (1 - abs(math.sin(math.pi * 5.5 * (t_ + 1)))) ** 2), t_ * h2) for t_ in np.linspace(-1, 1, 67)], pm_, 36, m=q, sharp=80, tone=.75)
    for s_ in (-1, 1):
        b.lathe([(r0 * .36, s_ * h2 - .004), (r0 * .64, s_ * h2 - .004), (r0 * .66, s_ * h2 + .004), (r0 * .64, s_ * h2 + .014), (r0 * .36, s_ * h2 + .014)], M['black'], 28, m=q)
    b.tube([(0, 0, h2 + .01), (0, 0, CEIL - 1.755)], .0028, M['cord'], 6, m=q)
    b.text('らーめん', .044, kit.fabric('#4a1408', thin=0, grime=0), (0, 0, 0), .001, 0, .0018, vertical=True, m=q, warp=lambda v: np.stack([(r0 * (1 - .40 * np.abs(np.clip(v[:, 2] / h2, -1, 1)) ** 3.0) + .0016) * np.sin(v[:, 0] / r0), -(r0 * (1 - .40 * np.abs(np.clip(v[:, 2] / h2, -1, 1)) ** 3.0) + .0016) * np.cos(v[:, 0] / r0), v[:, 2]], 1))
    b.light(tuple(q @ Vector((0, 0, -.21))), .6, (1, .62, .30), .005)
    # a thin warm lamp under the lowest high shelf washes the pans
    b.box(xi + .05, 5.62, yd - .148, yd - .132, 1.822, 1.831, kit.emissive('#ffcf8a', 1.0), .002)
    b.light((5.14, yd - .17, 1.80), 4.6, (1, .68, .44), (.95, .03), 'AREA', to=(0, .55, -1))

    for i in range(11):                                                               # a braid of onions, a bunch of peppers by the tiles
        b.lathe([(0, -.021), (.015, -.014), (.021, 0), (.014, .014), (.005, .024), (0, .030)], kit.ceramic(('#8a4a24', '#a0602e', '#74341e')[i % 3], coat=.3, rough=.4), 12, m=T((5.752 + .018 * (-1) ** i, yd - .050, 1.66 - i * .027)) @ Ry(30 * (-1) ** i))
    for i in range(9):
        b.tube(kit.smooth_path([(5.668 + .006 * (i % 3), yd - .07, 1.45), (5.655 + .010 * (i % 4), yd - .085, 1.42 - .008 * i), (5.650 + .013 * (i % 4), yd - .08, 1.385 - .008 * i)], 3), [.004, .006, .006, .005, .004, .003, .001], kit.ceramic('#8f1e14', coat=.8), 6)
    for i in range(58):
        x_, z_ = 4.72 + .0175 * i + R.uniform(-.008, .008), R.uniform(1.400, 1.665)
        y_, r_ = yd - .016 - R.uniform(0, .018), R.uniform(.016, .034)
        hu = R.choice(('#8a3a30', '#a8642e', '#5a2838', '#c08a44', '#74343c', '#93503a', '#3c2430'))
        k_ = i % 4
        m_ = T((x_, y_, z_))
        if k_ == 0:                                              # a lid on its nail
            b.lathe([(r_, 0), (r_ * 1.02, .003), (r_ * .7, .009), (r_ * .18, .011), (r_ * .2, .018), (0, .019)], kit.ceramic(hu, coat=.5, rough=.35), 20, m=m_ @ Rx(90))
        elif k_ == 1:                                            # a woven basket
            b.lathe([(r_ * 1.1, 0), (r_ * 1.15, .006), (r_ * .8, .018), (0, .021)], kit.fabric(hu, thin=0), 18, m=m_ @ Rx(90), rib=lambda a, h: 1 + .05 * math.cos(a * 9))
        elif k_ == 2:                                            # a bundle: garlic, herbs
            for j in range(5):
                b.lathe([(0, -.009), (.008, -.004), (.009, .002), (.003, .011), (0, .014)], kit.ceramic(hu, coat=.1, rough=.6), 9, m=m_ @ T((R.uniform(-.012, .012), -.006, -.010 * j)))
        else:                                                    # a small cup, a tin measure
            b.lathe([(r_ * .7, -.018), (r_ * .8, .016), (r_ * .7, .016), (r_ * .6, -.014), (0, -.014)], kit.ceramic(hu), 14, m=m_ @ T((0, -.016, 0)))
    for i in range(11):                                          # before the jars, a row of little dishes and pots
        x_, r_ = 4.74 + i * .088 + R.uniform(-.01, .01), R.uniform(.016, .026)
        hu = R.choice(('#a8402c', '#c89a5a', '#5a2c3a', '#8a4a30', '#d8c8a8'))
        for j in range(R.randint(1, 3)):
            b.lathe([(0, .001), (r_ * .5, 0), (r_ * .9, .010), (r_, .020), (r_ * .93, .020), (r_ * .4, .006), (0, .006)], kit.ceramic(hu), 16, m=T((x_, yd - .118, 1.190 + j * .008)))
    b.box(4.80, 5.62, yd - .140, yd - .128, 1.334, 1.341, kit.emissive('#ffcf8a', .8), .002)                 # a second thin lamp, under the shelf
    b.light((5.20, yd - .150, 1.325), 1.5, (1, .60, .34), (.85, .02), 'AREA', to=(0, .8, -1))
    # ---- the counter: framed panels, a thick polished top, a shelf for the bowls, its foot rail
    x0, x1, yf = xi, 5.74, CF + .035
    b.box(x0, x1, yf + .012, CB - .03, FL, CT - .04, M['woodd'], 0)
    b.box(x0, x1 + .02, CF, CB, CT - .038, CT, M['ctop'], .008, .0008, 0)
    b.box(x0, x1, yf - .004, yf + .014, CT - .085, CT - .038, M['cfr'], .003, 0, 0)
    b.box(x0, x1, yf - .006, yf + .014, FL, FL + .11, M['woodd'], .003, 0, 0)
    n = 8
    for i in range(n + 1):
        x = x0 + (x1 - x0) * i / n
        b.box(max(x0, x - .016), min(x1, x + .016), yf - .004, yf + .014, FL + .10, CT - .08, M['cfr'], .003, 0, 2)
    for i in range(n):
        x = x0 + (x1 - x0) * i / n
        b.box(x + .012, x + (x1 - x0) / n - .012, yf + .004, yf + .014, FL + .10, CT - .08, M['cpan'], .001, 0, 2)
        b.box(x + .026, x + (x1 - x0) / n - .026, yf - .001, yf + .010, FL + .15, CT - .094, M['cpan'], .004, .0005, 2)
    b.box(x1 - .012, x1 + .012, yf, CB - .03, FL, CT - .038, M['cpan'], .003)
    b.tube([(x0, yf - .085, .385), (x1, yf - .085, .385)], .011, M['brass'], 12)
    for x in (x0 + .06, (x0 + x1) / 2, x1 - .06):
        b.tube([(x, yf, .385), (x, yf - .085, .385)], .007, M['brass'], 8)
    b.box(x0, x1, CB - .050, CB - .02, CT, CT + .030, M['cfr'], .004, 0, 0)
    # on it: the stacked white bowls (column 1168), a dish of gyoza by the customer's left hand, and the rest of a service
    for x, n_, r_ in ((4.772, 6, .049),):
        for i in range(n_):
            b.lathe([(0, .001), (r_ * .50, 0), (r_ * .52, .003), (r_ * .80, .005), (r_, .0085), (r_, .0112), (r_ * .8, .008), (0, .006)], kit.ceramic('#fff6e6', grime=0), 30, m=T((x + R.uniform(-.001, .001), 9.79, CT + i * .0158)))
    b.light((4.80, 9.66, CT + .20), .9, (1, .86, .66), .02)
    b.box(4.900, 5.000, 9.755, 9.875, CT, CT + .010, M['woodd'], .003)
    for i in range(5):
        b.lathe([(0, 0), (.013, .001), (.016, .009), (.009, .018), (0, .019)], kit.ceramic('#d98a3c', coat=.5), 12, m=T((4.913 + .018 * i, 9.80 + .03 * (i % 2), CT + .010)) @ Matrix.Diagonal((.7, 1.5, 1, 1)))
    b.lathe([(0, 0), (.020, 0), (.040, .018), (.043, .020), (.040, .021), (0, .010)], M['red'], 26, m=T((5.125, 9.80, CT)))
    b.lathe([(0, .012), (.030, .014)][::-1], kit.ceramic('#d98a3c'), 20, m=T((5.125, 9.80, CT + .002)))
    for i, kd in enumerate(('shoyu', 'sticks', 'shoyu', 'cups')):
        things(b, kd, 5.20 + i * .062, 9.90 + .02 * (i % 2), CT, .85)
    for x in (5.42, 5.62):                                                     # two bowls waiting, full
        b.lathe([(0, .002), (.030, 0), (.033, .008), (.062, .030), (.074, .062), (.071, .063), (.060, .034), (0, .02)], M['red'], 32, m=T((x, 9.83, CT)))
        b.lathe([(.068, .052), (0, .052)], kit.ceramic('#a5622a', coat=1), 28, m=T((x, 9.83, CT)))
        nd_ = kit.plastic('#e2bd6c', grime=.1, coat=.5)
        for k in range(46):                                                   # the noodles folded over, and what lies on them
            a, q = R.uniform(0, 6.28), R.uniform(0, .034)
            p = Vector((x + q * math.cos(a) - .012, 9.83 + q * math.sin(a), CT + .0525 + .006 * (1 - q / .034)))
            d = Vector((math.cos(a * .35 + .6), math.sin(a * .35 + .6), 0)) * R.uniform(.014, .026)
            b.tube(kit.smooth_path([p - d, p + Vector((d.y, -d.x, .004)) * R.uniform(-.4, .4), p + d], 3), .0013, nd_, 5)
        for dx_, dy_ in ((-.030, -.030), (-.008, -.042)):                       # an egg in two halves
            b.lathe([(0, 0), (.013, .001), (.0155, .005), (.0150, .0075), (0, .0085)], kit.ceramic('#f1e4cf', grime=0), 18, m=T((x + dx_, 9.83 + dy_, CT + .053)) @ Rx(10) @ Matrix.Diagonal((1, 1.25, 1, 1)))
            b.lathe([(.0082, .0082), (.0070, .0105), (0, .0112)], kit.ceramic('#e08a26', grime=0, coat=1), 14, m=T((x + dx_, 9.83 + dy_, CT + .053)) @ Rx(10))
        for j in range(2):                                                      # roast pork, its fat rim
            m_ = T((x + .030, 9.812 + j * .020, CT + .054 + .003 * j)) @ Rx(12) @ Ry(-8)
            b.lathe([(0, 0), (.021, 0), (.022, .002), (.021, .004)], kit.ceramic('#e0b48c', grime=0), 20, m=m_)
            b.lathe([(.0185, .0041), (.010, .0047), (0, .0044)], kit.ceramic('#a86a48', grime=0, vary=.3), 20, m=m_)
        for k in range(16):                                                     # spring onion, spots of oil
            a, q = R.uniform(0, 6.28), R.uniform(0, .040)
            b.lathe([(.0022, 0), (.0034, 0), (.0034, .0022), (.0022, .0022)], kit.plastic(('#7fae4a', '#a8c46a')[k % 2]), 8, m=T((x + q * math.cos(a), 9.845 + q * math.sin(a), CT + .058)) @ Rx(R.uniform(-40, 40)))
        for k in range(12):
            a, q = R.uniform(0, 6.28), R.uniform(.044, .062)
            b.lathe([(R.uniform(.0015, .004), .0003), (0, .0005)], kit.ceramic('#d89a3c', coat=1, grime=0), 10, m=T((x + q * math.cos(a), 9.83 + q * math.sin(a), CT + .052)))
        b.sheet(lambda u, v, x=x: (x + .034 + (u - .5) * .032, 9.872 + .002 * np.sin(u * 5), CT + .046 + v * .038), 3, 2, kit.plastic('#141d14'), .0008)
    # ---- three stools
    for x in (STOOL[0], 5.27, 5.66):
        q = T((x, STOOL[1], 0))
        h = STOOL[2]
        b.lathe([(0, h - .045), (.150, h - .045), (.160, h - .036), (.160, h - .020)], M['inox'], 34, m=q)
        b.lathe([(.157, h - .022), (.164, h - .012), (.155, h - .003), (.11, h + .002), (0, h)], kit.plastic('#9a281e', coat=.4, grime=.4), 34, m=q, sharp=60)
        b.cyl((0, 0, FL + .02), .020, h - .045 - FL - .02, M['inox'], m=q, seg=18)
        b.lathe([(.145, FL), (.145, FL + .006), (.05, FL + .020), (.022, FL + .032)], M['inox'], 32, m=q)
        b.tube([(.105 * math.cos(t), .105 * math.sin(t), .42) for t in np.linspace(0, 6.283, 33)[:-1]], .007, M['inox'], 8, closed=True, m=q)
        for t in (0, 2.09, 4.19):
            b.tube([(.018 * math.cos(t), .018 * math.sin(t), .42), (.105 * math.cos(t), .105 * math.sin(t), .42)], .005, M['inox'], 6, m=q)

    # ---- the cook's corner: the range, two stock pots, a wok, the hood and its duct
    kx0, kx1, ky0 = 5.80, xb - .01, 10.17
    for i in range(7):                                                            # a tiled splash
        for j in range(12):
            a, e = 5.70 + i * .0715, .95 + j * .0715
            b.box(a + .0008, a + .0707, yd - .018, yd - .008, e + .0008, e + .0707, kit.ceramic(R.choice(('#5a3236', '#64393a', '#4e2b30')), grime=.7), .0015)
    b.box(kx0, kx1, ky0, yd - .02, FL + .08, .93, M['inox'], .006)
    b.box(kx0 - .006, kx1, ky0 - .02, yd - .02, .93, .955, M['inox'], .004)
    b.box(kx0 + .03, kx1 - .03, ky0 - .012, ky0 + .01, .36, .78, M['inox'], .006)
    b.tube(kit.bend_path([(kx0 + .05, ky0 - .012, .50), (kx0 + .05, ky0 - .045, .50), (kx1 - .05, ky0 - .045, .50), (kx1 - .05, ky0 - .012, .72)], .012, 4), .006, M['steel'], 8)
    for i in range(4):
        b.lathe([(.016, 0), (.016, .010), (.010, .020), (0, .021)], M['black'], 16, m=T((kx0 + .07 + i * .08, ky0 - .02, .855)) @ Rx(90))
    for x, y, r_, h in ((5.915, 10.40, .095, .27), (6.095, 10.42, .078, .23)):
        q = T((x, y, .975))
        b.lathe([(0, 0), (r_ * .97, 0), (r_, .006), (r_, h), (r_ * 1.05, h + .002), (r_ * 1.05, h + .008), (r_ * .96, h + .008), (r_ * .95, h - .03), (0, h - .03)], M['inox'], 36, m=q)
        b.lathe([(r_ * .95, h - .026), (0, h - .024)], kit.ceramic('#c98d4e', coat=1), 28, m=q)
        for s in (-1, 1):
            b.tube(kit.bend_path([(s * r_, -.03, h * .72), (s * (r_ + .028), -.03, h * .72), (s * (r_ + .028), .03, h * .72), (s * r_, .03, h * .72)], .01, 4), .005, M['steel'], 8, m=q)
        b.tube([(r_ * .3, 0, .08), (r_ * .75, -.02, h + .15)], .005, M['inox'], 8, m=q)
        for t in range(4):
            b.box(-r_ * .9, r_ * .9, -.004, .004, -.020, 0, M['black'], .001, m=q @ Rz(45 * t))
    b.lathe([(0, 0), (.045, .004), (.085, .030), (.105, .062), (.102, .063), (.08, .034), (0, .01)], M['black'], 30, m=T((5.915, 10.245, .955)))
    b.tube([(5.89, 10.16, 1.01), (5.855, 10.07, 1.035)], .009, M['woodd'], 10)
    # the hood: a folded steel cone, its lip, its filters, the duct to the roof
    hx0, hx1, hy0, hz = 5.745, xb - .004, 10.10, 1.93
    V = [(hx0, hy0, hz), (hx1, hy0, hz), (hx1, yd - .01, hz), (hx0, yd - .01, hz), (5.88, 10.30, 2.36), (6.10, 10.30, 2.36), (6.10, yd - .01, 2.36), (5.88, yd - .01, 2.36)]
    b.add(V, [[0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]], M['hood'])
    for a_, b_ in ((0, 4), (1, 5)):
        b.tube([V[a_], V[b_]], .006, M['hood'], 8)
    for i in range(7):
        t_ = (i + .5) / 7
        b.lathe([(.005, 0), (.004, .003), (0, .004)], M['steel'], 8, m=T((hx0 + .02 + (hx1 - hx0 - .04) * t_, hy0 - .004, hz - .02)) @ Rx(90))
    b.box(hx0 - .008, hx1, hy0 - .010, hy0 + .006, hz - .052, hz - .040, kit.surface('grease2', (.05, .030, .014), grain='blotch', rough=.18, wear=0, grime=0, streaks=0, splash=0), .003)
    b.add([(hx0 + .03, hy0 + .04, hz + .008), (hx1 - .03, hy0 + .04, hz + .008), (hx1 - .03, yd - .03, hz + .008), (hx0 + .03, yd - .03, hz + .008)], [[3, 2, 1, 0]], M['black'])
    b.box(hx0 - .004, hx1, hy0 - .004, yd - .01, hz - .045, hz + .002, M['hood'], .003)
    b.cyl((5.99, 10.43, 2.35), .095, CEIL - 2.35, M['zinc'], seg=28)
    gr_ = B('grease', 22)
    gm_ = raw('soot_run', fading((.020, .011, .007), .72, 22.0))
    gr_.sheet(lambda a, v: (5.70 + .50 * a, yd - .0196 + 0 * a, 1.90 - .80 * v), 1, 1, gm_, 0)
    gr_.sheet(lambda a, v: (xb - .0125 + 0 * a, yd - .02 - .48 * a, 1.92 - .78 * v), 1, 1, gm_, 0)
    gr_.sheet(lambda a, v: (xi + .05 + 1.02 * a, yd - .0125 + 0 * a, 2.79 - .32 * v), 1, 1, raw('smoke', fading((.030, .017, .012), .5, 9.0)), 0)
    go_ = gr_.done(coll=c)
    go_.visible_shadow = False
    b.light((5.97, 10.33, 1.88), 4.5, (.80, .90, 1.0), (.25, .15), 'AREA', to=(0, 0, -1))
    st_ = B('steam', 21)
    for x_, y_, a_ in ((5.915, 10.40, 20), (5.915, 10.38, 75), (6.095, 10.42, -30), (6.095, 10.40, 40)):
        st_.sheet(lambda u, v, a_=a_: ((u - .5) * (.17 + .10 * v) + .02 * np.sin(v * 6 + a_), .02 * np.sin(v * 5 + u * 3), v * .62), 8, 14, raw('steam', steam), 0, m=T((x_, y_, 1.24)) @ Rz(a_))
    so_ = st_.done(coll=c)
    so_.visible_shadow = False
    # a cutting board, a knife, a caddy on the short worktop behind the counter
    b.box(5.36, 5.66, CB - .018, CB + .012, .92, .95, M['inox'], .003)
    # ---- the strip by the street: a glass-doored fridge, a magazine rack, hooks, a calendar, a clock, the window
    q = T((4.985, y0 + .012, FL)) @ Rz(180)
    b.box(-.215, .215, -.33, -.01, .04, 1.52, kit.enamel('#8f2a20', grime=.4), .012, m=q)
    b.box(-.185, .185, -.338, -.322, .14, 1.28, M['black'], .004, m=q)
    b.box(-.165, .165, -.325, -.05, .17, 1.25, kit.emissive('#c8d8d0', .32), .002, m=q)
    b.box(-.18, .18, -.345, -.330, 1.31, 1.48, kit.emissive('#f0c070', .7), .003, m=q)
    b.text('麦酒', .10, M['red'], (0, -.3455, 1.395), .002, 0, .002, m=q)
    for j in range(4):
        z = .20 + j * .27
        b.box(-.16, .16, -.336, -.328, z - .008, z, M['inox'], .001, m=q)
        for i in range(6):
            b.lathe([(0, 0), (.021, 0), (.022, .004), (.022, .11), (.009, .155), (.009, .19), (0, .192)], kit._bottle_glass(('#3b6a3a', '#7a3a18', '#c88a2a')[(i // 2 + j) % 3]), 14, m=q @ T((-.135 + i * .054, -.345, z)))
    b.tube(kit.bend_path([(.172, -.335, .85), (.172, -.365, .85), (.172, -.365, .55), (.172, -.335, .55)], .01, 4), .006, M['inox'], 8, m=q)
    w = ra @ T((0, -.012, 0))
    for i in range(4):
        b.box(-9.24, -8.94, -.110, -.101, .775 + i * .047, .806 + i * .047, M['wood'], .003, .0006, 0, m=w)
    for u in (-9.24, -8.95):
        b.box(u, u + .012, -.112, -.0, .74, .97, M['wood'], .003, 0, 2, m=w)
    b.box(-9.24, -8.94, -.11, -.0, .74, .76, M['wood'], .003, m=w)
    x_ = -9.228
    for i in range(12):                                                                       # old weeklies, leaning on each other
        t_, h_, d_ = R.uniform(.010, .030), R.uniform(.15, .235), R.uniform(.060, .078)
        cc = ('#8a3a2a', '#2f4a58', '#b8954a', '#d8c8a4', '#5a2c3c', '#46583e', '#c9b48c')[i * 3 % 7]
        if x_ + t_ > -8.955:
            break
        m_ = w @ T((x_, -.012, .762)) @ Ry(R.uniform(-3, 6))
        b.box(0, t_, -d_, 0, 0, h_, kit.cardboard(cc, wear=.9, grime=.5), .0015, .0015, 2, m=m_)
        b.box(.0015, t_ - .0015, -d_ + .002, -.004, h_ - .001, h_ + .0006, kit.cardboard('#d9cba8'), 0, m=m_)
        b.box(t_ * .15, t_ * .85, -d_ - .0008, -d_ + .001, h_ * .62, h_ * .86, kit.cardboard('#e2d3ae'), 0, m=m_)
        b.box(t_ * .3, t_ * .7, -d_ - .0014, -d_, h_ * .66, h_ * .82, M['ink'], 0, m=m_)
        x_ += t_ + .002
    for u in (-8.16, -8.08, -8.00):
        b.tube(kit.smooth_path([(u, 0, 1.68), (u, -.035, 1.66), (u, -.04, 1.63), (u, -.05, 1.66)], 4), .005, M['brass'], 8, m=w)
    b.box(-8.17, -7.96, -.008, -.002, 1.90, 2.26, kit.cardboard('#e9d8b2'), .001, m=w)
    b.box(-8.165, -7.965, -.0095, -.006, 2.10, 2.255, kit.cardboard('#b5482c', vary=.4), .0005, m=w)
    b.lathe([(.040, 0), (.040, .001), (0, .0015)], kit.cardboard('#f0c070'), 24, m=w @ T((-8.03, -.0095, 2.20)) @ Rx(90))
    for n in range(31):                                                # its month
        i, j = (n + 2) % 7, 3 - (n + 2) // 7
        b.text(str(n + 1), .017, M['ink'] if i else M['red'], (-8.150 + i * .0285, -.0082, 1.935 + .033 * j + .008), .0005, 0, .0003, m=w)
    for i, t_ in enumerate(('らーめん', '味噌', '餃子', '焼飯', '叉焼麺')):                                       # the bill of fare, and a framed bowl
        strip(b, -9.20 + i * .112, 1.90, t_, 0, .40, .092, ('#ecd3a0', '#e2bf84', '#f0dcb4')[i % 3], m=w, tilt=R.uniform(-1.5, 1.5))
    b.box(-9.20, -8.86, -.018, 0, 1.17, 1.475, M['woodd'], .004, m=w)
    b.box(-9.185, -8.875, -.0205, -.01, 1.185, 1.46, kit.painted_wood('#1d2622', under='#8a6a48', flakes=.25, grime=.5, streaks=0), .001, m=w)
    chalk = kit.fabric('#d9cdb0', thin=0, grime=.5, vary=.3)
    for i, (t_, n_) in enumerate((('中華そば', '五百'), ('味噌', '六百'), ('叉焼麺', '八百'), ('餃子', '三百'), ('麦酒', '四百'))):
        x_ = -8.905 - i * .062
        b.text(t_, .034, chalk, (x_, -.0212, 1.378), .0006, 0, .0006, vertical=True, m=w)
        b.text(n_, .026, chalk, (x_, -.0212, 1.222), .0006, 0, .0004, vertical=True, m=w)
    for u_, cc, l_ in ((-8.12, '#3a4450', .62), (-8.02, '#6a4a34', .50)):                                          # coats on the hooks
        b.sheet(lambda a, v, u_=u_, l_=l_: (u_ + (a - .5) * (.07 + .17 * v ** .6), -.045 - .020 * np.cos(a * 15) * (.3 + v) - .02 * v, 1.66 - l_ * v), 30, 14, kit.fabric(cc, thin=0), .006, m=w)
    b.lathe([(.105, 0), (.110, .006), (.110, .022), (.100, .028), (.098, .020)], M['woodd'], 32, m=w @ T((-9.05, 0, 2.16)) @ Rx(90))
    b.lathe([(.100, .012), (0, .012)], kit.cardboard('#efe2c4'), 30, m=w @ T((-9.05, 0, 2.16)) @ Rx(90))
    for a, l in ((40, .055), (-70, .080)):
        b.box(-.004, .004, -.018, -.015, -.01, l, M['black'], .001, m=w @ T((-9.05, 0, 2.16)) @ Ry(a))
    for i, s in enumerate(('冷し中華', '大盛無料')):
        strip(b, -8.55 + i * .17, 2.66, s, 0, .36, .088, '#ecd3a0', m=w)
    # a wooden stool with the day's paper, umbrellas in a pail, a beer crate, a small lamp with a tin shade
    q = T((5.085, 8.86, FL)) @ Rz(12)
    b.lathe([(0, .392), (.118, .392), (.126, .400), (.126, .418), (.118, .426), (0, .424)], M['ctop'], 30, m=q)
    for i in range(4):
        a = .785 + i * 1.571
        b.tube([(.080 * math.cos(a), .080 * math.sin(a), .392), (.118 * math.cos(a), .118 * math.sin(a), 0)], [.011, .013], M['wood'], 10, m=q)
        a2 = a + 1.571
        b.tube([(.104 * math.cos(a), .104 * math.sin(a), .15 + .05 * (i % 2)), (.104 * math.cos(a2), .104 * math.sin(a2), .15 + .05 * (i % 2))], .007, M['wood'], 8, m=q)
    b.box(-.085, .085, -.060, .060, .425, .434, kit.cardboard('#cfc6b2', grime=.3), .002, .002, m=q @ Rz(20))
    b.box(-.075, .010, -.050, .050, .434, .4348, kit.cardboard('#8b857a'), 0, m=q @ Rz(20))
    q = T((5.145, 9.165, FL))
    b.lathe([(0, 0), (.060, 0), (.074, .27), (.078, .27), (.078, .282), (.068, .282), (.056, .012), (0, .012)], M['zinc'], 26, m=q)
    for dx, dy, cc, h in ((-.022, .010, '#a3281e', .74), (.018, -.016, '#26384c', .70), (.012, .026, '#c9a24a', .66)):
        m_ = q @ T((dx, dy, .01)) @ Rx(-dy * 260) @ Ry(dx * 260)
        b.lathe([(.003, 0), (.010, .04), (.020, .30), (.017, h - .14), (.008, h - .10)], kit.fabric(cc, thin=0), 12, m=m_, rib=lambda a, z: 1 + .16 * math.cos(a * 5))
        b.tube(kit.smooth_path([(0, 0, h - .12), (0, 0, h), (.012, 0, h + .030), (.034, 0, h + .026), (.038, 0, h)], 4), .0052, M['wood'], 8, m=m_)
    b.cyl((-9.02, -.006, 1.985), .024, .010, M['brass'], axis='Y', seg=18, m=w)
    b.tube(kit.smooth_path([(-9.02, -.004, 1.985), (-9.02, -.06, 2.02), (-9.02, -.115, 2.015), (-9.02, -.13, 1.985)], 5), .0045, M['brass'], 8, m=w)
    b.lathe([(.050, -.050), (.052, -.048), (.030, -.018), (.012, -.004), (0, 0)], kit.enamel('#2c4a40'), 26, m=w @ T((-9.02, -.13, 1.985)))
    b.lathe([(0, -.056), (.014, -.050), (.016, -.036), (.008, -.02)], kit.emissive('#ffdca6', 1.4), 14, m=w @ T((-9.02, -.13, 1.985)))
    b.light(tuple(w @ Vector((-9.02, -.13, 1.90))), 5.5, (1, .66, .38), .012)
    b.light(tuple(w @ Vector((-8.95, -.42, .62))), 2.4, (1, .62, .36), .12)
    bm_ = b.M.copy()
    b.M = b.M @ w
    shelf(b, -8.86, -8.22, -.002, 1.262, .085, ('jar', 'plant', 'daruma', 'shoyu', 'cups', 'cat', 'canister', 'plant', 'sticks', 'jar'), .82)
    b.M = bm_
    # its frosted pane, glowing with the yard's last light
    b.box(-8.86, -8.22, -.016, .0, 1.20, 1.235, M['woodd'], .003, m=w)
    b.box(-8.86, -8.22, -.016, .0, 1.925, 1.96, M['woodd'], .003, m=w)
    for u in (-8.86, -8.245):
        b.box(u, u + .025, -.016, .0, 1.20, 1.96, M['woodd'], .003, m=w)
    # the kitchen door seen from inside, a half curtain before it, an apron on its hook
    w = rb @ T((0, -.012, 0))
    b.box(-10.34, -9.26, .031, .036, FL - .01, 2.42, M['woodd'], 0, 0, 2, m=w)
    for i in range(5):
        b.box(-10.12 + i * .144 + .001, -9.976 + i * .144 - .001, .0, .03, FL, 2.15, kit.varnished_wood('#6e4630', streaks=0, splash=.3, grime=.6, vary=.18, scale=2.2, tone=.4), .004, 0, 2, m=w)
    b.box(-10.12, -9.40, -.008, .004, 1.02, 1.12, M['woodd'], .004, 0, 0, m=w)
    for u0, u1, z0, z1 in ((-10.18, -10.08, FL, 2.119), (-9.44, -9.34, FL, 2.119), (-10.20, -9.32, 2.12, 2.215)):
        b.box(u0, u1, -.012 if z0 < 1 else -.017, .03, z0, z1, M['woodd'], .004, m=w)
    b.tube([(-10.16, -.03, 2.10), (-9.36, -.03, 2.10)], .008, M['woodd'], 8, m=w)
    for i in range(2):
        b.sheet(lambda u, v, i=i: (-10.13 + i * .385 + .37 * u, -.03 + .016 * np.sin(u * 24 + i) * (.4 + .6 * (1 - v)), 1.45 + .65 * v), 40, 8, kit.fabric('#2f4560', thin=.3), .002, m=w)
    # ---- the lamps: the globe the painting shows (column 1179, row 602), another over the far stools, a shaded one by the fridge
    d = 9.985
    globe(b, (1179 - CX) * d / F, d, hrow(602, d), .0480, CEIL, 5)
    globe(b, 5.60, 9.93, 1.86, .060, CEIL, 40)
    globe(b, 4.96, 8.62, 2.20, .070, CEIL, 16)
    warm = (1, .70, .46)
    if WEB:                                                  # (its tubes are area lamps, which the format has not)
        b.light((5.10, 9.45, 2.55), 46, warm, .1)
    b.light((5.30, 9.78, 2.80), 40, warm, (.9, .25), 'AREA', to=(0, .12, -1))                      # a tube on the joist
    b.box(4.85, 5.75, 9.745, 9.775, 2.925, 2.955, kit.emissive('#ffdca0', 1.2), .004)
    b.light((4.96, 9.05, 1.75), 3.6, warm, (.40, .1), 'AREA', to=(0, .62, -.80), spread=62)                           # on the counter's front
    b.light((4.90, 9.02, 2.02), 7, warm, (.45, 1.0), 'AREA', to=(-1, 0, -.12))
    return b.done(coll=c)


# =====================================================================================================================
# the sides, the back, the yard, the roof
# =====================================================================================================================
def tired_metal():
    return kit.painted_metal('#77787a', grime=1.0, streaks=1.0, wear=1.0, wear_width=.006, wear_col=(.17, .065, .028), wear_metal=0, flakes=.25, vary=.2)


def shell(c):
    b = B('walls', 30)
    K = M['back']
    rl = (.52, 1.55, 2.60, 3.55)
    dw = (9.40, FL, 10.12, 2.14)                                  # the kitchen's door
    wn = (8.24, 1.24, 8.84, 1.92)                                 # the barred window
    base = b.M.copy()
    runs = [(Matrix.Translation((0, D0, 0)), XF, XA, []),          # towards the arcade
            (T((XA, 0, 0)) @ Rz(90), D0, DS, [(wn[0], wn[1], wn[2], wn[3])]),
            (T((0, DS, 0)), XA, XB, []),
            (T((XB, 0, 0)) @ Rz(90), DS, D1, [dw]),
            (T((0, D1, 0)) @ Rz(180), -XB, -XF, [])]
    K2 = [k_ for k_ in (kit.painted_wood(c_, under='#4a4a50', flakes=.3, wear=.5, grime=1.0, streaks=1.0, splash=1.0, tone=.6, vary=.34, bump=.9) for c_ in ('#33363b', '#2e3138', '#383b3f', '#3b393c', '#313439', '#383b3f', '#33363b', '#3e3836', '#3b3837'))]
    for m, u0, u1, h in runs:
        b.M = m
        planks(b, u0, u1, .47, TOP - .03, h, K2 if u0 < 0 else K, toward=-XF if u0 < 0 else None, rails=rl, thick=.08, lo=.11, hi=.15)
        for p, q in kit._spans(u0 - .012, u1 + .012, [(h_[0], h_[2]) for h_ in h if h_[1] < .4]):
            b.box(p, q, -.020, .08, W0 - .03, .46, M['conc'], .010, .002, 0)
            b.box(p, q, -.030, .0, .455, .475, M['coping'], .003, 0, 0)
    b.M = base
    for x, y in ((XA, D0), (XB, DS), (XB, D1), (XF, D1)):
        sx, sy = (-1 if x > 5 else 1), (-1 if y > 9.5 else 1)
        b.box(x - sx * .020, x + sx * .040, y - sy * .020, y + sy * .040, .47, TOP - .03, K[1], .006, .001, 2)
    b.done(coll=c)

    # ---- what hangs on them
    b = B('service', 31)
    sb = B('stains', 32)
    bk = T((XB, 0, 0)) @ Rz(90)                                    # u = D, facing +X
    ba = T((XA, 0, 0)) @ Rz(90)
    bs = T((0, DS, 0))
    # the barred, frosted window
    q = ba
    for z0, z1, u0, u1 in ((1.205, 1.245, 8.20, 8.88), (1.915, 1.955, 8.20, 8.88), (1.24, 1.92, 8.20, 8.245), (1.24, 1.92, 8.835, 8.88)):
        b.box(u0, u1, -.030, .07, z0, z1, M['coping'], .004, m=q)
    b.box(8.17, 8.91, -.075, .0, 1.185, 1.208, M['coping'], .004, m=q)
    b.box(8.53, 8.55, .006, .03, 1.24, 1.92, M['zinc'], .002, m=q)
    b.box(8.24, 8.84, .018, .024, 1.24, 1.92, raw('frost', frost), 0, m=q)
    for i in range(7):
        b.tube([(8.27 + i * .09, -.052, 1.19), (8.27 + i * .09, -.052, 1.97)], .006, M['iron'], 8, m=q)
    for z in (1.30, 1.58, 1.86):
        b.box(8.22, 8.86, -.060, -.045, z - .008, z + .008, M['iron'], .002, m=q)
    for u in (8.22, 8.86):
        for z in (1.30, 1.86):
            b.box(u - .008, u + .008, -.055, 0, z - .008, z + .008, M['iron'], .002, m=q)
    b.box(8.12, 8.96, -.24, .0, 2.03, 2.045, kit.corrugated_metal('#5a4a48'), .002, m=q @ T((0, 0, 2.03)) @ Rx(12) @ T((0, 0, -2.03)))
    for u in (8.18, 8.90):
        b.tube([(u, -.20, 1.985), (u, -.01, 1.90)], .006, M['iron'], 8, m=q)
    # the extractor of the range, its grease down the wall; gas pipe; vents
    q = bk @ T((10.40, 0, 2.62))
    b.box(-.17, .17, -.025, 0, -.17, .17, M['zinc'], .004, m=q)
    b.lathe([(.135, 0), (.140, .01), (.140, .06), (.125, .07)], M['zinc'], 30, m=q @ T((0, -.02, 0)) @ Rx(90))
    b.sheet(lambda u, v: (.145 * np.sin((u - .5) * np.pi * 1.1), -.045 - .16 * np.sin(v * np.pi / 2) * np.cos((u - .5) * np.pi * .9), .145 * np.cos((u - .5) * np.pi * 1.1) * (1 - .25 * v) - .05 * v), 22, 8, M['zinc'], .002, m=q)
    for i in range(5):
        b.box(-.11, .11, -.066, -.062, -.10 + i * .042, -.076 + i * .042, M['steel'], .001, m=q @ T((0, 0, 0)))
    grease = kit.surface('grease', (.012, .009, .008), grain='blotch', rough=.35, wear=0, grime=0, streaks=0, splash=0)
    for i in range(5):
        x, l = -.10 + i * .045 + b.r.uniform(-.01, .01), b.r.uniform(.18, .6)
        b.sheet(lambda u, v, x=x, l=l: (x + (u - .5) * .022 * (1 - v * .75) + .003 * np.sin(v * 9), -.0115 + 0 * u, -.17 - v * l), 2, 8, grease, 0, m=q)
    # the gas: two bottles in the yard, chained, their regulator, the yellow pipe into the kitchen
    for i, x in enumerate((5.56, 5.83)):
        g = kit.painted_metal(('#747a7e', '#80857f')[i], streaks=1.0, grime=1.0, splash=1.0, wear=1.0, wear_width=.012, flakes=.22, vary=.35, wear_col=(.17, .07, .03), wear_metal=0)
        q = T((x, DS - .185, W0))
        b.lathe([(.100, 0), (.104, .004), (.104, .07), (.100, .074), (.118, .080), (.122, .10), (.122, .78), (.112, .84), (.080, .885), (.040, .90), (.036, .93), (0, .93)], g, 34, m=q)
        b.lathe([(.064, .89), (.066, .892), (.066, 1.01), (.060, 1.012), (.060, .892)], g, 26, m=q, arc=(0, 300))
        rr = kit.rusty_metal('#5a4438', grime=1, flakes=1)
        for z_, r_ in ((.001, .1055), (.074, .1195), (.776, .1235)):                 # rust where it stands and at its welds
            b.lathe([(r_ - .0015, 0), (r_, .002), (r_, .009), (r_ - .0015, .011)], rr, 34, m=q @ T((0, 0, z_)))
        b.cyl((0, 0, .92), .014, .05, M['brass'], m=q, seg=12)
        b.lathe([(.026, .972), (.026, .986), (0, .988)], kit.painted_metal('#3c6a4a'), 14, m=q)
        b.lathe([(.1225, .50), (.1235, .501), (.1235, .60), (.1225, .601)], kit.painted_metal('#b8a23a'), 34, m=q)
        b.text('ガス', .07, kit.painted_metal('#8a231a', wear=0), (0, -.1238, .55), .001, 0, .001, m=q @ Rz(38), warp=lambda v: np.stack([.1238 * np.sin(v[:, 0] / .1238), .1238 - .1238 * np.cos(v[:, 0] / .1238) + v[:, 1], v[:, 2]], 1))
        b.tube(kit.smooth_path([(x, DS - .185, W0 + .945), (x + .06, DS - .20, W0 + 1.02), (x + (.02 if i else .12), DS - .24, W0 + .985), (x + (-.04 if i else .20), DS - .13, W0 + 1.03), (5.77 + (.02 if i else -.02), DS - .06, W0 + 1.15)], 8), .006, kit.rubber('#b06a2a'), 8)
    for z in (.48, .92):                                                                     # a band round each, tied to the wall
        for x in (5.56, 5.83):
            b.lathe([(.1235, -.011), (.1262, -.010), (.1262, .010), (.1235, .011)], M['zinc'], 34, m=T((x, DS - .185, z)))
        for x0_, x1_, s0 in ((5.41, 5.449, 1), (5.975, 5.941, -1)):
            b.tube([(x0_, DS - .012, z), (x1_ + s0 * .004, DS - .140, z)], .0055, M['zinc'], 6)
        b.tube([(5.664, DS - .24, z), (5.726, DS - .24, z)], .0055, M['zinc'], 6)
    for x in (5.41, 5.975):
        for z in (.48, .92):
            b.box(x - .022, x + .022, DS - .016, DS - .004, z - .030, z + .030, M['zinc'], .002)
            b.lathe([(.010, 0), (.010, .012), (0, .014)], M['steel'], 10, m=T((x, DS - .014, z)) @ Rx(90))
    b.lathe([(.042, 0), (.046, .006), (.046, .020), (.038, .032), (.012, .034), (.012, .046), (0, .048)], kit.painted_metal('#7a8288'), 24, m=T((5.77, DS - .018, W0 + 1.18)) @ Rx(90))
    yl = kit.painted_metal('#a8862c', streaks=.8)
    b.tube(kit.bend_path([(5.72, DS - .04, W0 + 1.18), (5.44, DS - .04, W0 + 1.18), (5.44, DS - .04, 2.45), (XB + .05, DS - .04, 2.45), (XB + .05, DS + .05, 2.45)], .045), .011, yl, 12)
    for x, z in ((5.44, 1.7), (5.44, 2.2), (5.75, 2.45), (6.1, 2.45)):
        b.box(x - .018, x + .018, DS - .054, DS - .0, z - .010, z + .010, M['zinc'], .002)
    # rain: a gutter along the yard's eave and the back, two downpipes with their straps and shoes
    P = M['pipe']
    gz = TOP - .17
    for p, e in (((XA + .065, D0 + .0, gz), (XA + .065, DS - .0, gz)), ((XB + .065, DS - .0, gz), (XB + .065, D1, gz))):
        p, e = Vector(p), Vector(e)
        L = (e - p).length
        m = T(p) @ Rz(90)
        b.sheet(lambda u, v: (u * L, -.05 * np.cos(v * np.pi), -.05 * np.sin(v * np.pi)), 1, 14, P, .003, m=m)
        for s in (0, L):
            b.lathe([(.050, 0), (.050, .003), (0, .003)], P, 20, 'X', m=m @ T((s - .0015, 0, 0)), arc=(0, 360))
        for i in range(int(L / .45) + 1):
            b.box(.05 + i * .45, .07 + i * .45, -.056, .066, .0, .005, M['zinc'], .001, m=m)
    for (x, y), dx in (((XA + .065, D0 + .10), 1), ((XB + .065, D1 - .09), 1)):
        b.tube(kit.bend_path([(x, y, gz - .04), (x, y, gz - .14), (x - .025, y, gz - .22), (x - .025, y, .30), (x + .05, y, .20)], .04), .030, P, 16)
        for z in (.75, 1.7, 2.7, 3.35):
            b.lathe([(.031, 0), (.035, .002), (.035, .020), (.031, .022)], M['zinc'], 16, m=T((x - .025, y, z)))
            b.box(x - .066, x - .03, y - .008, y + .008, z + .004, z + .018, M['zinc'], .001)
    # conduits, a junction box, the meters' cable, the telephone wire under the coping
    for pts in ([(10.42, -.02, 1.86), (10.42, -.02, 2.30), (10.60, -.02, 2.30), (10.60, -.02, 3.70)], [(10.42, -.02, 1.33), (10.42, -.02, .40), (10.24, -.02, .62)]):
        b.tube(kit.bend_path(pts, .03), .009, M['zinc'], 10, m=bk)
    b.box(10.16, 10.26, -.045, 0, .56, .68, M['zinc'], .005, m=bk)
    b.box(5.06, 5.20, -.055, -.006, 2.50, 2.68, M['zinc'], .005, m=T((0, D0, 0)))
    for pts in ([(5.13, -.02, 2.68), (5.13, -.02, 3.75)], [(5.13, -.045, 2.50), (5.13, -.045, 1.72), (5.27, -.045, 1.72), (5.27, -.045, 1.30), (5.27, -.045, .5)]):
        b.tube(kit.bend_path(pts, .03), .009, M['zinc'], 10, m=T((0, D0, 0)))
    b.tube([(D0 + .2 + 1.2 * t, -.030, 3.34 - .05 * math.sin(math.pi * t)) for t in np.linspace(0, 1, 14)], .005, M['cord'], 6, m=ba)
    # the two flanks: old tin notices, a vent, stains, a patched board, a rusted ring
    qf, qn = T((0, D1, 0)) @ Rz(180), T((0, D0, 0))
    b.box(-5.86, -5.30, -.034, -.012, 1.62, 2.38, kit.enamel('#8d2a1e', wear=.9, streaks=.7), .004, m=qf)
    b.box(-5.82, -5.34, -.0365, -.030, 1.66, 2.34, kit.enamel('#d9c79c', wear=.9, streaks=.8), .002, m=qf)
    b.text('支那そば', .125, kit.enamel('#8d2a1e', wear=.3), (-5.67, -.037, 2.00), .0015, 0, .003, vertical=True, m=qf)
    b.text('一楽', .17, kit.enamel('#20242c', wear=.3), (-5.47, -.037, 2.06), .0015, 0, .004, vertical=True, m=qf)
    for u in (-5.84, -5.32):
        for z in (1.64, 2.36):
            nail(b, u, -.034, z, .008)
    for m, u, z in ((qf, -4.95, 3.05),):
        b.box(u - .13, u + .13, -.030, -.006, z - .11, z + .11, M['zinc'], .004, m=m)
        for i in range(6):
            b.box(u - .108, u + .108, -.052, -.026, z - .085 + i * .031, z - .081 + i * .031, M['zinc'], .001, m=m @ T((0, 0, 0)))
    b.tube(kit.bend_path([(-5.02, -.035, 2.94), (-5.02, -.035, .95), (-4.84, -.035, .95), (-4.84, -.035, .46)], .05), .017, M['pipe'], 12, m=qf)
    for z in (1.3, 2.1, 2.75):
        b.box(-5.045, -4.995, -.055, -.008, z, z + .016, M['zinc'], .002, m=qf)
    b.box(4.72, 5.00, -.020, -.008, 1.25, 1.66, M['woodd'], .003, m=qn)
    b.box(4.735, 4.985, -.0225, -.018, 1.265, 1.645, kit.cardboard('#cdb98c', streaks=.5), .001, .002, m=qn)
    b.text('火の用心', .075, kit.fabric('#8a231a', thin=0), (4.86, -.0235, 1.455), .001, 0, .002, vertical=True, m=qn)
    rust, dark = raw('rust_run', fading((.110, .042, .018), .85, 60.0)), raw('dark_run', fading((.014, .012, .014), .9, 60.0))
    for m, us, z in ((qf, (-5.84, -5.60, -5.33), 1.60), (qf, (-5.07, -4.90, -4.83), 2.92), (qn, (4.75, 4.90, 4.97), 2.97), (ba, (8.24, 8.52, 8.80), 1.17), (bk, (9.36, 10.2, 10.52), 3.2), (bs, (5.60, 5.95, 6.12), 2.66), (qf, (-6.1, -5.6, -5.1), 3.86), (ba, (8.1, 8.9, 9.15), 3.6)):
        for u in us:
            l, w_ = b.r.uniform(.25, .80), b.r.uniform(.035, .085)
            b.lathe([(.008, 0), (.007, .004), (0, .005)], M['nail'], 8, m=m @ T((u, -.011, z - .012)) @ Rx(90))           # (each from its nail)
            sb.sheet(lambda a, v, u=u, l=l, w_=w_: (u + (a - .5) * w_, -.0106 + 0 * a, z - v * l), 1, 1, b.r.choice((rust, dark)), 0, m=m)
    damp = raw('damp', fading((.014, .013, .015), .84))
    for m, u0, u1 in ((qf, -XB - .01, -XF + .01), (qn, XF - .01, XA + .01), (bs, XA, XB + .01), (ba, D0 - .01, DS), (bk, DS - .01, D1 + .01)):   # a belt with its drip, a board under the coping
        if m is not bk:
            b.box(u0, u1, -.030, -.004, 2.50, 2.60, M['back'][3], .004, .001, 0, m=m)
            b.box(u0 - .004, u1 + .004, -.046, -.004, 2.60, 2.622, M['coping'], .003, 0, 0, m=m)
        b.box(u0, u1, -.026, -.004, TOP - .125, TOP - .03, M['back'][1], .004, .001, 0, m=m)
        n_ = max(2, round((u1 - u0) / .42))
        for i in range(n_ + 1):                                                                # its brackets
            u = u0 + .04 + (u1 - u0 - .08) * i / n_
            b.box(u - .018, u + .018, -.072, -.004, TOP - .068, TOP - .032, M['back'][4], .003, .001, 1, m=m)
        for z_ in (TOP - .128, 2.498):                                                          # soot and rain under the cap and the belt
            sb.sheet(lambda a, v, u0=u0, u1=u1, z_=z_: (u0 + .02 + (u1 - u0 - .04) * a, -.0100 + 0 * a, z_ - v * .55), 1, 1, damp, 0, m=m)
    # the far flank: a mended foot in corrugated iron, a little high window
    ci = kit.corrugated_metal('#5f6a70', flakes=.42, wear=1.0, streaks=1.0, grime=1.0, metal=.6, vary=.3, wear_col=(.15, .060, .028))
    b.sheet(lambda a, v: (-5.14 + .50 * a, -.020 + .007 * np.sin(a * .50 / .050 * 6.283), .50 + .72 * v), 80, 2, ci, .0015, m=qf)
    b.sheet(lambda a, v: (-5.52 + .40 * a, -.026 + .007 * np.sin(a * .40 / .050 * 6.283), .50 + .58 * v), 64, 2, ci, .0015, m=qf @ T((0, 0, 0)) @ Ry(1.2))
    for u0, u1, z0, z1 in ((-5.53, -5.11, 1.072, 1.098), (-5.15, -4.63, 1.212, 1.238), (-5.16, -5.135, .50, 1.23), (-4.655, -4.63, .50, 1.23)):    # its strips
        b.box(u0, u1, -.040, -.018, z0, z1, M['back'][2], .003, .002, m=qf)
    for u in (-5.46, -5.36, -5.24, -5.05, -4.95, -4.85, -4.72):
        for z in (.58, .84, 1.06):
            b.lathe([(.011, 0), (.011, .002), (.006, .003), (.006, .006), (0, .007)], M['nail'], 10, m=qf @ T((u, -.029, z)) @ Rx(90))
    wx, wz = -5.56, 2.78
    b.box(wx - .21, wx + .21, -.012, -.006, wz, wz + .46, raw('pane', curtained), 0, m=qf)
    for u0, u1, z0, z1 in ((wx - .25, wx - .20, wz - .03, wz + .49), (wx + .20, wx + .25, wz - .03, wz + .49), (wx - .25, wx + .25, wz + .45, wz + .50), (wx - .25, wx + .25, wz - .04, wz + .01), (wx - .012, wx + .012, wz, wz + .46)):
        b.box(u0, u1, -.040, -.004, z0, z1, M['coping'], .004, m=qf)
    b.box(wx - .30, wx + .30, -.085, -.004, wz - .060, wz - .035, M['coping'], .004, m=qf)
    b.box(wx - .33, wx + .33, -.27, -.004, wz + .53, wz + .545, M['coping'], .003, m=qf @ T((0, 0, wz + .53)) @ Rx(13) @ T((0, 0, -wz - .53)))
    for u in (wx - .27, wx + .27):
        b.tube([(u, -.23, wz + .478), (u, -.01, wz + .36)], .007, M['iron'], 8, m=qf)
    b.light(tuple(qf @ Vector((wx, -.20, wz + .1))), .8, (1, .62, .32), .05)
    # the near flank: boards nailed across an old hatch
    for i in range(4):
        b.box(4.70, 5.24, -.030 - .004 * (i % 2), -.006, .62 + i * .135, .62 + i * .135 + .125, M['back'][(i * 2) % 5], .004, .002, 0, m=qn)
        for u in (4.74, 5.20):
            nail(b, u, -.034, .68 + i * .135, .006)
    for m, u0, u1 in ((qf, -6.26, -4.64), (qn, 4.64, 5.30), (ba, 7.86, 9.22), (bs, 5.34, 6.26), (bk, 9.27, 9.36), (bk, 10.17, 10.66)):       # the damp that climbs
        sb.sheet(lambda a, v, u0=u0, u1=u1: (u0 + (u1 - u0) * a, -.0102 + 0 * a, .472 + v * .62), 1, 1, damp, 0, m=m)
    hx_ = (4.690, 5.250, .600, 1.180)                                                        # the mended hatch: its frame, hinges, hasp and lock
    for u0, u1, z0, z1 in ((hx_[0] - .04, hx_[0], .57, 1.22), (hx_[1], hx_[1] + .04, .57, 1.22), (hx_[0] - .04, hx_[1] + .04, 1.18, 1.22), (hx_[0] - .04, hx_[1] + .04, .56, .60)):
        b.box(u0, u1, -.046, -.004, z0, z1, kit.aged_boards('#5b4d42', grime=.9), .004, .001, m=qn)
    for z in (.72, 1.05):
        b.box(hx_[0] - .03, hx_[0] + .13, -.052, -.040, z - .014, z + .014, M['iron'], .002, m=qn)
        b.cyl((hx_[0] - .002, -.054, z - .024), .008, .048, M['iron'], seg=10, m=qn)
    b.box(hx_[1] - .11, hx_[1] + .02, -.054, -.040, .875, .905, M['iron'], .002, m=qn)
    b.tube(kit.bend_path([(hx_[1] - .045, -.060, .880), (hx_[1] - .045, -.060, .850), (hx_[1] - .015, -.060, .850), (hx_[1] - .015, -.060, .880)], .012, 4), .0035, M['steel'], 8, m=qn)
    b.box(hx_[1] - .055, hx_[1] - .005, -.072, -.052, .805, .856, M['brass'], .004, m=qn)
    qb = qn @ T((4.97, 0, 2.28))                                                             # a caged lamp over it
    b.lathe([(.048, 0), (.048, .012), (.040, .020)], M['iron'], 22, m=qb @ Rx(90))
    b.lathe([(.036, .016), (.040, .035), (.036, .065), (.020, .082), (0, .086)], kit.emissive('#ffd9a0', 1.4, .3), 20, m=qb @ Rx(90))
    for a_ in (0, 90):
        b.tube([tuple(Rz(0) @ Vector((.046 * math.sin(t) * math.cos(math.radians(a_)), -.016 - .082 * math.cos(t), .046 * math.sin(t) * math.sin(math.radians(a_))))) for t in np.linspace(-1.5, 1.5, 15)], .003, M['iron'], 6, m=qb)
    b.light(tuple(qb @ Vector((0, -.16, -.03))), 7, (1, .64, .34), .04)
    sx0, sx1, sz0, sz1 = 4.74, 5.20, 2.78, 3.40
    for u0, u1, z0, z1, d_ in ((sx0 - .05, sx0, sz0 - .05, sz1 + .05, .060), (sx1, sx1 + .05, sz0 - .05, sz1 + .05, .060), (sx0 - .05, sx1 + .05, sz1, sz1 + .05, .060), (sx0 - .08, sx1 + .08, sz0 - .055, sz0, .095)):
        b.box(u0, u1, -d_, -.004, z0, z1, M['back'][2], .005, .001, m=qn)
    b.box(sx0, sx1, -.014, -.006, sz0, sz1, M['dark'], 0, m=qn)
    for s_ in (0, 1):                                                                       # two louvred leaves, one ajar
        xa_, w_ = (sx0 + .004, .224) if s_ == 0 else (sx1 - .228, .224)
        ml = qn if s_ == 0 else qn @ T((sx1 - .004, -.030, 0)) @ Rz(22) @ T((-sx1 + .004, .030, 0))
        for u0, u1, z0, z1 in ((xa_, xa_ + .030, sz0 + .004, sz1 - .004), (xa_ + w_ - .030, xa_ + w_, sz0 + .004, sz1 - .004), (xa_, xa_ + w_, sz0 + .004, sz0 + .044), (xa_, xa_ + w_, sz1 - .044, sz1 - .004)):
            b.box(u0, u1, -.046, -.022, z0, z1, kit.painted_wood('#3d5650', under='#6a6058', flakes=.5, wear=.9, grime=.8), .003, .0008, m=ml)
        for i in range(13):
            b.box(xa_ + .028, xa_ + w_ - .028, -.012, .012, -.0025, .0025, kit.painted_wood('#3d5650', under='#6a6058', flakes=.5, wear=.9, grime=.8), .001, .0005, 0, m=ml @ T((0, -.034, sz0 + .068 + i * .0405)) @ Rx(38))
    b.box(sx0 - .12, sx1 + .12, -.20, -.004, sz1 + .085, sz1 + .097, M['coping'], .003, m=qn @ T((0, 0, sz1 + .09)) @ Rx(14) @ T((0, 0, -sz1 - .09)))
    ql = qf @ T((-5.58, 0, 2.455))                                                          # the lamp over the old notice
    b.lathe([(.030, 0), (.030, .008), (.014, .014)], M['iron'], 18, m=ql @ Rx(90))
    b.tube(kit.smooth_path([(0, -.01, 0), (0, -.10, .035), (0, -.20, .030), (0, -.235, -.01)], 6), .0065, M['iron'], 10, m=ql)
    b.lathe([(.085, -.075), (.087, -.070), (.050, -.035), (.020, -.014), (0, -.010)], kit.enamel('#2f4a44', wear=1.0), 28, m=ql @ T((0, -.235, 0)))
    b.lathe([(0, -.080), (.018, -.072), (.024, -.055), (.014, -.03)], kit.emissive('#ffd9a0', 1.8, .3), 16, m=ql @ T((0, -.235, 0)))
    b.light(tuple(ql @ Vector((0, -.235, -.105))), 46, (1, .62, .32), .03, 'SPOT', to=tuple(qf.to_3x3() @ Vector((0, .42, -1))), spread=120)
    # a coiled hose on its hook, a broom, a rail with two cloths
    for i in range(5):
        b.tube([(9.02 + (.115 + .006 * (i % 2)) * math.cos(t), -.030 - .011 * i, .98 + (.135 + .004 * i) * math.sin(t)) for t in np.linspace(0, 6.283, 33)[:-1]], .0085, kit.rubber('#3f6a4c', rough=.45), 8, closed=True, m=ba)
    b.tube(kit.bend_path([(9.02, -.008, 1.14), (9.02, -.085, 1.14), (9.02, -.085, 1.17)], .01, 4), .006, M['iron'], 8, m=ba)
    b.tube([(10.55, -.19, W0 + .30), (10.60, -.02, 1.52)], .010, M['wood'], 8, m=bk)
    for i in range(40):
        a = b.r.uniform(-1, 1)
        b.tube([(10.55 + a * .035, -.19, W0 + .32), (10.545 + a * .085, -.205 + b.r.uniform(-.02, .02), W0 + .02)], .0028, M['rope'], 4, m=bk)
    b.tube([(8.20, -.14, 1.10), (8.88, -.14, 1.10)], .007, M['zinc'], 8, m=ba)
    for u in (8.24, 8.84):
        b.tube([(u, -.14, 1.10), (u, -.008, 1.14)], .006, M['iron'], 8, m=ba)
    for u, w_, h_, cc in ((8.36, .17, .30, '#c9bfae'), (8.60, .20, .24, '#7c8f9c'), (8.775, .11, .27, '#a8462e')):
        b.sheet(lambda a, v, u=u, w_=w_, h_=h_: (u + (a - .5) * w_, -.14 - .010 * np.cos(np.minimum(v * 12, 3.14)) - .007 * np.sin(a * 11) * v, 1.11 - v * h_), 16, 10, kit.fabric(cc, thin=.25), .002, m=ba)
    # the lamp over the door, its tin awning
    q = bk
    b.sheet(lambda u, v: (9.32 + .90 * u, -.02 - .42 * v, 2.52 - .11 * v + .008 * np.sin(u * 2 * np.pi * 12)), 96, 2, kit.corrugated_metal('#6a5148', flakes=.4), .002, m=q)
    for u in (9.36, 10.18):
        b.tube([(u, -.40, 2.39), (u, -.008, 2.27)], .009, M['iron'], 8, m=q)
        b.box(u - .010, u + .010, -.40, -.01, 2.395, 2.41, M['iron'], .002, m=q @ T((0, 0, 0)))
    b.lathe([(.040, 0), (.040, .012), (.030, .016)], M['iron'], 20, m=q @ T((9.76, -.004, 2.30)) @ Rx(90))
    b.lathe([(.032, .012), (.038, .030), (.036, .060), (.020, .080), (0, .084)], kit.emissive('#ffd9a0', 1.3, .3), 20, m=q @ T((9.76, 0, 2.30)) @ Rx(90))
    b.light(tuple(q @ Vector((9.76, -.22, 2.24))), 30, (1, .64, .34), .04)
    b.light(tuple(ba @ Vector((8.54, -.30, 1.45))), 6.5, (1, .60, .32), .18)
    b.light((5.92, 8.55, 2.55), 1.6, (.52, .62, 1.0), .35)                                    # (the evening let down into the yard)
    so = sb.done(coll=c)
    so.visible_shadow = so.visible_diffuse = so.visible_glossy = False
    b.done(coll=c)

    X = dict(coll=c, face='+X')
    kit.wooden_door(.72, 1.94, mat='#3f5852', style='half', glass_mat=raw('frost', frost), at=(XB + .004, 9.76, FL), name='ichiraku_kitchen_door', **X)
    kit.electric_meter(.15, .24, conduit=0, at=(XB + .008, 10.42, 1.70), name='ichiraku_meter', **X)
    tired = tired_metal()
    kit.ac_unit(.62, .44, .25, colour=tired, at=(5.86, DS - .010, 2.72), face='-Y', coll=c, name='ichiraku_ac')
    b = B('yard', 33)
    b.box(XB, XB + .34, 9.34, 10.18, W0 - .03, FL, M['conc'], .010, .003)                              # the door's step
    b.box(XB + .06, XB + .30, 9.48, 10.02, FL, FL + .012, kit.rubber('#2a2c2c'), .003)
    for i, (x, y, z, rz, mt) in enumerate(((5.475, 8.62, W0, 4, '#a98a2c'), (5.480, 8.63, W0 + .225, -5, '#8c3026'))):
        o = kit.crate(.38, .29, .22, kind='plastic', mat=mt, at=(x, y, z), face=90 + rz, coll=c, name='ichiraku_crate', seed=i)
        if i:
            for k in range(6):
                things(b, 'sake', x - .10 + .10 * (k % 3) - .0, y - .09 + .17 * (k // 3), z + .012, .95)
    o = kit.crate(.40, .28, .24, label='麺', at=(XB + .22, 10.50, W0), face=80, coll=c, name='ichiraku_crate', seed=5)
    for i in range(9):                                                                          # leeks in it: white shanks, fans of leaves
        x_, y_, tx, ty = XB + .22 + b.r.uniform(-.10, .10), 10.38 + i * .028, b.r.uniform(-.05, .08), b.r.uniform(-.05, .05)
        p0, p1, p2 = Vector((x_, y_, W0 + .05)), Vector((x_ + tx * .5, y_ + ty * .5, W0 + .27)), Vector((x_ + tx, y_ + ty, W0 + .36))
        b.tube([p0, p1, p2], [.010, .010, .011], kit.leaf('#d8d8b8', thin=.1), 9)
        for k in range(5):
            a, l = k * 1.3 + i, b.r.uniform(.12, .22)
            b.sheet(lambda u, v, a=a, l=l, p2=p2: (p2.x + np.cos(a) * l * .55 * u ** 1.5 - (v - .5) * .022 * np.sin(np.pi * np.clip(u * .9 + .1, 0, 1)) * np.sin(a),
                                                   p2.y + np.sin(a) * l * .55 * u ** 1.5 + (v - .5) * .022 * np.sin(np.pi * np.clip(u * .9 + .1, 0, 1)) * np.cos(a),
                                                   p2.z - .02 + l * (u - .45 * u ** 3)), 8, 2, kit.leaf(('#4d7a38', '#6a9044', '#3f6a3a')[k % 3]), .0008)
    for x, y, z, a in ((5.47, 8.28, W0, 8), (5.475, 8.285, W0 + .245, -12)):                          # oil tins
        m = T((x, y, z)) @ Rz(a)
        b.box(-.085, .085, -.085, .085, 0, .24, kit.painted_metal('#8a8578', wear=1.0, wear_width=.008, grime=1.0, streaks=1.0, wear_col=(.17, .065, .03), wear_metal=0), .006, m=m)
        b.box(-.060, .060, -.0870, -.084, .05, .19, kit.painted_metal('#8a3a28', wear=.8, grime=1, flakes=0), .001, m=m)
        b.box(.084, .0870, -.060, .060, .05, .19, kit.painted_metal('#a07c34', wear=.8, grime=1, flakes=0), .001, m=m)
        b.tube(kit.bend_path([(-.03, 0, .24), (-.03, 0, .262), (.03, 0, .262), (.03, 0, .24)], .01, 4), .004, M['steel'], 6, m=m)
    q = T((6.84, 10.46, W0))                                                                     # the bin, its lid askew
    bl = kit.painted_metal('#36495a', wear=.9, grime=1.0, streaks=1.0, flakes=.12, vary=.25, wear_col=(.16, .09, .06), wear_metal=0, coat=0, rough=.55)
    b.lathe([(0, 0), (.120, 0), (.126, .01), (.150, .42), (.158, .425), (.158, .445), (.148, .446), (.120, .02), (0, .02)], bl, 32, m=q)
    b.lathe([(.164, 0), (.166, .004), (.166, .020), (.10, .050), (.03, .056), (.03, .075), (0, .078)], bl, 32, m=q @ T((.01, .01, .437)) @ Rx(3))
    for s in (-1, 1):
        b.tube(kit.bend_path([(s * .150, -.05, .33), (s * .185, -.05, .33), (s * .185, .05, .33), (s * .150, .05, .33)], .015, 4), .008, bl, 8, m=q)
    pad = kit.concrete('#5a555a', wet=.45, splash=0, streaks=0, vary=.45, scale=1.4, rough=.7)
    for x0_, x1_, y0_, y1_ in ((5.36, 6.12, 7.78, 9.24), (6.124, 6.9, 7.78, 9.24), (6.24, 6.9, 9.244, 10.8)):
        b.box(x0_, x1_, y0_, y1_, W0 - .05, W0 - .002 + b.r.uniform(-.002, .001), pad, .006, .002)
    for i in range(2):                                                                          # cracks
        p, a = Vector((b.r.uniform(5.7, 6.7), b.r.uniform(7.9, 9.1), W0 - .0008)), b.r.uniform(0, 6.28)
        P_ = [p]
        for j in range(9):
            a += b.r.uniform(-.7, .7)
            P_.append(P_[-1] + Vector((math.cos(a), math.sin(a), 0)) * b.r.uniform(.04, .09))
        b.tube(P_, [.0016 * (1 - j / 11) for j in range(10)], M['dark'], 5)
    b.box(6.02, 6.24, 8.30, 8.52, W0 - .004, W0 + .003, M['zinc'], .002)
    for i in range(7):
        b.box(6.035 + i * .029, 6.050 + i * .029, 8.32, 8.50, W0 + .0028, W0 + .0042, M['dark'], 0)
    b.done(coll=c)
    gb = B('contact', 34)                                                        # the dirt which gathers round what stands in the yard
    def ring(mt, g):
        e = g.n('ShaderNodeAttribute', attribute_name='kedge')
        t = g.step(g.sep(e.outputs['Vector'])[2], 0, .13)
        n = g.step(g.noise(g.n('ShaderNodeNewGeometry').outputs['Position'], 16, 4, .6), .3, .7, .45, 1.0)
        out(g, mt, g.n('ShaderNodeMixShader', {0: g.m('MULTIPLY', g.m('MULTIPLY', t, n), .8), 1: g.n('ShaderNodeBsdfTransparent').outputs[0], 2: g.n('ShaderNodeBsdfDiffuse', {'Color': (.012, .011, .013)}).outputs[0]}).outputs[0], (.01, .01, .01))
    for x, y, rx, ry in ((5.56, DS - .185, .24, .24), (5.83, DS - .185, .24, .24), (6.84, 10.46, .27, .27), (5.475, 8.62, .28, .32), (5.47, 8.28, .22, .22)):
        gb.sheet(lambda u, v, x=x, y=y, rx=rx, ry=ry: (x + rx * (1 - v) * np.cos(u * 6.2832), y + ry * (1 - v) * np.sin(u * 6.2832), W0 + .0016 + 0 * u), 32, 1, raw('ring', ring), 0)
    go = gb.done(coll=c)
    go.visible_shadow = False


def roof(c):
    b = B('roof', 40)
    plan = [(XF, D0, XA, DS), (XF, DS, XB, D1)]
    for x0, y0, x1, y1 in plan:
        b.box(x0 + .01, x1 - .01, y0 + .01, y1 - (.0 if y1 == DS else .01), DECK - .18, DECK - .012, M['conc'], 0)
        b.box(x0 + .05, x1 - .05, y0 + .05, y1 + (.06 if y1 == DS else -.05), DECK - .014, DECK, M['membrane'], .002)
    # the parapet's inner face and its folded coping, length by length
    def para(p, q, o_=.028):
        p, q = Vector(p), Vector(q)
        L = (q - p).length
        m = T((p.x, p.y, 0)) @ Rz(math.degrees(math.atan2(q.y - p.y, q.x - p.x)))
        s = -1
        b.box(0, L, *sorted((s * .078, s * .100)), DECK - .05, TOP - .025, M['conc'], .003, m=m)
        n = max(1, round(L / .7))
        for i in range(n):
            b.box(i * L / n - (.022 if i == 0 else -.0015), (i + 1) * L / n + (.022 if i == n - 1 else -.0015), *sorted((-s * o_, s * .112)), TOP - .030, TOP, M['coping'], .004, m=m)
            if i:
                b.box(i * L / n - .016, i * L / n + .016, *sorted((-s * (o_ + .002), s * .114)), TOP - .028, TOP + .002, M['coping'], .002, m=m)
    para((XF, D0), (XF, D1))
    para((XF, D1), (XB, D1), .085)
    para((XB, D1), (XB, DS), .085)
    para((XB, DS), (XA, DS), .085)
    para((XA, DS), (XA, D0), .085)
    para((XA, D0), (XF, D0), .085)
    for x, y in ((XF, D0), (XF, D1), (XB, D1), (XB, DS), (XA, D0), (XA, DS)):
        sx, sy = (1 if x == XF else -1), (1 if y in (D0, DS) else -1)
        ox = .030 if x == XF else .088
        if (x, y) == (XA, DS):                                                       # (the yard's inner corner)
            sx, sy = -1, 1
        b.box(*sorted((x - sx * ox, x + sx * .116)), *sorted((y - sy * .088, y + sy * .116)), TOP - .029, TOP + .003, M['coping'], .004)
        for t_ in (.06, .10):                                                        # its folded seams
            b.box(*sorted((x - sx * ox * .9, x + sx * .112)), y + sy * (t_ + .012) - .002, y + sy * (t_ + .012) + .002, TOP + .002, TOP + .006, M['coping'], .001)
    for y_ in (8.45, 9.05, 9.65, 10.2):
        b.box(XF + .10, (XA if y_ < DS else XB) - .10, y_ - .022, y_ + .022, DECK, DECK + .0035, M['membrane'], .001, 0, 0, tone=.9)
    # duckboards, the hood's exhaust, a small unit, pipes, a drain, two boxes of herbs
    dk = kit.aged_boards('#6d6056', grime=1.0, tone=.9, wear=.8)
    for y in (8.06, 8.6, 9.1):
        b.box(4.78, 5.16, y - .02, y + .02, DECK, DECK + .025, dk, .003)
    for i in range(4):
        b.box(4.79 + i * .096, 4.865 + i * .096, 7.99, 9.18, DECK + .025, DECK + .043, dk, .003, .0015, 1)
    for x in (4.84, 5.35, 5.84):
        b.box(x - .02, x + .02, 9.62, 10.10, DECK, DECK + .025, dk, .003)
    for i in range(5):
        b.box(4.79, 5.90, 9.63 + i * .096, 9.705 + i * .096, DECK + .025, DECK + .043, dk, .003, .0015, 0)
    q = T((5.99, 10.43, DECK))
    b.lathe([(.16, 0), (.16, .012), (.112, .05), (.100, .055)], M['zinc'], 30, m=q)
    b.lathe([(.098, .0), (.098, .36), (.104, .362), (.104, .380), (.098, .382), (.098, .41)], M['zinc'], 30, m=q)
    b.lathe([(.19, .448), (.192, .452), (.10, .505), (0, .525)], M['zinc'], 30, m=q)
    for t in range(4):
        b.box(.090, .100, -.008, .008, .39, .47, M['zinc'], .001, m=q @ Rz(45 + 90 * t))
    for i in range(3):
        b.tube([(.1 * math.cos(2.1 * i), .1 * math.sin(2.1 * i), .30), (.34 * math.cos(2.1 * i + .3), .22 * math.sin(2.1 * i + .3), .01)], .0025, M['steel'], 5, m=q)
    for pts, r in (([(5.02, 10.36, DECK), (5.02, 10.36, DECK + .10), (5.55, 10.36, DECK + .10), (5.55, 10.50, DECK + .10), (5.55, 10.50, DECK)], .016),
                   ([(5.14, 10.30, DECK), (5.14, 10.30, DECK + .07), (5.62, 10.30, DECK + .07), (5.62, 9.5, DECK + .07), (6.18, 9.5, DECK + .07)], .012)):
        b.tube(kit.bend_path(pts, .04), r, M['pipe'], 12)
    for pts in ([(4.86, 10.30, DECK + .10), (5.05, 10.18, DECK + .006), (5.5, 10.22, DECK + .006), (5.66, 9.98, DECK + .006), (5.62, 9.72, DECK + .12)], [(5.02, 9.30, DECK + .006), (5.25, 9.5, DECK + .006), (5.46, 9.62, DECK + .05), (5.56, 9.70, DECK + .16)]):
        b.tube(kit.smooth_path(pts, 7), .0065, M['cord'], 7)
    for x, y in ((5.3, 10.33), (5.62, 9.9), (5.95, 9.5)):
        b.box(x - .045, x + .045, y - .05, y + .05, DECK, DECK + .05, M['conc'], .005)
    b.lathe([(.05, 0), (.05, .22), (.07, .225), (.07, .245), (0, .27)], M['pipe'], 20, m=T((4.86, 10.30, DECK)))
    for x, y, k_ in ((4.90, 9.32, 1.9), (5.10, 9.38, 2.3), (4.86, 9.52, 1.6), (4.92, 7.99 + .05, 1.7), (6.08, 9.44, 2.0), (4.88, 10.02, 2.1)):
        things(b, 'plant', x, y, DECK + .0, k_)
    st = kit.surface('roofstain', (.022, .021, .026), grain='blotch', rough=.25, wear=0, grime=0, streaks=0, splash=0)
    for x, y, a_, e_ in ((5.35, 10.45, .30, .10), (5.62, 9.42, .10, .09), (6.02, 10.0, .12, .28)):
        b.sheet(lambda u, v, x=x, y=y, a_=a_, e_=e_: (x + a_ * v * np.cos(u * 6.283) * (1 + .2 * np.sin(u * 19)), y + e_ * v * np.sin(u * 6.283) * (1 + .2 * np.sin(u * 13)), DECK + .0015 + 0 * u), 36, 1, st, 0)
    b.box(4.79, 5.05, 9.78, 10.00, DECK + .043, DECK + .26, dk, .004, .002)
    b.done(coll=c)
    kit.ac_unit(.60, .40, .24, colour=tired_metal(), stand='feet', at=(5.80, 9.60, DECK + .045), face='+Y', coll=c, name='ichiraku_ac')


def town(coll):
    """roofs in the haze all round, for the walk-round views only"""
    import random
    q = random.Random(5)
    b = kit.Build('town')
    def flat_(h):
        def mk(mt, g):
            out(g, mt, g.n('ShaderNodeEmission', {'Color': kit.emit_colour(h)}).outputs[0], (.1, .1, .1))
        return raw('far' + h, mk)
    tones = [flat_(h) for h in ('#231c3a', '#2f2546', '#3e2c50')]
    tiles = [flat_(h) for h in ('#1a1530', '#261e3c', '#352646')]
    lit = flat_('#c98a50')
    for i in range(84):
        a = i / 84 * 6.283 + q.uniform(-.03, .03)
        k = i % 3
        R = (24, 32, 42)[k] + q.uniform(-1, 2)
        w, h = q.uniform(3, 6), q.uniform(2.6, 4.6) + k * 1.0
        m = T((5.3 + math.cos(a) * R, 9.2 + math.sin(a) * R, 0)) @ Rz(math.degrees(a) + 90)
        b.box(-w / 2, w / 2, -2, 2, -.1, h, tones[k], 0, m=m)
        if q.random() < .7:
            b.prism([(-w / 2 - .3, h), (w / 2 + .3, h), (w * .1, h + 1.2), (-w * .1, h + 1.2)], 4.2, tiles[k], .01, m=m @ T((0, 2.1, 0)))
        for u in range(int(w)):
            for v in range(int(h / 1.5)):
                if q.random() < .22:
                    x, z = -w / 2 + .35 + u, .9 + v * 1.5
                    for s_ in (-2.02, 2.0):
                        b.box(x, x + .32, s_, s_ + .02, z, z + .44, lit, 0, m=m)
    return b.done(coll=coll)


def helpers(c, jamb, door, stp, walk, cl_):
    """two lamps which stand for the glow of the doorway: on the near post, and on the step"""
    def lamp(name, kind, loc, to, watts, col, size, only=None, spread=None):
        d = bpy.data.lights.new('ichiraku_' + name, kind)
        d.energy, d.color = watts, col
        if kind == 'AREA':
            d.shape, d.size, d.size_y = 'RECTANGLE', size[0], size[1]
            if spread:
                d.spread = math.radians(spread)
        else:
            d.shadow_soft_size = size
            d.spot_size, d.spot_blend = math.radians(spread), 1.0
        o = bpy.data.objects.new('ichiraku_' + name, d)
        o.location, o.rotation_euler = loc, Vector(to).to_track_quat('-Z', 'Y').to_euler()
        o.visible_camera = o.visible_glossy = False
        c.objects.link(o)
        if only:
            k = bpy.data.collections.new('ichiraku_lit_' + name)
            for q in only:
                k.objects.link(q)
            o.light_linking.receiver_collection = k
        return o
    lamp('post_glow', 'SPOT', (4.34, 8.02, 1.92), (.28, .36, -.04), 38, (1, .70, .48), .03, [jamb], 125)
    lamp('door_glow', 'AREA', (4.572, 8.86, .955), (.16, 0, -1), .50, (1, .50, .24), (.78, .015), [door], 160)
    lamp('step_gleam', 'SPOT', (4.49, 8.62, 1.05), (-.02, .0, -1), 70, (1, .42, .09), .02, [stp], 44)
    lamp('noren_glow', 'AREA', (4.90, 9.02, 2.02), (-1, 0, -.12), 190, (1, .70, .46), (1.0, .45), [cl_])
    lamp('walk_glow', 'SPOT', (4.40, 8.25, 1.55), (-.42, -.50, -1), 190, (1, .46, .18), .05, [walk], 70)
    lamp('step_glow', 'SPOT', (4.49, 8.84, 1.50), (-.02, .0, -1), 330, (1, .34, .07), .03, [stp], 46)


def build(collection):
    M.clear()
    M.update(palette())
    jamb, door = front(collection)
    cl_ = noren(collection)
    sign(collection)
    lamps(collection)
    st = step(collection)
    walk = paving(collection)
    room(collection)
    shell(collection)
    roof(collection)
    helpers(collection, jamb, door, st, walk, cl_)
    return collection


# =====================================================================================================================
# the proofs
# =====================================================================================================================
CROP = (1095, 300, 1287, 790)
DOOR = (1148, 500, 1236, 752)
VIEWS = {  # eye, target, lens, size
    'close': ((1.75, 7.0, 1.85), (4.72, 8.95, 2.08), 30, (1200, 1200)),
    'door': ((3.55, 8.30, 1.62), (4.85, 9.35, 1.42), 30, (1100, 1100)),
    'sign': ((2.6, 7.3, 3.0), (4.45, 8.85, 3.28), 34, (1400, 900)),
    'room': ((4.77, 9.16, 1.90), (5.44, 10.5, 1.28), 15, (1300, 950)),
    'cook': ((4.98, 9.42, 2.12), (5.86, 10.42, 1.12), 18, (1200, 900)),
    'back': ((10.6, 5.6, 3.5), (5.55, 9.25, 1.95), 36, (1300, 1100)),
    'yard': ((7.6, 7.3, 1.75), (5.7, 9.0, 1.20), 30, (1300, 1000)),
    'roof': ((8.6, 6.4, 6.9), (5.35, 9.35, 3.6), 36, (1300, 1000)),
}


def ground(coll):
    b = kit.Build('ground')
    def street(mt, g):
        wp = g.n('ShaderNodeNewGeometry').outputs['Position']
        a = g.noise(wp, 90, 3, .7)
        c = g.v('SCALE', g.mix(g.step(a, .3, .7), (.050, .046, .062), (.092, .084, .108)), g.step(g.noise(wp, .45, 4, .55), .25, .75, .78, 1.12))
        r_ = g.v('LENGTH', g.v('MULTIPLY', g.v('SUBTRACT', wp, (5.2, 9.2, 0)), (1, 1, 0)))
        bs = g.n('ShaderNodeBsdfPrincipled', {'Base Color': c, 'Roughness': .8, 'Normal': g.n('ShaderNodeBump', {'Strength': .5, 'Distance': .004, 'Height': a}).outputs[0]})
        sh = g.n('ShaderNodeMixShader', {0: g.step(r_, 12, 24), 1: bs.outputs[0], 2: g.n('ShaderNodeEmission', {'Color': kit.emit_colour('#2f2546')}).outputs[0]}).outputs[0]
        out(g, mt, sh, (.07, .065, .085), .8)
    b.sheet(lambda u, v: (-45 + 100 * u, -41 + 100 * v, 0 * u), 1, 1, raw('street', street), edge=False)
    line = kit.surface('paint', (.34, .32, .36), grain='speckle', rough=.7, wear=0, flakes=.5, wear_col=(.06, .055, .07), grime=0, streaks=0, splash=0)
    b.box(2.18, 2.30, -6, 26, 0, .003, line, 0)                                                     # the road's edge line, a dashed middle
    for i in range(9):
        b.box(-.72, -.60, -6 + i * 3.6, -4.2 + i * 3.6, 0, .003, line, 0)
    mats = [raw('walk', wet_walk)]

    def lay(x0, x1, y0, y1, w, d):
        for j in range(max(1, round((x1 - x0) / w))):
            a, y = x0 + j * w, y0 - (d / 2 if j % 2 else 0)
            while y < y1:
                p, q = max(y0, y), min(y1, y + d)
                if q - p > .03:
                    b.box(a + .003, min(x1, a + w) - .003, p + .003, q - .003, .02, W0 - .004 + b.r.uniform(-.002, .001), b.r.choice(mats), .005, .001, 1)
                y += d
    b.box(2.84, 9.7, 4.6, 13.9, 0, W0 - .03, kit.concrete('#1c1a1e'), 0)
    w = (4.63 - 2.96) / 6
    lay(2.96, 4.64, 4.6, 7.198, w, .42)
    lay(2.96, 4.64, 11.402, 13.9, w, .42)
    lay(4.642, 9.7, 4.6, 7.776, .46, .46)
    lay(4.642, 9.7, 10.804, 13.9, .46, .46)
    lay(6.902, 9.7, 7.78, 10.80, .46, .46)
    lay(4.642, 5.358, 7.776, 7.83, .46, .46)
    lay(4.642, 6.238, 10.682, 10.804, .40, .46)
    for i in range(8):                                                                          # a kerb all round: a finished edge
        for y_ in (4.45, 13.9):
            b.box(2.80 + i * .8825 + .003, 2.80 + (i + 1) * .8825 - .003, y_, y_ + .15, 0, W0 + .002, kit.concrete('#5c5866', wet=.3, splash=0, streaks=.2), .014, .002)
    for i in range(11):
        b.box(9.70, 9.85, 4.45 + i * .873 + .003, 4.45 + (i + 1) * .873 - .003, 0, W0 + .002, kit.concrete('#5c5866', wet=.3, splash=0, streaks=.2), .014, .002)
    for a, e in ((4.6, 7.198), (11.402, 13.9)):
        n = round((e - a) / .84)
        for i in range(n):
            b.box(2.80, 2.955, a + (e - a) * i / n + .003, a + (e - a) * (i + 1) / n - .003, 0, W0 + .002, kit.concrete('#5c5866', wet=.4, splash=0, streaks=.2), .014, .002)
    return b.done(coll=coll)


def border(box=None, k=1):
    r = bpy.context.scene.render
    r.use_border = r.use_crop_to_border = box is not None
    if box:
        x0, y0, x1, y1 = box
        r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = x0 / 1456, x1 / 1456, 1 - y1 / 816, 1 - y0 / 816


def proofs(d, only, k, spp, street):
    os.makedirs(d, exist_ok=True)
    sc = bpy.context.scene
    P = lambda n: os.path.join(d, n)
    nb = None
    if 'front' in only:
        if street:
            with bpy.data.libraries.load(street) as (a, b):
                b.collections = ['street']
            nb = b.collections[0]
            sc.collection.children.link(nb)
        kit.evening_light(1.0, bloom=.08)
        border(CROP)
        q = max(1, round(4 * k))
        kit.shot(P('_f.png'), kit.painting_camera(), None, q, spp)
        border()
        a = kit.read_png(P('_f.png'))
        os.remove(P('_f.png'))
        p = kit.poster()
        x0, y0, x1, y1 = CROP
        kit.write_png(P('front.png'), a)
        hh, ww = (y1 - y0) * q, (x1 - x0) * q
        a = a[:hh, :ww]
        t = p[y0:y1, x0:x1].repeat(q, 0).repeat(q, 1)[:a.shape[0], :a.shape[1]]
        kit.write_png(P('compare.png'), np.concatenate([a, np.ones((len(a), 12, 3), np.float32), t], 1))
        u0, v0, u1, v1 = ((c - o) * q for c, o in zip(DOOR, (x0, y0, x0, y0)))
        m = max(1, 8 // q)
        kit.write_png(P('interior.png'), np.concatenate([a[v0:v1, u0:u1], np.ones((v1 - v0, 8, 3), np.float32), t[v0:v1, u0:u1]], 1).repeat(m, 0).repeat(m, 1))
        for n, (e0, e1, e2, e3) in dict(sign_face=(1160, 420, 1185, 432), left_hi=(1118, 460, 1150, 490), left_mid=(1120, 560, 1150, 600), left_low=(1120, 650, 1150, 715), pool_l=(1136, 520, 1142, 535),
                                        pool_r=(1246, 495, 1254, 510), pool_r2=(1240, 520, 1262, 560), right_low=(1238, 620, 1262, 740), right_hi=(1236, 430, 1262, 470), lintel=(1160, 490, 1220, 503),
                                        transom=(1180, 450, 1222, 465), noren_top=(1155, 520, 1220, 540), noren_low=(1155, 560, 1170, 590), noren_mid=(1188, 560, 1195, 590), wall_in=(1183, 595, 1195, 605),
                                        shelf=(1164, 619, 1172, 631), counter=(1176, 643, 1185, 656), counter2=(1211, 643, 1223, 656), jamb=(1225, 540, 1230, 620), post_l=(1154, 600, 1159, 700), panel_t=(1177, 668, 1222, 690),
                                        panel_b=(1177, 695, 1222, 722), step_amber=(1174, 737, 1196, 746), step_l=(1126, 728, 1150, 732), step_n=(1200, 750, 1228, 758), pave=(1100, 745, 1140, 760), pave2=(1180, 772, 1240, 785),
                                        lamp_l=(1127, 507, 1135, 517), lamp_r=(1237, 478, 1246, 489)).items():
            w = a[(e1 - y0) * q:(e3 - y0) * q, (e0 - x0) * q:(e2 - x0) * q].reshape(-1, 3).mean(0) * 255
            v = p[e1:e3, e0:e2].reshape(-1, 3).mean(0) * 255
            print('%-11s render %3.0f %3.0f %3.0f  poster %3.0f %3.0f %3.0f  x%.2f' % (n, *w, *v, w @ (.3, .59, .11) / max(1, v @ (.3, .59, .11))))
        if nb:
            for o in nb.all_objects:
                if o:
                    o.hide_render = True
    rest = [v for v in only if v != 'front']
    if rest:
        ground(sc.collection)
        town(sc.collection)
        kit.evening_light(2.25, afterglow=1.25, fill=2.5, bloom=.18)
        for v in rest:
            if v == 'views':
                t = []
                cn = Vector((5.35, 9.2, 1.95))
                for a, z, r in ((180, 2.4, 1), (215, 2.6, 1), (250, 3.2, 1), (290, 3.4, 1), (0, 3.2, 1), (45, 3.4, 1), (115, 3.0, 1), (225, 9.0, .8)):
                    e = cn + Vector((math.cos(math.radians(a)) * 6.6 * r, math.sin(math.radians(a)) * 6.6 * r, 0))
                    e.z = z
                    kit.shot(P('_v.png'), kit.view_camera(e, cn, 34), (720, 620), min(1, k * 1.2), max(12, spp // 2), True)
                    t.append(kit.read_png(P('_v.png')))
                os.remove(P('_v.png'))
                kit.write_png(P('views.png'), np.concatenate([np.concatenate(t[:4], 1), np.concatenate(t[4:], 1)], 0))
                continue
            e, t, lens, s = VIEWS[v]
            for m_ in bpy.data.materials:                                          # (and its lamps burn as they would, so near)
                if m_.name.startswith('kit_ichi_globe') or m_.name.startswith('kit_washi'):
                    for n_ in m_.node_tree.nodes:
                        k_ = {'EMISSION': 'Strength'}.get(n_.type)
                        if k_:
                            n_.inputs[k_].default_value = 5.0 if v in ('room', 'cook') else 1.15
            sc.view_settings.exposure = {'room': -1.05, 'cook': -1.05, 'roof': 1.0}.get(v, 0)           # (the eye gets used to the lit room)
            kit.shot(P(v + '.png'), kit.view_camera(e, t, lens), s, k, spp)
            sc.view_settings.exposure = 0


def light_build():
    """for the web file: the same building with plain boxes and fewer sides to its round things"""
    K = kit.Build
    lathe, tube, sheet = K.lathe, K.tube, K.sheet
    BX = [[0, 1, 3, 2], [4, 6, 7, 5], [0, 4, 5, 1], [2, 3, 7, 6], [0, 2, 6, 4], [1, 5, 7, 3]]

    def box(self, x0, x1, y0, y1, z0, z1, mat, bevel=.004, jit=0.0, along=None, m=None, tone=None):
        x0, x1, y0, y1, z0, z1 = min(x0, x1), max(x0, x1), min(y0, y1), max(y0, y1), min(z0, z1), max(z0, z1)
        self.add([(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)], BX, mat, m=m, tone=tone)

    def thin(P, k):
        return P if len(P) <= 4 else [P[i] for i in sorted({round(j * (len(P) - 1) / k) for j in range(k + 1)})]

    def lathe_(self, prof, mat, seg=20, *a, **q):
        big = max(p[0] for p in prof)
        if big < .0095 and max(abs(p[1]) for p in prof) < .012:                    # (nails, screws: not for the web)
            return
        q.pop('rib', None) if seg < 60 else None
        return lathe(self, thin(list(prof), 7), mat, max(5, round(seg * (.34 if big < .05 else .55))), *a, **q)

    def tube_(self, pts, r, mat, seg=10, **q):
        n = len(pts)
        if n > 6 and not q.get('closed') and not hasattr(r, '__len__'):
            pts = thin(list(pts), max(4, n // 3))
        elif n > 12 and q.get('closed'):
            pts = list(pts)[::2]
        return tube(self, pts, r, mat, 4 if seg < 12 else 6, **q)

    def sheet_(self, fn, nu, nv, mat, thick=0.0, **q):
        k = 1 if nu <= 2 else .5
        return sheet(self, fn, max(1, round(nu * k)), max(1, round(nv * k)), mat, 0.0 if thick < .0015 else thick, **q)
    K.box, K.lathe, K.tube, K.sheet = box, lathe_, tube_, sheet_
    globals()['WEB'] = True


def main():
    a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    opt = lambda k, d=None: a[a.index(k) + 1] if k in a else d
    sc = kit.new_scene()
    c = bpy.data.collections.new('ichiraku')
    sc.collection.children.link(c)
    build(c)
    print('triangles', sum(len(p.vertices) - 2 for o in c.objects if o.type == 'MESH' for p in o.data.polygons), 'objects', len(c.objects), 'top', round(max((o.matrix_world @ Vector(q)).z for o in c.objects if o.type == 'MESH' for q in o.bound_box), 3))
    if opt('--glb'):
        light_build()
        sc = kit.new_scene()
        c = bpy.data.collections.new('ichiraku')
        sc.collection.children.link(c)
        build(c)
        kit.export_glb([o for o in c.objects if not any(w in o.name for w in ('halo', 'stains', 'steam', 'paving', 'contact', 'grease')) and (o.type == 'MESH' or o.type == 'LIGHT' and o.data.type != 'AREA' and 'glow' not in o.name and 'gleam' not in o.name)], opt('--glb'))
    if opt('--only') != 'none':
        proofs(opt('--out', os.path.join(HERE, 'proofs', 'ichiraku')), (opt('--only') or 'front,' + ','.join(VIEWS) + ',views').split(','), float(opt('--scale', 1)), int(opt('--spp', 48)), opt('--street'))


if __name__ == '__main__':
    main()
