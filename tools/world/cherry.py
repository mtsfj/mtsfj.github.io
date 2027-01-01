"""The big cherry tree in blossom behind the street's end, as a real 3D tree (Blender 5.3, headless).

    blender -b --factory-startup -P tools/world/cherry.py -- [--render DIR] [--fast] [--no-video]

builds the tree, exports assets/world_parts/cherry.glb (metres, three.js axes: the eye at (0, 1.41, 0) looking along -Z,
road y = 0) and with --render writes DIR/front.png (the painting's camera, 1456 x 816), DIR/front_snow.png (the snow
day), DIR/compare.png (the render's crop beside the painting's, x2) and DIR/orbit.mp4 (10 s, the camera circling it).

What it is. The painter's sakura stands ~55 m ahead, right of the street's end, behind the houses there: its crown from
column ~770 to past the right-hand building, from row 66 to ~480 (assets/fuji_tree.webp at (376, 66), its lowest lobe in
assets/fuji_night.webp), so at that depth a tree ~33 m high and ~24 m wide: an old giant with a short trunk forking at
~10 m into great limbs that spread in flat tiers of blossom.

How it is made (no picture of the painting on it: geometry and plain materials):
- the crown's volume: every pixel of the painted crown (its alpha) and, where the street's buildings hide it (the city
  layer's alpha), a dome continuing it, cast back into the scene between ~46 and ~64 m: thick in the middle of the
  silhouette, thin at its edge (an erosion depth), so the crown is a rounded 3D mass that the camera sees exactly as painted;
- the branches: grown by space colonisation toward points scattered in that volume (from the trunk's fork), smoothed,
  their radii by the pipe model (r^2.5 of a fork = the sum of its limbs'), made into tubes (rings along each limb);
- the blossom: lumpy flattened clusters (6 shapes, displaced spheres) at the twigs' ends, then more where the painted
  crown is not yet covered as seen from the camera, none whose centre would show in the painted sky; shared meshes,
  exported as GPU instances (EXT_mesh_gpu_instancing);
- snow (the snow day): white caps on the blossom clusters and on the limbs' upper sides, under 'cherry_snow' (extras
  weather = snow: shown only on a snow day);
- colours sampled from the painting (fuji_tree.webp's percentiles): bark (52, 35, 48), blossom light / mid / deep.
"""
import bpy, bmesh, math, os, random, sys
import numpy as np
from mathutils import Vector, Matrix, kdtree, noise

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _scene as S
import kit

DEPTH = 55.0          # the crown's middle, m ahead of the eye
HALF_DEPTH = 10.5     # the crown's half thickness along the view, at its thickest
TRUNK_PX = 968.0      # the trunk's column (fuji_tree.webp: x 590-600 at (376, 66))
SEED = 7


# ---------------------------------------------------------------- the painted crown, in scene pixels

def crown_masks():
    """(visible, hidden): the painted crown's pixels, and the pixels where buildings hide where it would continue."""
    vis = np.zeros((S.H, S.W), bool)
    t = S.load_rgba('assets/fuji_tree.webp')
    h = min(640, S.H - 66)
    vis[66:66 + h, 376:1016] |= t[:h, :, 3] > 0.5
    fr = S.load_rgba('assets/fuji_front.webp')
    vis[66:66 + h, 376:1016] |= fr[:h, :, 3] > 0.5
    fn = S.load_rgba('assets/fuji_night.webp')[:h]
    r, g = fn[..., 0], fn[..., 1]
    pink = (fn[..., 3] > 0.5) & (r - g > 0.16) & (r > 0.40)
    pink[:, :390] = False
    pink[:290, :] = False
    pink[425:, :] = False
    vis[66:66 + h, 376:1016] |= pink
    vis[:, :760] = False
    city = S.load_rgba('assets/layer_city_off.webp')[..., 3] > 0.5
    vis &= ~city
    # where the street hides it: a dome continuing the crown to the right of the buildings' edge and below the roofs
    yy, xx = np.mgrid[0:S.H, 0:S.W]
    top = 66 + np.where(xx > 1010, 330.0 * ((xx - 1010) / 160.0) ** 2, 0.0)
    bottom = np.where(xx < 900, 492.0, 500.0 - np.clip(xx - 1060, 0, None) * 0.9)
    hid = city & (xx >= 800) & (xx <= 1185) & (yy >= top) & (yy <= bottom)
    # (keep the hidden part touching the visible crown's rows: no crown in the building's lit windows' height alone)
    return vis, hid


def erode_depth(m, n):
    """How many 4-neighbour erosions each pixel survives (0..n): its distance in from the edge."""
    d = np.zeros(m.shape, np.int16)
    cur = m.copy()
    for i in range(n):
        d += cur
        c = cur.copy()
        c[1:, :] &= cur[:-1, :]; c[:-1, :] &= cur[1:, :]
        c[:, 1:] &= cur[:, :-1]; c[:, :-1] &= cur[:, 1:]
        cur = c
        if not cur.any():
            break
    return d


def half_depth(e):
    return HALF_DEPTH * np.sqrt(np.clip(e / 70.0, 0.0, 1.0)) + 0.6


# ---------------------------------------------------------------- the branches: space colonisation

def grow(points, root_chain, rng, root_parent=None):
    """Space colonisation: nodes [Vector], parent [int], from the trunk's chain toward the attraction points."""
    nodes = list(root_chain)
    parent = list(root_parent) if root_parent else [-1] + list(range(len(root_chain) - 1))
    alive = list(points)
    DI, DK, STEP = 6.5, 1.05, 0.55
    up = Vector((0, 0, 1))
    for it in range(260):
        if not alive:
            break
        kd = kdtree.KDTree(len(nodes))
        for i, p in enumerate(nodes):
            kd.insert(p, i)
        kd.balance()
        pull = {}
        keep = []
        for a in alive:
            co, i, dist = kd.find(a)
            if dist < DK:
                continue
            keep.append(a)
            if dist < DI:
                v = (a - nodes[i]).normalized()
                pull[i] = pull.get(i, Vector()) + v
        alive = keep
        if not pull:
            break
        for i, v in pull.items():
            # a light pull outward and up (a sakura's limbs spread, then rise at their ends)
            d = (v.normalized() + up * 0.10).normalized()
            q = nodes[i] + d * STEP
            if len(nodes) > 1 and any((q - nodes[j]).length < STEP * 0.3 for j in (len(nodes) - 1,)):
                continue
            nodes.append(q)
            parent.append(i)
    return nodes, parent


