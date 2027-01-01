/* The trial page of the baked street (tools/world/KIT.md, "To the browser").

   Serve the repository (python3 -m http.server) and open tools/world/viewer/?dir=glb/ : every .glb listed in that folder's
   manifest.json (kit.bake_glb writes it) is shown from the painting's own camera, through a window: the glass is a fixed plane
   8.89 m ahead, the eye moves by at most 0.11 m sideways and 0.06 m in height with the pointer or the phone's tilt.

   ?dir=folder/         the folder of the .glb (default glb/)        ?files=a.glb,b.glb   these only
   ?bench=10            moves by itself for 10 s, then window.result ?free=1              an orbit by dragging, to look round
   ?dpr=1               the pixel ratio (default: the screen's, 2 at most)        ?stats=0   no figures

   Screens: an object named screen_* (kept apart by bake_glb, its picture coordinates 0 to 1 over its face) takes a strip of
   pictures. Either screens.json in the folder:
     {"screen_tv": {"sheet": "tv.webp", "cols": 4, "rows": 2, "frames": 8, "fps": 12, "pixel": true}}
   or from a script: viewer.sheet('screen_tv', {sheet: ..., cols: ..., rows: ..., frames: ..., fps: ...}); viewer.frame(name, i)
   holds one picture. viewer.light('light_sign', 0..1) dims what is named light_*; viewer.find(name) gives the object.
   The event 'viewer-ready' on window says that all is there. */
