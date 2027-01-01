"""The screens, the signs and the lights of the 3D street, playing what the painted street plays (Blender 5.3.1).

    import screens                                     # tools/world on sys.path
    r = screens.attach(scene, seed=0, fps=24, hour=14) # once the world is in the scene, its view settings and frame range set
    print(r['plugged'], r['missing'])

What it reads: assets/world_screens/screens.json and its sheets (tools/world/screens_export.py writes them).
What it does, for every object whose whole name (a '.001' at its end aside) matches an entry of screens.json:
  a screen (screen_...: one flat quad, UV 0..1 from its bottom left)   its material replaced by a picture that gives light: the
      right cell of the right sheet at each scene frame (a cell a keyframe, constant, nearest pixel), its light life on it
  a sign or a light (light_..., sign_..., neon_...; a mesh that glows, a lamp, or an empty over them)   its own material and
      colour kept, its strength keyframed by the site's own curve
Colours: the sheets hold the colours to SEE. The scene's view (AgX, its look, exposure, gamma, as set when attach runs) is
undone on them pixel by pixel, so the render shows them as they are, in the sun or at dusk
(the games' pinks and teals need attach's wide=True).
Shapes: a screen's quad is measured in metres. When it is not its picture's shape (by more than 3 %), the picture stays whole and
square-pixelled in its middle, and its own background goes on over the rest ('around' in screens.json): nothing stretched or cut.
One seed, one result: the same cuts in the same order, the same stutters at the same frames. An object can choose its picture:
ob['screen_picture'] = 'yuhi_drive' (a name of screens.json), or '' to keep its own material.
attach() can run again on the same scene (another seed, hour or range): it replaces what it did."""
import json, math, os, random, re
import numpy as np
import bpy
from bpy_extras import anim_utils
from mathutils import Vector

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DIR = os.path.join(ROOT, 'assets', 'world_screens')
TOP, TABLE = 11.0, 41                                   # the most light a channel gives; the view's table, so many steps a channel
SIM = 60                                                # the site's curves step so many times a second
LUM = np.array([0.2126, 0.7152, 0.0722])


