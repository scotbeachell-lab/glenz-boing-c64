#!/usr/bin/env python3
"""thumb.py capture-folder out.png : 1280x720 YouTube thumbnail (run in cart/)"""
import sys,numpy as np
from PIL import Image
sys.path.insert(0,'.')
from finale.build import big,small
V,out=sys.argv[1:3]; F=np.memmap(V+'/frames.bin',np.uint8,'r').reshape(-1,272,384); P=np.load(V+'/palette.npy')
a=np.array(F[4500][35:235,32:352]); a[:66,150:]=0; a[:40,50:80]=0             # the title goes where the planets are
r=np.random.default_rng(5)
for _ in range(45): a[r.integers(0,64),r.integers(0,320)]=r.choice([1,14,3,6])
top=5; h=169; im=P[a[top+np.arange(720)*h//720][:,np.arange(1280)//4]].copy()
def mask(t,f,kx,ky):
    m=np.concatenate([np.zeros((16 if f is big else 8,8),int) if c==' ' else f(c) for c in t],1); y,x=np.nonzero(m); m=m[y.min():y.max()+1,x.min():x.max()+1]; return np.kron(m,np.ones((ky,kx),int)).astype(bool)
def grow(m,n):
    o=np.pad(m,n); s=o.copy()
    for d in range(1,n+1):
        for ax in (0,1): s|=np.roll(o,d,ax)|np.roll(o,-d,ax)
    o=s.copy()
    for d in range(1,n+1): s|=np.roll(o,d,0)|np.roll(o,-d,0)
    return s
def put(m,y,cols,n,shadow=0):
    H,W=m.shape; x=(1280-W)//2; g=grow(m,n)
    for dy in range(0,shadow+1,2): im[y-n+dy:y-n+dy+g.shape[0],x-n:x-n+g.shape[1]][g]=0
    for i in range(H): im[y+i,x:x+W][m[i]]=P[cols[i*len(cols)//H]]
def title(t):
    o=[]
    for c in t:
        if c==' ': o.append(np.zeros((202,44),bool)); continue
        m=mask(c,big,9,14); m=np.pad(m,((0,196-m.shape[0]),(0,0))); g=m.copy()
        for d in range(1,8): g[:,d:]|=m[:,:-d]          # thicker upright strokes only
        g=np.pad(g,((3,3),(0,0))); g[3:]|=g[:-3].copy(); o+=[np.pad(g,((0,0),(0,7))),np.zeros((202,15),bool)]
    return np.concatenate(o[:-1],1)
put(title('C64 DEMO'),26,[1,1,1,7,7,7,7],12,10)
im[262:332]=P[6]; im[262:266]=P[14]; im[328:332]=P[14]
put(mask('7 PARTS - 1 MHZ - 64 KB',small,6,6),276,[1],0)
Image.fromarray(im).save(out)
