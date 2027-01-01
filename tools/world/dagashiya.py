"""The old sweet shop (だがし): the whole ground floor of the red house at the street's left, in 3D: its front as painted, the
shop behind it thing by thing as the painting shows it through the door, the rest of the room, the back room, the yard side.

    blender -b --factory-startup -P tools/world/dagashiya.py -- [--proofs DIR] [--only front,close,...] [--fast] [--glb]
        --proofs DIR: front, compare, interior, close, inside, backroom, back, views (stand-ins of the neighbours are
        read from --ctx DIR, *.glb, for the stills only: the drinks machines', the old lady's); --glb: writes assets/world_parts/dagashiya.glb

THE BOX: x -10.90 .. -5.40, y 9.38 .. 13.70, z 0.15 .. 2.45 (kit's axes: x right, y ahead, z up, metres). Out of it: the sign
and its navy band, as painted over the door (x -5.42 .. -5.28, y 9.17 .. 10.87, z 2.21 .. 2.75), the corner post (y 9.31).

FOR THE OLD LADY, who is made elsewhere. The painting's shop, read at life size, is deeper than the house (its counter would be
15 m ahead, in the next building's yard); here it is the same picture brought nearer by K = 0.863 about the painting's eye
(0, 0, 1.41), which changes nothing on the screen. Her place (columns 184-223, rows 617-655), left empty:
    the counter's top     z 0.859, its front edge y 12.58, its back edge y 13.05, x -7.10 .. -5.56
    the floor under her   z 0.323 (a low platform behind the counter, y 13.05 .. 13.41); the shop's floor z 0.27
    her seat              middle (-6.81, 13.20), its top z 0.68 (the platform + 0.36)
    from her own file     every point p of hers goes to (0, 0, 1.41) + 0.863 (p - (0, 0, 1.41)): her (-7.896, 15.30, 0) then
                          stands at (-6.814, 13.204), her floor 0.15 on the platform, her folded hands on the counter

WHAT THE PAINTING SHOWS THROUGH THE DOOR (columns, rows) and what it is here: see GOODS and the functions named after them.
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.dont_write_bytecode = True
import bmesh  # noqa: E402
import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402
import kit  # noqa: E402

F, EYE = kit.F, kit.EYE
PART = 'dagashiya'
OUT = os.path.join(kit.ROOT, 'assets', 'world_parts', 'dagashiya.glb')
XF, XB, YN, YF, Z0, ZT = -5.42, -10.90, 9.38, 13.70, .15, 2.45
FL, CEIL = .27, 2.41                      # the shop's floor, its ceiling
XP = -8.70                                # the partition of the back room
YS, YW = 13.41, 13.58                     # the far shelves' front, the far wall
DC = 12.58                                # the counter's front edge
TAU = 2 * math.pi
R = random.Random(20)
T, Rz = Matrix.Translation, lambda d: Matrix.Rotation(math.radians(d), 4, 'Z')
Rx, Ry = (lambda d: Matrix.Rotation(math.radians(d), 4, 'X')), (lambda d: Matrix.Rotation(math.radians(d), 4, 'Y'))


def X(c, d):
    return (c - 700) * d / F


def Z(r, d):
    return EYE + (615 - r) * d / F


def Yc(c, x=XF):                          # the depth, on the front's plane, of a column
    return F * x / (c - 700)


# ===================================================================================================================== materials
def sweet(c, rough=.38, coat=.25, emit=0.0, metal=0.0):
    """smooth painted, printed or sugary things: one colour, a little of its own tone each"""
    col = kit.colour(c)

    def make(mt, g):
        tn = g.n('ShaderNodeAttribute', attribute_name='ktone').outputs['Fac']
        p = g.n('ShaderNodeAttribute', attribute_name='kc').outputs['Vector']
        k = g.m('ADD', .80, g.m('MULTIPLY', tn, .40))
        k = g.m('MULTIPLY', k, g.step(g.noise(p, 70, 3), .3, .7, .90, 1.08))
        cc = g.v('SCALE', col, k)
        ins = {'Base Color': cc, 'Roughness': rough, 'Coat Weight': coat, 'Coat Roughness': .12, 'Metallic': metal}
        if emit:
            ins.update({'Emission Color': col, 'Emission Strength': emit})
        b = g.n('ShaderNodeBsdfPrincipled', ins)
        g.nt.links.new(b.outputs[0], g.n('ShaderNodeOutputMaterial').inputs[0])
        mt.diffuse_color = (*col, 1)
        mt['kit_colour'], mt['kit_rough'], mt['kit_metal'] = col, rough, metal
        if emit:
            mt['kit_emit'] = [v * emit for v in col]
    return kit._cached('sweet', (col, rough, coat, emit, metal), make)


WORDS = ('あめ', 'ガム', 'チョコ', 'きなこ', 'ラムネ', 'くじ', 'せんべい', 'もち', 'こんぺい', 'カルメラ')


def jar_glass(tint='#ffffff', k=1.0, f0=.035):
    """a jar's or a bottle's thin glass: the light goes through, a bright edge, one sharp reflection"""
    col = kit.colour(tint)

    def make(mt, g):
        fc = g.n('ShaderNodeLayerWeight', {'Blend': .5}).outputs['Facing']
        f = g.m('ADD', f0, g.m('MULTIPLY', g.m('POWER', fc, 3.0), .75 * k))
        tr = g.n('ShaderNodeBsdfTransparent', {'Color': col}).outputs[0]
        gl = g.n('ShaderNodeBsdfGlossy', {'Color': (1, .97, .92), 'Roughness': .06}).outputs[0]
        s = g.n('ShaderNodeMixShader', {0: f, 1: tr, 2: gl}).outputs[0]
        if k > .5:                                                              # (the thick of the glass at its outline takes the light)
            du = g.n('ShaderNodeBsdfDiffuse', {'Color': tuple(.75 * v for v in col)}).outputs[0]
            s = g.n('ShaderNodeMixShader', {0: g.m('MULTIPLY', g.m('POWER', fc, 5.0), .55), 1: s, 2: du}).outputs[0]
        g.nt.links.new(s, g.n('ShaderNodeOutputMaterial').inputs[0])
        mt.diffuse_color = (*col, .25)
        mt['kit_colour'], mt['kit_rough'], mt['kit_metal'], mt['kit_glass'] = col, .05, 0.0, 'clear'
    return kit._cached('jarglass', (col, k, f0), make)


def paper_pane(k=1.0):
    """the yard's frosted panes: from outside, the back room's lamp in them, hotter at their heart; from inside, the last blue of the dusk"""
    def make(mt, g):
        geo = g.n('ShaderNodeNewGeometry')
        p, a = geo.outputs['Position'], g.n('ShaderNodeAttribute', attribute_name='kedge')
        d = g.sep(a.outputs['Vector'])
        e = g.m('MINIMUM', g.m('MINIMUM', d[0], d[1]), g.m('MINIMUM', d[2], a.outputs['Alpha']))
        out = g.step(g.v('DOT_PRODUCT', geo.outputs['Normal'], g.v('SUBTRACT', p, (-9.7, 11.6, 1.5))), -.05, .05)
        z = g.step(g.sep(p)[2], 1.05, 2.0, .55, 1.25)
        h = g.step(g.v('LENGTH', g.v('SUBTRACT', p, (-10.6, 12.5, 1.85))), 1.6, .2, .45, 1.15)
        c = g.noise(p, 7, 4, .6)
        w = g.m('MULTIPLY', g.m('MULTIPLY', g.step(e, 0, .12, .45, 1.0), g.m('MULTIPLY', z, h)), g.step(c, .3, .7, .82, 1.1))
        # what stands behind them: the gathered curtains at both sides, the bottles on the sill
        x_, y_, z_ = g.sep(p)[:3]
        sh = None
        for on, u, half in ((g.m('LESS_THAN', x_, -10.80), g.m('SUBTRACT', y_, 12.44), .55), (g.m('GREATER_THAN', y_, 13.60), g.m('SUBTRACT', x_, -9.98), .35)):
            off = g.m('MULTIPLY', g.m('GREATER_THAN', g.m('ABSOLUTE', u), half + .03), 1.0)                # (the door's own panes: none)
            edge = g.m('ADD', half * .46, g.m('MULTIPLY', g.step(z_, 1.15, 1.9), half * .18))
            cur = g.step(g.m('ABSOLUTE', u), edge, g.m('ADD', edge, .035))
            fold = g.m('ADD', .30, g.m('MULTIPLY', g.m('SINE', g.m('MULTIPLY', u, 150.0)), .10))
            m_ = g.m('MULTIPLY', g.m('MULTIPLY', cur, on), g.m('SUBTRACT', 1.0, off))
            f_ = g.m('SUBTRACT', 1.0, g.m('MULTIPLY', m_, g.m('SUBTRACT', 1.0, fold)))
            sh = f_ if sh is None else g.m('MULTIPLY', sh, f_)
        for yc_, w_, h_, neck in ((12.33, .034, .17, .25), (12.245, .030, .15, .22), (12.60, .042, .09, .09), (12.70, .034, .19, .27)):
            dy_ = g.m('ABSOLUTE', g.m('SUBTRACT', y_, yc_))
            body = g.m('MULTIPLY', g.step(dy_, w_ + .022, w_ - .014), g.step(z_, 1.135 + h_ + .03, 1.135 + h_ - .03))
            nk = g.m('MULTIPLY', g.step(dy_, .026, .004), g.step(z_, 1.135 + neck + .02, 1.135 + neck - .02))
            m_ = g.m('MULTIPLY', g.m('MAXIMUM', body, nk), g.m('LESS_THAN', x_, -10.80))
            sh = g.m('MULTIPLY', sh, g.m('SUBTRACT', 1.0, g.m('MULTIPLY', m_, .55)))
        w = g.m('MULTIPLY', w, sh)
        warm = g.v('SCALE', kit.emit_colour('#dca050'), g.m('MULTIPLY', w, k))
        cool = g.v('SCALE', (.020, .024, .075), g.m('MULTIPLY', z, g.step(c, .3, .7, .7, 1.2)))
        b = g.n('ShaderNodeBsdfPrincipled', {'Base Color': (.10, .10, .14), 'Roughness': .32, 'Emission Color': g.mix(out, cool, warm), 'Emission Strength': 1.0})
        g.nt.links.new(b.outputs[0], g.n('ShaderNodeOutputMaterial').inputs[0])
        mt.diffuse_color = (.9, .7, .4, 1)
        mt['kit_colour'], mt['kit_rough'], mt['kit_metal'], mt['kit_emit'] = (.3, .25, .2), .4, 0.0, [v * .6 * k for v in kit.emit_colour('#dca050')]
    return kit._cached('paper_pane', (k,), make)


def pane():
    """the door's sheet of glass: clear, dusty along its frame, a breath of dust across"""
    def make(mt, g):
        a = g.n('ShaderNodeAttribute', attribute_name='kedge')
        d = g.sep(a.outputs['Vector'])
        p = g.n('ShaderNodeNewGeometry').outputs['Position']
        e = g.m('MINIMUM', g.m('MINIMUM', d[0], d[1]), g.m('MINIMUM', d[2], a.outputs['Alpha']))
        e = g.m('ADD', e, g.m('MULTIPLY', g.noise(p, 14, 4, .7), .05))
        f = g.m('ADD', g.step(e, .035, .004, 0, .07), g.step(g.noise(g.v('MULTIPLY', p, (1, 2, 5)), 3, 5, .7), .5, .9, .0, .07))
        tr = g.n('ShaderNodeBsdfTransparent', {'Color': (.97, .97, .98)}).outputs[0]
        gl = g.n('ShaderNodeBsdfGlossy', {'Color': (1, 1, 1), 'Roughness': .03}).outputs[0]
        du = g.n('ShaderNodeBsdfDiffuse', {'Color': (.30, .27, .26)}).outputs[0]
        s = g.n('ShaderNodeMixShader', {0: .007, 1: tr, 2: gl}).outputs[0]
        s = g.n('ShaderNodeMixShader', {0: f, 1: s, 2: du}).outputs[0]
        q = g.sep(p)
        w = g.m('ADD', g.m('MULTIPLY', q[1], 1.0), g.m('MULTIPLY', q[2], .55))
        band = g.m('ADD', g.m('MULTIPLY', g.step(w, 10.38, 10.48), g.step(w, 10.62, 10.52)), g.m('MULTIPLY', g.step(w, 10.62, 10.66), g.step(w, 10.72, 10.68)))
        em = g.n('ShaderNodeEmission', {'Color': (.45, .50, .80), 'Strength': .30}).outputs[0]
        s = g.n('ShaderNodeMixShader', {0: g.m('MULTIPLY', band, .007), 1: s, 2: em}).outputs[0]        # (two slant gleams of the evening)
        g.nt.links.new(s, g.n('ShaderNodeOutputMaterial').inputs[0])
        mt.diffuse_color = (.95, .95, 1, .2)
        mt['kit_colour'], mt['kit_rough'], mt['kit_metal'], mt['kit_glass'] = (.95, .95, 1), .05, 0.0, 'clear'
    return kit._cached('pane', 1, make)


def glint(k=.5):
    """the lamp's long reflection down a jar"""
    def make(mt, g):
        d = g.sep(g.n('ShaderNodeAttribute', attribute_name='kedge').outputs['Vector'])
        tr = g.n('ShaderNodeBsdfTransparent').outputs[0]
        em = g.n('ShaderNodeEmission', {'Color': (1.0, .84, .62), 'Strength': 1.1}).outputs[0]
        up = g.m('MINIMUM', d[2], g.n('ShaderNodeAttribute', attribute_name='kedge').outputs['Alpha'])
        f = g.m('MULTIPLY', g.m('MULTIPLY', g.step(g.m('MINIMUM', d[0], d[1]), 0.0, .006), g.step(up, 0.0, .035)), k)
        g.nt.links.new(g.n('ShaderNodeMixShader', {0: f, 1: tr, 2: em}).outputs[0], g.n('ShaderNodeOutputMaterial').inputs[0])
        mt.diffuse_color = (1, .9, .8, .4)
        mt['kit_colour'], mt['kit_rough'], mt['kit_metal'], mt['kit_glass'] = (1, .9, .8), .1, 0.0, 'clear'
    return kit._cached('glint', (k,), make)


def sign_face():
    """the lit acrylic: warm, hot behind the letters, duller to its ends, a fine uneven grain, as painted"""
    hot, mid, low = (kit.display_to_scene([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]) for h in ('ffc084', 'e68654', '84403a'))

    def make(mt, g):
        q = g.sep(g.n('ShaderNodeNewGeometry').outputs['Position'])
        u = g.m('DIVIDE', g.m('SUBTRACT', q[1], 9.99), .78)
        v = g.m('DIVIDE', g.m('SUBTRACT', q[2], 2.47), .24)
        d = g.m('SQRT', g.m('ADD', g.m('MULTIPLY', u, u), g.m('MULTIPLY', g.m('MULTIPLY', v, v), .55)))
        n = g.noise(g.n('ShaderNodeNewGeometry').outputs['Position'], 95, 2, .7)
        d = g.m('ADD', d, g.m('MULTIPLY', g.m('SUBTRACT', n, .5), .28))
        c = g.ramp(d, [(0, hot), (.34, hot), (.66, mid), (1.0, low)])
        b = g.n('ShaderNodeBsdfPrincipled', {'Base Color': (.10, .05, .03), 'Roughness': .3, 'Emission Color': c, 'Emission Strength': .98, 'Specular IOR Level': .1})
        g.nt.links.new(b.outputs[0], g.n('ShaderNodeOutputMaterial').inputs[0])
        mt.diffuse_color = (*[min(1, v) for v in mid], 1)
        mt['kit_colour'], mt['kit_rough'], mt['kit_metal'], mt['kit_emit'] = (.4, .25, .16), .3, 0.0, list(mid)
    return kit._cached('dagashi_face', 1, make)


def mats():
    wood = lambda c, **k: kit.varnished_wood(c, **dict(dict(grime=.5, streaks=0, splash=0), **k))
    return dict(
        navy=kit.painted_wood((.0015, .032, .070), under='#3c4c78', flakes=.16, rough=.70, spec=.25, wear=.62, grime=.8, splash=.7),
        post=kit.painted_wood('#8a92c4', under='#a09ab0', flakes=.10, wear=.35, grime=.4, splash=.2),
        violet=kit.painted_wood((.012, .055, .215), under='#3c4c90', flakes=.05, wear=.3, grime=.3),
        navyb=kit.painted_wood((.008, .034, .165), under='#1a2448', flakes=.05, wear=.25, grime=.5),
        band=kit.painted_wood((.003, .008, .035), under='#3a3c50', flakes=.08, wear=.3),
        corner=kit.painted_wood('#57464e', under='#4a3e46', flakes=.08, wear=.25),
        red=kit.painted_wood((165, 150, 210, 230), under='#5c4440', flakes=.07, wear=.22, tone=.75, streaks=.45, grime=1.0, splash=1.0, bump=.7),
        redlow=kit.painted_wood(kit.albedo((165, 150, 210, 230), .80), under='#4a3a38', flakes=.22, wear=.3, tone=.7, streaks=.6, grime=1.0, splash=1.0, bump=.8),
        redpale=kit.painted_wood(kit.albedo((165, 150, 210, 230), 1.12), under='#7a6a64', flakes=.14, wear=.3, tone=.6, streaks=.4, grime=.9, splash=1.0, bump=.8),
        red2=kit.aged_boards('#6a4f4c', streaks=.8, splash=.8),
        shelf=wood('#7c4c30', vary=.35), shelf2=wood('#5e331b', vary=.4), dark=wood('#24110a', vary=.4, coat=.1, rough=.75),
        slat=wood('#5f3120', vary=.45, tone=.5), slatgap=wood('#1c0c06', coat=0, rough=.8), top=wood('#ad7450', vary=.3),
        floor=wood('#956047', vary=.42, tone=.50, coat=.5, coat_rough=.24, rough=.42, rough_var=.45, flakes=.10, wear=.30, wear_width=.002, wear_col=(.30, .155, .092), grime=.6), floor2=wood('#704632', vary=.42, tone=.5, coat=.4, coat_rough=.3, rough=.5, rough_var=.4, wear=.3, wear_width=.002, grime=.8), sill=wood('#22130a', vary=.4), dusk1=wood('#33190d', vary=.4, coat=.1, rough=.75), dusk2=wood('#45230f', vary=.4, coat=.1, rough=.7), backs=wood('#2e160b', vary=.4, coat=.1, rough=.7), nose=wood('#53301a', vary=.4),
        beam=wood('#33200f', rough=.6, coat=.2), ceil=wood('#20160f', rough=.85, coat=0, vary=.5, tone=.6), edge=wood('#7c4b2e', vary=.35, wear=.8), wall=wood('#6c452f', vary=.45, tone=.7, coat=.1, rough=.7, grime=.8), crate=kit.aged_boards('#e39c6a', vary=.35, grime=.4, streaks=0, splash=0),
        oldwood=kit.aged_boards('#6a5142', streaks=.4, splash=.9, grime=.9), crate2=kit.aged_boards('#f0c08c', vary=.25, grime=.1, streaks=0, splash=0), plaster=kit.plaster('#b8a07c', streaks=.35, vary=.15, grime=.8, flakes=.10, wear_col=(.22, .15, .09)), tatami=kit.surface('tatami', kit.hexcol('#b0a468'), grain='brushed', vary=.30, rough=.85, bump=.9, wear=0, streaks=0, splash=0, grime=.4), heri=kit.fabric('#2c3a2c', thin=0),
        brass=kit.bare_metal('#b88a48'), steel=kit.bare_metal('#c6c2ba', rough=.26), iron=kit.painted_metal('#2b2725', grime=.4),
        cream=kit.painted_metal('#cfc4ac', grime=.4), glass=jar_glass('#fbfbfc', .03, .006), jar=jar_glass('#ffffff', 1.35), jarrim=jar_glass('#f4f8f6', 1.3, .16), lid=sweet('#d2c9bd', .15, 1.0, 0, .25), paper=kit.cardboard('#a5815c', vary=.06),
        cord=sweet('#c9a674', .9, 0), black=sweet('#17100e', .5), white=sweet('#efe4d2', .45), conc=kit.concrete('#57505c'),
        straw=kit.fabric('#c08a48', thin=0, bump=1.0), card=kit.cardboard('#a9773f'))