# --------------------------------------------------------------------------------------------- the view, and its way back
class View:
    """what the scene's colour management makes of a light, and the light that shows as a wanted colour"""
    def __init__(self, scene):
        import PyOpenColorIO as o
        v, d = scene.view_settings, scene.display_settings.display_device
        cfg = o.Config.CreateFromFile(os.path.join(bpy.utils.system_resource('DATAFILES'), 'colormanagement', 'config.ocio'))
        g, lin = o.GroupTransform(), bpy.data.colorspace.working_space
        if v.look and v.look != 'None': g.appendTransform(o.LookTransform(lin, lin, v.look))
        g.appendTransform(o.DisplayViewTransform(lin, d, v.view_transform))
        self.cpu, self.exp, self.gamma = cfg.getProcessor(g).getDefaultCPUProcessor(), 2.0 ** v.exposure, 1.0 / max(v.gamma, 1e-3)

    def show(self, lin):
        a = np.ascontiguousarray(np.asarray(lin, np.float32).reshape(-1, 3) * self.exp); self.cpu.applyRGB(a)
        a = np.clip(a, 0, 1).astype(float); return a if self.gamma == 1 else a ** self.gamma

    def light(self, srgb, start=None):
        """the scene light shown as each colour of srgb (n, 3; 0..1), or the nearest it can show: a damped least squares search,
        every colour at once. No channel under zero (a denoiser would take it for zero)"""
        want = np.clip(np.asarray(srgb, float).reshape(-1, 3), 0, 1); S = 0.01 / self.exp; lin = lambda y: np.sinh(y) * S
        lo, hi = 0.0, math.asinh(TOP * 100)
        raw = np.where(want <= 0.04045, want / 12.92, ((want + 0.055) / 1.055) ** 2.4); grey = (raw @ LUM)[:, None]
        if start is None:                                # (from the colour itself, then from it half and nearly all grey: the best of the three)
            T = [self.light(want, k) for k in (0.0, 0.5, 0.9)]; e = [((self.show(a) - want) ** 2).sum(1) for a in T]; b = np.argmin(e, 0)
            return np.stack(T)[b, np.arange(len(b))]
        x = np.arcsinh((raw + (grey - raw) * start) * 100); cur = self.show(lin(x))
        err = ((want - cur) ** 2).sum(1); lam = np.full(len(x), 1e-3); todo = np.arange(len(x))
        for _ in range(80):
            todo = todo[(err[todo] > 1e-6) & (lam[todo] < 1e5)]
            if not len(todo): break
            X, C = x[todo], cur[todo]; J = np.empty((len(todo), 3, 3))
            for k in range(3):
                q = X.copy(); q[:, k] += 0.03; J[:, :, k] = (self.show(lin(q)) - C) / 0.03
            r = (want[todo] - C)[..., None]; way = (J.transpose(0, 2, 1) @ r)[..., 0]
            J *= ~((X <= lo + 1e-6) & (way < 0) | (X >= hi - 1e-6) & (way > 0))[:, None, :]      # (a channel at its end, pushed out of it: held there)
            Jt = J.transpose(0, 2, 1); A = Jt @ J + lam[todo][:, None, None] * np.eye(3)
            n = np.clip(X + np.clip(np.linalg.solve(A, Jt @ r)[..., 0], -1, 1), lo, hi)
            c = self.show(lin(n)); e = ((want[todo] - c) ** 2).sum(1); ok = e < err[todo]; w = todo[ok]
            x[w], cur[w], err[w] = n[ok], c[ok], e[ok]; lam[todo] = np.where(ok, np.maximum(lam[todo] * 0.3, 1e-7), lam[todo] * 6)
        return lin(x)

    def table(self):
        """a node group: a colour to see (its sRGB numbers) in, the light that shows it out; an N x N x N table laid in an image,
        blue slice after blue slice, read twice and mixed"""
        N = TABLE; v = np.linspace(0, 1, N); b, g, r = np.meshgrid(v, v, v, indexing='ij'); self.lut = self.light(np.stack([r, g, b], -1)).reshape(N, N, N, 3)
        im = bpy.data.images.new('screens_view', N * N, N, alpha=False, float_buffer=True); im.colorspace_settings.name = 'Non-Color'
        px = np.ones((N, N * N, 4), np.float32); px[..., :3] = self.lut.transpose(1, 0, 2, 3).reshape(N, N * N, 3); im.pixels.foreach_set(px.ravel()); im.update(); im.pack()
        t = bpy.data.node_groups.new('screens_view', 'ShaderNodeTree'); t['screens'] = 1; I, L = t.interface, t.links
        I.new_socket('Seen', in_out='INPUT', socket_type='NodeSocketColor'); I.new_socket('Light', in_out='OUTPUT', socket_type='NodeSocketVector')
        def nd(kind, x, y=0, **k):
            n = t.nodes.new(kind); n.location = (x, y)
            for a, v in k.items(): setattr(n, a, v)
            return n
        def mth(op, x, y, a, b=0.0, c=0.0):
            n = nd('ShaderNodeMath', x, y, operation=op)
            for i, v in enumerate((a, b, c)):
                if isinstance(v, (int, float)): n.inputs[i].default_value = v
                else: L.new(v, n.inputs[i])
            return n.outputs[0]
        sp = nd('ShaderNodeSeparateColor', -1000); L.new(nd('NodeGroupInput', -1200).outputs[0], sp.inputs[0]); s = mth('MULTIPLY', -800, -200, sp.outputs[2], N - 1.0)
        s0 = mth('MINIMUM', -450, -200, mth('FLOOR', -620, -200, s), N - 2.0); u = mth('MULTIPLY_ADD', -620, 100, sp.outputs[0], (N - 1) / N, 0.5 / N); w = mth('MULTIPLY_ADD', -620, 300, sp.outputs[1], (N - 1) / N, 0.5 / N)
        tx = []
        for k in (0, 1):
            uv = nd('ShaderNodeCombineXYZ', -100, 300 * k); L.new(mth('DIVIDE', -270, 300 * k, mth('ADD', -360, 300 * k, mth('ADD', -450, 300 * k, s0, float(k)), u), float(N)), uv.inputs[0]); L.new(w, uv.inputs[1])
            tx.append(nd('ShaderNodeTexImage', 80, 300 * k, image=im, interpolation='Linear', extension='EXTEND')); L.new(uv.outputs[0], tx[k].inputs[0])
        mx = nd('ShaderNodeMix', 400, data_type='VECTOR', clamp_factor=True); L.new(mth('SUBTRACT', -270, -300, s, s0), mx.inputs[0])
        for k in (0, 1): L.new(tx[k].outputs[0], mx.inputs[4 + k])
        L.new(mx.outputs[1], nd('NodeGroupOutput', 600).inputs[0]); return t

    def far(self, file):
        """the share of a picture's pixels that the view cannot show within 8 % of each channel, the table's own rounding in it"""
        u, c = np.unique(file.reshape(-1, 3).astype(np.uint32) @ np.array([65536, 256, 1], np.uint32), return_counts=True); N = TABLE
        q = np.stack([u >> 16, u >> 8 & 255, u & 255], 1) / 255; k = np.minimum((q * (N - 1)).astype(int), N - 2); f = q * (N - 1) - k; y = 0
        for a in range(8):
            d = np.array([a & 1, a >> 1 & 1, a >> 2]); i = k + d; y = y + self.lut[i[:, 2], i[:, 1], i[:, 0]] * np.prod(np.where(d, f, 1 - f), 1)[:, None]
        return float((c * (np.abs(self.show(y) - q).max(1) > 0.08)).sum() / c.sum())

    def gain(self, level):
        """the share of its light that shows a mid-bright lit colour at so much of itself (an opacity on the site)"""
        if not hasattr(self, '_g'):
            k = np.linspace(0, 1.5, 61); lum = lambda v: self.light(np.repeat(np.clip(v, 0, 0.97)[:, None], 3, 1)) @ LUM
            g = lum(k * 0.6) / lum(np.array([0.6])); g[0] = 0; self._g = k, np.maximum.accumulate(g)
        return np.interp(level, *self._g)


