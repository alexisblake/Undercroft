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


INK = (12, 8, 30)
FIRE = {(126, 20, 66): (178, 62, 38), (196, 44, 98): (226, 108, 44), (238, 112, 148): (246, 164, 70),
        (255, 196, 206): (255, 208, 112), (255, 246, 236): (255, 244, 204)}
WOOD = [(118, 72, 49), (78, 44, 45), (44, 25, 42), (36, 18, 37)]     # light edge, board, grain, gap


def twice(p):
    """Double a sprite with smoothed corners, so its pixels stay the same size as everyone else's."""
    up, dn, lf, rt = np.roll(p, 1, 0), np.roll(p, -1, 0), np.roll(p, 1, 1), np.roll(p, -1, 1)
    eq = lambda m, n: (m == n).all(-1)[..., None]
    o = np.repeat(np.repeat(p, 2, 0), 2, 1)
    o[::2, ::2] = np.where(eq(lf, up) & ~eq(lf, dn) & ~eq(up, rt), lf, p)
    o[::2, 1::2] = np.where(eq(up, rt) & ~eq(up, lf) & ~eq(rt, dn), rt, p)
    o[1::2, ::2] = np.where(eq(dn, lf) & ~eq(dn, rt) & ~eq(lf, up), lf, p)
    o[1::2, 1::2] = np.where(eq(rt, dn) & ~eq(rt, up) & ~eq(dn, lf), rt, p)
    return o


def flame(n):
    """Frame n of Lexi's loading flame in fire colors, without its outline."""
    f = np.array(Image.open(os.path.join(DIR, '..', 'ui', 'loading-flame.png')).convert('RGBA'))[:, n * 36:n * 36 + 36]
    o = np.zeros_like(f)
    for k, v in FIRE.items():
        o[(f[..., :3] == k).all(-1) & (f[..., 3] > 0)] = v + (255,)
    return o


def paste(a, p, x, y):
    h, w = p.shape[:2]
    m = p[..., 3] > 0
    a[y:y + h, x:x + w][m] = p[..., :3][m]


