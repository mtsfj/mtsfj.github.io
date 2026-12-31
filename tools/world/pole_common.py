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
from mathutils import Matrix, Vector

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
        stucco=0.0):
    """A painted, cast, wooden or metal surface. wood: the grain's axis ('x', 'y', 'z')."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    N = Net(name); m = N.m
    base = lin(base); alt = lin(alt) if alt else tuple(v * .62 for v in base)
    pv = N.attr('pv'); edge = N.attr('edge')
    big = N.noise(scale, 5, .62)
    col = N.mix(N.math('MULTIPLY', N.step(big, .32, .72), mottle), base, alt)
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
        s = N.noise(5.5, 4, .7, (1, 1, .07)); s2 = N.noise(.9, 2, .5)
        dirt = N.math('MULTIPLY', N.math('MULTIPLY', N.step(s, .5, .72), N.step(s2, .4, .6)), streak)
    if grime:
        z = N.n('SeparateXYZ'); N.put(z.inputs[0], N.pos())
        low = N.math('MULTIPLY', N.step(z.outputs[2], 1.25, .1), N.step(N.noise(4, 5, .7), .28, .62))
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
    if cracks:
        v = N.n('TexVoronoi', feature='DISTANCE_TO_EDGE'); v.inputs['Scale'].default_value = .55
        d = N.n('VectorMath', operation='ADD')
        N.put(d.inputs[0], N.pos()); N.put(d.inputs[1], N.noise(2.2, 6, .7))
        N.put(v.inputs['Vector'], d.outputs[0])
        c = N.math('MULTIPLY', N.step(v.outputs[0], .006, .0015), N.step(N.noise(.7, 2), .5, .58))
        col = N.mix(N.math('MULTIPLY', c, cracks), col, lin((8, 9, 14)))
    if wear is not None:
        w = N.math('MULTIPLY', N.math('MULTIPLY', edge, N.step(N.noise(9, 5, .75), .36, .62)), wear_amt)
        col = N.mix(w, col, lin(wear))
        if not metal:
            fl = N.math('MULTIPLY', N.step(N.noise(6.5, 8, .8), .7, .73), wear_amt * .45)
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
    N.put(N.out.inputs[0], p.outputs[0])
    m.diffuse_color = (*base, 1); m['base'] = list(base)
    return m


def glow(name, col, strength, edge_col=None):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    N = Net(name)
    e = N.n('Emission'); N.put(e.inputs[0], lin(col)); N.put(e.inputs[1], strength)
    if edge_col:
        lw = N.n('LayerWeight'); lw.inputs[0].default_value = .35
        N.put(e.inputs[0], N.mix(N.step(lw.outputs[1], .1, .75), lin(col), lin(edge_col)))
    N.put(N.out.inputs[0], e.outputs[0]); N.m['base'] = list(lin(col)); N.m['emit'] = strength
    return N.m


def glass(name, tint=(205, 215, 230), rough=.03, frost=0.0, reflect=1.0, dust=.035, sky=(210, 206, 232), slant=0.0,
          slant_col=(96, 100, 156)):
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
    if slant:                                                # pale bands lying across the pane: the sky, cut by the roofs opposite
        xyz = N.n('SeparateXYZ'); N.put(xyz.inputs[0], N.pos())
        q = N.math('FRACT', N.math('MULTIPLY', N.math('SUBTRACT', xyz.outputs[2], N.math('MULTIPLY', xyz.outputs[1], -.75)), .62))
        band = N.math('MULTIPLY', N.step(q, .26, .40), N.step(q, .74, .60))
        em = N.n('Emission'); N.put(em.inputs[0], lin(slant_col)); ms = N.n('MixShader')
        N.put(ms.inputs[0], N.math('MULTIPLY', band, slant)); N.put(ms.inputs[1], last); N.put(ms.inputs[2], em.outputs[0]); last = ms.outputs[0]
    N.put(N.out.inputs[0], last); N.m['base'] = list(lin(tint)); N.m['glass'] = .25 + .6 * frost
    return N.m


def stain(name, col=(14, 15, 24), k=.7):
    """Run-off on a wall, a thin film: strongest at its head (attribute edge), torn into threads as it goes down."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    N = Net(name); a = N.attr('edge')
    th = N.noise(16, 4, .65, (1, 1, .045)); br = N.noise(46, 3, .6, (1, 1, .03))
    f = N.math('MULTIPLY', N.math('MULTIPLY', a, a), N.step(N.math('ADD', N.math('MULTIPLY', th, .7), N.math('MULTIPLY', br, .3)), .40, .62))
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
class Geo:
    """Pieces gathered by material, then laid down as one mesh a material. Coordinates go through the matrix on top."""

    def __init__(self, name, seed=3):
        self.name, self.d, self.M, self.stack, self.rnd = name, {}, Matrix(), [], random.Random(seed)
        self.mats = {}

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

    def tube(self, mat, pts, r, seg=10, closed=False, pv=None, caps=True, flat=1.0):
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
        sm = [True] * len(fs)
        if caps and not closed:
            o = len(vs); vs += vs[:seg] + vs[(n - 1) * seg:n * seg]
            fs += [tuple(range(o + seg - 1, o - 1, -1)), tuple(range(o + seg, o + 2 * seg))]; sm += [False, False]
        self.add(mat, vs, fs, None, sm, pv)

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


