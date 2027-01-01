"""The red wooden house on the street's left, everything above its ground floor, as a whole building: the lower house with
its big window, the lit room behind it and the big screen on its wall; the higher left wing; the two roofs; the sides, the
back, the rooms behind its other windows. Built on the street's kit (tools/world/kit.py, as it is on claude/world-kit).

    blender -b --factory-startup -P tools/world/kirua_house.py -- [--proofs DIR [--only compare,close,...] [--preview|--fine]] [--glb]

Axes: x right, y ahead, z up, metres. A point is seen at column 700 + 959.5 x / y, row 615 - 959.5 (z - 1.41) / y.

LEFT EMPTY: the sweet shop's box under the lower house (x -10.90 .. -5.40, y 9.38 .. 13.70, z 0.15 .. 2.45) and, under the
wing, the dojo's ground floor (z under 2.95). The wing's objects are all named wing_*, so that one may hide them.

MEASURED on assets/poster_settled.webp:
- the lower house's street wall, x -5.35, from the corner (column 158, y 9.47) to the far pipe (column 326, y 13.70); its
  boards: a dark line every 0.1612 m, at z 2.459 + 0.1612 k (sixteen of them read between rows 210 and 420); inside a board
  the tone climbs from 75/22/36 under the line to 125/63/80 at its foot; the boards turn the near corner with no post;
- the wing's wall, x -5.47, its boards every 0.1345 m (a line at z 6.48), warmer; the dark post at columns 131-140;
- the lower eave: the gutter's bright lip on the line row = 615 - 1.092 (700 - column): x -4.66, z 6.50; its foot on 1.061;
  the level return: lip at row 71 from column 141 to the corner (202, 71): y 8.98; no gable over it: a hipped corner, its
  slopes hidden behind their own eave tiles from the painter's eye; the tiles' rolls every 0.28 m along the street;
  the eave ends flush with the far wall, its foot level (row 262, columns 326-373): a boxed end;
- the wing's eave: lip on 1.118 .. 1.109, ending at (187, 47): x -5.00, y 9.35; boxed end, foot at row 48;
- the big window: the casing's outer line on 0.902 (700 - column) at the top, 0.616 at the bottom, columns 213 .. 312;
  the reveal 8 cm deep; the post at columns 227-231; the room's far wall at y 13.50, its cove on row 260: z 6.40;
- the screen: its face's corners (244, 421) (324, 455) (324, 537) (244, 521): on x -5.25, 2.35 x 1.14 m (the 4.06 x 1.36 m
  of tools/screen_off.py are the same pixels through that script's other camera). UV 0..1 from its bottom left.

THE NAMES TO ANIMATE, each one flat quad, UV 0..1: screen_giant, screen_kirua_pc.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.dont_write_bytecode = True
import bmesh  # noqa: E402
import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402
import kit  # noqa: E402
from kit import Build, on_depth  # noqa: E402

PART = 'kirua_house'
GLB = os.path.join(kit.ROOT, 'assets', 'world_parts', PART + '.glb')
BOX = (0, 0, 376, 546)

XW, XWING, XB = -5.35, -5.47, -10.90            # the street walls of the lower house and of the wing; the back
YH = 9.47                                       # the lower house's near corner (column 158)
YN, YF, YW0 = 9.38, 13.70, 3.90                 # the lower house's ends; the wing's near end
Z1, C1 = 2.449, 0.1612                          # the lower house's first board line, its boards
ZW1, C2 = 6.48 - 26 * 0.1345, 0.1345            # the wing's (2.983)
Z2, ZC, ZT, ZTW = 4.25, 6.40, 6.66, 7.10        # the upper floor, its ceiling, the walls' tops
XG, ZG, YG = -4.66, 6.50, 8.98                  # the lower eave: the gutter's lip, the return's
XGW, ZGW = -5.00, 6.965                         # the wing's
TAN = math.tan(math.radians(24.0))
WIN = (10.545, 13.20, 4.735, 6.205)              # the big window's opening
YR = 13.50                                      # the room's far wall
SCR = dict(y0=11.00, y1=13.43, z0=2.446, z1=3.704, x=-5.25, face=(11.047, 13.395, 2.497, 3.641))
XRET = -5.235                                   # where the return ends, clear of the wing's pipe (column 141)
LATTICE_W = 310                                 # the stairs' lamp, which the lattice's paper shows to the street
R = {}                                          # the materials


# =====================================================================================================================
# materials
# =====================================================================================================================
def siding_mat(name, top, foot, z0, course, warm=(1.0, 1.0, 1.0), lift=(5.7, 6.6, 1.0), drips=(), along='y', patch=.30, shade=1.0, band=.02, age=1.0, belly=False):
    """the lapped boards' paint: on each board the tone climbs from the shade under the next one to its lit foot, as painted;
    a mottled grain, each board its own tone, rain runs, dust. Object coordinates (the walls' objects stand at the origin)"""
    top, foot = np.array(kit.colour(top)) * warm * shade, np.array(kit.colour(foot)) * warm

    def make(mt, g):
        p, d, tn, has = kit._coords(g)
        o = g.n('ShaderNodeTexCoord').outputs['Object']
        x, y, z = g.sep(o)[:3]
        ph = g.m('FRACT', g.m('DIVIDE', g.m('SUBTRACT', z, z0 - 20 * course), course))      # 0 at the foot, 1 under the next
        wob = g.m('MULTIPLY', g.m('SUBTRACT', g.noise(g.v('MULTIPLY', p, (5, 30, 30)), 1.0, 3), 0.5), 0.34)
        t = g.step(g.m('ADD', ph, wob), 1.02, band)
        if belly:                                                             # (rounded boards: the tone swells from both edges)
            q = g.m('ADD', ph, g.m('MULTIPLY', wob, .8))
            t = g.m('MULTIPLY', g.step(q, .02, .36), g.step(q, 1.0, .60))
        c = g.mix(t, tuple(top), tuple(foot))
        # the grain: fibres along the board, a dry speckle over them, slow clouds
        warp = g.n('ShaderNodeTexNoise', {'Vector': g.v('MULTIPLY', p, (1.3, 6, 6)), 'Scale': 1.0, 'Detail': 2.0}).outputs[1]
        fib = g.noise(g.v('ADD', g.v('MULTIPLY', p, (2.2, 60, 60)), g.v('SCALE', warp, 4.0)), 1.0, 4, 0.62)
        spk = g.noise(p, 75, 3, 0.75)
        cloud = g.noise(g.v('MULTIPLY', p, (1.0, 2.2, 2.2)), 2.2, 4, 0.6)
        # (as painted: a mottle of small strokes along the board, no long streaks; each board its age, some faded, some newer)
        mot = g.noise(g.v('MULTIPLY', p, (26, 48, 48)), 1.0, 4, 0.75, 0.2)
        k = g.m('ADD', g.m('MULTIPLY', g.step(mot, 0.32, 0.68), 0.20), g.m('MULTIPLY', g.step(spk, 0.36, 0.64), 0.28))
        k = g.m('ADD', k, g.m('MULTIPLY', g.step(fib, 0.34, 0.66), 0.27))
        k = g.m('ADD', k, g.m('MULTIPLY', g.step(cloud, 0.3, 0.7), 0.04 + .14 * age))
        k = g.m('ADD', k, g.m('MULTIPLY', g.m('SUBTRACT', tn, .5), patch * 1.25))
        c = g.v('SCALE', c, g.m('ADD', 0.545, k))
        lum = g.v('DOT_PRODUCT', c, (.4, .4, .2))
        fade = g.m('MULTIPLY', g.step(tn, .74, .95), .34 * age)                     # (the sun-bleached ones greyer, the newest redder)
        c = g.mix(fade, c, g.v('SCALE', (1.22, .98, .96), lum))
        c = g.mix(g.m('MULTIPLY', g.step(tn, .22, .04), .30 * age), c, g.v('SCALE', (1.9, .52, .55), lum))
        # worn, paler paint in patches on the lower half; rain runs, darker; the dust of the lap
        worn = g.m('MULTIPLY', g.step(g.noise(g.v('MULTIPLY', p, (3, 22, 22)), 2.0, 6, 0.75), 0.57, 0.66), 0.36 * age)
        c = g.mix(worn, c, tuple(np.clip(foot * 1.15 + 0.035, 0, .85)))
        rub = g.m('MULTIPLY', g.step(ph, .17, .09), g.step(g.noise(g.v('MULTIPLY', p, (5, 40, 40)), 1.0, 5, .75), .56, .64))
        c = g.mix(g.m('MULTIPLY', rub, .15 + .45 * age), c, tuple(np.clip(foot * 1.1 + .06, 0, .85)))
        run = g.step(g.noise(g.v('MULTIPLY', o, (9, 9, 0.5)), 1.0, 4, 0.66), 0.54, 0.76)
        c = g.mix(g.m('MULTIPLY', run, 0.10 + .24 * age), c, tuple(top * 0.45))
        for (q0, q1, zt, zl) in drips:                                        # the rain's runs under a sill, under the screen
            on = g.m('MULTIPLY', g.step(x if along == 'x' else y, q0 - .05, q0 + .05), g.step(x if along == 'x' else y, q1 + .05, q1 - .05))
            fall = g.m('MULTIPLY', g.step(z, zt - zl, zt - zl * .15), g.m('LESS_THAN', z, zt))
            clus = g.step(g.noise(g.v('MULTIPLY', o, (2.6, 2.6, .9)), 1.0, 3, 0.6), 0.44, 0.66)
            line = g.m('MULTIPLY', clus, g.step(g.noise(g.v('MULTIPLY', o, (15, 15, .5)), 1.0, 4, 0.7), 0.46, 0.70))
            c = g.mix(g.m('MULTIPLY', g.m('MULTIPLY', on, fall), g.m('MULTIPLY', line, .62)), c, tuple(top * 0.35))
        ao = g.n('ShaderNodeAmbientOcclusion', {'Distance': 0.20}, samples=3, only_local=False).outputs['AO']
        c = g.mix(g.step(ao, 0.6, 0.15, 0.0, 0.4), c, tuple(top * 0.35))
        if name in ('siding_far', 'wing_near', 'siding_back', 'wing_back'):
            c = g.v('SCALE', c, g.step(g.m('ADD', z, g.m('MULTIPLY', cloud, .9)), 2.9, 4.5, .55, 1.0))            # (damp at its foot)
        c = g.v('SCALE', c, g.step(z, lift[0], lift[1], 1.0, lift[2]))                       # (paler where the eave kept the sun off it)
        h = g.m('ADD', g.m('MULTIPLY', fib, 0.35), g.m('MULTIPLY', mot, 0.65))
        nrm = g.n('ShaderNodeBump', {'Strength': 0.75, 'Distance': 0.0028, 'Height': h}).outputs[0]
        b = g.n('ShaderNodeBsdfPrincipled', {'Base Color': c, 'Roughness': g.m('ADD', 0.52, g.m('MULTIPLY', spk, 0.28)),
                                             'Specular IOR Level': 0.3, 'Normal': nrm})
        g.nt.links.new(b.outputs[0], g.n('ShaderNodeOutputMaterial').inputs[0])
        m = tuple(float(v) for v in (top + foot) / 2)
        mt.diffuse_color = (*m, 1)
        mt['kit_colour'], mt['kit_rough'], mt['kit_metal'] = m, 0.65, 0.0
    return kit._cached(name, (tuple(top), tuple(foot), z0, course, lift, drips, along, patch, shade, band, age, belly), make)


def clear_glass():
    """the big window's pane: one sees the room, the sky hardly shows in it"""
    def make(mt, g):
        fr = g.n('ShaderNodeFresnel', {'IOR': 1.35}).outputs[0]
        sh = g.n('ShaderNodeMixShader', {0: g.m('MULTIPLY', fr, 0.05), 1: g.n('ShaderNodeBsdfTransparent', {'Color': (.985, .98, .97)}).outputs[0],
                                         2: g.n('ShaderNodeBsdfGlossy', {'Roughness': 0.03}).outputs[0]}).outputs[0]
        g.nt.links.new(sh, g.n('ShaderNodeOutputMaterial').inputs[0])
        mt['kit_colour'], mt['kit_rough'], mt['kit_metal'], mt['kit_glass'] = (.95, .95, .95), .05, 0.0, 'clear'
    return kit._cached('clear_pane', 1, make)


_LUT = None
WEB = {}                                                                      # each picture as a plain one, for the web


def to_scene(a):
    """a picture's colours (0..255) -> the light which the evening's view shows as them, through a 9-step cube"""
    global _LUT
    n = 9
    if _LUT is None:
        g = np.linspace(0, 1, n)
        _LUT = np.array([[[np.log(kit.display_to_scene((r, q, b))) for b in g] for q in g] for r in g])
    x = np.clip(a / 255.0, 0, 1) * (n - 1)
    i = np.minimum(x.astype(int), n - 2)
    f = x - i
    out = 0
    for k in range(8):
        d = np.array([(k >> 2) & 1, (k >> 1) & 1, k & 1])
        w = np.where(d, f, 1 - f).prod(-1, keepdims=True)
        out = out + w * _LUT[i[..., 0] + d[0], i[..., 1] + d[1], i[..., 2] + d[2]]
    return np.exp(out)


def image_mat(name, a, emit=1.0, diffuse=0.0, soft=False, pure=False):
    """a picture drawn here (0..255, rows from the top): `emit` of it is its own light (1: it looks exactly so), `diffuse`
    of it is lit by what stands round it;
    pure: few flat colours, some too pure for the view: what no light gives is left to the kit's compositor"""
    h, w = a.shape[:2]

    def image(nm, v, data):
        img = bpy.data.images.new(nm, w, h, alpha=False, float_buffer=data)
        if data:
            img.colorspace_settings.name = 'Linear Rec.709'
        img.pixels.foreach_set(np.concatenate([v, np.ones((h, w, 1))], 2)[::-1].astype(np.float32).ravel())
        img.pack()
        return img
    plain = np.clip(a, 0, 255) / 255.0

    def material(nm, light, k):
        mt = bpy.data.materials.new(nm)
        mt.use_nodes = True
        mt.node_tree.nodes.clear()
        g = kit.Nodes(mt.node_tree)
        uv = g.n('ShaderNodeUVMap', uv_map='UVMap').outputs[0]
        ip = 'Linear' if soft else 'Closest'
        t2 = g.n('ShaderNodeTexImage', {'Vector': uv}, image=light, interpolation=ip).outputs[0]
        b = g.n('ShaderNodeBsdfPrincipled', {'Base Color': tuple(float(v) for v in kit.srgb_to_lin(plain.reshape(-1, 3).mean(0)) * diffuse), 'Roughness': 0.35,
                                             'Specular IOR Level': 0.25 if diffuse else 0.0, 'Emission Color': t2, 'Emission Strength': k})
        if diffuse and nm == name:
            g.set(b.inputs['Base Color'], g.v('SCALE', g.n('ShaderNodeTexImage', {'Vector': uv}, image=p8, interpolation=ip).outputs[0], diffuse))
        g.nt.links.new(b.outputs[0], g.n('ShaderNodeOutputMaterial').inputs[0])
        return mt
    p8 = image(name + '_picture', plain, False)
    if pure:
        u, inv = np.unique(np.round(a).reshape(-1, 3), axis=0, return_inverse=True)
        v = np.array([kit.display_to_scene_vivid(q / 255.0) for q in u])[inv.ravel()].reshape(h, w, 3)
        light, rest = np.maximum(v, 0), np.minimum(v, 0)
    else:
        light = to_scene(a)
    mt = material(name, image(name + '_light', light, True), emit)
    if pure:
        g = kit.Nodes(mt.node_tree)
        t3 = g.n('ShaderNodeTexImage', {'Vector': g.n('ShaderNodeUVMap', uv_map='UVMap').outputs[0]}, image=image(name + '_rest', -rest, True), interpolation='Closest').outputs[0]
        ao = mt.node_tree.nodes.new('ShaderNodeOutputAOV')
        ao.aov_name = 'kit_vivid'
        g.nt.links.new(g.v('SCALE', t3, -emit), ao.inputs[0])
    mt['picture'] = emit
    WEB[name] = material(name + '_web', p8, emit)
    return mt


def pure_light(hexa, k=1.0):
    """a lamp's glowing face and nothing else: no light falling on it makes it pale"""
    e, rest = kit.vivid_split(hexa)

    def make(mt, g):
        g.nt.links.new(g.n('ShaderNodeEmission', {'Color': e, 'Strength': k}).outputs[0], g.n('ShaderNodeOutputMaterial').inputs[0])
        kit._vivid_out(g, rest, k)
        mt['kit_colour'], mt['kit_rough'], mt['kit_metal'], mt['kit_emit'] = (.1, .1, .1), .5, 0.0, [v * k for v in e]
    return kit._cached('pure_light', (hexa, k), make)


def shoji_paper(col, through=0.86):
    """real paper: no light of its own, it shows the lamp behind it; its fibres, a little darker along the frame"""
    c = kit.colour(col)

    def make(mt, g):
        p, d, tn, has = kit._coords(g)
        fib = g.noise(p, 60, 5, .75, 1.5)
        cloud = g.noise(p, 5.0, 3)
        k = g.m('MULTIPLY', g.step(d, 0.0, .07, .72, 1.0), g.m('ADD', .86, g.m('ADD', g.m('MULTIPLY', fib, .18), g.m('MULTIPLY', cloud, .10))))
        q = g.v('SCALE', c, k)
        sh = g.n('ShaderNodeMixShader', {0: through, 1: g.n('ShaderNodeBsdfDiffuse', {'Color': q}).outputs[0], 2: g.n('ShaderNodeBsdfTranslucent', {'Color': q}).outputs[0]}).outputs[0]
        g.nt.links.new(sh, g.n('ShaderNodeOutputMaterial').inputs[0])
        mt['kit_colour'], mt['kit_rough'], mt['kit_metal'], mt['kit_glass'] = c, .9, 0.0, 'frosted'
    return kit._cached('shoji_paper', (c, through), make)


def matte(col):
    """a clean painted ceiling: one colour, a breath of grain"""
    c = kit.colour(col)

    def make(mt, g):
        n = g.noise(g.n('ShaderNodeTexCoord').outputs['Object'], 60, 3, .7)
        b = g.n('ShaderNodeBsdfPrincipled', {'Base Color': g.v('SCALE', c, g.m('ADD', .95, g.m('MULTIPLY', n, .10))), 'Roughness': .9, 'Specular IOR Level': .1})
        g.nt.links.new(b.outputs[0], g.n('ShaderNodeOutputMaterial').inputs[0])
        mt['kit_colour'], mt['kit_rough'], mt['kit_metal'] = c, .9, 0.0
    return kit._cached('matte', c, make)


def mats():
    R.update(
        hopper=kit.painted_metal('#b8a0cc', wear=.15, rough=.5, coat=0),
        siding=siding_mat('siding', (320, 291, 325, 293), (320, 297, 325, 300), Z1, C1, (1.14, 1.42, 1.29), (5.6, 6.6, 1.0), ((WIN[0], WIN[1], WIN[2] - .03, .85), (SCR['y0'], SCR['y1'], SCR['z0'], .3)), 'y', .11, 1.10, .02, .16),
        siding_strip=siding_mat('siding_strip', (320, 291, 325, 293), (320, 297, 325, 300), Z1, C1, (.62, 1.00, .80), (4.9, 6.5, 1.15), (), 'y', .10, .95, .02, .3),
        siding_back=siding_mat('siding_back', (320, 291, 325, 293), (320, 297, 325, 300), Z1, C1, (1.0, 1.25, .74), (5.6, 6.6, 1.3), ((9.85, 10.45, 2.95, .45), (11.75, 13.15, 2.80, .3), (9.5, 10.0, 4.6, .9))),
        siding_far=siding_mat('siding_far', (320, 291, 325, 293), (320, 297, 325, 300), Z1, C1, (.27, .50, .48), (5.6, 7.6, .42), ((FAR['room'][0], FAR['room'][1], 4.9, .9), (FAR['kitchen'][0], FAR['kitchen'][1], 2.94, .5), (-8.2, -7.9, 6.95, 1.1), (-6.64, -6.46, 3.55, .9), (-10.9, -5.4, 4.18, .55), (-9.6, -9.1, 7.0, 1.4), (-6.3, -5.9, 6.6, 1.5)), 'x', .55),
        wing_back=siding_mat('wing_back', (117, 48, 124, 51), (117, 54, 124, 59), ZW1, C2, (1.05, 1.25, .70), (6.2, 7.0, 1.3), ((4.55, 6.15, 5.0, .6), (7.45, 8.35, 5.4, .3), (6.15, 7.0, 3.7, .6), (4.5, 5.5, 3.5, .45))),
        wing_near=siding_mat('wing_near', (117, 48, 124, 51), (117, 54, 124, 59), ZW1, C2, (1.15, 1.25, .85), (6.2, 7.9, .9), ((-9.55, -8.15, 5.0, .7), (-7.15, -6.35, 5.0, .9), (-9.35, -8.35, 3.5, .5), (-7.25, -6.25, 3.5, .5), (-8.35, -8.05, 7.1, .9)), 'x'),
        siding_wing=siding_mat('siding_wing', (117, 48, 124, 51), (117, 54, 124, 59), ZW1, C2, (.98, 1.04, .92), (5.9, 6.9, .80), ((LAT[0], LAT[1], LAT[2] - .04, 1.1), (4.2, 5.1, 7.1, 1.5), (5.9, 6.5, 7.1, .8), (9.0, 9.25, 7.1, 1.9)), 'y', .20, .40, .40, .75, True),
        line=kit.plaster('#520c1e', grime=0, wear=0, streaks=0, vary=.3, bump=0),
        cornerb=kit.painted_wood('#7c3844', wear=.3, flakes=.08, streaks=.35, tone=.1),
        linew=kit.plaster('#3a1428', grime=0, wear=0, streaks=0, vary=.3, bump=0),
        trimf=kit.painted_wood('#4c2830', wear=.35, flakes=.12, streaks=.6, vary=.35, tone=.5, bump=.6),
        lineb=kit.plaster('#2c0a12', grime=0, wear=0, streaks=0, vary=.3, bump=0),
        nail=kit.painted_metal('#5e2a32', wear=.2, rough=.5),
        trim=kit.painted_wood('#b8606c', wear=.25, flakes=.05, streaks=.15, tone=.1),
        bead=kit.emissive('#a4546a', .8),
        reveal=kit.painted_wood('#9a4a5a', flakes=0, wear=.1, streaks=.1, grime=.3),
        post=kit.painted_wood('#1c1a2a', wear=.1, flakes=0, grime=.2),
        navy=kit.painted_metal('#33466c', wear=.12, rough=.42, coat=0, streaks=.3, tone=.2),
        navylip=kit.painted_metal('#7c90b8', wear=.1, rough=.35, coat=0, grime=.1),
        fascia=kit.painted_wood('#2c3c58', wear=.15, flakes=0, streaks=.3),
        mould=kit.painted_wood('#1e2e34', wear=0, flakes=0, grime=.1, streaks=0, rough=.8, spec=.1),
        under=kit.painted_wood('#22323c', wear=0, flakes=0, grime=.2, streaks=0, rough=.9, spec=0),
        soffit=kit.painted_wood('#23402f', wear=.25, wear_col=(.012, .022, .022), flakes=0, grime=.25, streaks=0, tone=.9, vary=.3, rough=.9, spec=0),
        black=kit.plaster('#12221a', grime=0, wear=0, streaks=0, spec=0),
        tile=kit.kawara('#454f62', spec=.4, rough=.36, metal=.30, coat=.25, tone=.52, vary=.28, flakes=.07, wear=.9, wear_width=.008, wear_col=(.17, .22, .32), grime=.5),
        tile_back=kit.kawara('#5c6a82', spec=.4, rough=.36, metal=.30, coat=.25, tone=.50, vary=.28, flakes=.07, wear=.9, wear_width=.008, wear_col=(.12, .15, .21), grime=.5),
        copper=kit.painted_metal('#a8543f', wear=.25, rough=.5, coat=0, metal=.1, wear_col=(.5, .2, .14)),
        corner=kit.painted_wood('#1e2c30', wear=.2, flakes=0),
        slate=kit.painted_wood('#343c58', wear=.3, flakes=.05),
        core=kit.plaster('#150a0e', grime=0, wear=0, streaks=0),
        casing=kit.painted_metal('#74809e', wear=.18, rough=.5, coat=0, streaks=.25),
        casing_hi=kit.painted_metal('#8a8ca8', wear=.1, rough=.45, coat=0),
        pipe=kit.painted_metal('#7284bc', wear=.15, rough=.45, coat=0),
        pipe_far=kit.painted_metal('#4a5884', wear=.15, rough=.5, coat=0),
        pipe_dark=kit.painted_metal('#121a22', wear=.15, rough=.5, coat=0),
        wallr=kit.plaster('#aa7654', grime=.25, wear=.1, streaks=0, splash=0, vary=.07, bump=.25),
        ceil=matte('#98705c'),
        cove=kit.varnished_wood('#2e130d', coat=0, rough=.7, grime=.2, streaks=0, splash=0),
        floorr=kit.varnished_wood('#6e5038', coat=.2, rough=.5, streaks=0, splash=0, tone=.6),
        walnut=kit.varnished_wood('#4a2a1c', coat=.15, rough=.5, streaks=0, splash=0, grime=.3),
        desk=kit.varnished_wood('#b0562e', coat=.2, rough=.5, streaks=0, splash=0),
        oak=kit.varnished_wood('#a88458', coat=.15, rough=.5, streaks=0, splash=0),
        dark=kit.plastic('#14151c', rough=.5, streaks=0, splash=0),
        grey=kit.plastic('#5a5c66', rough=.5, streaks=0, splash=0),
        white=kit.plastic('#cfcac0', rough=.5, streaks=0),
        cream=kit.plaster('#d8c6a4', grime=.3, streaks=0, splash=0),
        curtain=kit.fabric('#dfc3aa', streaks=0, thin=.7, grime=.1, vary=.1),
        steel=kit.bare_metal('#8c8f98', rough=.45),
        rail=kit.painted_metal('#5a688a', wear=.3, rough=.5),
        glass=clear_glass(),
        frost=kit.glass('#e6dcc8', 'frosted'),
    )
    return R


# =====================================================================================================================
# tools
# =====================================================================================================================
def place(at, face):
    """the frame of a wall: u along it, -y out of it, z up"""
    return Matrix.Translation(at) @ Matrix.Rotation(kit.turn(face), 4, 'Z')


def clap(b, u0, u1, z0, z1, mat, line0, course, ops=(), mitre=(False, False), rake=None, joints=0.0, nails=True, out=0.022, line=None, gap=0.014, belly=0.0):
    """lapped boards in the wall's frame b.M: u from u0 to u1, heights z0 .. z1, one board per course, its foot `out` off the
    wall, a recessed maroon line under it. ops: openings (u0, z0, u1, z1). mitre: an end that turns an outer corner.
    rake(z) -> (u0, u1): the gable's slopes. joints: butt joints, per metre."""
    r = b.r
    k = math.floor((z0 - line0) / course + 1e-6)
    while True:
        a = line0 + k * course
        k += 1
        if a > z1 - 0.012:
            break
        za, zb = max(a, z0), min(a + course, z1)
        if zb - za < 0.012:
            continue
        o = out + r.uniform(-.0012, .0012)
        hit = [q for q in ops if q[1] < zb - .004 and q[3] > za + .004]
        spans = [(p, q, za, zb) for p, q in kit._spans(u0, u1, [(q[0], q[2]) for q in hit])]
        for q in hit:                                                         # the strips a course leaves under a sill, over a head
            if q[1] > za + .004:
                spans.append((q[0], q[2], za, q[1]))
            if q[3] < zb - .004:
                spans.append((q[0], q[2], q[3], zb))
        tone = r.random()
        for p, q, zl, zh in spans:
            foot = zl == a
            cuts = [p, q]
            if joints and q - p > 1.2 and r.random() < joints * (q - p) * .5:
                cuts = [p, r.uniform(p + .5, q - .5), q]
            for i, (s, e) in enumerate(zip(cuts, cuts[1:])):
                if len(cuts) > 2:
                    s, e = s + (.0022 if i else 0), e - (.0022 if i == 0 else 0)
                lo, hi = (lambda z: s), (lambda z: e)
                if rake:
                    lo, hi = (lambda z, s=s: max(s, rake(z)[0])), (lambda z, e=e: min(e, rake(z)[1]))
                if hi(zl) - lo(zl) < .03:
                    continue
                # section (out, z): the foot, its rounded arris, the lean up to the next board's foot, the back
                g0 = gap if foot else 0
                at = lambda z: o - (o - .005) * min(1, (z - a) / course)
                zt = zh + (gap * .6 if zh == a + course else 0)
                sec = [(0.0, zl + g0), (at(zl) - .004, zl + g0), (at(zl), zl + g0 + .005), (at(zh), zt), (0.0, zt)]
                if belly and foot and zt > za + .1:                           # a rounded face: five facets
                    sec = [(0.0, za + g0)] + [(.011 + belly * math.sin(math.pi * (.06 + .88 * q)) ** .7, za + g0 + (zt - za - g0) * q) for q in (0, .12, .3, .5, .7, .88, 1)] + [(0.0, zt)]
                V, kc, ns = [], [], len(sec)
                for end, f in ((0, lo), (1, hi)):
                    for (d, z) in sec:
                        u = f(z)
                        if mitre[end] and abs(u - (u0, u1)[end]) < 1e-4:
                            u += d * (1 if end else -1)
                        V.append((u, -d, z))
                        kc.append((u, z * 1.0, d))
                if ns == 5 and V[5 + 3][0] < V[3][0]:
                    m_ = (V[5 + 3][0] + V[3][0]) / 2
                    V[3], V[4], V[8], V[9] = (m_, *V[3][1:]), (m_, *V[4][1:]), (m_ + .001, *V[8][1:]), (m_ + .001, *V[9][1:])
                F = [[j, (j + 1) % ns, ns + (j + 1) % ns, ns + j][::-1] for j in range(ns)] + [list(range(ns))[::-1], list(range(ns, 2 * ns))]
                b.add(V, F, mat, kc=kc, smooth=ns > 5, tone=min(1, max(0, tone + r.uniform(-.28, .28))))
                if foot:                                                      # the line under the foot
                    l0, l1 = lo(za) - .004 * mitre[0], hi(za) + .004 * mitre[1]
                    b.add([(l0, -.006, za - .002), (l1, -.006, za - .002), (l1, -.006, za + gap + .004), (l0, -.006, za + gap + .004)], [[0, 1, 2, 3]], line or R['line'])
                if nails and foot and len(cuts) > 2:
                    for z_ in (.030, .105):
                        b.lathe([(.0042, 0), (.0034, .0012), (0, .0016)], R['nail'], 8, m=Matrix.Translation(((s + .028) if i else (e - .028), -at(za + gap + z_) + .001, za + gap + z_)) @ Matrix.Rotation(math.pi / 2, 4, 'X'))
                if nails and foot:
                    u = lo(za) + .07 + r.uniform(0, .05)
                    while u < hi(za + .05) - .05:
                        b.lathe([(.0036, 0), (.0028, .0012), (0, .0016)], R['nail'], 8, m=Matrix.Translation((u, -o + .002, za + gap + .024)) @ Matrix.Rotation(math.pi / 2, 4, 'X'))
                        u += .455 + r.uniform(-.01, .01)


def core(b, u0, u1, z0, z1, ops, mat, y0=0.0, y1=0.12):
    """the wall behind its boards, with its holes"""
    w, uc = u1 - u0, (u0 + u1) / 2
    for xs, za, zb in kit._cells(w, z1 - z0, [(o[0] - uc, o[1] - z0, o[2] - uc, o[3] - z0) for o in ops]):
        b.box(uc + xs[0], uc + xs[1], y0, y1, z0 + za, z0 + zb, mat, 0)


def sweep(b, path, sec, mat, closed=True, smooth=False, tone=None):
    """a section [(out, z)] carried along a plan path [(x, y)], mitred at its turns; out is at the right of the path"""
    P = [Vector((*p, 0)) for p in path]
    n, k = len(P), len(sec)
    nrm = [Vector((d.y, -d.x, 0)) for d in ((P[i + 1] - P[i]).normalized() for i in range(n - 1))]
    V, kc, s = [], [], 0
    for i, p in enumerate(P):
        a, c = nrm[max(0, i - 1)], nrm[min(n - 2, i)]
        m = (a + c).normalized()
        m = m / max(.2, m.dot(a))
        s += (P[i] - P[i - 1]).length if i else 0
        for o, z in sec:
            V.append((p.x + m.x * o, p.y + m.y * o, z))
            kc.append((s, o, z))
    F = []
    for i in range(n - 1):
        for j in range(k if closed else k - 1):
            l = (j + 1) % k
            F.append([i * k + j, i * k + l, (i + 1) * k + l, (i + 1) * k + j])
    if closed:
        F += [list(range(k))[::-1], [(n - 1) * k + j for j in range(k)]]
    # (the faces look outwards whichever way the section turns)
    ar = sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(sec, sec[1:] + sec[:1]))
    if ar < 0:
        F = [f[::-1] for f in F]
    b.add(V, F, mat, kc=kc, smooth=smooth, tone=tone)


