"""The corner building at the end of the street's right side: the whole building in 3D, on the street's kit (kit.py).

  blender -b --factory-startup -P tools/world/center.py -- [--out DIR] [--only front,close,door,hall,sign,alley,back,roof,views]
                                                           [--preview] [--glb [FILE]] [--blend FILE]
  build() puts the building alone in the collection 'center'; context() is a stand-in street for the stills, never exported.

WHERE IT STANDS (metres: x right of the eye's line, y ahead, z up, the eye at (0, 0, 1.41), road 0, sidewalk 0.15)
  front (towards the road)  x = 4.62, from y = 21.31 (corner on the alley, column 908) to y = 26.08 (column 870)
  side (the alley's far wall, face on to the eye)  y = 21.31, from x = 4.62 to 12.80; back x = 12.80; far side y = 26.08
THE COPING, LEFT FREE FOR WHO SITS THERE: top z = 5.23, inner edge 0.30 behind its face; on the side y = 21.28 to 21.58, the seat
  seen at column 921 is x = 4.91 (free from x = 4.60 to 5.60); the red band under it (where the legs hang) is y = 21.29, z 4.35 to 4.95
GROUND: the pavers rise gently (a ramp, no step) from 0.15 to 0.255 against the walls, over 1.2 m before the front and 0.9 m in the alley

WHAT THE PAINTING SHOWS (poster column, row -> where it is built)
   1 round sign: middle (870.5, 470.7), 42.8 px across -> a ball, middle (4.016, 22.60, 4.81), radius 0.50; glossy red above, lavender
     below going blue at its rim, a navy band which rises in its middle, a navy ring, a white lit button with a blue edge
   2 its bracket, hidden behind it -> an arm from its back to a plate on the red band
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
  12 warm pink orange behind it, slanting glints on the panes, things on shelves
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
BOX = (838, 395, 950, 692)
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


def mats():
    if hasattr(mats, 'm') and mats.m:
        return mats.m
    k, al = kit, kit.albedo
    g = dict(wear=.45, streaks=.12, grime=.85, vary=.11, tone=.42, flakes=.07, scale=1.5, bump=.55, rough=.72, splash=.55, wear_width=.004)
    mats.m = dict(
        front=k.concrete(tint(al((876, 490, 896, 510)), 1.45, 2.05, 1.45), **g), side=k.concrete(tint(al((910, 490, 926, 578)), 1.75, 1.25, 1.25), **g),
        other=k.concrete(tint(al((910, 490, 926, 578)), 1.45, 1.55, 1.25), **g), joint=k.concrete('#15141c', streaks=0, grime=0),
        plinth=k.stone('#484750', rough=.5, wear=.55, wear_col=k.hexcol('#3a3a48'), tone=.3, splash=.3),
        band=k.painted_metal('#e8383e', grain='blotch', vary=.45, rough=.5, wear=.3, streaks=.75, grime=.7, flakes=.05, wear_col=k.hexcol('#4a2026'), wear_metal=0, tone=.12, coat=.12, bump=.25),
        band_f=k.painted_metal('#dc4450', grain='blotch', vary=.35, rough=.5, wear=.3, streaks=.6, grime=.6, flakes=.04, wear_col=k.hexcol('#4a2026'), wear_metal=0, tone=.12, coat=.12),
        band_hi=k.painted_metal('#b03048', grain='blotch', vary=.3, rough=.45, wear=.4, streaks=.5, grime=.5, flakes=.04, wear_col=k.hexcol('#5a3038'), wear_metal=0, tone=.1, coat=.2),
        cope=k.painted_metal(tint(al((928, 445, 940, 453)), 1.9, 1.5, 1.2), wear=.55, wear_col=k.hexcol('#8a88a8'), wear_width=.006, streaks=.5, tone=.18, rough=.6, coat=0, vary=.18),
        cope_f=k.painted_metal(tint(al((893, 450, 900, 456)), .7, 1.5, 1.7), wear=.55, wear_col=k.hexcol('#a8a0c0'), wear_width=.006, streaks=.5, tone=.18, rough=.6, coat=0, vary=.18),
        cloth=k.fabric('#cc2640', thin=.10, vary=.10, grime=.5, streaks=.35, rough=.9, sheen=0, spec=.08), cloth_end=k.fabric('#d84454', thin=.14, vary=.10, grime=.5, streaks=.3, rough=.9, sheen=0, spec=.1),
        hem=k.fabric('#e06a78', thin=.1, vary=.2, sheen=0), soffit=k.painted_metal('#94706a', rough=.5, wear=.2, streaks=0, splash=0, vary=.2, tone=.3),
        frame=k.painted_metal('#0d0b10', wear=.25, wear_col=k.hexcol('#2c2830'), wear_metal=0, coat=0, spec=.06, rough=.6, streaks=.2, splash=.2), frame_in=k.painted_metal('#2c2026', wear=.3, rough=.4, streaks=0),
        steel=k.bare_metal('#a0a2aa', streaks=0, splash=0), dsteel=k.painted_metal('#262833', wear=.4), black=k.painted_metal('#0c0c11', wear=.3, rough=.35), galv=k.galvanised('#a4a8b4', metal=.35, rough=.55),
        red_wood=k.varnished_wood('#6e1e1a', wear=.5, wear_col=k.hexcol('#a8604a'), splash=.25, coat=.4, vary=.5), glass=k.glass(kind='clear', dirt=.35), glass2=k.glass((.9, .93, .94), kind='clear', dirt=.15),
        box=k.painted_metal(al((866, 605, 869, 620), .85), wear=.5, streaks=.4), sdoor=k.painted_metal('#77727f', wear=.45, streaks=.5, grime=.7, vary=.16, tone=.1, rough=.5), sframe=k.painted_metal('#6f6a7c', wear=.5, streaks=.4),
        step=k.concrete('#6a6478', wear=.6, splash=.2),
        peach=k.plaster('#dc9478', grime=.35, streaks=.10, splash=0, vary=.07), peach2=k.plaster('#cf8068', grime=.35, streaks=.1, splash=0), ceil=k.plaster('#d6cabc', grime=.2, streaks=0, splash=0),
        floor=k.ceramic('#a8a098', rough=.25, tone=.35, grime=.5, coat=.5, vary=.15), floor_r=k.ceramic('#8c2a28', rough=.25, tone=.3, grime=.5, coat=.5),
        skirt=k.varnished_wood('#4a1a16', streaks=0, splash=0), red=k.enamel('#c42c34', streaks=0, splash=0), red_d=k.varnished_wood('#5a1418', streaks=0, splash=0, vary=.25), white=k.enamel('#d8d2ca', streaks=0, splash=0, wear_col=k.hexcol('#8a8078')),
        grey=k.painted_metal('#b4b2c2', streaks=0, splash=0, rough=.35, wear=.35), dark=k.plastic('#15151b', streaks=0, splash=0), cream=k.painted_wood('#cfc4b0', streaks=0, splash=.1, flakes=.05, tone=.15), wood=k.varnished_wood('#a06a3c', streaks=0, splash=0), wood_d=k.varnished_wood('#5e351e', streaks=0, splash=0),
        cush=k.fabric('#a82a30', thin=0, grime=.5), cush2=k.fabric('#3a5470', thin=0), membrane=k.concrete('#7c7a90', streaks=0, splash=0, grime=.8, vary=.3, wear=.2, wet=.5), backw=k.plaster('#5d5a74', streaks=.8, grime=.7, vary=.16),
        paint_w=k.plaster('#b8a890', streaks=0, splash=0), ac=k.painted_metal('#8d8c9a', wear_col=(.10, .05, .03), wear_metal=0, streaks=.6), rub=k.rubber(), paper=k.cardboard('#c8bfae'),
        pave=k.stone('#5c4e56', rough=.55, wet=.25, tone=.85, wear=.4, vary=.4), pave_bed=k.concrete('#15131a', streaks=0), warm=k.emissive('#ffdcb0', 1.0),
    )
    for n in mats.m['glass2'].node_tree.nodes:                                # (its mirror held back: one sees the street through it)
        if n.type == 'MATH' and n.operation == 'MULTIPLY' and abs(n.inputs[1].default_value - .55) < 1e-4:
            n.inputs[1].default_value = .22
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
        dust = g.step(g.noise(g.v('MULTIPLY', g.n('ShaderNodeAttribute', attribute_name='sph').outputs['Vector'], (3, 3, 1.2)), 1.0, 5, .65), .42, .78, 0, .16)
        c = g.mix(dust, c, tuple(v * .45 for v in mid))
        if low:
            c = g.mix(g.step(p[2], -.45, -.95), c, srgb(*low))
        if not low:                                                          # its painted highlight, up and to the right
            h_ = g.v('DOT_PRODUCT', g.n('ShaderNodeAttribute', attribute_name='sph').outputs['Vector'], tuple(V((.46, -.66, .60)).normalized()))
            c = g.mix(g.step(h_, .955, .985, 0, .30), c, srgb(246, 150, 160))
        b = g.n('ShaderNodeBsdfPrincipled', {'Base Color': kit.hexcol(base), 'Roughness': .22, 'Coat Weight': .9, 'Coat Roughness': .05, 'Emission Color': c, 'Emission Strength': k})
        return b.outputs[0]
    return node_mat(name, make, kit.hexcol(base), .22, 0, [v * k for v in mid])


def halo_mat(name, a, b, k=1.0, r0=.0, r1=1.0):
    """a lit lens, from a (its middle) to b (its edge), by the distance written in 'sph'.x"""
    a, b = srgb(*a), srgb(*b)

    def make(g):
        d = g.sep(g.n('ShaderNodeAttribute', attribute_name='sph').outputs['Vector'])[0]
        c = g.mix(g.step(d, r0, r1), a, b)
        return g.n('ShaderNodeBsdfPrincipled', {'Base Color': (.02, .02, .03), 'Roughness': .2, 'Coat Weight': .2, 'Emission Color': c, 'Emission Strength': k}).outputs[0]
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
    def one(ax, pl, out, a, z, w, h):
        k, s = len(P), len(P) * 3.17
        for u, v in ((0, 1), (1, 1), (1, 0), (0, 0)):
            q, d = a + (u - .5) * w, pl + out * .0032
            P.append((q, d, z - h * v) if ax == 'x' else (d, q, z - h * v)), A.append((u, v, s))
        F.append((k, k + 1, k + 2, k + 3))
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
                    if z1 - z0 > .3 and a1 - a0 > .5 and not any(h0 - .03 < fa < h1 + .03 and hz0 - .03 < fz < hz1 + .03 for h0, hz0, h1, hz1 in holes):
                        p = (fa, pl + out * .0005, fz) if ax == 'x' else (pl + out * .0005, fa, fz)
                        b.lathe([(.011, 0), (.010, .0015), (.004, .0018), (.0035, .0008), (0, .0008)], mats()['dsteel'], 10, m=Matrix.Translation(p) @ V((0, out, 0) if ax == 'x' else (out, 0, 0)).to_track_quat('Z', 'Y').to_matrix().to_4x4())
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
    blocks(b, 'y', X0, -1, [YN, DY0 - .02], COURSES[:6], fh, m['front'], back=.10)
    blocks(b, 'y', X0, -1, [DY1 + .02, YF], COURSES[:6], fh, m['front'], back=.012)
    blocks(b, 'y', X0, -1, [YN, 22.44, 23.88, 25.27, YF], [2.645, ZB0], fh, m['front'], back=.012, gapv=.026)
    blocks(b, 'x', YN, -1, SIDE_V, COURSES, [(SDOOR[0], 0, SDOOR[2], SDOOR[3])] + SWIN, m['side'])
    blocks(b, 'x', YF, 1, SIDE_V, COURSES[:-1] + [3.72, ZB0], FWIN, m['other'])
    for r in rects(YN, YF, .15, ZB0 + .6, [BDOOR] + BWIN):
        wbox(b, 'y', XB, 1, *r, -.16, 0, m['backw'], bevel=0)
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
    sheets('y', X0, -1, [YN - .02, 22.14, 23.5, 24.8, YF + .02], [m['band_hi'], m['band_f'], m['band_f'], m['band_f']])
    xs = [X0 - .018, 6.7, 8.75, 10.8, XB + .018]
    sheets('x', YN, -1, xs, [m['band']] * 4)
    sheets('x', YF, 1, xs, [m['band']] * 4)
    sheets('y', XB, 1, [YN - .018, 23.7, YF + .018], [m['band']] * 2)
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
    coping('x', YN, -1, X0 + .301, XB - .301, 5, m['cope'])
    coping('x', YF, 1, X0 + .301, XB - .301, 5, m['cope'])
    coping('y', X0, -1, YN + .301, YF - .301, 3, m['cope_f'])
    coping('y', XB, 1, YN + .301, YF - .301, 3, m['cope'])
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
    b.box(X0 + .045, X0 + .16, DY0 - .05, DY1 + .03, DZ1 + .05, ZR, m['peach'], 0)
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
            sag = .013 * np.sin(u * np.pi) * np.sin(v * np.pi) ** .7 + .0025 * np.sin(v * 21 + k * 2) * np.sin(u * np.pi) + .003 * np.sin(u * 17 + v * 9 + k)
            x, z = ell(v)
            return x + sag * np.cos(v * np.pi / 2), y0 + Ls * u, z - sag * np.sin(v * np.pi / 2)
        b.sheet(f, 16, 26, m['cloth'], .004, tone=t)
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
        b.light((X0 - AX * .5, s, zs - .03), {21.75: 6, 22.9: 16, 24.1: 42, 25.28: 72}[s], (1.0, .48, .26), (.5, .07), 'AREA', to=(-.5, .1, -1), spread=80)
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
    for z0_, z1_ in ((.44, HZ0), (HZ1 + .01, DZ1 - .04)):                     # the far reveal, a lit salmon strip (columns 874..877)
        b.box(x + .011, x + .047, DY1 - .004, DY1 + .004, z0_, z1_, kit.emissive((872 + 4, 585, 877, 640) and '#cf7c68', .95), .001)
    bx(DY0 - .025, DY1 + .025, DZ1 - .035, DZ1 + .03, .16, -.020)
    bx(DY0 + .02, DY1 - .02, HZ0, HZ1, .16, -.050, bv=.008)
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
    # the slanting glints on the panes: thin films on the glass, a little paler
    def glint(g):
        p = g.sep(g.n('ShaderNodeAttribute', attribute_name='sph').outputs['Vector'])
        a = g.m('MULTIPLY', g.m('MULTIPLY', g.step(p[0], 0, .5), g.step(p[0], 1, .5)), .13)
        a = g.m('MULTIPLY', a, g.step(g.n('ShaderNodeLayerWeight', {'Blend': .5}).outputs['Facing'], .45, .85, .25, 1.9))
        e = g.n('ShaderNodeEmission', {'Color': srgb(244, 178, 150), 'Strength': 1.0}).outputs[0]
        return g.n('ShaderNodeMixShader', {0: a, 1: g.n('ShaderNodeBsdfTransparent').outputs[0], 2: e}).outputs[0]
    gm = node_mat('glint', glint, (.9, .6, .5), .2)
    gm['kit_glass'] = 'clear'
    P, A, F = [], [], []
    def streak(y0, y1, z0, z1, a, w, lean):
        """a slanting band in the pane y0..y1, z0..z1, clipped to it"""
        k = 14
        base = len(P)
        for i in range(k + 1):
            z = z0 + (z1 - z0) * i / k
            for u in (0, 1):
                y = a + lean * (z - z0) + w * u
                P.append((x + .008, min(max(y, y0), y1), z))
                A.append((u if y0 <= y <= y1 else (0 if u == 0 else 1), i / k, 0))
        for i in range(k):
            q = base + 2 * i
            if abs(P[q][1] - P[q + 1][1]) + abs(P[q + 2][1] - P[q + 3][1]) > .004:
                F.append((q, q + 1, q + 3, q + 2))
    for q in ((23.23, 24.83, 2.66, 3.03, 23.45, .22, -.8), (23.23, 24.83, 2.66, 3.03, 24.05, .34, -.8), (22.55, 23.17, 2.66, 3.03, 22.80, .14, -.8),
              (24.06, 24.80, 1.85, 2.34, 24.60, .24, -.8), (23.25, 23.98, 1.85, 2.34, 23.80, .18, -.8), (22.55, 23.17, 1.7, 2.37, 23.05, .14, -.5)):
        streak(*q)
    raw_mesh('center_glints', P, F, gm, c, A, smooth=False).visible_shadow = False
    return ob


def wall_lights(c):
    m = mats()
    b = kit.Build('center_lamps', 4)
    for i, y in enumerate(LAMPS):
        x, z = X0 - .088, 2.69
        b.box(X0 - .012, X0 + .002, y - .035, y + .035, z + .03, z + .16, m['black'], .004)
        b.box(x - .01, X0, y - .012, y + .012, z + .088, z + .112, m['black'], .003)
        prof = [(.071, -.006), (.078, 0), (.076, .010), (.050, .105), (.036, .124), (0, .130)]
        b.lathe(prof, m['black'], 28, m=Matrix.Translation((x, y, z)), sharp=30)
        g = kit.emissive('#f4dfca', 1.1, .15)
        b.lathe([(0, -.108), (.050, -.104), (.062, -.094), (.068, -.02), (.066, .004), (0, .006)], g, 28, m=Matrix.Translation((x, y, z)), sharp=40)
        b.light((x - .16, y, z - .13), (24, 5)[i], (1.0, .66, .27), .12, 'SPOT', to=(.21, 0, -1), spread=74)
        b.light((x - .09, y, z - .20), (2.2, .7)[i], (1.0, .64, .28), .10)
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
def sign(c):
    m = mats()
    C, R = V((4.016, 22.60, 4.81)), .498
    to_eye = (V((0, 0, 1.41)) - C).normalized()
    look = (to_eye + V((0, 0, .030))).normalized()                           # it leans to the street, a hair less than to the eye
    zax = (V((0, 0, 1)) - look * look.z).normalized()
    M = Matrix((zax.cross(-look) * -1, -look, zax)).transposed().to_4x4()     # x right as one faces it, y away, z up
    M.translation = C
    red = ball_mat('ball_red', (226, 46, 66), (92, 32, 70), '#a01020', .80)
    low = ball_mat('ball_low', (170, 160, 196), (84, 88, 156), '#a8a4c8', .62, low=(74, 82, 146))
    navy = ball_mat('ball_band', (36, 27, 86), (30, 22, 70), '#06051a', .8)
    half, rr = .085, .36
    def cap(mt, sgn, name):
        P, A, F, n, k = [], [], [], 72, 30
        a0 = math.asin(half)
        for i in range(k + 1):
            a = a0 + (math.pi / 2 - a0) * i / k
            for j in range(n):
                t = 2 * math.pi * j / n
                q = V((math.cos(a) * math.cos(t), math.cos(a) * math.sin(t), sgn * math.sin(a)))
                P.append(M @ (q * R)), A.append(q)
        for i in range(k):
            for j in range(n):
                q = (i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j)
                F.append(q if sgn > 0 else q[::-1])
        return raw_mesh(name, P, F, mt, c, A)
    cap(red, 1, 'center_ball_red')
    cap(low, -1, 'center_ball_low')
    b = kit.Build('center_sign', 5)
    b.lathe([(R * .90, -half * R * 1.02), (R * .985, -half * R), (R * .9905, 0), (R * .985, half * R), (R * .90, half * R * 1.02)], navy, 72, m=M, sharp=60)
    F = M @ Matrix.Rotation(math.pi / 2, 4, 'X')                              # z towards the eye
    zf = lambda r: math.sqrt(max(0, R * R - r * r))
    b.lathe([(R * rr + .004, zf(R * rr) - .02), (R * rr, zf(R * rr) + .012), (R * rr - .012, zf(R * rr) + .020), (R * rr * .80, zf(R * rr) + .022), (R * rr * .77, zf(R * rr) + .012)], navy, 48, m=F, sharp=50)
    hot = halo_mat('button', (240, 245, 253), (66, 92, 184), 1.0, .05, .95)
    P, A, Q, n, k, r1 = [], [], [], 40, 10, R * rr * .785
    for i in range(k + 1):
        r = r1 * i / k
        for j in range(n):
            t = 2 * math.pi * j / n
            P.append(F @ V((r * math.cos(t), r * math.sin(t), zf(R * rr) + .014 + .026 * (1 - (i / k) ** 2)))), A.append((i / k, 0, 0))
    Q = [(i * n + j, (i + 1) * n + j, (i + 1) * n + (j + 1) % n, i * n + (j + 1) % n) for i in range(k) for j in range(n)]
    raw_mesh('center_button', P, Q, hot, c, A)
    b.light(tuple(F @ V((0, 0, R + .40))), .25, (.66, .78, 1.0), .10)
    # the arm: from a boss at its back to a plate on the band, hidden behind the ball from the painting's eye
    back = M @ V((0, R * .97, 0))
    wall = V((X0 - .022, 23.62, 4.72))
    b.lathe([(.085, -.03), (.085, .01), (.06, .03), (.04, .05)], m['black'], 28, m=M @ Matrix.Translation((0, R * .96, 0)) @ Matrix.Rotation(-math.pi / 2, 4, 'X'))
    b.tube(kit.smooth_path([back, back + (M.to_3x3() @ V((0, .22, 0))), wall + V((-.16, -.05, .01)), wall], 8), .026, m['black'], 14)
    b.box(wall.x - .012, wall.x + .004, wall.y - .10, wall.y + .10, wall.z - .15, wall.z + .15, m['black'], .004)
    for q, z in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
        b.cyl((wall.x - .022, wall.y + q * .07, wall.z + z * .12), .011, .012, m['steel'], axis='X', seg=6)
    b.tube([back + V((.03, .10, .02)), V((X0 - .02, 23.55, 4.60))], .012, m['black'], 10)
    b.tube(kit.smooth_path([back + V((0, .04, .06)), back + V((.10, .22, .16)), V((X0 - .10, 23.50, 4.70)), V((X0 - .03, 23.72, 4.86))], 8), .007, m['rub'], 8)
    b.box(X0 - .07, X0 - .018, 23.68, 23.80, 4.83, 4.93, m['dsteel'], .006)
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
        b.box(p, q, y + .012, y + .03, r, s, m['sdoor'], .007)
        b.box(p + .035, q - .035, y + .008, y + .03, r + .035, s - .035, m['sdoor'], .005)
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
    gr = halo_mat('exit', (24, 204, 108), (24, 204, 108), 1.35)
    b.box(ex0, ex1, y - .058, y - .046, ez0, ez1, gr, .003)
    w = halo_mat('exit_man', (176, 236, 214), (176, 236, 214), 1.0)
    M = Matrix.Translation((5.375, y - .058, ez0 + .012))
    running_man(b, M, .100, w)
    b.prism([(5.52, ez0 + .05), (5.58, ez0 + .05), (5.58, ez0 + .028), (5.632, ez0 + .062), (5.58, ez0 + .096), (5.58, ez0 + .074), (5.52, ez0 + .074)], .002, w, .0003, m=Matrix.Translation((0, y - .058, 0)))
    b.light((5.43, y - .16, 2.33), 4.4, (.05, 1.0, .50), .12)
    b.light((5.43, y - .10, 2.20), 3.0, (.05, 1.0, .46), .10, 'SPOT', to=(0, .22, -1), spread=150)
    ob = b.done(coll=c)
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
    kit.electric_meter(conduit=2.02, at=(6.35, y - .002, 1.72), **s)
    kit.electric_meter(conduit=2.02, at=(6.62, y - .002, 1.72), seed=2, **s)
    kit.vent(.3, .3, at=(9.3, y - .002, 3.45), **s)
    kit.vent(.2, .2, 'hood', at=(11.6, y - .002, 3.1), **s)
    kit.pipes([[(0, -.06, .18), (0, -.06, 4.30)]], r=.045, mat=m['galv'], at=(12.35, y, 0), **s)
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
            b.box(a0 + .007, a1 - .007, q0 + .007, q1 - .007, -.055, b.r.uniform(-.002, .002), m['pave'], .006, .001, 1)
            v = b.V[-1]
            v[:, 2] += [ramp(px, py) for px, py in v[:, :2]]
    w, l = .30, .60
    for i in range(int((XB + 1.4 - 3.42) / w) + 1):
        x0 = 3.42 + i * w
        for j in range(-1, int((27.2 - 18.3) / l) + 1):
            y0 = 18.3 + (j + (i % 3) / 3) * l
            p, q = max(18.3, y0), min(27.2, y0 + l)
            if q - p > .03:
                paver(x0, min(x0 + w, XB + 1.4), p, q)
    for x0, x1, y0, y1 in ((3.42, X0, 18.3, 27.2), (X0, XB + 1.4, 18.3, YN), (X0, XB + 1.4, YF, 27.2), (XB, XB + 1.4, YN, YF)):
        b.box(x0, x1, y0, y1, .0, .10, m['pave_bed'], 0)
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


def goods(b, x0, x1, y, z, out, seed, big=1.0):
    """plain things in a row on a shelf along x"""
    import random
    r = random.Random(seed)
    cs = ['#b8382e', '#d8a04a', '#e0d4c0', '#4a7a80', '#8a4a34', '#c86a3a', '#6a7a4a', '#d8c8b8']
    x = x0 + .03
    while x < x1 - .07:
        k, h, w = r.random(), r.uniform(.10, .20) * big, r.uniform(.05, .10) * big
        col = r.choice(cs)
        if k < .45:
            b.box(x, x + w, y - .05, y + .05, z, z + h, kit.cardboard(col), .003, m=None)
            b.box(x + .006, x + w - .006, y + out * .0505 - .001, y + out * .0505 + .001, z + h * .3, z + h * .7, kit.cardboard('#e8dcc8'), 0)
        elif k < .8:
            b.lathe([(0, 0), (w * .42, 0), (w * .42, h * .62), (w * .18, h * .78), (w * .18, h * .96), (0, h)], kit.ceramic(col), 14, m=Matrix.Translation((x + w / 2, y, z)))
        else:
            b.lathe([(0, 0), (w * .5, 0), (w * .5, h * .55), (w * .47, h * .58), (w * .47, h * .7), (0, h * .7)], kit.ceramic(col), 16, m=Matrix.Translation((x + w / 2, y, z)))
        x += w + r.uniform(.008, .035)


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
    half = lambda a0, a1, r0: [(r0 * math.cos(t), r0 * math.sin(t)) for t in np.linspace(a0, a1, 40)]
    flat_ = lambda pts, mt, h: b.prism(pts, h, mt, .002, m=M @ Matrix.Rotation(-math.pi / 2, 4, 'X'))
    e_ = .06
    flat_(half(-math.pi + e_, -e_, R), m['white'], d), flat_(half(e_, math.pi - e_, R), m['red'], d)
    b.lathe([(R * 1.045, 0), (R * 1.045, d * .7), (R * 1.0, d * .7), (R * .99, 0)][::1], m['dark'], 64, m=M, sharp=30)
    b.box(-R, R, -R * .055, R * .055, 0, d * .85, m['dark'], .001, m=M)
    b.lathe([(R * .33, 0), (R * .33, d * 1.25), (0, d * 1.25)], m['dark'], 48, m=M, sharp=30)
    b.lathe([(R * .23, d), (R * .225, d * 1.7), (0, d * 1.75)], m['white'], 48, m=M, sharp=30)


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
    for p, q, r, s in ((x0, x1, y0, y0 + .018), (x0 + .1, x1, y1 - .018, y1), (x0, x0 + .018, y0, DY0 - .06), (x1 - .018, x1, y0, y1)):
        b.box(p, q, r, s, FL, FL + .12, m['skirt'], .004)
        b.box(p, q, r, s, 1.18, 1.235, m['skirt'], .004)
        L = max(q - p, s - r)
        for k_ in range(round(L / .30)):                                     # cream boards under the rail
            u0, u1 = k_ / round(L / .30), (k_ + 1) / round(L / .30)
            if q - p > s - r:
                if p + (q - p) * u0 > 5.33 or r < 23:
                    if not (r < 23 and p + (q - p) * u0 < SDOOR[2] + .05 and p + (q - p) * u1 > SDOOR[0] - .05):
                        b.box(p + (q - p) * u0 + .001, p + (q - p) * u1 - .001, r + (.004 if r < 23 else .006), s - (.006 if r < 23 else .004), FL + .12, 1.18, m['cream'], .003, along=2)
            elif p > 6 and r + (s - r) * u1 < 24.98:
                b.box(p + .006, q - .004, r + (s - r) * u0 + .001, r + (s - r) * u1 - .001, FL + .12, 1.18, m['cream'], .003, along=2)
    b.box(x1, x1 + .12, YN + .15, 24.95, .15, ZR, m['peach'], 0)                  # the partition and its doorway
    b.box(x1, x1 + .12, 24.95, YF - .15, 2.42, ZR, m['peach'], 0)
    b.box(x1, x1 + .12, 25.72, YF - .15, .15, 2.42, m['peach'], 0)
    b.box(X0 + .05, XB - .15, YN + .15, YF - .15, CEIL + .004, CEIL + .03, m['ceil'], 0)
    for i in range(8):
        for j in range(8):
            p, q = X0 + .05 + i * .60, y0 + j * .60
            lit = (i, j) in ((1, 1), (1, 3), (1, 5), (4, 1), (4, 3), (4, 5), (6, 3))
            p1, q1 = min(p + .60, x1), min(q + .60, y1)
            if p1 - p < .05 or q1 - q < .05:
                continue
            b.box(p + .004, p1 - .004, q + .004, q1 - .004, CEIL - .012 + (.006 if lit else 0), CEIL + .006, kit.emissive('#f4d8b4', .8) if lit else m['ceil'], .004)
            if lit:
                b.light(((p + p1) / 2, (q + q1) / 2, CEIL - .05), 13, (1.0, .74, .52), (.5, .5), 'AREA', to=(0, 0, -1), spread=170)
    # the stand seen through the panes: screen, red ledge, grey case with its card, dark red base
    Y = 25.35
    b.box(4.668, 5.040, Y - .006, Y + .05, 1.505, 1.812, m['dark'], .016)
    b.box(4.690, 5.008, Y - .0125, Y - .005, 1.770, 1.7785, m['dark'], .001)
    b.box(4.80, 4.90, Y + .04, Y + .12, 1.48, 1.72, m['dsteel'], .006)
    b.box(4.668, 5.150, Y - .055, Y + .44, 1.336, 1.497, m['red'], .018)
    b.box(4.668, 5.150, Y - .0575, Y - .05, 1.405, 1.415, m['red_d'], .001)
    b.box(4.690, 5.105, Y + .01, Y + .44, .925, 1.337, m['grey'], .008)
    b.box(4.712, 5.085, Y - .004, Y + .012, .955, 1.315, m['grey'], .006)
    for z0, z1 in ((1.215, 1.235), (1.24, 1.26), (1.265, 1.285)):
        b.box(4.76, 4.90, Y - .0055, Y - .002, z0, z1, m['dark'], .001)
    b.box(4.762, 4.895, Y - .010, Y - .002, .985, 1.10, m['dsteel'], .004)
    b.box(4.775, 4.882, Y - .012, Y - .008, 1.02, 1.032, m['dark'], .001)
    b.box(4.69, 5.11, Y - .040, Y - .022, 1.322, 1.336, kit.emissive('#ffe6cc', 1.5), .002)
    b.light((4.93, Y - .05, 1.318), 1.8, (1.0, .74, .62), (.44, .02), 'AREA', to=(0, .35, -1), spread=170)
    b.box(4.668, 5.118, Y - .035, Y + .44, FL + .08, .926, m['red_d'], .010)
    b.box(4.68, 5.105, Y - .01, Y + .44, FL, FL + .08, m['dark'], .004)
    b.box(4.70, 5.09, Y - .039, Y - .034, .40, .88, m['red_d'], .004)
    return b


def furnish(c, b):
    """the rest of the hall: posters, shelves, counter, benches, plants; then the two back rooms"""
    m = mats()
    P = posters()
    y0, y1, x1 = YN + .20, YF - .20, XP
    quad(c, 'center_card', P['card'], (4.945, 25.3425, .985), (.105, 0, 0), (0, 0, .155))
    # above the stand: a shelf and its things (rows 585..598), a tall reddish banner at its right (892..896)
    b.box(4.72, 5.14, y1 - .20, y1, 1.935, 1.960, m['wood_d'], .004)
    for x in (4.76, 5.10):
        b.box(x - .008, x + .008, y1 - .17, y1, 1.86, 1.936, m['dsteel'], .002)
    goods(b, 4.72, 5.12, y1 - .10, 1.960, -1, 4, .9)
    framed(b, c, P['hill'], 'x', (5.56, y1, 1.45), .24, .42, -1)
    b.tube([(5.245, y1 - .05, 2.62), (5.245, y1 - .05, 1.50)], .002, m['dark'], 6)      # a string of red paper discs (columns 892..896)
    for i in range(9):                                                       # paper pennants under the ceiling, seen through the upper panes
        x = 4.74 + i * .155
        b.prism([(x - .066, 0), (x + .066, 0), (x, -.21)], .003, kit.cardboard(('#c83a2c', '#e8a05a', '#d8624a')[i % 3]), .0005, m=Matrix.Translation((0, y1 - .03, 3.20 - .03 * math.sin((i % 4) / 4 * 3.1))))
    b.tube([(4.68, y1 - .03, 3.20), (5.3, y1 - .03, 3.175), (6.05, y1 - .03, 3.20)], .003, m['dark'], 6)
    b.cyl((5.245, y1 - .05, 2.615), .006, .05, m['steel'], axis='Y', seg=8)
    for i, (z, q_) in enumerate(((2.46, .044), (2.33, .034), (2.20, .048), (2.05, .036), (1.91, .046), (1.76, .034), (1.62, .042))):
        b.cyl((5.245 + .006 * (-1) ** i, y1 - .054, z), q_, .006, kit.cardboard(('#c8402e', '#e08a5a', '#b8342c')[i % 3]), axis='Y', seg=24)
    # two small spots over the stand
    for x, t_ in ((5.06, (-.03, 1, -1.05)), (5.34, (-.05, 1, -1.9)), (5.70, (-.35, 1, -1.2))):
        q0 = V((x, 24.35, CEIL - .16))
        b.tube([(x, 24.35, CEIL), (x, 24.35, CEIL - .12)], .008, m['dark'], 8)
        R_ = V(t_).normalized().to_track_quat('Z', 'Y').to_matrix().to_4x4()
        b.lathe([(.025, -.06), (.045, -.05), (.048, .06), (.042, .062), (.040, .03), (0, .03)], m['dark'], 20, m=Matrix.Translation(q0) @ R_)
        b.lathe([(0, .034), (.039, .034)], kit.emissive('#fff0d8', 2.0), 20, m=Matrix.Translation(q0) @ R_)
        b.light(tuple(q0 + V(t_).normalized() * .09), 400, (1.0, .63, .50), .05, 'SPOT', to=t_, spread=66)
    framed(b, c, P['aid'], 'x', (4.93, y1, 2.28), .30, .40, -1)
    # the near wall: a bench, two pictures, a plant at each end
    for x0, x2 in ((5.75, 7.15), (7.35, 8.75)):
        b.box(x0, x2, y0 + .03, y0 + .47, FL + .36, FL + .45, m['cush'], .035)
        b.box(x0, x2, y0 + .01, y0 + .10, FL + .47, FL + .84, m['cush'], .030)
        b.box(x0 + .02, x2 - .02, y0 + .03, y0 + .46, FL + .325, FL + .362, m['wood'], .005)
        for x in (x0 + .10, x2 - .10):
            for y in (y0 + .08, y0 + .40):
                b.tube([(x, y, FL + .33), (x, y, FL)], .016, m['steel'], 12)
    framed(b, c, P['leafy'], 'x', (9.02, y0, 1.60), .40, .54, 1)
    framed(b, c, P['hill'], 'x', (8.35, y0, 1.50), .46, .62, 1)
    b.lathe([(0, 0), (.19, 0), (.19, .012), (.02, .02), (.02, .40), (.24, .405), (.25, .415), (.25, .43), (0, .432)], m['wood'], 30, m=Matrix.Translation((6.50, y0 + 1.02, FL)))
    for i, (w, col) in enumerate(((.24, '#a8b4b8'), (.21, '#c86a4a'), (.22, '#e0d2b8'))):
        b.box(-w / 2, w / 2, -.15, .15, .432 + i * .006, .437 + i * .006, kit.cardboard(col), .001, m=Matrix.Translation((6.46, y0 + 1.0, FL)) @ Matrix.Rotation(.3 + i * .35, 4, 'Z'))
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
            b.cyl((a + (x2 - x0) / n - .05, y1 - .366, FL + .42), .009, .016, m['steel'], axis='Y', seg=10)
    # the counter: a round-ended desk, red, a white top, a light under its edge, its till, its lamp
    cx, cy0, cy1, r, h = 7.95, 22.55, 24.55, .34, 1.02
    def desk(rr, z0, z1, mt, bv=.008):
        return stadium(b, cx, cy0, cy1, rr, z0, z1, mt, bv)

    def _old(rr, z0, z1, mt, bv=.008):
        n = 14
        pts = [(cx - rr * math.cos(t), cy0 - rr * math.sin(t)) for t in np.linspace(0, math.pi, n)][::-1]
        pts = [(cx + rr * math.cos(t), cy0 - rr * math.sin(t)) for t in np.linspace(0, math.pi, n)] + [(cx - rr * math.cos(t), cy1 + rr * math.sin(t)) for t in np.linspace(0, math.pi, n)]
        b.prism([(x, y) for x, y in pts], z1 - z0, mt, bv, m=Matrix.Translation((0, 0, z0)) @ Matrix(((1, 0, 0, 0), (0, 0, 1, 0), (0, -1, 0, 0), (0, 0, 0, 1))))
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
    b.light((7.86, 23.28, zt + .30), 5, (1, .72, .44), .04)
    b.box(7.80, 7.95, 23.40, 23.62, zt, zt + .012, kit.cardboard('#d8ccb8'), .002)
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
        b.light((x1 - .22, 23.4, z - .02), 6, (1.0, .70, .40), (.03, 2.4), 'AREA', to=(.25, 0, -1), spread=170)
        y = 22.16
        while y < 24.6:
            w, hh = q.uniform(.06, .13), q.uniform(.12, .25)
            col = q.choice(['#b8382e', '#d8a04a', '#e0d4c0', '#4a7a80', '#c86a3a', '#e8e0d0', '#6a7a4a'])
            if q.random() < .5:
                b.box(x1 - .20, x1 - .06, y, y + w, z + .024, z + .024 + hh, kit.cardboard(col), .003)
                b.box(x1 - .2015, x1 - .199, y + .008, y + w - .008, z + .024 + hh * .3, z + .024 + hh * .68, kit.cardboard('#efe4d0'), 0)
                b.cyl((x1 - .2025, y + w / 2, z + .024 + hh * .52), w * .17, .003, kit.cardboard(q.choice(['#b8382e', '#4a7a80', '#d8a04a'])), axis='X', seg=14)
                b.box(x1 - .2022, x1 - .2, y + w * .2, y + w * .8, z + .024 + hh * .34, z + .024 + hh * .37, m['dark'], 0)
                if q.random() < .35:
                    b.box(x1 - .19, x1 - .07, y + .004, y + w - .004, z + .024 + hh, z + .024 + hh * 1.7, kit.cardboard(q.choice(['#d8c8b0', '#8a4a34', '#6a7a4a'])), .003)
            else:
                b.lathe([(0, 0), (w * .45, 0), (w * .45, hh * .6), (w * .2, hh * .78), (w * .2, hh), (0, hh)], kit.ceramic(col), 14, m=Matrix.Translation((x1 - .13, y + w / 2, z + .024)))
            y += w + (q.uniform(.10, .26) if q.random() < .22 else q.uniform(.004, .02))
    for y in (22.1, 23.4, 24.7):
        b.box(x1 - .245, x1, y - .012, y + .012, FL + .915, 2.60, m['wood'], .003)
    M = Matrix.Translation((x1 - .002, 23.4, 3.02)) @ Matrix.Rotation(-math.pi / 2, 4, 'Y')
    b.lathe([(.19, 0), (.20, .008), (.20, .035), (.185, .042), (.18, .03)], m['red'], 40, m=M)
    b.lathe([(.182, .012), (0, .014)], m['white'], 40, m=M)
    for a, l, w in ((.6, .10, .012), (2.4, .145, .008)):
        b.box(x1 - .028, x1 - .024, -w / 2, w / 2, -.02, l, m['dark'], .001, m=Matrix.Translation((0, 23.4, 3.02)) @ Matrix.Rotation(a, 4, 'X'))
    for k in range(12):
        b.box(x1 - .022, x1 - .018, -.004, .004, .145, .168, m['dark'], .0005, m=Matrix.Translation((0, 23.4, 3.02)) @ Matrix.Rotation(k * math.pi / 6, 4, 'X'))
    # the back rooms: an office towards the alley, a store towards the cross street
    yp = 23.72
    b.box(x1 + .12, XB - .16, yp, yp + .10, .15, CEIL, m['paint_w'], 0)
    b.box(x1 + .12, x1 + .125, y0, y1, FL, CEIL, m['paint_w'], 0) if False else None
    b.box(x1 + .12, XB - .16, y0, y1, FL - .02, FL, kit.varnished_wood('#6a4630', streaks=0, splash=0), 0)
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
    b.box(10.27, 10.73, y0 + .2295, y0 + .2315, FL + .86, FL + 1.14, kit.emissive('#5a88a0', .7), .001)
    b.box(10.46, 10.54, y0 + .16, y0 + .20, FL + .73, FL + .95, m['dark'], .004)
    b.box(10.28, 10.70, y0 + .36, y0 + .50, FL + .735, FL + .755, m['grey'], .004)
    for i in range(3):
        b.box(11.0 + i * .01, 11.22 + i * .01, y0 + .26, y0 + .55, FL + .735 + i * .012, FL + .746 + i * .012, kit.cardboard(('#d8d0c0', '#b8382e', '#e0d8c8')[i]), .001)
    b.lathe([(0, 0), (.036, 0), (.038, .09), (.034, .09), (.032, .008), (0, .008)], m['red'], 20, m=Matrix.Translation((10.86, y0 + .42, FL + .735)))
    framed(b, c, P['chart'], 'y', (x1 + .127, 22.55, 1.50), .86, .56, 1)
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
    b.lathe([(0, 0), (.18, 0), (.18, .02), (.02, .03), (.02, .42), (.20, .43), (.21, .47), (.19, .49), (0, .49)], m['cush2'], 24, m=Matrix.Translation((10.7, y0 + .98, FL)))
    b.box(12.0, 12.6, yp - .42, yp - .02, FL, FL + 1.75, m['grey'], .006)
    for i in range(2):
        b.box(12.01 + i * .295, 12.285 + i * .30, yp - .432, yp - .415, FL + .03, FL + 1.72, m['grey'], .004)
        b.box(12.05 + i * .295, 12.20 + i * .295, yp - .436, yp - .43, FL + 1.50, FL + 1.60, m['dark'], .001)
    b.light((11.0, 22.6, CEIL - .56), 95, (1.0, .80, .56), .14)
    b.lathe([(.22, 0), (.20, .05), (.05, .12), (0, .125)], m['white'], 30, m=Matrix.Translation((11.0, 22.6, CEIL - .42)))
    b.lathe([(0, 0), (.06, .01), (.06, .06), (0, .07)], kit.emissive('#ffe0b0', 2), 16, m=Matrix.Translation((11.0, 22.6, CEIL - .42)))
    b.tube([(11.0, 22.6, CEIL), (11.0, 22.6, CEIL - .3)], .005, m['dark'], 6)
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
        for j in range(3):
            b.box(x1 + .19, x1 + .50, 23.95 + j * .30, 24.20 + j * .30, z + .022, z + .022 + (.24, .32, .20)[(j + k) % 3], kit.cardboard(('#a37a52', '#8f6a48', '#b58c62')[(j * 2 + k) % 3]), .005)
    b.lathe([(0, 0), (.13, 0), (.155, .26), (.165, .265), (.165, .28), (.15, .28), (.125, .02), (0, .02)], kit.plastic('#3a6a7a'), 26, m=Matrix.Translation((12.3, 25.35, FL)))      # a bucket, its mop, a ladder
    b.tube([(12.3, 25.38, FL + .05), (12.48, 25.72, FL + 1.45)], .011, m['wood'], 8)
    for s_ in (-.17, .17):
        b.tube([(12.15 + s_, 23.98, FL), (12.15 + s_ * .8, 23.86, FL + 1.75)], .015, m['galv'], 8)
    for i in range(6):
        b.box(11.99 + i * .004, 12.31 - i * .004, 23.955 - i * .019, 23.985 - i * .019, FL + .24 + i * .27, FL + .262 + i * .27, m['galv'], .003)
    b.light((11.2, 24.8, CEIL - .25), 80, (1.0, .84, .62), .2)
    b.box(10.9, 11.5, 24.76, 24.84, CEIL - .07, CEIL - .01, kit.emissive('#fff0d0', 1.6), .01)
    # the machine on the counter: a console with six lit balls in their wells, its dome light and its dial
    b.box(7.70, 8.18, 22.58, 23.08, zt, zt + .10, m['white'], .022)
    b.box(8.06, 8.18, 22.58, 23.08, zt + .08, zt + .46, m['white'], .022)
    b.box(8.050, 8.064, 22.63, 23.03, zt + .17, zt + .41, kit.emissive('#8fc4c8', .8), .004)
    for k_ in range(4):
        b.box(8.046, 8.052, 22.66 + k_ * .09, 22.72 + k_ * .09, zt + .21, zt + .24 + .035 * ((k_ * 5) % 4), kit.emissive('#f0e4c8', .8), .001)
    b.box(7.695, 7.705, 22.64, 23.02, zt + .03, zt + .07, m['red'], .002)
    b.lathe([(.045, 0), (.042, .03), (.025, .052), (0, .058)], kit.emissive('#f0705c', 1.1), 24, m=Matrix.Translation((8.12, 22.83, zt + .46)))
    for i in range(2):
        for j in range(3):
            M = Matrix.Translation((7.79 + i * .125, 22.68 + j * .145, zt + .135))
            a_ = np.linspace(-math.pi / 2, math.pi / 2, 21)
            pr = [(.042 * math.cos(t), .042 * math.sin(t)) for t in a_]
            b.lathe([(.052, -.036), (.052, -.030), (.044, -.030)], m['steel'], 24, m=M)
            b.lathe(pr[:10] , m['white'], 24, m=M, sharp=80), b.lathe(pr[9:12], m['dark'], 24, m=M, sharp=80), b.lathe(pr[11:], m['red'], 24, m=M, sharp=80)
    # drawn sheets over the cabinet side and small notices, price cards on the shelves
    framed(b, c, P['aid'], 'y', (x1 - .001, 21.80, 1.62), .32, .46, -1)
    framed(b, c, P['chart'], 'x', (7.40, y0, 1.50), .92, .60, 1)
    for i, x in enumerate((5.98, 6.16, 6.31)):
        quad(c, 'center_notice', P[('card', 'leafy', 'aid')[i]], (x + .12, y0 + .004, 1.50 + .05 * (i % 2)), (-.13, 0, 0), (0, 0, .19))
    for y in (22.75, 23.55, 24.35):                                          # three opal globes over the counter
        b.lathe([(0, 0), (.05, 0), (.045, .03), (.012, .04), (0, .04)][::-1] and [(.05, 0), (.045, -.03), (.012, -.04), (0, -.04)][::-1], m['dark'], 20, m=Matrix.Translation((7.95, y, CEIL)))
        b.tube([(7.95, y, CEIL - .03), (7.95, y, 2.92)], .004, m['dark'], 6)
        b.lathe([(0, -.13)] + [(.13 * math.cos(a), .13 * math.sin(a)) for a in np.linspace(-1.45, 1.25, 16)] + [(.036, .128), (0, .128)], kit.emissive('#ffd09a', 1.0, .15), 28, m=Matrix.Translation((7.95, y, 2.76)), sharp=80)
        b.light((7.95, y, 2.58), 17, (1.0, .66, .38), .12)
        b.lathe([(.040, .115), (.042, .15), (.012, .17), (0, .17)], m['steel'], 20, m=Matrix.Translation((7.95, y, 2.76)))
    M = Matrix.Translation((5.06, y0 + .10, FL + .42))                      # an extinguisher on its hook, by the service door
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
    ob = b.done(coll=c)
    f = dict(coll=c)
    kit.potted_plant(1.05, .17, kind='bush', pot='#c8bcae', at=(5.34, y0 + .52, FL), seed=3, **f)
    kit.potted_plant(1.15, .18, kind='bush', pot='#8a3a30', at=(8.98, y0 + .50, FL), seed=8, **f)
    kit.potted_plant(.42, .08, kind='bush', pot='#d8ccc0', at=(8.10, 24.42, zt), seed=12, **f)
    kit.potted_plant(.40, .08, kind='bonsai', pot='#3a4a5a', at=(6.1, y1 - .17, FL + .615), seed=5, **f)
    kit.potted_plant(.50, .09, kind='bush', pot='#c8a070', flowers='#e07a7a', at=(6.95, y1 - .17, FL + .615), seed=6, **f)
    kit.potted_plant(.45, .09, kind='tall', pot='#b85a48', at=(8.5, y1 - .17, FL + .615), seed=7, **f)
    kit.wooden_door(.74, 2.12, style='half', mat=m['red_wood'], glass_mat=kit.glass(kind='frosted'), at=(x1, 25.335, FL), face='-X', **f)
    return ob


# ------------------------------------------------------------------------------------------------ far side, back, roof
def far_and_back(c):
    m = mats()
    f = dict(coll=c, face='+Y')
    for x0, z0, x1, z1 in FWIN:
        kit.window(x1 - x0, z1 - z0, 2 if x1 - x0 < 1.62 else 3, 1, frame=m['frame'], glass_mat=m['glass2'], at=((x0 + x1) / 2, YF, z0), sliding=False, curtain='#a8654a' if x0 > 10 else None, **f)
    kit.awning(3.75, .5, .22, '#7a1a28', at=(7.42, YF + .002, 2.86), valance=.12, seed=2, **f)
    kit.pipes([[(0, -.06, .18), (0, -.06, 4.30)]], r=.045, mat=m['galv'], at=(9.72, YF, 0), **f)
    kit.vent(.32, .32, at=(12.2, YF + .002, 3.4), **f)
    g = kit.Build('center_far_sign', 13)
    emblem(g, Matrix.Translation((11.1, YF + .03, 3.52)) @ Matrix.Rotation(math.pi, 4, 'Z') @ Matrix.Rotation(math.pi / 2, 4, 'X'), .42, .035)
    g.box(11.0, 11.2, YF, YF + .035, 3.35, 3.7, m['dsteel'], .004)
    g.box(4.98, 5.44, YF + .002, YF + .06, 1.30, 1.96, m['dsteel'], .008)        # a glazed notice case
    g.box(5.02, 5.40, YF + .055, YF + .064, 1.34, 1.92, kit.cardboard('#9a8a70'), .002)
    for x_, z_, w_, h_, q_ in ((5.05, 1.62, .15, .24, '#e0d6c4'), (5.23, 1.66, .13, .20, '#c8584a'), (5.06, 1.38, .18, .19, '#7a9aa0'), (5.27, 1.40, .10, .20, '#e6c88a')):
        g.box(x_, x_ + w_, YF + .063, YF + .066, z_, z_ + h_, kit.cardboard(q_), .0005)
    g.box(5.02, 5.40, YF + .072, YF + .076, 1.34, 1.92, m['glass2'], 0)
    g.done(coll=c)
    kit.wall_lamp('cone', at=(5.21, YF + .002, 2.45), watts=11, **f)
    kit.wall_lamp('cone', at=(11.1, YF + .002, 4.18), watts=11, reach=.30, **f)
    kit.pipes([[(4.2, -.035, 4.02), (-1.5, -.035, 4.02)], [(3.49, -.035, 4.02), (3.49, -.035, 2.6)]], r=.012, at=(8.7, YF, 0), **f)
    b = dict(coll=c, face='+X')
    y0, z0, y1, z1 = BDOOR
    kit.wooden_door(y1 - y0, z1 - .26, style='half', mat=kit.painted_metal('#4a3038', streaks=.5), lit='#e8a868', at=(XB, (y0 + y1) / 2, .26), **b)
    kit.step(1.25, .42, .13, at=(XB, (y0 + y1) / 2, .135), **b)
    kit.wall_lamp('cone', at=(XB + .002, y1 + .25, 2.5), watts=14, **b)
    for q0, r0, q1, r1 in BWIN:
        kit.window(q1 - q0, r1 - r0, 2, 1, frame=m['dsteel'], glass_mat=m['glass'], at=(XB, (q0 + q1) / 2, r0), curtain='#8a5a4a', hood=True, **b)
    kit.awning(1.25, .6, .18, '#7a1a28', at=(XB + .002, (y0 + y1) / 2, 2.72), valance=.10, **b)
    kit.ac_unit(colour=m['ac'], stand='feet', at=(XB + .08, 24.45, .20), seed=5, **b)
    kit.ac_unit(.72, .5, .28, colour=m['ac'], at=(XB, 23.35, 3.0), seed=6, **b)
    kit.pipes([[(0, -.05, .5), (0, -.05, 1.0), (.72, -.05, 1.0), (.72, -.05, 3.9)], [(.10, -.05, .5), (.10, -.05, .92), (.80, -.05, .92), (.80, -.05, 3.9)]], r=.02, mat=m['galv'], at=(XB, 24.95, 0), **b)
    kit.pipes([[(0, -.06, .18), (0, -.06, 4.30)]], r=.045, mat=m['galv'], at=(XB, YN + .22, 0), **b)
    kit.pipes([[(0, -.14, 2.3), (0, -.14, 4.9), (0, .1, 5.15), (0, .1, 5.55)]], r=.085, elbow=.18, mat=m['galv'], at=(XB, 25.85, 0), **b)
    kit.electric_meter(at=(XB + .002, 23.55, 1.75), **b)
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
        b.box(p, q, r, s, ZR - .01, ZR + .13, m['membrane'], .012)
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
        b.box(x0, x1, yy, yy + .05, ZR + .003, ZR + .008, m['membrane'], .002)
    b.tube(kit.bend_path([(9.0, 24.3, ZR + .05), (9.0, 25.5, ZR + .05), (10.2, 25.5, ZR + .05), (10.2, 25.5, ZR - .02)], .08), .020, m['galv'], 10)
    for p in ((9.0, 24.7), (9.0, 25.2), (9.5, 25.5)):
        b.box(p[0] - .05, p[0] + .05, p[1] - .05, p[1] + .05, ZR, ZR + .032, m['step'], .005)
    b.cyl((5.9, y1 - .24, ZR), .09, .012, m['dsteel'], seg=20)
    b.cyl((11.9, y0 + .28, ZR), .09, .012, m['dsteel'], seg=20)
    ob = b.done(coll=c)
    f = dict(coll=c)
    kit.ac_unit(.92, .72, .34, colour=m['ac'], stand=None, at=(7.35, 24.12, ZR + .09), face='-Y', seed=7, **f)
    kit.ac_unit(.92, .72, .34, colour=m['ac'], stand=None, at=(8.42, 24.12, ZR + .09), face='-Y', seed=8, **f)
    kit.pipes([[(7.9, 24.0, ZR + .25), (8.0, 24.3, ZR + .25), (8.0, 24.3, ZR + .05), (9.0, 24.3, ZR + .05)]], r=.018, mat=m['galv'], **f)
    return ob


def build():
    c = bpy.data.collections.new('center')
    bpy.context.scene.collection.children.link(c)
    shell(c), drips(c), awning(c), door(c), wall_lights(c), sign(c), alley(c), ground(c), screen(c)
    furnish(c, hall(c))
    far_and_back(c), roof(c)
    return c


# ------------------------------------------------------------------------------------------------ the stand-in street, for the stills
def context(front):
    """the neighbours, roughly: for the light they stop and the painted view they close. Never exported."""
    c = bpy.data.collections.new('context_front' if front else 'context_free')
    bpy.context.scene.collection.children.link(c)
    b = kit.Build('ctx', 20)
    pv = mats()['pave']
    w, l = .30, .60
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
        ms, wn = [kit.plaster(h_, splash=0) for h_ in ('#1c1828', '#241a2c', '#16141f')], kit.emissive('#d08a5a', .7)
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
        g.sheet(lambda u, v: ((u - .5) * 130 + 8, (v - .5) * 130 + 23, 0 * u - .004), 1, 1, kit.surface('ctx_asphalt', kit.hexcol('#4a4854'), rough=.95, spec=.12, bump=.5, wear=0, grime=0, streaks=0, splash=0, vary=.4), edge=False)
        g.done(coll=c)
        for y_ in range(-2, 6):
            kit.marking(.13, 4.4, at=(1.9, 14.5 + y_ * 4.5 if y_ < 3 else 200, 0), coll=c)
        for x_ in range(6):
            kit.marking(.42, 2.6, at=(-2.2 + x_ * .82, 29.4, 0), coll=c)
    return c


SHOTS = {  # name: (eye, target, lens, size)
    'close': ((1.0, 17.6, 1.75), (5.25, 23.0, 2.85), 26, (1280, 960)),
    'door': ((2.35, 22.1, 1.62), (5.6, 24.2, 1.62), 24, (1280, 960)),
    'hall': ((4.95, 22.0, 1.95), (8.4, 24.4, 1.35), 19, (1280, 900)),
    'hall2': ((9.15, 25.5, 2.1), (5.6, 22.6, 1.30), 19, (1280, 900)),
    'office': ((11.75, 23.45, 2.05), (10.45, 21.75, 1.10), 17, (1120, 800)),
    'store': ((12.25, 24.15, 1.95), (10.0, 25.0, 1.10), 18, (1120, 800)),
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
    only = (val('--only') or 'front,close,door,hall,hall2,office,store,sign,alley,back,far,roof').split(',')
    pre = '--preview' in a
    kit.new_scene()
    mats.m = None
    kit.painting_camera()
    part = build()
    print('bounds', *kit.bounds(part))
    if '--glb' in a:
        kit.export_glb(part, val('--glb', os.path.join(kit.ASSETS, 'world_parts', 'center.glb')))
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
        kit.evening_light(.95, 1.5, 1.2)
        cn = context(False)
        for n in rest:
            e, t, l, s = SHOTS[n]
            kit.shot(os.path.join(out, n + '.png'), kit.view_camera(e, t, l), s, .5 if pre else .875, samples=16 if pre else 28, preview=True)
    if val('--blend'):
        bpy.ops.wm.save_as_mainfile(filepath=val('--blend'))


if __name__ == '__main__':
    main()
