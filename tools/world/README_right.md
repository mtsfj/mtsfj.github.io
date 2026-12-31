# The street's right side in 3D (`right.glb`)

`blender -b --factory-startup -P tools/world/part_right.py` (Blender 5.3.1) writes `assets/world_parts/right.glb`, the same
bytes each run. Camera: tools/zombie_sol.py's model B (f 959.5 px, principal point = vanishing point (700, 615), eye
1.41 m, level, no roll: a shifted lens). glTF in metres, y up, the eye at (0, 1.41, 0) looking along -z.

What is in it (each mesh `right_*`, extras `kind`):

| mesh | what | depth |
|---|---|---|
| `pole` | the street pole, its trace COCC (street.js), a flattened round section per run | axis 8.89 m (its foot, row 751) |
| `pole_lamp` | the arm, its straps (tools/pole_lamp.py's own constants) and the head (alpha) | card, 8.89 m |
| `bldg_B`, `bldg_C`, `bldg_D` | the fronts on X = 4.62, tops traced from the street layer's alpha | B's far corner 18.4 m (col 941) |
| `bldg_D_end` | the dark building's end wall, face on, from the arcade's roof to its top (row 44) | 8.13 m (corner col 1245) |
| `roof_garden` | bonsai, parasol, pots on D's roof, above its roof line (holes kept) | card, X 5.62 |
| `arcade`, `arcade_far`, `arcade_eave`, `arcade_room` | GAME's front round its door, the tiled eave (0.55 m out), the room seen through the door (faces turned in, its end wall oblique as painted, about 10 m) | eave end 7.26 m |
| `arcade_sign`, `ichiraku_sign`, `ichiraku_noren`, `ichiraku_lantern_*`, `bldg_C_canopy` | signs, noren, lanterns, C's door canopy | 0.05..0.3 m out |
| `bldg_B_balcony_*`, `bldg_D_balcony*` | balconies (railing + slab as one panel) | 0.1..0.16 m out |
| `ac_unit` | the outdoor unit on the arcade's roof | ~6.6 m |
| `bicycle` | card along the wall | X 4.06 |
| `center_side`, `center_front`, `roji_floor` | the alley's far wall (the Center's side) face on, the Center's front, the alley floor | 21.4 m (col 907) to 26.1 m (col 870) |
| `center_ball`, `center_red`, `center_awning` | the Poke Ball (23.1 m), Red and Pikachu (union of his seated cells, 21.2 m), the red awning | cards |
| `snow_*` | the snow day's caps (poster_snow_settled), on the plane of what they lie on: show on snowy days only | cards |

Fronts and signs are extruded along the eye's rays (their back is their face pushed away from the eye), so from the
painting's eye their outline is exactly the painted one.
