#!/usr/bin/env python3
"""make.py capture-folder full|short|sheet : videos from capture.py's frames and demo.wav (run in cart/)"""
import sys,subprocess,numpy as np
sys.path.insert(0,'.')
from finale.build import big,small
V,what=sys.argv[1:3]; OUT='../video/'
F=np.memmap(V+'/frames.bin',np.uint8,'r').reshape(-1,272,384); PAL=np.load(V+'/palette.npy')
FPS=50; REAL=985248/19656; START=1490063/985248      # C64 frames per second; time of the first frame in the recording
AR=f'asetrate={round(48000*FPS/REAL)},aresample=48000'  # 0.25% slower: exactly one C64 frame per video frame
def audio(n,fade): d=n/FPS; return f'[1:a]atrim=start={START},asetpts=PTS-STARTPTS,{AR},atrim=end={d},afade=t=out:st={d-fade}:d={fade},loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000[a]'
ENC='-c:v libx264 -preset veryfast -pix_fmt yuv420p -r 50 -g 25 -bf 2 -color_primaries bt709 -color_trc bt709 -colorspace bt709 -c:a aac -b:a 384k -ar 48000 -ac 2 -movflags +faststart'.split()
YUV='scale=out_color_matrix=bt709:out_range=tv,format=yuv420p,setsar=1'
def encode(name,w,h,frames,n,vf,fade,crf):
    p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{w}x{h}','-r','50','-i','-','-i',V+'/demo.wav',
      '-filter_complex',f'[0:v]{vf},{YUV}[v];{audio(n,fade)}','-map','[v]','-map','[a]',*ENC,'-crf',str(crf),'-frames:v',str(n),OUT+name],stdin=subprocess.PIPE)
    for a in frames: p.stdin.write(a.tobytes())
    p.stdin.close(); assert p.wait()==0; print(name,n/FPS,'s')
def full():
    n=5860
    encode('lunarjetman-youtube-4k50.mp4',384,272,(PAL[F[i]] for i in range(n)),n,
      f'crop=384:270,scale=3072:2160:flags=neighbor,scale=2876:2160:flags=area,pad=3840:2160:(ow-iw)/2:0:black,fade=t=out:st={n/FPS-1}:d=1',4,14)
# ---- Short: first frame, frames, whole picture with borders?, caption
CUTS=[(1560,300,0,'A ROOM THAT BENDS'),(4150,350,0,'TRAILBLAZER TRACK'),(2420,200,0,'A FULL FLI PICTURE'),(3050,300,0,'ROTOZOOMER'),
      (230,200,0,'THE AMIGA BALL'),(800,200,1,'INTO THE BORDERS'),(5480,250,0,'KEEP IT 8-BIT!')]
def line(t,f,k,c):
    a=np.concatenate([np.zeros((16 if f is big else 8,8),int) if q==' ' else f(q) for q in t],1); a=np.kron(a,np.ones((k,k),int))
    return a[...,None]*np.array(c,np.uint8).reshape(1,1,3)
def put(im,a,y): x=(1080-a.shape[1])//2; assert x>=20,'caption too wide'; im[y:y+a.shape[0],x:x+a.shape[1]]=a
def idx(n,m): return np.arange(n)*m//n
def grow(a,w,h):                       # sharp pixels, soft edges: nearest at 2x, then average
    b=a[idx(h*2,a.shape[0])][:,idx(w*2,a.shape[1])].astype(np.uint16); return ((b[::2,::2]+b[1::2,::2]+b[::2,1::2]+b[1::2,1::2]+2)//4).astype(np.uint8)
def shorts():
    for f0,n,wide,cap in CUTS:
        base=np.zeros((1920,1080,3),np.uint8)
        put(base,line('COMMODORE 64',big,5,PAL[14]),230); put(base,line('1 MHZ - 64 KB - 16 COLOURS',small,5,PAL[15]),340); put(base,line(cap,small,6,PAL[1]),1310)
        put(base,line('LUNARJETMAN DEMO',small,5,PAL[3]),1385)
        for i in range(f0,f0+n):
            im=base.copy(); a=PAL[F[i]]
            if wide: im[440:1256]=grow(a,1080,816)
            else: im[488:1208]=grow(a[35:235,32:352],1080,720)
            yield im
if what=='full': full()
elif what=='short': n=sum(c[1] for c in CUTS); encode('lunarjetman-short.mp4',1080,1920,shorts(),n,f'fade=t=out:st={n/FPS-.5}:d=0.5',1.5,15)
else:
    from PIL import Image
    fr=list(CUTS); o=[]
    for c in fr: CUTS[:]=[(c[0]+(0 if len(sys.argv)<4 else c[1]//2),1,c[2],c[3])]; o.append(next(shorts())[::3,::3])
    Image.fromarray(np.concatenate(o,1)).save(sys.argv[-1] if len(sys.argv)>3 else 'sheet.png')