def quad(name, pts, mat, coll):
    """one flat quad: bottom left, bottom right, top right, top left as looked at; UV 0..1"""
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(p) for p in pts], [], [(0, 1, 2, 3)])
    uv = me.uv_layers.new(name='UVMap')
    for i, q in enumerate(((0, 0), (1, 0), (1, 1), (0, 1))):
        uv.data[i].uv = q
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    coll.objects.link(ob)
    return ob


# =====================================================================================================================
# the walls
# =====================================================================================================================
MID = (YN + YF) / 2
# the back's openings: (y0, y1, z0, z1)
BACK = dict(balcony=(10.55, 12.35, 4.30, 6.20), kitchen=(11.75, 13.15, 2.86, 3.66), pantry=(9.85, 10.45, 3.00, 3.62),
            door=(7.95, 8.80, 2.985, 4.95), bath=(6.15, 7.00, 3.75, 4.45), stair=(4.50, 5.50, 3.55, 4.55), bed=(4.55, 6.15, 5.25, 6.50), closet=(7.45, 8.35, 5.45, 6.45))
FAR = dict(room=(-8.20, -7.10, 4.95, 6.05), kitchen=(-9.95, -8.95, 2.98, 3.85))                # (x0, x1, z0, z1)
NEAR = dict(bed=(-9.55, -8.15, 5.20, 6.45), stair=(-7.15, -6.35, 5.05, 6.45), low=(-9.35, -8.35, 3.55, 4.50), low2=(-7.25, -6.25, 3.55, 4.50))
LAT = (7.60, 8.50, 5.30, 6.17)                                                                 # the wing's lit window on the street


def main_ridge(x):
    """the lower roof's underside at x"""
    xm = (XG + XB - .55) / 2
    return ZG + .02 + (min(XG - x, x - (XB - .55))) * TAN


def wing_ridge(x):
    return ZGW + .02 + (min(XGW - x, x - (XB - .50))) * TAN


def walls(c):
    sd, sw = R['siding'], R['siding_wing']
    b = Build('wall_street', 1)
    b.M = place((XW, MID, 0), '+X')
    half = (YF - YN) / 2
    hn = MID - YH
    w = (WIN[0] - MID, WIN[2], WIN[1] - MID, WIN[3])
    ob = [(w[0] - .07, w[1] - .03, w[2] + .07, w[3] + .03)]
    clap(b, -hn, half - .045, Z1, ZT + .05, sd, Z1, C1, ob, (True, False), joints=.5)
    b.box(half - .046, half + .026, -.030, .02, Z1 - .01, ZT + .03, R['cornerb'], .004)            # the far corner's board: a straight end
    core(b, -hn + .01, half - .01, Z1, ZT, [(w[0], w[1], YR - MID, w[3])], R['core'])
    b.box(w[2], YR - MID, 0, .082, w[1], w[3], R['core'], 0)                                       # (thin beside the jamb: the desk stands in the recess)
    b.done(coll=c)
    b = Build('wall_strip', 10)
    b.M = place((0, YH, 0), '-Y')                                            # the 18 cm that face the street's near end
    clap(b, XWING - .09, XW, Z1, ZT + .05, R['siding_strip'], Z1, C1, (), (False, True), nails=False)
    b.done(coll=c)

    b = Build('wall_far', 2)                                                  # the far end and its gable
    xm = (XB + XW) / 2
    b.M = place((xm, YF, 0), '+Y')                                            # (u = xm - x)
    h2 = (XW - XB) / 2
    U = lambda q: (xm - q[1], q[2], xm - q[0], q[3])
    ops = [U(q) for q in FAR.values()]
    clap(b, -h2, h2, Z1, 8.2, R['siding_far'], Z1, C1, [(q[0] - .06, q[1] - .05, q[2] + .06, q[3] + .06) for q in ops], (True, True), joints=.55, line=R['lineb'],
         rake=lambda z: (-h2, h2) if z < ZT else (xm - (XG - (z - ZG + .06) / TAN), xm - (XB - .55 + (z - ZG + .06) / TAN)))
    core(b, -h2 + .01, h2 - .01, Z1, ZT, ops, R['core'])
    zr = main_ridge((XG + XB - .55) / 2) - .10
    b.prism([(-h2, ZT), (h2, ZT), (xm - (XG + XB - .55) / 2, zr)], .10, R['core'], m=Matrix.Translation((0, .11, 0)))
    b.done(coll=c)

    b = Build('wall_back', 3)
    b.M = place((XB, MID, 0), '-X')                                           # (u = MID - y)
    V = lambda q: (MID - q[1], q[2], MID - q[0], q[3])
    ops = [V(BACK[k]) for k in ('balcony', 'kitchen', 'pantry')]
    clap(b, -half, half, Z1, ZT + .05, R['siding_back'], Z1, C1, [(q[0] - .06, q[1] - .05, q[2] + .06, q[3] + .06) for q in ops], (True, False), joints=.55, line=R['lineb'])
    core(b, -half + .01, half - .01, Z1, ZT, ops, R['core'])
    b.done(coll=c)

    # ---- the wing
    wm, wh = (YW0 + YN) / 2, (YN - YW0) / 2
    b = Build('wing_wall_street', 4)
    b.M = place((XWING, wm, 0), '+X')
    l = (LAT[0] - wm, LAT[2], LAT[1] - wm, LAT[3])
    clap(b, -wh, wh - .15, ZW1, ZTW + .05, sw, ZW1, C2, [(l[0] - .03, l[1] - .05, l[2] + .03, l[3] + .05)], (True, False), joints=1.5, line=R['linew'], gap=.016, belly=.006)
    core(b, -wh + .01, wh, ZW1, ZTW, [l], R['core'])
    b.box(wh - .15, wh + .004, -.010, .02, ZW1 - .02, ZTW, R['corner'], .005)                    # the dark corner post
    b.done(coll=c)
    b = Build('wing_wall_near', 5)
    wx, wx2 = (XB + XWING) / 2, (XWING - XB) / 2
    b.M = place((wx, YW0, 0), '-Y')
    N = lambda q: (q[0] - wx, q[2], q[1] - wx, q[3])
    ops = [N(q) for q in NEAR.values()]
    rk = lambda z: (-wx2, wx2) if z < ZTW else (XB - .50 + (z - ZGW + .06) / TAN - wx, XGW - (z - ZGW + .06) / TAN - wx)
    clap(b, -wx2, wx2, ZW1, 8.6, R['wing_near'], ZW1, C2, [(q[0] - .06, q[1] - .05, q[2] + .06, q[3] + .06) for q in ops], (True, True), rake=rk, joints=.55, line=R['lineb'])
    core(b, -wx2 + .01, wx2 - .01, ZW1, ZTW, ops, R['core'])
    b.prism([(-wx2, ZTW), (wx2, ZTW), ((XGW + XB - .50) / 2 - wx, wing_ridge((XGW + XB - .5) / 2) - .10)], .10, R['core'], m=Matrix.Translation((0, .11, 0)))
    b.done(coll=c)
    b = Build('wing_wall_far', 6)                                             # what stands over the lower roof
    b.M = place((wx, YN, 0), '+Y')
    rk2 = lambda z: (-wx2, wx2) if z < ZTW else (wx - (XGW - (z - ZGW + .06) / TAN), wx - (XB - .50 + (z - ZGW + .06) / TAN))
    clap(b, -wx2, wx2, 6.48 + C2, 8.6, R['siding_far'], ZW1, C2, (), (False, True), rake=rk2, nails=False)
    core(b, -wx2 + .01, wx2 - .01, ZT - .1, ZTW, [], R['core'])
    b.prism([(-wx2, ZTW), (wx2, ZTW), (wx - (XGW + XB - .50) / 2, wing_ridge((XGW + XB - .5) / 2) - .10)], .10, R['core'], m=Matrix.Translation((0, .11, 0)))
    b.done(coll=c)
    b = Build('wing_wall_back', 7)
    b.M = place((XB, wm, 0), '-X')
    V2 = lambda q: (wm - q[1], q[2], wm - q[0], q[3])
    ops = [V2(BACK[k]) for k in ('door', 'bath', 'stair', 'bed', 'closet')]
    clap(b, -wh, wh, ZW1, ZTW + .05, R['wing_back'], ZW1, C2, [(q[0] - .06, q[1] - .05, q[2] + .06, q[3] + .06) for q in ops], (False, True), joints=.55, line=R['lineb'])
    core(b, -wh + .01, wh - .01, ZW1, ZTW, ops, R['core'])
    b.done(coll=c)

    # ---- sills, floor beams, the corner boards of the back
    b = Build('frame', 8)
    b.box(XB, XW - .05, YN + .01, YF - .01, Z1 - .10, Z1 + .01, R['core'], 0)                     # the lower house's floor
    b.box(XW - .06, XW + .012, YN, YF, Z1 - .035, Z1 + .012, R['fascia'], .004)
    b.box(XB - .03, XB + .03, YF - .02, YF + .03, Z1, ZT, R['siding_back'], .006)
    b.box(XB - .034, XB + .004, YN - .05, YN + .05, Z1, ZT + .35, R['fascia'], .006)
    b.box(XW - .05, XW + .024, YF - .002, YF + .030, Z1 - .01, ZT - .20, R['trimf'], .004)
    b.box(XB - .024, XB + .05, YF - .002, YF + .030, Z1 - .01, ZT - .20, R['trimf'], .004)
    for s, y in ((-1, YF + .03),):
        b.box(XB, XW, y - .004, y + .022, Z2 - .06, Z2 + .08, R['fascia'], .006)
    b.box(XB - .052, XB - .02, YN, YF, Z2 - .06, Z2 + .08, R['fascia'], .006)
    b.done(coll=c)
    b = Build('wing_frame', 9)
    b.box(XB, XWING - .05, YW0 + .01, YN - .01, ZW1 - .10, ZW1 + .01, R['core'], 0)
    b.box(XWING - .05, XWING + .035, YW0 - .02, YN, ZW1 - .10, ZW1 + .010, R['fascia'], .006)
    b.box(XB - .035, XWING, YW0 - .035, YW0 + .05, ZW1 - .10, ZW1 + .010, R['fascia'], .006)
    b.box(XB - .035, XB + .05, YW0, YN, ZW1 - .10, ZW1 + .010, R['fascia'], .006)
    for (x, y) in ((XB, YW0), (XWING, YW0)):
        b.box(x - .045, x + .045, y - .045, y + .045, ZW1, ZTW, R['corner'], .008)
    b.box(XB, XWING, YW0 - .05, YW0 - .018, 4.96, 5.08, R['fascia'], .006)
    b.box(XB - .05, XB - .018, YW0, YN, 4.99, 5.11, R['fascia'], .006)
    b.done(coll=c)


# =====================================================================================================================
# the roofs
# =====================================================================================================================
TW, TL = 0.28, 0.235


def tiles(b, M, w, slope, clip=None, eave=True, roll=.058, mat=None):
    """S tiles on a slope of frame M (x along the eave, y up the slope, z out of it), from x 0 to w. clip(v) bends the
    vertices of a tile cut by a hip or a wall, and says whether any of it is left"""
    mt = mat or R['tile']
    nx, ny = max(1, round(w / TW)), max(1, round(slope / TL))
    tw, tl = w / nx, slope / ny
    sect = lambda u: np.where(u < .66, -.022 * min(1, roll / .05) * np.sin(np.pi * u / .66), roll * np.abs(np.sin(np.pi * (u - .66) / .34)) ** .85)

    def put(fn, *a, **k):
        b.sheet(fn, *a, **k)
        if clip:
            v, ok = clip(b.V[-1])
            b.V[-1] = v
            if not ok:
                for q in (b.V, b.Fc, b.N, b.K, b.T, b.S, b.S2, b.E, b.MI):
                    q.pop()
                b.nv -= len(v)
            return ok
        return True
    for j in range(ny):
        for i in range(nx):
            y0 = j * tl - .035
            dz, tx, ry = b.r.uniform(-.002, .004), b.r.uniform(-.003, .003), b.r.uniform(-.7, .7)
            if b.r.random() < .05 and j:
                y0, dz = y0 - b.r.uniform(.006, .018), dz + .003
            m = M @ Matrix.Translation((i * tw + tx, y0, .016 + dz)) @ Matrix.Rotation(math.radians(-3.6), 4, 'X') @ Matrix.Rotation(math.radians(ry), 4, 'Z')
            tn = b.r.random()
            put(lambda u, v: (u * (tw + .012), v * tl * 1.28, sect(u) + .028), 10, 1, mt, .016, m=m, tone=tn)
            if j == 0 and eave:
                kept = put(lambda u, v: (u * (tw + .004), .004 - .004 * v, sect(u) + .034 - v * (.058 - .012 * np.sin(np.pi * np.minimum(u / .66, 1)))), 10, 1, mt, .014, m=m, tone=tn)
                if not kept:
                    continue
                e = min(1, roll / .05)
                b.lathe([(r_ * e, h_) for r_, h_ in [(0, 0), (.032, 0), (.035, .004), (.038, .012), (.045, .012), (.048, .009), (.048, -.03)][::-1]], mt, 18,
                        m=m @ Matrix.Translation((tw * .83, .010, .026)) @ Matrix.Rotation(math.pi / 2, 4, 'X'), tone=tn)


