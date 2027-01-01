"""The trees one walks round, painted rather than baked: round limbs with their bark, and crowns made of masses, each of tufts of the
same leaf, all lit by one rule (the evening sky from above, the horizon's glow on what looks toward it, dusk below). No Blender:
python3 walk_crowns.py dojo|machines|cherry       (writes walk/tree_NAME.glb, walk/tree_NAME_wood.glb; cherry: the wood alone)"""
import json
import math
import os
import sys
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import CX, CY, EYE, F, W, webp, work, write_glb  # noqa: E402

UP = np.array([0, 0, 1.0])
SUN = np.array([.42, -.91, 0])                                                 # (where the horizon glows most: behind the painting's place)
COLS, ROWS, CARD = 4, 3, 256
lin = lambda s: np.where(s <= .04045, s / 12.92, ((np.maximum(s, 0) + .055) / 1.055) ** 2.4)
srgb = lambda x: np.where(x <= .0031308, x * 12.92, 1.055 * np.maximum(x, 1e-9) ** (1 / 2.4) - .055)
rgb = lambda h: lin(np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)]) / 255)
unit = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)                                       # (b may be below a)
    return t * t * (3 - 2 * t)


def noise(h, w, ny, nx, rng, round_=False):
    """a soft noise of ny by nx grains on h by w pixels, about 0, its left edge meeting its right one if wanted"""
    g = rng.normal(size=(ny + 6, nx + 6)).astype(np.float32)
    if round_:
        g[:, nx:] = g[:, :6]
    im = Image.fromarray(g).resize((max(1, round(w * (nx + 6) / nx)), max(1, round(h * (ny + 6) / ny))), 3)
    a, x, y = np.asarray(im), round(w * 3 / nx), round(h * 3 / ny)
    if round_:                                                                 # (the same columns at both edges)
        a = np.concatenate([a, a], 1)
        x = 0
    a = a[y:y + h, x:x + w]
    return np.pad(a, ((0, h - a.shape[0]), (0, w - a.shape[1])), 'edge') if a.shape != (h, w) else a


# ---- the leaves' picture: a dozen clumps, each leaf a stroke of two tones with its grain
def clumps(seed, n=92, length=28, slim=.48, flowers=0):
    """flowers: that many of the last clumps are of blossoms"""
    rng, S = np.random.default_rng(seed), 2
    N = CARD * S
    out = np.zeros((ROWS * CARD, COLS * CARD, 4))
    for c in range(COLS * ROWS):
        col, al = np.zeros((N, N, 3)), np.zeros((N, N))
        yy, xx = np.mgrid[0:N, 0:N] / N - .5
        k = smooth(.21, .16, np.hypot(xx, yy) * (1 + .18 * np.sin(5 * np.arctan2(yy, xx) + c)))      # (the dusk between its leaves: no pinholes)
        col, al = col + .22 * (k > 0)[..., None], np.maximum(al, k)
        if c >= COLS * ROWS - flowers:
            al[:] = 0
            blossoms(col, al, rng, N)
            n_ = 0
        else:
            n_ = n
        r = np.sqrt(rng.uniform(.0, 1, n)) * .37 * N
        r = np.sort(r)[::-1]                                                   # (the outer ones first, the middle over them)
        a = rng.uniform(0, 2 * np.pi) + np.arange(n) * 2.39996
        for i in range(n_):
            L = length * S * rng.uniform(.72, 1.12)
            way = a[i] + rng.normal() * .55
            d = np.array([math.cos(way), math.sin(way)])
            o = N / 2 + r[i] * np.array([math.cos(a[i]), math.sin(a[i])]) - d * L * .5
            x0, y0 = np.maximum(0, (o + np.minimum(0, d * L) - L * .4)).astype(int)
            x1, y1 = np.minimum(N, (o + np.maximum(0, d * L) + L * .4)).astype(int)
            y, x = np.mgrid[y0:y1, x0:x1].astype(float)
            s, t = ((x - o[0]) * d[0] + (y - o[1]) * d[1]) / L, (-(x - o[0]) * d[1] + (y - o[1]) * d[0]) / L
            t = t + .10 * rng.normal() * np.sin(np.clip(s, 0, 1) * np.pi)
            w = slim / 2 * np.sin(np.pi * np.clip(s, 0, 1) ** .78) ** .8 + 1e-6
            k = smooth(0, 2.6 * S / L, (w - np.abs(t)) * np.where((s > 0) & (s < 1), 1, 0))
            lit = -1 if d[0] > 0 else 1                                        # (its upper half is the lit one)
            v = .36 + .42 * i / n + rng.normal() * .08
            v = v * (1 + .20 * np.tanh(lit * t / w * 3)) * (1 - .30 * np.exp(-(t / .016) ** 2)) * (.86 + .22 * s)
            v = v * (1 + .07 * np.sin(t * 95 + 5 * np.sin(s * 5 + i)))          # (the brush's hairs, along the leaf)
            v = v + .16 * smooth(.72, .95, lit * t / w)                         # (the light caught on its edge)
            tone = 1 + rng.normal(size=3) * np.array([.07, .035, .05])
            q = col[y0:y1, x0:x1]
            q += (v[..., None] * tone - q) * k[..., None]
            al[y0:y1, x0:x1] = np.maximum(al[y0:y1, x0:x1], k)
        q = np.dstack([col, al]).reshape(CARD, S, CARD, S, 4)
        a_ = q[..., 3].mean((1, 3))
        p = (q[..., :3] * q[..., 3:]).sum((1, 3)) / np.maximum(q[..., 3].sum((1, 3)), 1e-6)[..., None]
        y, x = c // COLS * CARD, c % COLS * CARD
        out[y:y + CARD, x:x + CARD] = np.dstack([p, a_])
    for _ in range(14):                                                        # (the colours carried past the edges)
        w = (out[..., 3] > .02) | (out[..., :3].sum(2) > 0)
        s, m = np.zeros(out.shape[:2] + (3,)), np.zeros(out.shape[:2])
        for d in ((0, 1), (1, 0), (0, -1), (-1, 0)):
            s, m = s + np.roll(out[..., :3] * w[..., None], d, (0, 1)), m + np.roll(w, d, (0, 1))
        e = ~w & (m > 0)
        out[e, :3] = s[e] / m[e][:, None]
    e = out[..., :3].sum(2) == 0
    out[e, :3] = .5
    return np.clip(out, 0, 1)


