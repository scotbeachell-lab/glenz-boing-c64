"""Byte LZ for the loader in core.asm.
Tokens: 0 end | 1-127 that many literals follow | $80+n: copy n+2 bytes, 2 byte offset
        $c0+n: copy n+2 bytes, 1 byte offset (0 = 256)"""
def pack(d):
    n=len(d); last={}; prev=[-1]*n; best=[None]*n
    for i in range(n-2):                    # chains of equal 3 byte strings
        k=d[i:i+3]; prev[i]=last.get(k,-1); last[k]=i
    near={}
    for i in range(n):                      # candidates: (length, offset), longest near and far
        c=[]; j=prev[i]; t=0; ln=lf=0
        while j>=0 and t<400:
            m=0; o=i-j; lim=min(65,n-i)
            while m<lim and d[j+m]==d[i+m]: m+=1
            if o<=256:
                if m>ln: ln=m; c.append((m,o))
            elif m>lf and m>ln: lf=m; c.append((m,o))
            if m==lim: break
            j=prev[j]; t+=1
        k=d[i:i+2]
        if len(k)==2:
            j=near.get(k,-1)
            if j>=0 and i-j<=256: c.append((2,i-j))
            near[k]=i
        best[i]=c
    INF=1<<60; cost=[INF]*n+[0]; act=[None]*n   # cheapest way from the end backwards
    for i in range(n-1,-1,-1):
        for l in range(1,min(127,n-i)+1):
            if l>1 and l<n-i and l%8 and l>16: continue
            c=1+l+cost[i+l]
            if c<cost[i]: cost[i]=c; act[i]=(0,l)
        for m,o in best[i]:
            for l in range(2,m+1):
                if o>256 and l<3: continue
                c=(2 if o<=256 else 3)+cost[i+l]
                if c<=cost[i]: cost[i]=c; act[i]=(o,l)
    out=bytearray(); i=0
    while i<n:
        o,l=act[i]
        if o==0: out.append(l); out+=d[i:i+l]
        elif o<=256: out+=bytes([0xc0+l-2,o&255])
        else: out+=bytes([0x80+l-2,o&255,o>>8])
        i+=l
    out.append(0); assert unpack(out)==d; return bytes(out)
def unpack(p):
    o=bytearray(); i=0
    while p[i]:
        t=p[i]; i+=1
        if t<128: o+=p[i:i+t]; i+=t
        else:
            f=p[i] or 256; i+=1
            if t<0xc0: f=(f&255)|p[i]<<8; i+=1
            for _ in range((t&63)+2): o.append(o[-f])
    return bytes(o)
