"""The bench the dojo and the drinks corner are made on: bevelled pieces, procedural materials, the glb, the proofs.

Every piece (a board, a tile, a can) is real geometry written into one batch per material: positions, its own normals, UVs in
METRES with the grain along V (each piece at its own place in the grain) and a vertex colour (COL: 0.75 is the material as it
is, more is a worn edge, less is grime). The materials are procedural and read only the UV and the vertex colour, so the
same material can be baked on a plain plane for the glb (textures on a mirrored repeat, 2 m a side), and the
exported piece looks as the rendered one. Coordinates: x right, y the depth from the eye, z up from the road, in metres.
"""
import math
import os
import random
import subprocess
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
W, H, F, CX, CY, EYE = 1456, 816, 959.5, 700.0, 615.0, 1.41
NEUTRAL = 0.75


def lin(c):
    c = c / 255.0
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def rgb(c, k=1.0):
    return tuple(min(1.0, lin(v) * k) for v in c) + (1.0,)


# ------------------------------------------------------------------------------------------------ the pieces
def _box_template():
    """24 corners (3 a corner, one per face), 6 faces, 12 edge chamfers, 8 corner chamfers, on signs"""
    vid, sg, ax = {}, [], []
    for a in range(3):
        for s in (-1, 1):
            for t in (-1, 1):
                for u in (-1, 1):
                    b, c = [k for k in range(3) if k != a]
                    v = [0, 0, 0]
                    v[a], v[b], v[c] = s, t, u
                    vid[(a, tuple(v))] = len(sg)
                    sg.append(v)
                    ax.append(a)
    sg, ax = np.array(sg, float), np.array(ax)
    pos = sg * 1.0
    for i, a in enumerate(ax):
        for k in range(3):
            if k != a:
                pos[i, k] *= 0.8

    def wind(f):
        p = pos[f]
        n = np.cross(p[1] - p[0], p[2] - p[0])
        return f if n @ p.mean(0) > 0 else f[::-1]
    main, ch = [], []
    for a in range(3):
        b, c = [k for k in range(3) if k != a]
        for s in (-1, 1):
            f = []
            for t, u in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                v = [0, 0, 0]
                v[a], v[b], v[c] = s, t, u
                f.append(vid[(a, tuple(v))])
            main.append(wind(f))
    for a in range(3):
        for b in range(a + 1, 3):
            c = 3 - a - b
            for s in (-1, 1):
                for t in (-1, 1):
                    q = []
                    for face, u in ((a, -1), (a, 1), (b, 1), (b, -1)):
                        v = [0, 0, 0]
                        v[a], v[b], v[c] = s, t, u
                        q.append(vid[(face, tuple(v))])
                    ch.append(wind(q))
    for s in (-1, 1):
        for t in (-1, 1):
            for u in (-1, 1):
                ch.append(wind([vid[(a, (s, t, u))] for a in range(3)]))
    return sg, ax, main, ch


SG, AX, MAIN, CHAM = _box_template()
_TEXT = {}
_LAT = np.random.default_rng(5).random((64, 64))


def vnoise(x, y):
    """smooth noise, 0..1, a value per unit square"""
    i, j = np.floor(x).astype(int), np.floor(y).astype(int)
    f, g = x - i, y - j
    f, g = f * f * (3 - 2 * f), g * g * (3 - 2 * g)
    L = lambda a, b: _LAT[a % 64, b % 64]
    return (L(i, j) * (1 - f) + L(i + 1, j) * f) * (1 - g) + (L(i, j + 1) * (1 - f) + L(i + 1, j + 1) * f) * g


def ramp(x, a, b):
    return np.clip((x - a) / (b - a), 0, 1)