def blossoms(col, al, rng, N):
    """a round head of small five-petalled flowers"""
    yy, xx = np.mgrid[0:N, 0:N].astype(float)
    for i in range(19):
        a, d, R = i * 2.39996, math.sqrt((18.5 - i) / 19) * .33 * N, N * rng.uniform(.115, .15)
        x, y, f = xx - N / 2 - d * math.cos(a), yy - N / 2 - d * math.sin(a), rng.uniform(0, 6.28)
        q, t = np.hypot(x, y) / R, np.arctan2(y, x) + f
        w = .62 + .38 * np.abs(np.cos(2.5 * t)) ** .6
        k = smooth(1.0, .90, q / w)
        v = (.52 + .30 * i / 19 + rng.normal() * .05) * (.66 + .42 * smooth(.05, .75, q)) * (1 - .16 * np.exp(-(np.cos(2.5 * t) / .16) ** 2)) * (1 - .10 * y / R) * (1 + .05 * np.sin(t * 24))
        col += (v[..., None] * (1 + rng.normal(size=3) * .03) - col) * k[..., None]
        al[:] = np.maximum(al, k)


# ---- the light: what a leaf or a piece of bark turned toward `n` receives
class Tone:
    def __init__(self, deep, mid, lit, edge, **k):
        self.deep, self.mid, self.lit, self.edge = map(rgb, (deep, mid, lit, edge))


def leaf_light(tone, up, air, rim):
    """up: 0 underneath, 1 on top; air: 0 inside the crown, 1 out of it; rim: how much it looks toward the horizon, out of the crown"""
    a = (smooth(.22, .68, up) * (.3 + .7 * air))[:, None]
    b = (smooth(.58, .98, up) * air ** 2)[:, None]
    c = tone.deep + (tone.mid - tone.deep) * a + (tone.lit - tone.mid) * b
    return c + (tone.edge - c) * np.clip(rim, 0, 1)[:, None]


