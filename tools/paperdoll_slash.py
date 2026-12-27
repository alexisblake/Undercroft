"""Build the paper doll's sword slash. Usage: python3 tools/paperdoll_slash.py  (run tools/paperdoll.py first)

Writes art/heroes/knight-paperdoll/slash/<layer>.png: 10 frames, 192x128 each (32 px spare on both sides for the blade).
The back arm is cut off the body and armor, then posed from the shoulder: upper arm, forearm + fist, sword.
Draw order: ponytail-back, body, armor, trail, sword, arm-bare or arm-armor, head, then ponytail-front or bob.
"""
import math, os
import numpy as np
from PIL import Image
from paperdoll import DIR, N, HIP, KNEE, SWORDS, SWORD_SCALE, bands, biggest, solid, build_layers
from slice_sheet import ROOT

W, PAD = 192, 32
SHOULDER, ELBOW, FIST = (55.5, 62), (47.5, 70), (42.5, 84)
UP0, FORE0, SWORD0 = 135, 110, 139.1          # resting angles; 0 = right, 90 = down
UPPER, FORE = math.dist(SHOULDER, ELBOW), math.dist(ELBOW, FIST)
#        upper  fore  sword lean chest hips tail  trail (from, to, thickness)
FRAMES = [(135,  112,  142,   0,   0,   0,   0,  None),
          (152,  140,  178,  -1,   1,   0,   1,  None),
          (190,  222,  212,  -3,   1,   1,   3,  None),
          (208,  250,  226,  -4,   2,   1,   4,  None),
          (290,  312,  326,   2,   1,   1,  -1,  (-150, -52, 9)),
          (372,  378,  384,   7,   3,   2,  -5,  (-100, 26, 15)),
          (404,  396,  393,   8,   4,   3,  -7,  (-25, 58, 8)),
          (414,  400,  398,   7,   3,   2,  -5,  (30, 64, 3)),
          (462,  402,  396,   4,   2,   1,  -2,  None),
          (492,  462,  505,   1,   1,   0,   0,  None)]

def u(deg): r = math.radians(deg); return np.array([math.cos(r), math.sin(r)])

def scale2x(a):
    p = np.pad(a, ((1, 1), (1, 1), (0, 0)), 'edge'); e = lambda x, y: (x == y).all(-1)[..., None]
    A, B, C, D = p[:-2, 1:-1], p[1:-1, 2:], p[1:-1, :-2], p[2:, 1:-1]; P = a
    o = np.zeros((a.shape[0] * 2, a.shape[1] * 2, 4), a.dtype)
    o[::2, ::2] = np.where(e(C, A) & ~e(C, D) & ~e(A, B), A, P); o[::2, 1::2] = np.where(e(A, B) & ~e(A, C) & ~e(B, D), B, P)
    o[1::2, ::2] = np.where(e(D, C) & ~e(D, B) & ~e(C, A), C, P); o[1::2, 1::2] = np.where(e(B, D) & ~e(B, A) & ~e(D, C), D, P)
    return o

def turn(a, pivot, to, deg):
    """Rotate pixel art about pivot and place that pivot at `to`, choosing whole source pixels (no blur)."""
    big = scale2x(scale2x(scale2x(a))); o = np.zeros((N, W, 4), np.uint8)
    yy, xx = np.mgrid[0:N, 0:W]; dx, dy = xx + .5 - to[0] - PAD, yy + .5 - to[1]
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    sx = ((c * dx + s * dy + pivot[0]) * 8).astype(int); sy = ((-s * dx + c * dy + pivot[1]) * 8).astype(int)
    ok = (sx >= 0) & (sx < N * 8) & (sy >= 0) & (sy < N * 8); o[ok] = big[sy[ok], sx[ok]]
    return o

def turn_sword(name, to, deg):
    im = Image.open(f'{ROOT}/art/weapons/oath-line/{name}.png').convert('RGBA').transpose(Image.Transpose.TRANSPOSE)
    a = np.array(im).astype(np.float32); k = 4; g = (199, 67)       # grip point in the flipped 256 drawing
    H, V = N * k, W * k; yy, xx = np.mgrid[0:H, 0:V]
    dx, dy = ((xx + .5) / k - to[0] - PAD) / SWORD_SCALE, ((yy + .5) / k - to[1]) / SWORD_SCALE
    r = math.radians(deg - SWORD0); c, s = math.cos(r), math.sin(r)
    sx, sy = np.floor(c * dx + s * dy + g[0]).astype(int), np.floor(-s * dx + c * dy + g[1]).astype(int)
    ok = (sx >= 0) & (sx < 256) & (sy >= 0) & (sy < 256); b = np.zeros((H, V, 4), np.float32); b[ok] = a[sy[ok], sx[ok]]
    al = b[..., 3:] / 255; f = lambda x: x.reshape(N, k, W, k, -1).mean((1, 3))
    A = f(al); rgb = f(b[..., :3] * al) / np.maximum(A, 1e-6)
    return np.dstack([rgb, np.where(A >= .4, 255, 0)]).clip(0, 255).astype(np.uint8)

def over(*ls):
    o = ls[0].copy()
    for l in ls[1:]: m = solid(l); o[m] = l[m]
    return o

