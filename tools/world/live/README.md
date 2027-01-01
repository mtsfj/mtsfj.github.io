# The living street (`tools/world/live/`)

What makes the built street live: the hour, the lights, the rain, the wind, the sky, with the 2D site's own numbers (`assets/street.js`).
Open `tools/world/live/index.html` from a server at the root of the repository. `?hour=21.5` holds an hour (in winter, on
Paris's clock, the sky of an hour comes earlier, as on the site: `?season=april` for the painted dusk at 19.5), `?seed=3` gives the same
street twice, `?still=1` the calm version (also `prefers-reduced-motion`), `?lite=1` the phone's (by itself on a touch screen), `?hours=0 ?wind=0 ?rain=0 ?sky=0`
switch an effect off. `node test.js` compares the core with the functions of the 2D street.

| file | what |
|---|---|
| `core.js` | clock, lights, wind, rain's lulls, stage director, seeded random, clean-up. Pure logic |
| `zones.js` | over the page's 14 zones, finer ones: `viewer.fine(zone, k)`, `viewer.fineZones`, `viewer.tint(material)` |
| `hours.js` | the lights' list, the sky and the far view by the hour, the lamp's lit air, the road's mist |
| `rain.js`, `wind.js`, `sky.js` | the effects |
| `page.js` | `LIVE.start(viewer, {hour, seed, reduced, lite, off: [...]})` puts all on a page with the kit's `viewer` |
| `far_masks.py` | reads the far pictures into `far/` (run it again if they change) |

## On the page: `window.live` (event `live-ready`)
```js
live.fx.rain.on = false;                          // a switch: hours, wind, rain, sky
live.step(dt); live.t; live.random();             // the core's own step is called for you; always draw from live.random, .in(a, b), .int(n), .pick(list)
live.bag.add(() => { ... });                      // undone by live.dispose(); also bag.on(target, 'event', f), bag.timeout(f, ms)
viewer.on('frame', (dt) => { ... });              // your own step
```

**The clock.** `live.clock.h` the visitor's hour; `clock.open('oden')` 0 shut .. 1 open, eased over 6 minutes (`openNow` true or false; names in
`clock.hours`); `clock.within(22.8, 2)`; `clock.sky.nt` how deep the night is, `.day` the daylight; `clock.night.home`, `.cars` how lively. To drive it:
`clock.set(6, 9)` goes to 6 h in 9 s, `clock.set(null, 5)` comes back. `clock.redden(true, 11)` moves `clock.red` 0..1.

**A light.** `const u = live.lights.add({name: 'my_sign', kind: 'sign', hours: 'oden', x: 486})`, then read `u.level` (0..1) each frame. Kinds: `steady lamp neon
sign tube shop vend home lantern tv room box`, `manual` (you write `u.own`), or your own,
`live.lights.kind('name', (u, dt, t) => { u.own = ... })`.
A light without `hours` is always on, but for `home tv
room`, which have a bedtime. `x` is its place in the painting's px, for the waves. `level = own x power`. A power cut writes `power` only, and the light's own life goes on beneath:
```js
for (const u of live.lights.list) u.power = lit(u.x) ? 1 : 0;      // everything baked follows: walls, ground, halos, screens, rain
live.lights.get('study').kind = 'manual';                         // his lamp: from now on the man at his desk writes .own
live.lights.burst(.5);                                            // a firework's bang: every neon stutters
```
The red night has its share ready (`clock.red`, `u.red`) but nothing paints it yet.

**The director.** Ask before an event starts; say when it ends. Places are `[x0, ahead0, x1, ahead1]` in metres on the ground, in the painting's px in the sky.
```js
if (live.stage.ask('bus', 40, {area: [[-20, 38, 20, 44]], sweep: [0, 9, 0, 0]})) start();      // its lane for 40 s at most; false: ask again later
live.stage.done('bus');
live.stage.spot('cat', 20, {area, soft: true});                    // a place only, no lane; soft: gives way to a called event
live.stage.onYield('cat', () => hide());                           // called when something with prio 2 wants the place
live.stage.hold('finale', ['bus']); live.stage.release('finale');  // closes the set, but for the names given
```
`{lane: 'sky', sky: true}` for what flies; `next = live.stage.due('bus', next)` pulls an event in when the street has been quiet for 25 s.

**The wind.** `live.wind.k`: 0 calm, 1 a gust, 1.35 a squall. `wind.x` (m/s, negative: to the picture's left), `wind.fall` the rain's speed, `wind.late(.4)` the
wind 0.4 s ago, `wind.phase` `'pull' | 'push' | 'hold' | 'release'`, `wind.n` the gust's number (to act once a gust), `wind.blow('gust')`, `wind.next = 1e9` holds them.
A thing that hangs: `const s = LIVE.spring(5.2, .14, .1, (k) => -3.6 * k * k)`, then `s.step(dt, live.wind)` gives its lean.

**The rain.** `live.rain.amount` 0..1, `live.rain.lull(40)`, `rain.held = true` no lull during a scene, `rain.thin` the finale's. `live.fx.rain.roof(x, z)` the
height of what covers a place (page's axes); call `live.fx.rain.look()` after moving a roof.

**The sky.** `live.fx.sky.strike()` lightning (`live.lightning` its light now), `.shoot()` a shooting star, `.train()` the last train. `live.far.pow` 0..1 the far city's power (windows, cars, beacons, the glow
in the valley).

**For a proof.** `live.hold(true)` stops the street, `live.go(seconds)` moves it by hand.
