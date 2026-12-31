"""Shared scene for the world parts (Blender 5.3, run headless).

The painting's camera (tools/zombie_sol.py, camera B): 1456 x 816 scene px, principal point = vanishing point (700, 615),
focal 959.5 px, the eye 1.41 m over the road, no pitch. Blender is Z-up: a point D m ahead of the eye, X m right of its
line, H m over the road is Blender (X, D, H); the glTF exporter turns it into three.js (X, H, -D): the eye at (0, 1.41, 0)
looking along -Z.

    import _scene as S
    S.reset(); col = S.part_collection('cherry'); build(col); S.export(col, path); S.render_front(...) ...
"""
import bpy, math, os, sys
import numpy as np
from mathutils import Vector

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
W, H = 1456, 816
F, CX, CY, EYE = 959.5, 700.0, 615.0, 1.41


def ray_point(px, py, D):
    """The point at depth D (m ahead of the eye) that the painting's camera puts on pixel (px, py): Blender coords."""
    return Vector(((px - CX) * D / F, D, EYE - (py - CY) * D / F))


def project(p):
    """Blender point -> painting pixel (x, y) (top-left origin)."""
    return CX + F * p[0] / p[1], CY + F * (EYE - p[2]) / p[1]


def srgb(r, g, b, a=1.0):
    """An sRGB 0-255 colour (sampled from the painting) -> linear RGBA for Blender."""
    def lin(c):
        c = c / 255.0
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    return (lin(r), lin(g), lin(b), a)


def load_rgba(rel):
    """An image of the repository as a float array [rows top-down, cols, 4] (sRGB values 0..1, alpha 0..1)."""
    img = bpy.data.images.load(os.path.join(REPO, rel), check_existing=True)
    img.colorspace_settings.name = 'sRGB'
    w, h = img.size
    a = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(a)
    a = a.reshape(h, w, 4)[::-1].copy()
    bpy.data.images.remove(img)
    return a


def save_rgba(arr, path):
    """Save a float array [rows top-down, cols, 3|4] (display values 0..1) as a PNG."""
    h, w = arr.shape[:2]
    if arr.shape[2] == 3:
        arr = np.concatenate([arr, np.ones((h, w, 1), np.float32)], 2)
    img = bpy.data.images.new('tmp_save', w, h, alpha=True)
    img.colorspace_settings.name = 'Non-Color'
    img.pixels.foreach_set(np.ascontiguousarray(arr[::-1], dtype=np.float32).ravel())
    img.filepath_raw = path
    img.file_format = 'PNG'
    img.save()
    bpy.data.images.remove(img)


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.unit_settings.system = 'METRIC'
    try:
        sc.view_settings.view_transform = 'AgX'
        sc.view_settings.look = 'AgX - Base Contrast'
    except TypeError:
        sc.view_settings.view_transform = 'Standard'
    sc.view_settings.exposure = 1.3
    return sc


def part_collection(name):
    col = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(col)
    return col


def painting_camera(name='painting_camera'):
    """The painting's camera B: sensor fit horizontal, shifts for the off-centre principal point."""
    cam = bpy.data.cameras.new(name)
    cam.sensor_fit = 'HORIZONTAL'
    cam.sensor_width = 36.0
    cam.lens = F / W * 36.0
    cam.shift_x = (W / 2 - CX) / W
    cam.shift_y = (CY - H / 2) / W
    cam.clip_start = 0.1
    cam.clip_end = 40000.0
    ob = bpy.data.objects.new(name, cam)
    ob.location = (0, 0, EYE)
    ob.rotation_euler = (math.radians(90), 0, 0)
    bpy.context.scene.collection.objects.link(ob)
    return ob


# the painting's evening sky, by the angle over the horizon (rows of poster_settled.webp at x 700-720, sampled): the
# glow low over the mountain, rose then purple higher up
SKY_STOPS = [(-0.10, (96, 72, 86)), (0.0, (250, 132, 106)), (0.15, (248, 112, 100)), (0.312, (244, 95, 98)),
             (0.338, (234, 90, 95)), (0.364, (215, 84, 100)), (0.397, (181, 78, 99)), (0.428, (147, 68, 94)),
             (0.458, (124, 64, 95)), (0.487, (106, 59, 95)), (0.514, (90, 58, 98)), (0.54, (76, 54, 96)),
             (0.75, (50, 40, 80)), (1.0, (34, 28, 62))]


