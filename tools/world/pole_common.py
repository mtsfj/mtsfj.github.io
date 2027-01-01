"""Shared by building_b.py, pole.py and bicycle.py: a small geometry builder (real pieces with chamfered edges, each with
its own tone), procedural materials (grain, streaks, grime, worn edges), the painting's camera, a dusk light, renders.

World: metres, x right, y the depth, z up; the eye at (0, 0, 1.41) looking along +y. Row = 615 + 959.5 (1.41 - z) / y,
column = 700 + 959.5 x / y on the 1456 x 816 painting.
"""
import math
import os
import random
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit  # noqa: E402  (the street's shared camera, dusk and view)

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
POSTER = os.path.join(ROOT, 'assets', 'poster_settled.webp')
F, CX, CY, EYE, W, H = 959.5, 700.0, 615.0, 1.41, 1456, 816


def lin(c):
    """An sRGB colour (0..255 or '#rrggbb') in linear light."""
    if isinstance(c, str):
        c = [int(c[i:i + 2], 16) for i in (1, 3, 5)]
    return tuple((v / 255 / 12.92 if v / 255 <= .04045 else ((v / 255 + .055) / 1.055) ** 2.4) for v in c[:3])


# ---------------------------------------------------------------------------------------------------------- materials
class Net:
    """A few short words over a material's node tree."""

    def __init__(self, name):
        self.m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
        self.m.use_nodes = True
        self.t = self.m.node_tree
        self.t.nodes.clear()
        self.out = self.t.nodes.new('ShaderNodeOutputMaterial')

    def n(self, kind, **kw):
        nd = self.t.nodes.new('ShaderNode' + kind)
        for k, v in kw.items():
            setattr(nd, k, v)
        return nd

    def put(self, sock, v):
        if isinstance(v, bpy.types.NodeSocket):
            self.t.links.new(v, sock)
        elif v is not None:
            if isinstance(v, (tuple, list)) and len(v) == 3 and sock.type == 'RGBA':
                v = (*v, 1)
            sock.default_value = v

    def math(self, op, a, b=0.0, c=None, clamp=False):
        nd = self.n('Math', operation=op, use_clamp=clamp)
        self.put(nd.inputs[0], a); self.put(nd.inputs[1], b)
        if c is not None:
            self.put(nd.inputs[2], c)
        return nd.outputs[0]

    def mix(self, f, a, b, mode='MIX'):
        nd = self.n('Mix', data_type='RGBA', blend_type=mode)
        self.put(nd.inputs[0], f); self.put(nd.inputs[6], a); self.put(nd.inputs[7], b)
        return nd.outputs[2]

    def step(self, v, lo, hi):
        nd = self.n('MapRange', interpolation_type='SMOOTHSTEP')
        self.put(nd.inputs[0], v); self.put(nd.inputs[1], lo); self.put(nd.inputs[2], hi)
        return nd.outputs[0]

    def pos(self, sx=1, sy=1, sz=1):
        co = self.n('TexCoord').outputs['Object']
        mp = self.n('Mapping'); mp.inputs['Scale'].default_value = (sx, sy, sz)
        self.put(mp.inputs[0], co)
        return mp.outputs[0]

    def noise(self, scale, detail=4, rough=.6, stretch=(1, 1, 1), offset=None, dist=0):
        nd = self.n('TexNoise', noise_dimensions='4D' if offset is not None else '3D')
        self.put(nd.inputs['Vector'], self.pos(*stretch))
        self.put(nd.inputs['Scale'], scale); self.put(nd.inputs['Detail'], detail); self.put(nd.inputs['Roughness'], rough)
        self.put(nd.inputs['Distortion'], dist)
        if offset is not None:
            self.put(nd.inputs['W'], offset)
        return nd.outputs[0]

    def attr(self, name):
        return self.n('Attribute', attribute_name=name).outputs['Fac']