def saw(ob, co, no):
    """cuts an object along a plane (its faces on the normal's side go): tiles sawn to a hip"""
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], dist=1e-5, plane_co=co, plane_no=no, clear_outer=True)
    bm.to_mesh(ob.data)
    bm.free()


def run_of_caps(b, p, q, r=.068, step=.30, mat=None):
    """half-round cover tiles along a hip, a verge or a ridge, each lapping the one below, from p up to q"""
    p, q = Vector(p), Vector(q)
    d = (q - p)
    n = max(1, round(d.length / step))
    l = d.length / n
    rot = d.to_track_quat('Y', 'Z').to_matrix().to_4x4()
    for i in range(n):
        m = Matrix.Translation(p + d * i / n + Vector((0, 0, b.r.uniform(-.0015, .0015)))) @ rot
        b.lathe([(0, 0), (r - .006, 0), (r, .005), (r, .03), (r - .008, .036), (r - .010, l + .02), (0, l + .02)], mat or R['tile'], 16, 'Y', m=m)


def ridge(b, x, z, y0, y1, ends=(True, True)):
    """the stacked ridge, its caps and its end tiles"""
    mt, w, ym = R['tile'], y1 - y0, (y0 + y1) / 2
    T = Matrix.Translation((x, ym, z)) @ Matrix.Rotation(math.pi / 2, 4, 'Z')
    for q, (hw, zz) in enumerate(((.14, 0), (.122, .036), (.104, .072), (.088, .108))):
        k = max(1, round(w / .33))
        for i in range(k):
            x0 = -w / 2 + (i + (.5 if q % 2 else 0) - .25) * w / k
            b.box(max(-w / 2, x0) + .001, min(w / 2, x0 + w / k) - .001, -hw, hw, zz - .05 * (q == 0), zz + .033, mt, .006, .0015, m=T)
    run_of_caps(b, (x, y0, z + .150), (x, y1, z + .150), .070)
    for s, on in zip((-1, 1), ends):
        if not on:
            continue
        m = T @ Matrix.Translation((s * (w / 2 + .004), 0, -.08)) @ Matrix.Rotation(math.radians(90 * s), 4, 'Z')
        b.prism([(-.17, 0), (.17, 0), (.185, .05), (.15, .10), (.145, .20), (.10, .285), (.045, .325), (0, .34), (-.045, .325), (-.10, .285), (-.145, .20),
                 (-.15, .10), (-.185, .05)], .045, mt, .010, m=m)
        b.lathe([(0, 0), (.075, 0), (.075, .012), (.062, .022), (.048, .016), (.030, .026), (0, .032)], mt, 24, m=m @ Matrix.Translation((0, -.045, .19)) @ Matrix.Rotation(math.pi / 2, 4, 'X'))


def gutter_path(b, path, z, mat, lip, r=.060, straps=.62, start=.25):
    """a half-round gutter along a plan path of its inner edge, a bright rolled lip on its outer rim, its straps"""
    th = np.linspace(math.pi, 2 * math.pi, 11)
    out = [(r + r * math.cos(t), z + .010 + 1.05 * r * math.sin(t)) for t in th]
    sec = out + [(r + (r - .004) * math.cos(t), z + .010 + (r - .004) * 1.05 * math.sin(t)) for t in th[::-1]]
    sweep(b, path, sec, mat, smooth=True)
    sweep(b, path, [(2 * r - .006, z + .002), (2 * r + .005, z + .002), (2 * r + .006, z + .007), (2 * r + .002, z + .012), (2 * r - .005, z + .011)], lip)
    P = [Vector((*p, 0)) for p in path]
    for p, q in zip(P, P[1:]):
        d = q - p
        t, u = start, d.normalized()
        nr = Vector((u.y, -u.x, 0))
        while t < d.length - .05:
            o = p + u * t
            b.tube([o + nr * (r + (r + .006) * math.cos(a)) + Vector((0, 0, z + .010 + (r + .006) * 1.05 * math.sin(a))) for a in th] + [o + nr * -.01 + Vector((0, 0, z + .03))], .0032, mat, 6)
            t += straps
    for p, q in ((P[0], P[1]), (P[-1], P[-2])):                                                    # the closed ends
        u = (p - q).normalized()
        n_ = (P[1] - P[0]).normalized() if p is P[0] else (P[-1] - P[-2]).normalized()
        nr = Vector((n_.y, -n_.x, 0))
        V = [p + nr * o + Vector((0, 0, zz)) for o, zz in out]
        b.add([tuple(v) for v in V], [list(range(len(V)))[:: (1 if p is P[0] else -1)]], mat)
        b.add([tuple(v - u * .003) for v in V], [list(range(len(V)))[:: (-1 if p is P[0] else 1)]], mat)


def soffit(b, x0, x1, z0, z1, ya, yb, n=5, near=None):
    """the boards under an eave, from the wall (x0, z0) to the fascia (x1, z1), along the street, their edges showing; near(x):
    where each begins (the mitre of the return)"""
    for i in range(n):
        a, c = i / n, (i + 1) / n
        xa, xb_, za, zb = x0 + (x1 - x0) * a, x0 + (x1 - x0) * c, z0 + (z1 - z0) * a, z0 + (z1 - z0) * c
        y_a, y_b = (near(xa), near(xb_)) if near else (ya, ya)
        gap = .005
        dz = .004 * (i % 2)
        V = [(xa + gap, y_a, za + dz), (xb_ - gap * 0, y_b, zb + dz), (xb_, yb, zb + dz), (xa + gap, yb, za + dz)]
        V += [(x, y, z + .018) for x, y, z in V]
        b.add(V, [[3, 2, 1, 0], [4, 5, 6, 7], [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]], R['soffit'], kc=[(v[1], v[0], v[2]) for v in V],
              edge=np.array([[abs(0 if (k in (0, 1)) else 1) * .1] * 4 for k in range(24)], float))


def slope_frame(x, y, z, face, tan=TAN):
    """a slope's frame: origin on its eave line, x along it, y up it; face: where it looks"""
    return Matrix.Translation((x, y, z)) @ Matrix.Rotation(kit.turn(face), 4, 'Z') @ Matrix.Rotation(math.atan(tan), 4, 'X')


def roofs(c):
    cs = math.cos(math.atan(TAN))
    # ================================================= the lower house
    xe, ze = XG - .055, ZG + .012                                            # the tiles' eave line, over the gutter
    xbk = XB - .55
    xr = (xe + xbk) / 2
    run = xe - xr
    zr = ze + run * TAN
    b = Build('roof', 11)
    ynear, yfar = YN - .40, YF + .03
    # the street slope: hipped at the near corner as far back as the wing, then against the wing's wall
    def clip(v):
        v = v.copy()
        if v[:, 0].mean() < XRET - .02:                                       # up the slope: the wing's wall stops it
            ok = (v[:, 1] > YN + .03).any()
            v[:, 1] = np.clip(v[:, 1], YN + .02, yfar + .02)
            return v, ok
        return v, v[:, 1].mean() > YN + .75                                   # (the others, by the hip: below, sawn)

    def near(v):
        return v, v[:, 0].mean() >= XRET - .02 and v[:, 1].mean() <= YN + .75
    w = yfar - ynear
    tiles(b, slope_frame(xe, ynear, ze - .014, '+X'), w, run / cs, clip, roll=.034)
    hp = Build('roof_hip_street', 16)
    tiles(hp, slope_frame(xe, ynear, ze - .014, '+X'), w, run / cs, near, roll=.034)
    hip_ = (Vector((xe, ynear, 0)), Vector((1, 1, 0)).normalized())
    saw(hp.done(coll=c), hip_[0], -hip_[1])
    # the back slope
    w2 = yfar - YN - .02
    bk = Build('roof_back', 18)
    tiles(bk, slope_frame(xbk, yfar, ze - .014, '-X'), w2, run / cs, roll=.056, mat=R['tile_back'])
    bk.done(coll=c)

    # the little hip that looks at the painter: flat pans sawn to the hip, a small roll on each joint, as painted
    L, n = xe - XRET, 3
    hz = lambda y: 6.566 + (y - ynear + .015) * TAN
    joints_ = (XRET, -5.040, -4.775, xe)

    hp = Build('roof_hip_return', 17)
    for k in range(n + 1):
        ya, yb = (ynear - .015, ynear + .16) if k == 0 else (ynear + .075 + (k - 1) * L / n, ynear + .105 + k * L / n)
        for x0_, x1_ in zip(joints_, joints_[1:]):
            if k == 0:                                                        # the front course: flat, its edge straight
                V = [(x0_ + .0015, ya, hz(ya)), (x1_ - .0015, ya, hz(ya)), (x1_ - .0015, yb, hz(yb)), (x0_ + .0015, yb, hz(yb))]
                V += [(x, y, z - .060) for x, y, z in V]
                e_ = np.full((24, 4), .05)
                e_[0:2] = .0
                hp.add(V, [[0, 1, 2, 3], [7, 6, 5, 4], [0, 4, 5, 1], [1, 5, 6, 2], [2, 6, 7, 3], [3, 7, 4, 0]], R['tile'], kc=V, edge=e_)
                continue
            wv = lambda u: .020 * np.abs(np.sin(np.pi * np.clip((u - .62) / .38, 0, 1))) ** .85 - .007 * np.sin(np.pi * np.clip(u / .62, 0, 1))
            hp.sheet(lambda u, v: (x0_ + u * (x1_ - x0_ + .008), ya + v * (yb + .03 - ya), hz(ya + v * (yb + .03 - ya)) + .020 * (1 - v) + wv(u)), 14, 1, R['tile'], .018)
    saw(hp.done(coll=c), *hip_)
    for x_ in joints_[1:3]:                                                   # the two knobs of the painter's eave
        b.box(x_ + .004, x_ + .050, ynear - .019, ynear + .045, 6.560, 6.579, R['tile'], .006)
    b.box(XRET - .016, XRET + .002, ynear - .010, YN + .02, 6.520, 6.578, R['fascia'], .003)
    b.add([(XRET - .002, ynear - .01, 6.50), (XRET - .002, YN + .10, 6.58), (XRET - .002, YN + .10, hz(YN + .10) - .004), (XRET - .002, ynear - .01, hz(ynear) - .004)], [[0, 1, 2, 3]], R['fascia'])
    b.box(XWING - .01, XRET + .012, YN + .006, YH + .02, 6.60, 6.785, R['tile'], .004)                # (the slot against the wing, closed)
    zh = lambda d: ze + d * TAN + .004
    d1 = xe - XRET - .02
    # the hip's caps grow as they climb: each as high as it can be and still hide behind the eave from the painter's eye
    ds = [.028, .15, .29, .44, .60]
    top_ = lambda d: 6.556 + d * .540
    for k, (d0, d2) in enumerate(zip(ds, ds[1:])):
        r0, r1 = .040 + .07 * d0, .040 + .07 * d2
        p0, p1 = Vector((xe - d0, ynear + d0, top_(d0) - r0)), Vector((xe - d2 - .02, ynear + d2 + .02, top_(d2 + .02) - r1))
        m = Matrix.Translation(p0) @ (p1 - p0).to_track_quat('Y', 'Z').to_matrix().to_4x4()
        l = (p1 - p0).length
        b.lathe([(0, 0), (r0 - .012, 0), (r0 - .010, .004), (r0 - .002, .004), (r0, .008), (r0, .030), (r0 - .006, .036), (r1 - .008, l), (0, l)], R['tile'], 28, 'Y', m=m)
    for s_ in (-1, 1):                                                        # the mortar bed under the caps
        o_ = .030 * s_
        b.tube([(xe - .05 + o_, ynear + .05 + o_, zh(.05) - .030), (xe - d1 - .10 + o_, ynear + d1 + .10 + o_, zh(d1 + .10) - .020)], .040, kit.concrete('#2c3448', streaks=0), 10)
    tri = [(xe - .15, ynear - .012), (xe + .030, ynear - .012), (xe + .030, ynear + .17)]                  # the corner, solid under the last cap
    V = [(x, y, 6.500) for x, y in tri] + [(x, y, 6.552) for x, y in tri]
    b.add(V, [[2, 1, 0], [3, 4, 5], [0, 1, 4, 3], [1, 2, 5, 4], [2, 0, 3, 5]], R['tile'])
    b.box(xe - .15, xe + .034, ynear + .020, ynear + .15, 6.486, 6.493, R['under'], .002)        # (the gutter's corner, covered)
    ridge(b, xr, zr + .050, YN + .03, yfar - .02, (False, True))
    for s, x0 in ((1, xe), (-1, xbk)):                                        # the far verge: cover tiles, a barge board
        run_of_caps(b, (x0 - s * .05, yfar - .03, ze + .05 * TAN + .055), (xr, yfar - .03, zr + .062), .062, TL)
        ax = Vector((xr - x0, 0, zr - ze)).normalized()
        L = math.hypot(xr - x0, zr - ze)
        rot = Matrix(((ax.x, 0, -ax.z * s, x0), (0, 1, 0, yfar), (ax.z, 0, abs(ax.x), ze), (0, 0, 0, 1)))
        for y_0, y_1, up, dn, mt in ((-.028, .004, lambda t: .012, lambda t: -.045 - .125 * t, R['fascia']), (.004, .016, lambda t: -.045 - .095 * t, lambda t: -.045 - .125 * t, R['navy'])):
            st = ((.02, 0), (1.0, 1), (L, 1))                                 # (its foot rises to the boxed eave's)
            V = [(a_, y_, h_(t)) for a_, t in st for y_, h_ in ((y_0, dn), (y_1, dn), (y_1, up), (y_0, up))]
            F_ = [[4 * i + k, 4 * i + (k + 1) % 4, 4 * i + 4 + (k + 1) % 4, 4 * i + 4 + k] for i in range(2) for k in range(4)] + [[3, 2, 1, 0], [8, 9, 10, 11]]
            b.add(V, F_, mt, m=rot, kc=V)
    # flashing along the wing's wall: lapped zinc sheets, a batten over them
    zn = kit.galvanised('#4c5666', streaks=.6, tone=.5)
    for s, x0 in ((1, -5.60), (-1, xbk)):                                     # (from behind the wing's corner, for the painter)
        za_ = ze + (xe - x0) * TAN if s == 1 else ze
        run_, m_ = abs(xr - x0), max(1, round(abs(xr - x0) / .42))
        for k in range(m_):
            a, q = k / m_, (k + 1) / m_ + .03 / run_
            X_ = lambda t: x0 + (xr - x0) * min(1, t)
            Z_ = lambda t: za_ + (zr - za_) * min(1, t)
            y0_ = YN + .036 + .004 * (k % 2)
            b.add([(X_(a), y0_, Z_(a) + .285), (X_(q), y0_, Z_(q) + .285), (X_(q), y0_ + .012, Z_(q) + .10), (X_(a), y0_ + .012, Z_(a) + .10)], [[0, 1, 2, 3]], zn)
            b.add([(X_(a), y0_ + .012, Z_(a) + .10), (X_(q), y0_ + .012, Z_(q) + .10), (X_(q), y0_ + .11, Z_(q) + .062), (X_(a), y0_ + .11, Z_(a) + .062)], [[0, 1, 2, 3]], zn)
    b.done(coll=c)

    b = Build('eaves', 12)
    # the eave round the near corner: deck edge, fascia, lower moulding, gutter; everything mitred (path: outwards at its right)
    far = YF + .012
    xf, yf = xe - .115, ynear + .17
    path = [(xf, far), (xf, yf), (XRET, yf)]
    path = path[::-1]
    zb_ = ZG - .115
    ps = [(xf, yf), (xf, far)]
    sweep(b, ps, [(-.030, zb_ + .035), (0, zb_ + .035), (0, ze + .03), (-.030, ze + .03)], R['under'])
    sweep(b, ps, [(-.075, zb_ + .012), (-.018, zb_ + .012), (-.018, zb_ + .050), (-.075, zb_ + .050)], R['mould'])
    xs_ = -5.20
    F_ = [(XRET, 6.512), (xs_, 6.512), (xf, zb_ + .012), (xf, ze + .03), (XRET, ze + .03)]
    for y_ in (yf, yf + .03):
        b.add([(x, y_, z) for x, z in F_], [[0, 1, 2, 3, 4]], R['under'])
    for (p, q) in zip(F_[:2], F_[1:3]):
        b.add([(p[0], yf, p[1]), (q[0], yf, q[1]), (q[0], yf + .03, q[1]), (p[0], yf + .03, p[1])], [[0, 1, 2, 3]], R['under'])
    sweep(b, path, [(-.03, ze - .004), (.105, ze - .012), (.105, ze + .010), (-.03, ze + .018)], R['fascia'])
    gutter_path(b, [(x + (.045 if x == xf else 0), y - (.045 if y == yf else 0)) for x, y in path], ZG - .006, R['navy'], R['navylip'], .058, start=.62)
    # under it: the sloping boards, the return's, a batten halfway
    x1, z1, z0 = xf - .03, zb_ + .050, ZT + .012
    mit = lambda x: yf + .03 + (x1 - x)
    soffit(b, XW - .01, x1, z0, z1, 0, far, 5, near=mit)
    xa = XWING + .07
    ym_ = yf + .03 + (x1 - XW + .01)
    yh = YH - .03
    V = [(xa, yf + .02, 6.530), (xs_, yf + .02, 6.530), (x1, yf + .02, z1), (XW - .01, ym_, z0), (XW - .01, yh, z0), (xa, yh, z0)]
    F_ = [[0, 1, 4, 5], [1, 2, 4], [2, 3, 4]]
    b.add(V, F_, R['soffit'])
    b.box(XW - .01, XW + .030, YH, far, ZT - .025, ZT + .035, R['black'], .004)                    # the dark line where the wall meets it
    b.box(XWING, XW + .030, YH - .028, YH, ZT - .035, ZT + .035, R['black'], .004)
    xm = (XW + x1) / 2 + .10
    zm = z0 + (z1 - z0) * (xm - XW) / (x1 - XW)
    # the boxed far end, its foot level
    b.add([(XW - .02, far, zb_ + .012), (xf + .02, far, zb_ + .012), (xf + .02, far, ze + .01), (XW - .02, far, ze + .01 + (xf + .02 - XW) * TAN)],
          [[0, 1, 2, 3]], R['black'])
    for x_, sg in ((XW - .02, 1), (XB + .02, -1)):                            # (and from the far side, a boarded end)
        xo = xf + .02 if sg > 0 else xbk + .095
        V = [(x_, far + .008, zb_ + .012), (xo, far + .008, zb_ + .012), (xo, far + .008, ze - .01), (x_, far + .008, ze - .01 + abs(xo - x_) * TAN)]
        b.add(V, [[0, 1, 2, 3]], R['lineb'])
        zt_ = lambda x: ze - .035 + abs(xo - x) * TAN
        for k in range(5):                                                    # boards, lapped as on the wall
            za = zb_ + .014 + k * .098
            xl = xo if k == 0 else max(min(xo, x_ + sg * (abs(xo - x_) - max(0, (za + .088 - ze + .035) / TAN))), x_) if sg > 0 else min(max(xo, x_ + sg * (abs(xo - x_) - max(0, (za + .088 - ze + .035) / TAN))), x_)
            if abs(xl - x_) > .04:
                b.box(min(x_, xl), max(x_, xl), far + .010, far + .024, za, za + .090, R['trimf'], .003)
    b.box(XW - .02, XG - .012, far - .004, far + .014, zb_ + .004, zb_ + .030, R['navy'], .003)
    b.add([(xf, far + .010, zb_ + .02), (XG - .004, far + .010, zb_ + .02), (XG - .004, far + .010, ze + .02), (xf, far + .010, ze + .06)], [[0, 1, 2, 3]], R['navy'])
    # the back eave
    xfb = xbk + .115
    pb = [(xfb, far), (xfb, YN + .03)][::1]
    pb = [(xfb, YF + .012), (xfb, YN + .03)]
    sweep(b, pb[::-1][::-1], [(-.030, zb_ + .035), (0, zb_ + .035), (0, ze + .03), (-.030, ze + .03)][::1], R['fascia'])
    for i in range(5):
        a, q = i / 5, (i + 1) / 5
        xs = [XB - .02 + (xfb + .03 - XB + .02) * t for t in (a, q)]
        zs = [z0 + (z1 - z0) * t for t in (a, q)]
        b.add([(xs[0], YN + .03, zs[0]), (xs[1] + .004, YN + .03, zs[1]), (xs[1] + .004, YF + .01, zs[1]), (xs[0], YF + .01, zs[0])], [[0, 1, 2, 3]], R['soffit'])
    b.add([(XB, far, zb_ + .012), (xfb - .02, far, zb_ + .012), (xfb - .02, far, ze), (XB, far, ze + (XB - xfb) * TAN)], [[0, 1, 2, 3]], R['fascia'])
    gutter_path(b, [(xfb - .045, YF + .012), (xfb - .045, YN + .03)], ZG - .006, R['navy'], R['navylip'], .058)
    b.done(coll=c)

    # ================================================= the wing
    xe, ze = XGW - .050, ZGW + .012
    xbk = XB - .50
    xr = (xe + xbk) / 2
    run = xe - xr
    zr = ze + run * TAN
    yn, yf_ = YW0 - .40, YN + .03
    b = Build('wing_roof', 13)
    fit = lambda v: (v, True)
    tiles(b, slope_frame(xe, yn, ze - .008, '+X'), yf_ - .04 - yn, run / cs, roll=.045)
    bk = Build('wing_roof_back', 19)
    tiles(bk, slope_frame(xbk, yf_ - .04, ze - .008, '-X'), yf_ - .04 - yn, run / cs, roll=.056, mat=R['tile_back'])
    bk.done(coll=c)
    ridge(b, xr, zr + .050, yn + .03, yf_ - .04)
    for yv, sg in ((yf_ - .06, 1), (yn + .02, -1)):
        for s, x0 in ((1, xe), (-1, xbk)):
            run_of_caps(b, (x0 - s * .10, yv, ze + .10 * TAN + .072), (xr, yv, zr + .072), .064, TL)
            ax = Vector((xr - x0, 0, zr - ze)).normalized()
            L = math.hypot(xr - x0, zr - ze)
            rot = Matrix(((ax.x, 0, -ax.z * s, x0), (0, 1, 0, yv + sg * .030), (ax.z, 0, abs(ax.x), ze), (0, 0, 0, 1)))
            b.box(.02, L, -.016, .016, -.17, .012, R['fascia'], .005, m=rot)
    b.done(coll=c)
    b = Build('wing_eaves', 14)
    far = YN - .006
    xf = xe - .105
    zb_ = ZGW - .085
    path = [(xf, yn + .05), (xf, far)]
    path = path
    for X_, pth, x_in, sgn in ((xf, [(xf, far), (xf, yn + .05)][::-1], XWING, 1), (xbk + .105, [(xbk + .105, far), (xbk + .105, yn + .05)], XB, -1)):
        sweep(b, pth, [(-.028, zb_ + .02), (0, zb_ + .02), (0, ze + .03), (-.028, ze + .03)], R['fascia'])
        sweep(b, pth, [(-.070, zb_), (-.016, zb_), (-.016, zb_ + .036), (-.070, zb_ + .036)], R['mould'])
        sweep(b, pth, [(-.03, ze - .004), (.100, ze - .012), (.100, ze + .010), (-.03, ze + .018)], R['fascia'])
        gutter_path(b, [(x + sgn * .040, y) for x, y in pth], ZGW - .006, R['navy'], R['navylip'], .055)
        a, e = x_in - sgn * .01, X_ - sgn * .03
        for i in range(4):
            t0, t1 = i / 4, (i + 1) / 4
            V = [(a + (e - a) * t, y, ZTW + .02 + (zb_ + .036 - ZTW - .02) * t + .004 * (i % 2)) for t, y in ((t0, yn + .05), (t1, yn + .05), (t1, far), (t0, far))]
            b.add(V, [[0, 1, 2, 3]], R['soffit'])
    b.box(XWING, XWING + .032, YW0, far, ZTW - .020, ZTW + .04, R['black'], .004)
    for y, on in ((far, 1), (yn + .05, 0)):                                   # its boxed ends, black, their feet level
        b.add([(XWING - .02, y, zb_), (xf + .02, y, zb_), (xf + .02, y, ze + .01), (XWING - .02, y, ze + .01 + (xf + .02 - XWING) * TAN)], [[0, 1, 2, 3]], R['black'])
    # the verge's soffit at the near gable
    for s, x0 in ((1, xe), (-1, xbk)):
        V = [(x0, yn + .03, ze - .05), (xr, yn + .03, zr - .05), (xr, YW0, zr - .05), (x0, YW0, ze - .05)]
        b.add(V, [[0, 1, 2, 3]], R['soffit'])
    b.done(coll=c)

    # ---- on the roofs: an aerial, a dish, two vents (kept off the boy's tiles, y 11.3 .. 12.6 along the street eave)
    b = Build('wing_roof_things', 15)
    st = R['steel']
    ax, ay, az = xr + .0, 5.6, zr + .20
    b.cyl((ax, ay, az - .05), .016, 1.75, st, seg=10)
    for zz, n, L in ((az + 1.55, 6, .8), (az + 1.1, 4, 1.05)):
        b.tube([(ax - .05, ay - .5, zz), (ax - .05, ay + .6, zz)], .007, st, 8)
        for k in range(n):
            y = ay - .45 + k * 1.0 / (n - 1)
            l = L * (1 - .08 * k) / 2
            b.tube([(ax - .05 - l, y, zz + .008), (ax - .05 + l, y, zz + .008)], .004, st, 6)
    for a in (20, 140, 260):
        b.tube([(ax, ay, az + 1.0), (ax + .9 * math.cos(math.radians(a)), ay + .9 * math.sin(math.radians(a)), az - .12 - .9 * abs(math.cos(math.radians(a))) * TAN)], .0022, st, 5)
    b.done(coll=c)
    for nm, x, y in (('roof_vent', -9.2, 12.3), ('wing_roof_vent', -9.6, 6.7)):
        b = Build(nm, 15)
        zz = (ZG if y > YN else ZGW) + (x - (XB - .5)) * TAN + .05
        b.cyl((x, y, zz - .1), .055, .42, R['navy'], seg=16)
        b.lathe([(.10, 0), (.105, .01), (.02, .07), (0, .072)], R['navy'], 16, m=Matrix.Translation((x, y, zz + .33)))
        b.done(coll=c)


