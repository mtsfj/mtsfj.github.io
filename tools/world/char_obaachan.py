"""The old lady of the sweet shop, seated behind her counter, hands folded on it: an original character of the site.

    blender -b --factory-startup --python tools/world/char_obaachan.py -- --render DIR [--only compare,close,views,front,orbit]
    ... -- --glb                     writes assets/world_parts/char_obaachan.glb

build(collection) puts her at her place in the street: an armature 'obaachan' (at rest: her pose of the painting), the parts
skinned to it, and her stool. Her frame: she looks towards -Y, X is the viewer's right, z from the floor of the street; the
armature is turned 25 degrees towards the painting's eye. She is drawn at 1.45 m (standing), 15.3 m away, and brought to the
shop's true depth (tools/world/dagashiya.py) by the armature's scale K, the same on the screen: her seat at 13.01 m, just behind
the counter, her forearms on its top at 0.859 m (COUNTER), her soles at 0.34 m, on the platform there.
The proofs show her in the shop itself: --room tools/world/dagashiya.py, or the variable DAGASHIYA.
Measured on assets/poster_settled.webp (columns 184-223, rows 617-655) and drawn from tools/src/planches/obaa_*.png.
"""
import math
import os
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from char_common import *  # noqa: E402,F401,F403
from char_common import V  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
BOX = (164, 604, 244, 668)
K = .8505                                       # she is drawn 15.3 m away, 1.45 m tall, then brought to the shop's true depth, 13.01 m, along
DRAWN, TURN = V(-7.896, 15.30, 0.0), 25.0       # the eye's rays: smaller by K, the same in the painting
AT = tuple(V(0, 0, 1.41) + K * (DRAWN - V(0, 0, 1.41)))
COUNTER = .859                                  # the true counter's top, and as drawn:
FLOOR, TOP = .15, (COUNTER - AT[2]) / K
E = V(0, -.050, 1.195)                          # between her eyes' height, the middle of her head
HAIR, SKIN, WOOL, NAVY, PINK, LINEN, PALE, RED = '#bcb3b3', '#f4be96', '#822c2d', '#44435c', '#e4a3a4', '#d7b28c', '#c0b9ba', '#c14037'


# ================================================================ her clothes' cloths, painted
def tex_knit():
    """stocking stitch, 12 columns and 9 rows on 6 cm: its colour, its relief"""
    n = 512
    y, x = np.mgrid[0:n, 0:n] / n
    u, v = x * 12, y * 9
    c = u % 1.0
    s = np.where(c < .5, c * 2, (1 - c) * 2)                                  # 0 at a column's edge, 1 at its middle
    ph = (v + s * .62) % 1.0
    H = np.sqrt(np.clip(1 - ((ph - .5) / .54) ** 2, 0, 1)) * np.sqrt(np.clip(1 - ((s - .52) / .56) ** 2, 0, 1))
    fuzz = value_noise(n, 128, 3) * .6 + value_noise(n, 256, 4) * .4
    H = np.clip(H * .9 + fuzz * .16, 0, 1)
    tone = (.80 + .24 * value_noise(n, 5, 7)) * (.55 + .55 * H)
    a = srgb(WOOL) * V(.72, .83, 1.05) * tone[..., None] + V(.05, .03, .03) * (H ** 3)[..., None]
    return image('oba_knit', a), image('oba_knit_n', normal_map(H, .0016, (.06, .06)), True)


def tex_rib():
    """2 x 2 ribbing, 4 ribs on 4 cm"""
    n = 256
    y, x = np.mgrid[0:n, 0:n] / n
    r = .5 + .5 * np.cos(x * 4 * 2 * math.pi)
    st = .5 + .5 * np.cos((y * 8 + .35 * np.abs(((x * 8) % 1) - .5)) * 2 * math.pi)
    H = np.clip(r ** .7 * .8 + st * .2 * r, 0, 1)
    a = srgb(WOOL) * V(.72, .83, 1.05) * (.60 + .42 * H)[..., None]
    return image('oba_rib', a), image('oba_rib_n', normal_map(H, .0030, (.04, .04)), True)


def flower(a, cx, cy, R, turn, w, h, wrap=True):
    """a cherry blossom: five notched petals, its heart, its stamens (centre and radius in metres of a w x h metres picture)"""
    n, m = a.shape[:2]
    y, x = np.mgrid[0:n, 0:m]
    dx, dy = (x + .5) / m * w - cx, (1 - (y + .5) / n) * h - cy
    if wrap: dx, dy = (dx + w / 2) % w - w / 2, (dy + h / 2) % h - h / 2
    r, t = np.hypot(dx, dy) / R, np.arctan2(dy, dx) + turn
    k = ((t / (2 * math.pi) * 5) % 1 - .5) * 2                                 # -1..1 across a petal
    edge = (.50 + .50 * np.sqrt(np.clip(1 - np.abs(k) ** 2.4, 0, 1))) * (1 - .17 * np.exp(-(k / .17) ** 2))
    q = np.clip((edge - r) * R / (1.2 * w / m) + .5, 0, 1)
    lit = srgb('#e9b0b0') * (1 - np.clip(1 - r, 0, 1))[..., None] + srgb('#c47680') * np.clip(1 - r, 0, 1)[..., None]
    lit = lit * (1 - .16 * np.exp(-(np.abs(k) - 1) ** 2 / .012))[..., None]
    a[:] = a * (1 - q[..., None]) + lit * q[..., None]
    star = np.clip(1 - np.abs(np.sin(t * 5)) * 3.2 * r - np.abs(r - .22) * 2.6, 0, 1) * (r < .5)
    a[:] = a * (1 - star[..., None]) + srgb('#a83f55') * star[..., None]


def weave(n, threads, lo=.86):
    y, x = np.mgrid[0:n, 0:n] / n
    a, b = np.sin(x * threads * math.pi) ** 2, np.sin(y * threads * math.pi) ** 2
    ck = (np.floor(x * threads) + np.floor(y * threads)) % 2
    return lo + (1 - lo) * np.where(ck > 0, a, b)


def tex_kimono(name, flowers, size, seed=2):
    n = 1024
    a = np.ones((n, n, 1)) * srgb(NAVY) * .74 * (weave(n, 256, .80) * (.86 + .24 * value_noise(n, 9, seed)))[..., None]
    for cx, cy, R, t in flowers: flower(a, cx, cy, R, t, size, size)
    return image(name, a)


def tex_linen():
    n = 512
    H = weave(n, 128, .0) * .7 + value_noise(n, 170, 5) * .3
    a = srgb(LINEN) * (.84 + .13 * H + .10 * (value_noise(n, 6, 8) - .5) + .10 * (value_noise(n, 90, 9) - .5))[..., None]
    return image('oba_linen', a), image('oba_linen_n', normal_map(H, .0005, (.12, .12)), True)


def tex_hair():
    """u across the strands, v along them"""
    n = 512
    r = np.random.default_rng(5)
    s = np.zeros(n)
    for c, k in ((24, .30), (64, .34), (160, .36)): s += k * value_noise(n, c, c)[0]
    wav = np.array([np.roll(s, int(5 * math.sin(i / n * 2 * math.pi))) for i in range(n)])
    H = np.clip((wav - wav.min()) / (wav.max() - wav.min()), 0, 1)
    u = np.abs((np.arange(n) + .5) / n * 2 % 1 * 2 - 1)
    a = srgb(HAIR) * ((.72 + .09 * H) * (1.03 - .55 * u ** 5))[..., None]
    return image('oba_hair', a), image('oba_hair_n', normal_map(H, .0007, (.12, .30)), True)


FACE = (.2, .2, -.1, -.112)                     # the face's picture: its width, its height, its left and its bottom from E


def stroke(a, pts, w, col, k, soft=1.0):
    """a soft line drawn on the face's picture through pts (metres from E, x and z); w its half width (or one a point)"""
    n = a.shape[0]
    C = spline(pts, 60)
    W = np.interp(np.linspace(0, 1, 60), np.linspace(0, 1, len(np.atleast_1d(w))), np.atleast_1d(w)) if np.ndim(w) else np.full(60, w)
    y, x = np.mgrid[0:n, 0:n]
    X, Z = (x + .5) / n * FACE[0] + FACE[2], (1 - (y + .5) / n) * FACE[1] + FACE[3]
    lo, hi = C.min(0) - W.max() * 4, C.max(0) + W.max() * 4
    m = (X > lo[0]) & (X < hi[0]) & (Z > lo[1]) & (Z < hi[1])
    p = np.stack([X[m], Z[m]], 1)
    d = np.min(np.stack([length(p - c) / r for c, r in zip(C, W)], 1), 1)
    q = (k * np.exp(-d ** (2 / soft)))[:, None]
    a[m] = a[m] * (1 - q) + srgb(col) * q


def tex_face(far=False):
    """far: as the street sees her, an eye one pixel wide: the painting's dark mark, lids and lashes together"""
    n = 1024
    a = np.ones((n, n, 1)) * srgb(SKIN) * V(.995, 1.035, .985) * (.975 + .03 * (value_noise(n, 60, 1) - .5) + .03 * (value_noise(n, 14, 2) - .5))[..., None]
    y, x = np.mgrid[0:n, 0:n]
    X, Z = (x + .5) / n * FACE[0] + FACE[2], (1 - (y + .5) / n) * FACE[1] + FACE[3]
    Z = Z - askew(X, Z)
    for s in (-1, 1):
        for cx, cz, r, c, k in ((.046, -.033, .019, '#ee8f74', .32), (.034, .0, .020, '#d99874', .30), (.008, -.029, .007, '#e08c6c', .30)):
            q = (k * np.exp(-((X - s * cx) ** 2 + ((Z - cz) * 1.15) ** 2) / r ** 2))[..., None]
            a[:] = a * (1 - q) + srgb(c) * q
        S = lambda pts: [(s * p, q) for p, q in pts]
        line = '#b9734f'
        stroke(a, S([(.0135, -.026), (.021, -.034), (.0255, -.043), (.0275, -.050)]), (.0008, .0018, .0016, .0006), line, .42)          # nose to mouth
        stroke(a, S([(.024, -.0150), (.036, -.0188), (.049, -.0150)]), (.0005, .0009, .0004), line, .38)                              # under the eye
        stroke(a, S([(.028, -.0215), (.037, -.0240), (.046, -.0215)]), (.0004, .0007, .0003), line, .12)
        for t in (-.6, .1, .8): stroke(a, S([(.0570, .0005 + .002 * t), (.0615, .0015 + .0058 * t), (.0655, .0015 + .0095 * t)]), (.0007, .0007, .0003), line, .38)   # the corner of the eye
    for z, w, k in ((.0440, .025, .60), (.0520, .028, .52), (.0595, .018, .30)):                                                       # the forehead
        stroke(a, [(-w, z - .003), (-w * .5, z + .0006), (0, z - .0008), (w * .5, z + .0008), (w, z - .0028)], (.0003, .0008, .0007, .0008, .0003), line, k)
    # the lips, the smile's line
    stroke(a, [(-.016, -.0505), (-.008, -.0528), (0, -.0536), (.008, -.0528), (.016, -.0505)], (.0012, .0030, .0027, .0030, .0012), '#cc6f62', .72)
    stroke(a, [(-.014, -.0565), (0, -.0598), (.014, -.0565)], (.0010, .0028, .0010), '#d67a69', .62)
    stroke(a, [(-.0250, -.0500), (-.0180, -.0535), (-.009, -.0559), (0, -.0566), (.009, -.0559), (.0180, -.0535), (.0250, -.0500)], (.0006, .0008, .0008, .0008, .0008, .0008, .0006), '#7d352b', .85, .9)
    stroke(a, [(-.008, -.069), (0, -.0705), (.008, -.069)], (.0005, .0012, .0005), line, .28)
    if far:
        for s in (-1, 1):
            q = np.clip((1 - np.hypot((X - s * (EYE[0] - (.0042 if s > 0 else .0100))) / .0172, (Z - .0012) / .0140)) * 3.5, 0, 1)[..., None]
            a = a * (1 - q) + srgb('#1c0a05') * q
    return image('oba_face_far' if far else 'oba_face', a)


