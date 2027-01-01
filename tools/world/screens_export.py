#!/usr/bin/env python3
"""The street's screens as flat sheets for the 3D world: the same animations as the painted street, from its own sources.

    NODE_PATH=/opt/node-tools/node_modules python3 -B tools/world/screens_export.py [--only giant,study] [--lang en|fr]

Writes assets/world_screens/*.webp (lossless, one cell a frame, left to right then down) and assets/world_screens/screens.json:
what plays where, by which rule, and the curves of the signs and of the lights. tools/world/screens.py plugs them into a
Blender scene; the browser reads the same file (its 'web' field says how).

Where each picture comes from (nothing is redrawn here):
  giant        tools/soda_corner.py: clip_pictures, static_pictures (480 x 160), its LED rows and its 0.8 as screen_frame;
               a keyframe held two frames is stored once (the slow push in moves it by half a pixel at most), 'seq' plays it twice;
               off: the dark face by tools/screen_off.py's own numbers
  vending_ad   assets/z7_adscreen.webp: the glass of its 48 cells
  study        assets/street.js: SCN, scrStep, scrKey, scrDraw and his sequences, run in a browser on a seeded clock
  kirua_pc     tools/src/kirua_bay_room.webp: the monitor in the room's drawing, the chair before it taken out
  center_pc    assets/street.js: the PC's own screen (256 x 192) as the click opens it; 'street' the 12 x 9 pixels of the painting
  hoshikuzu, yuhi_drive, kuma_sukui   assets/arcade.js: each machine's attract mode, one whole cycle, 24 frames a second
  fuse         assets/street.js: fzScreen, the little display of the electrical box
Needs Pillow, numpy, scipy, node and its playwright (Chromium). Serves the repository on 127.0.0.1:8871 while it runs."""
import argparse, functools, http.server, json, os, re, subprocess, sys, tempfile, threading
import numpy as np
from PIL import Image

sys.dont_write_bytecode = True
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ASSETS, SRC = os.path.join(ROOT, 'assets'), os.path.join(ROOT, 'tools', 'src')
OUT = os.path.join(ASSETS, 'world_screens')
PORT = 8871
sys.path.insert(0, os.path.join(ROOT, 'tools'))