SUN_AZ, SUN_EL = -95.0, 2.5   # the last sun: from the west (left), just over the horizon
SKY_ROT_SIGN, SKY_ROT_OFF = 1.0, 0.0


def sun_dir(azimuth_deg=SUN_AZ, elevation_deg=SUN_EL):
    az, el = math.radians(azimuth_deg), math.radians(elevation_deg)
    return Vector((math.sin(az) * math.cos(el), math.cos(az) * math.cos(el), math.sin(el)))


def evening_world(strength=1.0, phys=0.55, haze=0.0):
    """World: what the camera sees is the painting's evening gradient (by elevation); what lights the scene is that
    gradient mixed with a physical sky (multiple scattering) at the same low western sun."""
    wo = bpy.data.worlds.new('evening')
    bpy.context.scene.world = wo
    wo.use_nodes = True
    nt = wo.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputWorld')
    bg = nt.nodes.new('ShaderNodeBackground')
    bg.inputs['Strength'].default_value = strength
    geo = nt.nodes.new('ShaderNodeNewGeometry')
    neg = nt.nodes.new('ShaderNodeVectorMath')
    neg.operation = 'SCALE'
    neg.inputs['Scale'].default_value = -1.0
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    mr = nt.nodes.new('ShaderNodeMapRange')
    mr.inputs['From Min'].default_value = -0.10
    mr.inputs['From Max'].default_value = 1.0
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    cr = ramp.color_ramp
    cr.interpolation = 'LINEAR'
    pos = [(t + 0.10) / 1.10 for t, c in SKY_STOPS]
    cr.elements[0].position, cr.elements[1].position = pos[0], pos[-1]
    for t in pos[1:-1]:
        cr.elements.new(t)
    for e, (t, c) in zip(sorted(cr.elements, key=lambda e: e.position), SKY_STOPS):
        e.color = srgb(*c)
    nt.links.new(geo.outputs['Incoming'], neg.inputs[0])
    nt.links.new(neg.outputs['Vector'], sep.inputs[0])
    nt.links.new(sep.outputs['Z'], mr.inputs['Value'])
    nt.links.new(mr.outputs['Result'], ramp.inputs['Fac'])
    sky = nt.nodes.new('ShaderNodeTexSky')
    sky.sky_type = 'MULTIPLE_SCATTERING'
    sky.sun_disc = False
    d = sun_dir()
    sky.sun_elevation = math.radians(SUN_EL)
    sky.sun_rotation = SKY_ROT_SIGN * math.atan2(d.x, d.y) + SKY_ROT_OFF
    sky.air_density, sky.aerosol_density = 1.0, 2.0
    sc = nt.nodes.new('ShaderNodeMixRGB')
    sc.blend_type = 'MULTIPLY'
    sc.inputs['Fac'].default_value = 1.0
    sc.inputs['Color2'].default_value = (0.015, 0.015, 0.015, 1)     # the physical sky's units brought to the painting's
    mix = nt.nodes.new('ShaderNodeMixRGB')
    mix.inputs['Fac'].default_value = phys
    lp = nt.nodes.new('ShaderNodeLightPath')
    cam = nt.nodes.new('ShaderNodeMixRGB')
    nt.links.new(sky.outputs['Color'], sc.inputs['Color1'])
    nt.links.new(ramp.outputs['Color'], mix.inputs['Color1'])
    nt.links.new(sc.outputs['Color'], mix.inputs['Color2'])
    nt.links.new(lp.outputs['Is Camera Ray'], cam.inputs['Fac'])
    nt.links.new(mix.outputs['Color'], cam.inputs['Color1'])
    nt.links.new(ramp.outputs['Color'], cam.inputs['Color2'])
    nt.links.new(cam.outputs['Color'], bg.inputs['Color'])
    nt.links.new(bg.outputs[0], out.inputs[0])
    if haze:
        # the air's depth over kilometres (aerial perspective): a thin rose-violet scattering volume
        vol = nt.nodes.new('ShaderNodeVolumePrincipled')
        vol.inputs['Color'].default_value = srgb(214, 150, 170)
        vol.inputs['Density'].default_value = haze
        vol.inputs['Anisotropy'].default_value = 0.3
        nt.links.new(vol.outputs[0], out.inputs['Volume'])
    return wo


