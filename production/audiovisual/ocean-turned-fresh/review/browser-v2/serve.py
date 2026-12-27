"""Local FV-1 screening. No media changes or remote resources."""
import hashlib, http.server, json, os, re, secrets, subprocess, sys, time
from pathlib import Path
from urllib.parse import urlsplit
base = Path(__file__).resolve().parent
master = Path(sys.argv[1])
expected = json.loads((master.parent/'master-report.json').read_text())['sha256']
with master.open('rb') as f:
    if hashlib.file_digest(f,'sha256').hexdigest()!=expected:
        raise ValueError('candidate mismatch')
def extract(fmt):
    return subprocess.check_output(['ffmpeg','-v','error','-i',str(master),'-map','0:s:0','-f',fmt,'-'])
if extract('srt').decode().strip() != (master.parent/'Ocean.en.srt').read_text().strip():
    raise ValueError('caption mismatch')
vtt=extract('webvtt')
assert vtt.count(b'-->')==143
prefix='/'+secrets.token_hex(16)+'/'
logs=base/'sessions'
logs.mkdir(exist_ok=True)
session=logs/str(int(time.time()))
session.mkdir()
class Handler(http.server.BaseHTTPRequestHandler):
    def log_message(self,*args): pass
    def valid(self):
        return self.headers.get('Host')==host and self.path.startswith(prefix)
    def do_POST(self):
        if not self.valid() or self.path!=prefix+'events' or self.headers.get('Origin')!='http://'+host:
            return self.send_error(403)
        n=int(self.headers.get('Content-Length',0))
        if not 0<n<50000: return self.send_error(400)
        data=json.loads(self.rfile.read(n))
        with (session/'playback.jsonl').open('a') as f:
            f.write(json.dumps(dict(time=time.time(),**data))+'\n')
        self.send_response(204)
        self.end_headers()
    def do_HEAD(self): self.do_GET()
    def do_GET(self):
        if not self.valid(): return self.send_error(404)
        target=urlsplit(self.path).path[len(prefix):]
        if target=='master.mp4':
            size=master.stat().st_size
            req=self.headers.get('Range')
            a,b=0,size-1
            if req:
                m=re.fullmatch(r'bytes=(\d+)-(\d*)',req)
                if not m: return self.send_error(416)
                a=int(m[1])
                if m[2]: b=min(b,int(m[2]))
                if a>b: return self.send_error(416)
            self.send_response(206 if req else 200)
            self.send_header('Accept-Ranges','bytes')
            if req:self.send_header('Content-Range',f'bytes {a}-{b}/{size}')
            self.send_header('Content-Type','video/mp4')
            self.send_header('Content-Length',str(b-a+1))
            self.send_header('Cross-Origin-Resource-Policy','same-origin')
            self.end_headers()
            if self.command=='HEAD':return
            try:
                with master.open('rb') as f:
                    f.seek(a)
                    left=b-a+1
                    while left:
                        chunk=f.read(min(left,262144))
                        if not chunk:break
                        self.wfile.write(chunk)
                        left-=len(chunk)
            except (ConnectionResetError,BrokenPipeError):pass
            return
        if target=='captions.vtt': body,mime=vtt,'text/vtt'
        elif target in ('portrait','full','screen'): body,mime=(base/('screen.html' if target=='screen' else 'viewer.html')).read_bytes(),'text/html'
        else:return self.send_error(404)
        self.send_response(200)
        self.send_header('Content-Type',mime+'; charset=utf-8')
        self.send_header('Cache-Control','no-store')
        self.send_header('Referrer-Policy','no-referrer')
        self.send_header('Content-Security-Policy',"default-src 'self'; frame-ancestors 'self'; script-src 'unsafe-inline'; style-src 'unsafe-inline'")
        self.send_header('Content-Length',str(len(body)))
        self.end_headers()
        if self.command!='HEAD':self.wfile.write(body)
server=http.server.ThreadingHTTPServer(('127.0.0.1',0),Handler)
host='127.0.0.1:'+str(server.server_port)
(session/'identity.json').write_text(json.dumps(dict(master_sha256=expected,webvtt_sha256=hashlib.sha256(vtt).hexdigest(),cues=143,bytes=master.stat().st_size)))
print('http://'+host+prefix,flush=True)
server.serve_forever()