def smooth(nodes, parent, fixed, it=3):
    kids = [[] for _ in nodes]
    for i, p in enumerate(parent):
        if p >= 0:
            kids[p].append(i)
    for _ in range(it):
        new = list(nodes)
        for i, p in enumerate(parent):
            if i < fixed or p < 0:
                continue
            nb = [nodes[p]] + [nodes[k] for k in kids[i]]
            avg = sum(nb, Vector()) / len(nb)
            new[i] = nodes[i].lerp(avg, 0.5)
        nodes = new
    return nodes, kids


def radii(parent, kids):
    n = len(parent)
    r = [0.0] * n
    order = sorted(range(n), key=lambda i: -i)   # children have larger indices than parents
    for i in order:
        if not kids[i]:
            r[i] = 0.016
        else:
            r[i] = sum(r[k] ** 2.5 for k in kids[i]) ** (1 / 2.5)
    return r


def resample(pts, rs, step):
    """Finer rings along a thick limb (its bark's fissures need them): Catmull-Rom between the nodes."""
    out_p, out_r = [pts[0]], [rs[0]]
    for j in range(len(pts) - 1):
        p0, p1 = pts[max(0, j - 1)], pts[j]
        p2, p3 = pts[j + 1], pts[min(len(pts) - 1, j + 2)]
        n = max(1, int((p2 - p1).length / step))
        for k in range(1, n + 1):
            t = k / n
            t2, t3 = t * t, t * t * t
            q = 0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t3)
            out_p.append(q)
            out_r.append(rs[j] + (rs[j + 1] - rs[j]) * t)
    return out_p, out_r


def bark_colour(p, k):
    """The bark's colour at a point (the painting's bark (52, 35, 48) under the dusk light, as albedo): dark purple-brown,
    sakura's horizontal lenticel bands lighter, a grey-green lichen here and there."""
    n = noise.noise(p * 1.7)
    band = 0.5 + 0.5 * math.sin(p.z * 9.0 + 2.0 * noise.noise(p * 0.6))
    lich = max(0.0, noise.noise(p * 0.45 + Vector((7, 3, 1))) - 0.25) * 1.6
    base = Vector((0.050, 0.030, 0.040)) * (1.0 + 0.45 * n)
    base = base.lerp(Vector((0.17, 0.13, 0.13)), 0.55 * band ** 8)
    base = base.lerp(Vector((0.070, 0.075, 0.060)), min(0.4, lich))
    return (base.x, base.y, base.z, 1.0)


def tube_mesh(nodes, parent, kids, rad, name):
    """Tubes along the limbs: each chain follows its thickest child; other children start their own chain. Thick limbs get
    finer rings, more sides, and the bark's fissures (ridged noise stretched along the limb) in their geometry."""
    bm = bmesh.new()
    cl = bm.loops.layers.color.new('Col')
    vcol = {}

    def chain_from(start):
        ch = [start]
        i = start
        while kids[i]:
            k = max(kids[i], key=lambda c: rad[c])
            ch.append(k)
            i = k
        return ch

    starts = [0]
    while starts:
        s = starts.pop()
        ch = chain_from(s)
        pts = ([nodes[parent[s]]] if parent[s] >= 0 else []) + [nodes[i] for i in ch]
        rs = ([min(rad[s] * 1.05, rad[parent[s]])] if parent[s] >= 0 else []) + [rad[i] for i in ch]
        for i in ch:
            for k in kids[i]:
                if k not in ch:
                    starts.append(k)
        if len(pts) < 2:
            continue
        r0 = rs[0]
        if r0 > 0.1:
            pts, rs = resample(pts, rs, 0.12 if r0 > 0.4 else 0.3)
        sides = 32 if r0 > 0.5 else 18 if r0 > 0.25 else 10 if r0 > 0.1 else 7 if r0 > 0.05 else 5
        t0 = (pts[1] - pts[0]).normalized()
        nrm = t0.orthogonal().normalized()
        rings = []
        along = 0.0
        for j, p in enumerate(pts):
            if j == 0:
                t = t0
            elif j == len(pts) - 1:
                t = (pts[j] - pts[j - 1]).normalized()
            else:
                t = (pts[j + 1] - pts[j - 1]).normalized()
            if j:
                along += (pts[j] - pts[j - 1]).length
            nrm = (nrm - t * nrm.dot(t)).normalized()
            bin_ = t.cross(nrm)
            rr = rs[j]
            if s == 0 and along < 2.2:   # the trunk's foot flares into its roots
                rr *= 1.0 + 0.6 * (1 - along / 2.2) ** 2
            ring = []
            for k in range(sides):
                a = 2 * math.pi * k / sides
                d = nrm * math.cos(a) + bin_ * math.sin(a)
                wob = 1.0
                if rr > 0.07:
                    q = Vector((math.cos(a) * 1.4 * rr / 0.1, math.sin(a) * 1.4 * rr / 0.1, along * 1.1)) + Vector((s % 97, 0, 0))
                    fis = 1.0 - min(1.0, 1.6 * abs(noise.noise(q * Vector((1.0, 1.0, 0.45)))))   # ridged: the bark plates
                    fine = noise.noise(q * 3.0)
                    amp = 0.13 if rr > 0.3 else 0.08
                    wob = 1.0 + amp * (fis - 0.72) + 0.03 * fine + 0.06 * noise.noise(p * 0.8 + Vector((k * 0.3, 0, 0)))
                    if rr > 0.3:   # an old trunk's burls and twisted ribs
                        wob += 0.16 * noise.noise(Vector((math.cos(a + along * 0.35) * 1.3, math.sin(a + along * 0.35) * 1.3, along * 0.55)))
                v = bm.verts.new(p + d * rr * wob)
                vcol[v] = bark_colour(p + d * rr, k)
                ring.append(v)
            rings.append(ring)
        for a, b in zip(rings[:-1], rings[1:]):
            for k in range(sides):
                f = bm.faces.new((a[k], a[(k + 1) % sides], b[(k + 1) % sides], b[k]))
                for lp in f.loops:
                    lp[cl] = vcol[lp.vert]
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    return me


