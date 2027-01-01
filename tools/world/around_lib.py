"""The houses, walls, trees and grounds that go on AROUND the painted street (behind.py, crossing_left.py, crossing_right.py,
backyards.py): builders over the shared kit's own materials and its Build, lighter than the kit's generators (a whole house
with its tiles, its closed windows and one lit room is 6 000 to 12 000 triangles) so that some forty houses fit the page.

Frames, as in the kit: a house stands at its front's middle, on the ground, its front towards -Y, X its width, and goes back
to y = +d; done(at, face) puts it. A wall's frame T: u along it (from its middle), z up, the street on the side of -y.
Real volumes only: a lit window has a small furnished room behind it, a dark one its drawn curtain or its paper screen.
"""
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
WALK, XR, XL, FAR = .15, 4.62, -5.45, 9.0
LIGHT = [False]                                      # (on for the arms and the yards: thin timbers without their bevels, trees with fewer sides)
I4 = Matrix()
T_ = Matrix.Translation


def Rz(a):
    return Matrix.Rotation(math.radians(a), 4, 'Z')


def Rx(a):
    return Matrix.Rotation(math.radians(a), 4, 'X')


def Ry(a):
    return Matrix.Rotation(math.radians(a), 4, 'Y')


# ---------------------------------------------------------------- the materials: the kit's, a few tones of each
_M = {}


def mat(k):
    """the palette, each material made once: k a key of PAL"""
    if k not in _M or _M[k].name not in bpy.data.materials:
        _M[k] = PAL[k]()
        if k in ('washi', 'glow', 'lamp_glow'):                                  # (found by the rays that meet them: no sample taken from the street's lamps)
            _M[k] = _M[k].copy()
            _M[k].cycles.emission_sampling = 'NONE'
        if k in STROKES and not _M[k].get('brushed'):
            _M[k] = brushed(_M[k].copy(), *STROKES[k])
            _M[k]['brushed'] = True                                              # (its name stays the kit's: kit_plaster.001...)
    return _M[k]


def _wood(c, **kw):
    return lambda: kit.aged_boards(c, **{**dict(tone=.55, streaks=.5, splash=.6), **kw})


def _paint(c, **kw):
    return lambda: kit.painted_wood(c, **kw)


STROKES = {                                          # (how strong the brush shows, its stroke's length over its width)
    **{k: (1.0, 7) for k in ('cream', 'white', 'ochre', 'rose', 'mist', 'earth', 'concrete', 'block', 'paper')},
    **{k: (.85, 4) for k in ('base', 'stone', 'stone_dark', 'granite', 'paver', 'gravel', 'soil', 'moss')},
    **{k: (.75, 9) for k in ('tin', 'tin_red', 'tin_green', 'shutter', 'shutter_b', 'shutter_g', 'white_metal', 'steel', 'rail_white', 'pvc', 'glass_dark')},
    **{k: (.55, 5) for k in ('tile', 'tile_blue', 'tile_brown', 'navy', 'rust', 'green_wood', 'grey', 'brown', 'smoke', 'post', 'beam', 'pale', 'curtain', 'curtain_b', 'curtain_r', 'linen', 'indigo')},
}


