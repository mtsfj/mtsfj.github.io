# The street's kit (`tools/world/kit.py`)

One importable file, Blender 5.3.1, no dependency. It holds the painting's camera, its dusk, the materials and the
generators, so that every part of the street looks made by the same hand. `demo_kit.py` is the example to copy.

```sh
# Blender: https://download.blender.org/release/Blender5.3/ (blender-5.3.1-linux-x64.tar.xz, check its sha256), outside the repo
blender -b --factory-startup --python tools/world/demo_kit.py -- --preview --only front,close --out /tmp/p
```

```python
import sys; sys.path.insert(0, 'tools/world'); import kit
kit.new_scene(); kit.painting_camera(); kit.evening_light()
at, w, h = kit.front_rect((1117, 440, 1270, 740))            # a poster rectangle read on the right-hand fronts (X = 4.62)
wall = kit.boards_wall(w, h, colour=(1125, 500, 1145, 690), at=at, face='-X', openings=[(-.4, 0, .5, 2.1)])
kit.render_proofs([wall], 'tools/world/proofs/mine', (1100, 300, 1290, 760), preview=True, only={'front', 'close'})
```

## Conventions
- X right, Y ahead, Z up, metres. Road z = 0, sidewalks `WALK` = 0.15, kerbs |X| = `KERB` = 2.80, fronts `XR` = 4.62, `XL` = -5.45.
- A generator's front looks towards **-Y**, X is its width, its origin the bottom middle of its back (the wall's plane), unless
  its docstring says otherwise. `at` puts it, `face` turns it: `'-Y'` towards the painting's eye, `'-X'` a right-hand front,
  `'+X'` a left-hand one, or degrees. `seed` changes its irregularities, `coll` is the collection it goes in.
- A door or a window needs a hole in its wall: `openings=[(x0, z0, x1, z1), ...]`, x from the wall's middle.
- Every generator returns **one object** (its lamps are its children) made of real bevelled geometry on every side.
- **A colour** is a poster box `(x0, y0, x1, y1)`, `'#rrggbb'`, or a linear `(r, g, b)`. Where a colour is asked, a ready
  material does too. For a surface, a box gives the *albedo* which, under `evening_light()`, looks as the box does
  (`albedo(box)`); for a light, the emission which does (`glow(box)`). `sample_colour(box)` is the plain mean colour.
- Light the parts with `evening_light()` only, plus the lamps that the generators bring. Don't change the view transform.

## What there is
| | |
|---|---|
| pixels | `px_ray` `on_depth` `on_ground` `on_x` `front_rect` `to_px` |
| colours | `sample_colour` `albedo` `glow` `display_to_scene` |
| scene | `new_scene` `painting_camera` `evening_light(strength, afterglow, fill, haze, bloom)` |
| materials | `aged_boards` `painted_wood` `varnished_wood` `plaster` `concrete` `stone` `asphalt(wet, puddles)` `painted_metal` `bare_metal` `galvanised` `rusty_metal` `kawara` `corrugated_metal` `glass(kind)` `tinted_glass` `water` `washi` `fabric` `neon` `lightbox` `emissive` `enamel` `ceramic` `cardboard` `plastic` `rubber` `leaf`; all but the lights and glass take `surface()`'s settings (`wear`, `grime`, `streaks`, `tone`, `flakes`, `rough`...) |
| building | `lit_room` `boards_wall` `plain_wall` `kawara_roof` `gutter` `window` `shoji_door` `wooden_door` `balcony` `corrugated_sheet` `awning` `lattice` `shutter` `step` `room(kind)` `paving` `road` `puddle` `marking` |
| signs, lamps | `letters_from_poster` `sign_box` `text` `neon_text` `noren` `paper_lantern` `wall_lamp` |
| fittings | `ac_unit` `electric_meter` `pipes` `vent` `utility_pole` `cable`; `on_wall(wall, u, z)` hangs any of them, or a lamp or a sign, flush on a wall |
| small things | `stock(w, h, d, rows, kinds)` (shelves already filled), `cup` `sake_set` `can` `plate(food)` `teapot` `snack_bag` `soy` `books` `framed_print` `pendant` `potted_plant` `crate` `bottle` `bowl` `jar` `carton` `stool` `menu_board` |
| proofs | `render_proofs` `interior` `check_exposure` `shot` `view_camera` `bake_glb` `export_glb` |

