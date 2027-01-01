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
from mathutils.kdtree import KDTree  # noqa: E402

URL = 'https://huggingface.co/datasets/allenai/objaverse/resolve/main/glbs/000-020/c1a2e4f32e5b461c94698a3543fb198b.glb'
SHA = '6053ce7aae62bd15b0ba8bb75ac5f03dcbd97ebbce32991ccee0f4ff36d15348'
CACHE = os.environ.get('WORLD_CACHE') or os.path.join(os.path.expanduser('~'), '.cache', 'world_parts', 'cat')
BOX = (806, 606, 862, 640)
SIZE = 1.10                                     # drawn 0.38 m high, brought to 0.42: its eyes, 9 cm apart as painted, sit closer on its face
AT = (6.548, 46.80, .363)                        # on the house's floor, 0.24 m behind its doors
FUR, EYES = '#0c0c12', '#c4e678'
EYE, RE = V(.0425, -.0750, .2800), .0185        # an eye's middle, its radius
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
TAIL = [(.0, .092, .066), (.020, .126, .032), (.066, .126, .0165), (.111, .083, .0150), (.122, .010, .0140), (.107, -.063, .0130), (.068, -.116, .0120), (.016, -.1330, .0150), (-.030, -.1290, .0235)]
TAIL_R = (.0270, .0190, .0145, .0128, .0116, .0104, .0090, .0074, .0045)
MOUTH = [(0, -.1200, .2480), (.0105, -.1180, .2430), (.0250, -.1060, .2475)]
LOW = V(0, 0, -.013)                            # the head, sunk that much into its neck


def mirror(P): return np.abs(P) * V(1, 0, 0) + P * V(0, 1, 1)


def body(P):
    q = mirror(P)
    d = np.maximum(BASE[0](P), P[:, 2] - .200)
    d = common(d, ellipsoid(P, (0, .012, .105), (.084, .122, .142)), .02)                          # (the statue's tail off, its rump rounded)
    d = join(d, ellipsoid(P, (0, .032, .088), (.072, .084, .088), rot(x=-10)), .03)
    d = join(d, cone(P, (0, .010, .158), (0, .056, .084), .040, .064), .04)                          # the slope of its back
    d = join(d, ellipsoid(P, (0, -.045, .172), (.056, .050, .066)), .035)                            # a full chest
    d = join(d, cone(P, (0, -.030, .180), (0, -.032, .245), .054, .045), .03)
    d = join(d, cone(P, (0, .022, .170), (0, -.018, .262), .042, .033), .03)                         # its nape                        # a short thick neck
    d = join(d, ellipsoid(q, (.043, -.006, .156), (.022, .030, .052), rot(x=-22)), .006)              # its shoulder blades
    th = join(ellipsoid(q, (.063, .030, .070), (.042, .057, .063), rot(x=-18, z=10)), ellipsoid(q, (.074, -.016, .052), (.026, .034, .038)), .02)
    d = join(d, th, .0025)                                                                            # its thighs, folded, their knees
    s = np.where(P[:, 0] > 0, -.007, 0)                                                              # (one paw a little ahead)
    leg = chain(q - np.stack([0 * s, s, 0 * s], 1), [(.028, -.056, .150), (.0265, -.076, .080), (.0255, -.078, .036), (.0255, -.085, .018)], (.027, .0178, .0120, .0150), .008)
    d = join(d, leg, .012)
    for c, rr, m, o in (((.0255, -.100, .0140), (.0195, .0270, .0145), 1, s), ((.070, -.050, .0130), (.0180, .0420, .0135), 0, 0 * s)):
        g = q - np.stack([0 * s, o, 0 * s], 1)
        f = ellipsoid(g, c, rr)
        for k in (-1, 1): f = join(f, ellipsoid(g, (c[0] + k * .0048, c[1] - rr[1] * .62, .0095), (.0056, .0115, .0102)), .0004)
        for k in (-1, 1): f = join(f, ellipsoid(g, (c[0] + k * .0125, c[1] - rr[1] * .48, .0090), (.0054, .0110, .0097)), .0004)
        for k in (-1, 0, 1): f = cut(f, cone(g, (c[0] + k * .0087, c[1] - rr[1] * 1.10, .0020), (c[0] + k * .0080, c[1] - rr[1] * .55, .0215), .0011, .0007), .0022)     # between its toes
        d = join(d, f, .006)
    d = cut(d, ellipsoid(P, (0, .092, .228), (.090, .056, .052), rot(x=28)), .035)                    # the dip of its nape
    d = join(d, ellipsoid(P, (0, .016, .186), (.040, .026, .022)), .025)                            # its withers
    d = cut(d, ellipsoid(q, (.101, -.004, .126), (.032, .028, .048)), .018)                         # the flank, tucked in before the thigh
    d = join(d, cone(P, (0, -.066, .238), (0, -.058, .180), .034, .044), .025)                      # its throat
    d = join(d, ellipsoid(q, (.036, -.050, .108), (.017, .016, .026)), .010)                         # its elbows, against the chest
    d = cut(d, cone(P, (0, .118, .200), (0, .172, .060), .012, .014), .05)                           # the furrow of its back
    return np.maximum(d, .0004 - P[:, 2])


