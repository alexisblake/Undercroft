"""Guide image for the Knight's fencing pose: shield, old sword and rear hand removed, a Riposte sword held out in front.

Usage: python3 tools/fencer_pose.py SWORD OUT.png     e.g. rapier guide.png
PixelLab's edit_image (10 generations) then redraws only the arms. Result: looks/fencer-<sword>.png
"""
import math, sys
import numpy as np
from PIL import Image
from slice_sheet import ROOT
from twohand_pose import body
SCALE, ANG, HAND = .42, 34, (155, 165)      # HAND = where the middle of the grip sits; ANG = blade angle above level
GRIP = {'rapier': (50, 214)}                # middle of the grip in each sword's art (blade drawn 48 degrees above level)
def place(name, scale=SCALE, ang=ANG, at=HAND):
    a=np.array(Image.open(f'{ROOT}/art/weapons/riposte-line/{name}.png').convert('RGBA')).astype(float); al=a[...,3:]/255
    pm=np.dstack([a[...,:3]*al,al]); K=5; t=math.radians(ang-48); g=GRIP[name]; out=np.zeros((256,256,4))
    yy,xx=np.mgrid[0:256*K,0:256*K]; X=((xx+.5)/K-at[0])/scale; Y=((yy+.5)/K-at[1])/scale
    sx=np.floor(X*math.cos(t)-Y*math.sin(t)+g[0]).astype(int); sy=np.floor(X*math.sin(t)+Y*math.cos(t)+g[1]).astype(int)
    ok=(sx>=0)&(sx<256)&(sy>=0)&(sy<256); b=np.zeros((256*K,256*K,4)); b[ok]=pm[sy[ok],sx[ok]]
    b=b.reshape(256,K,256,K,4).mean((1,3)); m=b[...,3]>=.42
    out[m]=np.concatenate([b[m][:,:3]/b[m][:,3:],np.full((m.sum(),1),255)],1); return out.clip(0,255).astype(np.uint8)
if __name__ == '__main__':
    b = body(); b[126:136, 194:] = 0; s = place(sys.argv[1]); m = s[..., 3] > 0; b[m] = s[m]; Image.fromarray(b).save(sys.argv[2])
