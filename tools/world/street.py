"""The street itself as a real 3D place (Blender): the wet asphalt with its grain, cracks and patches, the concrete gutters
and their grates, the granite kerbs, the sidewalks' pavers, the worn paint and 止まれ, the puddles, the manholes, the
fallen petals, the cross street, the belvedere's plaza, and the ground behind the buildings and their back lanes.

    blender -b --factory-startup -P tools/world/street.py -- [--render DIR [--views LIST] [--samples N] [--frames N]]
                                                             [--no-export]

As a part (tools/world/scene.py): build(collection) makes every object in that collection and returns them. The camera,
the evening and the stone, concrete and asphalt are the shared kit's (tools/world/kit.py), so the street is lit and made
as every other part.
Run directly: builds it alone, exports assets/world_parts/street.glb (the same bytes each run), and with --render DIR
writes DIR/front.png (the painting's camera, 1456 x 816), DIR/compare.png (front.png beside the 14 h poster),
DIR/view_<name>.png (VIEWS: low over 止まれ, along the right kerb, over the crossing, the cross street, behind the eye)
and, with --frames N > 1, DIR/flyover.mp4 (low over the street from the painting's eye to the crossing).

Measured on the painting (tools/zombie_sol.py's camera: the eye 1.41 m over the road, looking along +Y (glTF -Z), VP
(700, 615), f 959.5 px; tools/far_end.py, tools/zebra_crossing.py, tools/lane_lines.py, tools/tomare_marking.py): the
kerbs' arrises at |X| 2.80 m, 0.15 m over the road (the painted arris sits on that line within a pixel on every row);
the sidewalks 0.15 m up; the cross street from its near kerbs (28.8 m) to its far kerb (43.5 m), the plaza on to the
railing's foot (52.6 m); the crossing's five 0.45 m stripes from 22.95 to 26.95 m, the stop line 20.31 to 20.81 m
(X -2.38 to 2.38), the edge lines at |X| 2.10 to 2.25 m up to it; 止まれ the painting's own letters, traced from its
pixels by the kit (kit.letters_from_poster) and laid on the road where they are painted; the
sidewalks' joints as painted (the left one long pavers 0.20 m across in running bond, the right one 0.33 m slabs).
The puddles are the painting's own (assets/wet.webp's blue channel, read through the camera onto the ground and
contoured): a natural shape is never drawn here. The road's camber (6 mm) and its waves (3 mm) stay under a pixel from
the painting's eye. The colours are the poster's (kit.albedo: its dusk light divided out), varied procedurally; no image texture.
"""
import math
import os
import sys

import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
import kit  # noqa: E402  (the street's shared kit: its camera, its evening, its materials, its proofs)
W, H, F, PPX, PPY, EYE = 1456, 816, 959.5, 700.0, 615.0, 1.41

KERB = 2.80                  # the arris (|X|) at the sidewalk's height
TR = 0.15                    # the sidewalks' height
KW, CH = 0.18, 0.012         # a kerb stone's width, its arris' chamfer
KL = 0.90                    # a kerb stone's length
GUT = 2.62                   # the concrete gutter from |X| 2.62 m to the kerb
CAMBER = 0.006               # the road's crown over its gutters (m)
DCN, DKF, DRAIL = 28.8, 959.5 * 1.41 / 31.10, 52.6
YBACK, XFAR = -40.0, 80.0    # the street from 40 m behind the eye; the cross street and the blocks out to |X| 80 m
FRONT_L, FRONT_R = -5.6, 4.7 # the sidewalks run in under the fronts this far
LANES = 15.25                # the back lanes behind each row of fronts (|X|), 2.5 m wide
STRIPES = ((-1.8, -0.9, 0.0, 0.9, 1.8), 0.225, 22.95, 26.95)
STOP = (-2.38, 2.38, 20.31, 20.81)
EDGES = ((-2.25, -2.10), (2.10, 2.25), 20.07)
PAINT_T = 0.0025             # the thermoplastic's thickness
SEED = 31

# the poster's boxes the surfaces' colours are read from (kit.albedo: the colour which, under kit.evening_light(), looks as
# the box does)
TOMARE_INK = (652, 748, 690, 757)      # (a box of the painted letters' ink)
BOX = dict(road=(560, 790, 840, 812), walk_l=(60, 780, 240, 805), walk_r=(1180, 790, 1350, 810), kerb=(1100, 795, 1120, 800),
           paint=(650, 745, 700, 760), plaza=(620, 639, 760, 641), cross=(560, 648, 840, 656))
# the rest (linear), varied procedurally
C = dict(asphalt=(0.055, 0.053, 0.058), aggregate=(0.14, 0.135, 0.13), damp=(0.005, 0.012, 0.045), crack=(0.012, 0.012, 0.014),
         patch=(0.035, 0.034, 0.038), gutter=(0.24, 0.23, 0.22), granite=(0.34, 0.33, 0.32),
         paver_l=(0.15, 0.085, 0.08), paver_r=(0.11, 0.12, 0.13), slab=(0.14, 0.14, 0.145), bed=(0.02, 0.02, 0.02),
         paint=(0.74, 0.74, 0.72), water=(0.03, 0.03, 0.034), iron=(0.035, 0.033, 0.032), rust=(0.12, 0.05, 0.025),
         petal=(0.85, 0.45, 0.55), leaf=(0.06, 0.07, 0.035), ground=(0.16, 0.155, 0.15), lane=(0.05, 0.05, 0.055))


def rng(k):
    return np.random.default_rng((SEED * 1000003 + int(k)) % (2 ** 32))


def road_z(X, Y):
    """the road's surface: its crown, its gentle waves (both under a pixel from the painting's eye)"""
    X, Y = np.asarray(X, float), np.asarray(Y, float)
    crown = CAMBER * np.clip(1 - (X / GUT) ** 2, 0, 1)
    waves = 0.0015 * np.sin(0.9 * Y + 1.3 * X) + 0.001 * np.sin(2.3 * Y - 0.7 * X + 1.0)
    return crown + waves * (np.abs(X) < KERB)


