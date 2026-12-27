"""Build the Knight paper doll: clean layers from PixelLab edits of one base, then animate them together.

Usage: python3 tools/paperdoll.py

Reads  art/heroes/knight-paperdoll/source/{base,ponytail,bob,armor}.png  (256 canvas, all edits of base.png)
Writes art/heroes/knight-paperdoll/layers/<layer>.png  (one 128 frame each)
       art/heroes/knight-paperdoll/idle/<layer>.png    (8-frame strips)
Also reads art/weapons/oath-line/*.png (256 canvas, point up-right) as swords held in her back hand.
Draw order, back to front: ponytail-back, sword, body, armor, head, then ponytail-front or bob.
Every layer follows the same per-frame offsets, so any combination lines up.
"""
import math, os
import numpy as np
from PIL import Image
from slice_sheet import ROOT, downscale

DIR = os.path.join(ROOT, 'art', 'heroes', 'knight-paperdoll')
N = 128
NECK, HIP, KNEE = 60, 94, 107       # first row of the chest, thighs and shins at 128; HIP and KNEE sit on rows without gold trim
CUT = 14                            # colour change that counts as "this pixel was edited"

def load(n): return downscale(Image.open(f'{DIR}/source/{n}.png').convert('RGBA'), N)
def solid(a): return a[..., 3] > 0
def skin(a):
    r, g, b = (a[..., k].astype(int) for k in range(3))
    return (r > 170) & (g > 105) & (b > 92) & (r - b > 38) & (g - b > 5)      # b > 92 keeps gold trim out
def warm(a):
    """Skin blended with an outline: never part of silver or red hair."""
    r, g, b = (a[..., k].astype(int) for k in range(3))
    return (g - b > 5) & (r - b > 16)
def dark(a): return a[..., :3].astype(int).sum(-1) < 170
def grow(m):
    p = np.pad(m, 1); return (p[1:-1, 1:-1] | p[:-2, 1:-1] | p[2:, 1:-1] | p[1:-1, :-2] | p[1:-1, 2:])
def pick(a, m):
    o = np.zeros_like(a); o[m] = a[m]; o[m, 3] = 255; return o
def biggest(m, least=8):
    """Drop loose specks: keep connected pieces of at least `least` pixels."""
    seen = np.zeros_like(m); keep = np.zeros_like(m)
    for y, x in zip(*np.where(m)):
        if seen[y, x]: continue
        st = [(y, x)]; seen[y, x] = True; c = []
        while st:
            p = st.pop(); c.append(p)
            for i in (-1, 0, 1):
                for j in (-1, 0, 1):
                    q = (p[0] + i, p[1] + j)
                    if 0 <= q[0] < N and 0 <= q[1] < N and m[q] and not seen[q]: seen[q] = True; st.append(q)
        if len(c) >= least:
            for p in c: keep[p] = True
    return keep

def hair(v, base):
    changed = solid(v) & (~solid(base) | (np.abs(v.astype(int) - base)[..., :3].max(-1) > CUT))
    m = biggest(changed & ~skin(v) & ~warm(v))
    m |= grow(m & ~dark(v)) & dark(v) & solid(v)       # give it back the outline it shares with the head
    return m

def build_layers():
    base, pony, bob, arm = (load(n) for n in ('base', 'ponytail', 'bob', 'armor'))
    rows = np.arange(N)[:, None] * np.ones((1, N), int); cols = rows.T
    L = {}
    top = (rows < NECK) & ~((rows >= 57) & (cols < 62))   # the shoulder line belongs to the body
    L['head'] = pick(base, solid(base) & top)
    body = pick(base, solid(base) & ~top)
    for k in (1, 2, 3):                                # neck continues up under the chin
        s = body[NECK]; n = solid(body)[NECK] & (cols[0] >= 66) & (cols[0] <= 73); body[NECK - k][n] = s[n]
    L['body'] = body
    # armor: everything below the chin that is not skin, plus outline wherever the bare body would peek out
    a = solid(arm) & ~skin(arm) & (rows >= NECK - 3)
    a &= ~(solid(base) & (rows < NECK) & (np.abs(arm.astype(int) - base)[..., :3].max(-1) <= CUT))
    a = biggest(a); armor = pick(arm, a)
    peek = solid(body) & (rows >= NECK) & ~a & ~solid(arm)
    armor[peek] = (*arm[a & dark(arm)][:, :3].mean(0).astype(int), 255); L['armor'] = armor
    for y, x in zip(*np.where(~solid(armor))):         # close one-pixel pinholes
        if 0 < y < N - 1 and 0 < x < N - 1 and all(armor[q][3] for q in ((y-1, x), (y+1, x), (y, x-1), (y, x+1))): armor[y, x] = armor[y - 1, x]
    for lay in (body, armor):                          # tuck two rows under the chin: the chest dips before the head
        for k in (1, 2):
            n = solid(lay)[NECK] & ~solid(lay)[NECK - k] & solid(L['head'])[NECK - k]; lay[NECK - k][n] = lay[NECK][n]
    p = hair(pony, base)
    navy = dark(pony) | ((pony[..., 2].astype(int) - pony[..., 0] > 12) & (pony[..., :3].max(-1) < 110))
    bow = navy & (cols <= 75) & ((rows >= 15) & (rows < 34) & (cols >= 50) | (rows >= 21) & (rows < 34) & (cols >= 45) | (cols >= 61) & (rows < 34))
    tail = p & ~bow & ((cols < 52) | (rows < 15) & (cols < 61)) & ~(solid(base) & top)   # hair over the skull stays in front
    L['ponytail-back'] = pick(pony, tail); L['ponytail-front'] = pick(pony, p & ~tail)
    L['bob'] = pick(bob, hair(bob, base))
    return L

