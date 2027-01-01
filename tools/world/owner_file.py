"""The street as one file its owner opens in Blender himself: self-contained (every picture packed, no outside path, no
script needed), the buildings in collections with French names, five cameras, and the far landscape right from each.

    blender -b --factory-startup -P tools/world/owner_file.py -- --blend STREET.blend --plates DIR --kit KIT.py --out DIR

STREET.blend: the assembled street as scene.py saves it (--build-only --blend, --frames N for the screens to move over N
frames); DIR of --plates: the far landscape's plates in scene-linear light, one per camera (scene.py --plate, its
plate_*.exr); KIT.py: the kit the street was built with (for its cameras).

The far landscape is not geometry here (it would double the memory): the world shows, to the camera's rays only, the
plate made for the active camera, laid by the window's coordinates; which plate is read from the active camera's own
property 'plate' through a driver that needs no script (an average of one variable). Its reflections on the wet street
come from the painting's plate on a screen 2 km off, seen by glossy rays only (as in scene.py).
"""
import os
import sys
import importlib.util

import bpy

ARGS = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []


def arg(k, default=None):
    return ARGS[ARGS.index('--' + k) + 1] if '--' + k in ARGS else default


HERE = os.path.dirname(os.path.abspath(__file__))
CAMERAS = [                  # (name, (eye, target, lens) or None for the painting's own camera, the plate made for it)
    ('1 Le dessin', None, 'plate_painting.exr'),
    ('2 Bout de rue', ((0.0, 13.0, 1.6), (0.0, 46.0, 3.0), 24), 'plate_view_up_street.exr'),
    ('3 Trottoir droit', ((-0.9, 4.5, 1.6), (4.6, 10.5, 2.2), 24), 'plate_view_right_shops.exr'),
    ('4 Depuis la rambarde', ((0.0, 53.3, 1.75), (0.0, 0.0, 2.6), 24), 'plate_view_from_railing.exr'),
    ('5 Trottoir gauche', ((-3.55, 9.6, 1.6), (-4.6, 40.0, 2.3), 24), 'plate_view_left_shops.exr'),
]
FRENCH = {                   # part: (its collection, the name of the part inside it when the collection holds several)
    'dojo': ('Dojo', None), 'dagashiya': ('Confiserie', None), 'vending': ('Distributeurs', None),
    'kirua_house': ('Maison rouge', None), 'oden': ('Oden', None), 'end_houses': ('Maisons du fond', None),
    'center': ('Centre Pokémon', None), 'cherry': ('Cerisier', None), 'trees_left': ('Arbres', None),
    'tower_right': ('Immeuble', 'Immeuble · la tour'), 'building_b': ('Immeuble', 'Immeuble · derrière Ichiraku'),
    'ichiraku': ('Ichiraku', None), 'arcade': ('Arcade', None),
    'street': ('Route', 'Route · chaussée et trottoirs'), 'pole': ('Route', 'Route · lampadaire'),
    'bicycle': ('Route', 'Route · vélo'),
    'char_obaachan': ('Personnages', 'Personnages · la grand-mère'), 'char_coder': ('Personnages', 'Personnages · au bureau'),
    'char_cat': ('Personnages', 'Personnages · le chat'),
}


LIGHTER = {                  # (the heaviest meshes, decimated where it does not show: the trees' wood under their leaves and
    # blossom, the noren's cloth, the sweet shop's goods and walls of shelves seen through its front, the oden's roof)
    'cherry_wood': 0.5, 'cherry_trunk': 0.5, 'dojo_wood': 0.5, 'dojo_trunk': 0.5, 'rhodo_wood': 0.5, 'rhodo_trunk': 0.5,
    'ichiraku_noren': 0.5, 'dagashiya_far_goods': 0.5, 'dagashiya_near_wall': 0.6, 'dagashiya_side_wall': 0.6,
    'dagashiya_hangings': 0.6, 'oden_roof': 0.6,
}


def lighter(log):
    """the meshes of LIGHTER decimated once (their attributes carried over), in place"""
    done = []
    mods = []
    for ob in bpy.context.scene.objects:
        if ob.type != 'MESH':
            continue
        key = ob.name.split('.')[0]
        r = LIGHTER.get(key)
        if r is None or ob.data.users > 1 or len(ob.data.polygons) < 20000:
            continue
        md = ob.modifiers.new('plus_leger', 'DECIMATE')
        md.ratio = r
        mods.append((ob, md))
    dg = bpy.context.evaluated_depsgraph_get()
    for ob, md in mods:
        old = ob.data
        me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
        ob.modifiers.remove(md)
        n0, n1 = len(old.polygons), len(me.polygons)
        me.name = old.name
        ob.data = me
        done.append('%s %d>%d' % (ob.name, n0, n1))
    log.append('decimated: ' + ', '.join(done))


def load_kit(path):
    spec = importlib.util.spec_from_file_location('kit', path)
    kit = importlib.util.module_from_spec(spec)
    sys.path.insert(0, os.path.dirname(path))
    spec.loader.exec_module(kit)
    return kit


