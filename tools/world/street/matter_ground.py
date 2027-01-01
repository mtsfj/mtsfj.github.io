"""The ground with its light and its colour apart (KIT.md, "Matter"): the assembly's street.py, slab by slab, cut in five pieces, each
with four pictures seen from right above: albedo (the colour alone), sky and lamps (the light received over pi, kit.light_code), wet.
blender -b --factory-startup -P matter_ground.py -- [all|albedo|light|file]      (writes walk/ground.glb, walk/ground_matter.png)"""
import json
import math
import os
import struct
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import GROUND, TOOLS, args, source, webp, work  # noqa: E402
sys.path.insert(0, TOOLS)
import bmesh  # noqa: E402
import bpy  # noqa: E402
import kit  # noqa: E402
import numpy as np  # noqa: E402
from trees import picture  # noqa: E402
from walk_bake import SKY  # noqa: E402

STONE, ASPHALT, CONCRETE = 6, 7, 5
# a piece: what it covers (x0, x1, y0, y1), its colour's px a metre
PIECES = {'near': (-5.7, 4.8, -4, 13.5, 140), 'mid': (-5.7, 4.8, 13.5, 28.8, 140), 'crossing': (-46, 46, 28.8, 43.5, 44),
          'back': (-5.7, 4.8, -40, -4, 90), 'around': (-46, 46, -40, 52.6, 22)}
PAD, LIGHT, WET = .7, 20, 40                                                  # (a slab may pass its piece's edge; px a metre of the light, of the water)
FOOT = (-5.025, 16.05, 24.55, .278)                                           # the oden bar's foot, which stood back in the dark under its sill
TERRACE = (-10.97, 10.39)                                                     # before the end houses: their own


def piece(x, y):
    for n, (x0, x1, y0, y1, _) in PIECES.items():
        if x0 <= x <= x1 and y0 <= y < y1:
            return n


def frame(n):
    x0, x1, y0, y1, k = PIECES[n]
    return x0 - PAD, x1 + PAD, y0 - PAD, y1 + PAD, k


def build():
    """the assembled street with this ground in it, its helpers"""
    sys.path.append(source(GROUND))
    bpy.ops.wm.open_mainfile(filepath=work('street.blend'))
    sc = bpy.context.scene
    for o in list(bpy.data.collections['ground'].all_objects):
        bpy.data.objects.remove(o)
    import street
    street.ROOT = os.path.dirname(os.path.dirname(source(GROUND)))
    street.CROSS_TINT = (1.0, 1.0, 1.0)                                        # (one asphalt everywhere)
    c = bpy.data.collections.new('walked')
    sc.collection.children.link(c)
    street.build(c)
    bpy.context.view_layer.update()
    for o in list(c.all_objects):
        if o.name.startswith(('street_back_lanes', 'street_puddles', 'street_parapet', 'street_planting')):
            bpy.data.objects.remove(o)
        elif o.name.startswith(('street_patch', 'street_manhole')):            # (in the crossing, and across the white line, they read as errors)
            least = 28 if 'manhole' in o.name else -3
            bm = bmesh.new()
            bm.from_mesh(o.data)
            bmesh.ops.delete(bm, geom=[f for f in bm.faces if (o.matrix_world @ f.calc_center_median()).y > least], context='FACES')
            bm.to_mesh(o.data)
            bm.free()
    kit.painting_camera()
    kit.evening_light(bloom=0)
    street.light_links(sc)
    mine = {o.name for o in c.all_objects}
    for o in bpy.data.objects:
        if o.type == 'MESH' and o.name not in mine:
            o.visible_camera = False
            if o.name.startswith(('ichiraku_paving', 'oden_pavement', 'center_ground')) or any(o.name in bpy.data.collections[n].all_objects for n in ('char_obaachan', 'char_cat', 'char_coder')):
                o.hide_render = True
    return sc, c, street


def above(sc, n, k):
    x0, x1, y0, y1, _ = frame(n)
    d = bpy.data.cameras.new('above')
    d.type, d.sensor_fit, d.ortho_scale, d.clip_end = 'ORTHO', 'HORIZONTAL', x1 - x0, 100
    o = bpy.data.objects.new('above', d)
    sc.collection.objects.link(o)
    o.location = ((x0 + x1) / 2, (y0 + y1) / 2, 40)
    sc.camera, r = o, sc.render
    r.resolution_x, r.resolution_y, r.resolution_percentage, r.use_compositing, r.use_persistent_data = round((x1 - x0) * k), round((y1 - y0) * k), 100, False, False
    r.image_settings.file_format, r.image_settings.color_mode, r.image_settings.color_depth = 'OPEN_EXR', 'RGB', '16'


