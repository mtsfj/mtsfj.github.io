"""What the scripts of this folder share: where they work, the parts of the street, a small .glb writer for what is not a
building (the ground, the trees, the halo)."""
import io
import json
import os
import struct
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.dirname(HERE)
REPO = os.path.dirname(os.path.dirname(TOOLS))
WORK = os.path.abspath(os.environ.get('STREET_WORK', os.path.join(os.path.expanduser('~'), 'street_work')))
PAGE = os.path.join(TOOLS, 'proofs', 'viewer_demo')
F, CX, CY, EYE, W, H = 959.5, 700, 615, 1.41, 1456, 816

# part: (branch, commit, its module). Each branch keeps its own kit.py beside its modules: a part is built with that one.
PARTS = {
    'arcade': ('world-arcade', '357d7d1', 'arcade'),
    'tower': ('world-tower', 'cb30d51', 'tower_right'),
    'ichiraku': ('world-ichiraku', '0a6b06b', 'ichiraku'),
    'pole': ('world-pole', 'fcf776a', 'pole'),
    'building_b': ('world-pole', 'fcf776a', 'building_b'),
    'bicycle': ('world-pole', 'fcf776a', 'bicycle'),
    'dojo': ('world-dojo', 'ea7c89b', 'dojo'),
    'vending': ('world-dojo', 'ea7c89b', 'vending'),
    'oden': ('world-oden', '966f591', 'oden'),
    'end_houses': ('world-endhouses', 'e3141f9', 'end_houses'),
    'dagashiya': ('world-dagashiya', 'c60b6da', 'dagashiya'),
    'kirua_house': ('world-redhouse', '3c1a480', 'kirua_house'),
    'center': ('world-corner', 'a7df643', 'center'),
    'char_obaachan': ('world-people', 'f6489a9', 'char_obaachan'),
    'char_cat': ('world-people', 'f6489a9', 'char_cat'),
    'char_coder': ('world-people', 'f6489a9', 'char_coder'),
}
OTHERS = {'far': ('world-far', 'a43d524'), 'trees': ('world-trees', '0d8742c')}

# what goes into one .glb: (its parts, the picture's side, triangles at most, samples)
BAKES = {
    'arcade': (('arcade',), 1536, 90000, 9),
    'ichiraku': (('ichiraku',), 1536, 110000, 9),
    'tower': (('tower',), 1536, 90000, 9),
    'building_b': (('building_b',), 1280, 90000, 9),
    'pole': (('pole', 'bicycle'), 1024, 60000, 9),
    'dojo': (('dojo',), 1536, 80000, 9),
    'vending': (('vending',), 1024, 70000, 9),
    'dagashiya': (('dagashiya',), 1536, 75000, 9),
    'char_obaachan': (('char_obaachan',), 768, 40000, 12),
    'kirua_house': (('kirua_house',), 1536, 60000, 9),
    'oden': (('oden',), 1536, 90000, 9),
    'end_houses': (('end_houses', 'char_cat', 'char_coder'), 1024, 28000, 9),
    'center': (('center',), 1280, 80000, 9),
}


def work(*names):
    p = os.path.join(WORK, *names)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    return p


def source(commit):
    """the folder where fetch.sh laid a commit's tools/world"""
    return work('src', commit, 'tools', 'world')


def args():
    return sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []


def frame(cam, render, box, k):
    """the painting's camera on a part of its picture (u0, v0, u1, v1, in the painting's px, beyond its edges if wanted), k times larger"""
    u0, v0, u1, v1 = box
    w, h = u1 - u0, v1 - v0
    c = cam.data
    c.sensor_fit, c.lens = 'HORIZONTAL', F * 36 / w
    c.shift_x, c.shift_y = ((u0 + u1) / 2 - CX) / w, (CY - (v0 + v1) / 2) / w
    render.resolution_x, render.resolution_y, render.resolution_percentage = w, h, int(100 * k)


def at(u, v, d):
    """a pixel of the painting, d metres ahead, in the page's axes"""
    return (u - CX) / F * d, EYE + (CY - v) / F * d, -d


