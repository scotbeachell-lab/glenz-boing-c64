"""Lettering, credits and star paths of the finale, for pack.py"""
import numpy as np, math
from font import GLYPH
STARS=44; STEPS=128
# '&' only exists here
G=dict(GLYPH); G['&']='.##..|#..#.|#..#.|.##..|#.#.#|#..#.|.##.#'.split('|')
def small(ch):
    """8x8, strokes 1 pixel wide doubled where there is room"""
    g=G[ch]; w=len(g[0]); a=np.zeros((8,8),int)
    for y in range(7):
        for x in range(w):
            if g[y][x]=='#': a[y,(6-w)//2+x+1:(6-w)//2+x+2+(w<=5)]=1
    return a
def big(ch):
    """16x16: every block of the 5x7 letter is 3x2, corners smoothed"""
    g=G[ch]; w=len(g[0]); b=np.zeros((9,w+2),int)
    for y in range(7):
        for x in range(w): b[y+1,x+1]=g[y][x]=='#'
    hi=np.kron(b,np.ones((2,3),int)).astype(int); o=hi.copy()
    for y in range(1,9):                # round the outer corners, fill the inner ones
        for x in range(1,w+1):
            Y,X=y*2,x*3
            for dy,dx in ((-1,-1),(-1,1),(1,-1),(1,1)):
                if y+dy>8: continue
                n,s,d=b[y+dy,x],b[y,x+dx],b[y+dy,x+dx]; py=Y+(1 if dy>0 else 0); px=X+(2 if dx>0 else 0)
                if b[y,x] and not n and not s and not d: o[py,px]=0
                if not b[y,x] and n and s: o[py,px]=1
    o=o[2:16,3:3+w*3]; W=16 if w>2 else 8; a=np.zeros((16,W),int); x0=(W-o.shape[1])//2; a[1:15,x0:x0+o.shape[1]]=o; return a
def text():
    """-> charset (2048 bytes), map rows of 40 codes, first 25 repeated at the end"""
    chars={bytes(8):0}; rows=[]
    code=lambda c:chars.setdefault(np.packbits(c.astype(np.uint8)).tobytes(),len(chars))
    for l in open('credits.txt').read().split('\n'):
        if l.startswith('#'): continue
        if not l.strip(): rows.append([0]*40); continue
        h=2 if l[0]=='*' else 1; f=big if h==2 else small
        t=l.lstrip('*').strip().upper(); a=np.concatenate([np.zeros((8*h,8),int) if c==' ' else f(c) for c in t],1); n=a.shape[1]//8
        assert n<=40,f'credits.txt: too long: {l}'
        x=(40-n)//2
        for r in range(h): rows.append([0]*x+[code(a[r*8:r*8+8,k*8:k*8+8]) for k in range(n)]+[0]*(40-x-n))
        if h==2: rows.append([0]*40)
        else: rows.append([0]*40)
    rows=[[0]*40]*25+rows
    assert len(chars)<=128,f'credits need too many different characters: {len(chars)} of 128'; print('finale:',len(chars),'characters')
    cs=bytearray(2048)
    for k,i in chars.items(): cs[i*8:i*8+8]=k
    for i in range(64): cs[(192+i)*8+(i>>3)]=0x80>>(i&7); cs[(128+i)*8+(i>>3)]=(0xc0>>(i&7)) if i&7<7 else 3     # far, near
    assert len(rows)+25<=300,'credits.txt is too long'
    return cs,rows
def stars():
    """per star and step: x 0-319, y 0-191"""
    r=np.random.default_rng(12); o=[]
    for i in range(STARS):
        a=2*math.pi*((i*.618034)%1); c,s=math.cos(a),math.sin(a)
        e=min(158/max(abs(c),1e-6),94/max(abs(s),1e-6)); z1=.2+.3*r.random(); off=r.integers(0,STEPS); p=[]
        for k in range(STEPS):
            z=z1+(1-z1)*(1-(k+1)/STEPS); d=e*z1/z; p.append((int(160+c*d),int(96+s*d)))
        p=p[off:]+p[:off]; o.append((p,int(off)))
    return o
COL=[6]*8+[11]*22+[12]*34+[15]*34+[1]*30
NEAR=84                                 # step from which a star is two pixels wide
#                      # brightness along the path
ROWC=[6,6,6,6,14,14,14,3,3,3,1,1,1,1,1,3,3,3,14,14,14,6,6,6,6]    # text colour per screen row
def make():
    cs,rows=text(); st=stars()
    v=bytearray(0x4000); v[0x800:0x1000]=cs; m=bytes(c for r in rows+rows[:25] for c in r); v[0x1000:0x1000+len(m)]=m
    open('build/finale_vic.bin','wb').write(v)
    d=bytearray(0x4800)                 # column, y, x in cell + colour index; two stars to a page
    for i,(p,off) in enumerate(st):
        for k,(x,y) in enumerate(p):
            a=i*128+k; d[a]=x>>3; d[0x1800+a]=y; q=(k+off)%STEPS; d[0x3000+a]=(x&7)|{6:0,11:8,12:16,15:24,1:32}[COL[q]]|(64 if q>=NEAR else 0)
    b=lambda n,x:n+' !byte '+','.join(str(int(q)) for q in x)+'\n'
    s=f'STARS = {STARS}\nROWS = {len(rows)}\n'; open('build/finale_rowc.inc','w').write(b('rowc',ROWC))
    U=range(200); T=bytearray(0x500)     # tables by screen line, see finale.asm
    T[:200]=bytes((u//8*40)&255 for u in U); T[0x100:0x1c8]=bytes((u//8*40)>>8 for u in U)
    T[0x200:0x2c8]=bytes((u&7)<<3 for u in U); T[0x300:0x3c8]=bytes(ROWC[u//8] for u in U)
    T[0x400:0x468]=bytes(q&7|(0x80 if q&64 else 0xc0) for q in range(104)); T[0x480:0x4e8]=bytes([6,11,12,15,1,0,0,0][q>>3&7] for q in range(104))
    d+=T; assert len(d)==0x4d00
    open('build/finale_stars.bin','wb').write(d)
    open('build/finale.inc','w').write(s)
    print(f'finale: {len(rows)} text rows, {len(rows)*8/50:.0f} seconds')
