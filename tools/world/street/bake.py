"""One .glb of the page, baked in the assembled street:  blender -b --factory-startup -P bake.py -- ichiraku
(names: common.BAKES; a second word, a number, for a smaller picture: a quick look). Writes out/NAME.glb"""
import os
import sys
import time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import BAKES, EYE, TOOLS, args, work  # noqa: E402
sys.path.insert(0, TOOLS)
import bpy  # noqa: E402
import kit  # noqa: E402

name = args()[0]
parts, size, tris, samples = BAKES[name]
size = int(args()[1]) if len(args()) > 1 else size
bpy.ops.wm.open_mainfile(filepath=work('street.blend'))
kit.painting_camera()
kit.evening_light()
what = [o for p in parts for o in bpy.data.collections[p].all_objects if not o.name.startswith(('ichiraku_paving', 'oden_pavement'))]      # (the ground: ground.py)
t = time.time()
info = kit.bake_glb(what, work('out', name + '.glb'), size=size, tris=tris, samples=samples, quality=88, eye=(0, 0, EYE))
print('BAKED', name, info['bytes'], 'bytes', info['triangles'], 'triangles', round(time.time() - t), 's')
