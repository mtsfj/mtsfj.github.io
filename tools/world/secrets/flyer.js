/* The flyer: now and then a real sheet of paper flutters down a few steps before the walker, swinging and turning as paper does, and lies on
   the wet ground a while; a click on it and the wind takes it off, and its show goes up in the sky. Calm version: it lies on the road, where
   the painting has it. Built when it first falls. */
(function () {
  'use strict';
  var T = window.THREE, K = SECRETS, W0 = .36, H0 = .554;                         // (the sheet, metres: the flyer's own shape)
  SECRETS.flyer = function (S) {
    var v = S.viewer, live = S.live, P = S.panels, e = v.camera.position, calm = live.reduced, mesh = null, U = { uBend: { value: new T.Vector2() }, uWet: { value: 0 } };
    var F = { on: false, t: 0, caught: -1, down: -1, next: 20 + live.random() * 40, x: 0, z: 0, y: 0, ph: 0, fade: 1, drift: 0, floor: 0 }, box = [0, -9, 0, 0, -9, 0], tone = new T.Color();
    function build(geo) {
      var t = new T.TextureLoader().load(live.assets + 'om_flyer.webp'); t.encoding = T.sRGBEncoding; t.anisotropy = 4;
      var m = new T.MeshBasicMaterial({ map: t, side: T.DoubleSide, transparent: true });
      m.onBeforeCompile = function (s) {
        s.uniforms.uBend = U.uBend; s.uniforms.uWet = U.uWet;
        s.vertexShader = 'uniform vec2 uBend; varying float vL;\n' + s.vertexShader.replace('#include <begin_vertex>', '#include <begin_vertex>\n vec2 q = transformed.xy * vec2(' + (2 / W0).toFixed(3) + ', ' + (2 / H0).toFixed(3) + '); transformed.z += uBend.x * (q.y * q.y - .4) + uBend.y * q.x * q.y; vL = 1. + 2.2 * uBend.x * q.y + 1.6 * uBend.y * q.x;');
        s.fragmentShader = 'uniform float uWet; varying float vL;\n' + s.fragmentShader.replace('#include <map_fragment>', '#include <map_fragment>\n if (!gl_FrontFacing) diffuseColor.rgb = mix(vec3(.62, .6, .58), diffuseColor.rgb, .1); diffuseColor.rgb *= clamp(vL, .5, 1.5) * mix(1., .6, uWet);');
      };
      mesh = new T.Mesh(geo || new T.PlaneGeometry(W0, H0, 6, 10), m); mesh.renderOrder = 1.5; mesh.visible = false; v.scene.add(mesh); mesh.rotation.order = 'YXZ';
    }
    function light() { var s = live.clock.sky, d = .30 + .38 * s.day + .18 * s.dw; mesh.material.color.copy(tone.setRGB(d * 1.02, d * .92, d * 1.02)); }
    function ground(x, z) { var h = v.cell(x, -z); return h; }
    function start() {                                                            // a place 1.7 to 2.6 m before the walker, open to the sky
      var y = v.me.yaw, i, a, d, x, z, h;
      for (i = 0; i < 10; i++) {
        a = y + live.random.in(-.34, .34); d = live.random.in(1.8, 2.7); x = e.x - Math.sin(a) * d; z = e.z - Math.cos(a) * d; h = ground(x, z);
        if (h !== null && !(S.roof && S.roof(x, z) > h + 1)) break; h = null;
      }
      if (h === null || h === undefined) return false;
      if (!live.stage.ask('flyer', 6, { area: [[x - .9, -z - .9, x + .9, -z + .9]] })) return false;
      if (!mesh) build(); light();
      F.on = true; F.t = 0; F.caught = F.down = -1; F.x = x; F.z = z; F.floor = h; F.ph = live.random() * 6; F.fade = 1; F.drift = 0; F.spin = live.random.in(-.5, .5); F.yaw = y; U.uWet.value = 0; pose(0); mesh.visible = true; return true;
    }
    function pose(dt) {
      var t = F.t, high = Math.min(3.5, e.y - F.floor + 1.9), s = Math.sin(t * 2.1 + F.ph), w = live.wind.k;
      F.drift += (live.wind.x || 0) * .05 * dt;
      var y = F.floor + high - high * t / 4.2 + .1 * Math.cos(2 * (t * 2.1 + F.ph)), side = s * .34, c = Math.cos(F.yaw), n = Math.sin(F.yaw);
      y = Math.max(F.floor + .02, y);
      mesh.position.set(F.x + F.drift + side * c, y, F.z - side * n);
      mesh.rotation.set(-.55 + .5 * Math.cos(t * 2.1 + F.ph) + .2 * w, F.yaw + F.spin * Math.sin(t * .8), -.62 * Math.cos(t * 2.1 + F.ph) * .6);
      U.uBend.value.set(.045 * Math.sin(t * 2.1 + F.ph + .8) + .03, .03 * Math.sin(t * 3.3 + F.ph));
      return y <= F.floor + .03;
    }
    F.start = start; F.now = function () { return mesh; };
    F.take = function () {
      P.foundSecret('om');
      if (calm) { S.show.aim(); P.omStatic(); return; }
      if (!F.on || F.caught >= 0) return; F.caught = 0; F.from = mesh.position.clone(); F.rot = mesh.rotation.clone(); S.show.aim(); P.startOM();
    };
    F.step = function (dt) {
      if (calm) { if (mesh) light(); return; }
      if (!F.on) { if (S.opened()) return; F.next = live.stage.due('flyer', F.next); F.next -= dt; if (F.next < 0 && !start()) F.next = 3 + live.random() * 4; return; }
      F.t += dt; light();
      if (F.caught >= 0) {                                                        // caught: a little tug, then the wind takes it up and off to the left
        F.caught += dt; var k = Math.max(0, F.caught - .3) / 1.1, c = Math.cos(F.yaw), n = Math.sin(F.yaw); U.uWet.value *= .97;
        mesh.position.set(F.from.x + (-4.5 * k * k) * c - 1.5 * k * k * n, F.from.y + .5 * k + 3.4 * k * k, F.from.z + 4.5 * k * k * n - 1.5 * k * k * c);
        mesh.rotation.set(F.rot.x + 2.4 * k, F.rot.y + 1.2 * k, F.rot.z + 3.2 * k * k); U.uBend.value.set(.05 + .04 * Math.sin(F.caught * 19), .05 * Math.sin(F.caught * 13)); mesh.material.opacity = 1 - K.clamp((k - .8) / .3, 0, 1);
        if (k >= 1.1) stop(); return;
      }
      if (F.down < 0) { if (pose(dt)) { F.down = 0; F.rot = mesh.rotation.clone(); live.stage.done('flyer'); } }
      else {                                                                       // down: it settles flat, drinks the rain, and after a while the next gust has it
        F.down += dt; var q = Math.min(1, F.down / .5); q = q * q * (3 - 2 * q); mesh.rotation.x = F.rot.x + (-Math.PI / 2 - F.rot.x) * q; mesh.rotation.z = F.rot.z * (1 - q); mesh.position.y = F.floor + .03 - .012 * q;
        U.uBend.value.multiplyScalar(Math.exp(-dt * 5)); U.uWet.value = Math.min(1, F.down / 6);
        if (F.down > 18) { mesh.material.opacity = Math.max(0, 1 - (F.down - 18) / 1.5); if (F.down > 19.5) stop(); }
      }
    };
    function stop() { F.on = false; F.caught = -1; mesh.visible = false; mesh.material.opacity = 1; F.next = 35 + live.random() * 70; live.stage.done('flyer'); }

    // calm: on the wet road, its four corners where the painting has them
    if (calm) {
      var g = new T.PlaneGeometry(1, 1), A = g.attributes.position, C = [[605.72, 744.02], [663.56, 748.01], [647.41, 732.9], [701.3, 736.22]], x0 = 1e9, x1 = -1e9, z0 = 1e9, z1 = -1e9;
      C.forEach(function (c, i) { var d = K.EYE * K.F / (c[1] - K.CY), x = (c[0] - K.CX) * d / K.F; A.setXYZ(i, x, .014, -d); x0 = Math.min(x0, x); x1 = Math.max(x1, x); z0 = Math.min(z0, d); z1 = Math.max(z1, d); });
      build(g); mesh.material.polygonOffset = true; mesh.material.polygonOffsetFactor = -4; mesh.material.polygonOffsetUnits = -16; U.uWet.value = .8; U.uBend.value.set(0, 0); mesh.visible = true; box = [x0, 0, z0, x1, .05, z1];
    }
    S.router.add({ name: 'flyer', kind: 'flyer', box: box, max: 12, near: 3.4, through: .5, at: [0, 7.6, .1, -.5], on: function () { return calm || (F.on && F.caught < 0); },
      pick: calm ? null : function (o, d, px, k) { var p = mesh.position, r = Math.max(.3, .5); return K.hit([p.x - r, p.y - r * .9, -p.z - r, p.x + r, p.y + r * .9, -p.z + r], o, d, px, k); }, act: function () { if (!calm && !F.on) { F.next = 0; start(); } F.take(); } });
    F.follow = function () { if (!calm && F.on) { var p = mesh.position; box[0] = p.x - .1; box[1] = p.y; box[2] = -p.z - .1; box[3] = p.x + .1; box[4] = p.y + .1; box[5] = -p.z + .1; } };
    return F;
  };
})();
