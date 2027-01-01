"""The lamps' halos, which the baking cannot hold: the street rendered with its bloom (and Ichiraku's own halos) and without, the
difference laid as a relief at the lamps' depth; the page adds it to what is there:
blender -b --factory-startup -P halo.py        (the pictures)
python3 halo.py                                (out/halo.glb; needs Pillow)"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import TOOLS, at, frame, webp, work, write_glb  # noqa: E402
import numpy as np  # noqa: E402
try:
    import bpy
    sys.path.insert(0, TOOLS)
    import kit
except ImportError:
    bpy = None

BOX, CELL = (-40, -20, 1496, 836), 24


def render():
    from trees import depth_material, picture
    bpy.ops.wm.open_mainfile(filepath=work('street.blend'))
    sc, cam = bpy.context.scene, kit.painting_camera()
    with bpy.data.libraries.load(work('parts', 'ichiraku.blend')) as (a, b):
        b.objects = [n for n in a.objects if n.startswith('ichiraku_halo')]
    halos = [o for o in b.objects if o]
    for o in halos:
        sc.collection.objects.link(o)
    r = sc.render
    for name, bloom in (('with', .16), ('without', 0)):
        kit.evening_light(bloom=bloom, stars=False)
        kit.quality(False, 28)
        r.use_persistent_data = False
        frame(cam, r, BOX, 1)
        for o in halos:
            o.hide_render = not bloom
        r.image_settings.file_format, r.filepath = 'PNG', work('halo_%s.png' % name)
        bpy.ops.render.render(write_still=True)
    bpy.context.view_layer.material_override = depth_material()
    r.use_compositing, r.film_transparent, sc.cycles.samples, sc.cycles.use_denoising = False, True, 2, False
    im = r.image_settings
    im.file_format, im.color_mode, im.color_depth, r.resolution_percentage, r.filepath = 'OPEN_EXR', 'RGBA', '32', 50, work('halo.exr')
    bpy.ops.render.render(write_still=True)
    np.save(work('halo_depth.npy'), picture(work('halo.exr'))[..., [0, 3]])


def relief():
    from PIL import Image, ImageFilter
    a, b = [np.array(Image.open(work('halo_%s.png' % n)).convert('RGB')).astype(float) for n in ('with', 'without')]
    d = np.array(Image.fromarray(np.clip(a - b, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.1))).astype(float)
    h, w = d.shape[:2]
    gain = np.full((h, w, 1), 1.25)
    gain[350:470, 1150:1330] = 2.1                                           # (Ichiraku's tubes: strong in the painting)
    d = np.clip((d - 2) * gain, 0, 255)
    z, n = np.moveaxis(np.load(work('halo_depth.npy')), 2, 0)
    ny, nx = -(-h // CELL), -(-w // CELL)

    def cells(x, c, how):
        q = np.zeros((ny * c, nx * c))
        q[:x.shape[0], :x.shape[1]] = x
        return how(q.reshape(ny, c, nx, c), (1, 3))
    on = cells(d.max(2), CELL, np.max) > 5
    sz, sn = cells(z, CELL // 2, np.sum), cells(n, CELL // 2, np.sum)
    sz, sn = np.where(sn > 1, sz / np.maximum(sn, 1e-6), 0), (sn > 1).astype(float)
    vd, vn = np.zeros((ny + 1, nx + 1)), np.zeros((ny + 1, nx + 1))
    for y in (0, 1):
        for x in (0, 1):
            vd[y:ny + y, x:nx + x] += sz * sn
            vn[y:ny + y, x:nx + x] += sn
    vd = np.where(vn > 0, vd / np.maximum(vn, 1), 20)
    P, T, I, index = [], [], [], {}

    def corner(y, x):
        if (y, x) not in index:
            index[y, x] = len(P)
            px, py = min(x * CELL, w), min(y * CELL, h)
            P.append(at(BOX[0] + px, BOX[1] + py, vd[y, x]))
            T.append((px / w, py / h))
        return index[y, x]
    for y, x in zip(*np.where(on)):
        q = [corner(y, x), corner(y + 1, x), corner(y + 1, x + 1), corner(y, x + 1)]
        I += [q[0], q[1], q[2], q[0], q[2], q[3]]
    os.makedirs(work('out', ''), exist_ok=True)
    write_glb(work('out', 'halo.glb'), [('halo', 'halo', P, T, I, webp(d.round().astype(np.uint8), quality=80))])


if __name__ == '__main__':
    render() if bpy else relief()