def see(c, what):
    """the ground as the camera alone sees it: 'colour' (its own, as a light) or 'white' (a plain white, flat: the light received over
    pi); to all other rays it stays what it is"""
    for m in {m for o in c.all_objects if o.type == 'MESH' for m in o.data.materials if m}:
        t = m.node_tree
        out = next(n for n in t.nodes if n.type == 'OUTPUT_MATERIAL' and n.is_active_output)
        src = m.get('was') and t.nodes[m['was']].outputs[0] or out.inputs[0].links[0].from_socket
        if not m.get('was'):
            m['was'] = src.node.name
            m['sock'] = [s.identifier for s in src.node.outputs].index(src.identifier)
        src = t.nodes[m['was']].outputs[m['sock']]
        for n in [n for n in t.nodes if n.get('see')]:
            t.nodes.remove(n)
        mix, lp = t.nodes.new('ShaderNodeMixShader'), t.nodes.new('ShaderNodeLightPath')
        mix['see'] = lp['see'] = 1
        t.links.new(lp.outputs['Is Camera Ray'], mix.inputs[0])
        t.links.new(src, mix.inputs[1])
        if what == 'white':
            w = t.nodes.new('ShaderNodeBsdfDiffuse')
            w['see'] = 1
            w.inputs['Color'].default_value = (1, 1, 1, 1)
            t.links.new(w.outputs[0], mix.inputs[2])
        else:
            t.links.new(src, mix.inputs[2])
        t.links.new(mix.outputs[0], out.inputs[0])


def albedo(sc, c):
    """the colour pass, each pixel the mean of what it covers: the matter's grain is the page's"""
    vl = bpy.context.view_layer
    vl.use_pass_diffuse_color = vl.use_pass_glossy_color = True
    show = kit._nothing_else(list(c.all_objects))                               # (no house, no lamp: quick)
    for n in args()[1:] or PIECES:
        above(sc, n, PIECES[n][4])
        kit.quality(False, 20)
        sc.render.use_persistent_data = False
        sc.cycles.use_denoising, sc.cycles.use_adaptive_sampling, sc.cycles.max_bounces, sc.cycles.filter_width = False, False, 0, 1.5
        im = sc.render.image_settings
        im.media_type = 'MULTI_LAYER_IMAGE'
        im.file_format, sc.render.filepath = 'OPEN_EXR_MULTILAYER', work('walk', 'matter_%s_colour.exr' % n)
        bpy.ops.render.render(write_still=True)
        im.media_type = 'IMAGE'
    show()


def light(sc):
    for n in PIECES:
        for what in ('sky', 'lamps'):
            above(sc, n, LIGHT if n != 'around' else 8)
            back = kit._only_light(SKY, what)
            kit.quality(False, 200)
            sc.cycles.adaptive_threshold, sc.render.use_persistent_data = .02, False
            sc.render.filepath = work('walk', 'matter_%s_%s.exr' % (n, what))
            bpy.ops.render.render(write_still=True)
            back()


def colour_of(n):
    import OpenImageIO as oiio
    f, got, i = oiio.ImageInput.open(work('walk', 'matter_%s_colour.exr' % n)), {}, 0
    while f.seek_subimage(i, 0):
        for key in ('Diffuse Color', 'DiffCol', 'Glossy Color', 'GlossCol'):
            if str(f.spec().getattribute('name')).endswith(key):
                got[key[:4]] = np.asarray(f.read_image(i, 0, 0, 3, oiio.FLOAT)).reshape(f.spec().height, f.spec().width, 3)
        i += 1
    d, g = got['Diff'], got['Glos']
    iron = (d.max(-1) < .004) & (g.max(-1) > .01)                               # (a grate has no colour of its own but its shine's)
    d[iron] = g[iron] * .35
    return d


