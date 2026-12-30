"""Builds the opening, one tall picture of 392x1440 (night sky down to the pub's street), and its swinging sign.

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
SIGN = (28, 417)                                    # where the sign's 64x64 picture goes, counted in the street picture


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


def opening():
    top, low = sky(), street()
    between = H - len(top) - len(low)
    fill = top[-between - 60:-60][::-1, ::-1]       # more of the same empty sky, turned around
    return np.concatenate([top, fill, low]).round().astype('uint8')


def sign():
    a = raw('sign', 'RGBA').astype(float)
    a[..., :3] *= (.8, .74, .84)                    # it hangs in the night
    return a.round().astype('uint8')


if __name__ == '__main__':
    Image.fromarray(opening()).save(os.path.join(DIR, 'opening.png'), optimize=True)
    Image.fromarray(sign()).save(os.path.join(DIR, 'sign.png'), optimize=True)
