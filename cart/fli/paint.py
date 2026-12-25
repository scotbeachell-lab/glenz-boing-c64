#!/usr/bin/env python3
"""Paints an elven valley (after Tolkien's Rivendell, own design): fli/valley.png"""
import numpy as np, math, sys
from PIL import Image, ImageDraw, ImageFilter
W,H=1184,800
rng=np.random.default_rng(7)
Y,X=np.mgrid[0:H,0:W].astype(float)
def noise(sx,sy,seed,oct=5):
    r=np.random.default_rng(seed); o=np.zeros((H,W)); a=1;t=0
    for _ in range(oct):
        w,h=max(2,int(W/sx)+2),max(2,int(H/sy)+2)
        g=Image.fromarray(r.random((h,w)).astype('f4')).resize((W,H),Image.BICUBIC)
        o+=a*np.asarray(g); t+=a; a*=.55; sx=max(sx/2,1.5); sy=max(sy/2,1.5)
    o/=t; return np.clip((o-o.mean())/(o.std()*4)+.5,0,1)
c=lambda *v:np.array(v,float)
def ramp(t,stops):
    t=np.clip(t,0,1); p=[s[0] for s in stops]
    return np.stack([np.interp(t,p,[s[1][k] for s in stops]) for k in range(3)],-1)
img=ramp(Y/330,[(0,(48,64,236)),(.4,(112,132,255)),(.62,(150,165,252)),(.8,(214,214,226)),(1,(255,242,170))])
def put(mask,col,alpha=1.):
    global img
    m=(np.asarray(mask,float)*alpha)[...,None]; img=img*(1-m)+col*m
def poly(pts,blur=.8):
    m=Image.new('L',(W,H)); ImageDraw.Draw(m).polygon([tuple(p) for p in pts],fill=255)
    if blur: m=m.filter(ImageFilter.GaussianBlur(blur))
    return np.asarray(m)/255.
