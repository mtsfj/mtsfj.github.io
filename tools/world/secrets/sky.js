/* What is written in the sky: the shells of the code (the sea serpent drawn in sparks), the flyer's show, the gold shell; the sixteen stars one
   touches and Mars. The site's own shows (panels.js), in the painting's px, on a far plane turned to the walker where the sky is open. */
(function () {
  'use strict';
  var T = window.THREE, K = SECRETS, D = 390;
  function plain(m) { m.toneMapped = false; var was = m.onBeforeCompile; m.onBeforeCompile = function (s, r) { was.call(m, s, r); s.fragmentShader = s.fragmentShader.replace('#include <encodings_fragment>', ''); }; return m; }   // (its colours as the screen shows them)
  SECRETS.plain = plain;

  SECRETS.sky = function (S) {
    var v = S.viewer, live = S.live, W = { yaw: 0 }, mats = [], e = v.camera.position;
    function sheet(d) { var g = new T.Group(); g.scale.setScalar(d / K.F); return g; }        // (a plane where a unit is a px of the painting: x right, y down below 0)
    function put(g, yaw, x, y) { var k = D / K.F, c = Math.cos(yaw), s = Math.sin(yaw), z = -D; x = (x === undefined ? -K.CX : x) * k; g.rotation.y = yaw; g.position.set(e.x + x * c + z * s, e.y + (y === undefined ? K.CY : y) * k, e.z - x * s + z * c); }

    // ---- sparks: round, a hot heart in a soft light, sized in the painting's px (or in metres)
    S.sparks = function (sz, m, metres) {
      plain(m); m.userData.sz = sz; var was = m.onBeforeCompile;
      m.onBeforeCompile = function (s, r) { was.call(m, s, r); s.fragmentShader = s.fragmentShader.replace('#include <alphatest_fragment>', 'float q = length(gl_PointCoord - .5) * 2.; diffuseColor.a *= (1. - smoothstep(.34, .6, q)) + .16 * pow(max(0., 1. - q), 1.6);\n#include <alphatest_fragment>'); };
      if (metres) { m.sizeAttenuation = true; m.size = sz * 4; } else { mats.push(m); m.addEventListener('dispose', function () { mats.splice(mats.indexOf(m), 1); }); }
      return m;
    };
    W.scale = function () { return S.router.scale() / K.F; };                      // (CSS px for a px of the painting's sky)
    W.sparkScale = function () { return 2.4 * Math.max(.75, W.scale()) * v.renderer.getPixelRatio() * big; };   // (twice: the light round the heart)

    // ---- where the show goes: before the eyes, or the nearest way where the sky is open
    var big = 1, show = sheet(D), far = sheet(165), shelling = false, flash = [0, 0, 0], sky = [1, 1, 1, 1], lit = false;
    v.scene.add(show, far); show.renderOrder = far.renderOrder = 1;
    function open(yaw) {
      var at = [v.me.x, v.me.h, -v.me.y], n = 0; [-.3, 0, .3].forEach(function (a) { [.26, .52].forEach(function (h) { var y = yaw + a, c = Math.cos(h); var d = [-Math.sin(y) * c, Math.sin(h), -Math.cos(y) * c]; if (S.router.wall(at, d, 200) > 190 && !S.walls.crown(at, d)) n++; }); }); return n;
    }
    var MID = [745, 150];                                                         // (the shows' middle, in the painting's px)
    W.aim = function () {
      S.walls.finish();
      var y = v.me.yaw, best = y, n = open(y), i, j, q;
      for (i = 1; i <= 10 && n < 6 - i * .6; i++) for (j = -1; j < 2; j += 2) { q = open(y + j * i * .3) - i * .6; if (q > n) { n = q; best = y + j * i * .3; } }   // (a little aside for a clearer sky, not behind his back)
      // from the painting's place the show is where the painting would have it; on a walk, straight before the eyes and twice as wide (one sees
      // wider there: it would be a toy far off)
      var d = v.me.draw > .5; big = d ? 1 : 2.5; W.yaw = d ? 0 : best; show.scale.setScalar(D / K.F * big); W.x = d ? undefined : -(MID[0] + 24) * big; W.y = d ? undefined : 405 + MID[1] * big;
    };
    W.scene = {                                                                    // what the site's shows call their scene
      add: function () { for (var i = 0; i < arguments.length; i++) { var o = arguments[i], B = S.panels && S.panels.PW.shell; o.renderOrder = 3; (shelling || (B && o === B.S.pts) ? far : show).add(o); if (o.material && !o.isPoints) plain(o.material); } },
      remove: function (o) { if (o.parent) o.parent.remove(o); }
    };
    // the gold shell, seen from nearer than painted: a full ball of rays, each with its tail, not the site's ring of 150 sparks
    W.chrysanthemum = function (R, cols) {
      var P = [], n = live.lite ? 90 : 150, i, j; for (i = 0; i < n; i++) {
        var y = 1 - 2 * (i + .5) / n, r = Math.sqrt(1 - y * y), a = i * 2.39996 + live.random() * .2, q = R * (.9 + .12 * live.random()), c = cols[i % cols.length];
        for (j = 0; j < 4; j++) { var k = 1 - j * .11, l = [1, .55, .3, .16][j]; P.push([Math.cos(a) * r * q * k, y * q * k, c[0] * l, c[1] * l * .9, c[2] * l * .62]); }
      } return P;
    };
    var until = 0; W.shell = function () { until = live.t + 30; };                 // (it asks its sky first, as a show does)
    function rise() { if (live.t > until) { until = 0; return; } if (S.panels.PW.shell || S.panels.FWK.active || !live.stage.spot('shell', 4, { sky: true, prio: 2, area: [[863, 62, 947, 168], [901, 100, 909, 334]] })) return; until = 0; shelling = true; try { S.panels.launchShell(); S.panels.PW.shell.S.pts.material.userData.far = true; } finally { shelling = false; } }
    // its place in the street's world: behind the cherry tree, where the painting has it
    (function () { var k = far.scale.x, b = [(893 - K.CX) * k, K.EYE + (K.CY - 52) * k]; far.scale.setScalar(k * 2.1); far.position.set(b[0] - 905 * k * 2.1, b[1] + 104 * k * 2.1, -165); })();   // (a little higher and wider than painted: a crown one walks round hides more)

    // ---- a shell's light on the street, as long as it lasts
    var was = v.sky; v.sky = function (r, g, b, k) { sky = [r, g, b, k === undefined ? 1 : k]; paint(); };
    function paint() { was(sky[0] * (1 + flash[0]), sky[1] * (1 + flash[1]), sky[2] * (1 + flash[2]), sky[3]); }
    W.flash = function (r, g, b) { flash[0] = Math.max(flash[0], r); flash[1] = Math.max(flash[1], g); flash[2] = Math.max(flash[2], b); lit = true; };
    function bangs(dt) {
      var P = S.panels, F = P.FWK, i, b;
      for (i = 0; i < F.bursts.length; i++) {
        b = F.bursts[i]; if (b.burst && !b.lit3) { b.lit3 = true; var c = b.P[b.P.length >> 1]; W.flash(.9 * c[2] + .2, .9 * c[3] + .1, .9 * c[4] + .1); }
        if (b.beam && b.beam.on && !b.beam.done) W.flash(.85, .4, .6); else if (b.burst && !b.shapeDone && b.P.length > 400) W.flash(.34, .2, .22);
      }
      b = P.PW.shell; if (b && b.burst && !b.lit3) { b.lit3 = true; W.flash(1.1, .75, .32); }
      if (!lit) return; var k = Math.exp(-dt * 3.4); flash[0] *= k; flash[1] *= k; flash[2] *= k;
      if (flash[0] + flash[1] + flash[2] < .012) { flash[0] = flash[1] = flash[2] = 0; lit = false; } paint();
    }

    // ---- the stars: the painting has them in its sky; touched, each flares and keeps a wider cross over its place
    var dome = sheet(D), N = S.panels.STARS.length, TW = S.panels.STARS.map(function (s, i) { return { w: 1.25 + 1.9 * ((i * .618 + .13) % 1), p: 6.283 * ((i * .381 + .7) % 1), d: .25 + .2 * ((i * .7548 + .31) % 1), on: false, fl: -1 }; }), stars = W.stars = { n: 0, all: -1 };
    var c = document.createElement('canvas'), g = c.getContext('2d'); c.width = c.height = 5;
    [[1, [[2, 2]]], [.4, [[1, 2], [3, 2], [2, 1], [2, 3]]], [.13, [[1, 1], [3, 1], [1, 3], [3, 3]]], [.09, [[0, 2], [4, 2], [2, 0], [2, 4]]]].forEach(function (q) { g.fillStyle = 'rgba(255,255,255,' + q[0] + ')'; q[1].forEach(function (p) { g.fillRect(p[0], p[1], 1, 1); }); });
    var tex = new T.CanvasTexture(c); tex.magFilter = tex.minFilter = T.NearestFilter; tex.generateMipmaps = false;
    var geo = new T.BufferGeometry(), pos = [], uv = [], ix = [], col = new T.BufferAttribute(new Float32Array(N * 12), 3);
    S.panels.STARS.forEach(function (s, i) { var x = s[0], y = s[1]; pos.push(x - 2, -(y - 2), 0, x + 3, -(y - 2), 0, x - 2, -(y + 3), 0, x + 3, -(y + 3), 0); uv.push(0, 1, 1, 1, 0, 0, 1, 0); ix.push(i * 4, i * 4 + 2, i * 4 + 1, i * 4 + 2, i * 4 + 3, i * 4 + 1); });
    geo.setAttribute('position', new T.Float32BufferAttribute(pos, 3)); geo.setAttribute('uv', new T.Float32BufferAttribute(uv, 2)); geo.setAttribute('color', col); geo.setIndex(ix);
    var mesh = new T.Mesh(geo, plain(new T.MeshBasicMaterial({ map: tex, vertexColors: true, transparent: true, blending: T.AdditiveBlending, depthWrite: false }))); mesh.frustumCulled = false; mesh.renderOrder = -.3; mesh.visible = false;
    dome.add(mesh); v.scene.add(dome);
    function twinkle(dt, t) {
      var a = stars.all, calm = live.reduced; if (a >= 0 && a < 2) stars.all += dt;
      var b = a < 0 || a > 1.5 ? 0 : Math.min(1, a / .12, (1.5 - a) / .25), G = function (c) { return Math.exp(-Math.pow((a - c) / .1, 2)); }, all = .35 + 2.4 * G(.32) + 1.6 * G(.78), A = col.array;
      for (var i = 0; i < N; i++) {
        var w = TW[i], s = S.panels.STARS[i], k = 0;
        if (w.on) { var own = calm ? 1 : 1 - w.d * (.5 + .5 * Math.sin(t * w.w + w.p)) * (.6 + .4 * Math.sin(t * w.w * .27 + 2 * w.p)); k = live.clock.sky.star * (1 - .6 * live.clock.red) * s[2] * 1.3 * (own + (all - own) * b); if (w.fl >= 0) { w.fl += dt; k *= 1 + 2.2 * Math.exp(-w.fl * 4.5); if (w.fl > 1.2) w.fl = -1; } }
        for (var j = 0; j < 4; j++) { var q = i * 12 + j * 3; A[q] = k * (s[3] ? 1 : .93); A[q + 1] = k * (s[3] ? .9 : .95); A[q + 2] = k * (s[3] ? .8 : 1); }
      }
      col.needsUpdate = true;
    }
    var wide = 1; function size(k) {                                               // (on a small screen the crosses and the planet stay some pixels wide)
      k = K.clamp(1.05 / k, 1, 2); if (Math.abs(k - wide) < .08) return; wide = k; var a = geo.attributes.position, h = 2.5 * k;
      S.panels.STARS.forEach(function (s, i) { var x = s[0] + .5, y = -(s[1] + .5); a.setXY(i * 4, x - h, y + h); a.setXY(i * 4 + 1, x + h, y + h); a.setXY(i * 4 + 2, x - h, y - h); a.setXY(i * 4 + 3, x + h, y - h); }); a.needsUpdate = true; mars.scale.setScalar(k);
    }
    W.touch = function (i) { var w = TW[i]; w.fl = live.reduced ? -1 : 0; mesh.visible = true; if (!w.on) { w.on = true; stars.n++; } if (stars.n === N && stars.all < 0) { stars.all = live.reduced ? 2 : 0; S.panels.foundSecret('stars'); } };
    var dirs = S.panels.STARS.map(function (s) { return K.toward(s[0] + .5, s[1] + .5); }), least = 7.5 / K.F;
    S.router.add({ name: 'star', kind: 'star', max: 1e9, pick: function (o, d, px, k) {
      var b = -1, bd = Math.max(least, px / 2 / k), i, a; for (i = 0; i < N; i++) { a = K.angle(d, dirs[i]); if (a < bd) { bd = a; b = i; } } return b < 0 ? null : { t: 190, off: bd, far: 0, star: b };
    }, act: function (ev, h) { if (h) return W.touch(h.star); for (var i = 0; i < N; i++) if (!TW[i].on) return W.touch(i); }, at: [0, 6, 0, .42] });

    // ---- Mars: a soft round dot that never twinkles, low in the sky; its telescope
    c = document.createElement('canvas'); c.width = c.height = 32; g = c.getContext('2d'); var r = g.createRadialGradient(16, 16, 0, 16, 16, 16); [[0, 1], [.3, .95], [.5, .45], [1, 0]].forEach(function (q) { r.addColorStop(q[0], 'rgba(255,150,81,' + q[1] + ')'); }); g.fillStyle = r; g.fillRect(0, 0, 32, 32);
    var mars = new T.Mesh(new T.PlaneGeometry(4.2, 4.2), plain(new T.MeshBasicMaterial({ map: new T.CanvasTexture(c), transparent: true, depthWrite: false }))), M = [757, 184], md = K.toward(M[0] + .5, M[1] + .5);
    mars.position.set(M[0] + .5, -(M[1] + .5), 0); mars.renderOrder = -.3; dome.add(mars);
    S.router.add({ name: 'mars', kind: 'mars', max: 1e9, pick: function (o, d, px, k) { var a = K.angle(d, md); return a < Math.max(least, px / 2 / k) ? { t: 190, off: a, far: 0 } : null; },
      act: function (ev) { var k = D, q = S.router.project(e.x + md[0] * k, e.y + md[1] * k, e.z + md[2] * k), P = S.panels; P.MARS.x = q.front ? q.x : innerWidth / 2; P.MARS.y = q.front ? q.y : innerHeight / 2; P.openScope(ev); }, at: [0, 6, -.02, .38] });

    W.step = function (dt) {
      var P = S.panels, px = W.sparkScale(), i; put(dome, 0); size(W.scale()); mars.material.color.setScalar(live.clock.sky.mars);
      if (until) rise();
      if (stars.n) twinkle(dt, live.t);
      if (show.children.length) put(show, W.yaw, W.x, W.y);
      for (i = 0; i < mats.length; i++) mats[i].size = Math.max(3, mats[i].userData.sz * px * (mats[i].userData.far ? 1.5 / big : 1));
      if (lit || P.PW.shell || P.FWK.active) bangs(dt);
    };
    return W;
  };
})();
