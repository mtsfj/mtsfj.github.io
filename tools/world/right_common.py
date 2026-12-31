"""Shared helpers for the right side's 3D models (tools/world/ichiraku.py, arcade.py, tower_right.py).

The painting's camera (tools/zombie_sol.py, model B): eye 1.41 m over the road, principal point = vanishing point
(700, 615) of the 1456 x 816 picture, focal 959.5 px, level. Blender axes here: X right, Y ahead (the depth D), Z up;
the glTF exporter turns them into three.js's (x, y up, -z ahead): the eye at (0, 1.41, 0) looking along -z.
A point X m right of the eye's line, D m ahead, H m up is seen at column 700 + f X / D, row 615 - f (H - 1.41) / D.
The right fronts stand on X = 4.62 (zombie_sol.XR). Colours are sampled from the painting (assets/poster_settled.webp):
a surface's mean colour; no image of the painting is ever put on a model.
"""
import math
import os
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
A = lambda p: os.path.join(ROOT, 'assets', p)
F, CX, CY, EYE, TR = 959.5, 700.0, 615.0, 1.41, 0.15
W, H = 1456, 816
XR = 4.62


# ---- the camera's geometry
def on_x(x, y, xp=XR):
    d = F * xp / (x - CX)
    return Vector((xp, d, EYE - (y - CY) * d / F))


def on_d(x, y, dp):
    return Vector(((x - CX) * dp / F, dp, EYE - (y - CY) * dp / F))


def d_of_col(x, xp=XR):
    return F * xp / (x - CX)


def h_at(x, y, xp=XR):
    return on_x(x, y, xp).z


def to_px(p):
    return CX + F * p[0] / p[1], CY - F * (p[2] - EYE) / p[1]


# ---- the painting's colours
_POSTER = None


def poster():
    global _POSTER
    if _POSTER is None:
        img = bpy.data.images.load(A('poster_settled.webp'), check_existing=True)
        w, h = img.size
        _POSTER = np.array(img.pixels[:], dtype=np.float32).reshape(h, w, 4)[::-1, :, :3]
    return _POSTER


def srgb_to_lin(c):
    c = np.asarray(c, float)
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def sample(box, k=1.0):
    """the painting's mean colour in a picture box (x0, y0, x1, y1), linear, times k"""
    x0, y0, x1, y1 = (int(round(v)) for v in box)
    c = poster()[y0:y1, x0:x1].reshape(-1, 3).mean(0)
    return tuple(float(v) for v in np.clip(srgb_to_lin(c) * k, 0, 1))


# ---- materials
def mat(name, color, rough=0.7, metal=0.0, emit=None, strength=1.0, noise=0.0, noise_scale=40.0, wave=None,
        alpha=1.0, transmission=0.0):
    """a Principled material; emit: emission colour (lit things); noise: procedural variation of the colour (plaster,
    wear); wave: (scale, axis 'X'/'Y'/'Z') wood grain bands"""
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    m.diffuse_color = (*color, 1)
    if transmission:
        b.inputs['Transmission Weight'].default_value = transmission
    if alpha < 1:
        b.inputs['Alpha'].default_value = alpha
    if emit is not None:
        b.inputs['Emission Color'].default_value = (*emit, 1)
        b.inputs['Emission Strength'].default_value = strength
    if noise or wave:
        tc = nt.nodes.new('ShaderNodeTexCoord')
        mix = nt.nodes.new('ShaderNodeMix')
        mix.data_type = 'RGBA'
        dark = tuple(max(0.0, v * (1 - (noise or 0.25))) for v in color)
        mix.inputs['A'].default_value = (*dark, 1)
        mix.inputs['B'].default_value = (*color, 1)
        if wave:
            t = nt.nodes.new('ShaderNodeTexWave')
            t.inputs['Scale'].default_value = wave[0]
            t.inputs['Distortion'].default_value = 6.0
            t.bands_direction = wave[1]
        else:
            t = nt.nodes.new('ShaderNodeTexNoise')
            t.inputs['Scale'].default_value = noise_scale
        nt.links.new(tc.outputs['Object'], t.inputs['Vector'])
        nt.links.new(t.outputs['Fac'], mix.inputs['Factor'])
        nt.links.new(mix.outputs['Result'], b.inputs['Base Color'])
    return m


