"""The Pokemon Center: the building at the end of the right side of the street, the whole building in 3D, built on the
street's kit (tools/world/kit.py).

    blender -b --factory-startup -P tools/world/center.py -- [--out DIR] [--preview] [--only front,interior,close,back,views]
                                                               [--orbit]

Builds the scene (the kit's painting camera and dusk), the Center into the collection 'center', exports
assets/world_parts/center.glb and writes the stills into DIR (tools/world/proofs/center): front.png and compare.png (the
painting's camera), interior.png (each opening of the painting x4 beside the same box of the render), close.png, back.png,
views.png (eight angles, one from above); --orbit adds orbit.mp4.

Where it stands (the painting's camera; Blender axes: x right of the eye's line, y depth, z up, metres):
- its front on the right fronts' plane x = 4.62, from its near corner on the alley (21.4 m deep, column 907) to its far
  corner on the cross street (26.1 m, column 870); its side, face on to the eye, is the alley's far wall (y = 21.4); 10 m
  deep into the block (x = 14.6);
- its heights read on the painting at those depths: the dark stone base to 0.55 m, the clad wall to 4.36 m, the red band
  to 5.02 (the painter's band is not in strict perspective: 4.42 to 4.87 on the side, up to 1 m tall deeper along the
  front; this is between), the parapet to 5.29; the glazed door from 22.5 to 25.3 m deep (columns 897..875) up to 3.10 m, its dark transom
  band at 2.20..2.55 (rows 563..577); the red awning over it from the wall at 3.90 m out 0.9 m to its lip at 3.30 (the lip's
  far end at column 843, row 550); the round Poke Ball sign at 23.1 m, 4.09 m right of the eye's line (column 870), its
  middle 4.90 m up (row 470), 0.96 m across; the wall lamps either side of the door (columns 900 and 871); the grey box on
  the far corner (columns 865..870, rows 603..625); the green exit sign in the alley (column 937), its door deeper in
  the alley (5.55 to 6.40 m: the painting shows plain cladding under the sign, B's corner hides the door).
- the hall as the door shows it (columns 876..897, rows 543..655): warm peach light above the transom and through the
  panes; just behind the glass a blue screen (rows 600..610, columns 876..889: 1.54 to 1.80 m up), under it a red rail
  (rows 611..617), a grey glass-fronted case (rows 617..632, columns 880..893) with a small white card on it (column 888,
  rows 625..630), a dark red base under that: one display stand right behind the glass.
What the painting does not show is built as such a building has it: the rest of the hall (tiled floor, a counter with its
healing machine, shelves of goods, a bench, plants, ceiling lights), a back room, two display windows on the cross street,
high windows, an AC unit, meters and downpipes in the alley, a staff door, bins and crates at the back, and on the roof the
coping, the membrane, AC units, vent stacks and a hatch.
Colours: poster boxes (the kit's albedo and glow) where the painting shows the surface, chosen colours elsewhere.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy  # noqa: E402
import numpy as np  # noqa: E402
import kit  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
X0, YN, YF, XB = kit.XR, 21.4, 26.1, 14.6
YM = (YN + YF) / 2
T = 0.30                                         # the walls' thickness
Z_BASE, Z_BAND0, Z_BAND1, Z_TOP, Z_ROOF, Z_CEIL = 0.55, 4.36, 5.02, 5.29, 4.95, 4.0
DOOR = (22.5, 25.3, 3.10)
TRANSOM = (2.20, 2.55)
AWN = dict(y0=21.75, y1=25.4, z_wall=3.95, z_lip=3.28, out=0.95, valance=0.15)
BALL = dict(c=(4.09, 23.1, 4.90), r=0.48, half=0.13)
EXIT = (5.55, 6.40, 2.20)                         # (deep enough in the alley for B's corner to hide it)
FAR_WINS = [(6.1, 7.7), (8.3, 9.9)]
ALLEY_WINS = [(7.0, 8.2), (8.8, 10.0), (12.0, 13.2)]
BACK_DOOR = (22.2, 23.1, 2.15)
XP = 11.2                                        # the partition between the hall and the back room
BOX = (820, 420, 960, 680)                       # the painting's box round the Center (compare.png)
OPENINGS = {'door': (866, 538, 906, 662)}        # the openings of the painting that show the inside (interior.png)

# poster boxes: where the painting shows each surface
P_SIDE = (910, 500, 925, 560)          # the cladding, on the side in the alley's shade
P_FRONT = (886, 500, 900, 510)         # the cladding on the front over the awning
P_BAND = (910, 465, 935, 478)          # the red band
P_COPING = (912, 446, 935, 456)        # the parapet
P_AWNING = (855, 522, 890, 535)        # the awning
P_BASE = (899, 650, 906, 660)          # the dark stone base
P_BALL_RED = (860, 455, 880, 462)
P_BALL_WHITE = (858, 480, 882, 486)
P_BUTTON = (866, 466, 874, 474)
P_SCREEN = (877, 601, 888, 609)        # the blue screen in the door
P_GLOW = (878, 548, 895, 560)          # the warm light over the transom
P_CASE = (882, 619, 891, 630)          # the grey case
P_RAIL = (877, 611, 892, 616)          # the red rail
P_EXIT = (934, 570, 940, 574)
P_GREYBOX = (865, 605, 870, 622)


def M():
    if not hasattr(M, 'm'):
        M.m = dict(
            clad=kit.painted_metal(P_SIDE, wear=.3, flakes=0, streaks=.6, tone=.25),
            clad_front=kit.painted_metal(kit.albedo(P_FRONT, 1.6), wear=.3, flakes=0, streaks=.6, tone=.25),
            band=kit.painted_metal('#a41a2c', wear=.2, streaks=.3, coat=.3),
            coping=kit.painted_metal(kit.albedo(P_COPING, .75), wear=.3),
            base=kit.stone(kit.albedo(P_BASE, .45)),
            alu=kit.painted_metal('#2a2c34', wear=.15),
            steel=kit.galvanised('#8a8e98'),
            dark=kit.painted_metal('#24262e'),
            glass=kit.glass(kind='clear', dirt=.1),
            frost=kit.glass(kind='frosted', dirt=.2),
            roof=kit.concrete('#4a4c54', streaks=.1),
            membrane=kit.concrete('#44464e', streaks=.4, grime=.9),
            peach=kit.plaster('#e89070', grime=.2, streaks=0, splash=0),
            ceiling=kit.plaster('#e8b898', grime=.1, streaks=0, splash=0),
            tile=kit.ceramic('#d8ccc0'),
            red=kit.enamel('#c8303c'),
            white=kit.enamel('#ece8e2'),
            wood=kit.varnished_wood('#b08a5a'),
            back=kit.plaster('#6a6a86', streaks=.4),
            grey=kit.bare_metal('#888890'),
        )
    return M.m


def rect_minus(rect, cuts):
    """a rectangle (p0, p1, q0, q1) less the rectangles cuts: the pieces left"""
    pieces = [rect]
    for (c0, c1, d0, d1) in cuts:
        nxt = []
        for (p0, p1, q0, q1) in pieces:
            if p1 <= c0 or p0 >= c1 or q1 <= d0 or q0 >= d1:
                nxt.append((p0, p1, q0, q1)); continue
            if p0 < c0: nxt.append((p0, c0, q0, q1))
            if p1 > c1: nxt.append((c1, p1, q0, q1))
            if q1 > d1: nxt.append((max(p0, c0), min(p1, c1), d1, q1))
            if q0 < d0: nxt.append((max(p0, c0), min(p1, c1), q0, d0))
        pieces = nxt
    return [p for p in pieces if p[1] - p[0] > .01 and p[3] - p[2] > .01]


# ---------------------------------------------------------------- the shell
def shell(c):
    m = M()
    # the front (face -X: u = YM - y), clad in panels, the door's opening; its stone base
    yfm = (YN + T + YF) / 2
    du0, du1 = yfm - DOOR[1], yfm - DOOR[0]
    kit.plain_wall(YF - YN - T, Z_BAND0 - Z_BASE, mat=m['clad_front'], thick=T, panel=(1.55, .48),
                   openings=[(du0, 0, du1, DOOR[2] - Z_BASE)], at=(X0, yfm, Z_BASE), face='-X', coll=c, name='center_front')
    kit.plain_wall(YF - YN - T + .02, Z_BASE, mat=m['base'], thick=T + .02, openings=[(du0, 0, du1, Z_BASE)],
                   at=(X0 - .02, yfm + .01, 0), face='-X', coll=c, name='center_front_base')
    # the alley side (face -Y: u = x - xm), the exit door and three high windows
    xm, w = (X0 + XB) / 2, XB - X0
    ex = [(EXIT[0] - xm, 0, EXIT[1] - xm, EXIT[2] - Z_BASE)]
    aw = [(a - xm, 2.7 - Z_BASE, b - xm, 3.4 - Z_BASE) for a, b in ALLEY_WINS]
    kit.plain_wall(w, Z_BAND0 - Z_BASE, mat=m['clad'], thick=T, panel=(1.55, .48), openings=ex + aw,
                   at=(xm, YN, Z_BASE), face='-Y', coll=c, name='center_alley')
    kit.plain_wall(w + .04, Z_BASE, mat=m['base'], thick=T + .02, openings=[(EXIT[0] - xm, 0, EXIT[1] - xm, Z_BASE)],
                   at=(xm, YN - .02, 0), face='-Y', coll=c, name='center_alley_base')
    xm, w = (X0 + T + XB) / 2, XB - X0 - T                   # (the cross street's wall stops at the front's back)
    # the cross street (face +Y: u = xm - x), two display windows
    fw = [(xm - b, .9 - Z_BASE, xm - a, 2.8 - Z_BASE) for a, b in FAR_WINS]
    kit.plain_wall(w, Z_BAND0 - Z_BASE, mat=m['clad'], thick=T, panel=(1.55, .48), openings=fw,
                   at=(xm, YF, Z_BASE), face='+Y', coll=c, name='center_far')
    kit.plain_wall(w, Z_BASE, mat=m['base'], thick=T + .02, at=(xm, YF + .02, 0), face='+Y', coll=c, name='center_far_base')
    # the back (face +X: u = y - YM), plaster, the staff door and a small window
    bw = YF - YN - 2 * T
    kit.plain_wall(bw, Z_BAND0, mat=m['back'], thick=T,
                   openings=[(BACK_DOOR[0] - YM, .15, BACK_DOOR[1] - YM, BACK_DOOR[2]), (24.3 - YM, 1.4, 25.3 - YM, 2.2)],
                   at=(XB, YM, 0), face='+X', coll=c, name='center_back')
    b = kit.Build('center_top')
    b.box(X0 + T, XB - T, YN + T, YF - T, 0, .14, m['roof'], 0)                    # the floor slab
    b.box(X0, XB, YN, YF, Z_BAND0, Z_ROOF, m['roof'], .01)                         # the roof slab
    def ring(t_in, out, z0, z1, mat, bev):
        """four pieces round the top, meeting at the corners without overlap: the long sides whole, the short ones between"""
        b.box(X0 - out, XB + out, YN - out, YN + t_in, z0, z1, mat, bev)
        b.box(X0 - out, XB + out, YF - t_in, YF + out, z0, z1, mat, bev)
        b.box(X0 - out, X0 + t_in, YN + t_in, YF - t_in, z0, z1, mat, bev)
        b.box(XB - t_in, XB + out, YN + t_in, YF - t_in, z0, z1, mat, bev)
    ring(T, .06, Z_BAND0, Z_BAND1, m['band'], .01)                                # the red band
    ring(T, .075, Z_BAND0 - .035, Z_BAND0, m['coping'], .006)                     # its lower trim
    ring(.22, .03, Z_BAND1, Z_TOP - .06, m['coping'], .008)                       # the parapet
    ring(.26, .07, Z_TOP - .06, Z_TOP, m['steel'], .008)                          # its coping
    b.box(X0 + .22, XB - .22, YN + .22, YF - .22, Z_ROOF, Z_ROOF + .012, m['membrane'], 0)
    x = X0 + 1.2
    while x < XB - .4:
        b.box(x, x + .04, YN + .22, YF - .22, Z_ROOF + .012, Z_ROOF + .025, m['membrane'], .004)
        x += 1.0
    b.done(coll=c)


# ---------------------------------------------------------------- the front
def storefront(c):
    """the glazed door: a dark aluminium frame 0.17 m in, a deep dark transom band, four leaves (the middle two slide),
    push bars and kick plates, a threshold, the reveal lined; a mat before it; the grey box on the far corner"""
    m = M()
    b = kit.Build('center_door')
    xg = X0 + .06                                  # (shallow: the painting draws the door flush with the wall)
    y0, y1, top = DOOR
    mull = [y0 + (y1 - y0) * k / 4 for k in range(5)]
    w = .055
    # (slim sections: at this slant a deep frame would hide the glass, and the painting's door reads as wide panes)
    for q in ((xg - .025, xg + .025, y0, y0 + w, .15, top), (xg - .025, xg + .025, y1 - w, y1, .15, top),
              (xg - .025, xg + .025, y0, y1, top - w, top), (xg - .03, xg + .03, y0, y1, .15, .27),
              (xg - .04, xg + .04, y0, y1, TRANSOM[0], TRANSOM[1])):
        b.box(*q, m['alu'], .004)
    for mm in mull[1:-1]:
        b.box(xg - .018, xg + .018, mm - .022, mm + .022, .15, top, m['alu'], .003)
    for (ya, yb) in ((mull[1], mull[2]), (mull[2], mull[3])):
        b.box(xg - .045, xg - .035, ya + .04, yb - .04, .28, .5, m['steel'], .003)
        yy = (ya + yb) / 2 + (.18 if ya == mull[1] else -.18)
        b.tube([(xg - .04, yy, .9), (xg - .11, yy, .9), (xg - .11, yy, 1.45), (xg - .04, yy, 1.45)], .013, m['steel'], 10)
    b.box(xg - .006, xg + .006, y0 + w, y1 - w, .27, TRANSOM[0], m['glass'], 0)
    b.box(xg + .008, xg + .014, y0 + w, y1 - w, .27, .62, kit.painted_metal('#5a1c24'), .002)   # the dark red kick zone
    b.box(xg - .006, xg + .006, y0 + w, y1 - w, TRANSOM[1], top - w, m['glass'], 0)
    # the opening's reveals lined with the frame's dark metal (the wall's cut ends would catch the hall's light)
    for q in ((X0 - .005, X0 + T, y0 - .012, y0, .15, top + .01), (X0 - .005, X0 + T, y1, y1 + .012, .15, top + .01),
              (X0 - .005, X0 + T, y0 - .012, y1 + .012, top, top + .012)):
        b.box(*q, m['alu'], .002)
    b.box(X0 - .06, xg + .06, y0, y1, .15, .175, m['alu'], .004)
    b.box(X0 - .75, X0 - .1, y0 + .6, y1 - .6, .15, .165, kit.fabric('#4a3a40'), .004)
    g = kit.painted_metal(P_GREYBOX, wear=.3)
    b.box(X0 - .2, X0, 25.72, 26.02, 1.15, 1.75, g, .008)
    b.box(X0 - .205, X0 - .2, 25.75, 25.99, 1.2, 1.7, m['dark'], .002)
    b.box(X0 - .21, X0 - .2, 25.95, 25.97, 1.4, 1.5, m['steel'], .002)
    b.tube([(X0 - .1, 25.87, 1.15), (X0 - .1, 25.87, .55)], .018, m['steel'], 8)
    b.done(coll=c)


def awning(c):
    """the red awning: a quarter-round of canvas from the wall out to its lip, soft folds, a scalloped valance, closed
    ends, white piping, a steel frame under it and two downlights over the door"""
    m = M()
    a = AWN
    cloth = kit.fabric('#a8203a', thin=.25)
    b = kit.Build('center_awning')
    L = a['y1'] - a['y0']

    def prof(v):
        t = v * math.pi / 2
        return X0 - a['out'] * np.sin(t), a['z_lip'] + (a['z_wall'] - a['z_lip']) * np.cos(t)

    def canvas(u, v):
        y = a['y0'] + u * L
        x, z = prof(v)
        fold = .008 * np.sin(2 * np.pi * (y - a['y0']) / .46) * np.sin(v * math.pi / 2)
        return x - fold, y, z
    b.sheet(canvas, 90, 18, cloth, thick=.02)

    def valance(u, v):
        y = a['y0'] + u * L
        zb = a['z_lip'] - a['valance'] + 0 * y
        return X0 - a['out'] + 0 * u, y, a['z_lip'] - v * (a['z_lip'] - zb)
    b.sheet(valance, 90, 3, cloth, thick=.02)
    hub_z = a['z_lip'] - a['valance']
    for y in (a['y0'], a['y1']):
        def cap(u, v, y=y):
            x, z = prof(v)
            return X0 + u * (x - X0), y + 0 * u, hub_z + u * (z - hub_z)
        b.sheet(cap, 6, 12, cloth, thick=.02)
    b.tube([(X0 - a['out'] - .01, a['y0'], a['z_lip'] + .005), (X0 - a['out'] - .01, a['y1'], a['z_lip'] + .005)], .012,
           kit.fabric('#e8e2de'), 10)
    for y in (a['y0'] + .05, (a['y0'] + a['y1']) / 2, a['y1'] - .05):
        pts = [(X0 - (a['out'] - .03) * math.sin(k / 8 * math.pi / 2), y,
                a['z_lip'] - .02 + (a['z_wall'] - a['z_lip'] - .03) * math.cos(k / 8 * math.pi / 2)) for k in range(9)]
        b.tube(pts, .012, m['steel'], 8)
        b.box(X0 - .02, X0, y - .05, y + .05, a['z_wall'] - .08, a['z_wall'] + .02, m['steel'], .003)
    b.tube([(X0 - a['out'] + .03, a['y0'], a['z_lip'] - .02), (X0 - a['out'] + .03, a['y1'], a['z_lip'] - .02)], .015, m['steel'], 10)
    for y in (22.9, 24.9):
        b.cyl((X0 - .35, y, a['z_lip'] + .08), .05, .03, kit.emissive('#ffe2c8', 6.0), seg=16)
        b.light((X0 - .35, y, a['z_lip'] + .02), 14.0, (1.0, .72, .5), .05)
    b.light((X0 - .5, (a['y0'] + a['y1']) / 2, 3.15), 60.0, (1.0, .66, .45), (.4, 2.6), 'AREA', to=(-.3, 0, -1))   # a pool on the pavement
    b.light((X0 - .5, (a['y0'] + a['y1']) / 2, 2.6), 30.0, (1.0, .6, .45), (.5, 2.8), 'AREA', to=(0, 0, 1))   # the door's glow up under it
    b.done(coll=c)


def ball_sign(c):
    """the round sign: a lens-shaped ball, its red top and white bottom lit from within, the dark band, the lit button in its
    ring; on a bracket off the front and a stay to a post on the roof"""
    m = M()
    cx, cy, cz = BALL['c']; r, hf = BALL['r'], BALL['half']
    b = kit.Build('center_ball')
    prof = [(r * math.sqrt(max(0.0, 1 - (t / hf) ** 2)), t) for t in np.linspace(-hf, hf, 15)]
    prof[0], prof[-1] = (0.0, -hf), (0.0, hf)
    Tm = kit.xform((cx, cy, cz))
    red, white = kit.emissive(P_BALL_RED, 1.0), kit.emissive(P_BALL_WHITE, .8)
    dark = kit.enamel('#1e1e2e')
    b.lathe(prof, red, 64, axis='Y', m=Tm, arc=(-84, 84))
    b.lathe(prof, white, 64, axis='Y', m=Tm, arc=(96, 264))
    band = [(q[0] * 1.004, q[1] * 1.03) for q in prof]
    b.lathe(band, dark, 8, axis='Y', m=Tm, arc=(84, 96))
    b.lathe(band, dark, 8, axis='Y', m=Tm, arc=(264, 276))
    b.cyl((cx, cy - hf - .02, cz), .23, 2 * hf + .04, dark, seg=48, axis='Y')
    b.cyl((cx, cy - hf - .045, cz), .16, 2 * hf + .09, kit.emissive('#d8ecff', 2.2), seg=48, axis='Y')
    b.box(X0 - .03, X0, cy - .12, cy + .12, cz - .12, cz + .12, m['steel'], .004)
    b.tube([(X0 - .01, cy, cz), (cx + r - .02, cy, cz)], .03, m['steel'], 12)
    top, post = (cx + r * .62, cy, cz + r * .78), (5.05, cy, Z_TOP + .32)
    b.tube([(5.05, cy, Z_ROOF), post], .035, m['steel'], 12)
    b.cyl((5.05, cy, post[2]), .045, .03, m['steel'], seg=12)
    b.tube([top, post], .022, m['steel'], 10)
    b.box(4.92, 5.18, cy - .1, cy + .1, Z_ROOF, Z_ROOF + .03, m['steel'], .004)
    b.tube([(cx + r * .7, cy + .05, cz + r * .6), (X0 - .01, cy + .05, cz + .25)], .008, kit.rubber('#141418'), 6)
    b.light((cx, cy - .5, cz), 8.0, (1.0, .6, .65), .3)
    b.done(coll=c)


def lamps(c):
    """the two lamps by the door, as the painting draws them: small black boxes on short arms, a warm lens underneath"""
    m = M()
    b = kit.Build('center_door_lamps')
    black = kit.painted_metal('#16161c', wear=.2)
    for y, z in ((22.03, 2.62), (25.95, 2.66)):
        b.box(X0 - .012, X0, y - .05, y + .05, z - .04, z + .16, black, .003)                  # the wall plate
        b.box(X0 - .16, X0 - .012, y - .018, y + .018, z + .08, z + .11, black, .003)          # the arm
        b.box(X0 - .26, X0 - .12, y - .07, y + .07, z - .02, z + .12, black, .008)             # the box
        b.box(X0 - .25, X0 - .13, y - .06, y + .06, z - .03, z - .02, kit.emissive('#ffe4c0', 5.0), .002)
        b.light((X0 - .19, y, z - .06), 14.0, (1.0, .72, .5), (.1, .1), 'AREA', to=(0, 0, -1))
    b.done(coll=c)


# ---------------------------------------------------------------- the hall, as the door shows it
def interior(c):
    m = M()
    b = kit.Build('center_hall')
    xi, yi0, yi1 = X0 + T, YN + T, YF - T
    for x in np.arange(xi, XP, .4):
        for y in np.arange(yi0, yi1, .4):
            b.box(x + .002, min(x + .4, XP) - .002, y + .002, min(y + .4, yi1) - .002, .14, .16, m['tile'], .002)
    for x in np.arange(XP + .15, XB - T, .5):
        b.box(x + .002, min(x + .5, XB - T) - .002, yi0, yi1, .14, .16, kit.concrete('#6a6a70', streaks=0), .002)
    b.box(xi, XB - T, yi0, yi1, Z_CEIL, Z_CEIL + .04, m['ceiling'], 0)
    panel = kit.emissive('#ffa878', 1.5)
    for y in (22.2, 23.6, 25.0):
        for x in (5.6, 7.4, 9.2):
            b.box(x, x + 1.2, y - .3, y + .3, Z_CEIL - .02, Z_CEIL, panel, .003)
    for x in (6.2, 9.6):
        b.light((x, YM, Z_CEIL - .1), 560.0, (1.0, .5, .3), (2.4, 3.0), 'AREA')
    b.light((5.8, 23.9, 2.3), 330.0, (1.0, .6, .4), .3, 'AREA', to=(1, .2, -.2))
    b.light((6.0, 24.9, 3.0), 150.0, (1.0, .62, .42), .3)
    # the walls' inner skins: warm peach over a red dado, a white rail; open at the openings

    def skin(axis, plane, lo, hi, z0, z1, cuts, mat, d):
        for (p0, p1, q0, q1) in rect_minus((lo, hi, z0, z1), cuts):
            if axis == 'x':
                b.box(p0, p1, *sorted((plane, plane + d)), q0, q1, mat, 0)
            else:
                b.box(*sorted((plane, plane + d)), p0, p1, q0, q1, mat, 0)
    cuts_a = [(EXIT[0], EXIT[1], 0, EXIT[2])] + [(a_, b_, 2.7, 3.4) for a_, b_ in ALLEY_WINS]
    cuts_f = [(a_, b_, .9, 2.8) for a_, b_ in FAR_WINS]
    cuts_x = [(DOOR[0], DOOR[1], 0, DOOR[2])]
    cuts_p = [(24.6, 25.5, 0, 2.2)]
    for (lo, hi, mat, d) in ((.94, Z_CEIL, m['peach'], .02), (.16, .9, m['red'], .03), (.9, .94, m['white'], .05)):
        skin('x', yi0, xi, XP, lo, hi, cuts_a, mat, d)
        skin('x', yi1, xi, XP, lo, hi, cuts_f, mat, -d)
        skin('y', xi, yi0, yi1, lo, hi, cuts_x, mat, d)
        skin('y', XP, yi0, yi1, lo, hi, cuts_p, mat, -d)
    for (p0, p1, q0, q1) in rect_minus((yi0, yi1, .15, Z_CEIL), cuts_p):
        b.box(XP, XP + .15, p0, p1, q0, q1, m['back'], 0)                        # the partition, its door
    # ---- the painting's display stand right behind the glass: dark red base, grey glass-fronted case with a card, red
    # rail, the blue screen over it (rows 600..632 of the door)
    # (its face toward the eye, -y, is what the painting draws frontally through the lower panes)
    sx0, sx1, sy0, sy1 = X0 + .10, X0 + .44, 25.0, 25.78
    f = sy0 - .004
    b.box(sx0, sx1, sy0, sy1, .16, .97, kit.painted_metal((880, 636, 890, 648)), .01)                  # the dark red base
    b.box(sx0, sx1, sy0, sy1, .97, 1.36, kit.enamel('#d8d0d4'), .01)                                  # the white case
    b.box(sx0 + .03, sx1 - .03, f - .004, f, 1.0, 1.33, kit.painted_metal('#9a8a90'), .002)          # its frame
    b.box(sx0 + .04, sx1 - .04, f - .006, f - .004, 1.02, 1.32, kit.emissive('#f4eee8', 1.2), .001)         # the white panel
    b.box(sx0 + .13, sx1 - .1, f - .008, f - .006, 1.06, 1.2, kit.enamel('#b8302c'), .001)           # a red card on it
    b.cyl((sx0 + .2, f - .008, 1.15), .035, .004, kit.enamel('#f0f0f0'), seg=20, axis='Y')
    b.cyl((sx0 + .2, f - .010, 1.15), .012, .004, kit.enamel('#3a8a4a'), seg=12, axis='Y')
    b.box(sx0 + .17, sx0 + .23, f - .0095, f - .009, 1.08, 1.1, kit.enamel('#e8c840'), .0005)
    b.box(sx0 - .02, sx1 + .02, sy0 - .02, sy1, 1.36, 1.51, kit.painted_metal(P_RAIL), .008)         # the red rail
    b.box(sx0 + .02, sx1 - .02, sy0 + .02, sy0 + .1, 1.51, 1.84, m['dark'], .006)                    # the screen's case
    b.box(sx0 + .035, sx1 - .035, sy0 + .015, sy0 + .02, 1.54, 1.80, kit.emissive(P_SCREEN, 4.0), .002)
    b.light((sx0 + .2, sy0 - .3, 1.65), 10.0, (.55, .8, 1.0), (.3, .25), 'AREA', to=(0, -1, 0))
    b.box(sx0 + .02, sx1 - .02, sy0 + .02, sy1 - .02, 1.33, 1.345, kit.emissive('#fff0e0', 4.0), .001)
    b.light((sx0 + .2, sy0 - .25, 1.2), 8.0, (1.0, .9, .8), (.3, .3), 'AREA', to=(0, -1, 0))
    b.light((sx1 + .4, 23.6, 1.2), 150.0, (1.0, .55, .36), (.6, .6), 'AREA', to=(0, 1, .1))
    # ---- the rest of the hall: the counter with its machine, shelves of goods, a bench, a rug
    cx0, cx1, cy0, cy1 = 8.4, 9.1, 22.4, 25.0
    b.box(cx0 + .05, cx1, cy0, cy1, .22, 1.0, m['red'], .01)
    b.box(cx0 + .12, cx1 - .05, cy0 + .05, cy1 - .05, .15, .22, m['dark'], .004)
    b.box(cx0 + .04, cx0 + .06, cy0 - .005, cy1 + .005, .72, .8, m['white'], .003)
    b.box(cx0 - .06, cx1 + .04, cy0 - .06, cy1 + .06, 1.0, 1.06, m['white'], .012)
    mx, my = cx0 + .3, 24.0
    b.box(mx - .22, mx + .22, my - .3, my + .3, 1.06, 1.16, m['white'], .02)
    for i in range(6):
        wy, wx = my - .2 + (i % 3) * .2, mx - .08 + (i // 3) * .16
        b.cyl((wx, wy, 1.14), .06, .03, kit.bare_metal('#4a4a56'), seg=20)
        bl = kit.xform((wx, wy, 1.19))
        b.lathe([(0, -.045), (.032, -.032), (.045, 0)], kit.enamel('#f0f0f0'), 16, m=bl)
        b.lathe([(.045, 0), (.032, .032), (0, .045)], kit.enamel('#d82a32'), 16, m=bl)
    b.box(mx + .16, mx + .26, my - .32, my + .32, 1.06, 1.55, m['red'], .03)
    b.box(mx + .155, mx + .16, my - .22, my + .22, 1.25, 1.48, kit.emissive('#8ad8ff', 2.0), .002)
    b.box(cx0 + .25, cx0 + .29, 22.8, 23.3, 1.2, 1.52, m['dark'], .006)
    b.box(cx0 + .245, cx0 + .25, 22.83, 23.27, 1.23, 1.49, kit.emissive('#a8c8ff', 1.5), .001)
    b.box(cx0 + .26, cx0 + .32, 23.0, 23.1, 1.06, 1.2, m['dark'], .004)
    b.box(XP - .06, XP - .04, 22.3, 24.5, 1.3, 3.4, m['red'], .006)
    b.lathe([(0, 0), (.3, 0), (.3, .006), (0, .006)], m['white'], 40, axis='X', m=kit.xform((XP - .07, 23.4, 2.75)))
    r = kit.rng('goods')
    pal = ['#d8403a', '#f0c040', '#5090d8', '#f0f0e8', '#78c078', '#f08c3c', '#b070c8']

    def shelves(x0, x1, y0, y1, levels, pal=pal):
        top = levels[-1] + .45
        along_x = x1 - x0 > y1 - y0
        ends = ((x0, x0 + .03, y0, y1), (x1 - .03, x1, y0, y1)) if along_x else ((x0, x1, y0, y0 + .03), (x0, x1, y1 - .03, y1))
        for e in ends:
            b.box(*e, .16, top, m['wood'], .004)
        for z in levels + [top - .03]:
            b.box(x0, x1, y0, y1, z, z + .03, m['wood'], .004)
        lo, hi = (x0, x1) if along_x else (y0, y1)
        for z in levels:
            p = lo + .06
            while p < hi - .15:
                w, h = r.uniform(.08, .2), r.uniform(.1, .3)
                mt = kit.plastic(r.choice(pal))
                if r.random() < .25:
                    rr = min(w, h) / 2
                    q = (p + rr, (y0 + y1) / 2, z + .03 + rr) if along_x else ((x0 + x1) / 2, p + rr, z + .03 + rr)
                    b.lathe([(0, -rr), (rr * .7, -rr * .7), (rr, 0), (rr * .7, rr * .7), (0, rr)], mt, 16, m=kit.xform(q))
                    p += 2 * rr + .03
                else:
                    if along_x:
                        b.box(p, p + w, y0 + .05, y1 - .05, z + .03, z + .03 + h, mt, .006)
                    else:
                        b.box(x0 + .05, x1 - .05, p, p + w, z + .03, z + .03 + h, mt, .006)
                    p += w + .02
    shelves(6.3, 8.0, yi0 + .02, yi0 + .45, [.2, .75, 1.3, 1.85])
    shelves(5.0, 6.3, yi1 - .4, yi1 - .02, [.25, .8, 1.35, 1.9],          # by the door: what the lower panes show (warm)
            pal=['#e88070', '#f0d8c8', '#d85048', '#f4b090', '#c83c40'])
    shelves(9.95, 10.9, yi1 - .45, yi1 - .02, [.2, .75, 1.3, 1.85])
    shelves(XP - .4, XP - .08, 22.3, 24.3, [.25, .9])
    b.box(8.2, 9.8, yi0 + .15, yi0 + .55, .42, .47, m['wood'], .006)
    b.box(8.2, 9.8, yi0 + .12, yi0 + .16, .55, .85, m['wood'], .006)
    for x in (8.25, 9.7):
        b.box(x, x + .04, yi0 + .15, yi0 + .55, .16, .42, m['grey'], .003)
    b.box(8.25, 9.75, yi0 + .18, yi0 + .52, .47, .53, kit.fabric('#c83c48'), .02)
    b.box(6.0, 7.8, 22.6, 24.9, .16, .175, kit.fabric('#a83a48'), .004)
    # the back room: shelving, a desk, its lamp
    for i in range(3):
        z = .3 + i * .6
        b.box(XB - .7, XB - T - .02, YN + .4, 23.6, z, z + .04, m['grey'], .004)
    b.box(12.0, 13.2, 24.4, 25.4, .75, .79, m['wood'], .006)
    for (x, y) in ((12.05, 24.45), (13.1, 24.45), (12.05, 25.3), (13.1, 25.3)):
        b.box(x, x + .05, y, y + .05, .16, .75, m['grey'], .003)
    b.light((12.8, 23.7, Z_CEIL - .1), 90.0, (1.0, .9, .8), .8, 'AREA')
    b.done(coll=c)
    for i in range(3):
        for k in range(4):
            kit.carton(.3, .34, .24 + .04 * (k % 2), colour='#b08850', at=(XB - .52, YN + .7 + k * .5, .34 + i * .6), face='-X',
                       seed=i * 4 + k, coll=c)
    kit.potted_plant(.9, .17, at=(5.45, 25.45, .16), seed=1, coll=c)
    kit.potted_plant(1.0, .18, kind='tall', at=(10.6, 25.3, .16), seed=2, coll=c)


# ---------------------------------------------------------------- the sides, the back, the roof
def sides(c):
    m = M()
    # the cross street: two display windows, a round emblem over them lit by a little lamp
    for i, (a, b_) in enumerate(FAR_WINS):
        kit.window(b_ - a, 1.9, 2, 1, frame=m['alu'], glass_mat=m['glass'], at=((a + b_) / 2, YF, .9), face='+Y', coll=c,
                   name='center_far_window_%d' % i)
    b = kit.Build('center_emblem')
    Te = kit.xform((9.0, YF + .02, 3.6))
    disc = [(0, 0), (.42, 0), (.42, .05), (0, .05)]
    ring = [(0, 0), (.425, 0), (.425, .055), (0, .055)]
    b.lathe(disc, kit.enamel('#c82c3a'), 48, axis='Y', m=Te, arc=(-84, 84))
    b.lathe(disc, kit.enamel('#ece8e2'), 48, axis='Y', m=Te, arc=(96, 264))
    b.lathe(ring, kit.enamel('#1e1e2e'), 6, axis='Y', m=Te, arc=(84, 96))
    b.lathe(ring, kit.enamel('#1e1e2e'), 6, axis='Y', m=Te, arc=(264, 276))
    b.cyl((9.0, YF + .02, 3.6), .14, .07, kit.enamel('#1e1e2e'), seg=40, axis='Y')
    b.cyl((9.0, YF + .02, 3.6), .09, .085, kit.enamel('#ece8e2'), seg=40, axis='Y')
    b.done(coll=c)
    kit.wall_lamp('cone', at=(9.0, YF, 4.22), face='+Y', coll=c)
    # the alley: the steel exit door, its sign, a bulkhead light, the high windows, an AC unit, a meter, a vent, downpipes
    kit.wooden_door(EXIT[1] - EXIT[0], EXIT[2] - .15, mat=kit.painted_metal(kit.albedo(P_SIDE, .6), wear=.4), style='boards',
                    at=((EXIT[0] + EXIT[1]) / 2, YN, .15), face='-Y', coll=c, name='center_exit_door')
    kit.step(EXIT[1] - EXIT[0] + .2, .34, .15, mat=m['base'], at=((EXIT[0] + EXIT[1]) / 2, YN, 0), face='-Y', coll=c)
    kit.sign_box(.32, .14, .07, face_mat=kit.emissive(P_EXIT, 1.0), text_='非常口', text_mat='#f0fff4', text_h=.07,
                 at=(5.29, YN, 2.37), face='-Y', coll=c, name='center_exit_sign')
    b = kit.Build('center_exit_glow')
    b.light((5.29, YN - .25, 2.37), 10.0, (.25, 1.0, .55), (.35, .2), 'AREA', to=(0, -1, -.6))
    b.light((5.29, YN - .06, 2.2), 3.0, (.25, 1.0, .55), .05)
    b.box(5.1, 5.48, YN - .01, YN, 2.27, 2.47, m['steel'], .002)                                  # its wall plate
    b.done(coll=c)
    for i, (a, b_) in enumerate(ALLEY_WINS):
        kit.window(b_ - a, .7, 2, 1, frame=m['alu'], glass_mat=m['frost'],
                   at=((a + b_) / 2, YN, 2.7), face='-Y', coll=c, name='center_alley_window_%d' % i)
    kit.ac_unit(at=(12.6, YN, 1.5), face='-Y', coll=c)
    kit.electric_meter(at=(10.7, YN, 1.5), face='-Y', coll=c)
    kit.vent(at=(11.3, YN, 3.6), face='-Y', coll=c)
    dp = [[(0, -.08, .12), (0, -.08, Z_BAND0 - .15), (0, -.08, Z_BAND0 + .1), (0, .1, Z_ROOF + .06)]]
    for x in (9.7, 13.9):
        kit.pipes(dp, r=.045, mat=m['steel'], at=(x, YN, 0), face='-Y', coll=c)
    # the back: the staff door under a small canopy, its light, a window, the meter board, bins, crates, a plant
    yd = (BACK_DOOR[0] + BACK_DOOR[1]) / 2
    kit.wooden_door(BACK_DOOR[1] - BACK_DOOR[0], BACK_DOOR[2] - .15, mat=kit.painted_metal('#8a8c98', wear=.4), style='panel',
                    at=(XB, yd, .15), face='+X', coll=c, name='center_staff_door')
    kit.step(1.1, .4, .15, mat=m['base'], at=(XB, yd, 0), face='+X', coll=c)
    kit.wall_lamp('bell', at=(XB, yd, 2.45), face='+X', coll=c)
    kit.window(1.0, .8, 2, 1, frame=m['alu'], glass_mat=m['frost'], at=(XB, 24.8, 1.4), face='+X', coll=c)
    b = kit.Build('center_back_things')
    b.box(XB, XB + .7, BACK_DOOR[0] - .3, BACK_DOOR[1] + .3, BACK_DOOR[2] + .25, BACK_DOOR[2] + .3, m['steel'], .004)
    for y in (BACK_DOOR[0] - .25, BACK_DOOR[1] + .25):
        b.tube([(XB, y, BACK_DOOR[2] + .75), (XB + .68, y, BACK_DOOR[2] + .3)], .01, m['steel'], 8)
    b.box(XB, XB + .18, 23.5, 24.0, 1.0, 1.8, kit.painted_metal('#c8c8c4', wear=.4), .008)
    b.tube([(XB + .08, 23.75, 1.8), (XB + .08, 23.75, Z_BAND0 - .05)], .025, m['steel'], 10)
    for k, col in enumerate(('#3c5a7a', '#3c6a46')):
        y = 24.15 + k * .75
        bm = kit.plastic(col)
        b.box(XB + .2, XB + .9, y - .3, y + .3, .08, 1.0, bm, .02)
        b.box(XB + .18, XB + .95, y - .32, y + .32, 1.0, 1.06, bm, .015)
        for s in (-1, 1):
            b.cyl((XB + .25, y + s * .26 - .025, .1), .1, .05, kit.rubber('#1a1a1c'), seg=16, axis='Y')
    b.done(coll=c)
    kit.crate(kind='plastic', at=(XB + .35, 25.75, 0), face='+X', coll=c)
    kit.crate(kind='plastic', at=(XB + .35, 25.75, .28), face='+X', seed=2, coll=c)
    kit.crate(kind='plastic', mat='#c8a83c', at=(XB + .9, 25.7, 0), face='+X', seed=3, coll=c)
    kit.potted_plant(.8, .15, at=(XB + .4, 21.85, 0), seed=4, coll=c)
    kit.pipes(dp, r=.045, mat=m['steel'], at=(XB, 25.5, 0), face='+X', coll=c)
    # the roof: two AC units on a frame, vent stacks, a hatch, a duct
    z = Z_ROOF + .025
    b = kit.Build('center_roof_things')
    for x in (10.4, 11.4):
        b.box(x, x + .08, 22.2, 25.4, z, z + .22, m['steel'], .004)
    for y in (22.2, 25.3):
        b.box(10.3, 11.6, y, y + .08, z + .22, z + .28, m['steel'], .004)
    b.box(11.5, 13.6, 22.6, 22.78, z, z + .12, kit.painted_metal('#c8c8c4'), .006)
    for (x, y, h) in ((7.6, 24.9, .55), (8.2, 25.2, .7), (12.9, 25.0, .55)):
        b.cyl((x, y, z), .12, .05, m['dark'], seg=20)
        b.cyl((x, y, z), .06, h, m['steel'], seg=20)
        b.lathe([(0, 0), (.13, 0), (.02, .07), (0, .07)], m['steel'], 20, m=kit.xform((x, y, z + h + .04)))
    b.tube([(11.5, 22.7, z + .06), (11.9, 22.7, z + .06), (11.9, 22.0, z + .06), (X0 + .5, 22.0, z + .06)], .02, m['steel'], 8)
    for x in (10.4, 11.4):
        for y in (22.2, 25.35):
            b.box(x - .06, x + .14, y - .06, y + .1, z - .01, z + .01, m['dark'], .002)            # the frame's pads
    for (x, y) in ((9.7, YN + .3), (13.9, YN + .3), (XB - .3, 25.5)):
        b.cyl((x, y, z - .01), .09, .02, m['dark'], seg=16)                                   # the roof drains
    b.box(12.7, 13.6, 23.0, 23.9, z, z + .3, m['dark'], .008)
    b.box(12.66, 13.64, 22.96, 23.94, z + .3, z + .36, m['steel'], .008)
    b.done(coll=c)
    for y in (22.8, 24.3):
        kit.ac_unit(.95, .7, .34, stand='feet', at=(10.62, y, z + .28), face='-X', coll=c)


def build():
    c = bpy.data.collections.new('center')
    bpy.context.scene.collection.children.link(c)
    shell(c)
    storefront(c)
    awning(c)
    ball_sign(c)
    lamps(c)
    interior(c)
    sides(c)
    return c


def street_context():
    """for the painting's shot only (not of the part, not exported): dark stand-ins for what the door's glass mirrors and
    what stands behind the Center in the painting: the left side's fronts across the street, the end house beyond"""
    b = kit.Build('context_street')
    dark = kit.plaster('#1c1c2c', streaks=0, splash=0)
    b.box(-12.0, kit.XL, 0.0, 40.0, 0, 7.0, dark, 0)
    b.box(-6.0, 7.0, 28.0, 34.0, 0, 9.0, dark, 0)
    return b.done()


