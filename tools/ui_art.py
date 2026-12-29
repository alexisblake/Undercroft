"""Draws the "Relic" interface: gold and navy frames, card fronts, the card back, piles and the wall behind it all.

python3 tools/ui_art.py      -> art/ui/*.png

One art pixel = one screen pixel, like the characters. Frames are 32x32 and stretch by their middle (border-image, slice 8).
"""
import os
import numpy as np
from PIL import Image, ImageDraw

DIR = os.path.join(os.path.dirname(__file__), '..', 'art', 'ui')
OUT = (16, 12, 32)
HI, GOLD, DIM = (246, 212, 132), (204, 152, 76), (122, 80, 58)
IVORY, IVORY_EDGE = (250, 240, 216), (206, 182, 150)
CARD_W, CARD_H, ART_H = 104, 176, 72


def save(im, name):
    im.save(os.path.join(DIR, name + '.png'), optimize=True)


def frame(name, rings, cut=2, studs=False, size=32):
    """rings = (lit color, shaded color) from the outside in; light comes from the top left."""
    im = Image.new('RGBA', (size, size))
    p, s = im.load(), size - 1
    for y in range(size):
        for x in range(size):
            cx, cy = min(x, s - x), min(y, s - y)
            d = min(cx, cy)
            if cx + cy < cut:
                continue
            if d < len(rings):
                d = min(d, cx + cy - cut)
                p[x, y] = rings[d][0 if x + y < s else 1] + (255,)
    if studs:
        key = {'o': OUT, 'G': HI, 'g': GOLD, 'd': DIM}
        for y, row in enumerate([' ooooo', 'oGGggo', 'oGgggo', 'oggddo', 'oggddo', 'ooooo ']):
            for x, c in enumerate(row):
                if c != ' ':
                    for X in (x, s - x):
                        for Y in (y, s - y):
                            p[X, Y] = key[c] + (255,)
    save(im, name)


def rounded(d, box, r, color):
    d.rounded_rectangle((box[0], box[1], box[2] - 1, box[3] - 1), r, fill=color)


# darkest to lightest
FIELD = {
    'atk': [(58, 16, 42), (98, 24, 52), (148, 40, 64), (198, 70, 78), (232, 120, 96)],
    'def': [(16, 28, 62), (22, 52, 88), (34, 88, 120), (58, 134, 154), (112, 186, 186)],
    'skill': [(66, 34, 32), (110, 62, 40), (164, 100, 48), (214, 150, 66), (246, 204, 116)],
    'boon': [(34, 18, 62), (58, 34, 98), (92, 58, 142), (138, 96, 186), (190, 150, 222)],
    'curse': [(20, 18, 34), (38, 34, 54), (62, 56, 80), (92, 86, 110), (128, 122, 146)],
    'ult': [(96, 44, 36), (160, 92, 44), (214, 150, 66), (246, 204, 116), (255, 240, 190)],
}


# the calm, dark pair of colors behind the ring
RAYS = {
    'atk': ((80, 20, 40), (108, 28, 50)), 'def': ((18, 40, 74), (22, 54, 92)), 'skill': ((88, 50, 30), (118, 70, 38)),
    'boon': ((44, 26, 86), (58, 34, 108)), 'curse': ((32, 29, 47), (44, 40, 62)), 'ult': ((146, 84, 40), (184, 118, 52)),
}
DUO_RINGS = ((25, 47), (61, 25))                # css/style.css puts the two symbols on the same spots


def medal(w, h, name, studs=False):
    """The picture window of a card: rays in the card type's color and a gold ring that holds the symbol."""
    y, x = np.mgrid[0:h, 0:w] + .5
    duo = name == 'duo'

    def rays(k):
        lo, hi = RAYS[k]
        odd = np.degrees(np.arctan2(y - h / 2, x - w / 2)) % 22.5 < 11.25
        return np.where(odd[..., None], lo, hi)
    a = rays('atk' if duo else name.split('-')[0]).astype('uint8')
    if duo:                                     # the second patron's half, lower right
        a = np.where((x / w + y / h > 1)[..., None], rays('def'), a).astype('uint8')

    def ring(cx, cy, r):
        X, Y = x - cx, y - cy
        q = np.hypot(X, Y)
        for lim, c in ((r, OUT), (r - 1, GOLD), (r - 3, DIM), (r - 3.8, OUT), (r - 4.8, (26, 21, 50)), (r * .67, (34, 28, 64))):
            a[q < lim] = c
        a[(q < r - 1) & (q >= r - 2.4) & (X + Y < 0)] = HI
        if studs and not duo:                   # rares and ultimates: four gold studs on the ring
            for sx in (-1, 1):
                for sy in (-1, 1):
                    d = np.abs(X - sx * (r - 2.5) * .7071) + np.abs(Y - sy * (r - 2.5) * .7071)
                    a[d < 5] = OUT; a[d < 4] = GOLD; a[d < 2.4] = HI
    if duo:
        for c in DUO_RINGS:
            ring(*c, 22.6)
    else:
        ring(w / 2, h / 2, 35.6)
    return Image.fromarray(a).convert('RGBA')