# ---------------------------------------------------------------- mesh building
class MB:
    """a mesh being built: vertices, faces, a float per face ('var': a stone's own shade)"""

    def __init__(self):
        self.v, self.f, self.var, self.wet = [], [], [], []

    def add(self, verts, faces, var=0.5, wet=None):
        o = len(self.v)
        self.v += [tuple(float(c) for c in p) for p in verts]
        self.wet += list(wet) if wet is not None else [1.0] * len(verts)
        for q in faces:
            self.f.append(tuple(i + o for i in q))
            self.var.append(float(var))

    def obj(self, col, name, mat, smooth=False):
        me = bpy.data.meshes.new(name)
        me.from_pydata(self.v, [], self.f)
        # (the attributes set before validate(), which drops the degenerate faces and the vertices left over, so they
        #  stay on their own faces and vertices)
        a = me.attributes.new('var', 'FLOAT', 'FACE')
        a.data.foreach_set('value', self.var)
        w = me.attributes.new('wet', 'FLOAT', 'POINT')      # (how far in from a puddle's edge: 0 at it, 1 well inside)
        w.data.foreach_set('value', self.wet)
        me.validate()
        if smooth:
            me.shade_smooth()
        me.materials.append(mat)
        ob = bpy.data.objects.new(name, me)
        ob['kind'] = me['kind'] = 'solid'
        col.objects.link(ob)
        return ob


