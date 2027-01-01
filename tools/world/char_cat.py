"""The black cat in the dark between the end house's two sliding doors, sitting upright, its tail round its paws.

    blender -b --factory-startup --disable-autoexec --python tools/world/char_cat.py -- --render DIR [--only compare,close,...]
    ... -- --glb                     writes assets/world_parts/char_cat.glb

build(collection) puts it at its place: 'cat' (an empty on the floor), its body, 'cat_head' (its origin at the neck: it turns,
tilts), the two eyes and their lids (origins at the eyes' middles: `blink(1)` shuts them).
Its base is "Egyptian Cat Statue" by andrespiroso (CC BY 4.0, see CREDITS_people.md), fetched to a cache outside the repo and
checked; only its lambert1 mesh is read, as a distance field, reshaped and sculpted into a living house cat.
In the painting only its eyes show: two lit pixels, (833, 630) and (835, 630).
"""
import hashlib
import math
import os
import subprocess
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from char_common import *  # noqa: E402,F401,F403
from char_common import V  # noqa: E402
from mathutils.bvhtree import BVHTree  # noqa: E402

URL = 'https://huggingface.co/datasets/allenai/objaverse/resolve/main/glbs/000-020/c1a2e4f32e5b461c94698a3543fb198b.glb'
SHA = '6053ce7aae62bd15b0ba8bb75ac5f03dcbd97ebbce32991ccee0f4ff36d15348'
CACHE = os.environ.get('WORLD_CACHE') or os.path.join(os.path.expanduser('~'), '.cache', 'world_parts', 'cat')
BOX = (806, 606, 862, 640)
AT = (6.543, 46.80, .39)                        # on the house's floor, 0.24 m behind its doors
FUR, EYES = '#0c0c12', '#c4e678'
EYE, RE = V(.0436, -.0820, .2800), .0185        # an eye's middle, its radius
NECK = V(0, -.030, .225)


def fetch():
    """the base's file, in the cache, checked"""
    p = os.path.join(CACHE, 'base.glb')
    ok = lambda: os.path.exists(p) and hashlib.sha256(open(p, 'rb').read()).hexdigest() == SHA
    if not ok():
        os.makedirs(CACHE, exist_ok=True)
        subprocess.run(['curl', '-fsSL', '-o', p, URL], check=True)
        if not ok():
            os.remove(p)
            raise RuntimeError('the cat base is not the file expected (sha256)')
    return p


def base():
    """the statue's points and faces, brought to a sitting house cat's measures, in metres; its tail and its long ears off"""
    old = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=fetch())
    new = [o for o in bpy.data.objects if o not in old]
    k = next(o for o in new if o.type == 'MESH' and o.data.materials and o.data.materials[0].name.startswith('lambert1'))
    P = np.array([tuple(k.matrix_world @ v.co) for v in k.data.vertices])
    F = [tuple(p.vertices) for p in k.data.polygons]
    for o in new: bpy.data.objects.remove(o)
    for b in (bpy.data.meshes, bpy.data.materials, bpy.data.images):
        for q in [q for q in b if q.users == 0]: b.remove(q)
    x, y, z = P.T
    h = z + 6.179
    # heights: a shorter neck (0.7), a rounder skull, ears 25 % shorter
    Z = np.interp(h, (0, 9.4, 10.8, 12.2, 13.0, 14.28), (0, .200, .226, .281, .322, .352))
    w = np.interp(h, (0, 2, 7, 9.5, 10.8, 11.5, 14.3), (1.25, 1.30, 1.30, 1.45, 1.6, 1.3, 1.3))              # head 1.3 wider, a fuller neck
    Y = np.where((h > 10.2) & (y < -2.6), -2.6 + (y + 2.6) * .35, y)                                         # a short muzzle
    return np.stack([x * w * .0301, Y * .0315, Z], 1), F


