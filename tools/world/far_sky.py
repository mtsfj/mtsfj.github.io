"""The far sky: the dusk dome, the crescent moon, the stars, the great pagoda left of Fuji (3 km) and the ruined monolith right
of it (4 km), both on their crags and both dissolving in the evening haze as painted.

    blender -b --factory-startup -P tools/world/far_sky.py -- --render DIR [--only front,close,...]
    blender -b --factory-startup -P tools/world/far_sky.py -- --glb

Sizes are read on the poster: a pixel is 3.13 m at the pagoda, 4.17 m at the monolith. The haze is real: it hides the crags
from the painting's eye and thins out as one comes near.
"""
import os
import sys
import math
import numpy as np
import bpy
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import far_common as fc
from far_common import _h, noise2, fbm2, smooth, lin, rgba, em, glow
from far_city import Build, WALL, TILE, LIT

D_PAG, D_MONO, D_MOON = 3000.0, 4000.0, 28500.0
PX, MX = D_PAG / fc.F, D_MONO / fc.F
PAG_X, MONO_X = (457.3 - fc.CX) * PX, (775.5 - fc.CX) * MX
ZP = lambda row: fc.EYE + (fc.CY - row) * PX     # a row's height at the pagoda
ZM = lambda row: fc.EYE + (fc.CY - row) * MX


# ---------------------------------------------------------------- the moon, the stars
GLOW = em((117, 70, 104)) - em((103, 60, 96))    # what the crescent adds to the sky behind it


SHADE = [(40, 566), (43, 562), (48, 557), (52, 553.5), (57, 549), (62, 546.8), (68, 546), (74, 545.5), (77, 546.5), (79, 551), (84, 552.5), (92, 553.5), (96, 556), (101, 558), (105, 563), (110, 566), (114, 565.5), (121, 564.5), (126, 567), (130, 570)]      # (row, column)


def moon(col):
    """a whole sphere; only the crescent the painter left is lit"""
    c = Vector(fc.at(577.0, 87.0, 1.0)) - Vector((0, 0, fc.EYE)); c = c.normalized() * D_MOON
    r = 45.5 / fc.F * c.y                                                 # (a little over his circle, which trims it)
    bm_v, bm_f = sphere(*((160, 80) if fc.PLAIN else (420, 210))); n = c.normalized(); m, q = fc.material('far_moon')
    ob = fc.mesh('far_moon', bm_v * r + np.array(c) + (0, 0, fc.EYE), bm_f, col)
    # where his light stops, by row; its seas; its upper horn bluish and thin; the dark side barely guessed
    co, ro = fc.seen(bm_v * r + np.array(c) + (0, 0, fc.EYE)); e = np.array(SHADE, float)
    rag = 1.3 * (fbm2(co / 2.4, ro / 2.4, 5, 0, 3) - .5); k = smooth(1.3, -1.1, co - np.interp(ro, e[:, 0], e[:, 1]) + rag) * smooth(44.7, 43.5, np.hypot(co - 577, ro - 87)) * smooth(41, 47, ro) * smooth(131, 128.5, ro)
    sea = sum(d_ * np.exp(-(((co - x) / a) ** 2 + ((ro - y) / b) ** 2)) for x, y, a, b, d_ in ((551, 89, 2.2, 3.4, .55), (546.5, 77, 1.8, 1.6, .7), (549, 97, 3.5, 5, .22), (543, 64, 2, 3, .25), (554, 104, 3, 3, .25), (541, 90, 2.5, 6, .16), (558, 117, 4, 2.6, .18)))
    k = k * np.clip(1 - sea, .2, 1) * (.86 + .5 * (fbm2(co / 5, ro / 5, 6, 0, 4) - .5)); k = (.94 * k + .07) * (bm_v @ np.array(n) < 0)
    tint = np.stack([np.interp(ro, [44, 62, 80, 128], v) for v in np.stack([em((105, 72, 115)) - em((92, 56, 98)), em((112, 74, 112)) - em((96, 57, 96)), GLOW, GLOW], 1)], 1) * k[:, None]
    fc.set_value(ob, k, 'moon'); fc.set_colour(ob, tint if not fc.PLAIN else tint + fc.sky_colour(np.tile(np.array(c), (len(k), 1)) + bm_v * r))
    tr = q.new('ShaderNodeBsdfTransparent'); a = q.new('ShaderNodeAddShader')
    q.t.links.new(tr.outputs[0], a.inputs[0]); q.t.links.new(q.emit(q.attr('Col'), 1.0), a.inputs[1]); q.out(a.outputs[0])
    ob.data.materials.append(m); ob['kind'] = 'backdrop'; quiet(ob)
    return ob


def sphere(nu, nv):
    v = [(math.sin(math.pi * j / nv) * math.cos(2 * math.pi * i / nu), math.sin(math.pi * j / nv) * math.sin(2 * math.pi * i / nu), math.cos(math.pi * j / nv)) for j in range(nv + 1) for i in range(nu)]
    f = [(j * nu + i, (j + 1) * nu + i, (j + 1) * nu + (i + 1) % nu, j * nu + (i + 1) % nu) for j in range(nv) for i in range(nu)]
    return np.array(v), f


STARS = [(711, 78, .75), (806, 79, 1.15), (744, 82, .75), (648, 88, 1), (729, 95, .85), (686, 101, 1.1), (871, 86, .8), (840, 109, .95), (781, 134, .85),
         (667, 139, .75), (631, 150, .9), (566, 160, 1), (826, 160, .9), (713, 167, .85), (601, 183, .7), (757, 184, -0.8), (588, 76, .22)]


def stars(col):
    """the painted ones where they are (each a point and its four faint rays), others over the rest of the sky"""
    rng = np.random.default_rng(4); L = []
    for x, y, k in STARS:
        d = np.array(fc.at(x + 0.5, y + 0.5, 1.0)) - (0, 0, fc.EYE); L.append((d, abs(k), k < 0))
    while len(L) < 620:
        d = rng.normal(size=3); d /= np.linalg.norm(d)
        if d[2] < 0.20 or rng.random() > smooth(0.15, 0.75, d[2]):
            continue
        c, r = fc.seen(d * 100 + (0, 0, fc.EYE)) if d[1] > 0.01 else (9e9, 9e9)
        if d[1] > 0 and -60 < c < 1516 and -40 < r:
            continue
        L.append((d, rng.choice([.35, .5, .7, 1.0], p=[.4, .3, .2, .1]), rng.random() < 0.12))
    v, f, cc = [], [], []
    for d, k, warm in L:
        front = d[1] > 0.3 * np.linalg.norm(d); d = d / np.linalg.norm(d); R = 29000.0
        s = np.cross(d, (0, 0, 1)); s /= np.linalg.norm(s); u = np.cross(s, d); px = R / fc.F * 0.74
        w = em((255, 206, 160)) if warm else em((255, 226, 250))
        def quad(a, b, h, c):
            i = len(v); o = d * R + s * a + u * b
            v.extend([o - s * h - u * h, o + s * h - u * h, o + s * h + u * h, o - s * h + u * h]); f.append((i, i + 1, i + 2, i + 3)); cc.extend([c] * 4)
        sky = fc.sky_colour(d[None])[0]
        quad(0, 0, px * 0.5, sky + (w - sky) * min(1, k) ** 1.5 * 0.72)
        for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            quad(a * px, b * px, px * 0.5, sky + (w - sky) * 0.05 * k)
    ob = fc.mesh('far_stars', np.array(v) + (0, 0, fc.EYE), f, col, False); fc.set_colour(ob, np.array(cc))
    m, n = fc.material('far_stars'); n.out(n.emit(n.attr('Col'))); ob.data.materials.append(m); ob['kind'] = 'backdrop'; quiet(ob)
    return ob