# ---------------------------------------------------------------- the blossom

def core_point(d, seed):
    """The cluster's core surface along unit direction d: a lumpy, flattened blob (blossom hangs in tiers)."""
    off = Vector((seed * 13.1, seed * 7.7, seed * 3.3))
    s = 1.0 + 0.20 * noise.noise(d * 1.3 + off) + 0.12 * noise.noise(d * 4.2 + off * 2)
    q = d * s * 0.78
    q.z *= 0.62 if q.z > 0 else 0.42
    return q


def core_mesh(name, seed):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1.0)
    for v in bm.verts:
        v.co = core_point(v.co.normalized(), seed)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    return me


def flowers_mesh(name, seed, tint, n=110, spread=(0.95, 1.35)):
    """The cluster's flowers: n five-petalled blossoms on the core's surface (more on its top and sides), each a cupped
    star of notched petals round a small darker eye, each a slightly different pink (vertex colours)."""
    rng = random.Random(seed * 101 + sum(map(ord, tint)))
    bm = bmesh.new()
    cl = bm.loops.layers.color.new('Col')
    lo, hi = TINTS[tint]
    golden = math.pi * (3 - math.sqrt(5))
    for i in range(n):
        z = 1 - 2 * (i + 0.5) / n
        rr = math.sqrt(max(0.0, 1 - z * z))
        th = golden * i + rng.uniform(-0.3, 0.3)
        d = Vector((rr * math.cos(th), rr * math.sin(th), z)).normalized()
        c = core_point(d, seed)
        nrm = (c.normalized() + Vector((0, 0, 0.5))).normalized()
        c = c * rng.uniform(*spread)
        c.z *= 0.75
        u = nrm.orthogonal().normalized()
        w = nrm.cross(u)
        size = rng.uniform(0.20, 0.30)
        rot = rng.uniform(0, 2 * math.pi)
        f = rng.random()
        col = tuple(lo[k] + (hi[k] - lo[k]) * f for k in range(3)) + (1.0,)
        eye = (col[0] * 0.85, col[1] * 0.70, col[2] * 0.75, 1.0)
        centre = bm.verts.new(c + nrm * 0.004)
        for k in range(5):
            a0 = rot + 2 * math.pi * k / 5
            def at(a, r, lift):
                return c + (u * math.cos(a) + w * math.sin(a)) * r * size + nrm * lift * size
            # a petal: from the eye, widening, its tip notched (two lobes), cupped up
            v_base1 = bm.verts.new(at(a0 - 0.18, 0.18, 0.05))
            v_base2 = bm.verts.new(at(a0 + 0.18, 0.18, 0.05))
            v_side1 = bm.verts.new(at(a0 - 0.42, 0.72, 0.22))
            v_side2 = bm.verts.new(at(a0 + 0.42, 0.72, 0.22))
            v_tip1 = bm.verts.new(at(a0 - 0.14, 1.0, 0.34))
            v_notch = bm.verts.new(at(a0, 0.86, 0.30))
            v_tip2 = bm.verts.new(at(a0 + 0.14, 1.0, 0.34))
            for tri, cc in (((centre, v_base1, v_base2), eye), ((v_base1, v_side1, v_notch), col),
                            ((v_base1, v_notch, v_base2), col), ((v_base2, v_notch, v_side2), col),
                            ((v_side1, v_tip1, v_notch), col), ((v_notch, v_tip2, v_side2), col)):
                fc = bm.faces.new(tri)
                for lp in fc.loops:
                    lp[cl] = cc
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    return me


def petal_mesh(name, seed):
    """A fallen petal: a small notched oval, slightly curled."""
    rng = random.Random(seed)
    bm = bmesh.new()
    pts = [(0, 0), (-0.45, 0.35), (-0.40, 0.85), (-0.12, 1.0), (0, 0.9), (0.12, 1.0), (0.40, 0.85), (0.45, 0.35)]
    s = 0.018
    vs = [bm.verts.new((x * s, y * s, 0.15 * s * (x * x) * 4 + rng.uniform(0, 0.002))) for x, y in pts]
    bm.faces.new(vs)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    return me


def cap_mesh(seed, name):
    """Snow on a cluster: a crust over the core's upper side."""
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1.0)
    for v in bm.verts:
        d = v.co.normalized()
        v.co = core_point(d, seed) * 2.3 + Vector((0, 0, 0.12))
    kill = [f for f in bm.faces if f.calc_center_median().z < 0.30]
    bmesh.ops.delete(bm, geom=kill, context='FACES')
    for v in bm.verts:
        v.co.z += 0.04 * noise.noise(v.co * 6.0)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    return me


