/* The street to walk in (tools/world/street/README.md, "To walk in it"): the eye at 1.60 m, from the painting's place to the far
   railing; the characters are picked up and put down elsewhere.
   glb/manifest.json: {"near": [...], "then": [...]} the pieces, those near the painting's place first; "people": the 3D characters.
   plan.bin: where one may walk, and the ground's height (walk_plan.py). figures/figures.json: the painted ones, on flat cards.
   screens/screens.json and window.viewer (sheet, frame, light, find): as on the first page (viewer_demo/demo.js).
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
  cv.tabIndex = 0; cv.setAttribute('role', 'application'); cv.setAttribute('aria-label', 'La rue, en 3D');
  var scene = new T.Scene(), cam = new T.PerspectiveCamera(), sky = new T.Color('#4e3761');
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
  function card(file, x0, y0, x1, y1, d, clear) {                                  // (x0..y1: painting px; d: metres ahead)
    return picture('far/' + file).then(function (t) {
      if (!t) return;
      t.encoding = T.sRGBEncoding; t.anisotropy = 4;
      var m = new T.Mesh(new T.PlaneGeometry(d * (x1 - x0) / F, d * (y1 - y0) / F), new T.MeshBasicMaterial({ map: t, transparent: !!clear, depthWrite: false }));
      m.position.set(d * ((x0 + x1) / 2 - CX) / F, EYE + d * (CY - (y0 + y1) / 2) / F, -d);
      m.renderOrder = clear ? -0.5 : -0.8;
      scene.add(m);
    });
  }
  function picture(u) { return new Promise(function (ok) { new T.TextureLoader().load(u, ok, undefined, function () { info.errors.push(u); ok(null); }); }); }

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
      info.files++;
      g.scene.traverse(function (o) {
        if (/^(screen|light)_/.test(o.name)) {
          named[o.name] = o;
          (o.name[0] === 's' ? info.screens : info.lights).push(o.name);
          if (o.isMesh) o.material = o.material.clone();
        }
        if (/^tree_/.test(o.name)) o.renderOrder = 1;                              // (after the panes, which would be laid over the leaves before them)
        if (!o.isMesh) return;
        if (o.material.name === 'halo') {
          o.material.blending = T.AdditiveBlending; o.material.depthTest = o.material.depthWrite = false; o.renderOrder = 5; halos.push(o);
        } else if (o.material.name === 'grey') { under(o.material); o.material.color.setScalar(.22); }
        if (!/^tree_/.test(o.name) && !o.material.transparent) o.layers.enable(1); // (what one can put something on)
        if (o.material.map) { lighter(o.material.map); o.material.map.anisotropy = Math.min(touch ? 2 : 8, gl.capabilities.getMaxAnisotropy()); gl.initTexture(o.material.map); }
      });
      scene.add(g.scene);
      return g.scene;
    }).catch(function (e) { info.errors.push(f + ' : ' + (e.message || e)); return null; });
  }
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
  var WHO = { figure_killua: 'Kirua', figure_red: 'Red et Pikachu', figure_luffy: 'Luffy', figure_cook: 'le cuisinier', char_obaachan: 'la vieille dame', char_cat: 'le chat', char_coder: 'l\'homme au bureau' };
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
  function figure(c) {
    return picture('figures/' + c.file).then(function (t) {
      if (!t) return;
      t.encoding = T.sRGBEncoding; t.magFilter = t.minFilter = T.NearestFilter; t.generateMipmaps = false;
      var k = c.d / F, w = c.w * k, h = c.h * k, m = new T.Mesh(new T.PlaneGeometry(w, h), new T.MeshBasicMaterial({ map: t, alphaTest: 0.5, transparent: true, side: T.DoubleSide }));
      m.position.y = h / 2; m.renderOrder = 1;                                     // (after the panes: a door's glass would tint them)
      person(c.name, m, k * (c.x + c.w / 2 - CX), EYE + k * (CY - c.y - c.h), -c.d, w, h, .1, true);
    });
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
  function home(o) { o.at.position.copy(o.home); o.floor = o.home.y; o.yaw = 0; o.flip = false; o.moved = false; o.shade.visible = !o.flat; }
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
    if (!o.flat && !o.moved) o.yaw = 0;
    tell(touch ? 'Touchez l\'endroit où poser ' + WHO[o.name] : 'Cliquez pour poser ' + WHO[o.name] + ' ; molette ou ' + key('KeyQ') + ' / ' + key('KeyE') + ' pour tourner, Échap pour annuler');
    el('turn').hidden = !touch;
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
    else { var o = who(e.clientX, e.clientY, true); if (o) take(o); }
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
        m.material.map = t; m.material.color.set(0xffffff); m.material.opacity = 1; m.material.needsUpdate = true;
        cut(s, 0); return m;
      });
    },
    frame: function (n, i) { var s = sheets[n]; if (s) { s.held = i !== null; if (s.held) cut(s, i % s.frames); } },
    light: function (n, k) {
      var m = named[n];
      if (!m || !m.isMesh) return;
      if (!m.userData.full) m.userData.full = m.material.color.clone();
      m.material.color.copy(m.userData.full).multiplyScalar(k);
    },
    stand: function (x, y, yaw, pitch) { go = null; Object.assign(me, { x: x, y: y, yaw: yaw || 0, pitch: pitch || 0, draw: 0, h: TALL + (cell(x, y) || 0) }); },
    drawing: function () { go = null; Object.assign(me, { x: 0, y: 0, h: EYE, yaw: 0, pitch: 0, draw: 1 }); },
    who: function (x, y) { var o = who(x, y, true); return o && o.name; }, cell: cell
  };

  Promise.all([get('glb/manifest.json', 'json'), get('plan.json', 'json'), get('plan.bin', 'arrayBuffer'), get('figures/figures.json', 'json'), get('screens/screens.json', 'json').catch(function () { return {}; })]).then(function (r) {
    var m = r[0], s = r[4], all = [];
    plan = r[1]; plan.b = new Uint8Array(r[2]);
    s = s.screens && !s.screens.sheet ? s.screens : s;
    function screens(l) { return Promise.all(Object.keys(s).filter(function (k) { return s[k] && s[k].sheet && named[k] && !sheets[k]; }).map(function (k) { return api.sheet(k, Object.assign({}, s[k], { sheet: 'screens/' + s[k].sheet })); })); }
    return Promise.all([card('ciel.webp', -60, -60, 1516, 660, 11000), card('ville.webp', -60, 420, 1516, 720, 400, true)].concat(m.near.map(load), r[3].map(figure), (m.people || []).map(solid))).then(screens).then(function () {
      info.load = Math.round(performance.now() - t0);
      kept(); api.ready = true; help();
      dispatchEvent(new Event('viewer-ready'));
      return (m.then || []).reduce(function (p, f) { return p.then(function () { return load(f); }); }, Promise.resolve());
    }).then(screens);
  }).then(function () {
    info.all = Math.round(performance.now() - t0); api.whole = true; times.length = 0;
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
    halos.forEach(function (o) { o.visible = w < .98; o.material.color.setScalar(1 - w); });             // (painted for that one place)
    for (var n in sheets) { var s = sheets[n]; if (!s.held && !calm) { var i = Math.floor(t / 1000 * s.fps) % s.frames; if (i !== s.at) cut(s, i); } }
    gl.render(scene, cam);
    if (t - told > 500) { told = t; count(); }
  }
  requestAnimationFrame(draw);
})();
