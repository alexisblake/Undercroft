"""Builds the opening, one tall picture of 448x1440 (night sky down to the pub's street), and everything that moves in it.

python3 tools/opening.py

PixelLab draws the street with the pub as one picture and the sky with the moon as another. They meet where both are plain
dark sky; this file gives them the same sky color, adds some empty sky between them and hangs the sign. No generations.
"""
import os
import numpy as np
from PIL import Image

DIR = os.path.join(os.path.dirname(__file__), '..', 'art', 'opening')
W, H = 392, 1440
SKY = np.array([10, 7, 45])                         # the street picture's sky; the other one is brought to it
SIDE = 28                                           # columns added on both sides
MOON = 267                                          # the moon's middle
STREET = 772                                        # the row where the street picture starts


def raw(name, mode='RGB'):
    return np.array(Image.open(os.path.join(DIR, 'source', name + '-raw.png')).convert(mode))


def sky():
    a = raw('sky').astype(int)
    base = np.array([12, 11, 31])
    flat = (abs(a - base) <= 2).all(-1)             # the plain sky is speckled with three nearly equal shades
    dark = (1 - a.mean(-1, keepdims=True) / 110).clip(0, 1)
    a = a + (SKY - base) * dark
    a[flat] = SKY
    return a.clip(0, 255)


def street():
    a = raw('street')
    gap = a[470, 60].copy()                         # the dark alley behind the sign
    a[417:460, 55:77] = gap                         # the blank board that came with the picture
    a[425:460, 77:81] = gap
    bar = a[405:418, 53:63].copy()                  # a longer bar for the bigger sign: its curl moves 14 pixels out
    a[405:418, 53:63] = a[405:418, 63:64]
    a[405:418, 39:53] = a[405:418, 63:64]
    a[405:418, 39:49] = bar
    return a


def clear(a, x0, y0, x1, y1):
    """No stars behind lettering."""
    a[y0:y1, x0:x1] = SKY


def opening():
    top, low = sky(), street()
    clear(top, 0, 420, W, 512)                      # the title
    between = H - len(top) - len(low)
    fill = top[-between - 60:-60][::-1, ::-1]       # more of the same empty sky, turned around
    a = np.concatenate([top, fill, low]).round().astype('uint8')
    clear(a, 80, 778, 312, 822)                     # "Tap to start"
    wide = np.pad(a, ((0, 0), (SIDE, SIDE), (0, 0)), mode='symmetric')   # big phones are up to 440 wide
    for x in range(W, W + SIDE):                    # the moon's ring goes on around the moon instead of mirroring at the edge
        wide[:290, SIDE + x] = a[:290, 2 * MOON - x]
    return wide


def strip(frames):
    return np.concatenate([f.round().clip(0, 255).astype('uint8') for f in frames], 1)


def sign():
    """8 frames of a slow swing: every row slides sideways a little more than the one above, so the pixels stay whole."""
    a = raw('sign', 'RGBA').astype(float)
    a[..., :3] *= (.8, .74, .84)                    # it hangs in the night
    out = []
    for i in range(8):
        f = np.zeros_like(a)
        for y in range(64):
            f[y] = np.roll(a[y], int(round(2.4 * np.sin(i * np.pi / 4) * y / 54)), 0)
        out.append(f)
    return strip(out)


def stars(pic):
    """4 frames; in each one a different quarter of the stars is dimmer."""
    a = pic[:860].astype(int)
    lit = (a.min(-1) > 120)
    yy, xx = np.mgrid[:860, :a.shape[1]]
    lit &= ((xx - SIDE - MOON) ** 2 + (yy - 143) ** 2 > 112 ** 2) & ((yy < 838) | (xx < SIDE + 150))
    seen, out = np.zeros_like(lit), [np.zeros((860, a.shape[1], 4)) for _ in range(4)]
    n = 0
    for y, x in zip(*np.where(lit)):
        if seen[y, x]:
            continue
        todo, one = [(y, x)], []
        seen[y, x] = True
        while todo:
            p, q = todo.pop()
            one.append((p, q))
            for r in range(max(p - 1, 0), min(p + 2, 860)):
                for c in range(max(q - 1, 0), min(q + 2, a.shape[1])):
                    if lit[r, c] and not seen[r, c]:
                        seen[r, c] = True
                        todo.append((r, c))
        if len(one) <= 12:                          # anything bigger is not a star
            for p, q in one:
                out[n * 7 % 4][p, q] = [*(SKY + (a[p, q] - SKY) * .3), 255]
            n += 1
    return strip(out)


def windows(pic):
    """4 frames of the warm light only: windows, the door's little window and the lantern."""
    a = pic[STREET:].astype(float)
    warm = (a[..., 0] > 175) & (a[..., 0] > a[..., 2] + 55)
    box = np.zeros(warm.shape, bool)
    for x0, y0, x1, y1 in [(160, 255, 230, 345), (175, 440, 208, 478), (240, 390, 300, 470)]:
        box[y0:y1, SIDE + x0:SIDE + x1] = True
    out = []
    for k in (1, .9, 1.06, .95):
        f = np.zeros((*warm.shape, 4))
        m = warm & box
        f[m] = np.concatenate([a[m] * (k, k * k, k * k), np.full((m.sum(), 1), 255.)], 1)
        out.append(f[250:480])
    return strip(out)


def grate(pic):
    """The purple light at its brightest; the game fades it in and out over the picture."""
    a = pic[STREET + 560:].astype(float)
    m = (a[..., 2] > a[..., 1] + 45) & (a[..., 2] > a[..., 0] + 20) & (a[..., 2] > 110)
    f = np.zeros((*m.shape, 4))
    f[m] = np.concatenate([a[m] * (1.25, 1.2, 1.2) + (22, 14, 22), np.full((m.sum(), 1), 255.)], 1)
    return strip([f])


def smoke():
    """12 frames, 64x104: puffs that rise from the chimney, grow, drift right and sink into the night. Each one ends where the next began."""
    tones = [np.array([92, 84, 128]) + (SKY - [92, 84, 128]) * t for t in (0, .3, .55, .75, .88)]
    yy, xx = np.mgrid[:104, :64]
    out = []
    for i in range(12):
        f = np.zeros((104, 64, 4))
        for p in range(3, -1, -1):                  # the oldest puff first, so new ones pass in front
            t = (p + i / 12) / 4
            r, cx, cy = 3.5 + 7 * t, 20 + 24 * t ** 1.5 + 2 * np.sin(t * 9), 98 - 86 * t
            for dx, dy, k in ((0, 0, 1), (-.7, .35, .7), (.75, .2, .75)):
                m = (xx - cx - dx * r) ** 2 + (yy - cy - dy * r) ** 2 <= (k * r) ** 2
                f[m] = [*tones[min(4, int(t * 5) + 1)], 255]
            m = (xx - cx + .2 * r) ** 2 + (yy - cy + .25 * r) ** 2 <= (.62 * r) ** 2
            f[m] = [*tones[min(4, int(t * 5))], 255]
            if t > .93:
                f[(yy < cy + r + 3) & ((xx + yy) % 2 == 0)] = 0
        out.append(f)
    return strip(out)


if __name__ == '__main__':
    pic = opening()
    for name, a in [('opening', pic), ('sign', sign()), ('stars', stars(pic)), ('windows', windows(pic)), ('grate', grate(pic)), ('smoke', smoke())]:
        Image.fromarray(a).save(os.path.join(DIR, name + '.png'), optimize=True)
        print(name, a.shape[1], 'x', a.shape[0])