class Bench:
    def __init__(self, seed=1):
        self.r = random.Random(seed)
        self.b = {}
        self.M = Matrix.Identity(4)
        self.stack = []
        self.group = 'main'
        self.alias = {}
        self.extra = set()
        self.round = False               # (low reliefs: each turned piece shaded round by its own colour)
        self.grime = None                # (a function of the world positions (n, 3) -> a factor on the vertex colour)

    # -- placing
    def push(self, loc=(0, 0, 0), rz=0.0, rx=0.0, ry=0.0, sc=1.0):
        self.stack.append(self.M)
        self.M = self.M @ (Matrix.Translation(loc) @ Matrix.Rotation(rz, 4, 'Z') @ Matrix.Rotation(ry, 4, 'Y')
                           @ Matrix.Rotation(rx, 4, 'X') @ Matrix.Scale(sc, 4))

    def squash(self, o, k):
        """stand on o, everything k times as deep (y): a low relief"""
        self.stack.append(self.M)
        self.M = self.M @ Matrix.Translation(o) @ Matrix.Diagonal((1, k, 1, 1))

    def pop(self):
        self.M = self.stack.pop()

    def frame(self, o, x, y):
        """stand on o with x and y as the axes (z their cross)"""
        x, y = Vector(x).normalized(), Vector(y).normalized()
        z = x.cross(y)
        m = Matrix((x, y, z)).transposed().to_4x4()
        m.translation = o
        self.stack.append(self.M)
        self.M = self.M @ m

    def add(self, mat, v, faces, n, uv, col):
        v, n, uv = np.asarray(v, float), np.asarray(n, float), np.asarray(uv, float)
        col = np.broadcast_to(np.asarray(col, float), (len(v),)) if np.ndim(col) < 2 else np.asarray(col, float)
        paint = None
        if mat in self.alias or mat[0] == '#':                      # (a colour alone: the one plain paint, tinted piece by piece)
            c = self.alias.get(mat) or tuple(int(mat[i:i + 2], 16) for i in (1, 3, 5))
            mat, paint = 'drink', np.array(rgb(c)[:3]) / .80
        M = np.array(self.M)
        v = v @ M[:3, :3].T + M[:3, 3]
        n = n @ np.linalg.inv(M[:3, :3])
        n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
        if col.ndim == 1:
            col = np.repeat(col[:, None], 3, 1)
        if paint is not None:
            col = col * paint
        if self.grime is not None:
            col = col * self.grime(v)[:, None]
        B = self.b.setdefault((self.group, mat), dict(v=[], n=[], uv=[], c=[], f=[], k=0))
        k = B['k']
        B['v'].append(v); B['n'].append(n); B['uv'].append(uv); B['c'].append(np.clip(col, 0, 1))
        B['f'] += [tuple(int(i) + k for i in f) for f in faces]
        B['k'] += len(v)

    def tone(self, tint, spread=0.10):
        return NEUTRAL * tint * (1.0 + self.r.uniform(-spread, spread))

    # -- a board, a post, a panel: every edge chamfered, the chamfer worn lighter
    def box(self, mat, lo, hi, bev=0.004, tint=1.0, wear=1.22, grain=None, spread=0.08):
        lo, hi = np.minimum(lo, hi).astype(float), np.maximum(lo, hi).astype(float)
        self.obox(mat, (lo + hi) / 2, hi - lo, None, bev, tint, wear, grain, spread)

    def obox(self, mat, c, size, R=None, bev=0.004, tint=1.0, wear=1.22, grain=None, spread=0.08):
        size = np.asarray(size, float)
        h = size / 2
        bv = min(bev, h.min() * 0.45)
        g = int(np.argmax(size)) if grain is None else grain
        p = SG * h
        inner = SG * (h - bv)
        idx = np.arange(24)
        q = inner.copy()
        q[idx, AX] = p[idx, AX]
        nr = np.zeros((24, 3))
        nr[idx, AX] = SG[idx, AX]
        ou, ov = self.r.uniform(0, 7), self.r.uniform(0, 7)
        uv = np.zeros((24, 2))
        for i in range(24):
            a = AX[i]
            o = [k for k in range(3) if k != a]
            if g in o:
                w = o[0] if o[1] == g else o[1]
                uv[i] = (q[i, w] + a * 0.37, q[i, g])
            else:
                uv[i] = (q[i, o[0]], q[i, o[1]] * 0.25)
        uv += (ou, ov)
        t = self.tone(tint, spread)
        if R is not None:
            R = np.array(R)[:3, :3]
            q, nr = q @ R.T, nr @ R.T
        q = q + np.asarray(c, float)
        if bv > 1e-5:
            self.add(mat, np.concatenate([q, q]), MAIN + [[i + 24 for i in f] for f in CHAM], np.concatenate([nr, nr]),
                     np.concatenate([uv, uv]), np.concatenate([np.full(24, t), np.full(24, min(1.0, t * wear))]))
        else:
            self.add(mat, q, MAIN, nr, uv, t)

    def beam(self, mat, p0, p1, w, h, bev=0.004, up=(0, 0, 1), ext=0.0, **kw):
        """a board from p0 to p1, w across, h along `up`"""
        p0, p1 = Vector(p0), Vector(p1)
        d = p1 - p0
        L = d.length + 2 * ext
        d.normalize()
        s = d.cross(Vector(up)).normalized()
        u = s.cross(d)
        R = Matrix((s, d, u)).transposed()
        self.obox(mat, (p0 + p1) / 2, (w, L, h), R, bev, grain=1, **kw)

    def cyl(self, mat, p0, p1, r, r1=None, n=16, caps=True, tint=1.0, bev=0.0, spread=0.05):
        L = (Vector(p1) - Vector(p0)).length
        r1 = r if r1 is None else r1
        b = min(bev, L * 0.4, r * 0.5)
        prof = [(r, 0), (r1, L)] if not b else [(r - b, 0), (r, b), (r1, L - b), (r1 - b, L)]
        self.lathe(mat, prof, p0, Vector(p1) - Vector(p0), n, caps, tint, spread)

    def lathe(self, mat, prof, o, axis=(0, 0, 1), n=20, caps=True, tint=1.0, spread=0.05, smooth=False, a0=0.0, a1=2 * math.pi):
        """a turned piece: prof [(radius, along)], each band with its own normals (smooth: shared)"""
        ax = Vector(axis).normalized()
        e = ax.orthogonal().normalized()
        f = ax.cross(e)
        full = abs(a1 - a0 - 2 * math.pi) < 1e-6
        an = np.linspace(a0, a1, n + 1)
        E = np.outer(np.cos(an), e) + np.outer(np.sin(an), f)
        A, o = np.array(ax), np.array(o, float)
        t = self.tone(tint, spread)
        off = self.r.uniform(0, 5)
        V, N, U, FF = [], [], [], []
        k = 0
        pr = [np.array(p, float) for p in prof]
        sl = []
        for a, b in zip(pr, pr[1:]):
            d = b - a
            m = np.array([d[1], -d[0]])
            sl.append(m / max(np.linalg.norm(m), 1e-9))
        arc = 0.0
        for i, (a, b) in enumerate(zip(pr, pr[1:])):
            m0 = m1 = sl[i]
            if smooth:
                m0 = sl[i] + (sl[i - 1] if i else 0)
                m1 = sl[i] + (sl[i + 1] if i + 1 < len(sl) else 0)
            d = np.linalg.norm(b - a)
            for (rr, z), m, s in ((a, m0, arc), (b, m1, arc + d)):
                V.append(o + E * rr + A * z)
                N.append(E * m[0] + A * m[1])
                U.append(np.stack([an * max(p[0] for p in pr) + off, np.full(n + 1, s + off)], 1))
            arc += d
            FF += [(k + j, k + j + 1, k + n + 1 + j + 1, k + n + 1 + j) for j in range(n)]
            k += 2 * (n + 1)
        if caps:
            for (rr, z), s in ((pr[0], -1), (pr[-1], 1)):
                if rr < 1e-5:
                    continue
                V.append(o + E[:-1 if full else None] * rr + A * z)
                m = len(V[-1])
                N.append(np.repeat((A * s)[None], m, 0))
                U.append(np.stack([np.cos(an[:m]) * rr + off, np.sin(an[:m]) * rr + off], 1))
                fc = tuple(range(k, k + m))
                FF.append(fc if s > 0 else fc[::-1])
                k += m
        if self.round:
            NN = np.concatenate(N); NN = NN / np.maximum(np.linalg.norm(NN, axis=1, keepdims=True), 1e-9)
            c_ = np.clip(-NN[:, 1], 0, 1); hi = np.exp(-((NN[:, 0] + .45) / .16) ** 2)
            t = t * (.42 + .62 * c_ + .42 * hi)
        self.add(mat, np.concatenate(V), FF, np.concatenate(N), np.concatenate(U), t)

    def tube(self, mat, pts, r, n=10, tint=1.0, bend=0.0, spread=0.05):
        """a pipe along points, its elbows rounded by `bend`"""
        P = [Vector(p) for p in pts]
        if bend:
            Q = [P[0]]
            for a, b, c in zip(P, P[1:], P[2:]):
                k = min(bend, (a - b).length * .45, (c - b).length * .45)
                s, e = b + (a - b).normalized() * k, b + (c - b).normalized() * k
                for i in range(7):
                    u = i / 6
                    Q.append(s * (1 - u) ** 2 + b * 2 * u * (1 - u) + e * u * u)
            P = Q + [P[-1]]
        t = self.tone(tint, spread)
        d0 = (P[1] - P[0]).normalized()
        e = d0.orthogonal().normalized()
        V, N, U, s = [], [], [], 0.0
        an = np.linspace(0, 2 * math.pi, n + 1)
        for i, p in enumerate(P):
            d = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized()
            e = (e - d * e.dot(d)).normalized()
            f = d.cross(e)
            R = np.outer(np.cos(an), e) + np.outer(np.sin(an), f)
            V.append(np.array(p) + R * (r[min(i, len(r) - 1)] if isinstance(r, list) else r)); N.append(R)
            s += (p - P[i - 1]).length if i else 0
            U.append(np.stack([an * (r[0] if isinstance(r, list) else r), np.full(n + 1, s)], 1))
        FF = [(i * (n + 1) + j, i * (n + 1) + j + 1, (i + 1) * (n + 1) + j + 1, (i + 1) * (n + 1) + j)
              for i in range(len(P) - 1) for j in range(n)]
        k = len(P) * (n + 1)
        for i, s in ((0, -1), (len(P) - 1, 1)):
            d = (P[1] - P[0]) if i == 0 else (P[-1] - P[-2])
            V.append(V[i][:-1]); N.append(np.repeat((np.array(d.normalized()) * s)[None], n, 0)); U.append(U[i][:-1])
            fc = tuple(range(k, k + n)); k += n
            FF.append(fc if s > 0 else fc[::-1])
        self.add(mat, np.concatenate(V), FF, np.concatenate(N), np.concatenate(U), t)

    def grid(self, mat, P, tint=1.0, uv=None, thick=0.0, col=None, spread=0.05, flip=False):
        """a sheet through points P (m, n, 3), smooth; thick: a second face behind it and its rim"""
        P = np.asarray(P, float)
        m, n = P.shape[:2]
        du, dv = np.gradient(P, axis=1), np.gradient(P, axis=0)
        N = np.cross(du, dv)
        N /= np.maximum(np.linalg.norm(N, axis=2, keepdims=True), 1e-9)
        if flip:
            N = -N
        if uv is None:
            u = np.concatenate([np.zeros((m, 1)), np.cumsum(np.linalg.norm(np.diff(P, axis=1), axis=2), 1)], 1)
            v = np.concatenate([np.zeros((1, n)), np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=2), 0)], 0)
            uv = np.stack([u + self.r.uniform(0, 5), v + self.r.uniform(0, 5)], 2)
        t = self.tone(tint, spread)
        c = np.full((m, n), t) if col is None else col * t
        fs = [(i * n + j, i * n + j + 1, (i + 1) * n + j + 1, (i + 1) * n + j) for i in range(m - 1) for j in range(n - 1)]
        if flip:
            fs = [f[::-1] for f in fs]
        self.add(mat, P.reshape(-1, 3), fs, N.reshape(-1, 3), uv.reshape(-1, 2), c.reshape(-1))
        if thick:
            Q = P - N * thick
            self.add(mat, Q.reshape(-1, 3), [f[::-1] for f in fs], -N.reshape(-1, 3), uv.reshape(-1, 2), c.reshape(-1) * .9)
            rim = [(i, 0) for i in range(m)] + [(m - 1, j) for j in range(1, n)] + [(i, n - 1) for i in range(m - 2, -1, -1)] \
                + [(0, j) for j in range(n - 2, 0, -1)]
            I = np.array(rim + rim[:1])
            a, b = P[I[:, 0], I[:, 1]], Q[I[:, 0], I[:, 1]]
            cen = P.reshape(-1, 3).mean(0)
            V, NN, U, FF = [], [], [], []
            for k in range(len(I) - 1):
                q = [a[k], a[k + 1], b[k + 1], b[k]]
                nn = np.cross(q[1] - q[0], q[2] - q[0])
                if np.linalg.norm(nn) < 1e-12:
                    continue
                o = (0, 1, 2, 3)
                if nn @ (a[k] - cen) < 0:
                    nn, o = -nn, (3, 2, 1, 0)
                FF.append(tuple(len(V) + z for z in o))
                V += q; NN += [nn] * 4; U += [uv[tuple(I[k])], uv[tuple(I[k + 1])], uv[tuple(I[k + 1])], uv[tuple(I[k])]]
            self.add(mat, V, FF, NN, U, min(1, t * 1.15))

    def prism(self, mat, poly, plane, a, b, tint=1.0, holes=False, bev=0.0, wear=1.2, spread=0.06, grain=1):
        """a flat outline (2D) in the plane 'xz', 'yz' or 'xy', pushed from a to b along the third axis, its rims chamfered"""
        A = {'xz': (0, 2, 1), 'yz': (1, 2, 0), 'xy': (0, 1, 2)}[plane]
        p = np.asarray(poly, float)
        ar = np.sum(p[:, 0] * np.roll(p[:, 1], -1) - np.roll(p[:, 0], -1) * p[:, 1])
        if ar < 0:
            p = p[::-1]
        a, b = min(a, b), max(a, b)
        e = np.roll(p, -1, 0) - p
        en = np.stack([e[:, 1], -e[:, 0]], 1)
        en /= np.maximum(np.linalg.norm(en, axis=1, keepdims=True), 1e-9)
        mit = en + np.roll(en, 1, 0)
        mit /= np.maximum((mit * en).sum(1, keepdims=True), 0.3)
        pin = p - mit * bev
        t = self.tone(tint, spread)
        k = len(p)
        if grain != 1:                                              # (the grain runs with the piece's longest edge)
            g_ = e[np.argmax(np.linalg.norm(e, axis=1))]; g_ = g_ / np.linalg.norm(g_)
            along = np.array([[-g_[1], g_[0]], [g_[0], g_[1]]])
        off = np.array([self.r.uniform(0, 5), self.r.uniform(0, 5)])

        def V3(q, w):
            v = np.zeros((len(q), 3)); v[:, A[0]], v[:, A[1]], v[:, A[2]] = q[:, 0], q[:, 1], w
            return v
        chir = 1 if plane in ('xy', 'yz') else -1
        for w, s in ((a, -1), (b, 1)):
            nn = np.zeros((k, 3)); nn[:, A[2]] = s
            f = tuple(range(k))
            self.add(mat, V3(pin, w), [f if s * chir > 0 else f[::-1]], nn, (pin if grain == 1 else pin @ along) + off, t)
        rings = [(pin, a, None), (p, a + bev, 1), (p, b - bev, 0), (pin, b, None)] if bev else [(p, a, 0), (p, b, 0)]
        for (q0, w0, _), (q1, w1, _) in zip(rings, rings[1:]):
            side = abs(w1 - w0) > bev * 1.01 or not bev
            for i in range(k):
                j = (i + 1) % k
                v = np.concatenate([V3(q0[[i, j]], w0), V3(q1[[j, i]], w1)])
                n2 = V3(en[[i, i, i, i]], 0)
                if not side:
                    n2[:, A[2]] = -1 if w0 == a else 1
                L = np.linalg.norm(e[i])
                uv = np.array([[w0, 0], [w0, L], [w1, L], [w1, 0]]) + off
                f = (0, 1, 2, 3) if chir > 0 else (3, 2, 1, 0)
                self.add(mat, v, [f], n2, uv, t if side else min(1, t * wear))

    def skin(self, mat, u0, u1, z0, z1, y, step=.12, R=None, c=None, tint=1.0, stepz=None, rows=None):
        """a face cut into small cells, so that the dirt (the vertex colour) can run and spot on it"""
        n, m = max(2, int((u1 - u0) / step) + 1), max(2, int((z1 - z0) / (stepz or step)) + 1)
        P = np.array([[(u, y, z) for u in np.linspace(u0, u1, n)] for z in (np.linspace(z0, z1, m) if rows is None else [z0 + (z1 - z0) * q for q, _ in rows])])
        U = P[:, :, [2, 0]] + (self.r.uniform(0, 5), self.r.uniform(0, 5)) if u1 - u0 > z1 - z0 else P[:, :, [0, 2]] + (self.r.uniform(0, 5), self.r.uniform(0, 5))
        if R is not None:
            P = P @ np.array(R).T
        if c is not None:
            P = P + np.array(c)
        self.grid(mat, P, tint, uv=U, spread=0, col=None if rows is None else np.repeat(np.array([q for _, q in rows])[:, None], n, 1))

    def chips(self, mat, u0, u1, z0, z1, y, n, size=.010, edge=True, tall=1.0, foot=0.0):
        """flakes gone from a painted face (facing -y): crooked little patches, most of them along its edges; tall > 1: runs;
        foot: the share of them kept near the bottom"""
        r = self.r
        home = None
        for _ in range(n):
            u, z = r.uniform(u0, u1), r.uniform(z0, z1)
            if home and r.random() < .72:                           # (they gather: most beside the one before)
                u, z = min(u1, max(u0, home[0] + r.gauss(0, size * 1.5))), min(z1, max(z0, home[1] + r.gauss(0, size * 1.5 * tall)))
            elif edge:
                e = abs(r.gauss(0, size * .8))
                q = r.random() * (u1 - u0 + z1 - z0) * 2
                if q < 2 * (z1 - z0):
                    u = u0 + e if q < z1 - z0 else u1 - e
                else:
                    z = z0 + e if q < 2 * (z1 - z0) + (u1 - u0) else z1 - e
            if r.random() < foot:
                z = z0 + abs(r.gauss(0, size * 3))
            home = (u, z)
            s = size * r.choice((.35, .5, .5, .8, 1.3)) * r.uniform(.7, 1.3)
            k = r.randint(5, 8)
            a0 = r.uniform(0, 6)
            P = []
            for i in range(k):
                a = a0 + 2 * math.pi * i / k
                rr = s * r.uniform(.45, 1.1)
                P.append((min(u1, max(u0, u + rr * math.cos(a))), y, min(z1, max(z0, z + rr * math.sin(a) * (tall if math.sin(a) < 0 else 1)))))
            P.append((u, y, z))
            self.add(mat, P, [(i, (i + 1) % k, k) for i in range(k)], [(0, -1, 0)] * (k + 1), [(p_[0], p_[2]) for p_ in P], NEUTRAL * r.uniform(.7, 1.15))

    def ball(self, mat, c, r, n=16, tint=1.0, sz=1.0):
        pr = [(r * math.sin(a), -r * sz * math.cos(a)) for a in np.linspace(0, math.pi, n // 2 + 1)]
        self.lathe(mat, pr, c, (0, 0, 1), n, False, tint, smooth=True)

    # -- letters: real cut pieces of the bundled fonts
    def text(self, mat, s, o, right, up, size, depth=0.004, bold=0.0, font='Noto Sans CJK Regular.woff2', sx=1.0, tint=1.0,
             shear=0.0, warp=None, measure=False):
        """centred on o, `right` and `up` its axes, standing `depth` proud of the plane"""
        key = (s, font, round(bold, 4), shear, warp is not None)
        if key not in _TEXT:
            if (font, 0) not in _TEXT and not measure:              # (the em of a bundled font is not the letter's height)
                _TEXT[(font, 0)] = 1.0
                self.text(mat, '国' if 'CJK' in font else '♻' if 'Symbols' in font else '0', (0, 0, 0), (1, 0, 0), (0, 0, 1), 1, font=font, tint=0, measure=True)
            d = bpy.utils.system_resource('DATAFILES') if hasattr(bpy.utils, 'system_resource') else ''
            p = os.path.join(d, 'fonts', font)
            cu = bpy.data.curves.new('t', 'FONT')
            cu.body = s
            cu.font = bpy.data.fonts.load(p, check_existing=True)
            cu.align_x, cu.align_y = 'CENTER', 'CENTER'
            cu.space_line = 1.15 / _TEXT.get((font, 0), 1.0)
            cu.offset, cu.extrude, cu.resolution_u, cu.shear = (0 if measure else bold / _TEXT[(font, 0)]), 0.5, 3, shear
            ob = bpy.data.objects.new('t', cu)
            bpy.context.scene.collection.objects.link(ob)
            dg = bpy.context.evaluated_depsgraph_get()
            me = ob.evaluated_get(dg).to_mesh()
            if warp:                                              # (cloth: the letter cut fine enough to follow the folds)
                bm = bmesh.new(); bm.from_mesh(me)
                bmesh.ops.triangulate(bm, faces=bm.faces)
                for _ in range(5):
                    e = [x for x in bm.edges if (x.verts[0].co.xy - x.verts[1].co.xy).length > .09]
                    if e:
                        bmesh.ops.subdivide_edges(bm, edges=e, cuts=1)
                        bmesh.ops.triangulate(bm, faces=bm.faces)
                bm.normal_update()
                me = bpy.data.meshes.new('t'); bm.to_mesh(me); bm.free()
            co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co)
            co = co.reshape(-1, 3)
            V, N, FF = [], [], []
            for pl in me.polygons:
                FF.append(tuple(range(len(V), len(V) + len(pl.vertices))))
                V += [co[i] for i in pl.vertices]
                N += [tuple(pl.normal)] * len(pl.vertices)
            V = np.array(V)
            c = (V.max(0) + V.min(0)) / 2
            V[:, :2] -= c[:2]
            if measure:
                _TEXT[(font, 0)] = (.92 if 'CJK' in font else .73) / (V[:, 1].max() - V[:, 1].min())
            else:
                V[:, :2] *= _TEXT[(font, 0)]
                _TEXT[key] = (V, np.array(N), FF)
            ob.to_mesh_clear()
            bpy.data.objects.remove(ob); bpy.data.curves.remove(cu)
        if measure:
            return
        V, N, FF = _TEXT[key]
        rr, uu = Vector(right).normalized(), Vector(up).normalized()
        nn = rr.cross(uu)
        R = np.array([rr * size * sx, uu * size, nn * depth])
        RN = np.array([rr, uu, nn])
        P = (V + (0, 0, .5)) @ R + np.array(o, float)
        if warp:
            P = warp(P)
        self.add(mat, P, FF, N @ RN, V[:, :2] * size + .3, self.tone(tint, 0))

    def panel(self, name, mat, P, n=5):
        """a lit or a moving face, an object of its own called `name`, its UVs 0 to 1 over it: P its corners, seen from the front,
        from the bottom left round by the bottom right"""
        old, self.group = self.group, '=' + name
        a, b_, c, d = (np.array(q, float) for q in P)
        t = np.linspace(0, 1, n)
        G = np.array([[(a * (1 - u) + b_ * u) * (1 - v) + (d * (1 - u) + c * u) * v for u in t] for v in t])
        self.grid(mat, G, uv=np.array([[(u, v) for u in t] for v in t]), spread=0)
        self.group = old

    def nib(self, mat, pts, w, ang=45.0, thin=.18, thick=.0016):
        """a word written with a broad pen on the local x-z plane (facing -y): full and fine strokes by the pen's own angle"""
        P = np.array(pts, float)
        d = np.gradient(P, axis=0); d /= np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-9)
        n = np.stack([-d[:, 1], d[:, 0]], 1)
        a = math.radians(ang)
        c = np.abs(n @ np.array([math.cos(a), math.sin(a)]))
        h = w * (thin + (1 - thin) * c ** 1.3)[:, None] / 2
        taper = np.minimum(1, np.minimum(np.arange(len(P)), np.arange(len(P))[::-1]) / 4 + .35)[:, None]
        L, R = P + n * h * taper, P - n * h * taper
        m = len(P)
        v = [(q[0], -thick, q[1]) for q in L] + [(q[0], -thick, q[1]) for q in R]
        f = [(i, m + i, m + i + 1, i + 1) for i in range(m - 1)]
        self.add(mat, v, f, [(0, -1, 0)] * len(v), [(q[0], q[2]) for q in v], NEUTRAL)

    # -- the meshes
    def flush(self, coll, mats, prefix):
        obs = []
        for (group, mat), B in self.b.items():
            v, n = np.concatenate(B['v']), np.concatenate(B['n'])
            uv, c = np.concatenate(B['uv']), np.concatenate(B['c'])
            name = group[1:] if group[0] == '=' else f'{prefix}_{group}_{mat}'
            me = bpy.data.meshes.new(name)
            me.from_pydata(v.tolist(), [], B['f'])
            li = np.empty(len(me.loops), np.int32); me.loops.foreach_get('vertex_index', li)
            ul = me.uv_layers.new(name='UVMap')
            ul.data.foreach_set('uv', uv[li].astype(np.float32).ravel())
            ca = me.color_attributes.new('Col', 'BYTE_COLOR', 'POINT')
            ca.data.foreach_set('color', np.concatenate([c, np.ones((len(c), 1))], 1).astype(np.float32).ravel())
            me.normals_split_custom_set_from_vertices(n.tolist())
            me.materials.append(mats[mat])
            ob = bpy.data.objects.new(name, me)
            ob['uv01'] = int(group[0] == '=')
            coll.objects.link(ob)
            obs.append(ob)
        return obs


