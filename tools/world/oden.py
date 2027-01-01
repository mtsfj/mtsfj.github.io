#!/usr/bin/env python3
"""The oden bar on the street's left (poster columns 350 to 505) and the alcove before it, a complete building in 3D.

    blender -b --factory-startup -P tools/world/oden.py                      builds it, writes assets/world_parts/oden.glb
    blender -b --factory-startup -P tools/world/oden.py -- --render DIR      also the proofs (front, compare, close, back,
                                                                             interior, angles)
    ... -- --render DIR --only front,close --fast                            some of the views, quicker
    ... -- --render DIR --orbit                                              the orbit's frames and its film (ffmpeg)

The camera is tools/zombie_sol.py's B: principal point (700, 615) of 1456 x 816, f = 959.5 px, the eye 1.41 m over the
road, the pavements 0.15 m up. Blender: x = right, y = depth, z = up; the exporter turns it to y up, the eye along -Z.

Where things are: every painted piece is a pixel (column, row) laid back on its plane (on_X: a plane along the street).
The front is the plane X = -5.07 from 16.1 to 24.5 m; its foot line in the painting is the top of a brick plinth
(0.33 m), which is why the floor is one step above the pavement. The unseen sides, the roof's back and the rooms are made up:
a small wooden shop with a counter, a kitchen behind it, a loft under the roof.

How it is made: every plank, tile, batten, bottle is its own chamfered piece (its edges carry their own lighter tint: the
wear), its UV in metres along its grain. The materials are procedural nodes on that UV; for the glb they are baked once to
small tiling images, the tints stay as vertex colours. Nothing is downloaded, nothing is taken from the painting but
colours and places. Needs Blender 5.3 only.
"""
import math
import os
import random
import subprocess
import sys

import numpy as np

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.dont_write_bytecode = True
import kit                                                      # the street's shared kit: its camera, evening, view and render settings
ROOT = os.path.dirname(os.path.dirname(HERE))
OUT = os.path.join(ROOT, 'assets', 'world_parts', 'oden.glb')
POSTER = os.path.join(ROOT, 'assets', 'poster_settled.webp')

W, H, F, CX, CY, EYE, TR = 1456, 816, 959.5, 700.0, 615.0, 1.41, 0.15

# ---------------------------------------------------------------- the measured places (metres)
XF = -5.07                      # the front's plane
Y0, Y1 = 16.10, 24.50           # its near and far corners (columns 398 and 501.5)
XB = -10.47                     # the back wall
PL = 0.33                       # the plinth's top, the floor
XE, ZE = -4.88, 3.43            # the eave's edge and the tiles' top there
XR, ZR = -7.77, 6.45            # the ridge
YA, YZ = 15.78, 24.68           # the roof's ends
SL = math.hypot(XR - XE, ZR - ZE)
CT, ST = (XE - XR) / SL, (ZR - ZE) / SL
WTOP = 3.12                     # the walls' top under the eaves

R = random.Random(7)


def on_X(x, y, X=XF):
    """the pixel (x, y) on the plane X: (depth, height)"""
    D = F * X / (x - CX)
    return D, EYE + (CY - y) * D / F


# ================================================================ geometry: one bucket of arrays per (object, material)
def hexc(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return tuple(v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in c)


BK = {}
GROUP = ['oden_misc']


def group(name):
    GROUP[0] = name


def put(mat, V, N, UV, C, T):
    """vertices (world), normals, uv (metres), tint (n x 3), faces (lists of indices)"""
    b = BK.setdefault(GROUP[0], {}).setdefault(mat, dict(V=[], N=[], UV=[], C=[], T=[], n=0))
    V = np.asarray(V, float).reshape(-1, 3)
    assert np.isfinite(V).all(), (GROUP[0], mat)                # (one NaN on a glowing mesh puts out every lamp)
    n = len(V)
    b['V'].append(V)
    b['N'].append(np.asarray(N, float).reshape(-1, 3))
    b['UV'].append(np.asarray(UV, float).reshape(-1, 2))
    C = np.asarray(C, float)
    C = np.broadcast_to(C, (n, 3)) if C.ndim < 2 else C
    if mat == 'lit':                                            # (lit from over the eye's shoulder and the room: form, and a gleam on what is round)
        q = b['N'][-1]
        q = q / (np.linalg.norm(q, axis=1)[:, None] + 1e-9)
        C = C * (.34 + .98 * np.clip(q @ (.50, -.70, .51), 0, 1) + .22 * np.clip(q @ (.9, .3, .3), 0, 1))[:, None]
        C = C + np.array([1.5, 1.05, .62]) * (np.clip(q @ (.30, -.80, .52), 0, 1) ** 60)[:, None]
    b['C'].append(C)
    T = np.asarray(T, int).reshape(-1, 3)
    b['T'].append(T + b['n'])
    b['n'] += n


class Fr:
    """a frame: origin o, u right, v up, n toward the viewer (right-handed)"""

    def __init__(s, o, u, v):
        s.o, s.u, s.v = (np.array(a, float) for a in (o, u, v))
        s.u /= np.linalg.norm(s.u)
        s.v /= np.linalg.norm(s.v)
        s.n = np.cross(s.u, s.v)
        s.M = np.stack([s.u, s.v, s.n])

    def w(s, P):
        return s.o + np.asarray(P, float) @ s.M

    def d(s, P):
        return np.asarray(P, float) @ s.M

    def at(s, a, b, c, yaw=0.0, tilt=0.0, roll=0.0):
        """the same frame moved to (a, b, c), turned by yaw about v, tilt about u, roll about n (degrees)"""
        cy, sy = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
        u, v, n = s.u * cy - s.n * sy, s.v, s.n * cy + s.u * sy
        ct, st = math.cos(math.radians(tilt)), math.sin(math.radians(tilt))
        v, n = v * ct + n * st, n * ct - v * st
        cr, sr = math.cos(math.radians(roll)), math.sin(math.radians(roll))
        u, v = u * cr + v * sr, v * cr - u * sr
        return Fr(s.w((a, b, c)), u, v)


FRONT = Fr((XF, 0, 0), (0, 1, 0), (0, 0, 1))        # u = depth, v = height, n = toward the street
NEAR = Fr((0, Y0, 0), (1, 0, 0), (0, 0, 1))         # u = X, seen from our side
FAR = Fr((0, Y1, 0), (-1, 0, 0), (0, 0, 1))         # u = -X, seen from the cross street
BACK = Fr((XB, 0, 0), (0, -1, 0), (0, 0, 1))        # u = -depth, seen from the yard behind
FLOOR = Fr((0, 0, 0), (0, 1, 0), (0, 0, 1))         # u = depth, n = X: a prop's frame facing the street


def _boxtopo():
    P, ax, ed = [], [], {}
    for i in range(3):
        for s in (-1, 1):
            j, k = (i + 1) % 3, (i + 2) % 3
            for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                sg = [0, 0, 0]
                sg[i], sg[j], sg[k] = s, a, b
                ed[(i, tuple(sg))] = len(P)
                P.append(sg)
                ax.append(i)
    T0, T1 = [], []

    def tri(lst, q, out):
        A = [np.array(P[t], float) * 1.0 - 0.2 * np.array([0 if m == ax[t] else 1 for m in range(3)]) * np.array(P[t]) for t in q]
        n = np.cross(A[1] - A[0], A[2] - A[0])
        if np.dot(n, out) < 0:
            q = q[::-1]
        for m in range(1, len(q) - 1):
            lst.append((q[0], q[m], q[m + 1]))
    for f in range(6):
        q = [f * 4 + m for m in range(4)]
        o = [0, 0, 0]
        o[ax[q[0]]] = P[q[0]][ax[q[0]]]
        tri(T0, q, np.array(o, float))
    for i in range(3):
        j, k = (i + 1) % 3, (i + 2) % 3
        for a in (-1, 1):
            for b in (-1, 1):                         # the edge along i, between face j (side a) and face k (side b)
                def g(face, e):
                    sg = [0, 0, 0]
                    sg[i], sg[j], sg[k] = e, a, b
                    return ed[(face, tuple(sg))]
                o = np.zeros(3)
                o[j], o[k] = a, b
                tri(T1, [g(j, -1), g(j, 1), g(k, 1), g(k, -1)], o)
    for a in (-1, 1):
        for b in (-1, 1):
            for c in (-1, 1):
                sg = (a, b, c)
                tri(T1, [ed[(0, sg)], ed[(1, sg)], ed[(2, sg)]], np.array(sg, float))
    P, ax = np.array(P, float), np.array(ax)
    mask = 1.0 - np.eye(3)[ax]
    return P, ax, mask, np.array(T0), np.array(T1)


BP, BAX, BMASK, BT0, BT1 = _boxtopo()
BN = np.eye(3)[BAX] * BP


def tone(t, v=0.0):
    """a tint: a number (grey) or a colour's factor, with a small random change v"""
    c = np.array([t] * 3 if np.isscalar(t) else t, float)
    return c * (1.0 + R.uniform(-v, v))


def box(fr, a0, a1, b0, b1, c0, c1, mat, bev=0.006, t=1.0, var=0.10, wear=1.8, rot=0.0, shear=0.0, grain=None, foot=None, taper=None):
    """a chamfered piece in the frame fr. rot: degrees about n. shear: its top's slope along u. foot: (height, tint) a darker
    foot below that height. taper: the top's scale"""
    h = np.array([abs(a1 - a0), abs(b1 - b0), abs(c1 - c0)]) / 2
    m = np.array([a0 + a1, b0 + b1, c0 + c1]) / 2
    bev = min(bev, h.min() * 0.45)
    P = BP * h - BP * BMASK * bev
    N = BN.copy()
    if taper:
        k = np.where(P[:, 1:2] > 0, taper, 1.0)
        P = P * np.concatenate([k, np.ones_like(k), k], 1)
    if shear:
        P[:, 1] += np.where(P[:, 1] > 0, P[:, 0] * shear, 0)
    g = int(np.argmax(h)) if grain is None else grain
    U = np.zeros((24, 2))
    for i in range(3):
        o = [x for x in range(3) if x != i]
        if g in o:
            o = [g, [x for x in o if x != g][0]]
        s = BAX == i
        U[s] = P[s][:, o]
    U += (R.uniform(0, 40), R.uniform(0, 40))
    if rot:
        c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
        Q = np.array([[c, s, 0], [-s, c, 0], [0, 0, 1]])
        P, N = P @ Q, N @ Q
    P = P + m
    C = np.tile(tone(t, var), (24, 1))
    if foot:
        k = np.clip((P[:, 1] - b0) / foot[0], 0, 1)[:, None]
        C = C * (k + (1 - k) * foot[1])
    V, NN = fr.w(P), fr.d(N)
    if bev > 0.0015:
        put(mat, np.concatenate([V, V]), np.concatenate([NN, NN]), np.concatenate([U, U]),
            np.concatenate([C, np.minimum(C * wear, 60)]), np.concatenate([BT0, BT1 + 24]))
    else:
        put(mat, V, NN, U, C, np.concatenate([BT0, BT1]))


def drips(fr, a0, a1, z, c, n, L=.35, mat='rust'):
    """runs of rust under something, tapering down"""
    for _ in range(n):
        a, l, w = R.uniform(a0, a1), R.uniform(.3, 1) * L, R.uniform(.004, .013)
        grid(fr, [[(a - w * .15, z - l, c), (a + w * .15, z - l, c)], [(a - w * .6, z - l * .45, c), (a + w * .6, z - l * .45, c)], [(a - w, z, c), (a + w, z, c)]], mat, R.uniform(.55, 1.1), 0)


def lathe(fr, c, prof, mat, axis='v', seg=20, t=1.0, var=0.06, tz=None, sharp=30, sx=1.0, sy=1.0):
    """a turned piece: prof = [(radius, height)] from bottom to top, about the axis v, n or u through c. tz: a tint per point"""
    A = {'v': (0, 2, 1), 'n': (0, 1, 2), 'u': (1, 2, 0)}[axis]      # (which local axes the circle and the height take)
    pr = [np.array(p, float) for p in prof]
    tint = tone(t, var)
    runs, cur = [], [0]
    for i in range(1, len(pr)):
        cur.append(i)
        if i < len(pr) - 1:
            d0, d1 = pr[i] - pr[i - 1], pr[i + 1] - pr[i]
            a = abs(math.degrees(math.atan2(d0[0] * d1[1] - d0[1] * d1[0], float(d0 @ d1))))
            if a > sharp:
                runs.append(cur)
                cur = [i]
    runs.append(cur)
    th = np.linspace(0, 2 * math.pi, seg + 1)
    cs, sn = np.cos(th) * sx, np.sin(th) * sy
    ou = R.uniform(0, 40)
    for run in runs:
        q = np.array([pr[i] for i in run])
        dq = np.gradient(q, axis=0) if len(q) > 1 else np.array([[0, 1.0]])
        nr, nz = dq[:, 1], -dq[:, 0]
        L = np.hypot(nr, nz) + 1e-9
        nr, nz = nr / L, nz / L
        s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(q, axis=0).T))])
        P, N, U, C = [], [], [], []
        for k in range(len(q)):
            loc = np.zeros((seg + 1, 3))
            loc[:, A[0]], loc[:, A[1]], loc[:, A[2]] = q[k, 0] * cs, q[k, 0] * sn, q[k, 1]
            nn = np.zeros((seg + 1, 3))
            nn[:, A[0]], nn[:, A[1]], nn[:, A[2]] = nr[k] * np.cos(th), nr[k] * np.sin(th), nz[k]
            P.append(loc)
            N.append(nn)
            U.append(np.stack([th * max(q[:, 0].max(), 0.01) + ou, np.full(seg + 1, s[k])], 1))
            C.append(np.tile(tint * (tz[run[k]] if tz is not None else 1.0), (seg + 1, 1)))
        T = []
        flip = {'v': True, 'n': False, 'u': False}[axis]
        for k in range(len(q) - 1):
            for m in range(seg):
                a, b, c2, d = k * (seg + 1) + m, k * (seg + 1) + m + 1, (k + 1) * (seg + 1) + m + 1, (k + 1) * (seg + 1) + m
                q4 = [(a, b, c2), (a, c2, d)]
                T += [x[::-1] for x in q4] if flip else q4
        put(mat, fr.w(np.concatenate(P) + np.array(c)), fr.d(np.concatenate(N)), np.concatenate(U), np.concatenate(C), T)


def cyl(fr, c, r, z0, z1, mat, axis='v', seg=16, bev=0.004, **k):
    b = min(bev, r * 0.4, abs(z1 - z0) * 0.4)
    lathe(fr, c, [(0, z0), (r - b, z0), (r, z0 + b), (r, z1 - b), (r - b, z1), (0, z1)], mat, axis, seg, **k)


def ball(fr, c, r, mat, seg=12, sq=1.0, **k):
    n = max(5, seg // 2)
    lathe(fr, c, [(r * math.sin(math.pi * i / n), -r * sq * math.cos(math.pi * i / n)) for i in range(n + 1)], mat, 'v', seg, sharp=179, **k)


def tube(fr, pts, r, mat, seg=8, t=1.0, var=0.05, smooth=0, closed=False):
    """a bent pipe through pts (in fr)"""
    p = np.array(pts, float)
    if smooth:
        p = catmull(p, smooth)
    n = len(p)
    d = np.gradient(p, axis=0)
    d /= np.linalg.norm(d, axis=1)[:, None] + 1e-9
    a = np.array([0, 0, 1.0]) if abs(d[0][2]) < 0.9 else np.array([1.0, 0, 0])
    e = np.cross(d[0], a)
    e /= np.linalg.norm(e)
    rr = np.full(n, r) if np.isscalar(r) else np.array(r, float)
    P, N, U = [], [], []
    th = np.linspace(0, 2 * math.pi, seg + 1)
    s = 0
    for i in range(n):
        e = e - d[i] * (e @ d[i])
        e /= np.linalg.norm(e) + 1e-9
        f = np.cross(d[i], e)
        nn = np.outer(np.cos(th), e) + np.outer(np.sin(th), f)
        if i:
            s += np.linalg.norm(p[i] - p[i - 1])
        P.append(p[i] + nn * rr[i])
        N.append(nn)
        U.append(np.stack([np.full(seg + 1, s), th * r if np.isscalar(r) else th * rr.max()], 1))
    T = []
    for k in range(n - 1):
        for m in range(seg):
            a_, b_, c_, d_ = k * (seg + 1) + m, k * (seg + 1) + m + 1, (k + 1) * (seg + 1) + m + 1, (k + 1) * (seg + 1) + m
            T += [(a_, b_, c_), (a_, c_, d_)]
    k = len(P) * (seg + 1)
    P.append(p[[0, -1]])
    N.append(np.array([-d[0], d[-1]]))
    U.append(np.zeros((2, 2)))
    for m in range(seg):
        T += [(k, m + 1, m), (k + 1, (n - 1) * (seg + 1) + m, (n - 1) * (seg + 1) + m + 1)]
    put(mat, fr.w(np.concatenate(P)), fr.d(np.concatenate(N)), np.concatenate(U) + R.uniform(0, 40), tone(t, var), T)


def catmull(p, k):
    p = np.asarray(p, float)
    q = np.concatenate([[2 * p[0] - p[1]], p, [2 * p[-1] - p[-2]]])
    out = []
    for i in range(1, len(q) - 2):
        for s in np.linspace(0, 1, k, endpoint=False):
            out.append(0.5 * (2 * q[i] + (q[i + 1] - q[i - 1]) * s + (2 * q[i - 1] - 5 * q[i] + 4 * q[i + 1] - q[i + 2]) * s ** 2
                              + (3 * q[i] - q[i - 1] - 3 * q[i + 1] + q[i + 2]) * s ** 3))
    out.append(p[-1])
    return np.array(out)


def grid(fr, P, mat, t=1.0, var=0.05, two=0.0, C=None, uv=None):
    """a sheet: P (rows x cols x 3) in fr, its smooth normals; two: its thickness (a second face behind)"""
    P = np.asarray(P, float)
    r, c = P.shape[:2]
    du, dv = np.gradient(P, axis=1), np.gradient(P, axis=0)
    N = np.cross(du, dv)
    N /= np.linalg.norm(N, axis=2)[:, :, None] + 1e-12
    if uv is None:
        U = np.stack([np.concatenate([np.zeros((r, 1)), np.cumsum(np.linalg.norm(np.diff(P, axis=1), axis=2), 1)], 1),
                      np.concatenate([np.zeros((1, c)), np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=2), 0)], 0)], 2) + R.uniform(0, 40)
    else:
        U = uv
    i = np.arange(r * c).reshape(r, c)
    a, b, d, e = i[:-1, :-1].ravel(), i[:-1, 1:].ravel(), i[1:, 1:].ravel(), i[1:, :-1].ravel()
    T = np.concatenate([np.stack([a, b, d], 1), np.stack([a, d, e], 1)])
    col = tone(t, var) if C is None else np.asarray(C, float).reshape(-1, 3)
    put(mat, fr.w(P.reshape(-1, 3)), fr.d(N.reshape(-1, 3)), U.reshape(-1, 2), col, T)
    if two:
        Q = P - N * two
        put(mat, fr.w(Q.reshape(-1, 3)), fr.d(-N.reshape(-1, 3)), U.reshape(-1, 2), col, T[:, ::-1])
        ring = np.concatenate([i[0, :], i[1:, -1], i[-1, -2::-1], i[-2:0:-1, 0], i[:1, 0]])
        A, B = P.reshape(-1, 3)[ring], Q.reshape(-1, 3)[ring]
        m = len(ring)
        dr = np.gradient(A, axis=0)
        nn = np.cross(dr, N.reshape(-1, 3)[ring])
        nn /= np.linalg.norm(nn, axis=1)[:, None] + 1e-12
        k = np.arange(m - 1)
        cc = col if np.ndim(col) < 2 else np.concatenate([col[ring]] * 2)
        put(mat, fr.w(np.concatenate([A, B])), fr.d(np.concatenate([nn, nn])), np.zeros((2 * m, 2)), cc,
            np.concatenate([np.stack([k, k + m, k + 1], 1), np.stack([k + 1, k + m, k + 1 + m], 1)]))


def quad(fr, a0, a1, b0, b1, c, mat, t=1.0, back=False):
    P = [[(a0, b0, c), (a1, b0, c)], [(a0, b1, c), (a1, b1, c)]]
    grid(fr, P, mat, t, 0.0, uv=np.array([[(a0, b0), (a1, b0)], [(a0, b1), (a1, b1)]], float))


_font = [None]
_txt = {}


def text(fr, s, a, b, c, size, mat, t=1.0, bold=0.0, depth=0.002, vertical=False, align='c'):
    """letters of Blender's own font, centred on (a, b), standing out by depth"""
    if vertical:
        n = len(s)
        for i, ch in enumerate(s):
            text(fr, ch, a, b + ((n - 1) / 2 - i) * size * 1.08, c, size, mat, t, bold, depth)
        return
    k = (s, round(bold, 4))
    if k not in _txt:
        if _font[0] is None:
            d = bpy.utils.system_resource('DATAFILES', path='fonts')
            _font[0] = bpy.data.fonts.load(os.path.join(d, 'Noto Sans CJK Regular.woff2'))
        cu = bpy.data.curves.new('t', 'FONT')
        cu.body, cu.font, cu.size, cu.offset, cu.resolution_u = s, _font[0], 1.0, bold, 3
        cu.align_x, cu.align_y = 'CENTER', 'CENTER'
        cu.extrude = 0.5
        ob = bpy.data.objects.new('t', cu)
        me = bpy.data.meshes.new_from_object(ob)
        me.calc_loop_triangles()
        V = np.array([v.co[:] for v in me.vertices])
        T = [tuple(x.vertices) for x in me.loop_triangles]
        T = [x for x in T if not (V[list(x)][:, 2] < -0.49).all()]        # (its back is never seen)
        V[:, 0] -= (V[:, 0].min() + V[:, 0].max()) / 2
        V[:, 1] -= (V[:, 1].min() + V[:, 1].max()) / 2
        _txt[k] = (V, T)
        bpy.data.objects.remove(ob)
        bpy.data.curves.remove(cu)
        bpy.data.meshes.remove(me)
    V, T = _txt[k]
    if s != '国':
        if 'em' not in _txt:                                    # (the font's own size: a full character is made to fill .92 of `size`)
            g = GROUP[0]
            GROUP[0] = '_em'
            text(fr, '国', 0, 0, 0, 1, 'ink')
            BK.pop('_em')
            GROUP[0] = g
            _txt['em'] = .92 / np.ptp(_txt[('国', 0.0)][0][:, 1])
        size = size * _txt['em']
    P = V * (size, size, depth) + (a, b, c + depth / 2)
    flat(fr, P, T, mat, t)


def flat(fr, P, T, mat, t=1.0, var=0.0):
    """triangles, each its own flat normal"""
    P = np.asarray(P, float)
    Q = P[np.asarray(T, int).ravel()]
    tr = Q.reshape(-1, 3, 3)
    N = np.cross(tr[:, 1] - tr[:, 0], tr[:, 2] - tr[:, 0])
    N /= np.linalg.norm(N, axis=1)[:, None] + 1e-12
    put(mat, fr.w(Q), fr.d(np.repeat(N, 3, 0)), Q[:, :2], tone(t, var), np.arange(len(Q)).reshape(-1, 3))


# the three letters of the shop as a brush writes them: strokes of (x, y, width) in a unit square
KANA = {
    'お': [[(.05, .70, .09), (.28, .73, .10), (.58, .77, .08)],
          [(.33, .97, .07), (.33, .60, .11), (.32, .22, .10), (.24, .07, .09), (.12, .12, .08), (.10, .25, .07), (.26, .42, .07),
           (.52, .50, .09), (.76, .42, .11), (.84, .24, .11), (.74, .08, .09), (.55, .02, .05)],
          [(.70, .88, .05), (.82, .80, .10), (.90, .69, .09)]],
    'で': [[(.05, .80, .08), (.40, .83, .10), (.88, .91, .10)],
          [(.86, .90, .09), (.58, .74, .09), (.38, .50, .11), (.37, .25, .12), (.55, .08, .11), (.82, .05, .08)],
          [(.68, .62, .05), (.77, .50, .09)], [(.84, .69, .05), (.93, .57, .09)]],
    'ん': [[(.56, .97, .07), (.42, .66, .10), (.24, .30, .11), (.08, .03, .06), (.24, .32, .07), (.40, .46, .10), (.52, .38, .11),
           (.55, .16, .11), (.66, .04, .10), (.82, .10, .09), (.95, .34, .05)]],
}


def brush(ch, ox, oy, sx, sy, fat=1.0, k=7):
    """the strokes of a letter as flat ribbons: [(m x 2 x 2 points)]"""
    out = []
    for s in KANA[ch]:
        p = catmull(np.array(s), k)
        q = p[:, :2] * (sx, sy) + (ox, oy)
        w = p[:, 2] * min(sx, sy) * fat / 2
        d = np.gradient(q, axis=0)
        d /= np.linalg.norm(d, axis=1)[:, None] + 1e-9
        m = np.stack([-d[:, 1], d[:, 0]], 1)
        cap = [(q[0] - d[0] * w[0] * .8, m[0], w[0] * .5)]
        end = [(q[-1] + d[-1] * w[-1] * .8, m[-1], w[-1] * .5)]
        rows = cap + [(q[i], m[i], w[i]) for i in range(len(q))] + end
        out.append(np.array([[c + n * h, c - n * h] for c, n, h in rows]))
    return out


def kana(fr, word, a0, b0, wdt, hgt, gap, mat, t=1.0, fat=1.0, surf=None, c=0.0, worn=0.0):
    """a word along u from a0; surf(a, b) gives the n of the cloth it is painted on"""
    x = a0
    for ch in word:
        for j, r in enumerate(brush(ch, x, b0, wdt, hgt, fat)):
            z = np.array([[(surf(*q) if surf else 0.0) + c + 0.0006 * j for q in row] for row in r])
            P = np.concatenate([r, z[:, :, None]], 2)
            P = P[:, ::-1] if np.cross(np.append(P[1, 1, :2] - P[1, 0, :2], 0), np.append(P[2, 0, :2] - P[1, 0, :2], 0))[2] < 0 else P
            if worn:                                            # (dye gone thin in the folds, dry brush at its ends)
                g = 1 - worn * (.55 * vnoise(P[..., 0] * 34, P[..., 1] * 9) + .75 * np.clip(vnoise(P[..., 0] * 70, P[..., 1] * 55) * 2 - .9, 0, 1))
                g = g * (.62 + .45 * np.exp(-((P[..., 0] - 18.55) / .55) ** 2)) * t
                grid(fr, P, mat, 1, 0.0, C=np.stack([g] * 3, -1))
            else:
                grid(fr, P, mat, t, 0.0)
        x += wdt + gap


# ================================================================ builders shared by the walls
def cells(a0, a1, b0, b1, holes):
    """the rectangle without its holes, as rectangles"""
    xs = sorted({a0, a1} | {min(max(h[i], a0), a1) for h in holes for i in (0, 1)})
    out = []
    for x0, x1 in zip(xs, xs[1:]):
        if x1 - x0 < 1e-4:
            continue
        m = (x0 + x1) / 2
        cut = sorted((max(h[2], b0), min(h[3], b1)) for h in holes if h[0] < m < h[1] and h[3] > b0 and h[2] < b1)
        y = b0
        for c0, c1 in cut:
            if c0 - y > 1e-3:
                out.append((x0, x1, y, c0))
            y = max(y, c1)
        if b1 - y > 1e-3:
            out.append((x0, x1, y, b1))
    return out


_vn = np.random.RandomState(5).rand(64, 64)


def vnoise(x, y):
    """smooth noise 0..1 of numpy arrays"""
    x, y = np.asarray(x, float), np.asarray(y, float)
    i, j = np.floor(x).astype(int), np.floor(y).astype(int)
    a, b = x - i, y - j
    a, b = a * a * (3 - 2 * a), b * b * (3 - 2 * b)
    g = lambda p, q: _vn[p % 64, q % 64]
    return (g(i, j) * (1 - a) + g(i + 1, j) * a) * (1 - b) + (g(i, j + 1) * (1 - a) + g(i + 1, j + 1) * a) * b


STREAK = []                                                     # (frame, a0, a1, z): what drips: sills, vents, brackets


def weather(fr, a, z):
    """the tint of a wall's boards at (a, z): splashed earth low down, rain streaks under what drips, bleached and dark patches"""
    s = fr.o.sum() * 3.1
    n = vnoise(a * 2.3 + s, z * 1.1) * .6 + vnoise(a * 9 + s, z * 2.3) * .4
    c = np.stack([.80 + .42 * n] * 3, -1)
    bare = .5 * np.clip((vnoise(a * 23 + s, z * .45 + 9) - .70) * 5, 0, 1)[..., None]
    c = c * (1 - bare) + np.array([3.0, 2.5, 2.0]) * bare * (.7 + .5 * n[..., None])
    h = .32 + .50 * vnoise(a * 3.1 + s, 3.3) + .14 * vnoise(a * 17, 8.1)
    m = (np.clip(1 - (z - PL) / h, 0, 1) ** .8 * (.75 + .5 * vnoise(a * 11, z * 9)))[..., None]
    c = c * (1 - m * .8) + np.array([4.2, 2.9, 1.9]) * m * .8
    w_ = np.clip(1 - (z - PL) / (.05 + .16 * vnoise(a * 5.3, 6.1)), 0, 1)[..., None]        # (wet and black at the very foot)
    c = c * (1 - .72 * w_)
    for f, a0, a1, z0 in STREAK:
        if f is fr:
            k = np.clip((z0 - z) / .06, 0, 1) * np.clip(1 - (z0 - z) / (.35 + .9 * vnoise(a * 21, 1.7)), 0, 1)
            k = k * np.clip((a - a0) / .05, 0, 1) * np.clip((a1 - a) / .05, 0, 1) * (.35 + .9 * vnoise(a * 37, 5.5))
            c = c * (1 - .88 * np.clip(k, 0, 1))[..., None]
    c = c * (1 - .35 * np.clip((z - 2.75) / .3, 0, 1) * (z < 3.1))[..., None]
    return .84 + (np.clip(c, .3, 3) - 1) * (.26 + .34 * np.clip(1 - (z - PL) / .5, 0, 1))[..., None] if fr is FRONT else c           # (the painted front: one near-black navy)


def planks(fr, a0, a1, b0, b1, holes, mat, w=0.15, c0=0.0, c1=0.028, t=1.0, var=0.2, top=None, gap=0.004, foot=None, batten=None, bev=0.005):
    """upright boards, one by one, cut by the holes. top(a): the slope they stop under. batten: a strip on each joint"""
    x = a0
    while x < a1 - 1e-3:
        x1 = min(a1, x + w * R.uniform(0.62, 1.32))
        if a1 - x1 < w * 0.35:
            x1 = a1
        z = R.uniform(-0.002, 0.004) if gap < .006 else R.choice((-.004, .002, .008)) + R.uniform(-.002, .002)
        tt = tone(t, var * (.5 if fr is FRONT else 1))
        if fr in WALLS and c1 > .02:                            # (no two boards aged alike: greyer, browner, a newer one)
            tt = tt * (1.45 if fr is NEAR else 1)
            tt = tt * (np.array((1, 1, 1)) if fr is FRONT else 1) * np.array((1, 1, 1) if fr is FRONT else R.choice([(1, 1, 1), (1, 1, 1), (1.10, 1.03, .95), (.89, .91, .95), (1.07, 1.06, 1.03), (1.24, 1.12, .98), (.80, .82, .87)]))
            if fr is not FRONT:
                tt = tt * R.uniform(.86, 1.14) * np.array((.90, .93, 1.04))
            if R.random() < .08:                                # (one warped, standing off its neighbours)
                z += .010
        for r in cells(x, x1, b0, 99 if top else b1, holes):
            e, sh = r[3], 0.0
            if e >= 98:
                m = (r[0] + r[1]) / 2
                e, sh = top(m), (top(r[1]) - top(r[0])) / (r[1] - r[0])
                if e - r[2] < 0.02:
                    continue
            box(fr, r[0] + gap / 2, r[1] - gap / 2, r[2], e, c0, c1 + z, mat, bev, tt, 0.03, 1.15 if fr is FRONT else 1.8, shear=sh, foot=foot if r[2] <= b0 + 0.01 else None, grain=1)
            if fr in WALLS and c1 > .02 and mat in ('board', 'board_d', 'board_g', 'door_d'):        # (its face again, finer, to carry the weather)
                nz = max(3, int((e - r[2]) / .11))
                q = [r[0] + gap / 2 + .001, r[0] + gap / 2 + .012, (r[0] + r[1]) / 2, r[1] - gap / 2 - .012, r[1] - gap / 2 - .001]
                A = np.tile(np.array(q), (nz + 1, 1))
                us = R.choice((.45, .7, 1, 1.4, 1.9))            # (fine or broad grain, board by board)
                t_ = np.linspace(0, 1, nz + 1)[:, None] ** 1.25
                B_ = r[2] + .004 + (e - .006 + sh * (A - (r[0] + r[1]) / 2) - r[2]) * t_
                C = weather(fr, A, B_) * tt
                if fr is FRONT and mat != 'door_d':             # (bluer and darker below the windows)
                    C = C * (1 - np.clip((1.45 - B_) / .35, 0, 1)[..., None] * np.array([.34, .26, .06]))
                C[:, [0, 4]] *= (1.05 + 1.9 * vnoise(A[:, [0, 4]] * 40, B_[:, [0, 4]] * 6) ** 2 * (.16 if fr is FRONT else .8))[..., None]
                grid(fr, np.stack([A, B_, np.full_like(A, c1 + z + .0008) - .002 * np.isin(np.arange(5), (0, 4))], -1), mat, 1, 0, C=C,
                     uv=np.stack([B_ * us + R.uniform(0, 40), A * us + R.uniform(0, 40)], -1))
                if mat != 'door_d' and r[1] - r[0] > .05:       # its nails, two at each rail, a run of rust under some
                    for zn in (PL + .22, 1.12, 2.05, 2.85, 3.5, 4.3, 5.0):
                        zn += R.uniform(-.035, .035)
                        if r[2] + .05 < zn < e - .08:
                            for an in (r[0] + .024, r[1] - .024):
                                lathe(fr, (an, zn, c1 + z + .001), [(.0055, 0), (.004, .002), (0, .0026)], 'iron', 'n', 6, 1.2)
                                if R.random() < (.20 if fr is FRONT else .26):
                                    L_, w_ = R.uniform(.03, .16), .0045
                                    grid(fr, [[(an - w_ * .3, zn - L_, c1 + z + .0013), (an + w_ * .3, zn - L_, c1 + z + .0013)], [(an - w_, zn, c1 + z + .0013), (an + w_, zn, c1 + z + .0013)]], 'rust', R.uniform(.35, .9), .3)
            if batten and x1 < a1 - 0.02 and abs(r[1] - x1) < 1e-6:
                ee = top(x1) if r[3] >= 98 else e
                box(fr, x1 - 0.017, x1 + 0.017, r[2], ee, c1 - 0.002, c1 + 0.016, batten, 0.004, t, var, foot=foot if r[2] <= b0 + 0.01 else None, grain=1)
        x = x1


def frame(fr, a0, a1, b0, b1, w, c0, c1, mat, t=1.0, sill=None, **k):
    """four members round an opening"""
    box(fr, a0 - w, a0, b0 - w, b1 + w, c0, c1, mat, t=t, **k)
    box(fr, a1, a1 + w, b0 - w, b1 + w, c0, c1, mat, t=t, **k)
    box(fr, a0, a1, b1, b1 + w, c0, c1 - 0.003, mat, t=t, **k)
    if sill is None:
        box(fr, a0, a1, b0 - w, b0, c0, c1 - 0.003, mat, t=t, **k)
    elif sill:
        box(fr, a0 - w - 0.03, a1 + w + 0.03, b0 - w, b0, c0, c1 + sill, mat, t=t, **k)


def lattice(fr, a0, a1, b0, b1, nx, ny, w, c0, c1, mat, t=1.0):
    for i in range(1, nx):
        x = a0 + (a1 - a0) * i / nx
        box(fr, x - w / 2, x + w / 2, b0, b1, c0, c1, mat, 0.003, t)
    for i in range(1, ny):
        y = b0 + (b1 - b0) * i / ny
        box(fr, a0, a1, y - w / 2, y + w / 2, c0 + 0.002, c1 - 0.004, mat, 0.003, t)


def screws(fr, pts, c, r=0.007, mat='steel'):
    for a, b in pts:
        lathe(fr, (a, b, c), [(r, 0), (r * 0.8, 0.003), (0, 0.004)], mat, 'n', 8, 0.7)


LIGHTS = []


def light(name, kind, loc, e, col, size=0.1, size_y=None, aim=None, spot=None, blend=0.6):
    LIGHTS.append(dict(name=name, kind=kind, loc=loc, e=e, col=col, size=size, size_y=size_y, aim=aim, spot=spot, blend=blend))


