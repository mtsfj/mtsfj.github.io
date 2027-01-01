"""What the living far view needs to know of its two pictures (proofs/viewer_walk/far): nothing is drawn here, only read.
   python3 tools/world/live/far_masks.py   (numpy and Pillow) writes live/far/:
   sky_mask.webp   R: the land (Fuji, towers, clouds) over the sky, G: the clouds, B: each painted star's number x 12 in a small
                   square round it, 255 round the moon
   town_off.webp   the town with its windows and lamps out
   pano_mask.webp  the same for the panorama (4096 x 2048): R the land, G the clouds, B a number 1..250 for each star, window or lamp
                   (the moon 255)
   pano_off.webp   the panorama's town, windows out: its columns 1400..2760, rows 860..1080
   town_ids.webp   R, G: each window's or lamp's number (1..), B: 255 a window, 128 a street lamp or a sign; its glow has its number too"""
import os
import numpy as np
from PIL import Image, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__)); SRC = os.path.join(HERE, '../proofs/viewer_walk/far'); OUT = os.path.join(HERE, 'far')
os.makedirs(OUT, exist_ok=True)
LUM = np.array([.299, .587, .114])
# the painting's stars (street.js STARS), its moon; the sky card covers px -60..1516 x -60..660, the town's -60..1516 x 420..720
STARS = [(648, 88), (686, 101), (711, 78), (729, 95), (744, 82), (806, 79), (840, 109), (871, 86), (894, 123), (667, 139), (713, 167), (781, 134), (826, 160), (566, 160), (601, 183), (631, 150)]
K = 2048 / 1576


def label(m):                                            # 4-connected pieces of a mask: numbers from 1 (a plain flood)
    lab = np.zeros(m.shape, int); n = 0; H, W = m.shape
    for y, x in zip(*np.nonzero(m)):
        if lab[y, x]: continue
        n += 1; st = [(y, x)]; lab[y, x] = n
        while st:
            a, b = st.pop()
            for c, d in ((a - 1, b), (a + 1, b), (a, b - 1), (a, b + 1)):
                if 0 <= c < H and 0 <= d < W and m[c, d] and not lab[c, d]: lab[c, d] = n; st.append((c, d))
    return lab, n


def mean(q, r):                                          # the mean over a (2 r + 1) square
    for ax in (0, 1):
        p = np.cumsum(np.pad(q, [(r + 1, r) if i == ax else (0, 0) for i in (0, 1)], 'edge'), ax); n = q.shape[ax]
        q = (np.take(p, range(2 * r + 1, 2 * r + 1 + n), ax) - np.take(p, range(n), ax)) / (2 * r + 1)
    return q


def grow(lab, r):                                        # each number spreads r px over the empty ground round it
    for _ in range(r):
        for ax, s in ((0, 1), (0, -1), (1, 1), (1, -1)):
            q = np.roll(lab, s, ax); lab = np.where(lab == 0, q, lab)
    return lab


