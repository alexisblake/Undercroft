"""Builds the two pub rooms and the table (a separate layer, so heroes can sit behind it) from art/pub/source/.

python3 tools/pub.py

PixelLab draws the rooms at 384x680. Each is moved up so the floor starts high enough for the table to clear the dialogue
box, its floorboards are continued at the bottom, and the edges are filled out to 390x720. Rugs are drawn here. No generations.
"""
import os
import numpy as np
from PIL import Image

DIR = os.path.join(os.path.dirname(__file__), '..', 'art', 'pub')
W, H = 390, 720
UP = 84                                             # rows of ceiling cut from the top

WINE = ((164, 120, 68), (84, 28, 48), (114, 46, 60), (4, 3))        # border, field, motif, motifs across and down
BLUE = ((140, 146, 172), (32, 44, 74), (54, 76, 104), (2, 2))
# name: point all floorboard lines run toward (raw picture), rugs as (back y, front y, left and right edge at the front)
ROOMS = {
    'hearth': ((182, 366), [(520, 640, 232, 408) + BLUE]),
    'left': ((176, 332), [(490, 652, -26, 292) + WINE, (548, 640, 262, 420) + BLUE]),
}


def floor_light(a):
    """How bright the floor is, row by row, so the rugs sit in the room's light without blotches."""
    l = a.astype(float).mean((1, 2))
    l = np.convolve(np.pad(l, 30, 'edge'), np.ones(61) / 61, 'valid')
    return np.repeat((np.round(l / 56 * 8) / 8).clip(.72, 1.1)[:, None], a.shape[1], 1)[..., None]


def rugs(a, which, vx, vy):
    """Woven rugs lying on the boards. They take on the light and shade of the floor under them."""
    vx, vy = vx + 3, vy - UP
    ink = np.array((20, 12, 34))
    light = floor_light(a)
    for y0, y1, xl, xr, edge, field, motif, (nu, nv) in which:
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
                        a[y, x] = (np.array(edge) * (.95 if y < y1 + 3 else .6) * light[y, x]).clip(0, 255)
                    continue
                if d < 1.5: c = ink
                elif d < 5: c = np.array(edge)
                elif d < 7: c = ink
                elif d < 11: c = np.array(motif)
                else:
                    s = abs((u * nu) % 1 - .5) + abs((v * nv) % 1 - .5)
                    c = np.array(edge) * .85 if s < .1 else np.array(field) * .7 if s < .17 else np.array(motif) if s < .34 else np.array(field)
                    if (x + 2 * y) % 7 == 0: c = c * .9
                a[y, x] = (c * light[y, x]).clip(0, 255)
    return a


def room(name):
    (vx, vy), which = ROOMS[name]
    a = np.array(Image.open(os.path.join(DIR, 'source', name + '-raw.png')).convert('RGB'))
    if name == 'left':                              # its plaster came out paler than the hearth room's
        p = a[:480].astype(int)
        m = (p[..., 2] > p[..., 1] + 14) & (p.mean(-1) > 105) & (p[..., 0] < 205)
        a[:480][m] = (p[m] * np.array([.68, .69, .70])).astype('uint8')
    h, w = a.shape[:2]
    y = np.arange(h, H + UP)
    back = 2 * h - 1 - y                            # below the picture, walk back up the same boards...
    m = ((y - vy) / (back - vy))[:, None]           # ...along their own lines, so every board carries on unbroken
    sx = (vx + (np.arange(w) - vx) / m).round().astype(int).clip(0, w - 1)
    more = a[back[:, None], sx]
    flat = a[h - 30:h].reshape(-1, 3)
    board = np.median(flat, 0)                      # the light pool must not come back at the bottom: even the boards out
    q = more.astype(int)
    near = (np.abs(q - board).sum(-1) < 112) & (q.mean(-1) > board.mean() - 9)
    more[near] = board
    a = np.vstack([a, more])[UP:]
    side = (W - w) // 2
    a = np.pad(a, ((0, 0), (side, W - w - side), (0, 0)), 'edge')
    return rugs(a, which, vx, vy)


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
    a = np.delete(a, np.s_[62:118], 1)              # shorter, so it can stand to the left
    under = a[84:, 18:248]
    under[under[..., 3] == 0] = (12, 8, 30, 100)        # its shadow on the rug
    return a


if __name__ == '__main__':
    for n in ROOMS:
        Image.fromarray(room(n)).save(os.path.join(DIR, n + '.png'), optimize=True)
    Image.fromarray(table()).save(os.path.join(DIR, 'table.png'), optimize=True)