def tail(P):
    d = chain(P, spline(TAIL, 26), np.interp(np.linspace(0, 1, 26), np.linspace(0, 1, 9), TAIL_R), 0)
    return np.maximum(d, .0004 - P[:, 2])


def almond(q):
    """inside the opening of its eyes: < 0"""
    u, w = q[:, 0] - EYE[0], q[:, 2] - EYE[2]
    k = np.clip(1 - (u / .0178) ** 2, 0, 1)
    up, dn = .0108 * k ** .75 + .17 * u, -.0112 * k ** .85 + .17 * u
    return np.maximum(np.maximum(w - up, dn - w), np.abs(u) - .0178)


def head(P):
    q = mirror(P)
    b = common(np.maximum(BASE[0](P), .245 - P[:, 2]), ellipsoid(P, (0, -.048, .275), (.078, .072, .060)), .01)
    d = join(b, ellipsoid(P, (0, -.040, .287), (.0665, .057, .0535)), .02)                           # a round skull
    d = join(d, ellipsoid(q, (.0390, -.061, .2590), (.0320, .030, .0265)), .024)                     # round cheeks
    d = join(d, cone(P, (0, -.030, .262), (0, -.026, .205), .046, .043), .03)
    d = join(d, cone(P, (0, -.074, .300), (0, -.1085, .2690), .0160, .0108), .018)                   # the nose
    pad = join(ellipsoid(q, (.0135, -.1050, .2540), (.0155, .0180, .0135)), ellipsoid(q, (.0240, -.0960, .2525), (.0135, .0160, .0125)), .01)
    m = join(pad, ellipsoid(P, (0, -.0960, .2400), (.0110, .0140, .0085)), .006)
    d = join(d, m, .008)
    d = cut(d, cone(P, (0, -.1215, .2620), (0, -.1200, .2490), .0010, .0010), .004)
    d = cut(d, chain(q, MOUTH, (.0012, .0012, .0006)), .0035)
    d = join(d, ellipsoid(q, (.036, -.072, .3020), (.024, .014, .0070), rot(y=-6)), .014)            # its brow
    d = join(d, ellipsoid(q, (.0480, -.0190, .3130), (.0230, .0170, .0160), rot(y=35)), .016)         # the skull rises into the ears
    # its lids: skin round the eyeball, an almond opening turned up outside
    d = cut(d, sphere(q, EYE + V(0, -.018, 0), .012), .016)
    d = join(d, sphere(q, EYE, RE + .0018), .008)
    d = cut(d, np.maximum(almond(q), P[:, 1] - EYE[1]), .0016)
    return np.maximum(d, .205 - P[:, 2])


def ear(s, grow=0.0):
    """a thin leaf, cupped, open ahead and a little outwards: its points (rows up, columns across), its inside first"""
    R = np.array(Matrix.Rotation(math.radians(s * 24), 3, 'Z') @ Matrix.Rotation(math.radians(s * 17), 3, 'Y') @ Matrix.Rotation(math.radians(8), 3, 'X'))
    t, a = np.meshgrid(1 - 1.24 * np.linspace(1, 0, 15) ** 1.25, np.linspace(-1, 1, 13), indexing='ij')
    T = np.clip(t, 0, 1)
    w = .0345 * np.sqrt(np.clip(1 - T ** 1.75, 0, 1)) * (1 - .30 * T) + .0032 * (1 - .92 * T ** 5)
    w = w * np.clip(1 + 2.6 * np.minimum(t, 0), .3, 1)                     # (its base rolls into the fur)
    x = w * np.sin(a * 1.35) / math.sin(1.35) + s * .005 * T
    y = -(.027 * (1 - .40 * T)) * w / .0357 * (1 - np.cos(a * 1.35)) / (1 - math.cos(1.35)) + .012 * T ** 2
    z = .0640 * t - .006 * a ** 2 * (1 - T)
    G = np.stack([x, y, z], -1) @ R.T + V(s * .0370, -.0220, .3150)
    return G


