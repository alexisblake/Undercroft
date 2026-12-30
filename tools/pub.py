"""Builds the pub room and its table (a separate layer, so heroes can sit behind it) from art/pub/source/room-raw.png and table-raw.png (one art pixel = one screen pixel).

python3 tools/pub.py

The picture is moved up so the floor starts high enough for the table to clear the dialogue box, the floorboards are
continued below it, and the edges are filled out to 390x720. No generations.
"""
import os
import numpy as np
from PIL import Image

DIR = os.path.join(os.path.dirname(__file__), '..', 'art', 'pub')
W, H = 390, 720
UP = 84                 # rows of ceiling cut from the top
VX, VY = 171, 347       # the point all floorboard lines run toward, in the raw picture


def room():
    a = np.array(Image.open(os.path.join(DIR, 'source', 'room-raw.png')).convert('RGB'))
    h, w = a.shape[:2]
    y = np.arange(h, H + UP)
    back = 2 * h - 1 - y                            # below the picture, walk back up the same boards...
    m = ((y - VY) / (back - VY))[:, None]           # ...along their own lines, so every board carries on unbroken
    sx = (VX + (np.arange(w) - VX) / m).round().astype(int).clip(0, w - 1)
    a = np.vstack([a, a[back[:, None], sx]])[UP:]
    side = (W - w) // 2
    return np.pad(a, ((0, 0), (side, W - w - side), (0, 0)), 'edge')


def table():
    a = np.array(Image.open(os.path.join(DIR, 'source', 'table-raw.png')).convert('RGBA'))
    r, g, b, al = (a[..., i].astype(int) for i in range(4))
    red = (r > 120) & (g < 60) & (al > 0)           # stray red specks on the front edge
    near = red.copy()
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            near |= np.roll(red, (dy, dx), (0, 1))
    for y in np.where(near.any(1))[0]:
        for x in np.where(near[y])[0]:
            a[y, x] = a[y, x - 9]
    halo = (201, 173, 123, 255)                        # flat disc behind the flame; the game can add its own glow
    a[:30][(a[:30] == halo).all(-1)] = 0
    return a


if __name__ == '__main__':
    Image.fromarray(room()).save(os.path.join(DIR, 'room.png'), optimize=True)
    Image.fromarray(table()).save(os.path.join(DIR, 'table.png'), optimize=True)
