#!/usr/bin/env python3
"""Track, ball run and artwork of the Trailblazer part (after the 1986 game by
Mr Chip Software). data() returns everything pack.py needs; run directly for a preview."""
import numpy as np, math, os, sys
sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','fli'))
from convert import PAL
TOP=10; LINES=120                       # text row and number of raster lines of the track
H0=6                                    # lines between the horizon and the first one
LANE=54; BOT=H0+LINES                   # lane width in pixels at the bottom line
CAM=4; NCAM=19                          # camera positions, pixels apart at the bottom
GROUND=88                               # lines below the horizon where the ball touches the track
R=18                                    # ball radius
depth=[round(231*H0/(H0+l)) for l in range(LINES)]      # 8 units = one tile
TILE=8
def view(cam):
    """track seen from cam pixels (at the bottom): lane classes 0 edge, 1 middle, 2 centre, 3 space"""
    y=(np.arange(LINES)+H0)[:,None]; x=np.arange(160)*2+1-160
    lane=np.floor((x+cam*y/BOT)/(LANE*y/BOT)+2.5).astype(int)
    v=np.where((lane<0)|(lane>4),3,np.array([0,1,2,1,0])[lane.clip(0,4)]); v[0]=3
    return v
def chars(v):
    """multicolour pixels (rows*8,160) -> bytes (rows,40,8)"""
    b=v.reshape(-1,40,4); b=b[...,0]<<6|b[...,1]<<4|b[...,2]<<2|b[...,3]
    return b.reshape(-1,8,40).transpose(0,2,1)
