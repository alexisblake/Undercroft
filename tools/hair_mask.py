#!/usr/bin/env python3
"""Mark which pixels of the Knight's strips are hair, so custom hair colors never touch her cloth, sword or effects.

  python3 tools/hair_mask.py                 # every set
  python3 tools/hair_mask.py dawnbreaker     # one set ("base" = art/heroes/knight/*.png)
  python3 tools/hair_mask.py --preview DIR   # also write review sheets: red = hair, blue = hair outline, green = left alone

Writes <set>/hair-mask.png: one row per animation (order: ANIMS, same as HAIR_ROWS in src/art.js), one 128px cell per frame.
Red channel 255 = hair, 128 = dark hair outline (never takes the outfit color), 0 = anything else.
Shades find the candidates; position rules drop the cloth and sword. Look at the preview after every new set, and add
what the rules get wrong to FIX.
"""
import argparse, os
import numpy as np
from PIL import Image

ANIMS = ['idle', 'breathe', 'spin', 'atk', 'guard', 'hurt', 'yell', 'win', 'dead', 'fire', 'thorn', 'eye', 'heal']
SETS = ['base', 'rusted-blade', 'knights-sword', 'oathkeeper', 'dawnbreaker']
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'art', 'heroes', 'knight')
C = 128
# (set, animation, frame): [(x0, y0, x1, y1), ...] boxes that are not hair, whatever their shade
# (a 5th number makes it a line of that half-width from (x0, y0) to (x1, y1): a blade crossing her hair)
FIX = {
    ('base', 'atk', 5): [(0, 62, 127, 127), (98, 44, 127, 127)], ('base', 'atk', 6): [(0, 63, 127, 127), (0, 40, 44, 62)],
    ('rusted-blade', 'atk', 4): [(0, 63, 127, 127), (0, 57, 56, 127), (0, 30, 14, 60), (103, 26, 127, 127)],
    ('dawnbreaker', 'atk', 4): [(0, 64, 127, 127), (0, 61, 56, 127), (0, 38, 12, 60), (101, 14, 127, 127)],
    ('dawnbreaker', 'atk', 5): [(0, 63, 127, 127), (101, 40, 127, 127)],
    ('base', 'fire', 13): [(10, 43, 35, 61, 4)], ('base', 'thorn', 1): [(8, 44, 33, 61, 4)],
    ('base', 'dead', 1): [(60, 80, 127, 127), (62, 61, 76, 72)], ('base', 'dead', 3): [(57, 76, 67, 127), (60, 98, 127, 127)],
}
for t in range(7, 13): FIX['base', 'fire', t] = [(13, 35, 36, 59, 4)]
for t in range(4, 9): FIX['oathkeeper', 'fire', t] = [(9, 26, 29, 54, 3)]
# boxes where every hair shade is hair, even though a blade touches it
KEEP = {('base', 'thorn', 4): [(46, 8, 58, 22)], ('oathkeeper', 'fire', 3): [(36, 12, 50, 27)]}
for t in range(4, 9): KEEP['oathkeeper', 'fire', t] = [(18, 12, 52, 76)]
# (set, animation): flat shades of the slash trail and its shadow, never hair
TRAIL = {('base', 'atk'): [(215, 210, 224), (169, 161, 191), (130, 119, 150)], ('dawnbreaker', 'atk'): [(182, 173, 197)]}


def hsl(a):
    f = a[..., :3] / 255.; mx = f.max(-1); mn = f.min(-1); l = (mx + mn) / 2; d = mx - mn + 1e-9
    s = np.where(l > .5, d / (2 - mx - mn + 1e-9), d / (mx + mn + 1e-9)); r, g, b = f[..., 0], f[..., 1], f[..., 2]
    return np.where(mx == r, ((g - b) / d) % 6, np.where(mx == g, (b - r) / d + 2, (r - g) / d + 4)) * 60, s, l


def grow(m, r):
    o = np.zeros_like(m)
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            o[max(dy, 0):C + min(dy, 0), max(dx, 0):C + min(dx, 0)] |= m[max(-dy, 0):C + min(-dy, 0), max(-dx, 0):C + min(-dx, 0)]
    return o


def near(m, r):
    """How many pixels of m sit in the square of radius r around each pixel."""
    o = np.zeros((C, C), int)
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            o[max(dy, 0):C + min(dy, 0), max(dx, 0):C + min(dx, 0)] += m[max(-dy, 0):C + min(-dy, 0), max(-dx, 0):C + min(-dx, 0)]
    return o


def patches(m):
    m = m.copy(); out = []
    for y, x in zip(*np.where(m)):
        if not m[y, x]: continue
        m[y, x] = 0; q = [(y, x)]; p = []
        while q:
            a, b = q.pop(); p.append((a, b))
            for i in range(max(a - 1, 0), min(a + 2, C)):
                for j in range(max(b - 1, 0), min(b + 2, C)):
                    if m[i, j]: m[i, j] = 0; q.append((i, j))
        out.append(np.array(p))
    return sorted(out, key=len, reverse=True)