# ===================================================================================================================== small shapes
def uvball(seg=10, rings=6, stripe=0, bump=0.0):
    """a unit ball: (vertices, [faces of each slot], normals); stripe: that many bands of the second slot"""
    v, n = [], []
    for i in range(rings + 1):
        a = math.pi * i / rings
        for j in range(seg):
            b = TAU * j / seg
            p = (math.sin(a) * math.cos(b), math.sin(a) * math.sin(b), math.cos(a))
            k = 1 + bump * (1 if (i + j) % 2 else -1)
            v.append([q * k for q in p])
            n.append(p)
    fs = ([], [])
    for i in range(rings):
        for j in range(seg):
            a, b = i * seg + j, i * seg + (j + 1) % seg
            c, d = b + seg, a + seg
            fs[1 if stripe and (j * stripe * 2 // seg) % 2 else 0].append([a, d, c] if i == 0 else [a, d, b] if i == rings - 1 else [a, d, c, b])
    return np.array(v), fs, np.array(n)


def uvcyl(seg=8, prof=((0, 0), (.9, 0), (1, .1), (1, .9), (.9, 1), (0, 1)), stripe=0):
    """a turned unit solid along z"""
    v, n = [], []
    for i, (r, z) in enumerate(prof):
        a, b = prof[max(0, i - 1)], prof[min(len(prof) - 1, i + 1)]
        q = np.array([b[1] - a[1], -(b[0] - a[0])], float)
        q /= max(1e-6, np.linalg.norm(q))
        for j in range(seg):
            t = TAU * j / seg
            v.append((r * math.cos(t), r * math.sin(t), z))
            n.append((q[0] * math.cos(t), q[0] * math.sin(t), q[1]))
    fs = ([], [])
    for i in range(len(prof) - 1):
        for j in range(seg):
            a, b = i * seg + j, i * seg + (j + 1) % seg
            f = [a, b, b + seg, a + seg]
            if prof[i][0] == 0:
                f = [a, b + seg, a + seg]
            elif prof[i + 1][0] == 0:
                f = [a, b, a + seg]
            fs[1 if stripe and (i + j) % 2 else 0].append(f)
    return np.array(v), fs, np.array(n)


def uvring(seg=12, sec=7, r=.36):
    v, n = [], []
    for i in range(seg):
        a = TAU * i / seg
        for j in range(sec):
            b = TAU * j / sec
            d = (math.cos(b) * math.cos(a), math.cos(b) * math.sin(a), math.sin(b))
            v.append(((1 - r) * math.cos(a) + r * d[0], (1 - r) * math.sin(a) + r * d[1], r * d[2]))
            n.append(d)
    f = [[i * sec + j, (i + 1) % seg * sec + j, (i + 1) % seg * sec + (j + 1) % sec, i * sec + (j + 1) % sec] for i in range(seg) for j in range(sec)]
    return np.array(v), (f, []), np.array(n)


BALL, STRIPED, LUMP, STAR = uvball(), uvball(12, 6, 4), uvball(8, 5, 0, .10), uvball(10, 7, 0, .13)
_v, _f, _n = uvball(12, 8)
_q = _v / np.maximum((np.abs(_v) ** 6).sum(1, keepdims=True) ** (1 / 6), 1e-6)
CUBE = (_q, _f, np.sign(_q) * np.abs(_q) ** 5 / np.linalg.norm(np.abs(_q) ** 5, axis=1, keepdims=True))      # a caramel, its corners soft
LENTIL = (_v * (1, 1, .48), _f, _n)
STICK, TWIST = uvcyl(8), uvcyl(8, tuple((.0 if i in (0, 9) else 1, max(0, min(1, (i - 1) / 7))) for i in range(10)), 1)
COOKIE, RING = uvcyl(14, ((0, 0), (.8, 0), (1, .25), (1, .7), (.8, 1), (0, 1.06))), uvring()
WRAP = uvcyl(9, ((.0, -1.9), (.75, -1.9), (.18, -1.05), (.75, -.75), (1, 0), (.75, .75), (.18, 1.05), (.75, 1.9), (0, 1.9)))


def strew(b, tpl, ms, cols):
    """many copies of a small shape: ms matrices, cols a material (or a pair for the two slots) each"""
    v, fs, n = tpl
    k = len(v)
    groups = {}
    for m, c in zip(ms, cols):
        groups.setdefault(c if isinstance(c, tuple) else (c, c), []).append(np.array(b.M @ m if hasattr(b, 'M') else m))
    keep = b.M.copy()
    b.M = Matrix()
    for (c0, c1), M in groups.items():
        M = np.array(M)
        V = (np.einsum('kij,vj->kvi', M[:, :3, :3], v) + M[:, None, :3, 3]).reshape(-1, 3)
        I = np.linalg.inv(M[:, :3, :3])
        N = np.einsum('kji,vj->kvi', I, n).reshape(-1, 3)
        N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)
        tone = np.repeat([b.r.random() for _ in M], k)
        for f, mt in ((fs[0], c0), (fs[1], c1)):
            if not f:
                continue
            FF = [[q + i * k for q in g] for i in range(len(M)) for g in f]
            fl = np.concatenate([np.asarray(g) for g in FF])
            b.add(V, FF, mt, N[fl], V)
            b.T[-1] = tone
    b.M = keep


def spin(rnd):
    return Rz(rnd.uniform(0, 360)) @ Rx(rnd.uniform(0, 360)) @ Ry(rnd.uniform(0, 360))


def S(*k):
    k = k * 3 if len(k) == 1 else k
    return Matrix.Diagonal((*k, 1))


def paint(b, fn, nu, nv, pal, col, m=None, back=False):
    """a curved surface fn(u, v) whose every little face takes a colour of pal: col(u, v) -> its number (a painted mask, a doll)"""
    U, V = np.meshgrid(np.linspace(0, 1, nu + 1), np.linspace(0, 1, nv + 1), indexing='ij')
    P = np.stack([np.broadcast_to(np.asarray(q, float), U.shape) for q in fn(U, V)], -1)
    n = np.cross(np.gradient(P, axis=0), np.gradient(P, axis=1))
    n /= np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-12)
    uc, vc = np.meshgrid((np.arange(nu) + .5) / nu, (np.arange(nv) + .5) / nv, indexing='ij')
    ix = np.broadcast_to(np.asarray(col(uc, vc), int), uc.shape)
    P, n = P.reshape(-1, 3), n.reshape(-1, 3)
    i = np.arange((nu + 1) * (nv + 1)).reshape(nu + 1, nv + 1)
    q = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1)
    for k, c in enumerate(pal):
        f = q[ix == k]
        if len(f):
            b.add(P, [list(a) for a in f], c, n[f.reshape(-1)], P, m=m, tone=.5)


# ---- flat drawings: lists of (colour, [(x, z), ...]) in a 0..1 card
def el(cx, cz, rx, rz=None, n=18, a0=0, a1=360):
    rz = rx if rz is None else rz
    return [(cx + rx * math.cos(math.radians(a0 + (a1 - a0) * i / n)), cz + rz * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + (a1 - a0 < 360))]


def rc(x0, z0, x1, z1):
    return [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]


def ln(x0, z0, x1, z1, w):
    d = math.hypot(x1 - x0, z1 - z0) or 1
    a, c = -(z1 - z0) / d * w / 2, (x1 - x0) / d * w / 2
    return [(x0 + a, z0 + c), (x0 - a, z0 - c), (x1 - a, z1 - c), (x1 + a, z1 + c)]


def flat(b, shapes, w, h, m=None, y=0.0, step=.0004):
    """a drawing w x h laid in front of y, its bottom middle at the origin"""
    groups, k = {}, 0
    for i, (c, pts) in enumerate(shapes):
        a = sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(pts, pts[1:] + pts[:1]))
        g = groups.setdefault(c, [[], []])
        o = len(g[0])
        g[0] += [((px - .5) * w, y - step * (1 + min(i, 9) * .5), pz * h) for px, pz in pts]
        g[1].append([o + j for j in (range(len(pts)) if a > 0 else range(len(pts) - 1, -1, -1))])
    for c, (v, f) in groups.items():
        b.add(v, f, sweet(c, .6, .05) if isinstance(c, (str, tuple)) else c, m=m, tone=.5)


PLANE = [('#3f6fa0', [(.06, .40), (.40, .52), (.30, .30), (.16, .26)]), ('#c8402c', [(.10, .22), (.80, .66), (.92, .86), (.72, .80), (.06, .34)]),
         ('#c8402c', [(.34, .70), (.52, .58), (.78, .24), (.66, .22)]), ('#e0a83a', [(.34, .70), (.52, .58), (.56, .53), (.36, .66)]),
         ('#3f6fa0', [(.74, .82), (.96, .92), (.90, .74)]), ('#f0e0bc', el(.56, .54, .07)), ('#2a2a38', ln(.08, .12, .30, .24, .03))]
ROBOT = [('#34506c', rc(.36, .70, .64, .88)), ('#22344a', rc(.40, .76, .47, .82)), ('#22344a', rc(.53, .76, .60, .82)), ('#c43a28', rc(.47, .88, .53, .96)),
         ('#3f6484', rc(.30, .38, .70, .68)), ('#c43a28', rc(.42, .46, .58, .58)), ('#f0d070', rc(.46, .50, .54, .54)), ('#2d4c6e', rc(.18, .42, .28, .66)),
         ('#2d4c6e', rc(.72, .42, .82, .66)), ('#c43a28', rc(.17, .34, .29, .41)), ('#c43a28', rc(.71, .34, .83, .41)), ('#2d4c6e', rc(.33, .14, .47, .37)),
         ('#2d4c6e', rc(.53, .14, .67, .37)), ('#22344a', rc(.28, .08, .48, .15)), ('#22344a', rc(.52, .08, .72, .15)), ('#c43a28', el(.12, .88, .05)), ('#c43a28', el(.88, .12, .05))]
TOP = [('#c43a28', el(.5, .46, .36, .15)), ('#e0a83a', el(.5, .49, .28, .11)), ('#4a8a5a', el(.5, .51, .18, .07)), ('#c43a28', [(.18, .42), (.82, .42), (.54, .12), (.46, .12)]),
       ('#e0a83a', [(.30, .30), (.70, .30), (.62, .22), (.38, .22)]), ('#6a3a20', rc(.47, .52, .53, .80)), ('#3f6fa0', el(.5, .80, .06, .03))]
FROG = [('#454e34', el(.5, .42, .36, .30)), ('#e0aa30', el(.5, .34, .20, .20)), ('#5a6236', el(.5, .66, .30, .18)), ('#5a6236', el(.32, .82, .11)), ('#5a6236', el(.68, .82, .11)),
        ('#f4e6c0', el(.32, .83, .065)), ('#f4e6c0', el(.68, .83, .065)), ('#1a1a14', el(.33, .83, .035)), ('#1a1a14', el(.67, .83, .035)), ('#8a2a20', ln(.36, .62, .64, .62, .025)),
        ('#4c5632', rc(.10, .08, .34, .16)), ('#4c5632', rc(.66, .08, .90, .16)), ('#c43a28', el(.12, .92, .05))]
YOYO = [('#c8402c', el(.30, .52, .19, .15)), ('#3f7fa8', el(.68, .62, .19, .15)), ('#e0a83a', el(.58, .28, .19, .15)), ('#f0e0bc', ln(.14, .54, .46, .50, .03)), ('#f0e0bc', ln(.52, .64, .84, .60, .03)),
        ('#c8402c', ln(.42, .30, .74, .26, .03)), ('#8a5a30', ln(.30, .67, .42, .96, .015)), ('#8a5a30', ln(.66, .77, .50, .96, .015)), ('#c43a28', el(.10, .90, .05))]
SUMO = [('#e8b080', el(.5, .44, .34, .30)), ('#e8b080', el(.5, .76, .15, .12)), ('#20181a', el(.5, .87, .11, .06)), ('#3f5f90', rc(.26, .16, .74, .30)), ('#c43a28', rc(.42, .10, .58, .24)), ('#20181a', rc(.43, .76, .47, .78)), ('#20181a', rc(.53, .76, .57, .78))]
MENKO = [('#3f6fa0', rc(.06, .05, .94, .95)), ('#e0a83a', el(.5, .5, .36, .36)), ('#c43a28', [(.5, .92), (.60, .62), (.90, .60), (.66, .42), (.76, .12), (.5, .30), (.24, .12), (.34, .42), (.10, .60), (.40, .62)]), ('#f4e6c0', el(.5, .5, .10))]


FUJI = [('#e8a078', rc(.04, .04, .96, .96)), ('#c8402c', el(.70, .76, .13, .10)), ('#4a5f86', [(.04, .22), (.38, .66), (.62, .66), (.96, .22)]), ('#f4ecd8', [(.31, .57), (.38, .66), (.62, .66), (.69, .57), (.58, .60), (.50, .54), (.42, .60)]),
        ('#3c5a48', rc(.04, .12, .96, .24)), ('#5a86a0', rc(.04, .04, .96, .13))]
KITE = [('#c8402c', rc(.10, .08, .90, .92)), ('#f0dcb0', el(.5, .50, .32, .30)), ('#1a1210', ln(.24, .66, .44, .58, .05)), ('#1a1210', ln(.76, .66, .56, .58, .05)), ('#1a1210', el(.36, .53, .05)), ('#1a1210', el(.64, .53, .05)),
        ('#c8402c', el(.5, .42, .05)), ('#1a1210', ln(.36, .31, .64, .31, .045)), ('#3f5f90', rc(.10, .82, .90, .92)), ('#e0a83a', rc(.10, .08, .90, .15))]
TRAIN = [('#9ab0a8', rc(.04, .30, .96, .96)), ('#a87848', rc(.04, .04, .96, .30)), ('#2a2a30', rc(.14, .34, .62, .56)), ('#2a2a30', rc(.58, .34, .84, .74)), ('#c8402c', rc(.55, .74, .87, .80)), ('#f0d890', rc(.64, .58, .78, .69)), ('#2a2a30', rc(.22, .56, .30, .72)),
         ('#e8e0d0', el(.28, .82, .10, .06)), ('#e8e0d0', el(.40, .88, .08, .05)), ('#c8402c', el(.26, .30, .085)), ('#c8402c', el(.46, .30, .085)), ('#c8402c', el(.72, .30, .085)), ('#5a3a28', rc(.04, .20, .96, .225))]
GOLDFISH = [('#a8c0b8', rc(.04, .04, .96, .96)), ('#d8502c', el(.42, .52, .24, .15)), ('#d8502c', [(.60, .52), (.92, .74), (.84, .52), (.92, .30)]), ('#d8502c', [(.36, .64), (.54, .82), (.58, .62)]), ('#f4ecd8', el(.28, .56, .05)), ('#1a1210', el(.28, .56, .025)),
            ('#5a8a6a', ln(.14, .04, .20, .34, .03)), ('#5a8a6a', ln(.24, .04, .22, .26, .03)), ('#e8f0e8', el(.16, .74, .03)), ('#e8f0e8', el(.20, .84, .02))]


def star(cx, cz, r, n=5, k=.45, a=90):
    return [(cx + (r if i % 2 == 0 else r * k) * math.cos(math.radians(a + 180 * i / n)), cz + (r if i % 2 == 0 else r * k) * math.sin(math.radians(a + 180 * i / n))) for i in range(2 * n)]


def pattern(kind, w, h, c2, c3, rnd, u=.026):
    """printed paper: w x h metres; returns shapes in 0..1"""
    s, nx, nz = [], max(1, round(w / u)), max(1, round(h / u))
    ax, az = 1 / nx, 1 / nz
    for i in range(nx):
        for k in range(nz):
            x, z = (i + .5) * ax, (k + .5) * az
            if kind == 'check' and (i + k) % 2:
                s.append((c2, rc(i * ax, k * az, (i + 1) * ax, (k + 1) * az)))
            elif kind == 'flower' and (nx == 1 or nz == 1 or (i + k) % 2 == 0):
                rx, rz = ax * .30, az * .30
                for q in range(5):
                    a = TAU * q / 5 + .3
                    s.append((c2, el(x + rx * math.cos(a), z + rz * math.sin(a), rx * .62, rz * .62, 7)))
                s.append((c3, el(x, z, rx * .5, rz * .5, 7)))
            elif kind == 'flower':
                s.append((c3, el(x, z, ax * .14, az * .14, 6)))
            elif kind == 'dot':
                s.append((c2 if (i + k) % 2 else c3, el(x, z, ax * .28, az * .28, 8)))
            elif kind == 'chev':
                up = 1 if i % 2 else -1
                p, q = (k + .1) * az, (k + .5) * az
                l, r_ = (p, q) if up > 0 else (q, p)
                s.append((c2 if k % 2 else c3, [(i * ax, l), ((i + 1) * ax, r_), ((i + 1) * ax, r_ + az * .5), (i * ax, l + az * .5)]))
            elif kind == 'diamond':
                s.append((c2 if (i + k) % 2 else c3, [(x - ax * .42, z), (x, z - az * .42), (x + ax * .42, z), (x, z + az * .42)]))
            elif kind == 'stripe' and i % 2:
                s.append((c2, rc(i * ax, k * az, (i + 1) * ax, (k + 1) * az)))
    return s


def pbox(b, x0, x1, z0, z1, yf, dp, c1, kind='plain', c2='#f0dcb0', c3='#e0a83a', rnd=R, lid=True, u=.026):
    """a printed paper box, its front at yf"""
    w, h, cx = x1 - x0, z1 - z0, (x0 + x1) / 2
    m = T((cx, yf, z0)) @ Rz(rnd.uniform(-3.5, 3.5))
    bm = sweet(c1, .55, .08)
    b.box(-w / 2, w / 2, 0, dp, 0, h, bm, .002, m=m)
    if lid and h > .05:
        b.box(-w / 2 - .0012, w / 2 + .0012, -.0012, dp + .001, h * .66, h + .001, bm, .002, m=m)
    sh = pattern(kind, w * .96, h * .94, c2, c3, rnd, u)
    flat(b, sh, w * .96, h * .94, m @ T((0, -.0014, h * .03)))
    flat(b, pattern(kind, w * .96, dp * .94, c2, c3, rnd, u), w * .96, dp * .94, m @ T((0, 0.0, h + .0014)) @ Rx(-90) @ T((0, 0, .002)))
    for sx in (-1, 1):
        flat(b, pattern(kind, dp * .94, h * .94, c2, c3, rnd, u), dp * .94, h * .94, m @ T((sx * (w / 2 + .0014), dp / 2, h * .03)) @ Rz(90 * sx))


# ---- a jar and what is in it
ORANGE, GOLD, RED, PINK, LILAC, CREAM = '#dc7a30', '#e0a13a', '#c62f26', '#e58a92', '#b58fc4', '#ecd3a2'
YEL, GRN, BLU, BRN, CHO, TAN = '#e8c040', '#8aa84a', '#5a86b4', '#a5642c', '#5f3016', '#cf8f4c'


def packing(r, h, s, rnd, step=1.62):
    """places for balls of radius s in a drum: its outer shell and its whole top"""
    out, z, i = [], s, 0
    while z < h:
        top = z + 2.4 * step * s > h
        rr = r - s
        while rr > -s * .2:
            n = max(1, int(TAU * max(rr, 0) / (2.04 * s)))
            o = rnd.random()
            out += [(rr * math.cos(TAU * (q + o) / n), rr * math.sin(TAU * (q + o) / n), z + rnd.uniform(-.3, .3) * s) for q in range(n)]
            if not top:
                break
            rr -= 2 * s
        z += step * s
        i += 1
    return out


def jar(b, M, x, y, z, r, h, kind, cols, lid='steel', rnd=R, fill=.80, seg=22):
    """a lidded sweet jar, full. kind: 'ball' 'mint' (striped) 'star' (sugar) 'wrap' 'stick' 'twist' 'cookie' 'ring' 'nut'"""
    o = T((x, y, z))
    b.lathe([(0, .001), (r * .90, .001), (r * .985, .007), (r, .016), (r, h * .68), (r * .965, h * .735), (r * .84, h * .785), (r * .69, h * .805), (r * .67, h * .86)], M['jar'], seg, m=o, sharp=60)
    a0, gk = rnd.uniform(-22, 14), rnd.choice((.15, .4, .8, 1.1))
    for w0, w1, h0, h1, kk in ((-58, -44, .09, .70, .38), (-39, -34, .14, .60, .16), (50, 58, .12, .66, .16)):
        b.sheet(lambda u, v: (r * 1.004 * np.sin(np.radians(w0 + a0 + (w1 - w0) * u)), -r * 1.004 * np.cos(np.radians(w0 + a0 + (w1 - w0) * u)), h * (h0 + (h1 - h0) * v)), 4, 3, glint(round(kk * gk, 2)), m=o @ Rz(14))
    b.tube([(r * .69 * math.cos(t), r * .69 * math.sin(t), h * .812) for t in np.linspace(0, TAU, 25)[:-1]], r * .035, M['jarrim'], 6, closed=True, m=o)
    b.tube([(r * .93 * math.cos(t), r * .93 * math.sin(t), h * .018) for t in np.linspace(0, TAU, 25)[:-1]], r * .05, M['jarrim'], 6, closed=True, m=o)
    sp = sweet('#fff2dc', .2, .5, 3.4)                                     # the sharp points of light, as painted on every lid and shoulder
    strew(b, BALL, [o @ T((-r * .42, -r * .62, h * .872)) @ S(r * .13, r * .05, h * .022), o @ T((-r * .07, -r * .15, h * .985)) @ S(r * .075, r * .05, h * .015),
                    o @ T((-r * .50, -r * .74, h * .765)) @ Rz(-34) @ S(r * .17, r * .03, h * .017)], [sp] * 3)
    lm = M['lid'] if lid == 'steel' else sweet(lid, .3, .6)
    b.lathe([(0, 0), (.16 * r, .002), (.20 * r, .010), (.10 * r, .016), (0, .017)], sweet('#f4ece0', .15, 1.0), 12, m=o @ T((0, 0, h * .975)))
    b.lathe([(0, h * .845), (r * .70, h * .845), (r * .74, h * .852), (r * .74, h * .895), (r * .68, h * .915), (r * .36, h * .935), (r * .17, h * .945), (r * .13, h * .960), (r * .22, h * .980), (r * .16, h), (0, h)], lm, seg, m=o)
    q, H = r * .915, h * .70 * fill / .80
    if kind in ('stick', 'twist'):
        ms, cs = [], []
        for k in range(26):
            a, d = TAU * k / 19 + rnd.uniform(-.1, .1), q * (.86 if k < 19 else .45 * rnd.random())
            s = r * rnd.uniform(.115, .15)
            ms.append(o @ T((d * math.cos(a), d * math.sin(a), .004)) @ Rx(rnd.uniform(-4, 4)) @ Ry(rnd.uniform(-4, 4)) @ S(s, s, H * rnd.uniform(.90, 1.10)))
            cs.append(_pair(rnd, cols))
        strew(b, TWIST if kind == 'twist' else STICK, ms, cs)
    elif kind in ('cookie', 'ring'):
        ms, cs, s = [], [], r * .42
        for p in packing(q, H, s * .62, rnd, 1.1):
            a = math.atan2(p[1], p[0])
            ms.append(o @ T(p) @ Rz(math.degrees(a)) @ Ry(90 + rnd.uniform(-28, 28)) @ Rz(rnd.uniform(0, 360)) @ (S(s * .8, s * .8, s * .30) if kind == 'cookie' else S(s * .78, s * .78, s * .8)))
            cs.append(_pair(rnd, cols))
        strew(b, COOKIE if kind == 'cookie' else RING, ms, cs)
    else:
        s = r * rnd.choice((.84, 1.0, 1.0, 1.16)) * {'ball': .225, 'mint': .25, 'star': .22, 'wrap': .20, 'nut': .185, 'cube': .20, 'lentil': .23}[kind]
        tpl = {'ball': BALL, 'mint': STRIPED, 'star': STAR, 'wrap': WRAP, 'nut': LUMP, 'cube': CUBE, 'lentil': LENTIL}[kind]
        ps = packing(q, H, s, rnd)
        k = S(s * .98) if kind != 'wrap' else S(s * .95, s * .95, s * .80)
        clear = kind == 'ball' and rnd.random() < .6
        sug = lambda: sweet(dusty(rnd.choice(cols)), .75, 0.0)
        pick = sug if kind == 'star' and not isinstance(cols[0], tuple) else (lambda: boiled(dusty(rnd.choice(cols), 0))) if clear and not isinstance(cols[0], tuple) else (lambda: _pair(rnd, cols))
        strew(b, tpl, [o @ T(p) @ spin(rnd) @ k @ S(rnd.uniform(.92, 1.13)) for p in ps], [pick() for p in ps])
    b.cyl((0, 0, .003), q * .62, H * .80, sweet(shade_hex(cols[0], .35), .8, 0), seg=10, m=o)