# =====================================================================================================================
# the gutters' pipes
# =====================================================================================================================
def eave_light(c):
    """the painter lights the boards right up to the eave: a soft glow from the street, linked to the two walls' boards only"""
    for nm, walls_, x, y, z, ly, w, to in (('helper_eave', ('wall_street',), -4.55, MID, 6.08, 4.2, 10.5, (-1, 0, .28)), ('helper_eave_wing', ('wing_wall_street',), -4.75, 6.9, 6.45, 5.8, 17, (-1, 0, .28)),
                                           ('helper_sky', ('wall_back', 'wing_wall_back', 'wing_wall_near', 'wall_far'), -17.0, 9.0, 8.5, 9.0, 95, (1, 0, -.45)),
                                           ('helper_strip', ('wall_strip',), -4.9, 8.2, 5.8, .8, 7, (-.45, 1, .12)),
                                           ('helper_return', ('eaves', 'roof', 'roof_hip_return'), -4.95, 7.5, 5.9, 1.0, 1.7, (0, 1, .32)), ('helper_soffit', ('eaves',), -4.3, 11.4, 4.2, 4.2, 7, (-.35, 0, 1)),
                                           ('helper_back', ('roof_back', 'wing_roof_back'), -10.5, 21.0, 9.0, 4.0, 650, (.12, -1, -.15))):
        ld = bpy.data.lights.new(nm, 'AREA')
        ld.shape, ld.size, ld.size_y = 'RECTANGLE', ly, 5.0 if nm == 'helper_sky' else 1.6 if nm == 'helper_strip' else .5
        ld.energy, ld.color, ld.spread = w, (.30, .50, 1.0) if nm in ('helper_return', 'helper_soffit', 'helper_back', 'helper_sky') else (1.0, .66, .64), math.radians(150)
        ob = bpy.data.objects.new(nm, ld)
        c.objects.link(ob)
        ob.location = (x, y, z)
        ob.rotation_euler = Vector(to).to_track_quat('-Z', 'Z' if abs(to[0]) > 2 else 'Y').to_euler()
        ob.visible_camera = ob.visible_glossy = False
        q = bpy.data.collections.new(nm + '_on')
        for n in walls_ + (('wing_pipe',) if nm == 'helper_strip' else ()):
            q.objects.link(bpy.data.objects[n])
        ob.light_linking.receiver_collection = q


def downpipes(c):
    def pipe(b, pts, r, mat, bend=.05):
        b.tube(kit.bend_path([Vector(p) for p in pts], bend), r, mat, 14)

    def strap(b, x, y, z, r, mat, wall):
        b.lathe([(r + .001, 0), (r + .006, .002), (r + .006, .022), (r + .001, .024)], mat, 14, m=Matrix.Translation((x, y, z)))
        b.tube([(x, y, z + .012), wall], .006, mat, 6)
    b = Build('wing_pipe', 21)                                                # the brown elbow, the corner's dark pipe
    px, py = XWING + .036, YN - .100
    hx0, hx1 = -5.090, -4.995
    b.box(hx0, hx1, 9.285, 9.375, 6.885, 6.975, R['copper'], .006)
    b.prism([(hx0 + .01, 6.885), (hx1 - .002, 6.885), (hx1 - .03, 6.845), (hx0 + .03, 6.845)], .07, R['copper'], .004, m=Matrix.Translation((0, 9.365, 0)))
    pipe(b, [(hx0 + .03, 9.33, 6.905), (px, py + .01, 6.828), (px, py, 6.545)], .0165, R['copper'], .030)
    b.lathe([(.020, 0), (.025, .003), (.025, .03), (.020, .033)], R['copper'], 14, m=Matrix.Translation((px, py, 6.545)))
    pipe(b, [(px, py, 6.55), (px, py, 2.95)], .0165, R['pipe_dark'], .03)
    pipe(b, [(px, py, 2.96), (px, py, 2.52), (px, py, 0.30), (px + .06, py, .18)], .0165, R['pipe'], .03)
    for z in (6.685, 5.75, 4.80, 3.85, 2.85):
        strap(b, px, py, z, .0165, R['copper'] if z > 6.5 else R['pipe_dark'], (XWING, py, z + .012))
    b.tube([(px - .035, py - .01, 6.697), (px + .045, py - .01, 6.697)], .005, R['trim'], 6)
    b.done(coll=c)
    b = Build('pipe_far', 22)                                                 # the far corner's, its small box under the eave
    qx, qy = XW + .082, YF - .075
    b.box(-5.145, -5.052, qy, qy + .075, 6.290, 6.385, R['hopper'], .010)
    b.box(-5.152, -5.045, qy - .006, qy + .081, 6.372, 6.394, R['hopper'], .004)
    pipe(b, [(-5.10, qy + .035, 6.300), (-5.10, qy + .035, 6.262), (qx, qy, 6.165), (qx, qy, 6.08)], .034, R['hopper'], .018)
    b.lathe([(.027, 0), (.039, .003), (.039, .030), (.027, .033)], R['hopper'], 16, m=Matrix.Translation((qx, qy, 6.060)))
    pipe(b, [(qx, qy, 6.09), (qx, qy, Z1 + .1), (qx, qy, .30), (qx + .08, qy, .18)], .026, R['pipe_far'], .05)
    for z in (5.85, 5.33, 4.30, 3.20, 2.20):
        strap(b, qx, qy, z, .032, R['dark'], (XW, qy, z + .012))
    b.done(coll=c)
    bpy.data.objects['pipe_far'].visible_shadow = False                       # (the painter's boards are lit right up to it)
    for (x, y, zt, w_) in ((XB - .10, YF - .14, ZG - .07, 0), (XB - .10, YW0 + .14, ZGW - .07, 1)):
        b = Build('wing_pipe_back' if w_ else 'pipe_back', 23)
        xo = XB - .55 + .06 if not w_ else XB - .50 + .06
        b.lathe([(.034, -.14), (.036, -.12), (.056, -.085), (.056, -.04), (.060, -.03)], R['pipe'], 16, m=Matrix.Translation((xo, y, zt + .03)))
        pipe(b, [(xo, y, zt - .08), (xo, y, zt - .16), (x, y, zt - .40), (x, y, .3), (x - .07, y, .2)], .032, R['pipe'], .06)
        z = zt - .7
        while z > .5:
            strap(b, x, y, z, .032, R['pipe'], (XB, y, z + .012))
            z -= 1.0
        b.done(coll=c)


# =====================================================================================================================
# the big window and the room behind it
# =====================================================================================================================
def big_window(c):
    y0, y1, z0, z1 = WIN
    b = Build('big_window', 31)
    tr, hi, rv = R['trim'], R['bead'], R['reveal']
    x = XW
    t, o = .062, .030
    # the casing, its lit bead, as painted: a thin salmon line all round, warmer on the sill, which the room lights
    b.box(x - .01, x + o, y0 - t, y0, z0 - .0005, z1 - .0005, tr, .003)
    b.box(x - .01, x + o, y1, y1 + t, z0 - .0005, z1 - .0005, tr, .003)
    b.box(x - .01, x + o, y0 - t, y1 + t, z1, z1 + t, tr, .004)
    b.box(x - .02, x + o + .022, y0 - t - .01, y1 + t + .01, z0 - .032, z0, tr, .004)
    e = .0065
    b.box(x + o - .004, x + o + .008, y0 - t, y0 - t + 2 * e, z0 + .0075, z1 + .0255, hi, .002)
    b.box(x + o - .004, x + o + .008, y1 + .020 - e, y1 + .020 + e, z0 + .0075, z1 + .0255, hi, .002)
    b.box(x + o - .004, x + o + .008, y0 - t, y1 + .020 + e, z1 + .026, z1 + .026 + 2 * e, hi, .002)
    b.box(x + o + .004, x + o + .026, y0 - t, y1 + t, z0 - .006, z0 + .007, kit.emissive('#c98468', .85), .002)
    # the reveals, plum brown, the head's darker
    d = .125
    b.box(x - .090, x + .002, y1 - .010, y1 + .003, z0, z1, rv, .002)
    b.box(x - d, x + .002, y0 - .003, y0 + .010, z0, z1, rv, .002)
    b.box(x - d, x + .002, y0, y1, z1 - .010, z1 + .003, kit.painted_wood('#3a1e20', flakes=0, wear=.1, streaks=0), .002)
    b.box(x - d, x + .002, y0, y1, z0 - .003, z0 + .008, rv, .002)
    # the sash, near black: its frame is hardly seen, the post is
    ps = R['post']
    gx = x - .085
    for (ya, yb, za, zb) in ((y0 + .010, y0 + .030, z0, z1), (y0, y1, z0 + .006, z0 + .026), (y0, y1, z1 - .030, z1 - .008)):
        b.box(gx - .014, gx + .014, ya, yb, za, zb, ps, .003)
    yp = 11.065
    b.box(gx - .005, gx + .014, y1 - .016, y1 - .009, z0, z1, rv, .002)
    b.box(gx - .015, gx + .015, yp - .018, yp + .018, z0, z1, ps, .004)
    b.box(gx - .003, gx + .003, y0 + .02, yp - .01, z0 + .02, z1 - .02, R['glass'], 0)
    b.box(gx - .003, gx + .003, yp + .01, y1 - .012, z0 + .02, z1 - .02, R['glass'], 0)

    def pleat(u, v):                                                          # the ochre curtain, gathered behind the near pane
        k = 8.5
        return (gx - .10 - .030 * np.sin(u * k * 2 * np.pi) - .008 * np.sin(u * 31 + v * 3), y0 + .02 + u * (11.265 - y0 - .02) + .004 * np.sin(v * 5 + u * 20), z0 - .25 + v * (z1 - z0 + .28))
    b.sheet(pleat, 150, 8, R['curtain'], thick=.003)
    b.tube([(gx - .10, y0 - .15, z1 + .05), (gx - .10, y1 + .10, z1 + .05)], .010, R['walnut'], 10)
    for k in range(9):
        b.lathe([(.014, -.004), (.018, 0), (.014, .004)], R['steel'], 12, 'Y', m=Matrix.Translation((gx - .10, y0 + .04 + k * .085, z1 + .05)))
    b.done(coll=c)


def picture_mountain(w=132, h=112):
    """the framed print: a snow-capped mountain under dark clouds, an orange evening, dark trees"""
    Y, X = np.mgrid[0:h, 0:w] / np.array([h, w], float).reshape(2, 1, 1)
    r = np.random.default_rng(5)
    a = np.zeros((h, w, 3))
    t = np.clip((Y - .15) / .55, 0, 1)[..., None]
    a[:] = np.array([128, 70, 58]) * (1 - t) + np.array([176, 88, 44]) * t

    def blob(cx, cy, rx, ry, col, n=26, seed=0):
        q = np.random.default_rng(seed)
        m = np.zeros((h, w), bool)
        for _ in range(n):
            x, y, s = cx + q.normal(0, rx * .5), cy + q.normal(0, ry * .34), q.uniform(.4, 1)
            m |= ((X - x) / (rx * .34 * s)) ** 2 + ((Y - y) / (ry * .5 * s)) ** 2 < 1
        a[m] = col
    for k, (cx, cy, rx, ry, col) in enumerate(((.26, .32, .34, .13, (112, 66, 62)), (.30, .28, .26, .08, (150, 88, 62)), (.78, .30, .30, .12, (104, 58, 60)),
                                               (.5, .08, .75, .20, (54, 42, 52)), (.15, .12, .4, .18, (52, 40, 50)), (.85, .12, .4, .22, (52, 40, 50)),
                                               (.5, .17, .55, .10, (66, 48, 56)))):
        blob(cx, cy, rx, ry, col, 30, k)
    top = .36
    d_ = np.abs(X - .56)
    ridge_ = top + np.maximum(0, d_ - .040) * .95 - .22 * np.maximum(0, d_ - .22) + .22 * np.maximum(0, .22 - d_) ** 2 * -1 + .006 * np.sin(X * 23)
    ridge_ = np.maximum(ridge_, top)
    m = Y > ridge_
    a[m] = (56, 42, 54)
    a[m & (X > .58) & (Y > ridge_ + .05)] = (48, 37, 48)
    snow = m & (Y < top + .095 + .014 * np.sin(X * 60))
    a[snow] = (172, 114, 80)
    a[snow & (X > .575)] = (134, 86, 70)
    for y0, col in ((.74, (78, 48, 52)), (.80, (92, 54, 48))):                       # mist, then the fields
        a[(np.abs(Y - y0 - .01 * np.sin(X * 30)) < .018) & m] = col
    hill = Y > .80 - .16 * np.exp(-((X - .16) / .20) ** 2) + .05 * np.sin(X * 9 + .6) + .012 * np.sin(X * 70)
    a[hill] = (50, 38, 32)
    for k in range(60):                                                              # dark masses of trees, a tall one at the right
        x = r.uniform(.02, .44) if k < 30 else r.uniform(.70, .96) if k < 48 else r.uniform(.4, .75)
        top_ = .80 - .34 * np.exp(-((x - .13) / .16) ** 2) if x < .45 else .70 if x > .70 else .86
        y = r.uniform(top_ + .03, .97)
        a[((X - x) / r.uniform(.04, .085)) ** 2 + ((Y - y) / r.uniform(.035, .07)) ** 2 < 1] = [(44, 33, 31), (50, 38, 33), (40, 30, 32)][k % 3]
    for k in range(26):                                                              # (the tall one: a dark plume)
        y = .50 + k * .018
        a[((X - .86 - .012 * np.sin(k * 1.9)) / (.034 + .0028 * k)) ** 2 + ((Y - y) / .030) ** 2 < 1] = (44, 34, 34) if k % 4 else (52, 40, 36)
    path = (Y > .84) & (np.abs(X - .68 + .5 * (Y - .84)) < .02 + .30 * (Y - .84))
    a[path] = (142, 76, 48)
    return a + r.normal(0, 2.5, (h, w, 1))


def picture_pc(w=160, h=100):
    """the monitor's violet evening: a sky in bands, a glowing cloud, a far town"""
    Y, X = np.mgrid[0:h, 0:w] / np.array([h, w], float).reshape(2, 1, 1)
    a = np.zeros((h, w, 3))
    a[:] = (122, 62, 230)
    a[Y < .16] = (106, 58, 214)
    edge = .36 - .10 * np.exp(-((X - .28) / .10) ** 2) - .14 * np.exp(-((X - .12) / .16) ** 2)
    a[Y > np.round(edge * h) / h] = (206, 70, 255)
    a[Y > .74] = (214, 92, 255)
    # the town: low roofs, then stepped towers with their spires, a shade apart
    near, far = (112, 54, 224), (134, 62, 236)
    for x0, x1, ht, col in ((.00, .09, .07, near), (.09, .17, .11, near), (.17, .22, .08, near), (.22, .31, .05, near), (.31, .40, .08, near), (.40, .47, .12, near), (.47, .55, .09, near),
                            (.60, .67, .24, far), (.71, .76, .40, far), (.82, .88, .36, far), (.55, .61, .15, near), (.61, .66, .21, near), (.66, .70, .29, near), (.70, .745, .25, near),
                            (.745, .80, .37, near), (.765, .78, .46, near), (.80, .845, .30, near), (.845, .90, .34, near), (.865, .877, .41, near), (.90, .95, .22, near), (.95, 1.0, .15, near)):
        a[(X >= x0) & (X < x1) & (Y > 1 - ht)] = col
    for x0, y0 in ((.77, .70), (.77, .78), (.68, .80), (.86, .74), (.82, .82), (.63, .88)):
        a[(np.abs(X - x0) < .004) & (np.abs(Y - y0) < .006)] = (226, 160, 250)
    a[Y > .955] = (58, 30, 120)
    return a


def picture_giant(w=416, h=204):
    """the big screen's waiting still: a pale blue day over the sea, drawn in LED rows"""
    Y, X = np.mgrid[0:h, 0:w] / np.array([h, w], float).reshape(2, 1, 1)
    t = np.clip(Y / .46, 0, 1)[..., None]
    a = np.array([84, 150, 184]) * (1 - t) + np.array([150, 190, 200]) * t
    r = np.random.default_rng(8)
    for cx, cy, rx, ry, n in ((.20, .17, .30, .10, 50), (.66, .11, .36, .09, 50), (.88, .29, .24, .07, 36), (.42, .33, .30, .05, 36)):
        f = np.zeros((h, w))
        for _ in range(n):
            x, y, s = cx + r.normal(0, rx * .4), cy + r.normal(0, ry * .35), r.uniform(.5, 1.1)
            f = np.maximum(f, 1 - ((X - x) / (rx * .28 * s)) ** 2 - ((Y - y) / (ry * .62 * s)) ** 2)
        k = np.clip(f * 2.2, 0, 1)[..., None] * .75
        a = a * (1 - k) + np.array([186, 206, 208]) * k
    sea = Y > .47
    u = np.clip((Y - .47) / .25, 0, 1)[..., None]
    wave = (np.sin(X * 60 + np.sin(Y * 190) * 3) * np.sin(Y * 260) > .55)
    a = np.where(sea[..., None], np.array([44, 104, 156]) * (1 - u) + np.array([38, 92, 140]) * u, a)
    a[sea & wave] = a[sea & wave] * .7 + np.array([150, 190, 210]) * .3
    shore = Y > .735 + .012 * np.sin(X * 8)
    a[shore] = (150, 152, 128)
    lawn = Y > .775 + .012 * np.sin(X * 8)
    v = np.clip((Y - .775) / .225, 0, 1)[..., None]
    a = np.where(lawn[..., None], np.array([104, 156, 74]) * (1 - v) + np.array([84, 138, 62]) * v, a)
    for x in np.linspace(.03, .97, 24):                                             # a white rail along the shore
        a[(np.abs(X - x) < .003) & (Y > .655) & (Y < .775)] = (176, 190, 200)
    for y in (.66, .71):
        a[np.abs(Y - y) < .006] = (176, 190, 200)
    a = a * .84 + np.array([118, 128, 134]) * .16                                     # (the evening's haze on the glass)
    rows = np.arange(h) % 5
    a[rows == 0] *= .80
    a[rows == 1] *= .93
    return a