def tex_fur():
    n = 512
    H = np.zeros((n, n))
    for cu, cv, k in ((48, 6, .3), (110, 12, .4), (200, 22, .3)):
        a = value_noise(n, cu, cu); b = value_noise(n, cv, cv + 90)
        i = (np.arange(n)[None] + (b * n / cu * 3).astype(int)) % n
        s = np.random.default_rng(cu).integers(0, n, n)[None]
        H += k * np.take_along_axis(np.repeat(value_noise(n, cu, 7)[:1], n, 0) * .55 + a * .45, np.broadcast_to(i, (n, n)), 1)
    H = (H - H.min()) / np.ptp(H)
    a = srgb(FUR) * (.45 + .6 * H)[..., None]
    return image('cat_fur', a), image('cat_fur_n', normal_map(H, .0012, (.12, .12)), True)


def fur_uv(ob, ax=.01):
    def fn(P, fi, ls):
        u = np.arctan2(P[:, 0], P[:, 1] - ax) / (2 * math.pi)
        f = u[ls[fi]]
        u = u - np.round(u - f)
        return np.stack([u * 14, P[:, 2] / .05 + .3 * np.sin(u * 40)], 1)
    map_uv(ob, fn)


def tex_eye():
    """an eye from ahead, 2 r wide: gold round its slit, then green, a dark ring; one round light"""
    n = 256
    y, x = np.mgrid[0:n, 0:n]
    X, Z = (x + .5) / n * 2 - 1, 1 - (y + .5) / n * 2
    r, t = np.hypot(X, Z), np.arctan2(Z, X)
    k = np.clip((r - .16) / .55, 0, 1)[..., None]
    fib = .90 + .12 * np.sin(t * 46 + 3 * np.sin(t * 5)) * np.clip(r * 1.6, 0, 1) + .05 * np.sin(t * 101)
    a = (srgb('#dcc638') * (1 - k) + srgb('#6fa036') * k) * fib[..., None]
    a = a * (1 - .80 * np.clip((r - .72) / .16, 0, 1))[..., None]
    a = a * (1 - .70 * np.clip((Z - .06) / .42, 0, 1) ** 1.5)[..., None]                     # (the lid's shadow)
    slit = np.clip((.145 * np.clip(1 - (Z / .66) ** 2, 0, 1) - np.abs(X)) / .02 + .5, 0, 1) * (np.abs(Z) < .66)
    slit = np.clip(slit, 0, 1)[..., None]
    a = a * (1 - slit) + srgb('#040504') * slit
    g = np.clip((.10 - np.hypot(X + .26, Z - .27)) / .03 + .5, 0, 1)[..., None]
    return image('cat_eye', a * (1 - g) + g)


NOSE = V(0, -.118, .266)


def comb(P, N, what):
    """how the coat lies at P, its length"""
    if what == 'tail':
        C = spline(TAIL, 60); i = np.argmin(length(P[:, None] - C[None]), 1)
        t = np.gradient(C, axis=0)[i]
        l = np.interp(i, (0, 10, 40, 59), (.0078, .0092, .0095, .0085))
    elif what == 'body':
        front = np.clip((-.01 - P[:, 1]) / .05, 0, 1)
        t = np.stack([P[:, 0] * 3, .55 - .95 * front, np.full(len(P), -1.0)], 1)
        l = .0075 + .0022 * front * np.clip((P[:, 2] - .10) / .05, 0, 1)
        l = np.where(P[:, 2] < .045, .0017 + .07 * np.clip(P[:, 2] - .02, 0, 1), l)
    else:
        t = P - NOSE
        t = t / length(t)[:, None] + V(0, .25, -.15)
        back = np.clip((P[:, 1] + .045) / .05, 0, 1)[:, None]                 # (behind: down to its nape)
        t = t * (1 - back) + np.stack([P[:, 0] * 2, np.full(len(P), .25), np.full(len(P), -1.0)], 1) * back
        d = length(P - NOSE)
        l = np.interp(d, (.0, .018, .05, .09, .13), (.0012, .0018, .0042, .0070, .0090))
        cheek = np.clip((np.abs(P[:, 0]) - .050) / .018, 0, 1) * np.clip((.285 - P[:, 2]) / .02, 0, 1)
        l = l + .0090 * cheek + .0050 * np.clip((.240 - P[:, 2]) / .02, 0, 1)
        t = t + np.stack([np.sign(P[:, 0]) * .5 * cheek, .3 * cheek, -.9 * cheek], 1)
    return t, l


