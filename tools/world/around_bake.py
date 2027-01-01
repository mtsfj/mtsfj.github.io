"""The pieces round the painted street (behind, crossing_left, crossing_right, backyards) baked for the page one walks in, with the
kit's own bake_glb, as tools/world/street/walk_bake.py (on claude/world-kit) bakes the accepted ones: two pictures on the same
coordinates, the sky's light and the lamps'.

    blender -b STREET.blend -P tools/world/around_bake.py -- PART OUT_DIR [SIZE]

STREET.blend: the assembled street as scene.py saves it (--blend, --build-only), without these parts: they are built here, all four, so
that they shade one another. SIZE: 2048, or a smaller picture for a quick look. Run it beside claude/world-kit's kit.py (KIT=path).
"""
import importlib.util
import math
import os
import sys
import time

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
if os.environ.get('KIT'):
    spec = importlib.util.spec_from_file_location('kit', os.environ['KIT'])
    mod = importlib.util.module_from_spec(spec)
    sys.modules['kit'] = mod
    spec.loader.exec_module(mod)
import kit  # noqa: E402

SKY = r'afterglow|cool_fill|.*(sky|dusk)'
# part: (triangles at most, what of the accepted street stands too far to shade it and only weighs, the places one looks from)
LINE = lambda x0, y0, x1, y1, n: [(x0 + (x1 - x0) * i / (n - 1), y0 + (y1 - y0) * i / (n - 1), 1.6) for i in range(n)]
ARM = lambda s: LINE(s * 9, 32.2, s * 47, 32.4, 20) + LINE(s * 9, 40.0, s * 56, 39.5, 24) + LINE(s * 15, 27.3, s * 45, 27.3, 14) + LINE(s * 12, 44.7, s * 45, 44.7, 15) + LINE(s * 50, 38.4, s * 62, 33.0, 6)
PIECES = {
    'behind': (160000, ('oden', 'dagashiya', 'end_houses', 'center', 'cherry', 'char_cat', 'char_coder', 'building_b', 'bicycle', 'ichiraku'),
               LINE(-1.4, 4, -1.4, -48.4, 27) + LINE(1.4, 3, 1.4, -48.4, 26) + LINE(-4.1, .5, -4.1, -39, 20) + LINE(3.9, .5, 3.9, -39, 20) + LINE(-11, -45, 11, -45, 10)),
    'crossing_left': (80000, ('dagashiya', 'kirua_house', 'dojo', 'vending', 'arcade', 'ichiraku', 'tower_right', 'building_b', 'bicycle', 'pole', 'char_obaachan', 'cherry', 'center'), ARM(-1)),
    'crossing_right': (65000, ('dagashiya', 'kirua_house', 'dojo', 'vending', 'arcade', 'ichiraku', 'tower_right', 'bicycle', 'pole', 'char_obaachan', 'oden', 'trees_left'), ARM(1)),
    'backyards': (68000, ('dagashiya', 'vending', 'arcade', 'ichiraku', 'end_houses', 'cherry', 'char_obaachan', 'char_cat', 'char_coder', 'bicycle'),
                  [p for s in (-1, 1) for p in LINE(s * 16.5, 27, s * 16.5, -26, 27) + LINE(s * 15, 33, s * 60, 33, 12)] + LINE(-8, -46, 8, -46, 5)),
}


def main():
    a = sys.argv[sys.argv.index('--') + 1:]
    name, out, size, t = a[0], a[1], int(a[2]) if len(a) > 2 else 2048, time.time()
    tris, away, places = PIECES[name]
    sc = bpy.context.scene
    for n in away:
        c = bpy.data.collections.get(n)
        for o in list(c.all_objects) if c else ():
            bpy.data.objects.remove(o)
    bpy.data.orphans_purge(do_recursive=True)
    for n in PIECES:
        spec = importlib.util.spec_from_file_location(n, os.path.join(HERE, n + '.py'))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        c = bpy.data.collections.new(n)
        sc.collection.children.link(c)
        mod.build(c)
    kit.painting_camera()
    kit.evening_light()
    what = list(bpy.data.collections[name].all_objects)
    V = [o.matrix_world @ Vector(c) for o in what if o.type == 'MESH' for c in o.bound_box]
    lo, hi = [min(v[i] for v in V) for i in range(3)], [max(v[i] for v in V) for i in range(3)]
    about = [(lo[0] + (hi[0] - lo[0]) * (i + .5) / 4, lo[1] + (hi[1] - lo[1]) * (j + .5) / 4, hi[2] + 5) for i in range(4) for j in range(4)]      # (the roofs, from above)
    os.makedirs(out, exist_ok=True)
    i = kit.bake_glb(what, os.path.join(out, name + '.glb'), size=size, tris=tris, samples=9, quality=86, eye=places, over=4 / 3, sky=SKY, about=about)
    print('BAKED', name, size, i['bytes'], 'bytes', i['triangles'], 'triangles', round(time.time() - t), 's', i, flush=True)


if __name__ == '__main__':
    main()
