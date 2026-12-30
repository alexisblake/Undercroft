"""Builds the pub, one long room of 768x720 that slides left and right behind a 390px phone screen, and its table.

python3 tools/pub.py

PixelLab draws the whole wall as one picture (768x340) and the floorboards as another, so beams, plaster, paneling and
boards run through without a break. This file joins them, lights the floor, draws the dark ceiling and the rugs. No generations.
"""
import os
import numpy as np
from PIL import Image

DIR = os.path.join(os.path.dirname(__file__), '..', 'art', 'pub')
W, H = 768, 720
FLOOR = 396                                         # where the wall meets the floor
WALL = (12, 302)                                    # rows of the wall picture that are used
BOARD = np.array([62., 34., 38.])                  # color every floorboard is brought to
ROWS = (14, 17, 20, 24, 29, 35, 42, 50, 60, 70)     # height of each row of boards, back to front
FIRE, LAMPS = 487, (150, 369, 604)                  # where the light comes from
# back y, front y, left and right edge at the front, border, field, motif, motifs across and down
RUGS = [
    (490, 652, -26, 300, (164, 120, 68), (84, 28, 48), (114, 46, 60), (4, 3)),
    (540, 640, 588, 762, (140, 146, 172), (32, 44, 74), (54, 76, 104), (3, 2)),
]


def raw(name):
    return np.array(Image.open(os.path.join(DIR, 'source', name + '-raw.png')).convert('RGB'))


def even(a):
    """Take the round light spots out of the floor picture: find the zones and bring each to the same board color."""
    q = a.astype(float)
    n = 21
    pad = np.pad(q, ((n // 2,) * 2, (n // 2,) * 2, (0, 0)), 'edge')
    med = np.stack([np.median(np.lib.stride_tricks.sliding_window_view(pad[..., c], (n, n))[..., ::3, ::3], (-1, -2)) for c in range(3)], -1)
    lum = med.mean(-1)
    mid = np.percentile(lum, [8, 45, 88])           # dark corners, outer ring, middle
    for _ in range(20):
        zone = np.abs(lum[..., None] - mid).argmin(-1)
        mid = np.array([lum[zone == k].mean() for k in range(3)])
    for k in range(3):
        base = np.median(q[zone == k], 0)
        q[zone == k] *= BOARD / base
    return q.clip(0, 255)


def floor():
    a = even(raw('floor'))
    cut = [0, 62, 132, 202, 272, 340]
    ends = [180, 267, 485, 267, 485]                # one plank end in each row of the picture
    out = []
    for i, h in enumerate(ROWS):                    # each row keeps its lit top edge and dark gap; the middle is thinned out
        p = a[cut[i % 5]:cut[i % 5 + 1]]
        end = p[:, ends[i % 5] - 14:ends[i % 5] + 26].copy()
        x = (i * 211 + 60) % (W - 60)               # slide the row along, and hide the join under a plank end
        p = np.roll(p, x, 1)
        p[:, x - 14:x + 26] = end
        n = len(p)
        keep = min(4, h // 4)
        mid = np.linspace(keep, n - keep - 1, h - 2 * keep).round().astype(int)
        out.append(p[np.r_[0:keep, mid, n - keep:n]])
    f = np.vstack(out)[:H - FLOOR]
    yy, xx = np.mgrid[:f.shape[0], :W]
    light = np.full(f.shape[:2], .8)
    lamps = np.zeros(light.shape, bool)
    for x in LAMPS:
        lamps |= np.hypot((xx - x) / 118, yy / 62) < 1
    light[lamps] += .1
    for r, k in ((1, .16), (.74, .18), (.46, .24)):
        light[np.hypot((xx - FIRE) / 175, yy / 118) < r] += k
    light[yy < 3] *= .55                            # shadow where the floor meets the wall
    warm = np.stack([light * 1.04 + .02, light, light * .95], -1)
    return (f * warm).clip(0, 255)


def ceiling(w):
    """Dark boards above the wall; the three braces run on up into the shadow."""
    top = FLOOR - (WALL[1] - WALL[0])
    plain = w[14:33, 180:340].astype(float)         # a stretch of the ceiling beam without braces, mirrored to repeat
    beam = np.concatenate([plain, plain[:, ::-1]], 1)
    out = np.zeros((top, W, 3))
    shade = lambda up: 1 if up < 26 else .7 if up < 56 else .48
    for y in range(top):
        up = top - 1 - y
        out[y] = beam[18 - up % 19][(np.arange(W) + 97 * (up // 19)) % beam.shape[1]] * .52 * shade(up)
        if up % 19 == 18:
            out[y] = (10, 6, 22)
    r0 = WALL[0] - 3                                # one row of each brace, carried on along its own lean
    for l, r, lean, wide in ((105, 170, -.80, .0), (348, 392, 0, .34), (583, 640, .80, .0)):
        base = w[r0, l:r].astype(float)
        solid = np.where(base.mean(-1) > 14)[0]
        l, base = l + solid[0], base[solid[0]:solid[-1] + 1]
        n = len(base)
        for y in range(top):
            up = top - 1 - y + 3
            size = int(round(n + wide * up))
            x0 = int(round(l + lean * up - (size - n) / 2))
            for k in range(size):
                if 0 <= x0 + k < W:
                    out[y, x0 + k] = base[k * n // size] * (.95 * shade(up))
            for e in (x0 - 1, x0 + size):
                if 0 <= e < W:
                    out[y, e] = (10, 6, 22)
    return out


def floor_light(a):
    """How bright the floor is, row by row, so the rugs sit in the room's light without blotches."""
    l = a.astype(float).mean((1, 2))
    l = np.convolve(np.pad(l, 30, 'edge'), np.ones(61) / 61, 'valid')
    return np.repeat((np.round(l / 48 * 8) / 8).clip(.75, 1.1)[:, None], a.shape[1], 1)[..., None]


def rugs(a):
    """Woven rugs lying on the boards. They take on the light and shade of the floor under them."""
    ink = np.array((20, 12, 34))
    light = floor_light(a)
    vy = 230
    for y0, y1, xl, xr, edge, field, motif, (nu, nv) in RUGS:
        vx = (max(xl, 0) + min(xr, W)) / 2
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


def pub():
    w = raw('wall')
    p = w.astype(int)                               # plaster a little darker, so faces and silver hair stand out
    m = (p[..., 2] > p[..., 1] + 14) & (p.mean(-1) > 105) & (p[..., 0] < 190)
    w[m] = (p[m] * .8).astype('uint8')
    a = np.vstack([ceiling(w), w[WALL[0]:WALL[1]], floor()]).round().astype('uint8')
    return rugs(a)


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
    Image.fromarray(pub()).save(os.path.join(DIR, 'pub.png'), optimize=True)
    Image.fromarray(table()).save(os.path.join(DIR, 'table.png'), optimize=True)