def quiet(ob):
    for k in ('visible_shadow', 'visible_diffuse', 'visible_glossy'):
        setattr(ob, k, False)


# ---------------------------------------------------------------- the haze over the two
def dissolve(n, s, z0, z1, tint, dusk, c):
    """a veil of the sky's own colour with the distance; and below z1 the thing is lost in the haze (gone at z0)"""
    g = n.new('ShaderNodeNewGeometry'); z = n.sep(g.outputs['Position'])[2]; d = fc.distance(n)
    far = n.smooth(2000.0, 2850.0, d); sky = fc.sky_of(n, fc.view_dir(n))
    here = n.smooth(900.0, 300.0, n.math('ABSOLUTE', n.math('SUBTRACT', n.sep(g.outputs['Position'])[1], n.math('MULTIPLY', n.sep(fc.view_dir(n))[1], d))))
    air = far; far = n.math('MULTIPLY', far, here)                         # (that thick veil is what the painting's eye sees; elsewhere, plain air)
    lost = n.math('MULTIPLY', n.math('SUBTRACT', 1.0, n.math('DIVIDE', n.math('SUBTRACT', z, z0), z1 - z0), clamp=True), far)
    grey = n.new('ShaderNodeRGBToBW'); n.put(grey.inputs[0], c); w = n.math('MULTIPLY_ADD', n.math('POWER', n.math('MINIMUM', grey.outputs[0], 0.6), 0.6), 2.1, 0.30)
    con = 0.45 if dusk[0] > 160 else 1.0; w = n.math('MULTIPLY_ADD', w, con, 0.98 * (1 - con))          # (the farther one softer)
    dark = n.mix(1.0, glow(dusk), n.comb(w, w, w), 'MULTIPLY')                    # (its stones and boards still show through the air)
    lost = n.math('MULTIPLY', n.math('ADD', lost, n.math('MULTIPLY', n.math('SUBTRACT', n.noise(g.outputs['Position'], 0.011, 3, 0.55), 0.5), n.math('MULTIPLY', n.math('MULTIPLY', n.smooth(0.02, 0.35, lost), n.smooth(1.0, 0.70, lost)), 0.20))), far, clamp=True)      # in slow uneven wisps
    # the painter's own steps from the dark wood to the sky
    veil = n.mix(n.smooth(0.0, 0.72, lost), dark, n.mix(here, n.mix(0.5, dark, sky), n.mix(0.45, glow((192, 74, 82)), n.mix(1.0, glow((192, 74, 82)), n.comb(w, w, w), 'MULTIPLY')))); veil = n.mix(n.smooth(0.30, 1.0, lost), veil, sky)
    f = n.math('MAXIMUM', n.math('MULTIPLY', far, tint), n.smooth(-0.30, 0.92, lost)); f = n.math('MULTIPLY', f, far)
    s = n.mixs(n.math('MULTIPLY', n.math('SUBTRACT', 1.0, here), n.math('MULTIPLY', n.smooth(450.0, 2900.0, d), 0.62)), s, n.emit(glow((142, 88, 104))))
    s = n.mixs(f, s, n.emit(veil))
    under = n.math('MULTIPLY', n.smooth(z0 + (z1 - z0) * 0.40, z0 + (z1 - z0) * 0.12, z), n.math('GREATER_THAN', far, 0.98))       # lost in the haze: what is behind shows (Fuji's ridge)
    if dusk[0] > 160:                                                     # the ruin's foot stops where Fuji's ridge passes before it
        px, _, pz = n.sep(g.outputs['Position']); zr = n.math('MULTIPLY_ADD', n.math('SUBTRACT', px, (756 - fc.CX) * D_MONO / fc.F), -0.46, ZM(346.2))
        under = n.math('MAXIMUM', under, n.math('MULTIPLY', n.smooth(5.0, -3.0, n.math('SUBTRACT', pz, zr)), n.math('GREATER_THAN', far, 0.98)))
    rim = n.attr('rim', 'Fac'); under = n.math('MAXIMUM', n.math('MAXIMUM', under, n.smooth(0.62, 0.97, lost)), rim)                              # and the skirt's edge melts into the mist
    return n.mixs(under, s, n.new('ShaderNodeBsdfTransparent').outputs[0])


def materials(z0, z1, tint, name, dusk):
    out = []
    for k in ('wall', 'tile', 'lit'):
        m, n = fc.material('%s_%s' % (name, k)); c = n.attr('Col'); p = n.new('ShaderNodeTexCoord').outputs['Object']
        if k == 'lit':
            s = n.emit(c, n.math('SUBTRACT', 1.0, n.math('MULTIPLY', n.smooth(1500.0, 2700.0, fc.distance(n)), 0.85)))
        else:
            g = n.noise(p, 0.16, 6, 0.68); g2 = n.noise(p, 0.9, 3, 0.6)
            if k != 'tile':
                c = n.mix(1.0, c, n.ramp(g, [(0.30, (120, 108, 130)), (0.52, (222, 208, 212)), (0.70, (255, 250, 246))]), 'MULTIPLY')
                c = n.mix(1.0, c, n.ramp(g2, [(0.35, (176, 170, 184)), (0.6, (255, 255, 255))]), 'MULTIPLY')
            if k == 'tile':                                               # tile over tile, down the slope
                f = n.math('FRACT', n.math('MULTIPLY', n.sep(p)[2], 1 / (PX * 0.62))); f = n.math('MULTIPLY_ADD', n.smooth(0.0, 0.30, f), 0.65, 0.42); c = n.mix(1.0, c, n.comb(f, f, f), 'MULTIPLY')
                w = n.new('ShaderNodeTexWhiteNoise'); n.put(w.inputs[0], n.vmath('FLOOR', n.vmath('MULTIPLY', p, (1 / (PX * 1.15), 1 / (PX * 1.15), 1 / (PX * .62))))); c = n.mix(1.0, c, n.ramp(w.outputs[0], [(0.0, (206, 198, 208)), (0.5, (230, 224, 230)), (0.95, (250, 246, 244)), (1.0, (255, 232, 216))]), 'MULTIPLY')      # no two tiles fired alike
                mo = n.math('SUBTRACT', n.math('MULTIPLY', n.noise(p, 0.05, 4, 0.7), 1.5), n.math('MULTIPLY', n.sep(w.outputs[1])[1], 0.22)); rain = n.noise(n.vmath('MULTIPLY', p, (0.55, 0.55, 0.05)), 1.0, 5, 0.7); c = n.mix(1.0, c, n.ramp(rain, [(0.30, (150, 138, 156)), (0.48, (226, 220, 226)), (0.66, (255, 255, 255))]), 'MULTIPLY'); c = n.mix(n.math('MULTIPLY', n.smooth(0.52, 0.74, mo), 0.45), c, rgba((112, 106, 96)))      # moss, tile by tile
            else:                                                         # the grain, streaks of weather
                f = n.noise(n.vmath('MULTIPLY', p, (1.1, 1.1, 0.12)), 0.9, 5, 0.72); c = n.mix(1.0, c, n.ramp(f, [(0.30, (138, 126, 140)), (0.66, (255, 252, 250))]), 'MULTIPLY')
            b = n.new('ShaderNodeBsdfPrincipled'); n.put(b.inputs['Base Color'], c); b.inputs['Roughness'].default_value = 0.8 if k == 'wall' else 0.55
            u = n.new('ShaderNodeBump'); u.inputs['Strength'].default_value = 0.5; u.inputs['Distance'].default_value = 1.2; n.put(u.inputs['Height'], g); n.put(b.inputs['Normal'], u.outputs[0])
            s = b.outputs[0]
        n.out(dissolve(n, s, z0, z1, tint, dusk, c)); out.append(m)
    return out


