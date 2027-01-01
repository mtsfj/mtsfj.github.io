/* The core against the 2D street: its own functions are cut out of assets/street.js, run beside ours on the same draws, and the
   numbers compared. node tools/world/live/test.js [path of street.js] (without it: git show origin/main:assets/street.js) */
'use strict';
const assert = require('assert'), vm = require('vm'), fs = require('fs'), cp = require('child_process');
const LIVE = require('./core.js');
const src = process.argv[2] ? fs.readFileSync(process.argv[2], 'utf8') : cp.execSync('git show origin/main:assets/street.js', { maxBuffer: 1 << 26, cwd: __dirname }).toString();
const cut = (a, b, from) => { const i = src.indexOf(a, from || 0); assert(i >= 0, 'not in street.js: ' + a); const j = src.indexOf(b, i + a.length); assert(j >= 0, 'not in street.js: ' + b); return src.slice(i, j); };
const near = (a, b, e, m) => assert(Math.abs(a - b) <= (e || 1e-9), m + ': ours ' + a + ', the site ' + b);
let n = 0;
const ok = (name, f) => { const k = f(); n++; console.log('ok  ' + name + (k ? '  (' + k + ')' : '')); };

// the site's side: one box, its pieces, its random the one we give
function site(hour, season, rnd) {
  const M = {}; Object.getOwnPropertyNames(Math).forEach((k) => { M[k] = Math[k]; }); M.random = rnd;
  const c = vm.createContext({ Math: M, console, window: { __season: season }, location: { search: '?hour=' + hour }, URLSearchParams, performance, reduced: false, t: 0, requestAnimationFrame() { } });
  const code = [
    'var PW = { on: false }, REDN = { on: false, k: 0 }, FIN = { dawn: -1 }, FINS = { t: -1 }, OPEN = { on: false }, FADE = { t0: 0 }, POSTER = null, ws = { L: 1 }, WIN2 = { I: [1, 1, 1, 1] }, ADS = {};',
    'var SKYF = { dawnT: -1 }, SKYD = {}, FARON = [1, 1, 1], VEC = { value: { set() {}, setRGB() {}, x: 0 } }, COL = { material: { color: { setScalar() {} } }, position: {} };',
    'var NRU = new Proxy({}, { get: () => ({ value: { set() {}, setRGB() {}, x: 0 } }) }), MK = {}, MT = { value: { set() {} } }, farMat = { uniforms: { uLitK: {} } };',
    'var marsDot = COL, moonMesh = COL, station = COL, MOONP = { x: 0, y: 0, s: 0 }, city = COL, sky = COL, fujiNight = COL, nightSys = () => true, vendOff = { material: { opacity: 0 } }, sodaFx = () => {}, z9Shadow = () => {};',
    cut('const SEASON = ', 'const skSm'), cut('const skSm', '// the sky\'s hour (skyHours'), cut('const SKYW', '// ---- the stars'),
    cut('const CLOCK = {', 'const NGRADE'), cut('const nSmooth', 'const localHour'), cut('const NHOURS = {', '// the last train'),
    cut('function farLit', '// the last train'), cut('function skyHours', 'station.position.x') + '}',
    cut('function lightLife', 'const COMP_KIND'), cut('const FLICK', '\n'), cut('const TV_TONE', '\n'),
    cut('const CTOP', '\n'), cut('function cTopStep', '// ---- the balcony door'), cut('const BTOP', '\n'),
    cut('const gust = {', 'renderer.localClippingEnabled'), cut('const LULL', 'function rainAmount'), cut('const STAGE = {', '// ---- the Battle Bus'), cut('const SKYLINE', '\n'),
    'var comps = []; function stepComps(dt) { ' + cut('for (const c of comps) {\n      const u = c.userData;', 'stepHeal(dt);') + ' }',
    'function hourTo(h) { CLOCK.h = h; nightState(skyHour(h), CLOCK.S); nightLife(h + CLOCK.wake); skyHours(CLOCK.S, 0); }',
    'Object.assign(globalThis, { SKYF, CLOCK, NIGHT, NHOURS, openK, nightOpen, skyHour, gust, stepGust, gustBlow, LULL, stepLull, STAGE, lightLife, stutOn, comps, stepComps, CTOP, BTOP, hourTo, farLit });'
  ].join('\n');
  vm.runInContext(code, c, { filename: 'street.js (cut)' });
  return c;
}
// two sides on the same draws: both are made, then each gets its own copy of one fresh sequence
function pair(hour, seed) {
  let a = LIVE.seeded(1), b = LIVE.seeded(1);
  const S = site(hour, SEASONS[0], () => a()), L = LIVE.create({ hour, season: SEASONS[0], random: () => b() });
  const again = () => { a = LIVE.seeded(seed); b = LIVE.seeded(seed); }; again();
  return { S, L, again };
}
const SEASONS = [{ dawn: 0, duskA: 20, duskB: 21 }, { dawn: 1.06, duskA: 17.53, duskB: 18.2 }];

