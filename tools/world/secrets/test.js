/* node test.js : the secrets' plain logic (core.js), and what extract.js cut. No page; check.js opens everything in a browser. */
'use strict';
const fs = require('fs'), path = require('path'), assert = require('assert'), K = require('./core.js');
let n = 0; const ok = (what, f) => { try { f(); n++; } catch (e) { console.error('FAILED ' + what + '\n  ' + e.message); process.exitCode = 1; } };
const P = fs.readFileSync(path.join(__dirname, 'panels.js'), 'utf8');

// ---- who answers
ok('the site\'s order', () => {
  const q = (kind, o) => Object.assign({ kind, t: 10, off: 0, far: 10, max: 50 }, o);
  assert.equal(K.choose([q('pc'), q('fuses'), q('arcade'), q('plaque')], 99).kind, 'plaque');
  assert.equal(K.choose([q('mars'), q('star'), q('flyer')], 99).kind, 'flyer');
  assert.equal(K.choose([q('slab'), q('center-pc')], 99).kind, 'center-pc');
  assert.equal(K.choose([], 99), null);
});
ok('a wall hides, a pane does not', () => {
  const t = { kind: 'pc', t: 50, off: 0, far: 50, max: 60, through: 4 };
  assert.equal(K.choose([t], 30), null); assert.equal(K.choose([t], 47), t);
});
ok('too far is not for him', () => assert.equal(K.choose([{ kind: 'soda', t: 20, off: 0, far: 20, max: 15 }], 99), null));
ok('of two machines, the one under the pointer, else the nearer to it', () => {
  const a = { kind: 'arcade', t: 9, off: .2, far: 9, max: 20, on: false }, b = { kind: 'arcade', t: 10, off: .3, far: 10, max: 20, on: true }, c = { kind: 'arcade', t: 8, off: .1, far: 8, max: 20, on: false };
  assert.equal(K.choose([a, b, c], 99), b); assert.equal(K.choose([a, c], 99), c);
});
ok('a small thing far off is still wide enough for a pointer', () => {
  const b = [-.05, -.05, 40, .05, .05, 40.1], k = 800, d = (x) => { const m = Math.hypot(x, 1); return [x / m, 0, -1 / m]; };
  assert.ok(K.hit(b, [0, 0, 0], d(11 / k), 24, k)); assert.ok(!K.hit(b, [0, 0, 0], d(16 / k), 24, k)); assert.ok(K.hit(b, [0, 0, 0], d(16 / k), 44, k));
  assert.equal(K.hit(b, [0, 0, 0], d(0), 24, k).on, true); assert.equal(K.hit(b, [0, 0, 0], d(11 / k), 24, k).on, false);
  assert.equal(K.hit(b, [0, 0, 0], [0, 0, 1], 24, k), null);
});

// ---- the sky: sixteen stars, each alone under a pointer
const STARS = eval(P.match(/const STARS = (\[[\s\S]*?\]\]);/)[1]);
ok('sixteen stars, none under another', () => {
  assert.equal(STARS.length, 16); const d = STARS.map((s) => K.toward(s[0], s[1]));
  d.forEach((a, i) => d.forEach((b, j) => { if (i < j) assert.ok(K.angle(a, b) > 15 / K.F, i + ' ' + j); }));
  assert.ok(Math.abs(K.angle(K.toward(700, 615), [0, 0, -1])) < 1e-6);
});

// ---- the fuses and the cut
ok('the year on the switches', () => { assert.equal(K.year([...'11111010011'].map(Number)), 2003); assert.ok(P.includes('FZ_CODE = 2003')); assert.equal(K.year(new Array(11).fill(false)), 0); });
ok('the dark, then the wave from the arcade to the city', () => {
  const C = K.CUT, at = [[4.5, 6.4], [4.3, 9], [1.7, 9], [-5.3, 12], [4.6, 22], [-5, 22], [-7.3, 46.6]].map((q) => K.reach(q[0], q[1]));
  for (let i = 1; i < at.length; i++) assert.ok(at[i] >= at[i - 1], 'light ' + i); assert.ok(at[6] < C.FAR, 'the street before the city');
  for (let u = .13; u < C.W0; u += .01) assert.equal(K.power(u, C.W0, 1), 0);
  for (let s = 0; s < 4; s++) { assert.ok(K.power(C.END, C.FAR, s) < 1.01); assert.ok(K.power(C.W0 + .34, C.W0, s) > 1.2, 'the surge'); }
  assert.equal(K.city(1), 0); assert.ok(K.city(C.END) > .99);
});

// ---- the red night: the site's own ramps
ok('the red night has the site\'s numbers', () => {
  const R = fs.readFileSync(path.join(__dirname, 'red.js'), 'utf8'); let site; try { site = require('child_process').execFileSync('git', ['show', 'origin/main:assets/street.js'], { cwd: __dirname, maxBuffer: 1e8 }).toString(); } catch (e) { return; }   // (no origin/main here: nothing to compare with)
  const N = eval('({' + site.match(/const NRG = \{([\s\S]*?)\n  const /)[1].replace(/\};\s*(\/\/[^\n]*)?\s*(\/\/[^\n]*\s*)*$/, '') + '})'), f = (a) => a.map((v) => String(v).replace(/^0\./, '.').replace(/^(\d+)$/, '$1.')).map((v) => v === '0.' ? '0.' : v).join(', ');
  ['sky', 'fuji', 'tower'].forEach((k) => { N[k].ramp.forEach((c) => assert.ok(R.includes('vec3(' + f(c) + ')'), k + ' ' + c)); assert.ok(R.includes('vec4(' + f(N[k].at) + '), ' + f([N[k].keep]) + ')'), k + ' at'); });
  N.city.amb.forEach((c) => assert.ok(R.includes('vec3(' + f(c) + ')'), 'amb ' + c));
});

// ---- what was cut
ok('the cut pieces parse, and ask nothing of the 2D street', () => { new Function(P); assert.ok(!/['"`]assets\//.test(P)); });
ok('eleven secrets, the site\'s keys', () => {
  const S = eval('({' + P.match(/const SECRETS = \{([\s\S]*?)\};/)[1] + '})'); assert.equal(Object.keys(S).length, 11); Object.values(S).forEach((q) => assert.ok(q[0] && q[1]));
  ['mtsfj-secrets', 'mtsfj-secrets-at', 'mtsfj-tz-points', 'mtsfj-tz-perk', 'mtsfj-hour', 'mtsfj-eleven'].forEach((k) => assert.ok(P.includes("'" + k + "'"), k));
});
ok('the code', () => assert.equal(eval(P.match(/const KONAMI = (\[.*?\]);/)[1]).join(' '), eval(P.match(/const SECRET_KEYS = (\[.*?\]);/)[1]).join(' ')));
console.log(n + ' checks passed');