def pbr(name, base, alt=None, scale=1.6, rough=.62, rough_var=.22, metal=0.0, grain=55, grain_amt=.16, bump=.12,
        wear=None, wear_amt=.75, grime=.45, grime_col=(12, 12, 18), streak=.35, tone=.22, wood=None, emit=0.0,
        emit_col=None, spec=.4, damp=.5, ao=True, coat=0.0, cracks=0.0, mottle=1.0,
        stucco=0.0, soot=None, broad=0.0, dirt_scale=4, flecks=.45, rise=None, kiss=None, crisp=0.0, rings=()):
    """A painted, cast, wooden or metal surface. wood: the grain's axis ('x', 'y', 'z')."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    crisp, size_ = crisp if isinstance(crisp, tuple) else (crisp, 1.0)
    N = Net(name); m = N.m
    base = lin(base); alt = lin(alt) if alt else tuple(v * .62 for v in base)
    pv = N.attr('pv'); edge = N.attr('edge')
    big = N.noise(scale, 5, .62)
    col = N.mix(N.math('MULTIPLY', N.step(big, .32, .72), mottle), base, alt)
    if broad:                                                # wide faded and re-painted patches, soft and hard edged
        fade = tuple(min(1, v * 1.55 + .012) for v in base)
        col = N.mix(N.math('MULTIPLY', N.step(N.noise(.42, 4, .6), .50, .68), broad), col, fade)
        col = N.mix(N.math('MULTIPLY', N.step(N.noise(.6, 3, .5, (1, 1, .7), 7.3), .60, .625), broad * .7), col, tuple(v * .72 for v in base))
    if wood:
        st = {'x': (.06, 1, 1), 'y': (1, .06, 1), 'z': (1, 1, .06)}[wood]
        off = N.math('MULTIPLY', pv, 37.0)
        fib = N.noise(38, 6, .65, st, off, .6)
        ring = N.noise(9, 3, .5, st, off, 1.4)
        col = N.mix(N.math('MULTIPLY', N.step(fib, .38, .7), .55), col, tuple(v * .42 for v in base))
        col = N.mix(N.math('MULTIPLY', N.step(ring, .5, .62), .4), col, tuple(v * .55 for v in base))
        fine = fib
    else:
        fine = N.noise(grain, 6, .7)
    k = N.math('ADD', 1 - grain_amt, N.math('MULTIPLY', fine, 2 * grain_amt))
    k = N.math('MULTIPLY', k, N.math('ADD', 1 - tone, N.math('MULTIPLY', pv, 2 * tone)))
    hsv = N.n('HueSaturation'); N.put(hsv.inputs['Value'], k); N.put(hsv.inputs['Color'], col)
    col = hsv.outputs[0]
    dirt = None
    if streak:
        s = N.noise(5.5, 4, .7, (1, 1, .07)); s2 = N.noise(.9 if dirt_scale < 9 else 9, 2, .5)
        dirt = N.math('MULTIPLY', N.math('MULTIPLY', N.step(s, .5, .72), N.step(s2, .4, .6)), streak)
    if grime:
        z = N.n('SeparateXYZ'); N.put(z.inputs[0], N.pos())
        low = N.math('MULTIPLY', N.step(z.outputs[2], 1.25, .1), N.step(N.math('ADD', N.noise(16, 8, .78), N.math('MULTIPLY', N.step(z.outputs[2], .9, .2), .09)), .50, .58) if crisp and dirt_scale >= 9 or crisp and size_ == 1 else N.step(N.noise(dirt_scale, 5, .7), .28, .62) if dirt_scale < 9 else N.step(N.noise(dirt_scale, 7, .78), .46, .70))
        g = N.math('MULTIPLY', low, grime * damp * 1.6)
        if ao:
            a = N.n('AmbientOcclusion', samples=4); a.inputs['Distance'].default_value = .22
            occ = N.math('SUBTRACT', 1.0, a.outputs['AO'])
            occ = N.math('MULTIPLY', N.step(occ, .15, .8), N.math('ADD', .5, N.math('MULTIPLY', fine, .8)))
            g = N.math('MAXIMUM', g, N.math('MULTIPLY', occ, grime * 1.5))
        dirt = N.math('MAXIMUM', dirt, g) if dirt is not None else g
    if dirt is not None:
        dirt = N.math('MINIMUM', dirt, .85)
        col = N.mix(dirt, col, lin(grime_col))
    if soot:                                                 # one side of a post darkened by the years: (x, y, side x, side y, how much)
        q = N.n('SeparateXYZ'); N.put(q.inputs[0], N.pos())
        fr_ = N.math('ADD', N.math('MULTIPLY', N.math('SUBTRACT', q.outputs[0], soot[0]), -soot[3]), N.math('MULTIPLY', N.math('SUBTRACT', q.outputs[1], soot[1]), soot[2]))      # (its near half only)
        d = N.math('ADD', N.math('MULTIPLY', N.math('SUBTRACT', q.outputs[0], soot[0]), soot[2]), N.math('MULTIPLY', N.math('SUBTRACT', q.outputs[1], soot[1]), soot[3]))
        d = N.math('ADD', d, N.math('MULTIPLY', N.math('SUBTRACT', N.noise(7, 6, .75, (1, 1, .22)), .5), .10))
        col = N.mix(N.math('MULTIPLY', N.math('MULTIPLY', N.math('ADD', N.math('MULTIPLY', N.step(d, -.052, -.010), .50), N.math('MULTIPLY', N.step(d, -.135, .075), .50)), N.math('MULTIPLY', N.math('SUBTRACT', 1.0, N.step(d, .150, .175)), N.step(fr_, .10, -.02))), N.math('MULTIPLY', soot[4], N.math('ADD', .80, N.math('MULTIPLY', N.noise(9, 6, .75, (1, 1, .06)), .36)))), col, lin((14, 14, 22)))
    if crisp:                                                # hard-edged chips in two sizes, a dark lip under each, fine scratches
        fine_ = dirt_scale >= 9
        if fine_:                                            # a small thing chips at its joints and rims
            jo = N.n('AmbientOcclusion', samples=4); jo.inputs['Distance'].default_value = .030
            at_ = N.math('ADD', N.math('MULTIPLY', N.step(N.noise(7.5, 3, .6), .62, .70), .22), N.math('ADD', N.math('MULTIPLY', edge, 1.5), N.math('MULTIPLY', N.step(N.math('SUBTRACT', 1.0, jo.outputs['AO']), .22, .50), N.step(N.noise(11, 3, .6), .40, .56))), clamp=True)
        else:                                                # a wall or a post: here and there in groups, and low down where things knock it
            q = N.n('SeparateXYZ'); N.put(q.inputs[0], N.pos())
            at_ = N.math('ADD', N.step(N.noise(1.3, 3, .6), .56, .68), N.math('MULTIPLY', N.math('MULTIPLY', N.step(q.outputs[2], 1.7, .2), .42), N.step(N.noise(3.1, 3, .6), .46, .66)), clamp=True)
            for zr in rings:                                 # and under each band, each joint
                at_ = N.math('MAXIMUM', at_, N.math('MULTIPLY', N.step(N.math('ABSOLUTE', N.math('SUBTRACT', q.outputs[2], zr - .05)), .20, .03), N.step(N.noise(5.0, 3, .6), .44, .58)))
        for sc, lo, k in ((15, .618, 1.0), (48, .640, .8)):
            sc = sc * (7 if fine_ else 1) * size_; k = N.math('MULTIPLY', at_, k); lo = lo - .05 if fine_ else lo
            c_ = N.noise(sc, 9, .78); col = N.mix(N.math('MULTIPLY', N.step(c_, lo - .016, lo - .010), N.math('MULTIPLY', k, crisp * .55)), col, lin((26, 24, 34)))
            col = N.mix(N.math('MULTIPLY', N.step(c_, lo, lo + .006), N.math('MULTIPLY', k, crisp)), col, lin(wear) if wear else tuple(v * 1.5 for v in base))
        if not fine_:
            sc_ = N.noise(34, 3, .5, (1, 1, .035), 2.0); col = N.mix(N.math('MULTIPLY', N.math('MULTIPLY', N.step(sc_, .625, .645), N.step(N.noise(2.1, 2), .5, .6)), crisp * .6), col, lin(wear) if wear else base)
    if rise:                                                 # darker near the street, paler up by the sky: (z0, k0, z1, k1)
        q = N.n('SeparateXYZ'); N.put(q.inputs[0], N.pos()); mr = N.n('MapRange'); N.put(mr.inputs[0], q.outputs[2])
        for i, v in enumerate(rise):
            mr.inputs[(1, 3, 2, 4)[i]].default_value = v
        hv = N.n('HueSaturation'); N.put(hv.inputs['Value'], mr.outputs[0]); N.put(hv.inputs['Color'], col); col = hv.outputs[0]
    if cracks:
        v = N.n('TexVoronoi', feature='DISTANCE_TO_EDGE'); v.inputs['Scale'].default_value = .55
        d = N.n('VectorMath', operation='ADD')
        N.put(d.inputs[0], N.pos()); N.put(d.inputs[1], N.noise(2.2, 6, .7))
        N.put(v.inputs['Vector'], d.outputs[0])
        c = N.math('MULTIPLY', N.step(v.outputs[0], .006, .0015), N.step(N.noise(.7, 2), .5, .58))
        col = N.mix(N.math('MULTIPLY', c, cracks), col, lin((8, 9, 14)))
    if wear is not None:
        w = N.math('MULTIPLY', N.math('MULTIPLY', edge, N.step(N.noise(9 if dirt_scale < 9 else 130, 5, .75), .36 if dirt_scale < 9 else .50, .62)), wear_amt)
        col = N.mix(w, col, lin(wear))
        if not metal:
            fl = N.math('MULTIPLY', N.step(N.noise(6.5 if dirt_scale < 9 else 60, 8, .8), .7, .73), wear_amt * flecks)
            col = N.mix(fl, col, lin(wear))
    p = N.n('BsdfPrincipled')
    N.put(p.inputs['Base Color'], col); N.put(p.inputs['Metallic'], metal)
    r = N.math('ADD', rough - rough_var / 2, N.math('MULTIPLY', N.noise(7, 5, .7), rough_var))
    if dirt is not None:
        r = N.math('ADD', r, N.math('MULTIPLY', dirt, .25), clamp=True)
    N.put(p.inputs['Roughness'], r); N.put(p.inputs['Specular IOR Level'], spec); N.put(p.inputs['Coat Weight'], coat)
    if bump:
        b = N.n('Bump'); b.inputs['Strength'].default_value = min(1, bump * 2.4); b.inputs['Distance'].default_value = .006
        hgt = N.math('ADD', fine, N.math('MULTIPLY', big, 1.5))
        if stucco:                                           # the roller's grain, a trowel's low waves
            hgt = N.math('ADD', hgt, N.math('MULTIPLY', N.step(N.noise(130, 3, .6), .42, .62), stucco))
            hgt = N.math('ADD', hgt, N.math('MULTIPLY', N.noise(11, 3, .5, (1, 1, .5)), stucco * 1.6))
        N.put(b.inputs['Height'], hgt)
        N.put(p.inputs['Normal'], b.outputs[0])
    if emit:
        N.put(p.inputs['Emission Color'], lin(emit_col) if emit_col else col)
        N.put(p.inputs['Emission Strength'], emit)
    if kiss:                                                 # a warm light just touching one edge: (x, y, side x, side y, from, to, z0, z1, colour, k)
        q = N.n('SeparateXYZ'); N.put(q.inputs[0], N.pos()); a, b = N.math('SUBTRACT', q.outputs[0], kiss[0]), N.math('SUBTRACT', q.outputs[1], kiss[1])
        d = N.math('ADD', N.math('MULTIPLY', a, kiss[2]), N.math('MULTIPLY', b, kiss[3])); f = N.math('ADD', N.math('MULTIPLY', a, -kiss[3]), N.math('MULTIPLY', b, kiss[2]))
        w = N.math('MULTIPLY', N.step(d, kiss[4], kiss[5]), N.step(f, .05, -.06))
        w = N.math('MULTIPLY', w, N.math('MULTIPLY', N.step(N.math('ADD', q.outputs[2], N.math('MULTIPLY', N.noise(2.2, 3, .6), .8)), kiss[6] - 1.1, kiss[6] + 1.5), N.step(q.outputs[2], kiss[7], kiss[7] - .55)))
        lw = N.n('LayerWeight'); lw.inputs['Blend'].default_value = .5; w = N.math('MULTIPLY', w, N.step(lw.outputs['Facing'], .30, .78))      # (a rim: gone when looked at square on)
        N.put(p.inputs['Emission Color'], seen(kiss[8])); N.put(p.inputs['Emission Strength'], N.math('MULTIPLY', w, N.math('MULTIPLY', N.math('ADD', .6, N.math('MULTIPLY', fine, .8)), kiss[9])))
    N.put(N.out.inputs[0], p.outputs[0])
    m.diffuse_color = (*base, 1); m['base'] = list(base); m['rough'] = rough
    return m


def seen(c, k=1.0):
    """The radiance the screen shows as this sRGB colour (0..255), k times."""
    return tuple(v * k for v in kit.display_to_scene([q / 255 for q in c]))


def glow(name, col, k=1.0, edge_col=None):
    """A lit thing that looks this colour on the screen (k: more or less of it)."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    N = Net(name); e = N.n('Emission'); N.put(e.inputs[0], seen(col)); N.put(e.inputs[1], k)
    if edge_col:
        lw = N.n('LayerWeight'); lw.inputs[0].default_value = .35
        N.put(e.inputs[0], N.mix(N.step(lw.outputs[1], .1, .75), seen(col), seen(edge_col)))
    N.put(N.out.inputs[0], e.outputs[0]); N.m['base'] = list(lin(col)); N.m['emit'] = 1.0
    return N.m


