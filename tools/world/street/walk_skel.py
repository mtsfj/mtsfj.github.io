"""The branches of the cherry and of the machines' tree, as their own builders grow them, kept for walk_crowns.py:
blender -b --factory-startup -P walk_skel.py -- cherry|machines      (writes walk/skel_NAME.npz)"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import OTHERS, args, source, work  # noqa: E402
sys.path.insert(0, source(OTHERS['trees'][1]))
import cherry  # noqa: E402
import kit  # noqa: E402
import numpy as np  # noqa: E402
import trees_left  # noqa: E402


class Enough(Exception):
    pass


def finish(self, *a, **k):
    grow(self, *a, **k)
    d = dict(P=self.P, R=self.R, L=np.array([len(c) for c in self.chains]), C=np.concatenate(self.chains))
    f = sys._getframe(1).f_locals
    d.update({q: np.array(f[q], float) for q in ('Fc', 'Fd', 'Fr', 'Ff') if q in f})       # (the machines' tree: its fans of leaves)
    np.savez(work('walk', 'skel_%s.npz' % name), **d)
    raise Enough


name = args()[0]
grow, cherry.Skeleton.finish = cherry.Skeleton.finish, finish
kit.new_scene()
kit.painting_camera()
kit.evening_light()
try:
    cherry.build() if name == 'cherry' else trees_left.machines_tree()
except Enough:
    print('KEPT', name)
