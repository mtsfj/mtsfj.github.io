/* Cuts the site's own windows out of its street (origin/main: assets/street.js, index.html, assets/site.css) into panels.js and panels.css:
   their HTML, their words in both languages, their drawings, their timings, their localStorage keys, as they are. Run it again when the
   site changes:   git fetch origin main && node extract.js [a git revision, or 'here' for the files of this checkout]
   A piece is cut from the line that starts with its first text to the one that starts with its second (not included). An edit must be found
   exactly once: if the site changed there, the script stops and says where. What the pieces ask of the 2D street (its canvas, its camera,
   its power) is given by HEAD, from `H`, the 3D page's side (page.js). */
'use strict';
const fs = require('fs'), path = require('path'), { execFileSync } = require('child_process');
const root = path.join(__dirname, '../../..'), rev = process.argv[2] || 'origin/main';
const read = (f) => rev === 'here' ? fs.readFileSync(path.join(root, f), 'utf8') : execFileSync('git', ['show', rev + ':' + f], { cwd: root, maxBuffer: 1e8 }).toString();
const fail = (t) => { console.error('extract: ' + t); process.exit(1); };

const src = read('assets/street.js').replace(/\r/g, ''), lines = src.split('\n');
function line(t, from) { for (let i = from || 0; i < lines.length; i++) if (lines[i].startsWith(t)) return i; return fail('not found in street.js: ' + t); }
// a piece: [first line, line after the last, [[find, replace], ...]]; `null` for the second: the one statement that starts there
function cut([a, b, edits]) {
  const i = line(a); let j;
  if (b) j = line(b, i + 1);
  else for (j = i + 1; ; j++) { if (j > i + 400) fail('no end to ' + a); try { new Function('return async function () {' + lines.slice(i, j).join('\n') + '\n}'); break; } catch (e) { } }
  let t = lines.slice(i, j).join('\n').trimEnd();
  for (const [x, y] of edits || []) { const n = t.split(x).length - 1; if (n !== 1) fail(n + ' times instead of once in "' + a.trim().slice(0, 50) + '": ' + x); t = t.replace(x, () => y); }
  return '  // ======== street.js ' + (i + 1) + '\n' + t;
}
const LANG = "document.documentElement.lang";