def furniture(c):
    """Kirua's room, x -9.00 .. -5.49, y 9.55 .. 13.50, floor 4.25, ceiling 6.40"""
    xi, xr, ya = XW - .13, -9.0, 9.55
    b = Build('room_shell', 41)
    n = 24
    for i in range(n):                                                        # floor boards along the room, each its tone
        x = xr + (xi - xr) * i / n
        cut = ya + b.r.uniform(.8, 3.2)
        for p, q in ((ya, cut), (cut, YR)):
            b.box(x + .0008, x + (xi - xr) / n - .0008, p + .0006, q - .0006, Z2 - .02, Z2, R['floorr'], .0015)
    b.box(xr - .1, xi + .06, ya - .06, YR + .06, ZC, ZC + .04, R['ceil'], 0)
    q = FAR['room']
    for (p0, p1, z0, z1) in ((xr, q[0], Z2, ZC), (q[1], xi + .06, Z2, ZC), (q[0], q[1], Z2, q[2]), (q[0], q[1], q[3], ZC)):
        b.box(p0, p1, YR, YR + .075, z0, z1, R['wallr'], 0)
    b.box(q[0] - .06, q[1] + .06, YR - .05, YR + .05, q[2] - .035, q[2], R['oak'], .005)
    for (p0, p1, z0, z1) in ((q[0] - .05, q[0], q[2], q[3] + .05), (q[1], q[1] + .05, q[2], q[3] + .05), (q[0], q[1], q[3], q[3] + .05)):
        b.box(p0, p1, YR - .015, YR + .02, z0, z1, R['oak'], .004)
    b.box(xr, xi + .06, ya - .05, ya, Z2, ZC, R['wallr'], 0)
    b.box(xr - .05, xr, ya, 11.95, Z2, ZC, R['wallr'], 0)
    b.box(xr - .05, xr, 12.80, YR, Z2, ZC, R['wallr'], 0)
    b.box(xr - .05, xr, 11.95, 12.80, 6.20, ZC, R['wallr'], 0)
    for (y0, y1, z0, z1) in ((ya, WIN[0], Z2, ZC), (WIN[0], YR, Z2, WIN[2]), (WIN[0], YR, WIN[3], ZC)):
        b.box(xi - .006, xi + .01, y0, y1, z0, z1, R['wallr'], 0)
    b.box(XW - .088, XW - .083, WIN[1], YR, WIN[2], WIN[3], R['wallr'], 0)
    cv = R['cove']
    for q in ((xr, xi, YR - .030, YR), (xr, xi, ya, ya + .030), (xr, xr + .030, ya, YR), (xi - .035, xi - .005, ya, YR)):
        b.box(*q, ZC - .020, ZC + .002, cv, .003)
        b.box(*q, Z2, Z2 + .075, cv, .004)
    # the door in the back wall, ajar on the landing
    b.box(xr - .05, xr + .03, 11.89, 11.95, Z2, 6.26, R['walnut'], .004)
    b.box(xr - .05, xr + .03, 12.80, 12.86, Z2, 6.26, R['walnut'], .004)
    b.box(xr - .05, xr + .03, 11.89, 12.86, 6.20, 6.26, R['walnut'], .004)
    b.box(xr - .035, xr, 11.96, 12.79, Z2 + .01, 6.19, R['oak'], .004)
    for (p, q) in ((Z2 + .12, 5.05), (5.17, 6.08)):
        b.box(xr - .002, xr + .010, 12.06, 12.69, p, q, R['walnut'], .006)
    b.lathe([(0, 0), (.022, 0), (.026, .02), (.018, .04), (0, .045)], R['steel'], 16, 'X', m=Matrix.Translation((xr, 12.71, 5.14)))
    # the round lamp by the far wall, recessed: its ring, its glowing disc, its cone of light
    lx, ly = on_depth(280, 254, 13.27)[:2]
    b.lathe([(.040, 0), (.044, 0), (.044, -.004), (.040, -.005)], R['ceil'], 32, m=Matrix.Translation((lx, ly, ZC)))
    b.lathe([(0, 0), (.041, 0)][::-1], pure_light('#ffc04a'), 32, m=Matrix.Translation((lx, ly, ZC - .006)) @ Matrix.Diagonal((1, 1, -1, 1)))
    LC = (1.0, .61, .30)
    b.light((lx, ly, ZC - .07), 5, LC, .05, 'SPOT', (0, .22, -1), 125)
    b.light((lx - .02, ly - .03, ZC - .045), 1.1, (1.0, .50, .12), .03)
    b.light((-6.9, 12.0, 4.75), 7, (1.0, .62, .34), (2.6, 2.2), 'AREA', (0, .15, 1))                 # (the floor's bounce)
    b.light((-6.5, 11.9, 5.25), 9, (1.0, .62, .33), (1.0, .9), 'AREA', (-.05, 1, -.05))              # (and the near walls', on the far one)
    b.light((-5.95, 10.95, 5.5), 17, (1.0, .72, .47), .15)                                           # (behind the curtain)
    for (x, y, w) in ((-7.5, 12.7, 120), (-7.5, 10.9, 150), (-6.15, 10.9, 60)):
        b.lathe([(.060, 0), (.078, 0), (.078, -.008), (.064, -.010)], R['cream'], 24, m=Matrix.Translation((x, y, ZC)))
        b.lathe([(0, 0), (.061, 0)][::-1], pure_light('#ffe2a0'), 24, m=Matrix.Translation((x, y, ZC - .006)) @ Matrix.Diagonal((1, 1, -1, 1)))
        b.light((x, y, ZC - .08), w, LC, .05, 'SPOT', (0, 0, -1), 92)
        b.light((x, y, ZC - .10), 2.6, (1.0, .50, .16), .04)
    b.done(coll=c)

    # ---- the far wall's print
    pic = image_mat('print_mountain', picture_mountain(), .72, .25)
    b = Build('room_print', 42)
    p0, p1 = on_depth(242, 315, YR - .03), on_depth(290, 271, YR - .03)
    f = .027
    for q in ((p0.x, p0.x + f, p0.z, p1.z), (p1.x - f, p1.x, p0.z, p1.z), (p0.x + f, p1.x - f, p0.z, p0.z + f), (p0.x + f, p1.x - f, p1.z - f, p1.z)):
        b.box(q[0], q[1], YR - .022, YR, q[2], q[3], kit.varnished_wood('#170a0c', coat=.1, rough=.6, streaks=0, splash=0, grime=0), .004)
    b.box(p0.x + f, p1.x - f, YR - .012, YR - .002, p0.z + f, p1.z - f, kit.plaster('#c87c4c', grime=.1, streaks=0, wear=0), 0)
    b.done(coll=c)
    m = f + .012
    y = YR - .0135
    quad('room_print_picture', [(p0.x + m, y, p0.z + m), (p1.x - m, y, p0.z + m), (p1.x - m, y, p1.z - m), (p0.x + m, y, p1.z - m)], pic, c)

    # ---- the desk along that wall, and what is on it
    b = Build('room_desk', 43)
    yd = 13.06
    zt, zu = on_depth(290, 350, yd).z, on_depth(290, 354, yd).z
    dx0, dx1 = -6.98, xi - .012
    wn_ = kit.varnished_wood('#33190f', coat=.1, rough=.55, streaks=0, splash=0, grime=.3)
    b.box(dx0, XW - .092, yd, YR - .004, zu, zt, R['desk'], .004)
    b.box(dx1 - .04, XW - .094, yd + .02, YR - .004, WIN[2] + .004, zu, wn_, .003)
    wn = kit.varnished_wood('#33190f', coat=.1, rough=.55, streaks=0, splash=0, grime=.3)
    for x0, x1 in ((dx1 - .46, dx1 - .03), (dx0 + .03, dx0 + .46)):
        b.box(x0, x1, yd + .035, YR - .03, Z2 + .05, zu, wn, .004)
        k = 3
        for i in range(k):
            za = Z2 + .065 + i * (zu - Z2 - .075) / k
            b.box(x0 + .012, x1 - .012, yd + .018, yd + .040, za + .005, za + (zu - Z2 - .075) / k - .005, wn, .005)
            b.tube([((x0 + x1) / 2 - .045, yd + .020, za + .13), ((x0 + x1) / 2 - .045, yd + .002, za + .13), ((x0 + x1) / 2 + .045, yd + .002, za + .13), ((x0 + x1) / 2 + .045, yd + .020, za + .13)], .004, R['steel'], 8)
    b.box(dx0 + .46, dx1 - .46, YR - .06, YR - .03, Z2 + .35, zu, wn, .003)
    # the monitor: its bezel's right edge at column 270, its top at row 319
    ym = 13.24
    a1, a0 = on_depth(270, 319, ym), on_depth(224.0, 346.6, ym)
    bz, dk = .017, R['dark']
    b.box(a0.x, a1.x, ym, ym + .030, a0.z, a1.z, dk, .005)
    for q in ((a0.x, a0.x + bz, a0.z, a1.z), (a1.x - bz, a1.x, a0.z, a1.z), (a0.x, a1.x, a1.z - bz, a1.z), (a0.x, a1.x, a0.z, a0.z + bz * 1.2)):
        b.box(q[0], q[1], ym - .010, ym + .004, q[2], q[3], dk, .003)
    xm = (a0.x + a1.x) / 2
    b.box(xm - .10, xm + .10, ym + .03, ym + .055, a0.z + .10, a1.z - .08, dk, .01)
    b.box(xm - .03, xm + .03, ym + .03, ym + .06, zt, a0.z + .12, dk, .005)
    b.box(xm - .12, xm + .12, ym - .05, ym + .12, zt, zt + .012, dk, .005)
    b.light((xm + .05, ym - .10, (a0.z + a1.z) / 2), 3.2, (.55, .20, 1.0), (.5, .28), 'AREA', (0, -1, 0))
    # the speaker, its two cones; its twin beyond the screen
    for sx in (on_depth(277.8, 340, 13.11).x, a0.x - .09):
        b.box(sx - .036, sx + .036, 13.08, 13.16, zt, on_depth(278, 338.3, 13.08).z, dk, .007)
        for dz, rr in ((.05, .024), (.11, .015)):
            b.lathe([(rr + .004, 0), (rr + .002, .004), (rr, .002), (rr * .4, -.006), (0, -.002)], R['dark'], 18, m=Matrix.Translation((sx, 13.079, zt + dz)) @ Matrix.Rotation(math.pi / 2, 4, 'X'))
    # two dark books, a pale sheet under them
    q0, q1 = on_depth(291, 348, 13.09).x, on_depth(301.5, 348, 13.09).x
    b.box(q0 - .012, q1, 13.075, 13.19, zt, zt + .004, kit.cardboard('#e0b890'), 0)
    b.box(q0 + .002, q1 - .006, 13.085, 13.19, zt + .004, zt + .014, kit.cardboard('#8a5f48'), 0)
    b.box(q0 - .002, q1 - .008, 13.08, 13.19, zt + .016, zt + .034, kit.cardboard('#3a1f20'), .002)
    b.box(q0 + .008, q1 - .002, 13.085, 13.19, zt + .035, zt + .054, kit.cardboard('#231a26'), .002)
    # the keyboard, the mouse, a mug, a desk lamp beyond the curtain: it warms the wall at the left
    b.box(xm - .21, xm + .21, 13.08, 13.20, zt, zt + .014, dk, .004)
    for r_ in range(4):
        for k in range(14):
            b.box(xm - .20 + k * .0288, xm - .176 + k * .0288, 13.087 + r_ * .027, 13.110 + r_ * .027, zt + .014, zt + .020, R['grey'], .0015)
    b.lathe([(0, 0), (.026, 0), (.030, .012), (.018, .026), (0, .030)], dk, 16, m=Matrix.Translation((xm + .27, 13.13, zt)) @ Matrix.Diagonal((.75, 1.2, 1, 1)))
    lx = a0.x - .26
    b.lathe([(0, 0), (.065, 0), (.065, .012), (.012, .02), (0, .02)], dk, 20, m=Matrix.Translation((lx, 13.36, zt)))
    b.tube([(lx, 13.36, zt), (lx, 13.38, zt + .24), (lx + .05, 13.28, zt + .40)], .007, dk, 8)
    b.lathe([(.055, -.05), (.060, -.05), (.030, .03), (.012, .045), (0, .045)], dk, 20, m=Matrix.Translation((lx + .06, 13.26, zt + .40)))
    b.light((lx + .08, 13.27, zt + .33), 26, (1.0, .52, .20), .04)
    b.light((a1.x - .55, 13.20, zt + .10), 1.3, (1.0, .50, .16), .10)                             # (the bounce of the desk's top)
    b.done(coll=c)
    s0, s1 = bz + .0005, bz * 1.2
    yq = ym - .0005
    quad('screen_kirua_pc', [(a0.x + s0, yq - .001, a0.z + s1), (a1.x - s0, yq - .001, a0.z + s1), (a1.x - s0, yq - .001, a1.z - s0), (a0.x + s0, yq - .001, a1.z - s0)],
         image_mat('screen_kirua_pc', picture_pc(), 1.06, pure=True), c)

    # ---- the rest of the room
    b = Build('room_chair', 44)
    cx, cy = -6.42, 12.55
    for k in range(5):
        an = math.radians(72 * k + 10)
        b.tube([(cx, cy, Z2 + .10), (cx + .26 * math.cos(an), cy + .26 * math.sin(an), Z2 + .055)], [.018, .012], dk, 8)
        b.lathe([(0, -.014), (.026, -.014), (.028, 0), (.026, .014), (0, .014)], dk, 12, 'X', m=Matrix.Translation((cx + .26 * math.cos(an), cy + .26 * math.sin(an), Z2 + .028)))
    b.cyl((cx, cy, Z2 + .08), .022, .30, R['steel'])
    fb = kit.fabric('#3a4a66', streaks=0)
    b.box(cx - .23, cx + .23, cy - .22, cy + .22, Z2 + .38, Z2 + .46, fb, .035)
    wid = lambda v: .215 - .035 * np.abs(v - .45) ** 2 * 4
    b.sheet(lambda u, v: (cx + (u - .5) * 2 * wid(v), cy - .30 + .055 * (2 * u - 1) ** 2 + .035 * np.sin(v * 3.0) + .0025 * np.cos(v * 34) * (np.abs(u - .5) < .42), Z2 + .55 + v * .50 - .03 * (2 * u - 1) ** 2 * (v > .5)), 30, 60, kit.fabric('#2c3a52', streaks=0, vary=.08, thin=0), .024)
    b.tube([(cx + sx * .215, cy - .245, Z2 + .58 + q * .42) for sx, q in ((-1, 0), (-1, .5), (-1, .95))], .010, dk, 8)
    b.tube([(cx + sx * .215, cy - .245, Z2 + .58 + q * .42) for sx, q in ((1, 0), (1, .5), (1, .95))], .010, dk, 8)
    b.tube([(cx, cy - .15, Z2 + .38), (cx, cy - .31, Z2 + .44), (cx, cy - .31, Z2 + .72)], .016, dk, 8)
    for s in (-1, 1):
        b.tube([(cx + s * .22, cy + .02, Z2 + .40), (cx + s * .28, cy + .02, Z2 + .46), (cx + s * .28, cy + .02, Z2 + .62)], .012, dk, 8)
        b.box(cx + s * .28 - .025, cx + s * .28 + .025, cy - .10, cy + .14, Z2 + .62, Z2 + .645, dk, .01)
    b.done(coll=c)

    b = Build('room_bed', 45)                                                 # along the near wall
    x0, x1, y0, y1 = -8.75, -6.75, ya + .03, ya + 1.06
    b.box(x0, x1, y0, y1, Z2 + .10, Z2 + .28, R['oak'], .01)
    b.box(x0 - .04, x0 + .02, y0, y1, Z2, Z2 + .78, R['oak'], .012)
    b.box(x1 - .02, x1 + .03, y0, y1, Z2, Z2 + .46, R['oak'], .012)
    b.box(x0 + .03, x1 - .03, y0 + .02, y1 - .02, Z2 + .28, Z2 + .44, R['white'], .04)
    nz = np.random.default_rng(4).uniform(0, 6.28, 8)

    def duvet(u, v):
        x, y = x0 + .62 + u * (x1 - x0 - .60), y0 + .0 + v * (y1 - y0 + .07)
        e = np.clip((v - .90) / .10, 0, 1)
        z = Z2 + .50 + .022 * np.sin(u * 9 + nz[0] + 2 * np.sin(v * 4 + nz[1])) + .016 * np.sin(v * 13 + u * 5 + nz[2]) + .010 * np.sin(u * 27 + v * 9) + .014 * np.abs(np.sin(u * 7.5 + v * 11 + 2 * np.sin(v * 3))) + .008 * np.sin(u * 41 - v * 23 + np.sin(u * 9) * 3)
        return x, y, z - e ** 1.5 * .24
    b.sheet(duvet, 90, 60, kit.fabric('#5a72a8', streaks=0, thin=0), .035)
    b.sheet(lambda u, v: (x0 + .58 + u * .22, y0 + v * (y1 - y0 + .05), Z2 + .535 + .02 * np.sin(u * 3.14) + .010 * np.sin(v * 15) - np.clip((v - .9) / .1, 0, 1) ** 1.5 * .2), 8, 30, kit.fabric('#d8cfc0', streaks=0, thin=0), .03)
    b.box(x0 + .08, x0 + .50, y0 + .16, y1 - .16, Z2 + .45, Z2 + .58, kit.fabric('#e4dccb', streaks=0, thin=0), .055)
    b.done(coll=c)

    b = Build('room_shelf', 46)                                               # a bookcase against the back wall, full
    r = b.r
    x0, y0, y1, hh = xr + .035, 10.72, 11.78, 1.82
    b.box(x0, x0 + .30, y0, y0 + .025, Z2, Z2 + hh, R['oak'], .003)
    b.box(x0, x0 + .30, y1 - .025, y1, Z2, Z2 + hh, R['oak'], .003)
    b.box(x0, x0 + .012, y0, y1, Z2, Z2 + hh, R['oak'], 0)
    cols = ('#a63a34', '#d8a24a', '#3c5a78', '#e0d4bc', '#4a6a50', '#2a2c38', '#8a4a6a', '#c86a3a', '#6a8aa0', '#b8a888')
    for k in range(6):
        z = Z2 + .05 + k * (hh - .07) / 5
        b.box(x0, x0 + .30, y0 + .02, y1 - .02, z - .02, z, R['oak'], .003)
        if k == 5:
            break
        y = y0 + .03
        while y < y1 - .07:
            if r.random() < .10:
                y += r.uniform(.05, .12)
                continue
            if r.random() < .09:
                s = r.uniform(.05, .08)
                b.lathe([(0, 0), (s * .6, 0), (s * .8, s), (s * .4, s * 1.7), (0, s * 1.8)], kit.ceramic(r.choice(cols)), 14, m=Matrix.Translation((x0 + .17, y + s, z)))
                y += 2 * s + .02
                continue
            col, hb = r.choice(cols), r.uniform(.17, .26)
            tb, bd, bc = r.uniform(.15, .75), r.uniform(.03, .16), r.choice(('#e8dcc0', '#d8a24a', '#2a2c38', '#e8dcc0'))
            for _ in range(r.randint(2, 7)):
                w = r.uniform(.016, .034)
                if y + w > y1 - .03:
                    break
                h_ = hb + r.uniform(-.022, .014)
                last = _ and r.random() < .16 and y + w + .05 < y1 - .03
                a_ = Matrix.Translation((0, y, z)) @ (Matrix.Rotation(math.radians(11), 4, 'X') if last else Matrix())
                d_ = x0 + .225 + r.uniform(-.035, .025)
                b.box(x0 + .05, d_, 0, w - .001, 0, h_, kit.cardboard(col), .0025, m=a_)
                b.box(x0 + .052, d_ - .004, .002, w - .003, h_ - .002, h_ + .0005, kit.cardboard('#d8cdb4'), 0, m=a_)
                if r.random() < .75:
                    b.box(d_, d_ + .0008, .003, w - .004, h_ * tb, h_ * (tb + bd), kit.cardboard(bc), 0, m=a_)
                if last:
                    y += .045
                y += w
    for y, s in ((10.85, .22), (11.3, .17)):
        b.box(x0 + .03, x0 + .28, y, y + .34, Z2 + hh - .0, Z2 + hh + s, kit.cardboard('#a9825a' if s > .2 else '#7a8a98'), .004)
    b.done(coll=c)

    b = Build('room_wardrobe', 47)
    x0, y0, y1, hh = xr + .035, 12.90, 13.47, 2.00
    b.box(x0, x0 + .56, y0, y1, Z2 + .04, Z2 + hh, wn, .006)
    for p, q in ((y0 + .012, (y0 + y1) / 2 - .003), ((y0 + y1) / 2 + .003, y1 - .012)):
        b.box(x0 + .56, x0 + .582, p, q, Z2 + .07, Z2 + hh - .03, R['oak'], .004)
        b.box(x0 + .582, x0 + .588, p + .05, q - .05, Z2 + .14, Z2 + hh - .10, wn, .004)
        e = q - .03 if p < (y0 + y1) / 2 - .1 else p + .03
        b.cyl((x0 + .600, e, Z2 + .95), .006, .16, R['steel'], seg=10)
    b.box(x0 + .05, x0 + .50, y0 + .05, y1 - .05, Z2 + hh, Z2 + hh + .20, kit.cardboard('#9a7650'), .006)
    b.done(coll=c)

    b = Build('room_rug', 48)
    cx, cy = -7.35, 11.70
    for k, (rr, col) in enumerate(((.86, '#26324e'), (.80, '#c47a3c'), (.72, '#26324e'), (.52, '#7a2e34'), (.30, '#c47a3c'), (.22, '#26324e'))):
        b.cyl((cx, cy, Z2 + .001), rr, .008 + k * .0008, kit.fabric(col, streaks=0, thin=0), seg=64)
    # by the bed: a low table, a lamp, a can, a game pad; on the floor a satchel, a skateboard against the wall, a yo-yo
    b.box(-6.62, -6.24, ya + .10, ya + .50, Z2 + .40, Z2 + .43, R['oak'], .006)
    for s in (-1, 1):
        for t in (-1, 1):
            b.cyl((-6.43 + s * .15, ya + .30 + t * .16, Z2), .012, .40, R['oak'], seg=10)
    b.lathe([(0, 0), (.05, 0), (.055, .01), (.02, .03), (.015, .14), (0, .14)], kit.ceramic('#3c5a78'), 20, m=Matrix.Translation((-6.45, ya + .30, Z2 + .43)))
    b.lathe([(.085, 0), (.055, .15)], kit.washi('#ffb060', .9, (.0, 1.0)), 24, m=Matrix.Translation((-6.45, ya + .30, Z2 + .55)))
    b.light((-6.45, ya + .30, Z2 + .63), 3.0, (1.0, .6, .28), .03)
    b.box(-6.02, -5.99, ya + .02, ya + .24, Z2 + .02, Z2 + .84, kit.varnished_wood('#b0433a', streaks=0), .012, m=Matrix.Translation((0, 0, 0)))
    for z in (.16, .68):
        for s in (-1, 1):
            b.cyl((-5.985, ya + .13 + s * .07, Z2 + z), .026, .03, R['cream'], seg=16, axis='X')
    b.box(-8.20, -7.80, ya + 1.14, ya + 1.30, Z2, Z2 + .30, kit.fabric('#5a4a34', streaks=0, thin=0), .05)
    b.cyl((-7.0, 12.05, Z2 + .012), .03, .035, kit.plastic('#5a8ad0'), seg=20)
    b.done(coll=c)

    b = Build('room_things', 49)
    r = b.r
    # on the door a jacket on its hook; a basket, a pile of comics and a cushion on the floor, a fern by the window, a ball
    b.tube([(xr + .01, 12.50, 5.90), (xr + .06, 12.50, 5.88), (xr + .07, 12.50, 5.93)], .006, R['steel'], 8)
    jk = kit.fabric('#33507a', streaks=0, thin=0)
    b.sheet(lambda u, v: (xr + .045 + .06 * np.sin(u * 3.14) * (.5 + .5 * v) + .020 * np.maximum(0, np.sin(u * 15 + 1.5 * np.sin(v * 4))) * (.25 + v) + .012 * np.sin(v * 11 - u * 6) * np.abs(u - .5) + .016 * np.sin(u * 21 + v * 3) * (.3 + v) + .008 * np.sin(u * 37 + v * 6) + .007 * np.sin(v * 17 + u * 9), 12.50 + (u - .5) * (.16 + .30 * np.minimum(1, v * 3.2)), 5.90 - v * (.78 + .03 * np.sin(u * 8)) - .10 * np.abs(u - .5) * (v < .5)), 64, 30, jk, .012)
    b.sheet(lambda u, v: (xr + .085 + .018 * np.sin(u * 3.14), 12.50 + (u - .5) * .20, 5.915 - .050 * v - .05 * np.abs(u - .5) * 2 * v), 16, 5, jk, .014)             # its collar, its zip, its pockets
    b.tube([(xr + .112, 12.50, 5.84), (xr + .116, 12.505, 5.50), (xr + .108, 12.50, 5.16)], .0045, R['steel'], 6)
    for s in (-1, 1):
        b.box(xr + .100, xr + .112, 12.50 + s * .10 - .055, 12.50 + s * .10 + .055, 5.30, 5.315, kit.fabric('#22385a', streaks=0, thin=0), .002)
    for s in (-1, 1):
        b.tube(kit.smooth_path([Vector(p_) for p_ in ((xr + .06, 12.50 + s * .15, 5.74), (xr + .09, 12.50 + s * .235, 5.58), (xr + .115, 12.50 + s * .262, 5.38), (xr + .10, 12.50 + s * .250, 5.17))], 6), [.052 + .006 * math.sin(q * 1.7) - .0007 * q for q in range(len(kit.smooth_path([Vector((0, 0, 0))] * 4, 6)))], jk, 16)
        b.tube([(xr + .10, 12.50 + s * .250, 5.19), (xr + .10, 12.50 + s * .249, 5.15)], .044, kit.fabric('#22385a', streaks=0, thin=0), 16)
    b.lathe([(0, 0), (.10, 0), (.13, .28), (.124, .28), (.095, .012), (0, .012)], kit.painted_metal('#3a4048', wear=.2), 24, m=Matrix.Translation((-7.05, 13.20, Z2)))
    for k in range(5):
        b.lathe([(0, -.03), (.022, -.018), (.030, .0), (.020, .020), (0, .028)], kit.cardboard('#e4dcc8'), 7, m=Matrix.Translation((-7.05 + r.uniform(-.05, .05), 13.20 + r.uniform(-.05, .05), Z2 + .24 + r.uniform(0, .05))) @ Matrix.Rotation(r.uniform(0, 3), 4, 'X'))
    for px, py, n in ((-8.28, 12.25, 9), (-8.02, 12.42, 5)):
        for k in range(n):
            a = Matrix.Translation((px + r.uniform(-.012, .012), py + r.uniform(-.012, .012), Z2 + k * .021)) @ Matrix.Rotation(r.uniform(-.25, .25), 4, 'Z')
            b.box(-.065, .065, -.095, .095, 0, .019, kit.cardboard(r.choice(cols)), .002, m=a)
            b.box(-.0655, .060, -.0935, .0935, .0025, .0165, kit.cardboard('#e0d4bc'), 0, m=a)
    a = Matrix.Translation((-7.72, 12.05, Z2 + .012)) @ Matrix.Rotation(.5, 4, 'Z')                 # one left open on the rug
    for s in (-1, 1):
        b.sheet(lambda u, v: (s * u * .14, (v - .5) * .20, .004 + .022 * np.sin(np.minimum(1, u * 1.3) * 2.6)), 8, 2, kit.cardboard('#e6dcc6'), .004, m=a)
    cu_ = kit.fabric('#a8503c', streaks=0, thin=0)
    b.lathe([(0, 0), (.20, .004), (.262, .035), (.270, .065), (.255, .100), (.19, .128), (.09, .122), (.02, .100), (0, .098)], cu_, 48, m=Matrix.Translation((-8.05, 11.35, Z2 + .012)), rib=lambda t, z: 1 + .022 * abs(math.sin(t * 4)))
    b.lathe([(0, 0), (.016, 0), (.014, .008), (0, .010)], kit.fabric('#d8a24a', streaks=0, thin=0), 14, m=Matrix.Translation((-8.05, 11.35, Z2 + .110)))
    b.lathe([(0, 0), (.09, 0), (.12, .20), (.128, .20), (.128, .23), (.11, .23), (.105, .19), (0, .19)], kit.ceramic('#8a4a38'), 24, m=Matrix.Translation((-8.22, 13.24, Z2)))
    lf = kit.leaf('#4a7a3c')
    for k in range(26):
        an, L, up = r.uniform(0, 6.28), r.uniform(.22, .42), r.uniform(.25, .60)
        ca, sa = math.cos(an), math.sin(an)
        if sa > .55:
            sa, L = sa * .4, L * .8
        b.sheet(lambda u, v: (-8.22 + ca * v * L - sa * (u - .5) * .07 * np.sin(np.clip(v * 1.05, 0, 1) * 3.0), 13.24 + sa * v * L + ca * (u - .5) * .07 * np.sin(np.clip(v * 1.05, 0, 1) * 3.0), Z2 + .20 + up * v - .30 * v ** 2.4), 4, 10, lf)
    bm = Matrix.Translation((-6.72, 11.15, Z2 + .11)) @ Matrix.Rotation(.6, 4, 'X') @ Matrix.Rotation(.5, 4, 'Y')
    b.lathe([(.11 * math.sin(t), -.11 * math.cos(t)) for t in np.linspace(0, math.pi, 24)], kit.rubber('#a85428', bump=.6), 40, m=bm)
    for fn in (lambda t: (math.cos(t), math.sin(t), 0), lambda t: (math.cos(t), 0, math.sin(t)), lambda t: (.62 + .12 * math.cos(2 * t), .78 * math.cos(t), .70 * math.sin(t)), lambda t: (-.62 - .12 * math.cos(2 * t), .78 * math.cos(t), .70 * math.sin(t))):
        b.tube([Vector(fn(t)).normalized() * .1095 for t in np.linspace(0, 2 * math.pi, 48, endpoint=False)], .0022, kit.rubber('#1c1210'), 6, closed=True, m=bm)
    # a board of photographs and notes between the window and the print, out of the street's sight; a wall clock over the door
    b.box(-6.98, -6.66, YR - .016, YR, 5.30, 5.86, kit.cardboard('#a9825a'), .003)
    for q in ((-7.0, -6.98, 5.28, 5.88), (-6.66, -6.64, 5.28, 5.88), (-6.98, -6.66, 5.28, 5.30), (-6.98, -6.66, 5.86, 5.88)):
        b.box(q[0], q[1], YR - .022, YR, q[2], q[3], R['walnut'], .003)
    for x, z, w, h, col in ((-6.95, 5.68, .11, .14, '#6a8aa0'), (-6.81, 5.70, .12, .10, '#e0d4bc'), (-6.94, 5.50, .13, .09, '#d8a24a'), (-6.78, 5.52, .09, .13, '#a8584c'), (-6.93, 5.34, .10, .12, '#dcd2bc'), (-6.80, 5.35, .11, .11, '#6a8a5a')):
        a = Matrix.Translation((x + w / 2, YR - .018, z + h / 2)) @ Matrix.Rotation(r.uniform(-.09, .09), 4, 'Y')
        b.box(-w / 2, w / 2, -.0015, 0, -h / 2, h / 2, kit.cardboard(col), 0, m=a)
        b.lathe([(0, 0), (.006, 0), (.005, .007), (0, .008)], kit.plastic('#c8302a'), 10, m=a @ Matrix.Translation((0, -.0015, h / 2 - .012)) @ Matrix.Rotation(math.pi / 2, 4, 'X'))
    b.done(coll=c)

    # posters over the bed (our own drawings), a clock, a shelf with trophies
    def poster_(k, w=60, h=84):
        Y, X = np.mgrid[0:h, 0:w] / np.array([h, w], float).reshape(2, 1, 1)
        a = np.zeros((h, w, 3))
        if k == 0:                                                            # a bolt on midnight blue
            a[:] = (34, 42, 78)
            a[(X - .5) ** 2 + ((Y - .45) * 1.35) ** 2 < .13] = (230, 190, 90)
            bolt = ((np.abs(X - .56 + .55 * (Y - .25)) < .09) & (Y > .2) & (Y < .5)) | ((np.abs(X - .60 + .55 * (Y - .48)) < .09) & (Y > .44) & (Y < .74))
            a[bolt] = (240, 240, 250)
            a[(Y > .86) & (Y < .91) & (X > .15) & (X < .85)] = (230, 190, 90)
        elif k == 1:                                                          # a red sun over waves
            a[:] = (226, 208, 176)
            a[(X - .5) ** 2 + ((Y - .36) * 1.4) ** 2 < .07] = (190, 54, 46)
            for i in range(6):
                a[(Y > .56 + i * .075 + .025 * np.sin(X * 16 + i * 1.7)) & (Y < .60 + i * .075 + .025 * np.sin(X * 16 + i * 1.7))] = (52, 84, 120)
        else:                                                                 # a whale among stars
            a[:] = (70, 40, 84)
            a[((X - .48) / .30) ** 2 + ((Y - .5) / .10) ** 2 < 1] = (196, 160, 210)
            a[(X > .74) & (X < .92) & (np.abs(Y - .42) < (X - .74) * .5)] = (196, 160, 210)
            q = np.random.default_rng(2)
            for _ in range(40):
                a[int(q.integers(2, h - 2)), int(q.integers(2, w - 2))] = (250, 230, 200)
        return a
    yy = ya + .004
    for k, (x, z, w, h) in enumerate(((-8.15, 5.28, .46, .64), (-7.55, 5.40, .42, .59), (-7.02, 5.25, .46, .64))):
        quad('room_poster_%d' % k, [(x + w / 2, yy, z), (x - w / 2, yy, z), (x - w / 2, yy, z + h), (x + w / 2, yy, z + h)], image_mat('poster_%d' % k, poster_(k), .25, .6, True), c)


