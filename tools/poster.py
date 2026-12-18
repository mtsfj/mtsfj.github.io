#!/usr/bin/env python3
"""The street's poster: its first frame, as the hero shows it at once while three.js and the street load (index.html).

    python3 tools/poster.py            render, encode, compare: writes, for each set of SETS, assets/poster_<set>{open,settled}.{avif,webp}
                                       (whole) and assets/poster_<set>{open,settled}_m.{avif,webp} (a phone's: the middle CROP columns)
    python3 tools/poster.py --check    render and compare with the posters there (nothing written): run it after any change to the
                                       street's look (a layer, a light, a grade); a poster that no longer matches is redone by the first form
    python3 tools/poster.py --only n1,m3   only these posters (day: the 14 h ones; the names of NIGHT), either form

The sets (SETS): the ordinary days' (no prefix), the snow days' (snow_: the street at ?snow, its snow lying and its flurry, the
flakes left out as the rain is) and the hanami days' (hanami_: the street at ?hanami, its petals lying, the falling ones left out
as the rain is: street.js starts them with the fade). index.html's head picks the day's set by the same rule as the street (its
prefix: one line there); another kind of day gets its posters with one line in SETS and one there. Each set's query forces its
day either way (?nosnow&nohanami for the ordinary set), so a run on a snow day or in April renders the same files.
A set may wait for its own look (SETS' third item, a file): until that file exists the set is neither rendered nor checked, and
the head never asks for it. The hanami set waits for assets/hanami_lying.webp (tools/hanami_lying.py, from its generated drafts):
before it, a hanami day looks like any other at the fade's start (the falling petals start after it), so the ordinary posters
are right. The run that renders the set turns on index.html's switch for it (FLIP: `var hanamiPosters = false;` there becomes
true), so the head asks for those files only once they are written: no hanami day ever asks for a missing poster.

The night's (NIGHT; index.html picks them by the hour, its pick()): the street outside the painted evening's hours, at a sky of
its own, rendered on the sky of a day of its own (DEC, FEB, APR: window.__season on 18 December, 15 February, in April; the
visitor's hour the one given): e the evening (its sky's 21:17, the veil gone, the night not come), n1 the night with its places
open (0:47), n2 the deep night, shut (2:37), m0 and m1 the dawn (5:40, 6:25), a1, a2 and a3 the morning before the places open
(7:10 the sun on Fuji, 7:29 the sun up, 8:27 the blue hour gone), m3 the morning, open (7:40). Between two of them the street's look is the one over the other by the street's own
curve (its night's depth, its blue hour, its dawn), so index.html lays the second over the first by that curve's weight: within 6
of the street (below) all night, in December as in February or April (the street's sky moves with the season, its places and its
moon keep the visitor's hour: chosen so that what they change is small), the morning too (its places' opening, 8:30 in their 6 minutes, the shut morning's posters under the open one's).
Files poster_<set><name>_{open,settled}[_m]: the opening's first frame and the evening's under way, where they differ (e, n1, m3);
the others the settled one only (shut by then, the two are within 2: index.html takes it for both).

The first frame is drawn by the street itself (Chromium headless through Playwright for Node: npm i -g playwright; the repository
served on a free port), whole (1456 x 816, one pixel a scene pixel), at 14 h (the painted evening: everything open, no grade; the
hours index.html shows a poster at), the moment its fade starts: on the tab's first visit as the opening sets the street (open),
after it as the evening is under way (settled). The street draws its frames from its first one on, under the poster, while its
layers load; the fade starts PRE seconds later at the soonest (a fast machine with the layers in its cache), and by then what it
sets going at its start has settled: what the opening puts out goes out (Ichiraku's lanterns, 0.28 s), what draws itself on a
clock of its own has drawn (the balcony's room, a twentieth of a second), what eases to the hour's state has got there (a
screen out of its hours). So the street is stepped PRE seconds (1/60 s a frame, the opening held as before the fade), then its
clock held for the capture; the rain's two curtains left out (they fall over the poster, as over the placeholder before), the
homes' windows lit (street.js lights them under a poster); Math.random seeded, so it is the same each time. Encoded AVIF (4:4:4, QUALITY: about 200 KB, what a phone on 4G gets in well under a second; WebP for the browsers without it).
Printed: how far each poster is from its frame (per pixel, the largest channel), and how far the street's own first frame moves
from one load to the next (the water, the steam, the rain under the lamp, the lights' breathing: the poster can be no closer).
Needs Pillow built with AVIF (pip install pillow) and numpy.
"""
import argparse, functools, http.server, io, json, os, socket, subprocess, sys, tempfile, threading
import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
QUALITY = 78                                       # AVIF quality (4:4:4, tuned for SSIM: the painting's grain kept best)
CROP = (448, 1008)                                 # a phone's poster: these scene columns (index.html: a view up to 560 px wide, centred)
WEBP_QUALITY = 90
HOUR = 14
SETS = (('', 'nosnow&nohanami', None), ('snow_', 'snow', None), ('hanami_', 'nosnow&hanami', 'assets/hanami_lying.webp'))   # (the posters' prefix, the street's query for that day, the file the set waits for)
FLIP = {'hanami_': 'hanamiPosters'}                # (index.html's switch for a waiting set: true once its posters are written)
DEC = {'dawn': 1.083, 'duskA': 17.535, 'duskB': 18.209}   # window.__season on 18 December (index.html's head)
FEB = {'dawn': 0.514, 'duskA': 18.697, 'duskB': 19.314}   # (15 February)
APR = {'dawn': 0, 'duskA': 20, 'duskB': 21}               # (April's, and any day on a clock other than Paris's)
NIGHT = (('e', 18.5, True, DEC), ('n1', 22.0, True, DEC), ('n2', 3.0, False, DEC), ('m0', 6.75, False, DEC), ('m1', 7.5, False, DEC),
         ('a1', 7.17, False, APR), ('a2', 8.0, False, FEB), ('a3', 8.45, False, APR), ('m3', 8.75, True, DEC))   # (name, the hour, open and settled or settled only, that day's sky)