def evening_sun(strength=2.2, azimuth_deg=-62.0, elevation_deg=9.0, color=(255, 172, 168)):
    """The low sun of the painting's dusk, from the left (west) and a little ahead: Fuji's left flank lit rose."""
    lt = bpy.data.lights.new('evening_sun', 'SUN')
    lt.energy = strength
    lt.color = srgb(*color)[:3]
    lt.angle = math.radians(2.0)
    ob = bpy.data.objects.new('evening_sun', lt)
    az, el = math.radians(azimuth_deg), math.radians(elevation_deg)
    # direction the light travels (from the sun toward the scene)
    d = Vector((math.sin(az) * math.cos(el), math.cos(az) * math.cos(el), math.sin(el))) * -1.0
    ob.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    bpy.context.scene.collection.objects.link(ob)
    return ob


def cycles(samples=32, w=W, h=H, pct=100):
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.max_bounces = 4
    sc.cycles.diffuse_bounces = 2
    sc.cycles.glossy_bounces = 1
    sc.cycles.transparent_max_bounces = 8
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = w, h, pct
    sc.render.film_transparent = False
    sc.render.threads_mode = 'AUTO'


def render_still(path):
    sc = bpy.context.scene
    sc.render.image_settings.file_format = 'PNG'
    sc.render.image_settings.color_mode = 'RGBA'
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)


def compare(front_png, out_png, box, scale=2):
    """The render's crop around the part side by side with the same crop of the painting, x scale (nearest)."""
    x0, y0, x1, y1 = box
    r = load_rgba(os.path.relpath(front_png, REPO) if front_png.startswith(REPO) else front_png)
    p = load_rgba('assets/poster_settled.webp')
    a, b = r[y0:y1, x0:x1, :3], p[y0:y1, x0:x1, :3]
    gap = np.ones((y1 - y0, 4, 3), np.float32)
    im = np.concatenate([a, gap, b], 1)
    im = im.repeat(scale, 0).repeat(scale, 1)
    save_rgba(im, out_png)


def orbit_camera(target, radius, height, start_deg, sweep_deg, frames=240, lens=35.0):
    """A camera circling target (Blender coords) over sweep_deg, a little above, looking at it."""
    cam = bpy.data.cameras.new('orbit')
    cam.lens = lens
    cam.clip_end = 40000.0
    ob = bpy.data.objects.new('orbit', cam)
    bpy.context.scene.collection.objects.link(ob)
    tgt = bpy.data.objects.new('orbit_target', None)
    tgt.location = target
    bpy.context.scene.collection.objects.link(tgt)
    con = ob.constraints.new('TRACK_TO')
    con.target = tgt
    con.track_axis = 'TRACK_NEGATIVE_Z'
    con.up_axis = 'UP_Y'
    for i in range(frames):
        t = i / (frames - 1)
        a = math.radians(start_deg + sweep_deg * (0.5 - 0.5 * math.cos(math.pi * t)))
        ob.location = (target[0] + radius * math.sin(a), target[1] - radius * math.cos(a), height)
        ob.keyframe_insert('location', frame=i + 1)
    return ob


def render_video(cam_ob, path, frames=240, w=960, h=540, samples=24, step=2):
    """The orbit as an H.264 mp4 (10 s, 24 fps): every step-th frame rendered (Cycles, adaptive, denoised), the frames
    between them interpolated along the motion by ffmpeg (minterpolate)."""
    import shutil, subprocess, tempfile
    sc = bpy.context.scene
    sc.camera = cam_ob
    cycles(samples, w, h)
    sc.cycles.adaptive_threshold = 0.03
    sc.render.use_persistent_data = True
    tmp = tempfile.mkdtemp(prefix='orbit_')
    sc.render.image_settings.file_format = 'PNG'
    sc.render.image_settings.color_mode = 'RGB'
    for i, f in enumerate(range(1, frames + 1, step)):
        sc.frame_set(f)
        sc.render.filepath = os.path.join(tmp, 'f%04d.png' % i)
        bpy.ops.render.render(write_still=True)
    ff = shutil.which('ffmpeg')
    fps_in = 24.0 / step
    subprocess.run([ff, '-y', '-loglevel', 'error', '-framerate', str(fps_in), '-i', os.path.join(tmp, 'f%04d.png'),
                    '-vf', 'minterpolate=fps=24:mi_mode=mci:mc_mode=aobmc:vsbmc=1', '-c:v', 'libx264', '-pix_fmt',
                    'yuv420p', '-crf', '23', '-preset', 'slow', '-movflags', '+faststart', path], check=True)
    shutil.rmtree(tmp, ignore_errors=True)


