"""The man at his desk, in the lit study of the end house: in left profile, both hands on his keyboard, before his tall chair.

    blender -b --factory-startup --python tools/world/char_coder.py -- --render DIR [--only compare,close,...] [--room end_houses.py]
    ... -- --glb                     writes assets/world_parts/char_coder.glb

Nobody in particular: a smooth face, with no eyes, no mouth, no glasses, no beard.
build(collection) puts him on his seat: 'coder' (an empty on the seat), his torso, his head, arms, legs as separate objects,
each with its origin at its joint and the next one its child, so that they turn. Measured on assets/poster_settled.webp (columns
545-559, rows 527-550) and on the study of tools/world/end_houses.py (its chair, desk and keyboard): --room shows him in it.
"""
import math
import os
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from char_common import *  # noqa: E402,F401,F403
from char_common import V  # noqa: E402
import bmesh  # noqa: E402


def ridge(x, k=3):
    """a fold: a narrow crest, a wide hollow"""
    return (1 - np.abs(np.sin(x))) ** k

BOX = (511, 502, 598, 556)
HOODIE, TROUSERS, HAIR, SKIN, SHOE, PHONES = '#50809a', '#3a3d48', '#452c1c', '#d9a582', '#23262e', '#17181c'
FL, SEAT, DESK = 4.40, 4.925, 5.183             # the study's floor, the seat's top, the desk's top
HIP = V(-7.320, 48.67, SEAT + .085)


def frame(at, yaw, lean=0.0, roll=0.0):
    """a body's frame: it looks along -Y of its own; yaw 0 turns that to the left (-X), yaw > 0 towards the desk; lean forward"""
    R = Matrix.Rotation(math.radians(-90 - yaw), 3, 'Z') @ Matrix.Rotation(math.radians(lean), 3, 'X') @ Matrix.Rotation(math.radians(roll), 3, 'Y')
    return V(*at), np.array(R)


TORSO = frame(HIP, 27, 20)
to = lambda F, p: F[0] + F[1] @ V(*p)
NECK = to(TORSO, (0, .012, .530))
HEADAT = NECK + V(-.064, .026, .130)
HEAD = frame(HEADAT, 16, 5)
# (his left is +X of his frame, the side we see)
SHO = {'L': to(TORSO, (.168, -.026, .436)), 'R': to(TORSO, (-.168, -.026, .436))}
WRI = {'L': V(-7.862, 49.026, DESK + .068), 'R': V(-7.742, 49.106, DESK + .068)}
TIP = {'L': V(-.46, .88, -.06), 'R': V(-.30, .95, -.10)}
UP, FO = .315, .285


def elbow(a, b, pole):
    """the joint between a and b, its bend towards pole"""
    d = length(b - a); u = (b - a) / d
    d = min(d, UP + FO - .002)
    x = (UP ** 2 - FO ** 2 + d * d) / (2 * d)
    p = pole - u * (pole @ u); p /= length(p)
    return a + u * x + p * math.sqrt(max(0, UP ** 2 - x * x))


ELB = {'L': elbow(SHO['L'], WRI['L'], V(.25, -.45, -1)), 'R': elbow(SHO['R'], WRI['R'], V(.5, .25, -1))}
HIPS = {'L': HIP + V(-.045, -.080, -.004), 'R': HIP + V(-.010, .084, -.004)}
KNE = {'L': V(-7.715, 48.545, SEAT + .070), 'R': V(-7.700, 48.800, SEAT + .070)}
ANK = {'L': V(-7.790, 48.535, FL + .095), 'R': V(-7.600, 48.820, FL + .105)}


def local(F, P): return (P - F[0]) @ F[1]


# ================================================================ cloth
def tex_jersey(name, col, rib=False):
    n = 256
    y, x = np.mgrid[0:n, 0:n] / n
    if rib: H = .5 + .5 * np.cos(x * 8 * 2 * math.pi)
    else:
        H = np.random.default_rng(3).random((n, n)); H = (H + np.roll(H, 1, 0) + np.roll(H, 1, 1) * .5) / 2.5        # (a fine even grain, no pattern)
    a = srgb(col) * ((.62 + .5 * H) if rib else (.90 + .20 * H))[..., None]
    return image(name, a), image(name + '_n', normal_map(H, .0022 if rib else .0003, (.06, .06)), True)


def tex_hair():
    n = 256
    r = value_noise(n, 48, 2)[0] * .5 + value_noise(n, 90, 5)[0] * .5
    H = np.array([np.roll(r, int(4 * math.sin(i / n * 2 * math.pi))) for i in range(n)])
    return image('coder_hair', srgb(HAIR) * (.84 + .24 * H)[..., None]), image('coder_hair_n', normal_map(H, .0010, (.12, .12)), True)


def tex_face():
    """a plain skin, a little warmer on the cheeks, the nose, the ears: a ramp"""
    t = np.linspace(0, 1, 64)[None, :, None]
    return image('coder_skin', np.repeat(srgb(SKIN) * (1 - t) + srgb('#cf8466') * t, 4, 0))


def wrap_uv(ob, a, b, tile=.06, turns=6):
    """round the axis a-b"""
    a, b = V(*a), V(*b)
    T = (b - a) / length(b - a)
    s1 = np.cross(T, V(.3, .2, .93)); s1 /= length(s1); s2 = np.cross(T, s1)
    def fn(P, fi, ls):
        q = P - a
        u = np.arctan2(q @ s2, q @ s1) / (2 * math.pi)
        u = u - np.round(u - u[ls[fi]])
        return np.stack([u * turns, q @ T / tile], 1)
    map_uv(ob, fn)


