# The clicks and secrets of the street (`tools/world/secrets/`)

What the 2D site hides, in the built street: open `index.html` from a server at the root of the repository. The walking page and the living
street (`../live/`) come first, as they stand, then these. `?do=<name>` does a thing, `?at=<name>` stands before it, `?points=9000`,
`?lang=en`, `?secrets=clear` forgets this browser's finds; the living street's own switches work too (`?hour=22 ?still=1 ?lite=1`).

| file | what |
|---|---|
| `extract.js` | cuts the site's windows out of `origin/main` into `panels.js` and `panels.css` (run it again when the site changes; it stops if a piece has moved) |
| `core.js` | plain logic: who answers a click first, how big a target is, the power cut's wave, the sky's angles |
| `walls.js` | the walls in a flat grid: what one sees from where, at next to no cost |
| `router.js` | the table of targets in metres, the click, the hint (E or a hand), the keys while a window is open |
| `power.js` | the blackout and the wave of light |
| `sky.js` | the code's fireworks, the gold shell, the sixteen stars, Mars |
| `flyer.js` | the sheet of paper that falls |
| `things.js` | the arcade's screens, the drinks machines, the card, the plaque, the dome camera, the cherry tree, the computers |
| `cameras.js` | the monitor's six real cameras |
| `red.js` | the red night, from `live.clock.red` and each light's `red` |
| `page.js` | joins them: `window.secrets` (event `secrets-ready`) |

Names for `?do=`: `arcade claw fuses fuses-grey pc terminal secret valorant documents konami om star stars mars flyer fly soda-jugg
soda-tap soda-speed center-pc slab heal tree shake plaque cameras switch red blackout shell list`; the places to stand have the targets' names.

```js
secrets.router.add({name, kind, box: [x0, y0, ahead0, x1, y1, ahead1], max, near, act: (event) => { ... }, at: [x, ahead, yaw, pitch]});
secrets.opened();                       // a window is open: the walk hears no key
secrets.panels.foundSecret('killua');   // the counter; its keys are the site's
addEventListener('finale-asked', ...);  // the red MAIN lever, armed by the year once the eleven are found: secrets.asked
secrets.hold(true); secrets.go(1.5);    // a proof: all waits, then moves by hand
```

`node test.js`: the plain logic. `node check.js`: every item opened in a headless browser, no error in its console.