# ================================================================ materials: (kind, colour, roughness, extra)
MATS = {
    # wood: the painted dark purple boards, the redder doors, light wood inside
    'board': ('wood', '#303850', .72, {}), 'board_d': ('wood', '#2c3044', .74, {}), 'board_b': ('wood', '#6a5b52', .8, {}), 'board_g': ('wood', '#45434c', .76, {}), 'timber': ('wood', '#483c46', .68, {}),
    'casing': ('pmetal', '#6a6080', .45, {'rust': .64}), 'plum': ('wood', '#7c5668', .8, {'emit': .035}), 'post': ('wood', '#302c48', .8, {}), 'black': ('pmetal', '#101018', .7, {'rust': .72}), 'rackb': ('wood', '#a5602e', .6, {}), 'tpaper': ('paper', '#ffffff', .85, {}), 'tceram': ('plain', '#ffffff', .22, {}), 'tcloth': ('cloth', '#ffffff', .9, {}), 'mauve': ('plain', '#8a7a90', .8, {}), 'header': ('cloth', '#643438', .9, {'emit': .06}),
    'door': ('wood', '#553e4c', .60, {}), 'door_d': ('wood', '#3f2f3c', .62, {}), 'edge': ('pmetal', '#35305a', .6, {'rust': .74}), 'verge': ('wood', '#4c4658', .7, {}), 'eave': ('wood', '#434a78', .66, {}),
    'soffit': ('wood', '#5a4a58', .72, {}), 'bench': ('wood', '#68432f', .55, {}), 'plank_in': ('wood', '#7a5236', .55, {}),
    'counter': ('wood', '#a4683a', .26, {}), 'pale': ('wood', '#c9975c', .5, {}), 'dark_in': ('wood', '#4a2c1e', .5, {}),
    'crate': ('wood', '#a0774c', .7, {}),
    'plaster': ('plaster', '#584764', .92, {}), 'plaster_in': ('plaster', '#b0946c', .9, {}), 'ceil': ('plaster', '#83705c', .92, {}),
    'concrete': ('concrete', '#6b6470', .9, {}), 'stone': ('concrete', '#7c6d72', .82, {}), 'brick': ('brick', '#7a4a4a', .82, {}),
    'slab': ('concrete', '#50464c', .26, {}), 'yard': ('concrete', '#6a6264', .62, {}), 'pool': ('liquid', '#07060c', .11, {'alpha': .58}), 'damp': ('liquid', '#0a080e', .16, {'alpha': .17}), 'pave': ('brick', '#6a4a52', .7, {}), 'tilefloor': ('concrete', '#8d7768', .45, {}),
    'kawara': ('tile', '#8b879e', .42, {}), 'kawara_d': ('tile', '#6c687c', .46, {}),
    'steel': ('metal', '#9a9aa2', .32, {}), 'steel_br': ('metal', '#b4b2b0', .24, {}), 'copper': ('metal', '#b56a3c', .3, {}),
    'brass': ('metal', '#c79a4a', .3, {}), 'iron': ('metal', '#3c3a42', .5, {}),
    'pmetal': ('pmetal', '#8a8794', .5, {}), 'pdark': ('pmetal', '#40405a', .5, {}), 'pnavy': ('pmetal', '#3a3c6e', .48, {}),
    'pred': ('pmetal', '#b8332a', .4, {}), 'pgreen': ('pmetal', '#3f6a58', .5, {'rust': .58}), 'pcream': ('pmetal', '#aa9c84', .5, {'rust': .62}),
    'pviolet': ('pmetal', '#5a4678', .5, {}), 'gutter': ('pmetal', '#5d6a6c', .5, {'rust': .575}), 'rust': ('plaster', '#6b3a22', .9, {}), 'moss': ('plaster', '#5a6b38', .95, {}), 'pgrey': ('pmetal', '#72726f', .55, {'rust': .58}),
    'ink': ('plain', '#1c0f16', .7, {}), 'shelfw': ('wood', '#5a2c20', .6, {}), 'inkblack': ('glow', '#1a0608', .9, {'emit': .5}), 'inkred': ('plain', '#5c1214', .7, {}), 'white': ('plain', '#e9ddc8', .6, {}),
    'pink': ('cloth', '#d88c74', .8, {'emit': .42}),
    'noren': ('cloth', '#b4100f', .85, {'emit': .80}), 'noren_in': ('cloth', '#34407c', .85, {}), 'cloth': ('cloth', '#d8c8a8', .9, {}),
    'cushion': ('cloth', '#7c1d1a', .85, {}), 'rope': ('cloth', '#b99a68', .9, {}),
    'ceramic': ('plain', '#dcd8d0', .12, {}), 'cer_blue': ('plain', '#3a466e', .2, {}), 'cer_red': ('plain', '#861d14', .14, {}),
    'cer_dark': ('plain', '#2f3a30', .14, {}), 'pot': ('plain', '#3c3f78', .3, {}), 'plastic': ('plain', '#d6d0c4', .4, {}),
    'pl_red': ('plain', '#a8392c', .45, {'rust': .5}), 'pl_yel': ('plain', '#c0902e', .45, {'rust': .5}), 'pl_blue': ('plain', '#3a5684', .45, {'rust': .5}), 'bin_g': ('plain', '#44634e', .5, {'rust': .5}),
    'rubber': ('plain', '#22212a', .7, {}), 'soil': ('concrete', '#3a2a24', .95, {}),
    'leaf': ('plain', '#3f6a40', .6, {}), 'petal': ('plain', '#c4525e', .7, {}), 'petal2': ('plain', '#e08a8c', .7, {}),
    'gl_brown': ('glassy', '#8a4a20', .08, {}), 'gl_green': ('glassy', '#3c6a44', .08, {}), 'gl_clear': ('glassy', '#cfd8d0', .06, {}),
    'gl_blue': ('glassy', '#5a7a94', .08, {}),
    'glass': ('glass', '#dfe8ff', .05, {}),
    'broth': ('plain', '#c07a2a', .10, {}), 'soup': ('liquid', '#7c3c0c', .02, {'alpha': .40}), 'potbed': ('metal', '#6a3d1e', .4, {}), 'daikon': ('plain', '#dcb870', .2, {}), 'egg': ('plain', '#c0803e', .18, {}),
    'chikuwa': ('plain', '#c98a4a', .5, {}), 'hanpen': ('plain', '#ecdcb8', .3, {}), 'konnyaku': ('plain', '#6f5f54', .16, {}),
    'kombu': ('plain', '#1d2415', .12, {}), 'yolk': ('plain', '#e08a1e', .35, {}), 'ganmo': ('plain', '#a5682c', .6, {}),
    'paper': ('paper', '#e8c894', .85, {}), 'paper_w': ('paper', '#eadfca', .85, {}), 'paper_r': ('paper', '#c23a2a', .85, {}),
    'paper_o': ('paper', '#e58a3c', .85, {}),
    'lit': ('glow', '#a0a0a0', .7, {'emit': 1.0}),               # (its colour is the tint: lt('#rrggbb') looks so on the screen)
    # light
    'sign': ('glow', '#e04a34', .4, {'emit': 1.05}), 'lantern': ('glow', '#ea5030', .6, {'emit': 1.35}), 'lant_in': ('glow', '#ef7a35', .6, {'emit': 1.6}),
    'bulb': ('glow', '#ffd9a0', .3, {'emit': 14.0}), 'tube_w': ('glow', '#ffe6c0', .3, {'emit': 7.0}),
    'shoji': ('glow', '#ee8a3c', .8, {'emit': 1.0}), 'pic': ('glow', '#ec9450', .6, {'emit': .8}), 'led': ('glow', '#50ff90', .3, {'emit': 4.0}),
}


class NT:
    """a small hand on a node tree"""

    def __init__(s, m):
        s.t = m.node_tree
        s.t.nodes.clear()

    def n(s, k, **a):
        x = s.t.nodes.new('ShaderNode' + k)
        for q, v in a.items():
            setattr(x, q, v)
        return x

    def l(s, a, b):
        s.t.links.new(a, b)

    def math(s, op, a, b=None, c=None, clamp=False):
        x = s.n('Math', operation=op, use_clamp=clamp)
        for i, v in enumerate((a, b, c)):
            if v is None:
                continue
            if isinstance(v, (int, float)):
                x.inputs[i].default_value = v
            else:
                s.l(v, x.inputs[i])
        return x.outputs[0]

    def noise(s, vec, scale, detail=4, rough=.6, sx=1.0, sy=1.0, dist=0.0):
        m = s.n('Mapping')
        m.inputs['Scale'].default_value = (sx, sy, 1)
        s.l(vec, m.inputs['Vector'])
        x = s.n('TexNoise')
        s.l(m.outputs[0], x.inputs['Vector'])
        for k, v in (('Scale', scale), ('Detail', detail), ('Roughness', rough), ('Distortion', dist)):
            x.inputs[k].default_value = v
        return x.outputs[0]

    def span(s, x, a, b, c, d):
        m = s.n('MapRange', clamp=True)
        s.l(x, m.inputs[0])
        for i, v in enumerate((a, b, c, d)):
            m.inputs[i + 1].default_value = v
        return m.outputs[0]

    def mix(s, f, a, b, mode='MIX'):
        x = s.n('Mix', data_type='RGBA', blend_type=mode)
        for i, v in ((0, f), (6, a), (7, b)):
            if isinstance(v, (int, float)):
                x.inputs[i].default_value = v
            elif isinstance(v, tuple):
                x.inputs[i].default_value = (*v, 1)
            else:
                s.l(v, x.inputs[i])
        return x.outputs[2]

    def grey(s, v):
        c = s.n('CombineColor')
        for i in range(3):
            s.l(v, c.inputs[i])
        return c.outputs[0]


def pattern(t, kind, col, rough, rust=.655):
    """the procedural part of a material: (colour, roughness, height) sockets, on the UV in metres"""
    uv = t.n('UVMap', uv_map='UVMap')
    sc = t.n('VectorMath', operation='SCALE')
    sc.inputs['Scale'].default_value = 2.0
    t.l(uv.outputs[0], sc.inputs[0])
    p = sc.outputs[0]
    big = t.noise(p, 1.7, 5, .65)
    if kind == 'wood':
        g = t.noise(p, 2.2, 6, .65, .7, 16, .6)
        fine = t.noise(p, 11, 4, .75, .8, 42)
        knot = t.noise(p, 1.3, 2, .5, .8, 5, 1.5)
        rings = t.math('PINGPONG', t.math('MULTIPLY', knot, 9.0), 1.0)
        v = t.math('ADD', t.math('MULTIPLY', t.span(g, .3, .7, 0, 1), .40), t.math('MULTIPLY', rings, .25))
        v = t.math('ADD', v, t.math('MULTIPLY', t.span(fine, .36, .64, 0, 1), .46))
        crk = t.span(t.noise(p, 3.1, 5, .7, .45, 34, .3), .62, .70, 1, .34)       # (the grain opens in dark checks)
        k = t.math('MULTIPLY', t.span(v, .1, .95, .46, 1.45), t.span(big, .3, .7, .62, 1.22))
        k = t.math('MULTIPLY', k, crk)
        r = t.math('ADD', t.span(v, 0, 1, .10, -.10), t.math('ADD', rough, t.span(big, .3, .7, -.12, .12)))
        h = t.math('ADD', t.math('ADD', v, t.math('MULTIPLY', big, .3)), t.math('MULTIPLY', crk, 1.4))
    elif kind in ('plaster', 'concrete', 'tile', 'pmetal', 'metal'):
        f = t.noise(p, 34, 5, .7)
        m = t.noise(p, 6, 6, .7)
        st = t.noise(p, 3, 5, .7, 4, .35)                       # (runs of water down the piece)
        a = {'plaster': (.8, 1.16), 'concrete': (.68, 1.28), 'tile': (.90, 1.10), 'pmetal': (.82, 1.14), 'metal': (.8, 1.15)}[kind]
        k = t.math('MULTIPLY', t.span(m, .3, .7, a[0], a[1]), t.span(big, .3, .7, .82, 1.12))
        k = t.math('MULTIPLY', k, t.span(st, .35, .7, 1.08, .58 if kind == 'pmetal' else .80))
        k = t.math('MULTIPLY', k, t.span(f, .25, .75, .86, 1.12))
        r = t.math('ADD', t.span(m, .3, .7, -.14, .14), rough)
        h = t.math('ADD', t.math('MULTIPLY', f, .7), m)
    elif kind == 'brick':
        b = t.n('TexBrick')
        t.l(p, b.inputs['Vector'])
        b.inputs['Color1'].default_value = (.72, .72, .72, 1)
        b.inputs['Color2'].default_value = (1.2, 1.2, 1.2, 1)
        b.inputs['Mortar'].default_value = (.34, .34, .36, 1)
        for q, v in (('Scale', 1.0), ('Mortar Size', .006), ('Mortar Smooth', .3), ('Bias', 0), ('Brick Width', .21), ('Row Height', .07)):
            b.inputs[q].default_value = v
        f = t.noise(p, 30, 5, .7)
        s = t.n('SeparateColor')
        t.l(b.outputs[0], s.inputs[0])
        k = t.math('MULTIPLY', s.outputs[0], t.math('MULTIPLY', t.span(f, .25, .75, .78, 1.2), t.span(big, .3, .7, .8, 1.15)))
        r = t.math('ADD', t.span(f, .3, .7, -.1, .1), rough)
        h = t.math('ADD', t.math('MULTIPLY', b.outputs['Fac'] if 'Fac' in b.outputs else b.outputs[1], -1.6), f)
    elif kind == 'cloth':
        w1 = t.noise(p, 60, 2, .5, .25, 5)
        w2 = t.noise(p, 60, 2, .5, 5, .25)
        w = t.math('ADD', w1, w2)
        k = t.math('MULTIPLY', t.span(w, .7, 1.3, .78, 1.18), t.span(big, .3, .7, .84, 1.12))
        r = t.math('ADD', t.span(w, .7, 1.3, .05, -.05), rough)
        h = w
    elif kind == 'paper':
        f = t.noise(p, 40, 5, .75, 1, 3)
        k = t.math('MULTIPLY', t.span(f, .3, .7, .88, 1.08), t.span(big, .3, .7, .82, 1.1))
        r = t.math('ADD', t.span(f, .3, .7, .04, -.04), rough)
        h = f
    else:
        f = t.noise(p, 22, 4, .65)
        k = t.math('MULTIPLY', t.span(f, .3, .7, .78, 1.14), t.span(big, .3, .7, .74, 1.12))
        r = t.math('ADD', t.span(f, .3, .7, -.05, .08), rough)
        h = f
    c = t.mix(1.0, col, t.grey(k), 'MULTIPLY')
    if kind == 'plain' and rust < .6:                           # (plastic out of doors: chalky, scuffed, dusty)
        e = t.span(t.noise(p, 6, 7, .8, .5, 2), .48, .70, 0, .75)
        c = t.mix(e, c, hexc('#8d8478'))
        r = t.math('ADD', r, t.math('MULTIPLY', e, .4))
    if kind == 'pmetal':                                        # chips of rust
        e = t.span(t.noise(p, 7, 7, .78), rust, rust + .045, 0, 1)
        c = t.mix(e, c, hexc('#6a3a2a'))
        r = t.math('ADD', r, t.math('MULTIPLY', e, .3))
    if kind == 'tile':                                          # lichen and dust
        e = t.span(t.noise(p, 14, 6, .8), .70, .78, 0, .15)
        c = t.mix(e, c, hexc('#7f86a0'))
    return c, r, h


BUMP = {'slab': (.12, .0012), 'pool': (0, .001), 'wood': (.55, .005), 'plaster': (.35, .003), 'concrete': (.4, .004), 'brick': (.5, .006), 'tile': (.3, .003), 'cloth': (.3, .002),
        'pmetal': (.12, .002), 'metal': (.08, .001), 'paper': (.2, .001), 'plain': (.08, .001), 'glow': (.1, .001)}