# clouds and sun glow
cl=noise(420,60,3); put(np.clip((cl-.52)*4,0,1)*np.clip(1-Y/300,0,1),c(255,255,255),.85)
g=np.exp(-(((X-600)/330)**2+((Y-265)/130)**2)); put(g,c(255,236,170),.75)
def ridge(pts,rough,seed):
    xs,ys=zip(*pts); y=np.interp(np.arange(W),xs,ys)
    r=np.random.default_rng(seed); a=rough
    for k in (90,45,22,11,6):
        n=r.random(W//k+3); y+=a*(np.interp(np.arange(W)/k,range(len(n)),n)-.5)*2; a*=.55
    return y
# far mountains with snow
def mountain(y,seed,lit,dark,snow,snowline,haze,hz):
    d=Y-y[None,:]; m=np.clip(d+.5,0,1)
    n=noise(60,90,seed); s=np.gradient(noise(110,150,seed+1),axis=1); s=np.clip(s/s.std()*.35+.5+(n-.5)*.9,0,1)
    col=ramp(s,[(0,dark),(.5,tuple((np.array(dark)+lit)/2)),(1,lit)])
    k=np.clip((snowline+(n-.5)*150-d)/18,0,1)[...,None]
    col=col*(1-k)+ramp(s,[(0,tuple(np.array(snow)*.62)),(.55,snow),(1,(255,255,255))])*k
    h=np.clip((Y-haze[0])/(haze[1]-haze[0]),0,1)[...,None]*hz
    put(m,col*(1-h)+c(225,222,215)*h)
mountain(ridge([(0,150),(120,95),(230,190),(330,120),(430,60),(520,150),(620,225),(720,150),(800,85),(900,175),(1010,105),(1184,170)],26,1),11,(150,165,215),(82,92,160),(225,232,250),70,(120,330),.75)
mountain(ridge([(0,215),(150,200),(300,235),(450,268),(600,300),(740,262),(880,225),(1030,200),(1184,215)],16,2),21,(120,140,150),(70,90,120),(200,210,220),0,(200,390),.7)
# distant forest in the valley floor
def foliage(mask,seed,pal,size=26):
    """tree crowns, back to front: one hue each, leaves lit from the upper left"""
    r=np.random.default_rng(seed); ys,xs=np.nonzero(mask>.5)
    if len(ys)==0: return
    im=Image.fromarray(np.clip(img,0,255).astype('u1')); d=ImageDraw.Draw(im); R=size*1.15
    idx=r.choice(len(ys),max(3,int(len(ys)/(R*R)*1.5))); idx=idx[np.argsort(ys[idx])]
    for i in idx:
        x,y=xs[i],ys[i]; p=np.array(pal[r.integers(len(pal))],float)*(.85+.3*r.random()); s=R*(.7+.5*r.random()); q=max(3.5,s*.17)
        d.ellipse([x-s*.9,y-s*.75,x+s*.9,y+s*1.0],fill=tuple(int(v) for v in p*.33+np.array([6,5,16])))
        n=int(75*(s/30)**.7)
        t=r.random(n)*2*math.pi; u=np.sqrt(r.random(n)); lx=np.cos(t)*u; ly=np.sin(t)*u*.9; o=np.argsort(-(-lx*.55-ly*.85)+r.random(n)*.5)
        for k in o:
            l=np.clip(.62+(-lx[k]*.55-ly[k]*.85)*.62+(r.random()-.5)*.3,.3,1.35); e=q*(.7+.6*r.random())
            d.ellipse([x+lx[k]*s-e,y+ly[k]*s*.9-e*.8,x+lx[k]*s+e,y+ly[k]*s*.9+e*.8],fill=tuple(int(min(255,v)) for v in p*l+(max(0,l-1)*60)))
    globals()['img']=np.asarray(im).astype(float)
AUT=[(205,120,40),(225,165,55),(170,85,40),(120,130,50),(215,190,80)]; GRN=[(74,112,56),(104,136,66),(128,146,72),(66,94,66)]
fy=ridge([(0,330),(300,330),(600,345),(900,325),(1184,330)],10,5); foliage((Y>fy)&(Y<480),31,[(112,142,112),(128,150,104),(150,140,100),(96,126,118)],22)
put(np.clip((Y-300)/60,0,1)*np.clip((470-Y)/110,0,1),c(235,228,205),.45)
# cliffs: left and right walls of the gorge
def cliff(pts,seed,lit,dark,side):
    m=poly(pts); n=noise(26,170,seed); f=noise(9,60,seed+1,3); b=noise(200,34,seed+2,4)
    s=.55*n+.3*f+.35*b-.08; s=np.clip((s-.5)*2.3+.5,0,1)
    put(m,ramp(s,[(0,dark),(.45,tuple(.45*np.array(lit)+.55*np.array(dark))),(.8,lit),(1,tuple(np.minimum(255,np.array(lit)*1.25)))]))
    return m
LC=[(0,250),(90,235),(170,262),(235,300),(262,372),(330,398),(352,470),(395,520),(425,620),(440,800),(0,800)]
RC=[(1184,195),(1090,210),(1010,248),(960,300),(938,352),(845,392),(760,420),(738,500),(712,560),(700,680),(690,800),(1184,800)]
cliff(LC,41,(168,112,62),(44,30,34),0); cliff(RC,51,(172,116,66),(46,32,36),1)
# valley sides behind the river
foliage((Y>465)&(Y<800)&(X>330)&(X<760),64,[(60,80,70),(85,95,70),(110,90,60),(50,70,75)],24)
put((Y>455)&(X>330)&(X<760),c(190,195,205),.22)
# river in the gorge
R=[(560,470),(610,470),(640,560),(690,650),(760,800),(390,800),(455,690),(520,580)]
rv=poly(R,2); rn=noise(46,14,61,4); put(rv,ramp(rn,[(0,(44,66,140)),(.4,(66,100,185)),(.62,(105,145,215)),(.8,(185,215,240)),(1,(250,252,255))]))
# waterfalls
def fall(x,y0,y1,w,seed,spread=.25,mist=1.):
    t=np.clip((Y-y0)/(y1-y0),0,1); ww=w*(.75+spread*t*2); wob=3*np.sin(Y/23+seed)
    m=np.clip((ww/2-np.abs(X-x-wob))/3,0,1)*(Y>=y0)*(Y<=y1)
    n=noise(7,150,seed,3); put(m,ramp(n,[(0,(95,125,190)),(.35,(170,200,235)),(.6,(235,245,255)),(1,(255,255,255))]))
    q=np.exp(-(((X-x)/(w*1.5+12))**2+((Y-y1)/(w*.45+9))**2)); put(q,c(240,246,255),.9*mist)
fall(292,392,560,30,71); fall(300,560,712,46,72); fall(196,268,470,17,73); fall(816,404,520,24,74); fall(806,520,668,40,75); fall(585,350,474,20,76,.4); fall(1062,232,330,14,77,.2,.5)
# river banks
foliage(poly([(425,560),(500,585),(470,670),(420,770),(400,800),(340,800),(330,720)],0),81,AUT+GRN,26)
foliage(poly([(648,560),(735,560),(745,660),(800,760),(785,800),(745,800),(690,680)],0),82,AUT+GRN,26)
foliage(poly([(0,238),(90,222),(165,250),(180,275),(90,262),(0,285)],0),83,GRN+AUT[:2],24)
foliage(poly([(1184,178),(1090,195),(1015,235),(965,285),(1000,300),(1100,245),(1184,235)],0),84,GRN+AUT[:2],24)
foliage(poly([(215,285),(262,350),(268,385),(232,380),(205,330)],0),85,AUT,22)
# ---------------------------------------------------------------- buildings
ST=(255,252,240); SD=(176,172,178); SH=(70,58,72); RF=(88,108,250); RL=(130,215,225); RD=(40,52,190); GLOW=(255,214,110)
class Arch:
    K=3
    def __init__(s): s.im=Image.new('RGBA',(W*3,H*3)); s.d=ImageDraw.Draw(s.im)
    def p(s,pts,f): s.d.polygon([(x*3,y*3) for x,y in pts],fill=f)
    def r(s,x0,y0,x1,y1,f): s.d.rectangle([x0*3,y0*3,x1*3,y1*3],fill=f)
    def l(s,pts,f,w): s.d.line([(x*3,y*3) for x,y in pts],fill=f,width=int(w*3),joint='curve')
    def lancet(s,x,y,w,h,f):
        """pointed arch, x centre, y bottom"""
        a=w*.62; pts=[(x-w/2,y),(x-w/2,y-h+a*1.25)]
        for t in np.linspace(0,1,10): pts.append((x-w/2+w/2*(1-(1-t)**1.7)*1.,y-h+a*1.25-(a*1.25)*math.sin(t*math.pi/2)**.9*1.))
        pts+= [(2*x-u,v) for u,v in pts[::-1]]; s.p(pts,f)
    def roof(s,x,y,w,h,over=8,steep=2.2):
        """swept elven roof: concave sides rising to a finial"""
        L=[(x-w/2-over+(w/2+over)*t, y-h*(t**steep)) for t in np.linspace(0,1,24)]
        Rr=[(2*x-a,b) for a,b in L[::-1]]
        s.p(L+Rr,RF); mid=[(x-(x-a)*.15,b) for a,b in L]
        s.p(L+mid[::-1],RL); s.p([(x+(x-a)*.35,b) for a,b in L]+Rr,RD)
        for k in (.35,.62): s.l([(x-(x-a)*k,b) for a,b in L],(48,62,200),1.6)
        s.l([(x,y-h+3),(x,y-h-h*.28)],(235,215,140),2.2); s.l([(x-w/2-over,y),(x+w/2+over,y)],(240,232,205),3)
    def hall(s,x,y,w,h,n,rh,glow=True):
        """arcaded hall: x centre, y floor"""
        s.r(x-w/2,y-h,x+w/2,y,ST); s.r(x+w*.32,y-h,x+w/2,y,SD); s.r(x-w/2,y-h,x+w/2,y-h+5,SD)
        cw=w/n
        for i in range(n):
            cx=x-w/2+cw*(i+.5); s.lancet(cx,y,cw*.70,h*.80,SH); 
            if glow: s.lancet(cx,y,cw*.46,h*.62,GLOW if (i*7+n)%3 else (214,140,66))
        s.l([(x-w/2-4,y),(x+w/2+4,y)],(245,238,215),4); s.roof(x,y-h,w,rh)
    def tower(s,x,y,w,h,rh,lev=2):
        s.r(x-w/2,y-h,x+w/2,y,ST); s.r(x+w*.12,y-h,x+w/2,y,SD); s.r(x-w/2,y-h,x-w/2+2,y,(255,248,225))
        for k in range(lev):
            yy=y-h*(k+.18)/lev; s.lancet(x-w*.05,yy,w*.42,h/lev*.6,SH); s.lancet(x-w*.05,yy,w*.24,h/lev*.46,GLOW)
            s.l([(x-w/2-3,y-h*k/lev),(x+w/2+3,y-h*k/lev)],(245,238,215),3)
        s.roof(x,y-h,w,rh,7,2.6)
    def done(s):
        a=np.asarray(s.im.resize((W,H),Image.LANCZOS)).astype(float); put(a[...,3]/255,a[...,:3])
def terrace(x0,x1,y,h,seed):
    m=np.zeros((H,W)); m[y:y+h,x0:x1]=1; n=noise(16,10,seed,3)
    put(m,ramp(n-(Y-y)/h*.35,[(0,(70,60,70)),(.5,(130,120,120)),(1,(190,185,175))]))
    a=Arch()
    for x in range(x0+16,x1-10,30): a.lancet(x,y+h,17,h*.72,(66,56,80))
    a.l([(x0-5,y),(x1+5,y)],(248,240,215),5); a.done()
# main house on the right (big shapes: a C64 pixel is 8x4 of these)
b=Arch(); b.tower(1128,330,62,150,122,2); b.tower(884,392,48,120,118,1); b.done()
foliage(poly([(905,372),(960,330),(1184,300),(1184,392),(900,396)],0),91,AUT+GRN[:1],26)
terrace(850,1184,392,34,92)
b=Arch(); b.hall(1090,392,200,84,5,88); b.tower(956,392,66,176,140,2); b.done()
foliage(poly([(755,425),(820,404),(850,430),(840,480),(770,480)],0),93,AUT,24)
terrace(806,1184,530,44,94)
b=Arch(); b.hall(1034,530,260,82,6,56); b.tower(850,530,60,140,118,2); b.done()
foliage(poly([(1150,470),(1184,450),(1184,520),(1160,520)],0),95,AUT,26)
# pavilion on the left
terrace(10,262,470,40,96)
b=Arch(); b.hall(178,470,150,80,4,92); b.tower(66,470,62,172,138,2); b.done()
foliage(poly([(0,440),(24,430),(34,500),(0,520)],0),97,AUT+GRN,26)
# bridge across the gorge
b=Arch(); T=np.linspace(0,1,60); x0,x1,yb=300,880,566
top=[(x0+(x1-x0)*t,yb-46*math.sin(math.pi*t)) for t in T]; bot=[(x0+(x1-x0)*t,yb+58-88*math.sin(math.pi*t)**.62) for t in T]
b.p(top+bot[::-1],ST); b.p([(x,y+(v-y)*.55) for (x,y),(_,v) in zip(top,bot)]+bot[::-1],SD)
b.l(top,(255,255,250),8); b.l([(x,y-17) for x,y in top],(255,250,235),4)

for i in (12,47): x,y=top[i]; b.r(x-5,y-44,x+5,y,ST); b.r(x+1,y-44,x+5,y,SD); b.roof(x,y-44,12,26,4)
b.done()
# mist where the falls meet the river
for x,y,sx,sy,a in ((300,716,120,26,.75),(806,672,110,24,.75),(590,480,90,20,.6),(560,620,200,26,.25)): put(np.exp(-(((X-x)/sx)**2+((Y-y)/sy)**2)),c(232,240,250),a)
# trees below the terraces, foreground frame
foliage(poly([(850,578),(1184,578),(1184,800),(900,800),(860,690)],0),101,AUT+GRN,36)
foliage(poly([(0,520),(235,516),(250,570),(262,700),(210,800),(0,800)],0),102,GRN+AUT,36)
foliage(poly([(0,640),(90,690),(190,740),(330,775),(420,800),(0,800)],0),103,[(60,50,60),(80,60,50),(50,70,60)],44)
foliage(poly([(1184,650),(1080,700),(980,735),(860,770),(780,800),(1184,800)],0),104,[(66,50,56),(95,60,45),(55,60,60)],44)
# dark pines in front, both corners
def pine(x,y,h,col,seed):
    r=np.random.default_rng(seed); a=Arch(); a.l([(x,y),(x,y-h)],(40,30,34),5)
    for k in range(10):
        t=k/9; w=h*.27*(1-t)+4; yy=y-h*.1-h*.88*t
        for sgn in (-1,1):
            q=w*(.8+.4*r.random()); a.p([(x,yy-h*.11),(x+sgn*q,yy+h*.03),(x+sgn*q*.5,yy+h*.03),(x,yy+h*.055)],tuple(int(v*(1.7 if sgn<0 else 1.0)) for v in col)); a.p([(x,yy+h*.0),(x+sgn*q,yy+h*.03),(x,yy+h*.06)],(14,26,24))
    a.done()
pine(52,800,330,(40,92,48),1); pine(128,810,240,(36,80,48),2); pine(1140,805,300,(40,90,46),3); pine(1066,812,205,(36,78,46),4)
# warm light from behind the valley
put(np.exp(-(((X-600)/420)**2+((Y-330)/200)**2)),c(255,225,160),.16)
out=Image.fromarray(np.clip(img,0,255).astype('u1')); out.save('fli/valley.png')
