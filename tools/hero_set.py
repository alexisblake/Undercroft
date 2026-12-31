#!/usr/bin/env python3
"""Build a weapon set for the Rogue or the Mage from its raw PixelLab strips, with the color mask for the style screen.

  python3 tools/hero_set.py                          # every set
  python3 tools/hero_set.py chipped-shivs            # one set
  python3 tools/hero_set.py --preview DIR            # also write review sheets: the strips, and the mask
                                                     # (red = hair, yellow = skin, green = cloth, dim = never recolored)

Raw strips (256px frames, frame 0 = the still): art/heroes/<hero>/source/<set>/<animation>.png
Result (128px frames): art/heroes/<hero>/<set>/<animation>.png and color-mask.png (same values as tools/color_mask.py).
Frame counts must match SET_FRAMES in src/art.js. A new weapon: add its frame choices to SETS.
"""
import argparse, os
import numpy as np
from PIL import Image
from color_mask import ANIMS, hsl
from slice_sheet import ROOT, downscale

SPELL = [*range(1, 15), 16]
# Frames can be borrowed from another strip: ('atk', 13). The Rogue rests with both daggers drawn in (READY); most raw strips were made
# from her older still with the arm stretched out, which looked like a frozen stab, so they start and end on READY instead.
READY, HALF = ('idle', 0), ('atk', 13)
SETS = {
    'chipped-shivs': ('rogue', dict(idle=range(8), breathe=[2, 3, 4, 5, 6, 5, 4, 3], spin=range(8), atk=[READY, 5, 8, 9, 10, 11, 12, 13, 14, 14, 15, HALF, READY],
        guard=[2, 3, 4, 5, 6, 3, 2], hurt=[*range(2, 8), READY], yell=[READY, HALF, *range(2, 8), READY], win=[READY, *range(2, 12), READY], dead=[('hurt', 3), 2, 3, 4, 5, 8],
        fire=[*range(1, 14), HALF, READY], thorn=[*range(1, 15), READY], eye=[HALF, *range(2, 15), READY], heal=[READY, *range(2, 15), READY])),
    'charred-stick': ('mage', dict(idle=range(8), breathe=[2, 3, 4, 5, 6, 5, 4, 3], spin=range(8), atk=[1, 2, 3, 8, 9, 9, 10, 11, 12, 13, 14, 15, 16],
        guard=[1, 2, 3, 4, 5, 6, 8], hurt=[3, 4, 5, 6, 6, 7, 8], yell=range(9), win=[*range(1, 11), 1, 12], dead=[1, 2, 3, 4, 5, 8], fire=SPELL, thorn=SPELL, eye=SPELL, heal=SPELL)),
}
EFFECT = {'fire', 'thorn', 'eye', 'heal'}      # loose pieces belong to the picture here


def patches(m, link=8):
    """Connected patches of a mask, biggest first, as (ys, xs)."""
    m = m.copy(); out = []; H, W = m.shape
    around = [(a, b) for a in (-1, 0, 1) for b in (-1, 0, 1) if (a or b) and (link == 8 or not (a and b))]
    for y, x in zip(*np.where(m)):
        if not m[y, x]: continue
        m[y, x] = 0; q = [(y, x)]; p = []
        while q:
            a, b = q.pop(); p.append((a, b))
            for i, j in around:
                if 0 <= a + i < H and 0 <= b + j < W and m[a + i, b + j]: m[a + i, b + j] = 0; q.append((a + i, b + j))
        out.append(tuple(np.array(p).T))
    return sorted(out, key=lambda p: -len(p[0]))


def grow(m, n=1):
    for _ in range(n):
        q = np.pad(m, 1); m = q[1:-1, 1:-1] | q[:-2, 1:-1] | q[2:, 1:-1] | q[1:-1, :-2] | q[1:-1, 2:]
    return m


def shift_of(a, b, box, r=6):
    """How far the part of a inside box has moved in b."""
    x0, y0, x1, y1 = box; ref = a[y0:y1, x0:x1].astype(int); best = None
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            d = np.abs(b[y0 + dy:y1 + dy, x0 + dx:x1 + dx].astype(int) - ref).mean()
            if best is None or d < best[0]: best = (d, dx, dy)
    return best[1:]


def brown(f, calm):
    """Brambles come out red: put them in the same browns as the Knight's. calm = the same pose without brambles."""
    c = f[..., :3].astype(int); r, g, b = c[..., 0], c[..., 1], c[..., 2]
    new = (f[..., 3] > 127) & ((np.abs(f.astype(int) - calm.astype(int)).sum(2) > 40))
    red = new & (r > g * 1.35) & (r > b + 6) & (r < 215) & (r > 24)
    for p in patches(red):
        if len(p[0]) < 3: red[p] = 0
    l = (c.max(2) + c.min(2)) / 510.; t = np.clip(l / .42, 0, 1)[..., None]
    lo, mid, hi = np.array((30, 18, 14)), np.array((104, 64, 38)), np.array((206, 154, 100))
    out = np.where(t < .5, lo + (mid - lo) * t * 2, mid + (hi - mid) * (t - .5) * 2)
    f = f.copy(); f[red, :3] = out[red]; return f


