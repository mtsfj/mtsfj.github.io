"""The GAME arcade at the street's right end, a complete building (Blender 5.3.1).

  blender -b --factory-startup -P tools/world/arcade.py -- --render DIR [--shots front,close,back] [--scale 0.5]
                                                           [--spp 64] [--orbit] [--glb FILE]
  build(collection) puts the building alone into a collection; the street round it (context()) is for the proofs only.

World space: metres, x right, y = depth from the eye, z up, the eye at (0, 0, 1.41); road at z 0, sidewalk at 0.15.
Poster column c on the facade (x = 4.62) is depth 4432.9 / (c - 700); row r at depth d is height 1.41 - (r - 615) d / 959.5.
Every picture in here (screens, posters, signs) is drawn below, pixel by pixel; nothing is loaded.

THE NAMES TO ANIMATE (each its own object; a screen is one flat quad, UV 0..1 from its bottom left, facing its player, nothing before it):
  screen_arcade_1 .. 7     the painted row, left to right as painted (1 to 3 are the ones seen through the door)
  screen_arcade_8 .. 11    the uprights along the right-hand wall, left to right as one faces them
  screen_arcade_12, 13     the white cabinets facing the door (far, near)     14, 15   the two behind them
  screen_claw_1, _2        the claw machines' display, on top of them (1: the painted one)      screen_fuse   the fuse box's letters
  screen_arcade_16         the racing seat                                    screen_arcade_office   the computer upstairs (no game on it)
  (1 to 7 are upright, .75 wide for 1 high, as painted; 8 to 16 are 1.03 wide for 1 high, as the page's games are)
  (no screen hangs on a wall, in the painting or here: no screen_arcade_wall_*)
  light_game_bulbs_a, _b, _c   the sign's bulbs, every third one, in the order of the chase (a is the lit one at rest)
  light_game_letters, light_game_claw, light_game_band   the sign's golden letters, pink panel, cyan band
  light_neon_painted       the pink tube seen through the door
  light_neon_wall_violet, light_neon_wall_pink, light_neon_back, light_neon_ceiling_1 .. 4   the room's other tubes
  light_blade_frame, light_blade_kana   the upright sign by the door
  light_vend                            the tube in the drinks machine
  light_claw_1, light_claw_2   the claw machines' lit parts (1: the painted one)
  arcade_solo_*            what the big building and the ramen shop hide (the store behind the slanting partition): only when the
                           arcade is shown alone; lights named arc_solo_* go with them
"""
import bpy, math, os, random, sys
import numpy as np
from mathutils import Matrix, Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.dont_write_bytecode = True
import kit                                      # the street's camera, dusk and proofs

FX = 4.62                      # the facade's plane
EX, EY, EZ = 0.0, 0.0, 1.41    # the eye
FL, SILL, SW = 0.17, 0.19, 0.15   # arcade floor, stone sill, sidewalk
CEIL = 3.2
Y0, Y1, Y2 = 4.0, 7.35, 11.4   # front block near end, far end, rear wing's far end
WX, WY = 6.2, 9.1               # the room's left side: a partition slanting along the painter's own sight line, from the pier to here
XB, XU = 10.2, 6.4             # back wall, the upper storey's street wall
R = random.Random(7)


def roof_h(x):                 # crest line of the lean-to's tiles, read off its painted far edge
    t = x - 4.2
    return 3.165 + .50 * t


# ------------------------------------------------------------------ geometry
def T(x=0, y=0, z=0, rz=0, s=1.0):
    return Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(rz), 4, 'Z') @ Matrix.Scale(s, 4)


def solo(ob, name):
    """Cuts what stands left of the room's partition (x < WX, past the front block), and the wing's roof fittings, out of ob, into an object of its own."""
    import bmesh
    bm = bmesh.new(); bm.from_mesh(ob.data); far = lambda f: min(v.co.y for v in f.verts) > Y1 - .03 and f.calc_center_median().y > Y1 + .004
    fs = [f for f in bm.faces if far(f) and min(v.co.x for v in f.verts) < WX - 1e-4 < WX + 1e-4 < max(v.co.x for v in f.verts)]
    bmesh.ops.bisect_plane(bm, geom=list({*fs, *(e for f in fs for e in f.edges), *(v for f in fs for v in f.verts)}), dist=1e-5, plane_co=(WX, 0, 0), plane_no=(1, 0, 0))
    b2 = bm.copy(); hid = lambda f: far(f) and (f.calc_center_median().x < WX or (f.calc_center_median().y > 8.22 and min(v.co.z for v in f.verts) > 3.455))
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if hid(f)], context='FACES'); bmesh.ops.delete(b2, geom=[f for f in b2.faces if not hid(f)], context='FACES')
    me = ob.data.copy(); b2.to_mesh(me); bm.to_mesh(ob.data); o2 = bpy.data.objects.new(name, me); me.name = name; [c.objects.link(o2) for c in ob.users_collection]; return o2


class Geo:
    """Gathers pieces per material; each piece carries its own random value and its worn edges (attribute 'pv')."""
    def __init__(self, name):
        self.name, self.v, self.f, self.m, self.sm, self.pv, self.uv = name, [], [], [], [], [], []
        self.mats, self.M, self.stack = [], Matrix(), []

    def push(self, m): self.stack.append(self.M); self.M = self.M @ m
    def pop(self): self.M = self.stack.pop()

    def add(self, mat, verts, faces, wear=None, smooth=False, uvs=None, rnd=None):
        if mat not in self.mats: self.mats.append(mat)
        mi, o = self.mats.index(mat), len(self.v)
        self.v += [tuple(self.M @ Vector(p)) for p in verts]
        rnd = R.random() if rnd is None else rnd
        for i, f in enumerate(faces):
            self.f.append([o + k for k in f]); self.m.append(mi)
            self.sm.append(smooth if isinstance(smooth, bool) else smooth[i])
            self.pv.append((wear[i] if wear else 0.0, rnd))
            self.uv.append(uvs[i] if uvs else [(0, 0)] * len(f))

    # a box with chamfered edges, optionally turned (rot: Matrix) about its centre
    def box(self, mat, x0, x1, y0, y1, z0, z1, b=.006, rot=None, rnd=None):
        x0, x1 = min(x0, x1), max(x0, x1); y0, y1 = min(y0, y1), max(y0, y1); z0, z1 = min(z0, z1), max(z0, z1)
        c = Vector(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)); h = ((x1 - x0) / 2, (y1 - y0) / 2, (z1 - z0) / 2)
        b = min(b, .45 * min(h) * 2 * .99) if b else 0
        if not b:
            vs = [Vector((sx * h[0], sy * h[1], sz * h[2])) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]
            fs = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
            w = [0] * 6
        else:
            vs, idx = [], {}
            for sx in (-1, 1):
                for sy in (-1, 1):
                    for sz in (-1, 1):
                        for a in range(3):
                            p = [sx * (h[0] - b), sy * (h[1] - b), sz * (h[2] - b)]
                            p[a] = (sx, sy, sz)[a] * h[a]
                            idx[(sx, sy, sz, a)] = len(vs); vs.append(Vector(p))
            fs, w = [], []
            def F(keys, n, wr):
                ks = [idx[k] for k in keys]; q = [vs[k] for k in ks]
                if (q[1] - q[0]).cross(q[2] - q[1]).dot(Vector(n)) < 0: ks.reverse()
                fs.append(ks); w.append(wr)
            for a in range(3):
                o = [i for i in range(3) if i != a]
                for s in (-1, 1):
                    ks = []
                    for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                        k = [0, 0, 0]; k[a] = s; k[o[0]] = u; k[o[1]] = v; ks.append((*k, a))
                    n = [0, 0, 0]; n[a] = s; F(ks, n, 0)
                for u in (-1, 1):
                    for v in (-1, 1):
                        k0 = [0, 0, 0]; k0[o[0]] = u; k0[o[1]] = v; k1 = list(k0); k0[a] = -1; k1[a] = 1
                        n = [0, 0, 0]; n[o[0]] = u; n[o[1]] = v
                        F([(*k0, o[0]), (*k1, o[0]), (*k1, o[1]), (*k0, o[1])], n, 1)
            for sx in (-1, 1):
                for sy in (-1, 1):
                    for sz in (-1, 1): F([(sx, sy, sz, a) for a in range(3)], (sx, sy, sz), 1)
        if rot is not None: vs = [rot @ v for v in vs]
        self.add(mat, [v + c for v in vs], fs, w, rnd=rnd)

    # box by centre and size, turned by degrees about x, y, z
    def cb(self, mat, c, s, rx=0, ry=0, rz=0, b=.006, rnd=None):
        rot = Matrix.Rotation(math.radians(rz), 3, 'Z') @ Matrix.Rotation(math.radians(ry), 3, 'Y') @ Matrix.Rotation(math.radians(rx), 3, 'X')
        self.box(mat, c[0] - s[0] / 2, c[0] + s[0] / 2, c[1] - s[1] / 2, c[1] + s[1] / 2, c[2] - s[2] / 2, c[2] + s[2] / 2, b, rot, rnd)

    # a bar of rectangular section from p to q
    def bar(self, mat, p, q, w, h=None, b=.004):
        p, q = Vector(p), Vector(q); d = q - p; h = h or w
        rot = d.to_track_quat('Y', 'Z').to_matrix(); c = (p + q) / 2; L = d.length
        self.box(mat, c.x - w / 2, c.x + w / 2, c.y - L / 2, c.y + L / 2, c.z - h / 2, c.z + h / 2, b, rot)

    # profile [(r, t)] turned round the axis from p along d
    def lathe(self, mat, p, d, prof, seg=16, smooth=True, close=False):
        p, d = Vector(p), Vector(d).normalized(); u = d.orthogonal().normalized(); w = d.cross(u)
        vs = [p + d * t + (u * math.cos(2 * math.pi * k / seg) + w * math.sin(2 * math.pi * k / seg)) * r for r, t in prof for k in range(seg)]
        fs, wr = [], []
        for i in range(len(prof) - 1):
            ln = math.hypot(prof[i + 1][0] - prof[i][0], prof[i + 1][1] - prof[i][1])
            for k in range(seg):
                k2 = (k + 1) % seg
                fs.append((i * seg + k, i * seg + k2, (i + 1) * seg + k2, (i + 1) * seg + k)); wr.append(1 if ln < .012 else 0)
        fs.append(tuple(range(seg - 1, -1, -1))); wr.append(0)
        n = len(prof) - 1; fs.append(tuple(n * seg + k for k in range(seg))); wr.append(0)
        self.add(mat, vs, fs, wr, [smooth] * (len(fs) - 2) + [False, False])

    def cyl(self, mat, p, q, r, seg=14, b=.004, r2=None):
        p, q = Vector(p), Vector(q); L = (q - p).length; r2 = r if r2 is None else r2; b = min(b, r * .4, r2 * .4, L * .3)
        self.lathe(mat, p, q - p, [(r - b, 0), (r, b), (r2, L - b), (r2 - b, L)], seg)

    # a pipe through points, its corners rounded
    def tube(self, mat, pts, r, seg=10, bend=.05, clips=None):
        P = [Vector(p) for p in pts]; out = [P[0]]
        for i in range(1, len(P) - 1):
            a, b_, c = P[i - 1], P[i], P[i + 1]
            k = min(bend, (a - b_).length * .45, (c - b_).length * .45)
            s, e = b_ + (a - b_).normalized() * k, b_ + (c - b_).normalized() * k
            out += [s.lerp(b_, t).lerp(b_.lerp(e, t), t) for t in (0, .33, .67, 1)]
        out.append(P[-1])
        vs, u = [], (out[1] - out[0]).orthogonal().normalized()
        for i, p in enumerate(out):
            d = (out[min(i + 1, len(out) - 1)] - out[max(i - 1, 0)]).normalized()
            u = (u - d * u.dot(d)).normalized(); w = d.cross(u)
            vs += [p + (u * math.cos(2 * math.pi * k / seg) + w * math.sin(2 * math.pi * k / seg)) * r for k in range(seg)]
        n = len(out)
        fs = [(i * seg + k, i * seg + (k + 1) % seg, (i + 1) * seg + (k + 1) % seg, (i + 1) * seg + k) for i in range(n - 1) for k in range(seg)]
        fs += [tuple(range(seg - 1, -1, -1)), tuple((n - 1) * seg + k for k in range(seg))]
        self.add(mat, vs, fs, None, [True] * (len(fs) - 2) + [False] * 2)

    # a padded, rounded block
    def pad(self, mat, c, size, rx=0, e=.35, seg=28):
        pw = lambda v: math.copysign(abs(v) ** e, v); rot = Matrix.Rotation(math.radians(rx), 3, 'X'); n = seg // 2
        self.sheet(mat, [[tuple(Vector(c) + rot @ Vector((size[0] / 2 * pw(math.cos(a)) * pw(math.cos(t)), size[1] / 2 * pw(math.cos(a)) * pw(math.sin(t)), size[2] / 2 * pw(math.sin(a))))) for t in [2 * math.pi * k / seg for k in range(seg + 1)]] for a in [math.pi * j / n - math.pi / 2 for j in range(n + 1)]])

    def ball(self, mat, c, r, s=(1, 1, 1), seg=14, rot=None):
        rg = seg // 2; vs = [Vector((0, 0, -1))]
        for i in range(1, rg):
            a = math.pi * i / rg - math.pi / 2
            vs += [Vector((math.cos(a) * math.cos(2 * math.pi * k / seg), math.cos(a) * math.sin(2 * math.pi * k / seg), math.sin(a))) for k in range(seg)]
        vs.append(Vector((0, 0, 1))); fs = []
        for k in range(seg):
            k2 = (k + 1) % seg; fs.append((0, 1 + k2, 1 + k))
            for i in range(rg - 2): fs.append((1 + i * seg + k, 1 + i * seg + k2, 1 + (i + 1) * seg + k2, 1 + (i + 1) * seg + k))
            fs.append((len(vs) - 1, 1 + (rg - 2) * seg + k, 1 + (rg - 2) * seg + k2))
        rot = rot or Matrix.Identity(3)
        self.add(mat, [rot @ Vector((v.x * s[0], v.y * s[1], v.z * s[2])) * r + Vector(c) for v in vs], fs, None, True)

    # polygon (a, b) in the plane given by origin o and axes ua, ub, thickened by t along un; cap UVs over its box
    def prism(self, mat, o, ua, ub, un, poly, t, b=.004, capmat=None):
        o, ua, ub, un = Vector(o), Vector(ua), Vector(ub), Vector(un)
        area = sum(poly[i][0] * poly[(i + 1) % len(poly)][1] - poly[(i + 1) % len(poly)][0] * poly[i][1] for i in range(len(poly)))
        if (area > 0) != (ua.cross(ub).dot(un) > 0): poly = poly[::-1]
        n = len(poly); ins = []
        A = [Vector(p) for p in poly]
        orient = 1 if sum(A[i].x * A[(i + 1) % n].y - A[(i + 1) % n].x * A[i].y for i in range(n)) > 0 else -1
        for i in range(n):
            e0, e1 = (A[i] - A[i - 1]).normalized(), (A[(i + 1) % n] - A[i]).normalized()
            n0, n1 = Vector((-e0.y, e0.x)) * orient, Vector((-e1.y, e1.x)) * orient
            m = n0 + n1; m = m / max(.35, m.dot(n0)) if m.length > 1e-5 else n0
            ins.append(A[i] + m * b)
        P = lambda q, h: o + ua * q[0] + ub * q[1] + un * h
        vs = [P(q, 0) for q in ins] + [P(q, b) for q in A] + [P(q, t - b) for q in A] + [P(q, t) for q in ins]
        fs, w = [], []
        for r in range(3):
            for i in range(n):
                j = (i + 1) % n; fs.append((r * n + i, r * n + j, (r + 1) * n + j, (r + 1) * n + i)); w.append(1 if r != 1 else 0)
        self.add(mat, vs, fs, w)
        xs, ys = [p[0] for p in poly], [p[1] for p in poly]
        uv = [((p.x - min(xs)) / (max(xs) - min(xs)), (p.y - min(ys)) / (max(ys) - min(ys))) for p in ins]
        cap = capmat or mat
        self.add(cap, [P(q, 0) for q in ins], [tuple(range(n - 1, -1, -1))], uvs=[uv[::-1]])
        self.add(cap, [P(q, t) for q in ins], [tuple(range(n))], uvs=[uv])

    # a picture on four corners: top left, top right, bottom right, bottom left (as looked at)
    def pic(self, mat, tl, tr, br, bl):
        self.add(mat, [bl, br, tr, tl], [(0, 1, 2, 3)], uvs=[[(0, 0), (1, 0), (1, 1), (0, 1)]])

    def sheet(self, mat, P, smooth=True, wear=None, rnd=None):
        m, n = len(P), len(P[0]); vs = [p for r in P for p in r]
        fs = [(i * n + k, i * n + k + 1, (i + 1) * n + k + 1, (i + 1) * n + k) for i in range(m - 1) for k in range(n - 1)]
        self.add(mat, vs, fs, [wear[i] for i in range(m - 1) for k in range(n - 1)] if wear else None, smooth, rnd=rnd)

    def text(self, mat, s, font, o, ua, ub, size, depth, off=0.0, bevel=.0, align='LEFT', shear=0, width=None):
        cu = bpy.data.curves.new('t', 'FONT'); cu.body, cu.font, cu.size, cu.extrude = s, font, size, depth / 2
        cu.offset, cu.bevel_depth, cu.align_x, cu.resolution_u, cu.shear = off, bevel, align, 4, shear
        ob = bpy.data.objects.new('t', cu); bpy.context.scene.collection.objects.link(ob)
        me = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        ua, ub = Vector(ua), Vector(ub); un = ua.cross(ub); o = Vector(o)
        k = 1
        if width: xs = [v.co.x for v in me.vertices]; k = width / (max(xs) - min(xs)); o = o - ua * min(xs) * k
        self.add(mat, [o + ua * v.co.x * k + ub * v.co.y * k + un * (v.co.z + depth / 2) for v in me.vertices], [tuple(p.vertices) for p in me.polygons])
        bpy.data.objects.remove(ob); bpy.data.meshes.remove(me); bpy.data.curves.remove(cu)

    def done(self, col):
        me = bpy.data.meshes.new(self.name); me.from_pydata(self.v, [], self.f)
        for m in self.mats: me.materials.append(m)
        me.polygons.foreach_set('material_index', self.m); me.polygons.foreach_set('use_smooth', self.sm)
        ca = me.color_attributes.new('pv', 'FLOAT_COLOR', 'CORNER'); uv = me.uv_layers.new(name='UVMap')
        c, u = [], []
        for i, f in enumerate(self.f):
            for k in range(len(f)): c += (self.pv[i][0], self.pv[i][1], 0, 1); u += self.uv[i][k]
        ca.data.foreach_set('color', c); uv.data.foreach_set('uv', u)
        me.validate(); me.update()
        ob = bpy.data.objects.new(self.name, me); col.objects.link(ob); return ob


# the ground floor's openings (from, to, sill, head), cut alike in the outer walls and in the hall's lining: through the panes one
# sees the hall itself
HN = [(6.52, 7.62, 1.35, 2.3), (8.37, 9.17, 1.5, 2.3)]                                                   # near flank, by x
HB = [(7.6, 8.8, 2.02, 2.6), (9.9, 10.8, 2.02, 2.55), (6.5, 7.0, 2.05, 2.5), (5.0, 5.9, .3, 2.25)]       # back, by y (the last: the door)
HF = [(8.95, 9.85, 1.85, 2.5)]                                                                          # far end, by x
AX = 4.68                                                                                               # the store's street wall
PARTS, SCREENS, GLOWS = {}, [], []
def part(name, g):
    """The same place as g, but gathered in an object of its own, under a name that an animation can find."""
    q = PARTS.setdefault(name, Geo(name)); q.M = g.M.copy(); return q


def named_quad(name, g, m, *c): part(name, g).pic(m, *c)          # the same, for what is not a cabinet


def screen_quad(g, m, *c):
    SCREENS.append('screen_arcade_%d' % (len(SCREENS) + 1)); part(SCREENS[-1], g).pic(m, *c)
    q = [g.M @ Vector(v) for v in c]; n = (q[1] - q[2]).cross(q[3] - q[2]).normalized(); GLOWS.append(((q[0] + q[1] + q[2] + q[3]) / 4 + n * .13 - Vector((0, 0, .05)), m.name[-1]))