# ------------------------------------------------------------------------------------------------ what both parts are built of
def tiled_slope(b, mat, wid, run, pw=0.27, pl=0.255, disc=0.055, seed_tilt=0.012, cap=None):
    """kawara on a slope, in the slope's own frame (x along the eave, y up the slope, z out): each tile its own piece, its
    roll on the right, its lip lying on the one below; the eave's row closed by round ends"""
    PU, PZ = np.array([-.02, .10, .28, .46, .60, .64]), np.array([.020, .004, 0, .006, .020, .028])
    ra_ = np.linspace(math.pi, 0, 11); RU = .78 + .22 * np.cos(ra_); RZ = .010 + .062 * np.sin(ra_)
    nx, ny = max(1, round(wid / pw)), max(1, round(run / pl))
    pw, pl = wid / nx, run / ny
    u = np.array([0, .12, .3, .5, .62, .74, .86, 1.0])
    z = np.array([.016, .001, 0, .004, .034, .062, .052, .016])
    for j in range(ny):
        for i in range(nx):
            t = b.r.uniform(-seed_tilt, seed_tilt)
            y0, y1 = j * pl - .02 + b.r.uniform(-.004, .004), (j + 1) * pl + .035
            lift = .032
            tn = b.r.choice([1, 1, 1, .9, 1.1, .74, 1.26]) * b.r.uniform(.92, 1.08)
            slip = b.r.uniform(-.004, .004)
            mt = 'tilem' if 'tilem' in b.extra and b.r.random() < .05 else mat
            if b.r.random() < .03:                                   # (one that has slid a little)
                y0, y1, slip = y0 - .028, y1 - .028, slip + b.r.uniform(-.008, .008)
            for U, Z, sh in ((PU, PZ, .86), (RU, RZ, 1.10)):
                m = len(U)
                x = (i + U) * pw + slip
                zz = Z * (pw / .27) + .008
                P = np.stack([np.stack([x, np.full(m, y), zz + lift * (1 - k) + t * (U - .5) * pw * 2], 1)
                              for k, y in ((0, y0), (.5, (y0 + y1) / 2), (1, y1))])
                b.grid(mt, P, tint=tn * sh, spread=.02, col=np.array([[1.18] * m, [1.02] * m, [.74] * m]))
                lip = np.stack([P[0] - (0, 0, .036), P[0]])
                b.grid(mat, lip, tint=tn * sh * 1.25, spread=.02)
                b.grid('tileg' if 'tileg' in b.extra else mat, np.stack([P[0] - (0, -.006, .050), P[0] - (0, -.006, .020)]), tint=.25, spread=0)
    if disc:
        for i in range(1, nx + 1):
            x = min(max((i - .22) * pw, disc * .9), wid - disc * .4)
            tn = b.r.uniform(.95, 1.15)
            b.lathe(cap or mat, [(disc, .10), (disc, .004), (disc * .94, 0), (disc * .84, 0), (disc * .80, .005), (disc * .42, .003), (disc * .34, -.004), (disc * .1, -.006)],
                    (x, -.034, .022), (0, 1, 0), 20, tint=tn * 1.15)
            b.cyl(mat, (x, 0, .03), (x, .16, .04), disc * .85, n=14, tint=tn)
            if i < nx:
                b.box(mat, (i * pw + .002, -.026, -.040), ((i + 1) * pw - .002, .02, .032), .006, tint=tn)