PRE = 0.5                                          # seconds of the street's own frames before its fade, at the soonest (above)

CAPTURE = r"""
// (written by tools/poster.py) the street at its fade's start, held: node capture.js <url> <out.png> <settled 0|1> <pre seconds> [season JSON]
const pw = require('playwright'), fs = require('fs');
const [url, out, settled, pre, season] = process.argv.slice(2);
(async () => {
  const b = await pw.chromium.launch();
  const ctx = await b.newContext({ viewport: { width: 1456, height: 816 }, deviceScaleFactor: 1, serviceWorkers: 'block' });
  await ctx.addInitScript((season) => {            // seeded, the clock held (dt 0) until told
    // (each caller its own seeded sequence, by where it is called from: the same draws whatever runs between them)
    const sites = new Map(), h32 = (str) => { let h = 2166136261; for (let i = 0; i < str.length; i++) { h ^= str.charCodeAt(i); h = Math.imul(h, 16777619); } return h >>> 0; };
    const m32 = (a) => { a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
    Math.random = function () { const st = new Error().stack.split('\n').slice(2, 4).map((l) => { const m = l.match(/at (?:(\S+) \()?.*:(\d+):(\d+)\)?$/); return m ? (m[1] || '') + ':' + m[3] : l; }).join('|'); const c = (sites.get(st) || 0) + 1; sites.set(st, c); return m32(h32(st) ^ Math.imul(c, 0x9E3779B1) ^ 4242); };
    window.__dt = 0;
    Object.defineProperty(window, '__poster', { value: { on: true }, writable: false });   // (street.js as under a poster; none drawn)
    if (season) Object.defineProperty(window, '__season', { value: season, writable: false });   // (the night's: the street's sky on that day)
  }, season ? JSON.parse(season) : null);
  if (settled === '1') await ctx.addInitScript(() => { try { sessionStorage.setItem('mtsfj-opened', '1'); } catch (e) {} });
  await ctx.route(/\/assets\/street(\.min)?\.js(\?.*)?$/, async (route) => {
    const r = await route.fetch(); let s = await r.text();
    if (/\.min\.js/.test(route.request().url())) s = fs.readFileSync(process.env.STREET_SRC, 'utf8');   // (the readable source: its names)
    const rep = (a, c) => { if (s.indexOf(a) < 0) throw new Error('street.js changed: ' + a.slice(0, 50)); s = s.replace(a, c); };
    rep('const dt = Math.min(clock.getDelta(), 0.05); t += dt;', 'const dt = window.__dt; t += dt;');
    rep('THREE.DefaultLoadingManager.onLoad = () => {', 'THREE.DefaultLoadingManager.onLoad = () => { window.__loaded = true;');   // (everything in: on a slow machine the fade may have started before)
    rep('\n  frame();\n  if (reduced) setTimeout(frame, 800);', '\n  window.__S = { frame, renderer, rain, rain2, FADE, LATE, OPEN, PACE, FJCL, FJG, get t() { return t; } };\n  frame();\n  if (reduced) setTimeout(frame, 800);');
    await route.fulfill({ response: r, body: s, headers: { ...r.headers(), 'content-length': undefined } });
  });
  const p = await ctx.newPage(); const errs = [];
  p.on('pageerror', (e) => errs.push(e.message)); p.on('console', (m) => { if (m.type() === 'error' && !/poster_|Failed to load resource/.test(m.text())) errs.push(m.text()); });
  await p.goto(url, { waitUntil: 'load', timeout: 120000 });
  await p.waitForFunction(() => window.__S, null, { timeout: 60000 });
  await p.evaluate(() => { window.__S.PACE.t0 = Infinity; });
  await p.waitForFunction(() => { const S = window.__S; return window.__loaded && S.FADE.done && S.LATE.started && S.LATE.pending === 0; }, null, { timeout: 180000, polling: 250 });
  await p.waitForTimeout(1500);
  const png = await p.evaluate(async (pre) => {
    const S = window.__S, R = S.renderer;
    window.requestAnimationFrame = () => 1; await new Promise((r) => setTimeout(r, 300));
    const f0 = S.FADE.t0; S.FADE.t0 = -1; S.OPEN.t0 = -1;   // (as before the fade, while `pre` seconds of frames go by: the opening waits, the homes' windows keep their first spell)
    const real = R.render; R.render = function () {};
    for (let done = 0; done < pre - 1e-9; done += 1 / 60) { window.__dt = Math.min(1 / 60, pre - done); S.frame(); }
    R.render = real; S.FADE.t0 = f0; S.OPEN.t0 = S.t; window.__dt = 0;
    Object.assign(S.FJCL, { t: 0, c: 0, g: [0, 0, 0] }); S.FJG.t = 0;   // (the clocks that start once the street has faded in: at their start)
    S.rain.visible = false; S.rain2.visible = false;
    S.frame();
    return R.domElement.toDataURL('image/png');
  }, +pre);
  fs.writeFileSync(out, Buffer.from(png.split(',')[1], 'base64'));
  if (errs.length) { console.error(errs.join('\n')); process.exit(2); }
  await b.close();
})();
"""