# ---- geometry
class Part:
    """the objects of one model, named with its prefix, linked into a collection"""

    def __init__(self, prefix, coll):
        self.prefix, self.coll, self.objs = prefix, coll, []

    def mesh(self, name, verts, faces, material, smooth=False):
        me = bpy.data.meshes.new(self.prefix + name)
        me.from_pydata([tuple(map(float, v)) for v in verts], [], faces)
        me.validate()
        bm = bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        bm.to_mesh(me)
        bm.free()
        if material:
            me.materials.append(material)
        if smooth:
            for p in me.polygons:
                p.use_smooth = True
        ob = bpy.data.objects.new(self.prefix + name, me)
        self.coll.objects.link(ob)
        self.objs.append(ob)
        return ob

    def box(self, name, x0, x1, d0, d1, h0, h1, material):
        v = [(x, d, h) for h in (h0, h1) for d in (d0, d1) for x in (x0, x1)]
        f = [[0, 1, 3, 2], [4, 6, 7, 5], [0, 4, 5, 1], [2, 3, 7, 6], [0, 2, 6, 4], [1, 5, 7, 3]]
        return self.mesh(name, v, f, material)

    def hexa(self, name, front, back, material):
        """a solid from two quads (4 corners each, same order)"""
        v = list(front) + list(back)
        f = [[0, 1, 2, 3], [7, 6, 5, 4], [0, 4, 5, 1], [1, 5, 6, 2], [2, 6, 7, 3], [3, 7, 4, 0]]
        return self.mesh(name, v, f, material)

    def cylinder(self, name, center, r, h0, h1, material, seg=20, axis='Z', r1=None):
        r1 = r if r1 is None else r1
        v, f = [], []
        for k in range(seg):
            t = 2 * math.pi * k / seg
            c, s = math.cos(t), math.sin(t)
            for z, rr in ((h0, r), (h1, r1)):
                if axis == 'Z':
                    v.append((center[0] + rr * c, center[1] + rr * s, z))
                elif axis == 'X':
                    v.append((z, center[0] + rr * c, center[1] + rr * s))
                else:
                    v.append((center[0] + rr * c, z, center[1] + rr * s))
        for k in range(seg):
            a, b = 2 * k, 2 * ((k + 1) % seg)
            f.append([a, b, b + 1, a + 1])
        f.append([2 * k for k in range(seg)][::-1])
        f.append([2 * k + 1 for k in range(seg)])
        return self.mesh(name, v, f, material, smooth=True)

    def text(self, name, body, size, material, loc, extrude=0.01, font='Noto Sans CJK Regular.woff2', facing='-X',
             spacing=1.0, align='LEFT', tilt=0.0, length=None, height=None):
        """modelled lettering, extruded, made a mesh; facing '-X': on a right front, read toward the eye (its x along -Y)"""
        fp = os.path.join(bpy.utils.system_resource('DATAFILES'), 'fonts', font)
        fnt = bpy.data.fonts.load(fp, check_existing=True)
        cu = bpy.data.curves.new(self.prefix + name, 'FONT')
        cu.body, cu.font, cu.size, cu.extrude = body, fnt, size, extrude
        cu.space_character = spacing
        cu.align_x = align
        tmp = bpy.data.objects.new('tmp_text', cu)
        self.coll.objects.link(tmp)
        sx = 1.0
        if height:                                                           # (its capitals' height, then its run)
            cu.size = height / 0.73
            bpy.context.view_layer.update()
            sx = length / max(1e-6, tmp.dimensions.x)
        elif length:                                                         # (sized to the painted lettering's run)
            bpy.context.view_layer.update()
            cu.size = size * length / max(1e-6, tmp.dimensions.x)
        if facing == '-X':
            rot = Matrix(((0, 0, -1), (-1, 0, 0), (0, 1, 0))).to_4x4()      # columns: local x -> -Y, y -> Z, z -> -X
        else:                                                                # '-Y': face on, toward the eye
            rot = Matrix(((1, 0, 0), (0, 0, -1), (0, 1, 0))).to_4x4()
        tmp.matrix_world = (Matrix.Translation(loc) @ rot @ Matrix.Rotation(tilt, 4, 'Z')
                            @ Matrix.Diagonal((sx, 1.0, 1.0, 1.0)))
        dg = bpy.context.evaluated_depsgraph_get()
        me = bpy.data.meshes.new_from_object(tmp.evaluated_get(dg))
        me.name = self.prefix + name
        me.transform(tmp.matrix_world)
        self.coll.objects.unlink(tmp)
        bpy.data.objects.remove(tmp)
        bpy.data.curves.remove(cu)
        me.materials.clear()
        me.materials.append(material)
        ob = bpy.data.objects.new(self.prefix + name, me)
        self.coll.objects.link(ob)
        self.objs.append(ob)
        return ob

    def light(self, name, kind, loc, energy, color, size=0.3, rot=(0, 0, 0)):
        ld = bpy.data.lights.new(self.prefix + name, kind)
        ld.energy, ld.color = energy, color
        if kind == 'AREA':
            ld.size = size
        elif kind in ('POINT', 'SPOT'):
            ld.shadow_soft_size = size
        ob = bpy.data.objects.new(self.prefix + name, ld)
        ob.location, ob.rotation_euler = loc, rot
        self.coll.objects.link(ob)
        self.objs.append(ob)
        return ob


