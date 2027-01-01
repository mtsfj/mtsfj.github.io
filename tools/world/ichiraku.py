"""Ichiraku (一楽ラーメン), the ramen shop on the street's right side: the whole building in 3D, made with the street's
kit (tools/world/kit.py, copied as it is from claude/world-kit).

    blender -b --factory-startup -P tools/world/ichiraku.py -- [--out DIR] [--preview] [--only front,close,back,views,interior]
        builds it with the painting's camera and the evening, writes assets/world_parts/ichiraku.glb; the proofs in DIR
        (default tools/world/proofs/ichiraku): front.png, compare.png, close.png, back.png, views.png (8 angles, one from
        above), interior.png (the door's glass x4, the painting's beside the render's); --preview: fast and grainy

WHERE IT STANDS (metres; X right of the eye's line, D ahead, H up; road 0, walk 0.15):
- its plan, two rectangles stepped back: the front on X = 4.62 from D 7.83 (column 1266, the arcade begins) to 10.68
  (column 1115, C begins); 0.70 m deep (to X 5.32) from D 7.83 to 9.00, 1.48 m deep (to X 6.10) from 9.00 to 10.68 (C's
  party wall). It goes no further back because the painting sees the arcade's cabinets through the arcade's door,
  behind Ichiraku, along the line X = 0.68 D: nothing of Ichiraku stands beyond it.
- its height: the floor 0.20, the ceiling 2.75, the roof's slab to 4.20, its parapet and coping to 4.40. THE TALL BUILDING
  (claude/world-tower) STANDS ON IT: it is free above H 4.20 inside the parapet, above 4.40 everywhere.
- the characters (made elsewhere, not here): the counter runs across the shop, its front at D 9.90, its top at H 1.15
  (the painting's row 640), from X 4.85 to 6.55; the customer's stool (the straw hat, seen from behind, centred on
  column 1196) at X 4.97, D 9.55, its seat at H 0.72; the cook's place behind the counter at X 5.20, D 10.25, on the
  floor at H 0.20.

WHAT IT IS: the front as painted (vertical cedar boards with their grain, nails and dirt, corner boards; the door bay:
posts, head beam, the sliding door with its glass, its pale mullion, its ribbed lower panel, pulls, tracks, sill; the
granite step; the lit lattice transom; the noren on its rod, three folded panels, 一 and 楽; the sign: a lacquered box,
its frame and brackets, the bowl emblem, 一楽ラーメン in neon tubes; the two gooseneck lamps); the sides and the back in
the same boards (the back: the kitchen's service door under an awning, its step, a barred frosted window, the
extractor's hood, the gas meter and bottles, the electric meter and conduit, the outdoor unit on brackets, downpipes,
crates, a bin, a plant); the flat roof (membrane, parapets, metal coping, vents); and the interior that the painting
shows through the door, object by object: the far wall face on with its shelves and jars, two rows of hanging round
pans, the globe lamp low over the counter, the counter with its panelled front and its top, the stacked white bowls
and a tray; the rest of the room as a ramen bar would be (stools, the range with its stock pots and hood, ladles, menu
strips, the beamed ceiling).
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy  # noqa: E402
import numpy as np  # noqa: E402
import kit  # noqa: E402
from kit import XR, WALK  # noqa: E402

F, CX, CY, EYE = 959.5, 700.0, 615.0, 1.41
dcol = lambda col, x=XR: F * x / (col - CX)            # the depth at which a column meets the plane X = x
D_NEAR, D_FAR = dcol(1266), dcol(1115)                  # 7.83, 10.68
SLANT = 0.68                                            # the arcade door's sight line: nothing of Ichiraku beyond X = 0.68 D
X_A, D_S, X_B = 5.32, 9.0, 6.10                         # its stepped back: X 5.32 to D 9.0, then X 6.10 to its far side
PLAN = [(XR, D_NEAR), (XR, D_FAR), (X_B, D_FAR), (X_B, D_S), (X_A, D_S), (X_A, D_NEAR)]   # (clockwise)
YC = (D_NEAR + D_FAR) / 2
W_FRONT = D_FAR - D_NEAR
FLOOR, CEIL, ROOF, PARAPET = 0.20, 2.75, 4.20, 4.40
TOP = ROOF - WALK                                       # the walls' height over the walk
BAY = (dcol(1235), dcol(1153))                          # the door bay: 8.29 .. 9.79
BAY_TOP, LAT_TOP = 2.66, 3.02                           # the door's head / the lattice's top
XD = XR + 0.04                                          # the door's plane, 4 cm in
COUNTER = dict(front=9.90, top=1.15, x=(4.85, 5.95))
STOOL = (4.97, 9.55, 0.72)
COOK = (5.20, 10.25, FLOOR)


def H(col, row, x=XR):
    """the height a pixel shows on the plane X = x"""
    return EYE - (row - CY) * dcol(col, x) / F


def u(d):
    """the front's own x (to the right as one faces it) from a depth"""
    return YC - d


def faint_glass():
    """a door's thin glass seen at a grazing angle: its reflection kept faint (the painting sees the room through it)"""
    m = bpy.data.materials.get('ichiraku_faint_glass')
    if m is None:
        m = bpy.data.materials.new('ichiraku_faint_glass')
        m.use_nodes = True
        b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
        b.inputs['Base Color'].default_value = (.95, .93, .9, 1)
        b.inputs['Roughness'].default_value = .02
        b.inputs['Transmission Weight'].default_value = 1.0
        b.inputs['IOR'].default_value = 1.04
        m['kit_glass'] = 'clear'
        m.diffuse_color = (.9, .9, .9, .2)
    return m