# ---------------------------------------------------------------- the stills
def interior_png(out):
    """each opening of the painting x4 beside the same box of the render"""
    a = kit.read_png(os.path.join(out, 'front.png'))
    p = kit.poster()
    rows = []
    for nm, (x0, y0, x1, y1) in OPENINGS.items():
        q = np.concatenate([a[y0:y1, x0:x1], np.ones((y1 - y0, 3, 3), np.float32), p[y0:y1, x0:x1]], 1)
        rows.append(q.repeat(4, 0).repeat(4, 1))
    kit.write_png(os.path.join(out, 'interior.png'), np.concatenate(rows, 0))


def views_png(c, out, preview=True):
    """eight angles round the building, the last from above"""
    lo, hi = kit.bounds(c)
    ctr = (lo + hi) / 2
    R = 17.0
    tiles = []
    for deg, up in ((200, 2.0), (245, 3.0), (290, 2.5), (335, 3.0), (20, 3.0), (65, 2.5), (110, 3.5), (0, 99)):
        a = math.radians(deg)
        if up > 50:
            eye, lens = (ctr.x - 1.0, ctr.y - .5, ctr.z + 24.0), 35
        else:
            eye, lens = (ctr.x + R * math.cos(a), ctr.y + R * math.sin(a), ctr.z + up), 30
        kit.shot(os.path.join(out, '_v.png'), kit.view_camera(eye, (ctr.x, ctr.y, ctr.z - .4), lens), (640, 400), 1.0,
                 preview=preview)
        tiles.append(kit.read_png(os.path.join(out, '_v.png')))
    os.remove(os.path.join(out, '_v.png'))
    rows = [np.concatenate(tiles[k:k + 4], 1) for k in (0, 4)]
    kit.write_png(os.path.join(out, 'views.png'), np.concatenate(rows, 0))