# ---------------------------------------------------------------- the pagoda
TIPS = [188.0, 210.6, 233.6, 256.8, 280.6, 303.6, 326.0, 348.5, 371.5]    # the rows of its roofs' corners; the last two under the haze
HALF = [30.2, 30.4, 30.8, 31.0, 32.4, 32.6, 33.0, 35.0, 37.5]             # half the width between two corners


def pagoda(col):
    rng = np.random.default_rng(3); B = Build(); S = PX; Q = math.sqrt(0.5)
    wood, dark, red, tile = lin((176, 98, 100)), lin((98, 54, 68)), lin((200, 86, 82)), lin((134, 88, 110))
    body = 19.6 * Q                                                       # half a side of its body, in px
    # the corner towards us is nearer: seen from below it shows higher. Rows are those of the two side corners, at the axis' depth.
    for i, (tip, hw) in enumerate(zip(TIPS, HALF)):
        e = hw * Q; z = ZP(tip) / S; zt = z + 9.6; top_h = (body + 1.4 if i else 3.6); lift = 1.7; rise = 9.6 if i else 13.5
        zb = (ZP(TIPS[i + 1]) / S + 9.6 - 0.4) if i + 1 < len(TIPS) else z - 14.5                       # this storey's floor
        prof = lambda v: v ** (1.35 if i else 1.55)
        def pt(side, u, v, h=0.0, _e=e, _t=top_h, _z=z, _r=rise):
            a = _e + (_t - _e) * v; zz = _z - lift + _r * prof(v) + (lift * abs(u) ** 2.6) * (1 - v) ** 1.6 + h
            flare = 1 + 0.035 * abs(u) ** 4 * (1 - v)
            x, y = u * a * flare, -a * (1 + 0.02 * abs(u) ** 4 * (1 - v)); c, s = [(1, 0), (0, 1), (-1, 0), (0, -1)][side]
            return np.array([x * c - y * s, x * s + y * c, zz]) * S
        nu, nv = 14, 7; us = np.linspace(-1, 1, nu + 1); vs = np.linspace(0, 1, nv + 1)
        wear = rng.uniform(.82, 1.16); tile_, wood_, red_ = tile, wood, red; tile, wood, red = tile * rng.uniform(.82, 1.2), wood * wear, red * rng.uniform(.8, 1.15)     # (each storey has its own weather)
        for sd in range(4):
            for a in range(nu):
                for b in range(nv):
                    q = [pt(sd, us[a], vs[b]), pt(sd, us[a + 1], vs[b]), pt(sd, us[a + 1], vs[b + 1]), pt(sd, us[a], vs[b + 1])]
                    B.face(q, TILE, tile * (0.72 + 0.25 * b / nv))
                    if b < 6:                                             # the soffit, a little lower
                        q = [pt(sd, us[a], vs[b], -0.55 - b * 0.55), pt(sd, us[a], vs[b + 1], -0.55 - (b + 1) * 0.55), pt(sd, us[a + 1], vs[b + 1], -0.55 - (b + 1) * 0.55), pt(sd, us[a + 1], vs[b], -0.55 - b * 0.55)]
                        B.face(q, WALL, lin((150, 78, 74)) * .9)
                B.face([pt(sd, us[a], 0, -0.55), pt(sd, us[a + 1], 0, -0.55), pt(sd, us[a + 1], 0, 0.12), pt(sd, us[a], 0, 0.12)], WALL, lin((222, 128, 116)))   # the eave's board
            nr = 20 if fc.PLAIN else 34                                                       # rows of round tiles, running down
            for a in range(nr + 1):
                u0 = -0.985 + 1.97 * a / nr; prev = None
                e0 = pt(sd, u0, 0.0); od = np.array([[0, -1, 0], [1, 0, 0], [0, 1, 0], [-1, 0, 0]][sd], float); td = np.array([[1, 0, 0], [0, 1, 0], [-1, 0, 0], [0, -1, 0]][sd], float)
                if rng.random() > .07:                                    # (some lost)
                    B.face([e0 + od * .16 * S + td * .36 * S * math.cos(q) + np.array([0, 0, .08 * S + .36 * S * math.sin(q)]) for q in np.linspace(0, 2 * math.pi, 9)[:-1]], TILE, tile * 1.7)      # its round end
                for b in np.linspace(0, 1, 7):
                    c = pt(sd, u0, b); w = 0.24 * S * (1 - 0.35 * b); t = np.array([[1, 0, 0], [0, 1, 0], [-1, 0, 0], [0, -1, 0]][sd], float)
                    cur = (c - t * w, c + (0, 0, 0.34 * S), c + t * w)
                    if prev and rng.random() > .012:                      # (a few slipped and lost)
                        k = rng.uniform(.86, 1.14) * tile * (0.95 + 0.5 * (a % 2 == 0) * 0.3)
                        B.face([prev[0], prev[1], cur[1], cur[0]], TILE, k); B.face([prev[1], prev[2], cur[2], cur[1]], TILE, k)
                    prev = cur
            for a in range(23):                                           # two rows of rafters under the eave
                u0 = -0.94 + 1.88 * a / 22
                B.beam(pt(sd, u0, 0.03, -1.0), pt(sd, u0, 0.50, -3.7), 0.42 * S, 0.40 * S, WALL, wood * 0.8)
            prev = None                                                   # the hip's ridge, its demon tile and its little horn
            for b in np.linspace(-0.03, 1, 9):
                c = pt(sd, 1.0, max(b, 0)) + (0, 0, 0.15 * S)
                if b < 0:
                    o = np.array(c[:2]) / np.linalg.norm(c[:2]); c = c + np.array([o[0], o[1], 0.45]) * S * 1.0
                if prev is not None:
                    B.beam(prev, c, 0.95 * S, 0.85 * S, TILE, tile * 1.35)
                prev = c
            c = pt(sd, 1.0, 0.16); o = np.array([*(c[:2] / np.linalg.norm(c[:2])), 0.0]); q0 = c + (0, 0, .5 * S)      # the demon tile and its horn, curling up
            for (r0, h0, w0), (r1, h1, w1) in zip(((0, 0, 1.0), (.55, .75, .85), (1.0, 1.6, .55), (1.15, 2.5, .28)), ((.55, .75, .85), (1.0, 1.6, .55), (1.15, 2.5, .28), (1.0, 3.2, .08))):
                B.beam(q0 + (o * r0 + (0, 0, h0)) * S, q0 + (o * r1 + (0, 0, h1)) * S, w0 * S, w0 * .7 * S, TILE, tile * 1.45, up=o)
            c = pt(sd, 1.0, 0.0) + o * 1.05 * S; t_ = np.cross(o, (0, 0, 1)); m_ = [c + (t_ * .85 * math.cos(q) + np.array([0, 0, .55 + .85 * math.sin(q)])) * S for q in np.linspace(0, 2 * math.pi, 11)[:-1]]
            B.face(m_, TILE, tile * 1.8); B.face([c + o * .12 * S + (v_ - c) * .55 + np.array([0, 0, .25]) * S for v_ in m_], TILE, tile * .9)
            c = pt(sd, 1.0, 0.0); B.beam(c - (0, 0, 0.6 * S), c - (0, 0, 1.6 * S), 0.16 * S, 0.16 * S, WALL, dark, up=(1, 0, 0))     # the wind bell
            bell(B, c - (0, 0, 3.0 * S), 0.62 * S, 1.5 * S, lin((132, 96, 88)))
        # the body: posts, beams, lattices, doors, brackets in three steps, a balcony
        b0, b1 = zb, z + 1.4; h = body * (0.88 + 0.027 * i + (0.05 * (i - 6) if i > 6 else 0))                 # (each storey a little wider than the one above)
        square(B, h, b0, b1, S, WALL, wood * 0.62)
        for sd in range(4):
            R = lambda x, y, zz: rot(sd, x, y, zz, S)
            for x in np.linspace(-h, h, 5):
                pr(B, R, x - 0.55, x + 0.55, -h - 0.5, -h + 0.2, b0, b1, red * 1.05)
            for zz, t in ((b0 + 0.6, 0.7), (b0 + 6.6, 0.55), (b1 - 3.6, 0.5)):
                pr(B, R, -h - 0.7, h + 0.7, -h - 0.62, -h, zz, zz + t, red * 0.85)
            for k in range(4):
                x0 = -h + h / 2 * k + 0.9; x1 = x0 + h / 2 - 1.8; door = k in ((1, 2) if i % 3 == 0 else (0, 3) if i % 3 == 1 else (1,))
                bay = rng.choice([0, 1, 2], p=[(.70, .20, .10), (.25, .65, .10), (.45, .15, .40), (.15, .45, .40)][(i * 3 + 1) % 4]) if not door else 0
                if bay == 1:                                              # closed by plank shutters, silvered by the weather
                    for j in range(6):
                        xa = x0 + (x1 - x0) * j / 6; pr(B, R, xa + .03, xa + (x1 - x0) / 6 - .03, -h - .26, -h, b0 + 1.4, b0 + 6.4, lin((170, 124, 120)) * rng.uniform(.6, 1.15) * wear)
                    for zz in (2.2, 5.2):
                        pr(B, R, x0, x1, -h - .36, -h - .24, b0 + zz, b0 + zz + .35, wood * .7)
                elif bay == 2:                                            # left open on the dark of the hall, its blind half up
                    pr(B, R, x0, x1, -h - .04, -h, b0 + 1.4, b0 + 6.4, lin((96, 44, 44)) * .5); pr(B, R, x0, x1, -h - .22, -h - .1, b0 + 4.4, b0 + 6.4, lin((206, 160, 130)) * wear)
                    for zz in np.arange(4.5, 6.3, .3):
                        pr(B, R, x0, x1, -h - .25, -h - .2, b0 + zz, b0 + zz + .08, lin((120, 80, 76)))
                else:
                    pr(B, R, x0, x1, -h - 0.10, -h, b0 + 1.4, b0 + 6.4, dark * (0.8 if door else 1.0))
                    for j in range(4 + (i + k) % 4):
                        x = x0 + (x1 - x0) * (j + 0.5) / (4 + (i + k) % 4); pr(B, R, x - 0.14, x + 0.14, -h - 0.28, -h - 0.08, b0 + 1.4, b0 + 6.4, wood * (1.25 if door else 0.95))
                if door:
                    pr(B, R, x0, x1, -h - 0.30, -h - 0.08, b0 + 3.6, b0 + 4.0, red)
                if rng.random() < (.05, .30, .12, .45, .0, .25, .40, .10, .5)[i]:                         # a lantern's light behind a few lattices
                    pr(B, R, x0 + 0.1, x1 - 0.1, -h - 0.16, -h - 0.10, b0 + 1.6, b0 + 6.2, em((255, 150, 96)) * 0.55, LIT)
            for k in range(4):                                            # the upper panels: plaster, a strut like a frog's legs
                x0 = -h + h / 2 * k + 0.9; x1 = x0 + h / 2 - 1.8; mid = (x0 + x1) / 2; zp = b0 + 7.3
                pr(B, R, x0, x1, -h - 0.12, -h, zp, b1 - 3.8, lin((236, 200, 184)) * wear * rng.uniform(.75, 1.1))
                for sg in (-1, 1):
                    B.beam(R(mid + sg * .2, -h - .3, b1 - 3.8), R(mid + sg * 1.7, -h - .3, zp + .1), .45 * S, .5 * S, WALL, wood * 1.1)
            for st, (o, zz) in enumerate(((1.2, b1 - 2.7), (2.5, b1 - 1.75), (3.7, b1 - 0.85))):
                pr(B, R, -h - o, h + o, -h - o, -h - o + 0.7, zz, zz + 0.6, wood * (0.9 + 0.12 * st))
                for x in np.linspace(-h - o * 0.6, h + o * 0.6, 9):
                    pr(B, R, x - 0.42, x + 0.42, -h - o - 0.5, -h + 0.2, zz - 0.75, zz, wood * (1.1 - 0.1 * st))
            o = 2.6                                                       # the balcony: its floor, its posts, the ends of its rails turned up
            pr(B, R, -h - o, h + o, -h - o, -h, b0 - 0.35, b0 + 0.15, wood)
            for x in np.linspace(-h - o + 0.2, h + o - 0.2, 13):
                pr(B, R, x - 0.16, x + 0.16, -h - o, -h - o + 0.3, b0 + 0.1, b0 + 2.5, red)
            for zz in (1.3, 2.3):
                pr(B, R, -h - o - 0.8, h + o + 0.8, -h - o, -h - o + 0.28, b0 + zz, b0 + zz + 0.26, red * 1.2)
            for s in (-1, 1):
                B.beam(R(s * (h + o + 0.7), -h - o + 0.14, b0 + 2.4), R(s * (h + o + 2.3), -h - o + 0.14, b0 + 3.3), 0.3 * S, 0.3 * S, WALL, red * 1.2)
        tile, wood, red = tile_, wood_, red_
    # the spire: its dew basin, the bowl, the lotus, nine rings, the water flame, the jewel
    zt = ZP(186) / S - 2.6 + 13.5; rings = lambda rad, z0, z1, c, k=12, r1=None: ring(B, rad * S, (rad if r1 is None else r1) * S, z0 * S, z1 * S, c, k)
    bronze = lin((122, 76, 92))
    prevr = None
    for r, row in ((5.0, 176.5), (8.6, 174.6), (7.4, 172), (6.2, 168.5), (5.2, 165), (4.5, 161.5), (3.6, 158.8)):         # the roof sweeps up into it
        zz = ZP(row) / S
        if prevr:
            ring(B, prevr[0] * S, r * S, prevr[1] * S, zz * S, bronze * (0.8 + 0.04 * r), 16)
        prevr = (r, zz)
    axis = ZP(158.8) / S; tipz = ZP(106.5) / S
    ring(B, 1.15 * S, 0.45 * S, axis * S, tipz * S, bronze * 0.9, 8)
    for k, (row, r) in enumerate((row_, r_ * .84) for row_, r_ in ((157, 4.4), (152.6, 4.5), (148.4, 4.4), (144.2, 4.3), (140, 4.1), (135.6, 3.9), (131, 3.0), (126.8, 2.8))):
        zz = ZP(row) / S; ring(B, r * 0.55 * S, r * S, (zz - 0.75) * S, (zz - 0.1) * S, bronze * 1.05, 16); ring(B, r * S, r * 0.6 * S, (zz - 0.1) * S, (zz + 0.75) * S, bronze * 1.3, 16)
        for a in range(8):
            t = 2 * math.pi * a / 8; bell(B, np.array([r * math.cos(t) * S, r * math.sin(t) * S, (zz - 1.6) * S]), 0.28 * S, 0.8 * S, bronze)
    for a in range(4):                                                    # the water flame: four pierced leaves
        t = math.pi / 4 + math.pi / 2 * a; c, s = math.cos(t), math.sin(t)
        for r0, r1, z0, z1 in ((0.5, 2.6, 123.5, 120.5), (0.5, 2.0, 120.8, 117.6), (0.5, 1.4, 118, 114.8)):
            B.beam(np.array([r0 * c, r0 * s, ZP(z0) / S]) * S, np.array([r1 * c, r1 * s, ZP(z1) / S]) * S, 0.3 * S, 0.7 * S, WALL, bronze * 1.25)
    for row, r in ((112.5, 1.5), (107.8, 1.1)):
        zz = ZP(row) / S; ring(B, 0.4 * S, r * S, (zz - r) * S, zz * S, bronze * 1.35, 12); ring(B, r * S, 0.3 * S, zz * S, (zz + r) * S, bronze * 1.5, 12)
    # its terrace of stone, in three steps, a stair on each side
    zb = ZP(TIPS[-1]) / S - 14.5; st = lin((128, 92, 104))
    for k, (h, t) in enumerate(((22, 3.4), (28, 4.2), (35, 5.5))):
        square(B, h, zb - t, zb, S, WALL, st * (1.05 - 0.1 * k), top=True)
        for sd in range(4):
            R = lambda x, y, zz: rot(sd, x, y, zz, S)
            for j in range(5):
                pr(B, R, -4, 4, -h - 0.9 * (j + 1), -h, zb - t, zb - t * (j + 1) / 6, st * 1.2)
            pr(B, R, -h - 0.4, h + 0.4, -h - 0.4, -h + 0.5, zb - 0.5, zb + 0.1, st * 1.35)
            for x in np.linspace(-h, h, 11):
                if abs(x) > 5:
                    pr(B, R, x - 0.5, x + 0.5, -h - 0.1, -h + 0.7, zb, zb + 2.2, st * 1.15)
            for s in (-1, 1):                                             # stone lanterns by the stair
                pr(B, R, s * 6.4 - 0.7, s * 6.4 + 0.7, -h + 1, -h + 2.4, zb, zb + 2.6, st); pr(B, R, s * 6.4 - 0.9, s * 6.4 + 0.9, -h + 0.8, -h + 2.6, zb + 2.6, zb + 3.8, em((255, 160, 100)), LIT)
                pr(B, R, s * 6.4 - 1.4, s * 6.4 + 1.4, -h + 0.3, -h + 3.1, zb + 3.8, zb + 4.5, st * 0.8)
        zb -= t
    ob = finish(col, 'far_pagoda', B, materials(ZP(346), ZP(228), 0.72, 'pagoda', (134, 67, 88)), (PAG_X, D_PAG, 0), math.pi / 4 - math.atan2(PAG_X, D_PAG))
    return [ob, crag(col, 'far_pagoda_crag', PAG_X, D_PAG, zb * S, 38 * S, 330, 5, ob.data.materials[0])]