class Baked:
    """the signed distance to a mesh, on a grid of h metres"""
    def __init__(s, P, F, h=.0045, pad=.02):
        t = BVHTree.FromPolygons([Vector(p) for p in P], F)
        s.lo, s.h = P.min(0) - pad, h
        s.n = np.ceil((P.max(0) + pad - s.lo) / h).astype(int) + 1
        s.g = np.empty(tuple(s.n))
        for i in range(s.n[0]):
            for j in range(s.n[1]):
                for k in range(s.n[2]):
                    q = Vector(s.lo + V(i, j, k) * h)
                    c, nn, _, d = t.find_nearest(q)
                    s.g[i, j, k] = d if (q - c).dot(nn) >= 0 else -d

    def __call__(s, P):
        q = np.clip((P - s.lo) / s.h, 0, s.n - 1.001)
        i = q.astype(int); t = q - i
        out = 0
        for a in (0, 1):
            for b in (0, 1):
                for c in (0, 1):
                    w = np.abs(1 - a - t[:, 0]) * np.abs(1 - b - t[:, 1]) * np.abs(1 - c - t[:, 2])
                    out = out + w * s.g[i[:, 0] + a, i[:, 1] + b, i[:, 2] + c]
        return out + length(P - np.clip(P, s.lo, s.lo + (s.n - 1) * s.h))


BASE = [None]
TAIL = [(.0, .125, .040), (.060, .132, .024), (.112, .085, .019), (.124, .010, .018), (.108, -.065, .018), (.068, -.122, .0175), (.012, -.1420, .017), (-.040, -.1360, .0165)]
TAIL_R = (.020, .019, .0185, .018, .0175, .0165, .0150, .0120)


def mirror(P): return np.abs(P) * V(1, 0, 0) + P * V(0, 1, 1)


def ruffle(P, a):
    """the coat's locks: soft uneven ridges running down"""
    u = np.arctan2(P[:, 0], P[:, 1] - .01)
    return a * (np.sin(u * 23 + 3 * np.sin(P[:, 2] * 31)) * np.sin(P[:, 2] * 95 + u * 4) + .6 * np.sin(u * 41 - P[:, 2] * 60) * np.sin(P[:, 2] * 150 - u * 9))


def body(P):
    q = mirror(P)
    b = np.maximum(BASE[0](P), P[:, 2] - .235)
    d = -join(-b, -np.maximum(np.abs(P[:, 0]) - .078, P[:, 1] - .146), .02)     # (what is left of the statue's tail off)
    d = join(d, ellipsoid(P, (0, .040, .108), (.078, .086, .106), rot(x=-14)), .03)
    d = join(d, ellipsoid(P, (0, -.045, .172), (.056, .050, .066)), .035)                            # a full chest
    d = join(d, cone(P, (0, -.030, .190), (0, -.038, .250), .046, .038), .03)                        # a short thick neck
    d = join(d, ellipsoid(q, (.056, .040, .062), (.040, .074, .062), rot(x=-10, z=8)), .018)         # the haunches
    leg = chain(q, [(.027, -.058, .150), (.026, -.078, .075), (.025, -.083, .020)], (.027, .0185, .0165), .01)
    d = join(d, leg, .014)
    for c, r in (((.0255, -.100, .0145), (.0190, .0275, .0150)), ((.066, -.048, .0135), (.0185, .036, .0140))):
        f = ellipsoid(q, c, r)
        for t in ((-.0062, .0062) if c[1] < -.09 else ()): f = cut(f, cone(q, (c[0] + t, c[1] - .031, .004), (c[0] + t, c[1] - .015, .026), .0009, .0004), .0045)
        d = join(d, f, .010)
    d = d - ruffle(P, .0004)
    return np.maximum(d, .0004 - P[:, 2])


