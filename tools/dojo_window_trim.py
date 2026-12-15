#!/usr/bin/env python3
"""The dojo's lit window behind the big left tree (tools/dojo_window.py's sprite, assets/win_dojo.webp) cut to the redrawn
tree's gaps.

    python3 tools/dojo_window_trim.py                 rewrites assets/win_dojo.webp, trimmed (after tools/dojo_window.py, which
                                                      writes it; run again, it changes nothing)
    python3 tools/dojo_window_trim.py --preview DIR   writes DIR/win_dojo_trim.png (x8: the sprite, what goes, what stays)

The sprite lit the window where the old leaves parted (GLOW_MIN there). The tree has been redrawn since (tools/left_tree.py,
which keeps the sprite's pixels out of its leaves), so its old gaps stayed: thin orange arms and specks across the new leaf
masses, which read as nothing (15/12, a review of the picture at the phone's scale). Now the window
shows only where the new leaves really part: what of the sprite holds a whole OPEN x OPEN block of lit glass (a binary
opening), in pieces of MIN_PX or more. Where it goes, the layers' own pixels show at every hour (the window's dark glass in
the leaves' shade, as when it is off), so the window lit and off show the same gaps. Needs Pillow, numpy, scipy.
"""
import os, sys
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OPEN = 3                 # the narrowest gap in the leaves the lit glass shows through (scene px)
MIN_PX = 9               # (and no piece smaller than this)


def source():
    return np.asarray(Image.open(os.path.join(ROOT, 'assets', 'win_dojo.webp')).convert('RGBA')).copy()


def trim(a):
    on = a[..., 3] > 0
    keep = ndi.binary_opening(on, structure=np.ones((OPEN, OPEN), bool))
    lab, n = ndi.label(keep, structure=np.ones((3, 3), bool))
    for i in range(1, n + 1):
        if (lab == i).sum() < MIN_PX: keep[lab == i] = False
    out = a.copy(); out[on & ~keep, 3] = 0
    return out, on, keep


def main():
    a = source()
    out, on, keep = trim(a)
    print(f'win_dojo: {int(on.sum())} lit px, {int(keep.sum())} kept, {int((on & ~keep).sum())} gone')
    if len(sys.argv) > 2 and sys.argv[1] == '--preview':
        d = sys.argv[2]; os.makedirs(d, exist_ok=True); h, w = on.shape
        v = np.zeros((h, w * 3 + 4, 3), np.uint8) + 255
        v[:, :w] = a[..., :3] * on[..., None]
        v[:, w + 2:2 * w + 2] = np.where((on & ~keep)[..., None], [255, 60, 60], 0)
        v[:, 2 * w + 4:] = out[..., :3] * keep[..., None]
        Image.fromarray(v).resize((v.shape[1] * 8, h * 8), Image.NEAREST).save(os.path.join(d, 'win_dojo_trim.png'))
        return
    Image.fromarray(out, 'RGBA').save(os.path.join(ROOT, 'assets', 'win_dojo.webp'), 'WEBP', lossless=True, quality=100, method=6, exact=True)


if __name__ == '__main__':
    main()
