"""The sky with Fuji, then the town: two pictures, 11 km and 400 m ahead on the page (demo.js places them):
blender -b --factory-startup -P far.py -- sky     and     -- town      (writes far_sky.png, far_town.png; cut and weighed by finish.py)"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import OTHERS, args, frame, source, work  # noqa: E402
sys.path.insert(0, source(OTHERS['far'][1]))
import bpy  # noqa: E402
import far_common as fc  # noqa: E402

what = args()[0]
c = fc.fresh()
if what == 'sky':
    import far_sky
    import fuji
    far_sky.build(c)
    fuji.build(c)
else:
    import far_city
    far_city.build(c)
fc.ambient()
fc.setup(24)
sc = bpy.context.scene
sc.camera = cam = fc.camera()
frame(cam, sc.render, (-60, -60, 1516, 760), 1.5)
if what != 'sky':
    sc.render.film_transparent, sc.render.image_settings.color_mode = True, 'RGBA'
sc.render.filepath = work('far_%s.png' % what)
bpy.ops.render.render(write_still=True)
