"""python3 finish.py: the far pictures cut to what the page uses, and every out/*.glb copied to the page with its list"""
import json
import os
import shutil
from PIL import Image
from common import BAKES, PAGE, work

if os.path.exists(work('far_sky.png')):
    Image.open(work('far_sky.png')).convert('RGB').crop((0, 0, 2364, 1080)).resize((2048, 936), Image.LANCZOS).save(os.path.join(PAGE, 'far', 'ciel.webp'), quality=88)
if os.path.exists(work('far_town.png')):
    Image.open(work('far_town.png')).crop((0, 720, 2364, 1170)).resize((2048, 390), Image.LANCZOS).save(os.path.join(PAGE, 'far', 'ville.webp'), quality=84)
total, names = 0, []
for n in ['sol', *BAKES, 'tree_cherry', 'tree_dojo', 'tree_machines', 'halo']:
    to = os.path.join(PAGE, 'glb', n + '.glb')
    if os.path.exists(work('out', n + '.glb')):
        shutil.copyfile(work('out', n + '.glb'), to)
    if os.path.exists(to):
        names.append(n + '.glb')
        total += os.path.getsize(to)
with open(os.path.join(PAGE, 'glb', 'manifest.json'), 'w') as f:
    json.dump(dict(files=names), f)
print(len(names), 'files', total, 'bytes')