def light(coll, name, kind, loc, energy, col, size=.1, to=None, spot=None, size_y=None):
    li = bpy.data.lights.new(name, kind); li.energy = energy; li.color = lin(col)
    if kind == 'AREA':
        li.size = size
        if size_y:
            li.shape = 'RECTANGLE'; li.size_y = size_y
    else:
        li.shadow_soft_size = size
    if spot:
        li.spot_size = math.radians(spot); li.spot_blend = .7
    ob = bpy.data.objects.new(name, li); ob.location = loc
    if to is not None:
        ob.rotation_euler = (Vector(to) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    if kind == 'AREA':
        ob.visible_glossy = ob.visible_camera = False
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
    bpy.ops.wm.read_factory_settings(use_empty=True)
    c = bpy.data.collections.new('part'); bpy.context.scene.collection.children.link(c)
    return c


def dusk(strength=1.0):
    """The painting's sky: mauve above, rose and coral low beyond the street's end; a soft cool fill from the open sky."""
    sc = bpy.context.scene; w = bpy.data.worlds.new('dusk'); sc.world = w; w.use_nodes = True
    t = w.node_tree; t.nodes.clear()
    new = t.nodes.new; link = t.links.new
    co = new('ShaderNodeTexCoord'); sep = new('ShaderNodeSeparateXYZ'); link(co.outputs['Generated'], sep.inputs[0])
    ramp = new('ShaderNodeValToRGB'); up = new('ShaderNodeMapRange'); link(sep.outputs[2], up.inputs[0]); up.inputs[1].default_value = -1; link(up.outputs[0], ramp.inputs[0])
    el = ramp.color_ramp.elements
    for i, (p, c) in enumerate([(0, (30, 26, 50)), (.44, (66, 44, 78)), (.50, (196, 84, 96)), (.53, (235, 98, 100)), (.62, (186, 80, 104)),
                                (.71, (120, 66, 104)), (.81, (78, 58, 104)), (1, (50, 48, 96))]):
        e = el[i] if i < 2 else el.new(p)
        e.position = p; e.color = (*lin(c), 1)
    cool = new('ShaderNodeValToRGB'); link(sep.outputs[2], cool.inputs[0])
    ce = cool.color_ramp.elements
    ce[0].color = (*lin((52, 48, 82)), 1); ce[1].color = (*lin((66, 68, 128)), 1)
    mr = new('ShaderNodeMapRange'); link(sep.outputs[1], mr.inputs[0]); mr.inputs[1].default_value = -.5; mr.inputs[2].default_value = .7
    mx = new('ShaderNodeMix'); mx.data_type = 'RGBA'; link(mr.outputs[0], mx.inputs[0])
    link(cool.outputs[0], mx.inputs[6]); link(ramp.outputs[0], mx.inputs[7])
    lp = new('ShaderNodeLightPath'); soft = new('ShaderNodeMix'); soft.data_type = 'RGBA'     # what the street gets of it
    away = new('ShaderNodeMath'); away.operation = 'SUBTRACT'; away.inputs[0].default_value = 1; link(lp.outputs['Is Camera Ray'], away.inputs[1])
    link(away.outputs[0], soft.inputs[0]); link(mx.outputs[2], soft.inputs[6])
    cl = new('ShaderNodeMix'); cl.data_type = 'RGBA'; cl.inputs[0].default_value = .22
    link(cool.outputs[0], cl.inputs[6]); link(mx.outputs[2], cl.inputs[7]); link(cl.outputs[2], soft.inputs[7])
    bg = new('ShaderNodeBackground'); link(soft.outputs[2], bg.inputs[0]); bg.inputs[1].default_value = strength
    out = new('ShaderNodeOutputWorld'); link(bg.outputs[0], out.inputs[0])


def lamps():
    """The pictures' own lamps: a cool key from the open sky over the street, a rose rim from its far end, a fill behind."""
    c = bpy.context.scene.collection
    light(c, 'key', 'AREA', (-10, 8, 15), 3300, (170, 186, 236), 6, to=(6, 15, 4))
    light(c, 'sunset', 'AREA', (4.5, 44, 9), 17000, (255, 140, 118), 5, to=(6.5, 16, 5))
    light(c, 'behind', 'AREA', (25, 9, 17), 5200, (166, 176, 238), 6, to=(8, 15, 4))


def setup(samples=48, size=(960, 540), exposure=0.0):
    sc = bpy.context.scene; sc.render.engine = 'CYCLES'; c = sc.cycles
    c.device = 'CPU'; c.samples = samples; c.use_adaptive_sampling = True; c.adaptive_threshold = .04
    c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'; c.max_bounces = 7; c.diffuse_bounces = 3
    c.glossy_bounces = 3; c.transparent_max_bounces = 10; c.sample_clamp_indirect = 4; c.caustics_reflective = False
    c.caustics_refractive = False
    sc.render.use_persistent_data = True
    sc.render.resolution_x, sc.render.resolution_y = size; sc.render.resolution_percentage = 100
    sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'; sc.view_settings.exposure = exposure
    sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGB'


def painting_camera():
    cd = bpy.data.cameras.new('eye'); cd.sensor_width = 36; cd.lens = F / W * 36
    cd.shift_x = (W / 2 - CX) / W; cd.shift_y = (CY - H / 2) / W; cd.clip_end = 300
    ob = bpy.data.objects.new('eye', cd); ob.location = (0, 0, EYE); ob.rotation_euler = (math.pi / 2, 0, 0)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def camera(loc, to, lens=35):
    cd = bpy.data.cameras.new('cam'); cd.lens = lens; cd.clip_end = 300
    ob = bpy.data.objects.new('cam', cd); ob.location = loc
    ob.rotation_euler = (Vector(to) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    bpy.context.scene.collection.objects.link(ob)
    return ob


def shoot(cam, path, box=None, zoom=1):
    """One picture. box: the painting's crop (x0, y0, x1, y1), zoom times its size."""
    sc = bpy.context.scene; sc.camera = cam; r = sc.render; keep = (r.resolution_x, r.resolution_y)
    if box:
        r.resolution_x, r.resolution_y = W * zoom, H * zoom
        r.use_border = r.use_crop_to_border = True
        r.border_min_x, r.border_max_x = box[0] / W, box[2] / W
        r.border_min_y, r.border_max_y = 1 - box[3] / H, 1 - box[1] / H
    r.filepath = path; bpy.ops.render.render(write_still=True)
    r.use_border = False; r.resolution_x, r.resolution_y = keep


def args():
    return sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []


def opt(name, default=None):
    a = args()
    return a[a.index(name) + 1] if name in a else default


def plinth(box, curb=None, joint=.5):
    """The ground a piece stands on in its pictures: a cut block of the street, slabs, a curb stone, the road by it."""
    x0, x1, y0, y1 = box
    c = bpy.data.collections.new('stage'); bpy.context.scene.collection.children.link(c); g = Geo('stage', 5)
    s = pbr('s_slab', (96, 92, 100), (74, 72, 84), rough=.55, rough_var=.4, streak=0, grime=.2, damp=.2, bump=.25,
            wear=(130, 126, 130), tone=.3)
    a = pbr('s_road', (52, 52, 64), (40, 40, 52), rough=.38, rough_var=.45, streak=0, grime=0, bump=.4, grain=90)
    e = pbr('s_earth', (58, 52, 66), (44, 40, 54), rough=.95, streak=.3, grime=.3, bump=.5, wear=(96, 90, 100))
    g.box(e, (x0 + .02, y0 + .02, -.42), (x1 - .02, y1 - .02, -.08), .02)
    cx = curb if curb is not None else x0
    if curb is not None:
        g.box(a, (x0, y0, -.10), (cx, y1, 0), .012)
        n = max(1, round(y1 - y0))
        for j in range(n):
            g.box(s, (cx, y0 + (y1 - y0) * j / n + .003, -.08), (cx + .17, y0 + (y1 - y0) * (j + 1) / n - .003, .155), .012, jit=.001)
        cx += .172
    g.box(e, (cx, y0 + .004, -.10), (x1 - .004, y1 - .004, .10), .004)
    nx, ny = max(1, round((x1 - cx) / joint)), max(1, round((y1 - y0) / joint))
    for i in range(nx):
        for j in range(ny):
            g.box(s, (cx + (x1 - cx) * i / nx + .002, y0 + (y1 - y0) * j / ny + .002, .09), (cx + (x1 - cx) * (i + 1) / nx - .002, y0 + (y1 - y0) * (j + 1) / ny - .002, .15), .005, jit=.001)
    g.lay(c)
    return c