def cards(tufts, tone, pic, rng, per=24, size=1.25, bounds=None, kinds=(0, COLS * ROWS), stray=.50, dome=1.72):
    """tufts: (centre, radius, outward, air). Each: small cut-out cards on a dome"""
    mean = lin(pic[..., :3][pic[..., 3] > .5]).mean(0)
    V, T, I, Q = [], [], [], []
    A, B = np.array([t[0] for t in tufts]), np.array([t[1] for t in tufts])
    A = A - UP * (B * .30)[:, None]
    for i, (c, r, o, air) in enumerate(tufts):
        ax = unit(o * .55 + UP * .75)
        n = max(7, int(round(per * (r / .3) ** 1.2)))
        for j in range(n):
            g = (j + .5) / n * dome                                            # (a spiral from the top, down to a little under the middle)
            f = j * 2.39996 + rng.normal() * .3
            e1 = unit(np.cross(ax, [.3, .7, .2]))
            e2 = np.cross(ax, e1)
            d = ax * (1 - g) + math.sqrt(max(0, 1 - (1 - g) ** 2)) * (e1 * math.cos(f) + e2 * math.sin(f))
            m = c + d * r * np.array([1, 1, .82]) * rng.uniform(.62, 1.0)
            z = unit(d + rng.normal(size=3) * stray)
            x = unit(np.cross(z, UP * .9 + rng.normal(size=3) * .55))
            y = np.cross(z, x)
            h = r * size / 2 * rng.uniform(.82, 1.12)
            P = np.array([m + (x * sx + y * sy) * h for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
            near = smooth(1.45, .70, np.linalg.norm(A - m, axis=1) / B)         # (in the shade of its neighbours)
            near[i] = 0
            dim = math.exp(-.50 * near.sum())
            if bounds and not bounds(m, P, h):
                continue
            q = (P - c) / r
            up = .12 + .38 * dim + .5 * np.clip(q @ ax * .62 + q[:, 2] * .42, -1, 1) + rng.normal() * .05
            w = unit(q + d * .6)
            rim = (smooth(.35, 1.05, w @ SUN) * .55 + smooth(.55, 1.1, w @ o) * .25) * smooth(.25, .7, up) * air ** 2 * dim * rng.uniform(.35, 1.1)
            k = leaf_light(tone, up, np.full(4, air * (.35 + .65 * dim)), rim) * rng.uniform(.84, 1.16)
            t, b = rng.integers(*kinds), len(V)
            V += list(P)
            for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                T.append(((t % COLS + .5 + sx * .496) / COLS, (t // COLS + .5 - sy * .496) / ROWS))
            Q += list(np.clip(k / mean, .004, 3))
            I += [b, b + 1, b + 2, b, b + 2, b + 3]
    return np.array(V), T, I, np.array(Q)


def spread(masses, gap, rng, inside=.80, n=60000, low=-.75):
    """points laid on the outside of a few masses (centre, half-sizes), `gap` apart at least: (place, outward, whose)"""
    C, R = np.array([m[0] for m in masses], float), np.array([m[1] for m in masses], float)
    area = (R[:, 0] * R[:, 1] + R[:, 1] * R[:, 2] + R[:, 0] * R[:, 2])
    k = rng.choice(len(C), n, p=area / area.sum())
    d = unit(rng.normal(size=(n, 3)))
    P = C[k] + d * R[k] * rng.uniform(.86, 1.0, n)[:, None]
    ok = d[:, 2] > low
    for i in range(len(C)):
        ok &= (k == i) | (np.linalg.norm((P - C[i]) / R[i], axis=1) > inside)
    P, d, k, out = P[ok], unit(d / R[k])[ok], k[ok], []
    for i in range(len(P)):
        if not out or ((P[out] - P[i]) ** 2).sum(1).min() > gap ** 2:
            out.append(i)
    return [(P[i], d[i], k[i]) for i in out]


# ---- the wood: round limbs, each with its own piece of a picture
def curve(pts, step):
    p = np.array(pts, float)
    q = np.concatenate([[2 * p[0] - p[1]], p, [2 * p[-1] - p[-2]]])
    out = []
    for i in range(1, len(q) - 2):
        n = max(1, int(round(np.linalg.norm(q[i + 1] - q[i])[()] / step)))
        for t in np.arange(n) / n:
            a, b, c, d = q[i - 1:i + 3]
            out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return np.array(out + [p[-1]])


class Wood:
    """limbs: (places (n, 3), radii (n), sides, texels a metre)"""
    def __init__(self, tone, rng, side=1024, lamp=None, shade=None, rings=False):
        self.tone, self.rng, self.side, self.lamp, self.shade = tone, rng, side, lamp, shade
        self.V, self.T, self.I, self.P = [], [], [], []
        self.limbs, self.rings = [], rings

    def add(self, pts, radii, sides, tex, foot=0, **k):
        self.limbs.append(dict(p=np.asarray(pts, float), r=np.asarray(radii, float), n=sides, tex=tex, foot=foot, **k))

    def bark(self, h, w, L, girth, tex, big):
        """its relief (m) and its worn places: long plates with furrows between them, which wander"""
        rng = self.rng
        ny, nx = max(2, int(L / (.42 * big))), max(3, int(girth / (.062 * big)))
        warp = noise(h, w, max(2, ny * 2), max(3, nx // 2), rng, True)
        a = noise(h, w, ny, nx, rng, True) + .18 * warp
        f = np.exp(-(a / .13) ** 2)                                            # (the furrows: where the noise crosses nought)
        b = noise(h, w, ny * 3, nx * 2, rng, True)
        f2 = np.exp(-(b / .15) ** 2) * .45
        fine = noise(h, w, max(2, h // 7), max(3, int(w / 2.2)), rng, True)          # (the brush's hairs, along the limb)
        if self.rings:                                                         # (a cherry's short lines across)
            g = np.exp(-((noise(h, w, max(3, int(L / (.045 * big))), max(3, int(girth / (.16 * big))), rng, True) - 1.0) / .42) ** 2)
            b = b + .7 * g
            H = -.016 * f + .004 * g + .006 * b + .0016 * fine
            return H * big, f * .8, b, fine
        H = -.020 * f - .008 * f2 + .005 * b + .0016 * fine
        return H * big, f, b, fine

    def paint(self, l, x0, y0, w, h):
        """the limb's picture, light included, laid at (x0, y0)"""
        p, r, t = l['p'], l['r'], self.tone
        s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
        L, big = s[-1], l.get('big', np.clip(r.max() / .2, .28, 2.2))
        v, u = np.linspace(0, L, h), (np.arange(w) + .5) / w * 2 * np.pi
        girth = 2 * np.pi * float(np.median(r))
        H, f, b, fine = self.bark(h, w, L, girth, l['tex'], big)
        E1, E2, D = [np.stack([np.interp(v, s, e[:, i]) for i in range(3)], 1) for e in l['frame']]
        n = E1[:, None] * np.cos(u)[None, :, None] + E2[:, None] * np.sin(u)[None, :, None]
        side = -E1[:, None] * np.sin(u)[None, :, None] + E2[:, None] * np.cos(u)[None, :, None]
        gy, gx = np.gradient(H, L / max(1, h - 1), 1)
        gx = gx * w / girth
        n = unit(n - side * (gx * 1.5)[..., None] - D[:, None] * (gy * 1.5)[..., None])
        at = np.stack([np.interp(v, s, p[:, i]) for i in range(3)], 1)
        sky, glow, back = .5 + .5 * n[..., 2], np.maximum(0, n @ SUN) ** 1.3, np.maximum(0, n @ -SUN) ** 1.5
        cream = smooth(.1, 1.3, b)
        alb = t.bark[0] + (t.bark[1] - t.bark[0]) * np.clip(.5 + .28 * b + .16 * noise(h, w, max(2, h // 60), 5, self.rng, True), 0, 1)[..., None]
        alb = alb * (1 + .30 * cream)[..., None] * (1 + .10 * np.tanh(fine))[..., None] * (1 - .62 * f)[..., None]
        light = t.sky * (sky ** 1.2)[..., None] + t.glow * glow[..., None] + t.far * back[..., None] + t.low
        if self.lamp:
            light = light + self.lamp(at[:, None] + n * .05, n)
        c = alb * light
        c = c * l.get('dim', 1)
        if self.shade:
            c = c * self.shade(at)[:, None, None]
        self.img[y0:y0 + h, x0:x0 + w] = c
        self.img[y0:y0 + h, x0 + w:x0 + w + 2] = c[:, :2]
        self.img[y0:y0 + h, x0 - 2:x0] = c[:, -2:]
        self.img[y0 + h:y0 + h + 2, x0 - 2:x0 + w + 2] = self.img[y0 + h - 1, x0 - 2:x0 + w + 2]
        self.img[y0 - 2:y0, x0 - 2:x0 + w + 2] = self.img[y0, x0 - 2:x0 + w + 2]

    def done(self, name, quality=88):
        for l in self.limbs:                                                   # (its frames, carried along without a twist)
            p = l['p']
            D = unit(np.gradient(p, axis=0))
            e = unit(np.cross(D[0], [0, 1, 0]) if abs(D[0][1]) < .9 else np.cross(D[0], [1, 0, 0]))
            E1 = []
            for d in D:
                e = unit(e - d * (e @ d))
                E1.append(e)
            l['frame'] = (np.array(E1), np.cross(D, E1), D)
            l['len'] = np.linalg.norm(np.diff(p, axis=0), axis=1).sum()
            l['px'] = (l.get('wide') or max(10, int(round(2 * np.pi * np.median(l['r']) * l['tex']))), max(8, int(round(l['len'] * l['tex']))))
        k = 1.0
        while True:                                                            # (packed in rows, the longest first; smaller if they do not fit)
            x = y = 4
            row, ok, at = 0, True, {}
            for i in sorted(range(len(self.limbs)), key=lambda i: -self.limbs[i]['px'][1]):
                l = self.limbs[i]
                w, h = [max(8, int(q * (1 if l.get('keep') else k))) for q in l['px']]
                if x + w + 4 > self.side:
                    x, y, row = 4, y + row + 5, 0
                if y + h + 4 > self.side:
                    ok = False
                    break
                at[i] = (x, y, w, h)
                x, row = x + w + 5, max(row, h)
            if ok:
                break
            k *= .95
        print(name, len(self.limbs), 'limbs, their picture x', round(k, 2), 'filled', round((y + row) / self.side, 2))
        self.img = np.full((self.side, self.side, 3), np.nan)
        V, T, I = [], [], []
        for i, l in enumerate(self.limbs):
            x, y, w, h = at[i]
            self.paint(l, x, y, w, h)
            p, r, n, (E1, E2, D), b = l['p'], l['r'], l['n'], l['frame'], len(V)
            s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]) / l['len']
            ph = self.rng.uniform(0, 6.28, 4)
            for j in range(len(p)):
                for a in range(n + 1):
                    u = 2 * np.pi * a / n
                    q = r[j] * (1 + .05 * math.sin(2 * u + ph[0] + s[j] * 7) + .035 * math.sin(3 * u + ph[1] - s[j] * 9))
                    if l['foot']:                                              # (the roots)
                        z = max(0, p[j][2] - l.get('floor', 0)) / l['foot']
                        q *= 1 + math.exp(-z * 2.2) * (.42 + .30 * math.sin(5 * u + ph[2]) + .16 * math.sin(3 * u + ph[3]))
                    V.append(p[j] + (E1[j] * math.cos(u) + E2[j] * math.sin(u)) * q)
                    T.append(((x + w * a / n) / self.side, (y + .5 + (h - 1) * s[j]) / self.side))
            for j in range(len(p) - 1):
                for a in range(n):
                    q = b + j * (n + 1) + a
                    I += [q, q + 1, q + n + 2, q, q + n + 2, q + n + 1]
        e = np.isnan(self.img[..., 0])
        self.img[e] = np.nanmean(self.img.reshape(-1, 3), 0)
        V = np.array(V)
        pic = (srgb(np.clip(self.img, 0, 1)) * 255).round().astype(np.uint8)
        write_glb(work('walk', name + '.glb'), [(name, 'bark', V[:, [0, 2, 1]] * (1, 1, -1), T, I, webp(pic, quality=quality))], blend=False)
        return pic


def grown(wood, name, least, sides, tex, step, short=.5, sink=0, skip=(), **more):
    """the limbs of a tree grown before (walk_skel.py): those thicker than `least`; sides(r), tex(r)"""
    d = np.load(work('walk', 'skel_%s.npz' % name))
    P, R, n = d['P'], d['R'], 0
    for k, c in enumerate(np.split(d['C'], np.cumsum(d['L'])[:-1])):
        c = c[R[c] > least * (.8 if R[c].max() > 2 * least else 1)]
        if k in skip or len(c) < 3:
            continue
        p, r = P[c], R[c].copy()
        L = np.linalg.norm(np.diff(p, axis=0), axis=1).sum()
        if L < short:
            continue
        r[0] = min(r[0], r[1] * 1.15)                                          # (it leaves its parent at its own size, with a little collar)
        j = np.unique(np.linspace(0, len(c) - 1, max(3, int(L / step(r.max())) + 1)).round().astype(int))
        k_ = (np.pad(p, ((1, 1), (0, 0)), 'edge')[:-2] + p * 2 + np.pad(p, ((1, 1), (0, 0)), 'edge')[2:]) / 4
        k_[0], k_[-1] = p[0], p[-1]
        r[-1] *= .5
        wood.add(k_[j], r[j], sides(r.max()), tex(r.max()), **more)
        n += 1
    return n


def limb_to(wood, skeleton, q, r, tex, sides, rng, sag=.12, least=.006, step=.14, **more):
    """a branch from the nearest place of the skeleton to q, leaving along its limb"""
    P, D, R = skeleton
    d = np.linalg.norm(P - q, axis=1) + 1.2 * np.maximum(0, P[:, 2] - q[2] + .05)
    i = int(np.argmin(d))
    a, L = P[i], np.linalg.norm(q - P[i])
    m = a + (q - a) * .45 + D[i] * L * .18 + np.array([0, 0, sag * L]) + rng.normal(size=3) * .06 * L
    c = curve([a, m, q], min(step, max(.05, L / 3)))
    r0 = min(r, R[i] * .7)
    k = r0 + (least - r0) * np.linspace(0, 1, len(c)) ** .8
    wood.add(c, k, sides, tex, **more)
    return c, k


def twigs(wood, sk, tufts, rng, r=.022, reach=1.0):
    """a twig to each tuft, the nearest first, each from what has grown already; it ends under the leaves"""
    left = [(t[0] - t[2] * t[1] * .55 - UP * t[1] * .35) for t in tufts]
    while left:
        d = [np.linalg.norm(sk[0] - q, axis=1).min() for q in left]
        q, L = left.pop(int(np.argmin(d))), min(d)
        if L < .10:
            continue
        b, k = limb_to(wood, sk, q, r * min(1, .5 + L), 60, 5, rng, sag=-.05, least=.005, step=.22, dim=.5)
        sk = join(sk, b, k)


def join(sk, c, r):
    return np.concatenate([sk[0], c]), np.concatenate([sk[1], unit(np.gradient(c, axis=0))]), np.concatenate([sk[2], r])


DUSK = Tone('#0b0d20', '#22264a', '#625e9a', '#94608a')
DUSK.bark = (rgb('#2c2129'), rgb('#7c626c'))
DUSK.sky, DUSK.glow, DUSK.far, DUSK.low = np.array([.25, .22, .40]), np.array([.50, .22, .20]), np.array([.16, .09, .15]), np.array([.035, .032, .065])

# the dojo tree's outline in the painting, px (its right side down, then its underside)
EDGE = np.array([(0, 42), (30, 35), (50, 46), (66, 72), (84, 70), (112, 74), (126, 95), (128, 140), (145, 143), (170, 156), (175, 186), (200, 194), (219, 232), (230, 252), (230, 318),
                 (206, 332), (226, 358), (229, 428), (207, 462), (180, 455), (150, 452), (140, 466), (100, 470), (60, 462), (0, 464)], float)


def inside(poly, u, v):
    x, y, r = poly[:, 0], poly[:, 1], np.zeros(np.shape(u), bool)
    for i in range(len(poly)):
        j = i - 1
        r ^= ((y[i] > v) != (y[j] > v)) & (u < (x[j] - x[i]) * (v - y[i]) / (y[j] - y[i] + 1e-9) + x[i])
    return r


def apart(poly, u, v):
    """px from the outline"""
    best = np.full(np.shape(u), 1e9)
    for a, b in zip(poly, np.roll(poly, -1, 0)):
        d = b - a
        t = np.clip(((u - a[0]) * d[0] + (v - a[1]) * d[1]) / max(d @ d, 1e-9), 0, 1)
        best = np.minimum(best, np.hypot(u - a[0] - t * d[0], v - a[1] - t * d[1]))
    return best


to_px = lambda P: (CX + P[..., 0] / P[..., 1] * F, CY - (P[..., 2] - EYE) / P[..., 1] * F)


def dojo():
    rng = np.random.default_rng(11)
    poly = np.concatenate([EDGE, [(-700, 470), (-700, -700), (0, -700)]])      # (beyond the picture's edge: free)
    masses = [((-4.25, 4.75, 4.85), (1.00, 1.15, .78)), ((-3.75, 3.35, 4.05), (.98, .88, .72)), ((-4.15, 6.55, 4.35), (.98, 1.02, .80)), ((-3.15, 4.75, 3.65), (.72, .85, .62)),
              ((-4.05, 2.75, 2.95), (.82, .72, .52)), ((-3.10, 4.25, 2.65), (.78, .80, .50)), ((-4.00, 6.65, 2.95), (.95, .88, .55)), ((-4.55, 5.55, 3.55), (.60, .8, .6))]
    top = max(m[0][2] + m[1][2] for m in masses)

    def fits(m, P, h):
        if P[:, 0].min() < -5.38 or P[:, 2].min() < 1.9:                       # (the house; one's head)
            return False
        e = (P + np.roll(P, 1, 0)) / 2
        u, v = to_px(np.concatenate([m + (P - m) * .64, m + (e - m) * .88]))
        seen = (u > -2) & (u < W) & (v > -60)
        return not (seen & ~inside(poly, u, v) & (apart(poly, u, v) > 1.5)).any()
    tufts = []
    for p, d, k in spread(masses, .37, rng):
        r = rng.uniform(.25, .38)
        u, v = to_px(p)
        if u > 0 and v > -20:                                                  # (drawn back behind the painted edge)
            for _ in range(40):
                u, v = to_px(p)
                if (inside(poly, u, v) and apart(poly, u, v) > .55 * r / p[1] * F) or u < 0:
                    break
                p = p + np.array([-.05, 0, .0]) + (np.array([0, 0, -.03]) if v < 200 else 0)
            else:
                continue
        if p[0] - r * .5 < -5.3:
            continue
        tufts.append([p, r, d, 1.0, k])
    # the painted edge itself, and what the painting shows whole
    L = np.concatenate([np.linspace(a, b, max(2, int(np.hypot(*(b - a)) / 7)), endpoint=False) for a, b in zip(EDGE[:-1], EDGE[1:])])
    for i in range(0, len(L), 3):
        a = L[i]
        t = unit(L[min(i + 2, len(L) - 1)] - L[max(i - 2, 0)])
        r_, dist = rng.uniform(.17, .25), 4.55 + .45 * math.sin(a[1] * .021 + 1) + rng.normal() * .15
        c = a + np.array([-t[1], t[0]]) * r_ / dist * F * .66
        if c[0] < -10 or not inside(poly, c[0], c[1]):
            continue
        p = np.array([(c[0] - CX) / F * dist, dist, EYE + (CY - c[1]) / F * dist])
        if p[2] > 2.0 and (not tufts or min(np.linalg.norm(p - q[0]) for q in tufts) > .13):
            tufts.append([p, r_, unit(np.array([.8, -.3, .2])), 1.0, -1])
    for i in range(0, len(L), 2):                                              # (sprigs out to the line itself)
        t = unit(L[min(i + 2, len(L) - 1)] - L[max(i - 2, 0)])
        dist = 4.5 + .45 * math.sin(L[i][1] * .021 + 1)
        c = L[i] + np.array([-t[1], t[0]]) * rng.uniform(9, 15)
        if c[0] > 0 and inside(poly, c[0], c[1]):
            tufts.append([np.array([(c[0] - CX) / F * dist, dist, EYE + (CY - c[1]) / F * dist]), rng.uniform(.10, .13), unit(np.array([.8, -.3, .3])), 1.0, -3])
    for v in range(40, 464, 17):
        for u in range(4, 236, 17):
            if not inside(poly, u, v) or apart(poly, u, v) < 14:
                continue
            near = [q for q in tufts if (lambda a: math.hypot(a[0] - u, a[1] - v))(to_px(q[0])) < .8 * q[1] / q[0][1] * F]
            if not near:
                dist = 4.9 + rng.normal() * .35
                p = np.array([(u - CX) / F * dist, dist, EYE + (CY - v) / F * dist])
                tufts.append([p, .24, unit(np.array([.5, -.5, .4])), .9, -2])
    # the air round each: how many others stand over and out of it
    A = np.array([t[0] for t in tufts])
    for t in tufts:
        q = A - t[0]
        n = np.linalg.norm(q, axis=1)
        over = ((n > .05) & (n < 1.1) & ((q @ unit(t[2] + UP * 1.1)) > .55 * n)).sum()
        t[3] = float(np.clip(1.12 - .085 * over, .30, 1)) * (.72 + .28 * smooth(2.2, 4.2, t[0][2])) * (.58 + .42 * smooth(-.6, .45, t[2][2]))
    pic = clumps(5)
    V, T, I, Q = cards([t[:4] for t in tufts], DUSK, pic, rng, per=29, bounds=fits)
    print('dojo', len(tufts), 'tufts', len(I) // 3, 'triangles', V.min(0).round(2), V.max(0).round(2))
    im = (pic * 255).round().astype(np.uint8)
    write_glb(work('walk', 'tree_dojo.glb'), [('tree_dojo', 'leaves', V[:, [0, 2, 1]] * (1, 1, -1), T, I, webp(im, quality=86, alpha_quality=92, exact=True), Q)], blend='MASK')
    # the wood
    w = Wood(DUSK, rng, 1024, shade=lambda a: 1 - .45 * smooth(2.1, 3.3, a[:, 2]))
    path = [(-4.22, 4.72, .08), (-4.16, 4.74, .45), (-4.08, 4.78, .85), (-4.20, 4.80, 1.35), (-4.13, 4.79, 1.85), (-4.05, 4.76, 2.25), (-4.14, 4.80, 2.9), (-4.05, 4.72, 3.6), (-4.25, 4.78, 4.5)]
    c = curve(path, .075)
    k = .205 - .04 * smooth(0, 2.2, c[:, 2]) - .135 * smooth(1.9, 4.5, c[:, 2])
    w.add(c, k, 20, 200, foot=.34, floor=.12)
    sk = (c, unit(np.gradient(c, axis=0)), k)
    sk = tuple(a[c[:, 2] > 1.75] for a in sk)
    for m, _ in sorted(masses[1:], key=lambda m: m[0][2]):
        q = np.array(m) - [0, 0, .15]
        b, r = limb_to(w, sk, q, .105, 130, 12, rng, sag=.10, least=.030, step=.11)
        sk = join(sk, b[2:], r[2:])
    twigs(w, sk, tufts, rng)
    w.done('tree_dojo_wood')


PLUM = Tone('#0c0a18', '#251d33', '#564763', '#8a5570')
PINK = Tone('#42192c', '#70324a', '#99506a', '#ac5c68')
PLUM.__dict__.update({k: v for k, v in DUSK.__dict__.items() if k in ('bark', 'sky', 'glow', 'far', 'low')})
MACH = np.array([(200, 400), (331, 411), (345, 402), (365, 399), (386, 402), (406, 408), (425, 420), (438, 435), (448, 450), (457, 470), (463, 488), (460, 500), (448, 508), (437, 512),
                 (428, 535), (400, 560), (200, 620)], float)


def machines():
    rng = np.random.default_rng(3)
    d = np.load(work('walk', 'skel_machines.npz'))
    lo, hi = d['Fc'].min(0) - .12, d['Fc'].max(0) + .12

    def fits(m, P, h):
        if (P.min(0) < lo).any() or (P.max(0) > hi).any():
            return False
        e = (P + np.roll(P, 1, 0)) / 2
        u, v = to_px(np.concatenate([m + (P - m) * .64, m + (e - m) * .88]))
        return not ((u > 331) & ~inside(MACH, u, v) & (apart(MACH, u, v) > 1.5)).any()
    mid = d['Fc'].mean(0)
    tufts, heads = [], []
    for c, a, r, f in zip(d['Fc'], d['Fd'], d['Fr'], d['Ff']):
        r = float(np.clip(r * .92, .22, .40))
        o = unit(unit(c - mid) + a * .4)
        tufts.append([c - o * r * .25, r, o, .62 + .38 * float(smooth(-.9, .6, (c - mid)[2]))])
        if f > 0:
            heads.append([c + o * r * .46, r * rng.uniform(.30, .44), unit(o + a * .8), 1.0])
    pic = clumps(5, flowers=3)
    a = cards(tufts, PLUM, pic, rng, per=30, bounds=fits, kinds=(0, 9))
    b = cards(heads, PINK, pic, rng, per=9, size=1.7, bounds=fits, kinds=(9, 12), stray=.16, dome=.55)
    n = len(a[0])
    V, T, I, Q = np.concatenate([a[0], b[0]]), a[1] + b[1], a[2] + [i + n for i in b[2]], np.concatenate([a[3], b[3]])
    print('machines', len(tufts), 'tufts', len(heads), 'in flower', len(I) // 3, 'triangles')
    write_glb(work('walk', 'tree_machines.glb'), [('tree_machines', 'leaves', V[:, [0, 2, 1]] * (1, 1, -1), T, I, webp((pic * 255).round().astype(np.uint8), quality=86, alpha_quality=92, exact=True), Q)], blend='MASK')
    w = Wood(PLUM, rng, 1024, shade=lambda a: 1 - .40 * smooth(1.9, 3.0, a[:, 2]))
    grown(w, 'machines', .012, lambda r: 18 if r > .1 else 12 if r > .035 else 6, lambda r: 220 if r > .03 else 90, lambda r: .10 if r > .035 else .2, short=.25)
    w.limbs[0]['foot'], w.limbs[0]['floor'] = .22, .15
    w.done('tree_machines_wood')


def cherry():
    """its wood alone; its blossom is walk_trees.py's"""
    rng = np.random.default_rng(9)
    t = Tone('#000000', '#000000', '#000000', '#000000')
    t.__dict__.update({k: v for k, v in DUSK.__dict__.items() if k in ('sky', 'glow', 'far', 'low')})
    t.bark = (rgb('#3c2a34'), rgb('#8a6c7a'))
    t.low = np.array([.085, .060, .095])
    w = Wood(t, rng, 2048, shade=lambda a: 1 - .22 * smooth(4, 9, a[:, 2]), rings=True)
    d = np.load(work('walk', 'skel_cherry.npz'))
    c = d['C'][:d['L'][0]]
    p, r = d['P'][c], d['R'][c]
    k = int(np.argmax(p[:, 2] > 5.9))                                          # (the trunk to its fork, then what goes on from there)
    q = curve(p[:k + 1], .22)
    f = np.linspace(0, 1, len(q))
    w.add(q, np.interp(f, np.linspace(0, 1, k + 1), r[:k + 1]) * (1 - .42 * smooth(.80, 1, f)), 36, 140, foot=1.0, floor=0, wide=1900, keep=True, big=1.9)
    q = curve(p[k - 6:], .6)
    v = np.interp(np.linspace(0, 1, len(q)), np.linspace(0, 1, len(p) - k + 6), r[k - 6:])
    n = int((v > .14).sum())
    w.add(q[:n], v[:n] * (.80 + .2 * smooth(0, 4, np.arange(n))), 20, 44)
    for i in range(10):                                                        # (the roots, half out of the ground)
        a = i * .628 + rng.normal() * .12
        e, L = np.array([math.cos(a), math.sin(a), 0]), rng.uniform(2.3, 4.2)
        s = np.array([-e[1], e[0], 0]) * rng.normal() * .5
        q = curve([p[0] + e * .35 + UP * .75, p[0] + e * 1.45 + UP * .16, p[0] + e * (1.55 + L * .4) + s - UP * .02, p[0] + e * (1.5 + L) + s * .2 - UP * .12], .25)
        w.add(q, np.linspace(.42, .05, len(q)) ** 1.1, 14, 60, big=1.0)
    n = grown(w, 'cherry', .11, lambda r: 18 if r > .4 else 12 if r > .2 else 7, lambda r: 48 if r > .3 else 24, lambda r: .5 if r > .4 else .9 if r > .2 else 1.3, short=1.6, skip=(0,))
    print('cherry', n, 'limbs')
    w.done('tree_cherry_wood', 84)


if __name__ == '__main__':
    for n in sys.argv[1:]:
        globals()[n]()