def water(street, n):
    """0 dry, up to .5 damp, 1 standing water: the painting's puddles, its own map folded over and over beyond its frame"""
    x0, x1, y0, y1, _ = frame(n)
    k = WET if n not in ('around', 'crossing') else 12 if n == 'around' else 24
    w, h = round((x1 - x0) * k), round((y1 - y0) * k)
    X, Y = np.meshgrid(x0 + (np.arange(w) + .5) / k, y1 - (np.arange(h) + .5) / k)
    fold = lambda v, a, b: a + np.abs((v - a + (b - a)) % (2 * (b - a)) - (b - a))
    B, top = street.wet_field()
    P, E, F_ = street.PPX, street.EYE, street.F
    cross = Y > street.DCN
    yy = np.where(cross, np.clip(Y, street.DCN + .2, 43.3), fold(Y, 6.0, 28.4))
    xx = np.where(cross, fold(X, -12.0, 12.0), X)
    g = np.where(cross | (np.abs(X) < street.KERB), 0, street.TR)
    val = street.sample(B, top, P + F_ * xx / yy, street.PPY + F_ * (E - g) / yy)
    val = street.soften(val, max(1, round(2 * k * .035)), max(1, round(5 * k * .035)))
    val = val + street.ragged(X, Y) + street.ragged(X, Y, .24, .16, 11)
    lev = np.where(cross, .92, .74)
    damp = np.clip((val - lev + .30) / .30, 0, 1) ** 2 * .5
    out = np.where(val > lev, .5 + .5 * np.clip((val - lev) / .05, 0, 1), damp)
    out[(np.abs(X) > 5.9) & ~cross] *= .5                                       # (yards: damp, no mirror)
    return out


def zones(n, shape):
    """0 elsewhere, 1 the road, 2 the left walk, 3 the right one, for each pixel of a piece's colour"""
    x0, x1, y0, y1, k = frame(n)
    X, Y = np.meshgrid(x0 + (np.arange(shape[1]) + .5) * (x1 - x0) / shape[1], y1 - (np.arange(shape[0]) + .5) * (y1 - y0) / shape[0])
    cross = (Y > 28.8) & (Y < 43.5)
    return np.where(cross | (np.abs(X) < 2.63), 1, np.where((X < -2.97) & (X > -5.62) & (Y < 28.6) | (X < -2.97) & (Y > 23.7) & (Y < 28.6) & (X > -14), 2, np.where((X > 2.97) & (X < 4.72) & (Y < 28.6) | (X > 2.97) & (Y > 26.9) & (Y < 28.6) & (X < 14), 3, 0)))


def tones(colours, lights):
    """street.py's colours are set for a wet, shining ground: alone they are far too blue. What each zone must be multiplied by for its
    colour times its light to be what the painting shows there (its dry places; marks apart)"""
    from common import CX, CY, EYE, F, H, W
    P, out = kit.srgb_to_lin(kit.poster()), {}
    for z, (xa, xb, g) in {1: (-2.5, 2.5, 0), 2: (-5.2, -3.1, .15), 3: (3.1, 4.5, .15)}.items():
        want, have = [], []
        for n in ('near', 'mid'):
            x0, x1, y0, y1, k = frame(n)
            a, l_ = colours[n], lights[n]
            X, Y = np.meshgrid(np.arange(xa, xb, .04), np.arange(max(6.4, PIECES[n][2]), min(PIECES[n][3], 20), .04))
            u, v = CX + F * X / Y, CY + F * (EYE - g) / Y
            ok = (u > 2) & (u < W - 2) & (v < H - 2)
            X, Y, u, v = X[ok], Y[ok], u[ok], v[ok]
            at = lambda q: q[((y1 - Y) / (y1 - y0) * q.shape[0]).astype(int), ((X - x0) / (x1 - x0) * q.shape[1]).astype(int)]
            c, p = at(a), P[v.astype(int), u.astype(int)]
            dry = (at(colours[n + '_wet']) < .2) & (c.mean(-1) < .16)
            want.append(p[dry])
            have.append((c * at(l_))[dry])
        want, have = np.concatenate(want), np.concatenate(have)
        w = np.array(kit.display_to_scene(kit.lin_to_srgb(np.median(want, 0))))
        t, own = w / np.median(have, 0), np.median(np.concatenate([colours[n][zones(n, colours[n].shape[:2]) == z] for n in ('near', 'mid')]), 0)
        m = own * t                                                            # (part of the painted tint is its coloured lamps', most of it on the walks)
        t = (m.mean() + (m - m.mean()) * (.4 if z != 1 else .72)) / own
        out[z] = np.clip(t, .1, 6)
        print('TONE', z, 'painted', (kit.lin_to_srgb(np.median(want, 0)) * 255).round(), 'so far', (kit._view(np.median(have, 0)[None])[0] * 255).round(), 'times', out[z].round(2), flush=True)
    return out