(function () {
  'use strict';
  var q = new URLSearchParams(location.search), T = THREE;
  var F = 959.5, CX = 700, CY = 615, EYE = 1.41, W = 1456, H = 816;                 // the painting's camera
  var PLANE = 8.89, MX = 0.11, MY = 0.06, NEAR = 0.3, FAR = 14000;
  var dir = (q.get('dir') || 'glb/').replace(/\/?$/, '/'), bench = +q.get('bench') || 0, free = q.get('free') === '1';
  var box = document.getElementById('stats'), tilt = document.getElementById('tilt');
  if (q.get('stats') === '0') box.hidden = true;

  var gl = new T.WebGLRenderer({ antialias: true, powerPreference: 'high-performance' });
  gl.outputEncoding = T.sRGBEncoding;                                              // (the pictures are already in screen colours)
  gl.toneMapping = T.NoToneMapping;
  document.body.appendChild(gl.domElement);
  var scene = new T.Scene(), cam = new T.PerspectiveCamera(), view = null;
  scene.background = new T.Color('#4e3761');

  // ---- the eye: an off-centre view through a fixed glass
  function size() {
    var w = innerWidth, h = innerHeight, a = w / h, vw = W, vh = H;
    if (a > W / H) vh = W / a; else vw = H * a;                                    // (the picture covers the page, cut evenly)
    var x0 = (W - vw) / 2, y0 = (H - vh) / 2;
    view = { l: (x0 - CX) / F, r: (x0 + vw - CX) / F, t: (CY - y0) / F, b: (CY - y0 - vh) / F };
    gl.setPixelRatio(+q.get('dpr') || Math.min(devicePixelRatio || 1, 2));
    gl.setSize(w, h);
  }
  function look(ex, ey) {
    cam.position.set(ex, EYE + ey, 0);
    var n = NEAR, kx = ex / PLANE, ky = ey / PLANE;
    cam.projectionMatrix.makePerspective((view.l - kx) * n, (view.r - kx) * n, (view.t - ky) * n, (view.b - ky) * n, n, FAR);
    cam.projectionMatrixInverse.copy(cam.projectionMatrix).invert();
  }
  addEventListener('resize', size);
  size();

  // ---- the painted sky, read on the poster row by row, on a far wall
  (function () {
    var c = document.createElement('canvas'), g, k;
    c.width = 4; c.height = 1024;
    g = c.getContext('2d');
    k = g.createLinearGradient(0, 0, 0, 1024);
    [[-400, 52, 42, 84], [10, 78, 55, 97], [60, 95, 57, 96], [110, 117, 62, 96], [160, 148, 69, 96], [210, 179, 76, 96], [250, 217, 85, 101], [300, 248, 96, 100],
      [360, 254, 111, 98], [470, 214, 86, 96], [560, 128, 66, 92], [615, 94, 64, 94], [1000, 40, 30, 62]].forEach(function (s) {
      k.addColorStop((s[0] + 400) / 1400, 'rgb(' + s.slice(1).join(',') + ')');
    });
    g.fillStyle = k;
    g.fillRect(0, 0, 4, 1024);
    var t = new T.CanvasTexture(c), D = 12000, m;
    t.encoding = T.sRGBEncoding;
    m = new T.Mesh(new T.PlaneGeometry(D * 4, D * 1400 / F), new T.MeshBasicMaterial({ map: t, depthWrite: false }));
    m.position.set(0, EYE + D * (CY - 300) / F, -D);
    m.renderOrder = -1;
    scene.add(m);
  })();

  // ---- where one looks from
  var aim = { x: 0, y: 0 }, now = { x: 0, y: 0 }, still = matchMedia('(prefers-reduced-motion: reduce)').matches, base = null;
  var orbit = { a: 0.6, e: 0.15, d: 9, x: 4.6, y: 2, z: -9 }, drag = null;
  addEventListener('pointermove', function (e) {
    if (free && drag) {
      orbit.a -= (e.clientX - drag.x) * 0.006; orbit.e = Math.max(-0.2, Math.min(1.4, orbit.e + (e.clientY - drag.y) * 0.005));
      drag = { x: e.clientX, y: e.clientY };
    }
    if (still || e.pointerType === 'touch' && base) return;
    aim.x = (e.clientX / innerWidth * 2 - 1) * MX;
    aim.y = (1 - e.clientY / innerHeight * 2) * MY;
  });
  addEventListener('pointerdown', function (e) { drag = { x: e.clientX, y: e.clientY }; });
  addEventListener('pointerup', function () { drag = null; });
  addEventListener('wheel', function (e) { orbit.d = Math.max(1, Math.min(60, orbit.d * Math.exp(e.deltaY * 0.001))); }, { passive: true });
  function turned(e) {
    if (e.gamma === null || still) return;
    var land = Math.abs(window.orientation || 0) === 90, s = window.orientation === -90 ? -1 : 1;
    var x = land ? e.beta * s : e.gamma, y = land ? -e.gamma * s : e.beta;
    if (!base) base = { x: x, y: y };
    base.x += (x - base.x) * 0.004; base.y += (y - base.y) * 0.004;                 // (the rest position follows the hand, slowly)
    aim.x = Math.max(-1, Math.min(1, (x - base.x) / 22)) * MX;
    aim.y = Math.max(-1, Math.min(1, (base.y - y) / 22)) * MY;
  }
  if (window.DeviceOrientationEvent && matchMedia('(pointer: coarse)').matches) {
    if (DeviceOrientationEvent.requestPermission) {                                 // (an iPhone asks, and only after a touch)
      tilt.hidden = false;
      tilt.onclick = function () {
        DeviceOrientationEvent.requestPermission().then(function (r) {
          if (r === 'granted') { addEventListener('deviceorientation', turned); tilt.hidden = true; } else tilt.textContent = 'Tilt refused: drag to look';
        }, function () { tilt.textContent = 'Tilt not available: drag to look'; });
      };
    } else addEventListener('deviceorientation', turned);
  }

  // ---- the files
  var info = { files: 0, bytes: 0, load: 0, errors: [], screens: [], lights: [] }, sheets = {}, named = {}, t0 = performance.now();
  var loader = new T.GLTFLoader(), texLoader = new T.TextureLoader();
  function get(u, kind) {
    return fetch(u).then(function (r) { if (!r.ok) throw new Error(u + ': ' + r.status); return r[kind](); });
  }
  function load(f) {
    return get(dir + f, 'arrayBuffer').then(function (b) {
      info.bytes += b.byteLength;
      return new Promise(function (ok, no) { loader.parse(b, dir, ok, no); });
    }).then(function (g) {
      info.files++;
      g.scene.traverse(function (o) {
        if (/^(screen|light)_/.test(o.name)) {
          named[o.name] = o;
          (o.name[0] === 's' ? info.screens : info.lights).push(o.name);
          if (o.isMesh) o.material = o.material.clone();
        }
        if (o.isMesh && o.material.map) o.material.map.anisotropy = Math.min(4, gl.capabilities.getMaxAnisotropy());
      });
      scene.add(g.scene);
    }).catch(function (e) { info.errors.push(f + ': ' + (e.message || e)); });
  }
  (q.get('files') ? Promise.resolve({ files: q.get('files').split(',') }) : get(dir + 'manifest.json', 'json')).then(function (m) {
    return Promise.all(m.files.map(load));
  }).then(function () {
    return q.get('files') ? {} : get(dir + 'screens.json', 'json').catch(function () { return {}; });       // (none: no strip yet)
  }).then(function (s) {
    Object.keys(s).forEach(function (k) { api.sheet(k, Object.assign({}, s[k], { sheet: dir + s[k].sheet })); });
    info.load = Math.round(performance.now() - t0);
    api.ready = true;
    dispatchEvent(new Event('viewer-ready'));
  }).catch(function (e) { info.errors.push(String(e.message || e)); });

  // ---- what a script may drive
  function cut(s, i) { s.map.offset.set((i % s.cols) / s.cols, Math.floor(i / s.cols) / s.rows); s.at = i; }
  var api = window.viewer = {
    ready: false, scene: scene, camera: cam, info: info,
    find: function (n) { return named[n] || null; },
    sheet: function (n, o) {
      var m = named[n];
      if (!m) { info.errors.push('no object named ' + n); return Promise.resolve(null); }
      return new Promise(function (ok) {
        texLoader.load(o.sheet, function (t) {
          var s = sheets[n] = { map: t, cols: o.cols || 1, rows: o.rows || 1, fps: o.fps || 12, at: 0, held: false };
          s.frames = o.frames || s.cols * s.rows;
          t.flipY = false; t.encoding = T.sRGBEncoding;
          t.wrapS = t.wrapT = T.ClampToEdgeWrapping;
          t.generateMipmaps = false;
          t.minFilter = T.LinearFilter; t.magFilter = o.pixel ? T.NearestFilter : T.LinearFilter;
          t.repeat.set(1 / s.cols, 1 / s.rows);
          m.material.map = t; m.material.color.set(0xffffff); m.material.opacity = 1; m.material.needsUpdate = true;
          cut(s, 0); ok(m);
        }, undefined, function () { info.errors.push('no picture ' + o.sheet); ok(null); });
      });
    },
    frame: function (n, i) { var s = sheets[n]; if (s) { s.held = i !== null; if (s.held) cut(s, i % s.frames); } },
    light: function (n, k) {
      var m = named[n];
      if (!m || !m.isMesh) return;
      if (!m.userData.full) m.userData.full = m.material.color.clone();
      m.material.color.copy(m.userData.full).multiplyScalar(k);
    },
    eye: function (x, y) { aim.x = x; aim.y = y; now.x = x; now.y = y; }
  };

  // ---- every picture, and the figures
  var times = [], last = 0, told = 0, began = 0;
  function figures() {
    var s = times.slice().sort(function (a, b) { return a - b; }), n = s.length, sum = s.reduce(function (a, b) { return a + b; }, 0), r = gl.info.render;
    return { fps: n ? +(1000 * n / sum).toFixed(1) : 0, slow: n ? +(1000 / s[Math.floor(n * 0.95)]).toFixed(1) : 0, calls: r.calls, triangles: r.triangles,
      mb: +(info.bytes / 1048576).toFixed(2), files: info.files, load: info.load, size: gl.domElement.width + ' x ' + gl.domElement.height, errors: info.errors.slice() };
  }
  function draw(t) {
    requestAnimationFrame(draw);
    if (last) { times.push(t - last); if (times.length > (bench ? 5000 : 180)) times.shift(); }
    var dt = last ? Math.min(100, t - last) : 16;
    last = t;
    if (bench && api.ready && !window.result) {
      if (!began) { began = t; times.length = 0; }
      aim.x = Math.sin((t - began) / 900) * MX; aim.y = Math.sin((t - began) / 1300) * MY;
      if (t - began > bench * 1000) window.result = figures();
    }
    var k = 1 - Math.exp(-dt / 110);
    now.x += (aim.x - now.x) * k; now.y += (aim.y - now.y) * k;
    if (free) {
      cam.fov = 40; cam.aspect = innerWidth / innerHeight; cam.near = NEAR; cam.far = FAR; cam.updateProjectionMatrix();
      cam.position.set(orbit.x + Math.sin(orbit.a) * Math.cos(orbit.e) * orbit.d, orbit.y + Math.sin(orbit.e) * orbit.d, orbit.z + Math.cos(orbit.a) * Math.cos(orbit.e) * orbit.d);
      cam.lookAt(orbit.x, orbit.y, orbit.z);
    } else look(now.x, now.y);
    for (var n in sheets) { var s = sheets[n]; if (!s.held) { var i = Math.floor(t / 1000 * s.fps) % s.frames; if (i !== s.at) cut(s, i); } }
    gl.render(scene, cam);
    if (t - told > 500) {
      told = t;
      var f = figures();
      box.textContent = f.fps + ' fps, ' + f.slow + ' at the slowest 5 %\n' + f.files + ' files, ' + f.mb + ' MB, in ' + f.load + ' ms\n' + f.triangles + ' triangles, ' + f.calls + ' draws\n' + f.size
        + (info.screens.length ? '\n' + info.screens.length + ' screens' : '') + (f.errors.length ? '\n' + f.errors.join('\n') : '');
    }
  }
  requestAnimationFrame(draw);
})();
