"""The street's ground, as the painting has it: dark wet asphalt with its worn paint, thin puddles along the gutters, the two
walks in rows, the street which crosses behind the zebra. Rendered once from the page's place, the houses there for their light
and their reflections only, and laid on its own relief:
blender -b --factory-startup -P ground.py -- 48   (samples; writes out/sol.glb)"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import CX, CY, EYE, F, PARTS, TOOLS, args, frame, webp, work, write_glb  # noqa: E402

sys.path.insert(0, TOOLS)
import bpy  # noqa: E402
import kit  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Vector  # noqa: E402


def road_mat():
    def make(mt, g):
        p = g.n('ShaderNodeNewGeometry').outputs['Position']
        x, y, _ = g.sep(p)[:3]
        fine, stone_ = g.noise(p, 150, 4, 0.72), g.n('ShaderNodeTexVoronoi', {'Vector': p, 'Scale': 70.0}).outputs['Distance']
        mid, big = g.noise(g.v('MULTIPLY', p, (1, 0.35, 1)), 5, 5, 0.65), g.noise(g.v('MULTIPLY', p, (1, 0.4, 1)), 0.9, 4, 0.6)
        c = g.mix(g.step(fine, 0.34, 0.68), (0.004, 0.008, 0.027), (0.075, 0.108, 0.235))
        c = g.mix(g.step(stone_, 0.0, 0.22, 0.75, 0), c, (0.10, 0.13, 0.23))
        gr = g.noise(p, 62, 2, 0.8)
        c = g.v('SCALE', c, g.step(gr, 0.36, 0.64, 0.45, 1.75))
        st = g.noise(g.v('MULTIPLY', p, (0.45, 5.0, 1)), 1.6, 3, 0.6)
        c = g.v('SCALE', c, g.step(st, 0.50, 0.62, 1.0, 0.66))
        c = g.v('SCALE', c, g.step(big, 0.3, 0.7, 0.94, 1.05))
        # the joint of two layings, a patch, hair cracks
        cr = g.n(
            'ShaderNodeTexVoronoi',
            {
                'Vector': g.v(
                    'ADD', g.v('MULTIPLY', p, (0.55, 0.30, 1)), g.v('SCALE', g.n('ShaderNodeTexNoise', {'Vector': p, 'Scale': 2.2}).outputs['Color'], 0.5)
                ),
                'Scale': 1.0,
            },
        )
        cr.feature = 'DISTANCE_TO_EDGE'
        c = g.v('SCALE', c, g.step(cr.outputs['Distance'], 0.0, 0.010, 0.35, 1))

        # where the rain stands: a few thin ones, drawn out along the street, by the gutters mostly; and damp round them
        def pool(cx, cy, rx, ry):
            return g.m(
                'SQRT', g.m('ADD', g.m('POWER', g.m('DIVIDE', g.m('SUBTRACT', x, cx), rx), 2.0), g.m('POWER', g.m('DIVIDE', g.m('SUBTRACT', y, cy), ry), 2.0))
            )

        d = None
        for q in POOLS:
            v = pool(*q)
            d = v if d is None else g.m('MINIMUM', d, v)
        edge = g.m('ADD', d, g.m('ADD', g.m('MULTIPLY', g.m('SUBTRACT', g.noise(p, 2.6, 4, 0.6), 0.5), 1.5), g.m('MULTIPLY', g.m('SUBTRACT', fine, 0.5), 0.10)))
        pm = g.step(edge, 1.0, 0.90)
        damp = g.step(edge, 1.9, 0.95)
        c = g.v('SCALE', c, g.m('SUBTRACT', 1.0, g.m('MULTIPLY', damp, 0.45)))
        r = g.m('SUBTRACT', g.m('ADD', 0.66, g.m('MULTIPLY', g.m('SUBTRACT', gr, 0.5), 0.25)), g.m('MULTIPLY', damp, 0.22))
        r = g.m('ADD', g.m('MULTIPLY', r, g.m('SUBTRACT', 1.0, pm)), g.m('MULTIPLY', pm, 0.045), clamp=True)
        nr = g.n(
            'ShaderNodeBump',
            {
                'Strength': g.m('MULTIPLY', g.m('SUBTRACT', 1.0, pm), 0.9),
                'Distance': 0.006,
                'Height': g.m('ADD', stone_, g.m('MULTIPLY', fine, 0.8)),
                'Normal': g.n('ShaderNodeBump', {'Strength': 0.38, 'Distance': 0.012, 'Height': g.noise(g.v('MULTIPLY', p, (0.5, 9, 1)), 1.0, 3, 0.5)}).outputs[
                    0
                ],
            },
        ).outputs[0]
        b = g.n(
            'ShaderNodeBsdfPrincipled',
            {
                'Base Color': c,
                'Roughness': r,
                'Normal': nr,
                'Specular IOR Level': g.m('ADD', 0.16, g.m('ADD', g.m('MULTIPLY', damp, 0.10), g.m('MULTIPLY', pm, 0.24))),
            },
        )
        g.nt.links.new(b.outputs[0], g.n('ShaderNodeOutputMaterial').inputs[0])

    return kit._cached('gn_road', (tuple(POOLS),), make)


POOLS = [
    (2.45, 15.2, 0.28, 3.2),
    (2.5, 10.6, 0.22, 1.3),
    (1.25, 8.1, 0.62, 0.34),
    (-2.5, 14.4, 0.26, 3.0),
    (-2.52, 9.6, 0.2, 1.6),
    (1.7, 18.3, 0.32, 1.5),
    (0.55, 13.1, 0.35, 0.6),
    (-1.35, 10.9, 0.3, 0.35),
    (-1.9, 24.9, 0.5, 0.5),
    (1.6, 30.5, 0.9, 1.4),
    (-1.2, 34, 1.1, 1.5),
]


def paint_mat():
    def make(mt, g):
        p = g.n('ShaderNodeNewGeometry').outputs['Position']
        a, b = g.noise(p, 120, 4, 0.75), g.noise(p, 9, 5, 0.7)
        worn = g.step(g.m('ADD', g.m('MULTIPLY', a, 0.55), g.m('MULTIPLY', b, 0.55)), 0.47, 0.56)  # 1: paint left
        c = g.mix(g.step(b, 0.3, 0.7), (0.11, 0.21, 0.60), (0.20, 0.345, 0.92))
        c = g.mix(g.step(g.sep(p)[1], 20.0, 23.5), c, (0.78, 0.40, 0.50))
        bs = g.n('ShaderNodeBsdfPrincipled', {'Base Color': c, 'Roughness': 0.62, 'Specular IOR Level': 0.2}).outputs[0]
        sh = g.n(
            'ShaderNodeMixShader', {0: g.m('SUBTRACT', 1.0, g.m('MULTIPLY', worn, 0.45), clamp=True), 1: g.n('ShaderNodeBsdfTransparent').outputs[0], 2: bs}
        ).outputs[0]
        ho = g.step(g.m('ADD', g.m('MULTIPLY', a, 0.6), g.m('MULTIPLY', b, 0.4)), 0.495, 0.55)
        sh = g.n('ShaderNodeMixShader', {0: ho, 1: sh, 2: g.n('ShaderNodeBsdfTransparent').outputs[0]}).outputs[0]
        g.nt.links.new(sh, g.n('ShaderNodeOutputMaterial').inputs[0])

    return kit._cached('gn_paint', (1,), make)


def slab_mat(warm):
    def make(mt, g):
        p, d, tn, has = kit._coords(g)
        wp = g.n('ShaderNodeNewGeometry').outputs['Position']
        y = g.sep(wp)[1]
        a, m, b = g.noise(wp, 190, 3, 0.68), g.noise(wp, 14, 5, 0.65), g.noise(wp, 1.1, 4, 0.55)
        cold = g.mix(g.step(a, 0.32, 0.7), (0.020, 0.033, 0.088), (0.056, 0.084, 0.205))
        hot = g.mix(g.step(a, 0.32, 0.7), (0.075, 0.038, 0.040), (0.17, 0.088, 0.085))
        c = g.mix(g.step(y, 9.8, 18.0) if warm else g.step(y, 16.0, 34.0, 0, 0.5), cold, hot)
        if warm:  # (lighter by the drinks machines, which shine on it)
            c = g.v('SCALE', c, g.m('MULTIPLY', g.step(y, 10.4, 12.4, 1, 2.0), g.step(y, 14.5, 17.5, 1, 0.59)))
        c = g.v('SCALE', c, g.m('ADD', 0.60, g.m('MULTIPLY', tn, 0.8)))
        c = g.v('SCALE', c, g.step(m, 0.3, 0.7, 0.78, 1.15))
        c = g.v('SCALE', c, g.step(d, 0.0, 0.012, 0.25, 1))
        film = g.step(g.m('ADD', b, g.m('MULTIPLY', g.m('SUBTRACT', m, 0.5), 0.18)), 0.56, 0.64)
        damp = g.step(b, 0.42, 0.58)
        r = g.m('SUBTRACT', g.m('SUBTRACT', 0.58, g.m('MULTIPLY', damp, 0.20)), g.m('MULTIPLY', film, 0.30), clamp=True)
        nr = g.n('ShaderNodeBump', {'Strength': g.m('SUBTRACT', 0.6, g.m('MULTIPLY', film, 0.5)), 'Distance': 0.002, 'Height': g.m('ADD', a, m)}).outputs[0]
        bs = g.n(
            'ShaderNodeBsdfPrincipled', {'Base Color': c, 'Roughness': r, 'Normal': nr, 'Specular IOR Level': g.m('ADD', 0.22, g.m('MULTIPLY', film, 0.22))}
        )
        g.nt.links.new(bs.outputs[0], g.n('ShaderNodeOutputMaterial').inputs[0])

    return kit._cached('gn_slab', (warm,), make)


def build():
    c = bpy.data.collections.get('ground')
    if c:
        for o in list(c.all_objects):
            bpy.data.objects.remove(o)
    else:
        c = bpy.data.collections.new('ground')
        bpy.context.scene.collection.children.link(c)
    b = kit.Build('g_road')
    b.sheet(lambda u, v: (-2.82 + 5.64 * u, -3 + 31.0 * v, 0 * u), 1, 1, road_mat(), edge=False)
    b.sheet(lambda u, v: (-45 + 90 * u, 28.0 + 15.5 * v, 0 * u), 1, 1, road_mat(), edge=False)
    b.done((0, 0, 0), '-Y', c)

    def walk(x0, x1, y0, y1, sgn, warm, seed):
        kit.paving(
            y1 - y0,
            abs(x1 - x0),
            slab=(0.60, 0.28),
            mat=slab_mat(warm),
            at=(x0, (y0 + y1) / 2, 0),
            face='-X' if sgn > 0 else '+X',
            coll=c,
            name='g_walk%d' % seed,
            seed=seed,
        )

    walk(2.8, 4.62, -3, 7.198, 1, False, 1)
    walk(2.8, 4.62, 11.402, 21.4, 1, False, 2)
    walk(2.8, 9, 21.4, 28.0, 1, False, 3)
    walk(-2.8, -5.75, -3, 11.2, -1, True, 4)
    walk(-2.8, -9.6, 11.2, 28.0, -1, True, 5)
    b = kit.Build('g_side')
    m = kit.asphalt(wet=0.3, puddles=0)
    b.sheet(lambda u, v: (-60 + 54.3 * u, -4 + 31.9 * v, 0 * u + 0.10), 1, 1, m, edge=False)
    b.sheet(lambda u, v: (4.62 + 55 * u, -4 + 31.9 * v, 0 * u + 0.10), 1, 1, m, edge=False)
    b.done((0, 0, 0), '-Y', c)
    P = paint_mat()
    z = 0.003
    b = kit.Build('g_paint')

    def band(x0, x1, y0, y1):
        b.sheet(lambda u, v: (x0 + (x1 - x0) * u, y0 + (y1 - y0) * v, z + 0 * u), 1, 1, P, edge=False)

    for i in range(5):
        cx = -1.82 + i * 0.91
        band(cx - 0.225, cx + 0.225, 22.95, 26.95)
    band(-2.38, 2.38, 20.31, 20.81)
    band(-2.25, -2.10, 3, 20.31)
    band(2.10, 2.25, 3, 20.31)
    b.done((0, 0, 0), '-Y', c)
    kit.letters_from_poster('tomare', mode='painted', colour=P, coll=c, name='g_tomare')
    return c


def render(samples, k=2):
    """the ground alone for the eye, everything for its light"""
    bpy.ops.wm.open_mainfile(filepath=work('street.blend'))
    sc, cam = bpy.context.scene, kit.painting_camera()
    kit.evening_light(bloom=0)
    build()
    bpy.context.view_layer.update()
    for n in PARTS:
        for o in [o for o in bpy.data.collections[n].all_objects if o]:
            if o.type == 'MESH' and o.name != 'ichiraku_paving':
                o.visible_camera = False
            if o.name.startswith('oden_pavement'):
                o.hide_render = True
    bpy.data.objects['p_lamp'].data.energy *= 0.28  # (its pool on the road is hardly seen in the painting)

    def amber(at, aim, watts, colour, spread):  # the light of Ichiraku's door on the walk
        d = bpy.data.lights.new('amber', 'SPOT')
        d.energy, d.color, d.shadow_soft_size, d.spot_size, d.spot_blend = watts, colour, 0.12, spread, 1
        o = bpy.data.objects.new('amber', d)
        sc.collection.objects.link(o)
        o.location, o.rotation_euler = at, (Vector(aim) - Vector(at)).to_track_quat('-Z', 'Y').to_euler()
        o.visible_glossy = False

    amber((3.6, 7.6, 2.4), (3.05, 6.5, 0.15), 640, (1, 0.50, 0.20), 0.95)
    amber((3.9, 9.0, 2.6), (3.5, 8.6, 0.15), 110, (1, 0.72, 0.52), 1.5)
    kit.quality(False, samples)
    frame(cam, sc.render, BOX, k)
    sc.render.image_settings.file_format, sc.render.filepath = 'PNG', work('ground.png')
    bpy.ops.render.render(write_still=True)


BOX = (-40, 606, 1496, 846)


def relief(pictures=None, path=None):
    """the walks, the kerbs, the road, in small quads, each corner at its own place in the picture"""
    u0, v0, u1, v1 = BOX
    ys = [5.1]
    while ys[-1] < 27.5:
        ys.append(ys[-1] * 1.022)
    ys[-1] = 28.0
    while ys[-1] < 43:
        ys.append(ys[-1] * 1.022)
    ys.append(43.5)
    seg = lambda a, b, n: [(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n) for i in range(n + 1)]
    section = [
        seg((-60, 0.15), (-9.6, 0.15), 12),
        seg((-9.6, 0.15), (-2.8, 0.15), 6),
        seg((-2.8, 0.15), (-2.8, 0), 1),
        seg((-2.8, 0), (2.8, 0), 6),
        seg((2.8, 0), (2.8, 0.15), 1),
        seg((2.8, 0.15), (4.62, 0.15), 2),
        seg((4.62, 0.15), (60, 0.15), 14),
    ]
    P, index, I = [], {}, []
    for s in section:
        for (x0, z0), (x1, z1) in zip(s, s[1:]):
            for y0, y1 in zip(ys, ys[1:]):
                if y0 >= 27.99:  # (the crossing street)
                    if z0 != z1:
                        continue
                    q = [(x0, y0, 0), (x1, y0, 0), (x1, y1, 0), (x0, y1, 0)]
                else:
                    q = [(x0, y0, z0), (x1, y0, z1), (x1, y1, z1), (x0, y1, z0)]
                u = [CX + F * p[0] / p[1] for p in q]
                if max(u) < u0 + 2 or min(u) > u1 - 2:
                    continue
                n = []
                for p in q:
                    if p not in index:
                        index[p] = len(P)
                        P.append(p)
                    n.append(index[p])
                I += [n[0], n[1], n[2], n[0], n[2], n[3]]
    P = np.array(P)
    T = np.stack([(CX + F * P[:, 0] / P[:, 1] - u0) / (u1 - u0), (CY + F * (EYE - P[:, 2]) / P[:, 1] - v0) / (v1 - v0)], 1)
    if pictures is None:
        pictures = webp((kit.read_png(work('ground.png'))[..., :3] * 255).round().astype('uint8'), quality=84)
    os.makedirs(work('out', ''), exist_ok=True)
    write_glb(path or work('out', 'sol.glb'), [('sol', 'sol', P[:, [0, 2, 1]] * (1, 1, -1), T, I, pictures)], blend=False)


if __name__ == '__main__':
    n = int(args()[0]) if args() else 48
    if n:  # (0: the picture is there already)
        render(n)
    relief()
