"""Art for the story scenes, all made in code: python3 tools/story_art.py

  art/story/loser.png      Rattrick's fireworks spelling LOSER, 24 frames of 320x130
  art/story/poof.png       the puff he disappears in, 8 frames of 128x128
  art/story/amulet.png     the Duke's amulet, 20x28
  art/story/king-amulet.png  the Fairy King holding it up, 183x171 like his strips
  art/portraits/*.png      stand-in portraits cut from the finished art, 96x96, until Lexi draws them
"""
import math, os, random, sys
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from slice_sheet import downscale
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
at = lambda *p: os.path.join(ROOT, *p)
os.makedirs(at('art', 'story'), exist_ok=True)

# ---------- fireworks: five rockets, each bursts into one letter, then the sparks fall ----------
GLYPHS = {'L': ['#....'] * 6 + ['#####'], 'O': ['.###.'] + ['#...#'] * 5 + ['.###.'],
          'S': ['.####', '#....', '#....', '.###.', '....#', '....#', '####.'],
          'E': ['#####', '#....', '#....', '####.', '#....', '#....', '#####'],
          'R': ['####.', '#...#', '#...#', '####.', '#.#..', '#..#.', '#...#']}
COLORS = [((255, 122, 200), (255, 214, 240)), ((255, 190, 84), (255, 240, 190)), ((120, 226, 214), (224, 255, 248)),
          ((190, 146, 255), (236, 220, 255)), ((255, 122, 200), (255, 214, 240))]
W, H, N, STEP, TOP = 320, 130, 24, 9, 16
def dot(im, x, y, s, c):
    for i in range(s):
        for j in range(s):
            if 0 <= x + i < im.width and 0 <= y + j < im.height: im.putpixel((x + i, y + j), c)
def loser():
    rnd = random.Random(4); strip = Image.new('RGBA', (W * N, H))
    sparks = [[(x, y, rnd.random()) for y, r in enumerate(GLYPHS[g]) for x, v in enumerate(r) if v == '#'] for g in 'LOSER']
    for f in range(N):
        im = Image.new('RGBA', (W, H))
        for k, pts in enumerate(sparks):
            main, lit = COLORS[k]; left = 10 + k * 63; cx, cy = left + 20, TOP + 29; t = f - k     # each rocket starts a frame later
            if t < 0: continue
            if t < 4:                                                                             # rising, with a tail
                y = round(H - (H - cy) * (t + 1) / 4.5)
                dot(im, cx, y, 3, lit + (255,))
                for q in range(1, 5): dot(im, cx + 1 + (q % 2), y + q * 5, 2 if q < 3 else 1, main + (255,))
                continue
            b = t - 4; grow = min(1, (b + 1) / 3)
            if b == 0:                                                                            # the flash of the burst
                for a in range(12): dot(im, round(cx + 9 * math.cos(a * math.pi / 6)), round(cy + 9 * math.sin(a * math.pi / 6)), 2, (255, 255, 255, 255))
            fall = max(0, f - 18)
            for x, y, r in pts:
                if fall and r < fall / 6: continue
                px = cx + (left + x * STEP - cx) * grow; py = cy + (TOP + y * STEP - cy) * grow + fall * fall * (.5 + r)
                bright = (f + int(r * 7)) % 4 == 0 or b < 2
                size = 3 if fall > 2 else 8
                dot(im, round(px), round(py), size, main + (255,)); dot(im, round(px) + 1, round(py) + 1, size - 2, (lit if not bright else (255, 255, 255)) + (255,))
        strip.paste(im, (f * W, 0))
    strip.save(at('art', 'story', 'loser.png'), optimize=True)

def poof():
    rnd = random.Random(9); n = 8; S = 128; strip = Image.new('RGBA', (S * n, S))
    puffs = [(rnd.uniform(0, 2 * math.pi), rnd.uniform(.3, 1), rnd.uniform(13, 24)) for _ in range(20)]
    for f in range(n):
        im = Image.new('RGBA', (S, S))
        for shade, off in (((60, 34, 78), 2), ((196, 128, 206), 0), ((240, 200, 240), -3)):
            for a, d, r in puffs:
                R = r * (1 - abs(f - 2.2) / 6.2) - (4 if off < 0 else 0) + (1.5 if off > 0 else 0)
                if R < 1: continue
                x0 = 64 + math.cos(a) * d * (18 + f * 5) + off * .6; y0 = 70 + math.sin(a) * d * (22 + f * 4) - f * 1.5 + off * .6
                for y in range(int(y0 - R), int(y0 + R) + 1):
                    for x in range(int(x0 - R), int(x0 + R) + 1):
                        if 0 <= x < S and 0 <= y < S and (x - x0) ** 2 + (y - y0) ** 2 <= R * R: im.putpixel((x, y), shade + (255,))
        strip.paste(im, (f * S, 0))
    strip.save(at('art', 'story', 'poof.png'), optimize=True)