def rot(sd, x, y, z, S):
    c, s = [(1, 0), (0, 1), (-1, 0), (0, -1)][sd]
    return np.array([x * c - y * s, x * s + y * c, z]) * S


def pr(B, R, x0, x1, y0, y1, z0, z1, c, mat=WALL):
    """a box in a side's own axes"""
    p = [R(x0, y0, z0), R(x1, y0, z0), R(x1, y1, z0), R(x0, y1, z0), R(x0, y0, z1), R(x1, y0, z1), R(x1, y1, z1), R(x0, y1, z1)]
    for q in ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (3, 0, 4, 7)):
        B.face([p[i] for i in q], mat, c)


def square(B, h, z0, z1, S, mat, c, top=False):
    p = [(-h, -h), (h, -h), (h, h), (-h, h)]
    for i in range(4):
        a, b = p[i], p[(i + 1) % 4]; B.face([(a[0] * S, a[1] * S, z0 * S), (b[0] * S, b[1] * S, z0 * S), (b[0] * S, b[1] * S, z1 * S), (a[0] * S, a[1] * S, z1 * S)], mat, c)
    if top:
        B.face([(x * S, y * S, z1 * S) for x, y in p], mat, np.array(c) * 1.1)


def ring(B, r0, r1, z0, z1, c, k):
    for i in range(k):
        a, b = 2 * math.pi * i / k, 2 * math.pi * (i + 1) / k
        B.face([(r0 * math.cos(a), r0 * math.sin(a), z0), (r0 * math.cos(b), r0 * math.sin(b), z0), (r1 * math.cos(b), r1 * math.sin(b), z1), (r1 * math.cos(a), r1 * math.sin(a), z1)], WALL, c)


