"""Local HTTP range proxy so FFmpeg can seek inside remote archive files through the session's HTTPS proxy.
  python3 src/rangeproxy.py 8765 &   then   ffmpeg -ss 312 -i http://127.0.0.1:8765/<item>/<file> ...
Paths map to https://archive.org/download/<item>/<file> (redirects followed; Range headers forwarded)."""
import sys, http.server, requests
BASE = "https://archive.org/download/"
S = requests.Session()
class H(http.server.BaseHTTPRequestHandler):
    def _go(self, head=False):
        hdr = {k: v for k, v in self.headers.items() if k.lower() in ("range",)}
        r = S.request("HEAD" if head else "GET", BASE + self.path.lstrip("/"), headers=hdr, stream=True, allow_redirects=True, timeout=60)
        self.send_response(r.status_code)
        for k in ("Content-Length", "Content-Range", "Accept-Ranges", "Content-Type"):
            if k in r.headers: self.send_header(k, r.headers[k])
        self.end_headers()
        if not head:
            for chunk in r.iter_content(1 << 16):
                try: self.wfile.write(chunk)
                except BrokenPipeError: break
    def do_GET(self): self._go()
    def do_HEAD(self): self._go(True)
    def log_message(self, *a): pass
http.server.ThreadingHTTPServer(("127.0.0.1", int(sys.argv[1]) if len(sys.argv) > 1 else 8765), H).serve_forever()
