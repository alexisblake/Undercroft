"""Builds Godfrey's smithy, 448x720, and its moving forge fire and lantern. No generations.

python3 tools/smithy.py

PixelLab drew the room as one picture of 448x448. This file carries the ceiling up into the dark for tall phones and the
floor on below, behind the information box. Godfrey himself is made by tools/pub.py, like the people in the pub.
"""
import os
import numpy as np
from PIL import Image
from backgrounds import flame

DIR = os.path.join(os.path.dirname(__file__), '..', 'art', 'smithy')
W, H, TOP = 448, 720, 152                           # TOP: the row where the picture starts
DARK = (10, 6, 22)
FIRE, LAMP = (66, 196, 136, 276), (152, 104, 300, 224)      # the parts that move, in the picture


def ceiling(a):
    """The three beams run on up, each along its own lean, and fade in steps."""
    out = np.zeros((TOP, W, 3)); out[:] = DARK
    lum = a[0].mean(-1)
    for x0, x1, lean in ((80, 140, -.78), (196, 252, 0), (300, 372, .78)):
        solid = x0 + np.where(lum[x0:x1] > 42)[0]
        l, r = solid[0], solid[-1] + 1
        for up in range(1, TOP + 1):
            k = .9 if up < 24 else .6 if up < 56 else .34 if up < 96 else .16
            x = int(round(l + lean * up))
            for i in range(r - l):
                if 0 <= x + i < W:
                    out[TOP - up, x + i] = np.maximum(a[0, l + i] * k, DARK)
    return out


def floor(a, n):
    """More flagstones, mostly hidden by the box: the last rows turned over, without the barrel in the corner."""
    f = a[-n:][::-1].copy()
    f[:, :64] = f[:, 64:128][:, ::-1]
    f[:, 380:] = f[:, 312:380][:, ::-1]
    return f * .8


if __name__ == '__main__':
    a = np.array(Image.open(os.path.join(DIR, 'source', 'smithy-raw.png')).convert('RGB')).astype(float)
    n = H - TOP - len(a)
    low = floor(a, 60)
    low = np.vstack([low, low[::-1]])[:n]
    Image.fromarray(np.vstack([ceiling(a), a, low]).round().astype('uint8')).save(os.path.join(DIR, 'smithy.png'), optimize=True)
    fr = [a.copy() for _ in range(4)]
    flame(fr, FIRE, lambda r, g, b: (r > 225) & (g > 140))
    x0, y0, x1, y1 = FIRE
    Image.fromarray(np.concatenate([f[y0:y1, x0:x1] for f in fr], 1).round().astype('uint8')).save(os.path.join(DIR, 'fire.png'), optimize=True)
    x0, y0, x1, y1 = LAMP                           # the lantern's two rings of light on the wall breathe a little
    yy, xx = np.mgrid[y0:y1, x0:x1]
    d, part = np.hypot(xx - 226, yy - 164), a[y0:y1, x0:x1]
    out = []
    for k in (0, .05, .02, -.05):
        p = part.copy()
        p[d < 44] *= 1 + k
        p[d < 14] *= 1 + k
        out.append(p.clip(0, 255))
    Image.fromarray(np.concatenate(out, 1).round().astype('uint8')).save(os.path.join(DIR, 'lamp.png'), optimize=True)
