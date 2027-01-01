"""One piece of the page one walks in, baked in the assembled street, to be seen from all sides:
blender -b --factory-startup -P walk_bake.py -- char_cat   (writes walk/NAME.glb)"""
import os
import sys
import time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import TOOLS, args, work  # noqa: E402
sys.path.insert(0, TOOLS)
import bpy  # noqa: E402
import kit  # noqa: E402

# who is moved about, each in a file of its own: (the picture's side, triangles at most, samples)
PEOPLE = {'char_obaachan': (1024, 36000, 12), 'char_cat': (512, 16000, 12), 'char_coder': (512, 12000, 12)}

if __name__ == '__main__':
    for name in args():
        size, tris, samples = PEOPLE[name]
        bpy.ops.wm.open_mainfile(filepath=work('street.blend'))
        kit.painting_camera()
        kit.evening_light()
        for m in bpy.data.materials:                                       # (their faces keep every vertex)
            if m.name.startswith('oba'):
                m['kit_fine'] = True
        t = time.time()
        i = kit.bake_glb(list(bpy.data.collections[name].all_objects), work('walk', name + '.glb'), size=size, tris=tris, samples=samples, quality=88)
        print('BAKED', name, i['bytes'], 'bytes', i['triangles'], 'triangles', round(time.time() - t), 's', flush=True)