def bell(B, p, r, h, c):
    b = Build(); ring(b, r, r * 0.75, 0, h * 0.6, c, 8); ring(b, r * 0.75, 0.05, h * 0.6, h, c * 1.2, 8); B.add(b, *p)


def finish(col, name, B, mats, loc, yaw=0.0):
    from far_city import to_mesh
    if fc.PLAIN and name in ('far_pagoda', 'far_monolith'):               # (the page shows it as it is: the air between it and the street is in its colours)
        dusk, k, con = (lin((134, 67, 88)), .74, 1.0) if name == 'far_pagoda' else (lin((184, 92, 98)), .88, .45)
        for i, (c, m) in enumerate(zip(B.c, B.m)):
            c = np.array(c[:3]); w = (.30 + 2.1 * min(float(c @ np.array([.25, .6, .15])), .6) ** .6) * con + .98 * (1 - con); B.c[i] = tuple(dusk * w * k + (c * .30 if m != LIT else c * .55) * (1 - k))
    ob = bpy.data.objects.new(name, to_mesh(name, B, mats)); col.objects.link(ob); ob.location = loc; ob.rotation_euler = (0, 0, yaw); ob['kind'] = 'solid'
    return ob


# ---------------------------------------------------------------- the crags that carry them (behind the haze from the painting's eye)
def crag(col, name, x, y, z1, r1, r0, seed, mat):
    na, nz = (200, 130) if fc.PLAIN else (460, 340); a = np.linspace(0, 2 * math.pi, na, endpoint=False); t = np.linspace(0, 1, nz)
    A, T = np.meshgrid(a, t, indexing='ij'); u = A / (2 * math.pi)
    # strata: ledges and cliffs down to the scree
    led = T * 9 + 0.8 * fbm2(u * 5, T * 3, seed, 5, 3); st = (np.floor(led) + smooth(0.55, 1.0, led - np.floor(led))) / 9.6
    r = r1 + (r0 - r1) * (0.30 * T + 0.70 * T ** 3.0) + (st - T) * -210 * smooth(0.02, 0.1, T)
    # the big forms first: three or four buttresses, a broken shoulder, deep gullies between
    big = noise2(u * 4, T * 1.1, seed + 31, 4); gul = np.abs(2 * noise2(u * 6 + .3 * np.sin(T * 5), T * .5, seed + 32, 6) - 1); r = r * (1 + (.62 * (big - .5) - .34 * smooth(.22, 0, gul)) * smooth(.02, .30, T)) + 46 * smooth(.30, .34, T) * smooth(.45, .7, noise2(u * 3, 0 * T, seed + 33, 3)) * smooth(.62, .40, T)
    but = 1 - np.abs(2 * noise2(u * 9, T * 1.2, seed + 1, 9) - 1); r = r * (1 + 0.50 * (but - 0.5) * smooth(0, 0.18, T)) + (fbm2(u * 24, T * 20, seed + 2, 24, 5) - 0.5) * 42 * smooth(0, 0.08, T)
    # split into columns and blocks: each its own setback, sharp at the joints
    cu = u * 31 + 0.7 * fbm2(u * 12, T * 7, seed + 21, 12, 3); ci = np.floor(cu) % 31; ch = np.floor(T * 8 + 5 * _h(ci, 0 * ci, seed + 22) + 0.35 * fbm2(u * 30, T * 9, seed + 23, 30, 2))
    set_ = _h(ci, ch, seed + 24) - 0.5; edge = np.minimum(cu - np.floor(cu), 1 - (cu - np.floor(cu)))
    r = r + (set_ * 88 - 34 * smooth(0.10, 0.0, edge)) * smooth(0.0, 0.07, T) * smooth(1.0, 0.86, T)
    z = z1 * (1 - T) - 8 * T
    r = r + 260 * smooth(0.80, 1.0, T) ** 2                                # its skirt of scree (it stands on the long foot of Fuji)
    r[:, 0] = 0.5; z[:, 1] = z1                                             # its flat top
    v = np.stack([x + r * np.cos(A), y + r * np.sin(A), z], -1).reshape(-1, 3)
    i = np.arange(na)[:, None] * nz + np.arange(nz - 1)[None]; j = ((np.arange(na) + 1) % na)[:, None] * nz + np.arange(nz - 1)[None]
    f = np.stack([i, i + 1, j + 1, j], -1).reshape(-1, 4)
    g = fbm2(u * 40, T * 40, seed + 3, 40, 4); ledge = np.clip(np.gradient(r, axis=1) / np.maximum(np.abs(np.gradient(z, axis=1)), 0.5) * 0.55, 0, 1)
    c = lin((196, 146, 146)) * (0.70 + 0.75 * set_[..., None] + 0.35) * (1 - 0.55 * smooth(0.09, 0.0, edge))[..., None] * (0.55 + 0.9 * g[..., None]) * (0.72 + 0.62 * smooth(.25, .75, led - np.floor(led)))[..., None] * (0.75 + 0.4 * noise2(T * 60, 0 * T, seed + 4)[..., None]); moss = np.maximum(0.8 * smooth(0.55, 0.9, ledge) * smooth(0.45, 0.65, g), smooth(0.88, 0.95, T))[..., None]
    c = c * (1 - moss) + lin((70, 52, 72)) * (0.4 + 1.2 * fbm2(v[:, 0].reshape(T.shape) / 60, v[:, 1].reshape(T.shape) / 60, seed + 9, 0, 3))[..., None] * moss
    ob = fc.mesh(name, v, f, col); fc.set_colour(ob, c.reshape(-1, 3)); fc.set_value(ob, smooth(r0 * 3, r0 * 4, r).reshape(-1), 'rim'); ob.data.materials.append(mat); ob['kind'] = 'solid'
    # pines on its ledges
    rng = np.random.default_rng(seed); B = Build(); k = 0
    for _ in range(40000):
        p, q = rng.integers(na), rng.integers(4, nz - 2)
        if ledge[p, q] < 0.42 or k > (1100 if fc.PLAIN else 3400) or r[p, q] > r0 + 900:
            continue
        k += 1; h = rng.uniform(16, 34); b = v[p * nz + q]; cc = lin((92, 74, 88)) * rng.uniform(0.7, 1.5)
        for s_, (zz, rr) in enumerate(((0.15, 0.30), (0.42, 0.24), (0.68, 0.16))):
            o = Build(); ring(o, h * rr, 0.02, h * zz, h * (zz + 0.36), cc * (0.8 + 0.25 * s_), 5 if fc.PLAIN else 7); B.add(o, *b, rng.uniform(0, 1))
        o = Build(); ring(o, 0.5, 0.4, -4, h * 0.3, lin((80, 54, 60)), 5); B.add(o, *b)
    return (ob, finish(col, name + '_pines', B, [mat], (0, 0, 0))) + tuple(mist(col, name, x, y, r0, seed))