def boards(b, mat, u0, u1, z0, z1, pitch, holes=(), th=0.018, lap=0.012, y=0.0, joint=2.2, top=None, tint=1.0, spread=0.12, nails=False):
    """lapped boards on a wall seen from outside (x along it, y into it): cut round the holes (u0, z0, u1, z1), butted here and
    there; top: a function of z giving the wall's ends there (a gable)"""
    n = max(1, round((z1 - z0) / pitch))
    pitch = (z1 - z0) / n
    for k in range(n):
        a, c = z0 + k * pitch, z0 + (k + 1) * pitch
        U0, U1 = (u0, u1) if top is None else top((a + c) / 2)
        if U1 - U0 < .05:
            continue
        seg = [(U0, U1)]
        for h in holes:
            if h[1] < c - pitch * .4 and h[3] > a + pitch * .4:
                seg = [s for (p, q) in seg for s in ((p, min(q, h[0])), (max(p, h[2]), q)) if s[1] - s[0] > .02]
        for p, q in seg:
            cut = [p]
            while q - cut[-1] > joint * 1.25:
                cut.append(cut[-1] + joint * b.r.uniform(.55, 1.0))
            cut.append(q)
            for e, f in zip(cut, cut[1:]):
                ang = math.atan2(lap, pitch)
                R = Matrix.Rotation(-ang + b.r.uniform(-.004, .004), 3, 'X') @ Matrix.Rotation(b.r.uniform(-.0012, .0012) * (5 if b.r.random() < .05 else 1), 3, 'Y')
                o = ((e + f) / 2, y - th / 2 - lap * .3 - (b.r.uniform(0, .004) if b.r.random() < .2 else 0), (a + c) / 2 - .004)
                tt = tint * b.r.uniform(1 - spread, 1 + spread) * (b.r.choice((.62, .74, 1.2, 1.3)) if b.r.random() < .15 else 1)
                b.obox(mat, o, (f - e - .003, th, pitch + .012), R, .004, tt, grain=0, spread=0, wear=1.3)
                L, h = f - e - .003, pitch + .012
                if L > .3 and nails:
                    b.push(o); b.M = b.M @ R.to_4x4()
                    for q_ in (-L / 2 + .03, L / 2 - .03):
                        b.chips('dirt', q_ - .004, q_ + .004, h * .18, h * .24, -th / 2 - .0013, 1, .008, False, 3.0)
                    if b.r.random() < .22:
                        b.chips('bare', -L / 2 + .01, L / 2 - .01, -h / 2 + .003, h / 2 - .01, -th / 2 - .0012, b.r.randint(1, 5), .011, True, 1.0, .8)
                    b.pop()
                b.skin(mat, -L / 2 + .004, L / 2 - .004, -h / 2 + .004, h / 2 - .004, -th / 2 - .0006, .11, R, o, tt, rows=((0, 1.28), (.10, 1.06), (.66, .98), (.84, .62), (1, .22)))


