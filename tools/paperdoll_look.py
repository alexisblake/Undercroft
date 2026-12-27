"""Put one of the drawn swords in the original Knight's hand, ready to animate in PixelLab.

Usage: python3 tools/paperdoll_look.py SWORD [SWORD ...]     e.g. rusted-blade oathkeeper
Reads  art/heroes/knight-paperdoll/source/original.png (Lexi's Knight, 256) and art/weapons/oath-line/<sword>.png
Writes art/heroes/knight-paperdoll/looks/original-<sword>.png. Only the old blade and guard are removed.
"""
import os, sys
import numpy as np
from PIL import Image
from slice_sheet import ROOT

DIR = os.path.join(ROOT, 'art', 'heroes', 'knight-paperdoll')
SCALE, FIST, GRIP = .44, (92, 163), .18     # FIST = where the grip sits; GRIP = how far up from the pommel she holds it
GLOVE = [(157, 84), (160, 86), (163, 88), (167, 90), (174, 91), (178, 94), (183, 94), (184, 80), (212, 80)]   # row, left edge of the glove

def look(sword):
    me = np.array(Image.open(f'{DIR}/source/original.png').convert('RGBA')); y, x = np.mgrid[0:256, 0:256]
    edge = np.interp(np.arange(256), *zip(*GLOVE))[:, None]
    me[(y >= 157) & (y < 212) & (x < edge)] = 0
    im = Image.open(f'{ROOT}/art/weapons/oath-line/{sword}.png').convert('RGBA').transpose(Image.Transpose.TRANSPOSE)
    k = round(256 * SCALE); a = np.array(im).astype(np.float32); al = a[..., 3:] / 255
    ch = [np.array(Image.fromarray(c).resize((k, k), Image.BOX)) for c in np.dstack([a[..., :3] * al, al]).transpose(2, 0, 1)]
    s = np.dstack([np.dstack(ch[:3]) / np.maximum(ch[3], 1e-6)[..., None], np.where(ch[3] >= .4, 255, 0)]).clip(0, 255).astype(np.uint8)
    ys, xs = np.where(s[..., 3] > 0)
    dx = round(FIST[0] - (xs.max() - GRIP * np.ptp(xs))); dy = round(FIST[1] - (ys.min() + GRIP * np.ptp(ys)))
    assert (xs + dx).min() >= 0 and (ys + dy).max() < 256, f'{sword} runs off the frame'
    o = np.zeros_like(me); o[ys + dy, xs + dx] = s[ys, xs]; m = me[..., 3] > 0; o[m] = me[m]
    return o

if __name__ == '__main__':
    os.makedirs(f'{DIR}/looks', exist_ok=True)
    for n in sys.argv[1:]: Image.fromarray(look(n)).save(f'{DIR}/looks/original-{n}.png'); print(n)