def mist(col, name, x, y, r0, seed):
    """banks of evening cloud about the crag's waist and foot (lost in the haze from the painting's eye, as the crag is)"""
    import fuji
    rng = np.random.default_rng(seed + 40); mats = bpy.data.materials.get('crag_mist')
    if not mats:
        mats, n = fc.material('crag_mist'); s = n.emit(n.attr('Col'), 0.8); d = n.new('ShaderNodeBsdfDiffuse'); n.put(d.inputs[0], (.10, .08, .11, 1)); a = n.new('ShaderNodeAddShader')
        n.t.links.new(s, a.inputs[0]); n.t.links.new(d.outputs[0], a.inputs[1])
        n.out(n.mixs(n.smooth(2000.0, 2600.0, fc.distance(n)), a.outputs[0], n.new('ShaderNodeBsdfTransparent').outputs[0]))
    shapes, out = [], []
    for k in range(3):
        me = bpy.data.meshes.get('crag_mist_%d' % k)
        if not me:
            me = fuji.billow(col, 'crag_mist_%d' % k, 300 + k, 420 + 60 * k, 210, 120 + 20 * k, 26.0 if fc.PLAIN else 6.0); me.materials.clear(); me.materials.append(mats)
        shapes.append(me)
    for i in range(10):
        a = 2 * math.pi * i / 10 + rng.normal() * .2; r = r0 * rng.uniform(.95, 2.1); z = rng.uniform(40, 150) if i % 3 else rng.uniform(230, 420); r = r if i % 3 else r0 * rng.uniform(.85, 1.3)
        o = bpy.data.objects.new(name + '_mist', shapes[i % 3]); col.objects.link(o); o.location = (x + r * math.cos(a), y + r * math.sin(a), z); o.rotation_euler = (0, 0, a + math.pi / 2 + rng.normal() * .3)
        k = rng.uniform(.55, 1.05); o.scale = (k, k, k * .8); o['kind'] = 'solid'; out.append(o)
    return out


# ---------------------------------------------------------------- the monolith
# its outline on the poster: (row, left, right)
MONO = [(280, 779.5, 784), (282, 778, 786), (285, 777, 787.5), (293, 776.5, 788), (295, 773.5, 789), (300, 772.5, 789), (303, 771, 790), (306, 769, 790),
        (307.5, 764, 790), (310, 761, 790), (314, 759, 790), (336, 758.5, 791), (341, 758, 796), (347, 757, 798), (358, 755, 799), (372, 752, 803), (392, 748, 808)]


# (the middle's column, the top and foot rows, half the width): its windows and its gate, on both faces
OPENINGS = [(781.0, 292.0, 299.0, 1.3), (778.6, 312.0, 319.0, 1.2), (784.6, 312.0, 319.0, 1.2), (766.5, 316.0, 323.0, 1.3), (781.6, 326.0, 336.0, 1.9),
            (763.6, 332.0, 339.0, 1.2), (769.2, 332.0, 339.0, 1.2), (778.6, 343.0, 351.0, 1.2), (784.6, 343.0, 351.0, 1.2), (766.4, 347.0, 360.0, 2.3)]