def glass(name, tint=(205, 215, 230), rough=.03, frost=0.0, reflect=1.0, dust=.035, sky=(210, 206, 232), painted=None):
    """A pane: the room seen through it, the sky on it, a little dust. frost: how much of it is milky."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    N = Net(name)
    tr = N.n('BsdfTransparent'); N.put(tr.inputs[0], lin(tint))
    gl = N.n('BsdfGlossy'); N.put(gl.inputs['Roughness'], rough); N.put(gl.inputs[0], lin(sky))
    b = N.n('Bump'); b.inputs['Strength'].default_value = .05; N.put(b.inputs['Height'], N.noise(1.4, 2))
    N.put(gl.inputs['Normal'], b.outputs[0])
    fr = N.n('Fresnel'); fr.inputs[0].default_value = 1.5
    f = N.math('MULTIPLY', N.math('MINIMUM', fr.outputs[0], .16), reflect, clamp=True)       # (never a mirror, even edge on)
    mx = N.n('MixShader'); N.put(mx.inputs[0], f); N.put(mx.inputs[1], tr.outputs[0]); N.put(mx.inputs[2], gl.outputs[0])
    df = N.n('BsdfDiffuse'); N.put(df.inputs[0], lin((190, 192, 200)))
    tl = N.n('BsdfTranslucent'); N.put(tl.inputs[0], lin((225, 222, 215)))
    ml = N.n('MixShader'); ml.inputs[0].default_value = .75
    N.put(ml.inputs[1], df.outputs[0]); N.put(ml.inputs[2], tl.outputs[0])
    d = N.math('ADD', frost, N.math('MULTIPLY', N.step(N.noise(3, 6, .7), .35, .8), dust), clamp=True)
    mz = N.n('MixShader'); N.put(mz.inputs[0], d); N.put(mz.inputs[1], mx.outputs[0]); N.put(mz.inputs[2], ml.outputs[0])
    last = mz.outputs[0]
    if painted:                                              # what the painting shows on the pane: painted(net, y, z) -> how pale; two colours, how much
        fn, dark, pale, k = painted[:4]
        xyz = N.n('SeparateXYZ'); N.put(xyz.inputs[0], N.pos())
        em = N.n('Emission'); N.put(em.inputs[0], N.mix(fn(N, xyz.outputs[1], xyz.outputs[2]), seen(dark), seen(pale))); ms = N.n('MixShader')
        lw = N.n('LayerWeight'); lw.inputs[0].default_value = .5; gz = N.step(lw.outputs[1], .42, .66)      # (a pane mirrors when one looks along it, not straight into it)
        k_ = N.math('MULTIPLY', fn(N, xyz.outputs[1], xyz.outputs[2]), k) if len(painted) > 4 else k
        N.put(ms.inputs[0], N.math('MULTIPLY', k_, gz)); N.put(ms.inputs[1], last); N.put(ms.inputs[2], em.outputs[0]); last = ms.outputs[0]
    N.put(N.out.inputs[0], last); N.m['base'] = list(lin(tint)); N.m['glass'] = .25 + .6 * frost
    return N.m


def stain(name, col=(14, 15, 24), k=.7):
    """Run-off on a wall, a thin film: strongest at its head (attribute edge), torn into threads as it goes down."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    N = Net(name); a = N.attr('edge')
    th = N.noise(5.5, 5, .7, (1, 1, .05)); br = N.noise(24, 4, .65, (1, 1, .035))
    f = N.math('MULTIPLY', N.math('MULTIPLY', a, a), N.step(N.math('ADD', N.math('MULTIPLY', th, .5), N.math('MULTIPLY', br, .5)), .40, .66))
    d = N.n('BsdfDiffuse'); N.put(d.inputs[0], lin(col)); t = N.n('BsdfTransparent')
    mx = N.n('MixShader'); N.put(mx.inputs[0], N.math('MULTIPLY', f, k)); N.put(mx.inputs[1], t.outputs[0]); N.put(mx.inputs[2], d.outputs[0])
    N.put(N.out.inputs[0], mx.outputs[0]); N.m['base'] = list(lin(col)); N.m['skip'] = 1
    return N.m