class Mesh:
    def __init__(self):
        self.d = {n: [[], [], [], [], []] for n in PIECES}                      # places, normals, tile metres, kinds, triangles
        self.n = dict.fromkeys(PIECES, 0)

    def add(self, n, P, N, T, kind, rnd, I, at=None):
        """at: where its pictures are read, when not right above (a kerb's face)"""
        if n is None:
            return
        d, k = self.d[n], self.n[n]
        P = np.asarray(P, float)
        x0, x1, y0, y1, _ = frame(n)
        A = P[:, :2] if at is None else np.asarray(at, float)
        d[0].append(P)
        d[1].append(np.asarray(N, float))
        d[2].append(np.c_[(A[:, 0] - x0) / (x1 - x0), (y1 - A[:, 1]) / (y1 - y0), T])
        d[3].append(np.tile((kind, rnd, 0, 255), (len(P), 1)))
        d[4].append(np.asarray(I) + k)
        self.n[n] += len(P)


def world(o):
    me, m = o.data, np.array(o.matrix_world)
    co = np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get('co', co)
    return co.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3]


def mesh(c):
    out, r = Mesh(), np.random.default_rng(5)
    ob = {o.name: o for o in c.all_objects}
    flat = lambda k: np.tile((0., 0, 1), (k, 1))
    # ---- the slabs: each its top and its chamfer, eight corners; the rows run along the street, or along the crossing
    ring = [0, 4, 5, 0, 5, 1, 1, 5, 6, 1, 6, 2, 2, 6, 7, 2, 7, 3, 3, 7, 4, 3, 4, 0, 4, 6, 5, 4, 7, 6]
    ring = np.array(ring).reshape(-1, 3)[:, ::-1]
    for name, turned in (('street_sidewalk_l', lambda x, y: y > 23.7), ('street_sidewalk_r', lambda x, y: y > 26.9), ('street_plaza', lambda x, y: True)):
        V = world(ob[name])
        assert len(V) % 12 == 0, name
        for B in V.reshape(-1, 12, 3):
            x, y = B[8:, :2].mean(0)
            if name == 'street_plaza' and TERRACE[0] - .3 < x < TERRACE[1] + .3:
                continue
            P = B[4:]
            s = np.sign(P[:4, :2] - (x, y)) * .5
            N = np.r_[np.c_[s, np.full(4, .7)], flat(4)]
            T = P[:, [0, 1]] if turned(x, y) else P[:, [1, 0]]
            out.add(piece(x, y), P, N, T - T.min(0) + r.uniform(0, 8, 2), STONE, r.integers(256), ring)
    # ---- the kerbs: front, arris, top
    V = world(ob['street_kerbs'])
    assert len(V) % 10 == 0
    for B in V.reshape(-1, 10, 3):
        a, b = B[:5], B[5:]
        x, y = B[:, :2].mean(0)
        if y > 43 and TERRACE[0] < x < TERRACE[1]:
            continue
        along = b[2, :2] - a[2, :2]
        L = float(np.linalg.norm(along))
        if L < 1e-4:
            continue
        face = a[1, :2] - a[3, :2]
        face = np.r_[face / np.linalg.norm(face), 0]
        up, off, rnd = np.array((0, 0, 1.)), r.uniform(0, 8, 2), r.integers(256)
        for (i, j), na, nb, va, vb in (((0, 1), face, face, 0, .19), ((1, 2), face, up, .19, .207), ((2, 3), up, up, .207, .38)):
            P = [a[i], b[i], b[j], a[j]]
            T = np.array([(0, va), (L, va), (L, vb), (0, vb)]) + off
            on = [p[:2] - face[:2] * (.05 if i == 0 and q < 2 else .03 if i < 2 else 0) for q, p in enumerate(P)]      # (its face reads its stone's own picture)
            I = np.array([(0, 1, 2), (0, 2, 3)])
            n = np.cross(P[1] - P[0], P[2] - P[0])
            I = I if n @ (na + nb) > 0 else I[:, ::-1]
            out.add(piece(x, min(y, 43.4)), P, [na, na, nb, nb], T, STONE, rnd, I, on)
    # ---- sheets: the road, its gutters, the beds of the joints, the ground about the houses; drains, the cover
    for name, kind, size in (('street_road', ASPHALT, 0), ('street_gutters', CONCRETE, 2), ('street_joint_bed', CONCRETE, 0), ('street_ground', CONCRETE, 0), ('street_grates', CONCRETE, .2), ('street_manhole_0', CONCRETE, .2)):
        o = ob.get(name)
        if o is None:
            continue
        V, bm = world(o), bmesh.new()
        bm.from_mesh(o.data)
        if name in ('street_joint_bed', 'street_ground'):                      # (large sheets, cut where the pieces meet)
            for at, no in [((0, v, 0), (0, 1, 0)) for v in (-40, -4, 13.5, 28.62, 28.8, 43.5)] + [((v, 0, 0), (1, 0, 0)) for v in (-46, -5.7, 4.8, 46)]:
                bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=at, plane_no=no)
        elif name == 'street_road':
            for at, no in [((0, v, 0), (0, 1, 0)) for v in (-4, 13.5, 28.8)] + [((v, 0, 0), (1, 0, 0)) for v in (-46, 46)]:
                bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=at, plane_no=no)
        M = o.matrix_world
        bm.faces.ensure_lookup_table()
        groups = {}
        for f in bm.faces:
            P = np.array([tuple(M @ v.co) for v in f.verts])
            x, y = P[:, :2].mean(0)
            if f.calc_area() < 1e-7 or name == 'street_joint_bed' and y > 43 and TERRACE[0] < x < TERRACE[1] and False:
                continue
            groups.setdefault(piece(x, y), []).append((f, P))
        for n, fs in groups.items():
            if n is None:
                continue
            index, P_, N_, T_, I_ = {}, [], [], [], []
            rnd, off = r.integers(256), r.uniform(0, 8, 2) if kind != ASPHALT else np.zeros(2)
            for f, P in fs:
                ids = []
                for v, p in zip(f.verts, P):
                    key = v.index if kind == ASPHALT or name in ('street_joint_bed', 'street_ground') else (v.index, f.index)
                    if key not in index:
                        index[key] = len(P_)
                        P_.append(p)
                        N_.append(tuple(v.normal) if kind == ASPHALT else tuple(f.normal))
                        T_.append((p[0], p[1]) if p[1] > 28.79 and n in ('crossing',) else (p[1], p[0]))
                    ids.append(index[key])
                I_ += [(ids[0], ids[i], ids[i + 1]) for i in range(1, len(ids) - 1)]
            out.add(n, P_, N_, np.array(T_) + off, kind, rnd, I_)
        bm.free()
    x, a, b, z = FOOT
    out.add('mid', [(x, a, .14), (x, b, .14), (x, b, z), (x, a, z)], [(1, 0, 0)] * 4, [(a, 0), (b, 0), (b, .14), (a, .14)], STONE, 90, [(0, 1, 2), (0, 2, 3)], [(x + .25, a), (x + .25, b), (x + .33, b), (x + .33, a)])
    return out.d


