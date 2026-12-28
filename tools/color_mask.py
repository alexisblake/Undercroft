#!/usr/bin/env python3
"""Mark which pixels of the Knight's strips are hair and skin, so custom colors never touch her cloth, sword, eyes or effects.

  python3 tools/color_mask.py                 # every set
  python3 tools/color_mask.py dawnbreaker     # one set ("base" = art/heroes/knight/*.png)
  python3 tools/color_mask.py --preview DIR   # also write review sheets: red = hair, yellow = skin, blue = never recolored,
                                              # green = hair shade that is not hair

Writes <set>/color-mask.png: one row per animation (order: ANIMS, same as MASK_ROWS in src/art.js), one 128px cell per frame.
Values: 255 = hair, 64 = skin, 32 = cloth in an odd shade, 128 = never recolor (outlines, eyes), 0 = the outfit color may apply.
It also lists frames where PixelLab swapped a hair shade and a skin shade; those need fixing in the art itself.
Shades find the candidates; position rules drop the cloth and sword. Look at the preview after every new set, and add
what the rules get wrong to FIX.
"""
import argparse, os
import numpy as np
from PIL import Image

ANIMS = ['idle', 'breathe', 'spin', 'atk', 'guard', 'hurt', 'yell', 'win', 'dead', 'fire', 'thorn', 'eye', 'heal']
SETS = ['base', 'rusted-blade', 'knights-sword', 'oathkeeper', 'dawnbreaker', 'iron-broadsword', 'wardens-broadsword', 'truthteller', 'the-last-bastion',
        'rapier', 'duelists-rapier', 'seventh-cloud', 'sky-piercer']
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'art', 'heroes', 'knight')
C = 128
# (set, animation, frame): [(x0, y0, x1, y1), ...] boxes that are not hair, whatever their shade
# (a 5th number makes it a line of that half-width from (x0, y0) to (x1, y1): a blade crossing her hair)
FIX = {
    ('base', 'atk', 5): [(0, 62, 127, 127), (98, 44, 127, 127), (58, 50, 61, 58)],
    ('base', 'atk', 6): [(0, 63, 127, 127), (0, 40, 44, 62), (55, 49, 60, 57)], ('base', 'atk', 9): [(73, 50, 78, 56)],
    ('rusted-blade', 'atk', 4): [(0, 63, 127, 127), (0, 57, 56, 127), (0, 30, 14, 60), (103, 26, 127, 127)],
    ('dawnbreaker', 'atk', 4): [(0, 64, 127, 127), (0, 61, 56, 127), (0, 38, 12, 60), (101, 14, 127, 127)],
    ('dawnbreaker', 'atk', 5): [(0, 63, 127, 127), (101, 40, 127, 127)],
    ('base', 'fire', 13): [(10, 43, 35, 61, 4)], ('base', 'thorn', 1): [(8, 44, 33, 61, 4)],
    ('base', 'dead', 1): [(60, 80, 127, 127), (62, 61, 76, 72)], ('base', 'dead', 0): [(62, 45, 73, 54)], ('base', 'dead', 3): [(57, 76, 67, 127), (60, 98, 127, 127)],
    ('base', 'dead', 4): [(60, 104, 80, 127)], ('base', 'dead', 5): [(80, 114, 127, 127)],
}
FIX.update({('iron-broadsword', 'atk', 0): [(63, 9, 58, 58, 4.5)], ('iron-broadsword', 'thorn', 0): [(70, 4, 70, 50, 4.5)], ('iron-broadsword', 'thorn', 1): [(67, 4, 68, 48, 4.5)], ('iron-broadsword', 'heal', 1): [(73, 16, 69, 58, 4.5)]})
for t in range(7, 13): FIX['base', 'fire', t] = [(13, 35, 36, 59, 4)]
for t in range(4, 9): FIX['oathkeeper', 'fire', t] = [(9, 26, 29, 54, 3)]
# boxes where every hair shade is hair, even though a blade touches it
KEEP = {('base', 'thorn', 4): [(46, 8, 58, 22)], ('oathkeeper', 'fire', 3): [(36, 12, 50, 27)],
        ('oathkeeper', 'win', 5): [(78, 45, 86, 64)], ('iron-broadsword', 'atk', 1): [(38, 66, 52, 84)]}
