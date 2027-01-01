/* Who answers a click, a key, a finger: one table of targets in metres, each with its place to stand (?at=name) and what it does (?do=name).
   A click is the page's own (viewer.on('click'): it already tells it from a drag and from a walk); what stands before the eye hides what is
   behind it, but for panes, and the first in the site's order answers (core.js ORDER). Near a thing that answers and looking at it: a small
   key over it (E, or a hand on a touch screen). While a window is open the street hears no key, and it has them back after. */
(function () {
  'use strict';
  var T = window.THREE, K = SECRETS;
  SECRETS.router = function (S) {
    var v = S.viewer, cv = v.renderer.domElement, list = [], byName = {}, o = new T.Vector3(), d = new T.Vector3(), p = new T.Vector3();
    var R = { list: list, last: null, cost: 0 }, ptr = { x: 0, y: 0, type: 'mouse' }, due = null;

    // {name, kind, box: [x0, y0, ahead0, x1, y1, ahead1], max: metres, through: metres behind a pane, near: metres for the hint (least: not nearer than), face: [x, z] the
    // side it is seen from, at: [x, ahead, yaw, pitch], on(): does it answer now, act(event)}; or pick(o, d, px, k) for what is not a box
    R.add = function (t) { list.push(t); byName[t.name] = t; return t; };
    R.get = function (n) { return byName[n] || null; };
    R.place = function (t, x0, y0, a0, x1, y1, a1) { var b = t.box; b[0] = x0; b[1] = y0; b[2] = a0; b[3] = x1; b[4] = y1; b[5] = a1; };
    // CSS px for one metre at one metre; a place of the street on the screen
    R.scale = function () { return Math.abs(v.camera.projectionMatrix.elements[5]) * innerHeight / 2; };
    R.project = function (x, y, z) { p.set(x, y, z).project(v.camera); return { x: (p.x + 1) / 2 * innerWidth, y: (1 - p.y) / 2 * innerHeight, front: p.z < 1 }; };
    R.middle = function (t) { var b = t.box; return [(b[0] + b[3]) / 2, (b[1] + b[4]) / 2, -(b[2] + b[5]) / 2]; };

    R.line = function (x, y) {
      o.copy(v.camera.position); d.set(x / innerWidth * 2 - 1, 1 - y / innerHeight * 2, .5).applyMatrix4(v.camera.projectionMatrixInverse).applyMatrix4(v.camera.matrixWorld).sub(o).normalize();
      return [o.toArray(), d.toArray()];
    };
    R.wall = function (from, to, far) { return S.walls.far(from, to, far); };      // (how far one sees that way)
    R.at = function (x, y, type) {                                                 // the target under a point of the page
      var t0 = performance.now(), l = R.line(x, y), px = type === 'mouse' ? 24 : 44, k = R.scale(), L = [];
      list.forEach(function (t) { if (t.on && !t.on()) return; var h = t.pick ? t.pick(l[0], l[1], px, k) : K.hit(t.box, l[0], l[1], px, k); if (h) L.push({ kind: t.kind, t: h.t, off: h.off, on: h.on, far: h.far, max: t.max, through: t.through || .35, target: t, hit: h }); });
      var c = L.length ? K.choose(L, R.wall(l[0], l[1])) : null; R.cost = performance.now() - t0; return c;
    };
    addEventListener('pointerdown', function () { due = null; }, true);
    addEventListener('pointerup', function (e) { ptr = { x: e.clientX, y: e.clientY, type: e.pointerType || 'mouse', ev: e }; }, true);
    v.on('click', function () {
      if (S.opened()) return true;                                                 // (a click beside an open window only closes it)
      var c = R.at(ptr.x, ptr.y, ptr.type), ev = ptr.ev; due = c; S.things.hush(c && c.target.name);
      if (c && ptr.type !== 'mouse') setTimeout(function () { if (due === c) { due = null; run(c.target, ev, c.hit); } }, 120);   // (a finger while another one walks: the browser makes no click of it)
      return !!c;
    });
    cv.addEventListener('click', function (e) { var c = due; due = null; if (c) run(c.target, e, c.hit); });   // (then, on the click itself: the windows that close on a click elsewhere see the same one)
    function run(t, e, hit) { R.last = t.name; t.act(e, hit || null); }
    R.act = function (name) {                                                      // (?do=, the key, a proof)
      var t = byName[name]; if (!t) return false; var m = t.box ? R.project.apply(null, R.middle(t)) : { x: innerWidth / 2, y: innerHeight / 2 };
      run(t, { clientX: m.x, clientY: m.y, pointerType: 'key', timeStamp: -1, stopPropagation: function () { }, preventDefault: function () { } }); return true;
    };
    R.stand = function (name) { var t = byName[name]; if (!t || !t.at) return false; v.stand.apply(v, t.at); return true; };

    // ---- the hint
    var act = document.createElement('button'), now = null, wait = 0, seen = {}, touch = matchMedia('(pointer: coarse)').matches;
    act.type = 'button'; act.id = 'act'; act.tabIndex = -1; act.setAttribute('aria-label', 'E');
    act.innerHTML = '<b>' + (touch ? '<svg viewBox="0 0 16 16" fill="currentColor"><path d="M6 1h2v6h1V5h2v2h1V6h2v5h-1v2h-1v2H6v-2H5v-1H4v-1H3v-1H2V8h2v1h1v1h1z"/></svg>' : 'E') + '</b>'; S.hero.appendChild(act);
    act.addEventListener('click', function (e) { e.stopPropagation(); if (now) R.act(now.name); });
    var SAY = { arcade: ["jouer à l'arcade", 'play the arcade'], fuses: ['la boîte à fusibles', 'the fuse box'], soda: ['le distributeur', 'the drinks machine'], slab: ['la carte en vitrine', 'the card in the showcase'], plaque: ['la plaque', 'the plaque'], dome: ['la caméra', 'the camera'], pc: ["l'ordinateur", 'the computer'],
      'center-pc': ['le PC du Centre', "the Center's PC"], 'switch': ['le boîtier', 'the switch box'], flyer: ["attraper l'affiche", 'catch the flyer'] };
    function clear(t) {                                                            // nothing but a pane between him and it (asked again as he moves)
      var e = v.camera.position, k = Math.round(e.x * 4) + ' ' + Math.round(e.y * 4) + ' ' + Math.round(e.z * 4), q = seen[t.name]; if (q && q[0] === k) return q[1];
      var m = R.middle(t), d = [m[0] - e.x, m[1] - e.y, m[2] - e.z], n = Math.hypot(d[0], d[1], d[2]), at = [e.x, e.y, e.z], h; d = [d[0] / n, d[1] / n, d[2] / n]; h = K.hit(t.box, at, d, 1, 1e6);
      var ok = !h || R.wall(at, d, h.t) > h.t - .12; seen[t.name] = [k, ok]; return ok;
    }
    function look() {
      var e = v.camera.position, best = null, bd = .82, k = innerWidth / innerHeight;
      if (!S.opened() && v.me.draw < .5) for (var i = 0; i < list.length; i++) {
        var t = list[i]; if (!t.near || (t.on && !t.on())) continue;
        var b = t.box, x = (b[0] + b[3]) / 2, y = (b[1] + b[4]) / 2, z = -(b[2] + b[5]) / 2;
        var far = Math.hypot(x - e.x, z - e.z); if (far > t.near || far < (t.least || 0) || (t.face && (e.x - x) * t.face[0] + (e.z - z) * t.face[1] < .15)) continue;
        p.set(x, y, z).project(v.camera); var q = Math.hypot(p.x * Math.min(1, k), p.y); if (p.z < 1 && q < bd && (!S.walls.ready || clear(t))) { bd = q; best = t; }
      }
      if (best !== now) { now = best; if (best && SAY[best.kind]) act.setAttribute('aria-label', SAY[best.kind][document.documentElement.lang === 'en' ? 1 : 0] + ' (E)'); act.classList.toggle('on', !!best); act.tabIndex = best ? 0 : -1; }
    }
    R.hinted = function () { return now && now.name; };

    // ---- the keys: the street's while no window is open
    var busy = false, lock = false;
    document.addEventListener('keydown', function (e) {
      if (S.opened()) { e.stopPropagation(); return; }                             // (the windows listen on the document, the walk on the window: it hears nothing)
      if (e.code === 'KeyE' && now && !e.repeat && !e.ctrlKey && !e.metaKey && !e.altKey && !cv.classList.contains('hold') && !/^(INPUT|TEXTAREA|SELECT)$/.test(e.target.tagName || '')) { e.stopPropagation(); R.act(now.name); }
    });
    R.step = function (dt) {
      var w = S.opened();
      if (w !== busy) {
        busy = w;
        if (w) { dispatchEvent(new Event('blur')); if (document.pointerLockElement) { lock = true; document.exitPointerLock(); } }   // (the walk lets go of its keys)
        else { if (lock) { lock = false; try { cv.requestPointerLock(); } catch (x) { } } var f = document.activeElement; if (!f || f === document.body || !f.getClientRects().length) cv.focus({ preventScroll: true }); }
      }
      if ((wait -= dt) < 0) { wait = .12; look(); }
      if (now) { var c = R.middle(now), low = now.box[4] - now.box[1] < .7, m = R.project(c[0], low ? now.box[1] : c[1], c[2]); if (low) m.y += 20;   // (a small thing: under it, not over it)
        act.style.transform = 'translate(' + m.x.toFixed(1) + 'px,' + m.y.toFixed(1) + 'px)'; }
    };
    return R;
  };
})();
