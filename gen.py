#!/usr/bin/env python3
"""Generates all graphics/tables for the C64 glenz boing ball."""
import numpy as np, math, os
from PIL import Image, ImageDraw
W,H=48,84            # ball in multicolour pixels (96x84 hires)
RX,RY=22.4,41.6      # radii (PAL pixel aspect corrected)
SEG,BANDS,FRAMES=16,8,16
TILT=math.radians(17)
SS=8
PAL=[(0,0,0),(255,255,255),(0x81,0x33,0x38),(0x75,0xce,0xc8),(0x8e,0x3c,0x97),(0x56,0xac,0x4d),(0x2e,0x2c,0x9b),(0xed,0xf1,0x71),(0x8e,0x50,0x29),(0x55,0x38,0),(0xc4,0x6c,0x71),(0x4a,0x4a,0x4a),(0x7b,0x7b,0x7b),(0xa9,0xff,0x9f),(0x70,0x6d,0xeb),(0xb2,0xb2,0xb2)]

def planes(fr):
    """Glenz: draw front-facing red facets to one plane, back-facing to another."""
    rot=fr/FRAMES*2*(2*math.pi/SEG)
    im=[Image.new('L',(W*SS,H*SS)) for _ in range(3)]
    dr=[ImageDraw.Draw(i) for i in im]
    def P(b,s):
        la=math.pi*b/BANDS; lo=2*math.pi*s/SEG+rot
        x=math.sin(la)*math.sin(lo); z=math.sin(la)*math.cos(lo); y=-math.cos(la)
        y,z=y*math.cos(TILT)-z*math.sin(TILT)*-1, z*math.cos(TILT)-y*math.sin(TILT)
        x,y=x*math.cos(TILT)-y*math.sin(TILT), x*math.sin(TILT)+y*math.cos(TILT)
        return x,y,z
    for b in range(BANDS):
        for s in range(SEG):
            q=[P(b,s),P(b,s+1),P(b+1,s+1),P(b+1,s)]
            if b==0: q=q[1:]
            if b==BANDS-1: q=q[:3]
            pts=[((W/2+x*RX)*SS,(H/2+y*RY)*SS) for x,y,z in q]
            a=sum(pts[i][0]*pts[(i+1)%len(pts)][1]-pts[(i+1)%len(pts)][0]*pts[i][1] for i in range(len(pts)))
            dr[2].polygon(pts,fill=255)
            if (b+s)&1: dr[0 if a>0 else 1].polygon(pts,fill=255)
    return [np.asarray(i.resize((W,H),Image.BOX))>127 for i in im]

def compose(fr,mix):
    """mix = (front+back, front only, back only, neither) -> function of dither"""
    f,b,m=planes(fr)
    yy,xx=np.mgrid[:H,:W]; d=(xx+yy)&1
    out=np.zeros((H,W),int)
    for cond,c in ((f&b,mix[0]),(f&~b,mix[1]),(~f&b,mix[2]),(~f&~b,mix[3])):
        c=c if isinstance(c,tuple) else (c,c)
        out=np.where(cond&m,np.where(d,c[1],c[0]),out)
    # glass rim: outline drawn where the clear part of the ball would vanish
    er=m.copy()
    er[1:]&=m[:-1]; er[:-1]&=m[1:]; er[:,1:]&=m[:,:-1]; er[:,:-1]&=m[:,1:]
    er[0]=er[-1]=False
    rim=m&~er&(out==0)
    out[rim]=mix[4]
    return out,m

# ---- C64 export ---------------------------------------------------------
# Multicolour bit-pair = glenz bitplanes: bit0 = front facet, bit1 = back facet
#   00 clear   01 front only   10 back only (and rim)   11 front+back overlap
def sprites(pix,bpp):
    """cut an 84-line picture into 4x4 sprites of 64 bytes"""
    n=24//bpp; o=bytearray()
    for r in range(4):
        for c in range(4):
            for y in range(21):
                v=0
                for p in pix[r*21+y,c*n:c*n+n]: v=v<<bpp|int(p)
                o+=v.to_bytes(3,'big')
            o.append(0)
    return bytes(o)

def background():
    im=Image.new('1',(320,200)); d=ImageDraw.Draw(im)
    L,R,T,B=32,288,8,168
    for x in range(L,R+1,16): d.line([x,T,x,B],fill=1)
    for y in range(T,B+1,16): d.line([L,y,R,y],fill=1)
    for x in range(L,R+1,16): d.line([x,B,round(160+(x-160)*152/128),192],fill=1)
    for y in (173,181,192):
        e=128+24*(y-B)/24; d.line([round(160-e),y,round(160+e),y],fill=1)
    a=np.asarray(im).astype(np.uint8); chars={bytes(8):0}; scr=bytearray()
    for cy in range(25):
        for cx in range(40):
            k=np.packbits(a[cy*8:cy*8+8,cx*8:cx*8+8]).tobytes()
            scr.append(chars.setdefault(k,len(chars)))
    assert len(chars)<=256; print('chars',len(chars))
    return bytes(scr),b''.join(chars).ljust(2048,b'\0')

if __name__=='__main__':
    os.makedirs('build',exist_ok=True)
    scr,chs=background()
    fr=[compose(f,(3,1,2,0,2)) for f in range(FRAMES)]
    m=fr[0][1]
    shadow=sprites(np.repeat(m,2,axis=1),1)
    for b in range(2):
        d=bytearray(0x4000)
        for s in range(4):
            d[s*0x400:s*0x400+1000]=scr
            d[s*0x400+0x3fc:s*0x400+0x400]=bytes(0xe0+s*4+c for c in range(4))
        d[0x1000:0x1800]=chs
        for f in range(8): d[0x1800+f*0x400:0x1c00+f*0x400]=sprites(fr[b*8+f][0],2)
        d[0x3800:0x3c00]=shadow
        open(f'build/bank{b}.bin','wb').write(d)
    # 64-frame parabolic bounce, t=0 is floor contact
    open('build/ytab.bin','wb').write(bytes(round(152-96*(1-((t-32)/32)**2)) for t in range(64)))
