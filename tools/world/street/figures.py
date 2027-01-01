"""python3 figures.py: the four painted characters, cut from the site's own sheets, their pixels untouched, one picture each, for
the page (demo.js stands them up as flat cards, at the place and depth given here)."""
import json
import os
import subprocess
import io
import numpy as np
from PIL import Image
from common import PAGE

ROOT = subprocess.check_output(['git', 'rev-parse', '--show-toplevel'], cwd=os.path.dirname(os.path.abspath(__file__)), text=True).strip()
OUT = os.path.join(PAGE, 'figures')


def sheet(name, box):
    """a cell of a sheet of the site (as it is on main)"""
    raw = subprocess.check_output(['git', 'show', 'origin/main:assets/%s.webp' % name], cwd=ROOT)
    return Image.open(io.BytesIO(raw)).convert('RGBA').crop(box)


def killua():
    """resting, as assets/street.js puts him together: the far leg, darker, the body, the near leg, the head"""
    body, leg, head = sheet('killua_body', (0, 0, 49, 51)), sheet('killua_legs', (31, 190, 62, 228)), sheet('killua_head', (0, 60, 34, 90))
    a = np.asarray(leg).astype(float)
    a[..., :3] *= (.84, .8, .92)
    im = Image.new('RGBA', (64, 92))
    for p, (x, y) in ((Image.fromarray(a.round().astype('uint8')), (317, 192)), (body, (291, 163)), (leg, (321, 193)), (head, (302, 139))):
        im.alpha_composite(p, (x - 291, y - 139))
    return im


# name: picture, its top left corner in the painting, metres ahead (what it sits on or stands behind)
FIGURES = {
    'killua': (killua, 291, 139, 11.15),                                                # before the eave he sits on
    'red': (lambda: sheet('center_red', (0, 243, 41, 302)), 903, 404, 21.25),           # on the parapet, his legs before the wall
    'luffy': (lambda: sheet('ichiraku_luffy', (0, 0, 38, 89)), 1178, 607, 9.6),         # on the stool, before the counter
    'cook': (lambda: sheet('ramen_figures', (369, 0, 415, 64)), 1200, 583, 10.25),      # between the counter and the back wall
}

if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    todo = []
    for n, (make, x, y, d) in FIGURES.items():
        im = make()
        b = im.getbbox()
        im = im.crop(b)
        im.save(os.path.join(OUT, n + '.webp'), lossless=True, quality=100, method=6)
        todo.append({'name': 'figure_' + n, 'file': n + '.webp', 'x': x + b[0], 'y': y + b[1], 'w': im.width, 'h': im.height, 'd': d})
    with open(os.path.join(OUT, 'figures.json'), 'w') as f:
        f.write('[\n ' + ',\n '.join(json.dumps(t) for t in todo) + '\n]\n')