def plan_slab(b, poly, z0, z1, mat):
    """a horizontal slab on a plan outline [(X, D), ...]"""
    b.prism(poly, z1 - z0, mat, m=kit.xform((0, 0, z0), rx=-90))


def build():
    c = bpy.data.collections.new('ichiraku')
    bpy.context.scene.collection.children.link(c)
    f = dict(coll=c, face='-X')
    P = lambda uu, z, out=0.0: (XR - out, YC - uu, WALK + z)              # on the front: u, z over the walk, out to the road

    cedar = kit.aged_boards('#20223a', grime=.9, streaks=.8, splash=.9, wear=.8, tone=.9, vary=.7)
    cedar_lit = kit.varnished_wood((1226, 600, 1234, 720))
    dark_wood = kit.varnished_wood('#2a1810')
    iron = kit.painted_metal('#1e2024')
    galv = kit.galvanised()
    conc = kit.concrete('#2c2a30')

    # ================================================================================================ the walls
    # the front: cedar boards, the door bay cut out (the lattice and the door go in it)
    bay = (u(BAY[1]), 0, u(BAY[0]), LAT_TOP - WALK)
    # (thin, 6 cm, so that through the door's far edge the painting's eye still sees into the room, as it does)
    kit.boards_wall(W_FRONT, TOP, mat=cedar, board=0.12, thick=0.06, gap=0.009, openings=[bay], at=P(0, 0), seed=1,
                    name='front', **f)
    # the far side (C's party wall), the near side (by the arcade), the stepped back: the same boards
    kit.boards_wall(X_B - XR, TOP, mat=cedar, board=0.12, thick=0.12, at=((XR + X_B) / 2, D_FAR, WALK), face='+Y',
                    openings=[(-.1, 2.6, .5, 3.1)], coll=c, seed=2, name='side_far')
    kit.boards_wall(X_A - XR, TOP, mat=cedar, board=0.12, thick=0.12, at=((XR + X_A) / 2, D_NEAR, WALK), face='-Y',
                    coll=c, seed=3, name='side_near')
    kit.boards_wall(D_FAR - D_S, TOP, mat=cedar, board=0.12, thick=0.12, openings=[(-.75, 0, .1, 2.05)],
                    at=(X_B, (D_S + D_FAR) / 2, WALK), face='+X', coll=c, seed=4, name='back')
    kit.boards_wall(X_B - X_A, TOP, mat=cedar, board=0.12, thick=0.12, at=((X_A + X_B) / 2, D_S, WALK), face='-Y',
                    coll=c, seed=5, name='back_step')
    kit.boards_wall(D_S - D_NEAR, TOP, mat=cedar, board=0.12, thick=0.12, openings=[(-.35, 1.2, .35, 1.85)],
                    at=(X_A, (D_NEAR + D_S) / 2, WALK), face='+X', coll=c, seed=6, name='back_near')
    plinth = kit.concrete('#3a3438')
    pl = kit.Build('plinths', 14)
    for (x0, d0), (x1, d1) in list(zip(PLAN, PLAN[1:] + PLAN[:1]))[1:]:                     # (all but the front)
        L = math.hypot(x1 - x0, d1 - d0)
        ang = math.degrees(math.atan2(d1 - d0, x1 - x0))
        pl.box(-.02, L + .02, 0, .035, 0, .28, plinth, .008, m=kit.xform((x0, d0, WALK - .02), rz=ang))
    pl.done(coll=c)
    # the floor slab and the roof: slab, membrane, parapets and their metal coping, vents
    sl = kit.Build('slabs', 6)
    plan_slab(sl, PLAN, 0.10, FLOOR, kit.concrete('#3a3436'))
    plan_slab(sl, PLAN, ROOF - 0.18, ROOF, conc)
    inset = [(XR + .14, D_NEAR + .14), (XR + .14, D_FAR - .14), (X_B - .14, D_FAR - .14), (X_B - .14, D_S + .14),
             (X_A - .14, D_S + .14), (X_A - .14, D_NEAR + .14)]
    plan_slab(sl, inset, ROOF, ROOF + 0.02, kit.rubber('#3a3a42'))
    for (x0, d0), (x1, d1) in zip(PLAN, PLAN[1:] + PLAN[:1]):
        L = math.hypot(x1 - x0, d1 - d0)
        ang = math.degrees(math.atan2(d1 - d0, x1 - x0))
        m = kit.xform((x0, d0, ROOF), rz=ang)
        # (the plan runs clockwise: the inside is to the right of each edge, local -y)
        sl.box(0, L, -0.14, 0, 0, PARAPET - ROOF - 0.03, conc, 0.006, m=m)
        sl.box(-.02, L + .02, -0.16, .02, PARAPET - ROOF - 0.03, PARAPET - ROOF, galv, 0.004, m=m)
    for x, d in ((5.0, 8.5), (5.6, 10.1), (5.2, 9.6)):
        sl.cyl((x, d, ROOF), .04, .22, galv, seg=14)
        sl.lathe([(.045, .22), (.10, .25), (.09, .27), (0, .30)], galv, 16, m=kit.xform((x, d, ROOF)))
        sl.cyl((x, d, ROOF + .245), .105, .03, galv, seg=16)
        sl.cyl((x, d, ROOF + .01), .08, .03, kit.rubber('#26262c'), seg=16)
    sl.done(coll=c)
    pipe = kit.painted_metal('#3a3c44')
    for name, at_, fc in (('downpipe_back', (X_B, D_FAR - .2, WALK), '+X'), ('downpipe_near', (X_A, D_NEAR + .2, WALK), '+X'),
                          ('downpipe_far', (XR + .3, D_FAR, WALK), '+Y')):
        kit.pipes([[(0, -.06, TOP + .1), (0, -.06, TOP - .2), (0, -.06, 0.05)]], r=.04, mat=pipe, at=at_, face=fc, coll=c,
                  name=name)

    # ================================================================================================ the front
    # the lit lattice over the door (x 1157..1226: 18 lit gaps before a recessed paper panel)
    lw = BAY[1] - BAY[0]
    tr = kit.Build('lattice', 13)
    ld0, ld1, lh0, lh1 = BAY[0] + .04, BAY[1] - .04, BAY_TOP + .02, LAT_TOP - .02
    for (a, b) in ((BAY[0], ld0), (ld1, BAY[1])):                                          # its frame
        tr.box(XR - .05, XR + .05, a, b, BAY_TOP, LAT_TOP, dark_wood, .004)
    tr.box(XR - .05, XR + .05, BAY[0], BAY[1], LAT_TOP - .04, LAT_TOP, dark_wood, .004)
    tr.box(XR - .05, XR + .05, BAY[0], BAY[1], BAY_TOP, BAY_TOP + .03, dark_wood, .004)
    for i in range(1, 19):                                                                 # thin dark red slats, upright
        dd = ld0 + (ld1 - ld0) * i / 19
        tr.box(XR - .03, XR - .01, dd - .0075, dd + .0075, lh0, lh1, kit.varnished_wood('#4a1a12'), .002)
    tr.box(XR + .02, XR + .025, ld0, ld1, lh0, lh1, kit.washi('#ffb890', 1.2), 0)          # the lit paper behind
    tr.box(XR + .025, XR + .05, ld0, ld1, lh0, lh1, dark_wood, 0)
    tr.done(coll=c)
    # the door bay: posts, head beam, sill, tracks, the sliding door (glass to x 1163..1224, a pale mullion at x 1174
    # running down through the lower panel, a mid rail at rows 658..665, a ribbed lower panel, pulls), the lit right jamb
    d = kit.Build('door', 7)
    pale = kit.varnished_wood('#5a3a28')
    ribbed = kit.varnished_wood('#7a3a28')
    amber = kit.emissive('#663727', 0.35)
    g0, g1 = dcol(1224, XD), dcol(1163, XD)
    z0, z1, zm0, zm1 = FLOOR + 0.02, BAY_TOP - 0.10, H(1190, 665, XD), H(1190, 658, XD)
    d.box(XR - 0.03, XR + 0.05, BAY[1] - 0.10, BAY[1], WALK, BAY_TOP, dark_wood, .006)       # the posts: the far one dark,
    d.box(XR - 0.03, XR + 0.05, BAY[0], BAY[0] + 0.07, WALK, BAY_TOP, kit.varnished_wood('#a05a38'), .006)   # the near lit
    d.box(XR - 0.035, XR + 0.18, BAY[0], BAY[1], BAY_TOP - 0.10, BAY_TOP + 0.02, dark_wood, .008)     # the head beam
    d.box(XR - 0.02, XR + 0.18, BAY[0], BAY[1], WALK, FLOOR, kit.stone('#4a4450'), .006)            # the sill
    for z in (FLOOR, z1):
        d.box(XD - 0.01, XD + 0.06, BAY[0] + .07, BAY[1] - .1, z - .012, z, iron, .002)           # the tracks
    # one wide leaf: its glass spans the painted opening (x 1163..1224), its stiles just outside it
    sw = .06
    a, b, x = g0 - sw, g1 + sw, XD
    d.box(x, x + .03, a, a + sw, z0, z1, cedar_lit, .004)
    d.box(x, x + .03, b - sw, b, z0, z1, cedar_lit, .004)
    d.box(x, x + .03, a, b, z0, z0 + .12, cedar_lit, .004)
    d.box(x, x + .03, a, b, z1 - .06, z1, cedar_lit, .004)
    d.box(x - .003, x + .033, a, b, zm0, zm1, cedar_lit, .004)
    d.box(x + .012, x + .018, a + sw, b - sw, zm1, z1 - .06, faint_glass(), 0)
    n_ = int((b - a - 2 * sw) / .028)
    for i in range(n_):                                                          # the ribbed lower panel
        y = a + sw + (b - a - 2 * sw) * (i + .5) / n_
        d.box(x + .004, x + .02, y - .007, y + .007, z0 + .12, zm0, ribbed, .002)
    d.box(x + .02, x + .025, a + sw, b - sw, z0 + .12, zm0, kit.varnished_wood('#140806'), 0)
    for pd in (a + sw + .04, b - sw - .04):
        d.box(x - .004, x + .004, pd - .008, pd + .008, 1.02, 1.14, kit.bare_metal('#a08048'), .002)    # the pulls
    d.light((XR + .3, BAY[0] + .15, 2.2), 10, (1.0, .58, .30), .02, 'SPOT', to=(-1, 0, -1.2), spread=90)
    d.light((XR - .45, (BAY[0] + BAY[1]) / 2, 1.3), 60, (1.0, .58, .30), .02, 'SPOT', to=(.12, 0, -1), spread=60)   # (its pool on the step)   # (the room's light spilling out)
    ym = dcol(1174, XD)                                                              # the pale mullion
    d.box(XD - .008, XD + .036, ym - .006, ym + .006, z0 + .12, z1 - .07, pale, .002)
    d.done(coll=c)
    # the granite step (x 1119..1235, rows 727..762)
    kit.step(BAY[1] - BAY[0] + 0.25, 0.34, 0.15, mat=kit.stone('#5a5260', wet=1.0, wear=.8),
             at=P(u((BAY[0] + BAY[1]) / 2), -WALK + WALK), name='step', **f)

    # the noren on its rod (x 1150..1224, rows 508..595): three panels, slits from rows 540..546, 一 and 楽
    xn = XR - 0.06
    nd0, nd1 = dcol(1226, xn), dcol(1156, xn)
    n_top = H(1187, 508, xn)
    kit.noren(nd1 - nd0, n_top - H(1187, 595, xn), panels=3, colour='#b0102a', text_=' 一楽', text_colour='#fff6ec',
              text_h=0.20, slit=0.6, folds=0.015, at=(xn, (nd0 + nd1) / 2, n_top), face='-X', coll=c, name='noren')

    # the sign: a straight lacquered box 0.27 m deep parallel to the front, its face on the painted corners (top-left
    # (1113, 392), bottom-left (1116, 442)), its near end by Ichiraku's corner; its emblem at (1129, 411); the neon from
    # x 1143 to 1246
    xs = XR - 0.12
    s_far, s_near = dcol(1114, xs), dcol(1252, xs)
    s_top, s_bot = H(1113, 392, xs), H(1116, 442, xs)
    kit.sign_box(s_far - s_near, s_top - s_bot, 0.12, body='#0d090d', trim='#8a5a44', trim_w=0.035, brackets='wall',
                 at=(XR, (s_far + s_near) / 2, (s_top + s_bot) / 2), face='-X', coll=c, name='sign')
    nl0, nl1 = dcol(1143, xs), dcol(1246, xs)
    kit.neon_text('一楽ラーメン', 0.30, '#ff4a12', length=nl0 - nl1, r=0.010, watts=10.0,
                  at=(xs - 0.005, (nl0 + nl1) / 2, H(1195, 388, xs)), face='-X', coll=c, name='sign_neon')
    # its emblem: a rimmed cream disc, a dark red bowl with its foot, noodles, two chopsticks, three lines of steam
    e = kit.Build('sign_emblem', 8)
    m = kit.xform((xs - 0.006, dcol(1129, xs), H(1129, 411, xs)), rz=-90)       # (its front to -X)
    e.cyl((0, 0, 0), .105, .012, kit.emissive('#f4dca8', .9), seg=40, axis='Y', m=m)
    e.lathe([(.105, 0), (.116, .004), (.116, .014), (.105, .016)], kit.emissive('#e89040', .8), 40, axis='Y', m=m)
    bowl_pts = [(-.075, .0)] + [(.075 * math.cos(t), -.055 * math.sin(t)) for t in np.linspace(0, math.pi, 13)[::-1][1:-1]] + \
        [(.075, .0)]
    bowl_pts = [(-.08, .005), (.08, .005)] + [(.075 * math.cos(t), -.055 * math.sin(t) - .002)
                                              for t in np.linspace(0, math.pi, 13)]
    e.prism(bowl_pts, .012, kit.emissive('#c8281a', 1.1), m=m @ kit.xform((0, 0, -.005)))
    e.prism([(-.025, -.07), (.025, -.07), (.03, -.058), (-.03, -.058)], .012, kit.emissive('#5a1410', .3),
            m=m @ kit.xform((0, 0, -.005)))
    for i, dx in enumerate((-.01, .02)):
        e.tube([(dx - .04, -.022, -.005), (dx + .05, -.022, .09)], .006, kit.painted_wood('#3a1a10', flakes=0), 6, m=m)
    for i in range(3):
        x0 = -.03 + .03 * i
        e.tube(kit.smooth_path([(x0, -.02, .015), (x0 + .012, -.02, .04), (x0 - .008, -.02, .065), (x0 + .006, -.02, .085)], 4),
               .0025, kit.emissive('#f0e0c0', .5), 6, m=m)
    for i in range(5):
        e.tube([(-.06 + .03 * i, -.022, .0), (-.055 + .03 * i, -.022, .012)], .004, kit.emissive('#f0d080', .5), 6, m=m)
    e.done(coll=c)

    # the two gooseneck lamps on the piers (their shades at (1131, 511) and (1241, 483))
    for k, (col, row) in enumerate(((1131, 511), (1241, 483))):
        reach = 0.26
        dl = dcol(col, XR - reach)
        kit.wall_lamp('bell', reach=reach, rise=0.14, watts=38.0, glow_='#e08030', r=.036,
                      at=(XR - 0.02, dl, H(col, row, XR - reach) + (0.12 if k == 0 else 0.04)),
                      face='-X', coll=c, name='lamp_%d' % (k + 1))
        ld = bpy.data.lights.new('lamp_pool_%d' % (k + 1), 'POINT')         # (its warm pool on the planks)
        ld.energy, ld.color, ld.shadow_soft_size = 9.0, (1.0, .6, .3), .004
        lo = bpy.data.objects.new(ld.name, ld)
        lo.location = (XR - .04, dl, H(col, row, XR - reach) - .14)
        (c if isinstance(c, bpy.types.Collection) else bpy.context.scene.collection).objects.link(lo)

    # ====================================================================================== the back and the sides
    # the back (X 6.10): the service door under its awning, its step, its lamp, the electric meter, crates and a bin
    bo = dict(face='+X', coll=c)
    BK = lambda dd, z, out=0.0: (X_B + out, dd, WALK + z)
    kit.wooden_door(.82, 2.05, style='half', mat='#3a4a50', lit='#d89850', at=BK(9.52, 0), seed=3, name='service_door', **bo)
    kit.step(1.0, .32, .14, at=BK(9.52, 0, .01), name='service_step', **bo)
    kit.awning(1.1, .5, .16, '#4a3a44', valance=.08, at=BK(9.52, 2.2), name='service_awning', **bo)
    kit.wall_lamp('cone', watts=8.0, at=BK(10.15, 2.3), name='service_lamp', **bo)
    kit.electric_meter(at=BK(10.3, 1.4), conduit=2.4, name='electric_meter', **bo)
    kit.crate(kind='plastic', mat='#8a3a34', at=BK(10.2, 0, .3), name='crate_1', **bo)
    kit.crate(kind='plastic', at=BK(10.22, .28, .3), name='crate_2', seed=2, coll=c, face=97)
    bn = kit.Build('bin', 11)
    bm = kit.plastic('#1e4a3a')
    bn.box(-.22, .22, -.56, 0, 0, .82, bm, .04)
    bn.box(-.24, .24, -.58, .02, .82, .88, bm, .02)
    bn.done(BK(9.05, 0, .25), '+X', c)
    # the back's near part (X 5.32): the kitchen's barred frosted window, the outdoor unit on its brackets over it
    kit.window(.7, .65, 2, 1, frame=dark_wood, glass_mat=kit.glass(kind='frosted'), lit='#e0a060', room=.04,
               at=(X_A, (D_NEAR + D_S) / 2, WALK + 1.2), name='kitchen_window', **bo)
    bars = kit.Build('kitchen_window_bars', 9)
    for i in range(7):
        bars.cyl((-.34 + .113 * i, -.09, 1.15), .008, .75, galv, seg=8)
    for z in (1.17, 1.88):
        bars.box(-.37, .37, -.1, -.07, z, z + .025, galv, .002)
    bars.done((X_A, (D_NEAR + D_S) / 2, WALK), '+X', c)
    kit.ac_unit(.72, .52, .27, at=(X_A, (D_NEAR + D_S) / 2, WALK + 2.55), name='outdoor_unit', **bo)
    kit.pipes([[(.42, -.08, .25), (.55, -.08, .25), (.55, -.08, 1.0)]], r=.022, mat=kit.plastic('#d8d4c8'),
              at=(X_A, (D_NEAR + D_S) / 2, WALK + 2.55), name='unit_pipes', **bo)
    # the step between them (D 9.0, facing the arcade's side): the extractor's hood, the gas meter and bottles
    kit.vent(.34, .3, 'hood', at=((X_A + X_B) / 2, D_S, WALK + 2.45), face='-Y', coll=c, name='extractor')
    gm = kit.Build('gas', 10)
    gas = kit.painted_metal('#8a8c90')
    for x in (-.2, .2):
        gm.lathe([(0, 0), (.15, 0), (.16, .04), (.16, .85), (.13, .95), (.06, .99), (.05, 1.07), (0, 1.07)], gas, 28,
                 m=kit.xform((x, -.24, 0)))
    gm.box(-.15, .15, -.12, -.01, 1.05, 1.35, kit.painted_metal('#b8b4a8'), .01)
    gm.tube([(0, -.06, 1.05), (0, -.06, .6), (-.2, -.24, .6), (-.2, -.24, 1.05)], .012, galv, 8)
    gm.tube([(-.4, -.08, .75), (0, -.45, .75), (.4, -.08, .75)], .005, galv, 6)
    gm.done(((X_A + X_B) / 2, D_S, WALK), '-Y', c)
    kit.potted_plant(.55, .12, at=(X_A + .15, D_S - .35, WALK), seed=4, coll=c)
    # the sides: the near side's vent; the far side's high window, its vent, a clamped pipe and its meter
    kit.vent(.24, .24, at=(XR + .35, D_NEAR, WALK + 2.9), face='-Y', coll=c, name='side_vent')
    kit.window(.6, .5, 2, 1, frame=dark_wood, glass_mat=kit.glass(kind='frosted'), lit='#c89058', room=.04,
               at=((XR + X_B) / 2 + .2, D_FAR, WALK + 2.6), face='+Y', coll=c, name='side_window')
    kit.vent(.22, .22, at=(X_B - .3, D_FAR, WALK + 1.9), face='+Y', coll=c, name='side_vent_far')
    kit.pipes([[(0, -.04, 0.1), (0, -.04, 1.6), (.4, -.04, 1.6), (.4, -.04, TOP - .1)]], r=.025, mat=galv,
              at=(XR + .45, D_FAR, WALK), face='+Y', coll=c, name='side_pipe')
    kit.electric_meter(at=(XR + .45, D_FAR, WALK + 1.0), conduit=.5, face='+Y', coll=c, name='side_meter')
    kit.pipes([[(0, -.03, 0.4), (0, -.03, TOP - .3), (.12, -.03, TOP - .3)]], r=.015, mat=galv, at=(XR + .2, D_FAR, WALK),
              face='+Y', coll=c, name='side_conduit')
    kit.ac_unit(.66, .48, .25, at=((XR + X_B) / 2 - .1, D_FAR, WALK + 1.5), face='+Y', coll=c, name='side_unit')
    kit.pipes([[(0, -.03, 0.3), (0, -.03, 1.7)]], r=.03, mat=galv, at=(X_A - .2, D_NEAR, WALK), face='-Y', coll=c,
              name='near_pipe')
    kit.electric_meter(at=(X_A - .3, D_NEAR, WALK + 1.4), conduit=1.2, face='-Y', coll=c, name='near_meter')

    # ================================================================================================ the interior
    # what the painting shows through the glass (x 1163..1224, rows 592..660), object by object: the far wall face on
    # (its inner face at D 10.50), its shelves of jars (x 1164..1180, rows 610..635), two rows of hanging round pans
    # (rows 595..625), the globe lamp at (1179, 602), the counter (its top at row 640) with the stacked bowls (x 1164..1173)
    # and a tray (x 1176..1186); then what a ramen bar has where the painting cannot see
    it = kit.Build('interior', 12)
    wall_in = kit.plaster('#5a2c1c', grime=.5)
    boards_in = kit.varnished_wood('#6a3c22')
    wd = kit.varnished_wood('#8a4a28')
    dfw = D_FAR - 0.18                                      # the far wall's inner face
    xin = XR + 0.07                                         # the front's inner face
    xe = X_B - .12                                          # the far wall's end at the back
    plan_in = [(xin, D_NEAR + .12), (xin, dfw), (xe, dfw), (xe, D_S + .12), (X_A - .12, D_S + .12), (X_A - .12, D_NEAR + .12)]
    plan_slab(it, plan_in, FLOOR - .01, FLOOR, kit.varnished_wood('#3a2416'))
    plan_slab(it, plan_in, CEIL, CEIL + .02, boards_in)
    for i in range(5):                                                                            # the ceiling's beams
        dd = D_NEAR + .5 + i * .5
        it.box(xin, (X_A if dd < D_S + .12 else X_B) - .13, dd - .05, dd + .05, CEIL - .12, CEIL, wd, .01)
    it.box(xin, xe, dfw, dfw + .02, FLOOR, 1.0, boards_in, .003)                                  # the far wall
    it.box(xin, xe, dfw, dfw + .02, 1.0, CEIL, wall_in, 0)
    for i in range(int((xe - xin) / .11)):
        x = xin + .055 + i * .11
        it.box(x - .004, x + .004, dfw - .004, dfw, FLOOR, 1.0, kit.varnished_wood('#2a160c'), 0)
    # its shelves of jars on the left (x 1164..1180: X 5.05..5.23 at the wall)
    sx0, sx1 = (1164 - CX) * dfw / F, (1180 - CX) * dfw / F
    for z in (1.19, 1.46):
        it.box(xin + .02, sx1 + .02, dfw - .22, dfw, z - .025, z, wd, .004)
    for i in range(5):
        x = xin + .07 + i * (sx1 - xin - .05) / 5
        col_ = ('#c8503a', '#e0a030', '#6a9a4a', '#d8c8a0', '#a04a2a')[i]
        kit.jar(.11, .03, content=col_, at=(x, dfw - .1, 1.19), coll=c, seed=i, name='jar_%d' % i)
        kit.jar(.1, .028, content=col_, kind='clay' if i % 2 else 'glass', at=(x + .03, dfw - .12, 1.46), coll=c, seed=10 + i,
                name='jar_up_%d' % i)
    # the far wall packed with warm brown round plates and bowls (rows 595..628: H 1.28..1.66): a close grid, four rows
    # on narrow rails, sizes and tones varying, some tilted, bowls stacked here and there
    browns = [kit.ceramic(h) for h in ('#987e64', '#9a6450', '#7e6450', '#7e4c34', '#b06a4c', '#b0966a')]
    for row, z in enumerate((1.60, 1.50, 1.40, 1.30)):
        it.box(xin + .02, xe - .02, dfw - .06, dfw - .005, z - .01, z, wd, .002)
        x = sx1 + .01 + .02 * (row % 2)
        i = 0
        while x < xe - .04:
            rr = (.022, .03, .026, .035, .024, .028)[(i * 5 + row) % 6]
            if (i + row) % 5 == 4:
                for s_ in range(3):
                    it.lathe([(0, 0), (rr * .6, 0), (rr, rr * .6), (rr * 1.02, rr * .65), (0, rr * .65)],
                             browns[(i + s_) % 6], 14, m=kit.xform((x + rr, dfw - .04, z + s_ * rr * .5)))
            else:
                tilt = (-10, 0, 7, -4, 3)[(i + row) % 5]
                m = kit.xform((x + rr, dfw - .025 - .008 * (i % 2), z + rr), rx=tilt)
                it.cyl((0, 0, 0), rr, .012, browns[(i * 3 + row) % 6], seg=22, axis='Y', m=m)
                it.cyl((0, -.002, 0), rr * .6, .004, browns[(i * 3 + row + 2) % 6], seg=18, axis='Y', m=m)
            x += rr * 2 + .002
            i += 1
    # the pale blue-grey block right of the middle at the counter's height (x 1205..1224, rows 620..640): a steel
    # pot warmer standing on the counter's back
    px0 = (1205 - CX) * 10.35 / F
    it.box(px0, px0 + .16, 10.3, 10.45, COUNTER['top'], COUNTER['top'] + .16, kit.painted_metal('#4a5a6a'), .012)
    it.box(px0 + .02, px0 + .2, 10.24, 10.25, COUNTER['top'] + .14, COUNTER['top'] + .18, kit.bare_metal('#c0c8d0'), .002)
    # the cook's corner (x 1208..1224, rows 600..640): pale grey-green tiles behind the range and a tall stock pot
    tx0 = (1207 - CX) * 10.45 / F
    tile = kit.ceramic('#9aa490')
    for j in range(6):
        for k in range(4):
            it.box(tx0 + k * .06 + .003, tx0 + (k + 1) * .06 - .003, dfw - .012, dfw - .004, 1.17 + j * .075 + .003,
                   1.17 + (j + 1) * .075 - .003, tile, .002)
    it.box(tx0, tx0 + .24, dfw - .004, dfw, 1.17, 1.62, kit.plaster('#d0d0c0', grime=.5), 0)
    kx = (1217 - CX) * 10.3 / F
    it.lathe([(0, 0), (.1, 0), (.11, .01), (.11, .26), (.12, .27), (0, .27)], kit.bare_metal('#b8bcb8'), 28, m=kit.xform((kx, 10.32, COUNTER['top'])))
    it.box(kx - .16, kx - .11, 10.3, 10.34, COUNTER['top'] + .2, COUNTER['top'] + .22, kit.bare_metal('#b8bcb8'), .005)
    it.light((kx - .1, 10.0, 1.75), 6, (1.0, .9, .8), .004)
    # the customer's bowl on the counter before his stool (column 1196)
    kit.bowl(food='ramen', chopsticks=True, at=((1196 - CX) * 9.98 / F, 9.98, COUNTER['top']), coll=c, seed=40,
             name='customer_bowl')
    # the white dish rack at lower left, on the counter by the wall
    rack_x = (1170 - CX) * 10.2 / F
    for s_ in range(6):
        it.cyl((rack_x + .02 * (s_ % 2), 10.2, COUNTER['top'] + .01 + s_ * .025), .07, .02, kit.ceramic('#f0ece4'), seg=24)
    it.box(rack_x - .09, rack_x + .11, 10.1, 10.3, COUNTER['top'], COUNTER['top'] + .01, kit.bare_metal('#c8c8cc'), .002)
    for i in range(6):                                                                            # ladles
        x = xe - .9 + i * .14
        it.tube([(x, dfw - .03, 2.05), (x, dfw - .04, 1.82)], .005, kit.bare_metal('#b0b0b4'), 6)
        it.lathe([(0, 0), (.03, .005), (.035, .02)], kit.bare_metal('#b0b0b4'), 12, m=kit.xform((x, dfw - .04, 1.79)))
    words = ['醤油', '味噌', '塩', '豚骨', '餃子', '炒飯', '麦酒']
    for i, wtx in enumerate(words):                                                               # menu strips
        x = xin + .1 + i * .19
        it.box(x - .06, x + .06, dfw - .012, dfw - .005, 2.05, 2.5, kit.painted_wood('#e8dcc0', flakes=0), .002)
        it.text(wtx, .08, kit.plastic('#1a1010'), at=(x, dfw - .016, 2.3), vertical=True)
    # the globe lamp low over the counter (1179, 602) on its cord; a strip light under the upper shelf
    gd = 10.2
    gx, gz = (1180 - CX) * gd / F, EYE - (599 - CY) * gd / F
    it.tube([(gx, gd, gz + .07), (gx, gd, CEIL)], .004, iron, 6)
    it.lathe([(0, -.06), (.043, -.05), (.06, 0), (.043, .05), (0, .06)], kit.emissive('#ffa020', 4.0), 24, m=kit.xform((gx, gd, gz)))
    it.light((gx, gd - .05, gz - .08), 8, (1.0, .6, .26), .006)
    it.box(xin + .02, sx1, dfw - .2, dfw - .18, 1.43, 1.44, kit.emissive('#ffc070', 2.0), 0)
    it.light(((xin + sx1) / 2, dfw - .15, 1.40), 6, (1.0, .7, .4), .2, 'AREA', to=(0, 0, -1))
    # the counter across the room: its panelled front, its top at H 1.15; the stacked bowls (x 1164..1173) and the tray
    cf, ct = COUNTER['front'], COUNTER['top']
    cx0, cx1 = COUNTER['x']
    it.box(cx0, cx1, cf, cf + .45, FLOOR, ct - .04, wd, .01)
    for i in range(int((cx1 - cx0) / .16)):
        x = cx0 + .08 + i * .16
        it.box(x - .065, x + .065, cf - .012, cf, FLOOR + .08, ct - .1, kit.varnished_wood('#c0683a'), .004)
    it.box(cx0 - .03, cx1 + .02, cf - .06, cf + .5, ct - .04, ct, kit.varnished_wood('#8a4a22'), .008)
    bx = (1171.5 - CX) * 9.98 / F
    for s_ in range(5):
        it.lathe([(0, 0), (.045, 0), (.06, .035), (.062, .04), (0, .04)], kit.ceramic('#f4f0e8'), 20,
                 m=kit.xform((bx, 9.98, ct + s_ * .028)))
    tx_ = (1181 - CX) * 9.98 / F
    it.box(tx_ - .06, tx_ + .06, 9.94, 10.04, ct, ct + .03, kit.varnished_wood('#8a4a20'), .004)
    for i in range(3):
        kit.bowl(food='ramen' if i % 2 else None, chopsticks=i == 1, at=(5.25 + .27 * i, 10.05, ct), coll=c, seed=i,
                 name='counter_bowl_%d' % i)
    for i, x in enumerate((5.12, 5.62)):
        kit.jar(.14, .035, content='#b08040', at=(x, 10.12, ct), coll=c, seed=20 + i, name='chopstick_jar_%d' % i)
        kit.bottle(.2, .028, colour='#3a1810', kind='jug', at=(x + .12, 10.15, ct), coll=c, seed=30 + i, name='sauce_%d' % i)
    # the stools before the counter (the customer's at STOOL), the cook's side: the range, two stock pots, the hood
    for i, (x, dd) in enumerate(((STOOL[0], STOOL[1]), (5.38, 9.5), (5.76, 9.5))):
        kit.stool(STOOL[2] - FLOOR, .16, seat='#7a1a14', kind='bar', at=(x, dd, FLOOR), coll=c, seed=i, name='stool_%d' % i)
    it.box(5.6, xe, 10.42, dfw, FLOOR, .9, kit.bare_metal('#8a8a90'), .01)
    for x in (5.72,):
        it.lathe([(0, 0), (.15, 0), (.16, .02), (.16, .34), (.17, .35), (0, .35)], kit.bare_metal('#a8a8ac'), 28,
                 m=kit.xform((x, 10.37, .9)))
    it.box(5.65, xe, 10.25, dfw, 2.05, 2.4, kit.bare_metal('#7a7a80'), .012)
    it.light((5.1, 9.2, CEIL - .1), 65, (1.0, .8, .66), .9, 'AREA', to=(0, 0, -1))
    it.light((5.0, 9.7, CEIL - .1), 28, (1.0, .78, .64), .5, 'AREA', to=(0, .6, -1))
    it.light((4.95, 9.6, 1.5), 16, (1.0, .82, .68), .004)                       # (on the white stack)
    it.light((5.3, 9.6, .8), 6, (1.0, .55, .25), .3, 'AREA', to=(0, 1, 0))   # (on the counter's front)
    it.light((4.95, 8.4, 2.3), 20, (1.0, .6, .3), .02)
    it.done(coll=c)
    return c


