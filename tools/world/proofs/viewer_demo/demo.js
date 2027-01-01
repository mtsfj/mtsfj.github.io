/* The street, baked (tools/world/KIT.md, "To the browser"), seen through the painting's window: the glass is a
   fixed plane 8.89 m ahead, the eye moves by at most 0.11 m sideways and 0.06 m in height, with the phone's tilt, a finger or the
   mouse. A narrow page shows a part of the painting, as the site does (its full height, in a window 560 px wide at most); dragging
   glides that window along the street.

   glb/manifest.json lists the buildings. screens/screens.json, when there is one, gives the strips of the objects named screen_*:
     {"screen_arcade_1": {"sheet": "a1.webp", "cols": 4, "rows": 2, "frames": 8, "fps": 12, "pixel": true}, ...}
   (under "screens" too), the pictures beside it. From a script: viewer.sheet(name, {...}), viewer.frame(name, i or null),
   viewer.light(name, 0..1) for what is named light_*, viewer.find(name); 'viewer-ready' on window when all is there.
   ?dpr=1 sets the pixel ratio (the screen's otherwise, 2 at most); ?x=728 the middle of a narrow page, in painting px. */
(function () {
  'use strict';
  var T = THREE, q = new URLSearchParams(location.search), el = function (i) { return document.getElementById(i); };
  var F = 959.5, CX = 700, CY = 615, EYE = 1.41, W = 1456, H = 816;                 // the painting's camera
  var PLANE = 8.89, MX = 0.11, MY = 0.06, NEAR = 0.3, FAR = 14000, NARROW = 560;
  var say = el('say'), tilt = el('tilt'), box = el('fps'), calm = matchMedia('(prefers-reduced-motion: reduce)').matches, touch = matchMedia('(pointer: coarse)').matches;
  var hush = 0;
  function tell(t, ms) { say.textContent = t; say.className = ''; clearTimeout(hush); if (ms) hush = setTimeout(function () { say.className = 'off'; }, ms); }

  var gl;
  try { gl = new T.WebGLRenderer({ antialias: true, powerPreference: 'high-performance' }); } catch (e) { tell('Cet appareil ne permet pas l\'affichage en 3D (WebGL).'); return; }
  gl.outputEncoding = T.sRGBEncoding;                                              // (the pictures are already in screen colours)
  gl.toneMapping = T.NoToneMapping;
  document.body.insertBefore(gl.domElement, document.body.firstChild);
  var scene = new T.Scene(), cam = new T.PerspectiveCamera();
  scene.background = new T.Color('#4e3761');
  cam.matrixAutoUpdate = true;

  // ---- the window on the painting: vw x vh of its px, its middle at mid
  var vw = W, vh = H, mid = +q.get('x') || 448 + NARROW / 2, want = mid, speed = 0;
  function size() {
    var w = innerWidth, h = innerHeight, k = Math.max(w / W, h / H);
    vw = w / k; vh = h / k;
    gl.setPixelRatio(+q.get('dpr') || Math.min(devicePixelRatio || 1, 2));
    gl.setSize(w, h, false);
    want = hold(want); mid = hold(mid);
  }
  function hold(x) { return Math.max(vw / 2, Math.min(W - vw / 2, x)); }
  function look(ex, ey) {
    var x0 = mid - vw / 2, y0 = (H - vh) / 2, n = NEAR, kx = ex / PLANE, ky = ey / PLANE;
    cam.position.set(ex, EYE + ey, 0);
    cam.projectionMatrix.makePerspective(((x0 - CX) / F - kx) * n, ((x0 + vw - CX) / F - kx) * n, ((CY - y0) / F - ky) * n, ((CY - y0 - vh) / F - ky) * n, n, FAR);
    cam.projectionMatrixInverse.copy(cam.projectionMatrix).invert();
  }
  addEventListener('resize', size);
  size();

  // ---- the painted sky, read on the painting row by row, on a far wall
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

  // ---- the far: the sky with Fuji, then the town, each baked as one picture from the street's place (nothing there moves with the eye)
  function card(file, x0, y0, x1, y1, d, clear) {                                  // (x0..y1: painting px; d: metres ahead)
    return new Promise(function (ok) {
      new T.TextureLoader().load('far/' + file, function (t) {
        t.encoding = T.sRGBEncoding; t.anisotropy = 4;
        var m = new T.Mesh(new T.PlaneGeometry(d * (x1 - x0) / F, d * (y1 - y0) / F), new T.MeshBasicMaterial({ map: t, transparent: !!clear, depthWrite: false }));
        m.position.set(d * ((x0 + x1) / 2 - CX) / F, EYE + d * (CY - (y0 + y1) / 2) / F, -d);
        m.renderOrder = clear ? -0.5 : -0.8;
        scene.add(m); ok();
      }, undefined, function () { info.errors.push('far/' + file); ok(); });
    });
  }

  // ---- the painted characters, each its own drawing on a flat card at its depth (figures/figures.json, by tools/world/street/figures.py):
  // its pixels as they are, no light, no smoothing
  function figure(c) {
    return new Promise(function (ok) {
      new T.TextureLoader().load('figures/' + c.file, function (t) {
        t.encoding = T.sRGBEncoding; t.magFilter = t.minFilter = T.NearestFilter; t.generateMipmaps = false;
        var k = c.d / F, m = new T.Mesh(new T.PlaneGeometry(c.w * k, c.h * k), new T.MeshBasicMaterial({ map: t, alphaTest: 0.5, transparent: true }));
        m.name = c.name; named[c.name] = m;
        m.position.set(k * (c.x + c.w / 2 - CX), EYE + k * (CY - c.y - c.h / 2), -c.d);
        m.renderOrder = 1;                                                         // (after the panes, as the trees: a door's glass would tint them)
        scene.add(m); ok();
      }, undefined, function () { info.errors.push('figures/' + c.file); ok(); });
    });
  }

  // ---- where one looks from: the mouse, the finger, the tilt
  var aim = { x: 0, y: 0 }, now = { x: 0, y: 0 }, drag = null, base = null, tilted = false, clamp = function (v) { return Math.max(-1, Math.min(1, v)); };
  var cv = gl.domElement;
  cv.addEventListener('pointerdown', function (e) { if (!drag) { drag = { id: e.pointerId, x: e.clientX, y: e.clientY, t: e.timeStamp, ax: aim.x, ay: aim.y, x0: e.clientX, y0: e.clientY }; speed = 0; try { cv.setPointerCapture(e.pointerId); } catch (x) { } } });
  cv.addEventListener('pointermove', function (e) {
    var mouse = e.pointerType === 'mouse';
    if (mouse && !calm) { aim.x = (e.clientX / innerWidth * 2 - 1) * MX; aim.y = (1 - e.clientY / innerHeight * 2) * MY; }
    if (!drag || e.pointerId !== drag.id) return;
    var k = vw / innerWidth, d = (drag.x - e.clientX) * k;
    want = mid = hold(mid + d);
    speed = speed * 0.6 + d / Math.max(4, e.timeStamp - drag.t) * 0.4;
    if (!mouse && !tilted) {                                                       // (the finger moves the eye as well, all there is without the tilt)
      aim.x = clamp(drag.ax / MX + (drag.x0 - e.clientX) / innerWidth * 2.4) * MX;
      aim.y = clamp(drag.ay / MY + (e.clientY - drag.y0) / innerHeight * 3) * MY;
    }
    drag.x = e.clientX; drag.y = e.clientY; drag.t = e.timeStamp;
  });
  function up(e) { if (drag && e.pointerId === drag.id) { if (e.timeStamp - drag.t > 80) speed = 0; drag = null; } }
  cv.addEventListener('pointerup', up);
  cv.addEventListener('pointercancel', up);
  addEventListener('keydown', function (e) { var d = e.key === 'ArrowLeft' ? -1 : e.key === 'ArrowRight' ? 1 : 0; if (d) { want = hold(want + d * 90); aim.x = clamp(aim.x / MX + d * .35) * MX; } });

  var HINT = touch ? 'Glissez du doigt pour longer la rue' : 'Bougez la souris ; glissez pour longer la rue';
  function turned(e) {
    if (e.gamma === null || e.beta === null) return;
    var a = (screen.orientation ? screen.orientation.angle : window.orientation || 0) % 360, r = a * Math.PI / 180;
    var x = e.gamma * Math.cos(r) + e.beta * Math.sin(r), y = e.beta * Math.cos(r) - e.gamma * Math.sin(r);
    if (!base || base.a !== a || Math.abs(x - base.px) > 60 || Math.abs(y - base.py) > 60) base = { x: x, y: y, a: a };   // (held otherwise, or past the upright: from there)
    base.px = x; base.py = y;
    base.x += (x - base.x) * 0.004; base.y += (y - base.y) * 0.004;                 // (the rest position follows the hand, slowly)
    aim.x = clamp((x - base.x) / 20) * MX;
    aim.y = clamp((base.y - y) / 20) * MY;
    tilt.hidden = true;
    if (!tilted) { tilted = true; if (api.ready) tell('Inclinez le téléphone ; glissez pour longer la rue', 5000); }
  }
  function follow() { addEventListener('deviceorientation', turned); }
  tilt.onclick = function () {
    var no = function () { tilt.hidden = true; tell('Inclinaison refusée ou absente : glissez du doigt', 6000); }, D = window.DeviceOrientationEvent;
    if (D && D.requestPermission) D.requestPermission().then(function (r) { if (r === 'granted') { follow(); tilt.hidden = true; } else no(); }, no);
    else { follow(); setTimeout(function () { if (!tilted) no(); }, 1200); }
  };
  if (touch && window.DeviceOrientationEvent) {
    if (calm) tilt.hidden = false;                                                 // (no motion wanted: on request only)
    else { follow(); setTimeout(function () { if (!tilted) tilt.hidden = false; }, 1500); }    // (nothing comes before a touch on an iPhone, and where the browser asks)
  }

  // ---- the files
  var info = { files: 0, bytes: 0, load: 0, errors: [], screens: [], lights: [] }, sheets = {}, named = {}, t0 = performance.now();
  var loader = new T.GLTFLoader(), pictures = new T.TextureLoader();
  function get(u, kind) { return fetch(u).then(function (r) { if (!r.ok) throw new Error(u + ' : ' + r.status); return r[kind](); }); }
  function load(f) {
    return get('glb/' + f, 'arrayBuffer').then(function (b) {
      info.bytes += b.byteLength;
      return new Promise(function (ok, no) { loader.parse(b, 'glb/', ok, no); });
    }).then(function (g) {
      info.files++;
      g.scene.traverse(function (o) {
        if (/^(screen|light)_/.test(o.name)) {
          named[o.name] = o;
          (o.name[0] === 's' ? info.screens : info.lights).push(o.name);
          if (o.isMesh) o.material = o.material.clone();
        }
        if (/^tree_/.test(o.name)) o.renderOrder = 1;                           // (after the panes, which would be laid over the leaves before them)
        if (o.isMesh && o.material.name === 'halo') {                             // (the lamps' halos, added to what is there, at their lamps' depth)
          o.material.blending = T.AdditiveBlending; o.material.depthTest = o.material.depthWrite = false; o.renderOrder = 5;
        }
        if (o.isMesh && o.material.map) { o.material.map.anisotropy = Math.min(4, gl.capabilities.getMaxAnisotropy()); gl.initTexture(o.material.map); }
      });
      scene.add(g.scene);
    }).catch(function (e) { info.errors.push(f + ' : ' + (e.message || e)); });
  }
  get('glb/manifest.json', 'json').then(function (m) {
    return Promise.all([card('ciel.webp', -60, -60, 1516, 660, 11000), card('ville.webp', -60, 420, 1516, 720, 400, true),
      get('figures/figures.json', 'json').then(function (l) { return Promise.all(l.map(figure)); })].concat(m.files.map(load)));
  }).then(function () {
    return get('screens/screens.json', 'json').catch(function () { return {}; });   // (none yet: each screen keeps the picture it has in its file)
  }).then(function (s) {
    s = s.screens && !s.screens.sheet ? s.screens : s;
    return Promise.all(Object.keys(s).filter(function (k) { return s[k] && s[k].sheet && named[k]; }).map(function (k) { return api.sheet(k, Object.assign({}, s[k], { sheet: 'screens/' + s[k].sheet })); }));
  }).then(function () {
    info.load = Math.round(performance.now() - t0);
    api.ready = true;
    if (info.errors.length) tell('Une partie manque : ' + info.errors[0]); else tell(tilted ? 'Inclinez le téléphone ; glissez pour longer la rue' : HINT, 5000);
    dispatchEvent(new Event('viewer-ready'));
  }).catch(function (e) { info.errors.push(String(e.message || e)); tell(location.protocol === 'file:' ? 'À ouvrir depuis un serveur (http), pas depuis un fichier.' : 'Chargement impossible : ' + (e.message || e)); });

  // ---- what a script may drive
  function cut(s, i) { s.map.offset.set((i % s.cols) / s.cols, Math.floor(i / s.cols) / s.rows); s.at = i; }
  var api = window.viewer = {
    ready: false, scene: scene, camera: cam, info: info,
    find: function (n) { return named[n] || null; },
    sheet: function (n, o) {
      var m = named[n];
      if (!m) { info.errors.push('no object named ' + n); return Promise.resolve(null); }
      return new Promise(function (ok) {
        pictures.load(o.sheet, function (t) {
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
    eye: function (x, y) { aim.x = now.x = x; aim.y = now.y = y; },
    window: function (x) { want = mid = hold(x); }
  };

  // ---- every picture, and the count
  var times = [], last = 0, told = 0, shown = true;
  try { shown = localStorage.getItem('rue-ips') !== '0'; } catch (e) { }
  function count() {
    var s = times.slice().sort(function (a, b) { return a - b; }), n = s.length, sum = s.reduce(function (a, b) { return a + b; }, 0);
    api.fps = n ? Math.round(1000 * n / sum) : 0; api.slow = n ? Math.round(1000 / s[Math.floor(n * 0.95)]) : 0;
    box.textContent = shown ? api.fps + ' images/s · creux ' + api.slow + ' · ' + (info.bytes / 1e6).toFixed(1).replace('.', ',') + ' Mo ×' : 'i/s';
    box.setAttribute('aria-pressed', shown);
  }
  box.onclick = function () { shown = !shown; try { localStorage.setItem('rue-ips', shown ? '1' : '0'); } catch (e) { } count(); };
  document.addEventListener('visibilitychange', function () { last = 0; times.length = 0; });
  function draw(t) {
    requestAnimationFrame(draw);
    var dt = last ? Math.min(100, t - last) : 16;
    if (last) { times.push(t - last); if (times.length > 180) times.shift(); }
    last = t;
    if (!drag) {
      if (Math.abs(speed) > 0.005 && !calm) { want = mid = hold(mid + speed * dt); speed *= Math.exp(-dt / 260); }
      else mid += (want - mid) * (1 - Math.exp(-dt / 120));
    }
    var k = 1 - Math.exp(-dt / 110);
    now.x += (aim.x - now.x) * k; now.y += (aim.y - now.y) * k;
    look(now.x, now.y);
    for (var n in sheets) { var s = sheets[n]; if (!s.held && !calm) { var i = Math.floor(t / 1000 * s.fps) % s.frames; if (i !== s.at) cut(s, i); } }
    gl.render(scene, cam);
    if (t - told > 500) { told = t; count(); }
  }
  requestAnimationFrame(draw);
})();