def shade_hex(c, k):
    c = c[0] if isinstance(c, tuple) else c
    return tuple(v * k for v in kit.hexcol(c))


def dusty(c, k=.05):
    return tuple(min(.88, 1.28 * ((1 - k) * v + k * q)) for v, q in zip(kit.hexcol(c), (.62, .42, .32)))


def boiled(c):
    """clear boiled sugar: the light goes into it"""
    col = kit.colour(c)

    def make(mt, g):
        tn = g.n('ShaderNodeAttribute', attribute_name='ktone').outputs['Fac']
        b = g.n('ShaderNodeBsdfPrincipled', {'Base Color': g.v('SCALE', col, g.m('ADD', .9, g.m('MULTIPLY', tn, .4))), 'Roughness': .06, 'Coat Weight': 1.0, 'Coat Roughness': .03,
                                             'Subsurface Weight': .3, 'Subsurface Radius': (.9, .35, .15), 'Subsurface Scale': .012})
        g.nt.links.new(b.outputs[0], g.n('ShaderNodeOutputMaterial').inputs[0])
        mt.diffuse_color = (*col, 1)
        mt['kit_colour'], mt['kit_rough'], mt['kit_metal'] = col, .08, 0.0
    return kit._cached('boiled', (col,), make)


def _pair(rnd, cols):
    c = rnd.choice(cols)
    c = tuple(dusty(q) for q in c) if isinstance(c, tuple) else dusty(c)
    if not isinstance(c[0], tuple):
        return sweet(c, .15, 1.0)
    return tuple(sweet(q, .14, 1.0) for q in c) if isinstance(c, tuple) else sweet(c, .22, .9)


def tray(b, x0, x1, z, yf, dp, h, c1, kind, c2, c3, goods, rnd=R):
    """an open printed box full of sweets standing in it. goods: ('stick', colours) ('lolly', colours) ('pack', colours) ('wrap', ...)"""
    w = x1 - x0
    cx = (x0 + x1) / 2
    bm = sweet(c1, .55, .08)
    hb = h * .42
    b.box(x0, x1, yf, yf + .004, z, z + hb, bm, .001)
    b.box(x0, x1, yf + dp - .004, yf + dp, z, z + hb * 1.5, bm, .001)
    b.box(x0, x0 + .004, yf, yf + dp, z, z + hb, bm, .001)
    b.box(x1 - .004, x1, yf, yf + dp, z, z + hb, bm, .001)
    b.box(x0, x1, yf, yf + dp, z, z + .006, bm, .001)
    flat(b, pattern(kind, w * .96, hb * .9, c2, c3, rnd, .024), w * .96, hb * .9, T((cx, yf - .0003, z + hb * .05)))
    k, cols = goods
    if k in ('stick', 'lolly'):
        n = max(3, round(w / .021))
        for row in range(2):
            for i in range(n):
                px, py = x0 + .012 + (w - .024) * (i + .5 * (row % 2) * .6) / max(1, n - 1), yf + dp * (.28 + .42 * row)
                px = min(px, x1 - .01)
                hh = h * rnd.uniform(.82, .96) + .016 * row
                m = T((px, py, z + .006)) @ Rx(rnd.uniform(-4, 6)) @ Ry(rnd.uniform(-7, 7))
                if k == 'stick':
                    strew(b, TWIST if rnd.random() < .5 else STICK, [m @ S(.0068, .0068, hh)], [_pair(rnd, cols)])
                else:
                    c = _pair(rnd, cols)
                    strew(b, STICK, [m @ S(.0022, .0022, hh * .8)], [sweet('#f0e0c0')])
                    c = c if isinstance(c, tuple) else (c, sweet('#f4e4c4'))
                    for q, rr in enumerate((.021, .015, .008)):
                        strew(b, COOKIE, [m @ T((0, .002 - q * .0016, hh * .8 + .012)) @ Rx(90) @ S(rr, rr, .007)], [c[q % 2]])
    elif k == 'pack':
        n = max(2, round(w / .034))
        for row in range(2):
            for i in range(n):
                a, c = x0 + .007 + (w - .014) * i / n, x0 + .005 + (w - .014) * (i + 1) / n
                hh = h * rnd.uniform(.72, .9) + .014 * row
                y = yf + dp * (.12 + .44 * row)
                pbox(b, a, c, z + .006, z + hh, y, dp * .36, rnd.choice(cols), rnd.choice(('dot', 'stripe', 'diamond', 'check')), rnd.choice(('#f4e2b8', '#e8b23c')), rnd.choice(('#f4e2b8', '#c83a2c')), rnd, False, .016)
    else:
        ms = [T((rnd.uniform(x0 + .014, x1 - .014), yf + rnd.uniform(.016, dp - .016), z + hb * .6 + rnd.uniform(0, h * .42))) @ spin(rnd) @ S(.0115) for _ in range(int(w * dp * 5200))]
        strew(b, WRAP if k == 'wrap' else BALL, ms, [_pair(rnd, cols) for _ in ms])


# ===================================================================================================================== the far wall, as painted
MIX = (RED, ORANGE, YEL, PINK, CREAM)
JARS = (            # (first column, last, foot row, top row, kind, colours, lid): the three shelves of jars seen through the door
    (146.0, 155.6, 605.8, 591.0, 'star', ('#d8525a', '#e58a80', '#c8404a', '#e8b0a0'), '#b02c22'), (156.4, 166.6, 605.8, 590.2, 'star', (PINK, '#e0a8b0', LILAC, CREAM), 'steel'),
    (167.4, 177.6, 605.8, 590.2, 'wrap', (ORANGE, '#d8863c', '#e09a50', '#c8603a'), 'steel'), (178.6, 188.0, 605.8, 590.2, 'lentil', (YEL, '#b9a04a', ORANGE, CREAM, YEL), 'steel'),
    (189.0, 198.4, 605.8, 590.0, 'mint', ((RED, '#f0dcc8'), (RED, RED), ('#b82820', RED)), 'steel'), (199.4, 206.8, 605.8, 592.4, 'mint', ((RED, '#f0dcc8'), ('#b82820', RED)), 'steel'),
    (210.0, 218.6, 605.8, 591.0, 'nut', (GOLD, ORANGE, YEL, '#d8902c'), '#b02c22'), (219.6, 228.0, 605.8, 590.8, 'mint', ((PINK, CREAM), (RED, CREAM)), 'steel'),
    (146.8, 156.8, 622.8, 606.8, 'stick', (GOLD, '#e8b048', ORANGE, GOLD), 'steel'), (157.8, 167.6, 622.8, 606.6, 'star', ('#dc6a50', PINK, '#e09a60', RED), 'steel'),
    (168.4, 177.4, 622.8, 607.4, 'ring', (CREAM, '#e0b468', GOLD), 'steel'), (178.6, 186.6, 622.8, 607.2, 'ball', (RED, '#b9a04a', GOLD, CREAM, RED, '#8e5a62'), 'steel'),
    (187.6, 196.6, 622.8, 607.6, 'cube', (ORANGE, GOLD, '#d86a30', '#e8a050'), 'steel'), (197.4, 206.8, 622.8, 606.8, 'wrap', (RED, '#b82820', '#d84a38', '#e8a090'), 'steel'),
    (209.8, 219.8, 622.8, 607.2, 'star', (YEL, '#e0a070', '#b9a04a', CREAM, PINK, YEL), 'steel'), (220.6, 229.6, 622.8, 607.0, 'mint', ((PINK, CREAM),), 'steel'),
    (146.4, 157.0, 639.5, 624.2, 'stick', (BRN, '#c07830', '#8a4a1e', '#d8943c'), 'steel'), (158.0, 167.8, 639.5, 623.8, 'nut', (GOLD, '#dca048', '#c88a34'), 'steel'),
    (168.6, 177.4, 639.5, 624.4, 'twist', ((ORANGE, RED), (GOLD, '#b05a24'), (RED, GOLD)), 'steel'), (178.8, 186.6, 639.5, 624.6, 'ball', (PINK, '#f0c8c0', '#f0dcd0'), 'steel'),
    (187.4, 195.6, 639.5, 625.4, 'cookie', (ORANGE, TAN, '#d88a3c'), 'steel'), (196.6, 207.0, 639.5, 624.6, 'cookie', (TAN, BRN, GOLD), 'steel'),
    (209.8, 219.6, 639.5, 624.4, 'nut', (CHO, BRN, '#8a4a1e', '#b8702c'), 'steel'), (220.4, 229.8, 639.5, 624.4, 'cookie', (BRN, TAN), 'steel'))
SHELF_ROWS = (588.5, 605.8, 622.8, 639.5, 655.2)


def jar_shelves(b, M, x0, x1, z, y, rnd, kinds=None, hmax=.205):
    """a shelf of other jars, packed side by side"""
    K = (('cube', ('#8a4a22', '#b87838', '#5f3016')), ('cube', (PINK, CREAM, '#d8707a', GRN)), ('lentil', (RED, YEL, GRN, ORANGE, BLU)), ('ball', MIX), ('mint', ((RED, CREAM), (PINK, CREAM))), ('star', (PINK, LILAC, CREAM, YEL)), ('wrap', (RED, GOLD, BLU, GRN)), ('stick', (PINK, CREAM, RED)),
         ('twist', ((RED, CREAM), (GRN, CREAM))), ('cookie', (TAN, BRN, GOLD)), ('ring', (GOLD, CREAM, TAN)), ('nut', (BRN, TAN, CHO)), ('ball', (BLU, GRN, YEL, RED)), ('star', (YEL, GRN, ORANGE)))
    x = x0 + .008
    while x < x1 - .11:
        r = rnd.uniform(.050, .073)
        if rnd.random() < 0:
            x += .10
            continue
        k = rnd.choice(K)
        jar(b, M, x + r, y + rnd.uniform(-.006, .006), z, r, hmax * rnd.uniform(.76, 1.0), k[0], k[1], rnd.choice(('steel', 'steel', 'steel', '#b02c22', '#2f5f90')), rnd, rnd.choice((.80, .84, .74, .62, .48)), seg=18)
        x += 2 * r + rnd.uniform(.005, .012)


BOXC = (('#b8302a', 'flower', '#f2d9b0', '#e8b23c'), ('#e0a038', 'check', '#f0d890', '#c8702c'), ('#d4756a', 'diamond', '#f2d0c0', '#b8302a'), ('#6c6a86', 'check', '#c8c0c8', '#e8b23c'),
        ('#e8d2a4', 'chev', '#b8402c', '#d8903c'), ('#b8302a', 'dot', '#f2e0c0', '#e8b23c'), ('#d88a3a', 'flower', '#f4e2b8', '#b8302a'), ('#4f7a8a', 'dot', '#f0e0b8', '#e0a038'))


def label(b, x0, x1, z0, z1, y, rnd):
    """a printed label with its name on a box's front"""
    w, h = min(x1 - x0, .13) * rnd.uniform(.62, .84), (z1 - z0) * rnd.uniform(.56, .74)
    c = rnd.choice((('#efe0bc', '#a82a20'), ('#b8302a', '#f4e6c4'), ('#e8b840', '#7a1c18'), ('#2f4f78', '#f0e0b8'), ('#efe0bc', '#2a2420')))
    m = T(((x0 + x1) / 2, y, (z0 + z1) / 2))
    b.box(-w / 2, w / 2, -.0035, -.0015, -h / 2, h / 2, sweet(c[0], .6, .1), .0006, m=m)
    t = rnd.choice(WORDS)
    b.text(t, min(h * .62, w / len(t) * .92), sweet(c[1], .6, .1), at=(0, -.0036, 0), depth=.0006, m=m)


def prices(b, x0, x1, z, yf, rnd, step=.34):
    """the hand-written price cards pinned along a shelf's edge"""
    x = x0 + rnd.uniform(.05, .2)
    while x < x1 - .05:
        m = T((x, yf, z - .012)) @ Ry(rnd.uniform(-4, 4)) @ Rx(-5)
        b.box(-.026, .026, -.0016, 0, -.022, .016, sweet(rnd.choice(('#f0e4c8', '#f0e4c8', '#e8c860')), .8, 0), .0005, m=m)
        b.text(rnd.choice(('5円', '10円', '20円', '30円')), .021, sweet(rnd.choice(('#a82a20', '#2a2420')), .8, 0), at=(0, -.0017, -.003), depth=.0005, m=m)
        x += step * rnd.uniform(.7, 1.5)


def box_shelf(b, x0, x1, z, yf, dp, rnd, hmax=.17):
    """a shelf of other boxes, in stacks"""
    x = x0 + .006
    while x < x1 - .07:
        w = min(rnd.uniform(.09, .17), x1 - x - .006)
        h, zz = rnd.uniform(.55, 1.0) * hmax, z
        while zz < z + h - .02:
            hh = min(rnd.uniform(.045, .085), z + h - zz)
            yy, tag = yf + rnd.uniform(0, .012), rnd.random() < .55
            pbox(b, x + rnd.uniform(0, .006), x + w - rnd.uniform(0, .006), zz, zz + hh, yy, dp - .03, *rnd.choice(BOXC if not tag else BOXC + tuple((q[0], 'plain') for q in BOXC) * 2), rnd=rnd)
            if tag:
                label(b, x, x + w, zz, zz + hh, yy, rnd)
            zz += hh + .0015
        x += w + .006


def tray_shelf(b, x0, x1, z, yf, dp, rnd, h=.15):
    x = x0 + .008
    while x < x1 - .08:
        w = min(rnd.uniform(.11, .16), x1 - x - .004)
        c = rnd.choice(BOXC)
        g = rnd.choice((('stick', (PINK, RED, CREAM, (RED, CREAM))), ('lolly', (RED, ORANGE, PINK)), ('pack', ('#b8302a', '#e0a038', '#4f7a8a', '#d4756a')), ('wrap', (RED, GOLD, GRN, PINK)), ('ball', MIX)))
        tray(b, x, x + w, z, yf + .01, dp - .03, h * rnd.uniform(.85, 1), c[0], c[1], c[2], c[3], g, rnd)
        x += w + .008


def far_wall(c, M):
    """the shelves that face the door"""
    b = kit.Build(PART + '_far_shelves', 1)
    d = YS + .04
    xa, xz, xd = XP + .04, -5.56, X(208.3, d)
    zs = [Z(r, d) for r in SHELF_ROWS]
    b.box(xa, xz, YW - .012, YW, FL, CEIL, M['backs'], 0)
    x = xa
    while x < xz:                                                        # the boards of the wall over the shelves
        w = b.r.uniform(.10, .14)
        b.box(x + .0015, min(x + w, xz) - .0015, YW - .024, YW - .010, zs[0], CEIL, M[('dark', 'dusk1', 'dusk2', 'shelf2')[int(np.clip(max(X(143, YW) - x, x - X(219, YW)) / .22 + 1, 0, 3))]], .002, along=2)
        x += w
    for z in zs:
        b.box(xa, xz, YS, YW - .01, z - .020, z, M['shelf'], .003, .001, 0)
        b.box(xa, xz, YS - .004, YS + .002, z - .024, z - .002, M['edge'], .002, .0008, 0)
    for x, zt in ((xa, zs[0]), (X(145.0, d) - .18, zs[0]), (xd, zs[0]), (xz, zs[0])):
        b.box(x - .012, x + .012, YS - .003, YW - .01, FL, zt - .02, M['shelf'], .003, .001, 2)
    b.box(xa, xz, YS + .01, YS + .03, FL + .05, zs[4] - .03, M['shelf2'], .003)
    n = 8
    for i in range(n):                                                   # the drawers under them
        p, q = xa + (xz - xa) * i / n + .02, xa + (xz - xa) * (i + 1) / n - .02
        for z0, z1 in ((FL + .08, FL + .32), (FL + .34, zs[4] - .05)):
            b.box(p, q, YS - .002, YS + .012, z0, z1, M['shelf'], .005, along=0)
            b.lathe([(0, 0), (.010, 0), (.007, .010), (.013, .018), (0, .024)], M['brass'], 10, m=T(((p + q) / 2, YS - .002, (z0 + z1) / 2)) @ Rx(90))
    shelves = b.done(coll=c)

    b = kit.Build(PART + '_far_goods', 2)
    y = YS + .075
    rnd = random.Random(5)
    for c0, c1, r0, r1, kind, cols, lid in JARS:
        z = Z(r0, d)
        r = (X(c1, y) - X(c0, y)) / 2 * .985
        jar(b, M, (X(c0, y) + X(c1, y)) / 2, y + rnd.uniform(-.003, .003), z, min(r, .074), Z(r1, d) - z, kind, cols, lid, rnd)
    for z in zs[1:4]:
        prices(b, xa + .05, X(145.0, d) - .2, z, YS - .005, rnd)
        prices(b, X(222, d), xz - .05, z, YS - .005, rnd)
    for i, z in enumerate(zs[1:4]):                                      # on out of sight of the door
        jar_shelves(b, M, xa + .02, X(145.0, d) - .195, z, y, rnd)
        jar(b, M, X(145.0, d) - .09, y, z, .068, .195, ('mint', 'ball', 'ring')[i], ((RED, CREAM),) if i == 0 else (GOLD, RED, GRN), 'steel', rnd)
        jar_shelves(b, M, X(230.2, d), xz - .015, z, y, rnd)
    # the top shelf: cat, daruma, boxes (their columns and rows as painted)
    q = lambda c0, c1, r0, r1, a1, kd, a2, a3, **k: pbox(b, X(c0, d), X(c1, d), Z(r0, d), Z(r1, d), YS + .018, .13, shade_hex(a1, .74), kd, shade_hex(a2, .74), shade_hex(a3, .74), rnd=rnd, **k)     # (near the lamp: a little darker)
    z0 = SHELF_ROWS[0]
    cat(b, M, T((X(143.6, d), y, zs[0])) @ Rz(22), .222)
    daruma(b, M, T((X(155.2, d), y, zs[0])) @ Rz(28), .150)
    q(162.8, 177.0, z0, 582.8, '#b8302a', 'flower', '#f2d9b0', '#e8b23c')
    q(164.0, 176.0, 582.6, 577.8, '#dba23c', 'flower', '#c8702c', '#f0d890')
    q(178.6, 184.6, z0, 578.8, '#e6bc62', 'flower', '#c8502c', '#f4e2b8')
    q(184.8, 195.9, z0, 583.0, '#b8302a', 'flower', '#e8907a', '#e8b23c')
    q(185.0, 195.2, 582.9, 575.4, '#b8705e', 'diamond', '#a02c20', '#cfa48c', u=.034)
    q(185.2, 195.0, 575.3, 571.4, '#a09ca4', 'check', '#3c4258', '#e8b23c', u=.020)
    q(185.6, 194.6, 571.3, 567.6, '#6a6a80', 'check', '#b4aeb4', '#e8b23c', u=.020)
    q(197.0, 202.2, z0, 579.0, '#ecd8ac', 'chev', '#7a3a22', '#b8402c', u=.020)
    q(202.6, 207.8, z0, 579.0, '#ecd8ac', 'chev', '#7a3a22', '#c8702c', u=.020)
    q(209.0, 220.4, z0, 584.3, '#dfb04c', 'check', '#f0dc98', '#c8702c')
    q(209.2, 220.0, 584.2, 579.6, '#b8302a', 'dot', '#e8883c', '#e8b23c')
    q(209.6, 219.6, 579.5, 576.0, '#b9a894', 'check', '#6a6a86', '#c8402c', u=.022)
    box_shelf(b, X(221, d), xz - .01, zs[0], YS + .015, .15, rnd)
    box_shelf(b, xa + .01, X(145.0, d) - .11, zs[0], YS + .015, .15, rnd, .20)
    # the low bay: the penny sweets (rows 641 to 654)
    t = lambda c0, c1, top, *a: tray(b, X(c0, d), X(c1, d), zs[4], YS + .012, .135, Z(top, d) - zs[4], *a, rnd=rnd)
    t(159.0, 170.4, 640.8, '#b8302a', 'flower', '#f2d9b0', '#e8b23c', ('stick', ((PINK, CREAM), (RED, CREAM), '#e0a8a0', CREAM)))
    t(171.0, 177.6, 643.0, '#e2c9a0', 'flower', '#b8302a', '#d8903c', ('pack', ('#b8302a', '#a82820', '#c8502c')))
    t(178.4, 188.6, 641.4, '#8a6a78', 'flower', '#e8c0b0', '#e8b23c', ('lolly', (('#d8502c', '#f0b050'), (ORANGE, CREAM), (RED, CREAM))))
    t(189.2, 198.0, 642.4, '#b8302a', 'dot', '#f2d9b0', '#e8b23c', ('pack', ('#d8903c', '#4f7a8a', '#b8302a')))
    t(198.6, 207.4, 642.4, '#d8903c', 'flower', '#f2d9b0', '#b8302a', ('wrap', (RED, GOLD, PINK)))
    t(209.4, 219.6, 642.0, '#b8302a', 'flower', '#f2d9b0', '#e8b23c', ('stick', (RED, ORANGE, '#a82820')))
    t(148.0, 158.2, 642.0, '#4f7a8a', 'dot', '#f2d9b0', '#e8b23c', ('wrap', (RED, GOLD, PINK)))
    tray_shelf(b, X(220.4, d), xz - .01, zs[4], YS, .16, rnd)
    tray_shelf(b, xa + .01, X(145.0, d) - .195, zs[4], YS, .16, rnd)
    return [shelves, b.done(coll=c)]


