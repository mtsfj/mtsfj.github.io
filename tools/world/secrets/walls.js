/* What stands between two places of the street: its solid triangles in a flat grid of half-metre cells, read a little at a time once the street
   is in, so that a ray costs next to nothing (the page's own way goes over every triangle there is). Panes and leaves let sight through.
   Until it is ready, three.js's own ray answers. */
(function () {
  'use strict';
  var T = window.THREE, X0 = -16, Z0 = -60, NX = 64, NZ = 128, C = .5;
  SECRETS.walls = function (S) {
    var v = S.viewer, W = { ready: false, tris: 0 }, todo = [], cells = [], parts = [], at = 0, i, ray = new T.Raycaster(), a = new T.Vector3(), one = new T.Matrix4();
    for (i = 0; i < NX * NZ; i++) cells.push(null);
    function solid(o) { var m = o.material, n = o.name; return o.visible && o.isMesh && !o.isInstancedMesh && m.isMeshBasicMaterial && !m.transparent && !/^(glass|leaves|halo)$/.test(m.name) && !/^(sol|screen_|light_|char_)/.test(n) && o.renderOrder !== -3 && !o.userData.pass; }
    v.scene.updateMatrixWorld();
    v.scene.traverse(function (o) { if (solid(o) && o.geometry.attributes.position && !v.people.some(function (p) { for (var q = o; q; q = q.parent) if (q === p.at) return true; return false; })) todo.push(o); });
    function read(ms) {                                                            // (some milliseconds of it)
      var t0 = performance.now();
      while (todo.length) {
        var o = todo[0], g = o.geometry, P = g.attributes.position, I = g.index, n = (I ? I.count : P.count) / 3, k;
        if (!at && P.array instanceof Float32Array && P.itemSize === 3 && !P.isInterleavedBufferAttribute && o.matrixWorld.equals(one)) parts.push({ p: P.array, i: I ? I.array : null });
        else if (!at) { var w = new Float32Array(P.count * 3); for (k = 0; k < P.count; k++) { a.fromBufferAttribute(P, k).applyMatrix4(o.matrixWorld); w[k * 3] = a.x; w[k * 3 + 1] = a.y; w[k * 3 + 2] = a.z; } parts.push({ p: w, i: I ? I.array : null }); }
        var q = parts[parts.length - 1], id = parts.length - 1;
        for (; at < n; at++) {
          if (!(at & 1023) && performance.now() - t0 > ms) { return; }
          var j0 = q.i ? q.i[at * 3] : at * 3, j1 = q.i ? q.i[at * 3 + 1] : at * 3 + 1, j2 = q.i ? q.i[at * 3 + 2] : at * 3 + 2, p = q.p;
          var xa = p[j0 * 3], xb = p[j1 * 3], xc = p[j2 * 3], za = p[j0 * 3 + 2], zb = p[j1 * 3 + 2], zc = p[j2 * 3 + 2], ya = Math.max(p[j0 * 3 + 1], p[j1 * 3 + 1], p[j2 * 3 + 1]); if (ya < .3) continue;   // (the ground hides nothing)
          var x0 = Math.max(0, Math.floor((Math.min(xa, xb, xc) - X0) / C)), x1 = Math.min(NX - 1, Math.floor((Math.max(xa, xb, xc) - X0) / C)), z0 = Math.max(0, Math.floor((Math.min(za, zb, zc) - Z0) / C)), z1 = Math.min(NZ - 1, Math.floor((Math.max(za, zb, zc) - Z0) / C));
          for (var z = z0; z <= z1; z++) for (var x = x0; x <= x1; x++) (cells[z * NX + x] = cells[z * NX + x] || []).push(id, at);
          W.tris++;
        }
        at = 0; todo.shift();
      }
      for (i = 0; i < cells.length; i++) if (cells[i]) cells[i] = Uint32Array.from(cells[i]);
      W.ready = true;
    }
    W.step = function () { if (!W.ready) read(S.opened() ? 8 : 2.5); };
    W.finish = function () { while (!W.ready) read(1e9); };                        // (a proof, a show asked for at once)
    function tri(q, t, o, d, far) {                                                // (Moller and Trumbore, both sides)
      var p = q.p, i0 = (q.i ? q.i[t * 3] : t * 3) * 3, i1 = (q.i ? q.i[t * 3 + 1] : t * 3 + 1) * 3, i2 = (q.i ? q.i[t * 3 + 2] : t * 3 + 2) * 3;
      var ax = p[i0], ay = p[i0 + 1], az = p[i0 + 2], ex = p[i1] - ax, ey = p[i1 + 1] - ay, ez = p[i1 + 2] - az, fx = p[i2] - ax, fy = p[i2 + 1] - ay, fz = p[i2 + 2] - az;
      var hx = d[1] * fz - d[2] * fy, hy = d[2] * fx - d[0] * fz, hz = d[0] * fy - d[1] * fx, k = ex * hx + ey * hy + ez * hz; if (k > -1e-9 && k < 1e-9) return far;
      k = 1 / k; var sx = o[0] - ax, sy = o[1] - ay, sz = o[2] - az, u = (sx * hx + sy * hy + sz * hz) * k; if (u < 0 || u > 1) return far;
      var gx = sy * ez - sz * ey, gy = sz * ex - sx * ez, gz = sx * ey - sy * ex, w = (d[0] * gx + d[1] * gy + d[2] * gz) * k; if (w < 0 || u + w > 1) return far;
      var s = (fx * gx + fy * gy + fz * gz) * k; return s > .05 && s < far ? s : far;
    }
    W.far = function (o, d, far) {                                                 // metres to the first wall that way, 1e9 for none
      far = far || 300; var end = far;
      if (!W.ready) { ray.ray.origin.fromArray(o); ray.ray.direction.fromArray(d); ray.near = .05; ray.far = far; ray.camera = v.camera; var h = ray.intersectObjects(v.scene.children, true); for (i = 0; i < h.length; i++) if (solid(h[i].object)) return h[i].distance; return 1e9; }
      var x = Math.floor((o[0] - X0) / C), z = Math.floor((o[2] - Z0) / C), sx = d[0] > 0 ? 1 : -1, sz = d[2] > 0 ? 1 : -1, dx = Math.abs(C / (d[0] || 1e-12)), dz = Math.abs(C / (d[2] || 1e-12));
      var tx = ((x + (sx > 0 ? 1 : 0)) * C + X0 - o[0]) / (d[0] || 1e-12 * sx), tz = ((z + (sz > 0 ? 1 : 0)) * C + Z0 - o[2]) / (d[2] || 1e-12 * sz), t = 0, n, L;
      for (n = 0; n < 400 && t < far; n++) {
        if (x >= 0 && z >= 0 && x < NX && z < NZ) { L = cells[z * NX + x]; if (L) for (i = 0; i < L.length; i += 2) far = tri(parts[L[i]], L[i + 1], o, d, far); }
        else if ((x < 0 && sx < 0) || (x >= NX && sx > 0) || (z < 0 && sz < 0) || (z >= NZ && sz > 0)) break;
        if (tx < tz) { t = tx; tx += dx; x += sx; } else { t = tz; tz += dz; z += sz; }
        if (far <= t) break;
      }
      return far < end ? far : 1e9;
    };
    // the cherry tree's crown, as one round mass: it hides the sky though sight goes through it
    W.crown = function (o, d) { var q = [(o[0] - 20) / 17, (o[1] - 19.5) / 14, (o[2] + 54) / 18], e = [d[0] / 17, d[1] / 14, d[2] / 18], A = e[0] * e[0] + e[1] * e[1] + e[2] * e[2], B = q[0] * e[0] + q[1] * e[1] + q[2] * e[2], D = B * B - A * (q[0] * q[0] + q[1] * q[1] + q[2] * q[2] - 1); return D > 0 && -B > 0; };
    return W;
  };
})();
