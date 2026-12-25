#!/usr/bin/env python3
"""Draws the full colour LUNARJETMAN artwork (304x48) for the converter.
Letters are polygons snapped to double width pixels; shading comes from a height map."""
import numpy as np, sys
from PIL import Image, ImageDraw, ImageFilter
W,H,K=304,48,8
def mask():
    w,h,t=22,43,8
    c=4
    R=lambda x0,y0,x1,y1:[(x0,y0),(x1,y0),(x1,y1),(x0,y1)]
    bowl=[(0,h-9),(w,h-9),(w,h-c),(w-c,h),(c,h),(0,h-c)]
    roof=[(c,0),(w-c,0),(w,c),(w,9),(0,9),(0,c)]
    G={'L':[R(0,0,t,h),R(0,h-9,w,h)],
     'U':[R(0,0,t,h-c),R(w-t,0,w,h-c),bowl],
     'N':[R(0,0,6,h),R(w-6,0,w,h),[(4,2),(6,2),(17,27),(17,41),(15,41),(4,16)]],
     'A':[R(0,c,t,h),R(w-t,c,w,h),roof,R(0,21,w,29)],
     'R':[R(0,0,t,h),[(0,0),(w-c,0),(w,c),(w,9),(0,9)],R(w-t,c,w,20),[(0,17),(w,17),(w,20),(w-c,25.5),(0,25.5)],[(8,24),(14,24),(w,h),(w-8,h)]],
     'J':[R(w-t,0,w,h-c),R(7,0,w,9),bowl,R(0,h-15,t,h-c)],
     'E':[R(0,0,t,h),R(0,0,w,9),R(0,16.5,w-3.5,24.5),R(0,h-9,w,h)],
     'T':[R(0,0,w,9),R(w/2-t/2,0,w/2+t/2,h)],
     'M':[R(0,0,6,h),R(w-6,0,w,h),[(0,0),(6,0),(w/2,13),(w-6,0),(w,0),(w/2+1,30),(w/2-1,30)]]}
    im=Image.new('L',(W*K,H*K)); d=ImageDraw.Draw(im)
    for i,ch in enumerate('LUNARJETMAN'):
        for p in G[ch]: d.polygon([((2*round(i*13.95)+a)*K,(1+b)*K) for a,b in p],fill=255)
    return im
def art():
    m=mask(); a=np.asarray(m)/255.
    # height map: rounded bevel about 3 pixels wide
    hgt=a.copy()
    for r in (5,10,15): hgt+=np.asarray(m.filter(ImageFilter.GaussianBlur(r)))/255.*a
    gy,gx=np.gradient(np.asarray(Image.fromarray((hgt*60).astype(np.uint8)).filter(ImageFilter.GaussianBlur(5)),float))
    light=np.clip(gx*.55+gy*.83,-3,3)/3          # lit from the top left
    y=np.mgrid[:H*K,:W*K][0]/K
    t=np.clip((y-1)/43,0,1)
    keys=[(0,(70,80,230)),(.22,(112,124,239)),(.40,(190,200,255)),(.50,(255,255,255)),(.515,(35,30,130)),(.62,(46,44,155)),(.80,(112,109,235)),(1,(215,220,255))]
    face=np.stack([np.interp(t,[k for k,_ in keys],[c[j] for _,c in keys]) for j in range(3)],-1)
    L=light[...,None]
    col=np.where(L>0,face+(255-face)*np.clip(L*1.5,0,1),face+(np.array([30,28,120])-face)*np.clip(-L*1.5,0,1))
    # 3D edge towards the lower right
    ext=np.zeros_like(a)
    for s in range(1,3*K+1): ext=np.maximum(ext,np.roll(np.roll(a,s,0),int(s*2/3),1))
    out=np.zeros((H*K,W*K,3)); out[ext>0]=(46,44,155); out[a>.5]=col[a>.5]
    return Image.fromarray(out.astype(np.uint8)).resize((W,H),Image.BOX)
if __name__=='__main__':
    im=art(); im.save(sys.argv[1])
