#!/usr/bin/env python3
"""Lexi's icons, inked and colored in code from the pencil sketches (art/icons/source/sketches.png).

python3 tools/icons.py            -> art/icons/NAME.png (72, sized for the gold ring on a card), NAME-36.png (doors, lists),
                                     NAME-30.png (duo cards), NAME-18.png (health bars, enemy moves, top row)

Every icon is drawn on a 72x72 grid as curves, so it can be drawn again at any size with the same bold outline.
Shared rules: navy outline 2px (heavier at the lower right), light from the top left, two or three flat colors per part, one glow.
"""
import math
import os
import re
import sys

import numpy as np
from PIL import Image, ImageDraw

DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'art', 'icons')
K, N = 8, 72                       # drawn 8 times larger, then reduced
NAVY = (16, 14, 44)
S = 1.0                            # current drawing scale, around the middle of the grid
GOLD, GOLD_L, GOLD_D = (240, 184, 84), (255, 232, 156), (170, 104, 56)


# ---------- drawing ----------
def t(v):
    return 36 + (v - 36) * S


def path(d, f=None):
    """SVG-like path (M L C Q, absolute) -> points"""
    tok, P, i, c = re.findall(r'[MLCQZ]|-?[\d.]+', d), [], 0, None

    def pt():
        nonlocal i
        i += 2
        return float(tok[i - 2]), float(tok[i - 1])
    while i < len(tok):
        if tok[i].isalpha():
            c = tok[i]; i += 1
        if c == 'Z':
            continue
        if c in 'ML':
            P.append(pt()); c = 'L'
            continue
        a, q = P[-1], [pt() for _ in range(3 if c == 'C' else 2)]
        for k in range(1, 25):
            s = k / 24; u = 1 - s
            w = (u ** 3, 3 * u * u * s, 3 * u * s * s, s ** 3) if c == 'C' else (u * u, 2 * u * s, s * s)
            P.append(tuple(sum(m * p[j] for m, p in zip(w, [a] + q)) for j in (0, 1)))
    return [f(*p) for p in P] if f else P


def sk(k, cx, cy, ox=36, oy=36):
    """sketch coordinates (256 square) -> the 72 grid"""
    return lambda x, y: ((x - cx) * k + ox, (y - cy) * k + oy)


def fill(P):
    if isinstance(P, Image.Image):
        return P
    m = Image.new('L', (N * K, N * K))
    ImageDraw.Draw(m).polygon([(t(x) * K, t(y) * K) for x, y in P], fill=255)
    return m


def stroke(P, *w):
    """brush line; w = thickness at the start, middle and end"""
    m = Image.new('L', (N * K, N * K)); d = ImageDraw.Draw(m); Q = []
    P = [(t(x), t(y)) for x, y in P]
    w = [v if v <= 3 else max(3, v * S) for v in w]
    for a, b in zip(P, P[1:]):
        n = max(2, int(math.hypot(b[0] - a[0], b[1] - a[1]) * K))
        Q += [(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n) for i in range(n)]
    for i, (x, y) in enumerate(Q):
        s = i / len(Q)
        r = (w[0] + (w[1] - w[0]) * s * 2 if s < .5 else w[1] + (w[2] - w[1]) * (s * 2 - 1)) / 2
        d.ellipse(((x - r) * K, (y - r) * K, (x + r) * K, (y + r) * K), fill=255)
    return m


def down(m):
    return np.asarray(m.resize((N, N), Image.BOX)) > 127


def erode(m, r):
    a = np.asarray(m) > 127; R = int(r * K); o = a.copy()
    for y in range(-R, R + 1):
        h = int(math.sqrt(R * R - y * y))
        for x in {-h, h}:
            o &= np.roll(np.roll(a, y, 0), x, 1)
    return Image.fromarray((o * 255).astype('uint8'))


def circle(x, y, r):
    return [(x + r * math.cos(a / 60 * 2 * math.pi), y + r * math.sin(a / 60 * 2 * math.pi)) for a in range(60)]


def star(cx, cy, R, v, pinch):
    """R = length of every point, clockwise from the top; v = how deep the valleys go"""
    n, P = len(R), []

    def at(r, a):
        return cx + r * math.sin(a), cy - r * math.cos(a)
    for i in range(n):
        a = 2 * math.pi * i / n
        p, q, r = at(R[i], a), at(v, a + math.pi / n), at(R[(i + 1) % n], a + 2 * math.pi / n)
        for A, B in ((p, q), (q, r)):
            m = [c + ((A[j] + B[j]) / 2 - c) * pinch for j, c in ((0, cx), (1, cy))]
            P += [tuple((1 - s) ** 2 * A[j] + 2 * s * (1 - s) * m[j] + s * s * B[j] for j in (0, 1)) for s in [k / 12 for k in range(12)]]
    return P


# ---------- pixels ----------
def blank():
    return np.zeros((N, N, 4), 'uint8')


def sh(m, dx, dy):
    o = np.zeros_like(m); h, w = m.shape
    o[max(0, dy):h + min(0, dy), max(0, dx):w + min(0, dx)] = m[max(0, -dy):h + min(0, -dy), max(0, -dx):w + min(0, -dx)]
    return o