def brushed(m, strength, long):
    """the accepted oden front's hand laid over a material of the kit: broad patches, a middle mottling and long soft strokes, all
    multiplied in its colour (never a noise at the grain of a photograph), a little of the evening's mauve in the darker patches"""
    nt = m.node_tree
    b = next((n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'), None)
    if b is None or not b.inputs['Base Color'].links:
        return m
    g = kit.Nodes(nt)
    src = b.inputs['Base Color'].links[0].from_socket
    p = g.n('ShaderNodeNewGeometry').outputs['Position']
    warp = g.n('ShaderNodeTexNoise', {'Vector': p, 'Scale': 1.3, 'Detail': 2.0}).outputs[1]
    q = g.v('ADD', p, g.v('SCALE', warp, .35))
    span = lambda x, lo, hi: g.step(x, .30, .70, 1 + (lo - 1) * strength, 1 + (hi - 1) * strength)
    big = g.noise(q, 1.1, 4, .6)
    mid = g.noise(q, 4.5, 4, .6)
    w = 26.0
    lie = g.noise(g.v('MULTIPLY', q, (w / long, w / long, w)), 1.0, 3, .55)
    up = g.noise(g.v('MULTIPLY', q, (w, w, w / long)), 1.0, 3, .55)
    stroke = g.mix(g.step(g.noise(q, .8, 2), .42, .58), lie, up)
    k = g.m('MULTIPLY', g.m('MULTIPLY', span(big, .70, 1.20), span(mid, .84, 1.14)), span(g.sep(stroke)[0], .94, 1.05))                     # (faint: the page lays its own fine grain)
    c = g.v('SCALE', src, k)
    c = g.mix(g.step(big, .55, .25, 0.0, .30 * strength), c, g.v('MULTIPLY', c, (.86, .80, 1.22)))
    nt.links.new(c, b.inputs['Base Color'])
    return m


def veiled(m, far=116.0, k=(.5, .62)):
    """the evening's haze for what stands further than the scene's own mist reaches (it stops at 116 m): the same colour, in the
    material, from there on"""
    m = m.copy()
    g = kit.Nodes(m.node_tree)
    out = next(n for n in m.node_tree.nodes if n.type == 'OUTPUT_MATERIAL')
    src = out.inputs[0].links[0].from_socket
    d = g.n('ShaderNodeCameraData').outputs['View Distance']
    f = g.m('MULTIPLY', g.m('GREATER_THAN', d, far - .01), g.step(d, far, far + 60, *k))
    em = g.n('ShaderNodeEmission', {'Color': tuple(kit.display_to_scene((.37, .25, .37)))}).outputs[0]
    m.node_tree.links.new(g.n('ShaderNodeMixShader', {0: f, 1: src, 2: em}).outputs[0], out.inputs[0])
    return m


PAL = {
    # boards: brown, smoke, grey, blue black, the red house's faded red
    'brown': _wood('#5c4034'), 'smoke': _wood('#3c3236'), 'grey': _wood('#74686a'), 'navy': _paint('#3a4056'),
    'rust': _paint('#8a4438'), 'post': _wood('#33282a', tone=.3), 'pale': _wood('#8a7462', tone=.4), 'green_wood': _paint('#45584c'),
    'beam': _wood('#48383a', tone=.3), 'new': _wood('#a07c58', tone=.35),
    # walls
    'cream': lambda: kit.plaster('#c2b49a', streaks=.75, splash=.8), 'white': lambda: kit.plaster('#c9c4c2', streaks=.7, splash=.8),
    'ochre': lambda: kit.plaster('#a8825a', streaks=.6, splash=.8), 'rose': lambda: kit.plaster('#a87c74', streaks=.7, splash=.8),
    'mist': lambda: kit.plaster('#8c93a2', streaks=.8, splash=.8), 'earth': lambda: kit.plaster('#94765a', streaks=.8, splash=.9, bump=.9),
    'concrete': lambda: kit.concrete('#7c7a82'), 'block': lambda: kit.concrete('#8a8688', tone=.35), 'base': lambda: kit.stone('#6a666c'),
    'tin': lambda: kit.corrugated_metal('#5c6a72'), 'tin_red': lambda: kit.corrugated_metal('#7a4038'), 'tin_green': lambda: kit.corrugated_metal('#4c6258'),
    # roofs
    'tile': lambda: kit.kawara(), 'tile_blue': lambda: kit.kawara('#4a5c80'), 'tile_brown': lambda: kit.kawara('#74584e', metal=.2),
    'copper': lambda: kit.painted_metal('#4e6e62', grime=.9, streaks=.6, wear_metal=.2, rough=.6),
    # stones and grounds
    'stone': lambda: kit.stone('#77737a'), 'stone_dark': lambda: kit.stone('#56535c'), 'granite': lambda: kit.stone('#8c888e', grime=.8),
    'gravel': lambda: kit.stone('#6e675f', bump=1.0, vary=.6, rough=.9), 'soil': lambda: kit.concrete('#40342c', bump=1.0, streaks=0),
    'moss': lambda: kit.concrete('#4a5238', bump=1.0, streaks=0, vary=.45), 'asphalt': lambda: kit.asphalt('#34364a', wet=.55, puddles=.12),
    'road_paint': lambda: kit.painted_metal('#a8a6ae', rough=.7, flakes=.75, wear_col=(.05, .05, .07), wear_metal=0, coat=0, grime=.9),
    'paver': lambda: kit.stone('#5e5a66', tone=.5, rough=.5),
    # metals, paper, cloth
    'steel': lambda: kit.painted_metal('#4a5260'), 'zinc': lambda: kit.galvanised(), 'iron': lambda: kit.painted_metal('#2c2c34'),
    'shutter': lambda: kit.painted_metal('#6a7480', streaks=.8, grime=.8, flakes=.12, wear_metal=.3, wear_col=(.12, .06, .04)),
    'shutter_b': lambda: kit.painted_metal('#7a5a4c', streaks=.8, grime=.8, flakes=.15, wear_metal=.3, wear_col=(.12, .06, .04)),
    'shutter_g': lambda: kit.painted_metal('#56685c', streaks=.8, grime=.8, flakes=.12, wear_metal=.3, wear_col=(.12, .06, .04)),
    'rail_white': lambda: kit.painted_metal('#cfcad0', grime=.5, streaks=.4, wear=.25), 'white_metal': lambda: kit.painted_metal('#b8b6ae', grime=.9, streaks=.6), 'pvc': lambda: kit.plastic('#8a8a90', streaks=.5),
    'rubber': lambda: kit.rubber(), 'brass': lambda: kit.bare_metal('#8a7044'), 'terra': lambda: kit.ceramic('#7a4434', coat=.1, rough=.7),
    'glaze': lambda: kit.ceramic('#3a5068', coat=.5), 'porcelain': lambda: kit.ceramic('#c8c2b8'),
    'paper': lambda: kit.plaster('#c6b898', streaks=0, splash=0, grime=.5, bump=.1, thin=.25), 'glass': lambda: kit.glass(),
    'frost': lambda: kit.glass(kind='frosted'), 'curtain': lambda: kit.fabric('#8c7c6c', thin=.3), 'curtain_b': lambda: kit.fabric('#5c6880', thin=.3),
    'curtain_r': lambda: kit.fabric('#8e5650', thin=.3), 'linen': lambda: kit.fabric('#b8b2b0', thin=.3), 'indigo': lambda: kit.fabric('#2c3a5c', thin=.2),
    'glass_dark': lambda: kit.painted_metal('#20242e', rough=.12, wear=0, grime=.4, streaks=.3), 'void': lambda: kit.plaster('#171418', streaks=0, splash=0, grime=0, bump=0), 'ink': lambda: kit.painted_metal('#1a1618', wear=.2),
    'straw': lambda: kit.surface('straw', kit.hexcol('#a8905c'), grain='wood', rough=.95, vary=.4, wear=0, streaks=0, splash=0, tone=.6),
    'vermilion': lambda: kit.painted_wood('#b8402a', under='#5a4038', flakes=.10, streaks=.6, tone=.25, splash=.9, wear=.3),
    'bamboo': lambda: kit.surface('bamboo', kit.hexcol('#7c7448'), grain='brushed', rough=.5, vary=.3, tone=.7, streaks=.2),
    # inside
    'in_wall': lambda: kit.plaster('#c0a070', streaks=0, splash=0, grime=.3), 'in_floor': lambda: kit.varnished_wood('#8a5e38', streaks=0, splash=0),
    'in_wood': lambda: kit.varnished_wood('#6a4428', streaks=0, splash=0), 'in_green': lambda: kit.cardboard('#5a7a5a'),
    'in_red': lambda: kit.cardboard('#a04a3a'), 'in_blue': lambda: kit.cardboard('#4a6a8a'), 'in_cream': lambda: kit.cardboard('#d8c8a0'),
    'glow': lambda: kit.emissive('#ffd59a', 2.0), 'lamp_glow': lambda: kit.emissive('#ffc8a8', 1.6), 'washi': lambda: kit.washi('#f0a860', .8, ends=(.05, .7)),
    # leaves
    'pine': lambda: kit.leaf('#4a6450', tone=1.0), 'cedar': lambda: kit.leaf('#2c3c36', tone=1.0), 'green': lambda: kit.leaf('#4a5e38', tone=1.0),
    'bushy': lambda: kit.leaf('#3a4c34', tone=1.0), 'maple': lambda: kit.leaf('#a8382a', tone=1.1, thin=.45), 'blossom': lambda: kit.leaf('#e0a0b0', tone=.7, thin=.45),
    'hill': lambda: veiled(kit.leaf('#26322e', tone=.8, thin=.1)), 'hill_green': lambda: veiled(kit.leaf('#3a4c34', tone=1.0)), 'hill_red': lambda: veiled(kit.leaf('#7a3a30', tone=1.0)),
    'maple_heart': lambda: kit.leaf('#5a221c', tone=.8, thin=.1), 'blossom_heart': lambda: kit.leaf('#9a6c7c', tone=.8, thin=.1), 'azalea_heart': lambda: kit.leaf('#4c2c38', tone=.8, thin=.1),
    'azalea': lambda: kit.leaf('#b04a6c', tone=.8), 'grass': lambda: kit.leaf('#5a6440', tone=1.0), 'bark': lambda: kit.aged_boards('#4c3e3a', splash=.3, streaks=0),
    'bark_c': lambda: kit.aged_boards('#5a464a', splash=.3, streaks=0), 'dark_leaf': lambda: kit.leaf('#26322e', tone=.8, thin=.1),
}


# ---------------------------------------------------------------- the builder
def _slab_tpl():
    V, F, ax, sg = [], [], [], []
    for a in range(3):
        o = [i for i in range(3) if i != a]
        for s in (-1, 1):
            q = []
            for p, r in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                c = [0, 0, 0]
                c[a], c[o[0]], c[o[1]] = s, p, r
                q.append(c)
            n = np.cross(np.subtract(q[1], q[0]), np.subtract(q[2], q[0]))
            if n[a] * s < 0:
                q = q[::-1]
            F.append([len(V) + i for i in range(4)])
            V += q
            ax.append(a)
            sg.append(s)
    return np.array(V, float), F, ax, sg


_SL = _slab_tpl()
_SIDE = {'x0': (0, -1), 'x1': (0, 1), 'y0': (1, -1), 'y1': (1, 1), 'z0': (2, -1), 'z1': (2, 1)}


class B(kit.Build):
    """the kit's builder, with sharp 12-triangle blocks (slab) beside its bevelled ones (box, 44 triangles)"""

    def slab(self, x0, x1, y0, y1, z0, z1, m_, m=None, tone=None, along=None, skip='', jit=0.0):
        """a plain block; skip: the faces nobody sees, among 'x0 x1 y0 y1 z0 z1'"""
        lo, hi = np.minimum((x0, y0, z0), (x1, y1, z1)).astype(float), np.maximum((x0, y0, z0), (x1, y1, z1)).astype(float)
        h, c = (hi - lo) / 2, (hi + lo) / 2
        V, F, ax, sg = _SL
        gone = {_SIDE[s] for s in skip.split()}
        keep = [i for i in range(6) if (ax[i], sg[i]) not in gone]
        v = np.concatenate([V[4 * i:4 * i + 4] for i in keep]) * h
        a = int(np.argmax(h)) if along is None else along
        o = [0, 1] if a == 2 else [i for i in range(3) if i != a]
        kc = np.stack([v[:, a], v[:, o[0]], v[:, o[1]]], 1)
        faces, n, e = [], [], []
        for k, i in enumerate(keep):
            faces.append([4 * k + j for j in range(4)])
            nr = [0, 0, 0]
            nr[ax[i]] = sg[i]
            n += [nr] * 4
            u, w = [j for j in range(3) if j != ax[i]]
            q = v[4 * k:4 * k + 4]
            e.append(np.stack([q[:, u] + h[u], h[u] - q[:, u], q[:, w] + h[w], h[w] - q[:, w]], 1))
        f2 = [list(np.array(f)) for f in faces]
        if F[0] != [0, 1, 2, 3]:
            f2 = faces
        v = v + c
        if jit:
            v = v + np.array([self.r.uniform(-jit, jit) for _ in range(3)])
        self.add(v, f2, mat(m_) if isinstance(m_, str) else m_, n, kc, np.concatenate(e), m=m, tone=tone)

    def bar(self, x0, x1, y0, y1, z0, z1, m_, bevel=.006, m=None, tone=None, along=None, jit=0.0):
        """a bevelled timber, for what one's hand could touch"""
        if LIGHT[0] and bevel < .014:
            return self.slab(x0, x1, y0, y1, z0, z1, m_, m, tone, along, jit=jit)
        self.box(x0, x1, y0, y1, z0, z1, mat(m_) if isinstance(m_, str) else m_, bevel, jit, along, m, tone)

    def poly(self, pts, m_, m=None, tone=None):
        """a flat face, its points in order (counter-clockwise from its front)"""
        self.add(pts, [list(range(len(pts)))], mat(m_) if isinstance(m_, str) else m_, m=m, tone=tone)

    def hexa(self, v, m_, m=None, tone=None):
        """a convex block from its 8 corners (4 below, 4 above them, both rounds in the same order)"""
        v = np.asarray(v, float)
        c, F = v.mean(0), []
        for f in ([0, 1, 2, 3], [4, 5, 6, 7], [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]):
            p = v[f]
            F.append(f if np.cross(p[1] - p[0], p[2] - p[0]) @ (p.mean(0) - c) > 0 else f[::-1])
        self.add(v, F, mat(m_) if isinstance(m_, str) else m_, m=m, tone=tone)

    def leaves(self, P, size, m_, up=None, tone=None, long=None, seed=0):
        """one leaf (a folded lozenge, 2 triangles) at each point of P (k, 3), turned at random, its tone drawn; up: how
        much they lie flat (0 any way, 1 level)"""
        r = np.random.default_rng(int(self.r.random() * 1e9) + seed)
        P = np.asarray(P, float).reshape(-1, 3)
        k = len(P)
        if not k:
            return
        d = r.normal(size=(k, 3))
        d[:, 2] *= 1 - .8 * (up or 0)
        d /= np.linalg.norm(d, axis=1, keepdims=True)
        t = r.normal(size=(k, 3))
        if up:
            t = t * (1 - up) + np.array([0, 0, 1.5]) * up
        n = np.cross(d, np.cross(t, d))
        n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
        s = np.cross(d, n)
        L = (size * r.uniform(.7, 1.3, k))[:, None]
        long = long or (1.25 if m_ in ('blossom', 'azalea') else 1.75)        # (petals in tufts; leaves longer than wide)
        L = L * (1.35 / long) ** .5
        v = np.stack([P - d * L * long / 2, P + s * L / 2 + n * L * .16, P + d * L * long / 2, P - s * L / 2 + n * L * .16], 1)
        faces = (np.arange(k)[:, None] * 4 + np.arange(4)).tolist()
        tn = np.repeat(r.random(k) if tone is None else np.clip(np.asarray(tone) + r.uniform(-.25, .25, k), 0, 1), 4)
        self.add(v.reshape(-1, 3), faces, mat(m_) if isinstance(m_, str) else m_, np.repeat(n, 4, 0), np.tile([[0, 0, 0.]], (4 * k, 1)))
        self.T[-1] = tn

    def done(self, at=(0, 0, 0), face='-Y', coll=None, tilt=(0, 0)):
        return super().done(at, face, coll, tilt)


def tris(obs):
    n = 0
    for o in obs:
        if o.type == 'MESH':
            n += sum(len(p.vertices) - 2 for p in o.data.polygons)
    return n


# ---------------------------------------------------------------- walls
def sides(w, d):
    """the four walls' frames of a w x d house"""
    return {'front': I4.copy(), 'back': T_((0, d, 0)) @ Rz(180), 'left': T_((-w / 2, d / 2, 0)) @ Rz(-90), 'right': T_((w / 2, d / 2, 0)) @ Rz(90)}


def _minus(a, b, holes):
    return kit._spans(a, b, holes)


def wall(b, T, u0, u1, z0, top, holes=(), style='lap', m_='brown', w=None, batten=None, backed=True, fine=True):
    """a wall from u0 to u1, z0 up to top (a height or f(u)); holes [(u0, z0, u1, z1), ...].
    style 'lap' (weatherboards), 'vert' (upright boards, battens if given), 'plain' (plaster, concrete), 'tin' (ribbed steel); fine: with the
    boards' undersides and butts, where one walks"""
    f = top if callable(top) else (lambda u: top)
    zt = max(f(u) for u in np.linspace(u0, u1, 41))
    hs = [h for h in holes if h[2] > u0 and h[0] < u1]
    r = b.r
    if style == 'plain':
        us = sorted({u0, u1} | {min(max(v, u0), u1) for h in hs for v in (h[0], h[2])} | ({0.0} if callable(top) and u0 < 0 < u1 else set()))
        for a, c in zip(us, us[1:]):
            if c - a < 1e-4:
                continue
            for za, zb in _minus(z0, zt, [(h[1], h[3]) for h in hs if h[0] < c - 1e-4 and h[2] > a + 1e-4]):
                ta, tc = min(zb, f(a)), min(zb, f(c))
                if max(ta, tc) <= za + .002:
                    continue
                b.poly([(a, 0, za), (c, 0, za), (c, 0, max(za, tc)), (a, 0, max(za, ta))], m_, T, tone=.5)
        return
    if style == 'lap':
        w = w or (.17 if fine else .20)
        n = max(1, round((zt - z0) / w))
        w = (zt - z0) / n
        grid = np.linspace(u0, u1, 161)
        for i in range(n):
            a, c = z0 + i * w, z0 + (i + 1) * w
            ok = grid[[f(u) > a + w * .45 for u in grid]]
            if not len(ok):
                continue
            x0, x1 = (ok[0], ok[-1]) if callable(top) else (u0, u1)
            cuts = [(h[0], h[2]) for h in hs if h[1] < c - .02 and h[3] > a + .02]
            for p, q in _minus(x0, x1, cuts):
                k = max(1, round((q - p) / (2.3 if fine else 4)))
                e = [p] + [p + (q - p) * (s + r.uniform(-.3, .3)) / k for s in range(1, k)] + [q]
                for p0, p1 in zip(e, e[1:]):
                    o = .020 + r.uniform(0, .004)
                    v = [(p0 + .001, -o, a), (p1 - .001, -o, a), (p1 - .001, -.003, c + .006), (p0 + .001, -.003, c + .006), (p0 + .001, 0, a), (p1 - .001, 0, a)]
                    kc = [(x, y, z) for x, y, z in v]
                    L = p1 - p0
                    ed = [(0, L, 0, w), (L, 0, 0, w), (L, 0, w, .01), (0, L, w, .01)] + [(0, L, 0, 0)] * 4
                    b.add(v, [[0, 1, 2, 3], [4, 5, 1, 0]][:2 if fine else 1], mat(m_), kc=kc, edge=np.array(ed, float)[:8 if fine else 4], m=T)
        return
    if style == 'vert':
        w = w or .18
        n = max(1, round((u1 - u0) / w))
        w = (u1 - u0) / n
        for i in range(n):
            p, q = u0 + i * w, u0 + (i + 1) * w
            tn, o = r.random(), r.uniform(0, .006)
            for za, zb in _minus(z0, zt, [(h[1], h[3]) for h in hs if h[0] < q - .02 and h[2] > p + .02]):
                tp, tq = min(zb, f(p)), min(zb, f(q))
                if max(tp, tq) <= za + .01:
                    continue
                v = [(p + .002, -o, za), (q - .002, -o, za), (q - .002, -o, max(tq, za)), (p + .002, -o, max(tp, za)), (p + .002, .02, za), (q - .002, .02, za),
                     (q - .002, .02, max(tq, za)), (p + .002, .02, max(tp, za))]
                kc = [(z, x, y) for x, y, z in v]
                H = zb - za
                ed = [(0, w, 0, H), (w, 0, 0, H), (w, 0, H, 0), (0, w, H, 0)] + [(0, 0, FAR, FAR)] * 8
                b.add(v, [[0, 1, 2, 3], [1, 5, 6, 2], [4, 0, 3, 7]][:3 if fine else 1], mat(m_), kc=kc, edge=np.array(ed, float)[:12 if fine else 4], m=T, tone=tn)
                if batten and fine:
                    b.slab(q - .018, q + .018, -.022, 0, za, min(zb, f(q)), batten, m=T, skip='y1 z0', along=2)
        if backed:
            wall(b, T @ T_((0, .018, 0)), u0, u1, z0, top, holes, 'plain', 'void')
        return
    if style == 'tin':
        w = w or (.10 if fine and not LIGHT[0] else .15 if fine else .26)
        n = max(1, round((u1 - u0) / w))
        w = (u1 - u0) / n
        for i in range(n):
            p, q = u0 + i * w, u0 + (i + 1) * w
            for za, zb in _minus(z0, zt, [(h[1], h[3]) for h in hs if h[0] < q - .02 and h[2] > p + .02]):
                t0, t1 = min(zb, f(p)), min(zb, f(q))
                if min(t0, t1) <= za + .01:
                    continue
                xs, ys = (p, p + w * .25, p + w * .5, p + w * .75, q), (0, -.014, 0, .010, 0)
                v = [(x, y, za) for x, y in zip(xs, ys)] + [(x, y, t0 + (t1 - t0) * (x - p) / w) for x, y in zip(xs, ys)]
                if not fine or LIGHT[0]:                                 # (a plain fold)
                    v = [v[i] for i in (0, 1, 3, 4, 5, 6, 8, 9)]
                    b.add(v, [[j, j + 1, j + 5, j + 4] for j in range(3)], mat(m_), m=T, smooth=True, tone=.5)
                    continue
                b.add(v, [[j, j + 1, j + 6, j + 5] for j in range(4)], mat(m_), m=T, smooth=True, tone=.5)


def timber(b, T, us, zs, u0, u1, z0, z1, m_='post', w=.12, o=.025):
    """the frame showing on a plaster wall: posts at us, rails at zs"""
    for u in us:
        b.slab(u - w / 2, u + w / 2, -o, .01, z0, z1, m_, T, skip='y1', along=2)
    for z in zs:
        b.slab(u0, u1, -o * .9, .01, z - w / 2, z + w / 2, m_, T, skip='y1', along=0)


# ---------------------------------------------------------------- a small lit room
def small_room(b, T, h, d=2.0, kind=0, watts=26.0, floor=None, wall_='in_wall', col=(1.0, .60, .28)):
    """behind the opening h (u0, z0, u1, z1) of the wall T: floor, three walls, a ceiling, furniture, a hanging lamp"""
    r = b.r
    u0, z0, u1, z1 = h
    zf = floor if floor is not None else z0 - (.75 if z1 - z0 < 1.5 else .05)
    a, c, zt = u0 - .35, u1 + .35, max(z1 + .12, zf + 2.25)
    y0 = .13
    S = lambda *q, **k: b.slab(*q, **{**dict(m=T), **k})
    S(a, c, y0, d, zf - .03, zf, 'in_floor', skip='z0')
    S(a, c, d, d + .03, zf, zt, wall_, skip='y1')
    S(a - .03, a, y0, d, zf, zt, wall_, skip='x0')
    S(c, c + .03, y0, d, zf, zt, wall_, skip='x1')
    S(a, c, y0, d, zt, zt + .03, 'in_cream', skip='z1')
    for p, q, e, g in ((a, u0, zf, zt), (u1, c, zf, zt), (u0, u1, zf, z0), (u0, u1, z1, zt)):       # (the inner side of its front wall)
        if q - p > .01 and g - e > .01:
            S(p, q, y0 - .03, y0, e, g, wall_, skip='y0')
    S(a, c, d - .03, d, zf, zf + .09, 'in_wood')
    S(a, c, d - .05, d, zt - .30, zt - .24, 'in_wood')
    W = c - a
    col_ = lambda: r.choice(('in_green', 'in_red', 'in_blue', 'in_cream', 'in_wood'))
    if kind in (0, 2):                                                   # shelves of books and boxes on the back wall
        s0, s1 = a + W * .52, c - .08
        for z in (zf + .75, zf + 1.1, zf + 1.45, zf + 1.8):
            S(s0, s1, d - .26, d, z, z + .025, 'in_wood')
            x = s0 + .03
            while x < s1 - .08:
                k = r.uniform(.03, .11)
                if r.random() < .8:
                    S(x, x + k - .004, d - .20, d - .04, z + .025, z + .025 + r.uniform(.14, .29), col_(), skip='y1 z0')
                x += k
        for x in (s0, s1):
            S(x - .015, x + .015, d - .26, d, zf, zf + 1.9, 'in_wood')
    if kind in (1, 2):                                                   # a chest, a vase, a picture over it
        S(a + .08, a + .95, d - .42, d, zf, zf + .82, 'in_wood')
        for i in range(3):
            S(a + .11, a + .92, d - .435, d - .42, zf + .06 + i * .25, zf + .28 + i * .25, 'in_floor', skip='y1')
        b.lathe([(0, 0), (.05, 0), (.08, .09), (.05, .18), (.03, .22), (.04, .25)], mat('glaze'), 10, m=T @ T_((a + .35, d - .22, zf + .82)))
    S(a + W * .14, a + W * .14 + .52, d - .035, d - .004, zf + 1.28, zf + 1.66, 'in_wood')
    S(a + W * .14 + .04, a + W * .14 + .48, d - .04, d - .03, zf + 1.32, zf + 1.62, r.choice(('in_blue', 'in_green', 'in_red')))
    yt = .13 + (d - .13) * .42                                           # a table, what stands on it
    xt = (a + c) / 2
    S(xt - .48, xt + .48, yt - .05, yt + .55, zf + .68, zf + .72, 'in_wood')
    for x in (-.43, .43):
        for y in (0, .5):
            S(xt + x - .025, xt + x + .025, yt + y - .025, yt + y + .025, zf, zf + .68, 'in_wood')
    for i in range(3):
        b.lathe([(0, 0), (.04, 0), (.05, .07 + .06 * (i % 2)), (0, .07 + .06 * (i % 2))], mat(('porcelain', 'glaze', 'terra')[i]), 8, m=T @ T_((xt - .3 + .28 * i, yt + .25, zf + .72)))
    zl = zt - .62                                                        # the lamp on its cord
    b.tube([(xt, yt + .2, zt), (xt, yt + .2, zl + .14)], .005, mat('ink'), 4, m=T)
    b.lathe([(.17, 0), (.10, .09), (.03, .15), (0, .16)], mat('porcelain'), 12, m=T @ T_((xt, yt + .2, zl)))
    b.lathe([(0, .0), (.06, .01), (.09, .04), (.06, .08)], mat('glow'), 10, m=T @ T_((xt, yt + .2, zl)))
    b.light(T @ Vector((xt, yt + .2, zl - .08)), watts, col, .08)


# ---------------------------------------------------------------- what fills the openings
def cloth(b, T, u0, u1, z0, z1, y, m_, folds=7, amp=.022):
    ph = b.r.uniform(0, 6)
    b.sheet(lambda u, v: (u0 + u * (u1 - u0), y + amp * np.sin(u * folds * 6.283 + ph) * (1.1 - .4 * v), z0 + v * (z1 - z0)), max(6, folds * 4), 1, mat(m_), 0, m=T)


def frame(b, T, h, m_='post', w=.055, o=.035, depth=.12, sill=True, hood=False, bev=False):
    """the four timbers of an opening, its sill, its little hood"""
    u0, z0, u1, z1 = h
    k = (lambda *q, **kw: b.bar(*q, .005, **kw)) if bev else b.slab
    k(u0 - .01, u0 + w, -o, depth, z0, z1, m_, m=T)
    k(u1 - w, u1 + .01, -o, depth, z0, z1, m_, m=T)
    k(u0 - .03, u1 + .03, -o - .01, depth, z1 - w * .6, z1 + w * .6, m_, m=T)
    k(u0 - (.05 if sill else .01), u1 + (.05 if sill else .01), -o - (.05 if sill else 0), depth, z0 - w * .5, z0 + w * .5, m_, m=T)
    if hood:
        b.slab(u0 - .12, u1 + .12, -.34, 0, 0, .025, hood if isinstance(hood, str) else m_, T @ T_((0, 0, z1 + .16)) @ Rx(14))
        for u in (u0 - .02, u1 + .02):
            b.slab(u - .015, u + .015, -.26, 0, 0, .03, m_, T @ T_((0, 0, z1 + .06)) @ Rx(-16))


def window(b, T, h, inside='curtain', m_='post', sash=2, rows=1, sill=True, hood=False, rail=False, cloth_='curtain', watts=26.0, kind=0, room=2.0, floor=None, bev=False):
    """a window in the opening h. inside: 'lit' (a room, its curtains drawn aside), 'curtain' (closed), 'shoji' (its paper
    screens closed), 'frost', 'dark' (a bare dark room)"""
    u0, z0, u1, z1 = h
    w = .05
    frame(b, T, h, m_, w, sill=sill, hood=hood, bev=bev)
    a, c, p, q = u0 + w, u1 - w, z0 + w * .5, z1 - w * .6
    if LIGHT[0] and not bev and sash > 1:                                # (a middle post instead of the two sashes)
        b.slab((a + c) / 2 - .025, (a + c) / 2 + .025, .03, .075, p, q, m_, T, skip='y1 z0 z1')
        b.slab(a, c, .045, .049, p, q, 'frost' if inside == 'frost' else 'glass', T, skip='x0 x1 z0 z1')
        sash = 0
    sw = (c - a) / max(1, sash)
    for i in range(sash):
        y = .035 + .03 * (i % 2)
        x0, x1, s = a + i * sw - (.015 if i else 0), a + (i + 1) * sw + (.015 if i < sash - 1 else 0), .035
        for e in ((x0, x0 + s, p, q), (x1 - s, x1, p, q), (x0 + s, x1 - s, p, p + s), (x0 + s, x1 - s, q - s, q)):
            b.slab(e[0], e[1], y, y + .024, e[2], e[3], m_, T, skip='y1')
        for k in range(1, rows):
            z = p + (q - p) * k / rows
            b.slab(x0 + s, x1 - s, y + .004, y + .020, z - .009, z + .009, m_, T, skip='y1')
        b.slab(x0 + s * .8, x1 - s * .8, y + .010, y + .014, p + s * .8, q - s * .8, 'frost' if inside == 'frost' else 'glass', T)
    if inside == 'lit':
        small_room(b, T, h, room, kind, watts, floor)
        cw = (c - a) * .20
        cloth(b, T, a, a + cw, p, q, .155, cloth_, 3)
        cloth(b, T, c - cw, c, p, q, .155, cloth_, 3)
    elif inside == 'curtain':
        cloth(b, T, a, c, p, q, .15, cloth_, max(4, round((c - a) * 7)))
        b.poly([(u0, .2, z0), (u1, .2, z0), (u1, .2, z1), (u0, .2, z1)], 'void', T)
    elif inside == 'shoji':
        shoji(b, T, (a, p, c, q), .11, m_)
    else:
        b.poly([(u0, .5, z0), (u1, .5, z0), (u1, .5, z1), (u0, .5, z1)], 'void', T)
    if rail:
        zr = z0 + .02
        for z in (zr + .36, zr + .05):
            b.slab(u0 - .06, u1 + .06, -.22, -.18, z, z + .035, rail, T)
        for u in (u0 - .05, u1 + .02):
            b.slab(u, u + .03, -.22, 0, zr + .36, zr + .395, rail, T)
            b.slab(u, u + .03, -.22, 0, zr + .05, zr + .085, rail, T)
        n = max(3, round((u1 - u0) / .13))
        for i in range(n + 1):
            u = u0 - .05 + (u1 - u0 + .1) * i / n
            b.slab(u - .009, u + .009, -.209, -.191, zr + .05, zr + .37, rail, T, skip='z0 z1')


def shoji(b, T, h, y, m_='post', panels=None, rows=5, glow=False, paper=None):
    """closed paper screens: the paper behind its fine lattice"""
    a, p, c, q = h
    n = panels or max(2, round((c - a) / .85))
    b.slab(a, c, y + .016, y + .02, p, q, paper or ('washi' if glow else 'paper'), T)
    for i in range(n + 1):
        u = a + (c - a) * i / n
        b.slab(max(a, u - .025), min(c, u + .025), y, y + .016, p, q, m_, T, skip='y1')
    k = n * 3
    for i in range(k):
        if i % 3:
            u = a + (c - a) * i / k
            b.slab(u - .006, u + .006, y + .004, y + .016, p, q, m_, T, skip='y1 z0 z1')
    for j in range(rows + 1):
        z = p + (q - p) * j / rows
        o = .02 if j in (0, rows) else .006
        b.slab(a, c, y + .003, y + .016, max(p, z - o), min(q, z + o), m_, T, skip='y1 x0 x1')


def koshi(b, T, h, m_='post', back='shoji', pitch=.075, y=-.03, sl=.03, rails=(.33, .72)):
    """a latticed bay: upright slats before a closed screen"""
    u0, z0, u1, z1 = h
    frame(b, T, h, m_, .06, .05, .12)
    n = max(4, round((u1 - u0 - .12) / pitch))
    for i in range(1, n):
        u = u0 + .06 + (u1 - u0 - .12) * i / n
        b.slab(u - sl / 2, u + sl / 2, y, y + .03, z0 + .02, z1 - .02, m_, T, skip='z0 z1', tone=b.r.uniform(.2, .8))
    for k in rails:
        z = z0 + (z1 - z0) * k
        b.slab(u0 + .06, u1 - .06, y + .03, y + .05, z - .018, z + .018, m_, T)
    if back == 'shoji':
        shoji(b, T, (u0 + .05, z0 + .02, u1 - .05, z1 - .03), .09, m_, rows=4)
    elif back == 'glow':
        shoji(b, T, (u0 + .05, z0 + .02, u1 - .05, z1 - .03), .09, m_, rows=4, glow=True)
    elif back == 'lit':
        small_room(b, T, h, 2.0, 1, 22)
        b.slab(u0 + .05, u1 - .05, .08, .084, z0 + .02, z1 - .02, 'glass', T)
    else:
        b.poly([(u0, .12, z0), (u1, .12, z0), (u1, .12, z1), (u0, .12, z1)], 'void', T)


def sliding_door(b, T, h, m_='post', leaves=2, pane='frost', back='void', lattice=True, skirt=.34):
    """a latticed sliding door in its frame, on its stone sill"""
    u0, z0, u1, z1 = h
    frame(b, T, h, m_, .07, .05, .14, sill=False)
    b.bar(u0 - .1, u1 + .1, -.30, .02, z0 - .14, z0 - .01, 'stone', .012, m=T)
    a, c, p, q = u0 + .07, u1 - .07, z0 + .03, z1 - .045
    w = (c - a) / leaves
    for i in range(leaves):
        y = .02 + .035 * (i % 2)
        x0, x1, s = a + i * w - (.02 if i else 0), a + (i + 1) * w + (.02 if i < leaves - 1 else 0), .05
        zm = p + (q - p) * skirt
        for e in ((x0, x0 + s, p, q), (x1 - s, x1, p, q), (x0 + s, x1 - s, p, p + s * 1.4), (x0 + s, x1 - s, q - s, q), (x0 + s, x1 - s, zm - .03, zm + .03)):
            b.slab(e[0], e[1], y, y + .03, e[2], e[3], m_, T)
        n = max(3, round((x1 - x0 - 2 * s) / .11))
        for k in range(n):
            g0, g1 = x0 + s + (x1 - x0 - 2 * s) * k / n, x0 + s + (x1 - x0 - 2 * s) * (k + 1) / n
            b.slab(g0 + .001, g1 - .001, y + .008, y + .02, p + s, zm - .02, m_, T, skip='y1 z0 z1', along=2)
            if lattice and k:
                b.slab(g0 - .008, g0 + .008, y + .002, y + .014, zm, q - s, m_, T, skip='z0 z1', along=2)
        b.slab(x0 + s * .8, x1 - s * .8, y + .016, y + .02, zm, q - s * .8, pane, T)
        b.slab((x1 - .032) if i % 2 == 0 else (x0 + .014), (x1 - .014) if i % 2 == 0 else (x0 + .032), y - .003, y + .002, zm + .12, zm + .26, 'ink', T)
    if back:
        b.poly([(u0, .2, z0), (u1, .2, z0), (u1, .2, z1), (u0, .2, z1)], back, T)


def panel_door(b, T, h, m_='brown', light=True, glass_='frost'):
    """a hinged door of boards with a small pane"""
    u0, z0, u1, z1 = h
    frame(b, T, h, 'post', .06, .035, .12, sill=False)
    b.bar(u0 - .08, u1 + .08, -.28, .02, z0 - .14, z0 - .01, 'stone', .012, m=T)
    a, c, p, q = u0 + .06, u1 - .06, z0 + .01, z1 - .04
    n = 6 if not LIGHT[0] else 4
    for i in range(n):
        x0, x1 = a + (c - a) * i / n, a + (c - a) * (i + 1) / n
        for za, zb in ((p, p + 1.05), (p + 1.62, q)) if 1 <= i <= n - 2 else ((p, q),):
            b.slab(x0 + .0015, x1 - .0015, .03, .06, za, zb, m_, T, skip='y1', along=2)
    b.slab(a + (c - a) / n, c - (c - a) / n, .045, .05, p + 1.05, p + 1.62, glass_, T)
    for z in (p + .18, p + 1.02, p + 1.62, q - .16):
        b.slab(a + .02, c - .02, .014, .03, z - .04, z + .04, m_, T)
    b.lathe([(0, .05), (.022, .045), (.022, .025), (.010, .02), (.010, 0)][::-1], mat('brass'), 5 if LIGHT[0] else 10, m=T @ T_((c - .07, .03, p + .95)) @ Rx(90))
    b.poly([(u0, .14, z0), (u1, .14, z0), (u1, .14, z1), (u0, .14, z1)], 'void', T)


def shutter(b, T, h, m_='shutter', box=.28):
    """a rolling shutter, closed: its ribs, rails, housing, foot bar and handles"""
    u0, z0, u1, z1 = h
    zt = z1 - box
    n = max(4, round((zt - z0) / .095))
    V, F, E = [], [], []
    k = (zt - z0) / n
    for i in range(n):
        z = z0 + i * k
        o = len(V)
        for y, zz in ((.02, z), (.004, z + k * .2), (.002, z + k * .7), (.02, z + k * .92), (.02, z + k)):
            V += [(u0, y, zz), (u1, y, zz)]
        for j in range(4):
            F.append([o + 2 * j, o + 2 * j + 1, o + 2 * j + 3, o + 2 * j + 2])
    b.add(V, F, mat(m_), m=T, smooth=True, tone=.5)
    for u in (u0, u1):
        b.slab(u - .04, u + .04, -.03, .05, z0, zt, 'zinc', T)
    b.bar(u0 - .06, u1 + .06, -.12, .05, zt, z1, m_, .012, m=T)
    b.slab(u0 + .03, u1 - .03, -.012, .02, z0, z0 + .06, 'zinc', T)
    for u in ((u0 * 3 + u1) / 4, (u0 + u1 * 3) / 4):
        b.slab(u - .07, u + .07, -.018, 0, z0 + .10, z0 + .13, 'ink', T)


def amado(b, T, h, m_='grey', n=None):
    """wooden storm shutters, closed"""
    u0, z0, u1, z1 = h
    frame(b, T, h, 'post', .05, .04, .05)
    n = n or max(2, round((u1 - u0) / .9))
    for i in range(n):
        x0, x1 = u0 + .05 + (u1 - u0 - .1) * i / n, u0 + .05 + (u1 - u0 - .1) * (i + 1) / n
        y = .0 + .02 * (i % 2)
        k = max(3, round((x1 - x0) / .16))
        for j in range(k):
            b.slab(x0 + (x1 - x0) * j / k + .0015, x0 + (x1 - x0) * (j + 1) / k - .0015, y + .012, y + .03, z0 + .03, z1 - .03, m_, T, skip='y1', along=2)
        for z in (z0 + .05, (z0 + z1) / 2, z1 - .07):
            b.slab(x0 + .01, x1 - .01, y, y + .012, z - .025, z + .025, m_, T, skip='y1')


# ---------------------------------------------------------------- roofs
def tiles(b, R, w, L, tw=.28, tl=.28, seg=4, m_='tile', lip=True):
    """a slope of pan tiles in one mesh: w across (from -w/2), L up the slope; R: x across, y up the slope, z out of it"""
    nx, ny = max(1, round(w / tw)), max(1, round(L / tl))
    tw, tl = w / nx, L / ny
    us = np.array({3: [0, .36, .72, 1], 4: [0, .34, .66, .84, 1], 5: [0, .2, .46, .68, .84, 1]}[seg])
    zs = np.array({3: [.010, -.022, .0, .010], 4: [.012, -.022, .004, .046, .012], 5: [.014, -.016, -.020, .008, .048, .014]}[seg])
    sl = np.gradient(zs, us * tw)
    r = np.random.default_rng(int(b.r.random() * 1e9))
    I, J = np.meshgrid(np.arange(nx), np.arange(ny), indexing='ij')
    I, J = I.ravel(), J.ravel()
    k, s = len(I), seg + 1
    dz, dy = r.uniform(-.003, .004, k), r.uniform(-.006, .006, k)
    x = (-w / 2 + I[:, None] * tw + us[None] * tw)
    y0, y1 = (J * tl + dy)[:, None], ((J + 1) * tl + .02)[:, None]
    hz = .034
    Z0, Z1 = zs[None] + hz + dz[:, None], zs[None] + .004 + dz[:, None]
    one = np.ones_like(x)
    top = np.stack([np.stack([x, y0 * one, Z0], -1), np.stack([x, y1 * one, Z1], -1)], 1)              # (k, 2, s, 3)
    parts = [top.reshape(k, -1, 3)]
    nn = np.stack([-sl, np.full(s, hz / tl), np.ones(s)], -1)
    nn /= np.linalg.norm(nn, axis=1, keepdims=True)
    N = [np.concatenate([nn, nn])]
    if lip:
        lp = np.stack([np.stack([x, y0 * one, Z0], -1), np.stack([x, y0 * one + .004, Z0 - .034], -1)], 1)
        parts.append(lp.reshape(k, -1, 3))
        N.append(np.tile([[0, -1, .1]], (2 * s, 1)))
    V = np.concatenate(parts, 1)
    per = V.shape[1]
    F = [[j, j + 1, s + j + 1, s + j] for j in range(seg)]
    if lip:
        F += [[2 * s + s + j, 2 * s + s + j + 1, 2 * s + j + 1, 2 * s + j] for j in range(seg)]
    F = np.array(F)
    FF = (np.arange(k)[:, None, None] * per + F[None]).reshape(-1, 4)
    NV = np.tile(np.concatenate(N), (k, 1))
    e1 = np.concatenate([np.stack([np.full(s, FAR), np.full(s, FAR), np.zeros(s), np.full(s, FAR)], 1), np.full((s, 4), FAR)] +
                        ([np.zeros((2 * s, 4))] if lip else []))
    EV = np.tile(e1, (k, 1))
    b.add(V.reshape(-1, 3), FF.tolist(), mat(m_), NV[FF.ravel()], V.reshape(-1, 3), EV[FF.ravel()], m=R)
    b.T[-1] = np.repeat(r.random(k), per)


def runs(b, R, w, L, tw=.31, m_='tile', ny=None):
    """a slope seen only from afar or from above: its columns of tiles in one piece each, six broad courses"""
    nx, ny = max(1, round(w / tw)), ny or (2 if LIGHT[0] else 4)
    us, zs = np.array([0, .36, .72]), np.array([.012, -.016, .046])
    x = np.append((-w / 2 + (np.arange(nx)[:, None] + us[None]) * w / nx).ravel(), w / 2)
    z = np.append(np.tile(zs, nx), .012)
    k = len(x)
    sl = np.gradient(z, x)
    n1 = np.stack([-sl, np.full(k, .03), np.ones(k)], 1)
    for j in range(ny):
        y0, y1 = L * j / ny - .02, L * (j + 1) / ny + .02
        V = np.concatenate([np.stack([x, np.full(k, y0), z + .032], 1), np.stack([x, np.full(k, y1), z + .004], 1)])
        F = [[i, i + 1, k + i + 1, k + i] for i in range(k - 1)]
        b.add(V, F, mat(m_), np.concatenate([n1, n1])[np.concatenate(F)], V, m=R)


def slope(b, R, w, L, m_='tile', tw=.28, tl=.28, seg=4, caps=True, rafters=.52, wood='beam', verge=True, thick=.11, lip=True, high=False):
    """one slope of a roof with its deck, its rafters' ends, its eave caps and its two edges. R as in tiles(), y from the eave"""
    if m_ in ('tin', 'tin_red', 'tin_green', 'copper'):
        b.slab(-w / 2, w / 2, 0, L, -.05, 0, m_, R, along=1)
        n = max(2, round(w / (.42 if m_ == 'copper' else .24)))
        for i in range(n + 1):
            x = -w / 2 + w * i / n
            b.slab(x - .014, x + .014, -.005, L, 0, .03, m_, R, skip='y1 z0', along=1)
    else:
        if lip or high:                                                  # (high: an upper roof, its courses without their fronts)
            tiles(b, R, w, L, tw, tl, seg, m_, not high)
        else:
            runs(b, R, w, L, tw, m_)
        b.slab(-w / 2 + .01, w / 2 - .01, .02, L, -.045, .0, wood, R, skip='z1 y1', along=0)
        if caps:
            n = max(1, round(w / tw))
            for i in range(n):
                x = -w / 2 + (i + .84) * w / n
                b.lathe([(0, 0), (.040, 0), (.044, .05)], mat(m_), 5 if LIGHT[0] else 6, m=R @ T_((x, -.012, .040)) @ Rx(-90))
    if rafters:
        n = max(2, round(w / rafters / (1.35 if LIGHT[0] else 1)))
        for i in range(n + 1):
            x = -w / 2 + .05 + (w - .1) * i / n
            b.slab(x - .024, x + .024, .05, min(L, 1.1), -thick, -.045, wood, R, skip='z1 y1', along=1)
    b.slab(-w / 2, w / 2, .0, .03, -thick + .02, .0, wood, R, along=0)
    if verge:
        for s in (-1, 1):
            b.slab(s * w / 2 - .015, s * w / 2 + .015, -.01, L + .02, -thick - .05, .03, wood, R, along=1)
            if m_.startswith('tile'):
                b.slab(s * w / 2 - .085, s * w / 2 + .035, -.02, L, .03, .085, m_, R, along=1)


def ridge(b, M, w, m_='tile', big=True):
    """the ridge: two courses, its round cap, the two end tiles. M: its middle, x along it"""
    if not m_.startswith('tile'):
        b.slab(-w / 2, w / 2, -.10, .10, -.02, .06, m_, M)
        return
    b.slab(-w / 2, w / 2, -.13, .13, -.10, .05, m_, M)
    b.slab(-w / 2, w / 2, -.10, .10, .05, .11, m_, M)
    if LIGHT[0]:
        b.tube([(-w / 2, 0, .125), (w / 2, 0, .125)], .07, mat(m_), 6, m=M)
        for s in (-1, 1) if big else ():
            b.hexa([(-.16, -.05, -.12), (.16, -.05, -.12), (.16, .02, -.12), (-.16, .02, -.12), (-.05, -.05, .33), (.05, -.05, .33), (.05, .02, .33), (-.05, .02, .33)], m_, M @ T_((s * (w / 2 + .01), 0, 0)) @ Rz(90 * s))
        return
    n = max(1, round(w / .6))
    for i in range(n):
        x = -w / 2 + w * i / n
        b.lathe([(.078, 0), (.070, .05), (.066, w / n)], mat(m_), 6, 'X', m=M @ T_((x, 0, .125)), arc=(-10, 190))
    if big:
        for s in (-1, 1):
            b.prism([(-.17, -.12), (.17, -.12), (.17, .06), (.11, .20), (.05, .27), (0, .36), (-.05, .27), (-.11, .20), (-.17, .06)], .05, mat(m_), .012,
                    m=M @ T_((s * (w / 2 + .01), 0, 0)) @ Rz(90 * s))


def gable_roof(b, w, d, z, pitch=26, oe=.65, og=.40, m_='tile', seg=(4, 3), caps=(True, False), T=I4, tw=.28, tl=.28, rafters=.52, ridge_=True, wood='beam', lip=True, high=False):
    """over a w x d house, its ridge along x, its eaves to the front and the back; z: the walls' top at the eaves. Returns
    f(y from the middle) -> the underside's height (for the gables' walls)"""
    t = math.tan(math.radians(pitch))
    L = (d / 2 + oe) / math.cos(math.radians(pitch))
    W = w + 2 * og
    ze = z - oe * t + .10
    slope(b, T @ T_((0, -oe, ze)) @ Rx(pitch), W, L, m_, tw, tl, seg[0], caps[0] and lip, rafters, wood, lip=lip, high=high and lip)
    slope(b, T @ T_((0, d + oe, ze)) @ Rz(180) @ Rx(pitch), W, L, m_, tw, tl * 1.25, seg[1], caps[1], rafters * 2.2 if rafters else 0, wood, lip=False)
    zr = ze + (d / 2 + oe) * t
    if ridge_:
        ridge(b, T @ T_((0, d / 2, zr + .09)), W - .06, m_)
    return lambda y: zr - .10 - abs(y) * t


def hip_roof(b, w, d, z, pitch=24, oe=.6, m_='tile', seg=3, tl=.3, T=I4, wood='beam'):
    """four slopes: for the neighbours seen from afar. The slopes' tiles are cut by the hips"""
    t = math.tan(math.radians(pitch))
    a, c = w / 2 + oe, d / 2 + oe
    ze = z - oe * t + .06
    rx, H = a - c, c * t
    P = [(-a, -c, 0), (a, -c, 0), (a, c, 0), (-a, c, 0), (-rx, 0, H), (rx, 0, H)]
    M = T @ T_((0, d / 2, ze))
    n = max(3, round(c / math.cos(math.radians(pitch)) / tl))
    for A, B_, C, D in ((0, 1, 5, 4), (2, 3, 4, 5), (1, 2, 5, 5), (3, 0, 4, 4)):
        A, B_, C, D = (np.array(P[i], float) for i in (A, B_, C, D))
        for i in range(n):                                               # course by course, each lapping the one under it
            f0, f1 = i / n, (i + 1) / n
            p, q = A + (D - A) * f0, B_ + (C - B_) * f0
            p1, q1 = A + (D - A) * f1, B_ + (C - B_) * f1
            up = np.array([0, 0, .035])
            b.add([p + up, q + up, q1, p1, p - up * .2, q - up * .2], [[0, 1, 2, 3], [4, 5, 1, 0]], mat(m_), m=M)
            k = max(1, round(np.linalg.norm(q - p) / .30))
            if i == 0 or seg > 3:
                for j in range(k + 1):
                    s, e = p + (q - p) * j / k, p1 + (q1 - p1) * j / k
                    nrm = np.cross(q - p, p1 - p)
                    nrm = nrm / np.linalg.norm(nrm) * .05
                    ac = (q - p) / max(np.linalg.norm(q - p), 1e-6) * .035
                    b.add([s - ac + up * .8, s + up + nrm, s + ac + up * .8, e - ac, e + nrm * .8, e + ac], [[0, 1, 4, 3], [1, 2, 5, 4]], mat(m_), m=M)
    for i, j in ((0, 4), (3, 4), (1, 5), (2, 5), (4, 5)):
        b.tube([np.array(P[i]) + (0, 0, .06), np.array(P[j]) + (0, 0, .06)], .085, mat(m_), 6, m=M)
    b.slab(-a, a, -c, c, -.10, -.02, wood, M)
    return ze


def pent(b, T, u0, u1, z, run=.9, pitch=20, m_='tile', seg=None, brackets=None, caps=True, wood='beam'):
    """a small tiled roof along a wall, z its foot on the wall's side (its top)"""
    a = math.radians(pitch)
    seg = seg or (3 if LIGHT[0] else 4)
    R = T @ T_(((u0 + u1) / 2, -run, z - run * math.tan(a))) @ Rx(pitch)
    slope(b, R, u1 - u0, run / math.cos(a), m_, .33 if LIGHT[0] else .27, .32 if LIGHT[0] else .26, seg, caps, .5, wood, thick=.09)
    b.slab(u0, u1, -.10, 0, z + .01, z + .07, m_ if m_.startswith('tile') else wood, T)
    for u in brackets or ():
        b.bar(u - .03, u + .03, -run * .72, 0, z - run * math.tan(a) * .9 - .12, z - run * math.tan(a) * .9 - .05, wood, .006, m=T)
        b.slab(u - .025, u + .025, -run * .78, 0, -.03, .03, wood, T @ T_((0, 0, z - .80)) @ Rx(-40))


def gutter(b, T, u0, u1, z, y, side=1, down=0.15, m_='steel', r=.05, wall_y=0.0):
    """a half round gutter under an eave at (y, z), its pipe down the wall to `down`"""
    b.sheet(lambda u, v: (u0 + v * (u1 - u0), y - r + r * np.cos(np.pi + np.pi * u), z + r * np.sin(np.pi + np.pi * u)), 6, 1, mat(m_), .006, m=T)
    if down is not None:
        u = (u1 - .12) if side > 0 else (u0 + .12)
        b.tube([(u, y - r, z - r), (u, y - r, z - r - .1), (u, wall_y - .06, z - .45), (u, wall_y - .06, down)], .032, mat(m_), 7, m=T)
        k = z - .7
        while k > down + .4:
            b.slab(u - .045, u + .045, wall_y - .10, wall_y, k, k + .025, 'zinc', T)
            k -= 1.3


# ---------------------------------------------------------------- what hangs on the walls
def ac(b, T, u, z, y=0.0, feet=True):
    """an outdoor unit"""
    M = T @ T_((u, y - .06, z))
    b.bar(-.39, .39, -.28, 0, 0, .55, 'white_metal', .018, m=M)
    b.lathe([(.22, 0), (.235, .012), (.215, .016), (.205, .002), (.0, .002)], mat('white_metal'), 10 if LIGHT[0] else 20, m=M @ T_((-.10, -.28, .28)) @ Rx(90))
    b.lathe([(.20, 0), (0, 0)][::-1], mat('ink'), 10 if LIGHT[0] else 16, m=M @ T_((-.10, -.2825, .28)) @ Rx(90))
    for k in range(2 if LIGHT[0] else 6):
        a = math.pi * k / (2 if LIGHT[0] else 6)
        b.slab(-.21, .21, -.004, .004, -.004, .004, 'white_metal', M @ T_((-.10, -.290, .28)) @ Ry(math.degrees(a)), skip='y1')
    b.lathe([(.045, 0), (.045, .012), (0, .014)], mat('white_metal'), 10, m=M @ T_((-.10, -.284, .28)) @ Rx(90))
    for k in range(5):
        b.slab(.20, .34, -.284, -.279, .12 + k * .07, .15 + k * .07, 'pvc', M)
    if feet:
        for x in (-.28, .28):
            b.slab(x - .03, x + .03, -.26, -.02, -.07, 0, 'block', M)
    b.tube([(.36, -.1, .12), (.43, -.1, .12), (.43, .03, .3), (.43, .03, 1.3)], .022, mat('linen'), 6, m=M)


def meter(b, T, u, z):
    b.bar(u - .1, u + .1, -.10, 0, z, z + .3, 'white_metal', .012, m=T)
    b.lathe([(.07, 0), (.07, .04), (.04, .065), (0, .07)], mat('glass'), 12, m=T @ T_((u, -.10, z + .19)) @ Rx(90))
    b.tube([(u, -.03, z), (u, -.03, .2)], .014, mat('pvc'), 6, m=T)
    b.tube([(u, -.03, z + .3), (u, -.03, z + 1.5)], .014, mat('pvc'), 6, m=T)


def pipe(b, T, pts, r=.022, m_='pvc'):
    b.tube(kit.bend_path(pts, max(.03, r * 2), 3), r, mat(m_), 7, m=T)


def gas(b, T, u, y=-.22, z=0.0):
    """two gas bottles, chained to the wall"""
    for k in (0, .34):
        b.lathe([(0, 0), (.13, 0), (.145, .03), (.145, .92), (.11, 1.03), (.045, 1.08), (.045, 1.13), (0, 1.13)], mat('white_metal'), 8 if LIGHT[0] else 14, m=T @ T_((u + k, y, z)))
        b.lathe([(.075, 1.06), (.075, 1.20)], mat('zinc'), 8, m=T @ T_((u + k, y, z)))
    b.slab(u - .2, u + .54, -.06, -.04, z + .78, z + .80, 'ink', T)
    b.tube([(u, y, z + 1.15), (u + .15, -.05, z + 1.35), (u + .15, -.04, z + 1.9)], .01, mat('rubber'), 5, m=T)


def vent(b, T, u, z, w=.24):
    b.slab(u - w / 2, u + w / 2, -.05, 0, z, z + w, 'white_metal', T)
    for k in range(4):
        b.slab(u - w / 2 + .02, u + w / 2 - .02, -.065, -.045, z + .03 + k * w * .22, z + .05 + k * w * .22, 'white_metal', T)


def lamp(b, T, u, z, watts=14.0, col=(1.0, .58, .28), glow='lamp_glow', y=0.0):
    """a small wall lamp by a door: its plate, its arm, its opal globe"""
    b.lathe([(0, 0), (.045, 0), (.045, .015), (.02, .02)], mat('ink'), 10, m=T @ T_((u, y, z)) @ Rx(90))
    b.tube([(u, y, z), (u, y - .12, z + .03), (u, y - .16, z + .02)], .009, mat('ink'), 5, m=T)
    b.lathe([(0, -.13), (.04, -.12), (.062, -.07), (.055, -.02), (.03, 0)], mat(glow), 12, m=T @ T_((u, y - .16, z)))
    b.lathe([(.035, -.005), (.09, -.03), (.092, -.022), (.03, .03), (0, .035)], mat('ink'), 12, m=T @ T_((u, y - .16, z)))
    if watts:
        b.light(T @ Vector((u, y - .24, z - .16)), watts, col, .05)


def chochin(b, T, u, z, y=-.25, h=.46, r=.16, m_='washi', word=None, watts=14.0):
    """a paper lantern on its bracket"""
    b.tube([(u, 0, z + .12), (u, y, z + .12), (u, y, z + .03)], .008, mat('ink'), 5, m=T)
    n = 5 if LIGHT[0] else 9
    pr = [(r * (.62 + .38 * math.sin(math.pi * (i / n)) ** .6) + (.006 if i % 2 else 0), -h + h * i / n) for i in range(n + 1)]
    b.lathe(pr, mat(m_), 10 if LIGHT[0] else 16, m=T @ T_((u, y, z)), sharp=80)
    for q in (0, -h):
        b.lathe([(0, -.02), (r * .6, -.02), (r * .6, .02), (0, .02)], mat('ink'), 14, m=T @ T_((u, y, z + q)))
    if word:
        b.text(word, h * .30, mat('ink'), (u, y - r * 1.0, z - h * .5), .002, 0, .002, vertical=len(word) > 1, m=T)
    if watts:
        b.light(T @ Vector((u, y - .30, z - h * .7)), watts, (1.0, .48, .20), .1)


def sign(b, T, u, z, w, h, word, board='pale', ink='ink', y=0.0, size=None, vertical=False, frame_='post'):
    """a wooden shop board, its letters in relief"""
    b.bar(u - w / 2, u + w / 2, y - .05, y, z, z + h, board, .008, m=T)
    if frame_:
        for e in ((u - w / 2 - .02, u + w / 2 + .02, z - .02, z + .03), (u - w / 2 - .02, u + w / 2 + .02, z + h - .03, z + h + .02), (u - w / 2 - .02, u - w / 2 + .03, z, z + h), (u + w / 2 - .03, u + w / 2 + .02, z, z + h)):
            b.bar(e[0], e[1], y - .065, y, e[2], e[3], frame_, .005, m=T)
    b.text(word, size or (h * .62 if not vertical else w * .62), mat(ink), (u, y - .05, z + h / 2), .010, 0, .002, vertical=vertical, m=T)


def awning(b, T, u0, u1, z, run=.8, drop=.3, m_='curtain_r', m2='linen'):
    """a striped cloth awning, half rolled out"""
    n = max(4, round((u1 - u0) / (.38 if LIGHT[0] else .24)))
    for i in range(n):
        a, c = u0 + (u1 - u0) * i / n, u0 + (u1 - u0) * (i + 1) / n
        m = mat(m_ if i % 2 else m2)
        b.sheet(lambda u, v: (a + u * (c - a), -run * v, z - drop * v - .05 * np.sin(np.pi * v)), 1, 2 if LIGHT[0] else 4, m, .004, m=T)
        b.sheet(lambda u, v: (a + u * (c - a), -run - .002 + 0 * u, z - drop - .15 * v - .03 * np.sin(np.pi * u) * (v > .5)), 2 if LIGHT[0] else 4, 1, m, .004, m=T)
    b.tube([(u0, -run, z - drop + .01), (u1, -run, z - drop + .01)], .014, mat('zinc'), 6, m=T)
    for u in (u0 + .03, u1 - .03):
        b.tube([(u, 0, z - .45), (u, -run, z - drop)], .010, mat('zinc'), 5, m=T)


def antenna(b, p, h=1.5):
    M = T_(p)
    b.tube([(0, 0, 0), (0, 0, h)], .018, mat('zinc'), 6, m=M)
    b.tube([(-.55, 0, h - .1), (.55, 0, h - .1)], .010, mat('zinc'), 5, m=M)
    for i in range(7):
        x = -.5 + i * 1.0 / 6
        b.tube([(x, -.34 + .03 * i, h - .09), (x, .34 - .03 * i, h - .09)], .006, mat('zinc'), 4, m=M)


# ---------------------------------------------------------------- plants
def bush(b, c, r, n, m_='bushy', size=.075, core=True, flat=.8, sides_=None, full=False, heart=None):
    """a clump: leaves over a dark heart"""
    q = np.random.default_rng(int(b.r.random() * 1e9))
    d = q.normal(size=(n, 3))
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    d[:, 2] = d[:, 2] * .95 if full else np.abs(d[:, 2]) - .18
    rr = np.array(r if hasattr(r, '__len__') else (r, r, r * flat), float)
    k = q.uniform(.60 if full else .74, 1.05, n)[:, None] * (1 + .12 * np.sin(d[:, :1] * 7 + d[:, 1:2] * 5))
    P = np.array(c, float) + d * rr * k
    b.leaves(P, size, m_, .25, tone=.25 + .6 * np.clip(d[:, 2], 0, 1))
    if core:
        V, F, g = [], [], sides_ or (6 if LIGHT[0] else 8)
        for i in range(3):
            for j in range(g):
                a, e = 2 * math.pi * j / g, math.radians((-42 if full else -28) + 46 * i)
                V.append((c[0] + rr[0] * (.62 if full else .70) * math.cos(a) * math.cos(e), c[1] + rr[1] * (.62 if full else .70) * math.sin(a) * math.cos(e), c[2] + rr[2] * (.62 if full else .70) * math.sin(e)))
        for i in range(2):
            F += [[i * g + j, i * g + (j + 1) % g, (i + 1) * g + (j + 1) % g, (i + 1) * g + j] for j in range(g)]
        F.append([2 * g + j for j in range(g)])
        if full:
            F.append([j for j in range(g)][::-1])
        b.add(V, F, mat(heart or {'maple': 'maple_heart', 'blossom': 'blossom_heart', 'azalea': 'azalea_heart'}.get(m_, 'dark_leaf')), smooth=True, tone=.3)


def pot(b, p, r=.14, h=None, plant=.28, m_='terra', leaf='green', n=90, T=I4, flowers=None):
    """a pot and its plant"""
    h = h or r * 1.5
    b.lathe([(0, 0), (r * .72, 0), (r * .96, h * .82), (r * 1.06, h * .84), (r * 1.06, h), (r * .9, h), (r * .88, h * .9), (0, h * .9)], mat(m_), 14, m=T @ T_(p))
    c = T @ Vector((p[0], p[1], p[2] + h + plant * .45))
    bush(b, tuple(c), (plant * .78, plant * .78, plant), round(n * 1.5), leaf, .085, True)
    if flowers:
        q = np.random.default_rng(int(b.r.random() * 1e9))
        d = q.normal(size=(14, 3))
        d /= np.linalg.norm(d, axis=1, keepdims=True)
        d[:, 2] = abs(d[:, 2])
        b.leaves(np.array(c) + d * np.array([plant * .78, plant * .78, plant]), .07, flowers, .5)


def hedge(b, x0, x1, y0, y1, z0, h, m_='bushy', dens=130, size=.09):
    """a clipped hedge: a dark block under its leaves"""
    b.slab(x0 + .06, x1 - .06, y0 + .06, y1 - .06, z0, z0 + h - .06, 'dark_leaf', tone=.2)
    q = np.random.default_rng(int(b.r.random() * 1e9))
    w, d = x1 - x0, y1 - y0
    for (a, e, f) in ((w * d, 'top', 0), (w * h, 'y', y0), (w * h, 'y', y1), (d * h, 'x', x0), (d * h, 'x', x1)):
        n = int(a * dens)
        u, v, j = q.random(n), q.random(n), q.normal(0, .022, n)
        P = {'top': lambda: np.stack([x0 + u * w, y0 + v * d, z0 + h + j], 1), 'y': lambda: np.stack([x0 + u * w, f + j, z0 + v * h], 1), 'x': lambda: np.stack([f + j, y0 + u * d, z0 + v * h], 1)}[e]()
        b.leaves(P, size, m_, .15)


def foliage(b, ends, n, size, m_, puff, seed=0, flat=.75, twig='bark', twigs=True):
    """a crown as the street's great cherry carries it: small uneven puffs on thin bent twigs round each limb's end (ends: centre,
    radius), and in them n small blossoms of five sides (pink: tight balls, the sky between them) or narrow pointed leaves
    (green, red: in tiers), close together, none alone against the sky"""
    q = np.random.default_rng(seed + 77)
    unit = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)
    pink = m_ == 'blossom'
    sq = np.array([1, 1, .88 if pink else .62])
    puff = size * 2.0 if pink else puff
    gap = (1.45 if pink else .86) * puff
    want = max(6, round(n / 30)) if pink else 10 ** 6
    w = np.array([r ** 2 for _, r in ends])
    todo = q.choice(len(ends), want * 6, p=w / w.sum()) if pink else [k for k, (_, r) in enumerate(ends) for _ in range(max(2, round(2.2 * (r / puff) ** 1.6)))]
    C, R = [], []
    for i, e in enumerate(todo):
        c, r = np.asarray(ends[e][0], float), ends[e][1]
        d = unit(q.normal(size=3))
        x = c + d * (r, r, r * flat) * q.uniform(.15 if pink else .25, 1.05 if pink else .95)
        if len(C) >= want or C and (np.linalg.norm((np.array(C) - x) / (1, 1, .8), axis=1) < gap).any():
            continue
        C.append(x)
        R.append(puff * q.uniform(.78, 1.22))
        if twigs:
            m = (c + x) / 2 + q.normal(0, .12, 3) * r + (0, 0, .12 * r)
            b.tube([tuple(c), tuple(m), tuple(x + unit(x - m) * puff * (.3 if i % 4 else 1.15))], [.011, .007, .003], mat(twig), 3, caps=False)
    C, R = np.array(C), np.array(R)
    K = len(C)
    top, low = (C[:, 2] + R).max(), (C[:, 2] - R).min()
    k = q.choice(K, n * 4, p=R ** 2 / (R ** 2).sum())
    d = unit(q.normal(size=(len(k), 3)))
    P = C[k] + d * R[k][:, None] * sq * q.uniform(.45, 1.12, len(k))[:, None]
    free = np.ones(len(k), bool)
    for j in range(K):                                                           # (those deep inside a neighbour thrown away)
        free &= (k == j) | (np.linalg.norm((P - C[j]) / sq, axis=1) > .50 * R[j])
    i = np.flatnonzero(free)[:n]
    P, d = P[i], d[i]
    m = len(P)
    L = (size * q.uniform(.78, 1.22, m))[:, None]
    if pink:
        N = unit(d + q.normal(0, .30, (m, 3)))
        u = unit(np.cross(N, q.normal(size=(m, 3))))
        v = np.cross(N, u)
        A = 2 * np.pi * np.arange(5) / 5
        X = P[:, None] + L[:, None] * q.uniform(.45, .55, (m, 5))[..., None] * (np.cos(A)[None, :, None] * u[:, None] + np.sin(A)[None, :, None] * v[:, None])
        X[:, (1, 3)] += N[:, None] * L[:, None] * .07                            # (cupped)
        g = 5
    else:
        u = unit(d * .55 + unit(np.cross(d, q.normal(size=(m, 3)))) + (0, 0, -.28))    # (the tip: outwards, along the puff, a little down)
        N = unit(d + q.normal(0, .30, (m, 3)))
        v = unit(np.cross(N, u))
        X = np.stack([P + v * L * .25 - u * L * .35, P + u * L * .65, P - v * L * .25 - u * L * q.uniform(.15, .45, (m, 1))], 1)
        g = 3
    b.add(X.reshape(-1, 3), (np.arange(m)[:, None] * g + np.arange(g)).tolist(), mat(m_), np.repeat(unit(N * .45 + d), g, 0), np.tile([[0, 0, 0.]], (g * m, 1)))    # (the light turns round the puff, not on each leaf)
    tn = {'blossom': .34, 'maple': .48}.get(m_, .32) + .45 * (P[:, 2] - low) / (top - low) + .30 * d[:, 2] + q.uniform(-.20, .22, m)
    b.T[-1] = np.repeat(np.clip(tn, 0, 1), g)


def grove(col, name, build_one, places, seed=0):
    """one tree built once (build_one(b), its foot at the origin) and set at each of the places (x, y, z, scale), each turned its
    own way and a little wider or taller: its shape is kept once in the file"""
    q = np.random.default_rng(seed)
    b = B(name, seed)
    build_one(b)
    o = b.done(coll=col)
    for i, (x, y, z, k) in enumerate(places):
        t = o if i == 0 else o.copy()
        if i:
            col.objects.link(t)
            t.name = '%s_%d' % (name, i)
        w = k * q.uniform(.94, 1.06)
        t.matrix_world = T_((x, y, z)) @ Rz(i * 137.5 + q.uniform(-25, 25)) @ Matrix.Diagonal((w, w, k, 1))
    return o


def tree(b, p, h=5.0, spread=2.2, m_='green', bark='bark', n=2600, size=.15, lean=(0, 0), trunk=.16, limbs=6, clumps=None, flat=.55, seed=1, first=.42, puff=None):
    """a broad tree: a bent trunk, limbs that fork, its leaves in clumps round their ends"""
    q = np.random.default_rng(seed)
    lo = LIGHT[0]
    p = np.array(p, float)
    top = p + (lean[0], lean[1], h * .72)
    mid = (p + top) / 2 + (q.normal(0, .05 * h), q.normal(0, .05 * h), 0)
    P = kit.smooth_path([tuple(p - (0, 0, .1)), tuple(mid), tuple(top)], 3 if lo else 6)
    k = len(P)
    b.tube(P, [trunk * (1.35 if i == 0 else 1) * (1 - .72 * i / (k - 1)) for i in range(k)], mat(bark), 7 if lo else 10)
    ends = [(np.array(top), spread * .42)]
    for i in range(limbs):
        t = first + (1 - first) * (i + .5) / limbs * .92
        s = np.array(P[min(k - 1, int(t * (k - 1)))])
        a = i * 2.4 + q.uniform(-.4, .4)
        L = spread * (1.05 - .45 * (t - first) / (1 - first)) * q.uniform(.85, 1.1)
        e = s + (math.cos(a) * L, math.sin(a) * L, h * q.uniform(.10, .24))
        m = (s + e) / 2 + (0, 0, h * q.uniform(-.02, .06))
        r0 = trunk * (1 - .62 * t)
        L_ = [tuple(s), tuple(m), tuple(e)] if lo else kit.smooth_path([tuple(s), tuple(m), tuple(e)], 4)
        b.tube(L_, [r0 * (.62 - .46 * j / (len(L_) - 1)) for j in range(len(L_))], mat(bark), 4 if lo else 6, caps=False)
        ends.append((e, spread * q.uniform(.36, .50)))
        for w in (-1, 1):
            e2 = m + (math.cos(a + w * .8) * L * .55, math.sin(a + w * .8) * L * .55, h * q.uniform(.08, .20))
            b.tube([tuple(m), tuple((m + e2) / 2 + (0, 0, .06 * h * q.random())), tuple(e2)], [r0 * .36, r0 * .24, r0 * .10], mat(bark), 3 if lo else 5, caps=False)
            ends.append((e2, spread * q.uniform(.30, .44)))
    foliage(b, ends, n, size, m_, puff or max(.24, spread * .27), seed, flat, bark)
    return ends


def pine(b, p, h=5.0, spread=1.6, seed=1, n=2400, trunk=.13, lean=.5, pads=9):
    """a garden pine: its bent trunk and its needles in level pads"""
    q = np.random.default_rng(seed)
    p = np.array(p, float)
    pts = [p - (0, 0, .1)]
    a0 = q.uniform(0, 6.28)
    for i in range(1, 5):
        pts.append(p + (math.cos(a0 + i * 1.9) * lean * .35 * i ** .5 + math.cos(a0) * lean * i / 4, math.sin(a0 + i * 1.9) * lean * .35 * i ** .5 + math.sin(a0) * lean * i / 4, h * .9 * i / 4))
    P = kit.smooth_path([tuple(v) for v in pts], 4)
    k = len(P)
    b.tube(P, [trunk * (1.2 - .95 * i / (k - 1)) for i in range(k)], mat('bark'), 9)
    C = [(np.array(P[-1]) + (0, 0, .08 * h), spread * .55)]
    for i in range(pads):
        t = .36 + .60 * i / pads
        s = np.array(P[int(t * (k - 1))])
        a = a0 + i * 2.25
        L = spread * (1.12 - .75 * (t - .36) / .6)
        e = s + (math.cos(a) * L, math.sin(a) * L, h * .03)
        b.tube([tuple(s), tuple((s + e) / 2 + (0, 0, -.03 * h)), tuple(e)], [trunk * .5 * (1.1 - t), trunk * .36 * (1.1 - t), .012], mat('bark'), 5)
        C.append((e, spread * (.50 - .18 * t)))
    V = sum(r ** 2 for _, r in C)
    for c, r in C:
        m = int(n * r ** 2 / V)
        a, rr = q.uniform(0, 6.283, m), np.sqrt(q.random(m))
        z = (1 - rr ** 2) * r * .50 * q.uniform(.05, 1.0, m)
        z += .05 * r * np.sin(a * 5 + 9 * rr)
        b.leaves(np.stack([c[0] + np.cos(a) * rr * r, c[1] + np.sin(a) * rr * r, c[2] + z], 1), .085, 'pine', 0, tone=.3 + .7 * z / (r * .5), long=2.4)
        b.lathe([(0, -.02), (r * .66, .0), (r * .45, r * .16), (0, r * .28)], mat('dark_leaf'), 7, m=T_(tuple(c)), tone=.3)


def cedar(b, p, h=9.0, r=1.7, seed=1, n=900, m_='cedar', size=.30, base=.14):
    """a tall conifer of a grove: its trunk, its tiers"""
    q = np.random.default_rng(seed)
    b.tube([(p[0], p[1], p[2] - .1), (p[0], p[1], p[2] + h * .9)], [.02 * h, .004 * h], mat('bark'), 7)
    t = q.random(n) ** .75
    a = q.uniform(0, 6.283, n)
    tier = .80 + .20 * np.abs(np.sin(t * 24 + np.sin(a * 2)))
    rr = r * (1 - t) ** .8 * tier * q.uniform(.72, 1.03, n)
    P = np.stack([p[0] + np.cos(a) * rr, p[1] + np.sin(a) * rr, p[2] + h * (base + (1 - base) * t) - .10 * rr], 1)
    b.leaves(P, size, m_, .35, tone=.25 + .5 * q.random(n) * (rr / r + .4), long=1.7)
    b.lathe([(0, h * base), (r * .70, h * (base + .03)), (r * .42, h * .5), (r * .16, h * .82), (0, h * .96)], mat('dark_leaf'), 9, m=T_(tuple(p)), tone=.2)


def grass(b, x0, x1, y0, y1, z, n, m_='grass', size=.13):
    q = np.random.default_rng(int(b.r.random() * 1e9))
    P = np.stack([q.uniform(x0, x1, n), q.uniform(y0, y1, n), np.full(n, z + size * .35)], 1)
    b.leaves(P, size, m_, 0, long=1.9)


# ---------------------------------------------------------------- garden walls, fences, gates
def garden_wall(b, x0, x1, h=1.75, style='plaster', T=I4, t=.22, roof=True, seg=4):
    """a wall along x, its front towards -y, its middle on y = 0. style 'plaster' (an earthen wall on stones under its own
    little tiled roof), 'block' (concrete blocks, a pierced course), 'board' (boards on posts), 'bamboo'"""
    L = x1 - x0
    r = b.r
    if style == 'plaster':
        n = max(1, round(L / .55))
        for i in range(n):
            b.bar(x0 + L * i / n + .003, x0 + L * (i + 1) / n - .003, -t / 2 - .05, t / 2 + .05, -.1, .32, 'stone_dark', .018, m=T, jit=.008)
        b.slab(x0, x1, -t / 2, t / 2, .30, h, 'cream', T, tone=.5)
        for z in (.36, h - .06):
            b.slab(x0, x1, -t / 2 - .015, t / 2 + .015, z - .05, z + .05, 'post', T)
        k = max(1, round(L / 1.8))
        for i in range(k + 1):
            u = x0 + L * i / k
            b.slab(max(x0, u - .05), min(x1, u + .05), -t / 2 - .02, t / 2 + .02, .30, h, 'post', T, along=2)
        if roof:
            p, run = 24, .40
            for s in (0, 1):
                R = T @ T_(((x0 + x1) / 2, 0, h + .20)) @ Rz(180 * s) @ T_((0, -run, -run * math.tan(math.radians(p)))) @ Rx(p)
                if s == 0:
                    tiles(b, R, L, run / math.cos(math.radians(p)), .25 if not LIGHT[0] else .31, .22, seg, 'tile')
                else:
                    runs(b, R, L, run / math.cos(math.radians(p)), .25 if not LIGHT[0] else .31, 'tile')
                b.slab(-L / 2, L / 2, .02, .44, -.03, 0, 'beam', R)
            ridge(b, T @ T_(((x0 + x1) / 2, 0, h + .25)) @ Matrix.Diagonal((1, .62, .8, 1)), L, 'tile')
    elif style == 'block' and LIGHT[0]:                                  # (concrete boards slid between concrete posts)
        k = max(1, round(L / 1.8))
        for i in range(k + 1):
            u = x0 + L * i / k
            b.slab(u - .06, u + .06, -.07, .07, -.1, h + .05, 'concrete', T)
        for i in range(k):
            for j in range(round(h / .3)):
                b.slab(x0 + L * i / k + .06, x0 + L * (i + 1) / k - .06, -.03 + r.uniform(0, .008), .02, j * h / round(h / .3) + .006, (j + 1) * h / round(h / .3) - .006, 'block', T, skip='x0 x1 z0 z1')
    elif style == 'block':
        nz, nx = round(h / .2), max(1, round(L / (.4 if not LIGHT[0] else .6)))
        for j in range(nz):
            for i in range(nx + (j % 2)):
                u0, u1 = max(x0, x0 + L * (i - .5 * (j % 2)) / nx), min(x1, x0 + L * (i + 1 - .5 * (j % 2)) / nx)
                if u1 - u0 < .05:
                    continue
                z = j * .2
                if j == nz - 2 and (i + j) % 3 == 0 and u1 - u0 > .3:    # (a pierced block: its fan of bars)
                    for q in range(3):
                        b.slab(u0 + .02 + q * (u1 - u0 - .07) / 2, u0 + .05 + q * (u1 - u0 - .07) / 2, -.05, .05, z, z + .2, 'block', T)
                    continue
                b.slab(u0 + .004, u1 - .004, -.06, .06, z + .003, z + .197, 'block', T, skip='z0 z1 x0 x1' if LIGHT[0] else 'z0' if j else '')
        b.slab(x0, x1, -.045, .045, 0, h - .41, 'base', T)
        b.bar(x0 - .02, x1 + .02, -.09, .09, h, h + .07, 'concrete', .012, m=T)
    elif style == 'board':
        n = max(1, round(L / (.24 if LIGHT[0] else .15)))
        for i in range(n):
            a, c = x0 + L * i / n, x0 + L * (i + 1) / n
            b.slab(a + .003, c - .003, -.012 + r.uniform(0, .006), .012, .06, h + r.uniform(-.015, .01), 'grey', T, skip='z0 x0 x1 z1 y1' if LIGHT[0] else 'z0', along=2)
        for z in (.35, h - .25):
            b.slab(x0, x1, .012, .06, z - .035, z + .035, 'post', T)
        k = max(1, round(L / 1.6))
        for i in range(k + 1):
            u = x0 + L * i / k
            b.bar(u - .045, u + .045, .0, .10, -.1, h + .06, 'post', .008, m=T)
        b.slab(x0 - .05, x1 + .05, -.06, .12, h + .01, h + .04, 'post', T)
    elif style == 'bamboo':
        n = max(1, round(L / .055))
        for i in range(n):
            u = x0 + L * (i + .5) / n
            b.tube([(u, r.uniform(-.006, .006), .03), (u, 0, h + r.uniform(-.03, .02))], .024, mat('bamboo'), 5, m=T)
        for z in (.3, h * .55, h - .15):
            for y in (-.035, .035):
                b.tube([(x0, y, z), (x1, y, z)], .020, mat('bamboo'), 5, m=T)
        k = max(1, round(L / 1.8))
        for i in range(k + 1):
            u = x0 + L * i / k
            b.cyl((u, .05, -.1), .045, h + .18, mat('post'), seg=8, m=T)


def gate(b, T, w=1.9, h=2.25, leaf='brown', m_='post'):
    """a roofed gate in a garden wall: two posts, a lintel, its boarded leaves, its tiled roof"""
    for s in (-1, 1):
        b.bar(s * w / 2 - .09, s * w / 2 + .09, -.09, .09, 0, h + .12, m_, .012, m=T)
        b.bar(s * w / 2 - .14, s * w / 2 + .14, -.14, .14, -.1, .10, 'stone', .02, m=T)
        b.slab(s * w / 2 - .05, s * w / 2 + .05, .40, .50, 0, h * .8, m_, T)
        b.slab(s * w / 2 - .03, s * w / 2 + .03, .05, .45, h * .68, h * .74, m_, T)
    b.bar(-w / 2 - .30, w / 2 + .30, -.08, .08, h - .10, h + .08, m_, .012, m=T)
    b.slab(-w / 2, w / 2, -.05, .05, h - .30, h - .22, m_, T)
    for s in (-1, 1):
        a, c = (-w / 2 + .09, -.005) if s < 0 else (.005, w / 2 - .09)
        n = 6
        for i in range(n):
            b.slab(a + (c - a) * i / n + .002, a + (c - a) * (i + 1) / n - .002, .0, .025, .06, h - .32, leaf, T, along=2)
        for z in (.25, 1.0, h - .5):
            b.bar(a, c, -.02, .0, z - .05, z + .05, leaf, .005, m=T)
        b.lathe([(0, 0), (.03, 0), (.03, .01), (.012, .012), (.012, .03), (0, .03)], mat('ink'), 10, m=T @ T_((s * .08, -.02, 1.0)) @ Rx(90))
    for s in (0, 1):
        p, run = 25, .78
        R = T @ T_((0, 0, h + .50)) @ Rz(180 * s) @ T_((0, -run, -run * math.tan(math.radians(p)))) @ Rx(p)
        slope(b, R, w + 1.1, run / math.cos(math.radians(p)), 'tile', .26 if not LIGHT[0] else .31, .25 if not LIGHT[0] else .3, 3 if LIGHT[0] else 4, s == 0, .30, lip=s == 0)
    ridge(b, T @ T_((0, 0, h + .56)), w + 1.06, 'tile')
    for x in (-w / 2, w / 2):
        b.prism([(-.5, h + .1), (.5, h + .1), (0, h + .42)], .06, mat('cream'), .004, m=T @ T_((x, 0, 0)) @ Rz(90))


def flags(b, x0, x1, y0, y1, z, step=.62, m_='stone', T=I4, gap=.06, jit=.05):
    """stepping stones and flags: rough, rounded at their edges"""
    y = y0
    i = 0
    while y < y1 - .1:
        w, d = (x1 - x0) * b.r.uniform(.78, 1), step * b.r.uniform(.82, 1.05) - gap
        xo = b.r.uniform(-jit, jit)
        c = (x0 + x1) / 2 + xo
        pts = []
        for k in range(8):
            a = math.radians(22.5 + 45 * k)
            q = .56 + b.r.uniform(-.05, .03)
            pts.append((c + w * q * max(-.9, min(.9, math.cos(a) * 1.05)), y + d / 2 + d * q * max(-.9, min(.9, math.sin(a) * 1.05)), z))
        lo = [(p[0], p[1], z - .06) for p in pts]
        b.add(lo + pts, [[8 + k for k in range(8)]] + [[k, (k + 1) % 8, 8 + (k + 1) % 8, 8 + k] for k in range(8)], mat(m_), m=T)
        y += step
        i += 1


def paving(b, x0, x1, y0, y1, z, sx=.6, sy=.9, m_='paver', t=.05, bond=True):
    """slabs laid in running bond, each a little off level, on a dark bed"""
    b.poly([(x0, y0, z - .012), (x1, y0, z - .012), (x1, y1, z - .012), (x0, y1, z - .012)], 'soil')
    nx, k = max(1, round((x1 - x0) / sx)), 0
    sx = (x1 - x0) / nx
    V, F, N, E, TN = [], [], [], [], []
    for i in range(nx):
        y = y0 - (sy / 2 if bond and i % 2 else 0)
        while y < y1 - 1e-6:
            a, c = max(y, y0) + .004, min(y + sy, y1) - .004
            y += sy
            if c - a < .03:
                continue
            p, q = x0 + i * sx + .004, x0 + (i + 1) * sx - .004
            dz = [b.r.uniform(-.0015, .0015) for _ in range(4)]
            g = .006
            o = len(V)
            V += [(p, a, z - g), (q, a, z - g), (q, c, z - g), (p, c, z - g), (p + g, a + g, z + dz[0]), (q - g, a + g, z + dz[1]), (q - g, c - g, z + dz[2]), (p + g, c - g, z + dz[3])]
            F += [[o + 4, o + 5, o + 6, o + 7], [o, o + 1, o + 5, o + 4], [o + 1, o + 2, o + 6, o + 5], [o + 2, o + 3, o + 7, o + 6], [o + 3, o, o + 4, o + 7]]
            TN += [b.r.random()] * 8
            w, h = q - p, c - a
            E += [(0, w, 0, h), (w, 0, 0, h), (w, 0, h, 0), (0, w, h, 0)] + [(0, 0, 0, 0)] * 16
    b.add(V, F, mat(m_), edge=np.array(E, float))
    b.T[-1] = np.array(TN)


def plate(b, x0, x1, y0, y1, z, m_, nx=1, ny=1):
    """a flat piece of ground"""
    b.sheet(lambda u, v: (x0 + u * (x1 - x0), y0 + v * (y1 - y0), z + 0 * u), nx, ny, mat(m_), edge=False)


def kerb(b, a, c, z=.15, w=.18):
    """granite kerb stones from a to c, their road side on the right of the way"""
    a, c = Vector((*a, 0)), Vector((*c, 0))
    L = (c - a).length
    M = T_(a) @ Rz(math.degrees(math.atan2((c - a).y, (c - a).x)))
    n = max(1, round(L / .9))
    for i in range(n):
        b.bar(L * i / n + .002, L * (i + 1) / n - .002, 0, w, -.05, z + b.r.uniform(-.0015, .0015), 'granite', .012, m=M)


# ---------------------------------------------------------------- poles and wires
def street_pole(b, p, h=7.6, lamp_=None, face=0, watts=0.0, box=True):
    """a concrete street pole: bands, crossarms and insulators, its transformer, its lamp's arm towards -y turned by face"""
    M = T_(p) @ Rz(face)
    r = .15
    R_ = lambda z: r * (1 - .26 * z / h)
    b.lathe([(r * 1.02, -.05), (r, .02), (r * .74, h - .03), (r * .6, h), (0, h + .02)], mat('concrete'), 9 if LIGHT[0] else 14, m=M)
    b.lathe([(r * 1.35, -.05), (r * 1.3, .05), (r, .1)], mat('base'), 9 if LIGHT[0] else 14, m=M)
    for z in (1.2, 2.6, 4.3, 5.8)[::2 if LIGHT[0] else 1]:
        b.lathe([(R_(z), 0), (R_(z) + .007, .003), (R_(z) + .007, .05), (R_(z), .053)], mat('zinc'), 9 if LIGHT[0] else 14, m=M @ T_((0, 0, z)))
    b.slab(-.13, .13, -R_(1.9) - .012, -R_(1.9) + .02, 1.55, 2.25, 'white_metal', M)
    for i in range(7):
        z, q = 2.5 + i * .45, 1 if i % 2 else -1
        b.slab(*sorted((q * R_(z) * .9, q * (R_(z) + .15))), -.009, .009, z, z + .018, 'zinc', M)
    for z, w in ((h - .35, 1.7), (h - .95, 1.4)):
        b.bar(-w / 2, w / 2, -R_(z) - .08, -R_(z), z, z + .085, 'zinc', .006, m=M)
        for x in (-w * .46, -w * .24, w * .24, w * .46):
            b.lathe([(.012, 0), (.034, .024), (.018, .048), (.030, .07), (0, .105)][::2], mat('porcelain'), 5 if LIGHT[0] else 6, m=M @ T_((x, -R_(z) - .04, z + .085)))
        for q in (-1, 1):
            b.tube([(q * w * .30, -R_(z) - .04, z), (0, -R_(z), z - .34)], .011, mat('zinc'), 5, m=M)
    if box:
        z = h - 2.1
        b.lathe([(0, 0), (.17, 0), (.185, .02), (.185, .56), (.20, .575), (.14, .64), (0, .66)], mat('pvc'), 16, m=M @ T_((R_(z) + .23, 0, z)))
        for q in (.14, .44):
            b.slab(R_(z) - .02, R_(z) + .08, -.05, .05, z + q, z + q + .05, 'zinc', M)
    if lamp_:
        z = h * .70
        b.tube(kit.smooth_path([(0, -R_(z), z - .2), (0, -R_(z) - .25, z + .02), (0, -lamp_ * .6, z + .22), (0, -lamp_, z + .26)], 5), .024, mat('steel'), 8, m=M)
        k = M @ T_((0, -lamp_ - .26, z + .26)) @ Matrix.Diagonal((.72, 2.1, 1, 1))
        b.lathe([(.13, -.035), (.15, -.02), (.15, 0), (.12, .045), (.05, .07), (0, .075)], mat('steel'), 12 if LIGHT[0] else 20, m=k)
        b.lathe([(0, -.060), (.07, -.056), (.115, -.045), (.13, -.034)], mat('lamp_glow'), 12 if LIGHT[0] else 20, m=k)
        if watts:
            b.light(M @ Vector((0, -lamp_ - .26, z + .14)), watts, (1.0, .56, .36), .12, 'SPOT', to=(0, 0, -1), spread=125)
    return lambda i, k=0: tuple(M @ Vector(((-.46, -.24, .24, .46)[i] * (1.7, 1.4)[k], -R_(h) - .05, h - (.16, .76)[k])))


def wires(b, A, C, sag=.35, r=.011, n=10):
    """a wire hanging from A to C"""
    A, C = Vector(A), Vector(C)
    s = sag * b.r.uniform(.85, 1.2)
    b.tube([A.lerp(C, t) - Vector((0, 0, 4 * s * t * (1 - t))) for t in np.linspace(0, 1, n + 1)], r, mat('rubber'), 4, caps=False)


# ---------------------------------------------------------------- whole houses
def _has(x, k, d=None):
    return x.get(k, d) if isinstance(x, dict) else d


def house(coll, name, at, face, w, d, floors=2, h1=2.75, h2=2.45, axis='x', pitch=26, roof='tile', wall1=('lap', 'brown'), wall2=None, corner='post',
          front=(), front2=(), left=(), left2=(), right=(), right2=(), back=(), back2=(), gable=(), pent_=True, seed=0, seg=(3, 3), caps=(True, False), oe=.62, og=.42,
          footing=.32, more=None, tw=.33, tl=.38, flat=False, timber_=False, batten=None, gutters=True, hood='beam', fine=(), coarse=False):
    """a house: its stone footing, walls to the eaves and up the gables, openings, pent roof over the ground floor's front, roof.
    axis 'x': the ridge runs along the street (eaves to it), 'y': its gable faces it. The openings of each side and floor:
    tuples (kind, u0, z0, u1, z1, {options}), z from the floor: 'win' 'koshi' 'door' 'pdoor' 'shutter' 'amado' 'hole'.
    more: f(b, sides) for what is its own. Returns (object, frames)"""
    b = B(name, seed)
    S = sides(w, d)
    H = footing + h1 + (h2 if floors == 2 else 0)
    wall2 = wall2 or wall1
    t = math.tan(math.radians(pitch))
    for k, T in S.items():                                               # the footing
        L = w if k in ('front', 'back') else d
        n = max(1, round(L / (2.2 if LIGHT[0] else .9)))
        for i in range(n):
            if k == 'front':
                b.bar(-L / 2 + L * i / n + .002, -L / 2 + L * (i + 1) / n - .002, -.06, .12, -.16, footing, 'base', .014, m=T)
            else:
                b.slab(-L / 2 + L * i / n + .003, -L / 2 + L * (i + 1) / n - .003, -.06, .0, -.16, footing, 'base', T, skip='y1 z0')
    if axis == 'x':
        under = {'left': lambda u: z_top + (d / 2 - abs(u)) * t, 'right': lambda u: z_top + (d / 2 - abs(u)) * t}
    else:
        under = {'front': lambda u: z_top + (w / 2 - abs(u)) * t, 'back': lambda u: z_top + (w / 2 - abs(u)) * t}
    z_top = H
    zm = footing + h1
    fine_ = lambda k: k == 'front' or k in fine
    for k, T in S.items():
        L = w if k in ('front', 'back') else d
        lo = {'front': front, 'left': left, 'right': right, 'back': back}[k]
        up = {'front': front2, 'left': left2, 'right': right2, 'back': back2}[k] if floors == 2 else ()
        ops = [(o, footing) for o in lo] + [(o, zm) for o in up]
        holes = []
        for o, z in ops:
            holes.append((o[1], o[2] + z, o[3], o[4] + z))
        topf = H if flat or k not in under else under[k]
        st1, m1 = (wall1[k] if isinstance(wall1, dict) else wall1)
        st2, m2 = (wall2[k] if isinstance(wall2, dict) else wall2)
        if floors == 2 or (st1, m1) != (st2, m2):
            wall(b, T, -L / 2, L / 2, footing, zm, holes, st1, m1, batten=batten, fine=fine_(k))
            wall(b, T, -L / 2, L / 2, zm, topf, holes, st2, m2, batten=batten, fine=fine_(k))
        else:
            wall(b, T, -L / 2, L / 2, footing, topf, holes, st1, m1, batten=batten, fine=fine_(k))
        for s in (-1, 1):                                                # the corner posts
            (b.bar if k == 'front' else b.slab)(s * L / 2 - .06, s * L / 2 + .06, -.035, .05, footing - .02, H + (.02 if not flat else 0), corner, m=T, along=2)
        b.slab(-L / 2, L / 2, -.045, .0, footing - .02, footing + .10, corner, T, skip='y1')
        if floors == 2:
            b.slab(-L / 2, L / 2, -.042, .0, zm - .09, zm + .09, corner, T, skip='y1')
        if timber_ and st2 == 'plain':
            n = max(2, round(L / 1.5))
            us = [-L / 2 + L * i / n for i in range(1, n)]
            z0 = zm if floors == 2 else footing
            us = [u for u in us if not any(h_[0] - .1 < u < h_[2] + .1 and h_[3] > z0 for h_ in holes)]
            timber(b, T, us, [H - .06], -L / 2, L / 2, z0, H, corner)
        if k in under and not flat:                                      # the gable's tie beam and its louvre
            b.slab(-L / 2, L / 2, -.04, 0, H - .08, H + .08, corner, T, skip='y1')
            zg = H + (L / 2) * t * .42
            b.slab(-.26, .26, -.05, .0, zg, zg + .34, corner, T, skip='y1')
            for i in range(2 if LIGHT[0] else 4):
                b.slab(-.22, .22, -.07, -.03, .0, .012, corner, T @ T_((0, 0, zg + .05 + i * .075)) @ Rx(0))
        for o, z in ops:
            kind, hh, q = o[0], (o[1], o[2] + z, o[3], o[4] + z), (o[5] if len(o) > 5 else {})
            if kind == 'win':
                window(b, T, hh, **{**dict(m_=corner, bev=k == 'front' and z == footing), **q})
            elif kind == 'hole':
                continue
            else:
                {'koshi': koshi, 'door': sliding_door, 'pdoor': panel_door, 'shutter': shutter, 'amado': amado}[kind](b, T, hh, **q)
    if flat:
        b.slab(-w / 2 - .02, w / 2 + .02, -.02, d + .02, H - .12, H, 'concrete')
        for k, T in S.items():
            L = w if k in ('front', 'back') else d
            b.bar(-L / 2 - .05, L / 2 + .05, -.05, .12, H, H + .55, wall2[1] if not isinstance(wall2, dict) else 'concrete', .01, m=T)
            b.bar(-L / 2 - .08, L / 2 + .08, -.08, .15, H + .55, H + .61, 'steel', .008, m=T)
    elif axis == 'x':
        gable_roof(b, w, d, H, pitch, oe, og, roof, seg, caps, tw=tw, tl=tl, lip=not coarse, high=floors == 2)
        if gutters:
            ze = H - oe * t + .05
            gutter(b, I4, -w / 2 - og, w / 2 + og, ze, -oe + .03, 1 if seed % 2 else -1, .18)
            LIGHT[0] or gutter(b, S['back'], -w / 2 - og, w / 2 + og, ze, -oe + .03, 1, .18)
    else:
        gable_roof(b, d, w, H, pitch, oe, og, roof, seg, caps, T=T_((w / 2, d / 2, 0)) @ Rz(90), tw=tw, tl=tl, lip=not coarse, high=floors == 2)
        if gutters:
            ze = H - oe * t + .05
            for k, s in (('left', 1), ('right', -1)):
                gutter(b, S[k], -d / 2 - og, d / 2 + og, ze, -oe + .03, s, .18)
    if pent_ and floors == 2:
        q = pent_ if isinstance(pent_, dict) else {}
        u0, u1 = q.get('u', (-w / 2 - .15, w / 2 + .15))
        pent(b, I4, u0, u1, zm - .02 + q.get('up', 0), q.get('run', .9), q.get('pitch', 20), q.get('m', roof), brackets=[u0 + .3, u1 - .3])
    if more:
        more(b, S, H)
    return b.done(at, face, coll)


# ---------------------------------------------------------------- the crossing road's arms, alike on both sides but for what stands there
NEAR, FARK = 28.8, 959.5 * 1.41 / 31.10               # (the street's own kerbs: its near one and its far one, Y)
YN, YF_ = 26.1, 45.9                                  # the fronts of the two rows


def arm_ground(b, s, gaps=((15.25, 17.75),), x1=46.0, far0=14.0):
    """the pavements of an arm (s: -1 left, 1 right), from the street's own pavers on; the lane's mouth left in asphalt"""
    e = 14.0
    for g0, g1 in tuple(gaps) + ((x1, x1),):
        if g0 > e:
            paving(b, *sorted((s * e, s * g0)), YN - .1, NEAR - .18, WALK, .85, 1.2)
        if g1 > g0:
            plate(b, *sorted((s * g0, s * g1)), YN - .1, NEAR - .18, WALK - .004, 'asphalt')
        e = g1
    paving(b, *sorted((s * far0, s * x1)), FARK + .18, YF_ + .1, WALK, .8, 1.2)


def land(b, s, P, top='moss', z=WALK, step=.9):
    """a piece of planted ground won over the road: P its edge [(x, y), ...] (x from the middle, outwards), kerbed"""
    P = [(s * p[0], p[1]) for p in kit.smooth_path([(x, y, 0) for x, y in P], 5)]
    pts = [(x, y, z) for x, y in P]
    a = sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(pts, pts[1:] + pts[:1]))
    pts = pts if a > 0 else pts[::-1]
    b.poly(pts, top)
    cx, cy = sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)
    for p, q in zip(pts, pts[1:] + pts[:1]):
        d = Vector((q[0] - p[0], q[1] - p[1], 0))
        if d.length < .05 or min(p[1], q[1]) <= NEAR + .02 and max(p[1], q[1]) <= NEAR + .02 or min(p[1], q[1]) >= FARK - .02:
            continue
        n = Vector((-d.y, d.x, 0)).normalized() * .18                 # (inwards, the points turning left)
        b.hexa([(p[0], p[1], -.05), (q[0], q[1], -.05), (q[0] + n.x, q[1] + n.y, -.05), (p[0] + n.x, p[1] + n.y, -.05),
                (p[0], p[1], z + .012), (q[0], q[1], z + .012), (q[0] + n.x, q[1] + n.y, z + .012), (p[0] + n.x, p[1] + n.y, z + .012)], 'granite')


