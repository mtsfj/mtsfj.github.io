"""The two trees of the street's left side, as real 3D trees (Blender 5.3, headless).

    blender -b --factory-startup -P tools/world/trees_left.py -- [--render DIR] [--fast] [--no-video] [--video-only]

builds them, exports assets/world_parts/trees_left.glb (metres, three.js axes: the eye at (0, 1.41, 0) looking along -Z,
road y = 0) and with --render writes DIR/front.png, DIR/compare.png, DIR/close.png and DIR/orbit.mp4.

- tree_dojo: the big evergreen in front of the house and the dojo, 6.8 m ahead; its trunk stands just off the frame on
  the left (the painting shows only its crown, x 0-232, rows 31-469: tools/src/left_tree_mask.png). At that depth the
  crown is ~5.5 m across from 2.4 m to 5.6 m up, a broadleaf evergreen (a camphor laurel's dense rounded masses) in
  tiers that catch the dusk sky on their tops; its colours the painting's: deep blue-violet leaves (41, 37, 59), their
  lit tops (95, 58, 96).
- tree_machines: the flowering tree behind the drinks machines, 16 m ahead: its crown x 330-466 from row ~400, the
  shop's roof hiding its lower left and its foot (tools/tree_a.py), ~2.3 m across... at 16 m, 2.3 to 5 m up: dark leaf
  masses (17, 14, 24) to (68, 40, 52) dotted with pink blossom (161, 84, 92) to (229, 126, 108).

Both are grown as the cherry is (tools/world/cherry.py: space colonisation toward points cast from the painted crown
into its volume, tubes with bark, the pipe model), their crowns of leaf clusters: shared meshes of ~70 bent leaf cards
round a dark core, vertex colours varied leaf by leaf (exported as COLOR_0), as GPU instances; the machines tree's
clusters carry small five-petalled flowers. Where the painting hides a crown (beyond the frame, behind roofs), it is
carried on as a rounded dome so each tree is whole from every side.
"""
import bpy, bmesh, math, os, random, sys
import numpy as np
from mathutils import Vector, noise

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _scene as S
import cherry as C

SEED = 23

TREES = {
    'tree_dojo': dict(depth=6.8, half_depth=2.6, trunk_x=-150.0, trunk_top_row=330.0, leaf=(0.040, 0.034, 0.070),
                      leaf_lit=(0.115, 0.075, 0.125), core=(14, 12, 26), flowers=0.0, cluster=(0.22, 0.36),
                      bark=(70, 52, 50), leaf_size=0.085),
    'tree_machines': dict(depth=16.0, half_depth=2.2, trunk_x=405.0, trunk_top_row=520.0, leaf=(0.020, 0.018, 0.030),
                          leaf_lit=(0.070, 0.045, 0.060), core=(10, 9, 16), flowers=0.45, cluster=(0.22, 0.34),
                          bark=(64, 48, 46), leaf_size=0.08),
}


def masks():
    """Per tree: (visible, hidden) crown pixels in the painting's frame (hidden: carried on beyond the frame / roofs)."""
    out = {}
    m = S.load_rgba('tools/src/left_tree_mask.png')[..., 0] > 0.5
    yy, xx = np.mgrid[0:S.H, 0:S.W]
    out['tree_dojo'] = (m, np.zeros_like(m))
    p = S.load_rgba('assets/poster_settled.webp')
    r, g, b = p[..., 0], p[..., 1], p[..., 2]
    L = (r + g + b) / 3
    reg = (xx >= 328) & (xx <= 468) & (yy >= 395) & (yy <= 548)
    reg &= ~((xx > 430) & (yy > 505))
    tree = reg & ((L < 0.33) | ((r - g > 0.16) & (r > 0.45) & (yy > 405)))
    # (clean: keep the largest blob's neighbourhood: close small gaps)
    tm = tree.copy()
    for _ in range(2):
        tm[1:-1, 1:-1] |= tm[:-2, 1:-1] & tm[2:, 1:-1]
        tm[1:-1, 1:-1] |= tm[1:-1, :-2] & tm[1:-1, 2:]
    hid = (xx >= 340) & (xx <= 470) & (yy > 548) & (yy < 585) & (((xx - 405) / 65.0) ** 2 + ((yy - 548) / 40.0) ** 2 < 1)
    out['tree_machines'] = (tm, hid)
    return out


def dojo_hidden(vis, cfg):
    """The dojo tree's crown beyond the frame's left edge: its painted outline mirrored about the trunk's column."""
    hid = np.zeros_like(vis)
    ys, xs = np.nonzero(vis)
    tx = cfg['trunk_x']
    # the crown's rows: for each row its painted extent [0, xmax]; beyond the frame, a mirror of it about the trunk
    return hid, tx


