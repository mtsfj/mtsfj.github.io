"""Runs steps one after the other, with each one's time and highest memory (one at a time: a baking alone takes up to 12 GB).

    python3 run.py street                   the assembled street alone: $STREET_WORK/street.blend, from the commits in common.py
    python3 run.py                          everything, from the sources to the page
    python3 run.py part:ichiraku assemble bake:ichiraku finish       one part again, after its commit was changed in common.py
    python3 run.py ground finish            the ground alone; trees: tree:dojo; halos: halo

$STREET_WORK: where it works (default ~/street_work, about 3 GB). $BLENDER: Blender 5.3 (default: blender)."""
import os
import re
import subprocess
import sys
import time
from common import BAKES, HERE, PARTS, WORK, work

BLENDER = [os.environ.get('BLENDER', 'blender'), '-b', '--factory-startup', '--python-exit-code', '1', '-P']
ALL = ['fetch'] + ['part:' + p for p in PARTS] + ['assemble', 'ground'] + ['bake:' + b for b in BAKES] + ['tree:cherry', 'tree:dojo', 'tree:machines', 'halo', 'far:sky', 'far:town', 'figures', 'finish']
SCRIPT = {'part': 'part.py', 'bake': 'bake.py', 'tree': 'trees.py', 'far': 'far.py', 'assemble': 'assemble.py', 'ground': 'ground.py', 'halo': 'halo.py'}


def run(step):
    kind, _, what = step.partition(':')
    if kind == 'fetch':
        todo = [['sh', 'fetch.sh']]
    elif kind in ('finish', 'figures'):
        todo = [[sys.executable, kind + '.py']]
    else:
        todo = [BLENDER + [SCRIPT[kind]] + (['--', what] if what else [])] + ([[sys.executable, 'halo.py']] if kind == 'halo' else [])
    log, t, most = work('logs', step.replace(':', '_') + '.log'), time.time(), 0
    with open(log, 'w') as f:
        for c in todo:
            p = subprocess.Popen(c, cwd=HERE, stdout=f, stderr=subprocess.STDOUT, env=dict(os.environ, STREET_WORK=WORK))
            while p.poll() is None:
                try:
                    with open('/proc/%d/status' % p.pid) as q:
                        m = re.search(r'VmHWM:\s+(\d+)', q.read())
                    most = max(most, int(m.group(1)) / 1e6 if m else 0)
                except OSError:
                    pass
                time.sleep(.5)
            if p.returncode:
                sys.exit('%s failed (%s), see %s' % (step, p.returncode, log))
    print('%-22s %5d s  %5.1f GB' % (step, time.time() - t, most), flush=True)


STREET = ['fetch'] + ['part:' + p for p in PARTS] + ['assemble']
for s in STREET if sys.argv[1:] == ['street'] else sys.argv[1:] or ALL:
    run(s)