# ================================================================ his head
def skull(p):
    q = np.abs(p) * V(1, 0, 0) + p * V(0, 1, 1)
    d = ellipsoid(p, (0, .012, .038), (.0745, .0955, .0850))
    d = join(d, ellipsoid(p, (0, -.030, -.042), (.0540, .0585, .0560)), .035)
    d = join(d, ellipsoid(q, (.0360, -.0500, -.0180), (.0290, .0290, .0250)), .025)
    return join(d, ellipsoid(p, (0, -.0690, -.0850), (.0215, .0170, .0150)), .024)


def head(P):
    p = local(HEAD, P)
    q = np.abs(p) * V(1, 0, 0) + p * V(0, 1, 1)
    d = skull(p)
    d = cut(d, ellipsoid(q, (.0320, -.1150, .0020), (.0200, .0150, .0150)), .040)
    d = join(d, chain(p, [(0, -.0740, .0300), (0, -.0830, .0040), (0, -.0965, -.0250)], (.0120, .0115, .0120)), .036)
    d = join(d, ellipsoid(p, (0, -.0785, -.0560), (.0240, .0085, .0170)), .020)
    R = rot(0, 0, -22)
    e = ellipsoid(q, (.0745, .0120, -.0040), (.0070, .0160, .0280), R)
    e = cut(e, ellipsoid(q, (.0825, .0070, .0010), (.0062, .0100, .0180), R), .004)
    d = join(d, e, .005)
    n = local(TORSO, P)
    d = join(d, chain(P, [HEAD[0] + HEAD[1] @ V(0, .022, -.050), NECK + V(.006, 0, .02), to(TORSO, (0, .012, .47))], (.053, .054, .060)), .02)
    return np.maximum(d, .485 - n[:, 2])


def hair(P):
    """short at the sides, longer on top, brushed back from the brow, down to his nape"""
    p = local(HEAD, P)
    q = np.abs(p) * V(1, 0, 0) + p * V(0, 1, 1)
    b = skull(p)
    th = .0105 + .0125 * np.clip((p[:, 2] - .035) / .07, 0, 1) + .0050 * np.clip((p[:, 1] - .03) / .05, 0, 1)
    # locks: they run back from the brow, fall at the sides
    ph = np.arctan2(p[:, 0], p[:, 2] - .010)
    w = np.sin(ph * 7 + 2.2 * np.sin(p[:, 1] * 24) + .8) * .7 + np.sin(ph * 12 - p[:, 1] * 26) * .3
    w = w * np.clip((p[:, 2] - .012) / .045, 0, 1)                                                  # (no seam where the angle turns over)
    # fine locks, from the whorl at his crown outwards
    g = p - V(.012, .045, .120)
    az, rd = np.arctan2(g[:, 0], -g[:, 1]), length(g)
    lk = np.sin(az * 11 + 7 * rd * 6 + 1.3 * np.sin(rd * 60)) * .6 + np.sin(az * 27 + rd * 55) * .4
    b = b - .0032 * np.abs(lk) ** .7 * np.sign(lk) * np.clip(rd / .05, 0, 1) * np.clip((np.pi - np.abs(az)) / .25, 0, 1)
    y = p[:, 1]
    line = np.interp(y, (-.10, -.075, -.050, -.034, -.022, -.008, .018, .034, .050, .100), (.074, .070, .058, .034, .004, .022, .032, -.034, -.080, -.090))
    up = np.clip((p[:, 2] - line) / .036, 0, 1)
    th = th * np.where(y < -.055, 1, .30 + .70 * up * (2 - up))                                      # (thin at the temples, round the ears, at the nape)
    d = b - th - .0058 * w * np.clip((p[:, 2] + .06) / .08, .3, 1)
    # where it grows: over the brow's line, round the ears, to the nape
    d = -join(-d, -(line + .0012 * np.sin(p[:, 1] * 120 + 4 * p[:, 0]) * np.clip((p[:, 1] + .02) / .05, 0, 1) - p[:, 2]), .010)
    for a, c, r0, r1 in (((-.050, -.046, .076), (-.054, -.074, .052), .019, .0100), ((-.028, -.058, .088), (-.032, -.0885, .060), .020, .0105), ((-.002, -.062, .092), (-.004, -.0930, .070), .020, .0100),
                         ((.024, -.058, .090), (.026, -.0890, .058), .019, .0095), ((.046, -.046, .080), (.052, -.070, .056), .017, .0085)):
        d = join(d, chain(p, [a, (np.array(a) + np.array(c)) / 2 + V(0, -.006, .007), c], (r0, (r0 + r1) * .58, r1)), .012)
    return d


# ================================================================ his hoodie
Z_ = (-.06, .0, .05, .14, .26, .36, .44, .49, .53, .57)
TA = (.172, .188, .196, .182, .174, .184, .182, .156, .112, .086)
TB = (.134, .148, .154, .138, .124, .124, .114, .100, .088, .076)
TY = (.000, .000, .004, .016, .026, .024, .016, .012, .010, .008)


