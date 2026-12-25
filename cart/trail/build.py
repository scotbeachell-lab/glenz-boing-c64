"""Data and generated code of the Trailblazer part, for pack.py"""
import numpy as np
from trail.design import *
def make(put):
    """put(bytes) stores a piece of code inside one cartridge bank, returns (bank, address)"""
    w=lambda n,d:open('build/trail_'+n,'wb').write(bytes(d))
    # ---- graphics: VIC bank $4000
    v=bytearray(0x4000); g,col,stars=sky(); sc=chars(g); seen={bytes(8):0}
    for r in range(10):
        for c in range(40): v[r*40+c]=seen.setdefault(sc[r,c].astype(np.uint8).tobytes(),len(seen))
    assert len(seen)<=256,'sky needs too many characters'
    for k,i in seen.items(): v[0x800+i*8:0x808+i*8]=k
    for i in range(600): v[400+i]=i%240
    views=[chars(view((c-NCAM//2)*CAM)).reshape(-1).astype(int) for c in range(NCAM)]
    adr=np.array([0x5000+(i//1920)*0x800+i%1920 for i in range(4800)])
    for a,x in zip(adr,views[NCAM//2]): v[a-0x4000]=x
    for i,b in enumerate(ball()): v[0x2800+i*256:0x2900+i*256]=sprites(b)
    v[0x3000:0x3040]=shadow(); v[0x3fc]=0xc0
    w('vic.bin',v)
    # ---- one step of the camera: the changed bytes as code
    def delta(a,b):
        o=bytearray(); by={}
        for i in np.nonzero(a!=b)[0]: by.setdefault(int(b[i]),[]).append(int(adr[i]))
        for x,l in by.items():
            o+=bytes([0xa9,x])
            for q in l: o+=bytes([0x8d,q&255,q>>8])
        return bytes(o)+b'\x60',2*len(by)+4*sum(map(len,by.values()))
    size=worst=0; T=[[(0,0)]*NCAM,[(0,0)]*NCAM]
    for c in range(NCAM):
        for k,d in enumerate((1,-1)):
            if 0<=c+d<NCAM: b,cy=delta(views[c],views[c+d]); T[k][c]=put(b); size+=len(b); worst=max(worst,cy)
    print(f'trail: camera steps {size>>10} KB, at most {worst} cycles')
    # ---- the lap
    t,_,_=track(); rn=run(); n=len(rn); assert n<=1024
    tab=bytearray(0xf00)
    for i,(d,c,x,h) in enumerate(rn):
        assert 0<=x+24<256
        tab[i]=round(x); tab[0x400+i]=round(173-h); tab[0x800+i]=d|{0:0,1:4,-1:8}[c]
    for k in range(3): tab[0xc00+k*256:0xd00+k*256]=bytes(t[:,k].tolist())
    w('tab.bin',tab)
    # ---- code
    b=lambda n,x:n+' !byte '+','.join(str(int(q)) for q in x)+'\n'; s=f'NFRAMES = {n}\nCAMMID = {NCAM//2}\n'
    s+=b('skycol',[8|int(x) for x in col.reshape(-1)])
    for k,nm in enumerate(('up','dn')): s+=b(nm+'b',[e[0] for e in T[k]])+b(nm+'l',[e[1]&255 for e in T[k]])+b(nm+'h',[e[1]>>8 for e in T[k]])
    st=stars[:8]; s+=b('starl',[x&255 for x in st])+b('starh',[0xd8+(x>>8) for x in st])
    s+=b('dim1',DIM[1])+b('dim2',DIM[2])+b('drop',[round(150*(1-(i/16)**2)) for i in range(16)])
    s+='fill\n'
    for l in range(LINES):
        if l%8:
            z=depth[l]; d=2 if z>125 else 1 if z>62 else 0
            for k in range(3): s+=f' lda COLS+{(d*3+k)*512+z},x\n sta k{l}+{1+2*k}\n'
    s+=' rts\nkernel\n'; put3=' sta $d021\n stx $d022\n sty $d023\n'
    load=lambda l:f'k{l} lda #0\n ldx #0\n ldy #0\n'
    for r in range(LINES//8):
        s+=f' jsr sync\n lda #{(r//6+2)*2}\n nop\n nop\n sta $d018\n'+load(r*8+1)+' nop\n'*4+put3
        for q in range(2,8): s+=' jsr sync\n'+load(r*8+q)+put3
    s+=' jmp CORE+3\n'
    open('build/trail.inc','w').write(s)