def grow(m, n=1):
    for _ in range(n):
        m = m | sh(m, 1, 0) | sh(m, -1, 0) | sh(m, 0, 1) | sh(m, 0, -1)
    return m


def lit(m, n=1):
    return m & ~sh(m, n, n)


def dim(m, n=2):
    return m & ~sh(m, -n, -n)


def put(a, m, c):
    a[m] = (*c, 255)


def part(a, P, base, light=None, dark=None, thin=2, heavy=1, shade=2):
    """one solid piece: navy outline, flat color, lit edge, shaded edge. Returns its colored area."""
    m = fill(P); e = np.asarray(erode(m, thin)) > 127
    if heavy:
        e = e & np.roll(np.roll(e, -heavy * K, 0), -heavy * K, 1)
    whole = down(m); inn = down(Image.fromarray((e * 255).astype('uint8'))) & whole
    put(a, whole, NAVY); put(a, inn, base)
    if dark:
        put(a, dim(inn, shade), dark)
    if light:
        put(a, lit(inn), light)
    return inn


def line(a, P, w, c=NAVY, within=None):
    m = down(stroke(P, *w))
    put(a, m if within is None else m & within, c)


def solid(a):
    return a[..., 3] > 0


def tips(a, c, rows=None):
    """carries color into points that would otherwise be solid outline, leaving 1px of navy"""
    m = solid(a) & ~grow(~solid(a)) & (a[..., :3] == NAVY).all(-1)
    if rows is not None:
        m &= np.mgrid[0:N, 0:N][0] < rows
    put(a, m, c)


# ---------- the icons ----------
def flame():
    a = blank(); g = lambda x, y: ((x - 292) * .099 + 36, (y - 48) * .0985 + 3.5)
    I = part(a, path("M 262 34 C 350 52 388 112 420 180 C 452 245 462 300 430 384 C 482 362 506 312 494 232 C 528 296 546 400 546 500 C 546 612 440 690 296 690 C 140 690 38 612 38 522 C 38 462 108 452 104 402 C 101 366 74 344 74 292 C 76 236 124 200 194 200 C 148 232 138 288 170 346 C 184 268 316 254 326 136 C 330 92 304 60 262 34 Z", g),
             (226, 82, 40), None, (178, 40, 52), shade=3)
    mid = down(fill(path("M 330 120 C 350 200 420 280 420 400 C 500 440 510 520 480 580 C 440 650 370 668 300 668 C 210 668 120 630 104 560 C 88 490 150 440 178 420 C 240 330 340 260 330 120 Z", g))) & I
    core = down(fill(path("M 322 250 C 330 330 390 370 412 450 C 440 540 390 640 300 642 C 210 640 160 570 178 490 C 196 420 300 380 322 250 Z", g))) & I
    put(a, mid, (244, 136, 48)); put(a, core, (252, 194, 82)); put(a, lit(I) & ~mid, (246, 128, 72))
    put(a, down(fill(circle(37.5, 51, 8.5))) & I, (255, 226, 140)); put(a, down(fill(circle(37.1, 50.6, 6.4))) & I, (255, 248, 224))
    for d in ("M 168 336 C 176 372 196 392 226 402", "M 434 374 C 418 402 396 414 372 418"):
        line(a, path(d, g), (2.4, 1.8, .8), (140, 28, 48), I)
    tips(a, (196, 50, 48), t(27))
    return a


def eye():
    a = blank(); f = sk(.315, 128, 128); x, y = f(131, 126)
    I = part(a, path("M 130 26 C 100 54 82 90 82 128 C 82 164 98 196 128 226 C 156 196 170 162 170 128 C 170 90 158 56 130 26 Z", f),
             (246, 236, 218), None, (206, 184, 206), thin=1.6, heavy=0, shade=1)
    lash = down(stroke(path("M 131 28 C 104 58 90 92 89 128 C 90 164 104 194 129 222", f), 1.5, 7.5, 1.5))
    put(a, I & ~lash & (sh(lash, 1, 0) | sh(lash, 2, 0) | sh(lash, 3, 0)), (190, 164, 200))
    put(a, I & ~lash & sh(lash, 1, 0), (148, 116, 176))
    # the lash line: violet, so it shows on dark panels, with a lit outer edge and thin clean lashes
    put(a, lash, (62, 38, 104)); put(a, lash & ~sh(lash, 1, 0), (150, 112, 204))
    whole = solid(a)
    for d in ("M 101 54 L 84 38", "M 90 78 L 70 66", "M 88 176 L 70 188", "M 102 200 L 90 216"):
        m = down(stroke(path(d, f), 1.7, 1.5, .9)); put(a, grow(m) & ~whole, NAVY); put(a, m & ~whole, (150, 112, 204))
    ir = down(fill(circle(x, y, 8.6))); yy = (np.mgrid[0:N, 0:N][0] + .5 - t(y)) / S
    put(a, down(fill(circle(x, y, 10.4))), NAVY)
    for lo, c in ((-20, (104, 28, 104)), (-3.5, (156, 40, 132)), (1.5, (208, 66, 152)), (5, (250, 134, 184))):
        put(a, ir & (yy > lo), c)
    put(a, down(fill(circle(x - .5, y, 4.4))), NAVY)
    put(a, down(fill(circle(x - 3.2, y - 3.8, 2.6))), (255, 255, 255)); put(a, down(fill(circle(x + 3.4, y + 3.6, 1.2))), (255, 206, 226))
    whole = solid(a)
    for d in ("M 48 122 L 24 124", "M 52 60 L 32 44", "M 50 189 L 30 202", "M 190 116 L 216 112", "M 184 64 L 206 46", "M 184 172 L 206 194"):
        m = down(stroke(path(d, f), 2.6, 3, 2.2)); put(a, grow(m) & ~whole & ~solid(a), NAVY); put(a, m, GOLD); put(a, lit(m), GOLD_L)
    return a