def views8(part, out, preview):
    """eight angles round it, one from above: views.png"""
    lo, hi = kit.bounds(part)
    ctr = (lo + hi) / 2
    R = (hi - lo).length * 1.25
    tiles = []
    for az, el in ((180, 12), (215, 12), (145, 12), (270, 18), (90, 18), (0, 15), (230, 35), (180, 80)):
        a = math.radians(az)
        eye = (ctr.x + R * math.cos(a) * math.cos(math.radians(el)), ctr.y + R * math.sin(a) * math.cos(math.radians(el)),
               ctr.z + R * math.sin(math.radians(el)))
        kit.shot(os.path.join(out, '_v.png'), kit.view_camera(eye, tuple(ctr), 35, 'view8'), (720, 450), .6 if preview else 1,
                 preview=preview)
        tiles.append(kit.read_png(os.path.join(out, '_v.png')))
    os.remove(os.path.join(out, '_v.png'))
    rows = [np.concatenate(tiles[i:i + 4], 1) for i in (0, 4)]
    kit.write_png(os.path.join(out, 'views.png'), np.concatenate(rows, 0))


def interior(out):
    """the door's glass x4, the painting's beside the render's: interior.png"""
    x0, y0, x1, y1 = 1150, 585, 1232, 672
    # (the render's side is rendered at x4 through the painting's camera, a border crop: its own detail, not an upscale)
    sc = bpy.context.scene
    sc.render.use_border, sc.render.use_crop_to_border = True, True
    sc.render.border_min_x, sc.render.border_max_x = x0 / kit.W, x1 / kit.W
    sc.render.border_min_y, sc.render.border_max_y = 1 - y1 / kit.H, 1 - y0 / kit.H
    tmp = os.path.join(out, '_door.png')
    kit.shot(tmp, scale=4.0, samples=256)
    sc.render.use_border = False
    a = kit.read_png(tmp)[:4 * (y1 - y0), :4 * (x1 - x0)]
    os.remove(tmp)
    b = kit.poster()[y0:y1, x0:x1].repeat(4, 0).repeat(4, 1)
    both = np.concatenate([b, np.ones((a.shape[0], 8, 3), np.float32), a], 1)
    kit.write_png(os.path.join(out, 'interior.png'), both)