def verges(b, col, s, seed=0, far=(18.0, 41.5), near=(26.6, 40.5)):
    """two planted strips won over the broad road: street trees and clipped azaleas on the far side, a shorter one on the near
    side; 9.9 m of road stay clear between them. With them the road's worn lines: a broken middle line, the two edges"""
    q = np.random.default_rng(seed + 500)
    trees = [], []                                                               # (the pink ones, the green ones: one shape each)
    for (a, c), y0, d in ((far, FARK, -2.5), (near, NEAR, 2.3)):
        land(b, s, [(a, y0), (a + .5, y0 + d * .72), (a + 1.7, y0 + d), ((a + c) / 2, y0 + d), (c - 1.7, y0 + d), (c - .5, y0 + d * .72), (c, y0), ((a + c) / 2, y0)], 'soil')
        n = round((c - a) / 6.2)
        for i in range(n):
            x, y = a + (c - a) * (i + .5) / n, y0 + d * .55
            trees[(i + (d > 0)) % 2].append((s * x, y, WALK, q.uniform(.91, 1.09)))
            if i < n - 1:
                xh = x + (c - a) / n / 2
                b.slab(s * xh - 1.1, s * xh + 1.1, *sorted((y0 + d * .30, y0 + d * .78)), WALK - .02, WALK + .50, 'dark_leaf', tone=.3)
                rose = (i + (d > 0)) % 3 == 0
                k = 240 if rose else 110
                u, v, t = q.random((3, k))
                P = np.stack([s * xh - 1.15 + 2.3 * u, y0 + d * (.27 + .54 * v), np.where(t < .55, WALK + .52, WALK + .08 + .45 * q.random(k))], 1)
                P[t > .78, 1] = y0 + d * .80
                P[(t > .55) & (t <= .78), 1] = y0 + d * .28
                b.leaves(P, .085 if rose else .15, 'azalea' if rose else 'bushy', .3)
    for i in range(11):                                                          # the middle line, worn
        x = 12.5 + 3.3 * i
        kit_line(b, s * x, s * (x + 1.9), 36.05, 36.17)
    for y in (31.45, 40.62):
        for i in range(6):
            x = 18.4 + 3.9 * i
            kit_line(b, s * x, s * (x + 3.88), y, y + .12)
    side = 'left' if s < 0 else 'right'
    grove(col, side + '_pink_tree', lambda t: tree(t, (0, 0, 0), 4.3, 1.35, 'blossom', 'bark_c', 5300, .064, trunk=.075, limbs=6, seed=seed + 40, flat=.8, first=.45), trees[0], seed)
    grove(col, side + '_green_tree', lambda t: tree(t, (0, 0, 0), 4.3, 1.40, 'green', 'bark_c', 4200, .145, trunk=.075, limbs=6, seed=seed + 41, flat=.8, first=.45), trees[1], seed + 1)