`proofs/kit/catalogue_small.png` and `catalogue_wall.png` show them.

## Your own shapes
`b = kit.Build('name', seed)`, then `b.box` `b.cyl` `b.lathe` `b.tube` `b.sheet` `b.prism` `b.text` `b.light`, each with a
material, and `b.done(at, face)`. Each solid gets its rounded edges, its grain along its length, its own tone and the
distance to its edges: the materials wear and dirty them. `smooth_path` and `bend_path` make curves for tubes. A mesh of
yours made without `Build` still takes the materials (without edge wear).

## The painting's own letters
Where the poster shows lettering, use it, not a font: `kit.letters_from_poster('ichiraku', mode='neon')` traces the painted
signs and sets them, as geometry, exactly where they are painted (or at `at`, `face`, `height`). Modes `'neon'`, `'painted'`,
`'raised'`. Names: `ichiraku` `ichiraku_noren` `dagashi` `karate` `shingenryu` `oden` `game` `game_center` `tomare`; or any
poster box with its `plane`, `ink` and `paper` colours. Anywhere a text is asked, `'@dagashi'` writes them:
`sign_box(1.5, .45, text_='@dagashi', text_h=.2)`, `noren(..., text_='@ichiraku_noren')`. `karate`, `shingenryu` and
`ichiraku_noren` are only 8 to 15 pixels a sign in the poster, too few to trace: theirs are the font's signs, set in each
painted sign's exact place and size. See `proofs/kit/letters.png` (left: the kit, right: the poster).

## Matching the painting
The light is calibrated: the sky comes out within 4 % of the poster's, row by row, and a wall whose colour is a poster box
comes out as that box, in the shade (about 10 %). Check each main surface after `front.png`:
`kit.check_exposure('.../front.png', (1330, 200, 1440, 300))`, aim at x0.8 to x1.2. When it is off, change the surface's
colour (`kit.albedo(box, .8)`) or the lamp next to it, never the light of the evening.
Hang things with `on_wall`: `kit.wall_lamp(**kit.on_wall(wall, .8, 2.2))`; nothing may float.

## What the critics always ask
- **No flat silhouettes.** Every small thing has its generator, real glass and liquid included; `stock()` fills a shelf,
  `room(w, d, h, 'ramen' | 'shop' | 'living')` a whole interior.
- **Behind every lit window there is a room, never a picture of one** (the owner's rule: nothing that pretends on a window,
  even if it departs from the painting). `window(..., lit='#f2b060', seed=3)` builds it: `lit_room`, 1.8 m deep by default,
  furnished in volume, with its own lamp, its walls and its things drawn from the seed. Kinds (`room_kind=`): `kitchen`
  `bedroom` `tatami` `office` `storage` `bathroom` (the window takes frosted glass) `stairs` `workshop` `library` `laundry`
  `music` `dining`; `room=` its depth, `room_w=` its width, `sill_h=` the sill's height over its floor. One room behind
  several openings: `lit_room(w, h, d, kind)` once, and the windows without `lit`. Nobody home: no `lit`, curtains drawn or
  frosted glass. Shops: `room(w, d, h, 'ramen' | 'shop' | 'living')`. `proofs/kit/lit_rooms.png` shows the twelve.
- **Prove it**: `render_proofs` also makes `window_angle.png` (each room through its window, at 45 degrees) and `room.png` (from
  inside).
- **Signs and screens keep their pure colours**: `emissive`, `lightbox` and `neon` given as `'#rrggbb'` or a poster box come out
  on the screen as that very colour, bright cyan, green and magenta included (yellow stops at about 205 190 60). Don't
  brighten them with `strength`, which bleaches them. Works once `evening_light()` has been called.