def small_rooms(c):
    """what one sees through the other windows: a landing with the balcony, a kitchen, a bedroom, a bath, the stairs"""
    def shell(b, x0, x1, y0, y1, z0, z1, wall, floor, ceil, skip):
        """skip: the sides which are the house's own walls: they get an inner lining with no hole drawn: left open"""
        b.box(x0, x1, y0, y1, z0 - .03, z0, floor, 0)
        b.box(x0, x1, y0, y1, z1, z1 + .03, ceil, 0)
        for s, q in (('-x', (x0 - .03, x0, y0, y1)), ('+x', (x1, x1 + .03, y0, y1)), ('-y', (x0, x1, y0 - .03, y0)), ('+y', (x0, x1, y1, y1 + .03))):
            if s not in skip:
                b.box(*q, z0, z1, wall, 0)
    def pendant(b, x, y, z, ztop, w, col='#e8b070', warm=(1, .62, .30)):
        b.cyl((x, y, z + .14), .004, ztop - z - .14, R['dark'], seg=6)
        b.lathe([(.16, 0), (.165, .004), (.05, .12), (.02, .15), (0, .15)], kit.enamel(col), 24, m=Matrix.Translation((x, y, z)))
        b.lathe([(0, -.02), (.03, .0), (.035, .03), (.02, .07)], kit.emissive('#ffe0a0', 2.0), 14, m=Matrix.Translation((x, y, z)))
        b.light((x, y, z - .05), w, warm, .05)
    sh = [0]

    def books(b, x0, x1, y, z, dep, n=14, tall=.22, axis=0):
        r, u = b.r, x0
        while u < x1 - .03:
            w, h = r.uniform(.018, .04), tall * r.uniform(.7, 1)
            m = kit.cardboard(r.choice(('#a63a34', '#d8a24a', '#3c5a78', '#e0d4bc', '#4a6a50', '#8a4a6a', '#c86a3a')))
            if axis == 0:
                b.box(u, u + w - .002, y - dep, y, z, z + h, m, .002)
            else:
                b.box(y - dep, y, u, u + w - .002, z, z + h, m, .002)
            u += w if r.random() > .1 else .09
    xo = XB + .12
    lining = R['cream']
    # ---- the landing behind the balcony: tatami, a low table, a paper lamp, a scroll, a chest
    b = Build('landing_room', 51)
    x0, x1, y0, y1 = xo, -9.06, 9.55, 13.50
    shell(b, x0, x1, y0, y1, Z2, ZC, kit.plaster('#c49a5e', streaks=0, splash=0), R['oak'], R['ceil'], ('-x',))
    for i in range(2):
        for j in range(4):
            xa, ya = x0 + .02 + i * .83, y0 + .02 + j * .98
            b.box(xa, xa + .82, ya, ya + .97, Z2, Z2 + .012, kit.fabric('#9a9a62' if (i + j) % 2 else '#a8a46c', streaks=0, thin=0), .002)
            for q in (xa, xa + .79):
                b.box(q, q + .03, ya, ya + .97, Z2 + .012, Z2 + .0135, kit.fabric('#28402e', streaks=0, thin=0), 0)
    b.box(-10.15, -9.45, 10.9, 11.9, Z2 + .32, Z2 + .36, R['walnut'], .008)
    for p in ((-10.1, 10.95), (-9.5, 10.95), (-10.1, 11.85), (-9.5, 11.85)):
        b.box(p[0] - .025, p[0] + .025, p[1] - .025, p[1] + .025, Z2 + .01, Z2 + .32, R['walnut'], .004)
    b.lathe([(0, 0), (.05, 0), (.075, .07), (.07, .07), (.045, .01), (0, .01)], kit.ceramic('#4a6a80'), 20, m=Matrix.Translation((-9.7, 11.2, Z2 + .36)))
    b.lathe([(0, 0), (.035, 0), (.035, .09), (.030, .09), (.030, .01), (0, .01)], kit.ceramic('#d8cdb6'), 18, m=Matrix.Translation((-9.85, 11.6, Z2 + .36)))
    for p in ((-10.42, 11.4), (-9.28, 11.2)):
        b.box(p[0] - .2, p[0] + .2, p[1] - .2, p[1] + .2, Z2 + .012, Z2 + .075, kit.fabric('#7a2e34', streaks=0, thin=0), .03)
    b.box(-9.50, -9.07, 12.35, 13.35, Z2, Z2 + .95, R['walnut'], .006)
    for k in range(4):
        b.box(-9.515, -9.50, 12.37, 13.33, Z2 + .05 + k * .225, Z2 + .26 + k * .225, R['oak'], .005)
        for yy in (12.6, 13.1):
            b.cyl((-9.53, yy, Z2 + .155 + k * .225), .012, .015, R['steel'], seg=10, axis='X')
    b.lathe([(0, 0), (.05, 0), (.08, .10), (.03, .20), (.035, .24), (0, .24)], kit.ceramic('#7a3a34'), 20, m=Matrix.Translation((-9.28, 12.6, Z2 + .95)))
    b.box(-9.10, -9.07, 10.05, 10.45, Z2 + .75, Z2 + 1.85, kit.cardboard('#e8dcc0'), .002)
    b.box(-9.105, -9.10, 10.11, 10.39, Z2 + .95, Z2 + 1.65, kit.cardboard('#8a8a90'), 0)
    b.lathe([(0, 0), (.19, .03), (.24, .15), (.24, .22), (.19, .34), (0, .37)], kit.washi('#ffc878', 1.25, (.0, 1.0)), 24, m=Matrix.Translation((-9.95, 11.5, 5.72)))
    b.cyl((-9.95, 11.5, 6.09), .004, .31, R['dark'], seg=6)
    b.light((-9.95, 11.5, 5.66), 60, (1.0, .66, .34), .12)
    b.done(coll=c)
    # ---- the kitchen under it
    b = Build('kitchen', 52)
    x1, y0, y1, z0, z1 = -8.6, 9.55, 13.50, Z1 + .03, 4.16
    shell(b, xo, x1, y0, y1, z0, z1, kit.plaster('#d8b888', streaks=0, splash=0), R['oak'], R['cream'], ('-x', '+y'))
    b.box(xo, x1, y1, y1 + .03, z0, 2.95, lining, 0)
    b.box(xo + .05, -10.15, 11.30, 13.35, z0, z0 + .42, R['oak'], .006)                            # the worktop under the window
    b.box(xo + .02, -10.13, 11.28, 13.37, z0 + .42, z0 + .455, R['steel'], .004)
    b.lathe([(0, 0), (.11, 0), (.12, .11), (.115, .11), (.105, .01), (0, .01)], kit.enamel('#b0453a'), 22, m=Matrix.Translation((-10.45, 12.75, z0 + .455)))
    b.lathe([(0, 0), (.03, 0), (.03, .16), (.012, .21), (.012, .25), (0, .25)], kit.bottle and kit.ceramic('#3a5a3a'), 14, m=Matrix.Translation((-10.5, 12.1, z0 + .455)))
    b.lathe([(0, 0), (.035, 0), (.035, .12), (0, .13)], kit.ceramic('#e0c890'), 14, m=Matrix.Translation((-10.42, 12.25, z0 + .455)))
    b.box(x1 - .62, x1 - .02, 9.62, 10.30, z0, z0 + 1.60, kit.painted_metal('#b9c4bc', wear=.1, streaks=0, splash=0), .03)
    b.box(x1 - .64, x1 - .62, 9.64, 10.28, z0 + .98, z0 + .99, R['dark'], 0)
    for z in (3.15, 3.55):
        b.box(x1 - .28, x1 - .01, 10.8, 13.1, z, z + .022, R['walnut'], .003)
        y = 10.9
        while y < 13.0:
            k = b.r.random()
            col = b.r.choice(('#c8503a', '#e0c890', '#4a6a80', '#7a8a50', '#e8dcc8'))
            s = b.r.uniform(.04, .06)
            b.lathe([(0, 0), (s, 0), (s, s * 2.4), (s * .7, s * 2.6), (s * .7, s * 3), (0, s * 3)] if k < .6 else [(0, 0), (s * .5, 0), (s * 1.5, s * 1.2), (s * 1.4, s * 1.2), (0, s * .3)],
                    kit.ceramic(col), 16, m=Matrix.Translation((x1 - .15, y, z + .022)))
            y += b.r.uniform(.14, .22)
    b.box(-9.75, -9.15, 11.5, 12.5, z0 + .66, z0 + .69, R['oak'], .008)
    for p in ((-9.7, 11.55), (-9.2, 11.55), (-9.7, 12.45), (-9.2, 12.45)):
        b.box(p[0] - .02, p[0] + .02, p[1] - .02, p[1] + .02, z0, z0 + .66, R['oak'], .004)
    pendant(b, -9.45, 12.0, 3.72, z1, 80, '#8a3a30')
    b.done(coll=c)
    # ---- the wing's bedroom, at the near corner: a bookcase, a bed, a lamp
    b = Build('wing_bedroom', 53)
    b.light((-8.85, YW0 + .30, 6.25), 9, (1.0, .66, .34), .10)
    x0, x1, y0, y1, z0, z1 = xo, -7.75, YW0 + .12, 7.2, 5.02, 6.95
    shell(b, x0, x1, y0, y1, z0, z1, kit.plaster('#b98a68', streaks=0, splash=0), R['oak'], R['ceil'], ('-x', '-y'))
    b.box(-7.98, -7.76, 4.3, 6.6, z0, z0 + 1.7, R['walnut'], .005)
    for k in range(4):
        z = z0 + .10 + k * .40
        b.box(-8.02, -7.98, 4.3, 6.6, z - .015, z, R['oak'], .003)
        b.box(-8.02, -7.98, 4.3, 6.6, z + .36, z + .385, R['oak'], .003)
        books(b, 4.36, 6.5, -7.97, z, .10, tall=.30, axis=1)
    b.box(x0 + .25, x0 + 2.15, 6.15, 7.1, z0, z0 + .34, R['oak'], .01)
    b.box(x0 + .27, x0 + 2.13, 6.17, 7.08, z0 + .34, z0 + .50, kit.fabric('#a8503c', streaks=0, thin=0), .05)
    b.box(x0 + .32, x0 + .72, 6.35, 6.95, z0 + .48, z0 + .60, kit.fabric('#e4dccb', streaks=0, thin=0), .05)
    b.lathe([(0, 0), (.15, .02), (.20, .12), (.20, .17), (.15, .26), (0, .28)], kit.washi('#ffb868', 1.2, (.0, 1.0)), 24, m=Matrix.Translation((-9.3, 5.4, 6.45)))
    b.cyl((-9.3, 5.4, 6.72), .004, .23, R['dark'], seg=6)
    b.light((-9.3, 5.4, 6.38), 90, (1.0, .62, .30), .12)
    b.done(coll=c)
    # ---- the stairs and the lit room over the street, whose lattice the painting shows
    b = Build('wing_stairs', 54)
    x0, x1, y0, y1, z0, z1 = -7.68, XWING - .13, YW0 + .12, 9.2, 5.02, 6.95
    shell(b, x0, x1, y0, y1, z0, z1, kit.plaster('#c08a50', streaks=0, splash=0), R['oak'], R['ceil'], ('-y', '+x'))
    for q in ((y0, LAT[0], z0, z1), (LAT[1], y1, z0, z1), (LAT[0], LAT[1], z0, LAT[2]), (LAT[0], LAT[1], LAT[3], z1)):       # (the street's side, open at the lattice)
        b.box(x1, x1 + .03, *q, kit.plaster('#c08a50', streaks=0, splash=0), 0)
    for k in range(7):
        b.box(-7.1, -6.2, 6.65 + k * .24, 6.91 + k * .24, z0 + k * .19, z0 + .03 + k * .19, R['walnut'], .004)
    b.light((-6.7, 4.7, 6.55), 30, (1.0, .62, .30), .10)
    for x_ in (-7.08, -6.22):
        b.add([(x_ + dx, y, z) for dx in (-.018, .018) for y, z in ((6.62, z0), (6.95, z0), (8.37, z0 + 1.10), (8.37, z0 + 1.34))], [[3, 2, 1, 0], [4, 5, 6, 7], [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]], R['walnut'])
    b.tube([(-6.22, 6.75, z0 + .80), (-6.22, 8.33, z0 + 1.78)], .020, R['walnut'], 10)
    for k in range(7):
        b.cyl((-6.22, 6.78 + k * .24, z0 + k * .19), .011, .84 - k * .0055, R['walnut'], seg=8)
    b.cyl((-7.50, 8.00, 6.87), .005, .08, R['dark'], seg=8)                                       # its bulb
    b.lathe([(0, -.045), (.022, -.036), (.030, -.012), (.022, .016), (.014, .030), (0, .032)], kit.emissive('#ffe0a0', 2.0), 18, m=Matrix.Translation((-7.50, 8.00, 6.845)))
    b.lathe([(.075, 0), (.085, .004), (.085, .26), (.075, .264)], kit.washi('#ffb868', 1.1, (.0, 1.0)), 24, m=Matrix.Translation((-6.62, 8.12, z0 + .03)))        # a paper lamp on the floor, under the flight
    for z in (.0, .285):
        b.cyl((-6.62, 8.12, z0 + z), .092, .016, R['walnut'], seg=24)
    b.light((-6.50, 8.12, z0 + .36), 15, (1.0, .55, .29), .08)
    b.box(-7.66, -7.28, 5.25, 6.20, z0, z0 + .78, R['walnut'], .008)                              # a chest against the wall, a vase, a print over it
    for q in range(3):
        b.box(-7.285, -7.268, 5.28, 6.17, z0 + .05 + q * .24, z0 + .27 + q * .24, R['oak'], .005)
        b.cyl((-7.268, 5.725, z0 + .16 + q * .24), .014, .018, R['steel'], seg=12, axis='X')
    b.lathe([(0, 0), (.05, 0), (.085, .10), (.04, .22), (.045, .25), (0, .25)], kit.ceramic('#4a6a80'), 22, m=Matrix.Translation((-7.47, 5.50, z0 + .78)))
    b.lathe([(0, 0), (.04, 0), (.06, .05), (.055, .05), (0, .012)], kit.ceramic('#d8cdb6'), 18, m=Matrix.Translation((-7.44, 5.95, z0 + .78)))
    b.box(-7.675, -7.655, 5.42, 6.02, z0 + 1.12, z0 + 1.54, R['cove'], .004)
    b.box(-7.656, -7.650, 5.46, 5.98, z0 + 1.16, z0 + 1.50, kit.cardboard('#c8a878'), 0)
    b.light((-7.50, 8.00, 6.78), LATTICE_W, (1.0, .55, .29), .09)                       # (it lights the stairs, and the paper from behind)
    b.done(coll=c)
    # ---- downstairs in the wing: the hall behind the back door, the bath, a store
    b = Build('wing_low', 55)
    x0, x1, z0, z1 = xo, -8.2, ZW1 + .03, 4.90
    shell(b, x0, x1, YW0 + .12, 5.75, z0, z1, kit.plaster('#c8a878', streaks=0, splash=0), R['oak'], R['cream'], ('-x', '-y'))
    shell(b, x0, x1, 5.85, 7.35, z0, z1, kit.ceramic('#9ab0b0'), kit.ceramic('#7a8a90'), R['cream'], ('-x',))
    shell(b, x0, x1, 7.45, 9.2, z0, z1, kit.plaster('#c8a070', streaks=0, splash=0), R['oak'], R['cream'], ('-x',))
    b.light((-9.6, 6.6, 4.6), 26, (1.0, .74, .48), .10)
    b.light((-9.6, 8.4, 4.6), 30, (1.0, .64, .32), .10)
    for k, y in enumerate((4.35, 4.85, 5.3)):
        b.box(-8.75, -8.25, y - .2, y + .22, z0, z0 + .5 + .22 * k, kit.cardboard('#a37a52'), .006)
    b.box(x1 - .05, x1 - .01, 7.7, 9.0, z0 + 1.5, z0 + 1.53, R['walnut'], .003)
    for k, col in enumerate(('#3c4a66', '#7a3a34', '#8a7a50')):
        b.box(x1 - .14, x1 - .04, 7.85 + k * .36, 8.15 + k * .36, z0 + .75, z0 + 1.48, kit.fabric(col, streaks=0, thin=0), .04)
    shell(b, -8.05, XWING - .13, YW0 + .12, 6.4, z0, z1, kit.plaster('#a88a70', streaks=0, splash=0), R['oak'], R['cream'], ('-y',))
    books(b, -7.3, -6.2, 6.38, z0 + .9, .2, tall=.28)
    b.box(-7.4, -6.1, 6.18, 6.40, z0 + .87, z0 + .90, R['oak'], .003)
    b.light((-6.8, 5.2, 4.55), 24, (1.0, .66, .36), .10)
    b.done(coll=c)


