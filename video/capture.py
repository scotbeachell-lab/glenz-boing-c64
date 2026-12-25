#!/usr/bin/env python3
"""Every frame of the demo from VICE's binary monitor: frames.bin (N x 272 x 384 colour numbers), palette.npy"""
import socket,struct,subprocess,sys,time,numpy as np
crt,out,count=sys.argv[1],sys.argv[2],int(sys.argv[3]); PORT=6510
v=subprocess.Popen(['x64sc','-default','-console','-warp','-sounddev','dummy','-sidenginemodel','256','+easyflashcrtwrite','-binarymonitor','-binarymonitoraddress',f'ip4://127.0.0.1:{PORT}','-cartcrt',crt],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
try:
    for _ in range(100):
        try: s=socket.create_connection(('127.0.0.1',PORT)); break
        except OSError: time.sleep(.05)
    s.setsockopt(socket.IPPROTO_TCP,socket.TCP_NODELAY,1); f=s.makefile('rb'); rid=0
    def send(cmd,body=b''):
        global rid; rid+=1; s.sendall(struct.pack('<BBIIB',2,2,len(body),rid,cmd)+body); return rid
    def recv():
        h=f.read(12); _,_,n,t,e,r=struct.unpack('<BBIBBI',h); return t,e,r,f.read(n)
    def reply(r):
        while True:
            t,e,q,b=recv()
            if q==r: assert e==0,(t,e); return b
    def stopped():
        while recv()[0]!=0x62: pass
    b=reply(send(0x91,b'\1')); n=struct.unpack('<H',b[:2])[0]; np.save(out+'/palette.npy',np.array([list(b[2+i*4+1:2+i*4+4]) for i in range(n)],np.uint8))
    reply(send(0x12,struct.pack('<HHBBBB',0x1003,0x1003,1,1,4,0)))
    o=open(out+'/frames.bin','wb'); t0=time.time(); send(0xaa)
    for i in range(count):
        stopped(); b=reply(send(0x84,b'\1\0')); k=struct.unpack('<I',b[:4])[0]; w,h,x,y,iw,ih,bpp=struct.unpack('<HHHHHHB',b[4:17]); a=np.frombuffer(b[4+k+0:],np.uint8)
        a=a[len(a)-w*h:].reshape(h,w)
        if i==0: print('buffer',w,h,'inner',x,y,iw,ih,bpp)
        o.write(a[y-35:y+237,x-32:x+352].tobytes()); send(0xaa)
    print(count,'frames in',round(time.time()-t0,1),'s')
finally: v.kill()
