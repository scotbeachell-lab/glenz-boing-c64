#!/usr/bin/env python3
"""Simulates the grid room: a ball bouncing in a box whose floor and walls are
elastic membranes. Writes build/grid.npz: for every frame of a seamless loop
the bitmap, colours, sprite shapes and sprite registers."""
import numpy as np, math, os, sys
from multiprocessing import Pool
N=320                                   # frames per loop (50 per second)
BOUNCES,XTRIPS,ZTRIPS=6,2,1             # per loop
# room: x -W..W, y 0..2, z 0..Z, seen through the open front
W,HH,Z,D,F=1.6,1.92,1.64,2.2,192.    # back wall: exactly 20x12 character cells from (80,40)
R=.21                                   # ball radius
SUB=3                                   # mesh points per grid cell
LX,LY,LZ=10,6,6                         # grid cells
RED,WHITE,LIT=2,1,10
def proj(x,y,z):
    s=F/(D+z); return 160+x*s, 88-(y-HH/2)*s

def hop(t,T,Tc):
    """height over a trampoline: free flight, then half a sine below zero.
    Returned in units of the flight height"""
    t%=T; Tf=T-Tc
    if t<Tf: u=t/Tf; return 4*u*(1-u)
    return -4*Tc/(Tf*math.pi)*math.sin(math.pi*(t-Tf)/Tc)
def slide(t,T,Tc,A):
    """back and forth between -A and A, dipping into the walls"""
    h=T/2; t%=T; s=1 if t<h else -1; t%=h; v=2*A/(h-Tc)
    return s*(-A+v*t) if t<h-Tc else s*(A+v*Tc/math.pi*math.sin(math.pi*(t-h+Tc)/Tc))
def ball(t):
    y=R+1.12*hop(t+17,N/BOUNCES,15)
    x=slide(t+40,N/XTRIPS,15,W-R)
    z=.93+slide(t+90,N/ZTRIPS,15,.49)
    return x,y,z

class Face:
    """membrane with points p(u,v), dented by d along the outward normal"""
    def __init__(s,o,eu,ev,n,cu,cv):
        s.o,s.eu,s.ev,s.n=(np.array(a,float) for a in (o,eu,ev,n)); s.cu,s.cv=cu,cv
        s.nu,s.nv=cu*SUB+1,cv*SUB+1
        u,v=np.meshgrid(np.linspace(0,1,s.nu),np.linspace(0,1,s.nv),indexing='ij')
        s.p=s.o+u[...,None]*s.eu+v[...,None]*s.ev
        s.d=np.zeros((s.nu,s.nv)); s.v=s.d.copy()
        s.hu,s.hv=np.linalg.norm(s.eu)/(s.nu-1),np.linalg.norm(s.ev)/(s.nv-1)
    def step(s,b,dt):
        d=s.d; l=np.zeros_like(d)
        l[1:-1,1:-1]=(d[2:,1:-1]+d[:-2,1:-1]-2*d[1:-1,1:-1])/s.hu**2+(d[1:-1,2:]+d[1:-1,:-2]-2*d[1:-1,1:-1])/s.hv**2
        s.v+=dt*(.024*l-.010*d-.060*s.v); d=d+dt*s.v
        # the ball pushes the membrane out
        q=s.p-b; h=q@s.n; r2=(q**2).sum(-1)-h**2; rr=(R*1.5)**2
        need=np.where(r2<rr,np.sqrt(np.maximum(rr-r2,0))-R*.42-h,-9)
        need[[0,-1]]=-9; need[:,[0,-1]]=-9
        hit=need>d; s.v=np.where(hit,(need-s.d)/dt*.5,s.v); d=np.where(hit,need,d)
        s.d=d
def faces():
    return [Face((-W,0,0),(2*W,0,0),(0,0,Z),(0,-1,0),LX,LZ),        # floor
            Face((-W,0,0),(0,HH,0),(0,0,Z),(-1,0,0),LY,LZ),         # left
            Face((W,0,0),(0,HH,0),(0,0,Z),(1,0,0),LY,LZ),           # right
            Face((-W,0,Z),(2*W,0,0),(0,HH,0),(0,0,1),20,12),        # back, stays flat
            Face((-W,HH,0),(2*W,0,0),(0,0,Z),(0,1,0),LX,LZ)]        # ceiling
def simulate():
    fs=faces(); out=[]; S=4
    for i in range(3*N):
        if i>=2*N: out.append([f.d.copy() for f in fs])
        for k in range(1,S+1): 
            b=np.array(ball(i+k/S))
            for f in fs:
                if f.cu!=20: f.step(b,1/S)
    return out

def line(bm,x0,y0,x1,y1):
    n=max(abs(x1-x0),abs(y1-y0))
    for i in range(n+1):
        x=x0+((x1-x0)*i*2+n)//(2*n) if n else x0; y=y0+((y1-y0)*i*2+n)//(2*n) if n else y0
        if 0<=x<320 and 0<=y<200: bm[y,x]=1
def shape(a,b):
    """(n,2) sprite rows -> bytes"""