def mask(a, key):
    h, s, l = hsl(a); on = a[..., 3] > 127
    m = (h >= 240) & (h <= 300) & (s >= .07) & (s <= .4) & (l > .38) & on
    yy, xx = np.mgrid[0:C, 0:C]
    for x0, y0, x1, y1, *w in FIX.get(key, []):
        if not w: m[y0:y1 + 1, x0:x1 + 1] = 0; continue
        f = np.clip(((xx - x0) * (x1 - x0) + (yy - y0) * (y1 - y0)) / ((x1 - x0) ** 2 + (y1 - y0) ** 2), 0, 1)
        m[np.hypot(xx - x0 - f * (x1 - x0), yy - y0 - f * (y1 - y0)) <= w[0]] = 0
    for c in TRAIL.get(key[:2], []): m &= ~(a[..., :3] == c).all(-1)
    # slash trail: flat patches lying along the cool near-white of the trail (her own shine is warm)
    white = (a[..., :3].min(-1) >= 246) & on
    if white.sum() > 120:
        gw = grow(white, 1)
        for col in {tuple(c) for c in a[m][:, :3]}:
            for p in patches((a[..., :3] == col).all(-1) & m):
                if len(p) >= 6 and gw[tuple(p.T)].sum() >= max(6, .18 * len(p)): m[tuple(p.T)] = 0
    steel = (h >= 198) & (h <= 236) & (s > .15) & (l > .42) & on   # blade and eyes
    P = patches(m); hair = np.zeros_like(m)
    if not P: return hair.astype(np.uint8), m
    # the head is the big patch that sits highest
    head = min([p for p in P if len(p) > 250] or P[:1], key=lambda p: p[:, 0].min()); top = head[:, 0].min(); hair[tuple(head.T)] = 1
    def blade(p):
        ring = np.zeros_like(m); ring[tuple(p.T)] = 1; ring = grow(ring, 1) & ~ring
        return steel[ring].mean() > .15
    for x0, y0, x1, y1 in KEEP.get(key, []): hair[y0:y1 + 1, x0:x1 + 1] |= m[y0:y1 + 1, x0:x1 + 1]
    rest = [p for p in P if p is not head and (len(p) > 150 or not blade(p))]; again = True
    while again:
        again = False; g3, g8, g12 = grow(hair, 3), grow(hair, 8), grow(hair, 12); left = []
        for p in rest:
            t = tuple(p.T); low = p[:, 0].mean() - top
            if (g3 if len(p) < 8 else g8 if len(p) < 40 else g12)[t].any() and (low < (60 if len(p) < 40 else 56) or len(p) > 150) and (len(p) >= 4 or grow(hair, 1)[t].any()): hair[t] = 1; again = True
            else: left.append(p)
        rest = left
    shine = (l > .84) & (s < .75) & on & ~white & ~hair & ((h < 60) | (h > 300))   # warm highlights inside the hair, soft edges included
    for p in patches(shine):
        ring = np.zeros_like(m); ring[tuple(p.T)] = 1; ring = grow(ring, 1) & ~ring
        if len(p) < 60 and hair[ring].mean() > .55: hair[tuple(p.T)] = 1
    navy = (h >= 222) & (h <= 255) & (s > .25) & (l > .1) & (l < .45) & on & ~hair
    touch = grow(hair, 1); solid = near(navy & ~touch, 2)
    line = navy & touch & (l < .3) & (solid <= 4)
    out = np.zeros((C, C), np.uint8); out[line] = 128; out[hair] = 255
    return out, m


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('sets', nargs='*'); ap.add_argument('--preview'); o = ap.parse_args()
    for st in o.sets or SETS:
        d = ROOT if st == 'base' else os.path.join(ROOT, st); ims = [Image.open(os.path.join(d, n + '.png')).convert('RGBA') for n in ANIMS]
        cols = max(i.width // C for i in ims); sheet = np.zeros((C * len(ANIMS), C * cols), np.uint8); view = np.full(sheet.shape + (3,), (40, 60, 50), np.uint8)
        for r, (n, im) in enumerate(zip(ANIMS, ims)):
            for t in range(im.width // C):
                a = np.array(im.crop((t * C, 0, t * C + C, C))); m, cand = mask(a, (st, n, t)); box = np.s_[r * C:r * C + C, t * C:t * C + C]; sheet[box] = m
                g = (np.where(a[..., 3:] > 127, a[..., :3], (40, 60, 50)) * .55).astype(np.uint8)
                g[cand & (m == 0)] = (60, 255, 90); g[m == 255] = (255, 60, 60); g[m == 128] = (70, 130, 255); view[box] = g
        Image.fromarray(sheet).save(os.path.join(d, 'hair-mask.png'), optimize=True)
        if o.preview: Image.fromarray(view).save(os.path.join(o.preview, f'hair-{st}.png'))
        print(st, sheet.shape, os.path.getsize(os.path.join(d, 'hair-mask.png')), 'bytes')


if __name__ == '__main__': main()