# ---- the scene: the painting's camera, the evening, render and export
def scene_setup(samples=16):
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    sc = bpy.context.scene
    cam = bpy.data.objects.new('painting_camera', bpy.data.cameras.new('painting_camera'))
    sc.collection.objects.link(cam)
    sc.camera = cam
    c = cam.data
    c.sensor_fit, c.sensor_width, c.lens = 'HORIZONTAL', 36.0, F * 36.0 / W
    c.shift_x, c.shift_y = (W / 2 - CX) / W, (CY - H / 2) / W
    c.clip_start, c.clip_end = 0.1, 3000
    cam.location, cam.rotation_euler = (0, 0, EYE), (math.pi / 2, 0, 0)
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 4
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = W, H, 100
    sc.view_settings.view_transform = 'Standard'
    sc.render.film_transparent = False
    # the evening sky: pink-orange at the horizon, violet up high (the painting's), a dim violet fill from it
    wd = bpy.data.worlds.new('evening')
    sc.world = wd
    wd.use_nodes = True
    nt = wd.node_tree
    bg = nt.nodes['Background']
    tc = nt.nodes.new('ShaderNodeTexCoord')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[1].position = 0.0, 0.35
    ramp.color_ramp.elements[0].color = (*sample((0, 300, 60, 330)), 1)
    ramp.color_ramp.elements[1].color = (*sample((300, 0, 600, 30)), 1)
    nt.links.new(tc.outputs['Generated'], sep.inputs['Vector'])
    nt.links.new(sep.outputs['Z'], ramp.inputs['Fac'])
    nt.links.new(ramp.outputs['Color'], bg.inputs['Color'])
    bg.inputs['Strength'].default_value = 1.0
    # the street's ground, for the proofs only (not exported): road and the right sidewalk
    gm = mat('proof_ground', sample((900, 760, 1000, 800)), rough=0.4)
    me = bpy.data.meshes.new('proof_ground')
    me.from_pydata([(-20, 2, 0), (2.8, 2, 0), (2.8, 60, 0), (-20, 60, 0), (2.8, 2, TR), (12, 2, TR), (12, 60, TR),
                    (2.8, 60, TR)], [], [[0, 1, 2, 3], [4, 5, 6, 7]])
    me.materials.append(gm)
    g = bpy.data.objects.new('proof_ground', me)
    sc.collection.objects.link(g)
    coll = bpy.data.collections.new('part')
    sc.collection.children.link(coll)
    return sc, cam, coll