def fix(name, an, F):
    """Repairs made in code on the raw frames."""
    F = [f.copy() for f in F]
    if an not in EFFECT:
        for f in F:
            for p in patches(f[..., 3] > 127)[1:]:
                if len(p[0]) < 60: f[p] = 0
    if an == 'thorn':
        F = [brown(f, F[14]) if 1 < i < 13 else f for i, f in enumerate(F)]
    if name == 'chipped-shivs' and an == 'fire':          # sparks left behind on her hood
        for i in (8, 9, 10, 11, 12):
            f = F[i]; dx, dy = shift_of(F[13], f, (40, 40, 100, 110), 14); calm = np.roll(F[13], (dy, dx), (0, 1))
            h, s, l = hsl(f); hot = (f[..., 3] > 0) & (h < 48) & (s > .9) & (l > .4) & (l < .75); hot[:, 140:] = 0; hot[105:] = 0
            if i == 8: hot[:, 128:] = 0
            hot = grow(hot, 1); f[hot] = calm[hot]
    if name == 'charred-stick' and an == 'idle':          # the tip only glimmers: a flame there belongs to her spells
        still = F[0]
        for i in range(1, 8):
            f = F[i]; dx, dy = shift_of(still, f, (176, 98, 194, 124), 5)
            f[40:112, 194 + dx:] = np.roll(still, (dy, dx), (0, 1))[40:112, 194 + dx:]
            h, s, l = hsl(f); ember = (h < 40) & (s > .8) & (l > .3) & (f[..., 3] > 0); ember[:, :194] = 0; ember[112:] = 0
            f[ember, :3] = np.minimum(255, f[ember, :3] * (1 + .12 * min(i, 8 - i)) + (0, 9 * min(i, 8 - i), 0)).astype(np.uint8)
    return F


def hull(ys, xs, shape):
    """Filled convex hull of some pixels."""
    P = sorted(set(zip(xs.tolist(), ys.tolist())))
    def half(P):
        o = []
        for p in P:
            while len(o) > 1 and (o[-1][0] - o[-2][0]) * (p[1] - o[-2][1]) - (o[-1][1] - o[-2][1]) * (p[0] - o[-2][0]) <= 0: o.pop()
            o.append(p)
        return o[:-1]
    H = half(P) + half(P[::-1]); yy, xx = np.mgrid[:shape[0], :shape[1]]; m = np.ones(shape, bool)
    for (x0, y0), (x1, y1) in zip(H, H[1:] + H[:1]): m &= (x1 - x0) * (yy - y0) - (y1 - y0) * (xx - x0) >= 0
    return m


def shades(p):
    h, s, l = hsl(p); on = p[..., 3] > 127
    skin = on & (h >= 10) & (s > .4) & (((h < 31) & (l > .78)) | ((h < 27) & (l > .6))) & ~((s > .97) & (l < .78))      # gold trim is yellower
    return h, s, l, on, skin


def face_of(skin, l):
    """The face: the highest big patch of skin."""
    P = [p for p in patches(skin) if len(p[0]) >= 40]
    return min(P, key=lambda p: p[0].min()) if P else None


def mask_mage(p, behind=False):
    h, s, l, on, skin = shades(p); m = np.zeros(on.shape, np.uint8); m[on] = 128
    hair = on & ((h >= 322) | (h < 4)) & (s > .4) & (l > .24)
    cloth = on & (h >= 240) & (h <= 266) & (s > .2) & (l > .185) & (l < .42)
    for q in patches(cloth):
        if len(q[0]) < 5: cloth[q] = 0
    F = None if behind else face_of(skin, l)
    if F is not None:                                      # eyes and mouth
        y0, y1, x0, x1 = F[0].min(), F[0].max(), F[1].min(), F[1].max(); box = np.zeros_like(on); box[y0:y1 + 1, x0:x1 + 1] = 1
        for q in patches(cloth & box):
            if len(q[0]) < 45: cloth[q] = 0
        for q in patches(hair):
            if len(q[0]) < 26 and box[q].all() and skin[grow_ring(q, on.shape)].mean() > .3: hair[q] = 0
    m[cloth] = 32; m[skin] = 64; m[hair] = 255; return m


def grow_ring(q, shape):
    r = np.zeros(shape, bool); r[q] = 1; return grow(r) & ~r