def leaf_cluster_mesh(name, seed, cfg, flowers):
    """A cluster of unit size: a dark core and ~70 leaves (bent elliptic cards) on it, the top ones lit; flowers too."""
    rng = random.Random(seed)
    bm = bmesh.new()
    cl = bm.loops.layers.color.new('Col')
    bmesh.ops.create_icosphere(bm, subdivisions=2, radius=0.62)
    core_col = tuple(c / 255.0 * 0.25 for c in cfg['core']) + (1.0,)
    for v in bm.verts:
        v.co *= 1.0 + 0.15 * noise.noise(v.co * 2.0 + Vector((seed, 0, 0)))
        v.co.z *= 0.7
    for f in bm.faces:
        for lp in f.loops:
            lp[cl] = core_col
    lo, hi = Vector(cfg['leaf']), Vector(cfg['leaf_lit'])
    n = 75
    golden = math.pi * (3 - math.sqrt(5))
    for i in range(n):
        z = 1 - 2 * (i + 0.5) / n
        rr = math.sqrt(max(0.0, 1 - z * z))
        th = golden * i + rng.uniform(-0.4, 0.4)
        d = Vector((rr * math.cos(th), rr * math.sin(th), z * 0.75)).normalized()
        c = d * rng.uniform(0.62, 0.92)
        c.z *= 0.75
        nrm = (d + Vector((0, 0, 0.8))).normalized()
        tang = Vector((-d.y, d.x, rng.uniform(-0.3, 0.3))).normalized()
        side = nrm.cross(tang).normalized()
        L = cfg['leaf_size'] / 0.3 * rng.uniform(0.8, 1.2)
        W = L * 0.42
        tip = c + tang * L * 0.5 - nrm * L * 0.12
        base = c - tang * L * 0.5
        mid1 = c + side * W * 0.5 + nrm * W * 0.08
        mid2 = c - side * W * 0.5 + nrm * W * 0.08
        lit = max(0.0, min(1.0, 0.5 + 0.7 * d.z + rng.uniform(-0.25, 0.25)))
        col = lo.lerp(hi, lit) * rng.uniform(0.85, 1.15)
        vs = [bm.verts.new(q) for q in (base, mid1, tip, mid2)]
        for tri in ((vs[0], vs[1], vs[2]), (vs[0], vs[2], vs[3])):
            f = bm.faces.new(tri)
            for lp in f.loops:
                lp[cl] = (col.x, col.y, col.z, 1.0)
    if flowers:
        nf = 22
        for i in range(nf):
            d = Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-0.1, 1))).normalized()
            c = d * 0.95
            c.z *= 0.75
            nrm = (d + Vector((0, 0, 0.6))).normalized()
            u = nrm.orthogonal().normalized()
            w = nrm.cross(u)
            size = 0.11 * rng.uniform(0.8, 1.2)
            col = (rng.uniform(0.55, 0.78), rng.uniform(0.16, 0.26), rng.uniform(0.18, 0.28), 1.0)
            ctr = bm.verts.new(c + nrm * 0.01)
            for k in range(5):
                a0 = 2 * math.pi * k / 5 + rng.uniform(0, 0.4)
                p1 = bm.verts.new(c + (u * math.cos(a0 - 0.5) + w * math.sin(a0 - 0.5)) * size * 0.6 + nrm * size * 0.15)
                p2 = bm.verts.new(c + (u * math.cos(a0) + w * math.sin(a0)) * size + nrm * size * 0.3)
                p3 = bm.verts.new(c + (u * math.cos(a0 + 0.5) + w * math.sin(a0 + 0.5)) * size * 0.6 + nrm * size * 0.15)
                for tri in ((ctr, p1, p2), (ctr, p2, p3)):
                    f = bm.faces.new(tri)
                    for lp in f.loops:
                        lp[cl] = col
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    return me