def kit_line(b, x0, x1, y0, y1):
    """a stroke of old road paint"""
    b.poly([(min(x0, x1), y0, .006), (max(x0, x1), y0, .006), (max(x0, x1), y1, .006), (min(x0, x1), y1, .006)], 'road_paint')


def bend(b, s, seed=0, kinds=('green', 'cedar')):
    """the double bend that ends an arm's view: the near side comes forward from 45 to 57 m, then the far side from 58 m, each
    planted with trees; 7.3 m of road stay clear all along for a bus"""
    q = np.random.default_rng(seed)
    near = [(44.2, NEAR), (46.2, 30.2), (47.6, 33.6), (49.8, 35.7), (52.6, 35.7), (54.8, 33.6), (56.0, 30.2), (57.6, NEAR), (51, NEAR)]
    far = [(54.8, FARK), (57.2, 41.4), (59.2, 37.6), (62.5, 36.3), (67, 36.3), (71, 37.5), (74, FARK), (64, FARK)]
    land(b, s, near)
    land(b, s, far)
    for i, (x, y, h, r) in enumerate(((49.2, 32.2, 7.4, 2.6), (53.2, 31.8, 8.4, 2.9))):
        tree(b, (s * x, y, WALK), h, r, kinds[0], 'bark', 2400, .31, trunk=.17, limbs=6, seed=seed + i, flat=.75, first=.30)
    for i, (x, y) in enumerate(((60.4, 40.0), (63.4, 38.4), (66.9, 40.2), (63.4, 42.2))):
        cedar(b, (s * x, y, WALK), q.uniform(8.5, 11.5), q.uniform(2.0, 2.5), seed + 20 + i, 300, size=.48, base=.06)
    for i, (x, y) in enumerate(((47.9, 31.4), (49.8, 34.4), (52.4, 34.6), (54.4, 32.0), (51.0, 30.2), (59.4, 39.4), (61.8, 37.5), (64.8, 37.3), (58.6, 42.2), (67.8, 37.5))):
        bush(b, (s * x, y, WALK + .2), (q.uniform(.8, 1.2), q.uniform(.7, 1.0), q.uniform(.7, 1.15)), 56, ('bushy', 'green', 'azalea', 'bushy')[i % 4], .21)
    for x, y in ((47.1, 32.0), (48.3, 34.0), (49.6, 35.2), (51.2, 35.45), (57.6, 41.6), (58.5, 39.5), (59.7, 37.8)):      # the bend's white posts, their red glass
        b.lathe([(.06, -.05), (.06, .78), (.05, .82), (0, .83)], mat('white_metal'), 9, m=T_((s * x, y, WALK)))
        b.slab(s * x - .065, s * x + .065, y - .03, y + .03, WALK + .60, WALK + .68, 'vermilion')


