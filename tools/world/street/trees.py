"""A tree for the page: looked at from the page's place, cut into slices of depth, each slice a relief of small cells at its leaves'
own distance with its picture cut out round them, so that the leaves slide on each other when one tilts:
blender -b --factory-startup -P trees.py -- cherry|dojo|machines 24       (samples; writes out/tree_NAME.glb)"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import CX, F, OTHERS, args, at, frame, source, webp, work, write_glb  # noqa: E402
import bpy  # noqa: E402
import numpy as np  # noqa: E402

# the box in the painting's px; the slices (None: as many, of as many leaves each); a cell in px; the WebP's quality
TREES = {'cherry': ((740, 20, 1080, 520), [30, 49, 54, 59, 90], 20, 80), 'dojo': ((-60, -60, 300, 560), 8, 12, 76), 'machines': ((300, 400, 480, 620), 5, 8, 80)}
K = 2


def depth_material():
    m = bpy.data.materials.new('depth')
    m.use_nodes = True
    t = m.node_tree
    t.nodes.clear()
    e, g, s, o = [t.nodes.new('ShaderNode' + n) for n in ('Emission', 'NewGeometry', 'SeparateXYZ', 'OutputMaterial')]
    t.links.new(g.outputs['Position'], s.inputs[0])
    t.links.new(s.outputs['Y'], e.inputs['Strength'])
    t.links.new(e.outputs[0], o.inputs[0])
    return m


def picture(path):
    im = bpy.data.images.load(path, check_existing=False)
    im.colorspace_settings.name = 'Non-Color'
    im.alpha_mode = 'CHANNEL_PACKED'
    w, h = im.size
    a = np.empty(w * h * 4, np.float32)
    im.pixels.foreach_get(a)
    bpy.data.images.remove(im)
    return a.reshape(h, w, 4)[::-1].copy()


def slices(name, samples):
    sys.path.insert(0, source(OTHERS['trees'][1]))
    import cherry
    import kit
    import trees_left
    box, cut = TREES[name][:2]
    kit.new_scene()
    cam = kit.painting_camera()
    kit.evening_light()
    cherry.build() if name == 'cherry' else trees_left.dojo_tree() if name == 'dojo' else trees_left.machines_tree()
    sc = bpy.context.scene
    if isinstance(cut, int):
        y = [p.y for p in (i.matrix_world.translation for i in bpy.context.evaluated_depsgraph_get().object_instances if i.is_instance and i.object.type == 'MESH' and not i.object.hide_render)
             if p.y > .5 and box[0] - 40 < CX + F * p.x / p.y < box[2] + 40]
        cut = [max(.3, min(y) - 1.5), *np.percentile(y, np.linspace(0, 100, cut + 1)[1:-1]), max(y) + 6]
    frame(cam, sc.render, box, K)
    sc.render.film_transparent, sc.render.use_compositing = True, False
    depth, out = depth_material(), []
    im = sc.render.image_settings
    for a, b in zip(cut, cut[1:]):
        cam.data.clip_start, cam.data.clip_end = a, b                        # (for the eye only: the light comes through the whole tree)
        bpy.context.view_layer.material_override = None
        kit.quality(False, samples)
        sc.cycles.filter_width = 1.0
        im.file_format, im.color_mode, im.color_depth, sc.render.filepath = 'PNG', 'RGBA', '8', work('slice.png')
        bpy.ops.render.render(write_still=True)
        col = picture(work('slice.png'))
        bpy.context.view_layer.material_override = depth
        sc.cycles.samples, sc.cycles.use_denoising = 4, False
        im.file_format, im.color_mode, im.color_depth, sc.render.filepath = 'OPEN_EXR', 'RGBA', '32', work('slice.exr')
        bpy.ops.render.render(write_still=True)
        out.append(((col * 255).round(), picture(work('slice.exr'))[..., [0, 3]]))
    return out


def bleed(a, n=12):
    """the leaves' colours carried past their edges, so that no dark rim shows round them"""
    rgb, full = a[..., :3].copy(), a[..., 3] > 24
    rgb[~full] = 0
    w = full.astype(float)
    for _ in range(n):
        s, c = np.zeros_like(rgb), np.zeros_like(w)
        for d in ((0, 1), (1, 0), (0, -1), (-1, 0), (1, 1), (-1, -1), (1, -1), (-1, 1)):
            s += np.roll(rgb * w[..., None], d, (0, 1))
            c += np.roll(w, d, (0, 1))
        m = (w == 0) & (c > 0)
        rgb[m] = s[m] / c[m][:, None]
        w[m] = 1
    rgb[w == 0] = rgb[full].mean(0)
    return rgb