def vboards(b, mat, u0, u1, z0, z1, pitch, y=0.0, th=0.016, tint=1.0, spread=0.12, batten=None, gap=.004):
    n = max(1, round((u1 - u0) / pitch))
    p = (u1 - u0) / n
    for i in range(n):
        d = b.r.uniform(0, .003)
        b.box(mat, (u0 + i * p + gap / 2, y - th - d, z0), (u0 + (i + 1) * p - gap / 2, y - d, z1), .004, tint, grain=2, spread=spread)
        if batten and i:
            b.box(batten, (u0 + i * p - .014, y - th - .016, z0), (u0 + i * p + .014, y - th + .002, z1), .004, tint, grain=2)


# ------------------------------------------------------------------------------------------------ the materials
class N:
    """a few words for shader nodes"""
    def __init__(self, mat):
        mat.use_nodes = True
        self.t = mat.node_tree
        self.t.nodes.clear()

    def new(self, kind, **inp):
        nd = self.t.nodes.new('ShaderNode' + kind)
        for k, v in inp.items():
            k = {'A_': 'A', 'B_': 'B'}.get(k, k)
            self.put(nd.inputs[k.replace('_', ' ')] if k.replace('_', ' ') in nd.inputs else nd.inputs[k], v)
        return nd

    def put(self, s, v):
        if hasattr(v, 'is_output'):
            self.t.links.new(v, s)
        else:
            s.default_value = v

    def math(self, op, a, b=0.5, c=0.0, clamp=False):
        nd = self.t.nodes.new('ShaderNodeMath')
        nd.operation, nd.use_clamp = op, clamp
        self.put(nd.inputs[0], a); self.put(nd.inputs[1], b)
        if op in ('MULTIPLY_ADD', 'SMOOTH_MIN'):
            self.put(nd.inputs[2], c)
        return nd.outputs[0]

    def mix(self, a, b, f, mode='MIX'):
        nd = self.t.nodes.new('ShaderNodeMix')
        nd.data_type, nd.blend_type, nd.clamp_factor = 'RGBA', mode, True
        s = [i for i in nd.inputs if i.enabled]
        self.put(s[0], f); self.put(s[1], a); self.put(s[2], b)
        return [o for o in nd.outputs if o.enabled][0]

    def rng(self, v, a, b, c=0.0, d=1.0):
        nd = self.t.nodes.new('ShaderNodeMapRange')
        for s, x in zip(nd.inputs, (v, a, b, c, d)):
            self.put(s, x)
        return nd.outputs[0]


def shine(c, k):
    """(radiance, strength): up to 1.2 the colour is what the screen must show; above, a lamp, k times its colour"""
    if k > 1.2:
        return rgb(c), k
    return (*kit.display_to_scene([min(1.0, v / 255 * k ** .45) for v in c]), 1.0), 1.0