def serve():
    h = functools.partial(http.server.SimpleHTTPRequestHandler, directory=ROOT)
    class Quiet(h.func):
        def log_message(self, *a): pass
    s = socket.socket(); s.bind(('127.0.0.1', 0)); port = s.getsockname()[1]; s.close()
    srv = http.server.ThreadingHTTPServer(('127.0.0.1', port), functools.partial(Quiet, directory=ROOT))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, port


def capture(port, settled, pre, tmp, q='nosnow', hour=HOUR, season=None):
    js = os.path.join(tmp, 'capture.js'); open(js, 'w').write(CAPTURE)
    out = os.path.join(tmp, f'first_{q}_{hour}_{settled}_{pre}.png')
    env = dict(os.environ, STREET_SRC=os.path.join(ROOT, 'assets', 'street.js'))
    if 'NODE_PATH' not in env:
        g = subprocess.run(['npm', 'root', '-g'], capture_output=True, text=True).stdout.strip()
        if g: env['NODE_PATH'] = g
    subprocess.run(['node', js, f'http://127.0.0.1:{port}/index.html?hour={hour}&{q}', out, '1' if settled else '0', str(pre)] + ([json.dumps(season)] if season else []), check=True, env=env)
    return np.asarray(Image.open(out).convert('RGB'))


