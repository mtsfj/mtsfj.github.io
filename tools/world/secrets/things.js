/* The things of the street that answer: the arcade's machines, its little display and its screens that boot, the drinks machines and the drink's
   dip of the head, the card in its showcase, the plaque's words, the dome camera under the arcade's eave, the cherry tree that shakes, the
   study's and the Center's computers, the switch box. Each in metres where the built street has it, with its place to stand. */
(function () {
  'use strict';
  var T = window.THREE, K = SECRETS;

  // ---- pictures drawn on the arcade's screens: one canvas each way, asked by the site's own code (panels.js) before all else
  SECRETS.glass = function () {
    var c = document.createElement('canvas'), b = document.createElement('canvas'), G = { fuse: { cv: c, w: 18, h: 12, g: c.getContext('2d') }, boot: { cv: b, list: [], until: 4.2 } };
    c.width = 18; c.height = 12;                                                  // (wide enough for FUSE whole, as the site's display would have it)
    var n = 8, w = 24, h = 32, g; b.width = n * w; b.height = h; g = b.getContext('2d'); G.boot.n = n; G.boot.g = g;
    for (var i = 0; i < n; i++) G.boot.list.push([[[i * w, 0], [i * w + w, 0], [i * w + w, h], [i * w, h]], ['#7fe0d8', '#e890d8'][i % 2]]);
    G.boot.quad = function (q, ua, ub, va, vb) { ua = ua || 0; ub = ub === undefined ? 1 : ub; va = va || 0; vb = vb === undefined ? 1 : vb; g.fillRect(q[0][0] + Math.round(ua * w), Math.round(va * h), Math.round((ub - ua) * w), Math.max(1, Math.round((vb - va) * h))); };
    // (the site's drawBoot paints on its own canvas, `ag`: here the two canvases share one context, switched)
    return G;
  };

  SECRETS.things = function (S) {
    var v = S.viewer, live = S.live, P = S.panels, R = S.router, calm = live.reduced, O = {}, still = calm;
    var tex = function (u) { var t = new T.TextureLoader().load(u); t.encoding = T.sRGBEncoding; t.anisotropy = 8; return t; };
    function pixels(c) { var t = new T.CanvasTexture(c); t.encoding = T.sRGBEncoding; t.magFilter = t.minFilter = T.NearestFilter; t.generateMipmaps = false; t.flipY = false; return t; }
    function over(m, mat, u0, u1) {                                               // a second skin on a screen of the street, a hair before it (u0..u1: its cell across the picture)
      var g = m.geometry.clone(), a = g.attributes.uv, o; if (u1 !== undefined) { g.setAttribute('uv', a = new T.BufferAttribute(new Float32Array(a.array), 2)); for (var i = 0; i < a.count; i++) a.setX(i, u0 + (u1 - u0) * a.getX(i)); }
      o = new T.Mesh(g, mat); mat.polygonOffset = true; mat.polygonOffsetFactor = -4; mat.polygonOffsetUnits = -40; m.updateWorldMatrix(true, false); m.matrixWorld.decompose(o.position, o.quaternion, o.scale); v.scene.add(o); return o;
    }
    function near(x, a) { var e = v.camera.position; return Math.hypot(e.x - x, e.z + a); }

    // ==== the arcade ====
    var GL = S.glass, fuse = null, boots = [], ft = null, bt = null, tick = 0;
    (function () {
      var m = v.find('screen_fuse'), l = [], f;
      if (m) { ft = pixels(GL.fuse.cv); fuse = over(m, new T.MeshBasicMaterial({ map: ft })); }
      v.info.screens.forEach(function (n) { if (/^screen_(arcade|claw)_\d/.test(n)) { var s = v.find(n); s.updateWorldMatrix(true, false); var b = new T.Box3().setFromObject(s), c = b.getCenter(new T.Vector3()); l.push({ n: n, m: s, c: c, d: Math.hypot(c.x - 7.87, c.z + 11.05), claw: /claw/.test(n) }); } });
      l.sort(function (a, b) { return a.d - b.d; }); bt = pixels(GL.boot.cv); f = new T.MeshBasicMaterial({ map: bt, transparent: true, depthWrite: false });
      l.forEach(function (q, i) { var k = Math.min(GL.boot.n - 1, Math.floor(i * GL.boot.n / l.length)), o = over(q.m, f, k / GL.boot.n, (k + 1) / GL.boot.n); o.visible = false; o.renderOrder = 1; boots.push(o); });
      // each machine: its screen and its body round it. Game 0 the shooter (teal), 1 the sunset drive (pink), by the screen it shows; 3 the claw
      l.forEach(function (q) {
        if (q.claw) return; var k = +q.n.replace(/\D/g, ''), i = k < 8 ? (k % 2 ? 0 : 1) : TEAL.indexOf(k) >= 0 ? 0 : 1, c = q.c, w = .2;
        R.add({ name: 'arcade-' + k, kind: 'arcade', box: [c.x - w, .15, -c.z - w, c.x + w, c.y + .42, -c.z + w], max: 26, through: .5, near: 9, face: k < 8 ? [0, 1] : null, on: lit, act: function (e) { P.arcPlay(k === 3 || k === 7 ? 2 : i, e.pointerType === 'key'); }, at: k < 8 ? [3.4, 6.1, -.98, .02] : [3.5, 6.2, -1.15, -.02] });
      });
      R.add({ name: 'claw', kind: 'arcade', box: [6.24, .15, 10.05, 7.14, 2.45, 10.96], max: 26, through: .8, near: 9, face: null, on: lit, act: function (e) { P.arcPlay(3, e.pointerType === 'key'); }, at: [3.9, 6.5, -.62, .02] });
      R.add({ name: 'fuses', kind: 'fuses', box: [7.76, 1.72, 11, 8, 2.14, 11.14], max: 26, through: .5, near: 8, face: [0, 1], act: function () { P.openFuse(); }, at: [7.75, 10.1, -.1, .36] });
      R.add({ name: 'fuses-grey', kind: 'fuses', box: [4.2, 1.02, 25.62, 4.56, 1.86, 26.1], max: 32, near: 2.6, through: .5, face: [-1, 0], act: function () { P.openFuse(); }, at: [3.2, 24.6, -.68, -.1] });
    })();
    function lit() { return !S.power.on; }                                        // (no game in the dark)
    function screens(dt) {
      var F = P.FZ, on = F.boot >= 0, i; tick -= dt;
      if (on || boots.on) { boots.on = on; GL.boot.g.clearRect(0, 0, GL.boot.cv.width, GL.boot.cv.height); if (on) S.draw(GL.boot.g, P.drawBoot); bt.needsUpdate = true; for (i = 0; i < boots.length; i++) boots[i].visible = on; }
      if (fuse && tick < 0 && near(7.9, 11) < 34) { tick = .08; S.draw(GL.fuse.g, function () { P.drawFuseScreen(S.power.arcade()); }); ft.needsUpdate = true; }
    }

    // ==== the drinks machines: green (quick), amber (two drinks), red (the tough one); the site's prices, its points ====
    var SODA = { speed: [10.87, 11.45], tap: [11.45, 12.04], jugg: [12.04, 12.61] }, VX = -4.68;
    Object.keys(SODA).forEach(function (k) {
      var z = SODA[k]; R.add({ name: 'soda-' + k, kind: 'soda', box: [-5.3, .2, z[0], VX, 2, z[1]], max: 15, near: 2.4, face: [1, 0], on: function () { return P.ZG.drink < 0; },
        act: function () { var q = P.PERKS[k]; P.tzSoda((q.x0 + q.x1) / 2); }, at: [-3.5, (z[0] + z[1]) / 2, 1.5, -.04] });
    });
    O.sodaTag = function (k) { var z = SODA[k], m = R.project(VX, 2.02, -(z[0] + z[1]) / 2); return [m.x, m.y]; };
    var dip = { a: 0, h: 0 };
    function drink() {                                                             // the head tips back to drink, and gives a little at each gulp
      var Z = P.ZG, t = Z.drink, a = 0, h = 0, s = function (x) { x = K.clamp(x, 0, 1); return x * x * (3 - 2 * x); };
      if (t >= 0) { var k = s((t - .95) / .4) * (1 - s((t - 2.2) / .45)), b = [1.4, 1.72, 2.02].reduce(function (q, g) { return q + Math.exp(-Math.pow((t - g - .05) / .08, 2)); }, 0); a = .13 * k + .012 * b * k; h = -.018 * b * k; }
      if (a !== dip.a || h !== dip.h) { var was = v.me.pitch; v.me.pitch = K.clamp(was + a - dip.a, -1.35, 1.35); a = dip.a + v.me.pitch - was; v.me.h += h - dip.h; dip.a = a; dip.h = h; }
    }

    // ==== the card in the Center's showcase: a graded card in its plastic case, standing on the counter's shelf ====
    var SLAB = [4.85, 1.16, 25.28];
    (function () {
      var g = new T.Group(), t = tex(live.assets + 'slab_gyarados.webp'), w = .125, h = w * 640 / 372, face = new T.Mesh(new T.PlaneGeometry(w, h), new T.MeshBasicMaterial({ map: t, transparent: true, alphaTest: .3 }));
      var back = new T.Mesh(new T.BoxGeometry(w * 1.05, h * 1.03, .009), new T.MeshBasicMaterial({ color: 0xb8bfd2 })), foot = new T.Mesh(new T.BoxGeometry(w * .8, .012, .05), new T.MeshBasicMaterial({ color: 0x2a2436 }));
      t.image || 0; face.position.z = .006; foot.position.set(0, -h / 2 - .004, .004); g.add(back, face, foot); g.position.set(SLAB[0], SLAB[1], -SLAB[2]); g.rotation.set(-.06, -.95, 0, 'YXZ'); v.scene.add(g); O.slab = { g: g, m: [back.material, face.material, foot.material], c: [new T.Color(0xb8bfd2), new T.Color(0xffffff), new T.Color(0x2a2436)] };
      R.add({ name: 'slab', kind: 'slab', box: [SLAB[0] - .2, SLAB[1] - .22, SLAB[2] - .2, SLAB[0] + .2, SLAB[1] + .22, SLAB[2] + .2], max: 32, near: 2.8, through: 3.5, face: [-1, 1], at: [3.75, 24.62, -1.06, -.27], act: function (ev) { P.showSlab(ev, !card.classList.contains('on')); O.stay(); } });
    })();
    // its picture under a mouse that stays on it, as on the site
    var hov = { t: 0, on: false };
    addEventListener('pointermove', function (e) {
      if (e.pointerType !== 'mouse' || e.buttons || e.timeStamp - hov.t < 90 || S.opened()) return; hov.t = e.timeStamp;
      var l = R.line(e.clientX, e.clientY), on = false, pl = false, k = R.scale(), s = R.get('slab'), q = R.get('plaque');
      if (e.target === v.renderer.domElement) { var h = near(SLAB[0], SLAB[2]) < 9 && K.hit(s.box, l[0], l[1], 12, k), b = near(3.46, 46.4) < 14 && K.hit(q.box, l[0], l[1], 12, k); if (h) on = R.wall(l[0], l[1], h.t) > h.t - 3.5; if (b) pl = R.wall(l[0], l[1], b.t) > b.t - .4; }
      if (on || hov.on) P.showSlab(e, on); if (pl || hov.pl) P.e33Tip(e, pl); hov.on = on; hov.pl = pl; if (on || pl) O.stay();
    });

    // a tip (the card, the plaque) goes with a click elsewhere, Escape, a window that opens, or a step away
    var stood = null, card = document.querySelector('.slab-tip'); O.stay = function () { stood = [v.me.x, v.me.y]; };
    O.hush = function (but) { if (but !== 'slab' && card.classList.contains('on')) P.showSlab(null, false); if (but !== 'plaque' && P.E33.tipOn) P.e33Tip({ clientX: 0, clientY: 0 }, false); hov.on = hov.pl = false; };
    document.addEventListener('keydown', function (e) { if (e.key === 'Escape') O.hush(); });
    function tips() { if (stood && (S.opened() || Math.hypot(v.me.x - stood[0], v.me.y - stood[1]) > .8)) { stood = null; O.hush(); } }

    // ==== the bronze plaque by the end house's door: its words cast in it, in the page's language ====
    var PL = { x: 3.462, y: 2.056, a: 46.43, w: .18, h: .366 }, plate = null, words = '';
    function engrave() {
      var c = plate.cv, g = c.getContext('2d'), W = c.width, H = c.height, en = document.documentElement.lang === 'en', L = en ? ['FOR', 'THOSE WHO', 'COME', 'AFTER'] : ['POUR', 'CEUX QUI', 'VIENDRONT', 'APRÈS'], i, k = g.createLinearGradient(0, 0, W * .6, H);
      k.addColorStop(0, '#a06a35'); k.addColorStop(.4, '#c08a4a'); k.addColorStop(.7, '#9a6531'); k.addColorStop(1, '#74481f'); g.fillStyle = k; g.fillRect(0, 0, W, H);
      var r = LIVE.seeded(33); for (i = 0; i < 2600; i++) { g.fillStyle = r() < .5 ? 'rgba(20,8,10,' + r() * .16 + ')' : 'rgba(255,205,140,' + r() * .1 + ')'; g.fillRect(r() * W, r() * H, 1 + r() * 3, 1 + r() * 2); }
      for (i = 0; i < 26; i++) { g.fillStyle = 'rgba(70,118,104,' + r() * .16 + ')'; g.beginPath(); g.ellipse(r() < .5 ? r() * 24 : W - r() * 24, H * r(), 4 + r() * 12, 8 + r() * 30, 0, 0, 7); g.fill(); }   // (the verdigris of its edges)
      var line = function (o, w, a, b) { g.lineWidth = w; g.strokeStyle = a; g.strokeRect(o, o, W - 2 * o, H - 2 * o); g.strokeStyle = b; g.strokeRect(o + 1.5, o + 1.5, W - 2 * o, H - 2 * o); };
      line(5, 5, 'rgba(255,214,150,.5)', 'rgba(20,8,8,.5)'); line(17, 2, 'rgba(24,10,10,.7)', 'rgba(255,214,150,.35)');
      [[28, 28], [W - 28, 28], [28, H - 28], [W - 28, H - 28]].forEach(function (q) { g.fillStyle = 'rgba(18,8,8,.55)'; g.beginPath(); g.arc(q[0] + 1, q[1] + 2, 7, 0, 7); g.fill(); g.fillStyle = '#c38f50'; g.beginPath(); g.arc(q[0], q[1], 6, 0, 7); g.fill(); g.fillStyle = 'rgba(255,230,180,.7)'; g.fillRect(q[0] - 3, q[1] - 3, 2, 2); });
      var s = 72; g.textAlign = 'center'; g.textBaseline = 'middle'; do { g.font = '600 ' + s + 'px Georgia, "Times New Roman", serif'; s--; } while (Math.max.apply(null, L.map(function (q) { return g.measureText(q).width; })) > W - 52);
      L.forEach(function (q, i) { var y = H / 2 + (i - 1.5) * s * 1.6; g.fillStyle = 'rgba(255,226,172,.85)'; g.fillText(q, W / 2 + 2, y + 2.4); g.fillStyle = '#1d0d0c'; g.fillText(q, W / 2, y); });
      [H * .14, H * .86].forEach(function (y) { g.fillStyle = 'rgba(28,12,12,.8)'; g.fillRect(W / 2 - 44, y, 88, 3); g.fillStyle = 'rgba(255,222,165,.45)'; g.fillRect(W / 2 - 44, y + 3, 88, 1.5); });
      plate.t.needsUpdate = true; words = document.documentElement.lang;
    }
    R.add({ name: 'plaque', kind: 'plaque', box: [PL.x - PL.w / 2, PL.y - PL.h / 2, PL.a - .05, PL.x + PL.w / 2, PL.y + PL.h / 2, PL.a + .05], max: 60, near: 2.6, through: .5, face: [0, 1], at: [3.46, 45.62, 0, .5],
      act: function (ev) { P.e33Tip(ev, ev.pointerType === 'mouse' || !P.E33.tipOn); O.stay(); } });
    function plaque() {
      if (!plate) {
        if (near(PL.x, PL.a) > 22) return; var c = document.createElement('canvas'); c.width = 320; c.height = Math.round(320 * PL.h / PL.w); var t = new T.CanvasTexture(c); t.encoding = T.sRGBEncoding; t.anisotropy = 8;
        plate = { cv: c, t: t, m: new T.Mesh(new T.PlaneGeometry(PL.w, PL.h), new T.MeshBasicMaterial({ map: t, polygonOffset: true, polygonOffsetFactor: -3, polygonOffsetUnits: -30 })) }; plate.m.position.set(PL.x, PL.y, -PL.a); v.scene.add(plate.m);
      }
      if (words !== document.documentElement.lang) engrave();
      var k = .34 + .5 * live.lights.get('lantern9').level; plate.m.material.color.setRGB(k * 1.05, k * .92, k * .85);   // (the lantern by the door lights it)
    }

    // ==== the dome camera under the arcade's eave ====
    (function () {
      var g = new T.Group(), b = function (geo, c, o) { var m = new T.Mesh(geo, new T.MeshBasicMaterial(Object.assign({ color: c }, o || {}))); g.add(m); return m; };
      b(new T.CylinderGeometry(.075, .085, .035, 24), 0x4a4658); b(new T.CylinderGeometry(.087, .083, .02, 24), 0x2b2836).position.y = -.026;
      b(new T.SphereGeometry(.066, 24, 12, 0, 6.2832, Math.PI / 2, Math.PI / 2), 0x0d0b14).position.y = -.034; var s = b(new T.SphereGeometry(.0665, 20, 8, 3.5, .8, 1.8, .55), 0x6e6690, { transparent: true, opacity: .55 }); s.position.y = -.034;
      O.led = b(new T.SphereGeometry(.007, 8, 6), 0xff3b30); O.led.position.set(-.07, -.022, .03); g.position.set(4.42, 3.03, -7.05); v.scene.add(g); O.dome = g;
      R.add({ name: 'cameras', kind: 'dome', box: [4.32, 2.9, 6.95, 4.52, 3.08, 7.15], max: 20, near: 4, face: [-1, 0], through: .4, act: function (e) { P.r6Open(P.R6M.cam < 6 ? P.R6M.cam : 0, e.pointerType === 'key'); }, at: [2.7, 6.3, -1.15, .52] });
    })();

    // ==== the computers, the switch box ====
    R.add({ name: 'pc', kind: 'pc', box: [-8.8, 5.44, 49.4, -7.83, 6.03, 49.65], max: 62, through: 4.2, near: 24, least: 11, face: [0, 1], act: function () { P.openPC(); }, at: [-4.6, 35, .24, .28] });
    R.add({ name: 'center-pc', kind: 'center-pc', box: [4.62, 1.48, 25.2, 5.05, 1.84, 25.4], max: 34, through: 3.8, near: 2.8, face: [-1, 1], act: function () { P.pkOpen(); }, at: [4.05, 24.35, -.66, .02] });
    R.add({ name: 'heal', kind: 'heal', box: [4.55, 1.75, 22.2, 4.72, 2.6, 25.1], max: 30, through: .5, on: function () { return P.found().indexOf('catch') >= 0; }, act: function () { P.cbOpen('heal'); }, at: [2.9, 23.6, -1.4, .1] });
    R.add({ name: 'switch', kind: 'switch', box: [4.66, 1.4, 14.4, 4.86, 1.75, 14.6], max: 18, near: 2.4, face: [0, 1], on: function () { return !!P.eleven(); }, act: function (ev) {
      var m = R.project(4.76, 1.72, -14.5); P.SWB.x = m.x - 4; P.SWB.y = m.y; P.swOpen(); ev.stopPropagation(); }, at: [4.35, 13, -.27, 0] });

    // ==== the cherry tree: now and then one of its boughs shakes, as if something hid in it ====
    var TR = P.TREE, spots = P.CBM.tree.spots, tr = { t: -1, since: 99, cur: -1, tab: null, dur: 0, mats: null, at: new T.Vector4(0, 0, 0, 0), amp: new T.Vector3(), dir: new T.Vector3() }, tbox = [0, 99, 0, 0, 99, 0], U = { uS: { value: tr.at }, uA: { value: tr.amp }, uD: { value: tr.dir } }, petals = null;
    TR.next = 40 + live.random() * 50;
    function crown() { if (!tr.mesh) v.scene.traverse(function (o) { if (o.isMesh && /^tree_cherry/.test(o.name || (o.parent && o.parent.name)) && o.material.name === 'leaves') tr.mesh = o; }); return tr.mesh; }
    function leaves() {                                                            // the leaves near one place follow the site's three springs: the bough, its twigs after it, the clusters last
      tr.mats = []; v.scene.traverse(function (o) { if (o.isMesh && /^tree_cherry/.test(o.name || (o.parent && o.parent.name)) && o.material.name === 'leaves' && tr.mats.indexOf(o.material) < 0) { tr.mats.push(o.material); tr.mesh = o; } });
      tr.mats.forEach(function (m) {
        var was = m.onBeforeCompile, wk = m.customProgramCacheKey();
        m.onBeforeCompile = function (s, r) { was.call(m, s, r); s.uniforms.uS = U.uS; s.uniforms.uA = U.uA; s.uniforms.uD = U.uD;
          s.vertexShader = 'uniform vec4 uS; uniform vec3 uA, uD;\n' + s.vertexShader.replace(/}\s*$/, ' { vec3 sp = (modelMatrix * vec4(transformed, 1.)).xyz, sd = sp - uS.xyz; float sr = length(sd) / uS.w; if (sr < 1. && uS.w > 0.) { float sg = (1. - sr) * (1. - sr) * (1. + 2. * sr), sn = fract(dot(floor(sp * 2.3), vec3(.37, .71, .53))) * 6.283, sq = .3 + .7 * smoothstep(0., .7, sr);\n'
            + ' vec3 so = uD * uA.x + (uD * .5 + vec3(cos(sn), sin(sn), .3)) * uA.y * sq * .8 + vec3(sin(sn * 2.), cos(sn * 3.), .2) * uA.z * sq; gl_Position += projectionMatrix * viewMatrix * vec4(so * sg * .4, 0.); } }\n}'); };
        m.customProgramCacheKey = function () { return wk + 'shake'; }; m.needsUpdate = true;
      });
    }
    var depth = {};
    function spotAt(i) {                                                           // where a spot of the painting is in the built crown
      if (depth[i]) return depth[i]; var s = spots[i], d = K.toward(s[0], s[1]), r = new T.Raycaster(new T.Vector3(0, K.EYE, 0), new T.Vector3(d[0], d[1], d[2]), 1, 120), h = crown() ? r.intersectObject(tr.mesh, true)[0] : null, t = h ? h.distance + .5 : 50;
      return depth[i] = [d[0] * t, K.EYE + d[1] * t, d[2] * t];
    }
    function seen() {                                                              // on a walk: a place of the crown he sees from where he is, before his eyes if he looks at the tree
      var e = v.camera.position.toArray(), j, c, d, n, r, h, w = new T.Vector3(); v.camera.getWorldDirection(w);
      for (j = 0; j < 12; j++) {
        c = [live.random.in(7, 30), live.random.in(11, 27), -live.random.in(40, 66)]; d = [c[0] - e[0], c[1] - e[1], c[2] - e[2]]; n = Math.hypot(d[0], d[1], d[2]); d = [d[0] / n, d[1] / n, d[2] / n];
        if (j < 8 && d[0] * w.x + d[1] * w.y + d[2] * w.z < .8) continue;
        if (R.wall(e, d, n - 12) < 1e8) continue;                                  // (a house before it)
        r = new T.Raycaster(new T.Vector3(e[0], e[1], e[2]), new T.Vector3(d[0], d[1], d[2]), 1, 120); h = r.intersectObject(tr.mesh, true)[0];
        if (h) return [h.point.x, h.point.y, h.point.z];
      } return null;
    }
    O.shake = function (i) {
      if (calm) return; if (!tr.mats) leaves();
      if (i === undefined) do i = live.random.int(spots.length); while (i === tr.cur);
      var q = v.me.draw < .5 && seen() || spotAt(i), s = spots[i], b = live.random() < .5 ? 1 : -1; tr.cur = i; tr.at.set(q[0], q[1], q[2], 2.4); tr.dir.set(-s[3] * b * .95, s[2] * -b * .95, .25).normalize();
      tr.dur = 1.5 + live.random() * 1.5; tr.gust = P.treeGust(tr.dur); tr.tab = P.treeTables(tr.dur, tr.gust); tr.t = 0; tr.since = 99; R.place(R.get('tree'), q[0] - 1.25, q[1] - 1.25, -q[2] - 1.25, q[0] + 1.25, q[1] + 1.25, -q[2] + 1.25); shed(q);
    };
    O.rest = function () { tr.t = -1; tr.since = 99; tr.amp.set(0, 0, 0); tr.at.w = 0; };
    function shed(q) {                                                             // five to seven petals come loose round it, one after the other
      if (!petals) {
        var g = new T.BufferGeometry(); g.setAttribute('position', new T.BufferAttribute(new Float32Array(30), 3)); var c = document.createElement('canvas'), x = c.getContext('2d'); c.width = c.height = 16; x.fillStyle = '#fff'; x.beginPath(); x.ellipse(8, 8, 7, 4.2, .6, 0, 7); x.fill();
        petals = { l: [], p: new T.Points(g, new T.PointsMaterial({ color: 0xe58aae, map: new T.CanvasTexture(c), size: .17, alphaTest: .4, transparent: true })) }; petals.p.frustumCulled = false; v.scene.add(petals.p);
      }
      petals.l = []; var n = 5 + live.random.int(3); for (var i = 0; i < 10; i++) petals.l.push({ t: -.12 - live.random() * tr.dur * .7, on: i < n, x: q[0] + live.random.in(-.8, .8), y: q[1] + live.random.in(-.6, .5), z: q[2] + live.random.in(.2, 1), ph: live.random() * 6, w: 2.6 + live.random() * 1.4 }); petals.p.visible = true;
    }
    function fall(dt) {
      var A = petals.p.geometry.attributes.position, any = false; petals.l.forEach(function (q, i) { q.t += dt; if (!q.on || q.t < 0 || q.y < .2) { A.setXYZ(i, 0, -99, 0); if (q.on && q.t < 0) any = true; return; } any = true; q.y -= 1.15 * dt; q.x -= .7 * dt; A.setXYZ(i, q.x + .22 * Math.sin(q.t * q.w + q.ph), q.y + .07 * Math.sin(q.t * q.w * 2 + q.ph), q.z + .15 * Math.cos(q.t * q.w * .7 + q.ph)); }); A.needsUpdate = true; if (!any) petals.p.visible = false;
    }
    function at(a, s) { if (s <= 0) return 0; var f = s * 240, k = f | 0; return k >= a.length - 1 ? 0 : a[k] + (a[k + 1] - a[k]) * (f - k); }
    function tree(dt) {
      if (calm) return; if (petals && petals.p.visible) fall(dt);
      if (tr.t < 0) { tr.since += dt; if (S.opened()) return; if ((TR.next -= dt) < 0 && v.whole) O.shake(); return; }
      tr.t += dt; var t = tr.t; tr.amp.set(at(tr.tab[0], t), at(tr.tab[1], t - .05), at(tr.tab[2], t - .1));
      if (t >= tr.dur + .35) { tr.t = -1; tr.since = 0; tr.amp.set(0, 0, 0); tr.at.w = 0; TR.next = 40 + live.random() * 50; }
    }
    R.add({ name: 'tree', kind: 'tree', box: tbox, max: 90, through: 6, on: function () { return !P.CBX.on && (calm || tr.t >= 0 || tr.since < .9); }, at: [.5, 27, -.33, .44],
      pick: !calm ? null : function (o, d, px, k) { var b = null; spots.forEach(function (s, i) { var q = spotAt(i), h = K.hit([q[0] - 1.25, q[1] - 1.25, -q[2] - 1.25, q[0] + 1.25, q[1] + 1.25, -q[2] + 1.25], o, d, px, k); if (h) b = h; }); return b; },
      act: function () { P.cbOpen('battle'); } });

    O.step = function (dt) {
      tips(); screens(dt); drink(); plaque(); tree(dt);
      var c = live.lights.get('center').level, k = .1 + .85 * c; if (k !== O.slab.k) { O.slab.k = k; O.slab.m.forEach(function (m, i) { m.color.copy(O.slab.c[i]).multiplyScalar(k); }); }
      if (O.led) O.led.material.color.setRGB(S.power.on ? .1 : still || live.t % 2 < 1.7 ? 1 : .2, .12, .1);
    };
    return O;
  };
  // which cabinets show the shooter (teal) among those off the back row, read from their pictures
  var TEAL = [9, 11, 12, 14, 16];
})();
