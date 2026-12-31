"""Guide image for the Knight's two-handed pose: her shield, old sword and rear hand removed, a Bulwark sword at her waist.

Usage: python3 tools/twohand_pose.py SWORD OUT.png     e.g. iron-broadsword guide.png
PixelLab's edit_image (10 generations) then redraws only the arms. Result: looks/twohand-<sword>.png

python3 tools/twohand_pose.py --swap SWORD OUT.png     puts another Bulwark sword in the finished Iron Broadsword pose, free
"""
import math, sys
import numpy as np
from PIL import Image
from paperdoll_look import GLOVE
from slice_sheet import ROOT
R = ROOT + '/'
def sword(name,scale,ang,at,anchor):   # anchor = point in the 256 sword art that lands on `at`; ang = blade angle above horizontal
    a=np.array(Image.open(R+f'art/weapons/bulwark-line/{name}.png').convert('RGBA')).astype(float); al=a[...,3:]/255
    pm=np.dstack([a[...,:3]*al,al]); K=5; t=math.radians(ang-48.5); out=np.zeros((256,256,4))
    yy,xx=np.mgrid[0:256*K,0:256*K]; X=((xx+.5)/K-at[0])/scale; Y=((yy+.5)/K-at[1])/scale
    sx=np.floor(X*math.cos(t)-Y*math.sin(t)+anchor[0]).astype(int); sy=np.floor(X*math.sin(t)+Y*math.cos(t)+anchor[1]).astype(int)
    ok=(sx>=0)&(sx<256)&(sy>=0)&(sy<256); b=np.zeros((256*K,256*K,4)); b[ok]=pm[sy[ok],sx[ok]]
    b=b.reshape(256,K,256,K,4).mean((1,3)); m=b[...,3]>=.45
    out[m]=np.concatenate([b[m][:,:3]/b[m][:,3:],np.full((m.sum(),1),255)],1); return out.clip(0,255).astype(np.uint8)
def body():
    me=np.array(Image.open(R+'art/heroes/knight-paperdoll/source/original.png').convert('RGBA')); y,x=np.mgrid[0:256,0:256]
    e=np.interp(np.arange(256),*zip(*GLOVE))[:,None]; me[(y>=157)&(y<212)&(x<e)]=0
    t=math.radians(-8); X=(x-195)*math.cos(t)-(y-164)*math.sin(t); Y=(x-195)*math.sin(t)+(y-164)*math.cos(t)
    me[(X/22)**2+(Y/35)**2<1]=0; me[(x>=178)&(y>132)&(y<200)]=0
    g=me[...,0].astype(int)>me[...,2]+20; me[g&(x>=182)&(y>122)&(y<200)]=0
    me[(x<103)&(y>=160)&(y<178)]=0
    return me
ANCHOR = {'wardens-broadsword': (67, 199), 'truthteller': (73, 196), 'the-last-bastion': (59, 206)}   # grip point in each sword's art
def swap(name):
    pose=np.array(Image.open(R+'art/heroes/knight-paperdoll/looks/twohand-iron-broadsword.png').convert('RGBA')).astype(int); under=body().astype(int)
    old=sword('iron-broadsword',.52,30,(140,173),(70,194)).astype(int); x=np.mgrid[0:256,0:256][1]; om=old[...,3]>0
    seen=om&(abs(old-pose).sum(2)<75); hands=om&~seen&(x<148); stray=om&~seen&(x>=148)
    dark=seen&(x<140)&(x>=112)&(pose[...,:3].sum(2)<230)&(under[...,:3].sum(2)>330)   # finger outlines, not sword
    im=pose.copy(); im[seen|stray]=under[seen|stray]; im[dark]=pose[dark]
    s=sword(name,.52,30,(140,173),ANCHOR[name]).astype(int); m=(s[...,3]>0)&~hands; im[m]=s[m]; return im.astype(np.uint8)
if __name__ == '__main__':
    if sys.argv[1] == '--swap': Image.fromarray(swap(sys.argv[2])).save(sys.argv[3]); sys.exit()
    b = body(); s = sword(sys.argv[1], .52, 30, (140, 173), (70, 194)); m = s[..., 3] > 0; b[m] = s[m]
    Image.fromarray(b).save(sys.argv[2])
