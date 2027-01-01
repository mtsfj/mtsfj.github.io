/* The red night, painted from live.clock.red (0..1: clock.redden) with the site's own numbers (street.js: NRG, NR_HEAD, NR_GLSL): not a colour
   over the picture. What the sky lights goes to a faint red ambient, its pink to crimson; what a lamp adds keeps its strength and turns red,
   by that lamp's own share (light.red), past what red can hold a pale core; the sky, Fuji and the far town take their ramps, one window in
   three an ember; the moon comes back to its place as a blood moon, its halo and two thin clouds round it, the stars at 40 %.
   At 0 nothing of it is there: no material touched, the shaders as they were.
   For the finale: secrets.redNight.wave = true, and the lights' .red are its own to write (else each follows the clock). */
(function () {
  'use strict';
  var T = window.THREE, K = SECRETS, W = 'vec3(.299, .587, .114)';
  var GLSL = ['uniform float uNRk, uNRmoon;',
    'vec3 nrRamp(vec3 c, float L, vec3 a, vec3 b, vec3 d, vec3 f, vec4 e, float keep) { vec3 p = mix(a, b, smoothstep(e.x, e.y, L)); p = mix(p, d, smoothstep(e.y, e.z, L)); p = mix(p, f, smoothstep(e.z, e.w, L)); vec3 o = c * vec3(1., .3, .32); return mix(p, o * dot(p, NRW) / max(dot(o, NRW), 1e-4), keep); }',
    'vec3 nrLight(vec3 p, vec2 q, float L, vec3 sp) { vec2 dm = (q - vec2(577., 87.)) / 130., dh = (q - vec2(640., 345.)) / vec2(330., 115.); float z = sp.x * (1. - smoothstep(40., 330., q.y));',
    ' p = mix(p * (1. - .5 * z), vec3(.05, .012, .055), .6 * z); float g = sp.y * uNRmoon * exp(-min(dot(dm, dm), 40.)) + sp.z * exp(-min(1.6 * dot(dh, dh), 40.)); return p + vec3(.55, .04, .05) * g * (.35 + .65 * smoothstep(.02, .4, L)); }',
    'vec3 nrSky(vec3 c, vec2 q) { float L = dot(c, NRW); return nrLight(nrRamp(c, L, vec3(.035, .01, .045), vec3(.17, .022, .06), vec3(.46, .06, .08), vec3(.88, .26, .21), vec4(.02, .2, .42, .75), .15), q, L, vec3(.6, .5, .35)); }',
    'vec3 nrTower(vec3 c, vec2 q) { float L = dot(c, NRW); return nrLight(nrRamp(c, L, vec3(.08, .018, .04), vec3(.2, .035, .056), vec3(.4, .055, .075), vec3(.6, .12, .12), vec4(.02, .2, .45, .8), .12), q, L, vec3(.25, .25, .3)); }',
    'vec3 nrHaze(vec3 c) { vec3 h = vec3(1., .16, .3); float L = dot(c, NRW); return mix(vec3(L), min(h * (L / dot(h, NRW)), vec3(1.)), .72) * 1.12; }',
    'vec3 nrFar(vec3 c, vec2 q) { float L = dot(c, NRW), g = smoothstep(585., 615., q.x) * (1. - smoothstep(755., 785., q.x)) * smoothstep(420., 530., q.y); vec2 d = (q - vec2(585., 300.)) / vec2(140., 70.);',
    ' return mix(nrRamp(c, L + .16 * exp(-min(dot(d, d), 40.)) * smoothstep(.1, .5, L), vec3(.02, .008, .03), vec3(.13, .022, .045), vec3(.5, .08, .1), vec3(.96, .45, .44), vec4(.02, .22, .5, .9), .25), nrHaze(c), g); }',
    'vec3 nrAmb(vec3 c) { float L = dot(c, NRW), mx = max(c.r, max(c.g, c.b)), s = (mx - min(c.r, min(c.g, c.b))) / max(mx, 1e-3);',
    ' return mix(c * vec3(.92, .66, .68) + vec3(.03, 0., .006) * (1. - L), nrFar(c, vec2(0.)), smoothstep(.18, .32, s) * smoothstep(.28, .42, L) * step(c.b, c.r) * smoothstep(.08, .16, c.r - c.g)); }',
    'float nrWarm(vec3 c) { float m = max(c.r, max(c.g, c.b)); return smoothstep(.3, .55, (m - min(c.r, min(c.g, c.b))) / max(m, 1e-3)) * smoothstep(1.15, 1.4, c.r / max(c.g, 1e-3)); }',
    'vec3 nrRed(float L) { const vec3 H = vec3(1., .12, .08); vec3 r = min(H * (L / dot(H, NRW)), vec3(1.)); float l = dot(r, NRW); return r + (1. - r) * clamp((L - l) / max(1e-3, 1. - l), 0., 1.); }'
  ].join('\n').replace(/NRW/g, W) + '\n';
  // what a picture's last colour becomes, by what it is: a light, a thing the sky lights, the cherry tree's blossom, a thing whose picture
  // holds both (not baked in two yet: what shines in it is its lamp's), the road's mists
  var KIND = { light: 'nrRed(dot(c, W))', amb: 'nrAmb(c)', far: 'nrFar(c, vec2(0.))', one: 'mix(nrAmb(c), nrRed(dot(c, W)), max(smoothstep(.3, .55, dot(c, W)), nrWarm(c) * smoothstep(.02, .08, dot(c, W))))', mist: 'c * vec3(.62, .24, .26)' };
  function last(src, kind) { var i = src.lastIndexOf('}'); return src.slice(0, i) + '\n if (uNRk > 0.) { vec3 c = clamp(gl_FragColor.rgb, 0., 1.); gl_FragColor.rgb = mix(gl_FragColor.rgb, ' + KIND[kind].replace(/\bW\b/g, W) + ', uNRk); }\n}'; }
  // the kit's pieces: two pictures, the sky's light and the lamps'. The street unlit is the first alone; what the second adds is the light
  function two(src) {
    return src.replace(/diffuseColor\.rgb = kShow\(([\s\S]*?) \+ kDec\(kB\.rgb\)([^;]*)\);/, function (all, sky) {
      return all + '\n if (uNRk > 0. || uNRany > 0.) { vec3 nu = kShow(' + sky + '), nc = diffuseColor.rgb; float nd = max(dot(nc, ' + W + ') - dot(nu, ' + W + '), 0.);\n'
        + '#ifdef KGROUND\n float nz = uNRany;\n#else\n float nz = uNRz[ki];\n#endif\n diffuseColor.rgb = mix(nu, nrAmb(nu), uNRk) + mix(nc - nu, nrRed(nd), nz); }';
    });
  }
  // the far view (live/hours.js): each pixel of the dusk on its plane's ramp; its windows dark but for the embers
  var EMBER = 'vec3 nrE = step(fract(sin(id * 78.233 + 4.1) * 43758.5453), .34) * vec3(1., .45, .28) * (.28 * smoothstep(.02, .12, dot(l, W)) / dot(vec3(1., .45, .28), W));';
  function far(src, town) {
    var i = src.lastIndexOf('gl_FragColor'), sky = ' bool nrT = q.y < 322. && abs(q.x - 455.) < 45., nrP = q.y < 350. && abs(q.x - 774.) < 26.; vec3 nrB = nrT || nrP ? nrTower(c * uSkyC, q) : nrFar(c * uFarC, q); nrO = mix(nrSky(s * uSkyC, q) + (id > .5 && id < 253. ? add * .4 : vec3(0.)), nrB, m.r);';
    var round = /float lon\b/.test(src), glsl = round ? GLSL.replace('smoothstep(585., 615., q.x) * (1. - smoothstep(755., 785., q.x)) * smoothstep(420., 530., q.y)', '.6 * smoothstep(430., 520., q.y) * (1. - smoothstep(590., 690., q.y))') : GLSL;   // (on a walk the town is seen all along: so is its haze)
    return glsl + src.slice(0, i) + 'vec3 nrO = vec3(0.); if (uNRk > 0.) { ' + (town ? EMBER + ' nrO = nrFar(o * uFarC, q) + nrE;' : sky + (/vec3 [^;]*\bl = vec3\(0\.\)/.test(src) ? ' ' + EMBER + ' nrO += nrE;' : '')) + ' }\n ' + src.slice(i).replace(/}\s*$/, ' gl_FragColor.rgb = mix(gl_FragColor.rgb, nrO, uNRk); }');
  }

  SECRETS.red = function (S) {
    var v = S.viewer, live = S.live, clk = live.clock, R = { wave: false, on: false }, U = { uNRk: { value: 0 }, uNRany: { value: 0 }, uNRmoon: { value: 1 }, uNRz: { value: [] } }, mats = [], sheet = null, moon = null, halo = null, cloud = null, gone = false;
    for (var i = 0; i < 16; i++) U.uNRz.value.push(0);
    // the lamps of each of the page's zones, as live/hours.js has them: a zone is as red as they are, each by its light
    var ZONE = { dojo: ['dojo'], sweets: ['dagashi'], machines: ['vending'], redhouse: ['kirua'], oden: ['oden'], arcade: ['arcade'], ichiraku: ['ramen', 'ramen_lantern_1', 'ramen_lantern_2'], tower: ['balcony', 'c_top'], building_b: ['b_shop', 'b_top'], lamp: ['lamp'], center: ['center'], study: ['study'], end_right: ['house9_up', 'house9_room', 'house9_hall', 'lantern9'] };

    function kind(o, m) {
      var n = ''; for (var p = o; p && !n; p = p.parent) n = p.name;
      if (o.isSprite || o.isPoints || m.blending === T.AdditiveBlending || (m.blending === T.CustomBlending && m.blendDst === T.OneFactor) || m.name === 'halo' || /^(screen|light)_/.test(n)) return 'light';
      if (m.userData.light) return 'two';
      if (/^tree_cherry/.test(n)) return 'far';
      if (/^tree_/.test(n) || m.name === 'grey' || m.isShaderMaterial || m.name === 'glass') return 'amb';
      if (m.transparent && o.renderOrder === 2 && o.geometry.attributes.position.count === 4) return S.things && m.map && m.map.image && !m.map.image.src ? 'mist' : 'light';   // (live's own: its mists, drawn; its lit panes, the painting's)
      return 'one';
    }
    function patch(o, m) {
      var k = kind(o, m), e = { m: m };
      if (m.isShaderMaterial) {
        var f = live.far, isFar = f && (o === f.card || o === f.sky || o === f.round);
        e.src = m.fragmentShader; e.red = isFar ? far(e.src, o === f.card) : GLSL + last(e.src, k); m.fragmentShader = e.red; m.uniforms.uNRk = U.uNRk; m.uniforms.uNRmoon = U.uNRmoon;
      } else {
        e.was = m.onBeforeCompile; var key = m.customProgramCacheKey(), own = Object.prototype.hasOwnProperty.call(m, 'customProgramCacheKey') ? m.customProgramCacheKey : null; e.key = own;
        e.mine = function (s, r) { e.was.call(m, s, r); for (var n in U) s.uniforms[n] = U[n]; s.fragmentShader = 'uniform float uNRany, uNRz[16];\n' + GLSL + (k === 'two' ? two(s.fragmentShader) : last(s.fragmentShader, k)); };
        m.onBeforeCompile = e.mine; m.customProgramCacheKey = function () { return key + '|red ' + k; };
      }
      m.needsUpdate = true; mats.push(e);
    }
    var seen = null;
    function dress() {
      seen = seen || new Set(); v.scene.traverse(function (o) { var m = o.material; if (!m || Array.isArray(m) || m.userData.redless || seen.has(m)) return; seen.add(m); patch(o, m); });
    }
    function undress() {
      mats.forEach(function (e) {
        if (e.src) { if (e.m.fragmentShader !== e.red) return; e.m.fragmentShader = e.src; } else { if (e.m.onBeforeCompile !== e.mine) return; e.m.onBeforeCompile = e.was; if (e.key) e.m.customProgramCacheKey = e.key; else delete e.m.customProgramCacheKey; }
        e.m.needsUpdate = true;
      }); mats = []; seen = null;
    }

    // ---- the blood moon: its own picture, at its place (px 532, 42, 90 wide), its halo behind it, two thin bands of cloud before it
    function build() {
      var k = 395 / K.F, q = function (w, h, x, y, order, fs, u, add) {
        var m = new T.Mesh(new T.PlaneGeometry(w, h), new T.ShaderMaterial({ uniforms: Object.assign({ k: { value: 0 } }, u), transparent: true, depthWrite: false, blending: T.CustomBlending, blendSrc: T.OneFactor, blendDst: add ? T.OneFactor : T.OneMinusSrcAlphaFactor,
          vertexShader: 'varying vec2 vU; void main() { vU = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }', fragmentShader: 'varying vec2 vU; uniform float k;\n' + fs }));
        m.material.userData.redless = true; m.position.set(x, -y, 0); m.renderOrder = order; sheet.add(m); return m;
      };
      sheet = new T.Group(); sheet.scale.setScalar(k); v.scene.add(sheet);
      halo = q(240, 240, 577, 87, -.34, 'void main() { float f = length(vU - .5) * 2.; if (f >= 1.) discard; float a = f < .3 ? 1. - 1.333 * f : .6 * (1. - f) / .7; a *= 1. - .55 * smoothstep(.72, 1., f); gl_FragColor = vec4(vec3(.847, .149, .11) * a * .5 * k, 0.); }', {}, true);
      moon = q(90, 90, 577, 87, -.33, 'uniform sampler2D m; void main() { vec4 t = texture2D(m, vU); float b = clamp((dot(t.rgb, ' + W + ') - .08) / .62, 0., 1.); vec3 c = mix(mix(vec3(.55, .1, .07), vec3(.96, .29, .16), smoothstep(0., .5, b)), vec3(1., .64, .4), smoothstep(.5, 1., b)); gl_FragColor = vec4(c, 1.) * t.a * k; }', { m: { value: live.texture(live.assets + 'moon.webp') } });
      cloud = q(240, 64, 577, 117, -.32, 'uniform float x; float band(float u, float y, float yc, float th, float am, float ph) { float c = yc + 3. * sin(6.2832 * u * 2. + ph) + 1.4 * sin(6.2832 * u * 7. + ph * 3.), w = th * (.6 + .25 * (1. + sin(6.2832 * u * 3. + ph * 5.))); return am * exp(-pow((y - c) / w, 2.)) * (.75 + .25 * sin(6.2832 * u * 5. + ph)); }\n'
        + 'void main() { float u = vU.x * 240. / 512. + x, y = (1. - vU.y) * 64., a = max(band(u, y, 22., 5.5, .46, .3), band(u, y, 42., 4.2, .36, 2.1)) * smoothstep(0., .08, vU.x) * smoothstep(1., .92, vU.x); gl_FragColor = vec4(vec3(.118, .02, .031), 1.) * a * k; }', { x: { value: 0 } });
    }

    var back = new T.Color(.05, .012, .055), late = 0;
    R.step = function (dt) {                                                       // (after the living street's own frame)
      var r = clk.red, L = live.lights.list, i, z, a, n, any = 0;
      if (!R.wave) { if (r > 0 || R.on) for (i = 0; i < L.length; i++) L[i].red = r; } else for (i = 0; i < L.length; i++) any = Math.max(any, L[i].red);
      if (r <= 0 && any <= 0) { if (R.on) { R.on = false; U.uNRk.value = U.uNRany.value = 0; undress(); sheet.visible = false; } return; }
      if (!R.on) { R.on = true; if (!sheet) build(); dress(); late = 1; gone = false; try { gone = localStorage.getItem('mtsfj-moon') === 'gone'; } catch (e) { } }
      if ((late -= dt) < 0) { late = 1; dress(); }                                 // (what has come since: a shell's sparks, a piece just loaded)
      U.uNRk.value = r; for (i = 0, a = 0; i < v.zones.length; i++) { z = ZONE[v.zones[i]]; for (n = 0, any = 0; z && n < z.length; n++) any += live.lights.get(z[n]).red / z.length; U.uNRz.value[i] = z ? any : r; a += z ? any : 0; } U.uNRany.value = a / 13;
      U.uNRmoon.value = live.reduced ? (gone ? 0 : 1) : U.uNRmoon.value + ((gone ? 0 : 1) - U.uNRmoon.value) * Math.min(1, dt * 1.5);
      if (clk.sky.nt < r) v.sun(r, 0, 0);                                          // (the boards the low sun lights red: put out, as by night)
      if (v.scene.background && v.scene.background.isColor) v.scene.background.lerp(back, r);
      var e = v.camera.position, k = 395 / K.F; sheet.position.set(e.x - K.CX * k, e.y + K.CY * k, e.z - 395); sheet.visible = !gone;
      halo.material.uniforms.k.value = moon.material.uniforms.k.value = cloud.material.uniforms.k.value = r; if (!live.reduced) cloud.material.uniforms.x.value = live.t * 2.2 / 512 % 1;
    };
    return R;
  };
})();