def tex_eye():
    """an eyeball seen from ahead, 2 r wide"""
    n = 256
    y, x = np.mgrid[0:n, 0:n]
    X, Z = (x + .5) / n * 2 - 1, 1 - (y + .5) / n * 2
    r = np.hypot(X, Z)
    st = lambda e, w: np.clip((e - r) / w + .5, 0, 1)[..., None]
    a = np.ones((n, n, 1)) * srgb('#dccabc')
    a = a * (1 - st(.66, .03)) + srgb('#1a0b07') * st(.66, .03)
    ir = srgb('#5c2f14') * (.75 + .5 * np.clip(-Z * 1.6 + .1, 0, 1))[..., None]
    a = a * (1 - st(.58, .05)) + ir * st(.58, .05)
    a = a * (1 - st(.32, .04)) + srgb('#0a0605') * st(.32, .04)
    for cx, cz, q, k in ((-.20, .26, .085, .92),):
        g = (k * np.clip((q - np.hypot(X - cx, Z - cz)) / .03 + .5, 0, 1))[..., None]
        a = a * (1 - g) + g
    return image('oba_eye', a)


# ================================================================ her head
EYE = V(.0362, -.0625, .0)                      # an eyeball, from E
RE = .0168


def skull(p):
    """her head with no ears, no eyes' sockets (p from E): what her hair lies on"""
    q = np.abs(p) * V(1, 0, 0) + p * V(0, 1, 1)
    d = ellipsoid(p, (0, .008, .036), (.0695, .092, .083))
    d = join(d, ellipsoid(p, (0, -.016, -.036), (.0550, .0635, .062)), .035)
    d = join(d, ellipsoid(q, (.0325, -.047, -.030), (.0290, .029, .027)), .024)
    d = join(d, ellipsoid(q, (.0235, -.037, -.0575), (.0240, .028, .022)), .024)
    return join(d, ellipsoid(p, (0, -.0585, -.0795), (.0195, .0175, .0150)), .026)


def askew(x, z):
    """her face is not the same on both sides: her smile goes up a little more on her left, a brow is higher"""
    k = np.tanh(x / .020)
    return .0013 * k * np.clip((-.036 - z) / .012, 0, 1) - .0009 * k * np.clip((z - .018) / .010, 0, 1)


WRINKLES = (([(.0135, -.0265), (.0215, -.0345), (.0262, -.0435), (.0278, -.0510)], .0016, .0030), ([(.0250, -.0165), (.0370, -.0212), (.0490, -.0170)], .0012, .0024),
            ([(.0285, -.0570), (.0300, -.0660), (.0270, -.0740)], .0010, .0030), ([(.0580, .0010), (.0650, .0060)], .0006, .0014), ([(.0585, -.0020), (.0655, -.0010)], .0006, .0014),
            ([(0, .0437), (.0130, .0448), (.0250, .0412)], .0006, .0017), ([(0, .0515), (.0150, .0526), (.0280, .0490)], .0006, .0017))


def wrinkles(q):
    """soft furrows, as hollows of her skin: from nose to mouth, under the eyes, beside the chin, the forehead"""
    out = np.zeros(len(q))
    for pts, dep, w in WRINKLES:
        C, d, at = np.array(pts), np.full(len(q), 9.0), np.zeros(len(q))
        for i in range(len(C) - 1):
            ab = C[i + 1] - C[i]; t = np.clip((q[:, [0, 2]] - C[i]) @ ab / (ab @ ab), 0, 1)
            e = length(q[:, [0, 2]] - C[i] - t[:, None] * ab); k = e < d; d[k], at[k] = e[k], (i + t[k]) / (len(C) - 1)
        end = np.clip((1 - at) / .25, 0, 1) * (1 if pts[0][0] == 0 else np.clip(at / .25 + .2, 0, 1))
        out += dep * end * (np.exp(-(d / w) ** 2) - .45 * np.exp(-((d - 2 * w) / (1.2 * w)) ** 2))
    return out * np.clip((-.025 - q[:, 1]) / .02, 0, 1)


def head(P):
    p = P - E
    p = p - np.stack([0 * p[:, 0], 0 * p[:, 0], askew(p[:, 0], p[:, 2])], 1)
    q = np.abs(p) * V(1, 0, 0) + p * V(0, 1, 1)
    d = skull(p)
    d = join(d, ellipsoid(q, (.028, -.0745, .0225), (.022, .008, .006)), .014)                      # the brow
    d = cut(d, ellipsoid(q, (.0370, -.090, .001), (.0195, .014, .0145)), .012)                       # the socket
    d = join(d, sphere(q, EYE, RE + .0012), .0070)                                                  # the lids
    u, w = q[:, 0] - EYE[0], q[:, 2]
    k = np.clip(1 - (u / .0146) ** 2, 0, 1)
    up, dn = .0069 * k ** .62 - .10 * u + .0004, -.0066 * k ** .8 - .07 * u + .0002
    op = np.maximum(np.maximum(w - up, dn - w), np.maximum(np.abs(u) - .0146, p[:, 1] - EYE[1]))
    d = cut(d, op, .0014)
    fold = cone(q, (EYE[0] - .014, -.0780, .0100), (EYE[0] + .001, -.0795, .0130), .0006, .0010)
    fold = np.minimum(fold, cone(q, (EYE[0] + .001, -.0795, .0130), (EYE[0] + .018, -.0705, .0050), .0010, .0005))
    d = cut(d, fold, .004)
    n = cone(p, (0, -.0745, .005), (0, -.0895, -.0235), .0054, .0084)                               # the nose
    n = join(n, ellipsoid(q, (.0084, -.0826, -.0250), (.0056, .0070, .0052)), .006)
    d = join(d, n, .013)
    d = cut(d, ellipsoid(q, (.0052, -.0878, -.0313), (.0026, .0036, .0022)), .003)
    # the mouth: soft lips, the smile's line, its corners
    d = join(d, ellipsoid(p, (0, -.0705, -.0560), (.023, .0070, .0125)), .014)
    d = join(d, ellipsoid(p, (0, -.0766, -.0610), (.0115, .0045, .0036)), .009)
    z = -.0566 + 9 * np.abs(p[:, 0]) ** 2
    d = cut(d, np.maximum(np.hypot(p[:, 2] - z, np.maximum(0, p[:, 1] + .0745) * .3) - .0003, np.maximum(np.abs(p[:, 0]) - .0205, p[:, 1] + .060)), .0016)
    d = join(d, ellipsoid(q, (.0360, -.0600, -.0300), (.0200, .0175, .0150)), .016)                # the cheeks a smile lifts
    d = d + wrinkles(q)
    # the ear
    R = rot(0, 0, -20)
    e = ellipsoid(q, (.0700, .0020, -.0125), (.0085, .0150, .0250), R)
    e = cut(e, ellipsoid(q, (.0790, -.0025, -.0090), (.0060, .0088, .0150), R), .004)
    e = join(e, ellipsoid(q, (.0680, -.0050, -.0340), (.0055, .0066, .0066)), .006)
    d = join(d, e, .005)
    # the neck, the top of her chest in her collar
    d = join(d, cone(p, (0, .030, -.055), (0, .050, -.140), .0385, .0360), .018)
    d = join(d, np.maximum(torso(P) + .0075, P[:, 2] - 1.060), .010)
    return np.maximum(d, .985 - P[:, 2])


HC = V(0, .012, .030)                           # the hair's middle, from E; its lobes run from its edge to the bun, on the axis HB
HB = V(0, .70, .7141)
HQ = V(0, -.7141, .70)
LOBES = 9


def hair_edge():
    """the hairline: its angle from the bun's axis for each turn round it"""
    pts = []
    for x, y, z in ((0, -.0745, .0715), (.029, -.069, .0680), (.051, -.054, .0550), (.0630, -.038, .0380), (.0675, -.022, .0110), (.0700, .010, .0060),
                    (.0720, .028, -.020), (.055, .056, -.056), (.030, .070, -.074), (0, .076, -.079)):
        v = V(x, y, z) - HC; v /= length(v)
        pts.append((math.atan2(v @ HQ, v[0]), math.acos(v @ HB)))
    a = [(p, t) for p, t in pts] + [(math.pi - p, t) for p, t in pts[1:-1]]
    a = sorted((p % (2 * math.pi), t) for p, t in a)
    a = [(p - 2 * math.pi, t) for p, t in a] + a + [(p + 2 * math.pi, t) for p, t in a]
    return np.array(a)