for t in range(4, 9): KEEP['oathkeeper', 'fire', t] = [(18, 12, 52, 76)]
# boxes where every light warm shade is skin: the old defeat strip has its own, noisier peach range
SKIN = {
    ('base', 'dead', 0): [(57, 42, 78, 54), (46, 46, 52, 53), (42, 78, 50, 85), (59, 84, 69, 94), (81, 80, 92, 91)],
    ('base', 'dead', 1): [(77, 60, 99, 72), (74, 54, 80, 64), (54, 90, 62, 97), (84, 88, 93, 97)],
    ('base', 'dead', 2): [(75, 70, 94, 82), (67, 66, 73, 75), (52, 98, 64, 108), (83, 96, 92, 104)],
    ('base', 'dead', 3): [(70, 78, 90, 88), (62, 73, 68, 82), (39, 99, 49, 108), (54, 108, 66, 117), (72, 98, 82, 108)],
    ('base', 'dead', 4): [(62, 93, 84, 104), (55, 88, 61, 98), (46, 108, 58, 118), (36, 102, 44, 110)],
    ('base', 'dead', 5): [(68, 98, 76, 108), (50, 110, 60, 118), (70, 107, 96, 114)],
}
# the same for single patches of face or hair cut off by a raised sword, in otherwise clean strips
FACE = {('the-last-bastion', 'thorn', 0): [(77, 36, 84, 45)], ('truthteller', 'guard', 1): [(80, 37, 86, 47)],
        ('wardens-broadsword', 'guard', 1): [(80, 35, 86, 47)], ('wardens-broadsword', 'thorn', 0): [(72, 33, 84, 47)]}
LOCK = {('the-last-bastion', 'thorn', 0): [(72, 16, 75, 37)], ('the-last-bastion', 'thorn', 1): [(63, 16, 66, 42)],
        ('the-last-bastion', 'guard', 1): [(85, 28, 88, 38)], ('the-last-bastion', 'atk', 1): [(53, 32, 54, 38)],
        ('truthteller', 'heal', 1): [(55, 16, 58, 42)]}
# rapiers raised in front of her hair
FIX.update({('rapier', 'fire', 0): [(83, 20, 72, 66, 2.6)], ('rapier', 'fire', 1): [(72, 15, 73, 59, 2.6)],
            ('duelists-rapier', 'fire', 0): [(81, 30, 73, 66, 2.6)], ('duelists-rapier', 'fire', 1): [(71, 23, 71, 62, 2.6)],
            ('seventh-cloud', 'fire', 0): [(80, 30, 73, 64, 2.6)], ('seventh-cloud', 'fire', 1): [(80, 30, 73, 64, 2.6)],
            ('sky-piercer', 'fire', 0): [(75, 33, 68, 66, 2.6)], ('sky-piercer', 'fire', 1): [(66, 17, 66, 65, 2.6)],
            ('duelists-rapier', 'spin', 7): [(76, 52, 59, 73, 2)], ('seventh-cloud', 'spin', 7): [(67, 49, 55, 77, 2.6)],
            ('sky-piercer', 'spin', 7): [(66, 50, 55, 77, 2.6)], ('rapier', 'spin', 7): [(78, 58, 59, 75, 2)]})
for f in ('duelists-rapier', 'seventh-cloud', 'sky-piercer'):
    for t in (2, 3): FIX[f, 'atk', t] = [(89, 61, 50, 73, 2.6)]
