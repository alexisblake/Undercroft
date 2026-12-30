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


def moonlight(p):
    """Purple cellar light -> cold blue moonlight. Only touches purple pixels."""
    q = p.astype(float)
    r, g, b = q[..., 0], q[..., 1], q[..., 2]
    m = (b > g + 18) & (b > r - 8)
    out = np.stack([r * .56 + 6, g * .95 + 8, b * .84 + 4], -1).clip(0, 255)
    return np.where(m[..., None], out, q).astype('uint8')


def night_door(a):
    """Swap the stone cellar arch for a timber doorway: the left doorway mirrored, with the night outside behind it."""
    X, TOP, SILL = 300, 134, 485                    # right edge of the post, underside of the beam, start of the floor
    w = a.shape[1] - X
    col = np.arange(w)
    src = np.where(col < 65, 65 - col, 1 + (col - 65)).clip(0, 65)
    a[TOP:SILL, X:] = a[TOP:SILL, src]
    night = np.array(Image.open(os.path.join(DIR, 'source', 'night-raw.png')).convert('RGB'))
    x0, y0 = X + 19, 221                            # the opening, right of the frame and under the lintel
    nh, nw = SILL - y0, a.shape[1] - x0
    a[y0:SILL, x0:] = night[280 - nh:, 6:6 + nw]
    a[y0:y0 + 2, x0:] = (12, 8, 30)
    a[y0:SILL, x0:x0 + 2] = (12, 8, 30)
    a[SILL:, X - 40:] = moonlight(a[SILL:, X - 40:])
    a[TOP:SILL, X - 6:X] = moonlight(a[TOP:SILL, X - 6:X])
    return a


RUGS = [  # back y, front y, left and right edge at the front, border, field, motif, motif size
    (490, 652, -26, 292, (164, 120, 68), (84, 28, 48), (114, 46, 60), (4, 3)),
    (548, 640, 262, 420, (140, 146, 172), (32, 44, 74), (54, 76, 104), (2, 2)),
]


def rugs(a):
    vx, vy = VX + 3, VY - UP
    ink = np.array((20, 12, 34))
    for y0, y1, xl, xr, edge, field, motif, (nu, nv) in RUGS:
        for y in range(y0, y1 + 5):
            k = (min(y, y1) - vy) / (y1 - vy)
            l, r = vx + (xl - vx) * k, vx + (xr - vx) * k
            v = (1 / (y0 - vy) - 1 / (min(y, y1) - vy)) / (1 / (y0 - vy) - 1 / (y1 - vy))
            for x in range(max(0, int(l)), min(W, int(r) + 1)):
                u = (x - l) / (r - l)
                du, dv = min(u, 1 - u) * (xr - xl), min(v, 1 - v) * (y1 - y0) * 1.5
                d = min(du, dv)
                if y > y1:                          # fringe on the near edge
                    if (x - int(l)) % 5 < 3:
                        a[y, x] = np.array(edge) * (.95 if y < y1 + 3 else .6)
                    continue
                if d < 1.5: c = ink
                elif d < 5: c = np.array(edge)
                elif d < 7: c = ink
                elif d < 11: c = np.array(motif)
                else:
                    s = abs((u * nu) % 1 - .5) + abs((v * nv) % 1 - .5)
                    c = np.array(edge) * .85 if s < .1 else np.array(field) * .7 if s < .17 else np.array(motif) if s < .34 else np.array(field)
                    if (x + 2 * y) % 7 == 0: c = c * .9
                a[y, x] = c
    a[558:607, 22:252] = a[558:607, 22:252] * .62     # the table's shadow
    return a


def room():
    a = np.array(Image.open(os.path.join(DIR, 'source', 'room-raw.png')).convert('RGB'))
    a = night_door(a.copy())
    h, w = a.shape[:2]
    y = np.arange(h, H + UP)
    back = 2 * h - 1 - y                            # below the picture, walk back up the same boards...
    m = ((y - VY) / (back - VY))[:, None]           # ...along their own lines, so every board carries on unbroken
    sx = (VX + (np.arange(w) - VX) / m).round().astype(int).clip(0, w - 1)
    a = np.vstack([a, a[back[:, None], sx]])[UP:]
    side = (W - w) // 2
    return rugs(np.pad(a, ((0, 0), (side, W - w - side), (0, 0)), 'edge'))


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
    return np.delete(a, np.s_[62:118], 1)           # shorter, so it can stand to the left


if __name__ == '__main__':
    Image.fromarray(room()).save(os.path.join(DIR, 'room.png'), optimize=True)
    Image.fromarray(table()).save(os.path.join(DIR, 'table.png'), optimize=True)
