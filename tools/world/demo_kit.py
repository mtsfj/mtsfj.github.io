"""The kit's proof corner: a small shop corner built only from tools/world/kit.py.

    blender -b --factory-startup --python tools/world/demo_kit.py -- [--preview] [--only front,close] [--out DIR]
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy  # noqa: E402
import kit  # noqa: E402

BOX = (1090, 280, 1300, 770)


def build():
    """a noodle shop's corner on the right-hand front, about where Ichiraku stands"""
    c = bpy.data.collections.new('demo')
    bpy.context.scene.collection.children.link(c)
    X, Y, Z = kit.XR, 9.0, kit.WALK
    w, h = 3.6, 3.35
    F = '-X'
    # in the wall's frame, u to the right as one faces it, d out of it (towards the road)
    P = lambda u, z, d=0.0: (X - d, Y - u, Z + z)
    k = dict(coll=c, face=F)
    dark = kit.painted_wood('#3a2c34', under='#6a4c3a', flakes=.12, wear=.45)
    door = (-.10, 0, 1.40, 2.30)
    win = (-1.45, .95, -.45, 2.05)
    kit.boards_wall(w, h, mat=dark, board=.15, battens=True, openings=[door, win], at=P(0, 0), **k)
    kit.boards_wall(2.2, h, mat=dark, board=.15, battens=True, at=(X + 1.1, Y - w / 2 + .0, Z), face='-Y', coll=c, seed=3)
    kit.boards_wall(2.2, h, mat=dark, board=.15, battens=True, at=(X + 1.1, Y + w / 2, Z), face='+Y', coll=c, seed=4)
    kit.boards_wall(w, h, mat=dark, board=.15, at=(X + 2.2, Y, Z), face='+X', coll=c, seed=5, openings=[(-.45, 0, .45, 2.05)])
    kit.wooden_door(.9, 2.05, style='boards', at=(X + 2.2, Y, Z), face='+X', coll=c)
    kit.shoji_door(1.5, 2.30, 2, 3, 5, at=P(.65, 0, 0), paper='#f0a850', **k)
    kit.window(1.0, 1.10, 2, 2, frame='#4a3026', lit='#f2b060', curtain='#a8442c', at=P(-.95, .95), **k)
    kit.noren(1.5, .72, 4, colour='#8a1420', text_='一楽麺処', at=P(.65, 2.36, .11), **k)
    kit.sign_box(2.9, .58, .13, neon_='一楽ラーメン', neon_h=.36, neon_len=2.05, neon_at=(.22, 0), at=P(0, 2.95, .02), name='sign', **k)
    kit.wall_lamp(at=P(-.27, 2.18), **k)
    kit.wall_lamp(at=P(1.60, 2.18), **k)
    kit.kawara_roof(w + .7, 1.52, 26, at=(X - .42, Y, Z + h + .02), face=F, coll=c, both=True, gable=dark, overhang=.40)
    kit.gutter(w + .7, h - .1, -1, setback=.47, at=(X - .43, Y, Z + h + .01), face=F, coll=c)
    kit.paper_lantern(.44, .155, '#ff4a30', 'ラーメン', at=P(-1.66, 2.55, .30), text_h=.085, **k)
    # the side turned to the eye
    s = dict(coll=c, face='-Y')
    y0 = Y - w / 2
    kit.ac_unit(at=(X + 1.45, y0 - .01, Z + 1.75), **s)
    kit.electric_meter(at=(X + .55, y0 - .02, Z + 1.75), **s)
    kit.vent(at=(X + .55, y0 - .02, Z + 2.85), **s)
    kit.pipes([[(0, -.05, .0), (0, -.05, 2.4), (.5, -.05, 2.4), (.5, -.05, 3.2)]], at=(X + .95, y0, Z), **s)
    kit.crate(at=(X + .45, y0 - .32, Z), seed=1, **s)
    kit.crate(at=(X + .47, y0 - .30, Z + .275), seed=2, **s)
    kit.crate(kind='plastic', at=(X + 1.05, y0 - .30, Z), **s)
    for i in range(3):
        kit.bottle(kind=('sake', 'jug', 'sake')[i], colour=('#2e5a34', '#5a3018', '#2a3a5a')[i], at=(X + .36 + .10 * i, y0 - .32 + .05 * (i % 2), Z + .55), seed=i, **s)
    kit.carton(at=(X + 1.6, y0 - .28, Z), label='麺', **s)
    # by the front
    kit.potted_plant(.72, at=P(-1.55, 0, .30), flowers='#d05a6a', coll=c)
    kit.potted_plant(.62, .11, kind='bonsai', pot='#3a4a5a', at=P(-.38, 0, .22), coll=c, seed=2)
    kit.stool(at=P(-1.02, 0, .36), coll=c)
    kit.bowl(food='ramen', chopsticks=True, at=P(-1.02, .46, .36), coll=c)
    kit.jar(at=P(-.66, 1.0, .06), content=['#d04a3a', '#e0a030', '#6a9a4a'], h=.16, r=.045, coll=c)
    kit.paving(14, 5, at=(kit.KERB, 9, 0), face='-X')
    kit.road(40, 120, at=(-17.2, 50, 0))
    return c