def coat(name, ob, what, n, coll, mat, light, seed=1, lift=.38, **kw):
    """short fur combed on a mesh: strands (light: single triangles, for the .glb)"""
    r = np.random.default_rng(seed)
    me = ob.data
    me.calc_loop_triangles()
    T = np.empty(len(me.loop_triangles) * 3, int); me.loop_triangles.foreach_get('vertices', T); T = T.reshape(-1, 3)
    Q = verts(ob)
    nn = np.empty(len(me.corner_normals) * 3); me.corner_normals.foreach_get('vector', nn)
    L = np.empty(len(me.loop_triangles) * 3, int); me.loop_triangles.foreach_get('loops', L); NN = nn.reshape(-1, 3)[L.reshape(-1, 3)]
    a, b, c = Q[T[:, 0]], Q[T[:, 1]], Q[T[:, 2]]
    A = length(np.cross(b - a, c - a))
    i = r.choice(len(T), n, p=A / A.sum())
    u, v = r.random(n), r.random(n); k = u + v > 1; u[k], v[k] = 1 - u[k], 1 - v[k]
    w = np.stack([1 - u - v, u, v], 1)
    P = (np.stack([a[i], b[i], c[i]], 1) * w[..., None]).sum(1)
    N = (NN[i] * w[..., None]).sum(1); N /= length(N)[:, None]
    ok = P[:, 2] > .0015
    if what == 'head':
        q = mirror(P)
        ok &= (almond(q) > .0024) | (P[:, 1] > EYE[1] + .01)
        ok &= length((P - V(0, -.1175, .2655)) * V(1, 1, 1.4)) > .0080
        ok &= (P[:, 2] > .212)
        ok &= np.minimum(chain(q, MOUTH, (0, 0, 0)), cone(P, (0, -.1215, .2620), (0, -.1200, .2490), 0, 0)) > .0021       # (the line of its mouth stays bare)
    if what == 'body': ok &= P[:, 2] < .262
    P, N = P[ok], N[ok]
    t, l = comb(P, N, what)
    clump = np.sin(P[:, 0] * 420 + 9 * np.sin(P[:, 2] * 160)) * np.sin(P[:, 2] * 380 + 7 * np.sin(P[:, 1] * 190))
    t = t / length(t)[:, None] + r.normal(0, .13, P.shape) + .16 * clump[:, None] * np.cross(N, t / length(t)[:, None])
    t = t - N * (t * N).sum(1)[:, None]; t /= np.maximum(length(t)[:, None], 1e-6)
    l = l * r.uniform(.65, 1.25, len(P))
    return strands(name, P, N, t, l, coll, mat, light, lift, **kw)