def card(name, c, rare=False):
    W, H = CARD_W, CARD_H
    im = Image.new('RGBA', (W, H))
    d = ImageDraw.Draw(im)
    stock, edge = (HI, GOLD) if rare or name == 'ult' else (IVORY, IVORY_EDGE)
    rounded(d, (0, 0, W, H), 7, OUT)
    rounded(d, (1, 1, W - 1, H - 1), 6, edge)
    rounded(d, (1, 1, W - 2, H - 3), 6, stock)
    rounded(d, (5, 5, W - 5, H - 6), 4, OUT)
    rounded(d, (6, 6, W - 6, H - 7), 3, GOLD)
    rounded(d, (6, 6, W - 7, H - 8), 3, HI)
    rounded(d, (7, 7, W - 7, H - 8), 2, GOLD)
    rounded(d, (8, 8, W - 8, H - 9), 2, OUT)
    art = medal(W - 18, ART_H, name, rare or name == 'ult')
    im.paste(art, (9, 9))
    ry = 9 + ART_H - 1                          # name ribbon, folded around both sides
    ty = ry + 18                                # parchment
    rounded(d, (9, ty, W - 9, H - 10), 1, (236, 218, 180))
    d.line([(9, H - 11), (W - 10, H - 11)], fill=(206, 176, 134))
    d.line([(9, ty + 1), (W - 10, ty + 1)], fill=(250, 238, 208))
    for flip in (0, 1):
        p = [(1, ry + 5), (9, ry + 5), (9, ry + 22), (1, ry + 22), (4, ry + 13)]
        d.polygon([(W - 1 - x if flip else x, y) for x, y in p], fill=c[1], outline=OUT)
    d.rectangle((5, ry, W - 6, ry + 17), fill=OUT)
    d.rectangle((6, ry + 1, W - 7, ry + 16), fill=c[1] if name.startswith('ult') else c[2])
    d.line([(6, ry + 1), (W - 7, ry + 1)], fill=c[3])
    d.line([(6, ry + 16), (W - 7, ry + 16)], fill=c[1])
    save(im, 'card-' + name)


def gem(name, r, light, mid, dark):
    """A faceted diamond in a gold setting; the game writes the cost on the big one."""
    s = r * 2 + 1
    im = Image.new('RGBA', (s, s))
    p = im.load()
    for y in range(s):
        for x in range(s):
            q = r - abs(x - r) - abs(y - r)
            if q < 0:
                continue
            c = OUT if q == 0 else HI if q == 1 and x + y < s else GOLD if q in (1, 2) else OUT if q == 3 else None
            p[x, y] = (c or (light if x < r and y < r else dark if x >= r and y >= r else mid)) + (255,)
    save(im, name)


def back():
    w, h = 44, 62
    im = Image.new('RGBA', (w, h))
    d = ImageDraw.Draw(im)
    rounded(d, (0, 0, w, h), 5, OUT)
    rounded(d, (1, 1, w - 1, h - 1), 4, IVORY_EDGE)
    rounded(d, (1, 1, w - 2, h - 3), 4, IVORY)
    rounded(d, (4, 4, w - 4, h - 5), 2, OUT)
    rounded(d, (5, 5, w - 5, h - 6), 1, GOLD)
    rounded(d, (6, 6, w - 6, h - 7), 1, (34, 28, 66))
    for y in range(7, h - 8):
        for x in range(7, w - 7):
            if (x + y) % 8 == 0 or (x - y) % 8 == 0:
                im.putpixel((x, y), (56, 46, 98, 255))
    cx, cy = w // 2, h // 2 - 1
    for ry, rx, c in ((15, 11, OUT), (13, 9, GOLD), (11, 7, (110, 30, 62))):
        d.polygon([(cx, cy - ry), (cx + rx, cy), (cx, cy + ry), (cx - rx, cy)], fill=c)
    save(im, 'card-back')
    for name, n in (('pile-full', 3), ('pile-low', 1)):
        s = Image.new('RGBA', (w, h + 6))
        for i in range(n, -1, -1):
            s.alpha_composite(im, (0, i * 2 + 6 - n * 2))
        save(s, name)


def wall():
    im = Image.new('RGB', (96, 64), (27, 22, 46))
    d = ImageDraw.Draw(im)
    for r in range(4):
        y = r * 16
        d.line([(0, y), (96, y)], fill=(19, 15, 35))
        for x in range((0 if r % 2 else 24) - 48, 96, 48):
            d.line([(x, y), (x, y + 15)], fill=(19, 15, 35))
            d.line([(x + 2, y + 2), (x + 45, y + 2)], fill=(33, 28, 54))
    save(im, 'wall')


if __name__ == '__main__':
    frame('panel', [(OUT, OUT), (HI, GOLD), (GOLD, DIM), (OUT, OUT), ((58, 50, 96), (38, 32, 70))], studs=True)
    frame('button', [(OUT, OUT), (HI, GOLD), (OUT, OUT), ((190, 74, 98), (96, 22, 52))])
    frame('button-quiet', [(OUT, OUT), (GOLD, DIM), (OUT, OUT), ((78, 68, 126), (38, 32, 70))])
    frame('slot', [(OUT, OUT), (DIM, GOLD), (OUT, OUT)], cut=1)
    for k, c in FIELD.items():
        card(k, c)
        if k in ('atk', 'def', 'skill'):
            card(k + '-rare', c, rare=True)
    card('duo', FIELD['atk'], rare=True)
    gem('gem-cost', 11, (92, 76, 146), (58, 48, 104), (38, 30, 74))
    gem('gem-on', 9, (255, 180, 160), (216, 72, 90), (140, 28, 64))
    gem('gem-off', 9, (58, 48, 96), (42, 34, 74), (30, 24, 56))
    back()
    wall()
