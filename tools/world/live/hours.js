/* The street by the hour: every lamp, window, sign and screen on its own hours and its own flicker (core.js), the sky and the far
   view repainted as on the 2D site (its own ramps, from each pixel's own lightness), the lamp's lit air and the road's mist at
   night. By day and at the painted dusk nothing is added: the picture stays as it is. live.far, which sky.js writes to. */
(function () {
  'use strict';
  var C = LIVE, T = window.THREE;

  // ---- the lights: [name, kind, its place's hours, x in the painting's px (the power cut's wave), more]
  var LIGHTS = [
    ['lamp', 'lamp', null, 882], ['emblem', 'neon', 'emblem', 911], ['center', 'center', 'center', 864], ['center_screen', 'steady', null, 884],
    ['dagashi', 'shop', 'dagashi', 184], ['dagashi_sign', 'sign', 'dagashi', 182], ['vending', 'vend', null, 317], ['exit', 'tube', 'exit', 924],
    ['dojo', 'steady', 'dojo', 52], ['dojo_top', 'home', null, 68], ['kirua', 'home', null, 263], ['b_shop', 'shop', 'bshop', 976], ['b_mid', 'tv', 'tvB', 984],
    ['b_top', 'home', null, 984, { onT: [300, 480], offT: [40, 140], late: 1 }], ['c_top', 'home', null, 1093, { onT: [360, 600], offT: [60, 180], late: 2 }],
    ['house9_up', 'home', null, 832], ['house9_room', 'home', null, 789, { onT: [480, 480], offT: [60, 60], late: 0, r: [0.55, 0.25] }], ['house9_hall', 'home', null, 834, { onT: [240, 300], offT: [60, 180], r: [0.78, 0.12] }],
    ['lantern9', 'lantern', 'lantern9', 803], ['oden', 'steady', 'oden', 482], ['oden_lantern', 'first', 'oden', 413], ['oden_box', 'box', 'oden', 486],
    ['ramen_neon', 'ramenNeon', null, 1196, { share: 0.92 }], ['ramen_lantern_1', 'ramenLantern', null, 1130, { share: 0.78, seed: 5.9 }], ['ramen_lantern_2', 'ramenLantern', null, 1240, { share: 0.7, seed: 7.2 }], ['ramen', 'ramenKitchen', null, 1190, { share: 0.2 }],
    ['balcony', 'panes', 'balcony', 1228], ['arcade', 'arcade', null, 1406], ['arcade_sign', 'arcadeSign', null, 1400], ['screen', 'steady', 'screen', 284], ['study', 'study', 'study', 554],
    ['naru_room', 'room', null, 1329, { span: [17.5, 26], onT: [240, 660], offT: [120, 240], telly: true, dusk: true }], ['naru_bath', 'room', null, 1406, { span: [18.5, 25.5], onT: [120, 240], offT: [300, 900], dusk: true }], ['roof', 'roof', null, 1207, { dusk: true }]
  ];
  // ---- which lights a zone of the walls and the ground follows: their mean, or a part of each
  var ZONES = { lamp: 'lamp', emblem: 'emblem', center: 'center', dagashi: 'dagashi', dagashi_sign: 'dagashi_sign', vending: 'vending', dojo: 'dojo', dojo_top: 'dojo_top', kirua: 'kirua', b_shop: 'b_shop', b_top: 'b_top', c_top: 'c_top',
    house9_up: 'house9_up', house9_room: 'house9_room', house9_hall: 'house9_hall', lantern9: 'lantern9', oden: 'oden', oden_sign: 'oden_box', ramen_neon: 'ramen_neon', ramen: 'ramen', balcony: 'balcony', narrow: 'narrow', arcade: 'arcade', arcade_sign: 'arcade_sign', study: 'study' };
  // ---- the kit's own fourteen zones (the ground, the halos, what is outside the finer ones): the lights they follow, their mean
  var KIT = { dojo: ['dojo'], sweets: ['dagashi'], machines: ['vending'], redhouse: ['kirua'], oden: ['oden'], arcade: ['arcade'], ichiraku: ['ramen', 'ramen_lantern_1', 'ramen_lantern_2'], tower: ['balcony', 'c_top'], building_b: ['b_shop', 'b_top'],
    lamp: ['lamp'], center: ['center'], study: ['study'], end_right: ['house9_up', 'house9_room', 'house9_hall', 'lantern9'] };
  // ---- the lit things kept apart in the baked pieces, by the light they follow (the arcade's cabinets never go out, as on the site)
  // [its light, the page's zone it is in]: the page multiplies it by its zone, which another lamp may have put out; that is taken back
  var THINGS = { light_dojo_door: ['dojo', 'dojo'], screen_dojo_tv: ['dojo', 'dojo'], light_vending_logo: ['vending', 'machines'], screen_vending_red: ['vending', 'machines'], screen_giant: ['screen', 'redhouse'], screen_kirua_pc: ['kirua', 'redhouse'],
    screen_study: ['study', ''], screen_center: ['center_screen', 'center'], light_neon_painted: ['arcade_room', 'arcade'], light_claw_1: ['arcade_room', 'arcade'] };
  var INSIDE = { char_obaachan: 'dagashi', char_coder: 'study' };
  var GRADE = { city: [[0.93, 0.92, 0.97], [0.9, 0.95, 1.05]], sky: [[0.64, 0.6, 0.82], [0.78, 0.92, 1.25]], fuji: [[0.76, 0.74, 0.88], [0.86, 0.94, 1.12]], mist: [[0.8, 0.8, 0.9], [0.88, 0.96, 1.1]] };
  function grade(g, s, out) { var G = GRADE[g]; for (var i = 0; i < 3; i++) out[i] = (1 + (G[0][i] - 1) * s.n) * (1 + (G[1][i] - 1) * s.b); return out; }

  // ==== the far view: its two pictures, each pixel repainted by the hour from its own lightness at dusk ====
  var FS = [
    'varying vec2 vU; uniform sampler2D tA, tM, tStar, tOn, tOff, tId, tFlash; uniform vec3 uSkyC, uFarC, uMoonT, uFlash; uniform vec4 uSun, uMoon; uniform float uNT, uDW, uDP, uGlw, uLit, uTime, uShim, uA;',
    'const vec3 W = vec3(.299, .587, .114);',
    'float hh(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }',
    'float vn(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3. - 2. * f); return mix(mix(hh(i), hh(i + vec2(1., 0.)), f.x), mix(hh(i + vec2(0., 1.)), hh(i + vec2(1.)), f.x), f.y); }',
    'float kl(float L, float a, float b) { return clamp((L - a) / (b - a), 0., 1.); }',
    'vec3 ramp(float L, vec3 a, vec3 b, vec3 c, vec3 d, vec3 e, vec3 f, vec3 g, vec3 h) {',       // (by the dusk sky's lightness at eight rows)
    '  vec3 r = mix(a, b, kl(L, .2212, .2544)); r = mix(r, c, kl(L, .2544, .3979)); r = mix(r, d, kl(L, .3979, .5460)); r = mix(r, e, kl(L, .5460, .5900)); r = mix(r, f, kl(L, .5900, .6229)); r = mix(r, g, kl(L, .6229, .6486)); return mix(r, h, kl(L, .6486, .6766)); }',
    'vec3 ntSky(float L) { return ramp(L, vec3(.0667, .0627, .1765), vec3(.0863, .0784, .2039), vec3(.1333, .1059, .2510), vec3(.1804, .1373, .2863), vec3(.2118, .1569, .3059), vec3(.2392, .1725, .3137), vec3(.2706, .1922, .3294), vec3(.2824, .2000, .3333)); }',
    'vec3 dwSky(float L) { float p = clamp(uDP, 0., 2.);',
    '  vec3 b = ramp(L, vec3(.2039, .2824, .5490), vec3(.2353, .3216, .5882), vec3(.4235, .4627, .6902), vec3(.6902, .5490, .6902), vec3(.8275, .5882, .6706), vec3(.6157, .5255, .6588), vec3(.3765, .4000, .5725), vec3(.3725, .3961, .5686));',
    '  return p < 1. ? mix(ramp(L, vec3(.1098, .1333, .3216), vec3(.1333, .1569, .3608), vec3(.2353, .2275, .4392), vec3(.3843, .2824, .4706), vec3(.4588, .3216, .4745), vec3(.3255, .2745, .4314), vec3(.2039, .2157, .3608), vec3(.2000, .2157, .3569)), b, p)',
    '    : mix(b, ramp(L, vec3(.2510, .3765, .6667), vec3(.2902, .4235, .7059), vec3(.4392, .5490, .7686), vec3(.5882, .6431, .8000), vec3(.6667, .6902, .8078), vec3(.6980, .7059, .8000), vec3(.6902, .6980, .7765), vec3(.6745, .6824, .7608)), p - 1.); }',
    'vec3 ntFar(vec3 c, float L) { float l = dot(c, W); return (vec3(l) + (c - vec3(l)) * .3) * vec3(.9, .96, 1.18) * (.58 + .14 * smoothstep(.3, .55, L)); }',
    'vec3 dwFar(vec3 c, float L, float soft, vec2 q) { float l = dot(c, W), snow = smoothstep(.3, .46, L);',
    '  vec3 sh = mix(c, (vec3(l) + (c - vec3(l)) * .5) * vec3(.92, .98, 1.14), .5); float rk = pow(max(L, .02) / .27, .85), sn = 1. + 1.2 * (L - .45);',
    '  vec3 alp = mix(vec3(.44, .17, .13) * rk, vec3(1., .76, .64) * sn, snow), gold = mix(vec3(.46, .3, .2) * rk, vec3(1., .88, .7) * sn, snow), day = mix(vec3(.33, .34, .39) * rk, vec3(.96, .96, .99) * sn, snow);',
    '  vec3 lit = uSun.z < .5 ? mix(alp, gold, uSun.z * 2.) : mix(gold, day, uSun.z * 2. - 1.); lit = min(lit * (.6 + .4 * clamp(uDP, 0., 1.)), vec3(1.));',
    '  if (soft > .5) lit = min(c * mix(vec3(1.16, 1., .88), vec3(1.14, 1.1, 1.04), uSun.z), vec3(1.));',
    '  lit = mix(lit, vec3(.66, .68, .76) * (.8 + .4 * L), clamp(uDP - 1., 0., 1.) * (soft > .5 ? .25 : .55 * smoothstep(380., 505., q.y)));',
    '  float yl = uSun.x + 14. * (vn(q * vec2(.012, .05)) - .5) + 6. * (vn(q * vec2(.05, .18)) - .5) + 2. * (vn(q * vec2(.2, .5)) - .5); return mix(sh, lit, uSun.w * (1. - smoothstep(yl - uSun.y, yl + uSun.y, q.y))); }',
    'float glow(vec2 p) { float n1 = vn(p * vec2(.02, .05)), n2 = vn(p * vec2(.015, .06) + 3.), n3 = vn(p / vec2(38., 7.));',   // (the far city's light in the valley's haze)
    '  float vx = smoothstep(380., 560., p.x + 22. * (n1 - .5)) * (1. - smoothstep(820., 1000., p.x - 22. * (n1 - .5))), up = smoothstep(380. - 34. * max(1. - abs(p.x - 690.) / 110., 0.), 484., p.y + 26. * (n2 - .5));',
    '  return clamp(vx * up * (1. - .6 * smoothstep(505., 585., p.y)) * (.7 + .6 * n3), 0., 1.); }'
  ].join('\n');
  var SKY = FS + [
    '', 'vec3 sky0(vec2 u) { return texture2D(tA, u).rgb; }',
    'void main() { vec2 q = vec2(-60. + vU.x * 1576., 660. - vU.y * 720.); vec3 c = texture2D(tA, vU).rgb, m = texture2D(tM, vU).rgb, add = vec3(0.);',
    '  float id = floor(m.b * 255. + .5); vec3 s = c;',
    '  if (id > 253.) { float x0 = (523. + 60.) / 1576., x1 = (585. + 60.) / 1576.; s = mix(sky0(vec2(x0, vU.y)), sky0(vec2(x1, vU.y)), clamp((vU.x - x0) / (x1 - x0), 0., 1.)); if (uMoon.x + uMoon.y < .5) { add = (c - s) * uMoon.z * uMoonT; } }',   // (the painted moon: its light apart from the sky under it)
    '  else if (id > 1.) { vec2 d = vec2(9. / 2048., 0.); s = min(sky0(vU - d), sky0(vU + d)); add = (c - s) * texture2D(tStar, vec2((floor(id / 12. + .5) + .5) / 32., .5)).r * 3.; }',   // (each painted star: its own twinkle)
    '  if (uMoon.x + uMoon.y >= .5) { vec2 r = q - uMoon.xy; if (uMoon.z > 0. && r.x > 525. && r.x < 583. && r.y > 35. && r.y < 137.) { vec2 w = vec2((r.x + 60.) / 1576., (660. - r.y) / 720.); float x0 = 583. / 1576., x1 = 645. / 1576.;',
    '    vec3 b = mix(sky0(vec2(x0, w.y)), sky0(vec2(x1, w.y)), clamp((w.x - x0) / (x1 - x0), 0., 1.)); add += max(sky0(w) - b, 0.) * uMoon.z * uMoonT; } }',   // (gone down its way, the same picture of it)
    '  float L = dot(s, W), lc = dot(c, W); vec3 a = s, b = c;',
    '  if (uNT + uDW > 0.) {',
    '    a = mix(mix(s * uSkyC, ntSky(L), uNT), dwSky(L), uDW);',
    '    bool tower = q.y < 322. && q.x < 500. && q.x > 410., spire = q.x > 748. && q.x < 800. && q.y < 350.;',
    '    if (tower || spire) { vec3 n = mix(c * uSkyC, ntSky(lc), uNT); b = mix(n, mix(dwSky(lc), mix(c * vec3(1.02, .98, .96), dwSky(lc), .35), smoothstep(1.1, 1.6, uDP)), uDW); }',
    '    else {',
    '      vec3 f = c; float late = 1. - (1. - uNT) * (1. - uDW), snow = smoothstep(.4, .5, lc) * step(q.y, 400.) * (1. - m.g);',
    '      float E = 260. + 82. * pow(max(1. - late, 0.), .8); vec3 cr = mix(c, c * vec3(.95, .68, .8), .85 * pow(late, 1.3)), co = mix(vec3(.455, .298, .416), vec3(.565, .376, .494), clamp((lc - .45) * 5., 0., 1.));',   // (the last sun climbs to the summit)
    '      f = mix(c, mix(cr, co, smoothstep(E - 2., E + 2., q.y)), snow * min(1., late * 6.) * (1. - uDW)) * uFarC;',
    '      vec3 n = ntFar(f, lc), cn = ntSky(.6) * (.62 + .3 * clamp((lc - .2) / .4, 0., 1.)); n = mix(n, cn, m.g);',
    '      b = mix(f, n, uNT); vec3 dc = mix(dwSky(.6) * (.55 + .8 * lc), dwFar(c, lc, 1., q), .5); b = mix(b, mix(dwFar(f, lc, 0., q), dc, m.g), uDW);',
    '      b += vec3(.17, .115, .15) * glow(q) * uGlw;',
    '    }',
    '  }',
    '  a += add; if (uFlash.x + uFlash.y > 0.) { vec2 g = vec2((q.x - 231.) / 760., (440. - q.y) / 380.); vec3 fl = g.x > 0. && g.x < 1. && g.y > 0. && g.y < 1. ? texture2D(tFlash, g).rgb * texture2D(tFlash, g).a : vec3(0.);',
    '    a += fl * .38 * uFlash.x + vec3(.753, .824, 1.) * .065 * uFlash.y; float up = texture2D(tM, vU + vec2(0., 3. / 936.)).r; b += vec3(.62, .68, .9) * max(m.r - up, 0.) * .5 * uFlash.x * step(q.y, 420.) * step(300., q.x) * step(q.x, 1000.) * (1. - step(q.y, 322.) * step(abs(q.x - 455.), 46.)) * (1. - step(q.y, 350.) * step(abs(q.x - 774.), 28.)); }',
    '  gl_FragColor = vec4(mix(a, b, m.r), uA); }'].join('\n');
  var TOWN = FS + [
    '', 'void main() { vec2 q = vec2(-60. + vU.x * 1576., 720. - vU.y * 300.); vec4 t = texture2D(tA, vU); vec3 c = t.rgb; if (t.a < .004) discard; vec4 i = texture2D(tId, vU); vec3 o = c, l = vec3(0.);',
    '  float id = floor(i.r * 255. + .5) + 256. * floor(i.g * 255. + .5);',
    '  if (id > .5) { o = texture2D(tOff, vU).rgb; float ph = fract(id * .618034), p = ph * 6.2832, dp = clamp((600. - q.y) / 100., 0., 1.);',
    '    float n = (.5 + .25 * sin(uTime * (1.3 + .1 * floor(20. * fract(ph * 7.1))) + p) + .25 * sin(uTime * (3.1 + .1 * floor(25. * fract(ph * 13.7))) + p * 2.7)) * uShim;',   // (the air's shimmer, the more the farther)
    '    l = (1. - .6 * uNT * (1. - smoothstep(20., 34., abs(q.x - 703.))) * step(500., q.y)) * (c - o) * max(texture2D(tOn, vec2((mod(id, 32.) + .5) / 32., (floor(id / 32.) + .5) / 32.)).r, step(i.b, .7)) * (1. - (.025 + .055 * dp) * n); }',
    '  float L = dot(o, W); vec3 b = o;',
    '  if (uNT + uDW > 0.) { b = o * uFarC; b = mix(b, ntFar(b, L), uNT); b = mix(b, dwFar(b, L, 1., q), uDW); b += vec3(.17, .115, .15) * glow(q) * uGlw * .8; } l *= uLit;',
    '  gl_FragColor = vec4(b + l, t.a * uA); }'].join('\n');
  // the panorama all round: the same, each direction read as the painting's px (behind one's back: as the sky at that height)
  var PANO = FS + [
    '', 'vec3 sky0(vec2 u) { return texture2D(tA, u).rgb; }',
    'vec2 uvOf(vec2 q) { float lon = atan((q.x - 700.) / 959.5), el = atan((615. - q.y) / 959.5 * cos(lon)); return vec2(.5 + lon / 6.283185, .5 + el / 3.141593); }',
    'void main() { float lon = (vU.x - .5) * 6.283185, el = (vU.y - .5) * 3.141593, cl = max(cos(lon), .12); vec2 q = vec2(700. + 959.5 * tan(clamp(lon, -1.45, 1.45)), 615. - 959.5 * tan(el) / cl); if (abs(lon) > 1.2) q.y = 615. - 959.5 * tan(el) / .362;',
    '  vec3 c = texture2D(tA, vU).rgb, m = texture2D(tM, vU).rgb, add = vec3(0.), s = c, l = vec3(0.); float id = floor(m.b * 255. + .5);',
    '  if (id > 253.) { float x0 = 1922. / 4096., x1 = 1964. / 4096.; s = mix(sky0(vec2(x0, vU.y)), sky0(vec2(x1, vU.y)), clamp((vU.x - x0) / (x1 - x0), 0., 1.)); if (uMoon.x + uMoon.y < .5) add = (c - s) * uMoon.z * uMoonT; }',
    '  else if (id > .5 && m.r < .5) { vec2 d = vec2(5. / 4096., 0.); s = min(sky0(vU - d), sky0(vU + d)); add = (c - s) * texture2D(tStar, vec2((mod(id, 17.) + .5) / 32., .5)).r * 3.; }',
    '  else if (id > .5) { vec3 o = texture2D(tOff, vec2((vU.x * 4096. - 1400.) / 1360., (vU.y * 2048. - 968.) / 220.)).rgb; float p = fract(id * .618034) * 6.2832, n = (.5 + .25 * sin(uTime * (1.3 + .1 * mod(id, 20.)) + p) + .25 * sin(uTime * (3.1 + .1 * mod(id, 25.)) + p * 2.7)) * uShim;',
    '    l = (1. - .6 * uNT * (1. - smoothstep(20., 34., abs(q.x - 703.))) * step(500., q.y)) * max(c - o, 0.) * texture2D(tOn, vec2((mod(id * 2., 32.) + .5) / 32., (floor(id * 2. / 32.) + .5) / 32.)).r * (1. - .05 * n); c = min(c, o); }',
    '  if (uMoon.x + uMoon.y >= .5 && abs(lon) < 1.) { vec2 r = q - uMoon.xy; if (uMoon.z > 0. && r.x > 526. && r.x < 582. && r.y > 36. && r.y < 136.) { vec2 w = uvOf(r); float x0 = 1922. / 4096., x1 = 1964. / 4096.;',
    '    vec3 b = mix(sky0(vec2(x0, w.y)), sky0(vec2(x1, w.y)), clamp((w.x - x0) / (x1 - x0), 0., 1.)); add += max(sky0(w) - b, 0.) * uMoon.z * uMoonT; } }',
    '  float L = dot(s, W), lc = dot(c, W); vec3 a = s, b = c;',
    '  if (uNT + uDW > 0.) {',
    '    a = mix(mix(s * uSkyC, ntSky(L), uNT), dwSky(L), uDW); bool tower = abs(q.x - 455.) < 45. && q.y < 322.;',
    '    if (tower) b = mix(mix(c * uSkyC, ntSky(lc), uNT), mix(dwSky(lc), mix(c * vec3(1.02, .98, .96), dwSky(lc), .35), smoothstep(1.1, 1.6, uDP)), uDW);',
    '    else {',
    '      float town = smoothstep(470., 520., q.y), late = 1. - (1. - uNT) * (1. - uDW), snow = smoothstep(.4, .5, lc) * step(q.y, 400.) * (1. - m.g) * step(abs(q.x - 610.), 260.), E = 260. + 82. * pow(max(1. - late, 0.), .8);',
    '      vec3 cr = mix(c, c * vec3(.95, .68, .8), .85 * pow(late, 1.3)), co = mix(vec3(.455, .298, .416), vec3(.565, .376, .494), clamp((lc - .45) * 5., 0., 1.)), f = mix(c, mix(cr, co, smoothstep(E - 2., E + 2., q.y)), snow * min(1., late * 6.) * (1. - uDW)) * uFarC;',
    '      vec3 n = mix(ntFar(f, lc), ntSky(.6) * (.62 + .3 * clamp((lc - .2) / .4, 0., 1.)), m.g), dc = mix(dwSky(.6) * (.55 + .8 * lc), dwFar(c, lc, 1., q), .5);',
    '      b = mix(f, n, uNT); b = mix(b, mix(dwFar(f, lc, town, q), dc, m.g), uDW); b += vec3(.17, .115, .15) * glow(q) * uGlw * step(abs(lon), 1.2);',
    '    }',
    '  }',
    '  a += add; if (uFlash.x + uFlash.y > 0.) { vec2 g = vec2((q.x - 231.) / 760., (440. - q.y) / 380.); vec4 t = abs(lon) < 1.2 && g.x > 0. && g.x < 1. && g.y > 0. && g.y < 1. ? texture2D(tFlash, g) : vec4(0.);',
    '    a += t.rgb * t.a * .38 * uFlash.x + vec3(.753, .824, 1.) * .065 * uFlash.y; float up = texture2D(tM, vU + vec2(0., 2. / 2048.)).r; b += vec3(.62, .68, .9) * max(m.r - up, 0.) * .5 * uFlash.x * step(q.y, 420.) * step(300., q.x) * step(q.x, 1000.) * (1. - step(q.y, 322.) * step(abs(q.x - 455.), 46.)) * (1. - step(q.y, 350.) * step(abs(q.x - 774.), 28.)); }',
    '  gl_FragColor = vec4(mix(a, b, m.r) + l * uLit, uA); }'].join('\n');
  var VS = 'varying vec2 vU; void main() { vU = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }';

  LIVE.hours = function (live, v) {
    LIVE.zones(v, live.bag); var on = true;
    var core = live.lights, clk = live.clock, still = live.reduced, bag = live.bag, L = {}, g3 = [0, 0, 0], whole = false;
    var tex = function (u, near, done) { var t = new T.TextureLoader().load(u, done); if (near) { t.magFilter = t.minFilter = T.NearestFilter; } else t.minFilter = T.LinearFilter; t.generateMipmaps = false; bag.add(function () { t.dispose(); }); return t; };
    live.texture = tex;
    // a picture of the painting put back in the street, at its depth (px box, metres ahead), facing the painting's eye
    live.card = function (u, x, y, w, h, Z, o) {
      var k = Z / C.F, m = new T.Mesh(new T.PlaneGeometry(w * k, h * k), new T.MeshBasicMaterial(Object.assign({ map: tex(u, true), transparent: true, depthWrite: false, opacity: 0, side: T.DoubleSide }, o || {})));
      m.material.map.encoding = T.sRGBEncoding; var p = C.toMetres(x + w / 2, y + h / 2, Z); m.position.set(p[0], p[1], p[2]); m.visible = false; m.renderOrder = 2; v.add(m);
      bag.add(function () { v.scene.remove(m); m.geometry.dispose(); m.material.dispose(); }); return m;
    };

    // ---- the register
    core.kind('study', function (u, dt) { var on = clk.openNow('study') ? 1 : 0; u.own = still || core.snap ? on : u.own + (on - u.own) * Math.min(1, dt * 3); });   // (until the man at his desk switches it himself: kind 'manual')
    core.kind('arcadeSign', function (u, dt, t) {                                  // its box, its bulbs chasing (chase: which third is bright), the tube behind the claw (claw)
      var want = clk.open('arcade') > 0.5; if (core.snap || u.on === undefined) { u.on = want; u.gT = 99; } if (want !== u.on) { u.on = want; u.gT = 0; } u.gT += dt;
      var k = still ? (u.on ? 1 : 0) : C.tube(u.on, u.gT); u.claw = 1;
      if (!still) {
        u.ct = (u.ct || 0) + dt; if (u.ct > 0.16) { u.ct = 0; u.chase = ((u.chase || 0) + 1) % 3; }
        u.next -= dt; if (u.next < 0 && !(u.hold > 0)) { u.hold = 0.4 + live.random() * 0.8; u.next = 30 + live.random() * 60; }
        if (u.hold > 0) { u.hold -= dt; if (C.stutter(t, 5.3, 0.05, 0.55)) u.claw = 0.3; }
      }
      u.bulbs = k; u.own = k * (still ? 1 : C.life(t, 5.3, 0.03));
    });
    LIGHTS.forEach(function (d) {
      var o = Object.assign({ name: d[0], kind: d[1], hours: d[2], x: d[3] }, d[4] || {});
      if (o.r) { o.rank = o.r[0] + live.random() * o.r[1]; delete o.r; }
      if (o.late) o.late = o.late === 1 ? 21.75 + live.random() * 1.25 : 22.75 + live.random() * 1.75; else delete o.late;
      if (d[0] === 'b_top') o.rank = 0.24 + live.random() * 0.22;
      L[d[0]] = core.add(o);
    });
    L.arcade_sign.next = 20 + live.random() * 40;
    L.narrow = core.add({ name: 'narrow', kind: 'follow', of: L.balcony, x: 1228 });
    L.cabinets = core.add({ name: 'cabinets', kind: 'steady', x: 1406 });   // (the arcade's machines: never off, as on the site)
    L.arcade_room = core.add({ name: 'arcade_room', kind: 'steady', hours: 'arcade', x: 1406 });
    if (clk.sky.day < 1 && !still && live.random() < 0.6 && clk.within(17.5, 26)) { L.naru_room.on = true; L.naru_room.own = 1; L.naru_room.next = 240 * live.random(); }   // (later than the painted dusk: as a street under way)

    // ---- what the baked pieces do not have: lit panes and small lights, as painted on the site
    var A = live.assets, extra = { naru_room: live.card(A + 'win_naru_side.webp', 1300, 128, 58, 60, 8.285), naru_bath: live.card(A + 'win_naru_bath.webp', 1389, 118, 35, 22, 8.285), roof: live.card(A + 'roof_lights.webp', 1172, 34, 70, 26, 11.1) };
    var heal = { t: -1, next: 30 + live.random() * 60, m: [] }, hg = new T.PlaneGeometry(0.035, 0.035);
    [[880, 614], [882, 614], [884, 614], [880, 616], [882, 616], [884, 616]].forEach(function (p) {   // the healing machine behind the Center's door
      var m = new T.Mesh(hg, new T.MeshBasicMaterial({ color: 0xff5a4a, transparent: true, depthWrite: false })), q = C.toMetres(p[0], p[1], 25.28); m.position.set(q[0], q[1], q[2]); m.visible = false; v.add(m); heal.m.push(m);
      bag.add(function () { v.scene.remove(m); m.material.dispose(); });
    });
    bag.add(function () { hg.dispose(); });
    function stepHeal(dt) {                                                        // in the small hours: one by one, three blinks, dark
      var H = heal, i, on = -1;
      if (H.t < 0) { if (still || clk.centerNight() <= 0.5 || (H.next -= dt) > 0) return; H.t = 0; }
      H.t += dt; i = Math.floor(H.t / 0.35); on = i < 6 ? i + 1 : i < 12 ? (i % 2 ? 0 : 6) : -1;
      for (var k = 0; k < 6; k++) H.m[k].visible = k < on && L.center.power > 0.5;
      if (on < 0) { H.t = -1; H.next = 40 + live.random() * 60; }
    }

    // ---- the lit air under the street lamp (night only): the 2D cone's own light, on an upright card that turns to the eye
    var P = new T.Vector3(1.717, 5.63, -9), cone = null;
    (function () {
      var U = { uK: { value: 0 }, uH: { value: P.y } };
      cone = new T.Mesh(new T.PlaneGeometry(4.6, P.y), new T.ShaderMaterial({ uniforms: U, transparent: true, depthWrite: false, side: T.DoubleSide, blending: T.CustomBlending, blendSrc: T.OneFactor, blendDst: T.OneFactor,
        vertexShader: 'varying vec2 vP; void main() { vP = position.xy; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }',
        fragmentShader: 'varying vec2 vP; uniform float uK, uH; void main() { float h = uH * .5 - vP.y; float s = clamp((abs(vP.x) / (.197 + .3 * h) - .6) / .7, 0., 1.); float l = (1. - s * s * (3. - 2. * s)) / (1. + h / 4.88) * clamp((uH - h) / .43, 0., 1.);'
          + 'float a = mix(0., 4., smoothstep(.03, .2, l)); a = mix(a, 14., clamp((l - .2) / .3, 0., 1.)); a = mix(a, 24., clamp((l - .5) / .12, 0., 1.)); a = mix(a, 37., clamp((l - .62) / .2, 0., 1.)); a = mix(a, 45., clamp((l - .82) / .12, 0., 1.));'
          + 'gl_FragColor = vec4(vec3(1., .863, .737) * a / 255. * uK, 0.); }' }));
      cone.position.set(P.x, P.y / 2, P.z); cone.renderOrder = 3; cone.visible = false; v.add(cone);
      bag.add(function () { v.scene.remove(cone); cone.geometry.dispose(); cone.material.dispose(); });
    })();
    live.lampAt = P;

    // ---- the road's mists (night only): flat sheets over the asphalt, thinned by a gust
    var mists = [], mt = (function () {
      var c = document.createElement('canvas'); c.width = c.height = 128; var g = c.getContext('2d'), r = g.createRadialGradient(64, 64, 5, 64, 64, 63);
      r.addColorStop(0, 'rgba(180,170,215,.5)'); r.addColorStop(.55, 'rgba(180,170,215,.24)'); r.addColorStop(1, 'rgba(180,170,215,0)'); g.fillStyle = r; g.fillRect(0, 0, 128, 128); return new T.CanvasTexture(c);
    })();
    bag.add(function () { mt.dispose(); });
    [[-1.6, 10.5, 7.5, 10, .3, .13], [1.5, 12.5, 6, 11, .24, .19], [-.8, 25, 7.5, 12, .27, .15], [.8, 37, 7, 10, .24, .17], [0, -5, 7.5, 12, .27, .16], [-.6, -19, 7.5, 12, .27, .14]].forEach(function (d, i) {
      for (var k = 0, n = live.lite || i > 1 ? 1 : 2; k < n; k++) {
        var m = new T.Mesh(new T.PlaneGeometry(d[2], d[3]).rotateX(-Math.PI / 2), new T.MeshBasicMaterial({ map: mt, transparent: true, depthWrite: false, opacity: 0 }));
        m.position.set(d[0], .22 + .3 * k, -d[1]); m.renderOrder = 2; m.visible = false; m.userData = { x: d[0], o: d[4] / n, dr: d[5], ph: 2.1 * (i + 1) }; v.add(m); mists.push(m);
        (function (m) { bag.add(function () { v.scene.remove(m); m.geometry.dispose(); m.material.dispose(); }); })(m);
      }
    });

    // ---- the far view
    var far = live.far = { on: false, U: null, town: new Uint8Array(32 * 32 * 4).fill(255), star: new Uint8Array(32 * 4).fill(85), pow: 1 }, was = [];
    (function () {
      var one = function (d, w, h) { var t = new T.DataTexture(d, w, h, T.RGBAFormat); t.magFilter = t.minFilter = T.NearestFilter; t.generateMipmaps = false; t.needsUpdate = true; bag.add(function () { t.dispose(); }); return t; };
      var U = far.U = { uSkyC: { value: new T.Vector3(1, 1, 1) }, uFarC: { value: new T.Vector3(1, 1, 1) }, uSun: { value: new T.Vector4(252, 7, 0, 0) }, uNT: { value: 0 }, uDW: { value: 0 }, uDP: { value: 0 }, uGlw: { value: 0 }, uLit: { value: 1 }, uTime: { value: 0 }, uShim: { value: still ? 0 : 1 },
        uMoon: { value: new T.Vector4(0, 0, 1, 0) }, uMoonT: { value: new T.Vector3(1, 1, 1) }, uFlash: { value: new T.Vector3(0, 0, 0) },
        tM: { value: tex(live.base + 'far/sky_mask.webp', true) }, tStar: { value: one(far.star, 32, 1) }, tOn: { value: one(far.town, 32, 32) }, tFlash: { value: one(new Uint8Array(4), 1, 1) } };
      v.scene.children.forEach(function (o) {
        var im = o.isMesh && o.material.map && o.material.map.image, src = im && im.src || '', town = /ville\.webp/.test(src), pano = /panorama/.test(src);
        if (!town && !pano && !/ciel\.webp/.test(src)) return;
        var V = Object.assign({}, U, { tA: { value: o.material.map }, uA: { value: 1 } });
        if (town) { V.tId = { value: tex(live.base + 'far/town_ids.webp', true) }; V.tOff = { value: tex(live.base + 'far/town_off.webp') }; }
        if (pano) { V.tM = { value: tex(live.base + 'far/pano_mask.webp', true) }; V.tOff = { value: tex(live.base + 'far/pano_off.webp') }; }
        var m = new T.ShaderMaterial({ uniforms: V, vertexShader: VS, fragmentShader: town ? TOWN : pano ? PANO : SKY, transparent: !pano, depthWrite: false, depthTest: !pano, side: pano ? T.DoubleSide : T.FrontSide });
        o.onBeforeRender = function () { V.uA.value = this.material.opacity; };     // (the page fades the painting's own far pictures away from its place)
        was.push([o, o.material, m]); far.on = true; if (town) far.card = o; else if (pano) far.round = o; else far.sky = o;
      });
      var wait = setInterval(function () { if (was.every(function (w) { var u = w[2].uniforms; return ['tM', 'tOff', 'tId'].every(function (k) { return !u[k] || u[k].value.image && u[k].value.image.width; }); })) { clearInterval(wait); if (on) was.forEach(function (w) { w[0].material = w[2]; }); far.ready = true; } }, 50);   // (the pictures in: then the change, seen by no one)
      bag.add(function () { clearInterval(wait); was.forEach(function (w) { w[0].material = w[1]; w[2].dispose(); }); });
    })();
    var bg = v.scene.background && v.scene.background.isColor ? v.scene.background : null, bg0 = bg && bg.clone(), cherry = [];
    function late() { v.scene.traverse(function (o) { if (o.isMesh && /^tree_cherry/.test(o.name)) cherry.push(v.tint(o.material)); }); whole = true; told = {}; sky3[0] = 0; }   // (the pieces that come last take the hour too)
    if (v.whole) late(); else bag.on(window, 'viewer-whole', late);

    var sky3 = [0, 0, 0];
    function skyStep() {
      var s = clk.sky, U = far.U; grade('sky', s, g3); U.uSkyC.value.set(g3[0], g3[1], g3[2]); grade('fuji', s, g3); U.uFarC.value.set(g3[0], g3[1], g3[2]);
      var f0 = g3[0], f1 = g3[1], f2 = g3[2], i;
      U.uNT.value = s.nt; U.uDW.value = s.dw; U.uDP.value = s.dp; U.uSun.value.set(s.sunY, s.sunSoft, s.sunK, s.sunOn); U.uGlw.value = s.nt * (1 - s.dw) * far.pow; U.uLit.value = s.far * far.pow; U.uTime.value = still ? 0 : live.t % (20 * Math.PI);
      grade('city', s, g3); if (sky3[0] !== g3[0] || sky3[1] !== g3[1] || sky3[2] !== g3[2]) { for (i = 0; i < 3; i++) sky3[i] = g3[i]; v.sky(Math.pow(g3[0], 2.2), Math.pow(g3[1], 2.2), Math.pow(g3[2], 2.2), 1); for (i = 0; i < cherry.length; i++) cherry[i].set(Math.pow(f0 / g3[0], 2.2), Math.pow(f1 / g3[1], 2.2), Math.pow(f2 / g3[2], 2.2)); } v.sun(s.nt * (1 - s.dw), s.dw, Math.max(0, Math.min(1, s.dp - 1)));
      if (bg) bg.setRGB(back(s, bg0.r, .0863, .1333, .2353, .2902), back(s, bg0.g, .0784, .1569, .3216, .4235), back(s, bg0.b, .2039, .3608, .5882, .7059));   // (what is behind everything: the zenith's colour)
    }
    function back(s, a, n, e, f, h) { var w = e + (f - e) * Math.min(1, s.dp) + (h - f) * Math.max(0, s.dp - 1); a += (n - a) * s.nt; return a + (w - a) * s.dw; }
    var told = {}, rail = -1;
    function put(n, k, f, zone) { if (zone) k /= zone; var t = told[n]; if (t === undefined || Math.abs(t - k) > .006 * Math.max(1, k) || (k === 1 || k < .013) && t !== k) { told[n] = k; f(n, k); } }   // (the page's own calls go over every picture: only when it shows)
    function dark(a, k) { return a + (1 - a) * k; }                                // (never black: the street's light on an unlit screen)
    var pw = {}, cabs = v.info.screens.filter(function (n) { return /^screen_(arcade|claw|fuse)/.test(n); });
    function lightStep(dt) {
      for (var z in ZONES) v.fine(z, L[ZONES[z]].level);
      for (z in KIT) { var K = KIT[z], a = 0; for (var i = 0; i < K.length; i++) a += L[K[i]].level; put(z, pw[z] = Math.max(.04, a / K.length), v.power); }   // (never quite nothing: what has its own light divides by it)
      v.fine('rail', rail = still || rail < 0 ? clk.night.home : rail + (clk.night.home - rail) * Math.min(1, dt / 30));   // (the railing at the street's end: a dark line once the town behind it sleeps)
      v.fine('b_mid', 1 + 1.2 * L.b_mid.level);                                   // (its room is baked nearly dark: a television's light comes over it)
      if (L.vending.fail) v.fine('vending', L.vending.level * (1 - 0.3 * L.vending.fail));
      v.fine('ramen_lanterns', (L.ramen_lantern_1.level + L.ramen_lantern_2.level) / 2);
      for (var n in THINGS) { var d = THINGS[n]; put(n, dark(n === 'screen_giant' ? .03 : .012, L[d[0]].level), v.light, pw[d[1]]); }
      for (i = 0; i < cabs.length; i++) put(cabs[i], dark(.012, L.cabinets.level), v.light, pw.arcade);
      var S = L.arcade_sign, f = .03 + .97 * S.level, k;
      put('light_game_letters', f, v.light, pw.arcade); put('light_game_band', f, v.light, pw.arcade); put('light_game_claw', f * S.claw, v.light, pw.arcade);
      for (k = 0; k < 3; k++) put(BULBS[k], .03 + .97 * S.bulbs * S.power * (still || S.chase === k ? 1 : .45), v.light, pw.arcade);
      extra.roof.rotation.y = Math.atan2(v.camera.position.x - extra.roof.position.x, v.camera.position.z - extra.roof.position.z);   // (a few small lights: toward the eye, never an edge)
      for (n in extra) { var u = L[n], m = extra[n], c = u.color; m.visible = u.level > .004; m.material.opacity = u.level; if (c) m.material.color.setRGB(c[0], c[1], c[2]); }
      for (k = 0; k < folk.length; k++) { var w = folk[k], o = w.o, lv = o.moved ? 1 : .04 + .96 * L[w.l].level; if (lv !== w.k) { w.k = lv; for (var j = 0; j < w.m.length; j++) w.m[j].setScalar(lv); } }
      stepHeal(dt);
    }
    // the people inside a shop are lit by it, while they stand at their painted place (who is there at which hour: the characters' own scripts)
    var folk = (v.people || []).filter(function (o) { return INSIDE[o.name]; }).map(function (o) { var m = []; o.body.traverse(function (b) { if (b.isMesh) m.push(v.tint(b.material)); }); return { o: o, l: INSIDE[o.name], m: m, k: 1 }; });
    var BULBS = ['light_game_bulbs_a', 'light_game_bulbs_b', 'light_game_bulbs_c'];
    return {
      lights: L,
      step: function (dt, t) {
        skyStep(); lightStep(dt);
        var s = clk.sky, ng = 1 - s.day, e = v.camera.position, d = Math.hypot(e.x - P.x, e.z - P.z);
        cone.material.uniforms.uK.value = L.lamp.level * ng * C.smooth(.6, 3, d); cone.visible = cone.material.uniforms.uK.value > .003; if (cone.visible) cone.rotation.y = Math.atan2(e.x - P.x, e.z - P.z);
        grade('mist', s, g3);
        for (var i = 0; i < mists.length; i++) { var m = mists[i], u = m.userData; m.position.x = u.x + Math.sin(t * .13 + u.ph) * u.dr; m.material.opacity = u.o * (1 - .35 * live.wind.k) * (.92 + .08 * Math.sin(t * .21 + u.ph)) * ng; m.visible = m.material.opacity > .003; m.material.color.setRGB(g3[0], g3[1], g3[2]); }
      },
      show: function (yes) { on = yes;                                                        // (its switch: off, the painted dusk)
        was.forEach(function (w) { var m = on && far.ready ? w[2] : w[1]; m.opacity = w[0].material.opacity; w[0].material = m; }); if (on) return;
        v.fineZones.forEach(function (z) { v.fine(z, 1); }); v.power('all', 1); v.sky(1, 1, 1, 1); told = {}; sky3[0] = 0; v.sun(0, 0, 0); for (var n in THINGS) v.light(n, 1); cabs.forEach(function (n) { v.light(n, 1); }); BULBS.concat('light_game_letters', 'light_game_band', 'light_game_claw').forEach(function (n) { v.light(n, 1); });
        cone.visible = false; mists.forEach(function (m) { m.visible = false; }); for (n in extra) extra[n].visible = false; heal.m.forEach(function (m) { m.visible = false; }); cherry.forEach(function (m) { m.set(1, 1, 1); }); if (bg) bg.copy(bg0); folk.forEach(function (w) { w.k = -1; w.m.forEach(function (m) { m.setScalar(1); }); });
      }
    };
  };
})();