ok('the day: sky, hours of the places, homes, cars, every 3 minutes, two seasons', () => {
  let k = 0;
  for (const se of SEASONS) {
    const S = site(12, se, LIVE.seeded(7)), L = LIVE.create({ hour: 12, season: se, seed: 7 }), C = L.clock;
    C.hours.tvB = Array.from(S.NHOURS.tvB);
    for (let h = 0; h < 24; h += 0.05) {
      S.hourTo(h); C.fixed = h; C.next = 0; C.step(0);
      const F = S.SKYF, K = C.sky, w = ' at ' + h.toFixed(2) + ' h';
      near(K.h, S.skyHour(h), 1e-9, 'the sky\'s hour' + w);
      for (const q of ['nt', 'dw', 'dp', 'star', 'mars', 'dayL', 'air', 'day', 'mx', 'my', 'up']) near(K[q], F[q], 1e-9, q + w);
      for (const q of ['home', 'busy', 'farX', 'cars', 'signs']) near(C.night[q], S.NIGHT[q], 1e-9, q + w);
      for (const q of Object.keys(C.hours).concat(['center', 'centerNight', 'emblem'])) { near(C.open(q), S.openK(q), 1e-9, 'open ' + q + w); if (C.hours[q]) assert.strictEqual(C.openNow(q), S.nightOpen(q), q + w); k++; }
    }
  }
  return k + ' opening levels';
});

ok('the season: as index.html has it on 16 December and 1 July, on Paris\'s clock', () => {
  const html = process.argv[2] ? null : cp.execSync('git show origin/main:index.html', { maxBuffer: 1 << 26, cwd: __dirname }).toString(); if (!html) return 'skipped';
  const i = html.indexOf('window.__season = '), code = html.slice(i, html.indexOf('</script>', i));
  const run = (d) => cp.execFileSync(process.execPath, ['-e', `const D=Date,T=${d};global.window={};const R=class extends D{constructor(...a){super(...(a.length?a:[T]))}};R.UTC=D.UTC;global.Date=R;${code};console.log(JSON.stringify([window.__season,require(${JSON.stringify(__dirname + '/core.js')}).season(new R())]))`], { env: Object.assign({}, process.env, { TZ: 'Europe/Paris' }) }).toString();
  const out = [Date.UTC(2026, 11, 16, 12), Date.UTC(2027, 6, 1, 12)].map((d) => { const [a, b] = JSON.parse(run(d)); assert.deepStrictEqual(b, a); return b.duskA.toFixed(2); });
  assert(+out[0] < 18, 'December\'s dusk'); return 'dusk at ' + out.join(' and ') + ' h';
});

ok('the wind: an hour of it', () => {
  const { S, L } = pair(19.5, 21), W = L.wind, T = {}, of = { frisson: 'shiver', rafale: 'gust', bourrasque: 'squall' };
  Object.assign(W, { next: 5, squall: 300 }); Object.assign(S.gust, { next: 5, squall: 300 });
  for (let i = 0, was = 0; i < 3600 * 60; i++) {
    S.stepGust(1 / 60); W.step(1 / 60);
    near(W.k, S.gust.k, 1e-9, 'wind at ' + (i / 60).toFixed(2) + ' s'); assert.strictEqual(W.kind, of[S.gust.kind] || null);
    if (W.n !== was) { was = W.n; T[W.kind] = (T[W.kind] || 0) + 1; }
    near(W.x / W.fall, -(40 + 260 * S.gust.k) / (520 + 260 * S.gust.k), 1e-9, 'the rain\'s slant');
  }
  assert(T.shiver && T.gust && T.squall); return JSON.stringify(T);
});

ok('the lulls: two hours of rain', () => {
  const { S, L } = pair(19.5, 4); L.rain.next = S.LULL.next = 240; let m = 1;
  for (let i = 0; i < 7200 * 30; i++) { S.stepLull(1 / 30); L.rain.step(1 / 30); near(L.rain.k, S.LULL.k, 1e-9, 'rain'); near(L.rain.drip, S.LULL.drip, 1e-9, 'eaves'); m = Math.min(m, L.rain.k); }
  assert.strictEqual(m, 0);
});

