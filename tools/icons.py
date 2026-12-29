#!/usr/bin/env python3
"""Card icons from Lexi's sketches: gives every icon the same outline and builds the three sizes the game uses.
Source: art/icons/source/NAME.png (PixelLab, drawn at game size). Output: art/icons/NAME.png (66, cards), NAME-36.png
(doors, duo cards, headings) and NAME-18.png (health bars, enemy moves, top row). Run: python3 tools/icons.py"""
import os
import numpy as np
from PIL import Image

D = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'art', 'icons')
LINE = (16, 12, 32)
NAMES = ['flame', 'eye', 'sela', 'rose', 'anvil', 'attack', 'shield', 'heal', 'feather', 'target', 'skull', 'curse', 'multi', 'card']
SPIKES = {'attack', 'multi'}          # thin points came out navy: they become orange, then get the outline
KEEP = {'eye'}                        # the lashes are navy on purpose


def grow(m):
    o = m.copy()
    o[1:] |= m[:-1]; o[:-1] |= m[1:]; o[:, 1:] |= m[:, :-1]; o[:, :-1] |= m[:, 1:]
    return o


def dark(rgb):
    r, g, b = (rgb[..., i].astype(int) for i in range(3))
    return (r < 50) & (g < 55) & (b < 95)


def strip_outline(a, limit=6):
    """Removes navy that touches the outside, layer by layer, so every icon starts from its bare shape."""
    for _ in range(limit):
        edge = (a[..., 3] > 0) & grow(a[..., 3] == 0) & dark(a[..., :3])
        if not edge.any():
            break
        a[edge] = 0
    return a


def specks(a, least=3):
    m = a[..., 3] > 0
    seen = np.zeros_like(m)
    for y, x in zip(*np.nonzero(m)):
        if seen[y, x]:
            continue
        todo, part = [(y, x)], []
        seen[y, x] = True
        while todo:
            p, q = todo.pop(); part.append((p, q))
            for v in (-1, 0, 1):
                for h in (-1, 0, 1):
                    i, j = p + v, q + h
                    if 0 <= i < m.shape[0] and 0 <= j < m.shape[1] and m[i, j] and not seen[i, j]:
                        seen[i, j] = True; todo.append((i, j))
        if len(part) < least:
            for p in part:
                a[p] = 0
    return a


def outline(a, w=1):
    for _ in range(w):
        m = a[..., 3] > 0
        a[grow(m) & ~m] = (*LINE, 255)
    return a


def bare(n):
    a = np.array(Image.open(f'{D}/source/{n}.png').convert('RGBA'))
    a[a[..., 3] < 128] = 0
    a[a[..., 3] > 0, 3] = 255
    if n in SPIKES:
        a[(a[..., 3] > 0) & dark(a[..., :3])] = (226, 120, 44, 255)
    elif n not in KEEP:
        a = strip_outline(a)
    if n == 'card':                   # leftover navy smudges along the bottom become the cards' own shadow color
        r, g, b = (a[..., i].astype(int) for i in range(3)); low = np.zeros(r.shape, bool); low[60:] = True
        a[low & (a[..., 3] > 0) & (r + g + b < 330)] = (139, 124, 160, 255)
    if n == 'curse':                  # brighter violet, so it stands out on the gray card
        c = a[..., :3].astype(float); c = c * (1.25, 1.12, 1.5) + (14, 4, 26)
        a[..., :3] = np.where(a[..., 3:] > 0, np.clip(c, 0, 255), 0).astype('uint8')
    return specks(a)


def crop(a, pad):
    y, x = np.nonzero(a[..., 3])
    return np.pad(a[y.min():y.max() + 1, x.min():x.max() + 1], ((pad, pad), (pad, pad), (0, 0)))


def square(a, size):
    im = Image.fromarray(a); o = Image.new('RGBA', (size, size))
    o.paste(im, ((size - im.width) // 2, (size - im.height) // 2)); return o


def small(a, size):
    a = crop(a, 0); h, w = a.shape[:2]; k = (size - 2) / max(h, w)
    f = a.astype(float); f[..., :3] *= f[..., 3:] / 255
    wh = (max(1, round(w * k)), max(1, round(h * k)))
    ch = [np.asarray(Image.fromarray(f[..., i].astype('float32')).resize(wh, Image.BOX)) for i in range(4)]
    al = ch[3]; o = np.zeros((*al.shape, 4), 'uint8'); on = al > 115
    for i in range(3):
        o[..., i][on] = np.clip(ch[i][on] / (al[on] / 255), 0, 255)
    o[on, 3] = 255
    return square(outline(crop(o, 1)), size)


def heart():
    """The heart inside Sela's charm, on its own: HP in the top row."""
    a = bare('sela'); r, g, b = (a[..., i].astype(int) for i in range(3))
    m = (a[..., 3] > 0) & (r > 110) & (r - g > 45) & (b > 55)
    ys, xs = np.nonzero(m); cy, cx = int(np.median(ys)), int(np.median(xs))
    box = np.zeros_like(m); box[cy - 15:cy + 17, cx - 16:cx + 17] = True
    a[~(m & box)] = 0
    # fill the bright spot back in
    f = a[..., 3] > 0
    for y in range(f.shape[0]):
        x = np.nonzero(f[y])[0]
        if len(x) > 6:
            for q in range(x[0], x[-1]):
                if not f[y, q] and f[:y, q].any() and f[y + 1:, q].any():
                    a[y, q] = (255, 214, 208, 255)
    return specks(a, 60)


if __name__ == '__main__':
    for n in NAMES:
        a = bare(n)
        square(outline(crop(a, 1)), 66).save(f'{D}/{n}.png')
        small(a, 36).save(f'{D}/{n}-36.png')
        s = a.copy()
        if n == 'eye':                # the rays are too fine at 18px
            y, x = np.nonzero(s[..., 3]); lab = s[..., 3] > 0; mid = np.zeros_like(lab)
            sy, sx = int(np.median(y)), int(np.median(x)); mid[sy, sx] = True
            for _ in range(90):
                mid = grow(mid) & lab
            s[~mid] = 0
        if n == 'curse':              # one wisp instead of three: the lowest
            y, x = np.nonzero(s[..., 3]); lab = s[..., 3] > 0; mid = np.zeros_like(lab); mid[y.max()] = lab[y.max()]
            for _ in range(120):
                mid = grow(mid) & lab
            s[~mid] = 0
        small(s, 18).save(f'{D}/{n}-18.png')
    small(heart(), 36).save(f'{D}/heart-36.png'); small(heart(), 18).save(f'{D}/heart-18.png')