FOLDS = [([(.150, -.090, .400), (.105, -.125, .340), (.060, -.135, .300)], .0065, .010), ([(.160, -.070, .365), (.125, -.110, .290), (.085, -.130, .235)], .0070, .011),
         ([(.175, .060, .380), (.140, .115, .330), (.080, .140, .300)], .0060, .011), ([(.180, .030, .330), (.165, .095, .255), (.110, .135, .205)], .0070, .012),
         ([(.0, -.140, .175), (.080, -.135, .160), (.160, -.070, .165), (.185, .010, .185)], .0085, .010), ([(.0, -.145, .128), (.090, -.140, .112), (.170, -.060, .112), (.190, .030, .130)], .0095, .011),
         ([(.030, -.145, .062), (.120, -.125, .050), (.185, -.030, .052), (.190, .050, .062)], .0075, .010),
         ([(.190, .020, .070), (.150, .110, .085), (.060, .152, .075)], .0070, .012), ([(.180, .060, .130), (.110, .135, .150), (.030, .150, .140)], .0050, .011)]


def sleeve_folds(s):
    """the creases inside the bend of his arm, the bunching above the cuff"""
    a, e, w = SHO[s], ELB[s], WRI[s]
    u, v = (e - a) / length(e - a), (w - e) / length(w - e)
    i = (a - e) / length(a - e) + (w - e) / length(w - e); i /= length(i)                            # towards the inside of the bend
    n = np.cross(u, v); n /= length(n)
    out = []
    for k, (du, dv, op, dep) in enumerate(((-.075, 0, .85, .0060), (-.040, 0, 1.0, .0056), (-.008, 0, 1.0, .0060), (0, .030, 1.0, .0054), (0, .062, .8, .0055))):
        c = e + u * du + v * dv
        ax = u if du else v
        out.append(([c + .052 * (i * math.cos(q * op) + n * math.sin(q * op)) - ax * .020 * math.sin(abs(q)) * (1 if du else -1) for q in (-1.35, -.7, 0, .7, 1.35)], dep, .0105))
    for k, l in enumerate((.070, .100)):
        c = w - v * l
        out.append(([c + .043 * (i * math.cos(q + k) + n * math.sin(q + k)) + v * .008 * math.sin(2 * q) for q in (-1.9, -.9, 0, .9, 1.9)], .0045, .0070))
    return out


def torso(P):
    p = local(TORSO, P)
    z = np.clip(p[:, 2], Z_[0], Z_[-1])
    a, b, y0 = (interp(Z_, q, z) for q in (TA, TB, TY))
    x, y = p[:, 0], p[:, 1] - y0
    k0, k1 = np.sqrt((x / a) ** 2 + (y / b) ** 2), np.sqrt((x / a ** 2) ** 2 + (y / b ** 2) ** 2)
    d = k0 * (k0 - 1) / np.maximum(k1, 1e-6) * .85
    q = np.abs(p) * V(1, 0, 0) + p * V(0, 1, 1)
    for s_ in 'LR':                                                                                   # its sleeves, down to the elbows
        ar, _ = sleeve(P, s_)
        d = join(d, ar, .055)
    # the hood, folded on his back: a pouch with a clear lower edge, a seam, an opening under the roll round his neck
    x_, z_ = np.abs(p[:, 0]), p[:, 2]
    low = .345 + .135 * (x_ / .128) ** 2.4
    e = np.clip((z_ - low) / .012, 0, 1); e = e * e * (3 - 2 * e)
    d = d - .034 * e * np.clip((.520 - z_) / .02, 0, 1) * np.clip((p[:, 1] - .02) / .05, 0, 1) * np.clip((.150 - x_) / .03, 0, 1)
    h = chain(q, [(.050, -.090, .462), (.092, -.048, .508), (.110, .018, .530), (.092, .082, .530), (.0, .116, .520)], (.016, .022, .026, .028, .028), .01)
    d = join(d, h, .007)
    d = d + crease(q, [([(.108, .070, .505), (.070, .135, .492), (.0, .160, .484)], .0060, .010)])
    d = d + .0030 * np.exp(-(p[:, 0] / .0030) ** 2) * np.clip((p[:, 1] - .05) / .03, 0, 1) * (z_ > .33)
    d = d + crease(q, [([(.0, .165, .400), (.050, .158, .425), (.100, .120, .470)], .0050, .007), ([(.012, .165, .372), (.060, .150, .392)], .0035, .006)])
    # its folds: pulls from the armpits, a stack at the waist where he bends, the back's long ones
    d = d + crease(q, FOLDS)
    # its pocket
    po = np.maximum(np.abs(p[:, 2] - .088) - .060, np.abs(p[:, 0]) + np.clip(p[:, 2] - .070, 0, 1) * .62 - .112)
    d = d - .0055 * np.clip(-po / .0035, 0, 1) * np.clip(-p[:, 1] / .04, 0, 1)
    d = common(d, p[:, 2] - .540 + .35 * np.clip(-p[:, 1], 0, .1), .012)
    d = cut(d, ellipsoid(p, (0, .004, .580), (.066, .062, .085)), .012)                              # the collar's hole
    for s_ in 'LR':                                                                                   # the armholes' seams
        ax = (ELB[s_] - SHO[s_]) / length(ELB[s_] - SHO[s_])
        v = P - SHO[s_]
        d = d + .0032 * np.exp(-(((v @ ax) - .012 - .25 * v[:, 2]) / .0035) ** 2) * np.clip((.125 - length(v)) / .02, 0, 1)
    low = np.where(p[:, 2] < .09, -.030 - .44 * p[:, 1] - p[:, 2], -1)
    return np.maximum(d, low)


def bend(s):
    """the plane where a sleeve turns"""
    n = (WRI[s] - ELB[s]) / length(WRI[s] - ELB[s]) + (ELB[s] - SHO[s]) / length(ELB[s] - SHO[s])
    return n / length(n)