def track():
    """256 rows of (edge, middle, centre) colours, 0 = hole; lane and jumps of the ball"""
    th=[(6,14),(4,10),(2,7),(5,13),(6,3),(8,7),(11,15),(2,10)]
    t=[]
    for r in range(256):
        a,b=th[r//32]; t.append([a,b,a] if r&1 else [b,a,b])
        if r%16==0: t[-1]=[1,1,1]
    lane=np.zeros(256); jumps=[]
    def gap(r,n,extra=1.6): jumps.append((r-extra,r+n+extra)); t[r:r+n]=[[0,0,0]]*n
    def side(r0,r1,s):                  # holes in the centre, ball passes at one side
        for r in range(r0,r1): t[r][2]=0
        lane[r0-3:r1+2]=s
    def narrow(r0,r1):
        for r in range(r0,r1): t[r][0]=0
    def split(r0,r1):                   # only the centre is left
        for r in range(r0,r1): t[r][0]=t[r][1]=0
    gap(44,2); side(54,64,1); gap(70,2); side(78,86,-1); side(92,102,1); narrow(106,126); gap(114,2)
    gap(130,3); split(138,148); gap(142,1); side(156,164,-1); side(170,178,1); side(184,192,-1); gap(200,3); gap(208,3)
    narrow(214,246); split(224,232); gap(238,2); side(20,27,1); gap(34,1)
    return np.array(t),lane,jumps
def run():
    """one lap: per frame distance, camera position, ball position"""
    t,lane,jumps=track(); L=lambda r:lane[int(math.floor(r))%256]
    out=[]; pos=0; f=0; cam=NCAM//2
    smooth=lambda r:np.mean([L(r+d) for d in np.linspace(-.6,3.4,25)])
    while pos<2048:
        r=(pos+231*H0/GROUND)/TILE; x=smooth(r)*LANE; h=0
        for a,b in jumps:
            for q in (r,r-256):
                if a<q<b: u=(q-a)/(b-a); h=(16+6*(b-a))*4*u*(1-u)
        want=round(x*.66/CAM)+NCAM//2; c=int(np.sign(want-cam)); cam+=c
        sp=3 if (r%256)>192 or 104<(r%256)<134 else 2
        out.append((min(sp,2048-pos),c,160+(x-(cam-NCAM//2)*CAM)*GROUND/BOT,h)); pos+=out[-1][0]
    while cam!=NCAM//2: raise SystemExit('camera must end in the middle')
    return out
def ball(nf=8):
    """rolling away from us; per frame 42x24 multicolour pixels: 1 red, 2 white, 3 light red"""
    o=[]
    for f in range(nf):
        S=4; y,x=np.mgrid[0:42*S,0:24*S]; X=((x+.5)/S*2-24)/R; Y=((y+.5)/S-21)/R; rr=X*X+Y*Y; Z=np.sqrt(np.maximum(1-rr,0))
        a=np.arctan2(Y,Z)+2*np.pi/6*f/nf; pol=np.arcsin(np.clip(X,-1,1))
        chk=(np.floor(a/(np.pi/6))+np.floor(pol/(np.pi/6)+.0)).astype(int)&1
        inside=rr<1; lit=(-.45*X-.6*Y+.65*Z)
        red=chk==1; c=np.where(red,np.where(lit>.72,3,1),2); c=np.where(~red&(lit<-.05),3,c)
        g=np.zeros((42,24),int)
        for j in range(42):
            for i in range(24):
                s=(slice(j*S,j*S+S),slice(i*S,i*S+S)); m=inside[s]
                if m.mean()>=.5: g[j,i]=np.bincount(c[s][m],minlength=4).argmax()
        o.append(g)
    return o
def sprites(g):
    b=bytearray()
    for oy in (0,21):
        for ox in (0,12):
            for y in range(21):
                for k in range(3): p=g[oy+y,ox+k*4:ox+k*4+4]; b.append(int(p[0]<<6|p[1]<<4|p[2]<<2|p[3]))
            b.append(0)
    return bytes(b)
def shadow():
    y,x=np.mgrid[0:21,0:24]; m=((x-11.5)/9)**2+((y-10)/4.2)**2<1
    return np.packbits(m).tobytes()+b'\0'
def sky():
    """160x80 pixels: 0 black, 1 blue, 2 light blue, 3 the cell's own colour"""
    B=np.array([[0,8,2,10],[12,4,14,6],[3,11,1,9],[15,7,13,5]])/16+1/32
    y,x=np.mgrid[0:80,0:160]; g=np.zeros((80,160),int); col=np.full((10,40),7); b=B[y%4,x%4]
    def shade(v,m,lv):                  # v 0-1 through the colours in lv
        q=np.clip(v,0,.999)*(len(lv)-1); i=np.floor(q+b).astype(int).clip(0,len(lv)-1); g[m]=np.array(lv)[i][m]
    cx,cy,r=226,38,27; X=x*2+1-cx; Y=y+.5-cy
    yr=Y+X*.28; ring=np.sqrt((X/1.0)**2+(yr*3.6)**2); rm=(ring>37)&(ring<56)&~((ring>45)&(ring<48))
    shade(.75-.35*(np.abs(X)/60),rm,[0,1,2,3]); 
    m=X*X+Y*Y<r*r; Z=np.sqrt(np.maximum(r*r-X*X-Y*Y,0)); v=(-.62*X-.5*Y+.6*Z)/r; band=.10*np.sin((Y+X*.28)/3.1)
    front=rm&(yr>0); shade(v*.95+band+.12,m&~front,[0,1,2,3])
    col[:,:]=3
    X2,Y2=x*2+1-62,y+.5-25; m2=X2*X2+Y2*Y2<81; shade((-.7*X2-.5*Y2+.5*np.sqrt(np.maximum(81-X2*X2-Y2*Y2,0)))/9+.1,m2,[0,1,2,3])
    rng=np.random.default_rng(5); stars=[]
    for _ in range(60):
        sx,sy=rng.integers(1,159),rng.integers(1,76)
        if g[max(0,sy-3):sy+4,max(0,sx-3):sx+4].any(): continue
        g[sy,sx]=rng.choice([1,2,3,3])
        if g[sy,sx]==3: col[sy//8,sx//4]=rng.choice([1,1,3,7]); stars.append((sy//8)*40+sx//4)
    # glow along the horizon
    d=np.exp(-(79-y)/4.0)*np.exp(-((x-80)/62.)**2); k=(d>.06)&(g==0); shade(d*.72,k,[0,1,2])
    return g,col,stars
def picture(cam,pos,bx,h,t,bf=0):
    """what the C64 should show, colour numbers 200x320"""
    im=np.zeros((200,160),int); g,col,_=sky(); lut=np.array([0,6,14,0])
    im[:80]=np.where(g==3,np.kron(col,np.ones((8,4),int)),lut[g]); v=view(cam)
    for l in range(1,LINES):
        q=l-1 if l%8==0 else l; row=t[((pos+depth[q])>>3)&255]; z=depth[q]
        c=[DIM[2 if z>125 else 1 if z>62 else 0][int(k)] for k in row]+[0]; im[80+l]=np.array(c)[v[l]]
    im=np.repeat(im,2,1)
    return im
DIM=[list(range(16)),[0,15,2,14,4,11,6,15,9,9,2,11,11,5,6,12],[0,11,9,6,6,11,6,8,9,0,9,0,11,12,6,12]]
if __name__=='__main__':
    from PIL import Image
    t,_,_=track(); rn=run(); print('frames',len(rn),'sum',sum(r[0] for r in rn)); B=ball(); o=Image.new('RGB',(330*4,210*3)); cum=np.cumsum([r[0] for r in rn])
    for i,f in enumerate(range(20,len(rn),len(rn)//12)):
        if i>11: break
        cam=(sum(r[1] for r in rn[:f+1]))*CAM; im=picture(cam,int(cum[f]),0,0,t); b=np.repeat(B[f%8],2,1); y0=int(80-H0+GROUND-R-21-rn[f][3]); x0=int(rn[f][2]-24)
        s=im[y0:y0+42,x0:x0+48]; s[:]=np.where(b>0,np.array([0,2,1,10])[b],s); o.paste(Image.fromarray(PAL[im].astype('u1')),(i%4*330,i//4*210))
    o.save(sys.argv[1])
