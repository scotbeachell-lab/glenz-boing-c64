#!/usr/bin/env python3
"""import.py <result.json> <dither> <logo.png>: converter result -> 4 colour
indexed picture, 152x48 multicolour pixels, index = bit pair."""
import json,sys,numpy as np
from PIL import Image
r=json.load(open(sys.argv[1]))[sys.argv[2]]
CODE={0:0,14:1,6:2,1:3}               # C64 colour -> bit pair
o=np.zeros((48,160),np.uint8); hires=0
for cell in range(240):
    a=r['colorRam'][cell]; g=r['charset'][r['screen'][cell]*8:][:8]; cx,cy=cell%40*4,cell//40*8
    fg=a&7
    for y in range(8):
        for x in range(4):
            p=g[y]>>6-2*x&3
            if a&8: p=CODE.get((0,14,6,fg)[p],0)
            else:                   # hires cell: join pixel pairs
                hires+=p in(1,2); p=CODE.get(fg,0) if p==3 or p==1+(y&1) else 0
            o[cy+y,cx+x]=p
print('dither',sys.argv[2],'chars',r['characterCount'],'half pixels rounded',hires,'pixels per code',np.bincount(o.ravel(),minlength=4))
im=Image.fromarray(o[:,:152],'P'); im.putpalette([0,0,0,112,109,235,46,44,155,255,255,255]); im.save(sys.argv[3])