def sky():
    im = Image.open(os.path.join(SRC, 'ciel.webp')).convert('RGB'); a = np.asarray(im).astype(float); H, W, _ = a.shape
    row = np.median(np.concatenate([a[:, 20:330], a[:, 1560:1780]], 1), 1); hor = 636      # (the sky's own colour, row by row, where nothing stands)
    row[hor:] = row[hor - 1]
    k = np.ones(25) / 25; row = np.stack([np.convolve(np.pad(row[:, i], 12, 'edge'), k, 'valid') for i in range(3)], 1)
    d = np.abs(a - row[:, None]).sum(2)
    land = np.clip((d - 34) / 30, 0, 1); land[:200] = 0; land[722:] = 1
    num = np.zeros((H, W), np.uint8)
    def at(x, y): return int(round((x + 60.5) * K)), int(round((y + 60.5) * K))
    x0, y0 = at(524, 34); x1, y1 = at(584, 138); num[y0:y1, x0:x1] = 255; land[y0:y1, x0:x1] = 0
    for i, (x, y) in enumerate(STARS):
        u, v = at(x, y); num[v - 7:v + 8, u - 7:u + 8] = (i + 1) * 12; land[v - 8:v + 9, u - 8:u + 9] = 0
    u, v = 1303, 17; num[v - 7:v + 8, u - 7:u + 8] = 17 * 12                               # (a star the panorama's maker added, top right)
    L = np.asarray(Image.fromarray((land * 255).astype(np.uint8)).filter(ImageFilter.MedianFilter(5))).astype(float) / 255
    tower = np.zeros((H, W), bool); X0, Y0 = at(415, 95); X1, Y1 = at(500, 320); tower[Y0:Y1, X0:X1] = True; land = np.where(tower, land, L)
    # clouds: bluer than green, on the mountain's flanks and by the sides; the mountain's foot is grey-mauve, flatter
    c = (a[..., 2] - a[..., 1] > 24) & (land > .5) & ~tower; c[:540] = False; c[860:] = False
    c = np.asarray(Image.fromarray((c * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.MinFilter(5)).filter(ImageFilter.MedianFilter(5)).filter(ImageFilter.GaussianBlur(.8)))
    o = np.stack([(land * 255).astype(np.uint8), c, num], 2)
    Image.fromarray(o).save(os.path.join(OUT, 'sky_mask.webp'), lossless=True, method=6)


def town():
    im = Image.open(os.path.join(SRC, 'ville.webp')).convert('RGBA'); a = np.asarray(im).astype(float); rgb = a[..., :3]; H, W, _ = rgb.shape
    warm = rgb[..., 0] - .5 * rgb[..., 1] - .5 * rgb[..., 2]; lum = rgb @ LUM
    bg = np.asarray(Image.fromarray(np.clip(lum, 0, 255).astype(np.uint8)).filter(ImageFilter.MedianFilter(13))).astype(float)
    solid = a[..., 3] > 128; hot = solid & (lum - bg > 20) & (warm > 22)
    lab, n = label(hot); size = np.bincount(lab.ravel(), minlength=n + 1)
    ys, xs = np.indices(lab.shape); cy = np.bincount(lab.ravel(), ys.ravel(), n + 1) / np.maximum(size, 1); cx = np.bincount(lab.ravel(), xs.ravel(), n + 1) / np.maximum(size, 1)
    peak = np.zeros(n + 1); np.maximum.at(peak, lab.ravel(), lum.ravel())
    keep = (size >= 2) & (peak > 105); keep[0] = False
    new = np.zeros(n + 1, int); order = np.nonzero(keep)[0]; new[order] = np.arange(1, len(order) + 1); lab = new[lab]
    road = np.abs(cx[order] - (1003 - (cy[order] - 285) * .0)) < 28                         # (the lane's own lamps, down the middle)
    print(len(order), 'windows and lamps,', int((road & (cy[order] > 125)).sum()), 'by the lane')
    glow = grow(lab, 4)
    hole = np.asarray(Image.fromarray(((lab > 0) * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(3))) > 0; off = walls(rgb, hole, solid)
    m = glow > 0                                                                             # (its glow on the wall goes too: never warmer than the dark round it)
    lo = np.asarray(Image.fromarray(np.clip(off, 0, 255).astype(np.uint8)).filter(ImageFilter.MedianFilter(11))).astype(float)
    off = np.where(m[..., None], np.minimum(off, lo * 1.08), off)
    kind = np.zeros(len(order) + 1, int); kind[1:] = np.where(road & (cy[order] > 125), 128, 255)
    ids = np.stack([glow % 256, glow // 256, kind[glow]], 2).astype(np.uint8)
    Image.fromarray(ids).save(os.path.join(OUT, 'town_ids.webp'), lossless=True, method=6)
    Image.fromarray(np.clip(off, 0, 255).astype(np.uint8)).save(os.path.join(OUT, 'town_off.webp'), quality=84, method=6)



def walls(rgb, hole, solid):                             # the picture with its holes filled from what stands round them
    off = rgb.copy()
    for c in range(3):
        v = np.where(hole | ~solid, 0, rgb[..., c]); w = (~hole & solid).astype(float)
        for r in (2, 3, 5, 9):
            f = mean(v, r) / np.maximum(mean(w, r), 1e-4); todo = hole & (w == 0) & (mean(w, r) > .15); v[todo] = f[todo] * .82; w[todo] = 1
        off[..., c] = np.where(hole, v, rgb[..., c])
    return off


def pano():
    im = Image.open(os.path.join(SRC, 'panorama.webp')).convert('RGB').resize((4096, 2048), Image.BOX); a = np.asarray(im).astype(float)
    b = np.asarray(im.filter(ImageFilter.MedianFilter(5))).astype(float); W = 4096
    # the sky has one colour for each lightness (read where it is bare, left and right): what has another is the land
    bare = np.concatenate([b[:900, 1300:1360], b[:900, 2800:2860], b[:900, 1000:1060]], 1).reshape(-1, 3); bare = np.concatenate([bare, b[900:975, 2780:2860].reshape(-1, 3)]); k = np.clip(bare @ LUM, 0, 255).astype(int)
    n = np.bincount(k, minlength=256); E = np.stack([np.bincount(k, bare[:, i], 256) / np.maximum(n, 1) for i in range(3)], 1); ok = np.nonzero(n > 3)[0]
    E = np.stack([np.interp(np.arange(256), ok, E[ok, i]) for i in range(3)], 1)
    d = np.abs(b - E[np.clip(b @ LUM, 0, 255).astype(int)]).sum(2); land = d > 30; land[:690] = False; land[1012:] = True; red = b[..., 0] - b[..., 1]
    far = np.ones((2048, W), bool); far[:808, 1860:1909] = False; far[:840, 2180:2260] = False                         # (the pagoda, the spire: sky under them)
    land &= ~((red > 78) & far); land |= (np.maximum.accumulate(land & far, 0)) & (red < 78)
    land = np.asarray(Image.fromarray((land * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.MinFilter(5)).filter(ImageFilter.MinFilter(3)).filter(ImageFilter.MaxFilter(3))) > 0
    for x in list(range(0, 1400)) + list(range(2740, W)):  # (the hills all round: one clean ridge, no steps)
        q = np.nonzero(red[880:1012, x] >= 70)[0]; land[:, x] = False; land[881 + (q[-1] if len(q) else 0):, x] = True
    top = np.argmax(land, 0); out = np.r_[0:1380, 2760:W]; side = np.array([np.median(np.take(top, range(x - 9, x + 10), mode='wrap')) for x in out]).astype(int)
    for x, t in zip(out, side): land[:, x] = np.arange(2048) >= t
    lab, n = label(~land); size = np.bincount(lab.ravel()); land |= (size[lab] < 4000) & (lab > 0)                        # (no holes of sky in the land)
    gap = np.asarray(Image.fromarray((land * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(13)).filter(ImageFilter.MinFilter(13))) > 0; gap[:830] = False; land |= gap
    lab, n = label(land); land &= (lab == lab[2000, 10]) | (~far & (np.bincount(lab.ravel())[lab] > 600))                                                     # (one land, and the two towers)
    land = np.asarray(Image.fromarray((land * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(.7))).astype(float) / 255
    lum = a @ LUM; num = np.zeros((2048, W), np.uint8)
    def put(hot, r, k0):
        lab, n = label(hot); g = grow(lab, r); return np.where(g > 0, (g * 37 + k0) % 250 + 1, 0), n
    d = lum - np.asarray(Image.fromarray(np.clip(lum, 0, 255).astype(np.uint8)).filter(ImageFilter.MedianFilter(9))).astype(float)
    st = (d > 9) & (mean(land, 5) < .01); st[930:] = False; st[690:880, 1780:1940] = False; st[690:880, 2160:2280] = False; st[800:, 1400:2760] = False; q, n1 = put(st, 3, 0); num = np.where(q > 0, q, num)
    box = (slice(660, 748), slice(1926, 1960)); num[box] = 255; land[box] = 0          # the moon
    T = (slice(860, 1080), slice(1400, 2760)); t = a[T]; tl = t @ LUM; warm = t[..., 0] - .5 * t[..., 1] - .5 * t[..., 2]
    bg = np.asarray(Image.fromarray(np.clip(tl, 0, 255).astype(np.uint8)).filter(ImageFilter.MedianFilter(13))).astype(float)
    solid = land[T] > .9; hot = solid & (tl - bg > 16) & (warm > 24); hot[:42] = False; hot[:150, :330] = False; hot[:150, 920:] = False
    q, n2 = put(hot, 4, 11); num[T] = np.where(q > 0, q, num[T])
    hole = np.asarray(Image.fromarray(((grow(label(hot)[0], 1)) > 0).astype(np.uint8) * 255)) > 0
    off = walls(t, hole, solid); lo = np.asarray(Image.fromarray(np.clip(off, 0, 255).astype(np.uint8)).filter(ImageFilter.MedianFilter(11))).astype(float)
    off = np.where((q > 0)[..., None], np.minimum(off, lo * 1.08), off)
    c = (a[..., 2] - a[..., 1] > 22) & (land > .5); c[:815] = False; c[985:] = False; c[:, :1380] = False; c[:, 2760:] = False; c[905:, 1660:2340] = False
    c = np.asarray(Image.fromarray((c * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.MinFilter(3)).filter(ImageFilter.MedianFilter(5)).filter(ImageFilter.GaussianBlur(.7)))
    num = np.where(mean(c.astype(float), 6) > 2, 0, num)
    print('panorama:', n1, 'stars,', n2, 'windows and lamps')
    Image.fromarray(np.stack([(land * 255).astype(np.uint8), c, num], 2).astype(np.uint8)).save(os.path.join(OUT, 'pano_mask.webp'), lossless=True, method=4)
    Image.fromarray(np.clip(off, 0, 255).astype(np.uint8)).save(os.path.join(OUT, 'pano_off.webp'), quality=84, method=6)


if __name__ == "__main__": sky(); town(); pano()