HEART = "M 36 49 C 32 44.5 22.5 39 22.5 31.5 C 22.5 27 25.6 24.4 29 24.4 C 32.6 24.4 35 26.6 36 29.4 C 37 26.6 39.4 24.4 43 24.4 C 46.4 24.4 49.5 27 49.5 31.5 C 49.5 39 40 44.5 36 49 Z"


def ruby(a, P, shine, thin=2):
    part(a, P, (222, 54, 82), (255, 134, 142), (150, 28, 68), thin=thin)
    put(a, down(fill(circle(*shine))), (255, 226, 220))


def sela():
    a = blank()
    part(a, circle(36, 36, 25.5), GOLD, GOLD_L, GOLD_D, thin=1.6, heavy=0)
    I = part(a, circle(36, 36, 20.5), (116, 206, 204), (214, 250, 240), (66, 140, 168), thin=1.6, heavy=0, shade=3)
    put(a, I & down(stroke(path("M 21 32 C 22 27 25 23.5 29 21.5"), 1.4, 2, 1.4)), (236, 255, 248))
    ruby(a, path(HEART, lambda x, y: ((x - 36) * .92 + 36, (y - 36.5) * .92 + 37)), (29.5, 30.5, 1.7), 1.7)
    for y, R in ((10, [9.5, 6.5, 9, 6.5]), (62, [9, 6.5, 9.5, 6.5])):
        part(a, star(36, y, R, 4.2, .94), (255, 240, 188), None, (240, 184, 84), thin=1.3, heavy=0, shade=1)
    return a


def heart():
    a = blank(); ruby(a, path(HEART, lambda x, y: ((x - 36) * 2.3 + 36, (y - 36.7) * 2.3 + 36)), (22, 24, 4), 2.4)
    return a


def rose():
    a = blank(); g = sk(.325, 127, 129); vein = (62, 92, 70); fold = (128, 24, 66)
    for d, v in (("M 84 158 C 56 160 42 178 32 196 C 60 200 92 198 116 180 Z", "M 44 190 C 60 184 74 178 90 172"),
                 ("M 116 180 C 128 204 152 220 180 228 C 186 206 182 186 166 172 Z", "M 170 216 C 164 202 154 192 144 184")):
        I = part(a, path(d, g), (112, 160, 92), (174, 206, 124), (70, 112, 84)); line(a, path(v, g), (.8, 1.5, 1.5), vein, I)
    I = part(a, path("M 104 66 C 116 46 138 30 162 30 C 184 32 196 46 200 68 C 200 92 176 106 150 106 C 124 104 106 88 104 66 Z", g), (206, 58, 100), (244, 124, 148), (150, 32, 78))
    line(a, path("M 112 66 C 128 50 158 42 190 60", g), (1, 2, 1.6), fold, I)
    line(a, path("M 128 72 C 138 60 162 58 166 70 C 168 82 150 86 146 76", g), (1.8, 2, 1.2), fold, I)
    I = part(a, path("M 130 98 C 172 94 188 78 198 66 C 210 66 222 78 220 90 C 216 106 204 108 202 126 C 200 156 182 186 118 184 Z", g), (222, 80, 122), (255, 160, 178), (160, 38, 86), shade=3)
    line(a, path("M 208 80 C 196 90 186 96 178 108", g), (1.4, 1.8, .8), fold, I)
    I = part(a, path("M 80 38 C 96 32 108 44 112 60 C 120 80 134 90 150 94 C 150 128 126 142 128 184 C 92 186 58 156 58 122 C 58 98 78 88 76 60 C 75 50 74 42 80 38 Z", g), (246, 126, 156), (255, 200, 206), (198, 60, 108), shade=3)
    line(a, path("M 82 50 C 92 56 96 74 112 86", g), (1.4, 1.8, .8), (178, 46, 94), I)
    line(a, path("M 64 112 C 78 108 82 122 82 140", g), (1.8, 1.6, .8), (198, 60, 108), I)
    return a