def hair(coll, mat):
    ed = hair_edge()
    per, rows = 10, 20
    r = np.random.default_rng(4)
    c = LOBES * per
    # the lobes: not all as wide, one centred on the forehead
    w = 1 + .22 * np.cos(np.arange(LOBES) * 2 * math.pi / LOBES * 2) + .42 * (r.random(LOBES) - .5)
    lim = np.concatenate([[0], np.cumsum(w / w.sum())]) * 2 * math.pi + math.pi / 2 - w[0] / w.sum() * math.pi
    ph, tt, li = [], [], []
    for i in range(LOBES):
        for j in range(per):
            q = j / per * 2 - 1
            q = math.copysign(abs(q) ** .85, q)                              # (closer columns by the grooves)
            ph.append(lim[i] + (lim[i + 1] - lim[i]) * (q + 1) / 2); tt.append(q); li.append(i)
    ph, tt, li = np.array(ph), np.array(tt), np.array(li)
    amp, tw = .60 + .6 * r.random(LOBES), (r.random(LOBES) - .5) * .24
    G, uv = np.zeros((rows, c, 3)), np.zeros((rows, c + 1, 2))
    ss = np.concatenate([np.linspace(.10, .74, 10), np.linspace(.79, 1.0, rows - 10)])
    for i, s in enumerate(ss):
        a = ph + (.10 * math.sin(s * 5.5) + tw[li]) * s * np.sin(ph * 1.0 - .3)
        te = np.interp(a % (2 * math.pi), ed[:, 0], ed[:, 1])
        t = te * s
        D = np.cos(t)[:, None] * HB + np.sin(t)[:, None] * (np.cos(a)[:, None] * V(1, 0, 0) + np.sin(a)[:, None] * HQ)
        rr = np.full(c, .10)
        for _ in range(12): rr = rr - skull(HC + D * rr[:, None])
        side = np.abs(D[:, 0]) ** 1.5
        low = np.clip(-D[:, 2], 0, 1)
        T = .0195 + .0185 * side - .001 * low + .004 * np.clip(-D[:, 1], 0, 1)
        T = T * (.80 + .20 * math.sin(min(1, s / .55) * math.pi / 2))
        roll = math.sqrt(max(0, 1 - max(0, (s - .80) / .20) ** 2)) if s > .80 else 1.0
        puff = 1 + .10 * np.sin(s * 9 + li * 1.7) * side                     # soft waves down the sides
        lobe = np.sqrt(np.clip(1 - .93 * tt ** 2, 0, 1))
        dep = (.0140 * amp[li]) * (.35 + .65 * min(1, s / .4))
        h = T * roll * puff - dep * (1 - lobe) * (.25 + .75 * roll) - .0035 * (1 - roll)
        G[i] = E + HC + D * (rr + h)[:, None]
        uv[i, :c, 0], uv[i, c, 0] = np.arange(c) / per * .5, LOBES * .5
        uv[i, :, 1] = s * .16 / .30
    ob = grid('obaachan_hair', G, coll, mat, uv, wrap=True)
    bun_c = E + HC + HB * .121
    # the bun: a turned coil, ribbed
    nr, nc = 12, 54
    B = np.zeros((nr, nc, 3)); buv = np.zeros((nr, nc + 1, 2))
    for i in range(nr):
        t = math.radians(5 + 145 * i / (nr - 1))
        a = np.arange(nc) * 2 * math.pi / nc
        tw_ = a * 9 + 2.6 * t
        rib = np.abs(np.cos(tw_ / 2)) ** .55
        R = .0540 * (.80 + .20 * rib)
        k = math.sin(t)
        B[i] = bun_c + np.outer(np.cos(t) * R * .80, HB) + (np.sin(t) * R)[:, None] * (np.cos(a)[:, None] * V(1, 0, 0) + np.sin(a)[:, None] * HQ)
        buv[i, :, 0], buv[i, :, 1] = np.arange(nc + 1) / nc * 4.5, t * .05 / .30
    bun = grid('obaachan_bun', B, coll, mat, buv, wrap=True, cap=True)
    # a twist round the bun's foot
    a = np.linspace(0, 2 * math.pi, 40, endpoint=False)
    C = bun_c - HB * .024 + .0465 * (np.cos(a)[:, None] * V(1, 0, 0) + np.sin(a)[:, None] * HQ)
    foot = tube('obaachan_bunfoot', C, .0095 + .0015 * np.sin(a * 9), coll, mat, 8, closed=True, up=HB)
    # fine hairs: along her hairline, swept into the mass; a few loose ones at the temples and the nape
    fine = []
    for i in range(34):
        a = (i + r.random()) / 34 * 2 * math.pi
        te = float(np.interp(a, ed[:, 0], ed[:, 1]))
        loose = math.sin(a) < .25
        if not loose: continue
        pts = []
        for j, (q, h) in enumerate(((.97, .004), (1.03, .0030), (1.09, .0045), (1.14 + .04 * r.random(), .0085))):
            w_ = a + (r.random() - .5) * .10 * j
            D = math.cos(te * q) * HB + math.sin(te * q) * (math.cos(w_) * V(1, 0, 0) + math.sin(w_) * HQ)
            x = .10
            for _ in range(12): x = x - skull((HC + D * x)[None])[0]
            pts.append(E + HC + D * (x + h))
        fine.append(tube('w', spline(pts, 6), np.linspace(.0009, .0003, 6), coll, mat, 3, cap=False))
    return [ob, bun, foot] + fine, bun_c


# ================================================================ her body, her clothes
Zs = (.56, .62, .70, .80, .90, .985, 1.045, 1.082, 1.115)
A_ = (.160, .160, .150, .137, .136, .140, .114, .080, .058)
B_ = (.128, .130, .119, .112, .122, .130, .113, .080, .057)
Y_ = (.030, .028, .023, .029, .055, .080, .079, .053, .021)


def torso(P, g=0.0):
    """her trunk under her kimono, g wider"""
    z = np.clip(P[:, 2], Zs[0], Zs[-1])
    a, b, y0 = (interp(Zs, q, z) for q in (A_, B_, Y_))
    a, b = a + g, b + g
    x, y = P[:, 0], P[:, 1] - y0
    k0 = np.sqrt((x / a) ** 2 + (y / b) ** 2)
    k1 = np.sqrt((x / a ** 2) ** 2 + (y / b ** 2) ** 2)
    return k0 * (k0 - 1) / np.maximum(k1, 1e-6) * .85


SH, EL, WR, HA = V(.120, .042, .999), V(.206, -.118, TOP + .058), V(.094, -.236, TOP + .037), V(.064, -.247, TOP + .030)
OPEN_Z = (.55, .70, .80, .90, .975, 1.04, 1.095, 1.13)
OPEN_W = (.106, .102, .100, .101, .091, .070, .058, .056)


def arm_t(q):
    """along her arm: 0 the shoulder, 1 the elbow, 2 the wrist; the distance to its line"""
    out = []
    for a, b in ((SH, EL), (EL, WR)):
        ab = b - a
        t = np.clip(((q - a) @ ab) / (ab @ ab), 0, 1)
        out.append((t, length(q - a - t[:, None] * ab)))
    (t0, d0), (t1, d1) = out
    return np.where(d0 < d1, t0, 1 + t1), np.minimum(d0, d1)


def sleeve(P):
    q = np.abs(P) * V(1, 0, 0) + P * V(0, 1, 1)
    d = join(cone(q, SH, EL, .054, .050), cone(q, EL, WR, .054, .0360), .030)
    # its folds: rings that slant round the elbow, softer up the arm
    t, _ = arm_t(q)
    ax = (q - EL) @ V(.2, -.75, -.62)
    w = np.sin(t * 30 + ax * 34 + 1.4 * np.sin(q[:, 2] * 40))
    d = d - .0044 * w * np.exp(-((t - 1.0) / .42) ** 2) - .0026 * np.sin(t * 17 + ax * 22) * np.exp(-((t - .4) / .4) ** 2)
    return -join(-d, -(TOP + .0015 - P[:, 2]), .012)                              # flat where it lies on the counter


def outer(P):
    """the cardigan's outside, whole"""
    b = torso(P, .0150)
    b = b - .0022 * np.sin(np.arctan2(P[:, 1], P[:, 0]) * 9 + P[:, 2] * 9) * np.clip((1.0 - P[:, 2]) / .2, 0, 1)
    b = b + .0100 * np.exp(-((P[:, 2] - .765) / .022) ** 2) - .0052 * np.exp(-((np.abs(P[:, 2] - .765) - .036) / .022) ** 2) * (1 + np.sin(np.arctan2(P[:, 1], P[:, 0]) * 21))   # (the apron's belt pinches it)
    return join(b, sleeve(P), .045)


def opening(P):
    w = np.interp(P[:, 2], OPEN_Z, OPEN_W)
    f = np.maximum(np.abs(P[:, 0]) - w, P[:, 1] - .012)
    n = np.hypot(P[:, 0] / .062, (P[:, 1] - .010) / .058) * .058 - .058              # her neck
    return np.minimum(f, np.maximum(n, 1.035 - P[:, 2]))


def cardigan(P):
    d = outer(P)
    t = np.maximum(d, -(d + .010))
    t = cut(t, opening(P), .007)
    back = 1.106
    t = common(t, P[:, 2] - back, .008)
    t = common(t, .592 - P[:, 2], .006)
    q = np.abs(P) * V(1, 0, 0) + P * V(0, 1, 1)
    end = (q - WR) @ ((WR - EL) / length(WR - EL)[None])
    return common(t, np.where(arm_t(q)[0] > 1.5, end + .013, -.05), .004)


def lay(d, C, n=26, reach=.30):
    """points of the field d reached from C along the directions n (outwards)"""
    lo, hi = np.zeros(len(C)), np.full(len(C), reach)
    for _ in range(26):
        m = (lo + hi) / 2
        i = d(C + n * m[:, None]) < 0
        lo, hi = np.where(i, m, lo), np.where(i, hi, m)
    return C + n * lo[:, None]


def rope(name, C, N, coll, mat, a=.0074, b=.0013, r=.0056, pitch=.037):
    """a cable of the knitting: two strands turning round each other along C, half sunk in the cloth of normals N"""
    L = np.concatenate([[0], np.cumsum(length(np.diff(C, axis=0)))])
    m = max(8, int(L[-1] / pitch * 5))
    s = np.linspace(0, L[-1], m)
    C, N = (np.stack([np.interp(s, L, q[:, i]) for i in range(3)], 1) for q in (C, N))
    N /= length(N)[:, None]
    T = np.gradient(C, axis=0); T /= length(T)[:, None]
    S = np.cross(T, N)
    out = []
    fade = np.clip(np.minimum(s, L[-1] - s) / .018, 0, 1); a, b = a * fade[:, None], (b * fade)
    for k in (0, math.pi):
        w = s / pitch * math.pi + k
        D = C + a * np.sin(w)[:, None] * S + (b * np.cos(w) + .0002 - .004 * (1 - fade))[:, None] * N
        t = np.gradient(D, axis=0); t /= length(t)[:, None]
        n = N - t * (N * t).sum(1)[:, None]; n /= length(n)[:, None]
        q = np.cross(t, n)
        e = np.radians((200, 125, 55, -20))
        out.append(grid(name, D[:, None] + r * (np.cos(e)[None, :, None] * q[:, None] + .50 * np.sin(e)[None, :, None] * n[:, None]), coll, mat, np.stack(np.meshgrid(s / .045, np.linspace(0, 2 / 12, 4), indexing='ij')[::-1], -1)))
    return out