def write(path, d, pics):
    """pics: {piece: {albedo, sky, lamps, wet: a WebP}}"""
    blob, views, acc, prim, mats, im, tex, nodes, meshes = bytearray(), [], [], [], [], [], [], [], []

    def view(b, target=None):
        blob.extend(b'\0' * (-len(blob) % 4))
        views.append(dict(buffer=0, byteOffset=len(blob), byteLength=len(b), **({'target': target} if target else {})))
        blob.extend(b)
        return len(views) - 1

    def put(a, comp, typ, target=34962, norm=False, ends=False):
        acc.append(dict(bufferView=view(a.tobytes(), target), componentType=comp, count=a.size if typ == 'SCALAR' else len(a), type=typ, **({'normalized': True} if norm else {}),
                        **(dict(min=a.min(0).tolist(), max=a.max(0).tolist()) if ends else {})))
        return len(acc) - 1
    for n, (P, N, T, C, I) in d.items():
        P, N, T, C, I = np.concatenate(P), np.concatenate(N), np.concatenate(T), np.concatenate(C), np.concatenate(I)
        y = lambda a: (a[:, [0, 2, 1]] * (1, 1, -1)).astype(np.float32)
        N = N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)
        ix = I.astype(np.uint16 if len(P) < 65536 else np.uint32).ravel()
        at = dict(POSITION=put(y(P), 5126, 'VEC3', ends=True), NORMAL=put(y(N), 5126, 'VEC3'), TEXCOORD_0=put(T[:, :2].astype(np.float32), 5126, 'VEC2'),
                  TEXCOORD_1=put(T[:, 2:].astype(np.float32), 5126, 'VEC2'), COLOR_0=put(C.astype(np.uint8), 5121, 'VEC4', norm=True))
        ids = {}
        for k in ('albedo', 'sky', 'lamps', 'wet'):
            im.append(dict(mimeType='image/webp', bufferView=view(pics[n][k])))
            tex.append(dict(sampler=0, extensions=dict(EXT_texture_webp=dict(source=len(im) - 1))))
            ids[k] = len(tex) - 1
        mats.append(dict(name='matter', extras=dict(matter=1, **ids), extensions={'KHR_materials_unlit': {}},
                         pbrMetallicRoughness=dict(metallicFactor=0, roughnessFactor=1, baseColorTexture=dict(index=ids['albedo']))))
        meshes.append(dict(name='ground_' + n, primitives=[dict(attributes=at, indices=put(ix, 5123 if ix.dtype == np.uint16 else 5125, 'SCALAR', 34963), material=len(mats) - 1)]))
        nodes.append(dict(name='ground_' + n, mesh=len(meshes) - 1))
        print('PIECE', n, len(P), 'corners', len(I), 'triangles', {k: len(pics[n][k]) for k in pics[n]}, flush=True)
    blob.extend(b'\0' * (-len(blob) % 4))
    used = ['KHR_materials_unlit', 'EXT_texture_webp']
    j = json.dumps(dict(asset=dict(version='2.0'), extensionsUsed=used, extensionsRequired=used[1:], scene=0, scenes=[dict(nodes=list(range(len(nodes))))], nodes=nodes, meshes=meshes, materials=mats, textures=tex, images=im,
                        samplers=[dict(magFilter=9729, minFilter=9987, wrapS=33071, wrapT=33071)], accessors=acc, bufferViews=views, buffers=[dict(byteLength=len(blob))]), separators=(',', ':')).encode()
    j += b' ' * (-len(j) % 4)
    with open(path, 'wb') as f:
        f.write(struct.pack('<III', 0x46546C67, 2, 28 + len(j) + len(blob)) + struct.pack('<II', len(j), 0x4E4F534A) + j + struct.pack('<II', len(blob), 0x4E4942) + bytes(blob))
    print('GROUND', os.path.getsize(path), 'bytes', flush=True)