if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    out = a[a.index('--out') + 1] if '--out' in a else os.path.join(os.path.dirname(os.path.abspath(__file__)), 'proofs', 'ichiraku')
    preview = '--preview' in a
    only = set(a[a.index('--only') + 1].split(',')) if '--only' in a else {'front', 'close', 'back', 'views', 'interior'}
    kit.new_scene()
    kit.painting_camera()
    kit.evening_light(bloom=0.2)
    part = build()
    for ob in bpy.data.objects:                                   # (the lamps light, their bulbs are the emissive parts)
        if ob.type == 'LIGHT':
            ob.visible_camera = False
    kit.export_glb(part, os.path.join(kit.ASSETS, 'world_parts', 'ichiraku.glb'))
    kit.paving(4.2, W_FRONT + 3.0, at=(kit.KERB, YC, 0), face='-X', name='paving')       # (the street, for the proofs)
    kit.road(3.0, W_FRONT + 6, at=(1.3, YC, 0), name='road')
    kit.render_proofs(part, out, (1090, 300, 1290, 770), preview=preview, only=only & {'front', 'close', 'back'}, face='-X')
    if 'views' in only:
        views8(part, out, preview)
    if 'interior' in only and os.path.exists(os.path.join(out, 'front.png')):
        interior(out)
