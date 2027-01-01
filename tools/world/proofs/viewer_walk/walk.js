/* The street to walk in (tools/world/street/README.md, "To walk in it"): the eye at 1.60 m, from the painting's place to the far
   railing; the characters are picked up and put down elsewhere.
   glb/manifest.json: {"near": [...], "then": [...]} the pieces, those near the painting's place first; "people": the 3D characters.
   plan.bin: where one may walk, and the ground's height (walk_plan.py).
   figures/slots.json: places kept for characters of one's own: {name, label, x, y, z (the feet), yaw (0: looks toward +z), height, seat
   (the seat above the feet)}. A .glb dropped on the page, or chosen with the + button, stands there, scaled to the place's height, its
   `idle` clip played (`sit` on a seat, when it has one); a picture dropped on a board (sign_*) is laid on it. Read in the browser
   only, never sent; kept there between visits (IndexedDB). Delete, while one is carried, takes it away.
   screens/screens.json and window.viewer (sheet, frame, light, find): as on the first page (viewer_demo/demo.js).
   Light: each part holds two pictures, what the sky lights and what its lamps light; shown = sky x viewer.sky(r, g, b, k) + lamps x
   viewer.power(zone, k) x viewer.lamps(r, g, b), through the painting's view (view.bin). viewer.zones: their names.
   For other scripts: viewer.on('frame', f(dt, now)), viewer.on('click', f(hit)) (hit: {name, point, object}; true: taken, nobody is
   picked up), viewer.add(object3d, {name, pick, carry, clips, height}) which returns {object, play(clip), stop(), remove()}.
   ?dpr=1 sets the pixel ratio. */