def relief(name, i, a, z):
    (u0, v0, u1, v1), _, cell, quality = TREES[name]
    al, c = a[..., 3], cell * K
    h, w = al.shape
    ny, nx = -(-h // c), -(-w // c)

    def cells(x, how):
        q = np.zeros((ny * c, nx * c))
        q[:h, :w] = x
        return how(q.reshape(ny, c, nx, c), (1, 3))
    on = cells(al > 10, np.any)
    d, n = cells(z[..., 0], np.sum), cells(z[..., 1], np.sum)
    d, n = np.where(n > .5, d / np.maximum(n, 1e-6), 0), (n > .5).astype(float)
    vd, vn = np.zeros((ny + 1, nx + 1)), np.zeros((ny + 1, nx + 1))
    for y in (0, 1):
        for x in (0, 1):
            vd[y:ny + y, x:nx + x] += d * n
            vn[y:ny + y, x:nx + x] += n
    vd, vn = vd / np.maximum(vn, 1), (vn > 0).astype(float)
    for _ in range(40):                                                      # (the corners' depths, evened with their neighbours')
        s, m = vd * vn * 2, vn * 2
        for ax in (0, 1):
            for q in (1, -1):
                s, m = s + np.roll(vd * vn, q, ax), m + np.roll(vn, q, ax)
        vd, vn = np.where(m > 0, s / np.maximum(m, 1e-9), vd), np.maximum(vn, np.where(m > 0, .05, 0))
    vd = np.where(vd <= 0, np.median(vd[vd > 0]), vd)
    if name == 'machines':                                                   # (its lowest leaves pass behind the oden bar's front, its lantern and noren)
        u, v = np.meshgrid(u0 + np.arange(nx + 1) * cell, v0 + np.arange(ny + 1) * cell)
        low = (u >= 394) & (v >= 532)
        vd[low] = np.maximum(vd, 5.07 * F / np.maximum(700 - u, 1) + .5)[low]
    ys, xs = np.where(on)
    r0, r1, q0, q1 = ys.min() * c, min(h, (ys.max() + 1) * c), xs.min() * c, min(w, (xs.max() + 1) * c)
    P, T, I, index = [], [], [], {}

    def corner(y, x):
        if (y, x) not in index:
            index[y, x] = len(P)
            px, py = min(x * c, w), min(y * c, h)
            P.append(at(u0 + px / K, v0 + py / K, vd[y, x]))
            T.append(((px - q0) / (q1 - q0), (py - r0) / (r1 - r0)))
        return index[y, x]
    for y, x in zip(ys, xs):
        n = [corner(y, x), corner(y + 1, x), corner(y + 1, x + 1), corner(y, x + 1)]
        I += [n[0], n[1], n[2], n[0], n[2], n[3]]
    pic = np.dstack([bleed(a), al])[r0:r1, q0:q1].round().clip(0, 255).astype(np.uint8)
    n = 'tree_%s_%d' % (name, i)
    return n, n, P, T, I, webp(pic, quality=quality, alpha_quality=85, exact=True)


if __name__ == '__main__':
    who, n = args()[0], int(args()[1]) if len(args()) > 1 else 24
    s = slices(who, n)
    os.makedirs(work('out', ''), exist_ok=True)
    write_glb(work('out', 'tree_%s.glb' % who), [relief(who, i, a, z) for i, (a, z) in enumerate(s) if (a[..., 3] > 40).mean() > .002])