# =====================================================================================================================
# the big screen
# =====================================================================================================================
def big_screen(c):
    b = Build('screen_casing', 61)
    y0, y1, z0, z1, x = SCR['y0'], SCR['y1'], SCR['z0'], SCR['z1'], SCR['x']
    f = SCR['face']
    m, hi, dk = R['casing'], R['casing_hi'], R['dark']
    b.box(XW + .008, x - .012, y0, y1, z0, z1, m, .006)
    # the bezel, mitred by its four rails, a paler arris all round, the glass sunk in it
    for q in ((y0, y1, f[3], z1), (y0, y1, z0, f[2]), (y0, f[0], f[2], f[3]), (f[1], y1, f[2], f[3])):
        b.box(x - .016, x + .002, *q, m, .004)
    e = .005
    for q in ((y0, y1, z1 - e, z1 + .001), (y0 - .001, y0 + e, z0, z1), (y0, y1, z0 - .001, z0 + e), (y1 - e, y1 + .001, z0, z1)):
        b.box(x - .004, x + .004, *q, hi, .0015)
    for q in ((f[0] - .006, f[1] + .006, f[3], f[3] + .006), (f[0] - .006, f[0], f[2], f[3]), (f[0] - .006, f[1] + .006, f[2] - .006, f[2]), (f[1], f[1] + .006, f[2], f[3])):
        b.box(x - .004, x + .003, *q, dk, .001)
    # the near side: two rows of louvres, screws; top: a drip cap, lifting eyes; brackets on the wall (its supply goes in behind)
    for k in range(9):
        for za in (z0 + .16, z1 - .44):
            b.box(XW + .032, x - .022, y0 - .0045, y0 + .002, za + k * .032, za + .006 + k * .032, m, .001)
            b.box(XW + .032, x - .022, y1 - .002, y1 + .0045, za + k * .032, za + .011 + k * .032, dk, .001)
    b.box(XW + .02, x + .006, y0 - .006, y1 + .006, z1, z1 + .006, m, .002)
    for y in (y0 + .35, (y0 + y1) / 2, y1 - .35):
        b.box(XW + .01, XW + .05, y - .03, y + .03, z1 - .02, z1 + .022, m, .004)
        b.cyl((XW + .052, y, z1 + .012), .009, .006, hi, seg=8, axis='X')
    for y in np.linspace(y0 + .05, y1 - .05, 9):
        for z in (z0 + .024, z1 - .030):
            b.lathe([(.006, 0), (.005, .002), (0, .003)], hi, 8, m=Matrix.Translation((x + .002, y, z)) @ Matrix.Rotation(math.pi / 2, 4, 'Y'))
    b.light((x + .35, (y0 + y1) / 2, (z0 + z1) / 2), 1.6, (.55, .78, 1.0), (1.1, 2.3), 'AREA', (1, 0, -.15))
    b.done(coll=c)
    xs = x - .010
    quad('screen_giant', [(xs, f[1], f[2]), (xs, f[0], f[2]), (xs, f[0], f[3]), (xs, f[1], f[3])][::1], image_mat('screen_giant', picture_giant(), .82, 0, True), c)


# =====================================================================================================================
# windows, doors, and what hangs on the sides and the back
# =====================================================================================================================
def cased(c, name, w, h, at, face, curtain=None, cols=2, rows=1, glass=None, shutters=False, grille=False, box=False, hood=True):
    fr = kit.painted_wood('#6e4a58', wear=.3, flakes=.1)
    o = kit.window(w, h, cols, rows, frame=fr, curtain=curtain, glass_mat=glass or kit.glass(dirt=.15), hood=hood, at=at, face=face, coll=c, name=name, room=.04)
    b = Build(name + '_casing', len(name))
    b.M = place(at, face)
    m = R['trim'] if not name.startswith('wing') and 'far' not in name else kit.painted_wood('#6a3640', wear=.3, flakes=.1, streaks=.4) if 'far' in name else kit.painted_wood('#a8564c', wear=.3, flakes=.08, streaks=.3)
    for q in ((-w / 2 - .075, -w / 2 + .004, -.0035, h - .0045), (w / 2 - .004, w / 2 + .075, -.0035, h - .0045), (-w / 2 - .075, w / 2 + .075, h - .004, h + .075)):
        b.box(q[0], q[1], -.052, .05, q[2], q[3], m, .005)
    b.box(-w / 2 - .10, w / 2 + .10, -.095, .05, -.062, -.004, m, .006)
    if shutters:
        sm = kit.painted_wood('#4c6488', wear=.5, flakes=.35, streaks=.5)
        for s in (-1, 1):
            m_ = Matrix.Translation((s * (w / 2 + .075), -.055, 0)) @ Matrix.Rotation(math.radians(-7 * s), 4, 'Z')
            sw = w / 2 - .01
            a, e = (0, sw) if s > 0 else (-sw, 0)
            for q in ((a, a + .055, 0, h), (e - .055, e, 0, h), (a, e, 0, .07), (a, e, h - .07, h), (a, e, h * .48, h * .48 + .05)):
                b.box(q[0], q[1], -.030, 0, q[2], q[3], sm, .003, m=m_)
            z = .085
            while z < h - .09:
                if not (h * .47 < z < h * .55):
                    b.box(a + .05, e - .05, -.024, -.006, z, z + .020, sm, .002, m=m_ @ Matrix.Translation((0, 0, z)) @ Matrix.Rotation(math.radians(28), 4, 'X') @ Matrix.Translation((0, 0, -z)))
                z += .034
    if grille:
        b.box(-w / 2 - .02, w / 2 + .02, -.11, -.095, .05, .075, R['rail'], .003)
        b.box(-w / 2 - .02, w / 2 + .02, -.11, -.095, h - .075, h - .05, R['rail'], .003)
        n = round(w / .09)
        for k in range(n + 1):
            b.cyl((-w / 2 + k * w / n, -.1025, .02), .006, h - .04, R['rail'], seg=8)
        for s in (-1, 1):
            for z in (.062, h - .062):
                b.box(s * (w / 2 + .012) - .006, s * (w / 2 + .012) + .006, -.10, -.02, z - .01, z + .01, R['rail'], .002)
    if box:
        b.box(-w / 2, w / 2, -.30, -.10, -.06, .12, kit.aged_boards('#5a4034'), .006)
        for q in range(7):
            ux = -w / 2 + .12 + q * (w - .24) / 6
            for k in range(9):
                an = b.r.uniform(0, 6.28)
                L = b.r.uniform(.10, .22)
                p = (ux + b.r.uniform(-.04, .04), -.20 + b.r.uniform(-.04, .04), .12)
                tip = (p[0] + math.cos(an) * L * .5, p[1] + math.sin(an) * L * .5, .12 + L)
                b.tube([p, tip], [.003, .002], kit.leaf('#3a5a34'), 5)
                b.lathe([(0, -.006), (.018, 0), (.02, .008), (.008, .014), (0, .012)] if k % 3 else [(0, 0), (.03, .01), (.026, .02), (0, .012)], kit.leaf(('#c84a4a', '#e0a04a', '#4a6a3a')[k % 3]), 8, m=Matrix.Translation(tip))
    b.done(coll=c)
    return o