def sleeve(P, s):
    a, e, w = SHO[s], ELB[s], WRI[s]
    c = w + (e - w) / length(e - w) * .030
    d = join(cone(P, a, e, .063, .0475), cone(P, e, c, .0475, .0395), .03)
    d = join(d, sphere(P, e, .0490), .03)
    ab = e - a; t = (P - a) @ ab / (ab @ ab); bc = c - e; t2 = (P - e) @ bc / (bc @ bc)
    d = d + crease(P, sleeve_folds(s))
    return d, t


def hand(P, s):
    """a hand on the keys: P points; its palm down, its fingers a little bent"""
    f = TIP[s] / length(TIP[s])
    x = np.cross(f, V(0, 0, 1)); x /= length(x)
    if s == 'R': x = -x                                                      # (x: towards its thumb)
    z = np.cross(x, f) if s == 'R' else np.cross(f, x)
    z = z * np.sign(z[2])
    M = np.stack([f, x, z], 1)
    p = (P - WRI[s]) @ M
    d = cone(p, (-.010, 0, 0), (.014, 0, 0), .0235, .0245)
    d = join(d, cone(P, WRI[s], WRI[s] + (ELB[s] - WRI[s]) * .22, .022, .021), .02)
    palm = join(cone(p, (.018, .018, .002), (.078, .026, .003), .016, .014), cone(p, (.018, -.016, 0), (.072, -.026, .001), .016, .013), .03)
    d = join(d, palm, .02)
    for y, l, r in ((.034, .074, .0090), (.0118, .082, .0092), (-.0110, .076, .0088), (-.032, .060, .0082)):
        a = V(.076, y, .002)
        d = join(d, chain(p, [a, a + V(l * .45, y * .16, .006), a + V(l * .78, y * .26, -.004), a + V(l * 1.0, y * .30, -.018)], (r, r, r * .96, r * .88)), .0025)
    return join(d, chain(p, [(.020, .026, -.004), (.050, .046, -.010), (.084, .050, -.020)], (.014, .0112, .0095)), .004)


def leg(P, s):
    """a trouser leg, from the hip to the ankle"""
    h, k, a = HIPS[s], KNE[s], ANK[s]
    e = a + V(.004, 0, -.014)
    u, v = (k - h) / length(k - h), (e - k) / length(e - k)
    d = cone(P, h, k + V(.012, 0, -.006), .080, .0630)
    d = join(d, cone(P, h + V(.02, 0, -.004), h + (k - h) * .35, .082, .077), .03)
    sh = chain(P, [k + V(.012, 0, -.006), k + (e - k) * .38 + V(.010, 0, 0), e], (.0620, .0600, .0515), .03)
    d = join(d, sh, .055)
    d = join(d, sphere(P, k + V(.004, 0, -.004), .0660), .045)                                       # the knee, round
    o = np.cross(u, v); o /= length(o)                                                               # across the knee
    b = -(u - v) / length(u - v)                                                                      # the back of the knee
    b = b if b @ V(0, 0, -1) > 0 else -b
    F_ = []
    for du, dv, dep in ((-.085, 0, .0050), (-.045, 0, .0062), (0, .050, .0062), (0, .090, .0050)):
        c = k + u * du + v * dv
        F_.append(([c + .064 * (b * math.cos(q) + o * math.sin(q)) for q in (-1.5, -.75, 0, .75, 1.5)], dep, .0095))
    for l, dep in ((.060, .0060), (.030, .0070)):
        F_.append(([e - v * l + .052 * (-b * math.cos(q + l * 20) + o * math.sin(q + l * 20)) + v * .006 * math.sin(3 * q) for q in (-2, -1, 0, 1, 2)], dep, .0075))
    for i_, (l, dep) in enumerate(((.055, .0070), (.095, .0075), (.140, .0055))):                     # fanning from the groin
        F_.append(([h + u * l + .078 * (V(0, 0, 1) * math.cos(q) + o * math.sin(q)) + u * (.030 * q if o[1] * (1 if s == 'L' else -1) < 0 else -.030 * q) for q in (-1.3, -.6, .1, .8, 1.4)], dep, .0100))
    d = d + crease(P, F_)
    side = o * np.sign(o[1]) * (-1 if s == 'L' else 1)
    w_ = P - (h + np.clip((P - h) @ u, 0, length(k - h))[:, None] * u)
    d = d + .0022 * np.exp(-((w_ @ V(0, 0, 1)) / .0032) ** 2) * np.clip((w_ @ side) / .03, 0, 1) * ((P - k) @ u < -.02)        # the side's seam
    d = np.maximum(d, np.where(((P - k) @ u < -.06) & (P[:, 2] > SEAT - .11), SEAT - .004 - P[:, 2], -1))                        # (flat on the seat)
    return np.maximum(d, (a[2] - .036) - P[:, 2])


def shoe(P, s):
    """a low sneaker; returns the upper, the sole"""
    a = ANK[s]
    yaw = (8 if s == 'L' else -6)
    R = np.array(Matrix.Rotation(math.radians(-90 - yaw), 3, 'Z'))
    p = (P - V(a[0], a[1], FL)) @ R
    d = join(ellipsoid(p, (0, .018, .052), (.041, .060, .050)), ellipsoid(p, (0, -.085, .036), (.046, .100, .038)), .04)
    d = join(d, cone(p, (0, .020, .050), (0, .024, .100), .038, .041), .02)
    d = common(d, .016 - p[:, 2], .003)
    q = p[:, :2] / V(.048, .140) - V(0, -.045 / .140)
    so = common(((np.abs(q) ** 2.5).sum(1) ** .4 - 1) * .046, np.abs(p[:, 2] - .0125) - .0123, .005)
    return d, so


