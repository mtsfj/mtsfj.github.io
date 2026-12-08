#!/usr/bin/env python3
"""Ichiraku's lights on the right pole: its neon sign and its two wall lamps, a metre or so away, light the wet concrete of
the pole that stands on the sidewalk in front of them.

    python3 tools/pole_ichiraku_light.py                 writes assets/pole_ichiraku.webp (the same bytes each time)
    python3 tools/pole_ichiraku_light.py --preview DIR   the pole before and with the light, x1 and x4, the three
                                                         strengths side by side (nothing written)

Where things are, in the street's camera (VP (700, 615), f 960 px, the eye 1.41 m over the road, the sidewalk 0.15 m;
tools/facade_foot.py, tools/pole_foot.py): the pole a concrete cylinder, its axis at X 3.19 m right of the eye's line and
Z 8.89 m along the street, 0.37 m across; the right fronts, Ichiraku's among them, on the plane X 4.45 m (their feet on
the ray of slope 0.283). On that front, from Z 7.3 to 10.1 m, the sign board 0.12 m deep (3.24-3.74 m over the road),
its neon 一楽ラーメン on its face (X 4.30 m; letters from Z 7.6 m to 9.3 m) and the lit milky emblem at its far end;
under it, either side of the doorway, the two wall lamps' glass bells 0.25 m off the wall (X 4.20 m; Z 9.56 m and
7.48 m, 2.35 and 2.42 m up). So the pole stands 1.1 m in front of the neon, level with its letters (some nearer the
eye than the pole, some farther), 1.2 m from the far lamp and 1.7 m from the near one: they only light what faces them,
the side of the pole turned toward the shop, which is its right half and front as we see it; nothing stands between.

Each pixel of the pole is a point of the cylinder (the ray through the pixel's centre met with it, 3 x 3 rays a pixel),
the cylinder the one the painted pole's outer edges (columns 1023 and 1064) show in perspective: its normal, its distance
and direction to each source. The light is Lambert's (the cosine between the normal and the way to the source) over the
square of the distance: the neon a set of points, one per lit tube pixel of its own glow sprite
(assets/ichiraku_neon_glow.webp) put back on the board's face, each weighted by the length of tube it shows, red-orange
(neon's own colour), the emblem's pixels a warm milky white; each lamp a point under its shade, light only within CONE
of straight down (the cone tools/ichiraku_wall.py gives their fan on the wall), cut at one crisp line (a pixel lit when
most of its rays are). The pole is wet: over the diffuse light a glossy sheen of each source (Blinn's half vector, a
water film's Fresnel), faint here: its mirror point lies above the shade's line. Nothing is drawn: the light is laid on
the painter's own concrete. Each light's level is cut into crisp steps from the light alone, so its edges are clean
lines: the neon's five even in light, the lamp's five closer at its dim end, so its fall across the pole to the dark
side shows as a round pole's; the concrete's lighter patches (as tools/pole_texture.py wrapped it on the pole), the
steel bands' top edge and each conduit's edge toward the shop take half a step more, nothing takes less (no holes: its
darker streaks stay the painter's pixels under the light). Each step's tone in the light's colour, kept toward grey
(the lamp's a dim warm light on blue-grey concrete: a warm grey, well under what the boards right round the lamp get),
written in sRGB as what it adds. Up to three cells, side by side: the neon (with its emblem), the far lamp (a little
behind the pole: only a thin line down its right edge, which faces it), the near lamp. street.js (IRP) lays each added
at its source's level as it is drawn (LAY: the shop's hours, the neon's stutter and its slow life, each lamp's own, the
zone's power, red in the red night).
Needs numpy, Pillow and scipy (tools/pole_texture.py's concrete).
"""
import os
import sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
A = lambda p: os.path.join(ROOT, 'assets', p)
VPX, VPY, F, EYE, WALK = 700.0, 615.0, 960.0, 1.41, 0.15
ZP = 8.89                                      # the pole's axis along the street (tools/pole_foot.py)
_AL, _AR = np.arctan((1023.0 - VPX) / F), np.arctan((1065.0 - VPX) / F)   # the painted silhouette's outer edges (columns
XP = ZP * np.tan((_AL + _AR) / 2)              # 1023..1064): the cylinder seen through them in perspective, its axis (m)
RP = np.hypot(XP, ZP) * np.sin((_AR - _AL) / 2)  # and its radius (0.18 m)
XF, RF = (1044.0 - VPX) * 8.89 / F, 0.5 * 42 * 8.89 / F   # pole_foot.py's own circle, for the foot's front row only
X_FRONT = 1.26 / 0.283                         # the right fronts' plane (tools/facade_foot.py: their feet's ray)
X_TUBES = X_FRONT - 0.15                       # the neon on the board's face (the board 0.12 m, the tubes 3 cm off it)
X_LAMP = X_FRONT - 0.25                        # the lamps' glass, on their arms
LAMPS = [(1121.7, 521.2), (1238.9, 485.0)]     # the glass bells' centres on the screen (far, near: street.js IRL)
NEON_AT = (1115, 331)                          # where street.js lays the neon's glow sprite
ROWS = (180, 752)                              # the pole's rows lit (above, too little reaches; down to its foot's front)
BOX = (1021, ROWS[0], 1066, ROWS[1])           # each cell's place in the street (x0, y0, x1, y1)
STEPS = {'neon': 5, 'lamp': 5}                 # each light's steps: the neon's even in light (its rim), the lamp's closer at
GAMMA = 1.6                                    # its dim end (its light to this power): the round pole's fall to its dark side
# each light's colour (sRGB, its own: the tubes, the emblem's milk, a warm lamp) and the tone of its top step on grey
# concrete (linear, the share of white it adds). The lamp's is a dim warm light 1.6 m off on blue-grey concrete: well
# under what the boards round the lamp get (IRWL: about 80 added 0.2 m under the glass, up to 170 by it), its colour
# mostly taken back toward grey (SAT) so it reads as light on concrete; the neon's a little toward grey too
NEON, MILK, LAMP = (255, 92, 58), (255, 226, 178), (255, 176, 104)
GAIN = {'neon': 0.21, 'far': 0.025, 'near': 0.025}   # (the two lamps alike: the pole's lightest about half the boards' by the lamp)
SAT = {'neon': 0.8, 'lamp': 0.55}              # (each light's colour kept against its own luminance, linear)
CONE = 75.0                                    # the lamps' shade: light within this of straight down (tools/ichiraku_wall.py's)
MOTTLE, LIFT = 0.5, 1.06                       # the concrete's lighter patches (over LIFT of its mean) and its hardware's lit
                                               # edges: MOTTLE of a step more