# ---- the dolls and the masks
def daruma(b, M, m, h):
    """a red papier-mache daruma: bearded cream face, one eye painted, gold strokes"""
    r = h * .47
    pal = [sweet('#b32a1e', .35, .5), sweet('#efd6ae', .5, .2), sweet('#1a1210', .5, .2), sweet('#d9a036', .3, .5), sweet('#f6eede', .5, .2)]

    def fn(u, v):
        a = TAU * u
        k = np.interp(v, [0, .04, .18, .42, .68, .86, .96, 1], [0, .62, .93, 1.0, .88, .58, .26, 0])
        return r * k * np.sin(a), -r * k * np.cos(a) * .94, h * np.interp(v, [0, .04, .18, .42, .68, .86, .96, 1], [0, 0, .10, .38, .68, .90, .98, 1])

    def col(u, v):
        x = (u + .5) % 1 - .5
        x = np.abs(x) * TAU
        s = (u + .5) % 1 - .5
        out = np.zeros_like(u, int)
        f = (x / 1.02) ** 2 + ((v - .655) / .175) ** 2 < 1
        out[f] = 1
        e = ((x - .40) / .25) ** 2 + ((v - .67) / .060) ** 2 < 1
        out[f & e] = 1
        out[((x - .42) / .30) ** 2 + ((v - .665) / .078) ** 2 < 1] = 2
        out[((x - .42) / .25) ** 2 + ((v - .665) / .064) ** 2 < 1] = 4
        out[((x - .40) / .11) ** 2 + ((v - .665) / .030) ** 2 < 1] = 2
        out[(np.abs(v - (.765 + .05 * np.sin(x * 2.4))) < .019) & (x > .12) & (x < .80)] = 2
        out[(np.abs(v - .575 - .10 * (x - .3) ** 2) < .012) & (x < .42) & (x > .08)] = 2
        out[(x > .62) & (x < .78) & (v > .55) & (v < .66)] = 2
        out[(np.abs(x - 1.25 - .15 * np.sin(v * 12)) < .07) & (v > .22) & (v < .70)] = 3
        out[(x < .30) & (v > .20) & (v < .40) & ((x < .05) | (np.abs(v - .33) < .018) | (np.abs(x - .9 * (.34 - v) - .03) < .045))] = 3
        out[(s < 0) & (((x - .38) / .11) ** 2 + ((v - .665) / .032) ** 2 < 1)] = 4           # (the wish not yet granted)
        return out
    paint(b, fn, 210, 160, pal, col, m)


def cat(b, M, m, h):
    """the white lucky cat, its right paw up, a red collar and its gold coin"""
    w = sweet('#efe2cc', .3, .6)
    red, gold, ink, pink = sweet('#b32a1e', .4, .4), sweet('#dba436', .25, .5), sweet('#1a1210', .4, .3), sweet('#d8887a', .5, .2)
    k = h / .22
    q = lambda *p: m @ T([v * k for v in p])
    b.lathe([(0, 0), (.046 * k, 0), (.056 * k, .010 * k), (.058 * k, .04 * k), (.050 * k, .085 * k), (.036 * k, .120 * k), (0, .130 * k)], w, 24, m=m)

    def head(u, v):
        a, e = TAU * u, math.pi * (v - .5)
        return .058 * k * np.cos(e) * np.sin(a), -.050 * k * np.cos(e) * np.cos(a), .047 * k * np.sin(e)

    def face(u, v):
        x, e = np.abs((u + .5) % 1 - .5) * TAU, math.pi * (v - .5)
        o = np.zeros_like(u, int)
        o[(np.abs(e - .22 + .9 * (x - .40) ** 2 * 4) < .05) & (np.abs(x - .40) < .20)] = 2
        o[(x < .09) & (np.abs(e + .06) < .05)] = 3
        o[(np.abs(e + .22 + .5 * (x - .12) ** 2) < .028) & (x < .24)] = 2
        o[(np.abs(x - .78) < .16) & ((np.abs(e - .02) < .016) | (np.abs(e + .12) < .016))] = 2
        o[(np.abs(x - .55) < .11) & (np.abs(e + .12) < .09)] = np.where(o[(np.abs(x - .55) < .11) & (np.abs(e + .12) < .09)] == 2, 2, 3)
        return o
    paint(b, head, 200, 120, [w, red, ink, pink], face, q(0, 0, .160))
    for s in (-1, 1):
        b.lathe([(0, 0), (.019 * k, 0), (.011 * k, .020 * k), (0, .036 * k)], w, 10, m=q(s * .034, 0, .186) @ Ry(s * 16))
        b.lathe([(0, 0), (.011 * k, 0), (0, .024 * k)], red, 8, m=q(s * .034, -.010, .190) @ Ry(s * 16))
        b.lathe([(0, 0), (.021 * k, .002), (.023 * k, .012 * k), (.016 * k, .024 * k), (0, .028 * k)], w, 12, m=q(s * .028, -.044, 0))
    b.tube([q(.046, -.01, .085).translation, q(.064, -.028, .115).translation, q(.066, -.032, .165).translation, q(.064, -.034, .188).translation], [.014 * k, .014 * k, .015 * k, .010 * k], w, 12)
    b.tube([q(-.040, -.02, .100).translation, q(-.040, -.050, .075).translation, q(-.018, -.060, .066).translation], [.013 * k, .013 * k, .011 * k], w, 12)
    b.lathe([(.040 * k, 0), (.047 * k, .004 * k), (.040 * k, .009 * k)], red, 22, m=q(0, 0, .112))
    b.lathe([(0, 0), (.017 * k, 0), (.017 * k, .004 * k), (0, .005 * k)], gold, 16, m=q(0, -.050, .070) @ Rx(90) @ S(1, 1.45, 1))
    flat(b, [(ink, rc(.44, .2, .56, .8)), (ink, rc(.25, .62, .75, .70)), (ink, rc(.25, .40, .75, .47))], .020 * k, .034 * k, q(0, -.0562, .053))


def mask(b, M, m, w, h, kind):
    """a papier-mache mask facing us, its bottom middle at the origin: 'fox', 'okame', 'tengu'"""
    prof = {'fox': ([0, .05, .22, .45, .70, .90, 1], [.10, .30, .56, .92, 1.0, .86, .52]), 'okame': ([0, .06, .25, .5, .75, .93, 1], [.22, .58, .94, 1.0, .90, .68, .40]),
            'tengu': ([0, .06, .25, .5, .75, .93, 1], [.25, .55, .85, .96, 1.0, .82, .5])}[kind]
    wh, bk = sweet('#fbf0e0', .35, .4), sweet('#1a1210', .4, .3)
    rd, gd, pk, bl = sweet('#bb3022', .4, .3), sweet('#dba436', .4, .3), sweet('#dd8070', .5, .1), sweet('#f4e6cc', .4, .3)

    def fn(u, v):
        s = 2 * u - 1
        x = s * np.interp(v, *prof) * w / 2
        d = .30 * w * np.sqrt(np.clip(1 - s ** 2 * .96, 0, 1)) * (np.clip(4 * v * (1 - v), 0, 1) ** .35 * .8 + .2)
        if kind == 'fox':
            d = d + .26 * w * np.exp(-(s * 1.9) ** 2 - ((v - .26) / .17) ** 2)
        elif kind == 'okame':
            d = d + .05 * w * np.exp(-((np.abs(s) - .55) / .28) ** 2 - ((v - .36) / .16) ** 2) + .05 * w * np.exp(-(s * 7) ** 2 - ((v - .46) / .07) ** 2)
        else:
            d = d + .05 * w * np.exp(-((np.abs(s) - .4) / .2) ** 2 - ((v - .68) / .06) ** 2)
        return x, -d, v * h

    def col(u, v):
        s = 2 * u - 1
        a = np.abs(s)
        o = np.zeros_like(u, int)
        if kind == 'fox':
            t = .60 + (a - .2) * .22
            o[(np.abs(v - t) < .050 - .10 * np.abs(a - .47)) & (np.abs(a - .47) < .30)] = 1
            o[(np.abs(v - t) < .026 - .05 * np.abs(a - .47)) & (np.abs(a - .47) < .15)] = 3
            o[(np.abs(v - t) < .030) & (np.abs(a - .44) < .045)] = 1
            o[(np.abs(v - t - .10) < .020) & (np.abs(a - .50) < .22)] = 2
            o[(a < .07) & (v > .74) & (v < .92)] = 2
            o[(np.abs(a - .22) < .05) & (v > .80) & (v < .93)] = 2
            o[(a < .17) & (np.abs(v - .235) < .035)] = 1
            o[(np.abs(v - .13 - .22 * a) < .013) & (a < .55)] = 2
            for k in (.30, .36, .42):
                o[(np.abs(v - k - (a - .7) * .10) < .010) & (a > .52) & (a < .88)] = 2
        elif kind == 'okame':
            o[(v > .78 - .16 * np.clip(a - .15, 0, 1) ** 1.2 * 3.2 + (a < .12) * .09) & (v > .40)] = 1
            o[(np.abs(v - .60 + .55 * (a - .42) ** 2) < .014) & (np.abs(a - .42) < .20)] = 1
            o[((a - .36) / .08) ** 2 + ((v - .735) / .018) ** 2 < 1] = 1
            o[((a - .62) / .19) ** 2 + ((v - .37) / .088) ** 2 < 1] = 4
            o[(a < .17) & (np.abs(v - .255 + .03 * np.cos(s * 18)) < .036 - .15 * a)] = 2
        else:
            o[:] = 2
            o[((a - .42) / .20) ** 2 + ((v - .60) / .055) ** 2 < 1] = 3
            o[((a - .40) / .07) ** 2 + ((v - .60) / .035) ** 2 < 1] = 1
            o[(np.abs(v - .72 - .10 * (a - .2)) < .045) & (a > .10) & (a < .78)] = 1
            o[(np.abs(v - .30 + .16 * a) < .028) & (a > .06) & (a < .66)] = 1
            o[(np.abs(v - .20) < .014) & (a < .35)] = 1
        return o
    paint(b, fn, 150, 170, [wh, bk, rd, gd, pk, bl], col, m)
    if kind == 'fox':
        for s in (-1, 1):
            e = m @ T((s * w * .32, -.006, h * .86)) @ Ry(s * 13)
            b.prism([(-w * .155, 0), (w * .155, 0), (w * .02, h * .34), (-w * .02, h * .34)], .012, wh, .004, m=e)
            b.prism([(-w * .085, .01), (w * .085, .01), (0, h * .25)], .003, rd, .001, m=e @ T((0, -.0125, 0)))
    if kind == 'tengu':
        b.tube([(m @ T(p)).translation for p in ((0, -.30 * w, h * .48), (0, -.60 * w, h * .47), (0, -1.0 * w, h * .46), (0, -1.12 * w, h * .46))], [.12 * w, .105 * w, .085 * w, .03 * w], rd, 14)
    b.tube([(m @ T((-w * .42, .004, h * .62))).translation, (m @ T((-w * .2, .0, h * 1.20))).translation, (m @ T((0, .0, h * 1.55))).translation], .0016, M['cord'], 5)
    b.tube([(m @ T((w * .42, .004, h * .62))).translation, (m @ T((w * .2, .0, h * 1.20))).translation, (m @ T((0, .0, h * 1.55))).translation], .0016, M['cord'], 5)


def ball(b, m, r, panels, cap=None, caps=.24):
    """a beach ball: its panels from pole to pole, the caps round its poles"""
    n = len(panels)
    ms = [sweet(p, .30, .55) for p in panels] + ([sweet(cap, .3, .5)] if cap else [])
    paint(b, lambda u, v: (r * np.sin(math.pi * v) * np.cos(TAU * u), -r * np.sin(math.pi * v) * np.sin(TAU * u) * -1, -r * np.cos(math.pi * v)), n * 6, 24, ms,
          lambda u, v: np.where((np.sin(math.pi * v) < caps) & bool(cap), n, (u * n).astype(int)), m)


def pinwheel(b, M, m, r, cols, stick=.30):
    """four folded paper vanes on a stick"""
    n = len(cols)
    w = math.tan(math.pi / n) * 1.25
    for i, c in enumerate(cols):
        a = m @ Ry(-360 * i / n) @ T((0, -.006, 0)) @ Rx(-16)
        k = sweet(c, .6, .1)
        b.prism([(0, 0), (.50 * r, -.10 * r), (r, w * .30 * r), (.78 * r, w * .95 * r), (.30 * r, w * .55 * r)], .0012, k, .0003, m=a)
        b.prism([(0, 0), (.30 * r, w * .55 * r), (.78 * r, w * .95 * r), (.34 * r, w * .30 * r)], .0012, sweet(shade_hex(c, .62), .6, .1), .0003, m=a @ T((0, -.004, 0)) @ Rx(10))
    b.lathe([(0, 0), (.008, 0), (.008, .006), (0, .010)], sweet('#f0d890'), 10, m=m @ T((0, -.018, 0)) @ Rx(90))
    if stick:
        b.cyl((0, .006, -stick), .0032, stick, sweet('#e8d2a4', .7, 0), seg=8, m=m)


def koi(b, M, m, l):
    """a little paper carp, head up at the left, its scales in two reds"""
    pal = [sweet('#b8301f', .5, .2), sweet('#d6584a', .5, .2), sweet('#f0dcc0', .5, .2), sweet('#1a1210', .5, .2), sweet('#d9a036', .5, .2)]

    def fn(u, v):
        w = np.interp(u, [0, .05, .18, .45, .72, .86, 1], [.02, .11, .165, .16, .095, .06, .13]) * l
        a = (v * 2 - 1) * math.pi
        return u * l, -np.cos(a) * w * .42 * np.interp(u, [0, .84, 1], [1, 1, .15]), np.sin(a) * w

    def col(u, v):
        a = v * 2 - 1
        o = ((u * 17).astype(int) + np.floor((v * 20 + .5 * ((u * 17).astype(int) % 2))).astype(int)) % 2
        o = np.where(u < .20, 0, o)
        o[np.abs(u - .20) < .012] = 2
        o[u > .86] = 2
        o[(u > .86) & ((v * 26).astype(int) % 3 == 0)] = 0
        e = ((u - .105) / .040) ** 2 + ((np.abs(a) - .22) / .115) ** 2
        o[e < 1] = 2
        o[e < .35] = 3
        return o
    paint(b, fn, 90, 60, pal, col, m)
    for s, x in ((1, .42), (-1, .34)):
        b.prism([(x * l, s * .13 * l), ((x + .18) * l, s * .15 * l), ((x + .20) * l, s * .25 * l)], .003, pal[0], .001, m=m)


# ===================================================================================================================== overhead, the lamp
def hangings(c, M):
    """under the ceiling, as painted: carp, pinwheel, paper ball, the lamp, the two masks; the cards pegged on their cord"""
    b = kit.Build(PART + '_hangings', 3)
    d = 12.37                                                              # (before the joist, so that the door's head crops them, as painted)
    koi(b, M, T((X(138.5, d), d, Z(539.5, d))) @ Ry(54), .285)
    b.tube([(X(141, d), d, Z(543, d)), (X(142, d), d, CEIL)], .0015, M['cord'], 5)
    pinwheel(b, M, T((X(158.2, d), d, Z(546.5, d))) @ Ry(-38), .098, ('#7d4a78', '#dba436', '#e0b04a', '#7d7a48', '#b8503a', '#4f6a90'), .10)
    b.tube([(X(158.2, d), d + .004, Z(546.5, d)), (X(158.2, d), d + .01, CEIL)], .0015, M['cord'], 5)
    ball(b, T((X(167.0, d), d, Z(555.6, d))) @ Rz(12), .064, ('#d8a030', '#6f3f6c', '#d8a030', '#b8452c') * 2, '#e0b870', .16)
    b.tube([(X(167.0, d), d, Z(550.7, d)), (X(166.6, d), d, CEIL)], .0016, M['cord'], 5)
    for k in range(4):
        strew(b, BALL, [T((X(167, d), d, Z(549.4 - k * 2.1, d))) @ S(.0055)], [sweet('#e8d2a4')])
    mask(b, M, T((X(204.1, d), d, Z(555.0, d))) @ Rz(22), .158, .172, 'fox')
    mask(b, M, T((X(217.4, d), d, Z(556.2, d))) @ Rz(22), .165, .178, 'okame')
    mask(b, M, T((X(229.5, d), d, Z(556.5, d))) @ Rz(22), .165, .185, 'tengu')
    # the cord and its cards
    y = 12.95
    cord = lambda x: Z(558.2, y) - .075 * (1 - ((x + 7.1) / 1.45) ** 2)
    b.tube([(x, y, cord(x)) for x in np.linspace(-8.6, -5.56, 40)], .0022, sweet('#7a5634', .9, 0), 6)
    cards = ((146.2, 155.8, 560.6, 571.0, PLANE), (159.0, 169.8, 561.4, 576.0, ROBOT), (172.9, 183.0, 562.4, 575.4, TOP), (196.8, 207.9, 563.6, 576.0, FROG), (211.8, 222.6, 562.2, 574.4, YOYO),
             (134.0, 143.5, 560.0, 573.0, SUMO), (122.0, 131.0, 559.0, 571.5, MENKO), (110.0, 119.0, 557.0, 570.5, GOLDFISH), (97.0, 107.0, 555.0, 569.0, KITE), (235.0, 245.0, 560.5, 574.0, FUJI), (249.0, 259.5, 558.5, 573.0, TRAIN), (264.0, 274.0, 557.0, 570.0, KITE))
    for i, (c0, c1, r0, r1, art) in enumerate(cards):
        w, h, x = X(c1, y) - X(c0, y), Z(r0, y) - Z(r1, y), (X(c0, y) + X(c1, y)) / 2
        m = T((x, y - .006, Z(r1, y))) @ Rx(-2) @ Ry((-1.5, 1, -1, 1.2, -1.4, 1, 0)[i % 7])
        b.box(-w / 2, w / 2, 0, .0016, 0, h, M['paper'], .0006, m=m)
        art = [(tuple(.74 * v + .26 * q for v, q in zip(shade_hex(k0, .80), (.16, .085, .042))), q0) for k0, q0 in art]
        flat(b, [('#c09a68', [(.03, .03), (.97, .03), (.97, .045), (.03, .045)]), ('#c09a68', rc(.03, .955, .97, .97))] + art, w, h, m)
        rq = random.Random(i)
        cz, cx_ = rq.uniform(.3, .7), rq.uniform(.25, .75)
        flat(b, [('#8a6844', ln(.02, cz, .98, cz + rq.uniform(-.05, .05), .008)), ('#d8b888', ln(.02, cz + .012, .98, cz + .012, .005))] + [('#a07a50', el(rq.choice((rq.uniform(.04, .16), rq.uniform(.84, .95))), rq.uniform(.06, .94), rq.uniform(.012, .035), n=9)) for _ in range(5)]
             + [('#7a5836', [(0, 0), (rq.uniform(.08, .16), 0), (0, rq.uniform(.06, .12))])], w, h, m, -.0036)
        for s in (-.30, .30):
            b.tube([(m @ T((s * w, .0, h - .01))).translation, (x + s * w, y, cord(x + s * w))], .0014, M['cord'], 5)
            b.box(-.0045, .0045, -.006, .006, -.020, .022, M['top'], .0015, m=T((x + s * w, y - .003, max(Z(r0, y) + .004, cord(x + s * w) - .012))))
    return b.done(coll=c)


def lamp(c, M):
    """the only light: a clear bulb, warm, under its wide enamelled shade, gold inside (columns 173-199, rows 541-562)"""
    b = kit.Build(PART + '_lamp', 4)
    d = 12.20
    x, zr, r = X(186.0, d), Z(558.6, d), .134
    gold = kit.emissive('#eda232', 1.35)
    gold.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0, 0, 0, 1)
    gold.node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value = 0
    outer = kit.surface('lamp_shade', kit.hexcol('#4a2c16'), grain='brushed', rough=.32, metal=.35, coat=.4, wear=.5, wear_col=(.5, .3, .12), grime=.3, streaks=0, splash=0, extra=lambda g, bs, p, d, cc: (g.set(bs.inputs['Emission Color'], (.62, .30, .045)), g.set(bs.inputs['Emission Strength'], .34)))
    o = T((x, d, zr))
    oo, o = o, o @ Rx(-14)                                                 # (it hangs a little askew: its gold inside shows, as painted)
    b.lathe([(r, 0), (r * .985, .012), (r * .90, .028), (r * .70, .050), (r * .42, .068), (r * .24, .078), (.030, .088), (.026, .135), (.018, .155), (0, .156)], outer, 40, m=o)
    b.lathe([(.024, .070), (r * .40, .060), (r * .68, .042), (r * .88, .020), (r * .97, .004), (r * .999, 0)][::-1], gold, 40, m=o)
    b.lathe([(r * .965, -.003), (r * 1.01, -.004), (r * 1.02, .002), (r * .99, .005)], M['brass'], 40, m=o)
    b.cyl((0, 0, .020), .019, .060, M['brass'], m=o)
    bulb = kit.emissive((15.0, 9.6, 3.6), 1.0)
    b.lathe([(0, -.046), (.013, -.042), (.023, -.028), (.026, -.008), (.024, .012), (.018, .028), (.015, .036)], bulb, 18, m=o)
    b.tube([(x, d, zr + .16), (x, d, CEIL)], .0045, M['black'], 7)
    b.lathe([(0, 0), (.035, 0), (.030, -.018), (.008, -.028), (0, -.028)][::-1], M['black'], 14, m=T((x, d, CEIL)))
    b.light((x, d, zr - .050), 79, (1.0, .82, .62), .026)
    b.light((x, d - .32, zr + .04), 6.0, (1.0, .78, .54), .10)
    b.light((x + .05, 13.05, 2.06), 11.0, (1.0, .55, .20), .08)                        # its halo on the boards behind
    fill = len(b.lights)
    b.light((-5.86, 10.30, 1.75), 8, (1.0, .78, .58), .14)                         # the same light come back from the front boards and the sill
                         # what the shade lets through, on the beams and masks
    ob = b.done(coll=c)
    for q in ob.children:
        q.visible_camera = q.visible_glossy = False
    ob.children[fill]['fill'] = 1
    h = kit.Build(PART + '_lamp_halo', 4)                                       # the dusty air glowing round the bulb (a volume, for the stills)
    R0 = .225

    def air(mt, g):
        d = g.v('LENGTH', g.v('SUBTRACT', g.n('ShaderNodeNewGeometry').outputs['Position'], (x, d0, zr - .03)))
        k = g.m('POWER', g.step(d, R0, .0), 2.2)
        em = g.n('ShaderNodeEmission', {'Color': (1.0, .46, .11), 'Strength': g.m('MULTIPLY', k, 5.0)}).outputs[0]
        g.nt.links.new(em, g.n('ShaderNodeOutputMaterial').inputs['Volume'])
    d0 = d
    am = kit._cached('lamp_air', 1, air)
    h.lathe([(R0 * math.sin(t), -R0 * math.cos(t)) for t in np.linspace(0, math.pi, 15)], am, 24, m=T((x, d, zr - .03)))
    hb = h.done(coll=c)
    hb.visible_shadow = hb.visible_diffuse = hb.visible_glossy = False
    hb['stills_only'] = 1
    return ob