# ------------------------------------------------------------------------------------------------- the site's own curves
def hour_level(H, hour):
    """openK: 0 shut .. 1 open, a 6-minute smoothstep at each end (the hours past midnight as 24 +)"""
    a, b = H
    if b - a >= 24: return 1.0
    s = lambda u, v, x: (lambda q: q * q * (3 - 2 * q))(min(1.0, max(0.0, (x - u) / (v - u))))
    return max(min(s(a, a + 0.1, h), 1 - s(b - 0.1, b, h)) for h in (hour, hour + 24))


def stut(t, seed, slot, p): return np.mod(np.sin(seed * 12.9898 + np.floor(t / slot) * 78.233) * 43758.5453, 1) < p


class Curves:
    """each kind of screens.json's 'curves' over a clock t (s, SIM a second); a level, or a level and a tint"""
    def __init__(self, seed, t): self.seed, self.t = seed, t

    def rng(self, *key): return random.Random('|'.join(map(str, (self.seed,) + key)))
    def number(self, s, i=0, hi=100.0):
        if isinstance(s, list): s = s[min(i, len(s) - 1)]
        return self.rng('number', s).uniform(0, hi) if isinstance(s, str) else float(s)

    def run(self, curve, who, i=0, n=3):
        lv, tint = np.ones(len(self.t)), None
        for j, c in enumerate(curve):
            r = getattr(self, 'k_' + c['kind'])(c, self.rng(who, j, c['kind']), i, n)
            if isinstance(r, tuple): r, tint = r
            lv = lv * r
        return lv, tint

    def spells(self, R, first, every, last):
        """on for 'last' every so often: a mask over the clock (the next one counted from the start of this one, as the site does)"""
        on, x = np.zeros(len(self.t), bool), R.uniform(*first)
        while x < self.t[-1]:
            d = R.uniform(*last); on |= (self.t >= x) & (self.t < x + d); x += max(R.uniform(*every), d)
        return on

    def k_life(self, c, R, i, n):
        s, t = self.number(c['seed'], i), self.t; r1, r2 = 0.23 + 0.41 * (s * 0.618 % 1), 0.97 + 0.83 * (s * 0.382 % 1)
        return 1 - c['a'] * (0.5 + 0.3 * np.sin(t * r1 + s * 7.13) + 0.2 * np.sin(t * r2 + s * 3.71))

    def k_stutter(self, c, R, i, n):
        return np.where(self.spells(R, c['first'], c['every'], c['last']) & stut(self.t, self.number(c['seed'], i), c['slot'], c['p']), c['low'], 1.0)

    def k_dips(self, c, R, i, n):
        y, x, S = np.ones(len(self.t)), R.uniform(*c['every']), c['steps']
        while x < self.t[-1]:
            k = np.floor((self.t - x) / c['step']).astype(int); m = (k >= 0) & (k < len(S)); y[m] = np.array(S)[k[m]]; x += R.uniform(*c['every'])
        return y

    def k_steps(self, c, R, i, n):
        y, x, v = np.empty(len(self.t)), 0.0, c['first']; d = R.uniform(*c['hold0'])
        while x <= self.t[-1]:
            y[self.t >= x] = c['levels'][v]; x += d; v, d = R.randrange(len(c['levels'])), R.uniform(*c['hold'])
        return y

    def k_blink(self, c, R, i, n):
        y, s, b, dt = np.empty(len(self.t)), 1.0, 0.0, 1 / SIM
        for k in range(len(y)):                         # (the threshold drawn again at each step, as the site does)
            b -= dt
            if b < -R.uniform(*c['every']): b = R.uniform(*c['last'])
            g = math.sqrt(c['low']) if b > 0 else 1.0; s += (g - s) * min(1, dt * c['up' if g > s else 'down']); y[k] = s * s
        return y

    def k_chase(self, c, R, i, n): return np.where(np.floor(self.t / c['step'] + 1e-6).astype(int) % n == i % n, 1.0, c['low'])

    def k_tube(self, c, R, i, n):
        y, on, cur, d = np.ones(len(self.t)), self.spells(R, c['first'], c['every'], c['last']), 1.0, 0.0
        for k in np.flatnonzero(on):
            d -= 1 / SIM
            if d <= 0: d = R.uniform(*c['hold']); cur = 1.0 if cur < 1 or R.random() < c['back'] else R.uniform(*c['low'])
            y[k] = cur
        return y

    def k_breath(self, c, R, i, n):
        s, w = self.number('%s%d' % (c['seed'], i), hi=6.3), self.rng('w', c['seed'], i).uniform(*c['w'])
        return 0.955 + 0.045 * np.sin(self.t * w + s) * (0.7 + 0.3 * np.sin(self.t * 0.37 + 2 * s))

    def shots(self, R, draw):
        """a value held a while, then another: draw() -> (seconds, level, tone), over the clock"""
        lv, tone, x = np.empty(len(self.t)), np.ones((len(self.t), 3)), 0.0
        while x <= self.t[-1]: d, l, c = draw(); m = self.t >= x; lv[m], tone[m] = l, c; x += d
        return lv, tone

    def ease(self, y, rate):
        out, s, k = np.empty_like(y), y[0], min(1, rate / SIM)
        for j in range(len(y)): s = s + (y[j] - s) * k; out[j] = s
        return out

    def k_tv(self, c, R, i, n):
        def draw():
            dk = c.get('dark'); l = R.uniform(*dk['level']) if dk and R.random() < dk['p'] else R.uniform(*c['level'])
            return R.uniform(*c['shot']), l, R.choices([x[1] for x in c['tones']], [x[0] for x in c['tones']])[0]
        lv, tone = self.shots(R, draw); s = R.uniform(0, 100)
        return self.ease(lv * (0.965 + 0.035 * np.sin(29 * self.t + s) * np.sin(7.3 * self.t)), c['ease']), self.ease(tone, 10)

    def k_film(self, c, R, i, n):                       # (the picture x (1 + f x tint), as a tint; its level stays 1)
        film = R.random() < c['share'] if c.get('tonight') is None else c['tonight']; q = c['film' if film else 'calm']
        draw = lambda: (R.uniform(*q['every']), R.uniform(*q['level']), c['film']['tint'] if film and R.random() < c['film']['cool'] else [1, 1, 1])
        lv, tone = self.shots(R, draw); t = self.t
        lv = lv * (0.965 + 0.035 * np.sin(29 * t) * np.sin(7.3 * t) if film else self.k_life(dict(q['life']), R, 0, 0))
        return np.ones(len(t)), 1 + self.ease(lv, q['ease'])[:, None] * self.ease(tone, 10)

    def k_heal(self, c, R, i, n):
        y, x, R = np.zeros(len(self.t)), None, self.rng('heal'); x = R.uniform(*c['first'])
        while x < self.t[-1]:
            k = np.floor((self.t - x) / c['step']); y[((k >= i) & (k < 6)) | ((k >= 6) & (k < 12) & (k % 2 == 0))] = 1; x += 12 * c['step'] + R.uniform(*c['every'])
        return y

    def k_beacon(self, c, R, i, n):
        u = ((self.t + c['phase'][i % len(c['phase'])]) / c['period']) % 1; s = lambda v: v * v * (3 - 2 * v)
        return c['peak'] * np.where(u < c['rise'], s(np.clip(u / c['rise'], 0, 1)), np.where(u < c['hold'], 1, np.where(u < c['out'], 1 - s(np.clip((u - c['hold']) / (c['out'] - c['hold']), 0, 1)), 0)))

    def k_beat(self, c, R, i, n): return np.where(self.t % c['period'] < c['on'], 1.0, c['low'])


