/* The street's cameras: the monitor's picture (panels.js has the monitor itself), from real cameras in the 3D street, one at a time, 12 pictures a
   second while it is open and none when it is closed. Rendered small, read back, graded as the site grades its feed (a little washed and
   green; after dark the infrared's grey), drawn at a sensor's pixels. */
(function () {
  'use strict';
  var T = window.THREE, K = SECRETS;
  // [x, height, ahead] of the camera, what it looks at, how wide (degrees): the entrance arch behind us, the facade across from the ramen
  // stall, the stall's own, the arch again (the Center, Fuji)
  var CAMS = [
    { at: [.3, 5.4, -1], to: [-.3, .2, 31], w: 25 }, { at: [-.4, 5.4, -1], to: [-.3, 2.3, 48], w: 14 }, { at: [-4.75, 2.85, 10.9], to: [5, 1.55, 9], w: 42 },
    { at: [4.15, 2.75, 10.4], to: [-5.4, 1.5, 11.1], w: 50 }, { at: [.3, 5.4, -1], to: [4.9, 2.5, 23.5], w: 21 }, { at: [0, 5.4, -1], to: [-12.5, 46, 120], w: 27 }
  ];
  SECRETS.cameras = function (S) {
    var v = S.viewer, live = S.live, cam = null, rt = null, buf = null, out = null, hide = [], C = { n: 0, ms: 0 }, L = new T.Vector3();
    C.ir = function () { var s = live.clock.sky, x = K.clamp((s.n - .12) / .33, 0, 1); return x * x * (3 - 2 * x) * s.dayL; };
    C.feed = function (M, t, paint) {
      var t0 = performance.now(), d = CAMS[M.cam % 6], ks = M.ks = Math.max(2, Math.round(M.W / 200)), sw = Math.ceil(M.W / ks), sh = Math.ceil(M.H / ks), w = sw * 2, h = sh * 2, gl = v.renderer, i, j, p;
      M.at = [0, 0]; M.k = ks;
      if (!cam) {
        cam = new T.PerspectiveCamera(30, 4 / 3, .1, 14000);
        v.scene.traverse(function (o) { if (o.isMesh && (/^sol/.test(o.name) || o.material.name === 'halo')) hide.push(o); });
        if (live.far) [live.far.card, live.far.sky].forEach(function (o) { if (o) hide.push(o); });      // (drawn for the painting's own place)
      }
      if (!rt || rt.width !== w || rt.height !== h) { if (rt) rt.dispose(); rt = new T.WebGLRenderTarget(w, h, { minFilter: T.LinearFilter, magFilter: T.LinearFilter, stencilBuffer: false }); rt.texture.encoding = gl.outputEncoding; buf = new Uint8Array(w * h * 4); }
      if (M.src.width !== sw || M.src.height !== sh) { M.src.width = sw; M.src.height = sh; M.img = M.sg.createImageData(sw, sh); }
      cam.aspect = M.W / M.H; cam.fov = 2 * Math.atan(Math.tan(d.w * Math.PI / 360) / cam.aspect) * 180 / Math.PI; cam.updateProjectionMatrix();
      cam.position.set(d.at[0], d.at[1], -d.at[2]); cam.lookAt(L.set(d.to[0], d.to[1], -d.to[2])); cam.updateMatrixWorld();
      var was = hide.map(function (o) { var x = o.visible; o.visible = false; return x; }), R = gl.getRenderTarget(), round = live.far && live.far.round, rp = round && round.position.clone();
      if (round) { round.position.copy(cam.position); round.updateMatrixWorld(); }
      gl.setRenderTarget(rt); gl.render(v.scene, cam); gl.readRenderTargetPixels(rt, 0, 0, w, h, buf); gl.setRenderTarget(R);
      if (round) round.position.copy(rp); hide.forEach(function (o, i) { o.visible = was[i]; });
      var D = M.img.data, ir = C.ir() * (S.power.on ? S.power.arcade() : 1), far = M.cam === 1 || M.cam === 5;
      for (j = 0; j < sh; j++) for (i = 0, p = j * sw * 4; i < sw; i++, p += 4) {
        var a = ((h - 1 - 2 * j) * w + 2 * i) * 4, b = a - w * 4, r = (buf[a] + buf[a + 4] + buf[b] + buf[b + 4]) / 4, g = (buf[a + 1] + buf[a + 5] + buf[b + 1] + buf[b + 5]) / 4, q = (buf[a + 2] + buf[a + 6] + buf[b + 2] + buf[b + 6]) / 4, l = .3 * r + .59 * g + .11 * q;
        var cr = 6 + (l + (r - l) * .78) * 1.06, cg = 8 + (l + (g - l) * .78) * 1.1, cb = 6 + (l + (q - l) * .78) * 1.02;
        if (ir > 0) { var x = far ? Math.max(0, Math.min(255, l * 1.35 - 6)) : Math.min(255, 14 + l * 1.7); cr += (x * .93 - cr) * ir; cg += (x - cg) * ir; cb += (x * .9 - cb) * ir; }
        D[p] = cr; D[p + 1] = cg; D[p + 2] = cb; D[p + 3] = 255;
      }
      M.sg.putImageData(M.img, 0, 0); C.n++; paint(); C.ms = performance.now() - t0;
    };
    return C;
  };
})();