def build_tree(col, name, cfg, vis, hid, rng):
    D0, HD = cfg['depth'], cfg['half_depth']
    allowed = vis | hid
    e = C.erode_depth(allowed, 60)
    if name == 'tree_dojo':
        # the crown beyond the frame: points cast from the painted crown mirrored about the trunk's column
        ys, xs = np.nonzero(e >= 2)
    else:
        ys, xs = np.nonzero(e >= 2)
    emax = max(1, e.max())
    pick = np.random.choice(len(xs), 2600, replace=True)
    pts = []
    tx = cfg['trunk_x']
    for j in pick:
        x, y = xs[j] + np.random.rand() - 0.5, ys[j] + np.random.rand() - 0.5
        hd = HD * math.sqrt(min(1.0, e[ys[j], xs[j]] / (0.5 * emax))) + 0.2
        D = D0 + hd * (2 * np.random.rand() - 1)
        pts.append(S.ray_point(x, y, D))
    if name == 'tree_dojo':
        # the crown off the frame's left edge: each painted row carried on round the trunk to its mirror extent
        rows = {}
        for y_, x_ in zip(*np.nonzero(vis)):
            rows[y_] = max(rows.get(y_, 0), x_)
        ry = np.array(sorted(rows))
        for k in range(3200):
            y = float(np.random.choice(ry)) + np.random.rand() - 0.5
            xmax = rows[int(round(y))] if int(round(y)) in rows else rows[ry[np.argmin(abs(ry - y))]]
            x0 = 2 * tx - xmax
            x = np.random.uniform(x0, 0.0)
            u = abs(x - tx) / max(1.0, xmax - tx)
            hd = HD * math.sqrt(max(0.0, 1 - u * u)) + 0.2
            pts.append(S.ray_point(x, y, D0 + hd * (2 * np.random.rand() - 1)))
    # the trunk: from the ground (the pavement, ~0.15 m up) to under the crown
    base = S.ray_point(tx, S.CY, D0)
    base.z = 0.12
    top = S.ray_point(tx + 8, cfg['trunk_top_row'], D0 + 0.2)
    n = 10
    trunk = [base.lerp(top, t / n) + Vector((0.08 * math.sin(t * 0.9), 0.05 * math.cos(t), 0)) for t in range(n + 1)]
    nodes, parent = grow_small(pts, trunk)
    nodes, kids = C.smooth(nodes, parent, fixed=len(trunk), it=5)
    rad = C.radii(parent, kids)
    for i in range(len(rad)):
        rad[i] *= 0.55
    for j in range(len(trunk)):
        rad[j] = max(rad[j], 0.20 - 0.006 * j)
    print('%s: %d nodes, trunk radius %.2f m' % (name, len(nodes), rad[0]))
    bark = C.material(name + '_bark', cfg['bark'], rough=0.9, vcol=True, bump=0.8, bump_scale=30.0)
    me = C.tube_mesh(nodes, parent, kids, rad, name + '_branches')
    me.materials.append(bark)
    ob = bpy.data.objects.new(name + '_branches', me)
    col.objects.link(ob)
    # leaf clusters on the twigs' ends and round them, then to fill the painted crown as the camera sees it
    leafmat = C.material(name + '_leaves', (60, 50, 80), rough=0.55, sheen=0.3, sss=0.1, vcol=True)
    meshes = [leaf_cluster_mesh('%s_cluster_%d' % (name, i), i + (50 if cfg['flowers'] else 0), cfg,
                                cfg['flowers'] and i % 2 == 0) for i in range(6)]
    for m in meshes:
        m.materials.append(leafmat)
    holder = bpy.data.objects.new(name + '_leaves', None)
    col.objects.link(holder)
    leaf = [i for i in range(len(nodes)) if not kids[i]]
    cover = np.zeros((S.H, S.W), bool)
    yy, xx = np.mgrid[0:S.H, 0:S.W]
    be = e
    clusters = []

    def place(p, r):
        px, py = S.project(p)
        ix, iy = int(round(px)), int(round(py))
        rp = r * S.F / p.y
        if 0 <= ix < S.W and 0 <= iy < S.H:
            if be[iy, ix] < max(1, rp * 0.4):
                return False
            x0, x1 = max(0, int(px - rp)), min(S.W, int(px + rp) + 1)
            y0, y1 = max(0, int(py - rp * 0.7)), min(S.H, int(py + rp * 0.7) + 1)
            cover[y0:y1, x0:x1] |= ((xx[y0:y1, x0:x1] - px) / rp) ** 2 + ((yy[y0:y1, x0:x1] - py) / (rp * 0.6)) ** 2 < 1
        elif not (name == 'tree_dojo' and px < 0):
            return False
        clusters.append((p, r))
        return True

    lo, hi = cfg['cluster']
    for i in leaf:
        for m in range(3):
            j = Vector((rng.uniform(-.3, .3), rng.uniform(-.3, .3), rng.uniform(-0.05, 0.2))) * (0.4 if m == 0 else 1.0)
            place(nodes[i] + j, rng.uniform(lo, hi))
    proj = np.array([S.project(q) for q in nodes])
    nd = np.array([q.y for q in nodes])
    target = vis & (e >= 2)
    for rnd in range(8):
        ys2, xs2 = np.nonzero(target & ~cover)
        if len(xs2) < 30:
            break
        for j in np.random.permutation(len(xs2))[:1500]:
            x, y = xs2[j], ys2[j]
            if cover[y, x]:
                continue
            d2 = (proj[:, 0] - x) ** 2 + (proj[:, 1] - y) ** 2
            k = int(np.argmin(d2))
            place(S.ray_point(x, y, nd[k] + rng.uniform(-0.3, 0.3)), rng.uniform(lo * 0.9, hi * 0.9))
    cov = (cover & target).sum() / max(1, target.sum())
    print('%s: %d clusters, painted crown covered %.1f %%' % (name, len(clusters), 100 * cov))
    for k, (p, r) in enumerate(clusters):
        o = bpy.data.objects.new('%s_lc_%04d' % (name, k), meshes[rng.randrange(6)])
        o.location = p
        o.rotation_euler = (rng.uniform(-.2, .2), rng.uniform(-.2, .2), rng.uniform(0, 6.3))
        s = r * rng.uniform(0.9, 1.1)
        o.scale = (s * rng.uniform(1.0, 1.25), s, s)
        o.parent = holder
        col.objects.link(o)
    cen = sum((p for p, r in clusters), Vector()) / len(clusters)
    return {'center': cen, 'base': base, 'coverage': cov}