def args():
    a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    return a[a.index('--render') + 1] if '--render' in a else None


def export(coll, name):
    out = A('world_parts/%s.glb' % name)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    bpy.ops.object.select_all(action='DESELECT')
    for o in coll.objects:
        o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', use_selection=True, export_extras=True,
                              export_apply=True, export_yup=True, export_lights=True)
    print('wrote', out, os.path.getsize(out))


def render_proofs(sc, cam, coll, box, outdir, center, radius=7.0, frames=240):
    """front.png from the painting's camera; compare.png: the box of it beside the painting's (x2); orbit.mp4: the
    camera circling the part over 120 degrees, a little above"""
    os.makedirs(outdir, exist_ok=True)
    sc.render.filepath = os.path.join(outdir, 'front.png')
    sc.render.image_settings.file_format = 'PNG'
    bpy.ops.render.render(write_still=True)
    img = bpy.data.images.load(sc.render.filepath, check_existing=False)
    w, h = img.size
    ren = np.array(img.pixels[:], dtype=np.float32).reshape(h, w, 4)[::-1, :, :3]
    x0, y0, x1, y1 = box
    a, b = ren[y0:y1, x0:x1], poster()[y0:y1, x0:x1]
    both = np.concatenate([a, np.ones((y1 - y0, 4, 3)), b], axis=1)
    both = np.repeat(np.repeat(both, 2, 0), 2, 1)
    out = bpy.data.images.new('compare', both.shape[1], both.shape[0])
    out.pixels[:] = np.concatenate([both[::-1], np.ones(both.shape[:2] + (1,))], axis=2).ravel()
    out.filepath_raw = os.path.join(outdir, 'compare.png')
    out.file_format = 'PNG'
    out.save()
    if not frames:
        return
    # the orbit
    oc = bpy.data.objects.new('orbit_camera', bpy.data.cameras.new('orbit_camera'))
    sc.collection.objects.link(oc)
    oc.data.lens = 28
    tgt = bpy.data.objects.new('orbit_target', None)
    sc.collection.objects.link(tgt)
    tgt.location = center
    con = oc.constraints.new('TRACK_TO')
    con.target, con.track_axis, con.up_axis = tgt, 'TRACK_NEGATIVE_Z', 'UP_Y'
    for i in range(frames):
        t = math.radians(-60 + 120 * i / (frames - 1))
        oc.location = (center[0] - radius * math.cos(t), center[1] + radius * math.sin(t), center[2] + 1.6)
        oc.keyframe_insert('location', frame=i + 1)
    sc.camera = oc
    sc.cycles.samples = 8
    sc.frame_start, sc.frame_end = 1, frames
    sc.render.fps = 24
    sc.render.resolution_x, sc.render.resolution_y = 960, 540
    sc.render.image_settings.file_format = 'PNG'
    tmp = os.path.join(outdir, '_frames')
    os.makedirs(tmp, exist_ok=True)
    sc.render.filepath = os.path.join(tmp, 'f_')
    bpy.ops.render.render(animation=True)
    import shutil
    import subprocess
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', '24', '-i', os.path.join(tmp, 'f_%04d.png'),
                    '-c:v', 'libx264', '-crf', '24', '-pix_fmt', 'yuv420p', os.path.join(outdir, 'orbit.mp4')], check=True)
    shutil.rmtree(tmp)
    sc.camera = cam
