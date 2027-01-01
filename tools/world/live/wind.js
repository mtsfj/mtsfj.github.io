/* What answers the wind, all to the same gust (core.js), each a little late and on its own spring, as on the 2D site: the dojo's and
   Ichiraku's noren, the oden's lantern, the trees' leaves, the petals and the roof's red leaves a gust tears off, the petals that float
   down the right gutter. The cloths are the baked ones: their own vertices are bent, nothing is laid over them. At rest not a vertex moves. */
(function () {
  'use strict';
  var T = window.THREE, C = LIVE;
  // ---- the cloths: [the baked piece, box x0, x1, y0, y1, z0, z1 (metres), its panels across z, the rail's height, its length, how far its
  // hem goes at a full gust (x, z)]: to the picture's left on both sides of the street, as the 2D rain and cloths go
  var CLOTHS = [
    { re: /^dojo/, box: [-5.665, -5.49, 1.95, 2.63, -8.95, -6.95], n: 4, top: 2.63, len: .6, to: [-.025, .055], tau: 3 },
    { re: /^ichiraku/, box: [4.49, 4.575, 1.56, 2.3, -9.72, -8.25], n: 3, top: 2.3, len: .7, to: [-.05, .012], tau: 2 }
  ];
  var LANTERN = { re: /^oden/, box: [-5.0, -4.65, 2.16, 2.715, -16.22, -15.78], top: 2.706 };   // (the red paper lantern, from its hook)
  var TREES = { tree_dojo: [1.6, 4.5, .035], tree_machines: [1.3, 3.5, .035], tree_cherry: [7, 26, .16] };   // the leaves: [from this height, over this many metres, metres at a full gust]
  LIVE.wind = function (live, v) {
    var rnd = live.random, bag = live.bag, wind = live.wind, still = live.reduced, lite = live.lite, U = { uB: { value: new T.Vector4() }, uB2: { value: new T.Vector4() }, uLan: { value: 0 }, uW: { value: new T.Vector4() }, uIn: { value: 0 } }, seen = new WeakSet(), on = true;
    // ---- the bent vertices
    function bend(o) {
      var m = o.material, n = o.name || (o.parent && o.parent.name) || ''; for (var q = o.parent; q && !n; q = q.parent) n = q.name;
      if (!m || !m.isMeshBasicMaterial || seen.has(m) || still) return;
      var code = '', leaf = /^(tree_[a-z]+)/.exec(n), i;
      if (m.name === 'leaves' && leaf && TREES[leaf[1]]) {
        var t = TREES[leaf[1]];                                                    // (each bough a little after the one before it, its leaves trembling)
        code = 'float kh = clamp((wp.y - ' + t[0].toFixed(2) + ') / ' + t[1].toFixed(2) + ', 0., 1.), ph = fract(dot(floor(wp * ' + (t[2] > .1 ? '.35' : '1.3') + '), vec3(.37, .71, .53))), kk = mix(uW.x, uW.y, ph);\n'
          + 'dd = vec3(-1., -.18, .25) * kk * abs(kk) * kh * ' + t[2].toFixed(3) + ' + vec3(sin(uW.z * (5. + 3. * ph) + ph * 40.), sin(uW.z * (6.3 + 2. * ph) + ph * 23.), 0.) * abs(kk) * ' + (t[2] * .22).toFixed(4) + ';\n';
      } else if (/body|lit/.test(m.name) && m.map) {
        for (i = 0; i < CLOTHS.length; i++) { var c = CLOTHS[i], b = c.box; if (!c.re.test(n)) continue;
          code += 'if (wp.x > ' + b[0].toFixed(3) + ' && wp.x < ' + b[1].toFixed(3) + ' && wp.y > ' + b[2].toFixed(3) + ' && wp.y < ' + b[3].toFixed(3) + ' && wp.z > ' + b[4].toFixed(3) + ' && wp.z < ' + b[5].toFixed(3) + ') {\n'
            + 'float s = clamp((' + c.top.toFixed(3) + ' - wp.y) / ' + c.len.toFixed(3) + ', 0., 1.), u = (' + b[5].toFixed(3) + ' - wp.z) / ' + ((b[5] - b[4]) / c.n).toFixed(4) + '; vec4 B = ' + (i ? 'uB2' : 'uB') + ';\n'
            + 'float a = u < 1. ? B.x : u < 2. ? B.y : u < 3. ? B.z : B.w, all = ' + (c.n === 4 ? 'dot(B, vec4(.25))' : 'dot(B.xyz, vec3(.3333))') + ', g = mix(all, a, smoothstep(.25, .6, s)) * s * sqrt(s);\n'       // (joined at the rail, each panel its own below)
            + 'dd = vec3(' + c.to[0].toFixed(3) + ' * g, .012 * max(g, 0.) * s, ' + c.to[1].toFixed(3) + ' * g);' + (i && m.userData.light ? ' dd.y += uIn * (' + c.top.toFixed(3) + ' - wp.y); }\n' : ' }\n'); }
        if (LANTERN.re.test(n)) { b = LANTERN.box;
          code += 'if (wp.x > ' + b[0].toFixed(3) + ' && wp.x < ' + b[1].toFixed(3) + ' && wp.y > ' + b[2].toFixed(3) + ' && wp.y < ' + b[3].toFixed(3) + ' && wp.z > ' + b[4].toFixed(3) + ' && wp.z < ' + b[5].toFixed(3) + ') { float h = ' + LANTERN.top.toFixed(3) + ' - wp.y; dd = vec3(sin(uLan) * h, (1. - cos(uLan)) * h, 0.); }\n'; }
      }
      if (!code) return;
      seen.add(m); var was = m.onBeforeCompile, wk = m.customProgramCacheKey();
      m.onBeforeCompile = function (s, r) {
        was.call(m, s, r); for (var k in U) s.uniforms[k] = U[k];
        s.vertexShader = 'uniform vec4 uB, uB2, uW; uniform float uLan, uIn;\n' + s.vertexShader.replace('#include <project_vertex>', '#include <project_vertex>\n{ vec3 wp = (modelMatrix * vec4(transformed, 1.)).xyz, dd = vec3(0.);\n' + code + 'if (dot(dd, dd) > 0.) { mvPosition = viewMatrix * vec4(wp + dd, 1.); gl_Position = projectionMatrix * mvPosition; } }');
      };
      m.customProgramCacheKey = function () { return wk + 'bend' + (leaf ? leaf[1] : n.slice(0, 6)); }; m.needsUpdate = true;
    }
    function all() { v.scene.traverse(function (o) { if (o.isMesh) bend(o); }); }
    all(); if (!v.whole) bag.on(window, 'viewer-whole', all);

    // ---- the springs: the panels' (x: how far, 1 about a full gust's lean), the lantern's (degrees, its foot toward the picture's left < 0)
    function panel(i, n) { return { x: 0, v: 0, kf: 0, w: 6.283 * ((n === 4 ? .8 : .64) + [.3, 0, .42, .14][i] * (n === 4 ? 1 : .8) + .12 * rnd()), g: .85 + .25 * rnd(), tau: .05 + .12 * (n - 1 - i), e: [.45 + .4 * rnd(), .9 + .5 * rnd(), 1.9 + .9 * rnd()].map(function (f) { return [6.283 * f, 6.283 * rnd()]; }) }; }
    var sets = CLOTHS.map(function (c) { var l = []; for (var i = 0; i < c.n; i++) l.push(panel(i, c.n)); return l; }), lan = { a: 0, v: 0, eddy: 0, et: 0 }, t = 0, first = true, doors = ['dojo', 'ramen'];
    function springs(dt) {
      t += dt;
      for (var j = 0; j < 2; j++) {
        var k = live.clock.open(doors[j]) > .999 || j ? Math.max(0, wind.k) : 0, P = sets[j], B = j ? U.uB2.value : U.uB.value;   // (the dojo's taken in when it is shut)
        for (var i = 0; i < P.length; i++) { var p = P[i], e = p.e; p.kf += (k - p.kf) * Math.min(1, dt / p.tau);
          var ed = p.kf * (.3 * Math.sin(e[0][0] * t + e[0][1]) + .2 * Math.sin(e[1][0] * t + e[1][1]) + .1 * Math.sin(e[2][0] * t + e[2][1]));
          p.v += (p.w * p.w * (p.kf * p.g + ed - p.x) - .6 * p.w * p.v) * dt; p.x += p.v * dt; var x = Math.abs(p.x) < 1e-4 && Math.abs(p.v) < 1e-3 ? 0 : C.clamp(p.x, -.7, 1.6); if (i === 0) B.x = x; else if (i === 1) B.y = x; else if (i === 2) B.z = x; else B.w = x; }
      }
      if ((lan.et -= dt) < 0) { lan.et = .2 + rnd() * .6; lan.eddy = (rnd() - .5) * (.5 + 2.4 * wind.k); }
      for (var n = Math.ceil(dt / .008), h = dt / n, q = 0, lean = -3.6 * wind.k * wind.k + lan.eddy; q < n; q++) { lan.v += (-27.04 * (lan.a - lean) - 1.456 * lan.v) * h; lan.a += lan.v * h; }
      var inn = live.clock.open('ramen') > .5 ? 0 : 1; U.uIn.value = first ? inn : C.clamp(U.uIn.value + (inn > U.uIn.value ? dt : -dt) / 1.6, Math.min(inn, U.uIn.value), Math.max(inn, U.uIn.value)); first = false;   // (Ichiraku's is taken in as it shuts, once the shop is baked to be walked round: until then nothing stands behind it)
      U.uLan.value = C.clamp(lan.a, -7.5, 3.5) * Math.PI / 180;
      U.uW.value.set(wind.late(.15), wind.late(.55), t % 628, 0);
    }

    // ---- petals: one draw. kind 0 a cherry petal, 1 a green leaf of it, 2 the roof maple's red leaf, 3 a petal on the gutter's water
    var M = lite ? 24 : 48, A = new T.InstancedBufferAttribute(new Float32Array(M * 4), 4), B = new T.InstancedBufferAttribute(new Float32Array(M * 4), 4), list = [], i, mesh, PU = { uL: { value: new T.Vector3(1, 1, 1) } };
    A.setUsage(T.DynamicDrawUsage); B.setUsage(T.DynamicDrawUsage);
    for (i = 0; i < M; i++) list.push({ on: false, x: 0, y: 0, z: 0, vx: 0, vy: 0, age: 0, wait: 0, life: 0, ph: 0, w: 0, kind: 0, s: 1, land: 0, down: false, run: null, stuck: false, v: 0 });
    (function () {
      var g = new T.InstancedBufferGeometry(); g.setAttribute('position', new T.Float32BufferAttribute(new Float32Array(12), 3)); g.setAttribute('aQ', new T.Float32BufferAttribute([-1, -1, 1, -1, 1, 1, -1, 1], 2)); g.setIndex([0, 1, 2, 0, 2, 3]); g.setAttribute('aA', A); g.setAttribute('aB', B); g.instanceCount = M;
      mesh = new T.Mesh(g, new T.ShaderMaterial({ uniforms: PU, transparent: true, depthWrite: false, side: T.DoubleSide,
        vertexShader: 'attribute vec2 aQ; attribute vec4 aA, aB; varying vec2 vQ; varying vec4 vC; uniform vec3 uL;\n'                              // aA: place, size; aB: its turn, its kind, its light, lying flat
          + 'void main() { vQ = aQ; if (aA.w <= 0. || aB.z <= 0.) { gl_Position = vec4(2., 2., 2., 1.); return; } float a = aB.x, c = cos(a), s = sin(a); vec3 X = vec3(c, 0., s), Y = vec3(-s * sin(a * 1.7), cos(a * 1.7), c * sin(a * 1.7)); if (aB.w > .5) Y = vec3(-s, 0., c);\n'
          + ' vec3 col = aB.y < .5 || aB.y > 2.5 ? mix(vec3(.93, .53, .68), vec3(1., .78, .86), .5 + .5 * sin(a * 3.)) : aB.y < 1.5 ? vec3(.58, .64, .37) : vec3(.72, .2, .2); vC = vec4(col * uL, aB.z);\n'
          + ' gl_Position = projectionMatrix * viewMatrix * vec4(aA.xyz + (X * aQ.x + Y * aQ.y * .62) * aA.w, 1.); }',
        fragmentShader: 'varying vec2 vQ; varying vec4 vC; void main() { float r = length(vQ * vec2(1., 1. + .35 * vQ.x)); if (r > 1. || (vQ.x > .55 && abs(vQ.y) < .16)) discard; gl_FragColor = vC; }' }));
      mesh.frustumCulled = false; mesh.renderOrder = 3; v.add(mesh); bag.add(function () { v.scene.remove(mesh); g.dispose(); mesh.material.dispose(); });
    })();
    function free() { for (var i = 0; i < M; i++) if (!list[i].on) return list[i]; return null; }
    function roof(x, z) { var r = live.fx.rain; return r && r.roof ? r.roof(x, z) : 0; }
    function fly(kind, x, y, z, vx, vy, wait, life) {
      var p = free(); if (!p) return; p.on = true; p.kind = kind; p.x = x; p.y = y; p.z = z; p.vx = vx; p.vy = vy; p.age = -wait; p.life = life; p.ph = rnd() * 6.28; p.w = (kind ? 1.8 : 2.6) + rnd() * 1.4; p.s = (kind === 2 ? .035 : kind ? .05 : .04) * (.8 + .5 * rnd()); p.land = roof(x, z); p.down = p.stuck = false; p.run = null;
    }
    // a gust's push: 5-7 petals and a leaf or two come loose from one bough of the cherry; over 0.8, 1-3 leaves off the roof's maple, 4-6 in a squall
    var last = 0, since = 9, RUNS = [{ a: 27, b: 22, next: 1.5 }, { a: 19.6, b: 16.7, next: 4 }];
    function torn(dt) {
      since += dt; if (!wind.on || wind.phase !== 'push' || wind.n === last) return; last = wind.n; var i, n, d = Math.min(4, Math.max(1.5, wind.dur - .4));
      if (since > 1.5) { since = 0; var a = rnd(), cx = 5.5 + 5 * a, cy = 7.6 + 6 * rnd(), cz = -45.5 - 2 * rnd();
        for (i = 0, n = 5 + rnd.int(3); i < n; i++) fly(0, cx + rnd.in(-.7, .7), cy + rnd.in(-.5, .5), cz + rnd.in(-.5, .5), -(.4 + .45 * rnd()), 1.05 + .5 * rnd(), .12 + rnd() * d * .7, 9);
        for (i = 0, n = 1 + rnd.int(2); i < n; i++) fly(1, cx + rnd.in(-.7, .7), cy + rnd.in(-.5, .5), cz + rnd.in(-.5, .5), -(.3 + .4 * rnd()), 1.4 + .5 * rnd(), .12 + rnd() * d * .7, 8); }
      if (wind.peak > .8 && rnd() < (wind.peak > 1.2 ? 1 : (wind.peak - .75) / .3)) for (i = 0, n = wind.kind === 'squall' ? 4 + rnd.int(3) : 1 + rnd.int(3); i < n; i++) fly(2, 5.2 + rnd() * .8, 8.15 + rnd() * .5, -11.1 - rnd() * .3, -.25, -.25 + .3 * rnd(), .2 + rnd() * 1.5, 8);
    }
    function gutter(dt) {                                                          // petals down the right gutter to its two grates; a raft of five at most there
      var flow = live.clock.night.rain * (.85 + .3 * wind.k), i, p;
      for (i = 0; i < 2; i++) { var R = RUNS[i]; if ((R.next -= dt * flow) > 0) continue; R.next = 3 + rnd() * 5; p = free(); if (!p) continue;
        p.on = true; p.kind = 3; p.run = R; p.stuck = false; p.z = -R.a; p.x = 2.62 + rnd() * .1; p.y = .014; p.v = .18 + rnd() * .17; p.ph = rnd() * 6.28; p.s = rnd() < .25 ? .026 : .017; p.age = 0; p.life = 1e9; }
    }
    function still4() { RUNS.forEach(function (R) { for (var k = 0; k < 4; k++) { var p = free(); p.on = p.stuck = true; p.kind = 3; p.run = R; p.x = 2.64 + ((k * 37) % 9) / 90; p.y = .014; p.z = -(R.b + .02 + k * .014); p.s = k % 3 ? .017 : .026; p.age = 0; p.life = 1e9; p.ph = k; } }); }
    if (still) still4();
    function petals(dt) {
      var a = A.array, b = B.array, flow = live.clock.night.rain * (.85 + .3 * wind.k), any = false;
      for (var i = 0; i < M; i++) {
        var p = list[i], o = i * 4, q = 0; if (!p.on) { a[o + 3] = 0; continue; }
        p.age += dt; any = true;
        if (p.kind === 3) {
          if (p.stuck) { if ((p.life -= dt) <= 0) p.on = false; } else {
            p.z += p.v * flow * dt; p.ph += dt * 1.7; p.x = C.clamp(p.x + Math.sin(p.ph) * .02 * dt, 2.6, 2.74);
            if (-p.z <= p.run.b + .02) { for (var j = 0, raft = 0; j < M; j++) if (list[j].on && list[j].stuck && list[j].run === p.run) raft++; if (raft < 5 && rnd() < .3) { p.stuck = true; p.z = -(p.run.b + .02 + raft * .014); p.life = 50 + rnd() * 70; } else p.on = false; }
          }
          q = p.on ? 1 : 0; a[o] = p.x; a[o + 1] = p.y; a[o + 2] = p.z; b[o] = p.ph * .4;
        } else if (p.age > 0) {
          if (!p.down) {                                                           // it drifts down with the wind, flutters, tumbles; and lies where it lands
            var px0 = p.x; p.x += (p.vx + wind.x * (p.kind === 2 ? .55 : .5) * Math.max(0, wind.k)) * dt; p.y -= p.vy * dt; if (p.kind === 2) p.vy += (.9 - p.vy) * dt * .7;
            a[o] = p.x + Math.sin(p.age * p.w + p.ph) * (p.kind ? .12 : .09); a[o + 1] = p.y + Math.sin(p.age * p.w * 2 + p.ph) * .03; a[o + 2] = p.z + Math.cos(p.age * p.w * .8 + p.ph) * .07;
            var h = roof(p.x, p.z); if (h < 50 && h > p.y + .25) { p.x = px0; h = p.land; p.vx *= .5; } p.land = h;   // (a wall beside it: it slides down along it)
            if (p.land < 50 && p.y < p.land + .015) { p.down = true; p.y = a[o + 1] = p.land + .012; p.life = Math.max(p.life, p.age + 3); }
            b[o] = p.ph + p.age * p.w * 1.9;
          }
          q = Math.min(1, p.age / .1, (p.life - p.age) / .7); if (q <= 0) { p.on = false; q = 0; }
        }
        a[o + 3] = q > 0 ? p.s : 0; b[o + 1] = p.kind; b[o + 2] = q; b[o + 3] = p.down || p.kind === 3 ? 1 : 0;
      }
      mesh.visible = on && any; if (any) { A.needsUpdate = B.needsUpdate = true; }
      light();
    }
    function light() {
      var s = live.clock.sky, l = (.62 - .3 * s.nt) * (1 - .1 * s.dw); PU.uL.value.set(l, l * .94, l * (1 + .12 * s.nt));
    }
    petals(0);
    return {
      step: function (dt) { if (still) { light(); return; } springs(dt); torn(dt); gutter(dt); petals(dt); },
      show: function (yes) { on = yes; if (yes && still) petals(0); if (!yes) { mesh.visible = false; U.uB.value.set(0, 0, 0, 0); U.uB2.value.set(0, 0, 0, 0); U.uW.value.set(0, 0, 0, 0); U.uLan.value = U.uIn.value = 0; } }
    };
  };
})();
