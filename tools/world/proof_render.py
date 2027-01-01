"""Renders that prove the world (Blender, headless, Cycles on the CPU: emission only, one sample at each pixel's centre).

    blender -b --factory-startup -P tools/world/proof_render.py -- --glb assets/world.glb --tex POSTER.png --out DIR
            [--eyes "0,0;0.11,0;-0.11,0;0,0.06;0,-0.06"] [--passes ids,proj,vis] [--scale 1]
            [--sweep N [--first K --last L]]   (eyes on the ellipse tx = 0.11 cos, ty = 0.06 sin, N steps: a video's)

For each eye (tx, ty: metres sideways and up from the painting's eye), a camera with the painting's orientation whose
principal point is shifted so the window's plane (the pole, 8.89 m) stays put (an off-axis camera, as a window), and these
images, DIR/<pass>_<i>.png, 1456 x 816:
- ids:  each object in its own flat colour (DIR/ids_legend.json: name -> [r, g, b]); nothing: black;
- proj: the poster projected from the painting's camera onto the world, sampled at the pixel it was painted at (each
        point's own projection, computed per pixel: exact, nearest texel); nothing: pure green;
- vis:  white where the painting's eye sees the point (a point light at that eye, hard shadows), black where it is hidden
        (what the painting cannot show: proof_sheets.py paints it magenta);
- depth: the depth of what is seen (metres ahead), 16-bit grey: v / 65535 = ln(D) / ln(40000).
"""
import hashlib
import json
import math
import os
import sys

import bpy

W, H, F, PPX, PPY, EYE, DWIN = 1456, 816, 959.5, 700.0, 615.0, 1.41, 8.89


def args():
    a = sys.argv[sys.argv.index('--') + 1:]
    o = {'eyes': '0,0', 'passes': 'ids,proj,vis,depth', 'scale': '1'}
    i = 0
    while i < len(a):
        o[a[i].lstrip('-')] = a[i + 1]
        i += 2
    return o