def webp(a, **how):
    """a picture (h, w, 3 or 4) as a WebP. Blender's own Python has no Pillow: the system's python3 does it then"""
    try:
        from PIL import Image
    except ImportError:
        import subprocess
        h, w, n = a.shape
        code = ("import io,sys,json;from PIL import Image;h,w,n,how=json.loads(sys.argv[1]);f=io.BytesIO();"
                "Image.frombytes('RGBA' if n==4 else 'RGB',(w,h),sys.stdin.buffer.read()).save(f,'WEBP',method=6,**how);sys.stdout.buffer.write(f.getvalue())")
        clean = {k: v for k, v in os.environ.items() if not k.startswith('PYTHON')}
        return subprocess.run(['python3', '-c', code, json.dumps([h, w, n, how])], input=a.tobytes(), stdout=subprocess.PIPE, check=True, env=clean).stdout
    f = io.BytesIO()
    Image.fromarray(a).save(f, 'WEBP', method=6, **how)
    return f.getvalue()


def write_glb(path, pieces, blend=True):
    """pieces: (name, material's name, places (n, 3), picture coordinates (n, 2), indices, a WebP); unlit"""
    import numpy as np
    blob, views, acc, mesh, nodes, mats, im, tex = bytearray(), [], [], [], [], [], [], []

    def view(b, target=None):
        blob.extend(b'\0' * (-len(blob) % 4))
        views.append(dict(buffer=0, byteOffset=len(blob), byteLength=len(b), **({'target': target} if target else {})))
        blob.extend(b)
        return len(views) - 1
    for i, (name, mat, P, T, I, pic) in enumerate(pieces):
        P, T = np.asarray(P, float), np.asarray(T, float)
        mid = P.mean(0)
        mid[2] = np.median(P[:, 2])                                        # (its depth, by which the page sorts what is seen through)
        q, u = (P - mid).astype(np.float32), (np.clip(T, 0, 1) * 65535).round().astype(np.uint16)
        ix = np.asarray(I, np.uint16 if len(P) < 65536 else np.uint32)
        n = len(acc)
        acc += [dict(bufferView=view(q.tobytes(), 34962), componentType=5126, count=len(q), type='VEC3', min=q.min(0).tolist(), max=q.max(0).tolist()),
                dict(bufferView=view(u.tobytes(), 34962), componentType=5123, normalized=True, count=len(u), type='VEC2'),
                dict(bufferView=view(ix.tobytes(), 34963), componentType=5123 if ix.dtype == np.uint16 else 5125, count=len(ix), type='SCALAR')]
        im.append(dict(mimeType='image/webp', bufferView=view(pic)))
        tex.append(dict(sampler=0, extensions=dict(EXT_texture_webp=dict(source=i))))
        mats.append(dict(name=mat, doubleSided=True, **({'alphaMode': 'BLEND'} if blend else {}), extensions={'KHR_materials_unlit': {}},
                         pbrMetallicRoughness=dict(metallicFactor=0, roughnessFactor=1, baseColorTexture=dict(index=i))))
        mesh.append(dict(name=name, primitives=[dict(attributes=dict(POSITION=n, TEXCOORD_0=n + 1), indices=n + 2, material=i)]))
        nodes.append(dict(name=name, mesh=i, translation=[float(x) for x in mid]))
    blob.extend(b'\0' * (-len(blob) % 4))
    used = ['KHR_materials_unlit', 'EXT_texture_webp']
    g = dict(asset=dict(version='2.0'), extensionsUsed=used, extensionsRequired=used[1:], scene=0, scenes=[dict(nodes=list(range(len(nodes))))], nodes=nodes,
             meshes=mesh, materials=mats, textures=tex, images=im, samplers=[dict(magFilter=9729, minFilter=9987, wrapS=33071, wrapT=33071)],
             accessors=acc, bufferViews=views, buffers=[dict(byteLength=len(blob))])
    j = json.dumps(g, separators=(',', ':')).encode()
    j += b' ' * (-len(j) % 4)
    with open(path, 'wb') as f:
        f.write(struct.pack('<III', 0x46546C67, 2, 28 + len(j) + len(blob)) + struct.pack('<II', len(j), 0x4E4F534A) + j + struct.pack('<II', len(blob), 0x4E4942) + bytes(blob))
    print(os.path.basename(path), os.path.getsize(path), 'bytes', sum(len(p[4]) for p in pieces) // 3, 'triangles')
