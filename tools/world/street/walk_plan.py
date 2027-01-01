"""Where one may walk, read in the assembled street:  blender -b --factory-startup -P walk_plan.py
Writes walk/plan.bin (a byte a cell, row by row from the nearest: 255 where the eye cannot go, else the ground's height in cm + 20),
walk/plan.json (its size) and walk/points.json (places the eye may have, about every 2 m: what walk_bake.py keeps in view)."""
import json
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import PARTS, TOOLS, work  # noqa: E402
import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Vector  # noqa: E402
from mathutils.bvhtree import BVHTree  # noqa: E402

CELL, X0, X1, Y0, Y1, BODY = .08, -10.0, 10.0, -1.0, 54.0, .24
# open ground (x0, x1, y0, y1): the street with its walks, the crossing street, the way to the railing. The rest is houses or nothing
OPEN = [(-4.75, 4.3, -.3, 28.2), (-8.2, 8.2, 28.0, 43.3), (-4.6, 3.3, 43.0, 52.6)]


def triangles(o):
    me, m = o.data, np.array(o.matrix_world)
    co = np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get('co', co)
    me.calc_loop_triangles()
    t = np.empty(len(me.loop_triangles) * 3, np.int32)
    me.loop_triangles.foreach_get('vertices', t)
    return (co.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3])[t.reshape(-1, 3)]


def solid():
    """the cells where something stands between the ankle and the head"""
    ny, nx = round((Y1 - Y0) / CELL), round((X1 - X0) / CELL)
    g, lo, hi = np.zeros((ny, nx), bool), .32, 1.75
    for n in PARTS:
        if n.startswith('char_'):
            continue
        for o in bpy.data.collections[n].all_objects:
            if o.type != 'MESH' or not o.data.polygons:
                continue
            T = triangles(o)
            z = T[:, :, 2]
            T = T[(z.max(1) > lo) & (z.min(1) < hi)]
            L = np.max([np.linalg.norm(T[:, i] - T[:, j], axis=1) for i, j in ((0, 1), (1, 2), (2, 0))], 0)
            for a_, b_, s in ((0, .06, 1), (.06, .25, 4), (.25, 1, 16), (1, 4, 64), (4, 99, 400)):
                t = T[(L >= a_) & (L < b_)]
                i, j = np.meshgrid(np.arange(s + 1), np.arange(s + 1))
                ok = i + j <= s
                a, b = (i[ok] / s)[:, None], (j[ok] / s)[:, None]
                for q in np.array_split(t, len(t) * len(a) // 4000000 + 1):
                    p = (q[:, None, 0] * (1 - a - b) + q[:, None, 1] * a + q[:, None, 2] * b).reshape(-1, 3)
                    p = p[(p[:, 2] > lo) & (p[:, 2] < hi)]
                    u, v = ((p[:, 0] - X0) / CELL).astype(int), ((p[:, 1] - Y0) / CELL).astype(int)
                    ok_ = (u >= 0) & (u < nx) & (v >= 0) & (v < ny)
                    g[v[ok_], u[ok_]] = True
    return g


def wider(g, r):
    """g, and all within r cells of it"""
    out = g.copy()
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            if dx * dx + dy * dy <= r * r + .5:
                out |= np.roll(g, (dy, dx), (0, 1))
    return out


def reached(free, at):
    """the free cells one can go to from there"""
    on = np.zeros_like(free)
    on[at] = True
    while True:
        q = on.copy()
        for ax in (0, 1):
            for d in (-1, 1):
                q |= np.roll(on, d, ax)
        q &= free
        if (q == on).all():
            return on
        on = q


bpy.ops.wm.open_mainfile(filepath=work('street.blend'))
g = solid()
ny, nx = g.shape
ys, xs = Y0 + (np.arange(ny) + .5) * CELL, X0 + (np.arange(nx) + .5) * CELL
free = np.zeros_like(g)
for a, b, c, d in OPEN:
    free |= ((ys >= c) & (ys <= d))[:, None] & ((xs >= a) & (xs <= b))[None]
free &= ~wider(g, round(BODY / CELL))
free = reached(free, (int((0 - Y0) / CELL), int((0 - X0) / CELL)))
T = [triangles(o) for n in ('ground', 'end_houses') for o in bpy.data.collections[n].all_objects if o.type == 'MESH' and o.data.polygons]
T += [triangles(bpy.data.objects['ichiraku_paving'])]
T = np.concatenate([t[t[:, :, 2].min(1) < .5] for t in T])
tree = BVHTree.FromPolygons(T.reshape(-1, 3).tolist(), np.arange(len(T) * 3).reshape(-1, 3).tolist())
out, low = np.full(g.shape, 255, np.uint8), 0
for v, u in zip(*np.where(free)):
    h = tree.ray_cast(Vector((xs[u], ys[v], .45)), Vector((0, 0, -1)), 2)[0]
    low += h is None
    out[v, u] = int(np.clip(round((h.z if h else 0) * 100) + 20, 0, 254))
out.tofile(work('walk', 'plan.bin'))
json.dump(dict(cell=CELL, x0=X0, y0=Y0, nx=nx, ny=ny), open(work('walk', 'plan.json'), 'w'))
pts = []
for y in np.arange(.2, 53, 2.0):
    for x in np.arange(-8, 8.1, 2.0):
        d = (xs[None] - x) ** 2 + (ys[:, None] - y) ** 2
        d[~free] = 1e9
        v, u = np.unravel_index(d.argmin(), d.shape)
        if d[v, u] < 1.1 ** 2:
            p = (round(float(xs[u]), 2), round(float(ys[v]), 2), round((out[v, u] - 20) / 100 + 1.6, 2))
            if all((p[0] - q[0]) ** 2 + (p[1] - q[1]) ** 2 > 1 for q in pts):
                pts.append(p)
json.dump(pts, open(work('walk', 'points.json'), 'w'))
sys.path.insert(0, TOOLS)
import kit  # noqa: E402
kit.view_table(work('walk', 'view.bin'))                                      # (the page's view)
print('PLAN', out.shape, int(free.sum()), 'free cells', len(pts), 'points', low, 'without ground', np.unique(out).tolist())
