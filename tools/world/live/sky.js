/* The sky's and the far town's own life, over the far view hours.js repaints: the painted stars twinkle, the painted moon goes down its way
   and sets behind Fuji, a shooting star now and then, sheet lightning behind Fuji, the town's windows one after another, the warning
   lights of its towers, the last train, the cars of its lane. What is small and far rides with the eye, as the panorama does. */
(function () {
  'use strict';
  var T = window.THREE, C = LIVE;
  var STARS = [.7, 1, .55, .6, .6, .85, .9, .6, .65, .65, .75, .65, .75, .8, .75, .7];   // (the site's sixteen: their light)
  var ROAD = [[703, 634], [712, 614], [721, 596], [730, 582], [738, 572], [744, 565]], BEACONS = [[700.5, 457, 0], [706.5, 457, 0], [642.5, 475, .7], [672, 482, 1.3]];
  LIVE.sky = function (live, v) {
    var rnd = live.random, bag = live.bag, clk = live.clock, still = live.reduced, far = live.far, night = clk.night, on = true, i;
    if (!far || !far.on) return { step: function () { }, show: function () { } };
    var U = far.U, D = 390, group = new T.Group(); group.frustumCulled = false; v.add(group); bag.add(function () { v.scene.remove(group); });
    function at(m, px, py, d) { var k = (d || D) / C.F; m.position.set((px - C.CX) * k, (C.CY - py) * k, -(d || D)); }   // (a place of the painting, from the eye)

    // ---- small lights, all in one draw: a soft dot each (px wide, colour x light); they never change the dusk's picture unless they shine
    var N = 24, P = new Float32Array(N * 3), L = new Float32Array(N * 4), g = new T.BufferGeometry(), pa = new T.BufferAttribute(P, 3), la = new T.BufferAttribute(L, 4), px = { value: 1 };
    g.setAttribute('position', pa); g.setAttribute('aL', la); pa.setUsage(T.DynamicDrawUsage); la.setUsage(T.DynamicDrawUsage);
    var dots = new T.Points(g, new T.ShaderMaterial({ uniforms: { uPx: px }, transparent: true, depthWrite: false, blending: T.CustomBlending, blendSrc: T.OneFactor, blendDst: T.OneFactor,
      vertexShader: 'attribute vec4 aL; varying vec3 vL; uniform float uPx; void main() { gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); vL = aL.rgb; float s = aL.w * uPx; gl_PointSize = max(s, 2.); vL *= min(1., s / 2. * s / 2.); if (aL.w <= 0.) gl_Position = vec4(2., 2., 2., 1.); }',
      fragmentShader: 'varying vec3 vL; void main() { float r = length(gl_PointCoord - .5) * 2.; gl_FragColor = vec4(vL * (1. - smoothstep(0., 1., r)) * (r < .3 ? 1. : .8), 0.); }' }));
    dots.frustumCulled = false; dots.renderOrder = -.2; group.add(dots); bag.add(function () { g.dispose(); dots.material.dispose(); });
    function dot(i, x, y, r, gg, b, w) { var k = D / C.F; P[i * 3] = (x - C.CX) * k; P[i * 3 + 1] = (C.CY - y) * k; P[i * 3 + 2] = -D; L[i * 4] = r; L[i * 4 + 1] = gg; L[i * 4 + 2] = b; L[i * 4 + 3] = w; }
    // 0-3 the beacons, 4-5 the cars, 6-15 the train, 16 the station on the moon

    // ---- the stars: each its own period and depth, never under 55 %; the light goes into the far picture's own stars
    var ST = []; for (i = 0; i < 17; i++) ST.push({ w: 1.25 + 1.9 * ((i * .618 + .13) % 1), p: 6.283 * ((i * .381 + .7) % 1), d: .25 + .2 * ((i * .7548 + .31) % 1) });
    function stars(t) { var s = far.star, k = clk.sky.star, f = clk.sky.far; for (var i = 0; i < 17; i++) { var w = ST[i], q = still ? 1 : 1 - w.d * (.5 + .5 * Math.sin(t * w.w + w.p)) * (.6 + .4 * Math.sin(t * w.w * .27 + 2 * w.p)); s[((i + 1) % 32) * 4] = Math.round(85 * q * k * f); if (i === 16) s[0] = s[17 * 4]; } U.tStar.value.needsUpdate = true; }

    // ---- the moon: the painted one on the site's own path, warmer as it sinks; a tiny station glints on its dark limb
    function moon(t) {
      var s = clk.sky, w = C.smooth(.45, 1, s.mu); U.uMoon.value.set(s.mx, s.my, s.up * (1 + 1.7 * w), 0); U.uMoonT.value.set(1 + .18 * w, 1 - .28 * w, 1 - .52 * w);
      var k = still ? 0 : (.06 + .3 * Math.pow(.5 + .5 * Math.sin(t * 1.1), 3)) * s.up; dot(16, 587.8 + s.mx, 76.2 + s.my, k, .91 * k, .78 * k, k > .004 ? 4 : 0);
    }

    // ---- a shooting star: a short pale streak every 20-65 s, 0.7 s long
    var sg = new T.PlaneGeometry(1, 1), streak = new T.Mesh(sg, new T.ShaderMaterial({ uniforms: { uK: { value: 0 } }, transparent: true, depthWrite: false, side: T.DoubleSide, blending: T.CustomBlending, blendSrc: T.OneFactor, blendDst: T.OneFactor,
      vertexShader: 'varying float vX; void main() { vX = position.x + .5; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }', fragmentShader: 'varying float vX; uniform float uK; void main() { gl_FragColor = vec4(vec3(1., .945, .847) * uK * (.35 + .65 * vX), 0.); }' })), shot = { t: -1, next: 5 + rnd() * 50, x: 0, y: 0 };
    streak.visible = false; streak.frustumCulled = false; streak.renderOrder = -.45; streak.rotation.z = -Math.atan2(9, 22); var round = new T.Group(), gaze = new T.Vector3(); round.add(streak); group.add(round); bag.add(function () { sg.dispose(); streak.material.dispose(); });
    function shooting(dt) {
      if (still) return;
      if (shot.t < 0) {
        streak.visible = false; if ((shot.next -= dt) > 0) return;
        shot.x = 420 + rnd() * 420; shot.y = 20 + rnd() * 140;                     // (over the street's own gap of sky)
        if (!live.stage.spot('shoot', .8, { sky: true, area: [[shot.x - 1, shot.y - 1, shot.x + 207, shot.y + 85]] })) { shot.next = 2 + rnd() * 3; return; }
        v.camera.getWorldDirection(gaze); round.rotation.y = Math.atan2(-gaze.x, -gaze.z); shot.t = 0;   // (before the eyes, wherever they are turned)
      }
      shot.t += dt; var u = shot.t / .7, k = D / C.F; if (u >= 1) { shot.t = -1; shot.next = 20 + rnd() * 45; streak.visible = false; live.stage.done('shoot'); return; }
      at(streak, shot.x + 260 * shot.t + 11, shot.y + 105 * shot.t + 4.5); streak.scale.set(23.8 * k, 1.15 * k, 1); streak.material.uniforms.uK.value = u < .25 ? u * 4 : Math.max(0, 1 - (u - .25) / .75); streak.visible = on;
    }

    // ---- silent lightning behind Fuji: 2-4 quick pulses, every 3-9 minutes; live.lightning: its light now (the wet road, a hero's hair may read it)
    var bolt = { t: -1, next: 60 + rnd() * 90, n: 0, at: [0, 0, 0, 0], amp: [0, 0, 0, 0], dec: [0, 0, 0, 0], end: 0 }, flash = null; live.lightning = 0;
    function strike() { var B = bolt, t = 0; B.t = 0; B.n = 2 + rnd.int(3); for (var i = 0; i < B.n; i++) { B.at[i] = t; B.amp[i] = i ? .4 + .35 * rnd() : .85 + .15 * rnd(); B.dec[i] = .12 + rnd() * .12; t += .08 + rnd() * .22; } B.end = t + .6; }
    function lightning(dt) {
      if (still) return; var B = bolt, k = 0, k1 = 0;
      if (B.t < 0) { B.next -= dt; if (B.next < 12 && !flash) { flash = live.texture(live.assets + 'fuji_flash_glow.webp', true); flash.wrapS = flash.wrapT = T.ClampToEdgeWrapping; } if (B.next < 0) strike(); if (B.t < 0) { if (live.lightning) { live.lightning = 0; U.uFlash.value.set(0, 0, 0); } return; } }
      B.t += dt; for (var i = 0; i < B.n; i++) { var u = B.t - B.at[i]; if (u >= 0) k = Math.max(k, B.amp[i] * (u < .04 ? u / .04 : Math.exp(-(u - .04) / B.dec[i]))); }
      k1 = B.amp[0] * (B.t < .025 ? B.t / .025 : Math.exp(-(B.t - .025) / .04));
      if (B.t > B.end) { B.t = -1; B.next = 180 + rnd() * 360; k = k1 = 0; }
      live.lightning = k; if (flash && flash.image && flash.image.width) U.tFlash.value = flash; U.uFlash.value.set(k, k1, 0);
    }

    // ---- the town's windows: each its rank in the night (out one by one after midnight), and one leaves its state now and then, a floor at times
    var W = [], ev = 2 + rnd() * 4, first = true; for (i = 0; i < 1024; i++) W.push({ r: rnd(), k: 1, out: false, next: 0, lamp: i === 0 });
    function windows(dt) {
      var d = far.town, any = false, i, w; ev -= dt;
      if (ev < 0 && !still) { ev = 4 + rnd() * 4; for (var n = rnd() < .62 ? 1 : 2 + rnd.int(4), j = rnd.int(1000), back = 15 + rnd() * 45; n--; j++) { W[j % 1024].out = true; W[j % 1024].next = back * (.9 + .2 * rnd()); } }
      for (i = 0; i < 1024; i++) {
        w = W[i]; if (w.out && (w.next -= dt) < 0) w.out = false; var to = w.out || w.r >= night.home ? 0 : 1; if (w.k === to) continue;
        w.k = first || still ? to : w.k + (to - w.k) * Math.min(1, dt * 9); if (Math.abs(w.k - to) < .01) w.k = to; var q = Math.round(w.k * 255); if (d[i * 4] !== q) { d[i * 4] = q; any = true; }
      }
      first = false; if (any) U.tOn.value.needsUpdate = true;
    }

    // ---- the towers' red lights: a two-second beat, each roof on its own phase
    function beacons(t) { for (var i = 0; i < 4; i++) { var b = BEACONS[i], u = ((t + b[2]) % 2) / 2, k = still ? 1 : u < .06 ? C.smooth(0, 1, u / .06) : u < .44 ? 1 : u < .56 ? 1 - C.smooth(0, 1, (u - .44) / .12) : 0; k *= .8 * (live.far.pow); dot(i, b[0], b[1], .9 * k, .14 * k, .12 * k, k > .004 ? 5 : 0); } }

    // ---- the lane's cars: a red tail light going away into the haze, now and then a headlight coming up that turns off
    var cars = [{ on: false }, { on: false }], cn = 4 + rnd() * 8, len = [0], roadL = 0, spot = [0, 0]; for (i = 1; i < ROAD.length; i++) len.push(roadL += Math.hypot(ROAD[i][0] - ROAD[i - 1][0], ROAD[i][1] - ROAD[i - 1][1]));
    function lane(u) { var s = u * roadL, i = 1; while (i < len.length - 1 && len[i] < s) i++; var k = (s - len[i - 1]) / (len[i] - len[i - 1]); spot[0] = ROAD[i - 1][0] + (ROAD[i][0] - ROAD[i - 1][0]) * k; spot[1] = ROAD[i - 1][1] + (ROAD[i][1] - ROAD[i - 1][1]) * k; }
    function traffic(dt) {
      if (still) return;
      if ((cn -= dt) < 0) { var c = cars[0].on ? cars[1] : cars[0]; if (!c.on) { c.on = true; c.away = rnd() < .65; c.u = c.away ? 0 : 1; c.v = .09 + rnd() * .035; } cn = (8 + rnd() * 16) / Math.max(.1, night.cars); }
      for (var i = 0; i < 2; i++) {
        c = cars[i]; if (!c.on) { L[(4 + i) * 4 + 3] = 0; continue; }
        c.u += (c.away ? 1 : -1) * c.v * (1.15 - .75 * c.u) * dt; if (c.away ? c.u >= 1 : c.u <= .42) { c.on = false; L[(4 + i) * 4 + 3] = 0; continue; }
        lane(c.u); var near = 1 - c.u, k = (.25 + .55 * near) * (c.away ? Math.min(1, c.u / .04, (1 - c.u) / .25) : Math.min(1, (1 - c.u) / .06, (c.u - .42) / .08)) * far.pow;
        if (c.away) dot(4 + i, spot[0], spot[1], k, .29 * k, .23 * k, 4 + 1.5 * near); else dot(4 + i, spot[0], spot[1], k, .94 * k, .81 * k, 4 + 1.5 * near);
      }
    }

    // ---- the last train: ten warm windows cross the valley once, between 0:55 and 1:25
    var train = { t: -1, done: false, wait: 6 + rnd() * 24 }, OFF = [0, 1.5, 4, 5.5, 8, 9.5, 12, 13.5, 16, 17.5];
    function lastTrain(dt) {
      var R = train, i; if (still) return;
      if (R.t < 0) { if (R.done || !R.called && (clk.over || clk.h < .917 || clk.h >= 1.417) || (R.wait -= dt) > 0) return; if (!live.stage.spot('train', 30, { sky: true, area: [[604, 602, 751, 609]] })) { R.wait = 2; return; } R.t = 0; }
      R.t += dt; var head = 592 + 6.5 * R.t;
      for (i = 0; i < 10; i++) { var x = head - OFF[i], k = x > 606 && x < 760 ? (i ? .6 : .8) * Math.min(1, (x - 606) / 4, (760 - x) / 4) : 0; dot(6 + i, x, 605, k, .86 * k, .64 * k, k > 0 ? 3 : 0); }
      if (head - 18 > 760) { R.t = -1; R.done = true; R.called = false; live.stage.done('train'); }
    }
    var size = new T.Vector2();
    return {
      strike: strike, shoot: function () { shot.next = 0; }, train: function () { train.done = false; train.wait = 0; train.called = true; },   // (for a scene, or a proof)
      step: function (dt, t) {
        var c = v.camera; group.position.copy(c.position); v.renderer.getDrawingBufferSize(size); px.value = Math.abs(c.projectionMatrix.elements[5]) * size.y / 2 / C.F;
        stars(t); moon(t); shooting(dt); lightning(dt); windows(dt); beacons(t); traffic(dt); lastTrain(dt); pa.needsUpdate = la.needsUpdate = true; dots.visible = on;
      },
      show: function (yes) { on = yes; if (yes) return; dots.visible = streak.visible = false; for (var i = 0; i < 1024; i++) { far.town[i * 4] = 255; W[i].k = 1; } for (i = 0; i < 32; i++) far.star[i * 4] = 85; U.tOn.value.needsUpdate = U.tStar.value.needsUpdate = true; U.uMoon.value.set(0, 0, 1, 0); U.uMoonT.value.set(1, 1, 1); U.uFlash.value.set(0, 0, 0); }
    };
  };
})();