def tail(P):
    d = chain(P, spline(TAIL, 22), np.interp(np.linspace(0, 1, 22), np.linspace(0, 1, 8), TAIL_R), 0)
    return np.maximum(d - .0010 * np.sin(P[:, 0] * 170 + P[:, 1] * 230 + P[:, 2] * 120), .0004 - P[:, 2])


def head(P):
    q = mirror(P)
    b = np.maximum(np.maximum(BASE[0](P), .245 - P[:, 2]), P[:, 2] - .312)
    d = join(b, ellipsoid(P, (0, -.042, .284), (.0730, .060, .050)), .02)
    d = join(d, ellipsoid(q, (.0445, -.056, .2560), (.0350, .036, .0290)), .022)                    # round cheeks
    d = join(d, ellipsoid(P, (0, -.028, .245), (.056, .046, .036)), .03)
    d = join(d, cone(P, (0, -.082, .296), (0, -.1050, .2660), .0135, .0095), .018)                  # the nose
    m = join(ellipsoid(q, (.0125, -.1010, .2530), (.0165, .0165, .0130)), ellipsoid(P, (0, -.0965, .2410), (.0170, .0165, .0120)), .006)
    d = join(d, m, .009)
    d = cut(d, cone(P, (0, -.1185, .2600), (0, -.1165, .2490), .0006, .0006), .0035)
    d = cut(d, chain(q, [(0, -.1165, .2475), (.0110, -.1140, .2430), (.0230, -.1030, .2465)], (.0005, .0006, .0003)), .0035)
    # its brow, the hollows of its eyes
    d = join(d, ellipsoid(q, (.038, -.076, .3030), (.024, .014, .0060), rot(y=12)), .014)
    d = cut(d, sphere(q, EYE + V(0, -.004, 0), RE + .0008), .005)
    # the ears: broad, thin, hollow
    R = rot(x=6, y=17, z=-12)
    p = (q - V(.0455, -.030, .3100)) @ R
    t = np.clip(p[:, 2] / .088, -.35, 1)
    w = .0330 * (1 - np.clip(t, 0, 1) ** 1.35) + .0016
    thick = .0072 + .0100 * np.clip(.5 - t, 0, 1)
    ed = lambda gx, gy: ((np.abs(p[:, 0]) / (w * gx)) ** 2 + (np.abs(p[:, 1]) / (thick * gy)) ** 2) ** .5
    e = np.maximum((ed(1, 1.6) - 1) * thick * .8, np.abs(p[:, 2] - .032) - .056)
    p2 = p - V(0, -.0098, .006)
    hol = np.maximum((((p2[:, 0] / np.maximum(w * .74, 1e-3)) ** 2 + (p2[:, 1] / .0078) ** 2) ** .5 - 1) * .0070, .006 - p2[:, 2])
    e = cut(e, hol, .003)
    d = join(d, e, .010)
    d = d - ruffle(P, .0002) * np.clip((P[:, 1] + .075) / .03, 0, 1)
    return np.maximum(d, .205 - P[:, 2])


def tex_fur():
    n = 512
    H = np.zeros((n, n))
    for cu, cv, k in ((48, 6, .3), (110, 12, .4), (200, 22, .3)):
        a = value_noise(n, cu, cu); b = value_noise(n, cv, cv + 90)
        i = (np.arange(n)[None] + (b * n / cu * 3).astype(int)) % n
        s = np.random.default_rng(cu).integers(0, n, n)[None]
        H += k * np.take_along_axis(np.repeat(value_noise(n, cu, 7)[:1], n, 0) * .55 + a * .45, np.broadcast_to(i, (n, n)), 1)
    H = (H - H.min()) / np.ptp(H)
    a = srgb(FUR) * (.55 + .85 * H)[..., None] + V(.020, .017, .024) * (H ** 4)[..., None]
    return image('cat_fur', a), image('cat_fur_n', normal_map(H, .0012, (.12, .12)), True)


