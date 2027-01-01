"""Writes a part as glb: glTF knows nothing of procedural materials, so each surface's colour (grain, streaks, worn edges,
grime) is baked onto its vertices (long faces are cut first, `step` metres), its roughness and metal kept as the
material's; panes become plain see-through ones, lit things emissive. Films of run-off are left out. Draco-packed.
"""
import os

import bmesh
import bpy

import pole_common as pc


def cut(me, step):
    """Long faces cut so that no edge is longer than step."""
    bm = bmesh.new(); bm.from_mesh(me)
    for _ in range(7):
        long_ = [e for e in bm.edges if e.calc_length() > step]
        if not long_:
            break
        bmesh.ops.subdivide_edges(bm, edges=long_, cuts=1, use_grid_fill=True)
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
    bm.to_mesh(me); bm.free()


def write(coll, path, step=.22):      # (finer on small pieces)
    sc = bpy.context.scene; pc.kit.quality(True, 6); sc.cycles.use_denoising = False
    sc.render.bake.target = 'VERTEX_COLORS'; sc.render.bake.use_selected_to_active = False
    for ob in [o for o in coll.objects if o.type == 'MESH']:
        m = ob.data.materials[0]; t = m.node_tree
        if 'skip' in m:
            bpy.data.objects.remove(ob); continue
        p = next((n for n in t.nodes if n.type == 'BSDF_PRINCIPLED'), None); out = next(n for n in t.nodes if n.type == 'OUTPUT_MATERIAL')
        rough, metal, alpha, emit = .6, 0.0, 1.0, None
        if p is not None or 'glass' not in m and 'emit' not in m:
            cut(ob.data, step)
            if p is not None:
                metal = p.inputs['Metallic'].default_value; src = p.inputs['Base Color'].links[0].from_socket
                rough = float(m.get('rough', .6))
            else:
                src = next(n for n in t.nodes if n.type == 'BSDF_DIFFUSE').inputs[0].links[0].from_socket; rough = .95
            em = t.nodes.new('ShaderNodeEmission'); t.links.new(src, em.inputs[0]); t.links.new(em.outputs[0], out.inputs[0])
            ca = ob.data.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT'); ob.data.color_attributes.active_color = ca
            bpy.ops.object.select_all(action='DESELECT'); ob.select_set(True); bpy.context.view_layer.objects.active = ob
            bpy.ops.object.bake(type='EMIT')
        elif 'glass' in m:
            alpha = float(m['glass']); rough = .06; m['base'] = [v * .2 for v in m['base']]      # (next to nothing: the room is what shows)
        else:
            emit = list(m['base'])
        base = list(m['base'])
        n = bpy.data.materials.new(m.name + '_x'); n.use_nodes = True; q = n.node_tree.nodes['Principled BSDF']
        q.inputs['Roughness'].default_value = rough; q.inputs['Metallic'].default_value = metal
        if 'Col' in ob.data.color_attributes:
            a = n.node_tree.nodes.new('ShaderNodeVertexColor'); a.layer_name = 'Col'; n.node_tree.links.new(a.outputs[0], q.inputs['Base Color'])
        else:
            q.inputs['Base Color'].default_value = (*base, 1)
        if alpha < 1:
            q.inputs['Alpha'].default_value = alpha; n.surface_render_method = 'BLENDED'
        if emit:
            q.inputs['Emission Color'].default_value = (*emit, 1); q.inputs['Emission Strength'].default_value = 1.6
        ob.data.materials[0] = n
        for k in ('edge', 'pv'):
            if k in ob.data.attributes:
                ob.data.attributes.remove(ob.data.attributes[k])
    bpy.ops.object.select_all(action='DESELECT')
    for o in coll.objects:
        o.select_set(True)
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=os.path.abspath(path), export_format='GLB', use_selection=True, export_yup=True, export_lights=True, export_apply=True, export_attributes=False,
                              export_vertex_color='MATERIAL', export_draco_mesh_compression_enable=True, export_draco_mesh_compression_level=7, export_draco_position_quantization=15,
                              export_draco_normal_quantization=9, export_draco_color_quantization=8)
    print('GLB', os.path.getsize(path))
