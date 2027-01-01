/* A stand-in for the kit's light, until its pages come with two pictures a building (sky light A, lamps B): the same names over the
   trial page's single baked picture. What the kit already gives is left alone; when it gives all, this file goes.
     viewer.power(zone, k)   a zone's lamps, 0..1        viewer.sky(r, g, b, k)   the sky light's tint (linear)
     viewer.lamps(r, g, b)   the lamps' tint             viewer.on('frame' | 'click', f), viewer.add(object)
   The split: in a zone's box what is brighter than the unlit street is the lamps', the rest the sky's; at power 1 and tint 1 the
   picture is added to itself times nothing: not a pixel changes. */
(function () {
  'use strict';
  // zone: [the baked piece, x0, x1, y0, y1, ahead0, ahead1] (metres), a piece may be a list; * any
  var BOX = {
    dojo: [/^dojo/, -12, -4.6, -1, 3.1, 3, 9.4], dojo_top: [/^dojo/, -12, -5.3, 4.9, 7, 7, 9.4],
    dagashi: [/^dagashiya|^char_obaachan/, -12, -5.2, -1, 2.85, 9, 14.6], dagashi_sign: [/^dagashiya/, -5.62, -5, 2.15, 3, 9, 11.4],
    kirua: [/^kirua/, -12, -5.27, 4.55, 6.65, 10.3, 13.7],
    vending: [/^vending|^screen_vending/, -6, -4, -1, 3, 10, 14],
    oden: [/^oden/, -16, -4, -1, 3.1, 15.6, 28], oden_sign: [/^oden/, -16, -4, 3.1, 5.6, 20, 28],
    study: [/^end_houses/, -10.3, -4.9, 4.2, 7.3, 43, 55],
    house9_up: [/^end_houses/, 4.4, 8.4, 5.2, 7.5, 43, 55], house9_room: [/^end_houses/, 3.4, 5.05, .9, 3.5, 43, 55], house9_hall: [/^end_houses/, 5.05, 8.4, 0, 3.6, 43, 55],
    lantern9: [/^end_houses/, 3.2, 4.3, 3.6, 5.1, 43, 49],
    center: [/^center/, 3, 14, -1, 3.75, 20, 27], emblem: [/^center/, 3, 6, 3.75, 6, 20, 24],
    b_shop: [/^building_b/, 4, 13, -1, 3, 12.4, 18.7], b_mid: [/^building_b/, 4, 13, 3, 5.3, 12.4, 18.7], b_top: [/^building_b/, 4, 13, 5.3, 8.6, 12.4, 18.7],
    c_top: [/^tower/, 4.3, 7.6, 5.3, 7.8, 10.55, 12.7], narrow: [/^tower/, 4.3, 7.6, 3.1, 5.3, 10.55, 12.7], balcony: [/^tower/, 4.9, 11, 4.3, 8.2, 8.1, 10.55],
    ramen_neon: [/^ichiraku/, 4, 4.75, 2.9, 4.2, 7, 11], ramen_lanterns: [/^ichiraku/, 4, 4.72, 1.9, 2.9, 7, 11], ramen: [/^ichiraku/, 4.72, 7.5, -1, 2.95, 7, 11],
    arcade_sign: [/^arcade/, 3.9, 4.57, 2.35, 3.4, 5.3, 7.3], arcade: [/^arcade/, 4.57, 11, -1, 4, 3.8, 12], lamp: [/^pole/, 1.3, 2.25, 5.2, 6.1, 8.4, 9.6]
  };
  var GROUND = { lamp: [-1.2, 3.4, 5.5, 12.5], oden: [-9, 2.6, 15, 32], vending: [-5.5, -1.2, 9.3, 14.5], dagashi: [-7, -3.6, 8.6, 11], center: [2.6, 9, 17, 29], ramen: [2.4, 6, 7.2, 12.5], arcade: [2.6, 9, 2, 7.2], dojo: [-9, -2.4, 2, 9.3], lantern9: [2, 6, 36, 44] };
  // the painted halos, seen from the painting's place only: [px x0, y0, x1, y1]
  var HALO = { arcade: [1276, 326, 1456, 816], ramen_neon: [1108, 318, 1276, 440], ramen: [1108, 440, 1282, 700], lamp: [820, 110, 940, 220], emblem: [840, 430, 946, 535], center: [840, 535, 936, 690], house9_up: [749, 436, 840, 640], study: [505, 491, 600, 567],
    oden: [378, 448, 524, 692], dojo: [0, 452, 125, 772], dagashi: [125, 455, 235, 760], vending: [235, 540, 378, 740] };
  var shim = window.viewerShim = function (v) {
    var T = THREE, fs = [], cs = [], lv = {}, mats = [], grade = { sky: new T.Vector3(1, 1, 1), lamps: new T.Vector3(1, 1, 1), sun: new T.Vector4(0, 0, 0, 0) }, seen = new WeakSet();
    if (v.power && v.sky && v.lamps) return;
    v.shim = true;
    v.zones = Object.keys(BOX); v.zones.forEach(function (z) { lv[z] = 1; });
    v.power = function (z, k) { if (lv[z] === undefined || lv[z] === k) return; lv[z] = k; for (var i = 0; i < mats.length; i++) { var m = mats[i], j = m.z.indexOf(z); if (j >= 0) m.p[j] = k; } };
    v.sky = function (r, g, b, k) { k = k === undefined ? 1 : k; grade.sky.set(r * k, g * k, b * k); };
    v.lamps = function (r, g, b) { grade.lamps.set(r, g, b); };
    v.sun = function (night, dawn, day) { grade.sun.set(night, dawn, day, 0); };       // (the boards the low sun lights: the kit has them in A)
    v.on = function (e, f) { (e === 'frame' ? fs : cs).push(f); return function () { var l = e === 'frame' ? fs : cs, i = l.indexOf(f); if (i >= 0) l.splice(i, 1); }; };
    v.add = function (o) { v.scene.add(o); return o; };
    function patch(o) {
      var m = o.material, n = o.name || (o.parent && o.parent.name) || '', zs = [], bx = [], halo = m.name === 'halo', sol = /^sol/.test(n);
      if (!m.isMeshBasicMaterial || seen.has(m) || m.name === 'grey' || /^(light|screen)_/.test(n)) return;
      seen.add(m);
      if (!m.map) return;
      var src = halo ? HALO : sol ? GROUND : BOX;
      Object.keys(src).forEach(function (z) {
        var b = src[z];
        if (halo) { zs.push(z); bx.push(new T.Vector3(b[0], b[1], 0), new T.Vector3(b[2], b[3], 0)); }
        else if (sol) { zs.push(z); bx.push(new T.Vector3(b[0], -9, -b[3]), new T.Vector3(b[1], 9, -b[2])); }
        else if (b[0].test(n)) { zs.push(z); bx.push(new T.Vector3(b[1], b[3], -b[6]), new T.Vector3(b[2], b[4], -b[5])); }
      });
      var N = zs.length, p = new Float32Array(Math.max(1, N)); zs.forEach(function (z, i) { p[i] = lv[z]; });
      mats.push({ z: zs, p: p });
      var was = m.onBeforeCompile, sun = /^(kirua|dojo|dagashi|pole|tower)/.test(n), key = 'shim' + N + halo + sun + sol;
      m.onBeforeCompile = function (s, r) {
        if (was) was.call(m, s, r);
        s.uniforms.zP = { value: p }; s.uniforms.zB = { value: bx.length ? bx : [new T.Vector3(), new T.Vector3()] }; s.uniforms.zS = { value: grade.sky }; s.uniforms.zL = { value: grade.lamps }; s.uniforms.zU = { value: grade.sun };
        s.vertexShader = 'varying vec3 vZ;\n' + s.vertexShader.replace('#include <project_vertex>', '#include <project_vertex>\n vZ = (modelMatrix * vec4(transformed, 1.)).xyz;');
        s.fragmentShader = 'varying vec3 vZ; uniform vec3 zB[' + Math.max(2, 2 * N) + '], zS, zL; uniform float zP[' + Math.max(1, N) + ']; uniform vec4 zU;\n' + s.fragmentShader.replace('#include <map_fragment>', '#include <map_fragment>\n{ vec3 c = diffuseColor.rgb; float w = 0., q = 0., s;\n'
          + (halo ? 'vec3 h = vec3(700. - 959.5 * vZ.x / vZ.z, 615. + 959.5 * (vZ.y - 1.41) / vZ.z, 0.);\n' : 'vec3 h = vZ;\n')
          + (N ? 'for (int i = 0; i < ' + N + '; i++) { vec3 a = zB[2 * i], b = zB[2 * i + 1];\n' + (halo ? 'vec2 e = smoothstep(a.xy - 6., a.xy + 6., h.xy) * (1. - smoothstep(b.xy - 6., b.xy + 6., h.xy)); s = e.x * e.y;'
            : 'vec3 e = smoothstep(a - ' + (sol ? '.9, a + .9' : '.03, a + .03') + ', h) * (1. - smoothstep(b - ' + (sol ? '.9, b + .9' : '.03, b + .03') + ', h)); s = e.x * e.y * e.z;') + ' w += s; q += s * zP[i]; }\n' : '')
          + 'float t = max(w, 1e-4), pw = q / t; w = min(w, 1.);\n'
          + (halo ? 'diffuseColor.rgb = c + c * (mix(1., pw, w) * zL - 1.); }'
            : 'float m = max(c.r, max(c.g, c.b)), cap = ' + (sol ? '.03' : '.022') + ', lit = w * (1. - cap * (1. - exp(-m / cap)) / max(m, 1e-4));\n'   // (the lamps' share of this pixel)
            + (sun ? 'float su = smoothstep(.015, .08, c.r - mix(1.12, 1.35, w) * max(c.g, c.b)) * mix(1., smoothstep(.75, 1.05, c.b / max(c.g, 1e-3)), w); lit *= 1. - su;\n' : '')   // (the red boards in the low sun: more blue than green)
            + 'vec3 B = c * lit, A = c - B;\n'
            + (sun ? 'if (su > 0. && zU.x + zU.y > 0.) { vec3 d = pow(A, vec3(1. / 2.2)); float L = dot(d, vec3(.299, .587, .114));'
              + 'vec3 nn = mix(d, L * .46 * vec3(.8, .96, 1.7), su * zU.x); nn = mix(nn, L * mix(.58, .64, zU.z) * mix(vec3(.82, .97, 1.55), vec3(.9, .97, 1.3), zU.z), su * zU.y); A = pow(max(nn, 0.), vec3(2.2)); diffuseColor.rgb = A * zS + B * pw * zL; } else {\n' : '')
            + 'vec3 D = mix(A, dot(A, vec3(.3, .6, .1)) * vec3(.62, .78, 1.45), .75 * lit * (1. - min(pw, 1.))); diffuseColor.rgb = c + (D * zS - A) + B * (pw * zL - 1.); }' + (sun ? '}' : '')));   // (unlit: what is left takes the night's grey-blue)
      };
      m.customProgramCacheKey = function () { return key; };
      m.needsUpdate = true;
    }
    v.scene.traverse(function (o) { if (o.isMesh) patch(o); });
    addEventListener('viewer-whole', function () { v.scene.traverse(function (o) { if (o.isMesh) patch(o); }); });
    var gl = v.renderer, draw = gl.render, last = 0;
    gl.render = function (s, c) {                                                  // (just before the street is drawn, never in its picking pass)
      if (s === v.scene && !s.overrideMaterial && !gl.getRenderTarget()) {
        var t = performance.now(), dt = last ? Math.min(.1, (t - last) / 1000) : .016; last = t;
        for (var i = 0; i < fs.length; i++) fs[i](dt, t / 1000);
      }
      draw.call(gl, s, c);
    };
    gl.domElement.addEventListener('click', function (e) { for (var i = 0; i < cs.length; i++) cs[i](e); });
  };
})();