def cloth(name, col, alt=None, through=.45, stripes=0):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    N = Net(name)
    c = N.mix(N.step(N.noise(2.5, 4), .3, .7), lin(col), lin(alt) if alt else tuple(v * .75 for v in lin(col)))
    wv = N.noise(260, 2, .5)
    hsv = N.n('HueSaturation'); N.put(hsv.inputs['Color'], c)
    N.put(hsv.inputs['Value'], N.math('ADD', .8, N.math('MULTIPLY', wv, .4))); c = hsv.outputs[0]
    a = N.n('BsdfDiffuse'); N.put(a.inputs[0], c); a.inputs[1].default_value = 1
    t = N.n('BsdfTranslucent'); N.put(t.inputs[0], c)
    mx = N.n('MixShader'); mx.inputs[0].default_value = through
    N.put(mx.inputs[1], a.outputs[0]); N.put(mx.inputs[2], t.outputs[0]); N.put(N.out.inputs[0], mx.outputs[0])
    N.m['base'] = list(lin(col))
    return N.m


# ----------------------------------------------------------------------------------------------------------- geometry
def bent(R):
    """A flat sheet's points (x along, y up, z out) laid on a round post of radius R."""
    return lambda v: ((R + v[2]) * math.sin(v[0] / R), v[1], (R + v[2]) * math.cos(v[0] / R) - R)