if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    val = lambda f, d=None: a[a.index(f) + 1] if f in a else d
    out = val('--out', os.path.join(ROOT, 'tools', 'world', 'proofs', 'center'))
    preview = '--preview' in a
    only = set((val('--only') or 'front,interior,close,back,views').split(','))
    kit.new_scene()
    kit.painting_camera()
    kit.evening_light()
    kit.paving(26.0, 12.0, at=(kit.KERB, 17.0, 0), face='-X')
    kit.road(60, 60, at=(0, 20, 0))
    part = build()
    kit.export_glb(part, os.path.join(ROOT, 'assets', 'world_parts', 'center.glb'))
    if 'front' in only:
        ctx = street_context()
        kit.render_proofs(part, out, BOX, preview=preview, only={'front'}, face='-X')
        bpy.data.objects.remove(ctx)
    std = {k for k in only if k in ('close', 'back')}
    if std:
        kit.render_proofs(part, out, BOX, preview=preview, only=std, face='-X')
    if 'interior' in only and os.path.exists(os.path.join(out, 'front.png')):
        interior_png(out)
    if 'views' in only:
        views_png(part, out, preview)
    if '--orbit' in a:
        kit.render_proofs(part, out, BOX, preview=True, only={'orbit'}, face='-X', orbit_fps=10, orbit_scale=2 / 3)
    if 'front' in only:
        for nm, box in (('side', P_SIDE), ('front', P_FRONT), ('band', P_BAND), ('awning', P_AWNING), ('coping', P_COPING),
                        ('base', P_BASE), ('door glow', P_GLOW), ('screen', P_SCREEN), ('ball red', P_BALL_RED)):
            print(nm, end=': ')
            kit.check_exposure(os.path.join(out, 'front.png'), box)
