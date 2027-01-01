"""Draws the map: a 448x720 night map in navy, violet and gold, and the round pins that sit on it. No generations.

python3 tools/map.py      -> art/map/*.png

Where the pins go is set in src/data/places.js. Keep them between x 76 and 372 and y 130 and 560: small phones only show that part.
"""
import os
import re
import numpy as np
from PIL import Image, ImageDraw
from ui_art import OUT, HI, GOLD, DIM

ROOT = os.path.join(os.path.dirname(__file__), '..')
DIR = os.path.join(ROOT, 'art', 'map')
W, H = 448, 720
SEA, SEA_LOW, WAVE = (22, 19, 48), (17, 14, 38), (44, 40, 86)
LAND, LAND_HI, SHORE = (58, 48, 92), (68, 57, 106), (40, 33, 70)
rng = np.random.default_rng(4)


def places():
    """Positions from the game's own list, so roads always end at the pins."""
    src = open(os.path.join(ROOT, 'src', 'data', 'places.js')).read()
    return {m[0]: (int(m[1]), int(m[2])) for m in re.findall(r"id:'(\w+)'.*?x:(\d+),y:(\d+)", src)}


def noise(cell):
    """Smooth random hills between -1 and 1."""
    g = rng.uniform(-1, 1, (H // cell + 3, W // cell + 3))
    y, x = np.mgrid[:H, :W] / cell
    i, j = y.astype(int), x.astype(int)
    f, k = y - i, x - j
    f, k = f * f * (3 - 2 * f), k * k * (3 - 2 * k)
    return (g[i, j] * (1 - f) + g[i + 1, j] * f) * (1 - k) + (g[i, j + 1] * (1 - f) + g[i + 1, j + 1] * f) * k


def grow(m, n):
    for _ in range(n):
        p = np.pad(m, 1)
        m = m | p[:-2, 1:-1] | p[2:, 1:-1] | p[1:-1, :-2] | p[1:-1, 2:]
    return m


def coast(P):
    yy, xx = np.mgrid[:H, :W]
    d = ((xx - 224) / 196.) ** 2 + ((yy - 350) / 268.) ** 2
    return d + noise(70) * .2 + noise(28) * .13 + noise(11) * .05 < .98


def ground(land):
    yy, xx = np.mgrid[:H, :W]
    a = np.zeros((H, W, 3), 'uint8')
    a[:] = SEA
    a[(noise(60) > .25) & ((xx + yy) % 2 == 0)] = SEA_LOW
    for n, c in ((13, (30, 26, 62)), (12, SEA), (8, (36, 32, 74)), (7, SEA), (3, OUT)):       # rings of water along the shore
        a[grow(land, n)] = c
    a[land] = LAND
    hills = noise(46)
    a[land & (hills > .2) & ((xx + yy) % 2 == 0)] = LAND_HI
    a[land & (hills > .42)] = LAND_HI
    inner = ~grow(~land, 1)
    a[land & ~inner] = GOLD
    a[inner & ~(~grow(~land, 3))] = SHORE
    return a


def tree(d, x, y, big):
    r = 5 if big else 4
    d.rectangle((x - 1, y - 3, x, y), fill=(44, 28, 46))
    for k, c in ((0, OUT), (1, (30, 62, 74)), (2, (42, 86, 90))):
        d.polygon([(x - r + k - 1, y - 3 - k), (x + r - k, y - 3 - k), (x - .5, y - 3 * r + 2 * k)], fill=c)


def mountain(d, x, y, s):
    d.polygon([(x - s - 1, y), (x, y - int(s * 1.35) - 2), (x + s + 1, y)], fill=OUT)
    d.polygon([(x - s + 1, y - 1), (x, y - int(s * 1.35)), (x + s - 1, y - 1)], fill=(60, 52, 88))
    d.polygon([(x - s + 1, y - 1), (x, y - int(s * 1.35)), (x + s // 5, y - s // 2), (x - s // 6, y - 1)], fill=(122, 114, 158))
    t = y - int(s * 1.35)
    d.polygon([(x, t), (x - s // 3, t + s // 2), (x - s // 8, t + s // 3), (x + s // 8, t + s // 2), (x + s // 3, t + s // 2)], fill=(216, 210, 232))


def house(d, x, y, w, lit=True):
    h = w * 2 // 3
    d.rectangle((x - 1, y - h - 1, x + w, y), fill=OUT)
    d.rectangle((x, y - h, x + w - 1, y - 1), fill=(96, 74, 108))
    d.polygon([(x - 3, y - h), (x + w // 2, y - h - w // 2 - 2), (x + w + 2, y - h)], fill=OUT)
    d.polygon([(x - 1, y - h - 1), (x + w // 2, y - h - w // 2), (x + w, y - h - 1)], fill=(120, 48, 66))
    d.rectangle((x + 2, y - h + 2, x + 3, y - h + 4), fill=(255, 210, 110) if lit else OUT)
    d.rectangle((x + w - 4, y - 4, x + w - 3, y - 1), fill=OUT)


def road(a, land, p, q, bend, dark):
    """A dotted line with a slight bend."""
    p, q = np.array(p, float), np.array(q, float)
    n = np.array([-(q - p)[1], (q - p)[0]]) * bend
    t = np.linspace(0, 1, 400)[:, None]
    line = (1 - t) ** 2 * p + 2 * t * (1 - t) * ((p + q) / 2 + n) + t ** 2 * q
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(line, axis=0).T))]
    for at in np.arange(34, s[-1] - 32, 9):
        x, y = line[np.searchsorted(s, at)].round().astype(int)
        a[y - 1:y + 3, x - 2:x + 3] = OUT
        a[y - 0:y + 2, x - 1:x + 2] = (104, 92, 140) if dark else HI
    return line


def picture():
    P = places()
    land = coast(P)
    a = ground(land)
    home = P['pub']
    lines = [road(a, land, home, P['smithy'], .10, False), road(a, land, home, P['undercroft'], .12, False)]
    hidden = [k for k in P if k.startswith('locked')]
    for i, k in enumerate(hidden):
        start = P[['undercroft', 'smithy', 'pub'][i % 3]]
        lines.append(road(a, land, start, P[k], (-1) ** i * .14, True))
    taken = np.zeros((H, W), bool)                  # keeps pins, labels and roads free
    yy, xx = np.mgrid[:H, :W]
    for x, y in P.values():
        taken |= (abs(xx - x) < 42) & (yy > y - 36) & (yy < y + 54)
    for l in lines:
        for x, y in l[::12]:
            taken |= np.hypot(xx - x, yy - y) < 9
    room = ~grow(~land, 7)
    im = Image.fromarray(a); d = ImageDraw.Draw(im)
    things = []

    def scatter(n, cx, cy, r, w, h, draw):
        for _ in range(n * 30):
            if n == 0:
                return
            q, s = rng.uniform(0, 6.3), r * rng.uniform(0, 1) ** .6
            x, y = int(cx + np.cos(q) * s), int(cy + np.sin(q) * s * .7)
            box = (slice(max(0, y - h), y + 1), slice(max(0, x - w), x + w))
            if not (0 < y < H and 0 < x < W) or taken[box].any() or not room[box].all():
                continue
            taken[max(0, y - h // 2):y + 2, max(0, x - w):x + w] = True
            things.append((y, draw, x)); n -= 1
    for cx, cy, r, n in ((230, 130, 90, 6), (360, 300, 60, 4), (100, 440, 50, 3)):
        scatter(n, cx, cy, r, 17, 24, lambda x, y, s=None: mountain(d, x, y, int(11 + (x * 7 + y) % 6)))
    for cx, cy, r, n in ((90, 260, 60, 16), (250, 530, 90, 26), (330, 420, 60, 12), (200, 200, 60, 10), (300, 250, 50, 8)):
        scatter(n, cx, cy, r, 6, 14, lambda x, y: tree(d, x, y, (x + y) % 2))
    scatter(7, home[0], home[1] + 6, 74, 10, 17, lambda x, y: house(d, x - 6, y, 11 + x % 3))
    for y, draw, x in sorted(things, key=lambda t: t[0]):
        draw(x, y)
    water = ~grow(land, 18)                         # little waves
    for _ in range(400):
        x, y = int(rng.integers(8, W - 16)), int(rng.integers(8, H - 8))
        if water[y - 3:y + 4, x - 6:x + 14].all():
            d.line([(x, y), (x + 2, y - 2), (x + 4, y), (x + 6, y - 2), (x + 8, y)], fill=WAVE)
            water[y - 14:y + 15, max(0, x - 22):x + 30] = False
    return im


S = 60


def medal(field, ring=(HI, GOLD, DIM)):
    """A round pin with the card rings' gold setting."""
    y, x = np.mgrid[:S, :S] + .5
    X, Y = x - S / 2, y - S / 2
    q = np.hypot(X, Y)
    a = np.zeros((S, S, 4), 'uint8')
    for lim, c in ((29, OUT), (28, ring[1]), (25.5, ring[2]), (24.5, OUT), (23.5, field[0]), (17, field[1])):
        a[q < lim] = c + (255,)
    a[(q < 28) & (q >= 26.2) & (X + Y < 0)] = ring[0] + (255,)
    return Image.fromarray(a)


def pins():
    def save(im, n):
        im.save(os.path.join(DIR, n + '.png'), optimize=True)
    p = medal(((44, 26, 86), (70, 42, 124)))        # the way down: the cold purple grate from the street outside the pub
    d = ImageDraw.Draw(p)
    d.pieslice((17, 15, 42, 40), 180, 360, fill=OUT); d.rectangle((17, 27, 42, 44), fill=OUT)
    d.pieslice((20, 18, 39, 37), 180, 360, fill=(150, 104, 226)); d.rectangle((20, 27, 39, 42), fill=(112, 70, 190))
    d.rectangle((20, 36, 39, 42), fill=(78, 46, 146))
    for x in (23, 28, 33):
        d.rectangle((x, 18, x + 1, 43), fill=OUT)
    d.rectangle((18, 29, 41, 30), fill=OUT)
    d.rectangle((15, 43, 44, 45), fill=OUT); d.rectangle((16, 43, 43, 44), fill=(128, 120, 156))
    save(p, 'pin-dungeon')
    p = medal(((88, 50, 30), (118, 70, 38)))        # the pub: a tankard, like its sign
    d = ImageDraw.Draw(p)
    d.ellipse((34, 24, 46, 40), fill=OUT); d.ellipse((36, 26, 44, 38), fill=GOLD); d.ellipse((38, 29, 42, 35), fill=OUT)
    d.rectangle((16, 20, 38, 45), fill=OUT); d.rectangle((18, 22, 36, 43), fill=(176, 108, 58)); d.rectangle((18, 22, 23, 43), fill=(214, 146, 82))
    for y in (27, 38):
        d.rectangle((18, y, 36, y + 2), fill=(146, 140, 172)); d.rectangle((18, y, 23, y), fill=(222, 218, 236))
    for x, y, r in ((18, 20, 4), (25, 18, 5), (32, 19, 5), (37, 21, 3)):
        d.ellipse((x - r - 1, y - r - 1, x + r + 1, y + r + 1), fill=OUT)
    for x, y, r in ((18, 20, 4), (25, 18, 5), (32, 19, 5), (37, 21, 3)):
        d.ellipse((x - r, y - r, x + r, y + r), fill=(250, 240, 216))
    d.rectangle((18, 20, 36, 23), fill=(250, 240, 216))
    save(p, 'pin-pub')
    p = medal(((80, 20, 40), (108, 28, 50)))        # the smithy: the anvil from the cards
    icon = Image.open(os.path.join(ROOT, 'art', 'icons', 'anvil-36.png')).convert('RGBA')
    p.alpha_composite(icon, (12, 12))
    save(p, 'pin-smithy')
    g = ((96, 90, 124), (66, 60, 92), (48, 43, 70))
    p = medal(((24, 21, 42), (31, 27, 52)), g)      # not open yet: a padlock in the dark
    d = ImageDraw.Draw(p)
    d.arc((22, 15, 37, 34), 180, 360, fill=(96, 90, 124), width=3)
    d.rectangle((22, 24, 24, 29), fill=(96, 90, 124)); d.rectangle((35, 24, 37, 29), fill=(96, 90, 124))
    d.rectangle((18, 28, 41, 44), fill=OUT); d.rectangle((19, 29, 40, 43), fill=(66, 60, 92)); d.line([(19, 29), (40, 29)], fill=(96, 90, 124))
    d.ellipse((27, 32, 32, 37), fill=OUT); d.rectangle((29, 36, 30, 40), fill=OUT)
    save(p, 'pin-locked')


if __name__ == '__main__':
    os.makedirs(DIR, exist_ok=True)
    picture().save(os.path.join(DIR, 'map.png'), optimize=True)
    pins()