# ------------------------------------------------------------------------------------------------------ what a screen shows
def playlist(P, secs, rng, start, hour):
    """[(seconds, clip)] over the time asked for: the picture's own rule"""
    C, play, out, x = P['clips'], P['play'], [], 0.0
    dur = lambda n: C[n]['count'] * C[n]['loops'] / C[n]['fps']
    if play['rule'] == 'still': return [(0.0, play['clip'])]
    if play['rule'] == 'sequence':
        if start == 'random': x = -rng.uniform(0, sum(map(dur, play['clips'])))
        while x <= secs:
            for n in play['clips']: out.append((x, n)); x += dur(n)
    elif play['rule'] == 'shuffle':
        cur = rng.choice(play['clips'])
        while x <= secs:
            out.append((x, cur)); x += dur(cur); out.append((x, play['between'])); x += dur(play['between'])
            cur = rng.choice([n for n in play['clips'] if n != cur])
    elif play['rule'] == 'by_hour':                      # (he is at his desk as the film begins; later he goes, and comes back)
        n = next(c for a, b, c in play['hours'] if a <= hour < b or a <= hour + 24 < b); s = play['seated']
        at = -rng.uniform(0, max(0.0, C[n]['count'] / C[n]['fps'] - secs)) if start == 'random' else 0.0
        out.append((at, n)); x = rng.uniform(*s['first'])
        while x <= secs and not hour % 24 < 3: out += [(x, play['away'])]; x += rng.uniform(*s['away']); out += [(x, n)]; x += rng.uniform(*s['stay'])
    return out


def cell_at(P, clip, q):
    c = P['clips'][clip]; k = int(q * c['fps'] + 1e-6) % c['count']
    return c.get('sheet', 'main'), c['seq'][k] if 'seq' in c else c['first'] + k


def timeline(P, t, rng, start, hour, level):
    """the (sheet, cell) at each of the times t"""
    if level <= 0 and 'off' in P: return [cell_at(P, P['off'], 0)] * len(t)
    L, out, j = playlist(P, float(t[-1]), rng, start, hour), [], 0
    for q in t:
        while j + 1 < len(L) and L[j + 1][0] <= q + 1e-6: j += 1
        out.append(cell_at(P, L[j][1], q - L[j][0]))
    return out


# --------------------------------------------------------------------------------------------------------- into Blender
def load(file):
    """a sheet as a Blender image (its bytes packed), and its pixels (rows from the top, 0..255)"""
    im = bpy.data.images.load(os.path.join(DIR, file)); im.name = 'screens_' + file[:-5]; im.colorspace_settings.name = 'Non-Color'; im.pack(); w, h = im.size
    a = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(a); return im, np.round(a.reshape(h, w, 4)[::-1, :, :3] * 255).astype(np.uint8)


