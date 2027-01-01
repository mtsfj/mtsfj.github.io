"""One part built with its own branch's kit, kept as a .blend:  blender -b --factory-startup -P part.py -- arcade"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import PARTS, args, source, work  # noqa: E402
import bpy  # noqa: E402

name = args()[0]
_, commit, module = PARTS[name]
sys.path.insert(0, source(commit))
part = __import__(module)
import kit  # noqa: E402
import near  # noqa: E402

sc = kit.new_scene()
c = bpy.data.collections.new(name)
sc.collection.children.link(c)
near.watch(part, name)                                                         # (the tableware, in objects near_NAME of its own)
part.build(c)
bpy.context.view_layer.update()
if name.startswith('char_') or any(o.modifiers or o.data.shape_keys for o in c.all_objects if o.type == 'MESH'):      # (the figures, as they are posed)
    dg = bpy.context.evaluated_depsgraph_get()
    posed = [(o, bpy.data.meshes.new_from_object(o.evaluated_get(dg), depsgraph=dg), o.matrix_world.copy()) for o in c.all_objects if o.type == 'MESH']
    for o, me, mw in posed:
        o.modifiers.clear()
        o.parent, o.data, o.matrix_world = None, me, mw
    for o in list(c.all_objects):
        if o.type in ('ARMATURE', 'EMPTY'):
            bpy.data.objects.remove(o)
bpy.ops.wm.save_as_mainfile(filepath=work('parts', name + '.blend'), compress=False)
print('PART', name, len(c.all_objects), 'objects', sum(len(o.data.polygons) for o in c.all_objects if o.type == 'MESH'), 'faces')