def catalogue(out, which, preview=True):
    """every generator, in rows, on a plain ground: catalogue_small.png and catalogue_wall.png"""
    k = kit
    if which == 'small':
        k.plain_wall(5.2, 1.6, at=(0, 1.1, 0))
        k.road(20, 20, wet=0)
        x = lambda i, j: (-1.9 + i * .55, -.0 - j * .55 + .5, 0)
        k.potted_plant(.65, at=x(0, 0), flowers='#d05a6a')
        k.potted_plant(.7, .12, kind='bonsai', at=x(1, 0))
        k.potted_plant(.8, .12, kind='tall', at=x(2, 0), pot='#3a5a6a')
        k.crate(at=x(3, 0), label='酒')
        k.crate(kind='plastic', at=x(4, 0))
        k.carton(at=x(5, 0), label='麺')
        k.carton(open_=True, at=x(6, 0))
        k.stool(at=x(0, 1))
        k.stool(.62, kind='bar', at=x(1, 1))
        k.bowl(food='ramen', chopsticks=True, at=x(2, 1))
        for i, q in enumerate(('sake', 'ramune', 'jug')):
            k.bottle(kind=q, colour=('#2e5a34', '#5a9ab0', '#5a3018')[i], at=(x(3, 1)[0] - .12 + .12 * i, x(3, 1)[1], 0))
        k.jar(at=x(4, 1), content=['#d04a3a', '#e0a030', '#6a9a4a'])
        k.jar(kind='clay', at=(x(4, 1)[0] + .22, x(4, 1)[1], 0))
        k.paper_lantern(text_='祭', at=(x(5, 1)[0], x(5, 1)[1], .75))
        k.paper_lantern(.3, .17, '#f0c890', shape='round', at=(x(6, 1)[0], x(6, 1)[1], .75))
        eye, tgt, lens = (.2, -4.6, 1.7), (-.2, .2, .30), 48
    else:
        k.plain_wall(9.4, 3.2, mat=k.plaster('#6a6670'), panel=(1.2, .8), at=(0, 0, 0),
                     openings=[(-4.55, 0, -3.65, 2.05), (-3.45, 0, -2.55, 2.05), (-2.35, 0, -1.45, 2.05), (-1.2, .9, -.2, 1.8)])
        k.road(30, 30)
        y = -.0
        k.wooden_door(style='panel', at=(-4.1, y, 0))
        k.wooden_door(style='half', at=(-3.0, y, 0), mat='#2a4a4a')
        k.wooden_door(style='slit', at=(-1.9, y, 0), mat=k.painted_metal('#20262c'))
        k.window(1.0, .9, hood=True, at=(-.7, y, .9), curtain='#c8b090')
        k.balcony(1.5, .6, at=(-.6, y, 2.2))
        k.corrugated_sheet(1.6, 1.9, at=(1.0, y, 0))
        k.awning(1.6, stripes='#d8d0c0', at=(1.0, y, 2.7))
        k.vent(at=(2.1, y, 2.7)), k.vent(kind='hood', w=.18, at=(2.5, y, 2.7))
        k.electric_meter(at=(2.3, y, 1.6))
        k.ac_unit(at=(3.4, y, 1.4))
        k.wall_lamp(at=(-3.55, y, 2.4)), k.wall_lamp('cone', at=(-2.45, y, 2.4))
        k.sign_box(.55, 1.1, .12, face_mat=k.emissive('#e8402c', .8), text_='おでん', text_h=.26, vertical=True, brackets='side', at=(3.9, -.6, 2.4), face='-Y')
        k.sign_box(1.5, .42, .10, text_='だがし', text_h=.26, bulbs=.12, top_lamps=2, face_mat=k.painted_wood('#c8a888'), text_mat='#6a2018', at=(-3.2, -.02, 2.85))
        k.pipes([[(4.5, -.05, 0), (4.5, -.05, 1.1), (4.2, -.05, 1.1), (4.2, -.05, 3.2)]])
        eye, tgt, lens = (-.6, -10.2, 1.7), (0, 0, 1.6), 38
    kit.shot(os.path.join(out, 'catalogue_%s.png' % which), kit.view_camera(eye, tgt, lens), (1600, 800), .5 if preview else 1, preview=preview)


if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    val = lambda f, d=None: a[a.index(f) + 1] if f in a else d
    kit.new_scene()
    kit.painting_camera()
    kit.evening_light()
    out = val('--out', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'proofs', 'kit'))
    if '--catalogue' in a:
        catalogue(out, val('--catalogue'), '--preview' in a)
        sys.exit()
    part = build()
    only = val('--only')
    kit.render_proofs(part, out, BOX, preview='--preview' in a,
                      only=only.split(',') if only else None)