def draw(arg):
    i,ds=arg; fs=faces(); bm=np.zeros((200,320),np.uint8)
    glow=np.zeros((25,40)); near=np.full((25,40),9.)
    for f,d in zip(fs,ds):
        d=np.sign(d)*np.maximum(np.abs(d)-.006,0)               # ignore the faintest ripples
        p=f.p+d[...,None]*f.n; sx,sy=proj(p[...,0],p[...,1],p[...,2])
        ix,iy=np.rint(sx).astype(int),np.rint(sy).astype(int)
        for a in range(f.nu):
            for b in range(f.nv):
                e=[]
                if a%SUB==0 and b+1<f.nv: e.append((a,b+1))
                if b%SUB==0 and a+1<f.nu: e.append((a+1,b))
                for c in e:
                    line(bm,ix[a,b],iy[a,b],ix[c],iy[c])
                    for q in ((a,b),c):
                        cx,cy=min(max(ix[q],0),319)//8,min(max(iy[q],0),199)//8
                        glow[cy,cx]=max(glow[cy,cx],abs(d[q])); near[cy,cx]=min(near[cy,cx],f.p[q][2])
    # cells crossed by a line but holding no mesh point: take the neighbours
    for _ in range(3):
        m=near>8; pn=np.pad(near,1,constant_values=9.); pg=np.pad(glow,1)
        st=np.stack([pn[1:-1,:-2],pn[1:-1,2:],pn[:-2,1:-1],pn[2:,1:-1]]); near=np.where(m,st.min(0),near)
        sg=np.stack([pg[1:-1,:-2],pg[1:-1,2:],pg[:-2,1:-1],pg[2:,1:-1]]); glow=np.where(m,sg.max(0)*.7,glow)
    WALL=(slice(5,17),slice(10,30))         # the scroller owns these colours
    col=np.where(near<.55,14,np.where(near<1.1,4,6)); col=np.where(glow>.04,14,col); col=np.where(glow>.10,3,col); col=np.where(glow>.2,1,col)
    cells=bm.reshape(25,8,40,8).transpose(0,2,1,3); bits=np.packbits(cells,axis=3)[...,0]   # 25,40,8
    col[WALL]=6
    # ---- ball: 2x2 multicolour sprites
    x,y,z=ball(i); px,py=proj(x,y,z); s=F*R/(D+z)
    dip=max(0,R-y); q=1-min(.22,dip*.5); rx,ry=s/.936/q**.5,s*q
    ox,oy=int(round(px-24)),int(round(py-21))
    K=4; gx=(np.arange(24*K)+.5)/K*2-(px-ox); gy=(np.arange(42*K)+.5)/K-(py-oy)
    X,Y=np.meshgrid(gx/rx,gy/ry); r2=X*X+Y*Y; ins=r2<1; ZZ=np.sqrt(np.maximum(1-r2,0))
    t=math.radians(17); U=X*math.cos(t)+Y*math.sin(t); V=-X*math.sin(t)+Y*math.cos(t)
    lon=np.arctan2(U,ZZ)+math.radians(95)*x; lat=np.arcsin(np.clip(V,-1,1))
    red=(np.floor(lon/(math.pi/4)).astype(int)+np.floor(lat/(math.pi/4)).astype(int))&1
    lit=(-X*.5-Y*.6+ZZ*.62)>.80
    c=np.where(red==1,np.where(lit,3,1),2)              # 01 red, 10 white, 11 light red
    votes=np.stack([((c==k)&ins).reshape(42,K,24,K).sum((1,3)) for k in (1,2,3)])
    cov=ins.reshape(42,K,24,K).sum((1,3)); code=np.where(cov>K*K/2,votes.argmax(0)+1,0)
    spr=np.zeros(320,np.uint8)
    w=(code.reshape(42,6,4)*np.array([64,16,4,1])).sum(2).astype(np.uint8)
    for n in range(4): spr[n*64:n*64+63]=w[n//2*21:n//2*21+21,n%2*3:n%2*3+3].ravel()
    # ---- shadow on the (dented) floor: one X-expanded sprite
    fl=fs[0]; dd=ds[0]; u=(x+W)/(2*W)*(fl.nu-1); v=z/Z*(fl.nv-1); ui,vi=min(int(u),fl.nu-2),min(int(v),fl.nv-2); fu,fv=u-ui,v-vi
    dep=(dd[ui,vi]*(1-fu)+dd[ui+1,vi]*fu)*(1-fv)+(dd[ui,vi+1]*(1-fu)+dd[ui+1,vi+1]*fu)*fv
    hx,hy=proj(x,-dep,z); wid=s/.936*(1.05-.22*max(0,y-R)); hei=wid*.30
    qx,qy=int(round(hx-24)),int(round(hy-10))
    gx=(np.arange(24)+.5)*2-(hx-qx); gy=np.arange(21)+.5-(hy-qy); X,Y=np.meshgrid(gx/wid,gy/hei)
    spr[256:319]=np.packbits(X*X+Y*Y<1,axis=1).ravel()
    pos=[(ox+24,oy+50),(ox+48,oy+50),(ox+24,oy+71),(ox+48,oy+71),(qx+24,qy+50)]
    regs=np.zeros(11,np.uint8); 
    for n,(a,b) in enumerate(pos):
        assert 0<=a<512 and 0<b<256,(i,n,a,b)
        regs[n*2]=a&255; regs[n*2+1]=b; regs[10]|=(a>>8)<<n
    return bits.reshape(-1).copy(),(col*16).astype(np.uint8).ravel(),spr,regs
def run(out):
    ds=simulate()
    with Pool() as p: r=p.map(draw,list(enumerate(ds)),chunksize=8)
    np.savez_compressed(out,bitmap=np.array([a[0] for a in r]),colour=np.array([a[1] for a in r]),sprite=np.array([a[2] for a in r]),regs=np.array([a[3] for a in r]))
if __name__=='__main__': run(sys.argv[1])