AMULET = ['....gggggggggg......', '..gg..........gg....', '.g..............g...', '.g..............g...', '.g..............g...',
          '..g............g....', '..g............g....', '...g..........g.....', '...g..........g.....', '....g........g......', '.....g......g.......', '......g....g........',
          '.......nnnn.........', '......nGhhGn........', '....nnnGGGGnnn......', '...nGGhhhhGGGGn.....', '..nGhhnnnnnnGGGn....', '..nGhntttttwnGGn....', '.nGhntttttwwtnGGn...',
          '.nGhnttttttttnGGn...', '.nGhnTttttttTnGDn...', '.nGGnTTttttTTnGDn...', '.nGGnTTTTTTTTnDDn...', '..nGGnTTTTTTnGDn....', '..nGGGnnnnnnGDDn....', '...nGGGGGGDDDDn.....', '....nnnGDDDnnn......', '.......nnnn.........']
INK = {'g': (214, 164, 72), 'n': (26, 20, 46), 'G': (222, 172, 78), 'h': (255, 232, 158), 'D': (150, 98, 48), 't': (64, 190, 180), 'T': (30, 122, 132), 'w': (232, 255, 250)}
def amulet():
    im = Image.new('RGBA', (20, len(AMULET)))
    for y, row in enumerate(AMULET):
        for x, c in enumerate(row):
            if c in INK: im.putpixel((x, y), INK[c] + (255,))
    im.save(at('art', 'story', 'amulet.png'))

def king():          # the pose is from PixelLab; the amulet in his hand is replaced by ours, so the one he throws is the same
    im = Image.open(at('art', 'enemies', 'source', 'floor4', 'fairy-king-amulet.png')).convert('RGBA')
    im.paste(im.crop((183, 150, 190, 160)), (175, 150))                       # a loose end of chain below the amulet
    a = downscale(im, 171); strip = np.array(Image.open(at('art', 'enemies', 'fairy-king', 'idle.png')).convert('RGBA'))
    pal = np.unique(strip[strip[..., 3] > 0][:, :3], axis=0).astype(int); on = a[..., 3] > 0
    a[on, :3] = pal[((a[on][:, None, :3].astype(int) - pal[None]) ** 2).sum(2).argmin(1)]      # his colors, so nothing flickers
    out = Image.fromarray(a); am = Image.open(at('art', 'story', 'amulet.png')); out.alpha_composite(am.crop((0, 12, 20, 28)), (110, 84))
    # his strips have 12 empty columns on the left (pad)
    wide = Image.new('RGBA', (183, 171)); wide.paste(out, (12, 0)); wide.save(at('art', 'story', 'king-amulet.png'), optimize=True)

# name: (picture, left, top, mirror). Speakers on the right of the box face left.
PORTRAITS = {'dryad': ('art/enemies/source/floor3/dryad.png', 70, 26, 0), 'ruin-shaman': ('art/enemies/source/floor3/ruin-shaman.png', 66, 34, 0),
             'rattrick': ('art/enemies/source/floor4/rattrick.png', 64, 14, 0), 'fairy-king': ('art/enemies/source/floor4/fairy-king.png', 72, 26, 0),
             'quest-master': ('art/pub/source/people/questmaster-d.png', 46, 4, 1), 'godfrey': ('art/pub/source/people/smith.png', 48, 10, 1)}
def portraits():
    for n, (src, x, y, flip) in PORTRAITS.items():
        im = Image.open(at(src)).convert('RGBA').crop((x, y, x + 96, y + 96))
        if flip: im = im.transpose(Image.FLIP_LEFT_RIGHT)
        im.save(at('art', 'portraits', n + '.png'), optimize=True)

if __name__ == '__main__': loser(); poof(); amulet(); king(); portraits()
