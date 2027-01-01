# The street, assembled and baked

From the parts, each on its own branch, to `tools/world/proofs/viewer_demo/` (the page). Blender 5.3, Python 3 with numpy and
Pillow, git. One step at a time: a baking takes up to 13 GB of memory, two at once do not fit in 16.

```
export STREET_WORK=/some/folder       # about 3 GB; default ~/street_work
python3 run.py                        # everything, about 1 h 45 on four cores
```

In order: `fetch` (the sources, by commit), `part:NAME` (a part built with its own branch's kit, as a .blend), `assemble` (all of
them in one scene: what each shows only when alone is taken out, lamps set for the painted view, glass and stains named for the
baking), `ground`, `bake:NAME`, `tree:NAME`, `halo`, `far:sky`, `far:town`, `figures` (the four painted characters, below), `finish` (copied to the page, with its list). Each
step says its time and its highest memory; logs in `$STREET_WORK/logs`, a small look at the whole in `street.png`.

## One part again
Change its commit in `common.py` (`PARTS`), then:

```
python3 run.py fetch part:ichiraku assemble bake:ichiraku finish
```

`halo` too when its lamps changed, `ground` when its light on the street did. A quick look: `blender -b --factory-startup -P
bake.py -- ichiraku 512`. The ground alone: `python3 run.py ground finish`.

## What went in, what each takes (four cores, no graphics card)

| file | parts, commit | time | memory | weight |
|---|---|---|---|---|
| arcade | arcade 357d7d1 | 10 min | 12 GB | 1.1 MB |
| ichiraku | ichiraku 0a6b06b | 5 min | 11 GB | 1.1 MB |
| tower | tower cb30d51 | 3 min | 11 GB | 0.9 MB |
| building_b | pole fcf776a | 2 min | 10 GB | 0.5 MB |
| pole | pole, bicycle fcf776a | 1 min | 10 GB | 0.5 MB |
| dojo | dojo ea7c89b | 4 min | 10 GB | 0.5 MB |
| vending | dojo ea7c89b | 2 min | 11 GB | 0.6 MB |
| dagashiya | dagashiya c60b6da | 9 min | 13 GB | 1.8 MB |
| char_obaachan | people f6489a9 | 1 min | 10 GB | 0.5 MB |
| kirua_house | redhouse 3c1a480 | 4 min | 11 GB | 0.4 MB |
| oden | oden 966f591 | 3 min | 11 GB | 1.4 MB |
| end_houses | endhouses e3141f9, cat and coder of people f6489a9 | 3 min | 13 GB | 0.9 MB |
| center | corner a7df643 | 5 min | 12 GB | 0.5 MB |
| sol (ground.py) | this folder | 5 min | 8 GB | 0.1 MB |
| tree_cherry, tree_dojo, tree_machines | trees 0d8742c (the machines' tree), 039b7b5 (the two others) | 3, 5, 1 min | 3 GB | 0.6, 0.5, 0.2 MB |
| halo | the whole scene | 5 min | 13 GB | 0.01 MB |
| far: sky, town | far a43d524 | 3, 2 min | 5 GB | 0.06, 0.08 MB |

Before them, the parts take 10 minutes in all to build (the figures a minute and a half each), the assembly 5.

`figures` (a second, 0.01 MB) cuts Kirua, Red, Luffy and the cook from the site's own sheets (`assets/` on main), their pixels
untouched; the page stands them up as flat cards, each at its place in the painting and its depth: the table in `figures.py`.

The cat's script fetches its base model (CC BY 4.0) once: `viewer_demo/CREDITS.md` names its author.

## To walk in it
`viewer_walk/` is a page of its own: one walks in the street and moves its characters. Its pieces are baked in the same assembled
street, for an eye which may be anywhere on the road and the walks, not for the painting's place alone. In this order, one at a time:

```
B="blender -b --factory-startup -P"
$B walk_plan.py                       # where one may walk, the ground's height, the places the eye may have
$B walk_ground.py -- 32               # the ground (the assembly's street.py), seen from above; and from the painting's place
$B walk_bake.py -- dojo               # one piece: see PIECES and PEOPLE there; a number after it: a quick look
$B walk_near.py -- oden                # ichiraku too: the tableware within reach of the eye, in files of its own
$B walk_trees.py -- cherry            # dojo, machines: the wood, and the leaves in clumps on small cut-out cards
$B walk_skel.py -- cherry               # its branches, for the next line
python3 walk_crowns.py dojo machines cherry   # the trees painted anew (after walk_trees.py, in its place; of the cherry, the wood alone)
python3 walk_finish.py                # all of it copied to the page, with its list
```

- Every piece holds two pictures on the same coordinates: what the sky lights (the world, and the lamps named in `walk_bake.SKY`)
  and what the lamps and lit things light. They are written as `kit.light_code` has it; the page adds them, each times what it wants
  (`viewer.sky`, `viewer.power`, `viewer.lamps`), then goes through the view with the table `view.bin` (`kit.view_table`).
- A face is kept when one of 168 places sees it, and gets room in the picture by its distance to the nearest of them.
- `ground_w.webp` says whose lamp lights each place of the ground: three tiles of three, in the order of `walk_ground.TILES`.
- The tableware of the oden bar and of Ichiraku is set apart while they are built (`near.py`, called by `part.py`): objects `near_NAME`
  and `near_NAME_detail` (labels, letters: in the picture only). `walk_bake.py` leaves them out, `walk_near.py` bakes them into `near_oden.glb`
  and `near_ramen.glb`. A building baked before that still holds its own: lay the two files only beside one baked again.
- To do, tableware: modelled and set apart (`near.py`: `run.py part:oden part:ichiraku assemble`), on the kit's materials, not to be baked any more;
  the oden bar's still has to be looked at and rendered, and the ramen counter's small dumplings rounded. `near_ramen.glb` is an old bake: take it out.
- To do, trees: ground round the cherry's mound (the page has none there). All three are painted by `walk_crowns.py`, not by the kit's materials.
- The trees are read as the screen shows them: the sky's light only.

## Good to know
- The page looks from one place only (0.11 m of tilt): what is never seen from there is not in the files. `kit.bake_glb`, without
  `eye`, makes a part one can walk round.
- Baked objects named `screen_*` and `light_*` stay apart, under their names; those never seen are left out.
- The road's tones and its puddles are at the top of `ground.py`; the trees' slices at the top of `trees.py`.
