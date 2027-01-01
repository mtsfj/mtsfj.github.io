/* Finer zones than the kit's fourteen: each floor, each window's room, each sign of a building on its own lamp, by boxes in metres
   over the baked pieces. Adds to the page's viewer:
     viewer.fine(zone, k)            a small zone's lamps, 0..1 (names: viewer.fineZones); outside them viewer.power() rules as before
     viewer.tint(material)           a factor of one's own over what the page makes of it (a Vector3 to write)
     viewer.sun(night, dawn, day)    the boards the low sun lights red: put out at night, in the morning's light at dawn
   A piece with the kit's two pictures (sky, lamps) takes them as they are. A piece not baked anew yet has one: what is brighter there than
   the unlit street is the lamps'. At 1 everywhere and the sun as painted, not a pixel changes. */
(function () {
  'use strict';
  // zone: [the baked piece's name, x0, x1, y0, y1, ahead0, ahead1] (metres)
  var BOX = {
    dojo: [/^dojo/, -12, -4.6, -1, 3.1, 3, 9.4], dojo_top: [/^dojo/, -12, -5.3, 4.9, 7, 7, 9.4],
    dagashi: [/^dagashiya|^char_obaachan/, -12, -5.2, -1, 2.85, 9, 14.6], dagashi_sign: [/^dagashiya/, -5.62, -5, 2.15, 3, 9, 11.4],
    kirua: [/^kirua/, -12, -5.27, 4.55, 6.65, 10.3, 13.7],
    vending: [/^vending|^screen_vending/, -6, -4, -1, 3, 10, 14],
    oden: [/^oden/, -16, -4, -1, 3.1, 15.6, 28], oden_sign: [/^oden/, -16, -4, 3.1, 5.6, 20, 28],
    study: [/^end_houses/, -10.3, -4.9, 4.2, 7.3, 43, 55],
    house9_up: [/^end_houses/, 4.4, 8.4, 5.2, 7.5, 43, 55], house9_room: [/^end_houses/, 3.4, 5.05, .9, 3.5, 43, 55], house9_hall: [/^end_houses/, 5.05, 8.4, 0, 3.6, 43, 55],
    rail: [/^end_houses/, -4.86, 3.28, -.6, 1.2, 49.7, 52.8], lantern9: [/^end_houses/, 3.2, 4.3, 3.6, 5.1, 43, 49],
    center: [/^center/, 3, 14, -1, 3.75, 20, 27], emblem: [/^center/, 3, 6, 3.75, 6, 20, 24],
    b_shop: [/^building_b/, 4, 13, -1, 3, 12.4, 18.7], b_mid: [/^building_b/, 4, 13, 3, 5.3, 12.4, 18.7], b_top: [/^building_b/, 4, 13, 5.3, 8.6, 12.4, 18.7],
    c_top: [/^tower/, 4.3, 7.6, 5.3, 7.8, 10.55, 12.7], narrow: [/^tower/, 4.3, 7.6, 3.1, 5.3, 10.55, 12.7], balcony: [/^tower/, 4.9, 11, 4.3, 8.2, 8.1, 10.55],
    ramen_neon: [/^ichiraku/, 4, 4.75, 2.9, 4.2, 7, 11], ramen_lanterns: [/^ichiraku/, 4, 4.72, 1.9, 2.9, 7, 11], ramen: [/^ichiraku/, 4.4, 7.5, -1, 2.62, 7, 11],
    arcade_sign: [/^arcade/, 3.9, 4.57, 2.35, 3.4, 5.3, 7.3], arcade: [/^arcade/, 4.57, 11, -1, 4, 3.8, 12], lamp: [/^pole/, 1.3, 2.25, 5.2, 6.1, 8.4, 9.6]
  };
  LIVE.zones = function (v, bag) {
    if (v.fine) return;
    var T = THREE, names = v.fineZones = Object.keys(BOX), lv = {}, mats = [], sunU = { value: new T.Vector3(0, 0, 0) }, seen = new WeakSet();
    names.forEach(function (z) { lv[z] = 1; });
    v.fine = function (z, k) { if (lv[z] === undefined || lv[z] === k) return; lv[z] = k; for (var i = 0; i < mats.length; i++) { var j = mats[i].z.indexOf(z); if (j >= 0) mats[i].p[j] = k; } };
    v.sun = function (night, dawn, day) { sunU.value.set(night, dawn, day); };
    // a factor of one's own on a material the page relights itself: a THREE.Vector3, written at will
    v.tint = function (m) {
      if (m.userData.tint) return m.userData.tint.value;
      var t = m.userData.tint = { value: new T.Vector3(1, 1, 1) }, was = m.onBeforeCompile, wk = m.customProgramCacheKey();
      m.onBeforeCompile = function (s, r) { was.call(m, s, r); s.uniforms.zT = t; s.fragmentShader = 'uniform vec3 zT;\n' + s.fragmentShader.replace('#include <alphatest_fragment>', 'diffuseColor.rgb *= zT;\n#include <alphatest_fragment>'); };
      m.customProgramCacheKey = function () { return wk + 'tint'; }; m.needsUpdate = true; return t.value;
    };
    function patch(o) {
      var m = o.material, n = o.name || (o.parent && o.parent.name) || '', two = m.userData.light, zs = [], bx = [];
      if (!m.isMeshBasicMaterial || seen.has(m) || !m.map || m.name === 'grey' || m.name === 'halo' || m.name === 'leaves' || /^(light|screen|tree)_|^sol|^ground/.test(n)) return;
      for (var q = o; q && !n; q = q.parent) n = q.name;
      names.forEach(function (z) { var b = BOX[z]; if (b[0].test(n)) { zs.push(z); bx.push(new T.Vector3(b[1], b[3], -b[6]), new T.Vector3(b[2], b[4], -b[5])); } });
      var N = zs.length, sun = /^(kirua|dojo|dagashi|pole|tower)/.test(n); if (!N && !sun) return;
      seen.add(m);
      var p = new Float32Array(Math.max(1, N)), was = m.onBeforeCompile, key = 'fine' + N + sun + !!two + /^pole/.test(n);
      zs.forEach(function (z, i) { p[i] = lv[z]; }); mats.push({ z: zs, p: p });
      var find = N ? 'for (int i = 0; i < ' + N + '; i++) { vec3 e = smoothstep(zB[2 * i] - .03, zB[2 * i] + .03, vZ) * (1. - smoothstep(zB[2 * i + 1] - .03, zB[2 * i + 1] + .03, vZ)); float s = e.x * e.y * e.z; w += s; f += s * zP[i]; }\n' : '';
      m.onBeforeCompile = function (s, r) {
        was.call(m, s, r);
        s.uniforms.zP = { value: p }; s.uniforms.zB = { value: bx.length ? bx : [new T.Vector3(), new T.Vector3()] }; s.uniforms.zU = sunU;
        s.vertexShader = 'varying vec3 vZ;\n' + s.vertexShader.replace('#include <project_vertex>', '#include <project_vertex>\n vZ = (modelMatrix * vec4(transformed, 1.)).xyz;');
        var head = 'varying vec3 vZ; uniform vec3 zB[' + Math.max(2, 2 * N) + '], zU; uniform float zP[' + Math.max(1, N) + '];\n', F = s.fragmentShader;
        if (two) {                                                                 // (light as it is in the scene: the sky's own, the red boards' apart)
          head += 'float zRed(vec3 a) { return smoothstep(1.5, 2.6, a.r / max(max(a.g, a.b), 1e-4)) * smoothstep(.7, 1., a.b / max(a.g, 1e-4)); }\n'
            + 'vec3 zSky(vec3 a) { float u = zRed(a); if (u * (zU.x + zU.y) <= 0.) return a; float L = dot(a, vec3(.3, .55, .15));\n'
            + ' a = mix(a, L * .18 * vec3(.61, .91, 3.2), u * zU.x); return mix(a, L * mix(.3, .375, zU.z) * mix(vec3(.65, .94, 2.6), vec3(.79, .94, 1.78), zU.z), u * zU.y); }\n';
          F = F.replace('kDec(kA.rgb) * kSky', (sun ? 'zSky(kDec(kA.rgb))' : 'kDec(kA.rgb)') + ' * kSky').replace('diffuseColor.rgb = kShow(', '{ float w = 0., f = 0.; ' + find + 'kp = mix(kp, f / max(w, 1e-4), min(w, 1.)); ' + (sun ? 'kp *= 1. - .8 * max(zU.x, zU.y) * zRed(kDec(kA.rgb)); ' : '') + '}\ndiffuseColor.rgb = kShow(');
        } else F = F.replace('#include <map_fragment>', '#include <map_fragment>\n{ vec3 c = diffuseColor.rgb; float w = 0., f = 0.; ' + find + ' float pw = f / max(w, 1e-4); w = min(w, 1.);\n'
          + 'float m = max(c.r, max(c.g, c.b)), lit = w * (1. - .012 * (1. - exp(-m / .012)) / max(m, 1e-4));\n'                      // (the lamps' share of this pixel)
          + (sun ? 'float su = smoothstep(.015, .08, c.r - 1.35 * max(c.g, c.b)) ' + (/^pole/.test(n) ? '* step(vZ.y, 5.1)' : '* smoothstep(.75, 1.05, c.b / max(c.g, 1e-3))') + '; lit *= 1. - su;\n' : '')
          + 'vec3 B = c * lit, A = c - B, D = mix(A, dot(A, vec3(.3, .6, .1)) * vec3(.66, .74, 1.3), .95 * lit * (1. - min(pw, 1.)));\n'   // (unlit: the night's grey-blue)
          + (sun ? 'if (su > 0. && zU.x + zU.y > 0.) { vec3 d = pow(A, vec3(1. / 2.2)); float L = dot(d, vec3(.299, .587, .114)); vec3 n = mix(d, L * .46 * vec3(.8, .96, 1.7), su * zU.x); n = mix(n, L * mix(.58, .64, zU.z) * mix(vec3(.82, .97, 1.55), vec3(.9, .97, 1.3), zU.z), su * zU.y); D = pow(max(n, 0.), vec3(2.2)); }\n' : '')
          + 'diffuseColor.rgb = c + (D - A) + B * (pw - 1.); }');
        s.fragmentShader = head + F;
      };
      m.customProgramCacheKey = function () { return key; };
      m.needsUpdate = true;
    }
    function all() { v.scene.traverse(function (o) { if (o.isMesh) patch(o); }); }
    all(); if (!v.whole) bag.on(window, 'viewer-whole', all);
  };
})();
