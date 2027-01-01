"""The tableware within reach of the eye, set apart from its shop while the shop is built (part.py), round whatever the building's own
budget: near.watch(module, name) before module.build(). The shop's .blend then holds, beside the building without it,
  near_NAME          what walk_near.py bakes: every bottle, bowl, jar, cup and flask, turned smooth
  near_NAME_detail   its labels, letters, rings and crumbs, which go into the picture only."""
import math
import sys

import numpy as np

SIDES = {True: 28, False: 12}                                                  # (on a counter, on a shelf)


def plain_line(prof, eps):
    """the same outline without the points which change it by less than eps"""
    p, keep = np.array(prof, float), {0, len(prof) - 1}
    todo = [(0, len(prof) - 1)]
    while todo:
        a, b = todo.pop()
        if b - a < 2:
            continue
        d, q = p[b] - p[a], p[a + 1:b] - p[a]
        t = np.clip(q @ d / max(d @ d, 1e-12), 0, 1)
        e = np.linalg.norm(q - t[:, None] * d, axis=1)
        i = int(e.argmax())
        if e[i] > eps:
            keep.add(a + 1 + i)
            todo += [(a, a + 1 + i), (a + 1 + i, b)]
    return [prof[i] for i in sorted(keep)]


def watch(module, name):
    {'oden': oden, 'ichiraku': ichiraku}.get(name, lambda m: None)(module)


# ---- the oden bar: its pieces are gathered by group; those of the tableware go to a group of their own
GROUPS = ('oden_counter', 'oden_shelves', 'oden_room', 'oden_table', 'oden_rack', 'oden_ledge', 'oden_corner')
NOT = {'iron', 'led', 'brass', 'pred', 'white', 'bulb', 'rope', 'cushion', 'lant_in', 'pale', 'paper', 'cloth', 'steel_br', 'copper', 'black', 'lit'}


def oden(o):
    state, seen = dict(deep=0, sides=None, detail=0, n=0), {}
    lathe, cyl, ball, tube, text, bottle, jar, bowl = o.lathe, o.cyl, o.ball, o.tube, o.text, o.bottle, o.jar, o.bowl

    def counter(fr, b):
        """is it on a counter or a table (and not on a shelf of the back wall)?"""
        return state['group'] in ('oden_counter', 'oden_table', 'oden_ledge', 'oden_rack') or state['group'] == 'oden_room' and b < 1.5

    def inside(fn, whole, near_, height):
        def g(*a, **k):
            if state['deep']:
                return fn(*a, **k)
            state['group'] = o.GROUP[0]
            if o.GROUP[0] not in GROUPS or o.GROUP[0] == 'oden_room' and fn is bottle or not near_(*a, **k):
                return fn(*a, **k)
            was = o.GROUP[0]
            o.GROUP[0], state['deep'], state['n'], state['kind'] = 'near_oden', 1, 0, whole
            state['sides'] = SIDES[counter(a[0], height(a))]
            key = (was, whole, state['sides'])
            seen[key] = seen.get(key, 0) + 1
            try:
                return fn(*a, **k)
            finally:
                o.GROUP[0], state['deep'] = was, 0
        return g

    def turned(fr, c, prof, mat, axis='v', seg=20, *a, **k):
        if not state['deep']:
            return direct(fr, c, prof, mat, axis, seg, *a, **k)
        state['n'] += 1
        detail = state['kind'] == 'bottle' and state['n'] > 2                  # (1: the glass, 2: the cap; then its label and its lines)
        was = o.GROUP[0]
        if detail:
            o.GROUP[0] = 'near_oden_detail'
        small = max(p[0] for p in prof) < .024
        if k.get('tz') is None and not detail:
            prof = plain_line(prof, .0024 if state['sides'] < 20 else .0005)
        lathe(fr, c, prof, mat, axis, 8 if small and state['sides'] < 20 else 16 if small else state['sides'], *a, **k)
        o.GROUP[0] = was

    def letters(*a, **k):
        was = o.GROUP[0]
        if state['deep'] and was == 'near_oden':
            o.GROUP[0] = 'near_oden_detail'
        text(*a, **k)
        o.GROUP[0] = was

    def from_room():
        f = sys._getframe(2)
        while f and f.f_code.co_filename == __file__:
            f = f.f_back
        return f and f.f_code.co_name in ('interior', 'room_by_the_street')

    def plain(fr, c, prof, mat, axis='v', *a, **k):
        r, z = [p[0] for p in prof], [p[1] for p in prof]
        return from_room() and mat not in NOT and max(r) <= .16 and max(z) - min(z) > .012 and (axis == 'v' or axis == 'n' and mat in ('ceramic', 'cer_blue', 'cer_red') and max(r) > .08)
    def sided(fr, c, prof, mat, axis='v', seg=20, *a, **k):
        return lathe(fr, c, prof, mat, axis, state['sides'] if state['deep'] else seg, *a, **k)
    direct = inside(sided, 'lathe', plain, lambda a: a[1][1])
    o.lathe = turned
    o.text = letters
    o.cyl = inside(cyl, 'cyl', lambda fr, c, r, z0, z1, mat, axis='v', *a, **k: from_room() and axis == 'v' and mat == 'dark_in' and r < .05, lambda a: a[1][1])
    o.ball = inside(ball, 'ball', lambda fr, c, r, mat, *a, **k: from_room() and mat in ('egg', 'daikon') and r < .03, lambda a: a[1][1])
    o.tube = inside(tube, 'tube', lambda fr, pts, r, mat, *a, **k: from_room() and not hasattr(r, '__len__') and r <= .0036 and mat in ('pale', 'dark_in'), lambda a: a[1][0][1])
    for n, f in (('bottle', bottle), ('jar', jar), ('bowl', bowl)):
        setattr(o, n, inside(f, n, lambda *a, **k: from_room(), lambda a: a[2]))
    o.near_seen = seen


