/* node check.js [still] [touch] [en] : opens every item by its ?do= name in a headless browser, sees that it did something, closes it, and
   wants no error in the console. Needs playwright; serves the repository itself. About a minute. */
'use strict';
const http = require('http'), fs = require('fs'), path = require('path'), { chromium } = require('playwright');
const root = path.join(__dirname, '../../..'), has = (k) => process.argv.includes(k), TYPE = { html: 'text/html', js: 'text/javascript', css: 'text/css', json: 'application/json', webp: 'image/webp', png: 'image/png', woff2: 'font/woff2' };
const server = http.createServer((q, r) => {
  const f = path.join(root, decodeURIComponent(q.url.split('?')[0])); if (!f.startsWith(root + path.sep) || !fs.existsSync(f) || fs.statSync(f).isDirectory()) { r.writeHead(404); return r.end(); }
  r.writeHead(200, { 'content-type': TYPE[f.split('.').pop()] || 'application/octet-stream' }); fs.createReadStream(f).pipe(r);
});
// name: what must be true after it (in the page)
const open = (q) => "!!document.querySelector('" + q + "')", ITEMS = {
  arcade: '!!window.ARCADE && ARCADE.isOpen()', claw: '!!window.ARCADE && ARCADE.isOpen() && ARCADE.cur === 3', fuses: open('.fz.on'), 'fuses-grey': open('.fz.on'), pc: open('.pc.on .pc-desk'), terminal: open('.pc-sub-term'), secret: open('.pc-secret'), valorant: open('.valo-cv'), documents: open('.pc-row'),
  cameras: 'secrets.panels.R6M.open && secrets.cameras.n > 0', mars: 'secrets.panels.SC.open', stars: 'secrets.show.stars.n === 16', plaque: open('.e33-tip.on'), slab: open('.slab-tip.on'), 'center-pc': 'secrets.panels.PK.on', heal: 'secrets.panels.CBX.on', tree: 'secrets.panels.CBX.on',
  switch: open('.sw-panel:not([hidden])'), list: open('.secrets-list:not([hidden])'), 'soda-jugg': 'secrets.panels.ZG.has.jugg', 'soda-tap': 'secrets.panels.ZG.has.tap',
  red: 'secrets.redNight.on && live.clock.red > .1', konami: STILL() + " || secrets.panels.FWK.active || !!secrets.panels.FWK.want", flyer: "secrets.panels.found().indexOf('om') >= 0", shell: '!!secrets.panels.PW.shell', blackout: STILL() + ' || secrets.power.on'
};
function STILL() { return String(has('still')); }
(async () => {
  await new Promise((ok) => server.listen(0, ok));
  const b = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const c = await b.newContext({ viewport: has('touch') ? { width: 390, height: 780 } : { width: 480, height: 270 }, reducedMotion: has('still') ? 'reduce' : 'no-preference', hasTouch: has('touch'), isMobile: has('touch'), locale: has('en') ? 'en-GB' : 'fr-FR' });
  const p = await c.newPage(), bad = []; let name = 'load', n = 0;
  p.on('pageerror', (e) => bad.push(name + ': ' + e.message)); p.on('console', (m) => { if (m.type() === 'error' && !/screens\.json/.test(m.location().url)) bad.push(name + ': ' + m.text().slice(0, 200)); });
  await p.goto('http://localhost:' + server.address().port + '/tools/world/secrets/index.html?hour=19.5&season=april&seed=3&points=9000&rain=0');
  await p.waitForFunction(() => window.secrets && secrets.do && viewer.whole, null, { timeout: 90000 });
  // (a software renderer is slow: three pictures drawn for each item, enough to compile and show what it brings, the rest let go)
  await p.evaluate(() => { const gl = viewer.renderer, r = gl.render; window.drawn = 3; gl.render = function () { if (window.drawn-- > 0) r.apply(gl, arguments); }; });
  for (name of Object.keys(ITEMS)) {
    await p.evaluate((k) => { window.drawn = 3; if (!secrets.do(k)) throw new Error('nothing named ' + k); }, name).catch((e) => bad.push(name + ': ' + e.message.split('\n')[0]));
    await p.waitForFunction(ITEMS[name], null, { timeout: 8000 }).then(() => n++, () => bad.push(name + ': did nothing'));
    for (let i = 0; i < 2; i++) await p.keyboard.press('Escape');
    await p.evaluate(() => { const P = secrets.panels; if (live.clock.rTo) secrets.red(false, { fade: 0 }); P.closePC(); P.cbClose(); P.pkClose(); P.showSlab(null, false); P.E33.tipOn && P.e33Tip(null, false); document.body.click(); if (P.ZG.drink >= 0) P.ZG.drink = 9; });
    await p.waitForFunction(() => !secrets.opened(), null, { timeout: 8000 }).catch(() => bad.push(name + ': stays open'));
  }
  name = 'state'; const s = await p.evaluate(() => ({ found: secrets.panels.found(), cost: secrets.cost, kept: JSON.parse(localStorage.getItem('mtsfj-secrets')) }));
  for (const k of ['stars', 'slab', 'jugg', 'konami', 'om']) if (!s.found.includes(k) || !s.kept.includes(k)) bad.push('not counted: ' + k);
  console.log(n + ' of ' + Object.keys(ITEMS).length + ' items open; secrets found: ' + s.found.join(' ') + '; ' + s.cost.toFixed(2) + ' ms a frame here'); bad.forEach((t) => console.error('FAILED ' + t));
  await b.close(); server.close(); process.exit(bad.length ? 1 : 0);
})();