SPEC = dict(m=26.0, f0=0.02, k=0.9)            # the wet sheen: Blinn's exponent, water's Fresnel at normal incidence, its share
VARIANTS = {'restrained': 0.65, 'medium': 1.0, 'strong': 1.35}
GAIN_K = VARIANTS['medium']                    # the street's


def lin(c): c = np.asarray(c, float) / 255.0; return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
def srgb(c): c = np.clip(c, 0, 1); return 255.0 * np.where(c <= 0.0031308, 12.92 * c, 1.055 * c ** (1 / 2.4) - 0.055)


def pole_cols(y):
    """The pole's columns at row y (tools/pole_texture.py: 1023..1063 to row 454, the house's lit edge at 1064; then 1023..1064)."""
    return (1023, 1063) if y <= 454 else (1023, 1064)


def foot_front(x):
    """The row where the pole's circle shows its front on the sidewalk in column x (tools/pole_foot.py's front_row)."""
    t = (x + 0.5 - VPX) / F
    qa, qb, qc = t * t + 1, -2 * (t * XF + ZP), XF * XF + ZP * ZP - RF * RF
    d = max(qb * qb - 4 * qa * qc, 0.0)
    return VPY + F * (EYE - WALK) / ((-qb - np.sqrt(d)) / (2 * qa))


def surface():
    """Each pole pixel's points on the cylinder (3 x 3 rays): position (X, h, Z) and normal; a mask of the pixels."""
    x0, y0, x1, y1 = BOX
    H, W = y1 - y0, x1 - x0
    S = 3
    P = np.zeros((H, W, S * S, 3)); N = np.zeros((H, W, S * S, 3)); ok = np.zeros((H, W), bool)
    for j in range(H):
        y = y0 + j; a, b = pole_cols(y)
        for i in range(W):
            x = x0 + i
            if not a <= x <= b or y + 0.5 >= foot_front(x): continue
            k = 0
            for sy in range(S):
                for sx in range(S):
                    px, py = x + (sx + 0.5) / S, y + (sy + 0.5) / S
                    t, s = (px - VPX) / F, (VPY - py) / F            # the ray: X = t Z, h = EYE + s Z
                    qa, qb, qc = t * t + 1, -2 * (t * XP + ZP), XP * XP + ZP * ZP - RP * RP
                    d = qb * qb - 4 * qa * qc
                    if d < 0: d = 0.0
                    Z = (-qb - np.sqrt(d)) / (2 * qa); X = t * Z
                    P[j, i, k] = (X, EYE + s * Z, Z)
                    nx, nz = (X - XP) / RP, (Z - ZP) / RP; nn = np.hypot(nx, nz) or 1.0
                    N[j, i, k] = (nx / nn, 0.0, nz / nn); k += 1
            ok[j, i] = True
    return P, N, ok