def fur_uv(ob, ax=.01):
    def fn(P, fi, ls):
        u = np.arctan2(P[:, 0], P[:, 1] - ax) / (2 * math.pi)
        f = u[ls[fi]]
        u = u - np.round(u - f)
        return np.stack([u * 14, P[:, 2] / .05 + .3 * np.sin(u * 40)], 1)
    map_uv(ob, fn)


def tex_eye():
    """an eye from ahead, 2 r wide: the iris, its slit"""
    n = 256
    y, x = np.mgrid[0:n, 0:n]
    X, Z = (x + .5) / n * 2 - 1, 1 - (y + .5) / n * 2
    r = np.hypot(X, Z)
    a = srgb(EYES) * V(.88, 1, .58) * (1.02 - .42 * r ** 2.5 + .08 * np.sin(np.arctan2(Z, X) * 38) * r)[..., None]
    a[..., 0] += .05 * (1 - r) * (r < .5)
    slit = np.clip((1 - np.sqrt((X / .13) ** 2 + (Z / .78) ** 2)) * 12 + .5, 0, 1)[..., None]
    a = a * (1 - slit) + srgb('#050604') * slit
    e = a.copy()
    return image('cat_eye', a), e


def build(collection=None):
    coll = bpy.data.collections.new('char_cat')
    (collection or bpy.context.scene.collection).children.link(coll)
    BASE[0] = Baked(*base())
    fur, fur_n = tex_fur()
    m = material('cat_fur', FUR, fur, fur_n, rough=.74, spec=.22, sheen=.55, sheen_col='#8a86a8', strength=.45)
    ear = material('cat_ear', '#3a2a2e', rough=.8, spec=.2)
    nose = material('cat_nose', '#2a1c20', rough=.35, spec=.5)
    wh = material('cat_whisker', '#8c8a94', rough=.5)
    root = bpy.data.objects.new('cat', None); coll.objects.link(root); root.empty_display_size = .1
    bd = sculpt('cat_body', body, (-.13, -.15, -.005), (.13, .18, .30), .0032, 5200, coll, m)
    tl = sculpt('cat_tail', tail, (-.07, -.17, -.005), (.15, .16, .07), .0032, 1000, coll, m)
    hd = sculpt('cat_h', head, (-.12, -.13, .20), (.12, .05, .42), .0022, 5200, coll, m)
    for o in (bd, tl, hd): fur_uv(o)
    by = merge('cat_body', [bd, tl], coll)
    bits = [hd]
    nz = sculpt('n', lambda P: np.maximum(join(ellipsoid(P, (0, -.1160, .2650), (.0070, .0044, .0040)), ellipsoid(P, (0, -.1175, .2618), (.0028, .0030, .0042)), .004), -.2 - P[:, 1]), (-.01, -.125, .253), (.01, -.107, .273), .0010, 120, coll, nose)
    bits.append(nz)
    for s in (-1, 1):
        for i in range(5):
            a = (i - 2) * .13
            c = V(s * (.020 + .003 * (i % 2)), -.1130, .2535 + .0028 * (i - 2))
            e = c + .072 * V(s * math.cos(a) * .93, -.12, math.sin(a) + .06)
            C = spline([c, (c + e) / 2 + V(0, -.004, .006), e + V(0, .008, -.006)], 7)
            bits.append(tube('w', C, np.linspace(.00055, .00012, 7), coll, wh, 4))
    hd = merge('cat_head', bits, coll)
    # the eyes: glowing discs with a slit, domed; their lids
    et, ea = tex_eye()
    em = material('cat_eye', EYES, et, rough=.10, spec=.5)
    b = next(n for n in em.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    t = next(n for n in em.node_tree.nodes if n.type == 'TEX_IMAGE')
    em.node_tree.links.new(t.outputs['Color'], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = 7.5
    skin = material('cat_lid', '#0b0b10', rough=.7, spec=.3)
    parts = [by, hd]
    for s, n in ((-1, 'R'), (1, 'L')):
        c = EYE * V(s, 1, 1)
        yaw = np.array(Matrix.Rotation(math.radians(9 * s), 3, 'Z'))
        t, a = np.meshgrid(np.radians(np.linspace(2, 88, 7)), np.arange(20) * 2 * math.pi / 20, indexing='ij')
        G = RE * np.stack([np.sin(t) * np.cos(a), -np.cos(t), np.sin(t) * np.sin(a)], -1)
        o = grid('cat_eye.' + n, (G @ yaw.T)[:, ::-1], coll, em, wrap=True, cap=False)
        map_uv(o, lambda P, fi, ls: (P @ yaw)[:, [0, 2]] / (2 * RE) + .5)
        o.location = c; parts.append(o)
        for k, up in (('up', 1), ('low', -1)):
            t, a = np.meshgrid(np.radians(np.linspace(-90, 90, 13)), np.radians(np.linspace(0, 100, 8)), indexing='ij')
            R = RE * 1.045
            L = np.stack([R * np.sin(t), -R * np.cos(t) * np.cos(a), up * R * np.cos(t) * np.sin(a)], -1)
            l = grid('cat_lid_%s.%s' % (k, n), L if up > 0 else L[::-1], coll, skin, thick=.0008)
            l.location, l.rotation_euler = c, (0, 0, math.radians(9 * s))
            parts.append(l)
    # origins: the head turns about its neck
    hd.data.transform(Matrix.Translation(-Vector(NECK))); hd.location = NECK
    for o in parts:
        if o is by: o.parent = root
        elif o is hd: o.parent = root
        else: o.location = Vector(o.location) - Vector(NECK); o.parent = hd
    root.location = AT
    blink(0)
    return coll


def blink(k, tilt=-9.0):
    """its lids: 0 open, 1 shut"""
    for o in bpy.data.objects:
        if o.name.startswith('cat_lid_up'): o.rotation_euler[0] = math.radians(-(1 - k) * 40); o.rotation_euler[1] = math.radians(tilt if o.name.endswith('L') else -tilt)
        if o.name.startswith('cat_lid_low'): o.rotation_euler[0] = math.radians((1 - k) * 42)


# ================================================================ the proofs
def stage():
    """the doors and the dark room round it, as the painting shows them (the proofs only)"""
    X = lambda c, d=46.5: (c - 700) * d / 959.5
    Z = lambda r, d=46.5: 1.41 + (615 - r) * d / 959.5
    b = kit.Build('stage', 2)
    nv, nd, blk = kit.painted_wood(tuple(V(*kit.albedo((812, 618, 828, 628))) * V(1.25, .8, .72))), kit.painted_wood(tuple(V(*kit.albedo((840, 635, 858, 639))) * V(1.6, .9, .7))), kit.surface('dark', (.0012, .0012, .002), grime=0, streaks=0, splash=0)
    for c0, c1, y in ((807.8, 831.9, 46.53), (836.9, 860.6, 46.49)):
        b.box(X(c0), X(c1), y, y + .036, Z(634), Z(577), nv, .007)
        b.box(X(c0) + .06, X(c1) - .06, y - .008, y, Z(631.5), Z(610), nv, .004)
    b.box(X(800), X(870), 46.40, 46.62, Z(642), Z(634), nd, .01)
    b.box(X(800), X(870), 46.62, 48.6, .33, .39, blk, .01)
    b.box(X(800), X(870), 48.6, 48.7, .3, 3.4, blk, .01)
    b.box(X(790), X(808), 46.5, 48.7, .3, 3.4, blk, .01); b.box(X(861), X(880), 46.5, 48.7, .3, 3.4, blk, .01); b.box(X(790), X(880), 46.5, 48.7, 3.3, 3.4, blk, .01)
    for r0, r1, c in ((606, 611, '#8a3038'), (611, 615, '#7a3444'), (615, 619, '#4c2c48')): b.box(X(832, 48.5), X(837.2, 48.5), 48.5, 48.51, Z(r1, 48.5), Z(r0, 48.5), kit.emissive(c), .0005)
    b.done()
    kit.evening_light()


def studio():
    sc = bpy.context.scene
    w = bpy.data.worlds.new('studio'); w.use_nodes = True; sc.world = w
    w.node_tree.nodes['Background'].inputs[0].default_value = (.42, .42, .47, 1); w.node_tree.nodes['Background'].inputs[1].default_value = .8
    sc.compositing_node_group = None
    out = []
    for p, e, c, s in (((-.9, -1.1, 1.0), 30, '#fff4e6', .5), ((1.1, -.5, .8), 16, '#d5e0ff', .7), ((.7, 1.1, 1.1), 50, '#ffe6cc', .4), ((-1.0, .9, .8), 40, '#cfdcff', .5)):
        l = bpy.data.lights.new('studio', 'AREA'); l.energy, l.color, l.size = e, kit.hexcol(c), s
        o = bpy.data.objects.new('studio', l); o.location = V(*AT) + V(*p)
        o.rotation_euler = (Vector(AT) + Vector((0, 0, .2)) - o.location).to_track_quat('-Z', 'Y').to_euler(); sc.collection.objects.link(o); out.append(o)
    return out


def around(deg, dist, up, target, lens):
    a = math.radians(-90 + deg)
    t = Vector(AT) + Vector(target)
    return (t + Vector((math.cos(a) * dist, math.sin(a) * dist, up)), t, lens)


def proofs(dir, only, preview):
    os.makedirs(dir, exist_ok=True)
    s, k = (22, .6) if preview else (128, 1)
    P = lambda n: os.path.join(dir, n)
    if only & {'views', 'face', 'close', 'blink', 'orbit'}:
        lights = studio()
        f = kit.Build('floor'); f.box(AT[0] - 20, AT[0] + 20, AT[1] - 20, AT[1] + 20, AT[2] - .05, AT[2], material('floor', '#8d8a94', rough=.9), .01); lights.append(f.done())
        c = (0, -.005, .200)
        if 'close' in only: kit.shot(P('close.png'), kit.view_camera(*around(-24, 1.25, .20, c, 80)), (1200, 1100), k, samples=s)
        if 'face' in only: kit.shot(P('face.png'), kit.view_camera(*around(8, .75, .02, (0, -.05, .285), 90)), (1100, 1000), k, samples=s)
        if 'views' in only: sheet(dir, 'views.png', [around(q, 1.3, u, c, 78) for q, u in ((0, .08), (-65, .12), (55, .30), (165, .22))], (800, 800), 2, k, s)
        if 'blink' in only:
            blink(1); kit.shot(P('blink.png'), kit.view_camera(*around(8, .75, .02, (0, -.05, .285), 90)), (1100, 1000), k, samples=s); blink(0)
        if 'orbit' in only: orbit(P('orbit.mp4'), Vector(AT) + Vector(c), 1.15, .20, a0=-90, lens=72, samples=16 if preview else 28)
        for o in lights: bpy.data.objects.remove(o)
    if only & {'compare', 'front', 'hd'}:
        stage()
        if 'compare' in only: compare(dir, BOX, 24 if preview else 96)
        if 'hd' in only: zoom_shot(P('hd.png'), BOX, 12, s)
        if 'front' in only: kit.shot(P('front.png'), kit.painting_camera(), samples=s)


if __name__ == '__main__':
    a, val = args()
    kit.new_scene(); kit.painting_camera()
    c = build()
    print('triangles', triangles(c.all_objects))
    if '--glb' in a: export(c, os.path.join(kit.ROOT, 'assets', 'world_parts', 'char_cat.glb'))
    d = val('--render')
    if d: proofs(d, set((val('--only') or 'front,compare,close,views,orbit').split(',')), '--preview' in a)
