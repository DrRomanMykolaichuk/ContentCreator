"""Serve just the compiled Studio HTML on a loopback address. No source uploads."""
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit
import subprocess,sys,webbrowser

ROOT=Path(__file__).resolve().parent
class LocalHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.headers.get('Host')!='127.0.0.1:8754' or urlsplit(self.path).path not in ('/','/studio.html'):
            self.send_error(404)
            return
        content=(ROOT/'studio.html').read_bytes()
        self.send_response(200)
        self.send_header('Content-Type','text/html; charset=utf-8')
        self.send_header('Cache-Control','no-store')
        self.send_header('Content-Length',str(len(content)))
        self.end_headers()
        self.wfile.write(content)
    def log_message(self,*args):pass

if __name__=='__main__':
    if not (ROOT/'studio.html').exists():subprocess.run([sys.executable,ROOT/'build.py'],check=True)
    with ThreadingHTTPServer(('127.0.0.1',8754),LocalHandler) as server:
        url='http://127.0.0.1:8754/studio.html?course=source'
        print(url,flush=True)
        if '--no-browser' not in sys.argv:webbrowser.open(url)
        try:server.serve_forever()
        except KeyboardInterrupt:pass