def monolith(col):
    """a ruined tower of great blocks, its shoulder broken, shedding stones; they part more and more towards its foot"""
    rng = np.random.default_rng(11); B = Build(); S = MX; m = np.array(MONO); cx = 775.5
    lo = lambda row: (np.interp(row, m[:, 0], m[:, 1]), np.interp(row, m[:, 0], m[:, 2]))
    col0 = [lin((186, 116, 122)), lin((160, 92, 104)), lin((212, 148, 142)), lin((132, 76, 92)), lin((168, 134, 140)), lin((206, 148, 122)), lin((138, 112, 138)), lin((176, 120, 112))]; n = 0
    def stone(x, y, row, w, d, h, loose, c):
        """one block, its corners knocked off (a box cut at four of its corners)"""
        q = Build(); hw, hd, hh = w / 2, d / 2, h / 2; j = min(w, d, h) * 0.26
        k = [rng.choice([rng.uniform(.14, .38), rng.uniform(.5, 1.0)], p=[.84, .16]) * min(hw, hd) for _ in range(4)]
        out = [(-hw + k[0], -hd), (hw - k[1], -hd), (hw, -hd + k[1]), (hw, hd - k[2]), (hw - k[2], hd), (-hw + k[3], hd), (-hw, hd - k[3]), (-hw, -hd + k[0])]
        lo_, hi_ = [np.array([a + rng.normal() * j * .4, b + rng.normal() * j * .4, -hh + rng.normal() * j * .2]) for a, b in out], [np.array([a * rng.uniform(.84, .99), b * rng.uniform(.84, .99), hh + rng.normal() * j * .4]) for a, b in out]
        mid = [np.array([a * 1.03, b * 1.03, hh * rng.uniform(.45, .75)]) for a, b in out]
        for i in range(8):
            i2 = (i + 1) % 8; t = c * rng.uniform(.82, 1.15)
            q.face([lo_[i] * S, lo_[i2] * S, mid[i2] * S, mid[i] * S], WALL, t); q.face([mid[i] * S, mid[i2] * S, hi_[i2] * S, hi_[i] * S], WALL, t * 1.3)
        q.face([p * S for p in hi_], WALL, c * 1.35); q.face([p * S for p in lo_[::-1]], WALL, c * .6)
        t = loose ** 1.5; B.add(q, (x - cx + rng.normal() * (.12 + 1.5 * t)) * S, (y + rng.normal() * (.15 + 2.0 * t)) * S, ZM(row) + rng.normal() * (.05 + 1.2 * t) * S, rng.normal() * (.022 + .7 * t))
    row = 280.6
    while row < 392:
        h = rng.choice([1.1, 2.2, 3.4, 5.2], p=[.16, .30, .32, .22]) if row > 313 or 290 < row < 302 else rng.choice([.8, 1.2, 1.6]); a, b = lo(row + h / 2); loose = 0.0; worn = float(smooth(330, 386, row)); sh = max(a, 773 + 5.0 * (noise2(row * .16, .5, 23) - .5) if row > 306 else a)
        for x0, x1, dp in ((sh, b, 27.0 if row > 306 else max(5.0, (b - a) * 1.25)), (a, sh, 19.0)):
            if x1 - x0 < 1:
                continue
            # the four faces of the course, block by block; every fourth course stands out a little, as a string of stone
            out = 1.15 if int(row / 9) != int((row + h) / 9) else 0.0
            for side in range(4):
                L0, L1 = (x0, x1) if side % 2 == 0 else (-dp / 2, dp / 2); u = L0
                while u < L1 - .4:
                    w = min(rng.choice([1.4, 2.4, 3.8, 5.8, 8.6], p=[.04, .18, .36, .30, .12]) * (.7 if h < 1.5 else 1), L1 - u); w = L1 - u if L1 - u - w < .8 else w; t = u + w / 2; u += w
                    if side % 2 == 0 and any(abs(t - ox) < ow + w * .35 and o0 - .4 < row + h / 2 < o1 + .3 for ox, o0, o1, ow in OPENINGS):
                        continue
                    flute = 1.1 * (noise2(t * 0.55, row * 0.05, 3 + side) > 0.60)                                # vertical flutes, worn in
                    if rng.random() < -.01 + .16 * worn + .55 * (noise2(t * .33 + side * 7, row * .13, 13) > .74):
                        continue
                    d = rng.uniform(1.8, 2.6); e = d / 2 + flute - out - rng.uniform(-.5, .55) * (1.0 if noise2(t * .25, row * .1, 41) > .70 else .15); k = 1 - .45 * loose
                    x, y = [(t, -dp / 2 + e), (x1 - e, t), (t, dp / 2 - e), (x0 + e, t)][side]; W_, D_ = (w * .97, d) if side % 2 == 0 else (d, w * .97)
                    c = col0[rng.integers(8)] * rng.uniform(.86, 1.14) * (.55 + .9 * noise2(t * .22, row * .12, 9)); mo = float(smooth(.58, .75, noise2(t * .3 + 7, row * .14, 19))); c = c * (1 - .6 * mo) + lin((112, 108, 88)) * .6 * mo; stone(x, y, row + h / 2, W_ * k, D_ * k, h * .97 * k, loose, c); n += 1
            if row < 283 or 306 < row < 311:                              # broken tops
                for _ in range(16):
                    c = col0[rng.integers(8)]; stone(rng.uniform(x0 + 1, x1 - 1), rng.uniform(-dp / 2 + 1, dp / 2 - 1), row + rng.uniform(-.6, 1.5), rng.uniform(1, 2.6), rng.uniform(1, 2.6), rng.uniform(1, 2.4), 0, c); n += 1
        row += h
    wing = lambda x, y: 344 + 26 * noise2(x * .16, y * .16, 51) + max(0, y - 20) * 1.3           # the wing behind, its walls fallen to different heights
    for x0, x1, y0, y1, ax in ((761, 763.4, 12, 32, 1), (785, 787.4, 12, 32, 1), (761, 787.4, 30, 32.4, 0)):
        row = 392.0
        while row > 343:
            h = rng.uniform(1.8, 3.6); u = (y0 if ax else x0) + rng.uniform(-1, 0); e1 = y1 if ax else x1
            while u < e1:
                w = rng.uniform(2.2, 5.0); t = u + w / 2; u += w; xx, yy = ((x0 + x1) / 2, t) if ax else (t, (y0 + y1) / 2)
                if row - h > wing(xx, yy) and not (ax and 356 < row < 366 and int(t / 5) % 2):
                    stone(xx, yy, row - h / 2, 2.4 if ax else w * .97, w * .97 if ax else 2.4, h * .98, 0.0, col0[rng.integers(8)] * rng.uniform(.6, 1.05)); n += 1
            row -= h
    for sx, x_ in ((-1, 0), (1, 0)):                                      # buttresses in steps, front and back
        for y_ in (-15.0, 15.0):
            xb = 763.0 if sx < 0 else 787.5
            for row, d_ in zip(np.arange(391, 346, -3.2), np.linspace(7.5, 1.0, 15)):
                stone(xb, y_ + np.sign(y_) * d_ / 2, row, 4.2, d_ + 1.0, 3.1, 0.0, col0[rng.integers(8)] * rng.uniform(.7, 1.05)); n += 1
    for _ in range(900):                                                  # the fallen blocks, heaped on the rock
        a, r = rng.uniform(0, 2 * math.pi), 28 * math.sqrt(rng.random()); w = rng.uniform(1.2, 3.8)
        stone(cx + r * math.cos(a), r * math.sin(a), 390 - max(0, 13.0 - r * .44) * rng.random() - w * .3, w, w * rng.uniform(.6, 1), w * rng.uniform(.5, .9), 0.12, col0[rng.integers(8)] * rng.uniform(.6, 1.4))
    # its core, seen between the blocks: dark, with the painted gold in its cracks
    core = Build()
    for r0 in np.arange(283, 392, 3.0):
        a, b = lo(r0 + 1.5); spire = max(a, 773 if r0 > 306 else a); dp = 11.5 if r0 > 306 else max(2, (b - a) * 0.45)
        core.box((spire + 2.4 - cx) * S, (b - 2.4 - cx) * S, -dp * S, dp * S, ZM(r0 + 3.2), ZM(r0), WALL, lin((108, 50, 64)))
        if r0 > 309:
            core.box((a + 2.4 - cx) * S, (spire + 2.4 - cx) * S, -dp * 0.7 * S, dp * 0.7 * S, ZM(r0 + 3.2), ZM(r0), WALL, lin((116, 54, 66)))
    st_ = lin((206, 146, 142))
    for ox, o0, o1, ow in OPENINGS:                                       # jambs, sill, a stepped arch, a low fire behind
        dp = (27.0 if o0 > 306 else 15.0) if ox > (773.5 if o0 > 306 else 0) else 19.0
        for s_ in (-1, 1):
            f = s_ * dp / 2
            def q(x0, x1, r0, r1, y0, y1, c, m=WALL):
                core.box((x0 - cx) * S, (x1 - cx) * S, *sorted((y0 * S, y1 * S)), ZM(r1), ZM(r0), m, c)
            for g_ in (-1, 1):
                q(ox + g_ * ow - .42, ox + g_ * ow + .42, o0 + .8, o1, f + s_ * .7, f - s_ * 2.0, st_ * rng.uniform(.75, 1.1)); q(ox + g_ * ow * .62 - .5, ox + g_ * ow * .62 + .5, o0 + .1, o0 + .95, f + s_ * .75, f - s_ * 2.0, st_ * rng.uniform(.8, 1.1))
            q(ox - ow * .55, ox + ow * .55, o0 - .55, o0 + .3, f + s_ * .9, f - s_ * 2.0, st_ * 1.1); q(ox - ow - .8, ox + ow + .8, o1, o1 + .7, f + s_ * 1.1, f - s_ * 2.0, st_)
            q(ox - ow, ox + ow, o0 + .3, o1, f - s_ * 1.9, f - s_ * 2.1, lin((70, 34, 44))); k_ = rng.uniform(.45, 1.0)
            q(ox - ow * .8, ox + ow * .8, o1 - (o1 - o0) * .45, o1, f - s_ * 1.7, f - s_ * 1.9, em((232, 134, 92)) * .55 * k_, LIT); q(ox - ow * .5, ox + ow * .5, o1 - (o1 - o0) * .25, o1, f - s_ * 1.5, f - s_ * 1.7, em((246, 168, 112)) * .8 * k_, LIT)
    B.add(core)
    yaw = -math.atan2(MONO_X, D_MONO)
    ob = finish(col, 'far_monolith', B, materials(ZM(362), ZM(302), 0.91, 'monolith', (184, 92, 98)), (MONO_X, D_MONO, 0), yaw)
    print('monolith blocks', n)
    return [ob, crag(col, 'far_monolith_crag', MONO_X, D_MONO, ZM(389), 27 * S, 420, 15, ob.data.materials[0])]