def export(col, path):
    """The part's collection as a glTF binary (materials, three.js axes; linked duplicates under an empty as GPU instances)."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    for o in bpy.context.scene.objects:
        o.select_set(False)
    vl = bpy.context.view_layer
    lc = vl.layer_collection.children[col.name]
    vl.active_layer_collection = lc
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', use_active_collection=True,
                              use_active_collection_with_nested=True, export_yup=True, export_apply=True,
                              export_materials='EXPORT', export_gpu_instances=True, export_lights=False,
                              export_cameras=False, export_extras=True)


def args():
    a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    out = {'render': None, 'fast': False, 'video': True, 'video_only': False}
    i = 0
    while i < len(a):
        if a[i] == '--render':
            out['render'] = a[i + 1]; i += 2
        elif a[i] == '--fast':
            out['fast'] = True; i += 1
        elif a[i] == '--no-video':
            out['video'] = False; i += 1
        elif a[i] == '--video-only':
            out['video_only'] = True; i += 1
        else:
            i += 1
    return out


def look_from(name, loc, target, lens=35.0):
    cam = bpy.data.cameras.new(name)
    cam.lens = lens
    cam.clip_end = 40000.0
    ob = bpy.data.objects.new(name, cam)
    bpy.context.scene.collection.objects.link(ob)
    d = Vector(target) - Vector(loc)
    ob.location = loc
    ob.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    return ob


def previews(d, target, radius, height, close_loc, close_target, samples=32, w=640, h=360):
    """Self-review: 4 views around the part (every 90 degrees, a little above) and a close-up."""
    sc = bpy.context.scene
    keep = sc.camera
    cycles(samples, w, h)
    for k in range(4):
        a = math.radians(-180 + 90 * k)
        loc = (target[0] + radius * math.sin(a), target[1] - radius * math.cos(a), height)
        sc.camera = look_from('pv%d' % k, loc, target, 24.0)
        render_still(os.path.join(d, 'view%d.png' % k))
    sc.camera = look_from('pvclose', close_loc, close_target, 50.0)
    render_still(os.path.join(d, 'close.png'))
    sc.camera = keep


def add_aerial(rgb=(196, 132, 160), dist=9000.0, strength=1.0):
    """Render only (after the export): aerial perspective in every material, the surface fading toward the air's colour
    with its distance from the camera, 1 - exp(-d / dist)."""
    for m in bpy.data.materials:
        if not m.use_nodes:
            continue
        nt = m.node_tree
        out = next((n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'), None)
        if out is None or not out.inputs['Surface'].links:
            continue
        src = out.inputs['Surface'].links[0].from_socket
        cd = nt.nodes.new('ShaderNodeCameraData')
        mth = nt.nodes.new('ShaderNodeMath')
        mth.operation = 'MULTIPLY'
        mth.inputs[1].default_value = -1.0 / dist
        ex = nt.nodes.new('ShaderNodeMath')
        ex.operation = 'EXPONENT'
        inv = nt.nodes.new('ShaderNodeMath')
        inv.operation = 'SUBTRACT'
        inv.inputs[0].default_value = 1.0
        em = nt.nodes.new('ShaderNodeEmission')
        em.inputs['Color'].default_value = srgb(*rgb)
        em.inputs['Strength'].default_value = strength
        mix = nt.nodes.new('ShaderNodeMixShader')
        nt.links.new(cd.outputs['View Distance'], mth.inputs[0])
        nt.links.new(mth.outputs[0], ex.inputs[0])
        nt.links.new(ex.outputs[0], inv.inputs[1])
        nt.links.new(inv.outputs[0], mix.inputs['Fac'])
        nt.links.new(src, mix.inputs[1])
        nt.links.new(em.outputs[0], mix.inputs[2])
        nt.links.new(mix.outputs[0], out.inputs['Surface'])
