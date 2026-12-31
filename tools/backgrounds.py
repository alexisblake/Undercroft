"""Builds the fight backgrounds from art/backgrounds/source/floorN-raw.png (560x240, one art pixel = one screen pixel).

python3 tools/backgrounds.py

For each floor it writes floorN.png (color fixes done in code) and floorN-fx.png: a strip of 4 frames holding only the
pixels that move (flames, lanterns, floating lights), which the game plays on top of the still picture.
"""
import os
import numpy as np
from PIL import Image

DIR = os.path.join(os.path.dirname(__file__), '..', 'art', 'backgrounds')
W, H = 560, 240


def load(name):
    return np.array(Image.open(os.path.join(DIR, 'source', name)).convert('RGB')).astype(float)


def lum(a):
    return a[..., 0] * .3 + a[..., 1] * .59 + a[..., 2] * .11


def lower(a, n):
    """Move the picture down n pixels, so feet stand on the floor and not its edge. The top 10 rows are never visible."""
    return np.vstack([np.repeat(a[:1], n, 0), a[:-n]])


def flame(frames, box, hot):
    """Sway and stretch a flame. box = x0,y0,x1,y1; hot(r,g,b) picks its pixels."""
    x0, y0, x1, y1 = box
    base = frames[0].copy()
    part = base[y0:y1, x0:x1]
    m = hot(part[..., 0], part[..., 1], part[..., 2])
    wall = base.copy()
    for y, x in zip(*np.where(m)):          # cover the flame with the nearest wall pixel on its row
        free = np.where(~m[y])[0]
        if len(free):
            wall[y0 + y, x0 + x] = part[y, free[np.argmin(abs(free - x))]]
    ys = np.where(m.any(1))[0]
    top, bot = ys.min(), ys.max()
    tall = max(1, bot - top)
    big = tall > 8
    for i, (sway, grow) in enumerate([(0, 0), (1, 1), (0, -1), (-1, 0)]):
        f = frames[i]
        f[y0:y1, x0:x1] = wall[y0:y1, x0:x1]
        grow *= 2 if big else 1
        for y in range(top - max(grow, 0), bot + 1):
            sy = int(round(bot - (bot - y) * tall / (tall + grow)))
            if sy < top or y0 + y < 0:
                continue
            up = (bot - y) / tall
            dx = int(round(sway * (2 if big else 1) * up ** 1.5))
            for x in np.where(m[sy])[0]:
                X = x0 + x + dx
                if 0 <= X < W:
                    f[y0 + y, X] = part[sy, x]


def glow(frames, cx, cy, r, amount, skip=None):
    """Brighten and dim a round patch, in two rings so it still reads as pixel art."""
    yy, xx = np.mgrid[:H, :W]
    d = np.hypot(xx - cx, yy - cy)
    for f, k in zip(frames, (0, 1, .3, -.6)):
        for ring, part in ((r, .5), (r * .6, .5)):
            f[d < ring] *= 1 + amount * k * part


def drift(frames, spots, color=None, halo=None):
    """Small floating lights that bob. With color, new lights are added; otherwise the ones in the picture move."""
    base = frames[0].copy()
    for n, (x, y) in enumerate(spots):
        path = [(0, 0), (1, -1), (0, -2), (-1, -1)]
        path = path[n % 4:] + path[:n % 4]
        for i, (dx, dy) in enumerate(path):
            f = frames[i]
            if color is None:
                patch = base[y - 4:y + 4, x - 4:x + 4]
                f[y - 5:y + 5, x - 5:x + 5] = base[y - 6, x - 6]
                f[y - 4 + dy:y + 4 + dy, x - 4 + dx:x + 4 + dx] = patch
            else:
                a, b = y + dy, x + dx
                if halo:
                    f[a - 1:a + 3, b - 1:b + 3] = f[a - 1:a + 3, b - 1:b + 3] * .6 + np.array(halo) * .4
                f[a:a + 2, b:b + 2] = color