def scene_function(name):
    """a function of scene.py, taken from its source (scene.py runs its main when imported)"""
    src = open(os.path.join(HERE, 'scene.py'), encoding='utf-8').read()
    i = src.index('def %s(' % name)
    j = src.index('\ndef ', i + 10)
    return src[i:j]


def top_collection(scene, name):
    c = bpy.data.collections.get(name)
    if c is None:
        c = bpy.data.collections.new(name)
    if c.name not in scene.collection.children:
        scene.collection.children.link(c)
    return c


def sources():
    """the collections that other objects instance (they must stay as they are)"""
    out = {ob.instance_collection for ob in bpy.data.objects if ob.instance_type == 'COLLECTION' and ob.instance_collection}
    for ng in bpy.data.node_groups:
        for n in ng.nodes:
            if n.type == 'COLLECTION_INFO' and n.inputs[0].default_value:
                out.add(n.inputs[0].default_value)
    return out


def move(ob, dest, keep, tree):
    """ob into dest, out of the scene's other collections (not out of those that only serve light linking or
    instancing, which stay as they are)"""
    for c in list(ob.users_collection):
        if c is not dest and c not in keep and (c in tree or c == bpy.context.scene.collection):
            c.objects.unlink(ob)
    if ob.name not in dest.objects:
        dest.objects.link(ob)


def cameras(scene, kit):
    for ob in [o for o in scene.objects if o.type == 'CAMERA']:
        bpy.data.objects.remove(ob, do_unlink=True)
    col = top_collection(scene, 'Caméras')
    made = []
    for k, (name, view, plate) in enumerate(CAMERAS):
        ob = kit.painting_camera(name) if view is None else kit.view_camera(view[0], view[1], view[2], name=name)
        ob['plate'] = k
        move(ob, col, set(), set(scene.collection.children_recursive))
        made.append(ob)
    scene.camera = made[0]
    return made


def backdrop(scene, plates):
    """the world's camera rays: the plate of the active camera (chosen by a driver without script), by window coordinates"""
    nt = scene.world.node_tree
    mix = next(n for n in nt.nodes if n.type == 'MIX_SHADER' and n.inputs[0].is_linked
               and n.inputs[0].links[0].from_socket.name == 'Is Camera Ray')
    tc = nt.nodes.new('ShaderNodeTexCoord')
    sel = nt.nodes.new('ShaderNodeValue')
    sel.name = sel.label = 'plaque de la caméra active'
    fc = sel.outputs[0].driver_add('default_value')
    d = fc.driver
    d.type = 'AVERAGE'                               # (no expression: nothing for Python to run)
    v = d.variables.new()
    v.name, v.type = 'plaque', 'SINGLE_PROP'
    v.targets[0].id_type, v.targets[0].id, v.targets[0].data_path = 'SCENE', scene, 'camera["plate"]'
    total = None
    for k, (name, view, plate) in enumerate(CAMERAS):
        img = bpy.data.images.load(os.path.join(plates, plate), check_existing=False)
        img.name = 'paysage · ' + name
        img.pack()
        tex = nt.nodes.new('ShaderNodeTexImage')
        tex.image, tex.extension, tex.interpolation = img, 'EXTEND', 'Linear'
        nt.links.new(tc.outputs['Window'], tex.inputs['Vector'])
        dif = nt.nodes.new('ShaderNodeMath')
        dif.operation = 'SUBTRACT'
        nt.links.new(sel.outputs[0], dif.inputs[0])
        dif.inputs[1].default_value = k
        on = nt.nodes.new('ShaderNodeMapRange')       # (1 at k, 0 from half a step away)
        on.clamp = True
        ab = nt.nodes.new('ShaderNodeMath')
        ab.operation = 'ABSOLUTE'
        nt.links.new(dif.outputs[0], ab.inputs[0])
        nt.links.new(ab.outputs[0], on.inputs['Value'])
        on.inputs['From Min'].default_value, on.inputs['From Max'].default_value = 0.0, 0.5
        on.inputs['To Min'].default_value, on.inputs['To Max'].default_value = 1.0, 0.0
        mul = nt.nodes.new('ShaderNodeVectorMath')
        mul.operation = 'SCALE'
        nt.links.new(tex.outputs['Color'], mul.inputs[0])
        nt.links.new(on.outputs['Result'], mul.inputs['Scale'])
        if total is None:
            total = mul.outputs['Vector']
        else:
            add = nt.nodes.new('ShaderNodeVectorMath')
            add.operation = 'ADD'
            nt.links.new(total, add.inputs[0])
            nt.links.new(mul.outputs['Vector'], add.inputs[1])
            total = add.outputs['Vector']
    bg = nt.nodes.new('ShaderNodeBackground')
    nt.links.new(total, bg.inputs['Color'])
    nt.links.new(bg.outputs['Background'], mix.inputs[2])