def grow_small(points, root_chain):
    """Space colonisation at a small tree's scale (finer steps than the cherry's)."""
    from mathutils import kdtree
    nodes = list(root_chain)
    parent = [-1] + list(range(len(root_chain) - 1))
    alive = list(points)
    DI, DK, STEP = 1.6, 0.30, 0.16
    up = Vector((0, 0, 1))
    for it in range(220):
        if not alive:
            break
        kd = kdtree.KDTree(len(nodes))
        for i, p in enumerate(nodes):
            kd.insert(p, i)
        kd.balance()
        pull, keep = {}, []
        for a in alive:
            co, i, dist = kd.find(a)
            if dist < DK:
                continue
            keep.append(a)
            if dist < DI:
                pull[i] = pull.get(i, Vector()) + (a - nodes[i]).normalized()
        alive = keep
        if not pull:
            break
        for i, v in pull.items():
            nodes.append(nodes[i] + (v.normalized() + up * 0.15).normalized() * STEP)
            parent.append(i)
    return nodes, parent


def build(col):
    rng = random.Random(SEED)
    np.random.seed(SEED)
    ms = masks()
    info = {}
    for name, cfg in TREES.items():
        vis, hid = ms[name]
        info[name] = build_tree(col, name, cfg, vis, hid, rng)
    return info


def main():
    a = S.args()
    S.reset()
    col = S.part_collection('trees_left')
    info = build(col)
    out = os.path.join(S.REPO, 'assets', 'world_parts', 'trees_left.glb')
    S.export(col, out)
    print('trees_left: exported', out, os.path.getsize(out), 'bytes')
    if not a['render']:
        return
    d = os.path.abspath(a['render'])
    os.makedirs(d, exist_ok=True)
    S.evening_world(1.0)
    S.evening_sun(strength=4.0, azimuth_deg=S.SUN_AZ, elevation_deg=6.0)
    t1, t2 = info['tree_dojo'], info['tree_machines']
    mid = (t1['center'] + t2['center']) / 2
    close = ((t1['center'].x + 2.5, t1['center'].y - 4.0, 3.0), (t1['center'].x + 0.5, t1['center'].y, 4.2))
    if a['fast']:
        S.previews(d, (mid.x, mid.y, 3.0), 16.0, 5.0, close[0], close[1])
    cam = S.painting_camera()
    bpy.context.scene.camera = cam
    if not a['video_only']:
        S.cycles(32 if a['fast'] else 512)
        bpy.context.scene.cycles.adaptive_threshold = 0.02 if a['fast'] else 0.005
        S.render_still(os.path.join(d, 'front.png'))
        S.compare(os.path.join(d, 'front.png'), os.path.join(d, 'compare.png'), (0, 20, 520, 600))
        if a['fast']:
            return
        S.cycles(512, 960, 540)
        bpy.context.scene.camera = S.look_from('close', close[0], close[1], 40.0)
        S.render_still(os.path.join(d, 'close.png'))
    if a['video'] or a['video_only']:
        bpy.ops.mesh.primitive_circle_add(vertices=96, radius=200, fill_type='NGON', location=(mid.x, mid.y, 0.0))
        g = bpy.context.active_object
        g.data.materials.append(C.material('orbit_ground', (60, 52, 58), rough=1.0, bump=0.3))
        ob = S.orbit_camera((mid.x, mid.y, 3.2), 17.0, 5.5, -150.0, 300.0, lens=24.0)
        S.render_video(ob, os.path.join(d, 'orbit.mp4'), samples=24)


if __name__ == '__main__':
    main()