def fire(a, n):
    """Logs and flames, frame n of 8. Drawn last, so the game can use the same frames for the moving fire."""
    for size, x, foot, k in ((2, 184, 466, 3), (1, 158, 470, 1), (1, 212, 470, 4), (1, 178, 474, 6)):
        f = flame((n + k) % 8)
        if size == 2:
            f = twice(f)
        ys = np.where(f[..., 3].any(1))[0].max()
        paste(a, f, x - f.shape[1] // 2, foot - ys)
    for x0, x1, y in ((146, 224, 472), (154, 214, 463)):
        a[y - 1:y + 9, x0 - 1:x1 + 1] = INK
        a[y:y + 8, x0:x1] = WOOD[1]
        a[y:y + 2, x0:x1] = (196, 104, 52)              # lit from above
        a[y + 6:y + 8, x0:x1] = WOOD[3]
        for x in range(x0 + 9, x1 - 9, 13):
            a[y + 3 + x % 2, x:x + 7] = WOOD[2]
        for x in (x0, x1 - 6):
            a[y + 1:y + 7, x:x + 6] = (206, 150, 92)
            a[y + 3:y + 5, x + 2:x + 4] = WOOD[0]


def hearth(a):
    """The stone cellar arch PixelLab drew on the right, mirrored and two blocks shorter, becomes the fireplace."""
    half = a[180:399, 304:384].copy()                   # keep whole blocks: the cut is on a joint
    s = np.concatenate([half, half[:, ::-1]], 1)
    h, w = s.shape[:2]
    X, Y = 104, 485 - h
    yy, xx = np.mgrid[:h, :w]
    dx = np.abs(xx - 79.5)
    top = 88 - 52 * np.sqrt(np.clip(1 - (dx / 51) ** 2, 0, 1))
    hole = (dx < 50.5) & (yy > top)
    q = s.astype(int)
    purple = (q[..., 2] > q[..., 1] + 45) & ~hole       # purple rim light becomes firelight
    lum = q.mean(-1)
    s[purple & (lum > 95)] = (222, 132, 70)
    s[purple & (lum <= 95) & (lum > 60)] = (140, 74, 58)
    row = yy // 11                                      # sooty bricks, lit in steps around the fire
    line = (yy % 11 == 0) | ((xx + (row % 2) * 11) % 22 == 0)
    d = np.hypot((xx - 79.5) * 1.15, yy - 178)
    for r, brick, gap in ((999, (30, 16, 32), (16, 9, 26)), (120, (50, 24, 36), (28, 14, 30)), (88, (84, 38, 40), (48, 22, 36)), (60, (124, 58, 44), (76, 34, 38))):
        m = hole & (d < r)
        s[m & ~line], s[m & line] = brick, gap
    s[-9:][hole[-9:]] = (72, 62, 84)                    # hearth stone
    s[-9][hole[-9]] = (190, 116, 72)
    a[Y:485, X:X + w] = s
    a[239:Y - 12, 110:259] = a[236, 184]                # plaster where the notice board's frame was
    a[Y - 12:Y, X - 2:X + w + 2] = INK                  # mantel beam
    a[Y - 11:Y - 1, X - 1:X + w + 1] = WOOD[1]
    a[Y - 11:Y - 9, X - 1:X + w + 1] = (166, 104, 58)
    for i in range(6):
        a[Y - 7 + i % 3 * 2, X + 8 + i * 26:X + 24 + i * 26] = WOOD[2]
    fl = a[485:560].astype(float)                       # warm light on the boards in front
    yy, xx = np.mgrid[:75, :a.shape[1]]
    for r, k in ((1, .16), (.7, .16), (.42, .2)):
        fl[np.hypot((xx - 184) / 120, yy / 58) < r] *= np.array([1 + k * 1.5, 1 + k, 1 + k * .3])
    a[485:560] = fl.clip(0, 255)
    return a


def night_door(a):
    """Swap the stone cellar arch for a closed plank door: the left doorway mirrored, a door in it, night in its window."""
    X, TOP, SILL = 300, 134, 485                    # right edge of the post, underside of the beam, start of the floor
    w = a.shape[1] - X
    col = np.arange(w)
    src = np.where(col < 65, 65 - col, 1 + (col - 65)).clip(0, 65)
    a[TOP:SILL, X:] = a[TOP:SILL, src]
    x0, y0, x1 = X + 19, 221, a.shape[1]            # the door, right of the frame and under the lintel
    rng = np.random.RandomState(4)
    a[y0:SILL, x0:x1] = WOOD[1]
    for i, x in enumerate(range(x0 + 2, x1, 17)):   # boards
        if i % 2:
            a[y0:SILL, x:x + 17] = (86, 50, 46)
        for _ in range(9):
            gx, gy, n = x + rng.randint(4, 14), rng.randint(y0, SILL - 40), rng.randint(14, 46)
            a[gy:gy + n, gx:gx + 1] = WOOD[2]
        a[y0:SILL, x - 1:x + 1] = WOOD[3]
        a[y0:SILL, x + 1:x + 2] = WOOD[0]
    iron, shine = (58, 54, 78), (112, 110, 138)
    for y in (y0 + 14, SILL - 36):                  # iron straps
        a[y - 1:y + 12, x0 + 8:x1] = INK
        a[y:y + 11, x0 + 9:x1] = iron
        a[y:y + 2, x0 + 9:x1] = shine
        for x in range(x0 + 14, x1, 15):
            a[y + 4:y + 7, x:x + 3] = shine
    wx, wy, ww, wh = x0 + 14, y0 + 42, 38, 62       # window with the moon in it
    night = np.array(Image.open(os.path.join(DIR, 'source', 'night-raw.png')).convert('RGB'))
    a[wy - 5:wy + wh + 5, wx - 5:wx + ww + 5] = INK
    a[wy - 4:wy + wh + 4, wx - 4:wx + ww + 4] = WOOD[0]
    a[wy - 1:wy + wh + 1, wx - 1:wx + ww + 1] = INK
    a[wy:wy + wh, wx:wx + ww] = night[15:15 + wh, 7:7 + ww]
    a[wy + 38:wy + 40, wx:wx + ww] = WOOD[2]
    ky = SILL - 118                                 # latch and ring
    a[ky - 1:ky + 23, x0 + 5:x0 + 13] = INK
    a[ky:ky + 22, x0 + 6:x0 + 12] = iron
    a[ky:ky + 22, x0 + 6:x0 + 7] = shine
    a[ky + 7:ky + 17, x0 + 5:x0 + 15] = INK
    a[ky + 8:ky + 16, x0 + 6:x0 + 14] = (214, 164, 88)
    a[ky + 10:ky + 14, x0 + 8:x0 + 12] = INK
    a[y0:y0 + 2, x0:] = INK
    a[y0:SILL, x0:x0 + 2] = INK
    a[SILL - 2:SILL, x0:] = INK
    p = a[TOP:, X - 40:].astype(float)              # no more purple light: floor and post go back to plain brown
    r, g, b = p[..., 0], p[..., 1], p[..., 2]
    m = (b > g + 14) & (b > r - 22) & (p.mean(-1) > 48)
    yy, xx = np.mgrid[TOP:a.shape[0], X - 40:a.shape[1]]
    m &= (yy >= SILL) | ((xx < X) & (xx >= X - 7) & (yy > 300))
    lum = p.mean(-1)[..., None]
    a[TOP:, X - 40:] = np.where(m[..., None], (34 + lum * .19) * np.array([1.42, .8, .87]), p).clip(0, 255)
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
    return a


def room():
    a = np.array(Image.open(os.path.join(DIR, 'source', 'room-raw.png')).convert('RGB'))
    a = night_door(hearth(a.copy()))
    fire(a, 0)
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
    a = np.delete(a, np.s_[62:118], 1)              # shorter, so it can stand to the left
    under = a[84:, 18:248]
    under[under[..., 3] == 0] = INK + (100,)        # its shadow on the rug
    return a


if __name__ == '__main__':
    Image.fromarray(room()).save(os.path.join(DIR, 'room.png'), optimize=True)
    Image.fromarray(table()).save(os.path.join(DIR, 'table.png'), optimize=True)
