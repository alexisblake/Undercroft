"""Builds the pub, one long room of 768x720 that slides left and right behind a 390px phone screen, and its table.

python3 tools/pub.py

PixelLab draws the whole wall as one picture (768x340) and the floorboards as another, so beams, plaster, paneling and
boards run through without a break. This file joins them, lights the floor, draws the dark ceiling and lays down the visitor's
rug. The table stands on its own rug in one picture, a separate layer so heroes can sit behind it. No generations.
"""
import colorsys
import os
import numpy as np
from PIL import Image
from backgrounds import flame
from hero_set import mask_rogue

DIR = os.path.join(os.path.dirname(__file__), '..', 'art', 'pub')
W, H = 768, 720
FLOOR = 396                                         # where the wall meets the floor
WALL = (12, 302)                                    # rows of the wall picture that are used
BOARD = np.array([62., 34., 38.])                  # color every floorboard is brought to
ROWS = (14, 17, 20, 24, 29, 35, 42, 50, 60, 70)     # height of each row of boards, back to front
FIRE, LAMPS = 487, (150, 369, 604)                  # where the light comes from
VISITOR_RUG = (574, 530)                            # where its picture goes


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


def pub():
    w = raw('wall')
    p = w.astype(int)                               # plaster a little darker, so faces and silver hair stand out
    m = (p[..., 2] > p[..., 1] + 14) & (p.mean(-1) > 105) & (p[..., 0] < 190)
    w[m] = (p[m] * .8).astype('uint8')
    a = np.vstack([ceiling(w), w[WALL[0]:WALL[1]], floor()]).round().astype('uint8')
    r = np.array(Image.open(os.path.join(DIR, 'source', 'visitor-rug-raw.png')).convert('RGBA'))
    x, y = VISITOR_RUG
    m = r[..., 3] > 0
    a[y:y + r.shape[0], x:x + r.shape[1]][m] = (r[m][:, :3] * np.array([.86, .8, .84])).astype('uint8')     # the corner by the door is dim
    return a


WOOD = {(87, 32, 52): (78, 44, 45), (110, 48, 55): (102, 60, 50), (137, 72, 59): (134, 80, 56), (70, 21, 48): (60, 34, 43),
        (47, 11, 40): (44, 25, 42), (57, 17, 42): (50, 28, 43)}         # the table's magenta browns -> the room's browns
WOOD_TOP = {(74, 22, 49): (62, 35, 44), (83, 23, 48): (73, 41, 44), (53, 14, 47): (44, 25, 42)}     # the rug has these too


def table():
    """The table on its rug, in the room's wood, without the flat disc PixelLab put behind the candle flame."""
    a = np.array(Image.open(os.path.join(DIR, 'source', 'table-rug-raw.png')).convert('RGBA'))
    old = a.copy()
    same = lambda c: (old[..., :3] == c).all(-1) & (old[..., 3] > 0)
    back = np.where(a[:, 80, 3] > 0)[0][0]          # back edge of the tabletop
    disc = same((212, 151, 76))
    disc[38:] = False
    for k, v in WOOD.items():
        a[same(k)] = v + (255,)
    for k, v in WOOD_TOP.items():
        m = same(k)
        m[84:] = False
        a[m] = v + (255,)
    a[:back][disc[:back]] = 0
    a[back:][disc[back:]] = (134, 80, 56, 255)
    a[back, 140:176][disc[back, 140:176]] = (7, 5, 39, 255)
    return a


SEATED = {'knight': 120, 'rogue': 124, 'mage': 122}              # row where the table edge cuts a seated hero


def people():
    """The heroes' calm poses, 192x192, drawn by PixelLab at pub size. Seated ones end at the table's back edge."""
    out = {}
    for who, cut in SEATED.items():
        for pose in ('standing', 'seated'):
            p = np.array(Image.open(os.path.join(DIR, 'source', 'people', f'{who}-{pose}.png')).convert('RGBA'))
            if pose == 'seated':
                p[cut:] = 0
            out[f'{who}-{pose}'] = p
        p = np.array(Image.open(os.path.join(DIR, 'source', 'people', f'{who}-behind.png')).convert('RGBA'))
        out[f'{who}-behind'] = p
    q = np.array(Image.open(os.path.join(DIR, 'source', 'people', 'questmaster-d.png')).convert('RGBA'))
    out['questmaster'] = q[:, ::-1]                 # mirrored: he faces the heroes
    out['smith'] = np.array(Image.open(os.path.join(DIR, 'source', 'people', 'smith.png')).convert('RGBA'))
    return out


FIREBOX = (455, 300, 515, 376)                      # the part of the room that moves
WAIST = {'knight': 108, 'rogue': 104, 'mage': 112, 'questmaster': 104}      # the row that disappears when they breathe out