def anvil():
    a = blank()
    I = part(a, path("M 21 13 L 63 13 C 64.4 13 65 13.8 64.8 15.4 C 63.5 25 57 30.5 50 33.5 C 47 35 46.5 40 49 43 C 51 45.4 55 46 58 47 C 59.6 47.6 60 48.6 60 50 L 60 57 C 60 58.4 59.4 59 58 59 L 47.5 59 C 46.5 53.6 42 51.4 38.5 51.4 C 35 51.4 30.5 53.6 29.5 59 L 19 59 C 17.6 59 17 58.4 17 57 L 17 50 C 17 48.6 17.4 47.6 19 47 C 22 46 26 45.4 28 43 C 30.5 40 30 35 27 33.5 C 25 32.6 23 32.4 21 32 C 12 31 5 25.5 4 18.6 C 3.8 17 4.5 16 6 16 L 21 16 Z"),
             (118, 138, 184), (202, 216, 240), (72, 84, 136), shade=3)
    yy, xx = np.mgrid[0:N, 0:N]; top = I & (yy < t(21)) & (xx > t(21))
    put(a, top, (184, 200, 230)); put(a, lit(top), (246, 250, 255)); put(a, dim(top, 1) & (xx > t(60)), (118, 138, 184))
    # the forge glows on everything that faces down
    low = I & (yy > t(44)); warm = low & (sh(~I, 0, -1) | sh(~I, 0, -2)); put(a, warm, (238, 124, 60)); put(a, low & sh(~I, 0, -1), (255, 190, 96))
    line(a, path("M 21 14 L 21 32.5"), (2, 2, 2), NAVY, I); line(a, path("M 22 22 L 55 22"), (2, 2, 2), (52, 60, 112), I)
    return a


def burst(a, x, y, R, v, thin):
    k = lambda q, w: down(fill(star(x, y, [r * q for r in R], w, .97)))
    part(a, star(x, y, R, v, .97), (240, 132, 46), thin=thin, heavy=0)
    tips(a, (214, 78, 42)); I = solid(a) & ~grow(~solid(a))
    put(a, k(.84, v * .84) & I, (240, 140, 48)); put(a, k(.66, v * .7) & I, (255, 204, 92)); put(a, k(.44, v * .54) & I, (255, 248, 226))


def attack():
    a = blank(); burst(a, 36, 35, [32, 27, 31, 27, 34, 27, 31, 27], 13.5, 2); return a


def multi():
    a = blank()
    for x, y in ((22, 23.5), (50, 48.5)):
        b = blank(); burst(b, x, y, [22, 19, 21, 19, 23, 19, 21, 19], 9.4, 1.5); a[solid(b)] = b[solid(b)]
    return a


def shield():
    a = blank(); P = path("M 9 8 C 9 6.6 9.6 6 11 6 L 61 6 C 62.4 6 63 6.6 63 8 L 63 36 C 62 51 50 61.5 36 68 C 22 61.5 10 51 9 36 Z")
    e = lambda r: down(erode(fill(P), r)); put(a, down(fill(P)), NAVY)
    o1, o2, o3 = e(2), e(4.6), e(5.7); rim = o1 & ~o2
    put(a, rim, (226, 166, 74)); put(a, lit(o1, 2) & rim, (255, 226, 140)); put(a, dim(o1, 2) & rim, (156, 92, 52))
    yy, xx = np.mgrid[0:N, 0:N]; cx, cy = 36, int(round(t(34)))
    d = (xx + yy - 72) / S + 72
    for left in (1, 0):
        for up in (1, 0):
            q = o3 & ((xx < cx - 1) if left else (xx > cx)) & ((yy < cy - 1) if up else (yy > cy))
            b, l, s = ((48, 72, 148), (92, 128, 204), (34, 46, 106)) if left == up else ((222, 228, 240), (255, 255, 255), (160, 168, 204))
            put(a, q, b); put(a, dim(q, 2), s); put(a, lit(q), l)
            if left and up:
                put(a, q & ((d > 42) & (d < 46) | (d > 48) & (d < 50)), l)
    return a


def heal():
    def plus(q):
        return [(36 + (x - 36) * math.cos(k) - (y - 36) * math.sin(k), 36 + (x - 36) * math.sin(k) + (y - 36) * math.cos(k))
                for k in [i * math.pi / 2 for i in range(4)] for x, y in path(q)]
    a = blank()
    I = part(a, plus("M 26 26 L 26 10 C 26 7.4 27.4 6 30 6 L 42 6 C 44.6 6 46 7.4 46 10 L 46 26"), (218, 58, 84), (255, 148, 152), (146, 28, 66))
    put(a, down(fill(plus("M 33.2 33.2 L 33.2 15 L 38.8 15 L 38.8 33.2"))) & I, (255, 142, 146))
    put(a, down(fill(plus("M 34.4 34.4 L 34.4 19 L 37.6 19 L 37.6 34.4"))) & I, (255, 222, 212))
    return a


