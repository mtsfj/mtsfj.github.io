/* The fuses' reward: the street's power goes, then comes back as a wave from the arcade to the far city. Nothing is forced on a light: only its
   `power` is written (live.lights), so all that is baked follows it, walls, ground, halos, screens, rain. Where the wave passes, each light
   catches like a tube and throws a few sparks, and a band of its light runs over the wet road; the arcade's screens boot one after the other. */
(function () {
  'use strict';
  var T = window.THREE, K = SECRETS;
  // where each light is: metres across, ahead, its height (for its sparks; 0: none)
  var PLACE = { lamp: [1.72, 9, 5.6], emblem: [4.1, 21, 4.6], center: [4.6, 23.5, 2.9], center_screen: [4.8, 25.3, 0], dagashi: [-5.4, 12, 2.5], dagashi_sign: [-5.3, 10.3, 2.6], vending: [-4.6, 11.8, 2.2], exit: [5.2, 20.4, 0], dojo: [-5.6, 8.3, 2.4],
    dojo_top: [-5.6, 8.4, 0], kirua: [-5.3, 12, 5.6], b_shop: [4.5, 15.5, 2.4], b_mid: [4.5, 15.5, 0], b_top: [4.5, 15.5, 6], c_top: [4.4, 11.6, 6.4], house9_up: [5, 46.8, 0], house9_room: [4, 46.8, 2.4], house9_hall: [5.6, 46.8, 0], lantern9: [3.75, 46.4, 4.2],
    oden: [-5, 22, 2.6], oden_lantern: [-4.85, 16, 2.6], oden_box: [-5, 22, 4.3], ramen_neon: [4.3, 9, 3.4], ramen_lantern_1: [4.3, 9.7, 2.4], ramen_lantern_2: [4.3, 8, 2.4], ramen: [4.6, 9, 0], balcony: [5.1, 9.2, 5.4], narrow: [4.5, 11.4, 0], arcade: [6.5, 7.5, 0],
    arcade_sign: [4.5, 6.4, 2.9], arcade_room: [7, 8, 0], cabinets: [7.5, 9, 0], screen: [-5.2, 12.2, 3], study: [-7.3, 46.6, 5.8], naru_room: [5.4, 8.3, 0], naru_bath: [6.1, 8.3, 0], roof: [5.9, 11.1, 0] };

  SECRETS.cut = function (S) {
    var v = S.viewer, live = S.live, P = { on: false, u: 0, lights: [], dark: 0 }, far = live.far, calm = live.reduced;
    function ahead(u) { var q = PLACE[u.name] || u.metres; return q || [0, 6.4 + (1456 - u.x) / 902 * 40, 0]; }

    // ---- the band of light on the road, the sparks: built at the first cut
    var band = null, pts = null, spark = [], N = 200, TAIL = 4, C = null;
    function build() {
      var c = document.createElement('canvas'), g = c.getContext('2d'), i, k; c.width = 8; c.height = 128;
      k = g.createLinearGradient(0, 0, 0, 128); [[0, 0], [.3, .05], [.62, .22], [.8, .7], [.87, 1], [.92, .4], [1, 0]].forEach(function (q) { k.addColorStop(q[0], 'rgba(255,255,255,' + q[1] + ')'); });
      g.fillStyle = '#000'; g.fillRect(0, 0, 8, 128); g.fillStyle = k; g.fillRect(0, 0, 8, 128);
      // a ring round the arcade, flat on the ground: its radius runs with the wave (uv.y: across it)
      var n = 72, pos = new Float32Array((n + 1) * 2 * 3), uv = new Float32Array((n + 1) * 2 * 2), ix = [], geo = new T.BufferGeometry();
      for (i = 0; i <= n; i++) { uv[i * 4 + 1] = 0; uv[i * 4 + 3] = 1; if (i < n) ix.push(i * 2, i * 2 + 1, i * 2 + 2, i * 2 + 1, i * 2 + 3, i * 2 + 2); }
      geo.setAttribute('position', new T.BufferAttribute(pos, 3)); geo.setAttribute('uv', new T.BufferAttribute(uv, 2)); geo.setIndex(ix);
      var tex = new T.CanvasTexture(c);
      band = new T.Mesh(geo, new T.ShaderMaterial({ uniforms: { m: { value: tex }, k: { value: 0 } }, transparent: true, depthWrite: false, side: T.DoubleSide, blending: T.CustomBlending, blendSrc: T.OneFactor, blendDst: T.OneFactor,
        vertexShader: 'varying vec2 vU; varying vec3 vW; void main() { vU = uv; vW = position; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }',
        // (the wet road's grain in it, and nothing past the walls)
        fragmentShader: 'varying vec2 vU; varying vec3 vW; uniform sampler2D m; uniform float k; float h(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); } float n(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3. - 2. * f); return mix(mix(h(i), h(i + vec2(1., 0.)), f.x), mix(h(i + vec2(0., 1.)), h(i + vec2(1.)), f.x), f.y); }'
          + 'void main() { float a = texture2D(m, vec2(.5, 1. - vU.y)).r; float road = (1. - smoothstep(4.1, 4.9, abs(vW.x))) * step(vW.z, 4.); if (vW.z < -28.5 && vW.z > -43.) road = 1. - smoothstep(8., 14., abs(vW.x));'
          + ' float g = .6 + .4 * n(vW.xz * vec2(5., 1.7)); float s = pow(n(vW.xz * vec2(3.1, .5) + 7.), 2.); gl_FragColor = vec4(mix(vec3(1., .42, .72), vec3(1., .82, .86), vU.y) * a * k * road * g * (.62 + .6 * s), 0.); }' }));
      band.frustumCulled = false; band.renderOrder = 2; band.visible = false; v.scene.add(band);
      geo = new T.BufferGeometry(); geo.setAttribute('position', new T.BufferAttribute(new Float32Array(N * TAIL * 3).fill(-99), 3)); geo.setAttribute('color', new T.BufferAttribute(new Float32Array(N * TAIL * 3), 3));
      pts = new T.Points(geo, S.sparks(.026, new T.PointsMaterial({ size: 3, vertexColors: true, transparent: true, blending: T.AdditiveBlending, depthWrite: false }), true)); pts.frustumCulled = false; pts.visible = false; pts.renderOrder = 4; v.scene.add(pts);
      for (i = 0; i < N; i++) spark.push({ t: 9, life: 1, x: 0, y: -9, z: 0, vx: 0, vy: 0, vz: 0, c: 0 });
      C = { next: 0 };
    }
    function ring(r, k) {
      var A = band.geometry.attributes.position, a = A.array, n = A.count / 2 - 1, i, q, w = 5.5, r0 = Math.max(0, r - w), cx = K.CUT.AT[0], cz = -K.CUT.AT[1];
      for (i = 0; i <= n; i++) { q = i / n * Math.PI * 2; a[i * 6] = cx + Math.cos(q) * r0; a[i * 6 + 3] = cx + Math.cos(q) * r; a[i * 6 + 2] = cz + Math.sin(q) * r0; a[i * 6 + 5] = cz + Math.sin(q) * r; a[i * 6 + 1] = a[i * 6 + 4] = .17; }
      A.needsUpdate = true; band.material.uniforms.k.value = k; band.visible = k > .004;
    }
    function burst(x, y, z, n) {                                                   // a light that catches: a few sparks fall from it
      for (var i = 0; i < n; i++) { var s = spark[C.next = (C.next + 1) % N], a = Math.random() * 6.283, w = .4 + Math.random() * 1.5; s.t = -Math.random() * .12; s.life = .45 + Math.random() * .6; s.x = x; s.y = y; s.z = z; s.vx = Math.cos(a) * w * .8; s.vz = Math.sin(a) * w * .8; s.vy = .3 + Math.random() * 1.6; s.c = Math.random(); }
    }
    function fly(dt) {
      var a = pts.geometry.attributes.position, c = pts.geometry.attributes.color, any = false, i, j;
      for (i = 0; i < N; i++) { var s = spark[i]; if (s.t > s.life) { for (j = 0; j < TAIL; j++) a.array[(i * TAIL + j) * 3 + 1] = -99; continue; }
        any = true; s.t += dt; if (s.t < 0) continue; s.vy -= 6.5 * dt; s.x += s.vx * dt; s.y += s.vy * dt; s.z += s.vz * dt; if (s.y < .17) { s.y = .17; s.vy *= -.35; s.vx *= .6; s.vz *= .6; }
        var k = Math.max(0, 1 - s.t / s.life), h = Math.min(1, k * 1.6); for (j = 0; j < TAIL; j++) { var q = h * (1 - j * .24), l = j * .016; a.setXYZ(i * TAIL + j, s.x - s.vx * l, s.y - s.vy * l, s.z - s.vz * l); c.setXYZ(i * TAIL + j, q, q * (.34 + .42 * k), q * (.08 + .4 * k * k)); } }   // (each with its short tail, orange as it cools)
      a.needsUpdate = c.needsUpdate = true; pts.visible = any; return any;
    }

    P.cut = function () {
      if (calm || P.on) return; if (!band) build();
      P.on = true; P.u = 0; P.shot = false; P.boot = false;
      P.lights = live.lights.list.map(function (u, i) { var q = ahead(u); return { u: u, at: K.reach(q[0], q[1]), q: q, seed: u.name === 'arcade' ? 0 : i, lit: false }; });
      P.lights.forEach(function (e) { if (/^(arcade|arcade_sign|cabinets|arcade_room)$/.test(e.u.name)) e.at = K.CUT.W0; });   // (the arcade itself: first)
      P.fars = far ? far.pow : 1;
    };
    P.step = function (dt) {
      if (!P.on) { if (pts && pts.visible) fly(dt); return; }
      var u = P.u += dt, L = P.lights, i, e;
      for (i = 0; i < L.length; i++) { e = L[i]; e.u.power = K.power(u, e.at, e.seed); if (!e.lit && u >= e.at) { e.lit = true; if (e.q[2]) burst(e.q[0], e.q[2], -e.q[1], live.lite ? 4 : 8); } }
      if (far) far.pow = K.city(u);
      var r = (u - K.CUT.W0) * K.CUT.V + 1.5; ring(Math.max(0, r), u < K.CUT.W0 ? 0 : .85 * Math.min(1, (u - K.CUT.W0) * 5) * (1 - K.clamp((r - 44) / 14, 0, 1)));
      if (!P.boot && u > K.CUT.W0 + .4) { P.boot = true; S.panels.FZ.boot = 0; S.panels.FZ.state = 'boot'; }   // (the room lit: its screens boot)
      if (!P.shot && u > 3) { P.shot = true; S.show.shell(); }                     // (the gold shell, silent, behind the cherry tree)
      fly(dt);
      if (u > K.CUT.END) P.end();
    };
    P.end = function () { P.on = false; if (band) band.visible = false; for (var i = 0; i < P.lights.length; i++) P.lights[i].u.power = 1; if (far) far.pow = 1; };
    // the arcade's power, for its little display
    P.arcade = function () { return P.on ? Math.min(1, K.power(P.u, K.CUT.W0, 0)) : 1; };
    return P;
  };
})();
