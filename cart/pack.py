#!/usr/bin/env python3
"""Assembles the parts and packs them into an EasyFlash .crt, plus one
test .prg per part. To add a part: write name.asm and add it to PARTS."""
import subprocess,struct,os,sys
from lz import pack as lz
os.chdir(os.path.dirname(os.path.abspath(__file__))); os.makedirs('build',exist_ok=True)
G='../build/'
# name, [(file, target address, max length)] besides the code at $2800
PARTS=[('ball',[(G+'bank0.bin',0x4000,0x3c00),(G+'bank1.bin',0xc000,0x3c00)]),
       ('logo',[('build/logo_vic.bin',0x4000,0x4000),('build/logo_tab.bin',0x8000,0x2400)]),
       ('grid',[('build/grid_vic.bin',0x4000,0x4000),('build/scroll.bin',0x8000,0x2000)]),
       ('fli',[('build/fli_vic.bin',0x4000,0x4000),('build/fli_src.bin',0x8000,0x2400)]),
       ('roto',[]),
       ('trail',[('build/trail_vic.bin',0x4000,0x4000),('build/trail_tab.bin',0x9400,0xf00)]),
       ('finale',[('build/finale_vic.bin',0x4000,0x4000),('build/finale_stars.bin',0x8000,0x4d00)])]
# PSID files that load at $1000 with init $1000 and play $1003, and who uses them
TUNES=['tunes/tribute_to_mon.sid']      # e.g. add '../music.sid', the Toccata
TUNE_OF={'ball':0,'logo':0,'grid':0,'fli':0,'roto':0,'trail':0,'finale':0}
CART_ONLY={'grid','roto','trail','finale'}                      # no test .prg: they stream from the cartridge or are too big
OUT='lunarjetman.crt'
def acme(src,out,*d):
    subprocess.run(['acme','-f','plain','-o',out,*['-D'+x for x in d],src],check=True)
    return open(out,'rb').read()