def fittings(c):
    W_ = lambda q: (q[1] - q[0], q[3] - q[2], (q[0] + q[1]) / 2, q[2])
    # ---- windows
    def back(k, **kw):
        w, h, y, z = W_(BACK[k])
        return cased(c, kw.pop('name', 'window_' + k), w, h, (XB, y, z), '-X', **kw)
    back('kitchen', rows=1, curtain='#d8b070', grille=True)
    back('pantry', cols=1, glass=R['frost'], hood=False)
    back('bath', cols=2, glass=R['frost'], name='wing_window_bath', grille=True)
    back('stair', curtain='#8a9a90', name='wing_window_store')
    back('bed', rows=2, curtain='#c87a4a', name='wing_window_bed', box=True)
    back('closet', curtain='#6a5a80', name='wing_window_closet', shutters=True)
    for k, kw in (('room', dict(rows=2, curtain='#f0dcb0', shutters=True)), ('kitchen', dict(rows=1, curtain='#f0dcb0', grille=True))):
        w, h, x, z = W_(FAR[k])
        cased(c, 'window_far_' + k, w, h, (x, YF, z), '+Y', **kw)
    for k, kw in (('bed', dict(rows=2, curtain='#c87a4a', box=True)), ('stair', dict(rows=3, cols=1, curtain=None)), ('low', dict(curtain='#8a9a90', shutters=True)), ('low2', dict(curtain='#c8a070', grille=True))):
        w, h, x, z = W_(NEAR[k])
        cased(c, 'wing_window_near_' + k, w, h, (x, YW0, z), '-Y', **kw)
    # ---- the wing's lit lattice on the street, under its slate header; at its left a closed red shutter, a dark post
    b = Build('wing_lattice', 71)
    X = XWING
    y0, y1, z0, z1 = LAT
    hx = R['slate']
    b.prism([(7.53, 6.185), (8.585, 6.185), (8.585, 6.315), (7.53, 6.315)], .055, hx, .006, m=Matrix(((0, -1, 0, X + .012), (1, 0, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1))))
    b.box(X + .01, X + .095, 7.52, 8.595, 6.298, 6.322, hx, .004)
    dw = kit.varnished_wood('#1c1216', coat=.1, rough=.6)
    b.box(X - .10, X + .035, y0 - .03, y0 + .01, z0 - .03, z1 + .02, dw, .004)
    b.box(X - .10, X + .035, y1 - .01, y1 + .03, z0 - .03, z1 + .02, dw, .004)
    b.box(X - .10, X + .060, y0 - .05, y1 + .05, z0 - .05, z0 - .01, dw, .004)
    yp = 7.795
    for k in range(5):
        za = z0 + k * (z1 - z0) / 5
        b.box(X - .035, X - .012, y0, yp - .02, za + .002, za + (z1 - z0) / 5 - .002, kit.painted_wood('#d86a72', flakes=.05), .004)
    b.box(X - .05, X + .030, yp - .02, yp + .016, z0, z1, dw, .004)
    b.box(X - .060, X - .036, y0 - .01, yp, z0 - .01, z1 + .01, dw, 0)                            # (the shutter's back: no light between its boards)
    for y in np.arange(yp + .04, y1 - .02, .026):
        b.box(X - .020, X - .004, y - .0035, y + .0035, z0, z1, kit.varnished_wood('#c08a72', coat=0), .002)
    for z in np.arange(z0 + .145, z1 - .02, .145):
        b.box(X - .026, X - .016, yp, y1, z - .006, z + .006, kit.varnished_wood('#c08a72', coat=0), .002)
    b.box(X - .035, X + .012, 8.335, 8.360, z0, z1, dw, .003)
    b.sheet(lambda u, v: (X - .034 + 0 * u, yp + u * (y1 - yp), z0 + v * (z1 - z0)), 1, 1, shoji_paper('#fdeedd'))
    b.done(coll=c)
    # ---- the balcony: its sliding doors, its deck on brackets, its rail, the washing, the air conditioner
    w, h, y, z = W_(BACK['balcony'])
    cased(c, 'balcony_doors', w, h, (XB, y, z), '-X', curtain='#d8b070', rows=2, hood=False)
    kit.balcony(2.75, .95, .98, metal=R['rail'], at=(XB, 11.45, Z2 - .02), face='-X', coll=c, name='balcony')
    b = Build('balcony_things', 72)
    for yy in (10.25, 11.45, 12.65):
        b.tube([(XB - .01, yy, Z2 - .38), (XB - .62, yy, Z2 - .15)], .020, R['rail'], 10)
        b.box(XB - .02, XB, yy - .045, yy + .045, Z2 - .44, Z2 - .15, R['rail'], .005)
    px, pz = XB - .62, Z2 + 1.72
    for yy in (10.2, 12.7):
        b.tube([(XB - .02, yy, pz + .12), (px, yy, pz)], .010, R['steel'], 8)
        b.lathe([(.018, -.006), (.024, 0), (.018, .006)], R['steel'], 14, 'Y', m=Matrix.Translation((px, yy, pz)))
    b.cyl((px, 10.08, pz), .014, 2.74, kit.bare_metal('#a8b0b8'), seg=12, axis='Y')
    r = b.r

    def hang(y, w_, h_, col, kind):
        ph = r.uniform(0, 6)
        f1, f2, f3 = r.uniform(5, 8), r.uniform(13, 18), r.uniform(25, 33)
        sway = lambda u, v: (.030 * np.cos(u * 4 * np.pi) * np.exp(-v * 2.2) * (v > .03) + .018 * np.sin((u - .5) * 20 * (1 - .5 * v)) * np.exp(-((v - .3) / .35) ** 2) + .034 * np.maximum(0, np.sin(u * f2 * .9 + ph)) ** 2 * (.3 + .7 * v) + .050 * np.sin(u * f1 + ph + v * 1.7) * v + .026 * np.sin(u * f2 + ph * 2 + .9 * np.sin(v * 2.4)) * (.35 + .65 * v) + .010 * np.sin(u * f3 + v * 2.2 + ph)
                             + .006 * np.sin(v * 19 + u * 11 + ph))
        hem = lambda u, v: v * h_ * (1 + .030 * np.sin(u * 4.1 + ph) + .016 * np.sin(u * 11 + ph)) + .030 * np.sin(np.pi * np.clip((u - .15) / .7, 0, 1)) * (1 - .5 * v)
        if kind == 'shirt':
            sec = lambda u, v: (px + sway(u, v), y + (u - .5) * w_ * (.80 + .20 * np.minimum(1, v * 5) + .07 * v - .05 * np.sin(v * 3.1)), pz - .05 - hem(u, v) - .16 * np.abs(u - .5) * np.maximum(0, 1 - v * 4))
            b.sheet(sec, 54, 26, kit.fabric(col, streaks=0), .003)
            cl = kit.fabric(col, streaks=0)
            for s in (-1, 1):                                                 # sleeves with their volume, a cuff; the collar
                P_ = [Vector((.05 * math.sin(q * 2.2 + ph), s * (w_ * .41 + .085 * math.sin(q * 1.7) - .015 * q * q), -.080 - q * .27)) for q in np.linspace(0, 1, 9)]
                M_ = Matrix.Translation((px, y, pz)) @ Matrix.Diagonal((.42, 1, 1, 1))
                b.tube(P_, [.070 - .016 * q + .009 * math.sin(q * 15 + ph) for q in np.linspace(0, 1, 9)], cl, 18, m=M_)
                b.tube([P_[-1] - Vector((0, s * .004, -.012)), P_[-1] + Vector((0, s * .003, -.008))], .069, cl, 18, m=M_)
                b.sheet(lambda u, v: (px - .020 - .014 * np.sin(v * 3.1), y + s * (.012 + u * .075), pz - .028 - u * .012 - v * (.055 - .02 * u)), 6, 6, cl, .004)
            b.tube([(px - .026, y, pz - .07), (px - .030, y, pz - .30)], .003, kit.plastic('#d8d0c0'), 6)
            b.tube([(px, y - w_ * .42, pz - .08), (px, y, pz - .03), (px, y + w_ * .42, pz - .08)], .004, R['dark'], 6)
            b.tube([(px, y, pz - .03), (px, y, pz + .02)], .003, R['steel'], 6)
        elif kind == 'trousers':
            for s in (-1, 1):
                b.sheet(lambda u, v: (px + .012 * s + .030 * np.sin(v * 3.4 + s * 1.4) * v + .022 * np.sin(u * 9 + v * 2 + s) * (.4 + .6 * v) + .008 * np.sin(v * 23 + u * 8), y + s * (.008 + u * w_ * (.48 - .07 * v)) + .012 * np.sin(v * 5 + s), pz - .04 - v * h_ * (1 + .02 * s) - .012 * np.sin(u * 5)), 20, 30, kit.fabric(col, streaks=0), .004)
            b.sheet(lambda u, v: (px + .010 * np.sin(u * 9) + .006 * np.sin(v * 9), y + (u - .5) * w_ * (1.02 - .04 * v), pz - .03 - v * .20), 20, 6, kit.fabric(col, streaks=0), .016)
            b.sheet(lambda u, v: (px + .010 * np.sin(u * 9), y + (u - .5) * w_ * 1.04, pz - .026 - v * .035), 20, 1, kit.fabric('#2a3148', streaks=0), .020)
            for s in (-1, 1):
                b.sheet(lambda u, v: (px - .014, y + s * (.045 + u * .075), pz - .08 - v * .07 - .012 * u), 4, 4, kit.fabric('#2a3148', streaks=0), .004)
        else:
            b.sheet(lambda u, v: (px + .016 * np.cos(np.clip(v, 0, .08) * 39) + sway(u, v), y + (u - .5) * w_ * (1 - .05 * np.sin(v * 3)), pz + .016 - hem(u, v)), 60, 24, kit.fabric(col, streaks=0), .003)
            if kind == 'stripe':
                for q in (.72, .80):
                    b.sheet(lambda u, v: (px - .0035 + .016 * math.cos(3.1) + sway(u, q + v * .03), y + (u - .5) * w_ * (1 - .05 * np.sin((q + v * .03) * 3)), pz + .016 - hem(u, q + v * .03)), 60, 1, kit.fabric('#3c5a78', streaks=0), .003)
        for s in (-.35, .35):
            if kind != 'shirt':
                b.box(px - .012, px + .012, y + s * w_ - .006, y + s * w_ + .006, pz - .045, pz + .025, kit.plastic(r.choice(('#4a8ad0', '#d86a5a', '#e0c050'))), .003)
    hang(10.42, .34, .66, '#e8e2d6', 'towel')
    hang(10.86, .44, .62, '#5a80a8', 'shirt')
    hang(11.40, .44, .80, '#dcd2c0', 'stripe')
    hang(11.86, .30, .78, '#3a4460', 'trousers')
    hang(12.34, .42, .60, '#c8624e', 'shirt')
    b.done(coll=c)
    kit.potted_plant(.55, .12, at=(XB - .72, 10.28, Z2), face='-X', coll=c, name='balcony_plant', flowers='#d05a6a')
    kit.potted_plant(.75, .13, kind='tall', at=(XB - .70, 12.60, Z2), face='-X', coll=c, seed=3, name='balcony_plant2')

    # ---- the stairs to the back door: steel, with its landing, its rail; the lamp, the awning, the meter, the letter box
    b = Build('wing_back_stairs', 73)
    rl, dz = R['rail'], ZW1 - .02
    xa, xb_ = XB - 1.02, XB - .06
    yt, n, run_ = 7.55, 15, .245
    rise = dz / n
    for k in range(n - 1):
        yk, zk = yt - (k + 1) * run_, dz - (k + 1) * rise
        b.box(xa + .04, xb_ - .04, yk, yk + run_ + .02, zk - .012, zk, kit.galvanised('#6a7078', streaks=.4), .002)
        b.box(xa + .04, xb_ - .04, yk - .004, yk + .008, zk - .040, zk + .004, kit.galvanised('#6a7078', streaks=.4), .002)
        for q in np.linspace(xa + .10, xb_ - .10, 9):
            b.box(q - .012, q + .012, yk + .05, yk + run_ - .03, zk, zk + .0022, R['steel'], 0)
    yb0 = yt - n * run_
    for x in (xa + .02, xb_ - .02):
        d = Vector((0, yt - yb0, dz)).normalized()
        L = math.hypot(yt - yb0, dz)
        M_ = Matrix.Translation((x, yb0, 0)) @ Matrix.Rotation(math.atan2(dz, yt - yb0), 4, 'X')
        b.box(-.008, .008, 0, L, -.11, .07, rl, .002, m=M_)
    b.box(xa, xb_ + .03, yt, 9.20, dz - .06, dz, kit.galvanised('#6a7078', streaks=.4), .004)
    for x in (xa + .03, xb_ - .03):
        for y_ in (yt + .06, 9.14):
            b.box(x - .028, x + .028, y_ - .028, y_ + .028, 0, dz - .06, rl, .004)
            b.box(x - .08, x + .08, y_ - .08, y_ + .08, 0, .012, rl, .002)
    b.tube([(xa + .03, yt + .06, .5), (xa + .03, 9.14, dz - .3)], .010, rl, 8)
    b.tube([(xa + .03, 9.14, .5), (xa + .03, yt + .06, dz - .3)], .010, rl, 8)
    hr = .92
    b.tube(kit.bend_path([Vector(p) for p in ((xa + .02, yb0 - .02, .05 + hr), (xa + .02, yt, dz + hr), (xa + .02, 9.17, dz + hr), (xb_, 9.17, dz + hr))], .05), .019, rl, 12)
    b.tube([(xa + .02, yb0 - .02, .05 + hr * .5), (xa + .02, yt, dz + hr * .5), (xa + .02, 9.17, dz + hr * .5), (xb_, 9.17, dz + hr * .5)], .011, rl, 8)
    for k in range(0, n + 1, 2):
        yk, zk = yt - k * run_, dz - k * rise
        b.cyl((xa + .02, yk, zk), .011, hr + .02, rl, seg=10)
    for yk in np.arange(yt + .12, 9.2, .115):
        b.cyl((xa + .02, float(yk), dz), .007, hr, rl, seg=8)
    for xk in np.arange(xa + .14, xb_, .115):
        b.cyl((float(xk), 9.17, dz), .007, hr, rl, seg=8)
    # a door mat, boots, an umbrella by the door, a broom
    b.box(XB - .50, XB - .10, 8.05, 8.70, dz, dz + .014, kit.fabric('#6a4a34', streaks=0, thin=0), .004)
    for s in (0, .11):
        b.lathe([(0, 0), (.042, 0), (.044, .04), (.036, .09), (.044, .26), (.040, .26), (0, .10)], kit.rubber('#8a3430'), 16, m=Matrix.Translation((XB - .16, 7.72 + s, dz)))
        b.box(XB - .27, XB - .16, 7.72 + s - .038, 7.72 + s + .038, dz, dz + .065, kit.rubber('#8a3430'), .03)
    b.tube([(XB - .10, 8.98, dz + .02), (XB - .045, 8.98, dz + .84)], [.030, .012], kit.fabric('#2c4a6a', streaks=0), 10)
    b.tube([(XB - .045, 8.98, dz + .84), (XB - .035, 8.98, dz + .92), (XB - .07, 8.98, dz + .96), (XB - .10, 8.98, dz + .92)], .007, R['oak'], 8)
    b.done(coll=c)
    w, h, y, z = W_(BACK['door'])
    kit.wooden_door(w, h, mat='#31506a', style='half', lit=None, at=(XB, y, z), face='-X', coll=c, name='wing_back_door')
    kit.awning(1.35, .75, .22, '#7a3a3c', stripes='#c8b090', at=(XB - .03, y, z + h + .36), valance=.10, face='-X', coll=c, name='wing_back_awning')
    kit.wall_lamp('cone', watts=20, at=(XB - .026, 7.62, 4.62), face='-X', coll=c, name='wing_back_lamp')
    kit.wall_lamp('bell', watts=24, at=(XB - .026, 12.62, 5.95), face='-X', coll=c, name='balcony_lamp')
    kit.wall_lamp('bell', watts=20, at=(XB - .026, 5.75, 4.86), face='-X', coll=c, name='wing_back_lamp2')
    kit.wall_lamp('bell', watts=16, at=(XB - .026, 6.90, 6.72), face='-X', coll=c, name='wing_back_lamp3')
    kit.wall_lamp('cone', watts=40, at=(XB - .02, 12.20, 2.52), face='-X', coll=c, name='yard_lamp')
    kit.electric_meter(at=(XB - .026, 9.16, 3.70), conduit=.75, face='-X', coll=c, name='wing_meter')
    # ---- the air conditioner between the floors, the water heater, the gas bottles on the ground, the hood, the conduits
    kit.ac_unit(at=(XB - .026, 9.60, 4.62), face='-X', coll=c, name='ac')
    b = Build('back_things', 74)
    wp = kit.painted_metal('#b8b4aa', wear=.2, streaks=.5, rough=.5)
    X = XB - .026
    b.box(X - .20, X - .01, 10.62, 11.06, 2.88, 3.58, wp, .012)                                    # the water heater
    b.box(X - .206, X - .20, 10.66, 11.02, 3.00, 3.44, wp, .003)
    for k in range(7):
        b.box(X - .209, X - .204, 10.70, 10.98, 3.46 + k * .014, 3.466 + k * .014, R['dark'], 0)
    b.lathe([(.040, 0), (.040, .10), (.055, .11), (.055, .14), (0, .14)], R['steel'], 18, m=Matrix.Translation((X - .12, 10.84, 3.58)))
    cu = kit.bare_metal('#b0684a', rough=.4)
    for yy, m_ in ((10.70, cu), (10.79, cu), (10.95, R['steel'])):
        b.tube(kit.bend_path([Vector(p) for p in ((X - .10, yy, 2.90), (X - .10, yy, 2.66), (X - .03, yy, 2.62), (X - .03, yy, .2))], .03), .011, m_, 10)
    for k in range(2):                                                                            # the gas bottles, chained
        q = (XB - .32, 12.86 + k * .40, 0)
        b.lathe([(0, .02), (.165, .02), (.175, .05), (.175, .98), (.15, 1.10), (.06, 1.16), (.06, 1.20), (0, 1.20)], kit.painted_metal('#a8a49c', wear=.4, streaks=.5), 26, m=Matrix.Translation(q))
        b.lathe([(.085, 1.15), (.088, 1.15), (.088, 1.30), (.085, 1.30)], R['steel'], 20, m=Matrix.Translation(q))
        b.cyl((q[0], q[1], 1.19), .018, .07, cu, seg=12)
        b.tube([(q[0], q[1], 1.24), (q[0] + .12, q[1], 1.34), (XB - .05, 13.06, 1.50)], .008, kit.rubber('#8a4a30'), 8)
    b.box(XB - .10, XB - .01, 13.00, 13.13, 1.46, 1.60, R['grey'], .01)
    b.tube([(XB - .05, 13.06, 1.58), (XB - .05, 13.06, 2.60), (XB - .05, 11.2, 2.60), (XB - .05, 10.95, 2.60)], .010, R['steel'], 8)
    b.tube([(XB - .50, 12.62, .80), (XB - .50, 13.48, .80)], .005, R['steel'], 6)
    for yy in (12.62, 13.48):
        b.tube([(XB - .50, yy, .80), (XB, yy, .80)], .005, R['steel'], 6)
    b.box(XB - .55, XB - .05, 12.58, 13.52, 0, .03, kit.concrete('#77757a'), .006)
    b.lathe([(.07, 0), (.075, .01), (.075, .10), (0, .10)], R['steel'], 20, 'X', m=Matrix.Translation((X - .09, 13.38, 3.98)))     # the cooker's outlet
    b.tube([(X - .012, 9.48, 3.35), (X - .012, 9.48, 6.3), (X - .012, 9.48, 6.34)], .011, R['grey'], 8)
    for z in (3.6, 4.5, 5.4, 6.2):
        b.box(X - .020, X + .005, 9.463, 9.497, z, z + .016, R['steel'], .002)
    b.done(coll=c)
    kit.vent(.24, .24, at=(X, 11.35, 3.42), face='-X', coll=c, name='vent_kitchen', kind='hood')
    kit.vent(.20, .20, at=(X, 6.58, 4.62), face='-X', coll=c, name='wing_vent_bath')
    # ---- the sides: on the near one the wing's air conditioner and its pipe; on the far one a vent, a lamp
    kit.ac_unit(at=(-10.20, YW0 - .026, 3.62), face='-Y', coll=c, name='wing_ac')
    b = Build('wing_side_things', 75)
    Y = YW0 - .030
    b.tube(kit.bend_path([Vector(p) for p in ((-9.78, Y - .10, 3.80), (-9.70, Y - .10, 3.80), (-9.70, Y - .025, 3.90), (-9.70, Y - .025, 4.74), (-9.70, Y + .06, 4.74))], .04), .024, kit.plastic('#b8b0a4', streaks=.4), 12)
    for z in (4.1, 4.5):
        b.box(-9.735, -9.665, Y - .055, Y + .01, z, z + .022, R['steel'], .003)
    b.tube([(-6.0, Y - .016, ZW1), (-6.0, Y - .016, 6.95)], .013, R['grey'], 8)
    for z in (3.3, 4.4, 5.5, 6.6):
        b.box(-6.02, -5.98, Y - .032, Y + .01, z, z + .018, R['steel'], .002)
    b.box(-6.09, -5.91, Y - .085, Y, 4.55, 4.82, R['grey'], .01)
    b.done(coll=c)
    kit.vent(.34, .30, at=(-8.20, YW0 - .026, 7.15), face='-Y', coll=c, name='wing_vent_gable')
    kit.wall_lamp('bell', watts=46, at=(-8.45, YF + .026, 4.05), face='+Y', coll=c, name='far_lamp')
    b = Build('window_lights', 76)
    b.light((-7.65, YF - .22, 5.75), 24, (1.0, .66, .34), .10)
    b.light((-9.45, YF - .30, 3.70), 26, (1.0, .66, .34), .10)
    b.box(-7.66, -7.64, YF - .225, YF - .223, 5.90, 5.902, R['cove'], 0)
    b.done(coll=c)
    kit.vent(.34, .30, at=(-8.05, YF + .026, 6.95), face='+Y', coll=c, name='vent_gable')
    kit.vent(.20, .20, at=(-6.55, YF + .026, 3.55), face='+Y', coll=c, name='vent_far', kind='hood')


# =====================================================================================================================
def build(coll=None):
    c = coll
    if c is None:
        c = bpy.data.collections.new(PART)
        bpy.context.scene.collection.children.link(c)
    mats()
    walls(c)
    roofs(c)
    downpipes(c)
    eave_light(c)
    big_window(c)
    furniture(c)
    small_rooms(c)
    big_screen(c)
    fittings(c)
    for o in c.all_objects:
        if o.type == 'LIGHT' and o.name.startswith('window_lights'):
            o.visible_glossy = False
    for o in c.all_objects:                                                   # (one sees the lamps, not the points that light for them)
        if o.type == 'LIGHT':
            o.visible_camera = False
    return c


def stand_in():
    """only for the proofs, not of the part: the two ground floors which other scripts make, as plain dark volumes, and a yard"""
    c = bpy.data.collections.new('stand_in')
    bpy.context.scene.collection.children.link(c)
    dk = kit.painted_wood('#1c2434', wear=.1, flakes=0)
    for (x0, x1, y0, y1, zt) in ((-10.86, -5.46, YN + .02, YF - .03, Z1 - .10), (-10.86, -5.66, YW0 + .05, YN, ZW1 - .10)):
        w, d = x1 - x0, y1 - y0
        for at, ww, f in (((x1, (y0 + y1) / 2, .1), d, '+X'), ((x0, (y0 + y1) / 2, .1), d, '-X'), (((x0 + x1) / 2, y0, .1), w, '-Y'), (((x0 + x1) / 2, y1, .1), w, '+Y')):
            kit.boards_wall(ww, zt - .1, mat=dk, at=at, face=f, coll=c, board=.18)
    for k in (0, 1):
        kit.shoji_door(1.9, 2.1, at=(-5.64, 5.3 + k * 2.1, .35), face='+X', coll=c)
    kit.window(1.9, 1.9, 2, 1, curtain='#c87a40', at=(-5.44, 10.5, .35), face='+X', coll=c)
    g = Build('ground', 1)
    g.sheet(lambda u, v: (-8 + (u - .5) * 120, 9 + (v - .5) * 120, 0 * u), 1, 1, kit.asphalt(wet=.25, puddles=0, fade=(-8, 9, 10, 40)), edge=False)
    g.done(coll=c)
    return c


SHOTS = {                                                                     # name: eye, target, lens, size
    'close': ((1.9, 6.6, 3.3), (-5.9, 10.9, 4.75), 38, (1360, 1000)),
    'room': ((-5.62, 10.02, 5.72), (-7.9, 13.2, 5.02), 19, (1280, 860)),
    'window': ((-1.6, 9.2, 5.3), (-6.2, 12.3, 5.35), 50, (1280, 900)),
    'roof': ((1.2, 3.2, 10.6), (-6.4, 9.9, 6.9), 42, (1280, 860)),
    'back': ((-19.2, 2.6, 6.0), (-10.4, 9.2, 4.1), 38, (1360, 900)),
    'yard': ((-16.4, 14.6, 5.2), (-10.8, 9.9, 4.5), 40, (1280, 860)),
    'corner': ((-1.9, 6.4, 7.5), (-5.0, 9.35, 6.6), 50, (1100, 800)),
    'joint': ((-3.2, 6.9, 7.7), (-5.02, 9.2, 6.64), 120, (900, 700)),
    'lattice': ((-3.1, 6.9, 5.35), (-5.47, 8.02, 5.75), 50, (1000, 800)),
    'nearside': ((-5.9, 1.2, 5.6), (-6.75, 4.6, 5.75), 50, (800, 800)),
    'far': ((-1.0, 22.5, 5.0), (-7.9, 12.4, 4.8), 42, (1280, 860)),
}


def painted_tree(p):
    """where the painting's big tree hides the house (a mask over BOX), by its leaves' colour inside its outline"""
    h, w = p.shape[:2]
    y, x = np.mgrid[0:h, 0:w]
    edge = [(0, 38), (25, 42), (38, 34), (52, 42), (57, 70), (80, 70), (84, 76), (100, 70), (122, 80), (128, 100), (131, 146), (141, 147), (158, 140),
            (178, 155), (190, 185), (207, 200), (218, 225), (232, 245)]
    top = np.interp(x[0], [e[0] for e in edge], [e[1] for e in edge])
    return (y > top) & (x < 232) & (y < 470) & ((p[..., 2] >= p[..., 0] * .80) | (p.sum(-1) < 45 / 255))


def proofs(out, only=None, preview=False, fine=False):
    os.makedirs(out, exist_ok=True)
    sc = bpy.context.scene
    want = lambda n: not only or n in only
    sp = 20 if preview else 64 if fine else 20
    if want('front'):
        kit.shot(os.path.join(out, 'front.png'), kit.painting_camera(), samples=sp, preview=not fine)
    po = kit.poster()
    if want('compare') or want('interior'):
        k = 2
        kit.painting_camera()
        rd = sc.render
        rd.use_border = rd.use_crop_to_border = True
        for nm, bx, kk in (('compare', BOX, k), ('interior', (205, 165, 330, 395), 4 if preview else 5)):
            if not want(nm):
                continue
            rd.border_min_x, rd.border_max_x = bx[0] / kit.W, bx[2] / kit.W
            rd.border_min_y, rd.border_max_y = 1 - bx[3] / kit.H, 1 - bx[1] / kit.H
            t = os.path.join(out, '_t.png')
            kit.shot(t, None, None, kk, sp, not fine)
            a = kit.read_png(t)
            os.remove(t)
            p = po[bx[1]:bx[3], bx[0]:bx[2]].repeat(kk, 0).repeat(kk, 1)
            h = min(len(a), len(p))
            kit.write_png(os.path.join(out, nm + '.png'), np.concatenate([a[:h], np.ones((h, 10, 3), np.float32), p[:h]], 1))
            if nm == 'compare':                                               # the same with the painted tree laid over the render: for judging
                t = painted_tree(po[bx[1]:bx[3], bx[0]:bx[2]]).repeat(kk, 0).repeat(kk, 1)[:h]
                q = a[:h].copy()
                q[t] = p[:h][t]
                kit.write_png(os.path.join(out, 'compare_tree.png'), np.concatenate([q, np.ones((h, 10, 3), np.float32), p[:h]], 1))
        rd.use_border = rd.use_crop_to_border = False
    for n, (eye, to, lens, size) in SHOTS.items():
        if want(n):
            kit.shot(os.path.join(out, n + '.png'), kit.view_camera(eye, to, lens), size, .5 if preview else 1 if fine else .75, sp, not fine)
    if want('views'):
        t, cen = [], Vector((-7.9, 8.8, 3.9))
        for az, el, d in ((-25, 8, 17), (20, 8, 17), (62, 8, 17), (5, 48, 15), (110, 10, 17), (155, 10, 17), (200, 10, 17), (-70, 10, 17)):
            a, e = math.radians(az), math.radians(el)
            eye = cen + Vector((math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e))) * d
            q = os.path.join(out, '_v.png')
            kit.shot(q, kit.view_camera(eye, cen, 36), (640, 480), .6 if preview else 1 if fine else .8, 14 if preview else 28 if fine else 16, True)
            t.append(kit.read_png(q))
            os.remove(q)
        kit.write_png(os.path.join(out, 'views.png'), np.concatenate([np.concatenate(t[:4], 1), np.concatenate(t[4:], 1)], 0))
    kit.painting_camera()


def export_glb(c, path):
    """the part for the web (y up, -z ahead): plain colours, the tones of the boards in the vertex colours, the pictures kept,
    every object under its own name"""
    made = {}

    def simple(m):
        if m.get('picture'):
            return WEB[m.name]
        if m.name not in made:
            q = bpy.data.materials.new('w_' + m.name)
            q.use_nodes = True
            g = kit.Nodes(q.node_tree)
            b = next(n for n in q.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
            b.inputs['Roughness'].default_value = m.get('kit_rough', .6)
            b.inputs['Metallic'].default_value = m.get('kit_metal', 0.0)
            e = m.get('kit_emit')
            if e is not None and len(e):
                k = max(max(e), 1e-3)
                b.inputs['Emission Color'].default_value = (*[v / k for v in e], 1)
                b.inputs['Emission Strength'].default_value = k
            if m.get('kit_glass'):
                b.inputs['Alpha'].default_value = .18 if m['kit_glass'] == 'clear' else .7
            vc = g.n('ShaderNodeVertexColor', layer_name='Color')
            g.set(b.inputs['Base Color'], g.mix(1.0, tuple(m.get('kit_colour') or m.diffuse_color[:3]), vc.outputs['Color'], 'MULTIPLY'))
            made[m.name] = q
        return made[m.name]
    bpy.ops.object.select_all(action='DESELECT')
    for o in c.all_objects:
        if o.name.startswith('helper_'):
            continue
        o.select_set(True)
        if o.type != 'MESH':
            continue
        me = o.data
        if 'ktone' in me.attributes:
            t = np.empty(len(me.vertices), np.float32)
            me.attributes['ktone'].data.foreach_get('value', t)
            k = .72 + .28 * t
            me.color_attributes.new('Color', 'FLOAT_COLOR', 'POINT').data.foreach_set('color', np.stack([k, k, k, np.ones_like(k)], 1).astype(np.float32).ravel())
            for nm in ('kc', 'ktone', 'kon', 'kedge', 'kflat', 'kbox'):
                if nm in me.attributes:
                    me.attributes.remove(me.attributes[nm])
        for i, m in enumerate(me.materials):
            me.materials[i] = simple(m)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', use_selection=True, export_yup=True, export_lights=True, export_image_format='AUTO',
                              export_draco_mesh_compression_enable=True, export_draco_mesh_compression_level=6)
    print('glb', round(os.path.getsize(path) / 1e6, 1), 'MB')


def main():
    a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    opt = lambda k, d=None: a[a.index(k) + 1] if k in a else d
    kit.new_scene()
    kit.painting_camera()
    kit.evening_light()
    c = build()
    print('faces', sum(len(o.data.polygons) for o in c.all_objects if o.type == 'MESH'), 'objects', len(c.all_objects))
    if opt('--proofs'):
        stand_in()
        proofs(opt('--proofs'), set(opt('--only').split(',')) if opt('--only') else None, '--preview' in a, '--fine' in a)
    if '--glb' in a:
        export_glb(c, GLB)


if __name__ == '__main__':
    main()