def feather():
    a = blank(); g = sk(.325, 128, 126); f = lambda *p: g(*p)
    q = stroke(path("M 92 172 C 78 190 68 206 60 226", g), 4.6, 4.6, 3.8)
    part(a, q, GOLD, GOLD_L, None, thin=1.2, heavy=0)
    I = part(a, path("M 204 20 C 214 56 208 88 194 112 L 176 112 L 184 126 C 176 142 166 152 154 160 L 138 156 L 140 170 C 124 180 104 184 82 182 C 68 172 68 158 72 142 L 88 136 L 78 124 C 84 108 94 94 106 82 L 122 84 L 116 72 C 140 48 170 30 204 20 Z", g),
             (250, 240, 216), None, None)
    right = down(fill(path("M 206 10 C 156 86 120 132 78 186 L 250 190 L 250 10 Z", g))) & I
    put(a, right, (112, 188, 230)); put(a, dim(I, 3) & right, (62, 116, 188)); put(a, lit(I) & ~right, (255, 255, 246)); put(a, dim(I, 1) & ~right, (214, 196, 196))
    line(a, path("M 186 44 C 156 86 120 132 82 180", g), (.8, 1.8, 2.4), (44, 58, 120), I)
    return a


def target():
    a = blank(); x = 35.6
    part(a, circle(36, 36, 31), (208, 54, 74), (248, 128, 128), (140, 28, 64), shade=3)
    part(a, circle(x, x, 21.5), (248, 234, 206), (255, 252, 238), (212, 182, 172), heavy=0, shade=3)
    part(a, circle(x, x, 10.4), (252, 190, 80), (255, 232, 156), (222, 130, 56), heavy=0)
    put(a, down(fill(circle(x - .6, x - .6, 4.4))), (255, 248, 224))
    return a


def skull():
    a = blank(); g = sk(.318, 128, 129)
    R = path("M 128 30 C 186 30 216 66 216 112 C 216 128 210 134 204 144 L 214 154 C 218 176 208 194 192 198 C 180 200 176 202 175 210 L 173 222 C 172 227 169 228 166 228 L 128 228")
    I = part(a, [g(*p) for p in R] + [g(256 - x, y) for x, y in R[::-1]], (246, 234, 208)); yy, xx = np.mgrid[0:N, 0:N]
    D = lambda x, y, r: down(fill(circle(x, y, r)))
    half = xx > t(36); up = yy < t(42)
    put(a, I & ~D(32.5, 28.5, 23.5) & up & half, (190, 166, 196)); put(a, I & ~D(31.5, 28.5, 26.5) & up & half, (140, 112, 164))
    low = I & ~up; put(a, dim(low, 3), (190, 166, 196)); put(a, dim(low, 1) & half, (140, 112, 164))
    E = path("M 142 146 C 142 130 156 124 170 126 C 186 126 194 138 192 154 C 190 172 180 180 166 180 C 150 178 142 164 142 146 Z")
    holes = down(fill([g(*p) for p in E])) | down(fill([g(256 - x, y) for x, y in E]))
    nose = down(fill(path("M 128 164 C 134 168 140 184 138 190 C 134 192 131 190 128 187 C 125 190 122 192 118 190 C 116 184 122 168 128 164 Z", g)))
    put(a, I & (sh(holes | nose, 0, 1) | sh(holes | nose, 0, 2)), (190, 166, 196)); put(a, holes | nose, NAVY)
    put(a, holes & (yy > t(47)), (58, 34, 96)); put(a, holes & (yy > t(49)), (104, 60, 148))
    put(a, lit(I) & ~half & up, (255, 252, 238)); put(a, D(22, 20, 4.4) & I, (255, 255, 250))
    for x in (104.5, 128, 151.5):
        line(a, [g(x, 232), g(x, 204)], (3, 2, .9), NAVY, I); px, py = (t(v) for v in g(x, 228)); a[int(py) - 1:, int(px - .6):int(px - .6) + 2] = 0
    return a


def curse():
    a = blank()

    def wisp(cx, cy, r0, r1, tail, w):
        P = [(cx + (r0 + (r1 - r0) * i / 40) * math.cos(math.radians(60 + 330 * i / 40)), cy + (r0 + (r1 - r0) * i / 40) * math.sin(math.radians(60 + 330 * i / 40))) for i in range(41)]
        P += path(f"M {P[-1][0]} {P[-1][1]} {tail}")[1:]
        m = Image.new('L', (N * K, N * K)); d = ImageDraw.Draw(m); n = len(P)
        for i in range(n - 1):
            (x0, y0), (x1, y1) = P[i], P[i + 1]
            for q in range(8):
                s = (i + q / 8) / (n - 1); x, y = t(x0 + (x1 - x0) * q / 8), t(y0 + (y1 - y0) * q / 8)
                r = (w[0] + (w[1] - w[0]) * s * 2 if s < .5 else w[1] + (w[2] - w[1]) * (s * 2 - 1) ** 1.6) / 2 * S
                d.ellipse(((x - r) * K, (y - r) * K, (x + r) * K, (y + r) * K), fill=255)
        part(a, m, (156, 98, 226), (224, 188, 255), (98, 52, 164), thin=1.5 if S > .9 else 1.2, heavy=0, shade=1)
    wisp(17, 19, 1.5, 9.2, "C 25 33 13 37 16 45 C 17 49 20 51 22 53", (4.5, 9.6, 2.8))
    wisp(50, 15, 1.5, 9.2, "C 59 28 47 31 54 38 C 59 43 58 48 56 53", (4.5, 9.6, 2.8))
    wisp(36, 40, 1.6, 10, "C 45 55 31 56 31 62 C 31 65 34 67 38 69", (5, 10.6, 3.2))
    return a


