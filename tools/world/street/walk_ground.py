"""The ground one walks on (the assembly's own street.py, at its commit in common.GROUND), seen from right above, the houses there
for their light only, laid on its relief; and, for the painting's place alone, the same seen from there with its reflections. Two
pictures each, the sky's light and the lamps' (kit.light_code), and whose lamp it is (walk/ground_w.webp: three tiles of three):
blender -b --factory-startup -P walk_ground.py -- 32 [near mid crossing plaza far sol whose]    (samples of the lamps' light, 0: the
pictures are there; writes walk/ground.glb, walk/sol.glb)"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import CX, CY, EYE, F, GROUND, TOOLS, args, frame, source, webp, work, write_glb  # noqa: E402
sys.path.insert(0, TOOLS)
import bmesh  # noqa: E402
import bpy  # noqa: E402
import kit  # noqa: E402
import numpy as np  # noqa: E402
from trees import picture  # noqa: E402
from walk_bake import SKY  # noqa: E402

# name: (x0, x1, y0, y1, px a metre, the WebP's quality)
MAPS = {'near': (-5.8, 4.9, -3.0, 13.0, 84, 86), 'mid': (-5.8, 4.9, 13.0, 28.9, 84, 86), 'crossing': (-12, 12, 28.7, 43.5, 56, 84),
        'plaza': (-5.6, 4.6, 43.4, 52.9, 100, 84), 'left': (-17, -5.75, -3.0, 28.9, 42, 82), 'right': (4.85, 15, -3.0, 28.9, 42, 82),
        'cross_left': (-46, -11.9, 28.7, 43.7, 36, 80), 'cross_right': (11.9, 46, 28.7, 43.7, 36, 80), 'far': (-60, 60, -40, 53.0, 12, 84)}
WHOSE = (-12, 12, -3, 53)                                                     # (what ground_w.webp covers; read by the page, walk.js)
TILES = ((('dojo',), ('dagashiya',), ('vending',)), (('oden',), ('arcade',), ('ichiraku',)), (('pole',), ('center',), ('end_houses', 'kirua_house', 'tower', 'building_b')))
FOOT = (-5.025, 16.05, 24.55)
K, Y1, Y2, UP = 2.80, 28.8, 43.5, .15                                         # the kerbs' line, the crossing street's two edges, the walks' height


def prepare():
    sys.path.append(source(GROUND))
    bpy.ops.wm.open_mainfile(filepath=work('street.blend'))
    sc = bpy.context.scene
    for o in list(bpy.data.collections['ground'].all_objects):
        bpy.data.objects.remove(o)
    import street
    street.ROOT = os.path.dirname(os.path.dirname(source(GROUND)))
    c = bpy.data.collections.new('walked')
    sc.collection.children.link(c)
    street.CROSS_TINT = (1.0, 1.0, 1.0)                                        # (one asphalt everywhere)
    street.build(c)
    for o in list(c.all_objects):                                              # (no repairs nor covers in the crossing, no lanes over the plain: from a walker's height they read as holes)
        if o.name.startswith('street_back_lanes'):
            bpy.data.objects.remove(o)
        elif o.name.startswith(('street_patch', 'street_manhole')):
            bm = bmesh.new()
            bm.from_mesh(o.data)
            bmesh.ops.delete(bm, geom=[f for f in bm.faces if (o.matrix_world @ f.calc_center_median()).y > 28], context='FACES')
            bm.to_mesh(o.data)
            bm.free()
    print('GROUND', [(o.name, len(o.data.polygons)) for o in c.all_objects if o.type == 'MESH'], flush=True)
    kit.painting_camera()
    kit.evening_light(bloom=0)
    street.light_links(sc)
    mine = {o.name for o in c.all_objects}
    for o in bpy.data.objects:
        if o.type == 'MESH' and o.name not in mine:
            o.visible_camera = False
            if o.name.startswith(('ichiraku_paving', 'oden_pavement', 'center_ground', 'char_')) or 'obaachan' in o.name:
                o.hide_render = True
    return sc


def above(sc, name, samples):
    x0, x1, y0, y1, k, _ = MAPS[name]
    over(sc, x0, x1, y0, y1, k)
    both(sc, samples if name != 'far' else max(8, samples // 2), 'ground_' + name)


def over(sc, x0, x1, y0, y1, k):
    d = bpy.data.cameras.new('above')
    d.type, d.sensor_fit, d.ortho_scale, d.clip_end = 'ORTHO', 'HORIZONTAL', x1 - x0, 100
    o = bpy.data.objects.new('above', d)
    sc.collection.objects.link(o)
    o.location = ((x0 + x1) / 2, (y0 + y1) / 2, 40)
    sc.camera = o
    r = sc.render
    r.resolution_x, r.resolution_y, r.resolution_percentage = round((x1 - x0) * k), round((y1 - y0) * k), 100


def both(sc, samples, file):
    """the picture under the sky's light, then under the lamps'"""
    im = sc.render.image_settings
    sc.render.use_compositing = False
    for what in ('sky', 'lamps'):
        back = kit._only_light(SKY, what)
        kit.quality(False, samples if what == 'lamps' else max(8, samples // 2))
        sc.render.use_persistent_data = False
        im.file_format, im.color_mode, im.color_depth, sc.render.filepath = 'OPEN_EXR', 'RGB', '16', work('walk', '%s_%s.exr' % (file, what))
        bpy.ops.render.render(write_still=True)
        back()


def whose(sc):
    """which building's lamps light each place: a light group each"""
    x0, x1, y0, y1 = WHOSE
    k, vl, im = 12, bpy.context.view_layer, sc.render.image_settings
    over(sc, x0, x1, y0, y1, k)
    back = kit._only_light(SKY, 'lamps')
    for i in range(9):
        vl.lightgroups.add(name='g%d' % i)
        for p in TILES[i // 3][i % 3]:
            for o in bpy.data.collections[p].all_objects:
                o.lightgroup = 'g%d' % i
    kit.quality(False, 96)
    sc.cycles.use_denoising = sc.cycles.use_adaptive_sampling = False
    im.media_type = 'MULTI_LAYER_IMAGE'
    im.file_format, sc.render.filepath = 'OPEN_EXR_MULTILAYER', work('walk', 'whose.exr')
    bpy.ops.render.render(write_still=True)
    back()


def shares():
    import OpenImageIO as oiio
    f, g, i = oiio.ImageInput.open(work('walk', 'whose.exr')), [None] * 9, 0
    while f.seek_subimage(i, 0):                                               # (a light group each)
        n = str(f.spec().getattribute('name'))
        if 'Combined_g' in n:
            g[int(n[-1])] = np.asarray(f.read_image(i, 0, 0, 3, oiio.FLOAT)).reshape(f.spec().height, f.spec().width, 3).sum(-1)
        i += 1
    g = np.stack(g, -1)
    g = np.maximum(g, 0) + 1e-5
    for _ in range(3):                                                        # (evened: it is only a share)
        g = sum(np.roll(g, d, (0, 1)) for d in ((0, 0), (0, 1), (1, 0), (0, -1), (-1, 0), (1, 1), (-1, -1), (1, -1), (-1, 1))) / 9
    g = (g / g.sum(-1, keepdims=True) * 255).round().astype(np.uint8)
    with open(work('walk', 'ground_w.webp'), 'wb') as fh:
        fh.write(webp(np.concatenate([g[..., i:i + 3] for i in (0, 3, 6)], 1), quality=90))


def probe():
    """how much the lamps light each place, small and soft, for who stands there: ground_p.webp, over WHOSE, 4 px a metre"""
    x0, x1, y0, y1 = WHOSE
    k = 4
    out = np.zeros((int((y1 - y0) * k), int((x1 - x0) * k), 3), np.float32)
    for n in ('left', 'right', 'near', 'mid', 'crossing', 'plaza'):
        f = work('walk', 'ground_%s_lamps.exr' % n)
        if not os.path.exists(f):
            continue
        a, (u0, u1, v0, v1, px, _) = picture(f)[..., :3], MAPS[n]
        for j in range(out.shape[0]):
            y = y1 - (j + .5) / k
            r0, r1 = int((v1 - y - .25) * px), int((v1 - y + .25) * px)
            if r1 <= 0 or r0 >= a.shape[0]:
                continue
            row = a[max(r0, 0):r1].mean(0)
            for i in range(out.shape[1]):
                x = x0 + (i + .5) / k
                c0, c1 = int((x - .25 - u0) * px), int((x + .25 - u0) * px)
                if c0 >= 0 and c1 <= a.shape[1]:
                    out[j, i] = row[c0:c1].mean(0)
    with open(work('walk', 'ground_p.webp'), 'wb') as fh:
        fh.write(webp((kit.light_code(out) * 255).round().astype(np.uint8), lossless=True))


def low(what):
    """from above the wet ground shows the blue of its sky only; seen as one walks it is duller: how much, by what the painting's
    place sees of the same spots (the road, the left walk, the right one)"""
    from ground import BOX
    sol, out = picture(work('walk', 'sol_%s.exr' % what))[..., :3], []
    top = {n: picture(work('walk', 'ground_%s_%s.exr' % (n, what)))[..., :3] for n in ('near', 'mid')}
    for xa, xb, z in ((-1.9, 1.9, 0), (-4.4, -3.1, UP), (3.1, 4.3, UP)):
        k = []
        for y in np.arange(6.5, 20, .07):
            x0, x1, y0, y1, px, _ = MAPS['near' if y < 13 else 'mid']
            x = np.arange(xa, xb, .03)
            u, v = (CX + F * x / y - BOX[0]) * 2, np.full(len(x), (CY + F * (EYE - z) / y - BOX[1]) * 2)
            ok = (u >= 0) & (u < sol.shape[1]) & (v < sol.shape[0])
            a = top['near' if y < 13 else 'mid'][np.full(ok.sum(), int((y1 - y) * px)), ((x[ok] - x0) * px).astype(int)]
            k.append(sol[v[ok].astype(int), u[ok].astype(int)] / np.maximum(a, 1e-4))
        k = np.median(np.concatenate(k), 0)
        out.append(k if what == 'sky' else np.clip(k, .3, 1.2))
    print('LOW', what, np.round(out, 2).tolist(), flush=True)
    return out


def coded(file, quality, gain=None):
    out = []
    for what in ('sky', 'lamps'):
        a = picture(work('walk', '%s_%s.exr' % (file, what)))[..., :3]
        if gain is not None:
            a = a * gain(a.shape, LOW[what])
        out.append(webp((kit.light_code(a) * 255).round().astype('uint8'), quality=quality))
    return tuple(out)


def dull(name, shape, low_):
    x0, x1, y0, y1, k, _ = MAPS[name]
    x, y = x0 + (np.arange(shape[1]) + .5) / k, y1 - (np.arange(shape[0]) + .5) / k
    g = np.tile(low_[0], (*shape[:2], 1))
    walk = ((y < Y1) | (y > Y2))[:, None]
    for side, i in ((x < -K, 1), (x > K, 2)):
        g[walk & side[None]] = low_[i]
    return g


def relief():
    """each picture on its piece of ground: the walks, the kerbs' faces, the road"""
    out = []
    for name, (x0, x1, y0, y1, k, q) in MAPS.items():
        if name == 'plaza' or not os.path.exists(work('walk', 'ground_%s_lamps.exr' % name)):      # (the end houses have their own terrace)
            continue
        P, T, I = [], [], []

        def quad(a, b, c, d, t=None):                                          # (corners; t: where each is read in the picture, else right above)
            n = len(P)
            P.extend((a, b, c, d))
            T.extend([((x - x0) / (x1 - x0), (y1 - y) / (y1 - y0)) for x, y in (t or [p[:2] for p in (a, b, c, d)])])
            I.extend((n, n + 1, n + 2, n, n + 2, n + 3))
        low = -.03 if name == 'far' else 0
        cut = lambda a, b, lo, hi: (max(a, lo), min(b, hi))
        for (a, b), z in (((y0, Y1), None), ((Y1, Y2), 0), ((Y2, y1), UP)):
            a, b = cut(a, b, y0, y1)
            if b <= a:
                continue
            for xa, xb, h in ((x0, -K, UP), (-K, K, 0), (K, x1, UP)) if z is None else ((x0, x1, z),):
                xa, xb = cut(xa, xb, x0, x1)
                nx, ny = max(1, round((xb - xa) / 4)), max(1, round((b - a) / 4))
                for i in range(nx):
                    for j in range(ny):
                        u0, u1, v0, v1 = xa + (xb - xa) * i / nx, xa + (xb - xa) * (i + 1) / nx, a + (b - a) * j / ny, a + (b - a) * (j + 1) / ny
                        quad((u0, v0, h + low), (u1, v0, h + low), (u1, v1, h + low), (u0, v1, h + low))
            if z is None and name in ('near', 'mid'):
                for s in (-1, 1):                                              # (a kerb's face, read on the edge of its stone)
                    quad((s * K, a, 0), (s * K, b, 0), (s * K, b, UP), (s * K, a, UP), [(s * (K + .03), a), (s * (K + .03), b), (s * (K + .12), b), (s * (K + .12), a)])
        if name == 'mid' or name.startswith('cross'):
            for xa, xb in ((x0, min(x1, -K)), (max(x0, K), x1)):
                e = Y1 - .03 if name == 'mid' else Y1 - .04
                if name == 'mid':
                    quad((xa, Y1, 0), (xb, Y1, 0), (xb, Y1, UP), (xa, Y1, UP), [(xa, e), (xb, e), (xb, e - .1), (xa, e - .1)])
                else:
                    for p, r in ((max(xa, x0), min(xb, -5.8)), (max(xa, 4.9), min(xb, x1))):
                        if r > p:
                            quad((p, Y1, 0), (r, Y1, 0), (r, Y1, UP), (p, Y1, UP), [(p, e), (r, e), (r, e - .05), (p, e - .05)])
        if name == 'mid':                                                      # (the oden bar's foot, which stood back in the dark under its sill)
            quad((FOOT[0], FOOT[1], UP - .01), (FOOT[0], FOOT[2], UP - .01), (FOOT[0], FOOT[2], .278), (FOOT[0], FOOT[1], .278), [(-4.7, FOOT[1]), (-4.7, FOOT[2]), (-4.6, FOOT[2]), (-4.6, FOOT[1])])
        if name.startswith('cross_'):                                          # (before the end houses: their own terrace's edge)
            quad((x0, Y2, 0), (x1, Y2, 0), (x1, Y2, UP), (x0, Y2, UP), [(x0, Y2 + .03), (x1, Y2 + .03), (x1, Y2 + .12), (x0, Y2 + .12)])
        P = np.array(P)[:, [0, 2, 1]] * (1, 1, -1)
        out.append(('ground_' + name, 'ground', P, T, I, coded('ground_' + name, q, lambda s, g: dull(name, s, g))))
    write_glb(work('walk', 'ground.glb'), out, blend=False)


if __name__ == '__main__':
    a = args()
    n, which = int(a[0]) if a else 32, a[1:] or [*MAPS, 'sol', 'whose']
    if n:
        sc = prepare()
        for w in which:
            if w in MAPS:
                above(sc, w, n)
        if 'sol' in which:
            import ground
            sc.camera = cam = kit.painting_camera()
            frame(cam, sc.render, ground.BOX, 2)
            both(sc, n, 'sol')
        if 'whose' in which:
            whose(sc)
    shares()
    probe()
    import ground
    ground.relief(coded('sol', 84), work('walk', 'sol.glb'))
    LOW = {w: low(w) for w in ('sky', 'lamps')}
    # (walk/ground.glb is matter_ground.py's now)
