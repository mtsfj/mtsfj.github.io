/* The living street's core: its clock, its lights, its wind, its rain's lulls, its stage director, a seeded random and a
   clean-up. Pure logic: no three.js, no page; the numbers are the 2D street's own (assets/street.js, test.js compares them).
   README.md says how to use it. In a page: LIVE.create({...}); in node: require('./core.js').create({...}). */
(function (root, make) {
  if (typeof module === 'object' && module.exports) module.exports = make(); else root.LIVE = make();
})(typeof self !== 'undefined' ? self : this, function () {
  'use strict';
  var clamp = function (v, a, b) { return v < a ? a : v > b ? b : v; };
  var smooth = function (a, b, x) { var u = clamp((x - a) / (b - a), 0, 1); return u * u * (3 - 2 * u); };
  var lerpTable = function (T, e) {
    for (var i = 1; i < T.length; i++) if (e <= T[i][0]) return T[i - 1][1] + (T[i][1] - T[i - 1][1]) * (e - T[i - 1][0]) / (T[i][0] - T[i - 1][0]);
    return T[T.length - 1][1];
  };

  // ---- the painting's pixels to metres (the page's axes: x right, y up, -z ahead; Z: metres ahead of the painting's eye)
  var F = 959.5, CX = 700, CY = 615, EYE = 1.41;
  function toMetres(px, py, Z) { return [(px - CX) * Z / F, EYE - (py - CY) * Z / F, -Z]; }

  // ---- a seeded random: random() 0..1, random.in(a, b), random.int(n), random.pick(list), random.fork(k): another one of its own
  function seeded(seed) {
    var s = seed >>> 0;
    function r() { s = (s + 0x6D2B79F5) >>> 0; var t = Math.imul(s ^ (s >>> 15), 1 | s); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }
    return dress(r, function (k) { return seeded((seed ^ Math.imul((k | 0) + 1, 0x9E3779B1)) >>> 0); });
  }
  function dress(r, fork) {
    r.in = function (a, b) { return a + r() * (b - a); };
    r.int = function (n) { return Math.floor(r() * n); };
    r.pick = function (l) { return l[Math.floor(r() * l.length)]; };
    r.fork = fork || function () { return r; };
    return r;
  }

  // ---- the clean-up: everything a script hangs somewhere goes through a bag; empty() undoes it all, last first
  function bag() {
    var L = [], b = {
      add: function (f) { L.push(f); return f; },
      on: function (o, type, f, opt) { o.addEventListener(type, f, opt); L.push(function () { o.removeEventListener(type, f, opt); }); return f; },
      timeout: function (f, ms) { var id = setTimeout(f, ms); L.push(function () { clearTimeout(id); }); return id; },
      empty: function () { while (L.length) { try { L.pop()(); } catch (e) { if (typeof console !== 'undefined') console.warn('live: clean-up', e); } } }
    };
    return b;
  }

  // ---- a light's small life, as on the site: a slow faint drift between 1 - a and 1; a stutter on the clock (true with
  // probability p in each slot of `step` seconds); a tube catching or going out, 60 ms a step
  function life(t, s, a) {
    var r1 = 0.23 + 0.41 * ((s * 0.618) % 1), r2 = 0.97 + 0.83 * ((s * 0.382) % 1);
    return 1 - a * (0.5 + 0.3 * Math.sin(t * r1 + s * 7.13) + 0.2 * Math.sin(t * r2 + s * 3.71));
  }
  function stutter(t, seed, step, p) { var x = Math.sin(seed * 12.9898 + Math.floor(t / step) * 78.233) * 43758.5453; return x - Math.floor(x) < p; }
  var CATCH = [0, 0.75, 0.1, 0.95, 0.35, 1], DIE = [0.6, 0.15, 0.4], LAN_ON = [0.3, 0.8, 0.5, 1], LAN_OFF = [0.6, 0.2, 0.45, 0];
  function tube(on, t, step, A, B) { var f = Math.floor(t / (step || 0.06)); A = A || CATCH; B = B || DIE; return on ? (f < A.length ? A[f] : 1) : (f < B.length ? B[f] : 0); }

  // ---- the hours each place keeps, past midnight as 24+ (the site's NHOURS); tvB: each night its own
  var HOURS = { center: [0, 24], dagashi: [8.5, 21.5], emblem: [0, 24], lantern9: [8.5, 24.5], ramen: [8.5, 26], exit: [0, 24], bshop: [8.5, 24],
    dojo: [8.5, 22], study: [7.5, 27], farSigns: [8.5, 25], oden: [8.5, 25], arcade: [8.5, 25], balcony: [8.5, 25], screen: [8.5, 25] };
  var WAKE = { balcony: 0.06, dagashi: 0.1, farSigns: 0.14, arcade: 0.18, bshop: 0.22, ramen: 0.26, lantern9: 0.3, oden: 0.34, dojo: 0.4 };
  var HOME = [[0, 1], [10, 1], [11, 0.9], [12, 0.75], [13, 0.52], [14, 0.32], [15, 0.2], [16, 0.13], [17, 0.15], [18, 0.3], [19, 0.55], [20.5, 1], [24, 1]];   // [hours since noon, the homes that may be lit]
  var CARS = [[0, 1], [10, 1], [12, 0.6], [14, 0.3], [16, 0.25], [18, 0.6], [20.5, 1], [24, 1]];
  var EASE = 0.1;                                                                  // (hours: a place opens and shuts over 6 minutes)

  // ---- the street's season: Paris's sun on the Paris date (the site's index.html). dawn: how much later than in April its dawn
  // comes; duskA, duskB: Paris's civil and nautical dusk. On another clock, or on an error, April
  function season(t) {
    var A = { dawn: 0, duskA: 20, duskB: 21 };
    try {
      var P = {}; new Intl.DateTimeFormat('en-GB', { timeZone: 'Europe/Paris', year: 'numeric', month: 'numeric', day: 'numeric', hour: 'numeric', minute: 'numeric', hourCycle: 'h23' }).formatToParts(t).forEach(function (x) { P[x.type] = +x.value; });
      var off = ((P.hour * 60 + P.minute - t.getUTCHours() * 60 - t.getUTCMinutes()) % 1440 + 2160) % 1440 - 720;
      if (off !== -t.getTimezoneOffset()) return A;
      var C = Math.cos, S = Math.sin, r = Math.PI / 180, la = 48.857 * r, g = 2 * Math.PI / 365 * ((Date.UTC(P.year, P.month - 1, P.day) - Date.UTC(P.year, 0, 1)) / 864e5);
      var eq = 229.18 * (0.000075 + 0.001868 * C(g) - 0.032077 * S(g) - 0.014615 * C(2 * g) - 0.040849 * S(2 * g));
      var de = 0.006918 - 0.399912 * C(g) + 0.070257 * S(g) - 0.006758 * C(2 * g) + 0.000907 * S(2 * g) - 0.002697 * C(3 * g) + 0.00148 * S(3 * g);
      var at = function (z, s) { return (720 - 4 * (2.352 + s * Math.acos(C(z * r) / (C(la) * C(de)) - Math.tan(la) * Math.tan(de)) / r) - eq + off) / 60; };
      var a = Math.min(20, at(96, -1)), o = { dawn: clamp(at(96, 1) - 6.95, 0, 1.5), duskA: a, duskB: Math.min(21, Math.max(a + 0.5, at(102, -1))) };
      return isFinite(o.dawn + o.duskA + o.duskB) ? o : A;
    } catch (e) { return A; }
  }

  // ==== the clock ====
  // clock.h: the visitor's hour (0-24), clock.sky: what it asks of the sky, clock.night: of the street's life
  function makeClock(o, rnd) {
    var S = o.season || season(new Date()), warp = S.dawn > 0 || S.duskA < 20 || S.duskB < 21;
    var H = Object.assign({}, HOURS, { tvB: [19.75 + rnd() * 0.75, 24.75 + rnd()] });
    var C = {
      h: 19.5, base: 19.5, fixed: o.hour === undefined || o.hour === null ? null : (o.hour % 24 + 24) % 24, season: S, hours: H,
      over: null, push: 0, pushFrom: 0, pushTo: 0, wake: 0, dawnT: -1, next: 0,
      red: 0, rFrom: 0, rTo: 0, rT: 0, rDur: 0,                                     // (the red night's share, 0..1: clock.redden())
      night: { home: 1, busy: 0, farX: 0, cars: 1, signs: 1, rain: 1 },
      // nt: the night's depth on what is far, dw: the blue hour's, dp: the dawn's progress (0, 1 the sun on Fuji, 2 the morning), star, mars:
      // their light, day: the daylight in the air, air: the far haze's share, dayL: the lights on the ground against the daylight,
      // far: the far windows' against it, mx, my, up, mu: the moon's way down in painting px, its light, how far down (1: set)
      sky: { h: 19.5, n: 0, b: 0, nt: 0, dw: 0, dp: 0, star: 1, mars: 1, day: 1, air: 1, dayL: 1, far: 1, mx: 0, my: 0, mu: 0, up: 1, sunY: 252, sunSoft: 7, sunK: 0, sunOn: 0 }
    };
    var now = o.now || function () { var d = new Date(); return d.getHours() + d.getMinutes() / 60 + d.getSeconds() / 3600; };
    var openAt = function (k) { return H[k][0] + (C.wake > 0 ? WAKE[k] || 0 : 0); };
    var ramp = function (h, a, b) { return Math.min(smooth(a, a + EASE, h), 1 - smooth(b - EASE, b, h)); };
    function skyHour(h) {                                                          // (the sky's hour: the visitor's, moved by the season)
      if (!warp || C.push || C.dawnT >= 0) return h;
      var D = S.dawn, a = S.duskA, b = S.duskB, d = h - D * smooth(2, 4.5, h) * (1 - smooth(10, 11, h));
      var s = h < 11 ? Math.min(h + 21 - b, Math.max(2, d)) : h < a ? h + (20 - a) * smooth(11, 13, h) : h < b ? 20 + (h - a) / (b - a) : Math.min(h + 21 - b, 26);
      var k = 1 - smooth(0.75, 1, C.red), x = k >= 1 ? s : d + (s - d) * k;
      return x >= 24 ? x - 24 : x;
    }
    C.skyHour = skyHour;
    C.openNow = function (k) {                                                     // true in the place's hours
      if (!H[k]) return true;
      var h = C.h + C.wake, a = openAt(k), b = H[k][1]; return (h >= a && h < b) || (h + 24 >= a && h + 24 < b);
    };
    C.centerNight = function () { var h = C.h + C.wake; return Math.max(ramp(h, 1, 6), ramp(h + 24, 1, 6)); };
    C.open = function (k) {                                                        // 0 shut .. 1 open, eased over 6 minutes (the site's openK)
      if (k === 'center') return 1;
      if (k === 'centerNight') return C.centerNight();
      if (k === 'emblem') return 1 - 0.6 * C.centerNight();
      if (!H[k]) return 1;
      var h = C.h + C.wake, a = openAt(k); return Math.max(ramp(h, a, H[k][1]), ramp(h + 24, a, H[k][1]));
    };
    C.within = function (a, b) { var h = C.h + C.wake; return (h >= a && h < b) || (h + 24 >= a && h + 24 < b); };
    C.set = function (h, seconds, p) {                                             // force the hour over `seconds`; null: back to the visitor's clock
      var dur = o.reduced ? 0 : Math.max(0, +seconds || 0), to = null;
      if (h !== null && h !== undefined) { var d = ((+h - C.h) % 24 + 24) % 24; if (d > (p && p.near ? 12 : 23)) d -= 24; to = C.h + d; }
      C.over = { from: C.h, to: to, t: 0, dur: dur };
      C.pushFrom = C.push; C.pushTo = to !== null && p && p.push ? clamp(+p.push, 0, 1) : 0;
      C.step(0);
    };
    C.redden = function (on, seconds) {                                            // the red night comes, or goes
      C.rFrom = C.red; C.rTo = on ? 1 : 0; C.rT = 0; C.rDur = o.reduced ? 0 : seconds === undefined ? 2.5 : Math.max(0, +seconds); C.step(0);
    };
    function nightLife(h) {
      var N = C.night, e = (h + 12) % 24, push = Math.min(1, C.push);
      N.home = lerpTable(HOME, e) * (1 - 0.85 * push);
      N.busy = smooth(8, 10, e) * (1 - smooth(10.5, 12, e));
      N.farX = 0.18 * N.busy;
      N.cars = lerpTable(CARS, e) * (1 - 0.6 * push);
      var a = openAt('farSigns'), b = H.farSigns[1]; N.signs = (h >= a && h < b) || (h + 24 >= a && h + 24 < b) ? 1 : 0.35;
      N.rain = 1 - 0.6 * push;
    }
    function skyNow(dt) {
      var K = C.sky, h = K.h = skyHour(C.h), hm = C.h, e = (h + 12) % 24;
      if (C.dawnT >= 0) C.dawnT += dt;
      K.n = smooth(9, 14, e) * (1 - smooth(16.5, 18.5, e));                        // deepening 21 h -> 2 h, lifting 4:30 -> 6:30
      K.b = smooth(16.5, 18.5, e) * (1 - smooth(19.5, 20.5, e)) * (1 + 0.6 * C.push);   // the blue hour, to 7:30
      K.nt = smooth(0, 0.42, K.n); K.dw = Math.min(1, K.b);
      var dp = h > 4 && h < 9 ? smooth(5.5, 6.7, h) + smooth(6.9, 7.5, h) : 0;
      if (C.dawnT >= 0) dp = Math.max(dp, Math.min(1, C.push) + (o.reduced ? (C.dawnT >= 9 ? 1 : 0) : smooth(9, 16, C.dawnT)));
      K.dp = dp; K.star = 1 - 0.45 * K.dw; K.mars = 1 - 0.3 * K.dw;
      var m = clamp(dp - 1, 0, 1), d1 = Math.min(1, dp);
      K.sunY = 252 + 160 * d1 + 260 * Math.max(0, dp - 1); K.sunSoft = 7 + 7 * d1; K.sunK = Math.max(0, dp - 1); K.sunOn = smooth(0.02, 0.3, dp);
      K.far = 1 - K.dw * m; K.dayL = 1 - 0.55 * K.dw * m; K.air = 1 - 0.5 * K.dw * m;
      var mu, up;
      if (hm >= 19.5) { mu = Math.min(1, (hm - 19.5) / 2.75); up = 1 - smooth(0.9, 1, mu); } else if (hm < 7.5) { mu = 1; up = 0; } else { mu = 0; up = smooth(7.5, 8.5, hm); }
      var back = C.dawnT >= 0 ? 1 : smooth(0, 0.6, C.red);
      K.day = Math.max(m, h >= 9 && h < 12 ? 1 : h >= 12 ? 1 - smooth(20, 21, h) : 0) * (1 - smooth(0, 0.6, C.red));
      mu *= 1 - back; up += (1 - up) * back;
      K.mu = mu; K.mx = Math.round(0.574 * 360 * mu); K.my = Math.round(0.819 * 360 * mu); K.up = up;
    }
    C.step = function (dt) {
      if ((C.next -= dt) <= 0) { C.base = C.fixed !== null ? C.fixed : now(); C.next = 5; }
      var h = C.base, O = C.over;
      if (O) {
        O.t = Math.min(O.dur, O.t + dt); var u = O.dur > 0 ? O.t / O.dur : 1, k = u * u * (3 - 2 * u);
        C.push = C.pushFrom + (C.pushTo - C.pushFrom) * k;
        if (O.to === null) { var d = ((C.base - O.from) % 24 + 24) % 24; if (d > 12) d -= 24; h = O.from + d * k; if (u >= 1) C.over = null; } else h = O.from + (O.to - O.from) * k;
      }
      C.h = (h % 24 + 24) % 24;
      C.rT = Math.min(C.rDur, C.rT + dt); var ru = C.rDur > 0 ? C.rT / C.rDur : 1; C.red = C.rFrom + (C.rTo - C.rFrom) * ru * ru * (3 - 2 * ru);
      nightLife(C.h + C.wake);
      skyNow(dt);
    };
    C.step(0);
    return C;
  }

  // ==== the wind ====
  // wind.k: 0 calm .. 1 a gust .. 1.35 a squall (a touch under 0 as it pulls back). The site's three kinds. In metres, as the
  // 2D rain shows it at the lamp's distance (9 m): wind.x m/s (toward -x, the picture's left), wind.fall m/s, the rain's own.
  var KINDS = { shiver: [0.22, 0.36, 1.2, 1.8, 8, 20], gust: [0.6, 1.0, 2.0, 5.0, 12, 30], squall: [1.25, 1.35, 4.0, 5.0, 40, 60] };   // peak, seconds, the pause after
  var PXM = 9 / F, PAST = 256;                                                     // (metres a px at 9 m; the past kept, 60 a second)
  function makeWind(o, rnd) {
    var past = new Float32Array(PAST), at = 0, acc = 0;
    var g = { k: 0, x: 0, fall: 0, on: false, kind: null, phase: null, t: 0, n: 0, peak: 0, dur: 0, hold: 0, seed: 0, next: 5 + rnd() * 30, squall: 240 + rnd() * 180, still: !!o.reduced };
    function metres() { g.x = -(40 + 260 * g.k) * PXM; g.fall = (520 + 260 * g.k) * PXM; }
    g.blow = function (kind) {                                                     // a gust now: 'shiver' | 'gust' | 'squall' or {peak, dur}
      var name = typeof kind === 'string' && KINDS[kind] ? kind : 'gust', K = KINDS[name], p = kind && typeof kind === 'object' ? kind : {};
      g.on = true; g.kind = name; g.t = 0; g.n++; g.seed = rnd() * 6.28; g.phase = 'pull';
      g.peak = p.peak !== undefined ? +p.peak : rnd.in(K[0], K[1]); g.dur = Math.max(1.2, p.dur !== undefined ? +p.dur : rnd.in(K[2], K[3]));
      g.hold = Math.max(0, g.dur - 1.85);
      g.next = g.dur + rnd.in(K[4], K[5]);
      if (name === 'squall') g.squall = 240 + rnd() * 180;
    };
    function shape() {                                                             // a pull back (0.25 s), the push (0.5), a hold that wavers, the release (1.1)
      var u = g.t; if (u < 0.25) { g.phase = 'pull'; return -0.06 * g.peak * Math.sin(Math.PI * u / 0.25); }
      var v = u - 0.25, env = v < 0.5 ? smooth(0, 1, v / 0.5) : v < 0.5 + g.hold ? 1 : 1 - smooth(0, 1, (v - 0.5 - g.hold) / 1.1);
      g.phase = v < 0.5 ? 'push' : v < 0.5 + g.hold ? 'hold' : 'release';
      return g.peak * env * (1 + 0.16 * Math.sin(9.1 * v + g.seed) * Math.sin(3.3 * v + 1) + 0.09 * Math.sin(14.7 * v + 2 * g.seed));
    }
    g.step = function (dt) {
      if (g.still) { metres(); return; }
      g.next -= dt; g.squall -= dt;
      if (!g.on && g.next < 0) g.blow(g.squall < 0 ? 'squall' : rnd() < 0.35 ? 'shiver' : 'gust');
      var f = 0;
      if (g.on) { g.t += dt; f = shape(); if (g.t >= g.dur) { g.on = false; g.kind = g.phase = null; f = 0; } }
      g.k += (f - g.k) * Math.min(1, dt * 8);
      if (!g.on && Math.abs(g.k) < 0.002) g.k = 0;
      for (acc += dt * 60; acc >= 1; acc--) { at = (at + 1) % PAST; past[at] = g.k; }
      metres();
    };
    g.late = function (s) { return past[(at - Math.min(PAST - 1, Math.round(s * 60)) + PAST) % PAST]; };   // the wind s seconds ago (4 at most): who answers later
    metres();
    return g;
  }

  // a thing that hangs or sways on its own spring (the site's lanterns and cloths): w its pace (rad/s), z its damping; push(k) gives
  // its lean; spring.step(dt) -> a. No allocation after it is made
  function spring(w, z, late, push) {
    var s = { a: 0, v: 0, step: function (dt, wind) {
      var to = push(late ? wind.late(late) : wind.k, wind), n = Math.max(1, Math.ceil(dt / 0.008)), h = dt / n;
      for (var i = 0; i < n; i++) { s.v += (-w * w * (s.a - to) - 2 * z * w * s.v) * h; s.a += s.v * h; }
      return s.a;
    } };
    return s;
  }

  // ==== the rain's amount: 1 raining, 0 a lull (every 8-12 min, 30-45 s, 10 s to go, 5 to come back); drip: the eaves', later
  function makeRain(o, rnd, C) {
    var L = { k: 1, drip: 1, t: -1, next: 240 + rnd() * 240, dur: 0, phase: null, held: false, thin: 1 };   // (held: no lull now, a scene is on; thin: the finale's dawn)
    L.lull = function (s) { L.t = 0; L.dur = s || 30 + rnd() * 15; L.phase = 'fading'; };
    L.step = function (dt) {
      if (L.t < 0) { if (!L.held && !C.over) L.next -= dt; if (L.next < 0) L.lull(); }
      else {
        var t = (L.t += dt), T = L.dur;
        L.phase = t < 10 ? 'fading' : t < 10 + T ? 'calm' : 'return';
        L.k = t < 10 ? 1 - t / 10 : t < 10 + T ? 0 : Math.min(1, (t - 10 - T) / 5);
        if (t >= 15 + T) { L.t = -1; L.k = 1; L.phase = null; L.next = 480 + rnd() * 240; }
      }
      L.drip += (L.k - L.drip) * Math.min(1, dt / (L.k < L.drip ? 9 : 2.5));
    };
    Object.defineProperty(L, 'amount', { get: function () { return L.k * L.thin; } });
    return L;
  }

  // ==== the lights ====
  // lights.add({name, kind, zone, hours, x, at}) -> the light. Each frame its kind writes light.own (0..1: its hours and its flicker);
  // what the page shows is light.level = own x power. power (1: the mains), red (0..1) are written by others: the power cut, the red night.
  var TONE = [[1, 1, 1], [0.82, 0.92, 1], [1.22, 1.04, 0.8]];                      // (a television's shots: cool white, bluer, warmer)
  function makeLights(o, rnd, C) {
    var still = !!o.reduced, A = { list: [], t: 0, settled: false, flicker: !still };
    var byName = {};
    var SLEEPS = { home: 1, tv: 1, room: 1, center: 1 };
    function may(u) {                                                              // may it be on now: a place's hours, a home's bedtime (its rank)
      if (u.hours) return C.openNow(u.hours);
      if (!SLEEPS[u.kind]) return true;
      if (u.rank === undefined) u.rank = rnd();
      return u.rank < C.night.home;
    }
    var bed = function () { return C.over ? 0.3 + rnd() * 3 : 2 + rnd() * 40; };
    function gate(u, dt) {                                                         // its hours: a tube catching as it opens, sputtering as it shuts
      var open = may(u);
      if (u.gOpen === undefined || u.fresh) { u.gOpen = open; u.gT = 99; }
      if (open !== u.gOpen) { u.gOpen = open; u.gT = 0; }
      u.gT += dt;
      if (still) return open ? 1 : 0;
      if (u.kind === 'lantern') return open ? Math.min(1, u.gT / 0.5) : Math.max(0, 1 - u.gT / 0.5);
      return tube(open, u.gT);
    }
    var K = {
      steady: function (u) { u.own = u.hours ? C.open(u.hours) : 1; },             // on through its hours, eased at both ends
      neon: function (u, dt, t) {                                                  // a stutter every 40-120 s
        var lv = u.hours === 'emblem' ? C.open('emblem') : 1;
        u.next -= dt;
        if (u.next < 0 && u.burst <= 0) { u.burst = 0.25 + rnd() * 0.5; u.next = 40 + rnd() * 80; }
        if (u.burst > 0) { u.burst -= dt; u.own = (!still && stutter(t, u.seed, 0.07, 0.45) ? 0.15 : 1) * lv; } else u.own = (still ? 1 : life(t, u.seed, 0.04)) * lv;
        u.own *= gate(u, dt);
      },
      lamp: function (u, dt, t) { u.own = still ? 1 : life(t, u.seed, 0.04); },
      shop: function (u, dt, t) {                                                  // steady, its tubes wavering a moment now and then
        u.next -= dt; if (u.next < 0) { u.burst = 0.18 + rnd() * 0.22; u.next = 25 + rnd() * 50; }
        if (u.burst > 0) { u.burst -= dt; u.own = !still && stutter(t, u.seed, 0.11, 0.5) ? 0.9 : 1; } else u.own = 1;
        u.own *= gate(u, dt);
      },
      tube: function (u, dt) { u.own = gate(u, dt); },
      sign: function (u, dt, t) { u.own = (still ? 1 : life(t, u.seed, 0.05)) * gate(u, dt); },
      vend: function (u, dt, t) {                                                  // the drinks machines; fail: the middle one's display out (0..1)
        u.own = still ? 1 : life(t, u.seed, 0.05); u.next -= dt;
        if (u.next < 0) { u.burst = 0.35 + rnd() * 0.55; u.next = 50 + rnd() * 100; }
        if (u.burst > 0) { u.burst -= dt; u.fail = !still && stutter(t, u.seed, 0.09, 0.55) ? 0.85 : 0; } else u.fail = 0;
      },
      home: function (u, dt) {                                                     // on a long while, off a while, its own bedtime
        u.next -= dt;
        if (u.next < 0) { u.on = !u.on && may(u); u.next = u.on ? (u.onT[0] + rnd() * u.onT[1]) * (1 + 0.8 * C.night.busy) : (u.offT[0] + rnd() * u.offT[1]) * (1 - 0.6 * C.night.busy); }
        else if (u.on && !may(u) && u.next > 3) u.next = bed();
        u.own += ((u.on ? 1 : 0) - u.own) * (still ? 1 : Math.min(1, dt * 3));
        if (u.late) {                                                              // late in the evening its small lamp alone (small: 0 | 1)
          var h = C.h + C.wake, hh = h < 12 ? h + 24 : h, f = hh >= u.late && hh < 30 ? 1 : 0;
          if (f !== u.small && !(u.small >= 0 && f === 0 && u.own > 0.02)) u.small = f;
        }
      },
      lantern: function (u, dt, t) { u.own = (still ? 1 : 0.955 + 0.045 * Math.sin(t * u.w + u.seed) * (0.7 + 0.3 * Math.sin(t * 0.37 + u.seed * 2))) * gate(u, dt); },
      tv: function (u, dt, t) {                                                    // a television's light: it jumps from shot to shot (color: its tone)
        var c = u.color;
        if (still) { u.on = may(u); u.own = u.on ? 0.8 : 0; c[0] = c[1] = c[2] = 1; return; }
        u.next -= dt;
        if (u.next < 0) {
          if (!u.on) { if (may(u)) { u.on = true; u.next = 0.4; } else u.next = 10 + rnd() * 30; }
          else if (!may(u) || rnd() < 0.006) { u.on = false; u.next = 20 + rnd() * 40; }
          else { var r = rnd(); u.lvl = rnd() < 0.22 ? 0.32 + rnd() * 0.16 : 0.62 + rnd() * 0.38; u.tone = r < 0.3 ? 1 : r < 0.85 ? 0 : 2; u.next = 0.6 + rnd() * 3.4; }
        }
        var to = u.on ? (u.lvl || 0.8) * (0.965 + 0.035 * Math.sin(t * 29 + u.seed) * Math.sin(t * 7.3)) : 0, kc = Math.min(1, dt * 10), T = TONE[u.tone || 0];
        u.own += (to - u.own) * Math.min(1, dt * 14);
        for (var i = 0; i < 3; i++) c[i] += (T[i] - c[i]) * kc;
      },
      center: function (u, dt, t) {                                                // the Center's shop: never shut, dimmed from 1 h to 6 h
        u.next -= dt;
        if (u.next < 0) { var was = u.on; u.on = may(u); u.next = u.on ? 30 + rnd() * 30 : 6 + rnd() * 8; if (u.on && !was) u.stut = 0.3 + rnd() * 0.15; }
        else if (u.on && !may(u) && u.next > 2) u.next = 0;
        if (u.stut > 0 && !still) { u.stut -= dt; u.own = stutter(t, u.seed, 0.06, 0.5) ? 0.25 : 1; }
        else u.own += ((u.on ? 1 - 0.65 * C.centerNight() : 0) - u.own) * (still ? 1 : Math.min(1, dt * (u.on ? 6 : 16)));
      },
      box: function (u, dt) {                                                      // the oden's light box: a few dips of one tube, every 45-120 s; its signs shut first
        u.next -= dt; var k = 1;
        if (u.next < 0 && u.ev <= 0) { u.ev = 0.35 + rnd() * 0.9; u.next = 45 + rnd() * 75; u.dip = 0; }
        if (u.ev > 0) { u.ev -= dt; u.dip -= dt; if (u.dip <= 0) { u.dip = 0.05 + rnd() * 0.13; u.cur = u.cur < 1 || rnd() < 0.35 ? 1 : 0.45 + rnd() * 0.25; } if (u.ev > 0) k = u.cur; else u.cur = 1; }
        u.own = (still ? 1 : k) * clamp(2 * C.open(u.hours) - 1, 0, 1);
      },
      first: function (u) { u.own = clamp(2 * C.open(u.hours) - 1, 0, 1); },       // (a shop's sign, dark in the first half of its closing)
      arcade: function (u, dt, t) {                                                // the arcade's pink light: a stutter every 25-70 s
        u.next -= dt; if (u.next < 0 && u.burst <= 0) { u.burst = 0.25 + rnd() * 0.4; u.next = 25 + rnd() * 45; }
        var k; if (u.burst > 0) { u.burst -= dt; k = !still && stutter(t, 8.8, 0.045, 0.5) ? 0.3 : 1; } else k = still ? 1 : life(t, 8.8, 0.035);
        u.flick = k; u.own = (0.82 * k + 0.18) * (0.25 + 0.75 * C.open('arcade'));
      },
      // Ichiraku, as it shuts: its neon first, its lanterns one by one, its kitchen last; the morning the other way (at: its share of the ease)
      ramenNeon: function (u, dt, t) { part(u, dt); u.own = (still ? (u.on ? 1 : 0) : tube(u.on, u.gT)) * (still ? 1 : life(t, 11.3, 0.035)); },
      ramenLantern: function (u, dt, t) { part(u, dt); u.own = still ? (u.on ? 1 : 0) : tube(u.on, u.gT, 0.07, LAN_ON, LAN_OFF); u.glow = u.own * (still ? 1 : life(t, u.seed, 0.06)); },
      ramenKitchen: function (u, dt) { part(u, dt); u.own = clamp(u.own + (u.on ? (still ? 1 : dt / 0.8) : (still ? -1 : -dt / 0.5)), 0, 1); },
      // the balcony's four panes, one after another (pane[0..3]); lit 4-12 min, dark 1-4
      panes: function (u, dt) {
        u.t += dt; var P = u.pane, i, k;
        if (u.state === 'off') { if (u.t > u.next && C.open(u.hours) > 0.5) { u.state = 'on'; u.t = 0; u.next = 240 + rnd() * 480; } }
        else if (u.state === 'on') {
          for (i = 0; i < 4; i++) { k = u.t - i * 0.45; if (k < 0) { P[i] = 0; continue; } var f = Math.floor(k / 0.06); P[i] = still ? 1 : f < CATCH.length ? CATCH[f] : 0.95 + 0.05 * Math.sin(u.t * 1.3 + i); }
          if ((u.t > u.next && !u.busy) || C.open(u.hours) < 0.5) { u.state = 'going'; u.t = 0; }
        } else {
          for (i = 0; i < 4; i++) { k = u.t - i * 0.3; if (k >= 0) P[i] = Math.max(0, 1 - k / 0.25); }
          if (u.t > 1.5) { u.state = 'off'; u.t = 0; u.next = 60 + rnd() * 180; P[0] = P[1] = P[2] = P[3] = 0; }
        }
        u.own = (P[0] + P[1] + P[2] + P[3]) / 4;
      },
      // the two windows on the end wall: a room (some evenings a television's light), a bath; span: the hours they may be lit;
      // dusk: not before the painted dusk is over (the built street has them dark in it)
      room: function (u, dt, t) {
        var ok = C.within(u.span[0], u.span[1]) && may(u) && !(u.dusk && C.sky.day >= 1), c = u.color, T = WHITE, to;
        u.next -= dt;
        if (u.next < 0) { if (u.on) { u.on = false; u.next = rnd.in(u.offT[0], u.offT[1]); } else if (ok) { u.on = true; u.next = rnd.in(u.onT[0], u.onT[1]); u.tv = !!u.telly && rnd() < 0.3; } else u.next = 20 + rnd() * 60; }
        else if (u.on && !ok && u.next > 3) u.next = bed();
        to = u.on ? 1 : 0;
        if (u.on && u.tv) { u.shot -= dt; if (u.shot < 0) { u.lvl = 0.45 + rnd() * 0.4; u.cool = rnd() < 0.7; u.shot = 0.6 + rnd() * 3.4; } to = still ? 0.6 : u.lvl * (0.965 + 0.035 * Math.sin(t * 29 + u.seed) * Math.sin(t * 7.3)); T = u.cool ? COOL : PALE; }
        u.own += (to - u.own) * (still ? 1 : Math.min(1, dt * (u.tv && u.on ? 14 : 3)));
        var kc = Math.min(1, dt * 10); for (var i = 0; i < 3; i++) c[i] += (T[i] - c[i]) * kc;
      },
      // the roof's lantern and bulbs: two evenings in three, from about 19 h to 23-24 h
      roof: function (u, dt, t) {
        if (C.within(10, 16)) u.drawn = false; else if (!u.drawn) { u.drawn = true; u.warm = rnd() < 0.65; u.a = 18.8 + rnd() * 0.9; u.b = 22.8 + rnd() * 1.4; }
        var want = u.warm && C.within(u.a, u.b) && !(u.dusk && C.sky.day >= 1);
        if (want && !u.on) { u.on = true; u.stut = still ? 0 : 0.35 + rnd() * 0.2; } else if (!want && u.on) { u.on = false; u.stut = 0; }
        var k = u.on ? (still ? 1 : life(t, u.seed, 0.06)) : 0; if (u.stut > 0) { u.stut -= dt; k = stutter(t, u.seed, 0.06, 0.55) ? 0.2 : 1; }
        u.own += (k - u.own) * (still ? 1 : Math.min(1, dt * (u.stut > 0 ? 30 : 4)));
      },
      follow: function (u) { u.own = u.of.kind === 'panes' ? u.of.pane[0] : u.of.own; },   // (another light's own level)
      manual: function () { }                                                      // (a script writes light.own)
    };
    var WHITE = [1, 1, 1], COOL = [0.5, 0.68, 1], PALE = [0.8, 0.85, 1];
    function part(u, dt) { var w = C.open('ramen') > u.share; if (u.on === undefined) { u.on = w; u.gT = 99; } if (w !== u.on) { u.on = w; u.gT = 0; } u.gT += dt; }

    // a light: its own fields by kind; what the caller gives wins (seed, next, on, rank...)
    A.add = function (d) {
      var u = { name: '', kind: 'steady', zone: null, hours: null, x: 0, at: null, own: 1, power: 1, red: 0, level: 1, color: null, seed: rnd() * 100, next: 3 + rnd() * 8, burst: 0 }, k = d.kind;
      if (k === 'shop' || k === 'vend') u.next = 20 + rnd() * 50;
      if (k === 'home') { u.onT = [120, 180]; u.offT = [60, 120]; u.on = d.on !== undefined ? d.on : C.sky.day >= 1 || rnd() < 0.75; u.small = -1; u.next = ((u.on ? (d.onT || u.onT) : (d.offT || u.offT))[0]) * rnd(); u.own = u.on ? 1 : 0; u.next = Math.max(u.on ? 10 : 0, u.next); }   // (by day and at dusk all lit as the page opens, as on the site's poster, 10 s at least)
      if (k === 'lantern') u.w = 1 + rnd() * 0.6;
      if (k === 'tv' || k === 'room') u.color = [1, 1, 1];
      if (k === 'tv') { u.on = true; u.own = 0; }
      if (k === 'vend') u.fail = 0;
      if (k === 'center') { u.on = true; u.stut = 0; u.next = 30 + rnd() * 60; }
      if (k === 'box') { u.next = 45 + rnd() * 75; u.ev = u.dip = 0; u.cur = 1; }
      if (k === 'arcade') { u.next = 20 + rnd() * 40; u.flick = 1; }
      if (k === 'ramenKitchen') u.own = C.open('ramen') > d.share ? 1 : 0;
      if (k === 'panes') { u.pane = [1, 1, 1, 1]; u.state = 'on'; u.t = 10; u.next = 120 + rnd() * 480; u.busy = false; }
      if (k === 'room') { u.on = false; u.own = 0; u.tv = false; u.shot = 0; u.lvl = 1; u.cool = false; u.span = [17.5, 26]; u.onT = [240, 660]; u.offT = [120, 240]; u.next = (d.offT ? d.offT[0] : 60) * rnd(); }
      if (k === 'roof') { u.drawn = u.warm = u.on = false; u.own = 0; u.a = 19; u.b = 23.5; u.stut = 0; }
      Object.assign(u, d);
      if (!K[u.kind]) throw new Error('live: no kind of light named ' + u.kind);
      u.fresh = true; A.list.push(u); byName[u.name] = u;
      return u;
    };
    A.kind = function (name, f) { K[name] = f; };                                  // a kind of one's own: f(light, dt, t) writes light.own
    A.get = function (n) { return byName[n] || null; };
    A.remove = function (u) { var i = A.list.indexOf(u); if (i >= 0) A.list.splice(i, 1); if (byName[u.name] === u) delete byName[u.name]; };
    A.burst = function (s) { for (var i = 0; i < A.list.length; i++) { var u = A.list[i]; if (u.kind === 'neon') u.burst = s; else if (u.kind === 'box') { u.ev = s; u.dip = 0; } } };   // (every neon stutters: a firework's bang)
    A.may = may;
    A.step = function (dt) {
      var L = A.list, i, u;
      A.t += dt; A.snap = !A.settled;
      for (i = 0; i < L.length; i++) { u = L[i]; if (A.snap) u.fresh = true; if (!u.fresh) continue; if ((u.kind === 'home' || u.kind === 'tv') && !may(u)) { u.on = false; u.own = 0; u.next = 20 + rnd() * 40; } if (u.kind === 'panes' && C.open(u.hours) <= 0.5) { u.state = 'off'; u.t = 0; u.pane[0] = u.pane[1] = u.pane[2] = u.pane[3] = 0; } }   // (a light just added, or all as the page opens: as the hour has it, at once)
      for (i = 0; i < L.length; i++) { u = L[i]; A.snap = u.fresh; K[u.kind](u, dt, A.t); u.fresh = false; u.level = u.own * u.power; }
      A.settled = true;
    };
    A.life = life; A.stutter = stutter; A.tube = tube;
    return A;
  }

  // ==== the stage director ====
  // The events ask it before they start, so that two never run at once on a lane, none starts within 8 s of another, none comes where
  // another is. Lanes: 'street', 'sky'. Places are rectangles [x0, y0, x1, y1]: on the ground in metres (x, metres ahead), in the sky (sky:
  // true) in the painting's px; the two never meet. ask, spot, place, free, onYield, done, due, hold, release: as on the site
  function makeStage(time) {
    var S = {
      GAP: 8, MAX: 25, PULLMAX: 240, on: { street: null, sky: null }, holds: new Map(), last: 0, lastS: 0, end: 0, q: {}, pulled: null, lastPulled: null, res: {}, yields: {},
      stats: { yes: 0, hold: 0, busy: 0, gap: 0, pull: 0, place: 0, yield: 0 }
    };
    var hit = function (A, B) { return B.some(function (b) { return A.some(function (a) { return a[0] < b[2] && b[0] < a[2] && a[1] < b[3] && b[1] < a[3]; }); }); };
    function tick() { var t = time(), c = S.on.street; if (c && t >= c.until) { S.on.street = null; S.end = c.until; } c = S.on.sky; if (c && t >= c.until) S.on.sky = null; }
    function cast(name) { var y = false; S.holds.forEach(function (c) { if (c === '*' || (c && c.indexOf(name) >= 0)) y = true; }); return y; }
    function meet(A, sky, dur, name, call, own) {                                  // the live places in the way (each grown by its sweep meanwhile)
      var t = time(), L = [];
      for (var k in S.res) {
        var r = S.res[k]; if (t >= r.until) { delete S.res[k]; continue; }
        if (k === name || k === own || r.sky !== !!sky || (r.soft && !call)) continue;
        var d = Math.min(dur, r.until - t), B = r.sweep ? r.area.map(function (a) { return [a[0] - r.sweep[0] * d, a[1] - r.sweep[2] * d, a[2] + r.sweep[1] * d, a[3] + r.sweep[3] * d]; }) : r.area;
        if (hit(A, B)) L.push(k);
      }
      return L;
    }
    function giveWay(k, by) { var r = S.res[k]; if (r && !r.asked && S.yields[k]) { r.asked = by; S.stats.yield++; try { S.yields[k](by); } catch (e) { } } }
    function clear(name, o, dur, call) {
      var L = meet(o.area, o.sky, dur, name, call, o.own);
      if (L.length && call) { L.forEach(function (k) { if (call > 1 || S.res[k].soft) giveWay(k, name); }); L = meet(o.area, o.sky, dur, name, call, o.own); }
      if (L.length) { S.stats.place++; return false; }
      return true;
    }
    function put(name, o, dur) { S.res[name] = { area: o.area.map(function (a) { return a.slice(); }), sky: !!o.sky, sweep: o.sweep || null, until: time() + dur, soft: !!o.soft }; }
    var rank = function (o) { return (o.prio || 1) >= 2 ? 2 : o.bump ? 1 : 0; };
    S.ask = function (name, seconds, o) {                                          // may it start now? true: its lane is its own for `seconds` at most
      tick(); o = o || {};
      var t = time(), lane = o.lane === 'sky' ? 'sky' : 'street', prio = o.prio || 1, cur = S.on[lane], dur = seconds > 0 ? seconds : 30;
      if (cur && cur.name === name) {
        if (o.area) { if (!clear(name, o, dur, rank(o))) return false; put(name, o, dur); }
        cur.until = Math.max(cur.until, t + dur); var r = S.res[name]; if (r) r.until = Math.max(r.until, t + dur); return true;
      }
      var free = prio >= 2 || cast(name);
      if (!free && S.holds.size) { S.stats.hold++; return false; }
      if (!free && cur) { S.stats.busy++; return false; }
      if (!free && t - S.last < S.GAP) { S.stats.gap++; return false; }
      if (o.area && !clear(name, o, dur, rank(o))) return false;
      S.on[lane] = { name: name, until: t + dur, prio: prio }; S.last = t; if (lane === 'street') S.lastS = t; delete S.q[name]; S.stats.yes++;
      if (o.area) put(name, o, dur);
      return true;
    };
    S.spot = function (name, seconds, o) {                                         // a place only: no lane, no spacing
      var dur = seconds > 0 ? seconds : 30, t = time(), r = S.res[name];
      if (r && t < r.until) { r.until = Math.max(r.until, t + dur); return true; }
      if (!clear(name, o, dur, rank(o))) return false;
      put(name, o, dur); return true;
    };
    S.place = function (name, area, sweep) { var r = S.res[name]; if (!r) return; r.area = area; if (sweep !== undefined) r.sweep = sweep; };
    S.free = function (area, seconds, o) { return !meet(area, o && o.sky, seconds || 0, (o && o.name) || '').length; };
    S.onYield = function (name, f) { S.yields[name] = f; };
    S.done = function (name, keep) {
      ['street', 'sky'].forEach(function (l) { var c = S.on[l]; if (c && c.name === name) { S.on[l] = null; if (l === 'street') S.end = time(); } });
      delete S.q[name]; if (!keep) delete S.res[name];
    };
    S.due = function (name, seconds) {                                             // an idle timer: itself, or 0 when the street has been quiet too long
      var t = time(), w = S.q[name]; tick(); if (w) { w[0] = seconds; w[1] = t; } else S.q[name] = [seconds, t];
      if (!(seconds > 0) || S.holds.size || S.on.street || t - Math.max(S.end, S.lastS) < S.MAX) return seconds;
      if (S.pulled && t - S.pulled.t < 3) return seconds;
      var best = null, bn = Infinity, alt = null, an = Infinity;
      for (var k in S.q) { var n = S.q[k][0]; if (t - S.q[k][1] > 2 || n > S.PULLMAX) continue; if (n < bn) { bn = n; best = k; } if (k !== S.lastPulled && n < an) { an = n; alt = k; } }
      if (alt) best = alt;
      if (best !== name) return seconds;
      S.pulled = { name: name, t: t }; S.lastPulled = name; delete S.q[name]; S.stats.pull++; return 0;
    };
    S.evict = function (area, by, sky) { var t = time(); for (var k in S.res) { var r = S.res[k]; if (t >= r.until || r.soft || k === by || r.sky !== !!sky) continue; if (hit(area, r.area)) giveWay(k, by); } };
    S.hold = function (why, names, area) { S.holds.set(why, names || null); if (area) S.evict(area, why); };
    S.release = function (why) { S.holds.delete(why); };
    Object.defineProperty(S, 'busy', { get: function () { tick(); return !!S.on.street; } });
    return S;
  }

  // ==== all of it ====
  // create({hour, seed, reduced, season, now, random}): step(dt) once a frame (dt in seconds), then read
  function create(o) {
    o = o || {};
    var rnd = o.random ? dress(o.random) : seeded(o.seed === undefined ? (Date.now() ^ (Math.random() * 4294967296)) >>> 0 : o.seed);
    var L = { t: 0, dt: 0, reduced: !!o.reduced, random: rnd, bag: bag() };
    L.clock = makeClock(o, rnd);
    L.wind = makeWind(o, rnd);
    L.rain = makeRain(o, rnd, L.clock);
    L.lights = makeLights(o, rnd, L.clock);
    L.stage = makeStage(function () { return L.t; });
    L.step = function (dt) {
      dt = Math.min(dt, 0.05); L.dt = dt; L.t += dt;
      L.clock.step(dt);
      L.wind.step(dt); L.rain.step(dt); L.lights.step(dt);
    };
    L.dispose = function () { L.bag.empty(); L.lights.list.length = 0; };
    return L;
  }
  return { create: create, seeded: seeded, bag: bag, spring: spring, season: season, smooth: smooth, clamp: clamp, life: life, stutter: stutter, tube: tube, toMetres: toMetres, F: F, CX: CX, CY: CY, EYE: EYE };
});