def fire(a):
    """4 frames of the hearth, side by side; they lie exactly on top of pub.png."""
    fr = [a.copy() for _ in range(4)]
    flame(fr, (464, 312, 511, 369), lambda r, g, b: (r > 225) & (g > 110))
    x0, y0, x1, y1 = FIREBOX
    return np.concatenate([f[y0:y1, x0:x1] for f in fr], 1)


def breathe(p, waist):
    """Two frames: upright, then everything above the waist one pixel lower."""
    q = p.copy()
    q[1:waist + 1] = p[:waist]
    q[0] = 0
    return np.concatenate([p, q], 1)


MOVES = {'walk': range(1, 13), 'rise': range(1, 12), 'away': range(1, 11)}      # frames used from the 13-frame strips in source/people (0 = the still)
# The Rogue squats down to put her mug on the floor. Behind a table that would hide her, so those frames are lifted (rows),
# and the frames with the mug standing at her feet are left out.
ROGUE_RISE = [(1, 2), (2, 9), (3, 17), (4, 30), (5, 27), (6, 18), (7, 8), (11, 0), (11, 0), (11, 0), (11, 0)]


def moves(who):
    """The strips for walking (a loop) and getting up (seated to standing), or nothing if they aren't drawn yet."""
    out = {}
    for name, use in MOVES.items():
        f = os.path.join(DIR, 'source', 'people', f'{who}-{name}.png')
        if os.path.exists(f):
            a = np.array(Image.open(f).convert('RGBA'))
            out[name] = [a[:, 192 * i:192 * (i + 1)].copy() for i in use]
            if (who, name) == ('rogue', 'rise'):
                out[name] = [np.pad(a[up:, 192 * i:192 * (i + 1)], ((0, up), (0, 0), (0, 0))) for i, up in ROGUE_RISE]
    return out


def color_mask_behind(who, p):
    """The same marks for a hero seen from behind. No face there, so colors alone are enough."""
    if who == 'rogue':
        return mask_rogue(p, True)
    on = p[..., 3] > 127
    hls = np.array([[colorsys.rgb_to_hls(*(c[:3] / 255.)) for c in row] for row in p])
    h, l, s = hls[..., 0] * 360, hls[..., 1], hls[..., 2]
    yy = np.mgrid[:p.shape[0], :p.shape[1]][0]
    near = lambda k: np.pad(k, 1)[:-2, 1:-1] | np.pad(k, 1)[2:, 1:-1] | np.pad(k, 1)[1:-1, :-2] | np.pad(k, 1)[1:-1, 2:]
    skin = (h >= 8) & (h < 32) & (l > .62) & (s > .4) & (yy > 90)
    if who == 'knight':
        gold = (h >= 8) & (h <= 55) & (s > .35) & (l < .9)
        hair = (l > .45) & ~gold & (yy < 122)        # everything pale that isn't trim, the warm shine too
        cloth = np.zeros_like(on)
        skin &= yy > 125                            # only her thighs; the gold on her gloves is lighter in places
    else:
        hair = (h >= 325) & (s > .4) & (yy > 60) & (yy < 145)
        cloth = (h >= 240) & (h <= 264) & (s > .24) & (l > .19) & (l < .4)
        skin &= (yy > 104) & (yy < 138)              # only her hand: the gold stars are lower
    m = np.zeros(on.shape, 'uint8')
    if who == 'mage':
        m[on] = 128
    m[cloth] = 32
    m[on & (l < .27) & near(~on)] = 128
    m[on & (l < .27) & near(hair & on)] = 128
    m[skin] = 64
    m[hair] = 255
    m[~on] = 0
    return m


def head_shift(still, p):
    """How far the head has moved from the still: the color mask finds eyes, bow and gloves by position."""
    y0, y1, x0, x1 = 20, 82, 92, 140
    ref = still[y0:y1, x0:x1].astype(int)
    best = None
    for dy in range(-6, 24):
        for dx in range(-6, 26):
            d = np.abs(p[y0 + dy:y1 + dy, x0 + dx:x1 + dx].astype(int) - ref).mean()
            if best is None or d < best[0]:
                best = (d, dx, dy)
    return best[1:]