def card():
    a = blank(); g = sk(.318, 126, 127)

    def rr(x0, y0, x1, y1, r):
        return path(f"M {x0 + r} {y0} L {x1 - r} {y0} Q {x1} {y0} {x1} {y0 + r} L {x1} {y1 - r} Q {x1} {y1} {x1 - r} {y1} L {x0 + r} {y1} Q {x0} {y1} {x0} {y1 - r} L {x0} {y0 + r} Q {x0} {y0} {x0 + r} {y0} Z", g)
    part(a, rr(88, 28, 222, 196, 14), (226, 206, 196), (246, 234, 214), (170, 142, 170))
    part(a, rr(106, 46, 204, 126, 5), (164, 44, 74), (220, 92, 108), (108, 24, 58), thin=1.5, heavy=0)
    part(a, rr(30, 60, 164, 228, 14), (250, 240, 216), (255, 255, 246), (206, 180, 178))
    I = part(a, rr(48, 78, 146, 150, 5), (52, 80, 156), (110, 148, 216), (34, 46, 106), thin=1.5, heavy=0)
    put(a, I & down(fill(star(*g(97, 114), [8, 4, 8, 4], 2.4, .95))), (255, 232, 156))
    for p, q, y in ((56, 138, 174), (66, 128, 196)):
        line(a, [g(p, y), g(q, y)], (2, 2, 2), (150, 116, 130))
    return a


def weak(sparks=True):
    a = blank(); g = sk(.158, 233, 243)
    h = g if sparks else sk(.158, 275, 197)                # tiny size: the pieces sit closer, so both can be larger
    steel = ((196, 206, 228), (250, 252, 255), (112, 124, 172))
    I = part(a, path("M 122 294 L 208 196 L 218 240 L 252 222 L 256 262 L 304 258 L 206 372 Z", g), *steel, thin=1.7, heavy=0)
    J = part(a, path("M 262 176 L 268 142 L 350 46 L 434 28 L 430 108 L 344 212 L 330 182 L 304 200 L 296 164 Z", h), *steel, thin=1.7, heavy=0)
    for m, d, f in ((I, "M 158 340 L 238 250", g), (J, "M 312 160 L 410 52", h)):
        line(a, path(d, f), (2.2, 2.2, 2.2), (150, 162, 200), m)
    part(a, stroke(path("M 66 434 L 136 354", g), 9.6, 9.6, 9.6), (150, 92, 58), (206, 144, 92), (98, 54, 48), thin=1.8, heavy=0)
    part(a, stroke(path("M 92 276 L 212 400", g), 8.6, 8.6, 8.6), GOLD, GOLD_L, GOLD_D, thin=1.8, heavy=0)
    if sparks:
        whole = solid(a)
        for d in ("M 168 166 L 122 160", "M 212 126 L 184 90", "M 382 242 L 428 232", "M 346 288 L 384 324"):
            m = down(stroke(path(d, g), 3.6, 3.6, 3.6)); put(a, grow(m) & ~whole & ~solid(a), NAVY); put(a, m, (255, 214, 120))
    return a


def door():
    a = blank()
    for n, turn, R, c, l, d in ((12, .5, 30, (156, 88, 214), (206, 156, 248), (98, 48, 156)), (12, 0, 35, GOLD, GOLD_L, GOLD_D)):
        for i in range(n):
            k = 2 * math.pi * (i + turn) / n
            ray = lambda r, w: [(36 + q * math.sin(k + e), 36 - q * math.cos(k + e)) for q, e in ((12, -w), (r, 0), (12, w))]
            whole = down(fill(ray(R, .42))); core = down(fill(ray(R - 1, .3)))
            put(a, grow(whole | core), NAVY); put(a, core, c)
            half = down(fill([(36, 36), (36 + 40 * math.sin(k - .5), 36 - 40 * math.cos(k - .5)), (36 + 40 * math.sin(k), 36 - 40 * math.cos(k))]))
            put(a, core & half, l if math.sin(k) < .5 and math.cos(k) > -.5 else d)
    I = part(a, circle(36, 36, 17.6), (74, 40, 128), None, None, thin=2, heavy=0)
    put(a, lit(I, 2), (124, 74, 184)); put(a, I & grow(down(fill(circle(39.6, 36, 11.6))), 2), (48, 26, 96))
    m = down(fill(circle(39.6, 36, 11.4))) & I
    put(a, m, (250, 226, 250)); put(a, m & ~down(fill(circle(38, 34.4, 10.6))), (214, 160, 232)); put(a, down(fill(circle(37, 33, 4.6))), (255, 255, 255))
    return a