def clip_of(P, s, c):
    """the clip that holds a cell"""
    return next(n for n, q in P['clips'].items() if q.get('sheet', 'main') == s and (c in q['seq'] if 'seq' in q else q['first'] <= c < q['first'] + q['count']))


def beyond(img, side, m, how, strip):
    """m pixels of a picture's own background past one of its sides, by its rule (screens.json's 'web' tells each)"""
    turn = lambda a: {'above': a, 'below': a[::-1], 'left': a.transpose(1, 0, 2), 'right': a[:, ::-1].transpose(1, 0, 2)}[side]      # (its lines from that edge inwards)
    L, i = turn(img), np.arange(1, m + 1)
    if 'line' in how: D = np.repeat(np.concatenate([np.repeat([[int(q[k:k + 2], 16) for k in (1, 3, 5)]], n, 0) for q, n in how['line']])[None], m, 0)
    elif 'file' in how: S = turn(strip)[::-1]; D = S[np.minimum(i - 1, len(S) - 1)]
    elif 'edge' in how: c, n = how['edge']; D = L[c + -i % n]
    else: D = L[np.minimum(2 * how.get('mirror', 0) + i, len(L) - 1)]
    return {'above': D[::-1], 'below': D, 'left': D.transpose(1, 0, 2)[:, ::-1], 'right': D.transpose(1, 0, 2)}[side]


def picture(name, P, used, mx=0, my=0):
    """the image that holds the cells used, each with mx pixels more at its left and right, my above and below: (image, columns,
    rows, {cell: its place}, pixels). A picture's only sheet, when nothing is added, as it is"""
    if len(P['sheets']) == 1 and not mx + my:
        (s, q), = P['sheets'].items(); im, A = load(q['file']); return im, q['cols'], q['rows'], {c: c[1] for c in used}, A
    (w, h), S = P['cell'], {}; W, H = w + 2 * mx, h + 2 * my; n = len(used); cols = min(n, 8192 // W); rows = -(-n // cols); A = np.zeros((rows * H, cols * W, 3), np.uint8)
    def cut(q, c, w, h):
        if q['file'] not in S: im, S[q['file']] = load(q['file']); bpy.data.images.remove(im)
        r_, c_ = divmod(c, q['cols']); return S[q['file']][r_ * h:(r_ + 1) * h, c_ * w:(c_ + 1) * w]
    for k, (s, c) in enumerate(used):
        img = cut(P['sheets'][s], c, w, h); r, l = divmod(k, cols); T = A[r * H:(r + 1) * H, l * W:(l + 1) * W]; T[my:my + h, mx:mx + w] = img
        around = {**P.get('around', {}), **P['clips'][clip_of(P, s, c)].get('around', {})}
        for side, m in (('above', my), ('below', my), ('left', mx), ('right', mx)):
            if m:
                how = around.get(side, {}); B = beyond(img, side, m, how, cut(how, c, *how['cell']) if 'file' in how else None)
                if side in ('above', 'below'): T[slice(0, my) if side == 'above' else slice(my + h, H)] = B
                else: T[:, slice(0, mx) if side == 'left' else slice(mx + w, W)] = B
    w, h = W, H
    im = bpy.data.images.new('screens_' + name, cols * w, rows * h, alpha=False); im.colorspace_settings.name = 'Non-Color'
    px = np.ones((rows * h, cols * w, 4), np.float32); px[..., :3] = A[::-1] / 255; im.pixels.foreach_set(px.ravel()); im.update(); im.pack()
    return im, cols, rows, {c: k for k, c in enumerate(used)}, A


def keys(owner, path, index, frames, values):
    """a constant curve: a key each time the value changes"""
    v = np.asarray(values, float); m = np.ones(len(v), bool); m[1:] = np.abs(np.diff(v)) > 1e-9; f, v = np.asarray(frames, float)[m], v[m]
    ad = owner.animation_data or owner.animation_data_create()
    if ad.action is None: ad.action = bpy.data.actions.new('screens_' + owner.name)
    if ad.action_slot is None: ad.action_slot = ad.action.slots[0] if len(ad.action.slots) else ad.action.slots.new(owner.id_type, owner.name)
    bag = anim_utils.action_ensure_channelbag_for_slot(ad.action, ad.action_slot); old = bag.fcurves.find(path, index=max(index, 0))
    if old: bag.fcurves.remove(old)
    c = bag.fcurves.new(path, index=max(index, 0)); c.keyframe_points.add(len(f))
    c.keyframe_points.foreach_set('co', np.stack([f, v], 1).ravel())
    for k in c.keyframe_points: k.interpolation = 'CONSTANT'
    c.update()


def screen_material(name, im, cols, rows, cell, px, view, level, frames, table):
    """the picture as a light: the cell of each frame, the light that shows its colours (table), its level, a channel each, on
    it. px: the cell's pixels; view: how many of them, in the middle, the quad shows"""
    m = bpy.data.materials.new('screens_' + name); m['screens'] = name; m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); N, L = nt.nodes, nt.links
    def nd(kind, x, **k):
        n = N.new(kind); n.location = (x, 0)
        for a, v in k.items(): setattr(n, a, v)
        return n
    uv = nd('ShaderNodeUVMap', -900); mp = nd('ShaderNodeMapping', -700, name='cell'); L.new(uv.outputs[0], mp.inputs['Vector'])
    e = [(px[i] - view[i]) / 2 / px[i] + 0.01 / px[i] for i in (0, 1)]      # (and a hair inside: its edge never takes its neighbour's pixel)
    mp.inputs['Scale'].default_value = ((1 - 2 * e[0]) / cols, (1 - 2 * e[1]) / rows, 1)
    tx = nd('ShaderNodeTexImage', -500, image=im, interpolation='Closest', extension='EXTEND'); L.new(mp.outputs[0], tx.inputs[0])
    vw = nd('ShaderNodeGroup', -200, node_tree=table); L.new(tx.outputs[0], vw.inputs[0])
    g = nd('ShaderNodeVectorMath', 0, name='level', operation='MULTIPLY'); L.new(vw.outputs[0], g.inputs[0]); g.inputs[1].default_value = tuple(level[0])
    em, out = nd('ShaderNodeEmission', 200), nd('ShaderNodeOutputMaterial', 400); L.new(g.outputs[0], em.inputs[0]); L.new(em.outputs[0], out.inputs[0])
    c = np.asarray(cell); x, y = c % cols, c // cols
    for i, v in enumerate(((x + e[0]) / cols, 1 - (y + 1 - e[1]) / rows)):
        mp.inputs['Location'].default_value[i] = v[0]
        if np.ptp(v) > 0: keys(nt, 'nodes["cell"].inputs[1].default_value', i, frames, v)
    for i in range(3):
        if np.ptp(level[:, i]) > 1e-4: keys(nt, 'nodes["level"].inputs[1].default_value', i, frames, level[:, i])
    return m


