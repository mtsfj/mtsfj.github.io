"""The kit's proof corner: a small shop corner built only from tools/world/kit.py.

    blender -b --factory-startup --python tools/world/demo_kit.py -- [--preview] [--only front,close] [--out DIR]
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy  # noqa: E402
import kit  # noqa: E402

BOX = (1090, 180, 1400, 780)


def build():
    """a noodle shop on the right-hand front, about where Ichiraku stands: its painted colours, its own drawing"""
    c = bpy.data.collections.new('demo')
    bpy.context.scene.collection.children.link(c)
    X, Y, Z = kit.XR, 9.0, kit.WALK
    w, d, h1, h2 = 3.6, 4.0, 2.95, 2.35
    # in the front's frame: u to the right as one faces it, z up, out: towards the road
    P = lambda u, z, out=0.0: (X - out, Y - u, Z + z)
    f, s, b = dict(coll=c, face='-X'), dict(coll=c, face='-Y'), dict(coll=c, face='+X')
    boards = kit.painted_wood((1125, 520, 1148, 690), under='#6a4a38', flakes=.10, wear=.4)
    navy = kit.painted_wood((1290, 480, 1320, 700), under='#4a4a58', flakes=.15, wear=.4)
    trim = kit.varnished_wood('#4e2c1e')
    y0, xb = Y - w / 2, X + d

    # ---- the ground floor
    door = (-.20, 0, 1.45, 2.62)
    win = (-1.50, .92, -.52, 2.02)
    kit.boards_wall(w, h1, mat=boards, board=.15, battens=True, openings=[door, win], at=P(0, 0), **f)
    kit.boards_wall(d - .1, h1 + h2, mat=navy, direction='H', board=.135, openings=[(-.9, 3.6, -.1, 4.3)], at=(X + d / 2, y0, Z), seed=3, **s)
    kit.boards_wall(d - .1, h1 + h2, mat=navy, direction='H', board=.135, openings=[(.05, 1.35, .95, 2.15)], at=(X + d / 2, Y + w / 2, Z), seed=4, face='+Y', coll=c)
    bd, bw = (-1.20, 0, -.30, 2.05), (.45, 1.15, 1.25, 1.90)
    kit.boards_wall(w, h1 + h2, mat=navy, direction='H', board=.135, openings=[bd, bw, (-.55, h1 + .55, .55, h1 + 1.6)], at=(xb, Y, Z), seed=5, **b)
    for u0, u1 in ((-1.82, -.22), (1.47, 1.82)):                             # a stone plinth
        kit.plain_wall(u1 - u0, .28, mat=kit.stone('#4e4a56'), thick=.05, at=P((u0 + u1) / 2, 0, .045), **f)
    # the entrance, set back; the room behind
    rec = .22
    for u, fc in ((door[0], '-Y'), (door[2], '+Y')):
        kit.boards_wall(rec, 2.62, mat=trim, board=.12, corners=False, thick=.05, at=(X + rec / 2 + .02, Y - u, Z), face=fc, coll=c)
    kit.shoji_door(1.65, 2.10, 2, 3, 5, wood=trim, paper='#f0a850', open_=-.96, at=P(.625, 0, -rec), **f)
    kit.lattice(1.65, .46, frame=trim, back='#f0b468', at=P(.625, 2.14, -rec), **f)
    kit.step(1.60, .36, .13, at=P(.625, 0, .02), **f)
    kit.room(3.24, 1.85, 2.75, 'ramen', at=P(0, .02, -rec - .12), **f)
    kit.window(.98, 1.10, 2, 2, frame=trim, at=P(-1.01, .92), **f)
    kit.noren(1.56, .74, 4, colour=(1160, 530, 1175, 580), text_='一楽麺処', at=P(.625, 2.52, .06), **f)
    # the pent roof, its sign, its lamps
    kit.kawara_roof(w + .5, .78, 25, ridge=False, at=P(0, h1 + .10, .74), seed=8, **f)
    kit.gutter(w + .5, h1 - .05, -1, setback=.72, pipe_in=.34, at=P(0, h1 + .09, .75), **f)
    kit.wall_lamp(at=P(-.36, 2.28), **f)
    kit.wall_lamp(at=P(1.62, 2.28), **f)
    kit.paper_lantern(.46, .16, '#ff4a30', 'ラーメン', at=P(-1.52, 2.80, .42), text_h=.09, **f)
    kit.paper_lantern(.46, .16, '#ff4a30', 'ラーメン', at=P(1.98, 2.86, .50), text_h=.09, seed=2, **f)

    # ---- upstairs: a lit room, its balcony, the neon
    up = (-1.35, .45, .15, 1.95)
    kit.boards_wall(w, h2, mat=boards, board=.15, openings=[up], at=P(0, h1), seed=7, **f)
    kit.room(2.05, 1.75, 2.1, 'living', at=P(-.6, h1 + .1, -.14), **f)
    kit.window(1.5, 1.5, 3, 1, frame=trim, curtain='#b8905c', at=P(-.6, h1 + .45), **f)
    kit.balcony(1.75, .46, .72, slab_h=.08, at=P(-.6, h1 + .43), **f)
    kit.sign_box(.62, 1.70, .15, neon_='ラーメン', neon_h=.34, neon_len=1.42, vertical=True, brackets='side', at=(X - .62, Y - w / 2 + .20, Z + h1 + 1.20), face='-Y', coll=c, name='sign')
    kit.kawara_roof(w + .8, d / 2 + .40, 27, at=P(0, h1 + h2 + .02, .40), both=True, gable=navy, overhang=.40, **f)
    kit.gutter(w + .8, h1 + h2 - .1, -1, setback=.45, downpipe=False, at=P(0, h1 + h2 + .01, .41), **f)

    # ---- the side turned to the eye
    kit.ac_unit(at=(X + 1.75, y0 - .03, Z + 2.05), **s)
    kit.electric_meter(at=(X + .62, y0 - .03, Z + 1.75), **s)
    kit.vent(at=(X + .62, y0 - .03, Z + 3.35), **s)
    kit.window(.8, .7, 2, 1, frame=trim, curtain='#5a4a5a', glass_mat=kit.glass(kind='frosted'), at=(X + d / 2 - .5, y0 - .025, Z + 3.6), hood=True, **s)     # (no lamp on there)
    kit.pipes([[(0, -.05, .0), (0, -.05, 2.9), (.35, -.05, 2.9), (.35, -.05, 5.1)], [(.09, -.05, .0), (.09, -.05, 1.1), (1.2, -.05, 1.1), (1.2, -.05, 1.95)]], at=(X + 1.0, y0, Z), **s)
    kit.crate(at=(X + .45, y0 - .32, Z), seed=1, **s)
    kit.crate(at=(X + .48, y0 - .30, Z + .275), seed=2, coll=c, face=6)
    kit.crate(kind='plastic', at=(X + 1.05, y0 - .30, Z), coll=c, face=-4)
    for i in range(3):
        kit.bottle(kind=('sake', 'jug', 'sake')[i], colour=('#2e5a34', '#5a3018', '#2a3a5a')[i], at=(X + .36 + .11 * i, y0 - .32 + .05 * (i % 2), Z + .55), seed=i, **s)
    kit.carton(at=(X + 1.65, y0 - .28, Z), label='麺', coll=c, face=9)

    # ---- the far side
    n = dict(coll=c, face='+Y')
    kit.window(.9, .8, 2, 1, frame=trim, curtain='#6a5a4a', glass_mat=kit.glass(kind='frosted'), at=(X + d / 2 - .5, Y + w / 2 + .025, Z + 1.35), **n)
    kit.pipes([[(0, -.05, 0), (0, -.05, 3.1), (-.6, -.05, 3.1), (-.6, -.05, 5.1)]], r=.035, at=(X + 2.3, Y + w / 2, Z), **n)
    kit.awning(1.2, .4, .16, '#3a4a5a', at=(X + d / 2 - .5, Y + w / 2 + .03, Z + 2.45), valance=.08, **n)
    kit.crate(at=(X + 2.4, Y + w / 2 + .32, Z), seed=6, **n)
    kit.potted_plant(.7, .13, at=(X + .30, Y + w / 2 + .30, Z), seed=5, coll=c)

    # ---- the back: the kitchen's door
    B = lambda u, z, out=0.0: (xb + out, Y + u, Z + z)
    kit.wooden_door(.9, 2.05, style='half', mat='#3a5a58', at=B(-.75, 0), **b)
    # one kitchen behind this door and this window, a bedroom over it: real rooms, back to back with the front ones
    kit.lit_room(3.2, 2.6, 1.62, 'kitchen', '#f0b060', seed=4, at=B(0, .02, -.13), **b)
    kit.window(.8, .75, 2, 1, frame=trim, at=B(.85, 1.15), **b)
    kit.window(1.1, 1.05, 2, 1, frame=trim, lit='#e8a860', room=1.6, room_kind='bedroom', room_w=2.9, curtain='#8a5a4a', at=B(0, h1 + .55), seed=2, **b)
    kit.wall_lamp('cone', at=B(-.75, 2.40), **b)
    kit.step(1.1, .34, .14, at=B(-.75, 0, .01), **b)
    kit.awning(1.2, .5, .18, '#5a3a44', at=B(.85, 2.25), valance=.10, **b)
    kit.pipes([[(0, -.13, 1.0), (0, -.13, 5.0)]], r=.065, elbow=.14, clips=.8, mat=kit.galvanised(), at=B(1.55, 0), **b)
    kit.vent(.26, .26, 'hood', at=B(-1.52, 2.4), **b)
    kit.ac_unit(.72, .5, .28, stand='feet', at=B(.85, 0, .06), **b)
    kit.crate(kind='plastic', mat='#8a3a34', at=B(.10, 0, .30), **b)
    kit.crate(kind='plastic', at=B(.12, .28, .30), coll=c, face=96)
    kit.potted_plant(.5, .10, kind='tall', at=B(-1.5, 0, .25), seed=9, coll=c)

    # ---- before the front
    kit.potted_plant(.78, .15, at=P(-1.62, 0, .34), flowers='#d05a6a', coll=c)
    kit.potted_plant(.66, .12, kind='bonsai', pot='#3a4a5a', at=P(-.44, 0, .26), coll=c, seed=2)
    kit.stool(at=P(-1.02, 0, .40), coll=c)
    kit.bowl(food='ramen', chopsticks=True, at=P(-1.02, .46, .40), coll=c)
    kit.menu_board(at=P(-.02, 0, .95), coll=c, face=-72)
    pole = kit.utility_pole(6.6, .15, lamp=1.1, at=(kit.KERB + .55, Y + 2.75, Z), face='-X', coll=c)
    for q, z in ((.7, 6.25), (.4, 6.25), (-.4, 5.63)):
        kit.cable((kit.KERB + .55 - .15, Y + 2.75 - q, Z + z + .15), (X + .1, Y + 1.2 - q * .2, Z + 5.0), .16, coll=c)
    # the ground, cut like a cake (not of the part)
    kit.paving(7.4, 6.8, at=(kit.KERB, 8.7, 0), face='-X')
    kit.road(3.4, 7.4, at=(1.1, 8.7, .0))
    kit.marking(.12, 7.3, at=(2.35, 8.7, 0))
    kit.marking(text_='止', height=2.0, length=1.7, at=(1.0, 9.2, 0))
    g = kit.Build('ground')
    earth = kit.concrete('#3a3034', splash=0)
    g.box(-.6, 9.6, 5.0, 12.4, -.06, -.004, kit.asphalt(wet=0), .01)
    g.box(-.6, 9.6, 5.0, 12.4, -.42, -.065, earth, .03)
    g.box(-.75, 9.75, 4.85, 12.55, -.62, -.42, kit.varnished_wood('#2a1a16', splash=0), .03)
    g.done()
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
        for i, q in enumerate(('sake', 'ramune', 'jug', 'beer', 'wine')):
            k.bottle(kind=q, colour=('#2e5a34', '#5a9ab0', '#c8d0c0', '#5a3018', '#1e3a24')[i], at=(x(3, 1)[0] - .18 + .10 * i, x(3, 1)[1], 0), seed=i)
        X, y = -1.95, -.62
        for i, f in enumerate((lambda q: k.cup(at=q), lambda q: k.cup('beer', at=q), lambda q: k.cup('tea', at=q), lambda q: k.sake_set(at=q), lambda q: k.can(at=q), lambda q: k.can(colour='#2a6ab0', at=q, seed=2),
                               lambda q: k.plate(at=q), lambda q: k.plate(food='skewers', at=q), lambda q: k.plate(food='onigiri', at=q), lambda q: k.plate(food='fish', at=q), lambda q: k.teapot(at=q),
                               lambda q: k.snack_bag(at=q), lambda q: k.soy(at=q), lambda q: k.books(at=q))):
            f((X + i * .30, y, 0))
        k.framed_print(at=(-1.6, 1.09, 1.0), kind='fuji'), k.framed_print(at=(-1.0, 1.09, 1.0), kind='wave'), k.framed_print(at=(-.4, 1.09, 1.0), kind='cat')
        k.stock(1.5, .95, at=(.95, 1.10, .62), seed=4)
        k.pendant(.45, at=(-1.3, .1, 1.75))
        b = k.Build('fill')
        b.light((0, -1.6, 1.9), 60, (1, .78, .55), .3)
        b.box(0, .01, 0, .01, -.02, -.01, k.rubber())
        b.done()
        k.jar(at=x(4, 1), content=['#d04a3a', '#e0a030', '#6a9a4a'])
        k.jar(kind='clay', at=(x(4, 1)[0] + .22, x(4, 1)[1], 0))
        k.paper_lantern(text_='祭', at=(x(5, 1)[0], x(5, 1)[1], .75))
        k.paper_lantern(.3, .17, '#f0c890', shape='round', at=(x(6, 1)[0], x(6, 1)[1], .75))
        eye, tgt, lens = (.1, -4.6, 1.75), (.05, .2, .50), 42
    else:
        k.plain_wall(9.4, 3.2, mat=k.plaster('#6a6670'), panel=(1.2, .8), at=(0, 0, 0),
                     openings=[(-4.55, 0, -3.65, 2.05), (-3.45, 0, -2.55, 2.05), (-2.35, 0, -1.45, 2.05), (-1.2, .9, -.2, 1.8)])
        k.road(30, 30)
        y = -.0
        k.wooden_door(style='panel', at=(-4.1, y, 0))
        k.wooden_door(style='half', at=(-3.0, y, 0), mat='#2a4a4a', lit='#f0b868')
        k.wooden_door(style='slit', at=(-1.9, y, 0), mat=k.painted_metal('#20262c'))
        k.window(1.0, .9, hood=True, at=(-.7, y, .9), curtain='#c8b090')
        k.balcony(1.5, .6, at=(-.6, y, 2.2))
        k.shutter(1.5, 1.9, at=(1.0, y, 0), down=.8)
        k.awning(1.6, stripes='#d8d0c0', at=(1.0, y, 2.7))
        k.vent(at=(2.1, y, 2.7)), k.vent(kind='hood', w=.18, at=(2.5, y, 2.7))
        k.electric_meter(at=(2.3, y, 1.6))
        k.ac_unit(at=(3.4, y, 1.4))
        k.wall_lamp(at=(-3.55, y, 2.4)), k.wall_lamp('cone', at=(-2.45, y, 2.4))
        k.sign_box(.55, 1.1, .12, face_mat=k.lightbox('#f0503a'), text_mat='#1c0c0c', text_='おでん', text_h=.26, vertical=True, brackets='side', at=(3.9, -.6, 2.4), face='-Y')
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
    kit.render_proofs(part, out, BOX, openings=[(1160, 520, 1230, 745)], preview='--preview' in a,
                      only=only.split(',') if only else None)