def split(ob, at, n, far, coll, reach=.085):
    """cuts ob by the plane at, n (only where it is a sleeve: nearer `far` than the trunk); what is beyond becomes a new object"""
    bm = bmesh.new(); bm.from_mesh(ob.data)
    near = lambda v: (np.array(v) - at) @ n > -.05 and length(np.array(v) - at) < .10 + length(far - at) * 1.35 and cone(np.array(v)[None], at, far, 0, 0)[0] < reach
    fs = [f for f in bm.faces if all(near(v.co) for v in f.verts)]
    ge = fs + list({e for f in fs for e in f.edges}) + list({v for f in fs for v in f.verts})
    bmesh.ops.bisect_plane(bm, geom=ge, dist=1e-5, plane_co=Vector(at), plane_no=Vector(n))
    beyond = [f for f in bm.faces if near(f.calc_center_median()) and (np.array(f.calc_center_median()) - at) @ n > 0]
    new = ob.copy(); new.data = ob.data.copy(); coll.objects.link(new)
    b2 = bm.copy()
    ids = {f.index for f in beyond} if bm.faces.index_update() is None else set()
    b2.faces.ensure_lookup_table(); b2.faces.index_update()
    bmesh.ops.delete(b2, geom=[f for f in b2.faces if f.index not in ids], context='FACES'); b2.to_mesh(new.data); b2.free()
    bmesh.ops.delete(bm, geom=beyond, context='FACES'); bm.to_mesh(ob.data); bm.free()
    for o in (ob, new): o.data.shade_smooth()
    return new