def colour(name):
    h = hashlib.md5(name.encode()).digest()
    return [32 + h[0] * 223 // 255, 32 + h[1] * 223 // 255, 32 + h[2] * 223 // 255]


def scene_setup(scale):
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = 1
    sc.cycles.use_denoising = False
    sc.cycles.use_adaptive_sampling = False
    sc.cycles.pixel_filter_type = 'BOX'
    sc.cycles.filter_width = 0.01
    sc.cycles.max_bounces = 0
    sc.cycles.seed = 0
    sc.render.resolution_x, sc.render.resolution_y = W * scale, H * scale
    sc.render.resolution_percentage = 100
    sc.render.dither_intensity = 0.0
    sc.render.film_transparent = False
    sc.view_settings.view_transform = 'Standard'
    sc.view_settings.look = 'None'
    sc.view_settings.exposure = 0.0
    sc.view_settings.gamma = 1.0
    sc.render.image_settings.file_format = 'PNG'
    sc.render.image_settings.color_mode = 'RGB'
    sc.render.image_settings.color_depth = '8'
    sc.render.threads_mode = 'FIXED'
    sc.render.threads = 4
    if sc.world is None:
        sc.world = bpy.data.worlds.new('w')
    sc.world.use_nodes = True
    return sc


def world_colour(sc, rgb):
    nt = sc.world.node_tree
    bg = nt.nodes.get('Background')
    bg.inputs[0].default_value = (*rgb, 1.0)
    bg.inputs[1].default_value = 1.0


def camera(sc, tx, ty):
    cam = bpy.data.objects.get('ProofCam')
    if cam is None:
        cd = bpy.data.cameras.new('ProofCam')
        cam = bpy.data.objects.new('ProofCam', cd)
        sc.collection.objects.link(cam)
    cd = cam.data
    cd.sensor_fit = 'HORIZONTAL'
    cd.sensor_width = 36.0
    cd.lens = F * 36.0 / W
    cd.clip_start, cd.clip_end = 0.05, 40000.0          # (the end's sky dome at 30 km)
    ppx, ppy = PPX + F * tx / DWIN, PPY - F * ty / DWIN
    cd.shift_x = (W / 2 - ppx) / W
    cd.shift_y = (ppy - H / 2) / W
    cam.location = (tx, 0.0, EYE + ty)
    cam.rotation_euler = (math.pi / 2, 0.0, 0.0)
    sc.camera = cam
    return cam


def mat_flat(name, rgb):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    em = nt.nodes.new('ShaderNodeEmission')
    em.inputs[0].default_value = (*[srgb_to_lin(c / 255.0) for c in rgb], 1.0)
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    nt.links.new(em.outputs[0], out.inputs[0])
    return m


def srgb_to_lin(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def mat_proj(img):
    m = bpy.data.materials.new('proj')
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    geo = nt.nodes.new('ShaderNodeNewGeometry')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(geo.outputs['Position'], sep.inputs[0])

    def op(o, a, b=None, val=None):
        n = nt.nodes.new('ShaderNodeMath')
        n.operation = o
        for i, x in enumerate((a, b)):
            if x is None:
                continue
            if isinstance(x, (int, float)):
                n.inputs[i].default_value = x
            else:
                nt.links.new(x, n.inputs[i])
        return n.outputs[0]
    X, D, Z = sep.outputs[0], sep.outputs[1], sep.outputs[2]
    u = op('ADD', op('MULTIPLY', op('DIVIDE', X, D), F), PPX)                 # PPX + F X / D
    v = op('SUBTRACT', PPY, op('MULTIPLY', op('DIVIDE', op('SUBTRACT', Z, EYE), D), F))
    U = op('DIVIDE', u, float(W))
    V = op('SUBTRACT', 1.0, op('DIVIDE', v, float(H)))
    comb = nt.nodes.new('ShaderNodeCombineXYZ')
    nt.links.new(U, comb.inputs[0])
    nt.links.new(V, comb.inputs[1])
    tex = nt.nodes.new('ShaderNodeTexImage')
    tex.image = img
    tex.interpolation = 'Closest'
    tex.extension = 'EXTEND'
    nt.links.new(comb.outputs[0], tex.inputs[0])
    em = nt.nodes.new('ShaderNodeEmission')
    nt.links.new(tex.outputs[0], em.inputs[0])
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    nt.links.new(em.outputs[0], out.inputs[0])
    return m


def mat_depth():
    m = bpy.data.materials.new('depth')
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    geo = nt.nodes.new('ShaderNodeNewGeometry')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(geo.outputs['Position'], sep.inputs[0])
    lg = nt.nodes.new('ShaderNodeMath')
    lg.operation = 'LOGARITHM'
    nt.links.new(sep.outputs[1], lg.inputs[0])
    lg.inputs[1].default_value = 40000.0
    em = nt.nodes.new('ShaderNodeEmission')
    nt.links.new(lg.outputs[0], em.inputs[0])
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    nt.links.new(em.outputs[0], out.inputs[0])
    return m


def mat_vis():
    m = bpy.data.materials.new('vis')
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    d = nt.nodes.new('ShaderNodeBsdfDiffuse')
    d.inputs[0].default_value = (1, 1, 1, 1)
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    nt.links.new(d.outputs[0], out.inputs[0])
    return m


def assign(objs, mats):
    for ob in objs:
        ob.data.materials.clear()
        ob.data.materials.append(mats[ob.name] if isinstance(mats, dict) else mats)


def main():
    o = args()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scale = int(o['scale'])
    sc = scene_setup(scale)
    bpy.ops.import_scene.gltf(filepath=o['glb'])
    objs = sorted([ob for ob in sc.objects if ob.type == 'MESH'], key=lambda b: b.name)
    for ob in objs:
        ob.name = ob.data.name if ob.name != ob.data.name and ob.data.name not in [x.name for x in objs] else ob.name
    os.makedirs(o['out'], exist_ok=True)
    legend = {ob.name: colour(ob.name) for ob in objs}
    with open(os.path.join(o['out'], 'ids_legend.json'), 'w') as f:
        json.dump(legend, f, indent=0, sort_keys=True)
    eyes = [tuple(float(c) for c in e.split(',')) for e in o['eyes'].split(';')]
    first = 0
    if 'sweep' in o:
        n = int(o['sweep'])
        eyes = [(0.11 * math.cos(2 * math.pi * k / n), 0.06 * math.sin(2 * math.pi * k / n)) for k in range(n)]
        first, last = int(o.get('first', 0)), int(o.get('last', n))
        eyes = eyes[first:last]
    passes = o['passes'].split(',')
    flat = {ob.name: mat_flat('id_' + ob.name, legend[ob.name]) for ob in objs}
    proj = mat_proj(bpy.data.images.load(o['tex'])) if 'proj' in passes else None
    if proj:
        proj_img = proj.node_tree.nodes['Image Texture'].image
        proj_img.colorspace_settings.name = 'sRGB'
    vis = mat_vis()
    light = None
    for p in passes:
        if p == 'ids':
            assign(objs, flat)
            world_colour(sc, (0, 0, 0))
        elif p == 'proj':
            assign(objs, proj)
            world_colour(sc, (0, 1, 0))
        elif p == 'depth':
            assign(objs, mat_depth())
            world_colour(sc, (1, 1, 1))
        elif p == 'vis':
            assign(objs, vis)
            world_colour(sc, (0, 0, 0))
            if light is None:
                ld = bpy.data.lights.new('eye', 'POINT')
                ld.energy = 1e7
                ld.shadow_soft_size = 0.0
                light = bpy.data.objects.new('eye', ld)
                light.location = (0, 0, EYE)
                sc.collection.objects.link(light)
            sc.cycles.max_bounces = 1
        if light is not None:
            light.hide_render = p != 'vis'
        if p != 'vis':
            sc.cycles.max_bounces = 0
        sc.view_settings.view_transform = 'Raw' if p == 'depth' else 'Standard'
        sc.render.image_settings.color_mode = 'BW' if p == 'depth' else 'RGB'
        sc.render.image_settings.color_depth = '16' if p == 'depth' else '8'
        for i, (tx, ty) in enumerate(eyes, first):
            camera(sc, tx, ty)
            sc.render.filepath = os.path.join(o['out'], ('%s_%04d.png' if 'sweep' in o else '%s_%d.png') % (p, i))
            bpy.ops.render.render(write_still=True)


main()