def well():
    a = blank(); put(a, down(fill(circle(36, 36, 34))), NAVY)
    for i in range(8):
        k0, k1 = (2 * math.pi * (i + d) / 8 for d in (-.43, .43)); n = 10
        arc = lambda r, e: [(36 + r * math.sin(k), 36 - r * math.cos(k)) for k in [k0 + e + (k1 - k0 - 2 * e) * j / n for j in range(n + 1)]]
        m = down(fill(arc(31.6, .02) + arc(18.6, .05)[::-1]))
        c = [(136, 128, 172), (150, 142, 184), (124, 116, 162)][i * 5 % 3]
        put(a, m, c); put(a, dim(m, 2), (90, 80, 132)); put(a, lit(m, 2), (196, 190, 220))
    w = down(fill(circle(36, 36, 15.4))); put(a, w, (52, 150, 178))
    put(a, w & ~down(fill(circle(37.6, 38, 14.6))), (28, 84, 134))
    put(a, w & down(fill(circle(37, 37.4, 9.6))), (92, 200, 206))
    arcs = lambda r, a0, a1: [(36.6 + r * math.cos(math.radians(v)), 37 + r * math.sin(math.radians(v))) for v in range(a0, a1, 6)]
    line(a, arcs(10.4, 285, 385), (1.4, 2.6, 1.4), (214, 250, 240), w); line(a, arcs(10.4, 105, 205), (1.4, 2.6, 1.4), (214, 250, 240), w)
    put(a, down(fill(circle(36.6, 37, 3.2))), (236, 255, 248))
    return a


def purge():
    a = blank(); g = sk(.155, 232, 738)
    for card_, pic, c in (("M 60 700 L 56 556 C 56 540 64 534 78 532 L 240 526 C 256 526 262 536 262 550 L 262 678 Z", "M 88 690 L 92 594 L 220 586 L 226 676 Z", ((52, 80, 156), (110, 148, 216), (34, 46, 106))),
                          ("M 196 780 L 392 752 L 392 930 C 390 944 384 950 370 950 L 220 954 C 206 954 200 946 200 932 Z", "M 228 780 L 366 758 L 364 830 L 236 832 Z", ((52, 80, 156), None, (34, 46, 106)))):
        I = part(a, path(card_, g), (250, 240, 216), (255, 255, 246), (206, 180, 178))
        part(a, path(pic, g), *c, thin=1.6, heavy=0)
    line(a, [g(236, 874), g(356, 868)], (2.6, 2.6, 2.6), (166, 132, 144)); line(a, [g(236, 912), g(330, 908)], (2.6, 2.6, 2.6), (166, 132, 144))
    # the cut itself, white-hot like the attack star
    part(a, path("M 6 752 C 130 712 300 676 466 676 C 372 712 330 738 250 750 C 160 758 90 752 6 752 Z", g), (255, 204, 92), None, (240, 132, 46), thin=1.5, heavy=0)
    line(a, path("M 90 738 C 180 722 280 704 380 692", g), (1.5, 4.4, 1.5), (255, 250, 232))
    return a


def key():
    a = blank()
    part(a, path("M 31.5 28 L 40.5 28 L 40.5 49 L 53 49 L 53 56 L 48 57 L 48 60 L 53 61 L 53 69 L 40.5 68 L 40.5 70 L 31.5 70 Z"), GOLD, GOLD_L, GOLD_D, thin=1.7, heavy=0)
    I = part(a, path("M 36 2 C 47 2 54 9 54 17 C 54 20.5 51.5 22 52.4 26 C 52.4 29.6 49.4 30.6 46.6 30.6 L 46 36 L 26 36 L 25.4 30.6 C 22.6 30.6 19.6 29.6 19.6 26 C 20.5 22 18 20.5 18 17 C 18 9 25 2 36 2 Z"),
             (246, 234, 208), (255, 252, 238), (180, 152, 192))
    for x in (28.8, 42.8):
        put(a, down(fill([(x + (px - 36) * .9, 19.6 + py - 36) for px, py in circle(36, 36, 4.7)])), NAVY)
    put(a, down(fill([(36, 24), (38.6, 28.4), (33.4, 28.4)])), NAVY)
    for x in (32.4, 39.4):
        line(a, [(x, 35.6), (x, 31.4)], (1.8, 1.8, 1.6), NAVY, I)
    whole = solid(a)
    for x, y, r in ((61, 8, 6), (9.5, 29, 7), (62, 38, 7)):
        m = down(fill(star(x, y, [r] * 4, r * .44, .9))); put(a, grow(m) & ~whole, NAVY); put(a, m, (255, 240, 188))
    return a