def save(n, a, animate):
    a = a.clip(0, 255).round()
    frames = [a.copy() for _ in range(4)]
    animate(frames)
    strip = np.zeros((H, W * 4, 4), 'uint8')
    for i, f in enumerate(frames):
        f = f.clip(0, 255).round()
        moved = (f != a).any(-1)
        strip[:, i * W:(i + 1) * W, :3][moved] = f[moved]
        strip[:, i * W:(i + 1) * W, 3][moved] = 255
    Image.fromarray(a.astype('uint8')).save(os.path.join(DIR, f'floor{n}.png'), optimize=True)
    Image.fromarray(strip).save(os.path.join(DIR, f'floor{n}-fx.png'), optimize=True)


def floor1():
    a = load('floor1-raw.png')

    def move(fr):
        for x in (128, 355):
            glow(fr, x, 52, 42, .16)
        for f in fr:                        # the flames themselves keep their colors
            for x in (117, 344):
                f[30:64, x:x + 24] = a[30:64, x:x + 24]
        for x in (117, 344):
            flame(fr, (x, 28, x + 24, 62), lambda r, g, b: ((r > 222) & (r - b > 60)) | ((r > 120) & (g < 50)))
    save(1, a, move)


def floor2():
    a = load('floor2-raw.png')
    y = np.arange(H)[:, None]               # dim the windows, or they compete with faces
    w = (np.clip((lum(a) - 120) / 60, 0, 1) * (a[..., 1] > a[..., 0] + 25) * (y < 165))[..., None]
    a = a * (1 - w) + a * np.array([.62, .70, .74]) * w

    def move(fr):
        for x0, y0 in ((52, 101), (61, 107), (160, 101), (169, 107), (389, 101), (397, 107)):
            flame(fr, (x0 - 3, y0 - 1, x0 + 6, y0 + 7), lambda r, g, b: (r > 150) & (r > b + 25))
    save(2, a, move)


def floor3():
    a = load('floor3-raw.png')
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    leaf = (r - b > 105) & (r > 170)
    stone = (np.clip((r - b - 12) / 60, 0, 1) * (g < r) * ~leaf)[..., None]
    warm = np.stack([r * .97, g * .87 + 2, b * 1.12 + 12], -1)      # mustard -> sandstone and rust
    plant = ((g > r + 6) & (g > b))[..., None]
    grey = lum(a)[..., None]
    sage = (a * .68 + grey * .32) * np.array([.92, .88, .95])       # quieter greens
    a = np.where(plant, sage, a * (1 - stone) + warm * stone)
    old = load('floor3-tree-behind-enemy.png')                      # borrow the turquoise symbols from the other version
    sign = old[132:148, 312:330]
    lit = (sign[..., 2] > sign[..., 0] + 50) & (sign[..., 1] > 140)
    spots = [(330, 64), (253, 104)]
    glyph = np.zeros((H, W), bool)
    for x, y in spots:
        a[y:y + 16, x:x + 18][lit] = np.array([64, 190, 180])
        glyph[y:y + 16, x:x + 18] |= lit
    a, glyph = lower(a, 10), lower(glyph, 10)

    def move(fr):
        for f, k in zip(fr, (1, 1.18, 1, .78)):
            f[glyph] *= k
        drift(fr, [(150, 60), (120, 100), (262, 52), (300, 84), (232, 70), (440, 70), (425, 116), (470, 96), (70, 70)],
              (150, 214, 190), (50, 110, 110))
    save(3, a, move)


def floor4():
    a = load('floor4-raw.png')

    def move(fr):
        for x in (53, 213, 377):
            glow(fr, x, 69, 17, .22)
        drift(fr, [(95, 41), (145, 69), (308, 69), (466, 69), (278, 41), (417, 41), (258, 62), (439, 53), (410, 77), (330, 93)])
    save(4, a, move)


if __name__ == '__main__':
    floor1(); floor2(); floor3(); floor4()
    for n in range(1, 5):
        print(n, *(os.path.getsize(os.path.join(DIR, f'floor{n}{s}.png')) // 1024 for s in ('', '-fx')), 'KB')
