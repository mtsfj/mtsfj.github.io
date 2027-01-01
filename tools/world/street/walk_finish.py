"""python3 walk_finish.py: what walk_*.py made (walk/), copied to the page one walks in, with its list"""
import json
import os
import shutil
from common import TOOLS, work

PAGE = os.path.join(TOOLS, 'proofs', 'viewer_walk')
# first what is seen from the painting's place, the nearest first; then the rest; then who can be moved
NEAR = ['sol', 'ground', 'ichiraku', 'near_ramen', 'arcade', 'dagashiya', 'vending', 'dojo', 'kirua_house', 'tower', 'pole', 'tree_dojo', 'tree_dojo_wood', 'tree_machines', 'tree_machines_wood', 'halo']
THEN = ['oden', 'near_oden', 'building_b', 'center', 'end_houses', 'tree_cherry', 'tree_cherry_wood']
PEOPLE = ['char_obaachan', 'char_cat', 'char_coder']

total, lists = 0, {}
for k, names in (('near', NEAR), ('then', THEN), ('people', PEOPLE)):
    lists[k] = []
    for n in names:
        a, b = work('out' if n == 'halo' else 'walk', n + '.glb'), os.path.join(PAGE, 'glb', n + '.glb')
        if os.path.exists(a):
            shutil.copyfile(a, b)
        if os.path.exists(b):
            lists[k].append(n + '.glb')
            total += os.path.getsize(b)
with open(os.path.join(PAGE, 'glb', 'manifest.json'), 'w') as f:
    json.dump(lists, f, indent=1)
for n in ('plan.bin', 'plan.json', 'view.bin', 'ground_w.webp', 'ground_p.webp'):
    shutil.copyfile(work('walk', n), os.path.join(PAGE, n))
print(round(total / 1e6, 1), 'MB')