def shop():
    a = blank(); g = sk(.152, 1246, 728)
    brass = (GOLD, GOLD_L, GOLD_D)
    for x in (1090, 1402):
        for d in (-48, 48):
            m = down(stroke([g(x, 640), g(x + d, 752)], 2.4, 2.4, 2.4)); put(a, grow(m) & ~solid(a), NAVY); put(a, m, (222, 200, 172))
    part(a, stroke(path("M 1088 634 C 1150 624 1172 578 1246 578 C 1320 578 1342 632 1404 640", g), 5.4, 7, 5.4), *brass, thin=1.6, heavy=0)
    part(a, path("M 1232 560 L 1260 560 L 1262 880 L 1230 880 Z", g), *brass, thin=1.3, heavy=0)
    part(a, circle(*g(1246, 546), 4.6), *brass, thin=1.5, heavy=0)
    part(a, path("M 1216 862 L 1276 862 C 1284 890 1310 898 1340 904 L 1340 936 L 1152 936 L 1152 904 C 1182 898 1208 890 1216 862 Z", g), (164, 44, 74), (228, 104, 116), (108, 24, 58), thin=1.8)
    for x, coin in ((1090, 1), (1402, 0)):
        if coin:                                          # an Ember on one pan, a card on the other: that is the trade
            part(a, path("M 1090 684 C 1104 704 1118 718 1112 740 L 1068 740 C 1062 718 1080 708 1090 684 Z", g), (244, 136, 48), (255, 226, 140), None, thin=1.2, heavy=0)
        else:
            part(a, path("M 1382 692 L 1422 692 L 1422 744 L 1382 744 Z", g), (250, 240, 216), None, (206, 180, 178), thin=1.2, heavy=0)
        part(a, path(f"M {x - 66} 738 L {x + 66} 738 C {x + 62} 772 {x + 36} 784 {x} 784 C {x - 36} 784 {x - 62} 772 {x - 66} 738 Z", g), *brass, thin=1.6, heavy=0)
    return a


# how large each one is drawn, so all of them fill the ring on a card evenly
SCALE = dict(flame=.72, eye=.74, sela=.76, rose=.76, anvil=.76, attack=.86, shield=.7, heal=.76, feather=.74, target=.74, skull=.74, curse=.76, multi=.78, card=.7)
SMALL = ['weak', 'door', 'well', 'purge', 'key', 'shop']        # never on a card: only 36 and 18px


def reduce(a, size):
    """a crisp smaller copy with its own 1px outline"""
    out = ~solid(a)
    for _ in range(4):                                    # take the outline off first
        e = solid(a) & grow(out) & (a[..., :3] == NAVY).all(-1)
        a[e] = 0; out = ~solid(a)
    y, x = np.nonzero(solid(a)); a = a[y.min():y.max() + 1, x.min():x.max() + 1]
    h, w = a.shape[:2]; k = (size - 2) / max(h, w); f = a.astype(float); f[..., :3] *= f[..., 3:] / 255
    wh = (max(1, round(w * k)), max(1, round(h * k)))
    ch = [np.asarray(Image.fromarray(f[..., i].astype('float32')).resize(wh, Image.BOX)) for i in range(4)]
    o = np.zeros((size, size, 4), 'uint8'); oy, ox = (size - wh[1]) // 2, (size - wh[0]) // 2
    on = ch[3] > 115; b = np.zeros((wh[1], wh[0], 4), 'uint8')
    for i in range(3):
        b[..., i][on] = np.clip(ch[i][on] / (ch[3][on] / 255), 0, 255)
    b[on, 3] = 255; o[oy:oy + wh[1], ox:ox + wh[0]] = b
    m = solid(o); put(o, grow(m) & ~m, NAVY)
    return o


def biggest(a):
    """only the largest connected piece (the eye without its rays, one curl of smoke)"""
    m = solid(a); best = None; left = m.copy()
    while left.any():
        y, x = np.argwhere(left)[0]; s = np.zeros_like(m); s[y, x] = True
        while True:
            n = grow(s) & m
            if (n == s).all():
                break
            s = n
        left &= ~s
        if best is None or s.sum() > best.sum():
            best = s
    a = a.copy(); a[~best] = 0
    return a


def main():
    global S
    for n in SMALL:
        for z in (36, 18):
            Image.fromarray(reduce(weak(False) if (n, z) == ('weak', 18) else globals()[n](), z)).save(f'{DIR}/{n}-{z}.png', optimize=True)
    for n in SCALE:
        fn = globals()[n]
        S = SCALE[n]; Image.fromarray(fn()).save(f'{DIR}/{n}.png', optimize=True)
        S = 1.0; full = fn()
        Image.fromarray(reduce(full.copy(), 36)).save(f'{DIR}/{n}-36.png', optimize=True)
        Image.fromarray(reduce(full.copy(), 30)).save(f'{DIR}/{n}-30.png', optimize=True)
        s = full
        if n == 'eye':
            s = biggest(full)
        if n == 'curse':                                  # one curl reads better than three this small
            s = full.copy(); s[:, :24] = 0; s[:, 52:] = 0; s[:30] = 0; s = biggest(s)
        Image.fromarray(reduce(s.copy(), 18)).save(f'{DIR}/{n}-18.png', optimize=True)
    S = 1.0
    for z in (36, 18):
        Image.fromarray(reduce(heart(), z)).save(f'{DIR}/heart-{z}.png', optimize=True)


if __name__ == '__main__':
    main()