# ===================================================================================================================== counter, case, crate
def counter(c, M):
    b = kit.Build(PART + '_counter', 5)
    x0, x1, zt = X(158.2, DC), -5.56, .859
    b.box(x0 - .02, x1, DC, DC + .47, zt - .030, zt, M['top'], .006, .001, 0)
    b.box(x0, x1, DC + .012, DC + .44, zt - .052, zt - .030, M['slatgap'], .002, along=0)
    zb = Z(697.0, DC)
    b.box(x0, x1, DC + .045, DC + .06, zb, zt - .03, M['slatgap'], 0)
    for c0, c1 in ((159.6, 165.0), (166.4, 171.4), (172.8, 177.8), (179.2, 183.6), (185.2, 190.4), (192.0, 196.8), (198.2, 203.6), (205.0, 210.0), (211.4, 216.0), (217.4, 222.4), (223.8, 228.8), (230.2, 235.0), (236.4, 241.4), (242.6, 247.6), (249.0, 254.0), (255.4, 260.4), (261.8, 266.6), (268, 273), (274.4, 279)):
        p, q = X(c0 - .35, DC + .02), X(c1 + .35, DC + .02)
        if q < x1:
            b.box(p, q, DC + .024, DC + .046, zb + b.r.uniform(-.003, .003), zt - .034, M['slat'], .004, .0012, 2)
    b.box(x0, x1, DC + .030, DC + .05, zb - .014, zb + .012, M['slat'], .003, along=0)
    b.box(x0 + .02, x1, DC + .10, DC + .13, FL, zb, M['slatgap'], 0)
    b.box(x0, x0 + .03, DC + .03, DC + .45, FL, zt - .03, M['slat'], .004)
    b.box(x0, x1, DC + .47, YS, FL, .323, M['floor'], .004, along=0)                 # the platform she sits on
    # on it: the abacus and the coin tray, low, at the left; out of the painting's sight by the wall, the scales and a till
    o = T((x0 + .15, DC + .15, zt)) @ Rz(4)
    for a in ((-.13, .13, -.055, -.047), (-.13, .13, .047, .055), (-.13, -.122, -.055, .055), (.122, .13, -.055, .055), (-.13, .13, .018, .022)):
        b.box(*a, .001, .014, M['beam'], .002, m=o)
    bd = []
    for i in range(13):
        bx = -.110 + i * .0183
        b.cyl((bx, -.05, .008), .0011, .10, M['top'], axis='Y', seg=6, m=o)
        bd += [o @ T((bx, yy, .008)) @ S(.0078, .0048, .0066) for yy in (-.041, -.031, -.021, -.008 + .004 * (i % 3), .036 - .004 * (i % 2))]
    strew(b, BALL, bd, [sweet('#7a3a1c', .25, .8)] * len(bd))
    o = T((x0 + .36, DC + .10, zt)) @ S(.8) @ Rz(-5)
    b.lathe([(0, .002), (.062, .002), (.074, .012), (.070, .013), (.060, .005), (0, .005)], M['brass'], 28, m=o)
    strew(b, COOKIE, [o @ T((.035 * math.cos(i * 2.1) * (.4 + .1 * (i % 6)), .035 * math.sin(i * 2.1) * (.4 + .1 * (i % 6)), .006 + .0008 * i)) @ S(.0115, .0115, .0016) for i in range(11)], [M['steel'], M['brass'], M['steel']] * 4)
    o = T((-5.90, DC + .17, zt))
    sc = kit.enamel('#3d6a5c')
    b.box(-.09, .09, -.07, .07, 0, .05, sc, .012, m=o)
    b.box(-.07, .07, -.03, .03, .05, .20, sc, .014, m=o)
    b.lathe([(0, 0), (.055, 0), (.058, .006), (.052, .010), (0, .010)], M['cream'], 28, m=o @ T((0, -.030, .135)) @ Rx(90))
    b.box(-.0012, .0012, -.042, -.0405, .135, .178, M['black'], 0, m=o)
    b.cyl((0, 0, .20), .010, .04, M['steel'], m=o)
    b.lathe([(0, .240), (.085, .240), (.105, .262), (.102, .264), (.083, .245), (0, .245)], M['brass'], 32, m=o)
    strew(b, WRAP, [o @ T((.03 * math.cos(i), .03 * math.sin(i * 1.7), .256 + .004 * (i % 3))) @ spin(random.Random(i)) @ S(.011) for i in range(12)], [sweet(c, .2, .9) for c in (RED, GOLD, GRN) * 4])
    o = T((-5.69, DC + .17, zt))
    b.box(-.085, .085, -.09, .09, 0, .085, M['shelf'], .005, m=o)
    b.box(-.072, .072, -.094, -.088, .012, .060, M['edge'], .003, m=o)
    b.lathe([(0, 0), (.007, 0), (.006, .008), (.010, .014), (0, .018)], M['brass'], 10, m=o @ T((0, -.094, .036)) @ Rx(90))
    b.box(-.06, .06, -.07, .05, .085, .089, M['paper'], .001, m=o @ Rz(6))
    return b.done(coll=c)


def soda_case(c, M):
    """the cold case of marble sodas, white light in it (columns 146-158, rows 648-676), sweets on its top"""
    b = kit.Build(PART + '_soda_case', 6)
    d = 12.555
    x1, w = X(158.2, d), .60
    x0, zt = x1 - w, Z(648.6, d)
    dp = .28
    body = M['cream']
    tr = kit.varnished_wood('#4c2a18', grime=.3, streaks=0, splash=0)
    b.box(x0, x0 + .02, d + .01, d + dp, FL + .05, zt, body, .004)
    b.box(x1 - .02, x1, d + .01, d + dp, FL + .05, zt, tr, .004)
    b.box(x0, x1, d + dp - .02, d + dp, FL + .05, zt, body, .004)
    b.box(x0, x1, d, d + dp, zt - .035, zt, tr, .005)
    b.box(x0, x1, d + .005, d + dp, FL + .04, .50, body, .006)
    for k in range(7):
        b.box(x0 + .18, x1 - .18, d - .001, d + .006, .30 + k * .022, .309 + k * .022, M['black'], .001)
    for k in range(4):                                                       # its side, planked
        b.box(x1 - .004, x1 + .004, d + .012 + k * .067, d + .070 + k * .067, FL + .05, zt - .036, M['slat'], .003, .001, 2)
    zi0, zi1 = .52, zt - .035
    inn = kit.emissive((.34, .40, .375), 1.0)
    b.box(x0 + .02, x1 - .02, d + dp - .03, d + dp - .02, .50, zi1, inn, 0)
    fr = sweet('#eef1e8', .3, .5, .16)
    for p, q, r0, r1 in ((x0, x0 + .035, .50, zi1), (x1 - .026, x1 + .001, .50, zi1), (x0, x1, .50, .525), (x0, x1, zi1 - .024, zi1)):
        b.box(p, q, d - .012, d + .010, r0, r1, fr, .004)
    b.box(x0 + .035, x1 - .05, d - .002, d + .002, .52, zi1 - .02, M['glass'], 0)
    b.box(x0 + .05, x0 + .062, d - .034, d - .012, .62, .82, fr, .004)
    b.box(x0 + .08, x1 - .08, d + .06, d + .09, zi1 - .018, zi1 - .004, kit.emissive((1.1, 1.35, 1.25), 1.0), .004)
    zs = ((zi0 + .004), (zi0 + zi1) / 2 - .004)
    for z in zs:
        b.box(x0 + .02, x1 - .02, d + .03, d + dp - .03, z - .006, z, M['steel'], .001)
    teal = jar_glass('#c0d8d0', 1.5, .05)
    for k, z in enumerate(zs):
        for row in range(2):
            for i in range(9):
                px = x0 + .066 + i * .0575
                py = d + .075 + row * .115
                if px > x1 - .065 or (k, row, i) in ((0, 0, 2), (1, 0, 4), (0, 0, 6), (0, 1, 6)):
                    continue
                o = T((px, py, z)) @ Rz((i * 37 + k * 11) % 50 - 25)
                s = (zi1 - zi0) / .44
                b.lathe([(r * .90, h * s) for r, h in ((0, 0), (.024, 0), (.026, .006), (.026, .078), (.020, .088), (.018, .096), (.024, .106), (.025, .128), (.014, .150), (.012, .166), (.014, .170))], teal, 12, m=o)
                b.lathe([(r * .84, h * s) for r, h in ((0, .001), (.022, .004), (.022, .076), (.016, .09), (.020, .11), (.016, .126), (0, .128))], sweet('#3c5854', .10, 1.0), 10, m=o)
                b.lathe([(r * .95, h * s) for r, h in ((0, .164), (.0155, .164), (.0155, .182), (.010, .188), (0, .188))], sweet(('#e8e4da', '#3f78b0')[(i + k) % 2], .35, .4), 10, m=o)
                b.box(-.017, .017, -.0242, -.0235, .030 * s, .060 * s, sweet('#ecebe0', .5, .1), 0, m=o)
    b.light(((x0 + x1) / 2, d + .05, zi1 - .03), 2.3, (.92, 1.0, .96), (.45, .03), 'AREA', to=(0, .25, -1))
    b.light(((x0 + x1) / 2, d - .03, .80), 4.5, (.70, 1.0, .95), (.45, .30), 'AREA', to=(0, -1, -.6))
    gl = sweet('#f4f6ee', .2, .5, .9)                                       # the white points on the bottles
    for z in zs:
        for i in range(9):
            px = x0 + .066 + i * .0575
            if px < x1 - .065:
                strew(b, BALL, [T((px - .010, d + .050, z + q)) @ S(w_, .002, h_) for q, w_, h_ in ((.066, .0028, .016), (.118, .004, .007), (.160, .005, .004))], [gl] * 3)
    rnd = random.Random(3)
    at = lambda c0, c1, r1, *a: tray(b, X(c0, d + .05), X(c1, d + .05), zt, d + .035, .15, Z(r1, d + .05) - zt, *a, rnd=rnd)
    at(145.0, 151.2, 635.5, '#c8a070', 'flower', '#b8302a', '#e8b23c', ('stick', (RED, '#d8503c', PINK, CREAM)))
    at(151.6, 157.8, 638.6, '#d8a83c', 'flower', '#f0dca0', '#b8302a', ('wrap', (GOLD, YEL, ORANGE, '#f0d890')))
    at(134.5, 144.5, 637.0, '#4f7a8a', 'dot', '#f0dca0', '#b8302a', ('lolly', (RED, ORANGE, PINK)))
    at(118, 133.8, 638.0, '#b8302a', 'flower', '#f0dca0', '#e8b23c', ('pack', ('#b8302a', '#e0a038', '#4f7a8a')))
    return b.done(coll=c)


def ball_crate(c, M):
    """the crate of beach balls by the door's post (columns 205-219, rows 687-715)"""
    b = kit.Build(PART + '_ball_crate', 7)
    d = 11.28
    x0, x1, z1 = X(205.0, d), -5.542, Z(687.2, d)
    dp, m = .34, M['crate']
    z0 = FL
    h = z1 - z0
    pw = .050
    for x in (x0, x1 - pw):
        for y in (d, d + dp - .016):
            b.box(x, x + pw, y, y + .016, z0, z1, m, .003, .001, 2)
    for x in (x0 + .002, x1 - .018):
        for k in range(3):
            b.box(x, x + .014, d + .016, d + dp - .016, z0 + .012 + k * h / 3, z0 + (k + 1) * h / 3 - .010, m, .003, .001, 1)
    for y in (d + .004, d + dp - .018):
        for r0, r1 in ((687.3, 692.6), (701.2, 707.0), (713.6, 714.9)):
            b.box(x0 + pw, x1 - pw, y, y + .014, max(z0, Z(r1, d)), Z(r0, d), m, .003, .001, 0)
        b.box(x0 + pw, x1 - pw, y + .034 if y < d + .1 else y - .006, y + .040 if y < d + .1 else y, z0 + .01, z1 - .03, M['shelf2'], .002, .001, 0)
    for r0, r1 in ((693.6, 700.2), (708.0, 712.6)):
        b.box(x0 + pw + .012, x1 - pw - .012, d + .020, d + .034, Z(r1, d), Z(r0, d), m, .003, .001, 0)
    b.box(x0 + .01, x1 - .01, d + .01, d + dp - .01, z0 + .004, z0 + .016, m, .002)
    for a in ((x0, x1, d - .002, d + .018), (x0, x0 + .018, d, d + dp), (x0, x1, d + dp - .018, d + dp)):
        b.box(a[0], a[1], a[2], a[3], z1 - .004, z1 + .010, M['crate2'], .003)
    for a in ((x0 - .001, x0 + .005, d - .003, d + .004, z0 + .01, z1), (x0 + pw - .006, x0 + pw - .001, d - .002, d + .002, z0 + .02, z1 - .01)):
        b.box(*a, sweet('#f0c898', .6, .1, .06), .001)
    nail = M['white']
    for r in (689, 691, 702.5, 705.5):
        for x in (x0 + .012, x0 + .036, x1 - .012, x1 - .036):
            strew(b, BALL, [T((x, d - .0005, Z(r, d))) @ S(.0042, .0022, .0042)], [nail])
    ball(b, T((X(209.3, d + .11), d + .11, Z(679.4, d + .11))) @ Rz(-8) @ Rx(24) @ Ry(20), .0715, ('#3d5878', '#b49021', '#efe3cf', '#b82a1c', '#fbc209', '#d8260c', '#f2ead8', '#526d90'), '#f2ead8', .20)
    ball(b, T((X(218.0, d + .09), d + .09, Z(686.2, d + .09))) @ Rz(30) @ Rx(-60), .072, ('#e07f9c', '#f2e6da') * 4, '#f2e6da', .18)
    m3 = T((X(219.6, d + .22), d + .22, Z(675.5, d + .22)))
    ball(b, m3 @ Rx(8), .066, ('#c63524',) * 8, '#5a8a50', .55)
    rnd = random.Random(8)
    fl = []
    for _ in range(46):
        a, e = rnd.uniform(0, TAU), rnd.uniform(-.7, .9)
        n = Vector((math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e)))
        fl.append(m3 @ T(n * .0655) @ n.to_track_quat('Z', 'Y').to_matrix().to_4x4() @ S(rnd.uniform(.004, .009), .004, .0012))
    strew(b, BALL, fl, [sweet('#f2e2c8')] * len(fl))
    ball(b, T((x0 + .24, d + .24, z1 - .02)), .07, ('#3f78b0', '#f2ead8') * 4, '#e0a838', .2)
    pinwheel(b, M, T((x1 - .05, d + .26, z1 + .34)), .07, ('#e0a038', '#c8402c', '#3f78b0', '#e0a038'), .5)
    return b.done(coll=c)


