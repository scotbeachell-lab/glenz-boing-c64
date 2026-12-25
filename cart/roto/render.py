#!/usr/bin/env python3
"""Rotozoomer on the logo or fli/valley.png (PICTURE): build/roto_frames.bin, N frames of 1000 bytes.
40x50 chunky pixels of 8x4; a byte is two of them, the upper one in the high nibble.
The path makes frame n+N equal frame n turned by 180 degrees, so roto.asm plays
the data a second time backwards for the other half turn."""
import numpy as np, sys, os
from multiprocessing import Pool
from PIL import Image, ImageEnhance
sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','fli'))
from convert import PAL, lab
PICTURE='logo'                          # or 'valley'
N=224
SS=8                                    # samples per chunky pixel, each way
if PICTURE=='valley':
    im=Image.open('fli/valley.png').convert('RGB').resize((640,400),Image.LANCZOS)
    im=np.asarray(ImageEnhance.Contrast(ImageEnhance.Color(im).enhance(1.9)).enhance(1.2),float)
else:                                   # rows of logos in the three colour schemes, every other row shifted
    L=np.asarray(Image.open('logo/logo.png')); rows=[]
    for k,(bg,c1,c2,c3) in enumerate([(0,14,6,1),(0,7,8,1),(0,5,11,13),(0,10,2,1)]):
        t=np.zeros((64,164),int); t[8:56,6:158]=L; t=np.roll(t,82*(k&1),1); rows.append(np.array([bg,c1,c2,c3])[t])
    im=PAL[np.kron(np.concatenate(rows),np.ones((2,4),int))]
TEX=(im/255)**2.2; TH,TW=TEX.shape[:2]  # 2 texels per screen pixel
P=lab(PAL)
def path(s):
    w=2*np.pi*s
    angle=np.pi*s-np.pi/4*np.sin(w)     # upright close-up of the halls in one of the halves
    zoom=np.exp(.6*np.sin(w)+.2*(np.cos(2*w)-1))    # picture pixels per screen pixel
    if PICTURE=='logo':                 # closer, starts on the middle of the first logo
        return angle,.52*np.exp(.32*np.sin(w)+.1*(np.cos(2*w)-1)),164-70*np.sin(w),32+32*np.sin(w)
    return angle,zoom,160-88*np.sin(w),100+4*np.sin(w)
def rgb(n):
    a,z,cx,cy=path(n/N)
    x=(np.arange(40*SS)+.5)*8/SS-160; y=(np.arange(50*SS)+.5)*4/SS-100; X,Y=np.meshgrid(x,y)
    u=cx+z*(X*np.cos(a)-Y*np.sin(a)); v=cy+z*(X*np.sin(a)+Y*np.cos(a))
    t=TEX[np.floor(v*2).astype(int)%TH,np.floor(u*2).astype(int)%TW]
    return t.reshape(50,SS,40,SS,3).mean((1,3))**(1/2.2)*255
def frame(n):
    d=((lab(rgb(n))[:,:,None]-P)**2*np.array([.8,1.15,1.15])).sum(-1); return d.argmin(-1).astype(np.uint8)
def frames():
    with Pool(6) as p: return np.array(p.map(frame,range(N),chunksize=8))
if __name__=='__main__':
    f=frames(); b=f[:,0::2]<<4|f[:,1::2]; open('build/roto_frames.bin','wb').write(b.tobytes())