def build(collection=None):
    coll = bpy.data.collections.new('char_coder')
    (collection or bpy.context.scene.collection).children.link(coll)
    j, jn = tex_jersey('coder_jersey', HOODIE); rb, rbn = tex_jersey('coder_rib', HOODIE, True); tr, trn = tex_jersey('coder_twill', TROUSERS); hr, hrn = tex_hair()
    m = dict(jersey=material('coder_hoodie', HOODIE, j, jn, rough=.9, spec=.15, sheen=.06), rib=material('coder_ribbing', HOODIE, rb, rbn, rough=.9, spec=.15, sheen=.06),
             twill=material('coder_trousers', TROUSERS, tr, trn, rough=.88, spec=.15), skin=material('coder_skin', SKIN, tex_face(), rough=.55, spec=.3, sss=.04),
             hair=material('coder_hair', HAIR, hr, hrn, rough=.82, spec=.10), shoe=material('coder_shoe', SHOE, rough=.75), sole=material('coder_sole', '#8d9096', rough=.7),
             black=material('coder_phones', PHONES, rough=.38, spec=.5), pad=material('coder_pads', '#26272d', rough=.85), cord=material('coder_cord', '#a9b4b8', rough=.8), metal=material('coder_metal', '#6d7178', rough=.3, metal=.9))
    root = bpy.data.objects.new('coder', None); coll.objects.link(root); root.empty_display_size = .15
    root.location = HIP
    bb = lambda pts, r: (np.min(pts, 0) - r, np.max(pts, 0) + r)
    O = {}

    def put(name, obs, origin, parent):
        o = merge(name, obs, coll)
        o.data.transform(Matrix.Translation(-Vector(origin)))
        O[name] = (o, V(*origin))
        p, po = (root, HIP) if parent is None else O[parent]
        o.parent, o.location = p, Vector(V(*origin) - po)
        return o

    def ramp(ob, spots):
        map_uv(ob, lambda P, fi, ls: np.stack([.02 + .9 * np.max(np.stack([k * np.exp(-(length(P - c) / r) ** 2) for c, r, k in spots], 1), 1), np.full(len(P), .5)], 1))

    # ---- the torso, its hem, his headphones
    c = np.stack([to(TORSO, (x, y, z)) for x in (-.25, .25) for y in (-.18, .22) for z in (-.09, .60)] + [ELB['L'], ELB['R'], WRI['L'], WRI['R']])
    t = sculpt('t', torso, *bb(c, .08), .0050, 1180, coll, m['jersey'])
    set_normals(t, gradient(torso, verts(t), .010))
    bake(t, sculpt('H', torso, *bb(c, .08), .0030, 150000, coll), 'coder_cloth', HOODIE, 1536, rough=.92, spec=.12, seed=3)
    fore = {s: split(t, ELB[s], bend(s), WRI[s], coll) for s in 'LR'}
    for o in [t] + list(fore.values()): set_normals(o, gradient(torso, verts(o), .010))
    a = np.arange(22) * 2 * math.pi / 22
    hem = np.stack([np.stack([to(TORSO, (r * (.180 + g) * math.cos(q), r * (.141 + g) * math.sin(q) + .001, z - .44 * (.141 + g) * math.sin(q))) for q in a]) for z, g, r in ((.014, .002, 1), (.006, .007, 1), (-.034, .003, 1), (-.044, -.010, 1))])
    hm = grid('t', hem[::-1], coll, m['rib'], np.stack(np.meshgrid(np.linspace(0, 1, 4), np.arange(23) / 22 * 18, indexing='ij')[::-1], -1), wrap=True)
    seat = sculpt('t', lambda P: np.maximum(ellipsoid(P, HIP + V(.006, 0, -.012), (.118, .146, .084)), SEAT - .003 - P[:, 2]), HIP - .2, HIP + .2, .006, 90, coll, m['twill'])
    wrap_uv(seat, HIP, HIP + V(0, 0, .1), .06, 18)
    parts = [t, hm, seat]
    for s in (-1, 1):                                                                                # the hood's cords
        pts = [to(TORSO, (s * .036, y, z)) for y, z in ((-.086, .470), (-.118, .430), (-.130, .370), (-.126, .318))]
        pts = spline(pts, 6); d = torso(pts); pts = pts - gradient(torso, pts, .004) * (d - .004)[:, None]
        parts.append(tube('t', pts, .0032, coll, m['cord'], 3))
    N_ = lambda *p: to(TORSO, p)
    arc = spline([N_(.083, -.058, .540), N_(.104, .004, .556), N_(.086, .072, .566), N_(0, .108, .559), N_(-.086, .072, .566), N_(-.104, .004, .556), N_(-.083, -.058, .540)], 14)
    parts.append(tube('t', arc, np.interp(np.linspace(-1, 1, 14), (-1, -.5, 0, .5, 1), (.0060, .0075, .0105, .0075, .0060)), coll, m['black'], 5))
    for s in (-1, 1):
        c0, n0 = N_(s * .066, -.085, .512), TORSO[1] @ (V(s * .62, -.70, .35) / length(V(s * .62, -.70, .35)))
        u = np.cross(n0, TORSO[1] @ V(0, 0, 1)); u /= length(u); v = np.cross(u, n0)
        q = np.arange(12) * 2 * math.pi / 12
        ring = lambda r, h: c0 + n0 * h + r * (np.cos(q)[:, None] * u + 1.18 * np.sin(q)[:, None] * v)
        parts.append(grid('t', np.stack([ring(.006, .030), ring(.024, .030), ring(.031, .025), ring(.033, .013), ring(.030, .006)])[::-1], coll, m['black'], wrap=True, cap=True))
        parts.append(grid('t', np.stack([ring(.030, .008), ring(.035, .003), ring(.035, -.006), ring(.026, -.011), ring(.012, -.006)])[::-1], coll, m['pad'], wrap=True, cap=True))
        parts.append(grid('t', np.stack([ring(.016, .0312), ring(.019, .0320), ring(.022, .0305)])[::-1], coll, m['metal'], wrap=True))
    put('coder_torso', parts, HIP, None)
    # ---- the head
    c = np.stack([HEADAT - .135, HEADAT + .135, NECK - V(.09, .09, .07), NECK + .09])
    h = sculpt('h', head, *bb(c, 0), .0030, 800, coll, m['skin'], drop=lambda P: (skull(local(HEAD, P)) > -.02) & (hair(P) < -.006))
    hp = lambda *p: to(HEAD, p)
    ramp(h, [(hp(0, -.100, -.026), .030, .22)] + [(hp(s * .078, .01, .0), .022, .5) for s in (-1, 1)])
    hs = sculpt('h', hair, HEADAT - .15, HEADAT + .15, .0032, 780, coll, m['hair'], drop=lambda P: skull(local(HEAD, P)) < -.002)
    set_normals(hs, gradient(hair, verts(hs), .010))
    bake(hs, sculpt('H', hair, HEADAT - .15, HEADAT + .15, .0017, 120000, coll), 'coder_locks', HAIR, 1024, rough=.72, spec=.22, grain=.05, ao=.85)
    put('coder_head', [h, hs], NECK, 'coder_torso')
    # ---- the arms
    for s in 'LR':
        pts = np.stack([SHO[s], ELB[s], WRI[s]])
        nm, side, org, par = 'coder_forearm.', 1, ELB[s], 'coder_torso'
        if True:
            o = fore[s]
            ball = sculpt('a', lambda P: sphere(P, ELB[s] + (WRI[s] - ELB[s]) * .04, .034), ELB[s] - .07, ELB[s] + .07, .008, 40, coll, m['jersey'])      # (inside: no hole when it bends)
            wrap_uv(ball, ELB[s], WRI[s], .06, 6)
            obs = [o, ball]
            if side > 0:
                w, e = WRI[s], ELB[s]
                T = (w - e) / length(w - e)
                C = np.stack([w + T * l for l in (-.056, -.050, -.006, .006, .004)])
                cf = tube('a', C, (.0380, .0475, .0440, .0390, .0260), coll, m['rib'], 12, cap=False)
                map_uv(cf, lambda P, fi, ls: np.stack([(lambda u: (u - np.round(u - u[ls[fi]])) * 4)(np.arctan2((P - w) @ np.cross(T, V(0, 0, 1)), (P - w) @ np.cross(np.cross(T, V(0, 0, 1)), T)) / (2 * math.pi)), (P - w) @ T / .06], 1))
                hd = sculpt('a', lambda P: hand(P, s), w - .17, w + .17, .0024, 340, coll, m['skin'], drop=lambda P: (P - w) @ T < -.022)
                ramp(hd, [(w + TIP[s] / length(TIP[s]) * .08, .03, .30)])
                obs += [cf, hd]
            put(nm + s, obs, org, par)
    # ---- the legs
    for s in 'LR':
        h_, k_, a_ = HIPS[s], KNE[s], ANK[s]
        f = lambda P: leg(P, s)
        box = bb(np.stack([h_, k_, a_]), .11)
        o = sculpt('l', f, *box, .0045, 350, coll)
        set_normals(o, gradient(f, verts(o), .010))
        bake(o, sculpt('H', f, *box, .0028, 60000, coll), 'coder_trousers_' + s, TROUSERS, 768, rough=.9, spec=.12, seed=4)
        n_ = (k_ - h_) / length(k_ - h_) + (a_ - k_) / length(a_ - k_); n_ /= length(n_)
        o2 = split(o, k_, n_, a_, coll, reach=.16)
        for q in (o, o2): set_normals(q, gradient(f, verts(q), .010))
        put('coder_thigh.' + s, [o], h_, None)
        o = o2
        u = sculpt('l', lambda P: shoe(P, s)[0], *bb(np.stack([a_, V(a_[0] - .12, a_[1], FL + .03)]), .09), .0036, 110, coll, m['shoe'])
        so = sculpt('l', lambda P: shoe(P, s)[1], *bb(np.stack([a_, V(a_[0] - .12, a_[1], FL + .03)]), .09), .0036, 60, coll, m['sole'])
        yaw = (8 if s == 'L' else -6)
        R = np.array(Matrix.Rotation(math.radians(-90 - yaw), 3, 'Z'))
        la = []
        for i in range(3):
            y, z = -.044 - .026 * i, .082 - .0110 * i
            C = np.stack([V(a_[0], a_[1], FL) + R @ V(x, y, z - 11 * x * x) for x in np.linspace(-.024, .024, 3)])
            la.append(tube('l', C, .0028, coll, m['cord'], 3))
        put('coder_shin.' + s, [o, u, so] + la, k_, 'coder_thigh.' + s)
    return coll