def color_mask(who, p, shift=None):
    """Which pixels the style colors may touch. Same values as tools/color_mask.py: 255 hair, 64 skin, 32 cloth, 128 never."""
    if who == 'rogue':
        return mask_rogue(p)
    n = p.shape[0]
    on = p[..., 3] > 127
    hls = np.array([[colorsys.rgb_to_hls(*(c[:3] / 255.)) for c in row] for row in p])
    h, l, s = hls[..., 0] * 360, hls[..., 1], hls[..., 2]
    yy, xx = np.mgrid[:n, :n]
    moving, shift = shift is not None, shift or (0, 0)
    xx, yy = xx - shift[0], yy - shift[1]
    face = (yy >= 58) & (yy <= 80) & (((xx >= 98) & (xx <= 114)) | ((xx >= 120) & (xx <= 128)))       # eyes and lashes
    if who == 'knight':
        hair = (h >= 240) & (h <= 310) & (s >= .07) & (s <= .4) & (l > .33) & (yy < 116)
        hair |= (l > .92) & (yy < 60)               # the warm shine
        hair &= ~(face & (yy > 63)) & ~((yy > 98) & (xx > 78))      # not her eyes, not her gloves
        cloth = np.zeros_like(on)
    else:
        hair = (h >= 325) & (h <= 354) & (s > .4) & (yy < 125) & (yy > 45) & ~((yy > 94) & (xx > 99) & (xx < 123))      # not her book
        cloth = (h >= 244) & (h <= 262) & (s > .24) & (l > .19) & (l < .4)
        cloth &= ~((yy >= 58) & (yy <= 84) & (xx >= 96) & (xx <= 124))          # not her eyes
        face = on & ~cloth                          # only the cloak and hat take the outfit color
    skin = (h >= 10) & (h < 30) & (l > .62) & (s > .4) & (yy > 54)
    if who == 'knight':
        skin &= ~((yy > 114) & (yy < 151) & (xx > 93) & (xx < 111))         # the trim of her white cloth
        if moving:                                  # the cloth swings: below the face, skin is only what is at least 3 pixels wide
            around = lambda k, f: f([np.roll(k, (a, b), (0, 1)) for a in (-1, 0, 1) for b in (-1, 0, 1)], 0)
            skin &= (yy < 96) | around(around(skin, np.all), np.any)
    m = np.zeros((n, n), 'uint8')
    dark = on & (l < .27)
    near = lambda k: np.pad(k, 1)[:-2, 1:-1] | np.pad(k, 1)[2:, 1:-1] | np.pad(k, 1)[1:-1, :-2] | np.pad(k, 1)[1:-1, 2:]
    m[face] = 128
    m[cloth] = 32
    m[dark & (near(~on) | (near(hair & on) if who == 'knight' else False))] = 128           # outlines keep their navy
    if who == 'knight':                             # around her hair only the bow is cloth; the rest is outline
        bow = (xx > 49) & (xx < 71) & (yy > 27) & (yy < 74)
        ring = near(hair & on); ring |= near(ring)
        m[on & ~bow & ((yy < 84) | ((xx < 74) & (yy < 116) & (not moving)))] = 128
        m[on & (l < .45) & ring & ~bow] = 128
        m[on & bow & (l < .45) & near(~on)] = 128
    m[skin] = 64
    m[hair] = 255
    m[~on] = 0
    return m


if __name__ == '__main__':
    room = pub()
    Image.fromarray(room).save(os.path.join(DIR, 'pub.png'), optimize=True)
    Image.fromarray(fire(room)).save(os.path.join(DIR, 'fire.png'), optimize=True)
    Image.fromarray(table()).save(os.path.join(DIR, 'table.png'), optimize=True)
    os.makedirs(os.path.join(DIR, 'people'), exist_ok=True)
    for n, p in people().items():
        who, pose = (n.split('-') + ['standing'])[:2]
        m = (color_mask_behind if pose == 'behind' else color_mask)(who, p) if who in SEATED else None
        waist = 104 if n == 'knight-behind' else WAIST.get(who)          # her belt sits higher from behind
        if pose in ('standing', 'behind') and waist:            # seated ones breathe by sinking a pixel behind the table, in CSS; the smith stands still until his picture is approved
            p = breathe(p, waist)
            m = breathe(m[..., None], waist)[..., 0] if m is not None else None
        Image.fromarray(p).save(os.path.join(DIR, 'people', n + '.png'), optimize=True)
        if m is not None:
            Image.fromarray(m).save(os.path.join(DIR, 'people', n + '-mask.png'), optimize=True)
    for who in SEATED:
        still = people()[f'{who}-standing']
        for name, frames in moves(who).items():
            Image.fromarray(np.concatenate(frames, 1)).save(os.path.join(DIR, 'people', f'{who}-{name}.png'), optimize=True)
            m = np.concatenate([color_mask_behind(who, p) if name == 'away' else color_mask(who, p, head_shift(still, p)) for p in frames], 1)
            Image.fromarray(m).save(os.path.join(DIR, 'people', f'{who}-{name}-mask.png'), optimize=True)