def bring(ob, d):
    """moves a screen d metres towards the painting's eye, along its own normal, once"""
    if not d or ob.get('screens_forward') or not ob.data.polygons: return
    M = ob.matrix_world; n = (M.to_3x3() @ ob.data.polygons[0].normal).normalized(); c = M @ ob.data.polygons[0].center
    if n.dot(Vector((0, 0, 1.41)) - c) < 0: n = -n
    ob.data = ob.data.copy() if ob.data.users > 1 else ob.data; v = M.to_3x3().inverted() @ (n * d)
    for p in ob.data.vertices: p.co += v
    ob['screens_forward'] = d


def quad(ob, notes):
    """checks a screen's quad: a UV map from its bottom left (made if it has none); its width over its height"""
    me = ob.data
    if not me.uv_layers:                                 # (seen from its front: u to the right, v up)
        notes.append(ob.name + ': no UV, laid from its front')
        R = ob.matrix_world.to_3x3(); n = (R @ me.polygons[0].normal).normalized(); right = Vector((0, 0, 1)).cross(n)
        right = right.normalized() if right.length > 1e-3 else Vector((1, 0, 0)); up = n.cross(right)
        P = [((ob.matrix_world @ v.co).dot(right), (ob.matrix_world @ v.co).dot(up)) for v in me.vertices]; lo, hi = [min(c) for c in zip(*P)], [max(c) for c in zip(*P)]
        new = me.uv_layers.new(name='UVMap')
        for l in me.loops: new.data[l.index].uv = [(P[l.vertex_index][i] - lo[i]) / max(hi[i] - lo[i], 1e-9) for i in (0, 1)]
    uv = (me.uv_layers.active or me.uv_layers[0]).data; M = ob.matrix_world; best = {}
    for l in me.loops:                                   # (a quad cut in smaller ones keeps its true corners: only what is at a UV corner counts)
        t = uv[l.index].uv; k = tuple(round(c) for c in t)
        if max(abs(t[0] - k[0]), abs(t[1] - k[1])) < 0.02: best[k] = M @ me.vertices[l.vertex_index].co
    try: return (best[1, 0] - best[0, 0]).length / max((best[0, 1] - best[0, 0]).length, 1e-9)
    except KeyError: notes.append(ob.name + ': its UV do not reach the four corners of 0..1'); return None


def glow_sockets(nt):
    """the strengths of everything that glows in a node tree and in its groups: [(tree, socket)]"""
    out = []
    for n in nt.nodes:
        if n.type == 'GROUP' and n.node_tree: out += glow_sockets(n.node_tree)
        s = n.inputs.get('Strength') if n.type == 'EMISSION' else n.inputs.get('Emission Strength') if n.type == 'BSDF_PRINCIPLED' else None
        if s is not None and (s.is_linked or s.default_value > 0): out.append((nt, s))
    return out


def own(nt):
    """a copied material's tree: free of the first one's keys, its glowing groups its own too"""
    nt.animation_data_clear()
    for n in nt.nodes:
        if n.type == 'GROUP' and n.node_tree and glow_sockets(n.node_tree): n.node_tree = n.node_tree.copy(); own(n.node_tree)