def material(name, base, dark=None, su=8.0, sv=8.0, contrast=0.5, blotch=0.35, fine=0.0, rough=(0.55, 0.85), bump=0.3,
             metal=0.0, spec=.5, lines=0.0, stain=None, stain_at=0.62, emit=None, emit_k=0.0, grad=None, weave=0.0, trans=None, alpha=None, sheen=0.0, through=0.0, coat=0.0,
             gain=1.0):
    """su, sv: the grain's scale across and along the piece (per metre); stain: a second colour in patches (rust, moss, worn
    paint); grad: (edge colour, centre) over a 0..1 pane, for lit paper; emit: its light's colour"""
    m = bpy.data.materials.new(name)
    n = N(m)
    uv = n.new('UVMap').outputs[0]
    dark = dark or tuple(v * 0.45 for v in base)

    def noise(sx, sy, det=4.0, rg=0.6, off=0.0):
        mp = n.new('Mapping', Vector=uv, Scale=(sx, sy, 1), Location=(off, off * 1.7, 0))
        return n.new('TexNoise', Vector=mp.outputs[0], Scale=1.0, Detail=det, Roughness=rg).outputs[0]
    g1 = noise(su, sv, 5, 0.62)
    g2 = noise(1.7, 1.3, 3, 0.55, 3.1)
    g3 = noise(su * 5 + 20, sv * 5 + 4, 2, 0.5, 7.7)
    fac = n.rng(g1, 0.5 - 0.28 / max(contrast, .05) * 0.5, 0.5 + 0.28 / max(contrast, .05) * 0.5)
    fac = n.math('ADD', n.math('MULTIPLY', n.math('SUBTRACT', g1, 0.5), 2.2 * contrast), 0.62, clamp=True)
    k = 1.0 / NEUTRAL * gain
    col = n.mix(rgb(dark, k), rgb(base, k), fac)
    col = n.mix(col, n.mix(col, rgb(dark, k), 0.85), n.rng(g2, 0.62, 0.38, 0.0, blotch))
    col = n.mix(col, n.mix(col, (1, 1, 1, 1), 0.10), n.rng(g3, 0.55, 0.75, 0.0, 0.25 + fine))
    height = n.math('ADD', g1, n.math('MULTIPLY', g3, 0.35))
    if lines:                                                     # (the year rings cut by the saw: fine dark lines, bent, some open)
        mp = n.new('Mapping', Vector=uv, Scale=(1, .22, 1))
        bend = noise(3.5, 1.1, 2, .5, 5.5)
        x_ = n.new('SeparateXYZ', Vector=mp.outputs[0]).outputs[0]
        ph = n.math('ADD', n.math('MULTIPLY', x_, 310.0), n.math('MULTIPLY', bend, 17.0))
        ring = n.math('POWER', n.math('ADD', n.math('MULTIPLY', n.math('SINE', ph), .5), .5), 5.0)
        crack = n.rng(noise(150, .9, 2, .5, 9.9), .63, .70)
        ln = n.math('ADD', n.math('MULTIPLY', ring, n.rng(g2, .3, .7, .35, 1.0)), n.math('MULTIPLY', crack, 1.1), clamp=True)
        ln = n.math('MULTIPLY', ln, n.rng(noise(1.1, .55, 2, .5, 14.0), .36, .62, .15, 1.15))      # (here plain, there figured)
        col = n.mix(col, n.mix(col, rgb(tuple(v * .55 for v in dark), k), .85), n.math('MULTIPLY', ln, lines))
        height = n.math('SUBTRACT', height, n.math('MULTIPLY', ln, .9))
    if weave:
        mp = n.new('Mapping', Vector=uv, Scale=(weave, weave, 1))
        ck = n.new('TexWave', Vector=mp.outputs[0], Scale=1.0)
        ck.bands_direction = 'X'
        c2 = n.new('TexWave', Vector=mp.outputs[0], Scale=0.12)
        c2.bands_direction = 'Y'
        w = n.math('ADD', n.math('MULTIPLY', ck.outputs[1], .7), n.math('MULTIPLY', c2.outputs[1], .3))
        col = n.mix(n.mix(col, rgb(dark, k), 0.6), col, w)
        height = n.math('ADD', height, w)
    ro = n.rng(n.math('ADD', n.math('MULTIPLY', g1, .5), n.math('MULTIPLY', g2, .5)), 0.35, 0.65, rough[1], rough[0])
    if stain:
        s = noise(5, 3.5, 6, 0.72, 11.3)
        sf = n.rng(s, stain_at, stain_at + 0.06)
        col = n.mix(col, rgb(stain, k), n.math('MULTIPLY', sf, 0.85))
        ro = n.mix(ro, (0.9,) * 4, sf)
    vc = n.new('Attribute')
    vc.attribute_name = 'Col'
    col = n.mix(col, vc.outputs[0], 1.0, 'MULTIPLY')
    bp = n.new('Bump', Strength=bump, Distance=0.004, Height=height)
    p = n.new('BsdfPrincipled', Base_Color=col, Roughness=ro, Metallic=metal, Normal=bp.outputs[0])
    p.inputs['Specular IOR Level'].default_value = spec
    if coat:
        n.put(p.inputs['Coat Weight'], coat); n.put(p.inputs['Coat Roughness'], 0.12)
    if emit_k:
        e, emit_k = shine(emit, emit_k)
        if grad:
            sp = n.new('SeparateXYZ', Vector=uv)
            u2, v2 = n.math('SUBTRACT', sp.outputs[0], grad[1]), n.math('SUBTRACT', sp.outputs[1], grad[2])
            d = n.math('SQRT', n.math('ADD', n.math('MULTIPLY', u2, u2), n.math('MULTIPLY', n.math('MULTIPLY', v2, v2), .8)))
            wob = n.math('MULTIPLY', n.math('SUBTRACT', noise(3, 10, 5, .6, 2.0), .5), .45)
            g0, g1, gw = grad[3] if len(grad) > 3 else (-.05, .95, 1.0)      # (where it starts to fall, where it ends, its unevenness)
            e = n.mix(e, shine(grad[0], 1.0)[0], n.math('POWER', n.rng(n.math('ADD', d, n.math('MULTIPLY', wob, gw)), g0, g1), 1.25))
            fib = noise(30, 150, 2, .5, 1.0)
            e = n.mix(e, n.mix(e, (0, 0, 0, 1), .10), n.rng(fib, .55, .4))
            if len(grad) > 4:                                             # (old stains, in the foot of the pane and its outer edge)
                sv_ = noise(22, 100, 4, .6, 21.0)
                low = n.math('ADD', n.rng(sp.outputs[1], .30, .0, .0, .50), n.rng(n.math('ABSOLUTE', u2), .70, 1.0, .0, .16))
                e = n.mix(e, shine(grad[4], 1.0)[0], n.rng(n.math('ADD', sv_, low), .62, 1.10, 0, .62))
        # (real paper or cloth, `through`: no glow of its own, only what the room's lamps send through it, with the shadows of what
        # stands behind; the glb, where light does not pass through a sheet, is given the glow it has then)
        n.put(p.inputs['Emission Color'], e); n.put(p.inputs['Emission Strength'], 0.0 if through else emit_k)
    if trans:
        n.put(p.inputs['Transmission Weight'], trans); n.put(p.inputs['IOR'], 1.02 if trans == 1 else 1.45)
    if sheen:
        # (a pane's own glint: a thin veil of light, nothing else)
        tr = n.new('BsdfTransparent').outputs[0]
        em = n.new('Emission', Color=(.75, .85, 1, 1), Strength=.9).outputs[0]
        mx = n.new('MixShader'); n.put(mx.inputs[0], sheen); n.put(mx.inputs[1], tr); n.put(mx.inputs[2], em)
        out = n.new('OutputMaterial', Surface=mx.outputs[0])
        m['glass'] = sheen
    elif alpha is not None:
        # (thin glass: see-through straight on, a reflection at a glancing look; light passes as if it were not there)
        lw = n.math('ADD', n.math('MULTIPLY', n.math('POWER', n.new('LayerWeight', Blend=.5).outputs[1], 5.0), .55), .06)
        tr = n.new('BsdfTransparent', Color=(.93, .96, .97, 1)).outputs[0]
        gl = n.new('BsdfAnisotropic', Color=(1, 1, 1, 1), Roughness=0.03).outputs[0]
        mx = n.new('MixShader'); n.put(mx.inputs[0], lw); n.put(mx.inputs[1], tr if alpha < .5 else n.new('BsdfTransparent', Color=(.30, .31, .35, 1)).outputs[0]); n.put(mx.inputs[2], gl)
        lp = n.new('LightPath')
        m2 = n.new('MixShader'); n.put(m2.inputs[0], lp.outputs['Is Shadow Ray']); n.put(m2.inputs[1], mx.outputs[0]); n.put(m2.inputs[2], tr)
        out = n.new('OutputMaterial', Surface=m2.outputs[0])
        m['glass'] = alpha
    elif through:
        # (the sheet itself: its fibre and folds, and on old paper the browned edges and foot)
        tl = n.new('BsdfTranslucent', Color=n.mix(col, e, .6) if emit_k and grad else col, Normal=bp.outputs[0]).outputs[0]
        mx = n.new('MixShader'); n.put(mx.inputs[0], through); n.put(mx.inputs[1], p.outputs[0]); n.put(mx.inputs[2], tl)
        out = n.new('OutputMaterial', Surface=mx.outputs[0])
    else:
        out = n.new('OutputMaterial', Surface=p.outputs[0])
    m['emit_k'] = emit_k
    m['pane'] = 1 if grad else 0
    m['metal'] = metal
    return m


