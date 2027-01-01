/* The switchboard: one living core, its effects on the page, each with its own switch (?hours=0 ?rain=0 ?wind=0 ?sky=0).
   Another page does the same: LIVE.start(viewer, {hour, seed, reduced, lite, off: ['rain']}) -> live; live.fx.rain.on = false. */
(function () {
  'use strict';
  var q = new URLSearchParams(location.search), num = function (k) { var v = q.get(k); return v === null || v === '' || !isFinite(+v) ? undefined : +v; };
  LIVE.start = function (viewer, o) {
    o = o || {};
    var live = LIVE.create(o); live.viewer = viewer; live.lite = !!o.lite; live.base = o.base || ''; live.assets = o.assets || (live.base + '../../../assets/'); live.fx = {}; live.cost = 0;
    ['hours', 'wind', 'rain', 'sky'].forEach(function (k) {
      if (!LIVE[k] || (o.off || []).indexOf(k) >= 0) return;
      var f = null, on = true; live.bag.add(function () { if (f && f.show) f.show(false); });   // (live.dispose(): the page as it was)
      f = LIVE[k](live, viewer);                                    // (an effect: {step(dt), show(yes)})
      live.fx[k] = { step: f.step, get on() { return on; }, set on(v) { on = !!v; if (f.show) f.show(on); } };
      for (var i in f) if (i !== 'step' && i !== 'show') live.fx[k][i] = f[i];
    });
    var keys = Object.keys(live.fx), hold = false;
    live.hold = function (v) { hold = v; };                                        // (the proofs: the street waits, live.go(seconds) moves it)
    live.frame = function (dt) { live.step(dt); for (var i = 0; i < keys.length; i++) { var f = live.fx[keys[i]]; if (f.on) f.step(live.dt, live.t); } };
    live.go = function (s) { for (var i = 0, n = Math.round(s * 30); i < n; i++) live.frame(1 / 30); };
    live.bag.add(viewer.on('frame', function (dt) { var t0 = performance.now(); if (!hold) live.frame(dt); live.cost += (performance.now() - t0 - live.cost) * .05; }));
    live.frame(0.001);
    return live;
  };
  function go() {
    window.live = LIVE.start(viewer, {
      hour: num('hour'), seed: num('seed'), reduced: q.get('still') === '1' || matchMedia('(prefers-reduced-motion: reduce)').matches,
      lite: q.has('lite') ? q.get('lite') === '1' : matchMedia('(pointer: coarse)').matches, season: q.get('season') === 'april' ? { dawn: 0, duskA: 20, duskB: 21 } : undefined,
      base: window.LIVE_BASE || '', off: ['hours', 'wind', 'rain', 'sky'].filter(function (k) { return q.get(k) === '0'; })
    });
    dispatchEvent(new Event('live-ready'));
  }
  if (window.viewer && viewer.ready) go(); else addEventListener('viewer-ready', go, { once: true });
})();