# ===================================================================================================================== the rest of the shop
def shop_room(c, M):
    obs = []
    b = kit.Build(PART + '_shop', 8)
    # floor: long boards from wall to wall, across the door's view; joists and ceiling; dark boarded walls
    y, i = YN + .10, 0
    while y < YW - .01:
        w = min(.088, YW - y)
        e = [XP - .02, XP + .9 + b.r.uniform(0, 1.3), XF - .035]
        for p, q in zip(e, e[1:]):
            b.box(p + .0008, q - .0008, y + .0007, y + w - .0007, FL - .03, FL + b.r.uniform(-.0006, .0006), M['floor' if y + b.r.uniform(-.25, .25) < 11.75 else 'floor2'], .0022, 0, 0)
        y += w
    b.box(XF - .10, XF + .006, 9.990, 11.02, FL - .100, FL - .006, M['floor'], .010, .001, 1)                 # its nosing, which the street sees lit
    b.box(XB + .1, XF - .03, YN + .05, YF - .05, .16, FL - .03, M['dark'], 0)
    b.box(XB + .1, XF - .02, YN + .05, YF - .05, CEIL + .012, ZT - .005, M['dark'], 0)
    x = XP
    while x < XF - .05:
        b.box(x + .001, min(x + .15, XF - .04) - .001, YN + .1, YW, CEIL, CEIL + .014, M['ceil'], .002, along=1)
        x += .15
    for y in (9.85, 10.75, 11.62, 12.44, 13.30):
        b.box(XP, XF - .035, y, y + .075, CEIL - .068, CEIL, M['beam'], .006, .002, 0)
    # the near wall's shelves, the partition's
    obs.append(b.done(coll=c))
    for name, m, L, seed, gap in (('near', T((-7.16, YN + .140, 0)) @ Rz(180), 2.9, 11, None), ('side', T((XP, 11.56, 0)) @ Rz(90), 3.9, 12, (.02, .86))):
        b = kit.Build(PART + '_' + name + '_wall', seed)
        b.M = m
        rnd = random.Random(seed)
        x = -L / 2
        while x < L / 2:
            q = min(x + rnd.uniform(.11, .15), L / 2)
            for za, zb in (((FL, CEIL),) if not gap or q < gap[0] or x > gap[1] else ((2.0, CEIL),)):
                b.box(x + .001, q - .001, 0, .014, za, zb, M['wall'], .002, along=2)
            x = q
        dp = .20
        runs = [(-L / 2 + .03, L / 2 - .25)] if not gap else [(-L / 2 + .25, gap[0] - .07), (gap[1] + .07, 1.55)]
        for x0, x1 in runs:
            n = max(1, round((x1 - x0) / 1.0))
            for i in range(n + 1):
                x = x0 + (x1 - x0) * i / n
                b.box(x - .012, x + .012, -dp, 0, FL, 2.02, M['shelf'], .003, .001, 2)
            b.box(x0, x1, -.01, 0, FL, 2.02, M['dark'], 0)
            lev = (.62, .90, 1.17, 1.45, 1.74, 2.02)
            for z in lev:
                b.box(x0 - .02, x1 + .02, -dp - .004, 0, z - .02, z, M['shelf'], .003, .001, 0)
                b.box(x0 - .02, x1 + .02, -dp - .009, -dp - .003, z - .022, z - .001, M['edge'], .002, .0008, 0)
            for i in range(n):
                p, q = x0 + (x1 - x0) * i / n + .014, x0 + (x1 - x0) * (i + 1) / n - .014
                for k, z in enumerate(lev[:-1]):
                    prices(b, p, q, z, -dp - .010, rnd, .42)
                    if (k + i + seed) % 3 == 0:
                        box_shelf(b, p, q, z, -dp + .01, dp - .01, rnd, .20)
                    elif (k + i + seed) % 3 == 1:
                        jar_shelves(b, M, p, q, z, -dp / 2, rnd)
                    else:
                        tray_shelf(b, p, q, z, -dp, dp - .01, rnd, .16)
                for k in range(2):
                    b.box(p, q, -dp + .004, -dp + .02, FL + .02 + k * .18, FL + .19 + k * .18, M['shelf2'], .004, along=0)
                    b.lathe([(0, 0), (.010, 0), (.007, .010), (.013, .018), (0, .024)], M['brass'], 10, m=T(((p + q) / 2, -dp + .004, FL + .105 + k * .18)) @ Rx(90))
            box_shelf(b, x0, x1, 2.02, -dp + .01, dp - .01, rnd, .16)
        if gap:                                                       # the way to the back room, its noren
            for x in gap:
                b.box(x - .03, x + .03, -.03, .05, FL, 2.02, M['beam'], .005)
            b.box(gap[0] - .05, gap[1] + .05, -.035, .05, 1.99, 2.07, M['beam'], .005)
        obs.append(b.done(coll=c))
    obs.append(kit.noren(.84, .62, panels=3, colour='#31406c', at=(XP + .05, 12.0, 1.98), face='+X', coll=c, name=PART + '_inner_noren'))

    # the front wall's inside: a bench of stock, strings of balls, a clock, the year's calendar
    b = kit.Build(PART + '_shop_front_inside', 13)
    rnd = random.Random(13)
    b.M = T((XF - .115, 12.2, 0)) @ Rz(-90)
    x = -1.30
    while x < 1.0:
        b.box(x + .001, x + .129, 0, .014, FL, CEIL, M['wall'], .002, along=2)
        x += .13
    for k, (px, n) in enumerate(((-1.06, 9), (-.98, 7), (.98, 8))):
        for i in range(n):
            strew(b, BALL, [T((px + .01 * (i % 2), -.05, 2.20 - i * .075)) @ S(.034)], [sweet(('#c8402c', '#e0a838', '#3f78b0', '#e58a92', '#8aa84a', '#f0e0c0')[(i + k) % 6], .3, .6)])
        b.tube([(px, -.05, CEIL), (px, -.05, 2.2 - n * .075)], .0015, M['cord'], 5)
    b.lathe([(0, 0), (.15, 0), (.155, .01), (.155, .035), (.14, .045)], M['beam'], 36, m=T((.35, 0, 1.95)) @ Rx(90))
    b.lathe([(0, .030), (.14, .030)], sweet('#efe2c4', .5), 36, m=T((.35, 0, 1.95)) @ Rx(90))
    flat(b, [('#1a1210', ln(.5, .5, .5, .84, .03)), ('#1a1210', ln(.5, .5, .70, .40, .04))] + [('#1a1210', ln(.5 + .40 * math.cos(TAU * i / 12), .5 + .40 * math.sin(TAU * i / 12), .5 + .46 * math.cos(TAU * i / 12), .5 + .46 * math.sin(TAU * i / 12), .02)) for i in range(12)], .28, .28, T((.35, -.033, 1.81)))
    for px, pz, w, hh, art in ((-.80, 1.52, .30, .38, FUJI), (-.80, 1.02, .30, .38, KITE), (.66, 1.18, .34, .44, GOLDFISH), (.20, 1.20, .30, .38, TRAIN)):
        for a in ((px - w / 2 - .02, px - w / 2, pz - .02, pz + hh + .02), (px + w / 2, px + w / 2 + .02, pz - .02, pz + hh + .02), (px - w / 2, px + w / 2, pz + hh, pz + hh + .02), (px - w / 2, px + w / 2, pz - .02, pz)):
            b.box(a[0], a[1], -.022, 0, a[2], a[3], M['shelf'], .003)
        b.box(px - w / 2, px + w / 2, -.010, 0, pz, pz + hh, M['paper'], 0)
        flat(b, [(tuple(.70 * v + .30 * q for v, q in zip(shade_hex(k0, .78), (.26, .15, .07))), q0) for k0, q0 in art], w, hh, T((px, -.0104, pz)))
        b.box(px - w / 2, px + w / 2, -.0165, -.0155, pz, pz + hh, jar_glass('#fbfbfc', .35, .03), 0)
    b.box(-.45, .72, -.15, 0, .86, .88, M['shelf'], .003, along=0)
    for px in (-.36, .62):
        b.prism([(px, .86), (px + .018, .86), (px + .018, .74), (px, .74)], .10, M['shelf'])
    box_shelf(b, -.43, .10, .88, -.14, .15, rnd, .14)
    tray_shelf(b, .12, .70, .88, -.145, .14, rnd, .15)
    b.box(-.52, -.18, -.006, 0, 1.40, 1.88, M['paper'], .001)
    flat(b, [('#c8402c', rc(.05, .55, .95, .95)), ('#f2d9b0', el(.5, .74, .16, .11)), ('#3f6fa0', [(.05, .55), (.95, .55), (.72, .66), (.5, .60), (.3, .68)])] + [('#4a3a30', rc(.08 + .125 * (i % 7), .44 - .08 * (i // 7), .13 + .125 * (i % 7), .47 - .08 * (i // 7))) for i in range(31)], .34, .48, T((-.35, -.006, 1.40)))
    obs.append(b.done(coll=c))

    # the tall shelf's end, seen from the street through the pane: paper strips, a paper balloon string
    b = kit.Build(PART + '_shelf_end', 15)
    b.M = T((-5.690, YN + .245, 0)) @ Rz(90)
    b.box(-.115, .115, 0, .022, FL, 2.24, M['edge'], .004, along=2)
    for k, (tx, px, z, h) in enumerate((('ラムネ', -.030, 1.62, .46), ('あめ玉', .062, 1.56, .44), ('くじ', -.030, 1.20, .32), ('十円', .062, 1.14, .30))):
        b.box(px - .040, px + .040, -.002, 0, z, z + h, sweet(('#e8d8b4', '#d8a84c', '#e0c8a0', '#c8503c')[k], .8, 0, .10), .0006, m=T((px, 0, z + h)) @ Ry((-1.5, 1, 2, -1)[k]) @ T((-px, 0, -z - h)))
        b.text(tx, .050, sweet(('#a82a20', '#2a2420', '#2a2420', '#f4e8cc')[k], .7, 0), at=(px, -.0022, z + h / 2), depth=.0008, vertical=True, length=h * .80)
    for k in range(6):
        strew(b, BALL, [T((-.01 + .012 * (k % 2), -.045, 1.06 - .075 * k)) @ S(.033)], [sweet(('#c8402c', '#e0a838', '#3f78b0', '#e58a92', '#8aa84a', '#f0e0c0')[k], .3, .6)])
    b.tube([(-.005, -.045, 1.10), (-.005, -.045, .62)], .0015, M['cord'], 5)
    obs.append(b.done(coll=c))
    b = kit.Build(PART + '_second_lamp', 16)                                 # a second lamp over the table, out of the painting's sight
    lx, ly = -7.72, 10.62
    b.lathe([(.14, 0), (.136, .01), (.09, .05), (.03, .075), (.02, .11), (0, .115)], M['cream'], 30, m=T((lx, ly, 2.06)))
    b.lathe([(0, -.04), (.02, -.034), (.026, -.014), (.02, .01), (.014, .03)], kit.emissive((7.0, 4.4, 1.7), 1.0), 16, m=T((lx, ly, 2.07)))
    b.tube([(lx, ly, 2.17), (lx, ly, CEIL)], .004, M['black'], 6)
    b.light((lx, ly, 2.0), 20, (1.0, .72, .44), .05)
    ob = b.done(coll=c)
    ob.children[0].visible_camera = ob.children[0].visible_glossy = False
    obs.append(ob)

    # the middle of the room, left of the door's view: a low table of bread and baskets, two capsule machines
    b = kit.Build(PART + '_shop_table', 14)
    rnd = random.Random(14)
    b.M = T((-7.18, 10.52, 0))
    cloth = kit.fabric('#a82c28', thin=0)
    tw, td, th = .92, .56, .80
    b.box(-tw / 2, tw / 2, -td / 2, td / 2, th - .025, th, M['top'], .004, along=0)
    for sx in (-1, 1):
        for sy in (-1, 1):
            b.box(sx * (tw / 2 - .03) - .022, sx * (tw / 2 - .03) + .022, sy * (td / 2 - .03) - .022, sy * (td / 2 - .03) + .022, FL, th - .02, M['beam'], .004)
    b.box(-tw / 2 - .006, tw / 2 + .006, -td / 2 - .006, td / 2 + .006, th, th + .004, cloth, .002)
    for a, L, dd in ((0, tw, td), (90, td, tw), (180, tw, td), (270, td, tw)):
        mm = Rz(a) @ T((0, -dd / 2 - .006, th))
        b.sheet(lambda u, v: ((u - .5) * L, -.012 * (1 - v) - .012 * (1 - v) * np.sin(u * L * 42), -.24 * (1 - v)), 60, 6, cloth, thick=.002, m=mm)
        fw = []
        for i in range(int(L / .12)):
            for k in range(2):
                fx, fz = -L / 2 + .07 + i * .12 + .05 * (k % 2), -.19 + k * .10
                for q in range(5):
                    fw.append(('#f0dcc0', el(.5 + (fx + .016 * math.cos(TAU * q / 5)) / L, (fz + .016 * math.sin(TAU * q / 5) + .24) / .24, .012 / L, .012 / .24, 8)))
        flat(b, fw, L, .24, mm @ T((0, -.028, -.24)))
    for cx, cy, rr, kk in ((-.26, -.06, .17, 'bread'), (.17, .08, .15, 'pack')):
        o = T((cx, cy, th + .004))
        b.lathe([(0, 0), (rr * .82, 0), (rr * .88, .02), (rr, .11), (rr * 1.04, .118), (rr * 1.0, .125), (rr * .95, .11), (rr * .84, .02), (0, .015)], M['straw'], 32, m=o, rib=lambda t, z: 1 + .018 * math.sin(16 * t + z * 160))
        ps = [(x * .9, y * .9, .03 + z * .9) for x, y, z in packing(rr * .92, .12, .034, rnd)]
        strew(b, LUMP, [o @ T(p) @ spin(rnd) @ S(.035, .035, .028) for p in ps], [sweet(rnd.choice(('#d89a4c', '#c07c34', '#e0b068') if kk == 'bread' else ('#c8402c', '#e0a838', '#e58a92')), .45, .3) for _ in ps])
    jar(b, M, .36, -.14, th + .004, .085, .27, 'cookie', (TAN, GOLD, BRN), 'steel', rnd)
    b.M = Matrix()
    for i, (cc, yy) in enumerate((('#b8281e', 12.62), ('#2f5f98', 13.02))):
        b.M = T((XP + .24, yy, FL)) @ Rz(90)
        mt = sweet(cc, .3, .7)
        b.box(-.15, .15, -.15, .15, 0, .36, M['beam'], .006)
        b.box(-.135, .135, -.135, .135, .36, .66, mt, .022)
        b.lathe([(0, .655), (.135, .655), (.140, .665), (.140, .690), (.118, .705), (0, .705)], mt, 32)
        b.box(-.075, .075, -.141, -.133, .50, .645, M['steel'], .006)                     # the coin plate, its crank
        b.lathe([(0, 0), (.048, 0), (.048, .010), (.040, .016), (0, .016)], M['steel'], 28, m=T((0, -.141, .575)) @ Rx(90))
        b.box(-.040, .040, -.182, -.157, .565, .585, M['steel'], .006, m=T((0, 0, .575)) @ Ry(28) @ T((0, 0, -.575)))
        b.box(.052, .062, -.146, -.139, .60, .632, M['black'], .001)
        b.box(-.060, .060, -.139, -.125, .375, .475, M['black'], .004)                     # the chute and its flap
        b.box(-.066, .066, -.175, -.130, .365, .380, M['steel'], .004)
        b.box(-.054, .054, -.150, -.144, .425, .478, M['steel'], .003, m=T((0, -.145, .478)) @ Rx(-24) @ T((0, .145, -.478)))
        b.box(-.05, .05, -.1365, -.1345, .655, .656, M['black'], 0)
        zc, rg = .855, .168
        b.lathe([(rg * math.sin(t), zc - rg * math.cos(t)) for t in np.linspace(.62, math.pi - .55, 18)], M['jar'], 32)
        for a0, a1, t0, t1, kk in ((-50, -34, 1.0, 1.7, .22), (-31, -28, 1.1, 1.6, .12), (44, 50, 1.0, 1.9, .16)):
            b.sheet(lambda u, v: (1.006 * rg * np.sin(t0 + (t1 - t0) * v) * np.sin(np.radians(a0 + (a1 - a0) * u)), -1.006 * rg * np.sin(t0 + (t1 - t0) * v) * np.cos(np.radians(a0 + (a1 - a0) * u)), zc - rg * 1.006 * np.cos(t0 + (t1 - t0) * v)), 5, 12, glint(kk))
        for zz, rr_ in ((.716, .104), (.986, .100)):
            b.tube([(rr_ * math.cos(t), rr_ * math.sin(t), zz) for t in np.linspace(0, TAU, 33)[:-1]], .007, M['steel'], 8, closed=True)
        b.lathe([(0, .990), (.096, .990), (.104, 1.000), (.098, 1.022), (.05, 1.045), (.022, 1.050), (.022, 1.066), (0, 1.070)], mt, 32)
        ms = []
        for pz in np.arange(.755, .90, .050):
            q = math.sqrt(max(0, (rg - .040) ** 2 - (pz - zc) ** 2))
            for rr in (q, q - .058, q - .116):
                if rr > -.02:
                    n = max(1, int(TAU * max(rr, 0) / .060))
                    ms += [T((rr * math.cos(TAU * (k + pz * 9) / n), rr * math.sin(TAU * (k + pz * 9) / n), pz)) @ spin(rnd) @ S(.0285) for k in range(n)]
        strew(b, uvball(12, 6, 1), ms, [(sweet(rnd.choice((RED, YEL, BLU, GRN, PINK)), .3, .6), sweet('#f0e6d8', .3, .6)) for _ in ms])
    obs.append(b.done(coll=c))
    return obs


def back_room(c, M):
    """behind the partition: two mats, a low table and its tea, the kettle, the stock"""
    obs, x0, x1, y0, y1 = [], XB + .140, XP - .06, YN + .140, 13.560
    b = kit.Build(PART + '_back_room', 21)
    rnd = random.Random(21)
    for side, L, m in (('far', x1 - x0, T(((x0 + x1) / 2, y1, 0))), ('near', x1 - x0, T(((x0 + x1) / 2, y0, 0)) @ Rz(180)), ('part', y1 - y0, T((x1, (y0 + y1) / 2, 0)) @ Rz(-90)), ('back', y1 - y0, T((x0, (y0 + y1) / 2, 0)) @ Rz(90))):
        b.M = m
        ops = {'far': [(-.55, 1.15, .15, 1.95)], 'near': [], 'part': [(.02 - .0 - .88, 0, -.00, 2.0)], 'back': [(-.1 - 1.72 + .28, 0, -.62, 2.10), (.35, 1.10, 1.45, 1.90)]}[side]
        if side == 'part':
            ops = [(11.54 - 12.44, 0, 11.54 - 11.58, 2.0)]
        for xs, za, zb in kit._cells(L, CEIL - FL, [(o[0], max(0, o[1] - FL), o[2], o[3] - FL) for o in ops]):
            b.box(xs[0], xs[1], 0, .02, FL + za, FL + zb, M['plaster'], 0)
        for z, h in ((FL + .72, .05), (FL, .08), (2.02, .06)):
            for a, q in kit._spans(-L / 2, L / 2, [(o[0], o[2]) for o in ops if o[1] < z + h and o[3] > z]):
                b.box(a, q, -.012, .004, z, z + h, M['beam'], .003, along=0)
        for xs, za, zb in kit._cells(L, .70, [(o[0], max(0, o[1] - FL - .05), o[2], .75) for o in ops if o[1] < .9]):
            n = max(1, round((xs[1] - xs[0]) / .13))
            for i in range(n):
                b.box(xs[0] + (xs[1] - xs[0]) * i / n + .001, xs[0] + (xs[1] - xs[0]) * (i + 1) / n - .001, -.006, .003, FL + za, FL + zb, M['shelf2'], .002, along=2)
    b.M = Matrix()
    # the floor: boards by the door, a raised matted part
    y = y0
    while y < y1 - .01:
        b.box(x0, x1 + .05, y + .001, min(y + .12, y1) - .001, FL - .03, FL, M['floor'], .002, along=0)
        y += .12
    zt, ym = FL + .16, 11.55
    b.box(x0, x1 - .62, ym, y1, FL, zt - .03, M['beam'], .006, along=0)
    w = (x1 - .62 - x0) / 2
    for i in range(2):
        a = x0 + i * w
        b.box(a + .002, a + w - .002, ym + .05, y1 - .002, zt - .03, zt, M['tatami'], .004, along=1)
        for q in (a + .002, a + w - .036):
            b.box(q, q + .034, ym + .05, y1 - .002, zt - .01, zt + .0012, M['heri'], .001, along=1)
    b.box(x0, x1 - .60, ym, ym + .05, FL, zt + .004, M['beam'], .005, along=0)
    cx, cy = (x0 + x1 - .62) / 2, 12.55
    o = T((cx, cy, zt))
    for i in range(5):
        b.box(-.46, .46, -.30 + .12 * i + .0006, -.30 + .12 * (i + 1) - .0006, .312, .342, M['top'], .003, along=0, m=o)
    for a in (-.30, .27):
        b.box(-.46, .46, a, a + .03, .27, .312, M['beam'], .003, along=0, m=o)
    for px in (-.43, .39):
        for py in (-.28, .24):
            b.box(px, px + .04, py, py + .04, 0, .312, M['beam'], .004, m=o)
    for px, py, cc in ((-.14, -.10, '#c8d0c0'), (.16, .07, '#d8c8b0')):
        b.lathe([(0, .342), (.022, .342), (.034, .375), (.036, .405), (.032, .405), (.028, .36), (0, .352)], kit.ceramic(cc), 18, m=o @ T((px, py, 0)))
        b.lathe([(0, .392), (.030, .392)], sweet('#8a8a3a', .1, .5), 16, m=o @ T((px, py, 0)))
    b.lathe([(0, .342), (.05, .342), (.07, .37), (.072, .40), (.05, .435), (.02, .445), (.012, .46), (0, .465)], kit.ceramic('#6a3a28'), 24, m=o @ T((.02, .14, 0)))
    b.tube([(cx + .09, cy + .14, zt + .385), (cx + .115, cy + .14, zt + .40), (cx + .125, cy + .14, zt + .43)], [.011, .009, .007], kit.ceramic('#6a3a28'), 10)
    b.lathe([(0, .342), (.08, .342), (.095, .358), (.088, .358), (0, .348)], M['straw'], 24, m=o @ T((-.05, -.24, 0)))
    for i in range(5):
        strew(b, COOKIE, [o @ T((-.05 + .04 * math.cos(i * 1.26), -.24 + .04 * math.sin(i * 1.26), .352)) @ Rx(rnd.uniform(-12, 12)) @ S(.028, .028, .010)], [sweet('#b8702c', .5, .1)])
    for px, py, cc in ((.04, .62, '#7a2c34'), (.10, -.64, '#34466e')):
        fa, fb2, fc = kit.fabric(cc, thin=0), kit.fabric(shade_hex(cc, 1.9), thin=0), kit.fabric('#c8b48c', thin=0)
        puff = lambda u, v: np.clip(np.sin(math.pi * u) * np.sin(math.pi * v), 0, 1) ** .42 * (1 - .45 * np.exp(-((u - .5) ** 2 + (v - .5) ** 2) * 420))

        def weave(u, v):                                                         # a woven check, two lines and a knot
            a, c_ = (u * 9) % 1, (v * 9) % 1
            o_ = np.where((a < .30) ^ (c_ < .30), 1, 0)
            return np.where((np.abs(a - .15) < .05) | (np.abs(c_ - .15) < .05), 2, o_)
        mm = o @ T((px, py, 0)) @ Rz(7)
        wob = lambda u, v: .002 * np.sin(u * 23 + v * 9) * np.sin(math.pi * v)
        paint(b, lambda u, v: ((u - .5) * .50 + wob(v, u), (v - .5) * .50 + wob(u, v), .032 + .066 * puff(u, v)), 90, 90, [fa, fb2, fc], weave, mm)
        paint(b, lambda u, v: ((.5 - u) * .50 - wob(v, 1 - u), (v - .5) * .50 + wob(1 - u, v), .030 - .026 * puff(u, v)), 20, 20, [fa], lambda u, v: 0 * u, mm)
        b.tube([tuple((mm @ Vector((qx * .25 + wob(.5, .5), qy * .25, .031)))) for qx, qy in [(1, t) for t in np.linspace(-1, 1, 9)] + [(t, 1) for t in np.linspace(.8, -1, 9)] + [(-1, t) for t in np.linspace(.8, -1, 9)] + [(t, -1) for t in np.linspace(-.8, .8, 8)]], .0055, fa, 6, closed=True)
    for p0, p1 in (((x0 + .045, 11.80, 1.985), (x0 + .045, 13.08, 1.985)), ((-10.42, y1 - .045, 2.035), (-9.54, y1 - .045, 2.035))):   # the curtains' rods
        b.tube([p0, p1], .009, M['brass'], 10)
        for q in (p0, p1):
            strew(b, BALL, [T(q) @ S(.017)], [M['brass']])
    # by the walls: the calendar, a shelf and its radio, a work coat on its peg, the papers on the mat
    b.box(x0 + 1.30, x0 + 1.62, y1 - .008, y1, 1.30, 1.76, M['paper'], .001)
    flat(b, [(c0, [(px, .42 + pz * .56) for px, pz in q]) for c0, q in FUJI] + [('#4a3a30', rc(.08 + .125 * (i % 7), .33 - .07 * (i // 7), .13 + .125 * (i % 7), .36 - .07 * (i // 7))) for i in range(30)], .32, .46, T((x0 + 1.46, y1 - .008, 1.30)))
    sx0, sx1 = x0 + .02, x0 + .72
    b.box(sx0, sx1, y1 - .19, y1 - .002, 2.005, 2.025, M['shelf'], .003, along=0)
    rd = sweet('#8a3a2c', .35, .5)
    b.box(x0 + .46, x0 + .74, y1 - .40, y1 - .29, zt + .42, zt + .575, rd, .014)
    b.box(x0 + .475, x0 + .625, y1 - .405, y1 - .398, zt + .44, zt + .555, M['straw'], .003)
    b.lathe([(0, 0), (.024, 0), (.022, .008), (0, .008)], M['cream'], 20, m=T((x0 + .685, y1 - .40, zt + .52)) @ Rx(90))
    b.tube([(x0 + .72, y1 - .32, zt + .57), (x0 + .84, y1 - .33, zt + .82)], .0022, M['steel'], 6)
    pbox(b, x0 + .06, x0 + .26, 2.025, 2.12, y1 - .18, .14, '#8a7a5c', 'plain')
    pbox(b, x0 + .28, x0 + .50, 2.025, 2.10, y1 - .18, .14, '#5a6a80', 'check', '#c8c0c8')
    b.box(x0 + 1.72, x1 - .06, y1 - .020, y1 - .002, 1.66, 1.71, M['beam'], .003, along=0)    # a rail of pegs: a cap of straw, a towel
    for k in range(4):
        b.cyl((x0 + 1.77 + k * .075, y1 - .075, 1.685), .007, .06, M['top'], axis='Y', seg=10)
    b.lathe([(.165, 0), (.160, .006), (.085, .020), (.075, .075), (.05, .095), (0, .10)], M['straw'], 32, m=T((x0 + 1.84, y1 - .03, 1.56)) @ Rx(82), rib=lambda t, z: 1 + .010 * math.sin(40 * t + z * 300))
    for k in range(3):                                                      # the folded quilts, by the partition
        b.sheet(lambda u, v: (x1 - 1.20 + u * .46, y1 - .62 + v * .56, zt + .07 + .092 * k + .004 * np.sin(u * 9 + k) * np.sin(v * 11) + .050 * (np.sin(math.pi * u) * np.sin(math.pi * v)) ** .3), 16, 16, kit.fabric(('#b8a888', '#7a8aa0', '#a86a5c')[k], thin=0), thick=.068)
    for q in (-.06, .06):                                                   # slippers at the step
        b.sheet(lambda u, v: ((u - .5) * .085 * (1 - .25 * (2 * v - 1) ** 2), v * .24, .012 + .035 * np.clip(v * 2 - 1, 0, 1) * np.sin(math.pi * u)), 8, 12, kit.fabric('#8a3a3c', thin=0), thick=.010, m=T((cx + .2 + q, ym - .32, FL + .004)))
    # the ring and its kettle, on a low chest by the far wall
    kx, ky = x0 + .33, y1 - .24
    b.box(x0 + .03, x0 + .78, y1 - .44, y1 - .03, zt, zt + .42, M['shelf'], .006, along=0)
    for i in range(3):
        b.box(x0 + .05 + i * .24, x0 + .27 + i * .24, y1 - .452, y1 - .436, zt + .03, zt + .39, M['shelf2'], .004, along=0)
        b.box(x0 + .13 + i * .24, x0 + .19 + i * .24, y1 - .462, y1 - .450, zt + .30, zt + .315, M['iron'], .003)
    o = T((kx, ky, zt + .42))
    b.lathe([(0, 0), (.13, 0), (.13, .035), (.11, .05), (.06, .05), (.05, .035), (0, .035)], M['iron'], 28, m=o)
    al = kit.bare_metal('#b8b0a0', rough=.3)
    b.lathe([(0, .055), (.095, .055), (.115, .075), (.118, .12), (.10, .165), (.05, .185), (.045, .19), (.012, .196), (.012, .21), (.018, .222), (0, .228)], al, 30, m=o)
    b.tube([(kx + .10, ky, zt + .50), (kx + .15, ky, zt + .55), (kx + .17, ky, zt + .60)], [.02, .014, .011], al, 12)
    b.tube([(o @ Vector(p))[:] for p in kit.smooth_path(((-.095, 0, .16), (-.08, 0, .25), (0, 0, .285), (.08, 0, .25), (.095, 0, .16)), 6)], .006, M['black'], 8)
    for i, cc in enumerate(('#c8d0c0', '#a8402c', '#d8c8b0')):
        b.lathe([(0, 0), (.026, 0), (.036, .03), (.038, .07), (.034, .07), (0, .01)], kit.ceramic(cc), 16, m=T((x0 + .56 + .075 * i, y1 - .20, zt + .42)))
    for k, yy in enumerate((11.98, 12.06, 12.17, 12.62, 12.74, 12.86)):        # things on the window's sill, their shapes on its paper panes
        m = T((x0 + .055, yy, 1.135))
        if k in (0, 1, 4):
            b.lathe([(0, 0), (.030, 0), (.034, .01), (.034, .15 + .02 * k), (.012, .20 + .02 * k), (.012, .25 + .02 * k), (0, .25 + .02 * k)], jar_glass(('#7ab088', '#b8743c', '#8a8a98', '#8a8a98', '#7ab088')[k], 1.2, .05), 14, m=m)
        else:
            b.lathe([(0, 0), (.040, 0), (.046, .06), (.040, .11), (0, .11)], kit.ceramic(('#a8b0a0', '#6a4a3a')[k % 2]), 14, m=m)
    b.box(x0 + .005, x0 + .10, 11.88, 13.00, 1.115, 1.135, M['shelf'], .003, along=1)
    # the stock: a rack of cartons and tins on the near wall
    rx0, rx1 = x0 + .55, x1 - .04
    for z in (FL + .12, .82, 1.32, 1.82):
        b.box(rx0, rx1, y0 + .02, y0 + .42, z - .022, z, M['shelf'], .004, .001, 0)
    for x in (rx0, (rx0 + rx1) / 2, rx1 - .035):
        for y in (y0 + .02, y0 + .385):
            b.box(x, x + .035, y, y + .035, FL, 2.05, M['shelf'], .004, .001, 2)
    b.M = T((0, y0 + .42, 0)) @ Rz(180)
    box_shelf(b, -(rx0 + rx1) / 2 + .04, -rx0 - .04, 1.32, .02, .3, rnd, .30)
    tray_shelf(b, -rx1 + .04, -(rx0 + rx1) / 2 - .02, 1.32, .02, .26, rnd, .22)
    jar_shelves(b, M, -rx1 + .04, -(rx0 + rx1) / 2 - .02, .82, .10, rnd, hmax=.24)
    b.M = Matrix()
    obs.append(b.done(coll=c))
    for i, (px, z, w, h) in enumerate(((rx0 + .24, FL + .12, .36, .30), (rx0 + .66, FL + .12, .34, .26), (rx0 + .24, .82, .36, .30), (rx0 + .26, 1.82, .40, .24), (rx0 + .74, 1.82, .36, .22), (rx1 - .22, FL + .12, .32, .34))):
        obs.append(kit.carton(w, .30, h, open_=i == 1, at=(px, y0 + .22, z), face=180 + rnd.uniform(-4, 4), seed=i, coll=c, name=PART + '_carton%d' % i))
    # its own lamp, low, seen from the yard's windows
    b = kit.Build(PART + '_back_room_lamp', 22)
    ly = 12.3
    lx = (x0 + x1 - .62) / 2
    b.lathe([(.17, 0), (.165, .01), (.10, .06), (.05, .09), (.03, .12), (0, .125)], kit.enamel('#3d5a52'), 32, m=T((lx, ly, 1.98)))
    b.lathe([(.168, .002), (.10, .055), (.03, .08)], sweet('#f0e4c8', .4), 32, m=T((lx, ly, 1.98)))
    b.lathe([(0, -.035), (.02, -.03), (.03, -.01), (.025, .01), (.014, .03)], kit.emissive((6.0, 3.9, 1.6), 1.0), 16, m=T((lx, ly, 1.99)))
    b.tube([(lx, ly, 2.1), (lx, ly, CEIL)], .004, M['black'], 6)
    b.light((XB + .75, 10.35, 2.15), 11, (1.0, .62, .30), .06)
    b.light((lx, ly, 1.93), 46, (1.0, .60, .28), .04)
    ob = b.done(coll=c)
    for q in ob.children:
        q.visible_camera = q.visible_glossy = False
    return obs + [ob]


# ===================================================================================================================== the front, as painted
def front(c, M):
    obs = []
    b = kit.Build(PART + '_front', 31)
    N, xo = M['navy'], XF
    y0, ya, yb, yc, yd, ye, yz = 9.387, 9.948, 9.998, 10.888, 10.934, 10.957, 11.02
    zh, zs = 2.21, .775                                                    # the door's head, its lower rail's top
    zg = .812
    # the corner: the bright navy post, the dark one behind the door's frame
    b.box(X(132.8, 9.31), X(139.9, 9.31), 9.31, 9.386, Z0 - .02, 2.76, M['post'], .007, .001, 2)
    b.box(X(139.8, 9.33), xo + .012, 9.33, y0, Z0, 2.76, N, .005, .001, 2)
    # the head, the navy board behind the sign, the cap over it
    b.box(xo - .07, xo + .014, y0 - .02, yz, zh, zh + .085, N, .006, .001, 1)
    b.box(xo - .07, xo - .004, 9.33, 10.90, zh + .08, 2.70, M['band'], .004, along=1)
    b.box(xo + .012, xo + .135, 9.300, 10.870, 2.694, 2.748, M['band'], .008, .001, 1)
    b.box(xo + .012, xo + .100, 9.300, 10.866, 2.650, 2.697, N, .003, along=1)
    # the fixed leaf: glass over a panelled foot
    t0, t1 = xo - .030, xo + .0
    b.box(t0, t1, ya, yb, FL - .01, zh, N, .004, .0008, 2)
    b.box(t0, t1, y0 - .02, ya, zh - .018, zh, N, .003, along=1)
    b.box(t0, t1 + .004, y0 - .01, yb, zs - .02, zg, N, .004, .0006, 1)
    b.box(t0, t1, y0 - .01, yb, Z0 + .012, FL - .02, N, .004, along=1)
    b.box(t0 + .004, t1 - .004, y0 - .01, yb, FL - .018, FL + .035, N, .003, along=1)
    ym = Yc(162.4)
    for p, q in ((y0 - .01, ym - .004), (ym + .004, ya + .002)):
        b.box(t0 + .006, t1 - .008, p, q, FL + .03, zs - .02, N, .003, .0006, 2)
    b.box(t0 + .01, t1 - .012, ym - .01, ym + .01, FL + .03, zs - .02, M['corner'], 0)
    for c0, c1, r0, r1, split in ((148.0, 158.8, 691.0, 710.4, False), (167.8, 173.6, 691.0, 705.8, True)):
        p, q = Yc(c0), Yc(c1)
        mid = (p + q) / 2
        z0, z1 = Z(r1, mid), Z(r0, mid)
        b.box(t1 - .012, t1 - .002, p, q, z0, z1, M['violet'], .004, along=2)
        for a in ((p - .008, p, z0 - .008, z1 + .008), (q, q + .008, z0 - .008, z1 + .008), (p, q, z1, z1 + .008), (p, q, z0 - .008, z0)):
            b.box(t1 - .012, t1 + .001, *a, N, .002)
        if split:
            zz = Z(697.5, mid)
            b.box(t1 - .004, t1 + .004, p + .012, q - .012, zz - .006, zz + .006, N, .002)
            b.box(t1 - .004, t1 + .002, mid - .010, mid + .010, z0 + .006, zz - .012, sweet('#4a4790', .4, .3), .002)
    b.box(xo - .018, xo - .013, y0 - .02, ya + .004, zg - .004, zh - .014, pane(), 0)
    b.box(xo - .34, xo - .032, y0 + .02, y0 + .085, FL, CEIL, M['beam'], .004, along=2)
    b.box(xo - .36, xo - .33, y0 + .02, y0 + .14, FL, CEIL, M['beam'], .004, along=2)
    # its iron pull, the screws of its rails, the shoe of its track
    b.box(t1 + .0005, t1 + .003, yb - .029, yb - .009, 1.00, 1.15, kit.rusty_metal('#3a3836', flakes=.3), .001)
    b.box(t1 - .004, t1 + .0045, yb - .024, yb - .014, 1.02, 1.13, M['black'], .002)
    for yy in (y0 + .03, ym, yb - .02):
        for z in (zs + .008, Z0 + .055):
            b.lathe([(0, 0), (.006, 0), (.005, .002), (0, .0026)], M['iron'], 8, m=T((t1 + .0035 if z > .5 else t1 - .001, yy, z)) @ Ry(90))
    # the open side: the door's other leaf slid behind the wall, the thin post, the slit of light, the outer post
    b.box(t0, xo + .002, yc, yd, FL - .02, zh, M['navyb'], .004, .0008, 2)
    b.box(t0 - .002, t0 + .006, yd - .002, ye + .002, FL, zh, M['glass'], 0)
    b.box(xo - .012, xo - .006, yd - .001, ye + .001, FL, 2.08, sweet('#7a4630', .5, .2, .10), 0)   # the worn brass strip the leaf slides on, the shop's light on it
    zz, rr = FL + .05, random.Random(2)
    while zz < 2.02:
        q = rr.choice((.012, .02, .035, .06, .10))
        b.box(xo - .0065, xo - .004, yd + rr.uniform(0, .006), ye - rr.uniform(0, .006), zz, zz + q, sweet(rr.choice(('#a8683c', '#c89468', '#8a4a30', '#e0c0a0')), .4, .3, .13), .001)
        zz += q + rr.uniform(.01, .17)
    b.box(xo - .035, xo + .012, yz, 11.09, Z0, ZT, M['navy'], .004, along=2)
    b.box(xo - .035, xo + .012, ye, yz, Z0, zh + .08, M['navyb'], .005, .001, 2)
    b.box(xo - .132, xo - .034, 11.070, 11.090, FL, 2.40, M['navyb'], .003, along=2)       # the jamb's inner face
    # the sill, its two grooves
    b.box(xo - .10, xo - .004, y0 - .02, yz, Z0 - .01, FL - .100, M['sill'], .006, .002, 1)
    for x in (xo - .066, xo - .030):
        b.box(x, x + .010, y0, yc + .1, FL - .010, FL - .003, M['brass'], .002, along=1)
    # the sign
    sx, z0, z1 = xo + .118, 2.300, 2.656                                   # (proud of the storey above, whose boards come to x -5.328)
    s0, s1 = Yc(148.6, sx), Yc(226.8, sx)
    fr = kit.painted_wood('#a87c60', under='#c8a484', flakes=.05, wear=.4)
    b.box(xo + .066, sx - .006, s0, s1, z0, z1, M['corner'], .004)
    b.box(xo - .004, xo + .07, 9.50, s1 - .05, z0 + .03, z1 - .03, M['corner'], .004)         # what holds it, in the wall
    w = .023
    for a in ((s0, s0 + w, z0, z1), (s1 - w, s1, z0, z1), (s0, s1, z0, z0 + w), (s0, s1, z1 - w, z1)):
        b.box(sx - .012, sx + .008, *a, fr, .003)
    for a in ((s0 + w - .002, s0 + w + .007, z0 + w, z1 - w), (s1 - w - .007, s1 - w + .002, z0 + w, z1 - w), (s0 + w, s1 - w, z0 + w - .002, z0 + w + .007), (s0 + w, s1 - w, z1 - w - .007, z1 - w + .002)):
        b.box(sx - .004, sx + .004, *a, M['black'], .001)
    b.box(sx - .008, sx - .002, s0 + w, s1 - w, z0 + w, z1 - w, sign_face(), 0)
    b.light((sx + .02, (s0 + s1) / 2, (z0 + z1) / 2), 20.0, (1.0, .52, .28), (1.4, .30), 'AREA', to=(1, 0, -.9))
    b.light((xo + .02, 10.42, 1.45), 32, (1.0, .60, .30), (.75, 1.2), 'AREA', to=(.8, .0, -1.0), spread=130)
    b.light((xo + .34, 10.05, 2.66), 5.5, (1.0, .50, .34), (1.3, .10), 'AREA', to=(-.55, 0, 1.0))      # its glow on the boards above
    ob = b.done(coll=c)
    obs.append(ob)
    ink = kit.emissive('#55100f', 1.0)
    ink.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.002, 0, 0, 1)
    ink.node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value = 0
    im, px, _ = kit._letters('dagashi')
    ya_, yb_ = Yc(161.2, sx), Yc(212.2, sx)
    ym = (ya_ + yb_) / 2
    obs.append(kit.letters_from_poster('dagashi', ink, 'raised', at=(sx - .002, ym, Z(513.6, ym)), face='+X', height=(im.shape[1] - 7) * px * .975, length=yb_ - ya_, depth=.006, bold=.0025, coll=c, name=PART + '_sign_letters'))
    return obs


# ===================================================================================================================== the outside walls
def siding(c, name, L, mats_, at, face, seed, ops=(), board=.150, thick=.065, run=3.4, h=ZT - Z0):
    """lapped boards, long, their few joints staggered, flat inside; they end under the casings and the corner boards"""
    b = kit.Build(name, seed)
    core = kit.painted_metal((.02, .018, .02), wear=0)
    for xs, za, zb in kit._cells(L, h, list(ops)):
        b.box(xs[0], xs[1], .004, thick, za, zb, core, 0)
    n = round(h / board)
    bw = h / n
    nail = kit.rusty_metal('#3a302c', wear=0)
    for i in range(n):
        p = i * bw
        cuts = [(o[0], o[2]) for o in ops if o[1] < p + bw - .01 and o[3] > p + .01]
        j0 = -L / 2 + ((i * .382 + .17) % 1) * run
        js = [j0 + k * run for k in range(5)]
        for xa, xb in kit._spans(-L / 2, L / 2, cuts):
            ed = [xa] + [q for q in js if xa + .5 < q < xb - .5] + [xb]
            for e0, e1 in zip(ed, ed[1:]):
                q_ = b.r.random()                                                # (sun-bleached, sound, new; the lowest courses soaked)
                mt = mats_[0] if len(mats_) < 4 or (q_ > .42 and i > 1) else mats_[2] if i < 2 and q_ < .75 else mats_[3] if q_ > .03 else mats_[1]
                m = T((0, 0, p)) @ Rx(-6.5)                                      # (the foot out, the head in under the next)
                b.box(e0 + .0008, e1 - .0008, -.014, 0, b.r.uniform(-.0015, .0015), bw + .012, mt, .0035, .0012, 0, m=m)
                for x in np.arange(e0 + .06, e1 - .02, .62):
                    b.lathe([(.006, -.001), (.006, .0014), (0, .0026)], nail, 7, m=m @ T((x, -.0145, .024)) @ Rx(90))
    return b.done(at, face, c)


def stain(b, x0, x1, z1, L, y=-.046, k=.55):
    """the rain's dark run under a sill, a vent, a pipe's collar"""
    def make(mt, g):
        d = g.sep(g.n('ShaderNodeAttribute', attribute_name='kedge').outputs['Vector'])
        top = g.n('ShaderNodeAttribute', attribute_name='kedge').outputs['Alpha']
        p = g.n('ShaderNodeNewGeometry').outputs['Position']
        n = g.noise(g.v('MULTIPLY', p, (13, 13, .8)), 1.0, 4, .7)
        f = g.m('MULTIPLY', g.step(n, .38, .72), g.step(g.m('MINIMUM', d[0], d[1]), 0, .05))
        f = g.m('MULTIPLY', f, g.m('MULTIPLY', g.step(d[2], .0, .32), g.step(top, 0, .01)))
        tr = g.n('ShaderNodeBsdfTransparent').outputs[0]
        du = g.n('ShaderNodeBsdfDiffuse', {'Color': (.018, .012, .014)}).outputs[0]
        g.nt.links.new(g.n('ShaderNodeMixShader', {0: g.m('MULTIPLY', f, k), 1: tr, 2: du}).outputs[0], g.n('ShaderNodeOutputMaterial').inputs[0])
        mt.diffuse_color = (.02, .02, .02, .3)
    b.sheet(lambda u, v: (x0 + (x1 - x0) * u, y + 0 * u, z1 - L * (1 - v)), 2, 6, kit._cached('stain', (k,), make))


def outside(c, M):
    obs, h = [], ZT - Z0
    P = lambda o: (obs.append(o), o)[1]
    ymid, L = (YN + YF) / 2, YF - YN
    # by the machines: plain red lap boards
    P(siding(c, PART + '_front_wall', YF - 11.08, (M['red'], M['red2'], M['redlow'], M['redpale']), (XF, (YF + 11.08) / 2, Z0), '+X', 1))
    # the near end, dark, a hand's breadth from the dojo
    P(siding(c, PART + '_near_wall', -5.50 - XB, (M['corner'], M['corner']), ((XB - 5.50) / 2, YN, Z0), '-Y', 2))
    # the far end, on the alley: two small windows
    fm = (XB + XF) / 2
    fo = [(-( -9.55) + fm - .0, 1.0, 0, 0)]
    wx = -9.98                                                             # (the back room's window, its middle)
    far_ops = [(-(wx - fm) - .35, 1.15 - Z0, -(wx - fm) + .35, 1.95 - Z0)]
    fw = P(siding(c, PART + '_far_wall', XF - XB, (M['red'], M['red2'], M['redlow'], M['redpale']), (fm, YF, Z0), '+Y', 3, far_ops))
    P(kit.window(.70, .80, cols=2, rows=2, frame='#2c3658', glass_mat=paper_pane(), curtain='#c8a878', at=(wx, YF, 1.15), face='+Y', coll=c, name=PART + '_far_window', seed=4))
    # the yard side: the back door, a long window behind its bars
    by = lambda y: -(y - ymid)                                             # (face -X: the wall's x runs towards us)
    dy, wy = 10.30, 12.44
    bo = [(by(dy) - .45, .09, by(dy) + .45, 2.10 - Z0), (by(wy) - .55, 1.10 - Z0, by(wy) + .55, 1.90 - Z0)]
    bw = P(siding(c, PART + '_back_wall', L, (M['red'], M['red2'], M['redlow'], M['redpale']), (XB, ymid, Z0), '-X', 5, bo))
    P(kit.wooden_door(.90, 2.10 - Z0 - .09, kit.painted_wood('#2b3a5e', under='#6a5a48', flakes=.3), 'half', glass_mat=paper_pane(.8), frame='#1c2440', at=(XB, dy, Z0 + .09), face='-X', coll=c, name=PART + '_back_door'))
    P(kit.window(1.10, .80, cols=3, rows=2, frame='#2c3658', glass_mat=paper_pane(), curtain='#8a5a4a', at=(XB, wy, 1.10), face='-X', coll=c, name=PART + '_back_window', seed=6))
    P(kit.lattice(1.16, .86, pitch=.11, bar=.018, depth=.04, frame=kit.painted_wood('#2c3658'), at=(XB - .055, wy, 1.07), face='-X', coll=c, name=PART + '_back_window_bars')) if False else None
    b = kit.Build(PART + '_trims', 41)
    for x, y in ((XB, YN), (XB, YF), (XF, YF)):                             # corner posts
        sx, sy = (-1 if x == XB else 1), (-1 if y == YN else 1)
        b.box(x - sx * .07, x + sx * .050, y - sy * .07, y + sy * .050, Z0, ZT, M['navy'], .006, .001, 2)
    # casings round the openings of the yard and the alley
    for (x, w0, za, zb), m in (((-wx, .35, 1.15, 1.95), T((0, YF, 0)) @ Rz(180)), ((-dy, .45, Z0 + .09, 2.10), T((XB, 0, 0)) @ Rz(-90)), ((-wy, .55, 1.10, 1.90), T((XB, 0, 0)) @ Rz(-90))):
        for a in ((x - w0 - .075, x - w0 + .006, za - .02, zb + .07), (x + w0 - .006, x + w0 + .075, za - .02, zb + .07), (x - w0 - .09, x + w0 + .09, zb - .006, zb + .08)) + (((x - w0 - .09, x + w0 + .09, za - .07, za + .006),) if za > .5 else ()):
            b.box(a[0], a[1], -.058, .03, a[2], a[3], M['navy'], .006, .001, m=m)
    pl = M['conc']                                                         # the footing
    b.box(XB - .035, XF - .11, YN - .030, YN + .02, 0, Z0 + .10, pl, .008)
    b.box(XB - .035, XF + .035, YF - .02, YF + .035, 0, Z0 + .14, pl, .008)
    b.box(XB - .035, XB + .02, YN, YF, 0, Z0 + .09, pl, .008)
    b.box(XF - .02, XF + .030, 11.09, YF, 0, Z0 + .10, M['band'], .008)
    for s, y0, y1, x in ((1, 11.02, YF, XF), (-1, YN, YF, XB)):             # the head board, where the storey above sits
        b.box(x - .05, x + s * .046, y0, y1, ZT - .11, ZT, M['navy'], .005, along=1)
    b.box(XB, XF, YF - .05, YF + .046, ZT - .11, ZT, M['navy'], .005, along=0)
    b.box(XB, XF - .12, YN - .035, YN + .05, ZT - .10, ZT, M['corner'], .005, along=0)
    for x in np.arange(XB + .05, XF - .1, .16):                             # the deck, which the storey above covers
        b.box(x + .001, min(x + .159, XF - .03), YN + .04, YF - .04, ZT - .018, ZT - .002, M['crate'], .002, along=1)
    for z in (1.86, 1.14):                                                  # the window's bars
        b.box(XB - .075, XB - .060, wy - .62, wy + .62, z, z + .014, M['iron'], .002)
    for i in range(10):
        yy = wy - .58 + i * 1.16 / 9
        b.cyl((XB - .068, yy, 1.06), .007, .90, M['iron'], seg=8)
    for yy in (wy - .60, wy + .60):
        for z in (1.867, 1.147):
            b.box(XB - .072, XB + .01, yy - .007, yy + .007, z - .007, z + .007, M['iron'], .001)
    # the trestle of empties, a bucket, a broom, by the back door
    P(b.done(coll=c))
    P(kit.awning(1.30, .62, .26, colour='#31406c', stripes='#b8a888', at=(XB - .03, dy, 2.40), face='-X', coll=c, name=PART + '_back_awning'))
    P(kit.step(1.0, .34, .09 + Z0 - .02, at=(XB - .02, dy, 0.02), face='-X', coll=c, name=PART + '_back_step'))
    P(kit.wall_lamp('bell', .36, .10, 95, at=(XB - .025, 11.60, 2.14), face='-X', coll=c, name=PART + '_back_lamp2'))
    P(kit.electric_meter(conduit=.80, at=(XB - .028, 11.32, 1.55), face='-X', coll=c, name=PART + '_meter'))
    P(kit.vent(.26, .22, 'louvre', kit.painted_metal('#8a8c94'), at=(XB - .024, 13.26, 2.02), face='-X', coll=c, name=PART + '_vent'))
    P(kit.ac_unit(.72, .50, .27, stand='feet', at=(XB - .09, 12.72, .0), face='-X', coll=c, name=PART + '_cooler'))
    P(kit.pipes([((-1.62, -.035, 2.37), (-1.62, -.035, .05)), ((-1.45, -.030, .95), (-1.45, -.030, .10)), ((-1.45, -.03, .95), (-1.14, -.03, .95), (-1.14, .05, .95))], .018, at=(XB - .02, ymid, 0), face='-X', coll=c, name=PART + '_pipes'))
    P(kit.pipes([((-1.9, -.04, 2.37), (-1.9, -.04, .05)), ((.9, -.035, .12), (.9, -.035, .8), (1.3, -.035, .8), (1.3, .05, .8))], .022, at=(fm, YF + .02, 0), face='+Y', coll=c, name=PART + '_far_pipes'))
    P(kit.vent(.26, .20, at=(-7.6, YF + .024, 2.02), face='+Y', coll=c, name=PART + '_far_vent'))
    b = kit.Build(PART + '_alley', 43)
    b.M = T((-7.95, YF + .040, 0)) @ Rz(180)
    sh = kit.painted_wood('#3c4a66', under='#6a5a4a', flakes=.45, wear=.6, streaks=.8)
    for k in range(6):                                                      # a window long shut behind its boards
        b.box(-.52 + k * .1735 + .002, -.52 + (k + 1) * .1735 - .002, -.020, .0, 1.02, 1.82, sh, .004, .001, 2)
    for z in (1.14, 1.66):
        b.box(-.50, .50, -.040, -.018, z, z + .07, sh, .004, along=0)
    for a in ((-.60, -.52, .95, 1.90), (.52, .60, .95, 1.90), (-.62, .62, 1.82, 1.91), (-.64, .64, .93, 1.02)):
        b.box(a[0], a[1], -.058, .0, a[2], a[3], M['navy'], .006, .001)
    b.box(-.68, .68, -.16, .0, 1.935, 1.955, kit.corrugated_metal('#6a5a58', flakes=.5), .003, m=T((0, 0, 1.94)) @ Rx(10) @ T((0, 0, -1.94)))
    gas = kit.painted_metal('#9aa09a', grime=.7, streaks=.8)
    for k, x in enumerate((-1.10, -1.46)):                                  # the kitchen's two gas bottles, chained
        o = T((x, -.20, .02))
        b.lathe([(.12, 0), (.14, .0), (.15, .02), (.15, .05), (.158, .07), (.158, .78), (.14, .84), (.09, .885), (.05, .90), (.05, .92), (0, .92)], gas, 28, m=o)
        b.lathe([(.085, .89), (.095, .89), (.095, 1.03), (.085, 1.03)], gas, 24, m=o, arc=(20, 340))
        b.cyl((0, 0, .92), .018, .07, M['brass'], m=o)
        b.lathe([(0, 0), (.030, 0), (.034, .006), (.030, .016), (0, .016)], sweet('#b8302a', .4, .4), 14, m=o @ T((0, 0, .995)), rib=lambda t, z: 1 + .10 * math.cos(6 * t))
        b.lathe([(.1585, .44), (.1592, .445), (.1592, .575), (.1585, .58)], sweet('#b8402c', .5, .2), 24, m=o @ Rz(215), arc=(0, 110))
        b.text('ガス', .07, sweet('#f0e4cc', .6, .1), at=(0, -.1596, .51), depth=.0006, m=o)
        b.lathe([(.1505, .02), (.1512, .03), (.1585, .068), (.1588, .11)], kit.rusty_metal('#8a8a86', flakes=1.0), 28, m=o)
        b.tube([tuple(o @ Vector(p)) for p in kit.smooth_path(((0, 0, .98), (.02, .06, 1.06), (.05, .13, 1.16), (.05, .17, 1.28)), 5)], .008, M['black'], 7)
    b.tube([(-1.68, -.01, .62), (-1.64, -.28, .60), (-1.46, -.365, .60), (-1.28, -.30, .59), (-1.10, -.365, .60), (-.93, -.28, .60), (-.88, -.01, .62)], .006, M['steel'], 6)
    b.box(-1.66, -.90, -.022, .0, 1.24, 1.36, kit.galvanised(), .004)
    b.box(.95, 1.37, -.030, -.004, 1.20, 1.80, kit.enamel('#c9c2ae', wear=.9), .006)        # an old enamel plate
    b.text('ラムネ', .15, sweet('#2f5f98', .3, .5), at=(1.16, -.030, 1.55), depth=.002, vertical=True, length=.44)
    b.box(.98, 1.34, -.033, -.030, 1.225, 1.262, sweet('#b8302a', .3, .5), .001)
    cs = kit.rusty_metal('#6d6a70', flakes=.7)                             # the lean-to of the stove's wood, roofed with tin
    wx0, wx1 = 1.42, 2.40
    b.sheet(lambda u, v: (wx0 - .05 + (wx1 - wx0 + .10) * u, -.02 - .52 * v, .98 - .13 * v - .008 * np.cos(u * TAU * 13)), 104, 2, cs, thick=.0015)
    for x in (wx0, wx1 - .045):
        b.box(x, x + .045, -.50, -.455, .02, .85, M['oldwood'], .004, .001, 2)
        b.box(x, x + .045, -.045, 0, .02, .95, M['oldwood'], .004, .001, 2)
        b.box(x + .004, x + .040, -.50, 0, .10, .14, M['oldwood'], .003, along=1)
    b.box(wx0, wx1, -.50, -.46, .80, .84, M['oldwood'], .004, along=0)
    for k in range(4):
        b.box(wx0, wx1, -.47 + k * .115, -.39 + k * .115, .14, .16, M['oldwood'], .003, along=0)
    rr = random.Random(9)
    barks, cut = [kit.aged_boards(q, streaks=0, splash=0) for q in ('#5a4030', '#4a3428', '#6a5038')], [sweet(q, .8, 0) for q in ('#c8a070', '#9a6c40', '#d0ac80', '#7a5236', '#b88a58')]
    for row in range(7):
        x = wx0 + .10 + .035 * (row % 2)
        while x < wx1 - .08:
            q = rr.uniform(.027, .047)
            m = T((x, -.03, .205 + row * .078)) @ Rx(90) @ Rz(rr.uniform(0, 90))
            L_ = rr.uniform(.30, .44)
            b.lathe([(q, 0), (q, L_)], rr.choice(barks), 9, m=m, rib=lambda t, z: 1 + .07 * math.sin(3 * t + row))
            b.lathe([(0, L_ + .001), (q * .97, L_)][::-1], rr.choice(cut), 9, m=m, rib=lambda t, z: 1 + .07 * math.sin(3 * t + row))
            for kk, qq in ((.78, '#8a5e38'), (.72, '#c89c6c'), (.44, '#8a5e38'), (.39, '#bc8c5c'), (.12, '#6a4428')):   # its rings
                b.lathe([(0, L_ + .0016 - kk * .0004 + .0004), (q * kk, L_ + .0015 - kk * .0004 + .0004)][::-1], sweet(qq, .8, 0), 9, m=m)
            x += .088
    P(b.done(coll=c))
    P(kit.wall_lamp('bell', .30, .12, 62, at=(-8.95, YF + .03, 2.02), face='+Y', coll=c, name=PART + '_alley_lamp'))
    b = kit.Build(PART + '_stains', 45)                                     # (for the stills: glTF has no such thing)
    b.M = T((0, YF, 0)) @ Rz(180)
    stain(b, 7.28, 8.62, .92, .62)
    stain(b, 9.50, 10.45, 1.07, .70)
    stain(b, 7.44, 7.78, 1.95, .22)
    stain(b, 6.02, 6.40, 2.25, 1.5)
    stain(b, 8.66, 9.14, 1.18, .55, k=.5)
    stain(b, 5.50, 10.80, .56, .42, k=.35)
    b.M = T((XB, 0, 0)) @ Rz(-90)
    stain(b, -13.05, -11.80, 1.02, .70)
    stain(b, -13.42, -13.10, 1.90, 1.3)
    stain(b, -11.46, -11.18, 1.30, .9)
    stain(b, -13.66, -9.42, .52, .40, k=.35)
    sb = b.done(coll=c)
    sb['stills_only'] = 1
    sb.visible_shadow = False
    P(sb)
    b = kit.Build(PART + '_apron', 44)                                      # the cement flags round the two sides
    fl = kit.concrete('#6a646e', wet=.35, grime=.9)
    for k in range(5):
        b.box(XB - .92, XB - .03, YN + k * .88 + .004, YN + (k + 1) * .88 - .004, -.02, .022, fl, .008, .002)
    for k in range(7):
        b.box(XB - .92 + k * .90 + .004, XB - .92 + (k + 1) * .90 - .004, YF + .04, YF + .74, -.02, .022, fl, .008, .002)
    P(b.done(coll=c))
    rnd = random.Random(4)
    for i, (x, y, z, k) in enumerate(((-11.28, 11.52, 0, 'wood'), (-11.30, 11.54, .28, 'wood'), (-11.27, 11.98, 0, 'wood'), (-7.32, 13.96, 0, 'wood'), (-7.30, 13.97, .28, 'wood'), (-7.66, 14.16, 0, 'wood'))):
        P(kit.crate(.44, .32, .27, at=(x, y, z), face=(-90 if x < -11 else 180) + rnd.uniform(-7, 7), seed=i, coll=c, name=PART + '_crate%d' % i))
    for i in range(5):
        P(kit.bottle(.29, .036, ('#2e5a34', '#6a3a1c')[i % 2], at=(-11.40 + .09 * (i % 3), 11.94 + .09 * (i // 3), .03), seed=i, coll=c, name=PART + '_empty%d' % i))
    b = kit.Build(PART + '_yard', 42)
    o = T((-11.24, 9.62, 0))
    bk = kit.galvanised()
    b.lathe([(0, .004), (.105, .004), (.14, .25), (.146, .255), (.142, .262), (.132, .25), (.10, .012), (0, .012)], bk, 26, m=o)
    b.tube([tuple(o @ Vector(p)) for p in kit.smooth_path(((-.14, 0, .25), (-.10, 0, .36), (0, 0, .40), (.10, 0, .36), (.14, 0, .25)), 5)], .004, bk, 7)
    b.tube([(-11.02, 9.60, .14), (-10.965, 9.56, 1.42)], .012, M['crate'], 9)
    b.sheet(lambda u, v: ((u - .5) * (.12 + .16 * (1 - v)), .03 * np.sin(u * 40) * (1 - v), -.24 + .26 * v), 30, 5, M['straw'], thick=.03, m=T((-11.03, 9.60, .25)) @ Rz(90) @ Rx(3))
    P(b.done(coll=c))
    P(kit.potted_plant(.42, .11, at=(-11.20, 10.98, 0), seed=3, coll=c, name=PART + '_pot1'))
    P(kit.potted_plant(.34, .09, flowers='#c8404a', at=(-11.22, 13.45, 0), seed=5, coll=c, name=PART + '_pot2'))
    return obs


def build(coll):
    M = mats()
    obs = far_wall(coll, M) + [hangings(coll, M), lamp(coll, M), counter(coll, M), soda_case(coll, M), ball_crate(coll, M)]
    obs += shop_room(coll, M) + back_room(coll, M) + front(coll, M) + outside(coll, M)
    fo = next(o for o in coll.objects if o.name == PART + '_front')           # (the returned light, and the sign's and the door's light
    off = bpy.data.collections.new('not_lit_by_the_return')                   #  on the walk, leave the navy frame in the dusk, as painted)
    off.objects.link(fo)
    for q in [o for o in coll.objects if o.get('fill')] + [o for o in fo.children if o.type == 'LIGHT']:
        q.light_linking.receiver_collection = off
    off.collection_objects[0].light_linking.link_state = 'EXCLUDE'
    return obs


# ===================================================================================================================== the stills
def neighbours(ctx, coll):
    """stand-ins for the stills: the road, the walk, and what the other parts have published (read in ctx, never kept)"""
    K = dict(coll=coll)
    kit.road(60, 60, .5, .25, at=(0, 12, 0), **K)
    kit.paving(18.0, 2.65, slab=(.62, .17), mat=kit.stone('#713b49', wet=.15), at=(-2.80, 9.0, 0), face='+X', **K)
    red, dark = kit.painted_wood((165, 150, 210, 230), flakes=.06, wear=.3, tone=.18), kit.painted_wood('#3a3048', flakes=.05)
    siding(coll, 'storey', YF - YN, (red, red), (-5.44, (YN + YF) / 2, ZT), '+X', 7, h=2.3)
    siding(coll, 'storey', 5.4, (red, red), ((XB - 5.5) / 2, YF, ZT), '+Y', 8, h=2.3)
    siding(coll, 'storey', YF - YN, (red, red), (XB, (YN + YF) / 2, ZT), '-X', 9, h=2.3)
    siding(coll, 'storey', 5.4, (dark, dark), ((XB - 5.5) / 2, YN, ZT), '-Y', 10, h=2.3)
    b = kit.Build('stand_ins')
    b.box(X(132.8, 9.31), X(139.9, 9.31), 9.31, 9.386, 2.765, 4.74, mats()['post'], .007, .001, 2)     # (the post runs on up the storey above)
    b.box(XB - .1, -5.3, YN, YF + .1, 4.74, 4.84, dark, .01)
    for x, y in ((XB, YN), (XB, YF), (-5.44, YF)):
        b.box(x - .05, x + .05, y - .05, y + .05, ZT, 4.74, mats()['navy'], .006, .001, 2)
    b.box(XB, -5.95, 4.0, 8.9, 0, 4.8, dark, .01)                        # the dojo's place
    b.done(coll=coll)
    for f in sorted(os.listdir(ctx)) if ctx and os.path.isdir(ctx) else []:
        if f.endswith('.glb'):
            old = set(bpy.data.objects)
            bpy.ops.import_scene.gltf(filepath=os.path.join(ctx, f))
            for o in [o for o in bpy.data.objects if o not in old]:
                for q in list(o.users_collection):
                    q.objects.unlink(o)
                coll.objects.link(o)
                if o.type == 'MESH' and 'obaachan' not in f:             # (nothing of theirs inside this part's box)
                    bpy.context.view_layer.update()
                    me, mw = o.data, np.array(o.matrix_world)
                    v = np.empty(len(me.vertices) * 3)
                    me.vertices.foreach_get('co', v)
                    v = v.reshape(-1, 3) @ mw[:3, :3].T + mw[:3, 3]
                    inb = (v[:, 0] < -5.50) & (v[:, 1] > YN) & (v[:, 1] < YF)
                    if 'roof' in o.name:                                 # (their lean-to's first wall post stands before the door's jamb)
                        inb |= (v[:, 0] < -5.27) & (v[:, 1] < 11.03) & (v[:, 2] < 2.30)
                    if inb.any():
                        bm = bmesh.new()
                        bm.from_mesh(me)
                        bm.verts.ensure_lookup_table()
                        bmesh.ops.delete(bm, geom=[bm.verts[i] for i in np.nonzero(inb)[0]], context='VERTS')
                        bm.to_mesh(me)
                        bm.free()


SHOTS = dict(close=((-2.55, 8.35, 1.62), (-5.62, 10.25, 1.45), 30, (1280, 960)), inside=((-6.05, 10.15, 1.58), (-6.98, 13.3, 1.22), 24, (1280, 960)),
             door=((-4.72, 9.05, 1.52), (-6.35, 12.4, 1.20), 30, (900, 1200)), goods=((-6.95, 11.75, 1.62), (-7.0, 13.4, 1.42), 30, (1280, 800)),
             backroom=((-8.95, 11.05, 1.60), (-10.3, 13.1, .95), 21, (1280, 860)), back=((-15.2, 13.9, 2.5), (-10.2, 11.5, 1.35), 36, (1280, 800)))
VIEWS = (((-1.6, 10.3, 1.7), (-6.5, 10.9, 1.5), 30), ((-3.0, 6.2, 2.4), (-6.3, 11, 1.5), 32), ((-3.6, 16.6, 2.4), (-6.8, 12, 1.4), 30), ((-7.9, 17.6, 1.9), (-8.3, 13, 1.4), 30),
         ((-13.4, 16.6, 3.0), (-9.6, 12, 1.4), 32), ((-15.4, 10.2, 1.8), (-10, 11.5, 1.4), 32), ((-7.75, 10.9, 1.62), (-6.0, 13.0, 1.15), 20), ((-5.75, 12.35, 1.66), (-8.6, 10.6, 1.25), 20))
AREA, DOOR, SIGN = (100, 470, 240, 756), (140, 530, 230, 740), (132, 470, 236, 545)


def proofs(out, only, fast, ctx):
    sc = bpy.context.scene
    os.makedirs(out, exist_ok=True)
    Pn = lambda n: os.path.join(out, n)
    want = set(only or ('front', 'close', 'door', 'inside', 'goods', 'backroom', 'back', 'views'))
    spp = 20 if fast else 24
    old_q = kit.quality

    def quality(preview=False, samples=None):
        old_q(preview, samples)
        sc.cycles.transparent_max_bounces = 28
        sc.cycles.max_bounces, sc.cycles.diffuse_bounces, sc.cycles.adaptive_threshold = 5, 3, .06
    kit.quality = quality
    nb = bpy.data.collections.new('neighbours')
    sc.collection.children.link(nb)
    neighbours(ctx, nb)
    if 'front' in want:
        cam = kit.painting_camera()
        if not fast:
            kit.shot(Pn("front.png"), cam, None, 1, 16)
        x0, y0, x1, y1 = AREA
        r = sc.render
        r.use_border = r.use_crop_to_border = True
        r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = x0 / kit.W, x1 / kit.W, 1 - y1 / kit.H, 1 - y0 / kit.H
        k = 4
        kit.shot(Pn('_x4.png'), cam, None, k, spp)
        r.use_border = r.use_crop_to_border = False
        a, p = kit.read_png(Pn('_x4.png')), kit.poster()
        os.remove(Pn('_x4.png'))

        def small(a, n):
            h, w = a.shape[0] // n * n, a.shape[1] // n * n
            return kit.lin_to_srgb(kit.srgb_to_lin(a[:h, :w]).reshape(h // n, n, w // n, n, 3).mean((1, 3))).astype(np.float32)

        def beside(box, k2, both):
            X0, Y0, X1, Y1 = box
            m = a[(Y0 - y0) * k:(Y1 - y0) * k, (X0 - x0) * k:(X1 - x0) * k]
            px = small(m, k).repeat(k2, 0).repeat(k2, 1)
            q = p[Y0:Y1, X0:X1].repeat(k2, 0).repeat(k2, 1)
            hi = m.repeat(k2 // k, 0).repeat(k2 // k, 1)
            w = np.ones((q.shape[0], 12, 3), np.float32)
            return np.concatenate([hi, w, q] + ([w, px] if both else []), 1)
        kit.write_png(Pn('compare.png'), beside(AREA, 4, True))
        kit.write_png(Pn('interior.png'), beside(DOOR, 8, False))
        kit.write_png(Pn('_low.png'), np.pad(small(a, k), ((y0, kit.H - y1), (x0, kit.W - x1), (0, 0))))
        for n, bx in (('post', (134, 600, 138, 700)), ('dark corner', (112, 560, 130, 700)), ('leaf foot', (150, 715, 158, 732)), ('sign', (152, 500, 222, 530)), ('floor', (184, 715, 200, 724)),
                      ('slats', (186, 662, 202, 690)), ('crate', (207, 688, 219, 712)), ('shelves left', (147, 590, 176, 640)), ('shelves right', (182, 590, 219, 615)), ('top shelf', (182, 566, 219, 588)),
                      ('hangings', (147, 540, 172, 560)), ('masks', (198, 540, 219, 556)), ('wall', (200, 557, 218, 560)), ('case', (147, 650, 157, 675))):
            print('%-14s' % n, end=' ')
            kit.check_exposure(Pn('_low.png'), bx)
        os.remove(Pn('_low.png'))
    for n, (e, t, l, z) in SHOTS.items():
        if n in want:
            kit.shot(Pn(n + '.png'), kit.view_camera(e, t, l), z, .6 if fast else .8, 16)
    if 'views' in want:
        t = []
        for e, g, l in VIEWS:
            kit.shot(Pn('_v.png'), kit.view_camera(e, g, l), (640, 440), .75 if fast else 1, 16)
            t.append(kit.read_png(Pn('_v.png')))
        os.remove(Pn('_v.png'))
        kit.write_png(Pn('views.png'), np.concatenate([np.concatenate(t[:4], 1), np.concatenate(t[4:], 1)], 0))


def main(argv):
    opt = lambda k: argv[argv.index(k) + 1] if k in argv else None
    kit.new_scene()
    kit.evening_light(bloom=.12)                                            # (less halo than the kit's: the sign's letters stay crisp, the lamp has its own)
    c = bpy.data.collections.new(PART)
    bpy.context.scene.collection.children.link(c)
    obs = build(c)
    print('faces', sum(len(o.data.polygons) for o in c.objects if o.type == 'MESH'), 'objects', len(obs))
    if '--glb' in argv:
        kit.export_glb([o for o in c.objects if not o.get('stills_only')], OUT)
        kit.new_scene()                                                         # (the same, its meshes packed: a tenth of the size)
        bpy.ops.import_scene.gltf(filepath=OUT)
        bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_yup=True, export_lights=True, export_vertex_color='MATERIAL', export_draco_mesh_compression_enable=True,
                                  export_draco_mesh_compression_level=7, export_draco_position_quantization=15, export_draco_normal_quantization=8, export_draco_color_quantization=8)
        print('glb', os.path.getsize(OUT) // 1024, 'KB')
    if opt('--proofs'):
        proofs(opt('--proofs'), opt('--only').split(',') if opt('--only') else None, '--fast' in argv, opt('--ctx'))


if __name__ == '__main__':
    main(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