# ------------------------------------------------------------------------------------------------ the glb
def export_glb(objs, path, size=512):
    """the materials baked on a plain plane (colour, roughness, relief), the pieces with their UVs on it, written as a glb"""
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    old = sc.cycles.samples
    sc.cycles.samples = 4
    sc.render.bake.margin = 0
    me = bpy.data.meshes.new('bake')
    me.from_pydata([(0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 1, 0)], [], [(0, 1, 2, 3)])
    q = ((0, 0), (1, 0), (1, 1), (0, 1))
    u0 = me.uv_layers.new(name='UVMap'); u1 = me.uv_layers.new(name='bake')
    ca = me.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT')
    for i in range(4):
        u1.data[i].uv = q[i]; ca.data[i].color = (1, 1, 1, 1)
    pl = bpy.data.objects.new('bake', me)
    sc.collection.objects.link(pl)
    u1.active = True
    u0.active_render = True
    for o in bpy.context.selected_objects:
        o.select_set(False)
    pl.select_set(True); bpy.context.view_layer.objects.active = pl
    mats = {o.data.materials[0].name: o.data.materials[0] for o in objs}
    area = {}
    for o in objs:
        k_ = o.data.materials[0].name
        area[k_] = area.get(k_, 0) + sum(f.area for f in o.data.polygons)
    out = {}
    big = size
    for name, m in mats.items():
        size = big if area[name] > 4 or m['pane'] else big // 2 if area[name] > .5 else big // 4      # (small things, small pictures)
        t = m.node_tree
        pr = next(x for x in t.nodes if x.type == 'BSDF_PRINCIPLED')
        k = 1.0 if m['pane'] else 2.0
        for i in range(4):
            u0.data[i].uv = (q[i][0] * k, q[i][1] * k)
        me.materials.clear(); me.materials.append(m)
        im = {}
        o = next(x for x in t.nodes if x.type == 'OUTPUT_MATERIAL')
        keep = o.inputs[0].links[0].from_socket
        em = t.nodes.new('ShaderNodeEmission')

        def shot(kind, src=None):
            I = bpy.data.images.new(f'{name}_{kind}', size, size)
            if kind in ('rough', 'normal'):
                I.colorspace_settings.name = 'Non-Color'
            nd = t.nodes.new('ShaderNodeTexImage'); nd.image = I
            t.nodes.active = nd
            if src is not None:
                t.links.new(src, em.inputs[0]); t.links.new(em.outputs[0], o.inputs[0])
                bpy.ops.object.bake(type='EMIT')
            else:
                t.links.new(pr.outputs[0], o.inputs[0])
                bpy.ops.object.bake(type=kind.upper())
            t.nodes.remove(nd)
            return I
        im['color'] = shot('color', pr.inputs['Base Color'].links[0].from_socket)
        if 'glass' not in m:
            im['normal'] = shot('normal')
            im['rough'] = shot('rough', pr.inputs['Roughness'].links[0].from_socket)
        if m['pane'] and pr.inputs['Emission Color'].links:
            im['emit'] = shot('emit', pr.inputs['Emission Color'].links[0].from_socket)
        t.links.new(keep, o.inputs[0]); t.nodes.remove(em)
        g = bpy.data.materials.new(name + '_glb')
        n = N(g)
        uv = n.new('UVMap').outputs[0]

        def tex(I):
            nd = n.new('TexImage', Vector=uv); nd.image = I; nd.extension = 'REPEAT' if m['pane'] else 'MIRROR'
            return nd.outputs[0]
        vc = n.new('VertexColor'); vc.layer_name = 'Col'
        p = n.new('BsdfPrincipled', Metallic=m['metal'], Roughness=0.05)
        n.put(p.inputs['Base Color'], n.mix(tex(im['color']), vc.outputs[0], 1.0, 'MULTIPLY'))
        if 'normal' in im:
            nm = n.new('NormalMap', Color=tex(im['normal'])); n.put(p.inputs['Normal'], nm.outputs[0])
            sp = n.new('SeparateColor', Color=tex(im['rough'])); n.put(p.inputs['Roughness'], sp.outputs[1])
        if m['emit_k']:
            n.put(p.inputs['Emission Strength'], m['emit_k'])
            n.put(p.inputs['Emission Color'], tex(im['emit']) if 'emit' in im else tuple(pr.inputs['Emission Color'].default_value))
        if 'glass' in m:
            n.put(p.inputs['Alpha'], m['glass']); g.surface_render_method = 'BLENDED'
        n.new('OutputMaterial', Surface=p.outputs[0])
        g.use_backface_culling = True
        out[name] = (g, k)
    bpy.data.objects.remove(pl)
    for o in bpy.context.selected_objects:
        o.select_set(False)
    new = []
    for o in objs:
        g, k = out[o.data.materials[0].name]
        k = 1.0 if o.get('uv01') else k
        d = o.data.copy(); d.name = o.data.name + '_glb'
        a = np.empty(len(d.loops) * 2, np.float32); d.uv_layers[0].data.foreach_get('uv', a)
        d.uv_layers[0].data.foreach_set('uv', a / k)
        d.materials.clear(); d.materials.append(g)
        keep_, o.name = o.name, o.name + '.src'
        x = bpy.data.objects.new(keep_, d); d.name = keep_
        sc.collection.objects.link(x); x.select_set(True); new.append(x)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', use_selection=True, export_yup=True, export_image_format='JPEG',
                              export_image_quality=80, export_vertex_color='MATERIAL', export_cameras=False, export_lights=False,
                              export_animations=False)
    for x, o in zip(new, objs):
        n_ = x.name
        bpy.data.objects.remove(x); o.name = n_
    sc.cycles.samples = old
    print('glb', path, os.path.getsize(path) // 1024, 'KB')


# ------------------------------------------------------------------------------------------------ the camera, the dusk, the proofs
painting_camera = kit.painting_camera


def look_camera(eye, at, lens=35.0, name='look'):
    cd = bpy.data.cameras.new(name)
    cd.lens, cd.clip_start = lens, 0.05
    c = bpy.data.objects.new(name, cd)
    c.location = eye
    c.rotation_euler = (Vector(at) - Vector(eye)).to_track_quat('-Z', 'Y').to_euler()
    bpy.context.scene.collection.objects.link(c)
    return c


def light(coll, kind, loc, power, colour, size=0.2, at=None, size_y=None, name='lamp', spread=None):
    d = bpy.data.lights.new(name, kind)
    d.energy, d.color = power, rgb(colour)[:3]
    if kind == 'AREA':
        d.size = size
        if size_y:
            d.shape, d.size_y = 'RECTANGLE', size_y
        if spread:
            d.spread = spread
    elif kind == 'SUN':
        d.angle = size
    else:
        d.shadow_soft_size = size
    o = bpy.data.objects.new(name, d)
    o.location = loc
    o.visible_glossy = kind == 'SUN'                              # (a lamp's own shape is not seen in the glass)
    if at is not None:
        o.rotation_euler = (Vector(at) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    coll.objects.link(o)
    return o


def setup(res, samples):
    sc = bpy.context.scene
    kit.quality(samples < 40, samples)
    sc.cycles.adaptive_threshold = 0.04
    sc.cycles.max_bounces, sc.cycles.diffuse_bounces, sc.cycles.glossy_bounces, sc.cycles.transparent_max_bounces = 5, 3, 2, 10
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = res[0], res[1], 100
    sc.render.image_settings.file_format = 'PNG'


def shoot(cam, path, res=(1200, 900), samples=48, crop=None, up=1, exposure=0.0):
    """crop: (x0, y0, x1, y1) of the poster, rendered `up` times its size"""
    sc = bpy.context.scene
    setup(res if crop is None else (W, H), samples)
    sc.view_settings.exposure = exposure
    r = sc.render
    r.use_border = r.use_crop_to_border = crop is not None
    if crop:
        r.resolution_percentage = 100 * up
        r.border_min_x, r.border_max_x = crop[0] / W, crop[2] / W
        r.border_min_y, r.border_max_y = 1 - crop[3] / H, 1 - crop[1] / H
    sc.camera = cam
    r.filepath = path
    bpy.ops.render.render(write_still=True)


def pixels(path):
    im = bpy.data.images.load(path, check_existing=False)
    im.colorspace_settings.name = 'Non-Color'
    a = np.empty(im.size[0] * im.size[1] * 4, np.float32); im.pixels.foreach_get(a)
    a = a.reshape(im.size[1], im.size[0], 4)[::-1].copy()
    bpy.data.images.remove(im)
    return a


def save_png(a, path):
    im = bpy.data.images.new('x', a.shape[1], a.shape[0], alpha=False)
    im.colorspace_settings.name = 'Non-Color'
    im.pixels.foreach_set(a[::-1].astype(np.float32).ravel())
    im.filepath_raw, im.file_format = path, 'PNG'
    im.save(); bpy.data.images.remove(im)


def compare(render, crop, path):
    """the render's crop beside the poster's"""
    a = pixels(render)
    p = pixels(os.path.join(ROOT, 'assets', 'poster_settled.webp'))[crop[1]:crop[3], crop[0]:crop[2]]
    k = max(1, round(a.shape[0] / p.shape[0]))
    p = p.repeat(k, 0).repeat(k, 1)
    h = min(a.shape[0], p.shape[0])
    gap = np.ones((h, 16, 4), np.float32) * .5
    save_png(np.concatenate([a[:h], gap, p[:h]], 1), path)


def orbit(out, centre, radius, height, a0, turn=300.0, n=150, fps=15, samples=16, lens=32.0, part=None, exposure=0.0, tmp=None,
          ell=(1.0, 1.0)):
    """n frames round the thing; part (i, k): only every k-th frame, for several processes; the last call joins them"""
    sc = bpy.context.scene
    os.makedirs(tmp, exist_ok=True)
    setup((960, 540), samples)
    sc.view_settings.exposure = exposure
    cam = look_camera((0, 0, 0), (0, 1, 0), lens, 'orbit')
    sc.camera = cam
    i, k = part or (0, 1)
    for f in range(i, n, k):
        fn = os.path.join(tmp, f'{f:04d}.png')
        if os.path.exists(fn):
            continue
        a = math.radians(a0 + turn * f / (n - 1))
        e = Vector((centre[0] + radius * ell[0] * math.cos(a), centre[1] + radius * ell[1] * math.sin(a), height))
        cam.location = e
        cam.rotation_euler = (Vector(centre) - e).to_track_quat('-Z', 'Y').to_euler()
        sc.render.filepath = fn
        bpy.ops.render.render(write_still=True)


def join_orbit(tmp, out, fps=15):
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', str(fps), '-i', os.path.join(tmp, '%04d.png'), '-c:v',
                    'libx264', '-pix_fmt', 'yuv420p', '-crf', '22', '-preset', 'slow', '-movflags', '+faststart', out], check=True)