def neon_sources():
    """The neon's tube pixels and the emblem's, put back on the board's face: [(X, h, Z, weight, colour)]."""
    g = np.asarray(Image.open(A('ichiraku_neon_glow.webp')).convert('RGBA')).astype(float)
    out = []
    for j, i in zip(*np.nonzero(g[..., 3] > 40)):
        r, gg, b, a = g[j, i]; r, gg, b = r * a / 255, gg * a / 255, b * a / 255
        x, y = NEON_AT[0] + i + 0.5, NEON_AT[1] + j + 0.5
        if r > 110 and r > 1.7 * gg: col, w0 = NEON, r / 255.0           # a tube
        elif r > 120 and gg > 95 and b > 50 and x < 1146: col, w0 = MILK, 0.35 * (r + gg) / 510.0   # the emblem's milky disc
        else: continue
        Z = F * X_TUBES / (x - VPX)
        out.append((X_TUBES, EYE + (VPY - y) * Z / F, Z, w0 * Z ** 1.5 / F, col))   # (the tube's length a pixel shows)
    return out


def lamp_source(c):
    x, y = c; Z = F * X_LAMP / (x - VPX)
    return (X_LAMP, EYE + (VPY - y) * Z / F, Z)


def light(P, N, ok, srcs, cap=False):
    """The diffuse and the sheen of a set of point sources on each pole pixel (the mean over its rays): (H, W, 3) each."""
    V = np.stack([-P[..., 0], EYE - P[..., 1], -P[..., 2]], -1); V /= np.linalg.norm(V, axis=-1, keepdims=True)
    Dif = np.zeros(P.shape[:2] + (3,)); Spe = np.zeros(P.shape[:2] + (3,))
    for X, h, Z, w, col in srcs:
        L = np.stack([X - P[..., 0], h - P[..., 1], Z - P[..., 2]], -1); d2 = (L * L).sum(-1); Ld = L / np.sqrt(d2)[..., None]
        nl = np.clip((N * Ld).sum(-1), 0, None)
        if cap:                                    # (a lamp: its shade's edge, one crisp line: the pixel lit if most of its rays are)
            nl = nl * ((Ld[..., 1] >= np.cos(np.radians(CONE))).mean(-1, keepdims=True) >= 0.5)
        Hv = Ld + V; Hv /= np.linalg.norm(Hv, axis=-1, keepdims=True)
        nh = np.clip((N * Hv).sum(-1), 0, None); vh = np.clip((V * Hv).sum(-1), 0, 1)
        fr = SPEC['f0'] + (1 - SPEC['f0']) * (1 - vh) ** 5
        c = lin(col)
        Dif += (w * nl / d2).mean(-1)[..., None] * c
        Spe += (w * fr * (SPEC['m'] + 8) / 8 * nh ** SPEC['m'] * nl / d2).mean(-1)[..., None] * c
    return Dif * ok[..., None], Spe * ok[..., None]


def lift(ok):
    """Where a pixel takes a little more of the step it is in (MOTTLE of a step, never less): the concrete's lighter patches
    as tools/pole_texture.py wrapped it on the pole (its mottling, rain streaks and damp foot; above LIFT of its own mean
    light there), the steel bands' top edge, each conduit's edge toward the shop. Nothing is taken off: the concrete's
    darker streaks stay the painter's own pixels under the light."""
    import pole_texture as PT
    tex = PT.Concrete()
    x0, y0, x1, y1 = BOX
    v = np.ones((y1 - y0, x1 - x0))
    for j in range(y1 - y0):
        y = y0 + j; br = PT.body_rows(y)
        if br is None: continue
        a, b, cx, r = br
        xs = np.arange(a, b + 1)
        v[j, a - x0:b - x0 + 1] = tex.at(y, (xs - cx) / r, (xs + 1 - cx) / r, r)
    out = v > LIFT
    for yb, n in PT.BANDS:                         # (steel, standing proud: its top edge catches the light)
        if y0 <= yb < y1: out[yb - y0] = True
    for a, b in PT.CONDUITS:                       # (a small pipe: its side toward the shop)
        out[:, b - x0] = True
    return out & ok


def hue_of(c, sat):
    """A light's colour (linear, its brightest channel 1) taken back toward its own luminance: sat of it kept."""
    c = lin(c); y = c @ np.array([0.2126, 0.7152, 0.0722]); c = y + sat * (c - y); return c / c.max()


