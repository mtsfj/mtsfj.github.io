# The street's end and the backdrop (`end`)

`blender -b --factory-startup -P tools/world/part_end.py` writes `assets/world_parts/end.glb` (same bytes each run).
Camera B (tools/zombie_sol.py), not pitched: principal point (700, 615), f 959.5 px, eye (0, 1.41, 0) looking along -z.

| mesh | kind | depth | from |
|---|---|---|---|
| end_house_study (+ _tanks, _bonsai) | solid / card | front 46.5 m, 7 m deep | street_unlit alpha, columns 488-610; the maple from its red |
| end_house_right | solid | front 46.5 m, 6 m deep | gable end to us: street_unlit alpha from column 761, the eave tip (749-760) from its dark run; roof slope carried on to 885 behind the sign |
| end_plaza | solid | 46.5-52.85 m, y 0.15 | between the houses' line and the fence |
| end_railing_wall / _posts / _rails | solid / card | 52.6 m | tools/far_end.py (rows 623, 627.5, 632.5, 636-638; posts 37.5 px apart) |
| end_city_slope | solid | 170 m (row 650) to 1050 m (row 520) | sheet; depth by row from the roofs' painted size |
| end_city_skyline | backdrop | 1050 m | street_unlit alpha between the houses, rows 430-520 |
| end_cherry | card | 55 m outline, middle 2.5 m nearer | fuji_tree alpha + fuji_front (x >= 600) + fuji_aux R = 255 outside street_unlit alpha |
| end_tower / end_monolith | backdrop | 3 km / 4 km | tower.webp alpha >= 24 / e33_monolith.webp alpha |
| end_cloud_bank1..3 | backdrop | 7 km | fuji_clouds.webp top band, at FJCL_D's resting places |
| end_fuji | backdrop | ridge at 10 km (summit 3.7 km up), flanks to 7.5 km | fuji_night alpha's first row per column, flanks extended |
| end_moon / end_sky | backdrop | 29 km / dome 30 km | MOONP |

Notes for the merge: the sky dome needs a far clip plane of 35 km or more. end_house_right's hidden part (x 846-885) and the
plaza's front edge sit behind other regions' objects (the Pokemon Center, the far kerb). Solids are extruded along the
eye's rays, so from the painting's eye no side face shows (the painter drew the end houses flat).