def box(mb, x0, x1, y0, y1, z0, z1, var=0.5, ch=0.0, jit=(0, 0, 0)):
    """a block, its top edges chamfered by ch, its top tilted by jit (dz at x1, dz at y1, dz overall)"""
    dx, dy, dz = jit
    zt = lambda x, y: z1 + dz + dx * (x - x0) / max(x1 - x0, 1e-6) + dy * (y - y0) / max(y1 - y0, 1e-6)
    if ch <= 0:
        V = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
             (x0, y0, zt(x0, y0)), (x1, y0, zt(x1, y0)), (x1, y1, zt(x1, y1)), (x0, y1, zt(x0, y1))]
        Fc = [(4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
        mb.add(V, Fc, var)
        return
    a0, a1, b0, b1 = x0 + ch, x1 - ch, y0 + ch, y1 - ch
    V = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
         (x0, y0, zt(x0, y0) - ch), (x1, y0, zt(x1, y0) - ch), (x1, y1, zt(x1, y1) - ch), (x0, y1, zt(x0, y1) - ch),
         (a0, b0, zt(a0, b0)), (a1, b0, zt(a1, b0)), (a1, b1, zt(a1, b1)), (a0, b1, zt(a0, b1))]
    Fc = [(8, 9, 10, 11), (4, 5, 9, 8), (5, 6, 10, 9), (6, 7, 11, 10), (7, 4, 8, 11),
          (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    mb.add(V, Fc, var)


def grid(mb, x0, x1, y0, y1, nx, ny, zf, var=0.5):
    xs, ys = np.linspace(x0, x1, nx + 1), np.linspace(y0, y1, ny + 1)
    XX, YY = np.meshgrid(xs, ys)
    ZZ = zf(XX, YY)
    V = np.stack([XX, YY, ZZ], -1).reshape(-1, 3)
    Fc = [(j * (nx + 1) + i, j * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i)
          for j in range(ny) for i in range(nx)]
    mb.add(V, Fc, var)


# ---------------------------------------------------------------- materials
class NT:
    """a small helper over a material's node tree"""

    def __init__(self, name):
        self.m = bpy.data.materials.new(name)
        self.m.use_nodes = True
        self.t = self.m.node_tree
        self.t.nodes.clear()
        self.out = self.n('ShaderNodeOutputMaterial')
        self.bsdf = self.n('ShaderNodeBsdfPrincipled')
        self.link(self.bsdf.outputs[0], self.out.inputs[0])
        self.co = self.n('ShaderNodeTexCoord').outputs['Object']

    def n(self, kind, **kw):
        node = self.t.nodes.new(kind)
        for k, v in kw.items():
            setattr(node, k, v)
        return node

    def link(self, a, b):
        self.t.links.new(a, b)

    def noise(self, scale, detail=4.0, rough=0.5, vec=None):
        nz = self.n('ShaderNodeTexNoise')
        nz.inputs['Scale'].default_value = scale
        nz.inputs['Detail'].default_value = detail
        nz.inputs['Roughness'].default_value = rough
        self.link(vec or self.co, nz.inputs['Vector'])
        return nz

    def voronoi(self, scale, feature='F1', vec=None, rand=1.0):
        vo = self.n('ShaderNodeTexVoronoi', feature=feature)
        vo.inputs['Scale'].default_value = scale
        vo.inputs['Randomness'].default_value = rand
        self.link(vec or self.co, vo.inputs['Vector'])
        return vo

    def math(self, op, a, b=None, clamp=False):
        mt = self.n('ShaderNodeMath', operation=op, use_clamp=clamp)
        for i, x in enumerate((a, b)):
            if x is None:
                continue
            if isinstance(x, (int, float)):
                mt.inputs[i].default_value = x
            else:
                self.link(x, mt.inputs[i])
        return mt.outputs[0]

    def ramp(self, fac, stops):
        """a value through a smooth step between two (position, value) stops"""
        mr = self.n('ShaderNodeMapRange', interpolation_type='SMOOTHSTEP')
        self.link(fac, mr.inputs['Value'])
        (p0, v0), (p1, v1) = stops
        mr.inputs['From Min'].default_value, mr.inputs['From Max'].default_value = p0, p1
        mr.inputs['To Min'].default_value, mr.inputs['To Max'].default_value = v0, v1
        return mr.outputs[0]

    def mixc(self, fac, a, b):
        mx = self.n('ShaderNodeMix', data_type='RGBA')
        self.link(fac, mx.inputs['Factor'])
        for sock, c in ((mx.inputs['A'], a), (mx.inputs['B'], b)):
            if isinstance(c, tuple):
                sock.default_value = (*c, 1)
            else:
                self.link(c, sock)
        return mx.outputs['Result']

    def attr_var(self):
        return self.n('ShaderNodeAttribute', attribute_name='var').outputs['Fac']

    def bump(self, height, strength, dist=0.01, normal=None):
        bp = self.n('ShaderNodeBump')
        bp.inputs['Strength'].default_value = strength
        bp.inputs['Distance'].default_value = dist
        self.link(height, bp.inputs['Height'])
        if normal is not None:
            self.link(normal, bp.inputs['Normal'])
        return bp.outputs['Normal']

    def sep(self):
        s = self.n('ShaderNodeSeparateXYZ')
        self.link(self.co, s.inputs[0])
        return s

    def set(self, color=None, rough=None, normal=None, metal=None, spec=None):
        b = self.bsdf.inputs
        for key, val in (('Base Color', color), ('Roughness', rough), ('Normal', normal), ('Metallic', metal),
                         ('Specular IOR Level', spec)):
            if val is None:
                continue
            if isinstance(val, tuple):
                b[key].default_value = (*val, 1)
            elif isinstance(val, (int, float)):
                b[key].default_value = val
            else:
                self.link(val, b[key])
        return self.m


def wet_mask(t, scale=0.35):
    """where the ground is wetter (darker, glossier): broad patches"""
    return t.ramp(t.noise(scale, 3.0).outputs['Fac'], ((0.45, 0.0), (0.62, 1.0)))


def mat_paint(base=None):
    """old thermoplastic: white, glass beads, worn to the asphalt in flakes, most where the wheels run"""
    base = tuple(base or C['paint'])
    t = NT('street_paint')
    sx = t.sep()
    wheels = None
    for w in (-2.05, -0.55, 0.55, 2.05):
        d = t.math('DIVIDE', t.math('SUBTRACT', sx.outputs['X'], w), 0.22)
        g = t.math('EXPONENT', t.math('MULTIPLY', t.math('MULTIPLY', d, d), -1.0))
        wheels = g if wheels is None else t.math('MAXIMUM', wheels, g)
    flakes = t.noise(14.0, 8.0, 0.65).outputs['Fac']
    chips = t.voronoi(60.0).outputs['Distance']
    wear = t.math('ADD', t.math('MULTIPLY', wheels, 0.25),
                  t.math('ADD', t.math('MULTIPLY', flakes, 0.8), t.math('MULTIPLY', chips, 0.25)))
    worn = t.ramp(wear, ((0.70, 0.0), (0.78, 1.0)))
    grime = t.ramp(t.noise(3.0, 4.0).outputs['Fac'], ((0.3, 0.0), (0.7, 1.0)))
    pt = t.mixc(t.math('MULTIPLY', grime, 0.35), base, tuple(c * 0.57 for c in base))
    col = t.mixc(worn, pt, (0.07, 0.068, 0.072))
    rough = t.ramp(worn, ((0.0, 0.38), (1.0, 0.25)))
    nrm = t.bump(t.math('SUBTRACT', 1.0, worn), 0.5, 0.002)
    return t.set(color=col, rough=rough, normal=nrm)


def mat_water():
    """thin water: mirror-sharp well inside, its edge (the 'wet' attribute near 0) a little rough where it thins out"""
    t = NT('street_water')
    rip = t.noise(9.0, 2.0).outputs['Fac']
    drops = t.voronoi(14.0).outputs['Distance']
    h = t.math('ADD', t.math('MULTIPLY', rip, 0.5),
               t.math('MULTIPLY', t.math('SINE', t.math('MULTIPLY', drops, 60.0)), 0.08))
    nrm = t.bump(h, 0.012, 0.01)                   # (barely stirred: the lit shops stand in it as crisp streaks, not oil)
    t.bsdf.inputs['IOR'].default_value = 1.33
    t.bsdf.inputs['Transmission Weight'].default_value = 1.0      # (a film: the ground seen through it, the sky on it)
    wet = t.n('ShaderNodeAttribute', attribute_name='wet').outputs['Fac']
    return t.set(color=(0.92, 0.93, 0.95), rough=t.ramp(wet, ((0.0, 0.06), (0.35, 0.002))), normal=nrm, spec=0.5)


def mat_manhole():
    """a cast cover: concentric rings round a field of studs, in relief, the tops worn bright"""
    t = NT('street_manhole')
    sx = t.sep()
    r = t.math('SQRT', t.math('ADD', t.math('MULTIPLY', sx.outputs['X'], sx.outputs['X']),
                              t.math('MULTIPLY', sx.outputs['Y'], sx.outputs['Y'])))
    rings = t.ramp(t.math('SINE', t.math('MULTIPLY', r, 70.0)), ((0.2, 0.0), (0.5, 1.0)))
    studs = t.ramp(t.voronoi(28.0, rand=0.0).outputs['Distance'], ((0.22, 1.0), (0.3, 0.0)))
    inner = t.ramp(r, ((0.2, 1.0), (0.22, 0.0)))
    h = t.math('MAXIMUM', t.math('MULTIPLY', rings, t.math('SUBTRACT', 1.0, inner)), t.math('MULTIPLY', studs, inner))
    col = t.mixc(t.math('MULTIPLY', h, 0.6), C['iron'], (0.16, 0.15, 0.14))
    nrm = t.bump(h, 0.8, 0.004)
    return t.set(color=col, rough=t.ramp(h, ((0.0, 0.5), (1.0, 0.25))), normal=nrm, metal=0.6)


def mat_flat(name, col, rough=0.5, var=0.0):
    t = NT(name)
    c = t.mixc(t.attr_var(), tuple(x * (1 - var) for x in col), tuple(min(1, x * (1 + var)) for x in col)) if var else col
    return t.set(color=c, rough=rough)


def road_wear(m):
    """the kit's asphalt with the street's own wear over it: the wheels' paths darker and polished (the far crossing's
    tracks), and cracks along the edges of large wandering cells where a slow noise lets them"""
    m = m.copy()
    nt = m.node_tree
    b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    t = NT.__new__(NT)
    t.m, t.t = m, nt
    t.co = t.n('ShaderNodeNewGeometry').outputs['Position']
    sx = t.sep()
    wheels = None
    for w in (-2.05, -0.55, 0.55, 2.05):
        d = t.math('DIVIDE', t.math('SUBTRACT', sx.outputs['X'], w), 0.3)
        g = t.math('EXPONENT', t.math('MULTIPLY', t.math('MULTIPLY', d, d), -1.0))
        wheels = g if wheels is None else t.math('MAXIMUM', wheels, g)
    warp = t.noise(3.0, 2.0)
    sc = t.n('ShaderNodeVectorMath', operation='SCALE')
    t.link(warp.outputs['Color'], sc.inputs[0])
    sc.inputs['Scale'].default_value = 0.12
    mv = t.n('ShaderNodeVectorMath', operation='ADD')
    t.link(t.co, mv.inputs[0])
    t.link(sc.outputs[0], mv.inputs[1])
    ed = t.voronoi(0.9, 'DISTANCE_TO_EDGE', vec=mv.outputs[0])
    crack = t.math('MULTIPLY', t.ramp(ed.outputs['Distance'], ((0.0, 1.0), (0.012, 0.0))),
                   t.ramp(t.noise(0.25, 2.0).outputs['Fac'], ((0.52, 0.0), (0.6, 1.0))))
    k = t.math('MULTIPLY', t.math('SUBTRACT', 1.0, t.math('MULTIPLY', crack, 0.8)),
               t.math('SUBTRACT', 1.0, t.math('MULTIPLY', wheels, 0.35)))
    # the cross street, beyond the near kerb's line: matte like the near road, and lighter, as painted (measured: without
    # this it read (26, 24, 51) and (21, 23, 53) where the painting has (39, 36, 65) and (32, 33, 59), and the grazing sky
    # made a band of blue water of it from the railing)
    far = t.n('ShaderNodeMapRange', clamp=True)
    t.link(sx.outputs['Y'], far.inputs['Value'])
    far.inputs['From Min'].default_value, far.inputs['From Max'].default_value = DCN, DCN + 0.8
    tint = t.n('ShaderNodeMix', data_type='RGBA')
    tint.inputs['A'].default_value = (1, 1, 1, 1)
    tint.inputs['B'].default_value = CROSS_TINT + (1,)
    t.link(far.outputs['Result'], tint.inputs['Factor'])
    src = b.inputs['Base Color'].links[0].from_socket
    mul0 = t.n('ShaderNodeVectorMath', operation='MULTIPLY')
    t.link(src, mul0.inputs[0])
    t.link(tint.outputs['Result'], mul0.inputs[1])
    mul = t.n('ShaderNodeVectorMath', operation='SCALE')
    t.link(mul0.outputs['Vector'], mul.inputs[0])
    t.link(k, mul.inputs['Scale'])
    t.link(mul.outputs[0], b.inputs['Base Color'])
    if b.inputs['Roughness'].links:
        # (matte, as painted between the pools: its grain readable; the mirror is the pools')
        r = t.math('SUBTRACT', b.inputs['Roughness'].links[0].from_socket, t.math('MULTIPLY', wheels, 0.12))
        r = t.math('ADD', r, t.math('MULTIPLY', far.outputs['Result'], 0.4))      # (the cross street matte)
        t.link(t.math('ADD', r, 0.3, clamp=True), b.inputs['Roughness'])
    nrm = b.inputs['Normal'].links[0].from_socket if b.inputs['Normal'].links else None
    t.link(t.bump(t.math('SUBTRACT', 1.0, crack), 0.6, 0.006, normal=nrm), b.inputs['Normal'])
    b.inputs['Specular IOR Level'].default_value = 0.3        # (it mirrors the coral sky less: the painted road is navy)
    m.name = 'street_asphalt'
    return m


def materials():
    # (the kit reads an albedo under the walls' light; the road takes the sky's from above, warmer: cooled back to navy)
    # (calibrated on the assembled street against the poster: rendered / painted, channel by channel)
    road = tuple(c * k for c, k in zip(kit.albedo(BOX['road'], 0.8), (0.30, 0.6, 1.6)))
    cal = lambda box, k: tuple(min(0.8, c * w) for c, w in zip(kit.albedo(BOX[box]), k))
    return {                  # (the road a little less of a mirror than the kit's wet: the painted road stays navy)
        'asphalt': road_wear(kit.asphalt(road, wet=0.55, puddles=0.0)),
        'patch': kit.asphalt(kit.shade(road, 0.7), wet=0.45, puddles=0.0),
        'lane': kit.asphalt(kit.shade(road, 0.9), wet=0.5, puddles=0.0),
        'gutter': kit.concrete(kit.albedo(BOX['kerb'], 0.85), streaks=0.0),
        'granite': kit.stone(kit.albedo(BOX['kerb'])),
        # (measured in the assembled street: the left (23, 16, 21) against the painting's (26, 24, 36), now (25, 22, 35);
        #  the right (35, 28, 36), then (67, 56, 50), against (49, 43, 47); hence these factors over the first ones)
        # (then: the near left too light and blue, the right olive: the left a little darker and less blue, the right
        #  grey-violet and wet)
        'paver_l': kit.stone(cal('walk_l', (1.1, 3.0, 6.0)), tone=0.5, rough=0.45),
        'paver_r': kit.stone(cal('walk_r', (0.55, 0.72, 1.3)), tone=0.45, rough=0.3),
        'slab': kit.stone(kit.albedo(BOX['plaza']), rough=0.45),
        'bed': mat_flat('street_bed', C['bed'], 0.8),
        'paint': mat_paint(tuple(c * k for c, k in zip(kit.albedo(BOX['paint']), (0.62, 0.5, 0.62)))),   # (worn lilac grey)
        'water': mat_water(), 'iron': kit.rusty_metal('#2a2a2e'),
        'manhole': mat_manhole(), 'petal': mat_flat('street_petal', C['petal'], 0.55, 0.25),
        'leaf': kit.leaf('#3a3a22'), 'ground': kit.concrete(kit.shade(kit.albedo(BOX['kerb']), 0.7)),
    }


# ---------------------------------------------------------------- the pieces
def road(col, M):
    mb = MB()
    grid(mb, -GUT, GUT, YBACK, DCN, 26, int((DCN - YBACK) / 0.5), road_z)
    grid(mb, -XFAR, XFAR, DCN, DKF, 160, 21, lambda X, Y: road_z(np.zeros_like(X), Y) * 0.5)
    out = [mb.obj(col, 'street_road', M['asphalt'], smooth=True)]
    # the concrete gutters along the kerbs (their inner edge on the road's level, dipping 4 mm to the kerb's foot), cast
    # in 2 m lengths
    g = MB()
    for s in (-1, 1):
        x0, x1 = sorted((s * GUT, s * (KERB - CH / 2)))
        for y in np.arange(YBACK, DCN, 2.0):
            y1 = min(y + 2.0 - 0.006, DCN)
            zk = lambda x: -0.004 if abs(abs(x) - (KERB - CH / 2)) < 1e-6 else 0.0005
            g.add([(x0, y, zk(x0)), (x1, y, zk(x1)), (x1, y1, zk(x1)), (x0, y1, zk(x0))], [(0, 1, 2, 3)],
                  rng(int(y) + 50 * s).random())
    out.append(g.obj(col, 'street_gutters', M['gutter']))
    # a few patches of newer asphalt (cut and refilled over pipes), off the painting's lines
    p = MB()
    for x0, x1, y0, y1 in ((-1.3, 0.4, -6.0, -3.2), (0.9, 2.4, 3.0, 5.2), (-2.4, -0.6, 33.0, 36.5), (6.0, 11.0, 30.0, 31.6)):
        grid(p, x0, x1, y0, y1, 4, 4, lambda X, Y: road_z(X, Y) + 0.004)
    out.append(p.obj(col, 'street_patches', M['patch']))
    return out


def kerbs(col, M):
    """granite stones KL long, their arris chamfered, 4 mm joints, each a touch off true"""
    mb = MB()
    r = rng(1)
    prof = [(-CH / 2, -0.05), (-CH / 2, TR - CH), (CH / 2, TR), (KW, TR), (KW, -0.05)]   # (back from the face, z)

    def run(p0, p1, face):
        a, b = np.array(p0, float), np.array(p1, float)
        L = np.linalg.norm(b - a)
        t = (b - a) / L
        n = np.array(face, float)
        s = 0.0
        while s < L - 1e-6:
            e = min(s + KL, L)
            jz = r.normal(0, 0.0015)
            q0, q1 = a + t * s, a + t * max(s, e - 0.004)
            ring = lambda p: [(p[0] - n[0] * u, p[1] - n[1] * u, z + (jz if z > 0 else 0.0)) for u, z in prof]
            V = ring(q0) + ring(q1)
            k = len(prof)
            Fc = [(i, i + 1, k + i + 1, k + i) for i in range(k - 1)] + [tuple(range(k))[::-1], tuple(range(k, 2 * k))]
            mb.add(V, Fc, r.random())
            s = e
    run((-KERB, YBACK), (-KERB, DCN), (1, 0))
    run((KERB, YBACK), (KERB, DCN), (-1, 0))
    run((-XFAR, DCN), (-KERB - KW, DCN), (0, 1))
    run((KERB + KW, DCN), (XFAR, DCN), (0, 1))
    run((-XFAR, DKF), (XFAR, DKF), (0, -1))
    return [mb.obj(col, 'street_kerbs', M['granite'])]


CORNER = None       # ((x0, x1), (y0, y1)): the corner building's own pavers lie there (set by the scene before build())
CROSS_TINT = (4.6, 2.9, 1.3)   # (the cross street's asphalt over the road's, scene-linear)


def pavers(col, M):
    """the sidewalks' pavers, each its own stone (chamfered 4 mm, a touch off level), on a dark bed in the joints"""
    out = []
    r = rng(2)
    joint = 0.005

    def stone(mb, a0, a1, b0, b1, j=joint):
        box(mb, a0 + j / 2, a1 - j / 2, b0 + j / 2, b1 - j / 2, TR - 0.06, TR,
            r.random(), 0.004, (r.normal(0, 0.0012), r.normal(0, 0.0012), r.normal(0, 0.0008)))

    def field(x0, x1, y0, y1, w, l, bond, mb, along_y=True, j=joint):
        """rows w across, stones l along them, each row offset by bond x l (running bond), joints j"""
        if along_y:
            for i in range(int(math.ceil((x1 - x0) / w))):
                a0, a1 = x0 + i * w, min(x0 + (i + 1) * w, x1)
                pos = y0 - (i % 2) * bond * l
                while pos < y1:
                    b0, b1 = max(pos, y0), min(pos + l, y1)
                    if b1 - b0 > 0.02:
                        stone(mb, a0, a1, b0, b1, j)
                    pos += l
        else:
            for i in range(int(math.ceil((y1 - y0) / w))):
                b0, b1 = y0 + i * w, min(y0 + (i + 1) * w, y1)
                pos = x0 - (i % 2) * bond * l
                while pos < x1:
                    a0, a1 = max(pos, x0), min(pos + l, x1)
                    if a1 - a0 > 0.02:
                        stone(mb, a0, a1, b0, b1, j)
                    pos += l
    xb = KERB + KW
    L = MB()
    field(FRONT_L, -xb, YBACK, 23.7, 0.20, 0.45, 0.5, L)
    field(-14.0, -xb, 23.7, DCN - KW, 0.20, 0.45, 0.5, L, along_y=False)
    out.append(L.obj(col, 'street_sidewalk_l', M['paver_l']))
    R = MB()
    jr = 0.012                                       # (the right slabs' joints as painted: clear lines)
    if CORNER is None:
        field(xb, FRONT_R, YBACK, 26.9, 0.33, 0.60, 0.5, R, j=jr)
        field(xb, 14.0, 26.9, DCN - KW, 0.33, 0.60, 0.5, R, along_y=False, j=jr)
    else:                                            # (the corner's own pavers from x0: before them two rows of its size)
        (cx0, _), (cy0, cy1) = CORNER
        field(xb, FRONT_R, YBACK, cy0, 0.33, 0.60, 0.5, R, j=jr)
        field(xb, cx0, cy0, cy1, (cx0 - xb) / 2, 0.46, 0.5, R)
        field(xb, 14.0, cy1, DCN - KW, 0.33, 0.60, 0.5, R, along_y=False, j=jr)
    out.append(R.obj(col, 'street_sidewalk_r', M['paver_r']))
    P = MB()
    field(-14.0, 14.0, DKF + KW, DRAIL, 0.6, 0.6, 0.0, P, along_y=False)
    out.append(P.obj(col, 'street_plaza', M['slab']))
    bed = MB()
    for x0, x1, y0, y1 in ((FRONT_L, -xb, YBACK, DCN - KW), (-14.0, FRONT_L, 23.7, DCN - KW), (xb, FRONT_R, YBACK, DCN - KW),
                           (FRONT_R, 14.0, 26.9, DCN - KW), (-14.0, 14.0, DKF + KW, DRAIL)):
        grid(bed, x0, x1, y0, y1, 1, 1, lambda X, Y: np.full_like(X, TR - 0.012))
    out.append(bed.obj(col, 'street_joint_bed', M['bed']))
    return out


def surroundings(col, M):
    """the ground the painting never shows: the blocks behind the fronts (a little under the sidewalks), their back lanes,
    the ground beside the plaza and behind the eye"""
    g = MB()
    z = lambda X, Y: np.full_like(X, TR - 0.03)
    for x0, x1, y0, y1 in ((-XFAR, FRONT_L, YBACK - 10, DCN - KW), (FRONT_R, XFAR, YBACK - 10, DCN - KW),
                           (-XFAR, -14.0, DKF + KW, DRAIL), (14.0, XFAR, DKF + KW, DRAIL),
                           (-XFAR, XFAR, YBACK - 10, YBACK)):
        grid(g, x0, x1, y0, y1, 8, 8, z)
    out = [g.obj(col, 'street_ground', M['ground'])]
    ln = MB()
    for s in (-1, 1):
        a, b = sorted((s * LANES, s * (LANES + 2.5)))
        grid(ln, a, b, YBACK - 10, DCN - KW, 2, 40, lambda X, Y: np.full_like(X, TR - 0.028))
    out.append(ln.obj(col, 'street_back_lanes', M['lane']))
    # the belvedere's edge: a concrete parapet along the railing's line (the railing itself between x 604 and 770 of the
    # painting, X -4.7 to 3.7), its coping; a strip of low planting before it; beyond it the drop to the far city
    wall = MB()
    for a, b in ((-XFAR, -4.7), (3.7, XFAR)):
        for x in np.arange(a, b, 2.0):
            x1 = min(x + 2.0 - 0.01, b)
            box(wall, x, x1, DRAIL, DRAIL + 0.22, TR - 0.05, TR + 0.95, rng(int(x * 10) + 900).random(), 0.01)
            box(wall, x - 0.02, x1 + 0.02, DRAIL - 0.03, DRAIL + 0.25, TR + 0.95, TR + 1.02, 0.6, 0.008)
    out.append(wall.obj(col, 'street_parapet', M['gutter']))
    plant = MB()
    r = rng(950)
    for a, b in ((-14.0, -6.0), (5.0, 14.0)):
        for x in np.arange(a, b, 0.55):
            h = 0.35 + r.random() * 0.25
            box(plant, x, x + 0.5, DRAIL - 1.0, DRAIL - 0.1, TR, TR + h, r.random(), 0.06)
    box(plant, -14.0, -6.0, DRAIL - 1.05, DRAIL - 0.05, TR - 0.02, TR + 0.02, 0.5)
    box(plant, 5.0, 14.0, DRAIL - 1.05, DRAIL - 0.05, TR - 0.02, TR + 0.02, 0.5)
    out.append(plant.obj(col, 'street_planting', M['leaf']))
    return out


def mark(mb, x0, x1, y0, y1, nx=2, ny=8):
    """a painted line: its top PAINT_T over the road's surface (following its crown), and its sides"""
    grid(mb, x0, x1, y0, y1, nx, ny, lambda X, Y: road_z(X, Y) + PAINT_T)
    for (ax, ay), (bx, by) in (((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))):
        za, zb = float(road_z(ax, ay)), float(road_z(bx, by))
        mb.add([(ax, ay, za - 0.002), (bx, by, zb - 0.002), (bx, by, zb + PAINT_T), (ax, ay, za + PAINT_T)], [(0, 1, 2, 3)])


def paint(col, M):
    mb = MB()
    xc, hw, y0, y1 = STRIPES
    for x in xc:
        mark(mb, x - hw, x + hw, y0, y1)
    mark(mb, STOP[0], STOP[1], STOP[2], STOP[3], nx=8, ny=2)
    for a, b in EDGES[:2]:
        mark(mb, a, b, YBACK, EDGES[2], ny=int((EDGES[2] - YBACK) / 0.5))
    return [mb.obj(col, 'street_paint_lines', M['paint'])] + tomare(col, M)


def tomare(col, M):
    """止まれ: the painting's own letters (kit.letters_from_poster: traced from its pixels, set square on through its
    camera, painted and worn as the kit paints a road), laid over the road's crown 2.8 mm proud"""
    # (the painting's bluish grey, not a fresh white: its ink reads (89, 95, 136) to (105, 114, 155); at the box's albedo
    #  the lamp over it made it (190, 145, 147), then (126, 94, 131); with the lamp's pool dimmed, (49, 56, 94) against
    #  the box's (69, 74, 109): hence these factors)
    grey = tuple(c * f for c, f in zip(kit.albedo(TOMARE_INK), (0.2, 0.36, 0.62)))     # (then pale cyan: grey-lilac)
    ob = kit.letters_from_poster('tomare', colour=grey, mode='painted', coll=col, name='street_tomare')
    mw = ob.matrix_world.copy()
    inv = mw.inverted()
    for v in ob.data.vertices:
        w = mw @ v.co
        w.z = float(road_z(w.x, w.y)) + 0.0028           # (over the puddles' film, 1.5 mm)
        v.co = inv @ w
    ob['kind'] = ob.data['kind'] = 'solid'
    return [ob]


def grates(col, M):
    """the gutters' steel grates (0.45 x 0.16 m, eight bars over a dark sump), every 7.5 m on each side"""
    mb = MB()
    for s in (-1, 1):
        xc = s * (GUT + KERB - CH / 2) / 2
        for y in np.arange(YBACK + 3.0, DCN - 1.0, 7.5):
            x0, x1 = xc - 0.08, xc + 0.08
            box(mb, x0 - 0.012, x1 + 0.012, y - 0.012, y + 0.462, -0.03, 0.0, 0.5)
            box(mb, x0, x1, y, y + 0.45, -0.07, -0.05, 0.1)
            for k in range(8):
                yy = y + 0.02 + k * 0.0545
                box(mb, x0, x1, yy, yy + 0.022, -0.03, 0.001, 0.7)
    return [mb.obj(col, 'street_grates', M['iron'])]


def manholes(col, M):
    """cast covers (0.64 m in a 0.72 m frame), a few millimetres proud: one on the road just under the frame's foot, one on
    the cross street, one on the right sidewalk behind the eye"""
    out = []
    for i, (x, y, z) in enumerate(((-0.9, 4.4, None), (-6.5, 36.0, None), (3.9, -6.0, TR))):
        zz = (float(road_z(x, y)) if z is None else z) + 0.004
        mb = MB()
        n = 48
        R0, R1 = 0.32, 0.36
        ci = lambda R: [(R * math.cos(2 * math.pi * k / n), R * math.sin(2 * math.pi * k / n)) for k in range(n)]
        V = [(0.0, 0.0, zz)] + [(a, b, zz) for a, b in ci(R0)] + [(a, b, zz - 0.002) for a, b in ci(R1)] + \
            [(a, b, zz - 0.012) for a, b in ci(R1)]
        Fc = [(0, 1 + k, 1 + (k + 1) % n) for k in range(n)]
        Fc += [(1 + k, 1 + n + k, 1 + n + (k + 1) % n, 1 + (k + 1) % n) for k in range(n)]
        Fc += [(1 + n + k, 1 + 2 * n + k, 1 + 2 * n + (k + 1) % n, 1 + n + (k + 1) % n) for k in range(n)]
        mb.add(V, Fc)
        ob = mb.obj(col, 'street_manhole_%d' % i, M['manhole'])
        ob.location = (x, y, 0.0)
        out.append(ob)
    return out


# ---------------------------------------------------------------- the puddles: the painting's, contoured on the ground
def wet_field():
    img = bpy.data.images.load(os.path.join(ROOT, 'assets', 'wet.webp'), check_existing=True)
    w, h = img.size
    px = np.array(img.pixels[:], dtype=np.float32).reshape(h, w, 4)[::-1]
    bpy.data.images.remove(img)
    return px[..., 2], H - h                                     # (the puddles' channel, the image's first row)


def sample(B, y_top, u, v):
    """B (its rows from y_top) at image points (u, v), bilinear between the pixels' centres; 0 outside"""
    x, y = u - 0.5, v - 0.5 - y_top
    x0, y0 = np.floor(x).astype(int), np.floor(y).astype(int)
    fx, fy = x - x0, y - y0
    h, w = B.shape

    def at(yy, xx):
        ok = (yy >= 0) & (yy < h) & (xx >= 0) & (xx < w)
        return np.where(ok, B[np.clip(yy, 0, h - 1), np.clip(xx, 0, w - 1)], 0.0)
    return ((1 - fx) * (1 - fy) * at(y0, x0) + fx * (1 - fy) * at(y0, x0 + 1) + (1 - fx) * fy * at(y0 + 1, x0)
            + fx * fy * at(y0 + 1, x0 + 1))


def ragged(XX, YY, amp=0.05, cell=0.8, seed=7):
    """a smooth value noise on the ground (cells of `cell` m), amp about: a puddle's edge wanders, never a traced line"""
    r = rng(seed)
    gx = np.floor(XX / cell).astype(int)
    gy = np.floor(YY / cell).astype(int)
    fx, fy = XX / cell - gx, YY / cell - gy
    fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    x0, y0 = gx.min(), gy.min()
    G = r.random((gy.max() - y0 + 2, gx.max() - x0 + 2))
    a, b = gy - y0, gx - x0
    v = (G[a, b] * (1 - fx) * (1 - fy) + G[a, b + 1] * fx * (1 - fy) + G[a + 1, b] * (1 - fx) * fy + G[a + 1, b + 1] * fx * fy)
    return amp * (v - 0.5) * 2


def soften(val, rx, ry):
    """a box blur (2 rx + 1 cells across, 2 ry + 1 along): the painted pixel rows' steps, far off, rounded"""
    def blur(a, r, axis):
        c = np.cumsum(np.pad(a, [(r + 1, r) if k == axis else (0, 0) for k in range(2)], mode='edge'), axis)
        n = a.shape[axis]
        hi = np.take(c, np.arange(2 * r + 1, 2 * r + 1 + n), axis)
        lo = np.take(c, np.arange(0, n), axis)
        return (hi - lo) / (2 * r + 1)
    return blur(blur(val, rx, 1), ry, 0)


def contour(mb, xs, ys, val, zf, level=0.5):
    """the region val > level of a grid (val[j, i] at (xs[i], ys[j])) as polygons cell by cell (marching squares: each
    cell's corners inside and the crossings on its edges, in order), at heights zf(X, Y)"""
    inside = val > level
    cells = np.argwhere(inside[:-1, :-1] | inside[1:, :-1] | inside[:-1, 1:] | inside[1:, 1:])
    for j, i in cells:
        corners = ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))
        poly, wv = [], []
        for k in range(4):
            (ai, aj), (bi, bj) = corners[k], corners[(k + 1) % 4]
            va, vb = val[aj, ai], val[bj, bi]
            if va > level:
                poly.append((xs[ai], ys[aj]))
                wv.append(min(1.0, (va - level) / 0.3))
            if (va > level) != (vb > level):
                t = (level - va) / (vb - va)
                poly.append((xs[ai] + t * (xs[bi] - xs[ai]), ys[aj] + t * (ys[bj] - ys[aj])))
                wv.append(0.0)
        if len(poly) >= 3:
            P = np.array(poly)
            Z = zf(P[:, 0], P[:, 1])
            mb.add([(x, y, z) for (x, y), z in zip(P, Z)], [tuple(range(len(poly)))], wet=wv)


def puddles(col, M):
    """the water: a few thin pools where the painting's map of puddles is wettest, broken up"""
    B, y_top = wet_field()
    water = MB()
    step = 0.035
    for x0, x1, G, zf in ((-GUT + 0.02, GUT - 0.02, 0.0, lambda X, Y: road_z(X, Y) + 0.0015),
                          (KERB + KW + 0.02, FRONT_R, TR, lambda X, Y: np.full_like(X, TR + 0.0045)),
                          (FRONT_L, -KERB - KW - 0.02, TR, lambda X, Y: np.full_like(X, TR + 0.0045))):
        xs = np.arange(x0, x1 + 1e-9, step)
        ys = np.arange(6.0, DCN - 0.3, step)
        XX, YY = np.meshgrid(xs, ys)
        val = soften(sample(B, y_top, PPX + F * XX / YY, PPY + F * (EYE - G) / YY), 2, 5) + ragged(XX, YY)
        # (the pools: where the painting's map is wettest, broken up at a hand's width, small and many as painted)
        contour(water, xs, ys, val + ragged(XX, YY, 0.24, 0.16, 11), zf, level=0.74)
    xs = np.arange(-12.0, 12.0, 0.06)
    ys = np.arange(DCN + 0.1, DKF - 0.1, 0.06)
    XX, YY = np.meshgrid(xs, ys)
    val = soften(sample(B, y_top, PPX + F * XX / YY, PPY + F * EYE / YY), 2, 4) + ragged(XX, YY, seed=8)
    # (the cross street is a few rows of the painting: its map, stretched over 15 m, would make lakes of it)
    contour(water, xs, ys, val + ragged(XX, YY, 0.24, 0.16, 12), lambda X, Y: np.full_like(X, 0.0015), level=0.92)
    w = water.obj(col, 'street_puddles', M['water'])
    w.visible_shadow = False                                   # (a film of water shades nothing under it)
    # (no damp layer any more over the rest: smooth and glossy, it read as purple oil with wavy edges; between the pools
    #  the painting's asphalt is matte, its grain readable)
    return [w]


# ---------------------------------------------------------------- what has fallen: the cherry's petals, the tree's leaves
def surface_z(x, y):
    if DCN <= y < DKF:
        return 0.0
    if y >= DKF or abs(x) >= KERB:
        return TR
    return float(road_z(x, y))


def scatter(col, M):
    r = rng(5)
    pet = MB()
    n = 2600
    # blown down from the cherry past the end houses: thick on the plaza and the cross street, thinner down the street,
    # gathered along the kerbs
    ys = 52.0 - r.exponential(9.0, n)
    side = np.sign(r.normal(0, 1, n))
    xs = np.where(r.random(n) < 0.55, r.normal(0, 6.0, n), side * (KERB - 0.05 - r.exponential(0.12, n)))
    for x, y in zip(xs, ys):
        if not (YBACK < y < DRAIL) or abs(x) > XFAR or (23.0 < y < DCN and abs(x) > 6):
            continue
        z = surface_z(x, y) + 0.001
        a = r.uniform(0, math.pi)
        s = r.uniform(0.008, 0.013)
        c, si = math.cos(a), math.sin(a)
        lift = r.uniform(0, 0.003)
        pts = [(-s, -0.7 * s), (s, -0.7 * s), (s * 1.1, 0.7 * s), (-s * 0.9, 0.8 * s)]
        V = [(x + px * c - py * si, y + px * si + py * c, z + (lift if k in (1, 2) else 0)) for k, (px, py) in enumerate(pts)]
        pet.add(V, [(0, 1, 2, 3)], r.random())
    out = [pet.obj(col, 'street_petals', M['petal'])]
    lf = MB()
    for k in range(260):
        x, y = r.normal(-4.3, 0.8), r.normal(7.5, 1.8)
        if abs(x) < KERB + 0.05 and r.random() < 0.6:
            continue
        z = surface_z(x, y) + 0.001
        a = r.uniform(0, math.tau)
        s = r.uniform(0.018, 0.03)
        c, si = math.cos(a), math.sin(a)
        pts = [(-s, 0), (0, -0.45 * s), (s, 0), (0, 0.45 * s)]
        V = [(x + px * c - py * si, y + px * si + py * c, z + (0.004 if i in (0, 2) else 0)) for i, (px, py) in enumerate(pts)]
        lf.add(V, [(0, 1, 2, 3)], r.random())
    out.append(lf.obj(col, 'street_leaves', M['leaf']))
    return out


def build(collection):
    M = materials()
    objs = []
    for f in (road, kerbs, pavers, surroundings, paint, grates, manholes, puddles, scatter):
        objs += f(collection, M)
    return objs


def light_links(scene):
    """after kit.evening_light(): its low afterglow left off the road (its glare on the wet asphalt turned the whole road
    coral; the painted road is navy, its light the shops' and the lamp's in the puddles)"""
    sun = bpy.data.objects.get('afterglow')
    if sun is None:
        return
    ex = bpy.data.collections.get('street_no_afterglow') or bpy.data.collections.new('street_no_afterglow')
    for name in ('street_road', 'street_patches', 'street_back_lanes', 'street_puddles'):
        ob = bpy.data.objects.get(name)
        if ob is not None and ob.name not in ex.objects:
            ex.objects.link(ob)
    sun.light_linking.receiver_collection = ex
    for co in ex.collection_objects:
        co.light_linking.link_state = 'EXCLUDE'
    lamp_pool(LAMP_POOL)


LAMP_POOL = 0.2     # (the share of the street lamp's light the road takes: measured, the whole of it made the near road
                    #  (56, 44, 73) where the painting keeps it at (33, 31, 51); without it (24, 22, 46))


def lamp_pool(share, lamp='p_lamp'):
    """the street lamp's pool on the road dimmed as painted: the lamp itself kept off the road, the road, its paint and
    its pools lit instead by a copy of it at `share` of its power (light linking, both ways)"""
    src = bpy.data.objects.get(lamp)
    if src is None or src.type != 'LIGHT':
        return None
    names = [n for n in ('street_road', 'street_patches', 'street_paint_lines', 'street_tomare', 'street_puddles')
             if n in bpy.data.objects]
    off = bpy.data.collections.get('street_lamp_off') or bpy.data.collections.new('street_lamp_off')
    on = bpy.data.collections.get('street_lamp_pool') or bpy.data.collections.new('street_lamp_pool')
    for n in names:
        for c in (off, on):
            if n not in c.objects:
                c.objects.link(bpy.data.objects[n])
    src.light_linking.receiver_collection = off
    for co in off.collection_objects:
        co.light_linking.link_state = 'EXCLUDE'
    pool = bpy.data.objects.get('street_lamp_pool')
    if pool is None:
        pool = src.copy()
        pool.data = src.data.copy()
        pool.name = pool.data.name = 'street_lamp_pool'
        for c in src.users_collection:
            c.objects.link(pool)
    pool.data.energy = src.data.energy * share
    pool.light_linking.receiver_collection = on
    for co in on.collection_objects:
        co.light_linking.link_state = 'INCLUDE'
    return pool


# ---------------------------------------------------------------- the proofs (the kit's camera, evening and shots)
VIEWS = {                     # name: (eye, the point looked at, lens mm)
    'tomare': ((0.3, 4.0, 0.55), (0.0, 13.0, 0.0), 24),
    'kerb_right': ((3.9, 5.5, 1.5), (2.4, 12.0, 0.0), 24),
    'crossing': ((-0.5, 18.5, 3.2), (0.0, 25.0, 0.0), 22),
    'cross_street': ((-3.0, 33.0, 1.6), (-20.0, 36.0, 0.3), 26),
    'behind': ((0.6, -9.0, 1.6), (0.0, 20.0, 0.6), 24),
    'manhole': ((-0.4, 2.3, 1.1), (-0.9, 4.4, 0.0), 30),
    'plaza': ((1.0, 39.0, 1.3), (-2.0, 50.0, 0.2), 26),
}


def export(path, objs):
    bpy.ops.object.select_all(action='DESELECT')
    for ob in objs:
        ob.select_set(True)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    # (the shapes, compressed: the materials are procedural and stay in Blender; tools/world/scene.py builds from this file)
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', export_yup=True, export_extras=True, use_selection=True,
                              export_cameras=False, export_lights=False, export_animations=False, export_normals=False,
                              export_texcoords=False, export_draco_mesh_compression_enable=True,
                              export_draco_mesh_compression_level=7)