def strands(name, P, N, t, l, coll, mat, light, lift=.38, w=.00013, bend=.25, clump=.55, lock=11):
    l = l[:, None]
    # locks: the tips of neighbours lean towards one another
    K = max(1, len(P) // lock)
    g = np.random.default_rng(len(P)).choice(len(P), K, replace=False)
    kd = KDTree(K)
    for k, i in enumerate(g): kd.insert(Vector(P[i]), k)
    kd.balance()
    near = g[np.array([kd.find(Vector(p))[1] for p in P])]
    pull = (P[near] - P) * clump if not light else 0
    if light:
        s = np.cross(N, t) * .0011
        V_ = np.stack([P - s - N * .0006, P + s - N * .0006, P + t * l * 1.5 + N * l * lift * .8], 1).reshape(-1, 3)
        ob = new_mesh(name, V_, np.arange(len(V_)).reshape(-1, 3), coll)
        set_normals(ob, np.repeat(N, 3, 0))
        ob.data.materials.append(mat)
        return ob
    lift = (lift * np.random.default_rng(len(P) + 1).uniform(.45, 1.0, len(P)) * (1 + 1.6 * (np.random.default_rng(5).random(len(P)) < .05)))[:, None]     # (a few hairs break the outline)
    s = np.array([0, .33, .68, 1.0])
    G = P[:, None] - N[:, None] * .0005 + t[:, None] * (l * s)[..., None] * .95 + N[:, None] * (l * (lift * np.sin(s * 2.0)[None] - bend * .4 * s ** 2))[..., None] + pull[:, None] * (s ** 1.5)[None, :, None]
    cu = bpy.data.hair_curves.new(name)
    cu.add_curves([4] * len(P))
    cu.attributes['position'].data.foreach_set('vector', G.ravel())
    rad = cu.attributes.get('radius') or cu.attributes.new('radius', 'FLOAT', 'POINT')
    rad.data.foreach_set('value', np.tile(np.array([1, .9, .6, .12]) * w, len(P)))
    cu.set_types(type='CATMULL_ROM') if hasattr(cu, 'set_types') else None
    cu.materials.append(mat)
    ob = bpy.data.objects.new(name, cu)
    coll.objects.link(ob)
    return ob


def hair_mat(name, col, rough=.42):
    """its strands: near black, a soft sheen"""
    m = bpy.data.materials.new(name); m.use_nodes = True
    t = m.node_tree; t.nodes.clear()
    h = t.nodes.new('ShaderNodeBsdfHairPrincipled'); o = t.nodes.new('ShaderNodeOutputMaterial')
    h.parametrization = 'COLOR'
    h.inputs['IOR'].default_value = 1.38                                     # (a soft sheen: no grey veil)
    h.inputs['Color'].default_value = (*col, 1)
    h.inputs['Roughness'].default_value, h.inputs['Radial Roughness'].default_value, h.inputs['Random Roughness'].default_value = rough, .45, .3
    t.links.new(h.outputs[0], o.inputs[0])
    m.diffuse_color = (*col, 1)
    return m


def build(collection=None, light=False):
    """light: its coat in single triangles (the .glb); else in strands (Cycles)"""
    coll = bpy.data.collections.new('char_cat')
    (collection or bpy.context.scene.collection).children.link(coll)
    BASE[0] = Baked(*base())
    fur, fur_n = tex_fur()
    m = material('cat_fur', FUR, fur, fur_n, rough=.80, spec=.15, sheen=.25 if light else 0, sheen_col='#8a86a8', strength=.4)
    strand = m if light else hair_mat('cat_strand', (.0042, .0037, .0044))
    pale = material('cat_earhair', '#6e666c', rough=.6) if light else hair_mat('cat_earhair', (.034, .029, .030))
    g_ = np.linspace(1, 0, 64)[:, None, None]
    inner = material('cat_ear', '#2a2224', image('cat_ear', np.repeat(srgb('#58413f') * g_ + srgb('#070506') * (1 - g_), 8, 1)), rough=.9, spec=.08)
    nose = material('cat_nose', '#1c1315', rough=.45, spec=.35)
    wh = material('cat_whisker', '#85828c', rough=.5)
    root = bpy.data.objects.new('cat', None); coll.objects.link(root); root.empty_display_size = .1
    bd = sculpt('cat_body', body, (-.13, -.16, -.005), (.13, .18, .31), .0021, 6600, coll, m)
    tl = sculpt('cat_tail', tail, (-.07, -.18, -.005), (.16, .18, .10), .0030, 1100, coll, m)
    hd = sculpt('cat_h', head, (-.12, -.14, .20), (.12, .06, .36), .0019, 7200, coll, m)
    for o in (bd, tl, hd): fur_uv(o)
    k = .10 if light else 1
    fur_b = [coat('cat_coat_body', bd, 'body', int(125000 * k), coll, strand, light, clump=.30, lock=7, w=.00010), coat('cat_coat_tail', tl, 'tail', int(30000 * k), coll, strand, light, 2, .26, clump=.30, w=.00011)]
    fur_h = [coat('cat_coat_head', hd, 'head', int(62000 * k), coll, strand, light, 3, .50)]
    bits = [hd]
    r = np.random.default_rng(6)
    for s in (-1, 1):
        G = ear(s)
        G = G if s > 0 else G[:, ::-1]
        uv = np.stack(np.meshgrid(np.linspace(0, 1, 15), np.linspace(0, 1, 13), indexing='ij')[::-1], -1)
        N = grid_normals(G); N *= np.sign((N * V(s * .3, -1, 0)).sum(-1).mean())
        if np.sign((grid_normals(G) * V(s * .3, -1, 0)).sum(-1).mean()) < 0: G, N = G[:, ::-1], N[:, ::-1]
        e = grid('e', G, coll, inner, uv, thick=.0019)
        e.data.materials.append(m)
        nf = 14 * 12
        mi = np.ones(len(e.data.polygons), int); mi[:nf] = 0; e.data.polygons.foreach_set('material_index', mi)
        bits.append(e)
        # its back: very short fur; long pale hairs from the inner edge across the cup
        B, NB = (G - N * .0019)[2:].reshape(-1, 3), -N[2:].reshape(-1, 3)
        cnt = int(9000 * k)
        i, j, u, v = r.integers(2, 14, cnt), r.integers(0, 12, cnt), r.random(cnt)[:, None], r.random(cnt)[:, None]
        pk = lambda M: (M[i, j] * (1 - u) + M[i + 1, j] * u) * (1 - v) + (M[i, j + 1] * (1 - u) + M[i + 1, j + 1] * u) * v
        p, n = pk(G - N * .0019), -pk(N)
        up = np.gradient(G, axis=0); t = pk(up); t = t / length(t)[:, None] + r.normal(0, .15, p.shape)
        fur_h.append(strands('cat_coat_ear', p, n, t, r.uniform(.0025, .0042, cnt), coll, strand, light, .28))
        # its rim, furred
        cnt = int(5200 * k)
        rim = np.concatenate([G[2:, 0], G[-1, 1:-1], G[2:, -1][::-1]]); rn = np.concatenate([N[2:, 0], N[-1, 1:-1], N[2:, -1][::-1]])
        j = r.uniform(0, len(rim) - 1.001, cnt); i = j.astype(int); v = (j - i)[:, None]
        p, n = rim[i] * (1 - v) + rim[i + 1] * v, rn[i] * (1 - v) + rn[i + 1] * v
        out = p - G[2:].reshape(-1, 3).mean(0); out = out - n * (out * n).sum(1)[:, None]; out /= length(out)[:, None]
        q_ = r.uniform(0, 1, cnt)[:, None]
        p = p - n * .0019 * q_
        nn = out * .8 + n * (.9 - 1.8 * q_); nn /= length(nn)[:, None]
        t = V(0, 0, 1.0) + r.normal(0, .25, (cnt, 3)) + out * .4; t /= length(t)[:, None]
        fur_h.append(strands('cat_coat_rim', p, nn, t, r.uniform(.0018, .0032, cnt) * np.clip(1.25 - (p[:, 2] - .318) / .075, .35, 1), coll, strand, light, .55))
        edge = G[:, 0] if abs(G[6, 0, 0]) < abs(G[6, -1, 0]) else G[:, -1]
        cnt = 620 if not light else 40
        i = r.uniform(2.5, 6.8, cnt); p = np.stack([np.interp(i, np.arange(15), edge[:, c]) for c in range(3)], 1) + r.normal(0, .0012, (cnt, 3)) + V(s * .0035, .004, 0) * r.uniform(0, 8, cnt)[:, None] + V(0, .006, 0) * r.uniform(0, 1, cnt)[:, None]
        t = V(s * .70, .05, .75) + r.normal(0, .20, (cnt, 3)); t /= length(t)[:, None]
        fur_h.append(strands('cat_earhair', p, np.tile(V(0, -1.0, 0), (cnt, 1)), t, r.uniform(.012, .024, cnt), coll, pale, light, .18, .00010))
    nz = sculpt('n', lambda P: cut(join(ellipsoid(mirror(P), (.0036, -.1165, .2680), (.0060, .0048, .0036)), ellipsoid(P, (0, -.1190, .2645), (.0034, .0042, .0044)), .004),
                                   ellipsoid(mirror(P), (.0055, -.1225, .2662), (.0016, .0026, .0011)), .0012), (-.012, -.129, .253), (.012, -.108, .276), .0008, 320, coll, nose)
    bits.append(nz)
    for s in (-1, 1):
        for i in range(9):
            a = math.radians((-30, -21, -12, -4, 4, -26, -16, -8, 1)[i])
            L = r.uniform(.058, .088) * (1 if i < 5 else .75)
            c = V(s * (.019 + .0035 * (i % 3)), -.1160 + .0028 * (i % 3), .2525 + .0030 * (i % 5 - 2))
            e = c + L * V(s * math.cos(a) * .93, -.10 + .25 * (i % 3) * .3, math.sin(a))
            C = spline([c, c * .55 + e * .45 + V(0, -.006, .007), e + V(0, .010, -.005 - .006 * r.random())], 10)
            bits.append(tube('w', C, np.linspace(.00021, .00004, 10), coll, wh, 3, cap=False))
        for i in range(3):
            c = V(s * (.030 + .006 * i), -.084 + .003 * i, .3070)
            C = spline([c, c + V(s * .006 * i, -.012, .016), c + V(s * (.006 + .010 * i), -.010, .036 - .004 * i)], 8)
            bits.append(tube('w', C, np.linspace(.00018, .00004, 8), coll, wh, 3, cap=False))
    # (the joined head keeps only its own mesh: its coat follows as children)
    hd = merge('cat_head', bits, coll)
    bd = merge('cat_body', [bd, tl], coll)
    em = material('cat_eye', EYES, tex_eye(), rough=.06, spec=.5, coat=.5)
    b = next(n for n in em.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    t = next(n for n in em.node_tree.nodes if n.type == 'TEX_IMAGE')
    em.node_tree.links.new(t.outputs['Color'], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = 7.0
    b.inputs['Emission Strength'].default_value = 1.3
    if not light:
        # (an eyeshine: soft from near, bright and paler from the street, where an eye is half a pixel; it lights nothing round it)
        T_ = em.node_tree
        lp = T_.nodes.new('ShaderNodeLightPath'); mr = T_.nodes.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value, mr.inputs['From Max'].default_value = 3, 40
        mr.inputs['To Min'].default_value, mr.inputs['To Max'].default_value = 1.0, 5.0
        mu = T_.nodes.new('ShaderNodeMath'); mu.operation = 'MULTIPLY'
        T_.links.new(lp.outputs['Ray Length'], mr.inputs['Value']); T_.links.new(mr.outputs[0], mu.inputs[0]); T_.links.new(lp.outputs['Is Camera Ray'], mu.inputs[1]); T_.links.new(mu.outputs[0], b.inputs['Emission Strength'])
        pl = T_.nodes.new('ShaderNodeMapRange'); pl.inputs['From Min'].default_value, pl.inputs['From Max'].default_value = 3, 40; pl.inputs['To Max'].default_value = 1.0
        mx = T_.nodes.new('ShaderNodeMixRGB'); mx.inputs[2].default_value = (.62, .64, .60, 1)
        bw = T_.nodes.new('ShaderNodeMixRGB'); bw.blend_type = 'MULTIPLY'; bw.inputs[0].default_value = 1; bw.inputs[2].default_value = (1.0, .93, 2.9, 1)
        T_.links.new(t.outputs['Color'], bw.inputs[1]); T_.links.new(lp.outputs['Ray Length'], pl.inputs['Value']); T_.links.new(pl.outputs[0], mx.inputs[0]); T_.links.new(t.outputs['Color'], mx.inputs[1]); T_.links.new(bw.outputs[0], mx.inputs[2])
        T_.links.new(mx.outputs[0], b.inputs['Emission Color'])
    skin = material('cat_lid', '#050506', rough=.9, spec=.05)
    parts = []
    for s, n in ((-1, 'R'), (1, 'L')):
        c = EYE * V(s, 1, 1)
        t, a = np.meshgrid(np.radians(np.linspace(2, 88, 8)), np.arange(20) * 2 * math.pi / 20, indexing='ij')
        G = RE * np.stack([np.sin(t) * np.cos(a), -np.cos(t), np.sin(t) * np.sin(a)], -1)
        o = grid('cat_eye.' + n, G[:, ::-1], coll, em, wrap=True, cap=True)
        map_uv(o, lambda P, fi, ls: P[:, [0, 2]] / (2 * RE) + .5)
        o.location = c; parts.append(o)
        # its lids, hidden in the sockets when open, their fur, their dark rims
        R = RE + .0008
        for kind, sg, arc in (('up', 1, 104), ('low', -1, 62)):
            t, a = np.meshgrid(np.radians(np.linspace(-88, 88, 13)), np.radians(np.linspace(0, arc, 9)), indexing='ij')
            L_ = np.stack([R * np.sin(t), -R * np.cos(t) * np.cos(a), sg * R * np.cos(t) * np.sin(a)], -1)
            l = grid('cat_lid_%s.%s' % (kind, n), L_ if sg > 0 else L_[::-1], coll, skin, thick=.0005)
            q = np.radians(np.linspace(-80, 80, 15))
            rim = tube('cat_rim_%s.%s' % (kind, n), np.stack([(R + .0009) * np.sin(q), -(R + .0009) * np.cos(q), 0 * q], 1), .0006, coll, skin, 5)
            rim.parent = l
            cnt = int((9000 if sg > 0 else 4500) * k)
            t, a = np.arcsin(r.uniform(-.97, .97, cnt)), np.radians(r.uniform(4, arc, cnt))
            N = np.stack([np.sin(t), -np.cos(t) * np.cos(a), sg * np.cos(t) * np.sin(a)], 1)
            T = np.stack([np.full(cnt, s * .9), np.full(cnt, .3), np.full(cnt, .5 * sg)], 1) + r.normal(0, .14, (cnt, 3))
            T = T - N * (T * N).sum(1)[:, None]; T /= length(T)[:, None]
            strands('cat_lidfur_%s.%s' % (kind, n), N * (R + .0009), N, T, r.uniform(.0026, .0042, cnt), coll, strand, light, .35).parent = l
            l.location = c; parts.append(l)
    # origins: the head turns about its neck
    for o in [hd] + [q for q in fur_h if q.type == 'MESH']: o.data.transform(Matrix.Translation(-Vector(NECK)))
    hd.location = Vector(NECK) + Vector(LOW); hd.parent = root; bd.parent = root
    for o in fur_b: o.parent = bd
    for o in fur_h:
        o.parent = hd
        if o.type != 'MESH': o.location = -Vector(NECK)
    for o in parts: o.location = Vector(o.location) - Vector(NECK); o.parent = hd
    root.location, root.scale = AT, (SIZE,) * 3
    blink(0)
    return coll


def blink(k):
    """its lids: 0 open, 1 shut"""
    for o in bpy.data.objects:
        y = math.radians(-10 if o.name.endswith('L') else 10)
        if o.name.startswith('cat_lid_up'): o.rotation_euler = (math.radians(-52 + 72 * k), y, 0)
        if o.name.startswith('cat_lid_low'): o.rotation_euler = (math.radians(50 - 31 * k), y, 0)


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
        if 'views' in only: sheet(dir, 'views.png', [around(q, 1.3, u, c, 78) for q, u in zip(range(0, 360, 45), (.08, .14, .20, .26, .24, .24, .20, .14))], (800, 800), 4, k, s)
        if 'blink' in only:
            blink(1); kit.shot(P('blink.png'), kit.view_camera(*around(8, .75, .02, (0, -.05, .285), 90)), (1100, 1000), k, samples=s); blink(0)
        if 'orbit' in only: orbit(P('orbit.mp4'), Vector(AT) + Vector(c), 1.15, .20, a0=-90, lens=72, samples=16 if preview else 28)
        for o in lights: bpy.data.objects.remove(o)
    if only & {'compare', 'front', 'hd'}:
        stage()
        if 'compare' in only: compare(dir, BOX, 512 if preview else 2048)
        if 'hd' in only: zoom_shot(P('hd.png'), BOX, 12, s)
        if 'front' in only: kit.shot(P('front.png'), kit.painting_camera(), samples=s)


if __name__ == '__main__':
    a, val = args()
    kit.new_scene(); kit.painting_camera()
    c = build(light='--glb' in a)
    print('triangles', triangles(c.all_objects))
    if '--glb' in a: export(c, os.path.join(kit.ROOT, 'assets', 'world_parts', 'char_cat.glb'))
    d = val('--render')
    if d: proofs(d, set((val('--only') or 'front,compare,close,views,orbit').split(',')), '--preview' in a)