def material(name, rgb, rough=0.8, sheen=0.0, sss=0.0, vcol=False, bump=0.0, bump_scale=8.0):
    """A Principled material: its base colour (or the mesh's colour attribute: exported as COLOR_0), and for the render a
    procedural bump (not in the glTF)."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = S.srgb(*rgb)
    b.inputs['Roughness'].default_value = rough
    if sheen:
        b.inputs['Sheen Weight'].default_value = sheen
        b.inputs['Sheen Tint'].default_value = (1.0, 0.85, 0.9, 1.0)
    if sss:
        b.inputs['Subsurface Weight'].default_value = sss
        b.inputs['Subsurface Radius'].default_value = (0.5, 0.2, 0.25)
        b.inputs['Subsurface Scale'].default_value = 0.01
    if vcol:
        ca = nt.nodes.new('ShaderNodeVertexColor')
        ca.layer_name = 'Col'
        nt.links.new(ca.outputs['Color'], b.inputs['Base Color'])
    if bump:
        tc = nt.nodes.new('ShaderNodeTexCoord')
        tex = nt.nodes.new('ShaderNodeTexNoise')
        tex.inputs['Scale'].default_value = bump_scale
        tex.inputs['Detail'].default_value = 8.0
        tex.inputs['Roughness'].default_value = 0.65
        bp = nt.nodes.new('ShaderNodeBump')
        bp.inputs['Strength'].default_value = bump
        nt.links.new(tc.outputs['Object'], tex.inputs['Vector'])
        nt.links.new(tex.outputs['Fac'], bp.inputs['Height'])
        nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    return m


# the blossom's pinks (linear, as albedo): sampled from the painting's crown (fuji_tree.webp, light (226, 108, 118) to
# deep (101, 59, 86)) and brought to the albedo that gives them back under the dusk light; four families, each a range
TINTS = {'white': ((0.86, 0.56, 0.64), (0.93, 0.66, 0.74)),
         'light': ((0.80, 0.42, 0.54), (0.88, 0.52, 0.62)),
         'mid': ((0.62, 0.32, 0.52), (0.72, 0.40, 0.60)),
         'deep': ((0.42, 0.22, 0.44), (0.52, 0.28, 0.52))}
CORE = {'white': (225, 150, 170), 'light': (210, 125, 150), 'mid': (185, 100, 140), 'deep': (150, 80, 130)}
SNOW = (236, 236, 246)
PETAL_GLOW = 0.38
GROUND = (74, 66, 60)


def ground_height(X, Y, cx, cy):
    d = math.hypot(X - cx, Y - cy)
    return -0.3 + 0.28 * math.exp(-(d / 3.0) ** 2) + 0.07 * noise.noise(Vector((X, Y, 0)) * 0.35)


def build(col, rng=None):
    rng = rng or random.Random(SEED)
    np.random.seed(SEED)
    vis, hid = crown_masks()
    allowed = vis | hid
    e = erode_depth(allowed, 70)

    # attraction points in the crown's volume
    ys, xs = np.nonzero((e >= 3) & allowed)
    w = np.where(vis[ys, xs], 1.0, 0.55)
    w /= w.sum()
    pick = np.random.choice(len(xs), 4200, p=w)
    pts = []
    for j in pick:
        x, y = xs[j] + np.random.rand() - 0.5, ys[j] + np.random.rand() - 0.5
        hd = half_depth(e[ys[j], xs[j]]) * (1.0 + 0.45 * np.clip((y - 250) / 230.0, 0, 1))   # the low tiers spread wider
        u = 2 * np.random.rand() - 1
        # lobes: the crown's depth swells and falls by tiers and masses (not an ovoid), more behind than in front
        lob = 0.55 + 0.9 * max(0.0, noise.noise(Vector((x / 60.0, y / 45.0, 1.0 if u > 0 else 7.0))) + 0.35)
        D = DEPTH + hd * u * lob
        pts.append(S.ray_point(x, y, D))
    # the painter's own limbs: his dark strokes inside the crown draw them; points along them, near the crown's middle
    # depth, so the main limbs grow where he drew them
    post0 = S.load_rgba('assets/poster_settled.webp')
    lum = post0[..., :3].mean(2)
    limb = vis & (lum < 0.26) & (erode_depth(vis, 4) >= 3)
    ly, lx = np.nonzero(limb)
    for j in np.random.choice(len(lx), min(2400, len(lx)), replace=False):
        D = DEPTH + 2.5 * (2 * np.random.rand() - 1)
        pts.append(S.ray_point(lx[j] + np.random.rand() - 0.5, ly[j] + np.random.rand() - 0.5, D))
    print('cherry: %d attraction points on the painted limbs' % min(2400, len(lx)))

    # the trunk: from the ground (a little lower than the road: the belvedere's slope) to its fork at ~10 m, leaning left
    base = S.ray_point(TRUNK_PX, S.CY, DEPTH)
    base.z = -0.5
    fork = S.ray_point(TRUNK_PX - 10, 540, DEPTH - 0.4)          # a short trunk, forking ~5 m up
    trunk = [base.lerp(fork, t / 9) + Vector((0.30 * math.sin(t / 9 * math.pi), 0.15 * math.sin(t / 4.0), 0)) for t in range(10)]
    # three leaders from the fork: up and out to the left (the painted big limb), up and right, up and back
    seeds, spar = list(trunk), [-1] + list(range(len(trunk) - 1))
    for dvec in (Vector((-1.0, -0.15, 1.05)), Vector((0.55, 0.2, 1.25)), Vector((-0.2, 0.9, 1.1))):
        prev = len(trunk) - 1
        q = trunk[-1].copy()
        dv = dvec.normalized()
        for t in range(9):
            q = q + dv * 0.55 + Vector((0, 0, 0.02 * t))
            seeds.append(q.copy())
            spar.append(prev)
            prev = len(seeds) - 1
    nodes, parent = grow(pts, seeds, rng, spar)
    nodes, kids = smooth(nodes, parent, fixed=len(trunk), it=7)
    NF = len(seeds)
    for i in range(len(trunk), len(nodes)):   # gnarled limbs: they wander, more in the small ones
        q = nodes[i]
        nodes[i] = q + noise.noise_vector(q * 0.30) * 0.30 + noise.noise_vector(q * 1.4 + Vector((5, 1, 3))) * 0.07
    nodes, kids = smooth(nodes, parent, fixed=len(trunk), it=2)
    rad = radii(parent, kids)
    for i in range(len(trunk), len(nodes)):
        rad[i] *= 0.85
    for j in range(len(trunk)):   # an old sakura's trunk: thick, barely tapering to the fork
        rad[j] = max(rad[j], 0.82 - 0.02 * j)
    for j in range(len(trunk), NF):   # the three leaders
        rad[j] = max(rad[j], 0.48 - 0.02 * ((j - len(trunk)) % 9))
    print('cherry: %d nodes, trunk radius %.2f m' % (len(nodes), rad[0]))

    bark = material('cherry_bark', (90, 62, 74), rough=0.88, vcol=True, bump=1.0, bump_scale=22.0)
    # (render only: the bark's plates and fissures as a bump, Voronoi cells stretched along the trunk)
    nt = bark.node_tree
    vor = nt.nodes.new('ShaderNodeTexVoronoi')
    vor.feature = 'DISTANCE_TO_EDGE'
    vor.inputs['Scale'].default_value = 6.0
    mp = nt.nodes.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (1.0, 1.0, 0.3)
    tc = nt.nodes.new('ShaderNodeTexCoord')
    bp2 = nt.nodes.new('ShaderNodeBump')
    bp2.inputs['Strength'].default_value = 0.8
    bp2.inputs['Distance'].default_value = 0.02
    old_bump = next(n for n in nt.nodes if n.type == 'BUMP' and n != bp2)
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
    nt.links.new(mp.outputs['Vector'], vor.inputs['Vector'])
    nt.links.new(vor.outputs['Distance'], bp2.inputs['Height'])
    nt.links.new(old_bump.outputs['Normal'], bp2.inputs['Normal'])
    nt.links.new(bp2.outputs['Normal'], nt.nodes['Principled BSDF'].inputs['Normal'])

    # surface roots: a few, from the flare out over the ground and into it
    cx, cy = base.x, base.y
    rn, rp_, rk = [], [], []
    for k in range(7):
        a = 2 * math.pi * k / 7 + rng.uniform(-0.3, 0.3)
        L = rng.uniform(2.2, 4.0)
        chain = []
        for t in range(9):
            f = t / 8
            r = 0.55 + L * f
            X, Y = cx + r * math.cos(a + 0.25 * math.sin(f * 3)), cy + r * math.sin(a + 0.25 * math.sin(f * 3))
            chain.append(Vector((X, Y, ground_height(X, Y, cx, cy) + 0.18 * (1 - f) - 0.12 * f)))
        b0 = len(rn)
        for t, q in enumerate(chain):
            rn.append(q)
            rp_.append(b0 + t - 1 if t else -1)
            rk.append(0.30 * (1 - t / 9) + 0.04)
    rkids = [[] for _ in rn]
    for i, p in enumerate(rp_):
        if p >= 0:
            rkids[p].append(i)
    roots_bm = bpy.data.meshes.new('cherry_roots')
    # (one chain per root: tube_mesh starts at node 0 only, so build each root apart and join)
    parts = []
    for k in range(7):
        sl = slice(k * 9, k * 9 + 9)
        nn = rn[sl]
        pp = [-1] + list(range(8))
        kk = [[i + 1] for i in range(8)] + [[]]
        parts.append(tube_mesh(nn, pp, kk, rk[sl], 'cherry_root_%d' % k))
    rob_list = []
    for k, m in enumerate(parts):
        m.materials.append(bark)
        o = bpy.data.objects.new('cherry_root_%d' % k, m)
        col.objects.link(o)
        rob_list.append(o)
    bpy.ops.object.select_all(action='DESELECT')
    for o in rob_list:
        o.select_set(True)
    bpy.context.view_layer.objects.active = rob_list[0]
    bpy.ops.object.join()
    rob_list[0].name = 'cherry_roots'

    # blossom clusters: at the twigs' ends (and a few around each), then where the painted blossom is not yet covered;
    # never centred on the painting's dark pixels inside the crown (its limbs and deep gaps show there)
    post = S.load_rgba('assets/poster_settled.webp')
    pr, pg = post[..., 0], post[..., 1]
    bloss = (vis & (pr - pg > 0.17) & (pr > 0.36)) | hid
    be = erode_depth(bloss, 30)
    clusters = []   # (pos, radius, node)
    leaf = [i for i in range(len(nodes)) if not kids[i]]
    near = [i for i in range(len(nodes)) if kids[i] and rad[i] < 0.06]
    cover = np.zeros((S.H, S.W), bool)
    yy, xx = np.mgrid[0:S.H, 0:S.W]

    # the painter's tiers: per row, how much of his crown is blossom (the rest his dark limbs and the sky between
    # shelves); a cluster at a height whose row is mostly dark is kept more rarely, all round the tree
    rowv = vis.sum(1).astype(float)
    rowb = (bloss & vis).sum(1).astype(float)
    frac = np.where(rowv > 5, rowb / np.maximum(rowv, 1), 1.0)
    frac = np.convolve(frac, np.ones(9) / 9, mode='same')
    f0, f1 = np.percentile(frac[rowv > 20], 15), np.percentile(frac[rowv > 20], 85)

    def tier_keep(z):
        row = int(round(S.CY + S.F * (S.EYE - z) / DEPTH))
        if not (0 <= row < S.H) or rowv[row] <= 20:
            return 1.0
        return 0.25 + 0.75 * min(1.0, max(0.0, (frac[row] - f0) / max(1e-3, f1 - f0)))

    def ok_and_paint(p, r):
        if rng.random() > tier_keep(p.z):
            return False
        px, py = S.project(p)
        ix, iy = int(round(px)), int(round(py))
        if not (0 <= ix < S.W and 0 <= iy < S.H):
            return False
        rp = r * S.F / p.y
        # its centre inside the painted blossom (or the hidden crown), so it does not stick out into the sky
        if be[iy, ix] < max(1, rp * 0.35):
            return False
        x0, x1 = max(0, int(px - rp)), min(S.W, int(px + rp) + 1)
        y0, y1 = max(0, int(py - rp * 0.7)), min(S.H, int(py + rp * 0.7) + 1)
        sub = ((xx[y0:y1, x0:x1] - px) / (rp * 0.5)) ** 2 + ((yy[y0:y1, x0:x1] - py) / (rp * 0.32)) ** 2 < 1.0
        cover[y0:y1, x0:x1] |= sub
        return True

    for i in leaf + near:
        for m in range(5 if not kids[i] else 3):
            r = rng.uniform(0.18, 0.30)
            j = Vector((rng.uniform(-.35, .35), rng.uniform(-.35, .35), rng.uniform(-0.08, 0.18))) * (0.3 if m == 0 else 1.0)
            p = nodes[i] + j
            if ok_and_paint(p, r):
                clusters.append((p, r, i))
    # fill what the painting shows and the clusters do not yet cover
    proj = np.array([S.project(n) for n in nodes])
    nd = np.array([n.y for n in nodes])
    target = bloss & vis & (be >= 2)
    for rnd in range(12):
        miss = target & ~cover
        ys2, xs2 = np.nonzero(miss)
        if len(xs2) < 40:
            break
        order = np.random.permutation(len(xs2))[:3000]
        added = 0
        for j in order:
            x, y = xs2[j], ys2[j]
            if cover[y, x]:
                continue
            d2 = (proj[:, 0] - x) ** 2 + (proj[:, 1] - y) ** 2
            k = int(np.argmin(d2))
            if d2[k] > 70 ** 2:
                continue
            D = nd[k] + rng.uniform(-0.8, 0.8)
            r = rng.uniform(0.16, 0.26)
            p = S.ray_point(x, y, D)
            if ok_and_paint(p, r):
                clusters.append((p, r, k))
                added += 1
    cov = (cover & target).sum() / max(1, target.sum())
    print('cherry: %d clusters, painted blossom covered %.1f %%' % (len(clusters), 100 * cov))

    # each cluster on its nearest small limb (in 3D); none left hanging in the air
    from mathutils import kdtree
    small = [i for i in range(len(nodes)) if rad[i] < 0.09]
    kd = kdtree.KDTree(len(small))
    for j, i in enumerate(small):
        kd.insert(nodes[i], j)
    kd.balance()
    kept = []
    for p, r, k in clusters:
        co, j, dist = kd.find(p)
        if dist <= 0.9:
            kept.append((p, r, small[j]))
    clusters = kept
    # sprigs: a few flowers alone at the twigs' very ends
    sprigs = []
    for i in leaf:
        if parent[i] >= 0 and rng.random() < 0.6:
            t = (nodes[i] - nodes[parent[i]]).normalized()
            sprigs.append((nodes[i] + t * 0.18, rng.uniform(0.07, 0.11), i))
    print('cherry: %d clusters kept on the limbs, %d sprigs' % (len(clusters), len(sprigs)))
    # the limbs that carry blossom (and the big ones): bare ends with none are pruned (no stumps, no lone sticks)
    keep = set(range(len(trunk)))
    for p, r, k in clusters + sprigs:
        while k >= 0 and k not in keep:
            keep.add(k)
            k = parent[k]
    for i in range(len(nodes)):
        if rad[i] >= 0.12:
            k = i
            while k >= 0 and k not in keep:
                keep.add(k)
                k = parent[k]
    pk = [[c for c in kids[i] if c in keep] for i in range(len(nodes))]
    me = tube_mesh(nodes, parent, pk, rad, 'cherry_branches')
    me.materials.append(bark)
    ob = bpy.data.objects.new('cherry_branches', me)
    col.objects.link(ob)
    print('cherry: %d of %d limb nodes kept' % (len(keep), len(nodes)))

    # twigs from each cluster to its limb: a thin bent stem (three rings, shared vertices)
    twig_bm = bmesh.new()
    for p, r, k in clusters + sprigs:
        a = nodes[k]
        if (p - a).length < 0.12:
            continue
        mid = a.lerp(p, 0.5) + Vector((rng.uniform(-.08, .08), rng.uniform(-.08, .08), rng.uniform(-.06, .02)))
        t = (p - a).normalized()
        n_ = t.orthogonal().normalized()
        b_ = t.cross(n_)
        rings = [[twig_bm.verts.new(q + (n_ * math.cos(qq) + b_ * math.sin(qq)) * rr) for qq in (0, 2.1, 4.2)]
                 for q, rr in ((a, 0.014), (mid, 0.010), (p, 0.006))]
        for ra, rb in zip(rings[:-1], rings[1:]):
            for m in range(3):
                twig_bm.faces.new((ra[m], ra[(m + 1) % 3], rb[(m + 1) % 3], rb[m]))
    tme = bpy.data.meshes.new('cherry_twigs')
    twig_bm.to_mesh(tme)
    twig_bm.free()
    for p_ in tme.polygons:
        p_.use_smooth = True
    tme.materials.append(material('cherry_twig', (22, 14, 18), rough=0.85))
    tob = bpy.data.objects.new('cherry_twigs', tme)
    col.objects.link(tob)

    # the blossom, as instances: 6 shapes x 4 pinks, each a core and its flowers (pale on top and on the lit west side,
    # deeper underneath and inside)
    flower_mat = material('cherry_petals', (240, 200, 225), rough=0.6, sheen=0.5, sss=0.25, vcol=True)
    # (the painter's blossom reads lit against the dusk: a faint glow of the petal's own colour, as the light the
    # thin petals gather from the whole sky)
    fb = flower_mat.node_tree.nodes['Principled BSDF']
    flower_mat.node_tree.links.new(fb.inputs['Base Color'].links[0].from_socket, fb.inputs['Emission Color'])
    fb.inputs['Emission Strength'].default_value = PETAL_GLOW
    cores, flws = {}, {}
    for si in range(6):
        for tname, rgb in CORE.items():
            cm = core_mesh('cherry_core_%d_%s' % (si, tname), si)
            cm.materials.append(material('cherry_core_%s' % tname, rgb, rough=0.8, sheen=0.4, sss=0.15, bump=0.3,
                                         bump_scale=30.0) if ('cherry_core_' + tname) not in bpy.data.materials
                                else bpy.data.materials['cherry_core_' + tname])
            cores[(si, tname)] = cm
            fm = flowers_mesh('cherry_flowers_%d_%s' % (si, tname), si, tname)
            fm.materials.append(flower_mat)
            flws[(si, tname)] = fm
    holder = bpy.data.objects.new('cherry_blossom', None)
    col.objects.link(holder)
    fholder = bpy.data.objects.new('cherry_flowers', None)
    col.objects.link(fholder)
    zs = np.array([p.z for p, r, k in clusters])
    zlo, zhi = np.percentile(zs, 5), np.percentile(zs, 95)
    xs_ = np.array([p.x for p, r, k in clusters])
    xlo, xhi = np.percentile(xs_, 5), np.percentile(xs_, 95)
    snow_holder = bpy.data.objects.new('cherry_snow', None)
    snow_holder['weather'] = 'snow'
    col.objects.link(snow_holder)
    snow_mat = material('cherry_snow', SNOW, rough=0.5, sss=0.2, bump=0.15, bump_scale=40.0)
    sb_ = snow_mat.node_tree.nodes['Principled BSDF']
    sb_.inputs['Emission Color'].default_value = S.srgb(212, 150, 172)
    sb_.inputs['Emission Strength'].default_value = 0.25
    caps = {}
    for si in range(6):
        cm = cap_mesh(si, 'cherry_snowcap_%d' % si)
        cm.materials.append(snow_mat)
        caps[si] = cm
    for n, (p, r, k) in enumerate(clusters):
        h = (p.z - zlo) / max(1e-3, zhi - zlo)
        wst = 1 - (p.x - xlo) / max(1e-3, xhi - xlo)
        u = rng.random() + 0.35 * (h - 0.5) + 0.15 * (wst - 0.5)
        tint = 'white' if u > 0.88 else 'light' if u > 0.58 else 'mid' if u > 0.22 else 'deep'
        si = rng.randrange(6)
        rot = (rng.uniform(-.15, .15), rng.uniform(-.15, .15), rng.uniform(0, 2 * math.pi))
        s = r * rng.uniform(0.9, 1.1)
        sc = (s * rng.uniform(1.0, 1.7), s * rng.uniform(0.9, 1.3), s * rng.uniform(0.6, 0.85))
        for mesh, hold, nm in ((cores[(si, tint)], holder, 'cherry_cl_%04d'), (flws[(si, tint)], fholder, 'cherry_fl_%04d')):
            o = bpy.data.objects.new(nm % n, mesh)
            o.location, o.rotation_euler, o.scale = p, rot, sc
            o.parent = hold
            col.objects.link(o)
        if rng.random() < 0.6:
            c = bpy.data.objects.new('cherry_sc_%04d' % n, caps[si])
            c.location, c.rotation_euler, c.scale = p, rot, sc
            c.parent = snow_holder
            col.objects.link(c)

    spr = [flowers_mesh('cherry_sprig_%d' % i, 40 + i, 'light', n=6, spread=(1.0, 1.6)) for i in range(3)]
    for m in spr:
        m.materials.append(flower_mat)
    for n, (p, r, k) in enumerate(sprigs):
        o = bpy.data.objects.new('cherry_sp_%04d' % n, spr[n % 3])
        o.location, o.rotation_euler, o.scale = p, (0, 0, rng.uniform(0, 6.3)), (r, r, r)
        o.parent = fholder
        col.objects.link(o)

    # snow along the limbs' upper sides (those thick enough to hold it)
    sb = bmesh.new()
    for i, pi in enumerate(parent):
        if pi < 0 or rad[i] < 0.05 or i not in keep:
            continue
        a, b = nodes[pi], nodes[i]
        t = (b - a)
        if t.length < 1e-3 or abs(t.normalized().z) > 0.8:
            continue
        ra, rb = rad[pi] * 1.08, rad[i] * 1.08
        side = t.normalized().cross(Vector((0, 0, 1))).normalized()
        ring_a = [a + Vector((0, 0, ra * math.cos(q))) + side * ra * math.sin(q) + Vector((0, 0, 0.03 * math.cos(q)))
                  for q in (-1.0, -0.5, 0, 0.5, 1.0)]
        ring_b = [b + Vector((0, 0, rb * math.cos(q))) + side * rb * math.sin(q) + Vector((0, 0, 0.03 * math.cos(q)))
                  for q in (-1.0, -0.5, 0, 0.5, 1.0)]
        va = [sb.verts.new(v) for v in ring_a]
        vb = [sb.verts.new(v) for v in ring_b]
        for m in range(4):
            sb.faces.new((va[m], va[m + 1], vb[m + 1], vb[m]))
    sme = bpy.data.meshes.new('cherry_snow_limbs')
    sb.to_mesh(sme)
    sb.free()
    sme.materials.append(snow_mat)
    so = bpy.data.objects.new('cherry_snow_limbs', sme)
    so.parent = snow_holder
    col.objects.link(so)

    # the ground under it: a low mound of earth and moss, petals fallen on it (denser under the crown)
    R = 12.0
    gbm = bmesh.new()
    gcl = gbm.loops.layers.color.new('Col')
    N = 72
    grid = {}
    for iy in range(N + 1):
        for ix in range(N + 1):
            X = cx - R + 2 * R * ix / N
            Y = cy - R + 2 * R * iy / N
            d = math.hypot(X - cx, Y - cy)
            z = ground_height(X, Y, cx, cy) - 0.25 * max(0.0, (d - R * 0.8) / (R * 0.2)) ** 2
            grid[(ix, iy)] = gbm.verts.new((X, Y, z))
    for iy in range(N):
        for ix in range(N):
            X = cx - R + 2 * R * (ix + .5) / N
            Y = cy - R + 2 * R * (iy + .5) / N
            if math.hypot(X - cx, Y - cy) > R:
                continue
            f = gbm.faces.new((grid[(ix, iy)], grid[(ix + 1, iy)], grid[(ix + 1, iy + 1)], grid[(ix, iy + 1)]))
            for lp in f.loops:
                v = lp.vert.co
                m = 0.5 + 0.5 * noise.noise(Vector((v.x, v.y, 0)) * 0.5)
                pk = max(0.0, noise.noise(Vector((v.x, v.y, 3)) * 0.8)) * 1.5
                c = Vector((0.050, 0.046, 0.034)).lerp(Vector((0.040, 0.060, 0.030)), m)
                c = c.lerp(Vector((0.42, 0.20, 0.28)), min(0.55, pk))      # drifts of fallen petals
                lp[gcl] = (c.x, c.y, c.z, 1.0)
    gme = bpy.data.meshes.new('cherry_ground')
    gbm.to_mesh(gme)
    gbm.free()
    for p in gme.polygons:
        p.use_smooth = True
    gme.materials.append(material('cherry_ground', GROUND, rough=0.95, vcol=True, bump=0.4, bump_scale=6.0))
    gob = bpy.data.objects.new('cherry_ground', gme)
    col.objects.link(gob)
    # snow over the ground, on a snow day
    sg = gme.copy()
    sg.name = 'cherry_snow_ground'
    sg.materials.clear()
    sg.materials.append(snow_mat)
    sgo = bpy.data.objects.new('cherry_snow_ground', sg)
    sgo.location.z = 0.05
    sgo.parent = snow_holder
    col.objects.link(sgo)

    pholder = bpy.data.objects.new('cherry_fallen_petals', None)
    col.objects.link(pholder)
    pmat = material('cherry_fallen', (236, 180, 210), rough=0.6, sss=0.2)
    pms = [petal_mesh('cherry_petal_%d' % i, i) for i in range(3)]
    for m in pms:
        m.materials.append(pmat)
    k = 0
    for i in range(2600):
        rr = R * 0.92 * math.sqrt(rng.random()) ** 1.3
        a = rng.uniform(0, 2 * math.pi)
        X, Y = cx + rr * math.cos(a) - 2.0, cy + rr * math.sin(a)
        if math.hypot(X - cx, Y - cy) > R * 0.95:
            continue
        o = bpy.data.objects.new('cherry_pt_%04d' % k, pms[rng.randrange(3)])
        o.location = (X, Y, ground_height(X, Y, cx, cy) + 0.008)
        o.rotation_euler = (rng.uniform(-.4, .4), rng.uniform(-.4, .4), rng.uniform(0, 2 * math.pi))
        sz = rng.uniform(0.9, 1.4)
        o.scale = (sz, sz, sz)
        o.parent = pholder
        col.objects.link(o)
        k += 1
    centre = Vector((sum((p for p, r, k in clusters), Vector()) / len(clusters)))
    return {'clusters': len(clusters), 'nodes': len(nodes), 'coverage': cov, 'center': centre, 'vis': vis,
            'base': Vector((cx, cy, base.z))}


def CLOSE_LOC(b):
    return (b.x + 6.5, b.y + 6.0, 3.2)


def CLOSE_TGT(b):
    return (b.x, b.y, 4.2)


def set_snow(col, on):
    for o in col.objects:
        if o.name.startswith('cherry_sc_') or o.name in ('cherry_snow_limbs', 'cherry_snow_ground'):
            o.hide_render = not on


def translucent_petals(k=0.45):
    """render only (after the export): the petals let the dusk through them, as sakura does against the sky"""
    for m in bpy.data.materials:
        if not (m.name.startswith('cherry_petals') or m.name.startswith('cherry_core_')):
            continue
        nt = m.node_tree
        out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL')
        src = out.inputs['Surface'].links[0].from_socket
        bsdf = nt.nodes['Principled BSDF']
        tr = nt.nodes.new('ShaderNodeBsdfTranslucent')
        if bsdf.inputs['Base Color'].links:
            nt.links.new(bsdf.inputs['Base Color'].links[0].from_socket, tr.inputs['Color'])
        else:
            tr.inputs['Color'].default_value = bsdf.inputs['Base Color'].default_value
        mix = nt.nodes.new('ShaderNodeMixShader')
        mix.inputs['Fac'].default_value = k
        nt.links.new(src, mix.inputs[1])
        nt.links.new(tr.outputs[0], mix.inputs[2])
        nt.links.new(mix.outputs[0], out.inputs['Surface'])


def views8(d, c, R, size=(640, 400), preview=True):
    """views.png: seven angles round the tree (every 51 degrees, a little above) and one from above, 4 x 2"""
    t = []
    for i in range(8):
        if i < 7:
            a = math.radians(-90 + 360 * i / 7)
            eye = (c.x + R * math.cos(a), c.y + R * math.sin(a), c.z + R * 0.12)
        else:
            eye = (c.x + 2.0, c.y - 6.0, c.z + R * 1.15)
        kit.shot(os.path.join(d, '_v.png'), kit.view_camera(eye, tuple(c), 30), size, preview=preview)
        t.append(kit.read_png(os.path.join(d, '_v.png')))
    os.remove(os.path.join(d, '_v.png'))
    kit.write_png(os.path.join(d, 'views.png'), np.concatenate([np.concatenate(t[:4], 1), np.concatenate(t[4:], 1)], 0))


def silhouette_iou(d, vis):
    """the painted crown against the render's own outline from the painting's camera (where the street does not hide it)"""
    sc = bpy.context.scene
    sc.render.film_transparent = True
    kit.shot(os.path.join(d, '_alpha.png'), kit.painting_camera(), samples=1, preview=True)
    sc.render.film_transparent = False
    img = bpy.data.images.load(os.path.join(d, '_alpha.png'))
    w, h = img.size
    a = np.empty(w * h * 4, np.float32)
    img.pixels.foreach_get(a)
    bpy.data.images.remove(img)
    os.remove(os.path.join(d, '_alpha.png'))
    al = a.reshape(h, w, 4)[::-1, :, 3] > 0.5
    city = S.load_rgba('assets/layer_city_off.webp')[..., 3] > 0.5
    reg = ~city
    reg[:, :740] = False
    iou = (al & vis & reg).sum() / max(1, ((al | vis) & reg).sum())
    print('cherry: silhouette IoU with the painted crown %.3f (render only %d px, painting only %d px)' %
          (iou, (al & ~vis & reg).sum(), (vis & ~al & reg).sum()))
    return iou


def main():
    a = S.args()
    kit.new_scene()
    col = S.part_collection('cherry')
    info = build(col)
    out = os.path.join(S.REPO, 'assets', 'world_parts', 'cherry.glb')
    S.export(col, out)
    print('cherry: exported', out, os.path.getsize(out), 'bytes')
    if not a['render']:
        return
    d = os.path.abspath(a['render'])
    os.makedirs(d, exist_ok=True)
    kit.painting_camera()
    kit.evening_light()
    translucent_petals()
    set_snow(col, False)
    c, b = info['center'], info['base']
    fast = a['fast']
    kit.render_proofs(col, d, (740, 40, 1100, 560), preview=fast, only={'front', 'close'}, ground=False)
    for box in ((790, 300, 840, 330), (800, 400, 860, 440), (880, 100, 930, 160)):
        kit.check_exposure(os.path.join(d, 'front.png'), box)
    silhouette_iou(d, info['vis'])
    g = kit.Build('proof_plain')       # (the proofs' plain round the mound, not part of the tree)
    g.sheet(lambda u, v: ((u - .5) * 300, (v - .5) * 300, 0 * u), 1, 1, kit.surface('plain', (0.035, 0.03, 0.03), rough=0.95), edge=False)
    g.done((b.x, b.y, -0.75))
    views8(d, Vector((c.x, c.y, c.z - 2.0)), 46.0, preview=fast)
    kit.shot(os.path.join(d, 'trunk.png'), kit.view_camera(CLOSE_LOC(b), CLOSE_TGT(b), 50), (960, 600), preview=fast)
    if not fast:
        set_snow(col, True)
        kit.shot(os.path.join(d, 'front_snow.png'), kit.painting_camera())
        set_snow(col, False)


def orbit(info, d):
    c, b = info['center'], info['base']
    bpy.ops.mesh.primitive_circle_add(vertices=96, radius=400, fill_type='NGON', location=(b.x, b.y, -0.62))
    g = bpy.context.active_object
    g.data.materials.append(material('orbit_ground', (60, 52, 58), rough=1.0, bump=0.3))
    ob = S.orbit_camera((c.x, c.y, 15.0), 48.0, 13.0, -150.0, 300.0, lens=24.0)
    S.render_video(ob, os.path.join(d, 'orbit.mp4'), samples=24)


if __name__ == '__main__':
    main()
