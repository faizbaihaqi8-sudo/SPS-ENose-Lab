"""Local browser UI; bind loopback only."""
import argparse,json
from http.server import ThreadingHTTPServer,BaseHTTPRequestHandler
from urllib.parse import urlsplit,parse_qs
from pathlib import Path
from lab import Lab,ROOT,rust_path

def make_server(data,port=8765):
    lab=Lab(data)
    class Handler(BaseHTTPRequestHandler):
        def reply(self,data,status=200,typ='application/json'):
            b=json.dumps(data,allow_nan=False).encode() if typ=='application/json' else data;self.send_response(status);self.send_header('Content-Type',typ);self.send_header('Content-Length',str(len(b)));self.end_headers();self.wfile.write(b)
        def do_GET(self):
            try:
                u=urlsplit(self.path);q=parse_qs(u.query)
                if u.path=='/':self.reply((ROOT/'index.html').read_bytes(),typ='text/html; charset=utf-8')
                elif u.path=='/api/catalog':self.reply({'catalog':lab.catalog(),'rust':rust_path().exists()})
                elif u.path=='/api/info':self.reply(lab.info(int(q['index'][0])))
                else:self.reply({'error':'Not found'},404)
            except Exception as e:self.reply({'error':str(e)},400)
        def do_POST(self):
            try:
                if self.path!='/api/run':return self.reply({'error':'Not found'},404)
                n=int(self.headers['Content-Length']);
                if n>20000:raise ValueError('Request too large')
                p=json.loads(self.rfile.read(n));self.reply(lab.run(**p))
            except Exception as e:self.reply({'error':str(e)},400)
    return ThreadingHTTPServer(('127.0.0.1',port),Handler)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('data',type=Path);p.add_argument('--port',type=int,default=8765);a=p.parse_args();s=make_server(a.data,a.port);print(f'E-Nose Signal Processing Lab | http://127.0.0.1:{a.port}',flush=True);s.serve_forever()