class Geo:
    """Pieces gathered by material, then laid down as one mesh a material. Coordinates go through the matrix on top."""

    def __init__(self, name, seed=3):
        self.name, self.d, self.M, self.stack, self.rnd = name, {}, Matrix(), [], random.Random(seed)
        self.mats = {}; self.warp = None

    def push(self, m):
        self.stack.append(self.M.copy()); self.M = self.M @ m; return self

    def pop(self):
        self.M = self.stack.pop()

    def at(self, x=0, y=0, z=0, rx=0, ry=0, rz=0, s=1):
        return self.push(Matrix.Translation((x, y, z)) @ Matrix.Rotation(rz, 4, 'Z') @ Matrix.Rotation(ry, 4, 'Y')
                         @ Matrix.Rotation(rx, 4, 'X') @ Matrix.Scale(s, 4))

    def wall(self, ox, oy, oz, facing):
        """A wall's own frame: u to the right as one looks at it, v up, w out of it."""
        n = Vector({'-x': (-1, 0, 0), '+x': (1, 0, 0), '-y': (0, -1, 0), '+y': (0, 1, 0)}[facing])
        u = Vector((0, 0, 1)).cross(n)
        m = Matrix(((u.x, 0, n.x, ox), (u.y, 0, n.y, oy), (u.z, 1, n.z, oz), (0, 0, 0, 1)))
        return self.push(m)

    def add(self, mat, vs, fs, edge=None, smooth=False, pv=None):
        b = self.d.setdefault(mat.name, dict(v=[], f=[], e=[], p=[], s=[])); self.mats[mat.name] = mat
        o = len(b['v']); M = self.M
        if self.warp:
            vs = [self.warp(v) for v in vs]
        b['v'] += [tuple(M @ Vector(v)) for v in vs]
        b['f'] += [tuple(i + o for i in f) for f in fs]
        b['e'] += edge if edge else [0.0] * len(vs)
        b['p'] += [self.rnd.random() if pv is None else pv] * len(vs)
        b['s'] += [smooth] * len(fs) if isinstance(smooth, bool) else smooth

    def box(self, mat, a, b, bev=.004, pv=None, jit=0.0):
        """From corner a to corner b, its edges chamfered; jit: a hair off its place."""
        lo = [min(p, q) for p, q in zip(a, b)]; hi = [max(p, q) for p, q in zip(a, b)]
        if jit:
            j = [self.rnd.uniform(-jit, jit) for _ in range(3)]
            lo = [v + q for v, q in zip(lo, j)]; hi = [v + q for v, q in zip(hi, j)]
        c = [(p + q) / 2 for p, q in zip(lo, hi)]; h = [max((q - p) / 2, 1e-5) for p, q in zip(lo, hi)]
        bev = min(bev, min(h) * .6)
        vs, fs, ed = [], [], []

        def face(pts, e):
            n = (Vector(pts[1]) - Vector(pts[0])).cross(Vector(pts[2]) - Vector(pts[0]))
            if n.dot(sum((Vector(p) for p in pts), Vector())) < 0:
                pts = pts[::-1]
            o = len(vs)
            vs.extend((p[0] + c[0], p[1] + c[1], p[2] + c[2]) for p in pts); ed.extend([e] * len(pts))
            fs.append(tuple(range(o, o + len(pts))))

        def P(ax, sg):
            """The corner sg on the face square to ax."""
            return tuple(sg[i] * (h[i] if i == ax else h[i] - bev) for i in range(3))
        S = (-1, 1)
        for ax in range(3):
            i, j = [k for k in range(3) if k != ax]
            for s in S:
                def g(si, sj):
                    t = [0, 0, 0]; t[ax] = s; t[i] = si; t[j] = sj; return t
                face([P(ax, g(-1, -1)), P(ax, g(1, -1)), P(ax, g(1, 1)), P(ax, g(-1, 1))], 0.0)
        if bev > 1e-5:
            for ax in range(3):                     # the edges along ax
                i, j = [k for k in range(3) if k != ax]
                for si in S:
                    for sj in S:
                        lo_, hi_ = [0, 0, 0], [0, 0, 0]
                        lo_[ax], hi_[ax] = -1, 1
                        lo_[i] = hi_[i] = si; lo_[j] = hi_[j] = sj
                        face([P(i, lo_), P(i, hi_), P(j, hi_), P(j, lo_)], 1.0)
            for sx in S:
                for sy in S:
                    for sz in S:
                        face([P(0, (sx, sy, sz)), P(1, (sx, sy, sz)), P(2, (sx, sy, sz))], 1.0)
        self.add(mat, vs, fs, ed, False, pv)

    def rbox(self, mat, c, size, rot=(0, 0, 0), bev=.004, pv=None):
        """A box by its middle, its size, its turns."""
        self.at(*c, *rot)
        self.box(mat, [-s / 2 for s in size], [s / 2 for s in size], bev, pv); self.pop()

    def beam(self, mat, p, q, w, t, up=(0, 0, 1), bev=.003):
        """A bar of section w x t from p to q."""
        p, q = Vector(p), Vector(q); d = q - p; L = d.length; d.normalize()
        s = d.cross(Vector(up))
        s = s.normalized() if s.length > 1e-4 else d.orthogonal().normalized()
        n = s.cross(d)
        m = Matrix((s, d, n)).transposed().to_4x4(); m.translation = p
        self.push(m); self.box(mat, (-w / 2, 0, -t / 2), (w / 2, L, t / 2), bev); self.pop()

    def lathe(self, mat, strips, frame=None, seg=24, pv=None, arc=(0, 2 * math.pi), scale=(1, 1)):
        """Turned round z. strips: lists of (radius, height), smooth within one, sharp between two."""
        if frame is not None:
            self.push(frame)
        pv = self.rnd.random() if pv is None else pv
        full = abs(arc[1] - arc[0] - 2 * math.pi) < 1e-6
        n = seg if full else seg + 1
        for st in strips:
            e = 0.0
            if len(st) and isinstance(st[0], str):
                e, st = 1.0, st[1:]
            vs, fs = [], []
            for r, h in st:
                for k in range(n):
                    a = arc[0] + (arc[1] - arc[0]) * k / seg
                    vs.append((r * math.cos(a) * scale[0], r * math.sin(a) * scale[1], h))
            for i in range(len(st) - 1):
                for k in range(seg):
                    k2 = (k + 1) % n
                    q = [i * n + k, i * n + k2, (i + 1) * n + k2, (i + 1) * n + k]
                    if st[i][0] < 1e-6:
                        q = [q[0], q[2], q[3]]
                    elif st[i + 1][0] < 1e-6:
                        q = [q[0], q[1], q[2]]
                    fs.append(tuple(q))
            self.add(mat, vs, fs, [e] * len(vs), True, pv)
        if frame is not None:
            self.pop()

    @staticmethod
    def axis(p, q):
        p, q = Vector(p), Vector(q); d = q - p
        m = d.to_track_quat('Z', 'Y').to_matrix().to_4x4(); m.translation = p
        return m, d.length

    def cyl(self, mat, p, q, r, r2=None, seg=20, bev=.002, pv=None, caps=True):
        m, L = self.axis(p, q); r2 = r if r2 is None else r2
        b = min(bev, L * .3, r * .5, r2 * .5 if r2 > 0 else bev)
        st = []
        if caps:
            st += [[(0, 0), (r - b, 0)], ['e', (r - b, 0), (r, b)], [(r, b), (r2, L - b)], ['e', (r2, L - b), (r2 - b, L)],
                   [(r2 - b, L), (0, L)]]
        else:
            st = [[(r, 0), (r2, L)]]
        self.lathe(mat, st, m, seg, pv)

    def ball(self, mat, c, r, seg=20, rings=10, squash=1.0, lo=-90, hi=90, pv=None):
        st = [(r * math.cos(a), r * squash * math.sin(a)) for a in
              (math.radians(lo + (hi - lo) * i / rings) for i in range(rings + 1))]
        st = [(max(a, 0 if abs(a) > 1e-6 else 0), b) for a, b in st]
        self.lathe(mat, [st], Matrix.Translation(c), seg, pv)

    def tube(self, mat, pts, r, seg=10, closed=False, pv=None, caps=True, flat=1.0, ends=0.0):
        """A pipe along points (r: one radius or one a point)."""
        P = [Vector(p) for p in pts]; n = len(P)
        R = r if isinstance(r, (list, tuple)) else [r] * n
        T = []
        for i in range(n):
            a = P[(i - 1) % n] if (closed or i > 0) else P[i]
            b = P[(i + 1) % n] if (closed or i < n - 1) else P[i]
            T.append((b - a).normalized())
        N = T[0].orthogonal().normalized() if abs(T[0].z) > .95 else T[0].cross(Vector((0, 0, 1))).normalized()
        vs, fs = [], []
        for i in range(n):
            N = (N - T[i] * N.dot(T[i])).normalized(); B = T[i].cross(N)
            for k in range(seg):
                a = 2 * math.pi * k / seg
                vs.append(tuple(P[i] + (N * math.cos(a) + B * math.sin(a) * flat) * R[i]))
        for i in range(n if closed else n - 1):
            j = (i + 1) % n
            for k in range(seg):
                k2 = (k + 1) % seg
                fs.append((i * seg + k, i * seg + k2, j * seg + k2, j * seg + k))
        ed = [0.0] * len(vs)
        if ends:                                             # paint knocked off near its joints
            run_ = [0.0]
            for a, b in zip(P, P[1:]):
                run_.append(run_[-1] + (b - a).length)
            ed = [max(0.0, 1 - min(d, run_[-1] - d) / ends) for d in run_ for _ in range(seg)]
        sm = [True] * len(fs)
        if caps and not closed:
            ed += ed[:seg] + ed[-seg:]; o = len(vs); vs += vs[:seg] + vs[(n - 1) * seg:n * seg]
            fs += [tuple(range(o + seg - 1, o - 1, -1)), tuple(range(o + seg, o + 2 * seg))]; sm += [False, False]
        self.add(mat, vs, fs, ed, sm, pv)

    def prism(self, mat, poly, h0, h1, bev=.003, pv=None, smooth=False):
        """A plate cut to poly (x, y), from h0 to h1 along z; its rims chamfered (convex or gently hollow outlines)."""
        n = len(poly); A = sum(poly[i][0] * poly[(i + 1) % n][1] - poly[(i + 1) % n][0] * poly[i][1] for i in range(n))
        poly = list(poly) if A > 0 else list(poly)[::-1]
        ins = []
        for i in range(n):
            a, b, c = (Vector(poly[(i + k) % n]) for k in (-1, 0, 1))
            d1, d2 = (b - a).normalized(), (c - b).normalized()
            n1, n2 = Vector((-d1.y, d1.x)), Vector((-d2.y, d2.x))
            q = 1 + n1.dot(n2)
            ins.append(tuple(b + (n1 + n2) * (bev / max(q, .35))))
        b = min(bev, (h1 - h0) * .4)
        pv = self.rnd.random() if pv is None else pv
        self.add(mat, [(x, y, h0) for x, y in ins] + [(x, y, h1) for x, y in ins],
                 [tuple(range(n - 1, -1, -1)), tuple(range(n, 2 * n))], None, False, pv)
        for (p0, z0), (p1, z1), e in (((ins, h0), (poly, h0 + b), 1.0), ((poly, h0 + b), (poly, h1 - b), 0.0),
                                      ((poly, h1 - b), (ins, h1), 1.0)):
            vs, fs = [], []
            if smooth:
                vs = [(x, y, z0) for x, y in p0] + [(x, y, z1) for x, y in p1]
                fs = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
            else:
                for i in range(n):
                    j = (i + 1) % n; o = len(vs)
                    vs += [(*p0[i], z0), (*p0[j], z0), (*p1[j], z1), (*p1[i], z1)]; fs.append((o, o + 1, o + 2, o + 3))
            self.add(mat, vs, fs, [e] * len(vs), smooth, pv)

    def grid(self, mat, fn, nu, nv, smooth=True, pv=None, edge=0.0):
        """A sheet: fn(s, t) for s, t in 0..1."""
        vs = [fn(i / nu, j / nv) for j in range(nv + 1) for i in range(nu + 1)]
        fs = [(j * (nu + 1) + i, j * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i)
              for j in range(nv) for i in range(nu)]
        self.add(mat, vs, fs, [edge] * len(vs), smooth, pv)

    def run(self, mat, u0, u1, v, length, w=.0015):
        """A stain in a wall's frame, hanging from height v."""
        length *= self.rnd.uniform(1.0, 1.9)
        us = [u0, u0 + (u1 - u0) * .12, u0 + (u1 - u0) * .88, u1]
        vs = [(u, v - length * t, w) for t in (0, .35, 1) for u in us]
        self.add(mat, vs, [(r * 4 + i, r * 4 + 4 + i, r * 4 + 5 + i, r * 4 + 1 + i) for r in range(2) for i in range(3)],
                 [0, 1, 1, 0, 0, .7, .7, 0, 0, 0, 0, 0], False)

    def text(self, mat, s, size, depth=.004, font=None, align='CENTER'):
        """Letters on the frame's own x, y, standing depth out of it."""
        cu = bpy.data.curves.new('t', 'FONT'); cu.body = s; cu.size = size; cu.extrude = depth / 2
        cu.align_x = align; cu.align_y = 'CENTER'; cu.resolution_u = 4
        cu.font = font_of(font or 'Noto Sans CJK Regular.woff2')
        ob = bpy.data.objects.new('t', cu); cu.body = '国'; me = ob.to_mesh()
        k = .92 * size / max(1e-6, max(v.co.y for v in me.vertices) - min(v.co.y for v in me.vertices))     # (size: a kanji's height)
        ob.to_mesh_clear(); cu.body = s; bpy.context.view_layer.update(); me = ob.to_mesh()
        mid = (max(v.co.y for v in me.vertices) + min(v.co.y for v in me.vertices)) / 2
        vs = [(v.co.x * k, (v.co.y - mid) * k, v.co.z + depth / 2) for v in me.vertices]
        self.add(mat, vs, [tuple(p.vertices) for p in me.polygons], None, False)
        ob.to_mesh_clear(); bpy.data.objects.remove(ob); bpy.data.curves.remove(cu)

    def lay(self, coll):
        """The pieces as meshes in coll."""
        obs = []
        for k, b in self.d.items():
            me = bpy.data.meshes.new(f'{self.name}_{k}'); me.from_pydata(b['v'], [], b['f'])
            me.polygons.foreach_set('use_smooth', b['s'])
            for nm, key in (('edge', 'e'), ('pv', 'p')):
                me.attributes.new(nm, 'FLOAT', 'POINT').data.foreach_set('value', b[key])
            me.materials.append(self.mats[k]); me.update()
            ob = bpy.data.objects.new(me.name, me); ob.visible_shadow = 'skip' not in self.mats[k]     # (films cast nothing)
            coll.objects.link(ob); obs.append(ob)
        self.d = {}
        return obs


