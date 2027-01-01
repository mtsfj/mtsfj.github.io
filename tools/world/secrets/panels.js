/* Made by extract.js out of the site's street (assets/street.js): do not edit, run it again.
   window.PANELS(H) builds the site's own windows on a page and returns what opens them. H: the 3D street's side (page.js). */
window.PANELS = function (H) {
  'use strict';
  const A_ = H.assets, reduced = H.reduced, coarse = H.coarse, hero = H.hero, live = H.live, scene = H.sky, STAGE = live.stage, E33 = {}, view = { whole: true };
  const canvas = { getBoundingClientRect: () => ({ left: 0, top: 0, right: innerWidth, bottom: innerHeight, width: innerWidth, height: innerHeight }), nextSibling: null, style: {} };
  const camera = { left: 0, top: 0, get right() { return innerWidth; }, get bottom() { return -innerHeight; } }, stars = { position: { x: 0, y: 0 } }, MARS = { x: 0, y: 0 };
  const comps = [], OBOX = { set burst(s) { live.lights.burst(s); } }, frame = () => { }, lateImg = (im, src) => { im.src = src; }, pwUnlit = () => { }, visible = true, IW = 1456, IH = 816;
  const ARCG = { on: -1, js: 0, want: null }, arcS = { t: 0 }, PW = { on: false, ready: true, shell: null }, TREE = { next: 0, norm: null }, treeStop = () => H.treeStop();
  const ARC_PINS = { disp: [[0, 0], [H.fuse.w, 0], [H.fuse.w, H.fuse.h], [0, H.fuse.h]] }, ag = H.fuse.g, AK = 1, FZ_CODE = 2003, FZS = ARC_PINS.disp, FZW = H.fuse.w, FZH = H.fuse.h;
  const BOOT_Q = H.boot.list, arcQuad = H.boot.quad, drawArcade = () => H.cabinets(ARCG.on), powerCut = () => H.powerCut(), startEleven = () => H.finale();
  const SWB = { x: 0, y: 0, w: 9, h: 14, panel: null }, REDN = { on: false, gone: false }, CLOCK = H.clock, FINS = { t: -1 }, nightRed = (on, o) => { REDN.on = on; H.nightRed(on, o); }, moonGone = () => { };
  const setTimeOverride = (h, s) => live.clock.set(h, s), city = { material: { map: { get image() { return H.painting(); } } } }, DRN = { on: false }, R6C = { bat: 0 }, R6CAMS = [[], [], [], [], [], []];
  const r6Feed = (t) => H.feed(R6M, t, () => r6Paint(t)), r6IR = () => H.ir(), PAN = {}, LATE = { ready: {} };
  let t = 0;
  // ======== street.js 2643
  const lsGet = (k) => { try { return localStorage.getItem(k); } catch (e) { return null; } };
  // ======== street.js 2644
  const lsSet = (k, v) => { try { localStorage.setItem(k, String(v)); } catch (e) {} };
  // ======== street.js 2645
  const PERKS = {                                  // near to far: x across the machines, price, tag colour, its icon and drink
    speed: { x0: 287, x1: 308, price: 3000, col: '#7fd06a', ls: 'mtsfj-tz-speed', icon: "url('" + A_ + "speed_perk.webp?v=1')", drink: A_ + 'speed_drink.png?v=1' },
    tap: { x0: 308, x1: 327, price: 2000, col: '#e8a33a', ls: 'mtsfj-tz-tap', icon: "url('" + A_ + "tap_perk.webp?v=1')", drink: A_ + 'tap_drink.png?v=1' },
    jugg: { x0: 327, x1: 344, price: 2500, col: '#d9493c', ls: 'mtsfj-tz-perk', icon: "url('" + A_ + "jugg_perk.webp?v=1')", drink: A_ + 'jugg_drink.png?v=1' } };
  // ======== street.js 2649
  const PERK_ORDER = ['jugg', 'speed', 'tap'];     // (the icons' order on the HUD)
  // ======== street.js 2650
  const ZG = { pts: Math.max(0, +lsGet('mtsfj-tz-points') || 0), round: Math.max(1, +lsGet('mtsfj-tz-round') || 1),
    has: { jugg: lsGet('mtsfj-tz-perk') === '1', speed: lsGet('mtsfj-tz-speed') === '1', tap: lsGet('mtsfj-tz-tap') === '1' }, dk: 'jugg', imgs: {},
    seen: lsGet('mtsfj-tz-points') !== null, began: lsGet('mtsfj-tz-round') !== null, active: false, due: false, n: 0, spawned: 0, killed: 0, quiet: 0, spawnT: 0,
    puller: null, alpha: null, hud: null, drink: -1, cv: null, img: null, lit: 1 };
  // ======== street.js 740
  const STARS = [[648, 88, 0.7, 0], [686, 101, 1, 0], [711, 78, 0.55, 1], [729, 95, 0.6, 0], [744, 82, 0.6, 0], [806, 79, 0.85, 1],
    [840, 109, 0.9, 0], [871, 86, 0.6, 0], [894, 123, 0.65, 0], [667, 139, 0.65, 0], [713, 167, 0.75, 1], [781, 134, 0.65, 0],
    [826, 160, 0.75, 0], [566, 160, 0.8, 0], [601, 183, 0.75, 1], [631, 150, 0.7, 0]];
  // ======== street.js 822
  const MARS_TXT = {
    fr: { cap: 'mars', close: 'Fermer', sos: 'un point lumineux qui clignote', head: 'transmission entrante', morse: '··· ——— ···',
      msg: "Ici Mars. Vue superbe, aucun vol retour.\nQuelqu'un rentre sur Terre ?\n— Elon" },
    en: { cap: 'Mars', close: 'Close', sos: 'a blinking light', head: 'incoming transmission', morse: '··· ——— ···',
      msg: 'Mars here. Lovely view, no flight back.\nAnyone heading home to Earth?\n— Elon' } };
  const MARS_T = () => MARS_TXT[document.documentElement.lang === 'en' ? 'en' : 'fr'];
  const scope = document.createElement('div'); scope.className = 'mars-scope'; scope.hidden = true; scope.setAttribute('role', 'dialog');
  scope.innerHTML = '<div class="mars-col"><div class="mars-eye"><canvas width="84" height="84"></canvas><button class="mars-sos" type="button"></button>'
    + '<button class="pc-x mars-x" type="button">×</button></div><div class="mars-cap"></div></div>'
    + '<div class="mars-tx" hidden><div class="mars-tx-h"><i></i><span></span></div><div class="mars-tx-s"></div><div class="mars-tx-m"></div></div>';
  hero.appendChild(scope);
  const scG = scope.querySelector('canvas').getContext('2d'), scSos = scope.querySelector('.mars-sos'), scX = scope.querySelector('.mars-x');
  const scCap = scope.querySelector('.mars-cap'), scTx = scope.querySelector('.mars-tx'), scTxH = scope.querySelector('.mars-tx-h span'), scTxM = scope.querySelector('.mars-tx-m');
  const scTxS = scope.querySelector('.mars-tx-s');
  const SC = { open: false, img: null, base: null, light: true, t0: 0, timer: null, typing: null, openTs: -1 };
  const SOS_AT = [65, 37];
  // ... --- ... : on / off in units of 0.2 s (a dot 1, a dash 3, between signs 1, between letters 3, then 7)
  const MORSE = [1, 1, 1, 1, 1, 3, 3, 1, 3, 1, 3, 3, 1, 1, 1, 1, 1, 7], MORSE_N = MORSE.reduce((a, b) => a + b, 0);
  function morseOn(t) { let u = (t / 0.2) % MORSE_N; for (let i = 0; i < MORSE.length; i++) { if (u < MORSE[i]) return i % 2 === 0; u -= MORSE[i]; } return false; }
  function scopeBase() {                        // the field (deep space, a few faint stars, grain, darker to its edge) and the rim
    const im = scG.createImageData(84, 84), d = im.data; let seed = 303;
    const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
    for (let y = 0; y < 84; y++) for (let x = 0; x < 84; x++) {
      const r = Math.hypot(x + 0.5 - 42, y + 0.5 - 42), i = (y * 84 + x) * 4, n = (rnd() - 0.5) * 6;
      let c = null;
      if (r < 38.5) { const k = r * r / 1482; c = [15 - 8 * k + n, 12 - 7 * k + n, 31 - 18 * k + n]; }
      else if (r < 42) {                        // the eyepiece's rim, its bevel lit from the upper left, a pink edge there
        const lit = Math.cos(Math.atan2(y + 0.5 - 42, x + 0.5 - 42) + 3 * Math.PI / 4);
        c = r >= 41 ? [10, 7, 24] : r < 39.5 ? (lit > 0.55 ? [255, 138, 209] : [43, 33, 80]) : (lit > 0.2 ? [91, 74, 138] : lit < -0.4 ? [26, 20, 51] : [59, 49, 99]);
      }
      if (c) { d[i] = c[0]; d[i + 1] = c[1]; d[i + 2] = c[2]; d[i + 3] = 255; }
    }
    for (const [x, y, v] of [[16, 20, 120], [22, 66, 90], [70, 62, 110], [62, 12, 80], [10, 46, 70]]) { const i = (y * 84 + x) * 4; d[i] = v + 40; d[i + 1] = v + 30; d[i + 2] = v + 50; }
    return im;
  }
  function drawScope() {
    if (!SC.base) SC.base = scopeBase();
    scG.putImageData(SC.base, 0, 0);
    if (SC.img && SC.img.complete && SC.img.naturalWidth) scG.drawImage(SC.img, 11, 11);
    if (SC.light) {                             // the light: a warm white pixel, a faint cross of glow
      const [x, y] = SOS_AT; scG.fillStyle = 'rgba(255,214,160,.38)'; scG.fillRect(x - 1, y, 3, 1); scG.fillRect(x, y - 1, 1, 3);
      scG.fillStyle = '#fff1c4'; scG.fillRect(x, y, 1, 1);
    }
  }
  function placeScope() {                       // beside the planet, on whichever side has room (the transmission on the far
    // side, so the eyepiece stays put when it comes in); centred on phones, the transmission below
    const h = hero.getBoundingClientRect(), r = canvas.getBoundingClientRect(), E = scope.querySelector('.mars-eye').offsetWidth;
    const u = (MARS.x + 0.5 + stars.position.x - camera.left) / (camera.right - camera.left), v = (-(MARS.y + 0.5 - stars.position.y) - camera.top) / (camera.bottom - camera.top);
    const px = r.left - h.left + u * r.width, py = r.top - h.top + v * r.height;
    let left, top;
    if (h.width <= 720) { const W = scope.offsetWidth, H = scope.offsetHeight; left = (h.width - W) / 2; top = Math.max(64, Math.min(h.height * 0.14, h.height - H - 16)); }
    else {
      const onLeft = px - E - 28 >= 8, eyeX = onLeft ? px - 28 - E : Math.min(px + 28, h.width - E - 8);   // the eyepiece's place
      scope.style.flexDirection = onLeft ? 'row-reverse' : 'row';
      let W = scope.offsetWidth;
      if (onLeft ? eyeX + E - W < 8 : eyeX + W > h.width - 8) {          // no room there: the other side, else below
        scope.style.flexDirection = onLeft ? 'row' : 'row-reverse'; W = scope.offsetWidth;
        if (onLeft ? eyeX + W > h.width - 8 : eyeX + E - W < 8) { scope.style.flexDirection = 'column'; W = scope.offsetWidth; }
      }
      left = scope.style.flexDirection === 'row-reverse' ? eyeX + E - W : eyeX;
      top = Math.max(60, Math.min(py - E / 2, h.height - scope.offsetHeight - 16));
    }
    scope.style.left = Math.round(left) + 'px'; scope.style.top = Math.round(top) + 'px';
  }
  function openScope(ev) {
    const T = MARS_T();
    scope.setAttribute('aria-label', T.cap); scCap.textContent = T.cap; scSos.setAttribute('aria-label', T.sos); scX.setAttribute('aria-label', T.close);
    if (!SC.img) { SC.img = new Image(); SC.img.onload = drawScope; SC.img.src = A_ + 'mars_disc.png?v=1'; }
    clearTimeout(SC.typing); scTx.hidden = true; scope.hidden = false;
    SC.open = true; SC.openTs = ev ? ev.timeStamp : -1; SC.t0 = performance.now() / 1000; SC.light = true;
    drawScope(); placeScope();
    clearInterval(SC.timer);
    if (!reduced) SC.timer = setInterval(() => { const on = morseOn(performance.now() / 1000 - SC.t0); if (on !== SC.light) { SC.light = on; drawScope(); } }, 50);
    scX.focus({ preventScroll: true });
  }
  function closeScope() { if (!SC.open) return; SC.open = false; scope.hidden = true; clearInterval(SC.timer); clearTimeout(SC.typing); }
  scSos.addEventListener('click', () => {      // the light answered: the transmission comes in, typed out
    const T = MARS_T(); scTxH.textContent = T.head; scTxS.textContent = T.morse; scTx.hidden = false; placeScope(); foundSecret('mars');
    clearTimeout(SC.typing);
    if (reduced) { scTxM.textContent = T.msg; return; }
    let n = 0; const type = () => { scTxM.textContent = T.msg.slice(0, ++n); if (n < T.msg.length) SC.typing = setTimeout(type, 28); }; type();
  });
  scX.addEventListener('click', closeScope);
  scope.addEventListener('click', (ev) => ev.stopPropagation());   // its own clicks stay its own (not the street's below)
  document.addEventListener('click', (ev) => { if (SC.open && ev.timeStamp !== SC.openTs && !scope.contains(ev.target)) closeScope(); });
  document.addEventListener('keydown', (ev) => { if (ev.key === 'Escape' && SC.open) closeScope(); });
  // ======== street.js 1791
  // ---- easter egg #3: the Konami code (↑↑↓↓←→←→BA, anywhere on the page, or the ??? app of the PC): two shells open
  // the show, then one big shell draws the shiny Gyarados in sparks; it fires a beam across the sky, then crackles
  // into glitter as it falls ----
  const FWK = { img: new Image(), pts: null, bursts: [], queue: [], t: 0, active: false };
  FWK.img.onload = () => {
    const c = document.createElement('canvas'); c.width = FWK.img.width; c.height = FWK.img.height;
    const g = c.getContext('2d'); g.drawImage(FWK.img, 0, 0); const d = g.getImageData(0, 0, c.width, c.height).data;
    const pts = [];
    for (let y = 0; y < c.height; y++) for (let x = y % 2; x < c.width; x += 2) {     // checkerboard of sparks
      const i = (y * c.width + x) * 4; if (d[i + 3] < 128) continue;
      const r = d[i] / 255, gg = d[i + 1] / 255, bb = d[i + 2] / 255;
      if (r + gg + bb < 0.45) continue;                       // the black outline gives no spark
      pts.push([x - c.width / 2, c.height / 2 - y, Math.min(1, r * 1.3), Math.min(1, gg * 1.2), Math.min(1, bb * 1.2)]);
    }
    FWK.pts = pts;
  };
  FWK.img.src = A_ + 'konami_gyarados.webp?v=2';
  const sparkMat = (sz) => H.sparks(sz || 2.4, new THREE.PointsMaterial({ size: sz || 2.4, sizeAttenuation: false, vertexColors: true, transparent: true, opacity: 1, blending: THREE.AdditiveBlending, depthWrite: false }));
  const PINK = [[1, 0.55, 0.82], [1, 0.78, 0.92], [0.95, 0.42, 0.7]], GOLD = [[1, 0.85, 0.45], [1, 0.7, 0.3], [1, 0.96, 0.72]];
  function peony(n, R, cols) {                 // a round classic burst
    const P = [];
    for (let i = 0; i < n; i++) { const a = Math.random() * Math.PI * 2, r = R * Math.sqrt(0.55 + 0.45 * Math.random()), c = cols[i % cols.length]; P.push([Math.cos(a) * r, Math.sin(a) * r, c[0], c[1], c[2]]); }
    return P;
  }
  function newPoints(n, sz) {
    const geo = new THREE.BufferGeometry(), pos = new Float32Array(n * 3), col = new Float32Array(n * 3);
    geo.setAttribute('position', new THREE.BufferAttribute(pos, 3)); geo.setAttribute('color', new THREE.BufferAttribute(col, 3));
    const pts = new THREE.Points(geo, sparkMat(sz)); pts.position.z = -1.2; pts.frustumCulled = false;
    return { geo, pos, col, pts };
  }
  function launchBurst(spec) {
    const n = spec.P.length, S = newPoints(n), R = newPoints(10); scene.add(R.pts);
    if (spec.px) S.pts.onBeforeRender = (r, sc, cam, g, mat) => { mat.size = spec.px * sparkScale(r, cam); };   // sparks of spec.px scene px
    const jx = new Float32Array(n), jy = new Float32Array(n), gk = new Float32Array(n);
    for (let i = 0; i < n; i++) { jx[i] = (Math.random() - 0.5) * 4; jy[i] = (Math.random() - 0.5) * 4; gk[i] = 0.6 + Math.random() * 0.8; }
    let beam = null;
    if (spec.beam) {                           // the beam: sparks shot from the mouth, white-hot, cooling to pink
      const NB = 460, B = newPoints(NB, 2.6), m = spec.mirror ? -1 : 1;
      beam = Object.assign(B, { n: NB, on: false, done: false, born: new Float32Array(NB), vx: new Float32Array(NB), vy: new Float32Array(NB), ph: new Float32Array(NB), off: new Float32Array(NB),
        ox: spec.x + m * -15 * spec.s, oy: -spec.y });
      for (let i = 0; i < NB; i++) {
        const ang = 0.33 + (Math.random() - 0.5) * 0.12, sp = 380 + Math.random() * 90;
        beam.born[i] = i / NB * 1.3; beam.vx[i] = -m * Math.cos(ang) * sp; beam.vy[i] = -Math.sin(ang) * sp;
        beam.ph[i] = Math.random() * 6.3; beam.off[i] = (Math.random() - 0.5) * 6;
      }
    }
    if (spec.pic) {                            // a pixel picture: when each spark lets go (its row, a little chance), its ember's life, the glow
      const G = spec.pic, rows = spec.P.reduce((m, p) => Math.max(m, p[5]), 0) + 1, rel = new Float32Array(n), life = new Float32Array(n);
      let r0 = 1e9, r1 = 0, span = 1;
      for (let i = 0; i < n; i++) { const p = spec.P[i]; rel[i] = G.order(p[5], rows) + Math.random() * G.jit; life[i] = 1 + Math.random() * 0.7;
        r0 = Math.min(r0, rel[i]); r1 = Math.max(r1, rel[i]); span = Math.max(span, Math.abs(p[0] - 0.7 * p[1])); }
      Object.assign(spec, { rel, life, r0, r1, span, glow: omGlow(spec.P, spec.s, spec.x, spec.y) });
    }
    FWK.bursts.push(Object.assign({ t: 0, geo: S.geo, pos: S.pos, col: S.col, pts: S.pts, rgeo: R.geo, rp: R.pos, rc: R.col, rocket: R.pts, trail: [], jx, jy, gk, burst: false, done: false }, spec, { beam }));   // the beam object, not the spec's flag
  }
  function stepBeam(b, tb) {
    const B = b.beam, t0 = b.expl + 0.35, EMIT = 1.3, LIFE = 1.0;
    if (tb < t0 || B.done) return;
    if (!B.on) { B.on = true; scene.add(B.pts); for (const c of comps) if (c.userData.kind === 'neon') c.userData.burst = 0.35 + Math.random() * 0.4; OBOX.burst = 0.35 + Math.random() * 0.4; }
    const tt = tb - t0;
    for (let i = 0; i < B.n; i++) {
      const age = tt - B.born[i];
      if (age < 0 || age > LIFE) { B.pos[i * 3 + 1] = 1e5; continue; }
      const nx = -B.vy[i], ny = B.vx[i], nl = Math.hypot(nx, ny) || 1;   // across the beam: a little thickness and a wobble
      const w = B.off[i] + Math.sin(age * 10 + B.ph[i]) * 3 * age;
      B.pos[i * 3] = B.ox + B.vx[i] * age + nx / nl * w; B.pos[i * 3 + 1] = B.oy + B.vy[i] * age + ny / nl * w;
      const a = 1 - age / LIFE, hot = Math.max(0, 1 - age * 2.4);
      B.col[i * 3] = a; B.col[i * 3 + 1] = (0.5 + 0.48 * hot) * a; B.col[i * 3 + 2] = (0.62 + 0.36 * hot) * a;
    }
    B.geo.attributes.position.needsUpdate = true; B.geo.attributes.color.needsUpdate = true;
    if (tt > EMIT + LIFE) { scene.remove(B.pts); B.geo.dispose(); B.pts.material.dispose(); B.done = true; }
  }
  function stepBurst(b, dt) {
    b.t += dt;
    const RISE = 0.9, EXPL = b.expl, HOLD = b.hold, FALL = b.fall;
    if (b.t < RISE) {                          // the shell climbs from behind the roofs, a short fading trail behind it
      const k = b.t / RISE, e = 1 - (1 - k) * (1 - k), ry = 640 + (b.y - 640) * e;
      b.trail.unshift([b.x + Math.sin(b.t * 30) * 0.5, ry]); if (b.trail.length > 10) b.trail.length = 10;
      for (let j = 0; j < 10; j++) { const p = b.trail[Math.min(j, b.trail.length - 1)]; b.rp[j * 3] = p[0]; b.rp[j * 3 + 1] = -p[1]; const v = 1 - j / 10; b.rc[j * 3] = v; b.rc[j * 3 + 1] = 0.85 * v; b.rc[j * 3 + 2] = 0.6 * v; }
      b.rgeo.attributes.position.needsUpdate = true; b.rgeo.attributes.color.needsUpdate = true; return;
    }
    if (!b.burst) {                            // bang: the shell goes, the sparks fly out, the street's neons stutter
      b.burst = true; scene.remove(b.rocket); b.rgeo.dispose(); b.rocket.material.dispose(); scene.add(b.pts);
      for (const c of comps) if (c.userData.kind === 'neon') c.userData.burst = 0.12 + Math.random() * 0.25;
      OBOX.burst = 0.12 + Math.random() * 0.25;
    }
    if (b.pic) { stepPix(b, b.t - RISE); return; }
    const tb = b.t - RISE, P = b.P, n = P.length, m = b.mirror ? -1 : 1;
    const k = Math.min(1, tb / EXPL), e = 1 - Math.pow(1 - k, 3), fall = Math.max(0, tb - EXPL - HOLD);
    const glit = b.glitter && tb > EXPL + HOLD * 0.62;          // the end: a crackling glitter
    if (!b.shapeDone) {
      for (let i = 0; i < n; i++) {
        const p = P[i], tx = b.x + m * p[0] * b.s, ty = -b.y + p[1] * b.s;
        b.pos[i * 3] = b.x + (tx - b.x) * e + b.jx[i] * (1 - e);
        b.pos[i * 3 + 1] = -b.y + (ty + b.y) * e + b.jy[i] * (1 - e) - fall * fall * 14 * b.gk[i];
        const tw = glit ? (Math.random() < 0.28 ? 1.15 : 0.1) : (tb > EXPL ? 0.7 + 0.3 * Math.random() : 1) * 0.85;
        b.col[i * 3] = p[2] * tw; b.col[i * 3 + 1] = p[3] * tw; b.col[i * 3 + 2] = p[4] * tw;
      }
      b.geo.attributes.position.needsUpdate = true; b.geo.attributes.color.needsUpdate = true;
      b.pts.material.opacity = fall > 0 ? Math.max(0, 1 - fall / FALL) : 1;
      if (fall > FALL) { scene.remove(b.pts); b.geo.dispose(); b.pts.material.dispose(); b.shapeDone = true; }
    }
    if (b.beam) stepBeam(b, tb);
    if (b.shapeDone && (!b.beam || b.beam.done)) b.done = true;
  }
  function stepPix(b, tb) {                    // a pixel picture: its sparks fly to their pixels, hold glowing, then fall as embers
    const G = b.pic, P = b.P, n = P.length, e = 1 - Math.pow(1 - Math.min(1, tb / b.expl), 3), now = FWK.t;
    if (!b.glowOn) { b.glowOn = true; scene.add(b.glow); }
    if (tb >= b.expl && !b.set) { b.set = true; b.tset = now; if (++G.set === G.n) G.t0 = now + G.hold; }
    const t0 = G.t0, sweep = G.shine && b.set ? (now - b.tset - 0.35) / 1.1 : -9;   // a gleam crosses the cup once, early in its hold
    let alive = 0;
    for (let i = 0; i < n; i++) {
      const p = P[i], age = t0 === null ? -1 : now - t0 - b.rel[i];
      if (age > b.life[i]) { b.pos[i * 3 + 1] = 1e5; continue; }
      alive++;
      let x = b.x + p[0] * b.s * e + b.jx[i] * (1 - e), y = -b.y + p[1] * b.s * e + b.jy[i] * (1 - e), r = p[2], g = p[3], bl = p[4], k;
      if (age > 0) {                           // an ember: it falls, drifts, cools toward orange, flickers and fades
        const f = 1 - age / b.life[i], warm = Math.min(1, age * 1.8);
        y -= age * age * 34 * b.gk[i]; x += b.jx[i] * age * 2.5;
        r += (1 - r) * warm * 0.7; g += (0.45 - g) * warm * 0.7; bl *= 1 - 0.85 * warm;
        k = f * (Math.random() < 0.2 ? 1.15 : 0.5 + 0.45 * Math.random());
      } else if (tb < b.expl) k = 0.9;         // flying out
      else {                                   // in place: a pixel, steady; the glints twinkle, the gleam passes
        k = 0.9 + 0.08 * Math.random();
        if (p[6]) k *= 0.8 + 0.45 * (0.5 + 0.5 * Math.sin(now * 8 + i * 2.1));
        if (sweep > -1) k += 0.6 * Math.exp(-Math.pow(((p[0] - 0.7 * p[1]) / b.span - (sweep * 2 - 1)) / 0.13, 2));
      }
      b.pos[i * 3] = x; b.pos[i * 3 + 1] = y; b.col[i * 3] = r * k; b.col[i * 3 + 1] = g * k; b.col[i * 3 + 2] = bl * k;
    }
    b.geo.attributes.position.needsUpdate = true; b.geo.attributes.color.needsUpdate = true;
    const rf = t0 === null ? 0 : Math.min(1, Math.max(0, (now - t0 - b.r0) / (b.r1 - b.r0 + 0.6)));   // the glow goes as its rows go
    b.glow.material.opacity = G.glow * e * (1 - rf);
    if (t0 !== null && !alive) {
      scene.remove(b.pts); b.geo.dispose(); b.pts.material.dispose();
      scene.remove(b.glow); b.glow.geometry.dispose(); b.glow.material.map.dispose(); b.glow.material.dispose(); b.shapeDone = b.done = true;
    }
  }
  // the shows ask their sky first (STAGE, called: the Battle Bus climbs away; a show waits for its place, a moment, half a minute at most)
  const FWK_KON = [[563, 16, 939, 298], [287, 113, 764, 315], [610, 90, 620, 642], [888, 176, 898, 642], [780, 123, 790, 642]];   // (the bursts, their embers' fall, the beam; the rockets)
  const FWK_OM = [[610, 56, 858, 334], [674, 56, 746, 290], [700, 104, 717, 642], [726, 60, 740, 642]];
  function fwkCall(area, dur, go) { H.aim(); FWK.want = { area, dur, go, until: t + 30 }; fwkTry(); }
  function fwkTry() {
    const W = FWK.want; if (!W || FWK.active) return;
    if (STAGE.holds.has('finale')) { if (t > W.until) FWK.want = null; return; }   // (the finale's sky is its own: after it)
    if (STAGE.spot('fwk', W.dur, { sky: true, prio: 2, area: W.area })) { FWK.want = null; W.go(); } else if (t > W.until) FWK.want = null;
  }
  function startFireworks() {
    if (FWK.active || FWK.want || !FWK.pts) return;
    if (reduced) { foundSecret('konami'); fwkStatic(); return; }   // (no loop there: the picture, still)
    foundSecret('konami');
    fwkCall(FWK_KON, 10, () => { FWK.active = true; FWK.t = 0; FWK.queue = [
      { at: 0, P: H.shell(46, PINK), x: 615, y: 92, s: 1, expl: 0.5, hold: 0.2, fall: 1.3 },
      { at: 0.45, P: H.shell(40, GOLD), x: 893, y: 178, s: 1, expl: 0.5, hold: 0.2, fall: 1.3 },
      { at: 1.25, P: FWK.pts, x: 785, y: 125, s: 2.2, mirror: false, expl: 0.7, hold: 2.6, fall: 1.8, glitter: true, beam: true }]; });
  }
  // ---- the OM flyer's secret: catch it while it falls past the lens, and a firework goes up between the pagoda and the
  // tree. First the Champions League cup, the owner's pixel art (anim/ucl/ucl_trophy.py: cut out of his picture, its
  // big ears whole, 20 x 38 pixels of steel, silver, white and a few gold glints): it bursts into place, holds a beat,
  // glowing, a gleam runs over it, then it crumbles, the top first, into embers. Then 1993. Then three salvos, one after
  // another, build his second picture (anim/ucl/om_tifo.py): the scoreboard of Munich, OM 1-0 MILAN / BOLI 43' (26 May
  // 1993), then the upper crowd and its sky-blue and white flags, then the lower crowd and the red flare; complete,
  // every spark a pixel of it, it holds 2 s in its glow, then comes back down, the top first, row by row, in embers.
  // The Konami show's rockets, bangs and the neons' stutter; sparks sized in scene pixels ----
  const OM = {"troph":["..wwwv........vwwws.",".gv..sv......vv...d.",".v....d......sl...ss","ll....s......ss....s","ll....s......lvl...d","ll..vv........vvw..s","sv.lv...........l..s","dv.dvwwwwwgwwwwwvv.s","dd.ssssssssslllll..s","sd.sslssssssllllv..l","sd..vllsslllwvlvv.ll",".d..lllllvggwwgvv.ll",".d.lsllwvvvwwwwvlvlv",".dllvddsvvvvvwgvvlv.",".dddddddsvvslvvvllv.",".sddddddsvsssvvlllv.","..ddddddsvssslllllv.","..dddddddsssslllll..","..sddddddssssllllv..","..ssdddddsssswwwlv..","...sddddssddssllll..","...ssdddssdddssss...","...ssdddsssddssss...","....sddssssdddsdl...","....sddsssssddds....",".....ssssssssdss....",".....ssssssssssl....","......ssssssssl.....","......slsllllll.....",".......sllvwvv......",".......lllvwvv......",".......lslvwl.......","........sslvv.......","........dslll.......","........sllwv.......",".......lllvwwv......",".....llllvwwwwvv....","....lllllwgwwwvlv..."],"year":[".b....bbb....bbb...bbbb.","bb...b...b..b...b......b",".b...b...b..b...b......b",".b....bbbb...bbbb...bbb.",".b.......b......b......b",".b......b......b.......b","bbb...bb.....bb....bbbb."],"tifo":{"cols":110,"rows":60,"pal":[[37,29,26],[8,105,161],[183,29,13],[6,91,139],[73,59,54],[6,84,128],[9,126,193],[7,97,148],[7,104,159],[53,16,11],[228,36,16],[49,34,28],[158,25,11],[141,22,10],[7,93,143],[71,22,16],[6,88,134],[6,85,131],[31,23,18],[55,43,39],[7,101,155],[8,107,164],[44,23,16],[69,42,33],[120,90,83],[40,18,11],[5,74,114],[8,116,178],[8,111,170],[95,75,69],[57,26,19],[6,80,123],[80,60,40],[110,26,6],[140,80,14],[170,40,10],[235,118,18],[255,170,40],[255,220,170],[255,226,140]],"bits":["GGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGG","GIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIG","GI..........................................................................................................IG","GI..........................................................................................................IG","GI..........................................................................................................IG","GI.........HJHHHHHHJHH.HJHH.......HJHH.........HJHHHHH........HJHH.HJHHHJHHHHHJHH......HJHHH.HJHH.HJHH......IG","GI........HJLKKKKJHLLJHJLLJ......HJNLJ........HJNNLLLJH.......JLLJHJKKJJKKKKKJKKJ.....HJKKKJHJKKJHJKKJ......IG","GI........JLLKHKKLJLLLJLLLH......JLNNH........JLNLHLLLJ.......HLLKJKLLHHKLLLKHLNH....HJKLHKKJHNNKJHLLH......IG","GI........HNNHHJKLHLLLLLLLH......HJLLH.HJHHHHHHNNHHJLLH.......HLLLKLLLHHJKLHHHLLH....JKKHHJKKJNNKHHLLH......IG","GI........HLLH.HKLHLLHLHLLH.......HLLH.JNLLLLLJNNH.HLNH.......HLLHLHLLH.HKLH.HLLH....HKNH.HLKHNNNKHNNH......IG","GI........HLLH.HKLHLLHJHLLH.......HNNH.HLLNLNLHNNH.HLLH.......HLLHJHLLH.HKLH.HLNH....HNNHHHNNHNNHLKNNH......IG","GI........HLLH.HKLHNNH.HNNH.......HNNH.HJHHHHHHLLH.HLLH.......HLLH.HLLH.HKLH.HLNH....HNNKKKNLHNNHJLLNH......IG","GI........HLLHHHLLHNNH.HNNH.......HNNH........HLLHHHLLH.......HLLH.HNLHHHKLHHHNNHHHHHHNNHHHNLHLLHHLLLH......IG","GI........HKLLJKLLHNNH.HNLH......HHLLHH.......HKLLJLLKH.......HLLH.HLLHJLLLLLJNNKKKKKJNLH.HLLHLLHHJLLH......IG","GI........HJKKKKKHHKKH.HKKH......JKKKKJ.......HJLLKLLHH.......HLLH.HNNHHLLLLLHNNLLLLKHLLH.HLLHLLH.HLLH......IG","GI.........HJHHHHHHJHH.HJHH......HJHHHH........HJHHHHH........HJHH.HJHHHJHHHHHJHHHHHHHJHH.HJHHJHH.HJHH......IG","GI..........................................................................................................IG","GI.........................HJHHHHHH.HJHHHHHHJHH.....HJHHHHH.......HJHHHJHHHJHHHHH.HJHH......................IG","GI.........................JNNNNLNJHJNNNNNJHLLJ.....JLLLLLJ.......JKKJJKKJJKKKKKJHJKKJ......................IG","GI.........................HNNHHHNNJNNKHKLLJLLH.....HLLLLKH.......HLLHHLLHKNHHHLLJHKLH......................IG","GI.........................HNNH.HNNHNNHHJLLHLLH.....HJKKHHH.......HLLHHLLHJHH.HLLHKLHH......................IG","GI.........................HNNHHHLKHLLH.HLLHLLH......HLKH.........HLNHHLLH.HJHHNNHJHH.......................IG","GI.........................HNNLLLLHHLLH.HLLHLLH......HLLH.........HNNNLLLH.JNNNNHH..........................IG","GI.........................HLLHHHLLJLLH.HLLHLLH......HLLH.........HNNNNNLH.HJHHLLJ..........................IG","GI.........................HLLH.HLLHLLHHHLLHLLHHHHHHHHLLHHH.......HJHHHNNHJHH.HNNH..........................IG","GI.........................HLLHHHLKHLLLJLLLHLLKLLLLJJLLLLLJ...........HLLHNLJHHNLH..........................IG","GI.........................HKKKKKKHHJLLLLLHHLLLLLLLHHLLLLNH...........HLLHJNNNNNHH..........................IG","GI.........................HJHHHHHH.HJHHHHHHJHHHHHHHHJHHHHH...........HJHHHJHHHHH...........................IG","GI..........................................................................................................IG","GIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIG","GGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGG",".p........jj..................................................................................................",".w............................................................................................................",".w......j.z...........................A..........fr..A....................................................l...",".pz.....jjjzz...ja....................A..........rrfh........Aou..........................................l...",".x...r....zwjjjjw......i.....qd...zs..F......sz..duqfrv.....Fqd.......qs..s..uod..............v...o.......l...",".j.z...zzzjjEEjw...s...uqi.did..ub...qC.a....t...hhhqrq.df...F.........s....ooChd........e....u....f......l...","l.sw...jwwEEpjjjj........hdvqA.lqqvdCbqAtxjDes...oBhqrCF......i.rh..ass.....hdiqu.........x..hh.......v...l...","z....wwjEpjjjjjjj.lr.ee.ohCvb...qqhdiuv.eyyyyx..wqvg..FAz.osfddfuh...aas.xquuA.fudd.....a.........w.w.h..hi...",".....szEEEjEEpEpjjnqanalqChs...wdqrdouuweDleDDDDDDo......o...uhfd.uhDaw..zdFo....a.ursyx.st...Cs.fhqsfd..hCsa.",".l...zaEpEEEppppppa...wclChoFdz......C.woC.DeuhrDDlafuu.AFuioqqFFahlyDwwEwoCog...uo.bhDDDy..w..sCvhq..h....z.a","w...jjwppppppppppEE.j..ksCbohh.z....iBhvuC.xeeehDDs..qhAsA.AA.A.fu.DteDDDl.rhhuldhhuhveee....Erl....z..s..z..s",".z.jszppppnnnpnpp...s.mcbC..dbhbhqhohhCBuu..l.aeDlzs...rr..FA...rq.Dyz.eyw..hoooCFquhB.luBvatlll..ls...zsazz..",".sanEnnnnnnnnpnpnws.asncx.szddfdiqi.qfFohbss...w..aD..xqo..f..zt.FoxDDyyy.F..vCu...uiq..uudswsa.zz.z.wsl.sa.zz","...pnnnnnpnnnnnpnEs..cznnlFrhrfqFFlsodFhuqaDl.w..zlDttCdu....dgl..h.yyeyy...w.Cv.vhivCCCBBqaszeet.jtutdhC.wa.z","j..jnnnnxnnnnnnnnnwEnmEzzEfFrrffddaz..qihfhxz.a.wx.zetB.C..vBCb......DeDy...wt...uiCuivhBhruo.tyDEyDtaa.a.z.zz","p..xnnnnnnmmnnnnnnpmc.kjjslaoofr.ua...doFFuyssa.lt..adouCg.CBCq...lz....yylyElB.BCbodoquBvguCCxDyDobeuhzlq..ou","...jmcnmnmcmmmcmnnwncjnmn.ttfbfr.h.uhhorfqhyee.eeD.DasfCuhghfdh....p..wEeyDyyeBuuudqqFoizdvCggzADDdhDds..s...q","n..jncmcmnccccccnnjnjcuBhouBhg....AdFAAu...yyD.t..aDq.iBBqdqio....lt...DeyyDyu..hgBq.az.....gBuq.bhee...gA.z.q","nmnEnccknmMkckMcncnnncmifq.hgBgohd.zuCDFu..DyCyDeBEDFeudud.fCz......C.sDDeDD.g...BiC.aww...a..zrouBl.s.zBA....","asxcjmMknmkMccMMncmmnlbgvnEvvCCurqhCCBdbC..DyCByDA.eqyauAvaa.CtxxxxxxxlDDhdD.z...ooCgCiaaw.w...BFq.lg.vtAszs..","aaxmnnMkcmnMMckkccmcnmncnnnvvhuaffhCguvohC.aDCByDyx.tyoath..hBl..suasslxuqoew.b..F.uBCu.C...CCbudClCggute.sCx.","aaxnnncnnmnMncccmcnnnnmnn..cbdu.CdFouuqdBCz.CeFDDDDwDDleEdodCChgs.vdhuCBgzwlpEwDEf.Cvdufdrubbuo..CBbu.szyEwbe.","...xmnnnnnnnnmnnnmnnjjnjnmcnhuuBCdhFrusaCB..qF.tDDdeeew..hiBbghitasBgCug.lz.pElDefwh..srrhwz..E.CCBBDeEyy.vAw.","..i..nnnjnnnpnnpnjnjnjjjm.E.ws.wsgdFfF.BdBa.fAjzjlta..z.aqiurfCu.adCggggofsEEs.DaDhq.ssAF.Fzw.s.hAzwtuCgvtA..a","...jj.pjwnpnpppjjz...jz...z.z.....lC...Cda.fwzvCBE...z...w..zzziuudddhs.q.ww..Ewpwzrwz.wz..sggg.sw.zivvqbz.zEA","..zjEww..wjzzEz.z...jzEzza.z..zz...az..sv...Eaihd..zj..zzG...z..uB.w.wszEEw.EzEj.w..js.Es..z.d.EwEw.ulr.zwzz.A","..leEzzjjzjjjjzzwl.j.ztwlzw.zj...wz..ww.zz.wEafv.....w..wEl......zE.wz.jEzzwwwz.z...wla.jzwz.Ez.EECtEjxz.....a","...zjEz.zwzEw.zw..swj...a.whd...z..wjzszEu.wa.ssoAwjwswwEa...E..exs.ww.z.z.EEEE.w..wEz.zzD..tEss.lCzwxw......E","....aeD..lhjzwu.z.w.............j..lwxD..dwt...azfhzB.xwEs..wxjjjzE.lw......wz.E...jpw...p...sw.wuCxxllw....zz"],"split":[31,46],"flare":"Mckmn"}};
  const OMC = { b: [0.45, 0.8, 1] };               // the year's blue; the cup: steel to white, gold glints (added to the dusk)
  const OMT = { d: [0.06, 0.16, 0.3], s: [0.12, 0.3, 0.52], l: [0.26, 0.48, 0.74], v: [0.6, 0.78, 0.94], w: [1, 0.98, 0.94], g: [1, 0.74, 0.3] };
  const OMK = 'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789';    // the picture's palette letters
  const sparkScale = () => H.sparkScale();
  const omBits = (rows, pal) => { const P = [], n = rows.length, m = rows[0].length;   // a bitmap -> sparks, centred, y up: [x, y, r, g, b, row, glint]
    rows.forEach((row, j) => { for (let i = 0; i < m; i++) { const c = pal[row[i]]; if (c) P.push([i - (m - 1) / 2, (n - 1) / 2 - j, c[0], c[1], c[2], j, row[i] === 'g' ? 1 : 0]); } });
    return P; };
  const TIFO = (() => {                            // the picture (centred at 733, 128, a spark every 2 px): its three salvos, each around its own centre
    const T = OM.tifo, X = 733, Y = 128, S = 2, L = [[], [], []];
    T.bits.forEach((row, j) => { for (let i = 0; i < T.cols; i++) { const ch = row[i]; if (ch === '.') continue;
      const k = j < T.split[0] ? 0 : j < T.split[1] && !T.flare.includes(ch) ? 1 : 2, c = T.pal[OMK.indexOf(ch)];
      L[k].push([X + (i - (T.cols - 1) / 2) * S, Y + (j - (T.rows - 1) / 2) * S, c[0] / 255, c[1] / 255, c[2] / 255, j]); } });
    return L.map((A) => { const x = Math.round(A.reduce((a, p) => a + p[0], 0) / A.length), y = Math.round(A.reduce((a, p) => a + p[1], 0) / A.length);
      return { x, y, P: A.map(([px, py, r, g, b, j]) => [(px - x) / S, (y - py) / S, r, g, b, j, 0]) }; });
  })();
  const OMP = { troph: omBits(OM.troph, OMT), year: omBits(OM.year, OMC), tifo0: TIFO[0].P, tifo1: TIFO[1].P, tifo2: TIFO[2].P };
  const OMS = [                                    // [what, when, x, y, spacing, explode, hold, fall, glitter] (a picture holds and falls as one)
    ['troph', 0.3, 705, 108, 2, 0.6, 0, 0, false], ['year', 1.8, 712, 168, 2.6, 0.45, 1.9, 1.3, false],
    ['tifo0', 5.0, TIFO[0].x, TIFO[0].y, 2, 0.7, 0, 0, false], ['tifo1', 5.8, TIFO[1].x, TIFO[1].y, 2, 0.7, 0, 0, false],
    ['tifo2', 6.6, TIFO[2].x, TIFO[2].y, 2, 0.7, 0, 0, false]];
  function startOM() {
    if (FWK.active || FWK.want) return;
    if (reduced) { omStatic(); return; }
    fwkCall(FWK_OM, 16, () => { omGo(); });
  }
  function omGo() {
    FWK.active = true; FWK.t = 0;                  // (not the Konami secret: this queue is the OM's)
    // the cup alone: it holds 2.3 s, then crumbles in under a second, the top first; the picture: its three salvos hold
    // together 2 s after the last has burst, then let go row by row from the top, a row every 24 ms
    const cup = { n: 1, set: 0, t0: null, hold: 2.3, order: (j, n) => 0.55 * j / n, jit: 0.35, shine: true, glow: 0.26 };
    const pic = { n: 3, set: 0, t0: null, hold: 2.0, order: (j) => j * 0.024, jit: 0.1, shine: false, glow: 0.38 };
    FWK.queue = OMS.map(([k, at, x, y, sp, expl, hold, fall, glitter]) => Object.assign({ at, P: OMP[k], x, y, s: sp, expl, hold, fall, glitter, px: k === 'year' ? 2.2 : 2 },
      k === 'troph' ? { pic: cup } : k === 'year' ? {} : { pic }));
  }
  function omGlow(P, s, cx, cy) {                  // the soft glow of a pixel picture: its pixels blurred over a few cells, added under it
    let x0 = 1e9, x1 = -1e9, y0 = 1e9, y1 = -1e9;
    for (const p of P) { x0 = Math.min(x0, p[0]); x1 = Math.max(x1, p[0]); y0 = Math.min(y0, p[1]); y1 = Math.max(y1, p[1]); }
    const pad = 5, W = Math.round(x1 - x0) + 1 + 2 * pad, H = Math.round(y1 - y0) + 1 + 2 * pad;
    let A = new Float32Array(W * H * 3), B = new Float32Array(W * H * 3);
    for (const p of P) { const o = ((Math.round(y1 - p[1]) + pad) * W + Math.round(p[0] - x0) + pad) * 3; A[o] = p[2]; A[o + 1] = p[3]; A[o + 2] = p[4]; }
    for (let pass = 0; pass < 6; pass++) {         // a box of 5 cells, three times each way: nearly a gaussian
      const hz = pass % 2 === 0, len = hz ? W : H, idx = (a, q, c) => (hz ? a * W + q : q * W + a) * 3 + c;
      for (let a = 0; a < (hz ? H : W); a++) for (let c = 0; c < 3; c++) {
        let acc = 0;
        for (let q = -2; q < len; q++) { if (q + 2 < len) acc += A[idx(a, q + 2, c)]; if (q - 3 >= 0) acc -= A[idx(a, q - 3, c)]; if (q >= 0) B[idx(a, q, c)] = acc / 5; }
      }
      [A, B] = [B, A];
    }
    const cv = document.createElement('canvas'); cv.width = W; cv.height = H;
    const g = cv.getContext('2d'), im = g.createImageData(W, H);
    for (let i = 0; i < W * H; i++) { for (let c = 0; c < 3; c++) im.data[i * 4 + c] = Math.min(255, A[i * 3 + c] * 560); im.data[i * 4 + 3] = 255; }
    g.putImageData(im, 0, 0);
    const t = new THREE.CanvasTexture(cv); t.minFilter = t.magFilter = THREE.LinearFilter; t.generateMipmaps = false;
    const m = new THREE.Mesh(new THREE.PlaneGeometry(W * s, H * s), new THREE.MeshBasicMaterial({ map: t, transparent: true, opacity: 0, blending: THREE.AdditiveBlending, depthWrite: false }));
    m.position.set(cx + (x0 + x1) / 2 * s, -cy + (y0 + y1) / 2 * s, -1.21); m.frustumCulled = false;
    return m;
  }
  function omStatic() {                            // reduced motion: the cup and 1993, then the picture complete; still, 7 s
    if (omStatic.on) return; omStatic.on = true; H.aim();
    const show = (list) => list.flatMap(([P, x, y, sp, px, k, glow]) => {
      const S = newPoints(P.length); S.pts.onBeforeRender = (r, sc, cam, g, mat) => { mat.size = px * sparkScale(r, cam); };
      P.forEach((p, i) => { S.pos.set([x + p[0] * sp, -y + p[1] * sp, 0], i * 3); S.col.set([p[2] * k, p[3] * k, p[4] * k], i * 3); });
      scene.add(S.pts); if (!glow) return [S.pts];
      const gl = omGlow(P, sp, x, y); gl.material.opacity = glow; scene.add(gl); return [S.pts, gl]; });
    const drop = (objs) => objs.forEach((o) => { scene.remove(o); o.geometry.dispose(); if (o.material.map) o.material.map.dispose(); o.material.dispose(); });
    let objs = show([[OMP.troph, 705, 108, 2, 2, 0.94, 0.26], [OMP.year, 712, 168, 2.6, 2.2, 0.85, 0]]); frame();
    setTimeout(() => { drop(objs); objs = show(TIFO.map((T) => [T.P, T.x, T.y, 2, 2, 0.94, 0.38])); frame();
      setTimeout(() => { drop(objs); omStatic.on = false; frame(); }, 4500); }, 2600);
  }
  function fwkStatic() {                           // reduced motion: the Konami show's Gyarados held still, 4.5 s (as the OM's), no burst
    if (fwkStatic.on || !FWK.pts) return; fwkStatic.on = true; H.aim();
    const P = FWK.pts, x = 785, y = 125, s = 2.2, S = newPoints(P.length);
    P.forEach((p, i) => { S.pos.set([x + p[0] * s, -y + p[1] * s, 0], i * 3); S.col.set([p[2] * 0.94, p[3] * 0.94, p[4] * 0.94], i * 3); });
    const gl = omGlow(P, s, x, y); gl.material.opacity = 0.32; scene.add(S.pts, gl); frame();
    setTimeout(() => { for (const o of [S.pts, gl]) { scene.remove(o); o.geometry.dispose(); if (o.material.map) o.material.map.dispose(); o.material.dispose(); }
      fwkStatic.on = false; frame(); }, 4500);
  }
  // ======== street.js 2077
  const KONAMI = ['arrowup', 'arrowup', 'arrowdown', 'arrowdown', 'arrowleft', 'arrowright', 'arrowleft', 'arrowright', 'b', 'a'];
  let konamiAt = 0;
  const konamiHere = (ev) => {                    // (typed on the street: the hero in view, no field, no key held with it)
    const t = ev.target, tag = t && t.tagName;
    return !ev.altKey && !ev.ctrlKey && !ev.metaKey && !(t && (t.isContentEditable || tag === 'INPUT' || tag === 'TEXTAREA' || tag === 'SELECT'))
      && window.scrollY < hero.offsetHeight * 0.6;
  };
  document.addEventListener('keydown', (ev) => {
    if (document.querySelector('.pc.on, .pk.on, .cb.on')) return;
    const k = (ev.key || '').toLowerCase();
    konamiAt = k === KONAMI[konamiAt] ? konamiAt + 1 : (k === KONAMI[0] ? 1 : 0);
    if (konamiAt >= 2 && k.startsWith('arrow') && !ev.defaultPrevented && konamiHere(ev)) ev.preventDefault();   // (two keys of it in a row: the page stays put)
    if (konamiAt === KONAMI.length) { konamiAt = 0; startFireworks(); }
  });
  // ======== street.js 2953
  // ---- `jugg`: the points, the rounds, the perk ----
  const JD = {"w":397,"h":270,"n":39,"fps":15,"cols":8,"cx":139.0,"pop":0.62,"gulps":[1.4,1.72,2.02],"toss":2.44};   // the drink's sheet (c3/jugg2/drink.py): frames, 15 a second, JD.cols a row; the view's centre column; its sounds' moments
  const tzDigits = ['111101101101111', '010110010010111', '111001111100111', '111001111001111', '101101111001001', '111100111001111', '111100111101111', '111001010010010', '111101111101111', '111101111001111'];
  function tzChalk(g, r) {                         // the round in red chalk, pixel by pixel: tallies to five, then its number
    g.clearRect(0, 0, g.canvas.width, g.canvas.height);
    let s = r * 7919 + 17; const rnd = () => ((s = (s * 16807) % 2147483647) / 2147483647);
    const dot = (x, y) => { if (rnd() < 0.84) { g.fillStyle = rnd() < 0.28 ? '#d9493c' : '#a01d1b'; g.fillRect(x, y, 1, 1); } };
    const line = (x0, y0, x1, y1, w) => { const n = Math.max(Math.abs(x1 - x0), Math.abs(y1 - y0)); for (let i = 0; i <= n; i++) for (let k = 0; k < w; k++) dot(Math.round(x0 + (x1 - x0) * i / n) + k, Math.round(y0 + (y1 - y0) * i / n)); };
    if (r <= 5) { for (let i = 0; i < Math.min(4, r); i++) line(2 + i * 7, 1 + (i & 1), 1 + i * 7, 16, 3); if (r === 5) line(0, 13, 28, 3, 2); }
    else String(r).split('').forEach((ch, i) => { const b = tzDigits[+ch]; for (let y = 0; y < 5; y++) for (let x = 0; x < 3; x++) if (b[y * 3 + x] === '1') for (let k = 0; k < 9; k++) dot(i * 11 + x * 3 + k % 3, 1 + y * 3 + Math.floor(k / 3)); });
  }
  const tzOff = () => ZG.off || (ZG.off = lsGet('mtsfj-eleven') !== null);   // (the eleventh found: the HUD gone for good, its numbers kept)
  function tzHud() {                               // bottom right the points (the game's yellow), bottom left the round in red chalk and the perk
    if (!ZG.hud) {
      const st = document.createElement('style');
      st.textContent = '.tz-pts{position:absolute;z-index:2;right:clamp(20px,6vw,96px);bottom:58px;font:16px/1 var(--pixel);letter-spacing:.06em;color:#ffd84a;text-shadow:1px 1px 0 #3b2306,-1px 0 0 #3b2306,0 -1px 0 #3b2306;pointer-events:none}'
        + '.tz-hud{position:absolute;z-index:2;left:clamp(20px,6vw,96px);bottom:48px;display:flex;align-items:flex-end;gap:14px;pointer-events:none}'   // (above the secrets' pill: it shares the corner)
        + '.hero .tz-hud canvas{position:static;inset:auto;width:72px;height:36px;image-rendering:pixelated}.tz-hud .tz-perkicon{width:64px;height:64px;background:0 0/100% 1300% repeat-y;image-rendering:pixelated}'
        + '.tz-pop{animation:tzpop .3s cubic-bezier(.3,1.6,.5,1) both,tzshine .42s steps(12) .3s both}@keyframes tzpop{from{transform:scale(0)}to{transform:scale(1)}}'
        + '@keyframes tzshine{from{background-position:0 8.3333%}to{background-position:0 108.3333%}}@media (prefers-reduced-motion:reduce){.tz-pop,.tz-plus,.tz-tag{animation:none}}'   // (its 13 frames: the icon, the shine, the icon again)
        + '.tz-plus,.tz-tag{position:absolute;z-index:3;font:12px/1 var(--pixel);pointer-events:none;transform:translate(-50%,-100%);animation:tzup 1s ease-out forwards}'
        + '.tz-plus{color:#ffd84a;text-shadow:1px 1px 0 #3b2306}.tz-tag{color:#d9493c;text-shadow:1px 1px 0 #1a0606;animation-duration:1.8s}'
        + '@keyframes tzup{to{transform:translate(-50%,-230%);opacity:0}}'
        + '.hero canvas.tz-drink{position:absolute;z-index:1;inset:auto auto 0 auto;image-rendering:pixelated;pointer-events:none}'
        + '@media (max-width:720px){.tz-pts{right:14px;bottom:50px}.tz-hud{left:auto;right:14px;bottom:72px;gap:8px}.hero .tz-hud canvas{width:36px;height:18px}.tz-hud .tz-perkicon{width:32px;height:32px}}';   // (a phone: at 1x, right, stacked over the secrets' pill, clear of the page's title)
      document.head.appendChild(st);
      const pts = document.createElement('div'); pts.className = 'tz-pts';
      const box = document.createElement('div'); box.className = 'tz-hud';
      const chalk = document.createElement('canvas'); chalk.width = 36; chalk.height = 18;
      const perks = {};                              // (each its frames: the icon, then a shine across it)
      for (const k of PERK_ORDER) { const p = document.createElement('div'); p.className = 'tz-perkicon'; p.style.backgroundImage = PERKS[k].icon; p.hidden = true; perks[k] = p; }
      box.append(chalk, ...PERK_ORDER.map((k) => perks[k])); hero.append(pts, box);
      ZG.hud = { pts, chalk, perks, r: 0 };
    }
    for (const k of PERK_ORDER) if (ZG.seen && !ZG.has[k] && !ZG.imgs[k] && ZG.pts >= PERKS[k].price) { ZG.imgs[k] = new Image(); ZG.imgs[k].src = PERKS[k].drink; }   // (a drink ready once it can be bought)
    const H = ZG.hud;
    const off = tzOff();
    H.pts.textContent = ZG.pts; H.pts.hidden = off || !ZG.seen;
    H.chalk.hidden = off || !ZG.began; if (!off && ZG.began && H.r !== ZG.round) { tzChalk(H.chalk.getContext('2d'), ZG.round); H.r = ZG.round; }
    for (const k of PERK_ORDER) H.perks[k].hidden = off || !ZG.has[k] || (ZG.drink >= 0 && ZG.dk === k);
  }
  function tzPop(cls, txt, x, y, col) {            // a word rising from a point of the street (col: its colour, else the class's)
    if (tzOff()) return;
    const r = canvas.getBoundingClientRect(), hr = hero.getBoundingClientRect(), d = document.createElement('div');
    d.className = cls; d.textContent = txt; if (col) d.style.color = col;
    d.style.left = (r.left - hr.left + (x - camera.left) / (camera.right - camera.left) * r.width) + 'px';
    d.style.top = (r.top - hr.top + (y + camera.top) / (camera.top - camera.bottom) * r.height) + 'px';
    hero.appendChild(d); setTimeout(() => d.remove(), 2000);
  }
  // ======== street.js 3094
  function tzSoda(x) {                             // a machine: its perk for its price (its tag, in its colour, when short of points)
    const k = x < PERKS.speed.x1 ? 'speed' : x < PERKS.tap.x1 ? 'tap' : 'jugg', P = PERKS[k];
    if (ZG.has[k] || ZG.drink >= 0) return;
    if (ZG.pts < P.price) { tzPop('tz-tag', String(P.price), ...H.sodaTag(k), P.col); return; }
    ZG.pts -= P.price; ZG.has[k] = true; ZG.dk = k; lsSet('mtsfj-tz-points', ZG.pts); lsSet(P.ls, '1');
    if (reduced) { tzHud(); tzPerk(k); return; }
    if (!ZG.cv) { ZG.cv = document.createElement('canvas'); ZG.cv.width = JD.w; ZG.cv.height = JD.h; ZG.cv.className = 'tz-drink'; }
    if (!ZG.imgs[k]) { ZG.imgs[k] = new Image(); ZG.imgs[k].src = P.drink; }
    ZG.img = ZG.imgs[k];                           // (one layout, JD, for the three: only its sheet changes)
    const r = canvas.getBoundingClientRect(), hr = hero.getBoundingClientRect(), px = 2 * H.scale();   // twice the street's pixel: close
    Object.assign(ZG.cv.style, { width: JD.w * px + 'px', height: JD.h * px + 'px', left: Math.round(hr.width * (hr.width < 720 ? 0.36 : 0.56) - JD.cx * px) + 'px' });   // (the view's centre at 56 %; on a phone at 36 %: the bottle in sight)
    hero.insertBefore(ZG.cv, canvas.nextSibling); ZG.drink = 0; tzHud();   // (over the street, under the page's words and the HUD)
  }
  function tzDrink(dt) {                           // the drink in first person (its frames), the head tipping back to drink, a dip at each gulp, then the perk's icon
    if (ZG.drink < 0) return;
    const t0 = ZG.drink, t = (ZG.drink += dt), D = JD, f = Math.floor(t * D.fps), g = ZG.cv.getContext('2d');
    g.clearRect(0, 0, D.w, D.h);
    if (f < D.n && ZG.img.complete) g.drawImage(ZG.img, (f % D.cols) * D.w, Math.floor(f / D.cols) * D.h, D.w, D.h, 0, 0, D.w, D.h);
    const at = (s) => t0 < s && t >= s;            // its sounds, on their frames
    const sm = (x) => { x = Math.min(1, Math.max(0, x)); return x * x * (3 - 2 * x); };
    const k = sm((t - 0.95) / 0.35) * (1 - sm((t - 2.2) / 0.35)), bob = D.gulps.reduce((a, s) => a + Math.exp(-Math.pow((t - s - 0.05) / 0.08, 2)), 0);
    const dpr = window.devicePixelRatio || 1, y = Math.round((4 * k + 1.5 * bob * k) * dpr) / dpr;   // (whole device pixels: the street is never resampled)
    canvas.style.transform = y > 0 ? 'translateY(' + y + 'px)' : '';
    if (f >= D.n) { ZG.drink = -1; canvas.style.transform = ''; ZG.cv.remove(); tzHud(); tzPerk(ZG.dk); }
  }
  function tzPerk(k) {                             // its icon, for good (Juggernog's: the secret)
    const p = ZG.hud.perks[k]; if (!tzOff()) { p.hidden = false; p.classList.remove('tz-pop'); void p.offsetWidth; p.classList.add('tz-pop'); }
    if (k === 'jugg') foundSecret('jugg');
  }
  // ======== street.js 4548
  const FZ = { sw: new Array(11).fill(false), won: false, state: 'dead', boot: -1, live: 0 };   // its screen: dead, boot, live
  // ======== street.js 4550
  const PXF = { F: '111100110100100', U: '101101101101111', S: '111100111001111', E: '111100110100111', '?': '111001011000010',
    H: '101101111101101', I: '111010010010111', T: '111010010010010', M: '101111111101101',
    '0': '111101101101111', '1': '010110010010111', '3': '111001111001111', '6': '111100111101111' };
  function fzPx(x, y, w, h) { ag.fillRect(x * AK, y * AK, w * AK, h * AK); }   // scene px (from ARC.x, ARC.y) onto the canvas
  // the display, column u (0 .. FZW - 1): its top row; its outline as the current path; a band across it (u0 px from its
  // left, n wide); a row of it (v from its top); a glyph on it (its left at u0, on its middle rows)
  const fzTop = (u) => Math.round(FZS[0][1] + (u + 0.5) / FZW * (FZS[1][1] - FZS[0][1]));
  function fzClip() { ag.beginPath(); for (let u = 0; u < FZW; u++) ag.rect((FZS[0][0] + u) * AK, fzTop(u) * AK, AK, FZH * AK); }
  function fzBox(u0, n) { for (let u = Math.max(0, Math.round(u0)); u < Math.min(FZW, Math.round(u0 + n)); u++) fzPx(FZS[0][0] + u, fzTop(u), 1, FZH); }
  function fzRow(u0, n, v) { for (let u = Math.max(0, u0); u < Math.min(FZW, u0 + n); u++) fzPx(FZS[0][0] + u, fzTop(u) + v, 1, 1); }
  function fzGlyph(ch, u0) {
    const g = PXF[ch]; if (!g) return;
    const v0 = (FZH - 5) >> 1;
    for (let k = 0; k < 15; k++) { const u = u0 + k % 3; if (g[k] === '1' && u >= 0 && u < FZW) fzPx(FZS[0][0] + u, fzTop(u) + v0 + ((k / 3) | 0), 1, 1); }
  }
  const FZ_TICK = 'HI 1ST MTF 160303   ';   // the high scores, across the display: one glyph per 4 px
  function drawFuseScreen(pw) {                // the box's display
    ag.save(); fzClip(); ag.clip(); fzScreen(pw); ag.restore();
  }
  function fzScreen(pw) {
    const tt = arcS.t, b = FZ.boot, mid = (n) => (FZW - (4 * n - 1)) >> 1;
    const gl = ag.createLinearGradient(0, fzTop(0) * AK, 0, (fzTop(0) + FZH) * AK);
    gl.addColorStop(0, '#16121f'); gl.addColorStop(1, '#08060e'); ag.fillStyle = gl; fzBox(0, FZW);   // the glass, dark
    if (pw < 0.5) return;
    const glow = (col, a) => { ag.globalCompositeOperation = 'lighter'; ag.globalAlpha = a * pw; ag.fillStyle = col; fzBox(0, FZW); ag.globalCompositeOperation = 'source-over'; ag.globalAlpha = 1; };
    if (FZ.state === 'dead') {                 // the prompt: FUSE, then a ?, in turn (a display narrower than its four glyphs: FUSE
      const fit = FZW >= 15, step = !fit && reduced, run = fit || step ? 1.6 : (16 + FZW) / 12, ph = tt % (run + 0.8);   // runs
      if (ph < run) {                          // across it; reduced motion: FU, then SE)
        ag.fillStyle = '#b5772f';
        if (fit) ['F', 'U', 'S', 'E'].forEach((c, i) => fzGlyph(c, mid(4) + i * 4));
        else if (step) (ph < 0.8 ? ['F', 'U'] : ['S', 'E']).forEach((c, i) => fzGlyph(c, mid(2) + i * 4));
        else ['F', 'U', 'S', 'E'].forEach((c, i) => fzGlyph(c, FZW - Math.floor(ph * 12) + i * 4));
        glow('#e39b45', 0.05);
      } else if (ph < run + 0.5) { ag.fillStyle = '#e39b45'; fzGlyph('?', mid(1)); glow('#e39b45', 0.04); }
      return;
    }
    if (FZ.state === 'boot') {                                                       // a flash, the test bars, the memory check
      if (b < 0.12) { ag.fillStyle = '#eaf6ff'; ag.globalAlpha = 1 - b / 0.12 * 0.5; fzBox(0, FZW); ag.globalAlpha = 1; }
      else if (b < 0.5) ['#ff5a8a', '#ffd36b', '#6dff9b', '#6ad5ff'].forEach((c, k) => { ag.fillStyle = c; fzBox(k * FZW / 4, FZW / 4); });
      else for (let v = 0; v < FZH; v += 2) { ag.fillStyle = Math.random() < 0.5 ? '#26346a' : '#9ff6ff'; fzRow((Math.random() * 3) | 0, 2 + ((Math.random() * (FZW - 4)) | 0), v); }
      return;
    }
    // live: its high scores running across the display (still, on MTF, if reduced)
    ag.fillStyle = '#0b0d26'; fzBox(0, FZW);
    if (reduced) { ag.fillStyle = '#9ff6ff'; ['M', 'T', 'F'].forEach((c, i) => fzGlyph(c, mid(3) + i * 4)); }
    else {
      const n = FZ_TICK.length * 4, o = Math.floor((tt - FZ.live) * 8) % n;
      for (let i = 0; i < FZ_TICK.length; i++) for (const w of [0, n]) {
        const u0 = i * 4 - o + w + FZW; if (u0 < -3 || u0 >= FZW) continue;
        ag.fillStyle = i < 6 ? '#ffd36b' : i < 10 ? '#9ff6ff' : '#e6f6ff'; fzGlyph(FZ_TICK[i], u0);
      }
    }
    glow('#9ff6ff', 0.08);
  }
  // the cabinets that boot after the box's display, one after the other down the row, each on its own glass: [screen, light]
  // ======== street.js 4606
  function drawBoot() {                        // the cabinets boot one after the other: flash, bars, check, attract
    if (FZ.boot < 0) return;
    for (let i = 0; i < BOOT_Q.length; i++) {
      const b = FZ.boot - 0.18 * (i + 1), [q, col] = BOOT_Q[i], h = Math.round(q[3][1] - q[0][1]);
      if (b < 0 || b > 2.6) continue;
      if (b < 0.12) { ag.globalAlpha = 0.85; ag.fillStyle = '#eaf6ff'; arcQuad(q); }
      else if (b < 0.5) ['#ff5a8a', '#ffd36b', '#6dff9b', '#6ad5ff'].forEach((c, k) => { ag.globalAlpha = 0.75; ag.fillStyle = c; arcQuad(q, 0, 1, k / 4, (k + 1) / 4); });
      else if (b < 0.85) for (let r = 0; r < h; r += 2) { ag.globalAlpha = 0.75; ag.fillStyle = Math.random() < 0.5 ? '#203060' : col; arcQuad(q, 0, 1, r / h, (r + 1) / h); }
      else {                                   // attract mode: bright, a band rolling down, fading back into the room's own
        ag.globalCompositeOperation = 'lighter'; ag.globalAlpha = Math.min(1, (2.6 - b) / 0.8) * 0.3;
        ag.fillStyle = col; arcQuad(q); const r = Math.floor((b * 10) % h); ag.fillStyle = '#ffffff'; arcQuad(q, 0, 1, r / h, (r + 1) / h);
        ag.globalCompositeOperation = 'source-over';
      }
      ag.globalAlpha = 1;
    }
  }
  // ======== street.js 4653
  function arcPlay(i, kb) {                    // the game's dialog; its script and styles the first time (the last machine asked wins)
    if (PW.on) return;
    ARCG.want = [i, !!kb];
    if (window.ARCADE) { window.ARCADE.open(i, { kb: !!kb, onPlay: (n) => { ARCG.on = n; drawArcade(); } }); return; }
    if (ARCG.js) return;
    ARCG.js = 1;
    let n = 0;
    const done = () => { if (++n < 2) return; ARCG.js = 2; if (window.ARCADE) arcPlay(ARCG.want[0], ARCG.want[1]); else ARCG.js = 0; };
    const l = document.createElement('link'); l.rel = 'stylesheet'; l.href = A_ + 'arcade.css?v=1'; l.dataset.arcade = '1'; l.onload = l.onerror = done; document.head.appendChild(l);
    const sc = document.createElement('script'); sc.src = A_ + 'arcade.js?v=2'; sc.onload = done; sc.onerror = () => { ARCG.js = 0; }; document.head.appendChild(sc);
  }
  // a keyboard's way in: a button in the street, shown when it takes the focus (as the camera screen's), the first cabinet;
  // the dialog's own keys go from machine to machine
  // ======== street.js 4666
  const ARC_KB = { fr: "Jouer à l'arcade", en: 'Play the arcade' };
  const arcKb = document.createElement('button'); arcKb.type = 'button'; arcKb.className = 'r6-kb arc-kb';
  arcKb.addEventListener('click', () => arcPlay(0, true)); hero.appendChild(arcKb);
  const arcKbLang = () => { arcKb.textContent = ARC_KB[document.documentElement.lang === 'en' ? 'en' : 'fr']; };
  arcKbLang(); new MutationObserver(arcKbLang).observe(document.documentElement, { attributes: true, attributeFilter: ['lang'] });
  // ======== street.js 4673
  const FZ_TXT = {
    fr: { title: 'FUSIBLES', close: 'Fermer', off: 'pas de courant', on: 'courant rétabli', plate: "salle d'arcade · 11 circuits", sw: 'fusible ', lever: 'levier MAIN',
      hs: 'meilleurs scores\n1ER  MTF  160303\n2E   AAA  100000\n3E   CPU  064000' },
    en: { title: 'FUSE BOX', close: 'Close', off: 'no power', on: 'power restored', plate: 'arcade room · 11 circuits', sw: 'fuse ', lever: 'MAIN lever',
      hs: 'high scores\n1ST  MTF  160303\n2ND  AAA  100000\n3RD  CPU  064000' } };
  const FZ_T = () => FZ_TXT[document.documentElement.lang === 'en' ? 'en' : 'fr'];
  const fz = document.createElement('div'); fz.className = 'pc fz'; fz.setAttribute('role', 'dialog'); fz.setAttribute('aria-modal', 'true');
  fz.innerHTML = '<div class="pc-win fz-win"><div class="pc-bar"><span class="fz-title"></span><button class="pc-x" type="button">×</button></div>'
    + '<div class="fz-box"><div class="fz-top"><i class="fz-main"></i><span class="fz-status" aria-live="polite"></span></div>'
    + '<div class="fz-row"></div><button class="fz-lever" type="button"><b></b><span>MAIN</span></button><p class="fz-plate"></p><pre class="fz-hs" hidden></pre></div></div>';
  document.body.appendChild(fz);
  const fzMain = fz.querySelector('.fz-main'), fzStatus = fz.querySelector('.fz-status'), fzX = fz.querySelector('.pc-x'), fzHs = fz.querySelector('.fz-hs');
  const fzSw = [];
  for (let i = 0; i < 11; i++) {
    const b = document.createElement('button'); b.type = 'button'; b.className = 'fz-sw'; b.innerHTML = '<i></i><b></b>'; b.style.setProperty('--i', i);
    b.addEventListener('click', () => fzToggle(i)); fz.querySelector('.fz-row').appendChild(b); fzSw.push(b);
  }
  function openFuse() {
    const T = FZ_T();
    if (fz.classList.contains('won')) { FZ.sw.fill(false); fz.classList.remove('won'); fzHs.hidden = true; }   // entered again, it plays again
    fz.setAttribute('aria-label', T.title); fz.querySelector('.fz-title').textContent = T.title; fzX.setAttribute('aria-label', T.close);
    fzStatus.textContent = T.off; fz.querySelector('.fz-plate').textContent = T.plate; fzHs.textContent = T.hs;
    fzSw.forEach((b, i) => { b.setAttribute('aria-label', T.sw + (i + 1)); b.setAttribute('aria-pressed', String(FZ.sw[i])); });
    fz.classList.toggle('ten', found.length >= SECRET_N); fz.classList.remove('armed', 'dark'); fzLever.setAttribute('aria-label', T.lever);
    fz.classList.add('on'); fzSw[0].focus();
    if (!reduced) pwUnlit();
  }
  function closeFuse() { fz.classList.remove('on'); }
  // the eleventh's lever, under the switches: red, MAIN, only once all the secrets are found. The year on the switches arms it
  // (all found, the box powers up and waits for it); pulled, the box goes dark and shuts, and the street's power goes
  // red. Unarmed, it clacks back with the main LED's stutter
  const fzLever = fz.querySelector('.fz-lever');
  function fzArm() { fz.classList.add('won', 'armed'); fzStatus.textContent = FZ_T().on + ' · MAIN'; FZ.won = true; }
  fzLever.addEventListener('click', () => {
    if (fzLever.classList.contains('pull')) return;
    if (!fz.classList.contains('armed')) {
      fzLever.classList.remove('try'); void fzLever.offsetWidth; fzLever.classList.add('try');
      fzMain.classList.remove('try'); void fzMain.offsetWidth; fzMain.classList.add('try'); return;
    }
    fzLever.classList.add('pull'); fz.classList.add('dark');
    setTimeout(() => { closeFuse(); fz.classList.remove('dark', 'armed', 'won'); FZ.sw.fill(false); fzLever.classList.remove('pull'); startEleven(); }, reduced ? 250 : 700);
  });
  function fzToggle(i) {
    if (fz.classList.contains('won')) return;
    FZ.sw[i] = !FZ.sw[i]; fzSw[i].setAttribute('aria-pressed', String(FZ.sw[i]));
    if (FZ.sw.reduce((v, on) => v * 2 + (on ? 1 : 0), 0) === FZ_CODE) { if (fz.classList.contains('ten')) fzArm(); else fzWin(); return; }
    fzMain.classList.remove('try'); void fzMain.offsetWidth; fzMain.classList.add('try');   // no power: the main LED tries, and dies
  }
  function fzWin() {
    fz.classList.add('won'); fzStatus.textContent = FZ_T().on; FZ.won = true;
    if (reduced) { fzHs.hidden = false; FZ.state = 'live'; FZ.live = arcS.t; foundSecret('fuses'); drawArcade(); frame(); return; }
    setTimeout(function go(n) {                // the cut waits for the unlit street (3 s at most)
      if (!PW.ready && n < 30) { setTimeout(go, 100, n + 1); return; }
      closeFuse(); foundSecret('fuses'); powerCut();
    }, 900, 0);
  }
  fzX.addEventListener('click', closeFuse);
  fz.addEventListener('click', (ev) => { if (ev.target === fz) closeFuse(); });
  document.addEventListener('keydown', (ev) => { if (ev.key === 'Escape' && fz.classList.contains('on')) closeFuse(); });
  // ======== street.js 5595
  function launchShell() {
    const P = H.shell(38, GOLD), S = newPoints(P.length, 2.2), R = newPoints(8);
    scene.add(R.pts); PW.shell = { P, S, R, t: 0, x: 905, y: 104, tr: [], burst: false };
  }
  function stepShell(dt) {
    const B = PW.shell, t = (B.t += dt);
    if (t < 0.9) {
      const k = t / 0.9, ry = 330 + (B.y - 330) * (1 - (1 - k) * (1 - k));
      B.tr.unshift(ry); if (B.tr.length > 8) B.tr.length = 8;
      for (let j = 0; j < 8; j++) { const v = 1 - j / 8; B.R.pos[j * 3] = B.x; B.R.pos[j * 3 + 1] = -B.tr[Math.min(j, B.tr.length - 1)]; B.R.col.set([v, 0.85 * v, 0.6 * v], j * 3); }
      B.R.geo.attributes.position.needsUpdate = true; B.R.geo.attributes.color.needsUpdate = true; return;
    }
    if (!B.burst) { B.burst = true; scene.remove(B.R.pts); B.R.geo.dispose(); B.R.pts.material.dispose(); scene.add(B.S.pts); }
    const tb = t - 0.9, e = 1 - Math.pow(1 - Math.min(1, tb / 0.5), 3), fall = Math.max(0, tb - 0.75);
    for (let i = 0; i < B.P.length; i++) {
      const p = B.P[i], tw = tb > 0.5 ? 0.55 + 0.45 * Math.random() : 1;
      B.S.pos[i * 3] = B.x + p[0] * e; B.S.pos[i * 3 + 1] = -B.y + p[1] * e - fall * fall * 14; B.S.col.set([p[2] * tw, p[3] * tw, p[4] * tw], i * 3);
    }
    B.S.geo.attributes.position.needsUpdate = true; B.S.geo.attributes.color.needsUpdate = true;
    B.S.pts.material.opacity = Math.max(0, 1 - fall / 1.3);
    if (fall > 1.3) { scene.remove(B.S.pts); B.S.geo.dispose(); B.S.pts.material.dispose(); PW.shell = null; STAGE.done('shell'); }
  }
  // ======== street.js 5986
  // ---- easter egg: the graded card in the Pokémon Center's showcase, shown up close on hover (tap on touch) ----
  const slabTip = document.createElement('div'); slabTip.className = 'slab-tip'; slabTip.setAttribute('aria-hidden', 'true');   // a pointer's hint over the (aria-hidden) street: not for a screen reader
  slabTip.innerHTML = '<img alt="Léviator chromatique, carte gradée 10 / shiny Gyarados, graded 10">';
  hero.appendChild(slabTip);
  let slabOK = false; slabTip.querySelector('img').onload = () => { slabOK = true; }; lateImg(slabTip.querySelector('img'), A_ + 'slab_gyarados.webp?v=1');   // (late; the tip waits for it)
  // ======== street.js 5999
  function showSlab(ev, on) {
    on = on && slabOK; slabTip.classList.toggle('on', on);
    if (on) foundSecret('slab');
    if (on) { const r = hero.getBoundingClientRect(); const th = slabTip.offsetHeight || 530; slabTip.style.left = Math.max(8, Math.min(ev.clientX - r.left + 18, r.width - 328)) + 'px'; slabTip.style.top = Math.max(8, Math.min(ev.clientY - r.top - th + 40, r.height - th - 8)) + 'px'; }
  }
  // ======== street.js 6008
  const SECRETS = { slab: ['la carte en vitrine', 'the card in the showcase'], konami: ['le code aux 30 vies', 'the 30-lives code'],
    killua: ['les quatre héros', 'the four heroes'],          // (its id kept: Kirua, Naruto, Red and Luffy, each clicked: fourHit)
    stars: ['les seize étoiles', 'the sixteen stars'], fuses: ['les fusibles', 'the fuses'], mars: ['mars', 'Mars'], om: ["l'affiche de l'OM", 'the OM flyer'],
    ace: ["l'ACE", 'the ACE'], jugg: ["l'atout Mastodonte", 'Juggernog'], catch: ['la capture', 'the catch'],
    bise: ['la bise', 'a kiss'] };                  // (the study's window clicked: she kisses him)
  const SECRET_N = Object.keys(SECRETS).length, SECRET_KEY = 'mtsfj-secrets';
  // what this browser found; ids that are no longer secrets (dojo, pc, terminal) are dropped, from the stored list too
  let found = [];
  try { const kept = JSON.parse(localStorage.getItem(SECRET_KEY) || '[]'); found = kept.filter(k => k in SECRETS);
    if (found.length !== kept.length) localStorage.setItem(SECRET_KEY, JSON.stringify(found)); } catch (e) { found = []; }
  const secBtn = document.createElement('button'); secBtn.type = 'button'; secBtn.className = 'secrets'; hero.appendChild(secBtn);
  const secList = document.createElement('ul'); secList.className = 'secrets-list'; secList.hidden = true; hero.appendChild(secList);
  // the eleventh is not one of the secrets (SECRET_N counts only them): once they are all found, the list gains a line that counts
  // for nothing, the way to it; found (the fuse box's red MAIN lever, armed by 2003), it is kept as { at, order }, the
  // order the secrets were found in. When each was found is kept too, from now on (the trophies' trajectory)
  const lsJSON = (k, d) => { try { const v = JSON.parse(localStorage.getItem(k)); return v === null || v === undefined ? d : v; } catch (e) { return d; } };
  let eleven = lsJSON('mtsfj-eleven', null);
  const secAt = lsJSON('mtsfj-secrets-at', {});
  const FOUR = (() => { const v = lsJSON('mtsfj-four', null), k = v && Array.isArray(v.k) ? v.k : [];   // the four heroes clicked so far
    return { k: k.filter((q, i) => ['kirua', 'naruto', 'red', 'luffy'].includes(q) && k.indexOf(q) === i), at: v && Array.isArray(v.at) ? v.at : null }; })();
  function paintSecrets(pop) {
    secBtn.hidden = !found.length; secBtn.textContent = 'secrets ' + (eleven ? (SECRET_N + 1) + '/' + SECRET_N + ' ✦' : found.length + '/' + SECRET_N);
    const en = document.documentElement.lang === 'en' ? 1 : 0;
    secList.innerHTML = Object.keys(SECRETS).map(k => found.includes(k) ? '<li class="got">✦ ' + SECRETS[k][en] + '</li>'
      : '<li>· ???' + (k === 'killua' && FOUR.k.length ? ' ' + '✧'.repeat(FOUR.k.length) : '') + '</li>').join('')
      + (found.length < SECRET_N ? '' : eleven ? '<li class="eleven got">✦ 16 · 03 · 2003 — easter egg complete</li>'
        + '<li class="eleven">→ ' + (en ? 'your trophies are waiting: the Pokémon Center\'s PC' : 'les trophées vous attendent : le PC du Centre Pokémon') + '</li>'
        : '<li class="eleven">· ' + (en ? 'the power is yours — the fuse box' : 'le courant est à vous — la boîte à fusibles') + '</li>');
    if (pop) { secBtn.classList.remove('pop'); void secBtn.offsetWidth; secBtn.classList.add('pop'); }
  }
  function foundSecret(k) {
    if (!(k in SECRETS) || found.includes(k)) return;
    found.push(k); secAt[k] = Date.now();
    try { localStorage.setItem(SECRET_KEY, JSON.stringify(found)); localStorage.setItem('mtsfj-secrets-at', JSON.stringify(secAt)); } catch (e) {}
    paintSecrets(true);
  }
  function foundEleven() {                     // (replayable: found once, kept)
    if (!eleven) { eleven = { at: Date.now(), order: found.slice() }; try { localStorage.setItem('mtsfj-eleven', JSON.stringify(eleven)); } catch (e) {} }
    paintSecrets(true); ZG.off = true; tzHud();   // (the jugg HUD gone for good: its numbers kept)
  }
  secBtn.addEventListener('click', (ev) => { ev.stopPropagation(); paintSecrets(false); secList.hidden = !secList.hidden; });
  document.addEventListener('click', () => { secList.hidden = true; });
  // the secrets' keys: the list's button says whether it is open (whoever hides it); Esc closes the list when no window
  // is open over it; Tab and Shift+Tab stay inside an open modal window (MATHIS-PC, the fuse box, the catch, the
  // Pokémon PC), round and round
  secList.id = 'secrets-list'; secBtn.setAttribute('aria-controls', 'secrets-list'); secBtn.setAttribute('aria-expanded', 'false');
  new MutationObserver(() => secBtn.setAttribute('aria-expanded', String(!secList.hidden))).observe(secList, { attributes: true, attributeFilter: ['hidden'] });
  const secModal = () => document.querySelector('.cb.on') || document.querySelector('.pk.on') || document.querySelector('.pc.on');
  const secFocusables = (M) => [...M.querySelectorAll('a[href], button:not([disabled]), input:not([disabled]), select:not([disabled]), textarea:not([disabled]), [tabindex]:not([tabindex="-1"])')]
    .filter((e) => e.getClientRects().length > 0 && getComputedStyle(e).visibility !== 'hidden');
  window.addEventListener('keydown', (ev) => {
    if (ev.key === 'Tab') {
      const M = secModal(); if (!M) return;
      const F = secFocusables(M); if (!F.length) { ev.preventDefault(); return; }
      const i = F.indexOf(document.activeElement);
      if (ev.shiftKey ? i <= 0 : (i < 0 || i === F.length - 1)) { ev.preventDefault(); F[ev.shiftKey ? F.length - 1 : 0].focus(); }
    } else if (ev.key === 'Escape' && !secList.hidden && !secModal()) { ev.stopPropagation(); secList.hidden = true; secBtn.focus(); }
  }, true);
  paintSecrets(false);

  // ---- easter egg #2: the lit monitor in the window opens MATHIS-PC (only while the screen is on) ----
  // desktop: [icon, label, action]; action is a link {href} or a function; Valorant runs one round (openValo, below)
  const fileImg = (k) => A_ + 'file_' + k + '.webp?v=1', appImg = (k) => A_ + 'app_' + k + '.webp?v=1';
  function txl(fr, en) { return document.documentElement.lang === 'en' ? en : fr; }   // (the page's language, now)
  const DESK = [
    [fileImg('folder'), 'Documents', () => openDocs()],
    [fileImg('terminal'), 'Terminal', () => openTerminal()],
    [appImg('youtube'), 'YouTube', { href: 'https://www.youtube.com/' }], [appImg('twitch'), 'Twitch', { href: 'https://www.twitch.tv/' }],
    [appImg('discord'), 'Discord', { href: 'https://discord.com/' }], [appImg('github'), 'GitHub', { href: 'https://github.com/mtsfj' }],
    [appImg('vscode'), 'VS Code', { href: 'https://github.dev/mtsfj/mtsfj.github.io' }],
    [appImg('claude'), 'Claude', { href: 'https://claude.ai/' }], [appImg('valorant'), 'Valorant', () => openValo()],
    [fileImg('secret'), '???', () => openSecret()]];
  const pc = document.createElement('div'); pc.className = 'pc'; pc.setAttribute('role', 'dialog'); pc.setAttribute('aria-modal', 'true'); pc.setAttribute('aria-label', 'MATHIS-PC');
  pc.innerHTML = '<div class="pc-win"><div class="pc-bar"><span>MATHIS-PC</span><button class="pc-x" type="button" aria-label="' + txl('Fermer', 'Close') + '">×</button></div>'
    + '<div class="pc-desk"></div><div class="pc-task"><span>' + txl('▣ démarrer', '▣ start') + '</span><span class="pc-clock"></span></div></div>';
  document.body.appendChild(pc);
  const pcWin = pc.querySelector('.pc-win'), desk = pc.querySelector('.pc-desk');
  function secLang() {                         // the secrets' fixed texts in the page's language (its toggle: at once)
    const t = pc.querySelector('.pc-task span'); if (t) t.textContent = txl('▣ démarrer', '▣ start');
    for (const b of pc.querySelectorAll('.pc-x')) b.setAttribute('aria-label', txl('Fermer', 'Close'));
    scX.setAttribute('aria-label', txl('Fermer', 'Close'));
    const im = slabTip.querySelector('img'); if (im) im.alt = txl('Léviator chromatique, carte gradée 10', 'Shiny Gyarados, graded 10 card');
  }
  secLang(); new MutationObserver(secLang).observe(document.documentElement, { attributes: true, attributeFilter: ['lang'] });
  for (const [src, label, act] of DESK) {
    const el = document.createElement(act && act.href ? 'a' : act ? 'button' : 'span');
    el.className = 'pc-app' + (act ? '' : ' pc-game');
    if (act && act.href) { el.href = act.href; el.target = '_blank'; el.rel = 'noopener'; }
    else if (act) { el.type = 'button'; el.addEventListener('click', act); }
    const im = document.createElement('img'); lateImg(im, src); im.alt = ''; im.width = im.height = 96;   // (late: the computer opens on the live street)
    el.append(im, label); desk.appendChild(el);
  }
  // sub-windows inside the PC, stacked; Esc closes the top one first
  const subs = [];
  function openSub(title, body, cls) {
    const w = document.createElement('div'); w.className = 'pc-sub ' + (cls || '');
    w.style.marginLeft = w.style.marginTop = (subs.length * 18) + 'px';
    w.innerHTML = '<div class="pc-bar"><span></span><button class="pc-x" type="button" aria-label="' + txl('Fermer', 'Close') + '">×</button></div><div class="pc-sub-body"></div>';
    w.querySelector('.pc-bar span').textContent = title;
    w.querySelector('.pc-sub-body').appendChild(body);
    w.querySelector('.pc-x').addEventListener('click', () => closeSub(w));
    pcWin.appendChild(w); subs.push(w); w.querySelector('.pc-x').focus();
    return w;
  }
  function closeSub(w) { const i = subs.indexOf(w); if (i >= 0) subs.splice(i, 1); if (w._stop) w._stop(); w.remove(); }
  // the Documents folder: the thesis, the papers, the CV, as rows [icon, name, action] (action: a link {href}, or a
  // function). To add a paper later: one more line here
  const DOCS = [
    [fileImg('folder'), 'these/', () => { closePC(); document.getElementById('bio').scrollIntoView({ behavior: reduced ? 'auto' : 'smooth' }); }],
    [fileImg('pdf'), 'pinductor.pdf', { href: 'https://arxiv.org/abs/2605.13740' }],
    [fileImg('pdf'), 'CV.pdf', { href: A_ + '../cv.pdf?v=3' }]];
  function openDocs() {
    const list = document.createElement('div');
    for (const [src, label, act] of DOCS) {
      const row = document.createElement(act.href ? 'a' : 'button'); row.className = 'pc-row';
      if (act.href) { row.href = act.href; row.target = '_blank'; row.rel = 'noopener'; }
      else { row.type = 'button'; row.addEventListener('click', act); }
      const im = document.createElement('img'); im.src = src; im.alt = ''; row.append(im, label); list.appendChild(row);
    }
    openSub('Documents', list);
  }
  // ======== street.js 6140
  const XP_G = [
    { id: 'vitrine', at: [886, 613], fr: 'lire la vitrine', en: 'read the showcase', kind: 'hover', base: 0.92, gain: 0.05, dur: 1.0 },
    { id: 'toit', at: [318, 186], fr: 'faire le tour du toit', en: 'circle the roof', kind: 'circle', base: 0.83, gain: 0.08, dur: 1.6 },
    { id: 'lampe', at: [883, 139], fr: 'se poser sur la lampe', en: 'land on the lamp', kind: 'land', base: 0.12, gain: 0.24, dur: 1.5 },
    { id: 'mars', at: [757, 226], fr: 'répondre à Mars', en: 'answer Mars', kind: 'morse', base: 0.1, gain: 0.3, dur: 2.6 },
    { id: 'affiche', at: [770, 430], fr: "attraper l'affiche", en: 'catch the flyer', kind: 'chase', dur: 6 },
    { id: 'arcade', at: [1416, 592], fr: "rallumer l'arcade", en: 'relight the arcade', kind: 'hover', base: 0, gain: 0, dur: 1.0 },
    { id: 'etoile', at: [640, 262], fr: 'toucher une étoile', en: 'touch a star', kind: 'climb', base: 0.05, gain: 0, dur: 1.4 }];
  const XP_HOME = [556, 531], XP_BUDGET = 60, XP_EPS = 0.2, XP_OK = 0.8, XP_WIN = [[549, 518, 568, 539]];   // (XP_WIN: its way out of the window and back in)
  const XP = { on: false, ph: '', t: 0, T: 0, x: 0, y: 0, a: 0, g: null, why: '', alp: 0, from: null, to: null, dur: 0, rows: [], C: {}, tried: {},
    flyX: [], att: null, led: '#ff6fb5', fl: null, saved: lsJSON('mtsfj-explore', null), mesh: null, ledM: null, cv: null, fr: -1, graded: false };
  const XP_COL = { pink: '#ff6fb5', ok: '#5dff9a', no: '#ff4d5e' };
  // ======== street.js 6172
  const xpGoal = (id) => XP_G.find((q) => q.id === id);
  const xpMean = (a) => a.length ? a.reduce((s, v) => s + v, 0) / a.length : 0;
  function xpALP(id) { return xpALPc(XP.C[id] || []); }   // absolute learning progress on a goal
  function xpALPc(c) {                           // (tried once and not made: 0.1, a second look; under 0.05, noise: none)
    if (c.length === 1) return c[0] < XP_OK ? 0.1 : 0;
    const k = Math.min(2, c.length >> 1), v = k ? Math.abs(xpMean(c.slice(-k)) - xpMean(c.slice(-2 * k, -k))) : 0;
    return v >= 0.05 ? v : 0;
  }
  function xpFlyC() {                            // the flyer: it learns where flyers fall and gets closer each time, never close
    const n = (XP.C.affiche || []).length;      // enough: the sheet falls by the lens, out of its reach (0.2, 0.37, 0.54, 0.7 at most)
    return Math.max(0.05, Math.min(0.7, 0.2 + 0.17 * n + (Math.random() - 0.5) * 0.06));
  }
  function xpComp(G) {                           // a goal's competence on this attempt (the flyer's: xpFlyC)
    const n = (XP.C[G.id] || []).length, c = G.base + G.gain * n;
    return G.base > 0 ? Math.max(0, Math.min(1, c + (Math.random() - 0.5) * 0.06)) : 0;
  }
  function xpPick() {                            // the next goal: each once (the nearest first), then by ALP, ε of chance
    const un = XP_G.filter((G) => !XP.tried[G.id]);
    const dist = (G) => Math.hypot(G.at[0] - XP.x, G.at[1] - XP.y) + (G.kind === 'chase' ? 1e4 : 0);   // (the flyer last: it waits for one to fall)
    if (un.length) { un.sort((a, b) => dist(a) - dist(b)); return [un[0], 'explo', 0]; }
    if (Math.random() < XP_EPS) return [XP_G[(Math.random() * XP_G.length) | 0], 'eps', 0];
    const w = XP_G.map((G) => xpALP(G.id)), tot = w.reduce((s, v) => s + v, 0);
    if (tot < 1e-6) return [XP_G[(Math.random() * XP_G.length) | 0], 'eps', 0];
    let r = Math.random() * tot; for (let i = 0; i < w.length; i++) { r -= w[i]; if (r <= 0) return [XP_G[i], 'lp', w[i]]; }
    return [XP_G[XP_G.length - 1], 'lp', w[w.length - 1]];
  }
  // ======== street.js 6222
  function xpRecord(c, note) {                   // an attempt's outcome: its competence (null: none to measure), the log's row
    const G = XP.g; XP.tried[G.id] = true;
    if (c != null) (XP.C[G.id] = XP.C[G.id] || []).push(c);
    const ok = note === 'other' || (c != null && c >= XP_OK);
    XP.rows.push({ id: G.id, why: XP.why, alp: +XP.alp.toFixed(2), c: c == null ? null : +c.toFixed(2), ok, note: note || '', x: Math.round(XP.x), y: Math.round(XP.y) });
    XP.fl = { t: 0, col: ok ? XP_COL.ok : XP_COL.no }; XP.ph = 'flash'; XP.t = 0;
  }
  // ======== street.js 6251
  function xpSave() { XP.saved = { at: Date.now(), rows: XP.rows.slice() }; try { localStorage.setItem('mtsfj-explore', JSON.stringify(XP.saved)); } catch (e) {} }
  // ======== street.js 6229
  function xpLaunch() {                          // the command: refused while the finale runs or it is out already
    const L = txl(0, 1);
    if (XP.on) return [L ? 'the agent is already out.' : "l'agent est déjà dehors."];
    if (FINS.t >= 0) return [L ? 'the street is busy: later.' : 'la rue est occupée : plus tard.'];
    const head = L ? ['explore.py: an autotelic agent. it picks its goals', 'by its learning progress. it is in the street now.']
      : ['explore.py : un agent autotélique. il choisit ses buts', "selon son progrès d'apprentissage. il est dans la rue."];
    Object.assign(XP, { rows: [], C: {}, tried: {}, flyX: [], T: 0, t: 0, x: XP_HOME[0], y: XP_HOME[1], a: 0, ph: 'out', att: null, fl: null });
    { xpSimulate(); return head.concat([L ? '(it ran in simulation. cat explore.log)' : '(il a couru en simulation. cat explore.log)']); }
    XP.on = true; STAGE.done('xp');                // (its place asked as it comes out: stepExplore)
    setTimeout(() => closePC(), 1400);
    return head.concat([L ? '(this window closes: watch the street)' : '(cette fenêtre se ferme : regardez la rue)']);
  }
  // ======== street.js 6241
  function xpSimulate() {                        // reduced motion: the same choices and competences, the flights' times added up
    XP.x = XP_HOME[0]; XP.y = XP_HOME[1];
    while (XP.T < XP_BUDGET) {
      const [G, why, alp] = xpPick(); XP.g = G; XP.why = why; XP.alp = alp;
      const to = G.kind === 'chase' ? [770, 430] : G.at; XP.T += Math.max(0.7, Math.min(3, Math.hypot(to[0] - XP.x, to[1] - XP.y) / 150)) + (G.kind === 'chase' ? 5 : G.dur) + 0.5; XP.x = to[0]; XP.y = to[1];
      const n = (XP.C[G.id] || []).length;
      void n; xpRecord(G.kind === 'chase' ? xpFlyC() : xpComp(G));
    }
    xpSave();
  }
  // ======== street.js 6328
  function xpLog() {                             // explore.log: each attempt, then the map it learnt
    const R = XP.saved && XP.saved.rows; if (!R || !R.length) return null;
    const en = txl(0, 1), num = (v) => en ? v.toFixed(2) : v.toFixed(2).replace('.', ','), nm = (id) => { const G = xpGoal(id); return G ? (en ? G.en : G.fr) : id; };
    const out = [en ? 'explore.py · autotelic agent · goals: this street · 60 s' : 'explore.py · agent autotélique · buts : cette rue · 60 s',
      en ? 'each goal once, then by learning progress (ε = 0.2)' : "chaque but une fois, puis selon le progrès (ε = 0,2)"];
    R.forEach((r, i) => {
      const why = r.why === 'explo' ? (en ? 'explore' : 'explo.') : r.why === 'eps' ? (en ? 'chance' : 'hasard') : 'LP ' + num(r.alp);
      const res = r.note === 'other' ? (en ? 'you caught it!' : "vous l'avez eue !") : r.note === 'absent' ? (en ? 'no flyer' : "pas d'affiche") : r.ok ? (en ? 'made it' : 'atteint') : (en ? 'missed' : 'échec');
      out.push('#' + String(i + 1).padStart(2, '0') + '  ' + nm(r.id).padEnd(22) + why.padEnd(9) + (r.c == null ? '  —   ' : 'c ' + num(r.c)) + '  ' + res);
    });
    const st = {}; for (const G of XP_G) st[G.id] = xpState(R.filter((r) => r.id === G.id));
    const cnt = (s) => Object.values(st).filter((v) => v === s).length;
    const fr = (n, one, many) => n + ' ' + (n > 1 ? many : one);
    out.push(en ? 'learnt map: ' + cnt('ok') + ' mastered · ' + cnt('prog') + ' in progress' : 'carte apprise : ' + fr(cnt('ok'), 'maîtrisé', 'maîtrisés') + ' · ' + cnt('prog') + ' en progrès',
      (en ? '            ' : '                ') + cnt('out') + (en ? ' out of reach · ' : " hors d'atteinte · ") + (en ? cnt('once') + ' tried once' : fr(cnt('once'), 'essayé une fois', 'essayés une fois')));
    let best = null, bv = 0; for (const G of XP_G) { const v = xpALPof(R, G.id); if (st[G.id] === 'prog' && v > bv) { bv = v; best = G; } }
    if (best) out.push(en ? 'most progress: "' + best.en + '": it will go back' : 'progrès max : « ' + best.fr + ' » : il y retournera');
    out.push(en ? 'it picks its goals where it makes progress.' : 'il choisit ses buts là où il progresse.');
    return out;
  }
  function xpALPof(R, id) { return xpALPc(R.filter((r) => r.id === id && r.c != null).map((r) => r.c)); }
  function xpState(rows) {                       // a goal at the end: made on its last attempt; still progressing (ALP >= 0.1);
    const c = rows.filter((r) => r.c != null).map((r) => r.c); if (!rows.length) return 'none';   // tried once (no progress
    if (c.length && c[c.length - 1] >= XP_OK) return 'ok';                                           // known yet); no progress
    if (c.length < 2) return 'once';
    return xpALPof(rows, rows[0].id) >= 0.1 ? 'prog' : 'out';
  }
  const XP_PY = ['# explore.py: an autotelic agent in a street', '# (IMGEP: goals drawn by absolute learning progress)', 'goals = street.goals()        # 7 things to try here',
    'C = {g: [] for g in goals}    # competence, try after try', 'while clock() < 60:', '    if untried(goals): g = nearest(untried(goals))',
    '    elif random() < 0.2 or no_ALP(goals): g = choice(goals)', '    else: g = draw(goals, weights=[ALP(C[g]) for g in goals])', '    C[g].append(attempt(g))   # 0..1: how close it came',
    'def ALP(c):                   # absolute learning progress', '    if len(c) == 1:               # tried once, not made:', '        return 0.1 if c[0] < 0.8 else 0   # a second look', '    k = min(2, len(c) // 2)', '    d = abs(mean(c[-k:]) - mean(c[-2*k:-k])) if k else 0', '    return d if d >= 0.05 else 0  # under it: noise'];
  function xpMapDraw(g, S, MH) {                 // its map in the trophies: what it learnt where (made: full; progressing: hollow; no progress: a cross)
    const R = XP.saved && XP.saved.rows; if (!R || !R.length) return;
    const P = (id) => { const G = xpGoal(id); return G ? [Math.round(G.at[0] * S), Math.round(G.at[1] * S)] : null; };
    for (const G of XP_G) {
      const rows = R.filter((r) => r.id === G.id), s = xpState(rows), q = P(G.id); if (!q || s === 'none') continue;
      g.fillStyle = '#0a0718'; g.fillRect(q[0] - 3, q[1] - 3, 7, 7); g.fillStyle = '#5ee0ff';
      if (s === 'ok') g.fillRect(q[0] - 2, q[1] - 2, 5, 5);
      else if (s === 'prog') { g.fillRect(q[0] - 2, q[1] - 2, 5, 1); g.fillRect(q[0] - 2, q[1] + 2, 5, 1); g.fillRect(q[0] - 2, q[1] - 1, 1, 3); g.fillRect(q[0] + 2, q[1] - 1, 1, 3); }
      else if (s === 'once') g.fillRect(q[0], q[1], 1, 1);
      else for (let i = -2; i <= 2; i++) { g.fillRect(q[0] + i, q[1] + i, 1, 1); g.fillRect(q[0] + i, q[1] - i, 1, 1); }
    }
    if (PK.F) {                                  // the legend: its map and yours
      g.fillStyle = 'rgba(10,7,24,.75)'; g.fillRect(2, MH - 13, 112, 11);
      g.fillStyle = '#ff8ad1'; g.fillRect(5, MH - 10, 5, 5); pkText(g, txl('vous', 'you'), 13, MH - 10, '#f1ebe4');
      g.fillStyle = '#5ee0ff'; g.fillRect(43, MH - 10, 5, 5); pkText(g, txl("l'agent", 'the agent'), 51, MH - 10, '#f1ebe4');
    }
  }
  // ======== street.js 6376
  // the terminal: a prompt that answers (help, whoami, ls, cat, nvidia-smi, python pinductor.py, sudo hire mathis...)
  const GPU = ['+-------------------------------------------------+', '| GPU  Name        Temp   Util   Memory           |',
    '|  0   A100 80GB   83°C   100%   79.9 / 80.0 GiB  |', '+-------------------------------------------------+'];
  const FILES = {
    'cv.txt': () => ['Mathis Fajeau', '  PhD                 Inria Bordeaux, Flowers team    2026 - 2029',
      '  research collab.    MPI-IS / ELLIS Tübingen         2026 -', '  M.Sc. CS            Georgia Tech                    2025',
      '  M.Eng. AI           IMT Atlantique                  2026', '  interns             Airbus (RAG), Thales (INT8/FP8)',
      '  NeurIPS 2026        Pinductor, poster, co-first author', 'full version: CV.pdf, on the desktop'],
    'explore.py': () => XP_PY,
    'explore.log': () => xpLog() || ['cat: explore.log: No such file or directory'],
    '.failures': () => {                       // the street's log: where its painter failed (secrets-10); the visitor's last find, today's
      const en = txl(0, 1), d = new Date(), today = String(d.getDate()).padStart(2, '0') + '/' + String(d.getMonth() + 1).padStart(2, '0');
      const last = found.length ? SECRETS[found[found.length - 1]][en] : null;
      const hang = (t) => ({ t, cls: 'pc-hang' });   // (a line wrapped on a phone goes on under its words, past the date)
      return [txl('# là où le peintre a échoué : le journal de la rue (16)', "# where the painter failed: the street's log (16)"),
        ...txl(['01/10  enseignes : de faux caractères → repeintes', '01/10  arcade : son nom et un cadre mauve → retirés', '02/10  balcon : portes « pour des Lilliputiens » → rejeté', '02/10  balcon : trois immeubles sur deux entrées → rejeté', '02/10  balcon : de la bouillie, réduite en moyenne → refait', '02/10  usure : « un peu trop abusé » → fondue autrement', '02/10  coupure : du noir, pas une rue éteinte → refaite', '02/10  Centre : la lueur d\'une enseigne disparue → effacée', '03/10  bus : « une espèce de photo dans son dos » → repeint', '03/10  kiosque : un toit en « brisure » → rejeté deux fois', '03/10  personnages : bougés par morceaux → riggés', '03/10  lune : elle devait grossir au finale → refusé', '03/10  éclairs : le cerisier cerné de blanc → lumière douce', '04/10  lune : plus sombre que le ciel devant elle → corrigée', '04/10  Mastodonte : l\'atout « mal reproduit » → refait', '04/10  pluie : 650 points qui sautent, de la neige → traits'],
          ['01/10  signs: fake characters → repainted', '01/10  arcade: its name and a mauve frame → removed', '02/10  balcony: doors "for Lilliputians" → rejected', '02/10  balcony: three buildings on two doors → rejected', '02/10  balcony: mush from an averaging downscale → redone', '02/10  wear: "a bit too much" → blended another way', '02/10  power cut: a black screen, not a dark street → redone', '02/10  Center: the glow of a sign that was gone → erased', '03/10  bus: "some kind of photo on its back" → repainted', '03/10  kiosk: a roof that "breaks" → rejected twice', '03/10  characters: moved piece by piece → rigged', '03/10  moon: it was to grow in the finale → refused', '03/10  lightning: the cherry tree outlined in white → soft', '04/10  moon: darker than the sky in front of it → fixed', '04/10  Juggernog: "badly reproduced" → redone', '04/10  rain: 650 jumping dots, read as snow → streaks']).map(hang),
        ...(last ? [hang(today + '  ' + txl('vous : ' + last + ' → réussi', 'you: ' + last + ' → done'))] : []), '',
        txl('cartographier là où les modèles génératifs échouent :', 'mapping where generative models fail:'), txl("c'est aussi ma thèse.", "that's my thesis too.")];
    },
    '.secrets': () => txl(['il y a ' + SECRET_N + ' secrets dans cette rue. trouvés : ' + found.length + '.',
        '  - quelque chose de rare, derrière une vitrine', '  - un vieux code, qui vaut 30 vies',
        '  - quatre héros vivent dans cette rue : saluez-les, chacun là où il est',
        '  - comptez les étoiles, puis touchez-les toutes', '  - une boîte à fusibles veut une année, en base 2 : dans l\'arcade, ou grise à un coin (le terminal connaît fusebox)',
        '  - une lumière qui ne scintille jamais, et clignote trois courts, trois longs',
        '  - de temps en temps, une affiche tombe devant l\'objectif : attrapez-la',
        '  - cet ordinateur fait tourner un jeu : une manche, un contre cinq, à clutcher',
        '  - un distributeur ne prend pas de pièces, seulement des points : les morts-vivants paient bien',
        '  - le grand cerisier frémit parfois, comme si quelque chose se cachait dans ses branches'],
      ['there are ' + SECRET_N + ' secrets in this street. found: ' + found.length + '.',
        '  - something rare, behind a shop window', '  - an old code, worth 30 lives',
        '  - four heroes live in this street: greet each of them, wherever they are',
        '  - count the stars, then touch every one', '  - a fuse box wants one year, in base 2: in the arcade, or grey on a corner (the terminal knows the fusebox)',
        '  - a light that never twinkles, and blinks three short, three long',
        '  - now and then a flyer falls past the lens: catch it',
        '  - this computer runs a game: one round, one against five, clutch it',
        '  - a soda machine takes no coins, only points: the undead pay well',
        '  - the big cherry tree rustles now and then, as if something hid in its branches']) };
  function openTerminal() {
    const box = document.createElement('div'); box.className = 'pc-term-box';
    const out = document.createElement('pre'); out.className = 'pc-mono pc-term';
    const line = document.createElement('label'); line.className = 'pc-term-line';
    line.innerHTML = '<span class="pc-prompt">mathis@pc:~$&nbsp;</span><input spellcheck="false" autocomplete="off" autocapitalize="off" aria-label="' + txl('commande', 'command') + '">';
    box.append(out, line);
    const w = openSub('Terminal', box, 'pc-sub-term'), input = line.querySelector('input'), body = w.querySelector('.pc-sub-body');
    const hist = []; let hi = 0, timer = null, busy = false;
    const print = (t, cls) => { const sp = document.createElement('span'); if (cls) sp.className = cls; sp.textContent = t + (cls === 'pc-hang' ? '' : '\n'); out.append(sp); body.scrollTop = body.scrollHeight; };
    const slowly = (lines, then) => { busy = true; let i = 0; const next = () => { if (i >= lines.length) { busy = false; if (then) then(); return; } print(lines[i++]); timer = setTimeout(next, reduced ? 0 : 260); }; next(); };
    const CMD = {
      help: () => ['commands:', '  whoami              who lives here', '  ls [-a]             list the files', '  cat <file>          print a file',
        '  nvidia-smi          GPU status', '  python pinductor.py world model induction', '  ping neurips        check on the paper',
        '  sudo hire mathis    you know you want to', '  history · clear · exit'],
      whoami: () => ['Mathis Fajeau', 'PhD student, Inria Bordeaux (Flowers team)', 'curious agents that map what generative models can do, and where they fail'],
      ls: (a) => [(a.includes('-a') || a.includes('-la') ? '.  ..  .failures  .secrets  ' : '') + 'cv.txt  ' + (xpLog() ? 'explore.log  ' : '') + 'explore.py  pinductor/  these/'],
      cat: (a) => !a[0] ? ['usage: cat <file>'] : FILES[a[0]] ? FILES[a[0]]() : /\/$/.test(a[0]) || a[0] === 'pinductor' || a[0] === 'these' ? ['cat: ' + a[0] + ': Is a directory'] : ['cat: ' + a[0] + ': No such file or directory'],
      cd: () => ['cd: nowhere to go, the street is right here'],
      night: (a) => !eleven ? ['night: command not found'] : a[0] === 'red' ? (nightRed(true, { fade: 3, persist: true }), ['the street goes red.'])
        : a[0] === 'off' ? (nightRed(false, { fade: 3, persist: true }), ['the street goes back to its evening.']) : ['usage: night red | night off'],   // (hidden, as fusebox)
      'nvidia-smi': () => GPU,
      fusebox: () => { setTimeout(() => { closePC(); openFuse(); }, 600); return ['connecting to the arcade fuse box...']; },   // hidden (not in help)
      hipcc: () => ['[ok] 1 kernel · 0 warnings · 2 coffees'],
      make: () => ["make: *** No rule to make target 'coffee'.  Stop."],
      ping: (a) => (a[0] || '').startsWith('neurips') ? ['PING neurips.cc: 64 bytes, time=2026 ms', 'Pinductor: accepted, poster ✓'] : ['ping: ' + (a[0] || '') + ': unknown host'],
      python: (a) => {
        if (a[0] === 'explore.py') return xpLaunch();   // (secrets-09: the agent out in the street)
        if (a[0] !== 'pinductor.py') return ["python: can't open file '" + (a[0] || '') + "'"];
        slowly(['iter 01   log L  -812.4   ▁', 'iter 04   log L  -301.7   ▃', 'iter 09   log L   -42.9   ▆', 'iter 12   log L    -3.1   █   converged ✓', 'world model: the key opens the door. reward at the goal.']);
        return [];
      },
      sudo: (a) => {
        const c = a.join(' ');
        if (c === 'hire mathis') { slowly(['[sudo] password for recruiter: ********', 'checking references... ok', 'access granted. opening contact.'], () => setTimeout(() => { closePC(); document.getElementById('contact').scrollIntoView({ behavior: reduced ? 'auto' : 'smooth' }); }, 600)); return []; }
        if (/^rm\s+-rf/.test(c)) return ['nice try.'];
        return ['sudo: ' + c + ': permission denied'];
      },
      history: () => hist.map((h, i) => String(i + 1).padStart(4) + '  ' + h),
      clear: () => { out.textContent = ''; return []; },
      exit: () => { closeSub(w); return []; } };
    function run(cmd) {
      const [name, ...args] = cmd.split(/\s+/); if (!name) return;
      const f = CMD[name]; (f ? f(args) : [name + ': command not found. try `help`']).forEach(l => l && typeof l === 'object' ? print(l.t, l.cls) : print(l));
    }
    input.addEventListener('keydown', (ev) => {
      if (ev.key !== 'Escape') ev.stopPropagation();          // the page's own key games stay out of the shell
      if (ev.key === 'Enter' && !busy) { const c = input.value.trim(); input.value = ''; print('mathis@pc:~$ ' + c, 'pc-echo'); if (c) { hist.push(c); hi = hist.length; } run(c); }
      else if (ev.key === 'ArrowUp') { ev.preventDefault(); if (hi > 0) input.value = hist[--hi]; }
      else if (ev.key === 'ArrowDown') { ev.preventDefault(); hi = Math.min(hist.length, hi + 1); input.value = hist[hi] || ''; }
    });
    box.addEventListener('click', () => input.focus());
    print('MATHIS-PC terminal. type `help`.');
    w._stop = () => clearTimeout(timer);
    setTimeout(() => input.focus(), 0);
  }
  // the secret app: ten squares, one per key of the code; a right key lights the next square, a wrong one resets;
  // all ten green: the PC shuts and the fireworks go up (an on-screen pad does it without a keyboard)
  const SECRET_KEYS = ['arrowup', 'arrowup', 'arrowdown', 'arrowdown', 'arrowleft', 'arrowright', 'arrowleft', 'arrowright', 'b', 'a'];
  function openSecret() {
    const box = document.createElement('div'); box.className = 'pc-secret';
    box.innerHTML = '<div class="pc-sq">' + SECRET_KEYS.map(() => '<i></i>').join('') + '</div>'
      + '<div class="pc-pad"><i class="dx"></i><i class="dy"></i><i class="fx"></i><i class="fy"></i><i class="ss"></i><i class="ss s2"></i>'
      + '<button class="dp up" data-k="arrowup" aria-label="' + txl('haut', 'up') + '"></button><button class="dp dn" data-k="arrowdown" aria-label="' + txl('bas', 'down') + '"></button>'
      + '<button class="dp lf" data-k="arrowleft" aria-label="' + txl('gauche', 'left') + '"></button><button class="dp rt" data-k="arrowright" aria-label="' + txl('droite', 'right') + '"></button>'
      + '<button class="ab b" data-k="b">B</button><button class="ab a" data-k="a">A</button></div><p class="pc-hint">' + txl('30 vies', '30 lives') + '</p>';
    const sq = [...box.querySelectorAll('.pc-sq i')]; let at = 0, done = false;
    const press = (k) => {
      if (done) return;
      if (k === SECRET_KEYS[at]) { sq[at++].className = 'ok'; }
      else { at = 0; sq.forEach(e => e.className = 'bad'); setTimeout(() => sq.forEach(e => { if (e.className === 'bad') e.className = ''; }), 260); if (k === SECRET_KEYS[0]) { sq[0].className = 'ok'; at = 1; } }
      if (at === SECRET_KEYS.length) { done = true; setTimeout(() => { closePC(); startFireworks(); }, 700); }
    };
    const onKey = (ev) => { const k = (ev.key || '').toLowerCase(); if (!SECRET_KEYS.includes(k)) return; ev.preventDefault(); ev.stopPropagation(); press(k); };
    box.querySelectorAll('.pc-pad button').forEach(b => b.addEventListener('click', () => press(b.dataset.k)));
    document.addEventListener('keydown', onKey, true);
    const w = openSub('???', box); w._stop = () => document.removeEventListener('keydown', onKey, true);
  }
  // ---- the Valorant app (the 'ace' secret): one round, one against five. Its art is pre-rendered (build_zzzvalo.py:
  // the bombsite; the owner's five agents, skinned to their joints, each at its spot's depth; the Vandal in a grid of
  // poses) and only loaded when the app opens. Whimsi, on Jett, aims (the mouse, or a tap: the gun swings to it, its
  // barrel on the crosshair) and shoots; an enemy left peeking too long shoots back; five kills: the ACE, the round
  // won, the secret. The sounds are made here, at the background's level, through the site's master ----
  const VALO = {"spots":{"jett":{"x":12,"yg":132,"dir":1,"cover":[[0,0,30,141],[14,109,48,138]],"anims":{"out":[0,0,57,45,6,6,-9,-44],"cout":[343,0,57,38,7,7,-9,-37],"die":[0,46,39,46,18,18,9,-43],"cdie":[0,93,40,39,18,18,9,-36]},"rx":{"out":[0,2,9,21,30,34],"cout":[0,1,6,15,26,32,34]},"mz":{"out":[48,-24],"cout":[47,-15]},"h":44},"phoenix":{"x":290,"yg":127,"dir":-1,"cover":[[269,86,300,133]],"anims":{"out":[721,93,50,39,6,6,-41,-39],"cout":[0,133,49,34,7,7,-40,-33],"die":[0,168,38,38,18,18,-41,-38],"cdie":[0,207,38,34,18,18,-41,-32]},"rx":{"out":[0,-1,-7,-17,-25,-28],"cout":[0,-1,-5,-13,-21,-26,-28]},"mz":{"out":[-41,-20],"cout":[-41,-11]},"h":38},"sage":{"x":212,"yg":112,"dir":-1,"cover":[[200,8,232,114],[196,101,224,123]],"anims":{"out":[685,207,33,24,6,6,-26,-23],"die":[0,242,21,24,18,18,-26,-22]},"rx":{"out":[0,-1,-5,-11,-17,-19]},"mz":{"out":[-26,-11]},"h":22},"sova":{"x":136,"yg":112,"dir":1,"cover":[[108,8,150,114]],"anims":{"out":[379,242,32,23,6,6,-7,-22],"die":[572,242,21,24,18,18,4,-22]},"rx":{"out":[0,1,5,11,17,19]},"mz":{"out":[26,-18]},"h":22},"reyna":{"x":222,"yg":112,"dir":1,"cover":[[200,8,232,114]],"anims":{"out":[0,267,32,23,6,6,-6,-22],"die":[193,267,20,24,18,18,12,-22]},"rx":{"out":[0,1,5,11,17,19]},"mz":{"out":[13,-13]},"h":22}},"gun":{"yaws":[-40,-30,-20,-10,0,10,20,30],"pitches":[-14,-4,6,16,26],"poses":[[0,0,210,55,155,141,157.21,158.6,-0.9995,0.0329],[211,0,209,72,153,124,154.94,135.16,-0.9918,-0.1275],[421,0,208,92,153,104,155.19,112.29,-0.9614,-0.2751],[630,0,204,112,156,84,157.98,89.78,-0.912,-0.4101],[0,113,197,133,161,63,163.43,67.42,-0.8459,-0.5334],[198,113,189,55,173,141,174.81,154.96,-1.0,0.0085],[388,113,188,73,171,123,172.92,132.73,-0.9865,-0.1636],[577,113,188,93,171,103,173.13,111.09,-0.948,-0.3184],[766,113,186,112,173,84,175.44,89.79,-0.89,-0.456],[0,247,187,131,169,65,179.99,68.57,-0.8163,-0.5776],[188,247,167,55,191,141,192.82,152.51,-0.9999,-0.0128],[356,247,166,74,189,122,191.27,131.1,-0.9789,-0.2042],[523,247,166,93,190,103,191.44,110.29,-0.9286,-0.3711],[690,247,173,112,182,84,193.35,89.8,-0.8583,-0.5131],[0,379,182,130,171,66,197.1,69.35,-0.7743,-0.6328],[183,379,141,56,210,140,211.43,151.1,-0.9995,-0.0312],[325,379,143,75,206,121,210.18,130.16,-0.9672,-0.254],[469,379,154,94,196,102,210.32,109.83,-0.8986,-0.4388],[624,379,164,112,185,84,211.86,89.8,-0.8106,-0.5857],[789,379,173,130,174,66,214.9,69.8,-0.7136,-0.7006],[0,510,120,56,222,140,230.85,150.64,-0.9989,-0.0465],[121,510,130,75,211,121,229.88,129.85,-0.9467,-0.322],[252,510,142,94,200,102,229.99,109.67,-0.8474,-0.5309],[395,510,152,112,189,84,231.18,89.8,-0.7346,-0.6786],[548,510,162,130,178,66,233.54,69.94,-0.6239,-0.7815],[711,510,103,56,228,140,251.35,151.1,-0.9984,-0.0565],[815,510,116,75,216,121,250.65,130.16,-0.9031,-0.4295],[0,641,127,94,205,102,250.73,109.83,-0.7491,-0.6625],[128,641,137,112,195,84,251.58,89.8,-0.6072,-0.7946],[266,641,147,130,184,66,253.26,69.8,-0.4902,-0.8716],[414,641,90,55,234,141,273.25,152.51,-0.9987,-0.0503],[505,641,99,74,222,122,272.86,131.1,-0.7722,-0.6354],[605,641,111,93,211,103,272.9,110.29,-0.5356,-0.8444],[717,641,120,112,201,84,273.38,89.8,-0.3903,-0.9207],[838,641,130,131,191,65,274.33,69.35,-0.2962,-0.9551],[0,773,78,55,240,141,296.98,154.96,-0.9579,0.2872],[79,773,89,73,228,123,296.93,132.73,-0.1689,-0.9856],[169,773,98,93,218,103,296.94,111.09,-0.0843,-0.9964],[268,773,107,112,209,84,297.0,89.79,-0.0554,-0.9985],[376,773,116,131,200,65,297.13,68.57,-0.0401,-0.9992]],"box":[-60,30,-10,25]},"faces":{"jett":[[0,0],[12,0]],"phoenix":[[24,0],[36,0]],"sage":[[48,0],[60,0]],"sova":[[72,0],[84,0]],"reyna":[[96,0],[108,0]]},"v":1,"lock":[120,0,59,116]};
  function openValo() {
    const cv = document.createElement('canvas'); cv.width = 320; cv.height = 180; cv.className = 'valo-cv';
    cv.setAttribute('role', 'img'); cv.setAttribute('aria-label', document.documentElement.lang === 'en' ? 'VALORANT: one round, one against five (aim, click)' : 'VALORANT : un round, un contre cinq (viser, cliquer)');
    const w = openSub('VALORANT', cv, 'pc-sub-valo');
    const G = valoGame(cv, () => closeSub(w)); w._stop = G.stop; w._valo = G;
  }
  function valoGame(cv, quit) {
    const g = cv.getContext('2d'); g.imageSmoothingEnabled = false;
    const EN_ = document.documentElement.lang === 'en';
    const T_ = EN_ ? { buy: 'BUY PHASE', vs: '1 VS 5', lock: 'LOCK IN', locked: 'LOCKED IN', role: 'DUELIST', win: 'VICTORY', lose: 'DEFEAT', again: 'PLAY AGAIN', sub: 'ONE AGAINST FIVE', err: 'LOADING ERROR' }
      : { buy: "PHASE D'ACHAT", vs: '1 CONTRE 5', lock: 'VERROUILLER', locked: 'VERROUILLÉ', role: 'DUELLISTE', win: 'VICTOIRE', lose: 'DÉFAITE', again: 'REJOUER', sub: 'UN CONTRE CINQ', err: 'ERREUR DE CHARGEMENT' };
    const PLAYER = 'Whimsi', ORDER = ['jett', 'phoenix', 'sage', 'sova', 'reyna'];
    // ---- the art, loaded now
    const IMG = {}; let loaded = 0, failed = false, AGA = null;
    const ART = { bg: A_ + 'valo_bg.webp?v=1', agents: A_ + 'valo_agents.webp?v=1', gun: A_ + 'valo_gun.webp?v=1', ui: A_ + 'valo_ui.webp?v=1' };
    for (const n of Object.keys(ART)) {
      const im = new Image();
      im.onload = () => { loaded++; if (n === 'agents') alphaOf(im); };
      im.onerror = () => { failed = true; };
      im.src = ART[n]; IMG[n] = im;
    }
    function alphaOf(im) {                     // the agents' alpha, for the hits
      const c = document.createElement('canvas'); c.width = im.width; c.height = im.height;
      const x = c.getContext('2d'); x.drawImage(im, 0, 0); const d = x.getImageData(0, 0, im.width, im.height).data;
      AGA = { w: im.width, a: new Uint8Array(im.width * im.height) };
      for (let i = 0; i < AGA.a.length; i++) AGA.a[i] = d[i * 4 + 3];
    }
    // ---- pixels and the HUD's two fonts (3x5, its lowercase for the names; 5x7 for the numbers)
    const WHITE = [245, 242, 235], TEAL = [84, 230, 209], TEAL2 = [107, 242, 219], RED = [255, 84, 94], RED2 = [255, 107, 115],
      DARK = [15, 13, 28], GOLD = [255, 209, 97], GREY = [148, 143, 158], SHIELDC = [140, 209, 255], HPC = [219, 255, 230], VRED = [255, 70, 85];
    const fs = (c, a) => { g.fillStyle = 'rgba(' + c[0] + ',' + c[1] + ',' + c[2] + ',' + (a === undefined ? 1 : a) + ')'; };
    const rect = (x, y, w, h, c, a) => { fs(c, a); g.fillRect(Math.round(x), Math.round(y), w, h); };
    const put = (x, y, c, a) => { fs(c, a); g.fillRect(Math.round(x), Math.round(y), 1, 1); };
    const F3 = { A: '010101111101101', B: '110101110101110', C: '011100100100011', D: '110101101101110', E: '111100110100111', F: '111100110100100',
      G: '011100101101011', H: '101101111101101', I: '111010010010111', J: '001001001101010', K: '101101110101101', L: '100100100100111',
      M: '101111111101101', N: '110101101101101', O: '010101101101010', P: '110101110100100', Q: '010101101110011', R: '110101110101101',
      S: '011100010001110', T: '111010010010010', U: '101101101101111', V: '101101101101010', W: '101101111111101', X: '101101010101101',
      Y: '101101010010010', Z: '111001010100111', 0: '111101101101111', 1: '010110010010111', 2: '110001010100111', 3: '110001010001110',
      4: '101101111001001', 5: '111100110001110', 6: '011100111101111', 7: '111001010010010', 8: '111101111101111', 9: '111101111001110',
      ':': '000010000010000', '/': '001001010100100', '.': '000000000000010', '-': '000000111000000', '—': '000000111000000', '!': '010010010000010',
      '+': '000010111010000', ' ': '000000000000000', "'": '010010000000000', 'É': '111100110100111', 'È': '111100110100111', '·': '000000010000000' };
    const F3L = { a: ['...', '##.', '..#', '###', '###'], b: ['#..', '##.', '#.#', '#.#', '##.'], c: ['...', '.##', '#..', '#..', '.##'],
      d: ['..#', '.##', '#.#', '#.#', '.##'], e: ['...', '.#.', '###', '#..', '.##'], f: ['.##', '#..', '###', '#..', '#..'],
      g: ['...', '.##', '#.#', '.##', '..#', '##.'], h: ['#..', '#..', '##.', '#.#', '#.#'], i: ['#', '.', '#', '#', '#'], j: ['.#', '..', '.#', '.#', '.#', '#.'],
      k: ['#..', '#.#', '##.', '##.', '#.#'], l: ['#.', '#.', '#.', '#.', '.#'], m: ['.....', '####.', '#.#.#', '#.#.#', '#.#.#'],
      n: ['...', '##.', '#.#', '#.#', '#.#'], o: ['...', '.#.', '#.#', '#.#', '.#.'], p: ['...', '##.', '#.#', '#.#', '##.', '#..'],
      q: ['...', '.##', '#.#', '#.#', '.##', '..#'], r: ['...', '#.#', '##.', '#..', '#..'], s: ['...', '.##', '#..', '..#', '##.'],
      t: ['.#.', '###', '.#.', '.#.', '..#'], u: ['...', '#.#', '#.#', '#.#', '.##'], v: ['...', '#.#', '#.#', '#.#', '.#.'],
      w: ['.....', '#...#', '#.#.#', '#.#.#', '.#.#.'], x: ['...', '#.#', '.#.', '.#.', '#.#'], y: ['...', '#.#', '#.#', '.##', '..#', '##.'],
      z: ['...', '###', '..#', '.#.', '###'], W: ['#...#', '#...#', '#.#.#', '#.#.#', '.#.#.'], M: ['#...#', '##.##', '#.#.#', '#...#', '#...#'] };
    const F5 = { 0: ['01110', '10001', '10011', '10101', '11001', '10001', '01110'], 1: ['00100', '01100', '00100', '00100', '00100', '00100', '01110'],
      2: ['01110', '10001', '00001', '00010', '00100', '01000', '11111'], 3: ['11111', '00010', '00100', '00010', '00001', '10001', '01110'],
      4: ['00010', '00110', '01010', '10010', '11111', '00010', '00010'], 5: ['11111', '10000', '11110', '00001', '00001', '10001', '01110'],
      6: ['00110', '01000', '10000', '11110', '10001', '10001', '01110'], 7: ['11111', '00001', '00010', '00100', '01000', '01000', '01000'],
      8: ['01110', '10001', '10001', '01110', '10001', '10001', '01110'], 9: ['01110', '10001', '10001', '01111', '00001', '00010', '01100'],
      ':': ['00000', '00100', '00100', '00000', '00100', '00100', '00000'] };
    function text3(s, x, y, c, k, a) {
      k = k || 1; fs(c, a); let cx = Math.round(x); y = Math.round(y);
      for (const ch of s.toUpperCase()) {
        const gl = F3[ch] || F3[' '];
        for (let i = 0; i < 15; i++) if (gl[i] === '1') g.fillRect(cx + (i % 3) * k, y + ((i / 3) | 0) * k, k, k);
        if (ch === 'É') g.fillRect(cx + 2 * k, y - 2 * k, k, k); else if (ch === 'È') g.fillRect(cx, y - 2 * k, k, k);
        cx += 4 * k;
      }
      return cx - Math.round(x) - k;
    }
    const width3 = (s, k) => s.length * 4 * (k || 1) - (k || 1);
    function text3m(s, x, y, c, a) {            // mixed case (the names)
      fs(c, a); let cx = Math.round(x); y = Math.round(y);
      for (const ch of s) {
        const gl = F3L[ch];
        if (gl) { gl.forEach((row, j) => { for (let i = 0; i < row.length; i++) if (row[i] === '#') g.fillRect(cx + i, y + j, 1, 1); }); cx += gl[0].length + 1; }
        else { text3(ch, cx, y, c, 1, a); fs(c, a); cx += 4; }
      }
      return cx - Math.round(x) - 1;
    }
    const width3m = (s) => [...s].reduce((w, ch) => w + (F3L[ch] ? F3L[ch][0].length + 1 : 4), 0) - 1;
    function text5(s, x, y, c, a) {
      fs(c, a); let cx = Math.round(x);
      for (const ch of s) { const gl = F5[ch]; if (!gl) { cx += 4; continue; } gl.forEach((row, j) => { for (let i = 0; i < 5; i++) if (row[i] === '1') g.fillRect(cx + i, y + j, 1, 1); }); cx += 6; }
      return cx - Math.round(x) - 1;
    }
    const width5 = (s) => [...s].reduce((w, ch) => w + (F5[ch] ? 6 : 4), 0) - 1;
    function icon(rows, x, y, c, a) {
      a = a === undefined ? 1 : a;
      rows.forEach((r, j) => { for (let i = 0; i < r.length; i++) { if (r[i] === '#') put(x + i, y + j, c, a); else if (r[i] === '+') put(x + i, y + j, c, 0.5 * a); } });
    }
    const VANDAL = ['.....######.......', '##########+######.', '.###########...##.', '..##..###.........', '......##..........'];
    const VANDAL_S = ['.#####........', '###########++#', '.##..##.......', '......#.......'];
    const HEADSHOT = ['.###.', '#+#+#', '#####', '.#.#.', '.###.'];
    const SHIELD_I = ['#####', '#+++#', '#+++#', '.#+#.', '..#..'];
    const CLOUD = ['..........', '...###....', '.#######..', '#########.', '.#######..', '..........', '.+.+.+....'];
    const UPDRAFT = ['....#.....', '...###....', '..#####...', '....#.....', '.+..#..+..', '..+.#.+...', '...+#+....'];
    const DASH = ['..........', '#...#.....', '.#...#....', '..#...#...', '.#...#....', '#...#.....', '..........'];
    const BLADES = ['..#..#..#.', '..#..#..#.', '.##..#..##', '..#.###.#.', '...#####..', '....###...', '.....#....'];
    function panel(x, y, w, h, a, tint) {
      rect(x, y, w, h, tint ? DARK.map((v, i) => v * 0.7 + tint[i] * 0.3) : DARK, a);
      rect(x, y, w, 1, [217, 209, 230], 0.22); rect(x, y + h - 1, w, 1, [0, 0, 5], 0.35);
      rect(x, y, 1, h, [217, 209, 230], 0.08); rect(x + w - 1, y, 1, h, [0, 0, 0], 0.2);
    }
    function face(name, look, x, y, dead, enemy, a) {
      a = a === undefined ? 1 : a; const [fx, fy] = VALO.faces[name][look === 'left' ? 1 : 0];
      rect(x - 1, y - 1, 13, 13, DARK, 0.85 * a);
      rect(x, y, 11, 11, enemy ? [115, 31, 46] : [26, 82, 82], (dead ? 0.45 : 1) * a);
      g.globalAlpha = a; g.drawImage(IMG.ui, fx, fy, 11, 11, x, y, 11, 11); g.globalAlpha = 1;
      if (dead) { rect(x, y, 11, 11, [20, 18, 30], 0.62 * a); if (enemy) for (let i = 0; i < 11; i++) put(x + i, y + 10 - i, RED, 0.9 * a); }
    }
    // ---- the round's state
    const FR = reduced ? 9 : 15, HOLD = reduced ? 1.6 : 1, TOL_MOUSE = 2, TOL_TOUCH = 5;
    let st = 'boot', stT = 0, now = 0, raf = 0, last = 0, stopped = false;
    let EN = [], cur = null, nextT = 0, kills = 0, hp = 100, shield = 50, ammo = 25, reserve = 75, reloadT = 0;
    let aceAt = 0, roundT = 100, lastShot = -9, hitT = -9, hurtT = -9, badge = null, feed = [], marks = [], lastPeeker = null, lockT = -1;
    const C = { x: 160, y: 95 }, A = { x: 160, y: 95, vx: 0, vy: 0 };   // the crosshair, the gun's aim (it follows on a spring)
    let tol = TOL_MOUSE, gCur = -1, tracer = null;
    function newRound() {
      EN = ORDER.map((name) => ({ name, st: 'wait', t: 0, k: 0, anim: 'out', base: 'out', dx: 0, vis: false, alive: true, jig: false, fired: false }));
      cur = null; nextT = 1.1 + Math.random() * 0.6; kills = 0; hp = 100; shield = 50; ammo = 25; reserve = 75; reloadT = 0;
      roundT = 100; badge = null; feed = []; marks = []; lastPeeker = null; hurtT = -9; aceAt = 0;
    }
    function setState(s) { st = s; stT = 0; if (s === 'buy') newRound(); }
    const rnd = (a, b) => a + Math.random() * (b - a);
    function startPeek(e) {
      const sp = VALO.spots[e.name]; e.jig = Math.random() < 0.22 && e.jigs !== 2; e.jigs = e.jig ? (e.jigs || 0) + 1 : 0;
      e.base = sp.anims.cout && Math.random() < 0.5 ? 'cout' : 'out'; e.anim = e.base;
      e.st = 'out'; e.t = 0; e.k = 0; e.vis = true; e.dx = 0; e.fired = false; e.holdT = rnd(0.8, 1.5) * HOLD;
      lastPeeker = e;
    }
    function stepEnemies(dt) {
      for (const e of EN) if (e.st === 'die') { e.t += dt; e.k = Math.min(VALO.spots[e.name].anims[e.anim][4] - 1, Math.floor(e.t * 15 * (reduced ? 0.8 : 1))); }
      if (st !== 'live') return;
      if (!cur) {
        nextT -= dt;
        if (nextT <= 0) {
          const alive = EN.filter((e) => e.alive), pool = alive.length > 1 ? alive.filter((e) => e !== lastPeeker) : alive;
          if (pool.length) { cur = pool[(Math.random() * pool.length) | 0]; startPeek(cur); }
        }
      }
      for (const e of EN) {
        if (e.st === 'die' || !e.vis) continue;
        e.t += dt; const sp = VALO.spots[e.name];
        const n = sp.anims[e.base][4], top = e.jig ? Math.min(3, n - 1) : n - 1;
        if (e.st === 'out') { e.k = Math.min(top, Math.floor(e.t * FR)); if (e.t * FR >= top + 1) { e.st = 'hold'; e.t = 0; } }
        else if (e.st === 'hold') {
          if (e.jig ? e.t > 0.18 : e.t > e.holdT) { if (!e.jig) enemyFires(e); e.st = 'back'; e.t = 0; }
        } else if (e.st === 'back') {
          e.k = top - Math.floor(e.t * FR);
          if (e.k < 0) { e.k = 0; e.vis = false; e.st = 'wait'; if (cur === e) { cur = null; nextT = e.jig ? rnd(0.15, 0.4) : rnd(0.6, 1.3) * HOLD; if (e.jig) lastPeeker = null; } }
        }
      }
    }
    function enemyFires(e) {
      e.fired = now; hurtT = now;
      let dmg = 50; const s = Math.min(shield, dmg); shield -= s; dmg -= s; hp = Math.max(0, hp - dmg);
      if (hp <= 0) { feed.push({ t: now, k: e.name.toUpperCase(), v: PLAYER, mine: false }); setState('lose'); }
    }
    function kill(e, x, y) {
      const sp = VALO.spots[e.name], rx = sp.rx[e.base];
      e.dx = rx[Math.max(0, e.k)] - rx[rx.length - 1]; e.alive = false; e.st = 'die'; e.t = 0; e.k = 0;
      e.anim = e.base === 'cout' ? 'cdie' : 'die'; kills++; hitT = now; marks.push({ x, y, t: now });
      feed.push({ t: now, k: PLAYER, v: e.name.toUpperCase(), mine: true }); badge = { n: kills, t: now };
      if (cur === e) { cur = null; nextT = rnd(0.7, 1.4) * HOLD; }
      if (kills >= 5) aceAt = now + 0.45;
    }
    function frameOf(e) {
      const sp = VALO.spots[e.name], [ax, ay, cw, ch, n, cols, u0x, u0y] = sp.anims[e.anim], k = Math.max(0, Math.min(n - 1, e.k));
      return { sx: ax + (k % cols) * cw, sy: ay + Math.floor(k / cols) * ch, w: cw, h: ch, X: sp.x + u0x + e.dx, Y: sp.yg + u0y };
    }
    const covered = (x, y, sp) => sp.cover.some(([x0, y0, x1, y1]) => x >= x0 && x < x1 && y >= y0 && y < y1);
    function hits(e, x, y, r) {
      if (!AGA) return false; const f = frameOf(e), sp = VALO.spots[e.name];
      for (let dy = -r; dy <= r; dy++) for (let dx = -r; dx <= r; dx++) {
        if (dx * dx + dy * dy > r * r) continue;
        const px = Math.round(x + dx), py = Math.round(y + dy), u = px - f.X, v = py - f.Y;
        if (u < 0 || v < 0 || u >= f.w || v >= f.h || covered(px, py, sp)) continue;
        if (AGA.a[(f.sy + v) * AGA.w + f.sx + u] > 0) return true;
      }
      return false;
    }
    function headOf(e) {                       // the visible enemy's head (the top of its figure), for the demo's aim
      if (!AGA || !e) return null; const f = frameOf(e), sp = VALO.spots[e.name];
      for (let v = 0; v < f.h; v++) {
        let sx = 0, n = 0;
        for (let u = 0; u < f.w; u++) if (AGA.a[(f.sy + v) * AGA.w + f.sx + u] > 0 && !covered(f.X + u, f.Y + v, sp)) { sx += u; n++; }
        if (n) return { x: f.X + sx / n, y: f.Y + v + 2 };
      }
      return null;
    }
    function fire() {
      if (st === 'lose' && stT > 0.8) { setState('buy'); return; }
      if ((st !== 'live' && st !== 'buy') || now - lastShot < 0.13 || reloadT > 0) return;
      lastShot = now; ammo--; tracer = { x: C.x, y: C.y };
      const e = cur && cur.vis && cur.alive ? cur : null;
      if (e && hits(e, C.x, C.y, tol)) kill(e, C.x, C.y);
      if (ammo <= 0 && reserve > 0) reloadT = 1.4;
    }
    // ---- the gun: the pose of the grid whose barrel, moved within its box, passes through the aim; then exactly
    const GP = VALO.gun, NP = GP.pitches.length, [BX0, BX1, BY0, BY1] = GP.box;
    const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
    function gunPose(ax, ay) {
      const o0x = clamp(0.3 * (ax - 160), BX0, BX1), o0y = clamp(0.2 * (ay - 100), BY0, BY1);
      let best = -1, bs = 1e9, box = o0x, boy = o0y;
      for (let i = 0; i < GP.poses.length; i++) {
        const p = GP.poses[i], ux = p[8], uy = p[9], nx = -uy, ny = ux;
        const d = (ax - (p[6] + o0x)) * nx + (ay - (p[7] + o0y)) * ny;
        const ox = clamp(o0x + nx * d, BX0, BX1), oy = clamp(o0y + ny * d, BY0, BY1);
        const vx = ax - (p[6] + ox), vy = ay - (p[7] + oy), L = Math.hypot(vx, vy);
        if (L < 1e-6 || (vx * ux + vy * uy) / L < 0.3) continue;
        let sc = 4 * Math.abs(vx * uy - vy * ux) + 0.3 * Math.hypot(ox - o0x, oy - o0y) + 0.12 * Math.abs(GP.yaws[(i / NP) | 0] + 20) + 0.1 * Math.abs(GP.pitches[i % NP] - 6);
        if (i === gCur) sc -= 2;
        if (sc < bs) { bs = sc; best = i; box = ox; boy = oy; }
      }
      if (best < 0) best = GP.yaws.indexOf(-20) * NP + GP.pitches.indexOf(6);
      gCur = best; return [best, box, boy];
    }
    function stepAim(dt) {
      const k = reduced ? 900 : 260, c = reduced ? 60 : 2 * Math.sqrt(260) * 0.72, n = Math.max(1, Math.ceil(dt / (1 / 240))), h = dt / n;
      for (let i = 0; i < n; i++) {
        A.vx += (k * (C.x - A.x) - c * A.vx) * h; A.vy += (k * (C.y - A.y) - c * A.vy) * h; A.x += A.vx * h; A.y += A.vy * h;
      }
    }
    const kickAt = (ds) => ds < 0 ? 0 : ds < 0.04 ? ds / 0.04 : Math.exp(-(ds - 0.04) * 10) * Math.cos((ds - 0.04) * 13);
    function drawGun() {
      const sway = reduced ? 0 : 1, ax = A.x + sway * Math.sin(now * 1.3) * 0.9, ay = A.y + sway * Math.sin(now * 2.1 + 1) * 0.7;
      const [i, ox, oy] = gunPose(ax, ay), ds = now - lastShot, kk = kickAt(ds);
      const pi = ds >= 0 && ds < 0.08 && (i % NP) < NP - 1 ? i + 1 : i, p = GP.poses[pi], q = GP.poses[i];
      const kx = 3 * kk, ky = 2 * kk;
      g.drawImage(IMG.gun, p[0], p[1], p[2], p[3], Math.round(p[4] + ox + kx), Math.round(p[5] + oy + ky), p[2], p[3]);
      const mx = q[6] + ox, my = q[7] + oy, ux = q[8], uy = q[9];
      if (ds >= 0 && ds < 0.05 && tracer) {     // the tracer, from the barrel's tip toward the crosshair
        const L = Math.hypot(tracer.x - mx, tracer.y - my);
        for (let t = L * 0.12; t < L * 0.9; t += 1) put(mx + (tracer.x - mx) * t / L, my + (tracer.y - my) * t / L, [255, 236, 190], 0.85 * (1 - t / L));
      }
      if (ds >= 0 && ds < 0.12) flash(Math.floor(ds / 0.04), mx, my, ux, uy);
      if (ds >= 0.03 && ds < 1.1) smoke(ds, mx, my, ux, uy);
    }
    function flash(f, mx, my, ux, uy) {         // three frames: the star along the barrel and the brake's side jets, a bloom, a glow
      const nx = -uy, ny = ux, CORE = [255, 252, 235], HOT = [255, 224, 140], WARM = [255, 158, 71];
      const P = (a, b, c, al) => put(mx + ux * a + nx * b, my + uy * a + ny * b, c, al);
      if (f === 0) {
        for (let t = 0; t < 11; t += 0.5) { const w = 2.2 * (1 - t / 11) + 0.4; for (let s = -w; s <= w + 0.01; s += 0.5) P(t + 1, s, t < 3 && Math.abs(s) < 1 ? CORE : t < 6 ? HOT : WARM, t < 7 ? 0.95 : 0.75); }
        for (const sg of [-1, 1]) for (let t = 0; t < 5.5; t += 0.5) P(0.12 * t + 0.6, sg * (t + 2), t < 2.5 ? HOT : WARM, 0.9);
        for (let y = -2; y <= 2; y++) for (let x = -2; x <= 2; x++) if (Math.abs(x) + Math.abs(y) <= 2) put(mx + x, my + y, CORE, 1);
        for (const [a, r] of [[0.5, 9], [-0.6, 8], [2.3, 6], [-2.2, 7], [0.2, 13]]) P(Math.cos(a) * r, Math.sin(a) * r, HOT, 0.9);
      } else if (f === 1) {
        for (let t = 0; t < 6; t += 0.5) { const w = 1.6 * (1 - t / 6) + 0.4; for (let s = -w; s <= w + 0.01; s += 0.5) P(t + 1, s, t < 2 ? HOT : WARM, 0.8); }
        for (let y = -1; y <= 1; y++) for (let x = -1; x <= 1; x++) put(mx + x, my + y, HOT, 0.9);
        for (const sg of [-1, 1]) for (const t of [2, 3]) P(0, sg * t, WARM, 0.7);
      } else { for (let y = -1; y <= 1; y++) for (let x = -1; x <= 1; x++) put(mx + x, my + y, [242, 97, 51], 0.4); put(mx, my, WARM, 0.6); }
    }
    function smoke(ds, mx, my, ux, uy) {        // puffs off the muzzle, rising and drifting, thinning
      for (let k = 0; k < 4; k++) {
        const u = (ds - 0.03 - k * 0.05) / 0.95; if (u < 0 || u >= 1) continue;
        const sx = mx + ux * (3 + k) - 4 * u - k, sy = my + uy * (3 + k) - 11 * u - k, r = 1.4 + 3.2 * u;
        for (let j = -5; j <= 5; j++) for (let i = -5; i <= 5; i++) { const q = Math.hypot(i, j) / r; if (q < 1) put(sx + i, sy + j, [199, 189, 194], 0.26 * (1 - u) * (1 - q * q)); }
      }
    }
    // ---- drawing
    function drawScene() {
      g.drawImage(IMG.bg, 0, 0);
      for (const e of EN) {
        if (!e.vis && e.st !== 'die') continue;
        const f = frameOf(e), sp = VALO.spots[e.name], w = Math.max(3, Math.round(sp.h * 0.22));
        const cx = sp.x + (e.st === 'die' ? sp.rx[e.base][sp.rx[e.base].length - 1] + e.dx : sp.rx[e.base][Math.max(0, e.k)]);
        for (let j = -1; j <= 1; j++) for (let i = -w; i <= w; i++) { const d = (i / w) ** 2 + (j / 1.6) ** 2; if (d < 1) put(cx + i, sp.yg + j, [0, 0, 0], 0.35 * (1 - d)); }
        g.drawImage(IMG.agents, f.sx, f.sy, f.w, f.h, f.X, f.Y, f.w, f.h);
        if (e.fired !== false && now - e.fired < 0.09 && e.st !== 'die') {        // its shot: the flash at its rifle's tip
          const [mx, my] = sp.mz[e.base], X = sp.x + mx, Y = sp.yg + my;
          for (let y = -2; y <= 2; y++) for (let x = -2; x <= 2; x++) if (Math.abs(x) + Math.abs(y) <= 2) put(X + x, Y + y, Math.abs(x) + Math.abs(y) < 2 ? [255, 250, 225] : [255, 190, 100], 0.95);
          const fd = sp.x < 160 ? 1 : -1; for (let t = 3; t < 7; t++) put(X + fd * t, Y, [255, 200, 120], 0.8);
        }
      }
      for (const e of EN) if (e.vis || e.st === 'die') for (const [x0, y0, x1, y1] of VALO.spots[e.name].cover) g.drawImage(IMG.bg, x0, y0, x1 - x0, y1 - y0, x0, y0, x1 - x0, y1 - y0);
      for (const m of marks) {                  // the headshot's spray
        const k = 1 - (now - m.t) / 0.25; if (k <= 0) continue;
        for (let i = 0; i < 9; i++) { const a = i * 2.4 + 0.7, r = ((i * 37) % 10) / 10 * (3.5 * (1 - k) + 1); put(m.x + Math.cos(a) * r, m.y + Math.sin(a) * r, i % 2 ? [255, 242, 217] : [217, 38, 51], k); }
      }
    }
    function topBar() {
      const cx = 160, tm = Math.max(0, Math.ceil(st === 'buy' ? 3 - stT : roundT)), ts = Math.floor(tm / 60) + ':' + String(tm % 60).padStart(2, '0');
      panel(cx - 15, 2, 30, 13, 0.6); text5(ts, cx - (width5(ts) >> 1), 5, st === 'buy' ? GOLD : WHITE);
      panel(cx - 27, 2, 11, 13, 0.6, TEAL); text5('0', cx - 24, 5, TEAL2);
      panel(cx + 16, 2, 11, 13, 0.6, RED); text5('0', cx + 19, 5, RED2);
      const allies = ['jett', 'sova', 'sage', 'phoenix', 'reyna'];
      for (let k = 0; k < 5; k++) {
        face(allies[k], 'right', cx - 30 - (5 - k) * 13, 3, k > 0, false);
        const e = EN[k] || { alive: true }; face(ORDER[k], 'left', cx + 31 + k * 13, 3, !e.alive, true);
      }
    }
    function minimap() {
      const x = 3, y = 3, s = 44 / 48; panel(x, y, 44, 44, 0.5);
      const L = (a, b, c, d) => { for (let t = 0; t <= 40; t++) put(x + (a + (c - a) * t / 40) * s, y + (b + (d - b) * t / 40) * s, [140, 133, 153], 0.9); };
      L(4, 6, 44, 6); L(4, 6, 4, 44); L(44, 6, 44, 44); L(16, 14, 32, 14);
      rect(x + 9 * s, y + 30 * s, 4, 3, [140, 133, 153], 0.9); rect(x + 25 * s, y + 20 * s, 3, 3, [140, 133, 153], 0.9); rect(x + 34 * s, y + 24 * s, 3, 4, [140, 133, 153], 0.9);
      text3('A', x + 22 * s, y + 9 * s, GOLD, 1, 0.9);
      const px = Math.round(x + 24 * s), py = Math.round(y + 42 * s);
      for (const [a, b] of [[0, 0], [-1, 1], [1, 1], [-1, 2], [0, 2], [1, 2]]) put(px + a, py + b, TEAL);
      const MM = { jett: [9, 26], phoenix: [38, 24], sage: [28, 16], sova: [18, 16], reyna: [32, 16] };
      for (const e of EN) if (e.vis && e.alive) rect(x + MM[e.name][0] * s - 1, y + MM[e.name][1] * s - 1, 2, 2, RED);
    }
    function killFeed() {
      let y = 19;
      for (let n = feed.length - 1; n >= 0; n--) {
        const f = feed[n], age = now - f.t; if (age > 6) continue;
        const a = age < 5 ? 1 : 6 - age, kn = f.mine ? 'jett' : f.k.toLowerCase(), vn = f.mine ? f.v.toLowerCase() : 'jett';
        const w = 14 + width3m(f.k) + 4 + 20 + (f.mine ? 7 : 0) + 3 + width3m(f.v) + 15 + 6, x = 317 - w;
        panel(x, y, w, 13, 0.6 * a, f.mine ? GOLD : RED);
        if (f.mine) for (let i = 0; i < w; i++) { put(x + i, y, GOLD, 0.85 * a); put(x + i, y + 12, GOLD, 0.5 * a); }
        let cx = x + 3;
        face(kn, 'right', cx, y + 1, false, !f.mine, a); cx += 14;
        cx += text3m(f.k, cx, y + 4, f.mine ? TEAL2 : RED2, a) + 4;
        icon(VANDAL, cx, y + 4, WHITE, a); cx += 20;
        if (f.mine) { icon(HEADSHOT, cx, y + 4, WHITE, a); cx += 7; }
        cx += text3m(f.v, cx, y + 4, f.mine ? RED2 : TEAL2, a) + 4;
        face(vn, 'left', cx, y + 1, false, f.mine, a);
        y += 15;
      }
    }
    function bottom() {
      const H = 180, cx = 160;
      panel(cx - 86, H - 17, 52, 14, 0.55); icon(SHIELD_I, cx - 83, H - 13, SHIELDC); text3(String(shield), cx - 77, H - 13, SHIELDC);
      text5(String(hp), cx - 64, H - 15, hp <= 50 ? RED2 : WHITE);
      rect(cx - 83, H - 6, 46, 2, [51, 51, 64], 0.8); rect(cx - 83, H - 6, Math.round(36 * hp / 100), 2, HPC, 0.95); rect(cx - 47, H - 6, Math.round(10 * shield / 50), 2, SHIELDC, 0.95);
      [[CLOUD, 'C'], [UPDRAFT, 'Q'], [DASH, 'E'], [BLADES, 'X']].forEach(([ic, key], k) => {
        const x = cx - 28 + k * 15; panel(x, H - 17, 13, 14, 0.55);
        icon(ic, x + 2, H - 16, k < 3 ? [235, 240, 255] : [158, 158, 179]); text3(key, x + 5, H - 8, [179, 173, 194], 1, 0.9);
      });
      for (let p = 0; p < 7; p++) put(cx + 11 + 2 * p, H - 2, p < 3 ? GOLD : GREY, 0.9);
      panel(cx + 36, H - 17, 46, 14, 0.55); icon(VANDAL_S, cx + 60, H - 16, [209, 204, 219]);
      const w = text5(reloadT > 0 ? '0' : String(ammo), cx + 40, H - 12, reloadT > 0 || ammo <= 5 ? RED2 : WHITE);
      text3(String(reserve), cx + 42 + w, H - 9, [173, 168, 189]);
      if (reloadT > 0) rect(cx + 40, H - 4, Math.round(38 * (1 - reloadT / 1.4)), 1, GOLD, 0.9);
    }
    function crosshair() {
      const ds = now - lastShot, b = ds >= 0 && ds < 0.12 ? 2 : ds < 0.25 ? 1 : 0, x = Math.round(C.x), y = Math.round(C.y), gp = 2 + b;
      for (let d = gp; d < gp + 3; d++) for (const [a, c] of [[d, 0], [-d, 0], [0, d], [0, -d]]) for (const [oa, ob] of [[0, 1], [0, -1], [1, 0], [-1, 0]]) put(x + a + oa, y + c + ob, DARK, 0.5);
      for (let d = gp; d < gp + 3; d++) for (const [a, c] of [[d, 0], [-d, 0], [0, d], [0, -d]]) put(x + a, y + c, TEAL);
      put(x, y, TEAL, 0.9);
      const hk = 1 - (now - hitT) / 0.35;
      if (hk > 0) for (const d of [3, 4, 5]) for (const [a, c] of [[d, d], [-d, d], [d, -d], [-d, -d]]) put(x + a, y + c, [255, 89, 89], hk);
    }
    function killBadge() {
      if (!badge) return; const age = now - badge.t; if (age > 1.5) return;
      const k = age < 0.9 ? Math.min(1, age / 0.9) : Math.max(0, 1 - (age - 0.9) / 0.6), cx = 160, cy = 144;
      const a = Math.min(1, k * 2), r = 8 + Math.round(3 * (1 - Math.min(1, k * 3)));
      for (let j = -r; j <= r; j++) { const w = r - Math.abs(j); rect(cx - w, cy + j, 2 * w + 1, 1, [158, 31, 51], 0.85 * a); put(cx - w, cy + j, GOLD, a); put(cx + w, cy + j, GOLD, a); }
      const rn = ['I', 'II', 'III', 'IV', 'V'][Math.max(0, Math.min(4, badge.n - 1))]; text3(rn, cx - (width3(rn) >> 1), cy - 2, WHITE, 1, a);
    }
    function banner(s, y, k, col, scale, sub) {
      rect(0, y - 4, 320, 5 * scale + 8, DARK, 0.62 * k);
      rect(0, y - 4, 320, 1, col, 0.7 * k); rect(0, y + 5 * scale + 3, 320, 1, col, 0.7 * k);
      const w = width3(s, scale); text3(s, ((320 - w) >> 1) + scale, y + scale, DARK, scale, k); text3(s, (320 - w) >> 1, y, col, scale, k);
      if (sub) text3(sub, (320 - width3(sub)) >> 1, y + 5 * scale + 6, WHITE, 1, k);
    }
    function vLogo(cx, cy, s, a) {              // the game's mark, drawn: the long blade from the top left, the short one from the right
      fs(VRED, a);
      for (let j = 0; j < 12 * s; j++) for (let i = 0; i < 16 * s; i++) {
        const u = (i + 0.5) / s, v = (j + 0.5) / s;
        const left = v <= 12 && u >= 0.55 * v && u <= 0.55 * v + 3.6, right = v <= 6 && u <= 16 - 0.8 * v && u >= 13 - 0.8 * v;
        if (left || right) g.fillRect(Math.round(cx - 8 * s + i), Math.round(cy - 6 * s + j), 1, 1);
      }
    }
    function drawBoot() {
      rect(0, 0, 320, 180, [15, 25, 35]);
      if (failed) { text3(T_.err, (320 - width3(T_.err)) >> 1, 86, RED); return; }
      vLogo(160, 70, 3, Math.min(1, stT * 2));
      text3('VALORANT', (320 - width3('VALORANT', 2)) >> 1, 100, WHITE, 2, Math.min(1, stT * 2));
      rect(110, 124, 100, 2, [51, 61, 77]); rect(110, 124, Math.round(100 * Math.min(1, loaded / 4) * Math.min(1, stT / 0.8)), 2, VRED);
    }
    function drawLock() {
      rect(0, 0, 320, 180, [15, 25, 35]);
      for (let k = 0; k < 7; k++) for (let j = 0; j < 180; j++) put(150 + k * 26 - j * 0.45, j, [26, 41, 51], 0.9);
      rect(0, 0, 320, 1, VRED, 0.8); rect(0, 179, 320, 1, VRED, 0.8);
      const [lx, ly, lw, lh] = VALO.lock, t = stT, slide = reduced ? 1 : Math.min(1, t / 0.35);
      g.globalAlpha = slide; g.drawImage(IMG.ui, lx, ly, lw, lh, Math.round(70 - lw / 2 - 20 * (1 - slide)), 176 - lh, lw, lh); g.globalAlpha = 1;
      text3('JETT', 150, 36, WHITE, 4, slide); text3(T_.role, 151, 60, GREY, 1, slide);
      ORDER.forEach((n, k) => { face(n, 'right', 151 + k * 15, 96, false, false); if (n === 'jett') { rect(149 + k * 15, 94, 15, 1, WHITE); rect(149 + k * 15, 108, 15, 1, WHITE); rect(149 + k * 15, 94, 1, 15, WHITE); rect(163 + k * 15, 94, 1, 15, WHITE); } });
      const on = t > 0.75; if (on && lockT < 0) { lockT = now; }
      const bw = 112; rect(150, 126, bw, 16, on ? TEAL : [26, 41, 51], on ? 0.95 : 0.9); rect(150, 126, bw, 1, on ? WHITE : TEAL, 0.6);
      if (on) { const s = PLAYER, w = width3m(s) + 4 + width3('— ' + T_.locked); let x = 150 + ((bw - w) >> 1); x += text3m(s, x, 132, DARK) + 4; text3('— ' + T_.locked, x, 132, DARK); }
      else text3(T_.lock, 150 + ((bw - width3(T_.lock)) >> 1), 132, TEAL);
    }
    function draw() {
      if (st === 'boot') return drawBoot();
      if (st === 'lock') return drawLock();
      drawScene(); drawGun();
      topBar(); minimap(); killFeed(); bottom(); killBadge(); crosshair();
      const hk = 1 - (now - hurtT) / 0.5;
      if (hk > 0) for (let i = 0; i < 4; i++) { const a = (reduced ? 0.25 : 0.45) * hk * (1 - i / 4); rect(0, i, 320, 1, [230, 26, 38], a); rect(0, 179 - i, 320, 1, [230, 26, 38], a); rect(i, 0, 1, 180, [230, 26, 38], a); rect(319 - i, 0, 1, 180, [230, 26, 38], a); }
      if (st === 'buy') banner(T_.buy, 34, Math.min(1, stT * 3), GOLD, 2);
      if (st === 'live' && stT < 1.3) banner(T_.vs, 34, Math.min(1, (1.3 - stT) * 3), WHITE, 2);
      if (st === 'ace') banner('ACE', 52, Math.min(1, stT * 4), GOLD, 6);
      if (st === 'win') banner(T_.win, 52, Math.min(1, stT * 4), TEAL, 5, T_.sub + ' · ACE');
      if (st === 'lose') {
        banner(T_.lose, 52, Math.min(1, stT * 4), RED, 5);
        if (stT > 0.8) { const w = width3(T_.again) + 12; rect(160 - (w >> 1), 100, w, 13, DARK, 0.8); rect(160 - (w >> 1), 100, w, 1, RED, 0.8); text3(T_.again, 160 - (w >> 1) + 6, 104, WHITE); }
      }
    }
    // ---- time
    function update(dt) {
      now += dt; if (G.hold) { stepAim(dt); return; }
      stT += dt;
      if (st === 'boot' && !failed && loaded === 4 && AGA && stT > 1.0) setState('lock');
      else if (st === 'lock' && stT > 2.2) { setState('buy'); }
      else if (st === 'buy' && stT > 3) { setState('live'); }
      else if (st === 'live') {
        roundT -= dt;
        if (aceAt && now >= aceAt) { aceAt = 0; setState('ace'); }
        else if (roundT <= 0) { roundT = 0; setState('lose'); }
      }
      else if (st === 'ace' && stT > 1.5) { setState('win'); foundSecret('ace'); }
      else if (st === 'win' && stT > 2.8 && !G.manual) { stop(); quit(); return; }
      if (reloadT > 0) { reloadT -= dt; if (reloadT <= 0) { const n = Math.min(25, reserve); reserve -= n; ammo = n; reloadT = 0; } }
      stepEnemies(dt); stepAim(dt);
      marks = marks.filter((m) => now - m.t < 0.3);
    }
    function loop(ts) {
      if (stopped) return;
      const dt = last ? Math.min(0.05, (ts - last) / 1000) : 0; last = ts;
      if (!G.manual) update(dt);
      draw(); raf = requestAnimationFrame(loop);
    }
    // ---- input: the mouse moves the crosshair; a click or a tap shoots (a tap first brings the crosshair there)
    const toGame = (ev) => { const r = cv.getBoundingClientRect(); return [clamp((ev.clientX - r.left) / r.width * 320, 0, 319), clamp((ev.clientY - r.top) / r.height * 180, 0, 179)]; };
    const onMove = (ev) => { if (ev.pointerType === 'mouse') { [C.x, C.y] = toGame(ev); tol = TOL_MOUSE; } };
    const onDown = (ev) => {
      if (ev.pointerType === 'mouse' && ev.button !== 0) return;
      ev.preventDefault(); [C.x, C.y] = toGame(ev); tol = ev.pointerType === 'mouse' ? TOL_MOUSE : TOL_TOUCH; fire();
    };
    const onKey = (ev) => { if (st === 'lose' && (ev.key === 'Enter' || ev.key === ' ')) { ev.preventDefault(); setState('buy'); } };
    cv.addEventListener('pointermove', onMove); cv.addEventListener('pointerdown', onDown); document.addEventListener('keydown', onKey);
    function stop() { stopped = true; cancelAnimationFrame(raf); cv.removeEventListener('pointermove', onMove); cv.removeEventListener('pointerdown', onDown); document.removeEventListener('keydown', onKey); }
    // ---- the sounds: made here, original, quiet (the master is a true background)
    const G = { cv, stop, manual: false, hold: false, get state() { return st; }, get kills() { return kills; }, get enemy() { return cur; },
      step(dt) { update(dt); draw(); }, aim(x, y) { C.x = x; C.y = y; tol = TOL_MOUSE; }, fire, head() { return headOf(cur && cur.vis && cur.alive ? cur : null); } };
    raf = requestAnimationFrame(loop);
    return G;
  }
  // ---- the eleventh's controls and records. The red night and the moon on a small switch box on the wall of the lit
  // hall of the apartment building by the right pole: always there, a detail of the street (a meter box,
  // its two toggles down); once the eleventh is found it works: its toggles show the red night and the moon (up: on,
  // a pilot light each), a click (or a tap) opens its two switches. The trophies (the eleven, when each was found, the
  // visitor's way through the street on a small map) and the Pokédex: the Pokémon PC's apps (PKPC, below) ----
  // ======== street.js 6939
  const ELX = (fr, en) => document.documentElement.lang === 'en' ? en : fr;
  // where each was found, for the map (scene px): the Center's showcase, Killua's roof, the stars' band, the arcade,
  // Mars, the OM show's sky, the study's PC (the code, the ACE), the crossroads, the cherry tree; the eleventh: the box
  const XI_AT = { slab: [886, 625], killua: [318, 182], stars: [760, 128], fuses: [1365, 602], mars: [757, 184], om: [712, 140],
    konami: [548, 528], ace: [562, 532], jugg: [650, 640], catch: [905, 262] };
  function trophRender(el) {                   // the trophies, drawn into el (the Pokémon PC's window)
    const box = document.createElement('div'); box.className = 'pc-troph';
    const order = (eleven && eleven.order && eleven.order.length ? eleven.order : found).filter((k) => k in SECRETS);
    const en = document.documentElement.lang === 'en' ? 1 : 0, lang = en ? 'en-GB' : 'fr-FR';
    const day = (ms) => ms ? new Date(ms).toLocaleDateString(lang, { day: '2-digit', month: '2-digit', year: 'numeric' }) : '—';
    const gap = (a, b) => { if (!a || !b || b < a) return ''; const m = (b - a) / 60000; return m < 60 ? ' +' + Math.max(1, Math.round(m)) + ' min' : m < 2880 ? ' +' + Math.round(m / 60) + ' h' : ' +' + Math.round(m / 1440) + (en ? ' d' : ' j'); };
    // the list in DP's font (secrets-06): a line each, its number, its name, when; where one does not fit on its line,
    // every date goes under its name (the same rhythm for all)
    const ol = document.createElement('div'); ol.className = 'pk-dp pk-tl'; ol.setAttribute('role', 'list');
    const rows = order.map((k, i) => [String(i + 1), SECRETS[k][en], day(secAt[k]) + gap(secAt[order[i - 1]], secAt[k]), '#ff8ad1', '#f1ebe4']);
    if (eleven) rows.push(['✦', '16 · 03 · 2003 — easter egg complete', day(eleven.at), '#ffd98f', '#ffd98f']);
    const room = pkInner(el, 16), nw = 14, one = rows.every((r) => nw + pkW(r[1]) + 10 + pkW(r[2]) <= room);   // (16: a scroll bar's room)
    for (const [n, name, when, cn, cl] of rows) {
      const ls = one ? [name] : pkWrap(name, room - nw), [c, g] = pkLn(room, 8 + 10 * (ls.length - (one ? 1 : 0)));
      if (PK.F) {
        pkText(g, n, 0, 2, cn); ls.forEach((l, j) => pkText(g, l, nw, 2 + 10 * j, cl));
        pkText(g, when, one ? room - pkW(when) : nw, one ? 2 : 2 + 10 * ls.length, '#a99fc0');
      }
      const it = document.createElement('div'); it.setAttribute('role', 'listitem'); it.className = 'pk-vh'; it.textContent = n + ' ' + name + ', ' + when;
      ol.append(c, it);
    }
    const cv = document.createElement('canvas'); cv.width = 728; cv.height = 408;   // (twice its size: crisp at the Pokémon PC's width)
    const p = document.createElement('p');
    p.textContent = ELX('Vous avez exploré cette rue comme un agent curieux : but après but, jusqu’à ce qu’il n’y ait plus rien à apprendre ici.',
      'You explored this street like a curious agent: goal after goal, until there was nothing left to learn here.');
    box.append(ol, cv, p); el.appendChild(box);
    // the map: the street small and dim, the way from find to find in order, each find a numbered dot
    const g = cv.getContext('2d'), MW = 364, MH = 204, S = MW / 1456; g.scale(2, 2); g.imageSmoothingEnabled = true;
    g.fillStyle = '#0d0a1d'; g.fillRect(0, 0, MW, MH);
    const im = city.material.map && city.material.map.image;
    if (im) { g.globalAlpha = 0.5; g.drawImage(im, 0, 0, MW, MW * 816 / 1456); g.globalAlpha = 1; }
    g.imageSmoothingEnabled = false;
    const pts = order.map((k) => XI_AT[k]).filter(Boolean).map(([x, y]) => [Math.round(x * S), Math.round(y * S)]);
    if (eleven) pts.push([Math.round(1365 * S), Math.round(602 * S)]);
    g.strokeStyle = 'rgba(255,138,209,.85)'; g.lineWidth = 1; g.setLineDash([3, 2]); g.beginPath();
    pts.forEach(([x, y], i) => { if (i) g.lineTo(x + 0.5, y + 0.5); else g.moveTo(x + 0.5, y + 0.5); }); g.stroke(); g.setLineDash([]);
    pts.forEach(([x, y], i) => {                 // (its numbers in DP's font, a shadow under each)
      const xi = eleven && i === pts.length - 1;
      g.fillStyle = '#0a0718'; g.fillRect(x - 3, y - 3, 7, 7); g.fillStyle = xi ? '#ffb648' : '#ff8ad1'; g.fillRect(x - 2, y - 2, 5, 5);
      const s = xi ? '11' : String(i + 1); if (PK.F) { pkText(g, s, x + 5, y - 7, '#0a0718'); pkText(g, s, x + 4, y - 8, xi ? '#ffd98f' : '#f1ebe4'); }
    });
    xpMapDraw(g, S, MH);                         // the agent's map beside the visitor's (secrets-09: when it has run)
    return box;
  }
  // ======== street.js 7030
  function swOpen() {
    pwUnlit();                                   // (its slider can take the street to the hours its places are shut: their unlit street asked for now)
    if (!SWB.panel) {
      const st = document.createElement('style');
      st.textContent = '.sw-panel{position:absolute;z-index:3;display:grid;gap:6px;width:224px;padding:8px;background:rgba(15,12,34,.94);border:1px solid rgba(255,138,209,.45);box-shadow:0 6px 18px rgba(5,3,14,.45)}'
        + '.sw-panel .pc-tog{padding:8px 10px}'
        + '.sw-hour{display:grid;gap:6px;padding:8px 10px;background:#0d0a1d;box-shadow:inset 0 0 0 2px #2c2350;color:var(--paper);font:11px/1 var(--pixel);letter-spacing:.08em}'
        + '.sw-hour label{display:flex;justify-content:space-between}.sw-hour output{color:#ffc36b}'
        + '.sw-hour input{width:100%;margin:0;accent-color:#ff8ad1}';
      document.head.appendChild(st);
      const P = SWB.panel = document.createElement('div'); P.className = 'sw-panel'; P.setAttribute('role', 'dialog'); P.hidden = true;
      const tog = () => { const b = document.createElement('button'); b.type = 'button'; b.className = 'pc-tog'; b.innerHTML = '<span></span><b></b>'; P.appendChild(b); return b; };
      SWB.night = tog(); SWB.moon = tog();
      // the hour: a slider (by the quarter), the street going there; 'heure réelle' back to the visitor's own clock. Kept
      // from one visit to the next, as the red night
      const hb = document.createElement('div'); hb.className = 'sw-hour';
      hb.innerHTML = '<label><span></span><output></output></label><input type="range" min="0" max="23.75" step="0.25">';
      P.appendChild(hb); SWB.hLab = hb.querySelector('span'); SWB.hOut = hb.querySelector('output'); SWB.hIn = hb.querySelector('input');
      SWB.live = tog();
      SWB.hIn.addEventListener('input', () => { setUserHour(+SWB.hIn.value); swPaint(); });
      SWB.live.addEventListener('click', () => { if (userHour() !== null) { setUserHour(null); swPaint(); } });
      SWB.night.addEventListener('click', () => { nightRed(!REDN.on, { fade: 3, persist: true }); swPaint(); });
      SWB.moon.addEventListener('click', () => { if (REDN.gone) { moonGone(false); swPaint(); } });
      P.addEventListener('click', (e) => e.stopPropagation());
      hero.appendChild(P);
      document.addEventListener('click', () => { P.hidden = true; });
      document.addEventListener('keydown', (e) => { if (e.key === 'Escape') P.hidden = true; });
    }
    const P = SWB.panel; P.setAttribute('aria-label', ELX('nuit rouge, lune et heure', 'red night, moon and hour')); swPaint(); P.hidden = false;
    const r = canvas.getBoundingClientRect(), hr = hero.getBoundingClientRect(), k = r.width / (camera.right - camera.left);
    const sx = r.left - hr.left + (SWB.x + SWB.w / 2 - camera.left) * k, sy = r.top - hr.top + (SWB.y + camera.top) * k;
    const w = P.offsetWidth, h = P.offsetHeight;
    let top = sy - 12 - h; if (top < 8) top = sy + SWB.h * k + 12;   // (above it, else under it: clear of the page's title)
    P.style.left = Math.round(Math.max(8, Math.min(sx - w / 2, hr.width - w - 8))) + 'px';
    P.style.top = Math.round(Math.max(8, Math.min(top, hr.height - h - 8))) + 'px';
    SWB.night.focus();
  }
  function swPaint() {
    if (!SWB.panel) return;
    SWB.night.querySelector('span').textContent = ELX('nuit rouge', 'red night'); SWB.night.setAttribute('aria-pressed', String(REDN.on));
    SWB.moon.setAttribute('aria-pressed', String(!REDN.gone)); SWB.moon.disabled = !REDN.gone;
    SWB.moon.querySelector('span').textContent = REDN.gone ? ELX('remettre la lune', 'put the moon back') : ELX('la lune est là', 'the moon is there');
    const uh = userHour(), h = uh !== null ? uh : CLOCK.over && CLOCK.over.to !== null ? ((CLOCK.over.to % 24) + 24) % 24 : CLOCK.base;
    const hh = Math.floor(h), mm = Math.round((h - hh) * 60) % 60, txt = String(hh).padStart(2, '0') + ':' + String(mm).padStart(2, '0');
    SWB.hLab.textContent = ELX('heure', 'hour'); SWB.hOut.textContent = txt;
    if (document.activeElement !== SWB.hIn) SWB.hIn.value = String(Math.round(h * 4) / 4 % 24);
    SWB.hIn.setAttribute('aria-label', ELX('heure de la rue', 'the street\'s hour')); SWB.hIn.setAttribute('aria-valuetext', txt);
    SWB.live.querySelector('span').textContent = ELX('heure réelle', 'real time'); SWB.live.setAttribute('aria-pressed', String(uh === null));
  }
  // the hour the visitor chose (the switch's slider), or null: the visitor's own clock. Kept in localStorage as the red night;
  // a ?hour= in the address wins over it
  function userHour() {
    const v = lsGet('mtsfj-hour'); return v !== null && v !== '' && isFinite(+v) ? ((+v % 24) + 24) % 24 : null;
  }
  function setUserHour(h) {
    if (h === null) { try { localStorage.removeItem('mtsfj-hour'); } catch (e) {} } else lsSet('mtsfj-hour', h);
        pwUnlit();                                   // (the places it may shut: HRS)
    setTimeOverride(h, h === null ? 2 : 1.2, { near: true });   // (the slider drawn back: the street goes back, not round the clock)
  }
  // ======== street.js 7102
  const PKPC = { apps: [
    { id: 'pokedex', label: { fr: 'Pokédex', en: 'Pokédex' }, icon: A_ + 'catch_dex.webp?v=2', available: () => found.includes('catch'), render: (el) => dexRender(el) },
    { id: 'trophies', label: { fr: 'trophées', en: 'trophies' }, icon: A_ + 'app_trophies.webp?v=1', available: () => !!eleven, render: (el) => trophRender(el) }] };
  // ======== street.js 7110
  const pcClose = pc.querySelector('.pc-x');
  function openPC() { pc.querySelector('.pc-clock').textContent = new Date().toLocaleTimeString('fr-FR', { hour: '2-digit', minute: '2-digit' }); pc.classList.add('on'); showSlab(null, false); pcClose.focus(); }
  function closePC() { while (subs.length) closeSub(subs[subs.length - 1]); pc.classList.remove('on'); }
  pcClose.addEventListener('click', closePC);
  pc.addEventListener('click', (ev) => { if (ev.target === pc) closePC(); });
  document.addEventListener('keydown', (ev) => { if (ev.key !== 'Escape' || !pc.classList.contains('on')) return; if (subs.length) closeSub(subs[subs.length - 1]); else closePC(); });
  // ======== street.js 8665
  const CBM = {"atlas":{"ally":[81,0,80,80],"bf0":[436,0,12,12],"bf1":[449,0,12,12],"bf2":[462,0,12,12],"bf3":[475,0,12,12],"bg":[78,81,12,12],"bo0":[52,81,12,15],"bo1":[65,81,12,18],"bt0":[488,0,12,12],"bt1":[0,81,12,12],"bt2":[13,81,12,12],"bt3":[26,81,12,12],"bt4":[39,81,12,12],"d0":[129,81,10,10],"d1":[140,81,18,18],"d2":[159,81,28,28],"foe":[0,0,80,80],"plat_foe":[162,0,120,30],"plat_pl":[283,0,152,36],"st_l":[105,81,9,9],"st_m":[97,81,7,7],"st_s":[91,81,5,5],"st_xl":[115,81,13,13]},"bbox":{"ally":[0,10,79,69],"foe":[20,17,55,61]},"font":{"cell":[6,7],"order":" !'()+,-./0123456789:?ABCDEFGHIJKLMNOPQRSTUVWXYZ\u00d7\u25b6\u2605\u2642\u00c0\u00c2\u00c8\u00c9\u00ca\u00cb\u00ce\u00cf\u00d4\u00d9\u00db","widths":[3,1,1,2,2,3,2,3,1,3,4,3,4,4,4,4,4,4,4,4,1,4,4,4,4,4,4,4,4,4,3,4,4,4,5,4,4,4,4,4,4,5,4,5,5,4,5,4,5,3,5,5,4,4,4,4,4,4,3,3,4,4,4]},"scene":{"battle":[0,0,256,144],"heal":[0,144,160,112]},"tree":{"rad":21,"rin":12,"spots":[[841,304,-0.79,0.61],[871,227,-0.99,0.13],[875,270,-1.0,0.04],[881,294,-0.44,0.9],[898,329,-0.93,-0.37],[899,274,-0.99,0.12],[901,243,-1.0,-0.01],[924,274,-0.87,0.49],[927,302,-0.91,0.41],[956,145,-1.0,-0.04]]}};
  const CB_TX = {
    appear: ['Un OUISTICRAM sauvage apparaît !', 'A wild CHIMCHAR appeared!'], go: ['En avant ! ECTOPLASMA !', 'Go! GENGAR!'], ask: ['Que faire ?', 'What will you do?'],
    notnow: ["Ce n'est pas le moment !", 'Now is not the time!'], nomon: ["Tu n'as pas d'autre POKéMON !", 'You have no other POKéMON!'],
    bag: ['Choisis un objet.', 'Choose an item.'], throw: ['Tu lances une POKé BALL !', 'You throw a POKé BALL!'],
    caught: ['Et hop ! OUISTICRAM est attrapé !', 'Gotcha! CHIMCHAR was caught!'], flee: ['Tu prends la fuite !', 'You got away!'],
    heal: ['Vos POKéMON sont\nen pleine forme !', 'Your POKéMON are\nfully healed!'],
    menu: [['ATTAQUE', 'SAC', 'POKéMON', 'FUITE'], ['FIGHT', 'BAG', 'POKéMON', 'RUN']], ball: ['POKé BALL ×', 'POKé BALL ×'],
    escaped: ["Mince ! OUISTICRAM s'est échappé !", 'Shoot! CHIMCHAR broke free!'], escaped2: ["Presque ! OUISTICRAM s'est échappé !", 'So close! CHIMCHAR broke free!'],
    back: ['RETOUR', 'BACK'], lv: ['N.5', 'LV5'], hp: ['PV', 'HP'], name: ['OUISTICRAM', 'CHIMCHAR'], aname: ['ECTOPLASMA', 'GENGAR'], alv: ['N.50', 'LV50'],
    label: ['Combat', 'Battle'], labelh: ['Centre POKéMON', 'POKéMON Center'] };
  const cbLang = () => (document.documentElement.lang === 'en' ? 1 : 0);
  const cbClamp = (v, a, b) => Math.max(a, Math.min(b, v));
  const cbEase = (u) => { u = cbClamp(u, 0, 1); return u * u * (3 - 2 * u); };
  const cbOut = (u) => { u = cbClamp(u, 0, 1); return 1 - (1 - u) * (1 - u); };
  function cbRng(a) { return function () { a |= 0; a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }
  // ======== street.js 8709
  const TREE_SPR = [[3.0, 0.32], [5.0, 0.26], [7.8, 0.2]];                       // each level's own spring: frequency (Hz) and damping: the limb, the twigs, the blossom clusters
  // ======== street.js 8710
  function treeForce(t, P) {                   // the gust: for each push, a small pull back, the push, a peak, the release
    let f = 0;
    for (const p of P) {
      const u = t - p.t; if (u < -0.14 || u > 0.55) continue;
      f += p.a * (u < 0 ? -0.40 * Math.sin(Math.PI * (u + 0.14) / 0.14) : u < 0.16 ? cbEase(u / 0.16) : u < 0.30 ? 1 : 1 - cbEase((u - 0.30) / 0.25));
    }
    return f;
  }
  function treeGust(dur) {                     // 2-4 pushes, each weaker and further apart, the last one early enough for the ringing to die away
    const p = [], n = 2 + Math.floor(Math.random() * 3); let t = 0.16;
    for (let i = 0; i < n && t < dur - 0.75; i++) { p.push({ t, a: Math.max(0.3, 1 - i * (0.2 + Math.random() * 0.12)) }); t += 0.5 + Math.random() * 0.3; }
    return p;
  }
  function treeSim(P, f, z, T) {               // a damped spring driven by the gust, sampled at 240 Hz
    const dt = 1 / 480, n = Math.ceil(T * 240) + 2, w = 2 * Math.PI * f, tab = new Float32Array(n); let x = 0, v = 0;
    for (let i = 0; i < n * 2; i++) { v += (w * w * (treeForce(i * dt, P) - x) - 2 * z * w * v) * dt; x += v * dt; if (!(i & 1)) tab[i >> 1] = x; }
    return tab;
  }
  function treeTables(dur, P) {                // the three springs' responses, each scaled so that one push peaks at 1
    if (!TREE.norm) TREE.norm = TREE_SPR.map(([f, z]) => { let m = 1e-6; for (const v of treeSim([{ t: 0.16, a: 1 }], f, z, 1.5)) m = Math.max(m, v); return 1 / m; });
    return TREE_SPR.map(([f, z], k) => { const t = treeSim(P, f, z, dur + 0.5); for (let i = 0; i < t.length; i++) t[i] *= TREE.norm[k]; return t; });
  }
  // ======== street.js 8930
  // ---- the panel: a canvas of 256 x 192 (the heal scene 160 x 112) drawn in logical pixels, scaled by a whole number ----
  const CBX = { el: null, cv: null, g: null, fl: null, sr: null, on: false, rm: false, kind: 'battle', A: null, S: null, F: null, tc: {}, ts: {},
    ph: '', pt: 0, T: 0, G: 2.4, sel: 0, sub: 'main', msg: null, hold: 1, after: null, won: false, th: {}, landed: false, land: 0, hpIn: -1, went: false, rel: 0, ahp: -1, raf: 0, last: 0 };
  const cbReady = () => !!(CBX.A && CBX.S && CBX.F);
  function cbBuild() {
    if (CBX.el) return;
    const X = CBX, el = document.createElement('div'); el.className = 'cb'; el.setAttribute('role', 'dialog'); el.setAttribute('aria-modal', 'true');
    el.innerHTML = '<div class="cb-frame"><canvas width="256" height="192" tabindex="0"></canvas></div><div class="cb-flash"></div><p class="cb-sr" aria-live="polite"></p>';
    document.body.appendChild(el);
    X.el = el; X.cv = el.querySelector('canvas'); X.g = X.cv.getContext('2d'); X.fl = el.querySelector('.cb-flash'); X.sr = el.querySelector('.cb-sr');
    const ld = (src, k) => { const im = new Image(); im.onload = () => { X[k] = im; }; im.src = src; };
    ld(A_ + 'catch_battle.webp?v=2', 'A'); ld(A_ + 'catch_scene.webp?v=1', 'S'); ld(A_ + 'catch_font.webp?v=1', 'F');
    X.cv.addEventListener('click', (ev) => { ev.stopPropagation(); cbPress(cbPt(ev)); });
    X.cv.addEventListener('pointermove', (ev) => { if (ev.pointerType === 'mouse') cbHover(cbPt(ev)); });
    el.addEventListener('click', (ev) => { ev.stopPropagation(); });
    document.addEventListener('keydown', cbKey, true);
    window.addEventListener('resize', () => { if (X.on) cbFit(); });
  }
  function cbFit() {                           // a whole number of DEVICE pixels per logical one (crisp on any screen), the same for both scenes
    const d = window.devicePixelRatio || 1, kd = cbClamp(Math.floor(Math.min(innerWidth * d * 0.92 / 256, innerHeight * d * 0.74 / 192)), 1, Math.ceil(4 * d));
    CBX.el.style.setProperty('--k', String(kd / d)); CBX.el.style.setProperty('--w', CBX.cv.width); CBX.el.style.setProperty('--h', CBX.cv.height);
  }
  function cbPt(ev) { const r = CBX.cv.getBoundingClientRect(); return { x: (ev.clientX - r.left) * CBX.cv.width / r.width, y: (ev.clientY - r.top) * CBX.cv.height / r.height }; }
  function cbOpen(kind) {
    if (CBX.on) return; cbBuild();
    const X = CBX; X.on = true; X.kind = kind; X.rm = reduced; X.T = 0; X.pt = 0; X.won = false; X.msg = null; X.sel = 0; X.sub = 'main'; X.th = {}; X.landed = false; X.hpIn = -1; X.after = null;
    X.went = false; X.rel = 0; X.ahp = -1; X.G = reduced ? 1.2 : 2.4; X.balls = 5; X.tries = 0; X.wob = 3; X.hpBack = -1;
    X.cv.width = kind === 'heal' ? 160 : 256; X.cv.height = kind === 'heal' ? 112 : 192; X.g.imageSmoothingEnabled = false;
    cbFit(); X.el.setAttribute('aria-label', CB_TX[kind === 'heal' ? 'labelh' : 'label'][cbLang()]);
    X.el.classList.remove('show'); X.el.classList.add('on'); X.fl.style.opacity = '0';
    X.ph = reduced ? 'wait' : 'flash';
    X.last = 0; X.raf = requestAnimationFrame(cbLoop);
  }
  function cbShow() {
    const X = CBX; X.el.classList.add('show'); X.fl.style.opacity = '0'; X.pt = 0; X.T = 0; X.ph = X.kind === 'heal' ? 'heal' : 'intro';
    try { X.cv.focus({ preventScroll: true }); } catch (e) { X.cv.focus(); }
  }
  function cbClose() {
    const X = CBX; if (!X.on) return;
    X.on = false; cancelAnimationFrame(X.raf); X.el.classList.remove('on', 'show'); X.fl.style.opacity = '0';
    if (X.kind === 'battle' && X.won) { paintSecrets(true); }         // (the secret was saved the moment he was caught; the counter pops again, in the clear)
    treeStop(); TREE.next = 40 + Math.random() * 50;
  }
  function cbLoop(ts) {
    const X = CBX; if (!X.on) return;
    const dt = X.last ? Math.min(0.05, (ts - X.last) / 1000) : 0.016; X.last = ts;
    cbUpdate(dt); if (X.on) { if (cbReady() && X.ph !== 'flash' && X.ph !== 'wait') cbDraw(); X.raf = requestAnimationFrame(cbLoop); }
  }

  // ---- text: the font atlas (white glyphs, 6 x 7 cells, caps 5 px high from row 2), tinted on demand ----
  function cbTint(col) {
    if (CBX.tc[col]) return CBX.tc[col];
    const c = document.createElement('canvas'); c.width = CBX.F.width; c.height = CBX.F.height; const q = c.getContext('2d');
    q.drawImage(CBX.F, 0, 0); q.globalCompositeOperation = 'source-in'; q.fillStyle = col; q.fillRect(0, 0, c.width, c.height);
    return (CBX.tc[col] = c);
  }
  function cbW(s) {
    const M = CBM.font; let w = 0; for (const ch of s.toUpperCase()) { let i = M.order.indexOf(ch); if (i < 0) i = M.order.indexOf('?'); w += M.widths[i] + 1; } return Math.max(0, w - 1);
  }
  function cbText(s, x, y, col) {              // y: the top of the capitals
    const M = CBM.font, T = cbTint(col), g = CBX.g; let cx = Math.round(x);
    for (const ch of s.toUpperCase()) {
      let i = M.order.indexOf(ch); if (i < 0) i = M.order.indexOf('?'); const w = M.widths[i];
      g.drawImage(T, i * M.cell[0], 0, w, M.cell[1], cx, Math.round(y) - 2, w, M.cell[1]); cx += w + 1;
    }
  }
  function cbWrap(s, maxW) {
    const out = [];
    for (const para of s.split('\n')) { let line = ''; for (const word of para.split(' ')) { const t = line ? line + ' ' + word : word; if (line && cbW(t) > maxW) { out.push(line); line = word; } else line = t; } out.push(line); }
    return out;
  }
  function cbSay(key, maxW) {
    const s = CB_TX[key][cbLang()], lines = cbWrap(s, maxW || 236);
    CBX.msg = { t: 0, lines, n: lines.reduce((a, l) => a + l.length, 0) }; CBX.sr.textContent = s.replace('\n', ' ');
  }
  function cbSayThen(key, fn, hold) { CBX.ph = 'say'; CBX.hold = hold == null ? 1 : hold; CBX.after = fn; cbSay(key); }

  // ---- flow ----
  function cbMenu() { const X = CBX; X.ph = 'menu'; X.sub = 'main'; X.sel = 0; X.after = null; cbSay('ask', 112); }
  function cbRects() {
    return CBX.sub === 'bag' ? [[132, 150, 116, 17], [132, 169, 116, 17]]
      : [[132, 150, 57, 17], [191, 150, 57, 17], [132, 169, 57, 17], [191, 169, 57, 17]];
  }
  function cbHit(p) {                          // the plate under the pointer, else the nearest within 7 px (a finger's slack)
    let best = -1, bd = 7.5;
    cbRects().forEach((r, i) => { const dx = Math.max(r[0] - p.x, 0, p.x - (r[0] + r[2])), dy = Math.max(r[1] - p.y, 0, p.y - (r[1] + r[3])), d = Math.hypot(dx, dy); if (d < bd) { bd = d; best = i; } });
    return best;
  }
  function cbHover(p) { const X = CBX; if (X.ph !== 'menu') return; const i = cbHit(p); if (i >= 0 && X.sel !== i) { X.sel = i; } }
  function cbPress(p) {
    const X = CBX;
    if (X.ph === 'intro') { if (X.pt > 0.8) cbMenu(); return; }
    if (X.ph === 'say') { if (X.msg && X.msg.t * 34 < X.msg.n) X.msg.t = X.msg.n / 34; else if (X.after) { const f = X.after; X.after = null; f(); } return; }
    if (X.ph === 'heal') { if (X.pt > 3.4) cbClose(); return; }
    if (X.ph === 'throw') { if (X.won && X.pt > 6.4) cbClose(); return; }
    if (X.ph !== 'menu') return;
    const i = cbHit(p); if (i >= 0) { X.sel = i; cbChoose(i); }
  }
  function cbChoose(i) {
    const X = CBX;
    if (X.sub === 'main') {
      if (i === 0) cbSayThen('notnow', cbMenu);
      else if (i === 1) { X.sub = 'bag'; X.sel = 0; cbSay('bag', 112); }
      else if (i === 2) cbSayThen('nomon', cbMenu);
      else cbSayThen('flee', cbClose, 0.5);
    } else if (i === 0) cbThrow();
    else { X.sub = 'main'; X.sel = 1; cbSay('ask', 112); }
  }
  function cbThrow() {
    const X = CBX; X.ph = 'throw'; X.pt = 0; X.th = {}; X.hpBack = -1; cbSay('throw');
    X.tries++; X.balls = Math.max(0, X.balls - 1);
    X.wob = X.tries === 1 ? 1 : X.tries === 2 ? (Math.random() < 0.5 ? 3 : Math.random() < 0.5 ? 1 : 2) : 3;   // (3: it holds)
  }
  const cbBreak = () => 2.4 + 0.95 * (CBX.wob - 1) + 0.97;   // a ball that breaks open: when (after its last wobble and a beat)
  function cbKey(ev) {
    const X = CBX; if (!X.on) return;
    const k = (ev.key || '').toLowerCase(); let used = true;
    if (k === 'escape' || k === 'x' || k === 'backspace') {
      if (X.ph === 'menu') { if (X.sub === 'bag') { X.sub = 'main'; X.sel = 1; cbSay('ask', 112); } else cbChoose(3); } else if (X.kind === 'heal' && X.pt > 0.8) cbClose(); else if (X.ph === 'intro' || X.ph === 'say') cbPress({ x: -1, y: -1 }); else used = false;
    } else if (k === 'enter' || k === ' ' || k === 'z') {
      if (X.ph === 'menu') cbChoose(X.sel); else cbPress({ x: -1, y: -1 });
    } else if (X.ph === 'menu' && (k === 'arrowleft' || k === 'arrowright' || k === 'a' || k === 'd' || k === 'arrowup' || k === 'arrowdown' || k === 'w' || k === 's')) {
      const n = cbRects().length, s = X.sel;
      if (n === 2) X.sel = (s + 1) % 2; else if (k === 'arrowleft' || k === 'arrowright' || k === 'a' || k === 'd') X.sel = s ^ 1; else X.sel = s ^ 2;
    } else used = false;
    if (used) { ev.preventDefault(); ev.stopPropagation(); }
  }

  // ---- time ----
  const CB_EV = [[2.45, 'wobble'], [2.78, 'wobble'], [3.4, 'wobble'], [3.73, 'wobble'], [4.35, 'wobble'], [4.68, 'wobble']];
  function cbUpdate(dt) {
    const X = CBX; X.T += dt; X.pt += dt; if (X.msg) X.msg.t += dt;
    const pt = X.pt;
    if (X.ph === 'flash') {                                                      // two white flashes over the street, then the panel
      let f = 0; for (const s of [0, 0.22]) if (pt >= s && pt < s + 0.12) f = 1 - Math.abs((pt - s) / 0.06 - 1);
      X.fl.style.opacity = String(0.85 * f);
      if (pt >= 0.5 && cbReady()) cbShow();
    } else if (X.ph === 'wait') { if (cbReady()) cbShow(); }
    else if (X.ph === 'intro') {
      const L = X.rm ? 0.01 : 0.7, G = X.G;                                      // he lands (the sparkle), then the player's Pokemon is sent out
      if (!X.landed && pt >= L) { X.landed = true; X.land = pt; cbSay('appear'); }
      if (X.landed && X.hpIn < 0 && pt >= L + (X.rm ? 0 : 0.8)) X.hpIn = pt;
      if (!X.went && pt >= G) { X.went = true; cbSay('go'); }
      if (X.went && !X.rel && pt >= G + (X.rm ? 0 : 0.5)) { X.rel = pt; }
      if (X.rel && X.ahp < 0 && pt >= X.rel + (X.rm ? 0 : 0.45)) X.ahp = pt;
      if (pt >= G + (X.rm ? 1.4 : 1.7)) cbMenu();
    } else if (X.ph === 'say') {
      if (X.msg && X.msg.t >= X.msg.n / 34 + X.hold && X.after) { const f = X.after; X.after = null; f(); }
    } else if (X.ph === 'throw') {
      const th = X.th;
      if (pt >= 0.3 && !th.a) { th.a = 1; }
      if (pt >= 1.05 && !th.b) { th.b = 1; }
      if (pt >= 1.2 && !th.c) { th.c = 1; }
      if (pt >= 1.95 && !th.e) { th.e = 1; }
      CB_EV.forEach((e, i) => { if (pt >= e[0] && !th['w' + i] && i < 2 * X.wob) { th['w' + i] = 1; } });
      if (X.wob < 3) {                                                          // it breaks open: he is out, his box back, a word, the menu
        const tb = cbBreak();
        if (pt >= tb + (X.rm ? 0.1 : 0.45) && !th.x) { th.x = 1; X.hpBack = X.T; cbSayThen(X.wob >= 2 ? 'escaped2' : 'escaped', cbMenu, 1); }
        return;
      }
      if (pt >= 5.25 && !th.k) { th.k = 1; }
      if (pt >= 5.55 && !th.s) { th.s = 1; X.won = true; foundSecret('catch'); cbSay('caught'); }
      if (pt >= 8.3) cbClose();
    } else if (X.ph === 'heal') {
      const th = X.th;
      if (pt >= 0.5 && !th.d) { th.d = 1; }
      for (let i = 0; i < 6; i++) if (pt >= 1.0 + 0.22 * i && !th['l' + i]) { th['l' + i] = 1; }
      if (pt >= 2.5 && !th.g) { th.g = 1; }
      if (pt >= 2.8 && !th.s) { th.s = 1; cbSay('heal', 140); }
      if (pt >= 8) cbClose();
    }
  }

  // ---- drawing ----
  const FOE_A = [184, 84], ALLY_A = [68, 132];                                   // where each sprite stands: the bottom centre of what it draws
  const cbFoeC = () => { const b = CBM.bbox.foe; return [FOE_A[0], FOE_A[1] - (b[3] - b[1] + 1) / 2]; };
  function cbSp(n, x, y) { const r = CBM.atlas[n]; CBX.g.drawImage(CBX.A, r[0], r[1], r[2], r[3], Math.round(x), Math.round(y), r[2], r[3]); }
  function cbSpB(n, cx, by) { const r = CBM.atlas[n]; cbSp(n, cx - r[2] / 2, by - r[3]); }        // centred, its bottom at `by`
  function cbSpC(n, cx, cy) { const r = CBM.atlas[n]; cbSp(n, cx - r[2] / 2, cy - r[3] / 2); }
  function cbTs(n, col) {                      // a sprite as one flat colour
    const key = n + col; if (CBX.ts[key]) return CBX.ts[key];
    const r = CBM.atlas[n], c = document.createElement('canvas'); c.width = r[2]; c.height = r[3]; const q = c.getContext('2d');
    q.drawImage(CBX.A, r[0], r[1], r[2], r[3], 0, 0, r[2], r[3]); q.globalCompositeOperation = 'source-in'; q.fillStyle = col; q.fillRect(0, 0, r[2], r[3]);
    return (CBX.ts[key] = c);
  }
  function cbSpr(n, ax, ay, s, tint) {         // an official sprite (80 x 80, its own palette, nearest), by the bottom centre of what it draws; s: scale about that point
    s = s == null ? 1 : s; const g = CBX.g, r = CBM.atlas[n], b = CBM.bbox[n], w = Math.max(1, Math.round(r[2] * s)), h = Math.max(1, Math.round(r[3] * s));
    const dx = Math.round(ax - (b[0] + b[2] + 1) / 2 * s), dy = Math.round(ay - (b[3] + 1) * s);
    if (tint) g.drawImage(cbTs(n, tint), 0, 0, r[2], r[3], dx, dy, w, h); else g.drawImage(CBX.A, r[0], r[1], r[2], r[3], dx, dy, w, h);
  }
  function cbBox(x, y, w, h, fill, edge) {     // a box with the corners cut by a pixel
    const g = CBX.g; g.fillStyle = edge; g.fillRect(x + 1, y, w - 2, h); g.fillRect(x, y + 1, w, h - 2); g.fillStyle = fill; g.fillRect(x + 1, y + 1, w - 2, h - 2);
  }
  function cbTextBox(x, y, w, h) {
    const g = CBX.g; cbBox(x, y, w, h, '#f6f2fd', '#140e34'); g.fillStyle = '#8a6bff';
    g.fillRect(x + 2, y + 1, w - 4, 1); g.fillRect(x + 2, y + h - 2, w - 4, 1); g.fillRect(x + 1, y + 2, 1, h - 4); g.fillRect(x + w - 2, y + 2, 1, h - 4);
  }
  function cbGlint(ax, ay, u) {                // a bright diagonal band crossing the sprite
    const X = CBX, r = CBM.atlas.foe, b = CBM.bbox.foe;
    const c = X.gc || (X.gc = document.createElement('canvas')); c.width = r[2]; c.height = r[3]; const q = c.getContext('2d'); q.imageSmoothingEnabled = false;
    q.drawImage(X.A, r[0], r[1], r[2], r[3], 0, 0, r[2], r[3]); q.globalCompositeOperation = 'source-atop'; q.fillStyle = 'rgba(255,255,255,0.72)';
    const bx = b[0] - 14 + u * (b[2] - b[0] + 40); for (let y = 0; y < r[3]; y++) q.fillRect(Math.round(bx - y * 0.9), y, 6, 1);
    X.g.drawImage(c, Math.round(ax - (b[0] + b[2] + 1) / 2), Math.round(ay - (b[3] + 1)));
  }
  const CB_SPK = [[-26, -12, 0], [20, -22, 0.12], [28, 2, 0.22], [-28, 12, 0.32], [6, -28, 0.42], [-10, 22, 0.52], [24, 20, 0.62], [-4, -18, 0.72]];
  const CB_SEQ = ['st_s', 'st_m', 'st_l', 'st_xl', 'st_l', 'st_m', 'st_s'];
  function cbSparkles(cx, cy, t) {             // the shiny sparkle: eight stars grow and shrink around him, one after the other
    for (const [dx, dy, at] of CB_SPK) {
      const u = (t - at) / 0.7; if (u <= 0 || u >= 1) continue;
      if (CBX.rm) { CBX.g.globalAlpha = Math.sin(Math.PI * u); cbSpC('st_l', cx + dx, cy + dy); CBX.g.globalAlpha = 1; } else cbSpC(CB_SEQ[Math.floor(u * CB_SEQ.length)], cx + dx, cy + dy);
    }
  }
  function cbBallGo(pt, G) {                   // [cx, bottom y, sprite] of the ball that brings the player's Pokemon out, from off-screen bottom-left
    if (pt < G || pt >= G + 0.5) return null;
    const u = (pt - G) / 0.5; return [-12 + 80 * u, 186 - 78 * u - 136 * u * (1 - u), 'bf' + (Math.floor(pt * 16) % 4)];
  }
  function cbBallAt(pt) {                      // [cx, bottom y, sprite] of the thrown ball: from off-screen bottom-left to him, the fall, the wobbles
    const fy = Math.round(cbFoeC()[1] + 6);
    if (pt < 0.3) return null;
    if (pt < 1.05) { const u = (pt - 0.3) / 0.75; return [-14 + 198 * u, 190 + (fy - 190) * u - 150 * u * (1 - u), 'bf' + (Math.floor(pt * 16) % 4)]; }
    if (pt < 1.2) return [184, fy, 'bo0'];
    if (pt < 1.55) return [184, fy, 'bo1'];
    if (pt < 1.65) return [184, fy, 'bg'];
    if (pt < 1.95) { const v = (pt - 1.65) / 0.3; return [184, fy + (86 - fy) * v * v, 'bt2']; }
    if (pt < 2.15) { const u = (pt - 1.95) / 0.2; return [184, 86 - 20 * u * (1 - u), 'bt2']; }
    const tb = CBX.wob < 3 ? cbBreak() : 1e9;
    if (pt >= tb) return CBX.rm ? null : pt < tb + 0.06 ? [184, 86, 'bo0'] : pt < tb + 0.2 ? [184, 86, 'bo1'] : null;   // (broken open: it opens, and is gone)
    for (let i = 0; i < Math.min(3, CBX.wob); i++) {
      const w0 = 2.4 + 0.95 * i;
      if (pt >= w0 && pt < w0 + 0.72) { const q = Math.floor((pt - w0) / 0.08), f = [2, 3, 4, 3, 2, 1, 0, 1, 2][Math.min(8, q)]; return [184 + (f - 2) * 0.5, 86, 'bt' + f]; }
    }
    if (pt >= 5.25 && pt < 5.4) return [184, 86, 'bg'];
    return [184, 86, 'bt2'];
  }
  function cbHpBox(x, y) {                     // the foe's box
    const g = CBX.g, L = cbLang(), nm = CB_TX.name[L];
    cbTextBox(x, y, 112, 34); cbText(nm, x + 8, y + 8, '#2a1c4c');
    const nw = cbW(nm); cbText('♂', x + 8 + nw + 5, y + 8, '#3a6ae0'); cbText('★', x + 8 + nw + 14, y + 8, '#e8a010');   // male, and the shiny star
    cbText(CB_TX.lv[L], x + 104 - cbW(CB_TX.lv[L]), y + 8, '#2a1c4c'); cbText(CB_TX.hp[L], x + 8, y + 21, '#e0507a');
    g.fillStyle = '#2a1c4c'; g.fillRect(x + 27, y + 20, 78, 7); g.fillStyle = '#5a5278'; g.fillRect(x + 28, y + 21, 76, 5);
    g.fillStyle = '#58d078'; g.fillRect(x + 28, y + 21, 76, 5); g.fillStyle = '#a6f2b8'; g.fillRect(x + 28, y + 21, 76, 1);
  }
  function cbAHpBox(x, y) {                    // the player's, DP style: name, level, the bar, the numbers, the experience
    const g = CBX.g, L = cbLang(), nm = CB_TX.aname[L];
    cbTextBox(x, y, 118, 40); cbText(nm, x + 8, y + 7, '#2a1c4c');
    const nw = cbW(nm); cbText('♂', x + 8 + nw + 5, y + 7, '#3a6ae0'); cbText(CB_TX.alv[L], x + 110 - cbW(CB_TX.alv[L]), y + 7, '#2a1c4c');
    cbText(CB_TX.hp[L], x + 8, y + 17, '#e0507a');
    g.fillStyle = '#2a1c4c'; g.fillRect(x + 27, y + 16, 82, 7); g.fillStyle = '#5a5278'; g.fillRect(x + 28, y + 17, 80, 5);
    g.fillStyle = '#58d078'; g.fillRect(x + 28, y + 17, 80, 5); g.fillStyle = '#a6f2b8'; g.fillRect(x + 28, y + 17, 80, 1);
    cbText('120/120', x + 109 - cbW('120/120'), y + 26, '#2a1c4c');
    g.fillStyle = '#2a1c4c'; g.fillRect(x + 8, y + 34, 101, 3); g.fillStyle = '#5a5278'; g.fillRect(x + 9, y + 35, 99, 1); g.fillStyle = '#48a8f0'; g.fillRect(x + 9, y + 35, 61, 1);
  }
  function cbMsg(x, y, col) {
    const m = CBX.msg; if (!m) return; let n = Math.floor(m.t * 34);
    m.lines.forEach((ln, i) => { const part = ln.slice(0, Math.max(0, n)); n -= ln.length; if (part) cbText(part, x, y + i * 11, col); });
  }
  const CB_PLATE = [['#e8644a', '#a8321e', '#ffa890'], ['#e8b040', '#a87818', '#ffe28a'], ['#58b878', '#2a7848', '#a8f0b8'], ['#5890e0', '#2a5098', '#b0ceff']];
  function cbPlate(r, i, label, sel) {
    const g = CBX.g, c = CB_PLATE[i], x = r[0], y = r[1], w = r[2], h = r[3];
    if (sel) { g.fillStyle = '#fff'; g.fillRect(x - 1, y, w + 2, h); g.fillRect(x, y - 1, w, h + 2); }
    cbBox(x, y, w, h, c[0], '#140e34'); g.fillStyle = c[2]; g.fillRect(x + 2, y + 1, w - 4, 1); g.fillStyle = c[1]; g.fillRect(x + 1, y + h - 3, w - 2, 2);
    const tw = cbW(label), tx = x + Math.round((w - tw) / 2) + (sel ? 2 : 0);
    cbText(label, tx + 1, y + 6, '#3a1a30'); cbText(label, tx, y + 5, '#fff');
    if (sel) { cbText('▶', x + 4, y + 5, '#fff'); }
  }
  function cbDraw() { if (CBX.kind === 'heal') cbDrawHeal(); else cbDrawBattle(); }
  function cbDrawBattle() {
    const X = CBX, g = X.g, ph = X.ph, pt = X.pt, rm = X.rm, L = cbLang(), intro = ph === 'intro', G = X.G, fc = cbFoeC();
    const slide = rm || !intro ? 1 : cbOut(pt / 0.7), fo = Math.round((1 - slide) * 150), po = -Math.round((1 - slide) * 160);
    g.drawImage(X.S, 0, 0, 256, 144, 0, 0, 256, 144);
    if (!rm) { g.fillStyle = 'rgba(176,184,236,0.55)'; for (let i = 0; i < 26; i++) { const x = ((i * 37 + X.T * 70) % 276) - 10, y = (i * 53 + X.T * 190) % 150; if (y < 141) g.fillRect(Math.round(x), Math.round(y), 1, 3); } }
    cbSp('plat_foe', 124 + fo, 69); cbSp('plat_pl', -6 + po, 112);
    // the player's Pokemon: out of its ball (white, growing, then himself)
    let ally = 2; if (intro) ally = !X.rel ? 0 : (!rm && pt - X.rel < 0.4) ? 1 : 2;
    const abob = rm ? 0 : Math.floor(X.T * 2) % 2;
    if (ally === 2) cbSpr('ally', ALLY_A[0], ALLY_A[1] + abob);
    else if (ally === 1) { const u = pt - X.rel; cbSpr('ally', ALLY_A[0], 108 + 24 * (u / 0.4), [0.25, 0.5, 0.75, 1][Math.min(3, Math.floor(u / 0.1))], '#fff'); }
    if (intro && X.went && !rm) {
      const b = cbBallGo(pt, G); if (b) cbSpB(b[2], b[0], b[1]);
      if (X.rel && pt - X.rel < 0.12) { cbSpB('bo0', ALLY_A[0], 108); cbSpC(pt - X.rel < 0.06 ? 'd1' : 'd2', ALLY_A[0], 102); }
      if (X.rel && pt - X.rel >= 0.4 && pt - X.rel < 0.48) cbSpC('d1', ALLY_A[0], 102);
    }
    // the foe: a dark shape while he slides in, a white flash as he lands, the sparkle, then himself; drawn in by the ball later
    const ft = X.landed ? pt - X.land : -1, fb = rm ? 0 : -(Math.floor(X.T * 2.5) % 2);
    if (ph === 'throw') {
      if (pt < 1.05) cbSpr('foe', FOE_A[0], FOE_A[1] + fb);
      else if (pt < 1.2) cbSpr('foe', FOE_A[0], FOE_A[1], 1, '#fff');
      else if (pt < 1.65) { const u = (pt - 1.2) / 0.45; cbSpr('foe', FOE_A[0], FOE_A[1] - (FOE_A[1] - (fc[1] + 6)) * u, 1 - cbEase(u), u < 0.5 ? '#fff' : '#ff9cae'); }
      if (pt >= 1.05 && pt < 1.25) cbSpC(pt < 1.15 ? 'd1' : 'd2', 184, fc[1]);
      if (X.wob < 3 && pt >= cbBreak()) {                                     // broken open: he comes out
        const tb = cbBreak(), u = rm ? 1 : cbClamp((pt - tb - 0.04) / 0.4, 0, 1);
        if (u >= 1) cbSpr('foe', FOE_A[0], FOE_A[1] + fb);
        else if (pt >= tb + 0.04) cbSpr('foe', FOE_A[0], (fc[1] + 6) + (FOE_A[1] - (fc[1] + 6)) * cbEase(u), Math.max(0.06, cbEase(u)), u < 0.5 ? '#ff9cae' : '#fff');
        if (!rm && pt < tb + 0.14) cbSpC(pt < tb + 0.07 ? 'd1' : 'd2', 184, 80);
      }
      if (pt >= 1.65 && pt < 1.74) cbSpC('d0', 184, fc[1]);
      const b = cbBallAt(pt); if (b) cbSpB(b[2], b[0], b[1]);
      if (pt >= 5.25 && pt < 5.85) {                                           // the click: stars fly out of the ball
        const u = (pt - 5.25) / 0.6; for (let k = 0; k < 6; k++) { const a = k * Math.PI / 3 + 0.3, r = 6 + 22 * cbOut(u); cbSpC(u < 0.5 ? 'st_m' : 'st_s', 184 + Math.cos(a) * r, 80 + Math.sin(a) * r * 0.8); }
      }
    } else if (!intro || X.landed) {
      if (intro && ft >= 0 && ft < 0.14 && !rm) cbSpr('foe', FOE_A[0], FOE_A[1], 1, '#fff'); else cbSpr('foe', FOE_A[0], FOE_A[1] + fb);
      if (intro && ft >= 0.1 && ft < 0.8 && !rm) cbGlint(FOE_A[0], FOE_A[1], (ft - 0.1) / 0.55);
      if (intro && ft >= 0 && ft < 1.5) cbSparkles(fc[0], fc[1], ft);
    } else cbSpr('foe', FOE_A[0] + fo, FOE_A[1], 1, '#1c1440');
    if (ph !== 'throw' || pt < 1.35 || X.hpBack >= 0) {                        // his box slides in, and out when the ball flies
      let hx = 8;
      if (ph === 'throw') hx = 8 - Math.round(cbEase((pt - 1.05) / 0.3) * 130);
      else if (intro) hx = X.hpIn < 0 ? -130 : 8 - Math.round((1 - cbOut((pt - X.hpIn) / 0.3)) * 130);
      if (X.hpBack >= 0) hx = 8 - Math.round((1 - cbOut((X.T - X.hpBack) / 0.3)) * 130);   // (a ball broken open: his box back)
      if (hx > -112) cbHpBox(hx, 10);
    }
    let ax = 132; if (intro) ax = X.ahp < 0 ? 262 : 132 + Math.round((1 - cbOut((pt - X.ahp) / 0.3)) * 130);      // the player's box slides in from the right
    if (ax < 256) cbAHpBox(ax, 100);
    cbTextBox(0, 144, 256, 48);
    if (ph === 'menu') {
      cbMsg(12, 158, '#2a1c4c'); const rs = cbRects(), M = CB_TX.menu[L];
      if (X.sub === 'bag') { cbPlate(rs[0], 1, CB_TX.ball[L] + X.balls, X.sel === 0); cbPlate(rs[1], 3, CB_TX.back[L], X.sel === 1); }
      else rs.forEach((r, i) => cbPlate(r, i, M[i], X.sel === i));
    } else cbMsg(12, X.msg && X.msg.lines.length > 1 ? 155 : 160, '#2a1c4c');
    if (!rm && intro && pt < 0.8) {                                            // the wipe: twelve slats slide off, left and right in turn
      g.fillStyle = '#0a0718';
      for (let i = 0; i < 12; i++) { const u = cbClamp((pt - i * 0.03) / 0.4, 0, 1), off = Math.round(256 * u * u); if (off < 256) g.fillRect(i % 2 ? off : -off, i * 16, 256, 16); }
    }
  }
  function cbDrawHeal() {
    const X = CBX, g = X.g, pt = X.pt, rm = X.rm;
    g.drawImage(X.S, 0, 144, 160, 112, 0, 0, 160, 112);
    for (let i = 0; i < 6; i++) {                                              // the six lamps over the sockets, lit one after the other
      const on = pt >= 1.0 + 0.22 * i, blink = !rm && pt >= 2.5 && pt < 2.65;
      g.fillStyle = on ? (blink ? '#fff' : '#ffe86a') : '#6a6290'; g.fillRect(on ? 34 + i * 18 : 35 + i * 18, 37, on ? 5 : 3, 3);
      if (on) { g.fillStyle = 'rgba(255,236,120,0.45)'; g.fillRect(33 + i * 18, 36, 7, 1); g.fillRect(33 + i * 18, 40, 7, 1); g.fillRect(33 + i * 18, 37, 1, 3); g.fillRect(39 + i * 18, 37, 1, 3); }
    }
    for (let s = 0; s < 2; s++) {                                              // both balls, in the first two sockets: his and the player's
      const t0 = 0.5 + 0.15 * s, bt = pt < t0 ? null : pt < t0 + 0.25 ? 20 + 26 * ((pt - t0) / 0.25) ** 2 : 46;
      if (bt != null) cbSpB(pt >= 2.5 && pt < 2.9 ? 'bg' : 'bt2', 36 + 18 * s, bt + 6);
    }
    if (!rm && pt >= 2.5 && pt < 3.4) [[-13, -9, 0], [13, -11, 0.12], [-9, 7, 0.24], [14, 5, 0.36], [30, -8, 0.2], [34, 6, 0.3]].forEach(([dx, dy, at]) => {       // a few stars as it ends
      const u = (pt - 2.5 - at) / 0.55; if (u > 0 && u < 1) cbSpC(['st_s', 'st_m', 'st_l', 'st_m', 'st_s'][Math.floor(u * 5)], 36 + dx, 44 + dy);
    });
    cbTextBox(0, 72, 160, 40);
    if (X.msg) cbMsg(10, 84, '#2a1c4c');
  }

  // ---- afterwards: his Pokédex entry, found only once he is caught: the Pokémon PC's app (PKPC: render it into el) ----
  function dexRender(el) {
    const en = cbLang(), box = document.createElement('div'); box.className = 'cb-dex';
    box.innerHTML = '<canvas width="80" height="80"></canvas><div class="cb-dex-id"></div><p class="cb-dex-txt"></p>';   // (DP's: its card beside it, its words under)
    const g = box.firstChild.getContext('2d'); g.imageSmoothingEnabled = false;
    const im = new Image(); im.onload = () => { const r = CBM.atlas.foe; g.drawImage(im, r[0], r[1], r[2], r[3], 0, 0, 80, 80); }; im.src = A_ + 'catch_battle.webp?v=2';
    const T = en ? ['No. 390 · CHIMCHAR ★', 'Type: FIRE · shiny', 'Height 0.5 m · Weight 6.2 kg', 'Caught in the rain, out of the cherry tree. The flame on its tail does not go out in a downpour.']
      : ['N°390 · OUISTICRAM ★', 'Type : FEU · chromatique', 'Taille 0,5 m · Poids 6,2 kg', 'Attrapé sous la pluie, dans le cerisier. La flamme de sa queue ne s\'éteint pas sous l\'averse.'];
    // all in DP's font (secrets-06): its number in pink, its type and size, its words in their box under it
    const d = box.children[1], k = PK.k, side = pkInner(el, Math.max(112, 80 * k) + 2 * Math.max(2, k) + Math.max(14, 12 * k));   // (beside its card)
    T.slice(0, 3).forEach((t, i) => d.appendChild(pkDP(t, i ? '#e9e3f5' : '#ff8ad1', side)));
    const tx = document.createElement('div'); tx.className = 'cb-dex-txt'; tx.appendChild(pkDP(T[3], '#ffffff', pkInner(el, 2 * Math.max(10, 8 * k) + 2 * Math.max(2, k))));
    box.replaceChild(tx, box.children[2]); el.appendChild(box); return box;
  }
  // ======== street.js 10724
  const PK = { el: null, cv: null, g: null, bar: null, bg: null, body: null, sr: null, F: null, tc: {}, on: false, ph: '', t: 0, hold: 0,
    sel: 0, msg: null, items: [], ok: [], cur: -1, k: 2, mw: 104, bw: 256, backW: 0, raf: 0, last: 0 };
  const PK_TX = { boot: ['Whimsi a allumé le PC.', 'Whimsi booted up the PC.'], off: ['SE DÉCONNECTER', 'LOG OFF'], back: ['RETOUR', 'BACK'],
    label: ['PC POKéMON', 'POKéMON PC'], none: ['???', '???'] };
  const pkL = () => (document.documentElement.lang === 'en' ? 1 : 0);
  const pkName = (a) => { const l = a && a.label; return String((l && (pkL() ? l.en || l.fr : l.fr || l.en)) || (a && a.id) || '?'); };
  const pkOk = (a) => { try { return !!(a && a.available && a.available()); } catch (e) { return false; } };
  const pkPt = (c, ev) => { const r = c.getBoundingClientRect(); return { x: (ev.clientX - r.left) * c.width / r.width, y: (ev.clientY - r.top) * c.height / r.height }; };
  function pkApps() { try { return PKPC && Array.isArray(PKPC.apps) ? PKPC.apps : []; } catch (e) { return []; } }
  function pkBuild() {
    if (PK.el) return;
    const el = document.createElement('div'); el.className = 'pk'; el.setAttribute('role', 'dialog'); el.setAttribute('aria-modal', 'true');
    el.innerHTML = '<div class="pk-frame"><canvas class="pk-scr" width="256" height="192" tabindex="0"></canvas><div class="pk-app">'
      + '<canvas class="pk-bar" width="256" height="16"></canvas><div class="pk-body" tabindex="-1"></div></div></div><p class="pk-sr" aria-live="polite"></p>';
    document.body.appendChild(el);
    Object.assign(PK, { el, cv: el.querySelector('.pk-scr'), bar: el.querySelector('.pk-bar'), body: el.querySelector('.pk-body'), sr: el.querySelector('.pk-sr') });
    PK.g = PK.cv.getContext('2d'); PK.bg = PK.bar.getContext('2d');
    const im = new Image(); im.onload = () => { PK.F = im; PK.tc = {}; if (PK.on && PK.ph === 'app') pkDrawBar(); }; im.src = A_ + 'catch_font.webp?v=1';
    PK.cv.addEventListener('click', (ev) => { ev.stopPropagation(); pkPress(pkPt(PK.cv, ev)); });
    PK.cv.addEventListener('pointermove', (ev) => { if (ev.pointerType === 'mouse') pkHover(pkPt(PK.cv, ev)); });
    PK.bar.addEventListener('click', (ev) => { ev.stopPropagation(); if (pkPt(PK.bar, ev).x >= PK.bar.width - PK.backW - 14) pkBack(); });
    el.addEventListener('click', (ev) => { ev.stopPropagation(); if (ev.target === el) pkClose(); });
    document.addEventListener('keydown', pkKey, true);
    window.addEventListener('resize', () => { if (PK.on) pkFit(); });
  }
  function pkFit() {                             // a whole number of DEVICE pixels per logical one, as the catch's panel; an app: wider on a phone
    const d = window.devicePixelRatio || 1, kd = Math.max(1, Math.min(Math.ceil(4 * d), Math.floor(Math.min(innerWidth * d * 0.92 / 256, innerHeight * d * 0.74 / 192))));
    PK.k = kd / d; PK.el.style.setProperty('--k', String(PK.k));
    PK.kt = Math.max(PK.k, Math.ceil(2 * d) / d); PK.el.style.setProperty('--kt', String(PK.kt));   // (DP's words in an app: 2 CSS px a DP px at the least)
    const bw = Math.max(256, Math.round(Math.min(innerWidth * 0.94, 520) / PK.k));
    PK.el.style.setProperty('--aw', (bw * PK.k) + 'px');
    const bwt = Math.round(bw * PK.k / PK.kt); if (PK.bar.width !== bwt) PK.bar.width = bwt;   // (its title bar at the words' scale)
    PK.bw = bw; if (PK.ph === 'app') pkDrawBar();
    if (PK.ph === 'app' && PK.rw && PK.rw !== bw * PK.k) pkRedo();   // (its words wrapped again to the new width)
  }
  function pkRedo() {                            // the open app laid out again (its scroll kept)
    const a = PK.items[PK.cur], b = PK.body; if (!a) return;
    const st = b.scrollTop; if (a.close) try { a.close(b); } catch (e) {}
    b.textContent = ''; try { a.render(b); } catch (e) { b.textContent = '…'; } b.scrollTop = st; PK.rw = PK.bw * PK.k;
  }
  function pkTint(col) {
    if (PK.tc[col]) return PK.tc[col];
    const c = document.createElement('canvas'); c.width = PK.F.width; c.height = PK.F.height; const q = c.getContext('2d');
    q.drawImage(PK.F, 0, 0); q.globalCompositeOperation = 'source-in'; q.fillStyle = col; q.fillRect(0, 0, c.width, c.height);
    return (PK.tc[col] = c);
  }
  // the few glyphs DP's atlas lacks, as pixels: [width, its pixels [x, y, w, h] from the capitals' top]; a few others as theirs
  const PK_XG = { '·': [1, [[0, 2, 1, 1]]], '—': [5, [[0, 2, 5, 1]]], '°': [3, [[0, 0, 3, 1], [0, 1, 1, 1], [2, 1, 1, 1], [0, 2, 3, 1]]] },
    PK_AS = { '✦': '★', '’': "'", 'Ç': 'C', '…': '.' };
  function pkGlyph(ch) { const M = CBM.font; ch = PK_AS[ch] || ch; if (PK_XG[ch]) return { x: PK_XG[ch] }; let i = M.order.indexOf(ch); if (i < 0) i = M.order.indexOf('?'); return { i, w: M.widths[i] }; }
  function pkW(s) { let w = 0; for (const ch of s.toUpperCase()) { const q = pkGlyph(ch); w += (q.x ? q.x[0] : q.w) + 1; } return Math.max(0, w - 1); }
  function pkText(g, s, x, y, col) {             // the catch's DP font (6 x 7 cells, caps 5 px high from row 2); y: the capitals' top
    const M = CBM.font, T = pkTint(col); let cx = Math.round(x); const cy = Math.round(y);
    for (const ch of s.toUpperCase()) {
      const q = pkGlyph(ch);
      if (q.x) { g.fillStyle = col; for (const r of q.x[1]) g.fillRect(cx + r[0], cy + r[1], r[2], r[3]); cx += q.x[0] + 1; continue; }
      g.drawImage(T, q.i * M.cell[0], 0, q.w, M.cell[1], cx, cy - 2, q.w, M.cell[1]); cx += q.w + 1;
    }
  }
  function pkWrap(s, maxW) {                     // words to lines of at most maxW DP px
    const out = []; let line = '';
    for (const word of s.split(' ')) { const t = line ? line + ' ' + word : word; if (line && pkW(t) > maxW) { out.push(line); line = word; } else line = t; }
    out.push(line); return out;
  }
  function pkLn(w, h) {                          // a line's canvas: w x h DP px, shown at --kt
    const c = document.createElement('canvas'); c.className = 'pk-ln'; c.width = Math.max(1, w); c.height = h;
    c.style.setProperty('--w', String(c.width)); c.style.setProperty('--h', String(h)); c.setAttribute('aria-hidden', 'true');
    const g = c.getContext('2d'); g.imageSmoothingEnabled = false; return [c, g];
  }
  function pkDP(s, col, maxW, cls) {             // DP's words in an app: wrapped to maxW DP px, a canvas a line; the words for a screen reader
    const box = document.createElement('div'); box.className = 'pk-dp' + (cls ? ' ' + cls : '');
    for (const ln of maxW ? pkWrap(s, maxW) : [s]) { const [c, g] = pkLn(pkW(ln) + 1, 8); if (PK.F) pkText(g, ln, 0, 2, col); box.appendChild(c); }
    const sr = document.createElement('span'); sr.className = 'pk-vh'; sr.textContent = s; box.appendChild(sr);
    return box;
  }
  function pkInner(el, pad) {                    // an app's room for a line, in DP px (its body's width, less pad CSS px)
    const w = (el && el.clientWidth) || PK.bw * PK.k; return Math.max(96, Math.floor((w - 32 - (pad || 0)) / (PK.kt || 2)));
  }
  function pkBox(g, x, y, w, h, fill, edge, line) {   // the catch's text box: its corners cut by a pixel, a light line inside
    g.fillStyle = edge; g.fillRect(x + 1, y, w - 2, h); g.fillRect(x, y + 1, w, h - 2); g.fillStyle = fill; g.fillRect(x + 1, y + 1, w - 2, h - 2);
    if (line) { g.fillStyle = line; g.fillRect(x + 2, y + 1, w - 4, 1); g.fillRect(x + 2, y + h - 2, w - 4, 1); g.fillRect(x + 1, y + 2, 1, h - 4); g.fillRect(x + w - 2, y + 2, 1, h - 4); }
  }
  function pkDisk(g, cx, cy, r, col) { g.fillStyle = col; for (let y = -r; y <= r; y++) { const w = Math.floor(Math.sqrt(r * r - y * y) + 0.5); g.fillRect(cx - w, cy + y, 2 * w + 1, 1); } }
  function pkScreen(g) {                         // the PC's screen: DP's blue in steps, faint scan lines, a big Poké Ball in its light
    for (let y = 0; y < 192; y += 4) { const u = y / 191; g.fillStyle = 'rgb(' + Math.round(166 - 40 * u) + ',' + Math.round(220 - 30 * u) + ',' + Math.round(250 - 14 * u) + ')'; g.fillRect(0, y, 256, 4); }
    g.globalAlpha = 0.1; pkDisk(g, 200, 70, 52, '#fff'); g.globalAlpha = 0.07; g.fillStyle = '#16507a'; g.fillRect(148, 67, 105, 7); pkDisk(g, 200, 70, 15, '#16507a');
    g.globalAlpha = 0.16; pkDisk(g, 200, 70, 10, '#fff'); g.globalAlpha = 1;
    g.fillStyle = 'rgba(20,70,130,0.06)'; for (let y = 1; y < 192; y += 2) g.fillRect(0, y, 256, 1);
  }
  function pkDraw() {
    const g = PK.g, L = pkL(); if (!PK.F) return;
    if (PK.ph === 'wipe') {                      // the screen comes on: a line, opening to the full height in four steps
      g.fillStyle = '#0a0718'; g.fillRect(0, 0, 256, 192);
      const h = Math.max(2, Math.round(Math.min(1, PK.t / 0.28) * 4) * 48);
      g.save(); g.beginPath(); g.rect(0, 96 - h / 2, 256, h); g.clip(); pkScreen(g); g.restore();
      return;
    }
    pkScreen(g); pkBox(g, 0, 144, 256, 48, '#f6f2fd', '#140e34', '#8a6bff');
    const m = PK.msg;
    if (m) { let n = Math.floor(m.t * 34); m.lines.forEach((ln, i) => { const part = ln.slice(0, Math.max(0, n)); n -= ln.length; if (part) pkText(g, part, 10, 157 + i * 11, '#2a1c4c'); }); }
    if (PK.ph !== 'menu') return;
    const n = PK.items.length + 1, w = PK.mw;
    pkBox(g, 8, 8, w, n * 16 + 8, '#f6f2fd', '#140e34', '#8a6bff');
    for (let i = 0; i < n; i++) {
      const y = 17 + i * 16, off = i === PK.items.length, ok = off || PK.ok[i];
      if (i === PK.sel) { g.fillStyle = '#e6defc'; g.fillRect(11, y - 4, w - 6, 13); pkText(g, '▶', 14, y, '#2a1c4c'); }
      pkText(g, off ? PK_TX.off[L] : ok ? pkName(PK.items[i]) : PK_TX.none[L], 24, y, ok ? '#2a1c4c' : '#a49cbe');
    }
  }
  function pkDrawBar() {                         // the app's title bar (DP's PC blue) and RETOUR
    const g = PK.bg, w = PK.bar.width, L = pkL(), a = PK.items[PK.cur]; if (!PK.F || !a) return;
    g.fillStyle = '#140e34'; g.fillRect(0, 0, w, 16); g.fillStyle = '#5b8fe0'; g.fillRect(0, 0, w, 15);
    g.fillStyle = '#8fbcf6'; g.fillRect(0, 0, w, 1); g.fillStyle = '#3a68b8'; g.fillRect(0, 13, w, 2);
    pkText(g, pkName(a), 9, 6, '#140e34'); pkText(g, pkName(a), 8, 5, '#fff');
    const bt = PK_TX.back[L]; PK.backW = cbW(bt) + 10;
    pkBox(g, w - PK.backW - 6, 2, PK.backW, 11, '#f6f2fd', '#140e34'); pkText(g, bt, w - PK.backW - 1, 5, '#2a1c4c');
  }
  function pkSay(s) { const lines = cbWrap(s, 236); PK.msg = { t: reduced ? 1e3 : 0, lines, n: lines.reduce((a, l) => a + l.length, 0) }; PK.sr.textContent = s; }
  function pkMenu() {
    const L = pkL(); PK.ph = 'menu'; PK.items = pkApps(); PK.ok = PK.items.map(pkOk); if (PK.msg) PK.msg.t = 1e3;
    PK.mw = Math.max(104, Math.max(cbW(PK_TX.off[L]), ...PK.items.map((a) => cbW(pkName(a)))) + 34);
    PK.sel = Math.min(PK.sel, PK.items.length);
  }
  function pkOpen() {
    if (PK.on) return; pkBuild();
    const L = pkL(); PK.on = true; PK.t = 0; PK.hold = 0; PK.sel = 0; PK.cur = -1; PK.items = pkApps(); PK.ok = PK.items.map(pkOk);
    PK.el.classList.remove('app'); PK.el.classList.add('on'); PK.el.setAttribute('aria-label', PK_TX.label[L]);
    pkFit(); pkSay(PK_TX.boot[L]);
    if (reduced) pkMenu(); else PK.ph = 'wipe';
    try { PK.cv.focus({ preventScroll: true }); } catch (e) { PK.cv.focus(); }
    PK.last = 0; cancelAnimationFrame(PK.raf); PK.raf = requestAnimationFrame(pkLoop);
  }
  function pkLoop(ts) {
    if (!PK.on) return;
    const dt = PK.last ? Math.min(0.05, (ts - PK.last) / 1000) : 0.016; PK.last = ts;
    PK.t += dt; if (PK.msg) PK.msg.t += dt;
    if (PK.ph === 'wipe' && PK.t > 0.3) { PK.ph = 'boot'; PK.t = 0; if (PK.msg) PK.msg.t = 0; }
    else if (PK.ph === 'boot' && PK.msg && PK.msg.t * 34 >= PK.msg.n && (PK.hold += dt) > 0.4) pkMenu();
    if (PK.ph !== 'app') pkDraw();
    PK.raf = requestAnimationFrame(pkLoop);
  }
  function pkHit(p) {                            // the menu's row under the pointer (its whole width, a little round)
    if (PK.ph !== 'menu') return -1;
    for (let i = 0; i <= PK.items.length; i++) { const y = 17 + i * 16; if (p.x >= 6 && p.x <= PK.mw + 10 && p.y >= y - 6 && p.y < y + 10) return i; }
    return -1;
  }
  function pkHover(p) { const i = pkHit(p); if (i >= 0 && i !== PK.sel) { PK.sel = i; } }
  function pkPress(p) {
    if (PK.ph === 'wipe') { PK.ph = 'boot'; PK.t = 0; if (PK.msg) PK.msg.t = 0; return; }
    if (PK.ph === 'boot') { if (PK.msg && PK.msg.t * 34 < PK.msg.n) PK.msg.t = PK.msg.n / 34; else pkMenu(); return; }
    if (PK.ph === 'menu') { const i = pkHit(p); if (i >= 0) { PK.sel = i; pkChoose(i); } }
  }
  function pkChoose(i) {
    if (i >= PK.items.length) { pkClose(); return; }
    if (!PK.ok[i]) return;
    const a = PK.items[i], b = PK.body; PK.ph = 'app'; PK.cur = i; PK.el.classList.add('app');
    b.textContent = ''; b.scrollTop = 0;
    PK.rw = 0; try { a.render(b); } catch (e) { b.textContent = '…'; }
    pkFit(); PK.rw = PK.bw * PK.k; pkDrawBar(); PK.sr.textContent = pkName(a);
    try { b.focus({ preventScroll: true }); } catch (e) { b.focus(); }
  }
  function pkEnd() {                             // an app leaving: its close(el) if it has one, its content cleared
    const a = PK.items[PK.cur]; if (a && a.close) try { a.close(PK.body); } catch (e) {}
    PK.body.textContent = ''; PK.cur = -1;
  }
  function pkBack() {
    if (PK.ph !== 'app') return;
    pkEnd(); PK.el.classList.remove('app'); pkMenu();
    try { PK.cv.focus({ preventScroll: true }); } catch (e) { PK.cv.focus(); }
  }
  function pkClose() {
    if (!PK.on) return;
    if (PK.ph === 'app') pkEnd();
    try { if (PK.el.contains(document.activeElement)) document.activeElement.blur(); } catch (e) {}
    PK.on = false; PK.ph = ''; cancelAnimationFrame(PK.raf); PK.el.classList.remove('on', 'app');
  }
  function pkKey(ev) {
    if (!PK.on) return;
    const k = (ev.key || '').toLowerCase(), tg = ev.target, typing = !!tg && (tg.isContentEditable || /^(input|textarea|select)$/i.test(tg.tagName || ''));
    if (typing && k !== 'escape') return;
    let used = true;
    if (k === 'escape' || k === 'x' || k === 'backspace') { if (PK.ph === 'app') pkBack(); else if (PK.ph === 'menu') pkClose(); else pkMenu(); }
    else if (PK.ph === 'app') used = false;      // (the app's own keys: its scrolling, its buttons)
    else if (k === 'enter' || k === ' ' || k === 'z') { if (PK.ph === 'menu') pkChoose(PK.sel); else pkPress({ x: -1, y: -1 }); }
    else if (PK.ph === 'menu' && (k === 'arrowup' || k === 'arrowdown' || k === 'w' || k === 's')) {
      const n = PK.items.length + 1, s = PK.sel; PK.sel = (s + (k === 'arrowup' || k === 'w' ? n - 1 : 1)) % n;
    } else used = false;
    if (used) { ev.preventDefault(); ev.stopPropagation(); }
  }
  const nSmooth = (a, b, x) => { const u = Math.max(0, Math.min(1, (x - a) / (b - a))); return u * u * (3 - 2 * u); };
  function nightState(h, S) {                    // the state at hour h (0-24), e: hours since noon (9 = 21 h, 14 = 2 h)
    const e = (h + 12) % 24;
    S.n = nSmooth(9, 14, e) * (1 - nSmooth(16.5, 18.5, e));                  // deepening 21 h -> 2 h, held, lifting 4:30 -> 6:30
    S.b = nSmooth(16.5, 18.5, e) * (1 - nSmooth(19.5, 20.5, e)) * (1 + 0.6 * CLOCK.push);   // the blue hour 4:30 -> 6:30, to 7:30; the day shows the dusk
    return S;
  }
  const localHour = () => { const d = new Date(); return d.getHours() + d.getMinutes() / 60 + d.getSeconds() / 3600; };
  // ======== street.js 11545
  const R6T = {
    fr: { title: 'CAMÉRAS', close: 'Fermer', prev: 'caméra précédente', next: 'caméra suivante', cam: 'caméra',
      live: 'vue en direct : ', lost: 'SIGNAL PERDU', rec: 'REC', ir: 'IR', batt: 'BATT', kb: 'Caméras de la rue',
      names: ['ARCHE 1', 'ARCHE 2', 'EN FACE', 'RAMEN', 'ARCHE 3', 'ARCHE 4', 'ARCHE PTZ'],   // (each camera named by its mount)
      said: ["l'arche, le carrefour", "l'arche, le bout de la rue", "la façade d'en face, l'échoppe de ramen", "l'échoppe de ramen, les boutiques d'en face", "l'arche, le Centre Pokémon", "l'arche, le Fuji", "caméra 7, l'arche, PTZ : suivi du drone"], wait: 'PTZ : pas de drone dans la rue', rect: 'VUE REDRESSÉE' },
    en: { title: 'CAMERAS', close: 'Close', prev: 'previous camera', next: 'next camera', cam: 'camera',
      live: 'live view: ', lost: 'SIGNAL LOST', rec: 'REC', ir: 'IR', batt: 'BATT', kb: 'Street cameras',
      names: ['ARCH 1', 'ARCH 2', 'OPPOSITE', 'RAMEN', 'ARCH 3', 'ARCH 4', 'ARCH PTZ'],
      said: ['the arch, the crossing', "the arch, the street's far end", 'across the street, the ramen stall', 'the ramen stall, the shops across', 'the arch, the Pokémon Center', 'the arch, Mount Fuji', 'camera 7, the arch, PTZ: tracking the drone'], wait: 'PTZ: no drone in the street', rect: 'RECTIFIED VIEW' } };
  const r6T = () => R6T[document.documentElement.lang === 'en' ? 'en' : 'fr'];
  // ======== street.js 11873
  const R6M = { open: false, cam: 0, rt: null, cv: null, g: null, src: null, sg: null, buf: null, img: null, cam6: null, sw: 0, prev: null,
    track: [0, 0], lost: -1, noise: [], vig: null, scan: null, W: 0, H: 0, k: 3, tick: 0, clock: 0, acc: 0, dpr: 1, wrt: null, hist: false };
  const r6m = document.createElement('div'); r6m.className = 'pc r6m'; r6m.setAttribute('role', 'dialog'); r6m.setAttribute('aria-modal', 'true'); r6m.setAttribute('aria-labelledby', 'r6m-title');
  r6m.innerHTML = '<div class="pc-win r6m-win"><div class="pc-bar"><span class="r6m-title" id="r6m-title"></span><button class="pc-x" type="button">×</button></div>'
    + '<div class="r6m-box"><div class="r6m-bez"><div class="r6m-scr"><canvas role="img"></canvas><div class="r6m-glass"></div><div class="r6m-osd" aria-hidden="true">'
    + '<span class="r6m-tl"><b class="r6m-no"></b> <b class="r6m-nm"></b></span><span class="r6m-tr r6m-rec"><i></i>REC</span>'
    + '<span class="r6m-bl r6m-time"><span class="r6m-date"></span><span class="r6m-hms"></span></span><span class="r6m-br r6m-mode" hidden></span><span class="r6m-mid" hidden></span></div></div></div>'
    + '<div class="r6m-ctl"><button type="button" class="r6m-prev"></button><div class="r6m-list"></div><button type="button" class="r6m-next"></button></div>'
    + '<p class="r6m-sr" aria-live="polite"></p></div></div>';
  document.body.appendChild(r6m);
  const r6q = (s) => r6m.querySelector(s), r6Btn = [];
  for (let i = 0; i < 7; i++) {
    const b = document.createElement('button'); b.type = 'button'; b.textContent = i < 6 ? String(i + 1) : '7 PTZ';
    b.addEventListener('click', () => r6Go(i)); r6q('.r6m-list').appendChild(b); r6Btn.push(b);
  }
  function r6Lang() {
    const T = r6T();
    r6q('.r6m-title').textContent = T.title; r6q('.pc-x').setAttribute('aria-label', T.close);
    r6q('.r6m-prev').setAttribute('aria-label', T.prev); r6q('.r6m-next').setAttribute('aria-label', T.next);
    r6Btn.forEach((b, i) => b.setAttribute('aria-label', i < 6 ? T.cam + ' ' + (i + 1) + ' : ' + T.said[i] : T.said[i]));
    r6Kb.textContent = T.kb;
    if (R6M.open) r6Osd(true);
  }
  function r6DroneKey(on) {                      // the drone's key: always there (no reflow), dim and off while the drone is away
    const b = r6Btn[6]; if (b.disabled === !on) return;
    b.title = on ? '' : r6T().wait; b.setAttribute('aria-label', on ? r6T().said[6] : r6T().wait);   // (why it is off: no drone in the street)
    if (!on && document.activeElement === b) r6Btn[0].focus({ preventScroll: true });   // (the focus never falls out of the dialog)
    b.disabled = !on;
  }
  const r6Kb = document.createElement('button'); r6Kb.type = 'button'; r6Kb.className = 'r6-kb'; r6Kb.hidden = true;   // (a keyboard's way in)
  r6Kb.addEventListener('click', () => r6Open(R6M.cam < 6 ? R6M.cam : 0, true)); hero.appendChild(r6Kb); r6Kb.hidden = false;
  r6Lang(); new MutationObserver(r6Lang).observe(document.documentElement, { attributes: true, attributeFilter: ['lang'] });
  function r6Fit() {                             // the canvas at the screen's own device pixels (its layout size: not the window's pop-in scale)
    const sc = r6q('.r6m-scr'), dpr = Math.min(3, window.devicePixelRatio || 1); R6M.dpr = dpr;
    const W = Math.max(64, Math.round(sc.clientWidth * dpr)), H = Math.max(48, Math.round(sc.clientHeight * dpr));
    if (W !== R6M.W || H !== R6M.H) { R6M.W = R6M.cv.width = W; R6M.H = R6M.cv.height = H; R6M.vig = null; R6M.scan = null; }
  }
  function r6Build() {
    if (R6M.cv) return;
    R6M.cv = r6q('canvas'); R6M.g = R6M.cv.getContext('2d');
    R6M.src = document.createElement('canvas'); R6M.sg = R6M.src.getContext('2d');
    R6M.rt = new THREE.WebGLRenderTarget(16, 16, { minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter, stencilBuffer: false });
    R6M.cam6 = new THREE.OrthographicCamera(0, 1, 0, -1, -10, 10);
    let seed = 7; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
    for (let k = 0; k < 4; k++) {                  // the feed's grain: four frames of it, a light speckle
      const c = document.createElement('canvas'); c.width = 160; c.height = 120; const g = c.getContext('2d'), im = g.createImageData(160, 120);
      for (let i = 0; i < im.data.length; i += 4) { const v = rnd() * 255; im.data[i] = im.data[i + 1] = im.data[i + 2] = v; im.data[i + 3] = 22 + rnd() * 26; }
      g.putImageData(im, 0, 0); R6M.noise.push(c);
    }
  }
  // ======== street.js 11994
  function r6Paint(t) {                          // the screen: the feed (k device px a scene px), its grain, the switch's static, scanlines, vignette
    const g = R6M.g, W = R6M.W, H = R6M.H, k = R6M.k;
    g.imageSmoothingEnabled = false; g.globalAlpha = 1; g.globalCompositeOperation = 'source-over';
    const sw = R6M.sw > 0 || R6M.lost >= 0;
    if (R6M.lost < 0) g.drawImage(R6M.src, 0, 0, R6M.src.width * R6M.ks, R6M.src.height * R6M.ks);   // (a switch: the new camera's picture under its static, with its name)
    else { g.fillStyle = '#000'; g.fillRect(0, 0, W, H); }   // (the signal lost: static on black)
    g.globalAlpha = sw ? 1 : 0.5; g.drawImage(R6M.noise[reduced ? 0 : (R6M.tick++ & 3)], 0, 0, R6M.src.width, R6M.src.height, 0, 0, R6M.src.width * R6M.ks, R6M.src.height * R6M.ks);   // (its grain at the sensor's px)
    if (sw) { g.globalAlpha = 0.55; g.fillStyle = '#000'; g.fillRect(0, 0, W, H); for (let i = 0; i < 5; i++) { g.globalAlpha = 0.25; g.fillStyle = '#fff'; g.fillRect(0, Math.random() * H, W, 2 + Math.random() * H * 0.04); } }
    g.globalAlpha = 1;
    if (!reduced && !sw) { const yb = ((t / 7) % 1) * (H * 1.4) - H * 0.2; const gr = g.createLinearGradient(0, yb - H * 0.08, 0, yb + H * 0.08); gr.addColorStop(0, 'rgba(255,255,255,0)'); gr.addColorStop(0.5, 'rgba(255,255,255,0.035)'); gr.addColorStop(1, 'rgba(255,255,255,0)'); g.fillStyle = gr; g.fillRect(0, yb - H * 0.08, W, H * 0.16); }
    if (!R6M.scan) { const c = document.createElement('canvas'); c.width = 1; c.height = 3; const cg = c.getContext('2d'); cg.fillStyle = 'rgba(0,0,0,0.3)'; cg.fillRect(0, 2, 1, 1); R6M.scan = g.createPattern(c, 'repeat'); }
    g.fillStyle = R6M.scan; g.fillRect(0, 0, W, H);
    if (!R6M.vig) { const c = document.createElement('canvas'); c.width = W; c.height = H; const cg = c.getContext('2d'), gr = cg.createRadialGradient(W / 2, H / 2, Math.min(W, H) * 0.35, W / 2, H / 2, Math.hypot(W, H) / 2); gr.addColorStop(0, 'rgba(0,0,0,0)'); gr.addColorStop(1, 'rgba(0,0,0,0.6)'); cg.fillStyle = gr; cg.fillRect(0, 0, W, H); R6M.vig = c; }
    g.drawImage(R6M.vig, 0, 0);
    if (R6M.cam === 6 && DRN.on && !sw) {          // the drone tracked: pixel corners round it, its tag
      const u = Math.max(2, Math.round(2 * R6M.dpr)), wd = DRN.w, x0 = Math.round((DRN.gx - 0.7 * wd - R6M.at[0]) * k), y0 = Math.round((DRN.gy - 0.95 * wd - R6M.at[1]) * k);
      const x1 = Math.round((DRN.gx + 0.7 * wd - R6M.at[0]) * k), y1 = Math.round((DRN.gy + 2 - R6M.at[1]) * k), L = 4 * u;
      g.fillStyle = '#b8ffd0';
      for (const [cx, cy, sx, sy] of [[x0, y0, 1, 1], [x1, y0, -1, 1], [x0, y1, 1, -1], [x1, y1, -1, -1]]) {
        g.fillRect(sx > 0 ? cx : cx - L, sy > 0 ? cy : cy - u, L, u); g.fillRect(sx > 0 ? cx : cx - u, sy > 0 ? cy : cy - L, u, L);
      }
      g.font = Math.round(16 * R6M.dpr) + 'px Silkscreen, monospace'; g.textBaseline = 'bottom';
      const tw = Math.ceil(g.measureText('TRK').width), th = Math.round(16 * R6M.dpr), cr = R6M.cv.getBoundingClientRect(), sk = W / Math.max(1, cr.width), osd = [];
      for (const e of r6m.querySelectorAll('.r6m-osd > span')) { if (e.hidden) continue; const r = e.getBoundingClientRect(); if (r.width) osd.push([(r.left - cr.left) * sk - u, (r.top - cr.top) * sk - u, (r.right - cr.left) * sk + u, (r.bottom - cr.top) * sk + u]); }
      const clear = (x, y) => x >= 0 && x + tw <= W && y - th >= 0 && y <= H && osd.every((b) => x + tw < b[0] || x > b[2] || y < b[1] || y - th > b[3]);
      const at = [[x0, y0 - u], [x0, y1 + th + u], [x1 - tw, y0 - u], [x1 - tw, y1 + th + u], [x1 + 2 * u, y0 + th], [x0 - tw - 2 * u, y0 + th]].find(([x, y]) => clear(x, y));   // (its tag: above its box, else below, else beside: never over the camera's own text)
      if (at) g.fillText('TRK', at[0], at[1]);
    }
  }
  function r6Osd(full) {                         // the camera's number and name, the date, the street's hour, REC, the mode
    const T = r6T(), i = R6M.cam, h = (((reduced && CLOCK.live ? localHour() : CLOCK.h) % 24) + 24) % 24, s = Math.floor(h * 3600), now = new Date();
    const p2 = (n) => String(n).padStart(2, '0');
    const sd = new Date(now.getFullYear(), 3, 2);   // (the street's own day: early April, the cherries in bloom; as a Japanese recorder stamps it)
    r6q('.r6m-date').textContent = sd.getFullYear() + '/04/02(' + '日月火水木金土'[sd.getDay()] + ') ';
    r6q('.r6m-hms').textContent = p2(Math.floor(s / 3600)) + ':' + p2(Math.floor(s / 60) % 60) + ':' + p2(s % 60);
    const md = R6C.bat > 0.5 ? T.batt : r6IR() > 0.5 ? T.ir : '', me = r6q('.r6m-mode'); me.textContent = md; me.hidden = !md;
    if (!full) return;
    r6q('.r6m-no').textContent = 'CAM ' + p2(i + 1); r6q('.r6m-nm').textContent = T.names[i] + (i < 6 && !Array.isArray(R6CAMS[i]) ? '\n' + T.rect : '');   // (a facade's plane, de-warped: said so)
    const mid = r6q('.r6m-mid'); mid.hidden = R6M.lost < 0; mid.textContent = T.lost;
    R6M.cv.setAttribute('aria-label', T.live + T.said[i]);
    r6Btn.forEach((b, n) => b.setAttribute('aria-pressed', String(n === i)));
    r6DroneKey(DRN.on || i === 6);
  }
  // ======== street.js 12046
  function r6Say() { const T = r6T(), i = R6M.cam; r6q('.r6m-sr').textContent = i < 6 ? T.cam + ' ' + (i + 1) + ' : ' + T.said[i] : T.said[i]; }
  function r6Go(i) {                             // to camera i (6: the track), with the switch's static
    if (i === 6 && !DRN.on) return;
    if (i === 6) { R6M.track[0] = DRN.gx - 66; R6M.track[1] = DRN.gy - 0.45 * DRN.w - 49.5; }
    R6M.cam = i; R6M.lost = -1; R6M.sw = reduced ? 0 : 0.22; r6Osd(true); r6Say();
    if (R6M.open) r6Feed(reduced ? 0 : t);       // (its picture now, with its name: never the old one under the new name)
  }
  function r6Step(d) { const n = DRN.on ? 7 : 6; r6Go(((R6M.cam + d) % n + n) % n); }
  function r6Lost() { if (!R6M.open) return; R6M.lost = 0; r6Osd(true); if (reduced) { R6M.lost = -1; r6Go(0); } }
  function r6Open(i, kb) {
    r6Build(); r6Lang();
    R6M.prev = document.activeElement; R6M.open = true; R6M.lost = -1; R6M.acc = 1;
    r6m.classList.add('on'); showSlab(null, false); r6Fit();
    if (!R6M.hist) try { history.pushState({ r6: 1 }, ''); R6M.hist = true; } catch (e) {}   // (a phone's Back: closes it)
    r6Go(i); R6M.sw = reduced ? 0 : 0.3;
    if (kb) r6q('.pc-x').focus({ preventScroll: true });   // (from the keyboard: on its close key; from a finger or a mouse: the window
    else { const w = r6q('.r6m-win'); w.tabIndex = -1; w.focus({ preventScroll: true }); }   // itself, no ring on a key nobody chose)
    clearInterval(R6M.clock);
    if (reduced) { r6Feed(0); r6Osd(false); R6M.clock = setInterval(() => r6Osd(false), 1000); }
    else if (!visible) { r6Feed(0); r6Osd(false); }   // (the street scrolled away: one still picture)
  }
  function r6Close(back) {
    if (!R6M.open) return;
    R6M.open = false; clearInterval(R6M.clock); r6m.classList.remove('on');
    if (R6M.hist) { R6M.hist = false; if (back !== true) try { history.back(); } catch (e) {} }
    const p = R6M.prev; if (p && p.focus && p !== document.body && document.contains(p)) try { p.focus({ preventScroll: true }); } catch (e) {}
  }
  window.addEventListener('popstate', () => { if (R6M.open) { R6M.hist = false; r6Close(true); } });
  r6m.addEventListener('touchmove', (ev) => { if (ev.cancelable) ev.preventDefault(); }, { passive: false });   // (the page under it stays put)
  r6m.addEventListener('wheel', (ev) => ev.preventDefault(), { passive: false });
  r6q('.pc-x').addEventListener('click', () => r6Close());
  r6q('.r6m-prev').addEventListener('click', () => r6Step(-1)); r6q('.r6m-next').addEventListener('click', () => r6Step(1));
  r6m.addEventListener('click', (ev) => { if (ev.target === r6m) r6Close(); });
  document.addEventListener('keydown', (ev) => {
    if (!R6M.open) return;
    if (ev.key === 'Escape') { r6Close(); ev.preventDefault(); ev.stopPropagation(); }
    else if (ev.key === 'ArrowLeft' || ev.key === 'ArrowRight') { r6Step(ev.key === 'ArrowLeft' ? -1 : 1); ev.preventDefault(); ev.stopPropagation(); }
  }, true);
  (function () {                                 // a swipe across the screen: the next or the previous camera
    const sc = r6q('.r6m-scr'); let p0 = null;
    sc.addEventListener('pointerdown', (ev) => { p0 = [ev.clientX, ev.clientY, ev.pointerId]; });
    sc.addEventListener('pointerup', (ev) => { if (!p0 || ev.pointerId !== p0[2]) return; const dx = ev.clientX - p0[0], dy = ev.clientY - p0[1]; p0 = null; if (Math.abs(dx) > 36 && Math.abs(dx) > 1.5 * Math.abs(dy)) r6Step(dx < 0 ? 1 : -1); });
    sc.addEventListener('pointercancel', () => { p0 = null; });
  })();
  window.addEventListener('resize', () => { if (R6M.open) { r6Fit(); if (reduced) r6Feed(0); } });
  // ======== street.js 12459
  E33.tip = document.createElement('div'); E33.tip.className = 'slab-tip e33-tip'; E33.tip.setAttribute('aria-hidden', 'true');   // the same: a pointer's hint, read by no screen reader (and never an empty tooltip)
  Object.assign(E33.tip.style, { fontFamily: 'var(--pixel)', fontSize: '11px', lineHeight: '1.4', color: 'var(--paper)', padding: '7px 11px', whiteSpace: 'nowrap', letterSpacing: '0.05em' });
  hero.appendChild(E33.tip);
  function e33Tip(ev, on) {
    E33.tipOn = on; E33.tip.classList.toggle('on', on);
    if (!on) return;
    E33.tip.textContent = txl('« Pour ceux qui viendront après »', '“For those who come after”');
    const r = hero.getBoundingClientRect(), w = E33.tip.offsetWidth || 220, h = E33.tip.offsetHeight || 30;
    E33.tip.style.left = Math.max(8, Math.min(ev.clientX - r.left - w / 2, r.width - w - 8)) + 'px';
    E33.tip.style.top = Math.max(8, Math.min(ev.clientY - r.top - h - 14, r.height - h - 8)) + 'px';
  }
  // ======== street.js 5084
  const eePlate = document.createElement('div'); eePlate.className = 'ee-plate'; eePlate.setAttribute('role', 'status'); eePlate.style.visibility = 'hidden';
  eePlate.innerHTML = '<i>11</i><span><b>EASTER EGG COMPLETE</b><small>16 · 03 · 2003</small></span>'; hero.appendChild(eePlate);
  const plateOff = () => { clearTimeout(plateOff.t); eePlate.style.visibility = 'hidden'; };
  eePlate.addEventListener('animationend', (e) => { if (e.target === eePlate) plateOff(); });
  function showPlate() {
    clearTimeout(plateOff.t); eePlate.classList.remove('on'); eePlate.style.visibility = ''; void eePlate.offsetWidth; eePlate.classList.add('on');
    if (getComputedStyle(eePlate).animationName === 'none') plateOff.t = setTimeout(plateOff, 4800);
  }

  tzHud();
  // the street's frame: what the windows left running in it
  let acc = 0;
  function step(dt) {
    t += dt; arcS.t += dt;
    if (FWK.want) fwkTry();
    if (FWK.active) {
      FWK.t += dt;
      while (FWK.queue.length && FWK.queue[0].at <= FWK.t) launchBurst(FWK.queue.shift());
      for (const b of FWK.bursts) stepBurst(b, dt);
      FWK.bursts = FWK.bursts.filter((b) => !b.done);
      if (!FWK.queue.length && !FWK.bursts.length) { FWK.active = false; STAGE.done('fwk'); }
    }
    if (PW.shell) stepShell(dt);
    if (ZG.drink >= 0) tzDrink(dt);
    if (FZ.boot >= 0) { FZ.boot += dt; if (FZ.boot > 0.9 && FZ.state === 'boot') { FZ.state = 'live'; FZ.live = arcS.t; } if (FZ.boot > H.boot.until) FZ.boot = -1; }
    if (R6M.open && !reduced) {
      if (R6M.sw > 0) R6M.sw -= dt;
      if ((acc += dt) >= 1 / 12) { acc = 0; r6Feed(t); r6Osd(false); }
    }
  }
  return { step, lsGet, lsSet, FZ, FWK, PW, ZG, SC, MARS, R6M, CBX, PK, SWB, STARS, BOOT_Q, found: () => found, eleven: () => eleven, foundSecret, paintSecrets, showPlate, secList, secBtn, openScope, closeScope, startFireworks, startOM, omStatic, launchShell,
    drawFuseScreen, drawBoot, arcPlay, openFuse, closeFuse, showSlab, slabReady: () => slabOK, openPC, closePC, openValo, openTerminal, openDocs, openSecret, cbOpen, cbClose, pkOpen, pkClose, r6Open, r6Close, r6Go, e33Tip, E33, swOpen, userHour, treeGust, treeTables, TREE, CBM, PERKS, tzSoda, tzHud, tzOff, txl, secModal, nightRed };
};
