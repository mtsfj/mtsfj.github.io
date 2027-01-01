/* The secrets' plain logic: who answers a click first, how big a target is, the power cut and its wave, the sky's angles.
   No three.js, no page: test.js runs it in node. Metres, the page's axes (x right, y up, ahead = -z). */
(function (root, make) {
  if (typeof module === 'object' && module.exports) module.exports = make(); else root.SECRETS = make();
})(typeof self !== 'undefined' ? self : this, function () {
  'use strict';
  var F = 959.5, CX = 700, CY = 615, EYE = 1.41;
  var clamp = function (v, a, b) { return v < a ? a : v > b ? b : v; };

  // ---- the site's order of priority (its hero's click, street.js 9613, and CLICKS before it): the first of these that is hit answers
  var ORDER = ['drone', 'dome', 'plaque', 'flyer', 'soda', 'switch', 'tree', 'star', 'arcade', 'fuses', 'mars', 'pc', 'center-pc', 'heal', 'slab'];
  function rank(kind) { var i = ORDER.indexOf(kind); return i < 0 ? ORDER.length : i; }

  // a target's box [x0, y0, ahead0, x1, y1, ahead1] under a ray (o, d: [x, y, z], d of length 1): {t, off, on: the thing itself, not only the room round it}, or null. It is grown until
  // it is `px` CSS px wide at least for the eye (k: CSS px for one metre at one metre)
  function hit(b, o, d, px, k) {
    var c = [(b[0] + b[3]) / 2, (b[1] + b[4]) / 2, -(b[2] + b[5]) / 2], h = [(b[3] - b[0]) / 2, (b[4] - b[1]) / 2, (b[5] - b[2]) / 2];
    var far = Math.hypot(c[0] - o[0], c[1] - o[1], c[2] - o[2]), least = px / 2 * far / k, t0 = 0, t1 = 1e9, i;
    var s0 = 0, s1 = 1e9;
    for (i = 0; i < 3; i++) {
      var half = Math.max(h[i], least), u = (c[i] - h[i] - o[i]) / d[i], w = (c[i] + h[i] - o[i]) / d[i], a = c[i] - half - o[i], e = c[i] + half - o[i];
      if (Math.abs(d[i]) < 1e-9) { if (a > 0 || e < 0) return null; continue; }
      a /= d[i]; e /= d[i]; t0 = Math.max(t0, Math.min(a, e)); t1 = Math.min(t1, Math.max(a, e)); s0 = Math.max(s0, Math.min(u, w)); s1 = Math.min(s1, Math.max(u, w));
    }
    if (t0 > t1) return null;
    var m = (c[0] - o[0]) * d[0] + (c[1] - o[1]) * d[1] + (c[2] - o[2]) * d[2];     // (how far from its middle the ray goes: the nearer of two machines)
    return { t: t0, off: Math.hypot(o[0] + d[0] * m - c[0], o[1] + d[1] * m - c[1], o[2] + d[2] * m - c[2]), far: far, on: s0 <= s1 };
  }
  // among the targets hit: [{kind, t, off, far, max, through}], `wall` metres to what stands before the eye: who answers
  function choose(list, wall) {
    var L = list.filter(function (q) { return q.far <= q.max && q.t <= wall + (q.through || 0); });
    L.sort(function (a, b) { return rank(a.kind) - rank(b.kind) || (b.on ? 1 : 0) - (a.on ? 1 : 0) || (a.on ? a.t - b.t : a.off - b.off); });
    return L[0] || null;
  }

  // ---- a place of the painting's sky as a direction [x, y, z], and the angle between two
  function toward(px, py) { var x = (px - CX) / F, y = (CY - py) / F, n = Math.hypot(x, y, 1); return [x / n, y / n, -1 / n]; }
  function angle(a, b) { return Math.acos(clamp(a[0] * b[0] + a[1] * b[1] + a[2] * b[2], -1, 1)); }

  // ---- the fuses: eleven switches, the high bit on the left
  function year(sw) { return sw.reduce(function (v, on) { return v * 2 + (on ? 1 : 0); }, 0); }

  // ---- the power cut, s from the fuse box shutting: a sputter (0.12 s), the dark (to W0), then the power comes back as a wave from the
  // arcade, at V metres a second, each light catching as it passes with one of four tube stutters (55 ms a step) and a short surge over its
  // own light; the far city last. (On the site 620 px/s: 1.5 s to the street's end; here the distance is the real one.)
  var CUT = { W0: 0.6, V: 19, FAR: 3.1, END: 4.9, AT: [5.6, 6.6], STEP: 0.055 };
  var STUTTER = [[0.7, 0, 0.25, 0.9, 0.4, 1], [0.4, 0.95, 0.1, 1], [0, 0.8, 0.3, 0, 1], [0.9, 0.2, 0.6, 1]];
  function reach(x, ahead) { return CUT.W0 + Math.max(0, Math.hypot(x - CUT.AT[0], ahead - CUT.AT[1]) - 1.5) / CUT.V; }   // (when the wave is there)
  function off(u) { return u < 0.12 ? [1, 0.3, 0.8, 0][(u / 0.03) | 0] : 0; }
  function power(u, on, seed) {                                                    // a light's power now; on: when the wave reaches it
    if (u < on) return off(u);
    var f = STUTTER[seed & 3], k = ((u - on) / CUT.STEP) | 0;
    return k < f.length ? f[k] : 1 + 0.55 * Math.exp(-(u - on - f.length * CUT.STEP) / 0.22);
  }
  function city(u) {                                                              // the far city: it catches in three goes, then comes up
    if (u < CUT.FAR) return off(u);
    var v = u - CUT.FAR, f = [0.5, 0, 0.3, 0.85, 0.15, 0.6], k = (v / 0.07) | 0;
    return k < f.length ? f[k] : Math.min(1, 0.45 + (v - 0.42) / 0.8);
  }

  return { ORDER: ORDER, rank: rank, hit: hit, choose: choose, toward: toward, angle: angle, year: year, CUT: CUT, reach: reach, power: power, city: city, F: F, CX: CX, CY: CY, EYE: EYE, clamp: clamp };
});