- **Wet ground**: `paving(puddles=.35)` and `road()` have standing water that mirrors the lamps; `puddle(w, d)` lays one where
  the painting has it.

## To the browser
`kit.bake_glb(part, 'folder/x.glb', size=2048, tris=42000)` makes one light mesh and one WebP with the colours and the
evening's light in it, already in screen colours: the page needs no lamp and no shader. The demo shop with its four
furnished rooms: 396 000 faces to 60 000 triangles (`tris=60000`), 2.3 MB (0.5 of it the picture), 3 draws, about 9 minutes
on four cores; `size=1024, samples=6` takes 4, for a try.
- It bakes the light of the scene as it stands: do it in the assembled street. The ground goes apart.
- Hidden faces go, the kit's boxes are folded to six exact sides, the rest is thinned. The rooms stay, in volume: each of
  their faces is asked whether it is seen through a pane (`glass()`) or an opening. Flat lettering, lantern ribs and nails are
  only in the picture, where faces with lettering get more room; `b.flat = True` does it for your own details. A cloth with
  lettering is kept as it hangs (`b.sheet(..., whole=True)`).
- **Objects named `screen_*` and `light_*` are left apart**, not baked, under their names: `Build('screen_tv')`, a plain
  `emissive` face. They light the scene while the rest is baked. A screen's picture coordinates go from 0 to 1 over its face.
- Lost: what moves with the eye (the shine of wet stone, reflections in the panes).

- `eye=(0, 0, 1.41)`: for a page which only looks from the painting's place (0.15 m round it at most). What is never seen from
  there is left out, the rest keeps its true edges and shines as it does from the scene's camera: about 25 000 triangles and
  under 1 MB a building at `size=1536, samples=9`, 5 minutes. Without it the part can be walked round.
- Stains laid on a wall: give their material `m['kit_film'] = True`, they go into the wall's picture. Clear panes made without
  the kit: `m['kit_glass'] = 'clear'`. Objects named `light_*` stay apart, `screen_*` keep their own small picture.
- `proofs/viewer_demo/` is the whole street done so, a page on its own (in French) to put on any https server; `street/` holds
  the scripts that assemble and bake it.

**`viewer/`, the trial page.** Serve the repository and open `tools/world/viewer/?dir=folder/`: it shows every `.glb` of the
folder (from `manifest.json`, which `bake_glb` writes) from the painting's exact camera, through a window: the glass is a
fixed plane 8.89 m ahead, the eye moves by 0.11 m sideways and 0.06 m in height with the pointer or the phone's tilt. It
gives images a second, triangles, draws and weight; `?bench=10` leaves them in `window.result`, `?free=1` turns round,
`?stats=0` hides them. Screens: put strips of pictures in the folder with a `screens.json`
(`{"screen_tv": {"sheet": "tv.webp", "cols": 4, "rows": 2, "frames": 8, "fps": 12, "pixel": true}}`), or from a script, after the
event `viewer-ready`: `viewer.sheet(name, {...})`, `viewer.frame(name, i)`, `viewer.light(name, 0..1)`, `viewer.find(name)`.
`GLTFLoader.js` is three.js r128's own, the site's version (MIT, `LICENSE-three.txt`).

## Good to know
- A lit window (`lit=`) is a box `room` metres deep behind the wall: give `room=.04` where an interior stands behind.
- One colour is never enough: give neighbouring boards, posts and trims two or three close tones, and put a lamp near
  anything that must be looked at.
- `preview=True` is under 30 s a still on four cores; the full proofs take about six minutes with the rooms. The orbit is made only when
  asked for (`only={'orbit'}`). `openings=[poster boxes]` adds `interior.png`: each opening x4 beside the painted one.