def material(name):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    kind, hx, rough, ex = MATS[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    t = NT(m)
    out = t.n('OutputMaterial')
    b = t.n('BsdfPrincipled')
    t.l(b.outputs[0], out.inputs[0])
    col = hexc(hx)
    if kind == 'glow' and ex['emit'] < 2:                       # (what must be emitted to look so through the kit's view)
        col = tuple(v / ex['emit'] for v in kit.display_to_scene([int(hx[i:i + 2], 16) / 255 for i in (1, 3, 5)]))
    at = t.n('VertexColor', layer_name='Col')
    if kind in ('glass', 'glassy', 'liquid'):
        b.inputs['Base Color'].default_value = (*col, 1)
        b.inputs['Roughness'].default_value = rough
        if kind == 'glassy':                                    # (a bottle: tinted glass)
            b.inputs['Transmission Weight'].default_value = .82
            b.inputs['IOR'].default_value = 1.22
            b.inputs['Coat Weight'].default_value = .5
            b.inputs['Emission Color'].default_value = (*col, 1)
            b.inputs['Emission Strength'].default_value = .06
        elif kind == 'liquid':                                  # (broth: clear amber over what lies in it, glossy, a slight swell)
            b.inputs['Alpha'].default_value = ex.get('alpha', .42)
            b.inputs['Coat Weight'].default_value = 1
            b.inputs['Coat Roughness'].default_value = .03
            uv = t.n('UVMap', uv_map='UVMap')
            bp = t.n('Bump')
            bp.inputs['Strength'].default_value, bp.inputs['Distance'].default_value = .5, .004
            t.l(t.noise(uv.outputs[0], 34, 3, .5), bp.inputs['Height'])
            t.l(bp.outputs[0], b.inputs['Normal'])
            t.l(bp.outputs[0], b.inputs['Coat Normal'])
        else:                                                   # a pane: clear, the evening's sheen on it at a slant, dust and smears
            t.t.links.clear()
            uv = t.n('UVMap', uv_map='UVMap')
            sm = t.noise(uv.outputs[0], 4, 6, .75, 1, .5)
            fr_ = t.n('Fresnel')
            fr_.inputs[0].default_value = 1.25
            tr, gl, df = t.n('BsdfTransparent'), t.n('BsdfGlossy'), t.n('BsdfDiffuse')
            tr.inputs[0].default_value = (.93, .96, .95, 1)
            gl.inputs['Roughness'].default_value = .06
            df.inputs[0].default_value = (.42, .40, .42, 1)
            m1, m2 = t.n('MixShader'), t.n('MixShader')
            t.l(t.math('MULTIPLY', fr_.outputs[0], .55), m1.inputs[0])
            t.l(tr.outputs[0], m1.inputs[1])
            t.l(gl.outputs[0], m1.inputs[2])
            t.l(t.span(sm, .42, .80, .005, .07), m2.inputs[0])
            t.l(m1.outputs[0], m2.inputs[1])
            t.l(df.outputs[0], m2.inputs[2])
            t.l(m2.outputs[0], out.inputs[0])
        return m
    c, r, h = pattern(t, kind, col, rough, ex.get('rust', .655))
    c2 = t.mix(1.0, c, at.outputs[0], 'MULTIPLY')
    t.l(t.mix(1.0, c2, (.03,) * 3 if name == 'lit' else (.25,) * 3, 'MULTIPLY') if kind == 'glow' else c2, b.inputs['Base Color'])
    t.l(t.math('MINIMUM', t.math('MAXIMUM', r, .04), 1.0), b.inputs['Roughness'])
    b.inputs['Metallic'].default_value = 1.0 if kind == 'metal' else 0.0
    b.inputs['Specular IOR Level'].default_value = {'glow': 0.0, 'cloth': .05, 'paper': .1, 'brick': .3, 'plaster': .1}.get(kind, 0.0 if name[:3] == 'ctx' else .12 if name in ('plum', 'post', 'board', 'board_d', 'board_b', 'board_g', 'verge', 'timber', 'door', 'door_d', 'eave') else .5)
    bp = t.n('Bump')
    bp.inputs['Strength'].default_value, bp.inputs['Distance'].default_value = BUMP.get(name, BUMP.get(kind, (.1, .001)))
    t.l(h, bp.inputs['Height'])
    t.l(bp.outputs[0], b.inputs['Normal'])
    if name in ('daikon', 'egg', 'hanpen', 'konnyaku', 'chikuwa', 'petal', 'petal2'):
        b.inputs['Subsurface Weight'].default_value, b.inputs['Subsurface Scale'].default_value = .35, .012
        b.inputs['Coat Weight'].default_value, b.inputs['Coat Roughness'].default_value = .5, .12
    if ex.get('emit'):
        t.l(c2, b.inputs['Emission Color'])
        b.inputs['Emission Strength'].default_value = ex['emit']
    return m


def flush(coll):
    """the buckets become meshes, one object per group"""
    obs = []
    for g, mats in BK.items():
        V, N, U, C, T, MI = [], [], [], [], [], []
        k = 0
        me = bpy.data.meshes.new(g)
        for i, (mn, b) in enumerate(sorted(mats.items())):
            V += b['V']
            N += b['N']
            U += b['UV']
            C += b['C']
            T += [t + k for t in b['T']]
            MI.append(np.full(sum(len(t) for t in b['T']), i))
            k += b['n']
            me.materials.append(material(mn))
        V, N, U, C, T, MI = (np.concatenate(x) for x in (V, N, U, C, T, MI))
        me.vertices.add(len(V))
        me.vertices.foreach_set('co', V.ravel())
        me.loops.add(len(T) * 3)
        me.loops.foreach_set('vertex_index', T.ravel())
        me.polygons.add(len(T))
        me.polygons.foreach_set('loop_start', np.arange(len(T)) * 3)
        me.polygons.foreach_set('material_index', MI)
        me.polygons.foreach_set('use_smooth', np.ones(len(T), bool))
        uv = me.uv_layers.new(name='UVMap')
        uv.data.foreach_set('uv', (U[T.ravel()] / 2.0).ravel())
        ca = me.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT')
        ca.data.foreach_set('color', np.concatenate([np.clip(C, 0, 60), np.ones((len(C), 1))], 1).ravel())
        me.update()
        me.normals_split_custom_set_from_vertices(N / (np.linalg.norm(N, axis=1)[:, None] + 1e-12))
        ob = bpy.data.objects.new(g, me)
        ob['kind'] = 'solid'
        coll.objects.link(ob)
        obs.append(ob)
    BK.clear()
    for L in LIGHTS:
        d = bpy.data.lights.new(L['name'], L['kind'])
        d.energy, d.color = L['e'], L['col']
        d['e0'] = float(L['e'])
        if L['kind'] == 'AREA':
            d.shape = 'RECTANGLE'
            d.size, d.size_y = L['size'], L['size_y'] or L['size']
        else:
            d.shadow_soft_size = L['size']
        if L['kind'] == 'SPOT':
            d.spot_size, d.spot_blend = math.radians(L['spot']), L['blend']
        o = bpy.data.objects.new(L['name'], d)
        o.location = L['loc']
        o.visible_camera = o.visible_glossy = False
        if L['aim'] is not None:
            o.rotation_euler = (Vector(L['aim']) - Vector(L['loc'])).to_track_quat('-Z', 'Y').to_euler()
        coll.objects.link(o)
        obs.append(o)
    LIGHTS.clear()
    return obs


# ================================================================ the building
TAN = (ZR - ZE) / (XE - XR)
AP = .27                                                        # the pavement at the shop's foot (row 683 at its near corner)
XEB = 2 * XR - XE
DOOR = (17.46, 20.36, PL, 2.90)
WIN1, WIN2 = (20.60, 22.18, 1.35, 2.52), (22.26, 23.72, 1.35, 2.52)
G_ATT = (-8.35, -7.19, 3.80, 4.55)                                  # (the loft's windows, both gables, in X)
N_KIT = (-9.75, -9.05, 1.65, 2.35)
F_WIN = (-7.22, -6.12, 1.30, 2.40)
F_DOOR = (-9.95, -9.05, PL, 2.33)
B_DOOR = (18.10, 18.98, PL, 2.33)
B_WIN = (20.40, 22.00, 1.55, 2.40)
B_WC = (16.75, 17.20, 1.95, 2.40)


def gtop(x):
    """the gables' top, under the roof's boards"""
    return ZE + min(XE - x, x - XEB) * TAN - .16


WALLS = (FRONT, NEAR, FAR, BACK)


def flip(h):
    return (-h[1], -h[0], h[2], h[3])


def shell():
    group('oden_walls')
    STREAK[:] = [(FRONT, WIN1[0] - .1, WIN2[1] + .1, 1.30), (FRONT, Y0, DOOR[0], 2.93), (FAR, -F_WIN[1] - .1, -F_WIN[0] + .1, 1.24), (FAR, 7.5, 7.75, 2.5),
                 (FAR, 9.9, 10.4, 2.9), (NEAR, N_KIT[0] - .1, N_KIT[1] + .1, 1.6), (FAR, G_ATT[0] * -1 - 1.2, 8.4, 3.75), (NEAR, G_ATT[0] - .05, G_ATT[1] + .05, 3.75)]
    fr = FRONT
    # the plinth: brick, its concrete cap, its vents
    for f, a0, a1 in ((FRONT, Y0, Y1), (NEAR, XB, XF), (FAR, -XF, -XB), (BACK, -Y1, -Y0)):
        if f in (FRONT, NEAR):                                  # (the painted sides: a dark strip at the foot, one pale edge)
            m_ = round((a1 - a0) / .84)
            for i in range(m_):                                 # (a low course of dark stone, block by block)
                x0, x1 = a0 - .01 + i * (a1 - a0 + .02) / m_, a0 - .01 + (i + 1) * (a1 - a0 + .02) / m_
                box(f, x0 + .0015, x1 - .0015, TR - .10, PL - .016, -.16, .036, 'stone', .006, (.62, .56, .66), .16)
            if f is FRONT:                                      # (earth and wet leaves swept into the angle)
                A, T_ = np.meshgrid(np.linspace(a0, a1, 220), np.linspace(0, 1, 5))
                w_ = .022 + .022 * vnoise(A * 9, 2.1)
                c_ = .034 + T_ * w_
                h_ = ground(XF + c_, A) + .0015 + .030 * (1 - T_) ** 2 * (.3 + vnoise(A * 7, 1.3))
                grid(f, np.stack([A, h_, c_], -1), 'yard', 1, 0, C=(.26 + .30 * vnoise(A * 31, T_ * 3))[..., None] * np.array([1.0, .86, .84]))
            box(f, a0 - .012, a1 + .012, PL - .020, PL, -.16, .050, 'stone', .005, (1.25, 1.18, 1.38), .05)
            continue
        box(f, a0 - .03, a1 + .03, TR - .10, PL - .035, -.16, .035, 'concrete', .006, (1.15, .95, .92), 0, 1.15, grain=0)
        box(f, a0 - .045, a1 + .045, PL - .035, PL, -.16, .055, 'stone', .008, (1.5, 1.4, 1.42), .04, 1.3)
        n = int((a1 - a0) / 1.9)
        for i in range(n):
            x = a0 + (a1 - a0) * (i + .5) / n
            if f is FRONT and DOOR[0] - .2 < x < DOOR[1] + .2:
                continue
            box(f, x - .15, x + .15, PL - .125, PL - .05, .025, .042, 'pdark', .004)
            for j in range(7):
                box(f, x - .125 + j * .0365, x - .108 + j * .0365, PL - .118, PL - .057, .036, .048, 'iron', .002)

    # -- the front
    holes = [DOOR, WIN1, WIN2]
    fo = (.45, .72)
    planks(fr, Y0 + .1, Y1 - .1, PL, 3.34, holes, 'board', .098, -.02, .022, 1.0, .34, foot=fo, gap=.009)
    planks(fr, Y0 + .1, Y1 - .1, PL, 3.34, holes, 'board_d', .6, -.045, -.02, .7, bev=.001)
    planks(fr, Y0 + .1, Y1 - .1, PL, 3.0, holes, 'plaster_in', .9, -.060, -.045, 1.0, .03, gap=0, bev=.001)
    for y in (Y0 + .055, DOOR[0] - .07, DOOR[1] + .07, WIN2[1] + .085, Y1 - .055):
        w = .062 if y not in (Y0 + .055, Y1 - .055) else .075
        box(fr, y - w, y + w, PL, 3.10, -.060, .062, 'post', .008, 1.05, .08, foot=(.5, .7), grain=1)
    box(fr, Y0, Y1, 2.93, 3.05, -.060, .075, 'timber', .008, 1.1, .05)
    box(fr, WIN1[0] - .2, Y1, 1.18, 1.235, -.02, .055, 'timber', .006, 1.15, .05)
    # -- the near gable: the alcove's wall, plaster between posts over a wainscot; boards above
    gn = [G_ATT, N_KIT]
    planks(NEAR, XB, XF, PL, 0, gn, 'board_d', .62, -.10, -.015, .8, top=gtop, bev=.001)
    planks(NEAR, XB, XF, PL, 3.0, gn, 'plaster_in', .9, -.125, -.10, 1.0, .03, gap=0, bev=.001)
    xw = -7.6                                                   # (behind the bench the plaster goes down to a low skirting)
    for r in cells(XB + .05, xw, PL + .9, 2.98, gn) + cells(xw, XF - .05, PL + .12, 2.98, gn):
        box(NEAR, *r, -.015, .012, 'plaster', .003, 1.0, .03, 1.1)
        A, B_ = np.meshgrid(np.linspace(r[0] + .003, r[1] - .003, max(4, int((r[1] - r[0]) / .05))), np.linspace(r[2] + .003, r[3] - .003, max(4, int((r[3] - r[2]) / .06))))
        n_ = vnoise(A * 1.7, B_ * 1.9) * .6 + vnoise(A * 6, B_ * 5) * .4
        g = (.44 + .96 * n_ + .22 * np.sin(A * 17 + 5 * vnoise(A * 3, B_ * 3) + B_ * 9) * vnoise(A * 4, B_ * 4))[..., None] * np.ones(3)
        d = np.clip(1.15 - (B_ - PL) / (.35 + .75 * vnoise(A * 2.2, 4.4)), 0, 1)[..., None]          # damp and moss creeping up
        g = g * (1 - d * .8) + np.array([.44, .42, .28]) * d * .8
        u_ = np.clip((B_ - 2.98 + .15 + .55 * vnoise(A * 9, 2.2)) / .3, 0, 1)[..., None]             # runs from the beam
        ru = np.clip(vnoise(A * 23, 7.7 + B_ * .25) * 2.2 - 1.1, 0, 1)[..., None] * np.clip((B_ - 1.0) / 1.9, 0, 1)[..., None]
        g = g * (1 - .52 * u_) * (1 - .55 * ru)
        q_ = np.clip((vnoise(A * 1.3 + 11, B_ * 1.5) - .82) * 9, 0, 1)[..., None]                    # patches of a later repair
        g = g * (1 - q_) + np.array([1.45, 1.36, 1.25]) * q_
        q_ = (np.clip((vnoise(A * 7 + 3, B_ * 8) - .55 - .5 * np.clip((B_ - PL - .25) / .45, 0, 1)) * 12, 0, 1))[..., None]                       # chips down to the earth coat
        g = g * (1 - q_) + np.array([.55, .42, .32]) * q_
        grid(NEAR, np.stack([A, B_, np.full_like(A, .0128)], -1), 'plaster', 1, 0, C=g)
        if r[1] - r[0] > .3:
            for _ in range(2):                                  # cracks
                p = np.array([R.uniform(r[0] + .06, r[1] - .06), R.uniform(r[2] + .2, r[3] - .05)])
                th, pts = R.uniform(0, 6.28), []
                for _ in range(R.randint(6, 13)):
                    pts.append((min(max(p[0], r[0] + .02), r[1] - .02), min(max(p[1], r[2] + .02), r[3] - .02), .0128))
                    th += R.gauss(0, .55)
                    p = p + np.array([math.cos(th), math.sin(th)]) * R.uniform(.03, .06)
                tube(NEAR, pts, [.0002 + .0011 * math.sin(math.pi * (i + .5) / len(pts)) for i in range(len(pts))], 'ink', 4, 1.5)
    planks(NEAR, XB + .05, xw, PL, PL + .9, gn, 'board_g', .13, -.015, .022, .95, .2, foot=fo)
    box(NEAR, XB + .05, xw, PL + .88, PL + .94, -.01, .045, 'timber', .006, 1.2)
    box(NEAR, xw, XF - .05, PL, PL + .14, -.01, .034, 'timber', .006, 1.1)
    planks(NEAR, XB - .02, XF + .02, 3.10, 0, gn, 'board_g', .14, -.015, .022, 1.0, .2, top=gtop, batten='board_d')
    box(NEAR, XB - .02, XF + .02, 2.97, 3.12, -.12, .06, 'timber', .009, 1.1)
    for x in (XB + .07, -9.0, -7.6, -6.45, XF - .07):
        box(NEAR, x - .065, x + .065, PL, 2.98, -.12, .052, 'post', .008, 1.05, foot=(.5, .7), grain=1)
    # -- the far gable, on the cross street: boards and battens all the way up
    gf = [flip(G_ATT), flip(F_WIN), flip(F_DOOR)]
    ft = lambda a: gtop(-a)
    planks(FAR, -XF, -XB, PL, 0, gf, 'board_d', .62, -.10, -.015, .8, top=ft, bev=.001)
    planks(FAR, -XF, -XB, PL, 3.0, gf, 'plaster_in', .9, -.125, -.10, 1.0, .03, gap=0, bev=.001)
    planks(FAR, -XF + .05, -XB - .05, PL, 2.98, gf, 'board_g', .15, -.015, .022, 1.0, .20, gap=.009, foot=fo)
    planks(FAR, -XF - .02, -XB + .02, 3.10, 0, gf, 'board_g', .14, -.015, .022, .95, .2, top=ft, batten='board_d')
    box(FAR, -XF - .02, -XB + .02, 2.97, 3.12, -.12, .06, 'timber', .009, 1.1)
    for x in (XB + .07, F_DOOR[1] + .07, -7.25 - .1, F_WIN[1] + .1, XF - .07):
        box(FAR, -x - .065, -x + .065, PL, 2.98, -.12, .052, 'timber', .008, 1.05, foot=(.5, .7), grain=1)
        box(FAR, -x - .08, -x + .08, PL, PL + .05, -.02, .066, 'stone', .008, 1.1)
    # -- the back: long lapped boards
    STREAK[:] = [(BACK, flip(B_WIN)[0] - .1, flip(B_WIN)[1] + .1, 1.5), (BACK, -20.25, -19.75, 2.52), (BACK, -22.65, -22.2, 1.55), (BACK, -24.35, -23.7, 1.6), (BACK, -18.0, -17.1, .95), (BACK, -17.25, -16.7, 1.9)]
    gb = [flip(B_DOOR), flip(B_WIN), flip(B_WC)]
    planks(BACK, -Y1 + .1, -Y0 - .1, PL, 3.34, gb, 'board_d', .62, -.10, -.015, .8, bev=.001)
    planks(BACK, -Y1 + .1, -Y0 - .1, PL, 3.0, gb, 'plaster_in', .9, -.125, -.10, .95, .03, gap=0, bev=.001)
    z = PL
    while z < 3.3:
        for r in cells(-Y1 + .1, -Y0 - .1, z, min(z + .19, 3.34), gb):
            x = r[0]
            while x < r[1] - .01:
                x1 = min(r[1], x + R.uniform(1.6, 3.2))
                if r[1] - x1 < .5:
                    x1 = r[1]
                k = Fr(BACK.w((0, r[2], .004)), BACK.u, BACK.v * math.cos(.07) + BACK.n * -math.sin(.07))
                tt = tone(1.0, .30) * np.array(R.choice([(1, 1, 1), (1.15, 1.04, .9), (.85, .9, .95), (1.3, 1.2, 1.05)]))
                box(k, x + .002, x1 - .002, 0, r[3] - r[2] + .012, 0, .02, 'board_b', .004, tt, 0, 2.0)
                A, B_ = np.meshgrid(np.linspace(x + .004, x1 - .004, max(4, int((x1 - x) / .09))), np.array([.002, .012, .07, .13, r[3] - r[2] + .008]))
                C = weather(BACK, A, B_ + r[2]) * tt
                C[0] *= 1.7
                C[4] *= .55
                grid(k, np.stack([A, B_, np.full_like(A, .0207)], -1), 'board_b', 1, 0, C=C)
                x = x1
        z += .19
    for y in (Y0 + .06, 19.7, 22.5, Y1 - .06):
        box(BACK, -y - .07, -y + .07, PL, 3.34, -.12, .06, 'timber', .008, 1.05, foot=(.5, .7), grain=1)


def roof():
    group('oden_roof')
    fs = Fr((XE, 0, ZE - .07), (0, 1, 0), (-CT, 0, ST))
    bs = Fr((XEB, 0, ZE - .07), (0, -1, 0), (CT, 0, ST))
    wt, ex = .238, .212
    tz = np.linspace(0, 1, 11)

    def prof(t):
        return np.where(t < .64, -.020 * np.sin(np.pi * t / .64), .036 * np.sin(np.pi * (t - .64) / .36))
    hp = prof(tz)
    for f, s0 in ((fs, YA), (bs, -YZ)):
        s1 = s0 + YZ - YA
        box(f, s0 + .02, s1 - .02, -.02, SL, -.07, .006, 'kawara_d', .003, .8)         # (the boards and felt under the tiles)
        nx, ny = round((s1 - s0) / wt), round(SL / ex)
        w, e = (s1 - s0) / nx, SL / ny
        for j in range(ny):
            for i in range(nx):
                a, b = s0 + i * w, j * e - .03
                dz, dy, tl = R.gauss(0, .0024), R.gauss(0, .0048), R.gauss(0, .0070)
                if R.random() < .07:
                    dy, tl = dy - R.uniform(.018, .075), tl + R.choice((-.022, .022))
                L = e + .05
                xs = a + tz * (w + .012)
                q = lambda yy, lift, k=0: np.stack([xs, np.full(11, yy), hp + lift + dz + tl * (tz - .5) - k], 1)
                top = [q(b + dy, .040), q(b + dy + .012, .050), q(b + L * .5, .034), q(b + L, .012)]
                tn = tone((1, 1, 1), .06) * (1 - .22 * np.clip(1 - b / .9, 0, 1)) * (.40 + .84 * vnoise(a * .38 + (9 if f is bs else 0), b * .55) + .34 * vnoise(a * 1.1 + 4, b * .9 + (5 if f is bs else 0))) * R.choice([(1, 1, 1)] * 24 + [(1.12, 1.0, .88), (.72, .76, .84), (.80, .82, .88), (1.5, 1.38, 1.2), (1.25, 1.02, .84)])
                tn = tn * (1 - .34 * np.clip(vnoise(a * 4.3, 2.2) * 2 - 1, 0, 1) * np.clip((b - SL * .45) / (SL * .55), 0, 1))       # (runs under the ridge)
                soot = math.exp(-((a + 20.0) / .30) ** 2) * (b / SL < .50) * .62 if f is bs else .14 * sum(math.exp(-((a - q_) / .10) ** 2) for q_ in (20.84, 21.96, 23.08)) * (b < .7)     # (under the flue)
                edge = np.ones((4, 11, 3)) * tn * (1 - soot) * (1 - .28 * math.exp(-b / .22))
                edge[0] *= 1.12
                edge[3] *= .76
                ch = np.clip(-hp / .03, 0, 1)                   # (dirt and moss gather in the channels, more toward the eave)
                g_ = ch * np.clip(vnoise(a * 1.3 + (7 if f is bs else 0), b * 1.6) * 1.7 - .30 + .62 * (1 - b / SL) ** 2 + .10 * (b > SL * .90), 0, 1)
                edge = edge * (1 - .24 * ch[None, :, None]) * (1 - g_[None, :, None]) + np.array([.80, 1.02, .46]) * (g_ * R.uniform(.7, 1.1))[None, :, None]
                if False:
                    ball(f, (a + w * .34, b + .02, .040), R.uniform(.018, .034), 'moss', 8, .45, var=.3, sx=1.5)
                grid(f, np.array(top), 'kawara', 1, 0, C=edge)
                grid(f, np.array([q(b + dy, .040, .032), q(b + dy, .040)]), 'kawara_d', tn * .9, 0)
        if True:                                                # the eave's end tiles: a round disc and a drop on each
            for i in range(nx):
                a = s0 + (i + .84) * w
                k = f.at(a, -.035, .052)
                k = Fr(k.o, f.u, np.array([0, 0, 1.0]))
                lathe(k, (0, -.012, 0), [(0, -.02), (.050, -.02), (.050, .012), (.043, .018), (.035, .011), (.012, .010), (.010, .016), (0, .018)], 'kawara',
                      'n', 18, 1.1, .03)
                box(k, -w + .03, -.03, -.050, .006, -.008, .006, 'kawara_d', .003, 1.0, .03)
    # the ridge: three courses of flat tiles, then round ones, an end tile at each gable
    rf = Fr((XR, 0, ZR - .05), (0, 1, 0), (0, 0, 1))
    n = 26
    e = (YZ - YA + .06) / n
    for c in range(3):
        for i in range(n):
            a = YA - .03 + (i + (.5 if c % 2 else 0)) * e
            box(rf, a + .002, min(a + e, YZ + .03) - .002, .02 + c * .043, .056 + c * .043, -.15 + c * .022, .15 - c * .022, 'kawara', .008, 1, .2)
    for i in range(n):
        a = YA - .03 + i * e
        lathe(rf, (a, .150, 0), [(.080, 0), (.084, .01), (.084, .035), (.072, .042), (.072, e)], 'kawara', 'u', 14, 1.05, .18)
    for s, y in ((-1, YA - .05), (1, YZ + .05)):
        g = Fr((XR, y, ZR), (1 if s < 0 else -1, 0, 0), (0, 0, 1))
        box(g, -.20, .20, -.12, .17, -.03, .035, 'kawara', .02, 1.1)
        box(g, -.13, .13, .15, .30, -.03, .03, 'kawara', .03, 1.1)
        lathe(g, (0, .06, .035), [(.095, 0), (.095, .014), (.08, .022), (.065, .012), (.02, .012), (.018, .03), (0, .034)], 'kawara', 'n', 20, 1.25)
        for q in (-1, 1):
            ball(g, (q * .20, -.10, 0), .055, 'kawara', 10)
    # the gables' edges: barge boards, their moulding, a pendant, a row of verge tiles; purlin ends
    for s, y, u in ((-1, YA, 1), (1, YZ, -1)):
        for sd, f in ((1, fs), (-1, bs)):
            o = np.array([XE if sd > 0 else XEB, y, ZE - .07])
            v = f.v
            k = Fr(o, np.cross(v, np.array([0, s * 1.0, 0])), v)          # (n = outwards, along the depth)
            box(k, -.23, -.06, -.04, SL + .02, -.05, 0, 'verge', .008, 1.0, .05, grain=1) if (k.u @ f.n) > 0 else box(k, .06, .23, -.04, SL + .02, -.05, 0, 'verge', .008, 1.0, .05, grain=1)
            sg = 1 if (k.u @ f.n) > 0 else -1
            box(k, *sorted((sg * -.06, sg * -.02)), -.05, SL + .02, -.06, .02, 'timber', .006, 1.25, grain=1)
            for j in range(round(SL / .252)):
                m = Fr(k.w((sg * .055, j * .252 - .03, -.03)), k.u, k.v)
                lathe(m, (0, 0, 0), [(.055, 0), (.057, .004), (.057, .02), (.055, .024), (.055, .27)], 'kawara', 'v', 12, 1.0, .05)
        g = Fr((XR, y, ZR), (u, 0, 0), (0, 0, 1))
        box(g, -.10, .10, -.62, -.12, .0, .035, 'timber', .02, 1.2, taper=1.5)
        lathe(g, (0, -.33, .035), [(.05, 0), (.045, .02), (0, .026)], 'iron', 'n', 6, 1.2)
    for x in (XF + .02, -6.4, XR, -9.1, XB - .02):
        z = ZE + min(XE - x, x - XEB) * TAN - .22
        for y0, y1 in ((YA + .06, Y0 + .05), (Y1 - .05, YZ - .06)):
            box(FLOOR, y0, y1, z - .16, z, x - .06, x + .06, 'timber', .008, 1.1)
    # the eaves: the front boxed in two boards and its gutter (the painting's two bands); the back open, its rafters seen
    f = FRONT
    e0, e1 = XE - XF, 0
    box(f, YA + .03, YZ - .03, 3.03, 3.235, .02, .150, 'eave', .006, 1.0, 0)
    box(f, YA + .03, YZ - .03, 3.225, 3.32, .02, .135, 'post', .002, .6, 0)
    box(f, YA - .02, YZ + .02, 3.312, 3.405, .02, .205, 'edge', .004, 1.0, 0)
    box(f, YA - .02, YZ + .02, 3.310, 3.322, .196, .209, 'edge', .002, 2.6, 0)
    for (fr, a0, a1, c, z) in ((BACK, -YZ - .02, -YA + .02, .24, 3.335),):
        r = .055
        th = np.linspace(math.pi, 2 * math.pi, 9)
        P = np.array([[(x, z + r * math.sin(t), c - r * math.cos(t)) for x in (a0, a1)] for t in th[::-1]])
        grid(fr, P, 'gutter', .95, 0, two=.004)
        for x in (a0, a1):
            box(fr, x - .003, x + .003, z - r * .9, z, c - r * .9, c + r * .9, 'gutter', .002)
        n = 13
        for i in range(n):
            x = a0 + .3 + (a1 - a0 - .6) * i / (n - 1)
            tube(fr, [(x, z + .02, c - .07), (x, z - r - .012, c - .02), (x, z - r - .006, c + .03), (x, z + .004, c + .062)], .006, 'iron', 6, smooth=3)
    for y in np.arange(YA + .25, YZ - .1, .42):
        o = np.array([XEB - .0, 0, ZE - .15])
        k = Fr(o, (0, -1, 0), bs.v)
        box(k, -y - .035, -y + .035, -.02, .62, -.075, .0, 'soffit', .006, 1.0, grain=1)
    # its aerial, a vent, the kitchen's chimney
    group('oden_rooftop')
    a = Fr((-8.25, 23.2, ZE + (-8.25 - XEB) * TAN - .05), (0, 1, 0), (0, 0, 1))
    tube(a, [(0, -.1, 0), (0, 1.55, 0)], .017, 'steel')
    for s in (-1, 1):
        tube(a, [(0, .8, 0), (s * .5, 0, .25)], .003, 'steel', 5)
    tube(a, [(-.55, 1.45, 0), (.55, 1.45, 0)], .011, 'steel')
    for i, x in enumerate(np.linspace(-.52, .52, 9)):
        L = .30 - .02 * i
        tube(a, [(x, 1.45, -L), (x, 1.45, L)], .006, 'steel', 6)
    tube(a, [(0, 1.4, .02), (.03, .7, .03), (.02, 0, .04), (.3, -.2, .25)], .005, 'rubber', 5, smooth=5)
    c = Fr((-9.35, 20.0, 0), (0, 1, 0), (0, 0, 1))
    zz = ZE + (-9.35 - XEB) * TAN
    box(c, -.24, .24, zz - .35, zz + .10, -.26, .26, 'pgrey', .01, .9)
    cyl(c, (0, 0, 0), .13, zz + .08, zz + .75, 'steel', 'v', 20)
    for z in (.2, .45, .68):
        lathe(c, (0, 0, 0), [(.13, zz + z - .012), (.138, zz + z - .006), (.138, zz + z + .006), (.13, zz + z + .012)], 'steel', 'v', 20, .85)
    for q in range(4):
        t = q * math.pi / 2 + .6
        tube(c, [(.11 * math.cos(t), zz + .7, .11 * math.sin(t)), (.12 * math.cos(t), zz + .92, .12 * math.sin(t))], .007, 'iron', 6)
    lathe(c, (0, 0, 0), [(.20, zz + .86), (.21, zz + .87), (.10, zz + .96), (0, zz + .985)], 'pgrey', 'v', 20)


def wood_window(fr, h, nx, ny, mat='door', t=1.0, sill=.07, w=.05, c=0.0, out=.05):
    a0, a1, b0, b1 = h
    frame(fr, a0, a1, b0, b1, w, -.066 if fr is FRONT else -.13, out, mat, t, sill=sill)
    m = .035
    frame(fr, a0 + m, a1 - m, b0 + m, b1 - m, m, c - .035, c, mat, t * 1.05)
    lattice(fr, a0 + m, a1 - m, b0 + m, b1 - m, nx, ny, .018, c - .028, c - .006, mat, t * 1.05)
    quad(fr, a0 + m, a1 - m, b0 + m, b1 - m, c - .03, 'glass')


def shoji(fr, h, nx, ny, t=1.0):
    """a paper screen seen from the room: its bars, a frame, a low board (fr: the wall's own frame, seen from outside)"""
    a0, a1, b0, b1 = h
    c = -.165
    frame(fr, a0, a1, b0, b1, .04, c - .02, c + .03, 'dark_in', 1.4)
    if True:                                                    # what stands on its sill, dark against the paper
        box(fr, a0, a1, b0 - .01, b0 + .012, c + .012, -.03, 'dark_in', .003)
        x = a0 + .08
        while x < a1 - .08:
            if R.random() < .72:
                (bottle if R.random() < .55 else jar)(fr, x, b0 + .012, -.092, mat=R.choice(['gl_brown', 'gl_green'] if False else ['cer_dark', 'gl_green', 'gl_brown', 'cer_blue']), h=R.uniform(.14, .30), r=.036)
            x += R.uniform(.09, .22)
        w_ = (a1 - a0) * .24                                    # a half curtain drawn to one side
        xs = np.linspace(a1 - w_, a1, 15)
        P = np.array([[(x, z, -.062 + .010 * math.sin((x - a1) * 95)) for x in xs] for z in np.linspace(b0 + .02, b1, 5)])
        grid(fr, P, 'cloth', (.75, .55, .45), .1, two=.002)
    lattice(fr, a0, a1, b0, b1, nx, ny, .013, c - .012, c + .009, 'pale')
    m = (a0 + a1) / 2
    box(fr, m - .02, m + .02, b0, b1, c - .016, c + .010, 'pale', .003)


def bottle(fr, a, b, c, mat, h=.30, r=.037, t=1.0, label=None, cap='pl_red'):
    """a bottle: long-necked, high-shouldered or round, its printed label, its cap"""
    label = label or R.choice(['paper', 'paper_w', 'paper_r', 'paper_o', 'paper'])
    kind = R.choice('aaabbcdef')
    k = fr.at(a, b, c, R.uniform(-35, 35))
    lr, seg = r, 16
    if kind == 'a':                                             # long-necked
        P, l0, l1 = [(0, 0), (r * .9, 0), (r, .006), (r, h * .58), (r * .85, h * .66), (r * .36, h * .78), (r * .32, h * .95), (r * .4, h * .96), (r * .4, h * .985)], .20, .44
    elif kind == 'b':                                           # high-shouldered
        P, l0, l1 = [(0, 0), (r * .9, 0), (r, .006), (r, h * .66), (r * .8, h * .74), (r * .42, h * .79), (r * .36, h * .93), (r * .46, h * .94), (r * .46, h * .985)], .30, .54
    elif kind == 'c':                                           # a round flask
        h *= .82
        lr = r * 1.18
        P, l0, l1 = [(0, 0), (r * .8, 0), (r * 1.12, h * .12), (r * 1.18, h * .32), (r * .95, h * .52), (r * .42, h * .68), (r * .34, h * .94), (r * .44, h * .95), (r * .44, h * .985)], .24, .36
    elif kind == 'd':                                           # a slim one
        r *= .80
        lr = r
        P, l0, l1 = [(0, 0), (r * .9, 0), (r, .006), (r * .96, h * .50), (r * .60, h * .70), (r * .40, h * .82), (r * .38, h * .95), (r * .50, h * .96), (r * .50, h * .985)], .14, .34
    elif kind == 'e':                                           # a squat whisky
        h *= .74
        P, l0, l1, seg = [(0, 0), (r * 1.1, 0), (r * 1.15, .006), (r * 1.15, h * .62), (r * 1.0, h * .70), (r * .40, h * .76), (r * .36, h * .90), (r * .52, h * .91), (r * .52, h * .985)], .18, .48, 8
        lr = r * 1.15
    else:                                                       # a waisted one
        P, l0, l1 = [(0, 0), (r * .95, 0), (r, .008), (r * .90, h * .22), (r, h * .44), (r * .92, h * .56), (r * .40, h * .74), (r * .33, h * .94), (r * .43, h * .95), (r * .43, h * .985)], .20, .36
    lathe(k, (0, 0, 0), P, mat, 'v', seg, t, .18)
    cyl(k, (0, 0, 0), r * .46, h * .955, h * 1.012, cap, 'v', 10, .002)
    lathe(k, (0, 0, 0), [(lr * 1.015, h * l0), (lr * 1.015, h * l1)], label, 'v', 14, 1.0, .18)
    ink = 'white' if label == 'paper_r' else 'inkred' if R.random() < .4 else 'ink'
    for q in (l0 + .025, l1 - .03):
        lathe(k, (0, 0, 0), [(lr * 1.025, h * q), (lr * 1.025, h * (q + .015))], ink, 'v', 14)
    text(k, R.choice('酒福鶴泉寿松梅山菊竹雪月花龍'), 0, h * (l0 + l1) / 2, lr * 1.0, min(h * (l1 - l0) * .62, lr * 1.1), ink, 1, .02, lr * .05)


def jar(fr, a, b, c, h=.16, r=.055, mat='cer_blue', t=1.0):
    lathe(fr, (a, b, c), [(0, 0), (r * .7, 0), (r * .95, h * .2), (r, h * .5), (r * .85, h * .8), (r * .6, h * .9), (r * .62, h)], mat, 'v', 14, t)
    cyl(fr, (a, b, c), r * .66, h, h + .014, 'dark_in', 'v', 14)


def bowl(fr, a, b, c, r=.065, h=.055, mat='ceramic', t=1.0, fill=None):
    lathe(fr, (a, b, c), [(0, .004), (r * .45, .004), (r * .45, .0), (r * .5, .008), (r * .85, h * .5), (r, h), (r * .95, h), (r * .8, h * .5), (r * .4, .014), (0, .012)], mat, 'v', 18, t)
    if fill:
        lathe(fr, (a, b, c), [(r * .85, h * .72), (0, h * .74)][::1], fill, 'v', 14)


def strip(fr, a, b, c, s, w=.085, h=.36, mat='paper', ink='ink', t=1.0, roll=0.0):
    """a paper strip of the menu, written downwards"""
    k = fr.at(a, b, c, 0, R.uniform(-3, 3), roll + R.uniform(-1.5, 1.5))
    P = np.array([[(x, y, .006 * math.sin(3 * y / h + 1)) for x in (-w / 2, 0, w / 2)] for y in np.linspace(-h / 2, h / 2, 5)])
    grid(k, P, mat, t, .1, two=.0015)
    sz = min(w * .72, h * .86 / len(s) / 1.08)
    text(k, s, 0, 0, .0065, sz, ink, 1, .018, .0006, vertical=True)
    text(Fr(k.o - k.n * .003, -k.u, k.v), s, 0, 0, .0065, sz, ink, 1, .018, .0006, vertical=True)            # (written on both faces)


def lit_panel(fr, a0, a1, b0, b1, c, tubes, up=False):
    """the red face of a light box: brighter along its tubes, darker at the edges, dusty low and in the corners"""
    A, B_ = np.meshgrid(np.linspace(a0, a1, 40 if a1 - a0 > 1 else 14), np.linspace(b0, b1, 40 if up else 16))
    u, v = (A - a0) / (a1 - a0), (B_ - b0) / (b1 - b0)
    lo, ac = (v, u) if up else (u, v)
    g = sum(np.exp(-((ac - q) / .13) ** 2) for q in tubes) * np.clip(np.minimum(lo, 1 - lo) / .12, 0, 1) ** .6
    e = np.clip(np.minimum(np.minimum(u, 1 - u) * (a1 - a0), np.minimum(v, 1 - v) * (b1 - b0)) / .13, 0, 1) ** .7
    d = vnoise(A * 7, B_ * 5) * .22 + vnoise(A * 31, B_ * 3) * .13
    k = (.46 + .54 * e) * (1.0 - .7 * d) * (.86 + .14 * v)
    C = np.stack([k * (.92 + .22 * g), k * (.70 + 2.3 * g), k * (.55 + .95 * g)], -1)
    grid(fr, np.stack([A, B_, np.full_like(A, c)], -1), 'sign', 1, 0, C=C)


def food(fr, a, b, c, r):
    """a picture of a bowl: rim, broth, pieces, chopsticks"""
    lathe(fr, (a, b, c), [(r, 0), (r * .96, .002), (r * .84, .002)], 'cer_blue', 'n', 22)
    lathe(fr, (a, b, c), [(r * .84, .001), (0, .0015)], 'broth', 'n', 22, 1.3)
    for i, m in enumerate(('daikon', 'egg', 'chikuwa', 'hanpen', 'kombu', 'ganmo')):
        t = i * 1.047 + .3
        lathe(fr, (a + r * .48 * math.cos(t), b + r * .48 * math.sin(t), c + .001), [(r * .30, 0), (r * .24, .002), (0, .003)], m, 'n', 12, 1.15, .15, sy=R.uniform(.7, 1))
    for d in (0, .12):
        tube(fr, [(a - r * 1.1, b + r * (.55 + d), c + .003), (a + r * 1.15, b + r * (.95 + d), c + .003)], r * .025, 'inkred', 4)


_lt = {}


def lt(h, k=1.0):
    """the tint of the material 'lit' which the screen shows as the colour h"""
    if h not in _lt:
        f = lambda q: np.array(kit.display_to_scene([int(q[i:i + 2], 16) / 255 for i in (1, 3, 5)]))
        _lt[h] = f(h) / f('#a0a0a0') * 1.15
        if _lt[h][0] > 1.6 * _lt[h][1]:                         # (the oranges: a touch redder, as measured on the poster)
            _lt[h] = _lt[h] * (1.04, .80, .88)
    return _lt[h] * k


BARS = ((17.985, 18.43), (19.455, 19.885))                     # (the glazing bars of each leaf, in depth)


def al(h, k=1.0):
    """the tint which gives the white materials (tpaper, tceram, tcloth) the colour h"""
    return np.array(hexc(h)) ** 1.12 * k * .80


def room_by_the_street():
    """the part of the room one sees from the street; nothing is stuck to a pane, nothing glows but lamps. From the painting's
    eye (15 degrees off the wall) the door looks at whatever stands across the room at 20.5 m: there, beside the way in, is a
    bottle rack 0.83 m wide; the two windows look at the far wall's corner, 24.3 m: there are a cabinet, a hanging lantern, a
    branch in its vase, paper slips, two cloths, the dish in its stand. Each thing is a solid one at its real size, near the
    place where its like is painted; it is lit by the room's own lamps"""
    px = lambda x, D: (x - CX) * D / F
    pz = lambda y, D: EYE + (CY - y) * D / F

    def slip(E, x0, x1, z1, z0, col, tx, c=.0, ink='ink'):
        """a strip of thick paper pegged on a cord, curling at its foot"""
        w, h = x1 - x0, z1 - z0
        A, B = np.meshgrid(np.linspace(-w / 2, w / 2, 5), np.linspace(-h, 0, 9))
        q = R.uniform(.008, .022)
        k = E.at((x0 + x1) / 2, z1, c, R.uniform(-5, 5), 0, R.uniform(-1.5, 1.5))
        fo = lambda b: .004 * math.sin(b * 23) + q * (b / h) ** 2
        grid(k, np.stack([A, B, .004 * np.sin(B * 23) + q * (B / h) ** 2], -1), 'tpaper', al(col, .78), .05, two=.0012)
        n = len(tx)
        for i, ch in enumerate(tx):
            b = -h * (.10 + .84 * (i + .5) / n)
            text(k, ch, 0, b, fo(b) + .0012, min(w * .70, h * .80 / n), ink, 1, .018, .0006)
        box(k, -.006, .006, -.014, .020, -.006, .010, 'pale', .002)

    # ------------------------------------------------ the rack beside the way in
    group('oden_rack')
    D0, D1 = 20.50, 20.79
    E = Fr((0, D0, 0), (1, 0, 0), (0, 0, 1))                     # (n toward who comes in)
    X0, X1 = -6.03, -5.185
    zs = (PL + .10, .84, 1.314, 1.688, 2.006)
    for x in (X0, X1 - .035):
        for c0, c1 in ((-.035, 0), (D0 - D1, D0 - D1 + .035)):
            box(E, x, x + .035, PL, 2.30, c0, c1, 'dark_in', .005, 1.5, grain=1)
        for z in zs + (2.27,):
            box(E, x + .004, x + .031, z - .05, z - .022, D0 - D1 + .03, -.03, 'dark_in', .003, 1.3)
    for z in zs + (2.285,):
        for i in range(3):
            c = -.002 - i * .096
            box(E, X0 + .002, X1 - .002, z - .022, z, c - .092, c, 'plank_in', .004, 1.2, .14)
    for i in range(7):                                          # its back: boards with a finger's gap
        x = X0 + .006 + i * (X1 - X0 - .012) / 7
        box(E, x + .005, x + (X1 - X0 - .012) / 7 - .005, PL + .05, 2.27, D0 - D1 - .006, D0 - D1 + .006, 'rackb', .003, 1, .22, grain=1)
    W_ = Fr((0, D1 + .006, 0), (-1, 0, 0), (0, 0, 1))           # (its back, toward the windows: dark boards, two ledgers, what is hung there)
    for i in range(6):
        a = -X1 + .004 + i * (X1 - X0 - .008) / 6
        box(W_, a + .002, a + (X1 - X0 - .008) / 6 - .002, PL + .04, 2.285, .002, .016, 'plank_in', .003, .62, .22, grain=1)
    for z in (.95, 2.12):
        box(W_, -X1, -X0, z - .03, z + .03, .016, .034, 'dark_in', .004, 1.0)
    for i in range(6):
        a = -X1 + .09 + i * .132
        tube(W_, [(a, 2.12, .03), (a, 2.112, .075), (a, 2.14, .088)], .007, 'brass', 7)
    A, B = np.meshgrid(np.linspace(-.5, .5, 21), np.linspace(-1, 0, 16))
    for a, w_, h, m in ((-X1 + .17, .30, .72, 'noren_in'), (-X1 + .41, .15, .46, 'cloth')):           # (an apron and a towel)
        sp = .34 + .66 * np.clip(-B / .35, 0, 1) ** .6
        grid(W_, np.stack([a + A * w_ * sp, 2.13 + B * h, .066 + .014 * np.sin(A * 19 + B * 2) * sp + .010 * np.cos(A * 7)], -1), m, 1, .04, two=.003)
    box(W_, -X1 + .545, -X1 + .775, 1.46, 2.02, .016, .024, 'paper_w', .002, .95)                      # (a calendar: its print, its days)
    box(W_, -X1 + .565, -X1 + .755, 1.76, 2.00, .024, .0255, 'tpaper', .001, al('#b8442a'))
    lathe(W_, (-X1 + .685, 1.90, .0255), [(.045, 0), (0, .001)], 'tpaper', 'n', 24, al('#f0c070'), 0)
    flat(W_, [(-X1 + .565, 1.762, .0262), (-X1 + .755, 1.762, .0262), (-X1 + .735, 1.80, .0262), (-X1 + .655, 1.875, .0262), (-X1 + .60, 1.80, .0262)], [(0, 1, 2), (0, 2, 3), (0, 3, 4)], 'noren_in', .8)
    for i in range(28):
        box(W_, -X1 + .575 + (i % 7) * .0262, -X1 + .586 + (i % 7) * .0262, 1.695 - (i // 7) * .05, 1.713 - (i // 7) * .05, .024, .0248, 'inkred' if i % 7 == 0 else 'ink', 0)
    strip(W_, -X1 + .41, 1.42, .045, '準備中', .12, .36, 'paper_o')
    for z in (1.42, 1.79, 2.10, .98):
        tube(E, [(X0 + .02, z, D0 - D1 + .012), (X1 - .02, z, D0 - D1 + .012)], .007, 'pale', 7)
        if z > 1:
            tube(E, [(X0 + .02, z - .035, -.012), (X1 - .02, z - .035, -.012)], .004, 'brass', 6)
    for i, z in enumerate((zs[3], zs[4], 2.285)):               # (a strip lamp under each shelf's front edge)
        q = (0, .13, 0)[i]
        box(E, X0 + .05, X1 - .05, z - .036, z - .022, -.034 - q, -.012 - q, 'pcream', .002)
        box(E, X0 + .06, X1 - .06, z - .040, z - .036, -.030 - q, -.016 - q, 'tube_w', .001, (.34, .18, .07), 0)
        light('oden_l_strip%d' % i, 'AREA', ((X0 + X1) / 2, D0 + (.022, .150, .022)[i], z - .044), (5.0, 1.7, 2.9)[i], (1, .50, .17), .72, .015, aim=((X0 + X1) / 2, D0 + .09, z - .4))
    u = lambda x: px(x, D0 + .08)
    zA, zB, zC = zs[2], zs[3], zs[4]
    gb = lambda x0, x1, z, h, m, c=-.075, **k: bottle(E, (u(x0) + u(x1)) / 2, z, c, m, h, (u(x1) - u(x0)) / 2, **k)

    def pickle(x0, x1, z, h, col, c=-.08):
        """a glass jar, what it holds, its lid and its tie"""
        a, rr = (u(x0) + u(x1)) / 2, (u(x1) - u(x0)) / 2
        lathe(E, (a, z, c), [(0, .004), (rr * .9, .004), (rr * .93, h * .66), (rr * .6, h * .70), (0, h * .70)], 'tceram', 'v', 18, al(col), .05)
        for _ in range(10):
            t_ = R.uniform(0, 6.28)
            ball(E, (a + rr * .80 * math.cos(t_), z + R.uniform(.1, .6) * h, c + rr * .80 * math.sin(t_)), rr * R.uniform(.14, .24), 'tceram', 8, .8, t=al(col, R.uniform(.7, 1.6)))
        lathe(E, (a, z, c), [(0, 0), (rr * .95, 0), (rr, .01), (rr, h * .78), (rr * .82, h * .87), (rr * .82, h * .93)], 'gl_clear', 'v', 20)
        cyl(E, (a, z, c), rr * .90, h * .90, h, 'tceram', 'v', 18, t=al('#8a3020'))
        lathe(E, (a, z, c), [(rr * 1.01, h * .30), (rr * 1.01, h * .56)], 'paper_w', 'v', 18)
        text(E, R.choice(['梅', '漬', '味']), a, z + h * .43, c + rr * 1.0, h * .20, 'inkred', 1, .02, rr * .05)
    # the ledge at the panes' foot: the amber jar, the brown bottle, flasks, bottles
    pickle(423.6, 429.2, zA, .165, '#d8882e')
    gb(431.3, 435.1, zA, .285, 'gl_brown', label='paper')
    jar(E, u(437.6), zA, -.07, .125, .030, 'ceramic')
    lathe(E, (u(440.3), zA, -.085), [(0, 0), (.026, 0), (.033, .05), (.029, .11), (.013, .155), (.013, .175), (.021, .205), (.012, .20)], 'ceramic', 'v', 18)
    gb(444.8, 447.7, zA, .21, 'gl_brown', label='paper_w')
    gb(448.9, 451.4, zA, .265, 'ceramic', label='paper_r')
    gb(451.7, 453.9, zA, .205, 'gl_clear', label='paper')
    lathe(E, (u(455.6), zA, -.08), [(0, 0), (.027, 0), (.035, .05), (.031, .10), (.015, .14), (.015, .155), (.022, .18), (.012, .176)], 'ceramic', 'v', 18, (1, .86, .66))
    gb(457.0, 459.0, zA, .24, 'ceramic', label='paper_r')
    for i in range(9):                                          # a second row behind
        gb(425 + i * 3.9, 427.6 + i * 3.9, zA, R.uniform(.19, .31), R.choice(['gl_brown', 'ceramic', 'gl_clear', 'gl_brown', 'cer_red']), -.205)
    # the next: the red lacquered caddy, cups, a stack of bowls, a dish on its stand, jars
    lathe(E, (u(426.2), zB, -.08), [(0, 0), (.045, 0), (.050, .006), (.050, .19), (.046, .20)], 'tceram', 'v', 22, al('#a82a1c'), 0)
    lathe(E, (u(426.2), zB, -.08), [(.052, .165), (.053, .17), (.053, .235), (.045, .25), (0, .252)], 'tceram', 'v', 22, al('#b8341f'), 0)
    lathe(E, (u(426.2), zB, -.08), [(.0512, .05), (.0512, .13)], 'paper_w', 'v', 22)
    text(E, '茶', u(426.2), zB + .09, -.08 + .0505, .055, 'inkred', 1, .02, .002)
    for i in range(3):
        bowl(E, u(433), zB + i * .030, -.08, .052, .052, ['cer_red', 'ceramic', 'cer_blue'][i])
    for x, h, m in ((437.4, .105, 'cer_red'), (440.4, .13, 'ceramic'), (445.4, .15, 'cer_dark'), (455, .14, 'cer_blue'), (458, .16, 'ceramic')):
        jar(E, u(x), zB, -.09, h, .033, m)
    k = E.at(u(450.8), zB + .135, -.11, 0, -14)
    lathe(k, (0, 0, 0), [(0, -.012), (.05, -.010), (.088, .006), (.090, .009), (.050, -.003), (0, -.005)], 'ceramic', 'n', 28)
    for i in range(7):
        t_ = i * .9
        lathe(k, (.055 * math.cos(t_), .055 * math.sin(t_), .002), [(.014, 0), (0, .002)], 'cer_blue', 'n', 10)
    for q in (-.045, .045):
        tube(E, [(u(450.8) + q, zB, -.06), (u(450.8) + q, zB + .05, -.085), (u(450.8) + q, zB + .01, -.16)], .004, 'dark_in', 5, 1.4)
    for i in range(7):
        gb(425.6 + i * 4.9, 428.2 + i * 4.9, zB, R.uniform(.17, .27), R.choice(['gl_brown', 'gl_green', 'gl_clear']), -.21)
    for i in range(8):
        x, h = 424.8 + i * 4.4 + R.uniform(-.5, .5), R.uniform(.10, .17)
        jar(E, u(x), zC, -.235, h, .036, R.choice(['cer_red', 'cer_dark', 'ceramic', 'cer_blue'])) if i % 2 else gb(x - 1.3, x + 1.3, zC, h + .05, R.choice(['gl_brown', 'gl_green']), -.235)
    for i, (x, h) in enumerate(((430.2, .09), (441.9, .11), (448.4, .10), (453.2, .12))):
        pickle(x - 1.7, x + 1.7, zB, h, ['#c8501e', '#d8a02e', '#8a9a3a', '#c83a22'][i], -.15)
    # the top one: a framed print, wrapped boxes, indigo boxes, a row of cups
    k = E.at(u(426.4), zC + .075, -.07, 0, -9)
    box(k, -.062, .062, -.075, .075, -.008, .006, 'dark_in', .004, 1.5)
    box(k, -.050, .050, -.062, .062, .005, .008, 'tpaper', .001, al('#e8d8c0'))
    box(k, -.036, .036, -.048, .040, .0075, .0095, 'tpaper', .001, al('#b82a1c'))
    text(k, '福', 0, -.004, .0095, .062, 'paper_w', 1.2, .03, .001)
    for x0, x1, h, col in ((430.8, 435.2, .14, '#dc9a44'), (436.8, 440.8, .11, '#d46a28'), (444, 448, .145, '#4a3046'), (449.2, 453.6, .125, '#3a3050'), (454.2, 457.4, .155, '#50303a')):
        box(E, u(x0), u(x1), zC, zC + h, -.19, -.05, 'tpaper', .005, al(col), .05)
        tube(E, [(u(x0) - .001, zC + h * .5, -.049), (u(x1) + .001, zC + h * .5, -.049)], .003, 'rope', 5)
        box(E, (u(x0) + u(x1)) / 2 - .018, (u(x0) + u(x1)) / 2 + .018, zC + h * .2, zC + h * .85, -.050, -.0485, 'paper_w', .001)
    bowl(E, u(458.4), zC, -.08, .035, .05, 'ceramic', (1, .8, .55))
    for i in range(3):                                          # on top: baskets
        lathe(E, (-5.88 + i * .27, 2.285, -.14), [(0, 0), (.085, 0), (.105, .03), (.112, .11), (.104, .112), (.095, .03), (0, .02)], 'rope', 'v', 18, .8, .2)
    for z, n, hh in ((zs[0], 7, .40), (zs[1], 8, .36)):         # below the panes: the big bottles, a crate
        for i in range(n):
            bottle(E, X0 + .085 + i * (X1 - X0 - .15) / (n - 1), z, -.10 - .07 * (i % 2), R.choice(['gl_brown', 'gl_green', 'gl_brown', 'gl_clear']), hh * R.uniform(.88, 1.0), .046)
    for z, top_ in ((zA, .30), (zB, .25), (zC, .20)):           # (against its back: wrapped packets, tea boxes, tins, side by side)
        x = X0 + .045
        while x < X1 - .10:
            w_, h = R.uniform(.070, .135), top_ * R.uniform(.72, 1.04)
            t_ = al(R.choice(['#e8862a', '#f09a38', '#e06a24', '#f0b058', '#d2501e', '#ee9030']), 1.25)
            box(E, x, x + w_, z, z + h, -.276, -.236, 'tpaper', .004, t_, .06)
            box(E, x + w_ * .22, x + w_ * .78, z + h * .30, z + h * .74, -.2362, -.2345, 'tpaper', .001, al(R.choice(['#f0dcb4', '#8a2418', '#f0dcb4', '#3a2a40']), .8))
            x += w_ + R.uniform(.004, .016)
    # the slips of the menu on their cord, across its front
    tube(E, [(X0 + .01, 1.842, .012), (-5.62, 1.834, .016), (X1 - .01, 1.842, .012)], .0025, 'rope', 5, smooth=4)
    for x0, x1, tx, col in ((425.2, 428.2, '酒', '#e8b070'), (438.4, 442.0, '熱燗', '#f08a28'), (444.0, 447.6, '大根', '#f08c2a'), (448.4, 452.2, '玉子', '#f09030'), (453.2, 456.0, '竹輪', '#ee8626'), (456.6, 459.4, '昆布', '#e8a050')):
        slip(E, px(x0, D0), px(x1, D0), 1.832, 1.585, col, tx, .014)
    # its lamp: a small spot on the beam
    k = Fr((-5.60, 19.72, 2.86), (1, 0, 0), (0, 0, 1))
    lathe(k.at(0, -.05, 0, 0, -50), (0, 0, 0), [(.05, -.10), (.052, -.095), (.048, .0), (.02, .03), (0, .032)], 'black', 'v', 20, 1.6)
    ball(k.at(0, -.05, 0, 0, -50), (0, -.07, 0), .034, 'bulb', 12, t=.7)
    light('oden_l_rack', 'SPOT', (-5.60, 19.80, 2.74), 20, (1, .50, .18), .05, aim=(-5.60, 20.5, 1.62), spot=92, blend=.9)

    # ------------------------------------------------ the far wall's corner
    group('oden_corner')
    DW = Y1 - .126
    E = Fr((0, DW, 0), (1, 0, 0), (0, 0, 1))
    u = lambda x, c=.1: px(x, DW - c)
    v = lambda y, c=.1: pz(y, DW - c)
    # a chest of drawers up to the sill, a shelf over it, another higher, on iron brackets
    a0, a1, dz = -5.985, -5.53, .30
    box(E, a0, a1, PL + .05, 1.355, 0, dz - .02, 'dark_in', .006, 1.3)
    box(E, a0 - .02, a1 + .02, 1.355, 1.385, 0, dz, 'plank_in', .006, 1.4)
    for i in range(4):
        z = PL + .09 + i * .245
        box(E, a0 + .02, a1 - .02, z, z + .225, dz - .022, dz - .006, 'plank_in', .005, 1.1, .1)
        lathe(E, ((a0 + a1) / 2, z + .115, dz - .006), [(.022, 0), (.024, .004), (.010, .006), (.008, .016), (.014, .022), (0, .026)], 'brass', 'n', 14)
        for x in (a0 + .03, a1 - .03):
            box(E, x - .010, x + .010, z + .02, z + .205, dz - .007, dz - .003, 'iron', .001)
    for z, d_ in ((v(613.3), .24), (v(594.9), .17), (v(573.0), .17)):
        box(E, a0, a1, z - .026, z, 0, d_, 'plank_in', .005, 1.35)
        for x in (a0 + .05, a1 - .05):
            tube(E, [(x, z - .16, .006), (x, z - .03, .012), (x, z - .03, d_ - .03)], .007, 'iron', 6)
            tube(E, [(x, z - .15, .010), (x, z - .03, d_ - .05)], .005, 'iron', 6)
    # on the top one, two paper lamps (one amber, one orange)
    zt = v(573.0)
    for x0, x1, t_ in ((-5.975, -5.70, (1, .92, .66)), (-5.665, -5.545, (1.05, .58, .30))):
        box(E, x0 + .006, x1 - .006, zt + .012, zt + .135, .035, .135, 'lant_in', .002, t_, 0)
        for x in (x0, x1 - .010):
            for c in (.030, .130):
                box(E, x, x + .010, zt, zt + .148, c, c + .010, 'dark_in', .002, 1.4)
        for z in (zt + .004, zt + .138):
            box(E, x0, x1, z, z + .009, .129, .139, 'dark_in', .002, 1.4)
            for x in (x0, x1 - .009):
                box(E, x, x + .009, z, z + .009, .03, .14, 'dark_in', .002, 1.4)
    # a towel rail, a plum cloth with its frame, a vase with a branch in blossom before it
    zr = v(577.3)
    tube(E, [(a0 + .01, zr, .09), (a1 - .01, zr, .09)], .010, 'ceramic', 9, (.9, .7, .66))
    for x in (a0 + .02, a1 - .02):
        tube(E, [(x, zr, .09), (x, zr - .02, .05), (x, zr - .03, .0)], .008, 'iron', 6)
    zp = v(594.9)
    A, B = np.meshgrid(np.linspace(a0 + .03, a1 - .03, 30), np.linspace(zp + .035, zr - .03, 12))
    grid(E, np.stack([A, B, .030 + .005 * np.sin(A * 52)], -1), 'tcloth', al('#4c2c46'), .03, two=.003)
    for z in (zp + .03, zr - .03):
        tube(E, [(a0 + .015, z, .030), (a1 - .015, z, .030)], .008, 'dark_in', 7, 1.6)
    xv = -5.66
    lathe(E, (xv, zp, .09), [(0, 0), (.026, 0), (.040, .035), (.036, .065), (.016, .095), (.015, .112), (.022, .120), (.014, .116)], 'cer_dark', 'v', 20, 1.6)
    for end, mid_ in (((-.24, .13, .04), (-.10, .15, .02)), ((-.15, .27, .00), (-.05, .18, .03)), ((.06, .25, .05), (.02, .18, .03)), ((-.30, .06, .06), (-.14, .13, .05)), ((-.02, .31, .02), (.0, .2, .0))):
        o = np.array((xv, zp + .11, .09))
        br = catmull(np.array([o, o + mid_, o + end]), 7)
        tube(E, br, [.0045 * (1 - .7 * i / (len(br) - 1)) for i in range(len(br))], 'dark_in', 6, 1.5)
        for i in range(3, len(br)):
            for _ in range(R.choice((1, 2, 2, 3))):
                q = br[i] + np.array([R.gauss(0, .014), R.gauss(0, .012), R.gauss(0, .014)])
                k = Fr(E.w(q), E.u, E.v).at(0, 0, 0, R.uniform(-70, 70), R.uniform(-50, 50), R.uniform(0, 72))
                sz, n = R.uniform(.007, .0115), R.choice((4, 5, 5, 5))
                tt = np.array((1, R.uniform(.72, .9), R.uniform(.74, .9)))
                for p_ in range(n):
                    t_ = p_ * 2 * math.pi / n
                    ball(k, (sz * math.cos(t_), sz * math.sin(t_), .002), sz * .72, 'tpaper', 7, .5, t=tt)
                ball(k, (0, 0, .005), sz * .32, 'pl_yel', 6)
    # three slips under it, on a cord
    zc = v(596.0)
    tube(E, [(a0 + .02, zc + .006, .15), (a1 - .02, zc + .006, .15)], .0025, 'rope', 5)
    for x0, x1, tx, col in ((-5.965, -5.850, '大根', '#f08a2c'), (-5.815, -5.705, '玉子', '#f08e2e'), (-5.670, -5.555, '牛すじ', '#ee8628')):
        slip(E, x0, x1, zc, v(606.8), col, tx, .152)
    # on the ledge: a round paper lamp on its foot, a flask, a cup
    zl = v(613.3)
    lathe(E, (-5.875, zl, .13), [(0, 0), (.035, 0), (.035, .008), (.010, .012), (.010, .02)], 'dark_in', 'v', 16, 1.5)
    ball(E, (-5.875, zl + .085, .13), .068, 'lant_in', 20, .97, t=(1.05, .74, .46))
    for i in range(7):
        z = .066 * math.cos(math.pi * (i + 1) / 8)
        q = math.sqrt(max(0, .0685 ** 2 - z * z))
        lathe(E, (-5.875, zl + .085 + z, .13), [(q, -.001), (q + .0014, 0), (q, .001)], 'pale', 'v', 20, .8)
    lathe(E, (-5.69, zl, .12), [(0, 0), (.027, 0), (.035, .035), (.031, .07), (.013, .105), (.013, .12), (.021, .14), (.012, .136)], 'ceramic', 'v', 18, (1, .84, .76))
    lathe(E, (-5.60, zl, .15), [(0, 0), (.018, 0), (.026, .035), (.023, .035), (.014, .006), (0, .006)], 'cer_blue', 'v', 16)
    for x in (-5.90, -5.77, -5.64):
        bowl(E, x, 1.385, .17, .048, .042, R.choice(['cer_red', 'ceramic', 'cer_blue']))
    # the corner itself: a red cloth on its pole; before it the big round paper lantern from the ceiling, its brown cap
    b0, b1 = -5.50, -5.175
    for z0, z1, col, ph in ((v(589.6), v(571.5), '#b02a1e', 0), (v(615.6), v(590.6), '#5c2014', 1)):
        A, B = np.meshgrid(np.linspace(b0, b1, 34), np.linspace(z0, z1, 12))
        grid(E, np.stack([A, B, .034 + .016 * np.sin(A * 46 + ph) * (.55 + .45 * (z1 - B) / (z1 - z0))], -1), 'tcloth', al(col), .03, two=.003)
        tube(E, [(b0 - .012, z1 + .004, .024), (b1 + .004, z1 + .004, .024)], .009, 'pale', 8, .8)
    zt_, zb_ = v(590.6), v(615.6)
    fz = lambda a, z: .0355 + .016 * math.sin(a * 46 + 1) * (.55 + .45 * (zt_ - z) / (zt_ - zb_))
    for _ in range(230):                                        # (its print: leaves and torn petals in straw and gold)
        a, z, t_ = R.uniform(b0 + .012, b1 - .012), R.uniform(v(615.0), v(591.2)), R.uniform(0, 6.28)
        l_ = R.uniform(.010, .021)
        w_ = l_ * R.uniform(.3, .55)
        O = [(-l_, 0), (-.3 * l_, w_), (.5 * l_, w_ * .8), (l_, 0), (.4 * l_, -w_), (-.4 * l_, -w_ * .8)]
        Q = [(a + x_ * math.cos(t_) - y_ * math.sin(t_), z + x_ * math.sin(t_) + y_ * math.cos(t_)) for x_, y_ in O]
        flat(E, [(x_, y_, fz(x_, y_) + .0006) for x_, y_ in Q], [(0, 5, 1), (1, 5, 4), (1, 4, 2), (2, 4, 3)], 'tcloth', al(R.choice(['#e0a860', '#d89850', '#e8c080', '#c87838'])), .1)
    xl, zl, rl = u(488.1, .40), v(580.4, .40), .128
    L = E.at(xl, zl, .40)
    BALL = [(math.sin(math.pi * i / 16) ** .8, -math.cos(math.pi * i / 16)) for i in range(17)]
    lathe(L, (0, 0, 0), [(a * rl, b * rl * 1.16) for a, b in BALL], 'lant_in', 'v', 32, 1, 0, sharp=179, tz=[np.array((1.0, .66 + .30 * math.sin(math.pi * i / 16), .30 + .36 * math.sin(math.pi * i / 16))) * (.72 + .42 * math.sin(math.pi * i / 16)) for i in range(17)])
    for i in range(1, 12):
        z = -1 + i / 6
        q = np.interp(z, [p[1] for p in BALL], [p[0] for p in BALL])
        lathe(L, (0, z * rl * 1.16, 0), [(q * rl - .001, -.0018), (q * rl + .0016, 0), (q * rl - .001, .0018)], 'pale', 'v', 32, .8)
    for a, b in ((0, .46), (-.13, .38), (.13, .38), (-.27, .24), (.27, .24), (-.17, -.02), (.17, -.02)):        # (its crest, in brown: as painted)
        q = np.interp(b, [p[1] for p in BALL], [p[0] for p in BALL])
        z = math.sqrt(max(0, q * q - a * a)) * rl
        k = L.at(a * rl, b * rl * 1.16, z + .001, math.degrees(math.asin(a / q)))
        box(k, -.010, .010, -.008, .008, -.002, .002, 'tpaper', .001, al('#7a3414'))
    for s_ in (-1, 1):
        cyl(L, (0, s_ * rl * 1.15, 0), rl * .42, -.012, .012, 'dark_in', 'v', 20, t=1.5)
    lathe(L, (0, rl * 1.16 + .012, 0), [(rl * .74, 0), (rl * .5, .022), (rl * .2, .05), (0, .055)], 'dark_in', 'v', 20, 1.8)
    tube(L, [(0, rl * 1.16 + .06, 0), (0, 2.97 - zl, 0)], .004, 'rubber', 5)
    light('oden_l_bigl', 'POINT', tuple(L.w((.0, -.10, .24))), 9, (1, .55, .28), .10)
    # the dish of the day, in wax on its tilted stand, on a small table with a box of straw tea
    zd = 1.385
    box(E, b0, b1, PL, zd - .03, .02, .27, 'dark_in', .006, 1.3)
    box(E, b0 - .012, b1 + .004, zd - .03, zd, .0, .29, 'plank_in', .005, 1.4)
    k = E.at(u(489.6, .17), v(605.6, .17), .165, 0, -34)
    lathe(k, (0, 0, 0), [(0, -.034), (.060, -.034), (.064, -.028), (.102, .004), (.122, .010), (.124, .014), (.100, .009), (.060, -.020), (0, -.022)], 'tceram', 'n', 34, al('#d87c44'), 0)
    lathe(k, (0, 0, 0), [(.088, -.004), (0, -.002)], 'tceram', 'n', 26, al('#c83c1c'), 0)
    for a, b, q, m in ((-.035, .030, .026, 'egg'), (.030, .034, .024, 'daikon'), (.004, -.026, .028, 'daikon'), (-.048, -.022, .018, 'ganmo'), (.050, -.018, .021, 'egg'), (.0, .058, .016, 'ganmo')):
        ball(k, (a, b, .004), q, m, 14, .85)
    lathe(k, (-.018, .004, .006), [(.018, -.02), (.018, .024), (.009, .024), (.009, -.02)], 'chikuwa', 'u', 12)
    tube(k, [(-.10, .05, .016), (.13, .088, .030)], .0032, 'dark_in', 5, 1.5)
    for q in (-.05, .05):
        tube(E, [(u(489.6, .17) + q, zd, .24), (u(489.6, .17) + q, zd + .11, .13), (u(489.6, .17) + q, zd, .09)], .005, 'dark_in', 6, 1.4)
    box(E, u(485.6, .24), u(492.2, .24), zd, zd + .030, .245, .285, 'tpaper', .003, al('#d8a060'))
    for x, a in ((-5.78, -3), (-5.34, 3)):                      # two tin spots on the beam light this corner
        k = Fr((x, 23.18, 2.86), (1, 0, 0), (0, 0, 1)).at(0, -.05, 0, 0, -52)
        lathe(k, (0, 0, 0), [(.05, -.10), (.052, -.095), (.048, .0), (.02, .03), (0, .032)], 'black', 'v', 20, 1.6)
        ball(k, (0, -.07, 0), .034, 'bulb', 12, t=.7)
        light('oden_l_corner_%d' % int(-x * 100), 'SPOT', (x, 23.28, 2.74), 62, (1, .49, .19), .05, aim=(x, 24.35, 1.86), spot=84, blend=.9)

    # the windows' inner ledge, low things on it only
    group('oden_ledge')
    f = FRONT
    box(f, WIN1[0] - .03, WIN2[1] + .03, WIN1[2] - .05, WIN1[2] - .018, -.30, -.10, 'plank_in', .006, 1.3)
    for i, x in enumerate((20.95, 21.55, 21.72, 22.55, 23.1)):
        if i in (0, 3):
            lathe(f, (x, WIN1[2] - .018, -.20), [(0, 0), (.030, 0), (.036, .005), (.042, .045), (.037, .047), (.030, .012), (0, .012)], 'cer_blue', 'v', 16)
            for _ in range(9):
                ball(f, (x + R.gauss(0, .014), WIN1[2] + .030 + R.uniform(0, .018), -.20 + R.gauss(0, .014)), .012, 'leaf', 7, t=R.uniform(.7, 1.3))
        else:
            bowl(f, x, WIN1[2] - .018, -.20, .036, .040, R.choice(['ceramic', 'cer_red']))


def painted_side():
    """all that hangs on the front"""
    f = FRONT
    group('oden_door')
    a0, a1, b0, b1 = DOOR
    zt = 2.20
    box(f, a0 - .02, a1 + .02, PL - .02, PL + .035, -.14, .050, 'stone', .005, (1.1, 1.1, 1.6), 0)               # the threshold
    for i in (-.07, -.03):
        box(f, a0, a1, PL + .033, PL + .043, i + .038, i + .046, 'brass', .002)
    frame(f, a0, a1, PL + .04, b1, .055, -.075, .045, 'door', 1.0, sill=0)
    box(f, a0, a1, zt, zt + .08, -.075, .05, 'door', .008, 1.1)
    # over the doors: closed boards, dark plum, nothing behind
    planks(Fr(f.w((0, 0, -.045)), -f.u, f.v), -a1, -a0, zt + .08, b1, [], 'plank_in', .14, .0, .018, 1, .12)
    box(f, a0, a1, zt + .08, b1, -.045, -.035, 'black', .001, .4)
    planks(f, a0, a1, zt + .08, b1, [], 'plum', .118, -.035, -.012, .95, .12, gap=.003)
    for z in (zt + .10, (zt + .08 + b1) / 2, b1 - .03):         # (the transom's rails and its uprights)
        box(f, a0, a1, z - .020, z + .020, -.012, .010, 'plum', .004, .95)
    for i in range(7):
        x = a0 + (i + .5) * (a1 - a0) / 7
        box(f, x - .013, x + .013, zt + .10, b1 - .03, -.012, .004, 'plum', .003, .95)
    # two sliding leaves
    mid = (a0 + a1) / 2 + .02
    for (l0, l1, c) in ((mid - .04, a1, -.058), (a0, mid + .04, -.012)):
        zb, zl = PL + .045, 1.30
        for x0, x1 in ((l0, l0 + .075), (l1 - .075, l1)):
            box(f, x0, x1, zb, zt, c, c + .04, 'door', .006, 1.0, .06, foot=(.5, .75), grain=1)
        for z0, z1 in ((zb, zb + .13), (zl - .05, zl + .035), (zt - .07, zt)):
            box(f, l0 + .075, l1 - .075, z0, z1, c + .002, c + .037, 'door', .006, 1.05, .06)
        x0, x1 = l0 + .075, l1 - .075
        planks(f, x0, x1, zb + .13, zl - .05, [], 'door_d', .105, c + .008, c + .0205, 1.10, .17, gap=.004, foot=(.4, .75))
        box(f, x0, x1, zb + .13, zb + .185, c + .018, c + .031, 'door', .005, .92, .06)                          # (the kick rail)
        screws(f, [(x_, zb + .158) for x_ in np.linspace(x0 + .05, x1 - .05, 6)], c + .031, .005, 'brass')
        m = (x0 + x1) / 2
        box(f, m - .03, m + .03, zb + .13, zl - .05, c + .006, c + .033, 'door', .005, 1.0, grain=1)
        for x in BARS[0 if l0 < a0 + .1 else 1]:
            box(f, x - .019, x + .019, zl + .035, zt - .07, c + .010, c + .021, 'door_d', .003, 1.1, grain=1)
        for z in (1.663, 1.945):                                # (the painting's rails)
            box(f, x0, x1, z - .017, z + .017, c + .010, c + .022, 'door_d', .003, 1.1)
        quad(f, x0, x1, zl + .035, zt - .07, c + .008, 'glass')
    hx = mid - .02                                              # the pulls, at the meeting stiles
    for x, c in ((hx + .10, -.018), (hx - .012, .028)):
        lathe(f, (x, 1.12, c), [(.0, -.004), (.020, -.004), (.024, .004), (.032, .006), (.034, 0)], 'brass', 'n', 18)
        lathe(f, (x, .98, c), [(.010, 0), (.010, .004), (0, .005)], 'brass', 'n', 10)
    # the side tablets
    for x, s, z, h in ((a0 - .02, '酒と肴', 2.39, .46), (a1 + .065, '営業中', 2.36, .28)):
        w_ = .055
        box(f, x - w_, x + w_, z - h / 2, z + h / 2, .062, .074, 'dark_in', .004, .8)
        text(f, s, x, z, .074, h * .27, 'mauve', 1.25, .012, .0015, True)
        screws(f, [(x, z + h / 2 - .015), (x, z - h / 2 + .015)], .074, .005, 'iron')

    # -- the noren: a rod in two brackets, five loops a panel, four panels in folds, the letters painted on the cloth
    group('oden_noren')
    n0, n1, zt, zb = 17.68, 19.62, 2.885, 2.112
    c0 = .135
    tube(f, [(n0 - .14, zt, c0), (n1 + .14, zt, c0)], .014, 'dark_in', 10, 1.4)
    for x in (n0 - .15, n1 + .15):
        ball(f, (x, zt, c0), .022, 'brass', 10)
        tube(f, [(x + (.05 if x < n0 else -.05), zt - .05, .05), (x + (.05 if x < n0 else -.05), zt - .03, c0), (x + (.05 if x < n0 else -.05), zt, c0 + .022)], .008, 'iron', 6, smooth=3)
    NP = 5
    pw = (n1 - n0) / NP

    def surf(a, b):
        t = np.clip((zt - b) / (zt - zb), 0, 1.05)
        i = min(NP - 1, max(0, int((a - n0) / pw)))
        q = (a - n0 - i * pw) / pw
        return c0 + (.0105 * math.sin((a - n0) * 15.5 + 1.2 * t) + .0042 * math.sin((a - n0) * 41 + .8 * t)) * (.45 + .55 * t) + .010 * t * math.sin(i * 2.1 + .5)
    sq = lambda b: 1 - .085 * np.clip((b - zb) / (zt - zb), 0, 1) ** .8                                     # (the cloth is gathered at the top)
    nar = lambda a, b: (n0 + n1) / 2 + .01 + (a - (n0 + n1) / 2) * sq(b)
    onto = lambda a, b: surf((n0 + n1) / 2 + (a - .01 - (n0 + n1) / 2) / sq(b), b)
    for i in range(NP):
        aa = np.linspace(n0 + i * pw + .0015, n0 + (i + 1) * pw - .0015, 26)
        bb = np.linspace(zb + .020 * math.sin(i * 2.3 + .6), zt - .055, 16)
        P = np.array([[(nar(a, b) + (.5 - (a - aa[0]) / pw) * .020 * ((zt - b) / (zt - zb)) ** 2, b - (.018 * math.sin((a - aa[0]) / pw * math.pi) * (.5 + (i * 37 % 5) / 4) + .020 * math.sin((a - n0) * 17.5 + 1.2)) * (zt - b) / (zt - zb), surf(a, b)) for a in aa] for b in bb])
        C = np.ones((16, 26, 3))
        for r_ in range(16):
            for q in range(26):
                fold = (surf(aa[q], bb[r_]) - c0) / .021
                C[r_, q] = np.array([1.0, .95, .95]) * (.86 + .66 * fold) * (.32 + 1.85 * math.exp(-(((aa[q] - 18.50) / .44) ** 2 + ((bb[r_] - 2.66) / .46) ** 2)))
                if r_ in (0, 1) or q in (0, 1, 24, 25):         # (hems: the cloth is double there)
                    C[r_, q] *= .66
        grid(f, P, 'noren', 1, 0, two=.003, C=C)
        for zz in (zb + .045, zt - .075):                       # their stitches
            for a in np.arange(aa[1], aa[-2], .034):
                box(f, a, a + .018, zz, zz + .004, surf(a, zz) + .001, surf(a, zz) + .004, 'pink', 0, .45)
    # its head: a band of older cloth, dusty pink, in uneven tabs over the rod
    tabs, x = [], n0 + .17
    for w_, g_ in ((.20, .055), (.33, .085), (.17, .070), (.29, .10), (.19, .060), (.16, 0)):
        tabs.append((x, x + w_))
        x += w_ + g_
    for x0, x1 in tabs:
        A = np.linspace(x0, x1, 9)
        P = np.array([[(a, z, c0 + d_ + .004 * math.sin(a * 41)) for a in A] for z, d_ in ((zt - .085, .010), (zt - .03, .016), (zt + .004, .020), (zt + .022, .004), (zt + .018, -.014), (zt - .06, -.018))])
        C = np.array([[np.array([1.0, .95, .95]) * (.62 + .7 * vnoise(a * 13, q_ * 2.3)) for a in A] for q_ in range(6)])
        grid(f, P, 'header', 1, 0, two=.002, C=C)
    kana(f, 'おでん', n0 + .07, 2.185, .56, .47, .075, 'pink', .95, 1.3, onto, .0115, worn=.45)
    kana(f, 'おでん', n0 + .07, 2.185, .56, .47, .075, 'pink', .5, 1.3, onto, -.0145)
    # -- the lamp over it: a brass gooseneck, its shade tipped to the cloth
    group('oden_lamps')
    o = np.array(f.w((18.31, 3.03, .265)))
    nn = np.array([.10, -.58, -.82])
    nn /= np.linalg.norm(nn)
    u_ = np.cross((0, 0, 1.0), nn)
    u_ = u_ / np.linalg.norm(u_) + np.array([0, 0, -.30])
    g = Fr(o, u_ - nn * (u_ @ nn), np.cross(nn, u_ - nn * (u_ @ nn)))          # (n: out of its mouth, down the street and to the ground)
    lathe(g, (0, 0, 0), [(.0, -.075), (.03, -.073), (.066, -.045), (.098, .004), (.108, .020), (.104, .022), (.088, .004)], 'black', 'n', 28, 1.9)
    lathe(g, (0, 0, 0), [(.085, .003), (.055, .001), (.03, .002), (0, .003)], 'lit', 'n', 28, 1, 0, tz=[lt('#c8401e', 1.9), lt('#dc7040', 2.1), lt('#f0c090', 2.6), lt('#f8dcb0', 3.0)])
    bk = f.at(18.36, 3.14, .165)
    box(bk, -.045, .045, -.035, .035, 0, .012, 'black', .003, 1.6)
    screws(bk, [(-.03, 0), (.03, 0)], .012, .007, 'iron')
    tube(f, [(18.36, 3.14, .17), (18.36, 3.155, .22), (18.345, 3.13, .262), tuple((o - nn * .05 - f.o) @ f.M.T)], .009, 'black', 8, 1.8, smooth=6)
    Q = np.array([(17.60, 3.06, .07), (20.02, 3.06, .07), (20.34, 2.935, .17), (17.60, 2.935, .17)])       # (the hood)
    flat(f, Q, [(3, 2, 1), (3, 1, 0)], 'black', .8)
    flat(f, Q - (0, .004, .004), [(1, 2, 3), (0, 1, 3)], 'black', .6)
    flat(f, np.array([(20.02, 3.06, .07), (20.34, 2.935, .17), (20.10, 2.95, .06)]), [(0, 2, 1), (0, 1, 2)], 'black', .6)
    tube(f, [(17.60, 2.935, .17), (20.34, 2.935, .17)], .005, 'black', 6, 1.2)
    for x in (17.75, 18.75, 19.75):
        tube(f, [(x, 2.80, .06), (x, 2.945, .155)], .006, 'black', 6)
    light('oden_l_noren', 'SPOT', tuple(f.w((18.31, 2.97, .27))), .5, (1, .55, .32), .05, aim=tuple(f.w((18.6, 2.2, .10))), spot=130, blend=.9)

    for y, e_ in ((17.66, 1.1), (19.74, 1.5)):                       # (its red on the boards and posts beside it)
        light('oden_l_noren_e%d' % int(y * 10), 'AREA', tuple(f.w((y, 2.50, .16))), e_, (1, .10, .045), .25, .8, aim=tuple(f.w((y + (-.25 if y < 18 else .25), 2.45, -.05))))
    light('oden_l_noren_t', 'AREA', tuple(f.w((18.65, 2.80, .22))), 2.0, (1, .15, .08), 1.6, .1, aim=tuple(f.w((18.65, 3.1, .05))))
    light('oden_l_noren_s', 'AREA', tuple(f.w((18.7, 2.45, .24))), 6, (1, .32, .30), 1.9, .6, aim=tuple(f.w((18.7, 1.6, 1.6))))       # (the lit cloth on all that is near it)
    light('oden_l_noren_w', 'AREA', tuple(f.w((18.7, 2.08, .14))), 7, (1, .22, .12), 2.0, .12, aim=tuple(f.w((18.7, .3, .20))))
    for y, w_ in ((19.0, 2.6), (22.3, 2.4)):                     # what the panes throw on the pavement
        light('oden_l_pane%d' % int(y), 'AREA', tuple(f.w((y, 1.75, .10))), 18 if y < 20 else 42, (1, .36, .13), w_, .6, aim=tuple(f.w((y, 0, 1.25))))
    light('oden_l_corner', 'AREA', (-4.55, 20.9, 2.3), 300, (1, .25, .11), .9, 4.2, aim=(-3.75, 20.2, 0))
    light('oden_l_cool', 'AREA', tuple(f.w((19.6, 1.5, 3.2))), 8, (.42, .46, 1), 5, 1.6, aim=tuple(f.w((19.8, .8, 0))))
    light('oden_l_spill', 'AREA', tuple(f.w((19.4, 1.9, .30))), 5, (1, .30, .16), 2.8, .3, aim=tuple(f.w((19.8, 0, 1.5))))
    # -- the two windows and their red lamps
    group('oden_windows')
    for h, nx in ((WIN1, 2), (WIN2, 2)):
        wood_window(f, h, 1, 1, 'door', .95, .045, .04, .022, .030)
    f = FRONT
    group('oden_lamps')
    for x in (21.02, 22.78):
        z = 2.57
        g = f.at(x, z, .165)
        tube(f, [(x, z + .16, .05), (x, z + .20, .10), (x, z + .235, .165)], .008, 'iron', 7, smooth=4)
        box(f, x - .03, x + .03, z + .11, z + .21, .045, .06, 'iron', .004)
        lathe(g, (0, 0, 0), [(.094, 0), (.098, .004), (.090, .02), (.055, .06), (.042, .12), (.036, .19), (0, .195)], 'pred', 'v', 20, 1.25)
        lathe(g, (0, 0, 0), [(0, .05), (.045, .05), (.088, .006)], 'bulb', 'v', 20, .16)
        cyl(g, (0, 0, 0), .027, .19, .26, 'white', 'v', 14)
        ball(g, (0, .265, 0), .024, 'white', 12)
        ball(g, (0, .028, 0), .036, 'bulb', 12, t=.6)
        light('oden_l_red%d' % int(x), 'SPOT', tuple(g.w((0, .0, -.03))), 40, (1, .60, .32), .03, aim=tuple(g.w((0, -1, -.19))), spot=104, blend=.35)

    # -- the big paper lantern at the eave's near corner
    group('oden_lantern')
    k = f.at(16.06, 2.435, -4.845 - XF)
    r = .141
    prof = []
    for i in range(105):
        t = i / 104
        z = -.185 + .37 * t
        rr = r * math.sqrt(max(0, 1 - (abs(z) / .215) ** 2.6))
        prof.append((rr + .0062 * abs(math.sin(t * 13 * math.pi)) ** .7, z))
    tz = [np.array((1.0, .60 + .5 * math.sin(math.pi * i / 104), .5 + .5 * math.sin(math.pi * i / 104))) * (.55 + .46 * math.sin(math.pi * i / 104)) * (.70 + .36 * abs(math.sin(i / 104 * 13 * math.pi))) for i in range(105)]
    lathe(k, (0, 0, 0), prof, 'lantern', 'v', 32, 1, 0, tz=tz, sharp=179)
    for s in (-1, 1):
        lathe(k, (0, 0, 0), [(0, s * .180), (.088, s * .180), (.092, s * .192), (.092, s * .212), (.080, s * .216), (0, s * .216)][::s], 'ink', 'v', 26, 1.6)
    for thc in (205, 25):                                       # おでん, brushed down its paper, toward us and away
        for i, ch in enumerate('おでん'):
            for j, q in enumerate(brush(ch, -.055, .045 - i * .108, .11, .10, 1.55, 9)):
                P = np.zeros(q.shape[:2] + (3,))
                for a_ in range(q.shape[0]):
                    for b_ in range(2):
                        x, z = q[a_, b_]
                        rr = r * math.sqrt(max(0, 1 - (abs(z) / .215) ** 2.6)) + .0072 + .0002 * j
                        th = math.radians(thc) - x / r
                        P[a_, b_] = (rr * math.cos(th), z, rr * math.sin(th))
                grid(k, P, 'ink', .7, 0)
                grid(k, P[:, ::-1], 'ink', .7, 0)
    tube(k, [(0, .21, 0), (0, .62, 0)], .005, 'rope', 6)
    lathe(k, (0, .27, 0), [(.012, -.012), (.018, 0), (.012, .012)], 'brass', 'v', 10)
    box(f, 15.86, 16.35, 3.035, 3.075, .19, .245, 'timber', .006, 1.2)
    box(f, 16.32, 16.36, 3.0, 3.07, .0, .24, 'timber', .006, 1.2)
    light('oden_l_lantern', 'POINT', tuple(k.w((0, 0, 0.0))), 0, (1, .3, .14), .14)
    light('oden_l_lantern2', 'POINT', tuple(k.w((.0, -.02, .26))), 8, (1, .3, .14), .10)
    light('oden_l_lantern3', 'POINT', tuple(k.w((-.05, -.3, -.02))), 12, (1, .26, .11), .10)

    # -- the light box on the roof's edge
    group('oden_sign')
    s0, s1, z0, z1, c0, c1 = 20.62, 23.30, 3.415, 4.19, .225, .325
    box(f, s0, s1, z0, z1, c0, c1 - .012, 'casing', .008, 1.1, 0)
    q = .045
    frame(f, s0 + q, s1 - q, z0 + q, z1 - q, q, c0 - .004, c1, 'casing', 1.15)
    lit_panel(f, s0 + q, s1 - q, z0 + q, z1 - q, c1 - .008, (.27, .73))
    kana(f, 'おでん', s0 + .13, z0 + .115, .76, .54, .07, 'inkblack', 1, 1.42, None, c1 - .006)
    screws(f, [(x, z) for x in np.linspace(s0 + .1, s1 - .1, 6) for z in (z0 + .022, z1 - .022)], c1, .008)
    for x in (s0 - .002, s1 + .002):                            # (folded ends: a seam, rivets, a little rust under them)
        k = Fr(f.w((x, 0, 0)), -f.n if x < s1 else f.n, f.v)
        q0, q1 = (-c1, -c0) if x < s1 else (c0, c1)
        box(k, q0 + .008, q1 - .008, z0 + .02, z1 - .02, 0, .004, 'casing', .002, 1)
        box(k, (q0 + q1) / 2 - .004, (q0 + q1) / 2 + .004, z0 + .01, z1 - .01, .003, .007, 'casing', .001, 1.5)
        screws(k, [(a_, z) for a_ in (q0 + .018, q1 - .018) for z in np.linspace(z0 + .06, z1 - .06, 7)], .004, .005)
        drips(k, q0 + .015, q1 - .015, z1 - .06, .0045, 4, .12)
    for z in (z0 + .002, z1 - .002):
        for x in np.linspace(s0 + .45, s1 - .45, 4):
            box(f, x - .004, x + .004, z - .004, z + .004, c0, c1, 'casing', .001, 1.5)
    for i in range(7):
        x = s0 + .25 + i * .36
        box(f, x - .06, x + .06, z0 + .05, z0 + .058, c0 - .003, c0 + .001, 'iron', .001)
    b = Fr(f.w((0, 0, c0)), -f.u, f.v)                          # its back: a service hatch, the cable, the struts to the roof
    box(b, -s1 + .3, -s0 - 1.3, z0 + .15, z1 - .15, 0, .012, 'pviolet', .004, .85)
    screws(b, [(x, z) for x in (-s1 + .34, -s0 - 1.34) for z in (z0 + .19, z1 - .19)], .012)
    box(b, -s0 - .9, -s0 - .55, z0 + .2, z0 + .42, 0, .09, 'pgrey', .008)
    tube(b, [(-s0 - .7, z0 + .2, .05), (-s0 - .72, z0 + .05, .10), (-s0 - .5, z0 + .12, .35), (-s0 - .4, z0 + .35, .62)], .009, 'rubber', 6, smooth=5)
    for x in (s0 + .22, (s0 + s1) / 2, s1 - .22):
        tube(b, [(-x, z1 - .12, .0), (-x, ZE + .55 * TAN + .12, .55 + .14)], .015, 'iron', 7)
        tube(b, [(-x, z0 + .10, .0), (-x, z0 + .10, .12), (-x, ZE + .55 * TAN + .10, .55 + .14)], .015, 'iron', 7)
        k = Fr((XE - .52, x, ZE + .52 * TAN), (0, 1, 0), (-CT, 0, ST))
        box(k, -.06, .06, -.07, .07, .02, .05, 'casing', .004, .9)
    for x in (s0 + .5, (s0 + s1) / 2, s1 - .5):                  # (what spills on the tiles behind and on the eave under it)
        light('oden_l_sign_u%d' % int(x * 10), 'POINT', tuple(f.w((x, z0 - .12, c1 + .10))), 2.5, (1, .25, .12), .08)
    light('oden_l_sign', 'AREA', tuple(f.w(((s0 + s1) / 2, 3.78, c1 + .05))), 14, (1, .22, .12), 2.4, .6, aim=tuple(f.w(((s0 + s1) / 2, 3.6, 3))))


def alcove():
    n = NEAR
    group('oden_alcove')
    # its floor is the pavement itself, which climbs 12 cm from the kerb to the shop's foot (a fall for the rain)
    # the bench: a slatted seat and back, its legs, bolts
    group('oden_bench')
    zf = AP
    bx0, bx1 = -6.93, -5.285
    yb, yf = 15.99, 15.50
    B = Fr((0, 0, zf), (1, 0, 0), (0, 0, 1))
    bz = lambda y: -y
    for x in (bx0 + .035, (bx0 + bx1) / 2, bx1 - .035):
        box(B, x - .035, x + .035, 0, .37, bz(yf + .065), bz(yf), 'bench', .007, 1, .08, foot=(.12, .6))
        box(B, x - .035, x + .035, 0, .76, bz(yb), bz(yb - .055), 'bench', .007, 1, .08, foot=(.12, .6))
        box(B, x - .028, x + .028, .30, .365, bz(yb), bz(yf + .01), 'bench', .005, .9)
        box(B, x - .02, x + .02, .10, .14, bz(yb), bz(yf + .03), 'bench', .004, .85)
    for i in range(4):
        y = yf - .02 + i * .118
        box(B, bx0 - .02, bx1 + .02, .368, .396, bz(y + .108), bz(y), 'bench', .007, 1.12, .14, 1.6)
        screws(Fr(B.w((0, .396, 0)), B.u, (0, 1, 0)), [(x, y + dy) for x in (bx0 + .035, (bx0 + bx1) / 2, bx1 - .035) for dy in (.03, .08)], 0, .007, 'brass')
    for i, z in enumerate((.50, .655)):
        box(B, bx0 - .02, bx1 + .02, z - .045, z + .05, bz(yb - .055), bz(yb - .078), 'bench', .008, 1.05, .1, 1.6)
        screws(B, [(x, z + d) for x in (bx0 + .035, (bx0 + bx1) / 2, bx1 - .035) for d in (-.02, .025)], bz(yb - .078), .007, 'brass')
    box(B, bx0, bx1, .115, .15, bz(yf + .05), bz(yf + .02), 'bench', .005, .9)
    c = Fr(B.w((-6.45, .396, bz(15.72))), (1, 0, 0), (0, 0, 1)).at(0, 0, 0, 8)                    # a cushion left on it
    lathe(c, (0, 0, 0), [(0, 0), (.17, .0), (.195, .02), (.17, .045), (.05, .04), (0, .035)], 'cushion', 'v', 4 * 7, 1)
    # a folded paper on the seat
    c = Fr(B.w((-6.02, .397, bz(15.70))), (1, 0, 0), (0, 0, 1)).at(0, 0, 0, -14)
    box(c, -.12, .12, 0, .012, -.085, .085, 'paper_w', .003, .9)
    for i in range(5):
        box(c, -.1, .1 if i else .02, .012, .0125, .06 - i * .028, .068 - i * .028, 'ink', 0, 1.5)

    # the wall lamp over it
    group('oden_lamps')
    L = n.at(-5.560, 1.790, .125)                                # (a flat enamelled disc close to the wall, its arm behind it)
    tube(n, [(-5.56, 1.80, .0), (-5.56, 1.80, .12)], .010, 'black', 8)
    cyl(n, (-5.56, 1.93, 0), .038, 0, .014, 'black', 'n', 18, 1.8)
    tube(n, [(-5.56, 1.93, .01), (-5.56, 1.955, .06), (-5.56, 1.93, .115), (-5.56, 1.82, .125)], .009, 'black', 9, 1.8, smooth=6)
    lathe(L, (0, 0, 0), [(.090, -.006), (.093, -.002), (.088, .004), (.045, .022), (.018, .030), (0, .031)], 'black', 'v', 28, 1.8)
    lathe(L, (0, 0, 0), [(.088, -.004), (.05, -.010), (0, -.013)], 'lit', 'v', 28, 1, 0, tz=[lt('#c89a78', 3), lt('#e8c49a', 4), lt('#f0d8b0', 4.5)])
    light('oden_l_bench', 'SPOT', tuple(L.w((0, -.03, .01))), 15, (1, .62, .42), .09, aim=tuple(L.w((0.0, -1, -.05))), spot=172, blend=1)

    light('oden_l_bench2', 'POINT', tuple(L.w((0, -.10, .30))), 5.0, (1, .60, .40), .10)

    B_l = n.at(-6.72, 2.50, .42)                                # a bare bulb on its flex under the tiled roof, for the bench's far end
    cyl(B_l, (0, 0, 0), .020, .0, .05, 'black', 'v', 12)
    ball(B_l, (0, -.030, 0), .034, 'bulb', 14, 1.15, t=.55)
    tube(B_l, [(0, .05, 0), (.01, .12, 0), (0, .20, 0)], .004, 'rubber', 5)
    light('oden_l_canopy', 'POINT', tuple(B_l.w((0, -.09, 0))), 62, (1, .58, .32), .05)
    # the roses in their blue pot, a second one, an ash tray, an umbrella stand
    group('oden_plants')
    p = Fr((-5.095, 15.72, zf + .0), (1, 0, 0), (0, 0, 1))
    plant(p, .088, .20, 'pot', 52, .27, 'petal', 1.1)
    p = Fr((-7.25, 15.75, zf), (1, 0, 0), (0, 0, 1))
    plant(p, .15, .27, 'cer_dark', 16, .5, 'petal2')
    p = Fr((-7.70, 15.80, zf), (1, 0, 0), (0, 0, 1))
    plant(p, .10, .18, 'cer_blue', 9, .3, None)
    u = Fr((-8.08, 15.85, zf), (1, 0, 0), (0, 0, 1))
    lathe(u, (0, 0, 0), [(0, 0), (.12, 0), (.125, .01), (.125, .48), (.115, .485), (.112, .02), (0, .02)], 'pgreen', 'v', 20)
    for i, (m, a) in enumerate((('pl_red', 10), ('pl_blue', -8), ('white', 3))):
        q = u.at(-.04 + .04 * i, .03, .02 * i, 40 * i, 0, a)
        lathe(q, (0, 0, 0), [(.004, 0), (.03, .12), (.022, .55), (.010, .60), (.008, .74)], m, 'v', 8)
        tube(q, [(0, .72, 0), (0, .80, 0), (.03, .84, 0), (.06, .80, 0)], .008, 'dark_in', 6, smooth=4)

    # posters and the menu board on the plaster
    group('oden_alcove')
    # the far panels: enamel plates gone rusty, a conduit and its box, a bamboo ladder on two hooks, a straw rope, a tap's iron bracket
    for x, z, w_, h_, tx, m_, i_ in ((-8.66, 2.42, .15, .22, '味噌', 'pl_red', 'white'), (-8.30, 2.46, .16, .16, '塩', 'pl_blue', 'white'), (-7.90, 2.36, .13, .25, '醤油', 'paper', 'ink'), (-8.50, 1.98, .22, .12, '薪炭', 'pcream', 'pl_red')):
        box(n, x - w_, x + w_, z - h_, z + h_, .013, .021, m_, .003, .8)
        frame(n, x - w_ + .012, x + w_ - .012, z - h_ + .012, z + h_ - .012, .006, .020, .022, m_, 1.5)
        v_ = h_ > w_
        text(n, tx, x, z, .021, (.20 if v_ else .15), i_, .9, .02, .001, v_)
        screws(n, [(x + p_ * (w_ - .016), z + q_ * (h_ - .016)) for p_ in (-1, 1) for q_ in (-1, 1)], .021, .006, 'iron')
        drips(n, x - w_, x + w_, z - h_, .0135, 4, .22)
    tube(n, [(-7.72, 2.96, .04), (-7.72, 1.60, .04)], .011, 'pgrey', 7)
    box(n, -7.79, -7.65, 1.42, 1.62, .012, .075, 'pgrey', .006)
    drips(n, -7.78, -7.66, 1.42, .0135, 4, .25)
    for z in (1.48, 1.66):                                      # (the ladder, lying along the wall)
        tube(n, [(-9.9 + .95, z, .10), (-7.95, z + .012, .10)], .019, 'pale', 8, .75)
    for i in range(5):
        x = -8.83 + i * .19
        tube(n, [(x, 1.475, .10), (x, 1.672, .10)], .011, 'pale', 7, .7)
        for z in (1.48, 1.66):
            lathe(n, (x, z, .10), [(.022, -.014), (.025, 0), (.022, .014)], 'rope', 'u', 8, .8)
    for x in (-8.72, -8.10):
        tube(n, [(x, 1.56, .012), (x, 1.44, .05), (x, 1.44, .12), (x, 1.50, .13)], .007, 'iron', 6, smooth=4)
    box(n, -6.98, -6.55, 1.62, 2.28, .012, .022, 'dark_in', .004)
    box(n, -6.95, -6.58, 1.65, 2.25, .02, .026, 'paper_w', .001, .95)
    text(n, 'お品書き', -6.765, 2.19, .026, .075, 'inkred', 1, .01, .001)
    for i, s in enumerate(['おでん盛り  五百円', '熱燗  三百円', '焼き鳥  百円', '牛すじ  二百円', '茶めし  百五十円', '瓶ビール  四百円']):
        text(n, s, -6.765, 2.09 - i * .072, .026, .036, 'ink', 1, .006, .001)
    # a small tiled roof over the bench, on three brackets
    group('oden_alcove_roof')
    X0, X1, zt, zb, d = -7.55, -5.32, 2.90, 2.56, .82
    v = np.array([0, d, zt - zb])
    k = Fr((0, Y0 - .02 - d, zb), (1, 0, 0), v)
    S = float(np.linalg.norm(v))
    box(k, X0, X1, 0, S, -.03, 0, 'soffit', .004, 1)
    box(k, X0 - .02, X1 + .02, -.035, .0, -.075, .03, 'verge', .006, 1.2)
    for x in (X0 - .012, X1 + .012):
        box(k, x - .018, x + .018, -.02, S, -.09, .045, 'verge', .006, 1.15)
    m = 14
    w = (X1 - X0) / m
    for i in range(m):
        x = X0 + (i + .5) * w
        for j in range(4):
            a, b = j * S / 4 - .02, (j + 1) * S / 4 + .01
            th = np.linspace(-1, 1, 7)
            P = np.array([[(x + t * w * .5, yy, .012 + .018 * t * t + (.018 if yy == a else .0)) for t in th] for yy in (a, b)])
            grid(k, P, 'kawara', 1, .16)
            lathe(k, (x + w / 2, a, .030), [(.040, 0), (.043, .006), (.043, .03), (.036, .035), (.034, b - a)], 'kawara', 'v', 10, 1.0, .18) if i < m - 1 else None
        if i < m - 1:
            q = Fr(k.w((x + w / 2, -.022, .030)), (1, 0, 0), (0, 0, 1))
            lathe(q, (0, 0, 0), [(.046, 0), (.046, .014), (.038, .02), (.03, .012), (.01, .012), (0, .018)], 'kawara', 'n', 14, 1.2)
    box(n, X0, X1, zt + .02, zt + .10, .0, .07, 'kawara', .015, 1.0)
    for x in (X0 + .12, (X0 + X1) / 2, X1 - .12):
        box(n, x - .03, x + .03, 2.12, 2.80, .0, .06, 'timber', .006, 1.15)
        a = Fr(n.w((x, 2.18, .03)), n.u, n.v * (zb - 2.18) + n.n * (d - .12))
        box(a, -.025, .025, 0, math.hypot(zb - 2.18, d - .12) - .03, -.03, .03, 'timber', .006, 1.15, grain=1)
    box(n, X0, X1, 2.52, 2.58, d - .16, d - .10, 'timber', .006, 1.1)


def ground(x, y):
    """the pavement's height: 0.15 at the kerb, 0.27 along the shop; the climb fades before the alcove and past the corner"""
    k = np.clip((-2.95 - np.asarray(x, float)) / 2.1, 0, 1)
    a = np.clip((np.asarray(y, float) - 12.6) / 1.9, 0, 1)
    k = k * np.clip((np.asarray(x, float) + 9.6) / .7, 0, 1) * np.clip((25.6 - np.asarray(y, float)) / 1.0, 0, 1)
    return TR + (AP - TR) * k * (a * a * (3 - 2 * a))


def pavement():
    """wet slabs in long courses down the street, two standing pools and a drain, where they are painted"""
    group('oden_pavement')
    G = Fr((0, 0, 0), (1, 0, 0), (0, 1, 0))
    c, n = .285, 0
    x = -2.96
    while x > -9.58:
        x0 = max(x - c, -9.6)
        y = 11.2
        ye = 25.6 if x0 > XF - .25 else 24.55
        while y < ye:
            y1 = min(y + R.uniform(.45 if y == 11.2 else 1.0, 1.9), ye)
            if x0 < XF - .04:
                y1, ye = min(y1, Y0 - .012), Y0 - .012
            if y1 - y > .06:
                yy = np.r_[y + .003, np.linspace(y + .03, y1 - .03, 12), y1 - .003]
                xx = np.r_[x0 + .008, x0 + .020, np.linspace(x0 + .06, x - .06, 4), x - .020, x - .008]
                A, B = np.meshgrid(xx, yy)
                Z = ground(A, B) + R.uniform(-.0012, .0012)
                Z[:, [0, -1]] -= .006
                Z[[0, -1]] -= .005
                e_ = np.minimum(np.minimum(A - x0, x - A), np.minimum(B - y, y1 - B))
                g = R.uniform(.80, 1.20) * (.70 + .60 * vnoise(A * 2.3, B * 1.3)) * (.80 + .4 * vnoise(A * 9, B * 7)) * (1 - .60 * np.exp(-np.clip(e_, 0, 1) / .016))
                grid(G, np.stack([A, B, Z], -1), 'slab', 1, 0, C=np.stack([g * 1.06, g * .93, g * .95], -1), uv=np.stack([B + R.uniform(0, 40), A + R.uniform(0, 40)], -1))
            y = y1
        x = x0
    A, B = np.meshgrid(np.linspace(-9.6, -2.955, 40), np.linspace(11.2, 24.5, 40))
    grid(G, np.stack([A, B, ground(A, B) - .006], -1), 'slab', .08, 0)
    A, B = np.meshgrid(np.linspace(XF, -2.955, 20), np.linspace(24.5, 25.6, 8))
    grid(G, np.stack([A, B, ground(A, B) - .006], -1), 'slab', .08, 0)                                      # (the joints)
    y, x1_ = Y0 - .012, -2.96 - 7 * .285 - .003                  # (the narrow course cut to the wall)
    while y < 25.58:
        y1 = min(y + R.uniform(.55, .80), 25.6)
        y1 = 25.6 if 25.6 - y1 < .3 else y1
        A, B = np.meshgrid(np.r_[XF - .02, np.linspace(XF + .02, x1_ - .015, 3), x1_], np.r_[y + .003, np.linspace(y + .02, y1 - .02, 7), y1 - .003])
        Z = ground(A, B) + .004
        Z[[0, -1]] -= .005
        Z[:, -1] -= .005
        e_ = np.minimum(np.minimum(x1_ - A, B - y), y1 - B)
        g = R.uniform(.72, .95) * (.75 + .5 * vnoise(A * 9, B * 5)) * (1 - .55 * np.exp(-np.clip(e_, 0, 1) / .012)) * (1 - .45 * np.exp(-np.clip(A - XF - .04, 0, 1) / .03))
        grid(G, np.stack([A, B, Z], -1), 'slab', 1, 0, C=np.stack([g, g * .95, g], -1), uv=np.stack([B, A + y * 3], -1))
        y = y1
    K_ = Fr((0, 0, 0), (0, 1, 0), (0, 0, 1))                     # edging stones where the climb ends, cut to its slope: at the corner, at the yard
    for i in range(3):
        y0, y1 = Y1 + .03 + i * .36, Y1 + .03 + (i + 1) * .36
        h0, h1 = float(ground(XF, y0)), float(ground(XF, min(y1, 25.6)))
        box(K_, y0 + .0015, y1 - .0015, TR - .08, max((h0 + h1) / 2, TR + .004) + .014, XF - .13, XF - .006, 'stone', .004, (.62, .56, .62), .08, shear=(h1 - h0) / .36)
    x = -9.62
    while x > XB - .3:
        x = x - .5
        box(G, x + .002, x + .498, Y0 - .16, Y0 - .012, TR - .08, TR + .022, 'stone', .012, (1.0, .95, 1.0), .15)
    for i in range(10):
        y = 11.2 + i * .485
        box(G, -9.76, -9.60, y + .002, y + .483, TR - .08, TR + .020, 'stone', .012, (1.0, .95, 1.0), .15)
    # the pools: their outlines laid back from the painting's pixels
    for pts in ([(408, 704.6), (414, 708.6), (432, 708.8), (446, 706.4), (460, 702), (476, 699.6), (484, 697.4), (472, 696.6), (452, 697.4), (436, 698.2), (420, 698), (412, 700.6)],):
        V = []
        for px_, py_ in pts:
            zz = .2
            for _ in range(8):
                D = F * (EYE - zz) / (py_ - CY)
                zz = float(ground((px_ - CX) * D / F, D))
            V.append(((px_ - CX) * D / F, D))
        V = catmull(np.array(V + V[:1]), 6)[:-1]
        m = V.mean(0)
        k = len(V)
        w = np.array([vnoise(q[0] * 5, q[1] * 5) for q in V])[:, None] - .5
        V = V + (V - m) * (w * .95 + .5 * (np.array([vnoise(q[0] * 13, q[1] * 9) for q in V])[:, None] - .5))                               # (an uneven shore)
        for ring, (gr, mt) in enumerate(((.16, 'damp'), (.11, 'damp'), (.065, 'damp'), (.03, 'damp'), (0, 'pool'))):
            d_ = (V - m) / (np.linalg.norm(V - m, axis=1)[:, None] + 1e-9)
            Q = V + d_ * gr * (.5 + 1.1 * np.array([vnoise(q[0] * 7 + ring * 3, q[1] * 7) for q in V])[:, None])
            z_ = .0016 + ring * .0005
            P = [(m[0], m[1], float(ground(*m)) + z_)] + [(a, b, float(ground(a, b)) + z_) for a, b in Q]
            put(mt, P, np.tile((0, 0, 1.0), (k + 1, 1)), np.array(P)[:, :2], (1, 1, 1),
                [(0, i + 1, (i + 1) % k + 1) if np.cross(V[i] - m, V[(i + 1) % k] - m) > 0 else (0, (i + 1) % k + 1, i + 1) for i in range(k)])
    yard()
    group('oden_pavement')
    for _ in range(260):                                        # petals and a few leaves blown from the cherry, gathered along the wall and the kerb
        q = R.random()
        x = XF + .03 + abs(R.gauss(0, .16)) if q < .45 else -3.0 - abs(R.gauss(0, .12)) if q < .65 else R.uniform(-5.0, -3.05)
        y = R.uniform(13.2, 24.3) if q > .3 else R.gauss(16.0, 1.3)
        if y > 24.4 or y < 12.9:
            continue
        k = Fr((x, y, float(ground(x, y)) + .0045), (1, 0, 0), (0, 1, 0)).at(0, 0, 0, R.uniform(-25, 25), R.uniform(-25, 25), R.uniform(0, 360))
        l_ = R.uniform(.010, .017) if R.random() < .85 else R.uniform(.025, .04)
        flat(k, [(-l_, 0, 0), (-.2 * l_, l_ * .55, .002), (l_, l_ * .2, .004), (l_, -l_ * .2, .004), (-.2 * l_, -l_ * .55, .002)], [(0, 4, 1), (1, 4, 3), (1, 3, 2)], 'petal2' if l_ < .02 else R.choice(['leaf', 'rope']), R.uniform(.6, 1.1))
    # the grate, in the pool by the window
    D = 1.25 * F / 67.0
    gx, gy = (486 - CX) * D / F, D
    g = Fr((gx, gy, float(ground(gx, gy)) + .002), (1, 0, 0), (0, 1, 0))
    for a_ in ((-.16, .16, -.16, -.13), (-.16, .16, .13, .16), (-.16, -.13, -.16, .16), (.13, .16, -.16, .16)):
        box(g, *a_, -.01, .006, 'iron', .002, 2.4)
    box(g, -.14, .14, -.14, .14, -.01, .001, 'black', 0, .5)
    for i in range(8):
        box(g, -.13, .13, -.126 + i * .034, -.108 + i * .034, -.01, .005, 'iron', .002, 2.2)


def yard():
    """behind and on the cross street: cast slabs with their joints and cracks, gravel and weeds along the walls, a drain"""
    group('oden_yard')
    G = Fr((0, 0, TR), (1, 0, 0), (0, 1, 0))
    for (X0, X1, Y_0, Y_1) in ((-15.4, XB - .32, 11.2, 28.2), (XB - .32, XF + .02, Y1 + .30, 28.2)):
        nx, ny = max(1, round((X1 - X0) / 1.65)), max(1, round((Y_1 - Y_0) / 1.9))
        for i in range(nx):
            for j in range(ny):
                x0, x1 = X0 + (X1 - X0) * i / nx, X0 + (X1 - X0) * (i + 1) / nx
                y0, y1 = Y_0 + (Y_1 - Y_0) * j / ny, Y_0 + (Y_1 - Y_0) * (j + 1) / ny
                A, B = np.meshgrid(np.r_[x0 + .006, np.linspace(x0 + .03, x1 - .03, 14), x1 - .006], np.r_[y0 + .006, np.linspace(y0 + .03, y1 - .03, 14), y1 - .006])
                e_ = np.minimum(np.minimum(A - x0, x1 - A), np.minimum(B - y0, y1 - B))
                wall = np.minimum(np.abs(A - XB) if X1 < XB else np.abs(B - Y1), 9)
                g = (.74 + .5 * vnoise(A * 1.3, B * 1.1) * .6 + .5 * vnoise(A * 5, B * 5) * .4) * R.uniform(.88, 1.12) * (1 - .4 * np.exp(-e_ / .03)) * (1 - .45 * np.exp(-wall / .35))
                mo = np.clip(vnoise(A * 2.1 + 4, B * 1.9) * 1.6 - 1.0, 0, 1) * np.exp(-wall / .8)
                C = np.stack([g * (1 - .3 * mo), g * (1 - .02 * mo), g * (.97 - .5 * mo)], -1)
                grid(G, np.stack([A, B, .012 + R.uniform(-.002, .002) - .007 * (e_ < .01) + .003 * vnoise(A * 2, B * 2)], -1), 'yard', 1, 0, C=C)
                if R.random() < .10:                            # a crack
                    p, th, pts = np.array([R.uniform(x0 + .2, x1 - .2), y0 + .02]), R.uniform(1.1, 2.0), []
                    while len(pts) < 16 and x0 + .03 < p[0] < x1 - .03 and p[1] < y1 - .03:
                        pts.append((p[0], p[1], .0155))
                        th += R.gauss(0, .35)
                        p = p + np.array([math.cos(th), math.sin(th)]) * R.uniform(.07, .15)
                    if len(pts) > 3:
                        tube(G, pts, [.0010 + .0065 * vnoise(q * 1.7, j + i * 3.1) * math.sin(math.pi * (q + .6) / (len(pts) + .4)) for q in range(len(pts))], 'black', 4, .6)
        box(G, X0, X1, Y_0, Y_1, -.05, .003, 'black', .001, 1)
    runs = [(XB - .30, XB - .04, Y0 - .1, Y1 + .28)]
    for x0, x1, y0, y1 in runs + [(XB - .3, XF - .05, Y1 + .05, Y1 + .29)]:
        box(G, x0, x1, y0, y1, -.05, .004, 'soil', .001, .8)
        for _ in range(int((x1 - x0) * (y1 - y0) * 420)):       # gravel
            q = R.uniform(.008, .022)
            ball(Fr(G.w((R.uniform(x0 + .02, x1 - .02), R.uniform(y0 + .02, y1 - .02), .006)), (1, 0, 0), (0, 0, 1)).at(0, 0, 0, R.uniform(0, 360)), (0, 0, 0), q, 'stone', 6, .6, t=R.uniform(.5, 1.25), sx=R.uniform(.7, 1.3))
        for _ in range(int(max(x1 - x0, y1 - y0) * 1.7)):       # weeds
            o = G.w((R.uniform(x0 + .04, x1 - .04), R.uniform(y0 + .04, y1 - .04), .0))
            for _ in range(R.randint(5, 12)):
                k = Fr(o, (1, 0, 0), (0, 0, 1)).at(0, 0, 0, R.uniform(0, 360))
                h_, l_ = R.uniform(.05, .19), R.uniform(.02, .10)
                grid(k, [[(-.004, 0, 0), (.004, 0, 0)], [(-.005, h_ * .6, l_ * .35), (.005, h_ * .6, l_ * .35)], [(-.001, h_, l_), (.001, h_, l_)]], 'leaf', 1, .35, two=.0006)
    for x, y in ((-11.9, 21.2),):
        g = Fr((x, y, TR + .014), (1, 0, 0), (0, 1, 0))
        box(g, -.22, .22, -.22, .22, -.02, .004, 'iron', .004, 1.2)
        for i in range(9):
            box(g, -.18, .18, -.175 + i * .04, -.150 + i * .04, .003, .012, 'steel', .002, .55)


def plant(p, r, h, mat, k, up, flower, fs=1.25):
    """a glazed pot, its earth, stems, leaves as folded blades, flowers of petals"""
    lathe(p, (0, 0, 0), [(0, 0), (r * .72, 0), (r * .75, .01), (r * .95, h * .85), (r * 1.06, h * .88), (r * 1.08, h), (r * .95, h), (r * .92, h * .86), (0, h * .86)], mat, 'v', 20)
    lathe(p, (0, 0, 0), [(r * .93, h * .87), (0, h * .92)], 'soil', 'v', 14)
    lathe(p, (0, 0, 0), [(0, -.012), (r * 1.05, -.012), (r * 1.12, .0), (r * 1.12, .012), (r * .9, .004)], mat, 'v', 20, .8)
    for i in range(k):
        a, s = R.uniform(0, 6.28), R.uniform(.15, 1.0)
        rr = r * 1.25 * s
        top = np.array([rr * math.cos(a), h + up * R.uniform(.5, 1) * (1.15 - .45 * s), rr * math.sin(a)])
        st = [(rr * .35 * math.cos(a), h * .88, rr * .35 * math.sin(a)), tuple(top * (.7, 1, .7) - (0, up * .25, 0)), tuple(top)]
        tube(p, st, .0045, 'leaf', 5, .8, smooth=3)
        for j in range(6):
            q = np.array(st[1]) * (1 - j / 6) + top * (j / 6) if j > 1 else np.array(st[1]) - (0, up * .12 * j, 0)
            b, l = R.uniform(0, 6.28), R.uniform(.045, .075)
            f = p.at(*q, math.degrees(b), R.uniform(-15, 50))
            P = np.array([[(-.32 * l * wd, y * l, .12 * l), (0, y * l, -.25 * l * y * y), (.32 * l * wd, y * l, .12 * l)] for y, wd in ((0, .15), (.3, .9), (.65, .85), (1, .05))])
            grid(f, P, 'leaf', 1, .3, two=.0008)
        if flower and i % 4:
            f = p.at(*top, R.uniform(0, 360), R.uniform(-30, 30), R.uniform(-25, 25))
            tt = tone(1.0, .2)
            for ring, (n, rad, op) in enumerate(((3, .014 * fs, .2), (4, .024 * fs, .5), (5, .034 * fs, .85))):
                for j in range(n):
                    t = 2 * math.pi * j / n + ring * .7
                    k2 = f.at(0, 0, 0, math.degrees(t))
                    P = np.array([[(x * rad * .75 * wd, y * rad * (1.2 - op * .5), rad * op * y + .002 - x * x * rad * .25) for x in (-1, 0, 1)] for y, wd in ((0, .4), (.55, 1), (1, .6))])
                    grid(k2, P, flower, tt * (.8 + .2 * ring), .08, two=.0006)


def pipe_down(fr, a, c, z1, z0, mat='gutter', r=.034, kick=1, top=None):
    """a downpipe from the gutter to its shoe, with its straps"""
    pts = ([top] if top else []) + [(a, z1, c), (a, z0 + .10, c), (a + .02 * kick, z0 + .05, c + .03), (a + .05 * kick, z0 + .02, c + .10)]
    p = []
    for q in range(len(pts) - 1):
        A, B = np.array(pts[q]), np.array(pts[q + 1])
        p += [A, A + (B - A) * .06, A + (B - A) * .94]
    p.append(np.array(pts[-1]))
    tube(fr, p, r, mat, 12, .95)
    for z in np.arange(z0 + .35, z1 - .1, .85):
        lathe(fr, (a, z, c), [(r, -.018), (r + .006, -.015), (r + .006, .015), (r, .018)], 'iron', 'v', 14)
        box(fr, a - .012, a + .012, z - .012, z + .012, .02, c - r + .004, 'iron', .002)
    for z in (z1 - .02, (z0 + z1) / 2):
        lathe(fr, (a, z, c), [(r, -.04), (r + .009, -.038), (r + .009, .038), (r, .04)], mat, 'v', 14, 1.1)


def crate(p, a, b, c, col='pl_yel', bottles=True):
    """a plastic crate of bottles"""
    k = p.at(a, b, c, R.uniform(-4, 4))
    w, d, h = .22, .17, .30
    for z in (0, .10, .20, .275):
        box(k, -w, w, z, z + .025, d - .014, d, col, .003, 1, .06)
        box(k, -w, w, z, z + .025, -d, -d + .014, col, .003, 1, .06)
        box(k, -w, -w + .014, z, z + .025, -d, d, col, .003, 1, .06)
        box(k, w - .014, w, z, z + .025, -d, d, col, .003, 1, .06)
    for x in np.linspace(-w, w - .02, 5):
        for s in (-d, d - .012):
            box(k, x, x + .02, 0, .3, s, s + .012, col, .003, .95)
    box(k, -w, w, 0, .012, -d, d, col, .002, .7)
    if bottles:
        for i in range(5):
            for j in range(4):
                if R.random() < .85:
                    bottle(k, -w + .046 + i * .087, .012, -d + .045 + j * .083, 'gl_brown', .28, .032, cap='pl_yel')


def sides():
    """the far gable, on the cross street, and the yard behind"""
    group('oden_far')
    f = FAR
    h = flip(F_WIN)
    wood_window(f, h, 2, 1, 'door', 1.0)
    shoji(f, h, 8, 5, .9)
    for i in range(19):                                         # its koshi lattice, proud of the wall
        x = h[0] - .02 + (h[1] - h[0] + .04) * i / 18
        box(f, x - .014, x + .014, h[2] - .06, h[3] + .06, .075, .105, 'door_d', .004, 1.2, .12, grain=1)
    for z in (h[2] - .02, (h[2] + h[3]) / 2, h[3] + .02):
        box(f, h[0] - .08, h[1] + .08, z - .02, z + .02, .05, .080, 'door_d', .004, 1.2)
    # its little roof of copper
    k = Fr(f.w((0, h[3] + .20, .02)), f.u, f.v * -.32 + f.n * 1)
    k = Fr(k.o, f.u, -(f.v * -.32 + f.n * 1))
    box(k, h[0] - .22, h[1] + .22, -.42, 0, .0, .03, 'eave', .006, 1)
    n = 9
    for i in range(n):
        a = h[0] - .24 + (h[1] - h[0] + .48) * i / n
        box(k, a, a + (h[1] - h[0] + .48) / n - .004, -.45, .02, .03, .042, 'pgreen', .004, 1.15, .12)
        box(k, a - .008, a + .008, -.45, .02, .042, .066, 'pgreen', .004, 1.2)
    for x in (h[0] - .12, h[1] + .12):
        a = Fr(f.w((x, h[3] - .10, .03)), f.u, f.v * .16 + f.n * .32)
        box(a, -.02, .02, 0, .36, -.02, .02, 'timber', .004, 1.1)
    # the side door, its step, lamp, noren and plate
    d = flip(F_DOOR)
    frame(f, d[0], d[1], d[2], d[3], .055, -.12, .055, 'door', 1.0, sill=0)
    box(f, d[0] - .04, d[1] + .04, TR - .05, PL - .02, .03, .42, 'stone', .015, 1.15)
    for r_ in cells(d[0] + .003, d[1] - .003, PL + .01, d[3] - .005, [(d[0] + .10, d[1] - .10, 1.28, 2.18)]):
        box(f, *r_, -.07, -.045, 'door_d', .003, 1.1)
    for x0, x1, z0, z1 in ((d[0] + .10, d[1] - .10, .55, 1.15), (d[0] + .10, d[1] - .10, 1.28, 2.18)):
        frame(f, x0, x1, z0, z1, .05, -.05, -.022, 'door', 1.1)
        if z0 > 1.2:
            quad(f, x0, x1, z0, z1, -.055, 'glass')
            lattice(f, x0, x1, z0, z1, 3, 4, .018, -.043, -.028, 'door')
    lathe(f, (d[0] + .06, 1.22, -.045), [(.03, 0), (.03, .008), (.012, .014), (.012, .03), (.028, .038), (.028, .055), (0, .062)], 'brass', 'n', 16)
    for z in (.55, 1.95):
        box(f, d[1] - .012, d[1] + .012, z, z + .10, -.05, .058, 'brass', .003)
    L = f.at(d[0] - .24, 2.12, .13)
    box(f, d[0] - .29, d[0] - .19, 2.05, 2.24, .05, .065, 'iron', .004)
    box(L, -.05, .05, -.09, .09, -.05, .05, 'lant_in', .008, (1.1, 1, .8))
    for s in (-1, 1):
        box(L, -.062, .062, s * .095 - .008, s * .095 + .008, -.062, .062, 'iron', .004)
        for q in (-1, 1):
            box(L, s * .052 - .005, s * .052 + .005, -.09, .09, q * .052 - .005, q * .052 + .005, 'iron', .001)
    light('oden_l_side', 'POINT', tuple(L.w((0, -.02, .16))), 62, (1, .55, .28), .06)
    box(f, d[1] + .10, d[1] + .30, 1.62, 1.74, .035, .055, 'door', .004, 1.4)
    text(f, '勝手口', d[1] + .20, 1.68, .055, .055, 'ink', 1, .01, .001)
    # meters, a junction box, cables, a hose on its reel, crates and a menu stand
    m = f.at(7.9 - .28, 2.72, 0)
    box(m, -.12, .12, -.17, .17, .036, .06, 'pgrey', .006)
    lathe(m, (0, .03, .06), [(.09, 0), (.09, .07), (.075, .09), (0, .095)], 'pcream', 'n', 24)
    lathe(m, (0, .03, .15), [(.062, 0), (0, .004)], 'white', 'n', 20)
    for i in range(5):
        box(m, -.035 + i * .015, -.023 + i * .015, .03, .05, .153, .156, 'ink', 0)
    box(m, -.05, .05, -.15, -.09, .06, .10, 'pcream', .006)
    tube(f, [(7.62, 2.88, .06), (7.62, 3.35, .06), (7.9, 3.6, .06)], .012, 'rubber', 7, smooth=4)
    tube(f, [(7.62, 2.56, .06), (7.62, 1.2, .06), (7.62, PL + .1, .06)], .012, 'pgrey', 8)
    box(f, 7.55, 7.69, 1.12, 1.30, .036, .10, 'pgrey', .006)
    for z in (.7, 1.6, 2.2):
        box(f, 7.595, 7.645, z, z + .02, .036, .078, 'iron', .002)
    g = f.at(8.35, .95, .10)
    for i in range(4):
        rr = .13 + .02 * (i % 2)
        th = np.linspace(0, 2 * math.pi, 25)
        tube(g, [(rr * math.cos(t), rr * math.sin(t), -.03 + i * .022 + .003 * math.sin(3 * t)) for t in th], .010, 'pgreen', 7)
    cyl(g, (0, 0, 0), .10, -.07, .05, 'iron', 'n', 18)
    tube(g, [(.13, -.05, .0), (.16, -.4, .02), (.10, -.72, .08), (-.12, -.77, .14), (-.3, -.77, .08)], .010, 'pgreen', 7, smooth=6)
    tube(g, [(.0, .28, -.07), (0, .28, .02), (0, .23, .05)], .012, 'brass', 7, smooth=3)
    lathe(g, (0, .33, .0), [(.012, -.05), (.012, 0), (.03, .003), (.03, .012), (0, .014)], 'brass', 'v', 10)
    G = Fr((0, Y1, TR), (-1, 0, 0), (0, 0, 1))
    crate(G, 8.42, .0, .30)
    crate(G, 8.42, .31, .30, 'pl_red')
    crate(G, 7.90, .0, .30, 'pl_red', False)
    # the standing board near the corner
    s = G.at(5.75, 0, .42, 8)
    for q in (-1, 1):
        k = s.at(0, 0, q * .14, 0, -q * 9)
        frame(k, -.23, .23, .22, .86, .035, -.012, .012, 'door', 1.3)
        box(k, -.23, .23, .22, .86, -.004, .004, 'pdark', .001, .8)
        for x in (-.248, .248):
            box(k, x - .016, x + .016, 0, .2, -.012, .012, 'door', .004, 1.3)
        if q > 0:
            text(k, '本日のおすすめ', 0, .79, .004, .058, 'white', 1, .008, .001)
            for i, t in enumerate(['おでん五種', '牛すじ煮込み', '燗酒 二合', 'だし茶漬け']):
                text(k, t, 0, .68 - i * .105, .004, .06, ['pl_yel', 'white', 'petal2', 'white'][i], 1.1, .006, .001)
    # an upright light box on the corner, old posters, a mirror of tin enamel plates
    k = Fr((XF - .16, Y1 + .06, 0), (0, 1, 0), (0, 0, 1))
    for s in (1, -1):
        q = k if s > 0 else Fr(k.o, -k.u, k.v)
        o = 0 if s > 0 else -.50
        frame(q, .06 + o, .44 + o, 1.72, 2.86, .035, .0, .085, 'pviolet', 1.2)
        lit_panel(q, .06 + o, .44 + o, 1.72, 2.86, .07, (.5,), True)
        kv = q.at(o, 0, .072)
        for i, ch in enumerate('おでん'):
            kana(kv, ch, .11, 2.52 - i * .36, .28, .27, 0, 'inkblack', 1, 1.35)
    for z in (1.78, 2.80):
        tube(k, [(-.08, z, 0), (.03, z, 0)], .014, 'iron', 7)
    light('oden_l_blade', 'POINT', (XF + .15, Y1 + .32, 2.2), 34, (1, .26, .14), .2)
    for x, z, w_, h_, s, m, i_ in ((5.52, 1.50, .13, .20, '祭', 'paper_r', 'white'), (8.72, 1.75, .12, .17, '酒', 'pl_blue', 'white'), (8.72, 1.36, .12, .13, '氷', 'white', 'pl_red'), (10.2, 1.7, .13, .2, '灯油', 'paper', 'ink')):
        box(f, x - w_, x + w_, z - h_, z + h_, .05, .058, m, .002, .9)
        text(f, s, x, z, .058, .20 if len(s) < 2 else .12, i_, 1, .015, .001)
        screws(f, [(x + a * (w_ - .02), z + b * (h_ - .02)) for a in (-1, 1) for b in (-1, 1)], .058, .006)
    for i, x in enumerate((5.62, 6.05, 6.48)):                   # pots along the wall
        plant(Fr((-x - .62, Y1 + .22, TR), (-1, 0, 0), (0, 0, 1)), .10 + .02 * (i % 2), .18 + .04 * i, ['cer_dark', 'pot', 'cer_red'][i], 11, .32, ['petal2', None, 'petal'][i])
    light('oden_l_out_far', 'AREA', (-6.67, Y1 + .12, 1.9), 26, (1, .58, .28), 1.0, .6, aim=(-6.67, Y1 + 1.5, 0))
    light('oden_l_out_kit', 'AREA', (-9.4, Y0 - .12, 2.0), 16, (1, .62, .34), .6, .5, aim=(-9.4, Y0 - 1.3, 0))
    light('oden_l_out_back', 'AREA', (XB - .12, 21.2, 2.0), 24, (1, .66, .38), 1.4, .6, aim=(XB - 1.5, 21.2, 0))
    # the loft's windows on both gables
    group('oden_gables')
    for fr, h in ((NEAR, G_ATT), (FAR, flip(G_ATT))):
        wood_window(fr, h, 4, 3, 'door', 1.0)
        shoji(fr, h, 6, 4, .62)
        for s, x in ((-1, h[0] - .055), (1, h[1] + .055)):      # shutters folded back
            a, b = sorted((x, x + s * .42))
            planks(fr, a, b, h[2] - .03, h[3] + .03, [], 'door_d', .10, .035, .052, 1.1, .12)
            for z in (h[2] + .08, h[3] - .08):
                box(fr, a, b, z - .025, z + .025, .052, .066, 'door_d', .004, 1.25)
        x = (h[0] + h[1]) / 2                                   # the round vent above
        lathe(fr, (x, 4.93, .02), [(.13, 0), (.13, .03), (.11, .035), (.105, .012), (0, .012)], 'timber', 'n', 24, 1.2)
        for i in range(5):
            w = math.sqrt(.105 ** 2 - (.08 - i * .04) ** 2)
            box(fr, x - w, x + w, 4.93 - .088 + i * .04, 4.93 - .072 + i * .04, .03, .046, 'timber', .002, 1.1)
    # the kitchen's window by the alcove
    h = N_KIT
    wood_window(NEAR, h, 2, 1, 'door')
    shoji(NEAR, h, 4, 3, .8)
    for i in range(6):
        x = h[0] + .06 + i * (h[1] - h[0] - .12) / 5
        tube(NEAR, [(x, h[2] - .04, .085), (x, h[3] + .04, .085)], .008, 'iron', 7)
    for z in (h[2] - .02, h[3] + .02):
        tube(NEAR, [(h[0] - .04, z, .04), (h[0] - .02, z, .085), (h[1] + .02, z, .085), (h[1] + .04, z, .04)], .008, 'iron', 7)
    pipe_down(NEAR, XB + .20, .09, 3.0, TR, top=(XB + .02, 3.30, .03))

    # -- behind
    group('oden_back')
    b = BACK
    d = flip(B_DOOR)
    frame(b, d[0], d[1], d[2], d[3], .055, -.12, .055, 'door_d', 1.1, sill=0)
    box(b, d[0] - .15, d[1] + .15, TR - .05, PL - .02, .03, .50, 'concrete', .015, 1.1)
    for r_ in cells(d[0] + .003, d[1] - .003, PL + .01, d[3] - .005, [(d[0] + .15, d[1] - .15, 1.45, 2.10)]):
        box(b, *r_, -.06, -.025, 'pgreen', .004, .95)
    for z0, z1 in ((.52, 1.10),):
        frame(b, d[0] + .13, d[1] - .13, z0, z1, .025, -.026, -.012, 'pgreen', 1.1)
    for i in range(7):
        box(b, d[0] + .14, d[1] - .14, .55 + i * .075, .585 + i * .075, -.026, -.008, 'pgreen', .003, 1.1)
    frame(b, d[0] + .15, d[1] - .15, 1.45, 2.10, .035, -.026, -.008, 'pgreen', 1.1)
    quad(b, d[0] + .15, d[1] - .15, 1.45, 2.10, -.035, 'glass')
    lattice(b, d[0] + .15, d[1] - .15, 1.45, 2.10, 2, 1, .02, -.02, -.012, 'pgreen')
    lathe(b, (d[1] - .07, 1.25, -.025), [(.026, 0), (.026, .006), (.011, .012), (.011, .035), (.026, .042), (.026, .055), (0, .062)], 'brass', 'n', 16)
    # an awning of sheet over the door
    k = Fr(b.w((0, 2.72, .03)), b.u, -(b.v * -.25 + b.n))
    x0, x1 = d[0] - .22, d[1] + .22
    xs = np.linspace(x0, x1, 61)
    P = np.array([[(x, y, .012 * math.cos((x - x0) / .075 * 2 * math.pi)) for x in xs] for y in (-.72, -.36, 0)])
    grid(k, P, 'pgreen', 1.0, 0, two=.004)
    for x in (x0 + .08, x1 - .08):
        tube(b, [(x, 2.70, .04), (x, 2.55, .68)], .012, 'iron', 7)
        tube(b, [(x, 2.36, .06), (x, 2.55, .66)], .010, 'iron', 7)
    L = b.at(d[1] + .28, 2.25, .10)
    lathe(L, (0, 0, 0), [(.085, 0), (.09, .004), (.05, .05), (.025, .07), (0, .072)], 'pgreen', 'v', 20)
    ball(L, (0, .0, 0), .032, 'bulb', 12)
    tube(b, [(d[1] + .28, 2.33, .035), (d[1] + .28, 2.38, .07), (d[1] + .28, 2.32, .10)], .008, 'iron', 6, smooth=4)
    light('oden_l_back', 'SPOT', tuple(L.w((0, -.03, .02))), 110, (1, .60, .32), .05, aim=tuple(L.w((0, -1, .10))), spot=155, blend=.9)
    L = b.at(-23.15, 2.72, .12)                                  # a second lamp over the bottles
    lathe(L, (0, 0, 0), [(.085, 0), (.09, .004), (.05, .05), (.025, .07), (0, .072)], 'pgreen', 'v', 20)
    ball(L, (0, .0, 0), .032, 'bulb', 12)
    tube(b, [(-23.15, 2.80, .035), (-23.15, 2.87, .08), (-23.15, 2.79, .12)], .008, 'iron', 6, smooth=4)
    light('oden_l_back2', 'SPOT', tuple(L.w((0, -.03, .02))), 90, (1, .58, .30), .05, aim=tuple(L.w((0, -1, .12))), spot=150, blend=.9)
    h = flip(B_WIN)
    wood_window(b, h, 4, 1, 'door_d', 1.1)
    shoji(b, h, 8, 3, .85)
    for i in range(9):
        x = h[0] + .08 + i * (h[1] - h[0] - .16) / 8
        tube(b, [(x, h[2] - .03, .085), (x, h[3] + .03, .085)], .009, 'steel', 7)
    for z in (h[2], h[3]):
        box(b, h[0] - .03, h[1] + .03, z - .014, z + .014, .072, .098, 'steel', .003)
    h = flip(B_WC)
    wood_window(b, h, 1, 1, 'door_d', 1.1)
    shoji(b, h, 2, 2)
    # the exhaust of the hood: a box fan, a duct with elbows going up past the eave
    q = b.at(-20.0, 2.72, 0)
    box(q, -.22, .22, -.20, .20, .03, .22, 'steel', .008, .9)
    for i in range(6):
        k = q.at(0, -.15 + i * .055, .225, 0, 35)
        box(k, -.18, .18, -.028, .028, -.002, .002, 'steel', .001, 1.0)
    for i in range(3):                                          # grease under it
        box(b, -20.0 - .12 + i * .1, -20.0 - .09 + i * .1, 2.0 - i * .1, 2.52, .030, .033, 'board_d', .001, .45)
    # two gas bottles chained, their regulator, a pipe into the wall
    G = Fr((XB, 0, TR), (0, -1, 0), (0, 0, 1))
    box(G, -23.55, -22.65, -.02, .06, .06, .50, 'concrete', .01, 1.2)
    for i in range(2):
        a = -23.32 + i * .42
        lathe(G, (a, .06, .28), [(0, 0), (.150, 0), (.155, .005), (.155, .07), (.150, .075), (.160, .085), (.176, .11), (.18, .15), (.18, .50), (.1825, .505), (.1825, .517), (.18, .522), (.18, .86), (.172, .93), (.145, .985), (.10, 1.015), (.05, 1.03), (0, 1.03)], 'pgrey', 'v', 32, (1.45, 1.47, 1.5), .03,
              tz=[np.array(q) for q in [(.62, .50, .42)] * 4 + [(.5, .42, .38), (.72, .64, .58), (.86, .82, .78), (.95, .94, .92)] + [(1, 1, 1), (.9, .86, .82), (.9, .86, .82)] + [(1, 1, 1)] * 2 + [(1.04, 1.04, 1.04)] * 2 + [(.95, .95, .95), (.7, .66, .62), (.7, .66, .62)]])
        for q in (0, 1):                                        # (the valve: body, wheel, outlet and its cap)
            lathe(G, (a, 1.09, .28), [(.030, 0), (.030, .03), (.020, .035), (.020, .09), (.010, .095), (.010, .125)][:6 - 2 * q], 'brass', 'v', 14)
        lathe(G, (a, 1.215, .28), [(0, 0), (.032, 0), (.038, .006), (.038, .014), (.030, .019), (0, .019)], 'pl_red', 'v', 12, .9)
        tube(G, [(a, 1.155, .28), (a, 1.155, .335)], .012, 'brass', 8)
        lathe(G, (a, .06, .28), [(.182, .52), (.182, .62)], 'pgreen', 'v', 26, 1)
        lathe(G, (a, .06, .28), [(.10, 1.02), (.105, 1.03), (.105, 1.17), (.095, 1.17), (.09, 1.03)], 'pgrey', 'v', 26, 1.3)
        cyl(G, (a, .06, .28), .022, 1.10, 1.20, 'brass', 'v', 10)
        text(G, 'LPガス', a, .42, .462, .075, 'pl_red', 1, .012, .001)
        tube(G, [(a, 1.24, .28), (a + .05, 1.36, .22), (-23.11, 1.42, .08)], .008, 'rubber', 7, smooth=5)
    tube(G, [(-23.52, .62, .04), (-23.42, .60, .43), (-23.12, .56, .48), (-22.80, .60, .43), (-22.70, .62, .04)], .006, 'steel', 6, smooth=7)
    box(G, -23.18, -23.04, 1.34, 1.52, .035, .09, 'pgrey', .008)
    tube(G, [(-23.11, 1.52, .06), (-23.11, 1.95, .06), (-22.7, 1.95, .06), (-22.7, 1.95, .0)], .012, 'pcream', 8)
    lathe(G, (-22.95, 1.95, .09), [(.10, -.03), (.10, .03), (.08, .045), (0, .05)], 'pcream', 'n', 20)       # (the gas meter)
    # the air conditioner's outside unit, on brackets, its lagged pipes
    a = b.at(-17.55, .95, .06)
    box(a, -.40, .40, 0, .56, .02, .31, 'pcream', .02, .95)
    lathe(a, (-.10, .28, .31), [(.225, 0), (.225, .012), (.215, .016), (.21, .004), (0, .004)], 'iron', 'n', 30, .8)
    for rr in (.05, .09, .13, .17, .20):
        lathe(a, (-.10, .28, .326), [(rr - .004, 0), (rr, .005), (rr + .004, 0), (rr, -.005), (rr - .004, 0)], 'steel', 'n', 30, 1)
    for i in range(8):
        t = i * math.pi / 8
        tube(a, [(-.10 - .215 * math.cos(t), .28 - .215 * math.sin(t), .325), (-.10 + .215 * math.cos(t), .28 + .215 * math.sin(t), .325)], .0025, 'steel', 5)
    for i in range(3):
        t = i * 2.094
        box(a.at(-.10, .28, .313, 0, 0, math.degrees(t)), .02, .20, -.04, .04, -.002, .002, 'pgrey', .001)
    for i in range(9):
        box(a, .19, .37, .08 + i * .045, .095 + i * .045, .31, .318, 'pcream', .002, .8)
    for x in (-.28, .28):
        box(a, x - .02, x + .02, -.035, .0, -.03, .33, 'iron', .003)
        box(Fr(a.w((x, -.28, -.02)), a.u, a.v * .25 + a.n * .28), -.015, .015, 0, .375, -.012, .012, 'iron', .003)
    tube(a, [(.41, .10, .15), (.50, .12, .12), (.52, .4, .02), (.52, 1.3, .01), (.52, 1.55, .01), (.52, 1.58, -.05)], .026, 'pcream', 9, .9, smooth=5)
    # a reed blind half rolled over the window, a rack of firewood, a shelf of pots, a water heater
    bx0, bx1 = h0 = (flip(B_WIN)[0] - .05, flip(B_WIN)[1] + .05)
    for i in range(16):
        box(b, bx0, bx1, 2.50 - i * .017, 2.512 - i * .017, .125, .134, 'pale', .002, .85, .25)
    cyl(b, (0, 2.215, .14), .035, bx0, bx1, 'pale', 'u', 14, t=.8)
    for x in (bx0 + .25, bx1 - .25):
        tube(b, [(x, 2.54, .13), (x, 2.17, .15), (x, 2.2, .185), (x, 2.5, .14)], .004, 'rope', 5)
    box(b, bx0 - .05, bx1 + .05, 2.51, 2.55, .03, .16, 'timber', .006, 1.2)
    a0, a1 = -23.98 + 5.0, -23.98 + 5.0
    w0 = -16.62
    for x in (-17.02, -16.32):
        box(G, x - .02, x + .02, 0, .85, .05, .42, 'timber', .005, 1.2)
    box(G, -17.02, -16.32, .06, .09, .05, .42, 'timber', .004, 1.1)
    for j in range(8):
        for i in range(7):
            lathe(G, (-16.955 + i * .097 + (.02 if j % 2 else -.01), .14 + j * .085, .06), [(0, 0), (.043, 0), (.046, .01), (.046, .35), (.043, .36 + R.uniform(-.02, .02)), (0, .362)],
                  R.choice(['bench', 'pale', 'crate']), 'n', 8, .8, .3, sx=R.uniform(.8, 1.05), sy=R.uniform(.8, 1.0))
    q = b.at(-22.42, 1.55, 0)
    box(q, -.20, .20, 0, .62, .03, .24, 'pcream', .015, .95)
    for i in range(5):
        box(q, -.12, .12, .46 + i * .022, .47 + i * .022, .236, .243, 'iron', .001)
    box(q, -.06, .06, .12, .20, .236, .243, 'pdark', .002)
    for x in (-.12, 0, .12):
        tube(q, [(x, 0, .13), (x, -.25, .13), (x, -.32, .05), (x, -.33, -.02)], .012, 'copper', 7, smooth=4)
    for a0, a1, z, c, n in ((-24.3, -23.75, 1.60, .032, 9), (-22.62, -22.22, 1.54, .032, 6), (-17.95, -17.15, .94, .032, 9), (-20.2, -19.8, 2.52, .032, 8), (-22.05, -20.35, 1.47, .032, 9)):
        drips(b, a0, a1, z, c, n)
    drips(b, -24.26, -23.8, 1.72, .1692, 5, .08)
    drips(a, -.38, .38, .10, .3105, 7, .09)
    drips(a, -.38, .38, .555, .3105, 8, .22)
    drips(q, -.19, .19, .10, .2408, 5, .09)
    drips(q, -.12, .12, .455, .2408, 6, .16)
    # pipes, bins, crates, broom, a tap over a stone basin, a stepladder leaning
    pipe_down(b, -Y0 - .28, .10, 3.25, TR, kick=-1, top=(-Y0 - .28, 3.30, .20))
    pipe_down(b, -Y1 + .28, .10, 3.25, TR, top=(-Y1 + .28, 3.30, .20))
    for i, (x, m) in enumerate(((-19.55, 'pl_blue'), (-20.12, 'bin_g'))):
        lathe(G, (x, 0, .36), [(0, .0), (.19, 0), (.20, .01), (.235, .52), (.25, .53), (.25, .56), (.23, .56)], m, 'v', 24, .85)
        lathe(G, (x, 0, .36), [(.262, .55), (.265, .565), (.25, .59), (.10, .625), (.10, .635), (0, .64)], m, 'v', 24, 1.0)
        tube(G, [(x - .06, .635, .36), (x - .05, .675, .36), (x + .05, .675, .36), (x + .06, .635, .36)], .011, m, 7)
    crate(G, -21.0, 0, .28)
    crate(G, -21.0, .31, .28)
    crate(G, -21.55, 0, .27, 'pl_red')
    crate(G, -21.05, .62, .27, 'pl_red', False)
    tube(b, [(-22.25, .62, .04), (-22.25, .95, .04), (-22.25, .98, .12), (-22.25, .93, .14)], .012, 'steel', 8)
    lathe(b, (-22.25, 1.02, .08), [(.010, -.04), (.010, 0), (.032, .002), (.032, .012), (0, .014)], 'pl_blue', 'v', 12)
    box(G, -22.50, -22.02, 0, .07, .05, .50, 'concrete', .015, 1.05)
    for a_ in ((-22.50, -22.02, .05, .10), (-22.50, -22.02, .45, .50), (-22.50, -22.45, .05, .50), (-22.07, -22.02, .05, .50)):
        box(G, a_[0], a_[1], .05, .20, a_[2], a_[3], 'concrete', .012, 1.1)
    k = Fr(G.w((-18.0 + .55, 0, .34)), G.u + G.v * .03, G.v - G.n * .20)
    tube(k, [(0, .05, 0), (0, 1.35, 0)], .012, 'pale', 7)
    lathe(k, (0, .0, 0), [(.016, .33), (.03, .30), (.045, .24), (.03, .22)], 'rope', 'v', 12, .7)
    for i in range(90):                                         # (its bristles)
        t_, q_ = R.uniform(0, 6.28), R.uniform(0, 1) ** .5
        tube(k, [(.035 * q_ * math.cos(t_), .25, .022 * q_ * math.sin(t_)), (.11 * q_ * math.cos(t_) + R.gauss(0, .006), R.uniform(0, .02), .045 * q_ * math.sin(t_))], .0022, 'rope', 3, 1, .3)
    box(b, -24.30, -23.75, 1.60, 2.15, .034, .16, 'pgrey', .012, 1)                             # (the electric board)
    box(b, -24.27, -23.78, 1.63, 2.12, .158, .168, 'pgrey', .006, 1.12)
    box(b, -23.84, -23.81, 1.84, 1.92, .168, .182, 'iron', .003)
    text(b, '電気', -24.02, 2.03, .168, .06, 'pl_red', 1, .01, .001)
    tube(b, [(-24.02, 2.15, .09), (-24.02, 3.2, .06)], .016, 'pgrey', 8)
    tube(b, [(-24.1, 2.15, .09), (-24.1, 2.9, .06), (-23.4, 2.95, .05), (-19.4, 2.95, .05), (-19.0, 2.6, .05), (-18.7, 2.3, .08)], .008, 'rubber', 6, 1.2)


def stool(p, a, b, c):
    k = p.at(a, b, c, R.uniform(0, 360))
    lathe(k, (0, 0, 0), [(0, .70), (.15, .70), (.16, .708), (.16, .73), (.15, .738), (0, .738)], 'counter', 'v', 24, .8)
    lathe(k, (0, 0, 0), [(.135, .738), (.150, .752), (.145, .778), (.10, .788), (0, .79)], 'cushion', 'v', 24, 1, .15)
    for i in range(4):
        t = math.pi / 4 + i * math.pi / 2
        c0, s0 = math.cos(t), math.sin(t)
        tube(k, [(.17 * c0, 0, .17 * s0), (.115 * c0, .705, .115 * s0)], .016, 'dark_in', 8, 1.3)
    th = np.linspace(0, 2 * math.pi, 5) + math.pi / 4
    tube(k, [(.150 * math.cos(t), .26, .150 * math.sin(t)) for t in th], .011, 'dark_in', 7, 1.5)


def wedge(e, r0, h, mat, t=1.0):
    """a soft three-cornered piece: rounded corners, bevelled rims"""
    O = []
    for i in range(3):
        a = math.pi / 2 + i * 2.0944
        for d in (-.52, -.26, 0, .26, .52):
            O.append((.66 * r0 * math.cos(a) + .30 * r0 * math.cos(a + 2 * d), .66 * r0 * math.sin(a) + .30 * r0 * math.sin(a + 2 * d)))
    O = np.array(O)
    m = len(O)
    rings = [(.86, -h / 2), (.97, -h * .36), (1, -h * .15), (1, h * .2), (.95, h * .40), (.82, h / 2), (.4, h * .53)]
    P = np.array([[(x * k, z, -y * k) for x, y in np.vstack([O, O[:1]])] for k, z in rings])
    tt = tone(t, .15)
    C = np.array([[tt * q] * (m + 1) for q in (.6, .7, .8, .95, 1.12, 1.05, 1.0)])
    grid(e, P, mat, 1, 0, C=C)
    flat(e, np.vstack([P[-1][:m], [(0, h * .53, 0)]]), [(i, (i + 1) % m, m) for i in range(m)], mat, tt)


def oden_pot(p, a, b, c):
    """a square pot of six compartments, its broth, and what cooks in it"""
    k = p.at(a, b, c)
    w, d, h = .46, .25, .24
    for x0, x1, z0, z1 in ((-w, w, d - .012, d), (-w, w, -d, -d + .012), (-w, -w + .012, -d, d), (w - .012, w, -d, d)):
        box(k, x0, x1, 0, h, z0, z1, 'copper', .003, 1, .03, 1.2)
    for x0, x1, z0, z1 in ((-w - .02, w + .02, d - .01, d + .02), (-w - .02, w + .02, -d - .02, -d + .01), (-w - .02, -w + .01, -d, d), (w - .01, w + .02, -d, d)):
        box(k, x0, x1, h, h + .014, z0, z1, 'steel_br', .004, 1, .03, 1.1)
    for x in (-w / 3, w / 3):
        box(k, x - .005, x + .005, .02, h + .005, -d, d, 'steel_br', .002)
    box(k, -w, w, .02, h + .005, -.005, .005, 'steel_br', .002)
    box(k, -w + .01, w - .01, .03, h - .085, -d + .01, d - .01, 'potbed', 0, .8, 0)
    zs = h - .034                                               # the broth's face; the pieces two thirds under it
    A, B_ = np.meshgrid(np.linspace(-w + .011, w - .011, 40), np.linspace(d - .011, -d + .011, 22))
    grid(k, np.stack([A, np.full_like(A, zs) + .0012 * vnoise(A * 50, B_ * 50), B_], -1), 'soup', 1, 0)
    for _ in range(170):                                        # beads of fat, crumbs, rings of scallion
        x, y = R.uniform(-w + .02, w - .02), R.uniform(-d + .02, d - .02)
        q_ = R.uniform(.003, .010)
        lathe(k, (x, zs + .0016, y), [(q_, 0), (q_ * .86, .0009), (q_ * .74, .0003)] if q_ > .005 else [(q_, 0), (0, .001)], R.choice(['egg', 'pale', 'egg', 'leaf']), 'v', 12, 1.3, .2)
    z = zs - .003
    kinds = ['daikon', 'egg', 'chikuwa', 'hanpen', 'konnyaku', 'ganmo', 'kombu', 'tsukune']
    R.shuffle(kinds)
    for i in range(3):
        for j in range(2):
            x, y = -w + (i + .5) * 2 * w / 3, -d + (j + .5) * d
            q = kinds[i * 2 + j]
            for n in range(R.randint(10, 12)):
                u, v = x + ((n % 4) - 1.5) * .066 + R.uniform(-.011, .011), y + (n // 4 - 1) * .070 + R.uniform(-.010, .010)
                u, v = min(max(u, x - .105), x + .105), min(max(v, y - .075), y + .075)
                e = k.at(u, z + R.uniform(-.014, .004) - .004 * (n > 5), v, R.uniform(0, 180), R.uniform(-16, 16), R.uniform(-16, 16))
                e.M = e.M * R.uniform(.62, .90)                 # (bite-sized)
                if q == 'daikon':
                    lathe(e, (0, 0, 0), [(0, -.02), (.036, -.02), (.043, -.012), (.043, .012), (.036, .020), (.020, .021), (0, .020)], q, 'v', 20, (1, .86, .62), .2, tz=[1, 1, .8, .72, .8, 1.05, 1.1])
                elif q == 'egg' and n % 4 == 1:                 # (one cut in two, its yolk)
                    e = k.at(u, zs + .002, v, R.uniform(0, 360), R.uniform(-14, 14), R.uniform(-8, 8))
                    lathe(e, (0, 0, 0), [(0, -.022), (.014, -.018), (.022, -.008), (.0235, 0), (.021, .003), (0, .003)], 'hanpen', 'v', 20, 1, .06, sx=1.3)
                    lathe(e, (.002, .003, 0), [(.0125, 0), (.011, .0035), (0, .005)], 'yolk', 'v', 16, 1, .08)
                elif q == 'kombu':                              # (kelp tied in a knot)
                    t_ = np.linspace(0, 2 * math.pi, 17)
                    tube(e, [(.030 * math.sin(a) + .016 * math.sin(2 * a), .010 * math.sin(3 * a), .022 * math.cos(a) - .012 * math.cos(2 * a)) for a in t_], .0085, 'kombu', 7, 1.5, .2)
                    for d_ in (-1, 1):
                        tube(e, [(0, .004, 0), (d_ * .030, .008, .018), (d_ * .052, .002, .030)], .0075, 'kombu', 6, 1.7)
                elif q == 'tsukune':                            # (three balls on a stick)
                    if n % 2:
                        continue
                    e = k.at(u, z + .006, v, R.uniform(-28, 28) + 90 * (n % 4 == 0), R.uniform(-6, 6), R.uniform(-4, 4))
                    tube(e, [(-.052, 0, 0), (.095, .018, 0)], .0026, 'pale', 5)
                    for d_ in (-.034, 0, .034):
                        ball(e, (d_, .004, 0), R.uniform(.0165, .020), 'ganmo', 12, R.uniform(.75, 1.1), var=.25)
                elif q == 'egg':
                    lathe(e, (0, 0, 0), [(0, -.037), (.013, -.033), (.024, -.020), (.029, -.003), (.027, .012), (.019, .027), (.009, .035), (0, .037)], q, 'u', 18, 1, .25, tz=[.8, .85, 1, 1.05, 1.15, 1.1, 1, .9], sharp=179)
                elif q == 'chikuwa':
                    lathe(e, (0, 0, 0), [(.010, -.05), (.024, -.05), (.026, -.04), (.026, .04), (.024, .05), (.010, .05), (.010, -.05)], q, 'u', 14, 1, .2,
                          tz=[.9, 1.4, 1.2, 1.2, 1.4, .9, .5])
                elif q in ('hanpen', 'konnyaku'):
                    wedge(e, .052 * R.uniform(.82, 1.12), .036 * R.uniform(.7, 1.25), q, (1, .90, .74) if q == 'hanpen' else (1.25, 1.15, 1.0))
                else:
                    ball(e, (0, 0, 0), .036, q, 12, .6, var=.25)
                if q in ('konnyaku', 'chikuwa') and n % 2:
                    tube(e, [(-.02, .01, 0), (.13, .075, .03)], .003, 'pale', 5)
    tube(k, [(.30, z, .1), (.34, z + .12, .16), (.36, z + .26, .22)], .006, 'steel_br', 7)
    lathe(k.at(.30, z, .1), (0, 0, 0), [(0, -.02), (.035, -.01), (.045, .015), (.042, .015), (.03, -.005), (0, -.014)], 'steel_br', 'v', 14)


def interior():
    p = FLOOR                                                    # u = depth, v = height, n = X
    zf = PL
    group('oden_floor')
    G = Fr((0, 0, zf), (1, 0, 0), (0, 1, 0))
    box(G, XB + .1, XF - .050, Y0 + .1, Y1 - .1, -.12, -.026, 'concrete', .001, .5)
    x = XB + .12
    while x < XF - .065:                                         # boards for the customers, tiles in the kitchen
        kit = x < -7.62
        w = .40 if kit else .16
        x1 = min(x + w, -7.62 if kit else XF - .060)
        y = Y0 + .12
        while y < Y1 - .13:
            y1 = min(Y1 - .12, y + (.40 if kit else R.uniform(1.4, 2.8)))
            box(G, x + .002, x1 - .002, y + .002, y1 - .002, -.03, 0, 'tilefloor' if kit else 'plank_in', .003, .75 if not kit else 1, .16)
            y = y1
        x = x1
    # inside: a boarded skirting, posts, beams, the ceiling
    group('oden_room')
    I = Fr((XF - .060, 0, 0), (0, -1, 0), (0, 0, 1))
    planks(I, -Y1 + .12, -Y0 - .12, zf, zf + .95, [flip(DOOR), flip(WIN1), flip(WIN2)], 'plank_in', .14, 0, .018, .9, .12)
    for f, a0, a1, hh in ((Fr((0, Y0 + .125, 0), (-1, 0, 0), (0, 0, 1)), -XF + .13, -XB - .13, [flip(N_KIT)]),
                          (Fr((0, Y1 - .125, 0), (1, 0, 0), (0, 0, 1)), XB + .13, XF - .065, [F_WIN, F_DOOR])):
        planks(f, a0, a1, zf, zf + .95, hh, 'plank_in', .14, 0, .018, .9, .12)
        for r in cells(a0, a1, zf + .95, zf + 1.0, hh):
            box(f, *r, 0, .035, 'dark_in', .005, 1.1)
    zc = 2.98
    box(G, XB + .1, XF - .050, Y0 + .1, Y1 - .1, zc - zf, zc - zf + .03, 'ceil', .001, .8)
    for y in np.arange(Y0 + .9, Y1 - .3, 1.15):
        box(p, y - .055, y + .055, zc - .15, zc, XB + .1, XF - .060, 'dark_in', .008, 1.1)
    box(p, Y0 + .1, Y1 - .1, zc - .24, zc - .02, -7.42, -7.28, 'dark_in', .01, 1.2)
    # the wall between the bar and the kitchen
    xs = -8.95
    op = (16.95, 17.85, zf, 2.25)
    for r in cells(Y0 + .12, Y1 - .12, zf, zc, [op, (19.4, 20.7, 1.35, 1.95)]):
        box(p, *r, xs - .05, xs + .03, 'plaster_in', .002, .95, .02)
    frame(p, *op, .05, xs - .07, xs + .05, 'dark_in', 1.2, sill=0)
    frame(p, 19.4, 20.7, 1.35, 1.95, .04, xs - .07, xs + .06, 'dark_in', 1.2)
    for i in range(3):                                           # its short noren
        a = op[0] + .02 + i * .29
        P = np.array([[(x, z, xs + .07 + .012 * math.sin(x * 26 + i)) for x in np.linspace(a, a + .28, 9)] for z in (1.72, 1.95, 2.2)])
        grid(p, P, 'noren_in', 1, .1, two=.002)
        text(p, 'いらっ'[i], a + .14, 1.94, xs + .086, .15, 'white', 1, .012, .001)
    tube(p, [(op[0], 2.2, xs + .07), (op[1], 2.2, xs + .07)], .011, 'pale', 8)

    # the counter: a thick top, a boarded front, a rail, the raised shelf of the kitchen side
    group('oden_counter')
    c0, c1 = 17.75, 23.10
    xc = -7.02
    for i in range(3):                                          # (three long boards side by side, butterfly keys across the joints)
        c_ = xc - .42 + i * .14
        for a0, a1 in ((c0, 20.1 + .5 * (i % 2)), (20.1 + .5 * (i % 2), c1)):
            box(p, a0 + .0008, a1 - .0008, zf + .98, zf + 1.035, c_ + .0008, c_ + .14 - .0008, 'counter', .004 if i < 2 else .010, 1.05, .16, 1.25, grain=0)
    for a in np.arange(c0 + .6, c1 - .3, .95):
        flat(p, [(a - .03, zf + 1.0356, xc - .176), (a + .03, zf + 1.0356, xc - .176), (a + .010, zf + 1.0356, xc - .14), (a + .03, zf + 1.0356, xc - .104), (a - .03, zf + 1.0356, xc - .104), (a - .010, zf + 1.0356, xc - .14)], [(0, 1, 2), (0, 2, 5), (5, 2, 3), (5, 3, 4)], 'dark_in', 1.3)
    box(p, c0 + .05, c1 - .05, zf + .92, zf + .98, xc - .38, xc - .06, 'dark_in', .006, 1.2)
    planks(p, c0 + .06, c1 - .06, zf, zf + .92, [], 'plank_in', .13, xc - .20, xc - .175, 1.1, .16, foot=(.25, .55))
    box(p, c0 + .06, c1 - .06, zf, zf + .10, xc - .19, xc - .150, 'dark_in', .006, 1)
    box(p, c0, c1, zf + 1.035, zf + 1.17, xc - .45, xc - .405, 'counter', .006, .9)
    box(p, c0, c1, zf + 1.17, zf + 1.195, xc - .58, xc - .38, 'counter', .008, 1.15, .02, 1.25)
    tube(p, [(c0 + .1, zf + .20, xc - .05), (c1 - .1, zf + .20, xc - .05)], .018, 'brass', 10)
    for y in np.linspace(c0 + .2, c1 - .2, 6):
        tube(p, [(y, zf + .20, xc - .05), (y, zf + .20, xc - .17)], .010, 'brass', 8)
    for y in (c0, c1 - .05):
        box(p, y, y + .05, zf, zf + 1.17, xc - 1.02, xc - .17, 'plank_in', .008, 1.05)
    # the cook's side: a steel worktop, the pots sunk in it
    box(p, c0 + .05, c1 - .05, zf + .84, zf + .87, xc - 1.02, xc - .46, 'steel_br', .006, .95)
    for y in np.linspace(c0 + .1, c1 - .1, 7):
        box(p, y - .02, y + .02, zf, zf + .84, xc - 1.0, xc - .96, 'steel', .004)
    box(p, c0 + .08, c1 - .08, zf + .30, zf + .325, xc - .98, xc - .48, 'steel', .004)
    box(p, c0 + .05, c1 - .05, zf, zf + .085, xc - .965, xc - .94, 'dark_in', .004, 1)
    box(p, c0 + .06, c1 - .06, zf + .06, zf + .835, xc - .967, xc - .960, 'dark_in', .001, .8)
    for a0, a1 in ((c0 + .06, 17.914), (21.186, 22.13), (22.14, c1 - .06)):    # (and boards at both ends of them)
        planks(p, a0, a1, zf + .085, zf + .835, [], 'plank_in', .13, xc - .990, xc - .968, 1.1, .14)
    for i, y in enumerate((18.45, 19.55, 20.65)):
        oden_pot(p, y, zf + .84, xc - .74)
        box(p, y - .46, y + .46, zf + .66, zf + .84, xc - .99, xc - .5, 'steel_br', .008, .9)
        box(p, y - .549, y + .549, zf + .652, zf + .845, xc - 1.004, xc - .985, 'steel_br', .004, .95)
        for s_ in (-1, 1):                                      # (two boarded doors under each pot, their pulls)
            a0, a1 = sorted((y + s_ * .006, y + s_ * .530))
            for j in range(4):
                w_ = (a1 - a0) / 4
                box(p, a0 + j * w_ + .0015, a0 + (j + 1) * w_ - .0015, zf + .085, zf + .648, xc - .990, xc - .968, 'plank_in', .003, 1.15, .14, grain=1)
            for z_ in (zf + .13, zf + .56):
                box(p, a0 + .012, a1 - .012, z_, z_ + .05, xc - 1.000, xc - .989, 'dark_in', .003, 1.3)
            tube(p, [(y + s_ * .06, zf + .32, xc - .99), (y + s_ * .06, zf + .32, xc - 1.02), (y + s_ * .06, zf + .44, xc - 1.02), (y + s_ * .06, zf + .44, xc - .99)], .007, 'brass', 7)
        for q in (-.2, .2):                                     # (a gas ring under each half, its hose to the bottle)
            lathe(p, (y + q, zf + .58, xc - .72), [(.03, 0), (.10, .01), (.11, .03), (.09, .045), (.03, .04)], 'iron', 'v', 18, 1.6)
            lathe(p, (y + q, zf + .625, xc - .72), [(.094, 0), (.097, .012), (.090, .014)], 'led', 'v', 18, (.25, .35, 1.2))
        tube(p, [(y - .3, zf + .59, xc - .72), (y + .3, zf + .59, xc - .72)], .012, 'brass', 7)
        tube(p, [(y + .3, zf + .59, xc - .72), (y + .40, zf + .50, xc - .8), (y + .38, zf + .36, xc - .86), (y + .30, zf + .33, xc - .85)], .010, 'pl_red', 7, .8, smooth=5)
        for q in (-.2, 0, .2):
            lathe(p, (y + q, zf + .70, xc - .95), [(.0, -.03), (.026, -.028), (.03, 0)][::-1], 'iron', 'n', 14)
    k = p.at(20.65, zf + .84 + .258, xc - .74)                  # the far pan half under its wooden lid, plates stacked on it
    for i in range(4):
        box(k, -.455 + i * .114, -.344 + i * .114, 0, .020, -.245, .245, 'pale', .004, 1.0, .12, grain=1)
    for z_ in (-.15, .15):
        box(k, -.44, -.01, .020, .045, z_ - .016, z_ + .016, 'pale', .005, .9)
    for j in range(5):
        bowl(k, -.23, .021 + j * .014, 0, .085, .028, 'ceramic' if j % 2 else 'cer_blue')
    # a board, knife, daikon; a bottle warmer; stacks
    box(p, 21.35, 21.85, zf + .87, zf + .90, xc - .92, xc - .62, 'pale', .006, 1.1)
    cyl(p, (21.55, zf + .945, xc - .75), .043, -.13, .10, 'daikon', 'u', 16)
    for i in range(4):
        cyl(p, (21.70 + i * .03, zf + .90 + .008, xc - .72 + i * .02), .043, 0, .014, 'daikon', 'v', 16)
    box(p, 21.42, 21.62, zf + .90, zf + .905, xc - .89, xc - .85, 'steel_br', .001)
    box(p, 21.62, 21.74, zf + .90, zf + .92, xc - .885, xc - .855, 'dark_in', .006)
    k = p.at(22.35, zf + .87, xc - .72)
    box(k, -.20, .20, 0, .16, -.14, .14, 'steel', .01, .95)
    for i in range(3):
        for j in range(2):
            lathe(k, (-.12 + i * .12, .10, -.06 + j * .12), [(.03, 0), (.034, .07), (.02, .12), (.012, .15), (.018, .18), (.012, .18)], 'ceramic', 'v', 14, 1, .1)
    # what stands on the counter, a place for each stool
    for i in range(6):
        y = 18.15 + i * .85
        t = zf + 1.035
        bowl(p, y, t, xc - .16, .078, .06, R.choice(['cer_blue', 'cer_red', 'ceramic']), fill='broth')
        for q, m in ((-.025, 'daikon'), (.028, 'egg')):
            ball(p, (y + q, t + .05, xc - .16 + q * .4), .022, m, 10)
        tube(p, [(y + .11, t + .008, xc - .07), (y + .125, t + .008, xc - .27)], .0035, 'dark_in', 5, 1.5)
        tube(p, [(y + .122, t + .008, xc - .07), (y + .133, t + .008, xc - .27)], .0035, 'dark_in', 5, 1.5)
        if i % 2:
            bottle(p, y - .16, t, xc - .22, 'gl_brown', .27, .034)
            lathe(p, (y - .10, t, xc - .13), [(0, .008), (.026, .008), (.03, .11), (.027, .11), (.024, .012), (0, .012)], 'gl_clear', 'v', 14)
        else:
            lathe(p, (y - .15, t, xc - .2), [(0, 0), (.032, 0), (.038, .04), (.03, .09), (.013, .12), (.02, .14), (.014, .14)], 'ceramic', 'v', 16)
            bowl(p, y - .10, t, xc - .10, .024, .03, 'ceramic')
        # soy, spice, a box of chopsticks
        if i in (1, 3, 5):
            lathe(p, (y + .32, t, xc - .32), [(0, 0), (.03, 0), (.033, .05), (.018, .08), (.018, .10), (0, .11)], 'cer_dark', 'v', 14)
            lathe(p, (y + .39, t, xc - .32), [(0, 0), (.02, 0), (.02, .07), (.022, .072), (.018, .09), (0, .092)], 'pl_red', 'v', 12)
            cyl(p, (y + .25, t, xc - .32), .034, 0, .11, 'dark_in', 'v', 14)
            for q in range(9):
                a = R.uniform(0, 6.28)
                tube(p, [(y + .25, t + .02, xc - .32), (y + .25 + .03 * math.cos(a), t + .22, xc - .32 + .03 * math.sin(a))], .003, 'pale', 4)
        # on the raised shelf: plates stacked, small bowls
        q = zf + 1.195
        for j in range(4):
            bowl(p, y - .2, q + j * .013, xc - .48, .07, .025, 'ceramic' if j % 2 else 'cer_blue')
        for j in range(3):
            bowl(p, y + .05, q + j * .024, xc - .48, .05, .045, R.choice(['cer_red', 'ceramic']))
    for i in range(6):
        stool(p, 18.12 + i * .85 + R.uniform(-.09, .09), zf, -6.55 + R.choice((-.06, 0, .03, .08)))
    # frames, a poster, hooks with a coat and a towel: along the near and front walls
    k = Fr((XF - .080, 0, 0), (0, -1, 0), (0, 0, 1))
    for i, (a, z, w_, h_, m) in enumerate(((-17.15, 1.95, .16, .12, 'pcream'), (-16.80, 2.10, .12, .16, 'paper'), (-16.78, 1.72, .13, .10, 'paper_o'))):
        box(k, a - w_, a + w_, z - h_, z + h_, 0, .018, 'dark_in', .004, 1.4)
        box(k, a - w_ + .02, a + w_ - .02, z - h_ + .02, z + h_ - .02, .017, .020, m, .001, .8)
        for j in range(3):
            lathe(k, (a + (j - 1) * w_ * .5, z - h_ * .2, .020), [(w_ * .28, 0), (0, .001)], R.choice(['cer_dark', 'noren_in', 'cushion']), 'n', 12, 1, .3)
    for a in (-24.20, -24.05, -23.90):
        tube(k, [(a, 1.95, 0), (a, 1.94, .05), (a, 1.97, .06)], .006, 'brass', 6)
    A = np.linspace(-24.30, -24.08, 9)
    grid(k, np.array([[(a, z, .06 + .018 * math.sin(a * 60 + z)) for a in A] for z in (1.15, 1.5, 1.8, 1.94)]), 'noren_in', 1, .1, two=.004)
    grid(k, np.array([[(a, z, .05 + .006 * math.sin(a * 90)) for a in np.linspace(-23.95, -23.85, 5)] for z in (1.55, 1.75, 1.95)]), 'paper_w', 1, .05, two=.003)
    # lamps over the counter: enamel shades on their cords; between them the strips of the menu
    group('oden_pendants')
    for i, y in enumerate((18.3, 19.75, 21.2, 22.65)):
        k = p.at(y, 2.12, xc + .02)
        tube(k, [(0, .16, 0), (0, .84, 0)], .005, 'rubber', 6)
        lathe(k, (0, 0, 0), [(.155, 0), (.160, .004), (.15, .025), (.06, .10), (.035, .13), (.03, .17), (0, .175)], 'pred', 'v', 26, 1.1)
        lathe(k, (0, 0, 0), [(0, .09), (.055, .09), (.148, .006)], 'white', 'v', 26)
        ball(k, (0, .02, 0), .042, 'bulb', 14)
        light('oden_l_bar%d' % i, 'POINT', tuple(k.w((0, -.05, 0))), 50, (1, .68, .42), .09)
    light('oden_l_pots', 'AREA', (-7.80, 19.6, 2.35), 26, (1, .76, .52), 2.6, .10, aim=(-7.78, 19.6, 0))
    light('oden_l_aisle', 'AREA', (-8.35, 19.8, 1.15), 26, (1, .66, .42), 3.6, .3, aim=(-8.1, 19.8, 0))
    items = ['大根', '玉子', 'ちくわ', 'はんぺん', '牛すじ', 'こんにゃく', '昆布', 'がんも', 'つみれ', '厚揚げ', 'ロールキャベツ', '茶めし', '熱燗', '冷酒', '瓶ビール', 'ラムネ']
    for i, s in enumerate(items):
        strip(p, 18.0 + i * .325, 2.47, -7.265, s, .115, .44, 'paper' if i % 5 else 'paper_r', 'ink' if i % 5 else 'white')

    # the shelves behind the cook
    group('oden_shelves')
    s0, s1 = 18.15, 23.2
    box(p, s0, s1, zf, zf + .82, xs + .03, xs + .40, 'plank_in', .006, .9)
    box(p, s0 - .02, s1 + .02, zf + .82, zf + .86, xs + .03, xs + .44, 'counter', .008, 1)
    n = 9
    for i in range(n):
        a = s0 + (s1 - s0) * i / n
        b = s0 + (s1 - s0) * (i + 1) / n
        box(p, a + .012, b - .012, zf + .06, zf + .78, xs + .40, xs + .415, 'pale', .005, .85, .1)
        lathe(p, ((a + b) / 2 + (.2 if i % 2 else -.2), zf + .45, xs + .415), [(.012, 0), (.012, .012), (.016, .016), (0, .024)], 'brass', 'n', 10)
    for a, b, zz in ((s0, 19.3, (1.42, 1.80, 2.18)), (20.8, s1, (1.42, 1.80, 2.18)), (19.3, 20.8, (2.18,))):
        for z in zz:
            box(p, a, b, z - .025, z, xs + .03, xs + .27, 'plank_in', .005, 1.15)
            for x in (a + .1, b - .1):
                box(p, x - .012, x + .012, z - .14, z - .025, xs + .03, xs + .05, 'dark_in', .003, 1.2)
                tube(p, [(x, z - .13, xs + .045), (x, z - .03, xs + .22)], .008, 'dark_in', 6, 1.2)
            x = a + .07
            while x < b - .06:
                u = R.random()
                c = xs + .15
                if z < 1.5 or u < .62:
                    h = R.uniform(.19, .35)
                    bottle(p, x, z, c + R.uniform(-.03, .03), R.choice(['gl_brown', 'gl_green', 'gl_clear', 'gl_blue', 'gl_brown', 'gl_green', 'ceramic']), h, R.uniform(.034, .047),
                           label=R.choice(['paper_w', 'paper_r', 'paper', 'paper_w']), cap=R.choice(['pl_red', 'pl_yel', 'white', 'dark_in']))
                    x += R.choice((.092, .10, .105, .12, .19))
                elif u < .8:
                    jar(p, x + .02, z, c, R.uniform(.14, .2), .06, R.choice(['cer_blue', 'cer_red', 'ceramic', 'cer_dark']))
                    x += .15
                else:
                    for j in range(R.randint(2, 5)):
                        bowl(p, x + .03, z + j * .022, c, .066, .05, R.choice(['ceramic', 'cer_blue']))
                    x += .165
    t = zf + .86
    lathe(p, (18.5, t, xs + .24), [(0, 0), (.13, 0), (.15, .02), (.15, .20), (.14, .22), (.05, .26), (.02, .26), (.02, .285), (0, .285)], 'pcream', 'v', 24)
    box(p, 18.42, 18.58, t + .04, t + .11, xs + .38, xs + .395, 'pl_red', .006)
    lathe(p, (19.0, t, xs + .22), [(0, 0), (.10, 0), (.12, .03), (.12, .26), (.10, .30), (0, .31)], 'steel', 'v', 22)
    tube(p, [(19.0, t + .05, xs + .34), (19.0, t + .05, xs + .39), (19.0, t + .02, xs + .39)], .010, 'brass', 7)
    for i in range(5):
        for j in range(R.randint(3, 7)):
            bowl(p, 21.2 + i * .19, t + j * .02, xs + .22, .078, .055, ['ceramic', 'cer_blue', 'cer_red', 'ceramic', 'cer_dark'][i])
    box(p, 22.35, 22.85, t, t + .30, xs + .06, xs + .36, 'pdark', .012, 1.3)                                  # (a radio)
    lathe(p, (22.48, t + .15, xs + .36), [(.085, 0), (.085, .008), (.07, .012), (.06, .002), (0, .002)], 'steel', 'n', 20)
    box(p, 22.62, 22.82, t + .17, t + .25, xs + .36, xs + .365, 'paper_o', .002)
    for q in range(3):
        cyl(p, (22.65 + q * .07, t + .09, xs + .36), .018, 0, .018, 'steel_br', 'n', 12)
    # by the fridge: two posters, a shelf of trophies and a radio's twin, hooks with an apron; smoke on the plaster above the pots
    for y, z, w_, h_, col, a_, b_ in ((23.50, 2.20, .17, .25, '#c8402a', '麦酒', '#f0d8a0'), (23.92, 2.24, .16, .22, '#d8b070', '祭', '#a02818'), (23.50, 1.66, .15, .20, '#3a5078', '地酒', '#f0e0c0')):
        k = p.at(y, z, xs + .032, 0, 0, R.uniform(-1.5, 1.5))
        A, B = np.meshgrid(np.linspace(-w_, w_, 5), np.linspace(-h_, h_, 8))
        grid(k, np.stack([A, B, .003 + .010 * np.clip(-B / h_ - .6, 0, 1) ** 2], -1), 'tpaper', al(col), .05, two=.001)
        text(k, a_, 0, h_ * .15, .0045, w_ * (.72 if len(a_) > 1 else 1.1), 'tpaper', al(b_), .03, .001, len(a_) > 1)
        lathe(k, (0, -h_ * .68, .0045), [(w_ * .22, 0), (0, .001)], 'tpaper', 'n', 16, al(b_))
        screws(k, [(q * (w_ - .012), h_ - .012) for q in (-1, 1)], .004, .006, 'brass')
    box(p, 23.74, 24.12, 1.52, 1.545, xs + .03, xs + .19, 'plank_in', .005, 1.2)
    for i, y in enumerate((23.80, 23.90, 24.02)):
        (jar if i % 2 else bottle)(p, y, 1.545, xs + .11, mat=['gl_green', 'cer_red', 'gl_brown'][i], h=.17 + .05 * (i % 2 == 0), r=.036)
    for y in (17.98, 18.06):
        tube(p, [(y, 1.95, xs + .03), (y, 1.93, xs + .08), (y, 1.97, xs + .09)], .006, 'brass', 6)
    A, B = np.meshgrid(np.linspace(17.90, 18.10, 11), np.linspace(1.10, 1.93, 9))
    grid(p, np.stack([A, B, xs + .065 + .014 * np.sin(A * 75 + B * 2)], -1), 'noren_in', 1, .05, two=.003)
    A, B = np.meshgrid(np.linspace(18.0, 23.2, 60), np.linspace(2.30, 2.96, 10))
    # a clock, a print, a calendar, a fridge for the beer
    lathe(p, (20.05, 2.62, xs + .03), [(.17, 0), (.17, .04), (.15, .05), (.145, .03), (0, .03)], 'dark_in', 'n', 30, 1.3)
    lathe(p, (20.05, 2.62, xs + .06), [(.145, 0), (0, .001)], 'white', 'n', 28)
    for a, l, w in ((20, .08, .010), (140, .115, .007)):
        box(p.at(20.05, 2.62, xs + .063, 0, 0, a), -w / 2, w / 2, -.01, l, 0, .003, 'ink', 0)
    for q in range(12):
        box(p.at(20.05, 2.62, xs + .062, 0, 0, q * 30), -.003, .003, .11, .13, 0, .002, 'ink', 0)
    group('oden_room')
    k = Fr((0, Y1 - .125, 0), (1, 0, 0), (0, 0, 1))             # over the far lattice: a shelf of straw-wrapped casks; prints beside it
    box(k, -7.28, -6.08, 2.500, 2.530, 0, .36, 'plank_in', .006, 1.3)
    for x in (-7.16, -6.68, -6.20):
        box(k, x - .018, x + .018, 2.34, 2.50, .0, .035, 'dark_in', .004, 1.3)
        tube(k, [(x, 2.36, .03), (x, 2.49, .28)], .011, 'dark_in', 7, 1.3)
    for i, (x, tx, m) in enumerate(((-7.06, '寿', 'inkred'), (-6.70, '酒', 'ink'), (-6.34, '福', 'inkred'))):
        q = k.at(x, 2.531, .18)
        lathe(q, (0, 0, 0), [(0, 0), (.120, 0), (.148, .03), (.160, .15), (.150, .29), (.128, .325), (0, .330)], 'rope', 'v', 30, (1.25, 1.10, .92), .10)
        for z in (.045, .285):
            lathe(q, (0, z, 0), [(.150, -.011), (.166, -.006), (.168, .004), (.150, .011)], 'rope', 'v', 30, .62)
        for j in range(8):
            a = j * math.pi / 4
            tube(q, [(.153 * math.cos(a), .05, .153 * math.sin(a)), (.166 * math.cos(a + .39), .165, .166 * math.sin(a + .39)), (.156 * math.cos(a + .78), .28, .156 * math.sin(a + .78))], .0055, 'rope', 5, .7)
        a = np.linspace(-.72, .72, 13)
        P = np.array([[(.166 * math.sin(t_), z, .166 * math.cos(t_)) for t_ in a] for z in (.075, .165, .255)])
        grid(q, P, 'paper_w', 1, .03, two=.001)
        text(q, tx, 0, .165, .167, .135, m, 1.1, .02, .001)
    for x, z, w_, h, tx, m in ((-7.62, 2.44, .30, .40, '鍋', 'paper_o'), (-8.02, 2.50, .24, .32, '旬', 'paper_w'), (-8.38, 2.42, .30, .42, '大漁', 'paper_r')):
        box(k, x - w_ / 2, x + w_ / 2, z - h / 2, z + h / 2, 0, .022, 'dark_in', .004, 1.4)
        box(k, x - w_ / 2 + .025, x + w_ / 2 - .025, z - h / 2 + .025, z + h / 2 - .025, .012, .0235, m, .001)
        text(k, tx, x, z, .0235, w_ * .62 if len(tx) == 1 else h * .32, 'white' if m == 'paper_r' else 'ink', 1.1, .015, .001, len(tx) > 1)
    # a narrow shelf along the street windows, for who drinks standing: cups, soy, a dish, a little pine
    box(p, WIN1[0] - .05, WIN2[1] + .02, 1.285, 1.318, XF - .36, XF - .075, 'counter', .008, .42, .02, 1.25)
    for y in (20.72, 21.7, 22.7, 23.6):
        box(p, y - .014, y + .014, 1.10, 1.285, XF - .30, XF - .075, 'dark_in', .004, 1.3)
    t, c_ = 1.318, XF - .22
    for y, h, r, m in ((20.86, .085, .034, 'cer_blue'), (21.34, .075, .030, 'cer_dark'), (21.98, .09, .036, 'cer_dark'), (22.58, .08, .032, 'cer_red')):
        lathe(p, (y, t, c_), [(0, 0), (r * .8, 0), (r, h * .3), (r, h), (r * .88, h), (r * .84, h * .2), (0, h * .15)], m, 'v', 20)
    bowl(p, 21.14, t, c_ - .02, .07, .05, 'cer_red', fill='broth')
    bowl(p, 22.24, t, c_, .075, .035, 'cer_blue')
    for q_ in (-.025, .005, .030):
        ball(p, (22.24 + q_, t + .035, c_ + q_ * .5), .019, 'egg', 10)
    lathe(p, (21.56, t, c_ - .04), [(0, 0), (.028, 0), (.031, .05), (.016, .08), (.016, .095), (0, .105)], 'cer_dark', 'v', 14)
    lathe(p, (21.64, t, c_ - .04), [(0, 0), (.020, 0), (.020, .065), (.022, .067), (.016, .085), (0, .087)], 'pl_red', 'v', 12)
    for y in (21.02, 22.10):
        for q_ in (0, .012):
            tube(p, [(y + q_, t + .006, c_ - .10), (y + q_ * 1.6, t + .006, c_ + .09)], .0035, 'dark_in', 5, 1.5)
    k = Fr((XF - .078, 0, 0), (0, -1, 0), (0, 0, 1))             # over the way out: a shelf of plates on show, its lamp, notices, a row of pegs
    box(k, -20.25, -17.50, 2.455, 2.485, 0, .17, 'plank_in', .006, 1.3)
    for a in (-20.1, -19.3, -18.5, -17.65):
        tube(k, [(a, 2.31, .012), (a, 2.45, .14)], .009, 'iron', 6)
    for i, a in enumerate(np.linspace(-20.05, -17.75, 9)):
        q = k.at(a, 2.486, .085, 0, -13)
        if i % 3 == 2:
            jar(k, a, 2.486, .085, .15 + .03 * (i % 2), .055, ['cer_red', 'cer_dark', 'cer_blue'][i // 3])
            continue
        r = (.115, .095, .125)[i % 3]
        m = ['cer_blue', 'ceramic', 'cer_red', 'ceramic', 'cer_blue'][i % 5]
        lathe(q, (0, r, 0), [(0, -.012), (r * .55, -.010), (r * .97, .010), (r, .014), (r * .58, -.002), (0, -.004)], m, 'n', 30)
        lathe(q, (0, r, .0), [(r * .50, -.001), (r * .42, .001), (r * .36, -.001)], 'white' if m != 'ceramic' else 'cer_blue', 'n', 30)
    for a, tx, m in ((-17.10, '毎度あり', 'paper_o'), (-16.78, '禁煙', 'paper_w')):
        strip(k, a, 1.86, .012, tx, .13, .52 if len(tx) > 2 else .34, m)
    box(k, -17.30, -16.50, 1.50, 1.56, 0, .022, 'dark_in', .005, 1.3)
    for i in range(5):
        tube(k, [(-17.22 + i * .16, 1.53, .02), (-17.22 + i * .16, 1.525, .07), (-17.22 + i * .16, 1.555, .085)], .008, 'brass', 7)
    A, B = np.meshgrid(np.linspace(-.13, .13, 15), np.linspace(-.52, 0, 12))           # (an apron, a towel left on them)
    for a, m, w_ in ((-17.06, 'noren_in', 1.0), (-16.74, 'cloth', .6)):
        sp = .30 + .70 * np.clip(-B / .30, 0, 1) ** .6
        grid(k, np.stack([a + A * w_ * sp, 1.535 + B * (1 if w_ == 1 else .8), .070 + .016 * np.sin(A * 62 + B * 2) * sp + .012 * np.cos(A * 20)], -1), m, 1, .05, two=.003)
    for a in (-19.6, -18.1):
        light('oden_l_exit%d' % int(-a), 'SPOT', (XF - .62, -a, 2.86), 20, (1, .62, .32), .05, aim=(XF - .05, -a, 1.9), spot=95, blend=.9)
        q = Fr((XF - .64, -a, 2.90), (0, -1, 0), (0, 0, 1))
        lathe(q, (0, 0, 0), [(0, .05), (.030, .048), (.040, .02), (.044, -.02)], 'black', 'v', 18, 1.6)
        ball(q, (0, -.005, 0), .026, 'bulb', 10, t=.6)
    k = Fr((-6.1, Y1 - .125, zf), (1, 0, 0), (0, 0, 1))
    k = Fr((-7.45, Y0 + .13, 0), (-1, 0, 0), (0, 0, 1))
    box(k, -.10, .34, 1.45, 2.05, 0, .02, 'dark_in', .004, 1.2)
    box(k, -.07, .31, 1.48, 2.02, .018, .024, 'paper_w', .001)
    text(k, '十二月', .12, 1.95, .024, .09, 'inkred', 1, .012, .001)
    for i in range(31):
        text(k, str(i + 1), -.035 + (i % 7) * .052, 1.84 - (i // 7) * .062, .024, .032, 'ink' if i % 7 else 'pl_red', 1, .01, .001)
    fr = Fr((-7.62, Y1 - .13, zf), (1, 0, 0), (0, 0, 1))
    box(fr, -.33, .33, .02, 1.72, .0, .06, 'steel', .008, .9)
    for x0, x1 in ((-.33, -.29), (.29, .33)):
        box(fr, x0, x1, .02, 1.72, .06, .55, 'steel', .006, .9)
    for z0, z1 in ((.02, .14), (1.52, 1.72)):
        box(fr, -.33, .33, z0, z1, .06, .55, 'steel', .006, .9)
    box(fr, -.29, .29, 1.54, 1.70, .55, .56, 'sign', .003, (.9, .8, .7))
    text(fr, '生ビール', 0, 1.62, .56, .10, 'white', 1.2, .012, .001)
    for z in (.16, .50, .84, 1.18):
        box(fr, -.29, .29, z, z + .012, .06, .52, 'steel_br', .002)
        for i in range(6):
            for j in range(2):
                bottle(fr, -.24 + i * .096, z + .012, .44 - j * .2, ['gl_brown', 'gl_green', 'gl_clear', 'gl_brown'][int(z * 3) % 4], .27, .036)
    box(fr, -.27, .27, 1.495, 1.51, .48, .50, 'tube_w', .002)
    quad(fr, -.29, .29, .14, 1.52, .545, 'glass')
    box(fr, .22, .25, .6, 1.1, .55, .585, 'steel_br', .006)
    light('oden_l_fridge', 'AREA', tuple(fr.w((0, 1.45, .40))), 5, (1, .85, .65), .5, .1, aim=tuple(fr.w((0, 0, .5))))
    # a table for four by the near end, its seats
    group('oden_table')
    k = p.at(16.98, zf, -6.05)
    box(k, -.42, .42, .68, .72, -.45, .45, 'counter', .012, .95, .03, 1.25)
    for sx in (-1, 1):
        for sz in (-1, 1):
            box(k, sx * .36 - .03, sx * .36 + .03, 0, .68, sz * .38 - .03, sz * .38 + .03, 'dark_in', .006, 1.3)
    box(k, -.36, .36, .58, .67, -.37, -.33, 'dark_in', .005, 1.3)
    box(k, -.36, .36, .58, .67, .33, .37, 'dark_in', .005, 1.3)
    bowl(k, -.1, .72, .1, .09, .07, 'cer_blue', fill='broth')
    bowl(k, .2, .72, -.15, .08, .06, 'cer_red', fill='broth')
    bottle(k, .1, .72, .22, 'gl_green', .29, .036)
    lathe(k, (-.25, .72, -.2), [(0, 0), (.032, 0), (.038, .04), (.03, .09), (.013, .12), (.02, .14), (.014, .14)], 'ceramic', 'v', 16)
    for sz in (-1, 1):
        q = p.at(16.98, zf, -6.05 + sz * .72)
        box(q, -.36, .36, .38, .42, -.15, .15, 'plank_in', .01, 1.2)
        for sx in (-1, 1):
            box(q, sx * .30 - .025, sx * .30 + .025, 0, .38, -.12, .12, 'dark_in', .006, 1.3)
        for sx in (-1, 1):
            lathe(q, (sx * .18, .42, 0), [(0, 0), (.13, 0), (.145, .015), (.13, .035), (0, .03)], 'cushion', 'v', 18, .9, .2)
    k = Fr((0, Y0 + .125, 0), (-1, 0, 0), (0, 0, 1))
    for i, (x, s, m) in enumerate(((5.75, '燗酒', 'paper_r'), (6.35, '祭', 'paper'), (6.95, '冬はおでん', 'paper_o'))):
        box(k, x - .20, x + .20, 1.50, 2.08, .0, .012, m, .002, 1)
        text(k, s, x, 1.79, .012, min(.26, .5 / len(s)), 'white' if i == 0 else 'ink', 1, .015, .001, True)
    light('oden_l_table', 'POINT', (-6.05, 16.95, 2.2), 28, (1, .60, .32), .09)
    q = p.at(16.95, 2.32, -6.05)
    ball(q, (0, 0, 0), .15, 'lant_in', 22, 1.0, t=(1, 1, .9))
    for i in range(9):
        z = .15 * math.cos(math.pi * (i + 1) / 10)
        r = math.sqrt(max(0, .15 ** 2 - z * z)) + .001
        lathe(q, (0, z, 0), [(r, -.002), (r + .003, 0), (r, .002)], 'pale', 'v', 22, .8)
    tube(q, [(0, .14, 0), (0, .66, 0)], .005, 'rubber', 5)

    # -- the kitchen
    group('oden_kitchen')
    B = Fr((XB + .125, 0, zf), (0, 1, 0), (0, 0, 1))              # against the back wall, seen from the bar
    box(B, 20.25, 22.15, .0, .80, .0, .58, 'steel', .006, .85)
    for i in range(4):
        box(B, 20.27 + i * .47, 20.72 + i * .47, .06, .76, .58, .592, 'steel_br', .004, .95)
        box(B, 20.40 + i * .47, 20.60 + i * .47, .68, .70, .592, .62, 'steel', .004)
    box(B, 20.23, 22.17, .80, .83, .0, .62, 'steel_br', .005)
    box(B, 20.23, 22.17, .83, 1.10, .0, .02, 'steel_br', .004)
    for a in (20.75, 21.55):                                     # two sinks, their taps, plates drying
        for x0, x1, y0, y1 in ((a - .30, a + .30, .10, .115), (a - .30, a + .30, .50, .515), (a - .30, a - .285, .10, .515), (a + .285, a + .30, .10, .515)):
            box(B, x0, x1, .80, .85, y0, y1, 'steel', .003, .9)
        box(B, a - .285, a + .285, .831, .834, .115, .50, 'pdark', 0, .7)
        tube(B, [(a, 1.0, .02), (a, 1.02, .10), (a, 1.16, .14), (a, 1.18, .24), (a, 1.10, .27)], .012, 'steel_br', 8, smooth=5)
        cyl(B, (a + .08, 1.0, .02), .02, 0, .04, 'pl_blue', 'n', 10)
    for i in range(7):
        bowl(B.at(21.98, .93, .12 + i * .05, 0, 78), 0, 0, 0, .10, .02, 'ceramic', .9)
    # the range, two pots, the hood
    box(B, 19.0, 20.18, 0, .78, .0, .60, 'steel', .008, .8)
    box(B, 19.0, 20.18, .78, .81, .0, .62, 'iron', .004, 1)
    for i, a in enumerate((19.3, 19.88)):
        for rr in (.10, .16):
            lathe(B, (a, .815, .30), [(rr, 0), (rr + .012, .006), (rr, .012), (rr - .012, .006), (rr, 0)], 'iron', 'v', 22, 1.2)
        lathe(B, (a, .835, .30), [(0, 0), (.15, 0), (.17, .02), (.17, .24 + .08 * i), (.18, .245 + .08 * i), (.16, .245 + .08 * i), (.158, .03)], 'steel' if i else 'copper', 'v', 28)
        lathe(B, (a, .835, .30), [(.175, .25 + .08 * i), (.05, .29 + .08 * i), (.03, .29 + .08 * i), (.035, .32 + .08 * i), (0, .33 + .08 * i)], 'steel', 'v', 28)
        for s in (-1, 1):
            tube(B, [(a + s * .17, 1.0, .27), (a + s * .21, 1.0, .27), (a + s * .21, 1.0, .33), (a + s * .17, 1.0, .33)], .007, 'steel', 6)
    for i in range(5):
        cyl(B, (19.12 + i * .23, .68, .60), .025, 0, .03, 'pl_red' if i % 2 else 'iron', 'n', 12)
    h = [(19.0, 20.18, .02, .68, 1.62), (19.35, 19.85, .08, .45, 2.0)]
    P0 = np.array([(19.0, 1.62, .02), (20.18, 1.62, .02), (20.18, 1.62, .70), (19.0, 1.62, .70)])
    P1 = np.array([(19.35, 2.0, .02), (19.85, 2.0, .02), (19.85, 2.0, .40), (19.35, 2.0, .40)])
    P2 = P1 + (0, .65, 0)
    V = np.concatenate([P0, P1, P2])
    T = []
    for r in (0, 4):
        for i in range(4):
            a, b = r + i, r + (i + 1) % 4
            T += [(b, a, a + 4), (b, a + 4, b + 4)]
    flat(B, V, T, 'steel', 1)
    flat(B, V, [t[::-1] for t in T], 'steel', .6)
    box(B, 18.98, 20.20, 1.54, 1.62, .0, .72, 'steel_br', .006)
    for i in range(6):                                           # ladles and pans on a rail
        x = 20.45 + i * .2
        tube(B, [(x, 1.98, .05), (x, 1.72, .05)], .005, 'steel_br', 6)
        lathe(B.at(x, 1.68, .05, 0, 70), (0, 0, 0), [(0, -.02), (.04, -.008), (.055, .01), (.05, .012), (0, -.012)], 'steel_br', 'v', 14)
    tube(B, [(20.3, 2.0, .05), (21.7, 2.0, .05)], .008, 'steel', 7)
    # the big fridge, a rack of sacks and boxes, crates by the door
    box(B, 23.1, 24.2, .04, 1.85, .0, .62, 'steel', .012, .95)
    for x0, x1 in ((23.12, 23.64), (23.66, 24.18)):
        for z0, z1 in ((.08, .92), (.95, 1.80)):
            box(B, x0, x1, z0, z1, .62, .65, 'steel_br', .008, 1, .05)
            box(B, x1 - .06 if x0 < 23.5 else x0 + .03, x1 - .03 if x0 < 23.5 else x0 + .06, z0 + .25, z0 + .60, .65, .685, 'iron', .005)
    for x in (22.3, 22.95):
        box(B, x, x + .03, 0, 1.9, .0, .03, 'steel', .003)
        box(B, x, x + .03, 0, 1.9, .42, .45, 'steel', .003)
    for j, z in enumerate((.25, .75, 1.25, 1.75)):
        box(B, 22.3, 22.98, z, z + .02, .0, .45, 'steel', .003)
        for i in range(3):
            if j % 2:
                jar(B, 22.42 + i * .22, z + .02, .22, .22, .085, ['cer_dark', 'ceramic', 'cer_blue'][i])
            else:
                box(B, 22.33 + i * .215, 22.53 + i * .215, z + .02, z + R.uniform(.18, .34), .05, .40, R.choice(['crate', 'paper_w', 'pale']), .006, .9, .2)
    k = Fr((-9.02, 0, zf), (0, -1, 0), (0, 0, 1))
    crate(k, -21.4, 0, .24)
    crate(k, -21.4, .31, .24, 'pl_red')
    crate(k, -21.95, 0, .24, 'pl_red')
    for i in range(3):
        lathe(k, (-22.8 + i * .03, i * .17, .26), [(0, 0), (.19, 0), (.23, .04), (.23, .13), (.19, .17), (0, .17)], 'cloth', 'v', 20, .95, .1, sx=1.35)
    text(k, '米', -22.75, .43, .49, .13, 'inkred', 1, .015, .001)
    for z, d_ in ((.55, .34), (1.00, .34), (1.42, .28), (1.80, .24)):
        box(k, -19.05, -18.05, z - .025, z, .0, d_, 'steel', .004, 1)
        for x in (-19.02, -18.10):
            box(k, x, x + .025, z - .4 if z > .6 else 0, z, d_ - .03, d_ - .005, 'steel', .002, .9)
        x = -18.96
        while x < -18.16:
            q = R.random()
            if q < .45:
                rr = R.uniform(.07, .11)
                lathe(k, (x + rr, z, d_ / 2), [(0, 0), (rr * .92, 0), (rr, .01), (rr, R.uniform(.08, .16)), (rr * 1.06, R.uniform(.165, .17)), (rr * .94, .16), (rr * .92, .02), (0, .015)], R.choice(['steel', 'copper', 'steel_br']), 'v', 22)
                x += rr * 2 + .03
            elif q < .75:
                for i in range(R.randint(3, 6)):
                    bowl(k, x + .07, z + i * .024, d_ / 2, .068, .05, R.choice(['ceramic', 'cer_blue', 'cer_red']))
                x += .17
            else:
                jar(k, x + .05, z, d_ / 2, R.uniform(.12, .2), .05, R.choice(['cer_dark', 'ceramic', 'cer_blue']))
                x += .13
    tube(k, [(-19.02, 2.12, .05), (-18.08, 2.12, .05)], .008, 'steel', 7)
    for i in range(6):
        x = -18.95 + i * .155
        tube(k, [(x, 2.12, .05), (x, 1.96, .05)], .004, 'steel_br', 5)
        lathe(k.at(x, 1.93, .05, 0, 80), (0, 0, 0), [(0, -.02), (.045, -.006), (.058, .014), (.052, .015), (0, -.012)], R.choice(['steel_br', 'copper']), 'v', 14)
    box(B, 17.0, 17.72, .0, .06, .0, .9, 'tilefloor', .004, 1.3)
    for z in (.7, 1.5):                                          # shelves by the alcove's side
        box(B, 16.3, 17.6, z, z + .03, .0, .32, 'plank_in', .005, 1.1)
        for i in range(7):
            jar(B, 16.42 + i * .17, z + .03, .17, R.uniform(.15, .24), .065, R.choice(['ceramic', 'cer_dark', 'cer_blue', 'pl_red']))
    light('oden_l_kitchen', 'AREA', (-9.7, 20.9, 2.85), 60, (1, .86, .66), 1.2, .15, aim=(-9.7, 20.9, 0))
    box(p, 20.3, 21.5, 2.88, 2.95, -9.76, -9.64, 'pcream', .006)
    box(p, 20.33, 21.47, 2.86, 2.885, -9.73, -9.67, 'tube_w', .01)

    # -- the loft: boards, a paper lamp, a low table, chests, bedding
    group('oden_loft')
    z = 3.06
    G2 = Fr((0, 0, z), (1, 0, 0), (0, 1, 0))
    x = XB + .15
    while x < XF - .15:
        box(G2, x + .002, min(x + .22, XF - .14) - .002, Y0 + .1, Y1 - .1, 0, .03, 'plank_in', .003, .8, .15)
        x += .22
    q = Fr((XR, 0, z + .03), (0, 1, 0), (0, 0, 1))
    box(q, 19.6, 20.6, .28, .32, -.35, .35, 'counter', .01, .9)
    for sx in (19.68, 20.52):
        for sz in (-.28, .28):
            box(q, sx - .025, sx + .025, 0, .28, sz - .025, sz + .025, 'dark_in', .005, 1.3)
    for i, (a, s) in enumerate(((19.3, 0), (20.9, 0))):
        box(q, a - .22, a + .22, 0, .07, -.22, .22, 'noren_in' if i else 'cushion', .03, 1)
    for i in range(3):
        box(q, 22.6, 23.6, i * .13, .12 + i * .13, -.7, .7, ['cloth', 'noren_in', 'cushion'][i], .045, 1, .1)
    for i, (a, b, w, h, d) in enumerate(((17.0, -.9, .5, .42, .4), (17.0, -.9, .42, .30, .35), (17.7, -.95, .45, .5, .4), (16.9, .8, .6, .36, .45), (17.7, .85, .4, .45, .4))):
        zz = .42 if i == 1 else 0
        box(q, a - w / 2, a + w / 2, zz, zz + h, b - d / 2, b + d / 2, 'crate' if i % 2 else 'pale', .01, .9, .15)
        box(q, a - w / 2 - .003, a + w / 2 + .003, zz + h * .8, zz + h * .84, b - d / 2 - .003, b + d / 2 + .003, 'dark_in', .002)
    lathe(q, (20.05, .55, 0), [(0, 1.0), (.02, 1.0), (.18, .95), (.24, .82), (.2, .66), (.05, .6)][::-1], 'lant_in', 'v', 24, 1.0)
    tube(q, [(20.05, 1.55, 0), (20.05, 2.35, 0)], .005, 'rubber', 5)
    light('oden_l_loft', 'POINT', (XR, 19.2, 4.05), 60, (1, .62, .34), .12)
    for x0, x1, z0, z1 in ((-10.0, -8.35, 3.09, 4.2), (-7.35, -5.6, 3.09, 4.2)):                            # (a screen cuts the loft in two: behind it the far room, hardly lit)
        box(p, 21.55, 21.60, z0, z1, x0, x1, 'plank_in', .004, .8)
    light('oden_l_loft2', 'POINT', (XR, 22.3, 4.3), 7, (1, .58, .30), .10)
    for i, (a, h_) in enumerate(((.0, .34), (.42, .22), (-.45, .42))):                                      # things under each window
        box(q, 16.55, 16.95, 0, h_, a - .18, a + .18, 'crate' if i else 'pale', .01, 1, .1)
        box(q, 23.75, 24.05, 0, h_ + .1, a - .2, a + .16, 'pale' if i else 'crate', .01, 1, .1)
    light('oden_l_store', 'POINT', (-9.7, 23.2, 2.3), 16, (1, .72, .46), .08)
    light('oden_l_store2', 'POINT', (-9.6, 16.9, 2.35), 14, (1, .60, .32), .08)


def build(collection):
    """the whole part, into the collection; the objects it made"""
    R.seed(7)
    BK.clear()
    LIGHTS.clear()
    shell()
    roof()
    painted_side()
    alcove()
    sides()
    pavement()
    interior()
    room_by_the_street()
    return flush(collection)


# ================================================================ the proofs: neighbours in place (not exported), dusk, cameras
def context(coll):
    """what stands round it in the painting, roughly, for the proofs only: ground, road, the machines' canopy, the tree"""
    group('ctx_ground')
    G = Fr((0, 0, 0), (1, 0, 0), (0, 1, 0))
    box(G, -90, 90, -60, 120, -.3, 0, 'ctx_road', .001, 1, 0)
    for q in ((-60, -2.96, -40, 11.2), (-60, -2.96, 25.6, 28.64), (-60, XF, 24.45, 25.6), (-60, -9.7, 11.2, 24.45), (-9.7, XB - .1, Y0, 24.45)):
        box(G, *q, -.1, TR, 'slab', .001, (.95, .9, .95), 0)
    for i in range(60):
        box(G, -2.955, -2.80, -31 + i + .003, -30 + i - .003, -.1, TR + .004, 'stone', .015, 1.1, .1)
    for i in range(30):
        box(G, -2.96 - i, -3.95 - i, 28.645, 28.80, -.1, TR + .004, 'stone', .015, 1.1, .1)
    a = flush(coll)
    group('ctx_near')
    # the canopy of the drinks machines and its post (columns to 383, rows 551 to 577), the machines' side
    D = 12.4
    P = lambda x, y, d=D: ((x - CX) * d / F, EYE + (CY - y) * d / F)
    n = Fr((0, D, 0), (1, 0, 0), (0, 0, 1))
    x0, z0 = P(329, 571)
    x1, z1 = P(381, 577)
    k = Fr((x1, D, z1), (1, .0, -(z0 - z1) / (x0 - x1) * -1), (0, 0, 1))
    k = Fr((x1, D, z1), (x1 - x0, 0, z1 - z0), (0, 0, 1))
    box(k, -1.6, 0, 0, .12, -.05, .05, 'eave', .005, (1.5, 1.1, .8), 0)
    for i in range(12):
        lathe(k, (-.03 - i * .078, .165, .06), [(.036, 0), (.036, .02), (.02, .03), (0, .02)], 'kawara', 'n', 14, 1.4)
        lathe(k, (-.03 - i * .078, .165, -.6), [(.034, 0), (.034, .65)], 'kawara', 'n', 10, 1.0)
    a0, _ = P(343.5, 600)
    a1, _ = P(351.5, 600)
    box(n, a0, a1, TR, 2.05, -.05, .05, 'pnavy', .004, .5)
    box(n, a0 - 1.3, a0 - .01, TR, 1.9, -.6, .3, 'pdark', .01, 1)
    b = flush(coll)
    group('ctx_tree')
    rr = random.Random(3)
    c, r = P(386, 465, 14.6), 2.35 * .52
    cx, cz = (372 - CX) * 14.6 / F, EYE + (CY - 474) * 14.6 / F
    tube(FLOOR, [(14.6, 0, cx - .6), (14.6, cz - .6, cx - .4), (14.6, cz, cx)], .09, 'timber', 10)
    ball(FLOOR, (14.6, cz - .1, cx), 1.0, 'ctx_leaf', 24, 1.05, t=.35)
    blooms = [(rr.uniform(-1, 1), rr.uniform(-2.6, .4)) for _ in range(34)]
    blooms = [np.array([math.sqrt(1 - u * u) * math.cos(w), math.sqrt(1 - u * u) * math.sin(w), u]) for u, w in blooms]
    for i in range(15000):
        u, w = rr.uniform(-1, 1), rr.uniform(0, 6.283)
        s = math.sqrt(1 - u * u)
        q = rr.uniform(.86, 1.02) if rr.random() < .8 else rr.uniform(.7, .9)
        v = np.array([s * math.cos(w), s * math.sin(w), u])
        p = np.array([cx, 14.6, cz]) + v * q * (1.25, 1.1, 1.22 if u > 0 else 1.15)
        l = rr.uniform(.06, .11)
        bl = max(float(v @ b) for b in blooms) > .988 and rr.random() < .85
        f = Fr(p, v + [rr.uniform(-1, 1) for _ in range(3)], np.cross(v, (.3, .2, 1)) + [rr.uniform(-.4, .4) for _ in range(3)])
        grid(f, [[(-l * .3, 0, 0), (l * .3, 0, 0)], [(-l * .1, l, .01), (l * .1, l, .01)]], 'ctx_bloom' if bl or rr.random() < .03 else 'ctx_leaf', 1, .45)
    X0, X1 = [(x - CX) * 46.5 / F for x in (488, 610)]          # the grey house across the street, the mountain's foot behind
    box(G, X0, X1, 46.5, 52, 0, EYE + (CY - 467) * 46.5 / F, 'ctx_grey', .02, 1, 0)
    n = Fr((0, 300, 0), (1, 0, 0), (0, 0, 1))
    quad(n, -150, 100, -3, 75, 0, 'ctx_haze')
    c_ = flush(coll)
    return a, b, c_


MATS.update({'ctx_road': ('concrete', '#3c3c50', .35, {}), 'ctx_leaf': ('plain', '#2a2c44', .7, {}), 'ctx_haze': ('glow', '#5f4652', 1, {'emit': 1.0}), 'ctx_grey': ('concrete', '#3f3858', .9, {}), 'ctx_bloom': ('plain', '#b04a60', .7, {})})


def dusk(sc, k=1.0):
    """the kit's evening: as it is for the painting's camera, stronger for the views from round it"""
    kit.evening_light(strength=k, bloom=.55)


def camera(sc, name, loc=None, aim=None, lens=35):
    if loc is None:
        return kit.painting_camera()
    d = bpy.data.cameras.new(name)
    o = bpy.data.objects.new(name, d)
    sc.collection.objects.link(o)
    d.clip_end = 500
    if loc is not None:
        o.location = loc
        d.lens = lens
        o.rotation_euler = (Vector(aim) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    return o


LAMPS = 1.7
LEVEL = 1.9                                                      # the evening's strength for the views from round it
CROP = (340, 440, 520, 712)                                      # the painting's crop of the comparison
VIEWS = {  # name: (eye, aim, lens, size)
    'angle_door': ((-3.25, 17.05, 1.72), (-6.9, 20.7, 1.50), 25, (1100, 900)),
    'angle_win': ((-3.55, 20.75, 1.80), (-6.6, 23.8, 1.60), 26, (1100, 900)),
    'room': ((-8.15, 17.9, 2.02), (-5.55, 22.6, 1.45), 20, (1500, 1000)),
    'close': ((-1.5, 15.9, 1.9), (-5.2, 19.6, 1.95), 27, (1500, 1000)),
    'street': ((3.6, 13.2, 3.4), (-6.3, 20.4, 2.35), 32, (1300, 900)),
    'corner': ((-.4, 32.5, 3.4), (-7.0, 21.2, 2.3), 33, (1300, 900)),
    'back': ((-17.6, 26.6, 4.2), (-9.0, 20.2, 2.3), 29, (1500, 1000)),
    'yard': ((-18.6, 13.4, 3.6), (-9.2, 19.6, 2.4), 30, (1300, 900)),
    'alcove': ((-4.3, 11.9, 2.1), (-6.2, 16.1, 1.55), 33, (1100, 900)),
    'counter': ((-5.80, 17.55, 2.12), (-7.62, 20.0, 1.22), 20, (1400, 950)),
    'pots': ((-8.35, 17.75, 2.0), (-7.45, 19.6, 1.12), 24, (1400, 950)),
    'above': ((2.5, 11.0, 12.5), (-7.6, 20.4, 2.2), 36, (1300, 900)),
    'gable': ((-7.4, 34.2, 2.6), (-7.7, 24.0, 2.7), 34, (1300, 900)),
    'near': ((-9.6, 7.6, 3.1), (-7.4, 18.0, 2.5), 34, (1300, 900)),
    'behind': ((-21.5, 20.0, 3.4), (-9.0, 20.3, 2.6), 34, (1300, 900)),
    'top': ((1.0, 13.0, 11.5), (-7.9, 20.4, 1.4), 38, (1400, 1050)),
}


def render(path, sc, cam, size, spp, border=None, scale=1):
    r = sc.render
    sc.camera = cam
    r.resolution_x, r.resolution_y = size
    r.resolution_percentage = int(100 * scale)
    r.use_border = r.use_crop_to_border = border is not None
    if border:
        r.border_min_x, r.border_max_x = border[0] / size[0], border[2] / size[0]
        r.border_min_y, r.border_max_y = 1 - border[3] / size[1], 1 - border[1] / size[1]
    kit.quality(samples=spp)
    sc.cycles.adaptive_threshold = .03
    sc.cycles.max_bounces, sc.cycles.diffuse_bounces, sc.cycles.glossy_bounces, sc.cycles.transmission_bounces = 7, 3, 2, 4
    r.image_settings.file_format = 'JPEG' if path.endswith('.jpg') else 'PNG'
    r.filepath = path
    bpy.ops.render.render(write_still=True)


def main():
    av = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    opt = lambda k, d=None: av[av.index(k) + 1] if k in av else d
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    sc = bpy.context.scene
    coll = bpy.data.collections.new('oden')
    sc.collection.children.link(coll)
    obs = build(coll)
    print('triangles', sum(len(o.data.polygons) for o in obs if o.type == 'MESH'), 'objects', len(obs))
    d = opt('--render')
    if '--glb' in av or not d:
        export(obs, os.path.abspath(opt('--out', OUT)))
        bpy.context.window.scene = sc
    if d:
        d = os.path.abspath(d)
        os.makedirs(d, exist_ok=True)
        cc = bpy.data.collections.new('context')
        sc.collection.children.link(cc)
        ctx = context(cc)
        near = ctx[1] + ctx[2]
        spp = int(opt('--spp', 64))
        k = float(opt('--scale', 1))
        only = opt('--only')
        if '--orbit' in av:
            for o in near:
                o.hide_render = True
            dusk(sc, LEVEL)
            for o in obs:
                if o.type == 'LIGHT':
                    o.data.energy = o.data['e0'] * LAMPS
            a, b = (int(x) for x in opt('--part', '0/1').split('/'))
            orbit(sc, d, int(opt('--frames', 240)), spp, (a, b))
            return
        if '--sheet' in av:
            sheet(d)
            return
        if '--film' in av:
            film(d, int(opt('--fps', 24)))
            return
        only = only.split(',') if only else ['front'] + list(VIEWS)
        for v in only:
            painted = v == 'front'
            for o in [o for o in sc.collection.objects if o.type == 'LIGHT']:
                bpy.data.objects.remove(o)
            dusk(sc, 1.0 if painted else LEVEL)
            for o in obs:                                       # (the brighter views are one longer exposure: lamps and sky alike)
                if o.type == 'LIGHT':
                    o.data.energy = o.data.get('e0', o.data.energy) * (1 if painted else LAMPS)                    # (the painting's shade is deeper than what the other views need)
            for o in near:
                o.hide_render = not painted
            roofless = v == 'top'
            for o in obs:
                o.hide_render = roofless and (o.name.split('.')[0] in ('oden_roof', 'oden_rooftop', 'oden_loft', 'oden_gables', 'oden_sign', 'oden_alcove_roof') or o.name in ('oden_l_loft', 'oden_l_sign'))
            if roofless:
                cut_above(coll, obs, 2.9)
            if painted:
                render(os.path.join(d, 'front.png'), sc, camera(sc, 'painting'), (W, H), spp, CROP, 6 * k)
                compare(d)
                interior_proof(d)
                exposures(d)
            else:
                e, a, l, s = VIEWS[v]
                render(os.path.join(d, v + '.png'), sc, camera(sc, v, e, a, l), s, spp, None, k)


def compare(d):
    """the render's crop beside the poster's, both at the same size"""
    a = bpy.data.images.load(os.path.join(d, 'front.png'), check_existing=False)
    p = bpy.data.images.load(POSTER, check_existing=False)
    w, h = a.size
    A = np.array(a.pixels[:], np.float32).reshape(h, w, -1)[:, :, :3]
    pw, ph = p.size
    P = np.array(p.pixels[:], np.float32).reshape(ph, pw, -1)[:, :, :3]
    x0, y0, x1, y1 = CROP
    P = P[ph - y1:ph - y0, x0:x1]
    iy, ix = (np.arange(h) * P.shape[0] // h), (np.arange(w) * P.shape[1] // w)
    o = np.zeros((h, 2 * w + 24, 4), np.float32) + 1
    o[:, :w, :3], o[:, w + 24:, :3] = A, P[iy][:, ix]
    im = bpy.data.images.new('compare', 2 * w + 24, h)
    im.pixels[:] = o.ravel()
    im.filepath_raw, im.file_format = os.path.join(d, 'compare.png'), 'PNG'
    im.save()


OPENINGS = {'door': (421, 576, 463, 622), 'windows': (464, 564, 500, 622), 'noren': (420, 524, 466, 584)}


def interior_proof(d):
    """each opening of the painting, four times larger and more, beside the same crop of the render"""
    a, p = kit.read_png(os.path.join(d, 'front.png')), kit.poster()
    k = a.shape[0] / (CROP[3] - CROP[1])
    rows = []
    for x0, y0, x1, y1 in OPENINGS.values():
        h, w = 12 * (y1 - y0), 12 * (x1 - x0)
        iy, ix = (np.arange(h) / 12), (np.arange(w) / 12)
        q = a[np.clip(((iy + y0 - CROP[1]) * k).astype(int), 0, a.shape[0] - 1)][:, np.clip(((ix + x0 - CROP[0]) * k).astype(int), 0, a.shape[1] - 1)]
        rows.append((q, p[(iy + y0).astype(int)][:, (ix + x0).astype(int)]))
    H_ = max(q.shape[0] for q, _ in rows)
    out = []
    for q, t in rows:
        for m in (q, np.ones((q.shape[0], 8, 3), np.float32), t, np.ones((q.shape[0], 30, 3), np.float32)):
            out.append(np.concatenate([m, np.ones((H_ - m.shape[0], m.shape[1], 3), np.float32)], 0))
    kit.write_png(os.path.join(d, 'interior.png'), np.concatenate(out, 1)[:, :-30])


def exposures(d):
    """the main surfaces against the poster's: the ratio of their lightness, 0.8 to 1.2 wanted"""
    a, p = kit.read_png(os.path.join(d, 'front.png')), kit.poster()
    k = a.shape[0] / (CROP[3] - CROP[1])
    for n, (x0, y0, x1, y1) in dict(boards=(401, 600, 417, 660), low_boards=(470, 625, 495, 650), door_low=(426, 630, 458, 665), alcove_lit=(362, 602, 374, 622), alcove_dark=(385, 580, 397, 595),
                                    eave=(480, 541, 500, 546), noren=(434, 545, 456, 578), sign=(481, 497, 502, 520), lantern=(405, 546, 416, 562), door_panes=(424, 579, 459, 619),
                                    window1=(467, 568, 480, 618), window2=(482, 568, 495, 618), roof=(458, 502, 472, 514), transom=(429, 548, 431, 570), edge=(480, 536, 502, 540), right_pave=(480, 672, 500, 678), pool=(415, 699, 445, 705), slabs=(430, 685, 470, 692), pavement=(420, 688, 470, 700)).items():
        q = a[int((y0 - CROP[1]) * k):int((y1 - CROP[1]) * k), int((x0 - CROP[0]) * k):int((x1 - CROP[0]) * k)].reshape(-1, 3).mean(0) * 255
        t = p[y0:y1, x0:x1].reshape(-1, 3).mean(0) * 255
        print('exposure %-11s render (%3.0f %3.0f %3.0f)  poster (%3.0f %3.0f %3.0f)  x%.2f' % (n, *q, *t, (q @ (.3, .59, .11)) / (t @ (.3, .59, .11))), flush=True)


EIGHT = ('street', 'close', 'corner', 'gable', 'back', 'behind', 'near', 'above')


def sheet(d):
    """views.png: the eight angles on one sheet"""
    t = []
    for v in EIGHT:
        a = kit.read_png(os.path.join(d, v + '.png'))
        iy, ix = np.arange(500) * a.shape[0] // 500, np.arange(740) * a.shape[1] // 740
        t.append(a[iy][:, ix])
    kit.write_png(os.path.join(d, 'views.png'), np.concatenate([np.concatenate(t[i:i + 2], 1) for i in range(0, 8, 2)], 0))


def orbit(sc, d, n, spp, part):
    """300 degrees round it, n frames; part = (i, k): this process does the frames i, i + k, ... The film: ffmpeg"""
    fd = os.path.join(d, 'frames')
    os.makedirs(fd, exist_ok=True)
    cam = camera(sc, 'orbit', (0, 0, 0), (0, 1, 0), 30)
    c = Vector((-7.5, 20.2, 2.25))
    for i in range(part[0], n, part[1]):
        t = i / (n - 1)
        e = t - math.sin(2 * math.pi * t) / (2 * math.pi) * .35
        a = math.radians(-62 + 300 * e)
        r = 11.6 + .8 * math.cos(2 * a)
        cam.location = (c.x + r * math.cos(a), c.y + r * math.sin(a), 3.7 + 1.1 * math.sin(math.pi * t))
        cam.rotation_euler = (c - cam.location).to_track_quat('-Z', 'Y').to_euler()
        f = os.path.join(fd, 'f%04d.png' % i)
        if not os.path.exists(f):
            render(f, sc, cam, (960, 540), spp)


def film(d, fps):
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', str(fps), '-i', os.path.join(d, 'frames', 'f%04d.png'),
                    '-c:v', 'libx264', '-preset', 'slow', '-b:v', '4300k', '-maxrate', '6000k', '-bufsize', '8000k', '-pix_fmt', 'yuv420p',
                    '-movflags', '+faststart', os.path.join(d, 'orbit.mp4')], check=True)


def bake(names, px=384):
    """each procedural material on a 2 m square, as images that tile: {name: (colour, roughness, normal)}"""
    sc = bpy.data.scenes.new('bake')
    bpy.context.window.scene = sc
    sc.render.engine = 'CYCLES'
    sc.cycles.samples, sc.cycles.use_denoising, sc.cycles.device = 4, False, 'CPU'
    sc.render.bake.margin = 0
    me = bpy.data.meshes.new('sq')
    me.from_pydata([(0, 0, 0), (2, 0, 0), (2, 2, 0), (0, 2, 0)], [], [(0, 1, 2, 3)])
    uv = me.uv_layers.new(name='UVMap')
    for i, c in enumerate(((0, 0), (1, 0), (1, 1), (0, 1))):
        uv.data[i].uv = c
    me.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT').data.foreach_set('color', [1.0] * 16)
    ob = bpy.data.objects.new('sq', me)
    sc.collection.objects.link(ob)
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    me.materials.append(None)
    out = {}
    ram = np.clip(np.minimum(np.arange(px), px - 1 - np.arange(px)) / (px * .09), 0, 1)
    ram = ram * ram * (3 - 2 * ram)

    def tile(A):                                                # the borders melt into the same image moved by half
        for ax in (0, 1):
            w = ram.reshape((-1, 1, 1) if ax == 0 else (1, -1, 1))
            A = A * w + np.roll(A, px // 2, ax) * (1 - w)
        return A
    for n in names:
        kind = MATS[n][0]
        m = material(n)
        me.materials[0] = m
        t = m.node_tree
        im = {}
        b = next(x for x in t.nodes if x.type == 'BSDF_PRINCIPLED')
        o = next(x for x in t.nodes if x.type == 'OUTPUT_MATERIAL')
        e = t.nodes.new('ShaderNodeEmission')
        nd = t.nodes.new('ShaderNodeTexImage')
        t.nodes.active = nd
        for what in ('c', 'r', 'n'):
            if what == 'n' and kind in ('plain', 'glow', 'paper'):
                continue
            i = bpy.data.images.new('%s_%s' % (n, what), px, px, float_buffer=True)
            i.colorspace_settings.name = 'Non-Color'
            nd.image = i
            if what == 'n':
                t.links.new(b.outputs[0], o.inputs[0])
                bpy.ops.object.bake(type='NORMAL', margin=0)
            else:
                t.links.new(b.inputs[('Emission Color' if kind == 'glow' else 'Base Color') if what == 'c' else 'Roughness'].links[0].from_socket, e.inputs[0])
                t.links.new(e.outputs[0], o.inputs[0])
                bpy.ops.object.bake(type='EMIT', margin=0)
            A = np.array(i.pixels[:], np.float32).reshape(px, px, 4)
            im[what] = tile(A[:, :, :3]) if kind != 'brick' else A[:, :, :3]
            bpy.data.images.remove(i)
        t.links.new(b.outputs[0], o.inputs[0])
        t.nodes.remove(e)
        t.nodes.remove(nd)
        out[n] = im
    bpy.data.objects.remove(ob)
    return out


def slim(path):
    """the vertex colours from floats to bytes (a third of the file less)"""
    import json
    import struct
    b = open(path, 'rb').read()
    n = struct.unpack('<I', b[12:16])[0]
    g, B = json.loads(b[20:20 + n]), b[28 + n:]
    col = {p['attributes']['COLOR_0'] for m in g['meshes'] for p in m['primitives'] if 'COLOR_0' in p['attributes']}
    data = [B[v.get('byteOffset', 0):v.get('byteOffset', 0) + v['byteLength']] for v in g['bufferViews']]
    for i in col:
        a = g['accessors'][i]
        w = 3 if a['type'] == 'VEC3' else 4
        if a['componentType'] != 5126:
            continue
        x = np.frombuffer(data[a['bufferView']], np.float32).reshape(-1, w)[:, :3]
        x = np.concatenate([x, np.ones((len(x), 1))], 1)
        data[a['bufferView']] = np.clip(np.round(x * 255), 0, 255).astype(np.uint8).tobytes()
        a.update(type='VEC4', componentType=5121, normalized=True)
        a.pop('min', None), a.pop('max', None)
    for i in {p['attributes']['NORMAL'] for m in g['meshes'] for p in m['primitives']}:
        a = g['accessors'][i]                                   # (the normals in bytes: KHR_mesh_quantization, read without any decoder)
        x = np.frombuffer(data[a['bufferView']], np.float32).reshape(-1, 3)
        q = np.zeros((len(x), 4), np.int8)
        q[:, :3] = np.clip(np.round(x * 127), -127, 127)
        data[a['bufferView']] = q.tobytes()
        g['bufferViews'][a['bufferView']]['byteStride'] = 4
        a.update(componentType=5120, normalized=True)
        a.pop('min', None), a.pop('max', None)
    for k in ('extensionsUsed', 'extensionsRequired'):
        g[k] = sorted(set(g.get(k, [])) | {'KHR_mesh_quantization'})
    out = b''
    for v, d in zip(g['bufferViews'], data):
        out += b'\0' * (-len(out) % 4)
        v['byteOffset'], v['byteLength'] = len(out), len(d)
        out += d
    out += b'\0' * (-len(out) % 4)
    g['buffers'] = [{'byteLength': len(out)}]
    j = json.dumps(g, separators=(',', ':'), ensure_ascii=False).encode()
    j += b' ' * (-len(j) % 4)
    with open(path, 'wb') as f:
        f.write(struct.pack('<4sII', b'glTF', 2, 28 + len(j) + len(out)) + struct.pack('<I4s', len(j), b'JSON') + j + struct.pack('<I4s', len(out), b'BIN\0') + out)


def export(obs, path):
    """the glb: metres, y up; plain image materials, the tints as vertex colours; no lights (they are in build())"""
    names = sorted({m.name for o in obs if o.type == 'MESH' for m in o.data.materials})
    pat = [n for n in names if MATS[n][0] not in ('glass', 'glassy', 'liquid')]
    B = bake(pat)
    px = 384
    main = bpy.context.window.scene
    new, TK, groups = {}, {}, {}
    for n in B:                                                 # (a glb's vertex colours stop at 1: each image takes what room it has)
        TK[n] = float(np.clip(.97 / max(np.percentile(B[n]['c'], 99.5), .02), 1.0, 3.0))
    # what glows with a tint: a glb's glow takes no vertex colour, so its triangles are sorted into a few levels of light
    G = {}
    for o in obs:
        if o.type == 'MESH':
            me = o.data
            C = np.empty(len(me.vertices) * 4, np.float32)
            me.color_attributes['Col'].data.foreach_get('color', C)
            C = C.reshape(-1, 4)[:, :3]
            L = np.empty(len(me.loops), np.int32)
            me.loops.foreach_get('vertex_index', L)
            M = np.empty(len(me.polygons), np.int32)
            me.polygons.foreach_get('material_index', M)
            L = L.reshape(-1, 3)
            groups[o.name] = (C, L, M)
            for i, m in enumerate(me.materials):
                if MATS[m.name][3].get('emit'):
                    G.setdefault(m.name, []).append(C[L[M == i]].mean(1))
    K = {}
    for n, x in G.items():
        x = np.concatenate(x)
        k = min(36 if n == 'lit' else 9, len(np.unique(np.round(x, 1), axis=0)))
        c = x[np.argsort(x.sum(1))[np.linspace(0, len(x) - 1, k).astype(int)]].copy()
        for _ in range(25):
            a = ((x[:, None] - c[None]) ** 2).sum(2).argmin(1)
            c = np.array([x[a == q].mean(0) if (a == q).any() else c[q] for q in range(k)])
        K[n] = c

    def image(n, A, srgb):
        i = bpy.data.images.new(n, px, px)
        i.colorspace_settings.name = 'sRGB' if srgb else 'Non-Color'
        A = np.clip(A, 0, 1)
        if srgb:
            A = np.where(A <= .0031308, A * 12.92, 1.055 * np.power(np.maximum(A, 1e-6), 1 / 2.4) - .055)
        i.pixels[:] = np.concatenate([A, np.ones((px, px, 1))], 2).astype(np.float32).ravel()
        i.pack()
        return i
    for n in names:
        kind, hx, rough, ex = MATS[n]
        m = bpy.data.materials.new('oden_' + n)
        m.use_nodes = True
        t = NT(m)
        out, b = t.n('OutputMaterial'), t.n('BsdfPrincipled')
        t.l(b.outputs[0], out.inputs[0])
        if n not in B:
            b.inputs['Base Color'].default_value = (*((.01, .012, .016) if kind == 'glass' else hexc(hx)), 1)        # (a pane only darkens and reflects)
            b.inputs['Roughness'].default_value = rough
            b.inputs['Alpha'].default_value = .07 if kind == 'glass' else ex.get('alpha', .6) if kind == 'liquid' else .78
            m.surface_render_method = 'BLENDED'
        elif n in K:                                            # (one material for each level)
            bpy.data.materials.remove(m)
            mean = B[n]['c'].mean((0, 1))
            for q, c in enumerate(K[n]):
                m = bpy.data.materials.new('oden_%s_%d' % (n, q))
                m.use_nodes = True
                t = NT(m)
                out, b = t.n('OutputMaterial'), t.n('BsdfPrincipled')
                t.l(b.outputs[0], out.inputs[0])
                e = mean * c
                w = max(float(e.max()), 1e-3)
                b.inputs['Base Color'].default_value = (*np.clip(e * (.3 if kind == 'glow' else 1), 0, 1), 1)
                b.inputs['Roughness'].default_value = rough
                b.inputs['Emission Color'].default_value = (*(e / w), 1)
                b.inputs['Emission Strength'].default_value = ex['emit'] * w
                m.use_backface_culling = True
                new[n, q] = m
            continue
        else:
            tx = t.n('TexImage', image=image(n + '_c', B[n]['c'] * TK[n], True))
            vc = t.n('VertexColor', layer_name='Col')
            t.l(t.mix(1.0, tx.outputs[0], vc.outputs[0], 'MULTIPLY'), b.inputs['Base Color'])
            rr = B[n]['r'][:, :, :1]
            orm = np.concatenate([np.ones_like(rr), rr, np.full_like(rr, 1.0 if kind == 'metal' else 0.0)], 2)
            tr = t.n('TexImage', image=image(n + '_r', orm, False))
            sp = t.n('SeparateColor')
            t.l(tr.outputs[0], sp.inputs[0])
            t.l(sp.outputs[1], b.inputs['Roughness'])
            t.l(sp.outputs[2], b.inputs['Metallic'])
            if 'n' in B[n]:
                tn, nm = t.n('TexImage', image=image(n + '_n', B[n]['n'], False)), t.n('NormalMap')
                t.l(tn.outputs[0], nm.inputs['Color'])
                t.l(nm.outputs[0], b.inputs['Normal'])
        m.use_backface_culling = kind not in ('glass',)
        new[n] = m
    bpy.context.window.scene = bpy.context.scene
    keep = []
    sc = bpy.data.scenes.new('export')
    bpy.context.window.scene = sc
    for o in obs:
        if o.type != 'MESH':
            continue
        q = o.copy()
        q.data = o.data.copy()
        me = q.data
        C, L, M = groups[o.name]
        names_ = [m.name for m in me.materials]
        vk = np.ones(len(C))
        slots, M2 = [], np.zeros_like(M)
        for i, n in enumerate(names_):
            f_ = np.nonzero(M == i)[0]
            if n in K:
                a = ((C[L[f_]].mean(1)[:, None] - K[n][None]) ** 2).sum(2).argmin(1)
                for lv in np.unique(a):
                    M2[f_[a == lv]] = len(slots)
                    slots.append(new[n, lv])
            else:
                M2[f_] = len(slots)
                slots.append(new[n])
                vk[L[f_].ravel()] = TK.get(n, 1)
        me.color_attributes.remove(me.color_attributes['Col'])
        c = me.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT')
        c.data.foreach_set('color', np.concatenate([np.clip(C / vk[:, None], 0, 1), np.ones((len(C), 1))], 1).astype(np.float32).ravel())
        me.materials.clear()
        for m in slots:
            me.materials.append(m)
        me.polygons.foreach_set('material_index', M2)
        sc.collection.objects.link(q)
        nm = o.name
        o.name = nm + '_src'
        q.name = nm
        keep.append((o, q, nm))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', use_active_scene=True, export_yup=True, export_apply=False, export_extras=True,
                              export_lights=False, export_cameras=False, export_animations=False, export_tangents=False,
                              export_vertex_color='MATERIAL', export_image_format='JPEG', export_jpeg_quality=85)
    slim(path)
    for o, q, nm in keep:
        bpy.data.objects.remove(q)
        o.name = nm
    print('glb', path, round(os.path.getsize(path) / 1e6, 1), 'MB')


def cut_above(coll, obs, z):
    """for the view from above: the walls cut under the ceiling (on copies)"""
    import bmesh
    for o in list(obs):
        if o.type == 'MESH' and o.name in ('oden_walls', 'oden_room', 'oden_pendants', 'oden_back', 'oden_far', 'oden_door', 'oden_lamps', 'oden_noren'):
            q = o.copy()
            q.data = o.data.copy()
            coll.objects.link(q)
            bm = bmesh.new()
            bm.from_mesh(q.data)
            bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, z), plane_no=(0, 0, 1), clear_outer=True)
            bm.to_mesh(q.data)
            bm.free()
            o.hide_render = True


if __name__ == '__main__':
    main()