FIX['the-last-bastion', 'atk', 2] = [(17, 13, 27, 33, 4)]
# boxes that are never skin: her white skirt cloth, drawn in a peach shade
NOSKIN = {('oathkeeper', 'dead', 3): [(66, 104, 72, 118)], ('oathkeeper', 'dead', 4): [(66, 110, 72, 118)]}
# (set, animation): flat shades of the slash trail and its shadow, never hair
TRAIL = {('base', 'atk'): [(215, 210, 224), (169, 161, 191), (130, 119, 150)], ('dawnbreaker', 'atk'): [(182, 173, 197)]}

IRON = {'iron-broadsword'}   # sets with a plain gray blade: its cool grays sit one notch from her hair shades

BLADE = {'wardens-broadsword', 'truthteller', 'the-last-bastion'}   # silver blades: hair shades inside the blade's own outline are the blade

THIN = {'rapier', 'duelists-rapier', 'seventh-cloud', 'sky-piercer'}   # thin blades: found as a straight line in the open air


def thin_sword(on, warm, side):
    """The blade from its tip back to the hand, plus a circle for the hand guard. Its length is the same in every pose."""
    o = np.zeros_like(on); yy, xx = np.mgrid[0:C, 0:C]; g = np.pad(on, 5); open_ = np.zeros_like(on)
    for dy, dx in ((0, 5), (5, 0), (4, 4), (4, -4)): open_ |= ~g[5 + dy:5 + dy + C, 5 + dx:5 + dx + C] & ~g[5 - dy:5 - dy + C, 5 - dx:5 - dx + C]
    P = np.argwhere(on & open_ & ~warm & side); best = 0, None
    if len(P) < 14: return o
    for i in range(0, len(P), 2):
        for j in range(i + 1, len(P), 2):
            d = P[j] - P[i]; n = np.hypot(*d)
            if n < 14: continue
            d = d / n; q = P - P[i]; k = abs(q @ np.array([-d[1], d[0]])) < 1.3
            if k.sum() > best[0]: best = k.sum(), k
    if best[0] < 16: return o
    Q = P[best[1]]; c = Q.mean(0); d = np.linalg.svd(Q - c, full_matrices=False)[2][0]; t = (Q - c) @ d; a, b = c + t.min() * d, c + t.max() * d
    if np.ptp(t) < 18: return o
    if np.hypot(*(a - (60, 55))) < np.hypot(*(b - (60, 55))): a, b = b, a        # a = the tip
    d = (b - a) / np.hypot(*(b - a)); q = np.dstack([yy, xx]) - a; A = q @ d; B = q @ np.array([-d[1], d[0]])
    return ((A > -3) & (A < 40) & (abs(B) < 2.6)) | (np.hypot(A - 41, B) < 9.5)