def limb(p, q, r, cols):
    """A shaded, outlined capsule for the upper arm. cols = outline, shade, main, light."""
    yy, xx = np.mgrid[0:N, 0:W]; P = np.dstack([xx + .5 - PAD, yy + .5]); p, q = np.array(p), np.array(q); d = q - p
    t = np.clip(((P - p) @ d) / (d @ d), 0, 1); v = P - (p + t[..., None] * d); D = np.hypot(v[..., 0], v[..., 1])
    lit = v @ np.array([-.5, -.85]); o = np.zeros((N, W, 4), np.uint8)
    for m, c in ((D <= r + 1, cols[0]), (D <= r, cols[2]), ((D <= r) & (lit < -r * .4), cols[1]), ((D <= r) & (lit > r * .45), cols[3])): o[m] = (*c, 255)
    return o

def arm_mask():
    y, x = np.mgrid[0:N, 0:N]; cy, cx = y - 52, x - 24
    return (cy >= 0) & (((cy < 16) & (cx < 38)) | ((cy >= 16) & (cy < 26) & (cx < 33)) | ((cy >= 26) & (cy < 38) & (cx < 25)))

def cut(a, m): o = np.zeros_like(a); m = biggest(m & solid(a), 12); o[m] = a[m]; return o

def torso(a, m):
    """The layer without its back arm, with a dark edge where the arm came off."""
    o = cut(a, ~m); s = solid(o); edge = s & np.roll(m & solid(a), 1, 1); edge[:62] = False; o[edge] = (12, 6, 38, 255); return o

def lean(a, dx):
    """Tilt from the feet: rows slide further the higher they are."""
    o = np.zeros((N, W, 4), np.uint8)
    for y in range(N): s = PAD + round(dx * min(1, max(0, (118 - y) / 56))); o[y, s:s + N] = a[y]
    return o

def trail(c, f):
    o = np.zeros((N, W, 4), np.uint8)
    if not f: return o
    a0, a1, th = f; yy, xx = np.mgrid[0:N, 0:W]; dx, dy = xx + .5 - PAD - c[0], (yy + .5 - c[1]) * 1.12
    R = np.hypot(dx, dy); k = ((np.degrees(np.arctan2(dy, dx)) - a0) / (a1 - a0)); t = th * np.clip(k, 0, 1) ** .8; ok = (k >= 0) & (k <= 1)
    for part, col in ((1, (160, 150, 190)), (.66, (214, 208, 230)), (.34, (250, 250, 255))): o[ok & (R <= 66) & (R > 66 - t * part)] = (*col, 255)
    return o

def main():
    L = build_layers(); m = arm_mask(); out = {}
    yy, xx = np.mgrid[0:N, 0:N]; along = (xx + .5 - ELBOW[0]) * u(120)[0] + (yy + .5 - ELBOW[1]) * u(120)[1]
    paul = m & (yy - 52 <= 16) & (along < 0)
    fore = {k: cut(L[k], m & (along > -2) & ~(paul if k == 'armor' else np.zeros_like(m))) for k in ('body', 'armor')}
    pauldron = cut(L['armor'], paul)
    cols = {'body': ((60, 24, 40), (229, 150, 124), (252, 212, 186), (255, 226, 204)), 'armor': ((8, 4, 32), (26, 28, 62), (46, 50, 88), (66, 72, 112))}
    add = lambda n, a: out.setdefault(n, []).append(a)
    for up, fo, sw, ln, ch, hp, tl, tr in FRAMES:
        head = ch; move = lambda a: lean(bands(a, [(0, HIP, ch), (HIP, KNEE, hp), (KNEE, N, 0)]), ln)
        for k in ('body', 'armor'): add(k, move(torso(L[k], m)))
        for k in ('head', 'ponytail-front', 'bob'): add(k, np.pad(np.roll(L[k], (head, 0), (0, 1)), ((0, 0), (PAD, PAD), (0, 0))))
        for k in ('head', 'ponytail-front', 'bob'): out[k][-1] = np.roll(out[k][-1], ln, 1)
        t = np.zeros((N, W, 4), np.uint8); rows = np.where(solid(L['ponytail-back']).any(1))[0]
        for y in rows:
            if y + head < N: t[y + head] = np.roll(np.pad(L['ponytail-back'][y], ((PAD, PAD), (0, 0))), ln + round(tl * max(0, (y - 26) / (rows.max() - 26)) ** 1.3), 0)
        add('ponytail-back', t)
        S = np.array(SHOULDER) + (ln * .98, ch); E = S + UPPER * u(up); F = E + FORE * u(fo)
        add('trail', trail(S, tr))
        for n in SWORDS: add(n, turn_sword(n, F, sw))
        for k in ('body', 'armor'):
            a = over(limb(S, E, 3.1 if k == 'body' else 3.6, cols[k]), turn(fore[k], ELBOW, E, fo - FORE0))
            if k == 'armor':
                d = (up - UP0) if up - UP0 <= 180 else up - UP0 - 360
                a = over(a, turn(pauldron, SHOULDER, S, max(-35, min(60, d * .5))))
            add('arm-bare' if k == 'body' else 'arm-armor', a)
    os.makedirs(f'{DIR}/slash', exist_ok=True)
    for n, fr in out.items(): Image.fromarray(np.hstack(fr)).save(f'{DIR}/slash/{n}.png')
    print(len(FRAMES), 'frames;', ', '.join(out))

if __name__ == '__main__': main()