def diff(a, b):
    d = np.abs(a.astype(int) - b.astype(int)).max(axis=2)
    return {'max': int(d.max()), 'mean': round(float(d.mean()), 2), 'over8': round(float((d > 8).mean()), 4), 'over32': round(float((d > 32).mean()), 5)}


def encode(rgb):
    im = Image.fromarray(rgb, 'RGB')
    b = io.BytesIO(); im.save(b, 'AVIF', quality=QUALITY, subsampling='4:4:4', speed=4, advanced=(('tune', 'ssim'),)); avif = b.getvalue()
    b = io.BytesIO(); im.save(b, 'WEBP', quality=WEBP_QUALITY, method=6); webp = b.getvalue()
    return avif, webp


def main():
    ap = argparse.ArgumentParser(description="le poster de la rue (voir la docstring)")
    ap.add_argument('--check', action='store_true', help="compare seulement, n'écrit rien")
    ap.add_argument('--only', default='', help="ces affiches seulement : day (celles de 14 h), les noms de NIGHT (n1,m3...)")
    a = ap.parse_args()
    html = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
    sets = []
    for pfx, q, need in SETS:                      # (a set waiting for its own look: skipped until that file exists)
        if need and not os.path.exists(os.path.join(ROOT, need)):
            print(f'{pfx or "(ordinary)"}: waits for {need}, not rendered')
            continue
        sw = FLIP.get(pfx)
        if a.check and sw and f'var {sw} = true;' not in html:
            print(f'{pfx}: index.html does not ask for it yet ({sw}): run python3 tools/poster.py'); continue
        sets.append((pfx, q))
    only = set(a.only.split(',')) if a.only else None
    jobs = [('', HOUR, None, True)] + [(n + '_', h, sea, two) for n, h, two, sea in NIGHT]   # (the name's part, the hour, the season, open too)
    jobs = [j for j in jobs if only is None or (j[0][:-1] or 'day') in only]
    srv, port = serve()
    report = {}
    with tempfile.TemporaryDirectory() as tmp:
        for (pfx, q), (key, hour, season, two), (name, settled) in ((s, j, n) for s in sets for j in jobs for n in (('open', False), ('settled', True))):
            if not (two or settled): continue
            if pfx == 'hanami_' and key: continue        # (the cherries' days: their day posters only; their nights take the ordinary set's)
            ref = capture(port, settled, PRE, tmp, q, hour, season)
            later = capture(port, settled, PRE + 3, tmp, q, hour, season)   # (the same frame after 3 s more of waiting for the layers: what moves by itself)
            for sfx, sl in (('', slice(None)), ('_m', slice(*CROP))):
                name_s = pfx + key + name + sfx
                avif_p, webp_p = (os.path.join(ROOT, 'assets', f'poster_{name_s}.{x}') for x in ('avif', 'webp'))
                r0, l0 = np.ascontiguousarray(ref[:, sl]), np.ascontiguousarray(later[:, sl])
                if not a.check:
                    avif, webp = encode(r0)
                    open(avif_p, 'wb').write(avif); open(webp_p, 'wb').write(webp)
                r = {'bytes': {'avif': os.path.getsize(avif_p), 'webp': os.path.getsize(webp_p)}, 'living': diff(r0, l0)}
                for x, pth in (('avif', avif_p), ('webp', webp_p)):
                    dec = np.asarray(Image.open(pth).convert('RGB'))
                    r[x] = diff(dec, r0); r[x + '_vs_3s'] = diff(dec, l0)
                report[name_s] = r
                print(name_s, json.dumps(r))
    srv.shutdown()
    for pfx, _ in sets:                            # (a waiting set's posters written: index.html may now ask for them)
        sw = FLIP.get(pfx)
        if sw and not a.check and f'var {sw} = false;' in html:
            html = html.replace(f'var {sw} = false;', f'var {sw} = true;', 1)
            open(os.path.join(ROOT, 'index.html'), 'w', encoding='utf-8').write(html)
            print(f'index.html: {sw} = true (its posters are written)')
    bad = [n for n, r in report.items() if r['avif']['over32'] > 0.001 or r['avif']['mean'] > 3.5]
    if bad:
        print('the poster no longer matches the street:', ', '.join(bad), '(python3 tools/poster.py)')
        sys.exit(1)


if __name__ == '__main__':
    main()