const PIECES = [
  // ---- small things they all use
  ['  const lsGet = '], ['  const lsSet = '], ['  const PERKS = {'], ['  const PERK_ORDER = '], ['  const ZG = {'],
  // ---- the stars' places and the telescope
  ['  const STARS = [['],
  ['  const MARS_TXT = {', '  // ==== feature: snow (SNOW)'],
  // ---- the code typed in the street: its shells, the flyer's show
  ['  // ---- easter egg #3: the Konami code', '  // under reduced motion the flyer never falls', [
    ['const sparkMat = (sz) => new THREE.PointsMaterial(', 'const sparkMat = (sz) => H.sparks(sz || 2.4, new THREE.PointsMaterial('],
    ['function fwkCall(area, dur, go) {', 'function fwkCall(area, dur, go) { H.aim();'], ['omStatic.on = true;', 'omStatic.on = true; H.aim();'], ['fwkStatic.on = true;', 'fwkStatic.on = true; H.aim();'],
    ['P: peony(170, 46, PINK)', 'P: H.shell(46, PINK)'], ['P: peony(150, 40, GOLD)', 'P: H.shell(40, GOLD)'],
    ['blending: THREE.AdditiveBlending, depthWrite: false });\n  const PINK', 'blending: THREE.AdditiveBlending, depthWrite: false }));\n  const PINK'],
    ['const sparkScale = (r, cam) => { const t = r.getRenderTarget(); return (t ? t.width : r.domElement.width) / (cam.right - cam.left); };', 'const sparkScale = () => H.sparkScale();']]],
  ["  const KONAMI = ['arrowup'", '  // shooting stars:'],
  // ---- the drinks machine: the points, the round, the drink, the perks
  ['  // ---- `jugg`: the points, the rounds, the perk', '  function tzClick(ev)'],
  ['  function tzSoda(x)', '  tzHud();', [
    ['(P.x0 + P.x1) / 2, BZ.soda[1] - 2, P.col', '...H.sodaTag(k), P.col'],
    ['px = 2 * r.width / (camera.right - camera.left);', 'px = 2 * H.scale();']]],
  // ---- the arcade: its games' window, the fuses, the box's display, the cabinets' boot
  ['  const FZ = { sw: new Array(11)'], ['  const PXF = {', "  const BOOT_Q = "], ['  function drawBoot()'],
  ['  function arcPlay(i, kb)', '  const ARC_KB = '],
  ['  const ARC_KB = ', '  // the fuse box: a pixel panel'],
  ['  const FZ_TXT = {', "  // the street's power for the reward"],
  // ---- the gold shell behind the cherry tree
  ['  function launchShell()', '  drawArcade();', [['const P = peony(150, 38, GOLD)', 'const P = H.shell(38, GOLD)']]],
  // ---- the card, the counter and its list, MATHIS-PC
  ['  // ---- easter egg: the graded card', '  function overWin(ev)'], ['  function showSlab(ev, on)'],
  ['  const SECRETS = {', '  // ---- secrets-09:', [["document.getElementById('bio').scrollIntoView({ behavior: reduced ? 'auto' : 'smooth' });", "location.href = H.home + '#bio';"]]],
  // ---- the curious agent: in simulation until the drone exists here (its log in the terminal, its map in the trophies)
  ['  const XP_G = [', '  function xpBuild()'], ['  const xpGoal = ', '  function xpTarget(G)'], ['  function xpRecord(c, note)'], ['  function xpSave()'],
  ['  function xpLaunch()', '  function xpSimulate()', [
    ['if (reduced) { xpSimulate();', '{ xpSimulate();'], ["'(reduced motion: it ran in simulation. cat explore.log)' : '(mouvement réduit : il a couru en simulation. cat explore.log)'", "'(it ran in simulation. cat explore.log)' : '(il a couru en simulation. cat explore.log)'"]]],
  ['  function xpSimulate()'], ['  function xpLog()', '  // the terminal: a prompt'],
  ['  // the terminal: a prompt', '  const ELX = ', [["document.getElementById('contact').scrollIntoView({ behavior: reduced ? 'auto' : 'smooth' });", "location.href = H.home + '#contact';"]]],
  ['  const ELX = ', '  // the switch box: 9 x 14 px'],
  ['  function swOpen()', '  function stepSwitch()', [
    ["if (!nightSys()) return;\n", ''], ["    if (FIN.dawn >= 0) { finClear(true); return; }   // (after the finale: its morning goes, the chosen hour comes with the power)\n", '']]],
  ['  const PKPC = { apps: [', '  window.PKPC = PKPC;'],
  ["  const pcClose = pc.querySelector('.pc-x');", '  function overPC(ev)'],
  // ---- the catch: its battle, the nurse's machine, the Pokédex
  ['  const CBM = {', '  function cbXY(ev)'],
  ['  const TREE_SPR = '], ['  function treeForce(t, P)', '  function treeInit()'],                // (the rustle's gust and its three springs: things.js bends the leaves with them)
  ['  // ---- the panel: a canvas of 256 x 192', '  // ---- live water reflections'],
  // ---- the Pokémon Center's PC
  ['  const PK = { el: null', '  function setTimeOverride('],
  // ---- the cameras' monitor (its picture: cameras.js)
  ['  const R6T = {', '  function r6At(ev)'],
  ['  const R6M = {', '  function r6Pl(c, u, v)'],
  ['  function r6Paint(t)', '  function stepFeed(dt, t)'],
  ['  function r6Say()', '  CLICKS.push((ev) => {\n'.trimEnd()],
  // ---- the plaque's words
  ["  E33.tip = document.createElement('div')", "  hero.addEventListener('pointermove', (ev) => { if (ev.pointerType === 'mouse') { const o = e33In("],
  ['  const eePlate = ', '  // ---- the eleventh\'s finale, its end']
];

