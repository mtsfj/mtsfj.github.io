/* The screens, the signs and the lights of the 3D street, playing what the painted street plays: screens.json and its sheets
   (tools/world/screens_export.py writes them, its 'web' field tells the rules), in a three.js r128 page.

   Put this file, screens.json and the sheets in one folder, and after the viewer:  <script src="screens/screens_web.js"></script>
   It waits for window.viewer ('viewer-ready') and takes its scene; another page calls streetScreens.start(scene). Every object whose
   name an entry of screens.json knows is plugged: a screen_* (one flat quad, UV 0..1) gets its picture, a light_* or a sign keeps its
   own colour and takes the site's curve. Nothing else is touched, a name nobody knows neither.
   What it costs: one texture a sheet, shared by all the screens that show it, one byte a pixel and a little palette (the big sheets
   have fewer than 256 colours); a sheet is fetched when something shows it. A change of picture is two numbers sent to the card;
   24 looks a second at most; nothing at all while the page is hidden. No motion wanted: each screen still, on its first picture.
   ?hour=22.5 the street's hour (?hour=live the visitor's; 14 else, as the baked light); ?seed=3 the same draws each time.
   streetScreens: ready (a promise), names, hour, show(name, clip, k) holds a picture, show(name) lets go, stop(). */
(function () {
  'use strict';
  const BASE = ((document.currentScript || {}).src || 'screens/').replace(/[^/]*$/, ''), Q = new URLSearchParams(location.search);
  const calm = matchMedia('(prefers-reduced-motion: reduce)').matches, HZ = 24, DARK = 0.15;      // (DARK: what one sees of a sign that is out)
  let T, J, hour = 14, clock = 0, due = 0, last = 0, raf = 0, seed = Q.has('seed') ? +Q.get('seed') | 0 : null;
  const plugged = {}, screens = [], lights = [], sheets = {}, seeds = {};

  // ---- chance, the hours
  function rnd() {
    if (seed === null) return Math.random();
    seed = (seed + 0x6D2B79F5) | 0; let t = Math.imul(seed ^ (seed >>> 15), 1 | seed); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  }
  const between = ([a, b]) => a + (b - a) * rnd(), pick = (L) => L[Math.floor(rnd() * L.length)], frac = (x) => x - Math.floor(x), smooth = (v) => (v = Math.min(1, Math.max(0, v))) * v * (3 - 2 * v);
  const number = (s, i) => (Array.isArray(s) ? s[Math.min(i, s.length - 1)] : typeof s === 'number' ? s : (seeds[s] = seeds[s] === undefined ? rnd() * 100 : seeds[s]));
  function open(name) {                          // openK: 0 shut .. 1 open, six minutes of ease at each end
    const [a, b] = J.hours[name]; if (b - a >= 24) return 1;
    return Math.max(...[hour, hour + 24].map((h) => Math.min(smooth((h - a) / 0.1), 1 - smooth((h - b + 0.1) / 0.1))));
  }

  // ---- the site's curves (street.js's own, a kind each): made for one light, then asked (t, dt) -> its level, or one a channel
  const stut = (t, s, slot, p) => frac(Math.sin(s * 12.9898 + Math.floor(t / slot) * 78.233) * 43758.5453) < p;
  const shimmer = (t, s) => 0.965 + 0.035 * Math.sin(29 * t + s) * Math.sin(7.3 * t);
  const KIND = {
    life(c, i) { const s = number(c.seed, i), r1 = 0.23 + 0.41 * frac(s * 0.618), r2 = 0.97 + 0.83 * frac(s * 0.382); return (t) => 1 - c.a * (0.5 + 0.3 * Math.sin(t * r1 + s * 7.13) + 0.2 * Math.sin(t * r2 + s * 3.71)); },
    stutter(c, i) { const s = number(c.seed, i); let next = between(c.first), on = 0; return (t, dt) => { if ((next -= dt) < 0 && on <= 0) { on = between(c.last); next = between(c.every); } return on > 0 && (on -= dt, stut(t, s, c.slot, c.p)) ? c.low : 1; }; },
    dips(c) { let next = between(c.every), u = 1e9; return (t, dt) => { u += dt; if ((next -= dt) < 0) { next = between(c.every); u = 0; } const k = Math.floor(u / c.step); return k < c.steps.length ? c.steps[k] : 1; }; },
    steps(c) { let v = c.first, d = between(c.hold0); return (t, dt) => { if ((d -= dt) < 0) { v = Math.floor(rnd() * c.levels.length); d = between(c.hold); } return c.levels[v]; }; },
    blink(c) { let b = 0, s = 1; const lo = Math.sqrt(c.low); return (t, dt) => { for (let n = Math.max(1, Math.round(dt * 60)), h = dt / n; n--;) { if ((b -= h) < -between(c.every)) b = between(c.last); const g = b > 0 ? lo : 1; s += (g - s) * Math.min(1, h * (g > s ? c.up : c.down)); } return s * s; }; },
    chase(c, i, n) { return (t) => (Math.floor(t / c.step + 1e-6) % n === i % n ? 1 : c.low); },
    tube(c) { let next = between(c.first), on = 0, d = 0, v = 1; return (t, dt) => { if ((next -= dt) < 0 && on <= 0) { on = between(c.last); next = between(c.every); d = 0; } if (on <= 0) return 1; on -= dt; if ((d -= dt) <= 0) { d = between(c.hold); v = v < 1 || rnd() < c.back ? 1 : between(c.low); } return v; }; },
    breath(c, i) { const s = number(c.seed + i, i) * 0.063, w = between(c.w); return (t) => 0.955 + 0.045 * Math.sin(t * w + s) * (0.7 + 0.3 * Math.sin(t * 0.37 + 2 * s)); },
    tv(c) {
      let d = 0, l = 1, tone = [1, 1, 1], f = 0.8; const s = rnd() * 100, now = [1, 1, 1];
      return (t, dt) => {
        if ((d -= dt) < 0) { d = between(c.shot); l = c.dark && rnd() < c.dark.p ? between(c.dark.level) : between(c.level); let r = rnd(); tone = (c.tones.find(([p]) => (r -= p) < 0) || c.tones[0])[1]; }
        f += (l * shimmer(t, s) - f) * Math.min(1, dt * c.ease); return now.map((v, k) => f * (now[k] = v + (tone[k] - v) * Math.min(1, dt * 10)));
      };
    },
    film(c) {                                    // (the picture x (1 + f x tint))
      const on = rnd() < c.share, q = on ? c.film : c.calm, life = KIND.life(c.calm.life, 0), now = [1, 1, 1]; let d = 0, l = 0, cool = false, f = 0;
      return (t, dt) => { if ((d -= dt) < 0) { d = between(q.every); l = between(q.level); cool = on && rnd() < c.film.cool; } f += (l * (on ? shimmer(t, 0) : life(t)) - f) * Math.min(1, dt * q.ease); return now.map((v, k) => 1 + f * (now[k] = v + ((cool ? c.film.tint[k] : 1) - v) * Math.min(1, dt * 10))); };
    },
    heal(c, i) { const H = seeds.heal = seeds.heal || { next: between(c.first), u: 1e9, t: -1 }; return (t, dt) => { if (t !== H.t) { H.t = t; H.u += dt; if ((H.next -= dt) < 0) { H.u = 0; H.next = 12 * c.step + between(c.every); } } const k = Math.floor(H.u / c.step); return k < 6 ? +(k >= i) : +(k < 12 && k % 2 === 0); }; },
    beacon(c, i) { return (t) => { const u = frac((t + c.phase[i % c.phase.length]) / c.period); return c.peak * (u < c.rise ? smooth(u / c.rise) : u < c.hold ? 1 : u < c.out ? 1 - smooth((u - c.hold) / (c.out - c.hold)) : 0); }; },
    beat(c) { return (t) => (t % c.period < c.on ? 1 : c.low); }
  };
  function level(curve, i, n) {                  // a list of curves, multiplied
    const L = (curve || []).flatMap((c) => (typeof c === 'string' ? J.pictures[c.slice(8)].level || [] : [c])).map((c) => KIND[c.kind](c, i || 0, n || 3));
    return (t, dt, out) => { out[0] = out[1] = out[2] = 1; if (!calm) for (const f of L) { const v = f(t, dt); for (let k = 0; k < 3; k++) out[k] *= v.length ? v[k] : v; } return out; };
  }

  // ---- a sheet: its texture, its palette when it is a big one (null: its colours are in the texture), made once
  function plain(t) { t.magFilter = t.minFilter = T.NearestFilter; t.generateMipmaps = false; t.flipY = false; t.needsUpdate = true; return t; }
  async function indexed(im, w, h) {             // band by band, 8 ms at a time, so the page keeps moving; more than 256 colours: null
    const N = 128, cv = document.createElement('canvas'); cv.width = w; cv.height = N; const g = cv.getContext('2d', { willReadFrequently: true }), out = new Uint8Array(w * h), ids = new Map(), pal = new Uint8Array(1024);
    let from = performance.now();
    for (let y = 0; y < h; y += N) {
      const n = Math.min(N, h - y); g.drawImage(im, 0, y, w, n, 0, 0, w, n); const d = new Uint32Array(g.getImageData(0, 0, w, n).data.buffer);
      for (let i = 0, o = y * w, was = -1, id = 0; i < d.length; i++) {
        const c = d[i];
        if (c !== was) { was = c; id = ids.get(c); if (id === undefined) { if (ids.size === 256) return null; ids.set(c, id = ids.size); new Uint32Array(pal.buffer)[id] = c; } }
        out[o + i] = id;
      }
      if (performance.now() - from > 8) { await new Promise((ok) => setTimeout(ok)); from = performance.now(); }
    }
    return [new T.DataTexture(out, w, h, T.LuminanceFormat), new T.DataTexture(pal, 256, 1, T.RGBAFormat)].map(plain);
  }
  function sheet(file) {
    return sheets[file] = sheets[file] || (async () => {
      const im = new Image(); im.src = BASE + file; await im.decode(); const w = im.naturalWidth, h = im.naturalHeight, two = w * h > 4e5 ? await indexed(im, w, h) : null;
      return { tex: two ? two[0] : plain(new T.Texture(im)), pal: two && two[1], size: new T.Vector2(w, h) };
    })();
  }

  // ---- a screen's shader: the cell in the middle of the quad, its pixels square, its own background carried on ('around'); eight
  // points a screen pixel, each the nearest picture pixel: sharp from near, quiet from far. The sheets' colours go out as they are
  const VERT = 'varying vec2 at; uniform vec4 face; uniform vec2 show, box; void main() { at = (uv - face.xy) / (face.zw - face.xy) * show - (show - box) * 0.5; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }';
  const read = (k, pal) => `vec3 read${k}(vec2 p) { vec4 c = texture2D(tex${k}, (floor(p) + 0.5) / size${k}); return ${pal ? `texture2D(pal${k}, vec2((c.r * 255.0 + 0.5) / 256.0, 0.5)).rgb` : 'c.rgb'}; }\n`;
  const f1 = (v) => Number(v).toFixed(1);
  function side(a, far, axis, k) {               // the GLSL of one side: i pixels out of the picture's edge, q the place along it
    const D = axis ? 'box.y' : 'box.x', put = (fn, org, l) => `read${fn}(${org} + ${axis ? `vec2(q, ${l})` : `vec2(${l}, q)`})`;
    if (a.line) return `texture2D(tex${k}, vec2((q + 0.5) / ${f1(a.line.reduce((s, r) => s + r[1], 0))}, 0.5)).rgb`;
    if (a.file) { const d = f1(a.cell[axis]); return put(k, `org${k}`, far ? `min(i, ${d}) - 1.0` : `${d} - min(i, ${d})`); }
    const j = a.edge ? `${f1(a.edge[0])} + mod(-i, ${f1(a.edge[1])})` : `min(${f1(2 * (a.mirror || 0))} + i, ${D} - 1.0)`;
    return put(0, 'org0', far ? `${D} - 1.0 - (${j})` : `(${j})`);
  }
  async function dress(S, clip) {                // the material for a clip: its sheet, and its sides if the quad is of another shape
    const P = S.P, C = P.clips[clip], main = await sheet(P.sheets[C.sheet || 'main'].file), A = { ...(P.around || {}), ...(C.around || {}) }, [w, h] = P.cell;
    const axis = S.show.x > w ? 0 : S.show.y > h ? 1 : -1, u = { tex0: { value: main.tex }, pal0: { value: main.pal }, size0: { value: main.size }, org0: { value: new T.Vector2() }, gain: { value: new T.Vector3(1, 1, 1) }, box: { value: new T.Vector2(w, h) }, show: { value: S.show }, face: { value: S.face } };
    let head = read(0, main.pal), body = 'return read0(org0 + clamp(p, vec2(0.0), box - 1.0));', strips = [];
    if (axis >= 0) {
      const X = axis ? 'y' : 'x', q = axis ? 'x' : 'y'; let s = `float q = clamp(floor(p.${q}), 0.0, box.${q} - 1.0), i;\n`, k = 1;
      for (const far of [false, true]) {
        const a = A[axis ? (far ? 'below' : 'above') : far ? 'right' : 'left'] || { mirror: 0 };
        if (a.line) { const d = new Uint8Array(4 * a.line.reduce((n, r) => n + r[1], 0)); let o = 0; for (const [c, n] of a.line) for (let m = 0; m < n; m++, o += 4) { const v = parseInt(c.slice(1), 16); d[o] = v >> 16; d[o + 1] = v >> 8 & 255; d[o + 2] = v & 255; d[o + 3] = 255; } u['tex' + k] = { value: plain(new T.DataTexture(d, d.length / 4, 1, T.RGBAFormat)) }; head += `uniform sampler2D tex${k};\n`; }
        else if (a.file) { const f = await sheet(a.file); u['tex' + k] = { value: f.tex }; u['pal' + k] = { value: f.pal }; u['size' + k] = { value: f.size }; u['org' + k] = { value: new T.Vector2() }; strips.push({ a, org: u['org' + k].value }); head += `uniform sampler2D tex${k}, pal${k}; uniform vec2 size${k}, org${k};\n` + read(k, f.pal); }
        s += (far ? `if (p.${X} >= box.${X}) { i = floor(p.${X} - box.${X}) + 1.0;` : `if (p.${X} < 0.0) { i = floor(-p.${X}) + 1.0;`) + ` return ${side(a, far, axis, k)}; }\n`; k++;
      }
      body = s + body;
    }
    const m = new T.ShaderMaterial({ uniforms: u, side: S.side, extensions: { derivatives: true }, toneMapped: false, vertexShader: VERT, fragmentShader:
      'varying vec2 at; uniform sampler2D tex0, pal0; uniform vec2 size0, org0, box; uniform vec3 gain;\n' + head + 'vec3 look(vec2 p) {\n' + body + `\n}
      void main() { vec2 x = dFdx(at) / 16.0, y = dFdy(at) / 16.0;
        gl_FragColor = vec4((look(at + x - 3.0 * y) + look(at - x + 3.0 * y) + look(at + 5.0 * x + y) + look(at - 3.0 * x - 5.0 * y) + look(at - 5.0 * x + 5.0 * y) + look(at - 7.0 * x - y) + look(at + 3.0 * x + 7.0 * y) + look(at + 7.0 * x - 7.0 * y)) * 0.125 * gain, 1.0); }` });
    return { m, org: u.org0.value, gain: u.gain.value, strips };
  }
  function uvs(o) {                              // an object's UV as the shader sees them (packed in whole numbers in a light file)
    const t = o.geometry.attributes.uv; if (!t) return null; const a = t.array || t.data.array, k = t.normalized ? 1 / (2 ** (8 * a.BYTES_PER_ELEMENT - (a instanceof Int8Array || a instanceof Int16Array ? 1 : 0)) - 1) : 1;
    return { count: t.count, getX: (i) => t.getX(i) * k, getY: (i) => t.getY(i) * k };
  }
  function measure(o) {                          // a quad's width and height in metres, and its UV's ends
    const p = o.geometry.attributes.position, t = uvs(o), v = new T.Vector3(), at = {}; if (!t) return null;
    o.updateWorldMatrix(true, false); let a = 1e9, b = 1e9, c = -1e9, d = -1e9;
    for (let i = 0; i < t.count; i++) { a = Math.min(a, t.getX(i)); b = Math.min(b, t.getY(i)); c = Math.max(c, t.getX(i)); d = Math.max(d, t.getY(i)); }
    for (let i = 0; i < t.count; i++) {          // (the nearest to each UV corner: a quad may come cut in smaller ones)
      const x = (t.getX(i) - a) / (c - a), y = (t.getY(i) - b) / (d - b), n = +(x > 0.5) + '' + +(y > 0.5), e = Math.min(x, 1 - x) + Math.min(y, 1 - y);
      if (!at[n] || e < at[n].e - 1e-6) { at[n] = v.set(p.getX(i), p.getY(i), p.getZ(i)).applyMatrix4(o.matrixWorld).clone(); at[n].e = e; }
    }
    if (!at['00'] || !at['10'] || !at['01']) return null;
    o.userData.normal = at['10'].clone().sub(at['00']).cross(at['01'].clone().sub(at['00'])).normalize(); if (o.userData.normal.dot(at['00']) > 0) o.userData.normal.negate();   // (towards the eye's side)
    const up = at['00'].y >= at['01'].y;         // (a glTF's v goes down the picture; were it up, it is turned over)
    return { shape: at['00'].distanceTo(at['10']) / at['00'].distanceTo(at['01']), face: up ? new T.Vector4(a, b, c, d) : new T.Vector4(a, d, c, b) };
  }

  // ---- what plays: (t) -> [clip, seconds since it began], by the picture's rule
  function player(P, start) {
    const C = P.clips, R = P.play, long = (n) => C[n].count * C[n].loops / C[n].fps;
    if (R.rule === 'still') return () => [R.clip, clock];
    if (R.rule === 'sequence') { const all = R.clips.reduce((s, n) => s + long(n), 0), o = start === 'random' && !calm ? rnd() * all : 0; return (t) => { let u = (t + o) % all; for (const n of R.clips) { if (u < long(n)) return [n, u]; u -= long(n); } return [R.clips[0], 0]; }; }
    if (R.rule === 'shuffle') {                  // (the next cut's sheet asked for while this one plays; not in yet: this one again, as the street does)
      let cur = pick(R.clips), t0 = 0, still = false, next; const draw = () => { next = pick(R.clips.filter((n) => n !== cur)); sheet(P.sheets[C[next].sheet].file); }; draw();
      return (t) => { const n = still ? R.between : cur; if (t - t0 >= long(n)) { t0 = t; if (still) { cur = next; draw(); } still = !still; } return [still ? R.between : cur, t - t0]; };
    }
    let here = true, until = between(R.seated.first), o = rnd() * 60;      // by_hour: his desk, and him away from it now and then
    return (t) => { const n = R.hours.find(([a, b]) => (hour >= a && hour < b) || (hour + 24 >= a && hour + 24 < b))[2]; if (t > until) { here = !here; until = t + between(here ? R.seated.stay : R.seated.away); } return here || hour % 24 < 3 ? [n, t + o] : [R.away, t]; };
  }
  function cell(C, u) { const k = Math.floor(u * C.fps + 1e-6) % C.count; return C.seq ? C.seq[k] : C.first + k; }

  function plugScreen(o, e, name) {
    const own = o.userData.screen_picture, n = +((name.match(/(\d+)$/) || [0, 1])[1]), pic = own || e.picture || (e.pictures && e.pictures[(n + 1) % 2]), P = J.pictures[pic], q = o.isMesh && measure(o);
    if (own === '' || !P || !q) return;
    if (e.forward) { const n = o.userData.normal.clone().multiplyScalar(e.forward), g = o.parent.worldToLocal(o.getWorldPosition(new T.Vector3()).add(n)); o.position.copy(g); }
    const [w, h] = P.cell, p = w / h, a = q.shape, face = q.face;
    const show = e.fill || Math.abs(a / p - 1) <= 0.03 ? new T.Vector2(w, h) : a < p ? new T.Vector2(w, w / a) : new T.Vector2(h * a, h);
    const S = { o, P, show, face, side: o.material.side, was: o.material, play: player(P, P.start || e.start), lv: level(P.level), suits: {}, suit: null, hold: null, key: '', out: [1, 1, 1] };
    screens.push(S); plugged[name] = pic; return S;
  }
  function stepScreen(S, t, dt) {
    const P = S.P, k = open(P.hours), on = k + (1 - k) * (P.shut || 0); let [clip, u] = S.hold || (on <= 0 && P.off ? [P.off, 0] : S.play(calm ? 0 : t));
    const C = P.clips[clip]; if (S.suits[clip] === undefined) { S.suits[clip] = null; dress(S, clip).then((d) => { S.suits[clip] = d; }, (x) => console.warn('screens_web:', clip, x)); }
    const D = S.suits[clip]; if (!D) return;     // (its sheet on the way: the picture before it stays)
    if (S.suit !== D) { if (!S.suit && S.was.map) S.was.map.dispose(); S.suit = D; S.o.material = D.m; S.key = ''; }      // (the still it was baked with: no more of it on the card)
    const c = S.hold ? (C.seq ? C.seq[u % C.count] : C.first + u % C.count) : cell(C, u), key = clip + c;
    if (key !== S.key) { S.key = key; const q = P.sheets[C.sheet || 'main'], put = (v, q, [w, h]) => v.set((c % q.cols) * w, Math.floor(c / q.cols) * h); put(D.org, q, P.cell); for (const s of D.strips) put(s.org, s.a, s.a.cell); api.changes++; }
    const g = S.lv(t, dt, S.out), m = S.hold ? 0 : on <= 0 && P.off ? 1 : on; D.gain.set(...(m ? g.map((v) => v * m) : [1, 1, 1]));
  }

  // ---- a light, a sign: what glows in it keeps its colour, x its level (the levels are shares seen on the screen: to the 2.2 in light)
  function glows(o) {
    const L = [];
    o.traverse((x) => {
      if (x.isLight) { const v = x.intensity; L.push((r, g, b) => { x.intensity = v * (r + g + b) / 3; }); }
      if (x.isMesh) { const many = Array.isArray(x.material), M = (many ? x.material : [x.material]).map((m) => m.clone()); x.material = many ? M : M[0]; for (const m of M) { const c = (m.isMeshBasicMaterial ? m.color : m.emissive) || m.color, v = c.clone(); L.push((r, g, b) => c.setRGB(v.r * r, v.g * g, v.b * b)); } }
    });
    return L;
  }
  function chase(G) {                            // the sign's bulbs: one letter is baked lit (a), the others at a third: all take its light
    const a = G[0].o, A = []; a.traverse((x) => x.isMesh && A.push(x)); const s = A[0], t = s && uvs(s); if (!s) return;
    const i = [0, 1, 2].map((k) => (s.geometry.index ? s.geometry.index.getX(k) : k)), mean = (f) => i.reduce((v, k) => v + f(k), 0) / 3;
    for (const { o } of G.slice(1)) o.traverse((x) => {
      if (!x.isMesh) return; x.material = s.material.clone(); if (!t) return;
      const n = x.geometry.attributes.position.count, d = new Float32Array(2 * n); for (let k = 0; k < n; k++) { d[2 * k] = mean((j) => t.getX(j)); d[2 * k + 1] = mean((j) => t.getY(j)); }
      x.geometry = x.geometry.clone(); x.geometry.setAttribute('uv', new T.BufferAttribute(d, 2));
    });
  }
  function stepLight(L, t, dt) {
    const e = L.e, g = L.lv(t, dt, L.out); let k = open(e.hours); if (e.night) k *= 1 - (1 - e.night.level) * open(e.night.hours); const low = e.off === undefined ? DARK : e.off, v = g.map((x) => Math.pow(Math.max(0, low + (x - low) * k), 2.2));
    if (v.some((x, i) => Math.abs(x - L.now[i]) > 0.004)) { L.now = v; for (const f of L.set) f(...v); }
  }

  function tick(t, dt) { for (const S of screens) stepScreen(S, t, dt); for (const L of lights) stepLight(L, t, dt); }
  function loop(now) {
    raf = requestAnimationFrame(loop); if (now < due - 1 || document.hidden) return;
    due = Math.max(due + 1000 / HZ, now - 1000 / HZ); const dt = last ? Math.min(0.25, (now - last) / 1000) : 0; last = now; if (Q.get('hour') === 'live') { const d = new Date(); hour = d.getHours() + d.getMinutes() / 60; }
    if (!calm) clock += dt; api.looks++; tick(clock, dt);
  }
  async function start(scene, three) {
    T = three || window.THREE; J = await (await fetch(BASE + 'screens.json')).json(); if (+Q.get('hour') >= 0 && Q.get('hour')) hour = +Q.get('hour');
    const whole = (e) => e.re = e.re || new RegExp('^(?:' + e.match.replace(/\(\?P</g, '(?<') + ')$'), groups = new Map();
    const all = []; scene.traverse((o) => { if (o.name) all.push(o); });
    for (const o of all) {
      const name = o.name.replace(/[._]\d{3}$/, ''), s = J.screens.find((e) => whole(e).test(name));
      if (s) { if (s.picture !== null || o.userData.screen_picture) plugScreen(o, s, name); continue; }
      const e = J.lights.find((x) => whole(x).test(name)); if (!e) continue;
      const i = (whole(e).exec(name).groups || {}).i; if (!groups.has(e)) groups.set(e, []); groups.get(e).push({ o, name, i });
    }
    for (const [e, G] of groups) {
      const letters = [...new Set(G.map((g) => g.i))].sort(), run = e.curve.some((c) => c.kind === 'chase'); G.sort((a, b) => (a.i < b.i ? -1 : 1)); if (run) chase(G);
      for (const g of G) { const i = run ? letters.indexOf(g.i) : g.i > 0 ? g.i - 1 : 0; lights.push({ e, set: glows(g.o), lv: level(e.curve, i, run ? letters.length : 3), now: [1, 1, 1], out: [1, 1, 1] }); plugged[g.name] = e.id; }
    }
    raf = requestAnimationFrame(loop); return plugged;
  }
  let done; const api = window.streetScreens = {
    start: (scene, three) => start(scene, three).then((p) => { done(p); return p; }, (e) => console.warn('screens_web:', e)), ready: new Promise((ok) => { done = ok; }), names: plugged, sheets, looks: 0, changes: 0,
    get hour() { return hour; }, set hour(h) { hour = h; },
    show(name, clip, k) { const S = screens.find((s) => s.o.name === name); if (S) S.hold = clip ? [clip, k || 0] : null; return !!S; },
    stop() { cancelAnimationFrame(raf); raf = 0; }
  };
  const go = () => api.start(window.viewer.scene);
  if (window.viewer && window.viewer.ready) go(); else addEventListener('viewer-ready', go, { once: true });
})();