def cables(coll, mat):
    f = outer
    out = []
    ang = lambda x0, y0, a, z: (np.stack([np.full(len(z), x0), np.full(len(z), y0), z], 1), np.stack([np.cos(a), np.sin(a), np.zeros(len(z))], 1))
    for s in (-1, 1):
        # down each front, from the shoulder
        z = np.linspace(1.045, .615, 40)
        x = np.interp(z, OPEN_Z, OPEN_W) + .027
        trunk = lambda P: torso(P, .0150)                                         # (it goes under the sleeve, not over it)
        C = lay(trunk, np.stack([s * x, np.full(40, .0), z], 1), np.tile(V(0, -1, 0), (40, 1)))
        out += rope('c', C, gradient(trunk, C, .004), coll, mat)
        # along the sleeve, over the shoulder, twice
        for tilt in (0.0, 1.0):
            t = np.linspace(-.05, 1.95, 60)
            A = np.where(t[:, None] < 1, SH + (EL - SH) * t[:, None], EL + (WR - EL) * (t[:, None] - 1))
            for _ in range(5): A[1:-1] = (A[:-2] + A[1:-1] * 2 + A[2:]) / 4
            tan = np.gradient(A, axis=0); tan /= length(tan)[:, None]
            up = V(.45, -.70, .45) if tilt == 0 else V(.65, .65, .35)
            n = up - tan * (tan @ up)[:, None]; n /= length(n)[:, None]
            C = lay(f, A * V(s, 1, 1), n * V(s, 1, 1), reach=.12)
            out += rope('c', C, gradient(f, C, .004), coll, mat)
    for x in (-.075, 0, .075):                                                     # down her back
        z = np.linspace(1.010, .615, 40)
        C = lay(f, np.stack([np.full(40, x), np.full(40, .02), z], 1), np.tile(V(0, 1, 0), (40, 1)))
        out += rope('c', C, gradient(f, C, .004), coll, mat)
    return out


def knit_uv(ob):
    def fn(P, fi, ls):
        q = np.abs(P) * V(1, 0, 0) + P * V(0, 1, 1)
        first = ls[fi]
        n = np.bincount(fi)
        cen = np.stack([np.bincount(fi, P[:, i]) for i in range(3)], 1) / n[:, None]
        cq = np.abs(cen) * V(1, 0, 0) + cen * V(0, 1, 1)
        arm = (sleeve(cen) < torso(cen, .015) - .004)[fi]
        t, _ = arm_t(q)
        seg = (arm_t(cq)[0] > 1)[fi]
        a0, b0 = np.where(seg[:, None], EL, SH), np.where(seg[:, None], WR, EL)
        T = (b0 - a0) / length(b0 - a0)[:, None]
        r = q - a0
        l = (r * T).sum(1) + np.where(seg, length(EL - SH), 0)
        s1 = np.cross(T, V(.35, .80, -.45)); s1 /= length(s1)[:, None]
        s2 = np.cross(T, s1)
        an = np.arctan2((r * s2).sum(1), (r * s1).sum(1)) / (2 * math.pi)
        bn = np.arctan2(P[:, 0], P[:, 1] - .015) / (2 * math.pi)
        an, bn = (v - np.round(v - v[first]) for v in (an, bn))
        return np.where(arm[:, None], np.stack([an * 6, l / .06], 1), np.stack([bn * 14, P[:, 2] / .06], 1))
    map_uv(ob, fn)


def band(name, C, N, width, thick, coll, mat, lift=.0, uvs=(.04, .04), round_=.0015, cols=4, side=None):
    """a flat strip lying on a surface along C, whose normals are N"""
    T = np.gradient(C, axis=0); T /= length(T)[:, None]
    S = np.cross(T, N) if side is None else side
    S = S / length(S)[:, None]
    e = np.linspace(-1, 1, cols)
    w = np.broadcast_to(np.asarray(width, float), (len(C),))
    G = C[:, None] + (w[:, None] * e[None] / 2)[..., None] * S[:, None] + (lift + thick + round_ * (1 - e[None] ** 2))[..., None] * N[:, None]
    L = np.concatenate([[0], np.cumsum(length(np.diff(C, axis=0)))])
    uv = np.stack([np.broadcast_to(L[:, None], (len(C), cols)) / uvs[0], (w[:, None] * (e[None] + 1) / 2) / uvs[1]], -1)
    return grid(name, G, coll, mat, uv, thick=thick)


def ribbing(coll, mat):
    """the cardigan's ribbed cuffs, its hem, the band along its fronts and round her neck"""
    out = []
    T = (WR - EL) / length(WR - EL)
    for s in (-1, 1):
        n = 32
        a = np.arange(n) * 2 * math.pi / n
        s1 = np.cross(T, V(0, 0, 1)); s1 /= length(s1); s2 = np.cross(s1, T)
        G = []
        for l, r in ((-.033, .0330), (-.029, .0390), (-.017, .0395), (-.002, .0370), (.010, .0345), (.0140, .0318), (.0120, .0275), (-.012, .0250)):
            p = WR + T * l + r * (np.cos(a)[:, None] * s1 + np.sin(a)[:, None] * s2)
            p[:, 2] = np.maximum(p[:, 2], TOP + .001)
            G.append(p * V(s, 1, 1))
        uv = np.stack(np.meshgrid(np.linspace(0, 1.2, 8), np.arange(n + 1) / n * 6, indexing='ij')[::-1], -1)
        G = np.array(G)
        out.append(grid('r', G if s > 0 else G[:, ::-1], coll, mat, uv, wrap=True))
    # the fronts' band: up one front, round the neck, down the other
    z = np.linspace(.600, 1.05, 22)
    side = [V(np.interp(q, OPEN_Z, OPEN_W) + .004, -.02, q) for q in z]
    R = lay(lambda P: torso(P, .0150), np.array(side), np.tile(V(0, -1, 0), (22, 1)))
    a = np.radians((-22, 8, 38, 66, 90))
    neck = lay(outer, np.stack([np.zeros(5), np.full(5, .014), (1.086, 1.096, 1.100, 1.101, 1.101)], 1), np.stack([np.cos(a), np.sin(a), np.zeros(5)], 1))
    half = np.concatenate([R[:-1], neck[:-1]])
    C = spline(np.concatenate([half, neck[-1:], half[::-1] * V(-1, 1, 1)]), 56)
    N = gradient(lambda P: torso(P, .0150), C, .006)
    out.append(band('r', C, N, .024, .0035, coll, mat, lift=-.0010, uvs=(.04, .10), round_=.002))
    # the hem
    a = np.linspace(math.radians(-90 + 42), math.radians(270 - 42), 44)
    C = lay(outer, np.stack([np.zeros(44), np.full(44, .028), np.full(44, .606)], 1), np.stack([np.cos(a), np.sin(a), np.zeros(44)], 1))
    N = gradient(outer, C, .006); N[:, 2] = 0; N /= length(N)[:, None]
    out.append(band('r', C, N, .040, .003, coll, mat, uvs=(.04, .08), side=np.tile(V(0, 0, 1.0), (44, 1))))
    return out


def on_body(x, z, g):
    """points of her trunk's front, g over it, at x and height z"""
    x, z = np.broadcast_arrays(np.asarray(x, float), np.asarray(z, float))
    n = x.size
    P = lay(lambda p: torso(p, g), np.stack([x.ravel(), np.full(n, .0), z.ravel()], 1), np.tile(V(0, -1, 0), (n, 1)))
    return P.reshape(*x.shape, 3)


def chest_uv(P): return np.stack([P[..., 0] / .4 + .5, (P[..., 2] - .75) / .4], -1)


def collars(coll, navy, pale):
    """the crossed collars: a pale one against her neck, the kimono's own over it; her left side over her right one"""
    out = []
    for s, up in ((-1, 0.0), (1, .0062)):
        pts = [V(-s * .012, .074, 1.105), V(s * .036, .060, 1.108), V(s * .055, .024, 1.109), V(s * .054, -.012, 1.101), V(s * .043, -.040, 1.087), V(s * .024, -.066, 1.063),
               V(s * .003, -.084, 1.034), V(-s * .020, -.092, .984), V(-s * .046, -.093, .948), V(-s * .056, -.093, .915)]
        C = spline(pts, 26)
        f = lambda p: torso(p, 0)
        N = gradient(f, C, .006)
        C = C - N * f(C)[:, None]
        T = np.gradient(C, axis=0); T /= length(T)[:, None]
        S = np.cross(T, N); S /= length(S)[:, None]
        S *= np.sign((S * (V(0, .0, 1.12) - C)).sum(1).mean())                       # towards her neck
        k = np.interp(np.arange(26), (0, 7, 25), (.4, 1, 1))[:, None]
        low = np.ones(len(C))[:, None]                      # (they go under the bib)
        # below the crossing the pale one is inside, and the under one goes behind the over one
        n = 6 + int(np.argmax(s * C[5:, 0] < -.004))
        tp = np.interp(np.arange(n), (n - 6, n - 1), (1, 0))                        # (it slips under, to a point)
        out.append(band('collar_pale', C[:n] + (S * .0150 * k)[:n] * (.25 + .75 * tp[:, None]), N[:n], .008 + .022 * tp, .0020, coll, pale, lift=((.0034 + up) * low)[:n], round_=.0014, side=S[:n]))
        n = int(np.argmax(C[:, 2] < .938)) if s > 0 else n + 2                        # (down behind the bib's edge)
        out.append(band('collar_navy', (C - S * .0130)[:n], N[:n], .036, .0028, coll, navy, lift=((.0036 + up) * low - .006 * (1 - low))[:n], round_=.0020, side=S[:n]))
        map_uv(out[-1], lambda P, fi, ls: chest_uv(P))
        # what would show below the bib's edge is tucked behind it
        P = verts(out[-1]); set_verts(out[-1], P - gradient(f, P, .006) * (.016 * np.clip((.953 - P[:, 2]) / .008, 0, 1))[:, None])
    return out