def mask_rogue(p, behind=False):
    """Hair and hood share their navy: hair is what lies inside the gold trim of the hood."""
    h, s, l, on, skin = shades(p); m = np.zeros(on.shape, np.uint8); m[on] = 128
    navy = on & (h >= 215) & (h <= 262) & (l > .09) & (l < .62) & (s > .04)
    cloth = navy & (s > .15) & (l < .34); F = None if behind else face_of(skin, l)
    if F is not None:
        n = on.shape[0]; gold = on & (h >= 28) & (h <= 46) & (s > .42) & (l > .36) & (l < .76); y1 = F[0].max(); x0, x1 = F[1].min(), F[1].max()
        near = np.zeros_like(on); near[:y1 + 2, max(0, x0 - 14 * n // 128):x1 + 12 * n // 128] = 1
        T = patches(gold & near); T = [q for q in T if len(q[0]) > 5]
        if T:
            ys = np.concatenate([q[0] for q in T] + [F[0]]); xs = np.concatenate([q[1] for q in T] + [F[1]])
            inside = hull(ys, xs, on.shape); side = np.zeros_like(on); side[F[0].min():y1 + 1, (x0 + x1) // 2:max(xs.max(), x1 + 7 * n // 128) + 1] = 1
            inside = (inside | side) & ~gold; k = (n / 128) ** 2; hair = navy & inside       # side: the lock right of her face, where the trim is in shadow
            # eyes, brows and mouth: small patches in the lower part of the face
            box = np.zeros_like(on); box[F[0].min() + int(.34 * (y1 - F[0].min())):y1 + 1, x0:x1 + 1] = 1
            white = box & on & (l > .8) & ~skin; eye = box & grow(white) & ~skin
            lit = skin | white; reach = range(1, 5 * n // 128 + 1); pad = max(reach)          # between skin or eye white on both sides: an iris
            L = np.pad(lit, ((0, 0), (pad, pad))); w = L.shape[1]
            eye |= hair & box & np.any([L[:, pad - r:w - pad - r] for r in reach], 0) & np.any([L[:, pad + r:w - pad + r] for r in reach], 0)
            for q in patches(hair, 4):
                if len(q[0]) < 45 * k and box[q].mean() > .7 and (grow(white, 2)[q].any() or skin[grow_ring(q, on.shape)].mean() > .45): eye[q] = 1
            cloth &= ~inside; hair &= ~eye; m[hair] = 255
    for q in patches(cloth):
        if len(q[0]) < 6: cloth[q] = 0
    m[cloth & (m != 255)] = 32; m[skin] = 64; return m


MASKS = {'rogue': mask_rogue, 'mage': mask_mage}


def build(name, preview=None):
    hero, use = SETS[name]; src = f'{ROOT}/art/heroes/{hero}/source/{name}'; dest = f'{ROOT}/art/heroes/{hero}/{name}'; os.makedirs(dest, exist_ok=True)
    raw = {}
    for an in ANIMS:
        a = np.array(Image.open(f'{src}/{an}.png').convert('RGBA')); raw[an] = fix(name, an, [a[:, x:x + 256] for x in range(0, a.shape[1], 256)])
    rows = [[downscale(Image.fromarray(raw[i[0]][i[1]] if isinstance(i, tuple) else raw[an][i]), 128) for i in use[an]] for an in ANIMS]
    cols = max(map(len, rows)); big = np.zeros((128 * len(rows), 128 * cols, 4), np.uint8); mask = np.zeros(big.shape[:2], np.uint8)
    for r, row in enumerate(rows): big[r * 128:r * 128 + 128, :128 * len(row)] = np.concatenate(row, 1)
    # one palette for the whole set; the few colors it would swallow keep their own
    on = big[..., 3] > 0; flat = Image.fromarray(big[on][:, :3][None]).quantize(128, method=Image.MEDIANCUT, dither=Image.Dither.NONE).convert('RGB')
    q = np.array(flat)[0]; o = big[on][:, :3]; far = np.abs(q.astype(int) - o).max(1) > 22; q[far] = o[far]; big[on, :3] = q
    for r, (an, row) in enumerate(zip(ANIMS, rows)):
        strip = big[r * 128:r * 128 + 128, :128 * len(row)]; Image.fromarray(strip).save(f'{dest}/{an}.png', optimize=True)
        for i in range(len(row)): mask[r * 128:r * 128 + 128, i * 128:i * 128 + 128] = MASKS[hero](strip[:, i * 128:i * 128 + 128], an == 'spin' and i in (4, 5, 6, 7))
    for an in ('thorn', 'eye'):                            # she stands still here: brambles and star are not skin
        r = ANIMS.index(an) * 128; calm = grow(mask[r:r + 128, 13 * 128:14 * 128] == 64, 2)
        for i in range(2, 13): m = mask[r:r + 128, i * 128:i * 128 + 128]; m[(m == 64) & ~calm] = 128
    Image.fromarray(mask).save(f'{dest}/color-mask.png', optimize=True)
    if preview:
        for kind in ('art', 'mask'):
            v = np.where(on[..., None], big[..., :3], (70, 95, 105)).astype(float)
            if kind == 'mask':
                v *= .5
                for val, c in ((255, (255, 60, 60)), (64, (255, 220, 60)), (32, (60, 220, 90))): v[mask == val] = v[mask == val] * .5 + np.array(c) * .6
            Image.fromarray(v.clip(0, 255).astype(np.uint8)).save(f'{preview}/{name}-{kind}.png')
    print(name, {a: len(r) for a, r in zip(ANIMS, rows)}, sum(os.path.getsize(f'{dest}/{f}') for f in os.listdir(dest)) // 1024, 'KB')


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('sets', nargs='*'); ap.add_argument('--preview'); o = ap.parse_args()
    for n in o.sets or SETS: build(n, o.preview)
