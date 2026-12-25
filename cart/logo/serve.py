#!/usr/bin/env python3
"""serve.py <c64gfxconvert checkout> <result.json>: open http://127.0.0.1:8768/
in a browser; it converts the artwork and the result is saved."""
import http.server,sys,os,subprocess,tempfile
here=os.path.dirname(os.path.abspath(__file__)); repo,res=map(os.path.abspath,sys.argv[1:3])
art=os.path.join(tempfile.mkdtemp(),'art.png'); subprocess.run([sys.executable,here+'/draw.py',art],check=True)
F={'/':(here+'/convert.html','text/html'),'/art.png':(art,'image/png'),
   '/conv/color-math.js':(repo+'/color-math.js','text/javascript'),'/conv/charset.js':(repo+'/charset.js','text/javascript')}
class Q(http.server.BaseHTTPRequestHandler):
    def do_GET(s):
        f=F.get(s.path)
        if not f: return s.send_error(404)
        b=open(f[0],'rb').read(); s.send_response(200); s.send_header('Content-Type',f[1]); s.end_headers(); s.wfile.write(b)
    def do_POST(s):
        open(res,'wb').write(s.rfile.read(int(s.headers['Content-Length']))); s.send_response(200); s.end_headers(); print('saved',res,flush=True)
http.server.HTTPServer(('127.0.0.1',8768),Q).serve_forever()