if __name__ == '__main__':
    what = (args() or ['all'])[0]
    sc, c, street = build()
    if what in ('all', 'albedo'):
        albedo(sc, c)
    if what in ('all', 'light'):
        see(c, 'white')
        light(sc)
    pics, show, colours, lights = {}, [], {}, {}
    for n in PIECES:
        colours[n] = np.clip(colour_of(n), 0, 1)
        lights[n + '_sky'], lights[n + '_lamps'] = [picture(work('walk', 'matter_%s_%s.exr' % (n, w)))[..., :3] for w in ('sky', 'lamps')]
        lights[n] = lights[n + '_sky'] + lights[n + '_lamps']
        colours[n + '_wet'] = water(street, n)
    tone = tones(colours, lights)
    for n in PIECES:
        a, w = colours[n], colours[n + '_wet']
        z, mark = zones(n, a.shape[:2]), np.clip((a.mean(-1) - .10) / .08, 0, 1)[..., None]
        for i, t in tone.items():
            on = z == i
            white = a[on].mean(-1, keepdims=True) * (.95, .93, 1.12)           # (the paint keeps its own pale tone)
            a[on] = a[on] * t * (1 - mark[on]) + white * mark[on] if i == 1 else a[on] * t
        a = np.clip(a, 0, .9)
        q = (kit.lin_to_srgb(a) * 255).round().astype(np.uint8)
        g = np.repeat((w * 255).round().astype(np.uint8)[..., None], 3, 2)
        code = lambda v: (kit.light_code(v) * 255).round().astype(np.uint8)
        pics[n] = dict(albedo=webp(q, quality=90), sky=webp(code(lights[n + '_sky']), quality=94), lamps=webp(code(lights[n + '_lamps']), quality=94), wet=webp(g, quality=88))
        if n in ('near', 'mid'):
            show.append((q, (kit.lin_to_srgb(np.clip(lights[n], 0, 1)) * 255).round().astype(np.uint8), g))
    write(work('walk', 'ground.glb'), mesh(c), pics)
    H = 1100                                                                   # ---- the three side by side, the near piece under the next
    col = lambda i: np.concatenate([(lambda a: a[(np.arange(H) * a.shape[0] / H).astype(int)][:, (np.arange(700) * a.shape[1] / 700).astype(int)])(v[i]) for v in show[::-1]], 0)
    kit.write_png(work('walk', 'ground_matter.png'), np.concatenate([col(i) for i in range(3)], 1).astype(np.float32) / 255)
