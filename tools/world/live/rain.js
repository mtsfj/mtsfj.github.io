/* The rain as the 2D street has it, in metres: thin streaks in a box round the walker, slanted by the wind, a little brighter and tinted
   where a lamp is near, warm in the street lamp's cone; rings where it lands; water off the eaves. A picture of the street's roofs taken
   once from above says where it may fall: nothing under a roof, nothing inside a shop. Under reduced motion, none, as on the site.
   Two draws in all: the streaks, and the marks (rings, drips, crowns). */
(function () {
  'use strict';
  var T = window.THREE, C = LIVE;
  // ---- the lamps the water takes its light from: [light, x, height, metres ahead, reach, r, g, b] (16 at most)
  var LAMPS = [['lamp', 1.72, 5.3, 9, 1.6, 1, .88, .76], ['ramen', 4.2, 2, 9, 1.9, 1, .62, .32], ['ramen_neon', 4.3, 3.5, 9, 1.1, 1, .36, .2], ['arcade', 4.2, 1.5, 6.4, 2, 1, .38, .82], ['arcade_sign', 4.3, 2.8, 6.3, .9, 1, .85, .5],
    ['dagashi', -4.9, 1.5, 10, 1.7, 1, .7, .42], ['vending', -4.1, 1.2, 12, 1.6, 1, .74, .66], ['dojo', -5.2, 1.4, 8, 1.7, 1, .66, .32], ['oden', -4.5, 1.7, 21, 2.6, 1, .5, .3], ['center', 3.6, 2, 23.5, 2.2, 1, .8, .74],
    ['emblem', 3.9, 4.5, 21, 1, .95, .8, .9], ['balcony', 5, 6, 9, 1.5, 1, .76, .46], ['screen', -4.9, 3, 12.2, 1.4, .72, .84, 1], ['house9_hall', 6.4, 1.8, 45, 2, 1, .6, .5], ['study', -7.4, 5.8, 46, 2, 1, .74, .5], ['b_shop', 4.2, 1.7, 16, 1.5, .95, .85, .8]];
  // ---- the eaves (metres; measured on the built ones from the painted lips): st: thin trickles [x, y, z, drops a second], bu: where a
  // few drops let go now and then, every bi seconds; rr: how many of them leave a ring, k: their light; to: where it ends when not on the ground
  var EAVES = [
    { bi: [1.4, 4.5], rr: .8, k: .85, st: [[3.84, 3.03, -25.4, 14], [3.84, 3.03, -21.45, 16]], bu: [[3.84, 3.03, -25], [3.84, 3.03, -22]] },                         // the Center's awning
    { bi: [1.8, 5], rr: .9, k: .9, st: [[-4.91, 3.04, -23.9, 20]], bu: [[-4.91, 3.04, -23.5], [-4.91, 3.04, -20.4]] },                                            // the oden's eave
    { bi: [3, 9], rr: .35, k: .55, st: [[4.64, 3.86, -45.6, 5.9], [5.07, 3.86, -45.6, 10], [5.54, 3.86, -45.6, 6], [5.97, 3.86, -45.6, 8.4], [6.45, 3.86, -45.6, 5.5], [7.3, 3.86, -45.6, 8.8], [7.78, 3.86, -45.6, 5.8]], bu: [] },   // the far house's pent roof
    { bi: [1.5, 4.5], rr: .45, k: 1, st: [[-4.43, 2.06, -10.8, 18], [-4.43, 2.06, -11.05, 6.4], [-4.43, 2.06, -11.49, 8.6], [-4.43, 2.06, -11.92, 9.7], [-4.43, 2.06, -12.28, 7], [-4.43, 2.06, -12.79, 8.2], [-4.43, 2.06, -13.23, 6], [-4.43, 2.06, -13.46, 15]],
      bu: [[-4.43, 2.06, -10.9], [-4.43, 2.06, -13]] },                                                                                                          // the drinks corner's canopy
    { bi: [3, 8], rr: 0, k: .8, st: [], bu: [[-4.68, 6.44, -13.72], [-4.7, 6.44, -13.7]], to: 2.6 },                                                              // the gutter under the roof's hero, on the low roof
    { bi: [2, 6], rr: 0, k: .75, st: [], bu: [[4.6, 5.98, -9.64], [4.6, 5.98, -8.37]], to: 4.9 }];                                                                // the slab over the balcony, on its rail
  var MAP = { x0: -42, x1: 42, z0: -60, z1: 40, w: 512, h: 1024, top: 16 };   // (the street, what goes on behind the painting's place, the crossing's two arms)
  // ---- the light on a drop, and where a roof is: shared by both shaders
  var LIT = 'uniform vec4 uP[16]; uniform vec3 uC[16]; uniform vec4 uCone; uniform float uAmb; uniform sampler2D tRoof;\n'
    + 'float roofAt(vec2 p) { vec2 u = vec2((p.x - (' + MAP.x0.toFixed(1) + ')) / ' + (MAP.x1 - MAP.x0).toFixed(1) + ', (' + MAP.z1.toFixed(1) + ' - p.y) / ' + (MAP.z1 - MAP.z0).toFixed(1) + '); if (u.x < 0. || u.y < 0. || u.x > 1. || u.y > 1.) return -1.; vec2 c = texture2D(tRoof, u).rg; return (c.r + c.g / 255.) * ' + MAP.top.toFixed(1) + '; }\n'
    + 'vec3 litAt(vec3 p) { vec3 s = vec3(0.); for (int i = 0; i < 16; i++) { vec3 d = p - uP[i].xyz; s += uC[i] * exp(-dot(d, d) * uP[i].w); } return s; }\n'
    + 'float coneAt(vec3 p) { float h = uCone.y - p.y; if (h < 0.) return 0.; float s = clamp((length(p.xz - uCone.xz) / (.197 + .3 * h) - .6) / .7, 0., 1.); return (1. - s * s * (3. - 2. * s)) / (1. + h / 4.88) * uCone.w; }\n';
  var RAIN_VS = 'attribute vec2 aQ; attribute vec4 aD; attribute vec2 aE; varying vec3 vC; varying float vT;\n' + LIT                    // (aD: its place in the box, 0..1, and its speed; aE: its length, its depth's draw)
    + 'uniform vec3 uAt, uBox; uniform vec2 uPh, uV, uPx; uniform float uStretch, uGain;\n'
    + 'void main() { float f = aD.w; vec3 o = uAt - uBox * .5, b = aD.xyz * uBox; vec3 p = o + mod(b + vec3(uPh.x * f, -uPh.y * f, 0.) - o, uBox);\n'
    + ' vec3 ax = normalize(vec3(uV.x, -uV.y, 0.)); float len = aE.x * uStretch; vec3 q = p - ax * len * aQ.y; vec4 m = viewMatrix * vec4(p, 1.); float z = -m.z, r = length((p - uAt).xz) / (uBox.x * .5);\n'
    + ' gl_Position = vec4(2., 2., 2., 1.); vC = vec3(0.); vT = aQ.y; if (z < .6 || r > 1. || p.y < roofAt(p.xz) + .02) return;\n'
    + ' vec3 side = normalize(cross(ax, q - cameraPosition)); float w = max(uPx.x, uPx.y) * max(z, 2.5); q += side * (aQ.x - .5) * w;\n'     // (one pixel of the painting wide, at any distance)
    + ' vec3 L = litAt(p); float c = coneAt(p), l = max(max(L.r, max(L.g, L.b)), uAmb), k = smoothstep(.08, .85, l), far = smoothstep(5., 13., z);\n'
    + ' vec3 t = mix(vec3(1.), (L + uAmb * vec3(.95, .9, 1.)) / max(l, .1), .6 * k); float a = mix(mix(.24, .15, far), mix(.55, .34, far), k) * uGain;\n'
    + ' a *= smoothstep(1.2, 3.2, z) * (1. - smoothstep(.72, 1., r)) * min(1., uPx.x / w * max(z, 2.5));\n'
    + ' vC = vec3(.85, .82, 1.) * t * a + vec3(1., .88, .76) * .15 * c; gl_Position = projectionMatrix * viewMatrix * vec4(q, 1.); }';
  var RAIN_FS = 'varying vec3 vC; varying float vT; void main() { float s = vT < .45 ? 1. : vT < .72 ? .66 : .33; gl_FragColor = vec4(vC * s, 0.); }';   // (its tail in steps)
  // ---- the marks: aA the place (and for a drop where it lands), aB birth, run, hang, drift; aF kind (0 a drop, 1 a ring, 2 a spark), light, its depth's size, side
  var MARK_VS = 'attribute vec2 aQ; attribute vec4 aA, aB, aF; varying vec4 vC; varying vec2 vQ; varying float vK;\n' + LIT + 'uniform float uT; uniform vec2 uPx;\n'
    + 'void main() { float age = uT - aB.x, b = 0.; vec3 p = aA.xyz; vec2 s = vec2(1.); gl_Position = vec4(2., 2., 2., 1.); vC = vec4(0.); vQ = aQ * 2. - 1.; vK = aF.x;\n'
    + ' if (age < 0.) return; vec3 X = vec3(viewMatrix[0][0], viewMatrix[1][0], viewMatrix[2][0]), Y = vec3(0., 1., 0.); float h = 0.;\n'
    + ' if (aF.x < .5) { float fall = max(aA.y - aA.w, .05), tl = sqrt(2. * fall / 9.81), f = age - aB.y - aB.z;\n'
    + '  if (age < aB.y) { float u = age / aB.y; p.y += .08 * (1. - u * u); b = .4 * smoothstep(0., .3, u); }\n'                            // (a bead runs down to the lip, hangs, swells, falls)
    + '  else if (f < 0.) { float u = (age - aB.y) / max(aB.z, .001); b = .3 + .7 * u * u; h = .01 * u; }\n'
    + '  else if (f < tl) { float y = 4.905 * f * f; p.y -= y; p.x += aB.w * f; b = .9 * (1. - .35 * y / fall); h = min(.05, .0045 * 9.81 * f); }\n'
    + '  else if (f < tl + .09) { p = vec3(p.x + aB.w * tl, aA.w + .02, p.z); b = .8 * (1. - (f - tl) / .09); h = .012; } else return; }\n'
    + ' else if (aF.x < 1.5) { if (age > 1.1) return; float k = age / 1.1; b = (1. - k) * (1. - .55 * k); float R = .0041 * (4. + 14. * k); p += vec3(vQ.x, 0., vQ.y) * R * 1.25; }\n'
    + ' else { if (age > .12) return; float k = age / .12; b = 1. - k; p += vec3(aF.w * .02 * (1. + k), .012 * (1. + k), 0.); }\n'
    + ' vec4 m = viewMatrix * vec4(p, 1.); float z = -m.z, w = max(uPx.x, uPx.y) * z; if (z < .15) return;\n'
    + ' if (aF.x < .5 || aF.x > 1.5) p += X * (aQ.x - .5) * max(w, .0035) + Y * (aQ.y - .5) * (max(w, .0035) + h);\n'
    + ' vec3 L = litAt(p) + uAmb * vec3(.5, .46, .6);\n'
    + ' if (aF.x > .5 && aF.x < 1.5) vC = vec4(vec3(.81, .77, 1.) * b * aF.y * (.5 + dot(L, vec3(.3, .59, .11))), 1.); else vC = vec4(min(vec3(1.), .08 + 1.5 * L) * b * aF.y * mix(1., uPx.x / uPx.y, step(uPx.x, uPx.y)), 1.);\n'
    + ' vC.rgb *= 1. - smoothstep(26., 48., z) * step(.5, aF.x); gl_Position = projectionMatrix * viewMatrix * vec4(p, 1.); }';
  var MARK_FS = 'varying vec4 vC; varying vec2 vQ; varying float vK; void main() { float a = 1.; if (vK > .5 && vK < 1.5) { float r = length(vQ) * 1.25, w = max(fwidth(r), .02); a = clamp(1.3 - abs(r - 1.) / w, 0., 1.); } gl_FragColor = vec4(vC.rgb * a, 0.); }';

  LIVE.rain = function (live, v) {
    var rnd = live.random, bag = live.bag, still = live.reduced, wind = live.wind, rain = live.rain, clk = live.clock, lite = live.lite, N = lite ? 1600 : 3200, M = lite ? 96 : 192, i;
    if (still) return { step: function () { }, show: function () { } };
    // ---- the roofs, seen once from above: the height of what stands over each place (the trees let it through: it drips from leaf to leaf)
    var roof = new T.WebGLRenderTarget(MAP.w, MAP.h, { minFilter: T.NearestFilter, magFilter: T.NearestFilter, generateMipmaps: false }), high = null;
    function look() {
      var cam = new T.OrthographicCamera(MAP.x0, MAP.x1, -MAP.z0, -MAP.z1, 0, MAP.top + 3), gl = v.renderer, hid = [], bg = v.scene.background, raw = new Uint8Array(MAP.w * MAP.h * 4);
      var m = new T.ShaderMaterial({ side: T.DoubleSide, vertexShader: 'varying float vH; void main() { vec4 w = modelMatrix * vec4(position, 1.); vH = w.y; gl_Position = projectionMatrix * viewMatrix * w; }',
        fragmentShader: 'varying float vH; void main() { float h = clamp(vH / ' + MAP.top.toFixed(1) + ', 0., .9999) * 255.; gl_FragColor = vec4(floor(h) / 255., fract(h), 0., 1.); }' });
      cam.position.set(0, MAP.top, 0); cam.rotation.set(-Math.PI / 2, 0, 0); cam.updateMatrixWorld();   // (the picture's up is ahead)
      v.scene.traverse(function (o) { if ((o.isMesh || o.isSprite || o.isPoints) && o.visible && (!o.isMesh || !o.geometry.attributes.position || /^tree_|^figure|^char_/.test(o.name) || o.isInstancedMesh || o.geometry.isInstancedBufferGeometry || !o.material.isMeshBasicMaterial || /halo|glass/.test(o.material.name) || o.renderOrder < -.4 || o.renderOrder >= 2)) { o.visible = false; hid.push(o); } });
      (v.people || []).forEach(function (p) { [p.at, p.shade].forEach(function (o) { if (o.visible) { o.visible = false; hid.push(o); } }); });
      var col = gl.getClearColor(new T.Color()).clone(), al = gl.getClearAlpha();
      v.scene.background = null; v.scene.overrideMaterial = m; gl.setRenderTarget(roof); gl.setClearColor(0, 0); gl.clear(); gl.render(v.scene, cam); gl.readRenderTargetPixels(roof, 0, 0, MAP.w, MAP.h, raw);
      gl.setRenderTarget(null); gl.setClearColor(col, al); v.scene.overrideMaterial = null; v.scene.background = bg; hid.forEach(function (o) { o.visible = true; }); m.dispose();
      high = new Float32Array(MAP.w * MAP.h); for (var k = 0; k < high.length; k++) high[k] = (raw[k * 4] + raw[k * 4 + 1] / 255) / 255 * MAP.top;
      U.tRoof.value = roof.texture;
    }
    function over(x, z) {                                                          // the height of what is over, or is, this place
      if (!high) return 99; var a = Math.floor((x - MAP.x0) / (MAP.x1 - MAP.x0) * MAP.w), b = Math.floor((MAP.z1 - z) / (MAP.z1 - MAP.z0) * MAP.h); return a < 0 || b < 0 || a >= MAP.w || b >= MAP.h ? 99 : high[b * MAP.w + a];
    }
    var U = { uP: { value: [] }, uC: { value: [] }, uCone: { value: new T.Vector4(1.717, 5.6, -9, 0) }, uAmb: { value: .45 }, tRoof: { value: roof.texture }, uPx: { value: new T.Vector2() } };
    for (i = 0; i < 16; i++) { var l = LAMPS[i]; U.uP.value.push(new T.Vector4(l[1], l[2], -l[3], 1 / (l[4] * l[4]))); U.uC.value.push(new T.Vector3()); }
    var add = { transparent: true, depthWrite: false, side: T.DoubleSide, blending: T.CustomBlending, blendEquation: T.AddEquation, blendSrc: T.OneFactor, blendDst: T.OneFactor };
    function quads(n, attrs) {
      var g = new T.InstancedBufferGeometry(); g.setAttribute('position', new T.Float32BufferAttribute(new Float32Array(12), 3)); g.setAttribute('aQ', new T.Float32BufferAttribute([0, 0, 1, 0, 1, 1, 0, 1], 2)); g.setIndex([0, 1, 2, 0, 2, 3]); g.instanceCount = n;
      for (var k in attrs) g.setAttribute(k, attrs[k]); return g;
    }
    function put(g, u, vs, fs, order) { var m = new T.Mesh(g, new T.ShaderMaterial(Object.assign({ uniforms: Object.assign(u, U), vertexShader: vs, fragmentShader: fs, extensions: { derivatives: true } }, add))); m.frustumCulled = false; m.renderOrder = order; m.visible = false; v.add(m); bag.add(function () { v.scene.remove(m); g.dispose(); m.material.dispose(); }); return m; }
    bag.add(function () { roof.dispose(); });
    // ---- the streaks
    var D = new Float32Array(N * 4), E = new Float32Array(N * 2), R = { uAt: { value: new T.Vector3() }, uBox: { value: new T.Vector3(26, 11, 26) }, uPh: { value: new T.Vector2() }, uV: { value: new T.Vector2(-.4, 5) }, uStretch: { value: 1 }, uGain: { value: 1 } };
    for (i = 0; i < N; i++) { D[i * 4] = rnd(); D[i * 4 + 1] = rnd(); D[i * 4 + 2] = rnd(); D[i * 4 + 3] = (18 + rnd.int(5)) / 20; E[i * 2] = .045 + .035 * rnd(); E[i * 2 + 1] = rnd(); }
    var streaks = put(quads(N, { aD: new T.InstancedBufferAttribute(D, 4), aE: new T.InstancedBufferAttribute(E, 2) }), R, RAIN_VS, RAIN_FS, 4);
    // ---- the marks: a pool, the oldest over
    var A = {}, W = { uT: { value: 0 } }, next = 0, dirty = false, now = 0;
    ['aA', 'aB', 'aF'].forEach(function (k) { A[k] = new T.InstancedBufferAttribute(new Float32Array(M * 4), 4); A[k].setUsage(T.DynamicDrawUsage); });
    for (i = 0; i < M; i++) A.aB.array[i * 4] = -1e4;
    var marks = put(quads(M, A), W, MARK_VS, MARK_FS, 4), ends = new Float32Array(M).fill(-1);
    function mark(x, y, z, to, t0, run, hang, drift, kind, k, side, end) {
      for (var j = next, n = 0; ends[j] > now && n < M; n++) j = (j + 1) % M;
      if (n >= M) return; next = (j + 1) % M; ends[j] = end; j *= 4; var a = A.aA.array, b = A.aB.array, f = A.aF.array;
      a[j] = x; a[j + 1] = y; a[j + 2] = z; a[j + 3] = to; b[j] = t0; b[j + 1] = run; b[j + 2] = hang; b[j + 3] = drift; f[j] = kind; f[j + 1] = k; f[j + 2] = 0; f[j + 3] = side; dirty = true;
    }
    function drop(e, p, t0, run, hang, k, ring) {
      var to = e.to || Math.min(.16, Math.max(0, over(p[0] + (p[0] > 0 ? -.1 : .1), p[2]))), tl = Math.sqrt(2 * (p[1] - to) / 9.81), dr = wind.x * .4, land = t0 + run + hang + tl;
      mark(p[0], p[1], p[2], to, t0, run, hang, dr, 0, k * e.k, 0, land + .1);
      if (ring) mark(p[0] + dr * tl, to + .012, p[2], 0, land, 0, 0, 0, 1, .7 * ring, 0, land + 1.1);
    }
    var eaves = EAVES.map(function (e) { return { e: e, next: rnd() * e.bi[1], st: e.st.map(function (p) { return { p: p, lv: .6, to: .6, nt: 0, acc: rnd(), bead: rnd() * 3 }; }) }; }), acc = 0, sp = 0, dir = new T.Vector3();
    function near(z) { return Math.abs(v.camera.position.z - z) < 34; }
    function drips(dt, rk) {
      for (var a = 0; a < eaves.length; a++) {
        var e = eaves[a], d = e.e, p0 = (d.st[0] || d.bu[0]); if (lite && a === 2 || !near(p0[2])) continue;
        for (var j = 0; j < e.st.length; j++) {                                    // a trickle: near continuous, in irregular pulses, and a bead that runs into it
          var s = e.st[j]; if ((s.nt -= dt) < 0) { s.nt = .25 + rnd() * 1.2; var u = rnd(); s.to = u < .12 ? 1.6 : u < .22 ? .08 : .45 + .55 * rnd(); }
          s.lv += (s.to - s.lv) * Math.min(1, 4 * dt); var rate = s.p[3] * rk * s.lv * (lite ? .5 : 1); s.acc += rate * dt;
          while (s.acc >= 1) { s.acc -= .7 + .6 * rnd(); drop(d, s.p, now - rnd() * dt, 0, rnd() * .05, .75 + .25 * rnd(), rnd() < d.rr / Math.max(rate, .5) ? 1 : 0); }
          if ((s.bead -= dt * rk) < 0) { s.bead = 1.2 + rnd() * 3.5; drop(d, s.p, now, .35 + rnd() * .5, .04, 1, 0); }
        }
        if (d.bu.length && (e.next -= dt * rk) < 0) {                               // elsewhere: a bead hangs, swells, lets go, one to three more behind it
          e.next = rnd.in(d.bi[0], d.bi[1]); var f = d.bu[0], g = d.bu[1], w = rnd(), q = [f[0] + (g[0] - f[0]) * w, f[1], f[2] + (g[2] - f[2]) * w], n = 2 + rnd.int(3), run = rnd() < .6 ? .4 + rnd() * .6 : 0, hang = .25 + rnd() * .5;
          for (var i = 0, t0 = now; i < n; i++) { drop(d, q, t0, i ? 0 : run, i ? .02 + rnd() * .08 : hang, i ? .8 : 1, d.rr > 0 && rnd() < .7 ? 1.2 : 0); t0 += (i ? 0 : run + hang) + .07 + rnd() * .17; }
        }
      }
    }
    function rings(dt, rk) {                                                       // where it lands round the walker, more of them before the eyes
      acc += (lite ? 15 : 32) * rk * dt; if (acc < 1) return; v.camera.getWorldDirection(dir); var yaw = Math.atan2(dir.x, -dir.z), c = v.camera.position;
      for (; acc >= 1; acc -= .7 + .6 * rnd()) {
        for (var k = 0; k < 6; k++) { var a = yaw + (rnd() - .5) * 1.5, r = 2.2 + 15 * Math.pow(rnd(), 1.6), x = c.x + Math.sin(a) * r, z = c.z - Math.cos(a) * r, h = over(x, z); if (h < .22) { mark(x, h + .012, z, 0, now - rnd() * dt, 0, 0, 0, 1, .7 + .15 * rnd(), 0, now + 1.1); break; } }
      }
    }
    function crowns(dt, rk) {                                                      // the drops that hit the street lamp's hood
      var k = live.lights.get('lamp') ? live.lights.get('lamp').level : 1; if (k < .05 || !near(-9)) return;
      for (sp += 4 * rk * dt; sp >= 1; sp -= .6 + .8 * rnd()) mark(1.52 + rnd() * .36, 5.84, -9, 0, now - rnd() * dt, 0, 0, 0, 2, .9 * k, rnd() < .5 + .35 * Math.max(0, wind.k) ? -1 : 1, now + .12);
    }
    if (v.whole) look(); else { bag.on(window, 'viewer-whole', look); }
    var on = true, size = new T.Vector2();
    return {
      roof: over,
      look: look,                                                                  // (to call again when a roof has moved)
      step: function (dt) {
        var s = clk.sky, c = v.camera, amt = rain.amount, k = wind.k, gain = (1 + .3 * k) * clk.night.rain * (.6 + .4 * amt), rk = (.7 + .6 * k) * clk.night.rain, P = R.uPh.value;
        now += dt; if (now > 900) { now -= 600; for (var j = 0; j < M; j++) { A.aB.array[j * 4] -= 600; ends[j] -= 600; } dirty = true; }     // (small numbers stay exact)
        for (var i = 0; i < 16; i++) { var l = LAMPS[i], u = live.lights.get(l[0]), q = u ? u.level : 1; U.uC.value[i].set(l[5] * q, l[6] * q, l[7] * q); }
        U.uAmb.value = .45 - .29 * s.nt * (1 - s.dw); U.uCone.value.w = (live.lights.get('lamp') ? live.lights.get('lamp').level : 1) * (1 - s.day);
        v.renderer.getDrawingBufferSize(size); U.uPx.value.set(1 / C.F, 2 / (Math.abs(c.projectionMatrix.elements[5]) * size.y));   // (a pixel of the painting, one of the screen, for a metre ahead)
        P.x = (P.x + wind.x * dt) % (R.uBox.value.x * 20); P.y = (P.y + wind.fall * dt) % (R.uBox.value.y * 20);
        R.uV.value.set(wind.x, wind.fall); R.uStretch.value = 1 + .4 * k; R.uGain.value = gain;
        c.getWorldDirection(dir); var h = Math.hypot(dir.x, dir.z) || 1; R.uAt.value.set(c.position.x + dir.x / h * 7, c.position.y + 2.2 + dir.y * 3, c.position.z + dir.z / h * 7);
        streaks.geometry.instanceCount = Math.round(N * amt); streaks.visible = on && !!high && amt > 0;
        if (high) { rings(dt, rk * Math.min(1, 2 * rain.k)); drips(dt, rk * rain.drip); crowns(dt, rk * rain.k); }
        W.uT.value = now; marks.visible = on && !!high; if (dirty) { dirty = false; A.aA.needsUpdate = A.aB.needsUpdate = A.aF.needsUpdate = true; }
      },
      show: function (yes) { on = yes; if (!on) streaks.visible = marks.visible = false; }
    };
  };
})();