- The materials are procedural and glTF has no such thing: `export_glb(part, path)` writes a light web version (shapes, lamps,
  plain colours, roughness, glow, the boards' tones), not the grain and the dirt.

## The walking page's light: zones and names
`proofs/viewer_walk/` (made by `street/walk_*.py`, see `street/README.md`). Each part holds two pictures: what the sky lights, what
its lamps light. Shown: `sky x viewer.sky(r, g, b, k) + lamps x viewer.power(zone, k) x viewer.lamps(r, g, b)`, added as light, then
through the painting's view. All at 1: the painted evening. `viewer.power('all', k)`: every zone; factors may be above 1.

| zone | its part | names for `viewer.light(name, k)`, `viewer.sheet(name, ...)` |
|---|---|---|
| dojo | dojo | light_dojo_door, screen_dojo_tv |
| sweets | dagashiya (and the old lady) | |
| machines | vending | light_vending_logo, screen_vending_red |
| redhouse | kirua_house | screen_kirua_pc, screen_giant |
| oden | oden | |
| arcade | arcade | light_blade_kana, light_blade_frame, light_vend, light_claw_2, light_neon_back, light_neon_ceiling_1 to 4, light_neon_wall_pink, light_neon_wall_violet, light_game_band, _letters, _claw, light_game_bulbs_a, _b, _c, light_claw_1, light_neon_painted; screen_arcade_1 to 16, screen_arcade_office, screen_claw_1, screen_claw_2, screen_fuse |
| ichiraku | ichiraku | |
| tower | tower | |
| building_b | building_b | screen_b_desk |
| lamp | pole, bicycle (the street lamp) | |
| center | center | screen_center |
| study | end_houses, the left one above 3.9 m (and the man at his desk) | screen_study |
| end_left, end_right | end_houses, the left one below, the right one (and the cat) | |

The ground takes each zone by its share there, the three trees and the far view the sky's light alone. `viewer.zones` lists them.
For a script: `off = viewer.on('frame', f(dt, now))` (seconds, ms), `viewer.on('click', f(hit))` with `hit` = `{name, point, object,
distance}` or null (return true: taken, no character is picked up), `viewer.add(object3d, {name, pick, carry, clips, height, label})`
returning `{object, play(clip, fade), stop(), remove()}` (carry: a person one picks up, standing at its feet; clips: its
AnimationClips), `viewer.find(name)`, `viewer.stand(x, y, yaw, pitch)`, `viewer.drawing()`, `viewer.me`, events `viewer-ready` (the near
part), `viewer-whole` (all).

**One's own files.** `figures/slots.json` keeps places for characters: name, label, x, y, z (the feet; y up, -z ahead), yaw (0: looks
toward +z), height, seat (above the feet). A `.glb` dropped on the page, or chosen with the + button, is read in the browser only,
scaled to the height of the nearest free place and stands there, its `idle` clip played (`sit` on a seat, if it has one); then it is
moved like the others, Delete (« Retirer ») takes it away. A picture dropped on a flat board named `sign_*` (none in the street now) is
laid on it. Both are kept in the browser (IndexedDB). From a script: `viewer.guest(place, file)`, `viewer.board(name, file)`, `viewer.slots()`. Bodies of ordinary
materials (MeshStandard...) are lit as the place they stand in: `viewer.lit_at(x, y, z)`, the sky's light and the lamps' (read on
`ground_p.webp`), under the same `sky`, `power` and `lamps`.

**Matter** (the ground first, `street/matter_ground.py`): the light and the colour apart. A material named `matter`, extras
`{"matter": 1, "albedo", "sky", "lamps", "wet"}` (indices of textures). `albedo`: sRGB, the colour alone. `sky`, `lamps`: the light
received over pi, `kit.light_code`, smooth. `wet`: 0 dry, up to a half damp, 1 standing water. Attributes: NORMAL; TEXCOORD_0, the
pictures; TEXCOORD_1, metres on the thing itself, u along the road or the row, v across (or up a kerb's face), a new offset for each
slab; COLOR_0, bytes (normalized, as glTF wants: multiply by 255): kind (5 concrete, 6 stone, 7 asphalt), a number of its own for
each slab, 0, 255.
