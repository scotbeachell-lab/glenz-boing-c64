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

# ---- LUNARJETMAN logo ---------------------------------------------------
# 280x48 hires (35x6 chars), drawn as 140x48 multicolour pixels.
# 1 = $d022, 2 = $d023, 3 = colour RAM
LW,LH=140,48
def logo():
    w,h,t=20,46,6                       # letter size and stroke width
    R=lambda x0,y0,x1,y1:[(x0,y0),(x1,y0),(x1,y1),(x0,y1)]
    c=4                                 # cut corners
    bowl=[(0,h-9),(w,h-9),(w,h-c),(w-c,h),(c,h),(0,h-c)]
    roof=[(c,0),(w-c,0),(w,c),(w,9),(0,9),(0,c)]
    G={
     'L':[R(0,0,t,h),R(0,h-9,w,h)],
     'U':[R(0,0,t,h-c),R(w-t,0,w,h-c),bowl],
     'N':[R(0,0,t,h),R(w-t,0,w,h),[(4,0),(t,0),(w-4,h),(w-t,h),(4,18)]],
     'A':[R(0,c,t,h),R(w-t,c,w,h),roof,R(0,24,w,32)],
     'R':[R(0,0,t,h),[(0,0),(w-c,0),(w,c),(w,9),(0,9)],R(w-t,c,w,24),[(0,20),(w,20),(w,24),(w-c,29),(0,29)],[(6,28),(13,28),(w,h),(w-7,h)]],
     'J':[R(w-t,0,w,h-c),R(6,0,w,9),bowl,R(0,h-16,t,h-c)],
     'E':[R(0,0,t,h),R(0,0,w,9),R(0,19,w-4,28),R(0,h-9,w,h)],
     'T':[R(0,0,w,9),R(6,0,14,h)],
     'M':[R(0,0,t,h),R(w-t,0,w,h),[(2,0),(6,0),(10,10),(14,0),(18,0),(12,28),(8,28)]],
    }
    k=4; im=Image.new('L',(LW*2*k,LH*k)); d=ImageDraw.Draw(im)
    for i,ch in enumerate('LUNARJETMAN'):
        x=8+i*24
        for p in G[ch]: d.polygon([((x+a)*k,(1+b)*k-1) for a,b in p],fill=255)
    m=np.asarray(im.resize((LW,LH),Image.BOX))>127
    # chrome: dark->white down to the horizon, then dark->light again
    bay=np.array([[0,8,2,10],[12,4,14,6],[3,11,1,9],[15,7,13,5]])/16
    o=np.zeros((LH,LW),int)
    for y in range(LH):
        v=y/27*2.3 if y<28 else (y-28)/20*1.6
        for x in range(LW):
            if m[y,x]: o[y,x]=(2,1,3)[min(2,int(v+bay[y%4,x%4]*.98))]
    edge=m.copy(); edge[1:]&=~m[:-1]        # bright top edge
    o[edge]=3
    return o

def logo_chars(o):
    """240 chars, row by row over the full 40 columns, logo at column 0"""
    f=np.zeros((48,160),int); f[:,:LW]=o; b=bytearray()
    for cy in range(6):
        for cx in range(40):
            for y in range(8):
                v=0
                for p in f[cy*8+y,cx*4:cx*4+4]: v=v<<2|int(p)
                b.append(v)
    return bytes(b)

if __name__=='__main__':
    os.makedirs('build',exist_ok=True)
    fr=[compose(f,(3,1,2,0,2)) for f in range(FRAMES)]
    m=fr[0][1]
    shadow=sprites(np.repeat(m,2,axis=1),1)
    for b in range(2):
        d=bytearray(0x4000)     # screens and charset stay blank: black background
        for s in range(4):
            d[s*0x400+0x3fc:s*0x400+0x400]=bytes(0xe0+s*4+c for c in range(4))
        for f in range(8): d[0x1800+f*0x400:0x1c00+f*0x400]=sprites(fr[b*8+f][0],2)
        d[0x3800:0x3c00]=shadow
        open(f'build/bank{b}.bin','wb').write(d)
    # 64-frame parabolic bounce, t=0 is floor contact
    open('build/ytab.bin','wb').write(bytes(round(152-96*(1-((t-32)/32)**2)) for t in range(64)))
    # strip the PSID header (and embedded load address) off the music
    sid=open('music.sid','rb').read(); o=sid[6]<<8|sid[7]; load=sid[8]<<8|sid[9]
    if not load: load=sid[o]|sid[o+1]<<8; o+=2
    assert (load,sid[10]<<8|sid[11],sid[12]<<8|sid[13])==(0x1000,0x1000,0x1003),'tune must load at $1000, play at $1003'
    open('build/music.bin','wb').write(sid[o:])
    open('build/logo.bin','wb').write(logo_chars(logo()))
    # tech-tech: two sines, sum 0..39 pixels
    sine=lambda a,n:bytes(round(a/2+a/2*math.sin(2*math.pi*n*i/256)) for i in range(256))
    open('build/sines.bin','wb').write(sine(27,1)+sine(12,1))
