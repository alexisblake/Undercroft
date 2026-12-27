"""Assemble a finished Knight look at 256px, ready to animate in PixelLab.

Usage: python3 tools/paperdoll_look.py SWORD [SWORD ...]     e.g. rusted-blade oathkeeper
Writes art/heroes/knight-paperdoll/looks/ponytail-navy-<sword>.png
"""
import os, sys
import numpy as np
from PIL import Image
from paperdoll import DIR, SWORD_SCALE, GRIP, HAND
from slice_sheet import ROOT

def load(n): return np.array(Image.open(f'{DIR}/source/{n}.png').convert('RGBA'))
def look(sword):
    base, pony, arm = load('base'), load('ponytail'), load('armor')
    y, x = np.mgrid[0:256, 0:256]; on = lambda a: a[..., 3] > 127
    changed = on(pony) & (~on(base) | (np.abs(pony.astype(int) - base)[..., :3].max(-1) > 24))
    hair = changed & ((y < 125) | (x < 100))                      # hair only, never the redrawn hands or feet
    tail = hair & (x < 104) & ~on(base)
    R = 8                                                          # nudge right so the sword tip stays in frame
    o = np.zeros_like(base); o[tail] = pony[tail]; o = np.roll(o, R, 1)
    im = Image.open(f'{ROOT}/art/weapons/oath-line/{sword}.png').convert('RGBA').transpose(Image.Transpose.TRANSPOSE)
    k = round(512 * SWORD_SCALE); a = np.array(im).astype(np.float32); al = a[..., 3:] / 255
    ch = [np.array(Image.fromarray(c).resize((k, k), Image.BOX)) for c in np.dstack([a[..., :3] * al, al]).transpose(2, 0, 1)]
    s = np.dstack([np.dstack(ch[:3]) / np.maximum(ch[3], 1e-6)[..., None], np.where(ch[3] >= .4, 255, 0)]).clip(0, 255).astype(np.uint8)
    ys, xs = np.where(on(s)); dx = round(HAND[0] * 2 - (xs.max() - GRIP * np.ptp(xs))); dy = round(HAND[1] * 2 - (ys.min() + GRIP * np.ptp(ys)))
    assert (xs + dx + R).min() >= 0 and (ys + dy).max() < 256, f'{sword} runs off the frame'
    o[ys + dy, xs + dx + R] = s[ys, xs]; o = np.roll(o, -R, 1)
    o[on(arm)] = arm[on(arm)]; front = hair & ~tail; o[front] = pony[front]; o = np.roll(o, R, 1)
    return o

if __name__ == '__main__':
    os.makedirs(f'{DIR}/looks', exist_ok=True)
    for n in sys.argv[1:]: Image.fromarray(look(n)).save(f'{DIR}/looks/ponytail-navy-{n}.png'); print(n)