# ---------------------------------------------------------------------------------------------------------------- sheets
def sheet(name, frames, cols=None):
    """the frames (h, w, 3) in one lossless sheet; its entry for screens.json"""
    F = np.stack([np.asarray(f, np.uint8) for f in frames]); n, h, w = F.shape[:3]
    cols = cols or min(n, max(1, 4096 // w)); rows = -(-n // cols)
    S = np.zeros((rows * h, cols * w, 3), np.uint8)
    for k in range(n):
        r, c = divmod(k, cols); S[r * h:(r + 1) * h, c * w:(c + 1) * w] = F[k]
    path = os.path.join(OUT, name + '.webp')
    Image.fromarray(S).save(path, 'WEBP', lossless=True, quality=100, method=6)
    assert (np.asarray(Image.open(path).convert('RGB')) == S).all(), name
    print('%-28s %4d cells %4d x %-4d sheet %4d x %-4d %7d bytes' % (name, n, w, h, S.shape[1], S.shape[0], os.path.getsize(path)), flush=True)
    return dict(file=name + '.webp', cols=cols, rows=rows)


def cells(png, n, w, h, cols):
    S = np.asarray(Image.open(png).convert('RGB'))
    return [S[(k // cols) * h:(k // cols + 1) * h, (k % cols) * w:(k % cols + 1) * w] for k in range(n)]


# --------------------------------------------------------------------------------------------------- the browser's captures
# every page: a seeded Math.random and a requestAnimationFrame fired by hand, so the same frames come out each time
JS_CLOCK = r"""
(seed) => {
  let s = seed | 0;
  window.__seed = (v) => { s = v | 0; };
  Math.random = () => { s = (s + 0x6D2B79F5) | 0; let t = Math.imul(s ^ (s >>> 15), 1 | s); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
  const Q = []; let id = 0, now = 0;
  window.__hold = (at) => {
    now = at || 0; window.requestAnimationFrame = (f) => { Q.push([++id, f]); return id; };
    window.cancelAnimationFrame = (k) => { const j = Q.findIndex((q) => q[0] === k); if (j >= 0) Q.splice(j, 1); };
  };
  window.__tick = (ms) => { now += ms || 1000 / 60; for (const [, f] of Q.splice(0)) f(now); };
}"""
JS = r"""
const { chromium } = require('playwright'), fs = require('fs');
const [PORT, LANG, DIR, WHAT] = process.argv.slice(2), want = new Set(WHAT.split(','));
const CLOCK = %s;
const png = (n, url) => fs.writeFileSync(DIR + '/' + n + '.png', Buffer.from(url.split(',')[1], 'base64'));
const say = (o) => console.log(JSON.stringify(o));
// YUHI DRIVE's own drawing let past its screen's edges (48 px on each side, 32 under it): the same road, sky and city, a wider window
const PAST = [['g.drawImage(C.sky, 0, 0);', 'g.drawImage(C.sky, 0, 0, 1, YD.HOR, -48, 0, 224, YD.HOR); g.drawImage(C.sky, 0, 0);'],
  ['g.drawImage(img, -o, y); g.drawImage(img, 256 - o, y);', 'g.drawImage(img, -256 - o, y); g.drawImage(img, -o, y); g.drawImage(img, 256 - o, y);'],
  ['R(g, 0, YD.HOR, YD.W, YD.H - YD.HOR, YC.g0); R(g, 0, YD.HOR, YD.W, 1, YC.glow);', 'R(g, -48, YD.HOR, 224, YD.H - YD.HOR + 32, YC.g0); R(g, -48, YD.HOR, 224, 1, YC.glow);'],
  ['bot = Math.min(YD.H, ', 'bot = Math.min(YD.H + 32, '], ['R(g, 0, y, YD.W, 1, s.band', 'R(g, -48, y, 224, 1, s.band'], ['let maxy = YD.H, x = 0', 'let maxy = YD.H + 32, x = 0']];
(async () => {
  const b = await chromium.launch();
  const c = await b.newContext({ viewport: { width: 1456, height: 816 }, locale: LANG });
  await c.route('**/blank.html', (r) => r.fulfill({ contentType: 'text/html; charset=utf-8', body: '<!DOCTYPE html><html lang="' + LANG + '"><head><meta charset="utf-8"></head><body></body></html>' }));
  const blank = async () => { const p = await c.newPage(); p.on('pageerror', (e) => { console.error(e.message); process.exitCode = 1; });
    await p.addInitScript('(' + CLOCK + ')(20270101); window.__hold();'); await p.goto('http://127.0.0.1:' + PORT + '/blank.html'); return p; };

  // the three games: the attract's three pages over the demo, from one title page to the next
  for (const [i, name, skip, seed] of [[0, 'hoshikuzu', 0, 3], [1, 'yuhi_drive', 1, 11], [3, 'kuma_sukui', 1, 5]]) {
    if (!want.has(name)) continue;
    const p = await blank(), yuhi = name === 'yuhi_drive';
    if (yuhi) await p.route('**/arcade.js', async (r) => { let js = await (await r.fetch()).text();
      for (const [a, z] of PAST) { if (js.split(a).length !== 2) throw Error('arcade.js changed: ' + a); js = js.replace(a, () => z); } await r.fulfill({ contentType: 'text/javascript; charset=utf-8', body: js }); });
    await p.addScriptTag({ url: '/assets/arcade.js' });
    const r = await p.evaluate(([i, skip, seed, yuhi]) => {
      __seed(seed); ARCADE.open(i); const S = ARCADE.machine(i), w = S.cv.width, h = S.cv.height, cols = Math.floor(4096 / w), page = [];
      let steps = 0; const step = () => { const was = S.page; __tick(); steps++; return was === 2 && S.page === 0; };
      while (skip > 0) if (step()) skip--;
      steps = 0; const keep = [], past = { below: [48, 124, 128, 32, 32, []], left: [0, 0, 48, 124, 85, []], right: [176, 0, 48, 124, 85, []] }; let end = false;
      const wide = document.createElement('canvas'); wide.width = 224; wide.height = 156; const wg = wide.getContext('2d'); wg.translate(48, 0);
      for (let k = 0; !end; k++) { while (steps < Math.round(k * 2.5) && !end) end = step(); if (end) break;      // (60 steps a second, 24 frames)
        const f = document.createElement('canvas'); f.width = w; f.height = h; f.getContext('2d').drawImage(S.cv, 0, 0); keep.push(f); page.push(S.page);
        if (yuhi) { S.G.draw(wg); for (const k in past) { const [x, y, a, b, , L] = past[k], q = document.createElement('canvas'); q.width = a; q.height = b; q.getContext('2d').drawImage(wide, -x, -y); L.push(q); } } }
      const grid = (L, w, h, cols) => { const cv = document.createElement('canvas'); cv.width = cols * w; cv.height = Math.ceil(L.length / cols) * h; const g = cv.getContext('2d'); L.forEach((f, k) => g.drawImage(f, (k %% cols) * w, Math.floor(k / cols) * h)); return cv.toDataURL('image/png'); };
      const o = { n: keep.length, w, h, cols, pages: [page.indexOf(1), page.indexOf(2)], url: grid(keep, w, h, cols), past: {} };
      if (yuhi) for (const k in past) { const [, , a, b, n, L] = past[k]; o.past[k] = { cell: [a, b], cols: n, url: grid(L, a, b, n) }; }
      return o;
    }, [i, skip, seed, yuhi]);
    png(name, r.url); delete r.url; for (const k in r.past) { png(name + '_' + k, r.past[k].url); delete r.past[k].url; } say({ name, ...r }); await p.close();
  }

  // his study's screen and the electrical box's display: the street's own functions, cut out of street.js, on a small bench
  if (want.has('study') || want.has('fuse')) {
    const p = await blank();
    const r = await p.evaluate(async ([doStudy, doFuse]) => {
      const js = await (await fetch('/assets/street.js')).text(), out = [];
      const cut = (a, z, after) => { const i = js.indexOf(a); if (i < 0) throw Error('not found: ' + a); const j = js.indexOf(z, i + a.length); if (j < 0) throw Error('no end: ' + z); return js.slice(i, after ? j + z.length : j); };
      const line = (a) => cut(a, '\n');
      const grid = (keep, w, h, cols) => { const cv = document.createElement('canvas'); cv.width = cols * w; cv.height = Math.ceil(keep.length / cols) * h; const g = cv.getContext('2d');
        keep.forEach((d, k) => g.putImageData(d, (k %% cols) * w, Math.floor(k / cols) * h)); return cv.toDataURL('image/png'); };
      if (doStudy) {
        const img = new Image(); img.src = '/assets/study_screens.webp'; await img.decode();
        const code = ['const reduced = false, RM = { stand: 0 }, imgOk = () => true, RIMG = { scrn: IMG }, CLOCK = { h: HOUR, wake: 0 };',
          'const ws = { screen: true, x: 0, seq: null, actT: 5 + Math.random() * 8, blink: 0, S: 1, kill: 0, flash: 0 };',
          line('const MSA = {'), cut('function scrTint()', '\n  function tintPx'), cut('const SCN = {', 'return SCN.cv;\n  }', true),
          cut('const SEQ = {', "['game3', 0.3]] };", true), cut('function play(seq, loop, then)', '\n  function walkTo(dir)'),
          // stepRoom while he sits, in its order: the acts, the sequence, the kills, the screen's clock; drawn 15 times a second
          'if (scrTint() === "game") gaming(); else typing();',
          'return (dt) => { const W = ws; W.actT -= dt; if (!W.seq) seatedNext(); stepSeq(dt);',
          '  if (scrTint() === "game") { W.kill = (W.kill || 6) - dt; if (W.kill < 0) { scrKill(); W.kill = 4 + Math.random() * 8; } }',
          '  scrStep(dt); return () => { scrDraw(scrTint()); return SCN.g.getImageData(0, 0, MSA.scrn.w, MSA.scrn.h); }; };'].join('\n');
        const keep = [], clips = {};
        for (const [name, hour, secs, seed] of [['code', 14, 120, 7], ['paper', 23, 60, 8], ['game', 1, 60, 9]]) {
          __seed(seed); const step = new Function('IMG', 'HOUR', code)(img, hour); clips[name] = [keep.length, secs * 15];
          for (let k = 0; k < secs * 15; k++) { let draw; for (let j = 0; j < 4; j++) draw = step(1 / 60); keep.push(draw()); }
        }
        const at = new Function(line('const MSA = {') + '\nreturn MSA.scrn.at;')();
        out.push({ name: 'study', n: keep.length, w: keep[0].width, h: keep[0].height, cols: 128, clips, at, url: grid(keep, keep[0].width, keep[0].height, 128) });
      }
      if (doFuse) {
        const src = ['const AK = 1, PW = {}, reduced = false, arcS = { t: 0 }, ARC_PINS = { disp: [[0, 0], [12, 0], [12, 8], [0, 8]] };',   // (flat: the wall's slant taken out)
          cut('const FZ_CODE = 2003', '// the cabinets that boot after'), 'return { FZ, arcS, draw: () => fzScreen(1) };'].join('\n');
        const cv = document.createElement('canvas'); cv.width = 12; cv.height = 8; const ag = cv.getContext('2d', { willReadFrequently: true });
        const F = new Function('ag', src)(ag), keep = [], clips = {};
        for (const [name, n, fps] of [['dead', 47, 15], ['live', 80, 8]]) { F.FZ.state = name; F.FZ.live = 0; clips[name] = [keep.length, n];
          for (let k = 0; k < n; k++) { F.arcS.t = k / fps + 1e-6; F.draw(); keep.push(ag.getImageData(0, 0, 12, 8)); } }
        out.push({ name: 'fuse', n: keep.length, w: 12, h: 8, cols: 32, clips, url: grid(keep, 12, 8, 32) });
      }
      return out;
    }, [want.has('study'), want.has('fuse')]);
    for (const o of r) { png(o.name, o.url); delete o.url; say(o); } await p.close();
  }

  // the Center's PC: the street itself opened at 14 h, its PC clicked, its canvas read frame by frame
  if (want.has('center_pc')) {
    const p = await c.newPage(); await p.addInitScript('(' + CLOCK + ')(20270101);');
    await p.addInitScript((l) => { try { localStorage.setItem('lang', l); } catch (e) {} }, LANG);
    await p.goto('http://127.0.0.1:' + PORT + '/?hour=14&lang=' + LANG, { waitUntil: 'load' });
    await p.evaluate((l) => { document.documentElement.lang = l; }, LANG); await p.waitForTimeout(9000);
    const click = async (n) => { for (let k = 0; k < n && !(await p.$('.pk.on')); k++) { await p.mouse.move(881, 605); await p.mouse.click(881, 605); await p.waitForTimeout(700); } };
    await click(20); await p.waitForTimeout(1500);                           // (opened once, its font in; shut; then again, its clock held)
    for (let k = 0; k < 5 && await p.$('.pk.on'); k++) { await p.keyboard.press('Escape'); await p.waitForTimeout(300); }
    await p.evaluate(() => { __hold(performance.now()); }); await click(3);
    const r = await p.evaluate(() => {
      const cv = document.querySelector('.pk-scr'); if (!cv) throw Error('the PC did not open');
      const g = cv.getContext('2d'), keep = [], cols = 16; let menu = 0;
      while (!menu && keep.length < 120) { __tick(1000 / 24); const f = document.createElement('canvas'); f.width = cv.width; f.height = cv.height; f.getContext('2d').drawImage(cv, 0, 0); keep.push(f);
        const d = g.getImageData(40, 11, 1, 1).data; if (d[0] > 235 && keep.length > 20) menu = keep.length - 1; }      // (the menu's box up)
      const o = document.createElement('canvas'); o.width = cols * cv.width; o.height = Math.ceil(keep.length / cols) * cv.height; const q = o.getContext('2d');
      keep.forEach((f, k) => q.drawImage(f, (k %% cols) * cv.width, Math.floor(k / cols) * cv.height));
      return { n: keep.length, menu, w: cv.width, h: cv.height, cols, lang: document.documentElement.lang, url: o.toDataURL('image/png') };
    });
    png('center_pc', r.url); delete r.url; say({ name: 'center_pc', ...r }); await p.close();
  }
  await b.close();
})().catch((e) => { console.error(e); process.exit(1); });
"""


def browser(what, lang, tmp):
    """the captures asked for, as PNG sheets in tmp, and what the browser says of each"""
    js = os.path.join(tmp, 'capture.cjs'); open(js, 'w', encoding='utf-8').write(JS % JS_CLOCK)
    r = subprocess.run(['node', js, str(PORT), lang, tmp, ','.join(sorted(what))], capture_output=True, text=True, timeout=600)
    if r.returncode: raise SystemExit('the browser failed:\n' + r.stderr)
    return {o['name']: o for o in map(json.loads, r.stdout.splitlines())}


# -------------------------------------------------------------------------------------------------------------- pictures
def line(F, side):
    """a side's own background: along that edge of the frames (n, h, w, 3), the colour each pixel has most of the time; [[colour, pixels], ...]"""
    L = dict(above=F[:, 0], below=F[:, -1], left=F[:, :, 0], right=F[:, :, -1])[side].astype(np.uint32) @ np.array([65536, 256, 1], np.uint32); out = []
    for x in range(L.shape[1]):
        u, c = np.unique(L[:, x], return_counts=True); q = '#%06x' % u[c.argmax()]
        if out and out[-1][0] == q: out[-1][1] += 1
        else: out.append([q, 1])
    return dict(line=out)


def led(a):
    """the giant screen's LED rows and its dimming, as tools/soda_corner.py's screen_frame lays them"""
    h = a.shape[0]; row = np.where(np.floor((np.arange(h) + 0.5) / h * 54) % 2 == 1, 0.86, 1.0)[:, None, None]
    return np.round(a.astype(float) * row * 0.8).astype(np.uint8)


def giant():
    import soda_corner as S
    sheets, clips = {}, {}
    for name, file, grid, fit in S.SCREEN_CLIPS:
        pics, pal = S.clip_pictures(name, file, grid, fit); seq, keep = [], []
        for j, p in enumerate(pics):                       # (3i and 3i + 1 are one keyframe: kept once)
            if j % 3 != 1: keep.append(led(np.asarray(p.quantize(palette=pal, dither=Image.Dither.NONE).convert('RGB'))))
            seq.append(len(keep) - 1)
        sheets[name] = sheet('screen_giant_' + name, keep, 5)
        clips[name] = dict(sheet=name, first=0, count=len(pics), seq=seq, fps=S.CLIP_FPS, loops=S.CLIP_LOOPS)
    st = [led(np.asarray(p.quantize(colors=24, method=0, dither=0).convert('RGB'))) for p in S.static_pictures()]
    sheets['static'] = sheet('screen_giant_static', st + [giant_off()], 4)
    clips['static'] = dict(sheet='static', first=0, count=3, fps=S.STATIC_FPS, loops=1)
    clips['off'] = dict(sheet='static', first=3, count=1, fps=0, loops=0)
    return dict(cell=[480, 160], sheets=sheets, clips=clips, hours='screen', off='off', around=dict(above=dict(line=[['#0c0f16', 480]]), below=dict(line=[['#0c0f16', 480]])),      # (rows of LEDs left unlit, its dark face; at the sides its landscape, mirrored)
                play=dict(rule='shuffle', clips=[c[0] for c in S.SCREEN_CLIPS], between='static',
                          note='the first cut at random, then each time one of the five others, never the same twice running; each cut plays its loops, then the static once'))


def giant_off():
    """the screen switched off, flat: tools/screen_off.py's cabinets, modules, louvres, joints and lip"""
    import screen_off as O
    w, h = 480, 160; nc, nr, mc, mr = O.GRID; H = 1.36
    rng = np.random.default_rng(O.SEED)
    cab = 1 + O.MURA[0] * rng.standard_normal((nr, nc)); mod = 1 + O.MURA[1] * rng.standard_normal((nr * mr, nc * mc))
    rows = 1 + O.ROWS[1] * rng.standard_normal((int(np.ceil(H / O.ROWS[0])) + 2, nc * mc))
    x, y = np.meshgrid((np.arange(w) + 0.5) / w, (np.arange(h) + 0.5) / h)
    f = cab[(y * nr).astype(int), (x * nc).astype(int)] * mod[(y * nr * mr).astype(int), (x * nc * mc).astype(int)] \
        * rows[(y * H / O.ROWS[0]).astype(int), (x * nc * mc).astype(int)]
    f[h // 2 + 1] *= O.LIP; f[h // 2] *= O.JOINT
    for k in range(1, nc): f[:, k * w // nc] *= O.JOINT
    return np.clip(np.round(f[..., None] * O.FACE + 2), 0, 255).astype(np.uint8)      # (+ 2: the street it sends back)


def vending_ad():
    im = np.asarray(Image.open(os.path.join(ASSETS, 'z7_adscreen.webp')).convert('RGB'))
    F = [im[6:132, 60 * k + 3:60 * k + 54] for k in range(48)]
    return dict(cell=[51, 126], around={k: dict(line=[['#0b0809', n]]) for k, n in (('above', 51), ('below', 51), ('left', 126), ('right', 126))}, sheets=dict(main=sheet('screen_vending_red', F, 16)),
                clips={n: dict(first=16 * i, count=16, fps=8, loops=1) for i, n in enumerate(('jugg', 'speed', 'tap'))},
                hours='always', play=dict(rule='sequence', clips=['jugg', 'speed', 'tap'], note='for ever, in this order'))


def study(o, png):
    F = cells(png, o['n'], o['w'], o['h'], o['cols'])
    x, y = o['at'][0] - 511, o['at'][1] - 502              # (the monitor in the window's picture, WIN)
    px = lambda n: np.asarray(Image.open(os.path.join(ASSETS, n)).convert('RGB')).astype(float)[y:y + o['h'], x:x + o['w']]
    F.append(np.clip(px('z5_dark.webp') + 0.04 * px('z5_screen.webp'), 0, 255))      # (nobody there: its standby, 0.2 squared)
    clips = {n: dict(first=a, count=c, fps=15, loops=0) for n, (a, c) in o['clips'].items()}
    clips['code']['around'] = dict(above=dict(edge=[0, 1]), below=dict(edge=[2, 1]), left=dict(line=[['#0d151e', 11]]), right=dict(edge=[0, 1]))      # (blank rows of the editor, as of the terminal; the gutter)
    clips['paper']['around'] = dict(above=dict(edge=[0, 1]), below=dict(edge=[8, 1]), left=dict(edge=[0, 1]), right=dict(edge=[0, 1]))      # (blank rows, half source, half page)
    clips['asleep'] = dict(first=o['n'], count=1, fps=0, loops=0)
    return dict(cell=[o['w'], o['h']], sheets=dict(main=sheet('screen_study', F, 128)), clips=clips, hours='study', off='asleep', start='random',
                play=dict(rule='by_hour', hours=[[22.5, 24.5, 'paper'], [0.5, 3, 'game'], [3, 22.5, 'code']],
                          seated=dict(at_load=0.55, first=[25, 95], stay=[45, 125], away=[25, 70]), away='asleep',
                          note='shown while he sits at his desk; away: asleep. From midnight to 3 h he stays'),
                level=[dict(kind='blink', low=0.846, every=[0.5, 2.0], last=[0.07, 0.17], up=6, down=8)])


def kirua_pc():
    """the monitor's glass in the drawing of his room; the chair's back that hides its lower left taken out: the city of
    its right half carried over there, mirrored, a little lower, under the drawing's own sky"""
    a = np.asarray(Image.open(os.path.join(SRC, 'kirua_bay_room.webp')).convert('RGB').crop((738, 555, 1032, 703))).astype(float)
    h, w = a.shape[:2]; X, out = 188, a.copy()             # (X: the chair's right end, at the glass's foot)
    for x in range(X):
        v = (a[:, x, 2] > a[:, x, 0] + 15) & (a[:, x, 2] > a[:, x, 1] + 40)
        top = next((y for y in range(88, h) if not v[y:y + 5].any()), h) - 3
        if top >= h - 3: continue
        m = 2 * X - x; m = 2 * (w - 1) - m if m >= w else m; m = 2 * X - m if m < X else m
        off, ext = int(round(30 * min(1, (X - x) / 60))), a[top - 3:top, x].mean(0)
        for y in range(top, h):
            s = a[y - off, min(m, w - 1)]; out[y, x] = s if s[0] < 140 or (y > h - 22 and s[0] < 200) else ext
    im = Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)).resize((w // 2, h // 2), Image.BOX)      # (its own pixels are 2 wide)
    return dict(cell=[w // 2, h // 2], sheets=dict(main=sheet('screen_kirua_pc', [im], 1)), clips=dict(still=dict(first=0, count=1, fps=0, loops=0)),
                hours='always', play=dict(rule='still', clip='still'),
                level=[dict(kind='film', share=0.35, calm=dict(level=[0.04, 0.12], every=[12, 52], ease=3, life=dict(seed=6.1, a=0.2)),
                            film=dict(level=[0.02, 0.32], every=[0.5, 3.5], ease=12, cool=0.4, tint=[0.8, 0.9, 1]),
                            note='the picture x (1 + f x tint), f drawn again every so often; a film evening 35 times in 100: its light jumps from shot to shot')])


CENTER_LIFE = [dict(kind='life', seed=7.7, a=0.07), dict(kind='dips', every=[6, 20], step=0.06, steps=[0.62, 0.92, 0.74, 0.96])]


def center_pc(o, png):
    F = cells(png, o['n'], o['w'], o['h'], o['cols'])
    a = np.asarray(Image.open(os.path.join(ASSETS, 'pkpc.webp')).convert('RGB'))[7:16, 59:71].copy()
    sky = [pc_sky(y) for y in range(192)]; assert np.abs(np.array(sky[:140]) - F[o['menu']][:140, 255]).max() <= 1, 'the blue of the PC'
    side = [['#%02x%02x%02x' % tuple(q), 1] for q in sky]
    for c in (1, 7): a[:, c] = a[:, c + 1]                 # (the door's two mullions, before it in the painting)
    return dict(cell=[o['w'], o['h']], sheets=dict(main=sheet('screen_center', F, 16)),
                clips=dict(menu=dict(first=o['menu'], count=1, fps=0, loops=0), boot=dict(first=0, count=o['menu'], fps=24, loops=1)),
                around=dict(above=dict(edge=[0, 2]), below=dict(edge=[48, 2]), left=dict(line=side), right=dict(line=side)),      # (its blue, its scan lines: none of its boxes)
                street=dict(cell=[12, 9], **sheet('screen_center_street', [a], 1)), hours='always', play=dict(rule='still', clip='menu'), level=CENTER_LIFE,
                note="the street paints this very screen 12 x 9 pixels small ('street'); here it is at its own size, as a click opens it; 'boot': it comes on")


def pc_sky(y):
    """the PC's blue at a row: street.js's pkScreen, its steps of four rows, its scan lines"""
    u = y // 4 * 4 / 191; c = [round(166 - 40 * u), round(220 - 30 * u), round(250 - 14 * u)]
    return [round(v + (d - v) * 15 / 255) for v, d in zip(c, (20, 70, 130))] if y % 2 else c


def game(name, o, png):
    a, b = o['pages']; n = o['n']; F = np.stack(cells(png, n, o['w'], o['h'], o['cols'])); around = {k: line(F, k) for k in ('above', 'below', 'left', 'right')}
    if name == 'kuma_sukui': around['above'], around['below'] = dict(line=[['#ee86bc', o['w']]]), dict(line=[['#2a0c3a', o['w']]])      # (its walls' pink over its lamp; its panel's plum under)
    for k, q in o['past'].items():                           # (YUHI DRIVE: the scenery itself, frame by frame)
        around[k] = dict(cell=q['cell'], **sheet('arcade_%s_%s' % (name, k), cells(png[:-4] + '_%s.png' % k, n, *q['cell'], q['cols']), q['cols']))
    return dict(cell=[o['w'], o['h']], around=around, sheets=dict(main=sheet('arcade_' + name, F, o['cols'])),
                clips=dict(title=dict(first=0, count=a, fps=24, loops=1), scores=dict(first=a, count=b - a, fps=24, loops=1), how_to=dict(first=b, count=n - b, fps=24, loops=1)),
                **(dict(hours='arcade', shut=claw_shut()) if name == 'kuma_sukui' else dict(hours='always')),      # (the cabinets' screens stay on all night, the claw machine shuts)
                play=dict(rule='sequence', clips=['title', 'scores', 'how_to']))


def claw_shut():
    """the claw machine's glass when the arcade is shut, as a share of its light: the room's two pictures, lit and shut"""
    a = np.asarray(Image.open(os.path.join(ASSETS, 'arcade_interior.webp')).convert('RGB')) @ [0.299, 0.587, 0.114]
    return round(float(a[512:626, 8:20].mean() / a[126:240, 8:20].mean()), 2)


def fuse(o, png):
    F = np.stack(cells(png, o['n'], 12, 8, o['cols'])); glass = lambda f: {k: line(f, k) for k in ('above', 'below', 'left', 'right')}
    return dict(cell=[12, 8], sheets=dict(main=sheet('screen_fuse', F, 32)),
                clips=dict(dead=dict(first=0, count=47, fps=15, loops=0, around=glass(F[:47])), live=dict(first=47, count=80, fps=8, loops=0, around=glass(F[47:]))),
                hours='always', play=dict(rule='still', clip='dead', note="'live' once the fuse box is solved"))


# --------------------------------------------------------------------------------------------- what plays where, the lights
SCREENS = [dict(match='screen_giant', picture='giant', fill=True),      # (frame to frame, as on the painting)
           dict(match='screen_vending_red', picture='vending_ad', forward=0.014),      # (metres, before the real cooler's bottles)
           dict(match='screen_study', picture='study'),
           dict(match='screen_kirua_pc', picture='kirua_pc'),
           dict(match='screen_center', picture='center_pc'),
           dict(match='screen_arcade_1', picture='hoshikuzu'),
           dict(match='screen_arcade_2', picture='yuhi_drive'),
           dict(match='screen_arcade_(3|5|7|8|10|12|15)', picture='hoshikuzu', start='random'),             # (each the game its marquee names in tools/world/arcade.py,
           dict(match='screen_arcade_(4|6|9|11|13|14|16)', picture='yuhi_drive', start='random'),           #  16 the racing seat)
           dict(match=r'screen_(arcade_)?claw\w*|screen_arcade_wall_\w+', picture='kuma_sukui', start='random'),
           dict(match=r'screen_(arcade_)?fuse\w*', picture='fuse'),
           dict(match='screen_arcade_office', picture=None),                                           # (the desk computer upstairs: its own picture)
           dict(match=r'screen_arcade_\d+', pictures=['hoshikuzu', 'yuhi_drive'], start='random')]     # (any other: odd, even)

EXPECTED = ['screen_giant', 'screen_vending_red', 'screen_study', 'screen_kirua_pc', 'screen_center', 'screen_arcade_1', 'screen_arcade_2', 'screen_arcade_3',
            'light_vending_logo', 'light_vending_1', 'light_vending_2', 'light_vending_3', 'light_game_bulbs_a', 'light_game_bulbs_b']      # (said missing if the scene has none)

HOURS = dict(always=[0, 24], screen=[8.5, 25], arcade=[8.5, 25], dagashi=[8.5, 21.5], ramen=[8.5, 26], oden=[8.5, 25], study=[7.5, 27],
             lantern9=[8.5, 24.5], farSigns=[8.5, 25], tvB=[20.1, 25.25], naruto=[17.5, 26], centerNight=[1, 6])


def vend_off():
    """the middle machine with its tube out, as a share of its light: the unlit front laid at 0.85 over the lit one"""
    L = lambda a: (a[..., :3] @ [0.299, 0.587, 0.114]).mean()
    city = np.asarray(Image.open(os.path.join(ASSETS, 'layer_city_off.webp')).convert('RGB')).astype(float)[543:731, 285:350]
    lit = np.asarray(Image.open(os.path.join(ASSETS, 'z7_vending.webp')).convert('RGBA')).astype(float)
    al = lit[..., 3:] / 255; on = (city * (1 - al) + lit[..., :3] * al)[36:179, 22:42]
    off = np.asarray(Image.open(os.path.join(ASSETS, 'z7_vendoff.webp')).convert('RGB')).astype(float)
    return round(0.15 + 0.85 * float(L(off) / L(on)), 2)


def lights():
    """the signs and the lights: who (match, the object's whole name), when (hours), how their level moves (curve, in the
    order given, multiplied). A level is the share of its lit colour seen on the screen (0 to 1), as an opacity on the site"""
    life = lambda seed, a: dict(kind='life', seed=seed, a=a)
    stut = lambda first, every, last, slot, p, low, seed: dict(kind='stutter', first=first, every=every, last=last, slot=slot, p=p, low=low, seed=seed)
    tint = lambda first: dict(kind='steps', levels=[1.0, 1.05, 1.0, 1.08], first=first, hold0=[0, 3], hold=[0.6, 3.6])
    return [
        dict(id='game_sign', match=r'(light|neon)_game_(letters|band|kana|face|sign)\w*|sign_game(_\w+)?', hours='arcade', curve=[life(5.3, 0.03)]),
        dict(id='game_claw', match=r'light_game_claw\w*', hours='arcade', curve=[life(5.3, 0.03), stut([20, 60], [30, 90], [0.4, 1.2], 0.05, 0.55, 0.25, 5.3)]),
        dict(id='game_bulbs', match=r'light_game_bulbs_(?P<i>[a-z])', hours='arcade', curve=[dict(kind='chase', step=0.16667, low=0.33)]),
        dict(id='arcade_pink_sign', match=r'light_blade_\w+|(light|neon|sign)_arcade_(neon|kana|wall|sign)\w*', hours='arcade',
             curve=[life(8.8, 0.0175), stut([5, 15], [25, 70], [0.25, 0.65], 0.045, 0.5, 0.65, 8.8), tint(3)]),
        dict(id='arcade_spill', match=r'light_arcade_spill\w*', hours='arcade', curve=[life(8.8, 0.0287), stut([5, 15], [25, 70], [0.25, 0.65], 0.045, 0.5, 0.426, 8.8)]),
        dict(id='arcade_claw', match=r'light_claw_\w+', hours='arcade', curve=[tint(0)]),
        dict(id='arcade_tubes', match=r'light_neon_\w+', hours='arcade', curve=[]),
        dict(id='vending_2', match=r'light_vending_2', hours='always', curve=[life('vending', 0.05), stut([20, 70], [50, 150], [0.35, 0.9], 0.09, 0.55, vend_off(), 'vending')]),
        dict(id='vending', match=r'light_vend(ing)?(_\w+)?', hours='always', curve=[life('vending', 0.05)]),
        dict(id='center_emblem', match=r'(light|sign|neon)_(center_|pokemon_)?(emblem|pokeball|ball)\w*|(center|pokemon)_(emblem|sign|logo)\w*|(light|sign|neon)_center(_sign|_logo)?', hours='always',
             night=dict(hours='centerNight', level=0.4), curve=[life('emblem', 0.04), stut([3, 11], [40, 120], [0.25, 0.75], 0.07, 0.45, 0.15, 'emblem')]),
        dict(id='center_pc', match=r'light_center_(pc|screen)', hours='always', curve=CENTER_LIFE),
        dict(id='center_heal', match=r'light_center_heal\w*?_?(?P<i>[1-6])', hours='centerNight', curve=[dict(kind='heal', step=0.35, first=[30, 90], every=[40, 100])]),
        dict(id='exit_sign', match=r'((light|sign|neon)_)?(center_|roji_)?exit(_sign|_box)?|(light|sign|neon)_roji\w*', hours='always', curve=[]),
        dict(id='ramen_neon', match=r'sign_neon|(light|sign|neon)_(ichiraku|ramen)(_(neon|sign|board|emblem|kana)\w*)?|ichiraku_(sign_)?neon\w*', hours='ramen', curve=[life(11.3, 0.035)]),
        dict(id='ramen_lamps', match=r'(light_)?(ichiraku|ramen)_(wall_)?lamp_?(?P<i>[12])?\w*', hours='ramen', curve=[life([5.9, 7.2], 0.06)]),
        dict(id='oden_sign', match=r'(light|sign|neon)_oden(_(sign|box|kana|board)\w*)?|oden_(sign|light)(_box|_face)?', hours='oden',
             curve=[dict(kind='tube', first=[45, 120], every=[45, 120], last=[0.35, 1.25], hold=[0.05, 0.18], back=0.35, low=[0.45, 0.70])]),
        dict(id='oden_lantern', match=r'(light_)?(oden_lantern|lantern_oden)\w*', hours='oden', curve=[]),
        dict(id='dagashi_sign', match=r'(light|sign|neon)_dagashi(ya)?(_(sign|box|kana|board)\w*)?|dagashi(ya)?_sign\w*', hours='dagashi', curve=[life('dagashi', 0.05)]),
        dict(id='end_lantern', match=r'(light_)?(end|endhouse|house9|far_house)_lantern\w*', hours='lantern9', curve=[dict(kind='breath', w=[1, 1.6], seed='lantern9')]),
        dict(id='tv_balcony', match=r'light_(tv_balcony|balcony_tv|b_tv|tv_b)\w*', hours='tvB',
             curve=[dict(kind='tv', shot=[0.6, 4], dark=dict(p=0.22, level=[0.32, 0.48]), level=[0.62, 1], ease=14, tones=[[0.3, [0.82, 0.92, 1]], [0.55, [1, 1, 1]], [0.15, [1.22, 1.04, 0.8]]])]),
        dict(id='tv_naruto', match=r'light_(tv_naruto|naruto_tv)\w*', hours='naruto',
             curve=[dict(kind='tv', shot=[0.6, 4], level=[0.45, 0.85], ease=14, tones=[[0.7, [0.5, 0.68, 1]], [0.3, [0.8, 0.85, 1]]])]),
        dict(id='kirua_pc', match=r'light_kirua_(pc|screen|monitor)\w*', hours='always', curve=['picture:kirua_pc']),
        dict(id='study_pc', match=r'light_study_(pc|screen|monitor)\w*', hours='study', curve=['picture:study']),
        dict(id='far_sign', match=r'(light|sign|neon)_far_sign\w*', hours='farSigns', off=0.42, curve=[stut([6, 26], [9, 37], [0.2, 0.7], 0.08, 0.45, 0.35, 'far')]),
        dict(id='far_lanterns', match=r'light_far_lantern_?(?P<i>\d)?\w*', hours='farSigns', off=0.42, curve=[dict(kind='breath', w=[1.1, 2], seed='far')]),
        dict(id='far_beacons', match=r'light_far_beacon_?(?P<i>\d)?\w*', hours='always', curve=[dict(kind='beacon', period=2, rise=0.06, hold=0.44, out=0.56, phase=[0, 0.7, 1.3], peak=0.95)]),
        dict(id='camera_led', match=r'light_(wall_)?camera(_led)?', hours='always', curve=[dict(kind='beat', period=2, on=0.14, low=0.45)]),
    ]


CURVES = dict(
    life='1 - a (0.5 + 0.3 sin(t r1 + 7.13 s) + 0.2 sin(t r2 + 3.71 s)), r1 = 0.23 + 0.41 frac(0.618 s), r2 = 0.97 + 0.83 frac(0.382 s); s: seed, a name = one random number 0..100 shared by all who name it',
    stutter="every so often (first, then every: seconds drawn between the two) for 'last' seconds: in each slot, low with probability p (frac(sin(12.9898 s + 78.233 floor(t / slot)) 43758.5453) < p), else as it was",
    dips='every so often, one step after the other', steps='one of the levels at random, held so long', blink='low for a moment, eased (up, down: shares a second)',
    chase='floor(t / step) mod n = its letter: lit, else low (n: how many letters the scene has)', tube='for a moment: down to one of low, back to 1, every hold',
    breath='0.955 + 0.045 sin(w t + s) (0.7 + 0.3 sin(0.37 t + 2 s))', tv='a level and a tone a shot, x (0.965 + 0.035 sin(29 t + s) sin(7.3 t)), eased',
    film="f eased to its target; the picture x (1 + f x tint)", heal='the six come on one by one, then blink three times together', beacon='a slow beat: smooth rise, hold, smooth fall (shares of the period)', beat='1 for so long at each period, else low')

WEB = """Same sheets, same rules. Who shows what: the first entry whose 'match' is the object's whole name (Python's regular expressions: (?P<i> is (?<i> in JavaScript).
THREE.TextureLoader -> t.colorSpace = SRGBColorSpace (the site's r128: t.encoding = sRGBEncoding and renderer.outputEncoding = sRGBEncoding; without either, leave both out); t.magFilter = t.minFilter = NearestFilter; t.generateMipmaps = false;
t.repeat.set(1 / cols, 1 / rows); mesh.material = new MeshBasicMaterial({ map: t, toneMapped: false }) (toneMapped false: the sheets are the colours to show, no correction to make).
A clip at time q (seconds since it began): k = floor(q * fps) % count (fps 0: 0); cell = seq ? seq[k] : first + k; t.offset.set((cell % cols) / cols, 1 - (floor(cell / cols) + 1) / rows). One clone of the texture a screen.
Play: 'sequence' the clips one after the other, each count * loops / fps seconds, round again; 'shuffle' see giant.play.note: load only the cut that plays and the next one (a sheet each), as the street does; 'still' one clip; 'by_hour' the clip of the visitor's hour (hours past midnight as 24 +).
Shape: a screen's own width over its height, measured on its quad in metres, against its cell's w / h. Within 3 %: the cell fills it. Else never stretched, never cut: the whole cell, its pixels square, in the middle, and its own background carried on over the two sides left, pixel for pixel. The easy way: a CanvasTexture of the quad's shape (w x round(w / shape) px when it is taller, round(h * shape) x h when it is wider), its two sides then its cell drawn in it each time the cell changes (drawImage, imageSmoothingEnabled = false); the sheets then need not go to the graphics card.
What a side is, in the clip's 'around', else the picture's ('above', 'below', 'left', 'right'); i = 1, 2, 3... pixels out of the cell, its line j = the j-th in from that edge, 0 the edge: {edge: [c, n]} line c + ((-i % n + n) % n); {line: [[colour, pixels], ...]} that one line, from the left or from the top, the same at each i; {file, cell, cols, rows} a strip of its own for each frame, the cell of the same number, its near edge against the picture (past its depth, its last line again); {mirror: c}, or nothing said (c = 0): line 2 c + i.
Level: material.color.setScalar(level) for a screen; for a sign or a light, multiply the emissive intensity (or the light's) by level ** 2.2. The curves are street.js's own (lightLife, stutOn, stepBay, stepPkpc, stepOdenBox): take them from there, or from tools/world/screens.py, which has every kind below.
Hours: open(h) = smoothstep over 0.1 h after opening and before closing (openK in street.js), h and h + 24 both tried; shut: a screen shows its 'off' clip (the claw machine, without one, dims to 'shut'), a light goes to 'off' (else 0).
The arcade's games can also run live: load assets/arcade.js and use ARCADE.machine(i).cv as a CanvasTexture; the sheets are lighter."""


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--only', default='', help='these pictures only, or rules: none, the lists and curves rewritten (the other pictures kept from screens.json)'); ap.add_argument('--lang', default='en', choices=('en', 'fr'))
    A = ap.parse_args(); os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, 'screens.json'); names = ['giant', 'vending_ad', 'study', 'kirua_pc', 'center_pc', 'hoshikuzu', 'yuhi_drive', 'kuma_sukui', 'fuse']
    want = [n for n in names if not A.only or n in A.only.split(',')]
    P = json.load(open(path, encoding='utf-8'))['pictures'] if A.only and os.path.exists(path) else {}
    live = {n for n in want if n not in ('giant', 'vending_ad', 'kirua_pc')}
    with tempfile.TemporaryDirectory() as tmp:
        cap = {}
        if live:
            class Quiet(http.server.SimpleHTTPRequestHandler):
                def log_message(self, *a): pass
            srv = http.server.ThreadingHTTPServer(('127.0.0.1', PORT), functools.partial(Quiet, directory=ROOT))
            threading.Thread(target=srv.serve_forever, daemon=True).start()
            try: cap = browser(live, A.lang, tmp)
            finally: srv.shutdown(); srv.server_close()
        for n in want:
            png = os.path.join(tmp, n + '.png')
            P[n] = dict(giant=giant, vending_ad=vending_ad, kirua_pc=kirua_pc)[n]() if n not in live else \
                study(cap[n], png) if n == 'study' else center_pc(cap[n], png) if n == 'center_pc' else fuse(cap[n], png) if n == 'fuse' else game(n, cap[n], png)
    doc = dict(about='Every animated screen, sign and light of the street, flat, for its 3D world. Written by tools/world/screens_export.py.', language=A.lang,
               cells='a sheet: cols x rows cells of cell = [w, h] px, left to right then down; a quad shows one cell, its UV 0..1 from the bottom left',
               hours=HOURS, screens=SCREENS, expected=EXPECTED, pictures={n: P[n] for n in names if n in P}, lights=lights(), curves=CURVES, web=WEB.split('\n'))
    flat = []                                              # (what carries a picture on: one side a line)
    def hide(x):
        if isinstance(x, list): return [hide(v) for v in x]
        return {k: {q: flat.append(v[q]) or '@%d@' % (len(flat) - 1) for q in v} if k == 'around' else hide(v) for k, v in x.items()} if isinstance(x, dict) else x
    txt = json.dumps(hide(doc), ensure_ascii=False, indent=1)
    txt = re.sub(r'\[[^\[\]{}"]*\]', lambda m: re.sub(r'\s+', ' ', m.group(0)).replace('[ ', '[').replace(' ]', ']'), txt)      # (lists of numbers on one line)
    txt = re.sub('"@(\\d+)@"', lambda m: json.dumps(flat[int(m.group(1))], separators=(',', ':')), txt); assert json.loads(txt) == json.loads(json.dumps(doc))
    open(path, 'w', encoding='utf-8').write(txt + '\n')
    tot = sum(os.path.getsize(os.path.join(OUT, f)) for f in os.listdir(OUT)); print('total %.2f MB in %s' % (tot / 1e6, OUT))


if __name__ == '__main__': main()