# ================================================================ the proofs
def stage(room=None):
    """the study round him (the proofs only): that of end_houses.py when given, else stand-ins at its measures; its lights"""
    X = lambda c, y: (c - 700) * y / 959.5
    Z = lambda r, y: 1.41 + (615 - r) * y / 959.5
    kit.evening_light()
    if room:
        import importlib.util
        sp = importlib.util.spec_from_file_location('end_houses', room); E = importlib.util.module_from_spec(sp); sp.loader.exec_module(E)
        c = bpy.data.collections.new('stage'); bpy.context.scene.collection.children.link(c)
        E.BAGS.clear(); E.LAMPS.clear(); E.rng.seed(33)
        E.study_house(); E.flush(c)
        return c
    b = kit.Build('stage', 4)
    oak, ink = kit.varnished_wood('#7a5236'), kit.plastic('#202228')
    yw = 49.85
    b.box(X(511, yw) - .4, X(600, yw) + .3, yw, yw + .1, FL, 7.36, kit.plaster('#a08a7c'), .01)
    b.box(X(511, yw) - .4, X(600, yw) + .3, 46.7, yw, FL - .05, FL, oak, .01)
    dx1 = X(557, 49.05)
    b.box(X(513, yw), dx1, 49.05, 49.82, DESK - .045, DESK, oak, .006)
    for x in (X(516, yw), dx1 - .22): b.box(x, x + .06, 49.10, 49.16, FL, DESK - .045, oak, .005)
    b.box(X(534.5, 49.25), X(547.6, 49.25), 49.15, 49.35, DESK, DESK + .030, ink, .006)
    ym = 49.51
    b.box(X(529.6, ym), X(548.2, ym), ym, ym + .035, Z(537, ym), Z(525.4, ym), ink, .008)
    b.box(X(530.2, ym), X(547.6, ym), ym - .003, ym, Z(536.4, ym), Z(526, ym), kit.emissive('#1c3a5a'), .001)
    yc = 48.67
    P = lambda q: [(X(a, yc), Z(r, yc)) for a, r in q]
    lea, teal = kit.plastic('#1d2029'), kit.plastic('#1f4a54')
    def pad(pts, y0, y1, mt): b.prism([(x, z) for x, z in P(pts)], y0, y1, mt) if False else pads.append((P(pts), y0, y1, mt))
    pads = []
    pad([(546, 548.2), (546.8, 546.4), (549, 545.7), (556, 546), (561, 547), (561.6, 548.6), (559.5, 549.8), (548, 549.8)], -.17, .17, teal)
    pad([(558.6, 548), (558.9, 540), (560, 533.5), (560.9, 529.6), (561.5, 526.4), (563.2, 525.2), (565, 526.4), (565.5, 531), (565.3, 538), (564.4, 545), (563.2, 549), (560.4, 549.6)], -.16, .16, lea)
    for y0, y1 in ((-.25, -.16), (.16, .25)): pad([(557.2, 546.4), (557.6, 540), (558, 535), (559.4, 532), (561.2, 531.2), (562.9, 533.5), (562.4, 546), (559.4, 548.4)], y0, y1, lea)
    for pts, y0, y1, mt in pads:
        n = len(pts)
        ob = new_mesh('stage_pad', [(x, yc + y0, z) for x, z in pts] + [(x, yc + y1, z) for x, z in pts],
                      [tuple(range(n))[::-1], tuple(range(n, 2 * n))] + [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)], bpy.context.scene.collection)
        ob.data.materials.append(mt); ob.data.shade_flat()
    q = X(554, yc)
    b.cyl((q, yc, FL + .10), (q, yc, SEAT - .2), .04, ink) if False else None
    b.box(q - .04, q + .04, yc - .04, yc + .04, FL + .1, SEAT - .1, ink, .01)
    for i in range(3): b.box(q - .32, q + .32, yc - .03, yc + .03, FL + .05, FL + .10, ink, .01) if i == 0 else None
    b.box(q - .03, q + .03, yc - .32, yc + .32, FL + .05, FL + .10, ink, .01)
    b.done()
    for at, w, c, r in (((X(577, 49.5), 49.2, 6.85), 95, '#ffaa64', .16), ((-7.9, 48.0, 6.86), 30, '#ffc498', .3)): point(at, w, c, r)
    l = bpy.data.lights.new('screen', 'AREA'); l.energy, l.color, l.shape, l.size, l.size_y = 34, kit.hexcol('#8fe0e4'), 'RECTANGLE', .9, .55
    o = bpy.data.objects.new('screen', l); o.location = (X(539, ym), ym - .10, Z(531, ym)); o.rotation_euler = (math.radians(90), 0, 0); bpy.context.scene.collection.objects.link(o)