# ---- idle: weight sinks through hips and chest, the head follows a frame later, the ponytail trails ----
HIPS  = [0, 0, 0, 1, 1, 1, 0, 0]
CHEST = [0, 0, 1, 2, 2, 1, 1, 0]
HEAD  = [0, 0, 0, 1, 2, 2, 1, 1]

def bands(a, parts):
    """Move horizontal bands by their own offset. parts = [(first row, last row + 1, dy)], drawn bottom up."""
    o = np.zeros_like(a)
    for y0, y1, dy in sorted(parts, reverse=True):
        for y in range(y1 + 2, y0 - 1, -1):            # two spare rows close any gap when a band lifts
            s = min(y, y1 - 1)
            if 0 <= y + dy < N:
                if y >= y1 and (o[y + dy, :, 3].any() or y1 >= N): continue
                o[y + dy] = a[s]
    return o

def sway(a, t):
    o = np.zeros_like(a); ys = np.where(solid(a).any(1))[0]; top, end = 26, ys.max()
    for y in range(N):
        k = max(0, (y - top) / (end - top)); dx = round(2.6 * k ** 1.4 * math.sin(2 * math.pi * t / 8 - 1.5 * k - .6))
        dy = HEAD[t]
        if y + dy < N: o[y + dy] = np.roll(a[y], dx, 0)
    return o

SWORDS = ['rusted-blade', 'knights-sword', 'dawnbreaker', 'oathkeeper']
SWORD_SCALE, HAND = .24, (43, 83)     # HAND = centre of the back fist (x, y)
GRIP = .17                            # how far along the sword, from the pommel, the fist holds it

def sword(name):
    """Turn the sword to point down-left (a flip, so no blurry rotation), shrink it, put its grip in the fist."""
    im = Image.open(f'{ROOT}/art/weapons/oath-line/{name}.png').convert('RGBA').transpose(Image.Transpose.TRANSPOSE)
    k = round(256 * SWORD_SCALE); a = np.array(im).astype(np.float32); al = a[..., 3:4] / 255
    ch = [np.array(Image.fromarray(c).resize((k, k), Image.BOX)) for c in np.dstack([a[..., :3] * al, al]).transpose(2, 0, 1)]
    rgb = np.dstack(ch[:3]) / np.maximum(ch[3], 1e-6)[..., None]
    s = np.dstack([rgb, np.where(ch[3] >= .4, 255, 0)]).clip(0, 255).astype(np.uint8)   # .4 keeps thin guard rays
    ys, xs = np.where(solid(s)); gx = xs.max() - GRIP * np.ptp(xs); gy = ys.min() + GRIP * np.ptp(ys)
    o = np.zeros((N, N, 4), np.uint8); dx, dy = round(HAND[0] - gx), round(HAND[1] - gy)
    for y, x in zip(ys, xs):
        if 0 <= y + dy < N and 0 <= x + dx < N: o[y + dy, x + dx] = s[y, x]
        else: print(f'  {name}: a pixel falls outside the frame')
    return o

def pose(name, a, t):
    if name in SWORDS: return np.roll(a, CHEST[t], 0)
    if name in ('body', 'armor'): return bands(a, [(0, HIP, CHEST[t]), (HIP, KNEE, HIPS[t]), (KNEE, N, 0)])
    if name == 'ponytail-back': return sway(a, t)
    return np.roll(a, HEAD[t], 0)

def main():
    L = {**build_layers(), **{n: sword(n) for n in SWORDS}}
    for d in ('layers', 'idle'): os.makedirs(f'{DIR}/{d}', exist_ok=True)
    for n, a in L.items():
        Image.fromarray(a).save(f'{DIR}/layers/{n}.png')
        Image.fromarray(np.hstack([pose(n, a, t) for t in range(8)])).save(f'{DIR}/idle/{n}.png')
        print(f'{n}: {int(solid(a).sum())} px')

if __name__ == '__main__': main()
