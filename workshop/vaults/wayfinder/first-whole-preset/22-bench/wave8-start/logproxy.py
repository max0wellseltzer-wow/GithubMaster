"""Log every /v1/messages request body to a folder, forward to the real API. python logproxy.py PORT DIR"""
import http.server, json, os, ssl, sys, urllib.request, itertools
PORT, DIR = int(sys.argv[1]), sys.argv[2]; os.makedirs(DIR, exist_ok=True); n = itertools.count()
UP = os.environ.get("UPSTREAM", "https://api.anthropic.com")
ctx = ssl.create_default_context(cafile=os.environ.get("SSL_CERT_FILE") or "/root/.ccr/ca-bundle.crt")
opener = urllib.request.build_opener(urllib.request.ProxyHandler(), urllib.request.HTTPSHandler(context=ctx))
class H(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def go(self, method):
        body = self.rfile.read(int(self.headers.get("content-length") or 0)) if method == "POST" else None
        if body and "/messages" in self.path and "count_tokens" not in self.path:
            open(f"{DIR}/{next(n):03d}.json", "wb").write(body)
        hd = {k: v for k, v in self.headers.items() if k.lower() not in ("host", "content-length", "accept-encoding")}
        req = urllib.request.Request(UP + self.path, data=body, headers=hd, method=method)
        try: r = opener.open(req, timeout=600)
        except urllib.error.HTTPError as e: r = e
        data = r.read()
        self.send_response(r.status if hasattr(r, "status") else r.code)
        for k, v in r.headers.items():
            if k.lower() not in ("transfer-encoding", "content-length", "connection", "content-encoding"): self.send_header(k, v)
        self.send_header("content-length", str(len(data))); self.end_headers(); self.wfile.write(data)
    def do_POST(self): self.go("POST")
    def do_GET(self): self.go("GET")
http.server.ThreadingHTTPServer(("127.0.0.1", PORT), H).serve_forever()