def brightness(m):
    b = 0.0
    for n in (m.node_tree.nodes if m and m.node_tree else ()):
        if n.type in ('EMISSION', 'BSDF_PRINCIPLED'):
            s, c = n.inputs['Strength' if n.type == 'EMISSION' else 'Emission Strength'], n.inputs['Color' if n.type == 'EMISSION' else 'Emission Color']
            if s.is_linked and s.links[0].from_node.name.startswith('screens_x'): s = s.links[0].from_node.inputs[0]      # (its own strength, under the level)
            b = max(b, (1.0 if s.is_linked else s.default_value) * (1.0 if c.is_linked else max(c.default_value[:3])))
    return b


def light_material(m, key, g, frames, made):
    """a material's own copy for one light, its strengths x g over the frames (made: the copies by (material, light))"""
    if m is None or m.node_tree is None: return None
    if m.get('screens') == key: c = m                    # (attach ran before: its copy, its level nodes in place)
    elif (m.name, key) in made: return made[m.name, key]
    elif not glow_sockets(m.node_tree): return None
    else: c = made[m.name, key] = m.copy(); c.name = (m.name if 'screens' not in m else m['screens_of']) + '.' + key; c['screens_of'] = m.get('screens_of', m.name); own(c.node_tree)
    trees = {}
    for nt, s in glow_sockets(c.node_tree):
        trees[nt.as_pointer()] = nt; v = nt.nodes.get('screens_level')
        if v is None: v = nt.nodes.new('ShaderNodeValue'); v.name = v.label = 'screens_level'; v.location = (-900, 500)
        if s.is_linked and s.links[0].from_node.name.startswith('screens_x'): continue
        x = nt.nodes.new('ShaderNodeMath'); x.name = 'screens_x'; x.operation = 'MULTIPLY'; x.location = (-700, 500)
        if s.is_linked: nt.links.new(s.links[0].from_socket, x.inputs[0])
        else: x.inputs[0].default_value = s.default_value
        nt.links.new(v.outputs[0], x.inputs[1]); nt.links.new(x.outputs[0], s)
    c['screens'] = key
    for nt in trees.values():
        nt.nodes['screens_level'].outputs[0].default_value = g[0]; keys(nt, 'nodes["screens_level"].outputs[0].default_value', 0, frames, g)
    return c