ok('the lights: each kind beside the site\'s own loop, at seven hours and through a driven evening', () => {
  const mine = { neon: 'neon', lamp: 'lamp', shop: 'shop', tube: 'tube', sign: 'sign', vend: 'vend', home: 'home', lantern: 'lantern', tv: 'tv', center: 'window' };
  const names = { neon: 'z4_emblem', shop: 'win_z7_shop', tube: 'z5_alley', sign: 'z7_dagsign', lantern: 'win_z9_lantern', tv: 'win_b_mid', center: 'win_z4_shop' };
  const hours = { neon: 'emblem', shop: 'dagashi', tube: 'exit', sign: 'dagashi', lantern: 'lantern9', tv: 'tvB', center: 'center' };
  let k = 0;
  for (const kind of Object.keys(mine)) for (const h0 of [19.5, 21.45, 22.5, 0.4, 2, 5, 8.45]) {
    const { S, L, again } = pair(h0, 77), C = L.clock; C.hours.tvB = Array.from(S.NHOURS.tvB);
    const u = L.lights.add({ name: 'x', kind, hours: hours[kind] || null, rank: 0.4, on: true }), st = u.stut;
    S.comps.push({ userData: { name: names[kind] || 'x', kind: mine[kind], shop: kind === 'center', seed: u.seed, next: u.next, burst: 0, on: true, stut: st || 0, onT: u.onT, offT: u.offT, w: u.w, rank: 0.4 },
      material: { opacity: u.own, color: { r: 1, g: 1, b: 1, setRGB(r, g, b) { this.r = r; this.g = g; this.b = b; } } }, position: {} });
    L.lights.settled = true; u.fresh = false; again();
    for (let i = 0; i < 60 * 400; i++) {
      const h = (h0 + i / 60 / 3600 * 6) % 24, dt = 1 / 60;                          // (the clock six times as fast: a closing in each run)
      S.hourTo(h); C.fixed = h; C.next = 0; C.step(0); S.t += dt; S.NIGHT.snap = false;
      S.stepComps(dt); L.lights.step(dt); near(u.own, S.comps[0].material.opacity, 1e-9, kind + ' at ' + h.toFixed(3) + ' h'); k++;
      if (kind === 'tv') near(u.color[2], S.comps[0].material.color.b, 1e-9, 'the television\'s tone');
    }
  }
  return k + ' levels';
});

ok('the director: two thousand asks, answers and idle timers', () => {
  const { S, L } = pair(19.5, 5), r = LIVE.seeded(12), A = S.STAGE, B = L.stage, N = ['bus', 'oden', 'flyer', 'gengar', 'bbus', 'climber', 'cat'];
  A.onYield('oden', () => A.done('oden')); B.onYield('oden', () => B.done('oden'));
  let yes = 0;
  for (let i = 0; i < 2000; i++) {
    const dt = r() * 6, name = r.pick(N), w = r(), a = [[r() * 900, 300 + r() * 200, 950 + r() * 400, 600]].map((q) => [q[0], q[1], q[0] + 200, q[3]]);
    S.t += dt; L.t += dt;
    if (w < 0.55) { const o = { lane: name === 'bbus' || name === 'climber' ? 'sky' : 'street', prio: r() < 0.1 ? 2 : 1 }; if (r() < 0.6) { o.area = a; if (r() < 0.5) o.sweep = [10, 20, 0, 0]; } const s = 5 + r() * 40, x = A.ask(name, s, o); assert.strictEqual(B.ask(name, s, o), x, name + ' at ask ' + i); yes += x; }
    else if (w < 0.65) assert.strictEqual(B.spot('cat', 20, { area: a, soft: true }), A.spot('cat', 20, { area: a, soft: true }));
    else if (w < 0.75) { A.done(name); B.done(name); }
    else if (w < 0.8) { A.hold('set', ['bbus']); B.hold('set', ['bbus']); } else if (w < 0.88) { A.release('set'); B.release('set'); }
    else if (w < 0.94) assert.strictEqual(B.free(a, 5), A.free(a, 5));
    else { const s = r() * 300; assert.strictEqual(B.due(name, s), A.due(name, s), 'due'); }
  }
  assert(yes > 50); return yes + ' starts';
});

ok('the rest: ground and sky places never meet, the bag empties, the same seed the same street, reduced motion still', () => {
  const L = LIVE.create({ hour: 19.5, seed: 4 }); L.stage.spot('a', 50, { area: [[0, 0, 5, 5]] });
  assert(!L.stage.free([[1, 1, 2, 2]], 1)); assert(L.stage.free([[1, 1, 2, 2]], 1, { sky: true }));
  let k = 0; L.bag.add(() => k++); L.bag.add(() => k++); L.dispose(); L.dispose(); assert.strictEqual(k, 2);
  const go = (o) => { const l = LIVE.create(o); const q = [l.lights.add({ kind: 'neon' }), l.lights.add({ kind: 'home' }), l.lights.add({ kind: 'lamp' }), l.lights.add({ kind: 'sign', hours: 'dagashi' }), l.lights.add({ kind: 'arcade' })]; const out = []; for (let i = 0; i < 9000; i++) { l.step(0.03); out.push(l.wind.k, ...q.map((u) => u.level)); } return out; };
  assert.deepStrictEqual(go({ hour: 19.5, seed: 9 }), go({ hour: 19.5, seed: 9 }));
  const still = go({ hour: 19.5, seed: 9, reduced: true }); assert(still.every((v, i) => i % 6 === 0 ? v === 0 : i % 6 === 2 || v === 1));
});
console.log(n + ' tests passed');