def inside_blade(h, s, l, on):
    """Pixels between the edges of the biggest silver patch: a straight strip as wide as the blade, plus any flare."""
    steel = on & (((h >= 192) & (h < 240) & (s < .35)) | (s < .06)) & (l > .42)
    o = np.zeros_like(on); P = patches(steel)
    if not P or not 50 < len(P[0]) < 700: return o
    c = P[0].mean(0); d = np.linalg.svd(P[0] - c, full_matrices=False)[2][0]; n = np.array([-d[1], d[0]])
    a, b = (P[0] - c) @ d, (P[0] - c) @ n
    if np.ptp(a) < 2.5 * np.percentile(abs(b), 90): return o
    yy, xx = np.mgrid[0:C, 0:C]; q = np.dstack([yy, xx]) - c; A, B = q @ d, q @ n; rows = []
    for k in range(int(a.min()) - 1, int(a.max()) + 2):
        w = abs(a - k) <= 3
        if w.sum() > 4:
            lo, hi = np.percentile(b[w], 4) - .3, np.percentile(b[w], 96) + .3; rows.append((k, lo, hi)); o |= (abs(A - k) <= .75) & (B >= lo) & (B <= hi)
    R = np.array(rows); wide = R[:, 2] - R[:, 1]; W = np.percentile(wide, 70); full = R[wide >= .85 * W]
    if len(full) > 4 and W < 16:
        g = np.polyfit(full[:, 0], (full[:, 1] + full[:, 2]) / 2, 1); strip = abs(B - np.polyval(g, A)) <= W / 2 + .2
        lo, hi = a.min(), a.max()
        for _ in range(3):           # the rest of the blade, past a break in the silver
            e = A[strip & steel & (A > lo - 7) & (A < hi + 7)]; lo, hi = min(lo, e.min()), max(hi, e.max())
        o |= strip & (A >= lo) & (A <= hi)
    return o & on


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
    never = np.zeros_like(m)
    for x0, y0, x1, y1, *w in FIX.get(key, []):
        if not w: m[y0:y1 + 1, x0:x1 + 1] = 0; never[y0:y1 + 1, x0:x1 + 1] = 1; continue
        f = np.clip(((xx - x0) * (x1 - x0) + (yy - y0) * (y1 - y0)) / ((x1 - x0) ** 2 + (y1 - y0) ** 2), 0, 1)
        m[np.hypot(xx - x0 - f * (x1 - x0), yy - y0 - f * (y1 - y0)) <= w[0]] = 0
    for c in TRAIL.get(key[:2], []): m &= ~(a[..., :3] == c).all(-1)
    if key[0] in IRON:               # hair shades shut in by iron gray are the blade
        k = near(on & (s < .1) & (l > .38) & (l < .8), 2); m &= ~(((k >= 8) & (s < .16)) | (k >= 13))
    if key[0] in BLADE: m &= ~inside_blade(h, s, l, on)
    foil = np.zeros_like(m)
    if key[0] in THIN:
        back = key[1] == 'spin' and key[2] > 3      # turned away: the sword is on the left
        if key[1] != 'thorn': foil = thin_sword(on, ((h < 200) & (s > .3)) | ((h > 100) & (h < 200) & (s > .08)), (xx < 52 if back else xx > 74) & ((yy < 96) | (key[1] == 'dead')))
        if key[1] not in ('dead', 'spin'): foil |= (xx > 64) & (yy > 62) & (yy < 86)
        foil |= (xx > 70) & (yy > 86) & (key[1] == 'thorn'); foil &= on; m &= ~foil
    # slash trail: flat patches lying along the cool near-white of the trail (her own shine is warm)
    white = (a[..., :3].min(-1) >= 246) & on
    if white.sum() > 120:
        gw = grow(white, 1)
        for col in {tuple(c) for c in a[m][:, :3]}:
            for p in patches((a[..., :3] == col).all(-1) & m):
                if len(p) >= 6 and gw[tuple(p.T)].sum() >= max(6, .18 * len(p)): m[tuple(p.T)] = 0
    steel = (h >= 198) & (h <= 236) & (s > .15) & (l > .42) & on   # blade and eyes
    P = patches(m); hair = np.zeros_like(m)
    if not P: return hair.astype(np.uint8), m, []
    # the head is the big patch that sits highest
    head = min([p for p in P if len(p) > 250] or P[:1], key=lambda p: p[:, 0].min()); top = head[:, 0].min(); hair[tuple(head.T)] = 1
    def blade(p):
        ring = np.zeros_like(m); ring[tuple(p.T)] = 1; ring = grow(ring, 1) & ~ring
        return steel[ring].mean() > .15
    for x0, y0, x1, y1 in KEEP.get(key, []): hair[y0:y1 + 1, x0:x1 + 1] |= m[y0:y1 + 1, x0:x1 + 1]
    if key[0] in THIN and key[1] not in ('spin', 'dead'): hair[50:85, :39] |= m[50:85, :39]      # ponytail tips
    for x0, y0, x1, y1 in LOCK.get(key, []):
        b = np.s_[y0:y1 + 1, x0:x1 + 1]; hair[b] |= (on & (l > .5) & ((h >= 240) | (h < 60)))[b]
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
    # skin: the main peach shades, then the blush and soft edges that touch them
    hh = np.where(h > 180, h - 360, h)
    core = (hh >= 13) & (hh <= 27.5) & (s > .55) & (l > .79) & on & ~hair
    skin = np.zeros_like(m); swaps = []
    for p in patches(core):
        ring = np.zeros_like(m); ring[tuple(p.T)] = 1; ring = grow(ring, 1) & ~ring
        if hair[ring].mean() > .6 and key[1] != 'spin': swaps.append(('skin shade in hair', p)); hair[tuple(p.T)] = 1
        elif len(p) >= 2: skin[tuple(p.T)] = 1
    soft = (hh >= -28) & (hh <= 27.5) & (s >= .13) & (l > .52) & ~((s > .95) & (l < .7)) & on & ~hair & ~white
    for x0, y0, x1, y1 in SKIN.get(key, []):
        b = np.s_[y0:y1 + 1, x0:x1 + 1]; skin[b] |= (on & ~hair & (hh >= -120) & (l > .6) & (hh <= np.where(l > .8, 33, 27)))[b]
    for x0, y0, x1, y1 in FACE.get(key, []):
        b = np.s_[y0:y1 + 1, x0:x1 + 1]; skin[b] |= (on & ~hair & (hh >= -28) & (hh <= 33) & (l > .55) & ~white)[b]
    for _ in range(3): skin |= grow(skin, 1) & soft
    skin |= (near(skin, 1) >= 5) & (hh >= -28) & (hh <= 33) & (l > .55) & on & ~hair & ~white
    keep = np.zeros_like(m)
    for p in patches(hair):          # a hair shade closed in by skin: the white of an eye, or a swap
        ring = np.zeros_like(m); ring[tuple(p.T)] = 1; ring = grow(ring, 1) & ~ring
        if len(p) < 60 and skin[ring].mean() > .45:
            swaps.append(('hair shade in skin', p))
            if len(p) < 10: hair[tuple(p.T)] = 0; keep[tuple(p.T)] = 1
            elif 14 < len(p) < 26: hair[tuple(p.T)] = 0; skin[tuple(p.T)] = 1
    if key in SKIN:      # noisy strip: no skin outside the boxes, no hair specks on the armor, pinkish hair rims count as hair
        box = np.zeros_like(m)
        for x0, y0, x1, y1 in SKIN[key]: box[y0:y1 + 1, x0:x1 + 1] = 1
        skin &= box
        for p in patches(hair):
            ring = np.zeros_like(m); ring[tuple(p.T)] = 1; ring = grow(ring, 2) & ~ring
            if len(p) < 40 and navy[ring].mean() > .25: hair[tuple(p.T)] = 0
        for _ in range(2): hair |= grow(hair, 1) & on & ~skin & ~never & (l > .6) & (s < .5) & ((h >= 236) | (h < 12)) & ~steel
    # eyes: small navy patches inside the face
    eyes = np.zeros_like(m); F = [p for p in patches(skin) if p[:, 0].mean() - top < 58]
    if F and len(F[0]) >= 30:
        near_face = np.zeros_like(m); near_face[tuple(F[0].T)] = 1; near_face = grow(near_face, 14)
        f = np.concatenate([p for p in F if near_face[tuple(p.T)].any()]); y0, x0 = f.min(0) - 3; y1, x1 = f.max(0) + (-2, 3)
        for p in patches(navy & ~line):
            if len(p) < 70 and p[:, 0].min() >= y0 and p[:, 0].max() <= y1 and p[:, 1].min() >= x0 and p[:, 1].max() <= x1: eyes[tuple(p.T)] = 1
    if eyes.any():       # whites of the eyes: small hair-shade patches right beside an iris, away from the big locks
        iris = eyes & grow(steel & (h > 205), 1); beside = grow(iris, 3)
        for p in patches(hair):
            if len(p) < 26 and beside[tuple(p.T)].mean() > .5 and np.ptp(p[:, 0]) < 9: hair[tuple(p.T)] = 0; keep[tuple(p.T)] = 1
    # leftovers in and around the face: blends between skin and hair, and stray specks, belong to the skin
    face = np.zeros_like(m); fy = (0, 0)
    if F and len(F[0]) >= 30:
        face[max(y0 - 5, 0):y1 + 4, max(x0 - 2, 0):x1 + 3] = 1
        iris_near = grow(eyes & grow(steel & (h > 205), 1), 3)
        pale = (l > .74) & (s < .5) & (iris_near | grow(white, 1))      # whites of the eyes, teeth
        gold = (hh >= 28) & (hh <= 45) & (s > .5) & (l < .72)
        mouth = (hh >= -20) & (hh <= 20) & (s > .3) & (l < .62)
        warm = (hh >= -75) & (hh <= 36) & (l > .42) & (l < .93) & ~gold & ~mouth & ~steel & ~white & ~pale & on
        for p in patches(face & (hh >= 5) & (hh <= 30) & (s > .35) & (l > .6) & (l < .9) & on & ~skin & ~gold):   # forehead showing between the bangs
            t = tuple(p.T)
            if len(p) < 10 and grow(skin, 3)[t].any() and p[:, 0].mean() < np.median(f[:, 0]) and p[:, 1].min() > x0 + 6: skin[t] = 1; hair[t] = 0
        for _ in range(2): skin |= face & grow(skin, 1) & warm & ~hair & ~eyes
        for p in patches(face & on & ~skin & ~eyes & (l > .5) & ~iris_near & ~pale):   # specks shut in by skin
            t = tuple(p.T); ring = np.zeros_like(m); ring[t] = 1; ring = grow(ring, 1) & ~ring
            if len(p) <= (9 if gold[t].all() else 3) and skin[ring].mean() > .5: skin[t] = 1; hair[t] = 0; keep[t] = 0
    if key[1] == 'spin':          # seen from behind: the neck
        for p in patches((hh >= 5) & (hh <= 26) & (s > .35) & (l > .7) & (l < .92) & on & ~skin):
            if len(p) > 3: skin[tuple(p.T)] = 1; hair[tuple(p.T)] = 0
    legs = grow(skin, 1) & ~face & (hh >= -40) & (hh <= 27) & (s > .2) & (l > .5) & on & ~hair & ~white & ~steel
    skin |= legs
    for x0_, y0_, x1_, y1_ in NOSKIN.get(key, []): skin[y0_:y1_ + 1, x0_:x1_ + 1] = 0
    # her skirt cloth: skin patches shut in by cream and gold instead of navy
    cream = on & ~hair & (((l > .8) & (s < .5)) | ((hh >= 28) & (hh <= 45) & (s > .4)))
    for p in patches(skin & ~face):
        t = tuple(p.T); ring = np.zeros_like(m); ring[t] = 1; ring = grow(ring, 1) & ~ring
        if key not in SKIN and key[1] != 'spin' and len(p) < 40 and cream[ring].mean() > .6: skin[t] = 0
    if key[1] in ('fire', 'eye', 'heal'):      # pale edges of a flame or glow, away from the body
        glow = on & (((hh >= 8) & (hh <= 60) & (s > .85) & (l > .45) & (l < .8)) | white | (l > .93))
        for p in patches(skin & ~face):
            t = tuple(p.T); ring = np.zeros_like(m); ring[t] = 1; ring = grow(ring, 1) & ~ring
            if glow[ring].mean() > .3 and (navy | hair)[ring].mean() < .25: skin[t] = 0
    if face.any():
        teeth = face & grow(white, 1) & (l > .85) & (s < .5) & ~iris_near; skin &= ~teeth
        for p in patches(keep & ~iris_near & ~grow(white, 1)): keep[tuple(p.T)] = 0; skin[tuple(p.T)] = 1    # not beside an eye: a stray streak
    lone = on & ~skin & ~white & (l > .7) & (near(skin, 1) > 6); skin |= lone; hair &= ~lone; keep &= ~lone
    # outlines are never cloth: the dark rim of the figure, navy beside hair, and loose navy specks (sword edge, hair tips)
    ink = (h >= 215) & (h <= 262) & (l < .45) & on & ~hair & ~skin & ~eyes
    rim = ink & grow(~on, 1) & (l < .27)
    cloth = ink & ~rim & (l > .15)
    body = cloth & (near(cloth, 1) >= 4)
    for p in patches(body):
        if len(p) < 7: body[tuple(p.T)] = 0
    body = grow(body, 1) & cloth
    for p in patches(body):          # small loose bits at a hair tip or in the air
        ring = np.zeros_like(m); ring[tuple(p.T)] = 1; ring = grow(ring, 2) & ~ring
        if len(p) < 40 and (hair[ring].mean() > .3 or (~on)[ring].mean() > .45): body[tuple(p.T)] = 0
    line |= rim | (ink & touch & ~(body & (near(cloth, 2) >= 11))) | (ink & ~grow(body, 1))
    more = np.zeros_like(m)          # the older strips have cloth shades outside the usual navy: closed in by cloth, they are cloth
    if key[0] == 'base':
        blue = (h >= 212) & (h <= 285) & (s > .12) & (l > .15) & (l < (.68 if key[1] == 'dead' else .5)) & on & ~hair & ~skin & ~eyes & ~line
        full = body | more
        for _ in range(4): more |= blue & ~full & (near(full, 1) >= 3); full = body | more
    if key[0] in IRON | BLADE:       # loose navy dots along the blade's edge are its outline
        loose = ink & ~line & (s > .25); blade = on & (s < (.16 if key[0] in IRON else .35)) & ((s < .16) | (h < 240)) & (l > .38) & (l < .85) & ~hair & ~skin
        line |= loose & (near(loose, 1) <= 2) & (near(blade, 2) >= 5)
    for q in (skin, hair, keep): q &= ~foil
    line |= foil & (l > .5)
    out = np.zeros((C, C), np.uint8); out[more] = 32; out[line] = 128; out[skin] = 64; out[eyes | keep] = 128; out[hair] = 255
    return out, m, swaps


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('sets', nargs='*'); ap.add_argument('--preview'); o = ap.parse_args()
    for st in o.sets or SETS:
        d = ROOT if st == 'base' else os.path.join(ROOT, st); ims = [Image.open(os.path.join(d, n + '.png')).convert('RGBA') for n in ANIMS]
        cols = max(i.width // C for i in ims); sheet = np.zeros((C * len(ANIMS), C * cols), np.uint8); view = np.full(sheet.shape + (3,), (40, 60, 50), np.uint8)
        for r, (n, im) in enumerate(zip(ANIMS, ims)):
            for t in range(im.width // C):
                a = np.array(im.crop((t * C, 0, t * C + C, C))); m, cand, sw = mask(a, (st, n, t)); box = np.s_[r * C:r * C + C, t * C:t * C + C]; sheet[box] = m
                for w, p in sw:
                    if len(p) > 9: print('  shade swap?', st, n, t, w, len(p), 'px at', p.min(0)[::-1].tolist())
                g = (np.where(a[..., 3:] > 127, a[..., :3], (40, 60, 50)) * .55).astype(np.uint8)
                g[cand & (m == 0)] = (60, 255, 90); g[m == 255] = (255, 60, 60); g[m == 128] = (70, 130, 255); g[m == 64] = (255, 220, 60); view[box] = g
        Image.fromarray(sheet).save(os.path.join(d, 'color-mask.png'), optimize=True)
        if o.preview: Image.fromarray(view).save(os.path.join(o.preview, f'mask-{st}.png'))
        print(st, sheet.shape, os.path.getsize(os.path.join(d, 'color-mask.png')), 'bytes')


if __name__ == '__main__': main()