(function () {
  'use strict';
  var T = THREE, q = new URLSearchParams(location.search), el = function (i) { return document.getElementById(i); };
  var F = 959.5, CX = 700, CY = 615, EYE = 1.41, W = 1456, H = 816, NARROW = 728;   // the painting's camera
  var TALL = 1.60, NEAR = 0.07, FAR = 14000, WALK = 1.7, RUN = 4.6;
  var calm = matchMedia('(prefers-reduced-motion: reduce)').matches, touch = matchMedia('(pointer: coarse)').matches;
  var clamp = function (v, a, b) { return Math.max(a, Math.min(b, v)); }, soft = function (t) { t = clamp(t, 0, 1); return t * t * (3 - 2 * t); };
  var say = el('say'), hush = 0;
  function tell(t, ms) { say.textContent = t; say.className = 'say'; clearTimeout(hush); if (ms) hush = setTimeout(function () { say.className = 'say off'; }, ms); }

  var gl;
  try { gl = new T.WebGLRenderer({ antialias: true, powerPreference: 'high-performance' }); } catch (e) { tell('Cet appareil ne permet pas l\'affichage en 3D (WebGL).'); return; }
  gl.outputEncoding = T.sRGBEncoding;
  gl.toneMapping = T.NoToneMapping;
  document.body.insertBefore(gl.domElement, document.body.firstChild);
  var cv = gl.domElement;
  cv.id = 'rue'; cv.tabIndex = 0; cv.setAttribute('role', 'application'); cv.setAttribute('aria-label', 'La rue, en 3D');
  var scene = new T.Scene(), cam = new T.PerspectiveCamera(), sky = new T.Color('#4e3761');
  if (!gl.capabilities.isWebGL2) { tell('Ce navigateur est trop ancien pour cette page (WebGL 2).'); return; }
  scene.background = sky;
  cam.rotation.order = 'YXZ';

  // ---- the eye: x, y (metres ahead of the painting's place), its height, where it looks; draw: 1 in the painting's own framing, 0 on a walk
  var me = { x: 0, y: 0, h: EYE, yaw: 0, pitch: 0, draw: 1 }, go = null, plan = null, ratio = 1;
  function size() { gl.setPixelRatio(ratio); gl.setSize(innerWidth, innerHeight, false); }
  ratio = +q.get('dpr') || Math.min(devicePixelRatio || 1, touch ? 1.5 : 2);
  addEventListener('resize', size);
  size();
  function look() {
    var w = innerWidth, h = innerHeight, k = Math.max(w / W, h / H), vw = w / k, vh = h / k, x0 = clamp((vw < W - 1 ? NARROW : W / 2) - vw / 2, 0, W - vw), y0 = (H - vh) / 2;
    var ty = Math.tan((w > h ? 29 : 36) * Math.PI / 180), tx = ty * w / h, s = soft(me.draw), m = function (a, b) { return (a + (b - a) * s) * NEAR; };
    cam.position.set(me.x, me.h, -me.y);
    cam.rotation.set(me.pitch, me.yaw, 0);
    cam.projectionMatrix.makePerspective(m(-tx, (x0 - CX) / F), m(tx, (x0 + vw - CX) / F), m(ty, (CY - y0) / F), m(-ty, (CY - y0 - vh) / F), NEAR, FAR);
    cam.projectionMatrixInverse.copy(cam.projectionMatrix).invert();
    cam.updateMatrixWorld();
  }
  function cell(x, y) {                                                            // (the ground's height there, null where one cannot stand)
    if (!plan) return null;
    var u = Math.floor((x - plan.x0) / plan.cell), v = Math.floor((y - plan.y0) / plan.cell), b = u < 0 || v < 0 || u >= plan.nx || v >= plan.ny ? 255 : plan.b[v * plan.nx + u];
    return b === 255 ? null : (b - 20) / 100;
  }
  function step(dx, dy) {                                                          // (along the wall when one walks into it)
    for (var n = Math.ceil(Math.hypot(dx, dy) / 0.05), i = 0; i < n; i++) {
      var x = me.x + dx / n, y = me.y + dy / n;
      if (cell(x, y) !== null) { me.x = x; me.y = y; } else if (cell(x, me.y) !== null) me.x = x; else if (cell(me.x, y) !== null) me.y = y; else return;
    }
  }

  // ---- the sky behind all, and the far pictures
  var fars = [], round = null, sol = null;
  function card(file, x0, y0, x1, y1, d, clear) {                                  // (x0..y1: painting px; d: metres ahead)
    return picture('far/' + file).then(function (t) {
      if (!t) return;
      t.encoding = T.sRGBEncoding; t.anisotropy = 4;
      var m = new T.Mesh(new T.PlaneGeometry(d * (x1 - x0) / F, d * (y1 - y0) / F), new T.MeshBasicMaterial({ map: t, transparent: true, depthWrite: false }));
      shown_by(m.material); fars.push(m);
      m.position.set(d * ((x0 + x1) / 2 - CX) / F, EYE + d * (CY - (y0 + y1) / 2) / F, -d);
      m.renderOrder = clear ? -0.5 : -0.8;
      scene.add(m);
    });
  }
  function around() {                                                              // (the far view, all round the eye)
    return picture('far/' + (touch || gl.capabilities.maxTextureSize < 8192 ? 'panorama_4096.webp' : 'panorama.webp')).then(function (t) {
      if (!t) return;
      t.encoding = T.sRGBEncoding; t.generateMipmaps = false; t.minFilter = T.LinearFilter; t.wrapS = T.RepeatWrapping;
      round = new T.Mesh(new T.SphereGeometry(9000, 64, 40).scale(-1, 1, 1).rotateY(-Math.PI / 2), new T.MeshBasicMaterial({ map: t, side: T.DoubleSide, depthWrite: false, depthTest: false }));
      round.renderOrder = -3; round.frustumCulled = false;
      shown_by(round.material); scene.add(round);
    });
  }
  var probe = null;                                                                // (how much the lamps light each place: for who stands there)
  function probes(u) {
    return picture(u).then(function (t) {
      if (!t) return;
      var c = document.createElement('canvas'), g;
      c.width = t.image.width; c.height = t.image.height; g = c.getContext('2d'); g.drawImage(t.image, 0, 0);
      probe = g.getImageData(0, 0, c.width, c.height);
    });
  }
  function lit_at(x, y, z, to) {                                                   // (the sky's light and the lamps' there, 1 about the middle of the road)
    var u = Math.floor((x + 12) * 4), v = Math.floor((z + 53) * 4), n = ZONES.indexOf(zone_at(x, y, z)), p = U.kPower.value[n], a = U.kSky.value, b = U.kLamps.value, c = [0, 0, 0];
    if (probe && u >= 0 && v >= 0 && u < probe.width && v < probe.height) c = [0, 1, 2].map(function (i) { var t = probe.data[(v * probe.width + u) * 4 + i] / 255 - 2 / 31; return t > 0 ? (Math.exp(t / (1 - 2 / 31) * 8.2943) - 1) / 250 : 0; });
    if (!(c[0] + c[1] + c[2]) && y < 6 && z < -2 && z > -28 && (x < -5.3 || x > 4.7)) c = [.1, .07, .045];      // (in a shop)
    c = c.map(function (q) { return Math.min(6, q * 30) * p; });
    return to.setRGB(a.r * .8 + b.r * c[0], a.g * .8 + b.g * c[1], a.b * .8 + b.b * c[2]);
  }
  function weights(u) { return picture(u).then(function (t) { if (t) { t.flipY = false; t.generateMipmaps = false; t.minFilter = T.LinearFilter; } U.kW.value = t; }); }
  function picture(u) { return new Promise(function (ok) { new T.TextureLoader().load(u, ok, undefined, function () { info.errors.push(u); ok(null); }); }); }

  // ---- the light: the sky's, and each building's own
  var ZONES = ['dojo', 'sweets', 'machines', 'redhouse', 'oden', 'arcade', 'ichiraku', 'tower', 'building_b', 'lamp', 'center', 'study', 'end_left', 'end_right'];
  // a file's zones: the first, then those beyond a plane (x, y up, z behind, limit: x*X + y*Y + z*Z > limit)
  var OF = { dojo: ['dojo'], dagashiya: ['sweets'], vending: ['machines'], kirua_house: ['redhouse'], oden: ['oden'], arcade: ['arcade'], ichiraku: ['ichiraku'], tower: ['tower'],
    building_b: ['building_b'], pole: ['lamp'], center: ['center'], end_houses: ['end_left', 'end_right', [1, 0, 0, 0], 'study', [0, 1, 0, 3.9]], char_obaachan: ['sweets'], char_cat: ['end_right'], char_coder: ['study'] };
  var U = { kSky: { value: new T.Color(1, 1, 1) }, kLamps: { value: new T.Color(1, 1, 1) }, kPower: { value: ZONES.map(function () { return 1; }).concat([1, 1]) }, kView: { value: null },
    kW: { value: null } };
  var plain = [], tinted = { sky: new T.Color(1, 1, 1), lamps: new T.Color(1, 1, 1) };
  var CODE = ['#define kZ (2./31.)', '#define kL 8.294300', '#define kQ 4.110874',                         // (kit.light_code: log(1 + 16*250), log(1 + 2*30))
    'uniform highp sampler3D kView; uniform sampler2D kLampMap, kSkyMap, kWet; uniform vec3 kSky, kLamps; uniform float kPower[16]; uniform float kOwn; uniform vec3 kZone; uniform vec4 kCut1, kCut2; varying vec3 kPos;',
    'vec3 kDec(vec3 c) { vec3 t = c - kZ; return (exp(max(t, 0.) / (1. - kZ) * kL) - 1.) / 250. - (exp(max(-t, 0.) / kZ * kQ) - 1.) / 30.; }',
    'vec3 kEnc(vec3 x) { return kZ + (1. - kZ) * log(1. + max(x, 0.) * 250.) / kL - kZ * log(1. + min(max(-x, 0.), 2.) * 30.) / kQ; }',
    'vec3 kShow(vec3 x) { return texture(kView, (clamp(kEnc(x), 0., 1.) * 31. + .5) / 32.).rgb; }',
    '#ifdef KGROUND', 'uniform sampler2D kW;', '#endif'].join('\n');
  var SUM = ['vec4 kA = texture2D(map, vUv), kB = texture2D(kLampMap, vUv);',
    '#ifdef KGROUND',                                                              // (the ground: by the share each has of it, read from above)
    'vec2 kg = vec2(clamp((kPos.x + 12.) / 24., .004, .996) / 3., clamp((kPos.z + 53.) / 56., 0., 1.)), kh = vec2(1. / 3., 0.);',
    'vec3 k1 = texture2D(kW, kg).rgb, k2 = texture2D(kW, kg + kh).rgb, k3 = texture2D(kW, kg + 2. * kh).rgb;',
    'float kp = (dot(k1, vec3(kPower[0], kPower[1], kPower[2])) + dot(k2, vec3(kPower[4], kPower[5], kPower[6])) + dot(k3, vec3(kPower[9], kPower[10], kPower[12])) + .004) / (dot(k1 + k2 + k3, vec3(1.)) + .004);',
    '#else', 'int ki = int((dot(kPos, kCut1.xyz) > kCut1.w ? kZone.y : dot(kPos, kCut2.xyz) > kCut2.w ? kZone.z : kZone.x) + .5); float kp = kPower[ki];', '#endif',
    '#ifdef KMATTER',                                                              // (its colour alone, and the light it receives)
    'vec3 kc = mix(kA.rgb / 12.92, pow((kA.rgb + .055) / 1.055, vec3(2.4)), step(.04045, kA.rgb)); float kwet = texture2D(kWet, vUv).r;',
    'diffuseColor.rgb = kShow(kc * (1. - .35 * kwet) * (kDec(texture2D(kSkyMap, vUv).rgb) * kSky + kDec(kB.rgb) * kLamps * kp * kOwn));',
    '#else', 'diffuseColor.rgb = kShow(kDec(kA.rgb) * kSky + kDec(kB.rgb) * kLamps * kp * kOwn);', '#endif'].join('\n');
  function shaded(s) {                                                             // (this: the material)
    var k = this.userData.light;
    Object.keys(U).forEach(function (n) { s.uniforms[n] = U[n]; });
    s.uniforms.kLampMap = { value: k.map }; s.uniforms.kSkyMap = { value: k.sky || null }; s.uniforms.kWet = { value: k.wet || null }; s.uniforms.kOwn = k.own; s.uniforms.kZone = { value: k.zone }; s.uniforms.kCut1 = { value: k.cut1 }; s.uniforms.kCut2 = { value: k.cut2 };
    s.vertexShader = 'varying vec3 kPos;\n' + s.vertexShader.replace('#include <project_vertex>', '#include <project_vertex>\n kPos = (modelMatrix * vec4(transformed, 1.)).xyz;');
    s.fragmentShader = CODE + '\n' + s.fragmentShader.replace('#include <map_fragment>', SUM).replace('#include <encodings_fragment>', '');
  }
  function light(m, lamps, zones, ground, sky, wet) {                                        // (a material whose picture is the sky's light, `lamps` the lamps')
    var z = zones || ['dojo'], i = function (n) { return Math.max(0, ZONES.indexOf(n)); }, never = [0, 0, 0, 1], f = new T.Vector4();
    m.map.encoding = lamps.encoding = T.LinearEncoding;
    m.userData = { light: { map: lamps, own: { value: 1 }, zone: new T.Vector3(i(z[0]), i(z[1]), i(z[3])), cut1: f.clone().fromArray(z[2] || never), cut2: f.clone().fromArray(z[4] || never) } };
    if (ground) m.defines = { KGROUND: 1 };
    if (sky) { m.userData.light.sky = sky; m.userData.light.wet = wet; sky.encoding = wet.encoding = T.LinearEncoding; m.defines = Object.assign(m.defines || {}, { KMATTER: 1 }); m.vertexColors = false; }
    m.onBeforeCompile = shaded; m.toneMapped = false; m.needsUpdate = true;
  }
  function shown_by(m, zone, share) {                                              // (a picture as the screen shows it: as much from the sky, as much from a lamp)
    plain.push({ m: m, full: m.color.clone(), zone: ZONES.indexOf(zone), share: share || 0, own: 1 });
    return plain[plain.length - 1];
  }
  function relight() {
    plain.forEach(function (p) {
      var k = (p.zone < 0 ? 1 : U.kPower.value[p.zone]) * p.share * p.own, s = 1 - p.share, a = U.kSky.value, b = U.kLamps.value;
      p.m.color.setRGB(p.full.r * (a.r * s + b.r * k), p.full.g * (a.g * s + b.g * k), p.full.b * (a.b * s + b.b * k));
    });
    halos.forEach(function (o) {
      var c = o.geometry.attributes.color, b = U.kLamps.value, i, k;
      for (i = 0; i < c.count; i++) { k = U.kPower.value[o.userData.zones[i]]; c.setXYZ(i, k * b.r, k * b.g, k * b.b); }
      c.needsUpdate = true;
    });
  }
  function zone_at(x, y, z) {                                                      // (whose lamp is there)
    var d = -z;
    if (d > 40) return x > 0 ? 'end_right' : y > 3.9 ? 'study' : 'end_left';
    if (x < -2.6) return d > 14.2 ? 'oden' : d < 9.3 ? 'dojo' : y > 2.9 ? 'redhouse' : d > 10.6 && x > -5.6 ? 'machines' : 'sweets';
    return d > 20 ? 'center' : x < 3.8 && y > 3 ? 'lamp' : d > 12.6 ? 'building_b' : d < 7.3 ? 'arcade' : y > 4 ? 'tower' : 'ichiraku';
  }

  // ---- the files
  var info = { files: 0, bytes: 0, load: 0, errors: [], screens: [], lights: [] }, sheets = {}, named = {}, halos = [], t0 = performance.now();
  var loader = new T.GLTFLoader();
  function get(u, kind) { return fetch(u).then(function (r) { if (!r.ok) throw new Error(u + ' : ' + r.status); return r[kind](); }); }
  function lighter(t) {                                                            // (half the picture on a phone: a quarter of the memory)
    var i = t.image, c;
    if (!touch || !i || i.width < 1500) return;
    c = document.createElement('canvas'); c.width = i.width / 2; c.height = i.height / 2;
    c.getContext('2d').drawImage(i, 0, 0, c.width, c.height);
    if (i.close) i.close();
    t.image = c;
  }
  function load(f) {
    return get('glb/' + f, 'arrayBuffer').then(function (b) {
      info.bytes += b.byteLength;
      return new Promise(function (ok, no) { loader.parse(b, 'glb/', ok, no); });
    }).then(function (g) {
      var ms = [], id = f.replace('.glb', '');
      g.scene.traverse(function (o) { if (o.isMesh && o.material.userData.lamps !== undefined && ms.indexOf(o.material) < 0) ms.push(o.material); });
      return Promise.all(ms.map(function (m) {
        var d = m.userData, of = function (i) { return g.parser.getDependency('texture', i).then(function (t) { t.flipY = false; return t; }); };
        if (d.matter) return Promise.all([of(d.lamps), of(d.sky), of(d.wet)]).then(function (t) { light(m, t[0], OF[id], id === 'ground', t[1], t[2]); });
        return of(d.lamps).then(function (t) { lighter(t); light(m, t, OF[id], id === 'ground' || id === 'sol'); });
      })).then(function () { return g; });
    }).then(function (g) {
      var id = f.replace('.glb', '');
      info.files++;
      g.scene.traverse(function (o) {
        if (/^(screen|light|sign)_/.test(o.name)) {
          named[o.name] = o;
          (/^l/.test(o.name) ? info.lights : info.screens).push(o.name);
          if (o.isMesh) {
            var k = o.material.userData.light;
            o.material = o.material.clone();
            if (k) { o.material.userData = { light: Object.assign({}, k, { own: { value: 1 } }) }; o.material.onBeforeCompile = shaded; }
            else o.userData.shown = shown_by(o.material, (OF[id] || [])[0], 1);
          }
        } else if (o.isMesh && !o.material.userData.light && o.material.name !== 'halo' && o.material.name !== 'grey' && !o.userData.shown) o.userData.shown = shown_by(o.material);
        if (!o.isMesh) return;
        if (id === 'sol') {                                                        // (the ground with its reflections, true from the painting's place only)
          sol = o; o.material.transparent = true; o.material.depthWrite = false; o.renderOrder = -.3;
          o.material.polygonOffset = true; o.material.polygonOffsetFactor = -2; o.material.polygonOffsetUnits = -8;
        }
        if (o.material.name === 'leaves') { o.material.alphaTest = .42; o.material.alphaToCoverage = true; }
        else if (o.material.name === 'glass' && !o.userData.thin) { o.userData.thin = o.material.opacity = .05; }   // (a clear pane: hardly a veil)
        else if (/^tree_/.test(o.name) && o.material.transparent) o.renderOrder = 1;   // (after the panes, which would be laid over the leaves before them)
        if (o.material.name === 'halo') {
          o.material.blending = T.AdditiveBlending; o.material.depthTest = o.material.depthWrite = false; o.renderOrder = 5; halos.push(o);
          var P = o.geometry.attributes.position, v = new T.Vector3(), zs = [];
          o.updateMatrixWorld(true);
          for (var i = 0; i < P.count; i++) { v.fromBufferAttribute(P, i).applyMatrix4(o.matrixWorld); zs.push(ZONES.indexOf(zone_at(v.x, v.y, v.z))); }
          o.userData.zones = zs; o.material.vertexColors = true;
          o.geometry.setAttribute('color', new T.BufferAttribute(new Float32Array(P.count * 3).fill(1), 3));
        } else if (o.material.name === 'grey') { under(o.material); o.material.color.setScalar(.22); }
        if (o.material.name !== 'leaves' && !o.material.transparent) o.layers.enable(1); // (what one can put something on)
        if (o.material.map) { lighter(o.material.map); o.material.map.anisotropy = Math.min(touch ? 2 : 8, gl.capabilities.getMaxAnisotropy()); gl.initTexture(o.material.map); }
      });
      scene.add(g.scene);
      return g.scene;
    }).catch(function (e) { info.errors.push(f + ' : ' + (e.message || e)); return null; });
  }
  // the lamps' halos away from the painting's place: a soft disc toward the eye at each, hidden by what stands before it
  var discs = [], soft_ = (function () {                                           // ((1 - r*r)^4: it reaches nought without an edge)
    var c = document.createElement('canvas'), g = c.getContext('2d'), d, x, y, r, v;
    c.width = c.height = 128; d = g.createImageData(128, 128);
    for (y = 0; y < 128; y++) for (x = 0; x < 128; x++) {
      r = ((x - 63.5) * (x - 63.5) + (y - 63.5) * (y - 63.5)) / 4032; v = r < 1 ? Math.pow(1 - r, 4) * 255 : 0;
      d.data.set([v, v, v, 255], (y * 128 + x) * 4);
    }
    g.putImageData(d, 0, 0);
    return new T.CanvasTexture(c);
  })();
  [[4.5, 2.44, -10.05, .5, 0xffa468, 'ichiraku'], [4.5, 2.44, -8, .5, 0xffa468, 'ichiraku'], [1.7, 5.52, -8.9, .95, 0x804d38, 'lamp'], [-4.8, 2.35, -16.08, .75, 0xff5a34, 'oden'],
    [-4.92, 2.5, -20.9, .42, 0xff9a60, 'oden'], [-4.92, 2.5, -22.5, .42, 0xff9a60, 'oden'], [4.42, 2.52, -21.8, .45, 0xffac6c, 'center'], [4.42, 2.52, -25.7, .45, 0xffac6c, 'center']].forEach(function (l) {
    var m = new T.Sprite(new T.SpriteMaterial({ map: soft_, color: l[4], blending: T.AdditiveBlending, depthWrite: false, transparent: true }));
    m.scale.setScalar(l[3] * 2); m.renderOrder = 5; m.userData = { at: new T.Vector3(l[0], l[1], l[2]), zone: l[5] };
    m.position.copy(m.userData.at); scene.add(m); discs.push(m);
  });
  function under(m) {                                                              // (what is not baked yet: in grey, a little behind what is)
    m.onBeforeCompile = function (s) {
      s.vertexShader = s.vertexShader.replace('#include <project_vertex>', '#include <project_vertex>\n vec4 kq = projectionMatrix * vec4(mvPosition.xyz * (1. + .12 / max(.5, length(mvPosition.xyz))), 1.); gl_Position.z = kq.z / kq.w * gl_Position.w;');
    };
  }

  // ---- what is under a point of the page, or under a point of the street: read from the depth of a tiny picture
  var tiny = new T.WebGLRenderTarget(3, 3, { minFilter: T.NearestFilter, magFilter: T.NearestFilter }), raw = new Uint8Array(36);
  var deep = new T.MeshDepthMaterial({ depthPacking: T.RGBADepthPacking, side: T.DoubleSide, blending: T.NoBlending });
  var eye2 = new T.PerspectiveCamera(), down = new T.OrthographicCamera(-0.03, 0.03, 0.03, -0.03, 0, 30), white = new T.Color(1, 1, 1), M = new T.Matrix4();
  eye2.matrixAutoUpdate = false; eye2.layers.set(1); down.layers.set(1);
  down.rotation.set(-Math.PI / 2, 0, 0);
  function depths(c) {
    scene.background = null; scene.overrideMaterial = deep;
    gl.setRenderTarget(tiny); gl.setClearColor(white, 1); gl.clear();
    gl.render(scene, c);
    gl.readRenderTargetPixels(tiny, 0, 0, 3, 3, raw);
    gl.setRenderTarget(null);
    scene.background = sky; scene.overrideMaterial = null;
  }
  function depth(i) { i *= 4; return raw[i + 3] / 256 + raw[i + 2] / 65536 + raw[i + 1] / 16777216 + raw[i] / 4294967296; }
  function under_page(px, py) {
    var w = innerWidth / 3, h = innerHeight / 3, x = px / innerWidth * 2 - 1, y = 1 - py / innerHeight * 2, P = [], d, i;
    eye2.matrixWorld.copy(cam.matrixWorld); eye2.matrix.copy(cam.matrix); eye2.matrixWorldInverse.copy(cam.matrixWorldInverse);
    eye2.projectionMatrix.copy(cam.projectionMatrix).premultiply(M.set(w, 0, 0, -x * w, 0, h, 0, -y * h, 0, 0, 1, 0, 0, 0, 0, 1));
    eye2.projectionMatrixInverse.copy(eye2.projectionMatrix).invert();
    depths(eye2);
    for (i = 0; i < 5; i++) {
      var c = [4, 3, 5, 1, 7][i]; d = depth(c);
      if (d > 0.999999) return null;
      P.push(new T.Vector3((c % 3) * 2 / 3 - 2 / 3, (c / 3 | 0) * 2 / 3 - 2 / 3, d * 2 - 1).applyMatrix4(eye2.projectionMatrixInverse).applyMatrix4(cam.matrixWorld));
    }
    return { p: P[0], up: P[2].clone().sub(P[1]).cross(P[4].clone().sub(P[3])).normalize().y };
  }
  function below(x, y, z) {                                                        // (page's axes; the height of what is under it, null for nothing)
    down.position.set(x, y, z); down.updateMatrixWorld(); down.updateProjectionMatrix();
    depths(down);
    var d = depth(4);
    return d > 0.9999 ? null : y - d * 30;
  }

  // ---- the characters: {name, at: a Group standing on its place, yaw, w, h, card}
  var people = [], held = null, blob = (function () {
    var c = document.createElement('canvas'), g = c.getContext('2d'), k = g.createRadialGradient(64, 64, 0, 64, 64, 64);
    c.width = c.height = 128;
    k = g.createRadialGradient(64, 64, 0, 64, 64, 64);
    [[0, .62], [.35, .5], [.7, .16], [1, 0]].forEach(function (s) { k.addColorStop(s[0], 'rgba(8,5,18,' + s[1] + ')'); });
    g.fillStyle = k; g.fillRect(0, 0, 128, 128);
    return new T.CanvasTexture(c);
  })();
  var WHO = { char_obaachan: 'la vieille dame', char_cat: 'le chat', char_coder: 'l\'homme au bureau' };
  function person(name, body, x, y, z, w, h, d, flat) {
    var g = new T.Group(), s = new T.Mesh(new T.PlaneGeometry(1, 1).rotateX(-Math.PI / 2), new T.MeshBasicMaterial({ map: blob, transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -8 }));
    g.add(body); g.position.set(x, y, z);
    s.scale.set(w * 1.35, 1, (flat ? w * .8 : d * 1.35)); s.renderOrder = .5;
    scene.add(g, s);
    var o = { name: name, at: g, body: body, shade: s, yaw: 0, flip: false, w: w, h: h, d: d, flat: flat, home: g.position.clone(), moved: false, floor: y };
    s.visible = !flat;
    people.push(o); named[name] = g;
    return o;
  }
  function solid(f) {
    return load(f).then(function (g) {
      if (!g) return;
      var b = new T.Box3().setFromObject(g), c = b.getCenter(new T.Vector3()), s = b.getSize(new T.Vector3()), n = f.replace('.glb', '');
      g.traverse(function (o) { o.layers.disable(1); if (o.isMesh && o.material.transparent) o.renderOrder = .6; });
      g.position.set(-c.x, -b.min.y, -c.z);
      person(n, g, c.x, b.min.y, c.z, s.x, s.y, s.z, false);
    });
  }
  function place(o, x, y, z) { o.at.position.set(x, y, z); o.floor = y; o.moved = true; o.shade.visible = true; }
  function keep() {
    try { localStorage.setItem('rue-places', JSON.stringify(people.filter(function (o) { return o.moved; }).map(function (o) { var p = o.at.position; return [o.name, p.x, p.y, p.z, o.yaw, o.flip]; }))); } catch (e) { }
  }
  function kept() {
    try {
      JSON.parse(localStorage.getItem('rue-places') || '[]').forEach(function (r) {
        people.forEach(function (o) { if (o.name === r[0] && r.slice(1, 5).every(isFinite)) { place(o, r[1], r[2], r[3]); o.yaw = r[4]; o.flip = !!r[5]; } });
      });
    } catch (e) { }
  }
  function home(o) { o.at.position.copy(o.home); o.floor = o.home.y; o.yaw = o.start || 0; o.flip = false; o.moved = false; o.shade.visible = !o.flat; }
  var ray = new T.Ray(), box = new T.Box3(), hit = new T.Vector3(), inv = new T.Matrix4();
  function line(px, py) {
    ray.origin.copy(cam.position);
    ray.direction.set(px / innerWidth * 2 - 1, 1 - py / innerHeight * 2, .5).applyMatrix4(cam.projectionMatrixInverse).applyMatrix4(cam.matrixWorld).sub(cam.position).normalize();
  }
  function who(px, py, seen) {                                                     // (the character under the pointer, unless a wall hides it)
    var best = null, far = 1e9;
    line(px, py);
    people.forEach(function (o) {
      var g = ray.clone().applyMatrix4(inv.copy(o.at.matrixWorld).invert()), m = o.flat ? .04 : .05;
      box.min.set(-o.w / 2 - m, -m, -o.d / 2); box.max.set(o.w / 2 + m, o.h + m, o.d / 2);
      if (g.intersectBox(box, hit)) { var d = hit.distanceTo(g.origin); if (d < far) { far = d; best = o; } }
    });
    if (best && seen) { var u = under_page(px, py); if (u && u.p.distanceTo(cam.position) < far - .35) return null; }
    return best;
  }
  function carry(px, py) {
    var u = under_page(px, py), o = held, x, y, z;
    if (u && u.p.distanceTo(cam.position) < 70) {
      x = u.p.x; y = u.p.y; z = u.p.z;
      if (Math.abs(u.up) < .6) {                                                   // (a wall: at its foot, on this side)
        var k = .28 / Math.max(.01, Math.hypot(ray.direction.x, ray.direction.z));
        line(px, py); x -= ray.direction.x * k; z -= ray.direction.z * k;
        y = below(x, y + .06, z);
      }
      if (y === null) y = cell(x, -z);
    } else {
      line(px, py);
      x = cam.position.x + ray.direction.x * 5; z = cam.position.z + ray.direction.z * 5; y = cell(x, -z);
    }
    if (y === null || y === undefined) return;
    place(o, x, y, z);
  }
  function take(o) {
    held = o; o.was = [o.at.position.clone(), o.yaw, o.flip, o.moved]; cv.classList.add('hold');
    tell(touch ? 'Touchez l\'endroit où poser ' + WHO[o.name] : 'Cliquez pour poser ' + WHO[o.name] + ' ; molette ou ' + key('KeyQ') + ' / ' + key('KeyE') + ' pour tourner, Échap pour annuler');
    el('turn').hidden = !touch; el('away').hidden = !o.file;
  }
  function put(back) {
    var o = held; if (!o) return;
    if (back) { if (o.was[3]) { place(o, o.was[0].x, o.was[0].y, o.was[0].z); o.yaw = o.was[1]; o.flip = o.was[2]; } else home(o); }
    held = null; cv.classList.remove('hold'); el('turn').hidden = true;
    tell(back ? 'Annulé' : 'Posé', 1500); keep();
  }
  function turn(d) { if (!held) return; if (held.flat) held.flip = d > 0; else held.yaw += d * Math.PI / 12; held.moved = true; }

  // ---- keys, by their place on the keyboard
  var down_ = {}, names = { KeyW: 'Z', KeyA: 'Q', KeyS: 'S', KeyD: 'D', KeyQ: 'A', KeyE: 'E' };
  if (navigator.keyboard && navigator.keyboard.getLayoutMap) navigator.keyboard.getLayoutMap().then(function (m) { for (var k in names) if (m.get(k)) names[k] = m.get(k).toUpperCase(); }, function () { });
  function key(k) { return names[k]; }
  function help(ms) {
    tell(touch ? 'Pouce gauche : marcher. Pouce droit : regarder. Touchez un personnage pour le déplacer.'
      : key('KeyW') + ' ' + key('KeyA') + ' ' + key('KeyS') + ' ' + key('KeyD') + ' ou flèches : marcher (Maj : plus vite). Glissez la souris : regarder. Cliquez un personnage pour le déplacer.', ms || 9000);
  }
  addEventListener('keydown', function (e) {
    if (e.ctrlKey || e.metaKey || e.altKey) return;
    if (/^Arrow/.test(e.code)) e.preventDefault();
    down_[e.code] = true;
    if (e.code === 'Escape') put(true);
    if (e.code === 'Delete') dismiss();
    if (held && (e.code === 'KeyQ' || e.code === 'KeyE')) turn(e.code === 'KeyQ' ? -1 : 1);
  });
  addEventListener('keyup', function (e) { down_[e.code] = false; });
  addEventListener('blur', function () { down_ = {}; });

  // ---- the mouse and the fingers
  var looks = null, walks = null, stick = { x: 0, y: 0 }, last = null, vy = 0;
  function gaze(dx, dy) {
    var k = (touch ? .0052 : .0034) * 800 / Math.max(600, innerHeight);
    me.yaw += dx * k; me.pitch = clamp(me.pitch + dy * k, -1.35, 1.35); vy = dx * k; go = null;
  }
  cv.addEventListener('pointerdown', function (e) {
    if (e.button > 0) return;
    var p = { id: e.pointerId, x: e.clientX, y: e.clientY, x0: e.clientX, y0: e.clientY, t: e.timeStamp, far: false };
    cv.focus({ preventScroll: true });
    if (e.pointerType !== 'mouse' && e.clientX < innerWidth * .45 && !walks) walks = p; else if (!looks) looks = p; else return;
    try { cv.setPointerCapture(e.pointerId); } catch (x) { }
  });
  cv.addEventListener('pointermove', function (e) {
    if (e.pointerType === 'mouse') last = [e.clientX, e.clientY];
    var p = walks && walks.id === e.pointerId ? walks : looks && looks.id === e.pointerId ? looks : null;
    if (!p) return;
    if (Math.hypot(e.clientX - p.x0, e.clientY - p.y0) > (touch ? 12 : 5)) p.far = true;
    if (p === looks) { if (p.far) { gaze(e.clientX - p.x, e.clientY - p.y); cv.classList.add('look'); } }
    else if (p.far) {
      var dx = e.clientX - p.x0, dy = e.clientY - p.y0, k = Math.max(50, Math.hypot(dx, dy)), s = el('stick');
      stick.x = dx / k; stick.y = -dy / k;
      s.hidden = false; s.style.left = p.x0 + 'px'; s.style.top = p.y0 + 'px';
      s.firstElementChild.style.transform = 'translate(' + stick.x * 46 + 'px,' + -stick.y * 46 + 'px)';
    }
    p.x = e.clientX; p.y = e.clientY;
  });
  function up(e) {
    var p = walks && walks.id === e.pointerId ? walks : looks && looks.id === e.pointerId ? looks : null;
    if (!p) return;
    if (p === walks) { walks = null; stick.x = stick.y = 0; el('stick').hidden = true; } else { looks = null; cv.classList.remove('look'); }
    if (p.far || e.type === 'pointercancel' || e.timeStamp - p.t > 600 || !api.ready) return;
    if (held) { carry(e.clientX, e.clientY); if (e.pointerType === 'mouse') put(); }
    else if (!(heard.click && heard.click.length && call('click', touched(e.clientX, e.clientY)))) { var o = who(e.clientX, e.clientY, true); if (o) take(o); }
  }
  cv.addEventListener('pointerup', up);
  cv.addEventListener('pointercancel', up);
  cv.addEventListener('wheel', function (e) { e.preventDefault(); if (held) turn(e.deltaY > 0 ? 1 : -1); }, { passive: false });
  cv.addEventListener('contextmenu', function (e) { e.preventDefault(); });
  el('tl').onclick = function () { turn(-1); }; el('tr').onclick = function () { turn(1); }; el('put').onclick = function () { put(); };
  el('ask').onclick = function () { help(12000); };
  el('home').onclick = function () { held = null; cv.classList.remove('hold'); el('turn').hidden = true; people.forEach(home); keep(); tell('Chacun est revenu à sa place', 2000); };
  el('back').onclick = function () {
    me.yaw = Math.atan2(Math.sin(me.yaw), Math.cos(me.yaw));
    go = { t: 0, ms: calm ? 1 : 1100, from: Object.assign({}, me) };
  };

  // ---- what other scripts hang on: each picture, a click, things and persons of their own
  var heard = {}, mixers = [];
  function call(what, a, b) { return (heard[what] || []).slice().reduce(function (r, f) { try { return f(a, b) === true || r; } catch (e) { console.error(e); return r; } }, false); }
  function touched(px, py) {
    var c = new T.Raycaster(), o, h, m;
    line(px, py); c.ray.copy(ray); c.near = .05; c.far = 400; c.camera = cam;
    h = c.intersectObjects(scene.children, true).filter(function (h) { return h.object.visible && h.object.renderOrder !== 5 && h.object.renderOrder !== .5; })[0];
    if (!h) return null;
    o = h.object;
    people.forEach(function (p) { for (m = o; m; m = m.parent) if (m === p.at) h.name = p.name; });
    for (m = o; !h.name && m; m = m.parent) if (m.name && named[m.name]) h.name = m.name;
    return { name: h.name || o.name, point: h.point, object: o, distance: h.distance };
  }
  function lamplit(h, o) {                                                         // (a body of ordinary materials: lit as the place it stands in)
    var ms = [], sun;
    o.traverse(function (m) { if (m.isMesh) [].concat(m.material).forEach(function (q) { if (q.color && !q.isMeshBasicMaterial && ms.indexOf(q) < 0) ms.push(q); }); });
    if (!ms.length) return;
    if (!lamplit.sun) {                                                            // (the street itself carries its light in its pictures: these touch only what is added)
      sun = lamplit.sun = new T.DirectionalLight(0xffb8a0, .16); sun.position.set(.6, .5, -1);
      scene.add(sun, new T.HemisphereLight(0xc8b4ff, 0x5a4a58, .17));
    }
    ms = ms.map(function (m) { return { m: m, full: m.color.clone() }; });
    h.off = viewer.on('frame', function () { var p = h.person.at.position, c = lit_at(p.x, p.y, p.z, lamplit.c = lamplit.c || new T.Color()); ms.forEach(function (q) { q.m.color.copy(q.full).multiply(c); }); });
  }
  function add(o, how) {                                                           // (carry: a person one picks up, standing at its feet; clips: its animations)
    how = how || {};
    var n = how.name || o.name || 'thing', mix, now_, h = { object: o, play: function (clip, fade) {
      var c = T.AnimationClip.findByName(how.clips || [], clip), a;
      if (!c) return null;
      a = (mix = mix || new T.AnimationMixer(o)).clipAction(c).reset().play();
      if (mixers.indexOf(mix) < 0) mixers.push(mix);
      if (now_ && now_ !== a) a.crossFadeFrom(now_, fade === undefined ? .3 : fade); now_ = a;
      return a;
    }, stop: function () { if (mix) mix.stopAllAction(); now_ = null; }, remove: function () {
      h.stop(); if (h.off) h.off(); mixers = mixers.filter(function (x) { return x !== mix; }); delete named[n];
      if (h.person) { scene.remove(h.person.at, h.person.shade); people = api.people = people.filter(function (p) { return p !== h.person; }); } else scene.remove(o);
    } };
    if (how.carry) {
      var p = o.position.clone(), b, s;
      o.position.set(0, 0, 0); o.updateMatrixWorld(true);
      b = new T.Box3().setFromObject(o); s = how.size || b.getSize(new T.Vector3());
      h.person = person(n, o, p.x, p.y, p.z, s.x, how.height || s.y, s.z, false); WHO[n] = how.label || n;
      kept();
      lamplit(h, o);
    } else { scene.add(o); named[n] = o; if (how.pick) o.traverse(function (m) { if (m.isMesh) m.layers.enable(1); }); }
    return h;
  }

  // ---- one's own files: characters on the places kept for them, pictures on the boards
  var slots = [], mine = {}, store = new Promise(function (ok) {
    try {
      var q = indexedDB.open('rue', 1);
      q.onupgradeneeded = function () { q.result.createObjectStore('fichiers'); };
      q.onsuccess = function () { ok(q.result); }; q.onerror = function () { ok(null); };
    } catch (e) { ok(null); }
  });
  function keep_file(k, v) { return store.then(function (d) { if (!d) return; var t = d.transaction('fichiers', 'readwrite').objectStore('fichiers'); if (v) t.put(v, k); else t.delete(k); }); }
  function kept_files() {
    return store.then(function (d) {
      return new Promise(function (ok) {
        if (!d) return ok([]);
        var l = [], c = d.transaction('fichiers').objectStore('fichiers').openCursor();
        c.onsuccess = function () { var r = c.result; if (r) { l.push([r.key, r.value]); r.continue(); } else ok(l); };
        c.onerror = function () { ok([]); };
      });
    });
  }
  function bounds(o) {                                                             // (a body as its bones hold it)
    var b = new T.Box3(), v = new T.Vector3();
    o.updateMatrixWorld(true);
    o.traverse(function (m) {
      if (!m.isMesh) return;
      if (!m.isSkinnedMesh) { b.expandByObject(m); return; }
      m.frustumCulled = false; m.skeleton.update();
      for (var n = m.geometry.attributes.position.count, i = 0, k = Math.max(1, Math.floor(n / 1500)); i < n; i += k) {
        v.fromBufferAttribute(m.geometry.attributes.position, i); m.boneTransform(i, v); b.expandByPoint(v.applyMatrix4(m.matrixWorld));
      }
    });
    return b;
  }
  function guest(slot, file) {                                                     // (slot: one of slots; file: a .glb)
    return file.arrayBuffer().then(function (b) { return new Promise(function (ok, no) { new T.GLTFLoader().parse(b, '', ok, no); }); }).then(function (g) {
      var o = g.scene, w = new T.Group(), b = bounds(o), k = slot.height / Math.max(.001, b.max.y - b.min.y), c, s, clip = function (re) { var f = g.animations.filter(function (a) { return re.test(a.name); })[0]; return f && f.name; };
      var sit = slot.seat && clip(/sit|assis/i), name = 'hote_' + slot.name;
      if (!isFinite(k)) throw new Error('vide');
      if (mine[name]) mine[name].remove();
      o.scale.multiplyScalar(k); o.updateMatrixWorld(true); b = bounds(o); c = b.getCenter(new T.Vector3()); s = b.getSize(new T.Vector3());
      o.position.x -= c.x; o.position.y -= b.min.y; o.position.z -= c.z;
      w.add(o); w.position.set(slot.x, slot.y + (sit ? 0 : slot.seat || 0), slot.z);
      mine[name] = add(w, { name: name, carry: true, clips: g.animations, size: s, label: file.name ? file.name.replace(/\.glb$/i, '') : 'votre personnage' });
      mine[name].person.start = mine[name].person.yaw = slot.yaw; kept();
      mine[name].person.file = name;
      (mine[name].play(sit || clip(/idle|repos|attente/i) || (g.animations[0] || {}).name));
      return mine[name];
    });
  }
  function board(name, file) {
    var m = named[name], u = URL.createObjectURL(file);
    return picture(u).then(function (t) {
      URL.revokeObjectURL(u);
      if (!t || !m) return;
      t.flipY = false; t.encoding = T.sRGBEncoding; t.anisotropy = 4;
      m.material.map = t; m.material.transparent = true; m.material.alphaTest = .02;
      if (m.userData.shown) { m.userData.shown.full.set(0xffffff); relight(); }
      m.material.needsUpdate = true;
    });
  }
  function near_slot(p) { return slots.slice().sort(function (a, b) { return Math.hypot(a.x - p.x, a.y - p.y, a.z - p.z) - Math.hypot(b.x - p.x, b.y - p.y, b.z - p.z); })[0]; }
  function received(files, px, py) {
    [].forEach.call(files, function (f) {
      if (/\.glb$/i.test(f.name)) {
        var h = touched(px, py), free = slots.filter(function (s) { return !mine['hote_' + s.name]; }), p = h ? h.point : cam.position, s;
        s = near_slot(p); if (mine['hote_' + s.name] && free.length && Math.hypot(s.x - p.x, s.y - p.y, s.z - p.z) > 1.5) s = free.sort(function (a, b) { return Math.hypot(a.x - p.x, a.z - p.z) - Math.hypot(b.x - p.x, b.z - p.z); })[0];
        tell('Lecture de ' + f.name + '…');
        guest(s, f).then(function () { keep_file('slot:' + s.name, f); tell(f.name + ' : posé sur ' + s.label, 5000); }, function () { tell(f.name + ' : fichier illisible', 5000); });
      } else if (/^image\//.test(f.type)) {
        var c = touched(px, py), at = c ? c.point : cam.position, l = Object.keys(named).filter(function (n) { return /^sign_/.test(n); }), v = new T.Vector3();
        if (!l.length) return tell('Aucun panneau n\'attend d\'image', 4000);
        var n = c && /^sign_/.test(c.name) ? c.name : l.sort(function (a, b) { return named[a].getWorldPosition(v).distanceTo(at) - named[b].getWorldPosition(v).distanceTo(at); })[0];
        board(n, f).then(function () { keep_file(n, f); tell(f.name + ' : posée sur le panneau', 4000); });
      } else tell('Un fichier .glb pour un personnage, une image pour un panneau', 5000);
    });
  }
  function guests() {
    kept_files().then(function (l) { l.forEach(function (r) {
      var s = slots.filter(function (s) { return 'slot:' + s.name === r[0]; })[0];
      if (s) guest(s, r[1]).catch(function () { }); else if (/^sign_/.test(r[0])) board(r[0], r[1]);
    }); });
  }
  addEventListener('dragover', function (e) { e.preventDefault(); });
  addEventListener('drop', function (e) { e.preventDefault(); if (api.ready && e.dataTransfer) received(e.dataTransfer.files, e.clientX, e.clientY); });
  el('plus').onclick = function () { el('file').click(); };
  el('file').onchange = function () { received(this.files, innerWidth / 2, innerHeight / 2); this.value = ''; };
  function dismiss() {                                                             // (the one carried, when it is one's own)
    var o = held;
    if (!o || !o.file) return;
    held = null; cv.classList.remove('hold'); el('turn').hidden = true;
    mine[o.file].remove(); delete mine[o.file]; keep_file('slot:' + o.file.slice(5), null); keep(); tell('Retiré', 1500);
  }
  el('away').onclick = dismiss;

  // ---- what a script may drive (as on the first page)
  function cut(s, i) { s.map.offset.set((i % s.cols) / s.cols, Math.floor(i / s.cols) / s.rows); s.at = i; }
  var api = window.viewer = {
    ready: false, scene: scene, camera: cam, info: info, people: people, me: me, renderer: gl,
    find: function (n) { return named[n] || null; },
    sheet: function (n, o) {
      var m = named[n];
      if (!m) { info.errors.push('no object named ' + n); return Promise.resolve(null); }
      return picture(o.sheet).then(function (t) {
        if (!t) return null;
        var s = sheets[n] = { map: t, cols: o.cols || 1, rows: o.rows || 1, fps: o.fps || 12, at: 0, held: false };
        s.frames = o.frames || s.cols * s.rows;
        t.flipY = false; t.encoding = T.sRGBEncoding;
        t.wrapS = t.wrapT = T.ClampToEdgeWrapping;
        t.generateMipmaps = false;
        t.minFilter = T.LinearFilter; t.magFilter = o.pixel ? T.NearestFilter : T.LinearFilter;
        t.repeat.set(1 / s.cols, 1 / s.rows);
        if (m.userData.shown) { m.userData.shown.full.set(0xffffff); relight(); } else m.material.color.set(0xffffff);
        m.material.map = t; m.material.opacity = 1; m.material.needsUpdate = true;
        cut(s, 0); return m;
      });
    },
    frame: function (n, i) { var s = sheets[n]; if (s) { s.held = i !== null; if (s.held) cut(s, i % s.frames); } },
    light: function (n, k) {
      var m = named[n];
      if (!m || !m.isMesh) return;
      if (m.material.userData.light) m.material.userData.light.own.value = k; else if (m.userData.shown) { m.userData.shown.own = k; relight(); }
    },
    zones: ZONES,
    power: function (zone, k) { ZONES.forEach(function (n, i) { if (!zone || zone === 'all' || n === zone) U.kPower.value[i] = k; }); relight(); },
    sky: function (r, g, b, k) { k = k === undefined ? 1 : k; U.kSky.value.setRGB(r * k, g * k, b * k); relight(); },
    lamps: function (r, g, b) { U.kLamps.value.setRGB(r, g, b); relight(); },
    on: function (what, f) { (heard[what] = heard[what] || []).push(f); return function () { heard[what] = heard[what].filter(function (x) { return x !== f; }); }; },
    add: add, guest: function (name, file) { return guest(slots.filter(function (s) { return s.name === name; })[0], file); }, slots: function () { return slots; }, board: board, lit_at: function (x, y, z) { return lit_at(x, y, z, new T.Color()); },
    stand: function (x, y, yaw, pitch) { go = null; Object.assign(me, { x: x, y: y, yaw: yaw || 0, pitch: pitch || 0, draw: 0, h: TALL + (cell(x, y) || 0) }); },
    drawing: function () { go = null; Object.assign(me, { x: 0, y: 0, h: EYE, yaw: 0, pitch: 0, draw: 1 }); },
    who: function (x, y) { var o = who(x, y, true); return o && o.name; }, cell: cell
  };

  Promise.all([get('glb/manifest.json', 'json'), get('plan.json', 'json'), get('plan.bin', 'arrayBuffer'), get('figures/slots.json', 'json'), get('screens/screens.json', 'json').catch(function () { return {}; }), get('view.bin', 'arrayBuffer'), weights('ground_w.webp'), probes('ground_p.webp')]).then(function (r) {
    var m = r[0], s = r[4], all = [];
    slots = r[3];
    plan = r[1]; plan.b = new Uint8Array(r[2]);
    var rgb = new Uint8Array(r[5]), rgba = new Uint8Array(32 * 32 * 32 * 4).fill(255), i, v;
    for (i = 0; i < 32768; i++) { rgba[i * 4] = rgb[i * 3]; rgba[i * 4 + 1] = rgb[i * 3 + 1]; rgba[i * 4 + 2] = rgb[i * 3 + 2]; }
    v = U.kView.value = new T.DataTexture3D(rgba, 32, 32, 32);
    v.format = T.RGBAFormat; v.type = T.UnsignedByteType; v.minFilter = v.magFilter = T.LinearFilter; v.unpackAlignment = 1; v.needsUpdate = true;
    s = s.screens && !s.screens.sheet ? s.screens : s;
    function screens(l) { return Promise.all(Object.keys(s).filter(function (k) { return s[k] && s[k].sheet && named[k] && !sheets[k]; }).map(function (k) { return api.sheet(k, Object.assign({}, s[k], { sheet: 'screens/' + s[k].sheet })); })); }
    return Promise.all([around(), card('ciel.webp', -60, -60, 1516, 660, 11000), card('ville.webp', -60, 420, 1516, 720, 400, true)].concat(m.near.map(load), (m.people || []).map(solid))).then(screens).then(function () {
      info.load = Math.round(performance.now() - t0);
      kept(); guests(); api.ready = true; help();
      dispatchEvent(new Event('viewer-ready'));
      return (m.then || []).reduce(function (p, f) { return p.then(function () { return load(f); }); }, Promise.resolve());
    }).then(screens);
  }).then(function () {
    info.all = Math.round(performance.now() - t0); api.whole = true;
    kept_files().then(function (l) { l.forEach(function (r) { if (/^sign_/.test(r[0]) && named[r[0]]) board(r[0], r[1]); }); }); times.length = 0;
    if (info.errors.length) tell('Une partie manque : ' + info.errors[0]);
    dispatchEvent(new Event('viewer-whole'));
  }).catch(function (e) { info.errors.push(String(e.message || e)); tell(location.protocol === 'file:' ? 'À ouvrir depuis un serveur (http), pas depuis un fichier.' : 'Chargement impossible : ' + (e.message || e)); });

  // ---- every picture, and the count
  var times = [], before = 0, told = 0, shown = true, fps = el('fps'), eased = 0;
  try { shown = localStorage.getItem('rue-ips') !== '0'; } catch (e) { }
  function count() {
    var s = times.slice().sort(function (a, b) { return a - b; }), n = s.length, sum = s.reduce(function (a, b) { return a + b; }, 0);
    api.fps = n ? Math.round(1000 * n / sum) : 0;
    fps.textContent = shown ? api.fps + ' images/s · ' + (info.bytes / 1e6).toFixed(1).replace('.', ',') + ' Mo ×' : 'i/s';
    fps.setAttribute('aria-pressed', shown);
    if (api.whole && n >= 120 && api.fps < 42 && ratio > .8 && !q.get('dpr')) { ratio = Math.max(.75, ratio * .8); size(); times.length = 0; }   // (too slow: fewer pixels)
  }
  fps.onclick = function () { shown = !shown; try { localStorage.setItem('rue-ips', shown ? '1' : '0'); } catch (e) { } count(); };
  document.addEventListener('visibilitychange', function () { before = 0; times.length = 0; down_ = {}; });
  var speed = { x: 0, y: 0 };
  function move(dt) {
    var d = down_, on = function (a, b) { return (d[a] ? 1 : 0) - (d[b] ? 1 : 0); };
    var f = clamp(on('KeyW', 'KeyS') + on('ArrowUp', 'ArrowDown') + stick.y, -1, 1), r = clamp(on('KeyD', 'KeyA') + stick.x, -1, 1), a = on('ArrowLeft', 'ArrowRight');
    var n = Math.hypot(f, r), v = (d.ShiftLeft || d.ShiftRight || Math.hypot(stick.x, stick.y) > .97 ? RUN : WALK) / Math.max(1, n), k = 1 - Math.exp(-dt / .09);
    if (a) { me.yaw += a * 1.7 * dt; go = null; }
    if (n || a) go = null;
    if (!looks) { me.yaw += vy * Math.min(1, dt * 60) * .5; } vy *= Math.exp(-dt / .07);
    speed.x += ((Math.cos(me.yaw) * r - Math.sin(me.yaw) * f) * v - speed.x) * k;
    speed.y += ((Math.cos(me.yaw) * f + Math.sin(me.yaw) * r) * v - speed.y) * k;
    if (Math.hypot(speed.x, speed.y) > .01) step(speed.x * dt, speed.y * dt);
    if (go) {
      go.t += dt * 1000;
      var s = soft(go.t / go.ms), g = go.from;
      me.x = g.x * (1 - s); me.y = g.y * (1 - s); me.h = g.h + (EYE - g.h) * s; me.yaw = g.yaw * (1 - s); me.pitch = g.pitch * (1 - s); me.draw = g.draw + (1 - g.draw) * s;
      if (s >= 1) go = null;
    } else {
      var away = n || a || Math.hypot(me.x, me.y) > .05 || Math.abs(me.yaw) + Math.abs(me.pitch) > .002;
      if (away) { me.draw = Math.max(0, me.draw - dt / .7); me.h += (TALL + (cell(me.x, me.y) || 0) - me.h) * (1 - Math.exp(-dt / .12)); }
    }
  }
  function draw(t) {
    requestAnimationFrame(draw);
    var dt = before ? Math.min(100, t - before) : 16;
    if (before) { times.push(t - before); if (times.length > 180) times.shift(); }
    before = t;
    move(dt / 1000);
    mixers.forEach(function (m) { m.update(dt / 1000); });
    if (api.ready) call('frame', dt / 1000, t);
    look();
    if (held && last && !looks && !touch) carry(last[0], last[1]);
    else if (last && !looks && !held && api.ready && t - eased > 120) { eased = t; cv.classList.toggle('on', !!who(last[0], last[1], false)); }
    var w = soft(Math.hypot(me.x, me.y, me.h - EYE) / 1.5);
    people.forEach(function (o) {
      var p = o.at.position, r = o.yaw;
      if (o.flat) r = Math.atan2(cam.position.x - p.x, cam.position.z - p.z) * (o.moved ? 1 : w);       // (toward the eye; at the painting's place, as painted)
      o.at.rotation.y = r; o.body.scale.x = o.flip ? -1 : 1;
      o.body.position.y = (o.flat ? o.h / 2 : o.body.position.y);
      o.shade.position.set(p.x, o.floor + .012, p.z); o.shade.rotation.y = r;
    });
    if (round) round.position.copy(cam.position);
    fars.forEach(function (m) { m.visible = !round || w < .98; m.material.opacity = round ? 1 - w : 1; });
    discs.forEach(function (m) {
      var p = U.kPower.value[ZONES.indexOf(m.userData.zone)], d = m.userData.at.distanceTo(cam.position);
      m.visible = w > .02 && p > .01; m.material.opacity = .4 * w * Math.min(1.5, p);
      m.position.copy(cam.position).sub(m.userData.at).multiplyScalar(Math.min(.3, .2 / Math.max(.1, d))).add(m.userData.at);      // (a little before its lamp)
    });
    if (sol) { var g = soft(Math.hypot(me.x, me.y) / 4); sol.visible = g < .99; sol.material.opacity = 1 - g; }
    halos.forEach(function (o) { o.visible = w < .98; o.material.color.setScalar(1 - w); });             // (painted for that one place)
    for (var n in sheets) { var s = sheets[n]; if (!s.held && !calm) { var i = Math.floor(t / 1000 * s.fps) % s.frames; if (i !== s.at) cut(s, i); } }
    gl.render(scene, cam);
    if (t - told > 500) { told = t; count(); }
  }
  requestAnimationFrame(draw);
})();