def neighbour(b, at, face, w, d, floors=2, axis='x', m_='grey', roof='tile', pitch=26, seed=0):
    """a house of the second row, seen over a fence or a roof at 15 m and more: its walls, gables, ribbed tiles, its closed windows in
    relief with their sills and hoods (some 400 triangles)"""
    r = kit.rng(('neighbour', seed))
    M = T_(at) @ Rz(math.degrees(kit.turn(face)))
    H, t = .3 + 2.6 * floors, math.tan(math.radians(pitch))
    S = sides(w, d)
    for k, T in S.items():
        L, o = (w, d) if k in ('front', 'back') else (d, w)
        g = (k in ('left', 'right')) == (axis == 'x')
        pts = [(-L / 2, 0, -.2), (L / 2, 0, -.2), (L / 2, 0, H)] + ([(0, 0, H + L / 2 * t)] if g else []) + [(-L / 2, 0, H)]
        b.poly(pts, m_, M @ T, tone=.5)
        b.slab(-L / 2, L / 2, -.05, 0, .1, .35, 'base', M @ T, skip='y1 z0')
        if floors == 2:
            b.slab(-L / 2, L / 2, -.04, 0, 2.85, 2.98, 'post', M @ T, skip='y1 x0 x1')
        for f in range(floors):
            n = max(1, round(L / 3.2))
            for i in range(n):
                if r.random() < .2:
                    continue
                u, z, ww, h = -L / 2 + L * (i + .5) / n + r.uniform(-.3, .3), .3 + 2.6 * f + .85, r.uniform(.45, .85), r.uniform(.45, .6)
                b.slab(u - ww - .05, u + ww + .05, -.06, 0, z - .06, z + 2 * h + .06, 'post', M @ T, skip='y1')
                b.slab(u - ww, u - .02, -.07, -.05, z, z + 2 * h, r.choice(('glass_dark', 'curtain', 'paper')), M @ T, skip='y1 x0 z0 z1')
                b.slab(u + .02, u + ww, -.075, -.05, z, z + 2 * h, r.choice(('glass_dark', 'curtain')), M @ T, skip='y1 x1 z0 z1')
    a, c, R = (w, d, M) if axis == 'x' else (d, w, M @ T_((w / 2, d / 2, 0)) @ Rz(90))
    if axis == 'y':
        R = M @ T_((w / 2, d / 2, 0)) @ Rz(90)
    oe, L, W = .5, (c / 2 + .5) / math.cos(math.radians(pitch)), a + .7
    ze = H - oe * t + .08
    for Q in (R @ T_((0, -oe, ze)) @ Rx(pitch), R @ T_((0, c + oe, ze)) @ Rz(180) @ Rx(pitch)):
        if roof.startswith('tile'):
            runs(b, Q, W, L, .42, roof, 1)
            b.slab(-W / 2, W / 2, 0, L, -.10, 0, 'beam', Q, skip='z1 y1')
        else:
            slope(b, Q, W, L, roof, rafters=0)
    b.slab(-W / 2, W / 2, -.14, .14, -.05, .22, roof, R @ T_((0, c / 2, ze + (c / 2 + oe) * t)))