def collections(scene):
    keep = sources()
    parts = [c for c in scene.collection.children if c.name in FRENCH]
    for c in parts:
        french, inner = FRENCH[c.name]
        scene.collection.children.unlink(c)
        if inner is None:
            c.name = french
            if c.name not in scene.collection.children:
                scene.collection.children.link(c)
        else:
            top = top_collection(scene, french)
            c.name = inner
            top.children.link(c)
    lights, screens, land = top_collection(scene, 'Lumières'), top_collection(scene, 'Écrans'), top_collection(scene, 'Paysage')
    route = bpy.data.collections.get('Route') or top_collection(scene, 'Route')
    tree = set(scene.collection.children_recursive)
    for ob in list(scene.objects):
        if ob.type == 'LIGHT':
            move(ob, lights, keep, tree)
        elif ob.type == 'MESH' and ob.name.startswith('screen_'):
            move(ob, screens, keep, tree)
        elif ob.name == 'far_reflection':
            ob.name = 'paysage · reflets'
            move(ob, land, keep, tree)
        elif ob.name in scene.collection.objects:
            move(ob, route, keep, tree)


def viewports():
    for sc in bpy.data.screens:
        for area in sc.areas:
            if area.type == 'VIEW_3D':
                sp = area.spaces.active
                sp.shading.type = 'SOLID'
                sp.clip_end = 50000
                if sp.region_3d:
                    sp.region_3d.view_perspective = 'CAMERA'


def main():
    src, plates, kit_path, out = arg('blend'), arg('plates'), arg('kit'), arg('out')
    bpy.ops.wm.open_mainfile(filepath=os.path.abspath(src))
    scene = bpy.context.scene
    kit = load_kit(kit_path)
    log = []
    # what the street hides for good: away
    for c in [c for c in scene.collection.children if c.name in ('fuji', 'far_city', 'far_sky')]:
        scene.collection.children.unlink(c)
    gone = [ob.name for ob in scene.objects if ob.hide_render]
    for n in gone:
        bpy.data.objects.remove(bpy.data.objects[n], do_unlink=True)
    log.append('hidden objects taken away: %d' % len(gone))
    lighter(log)
    cams = cameras(scene, kit)
    backdrop(scene, plates)
    ns = {'bpy': bpy, 'os': os, 'kit': kit}
    exec(scene_function('far_reflection'), ns)
    ns['far_reflection'](scene, os.path.join(plates, 'plate_painting.exr'))
    img = bpy.data.materials['far_reflection'].node_tree.nodes['Image Texture'].image
    img.name = 'paysage · reflets'
    img.pack()
    collections(scene)
    # render: Cycles, 64 samples denoised, 1456 x 816, the GPU when there is one; the film opaque (the world shows the
    # far landscape); no persistent data (memory)
    r, c = scene.render, scene.cycles
    r.engine = 'CYCLES'
    c.device = 'GPU'
    c.samples, c.use_denoising = 64, True
    c.use_adaptive_sampling, c.adaptive_threshold = True, 0.045
    c.max_bounces, c.diffuse_bounces, c.glossy_bounces, c.transmission_bounces, c.transparent_max_bounces = 5, 2, 3, 4, 24
    c.sample_clamp_indirect = 3.0
    r.resolution_x, r.resolution_y, r.resolution_percentage = 1456, 816, 100
    r.film_transparent = False
    r.compositor_device = 'CPU'                      # (the evening haze and the lamps' halo: light, and sure everywhere)
    r.use_persistent_data = False
    r.use_simplify, r.simplify_subdivision_render = True, 2
    r.image_settings.file_format, r.image_settings.color_mode, r.image_settings.color_depth = 'PNG', 'RGB', '8'
    scene.camera = cams[0]
    scene.frame_set(1)
    viewports()
    for me in bpy.data.meshes:                       # (the selection layers: of no use here)
        for a in [a.name for a in me.attributes if a.name in ('.select_vert', '.select_edge', '.select_poly')]:
            me.attributes.remove(me.attributes[a])
    # everything inside the file, nothing left unused
    for _ in range(3):
        bpy.data.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)
    for im in bpy.data.images:
        if im.source == 'FILE' and im.packed_file is None and im.filepath:
            im.pack()
    for f in bpy.data.fonts:
        if f.filepath and f.filepath != '<builtin>' and f.packed_file is None:
            f.pack()
    missing = [im.name for im in bpy.data.images if im.source == 'FILE' and im.packed_file is None]
    log.append('images: %d, packed: %d, not packed: %s' % (len(bpy.data.images),
               sum(1 for im in bpy.data.images if im.packed_file), ', '.join(missing) or '-'))
    log.append('libraries: %d, texts: %d' % (len(bpy.data.libraries), len(bpy.data.texts)))
    big = sorted(((im.size[0] * im.size[1], im.name, tuple(im.size), im.is_float) for im in bpy.data.images), reverse=True)[:12]
    log.append('largest pictures: ' + '; '.join('%s %dx%d%s' % (n, s[0], s[1], ' float' if fl else '') for _, n, s, fl in big))
    os.makedirs(out, exist_ok=True)
    path = os.path.join(out, 'rue_3d.blend')
    bpy.ops.wm.save_as_mainfile(filepath=path, compress=True, relative_remap=True)
    log.append('saved %s: %.1f MB' % (path, os.path.getsize(path) / 1e6))
    print('\n'.join('OWNER ' + x for x in log))


if __name__ == '__main__':
    main()