def leaves(b, mat, c, r, n, size=.09):
    """a crown's clump of leaves (only for the proofs' surroundings)"""
    g = np.random.default_rng(int(abs(c[0] * 97 + c[2] * 31) * 100) % 9999)
    d = g.normal(size=(n, 3)); d /= np.linalg.norm(d, axis=1, keepdims=True)
    p = np.array(c) + d * np.array(r) * g.uniform(.45, 1.05, (n, 1))
    u = np.cross(d, g.normal(size=(n, 3))); u /= np.linalg.norm(u, axis=1, keepdims=True)
    w = np.cross(d, u)
    s = size * g.uniform(.6, 1.3, (n, 1))
    V = np.stack([p - u * s, p + w * s * .5 + d * s * .3, p + u * s, p - w * s * .5 + d * s * .3], 1).reshape(-1, 3)
    b.add(mat, V, [(4 * i + 3, 4 * i + 2, 4 * i + 1, 4 * i) for i in range(n)], np.repeat(d, 4, 0), np.repeat(g.uniform(0, 3, (n, 2)), 4, 0),
          np.repeat(np.clip(.75 * g.uniform(.6, 1.2, n) * (.75 + .35 * d[:, 2]), 0, 1), 4))


def fresh():
    kit.new_scene()
    _TEXT.clear()


def args():
    return sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []


def planks(b, mat, x0, x1, y0, y1, w=.30, z=.15):
    """a walk of long boards running with the street"""
    n = round((x1 - x0) / w)
    w = (x1 - x0) / n
    for i in range(n):
        y = y0
        while y < y1:
            e = min(y1, y + b.r.uniform(1.4, 2.8))
            b.box(mat, (x0 + i * w + .003, y + .002, z - .08), (x0 + (i + 1) * w - .003, e - .002, z - b.r.uniform(0, .002)), .005, grain=1, spread=.14)
            y = e


def measure(render, crop, boxes):
    """the mean colours of a few surfaces, the render's and the painting's"""
    a, p = pixels(render), pixels(os.path.join(ROOT, 'assets', 'poster_settled.webp'))
    up = a.shape[0] / (crop[3] - crop[1])
    for name, (x0, y0, x1, y1) in boxes.items():
        r = a[int((y0 - crop[1]) * up):int((y1 - crop[1]) * up), int((x0 - crop[0]) * up):int((x1 - crop[0]) * up), :3].mean((0, 1)) * 255
        q = p[y0:y1, x0:x1, :3].mean((0, 1)) * 255
        print('opening', name, r.round().tolist(), 'painted', q.round().tolist(), 'light', round(float(r.sum() / q.sum()), 2))


def openings(render, crop, boxes, path, k=4):
    """each opening of the painting, k times: the render's crop, then the poster's, one pair under the other"""
    a = pixels(render)
    up = a.shape[0] / (crop[3] - crop[1])
    p = pixels(os.path.join(ROOT, 'assets', 'poster_settled.webp'))
    rows = []
    for x0, y0, x1, y1 in boxes:
        h, w = (y1 - y0) * k, (x1 - x0) * k
        ii = ((np.arange(h) + .5) / k + y0 - crop[1]) * up
        jj = ((np.arange(w) + .5) / k + x0 - crop[0]) * up
        r = a[np.clip(ii.astype(int), 0, a.shape[0] - 1)][:, np.clip(jj.astype(int), 0, a.shape[1] - 1)]
        q = p[y0:y1, x0:x1].repeat(k, 0).repeat(k, 1)
        rows.append(np.concatenate([r, np.ones((h, 12, 4), np.float32), q], 1))
        print('opening', (x0, y0, x1, y1), 'render', (r[..., :3].mean((0, 1)) * 255).round().tolist(), 'poster', (q[..., :3].mean((0, 1)) * 255).round().tolist())
    w = max(r.shape[1] for r in rows)
    out = []
    for r in rows:
        out += [np.pad(r, ((0, 0), (0, w - r.shape[1]), (0, 0)), constant_values=.15), np.ones((12, w, 4), np.float32)]
    save_png(np.concatenate(out[:-1], 0), path)


def views(path, shots, size=(640, 480), samples=20, exposure=0.0):
    """eight small views on one sheet, two rows; shots: (eye, target, lens)"""
    t = []
    for i, (e, a, l) in enumerate(shots):
        q = path + f'.{i}.png'
        shoot(look_camera(e, a, l), q, size, samples, exposure=exposure)
        t.append(pixels(q)); os.remove(q)
    save_png(np.concatenate([np.concatenate(t[:4], 1), np.concatenate(t[4:], 1)], 0), path)


def strip(paths, out):
    """several stills side by side as one"""
    t = [pixels(q) for q in paths]
    h = min(a.shape[0] for a in t)
    save_png(np.concatenate([a[:h] for a in t], 1), out)
    for q in paths:
        if q != out:
            os.remove(q)


def plate_with_holes(b, mat, x0, x1, z0, z1, y, holes, n=28, tint=1.0):
    """a plate facing -y with round holes (cx, cz, r), each open right through: every hole has its own column of the plate"""
    hs = sorted(holes)
    xs = [x0] + [(p[0] + q[0]) / 2 for p, q in zip(hs, hs[1:])] + [x1]
    for (cx, cz, r), a, c in zip(hs, xs, xs[1:]):
        V = []
        for i in range(n):
            t = 2 * math.pi * i / n
            d = (math.cos(t), math.sin(t))
            k = min(((c - cx) if d[0] > 0 else (a - cx)) / d[0] if abs(d[0]) > 1e-6 else 9, ((z1 - cz) if d[1] > 0 else (z0 - cz)) / d[1] if abs(d[1]) > 1e-6 else 9)
            V += [(cx + r * d[0], y, cz + r * d[1]), (cx + k * d[0], y, cz + k * d[1])]
        f = [(2 * i, 2 * i + 1, 2 * ((i + 1) % n) + 1, 2 * ((i + 1) % n)) for i in range(n)]
        b.add(mat, V, f, [(0, -1, 0)] * len(V), [(v[0], v[2]) for v in V], NEUTRAL * tint)
        for sx, sz in ((a, z0), (a, z1), (c, z0), (c, z1)):                       # (the corners the fan cuts)
            t = math.atan2(sz - cz, sx - cx) % (2 * math.pi)
            i = int(t / (2 * math.pi) * n) % n
            tri = [V[2 * i + 1], (sx, y, sz), V[2 * ((i + 1) % n) + 1]]
            b.add(mat, tri, [(0, 1, 2)] if np.cross(np.subtract(tri[1], tri[0]), np.subtract(tri[2], tri[0]))[1] < 0 else [(2, 1, 0)], [(0, -1, 0)] * 3, [(v[0], v[2]) for v in tri], NEUTRAL * tint)