def attach(scene=None, seed=0, fps=24, hour=14, frames=None, film=None, wide=False):
    """plugs the street's animations into the scene's screens, signs and lights. frames: (first, last), else the scene's own
    range; the clock starts at the first. hour: the street's hour (what is open, what the study's screen shows). film: True or
    False to choose Kirua's evening (None: drawn, 35 in 100). wide: the file's working space first set to Rec.2020, its colours
    converted (Blender's own operator; the rest of the image moves by a few levels of 255): positive Rec.709 light cannot show the
    games' pinks and teals through AgX, Rec.2020's can. Returns dict(plugged, missing, unknown, notes): plugged, a dict
    name -> what it plays; missing, the names awaited and not found; unknown, the screen_/light_/sign_/neon_ names nobody knows"""
    scene = scene or bpy.context.scene; S = json.load(open(os.path.join(DIR, 'screens.json'), encoding='utf-8'))
    if wide and bpy.data.colorspace.working_space == 'Linear Rec.709': bpy.ops.wm.set_working_color_space(working_space='Linear Rec.2020', convert_colors=True)
    f0, f1 = frames or (scene.frame_start, scene.frame_end); F = np.arange(f0, max(f1, f0) + 1); t = (F - f0) / fps
    view, clock = View(scene), np.arange(int(math.ceil((t[-1] + 0.1) * SIM)) + 1) / SIM; C = Curves(seed, clock); at = np.round(t * SIM).astype(int)
    plugged, unknown, notes, hit = {}, [], [], set(); opened = {k: hour_level(v, hour) for k, v in S['hours'].items()}
    bpy.context.view_layer.update(); lvl = lambda curve: [x for c in curve for x in (S['pictures'][c[8:]].get('level', []) if isinstance(c, str) else [c])]
    if scene.render.fps != fps: notes.append('the scene runs at %d frames a second, the animations were laid for %g' % (scene.render.fps, fps))
    for c in lvl(['picture:kirua_pc']):
        if c['kind'] == 'film': c['tonight'] = film
    screens, groups = [], {}
    for ob in sorted(scene.objects, key=lambda o: o.name):
        name = re.sub(r'\.\d+$', '', ob.name); m = None
        if ob.type == 'MESH' and name.startswith('screen_'):
            e = next((e for e in S['screens'] if re.fullmatch(e['match'], name)), None); mine = ob.get('screen_picture')
            if mine == '': notes.append(ob.name + ': kept as it was built'); continue
            if mine is None and e is None: unknown.append(ob.name); continue
            if mine is None and 'picture' in e and e['picture'] is None: notes.append(ob.name + ': its own picture, kept'); continue
            n = (re.search(r'(\d+)$', name) or [0, 1])[1]
            bring(ob, (e or {}).get('forward', 0))
            screens.append((ob, name, mine or e.get('picture') or e['pictures'][(int(n) + 1) % 2], (e or {}).get('start', 'zero'), (e or {}).get('fill')))
        else:
            for e in S['lights']:
                m = re.fullmatch(e['match'], name)
                if m: groups.setdefault(e['id'], (e, []))[1].append((ob, name, m.groupdict().get('i'))); break
            if not m and re.match(r'(screen|light|sign|neon)_', name): unknown.append(ob.name)

    # the screens: each one's cells over the time, then one image a picture with the cells it needs
    plan, table = {}, view.table() if screens else None
    for ob, name, pic, start, fill in screens:
        P = S['pictures'][pic]; lv = opened[P['hours']]; (w, h), a = P['cell'], quad(ob, notes); p = w / h
        show = (w, h) if fill or a is None or abs(a / p - 1) <= 0.03 else (w, w / a) if a < p else (h * a, h)      # (the quad's shape in the picture's own pixels: never less than all of it)
        more = tuple(math.ceil((show[i] - P['cell'][i]) / 2 - 1e-6) for i in (0, 1))
        plan.setdefault((pic, more), []).append((ob, name, lv, show, timeline(P, t, C.rng('play', name), P.get('start', start), hour, lv)))
    for (pic, more), L in sorted(plan.items()):
        P = S['pictures'][pic]; used = sorted({c for *_, T in L for c in T}); px = [P['cell'][i] + 2 * more[i] for i in (0, 1)]
        im, cols, rows, where, A = picture(pic, P, used, *more); far = view.far(A)
        if far > 0.002: notes.append('%s: %.1f %% of its pixels are colours this view cannot show within 8 %%%s' % (pic, 100 * far, '' if wide else ' (wide=True: fewer)'))
        if any(more): notes.append('%s whole, its background carried on %s px %s: %s' % (pic, max(more), 'at the left and the right' if more[0] else 'above and below', ', '.join(q[0].name for q in L)))
        for ob, name, lv, show, T in L:
            lv = lv + (1 - lv) * P.get('shut', 0.0); on = lv > 0 or 'off' not in P; level, tint = C.run(lvl(P.get('level', [])) if on else [], name)
            g = np.repeat((level[at] * (lv if on else 1))[:, None], 3, 1) * (1 if tint is None else tint[at])
            old = [s.material for s in ob.material_slots]; ob.data = ob.data.copy() if ob.data.users > 1 else ob.data; ob.data.materials.clear()
            ob.data.materials.append(screen_material(name, im, cols, rows, [where[c] for c in T], px, show, view.gain(g), F, table)); ob.data.polygons.foreach_set('material_index', [0] * len(ob.data.polygons))
            for m in old:
                if m and m.get('screens') and not m.users: bpy.data.materials.remove(m)
            q = [clip_of(P, *c) for c in T]; clips = [n for k, n in enumerate(q) if not k or q[k - 1] != n]
            plugged[ob.name] = pic + ': ' + ', '.join(clips[:12]); hit.add(name)

    # the signs and the lights: their own colour, their strength by the curve
    made = {}
    for key, (e, L) in groups.items():
        chase = sorted({i for _, _, i in L}) if any(c['kind'] == 'chase' for c in lvl(e['curve'])) else None
        base = max((s.material for ob, _, _ in L for s in getattr(ob, 'material_slots', ()) if s.material), key=brightness, default=None) if chase else None
        for ob, name, i in L:
            k = chase.index(i) if chase else int(i) - 1 if i and i.isdigit() else 0
            level, tint = C.run(lvl(e['curve']), key if not (i and not chase) else key + i, k, len(chase) if chase else 3); o = opened[e['hours']]; low = e.get('off', 0.0)
            if 'night' in e: o *= 1 - (1 - e['night']['level']) * opened[e['night']['hours']]
            level = low + (level[at] - low) * o; mean = 1 if tint is None else tint[at].mean(1); g = view.gain(level * mean); n = 0
            for q in [ob] + (list(ob.children_recursive) if ob.type == 'EMPTY' else []):
                if q.type == 'LIGHT':
                    if q.data.users > 1: q.data = q.data.copy()
                    d = q.data; d['screens_energy'] = d.get('screens_energy', d.energy); d['screens_color'] = d.get('screens_color', list(d.color)); keys(d, 'energy', -1, F, g * d['screens_energy']); d.energy = g[0] * d['screens_energy']; n += 1
                    if tint is not None:
                        for c in range(3): keys(d, 'color', c, F, tint[at][:, c] / mean * d['screens_color'][c])
                elif q.type in ('MESH', 'CURVE', 'FONT', 'SURFACE', 'META'):
                    for s in q.material_slots:
                        m = light_material(base if chase else s.material, key + ('' if not i else '_' + i), g, F, made)
                        if m:
                            if q.data.users > 1: s.link = 'OBJECT'
                            s.material = m; n += 1
            if n: plugged[ob.name] = key; hit.add(name)
            else: notes.append(ob.name + ': nothing in it glows, left as it is')
    for D in (bpy.data.materials, bpy.data.node_groups, bpy.data.images, bpy.data.actions):      # (what an earlier run left behind)
        for x in [x for x in D if not x.users and (x.name.startswith('screens_') or x.id_type == 'MATERIAL' and 'screens' in x)]: D.remove(x)
    return dict(plugged=plugged, missing=[n for n in S['expected'] if n not in hit], unknown=unknown,
                unmatched=[e['id'] for e in S['lights'] if e['id'] not in groups], notes=notes)