// what the 2D street gave them: here the screen itself (a scene px is a CSS px of the page), the living street and `H`
const HEAD = `/* Made by extract.js out of the site's street (assets/street.js): do not edit, run it again.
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
`;
const TAIL = `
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
`;
let js = HEAD + PIECES.map(cut).join('\n') + '\n' + TAIL;
js = js.replace(/url\('assets\//g, "url('\" + A_ + \"")       // (their pictures: from the site's assets, wherever the page is)
  .replace(/'assets\//g, "A_ + '").replace(/'cv\.pdf/g, "A_ + '../cv.pdf");
js = js.replace("r6Kb.addEventListener('click', () => r6Open(R6M.cam < 6 ? R6M.cam : 0, true)); hero.appendChild(r6Kb);", "r6Kb.addEventListener('click', () => r6Open(R6M.cam < 6 ? R6M.cam : 0, true)); hero.appendChild(r6Kb); r6Kb.hidden = false;");
if (/['"`]assets\//.test(js)) fail('a picture left behind: ' + js.match(/.{0,60}['"`]assets\/.{0,30}/)[0]);
try { new Function(js); } catch (e) { fs.writeFileSync('/tmp/panels_bad.js', js); fail('what was cut does not parse: ' + e.message); }
fs.writeFileSync(path.join(__dirname, 'panels.js'), js);

// ---- their styles: the rules whose every selector names one of theirs, with the tokens they use
const MINE = /\.(pc|fz|secrets|slab-tip|mars|ee-plate|cb|pk|valo-cv|r6|sw-|pc-|arc-kb)/;
function rules(css) {                                                              // the top level: [head, body]
  const out = []; css = css.replace(/\/\*[\s\S]*?\*\//g, ''); let i = 0;
  while (i < css.length) { const a = css.indexOf('{', i); if (a < 0) break; let d = 1, j = a + 1; while (d) { const c = css[j++]; if (c === '{') d++; else if (c === '}') d--; } out.push([css.slice(i, a).trim(), css.slice(a + 1, j - 1).trim()]); i = j; }
  return out;
}
function mine(css) {
  return rules(css).map(([h, b]) => {
    if (/^@media/.test(h)) { const k = mine(b); return k && h + ' {\n' + k + '\n}'; }
    if (/^@keyframes/.test(h)) return /pc-|fz-|sec-|ee-|r6-/.test(h) ? h + ' { ' + b.replace(/\s+/g, ' ') + ' }' : '';
    return MINE.test(h) && !/\.hero(?!\b)|hero-text|hero-nav/.test(h) ? h + ' { ' + b.replace(/\s+/g, ' ') + ' }' : '';
  }).filter(Boolean).join('\n');
}
const page = read('index.html'), site = read('assets/site.css'), token = rules(site).find(([h]) => h === ':root');
if (!token) fail('no :root in site.css');
const css = '/* Made by extract.js out of the site\'s own styles (index.html, assets/site.css): do not edit, run it again. */\n:root { ' + token[1].replace(/\s+/g, ' ') + ' }\n'
  + mine(page.match(/<style>([\s\S]*?)<\/style>/)[1]) + '\n' + mine(site).replace(/url\((?!['"]?(data:|assets\/))/g, 'url(assets/') + '\n';
fs.writeFileSync(path.join(__dirname, 'panels.css'), css.replace(/url\((['"]?)assets\//g, 'url($1../../../assets/'));
console.log('panels.js ' + Math.round(js.length / 1024) + ' KB, panels.css ' + Math.round(css.length / 1024) + ' KB, from ' + rev);
