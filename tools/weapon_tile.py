"""Builds a weapon tile (128 and 64px) from a finished sword: gold frame, dithered glow in the line color, the sword cropped around its hilt.

python3 tools/weapon_tile.py SWORD.png TILE --hilt X,Y [--from OTHER_TILE]

The sword is used at its real size, no generations. Frame and glow colors come from the tile named by --from (default: TILE itself).
Dawnbreaker on the sword and shield line:  python3 tools/weapon_tile.py art/weapons/oath-line/dawnbreaker.png dawnbreaker --hilt 92,170 --from oath
The Last Bastion on the broadsword line:  python3 tools/weapon_tile.py art/weapons/bulwark-line/the-last-bastion.png the-last-bastion --hilt 103,155 --at 67,58 --from bulwark
"""
import argparse
import os
import numpy as np
from PIL import Image

DIR = os.path.join(os.path.dirname(__file__), '..', 'art', 'weapons', 'tiles')
ap = argparse.ArgumentParser()
ap.add_argument('sword'); ap.add_argument('tile'); ap.add_argument('--hilt', required=True)
ap.add_argument('--at', default='54,74', help='where the hilt goes in the 128px tile')
ap.add_argument('--from', dest='base', default='')
a = ap.parse_args()
hx, hy = map(int, a.hilt.split(',')); ax, ay = map(int, a.at.split(','))
old = np.array(Image.open(os.path.join(DIR, (a.base or a.tile) + '-128.png')).convert('RGBA'))

# the glow: three rings with checkered edges; its colors are the most common ones of the old tile, the darkest of them is the sword's shadow
yy, xx = np.mgrid[:128, :128]
c, n = np.unique(old[6:110, 6:118, :3].reshape(-1, 3), axis=0, return_counts=True)
hue = int(np.argmax(old[20, 30, :3]))
top = [k for k, m in sorted(zip(map(tuple, c), n), key=lambda t: -t[1]) if int(np.argmax(k)) == hue and max(k) < 150][:4]
shadow, *glow = np.array(sorted(top, key=sum), 'uint8')
r, odd = np.hypot(xx - 63.5, yy - 63.5), (xx + yy) % 2
step = np.select([r > 64, r > 57, r > 47, r > 40], [0, odd, 1, 1 + odd], 2)
out = np.zeros_like(old); out[..., 3] = 255; out[..., :3] = np.array(glow)[step]

s = np.pad(np.array(Image.open(a.sword).convert('RGBA')), ((128, 128), (128, 128), (0, 0)))
s = s[hy - ay + 128:hy - ay + 256, hx - ax + 128:hx - ax + 256]
on = s[..., 3] > 127
shade = np.roll(on, (3, 3), (0, 1)); shade[:3] = shade[:, :3] = False
out[shade, :3] = shadow
out[on, :3] = s[on, :3]

frame = np.ones((128, 128), bool); frame[5:119, 5:119] = False      # the frame, its shadow and the four corner studs
for y in (slice(0, 16), slice(110, 128)):
    for x in (slice(0, 16), slice(110, 128)):
        frame[y, x] = True
out[frame] = old[frame]
im = Image.fromarray(out)
im.save(os.path.join(DIR, a.tile + '-128.png'), optimize=True)
im.resize((64, 64), Image.BOX).save(os.path.join(DIR, a.tile + '.png'), optimize=True)