def main():
    a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    opt = lambda k, d: a[a.index(k) + 1] if k in a else d
    render = opt('--render', None)
    scene = kit.new_scene()
    col = bpy.data.collections.new('street')
    scene.collection.children.link(col)
    objs = build(col)
    if '--no-export' not in a:
        export(os.path.join(ROOT, 'assets', 'world_parts', 'street.glb'), objs)
    if not render:
        return
    os.makedirs(render, exist_ok=True)
    kit.evening_light()
    light_links(scene)
    samples = int(opt('--samples', '64'))
    views = opt('--views', 'front,' + ','.join(VIEWS)).split(',')
    if 'front' in views:
        kit.render_proofs(objs, render, (0, 600, 1456, 816), only={'front'}, ground=False)
    for name in views:
        if name in VIEWS:
            eye, target, lens = VIEWS[name]
            kit.shot(os.path.join(render, 'view_%s.png' % name), kit.view_camera(eye, target, lens), (960, 540),
                     samples=samples)
    n = int(opt('--frames', '0'))
    if n < 2:
        return
    frames = os.path.join(render, 'fly')
    os.makedirs(frames, exist_ok=True)
    for k in range(n):
        t = k / (n - 1)
        s = t * t * (3 - 2 * t)
        eye = (0.5 * math.sin(math.pi * t), 1.0 + 18.0 * s, 1.2 - 0.5 * math.sin(math.pi * t))
        yaw = math.radians(16 * math.sin(2 * math.pi * t))
        look = (eye[0] - 8 * math.sin(yaw), eye[1] + 8 * math.cos(yaw), 0.4)
        kit.shot(os.path.join(frames, 'f_%03d.png' % k), kit.view_camera(eye, look, 24), (640, 360),
                 samples=max(12, samples // 4))
    os.system('ffmpeg -y -loglevel error -framerate 12 -i "%s/f_%%03d.png" -movflags faststart -pix_fmt yuv420p '
              '-c:v libx264 -crf 18 "%s/flyover.mp4"' % (frames, render))


if __name__ == '__main__':
    main()