# ---- Ichiraku: its pieces are gathered one by one in a kit.Build; each is marked as it comes, and done() makes the objects apart
def ichiraku(s):
    kit = s.kit
    B, state = kit.Build, dict(on=None)
    init, add, lathe, tube, done, things = B.__init__, B.add, B.lathe, B.tube, B.done, s.things

    def start(self, *a, **k):
        init(self, *a, **k)
        self.mark, self.uvm = [], []

    def put(self, v, *a, uvm=None, **k):
        add(self, v, *a, **k)
        on = state['on']
        if on is None and self.name == 'ichiraku_room' and not self._isbox and self.M == kit.Matrix():
            on = where(self.V[-1])
        self.mark.append(on or 0)
        self.uvm.append(np.full((len(self.V[-1]), 2), np.nan) if uvm is None else uvm)

    def where(P):
        """1: on the counter; 2: a crumb there, for the picture only; 3: one of the small dishes before the jars"""
        lo, hi = P.min(0), P.max(0)
        if lo[0] > 4.70 and hi[0] < 5.74 and lo[1] > s.CF and hi[1] < s.CB - .05 and lo[2] > s.CT - .002 and hi[2] < s.CT + .25 and np.ptp(P, 0).max() < .25:
            return 2 if np.ptp(P, 0).max() < .009 else 1
        if lo[0] > 4.70 and hi[0] < 5.74 and lo[1] > s.D1 - .24 and lo[2] > 1.188 and hi[2] < 1.236:
            return 3                                                           # (half inside the jars: left out)
        return None

    def round_(self, prof, mat, seg=20, axis='Z', m=None, sharp=35, arc=(0, 360), tone=None, rib=None):
        n, nv, nl = len(self.V), self.nv, len(self.mats)
        lathe(self, prof, mat, seg, axis, m, sharp, arc, tone, rib)
        on = [q for q in self.mark[n:]]
        if not any(on) or axis != 'Z' or arc[1] - arc[0] < 360:
            return
        r_, z_ = [p[0] for p in prof], [p[1] for p in prof]
        if min(r_) > 0 and max(r_) < 1.035 * min(r_):                          # (a label, a ring: into the picture)
            self.mark[n:] = [2] * (len(self.V) - n)
            return
        keep, tn = self.r.getstate(), float(self.T[-1][0])
        for q in (self.V, self.Fc, self.N, self.K, self.T, self.E, self.MI, self.S, self.S2, self.mark, self.uvm):
            del q[n:]
        self.nv = nv
        P = np.array([p for i, p in enumerate(prof) if i == 0 or math.dist(p, prof[i - 1]) > 1e-6], float)
        M = self.M @ m if m is not None else self.M
        z = (M @ kit.Vector((0, 0, 0))).z
        near_ = s.CT - .01 < z < s.CT + .2 and (M @ kit.Vector((0, 0, 0))).y < s.CB
        small = P[:, 0].max() < .018
        seg = (16 if small else 28) if near_ else (8 if small else 14)
        th = np.linspace(0, 2 * np.pi, seg + 1)
        d = np.diff(P, axis=0)
        L = np.linalg.norm(d, axis=1)
        nr = np.stack([d[:, 1], -d[:, 0]], 1) / L[:, None]
        cut = [0] + [i for i in range(1, len(d)) if nr[i - 1] @ nr[i] < math.cos(math.radians(max(sharp, 42)))] + [len(d)]
        was, state['on'] = state['on'], max(on)
        for a, b in zip(cut, cut[1:]):                                         # (each smooth run: one sheet, one piece of the picture)
            q = P[a:b + 1]
            w = np.array([nr[max(a, i - 1)] * L[max(a, i - 1)] + nr[min(b - 1, i)] * L[min(b - 1, i)] for i in range(a, b + 1)])
            f = np.array([[rib(t, h) if rib else 1 for t in th] for h in q[:, 1]])
            V = np.stack([q[:, :1] * f * np.cos(th), q[:, :1] * f * np.sin(th), np.repeat(q[:, 1:], seg + 1, 1)], -1).reshape(-1, 3)
            N = np.stack([w[:, :1] * np.cos(th), w[:, :1] * np.sin(th), np.repeat(w[:, 1:], seg + 1, 1)], -1).reshape(-1, 3)
            s_ = np.concatenate([[0], np.cumsum(L[a:b])])
            U = np.stack([np.tile(th * max(q[:, 0].max(), .004), b - a + 1), np.repeat(s_, seg + 1)], 1)
            F = []
            for i in range(b - a):
                for j in range(seg):
                    c = [i * (seg + 1) + j, i * (seg + 1) + j + 1, (i + 1) * (seg + 1) + j + 1, (i + 1) * (seg + 1) + j]
                    F.append(c if q[i, 0] > 0 and q[i + 1, 0] > 0 else [c[0], c[2], c[3]] if q[i, 0] == 0 else c[:3])
            self.add(V, F, mat, N[np.concatenate(F)], None, None, m=m, tone=tn, uvm=U)
        state['on'] = was
        self.r.setstate(keep)

    def thing(b, kind, *a, **k):
        if b.name != 'ichiraku_room' or kind in ('plant', 'box', 'tin'):
            return things(b, kind, *a, **k)
        was, state['on'] = state['on'], 1
        try:
            return things(b, kind, *a, **k)
        finally:
            state['on'] = was

    def part(self, which, name):
        q = kit.Build(name)
        k = [i for i, m in enumerate(self.mark) if m in which]
        at, o, n = [], 0, 0
        for v in self.V:
            at.append(o)
            o += len(v)
        for i in k:
            q.Fc.append((self.Fc[i][0] - at[i] + n, self.Fc[i][1]))
            n += len(self.V[i])
            for a in ('V', 'N', 'K', 'T', 'E', 'MI', 'S', 'S2', 'uvm', 'mark'):
                getattr(q, a).append(getattr(self, a)[i])
        q.mats, q.nv, q.M = self.mats, n, self.M
        return q

    def end(self, *a, **k):
        if self.name != 'ichiraku_room' or not any(self.mark):
            return done(self, *a, **k)
        rest = part(self, (0,), self.name)
        rest.lights, rest.r = self.lights, self.r
        for which, n in (((1,), 'near_ichiraku'), ((2,), 'near_ichiraku_detail')):
            q = part(self, which, n)
            if q.V:
                o = done(q, *a, **k)
                o.data.attributes.new('uvm', 'FLOAT2', 'POINT').data.foreach_set('vector', np.concatenate(q.uvm).astype(np.float32).ravel())
        return done(rest, *a, **k)
    B.__init__, B.add, B.lathe, B.done, s.things = start, put, round_, end, thing