def logo_data():
    from PIL import Image
    import numpy as np, math
    a=np.asarray(Image.open('logo/logo.png')); assert a.shape==(48,152)
    # canvas pixel x (multicolour) = logo pixel x-LEFT
    LEFT=60; c=np.zeros((48,300),int); c[:,LEFT:LEFT+152]=a
    byte=lambda y,x:int(c[y,LEFT+x]<<6|c[y,LEFT+x+1]<<4|c[y,LEFT+x+2]<<2|c[y,LEFT+x+3])
    v=bytearray(0x4000); v[:0x400]=b'\xff'*0x400
    v[9*40:15*40]=bytes(range(240))
    for k in range(7):                  # charset k: logo at -18+8k pixels
        for ch in range(240):
            for y in range(8): v[0x800+k*0x800+ch*8+y]=byte(ch//40*8+y,ch%40*4+9-4*k)
    t=bytearray(0x2400)                 # [byte][line][position]
    for y in range(48):
        for i in range(28):
            for b in range(3):
                t[b*1536+y*32+i]=byte(y,b*4-i)
                t[(b+3)*1536+y*32+i]=byte(y,169+b*4-i)
    open('build/logo_vic.bin','wb').write(v); open('build/logo_tab.bin','wb').write(t)
    sine=lambda a,n:bytes(round(a/2+a/2*math.sin(2*math.pi*n*i/256)) for i in range(256))
    open('build/lsine.bin','wb').write(sine(21,1)+sine(6,1))
logo_data()
pad=lambda b,n=256:b+bytes(-len(b)%n)
opts=sys.argv[1:]                       # e.g. SHOW=2 LSHOW=8

rom=bytearray(b'\xff'*0x4000)           # bank 0: core, music, boot code
def put(data):
    """append page aligned data from bank 1 on; returns (bank, page, pages)"""
    data=pad(data); o=len(rom); rom.extend(data)
    return o>>14,0x80+(o>>8&0x3f),len(data)>>8
def grid_data():
    import numpy as np
    if not os.path.exists('build/grid.npz') or os.path.getmtime('build/grid.npz')<os.path.getmtime('grid/sim.py'):
        subprocess.run([sys.executable,'grid/sim.py','build/grid.npz'],check=True)
    g=np.load('build/grid.npz'); B,C,P,R=(g[k].astype(int) for k in ('bitmap','colour','sprite','regs')); n=len(B)
    ra=[0xd000+i for i in range(10)]+[0xd010]
    mem=np.concatenate([R,P,B],1); adr=np.array(ra+[0x4400+i for i in range(320)]+[0x6000+i for i in range(8000)])
    half=len(ra)+320+13*320             # the upper half goes first, ahead of the raster beam
    def code(new,old,adr,cuts):
        o=bytearray(); cyc=0; a=None
        for lo,hi in zip(cuts,cuts[1:]):
            by={}
            for i in np.nonzero(new[lo:hi]!=old[lo:hi])[0]+lo: by.setdefault(int(new[i]),[]).append(int(adr[i]))
            for v in sorted(by,key=lambda v:v!=a):
                if v!=a: o+=bytes([0xa9,v]); cyc+=2; a=v
                for x in by[v]: o+=bytes([0x8d,x&255,x>>8]); cyc+=4
        return bytes(o)+b'\x60',cyc
    tab=bytearray(); worst=0; size=0
    for f in range(1,n+1):
        a,ca=code(mem[f%n],mem[f-1],adr,[0,half,mem.shape[1]]); c,cc=code(C[f%n],C[f-1],np.arange(0x4000,0x4000+1000),[0,1000])
        d=a+c; worst=max(worst,ca+cc); size+=len(d)
        if len(rom)%0x4000+len(d)>0x4000: rom.extend(b'\xff'*(-len(rom)%0x4000))
        p=0x8000+len(rom)%0x4000; tab+=bytes([len(rom)>>14,p&255,p>>8,(p+len(a))&255,(p+len(a))>>8]); rom.extend(d)
    rom.extend(b'\xff'*(-len(rom)%256))
    v=bytearray(0x4000); v[0x3f8:0x3fd]=bytes(range(0x10,0x15)); v[0x400:0x540]=bytes(P[0].tolist()); v[0x2000:0x2000+8000]=bytes(B[0].tolist())
    w=lambda f,d:open('build/'+f,'wb').write(d)
    w('grid_vic.bin',v); w('grid_tab.bin',tab); w('grid_regs.bin',bytes(R[0].tolist())); w('grid_base.bin',bytes((C[0]>>4).tolist()))
    open('build/grid.inc','w').write(f'FRAMES = {n}\n')
    print(f'grid stream: {n} frames, {size>>10} KB, at most {worst} cycles per frame')
grid_data()
def roto_data():
    src=['roto/render.py','fli/convert.py','fli/valley.png','logo/logo.png']
    if not os.path.exists('build/roto_frames.bin') or os.path.getmtime('build/roto_frames.bin')<max(map(os.path.getmtime,src)):
        subprocess.run([sys.executable,src[0]],check=True)
    d=open('build/roto_frames.bin','rb').read(); n=len(d)//1000; assert n<256
    rom.extend(b'\xff'*(-len(rom)%0x4000))                          # 16 frames per bank, 1 KB apart
    open('build/roto.inc','w').write(f'FRAMES = {n}\nBANK = {len(rom)>>14}\n')
    for i in range(n): rom.extend(d[i*1000:i*1000+1000]+b'\xff'*24)
roto_data()
def chunk(d):
    """append a piece that must not cross a bank; returns (bank, address)"""
    if len(rom)%0x4000+len(d)>0x4000: rom.extend(b'\xff'*(-len(rom)%0x4000))
    o=len(rom); rom.extend(d); return o>>14,0x8000+o%0x4000
def trail_data():
    from trail.build import make
    make(chunk); rom.extend(b'\xff'*(-len(rom)%256))
trail_data()
from finale.build import make as finale_data
finale_data()
def scroll_data():
    from font import columns
    c=columns(open('scroll.txt').read().strip()); assert len(c)+20<=0x2000,'scroll.txt is too long'
    # the room stays until the text has left the wall, padded to the 64 frames the core counts in
    c+=[0]*20; t=-(-len(c)*4//64)+1; c+=[0]*(t*16+16-len(c))
    open('build/scroll.bin','wb').write(bytes(c+[255]))             # 255 = start again
    if not any(o.startswith('GSHOW=') for o in opts): opts.append(f'GSHOW={t}')
scroll_data()
def fli_data():
    subprocess.run([sys.executable,'fli/convert.py'],check=True)
    # reveal: three waves of brightness run down the picture, half a character row per frame
    G=4; ops=[(t-k*G,h,k) for t in range(25+2*G) for k in range(3) if 0<=t-k*G<25 for h in (0,1)]
    b=lambda n,v:n+' !byte '+','.join(map(str,v))+'\n'
    L=[[0,11,9,6,6,11,6,8,9,0,9,0,11,12,6,12],[0,15,2,14,4,11,6,15,9,9,2,11,11,5,6,12],list(range(16))]
    s=f'NOPS = {len(ops)}\n'+b('oplo',[(r*40+3)&255 for r,h,k in ops])+b('ophi',[(r*40+3>>8)+h*16 for r,h,k in ops])+b('oplev',[k for r,h,k in ops])
    s+='!align 255,0\nfade\n'+''.join(b('',[f[v>>4]<<4|f[v&15] for v in range(256)]) for f in L)
    s+='t18\n'+b('',[((l-51)%8)<<4|8 for l in range(52,248)])+'!align 255,0\nt11\n'+b('',[0x38|l%8 for l in range(52,248)])
    open('build/fli.inc','w').write(s)
fli_data()
def check(blocks,name):
    used={0x07:'buffer'}; used.update({p:'core' for p in range(8,16)}); used[0xff]='vectors'
    if name!='music': used.update({p:'music' for p in range(0x10,0x28)})
    for data,adr in blocks:
        assert adr&255==0
        for p in range(adr>>8,(adr+len(pad(data)))>>8):
            assert p not in used and p<256,f'{name}: ${p:02x}00 already taken by {used.get(p)}'
            used[p]=name
def tune(f):
    d=open(f,'rb').read(); w=lambda o:d[o]<<8|d[o+1]
    o,load=w(6),w(8)
    if not load: load=d[o]|d[o+1]<<8; o+=2
    assert (load,w(10),w(12))==(0x1000,0x1000,0x1003),f+' must load at $1000 and play at $1003'
    m=d[o:]; assert len(m)<=0x1800
    n=m.count(b'\x8d\x18\xd4'); assert n and not any(bytes([op,0x18,0xd4]) in m for op in (0x8e,0x8c,0x9d,0x99)),f+': sets the volume in an unknown way'
    return m.replace(b'\x8d\x18\xd4',b'\x8d\xee\x00')     # sta $d418 -> sta VOLREG, core.asm does the fades
tunes=[tune(f) for f in TUNES]; music=tunes[0]; check([(music,0x1000)],'music')
m=lz(pad(music)); rom[0x800:0x800+len(m)]=m
lst=[]; blocksof={}
for name,extra in PARTS:
    code=acme(name+'.asm',f'build/{name}.bin',*opts)
    blocks=[(code,0x2800)]+[(open(f,'rb').read()[:n],a) for f,a,n in extra]
    check(blocks,name); blocksof[name]=blocks
    lst.append((name,[(*put(z)[:2],a>>8) for d,a in blocks for z in [lz(pad(d))]]))
tuneblk=[(0,0x88,0x10)]+[(*put(lz(pad(m)))[:2],0x10) for m in tunes[1:]]
used=len(rom)
def direc(l):
    n=[x for x,_ in l]
    s=f'NPARTS = {len(l)}\npartlo !byte '+','.join('<blk'+x for x in n)+'\nparthi !byte '+','.join('>blk'+x for x in n)+'\n'
    s+='parttune !byte '+','.join(str(TUNE_OF[x]) for x in n)+'\n'
    s+='tunelo !byte '+','.join(f'<blktune{i}' for i in range(len(tunes)))+'\ntunehi !byte '+','.join(f'>blktune{i}' for i in range(len(tunes)))+'\n'
    for x,b in l+[(f'tune{i}',[t]) for i,t in enumerate(tuneblk)]:
        s+=f'blk{x} !byte '+', '.join([','.join(map(str,e)) for e in b]+['0,0,0'])+'\n'
    open('build/dir.inc','w').write(s)
direc(lst); core=acme('core.asm','build/core.bin','CART=1')
assert len(core)<=0x400,len(core)
rom[:len(core)]=core
subprocess.run(['acme','boot.asm'],check=True)
rom[0x3f00:0x4000]=open('build/boot.bin','rb').read()

rom=pad(bytes(rom),0x4000); banks=len(rom)>>14; assert banks<=64
crt=b'C64 CARTRIDGE   '+struct.pack('>IHHBB6x',0x40,0x100,32,1,0)+b'LUNARJETMAN'.ljust(32,b'\0')
for b in range(banks):
    for h in (0,1):
        o=b*0x4000+h*0x2000
        crt+=b'CHIP'+struct.pack('>IHHHH',0x2010,2,b,0xa000 if h else 0x8000,0x2000)+rom[o:o+0x2000]
open(OUT,'wb').write(crt)
print(f'{OUT}: {banks} of 64 banks ({(64*0x4000-used)>>10} KB free), core {len(core)} bytes')
for name,b in lst: print(f'  {name}: from bank {b[0][0]}')

# single part test programs
for name,_ in PARTS:
    if name in CART_ONLY: continue
    direc([(name,[])]); c=acme('core.asm','build/core_prg.bin','CART=0'); subprocess.run(['acme','stub.asm'],check=True)
    m=bytearray(0x10000); st=open('build/stub.bin','rb').read(); m[0x801:0x801+len(st)]=st
    m[0x1000:0x1000+len(tunes[TUNE_OF[name]])]=tunes[TUNE_OF[name]]
    for d,a in blocksof[name]:
        if a>=0xc000: a-=0x4000
        assert a+len(d)<=0xbc00 and not any(m[max(a,0x4000):a+len(d)]),'does not fit in a test .prg'
        m[a:a+len(d)]=d
    m[0xbc00:0xbc00+len(c)]=c
    open(f'build/{name}.prg','wb').write(b'\x01\x08'+m[0x801:0xc000])
direc(lst)