def far_tree(b, p, h=8.0, r=2.6, seed=0, m_='green', n=100, size=None):
    """a tree of the quarter's edge: its trunk, five limbs, its broad leaves in clumps round their ends, the sky between them"""
    q = np.random.default_rng(seed)
    p = np.array(p, float)
    fork = p + (q.normal(0, .15), q.normal(0, .15), h * .36)
    top = p + (q.normal(0, r * .1), q.normal(0, r * .1), h * .80)
    b.tube([tuple(p - (0, 0, .3)), tuple(fork), tuple(top)], [.17, .11, .03], mat('bark'), 5, caps=False)
    ends, a0 = [(top, r * .56)], q.uniform(0, 6)
    for i in range(5):
        a = a0 + i * 1.257 + q.uniform(-.3, .3)
        e = p + (math.cos(a) * r * .60, math.sin(a) * r * .60, h * q.uniform(.50, .70))
        b.tube([tuple(fork + (top - fork) * (i % 3) * .2), tuple(e)], [.07, .03], mat('bark'), 3, caps=False)
        ends.append((e, r * q.uniform(.46, .58)))
    foliage(b, ends, n, size or r * .12, m_, r * .32, seed, .78, twigs=False)


def thicket(b, x0, x1, y0, y1, z, h, n, m_='bushy', seed=0):
    """undergrowth under the trees of a wood, n sprays over its dark mass: closes what one sees between the trunks"""
    q = np.random.default_rng(seed)
    along = x1 - x0 > y1 - y0
    L = max(x1 - x0, y1 - y0)
    k = max(3, round(L / 1.25))
    t = np.linspace(0, 1, k + 1)
    w, hh = q.uniform(-.28, .28, (2, k + 1)), h * (.62 + .22 * np.sin(t * L * .8 + q.uniform(0, 6)) + q.uniform(-.16, .16, k + 1))
    a, c = (y0, y1) if along else (x0, x1)
    m = (a + c) / 2
    rows = [(np.full(k + 1, a) + w[0], np.zeros(k + 1) - .1), (m - (m - a) * .45 + w[1], hh * .92), (m + (c - m) * .45 + w[0], hh), (np.full(k + 1, c) + w[1], np.zeros(k + 1) - .1)]
    V = np.concatenate([np.stack([x0 + t * L if along else o, o if along else y0 + t * L, z + e], 1) for o, e in rows])
    F = [[g * (k + 1) + i, g * (k + 1) + i + 1, (g + 1) * (k + 1) + i + 1, (g + 1) * (k + 1) + i] for g in range(3) for i in range(k)]
    b.add(V, F if along else [f[::-1] for f in F], mat('dark_leaf'), smooth=True, tone=.3)
    P = np.stack([q.uniform(x0, x1, n), q.uniform(y0, y1, n), z + h * q.uniform(.12, 1.0, n)], 1)
    b.leaves(P, h * .30, m_, .25, tone=(P[:, 2] - z) / h)