def font_of(name):
    p = os.path.join(bpy.utils.resource_path('LOCAL'), 'datafiles', 'fonts', name)
    for f in bpy.data.fonts:
        if os.path.basename(f.filepath) == name:
            return f
    return bpy.data.fonts.load(p)


def light(coll, name, kind, loc, energy, col, size=.1, to=None, spot=None, size_y=None, spread=None):
    li = bpy.data.lights.new(name, kind); li.energy = energy; li.color = lin(col)
    if kind == 'AREA':
        li.size = size
        if spread:
            li.spread = math.radians(spread)
        if size_y:
            li.shape = 'RECTANGLE'; li.size_y = size_y
    else:
        li.shadow_soft_size = size
    if spot:
        li.spot_size = math.radians(spot); li.spot_blend = .7
    ob = bpy.data.objects.new(name, li); ob.location = loc
    if to is not None:
        ob.rotation_euler = (Vector(to) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    ob.visible_camera = ob.visible_glossy = False            # (the lamps' own shapes are modelled: no bare ball of light in a pane)
    coll.objects.link(ob)
    return ob


def arc(c, r, a0, a1, n, plane='xz'):
    """Points on an arc, degrees."""
    out = []
    for i in range(n + 1):
        a = math.radians(a0 + (a1 - a0) * i / n); p, q = r * math.cos(a), r * math.sin(a)
        out.append({'xz': (c[0] + p, c[1], c[2] + q), 'xy': (c[0] + p, c[1] + q, c[2]),
                    'yz': (c[0], c[1] + p, c[2] + q)}[plane])
    return out


def bend(pts, r, n=5):
    """A broken line with its corners rounded."""
    P = [Vector(p) for p in pts]; out = [P[0]]
    for i in range(1, len(P) - 1):
        a, b, c = P[i - 1], P[i], P[i + 1]
        k = min(r, (a - b).length * .49, (c - b).length * .49)
        p, q = b + (a - b).normalized() * k, b + (c - b).normalized() * k
        for j in range(n + 1):
            t = j / n
            out.append(p * (1 - t) ** 2 + b * 2 * t * (1 - t) + q * t * t)
    out.append(P[-1])
    return [tuple(p) for p in out]


# ------------------------------------------------------------------------------------------------------------- renders
def fresh():
    kit.new_scene()
    c = bpy.data.collections.new('part'); bpy.context.scene.collection.children.link(c)
    return c


def shoot(path, cam=None, box=None, zoom=2, size=(960, 720), samples=24, preview=True):
    """One picture under the kit's settings. box: the painting's camera, that crop of it, zoom times its size."""
    sc = bpy.context.scene; kit.quality(preview, samples); r = sc.render
    if box:
        zoom = int(opt('--zoom', zoom)); cam = kit.painting_camera(); r.resolution_x, r.resolution_y = W * zoom, H * zoom
        r.use_border = r.use_crop_to_border = True
        r.border_min_x, r.border_max_x = box[0] / W, box[2] / W
        r.border_min_y, r.border_max_y = 1 - box[3] / H, 1 - box[1] / H
    else:
        r.resolution_x, r.resolution_y = size
    sc.camera = cam; r.resolution_percentage = 100; r.image_settings.file_format = 'PNG'; r.filepath = os.path.abspath(path)
    bpy.ops.render.render(write_still=True); r.use_border = False


def proofs(coll, table, box, others=(), off=(), sky=(2.0, 4.0), openings=(), street=None, vsize=(640, 480), zoom=3):
    """What `--render DIR` does. DIR gets front.png (the painting's camera, 1456 x 816), compare.png (box of it by the same box
    of the poster), interior.png (each opening of the painting by the same crop, x4), close.png, back.png, views.png (eight
    angles, one from above), details.png (the part's own close views). --only a,b renders those of the table alone;
    --orbit a:b renders frames of the turn, once the piece is accepted.
    others: the pieces that stand by this one in the street, built for the painting's view only; off: lamps put out there."""
    out = opt('--render', '.'); os.makedirs(out, exist_ok=True); n = int(opt('--samples', 20)); at = lambda k: os.path.join(out, k + '.png')
    print('verts', sum(len(o.data.vertices) for o in coll.objects if o.type == 'MESH')); c, R, up, lens, a0 = table['orbit']

    def round_(t, z=None, k=1.0):
        q = math.radians(a0 + 300 * t); h = up[0] + (up[1] - up[0]) * math.sin(math.pi * t) if z is None else z
        return kit.view_camera((c[0] + R * k * math.cos(q), c[1] + R * k * math.sin(q), h), c, lens)
    kit.evening_light(*sky)
    if '--orbit' in args():
        a, b = (int(v) for v in opt('--orbit').split(':')); N = int(opt('--frames', 120))
        for i in range(a, b):
            if not os.path.exists(at('f%04d' % i)):
                shoot(at('f%04d' % i), round_(i / (N - 1)), None, 1, (960, 540), n, True)
        return
    only = opt('--only'); want = only.split(',') if only else ['close', 'back', 'views', 'details', 'front']; tmp = os.path.join(out, '_t.png')

    def sheet(name, shots, size, cols):
        """Several small pictures in one."""
        t = []
        for cam in shots:
            shoot(tmp, cam(), None, 1, size, max(10, n * 2 // 3), True); t.append(kit.read_png(tmp))
        while len(t) % cols:
            t.append(t[0] * 0)
        kit.write_png(at(name), np.concatenate([np.concatenate(t[i:i + cols], 1) for i in range(0, len(t), cols)], 0)); os.remove(tmp)
    for v in want:
        if v == 'views':
            sheet(v, [lambda i=i: round_(i / 6) for i in range(7)] + [lambda: round_(.42, c[2] + R * .86, .55)], vsize, 4)
        elif v == 'details':
            sheet(v, [lambda k=k: kit.view_camera(*table[k]) for k in table if k not in ('orbit', 'close', 'back')], (800, 600), 2)
        elif v != 'front':
            shoot(at(v), kit.view_camera(*table[v]), None, 1, (1200, 800), n, True)
        else:
            if street:
                ground(street)
            kit.evening_light(); co = bpy.data.collections.new('others'); bpy.context.scene.collection.children.link(co)
            for o in others:
                __import__(o).build(co)
            for o in off:
                o.hide_render = True
            x0, y0, x1, y1 = box; z = int(opt('--zoom', zoom)); shoot(tmp, box=box, zoom=z, samples=n, preview=True)
            a, b = kit.read_png(tmp), kit.poster()[y0:y1, x0:x1].repeat(z, 0).repeat(z, 1); os.remove(tmp)
            kit.write_png(at('compare'), np.concatenate([b, np.ones((len(b), 4 * z, 3), np.float32), a], 1))
            if openings:
                t = []; hh = max(q[3] - q[1] for q in openings) * z
                for q in openings:
                    w = [m[(q[1] - y0) * z:(q[3] - y0) * z, (q[0] - x0) * z:(q[2] - x0) * z] for m in (b, a)]
                    t += [np.concatenate([m, np.ones((hh - len(m), m.shape[1], 3), np.float32)], 0) for m in w[:1]] + [np.ones((hh, 4, 3), np.float32)]
                    t += [np.concatenate([w[1], np.ones((hh - len(w[1]), w[1].shape[1], 3), np.float32)], 0), np.ones((hh, 16, 3), np.float32)]
                kit.write_png(at('interior'), np.concatenate(t, 1))
            q = np.array([[a[j:j + z, i:i + z].mean((0, 1)) for i in range(0, a.shape[1], z)] for j in range(0, a.shape[0], z)])
            p = kit.poster()[y0:y1, x0:x1]; np.save(os.path.join(out, '_tones.npy'), np.stack([p, q])) if '--tones' in args() else None
            if '--full' in args():
                shoot(at('front'), box=(0, 0, W, H), zoom=1, samples=n, preview=True)


def args():
    return sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []


def opt(name, default=None):
    a = args()
    return a[a.index(name) + 1] if name in a else default


def ground(box, near=-2.8):
    """The street round the piece in its pictures: a length of wet road with its line, the kit's pavement, dry ground beyond."""
    x0, x1, y0, y1 = box
    c = bpy.data.collections.get('stage')
    if c:                                                    # (laid again, wider, for the painting's view)
        for o in list(c.objects):
            bpy.data.objects.remove(o)
    else:
        c = bpy.data.collections.new('stage'); bpy.context.scene.collection.children.link(c)
    kit.paving(y1 - y0, x1 - x0, at=(x0, (y0 + y1) / 2, 0), face='-X', coll=c, name='paving')
    g = Geo('road', 5)
    g.box(pbr('s_earth', (84, 76, 90), (64, 58, 72), rough=.95, streak=.4, grime=.3, bump=.5, wear=(120, 112, 120)), (near, y0 + .01, -.34), (x1 - .01, y1 - .01, -.03), .02)
    g.box(kit.asphalt(wet=.45, puddles=.25), (near, y0, -.05), (x0 + .02, y1, 0), .006)
    ln = pbr('s_line', (186, 182, 188), (150, 146, 156), rough=.7, streak=0, grime=.5, damp=1, wear=(70, 68, 78), wear_amt=1)
    g.box(ln, (x0 - .62, y0 + .02, -.01), (x0 - .50, y1 - .02, .003), .001)
    g.lay(c)
