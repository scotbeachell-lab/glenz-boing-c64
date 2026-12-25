#!/usr/bin/env python3
"""fli/valley.png -> multicolour FLI: build/fli_vic.bin, fli_src.bin, preview build/fli.png
Every raster line of a 4x8 cell has black, two free colours and one shared by
the cell. The leftmost 3 columns stay black (the VIC reads rubbish there)."""
import numpy as np, itertools
from PIL import Image, ImageEnhance, ImageFilter
PAL=np.array([int(h[i:i+2],16) for h in "000000 ffffff af3c58 7ef3d6 aa40f5 62d532 2c3dec ffff46 b7631e 775300 ee7b95 626262 949494 b7ff86 7385ff cdcdcd".split() for i in (0,2,4)]).reshape(16,3).astype(float)
CW=37
def lab(c):
    c=np.asarray(c,float)/255; c=np.where(c>.04045,((c+.055)/1.055)**2.4,c/12.92)
    x=c@np.array([[.4124,.2126,.0193],[.3576,.7152,.1192],[.1805,.0722,.9505]])/np.array([.9505,1,1.089])
    f=np.where(x>.008856,np.cbrt(x),7.787*x+16/116); return np.stack([116*f[...,1]-16,500*(f[...,0]-f[...,1]),200*(f[...,1]-f[...,2])],-1)
BAYER=np.array([[0,8,2,10],[12,4,14,6],[3,11,1,9],[15,7,13,5]])/15-.5
def convert(png='fli/valley.png',mode='bayer'):
    im=Image.open(png).convert('RGB').resize((CW*4,200),Image.LANCZOS)
    im=ImageEnhance.Contrast(ImageEnhance.Color(im).enhance(1.15)).enhance(1.05).filter(ImageFilter.UnsharpMask(1,60,2))
    T=lab(np.asarray(im)); P=lab(PAL); PW=np.array([1.,.9,.9])
    # every pixel is first matched to the best two-colour mix, the pattern then picks one of the two
    # (lightness steps under the dither show more than colour steps: MAXD, COST)
    lin=(np.asarray(im,float)/255)**2.2; pl=(PAL/255)**2.2
    MAXD,COST=34.,.035
    mix=[(i,i,0.) for i in range(16)]
    for i,j in itertools.combinations(range(16),2):
        if abs(P[i][0]-P[j][0])<=MAXD:
            for k in (.25,.5,.75): mix.append((i,j,k))
    ia=np.array([m[0] for m in mix]); ib=np.array([m[1] for m in mix]); k=np.array([m[2] for m in mix])
    m=pl[ia]*(1-k)[:,None]+pl[ib]*k[:,None]; ML=lab(m**(1/2.2)*255); pen=(((P[ia]-P[ib])**2).sum(1))*COST*np.minimum(k,1-k)*2
    E=(((T[:,:,None]-ML)*PW)**2).sum(-1)+pen                    # y,x,mix
    yy,xx=np.mgrid[0:200,0:CW*4]; B=(BAYER[yy%4,xx%4]+.5)*.98+.01
    pick=np.where(B[...,None]<k,ib,ia)                          # colour each mix would show here
    # cost of showing colour q at a pixel = cheapest mix that shows q there
    D=np.full((200,CW*4,16),1e9)
    for q in range(16): D[...,q]=np.where(pick==q,E,1e9).min(-1)
    raw=(((T[:,:,None]-P)*PW)**2).sum(-1); D=np.minimum(D,raw*1.0+60)
    pairs=np.array(list(itertools.combinations(range(1,16),2)))
    out=np.zeros((200,CW*4),int); shared=np.zeros((25,CW),int); two=np.zeros((200,CW,2),int)
    for r in range(25):
        for c in range(CW):
            d=D[r*8:r*8+8,c*4:c*4+4]
            b=np.minimum(np.minimum(d[:,:,pairs[:,0]],d[:,:,pairs[:,1]]),d[:,:,:1])
            s=np.minimum(b[...,None],d[:,:,None,:]).sum(1)      # line,pair,shared
            t=s.min(1).sum(0); t[0]=1e18; z=int(t.argmin()); shared[r,c]=z
            if r==24: s[4]=s[4:].sum(0); s[5:]=s[4]     # no badlines after line 247: these share their colours
            for l in range(8):
                a,b2=pairs[s[l,:,z].argmin()]; two[r*8+l,c]=a,b2; al=np.array([0,z,a,b2])
                out[r*8+l,c*4:c*4+4]=al[d[l][:,al].argmin(1)]
    return out,shared,two
def pack(out,shared,two):
    bmp=np.zeros((25,40,8),int); scr=np.zeros((8,1024),int); col=np.zeros(1000,int)
    for r in range(25):
        for c in range(CW):
            col[r*40+c+3]=shared[r,c]
            for l in range(8):
                y=r*8+l; a,b=two[y,c]; m={0:0,int(shared[r,c]):3}; m[int(a)]=1; m[int(b)]=2; m[0]=0
                v=0
                for x in out[y,c*4:c*4+4]: v=v<<2|m[int(x)]
                bmp[r,c+3,l]=v; scr[l,r*40+c+3]=a<<4|b
    return bmp.reshape(-1),scr,col
if __name__=='__main__':
    o,s,t=convert(); b,sc,co=pack(o,s,t); B=lambda a:bytes(a.reshape(-1).tolist())
    vic=bytearray(0x4000); vic[0x2000:0x2000+8000]=B(b); open('build/fli_vic.bin','wb').write(vic)     # screens start black
    open('build/fli_src.bin','wb').write(B(sc)+B(co))
    full=np.zeros((200,320),int); full[:,24:]=np.repeat(o,2,1); Image.fromarray(PAL[full].astype('u1')).save('build/fli.png')