# ---------------------------------------------------------------- the whole
def build(collection, sky=True):
    out = [fc.dome(collection)] if sky else []
    out += [moon(collection), stars(collection)]; lit = []
    for o in pagoda(collection) + monolith(collection):
        lit += list(o) if isinstance(o, tuple) else [o]
    only = bpy.data.collections.new('far_sky_lit')
    for o in lit:
        only.objects.link(o)
    for nm, e, c, d, ang in (('far_last_light', 7.0, (255, 172, 148), (-0.90, -0.16, 0.32), 1), ('far_rim', 4.5, (255, 126, 112), (0.72, 0.62, 0.24), 3), ('far_dusk', 2.1, (150, 122, 205), (0.5, -0.6, 0.6), 40)):
        l = bpy.data.lights.new(nm, 'SUN'); l.energy = e; l.color = tuple(lin(c)); l.angle = math.radians(ang); o = bpy.data.objects.new(nm, l); collection.objects.link(o)
        o.rotation_euler = Vector(d).to_track_quat('Z', 'Y').to_euler(); o.light_linking.receiver_collection = only; o.light_linking.blocker_collection = only
    return out + lit


CROP = (400, 30, 880, 400)


def main():
    a, g = fc.args(); col = fc.fresh(); objs = build(col)
    if '--glb' in a:
        objs = [o for o in objs if 'crag' not in o.name]                  # (the crags are wholly lost in the haze from the street)
        fc.write_glb(objs, os.path.join(fc.ROOT, 'assets', 'world_parts', 'far_sky.glb'), unlit=('lit', 'pagoda', 'dusk_sky', 'far_moon', 'far_stars', 'crag_mist'), smooth_=('crag_mist',),
                     fade={'pagoda': (ZP(345), ZP(276)), 'monolith': (ZM(359), ZM(318))}); return
    if '--render' in a:
        d = os.path.abspath(g('--render')); os.makedirs(d, exist_ok=True); only = g('--only', 'front,close,a1,a2,a3,a4').split(',')
        if '--alone' not in a:                                            # the proofs show the land they rise from: Fuji and its foot
            import fuji; fuji.build(col)
        fc.ambient(); fc.setup(int(g('--samples', 24))); cam = fc.camera(); free = fc.camera('free'); j = lambda n: os.path.join(d, n + '.png')
        if 'front' in only:
            fc.shoot(cam, j('front'), (fc.W, fc.H), CROP, scale=int(g('--scale', 200))); fc.compare(j('front'), CROP, j('compare'))
        P = np.array([PAG_X, D_PAG, 0]); M = np.array([MONO_X, D_MONO, 0]); T = ZP(250)
        V = dict(close=(P + (-210, -330, ZP(214)), P + (0, 0, ZP(212)), 40), a1=(P + (-560, -800, 1450), P + (0, 0, 1210), 30), a2=(P + (1500, -900, 1250), P + (0, 0, 800), 27),
                 a3=(M + (-420, -640, 1330), M + (0, 0, 1200), 36), a4=(M + (1250, -900, 1150), M + (0, 0, 720), 28))
        for k, (e, t, l) in V.items():
            if k in only:
                fc.look(free, e, t, l); fc.shoot(free, j(k), (1280, 720))
        if 'views' in only:                                               # three round each tower, then each from above
            r = lambda c, rad, deg, z, t, l: (c + (rad * math.cos(math.radians(deg)), rad * math.sin(math.radians(deg)), z), c + (0, 0, t), l)
            fc.views(free, j('views'), [r(P, 1480, -130, 1420, 1170, 30), r(P, 1480, 0, 1340, 1170, 30), r(P, 1480, 110, 1250, 1170, 30), r(P, 900, -60, 2050, 1080, 30),
                                        r(M, 1250, -125, 1340, 1080, 32), r(M, 1250, -10, 1300, 1080, 32), r(M, 1250, 110, 1220, 1080, 32), r(M, 800, -60, 1900, 1020, 30)])
        if 'orbit' in only:
            poses = []
            for i in range(120):
                h = i < 60; c, r, z, t = (P, 950, 1180, 1040) if h else (M, 760, 1330, 1180); p = math.radians(-100 + 200 * (i % 60) / 59)
                poses.append((c + (r * math.cos(p), r * math.sin(p), z), c + (0, 0, t), 32))
            fc.film(free, os.path.join(d, 'orbit.mp4'), poses, g('--tmp', '/tmp/sky_frames'))


if __name__ == '__main__':
    main()