# ------------------------------------------------------------------ materials
_M = {}
def lin(c):
    if isinstance(c, str): c = [int(c[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return tuple(((v + .055) / 1.055) ** 2.4 if v > .04045 else v / 12.92 for v in c) + (1,)


def pm(name, col, rough=.6, metal=0, col2=None, var=.35, wear=None, weark=.7, grime=.5, scale=9, stretch=(1, 1, 1), bump=.15, rel=.004, ao=0, spec=.5, tintc=None, ior=0, dust=.22, streak=0, coat=0, dirt=0, emit=0):
    """A painted or raw surface: two tones in blotches, fine grain, a tint per piece, worn edges, dirt low down, rain streaks."""
    if name in _M: return _M[name]
    m = _M[name] = bpy.data.materials.new('arc_' + name); m.use_nodes = True
    nt = m.node_tree; N, L = nt.nodes, nt.links; bs = N['Principled BSDF']
    def nd(t, **k):
        n = N.new(t)
        for a, v in k.items():
            if a in n.inputs: n.inputs[a].default_value = v
            else: setattr(n, a, v)
        return n
    def mth(op, a, b=None, clamp=False):
        n = nd('ShaderNodeMath', operation=op, use_clamp=clamp)
        for i, v in enumerate((a, b)):
            if v is None: continue
            if isinstance(v, (int, float)): n.inputs[i].default_value = v
            else: L.new(v, n.inputs[i])
        return n.outputs[0]
    def rng(v, a, b, c=0, d=1):
        n = nd('ShaderNodeMapRange'); L.new(v, n.inputs[0])
        for i, x in enumerate((a, b, c, d)): n.inputs[i + 1].default_value = x
        return n.outputs[0]
    def mixc(f, a, b, mode='MIX'):
        n = nd('ShaderNodeMix', data_type='RGBA', blend_type=mode)
        for i, v in ((0, f), (6, a), (7, b)):
            if hasattr(v, 'links') : L.new(v, n.inputs[i])
            else: n.inputs[i].default_value = v
        return n.outputs[2]
    geo = nd('ShaderNodeNewGeometry'); at = nd('ShaderNodeAttribute', attribute_name='pv')
    sp = nd('ShaderNodeSeparateColor'); L.new(at.outputs['Color'], sp.inputs[0])
    wr, rn = sp.outputs[0], sp.outputs[1]
    mp = nd('ShaderNodeMapping'); mp.inputs['Scale'].default_value = stretch; L.new(geo.outputs['Position'], mp.inputs[0])
    # each piece takes its grain from elsewhere
    of = nd('ShaderNodeCombineXYZ'); k = mth('MULTIPLY', rn, 37.0); [L.new(k, of.inputs[i]) for i in range(3)]; L.new(of.outputs[0], mp.inputs[1])
    fine = nd('ShaderNodeTexNoise', Scale=scale * 14, Detail=5, Roughness=.65); L.new(mp.outputs[0], fine.inputs[0])
    mid = nd('ShaderNodeTexNoise', Scale=scale, Detail=4, Roughness=.6); L.new(mp.outputs[0], mid.inputs[0])
    big = nd('ShaderNodeTexNoise', Scale=1.7, Detail=3); L.new(geo.outputs['Position'], big.inputs[0])
    c0 = lin(col); c1 = lin(col2) if col2 else tuple(v * .62 for v in c0[:3]) + (1,)
    c = mixc(rng(mid.outputs[0], .35, .68), c0, c1)
    tint = mth('ADD', mth('MULTIPLY', mth('SUBTRACT', rn, .5), var), 1.0)
    tint = mth('MULTIPLY', tint, rng(fine.outputs[0], .3, .7, .82, 1.15))
    hs = nd('ShaderNodeHueSaturation'); L.new(tint, hs.inputs['Value']); L.new(c, hs.inputs['Color']); c = hs.outputs[0]
    dk = tuple(v * .22 for v in c0[:3]) + (1,)
    if grime: c = mixc(mth('MULTIPLY', rng(big.outputs[0], .45, .75), grime), c, dk)
    sx = nd('ShaderNodeSeparateXYZ'); L.new(geo.outputs['Position'], sx.inputs[0])
    if dirt:
        d = mth('MULTIPLY', rng(sx.outputs[2], .15, .15 + dirt, 1, 0), rng(mid.outputs[0], .3, .6)); c = mixc(mth('MULTIPLY', d, .75), c, lin('#17151a'))
    if streak:
        ms = nd('ShaderNodeMapping'); ms.inputs['Scale'].default_value = (11, 11, .5); L.new(geo.outputs['Position'], ms.inputs[0])
        st = nd('ShaderNodeTexNoise', Scale=1.3, Detail=4); L.new(ms.outputs[0], st.inputs[0])
        c = mixc(mth('MULTIPLY', rng(st.outputs[0], .5, .74), streak), c, dk)
    if ao:
        an = nd('ShaderNodeAmbientOcclusion', Distance=ao, samples=6); an.only_local = True
        c = mixc(mth('MULTIPLY', mth('POWER', mth('SUBTRACT', 1.0, an.outputs['AO'], True), .85, True), rng(mid.outputs[0], .25, .75, .75, 1.0)), c, tuple(v * .16 for v in c0[:3]) + (1,))
    r = mth('ADD', rng(mid.outputs[0], .3, .7, rough - .1, rough + .13), mth('MULTIPLY', mth('SUBTRACT', fine.outputs[0], .5), .2), True)
    if not bump: r = rng(mid.outputs[0], .3, .7, rough - .02, rough + .03)
    if dust:
        sn = nd('ShaderNodeSeparateXYZ'); L.new(geo.outputs['Normal'], sn.inputs[0]); c = mixc(mth('MULTIPLY', mth('MULTIPLY', rng(sn.outputs[2], .55, .95), rng(mid.outputs[0], .3, .65)), dust), c, lin('#8f8a88'))
    if wear:
        f = mth('MULTIPLY', mth('MULTIPLY', wr, rng(mid.outputs[0], .38, .6)), weark); c = mixc(f, c, lin(wear))
    L.new(c, bs.inputs['Base Color']); L.new(r, bs.inputs['Roughness']); bs.inputs['Metallic'].default_value = metal; bs.inputs['Specular IOR Level'].default_value = spec
    if ior: bs.inputs['IOR'].default_value = ior
    if tintc: bs.inputs['Specular Tint'].default_value = lin(tintc)
    if coat: bs.inputs['Coat Weight'].default_value = coat; bs.inputs['Coat Roughness'].default_value = .12
    if emit: L.new(c, bs.inputs['Emission Color']); bs.inputs['Emission Strength'].default_value = emit
    if bump:
        bp = nd('ShaderNodeBump', Strength=bump, Distance=rel)
        L.new(mth('ADD', fine.outputs[0], mid.outputs[0]), bp.inputs['Height']); L.new(bp.outputs[0], bs.inputs['Normal'])
    m['kind'] = 'solid'; m['p'] = [*c0[:3], *c1[:3], var, *(lin(wear)[:3] if wear else (0, 0, 0)), weark if wear else 0, grime, dirt, streak, rough, metal, emit]; return m


_SHOW = {}
def show(c):
    """What must be emitted for the kit's view to show the drawn colour (0..1, sRGB). The view pales whatever is vivid: the answer
    may ask for LESS than no light in a channel. The renderer keeps such light but its denoiser does not, so the part below zero
    travels in the kit's pass for it ('kit_vivid'), which its compositor adds back before the view."""
    c = tuple(round(float(v), 2) for v in c)
    if c not in _SHOW:
        want = np.clip(np.array(c), .01, .97); B = np.eye(3) * 1.35 - np.outer(np.ones(3), (.21, .72, .07)) * .8; want = B @ want       # (the hue before the lightness)
        f = lambda q: B @ np.asarray(kit._view(q.astype(np.float32))[0], float); best = (9., None); base = np.array(lin(c)[:3])
        for e in (np.array(kit.display_to_scene(c)), base, base * 2 - .1, base * 4 - .3, base * 7 - .6):
            lam = 1e-2; e = np.clip(e, -1.4, 7); cur = f(e)
            for _ in range(70):
                J = np.stack([(f(e + d) - f(e - d)) / .02 for d in np.eye(3) * .01], 1); st = np.linalg.solve(J.T @ J + lam * np.diag(np.diag(J.T @ J) + 1e-6), J.T @ (want - cur)); ne = np.clip(e + np.clip(st, -.5, .5), -1.4, 7); n = f(ne)
                if ((want - n) ** 2).sum() < ((want - cur) ** 2).sum(): e, cur, lam = ne, n, max(lam * .3, 1e-7)
                else: lam *= 6
                if lam > 1e6: break
            err = float(((want - cur) ** 2).sum()) + 2e-5 * float(np.abs(e).sum())
            if err < best[0]: best = (err, e)
            if best[0] < 2e-4: break
        _SHOW[c] = tuple(float(v) for v in best[1])
    return _SHOW[c]


def vivid_node(m, src, k=1.0):
    """The part below zero, to the kit's 'kit_vivid' pass: a colour, or the picture that holds it."""
    nt = m.node_tree; a = nt.nodes.new('ShaderNodeOutputAOV'); a.aov_name = 'kit_vivid'; v = nt.nodes.new('ShaderNodeVectorMath'); v.operation = 'SCALE'; v.inputs['Scale'].default_value = k
    if isinstance(src, tuple): v.inputs[0].default_value = src
    else: nt.links.new(src, v.inputs[0])
    nt.links.new(v.outputs[0], a.inputs['Color'])


def glow(name, col, k):
    if name in _M: return _M[name]
    m = _M[name] = bpy.data.materials.new('arc_' + name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    e = show([int(col[i:i + 2], 16) / 255 for i in (1, 3, 5)]); vivid_node(m, tuple(min(0., v) for v in e), k); e = [max(0., v) for v in e]; t = max(1e-3, *e); b.inputs['Base Color'].default_value = tuple(v * .12 for v in lin(col)[:3]) + (1,); b.inputs['Emission Color'].default_value = tuple(v / t for v in e) + (1,); b.inputs['Emission Strength'].default_value = k * t; b.inputs['Specular IOR Level'].default_value = .08; m['hex'] = col; m['k'] = k
    m['kind'] = 'glow'; return m


def glass(name, tint='#9fb4c8', rough=.03, alpha=.18):
    if name in _M: return _M[name]
    m = _M[name] = bpy.data.materials.new('arc_' + name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = lin(tint); b.inputs['Roughness'].default_value = rough
    b.inputs['Alpha'].default_value = alpha; b.inputs['Specular IOR Level'].default_value = .8
    m['kind'] = 'glass'; return m


def picture(name, img, emit=0.0, rough=.35, dim=1.0, smooth=False):
    if name in _M: return _M[name]
    h, w, _ = img.shape; im = bpy.data.images.new('arc_' + name, w, h, alpha=False)
    px = np.ones((h, w, 4), np.float32); px[..., :3] = img[::-1]; im.pixels.foreach_set(px.ravel()); im.update(); im.pack()
    m = _M[name] = bpy.data.materials.new('arc_' + name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    t = nt.nodes.new('ShaderNodeTexImage'); t.image = im; t.interpolation = 'Linear' if smooth else 'Closest'
    b.inputs['Roughness'].default_value = rough
    if emit:
        q = np.round(img, 2).reshape(-1, 3); u, ix = np.unique(q, axis=0, return_inverse=True); fl = np.array([show(c) for c in u], np.float32)[ix.ravel()].reshape(h, w, 3)
        i2 = bpy.data.images.new('arc_f_' + name, w, h, alpha=False, float_buffer=True); i2.colorspace_settings.name = 'Non-Color'; px[..., :3] = np.maximum(fl, 0)[::-1]; i2.pixels.foreach_set(px.ravel()); i2.update(); i2.pack(); t.image = i2; m['src'] = im.name; px[..., :3] = np.minimum(fl, 0)[::-1]; i3 = bpy.data.images.new('arc_n_' + name, w, h, alpha=False, float_buffer=True); i3.colorspace_settings.name = 'Non-Color'; i3.pixels.foreach_set(px.ravel()); i3.update(); i3.pack(); t3 = nt.nodes.new('ShaderNodeTexImage'); t3.name = 'below'; t3.image = i3; t3.interpolation = t.interpolation; vivid_node(m, t3.outputs[0], emit); b.inputs['Specular IOR Level'].default_value = .15
        nt.links.new(t.outputs[0], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = emit; b.inputs['Base Color'].default_value = (.01, .01, .015, 1)
    else: nt.links.new(t.outputs[0], b.inputs['Base Color'])
    m['kind'] = 'pic'; m['emit'] = emit; return m


def decal(name, col, a):
    """A stain: one colour, its strength a soft picture; laid a hair off a wall."""
    if name in _M: return _M[name]
    h, w = a.shape; im = bpy.data.images.new('arc_' + name, w, h, alpha=True); px = np.ones((h, w, 4), np.float32); px[..., :3] = [int(col[i:i + 2], 16) / 255 for i in (1, 3, 5)]; px[..., 3] = a[::-1]; im.alpha_mode = 'STRAIGHT'; im.pixels.foreach_set(px.ravel()); im.update(); im.pack()
    m = _M[name] = bpy.data.materials.new('arc_' + name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']; t = nt.nodes.new('ShaderNodeTexImage'); t.image = im; nt.links.new(t.outputs[0], b.inputs['Base Color']); nt.links.new(t.outputs[1], b.inputs['Alpha']); b.inputs['Roughness'].default_value = .8; m['kind'] = 'pic'; m['emit'] = 0; return m


def drips(seed, w=96, h=128, k=.5):
    r = np.random.default_rng(seed); a = np.zeros((h, w), np.float32); y = np.arange(h) / h
    for _ in range(9 + seed * 4):
        x, l, wd, st = r.uniform(3, w - 3), r.uniform(.25, .98), r.uniform(1.4, 6.5), r.uniform(.2, .8); X = np.arange(w)
        t0 = r.uniform(0, .1); a += st * np.exp(-((X - x - r.uniform(-1, 1) * y[:, None]) / (wd * (1.15 - .75 * y[:, None]))) ** 2) * np.clip((y[:, None] - t0) / .09, 0, 1) * np.clip(1 - y[:, None] / l, 0, 1) ** 1.1
    e = np.clip(np.minimum(np.arange(w), np.arange(w)[::-1]) / (w * .2), 0, 1); e = e * e * (3 - 2 * e); return np.clip(a, 0, 1) * (.45 + 1.0 * soft((h, w), 7, r)) * e * k


def soft(shape, cells, r):
    """Smooth 2D noise 0..1: coarse random grids blown up and blended."""
    h, w = shape; out = np.zeros(shape, np.float32); tot = 0
    for o in range(4):
        n = cells * 2 ** o; g = r.random((n + 2, n + 2)); y, x = np.linspace(0, n, h), np.linspace(0, n, w); a, b = y.astype(int), x.astype(int); u, v = y - a, x - b; u, v = (u * u * (3 - 2 * u))[:, None], (v * v * (3 - 2 * v))[None]
        out += .55 ** o * (g[a][:, b] * (1 - u) * (1 - v) + g[a + 1][:, b] * u * (1 - v) + g[a][:, b + 1] * (1 - u) * v + g[a + 1][:, b + 1] * u * v); tot += .55 ** o
    return out / tot


def splash(seed, w=192, h=72):
    r = np.random.default_rng(seed); y = np.linspace(0, 1, h)[:, None]; t = np.clip((y * 1.25 - .55 + (soft((h, w), 5, r) - .5) * 1.5) / .75, 0, 1); e = np.clip(np.minimum(np.arange(w), np.arange(w)[::-1]) / 22, 0, 1)
    return (t * t * (3 - 2 * t) * e * np.clip(y * 6, 0, 1) * .55).astype(np.float32)


def pool(seed, n=96):
    r = np.random.default_rng(seed); y, x = np.mgrid[-1:1:n * 1j, -1:1:n * 1j]; d = np.hypot(x, y) + (soft((n, n), 3, r) - .5) * 1.1; t = np.clip((.62 - d) / .22, 0, 1); return (t * t * (3 - 2 * t) * np.clip((1 - np.maximum(abs(x), abs(y))) * 9, 0, 1) * .8).astype(np.float32)


def crack(seed, w=96, h=128):
    r = random.Random(seed); a = np.zeros((h, w), np.float32)
    def go(x, y, d, n):
        for _ in range(n):
            x += math.sin(d) + r.uniform(-.5, .5); y += math.cos(d) * r.uniform(.5, 1.1); d += r.uniform(-.35, .35)
            if not (1 < x < w - 2 and 1 < y < h - 2): return
            a[int(y), int(x)] = 1; a[int(y), int(x) + 1] = max(a[int(y), int(x) + 1], .4)
            if r.random() < .035 and n > 20: go(x, y, d + r.choice((-1, 1)) * .9, n // 3)
    go(w * .5, 3, r.uniform(-.3, .3), 170); return a * .42


# ------------------------------------------------------------------ pictures, drawn here
FONT = {k: v.split() for k, v in {
 'A': '010 101 111 101 101', 'B': '110 101 110 101 110', 'C': '011 100 100 100 011', 'D': '110 101 101 101 110', 'E': '111 100 110 100 111',
 'F': '111 100 110 100 100', 'G': '011 100 101 101 011', 'H': '101 101 111 101 101', 'I': '111 010 010 010 111', 'J': '001 001 001 101 010',
 'K': '101 101 110 101 101', 'L': '100 100 100 100 111', 'M': '101 111 111 101 101', 'N': '110 101 101 101 101', 'O': '010 101 101 101 010',
 'P': '110 101 110 100 100', 'Q': '010 101 101 111 011', 'R': '110 101 110 101 101', 'S': '011 100 010 001 110', 'T': '111 010 010 010 010',
 'U': '101 101 101 101 111', 'V': '101 101 101 101 010', 'W': '101 101 111 111 101', 'X': '101 101 010 101 101', 'Y': '101 101 010 010 010',
 'Z': '111 001 010 100 111', '0': '111 101 101 101 111', '1': '010 110 010 010 111', '2': '110 001 010 100 111', '3': '110 001 010 001 110',
 '5': '111 100 110 001 110', '7': '111 001 010 010 010', '8': '111 101 111 101 111', '9': '111 101 111 001 110', '!': '010 010 010 000 010',
 '-': '000 000 111 000 000', ' ': '000 000 000 000 000', '.': '000 000 000 000 010'}.items()}


class Px:
    def __init__(self, w, h, c='#000000'): self.w, self.h = w, h; self.a = np.zeros((h, w, 3), np.float32); self.a[:] = self.c(c)
    @staticmethod
    def c(c): return np.array([int(c[i:i + 2], 16) / 255 for i in (1, 3, 5)], np.float32)
    def rect(self, x, y, w, h, c): self.a[max(0, int(y)):max(0, int(y + h)), max(0, int(x)):max(0, int(x + w))] = self.c(c); return self
    def frame(self, c, t=1): self.rect(0, 0, self.w, t, c).rect(0, self.h - t, self.w, t, c).rect(0, 0, t, self.h, c).rect(self.w - t, 0, t, self.h, c); return self
    def mask(self, m, c): self.a[m] = self.c(c); return self
    def grid(self): return np.mgrid[0:self.h, 0:self.w] + .5
    def disc(self, x, y, r, c, ry=None):
        Y, X = self.grid(); return self.mask(((X - x) / r) ** 2 + ((Y - y) / (ry or r)) ** 2 <= 1, c)
    def poly(self, pts, c):
        Y, X = self.grid(); ins = np.zeros(X.shape, bool); n = len(pts)
        for i in range(n):
            (x0, y0), (x1, y1) = pts[i], pts[(i + 1) % n]
            if y0 == y1: continue
            ins ^= ((y0 > Y) != (y1 > Y)) & (X < (x1 - x0) * (Y - y0) / (y1 - y0) + x0)
        return self.mask(ins, c)
    def sprite(self, x, y, rows, pal, k=1):
        for j, r in enumerate(rows):
            for i, ch in enumerate(r):
                if ch in pal: self.rect(x + i * k, y + j * k, k, k, pal[ch])
        return self
    def txt(self, x, y, s, c, k=1):
        for ch in s:
            for j, r in enumerate(FONT.get(ch, FONT[' '])):
                for i, b in enumerate(r):
                    if b == '1': self.rect(x + i * k, y + j * k, k, k, c)
            x += 4 * k
        return self
    def ctxt(self, y, s, c, k=1): return self.txt((self.w - (4 * len(s) - 1) * k) // 2, y, s, c, k)
    def grad(self, y0, y1, a, b, steps=8):
        for y in range(int(y0), int(y1)):
            t = round((y - y0) / max(1, y1 - y0 - 1) * steps) / steps; self.a[y] = self.c(a) * (1 - t) + self.c(b) * t
        return self
    def stars(self, n, y1, seed=1, c='#e8d8ff'):
        r = random.Random(seed)
        for _ in range(n): self.rect(r.randrange(self.w), r.randrange(int(y1)), 1, 1, c)
        return self


BUG = ['..#....#..', '...#..#...', '..######..', '.##.##.##.', '##########', '#.######.#', '#.#....#.#', '..##..##..']
CRAB = ['.#..#.', '######', '#.##.#', '.#..#.']
SHIP = ['....#....', '....#....', '...###...', '...#o#...', '..##o##..', '..#####..', '.##.#.##.', '##..#..##', '#..###..#', '...!.!...']
CAT = ['##........##', '###......###', '############', '############', '##o####o####', '############', '#####nn#####', '###n####n###', '.####nn####.', '..########..']

FONT.update({'4': ['101', '101', '111', '001', '001'], '6': ['111', '100', '111', '101', '111'], ':': ['000', '010', '000', '010', '000']})


def ramp(cols, at, n=32):
    a = np.zeros((n, 4, 3), np.float32); C = np.array([Px.c(c) for c in cols])
    for i in range(n): a[i] = [np.interp(1 - i / (n - 1), at, C[:, k]) for k in range(3)]
    return a


def game(i):
    """The same two games and the claw's own, on the near-square tubes (64 x 62)."""
    if i == 7:       # HOSHIKUZU: the lone visitor above, two ranks, the ship
        p = Px(64, 62, '#10a8ae').grad(0, 62, '#12b6b8', '#0e98a4', 6); L, M = '#62ffe0', '#0a6f7c'; p.stars(26, 62, 3, '#3fd8cc')
        p.txt(3, 2, '04 850', L).txt(40, 2, 'HI 92', L); p.sprite(27, 10, BUG, {'#': '#b8fff0'})
        for r_ in range(2):
            for c_ in range(6): p.sprite(5 + c_ * 9 + r_ * 2, 24 + r_ * 9, CRAB, {'#': L})
        for x in (8, 28, 48): p.rect(x, 45, 8, 3, M).rect(x + 1, 44, 6, 1, M)
        p.rect(31, 40, 1, 4, '#ffffff').sprite(27, 50, SHIP, {'#': '#d8fff6', 'o': '#107890', '!': '#ffd070'}); return p.a
    if i == 8:       # YUHI DRIVE: the road into the striped sun
        p = Px(64, 62, '#5a1cc0').grad(0, 30, '#e828a8', '#ff6ab8', 6); p.disc(32, 20, 10, '#ffc0c8', 10); [p.rect(21, y, 22, 1, '#ff62b4') for y in (18, 21, 24, 26, 28)]
        for k in range(16): h_ = (6, 10, 4, 8, 12, 5, 3, 4, 3, 5, 4, 9, 6, 12, 7, 9)[k]; p.rect(k * 4, 30 - h_, 4, h_, '#7a1a9c'); p.rect(k * 4 + 1, 31 - h_ + 1, 1, 1, '#ffb0d8')
        p.rect(0, 30, 64, 1, '#ff8ad8'); [p.rect(0, y, 64, 1, '#8a34e0') for y in (33, 37, 43, 51)]; p.poly([(29, 31), (35, 31), (60, 62), (4, 62)], '#3a1478')
        for k in range(31): p.rect(29 - k * .8, 31 + k, 1, 1, '#ff6ad0').rect(34 + k * .8, 31 + k, 1, 1, '#ff6ad0')
        for y, h_ in ((34, 2), (39, 3), (46, 4)): p.rect(31, y, 2, h_, '#ffd8e6')
        p.rect(24, 50, 16, 5, '#e02a50').rect(27, 46, 10, 4, '#ff5a78').rect(28, 47, 8, 2, '#2a0a6a').rect(25, 52, 3, 2, '#ffe08a').rect(36, 52, 3, 2, '#ffe08a').rect(25, 55, 4, 3, '#180630').rect(35, 55, 4, 3, '#180630')
        p.txt(2, 2, '186 KM', '#ffe8f2').txt(46, 2, '0:42', '#ffe8f2'); return p.a
    p = Px(64, 62, '#ffc4dc').grad(0, 62, '#ff9ccc', '#ffe0ea', 6); p.rect(0, 0, 64, 9, '#c81e78').ctxt(2, 'KUMA SUKUI', '#fff0c0')          # the bears and the claw
    p.rect(31, 9, 2, 14, '#8a8aa8').rect(27, 23, 10, 3, '#6a6a90').rect(25, 26, 2, 8, '#6a6a90').rect(37, 26, 2, 8, '#6a6a90').rect(27, 33, 2, 2, '#6a6a90').rect(35, 33, 2, 2, '#6a6a90')
    for x, y, c_ in ((10, 50, '#c88a50'), (26, 53, '#f4e3c8'), (42, 50, '#a86a3c'), (56, 53, '#e8a0b8'), (32, 41, '#d89a5c')):
        p.disc(x - 4, y - 5, 2.2, c_).disc(x + 4, y - 5, 2.2, c_).disc(x, y, 6.2, c_).disc(x, y + 2, 2.4, '#fff4e0').rect(x - 3, y - 1, 1, 2, '#2a1420').rect(x + 2, y - 1, 1, 2, '#2a1420').rect(x, y + 1, 1, 1, '#2a1420')
    return p.a


def screen(i):
    if i > 6: return game(i)
    p = Px(44, 58, '#061226')
    if i == 0:
        p = Px(23, 31, '#10b0b4'); L = '#62ffe0'; p.sprite(9, 2, ['.#.#..', '.####.', '######', '######', '######', '.##.#.'], {'#': L})
        for r in range(2):
            for c in range(4): p.sprite(2 + c * 5 + (c > 2), 11 + r * 6, ['.##.', '####', '####', '.##.'], {'#': L})
        p.sprite(9, 25, ['..#...', '.####.', '#####.', '.####.'], {'#': L}); p.frame('#2a9aa0'); return p.a
    elif i == 1:
        p = Px(22, 30, '#6a22c8').grad(0, 14, '#f03ab4', '#ff4cb4', 4); p.disc(11, 8.5, 2.6, '#ffa0c0', 5); [p.rect(8, y, 6, 1, '#ff7ab8') for y in (7, 10, 12)]; p.rect(2, 3, 3, 1, '#ff8ccc').rect(16, 2, 4, 1, '#ff8ccc')
        [p.rect(x, 14 - h, 2, h, '#7a1a9c') for x, h in zip(range(0, 22, 2), (3, 5, 2, 4, 3, 1, 2, 4, 3, 5, 4))]; p.rect(0, 14, 22, 1, '#ff6ad0').rect(0, 15, 22, 15, '#5a1cc0'); [p.rect(0, y, 22, 1, '#8a34e0') for y in (17, 20, 24)]
        p.poly([(9, 15), (13, 15), (20, 30), (2, 30)], '#7a2ad0'); [p.rect(9 - k * .5, 15 + k, 1, 1, '#ff6ad0').rect(12 + k * .5, 15 + k, 1, 1, '#ff6ad0') for k in range(15)]; p.rect(8, 20, 6, 3, '#ff4fb0').rect(7, 22, 8, 2, '#c81e8c').rect(7, 24, 2, 1, '#200830').rect(13, 24, 2, 1, '#200830').rect(8, 22, 1, 1, '#ffe08a').rect(13, 22, 1, 1, '#ffe08a'); return p.a
    elif i == 2:
        p = Px(44, 58, '#0a0a2c').stars(40, 58, 5); p.sprite(17, 42, SHIP, {'#': '#5fd0ff', 'o': '#ffffff', '!': '#ff7a3c'})
        for x, y in ((6, 8), (20, 14), (33, 6)): p.sprite(x, y, CRAB, {'#': '#ff5f8c'})
        for y in (22, 28, 34): p.rect(21, y, 1, 3, '#ffe36b')
        p.txt(2, 1, '12 850', '#ffe36b')
    elif i == 3:
        p.grad(0, 40, '#1b2f8c', '#ff9a56'); p.rect(0, 40, 44, 18, '#3a2140').rect(3, 4, 17, 3, '#ffe36b').rect(24, 4, 17, 3, '#ffe36b').rect(15, 4, 5, 3, '#c62b2b')
        for x, c, d in ((9, '#59c7ff', 1), (28, '#ff5b5b', -1)):
            p.rect(x, 24, 7, 10, c).rect(x + 1, 18, 5, 5, '#f4e3c8').rect(x, 34, 2, 9, c).rect(x + 5, 34, 2, 9, c).rect(x + (6 if d > 0 else -5), 26, 6, 2, '#f4e3c8')
        p.ctxt(10, 'ROUND 2', '#ffffff')
    elif i == 4:
        p.grad(0, 58, '#59b8ff', '#c9f0ff'); p.rect(0, 46, 44, 12, '#3f9b45').rect(0, 45, 44, 1, '#92e35a')
        for x, y in ((4, 34), (18, 27), (31, 35)): p.rect(x, y, 10, 3, '#b8682f').rect(x, y, 10, 1, '#ffd36b')
        p.disc(9, 11, 5, '#ffffff', 3).disc(33, 15, 6, '#ffffff', 3); p.rect(21, 20, 5, 7, '#ff5fa8').rect(22, 17, 4, 3, '#ffe0c2')
        for x in (6, 34): p.disc(x, 30, 1.6, '#ffe04a')
    elif i == 5:
        cs = ['#ff5f8c', '#59c7ff', '#ffe36b', '#7be36b', '#b57bff']; r = random.Random(9)
        p = Px(44, 58, '#1a1036'); p.rect(6, 4, 32, 52, '#0b0720')
        for y in range(6):
            for x in range(6):
                if y > 1 + (x * 7 % 3): c = r.choice(cs); p.rect(7 + x * 5, 15 + y * 7 - 2, 4, 5, c).rect(7 + x * 5, 15 + y * 7 - 2, 2, 2, '#ffffff')
    else:
        p = Px(44, 58, '#160a34').stars(30, 58, 8); p.ctxt(9, 'NEON', '#ff5fd0', 2).ctxt(22, 'RALLY', '#59e0ff', 2).ctxt(40, 'INSERT', '#ffe36b').ctxt(47, 'COIN', '#ffe36b')
    if i != 1: p.a[1::2] *= .9
    return p.a


def marquee(i):
    if i < 2:                   # the two painted ones, stripe by stripe (26 x 11)
        p = Px(26, 11, '#1c2c94'); st = lambda x, w, c: p.poly([(x, 0), (x + w, 0), (x + w - 6.5, 11), (x - 6.5, 11)], c)
        if i == 0: [st(x, w, c) for x, w, c in ((-3, 4.6, '#d0509c'), (1.6, 3.6, '#3c4ea4'), (5.2, 1.6, '#7c86b4'), (6.8, 3, '#cf98ac'), (9.8, 1.6, '#8c94c0'), (11.4, 1.6, '#5a3f92'), (13, 3.2, '#d83a92'), (16.2, 1.6, '#6a2c84'), (17.8, 1.4, '#26307e'), (19.2, 4.2, '#1888b6'), (23.4, 1.6, '#1f62ae'), (25, 12, '#1c2c94'))]
        else:
            p = Px(26, 11, '#5c1a5e'); rr = random.Random(5); [p.rect(rr.randrange(8), rr.randrange(11), 1 + rr.randrange(2), 1, rr.choice(('#d84a9c', '#b83a94', '#8a2a84', '#c65cae'))) for _ in range(60)]
            [st(x, w, c) for x, w, c in ((7.6, 4, '#e24a98'), (11.6, 1.2, '#b03a90'), (12.8, 3.4, '#22207a'), (16.2, 2.4, '#4a1a6a'), (18.6, 3.6, '#e04a84'), (22.2, 1.4, '#7a1c60'))]; [p.rect(20 + rr.randrange(6), rr.randrange(11), 1, 1 + rr.randrange(2), rr.choice(('#9a4a98', '#3a1048', '#3a1048', '#7c2c78'))) for _ in range(26)]
        return p.a
    if i in (2, 3):
        p = Px(92, 24, '#0c6a7c' if i == 2 else '#7a1a8c')
        for k in range(9): p.poly([(k * 12 + 4, 0), (k * 12 + 9, 0), (k * 12 - 9, 24), (k * 12 - 14, 24)], (('#12a8ac', '#2ac8c0', '#0e8896') if i == 2 else ('#e8409c', '#ff8a5a', '#b02aa0'))[k % 3])
        s = ('HOSHIKUZU', 'YUHI DRIVE')[i - 2]; w = 8 * len(s) + 2; p.rect(46 - w / 2 - 1, 4, w + 2, 15, '#04202c' if i == 2 else '#2a0a4a'); p.ctxt(7, s, '#8ffff0' if i == 2 else '#ffd8e6', 2); return p.a
    p = Px(64, 24, '#202a66')
    if i % 2 == 0:
        for k, c in enumerate(['#5b6fd0', '#e8b9c0', '#e2457f', '#3757c8', '#48b7e8', '#6b2f8e', '#e8b9c0', '#e2457f']): p.poly([(k * 9 + 4, 0), (k * 9 + 11, 0), (k * 9 - 9, 24), (k * 9 - 16, 24)], c)
    else:
        p = Px(64, 24, '#4a1b62'); r = random.Random(i)
        for k in range(5): p.poly([(k * 15 + 4, 0), (k * 15 + 12, 0), (k * 15 - 6, 24), (k * 15 - 14, 24)], '#f0609a')
        for _ in range(60): p.rect(r.randrange(64), r.randrange(24), 3, 1, '#7a2f86')
    if i > 1:
        s = ['', '', 'STAR RUN', 'MECHA 2', 'HILL HOP', 'GEMS', 'NEON 88', 'NIGHT GT', 'SKY ACE', 'STACKS', 'DUEL', 'JUNGLE', 'VERSUS', 'JEWELS', 'MEADOW'][i]; w = 8 * len(s) + 2
        p.rect(32 - w / 2 - 1, 4, w + 2, 15, '#120a2c'); p.ctxt(7, s, '#ffe36b' if i % 2 else '#8ff0ff', 2)
    return p.a


def poster(i):
    if i == 0:   # a round cyan visitor, framed in neon
        p = Px(16, 24, '#6a34a8'); p.grad(0, 24, '#5c3098', '#6c2ca0', 5); p.rect(3, 4, 11, 16, '#5f3cae'); B = [['.#......#.', '.#......#.', '.##....##.', '.########.', '##########', '##########', '##o####o##', '##########', '##########', '##mmmmmm##', '##.mmmm.##', '##......##', '.#..##..#.']][0]
        p.sprite(3, 5, B, {'#': '#44e0f8', 'o': '#107890', 'm': '#2a8ca8'}); p.sprite(3, 5, B[:3], {'#': '#a0a8ff'}); p.rect(5, 9, 5, 6, '#34f4f4').rect(5, 11, 1, 1, '#107890').rect(10, 11, 1, 1, '#107890')
    elif i == 1:   # a horned cat with a bell
        p = Px(30, 50, '#4a1a4e'); p.poly([(0, 34), (30, 26), (30, 50), (0, 50)], '#632660'); p.sprite(5, 10, ['##................##', '###..............###', '####............####', '#####..........#####', '.##################.', '.##################.', '####################', '####################', '###o####################'[:20], '####oo######oo######', '####oo######oo######', '####################', '#########nn#########', '.#####n##nn##n#####.', '.######nnnnnn######.', '..################..', '....############....'], {'#': '#c0507e', 'o': '#4a1a4e', 'n': '#4a1a4e'})
        p.poly([(7, 28), (23, 28), (27, 50), (3, 50)], '#a0406e').rect(9, 28, 12, 2, '#5a2060').disc(15, 32, 2.4, '#e8b85a'); [p.rect(x, y, 1, 2, '#8a3a72') for x, y in ((2, 4), (26, 3), (14, 5), (4, 20), (26, 24))]
    elif i == 2:   # the rocket: needle, hull, two blades standing off it
        p = Px(38, 110, '#28305e').stars(34, 80, 4, '#6a5a9a'); p.disc(22, 14, 2.6, '#e0805a').rect(18, 24, 2, 22, '#b86a90').rect(17, 40, 4, 10, '#c0708f')
        p.poly([(19, 44), (24, 58), (25, 80), (22, 88), (16, 88), (13, 80), (14, 58)], '#a85e86').rect(18, 48, 2, 38, '#d08aa4').rect(15, 60, 2, 18, '#7a4270').rect(21, 60, 2, 18, '#7a4270').rect(17, 66, 4, 3, '#4a2a58')
        for sg in (1, -1): q = lambda x: 19 + sg * x; p.poly([(q(8), 52), (q(10), 52), (q(16), 80), (q(15), 84), (q(9), 76), (q(6), 78)], '#b8567e').poly([(q(8), 56), (q(9), 56), (q(13), 76), (q(9), 73)], '#d87a98')
        p.rect(17, 89, 4, 4, '#e04a5a').rect(12, 86, 2, 4, '#d84a6a').rect(24, 86, 2, 4, '#d84a6a').rect(18, 95, 2, 4, '#c03a4a'); r_ = random.Random(2); [p.rect(3 + r_.randrange(14), 88 + r_.randrange(16), 2, 1, '#4668a8') for _ in range(26)]
    elif i == 3:
        p = Px(48, 64, '#ff7a8a').grad(0, 44, '#46206e', '#ff8a6a'); p.disc(24, 28, 11, '#ffd36b').poly([(4, 48), (24, 24), (44, 48)], '#3a2a6e').poly([(18, 31), (24, 24), (30, 31), (24, 33)], '#ffffff').rect(0, 47, 48, 17, '#241748').ctxt(51, 'SUMMER', '#ffe3c0').ctxt(57, 'CUP', '#ffe3c0'); p.frame('#fff0d8', 2)
    elif i == 4:
        p = Px(48, 64, '#f0c33c'); p.rect(12, 14, 24, 18, '#c8463c').rect(15, 18, 18, 8, '#27304e').rect(17, 20, 4, 4, '#7ff0ff').rect(27, 20, 4, 4, '#7ff0ff').rect(8, 34, 32, 14, '#c8463c').rect(3, 34, 5, 16, '#8c2f2a').rect(40, 34, 5, 16, '#8c2f2a').rect(23, 8, 2, 6, '#27304e').ctxt(53, 'MECHA 2', '#27304e'); p.frame('#27304e', 2)
    elif i == 5:
        p = Px(48, 64, '#0f1a44').stars(60, 64, 6); p.disc(24, 28, 13, '#5f8ce8').disc(20, 24, 5, '#8fb8ff').poly([(4, 34), (44, 20), (45, 23), (5, 37)], '#ffb86b').ctxt(48, 'ORBIT', '#ffe36b', 2); p.frame('#59c7ff')
    elif i == 6:
        p = Px(48, 64, '#f4ead8'); p.rect(0, 0, 48, 14, '#d83a4c').ctxt(2, 'HI SCORE', '#ffffff').ctxt(8, 'OF THE DAY', '#ffd0d0')
        for k in range(6): p.txt(5, 19 + k * 7, '%d' % (k + 1) if k + 1 not in (4, 6) else '5', '#d83a4c').rect(12, 20 + k * 7, 14, 3, '#5a5470').rect(30, 20 + k * 7, 13 - k, 3, '#8a84a0')
    elif i == 10:
        p = Px(48, 64, '#e9e2d0'); p.disc(24, 27, 19, '#d8443a').poly([(10, 30), (24, 18), (38, 27), (44, 20), (43, 34), (38, 30), (24, 38)], '#f7f2e6').rect(17, 26, 2, 2, '#202038').rect(27, 24, 1, 9, '#d8443a').ctxt(51, 'KOI', '#202038', 2); p.frame('#202038')
    elif i == 11:
        p = Px(48, 64, '#1b1140'); [p.disc(24, 26, 20 - k * 4, c) for k, c in enumerate(('#ff5fa8', '#1b1140', '#59e0ff', '#1b1140', '#ffe36b'))]; p.ctxt(50, 'BEAT', '#ffe36b', 2)
    elif i == 12:
        p = Px(48, 64, '#4a8f5a'); [p.rect(4 + x * 8, 6 + y * 8, 7, 7, ('#f4ead8', '#24503a', '#ffce5a')[(x * 3 + y * y) % 3]) for x in range(5) for y in range(5)]; p.ctxt(51, 'LOGIC', '#ffffff', 2)
    elif i == 13:
        p = Px(48, 64, '#6a3a9a').grad(0, 44, '#2a1a6a', '#e0608a'); p.poly([(0, 46), (14, 30), (28, 46)], '#3a1f6a').poly([(18, 46), (34, 24), (48, 46)], '#4f2a86').rect(0, 46, 48, 18, '#1d1040').rect(20, 14, 6, 9, '#ffe36b').rect(21, 10, 4, 4, '#ffe0c2').ctxt(51, 'LEAP', '#59e0ff', 2)
    elif i == 14:
        p = Px(48, 64, '#f07a2a'); p.poly([(24 + (20 if k % 2 else 8) * math.sin(k * math.pi / 5), 27 + (20 if k % 2 else 8) * math.cos(k * math.pi / 5)) for k in range(10)], '#fff0c0').ctxt(51, 'BONUS', '#5a1f1a', 2); p.frame('#5a1f1a')
    elif i == 15:
        p = Px(48, 64, '#122a3a'); [p.poly([(0, 44 - k * 9), (48, 20 - k * 9), (48, 24 - k * 9), (0, 50 - k * 9)], c) for k, c in enumerate(('#ff5a3c', '#ffb03c', '#f4ead8', '#3cc8c8'))]; p.rect(14, 24, 20, 8, '#e8402c').rect(18, 20, 11, 5, '#9adcf0').disc(18, 33, 3, '#101018').disc(30, 33, 3, '#101018').ctxt(52, 'TURBO', '#ffb03c', 2)
    elif i == 16:
        p = Px(48, 64, '#f2b45c').grad(0, 40, '#f08a5a', '#f8d890'); p.disc(35, 13, 6, '#fff0c8').poly([(0, 42), (20, 30), (48, 42)], '#c87844').rect(0, 42, 48, 8, '#3c9aa0').rect(11, 22, 2, 20, '#5a3424'); [p.poly([(12, 22), (12 + dx, 18 + dy), (12 + dx * .6, 24 + dy)], '#2c7a4a') for dx, dy in ((-10, 0), (10, 0), (-8, 7), (8, 7), (0, -8))]; p.ctxt(52, 'OASIS', '#5a3424', 2)
    elif i == 17:
        p = Px(48, 64, '#2c1a4a'); [p.rect(5 + x * 8, 7 + y * 8, 6, 6, ('#ff5fa8', '#59e0ff', '#ffe36b', '#8f5cff')[(x + y * 2) % 4]) for x in range(5) for y in range(5) if (x * y + x) % 3]; p.ctxt(51, 'POP 99', '#ffffff', 2)
    elif i == 9:                # the banner by the kerb
        p = Px(44, 145, '#2a1b6a'); [p.poly([(0, y), (44, y - 22), (44, y - 12), (0, y + 10)], c) for y, c in ((120, '#e2357f'), (138, '#23a8dc'), (156, '#f0c33c'))]; [p.ctxt(8 + k * 19, ch, '#ffe04a', 3) for k, ch in enumerate('PLAY')]; p.disc(22, 98, 9, '#e2357f').rect(20, 98, 4, 14, '#f4f0ff').rect(12, 111, 20, 5, '#f4f0ff'); p.frame('#ffffff')
    elif i == 7:
        p = Px(48, 64, '#2ab0a8'); [p.disc(24, 70, r, c) for r, c in ((46, '#e8f6e8'), (40, '#2a6fb8'), (34, '#e8f6e8'), (28, '#2a6fb8'), (22, '#e8f6e8'))]; p.disc(37, 11, 5, '#ff6b5a').rect(0, 51, 48, 13, '#f4ead8').ctxt(52, 'TIDE', '#d8443a', 2)
    else:
        p = Px(48, 64, '#ff4f9a'); p.poly([(0, 20), (48, 8), (48, 40), (0, 52)], '#ffe04a').ctxt(22, 'NEW', '#2a1b52', 3).ctxt(55, 'THIS WEEK', '#ffffff')
    return p.a


def sideart(i):
    a = [('#1c2c6e', '#3f58c0', '#e2457f'), ('#3b1660', '#8a3bd0', '#48d0e8'), ('#7a1f3c', '#e0503c', '#ffc84a'), ('#0f4a5a', '#1fa0a0', '#f0f0d0')][i % 4]
    p = Px(48, 120, a[0])
    if i % 2: [p.poly([(0, y), (48, y - 30), (48, y - 22), (0, y + 8)], a[1 + (y // 20) % 2]) for y in range(10, 160, 20)]; p.disc(26, 74, 12, a[0]).disc(26, 74, 9, a[2]).disc(26, 74, 4, a[0])
    else: [p.poly([(0, 118 - k * 13), (22 + k * 5, 60 - k * 11), (48, 90 - k * 12), (48, 98 - k * 12), (22 + k * 5, 70 - k * 11), (0, 126 - k * 13)], a[1 + k % 2]) for k in range(6)]; p.stars(24, 60, i, a[2])
    return p.a



# ------------------------------------------------------------------ the palette
def palette():
    P = {}
    def s(n, *a, **k): P[n] = pm(n, *a, **k)
    s('plaster', '#8f95a4', .88, col2='#858b9b', var=.06, grime=.1, streak=.1, scale=34, bump=.9, rel=.007, ao=.28, wear='#b9bdc6', dirt=.7)
    s('plaster2', '#6c707e', .9, col2='#626776', var=.06, grime=.12, streak=.12, scale=55, bump=.5, rel=.006, ao=.34, dirt=.8)
    s('plasterE', '#435269', .85, col2='#3c4a60', var=.1, grime=.3, streak=.2, scale=30, bump=.6, dirt=.5)
    s('plasterD', '#33474c', .85, col2='#2c3e43', var=.1, grime=.5, streak=.3, scale=5, bump=.45, dirt=.8, wear='#7d8c96')
    s('grout', '#45626c', .9, var=.02, grime=.3, dust=0)
    s('tilewall', '#1c3a44', .55, col2='#17303a', var=.3, grime=.3, wear='#3f5560', coat=.2, scale=14, dirt=.5)
    s('siding', '#64868f', .62, col2='#557781', var=.5, grime=.15, ao=.1, streak=.2, wear='#8a94a6', stretch=(1, 1, 6))
    s('stile', '#8b93a4', .34, .7, col2='#7d8596', var=.03, grime=.2, scale=30, bump=.05, wear='#c8ced8')
    s('steel', '#3a4358', .5, .55, col2='#2e3548', var=.2, grime=.4, wear='#a9b0bd', weark=.9)
    s('stand', '#6a748c', .5, .4, col2='#5a647c', var=.1, grime=.3, wear='#a9b0bd')
    s('alu', '#9aa3b2', .36, .85, col2='#8f98a8', var=.12, grime=.1, wear='#dfe4ea', stretch=(1, 1, 12))
    s('gutter', '#63677f', .5, 0, col2='#5b5f76', var=.04, grime=.08, streak=.1, ao=.06, wear='#8089a0')
    s('kawara', '#56637f', .6, col2='#4b5771', var=.5, grime=.12, ao=.05, wear='#8893ae', scale=12, coat=0, bump=.25)
    s('conc', '#7c7f8a', .9, col2='#737682', var=.1, grime=.12, ao=.2, streak=.2, scale=40, bump=.5, wear='#a5a9b2', weark=.35, dirt=.5)
    s('sillm', '#1e1a2c', .55, col2='#181524', var=.05, grime=.3, wear='#5a5070', coat=0, scale=20, bump=.2); s('rimm', '#6a4a86', .5, var=.02, grime=.1, emit=.12)
    s('stone', '#5c5a66', .6, col2='#4a4854', var=.3, grime=.4, scale=22, wear='#b8b5be', bump=.3)
    s('rust', '#7a4a34', .85, .2, col2='#5a3628', var=.3, bump=.6)
    s('brick', '#74483e', .9, col2='#5c3a32', var=.5, grime=.3, bump=.6)
    s('soffit', '#4a3a34', .8, col2='#392c28', var=.45, grime=.3, stretch=(1.2, 9, 9), wear='#7a6454', dust=0)
    s('wood', '#5a4034', .65, ao=.1, col2='#452f28', var=.5, grime=.4, stretch=(9, 1.2, 9), wear='#92705a')
    s('metalroof', '#66779a', .55, .15, col2='#586888', var=.2, grime=.5, streak=.3, wear='#8f9bb0')
    s('acwhite', '#6f7388', .5, col2='#646880', var=.1, grime=.35, streak=.3, wear='#e8ecf2')
    s('achero', '#827c9a', .55, col2='#77718f', var=.05, grime=.3, streak=.25, wear='#8a8fb4'); s('acguard', '#a9aecb', .5, .2, col2='#7c80a2', var=.05, grime=.2); s('hubpk', '#b8889c', .5, var=.03, grime=.15)
    s('acdark', '#2c3244', .55, .3, var=.2)
    s('jambn', '#10182a', .6, col2='#0c1322', var=.02, grime=.2, wear='#3a4460')
    s('jambe', '#3c4f60', .5, .3, col2='#394b58', var=.08, grime=.08, streak=.3, wear='#8296a8', weark=.25, scale=30)
    s('pipe', '#6a7692', .6, col2='#5c6882', var=.1, grime=.3, streak=.3, wear='#a0aac0')
    s('tank', '#9ea2a8', .6, col2='#8b9098', var=.05, grime=.45, streak=.65, scale=6, ao=.1)
    s('gas', '#a4a8b0', .5, .1, col2='#8f949e', var=.12, grime=.3, streak=.45, scale=14, wear='#7a4a34', dirt=.4)
    s('siding2', '#71888e', .75, col2='#62797f', var=.3, grime=.2, streak=.35, ao=.1)
    s('rubber', '#1b1c24', .75, var=.2, grime=.2)
    s('black', '#0e0f18', .4, var=.2, grime=.2, wear='#4a4d60')
    s('pvc', '#8f93a6', .5, col2='#7e8296', var=.15, grime=.4, wear='#c5c8d2')
    s('copper', '#8a5a3e', .45, .7, var=.2, wear='#d29a70')
    s('brass', '#b08a3e', .35, .9, var=.2)
    s('chrome', '#c8ccd8', .16, 1, col2='#b2b7c6', var=.05, grime=.1)
    s('vred', '#a62c3a', .38, col2='#962634', var=.05, grime=.2, wear='#e8b8b0', coat=.3, dirt=.55, ao=.06); s('red', '#c02f3c', .3, dirt=.3, var=.15, coat=.5, grime=.15, wear='#f0a0a0')
    s('yellow', '#d8aa30', .36, dirt=.3, var=.1, coat=.5, grime=.15); s('blue', '#2f64b8', .36, dirt=.3, var=.1, coat=.5, grime=.15)
    s('green', '#2f9a62', .32, var=.1, coat=.5, grime=.2); s('white', '#dcdce6', .4, col2='#cbccd8', var=.08, grime=.2, wear='#ffffff')
    s('orange2', '#f08030', .7, var=.1); s('plushE', '#fff0d0', .95, var=.1, bump=.6, scale=30, grime=0, emit=.1); s('plushA', '#ff8858', .95, emit=.12, var=.12, bump=.6, scale=30, grime=0); s('plushB', '#f07cb4', .95, emit=.1, var=.12, bump=.6, scale=30, grime=0)
    s('plushC', '#f05c60', .95, emit=.12, var=.12, bump=.6, scale=30, grime=0); s('plushD', '#9474e0', .95, emit=.1, var=.12, bump=.6, scale=30, grime=0)
    s('roomwall', '#62578f', .8, col2='#594e86', var=.08, grime=.1, streak=.1, scale=30, bump=.2, ao=.6, dirt=.35)
    s('trimw', '#8a86a8', .55, col2='#7c7898', var=.05, grime=.2, wear='#c8c4dc')
    s('wainscot', '#33285c', .5, col2='#2a204e', var=.25, grime=.3, wear='#7a68a8', dirt=.3)
    s('ceil', '#5a4680', .85, col2='#4e3c70', var=.15, grime=.4, scale=5)
    s('duct2', '#a888c0', .45, .2, col2='#9878b0', var=.05, grime=.2, emit=.06)
    s('duct', '#744c8c', .42, .4, col2='#643f7a', var=.15, grime=.35, wear='#c8b4e0')
    s('floor', '#2d1432', .24, col2='#301736', var=.10, grime=0, wear='#8a6a90', weark=.35, coat=0, ior=1.24, spec=.3, tintc='#e890c0', dust=0, bump=0, scale=16)
    s('floor2', '#251029', .24, col2='#28132d', var=.10, grime=0, wear='#8a6a90', weark=.35, coat=0, ior=1.24, spec=.3, tintc='#e890c0', dust=0, bump=0, scale=16)
    s('fibox', '#8088b4', .55, .1, col2='#747ca6', var=.03, grime=.25, wear='#c8cce0', emit=.16)
    s('cab', '#28357a', .42, col2='#222d68', var=.15, grime=.25, wear='#6f7ec0', scale=12, dirt=.15, coat=.2)
    s('cab2', '#5a2a80', .42, col2='#4c226e', var=.15, grime=.25, wear='#a070c8', scale=12, dirt=.15, coat=.2)
    s('cabin', '#12142a', .55, var=.2, grime=.2, wear='#4a4d78')
    s('panelpk', '#8a3aa0', .35, col2='#78308e', var=.12, grime=.2, wear='#d890e0', coat=.3)
    s('clawb', '#983072', .45, var=.1, col2='#842660', grime=.25, wear='#f0a0d0', coat=.2, emit=.2)
    s('cabn', '#143058', .65, col2='#11294c', var=.1, grime=.15, scale=12, coat=.1, emit=.05, wear='#6f7ec0', dirt=.12); s('bandp', '#7a2c8c', .5, col2='#6c267e', var=.08, grime=.15, coat=.1, emit=.1, wear='#c080d8'); s('deckn', '#161c3a', .5, var=.1, grime=.15, wear='#4a4d78', emit=.12)
    s('framel', '#a06aae', .5, var=.05, grime=.1, emit=.25); s('trimdk', '#a8487e', .4, var=.1, grime=.1, coat=.2, emit=.08)
    s('trimpk', '#e0559a', .35, var=.1, grime=.1, coat=.4, emit=.35)
    s('candy', '#cfcfd8', .34, col2='#c2c2ce', var=.08, grime=.2, ao=.07, dirt=.5, wear='#f4f6ff', coat=.5)
    s('leather', '#8a2440', .5, col2='#701c34', var=.15, grime=.25, wear='#c06078')
    s('card', '#a8825a', .9, col2='#977250', var=.25, grime=.2, bump=.1); s('plank', '#8a5c3c', .5, col2='#744a30', var=.4, grime=.2, stretch=(9, 1, 9), coat=.1); s('tatami', '#b8ae74', .9, col2='#a69c64', var=.12, grime=.1, stretch=(1, 30, 1), scale=12); s('tilek', '#c8dcd8', .25, var=.12, grime=.15, coat=.4); s('rugm', '#8a3c3c', .95, col2='#6e2e34', var=.05, bump=.5); s('ivory', '#d8ccb4', .85, col2='#d2c6ae', var=.02, grime=0, bump=.05, dust=0); s('paper', '#e8e0cc', .9, var=.2, grime=.2, bump=.1); s('soil', '#3a2a22', .95, bump=.6); s('leaf', '#3f7a4a', .6, col2='#2f5f3c', var=.6)
    s('curtain', '#c89a6a', .9, col2='#b88a5c', var=.1, bump=.3, emit=.25); s('yaki', '#57483f', .74, ao=.06, col2='#3d332e', var=.75, grime=.3, stretch=(9, 9, 1), wear='#94765e', bump=.4, dirt=.35); s('clothw', '#c8ccd8', .9, var=.1, bump=.3, grime=.1); s('curt2', '#8a9ab0', .9, col2='#7a8aa2', var=.1, bump=.3, emit=.12); s('curt3', '#b06a5a', .9, col2='#9c5a4c', var=.1, bump=.3, emit=.15); s('awn', '#2c4f8a', .85, var=.25, bump=.3, grime=.3); s('cloth', '#b8c4dc', .9, var=.4, bump=.3, grime=.1)
    s('signframe', '#4c443e', .7, .1, col2='#3c3631', var=.05, grime=.3, scale=40, wear='#8a8078', emit=.12)
    s('clawx', '#4a1428', .4, .2, var=.1, grime=0, emit=.15)
    P['glassl'] = glass('glassl', '#50687c', .02, .05); P['glass'] = glass('glass', '#141c26', alpha=.09); P['glassc'] = glass('glassc', '#ffb0d0', .05, .03); P['frost'] = glass('frost', '#cfe0ee', .5, .28); P['lens'] = glass('lens', '#182030', .05, .85); P['glassd'] = glass('glassd', '#1a2420', .08, .95); P['globe'] = glow('globe', '#ffe4b0', 1.1)
    for n, c, k in (('npink', '#ff4fa8', 1.15), ('npinkb', '#ff4fa8', 1.0), ('nviolet', '#a860ff', 1.25), ('ncyan', '#3cd4f4', 1.15), ('warm', '#ffb765', 3.2), ('warm2', '#ff9a4a', 1.5), ('warm3', '#ffd9a0', 2.4), ('cool2', '#9ab8ff', .9), ('bulb', '#fffaf0', 3), ('bulbdim', '#8a7560', .35),
                    ('ledr', '#ff3548', 6), ('ledg', '#46ff8a', 4), ('white_l', '#ffe4f4', .8), ('kana', '#eaffff', 1), ('navy', '#3a1a80', 1), ('clawback', '#e84c98', .8), ('claw', '#b8b4cc', 1), ('clawline', '#4a1c5c', 1), ('ballw', '#fff6ee', 1), ('ballo', '#ee6a24', 1), ('headl', '#ffb4d8', 1.0), ('hotp', '#ff3d94', 1.0), ('hotp2', '#a82c6c', .8), ('clawside', '#f48cbc', .95), ('pinkpanel', '#ff3d94', 1), ('cyanpanel', '#1cc4e4', 1), ('orange', '#e05a18', 1), ('strip', '#ffc4e4', 1.1), ('coins', '#ff4a78', 1), ('coinr', '#ff2f50', 2), ('vendl', '#cfe0ff', .55), ('cream', '#fff3d6', 1.5)):
        P[n] = glow(n, c, k)
    gold = ramp(('#ffb400', '#ffd81a', '#ffe23c', '#fff8d0', '#fffbe6'), (0, .3, .55, .8, 1))          # the brightest golds that the view can show, by hand
    for i in range(32): _SHOW[tuple(round(float(v), 2) for v in gold[i, 0])] = tuple(float(np.interp(1 - i / 31, (0, .4, .62, .8, 1), k)) for k in ((2.3, 2.5, 2.8, 6.0, 9.0), (1.25, 1.6, 2.0, 5.3, 8.4), (-2.5, -2.5, -2.5, .2, 4.0)))
    P['gameY'] = picture('gameY', gold, 1.0, smooth=True)
    for i in range(10): P['scr%d' % i] = picture('scr%d' % i, screen(i), 1.0)
    for i in range(15): P['mar%d' % i] = picture('mar%d' % i, marquee(i), 1.0)
    for i in range(18): P['pos%d' % i] = picture('pos%d' % i, poster(i), (1.0, .65, .6)[i] if i < 3 else .3, .4)
    for i in range(4): P['art%d' % i] = picture('art%d' % i, sideart(i), .06, .4)
    for i in range(2):
        r_ = np.random.default_rng(60 + i); sh_ = (96, 192); y_ = np.linspace(0, 1, 96)[:, None]; e_ = np.clip(np.minimum(np.arange(192), np.arange(192)[::-1]) / 26, 0, 1); n_ = soft(sh_, 5, r_); P['soot%d' % i] = decal('soot%d' % i, '#14141c', np.clip(1 - y_ * (1.0 + 2.6 * (1 - n_)), 0, 1) ** 1.3 * e_ * np.clip(y_ * 30, 0, 1) * .6)
        n_ = soft(sh_, 7, r_); P['mud%d' % i] = decal('mud%d' % i, '#2a2622', np.clip(1.15 * y_ - (1 - n_) * 1.05 + .1, 0, 1) ** 1.2 * e_ * .75)
    for i in range(3): P['tone%d' % i] = decal('tone%d' % i, ('#3a3e4c', '#c8bcae', '#4a4044')[i], pool(i + 70, 96) * .22)
    for i in range(4): P['drip%d' % i] = decal('drip%d' % i, ('#1c1a20', '#201c1e', '#5a2e1a', '#1a1c22')[i], drips(i)); P['crack%d' % i] = decal('crack%d' % i, '#15141a', crack(i + 3)); P['splash%d' % i] = decal('splash%d' % i, ('#24231f', '#20221f')[i % 2], splash(i))
    for i in range(2):          # the white cabinets' flanks
        a, b, c = (('#2f6fd0', '#e2354f', '#1b2350'), ('#17a08c', '#f0a030', '#3a1b5c'))[i]; w_ = '#f0ecdc'; p = Px(90, 150, c); p.grad(0, 150, c, a, 14).stars(50, 90, i, w_)
        if i: [p.poly([(x_, 150), (x_ + 11, 150), (45 + (x_ - 45) * .25 + 3, 66), (45 + (x_ - 45) * .25, 66)], (b, w_, a, '#ffd24a')[k % 4]) for k, x_ in enumerate(range(-60, 140, 15))]
        else: [p.poly([(0, 172 - k * 17), (90, 82 - k * 17), (90, 91 - k * 17), (0, 181 - k * 17)], (b, w_, a, '#ffd24a', b)[k]) for k in range(5)]; p.disc(50, 66, 25, w_).disc(50, 66, 22, b).disc(50, 66, 16, c).sprite(38, 58, CRAB, {'#': w_}, 4)
        [p.rect(x_, 60 + 12 * k, 1, 9, w_) for k, x_ in enumerate(range(8, 80, 24))]; p.rect(0, 144, 90, 6, '#15141c').rect(0, 142, 90, 1, w_)
        P['cart%d' % i] = picture('cart%d' % i, p.a, .2)
    P['smudge'] = decal('smudge', '#c8d0e8', soft((128, 64), 4, np.random.default_rng(5)) ** 3 * .35)
    for i in range(3): P['shade%d' % i] = decal('shade%d' % i, '#07070b', pool(i + 20) * .5); P['wear%d' % i] = decal('wear%d' % i, '#8c7c90', pool(i + 30) * .09); P['damp%d' % i] = decal('damp%d' % i, '#1a1e26', pool(i + 40) * .6)
    P['clawart'] = picture('clawart', screen(9), .03, .4, .8)
    P['fuse'] = picture('fuse', Px(26, 17, '#14100e').txt(11, 4, 'FI', '#e8a84a', 2).a, 1.2)
    P['meter'] = picture('meter', Px(20, 10, '#d8dcd0').frame('#30343c').txt(3, 3, '0390', '#20242c').a, .1)
    P['led'] = picture('led', Px(44, 9, '#1a0410').ctxt(2, 'OPEN 10-24', '#ff4a5e').a, 1.8)
    P['warnp'] = picture('warnp', Px(15, 13, '#ffd21e').poly([(7.5, 1), (14, 12), (1, 12)], '#181818').rect(7, 5, 1, 4, '#ffd21e').rect(7, 10, 1, 1, '#ffd21e').a, 0)
    P['menu'] = picture('menu', poster(6), 0, .6)
    p = Px(60, 90, '#e2354f'); p.poly([(0, 0), (60, 0), (60, 28), (0, 46)], '#f4f0e6'); [p.rect(6 + 18 * c, 40 + 16 * r_, 12, 11, k) for r_ in range(3) for c, k in enumerate(('#2f9a62', '#f0c33c', '#2f6fd0'))]; p.ctxt(8, 'COLD', '#e2354f', 3)
    v_ = Px(44, 56, '#b0202c').grad(0, 56, '#c82a34', '#8a1420', 8); [v_.poly([(0, 38 + k * 5), (44, 24 + k * 5), (44, 27 + k * 5), (0, 41 + k * 5)], c) for k, c in enumerate(('#ffe9c8', '#ffb04a', '#f4e3c8'))]
    v_.ctxt(5, 'COLD', '#ffe9c8', 2).ctxt(18, 'DRINKS', '#ffd28a'); v_.rect(17, 27, 10, 21, '#e8f2ff').rect(18, 26, 8, 1, '#b8c8d8').rect(18, 48, 8, 1, '#8898a8').rect(17, 32, 10, 9, '#2a7ad0').poly([(17, 39), (27, 33), (27, 36), (17, 41)], '#ffe9c8').rect(18, 27, 2, 21, '#ffffff'); [v_.rect(x, y, 1, 2, '#9ad4ff') for x, y in ((15, 30), (29, 34), (14, 40), (30, 44), (22, 23))]
    P['vends'] = picture('vends', v_.a, .1); P['vend'] = picture('vend', p.a, .1); return P


# ------------------------------------------------------------------ things
def joystick(g, x, y, z, ball='red', s=1.0):
    g.lathe(P['black' if s > 1.2 else 'chrome'], (x, y, z), (0, 0, 1), [(.017 * s, 0), (.017 * s, .003), (.006 * s, .006), (.0045 * s, .05 * s)], 12); g.lathe(P['black'], (x, y, z), (0, 0, 1), [(.021 * s, 0), (.02 * s, .002)], 14)
    g.ball(P[ball], (x, y, z + .06 * s), .015 * s, seg=12)


def button(g, x, y, z, m, r=.0105): g.lathe(P['black'], (x, y, z), (0, 0, 1), [(r * 1.35, 0), (r * 1.35, .003), (r * 1.1, .004)], 12); g.lathe(P[m], (x, y, z + .003), (0, 0, 1), [(r, 0), (r, .005), (r * .75, .007)], 12)


def cabinet(g, M, w=.6, h=1.72, d=.72, scr=0, mar=0, art=0, body='cab', slim=False, stool=False):
    """An upright: side panels with their art and edging, coin door, control panel, tilted tube, speakers, lit marquee, a back with vents."""
    g.push(M); hw = w / 2; k = .42 if slim else d / .72; t = .011 if slim else .022; H = lambda f: f * h
    prof = [(.05, .0), (.05, .44 * h), (-.02, .47 * h), (-.02, .515 * h), (.15 * k, .555 * h), (.26 * k, .835 * h), (.04, .895 * h), (.03, h), (d - .1 * k, h), (d, .93 * h), (d, 0)]
    for s in (-1, 1):
        x = s * hw - (t if s > 0 else 0)
        g.prism(P[body], (x, 0, 0), (0, 1, 0), (0, 0, 1), (1, 0, 0), prof, t, .003, P['art%d' % (art % 4)])
        for a, b in zip(prof[:-1], prof[1:]):     # the edging round the panel
            c = s * hw - s * t / 2; g.bar(P['trimdk' if slim else 'trimpk'], (c, a[0] - .002, a[1]), (c, b[0] - .002, b[1]), .006 if slim else t + .004, .006, .001)
    iw = hw - t
    g.box(P[body], -iw, iw, .065, .085, .055 * h, .455 * h, .003); g.box(P['cabin'], -iw, iw, .08, .1, 0, .05 * h, .002)     # front, toe board
    for s in (-1, 1): g.cyl(P['chrome'], (s * iw * .8, .12, -.0), (s * iw * .8, .12, .03), .015, 8)
    for x_, w_, m_ in ((-iw, iw * 1.1, 'splash%d' % (art % 4)), (0, iw, 'splash%d' % ((art + 1) % 4))): stain(g, g.M @ T(x_, .065, .3), w_, .26, m_)
    # coin door: plate, frame, two lit slots, returns, lock, hinge
    cw = iw * .72; z0, z1 = .12 * h, .37 * h; g.box(P['steel'], -cw - .012, cw + .012, .052, .068, z0 - .012, z1 + .012, .003); g.box(P['cabin'], -cw, cw, .046, .06, z0, z1, .003)
    for s in (1,) if slim else (-1, 1):
        x = s * cw * .45; g.box(P['black'], x - .024, x + .024, .038, .05, z1 - .11, z1 - .025, .003); g.box(P['coinr'], x - .008, x + .008, .034, .04, z1 - .075, z1 - .035, .001)
        g.box(P['chrome'], x - .02, x + .02, .038, .048, z0 + .03, z0 + .075, .002); g.box(P['black'], x - .014, x + .014, .036, .042, z0 + .035, z0 + .068, .001)
    g.cyl(P['chrome'], (0, .05, z1 - .06), (0, .036, z1 - .06), .009, 10); g.cyl(P['steel'], (-cw - .004, .046, z0 + .01), (-cw - .004, .046, z1 - .01), .004, 8)
    # control deck, sloping to the player
    a = math.degrees(math.atan2(.04 * h, .17 * k + .02)); L = math.hypot(.04 * h, .17 * k + .02); cy, cz = (.15 * k - .02) / 2, .535 * h
    g.cb(P['panelpk'], (0, cy, cz - .012), (2 * iw, L, .022), rx=a, b=.003); g.box(P['panelpk'], -iw, iw, -.022, .06, .455 * h, .512 * h, .004); g.box(P['trimpk'], -iw, iw, -.026, -.02, .505 * h, .514 * h, .001)
    zz = lambda y: .515 * h + (y + .02) * math.tan(math.radians(a)); q = w / .6
    n = 1 if slim else 2
    for pl in range(n):
        ox = (-iw * .55 if n == 1 else (-iw * .72 if pl == 0 else iw * .12)); joystick(g, ox, .06 * k, zz(.06 * k), ('red', 'blue')[pl], .9 if slim else 1)
        for bi in range(6 if n == 1 else 4):
            row, c = divmod(bi, 3 if n == 1 else 2); button(g, ox + (.085 if n > 1 else iw * .52) + c * .03, .045 * k + row * .033 + c * .004, zz(.045 * k + row * .033), ('yellow', 'red', 'white', 'blue', 'green', 'yellow')[(bi + pl) % 6], .0095)
    # tube in its bezel
    p0, p1 = Vector((0, .165 * k, .56 * h)), Vector((0, .27 * k, .83 * h)); up = (p1 - p0).normalized(); nm = Vector((0, -up.z, up.y)); mid = (p0 + p1) / 2; ph = (p1 - p0).length
    rot = Matrix((Vector((1, 0, 0)), -nm, up)).transposed()
    sw = min(iw * 1.72, ph * .84 * 1.03); sh = sw / 1.03
    def slab(m, cx, cu, off, sx, su, th, b=.003): c = mid + up * cu + nm * off; g.box(P[m], c.x + cx - sx / 2, c.x + cx + sx / 2, c.y - th / 2, c.y + th / 2, c.z - su / 2, c.z + su / 2, b, rot)
    slab('cabin', 0, 0, -.03, 2 * iw, ph, .02)
    for s in (-1, 1): slab('black', s * (iw + sw / 2) / 2, 0, -.012, iw - sw / 2, ph, .024, .008); slab('black', 0, s * (ph + sh) / 4, -.012, 2 * iw, (ph - sh) / 2, .024, .008)
    C = lambda u, v, o: mid + Vector((u, 0, 0)) + up * v + nm * o
    screen_quad(g, P['scr%d' % scr], *[C(u * sw, v * sh, -.005) for u, v in ((-.5, .5), (.5, .5), (.5, -.5), (-.5, -.5))])
    # hood with the loudspeakers, marquee
    g.cb(P['cabin'], (0, .15 * k, .868 * h), (2 * iw, .23 * k, .014), rx=-math.degrees(math.atan2(.06 * h, .22 * k)), b=.002)
    for s in (-1, 1):
        for i in range(3): g.cyl(P['black'], (s * iw * .5 + (i - 1) * .02, .12 * k, .872 * h), (s * iw * .5 + (i - 1) * .02, .118 * k, .862 * h), .007, 8)
    z0, z1 = .905 * h, .988 * h
    g.box(P['black'], -iw, iw, .055, .075, z0 - .004, z1 + .004, .002); g.pic(P['mar%d' % mar], (-iw + .008, .053, z1), (iw - .008, .053, z1), (iw - .008, .053, z0), (-iw + .008, .053, z0))
    for z in (z0 - .004, z1 + .001): g.box(P['trimpk'] if z > z0 else P['chrome'], -iw, iw, .044, .058, z, z + .007, .001)
    g.box(P['cabin'], -iw, iw, .04, d - .1 * k, h - .012, h - .001, .003)
    g.box(P['cabin'], -iw, iw, d - .02, d - .006, .02, .92 * h, .003)
    for i in range(7): g.box(P['black'], -iw * .6, iw * .6, d - .008, d - .001, .6 * h + i * .025, .6 * h + i * .025 + .012, .001)
    g.pic(P['warnp'], (-iw * .9, .0635, .44 * h), (-iw * .78, .0635, .44 * h), (-iw * .78, .0635, .44 * h - .035), (-iw * .9, .0635, .44 * h - .035)); g.pic(P['pos%d' % ((art * 3 + 8) % 15)], (iw * .8, .0635, .445 * h), (iw * .96, .0635, .445 * h), (iw * .96, .0635, .445 * h - .07), (iw * .8, .0635, .445 * h - .07))
    g.tube(P['rubber'], [(iw * .4, d, .12), (iw * .4, d + .05, .1), (iw * .3, d + .06, .012), (iw * 1.1, d + .07, .012)], .006, 8)
    if stool: barstool(g, 0, -.38)
    g.pop()


def slimcab(g, M, w=.345, h=1.455, d=.56, scr=0, mar=0, art=0):
    """The painted row: slim and upright, its front nearly flat; every height read on the painting."""
    g.push(M); hw = w / 2; t = .011; iw = hw - t
    prof = [(.02, 0), (.02, .385 * h), (-.008, .392 * h), (-.008, .457 * h), (.012, .462 * h), (.013, .57 * h), (.014, .835 * h), (.015, .88 * h), (.015, h), (d - .08, h), (d, .93 * h), (d, 0)]
    for s in (-1, 1):
        g.prism(P['cabn'], (s * hw - (t if s > 0 else 0), 0, 0), (0, 1, 0), (0, 0, 1), (1, 0, 0), prof, t, .002)
        for a, b in zip(prof[:8], prof[1:9]): c = s * (hw - t / 2); g.bar(P['trimdk'], (c, a[0] - .002, a[1]), (c, b[0] - .002, b[1]), .0045, .004, .0005)
    # lower front: two sunk panels, the lit coin slot on its little plate, lock, returns, toe board
    g.box(P['cabn'], -iw, iw, .035, .055, .05 * h, .39 * h, .003); g.box(P['cabin'], -iw, iw, .05, .07, 0, .055 * h, .002)
    for x0, x1, z0, z1 in ((-.86 * iw, -.22 * iw, .1 * h, .345 * h), (-.1 * iw, .86 * iw, .075 * h, .36 * h)):
        g.box(P['cabin'], x0, x1, .0325, .04, z0, z1, .001); g.box(P['cabn'], x0 + .004, x1 - .004, .031, .038, z0 + .004, z1 - .004, .003)
    x = .3 * iw; g.box(P['black'], x - .021, x + .021, .022, .032, .262 * h, .322 * h, .003); g.box(P['coins'], x - .0055, x + .0055, .018, .024, .277 * h, .306 * h, .001)
    # band, ledge and dark deck: the stick stands on it, the buttons in two staggered rows behind
    g.box(P['bandp'], -iw, iw, -.006, .055, .392 * h, .452 * h, .003); g.box(P['trimpk'], -iw, iw, -.0095, -.004, .449 * h, .457 * h, .001); g.box(P['cabin'], -iw, iw, -.004, .055, .449 * h, .457 * h, .001); g.box(P['deckn'], -iw, iw, .052, .066, .455 * h, .578 * h, .002)
    joystick(g, -.72 * iw, .022, .457 * h, 'red', 1.21)
    for b, m in enumerate(('red', 'yellow', 'white', 'yellow', 'plushD', 'blue')): p = ((-.1 + b * .125) * iw, .053, (.478 if b % 2 else .49) * h); g.lathe(P['black'], p, (0, -1, .35), [(.0125, 0), (.0125, .004), (.0105, .005)], 12); g.lathe(P[m], p, (0, -1, .35), [(.0095, .004), (.0095, .010), (.007, .012)], 12)
    # tube, bezel, hood with its loudspeakers, marquee
    g.box(P['black'], -iw, iw, .062, .08, .57 * h, .84 * h, .002); sw, z0, z1 = .126, .575 * h, .806 * h
    for q in (-1, 1): g.box(P['deckn'], q * (iw + sw) / 2 - (iw - sw) / 2, q * (iw + sw) / 2 + (iw - sw) / 2, .05, .07, .57 * h, .84 * h, .003)
    g.box(P['deckn'], -iw, iw, .05, .07, z1, .84 * h, .003); screen_quad(g, P['scr%d' % scr], (-sw, .056, z1), (sw, .056, z1), (sw, .056, z0), (-sw, .056, z0))
    g.cb(P['black'], (0, .045, .86 * h), (2 * iw, .06, .01), rx=-30, b=.002); [g.cyl(P['black'], (q * iw * .5 + i * .016, .03, .866 * h), (q * iw * .5 + i * .016, .026, .858 * h), .005, 8) for q in (-1, 1) for i in (-1, 0, 1)]
    z0, z1 = .888 * h, .982 * h; g.box(P['black'], -iw, iw, .03, .05, z0 - .006, h - .004, .002); g.pic(P['mar%d' % mar], (-iw + .004, .028, z1), (iw - .004, .028, z1), (iw - .004, .028, z0), (-iw + .004, .028, z0)); [g.box(P['trimdk'], -iw, iw, .02, .032, z, z + .006, .001) for z in (z0 - .007, z1 + .001)]
    g.box(P['cabin'], -iw, iw, .018, d - .08, h - .012, h - .001, .003); g.box(P['cabin'], -iw, iw, d - .02, d - .006, .02, .92 * h, .003)
    for i in range(6): g.box(P['black'], -iw * .6, iw * .6, d - .008, d - .001, .6 * h + i * .025, .6 * h + i * .025 + .012, .001)
    g.pop()


def barstool(g, x, y, m='leather', h=.48):
    g.lathe(P['chrome'], (x, y, 0), (0, 0, 1), [(.17, 0), (.17, .008), (.05, .022), (.024, .03), (.024, h - .06), (.09, h - .045)], 20)
    g.lathe(P[m], (x, y, h - .05), (0, 0, 1), [(.15, 0), (.165, .012), (.165, .045), (.15, .058), (.05, .064)], 22); g.lathe(P['chrome'], (x, y, h - .052), (0, 0, 1), [(.167, 0), (.17, .006), (.167, .012)], 22)


def candycab(g, M, scr=7, m='candy', stool=True):
    """A white sit-down cabinet, Japanese style: rounded shell, big tilted tube, two-player deck."""
    g.push(M); w = .74
    prof = [(.16, .0), (.16, .52), (.0, .60), (.0, .67), (.2, .72), (.36, 1.18), (.22, 1.26), (.26, 1.36), (.5, 1.4), (.72, 1.26), (.8, .9), (.8, 0)]
    for s in (-1, 1):
        g.prism(P[m], (s * w / 2 - (.05 if s > 0 else 0), 0, 0), (0, 1, 0), (0, 0, 1), (1, 0, 0), prof, .05, .016)
        x = s * w / 2; ins = [(.2, .16), (.2, .5), (.1, .62), (.24, .7), (.42, 1.2), (.32, 1.27), (.5, 1.33), (.66, 1.22), (.74, .88), (.74, .16)]
        g.prism(P['black'], (x - (.0 if s > 0 else .003), 0, 0), (0, 1, 0), (0, 0, 1), (1, 0, 0), ins, .003, .001, P['cart%d' % (scr % 2)])
        for a, b in zip(prof, prof[1:] + prof[:1]): g.bar(P['black'], (x - s * .006, a[0], a[1]), (x - s * .006, b[0], b[1]), .013, .012, .003)
        g.box(P['steel'], x - (.0 if s > 0 else .004), x + (.004 if s > 0 else 0), .18, .78, .02, .13, .001)
        for q in ((.24, .2), (.7, .2), (.7, .84), (.46, 1.27)): g.cyl(P['chrome'], (x, *q), (x + s * .006, *q), .009, 8, .002)
    i = w / 2 - .05; g.box(P['steel'], -i, i, .165, .175, .02, .11, .002); g.box(P['black'], -i, i, .163, .172, .5, .506, .001); g.tube(P['rubber'], [(.2, .8, .2), (.2, .86, .17), (.2, .88, .012), (.32, .9, .012)], .007, 8)
    g.box(P[m], -i, i, .17, .2, .04, .56, .006); g.box(P['steel'], -.16, .16, .158, .175, .12, .46, .004); g.box(P['black'], -.05, .05, .15, .165, .34, .42, .004); g.box(P['coinr'], -.006, .006, .146, .152, .36, .4, .001); g.cyl(P['chrome'], (.11, .16, .3), (.11, .145, .3), .01, 10)
    stain(g, g.M @ T(-i, .17, .34), i * 2, .3, 'splash%d' % (scr % 4)); stain(g, g.M @ T(-i, .17, .56), .2, .3, 'drip%d' % (scr % 2)); stain(g, g.M @ T(.1, .17, .56), .18, .22, 'drip3'); stain(g, g.M @ T(-.3, -.001, .65), .6, .07, 'splash%d' % ((scr + 1) % 4))
    g.cb(P[m], (0, .1, .672), (2 * i, .23, .03), rx=14, b=.008); g.box(P[m], -i, i, .0, .1, .59, .655, .012)
    for p in (0, 1):
        x = -.24 + p * .27; joystick(g, x, .08, .688, ('red', 'green')[p])
        for b in range(6): r_, c = divmod(b, 3); button(g, x + .07 + c * .032, .07 + r_ * .036 + c * .005, .684 + r_ * .009, ('blue', 'yellow', 'red', 'white', 'green', 'red')[b], .0115)
    p0, p1 = Vector((0, .2, .72)), Vector((0, .36, 1.18)); up = (p1 - p0).normalized(); nm = Vector((0, -up.z, up.y)); mid = (p0 + p1) / 2; rot = Matrix((Vector((1, 0, 0)), -nm, up)).transposed(); ph = .487
    def slab(m_, cx, cu, off, sx, su, th, b=.01): c = mid + up * cu + nm * off; g.box(P[m_], cx - sx / 2, cx + sx / 2, c.y - th / 2, c.y + th / 2, c.z - su / 2, c.z + su / 2, b, rot)
    slab('black', 0, 0, -.03, 2 * i, ph, .02); sh = .42; sw = sh * 1.03
    for s in (-1, 1): slab('black', s * (i + sw / 2) / 2, 0, -.008, i - sw / 2, ph, .03); slab('black', 0, s * (ph + sh) / 4, -.008, 2 * i, (ph - sh) / 2, .03)
    c = [mid + Vector((u * sw / 2, 0, 0)) + up * v * sh / 2 - nm * .015 for u, v in ((-1, 1), (1, 1), (1, -1), (-1, -1))]; screen_quad(g, P['scr%d' % scr], *c)
    g.pic(P['mar%d' % (scr - 5)], (-i, .243, 1.355), (i, .243, 1.355), (i, .215, 1.262), (-i, .215, 1.262))
    g.cb(P[m], (0, .39, 1.375), (2 * i, .26, .03), rx=10, b=.008); g.cb(P[m], (0, .61, 1.325), (2 * i, .27, .03), rx=-32, b=.008); g.cb(P[m], (0, .76, 1.08), (2 * i, .03, .37), rx=-12, b=.006); g.box(P[m], -i, i, .77, .8, .03, .9, .006)
    for q in range(6): g.box(P['black'], -.2, .2, .796, .803, .55 + q * .03, .565 + q * .03, .002)
    if stool: barstool(g, 0, -.34, 'blue' if scr % 2 else 'leather', .42)
    g.pop()


def plush(g, x, y, z, s, k, rz=0, rx=0, ry=0):
    """Five kinds: bear, rabbit, cat, chick, octopus; the colour goes with k."""
    m = P['plush' + 'ACDEB'[(k * 7 // 5) % 5]]; kind = k % 5; g.push(T(x, y, z, rz, s) @ Matrix.Rotation(math.radians(rx), 4, 'X') @ Matrix.Rotation(math.radians(ry), 4, 'Y')); E = P['black']
    if kind == 4:
        g.ball(m, (0, 0, .1), .06, (1, 1, .95), 12); [g.ball(m, (.05 * math.cos(a), .05 * math.sin(a), .03), .024, (1, 1, .9), 8) for a in [i * 1.047 for i in range(6)]]; [g.ball(E, (q * .022, -.055, .105), .006, seg=6) for q in (-1, 1)]
    elif kind == 3:
        g.ball(m, (0, 0, .06), .062, (1, 1, .95), 12); g.ball(m, (0, -.008, .135), .042, (1, 1, 1), 10); g.ball(P['orange2'], (0, -.052, .13), .012, (1, 1.3, .7), 8)
        for q in (-1, 1): g.ball(E, (q * .016, -.045, .145), .005, seg=6); g.ball(m, (q * .06, 0, .07), .026, (.5, 1, .9), 8); g.ball(P['orange2'], (q * .022, -.03, .006), .014, (1, 1.5, .5), 8)
    else:
        g.ball(m, (0, 0, .055), .056, (1, .9, 1), 10); g.ball(m, (0, -.008, .132), .05, (1.1, .95, .95), 12)
        for q in (-1, 1):
            if kind == 1: g.ball(m, (q * .024, 0, .2), .019, (.7, .5, 2.1), 8)
            elif kind == 2: g.lathe(m, (q * .032, 0, .162), (q * .3, 0, 1), [(.02, 0), (.014, .016), (.003, .034)], 8)
            else: g.ball(m, (q * .04, 0, .174), .019, (1, .6, 1), 8)
            g.ball(E, (q * .019, -.052, .139), .0055, seg=6); g.ball(m, (q * .055, -.02, .07), .02, (1.4, .8, .8), 8); g.ball(m, (q * .032, -.045, .02), .023, (.85, 1.2, .8), 8)
        g.ball(P['white'], (0, -.05, .12), .014, (1.2, .6, .8), 8)
    g.pop()


def claw_machine(g, M, w=.9, d=.8, h=1.873, n=46, clear=False):
    g.push(M); lit = part('light_claw_%d' % (1 + ('light_claw_1' in PARTS)), g); hw = w / 2; e = .035; zb, zt = .70, 1.70
    g.box(P['clawb'], -hw, hw, .02, d, .05, zb - .06, .012); g.box(P['black'], -hw + .03, hw - .03, .05, d - .03, 0, .06, .004)
    g.box(P['trimpk'], -hw - .008, hw + .008, .0, d + .008, zb - .07, zb - .035, .006); g.box(P['white'], -hw, hw, .01, d, zb - .035, zb, .008)
    # deck: buttons and lamps; prize door; chequer band
    g.cb(P['white'], (0, -.045, zb - .055), (w * .8, .12, .035), rx=12, b=.008); joystick(g, -.18, -.04, zb - .035); button(g, .02, -.045, zb - .036, 'red', .02); button(g, .1, -.045, zb - .036, 'blue', .02); g.pic(P['led'], (.15, -.1, zb - .035), (.33, -.1, zb - .035), (.33, -.105, zb - .075), (.15, -.105, zb - .075))
    g.box(P['chrome'], -.36, -.04, -.004, .03, .1, .4, .006); g.box(P['black'], -.34, -.06, -.008, .02, .12, .38, .004); g.cb(P['glass'], (-.2, -.012, .26), (.27, .006, .22), rx=6)
    g.box(P['wainscot'], .3, hw - .03, .01, .03, .39, .455, .004); g.box(P['wainscot'], .3, hw - .03, .01, .03, .07, .235, .004)
    for i in range(20):
        for r_ in range(2): g.box(P['clawb' if (i + r_) % 2 else 'wainscot'], -hw + i * w / 20, -hw + (i + 1) * w / 20, .012, .022, .25 + r_ * .057, .307 + r_ * .057, .001)
    for sx in (-1, 1):
        for o_ in (.004, .019): lit.box(P['headl'], sx * (hw - o_) - .003, sx * (hw - o_) + .003, .008, .016, zb, zt, .001)
        for y in (d - e / 2,): g.box(P['trimpk'], sx * (hw - .01) - .01, sx * (hw - .01) + .01, y - e / 2, y + e / 2, zb, zt, .004)
        lit.box(P['strip'], sx * (hw - .03) - .007, sx * (hw - .03) + .007, .03, .04, zb + .01, zt - .01, .002)
        g.box(P['glass' if sx < 0 or clear else 'clawside'], sx * (hw - .012) - .003, sx * (hw - .012) + .003, .05, d - .05, zb, zt, 0)
    if not clear:                                             # the closed side: a printed panel in its frame, over the lit lining
        x = hw - .008; g.box(P['clawb'], x, x + .012, .05, d - .03, zb, zt, .002); y0_, y1_ = .09, d - .07; zq = zt - .05; g.pic(P['clawart'], (x + .0135, y0_, zq), (x + .0135, y1_, zq), (x + .0135, y1_, zq - (y1_ - y0_)), (x + .0135, y0_, zq - (y1_ - y0_)))
        for a_, b_, c_, d_ in ((.05, d - .03, zt - .02, zt), (.05, d - .03, zb, zb + .02), (.05, .07, zb, zt), (d - .05, d - .03, zb, zt)): g.box(P['chrome'], x + .01, x + .018, a_, b_, c_, d_, .002)
    g.box(P['glassc'], -hw + e, hw - e, .016, .022, zb, zt, 0); lit.box(P['clawback'], -hw + e, hw - e, d - .03, d - .015, zb, zt, .002)
    g.box(P['white'], -hw + .02, hw - .02, .04, d - .03, zb, zb + .02, .004)
    r = random.Random(4)                                     # the heap: high in the near right corner, running down to the chute on the left
    top = lambda x, y: .03 + .40 * max(0, (x + hw) / w) ** 1.3 * (1 - .35 * max(0, y - .1) / d)
    pts = [(hw - .048 - c * .078 + r.uniform(-.008, .008), .07 + r.uniform(0, .03), k * .078 + c * .01) for k in range(6 if True else 4) for c in range(3) if k < 6 - c]; n0 = len(pts)
    for k in range(420):
        x, y = r.uniform(-hw + .08, hw - .07), r.uniform(.1, d - .1)
        if x < -hw + .27 and y < .3: continue
        z = r.uniform(0, 1) ** .5 * top(x, y)
        if all((x - a) ** 2 + (y - b) ** 2 + (z - c) ** 2 * 1.3 > .066 ** 2 for a, b, c in pts): pts.append((x, y, z))
        if len(pts) > 96: break
    for k, (x, y, z) in enumerate(pts): fr_ = k < n0; plush(g, x, y, zb + .02 + z, r.choice((.62, .7, .78)) if fr_ else r.choice((.55, .68, .85)), r.choice((0, 1, 8, 11, 2, 12, 1, 0, 3)) if fr_ else r.randrange(25), r.uniform(-80, 80) if fr_ else r.uniform(-180, 180), r.uniform(-40, 30) if fr_ else r.uniform(-75, 75), r.uniform(-40, 40) if fr_ else r.uniform(-60, 60))
    g.box(P['glass'], -hw + .26, -hw + .264, .03, .3, zb, zb + .22, 0); g.box(P['glass'], -hw + .03, -hw + .26, .3, .304, zb, zb + .22, 0); g.box(P['clawx'], -hw + .04, -hw + .25, .04, .29, zb + .015, zb + .022, .002)
    for x in (-hw * .33, hw * .33): g.box(P['hotp2'], x - .003, x + .003, d - .034, d - .028, zb, zt, 0)          # the back panel's joints, a shelf rail, corner beads
    for z in (zb + .5, zb + .78): g.box(P['hotp2'], -hw + e, hw - e, d - .034, d - .028, z, z + .005, 0)
    for sx in (-1, 1): g.box(P['hotp2'], sx * (hw - .035) - .008, sx * (hw - .035) + .008, d - .05, d - .03, zb, zt, .002)
    g.bar(P['chrome'], (-hw + .05, d - .1, zb + .62), (hw - .05, d - .1, zb + .62), .012)
    # gantry, winch, cable, claw
    for y in (.12, d - .12): g.bar(P['chrome'], (-hw + .04, y, zt - .06), (hw - .04, y, zt - .06), .018)
    cx, cy = hw - .062, .075; zc = zt - .27; g.bar(P['chrome'], (cx, .04, zt - .03), (cx, d - .1, zt - .03), .016); g.box(P['clawx'], cx - .03, cx + .03, cy - .03, cy + .05, zt - .075, zt - .04, .008); g.cyl(P['rubber'], (cx, cy, zt - .07), (cx, cy, zc + .07), .005, 8)
    g.lathe(P['clawx'], (cx, cy, zc), (0, 0, 1), [(.014, 0), (.026, .015), (.026, .05), (.01, .075)], 16)
    for i in range(3):
        a = 2 * math.pi * i / 3 + .15; q = lambda rr, z: (cx + rr * math.cos(a), cy + rr * math.sin(a) * .9, zc + z); g.tube(P['clawx'], [q(.02, .02), q(.05, 0), q(.052, -.05), q(.018, -.09)], .006, 8, .03)
    g.box(P['panelpk'], -hw - .01, hw + .01, -.01, d + .01, zt, zt + .04, .006); lit.box(P['pinkpanel'], -hw, hw, 0, d, zt + .04, h - .02, .012); lit.box(P['headl'], hw - .15, hw - .03, -.004, .01, zt + .055, h - .04, .004); lit.box(P['hotp'], -hw + .002, hw - .002, .012, .03, .475, .655, .006); lit.box(P['headl'], hw - .125, hw - .05, .002, .02, .565, .625, .004); g.box(P['trimpk'], -hw - .008, hw + .008, -.008, d + .008, h - .025, h, .008)
    lit.box(P['white_l'], -hw + .02, hw - .02, .024, .05, zt - .065, zt - .002, .003)
    tl = lambda u, v, o: Vector((u, .1 - o + (v - .2) * -.18, h + .03 + v)); g.box(P['trimpk'], -.25, .25, .1, .34, h - .005, h + .03, .01); g.cb(P['clawb'], (0, .165, h + .215), (.46, .1, .39), rx=10.2, b=.02); g.cb(P['black'], (0, .117, h + .217), (.41, .02, .37), rx=10.2, b=.006)
    named_quad('screen_claw_' + lit.name[-1], g, P['scr9'], tl(-.175, .358, -.003), tl(.175, .358, -.003), tl(.175, .018, -.003), tl(-.175, .018, -.003))
    g.text(P['cream'], 'CATCH', F['bold'], (-.31, -.004, zt + .058), (1, 0, 0), (0, 0, 1), .13, .006, .004, width=.44); g.pop()


def racer(g, M, scr=8):
    g.push(M)
    g.box(P['black'], -.36, .36, 0, 1.5, 0, .07, .015); g.box(P['red'], -.36, .36, .95, 1.5, .07, .8, .03); g.box(P['black'], -.3, .3, .9, .97, .12, .5, .01)
    for s in (-1, 1): g.prism(P['red'], (s * .36 - (.03 if s > 0 else 0), 0, 0), (0, 1, 0), (0, 0, 1), (1, 0, 0), [(.8, .07), (.88, .8), (1.02, 1.5), (1.15, 1.72), (1.5, 1.72), (1.5, .07)], .03, .008, P['art2'])
    g.cb(P['black'], (0, 1.08, 1.12), (.66, .05, .66), rx=-9, b=.01); y = lambda z: 1.05 + (z - 1.12) * .158
    screen_quad(g, P['scr%d' % scr], (-.281, y(1.4), 1.4), (.281, y(1.4), 1.4), (.281, y(.86), .86), (-.281, y(.86), .86))
    g.box(P['black'], -.33, .33, 1.08, 1.45, 1.46, 1.7, .01); g.pic(P['mar3'], (-.31, 1.076, 1.68), (.31, 1.076, 1.68), (.31, 1.076, 1.49), (-.31, 1.076, 1.49))
    g.cb(P['black'], (0, .92, .78), (.64, .22, .06), rx=-25, b=.015)
    c = Vector((0, .78, .84)); ax = Vector((0, -.85, .5)).normalized(); u = Vector((1, 0, 0)); v = ax.cross(u); ring = [c + (u * math.cos(t) + v * math.sin(t)) * .15 for t in [i * 2 * math.pi / 28 for i in range(29)]]
    g.tube(P['rubber'], ring, .016, 10, .005); g.cyl(P['chrome'], c - ax * .12, c, .02); g.ball(P['yellow'], c + ax * .002, .035, (1, 1, .6))
    for t in (.3, math.pi - .3, 1.5 * math.pi): g.bar(P['chrome'], c, c + (u * math.cos(t) + v * math.sin(t)) * .145, .022, .008)
    for x in (-.08, .1): g.cb(P['alu'], (x, .9, .2), (.07, .02, .12), rx=-35)
    g.pad(P['leather'], (0, .33, .3), (.5, .5, .17)); g.pad(P['leather'], (0, .06, .7), (.46, .15, .74), 12); g.pad(P['black'], (0, .02, 1.12), (.28, .1, .16), 12); g.box(P['black'], -.18, .18, .12, .5, .07, .22, .01)
    for s in (-1, 1): g.pad(P['leather'], (s * .25, .3, .36), (.1, .46, .17)); g.pad(P['black'], (s * .21, .03, .72), (.09, .19, .6), 12)
    g.tube(P['chrome'], [(.3, .75, .3), (.3, .6, .32), (.3, .58, .5)], .012); g.ball(P['black'], (.3, .58, .52), .028); g.pop()


def gacha(g, M, cols=2, rows=2):
    """Capsule machines, stacked: a clear hopper of capsules, a dial, a chute."""
    g.push(M); w, d, h = .31, .34, .62; r = random.Random(5)
    for c in range(cols):
        for j in range(rows):
            m = ('red', 'white', 'blue', 'yellow', 'green')[(c * 2 + j) % 5]; x, z = c * (w + .008), .08 + j * (h + .01); g.push(T(x, 0, z))
            g.box(P[m], 0, w, .02, d, 0, .27, .012); g.box(P[m], 0, w, .02, d, h - .04, h, .012); g.box(P[m], 0, w, d - .03, d, .26, h - .03, .004)
            for q in (0, w - .02): g.box(P[m], q, q + .02, .02, .05, .26, h - .03, .004)
            g.box(P['glass'], .02, w - .02, .03, .034, .27, h - .04, 0); g.box(P['glass'], .004, .008, .05, d - .03, .27, h - .04, 0); g.box(P['glass'], w - .008, w - .004, .05, d - .03, .27, h - .04, 0)
            for i in range(26):
                cc = (r.uniform(.045, w - .045), r.uniform(.07, d - .07), .3 + (i // 9) * .055 + r.uniform(0, .015)); g.ball(P[('red', 'yellow', 'blue', 'green', 'plushA', 'plushD')[i % 6]], cc, .028, seg=8)
            g.lathe(P['chrome'], (w / 2, .02, .165), (0, -1, 0), [(.05, 0), (.05, .008), (.032, .012), (.03, .022)], 18); g.cb(P['chrome'], (w / 2, -.012, .165), (.075, .022, .018), ry=25, b=.004)
            g.box(P['black'], w / 2 - .06, w / 2 + .06, .008, .03, .02, .095, .006); g.cb(P['chrome'], (w / 2, .004, .05), (.1, .006, .05), rx=15); g.pic(P['pos%d' % ((c + j * 3) % 4 + 3)], (.03, .017, .255), (.1, .017, .255), (.1, .017, .205), (.03, .017, .205)); g.box(P['chrome'], w - .075, w - .045, .012, .022, .215, .25, .002); g.pop()
    g.box(P['black'], -.01, cols * (w + .008) + .002, .03, d, 0, .08, .008); g.pop()


def vending(g, M):
    g.push(M); w, d, h = .95, .68, 1.83
    [g.box(P['vred'], *v, .012) for v in ((0, w, .03, d, .06, .8), (0, w, .03, d, 1.75, h), (0, .05, .03, d, .78, 1.77), (w - .05, w, .03, d, .78, 1.77), (.04, w - .04, .5, d, .78, 1.77))]; [g.box(P['white'], *v, 0) for v in ((.05, .056, .03, .5, .8, 1.75), (w - .056, w - .05, .03, .5, .8, 1.75), (.05, w - .05, .03, .5, .8, .806), (.05, w - .05, .03, .5, 1.744, 1.75))]; part('light_vend', g).box(P['white_l'], .08, w - .08, .04, .07, 1.725, 1.742, .003); g.box(P['white'], .012, w - .012, .018, .04, .1, .8, .008); g.box(P['white'], .012, w - .012, .018, .04, 1.755, h - .012, .008); g.box(P['black'], .03, w - .03, .06, d, 0, .07, .004); [g.cyl(P['steel'], (x_, y_, 0), (x_, y_, .06), .03, 12) for x_ in (.08, w - .08) for y_ in (.1, d - .08)]; g.cyl(P['chrome'], (w - .035, .02, 1.05), (w - .035, .004, 1.05), .014, 12); [g.cyl(P['steel'], (.008, .02, z_), (.008, .02, z_ + .09), .011, 10) for z_ in (.3, 1.0, 1.6)]; g.box(P['vendl'], .06, w - .06, .488, .498, .81, 1.74, .002); g.box(P['alu'], .04, w - .04, .015, .035, 1.72, 1.75, .003)
    r = random.Random(3)
    for j in range(3):
        z = .88 + j * .28; g.box(P['alu'], .05, w - .05, -.002, .03, z - .035, z, .003); g.box(P['alu'], .056, w - .056, .03, .486, z - .012, z, .002)
        for i in range(11):
            x = .1 + i * .075; m = P[('red', 'blue', 'green', 'yellow', 'white', 'orange')[r.randrange(6)]]
            for y_ in (.04, .15, .26, .37):
                if j % 2: g.lathe(m, (x, y_, z), (0, 0, 1), [(0, 0), (.026, 0), (.03, .008), (.03, .1), (.025, .115), (0, .114)], 12)
                else: g.lathe(m, (x, y_, z), (0, 0, 1), [(0, 0), (.028, 0), (.028, .12), (.012, .15), (.012, .175), (0, .175)], 12)
                g.lathe(P[('paper', 'yellow', 'white')[(i * 5 + j * 2) % 3]], (x, y_, z + .035), (0, 0, 1), [(.0305, 0), (.0308, .002), (.0308, .04), (.0305, .042)], 12)
            g.box(P['paper'], x - .02, x + .02, -.006, -.002, z - .012, z - .001, 0)
            g.box(P['ledr' if (i + j) % 5 == 0 else 'ledg'], x - .014, x + .014, -.004, .004, z - .026, z - .012, .001)
    g.box(P['glass'], .05, w - .05, -.04, -.036, .82, 1.74, 0)
    for x in (.04, w - .06): g.box(P['white'], x, x + .02, -.045, .03, .8, 1.76, .004)
    for z in (.795, 1.745): g.box(P['white'], .04, w - .04, -.045, .03, z, z + .02, .004)
    for x, s_ in ((0, -1), (w, 1)):
        for z in (.5, 1.2): g.box(P['black'], x - .001, x + .001, .05, d - .02, z, z + .004, 0)
        g.pic(P['vends'], *[(x + s_ * .0015, y, z) for y, z in (((.1, 1.72), (d - .08, 1.72), (d - .08, .92), (.1, .92)) if s_ > 0 else ((d - .08, 1.72), (.1, 1.72), (.1, .92), (d - .08, .92)))]); [g.box(P['acdark'], x - .002, x + .002, .2, .5, .16 + i * .04, .175 + i * .04, .001) for i in range(7)]
    g.box(P['black'], .12, w - .32, .015, .035, .2, .42, .01); g.cb(P['steel'], (.375, .012, .32), (.48, .008, .17), rx=5); g.box(P['alu'], w - .24, w - .07, .012, .035, .28, .74, .006); g.box(P['black'], w - .2, w - .16, .006, .02, .64, .7, .002); g.box(P['ledg'], w - .2, w - .1, .008, .016, .55, .59, .001); g.box(P['chrome'], w - .19, w - .12, .0, .02, .33, .39, .004)
    g.pic(P['vend'], (.12, .016, .76), (w - .32, .016, .76), (w - .32, .016, .47), (.12, .016, .47)); g.pop()


def changer(g, M):
    g.push(M); g.box(P['steel'], 0, .5, .02, .42, .0, 1.5, .012); g.box(P['yellow'], .03, .47, .008, .025, 1.2, 1.46, .006); g.text(P['black'], 'CHANGE', F['bold'], (.055, .006, 1.3), (1, 0, 0), (0, 0, 1), .105, .003, .003)
    g.box(P['black'], .08, .42, .01, .025, .86, 1.12, .006); g.pic(P['led'], (.11, .007, 1.08), (.39, .007, 1.08), (.39, .007, 1.02), (.11, .007, 1.02)); g.box(P['ledg'], .13, .25, .004, .012, .92, .935, .001); g.box(P['chrome'], .33, .345, .002, .012, .91, .97, .001)
    g.box(P['black'], .14, .36, .0, .03, .5, .64, .012); g.box(P['chrome'], .13, .37, -.03, .03, .485, .505, .004); g.cyl(P['chrome'], (.44, .025, .75), (.44, .008, .75), .011); g.pop()


def outdoor(g, M, w=.8, d=.29, h=.6, mount=None, m='acwhite', cover=.42):
    """An outdoor unit: fan behind its wire guard on the left, service panel on the right, the side with handle, valves and pipes. Front to -y."""
    g.push(M); hero = m != 'acwhite'; m = P[m]; guard = P['acguard'] if hero else P['acwhite']
    g.box(m, 0, w, .012, d, .0, h - .006, .014); g.box(m, -.004, w + .004, .0, d + .004, h - .024, h, .011); g.box(P['acdark'], .01, w - .01, .01, d - .01, -.018, .004, .004)
    cx, cz, r = w * (.30 if hero else .335), h * .5, min(w * (.27 if hero else .31), h * .44); ry = r if w > .6 else h * .43
    n = 40; el = lambda k, y: [(cx + r * k * math.cos(2 * math.pi * i / n), y, cz + ry * k * math.sin(2 * math.pi * i / n)) for i in range(n + 1)]
    g.sheet(P['black'], [el(0.01, .010), el(1, .010)], False); g.sheet(P['acdark'], [el(1.06, .006), el(1.0, .002), el(1.0, .012)])
    for i in range(3):
        a0 = i * 2 * math.pi / 3 + .3; g.sheet(P['steel'], [[(cx + r * q * math.cos(a0 + t), .009 - .004 * t, cz + ry * q * math.sin(a0 + t)) for t in (0, .25, .5, .75, 1.0)] for q in (.18, .5, .92)])
    for k in [.16 + .07 * i for i in range(13)]: g.tube(guard, el(k, -.006), .0026 if w < .6 else .003, 6, .001)
    for a_, b_ in (((cx - r * 1.1, cz - ry * 1.08), (cx - r * 1.1, cz + ry * 1.08)), ((cx + r * 1.1, cz - ry * 1.08), (cx + r * 1.1, cz + ry * 1.08)), ((cx - r * 1.1, cz - ry * 1.08), (cx + r * 1.1, cz - ry * 1.08)), ((cx - r * 1.1, cz + ry * 1.08), (cx + r * 1.1, cz + ry * 1.08))): g.bar(guard, (a_[0], -.002, a_[1]), (b_[0], -.002, b_[1]), .01, .01, .003)
    for i in range(16):
        a = 2 * math.pi * i / 16; g.bar(guard, (cx + r * .13 * math.cos(a), -.003, cz + ry * .13 * math.sin(a)), (cx + r * math.cos(a), -.003, cz + ry * math.sin(a)), .004, .004, .001)
    k_ = .3 if hero else .16; g.lathe(P['hubpk' if hero else 'white'], (cx, .0, cz), (0, -1, 0), [(r * k_, 0), (r * k_, .008), (r * k_ * .6, .013)], 20)
    a, b = w * (.63 if hero else .69), w * .965; g.box(m, a, b, .002, .02, .05 * h, .94 * h, .006)
    g.box(P['alu'], a + .02, b - .02, -.001, .004, .84 * h, .87 * h, .001); hero or g.pic(P['warnp'], (a + .025, .0, .25 * h), (a + .06, .0, .25 * h), (a + .06, .0, .19 * h), (a + .025, .0, .19 * h))
    # the side: service cover, grip, valves, lagged pipes
    s = w; g.box(m, s, s + .012, d * .24, d * .72, h * (.84 - cover), h * .84, .008); g.box(P['acdark'], s + .008, s + .014, d * .34, d * .62, h * .74, h * .79, .002); g.box(m, s + .008, s + .03, d * .38, d * .58, h * (.80 - cover), h * (.88 - cover), .008)
    g.box(P['acwhite'], s, s + .008, d * .52, d * .86, h * .04, h * .27, .004); pr, pe = (.006, .035) if w < .6 else (.010, .06)
    for z in (.1, .2):
        g.cyl(P['brass'], (s, d * .66, h * z), (s + .035, d * .66, h * z), .011, 10); g.cyl(P['brass'], (s + .02, d * .66, h * z), (s + .02, d * .56, h * z), .007, 8); g.tube(P['pvc'], [(s + pe * .5, d * .66, h * z), (s + pe, d * .7, h * z), (s + pe, d * 1.02, h * z + .02), (s + pe, d * 1.08, h * z - .02), (s + pe, d * 1.08, -.1 if w < .6 else -.2)], pr, 8, .03)
    for q in range(3):
        for t in (.1, .9): g.cyl(P['chrome'], (w * (.05 + .9 * (q == 1)), .012 if q < 2 else .004, h * t), (w * (.05 + .9 * (q == 1)), -.001, h * t), .004, 6)
    for i in range(16): g.box(P['acdark'], .05 + i * (w * .85 / 16), .05 + i * (w * .85 / 16) + .006, d - .002, d + .004, .06, h - .06, .001)
    if mount: mount()
    g.pop()


def window(g, M, w, h, lit='warm', mull=1, grille=False, curtain=True, t=.12, room=False):
    cm = P[('curtain', 'curt2', 'curt3')[R.randrange(3)]]; cf = R.choice((.11, .15, .19))
    """Aluminium sliding window seen from its outside at -y: frame, two leaves, sill, reveal, curtains and the lit room behind."""
    g.push(M); f = .035
    g.box(P['alu'], 0, w, -.02, t, 0, f, .004); g.box(P['alu'], 0, w, -.02, t, h - f, h, .004); g.box(P['alu'], 0, f, -.02, t, f, h - f, .004); g.box(P['alu'], w - f, w, -.02, t, f, h - f, .004)
    g.box(P['alu'], -.04, w + .04, -.07, .0, -.03, .0, .005); g.box(P['steel'], -.05, w + .05, -.09, .0, h + .01, h + .035, .005)
    n = mull + 1; lw = (w - 2 * f) / n
    for i in range(n):
        x0 = f + i * lw; y = .02 + .035 * (i % 2)
        for a, b in ((x0, x0 + .028), (x0 + lw - .028, x0 + lw)): g.box(P['alu'], a, b, y, y + .028, f, h - f, .003)
        for a, b in ((f, f + .035), (h - f - .03, h - f)): g.box(P['alu'], x0, x0 + lw, y, y + .028, a, b, .003)
        g.box(P['glass' if lit != 'frost' else 'frost'], x0 + .02, x0 + lw - .02, y + .012, y + .016, f + .02, h - f - .02, 0)
        if i % 2: g.box(P['black'], x0 + .004, x0 + .022, y - .008, y + .002, h * .48, h * .56, .002)
    if curtain:
        for s in (0, 1):
            cw = w * cf; x0 = .03 if s == 0 else w - .03 - cw; g.sheet(cm, [[(x0 + cw * k / 24, t - .012 + .014 * math.sin(k * 1.6), z) for k in range(25)] for z in (f, h * .5, h - f)])
        g.cyl(P['alu'], (.02, t - .01, h - f - .02), (w - .02, t - .01, h - f - .02), .008, 8)
    if grille:
        for i in range(int(w / .15) + 1): g.box(P['steel'], .0 + i * w / int(w / .15) - .005, i * w / int(w / .15) + .005, -.075, -.063, -.02, h + .02, .002)
        for z in (.08, h * .5, h - .08): g.box(P['steel'], -.02, w + .02, -.082, -.068, z - .008, z + .008, .002)
    g.pop()


def wall_with(g, m, o, ua, un, L, z0, z1, holes, t=.15, b=.004):
    """A wall along ua from o, thick t against un (outward), with rectangular holes (a0, a1, z0, z1); cut in slabs."""
    ua, un = Vector(ua), Vector(un); o = Vector(o)
    def slab(a0, a1, c0, c1):
        if a1 - a0 < .002 or c1 - c0 < .002: return
        p, q = o + ua * a0, o + ua * a1 - un * t; g.box(m, p.x, q.x, p.y, q.y, c0, c1, 0, rnd=.5)
    xs = sorted({0, L, *[v for h in holes for v in h[:2]]})
    for a0, a1 in zip(xs[:-1], xs[1:]):
        hs = sorted([h for h in holes if h[0] <= a0 + 1e-6 and h[1] >= a1 - 1e-6], key=lambda h: h[2]); c = z0
        for h in hs: slab(a0, a1, c, h[2]); c = h[3]
        slab(a0, a1, c, z1)


def boards(g, m, o, ua, un, L, z0, z1, holes, step=.122, th=.03, vert=False):
    """Lapped boards over a wall, cut round its holes, each board its own piece."""
    ua, un, o = Vector(ua), Vector(un), Vector(o); n = int(math.ceil((z1 - z0) / step))
    ang = math.degrees(math.atan2(th * .8, step))
    for i in range(n):
        a, b_ = z0 + i * step, min(z1, z0 + (i + 1) * step + .012); cuts = [(h[0], h[1]) for h in holes if h[2] < b_ - .01 and h[3] > a + .01]
        segs, c = [], 0
        for h0, h1 in sorted(cuts): segs.append((c, h0)); c = h1
        segs.append((c, L)); j = R.uniform(.8, 1.9)
        for s0, s1 in segs:
            x = s0
            while x < s1 - .02:
                e = min(s1, x + j) if s1 - x - j > .25 else s1; mid = o + ua * (x + e) / 2 + un * (th / 2 + .004); hh = b_ - a
                rx = ang if abs(un.y) > .5 else 0; ry = 0
                s = (e - x - .003, th, hh) if abs(ua.x) > .5 else (th, e - x - .003, hh)
                g.cb(P['siding2'] if R.random() < .06 else m, (mid.x, mid.y, (a + b_) / 2), s, rx=(ang * (1 if un.y < 0 else -1)) if abs(un.y) > .5 else 0, ry=(ang * (-1 if un.x < 0 else 1)) if abs(un.x) > .5 else 0, b=.004); n_ = mid + un * (th * .75); [g.cb(P['steel'], (*(n_ + ua * k)[:2], a + .035), (.012, .012, .012), b=.003) for k in (-(e - x) / 2 + .03, (e - x) / 2 - .03)]; x = e; j = 1.82


STAINS = []                                     # laid apart, so that the contact dirt does not take them for solids
def stain(g, M, w, h, m, x=0, y=-.004): STAINS.append((M.copy(), w, h, m, x, y))


def flat(g, x, y, z, w, h, m, rz=0): STAINS.append((T(x, y, z, rz) @ Matrix.Rotation(-math.pi / 2, 4, 'X'), w, h, m, -w / 2, 0))


def meterbox(g, M):
    g.push(M); g.box(P['pvc'], 0, .2, -.09, 0, 0, .3, .012); g.lathe(P['glass'], (.1, -.09, .19), (0, -1, 0), [(.075, 0), (.075, .03), (.05, .045)], 18); g.lathe(P['white'], (.1, -.088, .19), (0, -1, 0), [(.07, 0), (.07, .004)], 18); g.pic(P['meter'], (.06, -.095, .225), (.14, -.095, .225), (.14, -.095, .185), (.06, -.095, .185)); g.cyl(P['steel'], (.1, -.06, 0), (.1, -.06, -.12), .014); g.pop()


def bin_(g, x, y, z, m='blue'):
    g.lathe(P[m], (x, y, z), (0, 0, 1), [(.17, 0), (.19, .01), (.22, .5), (.235, .51), (.235, .54), (.22, .545)], 18); g.lathe(P[m], (x, y, z + .545), (0, 0, 1), [(.24, 0), (.24, .02), (.12, .06), (.05, .065)], 18); g.tube(P['steel'], [(x - .05, y, z + .6), (x - .05, y, z + .64), (x + .05, y, z + .64), (x + .05, y, z + .6)], .008, 8, .02)


def crate(g, x, y, z, m='yellow', rz=0, bottles=True):
    g.push(T(x, y, z, rz)); w, d, h = .42, .3, .28
    for a in (0, .1, .24): 
        g.box(P[m], -w / 2, w / 2, -d / 2, -d / 2 + .012, a, a + .045, .003); g.box(P[m], -w / 2, w / 2, d / 2 - .012, d / 2, a, a + .045, .003); g.box(P[m], -w / 2, -w / 2 + .012, -d / 2, d / 2, a, a + .045, .003); g.box(P[m], w / 2 - .012, w / 2, -d / 2, d / 2, a, a + .045, .003)
    for sx in (-1, 1):
        for sy in (-1, 1): g.box(P[m], sx * (w / 2 - .015) - .015, sx * (w / 2 - .015) + .015, sy * (d / 2 - .015) - .015, sy * (d / 2 - .015) + .015, 0, h, .004)
    g.box(P[m], -w / 2, w / 2, -d / 2, d / 2, 0, .012, .002)
    if bottles:
        for i in range(4):
            for j in range(3): g.lathe(P['green'], (-.15 + i * .1, -.09 + j * .09, .014), (0, 0, 1), [(.03, 0), (.032, .01), (.032, .15), (.012, .2), (.013, .24)], 10)
    g.pop()


def pot(g, x, y, z, s=1.0, kind=0):
    g.lathe(P['copper'], (x, y, z), (0, 0, 1), [(.09 * s, 0), (.12 * s, .2 * s), (.135 * s, .2 * s), (.135 * s, .23 * s), (.115 * s, .23 * s), (.11 * s, .2 * s)], 18); g.lathe(P['soil'], (x, y, z + .19 * s), (0, 0, 1), [(.11 * s, 0), (.05 * s, .015)], 12)
    r = random.Random(int(x * 100 + y * 31))
    for i in range(46):
        a, l = r.uniform(0, 6.28), r.uniform(.12, .34) * s; e = r.uniform(.5, 1.35); d = Vector((math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e))); p = Vector((x, y, z + .2 * s)); u = d.cross(Vector((0, 0, 1))).normalized() * .022 * s; q = p + d * l; t = p + d * l * 1.45 + Vector((0, 0, -.05 * s))
        g.add(P['leaf'], [p + d * l * .5, q + u, t, q - u, q + Vector((0, 0, .008))], [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)], smooth=True)


def nobori(g, x, y, z, pic, h=1.9, side=1):
    g.lathe(P['conc'], (x, y, z), (0, 0, 1), [(.16, 0), (.17, .02), (.16, .1), (.05, .13)], 16); g.cyl(P['pvc'], (x, y, z + .1), (x, y, z + h + .1), .012); g.cyl(P['pvc'], (x, y - .02, z + h), (x, y - .47, z + h), .008)
    n, m = 14, 10; k = len(g.f); g.sheet(P[pic], [[(x + .035 * math.sin(i * .5 + j * .45) * (1 - j / n * .6), y - .02 - .44 * i / m, z + h - (1 - j / n) * 1.45) for i in range(m + 1)] for j in range(n + 1)])
    for q in range(n * m): g.uv[k + q] = [((q % m + a) / m, (q // m + b) / n) for a, b in ((0, 0), (1, 0), (1, 1), (0, 1))]
    for j in range(5): g.tube(P['black'], [(x, y, z + h - .1 - j * .32), (x, y - .025, z + h - .1 - j * .32)], .006, 6)


def lamp(name, kind, loc, col, W, size=.3, rot=(0, 0, 0), sy=None, collection=None):
    l = bpy.data.lights.new('arc_' + name, kind); l.color = lin(col)[:3]; l.energy = W
    if kind == 'AREA': l.size = size; l.shape = 'RECTANGLE' if sy else 'SQUARE'; l.size_y = sy or size
    else: l.shadow_soft_size = size
    if name.startswith('scr'): l.specular_factor = 0
    o = bpy.data.objects.new('arc_' + name, l); o.location = loc; o.rotation_euler = [math.radians(a) for a in rot]; collection.objects.link(o); return o


# ------------------------------------------------------------------ the building
def facade(col):
    g = Geo('arcade_facade'); D0, D1 = 4.55, 6.76; X = FX
    wall_with(g, P['plaster'], (X, Y0, 0), (0, 1, 0), (-1, 0, 0), Y1 - Y0, .15, 3.22, [(D0 - Y0, D1 - Y0, .15, 2.53)], .045)
    # the far pier, splayed on its inside; the near one; the header
    g.prism(P['jambn'], (0, 0, .15), (1, 0, 0), (0, 1, 0), (0, 0, 1), [(X + .044, D1), (X + .052, D1), (5.02, 7.28), (5.02, Y1), (X + .044, Y1)], 3.07, .002)
    g.box(P['plaster'], X + .04, 4.9, Y0, D0, .15, 3.22, .006); g.box(P['steel'], X + .04, 4.88, D0, 7.1, 2.62, 3.22, .006)
    g.box(P['plasterE'], X - .006, X + .01, 7.14, Y1, .24, 2.6, .002)
    # fascia: a shallow raised band with mouldings, the shutter's box and its lintel
    g.box(P['plaster'], X - .03, X + .05, Y0 + .02, 7.3, 2.532, 2.592, .014)
    for y in (D0, D1 - .012): g.box(P['jambn'], X - .012, X + .046, y, y + .012, .19, 2.53, .003)
    # tiled piers, tile by tile
    def tiles(y0, y1, z0, z1):
        n = max(1, round((y1 - y0) / .098)); m = round((z1 - z0) / .098); a, h = (y1 - y0) / n, (z1 - z0) / m
        g.box(P['grout'], X - .012, X, y0, y1, z0, z1, 0)
        for i in range(n):
            for j in range(m):
                q = R.uniform(-.0006, .0006); g.box(P['tilewall'], X - .017 + q, X - .004, y0 + i * a + .0011, y0 + (i + 1) * a - .0011, z0 + j * h + .0011, z0 + (j + 1) * h - .0011, .001)
        g.box(P['steel'], X - .024, X, y0 - .008, y1 + .008, z1, z1 + .014, .003)
    tiles(D1 + .012, 7.14, .24, 2.55); tiles(Y0 + .02, D0 - .012, .24, 2.55)
    for a, b in ((D1 + .03, Y1 + .02), (Y0 - .02, D0 - .03)): g.box(P['sillm'], X - .028, X + .02, a, b, .15, .235, .006); g.box(P['steel'], X - .03, X, a, b, .235, .241, .002)
    # sill: slabs of dark granite with a worn nose, a steel track
    g.box(P['sillm'], X - .05, X + .10, D0 - .02, D1 + .02, .12, .174, .004); g.box(P['steel'], X + .0, X + .006, D0, D1, .172, .1775, .001)
    g.box(P['rimm'], X + .038, X + .046, D1 - .016, D1 - .010, SILL, 2.53, .001)
    # sliding glass leaf parked at the near end
    for y0, x in ((D0 + .02, X + .062), ):
        y1 = y0 + .82
        for a, b in ((y0, y0 + .05), (y1 - .05, y1)): g.box(P['stile'], x, x + .035, a, b, SILL + .006, 2.44, .005)
        for a, b in ((SILL + .006, SILL + .12), (2.38, 2.44)): g.box(P['stile'], x, x + .035, y0, y1, a, b, .005)
        g.box(P['rubber'], x + .010, x + .024, y0 + .048, y0 + .056, SILL + .12, 2.38, .001); g.box(P['rubber'], x + .010, x + .024, y1 - .056, y1 - .048, SILL + .12, 2.38, .001); g.box(P['glassl'], x + .014, x + .02, y0 + .05, y1 - .05, SILL + .12, 2.38, 0); g.tube(P['chrome'], [(x, y1 - .025, .95), (x - .04, y1 - .025, .95), (x - .04, y1 - .025, 1.35), (x, y1 - .025, 1.35)], .009, 8, .02)
    dots = Px(17, 7, '#000000').txt(1, 1, 'OPEN', '#ffffff').a[..., 0] > .5; yc, xd = D0 + .535, X + .17; g.box(P['black'], xd, xd + .07, yc - .215, yc + .215, 2.235, 2.43, .008); [g.box(P['steel'], xd - .006, xd + .004, yc - .222, yc + .222, z_, z_ + .014, .003) for z_ in (2.225, 2.426)]
    for v, u in np.argwhere(np.ones_like(dots)): g.ball(P['ledr' if dots[v, u] else 'acdark'], (xd - .002, yc + .192 - u * .024, 2.405 - v * .024), .0095, (.7, 1, 1), 8)
    for y_ in (yc - .16, yc + .16): g.cyl(P['steel'], (xd + .035, y_, 2.45), (xd + .035, y_, CEIL if CEIL < 3.3 else 3.2), .008, 8)
    g.tube(P['rubber'], [(xd + .06, yc + .18, 2.42), (xd + .09, yc + .2, 2.6), (xd + .05, yc + .18, CEIL)], .005, 8, .05)
    # downpipe with its straps, hopper, shoe and guard
    y, x = 7.27, X - .026; g.cyl(P['pipe'], (x, y, .16), (x, y, 3.13), .0105, 12, .001)
    for y_ in (5.32, 4.55): g.box(P['black'], X - .0015, X + .002, y_ - .003, y_ + .003, 2.6, 3.2, 0)
    for y_, z_, w_, h_, m_ in ((5.6, 3.16, .5, .5, 'drip0'), (4.9, 3.14, .7, .55, 'drip1'), (6.95, 3.12, .4, .42, 'drip0'), (5.9, 2.6, .5, .07, 'drip3'), (4.5, 2.52, .45, .9, 'drip1'), (6.72, .9, .3, .6, 'splash1'), (7.1, .9, .3, .62, 'splash2')): stain(g, T(X - (.0035 if z_ > 2.55 else .0185), y_, z_, -90), w_, h_, m_, 0, -.001)
    g.box(P['steel'], X - .03, X, 5.06, 5.16, 2.78, 2.9, .006); g.tube(P['steel'], [(X - .012, 5.11, 2.9), (X - .012, 5.11, 3.2)], .007, 8); g.tube(P['steel'], [(X - .012, 5.16, 2.84), (X - .012, 5.77, 2.84)], .007, 8)
    # the little camera on the wall, right of the pipe
    g.cyl(P['black'], (X, 7.172, 3.06), (X - .018, 7.172, 3.06), .026, 14); g.ball(P['lens'], (X - .026, 7.172, 3.052), .022, seg=14); g.ball(P['white'], (X - .046, 7.168, 3.06), .0025, seg=6)
    g.box(P['black'], X - .035, X - .012, 4.1, 4.4, 1.35, 1.75, .006); g.pic(P['pos14'], (X - .037, 4.385, 1.735), (X - .037, 4.115, 1.735), (X - .037, 4.115, 1.365), (X - .037, 4.385, 1.365))
    # the pier between this house and the next, and the slit behind it
    g.box(P['plasterD'], 4.48, 5.0, 7.6, 7.635, .15, 2.96, .008); g.box(P['plasterD'], 4.62, 5.0, 7.63, 7.8, .15, 2.96, .004); g.box(P['plasterD'], 4.465, 5.0, 7.585, 7.64, .15, .225, .008); g.box(P['steel'], 4.465, 5.0, 7.59, 7.64, 2.93, 2.97, .006)
    for z in (1.02, 1.9): g.box(P['black'], 4.482, 4.99, 7.5993, 7.603, z, z + .003, 0)
    for a, b in ((4.478, 4.502), (4.755, 4.775)): g.box(P['jambe'], a, b, 7.594, 7.606, .225, 2.93, .003); [g.cyl(P['steel'], ((a + b) / 2, 7.595, .4 + q * .36), ((a + b) / 2, 7.5915, .4 + q * .36), .0045, 8, .001) for q in range(7)]
    g.box(P['jambe'], 4.45, 5.0, 7.575, 7.65, 2.955, 2.985, .005); g.box(P['jambe'], 4.45, 5.0, 7.575, 7.585, 2.90, 2.96, .003); g.box(P['jambn'], 4.76, 5.0, Y1 - .01, 7.61, .15, 3.05, .003)
    for x, z, w, h, m in ((4.49, 2.92, .3, 1.0, 'drip0'), (4.62, 2.92, .3, 1.5, 'drip1')): stain(g, T(x, 7.6, z), w, h, m)
    # hanging blade sign at the near end, out of the picture: a lit column with the kana one under the other
    y = 4.2; g.box(P['signframe'], X - .62, X - .1, y - .075, y + .075, 1.95, 3.0, .012)
    for s in (-1, 1): g.box(P['navy'], X - .59, X - .13, y + s * .075 - .004, y + s * .075 + .004, 1.98, 2.97, .003)
    for k, ch in enumerate('遊技場'): 
        part('light_blade_kana', g).text(P['kana'], ch, F['jp'], (X - .49, y - .08, 2.67 - k * .31), (1, 0, 0), (0, 0, 1), .27, .008, .0015, width=.25); part('light_blade_kana', g).text(P['kana'], ch, F['jp'], (X - .23, y + .08, 2.67 - k * .31), (-1, 0, 0), (0, 0, 1), .27, .008, .0015, width=.25)
    for s in (-1, 1):
        for a, b in (((X - .6, 1.97), (X - .6, 2.98)), ((X - .12, 1.97), (X - .12, 2.98)), ((X - .6, 1.97), (X - .12, 1.97)), ((X - .6, 2.98), (X - .12, 2.98))): part('light_blade_frame', g).bar(P['npink'], (a[0], y + s * .083, a[1]), (b[0], y + s * .083, b[1]), .012, .012, .003)
    for z in (2.15, 2.8): g.bar(P['steel'], (X - .1, y, z), (X, y, z), .03)
    g.done(col)


def roof(col):
    g = Geo('arcade_roof'); y0, y1 = 3.84, 7.46; pitch = .275; xs = [4.2]                 # courses up the slope
    while xs[-1] < XU - .12: xs.append(xs[-1] + .157)
    n = 20; w = (y1 - y0) / n; wave = lambda t: .0165 * math.cos(2 * math.pi * (t - .32)) + .005 * math.cos(4 * math.pi * (t - .32))
    # deck, battens, rafters, soffit boards, barge boards
    q = [4.22 + i * (XU - 4.22) / 8 for i in range(9)]
    for a, b in zip(q[:-1], q[1:]): g.prism(P['wood'], (0, y0 + .03, 0), (1, 0, 0), (0, 0, 1), (0, 1, 0), [(a, roof_h(a) - .115), (b, roof_h(b) - .115), (b, roof_h(b) - .07), (a, roof_h(a) - .07)], y1 - y0 - .06, .001)
    for i in range(26): y = y0 + .035 + i * (y1 - y0 - .07) / 26; g.bar(P['soffit'], (4.25, y + .065, roof_h(4.25) - .119), (4.76, y + .065, roof_h(4.76) - .119), .126, .008, .002)
    for i in range(12): y = y0 + .1 + i * (y1 - y0 - .2) / 11; g.bar(P['wood'], (4.42, y, roof_h(4.42) - .134), (4.75, y, roof_h(4.75) - .134), .045, .032, .005)
    for y in (y0 + .015, y1 - .035):
        for a, b in zip(q[:-1], q[1:]): g.prism(P['jambn'], (0, y, 0), (1, 0, 0), (0, 0, 1), (0, 1, 0), [(a, roof_h(a) - .2), (b, roof_h(b) - .2), (b, roof_h(b) - .06), (a, roof_h(a) - .06)], .022, .003)
    g.box(P['kawara'], 4.205, 4.235, y0 + .02, y1 - .02, roof_h(4.2) - .112, roof_h(4.2) - .05, .004)
    # pantiles, one by one: a waved sheet with a thick lip, overlapping, each a hair out of true
    for r, x in enumerate(xs[:-1]):
        for c in range(n):
            y = y0 + c * w; j = R.uniform(-.0008, .0008); tw = R.uniform(-.001, .001); x1 = min(x + .187, XU + .02); rows = []; N = 10
            for (px, up) in ((x, -.016 if r else -.05), (x - .006, .008), (x, .018), (x + .09, .011), (x1, -.002)):
                rows.append([(px + tw * k / N, y + w * 1.06 * k / N, roof_h(max(px, 4.19)) - .03 + wave(k / N * 1.06) * (1 if r or up > -.07 else .55) + up + j) for k in range(N + 1)])
            g.sheet(P['kawara'], rows, True, [0, 1, 0, 0])
    for c in range(13):                                       # the eave's own row: fat rolls, a turned edge at each joint
        e = (y1 - y0) / 13; y = y0 + c * e; zc = roof_h(4.2) - .042; q_ = R.uniform(-.002, .002); g.cyl(P['kawara'], (4.205, y + .003, zc + q_), (4.205, y + e - .003, zc - q_), .049, 20, .012); g.cyl(P['kawara'], (4.205, y - .007, zc), (4.205, y + .009, zc), .0525, 20, .004)
    n = 13; w = (y1 - y0) / n
    # verge tiles down both rakes, the flashing where the roof meets the wall
    g.bar(P['kawara'], (4.2, y1 - .024, roof_h(4.2) + .006), (XU, y1 - .024, roof_h(XU) + .006), .085, .05, .022); g.bar(P['kawara'], (4.2, y1 + .015, roof_h(4.2) - .05), (XU, y1 + .015, roof_h(XU) - .05), .016, .11, .005)
    for y in (y0 - .012,):
        for x in xs[:-1]: x1 = min(x + .172, XU); g.bar(P['kawara'], (x, y + .036, roof_h(x) + .010), (x1 + .01, y + .036, roof_h(x1 + .01) + .009), .085, .05, .018); g.bar(P['kawara'], (x, y + (.0 if y < 5 else .075), roof_h(x) - .045), (x1, y + (.0 if y < 5 else .075), roof_h(x1) - .055), .016, .11, .005)
    zt = roof_h(XU); g.prism(P['metalroof'], (0, y0 + .02, 0), (1, 0, 0), (0, 0, 1), (0, 1, 0), [(XU - .16, roof_h(XU - .16) + .03), (XU + .0, zt + .05), (XU + .0, zt + .19), (XU - .012, zt + .19), (XU - .02, zt + .06), (XU - .16, roof_h(XU - .16) + .042)], y1 - y0 - .04, .002)
    g.prism(P['plaster2'], (0, Y1 - .1, 0), (1, 0, 0), (0, 0, 1), (0, 1, 0), [(4.63, 3.1), (XU + .02, 3.1), (XU + .02, roof_h(XU) - .1), (5.5, roof_h(5.5) - .1), (4.63, roof_h(4.63) - .1)], .098, .001)
    fl = Geo('arcade_solo_flash'); fl.box(P['metalroof'], 4.86, XU, Y1 - .004, Y1 + .1, 3.42, 3.5, .004); fl.box(P['wood'], 4.9, XU, Y1 - .002, Y1 + .012, 3.5, 3.56, .003); fl.done(col); g.box(P['metalroof'], XU, XB, Y1 + .001, Y1 + .1, 3.38, 3.52, .004)
    # snow guards, half-round gutter with its joints, brackets and end caps
    gx, gz, gr = 4.178, 3.07, .038; arc = [math.pi + math.pi * i / 12 for i in range(13)]
    for y in [y0 + .25 + i * .52 for i in range(7)]: g.bar(P['gutter'], (gx - gr, y, gz + .003), (4.215, y, gz + .003), .014, .004, .001)
    for a, b in zip([y0 + .02 + i * 1.21 for i in range(3)], [y0 + .02 + (i + 1) * 1.21 for i in range(3)]):
        o = [(gx + gr * math.cos(t), gz + gr * math.sin(t)) for t in arc]; inn = [(gx + (gr - .005) * math.cos(t), gz + (gr - .005) * math.sin(t)) for t in arc[::-1]]
        rr = R.random(); g.sheet(P['gutter'], [[(p[0], yy, p[1]) for p in o + inn + o[:1]] for yy in (a, min(b, 7.43))], True, rnd=rr)
    for k in range(8):                                        # its straps, and a collar at each joint
        for yy, wd, o_ in ((y0 + .25 + k * .47, .016, .004),) + (((y0 + .02 + k * 1.21, .05, .0035),) if k in (1, 2) else ()):
            g.sheet(P['jambe'] if wd < .02 else P['gutter'], [[(gx + (gr + o_) * math.cos(t), y_, gz + (gr + o_) * math.sin(t)) for t in arc] for y_ in (yy, yy + wd)]); [g.sheet(P['jambe'], [[(gx + q_ * math.cos(t), y_, gz + q_ * math.sin(t)) for t in arc] for q_ in (gr, gr + o_)]) for y_ in (yy, yy + wd)]
    for x in (gx - gr, gx + gr): g.cyl(P['gutter'], (x, y0 + .02, gz), (x, 7.43, gz), .0065, 8)
    for y in (y0 + .02, 7.43): g.lathe(P['gutter'], (gx, y, gz), (0, 1, 0), [(gr, -.004), (gr, .004)], 24)
    g.done(col)
    # the big outdoor unit on its iron stand
    g = Geo('arcade_ac'); a, b, c, d, z = 5.0, 5.25, 6.81, 7.27, 3.765; S_ = P['stand']
    outdoor(g, T(a, d, z, -90), .46, .25, .622, m='achero', cover=.315)
    for x in (a + .02, b - .02):
        for y in (c + .02, d - .02): g.box(S_, x - .014, x + .014, y - .014, y + .014, roof_h(x) - .045, z - .02, .003); g.box(S_, x - .035, x + .035, y - .03, y + .03, roof_h(x) - .02, roof_h(x) - .008, .003)
        g.box(S_, x - .016, x + .016, c - .03, d + .03, z - .045, z - .018, .004)
    for y in (c + .02, d - .02): g.box(S_, a - .03, b + .05, y - .016, y + .016, z - .045, z - .02, .004)
    g.bar(S_, (a + .02, d - .02, z - .05), (a + .02, c + .1, roof_h(a) + .02), .012, .014)
    g.tube(P['pvc'], [(5.32, 6.74, 3.75), (5.4, 6.74, 3.72), (5.6, 6.72, roof_h(5.6) + .05), (XU - .05, 6.72, roof_h(XU) + .06), (XU - .04, 6.72, 4.9), (XU + .05, 6.72, 4.95)], .024, 10, .08)
    g.done(col)


GLYPH = {'G': [(.22, 1), (.95, 1), (.95, .72), (.42, .72), (.32, .62), (.32, .38), (.42, .27), (.66, .27), (.66, .4), (.5, .4), (.5, .6), (1, .6), (1, 0), (.2, 0), (0, .18), (0, .8)],
         'A': [(0, 0), (.27, 1), (.75, 1), (1.02, 0), (.7, 0), (.65, .2), (.37, .2), (.32, 0)],
         'M': [(0, 0), (0, 1), (.32, 1), (.5, .55), (.68, 1), (1, 1), (1, 0), (.72, 0), (.72, .48), (.58, .16), (.42, .16), (.28, .48), (.28, 0)],
         'E': [(0, 0), (0, 1), (.92, 1), (.92, .74), (.32, .74), (.32, .63), (.85, .63), (.85, .38), (.32, .38), (.32, .26), (.92, .26), (.92, 0)]}


def rounded(pl, rad, n=4):
    out = []
    for i, p in enumerate(pl):
        p = Vector(p); a, b = Vector(pl[i - 1]) - p, Vector(pl[(i + 1) % len(pl)]) - p; k = min(rad, a.length * .45, b.length * .45); s_, e = p + a.normalized() * k, p + b.normalized() * k
        out += [tuple(s_.lerp(p, t).lerp(p.lerp(e, t), t)) for t in [j / n for j in range(n + 1)]]
    return out


def sign(col):
    g = Geo('arcade_sign'); W, Hh = 1.146, .336; g.push(Matrix.Translation((FX - .028, 6.922, 2.634)) @ Matrix(((0, 1, 0, 0), (-1, 0, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1))))      # u along the street toward us, -y out of the wall, v up
    d = .078; fu, fv = .074, .052                       # the brown border, wider at the ends, as painted
    g.box(P['signframe'], .004, W - .004, -d + .006, -.004, .004, Hh - .004, .006)
    for q in (0, W - .012): g.box(P['alu'], q, q + .012, -d - .004, 0, 0, Hh, .003)
    for q in (0, Hh - .012): g.box(P['alu'], .012, W - .012, -d - .0035, 0, q, q + .012, .003)
    for u_ in (.012, W - .018): g.box(P['black'], u_, u_ + .006, -d + .0, -d + .012, .012, Hh - .012, 0)
    g.box(P['navy'], fu, W - .058, -d - .001, -d + .02, fv, Hh - fv, .003); y = -d - .002
    # two dozen small white bulbs, eight above, eight below, four at each end, each in a dark cup
    pts = [(.03 + k * (W - .06) / 8, Hh - .030) for k in range(9)] + [(W - .032, Hh - .030 - k * (Hh - .06) / 4) for k in range(1, 4)] + [(W - .03 - k * (W - .06) / 8, .030) for k in range(9)] + [(.032, .030 + k * (Hh - .06) / 4) for k in range(1, 4)]
    for k, (u, v) in enumerate(pts): g.lathe(P['black'], (u, -d + .007, v), (0, -1, 0), [(.0085, 0), (.0085, .002), (.0055, .004)], 12); part('light_game_bulbs_' + 'abc'[k % 3], g).ball(P['bulb'], (u, -d + .001, v), .0062, seg=10)
    # the claw on its pink panel: slim, symmetrical, outlined in violet, a large ball in the middle
    u0, u1, v0, v1 = fu + .008, .306, fv + .004, Hh - fv - .004; part('light_game_claw', g).box(P['pinkpanel'], u0, u1, y - .006, y + .004, v0, v1, .002); lk = P['kana']
    for a_, b_, c_, d_ in ((u0, u1, v0, v0 + .003), (u0, u1, v1 - .003, v1), (u0, u0 + .003, v0, v1), (u1 - .003, u1, v0, v1)): g.box(lk, a_, b_, y - .007, y, c_, d_, 0)
    cu = (u0 + u1) / 2; yc = y - .009
    for m_, e_, z_ in ((P['clawline'], .0028, 0), (P['claw'], 0, .003)):
        g.cyl(m_, (cu, yc - z_, .24), (cu, yc - z_, v1 - .004), .0065 + e_, 10, .001); g.box(m_, cu - .021 - e_, cu + .021 + e_, yc - z_ - .003, yc - z_ + .003, .205 - e_, .232 + e_, .002); g.box(m_, cu - .012 - e_, cu + .012 + e_, yc - z_ - .003, yc - z_ + .003, .228, .248 + e_, .002)
        for s_ in (-1, 1):
            g.tube(m_, [(cu + s_ * .016, yc - z_, .212), (cu + s_ * .058, yc - z_, .186), (cu + s_ * .074, yc - z_, .128), (cu + s_ * .046, yc - z_, .076)], .0062 + e_, 8, .012); g.cyl(m_, (cu + s_ * .058, yc - z_ + .002, .186), (cu + s_ * .058, yc - z_ - .003, .186), .0095 + e_, 12, .001); g.cyl(m_, (cu + s_ * .074, yc - z_ + .002, .128), (cu + s_ * .074, yc - z_ - .003, .128), .008 + e_, 12, .001)
        g.tube(m_, [(cu, yc - .005 - z_, .205), (cu, yc - .006 - z_, .17), (cu, yc - .018 - z_, .142)], .0062 + e_, 8, .01)
    for k in range(3): g.box(P['clawline'], cu - .019, cu + .019, yc - .0075, yc - .006, .209 + k * .008, .2115 + k * .008, 0)
    hs_ = lambda lo, hi, k, o: [[(cu + k * math.cos(e) * math.cos(t), y - .010 - o - k * .32 * math.cos(e) * math.sin(t), .112 + k * math.sin(e)) for t in [math.pi * u / 24 for u in range(25)]] for e in [lo + (hi - lo) * v / 10 for v in range(11)]]
    g.sheet(P['clawline'], hs_(-math.pi / 2, math.pi / 2, .0475, -.004)); g.sheet(P['ballw'], hs_(-.12, math.pi / 2, .044, 0)); g.sheet(P['ballo'], hs_(-math.pi / 2, -.12, .044, 0))
    # GAME: rounded letters, gold under white, a thin orange edge, violet all round
    x, w, gap, b0, h = .338, .160, .0235, .1285, .1465
    for ch in 'GAME':
        sh = .16; pl = rounded([(x + a * w + b * h * sh, b0 + b * h) for a, b in GLYPH[ch]], .0125); ox = lambda k: [(p[0] + k, p[1] - k) for p in pl]
        for a_, b_ in ((.0062, -.0062), (.004, -.004), (-.0022, .0018), (.0026, .0018), (-.0022, -.0022)): g.prism(P['orange'], (0, y - .0006, 0), (1, 0, 0), (0, 0, 1), (0, -1, 0), [(p[0] + a_, p[1] + b_) for p in pl], .0026, .0002)
        q = part('light_game_letters', g); i0 = len(q.f); q.prism(P['gameY'], (0, y - .0040, 0), (1, 0, 0), (0, 0, 1), (0, -1, 0), pl, .004, .0012)
        for k in range(i0, len(q.f)): q.uv[k] = [(.5, min(.985, max(.015, (q.v[i][2] - 2.634 - b0) / h))) for i in q.f[k]]
        if ch == 'A': g.prism(P['orange'], (0, y - .0078, 0), (1, 0, 0), (0, 0, 1), (0, -1, 0), rounded([(x + a * w + b * h * sh, b0 + b * h) for a, b in ((.42, .37), (.61, .37), (.515, .72))], .004), .0008, .0002)
        x += w + gap
    # cyan band, thin kana, three small discs
    part('light_game_band', g).box(P['cyanpanel'], .322, W - .066, y - .005, y + .004, fv + .002, .112, .002); g.text(P['kana'], 'ゲームセンター', F['jp'], (.35, y - .006, .0655), (1, 0, 0), (0, 0, 1), .051, .001, .0002, width=.405)
    for k in range(3):
        c = .872 + k * .078; z0 = .083; g.lathe(P['navy'], (c, y - .005, z0), (0, -1, 0), [(.0255, 0), (.0255, .0015), (.0245, .002)], 24); o = y - .0075; K = P['kana']
        if k == 0: g.box(K, c - .012, c + .012, o - .001, o, z0 - .014, z0 - .007, .0005); g.box(K, c - .002, c + .002, o - .001, o, z0 - .007, z0 + .006, 0); g.ball(K, (c, o, z0 + .010), .0062, (1, .25, 1), 10)
        elif k == 1: g.lathe(K, (c, o, z0), (0, -1, 0), [(.015, 0), (.015, .001)], 20); g.lathe(P['navy'], (c, o - .001, z0), (0, -1, 0), [(.0095, 0), (.0095, .0006)], 16); g.lathe(K, (c, o - .0016, z0), (0, -1, 0), [(.0045, 0), (.0045, .0006)], 12)
        else: g.box(K, c - .010, c + .010, o - .001, o, z0 - .016, z0 + .016, .0005); g.box(P['navy'], c - .0065, c + .0065, o - .0016, o - .0008, z0, z0 + .011, 0); g.box(P['navy'], c - .0035, c + .0035, o - .0016, o - .0008, z0 - .016, z0 - .006, 0)
    g.pop()
    g.done(col)


def room(col):
    g = Geo('arcade_room'); xw, yb = 10.0, 11.15; wl = P['roomwall']
    # shell: back, right, near, wing left, the turn behind the far pier
    g.box(wl, WX - .07, WX, WY, 11.28, .1, CEIL + .05, 0, rnd=.5)
    wall_with(g, wl, (WX, yb, 0), (1, 0, 0), (0, -1, 0), 10.08 - WX, .1, CEIL + .05, [(a - WX, b - WX, c, d) for a, b, c, d in HF], .13)
    wall_with(g, wl, (xw, 4.12, 0), (0, 1, 0), (-1, 0, 0), yb - 4.12, .1, CEIL + .05, [(a - 4.12, b - 4.12, c if c > 1 else .1, d) for a, b, c, d in HB], .08)
    wall_with(g, wl, (4.66, 4.2, 0), (1, 0, 0), (0, 1, 0), xw - 4.66, .1, CEIL + .05, [(a - 4.66, b - 4.66, c, d) for a, b, c, d in HN], .08)
    for a, b, c, d in HN: g.box(P['trimw'], a - .05, b + .05, 4.19, 4.235, c - .03, c, .005); [g.box(P['trimw'], *v, .004) for v in ((a - .045, a, 4.198, 4.214, c, d + .045), (b, b + .045, 4.198, 4.214, c, d + .045), (a, b, 4.198, 4.214, d, d + .045))]
    for a, b, c, d in HB[:3]: g.box(P['trimw'], xw - .035, xw + .01, a - .05, b + .05, c - .03, c, .005); [g.box(P['trimw'], *v, .004) for v in ((xw - .014, xw + .002, a - .045, a, c, d + .045), (xw - .014, xw + .002, b, b + .045, c, d + .045), (xw - .014, xw + .002, a, b, d, d + .045))]
    for a, b, c, d in HF: g.box(P['trimw'], a - .05, b + .05, yb - .035, yb + .01, c - .03, c, .005); [g.box(P['trimw'], *v, .004) for v in ((a - .045, a, yb - .014, yb + .002, c, d + .045), (b, b + .045, yb - .014, yb + .002, c, d + .045), (a, b, yb - .014, yb + .002, d, d + .045))]
    g.prism(wl, (0, 0, .1), (1, 0, 0), (0, 1, 0), (0, 0, 1), [(4.99, 7.33), (WX, WY), (WX, WY + .1), (WX - .07, WY + .1), (4.92, 7.42)], CEIL - .05, 0)
    # wainscot: boards with a rail
    def wains(x0, x1, y0, y1, nx, ny, h=.95):
        L = math.hypot(x1 - x0, y1 - y0); n = int(L / .16)
        for i in range(n):
            a, b = i / n, (i + 1) / n - .004 / L; p, q = (x0 + (x1 - x0) * a, y0 + (y1 - y0) * a), (x0 + (x1 - x0) * b, y0 + (y1 - y0) * b)
            g.box(P['wainscot'], min(p[0], q[0], p[0] + nx * .014), max(p[0], q[0], p[0] + nx * .014), min(p[1], q[1], p[1] + ny * .014), max(p[1], q[1], p[1] + ny * .014), FL + .1, h, .003)
        for z0, z1, t in ((h, h + .035, .028), (FL, FL + .1, .02)): g.box(P['cabin'], min(x0, x1, x0 + nx * t), max(x0, x1, x0 + nx * t), min(y0, y1, y0 + ny * t), max(y0, y1, y0 + ny * t), z0, z1, .004)
    wains(WX, xw, yb, yb, 0, -1); wains(xw, xw, 4.2, 4.98, -1, 0); wains(xw, xw, 5.92, yb, -1, 0); wains(4.9, xw, 4.2, 4.2, 0, 1); wains(WX, WX, WY, yb, 1, 0)
    un = Vector((WY - 7.33, -(WX - 4.99), 0)).normalized(); ua = Vector((WX - 4.99, WY - 7.33, 0)); L = ua.length; ua.normalize(); W0 = Vector((4.99, 7.33, 0)); n = 13
    for i in range(n): g.prism(P['wainscot'], W0 + ua * (L * i / n), ua, (0, 0, 1), un, [(0, FL + .1), (L / n - .004, FL + .1), (L / n - .004, .95), (0, .95)], .012, .002)
    for z0_, z1_, t_ in ((.95, .985, .024), (FL, FL + .1, .018)): g.prism(P['cabin'], W0, ua, (0, 0, 1), un, [(0, z0_), (L, z0_), (L, z1_), (0, z1_)], t_, .003)
    def on(u, v, z, o=.006): return W0 + ua * u + Vector((0, 0, z)) + un * o
    g.box(P['sillm'], xw - .035, xw + .1, 4.99, 5.91, FL - .02, .315, .006); g.box(P['steel'], xw - .04, xw + .1, 4.99, 5.91, .312, .32, .002); [g.box(P['trimw'], xw - .016, xw + .004, a, b, c, d, .004) for a, b, c, d in ((4.95, 5.0, .315, 2.3), (5.9, 5.95, .315, 2.3), (4.95, 5.95, 2.25, 2.3))]          # the back door's step and its frame
    # floor and ceiling, laid piece by piece
    s = .5; i0 = int(4.7 / s)
    for i in range(i0, int(xw / s) + 1):
        for j in range(8, int(yb / s) + 1):
            x0, x1, y0, y1 = max(4.7, i * s), min(xw, (i + 1) * s), max(4.2, j * s), min(yb, (j + 1) * s)
            if x1 - x0 < .02 or y1 - y0 < .02 or (y0 >= 7.3 and x1 <= 5.05): continue
            lx = lambda y: 4.6 if y < 7.33 else 4.99 + (WX - 4.99) * min(1, max(0, (y - 7.33) / (WY - 7.33))) - .09
            if x1 < lx(y0): continue
            if y1 > 7.33 and x0 < lx(y1):                       # cut along the partition
                pl = [(max(x0, lx(y0)), y0), (x1, y0), (x1, y1), (max(x0, lx(y1)), y1)] if x1 > lx(y1) + .01 else [(max(x0, lx(y0)), y0), (x1, y0), (x1, y0 + (x1 - lx(y0)) / max(.01, lx(y1) - lx(y0)) * (y1 - y0))]
                g.prism(P['floor' if (i + j) % 2 else 'floor2'], (0, 0, FL - .04), (1, 0, 0), (0, 1, 0), (0, 0, 1), pl, .04, .001); continue
            g.box(P['floor' if (i + j) % 2 else 'floor2'], x0 + .0008, x1 - .0008, y0 + .0008, y1 - .0008, FL - .04, FL, .001)
    for i in range(6):
        for j in range(8):
            if 4.66 + (i + 1) * .9 < 4.99 + (WX - 4.99) * min(1, max(0, (4.15 + j * .89 - 7.33) / (WY - 7.33))): continue
            g.box(P['ceil'], max(4.66 + i * .9 + .004, 4.9 + (WX - 4.95) * min(1, max(0, (4.15 + j * .89 - 7.33) / (WY - 7.33)))) if j > 2 else 4.66 + i * .9 + .004, 4.66 + (i + 1) * .9 - .004, 4.15 + j * .89 + .004, 4.15 + (j + 1) * .89 - .004, CEIL, CEIL + .04, .006)
    # the round duct along the back, its joints, hangers and grilles; the branch over the row by the wall
    g.tube(P['duct'], [(WX + .03, 10.02, 2.938), (9.6, 10.02, 2.938), (9.6, 4.6, 2.938)], .078, 24, .2)
    for x in [6.69 + .62 * i for i in range(5)]: g.cyl(P['duct'], (x, 10.02, 2.938), (x + .025, 10.02, 2.938), .084, 24); g.bar(P['steel'], (x + .012, 10.02, 3.0), (x + .012, 10.02, CEIL), .008)
    for y in [4.9 + .7 * i for i in range(7)]: g.cyl(P['duct'], (9.6, y, 2.938), (9.6, y + .025, 2.938), .084, 24); g.bar(P['steel'], (9.6, y, 3.0), (9.6, y, CEIL), .008); g.box(P['black'], 9.515, 9.55, y + .22, y + .48, 2.88, 2.93, .003)
    for y in (7.4, 8.9): g.tube(P['duct'], [(5.1, y, CEIL - .03), (9.95, y, CEIL - .03)], .014, 8); [g.lathe(P['chrome'], (x, y, CEIL - .1), (0, 0, 1), [(.02, 0), (.006, .01), (.006, .06)], 8) for x in (6.2, 8.4)]
    for x, y in ((6.6, 9.4), (8.6, 8.2), (6.4, 7.9)): g.box(P['black'], x - .3, x + .3, y - .3, y + .3, CEIL - .012, CEIL + .01, .004); [g.box(P['duct'], x - .27, x + .27, y - .26 + k * .065, y - .23 + k * .065, CEIL - .018, CEIL - .008, .002) for k in range(8)]
    # neon tubes on their clips: the magenta one of the painting, then violet and cyan ones round the room
    def neon(m, p, q, r=.017, name='light_neon_back'):
        part(name, g).cyl(P[m], p, q, r, 12, .006); p, q = Vector(p), Vector(q); dd = (q - p).normalized()
        for e, sgn in ((p, -1), (q, 1)): g.cyl(P['duct' if m == 'npinkb' else 'black'], e + dd * sgn * .05, e - dd * sgn * .01, r * 1.35, 12)
        for t in (.2, .8): c = p.lerp(q, t); g.box(P['chrome'], c.x - .012, c.x + .012, c.y - .012, c.y + .012, c.z + r * .5, c.z + r * 2 + .03, .003)
    neon('npinkb', (7.70, 10.75, 2.935), (9.85, 11.02, 2.85), .0145, 'light_neon_painted'); neon('nviolet', (6.35, 11.05, 3.1), (7.4, 11.05, 3.1)); neon('nviolet', (9.92, 5.0, 2.77), (9.92, 10.4, 2.77), .017, 'light_neon_wall_violet'); neon('npink', (9.92, 5.0, 2.69), (9.92, 10.4, 2.69), .012, 'light_neon_wall_pink')
    for k, (x, c) in enumerate(((5.6, 'npink'), (6.7, 'nviolet'), (7.8, 'ncyan'), (8.8, 'nviolet'))): g.box(P['black'], x - .045, x + .045, 4.55, 7.05, CEIL - .06, CEIL, .008); neon(c, (x, 4.65, CEIL - .09), (x, 6.95, CEIL - .09), .017, 'light_neon_ceiling_%d' % (k + 1))
    # posters on the far wall, where the painting has them, in frames
    def frame(m, x0, x1, z0, z1, neonm=None, y=yb):
        g.box(P['black'], x0, x1, y - .02, y, z0, z1, .003); g.pic(P[m], (x0 + .008, y - .022, z1 - .008), (x1 - .008, y - .022, z1 - .008), (x1 - .008, y - .022, z0 + .008), (x0 + .008, y - .022, z0 + .008))
        for a, b in (((x0, z0), (x0, z1)), ((x1, z0), (x1, z1)), ((x0, z0), (x1, z0)), ((x0, z1), (x1, z1))): g.bar(P[neonm or 'trimpk'], (a[0], y - .024, a[1]), (b[0], y - .024, b[1]), .008, .01, .002)
    frame('pos0', 7.64, 7.83, 2.552, 2.838, 'npink'); frame('pos1', 7.64, 7.823, 2.117, 2.43, 'trimdk'); frame('pos2', 8.185, 8.402, 1.775, 2.40, 'framel'); frame('pos11', 6.45, 6.87, 2.22, 2.78)
    # conduit down to the fuse box
    g.tube(P['duct2'], [(7.912, yb - .025, CEIL), (7.912, yb - .025, 2.14)], .012, 8)
    for z in (2.95, 2.4, 2.15): g.cyl(P['duct2'], (7.912, yb - .025, z), (7.912, yb - .025, z + .03), .019, 10)
    g.box(P['fibox'], 7.804, 7.945, yb - .09, yb, 1.771, 2.127, .006); g.box(P['black'], 7.804, 7.945, yb - .096, yb - .08, 2.025, 2.125, .003); named_quad('screen_fuse', g, P['fuse'], (7.807, yb - .098, 2.122), (7.942, yb - .098, 2.122), (7.942, yb - .098, 2.03), (7.807, yb - .098, 2.03))
    g.pic(P['warnp'], (7.862, yb - .092, 1.99), (7.905, yb - .092, 1.99), (7.905, yb - .092, 1.935), (7.862, yb - .092, 1.935)); g.box(P['black'], 7.915, 7.93, yb - .1, yb - .085, 1.85, 1.9, .002); g.cyl(P['chrome'], (7.845, yb - .092, 1.8), (7.845, yb - .092, 1.98), .004, 6); g.tube(P['duct2'], [(7.912, yb - .03, 1.76), (7.912, yb - .03, 1.5)], .01, 8)
    # the way out, clock, speakers, ceiling camera, extinguisher
    g.box(P['white'], 9.27, 9.53, yb - .05, yb, 2.62, 2.75, .006); g.box(P['ledg'], 9.285, 9.515, yb - .054, yb - .04, 2.635, 2.735, .002)
    for x, y in ((6.36, 10.95), (9.75, 10.9), (9.75, 4.45)): g.cb(P['black'], (x, y, 2.75), (.2, .18, .3), rz=20, b=.012); g.cyl(P['steel'], (x - .02, y - .085, 2.71), (x - .025, y - .105, 2.7), .07, 16)
    g.cyl(P['red'], (9.86, 6.02, FL + .02), (9.86, 6.02, .62), .07, 16, .02); g.cyl(P['black'], (9.86, 6.02, .62), (9.86, 6.02, .69), .02, 10); g.tube(P['black'], [(9.86, 6.02, .67), (9.84, 6.1, .66), (9.84, 6.11, .3)], .009, 8)
    # posters on the right and near walls
    for k, y in enumerate((8.92, 9.4)): m = 'pos%d' % ((7, 4)[k]); g.box(P['black'], xw - .02, xw, y, y + .46, 1.95, 2.42, .003); g.pic(P[m], (xw - .022, y + .45, 2.41), (xw - .022, y + .01, 2.41), (xw - .022, y + .01, 1.96), (xw - .022, y + .45, 1.96))
    for k, x in enumerate((5.95,)): g.box(P['black'], x, x + .5, 4.2, 4.22, 1.55, 2.2, .003); g.pic(P[('pos6', 'pos13')[k]], (x + .49, 4.222, 2.19), (x + .01, 4.222, 2.19), (x + .01, 4.222, 1.56), (x + .49, 4.222, 1.56))
    # the partition by the way in: switch and its conduit, notices, three posters, a shelf of leaflets, a handrail
    g.tube(P['duct'], [on(.22, 0, CEIL, .012), on(.22, 0, 1.4, .012)], .009, 8); g.prism(P['white'], on(.17, 0, 1.25, 0), ua, (0, 0, 1), un, [(0, 0), (.1, 0), (.1, .15), (0, .15)], .02, .004); g.prism(P['black'], on(.195, 0, 1.285, .019), ua, (0, 0, 1), un, [(0, 0), (.05, 0), (.05, .08), (0, .08)], .004, .001)
    for u_, z_, h_, m_ in ((.42, 1.62, .62, 'pos15'), (.98, 1.5, .78, 'pos16'), (1.64, 1.66, .6, 'pos17')): wd = h_ * .75; g.prism(P['black'], on(u_ - .012, 0, z_ - .012, 0), ua, (0, 0, 1), un, [(0, 0), (wd + .024, 0), (wd + .024, h_ + .024), (0, h_ + .024)], .012, .002); g.pic(P[m_], on(u_, 0, z_ + h_, .0135), on(u_ + wd, 0, z_ + h_, .0135), on(u_ + wd, 0, z_, .0135), on(u_, 0, z_, .0135))
    for u_, z_ in ((.44, 1.25), (1.7, 1.3), (1.9, 1.26)): g.prism(P['paper'], on(u_, 0, z_, 0), ua, (0, 0, 1), un, [(0, 0), (.15, .004), (.147, .21), (.002, .206)], .002, 0); [g.prism(P['black'], on(u_ + .02, 0, z_ + .03 + k * .028, .002), ua, (0, 0, 1), un, [(0, 0), (.11 - .02 * (k % 3), 0), (.11 - .02 * (k % 3), .007), (0, .007)], .0006, 0) for k in range(6)]; g.prism(P['yellow'], on(u_ + .055, 0, z_ + .195, .001), ua, (0, 0, 1), un, [(0, 0), (.035, 0), (.035, .02), (0, .02)], .002, 0)
    bin_(g, 9.78, 10.3, FL, 'steel'); g.lathe(P['black'], (6.35, 5.35, FL), (0, 0, 1), [(.14, 0), (.14, .03), (.125, .035), (.125, .52)], 28); g.lathe(P['chrome'], (6.35, 5.35, FL), (0, 0, 1), [(.128, .5), (.14, .52), (.145, .56), (.13, .565), (.125, .545)], 28); g.lathe(P['paper'], (6.35, 5.35, FL), (0, 0, 1), [(.126, .546), (.06, .553), (0, .551)], 24); [(g.cyl(P['white'], (6.35 + .07 * math.cos(a_), 5.35 + .07 * math.sin(a_), FL + .545), (6.35 + .078 * math.cos(a_ + .3), 5.35 + .078 * math.sin(a_ + .3), FL + .59), .0045, 8), g.cyl(P['orange'], (6.35 + .078 * math.cos(a_ + .3), 5.35 + .078 * math.sin(a_ + .3), FL + .59), (6.35 + .081 * math.cos(a_ + .38), 5.35 + .081 * math.sin(a_ + .38), FL + .605), .0046, 8)) for a_ in (.2, 1.7, 2.6, 4.1, 5.3)]; g.box(P['black'], 6.222, 6.228, 5.3, 5.4, FL + .25, FL + .36, .002)
    for y in (6.35, 7.13): (g.box(P['rubber'], 5.98, 6.6, y - .33, y + .33, FL, FL + .008, .004), [g.box(P['rubber'], 6.01 + k * .0365, 6.026 + k * .0365, y - .30, y + .30, FL + .006, FL + .014, .003) for k in range(16)], [g.box(P['black'], a_, b_, c_, d_, FL, FL + .016, .005) for a_, b_, c_, d_ in ((5.975, 5.995, y - .335, y + .335), (6.585, 6.605, y - .335, y + .335), (5.98, 6.6, y - .335, y - .315), (5.98, 6.6, y + .315, y + .335))])
    for a_, b_, z_ in ((5.02, 5.27, 1.45), (5.05, 5.27, 1.85)): g.box(P['paper'], a_, b_, 4.2, 4.204, z_, z_ + .3, .001); [g.box(P['black'], a_ + .03, b_ - .03 - .02 * (k % 3), 4.2, 4.2055, z_ + .05 + k * .035, z_ + .058 + k * .035, 0) for k in range(6)]; g.box(P['yellow'], (a_ + b_) / 2 - .03, (a_ + b_) / 2 + .03, 4.2, 4.207, z_ + .285, z_ + .31, 0)
    for x in (5.1, 6.9): g.box(P['white'], x, x + .08, 4.214, 4.226, .4, .52, .004)
    g.done(col)

    g = Geo('arcade_cabinets')
    for i in range(7):                       # the painted row: seven slim uprights side by side
        slimcab(g, T(7.573 + i * .3565, 10.5, FL), scr=i % 2, mar=i % 2, art=i)
    for i, y in enumerate((9.72, 9.0, 8.28, 7.56)): cabinet(g, T(9.2, y, FL, -90), .64, 1.75, .76, scr=7 + i % 2, mar=2 + i % 2, art=i + 1, body='cab2' if i % 2 else 'cab', stool=i == 0)
    for i, y in enumerate((7.13, 6.35)): candycab(g, T(6.65, y, FL, -90), (7, 8)[i])
    for i, y in enumerate((7.13, 6.35)): candycab(g, T(8.29, y, FL, 90), (8, 7)[i], 'candy', False)
    g.done(col)
    g = Geo('arcade_games'); claw_machine(g, T(6.692, 10.12, FL), .9, .85); claw_machine(g, T(9.12, 6.74, FL, -90), .9, .82, clear=True)
    racer(g, T(8.42, 4.74, FL, -90)); changer(g, T(6.0, 4.22 + .44, FL, 180)); gacha(g, T(6.72, 4.58, FL, 180), 2, 2)
    # counter with its till and prizes, near the way in
    g.box(P['wainscot'], 7.05, 8.0, 4.72, 5.1, FL, 1.05, .01); g.box(P['trimpk'], 7.01, 8.04, 4.68, 5.14, 1.05, 1.085, .008); g.box(P['steel'], 7.15, 7.45, 4.8, 5.04, 1.085, 1.2, .01); g.cb(P['black'], (7.3, 4.86, 1.27), (.26, .03, .17), rx=-15)
    for z in (1.35, 1.75, 2.15): 
        g.box(P['wood'], 7.68, 8.31, 4.2, 4.42, z, z + .025, .004); [(g.bar(P['steel'], (x_, 4.21, z - .1), (x_, 4.4, z - .005), .014), g.bar(P['steel'], (x_, 4.208, z - .12), (x_, 4.208, z), .014)) for x_ in (7.78, 8.21)]
        for k in range(4): (R.random() < .9) and plush(g, 7.77 + k * .15 + R.uniform(-.02, .02), 4.32, z + .025, R.uniform(.8, 1.2), R.randrange(12), 180 + R.uniform(-35, 35))
    plush(g, 7.8, 4.92, 1.085, 1.4, 2, 180); g.done(col)


def shelf(g, x0, x1, y0, y1, zs, kind, seed, deep='y'):
    """Boards on two cheeks, filled with things: files, jars, boxes."""
    q = random.Random(seed); along = (x0, x1) if deep == 'y' else (y0, y1)
    for a in along: g.box(P['wood'], a - .01 if deep == 'y' else x0, a + .01 if deep == 'y' else x1, y0 if deep == 'y' else a - .01, y1 if deep == 'y' else a + .01, zs[0] - .1, zs[-1] + .3, .004)
    for z in zs:
        g.box(P['wood'], x0, x1, y0, y1, z - .02, z, .003); t = along[0] + .03
        while t < along[1] - .06:
            if kind == 'files': w, h = q.uniform(.03, .07), q.uniform(.2, .28)
            elif kind == 'jars': w, h = q.uniform(.07, .1), q.uniform(.1, .2)
            else: w, h = q.uniform(.14, .26), q.uniform(.1, .22)
            if t + w > along[1] - .02: break
            c = (t + w / 2, (y0 + y1) / 2) if deep == 'y' else ((x0 + x1) / 2, t + w / 2)
            if kind == 'jars': g.lathe(P[q.choice(('white', 'copper', 'green', 'yellow', 'red', 'cloth'))], (*c, z), (0, 0, 1), [(w * .36, 0), (w * .42, h * .2), (w * .42, h * .75), (w * .25, h * .88), (w * .27, h)], 12)
            else:
                d = (min(x1 - x0, y1 - y0)) * q.uniform(.3, .44); m = P[q.choice(('red', 'blue', 'paper', 'green', 'white', 'yellow', 'cloth') if kind == 'files' else ('card', 'card', 'copper', 'paper', 'blue'))]; sx, sy = (w / 2 - .003, d) if deep == 'y' else (d, w / 2 - .003)
                g.box(m, c[0] - sx, c[0] + sx, c[1] - sy, c[1] + sy, z, z + h, .004)
            t += w + (q.uniform(.02, .12) if q.random() < .2 else .004)


def pendant(g, x, y, z, m='copper'): g.cyl(P['black'], (x, y, 6.0), (x, y, z + .18), .004, 6); g.ball(P['cream'], (x, y, z), .045, seg=12); g.lathe(P[m], (x, y, z - .02), (0, 0, 1), [(.17, 0), (.165, .008), (.06, .14), (.03, .2)], 22)


def upstairs(g):
    """Three real rooms behind the upper windows: the manager's office open on a corner with mats, and the kitchen."""
    f, c = 3.55, 6.0; xa, xb, ya, yb = XU + .1, XB - .1, Y0 + .1, Y1 - .1
    g.box(P['white'], xa, xb, ya, yb, c, c + .05, 0); g.box(P['wood'], xa, xb, ya, yb, 3.48, 3.5, 0)
    for k in range(24): g.box(P['plank'], xa + k * .155, min(xb, xa + (k + 1) * .155 - .002), ya, yb, 3.5, f, .002)
    g.box(P['ivory'], 8.5, 8.58, ya, yb, f, c, 0); g.box(P['ivory'], 7.0, 8.0, 5.81, 5.87, f + .12, 5.68, .004); [g.box(P['wood'], x, x + .05, 5.8, 5.88, f, 5.72, .006) for x in (6.95, 8.0)]; g.box(P['wood'], 6.95, 8.05, 5.8, 5.88, 5.68, 5.73, .006); g.box(P['wood'], 7.0, 8.0, 5.8, 5.88, f + .08, f + .13, .004); [g.box(P['wood'], x, x + .05, 5.64, 6.04, f, f + .05, .008) for x in (6.95, 8.0)]; g.box(P['wood'], xa, 8.5, 5.78, 5.9, c - .16, c, .01)
    for v in ((8.48, 8.5, ya, yb), (8.58, 8.6, ya, yb)): g.box(P['wood'], *v, f, f + .09, .003)
    # office: desk with its machine, chair, files, board of notes, lamp, plant
    g.box(P['wood'], 6.95, 8.35, 5.18, 5.77, 4.25, 4.29, .006); g.box(P['steel'], 7.0, 7.35, 5.22, 5.74, f, 4.25, .008); [g.box(P['chrome'], 7.12, 7.23, 5.205, 5.22, z, z + .012, .003) for z in (3.75, 3.95, 4.15)]; [g.box(P['steel'], 8.28, 8.32, y, y + .04, f, 4.25, .004) for y in (5.22, 5.7)]
    g.box(P['black'], 7.6, 8.16, 5.6, 5.64, 4.42, 4.78, .008); g.box(P['black'], 7.84, 7.92, 5.56, 5.68, 4.29, 4.44, .006); named_quad('screen_arcade_office', g, P['scr2'], (7.62, 5.598, 4.76), (8.14, 5.598, 4.76), (8.14, 5.598, 4.44), (7.62, 5.598, 4.44)); g.box(P['white'], 7.66, 8.1, 5.28, 5.42, 4.29, 4.308, .005); g.ball(P['black'], (8.2, 5.34, 4.3), .025, (1, 1.5, .6))
    for k in range(6): g.cb(P['paper'], (7.16 + .01 * k, 5.45, 4.295 + k * .006), (.21, .29, .004), rz=k * 5 - 8, b=.001)
    g.tube(P['chrome'], [(7.45, 5.66, 4.29), (7.45, 5.66, 4.62), (7.5, 5.5, 4.7)], .008, 8, .08); g.lathe(P['red'], (7.5, 5.48, 4.7), (.1, -.35, -1), [(.02, 0), (.05, .04), (.065, .08)], 16); g.lathe(P['white'], (7.36, 5.33, 4.29), (0, 0, 1), [(.03, 0), (.036, .01), (.036, .085), (.03, .09)], 14)
    g.lathe(P['chrome'], (7.75, 4.85, f), (0, 0, 1), [(.2, 0), (.2, .02), (.03, .05), (.025, .4)], 18); g.pad(P['leather'], (7.75, 4.85, f + .46), (.44, .44, .1)); g.pad(P['leather'], (7.75, 4.66, f + .8), (.42, .09, .5), 6)
    shelf(g, 8.24, 8.48, 4.3, 5.1, (3.75, 4.1, 4.45, 4.8, 5.15), 'files', 3, 'x')
    g.box(P['wood'], 7.05, 7.95, 5.775, 5.8, 4.95, 5.55, .005); q = random.Random(4)
    for k in range(11): x, z = q.uniform(7.1, 7.75), q.uniform(5.0, 5.36); g.cb(P[q.choice(('paper', 'yellow', 'paper', 'plushB', 'cloth'))], (x + .06, 5.7725 - k * .0011, z + .07), (q.uniform(.08, .14), .001, q.uniform(.08, .15)), ry=q.uniform(-7, 7), b=0); g.ball(P['red'], (x + .06, 5.76, z + .125), .007, seg=6)
    pot(g, 6.76, 4.36, f, 1.5); pendant(g, 7.5, 4.9, 5.42); g.box(P['rugm'], 7.1, 8.1, 4.4, 5.15, f, f + .012, .004)
    # the room with mats: low table, cushions, chest with its radio, bedding, hanging scroll, paper globe
    for x0, x1, y0, y1 in ((xa, 7.5, 5.9, 6.56), (7.5, 8.5, 5.9, 6.56), (xa, 7.15, 6.56, yb), (7.15, 8.5, 6.56, yb)): g.box(P['tatami'], x0 + .004, x1 - .004, y0 + .004, y1 - .004, f, f + .03, .004); g.box(P['awn'], x0 + .004, x1 - .004, y0 + .004, y0 + .034, f + .029, f + .032, 0); g.box(P['awn'], x0 + .004, x1 - .004, y1 - .034, y1 - .004, f + .029, f + .032, 0)
    g.box(P['wood'], 7.02, 7.72, 6.28, 6.8, f + .31, f + .35, .012); [g.box(P['wood'], x, x + .05, y, y + .05, f + .03, f + .31, .004) for x in (7.06, 7.63) for y in (6.32, 6.71)]; [g.lathe(P[m], (x, y, f + .35), (0, 0, 1), [(.02, 0), (.034, .02), (.038, .06), (.033, .062)], 14) for x, y, m in ((7.2, 6.44, 'copper'), (7.52, 6.62, 'white'))]; g.lathe(P['green'], (7.38, 6.54, f + .35), (0, 0, 1), [(.05, 0), (.07, .03), (.065, .08), (.03, .1), (.012, .12)], 16)
    for x, y, m in ((7.37, 6.1, 'leather'), (7.37, 7.0, 'awn')): g.pad(P[m], (x, y, f + .06), (.42, .36, .09))
    g.box(P['wood'], 8.08, 8.47, 6.05, 7.0, f + .03, f + .93, .01); [(g.box(P['copper'], 8.066, 8.085, 6.08 + i * .46, 6.5 + i * .46, f + .08 + j * .21, f + .27 + j * .21, .005), g.box(P['black'], 8.05, 8.068, 6.24 + i * .46, 6.34 + i * .46, f + .165 + j * .21, f + .18 + j * .21, .003)) for i in range(2) for j in range(4)]
    g.box(P['copper'], 8.14, 8.34, 6.15, 6.5, f + .93, f + 1.13, .012); g.cyl(P['black'], (8.14, 6.25, f + 1.03), (8.128, 6.25, f + 1.03), .06, 18); [g.cyl(P['brass'], (8.14, 6.38 + k * .06, f + 1.0), (8.12, 6.38 + k * .06, f + 1.0), .014, 10) for k in range(2)]; g.lathe(P['blue'], (8.27, 6.78, f + .93), (0, 0, 1), [(.04, 0), (.07, .07), (.05, .17), (.025, .22), (.032, .25)], 18)
    for k in range(4): g.pad(P[('cloth', 'plushB', 'cloth', 'awn')[k]], (6.76, 6.98, f + .09 + k * .11), (.46, .44, .12))
    g.box(P['paper'], 7.55, 7.85, 5.882, 5.888, 4.55, 5.5, .001); [g.cyl(P['wood'], (7.52, 5.895, z), (7.88, 5.895, z), .013, 10) for z in (4.55, 5.5)]; g.text(P['black'], '遊', F['jp'], (7.83, 5.8895, 4.92), (-1, 0, 0), (0, 0, 1), .24, .001, width=.24)
    g.cyl(P['black'], (7.37, 6.55, c), (7.37, 6.55, 5.62), .004, 6); g.ball(P['globe'], (7.37, 6.55, 5.44), .18, (1, 1, .92), 22); [g.lathe(P['wood'], (7.37, 6.55, 5.44 + math.sin(t) * .166), (0, 0, 1), [(.1805 * math.cos(t), 0), (.1805 * math.cos(t), .002)], 22) for t in (-.9, -.5, -.1, .3, .7)]
    g.lathe(P['black'], (6.86, 4.72, f), (0, 0, 1), [(.15, 0), (.15, .02), (.012, .035), (.012, 1.5)], 20); g.lathe(P['globe'], (6.86, 4.72, f + 1.4), (0, 0, 1), [(.17, 0), (.11, .25)], 24); g.lathe(P['wood'], (6.86, 4.72, f + 1.395), (0, 0, 1), [(.172, 0), (.172, .012)], 24)          # a standing lamp, in line with the side window
    shelf(g, 9.0, 9.95, 7.02, 7.22, (4.86, 5.18), 'jars', 9, 'y'); g.cyl(P['black'], (9.72, 6.78, c), (9.72, 6.78, 5.62), .004, 6); g.ball(P['globe'], (9.72, 6.78, 5.52), .1, (1, 1, .95), 20)          # the larder's shelf and its lamp, behind the small back window
    # kitchen: counter, sink, stove with its kettle and pan, tiles, shelves, cold box, table and stools
    g.box(P['trimw'], 8.6, 9.1, 4.45, 6.55, f + .08, f + .82, .006); g.box(P['alu'], 8.58, 9.14, 4.42, 6.58, f + .82, f + .86, .006); [(g.box(P['ivory'], 9.098, 9.112, 4.48 + k * .42, 4.88 + k * .42, f + .12, f + .78, .006), g.box(P['chrome'], 9.112, 9.124, 4.6 + k * .42, 4.76 + k * .42, f + .7, f + .715, .003)) for k in range(5)]
    for i in range(17):
        for j in range(4): g.box(P['tilek'], 8.58, 8.588, 4.44 + i * .125, 4.56 + i * .125, f + .88 + j * .125, f + .999 + j * .125, .002)
    g.box(P['black'], 8.7, 9.02, 5.5, 5.98, f + .855, f + .863, .002); g.box(P['steel'], 8.69, 9.03, 5.49, 5.99, f + .852, f + .861, .003); g.tube(P['chrome'], [(8.66, 5.74, f + .86), (8.66, 5.74, f + 1.12), (8.84, 5.74, f + 1.12), (8.84, 5.74, f + 1.04)], .012, 10, .06)
    g.box(P['steel'], 8.66, 9.06, 4.6, 5.25, f + .86, f + .91, .008); [g.lathe(P['black'], (8.86, y, f + .91), (0, 0, 1), [(.09, 0), (.09, .012), (.06, .014)], 16) for y in (4.76, 5.08)]
    g.lathe(P['alu'], (8.86, 4.76, f + .925), (0, 0, 1), [(.1, 0), (.115, .03), (.1, .12), (.04, .15), (.015, .175)], 20); g.tube(P['black'], [(8.86, 4.67, f + 1.06), (8.86, 4.67, f + 1.18), (8.86, 4.85, f + 1.18), (8.86, 4.85, f + 1.06)], .009, 8, .05); g.lathe(P['black'], (8.86, 5.08, f + .925), (0, 0, 1), [(.09, 0), (.12, .05), (.115, .05), (.085, .01)], 20); g.bar(P['wood'], (8.96, 5.02, f + .97), (9.16, 4.9, f + 1.0), .022)
    shelf(g, 8.58, 8.8, 4.5, 6.5, (5.02, 5.34), 'jars', 8, 'x'); [g.cyl(P['chrome'], (8.72, 4.75 + k * .14, 4.9), (8.72, 4.75 + k * .14, 4.99), .003, 6) for k in range(5)]; [g.lathe(P[m], (8.72, 4.75 + k * .14, 4.72), (0, 0, 1), [(.02, 0), (.045, .02), (.05, .07), (.046, .07)], 12) for k, m in enumerate(('white', 'copper', 'white', 'blue', 'red'))]
    g.box(P['white'], 8.6, 9.16, 6.63, 7.2, f + .03, f + 1.55, .03); g.box(P['black'], 9.158, 9.164, 6.64, 7.19, f + .98, f + .99, 0); [g.box(P['chrome'], 9.16, 9.19, 6.69, 6.72, z, z + .22, .005) for z in (f + .68, f + 1.06)]; [g.box(P[m], 9.16, 9.166, y, y + .07, z, z + .07, .002) for y, z, m in ((6.85, f + 1.2, 'red'), (7.0, f + 1.3, 'yellow'), (6.95, f + .8, 'blue'))]
    g.lathe(P['wood'], (9.68, 5.5, f), (0, 0, 1), [(.17, 0), (.17, .025), (.03, .05), (.03, .68), (.36, .69), (.36, .72)], 28); g.lathe(P['white'], (9.6, 5.42, f + .72), (0, 0, 1), [(.04, 0), (.05, .01), (.1, .06), (.096, .06), (.045, .018)], 18); g.lathe(P['green'], (9.82, 5.6, f + .72), (0, 0, 1), [(.032, 0), (.034, .13), (.012, .19), (.013, .24)], 12); [g.ball(P['orange2'], (9.6 + dx, 5.42 + dy, f + .77), .034, seg=10) for dx, dy in ((0, 0), (.035, .03), (-.03, .035))]
    for x, y in ((9.55, 4.95), (9.6, 6.1)): g.lathe(P['wood'], (x, y, f + .42), (0, 0, 1), [(.15, 0), (.16, .01), (.16, .035), (.14, .045)], 20); [g.bar(P['wood'], (x + .1 * math.cos(a), y + .1 * math.sin(a), f + .42), (x + .15 * math.cos(a), y + .15 * math.sin(a), f), .025) for a in (.8, 2.37, 3.94, 5.5)]
    pendant(g, 9.62, 5.5, 5.15, 'red'); g.box(P['card'], 9.75, 10.05, 6.95, 7.2, f, f + .32, .006); pot(g, 9.9, 4.3, f, 1.3); g.cyl(P['white'], (8.6, 6.9, 5.45), (8.63, 6.9, 5.45), .13, 24); g.bar(P['black'], (8.633, 6.9, 5.45), (8.633, 6.9, 5.54), .008); g.bar(P['black'], (8.633, 6.9, 5.45), (8.633, 6.96, 5.43), .008)


def store(col):
    """The store behind the hatch, for the arcade seen alone: shelves of boxes and spare tubes, a lamp, a broom, a cabinet under repair."""
    g = Geo('arcade_solo_store'); f = .17; xa = AX + .1; ln = lambda y: 4.92 + (WX - .07 - 4.92) * (y - 7.42) / (WY + .1 - 7.42); edge = [(xa, 7.7), (ln(7.7) - .01, 7.7), (WX - .08, WY + .1), (WX - .08, 11.28), (xa, 11.28)]
    for m, z, t in (('conc', .1, f - .1), ('white', 3.16, .04)): g.prism(P[m], (0, 0, z), (1, 0, 0), (0, 1, 0), (0, 0, 1), edge, t, 0)
    g.prism(P['ivory'], (0, 0, f), (1, 0, 0), (0, 1, 0), (0, 0, 1), [(ln(7.7), 7.7), (WX - .07, WY + .1), (WX - .07, 11.28), (WX - .085, 11.28), (WX - .085, WY + .105), (ln(7.7) - .015, 7.71)], 2.98, 0)
    for v in ((xa, AX + .115, 7.7, 9.55, f, 3.16), (xa, AX + .115, 10.55, 11.28, f, 3.16), (xa, AX + .115, 9.55, 10.55, f, 1.5), (xa, AX + .115, 9.55, 10.55, 2.2, 3.16)): g.box(P['ivory'], *v, 0)
    shelf(g, 5.72, 6.1, 9.35, 11.1, (.5, .98, 1.46, 1.94, 2.42), 'boxes', 12, 'x'); shelf(g, xa + .05, 5.15, 10.72, 11.05, (.45, .9, 1.3), 'boxes', 5, 'y')
    for k, (x, y, z) in enumerate(((5.3, 8.5, f), (5.34, 8.52, f + .34), (5.05, 9.05, f), (5.28, 8.48, f + .68))): g.cb(P['card'], (x, y, z + .165), (.42, .36, .33), rz=(k * 9) % 17 - 6, b=.006); g.cb(P['paper'], (x, y, z + .331), (.06, .365, .003), rz=(k * 9) % 17 - 6, b=0)
    g.cb(P['black'], (5.25, 9.75, f + .24), (.46, .4, .4), rz=14, b=.03); g.cb(P['glassd'], (5.2, 9.545, f + .25), (.36, .02, .29), rz=14, b=.008)          # a spare tube on the floor
    g.bar(P['wood'], (xa + .1, 9.3, f + .1), (xa + .06, 9.2, 1.6), .025); g.pad(P['yellow'], (xa + .11, 9.32, f + .08), (.1, .26, .14)); crate(g, 5.62, 9.1, f, 'red', 50); bin_(g, 5.5, 10.95, f, 'steel')
    g.cyl(P['black'], (5.4, 10.1, 3.16), (5.4, 10.1, 2.72), .005, 6); g.ball(P['cream'], (5.4, 10.1, 2.62), .05, seg=12); g.lathe(P['green'], (5.4, 10.1, 2.62), (0, 0, 1), [(.17, 0), (.165, .008), (.05, .1), (.03, .14)], 22); g.done(col)


def sides(col):
    """What the painting never shows: the near flank, the back, the wing, the storey over the hall and its roof."""
    g = Geo('arcade_shell'); pl = P['plaster2']; X0, X1 = 4.62, XB
    # near flank (y = Y0), facing the viewer's back
    hn = [(a - X0, b - X0, c, d) for a, b, c, d in HN]
    wall_with(g, pl, (X0 + .002, Y0 + .001, 0), (1, 0, 0), (0, -1, 0), X1 - X0 - .004, .15, 3.3, hn, .12)
    g.prism(pl, (0, Y0, 0), (1, 0, 0), (0, 0, 1), (0, 1, 0), [(X0, 3.2), (XU, 3.2), (XU, roof_h(XU) - .1), (5.5, roof_h(5.5) - .1), (X0, roof_h(X0) - .1)], .12, .001)
    for a, b, c, d in HN: window(g, T(a, Y0, c), b - a, d - c, 'clear', 1, True, curtain=False)
    # back (x = XB)
    hb = [(a - Y0, b - Y0, c, d) for a, b, c, d in HB]
    wall_with(g, pl, (X1, Y0, 0), (0, 1, 0), (1, 0, 0), Y2 - Y0, .15, 3.4, hb, .12)
    for a, b, c, d in HB[:3]: window(g, T(X1, a, c, 90), b - a, d - c, 'clear', 1, b - a > .8, curtain=False)
    # far end (y = Y2) and the wing's street side
    hf = [(X1 - b, X1 - a, c, d) for a, b, c, d in HF] + [(4.55, 5.25, 1.45, 2.25)]
    wall_with(g, pl, (X1 - .002, Y2 - .001, 0), (-1, 0, 0), (0, 1, 0), X1 - AX - .004, .15, 3.4, hf, .12)
    for a, b, c, d in hf: window(g, T(X1 - a, Y2, c, 180), b - a, d - c, 'clear', 1, True, curtain=False)
    hw = [(2.2, 3.2, 1.5, 2.2)]; wall_with(g, pl, (AX, Y1 + .28, 0), (0, 1, 0), (-1, 0, 0), Y2 - Y1 - .28, .15, 3.4, [(a_ - .28, b_ - .28, c_, d_) for a_, b_, c_, d_ in hw], .1); window(g, T(AX, Y1 + 3.2, 1.5, -90), 1.0, .7, 'clear', 1, True, curtain=False, t=.09)
    # plinth, string course, corner beads
    for a, b, c, d in ((X0 - .02, X1 + .02, Y0 - .025, Y0 + .01), (X1 - .01, X1 + .025, Y0 - .025, Y0 + .98), (X1 - .01, X1 + .025, Y0 + 1.92, Y2 + .025), (AX - .02, X1 + .02, Y2 - .01, Y2 + .025), (AX - .025, AX + .01, 7.64, Y2 + .025)): g.box(P['conc'], a, b, c, d, .15, .45, .008); g.box(P['alu'], a - .004, b + .004, c - .004, d + .004, .45, .462, .002)
    for x, y in ((X1, Y0), (X1, Y2), (AX, Y2)): g.box(P['alu'], x - .012, x + .012, y - .012, y + .012, .46, 3.3, .004)
    def clad(o, ua, un, L, holes=(), z0=.462, z1=1.26):
        o, ua, un = Vector(o), Vector(ua), Vector(un); n = int(L / .125); w = L / n
        for i in range(n):
            a, b = i * w, (i + 1) * w
            if any(h[0] < b and h[1] > a for h in holes): continue
            t = R.uniform(.014, .02); p, q = o + ua * (a + .002) - un * .002, o + ua * (b - .002) + un * t; g.box(P['yaki'], p.x, q.x, p.y, q.y, z0 + R.uniform(0, .008), z1, .003)
            if i: p, q = o + ua * (a - .016) + un * .012, o + ua * (a + .016) + un * .032; g.box(P['yaki'], p.x, q.x, p.y, q.y, z0, z1, .003)
            for z in (z0 + .1, z1 - .1): p = o + ua * (a + w / 2) + un * t; g.cyl(P['steel'], tuple(p) [:2] + (z,), tuple(p + un * .003)[:2] + (z,), .006, 6, .001)
        c = [0] + [v for h in holes for v in h] + [L]
        for a, b in zip(c[::2], c[1::2]): p, q = o + ua * a, o + ua * b + un * .05; g.box(P['yaki'], p.x, q.x, p.y, q.y, z1, z1 + .035, .006)
    clad((X0, Y0, 0), (1, 0, 0), (0, -1, 0), X1 - X0); clad((X1, Y0, 0), (0, 1, 0), (1, 0, 0), Y2 - Y0, [(.94, 1.96)]); clad((X1, Y2, 0), (-1, 0, 0), (0, 1, 0), X1 - AX); clad((AX, 7.82, 0), (0, 1, 0), (-1, 0, 0), Y2 - 7.82)
    # the wing's street side: a rolled hatch, a notice case, its meter
    g.push(T(AX, 9.25, 1.42, -90)); g.box(P['steel'], 0, .86, -.05, 0, 0, .78, .006); [g.box(P['gutter'], .04, .82, -.060 - .004 * (i % 2), -.045, .05 + i * .0262, .0755 + i * .0262, .003) for i in range(24)]; g.box(P['steel'], -.03, .89, -.13, 0, .74, .9, .014); g.box(P['alu'], -.03, .89, -.12, 0, -.035, 0, .006); g.box(P['black'], .39, .47, -.075, -.06, .06, .085, .003); g.pop()
    g.push(T(AX, 8.24, 1.42, -90)); g.box(P['yaki'], 0, .38, -.05, 0, 0, .56, .006); g.pic(P['pos4'], (.03, -.052, .53), (.35, -.052, .53), (.35, -.052, .03), (.03, -.052, .03)); g.pop()
    meterbox(g, T(AX, 11.2, 1.75, -90)); g.tube(P['steel'], [(AX - .04, 11.1, 2.05), (AX - .04, 11.1, 3.25)], .012, 8); g.tube(P['steel'], [(AX - .03, 11.3, 2.72), (AX - .03, 9.7, 2.72)], .009, 8)
    # control joints in the render
    for x in (6.1, 8.0): g.box(P['black'], x - .004, x + .004, Y0 - .002, Y0 + .01, .46, 3.3, 0)
    for y in (6.35, 8.9): g.box(P['black'], X1 - .01, X1 + .002, y - .004, y + .004, .46, 3.5, 0)

    # the wing's metal roof: pans and standing seams falling to the back, fascias, gutter, a shut steel hatch
    za, zb = 3.41, 3.36; zz = lambda x: za + (x - 4.58) / (XB + .15 - 4.58) * (zb - za)
    g.prism(P['steel'], (0, Y1, 0), (1, 0, 0), (0, 0, 1), (0, 1, 0), [(4.61, 3.3), (XB + .1, 3.3), (XB + .1, zz(XB + .1) - .01), (4.61, zz(4.61) - .01)], Y2 + .08 - Y1, .004)
    n = 10; w = (Y2 + .12 - Y1) / n
    for i in range(n):
        y = Y1 + i * w; g.prism(P['metalroof'], (0, y + .004, 0), (1, 0, 0), (0, 0, 1), (0, 1, 0), [(4.57, zz(4.57) - .008), (XB + .16, zz(XB + .16) - .008), (XB + .16, zz(XB + .16) + .006), (4.57, zz(4.57) + .006)], w - .008, .002); i and g.bar(P['metalroof'], (4.57, y, zz(4.57) + .02), (XB + .16, y, zz(XB + .16) + .02), .014, .045, .004)
    for i in range(n):
        for x in (5.4, 6.7, 9.0, 10.1): g.cyl(P['chrome'], (x, Y1 + (i + .5) * w, zz(x) + .004), (x, Y1 + (i + .5) * w, zz(x) + .012), .008, 6, .001)
    g.box(P['rust'], 5.6, 6.4, 8.12, 8.49, zz(6) + .006, zz(6) + .013, .002)
    [g.box(P['jambe'], 4.552 - .002 * (k % 2), 4.582, Y1 + .01 + k * .83, min(Y2 + .099, Y1 + (k + 1) * .83 - .004), 3.283, 3.463, .005) for k in range(5)]; g.box(P['jambe'], 4.53, 4.63, Y1 + .01, Y2 + .1, 3.458, 3.474, .004); g.box(P['alu'], 4.55, XB + .16, Y2 + .1, Y2 + .125, 3.26, 3.44, .004)
    g.tube(P['gutter'], [(XB + .22, Y1 + .02, 3.28), (XB + .22, Y2 + .1, 3.28)], .05, 14); 
    g.tube(P['pvc'], [(XB + .22, 7.42, 3.26), (XB + .22, 7.42, 3.16), (XB + .05, 7.42, 3.04), (XB + .05, 7.42, .3), (XB + .13, 7.42, .2)], .028, 12); g.cyl(P['gutter'], (XB + .22, 7.42, 3.2), (XB + .22, 7.42, 3.255), .042, 14); g.box(P['steel'], XB + .06, XB + .26, 7.32, 7.52, .15, .162, .003); [g.box(P['black'], XB + .08 + q * .03, XB + .095 + q * .03, 7.34, 7.5, .16, .165, 0) for q in range(6)]; [g.cyl(P['steel'], (XB + .05, 7.42, z), (XB + .05, 7.42, z + .025), .034, 12, .003) for z in (.9, 2.0, 2.9)]
    for y in [7.55 + i * .75 for i in range(6)]: g.box(P['steel'], XB, XB + .2, y - .01, y + .01, 3.3, 3.325, .002)
    g.box(P['alu'], 7.0, 8.1, 8.6, 9.6, 3.35, 3.58, .01); g.box(P['metalroof'], 6.97, 8.13, 8.57, 9.63, 3.58, 3.625, .012); [g.box(P['metalroof'], 7.1 + q * .27, 7.16 + q * .27, 8.66, 9.54, 3.62, 3.64, .006) for q in range(4)]; [g.cyl(P['steel'], (8.13, y, 3.6), (8.13, y + .14, 3.6), .016, 10) for y in (8.75, 9.3)]; g.tube(P['steel'], [(7.0, 8.98, 3.62), (7.0, 8.98, 3.68), (7.0, 9.22, 3.68), (7.0, 9.22, 3.62)], .008, 8, .02); g.box(P['brass'], 6.95, 6.975, 9.06, 9.14, 3.5, 3.58, .005)
    for x, y, r in ((8.9, 9.2, .09), (9.6, 10.4, .11)): g.cyl(P['alu'], (x, y, 3.3), (x, y, 3.95), r, 18); g.lathe(P['alu'], (x, y, 3.93), (0, 0, 1), [(r * 1.9, 0), (r * 1.9, .02), (r * .5, .1), (.01, .11)], 18)
    outdoor(g, T(8.6, 7.72, 3.52)); [g.box(P['conc'], 8.65 + q * .55, 8.8 + q * .55, 7.70, 8.06, 3.38, 3.505, .008) for q in (0, 1)]

    # ---- the storey above: lapped boards over its walls, windows, a lit office inside
    z0, z1 = 3.42, 6.1; hs = [(.45, 1.65, 4.78, 5.72), (2.05, 2.95, 4.78, 5.72)]; hn2 = [(.55, 1.85, 4.55, 5.65), (2.75, 3.4, 4.85, 5.6)]; hb2 = [(.6, 1.7, 4.55, 5.6), (2.2, 2.9, 4.85, 5.6)]; hf2 = [(.7, 1.9, 4.5, 5.6)]
    W = P['plaster']; L = Y1 - Y0
    wall_with(g, W, (XU, Y0, 0), (0, 1, 0), (-1, 0, 0), L, z0, z1, hs, .1); wall_with(g, W, (XU + .002, Y0 + .002, 0), (1, 0, 0), (0, -1, 0), XB - XU - .004, 3.3, z1, hn2, .1); wall_with(g, W, (XB, Y0, 0), (0, 1, 0), (1, 0, 0), L, 3.4, z1, hb2, .1); wall_with(g, W, (XU + .002, Y1 - .002, 0), (1, 0, 0), (0, 1, 0), XB - XU - .004, z0, z1, hf2, .1)
    boards(g, P['siding'], (XU, Y0, 0), (0, 1, 0), (-1, 0, 0), L, 4.42, z1, hs); boards(g, P['siding'], (XU, Y0, 0), (1, 0, 0), (0, -1, 0), XB - XU, 3.42, z1, hn2); boards(g, P['siding'], (XB, Y0, 0), (0, 1, 0), (1, 0, 0), L, 3.6, z1, hb2); boards(g, P['siding'], (XU, Y1, 0), (1, 0, 0), (0, 1, 0), XB - XU, 3.78, z1, hf2)
    for x, y in ((XU, Y0), (XB, Y0), (XB, Y1), (XU, Y1)): g.box(P['alu'], x - .062, x + .062, y - .062, y + .062, 3.45 if x > 7 else 4.3, z1 + .02, .006)
    g.box(P['alu'], XU - .03, XB + .04, Y0 - .05, Y0 + .0, 3.3, 3.42, .008); g.box(P['alu'], XB, XB + .05, Y0 - .03, Y1, 3.49, 3.6, .008)
    for a, b, c, d in hs: window(g, T(XU, Y0 + b, c, -90), b - a, d - c, 'warm', 1, False, room=True, t=.09)
    for a, b, c, d in hn2: window(g, T(XU + a, Y0, c), b - a, d - c, 'warm', 1, b - a < 1, room=True, t=.09)
    for a, b, c, d in hb2: window(g, T(XB, Y0 + a, c, 90), b - a, d - c, 'warm', 1, False, room=True, t=.09)
    for a, b, c, d in hf2: window(g, T(XU + b, Y1, c, 180), b - a, d - c, 'warm', 1, False, room=True, t=.09)
    for a, b, c, d in ((XU - .09, XB + .09, Y0 - .09, Y0 + .02), (XU - .09, XB + .09, Y1 - .02, Y1 + .09), (XU - .09, XU + .02, Y0 + .034, Y1 - .034), (XB - .02, XB + .09, Y0 + .034, Y1 - .034)): g.box(P['plaster'], a, b, c, d, 6.03, 6.1, .012); g.box(P['alu'], a - .012, b + .012, c - .012, d + .012, 6.1, 6.115, .003)
    for y in (4.35, 7.05): g.bar(P['steel'], (XU, y, 4.62), (XU - .42, y, 4.62), .022); g.bar(P['steel'], (XU, y, 4.4), (XU - .36, y, 4.6), .014)
    g.cyl(P['chrome'], (XU - .38, 4.25, 4.645), (XU - .38, 7.15, 4.645), .012, 10); q_ = random.Random(8)
    for y, w_, h_, m_ in ((6.55, .36, .34, 'white'), (6.12, .3, .3, 'awn'), (5.0, .42, .36, 'curt3')): g.sheet(P['clothw'] if m_ == 'white' else P[m_], [[(XU - .38 + s_ * (.016 + .012 * math.sin(k * 1.3)) + .01 * math.sin(z * 14 + k), y + w_ * k / 8, 4.66 - z) for k in range(9)] for s_, z in ((-1, h_ * .8), (-1, h_ * .4), (-1, .02), (0, 0), (1, .02), (1, h_ * .5), (1, h_))])
    for a, b, c, d in hs:       # striped canvas awnings on their frames
        n = 10
        for i in range(n):
            y = Y0 + a - .08 + i * (b - a + .16) / n; e = y + (b - a + .16) / n; m = P['cloth' if i % 2 else 'awn']
            g.sheet(m, [[(XU - .03, y, d + .3), (XU - .03, e, d + .3)], [(XU - .32, y, d + .17), (XU - .32, e, d + .17)], [(XU - .55, y, d + .02), (XU - .55, e, d + .02)], [(XU - .555, y + .02, d - .08), (XU - .555, e - .02, d - .08)]])
        for y in (Y0 + a - .07, Y0 + b + .07): g.bar(P['steel'], (XU, y, d + .02), (XU - .54, y, d + .02), .018); g.bar(P['steel'], (XU, y, d + .28), (XU - .54, y, d + .03), .014)
        g.cyl(P['steel'], (XU - .54, Y0 + a - .08, d + .02), (XU - .54, Y0 + b + .08, d + .02), .011, 8)
    g.tube(P['pvc'], [(XU - .06, 5.86, 6.05), (XU - .06, 5.86, 4.35), (XU - .14, 5.86, 4.26)], .03, 12); [g.cyl(P['steel'], (XU - .06, 5.86, z), (XU - .06, 5.86, z + .025), .037, 12, .003) for z in (4.7, 5.6)]
    for y in (4.2, 7.12): g.box(P['alu'], XU - .07, XU, y - .09, y + .09, 5.72, 5.9, .008); [g.cb(P['alu'], (XU - .075, y, 5.75 + i * .035), (.03, .16, .005), ry=30, b=.001) for i in range(5)]
    u_ = Geo('arcade_upstairs'); upstairs(u_); u_.done(col)

    # flat roof: gravelled deck, parapet with its coping, tank, unit, vents, hatch, aerial, rail
    g.box(P['conc'], XU, XB, Y0, Y1, 6.08, 6.14, 0)
    for a, b, c, d in ((XU - .03, XB + .03, Y0 - .03, Y0 + .1), (XU - .03, XB + .03, Y1 - .1, Y1 + .03), (XU - .03, XU + .1, Y0 + .126, Y1 - .126), (XB - .1, XB + .03, Y0 + .126, Y1 - .126)): g.box(P['plaster'], a, b, c, d, 6.1, 6.42, .008); g.box(P['alu'], a - .025, b + .025, c - .025, d + .025, 6.42, 6.455, .006)
    for x in (8.75, 9.65):
        for y in (5.9, 6.8): g.box(P['steel'], x - .025, x + .025, y - .025, y + .025, 6.14, 6.75, .004)
    for a, b in (((8.75, 5.9), (9.65, 5.9)), ((9.65, 5.9), (9.65, 6.8)), ((9.65, 6.8), (8.75, 6.8)), ((8.75, 6.8), (8.75, 5.9))): g.bar(P['steel'], (*a, 6.74), (*b, 6.74), .05); g.bar(P['steel'], (*a, 6.2), (*b, 6.68), .02, .02)
    g.box(P['steel'], 8.7, 9.7, 5.85, 6.85, 6.76, 6.79, .004); g.lathe(P['tank'], (9.2, 6.35, 6.79), (0, 0, 1), [(.42, 0), (.44, .02), (.44, .3), (.455, .31), (.455, .34), (.44, .35), (.44, .66), (.455, .67), (.455, .7), (.44, .71), (.43, .9), (.3, .98), (.14, 1.0), (.14, 1.04), (.05, 1.06)], 32)
    g.tube(P['copper'], [(9.2, 5.92, 6.85), (9.2, 5.8, 6.85), (9.2, 5.8, 6.2), (10.0, 5.8, 6.2), (10.0, 5.95, 6.2), (10.0, 5.95, 6.49), (10.31, 5.95, 6.49), (10.31, 5.95, 3.3), (10.25, 6.14, 3.1), (10.25, 6.14, .42), (10.33, 6.14, .3)], .018, 10, .05)
    outdoor(g, T(7.0, 6.2, 6.26)); outdoor(g, T(7.0, 5.1, 6.26)); [g.box(P['conc'], 7.05 + q * .55, 7.2 + q * .55, y, y + .35, 6.14, 6.24, .006) for q in (0, 1) for y in (6.16, 5.06)]
    g.box(P['alu'], 8.5, 9.2, 4.5, 5.2, 6.14, 6.36, .008); g.cb(P['steel'], (8.85, 4.85, 6.38), (.74, .74, .035)); g.tube(P['chrome'], [(8.7, 4.55, 6.4), (8.7, 4.55, 6.45), (9.0, 4.55, 6.45), (9.0, 4.55, 6.4)], .01, 8)
    ax, ay = 6.62, 7.12; g.cyl(P['steel'], (ax, ay, 6.14), (ax, ay, 8.0), .02); g.bar(P['alu'], (ax - .5, ay, 7.8), (ax + .5, ay, 7.8), .014); [g.bar(P['alu'], (ax - .45 + i * .15, ay - .3 + i * .025, 7.815), (ax - .45 + i * .15, ay + .3 - i * .025, 7.815), .008) for i in range(7)]; [g.tube(P['steel'], [(ax, ay, 7.4), (ax + q[0], ay + q[1], 6.45)], .003, 5) for q in ((.5, .2), (-.18, -.6), (.7, -.4))]
    g.cyl(P['alu'], (7.9, 7.0, 6.14), (7.9, 7.0, 6.6), .07, 16); g.lathe(P['alu'], (7.9, 7.0, 6.58), (0, 0, 1), [(.13, 0), (.13, .02), (.03, .09)], 16)

    # ---- pipes, meters, vents on the unseen walls
    for y, x, zt in ((Y0 - .06, 6.28, 3.3), (Y0 - .06, 10.02, 6.1)):
        g.tube(P['pvc'], [(x, y, zt), (x, y, .3), (x, y - .1, .18)], .035, 12); [(g.cyl(P['steel'], (x, y, z), (x, y, z + .03), .042, 12, .003), g.box(P['steel'], x - .015, x + .015, y, Y0, z, z + .03, .002)) for z in [.6 + i * 1.05 for i in range(int((zt - .7) / 1.05) + 1)]]
    for i, x in enumerate((7.79, 8.01)): meterbox(g, T(x, Y0 - .01, 1.5)); g.tube(P['steel'], [(x + .1, Y0 - .04, 1.8), (x + .1, Y0 - .04, 3.2 - i * .1), (6.9, Y0 - .04, 3.2 - i * .1), (6.9, Y0 - .01, 3.2)] if i else [(x + .1, Y0 - .04, 1.8), (x + .1, Y0 - .04, 3.28)], .012, 8)
    # gas meter with its taps
    g.box(P['acwhite'], 9.57, 9.82, Y0 - .19, Y0 - .03, .8, 1.15, .015); g.pic(P['meter'], (9.64, Y0 - .193, 1.09), (9.76, Y0 - .193, 1.09), (9.76, Y0 - .193, 1.03), (9.64, Y0 - .193, 1.03)); [g.tube(P['steel'], [(x, Y0 - .1, 1.14), (x, Y0 - .1, 1.32), (x + s * .2, Y0 - .1, 1.32), (x + s * .2, Y0 - .1, .18 if s > 0 else 2.6)], .014, 8, .04) for x, s in ((9.64, -.7), (9.75, .7))]
    # cooker hood style exhaust, louvre vents, cable run, wall lamp, notice board
    for M, w, h in ((T(8.55, Y0, 2.45), .5, .4), (T(XB, 9.95, 2.62, 90), .5, .4), (T(7.65, Y2, 2.62, 180), .5, .4), (T(AX, 9.0, 2.6, -90), .4, .35)):
        g.push(M); g.box(P['alu'], 0, w, -.06, 0, 0, h, .008); [g.cb(P['alu'], (w / 2, -.075, .04 + i * (h - .06) / 6), (w - .05, .05, .006), rx=-35, b=.001) for i in range(7)]; g.box(P['alu'], -.02, w + .02, -.14, 0, h, h + .015, .004); g.pop()
    for M in (T(9.9, Y0, 2.75), T(XB, 5.45, 2.55, 90), T(5.6, Y2, 2.6, 180), T(AX, 9.6, 2.6, -90)):       # bulkhead lamps
        g.push(M); g.box(P['steel'], -.1, .1, -.05, 0, 0, .14, .01); g.ball(P['warm'], (0, -.06, .07), .055, (1.4, .8, .9), 14); [g.tube(P['steel'], [(x, -.05, .01), (x, -.12, .03), (x, -.12, .11), (x, -.05, .13)], .004, 6, .02) for x in (-.045, 0, .045)]; g.pop()
    g.push(T(5.75, Y0, 1.25)); g.box(P['wood'], 0, .6, -.03, 0, 0, .9, .006); g.box(P['paper'], .03, .57, -.034, -.02, .03, .87, .002); g.pic(P['pos3'], (.05, -.037, .84), (.28, -.037, .84), (.28, -.037, .5), (.05, -.037, .5)); g.pic(P['pos8'], (.31, -.037, .8), (.54, -.037, .82), (.54, -.037, .46), (.31, -.037, .46)); g.pic(P['menu'], (.08, -.037, .44), (.3, -.037, .43), (.3, -.037, .1), (.08, -.037, .1)); g.pic(P['pos5'], (.33, -.037, .42), (.53, -.037, .42), (.53, -.037, .12), (.33, -.037, .12)); g.box(P['alu'], -.03, .63, -.1, 0, .9, .925, .004); g.pop()

    # the back door: steel leaf, closer, handle, sign, two steps, rail, awning
    y0, y1 = Y0 + 1.0, Y0 + 1.9; [g.box(P['steel'], XB - .08, XB - .03, *v, .006) for v in ((y0 + .03, y0 + .22, .32, 2.22), (y1 - .22, y1 - .03, .32, 2.22), (y0 + .215, y1 - .215, .32, 1.45), (y0 + .215, y1 - .215, 2.0, 2.22))]
    for a, b in ((y0, y0 + .04), (y1 - .04, y1)): g.box(P['alu'], XB - .1, XB + .02, a, b, .3, 2.25, .004)
    g.box(P['alu'], XB - .1, XB + .02, y0, y1, 2.21, 2.25, .004); g.box(P['glass'], XB - .058, XB - .052, y0 + .215, y1 - .215, 1.45, 2.0, 0); g.box(P['chrome'], XB - .13, XB - .115, y0 + .1, y1 - .1, 1.12, 1.15, .004)
    for a, b, c, d in ((y0 + .12, y1 - .12, .45, 1.25), ): g.box(P['steel'], XB - .034, XB - .022, a, b, c, d, .008); [g.box(P['alu'], XB - .026, XB - .014, y0 + .2, y1 - .2, .55 + i * .035, .565 + i * .035, .002) for i in range(6)]
    g.tube(P['chrome'], [(XB - .03, y1 - .1, 1.2), (XB + .03, y1 - .1, 1.2), (XB + .03, y1 - .22, 1.2)], .01, 10, .02); g.box(P['chrome'], XB - .03, XB - .018, y1 - .125, y1 - .075, 1.05, 1.28, .003)
    for z in (.5, 1.3, 2.05): g.cyl(P['steel'], (XB - .02, y0 + .035, z), (XB - .02, y0 + .035, z + .1), .012, 10)
    g.box(P['conc'], XB, XB + .75, y0 - .12, y1 + .12, 0, .3, .012); g.box(P['conc'], XB + .75, XB + 1.05, y0 - .12, y1 + .12, 0, .228, .012)
    for y in (y0 - .08, y1 + .08): g.tube(P['steel'], [(XB + .05, y, 1.15), (XB + .65, y, 1.15), (XB + 1.0, y, .85), (XB + 1.0, y, .12)], .018, 10, .08); g.cyl(P['steel'], (XB + .65, y, .3), (XB + .65, y, 1.15), .014, 10)
    g.prism(P['metalroof'], (0, y0 - .2, 0), (1, 0, 0), (0, 0, 1), (0, 1, 0), [(XB, 2.55), (XB + .75, 2.38), (XB + .75, 2.41), (XB, 2.6)], y1 - y0 + .4, .004); [g.bar(P['steel'], (XB, y, 2.3), (XB + .6, y, 2.4), .025) for y in (y0 - .1, y1 + .1)]; [g.bar(P['rust' if k in (2, 7) else 'metalroof'], (XB, y0 - .18 + k * .14, 2.603), (XB + .76, y0 - .18 + k * .14, 2.415), .03, .018, .005) for k in range(10)]; g.box(P['rust'], XB + .74, XB + .765, y0 - .2, y1 + .2, 2.37, 2.415, .004)
    # units on brackets, gas bottles, bins, crates, ladder, tap
    for k, y in enumerate((7.14, 8.02)):
        outdoor(g, T(XB + .14, y, .27, 90)); [g.box(P['conc'], XB + .12, XB + .49, y + .08 + q * .5, y + .2 + q * .5, .15, .26, .006) for q in (0, 1)]
        ye = 9.0 + k * .09; g.tube(P['pvc'], [(XB + .2, y + .86, .34), (XB + .085, y + .9, .34 + k * .09), (XB + .085, ye, .34 + k * .09), (XB + .085, ye, 3.02), (XB - .02, ye, 3.08)], .026, 12, .05); [(g.cyl(P['steel'], (XB + .085, ye, z), (XB + .085, ye, z + .03), .032, 12, .003), g.box(P['steel'], XB, XB + .085, ye - .012, ye + .012, z, z + .03, .002)) for z in (1.4, 2.5)]
    for y in (9.3, 9.62): g.lathe(P['gas'], (XB + .22, y, .15), (0, 0, 1), [(.13, 0), (.13, .03), (.15, .05), (.15, .95), (.1, 1.08), (.05, 1.1), (.05, 1.18), (.02, 1.2)], 22); g.tube(P['rubber'], [(XB + .22, y, 1.33), (XB + .1, y, 1.4), (XB + .04, y, 1.5)], .01, 8); g.cyl(P['brass'], (XB + .22, y, 1.3), (XB + .22, y, 1.38), .02, 10); g.lathe(P['steel'], (XB + .22, y, 1.38), (0, 0, 1), [(.035, 0), (.035, .015)], 10); g.lathe(P['yellow'], (XB + .22, y, .55), (0, 0, 1), [(.1505, 0), (.1515, .004), (.1515, .13), (.1505, .134)], 22); g.lathe(P['steel'], (XB + .22, y, 1.2), (0, 0, 1), [(.075, 0), (.08, .01), (.08, .16), (.07, .17)], 16); g.pic(P['warnp'], (XB + .372, y - .05, .68), (XB + .372, y + .05, .68), (XB + .372, y + .05, .58), (XB + .372, y - .05, .58))
    g.box(P['steel'], XB + .03, XB + .05, 9.14, 9.78, .9, .94, .003); g.tube(P['steel'], [(XB + .05, 9.15, .92), (XB + .38, 9.17, .92), (XB + .38, 9.75, .92), (XB + .05, 9.77, .92)], .006, 6)
    bin_(g, XB + .36, 6.42, .15, 'blue'); bin_(g, XB + .36, 6.9, .15, 'steel'); crate(g, XB + .3, 4.35, .15, 'yellow', 88); crate(g, XB + .3, 4.35, .44, 'red', 93)
    for s in (0, .3): g.bar(P['steel'], (XB + .12, 10.98 + s, .5), (XB + .12, 10.98 + s, 4.2), .03, .02)
    for i in range(12): g.cyl(P['steel'], (XB + .12, 10.98, .7 + i * .3), (XB + .12, 11.28, .7 + i * .3), .011, 8)
    for z in (1.0, 2.6): [g.bar(P['steel'], (XB, y, z), (XB + .12, y, z), .02) for y in (10.98, 11.28)]
    # far end: pipes, meter, bench of pots
    g.tube(P['pvc'], [(5.3, Y2 + .06, 3.4), (5.3, Y2 + .06, .2)], .035, 12); meterbox(g, T(7.5, Y2 + .01, 1.45, 180)); g.tube(P['steel'], [(7.4, Y2 + .04, 1.75), (7.4, Y2 + .04, 3.2)], .012, 8)
    g.box(P['wood'], 6.0, 7.2, Y2 + .1, Y2 + .4, .5, .54, .006); [g.box(P['wood'], x, x + .05, Y2 + .12, Y2 + .38, .15, .5, .004) for x in (6.1, 7.05)]; [pot(g, 6.2 + i * .4, Y2 + .25, .54, .9) for i in range(3)]
    # what weather and use left on the walls: runs under sills, vents and brackets, rust, damp, cracks, mended patches
    near, back, far, wing = (lambda x, z: T(x, Y0, z)), (lambda y, z: T(XB, y, z, 90)), (lambda x, z: T(x, Y2, z, 180)), (lambda y, z: T(AX, y, z, -90)); q = random.Random(21)
    for M, w in [(near(a, c - .05), b - a) for a, b, c, d in HN] + [(back(a, c - .05), b - a) for a, b, c, d in HB[:3]] + [(far(b, c - .05), b - a) for a, b, c, d in HF] + [(wing(10.55, 1.45), 1.0)]:
        k = q.randrange(4); stain(g, M, w, q.uniform(.55, 1.05), 'drip%d' % k); stain(g, M, w * .5, q.uniform(.3, .6), 'drip2', w * q.uniform(.1, .45), -.006)
    for k, (M, w, h) in enumerate(((back(8.72, 3.3), .5, .95), (near(7.55, 3.2), .45, .85), (back(10.35, 3.25), .5, .95), (far(6.65, 3.25), .5, .9), (near(5.9, 3.2), .55, .85), (far(8.2, 3.1), .8, 1.4), )): stain(g, M, w, h, 'crack%d' % (k % 4), 0, -.003)
    for M, w, h in ((near(7.72, 1.46), .2, .2), (near(9.8, 2.7), .2, .9), (near(6.2, 3.2), .16, 1.7), (back(5.4, 2.3), .14, .3), (back(8.0, 3.2), .25, 1.7), (back(9.1, 3.2), .25, 1.7), (far(5.75, 2.55), .24, 1.0), (far(8.6, 3.3), .22, 1.2), (wing(9.72, 2.55), .24, .9), (wing(8.4, 3.28), .5, .8), (wing(11.0, 3.28), .5, .9)): stain(g, M, w, h, 'drip2' if w < .3 else 'drip1', 0, -.0055)
    # soot under the eaves, mud thrown up over the boards, tone from one pour to the next
    for M0, L, z1, z0 in ((lambda u, z: near(4.75 + u, z), 5.3, 3.36, 1.16), (lambda u, z: back(4.1 + u, z), 7.2, 3.36, 1.16), (lambda u, z: far(10.1 - u, z), 5.2, 3.36, 1.16), (lambda u, z: wing(11.3 - u, z), 3.1, 3.3, 1.16)):
        n = max(1, round(L / 1.8))
        for k in range(n): u = k * L / n; stain(g, M0(u - .12, z1), L / n + .24, q.uniform(.5, .8), 'soot%d' % (k % 2), 0, -.0026); stain(g, M0(u - .12, z0 + q.uniform(.3, .42)), L / n + .24, .46, 'mud%d' % (k % 2), 0, -.0028); stain(g, M0(u + q.uniform(-.1, .2), 2.95), L / n * q.uniform(.8, 1.1), 1.7, 'tone%d' % q.randrange(3), 0, -.0022)
    for i in (0, 3): stain(g, T(XU + .15 + i * .75, Y0 - .062, 6.1), .5 + .12 * i, .5 + .15 * i, 'drip%d' % (i % 2)); stain(g, T(XB + .062, Y0 + .1 + i * .64, 6.1, 90), .63, .8, 'drip%d' % (i % 2)); stain(g, T(XB - .1 - i * .75, Y1 + .062, 6.1, 180), .74, .7, 'drip%d' % (i % 2))
    for M, w in ((T(XU + .7, Y0 - .062, 4.5), 1.4), (T(XU + 2.75, Y0 - .062, 4.8), .65), (T(XB + .062, Y0 + .6, 4.5, 90), 1.1), (T(XB + .062, Y0 + 2.2, 4.8, 90), .7), (T(XU + 2.6, Y1 + .062, 4.45, 180), 1.4)): k = q.randrange(4); stain(g, M, w * q.uniform(.35, .9), q.uniform(.35, .85), 'drip%d' % k, w * q.uniform(0, .1)); stain(g, M, w * q.uniform(.15, .3), q.uniform(.3, .7), 'drip2', w * q.uniform(.5, .7), -.006)
    for x, y, w, h in ((9.0, Y0 - .06, .95, .7), (6.98, Y0 - .02, .85, .75), (8.35, Y0 - .0, .7, .6), (7.55, Y0 - .0, .6, .5), (5.45, 4.15, 1.5, 1.25), (4.42, 4.75, .75, 1.0), (XB + .3, 4.65, .8, .7), (XB + .32, 6.6, .8, .75), (XB + .32, 7.1, .8, .75), (XB + .3, 8.2, .8, 1.3), (XB + .3, 9.3, .8, 1.3), (6.6, Y2 + .62, 1.7, .75)): flat(g, x, y, SW + .002, w, h, 'shade%d' % q.randrange(3))
    for x, y, w, h in ((7.6, 5.0, 1.3, .9), (8.6, 6.9, 1.6, 1.2), (7.3, 7.0, 1.0, .8), (9.6, 5.2, .9, 1.2)): flat(g, x, y, 6.1415, w, h, 'damp%d' % q.randrange(3))
    for x, y, w, h in ((6.2, 9.4, 1.6, 1.1), (7.6, 10.6, 1.7, 1.3), (9.3, 8.6, 1.0, 1.4)): flat(g, x, y, zz(x) + .012, w, h, 'damp%d' % q.randrange(3), 1.5)
    for y in (4.85, 5.7, 6.55): g.box(P['conc'], XU + .12, XB - .12, y, y + .025, 6.138, 6.146, .002)          # the deck's seams, its cable runs and its drain
    g.tube(P['rubber'], [(7.85, 6.3, 6.16), (8.4, 6.0, 6.155), (8.5, 5.3, 6.155), (8.6, 5.2, 6.16)], .012, 8, .1); g.tube(P['pvc'], [(7.86, 5.3, 6.2), (8.1, 4.45, 6.17), (XB - .2, 4.35, 6.17)], .02, 8, .1); g.lathe(P['steel'], (XB - .25, 7.0, 6.14), (0, 0, 1), [(.09, 0), (.09, .01), (.05, .03), (.02, .032)], 16)
    sg = Geo('arcade_stains')
    for M, w, h, m, x, y in STAINS: sg.push(M); sg.pic(P[m], (x, y, 0), (x + w, y, 0), (x + w, y, -h), (x, y, -h)); sg.pop()
    STAINS.clear(); solo(sg.done(col), 'arcade_solo_stains')
    def bare(M, rows, n):        # render fallen off: bricks in their bed, a broken rim
        g.push(M); w_, h_ = .2, .064
        for i in range(rows):
            k0 = R.choice((0, 0, 1)); k1 = n - R.choice((0, 0, 1))
            for k in range(k0, k1): x = k * w_ - (w_ / 2 if i % 2 else 0); g.box(P['brick'], x + .004, x + w_ - .004 if R.random() > .2 else x + w_ * .6, -.004, .02, -i * h_ - h_ + .005, -i * h_, .003)
            g.box(P['conc'], k0 * w_ - .1, k1 * w_ - .05, -.0015, .01, -i * h_ - h_ - .004, -i * h_ + .004, .002)
            for x in (k0 * w_ - .1 + R.uniform(-.03, .01), k1 * w_ - .05 + R.uniform(-.01, .03)): g.cb(P['plaster'], (x, -.004, -i * h_ - h_ / 2), (R.uniform(.03, .07), .014, h_ * 1.1), ry=R.uniform(-25, 25), b=.005)
        for k in range(n * 3): g.cb(P['plaster'], (k * w_ / 3 - .08, -.004, R.uniform(-.012, .014)), (.07, .014, R.uniform(.02, .05)), ry=R.uniform(-20, 20), b=.005); g.cb(P['plaster'], (k * w_ / 3 - .08, -.004, -rows * h_ + R.uniform(-.016, .012)), (.07, .014, R.uniform(.02, .05)), ry=R.uniform(-20, 20), b=.005)
        g.pop()
    bare(near(4.85, 1.92), 5, 3); bare(far(5.85, 2.35), 5, 3)
    for a, b, c, d in ((X0 + .05, X1 + .012, Y0 - .016, Y0 + .0), (X1 + .0, X1 + .016, Y0, Y2), (AX - .01, X1 + .012, Y2, Y2 + .016)): g.box(P['conc'], a, b, c, d, 3.02, 3.075, .005)
    # tap and hose on the near flank
    g.cyl(P['brass'], (6.6, Y0, .75), (6.6, Y0 - .1, .75), .014, 10); g.lathe(P['blue'], (6.6, Y0 - .08, .75), (0, 0, 1), [(.03, .02), (.03, .035)], 10)
    for k in range(5): g.tube(P['green'], [(6.75 + (.16 + .012 * k) * math.cos(t), Y0 - .05 - .012 * k, .72 + (.16 + .012 * k) * math.sin(t)) for t in [i * 2 * math.pi / 24 for i in range(25)]], .009, 6, .001)
    solo(g.done(col), 'arcade_solo_annexe')


def props(col):
    g = Geo('arcade_props')
    gacha(g, T(4.25, 4.52, SW, -90), 2, 2); vending(g, T(5.0, 3.32, SW)); g.push(T(6.55, 3.45, 0, 90)); nobori(g, 0, 0, SW, 'pos9'); g.pop(); crate(g, 9.0, Y0 - .3, SW, 'blue', 4); crate(g, 9.02, Y0 - .3, SW + .29, 'yellow', -5, False); bin_(g, 6.98, Y0 - .3, SW, 'green'); pot(g, 8.35, Y0 - .25, SW, 1.5); pot(g, 7.55, Y0 - .22, SW, 1.1)
    g.done(col)


def lights(col):
    A = lambda *a, **k: lamp(*a, collection=col, **k)
    for i, (x, y, c, w) in enumerate(((5.7, 5.7, '#e088ff', 18), (7.9, 5.6, '#c080ff', 30), (6.3, 8.6, '#b080ff', 18), (8.2, 8.9, '#a478ff', 18))): A('room%d' % i, 'AREA', (x, y, 3.05), c, w, .9, sy=1.6)
    A('up1', 'AREA', (6.6, 6.0, 2.55), '#c070ff', 16, 2.6, rot=(180, 0, 0), sy=2.4); A('up2', 'AREA', (7.6, 8.7, 2.55), '#ff58c8', 32, 3.6, rot=(180, 0, 0), sy=1.8)
    A('cabfill', 'AREA', (8.1, 9.0, .9), '#5f98ff', 9, 1.8, rot=(90, 0, 0), sy=.8)
    A('neon', 'AREA', (8.7, 10.7, 2.84), '#ff4fb0', 5, 2.0, sy=.1); A('pool', 'AREA', (7.9, 9.75, 2.7), '#ff70c0', 88, 3.6, sy=.35).data.spread = math.radians(34); A('claw', 'AREA', (6.7, 10.0, 1.6), '#ff86c8', 5, .7, rot=(90, 0, 0), sy=.9); A('clawin', 'POINT', (6.7, 10.3, 1.68), '#ffa8d0', 4, .1); A('clawin2', 'POINT', (9.3, 6.74, 1.68), '#ffa8d0', 4, .1)
    A('sign', 'AREA', (4.36, 6.4, 2.83), '#fff0d0', 6, .2, rot=(0, 90, 0), sy=1.1); A('signup', 'AREA', (4.42, 6.4, 3.0), '#ece8b4', 3.6, .1, rot=(0, -62, 0), sy=1.5)
    A('door', 'AREA', (4.5, 5.7, 1.9), '#ff5cc8', 42, 1.9, rot=(0, 55, 0), sy=1.6); A('solo_lampw', 'POINT', (AX - .25, 9.6, 2.55), '#ffc07a', 12, .06)
    A('blade', 'POINT', (3.95, 3.9, 2.4), '#ff7ac8', 16, .3)
    for k, (p_, c_) in enumerate(GLOWS): A('scr%d' % (k + 1), 'POINT', p_, {'0': '#30e8e0', '1': '#ff50c0', '2': '#6080ff', '3': '#ff9a60', '4': '#80e0ff', '5': '#b070ff', '6': '#ff60d8', '7': '#30e8e0', '8': '#ff50c0'}[c_], .55, .06)
    A('office', 'AREA', (7.5, 4.95, 5.9), '#ffcf98', 22, 1.1); A('officeS', 'POINT', (7.5, 4.9, 5.33), '#ffc88a', 11, .06); A('kitchen', 'POINT', (9.62, 5.5, 5.05), '#ffd8a8', 15, .06); A('kitchenA', 'AREA', (9.35, 5.7, 5.9), '#ffe0b8', 14, 1.0); A('mats', 'POINT', (7.37, 6.55, 5.44), '#ffc890', 8, .19); A('matsA', 'AREA', (7.5, 6.6, 5.92), '#ffd8a8', 16, 1.1); A('standing', 'POINT', (6.86, 4.72, 5.07), '#ffc890', 5, .1); A('larder', 'POINT', (9.72, 6.78, 5.36), '#ffd8a0', 5, .08); A('solo_store', 'POINT', (5.4, 10.1, 2.55), '#ffd8a0', 60, .06); A('solo_store2', 'AREA', (5.35, 9.2, 3.1), '#ffe0b8', 16, .8)
    A('vendin', 'AREA', (5.475, 3.58, SW + 1.7), '#f0f4ff', 9, .8, sy=.35); A('backdoor', 'POINT', (XB + .3, 5.45, 2.35), '#ffb060', 34, .06); A('flank', 'POINT', (9.9, Y0 - .3, 2.7), '#ffb060', 30, .06); A('solo_farend', 'POINT', (5.6, Y2 + .3, 2.55), '#ffb060', 30, .06); A('vend', 'AREA', (5.3, 3.2, 1.3), '#dfe8ff', 14, .8, rot=(-90, 0, 0))


F = {}
P = {}
def build(collection, with_lights=True):
    global P, F
    R.seed(7); _M.clear(); PARTS.clear(); SCREENS.clear(); GLOWS.clear(); d = os.path.join(bpy.utils.resource_path('LOCAL'), 'datafiles', 'fonts')
    F = {'jp': bpy.data.fonts.load(os.path.join(d, 'Noto Sans CJK Regular.woff2'), check_existing=True), 'bold': bpy.data.fonts.load(os.path.join(d, 'Inter.woff2'), check_existing=True)}
    P = palette()
    for f in (facade, roof, sign, room, sides, store, props): f(collection)
    for q in PARTS.values(): q.done(collection).visible_glossy = not q.name.startswith('screen_arcade_') or q.name[14:] not in '1357'          # (the painted floor does not mirror its row of tubes)
    if with_lights: lights(collection)
    return collection


# ------------------------------------------------------------------ proofs
def context(col, block=True):
    """Stand-ins for the neighbours, so the painted view closes: pavement, road, the next house's wall and corner. Never exported."""
    g = Geo('ctx'); r = random.Random(2)
    pave = pm('pave', *(('#353f4c', .7, 0, '#28323e') if block else ('#5a6074', .78, 0, '#434a5e')), var=.5, grime=.5, scale=8, coat=0); road = pm('road', '#2c3040', .8, col2='#1f2230', var=.1, grime=.5, scale=20, coat=0); curb = pm('curb', '#7a8094', .7, wear='#a8aec0')
    y = 1.0
    while y < 13:
        for i in range(4): g.box(pave, 2.72 + i * .48, 2.72 + (i + 1) * .48 - .007, y, y + .473, .08, SW - r.uniform(0, .003), .003)
        y += .48
    for i in range(15):          # the yard round it: poured slabs
        for j in range(-4, 21): g.box(pave, 4.645 + i * .515, 4.645 + (i + 1) * .515 - .008, 2.4 + j * .515, 2.4 + (j + 1) * .515 - .008, .06, SW - r.uniform(0, .003), .003)
    y = .4
    while y < 13: g.box(curb, 2.56, 2.714, y, y + .995, -.1, SW + .005, .02); y += 1.0
    g.box(road, .8, 2.56, .4, 13, -.12, 0, .01); g.box(curb, .8, 12.4, .4, 13.2, -.5, -.12, .02); g.box(curb, 2.72, 12.38, .4, 13.2, -.13, .07, .02)
    if block:
        dk = pm('nb', '#25393f', .85, streak=.4, grime=.4, scale=5); wd = pm('nbw', '#8a6450', .7, col2='#6e4c3e', var=.5, stretch=(9, 9, .6))
        g.box(dk, 4.62, 11.5, 8.25, 11.3, 3.75, 9.6, .01); g.box(dk, 4.6, 5.0, 8.1, 14, 2.98, 4.4, 0); g.box(dk, 4.62, 7.6, 8.24, 8.3, 3.47, 3.9, 0); g.box(dk, 4.62, 5.0, 8.13, 13, 2.9, 9.6, .01)
        g.box(dk, -9, -5.45, 5, 42, -.4, 7.5, .01); g.box(dk, -5.45, 6, 42, 44, -.4, 5, .01)       # (what the glazed tiles mirror: the other side of the street)
        g.box(dk, 5.12, 5.36, 8.0, 8.14, 4.1, 4.24, .03); g.box(dk, 4.62, 8, 8.1, 8.14, 4.86, 4.92, .01)
        for i in range(34): g.box(wd, 4.615, 4.7, 7.82 + i * .145, 7.82 + (i + 1) * .145 - .009, .15, 3.0, .004)
    else:                       # a town in the haze, for the walk-round
        dim = glow('far', '#ffa860', .7); hz = [pm('hz%d' % k, c, .95, bump=0, grime=.0, var=0, scale=.02, emit=(.16, .3, .5)[k]) for k, c in enumerate(('#33284e', '#4a3158', '#6a3e5c'))]; g.box(road, -70, 80, -70, 80, -.12, -.015, 0); q = random.Random(12)
        for i in range(96):
            a = i / 96 * 6.283 + q.uniform(-.03, .03); k = i % 3; rr = (27, 35, 46)[k] + q.uniform(-1, 2); w, h = q.uniform(3.2, 6.4), q.uniform(2.6, 4.4) + k * 1.1; M = Matrix.Translation((7.4 + math.cos(a) * rr, 7 + math.sin(a) * rr, -.02)) @ Matrix.Rotation(a + math.pi / 2, 4, 'Z'); g.push(M)
            g.box(hz[k], -w / 2, w / 2, -2, 2, 0, h, .02)
            if q.random() < .6: g.prism(hz[k], (0, -2.2, h), (1, 0, 0), (0, 0, 1), (0, 1, 0), [(-w / 2 - .3, 0), (w / 2 + .3, 0), (w * .1, 1.3), (-w * .1, 1.3)], 4.4, .02)
            for u in range(int(w / 1.0)):
                for v in range(int(h / 1.5)):
                    if q.random() < .22: x = -w / 2 + .4 + u; z = .9 + v * 1.5; g.box(dim, x, x + .3, 1.99, 2.02, z, z + .42, 0); g.box(dim, x, x + .3, -2.02, -1.99, z, z + .42, 0)
            g.pop()
    # what lies on the ground: a drain, a cover, a painted line, puddles
    for i in range(16): g.box(road, 5.9 + i * .06, 5.93 + i * .06, 2.62, 2.9, SW - .002, SW + .002, .001)
    g.lathe(P['steel'], (3.7, 5.2, SW - .01), (0, 0, 1), [(.3, 0), (.3, .012), (.27, .014)], 32); [g.box(P['black'], 3.7 - .2, 3.7 + .2, 5.0 + i * .08, 5.03 + i * .08, SW, SW + .005, .001) for i in range(6)]
    for y0 in (1.0, 4.2, 7.4, 10.6): g.box(P['white'], 2.28, 2.4, y0, y0 + 2.9, -.002, .003, .001)
    g.done(col)


def only(light, names, but=False):
    """The light falls on these objects alone (or on all but these)."""
    c = bpy.data.collections.get('lit_' + light.name) or bpy.data.collections.new('lit_' + light.name); light.light_linking.receiver_collection = c
    for n in names:
        o = bpy.data.objects.get(n)
        if o and n not in c.objects: c.objects.link(o)
    for m in c.collection_objects: m.light_linking.link_state = 'EXCLUDE' if but else 'INCLUDE'


def dusk(front):
    """The kit's evening; the painted view adds the last red on the big unit's edge and keeps the doorway's spill low."""
    kit.evening_light(.95, .25, 1.1) if front else kit.evening_light(1.5, 3.2, 2.9); c = bpy.context.scene.collection
    for o in bpy.data.objects:                                # in the painted view the neighbours hide the store
        if o.name.startswith(('arcade_solo', 'arc_solo')): o.hide_render = front
    if not front:
        for n, k in (('sign', 1.0), ('signup', 1.3), ('door', 5), ('blade', 3.4), ('vend', 2.2), ('room0', 3.4), ('room1', 3.6), ('room2', 3.0), ('room3', 3.0), ('pool', 1.6), ('flank', 2), ('solo_farend', 2), ('solo_lampw', 2), ('backdoor', 2.2)): bpy.data.lights['arc_' + n].energy *= k
        o = lamp('low_sun', 'SUN', (0, 0, 9), '#ff7a4a', 3.2, .05, collection=c); o.rotation_euler = Vector((-.42, 1, .33)).to_track_quat('Z', 'Y').to_euler(); o.data.angle = .3; [only(l, ['arcade_upstairs'], True) for l in list(bpy.context.scene.collection.all_objects) if l.type == 'LIGHT' and (l is o or not l.name.startswith('arc_'))]      # the last sun down the street, where the painting has it
    if front:
        bpy.data.lights['arc_door'].energy *= .05; bpy.data.lights['arc_room0'].energy *= .3; bpy.data.lights['arc_room1'].energy *= .3; bpy.data.lights['arc_up1'].energy *= .2; bpy.data.lights['arc_room2'].energy *= .3; bpy.data.lights['arc_room3'].energy *= .45; bpy.data.lights['arc_cabfill'].energy *= .5; [setattr(bpy.data.lights['arc_scr%d' % k], 'energy', .2) for k in range(1, 8)]; l_ = lamp('cool', 'AREA', (1.6, 9.6, 2.6), '#5f84c8', 5, 1.2, collection=c); l_.rotation_euler = Vector((-3.0, 2.2, 1.0)).to_track_quat('Z', 'Y').to_euler(); bpy.data.lights['arc_sign'].energy *= .2; bpy.data.lights['arc_signup'].energy *= .22; lamp('low', 'AREA', (4.35, 6.3, 2.64), '#cfe8dc', .6, .06, rot=(0, -30, 0), sy=1.3, collection=c)
        o = lamp('rim', 'SPOT', (5.06, 8.03, 6.9), '#ff6a34', 2600, .05, collection=c); o.rotation_euler = Vector((-.065, 1.0, 2.52)).to_track_quat('Z', 'Y').to_euler(); o.data.spot_size = .15; o.data.spot_blend = .2; only(o, ['arcade_ac'])


SHOTS = {  # name: (eye, target, lens, size)
    'bwin': ((11.0, 10.9, 2.5), (9.0, 10.2, 2.0), 24, (720, 540)),
    'vend': ((4.1, 1.55, 1.75), (5.6, 3.7, 1.25), 28, (1280, 960)), 'hero': ((-1.9, .5, 2.1), (6.0, 6.5, 2.75), 30, (1280, 960)), 'roof': ((-1.0, 1.0, 6.4), (5.6, 6.0, 3.3), 45, (1280, 960)),
    'close': ((3.0, 4.9, 1.75), (5.4, 6.9, 2.0), 22, (1280, 960)), 'back': ((17.9, -1.0, 5.6), (7.9, 7.2, 3.55), 32, (1280, 960)),
    'a1': ((-3.9, 1.6, 2.5), (6.9, 7.0, 2.75), 31, (1280, 960)), 'a2': ((4.6, -6.6, 4.2), (7.3, 6.0, 2.9), 34, (1280, 960)), 'a3': ((17.0, 17.0, 7.2), (7.7, 7.4, 3.2), 32, (1280, 960)),
    'inside': ((5.35, 4.9, 1.75), (8.6, 9.4, 1.25), 20, (1280, 960)), 'inside2': ((8.7, 9.7, 1.8), (6.2, 5.0, 1.2), 20, (1280, 960)), 'sign': ((3.55, 5.75, 2.3), (4.62, 6.35, 2.85), 32, (1280, 960))}


# ------------------------------------------------------------------ the glb
def noise3(p, f, seed=0):
    """Smooth value noise in 0..1 for an (n, 3) array."""
    q = p * f + seed * 17.13; i = np.floor(q); t = q - i; t = t * t * (3 - 2 * t); out = 0
    h = lambda a: np.modf(np.abs(np.sin(a @ np.array([127.1, 311.7, 74.7])) * 43758.5453))[0]
    for c in range(8): o = np.array([c & 1, c >> 1 & 1, c >> 2 & 1]); out = out + h(i + o) * np.prod(np.where(o, t, 1 - t), 1)
    return out


def tiled(n=512, seed=1):
    """A seamless grain (grey) and the normals it gives."""
    g = np.random.default_rng(seed); fx, fy = np.meshgrid(np.fft.fftfreq(n), np.fft.fftfreq(n)); k = np.hypot(fx, fy); k[0, 0] = 1
    a = np.fft.ifft2(np.fft.fft2(g.standard_normal((n, n))) / k ** .95).real; a = (a - a.mean()) / a.std(); b = np.clip(a, -2.5, 2.5)
    dx, dy = np.roll(b, -1, 1) - np.roll(b, 1, 1), np.roll(b, -1, 0) - np.roll(b, 1, 0); nm = np.dstack([-dx * .28, -dy * .28, np.ones_like(b)]); nm /= np.linalg.norm(nm, axis=2, keepdims=True)
    return np.clip(.86 + .07 * b, 0, 1), nm * .5 + .5


def export_glb(col, path):
    """Every surface keeps its colours at its corners (tint, wear, dirt, streaks, occlusion) over a shared grain and normal map; pictures stay textures."""
    sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = 12
    def img(name, a, data=False):
        h, w = a.shape[:2]; im = bpy.data.images.new(name, w, h); im.colorspace_settings.name = 'Non-Color' if data else 'sRGB'
        px = np.ones((h, w, 4), np.float32); px[..., :3] = a if a.ndim == 3 else a[..., None]; im.pixels.foreach_set(px.ravel()); im.pack(); return im
    ga, na = tiled(); gi, ni = img('grain', ga), img('grain_n', na, True); group = {}
    def solid(p):
        rough = max(.15, round(p[14] / .15) * .15); metal = 0 if p[15] < .2 else (.5 if p[15] < .7 else .9); key = (round(rough, 2), metal, round(p[16], 1))
        if key in group: return group[key]
        m = group[key] = bpy.data.materials.new('arcade_%02d_%d' % (rough * 100, metal * 10)); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']; b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = gi; v = nt.nodes.new('ShaderNodeVertexColor'); v.layer_name = 'Col'; x = nt.nodes.new('ShaderNodeMix'); x.data_type = 'RGBA'; x.blend_type = 'MULTIPLY'; x.inputs[0].default_value = 1
        nt.links.new(t.outputs[0], x.inputs[6]); nt.links.new(v.outputs[0], x.inputs[7]); nt.links.new(x.outputs[2], b.inputs['Base Color'])
        n = nt.nodes.new('ShaderNodeTexImage'); n.image = ni; k = nt.nodes.new('ShaderNodeNormalMap'); k.inputs[0].default_value = .6; nt.links.new(n.outputs[0], k.inputs[1]); nt.links.new(k.outputs[0], b.inputs['Normal']); return m
    for m in bpy.data.materials:
        if 'src' in m:
            t = m.node_tree.nodes['Image Texture']; t.image = bpy.data.images[m['src']]; m.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = max(.35, m['emit'])
        if 'hex' in m: m.node_tree.nodes['Principled BSDF'].inputs['Emission Color'].default_value = lin(m['hex'])
    obs = [o for o in col.objects if o.type == 'MESH']
    for o in obs:
        me = o.data; ao = me.color_attributes.new('AO', 'BYTE_COLOR', 'CORNER'); me.color_attributes.active_color = ao
    for o in bpy.context.selected_objects: o.select_set(False)
    for o in obs:
        o.select_set(True); bpy.context.view_layer.objects.active = o; sc.world = sc.world or bpy.data.worlds.new('w'); sc.world.light_settings.distance = .35
        bpy.ops.object.bake(type='AO', target='VERTEX_COLORS'); o.select_set(False)
    for o in obs:
        me = o.data; nl, nf = len(me.loops), len(me.polygons); vi = np.zeros(nl, int); me.loops.foreach_get('vertex_index', vi); co = np.zeros(len(me.vertices) * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)[vi]
        ls, lt, mi, nr = np.zeros(nf, int), np.zeros(nf, int), np.zeros(nf, int), np.zeros(nf * 3); me.polygons.foreach_get('loop_start', ls); me.polygons.foreach_get('loop_total', lt); me.polygons.foreach_get('material_index', mi); me.polygons.foreach_get('normal', nr); nr = nr.reshape(-1, 3)
        fl = np.repeat(np.arange(nf), lt); lm = mi[fl]; pv = np.zeros(nl * 4); me.color_attributes['pv'].data.foreach_get('color', pv); pv = pv.reshape(-1, 4); a = np.zeros(nl * 4); me.color_attributes['AO'].data.foreach_get('color', a); a = a.reshape(-1, 4)[:, 0]
        uv = np.zeros(nl * 2); me.uv_layers[0].data.foreach_get('uv', uv); uv = uv.reshape(-1, 2); mats = list(me.materials); C = np.ones((nl, 4))
        sm = np.array([m['kind'] == 'solid' for m in mats]); q = sm[lm]; ax = np.abs(nr[fl]).argmax(1); off = pv[:, 1:2] * 31
        bx = np.where((ax == 0)[:, None], co[:, [1, 2]], np.where((ax == 1)[:, None], co[:, [0, 2]], co[:, [0, 1]])) * 1.3 + off; uv = np.where(q[:, None], bx, uv)
        n1, n2, n3 = noise3(co, 6), noise3(co, 1.7, 3), noise3(co * [9, 9, .7], 1.3, 5)
        for k, m in enumerate(mats):
            w = lm == k
            if not w.any(): continue
            if m['kind'] != 'solid': continue
            p = np.array(m['p'][:]); st = lambda x, lo, hi: np.clip((x - lo) / (hi - lo), 0, 1); mx = lambda c, f, d: c * (1 - f[:, None]) + np.asarray(d) * f[:, None]
            c = mx(p[None, :3], st(n1[w], .3, .7), p[3:6]) * (1 + (pv[w, 1:2] - .5) * p[6]); dk = p[:3] * .22; c = mx(c, st(n2[w], .45, .75) * p[11], dk)
            if p[12]: c = mx(c, st(.15 + p[12] - co[w, 2], 0, p[12]) * st(n1[w], .3, .6) * .75, lin('#17151a')[:3])
            c = mx(c, st(n3[w], .5, .74) * p[13] * .7, dk); c = mx(c, pv[w, 0] * p[10] * st(n1[w], .3, .6), p[7:10]); C[w, :3] = np.clip(c * (.35 + .65 * a[w, None] ** .8), 0, 1); mats[k] = solid(p)
        me.uv_layers[0].data.foreach_set('uv', uv.ravel()); [me.color_attributes.remove(me.color_attributes[n]) for n in ('AO', 'pv')]
        cc = me.color_attributes.new('Col', 'BYTE_COLOR', 'CORNER'); cc.data.foreach_set('color', C.ravel()); me.color_attributes.active_color = me.color_attributes['Col']
        uq = list(dict.fromkeys(mats)); re = np.array([uq.index(m) for m in mats]); me.materials.clear(); [me.materials.append(m) for m in uq]; me.polygons.foreach_set('material_index', re[mi]); me.update(); o.select_set(True)
    os.makedirs(os.path.dirname(path) or '.', exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', use_selection=True, export_yup=True, export_apply=True, export_image_format='WEBP', export_vertex_color='MATERIAL', export_tangents=False, export_animations=False, export_lights=False, export_cameras=False,
                              export_draco_mesh_compression_enable=True, export_draco_mesh_compression_level=7, export_draco_position_quantization=15, export_draco_normal_quantization=8, export_draco_texcoord_quantization=12, export_draco_color_quantization=8)
    print('glb', os.path.getsize(path) // 1024, 'KB')


def orbit(out, n, spp, part=None, size=(960, 540)):
    """The camera on 300 degrees round the building, from the GAME front past the near flank, the back and the wing."""
    for i in range(n) if part is None else range(part[0], n, part[1]):
        t = i / (n - 1); t = t * t * (3 - 2 * t) * .35 + t * .65; a = math.radians(158 + 300 * t); rr = 8.3 + 1.6 * math.sin(math.pi * min(1, t * 1.15)); hh = 2.3 + 3.2 * math.sin(math.pi * min(1, t * 1.05)) ** 2
        c = Vector((7.35, 7.0, 0)); cam = kit.view_camera(c + Vector((math.cos(a) * rr, math.sin(a) * rr, hh)), c + Vector((0, 0, 2.55)), 27); kit.shot(os.path.join(out, 'o%04d.png' % i), cam, size, 1, spp, True)


VIEWS = [((-3.9, 1.6, 2.5), (6.9, 7.0, 2.75), 31), ((-.2, -2.6, 3.0), (6.8, 6.2, 2.8), 31), ((4.6, -6.6, 4.2), (7.3, 6.0, 2.9), 34), ((17.9, -1.0, 5.6), (7.9, 7.2, 3.3), 32),
         ((18.4, 9.6, 3.6), (7.7, 7.4, 2.9), 32), ((14.6, 18.6, 7.2), (7.4, 7.6, 2.8), 32), ((-1.6, 15.6, 5.2), (7.2, 7.4, 2.7), 32), ((3.0, 1.2, 15.0), (7.3, 6.9, 2.0), 36)]
TARGET, DOOR = (1230, 180, 1456, 816), (1356, 430, 1456, 816)       # the poster's box of the part, and of its doorway


ANGLES = [((7.85, 3.28, 1.95), (6.55, 4.75, 1.7), 24), ((11.0, 7.35, 2.5), (9.4, 8.95, 1.95), 24), ((5.62, 4.25, 5.4), (7.3, 5.75, 4.8), 24), ((3.92, 9.32, 2.0), (5.5, 10.75, 1.5), 24), ((11.0, 4.4, 5.3), (9.4, 5.95, 4.65), 24), ((8.15, 7.92, 5.62), (7.15, 6.55, 3.95), 24), ((11.25, 4.35, 2.0), (9.5, 6.05, 1.5), 24), ((10.3, 12.45, 2.45), (9.05, 10.9, 1.95), 24)]


def proofs(out, only=None):
    """Stills only: front, compare (x4), interior (the doorway x4 beside the painted one), close, back, views (eight angles, the last from above)."""
    sc = bpy.context.scene; os.makedirs(out, exist_ok=True); P_ = lambda n: os.path.join(out, n); want = set(only or ('front', 'close', 'back', 'room', 'room2', 'sign', 'window_angle', 'views')); base = {l.name: l.energy for l in bpy.data.lights}
    def stage(front):
        for o in list(sc.collection.objects): bpy.data.objects.remove(o)
        for n, e in base.items(): bpy.data.lights[n].energy = e
        c = bpy.data.collections.new('ctx'); sc.collection.children.link(c); context(c, front); dusk(front); return c
    if 'front' in want:
        c = stage(True); kit.shot(P_('front.png'), kit.painting_camera(), None, 1, 32)
        x0, y0, x1, y1 = TARGET; sc.render.use_border = sc.render.use_crop_to_border = True; sc.render.border_min_x, sc.render.border_max_x, sc.render.border_min_y, sc.render.border_max_y = x0 / 1456, x1 / 1456, 1 - y1 / 816, 1 - y0 / 816
        kit.shot(P_('_x4.png'), kit.painting_camera(), None, 4, 12); sc.render.use_border = False; a = kit.read_png(P_('_x4.png')); os.remove(P_('_x4.png')); p = kit.poster()
        def beside(name, box, k):
            X0, Y0, X1, Y1 = box; m = a[(Y0 - y0) * 4:(Y1 - y0) * 4, (X0 - x0) * 4:(X1 - x0) * 4]; q = p[Y0:Y1, X0:X1].repeat(4, 0).repeat(4, 1); h = min(len(m), len(q)); w = min(m.shape[1], q.shape[1]); b = np.concatenate([m[:h, :w], np.ones((h, 12, 3), np.float32), q[:h, :w]], 1)
            if k == 2: b = b[:h // 2 * 2, :b.shape[1] // 2 * 2]; b = (b[::2, ::2] + b[1::2, ::2] + b[::2, 1::2] + b[1::2, 1::2]) / 4
            kit.write_png(P_(name), b)
        beside('compare.png', TARGET, 2); beside('interior.png', DOOR, 1)
        for n, b in (('roof', (1345, 330, 1385, 342)), ('gutter', (1380, 350, 1400, 354)), ('fascia', (1335, 382, 1350, 392)), ('plaster', (1307, 460, 1318, 640)), ('tiles', (1322, 500, 1352, 740)), ('unit front', (1392, 235, 1402, 290)), ('unit side', (1412, 225, 1420, 260)), ('room wall', (1395, 500, 1455, 580)), ('screens', (1378, 622, 1455, 651)), ('marquees', (1378, 599, 1455, 609)), ('cabinets', (1378, 684, 1435, 722)), ('claw', (1364, 557, 1374, 725)), ('floor far', (1370, 734, 1450, 745)), ('floor near', (1370, 752, 1450, 790)), ('sidewalk', (1310, 790, 1360, 812))): print(n, end=' '); kit.check_exposure(P_('front.png'), b)
        [bpy.data.objects.remove(o) for o in list(c.objects)]
    if want - {'front'}:
        stage(False)
        for n in ('close', 'back', 'room', 'room2', 'sign'):
            if n in want: e, t, l, z = SHOTS[n.replace('room', 'inside')]; kit.shot(P_(n + '.png'), kit.view_camera(e, t, l), z, .8 if 'room' in n else 1, 22, True)
        if 'window_angle' in want:                                          # through the panes at 45 degrees: near flank, back, office, store, kitchen, mats, back door, far wall
            t = []
            for e, g, l in ANGLES: kit.shot(P_('_v.png'), kit.view_camera(e, g, l), (720, 540), *((.6, 9) if '--quick' in sys.argv else (1, 22)), True); t.append(kit.read_png(P_('_v.png')))
            os.remove(P_('_v.png')); kit.write_png(P_('window_angle.png'), np.concatenate([np.concatenate(t[:4], 1), np.concatenate(t[4:], 1)], 0))
        if 'views' in want:
            t = []
            for e, g, l in VIEWS: kit.shot(P_('_v.png'), kit.view_camera(e, g, l), (720, 540), *((.6, 9) if '--quick' in sys.argv else (1, 22)), True); t.append(kit.read_png(P_('_v.png')))
            os.remove(P_('_v.png')); kit.write_png(P_('views.png'), np.concatenate([np.concatenate(t[:4], 1), np.concatenate(t[4:], 1)], 0))


def main(argv):
    opt = lambda k, d=None: argv[argv.index(k) + 1] if k in argv else d
    kit.new_scene(); sc = bpy.context.scene; col = bpy.data.collections.new('arcade'); sc.collection.children.link(col); build(col)
    print('faces', sum(len(o.data.polygons) for o in col.objects if o.type == 'MESH'))
    if opt('--glb'): export_glb(col, opt('--glb')); return
    if opt('--proofs'): proofs(opt('--proofs'), opt('--shots').split(',') if opt('--shots') else None); return
    out = opt('--render')
    if not out: return
    os.makedirs(out, exist_ok=True); k, spp = float(opt('--scale', 1)), int(opt('--spp', 64)); shots = opt('--shots', 'front,close,back').split(',')
    for front in (False, True):          # the painted view has its neighbours, the others the open town
        todo = [s_ for s_ in shots if (s_ == 'front') == front]
        if front and '--orbit' in argv or not todo: continue
        c1 = bpy.data.collections.new('ctx'); sc.collection.children.link(c1); context(c1, front); dusk(front)
        if '--orbit' in argv: orbit(out, int(opt('--frames', 200)), spp, tuple(map(int, opt('--part').split(','))) if opt('--part') else None); return
        for s_ in todo:
            if front:
                sc.render.use_border = sc.render.use_crop_to_border = '--crop' in argv; sc.render.border_min_x, sc.render.border_max_x, sc.render.border_min_y, sc.render.border_max_y = 1230 / 1456, 1, 0, 1 - 180 / 816
                kit.shot(os.path.join(out, 'front.png'), kit.painting_camera(), None, k, spp); sc.render.use_border = False
            else: e, t, l, z = SHOTS[s_]; kit.shot(os.path.join(out, s_ + '.png'), kit.view_camera(e, t, l), z, k, spp, spp < 40)
        for o in list(c1.objects): bpy.data.objects.remove(o)


if __name__ == '__main__': main(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