def point(at, w, c, r):
    l = bpy.data.lights.new('p', 'POINT'); l.energy, l.color, l.shadow_soft_size = w, kit.hexcol(c), r
    o = bpy.data.objects.new('p', l); o.location = at; bpy.context.scene.collection.objects.link(o); return o


MID = V(-7.50, 48.70, 5.13)


def studio():
    sc = bpy.context.scene
    w = bpy.data.worlds.new('studio'); w.use_nodes = True; sc.world = w
    w.node_tree.nodes['Background'].inputs[0].default_value = (.30, .30, .36, 1); w.node_tree.nodes['Background'].inputs[1].default_value = .6
    sc.compositing_node_group = None
    out = []
    for p, e, c, s in (((-1.8, -2.0, 1.8), 70, '#fff0dc', .9), ((2.2, -1.4, 1.2), 32, '#ffd9b8', 1.0), ((1.4, 2.2, 1.8), 50, '#ffe2c8', .9), ((-2.4, 1.2, 1.0), 45, '#bfe6ee', 1.0)):
        l = bpy.data.lights.new('studio', 'AREA'); l.energy, l.color, l.size = e, kit.hexcol(c), s
        o = bpy.data.objects.new('studio', l); o.location = MID + V(*p); o.rotation_euler = (-Vector(p)).to_track_quat('-Z', 'Y').to_euler(); sc.collection.objects.link(o); out.append(o)
    b = kit.Build('floor'); b.box(-30, 20, 30, 70, FL - .05, FL, material('floor', '#6a6670', rough=.9), .01); out.append(b.done())
    st = kit.Build('seat'); st.box(-7.78, -7.05, 48.50, 48.84, SEAT - .07, SEAT, material('seat', '#2a2d36', rough=.6), .02); st.box(-7.44, -7.36, 48.63, 48.71, FL, SEAT - .07, material('seat2', '#2a2d36', rough=.6), .01)
    st.box(-8.35, -7.45, 49.05, 49.5, DESK - .04, DESK, kit.varnished_wood('#7a5236'), .006); st.box(-8.49, -7.81, 49.15, 49.35, DESK, DESK + .030, material('kb', '#1c1e24', rough=.6), .006); out.append(st.done())
    return out


def eye(deg, dist, up, t, lens):
    """0: the painting's side (he looks to the left); 90: behind him"""
    a = math.radians(-90 + deg)
    return (Vector(t) + Vector((math.cos(a) * dist, math.sin(a) * dist, up)), t, lens)


ROOM = [None]


def proofs(dir, only, preview):
    os.makedirs(dir, exist_ok=True)
    s, k = (22, .6) if preview else (128, 1)
    P = lambda n: os.path.join(dir, n)
    if only & {'views', 'face', 'hands', 'orbit'}:
        L = studio()
        if 'views' in only: sheet(dir, 'views.png', [eye(q, 3.0, u, MID, 66) for q, u in zip(range(0, 360, 45), (.15, .30, .35, .45, .50, .45, .35, .30))], (800, 800), 4, k, s)
        if 'face' in only: sheet(dir, 'face.png', [eye(q, 1.05, .05, tuple(HEADAT + V(0, 0, -.03)), 80) for q in (0, -50)], (760, 760), 2, k, s)
        if 'hands' in only: kit.shot(P('hands.png'), kit.view_camera(*eye(-20, 1.1, .45, (-7.80, 49.0, 5.22), 70)), (1100, 760), k, samples=s)
        if 'orbit' in only: orbit(P('orbit.mp4'), MID, 2.5, .35, a0=-90, lens=58, samples=16 if preview else 28)
        for o in L: bpy.data.objects.remove(o)
    if only & {'compare', 'front', 'close', 'hd'}:
        stage(ROOM[0] or os.environ.get('END_HOUSES'))
        if 'compare' in only: compare(dir, BOX, 512 if preview else 2048)
        if 'hd' in only: zoom_shot(P('hd.png'), BOX, 12, s)
        if 'front' in only: kit.shot(P('front.png'), kit.painting_camera(), samples=s)
        if 'close' in only: kit.shot(P('close.png'), kit.view_camera(*eye(-14, 2.35, .32, (-7.55, 48.75, 5.22), 50)), (1500, 1100), k, samples=s)


if __name__ == '__main__':
    a, val = args()
    ROOM[0] = val('--room')
    kit.new_scene(); kit.painting_camera()
    c = build()
    print('triangles', triangles(c.all_objects))
    if '--glb' in a: export(c, os.path.join(kit.ROOT, 'assets', 'world_parts', 'char_coder.glb'))
    d = val('--render')
    if d: proofs(d, set((val('--only') or 'front,compare,close,views,orbit').split(',')), '--preview' in a)