LAP = ((.035, .72), (.028, .67), (.008, .612), (-.060, .588), (-.150, .586), (-.250, .586), (-.325, .570), (-.368, .515), (-.378, .43), (-.374, .335))
LAP_W = (.138, .150, .160, .168, .170, .160, .150, .142, .138, .140)
LAP_H = (.088, .094, .092, .086, .082, .080, .076, .070, .064, .062)


def lap_point(s, a, g=0.0):
    """her kimono from the waist, over her knees, to mid-calf: s 0-1 along it, a the angle round it (90 degrees: its front)"""
    x = np.linspace(0, 1, len(LAP))
    C = spline([(y, z) for y, z in LAP], 200)
    i = np.linspace(0, 1, 200)
    L = np.concatenate([[0], np.cumsum(length(np.diff(np.array(LAP), axis=0)))]); L /= L[-1]
    y, z = np.interp(s, i, C[:, 0]), np.interp(s, i, C[:, 1])
    d = np.gradient(C, axis=0); d /= length(d)[:, None]
    for _ in range(14): d[1:-1] = (d[:-2] + d[1:-1] * 2 + d[2:]) / 4
    ty, tz = np.interp(s, i, d[:, 0]), np.interp(s, i, d[:, 1])
    w, h = interp(L, LAP_W, s) + g, interp(L, LAP_H, s) + g
    c, q = np.cos(a), np.sin(a)
    k = (np.abs(c) ** 2.5 + np.abs(q) ** 2.5) ** (-1 / 2.5)
    u, v = c * k, q * k
    dip = .012 * np.clip((.75 - s) / .25, 0, 1) * np.exp(-(u / .22) ** 2) * np.clip(v, 0, 1) * np.clip((s - .35) / .2, 0, 1)         # between her legs
    fold = .0030 * np.sin(a * 9 + s * 5) * np.clip((s - .45) / .4, 0, 1)
    h2 = (h + fold) * v - dip
    X_ = (w + fold) * u
    return np.stack([X_, y + tz * h2 * 1.0, z - ty * h2], -1)


def bib_folds(x, z):
    """the bib's cloth, drawn in by its belt: soft pleats that open upwards, a slack under the hem; x -1 to 1 across it"""
    u = np.clip((.905 - z) / .11, 0, 1)
    f = .0042 * u * (np.abs(np.sin(x * 5.2 + .5 * np.sin(z * 30) + .4)) ** 1.5 - .4)
    return (f + .0030 * np.exp(-((z - .868 + .030 * x * x) / .012) ** 2) * np.cos(x * 1.4) + .0022 * np.exp(-((z - .925 + .018 * x) / .008) ** 2)) * np.clip((1 - np.abs(x)) / .2, 0, 1)