def export(name, obs):
    """the part's light web file (plain colours: the kit's export_glb)"""
    path = os.path.join(ROOT, 'assets', 'world_parts', name + '.glb')
    kit.export_glb(obs, path)
    before = set(bpy.data.objects)                                               # (its shapes then compressed, as street.glb's)
    bpy.ops.import_scene.gltf(filepath=path)
    new = [o for o in bpy.data.objects if o not in before]
    first = {}                                                                    # (the trees of a grove keep one shape between them)
    for o in sorted((o for o in new if o.type == 'MESH'), key=lambda o: o.name):
        co = np.empty(len(o.data.vertices) * 3, np.float32)
        o.data.vertices.foreach_get('co', co)
        k = (len(co), len(o.data.polygons)) + tuple(np.round(co[:30], 3)) + tuple(np.round(co[-30:], 3))
        o.data = first.setdefault(k, o.data)
    bpy.ops.object.select_all(action='DESELECT')
    for o in new:
        o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', use_selection=True, export_yup=True, export_lights=True, export_texcoords=False,
                              export_draco_mesh_compression_enable=True, export_draco_mesh_compression_level=7)
    for o in new:
        bpy.data.objects.remove(o)
    return path


def main(name, build, views, stage=None):
    """blender -b --factory-startup -P tools/world/<part>.py -- [--glb] [--render DIR [--views a,b] [--samples N] [--scale S]]: the
    part alone on the street's ground under the kit's evening"""
    a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    opt = lambda k, d=None: a[a.index(k) + 1] if k in a else d
    scene = kit.new_scene()
    col = bpy.data.collections.new(name)
    scene.collection.children.link(col)
    build(col)
    print('%s: %d objects, %d triangles, %d materials' % (name, len(col.all_objects), tris(col.all_objects), len({s.material for o in col.all_objects if o.type == 'MESH' for s in o.material_slots})))
    for o in sorted((o for o in col.all_objects if o.type == 'MESH'), key=lambda o: -tris([o])):
        print('   %-28s %7d' % (o.name, tris([o])))
    if '--glb' in a:
        print(export(name, list(col.all_objects)))
    d = opt('--render')
    if d:
        os.makedirs(d, exist_ok=True)
        import street
        street.kit = kit
        g = bpy.data.collections.new('street')
        scene.collection.children.link(g)
        street.build(g)
        kit.evening_light()
        street.light_links(scene)
        for v in (opt('--views') or ','.join(views)).split(','):
            eye, to, lens = views[v]
            kit.shot(os.path.join(d, v + '.png'), kit.view_camera(eye, to, lens), (960, 540), float(opt('--scale', '1')), samples=int(opt('--samples', '32')))