def cells(gain=GAIN_K):
    """The cells (the neon, the near lamp, and the far lamp's if it reaches a step): what each adds, sRGB, and its alpha.
    Each light's level in STEPS crisp steps from the light alone (its cosine, its distance, the lamp's shade), so its
    edges are clean lines; the concrete's lighter patches a little more of their step (lift)."""
    city = np.asarray(Image.open(A('layer_city_off.webp')).convert('RGBA')).astype(float)
    P, N, ok = surface()
    up = lift(ok)
    ns = neon_sources()
    tubes = [s for s in ns if s[4] == NEON]; milk = [s for s in ns if s[4] == MILK]
    one = lambda srcs, cap=False: [v.max(-1) for v in light(P, N, ok, [q[:4] + ((255, 255, 255),) for q in srcs], cap)]
    (Dt, St), (Dm, Sm) = one(tubes), one(milk)
    (Df, Sf), (Dn, Sn) = one([lamp_source(LAMPS[0]) + (1.0, LAMP)], True), one([lamp_source(LAMPS[1]) + (1.0, LAMP)], True)
    refN = (Dt + Dm)[ok].max(); refL = np.maximum(Df, Dn)[ok].max()   # (the neon at its own top; the two lamps one scale: same lamps)
    lamp = hue_of(LAMP, SAT['lamp'])
    out = []
    for name, D, S, ref, hue in (('neon', Dt + Dm, St + Sm, refN, None), ('far', Df, Sf, refL, lamp), ('near', Dn, Sn, refL, lamp)):
        q = (D + SPEC['k'] * S) / ref * gain                       # (its level, linear: 1 the top diffuse light on the pole)
        if hue is None:                                            # (the neon's colour: its red-orange, the emblem's milk in it
            sh = np.round(4 * Dm / np.maximum(Dt + Dm, 1e-12)) / 4  #  by its share, in quarter steps)
            hue = hue_of(NEON, SAT['neon']) * (1 - sh[..., None]) + hue_of(MILK, SAT['neon']) * sh[..., None]
        if name == 'neon':
            n = STEPS['neon']; step = np.clip(np.floor(q * n), 0, n)
            tone = lambda s: s / n
        else:
            n = STEPS['lamp']; step = np.clip(np.round(np.maximum(q, 0) ** (1 / GAMMA) * n), 0, n)
            tone = lambda s: (s / n) ** GAMMA
        step[~ok] = 0
        a = (step > 0) & ok
        tone = tone(step + MOTTLE * (up & a))                       # (never under its own step: no holes)
        add = srgb(tone[..., None] * GAIN[name] * hue)
        cell = np.zeros(add.shape[:2] + (4,)); cell[..., :3] = np.where(a[..., None], add, 0); cell[..., 3] = a * 255
        assert a.any(), name + ' lights nothing: drop its cell (street.js IRP lays three)'
        out.append((name, cell))
    return out, city


def atlas(cs):
    H = BOX[3] - BOX[1]; W = BOX[2] - BOX[0]
    at = np.zeros((H, W * len(cs), 4))
    for k, (_, c) in enumerate(cs): at[:, k * W:(k + 1) * W] = c
    return at


def save(a, path):
    Image.fromarray(np.round(np.clip(a, 0, 255)).astype(np.uint8), 'RGBA').save(path, 'WEBP', lossless=True, quality=100, method=6, exact=True)


def composite(city, cs, box=None):
    """The street's layer with the cells added (as the GPU adds them: sRGB values summed)."""
    out = city[..., :3].copy(); x0, y0, x1, y1 = BOX
    for _, c in cs: out[y0:y1, x0:x1] += c[..., :3] * (c[..., 3:] / 255)
    return np.clip(out, 0, 255)


def preview(d):
    os.makedirs(d, exist_ok=True)
    crop = (990, 170, 1290, 760)
    tiles = []
    for name, g in VARIANTS.items():
        cs, city = cells(g)
        im = composite(city, cs)[crop[1]:crop[3], crop[0]:crop[2]]
        tiles.append(im)
        Image.fromarray(im.astype(np.uint8)).save(os.path.join(d, f'pole_{name}_x1.png'))
        Image.fromarray(im.astype(np.uint8)).resize((im.shape[1] * 4, im.shape[0] * 4), Image.NEAREST).save(os.path.join(d, f'pole_{name}_x4.png'))
    base = city[crop[1]:crop[3], crop[0]:crop[2], :3]
    Image.fromarray(base.astype(np.uint8)).save(os.path.join(d, 'pole_before_x1.png'))
    print('written', d)


def main():
    if len(sys.argv) > 2 and sys.argv[1] == '--preview':
        preview(sys.argv[2]); return
    g, out = GAIN_K, A('pole_ichiraku.webp')
    if '--variant' in sys.argv:                    # (python3 tools/pole_ichiraku_light.py --variant NAME [OUT]: another strength)
        i = sys.argv.index('--variant'); g = VARIANTS[sys.argv[i + 1]]
        if len(sys.argv) > i + 2: out = sys.argv[i + 2]
    cs, _ = cells(g)
    save(atlas(cs), out)
    for n, c in cs: print(n, 'pixels lit', int((c[..., 3] > 0).sum()), 'max add', c[..., :3].reshape(-1, 3).max(0))


if __name__ == '__main__':
    main()
