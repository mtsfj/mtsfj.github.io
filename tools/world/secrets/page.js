/* The switchboard: the site's windows (panels.js) on the living street, what opens them (router.js), what they set off (power.js, sky.js, flyer.js,
   things.js, cameras.js). window.secrets when it is ready (event `secrets-ready`).
   ?do=<name>[,<name>] does it, ?at=<name> stands before it, ?points=9000, ?lang=en, ?secrets=clear forgets this browser's finds. */
(function () {
  'use strict';
  var q = new URLSearchParams(location.search), K = SECRETS;

  // the walking page's own rules for a bare `canvas` and `button` would dress the site's windows too: kept to its own
  function mind() {
    [].forEach.call(document.styleSheets, function (s) {
      var r; try { r = s.cssRules; } catch (e) { return; } if (s.href) return;
      [].forEach.call(r, function (x) { var t = x.selectorText; if (!t) return; if (t === 'canvas') x.selectorText = 'body > canvas'; else if (/^button/.test(t)) x.selectorText = t.replace(/button(:[a-z-]+)?/g, '#top button$1, #turn button$1'); });
    });
  }
  function language() {                                                            // as the site chooses it
    try { var l = q.get('lang'), s = localStorage.getItem('mtsfj-lang'); document.documentElement.lang = l === 'fr' || l === 'en' ? l : s === 'fr' || s === 'en' ? s : /^fr/i.test(navigator.language || '') ? 'fr' : 'en'; } catch (e) { }
  }

  function start() {
    var v = window.viewer, live = window.live, t0 = performance.now(); mind(); language();
    THREE.Sprite.prototype.raycast = function () { };                              // (the walking page's ray meets the lamps' discs without a camera and stops there: no disc answers a ray)
    if (q.get('secrets') === 'clear') try { Object.keys(localStorage).filter(function (k) { return /^mtsfj-/.test(k) && k !== 'mtsfj-lang'; }).forEach(function (k) { localStorage.removeItem(k); }); } catch (e) { }
    if (q.get('points')) try { localStorage.setItem('mtsfj-tz-points', String(+q.get('points') || 0)); } catch (e) { }
    var hero = document.createElement('div'); hero.id = 'hero'; hero.className = 'hero'; document.body.insertBefore(hero, document.getElementById('top'));
    var S = window.secrets = { viewer: v, live: live, hero: hero, glass: K.glass(), cost: 0, asked: false }, pic = null, A = live.assets, P;
    S.opened = function () {
      if (!P) return false; if (P.SC.open || P.CBX.on || P.PK.on || (window.ARCADE && ARCADE.isOpen()) || P.ZG.drink >= 0 || (P.SWB.panel && !P.SWB.panel.hidden)) return true;
      return !!document.querySelector('.pc.on');
    };
    S.walls = K.walls(S); S.router = K.router(S);

    // ---- what the site's windows ask of the street
    var target = { ctx: null }, ag = new Proxy({}, { get: function (o, k) { var x = target.ctx[k]; return typeof x === 'function' ? x.bind(target.ctx) : x; }, set: function (o, k, x) { target.ctx[k] = x; return true; } });
    S.draw = function (g, f) { target.ctx = g; f(); };                            // (the site draws the display and the screens on one canvas: here on the one given)
    target.ctx = S.glass.fuse.g;
    var sky = { add: function () { S.show.scene.add.apply(null, arguments); }, remove: function (o) { S.show.scene.remove(o); } };
    P = S.panels = PANELS({
      assets: A, home: new URL(A + '../index.html', location.href).href, hero: hero, live: live, reduced: live.reduced, coarse: matchMedia('(pointer: coarse)').matches, sky: sky,
      sparks: function (sz, m) { return S.sparks(sz, m); }, sparkScale: function () { return S.show.sparkScale(); }, aim: function () { S.show.aim(); }, shell: function (R, cols) { return S.show.chrysanthemum(R, cols); }, scale: function () { return Math.max(.62, innerHeight / 816) * (innerWidth < 720 ? .8 : 1); },
      fuse: { w: S.glass.fuse.w, h: S.glass.fuse.h, g: ag }, boot: S.glass.boot, sodaTag: function (k) { return S.things.sodaTag(k); },
      cabinets: function () { }, powerCut: function () { P.FZ.state = 'dead'; P.FZ.boot = -1; S.power.cut(); }, treeStop: function () { S.things.rest(); },
      finale: function () { S.asked = true; dispatchEvent(new Event('finale-asked')); },   // (the red lever: the finale itself is another's)
      nightRed: function (on, o) { S.red(on, o); },
      clock: { get h() { return live.clock.h; }, get base() { return live.clock.base; }, get over() { return live.clock.over; }, live: true }, painting: function () { if (!pic) { pic = new Image(); pic.src = A + 'layer_city_off.webp'; } return pic.complete && pic.naturalWidth ? pic : null; },
      feed: function (M, t, f) { S.cameras.feed(M, t, f); }, ir: function () { return S.cameras.ir(); }
    });
    S.redNight = K.red(S); S.red = function (on, o) { live.clock.redden(on, o && o.fade); if (o && o.persist) P.lsSet('mtsfj-night', on ? 'red' : ''); };
    S.show = K.sky(S); S.power = K.cut(S); S.things = K.things(S); S.cameras = K.cameras(S); S.flyer = K.flyer(S);

    // ---- the street's frame
    var held = false;
    v.on('frame', function (dt) { if (!held) S.frame(dt); });
    S.hold = function (x) { held = x; live.hold(x); };                             // (the proofs: all waits, secrets.go(seconds) moves it by hand)
    S.go = function (s) { for (var i = 0, n = Math.round(s * 60); i < n; i++) { live.frame(1 / 60); S.frame(1 / 60); } };
    S.frame = function (dt) {
      var t = performance.now(); if (dt > .1) dt = .1;
      S.redNight.step(dt); P.step(dt); S.power.step(dt); S.show.step(dt); S.flyer.step(dt); S.flyer.follow(); S.things.step(dt); S.router.step(dt); S.walls.step();
      S.cost += (performance.now() - t - S.cost) * .05;
    };
    // ---- the hour kept from last time, once the eleventh is found (the switch box)
    if (P.eleven()) { if (P.lsGet('mtsfj-night') === 'red') P.nightRed(true, { fade: 1.5 }); if (!q.has('hour') && P.userHour() !== null) live.clock.set(P.userHour(), 0); }
    S.load = performance.now() - t0; dispatchEvent(new Event('secrets-ready'));
    if (q.get('at')) S.router.stand(q.get('at'));
    (q.get('do') || '').split(',').filter(Boolean).forEach(function (n, i) { setTimeout(function () { if (!S.do(n)) console.error('secrets: nothing named ' + n); }, 300 + i * 600); });
  }
  // ?do=: a target's own, and what no click opens
  function actions(S) {
    var P = S.panels, M = { konami: P.startFireworks, red: function () { P.nightRed(!S.live.clock.rTo, { fade: 3 }); }, om: P.startOM, blackout: function () { S.power.cut(); }, shell: S.show.shell, shake: function () { S.things.shake(); }, terminal: function () { P.openPC(); P.openTerminal(); }, valorant: function () { P.openPC(); P.openValo(); }, secret: function () { P.openPC(); P.openSecret(); }, documents: function () { P.openPC(); P.openDocs(); },
      list: function () { P.secBtn.hidden = false; P.secBtn.click(); }, fly: function () { S.flyer.start(); }, stars: function () { for (var i = 0; i < 16; i++) S.show.touch(i); } }; return M;
  }
  function go() { start(); var S = window.secrets, M = actions(S); S.do = function (n) { if (M[n]) { M[n](); return true; } if (n === 'arcade') n = 'arcade-1'; if (n === 'soda') n = 'soda-jugg'; return S.router.act(n); }; }
  function wait() { if (window.viewer && viewer.whole) go(); else addEventListener('viewer-whole', go, { once: true }); }
  if (window.live) wait(); else addEventListener('live-ready', wait, { once: true });
})();