def lower(coll, m):
    out = {}
    r, c = 25, 36
    s, a = np.meshgrid(np.linspace(0, 1, r), np.arange(c) * 2 * math.pi / c, indexing='ij')
    G = lap_point(s, a)[:, ::-1]
    cG = G[-1:].mean(1, keepdims=True)
    G = np.concatenate([G, cG + (G[-1:] - cG) * V(.965, .93, 1) + V(0, 0, .001), cG + (G[-1:] - cG) * V(.94, .88, 1) + V(0, 0, .030)])   # (its hem turned in)
    D = np.concatenate([G, G[:, :1]], 1)
    u = np.concatenate([np.zeros((len(D), 1)), np.cumsum(length(np.diff(D, axis=1)), 1)], 1)
    u -= u[:, c // 2:c // 2 + 1] * .5
    v = np.concatenate([np.zeros((1, c + 1)), np.cumsum(length(np.diff(D, axis=0)), 0)])
    v = np.repeat(np.max(v, 1, keepdims=True) * .92, c + 1, 1)
    out['skirt'] = grid('obaachan_skirt', G, coll, m['navy'], np.stack([u / .4, v / .4], -1), wrap=True)
    # the kimono's overlap: the edge of its front, down to the hem
    sk = lap_point(np.linspace(.42, .995, 26), np.full(26, math.radians(62)), .0022)
    edge = band('obaachan_overlap', sk, grid_normals(lap_point(*np.meshgrid(np.linspace(.42, .995, 26), np.radians([60, 62, 64]), indexing='ij'))[:, ::-1])[:, 1], .012, .0016, coll, m['navy'], uvs=(.4, .4))
    out['skirt'] = merge('obaachan_skirt', [out['skirt'], edge], coll)
    # the apron over it, down to her shins
    r, c = 22, 15
    s, a = np.meshgrid(np.linspace(.02, .86, r), np.linspace(-1, 1, c), indexing='ij')
    a = math.pi / 2 + a * np.radians(interp((0, .25, .5, 1), (56, 66, 72, 74), s))
    G = lap_point(s, a, .0085 + .0100 * (1 - np.abs(np.sin(a * 5.5 + s * 2.5))) ** 1.6 * np.clip((s - .3) / .3, 0, 1))
    uv = np.stack(np.meshgrid(np.linspace(0, .60, r) / .12, np.linspace(0, .34, c) / .12, indexing='ij')[::-1], -1)
    ap = grid('obaachan_apron', G[:, ::-1], coll, m['linen'], uv, thick=.0028)
    hem = [tube('h', lap_point(np.full(24, .85), np.radians(np.linspace(17, 163, 24)), .0096 + .0100 * (1 - np.abs(np.sin(np.radians(np.linspace(17, 163, 24)) * 5.5 + .85 * 2.5))) ** 1.6), .0011, coll, m['linen_dark'], 5)]
    # its bib, with its band and its pocket's seams
    X_, Z_ = np.meshgrid(np.linspace(-1, 1, 27), np.linspace(.640, .948, 27))
    w = np.interp(Z_, (.64, .80, .90, .948), (.124, .116, .109, .098))
    G = on_body(X_ * w, Z_, .0140)
    G = G - bib_folds(X_, Z_)[..., None] * V(0, 1, 0)
    bib = grid('b', G, coll, m['linen'], np.stack([X_ * w / .12, Z_ / .12], -1), thick=.0028)
    def line(x, z, r=.0010, g=.0150):
        x, z = np.broadcast_arrays(np.asarray(x, float), np.asarray(z, float))
        return tube('h', on_body(x, z, g) - bib_folds(x / np.interp(z, (.64, .80, .90, .948), (.124, .116, .109, .098)), z)[:, None] * V(0, 1, 0), r, coll, m['linen_dark'], 5)
    def stitches(x0, z0, x1, z1, n):
        t = np.linspace(0, 1, n)[:, None]
        for i in range(n): parts.append(line(x0 + (x1 - x0) * np.array([i, i + .55]) / n, z0 + (z1 - z0) * np.array([i, i + .55]) / n, .0007, .0152))
    q = np.linspace(-1, 1, 13)
    parts = [bib, line(q * .106, np.full(13, .898), .0012), line(np.full(8, -.045), np.linspace(.898, .80, 8)), line(np.full(8, .045), np.linspace(.898, .80, 8))]
    stitches(-.094, .9405, .094, .9405, 26); stitches(-.103, .892, .103, .892, 28)
    for s_ in (-1, 1): stitches(s_ * .0500, .888, s_ * .0500, .800, 12)
    top = band('b', on_body(q * .0975, np.full(13, .9485), .0136), np.tile(V(0, -1, .1), (13, 1)), .004, .0012, coll, m['linen'], uvs=(.12, .12), side=np.tile(V(0, 0, 1.0), (13, 1)))
    # the straps, up to her shoulders under the cardigan
    for s_ in (-1, 1):
        z = np.linspace(.900, 1.062, 12)
        P = on_body(s_ * np.linspace(.086, .071, 12), z, .0120 - .006 * np.clip((.945 - z) / .03, 0, 1))
        parts.append(band('b', P, gradient(torso, P, .006), .024, .0012, coll, m['linen'], uvs=(.12, .12)))
    out['apron'], out['bib'] = [ap] + hem, parts + [top]
    return out


def bow(coll, mat):
    """the apron's ties round the cardigan's back, and their bow"""
    a = np.radians(np.linspace(-16, 196, 28))
    C = lay(lambda P: torso(P, .0150), np.stack([np.zeros(28), np.full(28, .018), np.full(28, .765) + .006 * np.cos(a * 2)], 1), np.stack([np.cos(a), np.sin(a), np.zeros(28)], 1), reach=.19)
    N = gradient(outer, C, .01); N[:, 2] = 0; N /= length(N)[:, None]
    out = [band('t', C, N, .024, .0030, coll, mat, lift=.0030, uvs=(.12, .12), side=np.tile(V(0, 0, 1.0), (28, 1)))]
    y = lay(outer, V(0, .02, .765)[None], V(0, 1, 0)[None])[0][1] + .006
    for s in (-1, 1):
        # a flat loop lying on the wool, drooping: out in front, back behind, its cloth upright
        p = [(.004, .004, 0), (.026, .015, .004), (.056, .017, -.004), (.076, .008, -.016), (.060, .001, -.014), (.030, .001, -.006), (.004, .000, 0)]
        C = spline([V(s * q[0], y + q[1] - .28 * q[0], .765 + q[2]) for q in p], 17)
        T = np.gradient(C, axis=0); T /= length(T)[:, None]
        Y = np.tile(V(s * .30, 0, 1.0), (17, 1))
        w = np.interp(np.linspace(0, 1, 17), (0, .15, .35, .5, .65, .85, 1), (.012, .030, .040, .038, .038, .028, .012))
        nn = np.cross(T, Y); nn /= length(nn)[:, None]
        out.append(band('t', C, nn, w, .0018, coll, mat, uvs=(.12, .12), round_=.004, side=Y))
        tail = [(0, .002, -.004), (.012, .012, -.030), (.026, .010, -.075), (.034, .014, -.125)]
        C = spline([V(s * q[0], y + q[1], .765 + q[2]) for q in tail], 9)
        C = np.stack([C[:, 0], np.maximum(C[:, 1], y - .004 + .01 * np.linspace(0, 1, 9)), C[:, 2]], 1)
        out.append(band('t', C, np.tile(V(0, 1.0, 0), (9, 1)), np.linspace(.012, .030, 9), .0022, coll, mat, uvs=(.12, .12)))
    k = lambda P: rbox(P, (0, y + .008, .765), (.013, .010, .014), .008)
    kn = sculpt('t', k, (-.02, y - .01, .745), (.02, y + .025, .785), .002, 100, coll, mat)
    map_uv(kn, lambda P, fi, ls: P[:, [0, 2]] / .12)
    return out + [kn]


# ================================================================ her hands, her feet, her glasses
HS = 1.07                                       # her hands' size


def hand(P, M, W, curl, B, spread=1.0, marks=None):
    """a small old hand: P points; M (3 x 3, its columns: the fingers, the thumb's side, its back), W its wrist, B a point in its sleeve"""
    p = (P - W) @ M / HS
    d = cone(p, (B - W) @ M / HS, (.002, 0, .001), .0165, .0160)
    palm = join(cone(p, (.012, .012, 0), (.064, .019, .001), .0125, .0115), cone(p, (.012, -.011, -.001), (.060, -.019, -.001), .0125, .0105), .020)
    palm = join(palm, cone(p, (.010, 0, .002), (.066, 0, .003), .0125, .0115), .014)
    d = join(d, palm, .018)
    for i, (y, l, r) in enumerate(((.0228, .053, .0075), (.0077, .060, .0077), (-.0077, .056, .0074), (-.0222, .046, .0067))):
        a = math.radians(curl[i])
        q = V(.060 - .003 * abs(i - 1.2), y, .0018)
        n = [q]
        t = V(1, (y * 2.4 + .02 * (1 - i)) * spread, 0)
        t /= length(t)
        for j, k in enumerate((.46, .30, .24)):
            b = a * (.55 + .75 * j)
            q = q + l * k * V(t[0] * math.cos(b), t[1] * math.cos(b), -math.sin(b)); n.append(q)
        f = chain(p, n, (r, r * .96, r * .90, r * .80), .003)
        f = join(f, sphere(p, n[1] + V(0, 0, .0010), r * 1.07), .003)
        d = join(d, f, .0009)
        d = join(d, ellipsoid(p, V(*n[0]) + V(-.002, 0, .0050), (.0070, .0060, .0072)), .005)          # the knuckle
        d = join(d, sphere(p, n[2], r * 1.05), .002)
        d = join(d, cone(p, (.014, y * .35, .0095), V(*n[0]) + V(-.006, 0, .0066), .0024, .0024), .005)      # its tendon
        if marks is not None:
            w = lambda q: W + M @ V(*q) * HS
            e = (n[3] - n[2]) / length(n[3] - n[2])
            marks += [('k', w(n[0] + V(0, 0, r)), .0095), ('k', w(n[1] + V(0, 0, r)), .0070), ('n', w(n[3] - e * .0030), M @ e, M @ np.cross(e, V(0, 1, 0)), r)]
    th = chain(p, [(.010, .016, -.003), (.034, .031, -.007), (.046, .030, -.014), (.054, .026, -.022)], (.0120, .0090, .0076, .0058), .004)
    return join(d, th, .008) * HS


def tex_hand():
    t = np.linspace(0, 1, 64)[None, :, None]
    return image('oba_hand', np.repeat(srgb('#ffd2a6') * (1 - t * .55) + srgb('#eda184') * t * .55, 4, 0))


def hands(coll, mat, nail):
    out = {}
    # her right one flat on the counter, her left one folded over it
    f = V(.945, -.318, -.06); f /= length(f)
    MR = np.stack([f, np.cross(V(0, 0, 1), f) / length(np.cross(V(0, 0, 1), f)), np.cross(f, np.cross(V(0, 0, 1), f) / length(np.cross(V(0, 0, 1), f)))], 1)
    WR_ = V(-.108, -.234, TOP + .0240)
    g = V(-.940, -.338, -.03); g /= length(g)
    b = V(-.06, -.22, 1.0); b -= g * (b @ g); b /= length(b)
    ML = np.stack([g, -np.cross(b, g), b], 1)
    WL_ = V(.064, -.246, TOP + .0440)
    lo = lambda P: np.maximum(hand(P, MR, WR_, (6, 8, 8, 10), V(-.128, -.221, TOP + .036)), TOP + .0004 - P[:, 2])
    SK_ = '#ffc698'
    mk = {'R': [], 'L': []}
    hand(WR_[None], MR, WR_, (6, 8, 8, 10), WR_ + V(-.04, .02, 0), 1.0, mk['R']); hand(WL_[None], ML, WL_, (12, 15, 17, 20), WL_ + V(.04, .02, 0), .45, mk['L'])
    up = lambda P: hand(P, ML, WL_, (12, 15, 17, 20), V(.118, -.222, TOP + .038), .45)
    out['hand.R'] = sculpt('obaachan_hand.R', lo, (-.15, -.32, TOP - .005), (.075, -.15, TOP + .07), .0014, 1500, coll)
    bake(out['hand.R'], sculpt('H', lo, (-.15, -.32, TOP - .005), (.075, -.15, TOP + .07), .0008, 160000, coll), 'oba_hand_R', SK_, 1024, rough=.62, spec=.2, grain=.012, ao=.62, extrude=.0035)
    out['hand.L'] = sculpt('obaachan_hand.L', up, (-.085, -.35, TOP - .005), (.15, -.15, TOP + .09), .0014, 1600, coll)
    bake(out['hand.L'], sculpt('H', up, (-.085, -.35, TOP - .005), (.15, -.15, TOP + .09), .0008, 160000, coll), 'oba_hand_L', SK_, 1024, rough=.62, spec=.2, grain=.012, ao=.62, extrude=.0035)
    # nails
    for n in 'RL':
        o = out['hand.' + n]
        nl = []
        fld = lo if n == 'R' else up
        for _, c, e, u, r_ in (v for v in mk[n] if v[0] == 'n'):
            w = np.cross(u, e)
            t, a = np.meshgrid(np.linspace(.05, 1, 3), np.arange(9) * 2 * math.pi / 9, indexing='ij')
            x, y = t * np.cos(a), t * np.sin(a)
            G = c - e * .0022 + (x * .0052)[..., None] * e + (y * r_ * .66)[..., None] * w + r_ * .8 * u
            g_ = snap(fld, G.reshape(-1, 3), 5, .01)
            G = (g_ + gradient(fld, g_) * (.0004 - .0007 * (t.ravel() > .9))[:, None]).reshape(G.shape)
            if np.min(G[..., 2]) > TOP + .001: nl.append(grid('n', G, coll, nail, wrap=True, cap=True))
        out['hand.' + n] = merge('obaachan_hand.' + n, [o] + nl, coll) if nl else o
    return out


def feet(coll, m):
    out = {}
    for s, n in ((-1, 'R'), (1, 'L')):
        x0, y0, z0 = s * .056, -.372, FLOOR + .026
        def tabi(P):
            p = (P - V(x0, y0, z0)) * V(s, 1, 1)                                    # her big toes on the inner side
            d = chain(p, [(0, .014, .040), (0, .010, .078), (.003, .008, .130), (.003, .004, .220)], (.0265, .0205, .0260, .0330), .015) - .0011 * np.sin(p[:, 2] * 260 + p[:, 1] * 90) * np.exp(-((p[:, 2] - .062) / .022) ** 2)
            b = join(ellipsoid(p, (.004, -.050, .018), (.031, .070, .026)), ellipsoid(p, (0, .016, .024), (.025, .034, .030)), .03)
            b = join(b, cone(p, (0, .002, .045), (.003, -.050, .026), .024, .018), .03)
            b = cut(b, rbox(p, (-.011, -.112, .02), (.0010, .034, .04), .0008), .004)
            return np.maximum(join(d, b, .03), .0005 - p[:, 2])
        out['tabi.' + n] = [sculpt('obaachan_tabi.' + n, tabi, (x0 - .06, y0 - .14, z0 - .005), (x0 + .06, y0 + .075, .372), .003, 520, coll, m['tabi'])]
        def sole(P):
            p = (P - V(x0 + s * .003, y0 - .032, FLOOR + .0125)) * V(s, 1, 1)
            w = 1 / (1 + .12 * np.clip(p[:, 1] / .1, -1, 1))
            q = np.stack([p[:, 0] * w, p[:, 1]], 1) / V(.040, .098)
            e = ((np.abs(q) ** 2.6).sum(1) ** (1 / 2.6) - 1) * .040
            return common(e, np.abs(p[:, 2]) - .0125, .006)
        so = sculpt('z', sole, (x0 - .06, y0 - .15, FLOOR - .005), (x0 + .06, y0 + .08, FLOOR + .03), .003, 260, coll, m['zori'])
        t0 = V(x0 - s * .011, y0 - .088, z0 + .018)
        st = []
        for e in (V(x0 + s * .035, y0 - .020, z0 + .001), V(x0 - s * .031, y0 - .016, z0 + .001)):
            mid = (t0 + e) / 2 + V((e[0] - x0) * .20, -.006, .026)
            st.append(tube('z', spline([t0, mid, e], 12), .0050, coll, m['strap'], 8))
        out['zori.' + n] = [so] + st
    return out


def glasses(coll, m):
    a = np.linspace(0, 2 * math.pi, 28, endpoint=False)
    out = []
    for s in (-1, 1):
        c = E + V(s * .0358, -.0965, -.0030)
        yaw = .16 * s
        C = c + np.stack([.0252 * np.cos(a) * math.cos(yaw), .0252 * np.cos(a) * math.sin(yaw) * s * s, .0218 * np.sin(a)], 1)
        out.append(tube('g', C, .00080, coll, m['metal'], 5, closed=True, up=(0, 1, 0)))
        # the arm, to her ear
        P = [E + V(s * .0605, -.0930, .003), E + V(s * .0670, -.080, .0045), E + V(s * .0740, -.040, .0045), E + V(s * .0785, -.004, .0060), E + V(s * .0755, .010, -.004)]
        out.append(tube('g', spline(P, 10), .0011, coll, m['metal'], 5))
        k = np.linspace(0, 2 * math.pi, 18, endpoint=False)
        L = c + np.stack([.0244 * np.cos(k), .0244 * np.cos(k) * math.tan(yaw), .0210 * np.sin(k)], 1)
        G = np.stack([c + (L - c) * q - V(0, .0016 * (1 - q * q), 0) for q in (.001, 1.0)])
        out.append(grid('l', G[:, ::-1], coll, m['lens'], wrap=True))
        pad = E + V(s * .0098, -.0905, -.0100)
        out.append(tube('g', spline([E + V(s * .0112, -.0985, -.0060), E + V(s * .0092, -.0945, -.0085), pad], 6), .0008, coll, m['metal'], 5))
    out.append(tube('g', spline([E + V(-.0112, -.1000, .0010), E + V(0, -.1015, .0048), E + V(.0112, -.1000, .0010)], 9), .0011, coll, m['metal'], 6))
    return out


def eyes(coll, m):
    out = {}
    for s, n in ((-1, 'R'), (1, 'L')):
        c = E + EYE * V(s, 1, 1)
        nr, nc = 7, 16
        t, a = np.meshgrid(np.radians(np.linspace(1, 100, nr)), np.arange(nc) * 2 * math.pi / nc, indexing='ij')
        G = c + RE * np.stack([np.sin(t) * np.cos(a), -np.cos(t), np.sin(t) * np.sin(a)], -1)
        ob = grid('obaachan_eye.' + n, G[:, ::-1], coll, m['eye'], wrap=True, cap=True)
        map_uv(ob, lambda P, fi, ls: (P - c)[:, [0, 2]] / (2 * RE) + .5)
        out['eye.' + n] = ob
        # the upper lid's dark edge, a brow
        u = np.linspace(-.0145, .0162, 11)
        z = .0069 * np.clip(1 - (u / .0146) ** 2, 0, 1) ** .62 - .10 * u + .0009
        x = EYE[0] + u
        r2 = np.maximum((RE + .0010) ** 2 - u ** 2 - z ** 2, 0)
        L = E + np.stack([s * x, EYE[1] - np.sqrt(r2) - .0003, z], 1)
        lash = tube('obaachan_lash.' + n, L, np.interp(u, (-.0145, 0, .012, .0162), (.0005, .0017, .0018, .0005)), coll, m['lash'], 5)
        u = np.linspace(0, 1, 10)
        x, z = .0150 + .0400 * u, .0290 + .0062 * np.sin(u * 2.5) - .0085 * u ** 2
        P = lay(head, np.stack([s * x, np.full(10, -.02), E[2] + z], 1), np.tile(V(0, -1, 0), (10, 1)))
        brow = tube('obaachan_brow.' + n, P, np.interp(u, (0, .15, .6, 1), (.0018, .0040, .0034, .0010)), coll, m['brow'], 6, flat=.55, up=(0, -1, 0))
        out['lash.' + n], out['brow.' + n] = lash, brow
    return out


# ================================================================ all of her
BONES = {
    'root': ((0, .02, FLOOR), (0, .02, FLOOR + .1), None),
    'hips': ((0, .025, .575), (0, .022, .68), 'root'),
    'spine': ((0, .022, .68), (0, .016, .87), 'hips'),
    'chest': ((0, .016, .87), (0, .012, 1.055), 'spine'),
    'neck': ((0, .005, 1.055), (0, -.018, 1.135), 'chest'),
    'head': ((0, -.018, 1.135), (0, -.018, 1.345), 'neck'),
    'lids': ((0, E[1] - .080, E[2]), (0, E[1] - .100, E[2]), 'head')}
for _s, _n in ((-1, 'R'), (1, 'L')):
    _m = V(_s, 1, 1)
    BONES.update({
        'shoulder.' + _n: (V(.02, .015, 1.04) * _m, SH * _m, 'chest'), 'upper_arm.' + _n: (SH * _m, EL * _m, 'shoulder.' + _n),
        'forearm.' + _n: (EL * _m, HA * _m, 'upper_arm.' + _n), 'hand.' + _n: (HA * _m, V(.018, -.262, TOP + .024) * _m, 'forearm.' + _n),
        'fingers.' + _n: (V(.018, -.262, TOP + .024) * _m, V(-.035, -.280, TOP + .018) * _m, 'hand.' + _n),
        'thigh.' + _n: (V(.070, .0, .590) * _m, V(.066, -.335, .575) * _m, 'hips'), 'shin.' + _n: (V(.066, -.335, .575) * _m, V(.056, -.362, .205) * _m, 'thigh.' + _n),
        'foot.' + _n: (V(.056, -.362, .205) * _m, V(.058, -.460, .165) * _m, 'shin.' + _n)})


def build(collection=None, light=False):
    """light: with plain materials only (the .glb)"""
    coll = bpy.data.collections.new('char_obaachan')
    (collection or bpy.context.scene.collection).children.link(coll)
    knit, knit_n = tex_knit(); rib, rib_n = tex_rib(); lin, lin_n = tex_linen(); hr, hr_n = tex_hair()
    r = np.random.default_rng(12)
    fl = [(.060, .100, .024, .3), (.190, .035, .020, 1.1), (.300, .120, .025, 2.0), (.430, .060, .022, .7), (.120, .230, .021, .9), (.255, .260, .025, 1.7), (.390, .215, .021, .2),
          (.040, .350, .024, 2.2), (.180, .375, .021, .5), (.325, .385, .024, 1.3), (.455, .345, .021, 2.6), (.100, .470, .020, .1), (.265, .480, .022, .8), (.400, .475, .023, 1.9)]
    ft_ = [(x + .2, z - .75, R, t) for x, z, R, t in ((.056, 1.048, .0135, 1.0), (.030, 1.000, .0105, .5), (-.054, 1.022, .0140, 1.6), (-.030, .972, .0110, 2.2), (.060, .945, .0130, .1), (-.06, .86, .013, .4), (.05, .84, .013, .9))]
    m = dict(
        skin=material('oba_skin', SKIN, tex_face(), rough=.70, spec=.14, sss=.05), nail=material('oba_nail', '#edb99c', rough=.5), hand=material('oba_hand', SKIN, tex_hand(), rough=.62, spec=.22, sss=.05),
        hair=material('oba_hair', HAIR, hr, hr_n, rough=.62, spec=.28), brow=material('oba_brow', '#a09a98', rough=.85, spec=.1), eye=material('oba_eye', '#3a1d10', tex_eye(), rough=.12, spec=.6),
        lash=material('oba_lash', '#2b1a17', rough=.6), metal=material('oba_metal', '#7d6449', rough=.45, metal=.8),
        lens=material('oba_lens', '#050505', rough=.05, spec=.5, alpha=.035),
        knit=material('oba_knit', WOOL, knit, knit_n, rough=.92, spec=.15, sheen=.35, sheen_col='#d08078'), rib=material('oba_rib', WOOL, rib, rib_n, rough=.92, spec=.15, sheen=.35, sheen_col='#d08078'),
        navy=material('oba_navy', NAVY, tex_kimono('oba_kimono', fl, .5), lin_n, strength=.3, rough=.80, spec=.25, sheen=.15), chest=material('oba_chest', NAVY, tex_kimono('oba_kimono_top', ft_, .4, 6), lin_n, strength=.3, rough=.80, spec=.25, sheen=.15), pale=material('oba_pale', '#ece5e2', rough=.75, spec=.2),
        linen=material('oba_linen', LINEN, lin, lin_n, rough=.88, spec=.15), linen_dark=material('oba_seam', '#a9835f', rough=.9, spec=.1),
        tabi=material('oba_tabi', '#e4dcdc', rough=.85, spec=.15), zori=material('oba_zori', '#6b4025', rough=.7), strap=material('oba_strap', '#8e2a2e', rough=.7, sheen=.2),
        pin=material('oba_pinwood', '#4e2f1f', rough=.45), ball=material('oba_ball', RED, rough=.18, spec=.55, coat=.6),
        wood=material('oba_stool', '#6d432a', rough=.6), cushion=material('oba_cushion', '#5b3a4a', rough=.9, sheen=.2))
    arm = armature('obaachan', BONES, coll)
    P = {}
    if not light:
        # from the street (beyond 6 m) her eyes are the painting's two dark marks; nearer, themselves
        for mt, dark in (('skin', tex_face(True)), ('eye', None), ('lash', None)):
            T = m[mt].node_tree
            b_ = next(n for n in T.nodes if n.type == 'BSDF_PRINCIPLED')
            lp, mr, mx = T.nodes.new('ShaderNodeLightPath'), T.nodes.new('ShaderNodeMapRange'), T.nodes.new('ShaderNodeMixRGB')
            mr.inputs['From Min'].default_value, mr.inputs['From Max'].default_value = 5, 9
            T.links.new(lp.outputs['Ray Length'], mr.inputs['Value']); T.links.new(mr.outputs[0], mx.inputs[0])
            im = next((n for n in T.nodes if n.type == 'TEX_IMAGE'), None)
            if im: T.links.new(im.outputs['Color'], mx.inputs[1])
            else: mx.inputs[1].default_value = b_.inputs['Base Color'].default_value
            mx.inputs[2].default_value = (.008, .003, .002, 1)
            if dark: d_ = T.nodes.new('ShaderNodeTexImage'); d_.image = dark; T.links.new(d_.outputs['Color'], mx.inputs[2])
            T.links.new(mx.outputs[0], b_.inputs['Base Color'])
            if mt == 'eye':
                sp = T.nodes.new('ShaderNodeMath'); sp.operation = 'MULTIPLY_ADD'; sp.inputs[1].default_value, sp.inputs[2].default_value = -.6, .6
                T.links.new(mr.outputs[0], sp.inputs[0]); T.links.new(sp.outputs[0], b_.inputs['Specular IOR Level'])
    # her head
    hd = sculpt('obaachan_head', head, E + V(-.110, -.112, -.226), E + V(.110, .135, .125), .0014, 4400, coll, m['skin'],
                drop=lambda p: (p[:, 2] > E[2] + .085) & (p[:, 1] > E[1] - .045) | (p[:, 1] > .02) & (p[:, 2] > E[2] - .015) | (p[:, 2] < 1.06) & (p[:, 1] > -.030))
    map_uv(hd, lambda p, fi, ls: np.stack([(p[:, 0] - FACE[2]) / FACE[0], np.clip((p[:, 2] - E[2] - FACE[3]) / FACE[1], .004, .996)], 1))
    H, bc = hair(coll, m['hair'])
    ey = eyes(coll, m)
    pin = [tube('p', np.linspace(bc + V(-.066, .012, -.030), bc + V(.122, -.012, -.014), 5), np.linspace(.0022, .0030, 5), coll, m['pin'], 7)]
    bl = np.meshgrid(np.radians(np.linspace(4, 176, 9)), np.arange(14) * 2 * math.pi / 14, indexing='ij')
    pc = bc + V(.126, -.0125, -.0138)
    pin.append(grid('p', (pc + .0128 * np.stack([np.sin(bl[0]) * np.cos(bl[1]), np.sin(bl[0]) * np.sin(bl[1]), np.cos(bl[0])], -1)), coll, m['ball'], wrap=True, cap=True))
    only_head = [merge('obaachan_hair', H, coll), merge('obaachan_pin', pin, coll), merge('obaachan_glasses', glasses(coll, m), coll)] + [ey[k] for k in ey]
    # (all drawn at the character sheets' size, then brought to the painting's 6.5 heads: smaller, from the chin up)
    for o in [hd] + only_head:
        p = verts(o)
        k = 1 - .045 * np.clip((p[:, 2] - 1.055) / .05, 0, 1)
        c0 = V(0, E[1] + .02, 1.098)
        q = c0 + (p - c0) * k[:, None]; u_ = np.clip((p[:, 2] - 1.070) / .045, 0, 1); u_ = u_ * u_ * (3 - 2 * u_); q[:, 2] -= .003 * u_; q[:, 1] -= .012 * u_
        nn = None
        if o is hd: nn = [tuple(l.vector) for l in o.data.corner_normals]
        set_verts(o, q)
        if nn: o.data.normals_split_custom_set(nn)
    # her clothes
    cd = sculpt('obaachan_cardigan', cardigan, (-.32, -.29, .57), (.32, .26, 1.11), .0036, 4500, coll, m['knit'],
                drop=lambda p: (outer(p) < -.0075) & (opening(p) > .022) & (p[:, 2] > .605) & (p[:, 2] < 1.07))
    knit_uv(cd)
    rb = merge('obaachan_ribbing', ribbing(coll, m['rib']), coll)
    cb = merge('obaachan_cables', cables(coll, m['knit']), coll)
    # the kimono's bodice
    a, z = np.meshgrid(np.radians(np.linspace(-172, -8, 25)), np.linspace(0, 1, 14))
    z = .60 + z * (np.minimum(1.065, 1.022 + np.abs(np.cos(a)) * .11) - .60)
    n = a.size
    C = np.stack([np.zeros(n), interp(Zs, Y_, z.ravel()), z.ravel()], 1)
    G = lay(lambda p: torso(p, .0015), C, np.stack([np.cos(a.ravel()), np.sin(a.ravel()), np.zeros(n)], 1)).reshape(*a.shape, 3)
    bod = grid('obaachan_bodice', G, coll, m['chest'], chest_uv(G))
    col = merge('obaachan_collar', collars(coll, m['chest'], m['pale']), coll)
    lw = lower(coll, m)
    apr, bib = merge('obaachan_apron', lw['apron'], coll), merge('obaachan_bib', lw['bib'], coll)
    bw = merge('obaachan_bow', bow(coll, m['linen']), coll)
    hn, ft = hands(coll, m['hand'], m['nail']), feet(coll, m)
    # the skeleton holds them
    sk = lambda ob, names, p=5.0: skin(ob, arm, BONES, names, p)
    sk(hd, ['head', 'neck', 'chest'], 6)
    for o in only_head: sk(o, 'head')
    armb = [b + s for b in ('shoulder', 'upper_arm', 'forearm') for s in ('.L', '.R')]
    for o in (cd, rb, cb): sk(o, ['hips', 'spine', 'chest'] + armb)
    for o in (bod, col, bib, bw): sk(o, ['hips', 'spine', 'chest'])
    legs = [b + s for b in ('thigh', 'shin') for s in ('.L', '.R')]
    for o in (lw['skirt'], apr): sk(o, ['hips'] + legs, 4)
    for s in 'LR':
        sk(hn['hand.' + s], ['forearm.' + s, 'hand.' + s, 'fingers.' + s])
        sk(ft['tabi.' + s][0], ['shin.' + s, 'foot.' + s]); sk(merge('obaachan_zori.' + s, ft['zori.' + s], coll), 'foot.' + s)
    # her stool
    def lathe(name, pr, mat, n=28):
        a = np.arange(n) * 2 * math.pi / n
        G = np.stack([np.stack([r_ * np.cos(a), .012 + r_ * np.sin(a) - .05, np.full(n, z_)], 1) for r_, z_ in pr])
        return grid(name, G[::-1], coll, mat, wrap=True, cap=True)
    st = [lathe('s', [(.02, .432), (.150, .432), (.158, .438), (.158, .456), (.150, .462), (.02, .462)], m['wood']),
          lathe('s', [(.02, .463), (.150, .463), (.170, .474), (.172, .488), (.155, .503), (.02, .507)], m['cushion'])]
    for i in range(4):
        q = math.pi / 4 + i * math.pi / 2
        st.append(tube('s', [V(.105 * math.cos(q), -.038 + .105 * math.sin(q), .436), V(.150 * math.cos(q), -.038 + .150 * math.sin(q), FLOOR)], (.0155, .0125), coll, m['wood'], 10))
        w = q + math.pi / 2
        st.append(tube('s', [V(.130 * math.cos(q), -.038 + .130 * math.sin(q), .27), V(.130 * math.cos(w), -.038 + .130 * math.sin(w), .27)], .0085, coll, m['wood'], 8))
    stool = merge('obaachan_stool', st, coll)
    for o in (arm, stool): o.location, o.rotation_euler, o.scale = AT, (0, 0, math.radians(TURN)), (K, K, K)
    return coll


# ================================================================ the proofs
def stage(room=None):
    """the shop itself round her (tools/world/dagashiya.py, built on its own branch), for the proofs only"""
    import importlib.util
    room = room or os.environ.get('DAGASHIYA') or os.path.join(HERE, 'dagashiya.py')
    c = bpy.data.collections.new('stage'); bpy.context.scene.collection.children.link(c)
    sp = importlib.util.spec_from_file_location('dagashiya', room); R = importlib.util.module_from_spec(sp); sp.loader.exec_module(R)
    R.build(c); R.neighbours(None, c)
    kit.evening_light()
    return c


def studio():
    """a plain soft light, for her to be looked at from every side (the proofs only)"""
    sc = bpy.context.scene
    w = bpy.data.worlds.new('studio'); w.use_nodes = True; sc.world = w
    w.node_tree.nodes['Background'].inputs[0].default_value = (.30, .30, .36, 1); w.node_tree.nodes['Background'].inputs[1].default_value = .55
    sc.compositing_node_group = None
    out = []
    for p, e, c, s in (((-1.6, -2.2, 2.6), 62, '#fff0dc', .9), ((2.4, -1.0, 1.9), 22, '#cfdcff', 1.2), ((.8, 2.4, 2.4), 48, '#ffe2c8', .9), ((-2.2, 1.8, 1.6), 20, '#cfdcff', 1.2)):
        l = bpy.data.lights.new('studio', 'AREA'); l.energy, l.color, l.size = e, kit.hexcol(c), s
        o = bpy.data.objects.new('studio', l); o.location = V(*AT) + K * V(*p); l.energy *= K * K; l.size *= K
        o.rotation_euler = (Vector(AT) + Vector((0, 0, .95 * K)) - o.location).to_track_quat('-Z', 'Y').to_euler(); sc.collection.objects.link(o); out.append(o)
    return out


def around(deg, dist, up, target, lens):
    """an eye round her: 0 in front of her, 90 at the viewer's right"""
    a = math.radians(-90 + TURN + deg)
    M = Matrix.Rotation(math.radians(TURN), 3, 'Z')
    t = Vector(AT) + M @ Vector(target) * K
    return (t + Vector((math.cos(a) * dist, math.sin(a) * dist, up)) * K, t, lens)


def proofs(dir, only, preview, room=None):
    os.makedirs(dir, exist_ok=True)
    s = 22 if preview else 128
    if only & {'views', 'face', 'hands', 'chest', 'orbit'}:
        lights = studio()
        fl = kit.Build('floor'); fl.box(AT[0] - 30, AT[0] + 30, AT[1] - 30, AT[1] + 30, AT[2] + FLOOR * K - .05, AT[2] + FLOOR * K, material('floor', '#6a6670', rough=.9), .01); fl = fl.done()
        k = .6 if preview else 1
        w = kit.Build('slab'); w.box(-.42, .42, -.50, -.150, TOP - .035, TOP, kit.varnished_wood('#7a4a2e'), .006); w = w.done()
        w.location, w.rotation_euler, w.scale = AT, (0, 0, math.radians(TURN)), (K, K, K)
        if 'views' in only:
            c = (0, -.10, .77)
            sheet(dir, 'views.png', [around(q, 2.35, u, c, 66) for q, u in zip(range(0, 360, 45), (.28, .24, .20, .25, .30, .25, .20, .24))], (800, 800), 4, k, s)
        if 'face' in only:
            kit.shot(os.path.join(dir, 'face.png'), kit.view_camera(*around(0, .95, .03, (0, -.06, 1.195), 85)), (1100, 1000), k, samples=s)
        if 'hands' in only:
            kit.shot(os.path.join(dir, 'hands.png'), kit.view_camera(*around(-8, .85, .22, (0, -.24, .82), 70)), (1200, 800), k, samples=s)
        if 'chest' in only: kit.shot(os.path.join(dir, 'chest.png'), kit.view_camera(*around(-10, .8, .12, (0, -.09, .97), 75)), (1000, 800), k, samples=s)
        if 'orbit' in only:
            t = Vector(AT) + Vector((0, 0, .92 * K))
            orbit(os.path.join(dir, 'orbit.mp4'), t, 1.95 * K, .22 * K, a0=-90 + TURN, lens=52, samples=16 if preview else 28)
        for o in lights + [fl, w]: bpy.data.objects.remove(o)
    if only & {'compare', 'front', 'close', 'hd'}:
        stage(room)
        if 'compare' in only: compare(dir, BOX, 512 if preview else 2048)
        if 'hd' in only: zoom_shot(os.path.join(dir, 'hd.png'), BOX, 8, s)
        if 'front' in only: kit.shot(os.path.join(dir, 'front.png'), kit.painting_camera(), samples=s)
        if 'close' in only:
            kit.shot(os.path.join(dir, 'close.png'), kit.view_camera(*around(-6, 1.75, .16, (0, -.08, 1.02), 62)), (1600, 1100), .5 if preview else 1, samples=s)


if __name__ == '__main__':
    a, val = args()
    kit.new_scene(); kit.painting_camera()
    c = build(light='--glb' in a)
    print('triangles', triangles(c.all_objects), 'faces', sum(len(o.data.polygons) for o in c.all_objects if o.type == 'MESH'))
    for o in c.all_objects:
        if o.type == 'MESH': print('  ', o.name, len(o.data.polygons), triangles([o]))
    if '--glb' in a: export(c, os.path.join(kit.ROOT, 'assets', 'world_parts', 'char_obaachan.glb'))
    d = val('--render')
    if d: proofs(d, set((val('--only') or 'front,compare,close,views,orbit').split(',')), '--preview' in a, val('--room'))
