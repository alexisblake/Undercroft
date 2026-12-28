"""Guide image for the Knight's fencing pose: shield, old sword and rear hand removed, a Riposte sword held out in front.

Usage: python3 tools/fencer_pose.py SWORD OUT.png     e.g. rapier guide.png
PixelLab's edit_image (10 generations) then redraws only the arms. Result: looks/fencer-<sword>.png
(the finished pose sits SHIFT px further left than the guide, so the lunge fits the frame)

python3 tools/fencer_pose.py --swap SWORD OUT.png     puts another Riposte sword in the finished Rapier pose, free
"""
import math, sys
import numpy as np
from PIL import Image
from slice_sheet import ROOT
from twohand_pose import body
SCALE, ANG, HAND = .42, 34, (155, 165)      # HAND = where the middle of the grip sits; ANG = blade angle above level
GRIP = {'rapier': (50, 214), 'duelists-rapier': (50, 213), 'seventh-cloud': (53, 214), 'sky-piercer': (52, 220)}   # her fist in each sword's art (blade drawn 48 degrees above level)
SHIFT = 24
def place(name, scale=SCALE, ang=ANG, at=HAND):
    a=np.array(Image.open(f'{ROOT}/art/weapons/riposte-line/{name}.png').convert('RGBA')).astype(float); al=a[...,3:]/255
    pm=np.dstack([a[...,:3]*al,al]); K=5; t=math.radians(ang-48); g=GRIP[name]; out=np.zeros((256,256,4))
    yy,xx=np.mgrid[0:256*K,0:256*K]; X=((xx+.5)/K-at[0])/scale; Y=((yy+.5)/K-at[1])/scale
    sx=np.floor(X*math.cos(t)-Y*math.sin(t)+g[0]).astype(int); sy=np.floor(X*math.sin(t)+Y*math.cos(t)+g[1]).astype(int)
    ok=(sx>=0)&(sx<256)&(sy>=0)&(sy<256); b=np.zeros((256*K,256*K,4)); b[ok]=pm[sy[ok],sx[ok]]
    b=b.reshape(256,K,256,K,4).mean((1,3)); m=b[...,3]>=.42
    out[m]=np.concatenate([b[m][:,:3]/b[m][:,3:],np.full((m.sum(),1),255)],1); return out.clip(0,255).astype(np.uint8)
def swap(name):
    pose=np.array(Image.open(ROOT+'/art/heroes/knight-paperdoll/looks/fencer-rapier.png').convert('RGBA')).astype(int)
    at=(HAND[0]-SHIFT,HAND[1]); old=place('rapier',at=at).astype(int); under=np.zeros((256,256,4),int); under[:,:-SHIFT]=body()[:,SHIFT:]
    under[126:136,194-SHIFT:]=0; y,x=np.mgrid[0:256,0:256]; om=old[...,3]>0
    seen=om&(abs(old-pose).sum(2)<90); hand=(x>=128)&(x<141)&(y>=150)&(y<171)&~seen&(pose[...,3]>0)
    im=pose.copy(); im[seen]=under[seen]
    # the arm runs down behind the guard to the hand
    s=place(name,at=at).astype(int); m=(s[...,3]>0); r,g,b=s[...,0],s[...,1],s[...,2]; grip=m&(b>r+8)&(r<75)&(x<141)
    m&=~(grip&hand); im[m]=s[m]
    hole=(im[...,3]==0)&(x>=132)&(x<152)&(y>=152)&(y<172)      # see-through gaps between fist and guard
    for _ in range(40): hole&=~(np.roll(im[...,3]==0,1,0)&~np.roll(hole,1,0)|np.roll(im[...,3]==0,-1,0)&~np.roll(hole,-1,0)|np.roll(im[...,3]==0,1,1)&~np.roll(hole,1,1)|np.roll(im[...,3]==0,-1,1)&~np.roll(hole,-1,1))
    im[hole]=(28,28,68,255); return im.astype(np.uint8)
if __name__ == '__main__':
    if sys.argv[1] == '--swap': Image.fromarray(swap(sys.argv[2])).save(sys.argv[3]); sys.exit()
    b = body(); b[126:136, 194:] = 0; s = place(sys.argv[1]); m = s[..., 3] > 0; b[m] = s[m]; Image.fromarray(b).save(sys.argv[2])
