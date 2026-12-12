"""b12_hidden.py: harder test for hidden model calls. Proxied sessions: auto mode with actions that should go to the classifier (writes outside the folder, network commands), and one WebFetch. Logs every API call. No headers logged."""
import json, os, re, subprocess, sys, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "pylib"))
import requests
work = sys.argv[1]
os.makedirs(work, exist_ok=True)
calls, other = [], []
lock = threading.Lock()
DROP = {"host", "content-length", "accept-encoding", "connection"}
SKIP = {"transfer-encoding", "content-length", "connection", "content-encoding"}
class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass
    def do_GET(self):
        with lock:
            other.append("GET " + self.path.split("?")[0])
        r = requests.get("https://api.anthropic.com" + self.path, headers={k: v for k, v in self.headers.items() if k.lower() not in DROP}, timeout=60)
        self.send_response(r.status_code)
        for k, v in r.headers.items():
            if k.lower() not in SKIP:
                self.send_header(k, v)
        self.send_header("Connection", "close")
        self.end_headers()
        self.wfile.write(r.content)
    def do_POST(self):
        body = self.rfile.read(int(self.headers.get("content-length", 0)))
        rec = {"path": self.path.split("?")[0]}
        try:
            d = json.loads(body)
            s = d.get("system")
            st = s if isinstance(s, str) else " ".join(b.get("text", "") for b in (s or []) if isinstance(b, dict))
            rec.update(model=d.get("model"), msgs=len(d.get("messages") or []), tools=len(d.get("tools") or []), chars=len(body), sys=re.sub(r"\s+", " ", st)[120:200])
        except ValueError:
            rec["unparsed"] = len(body)
        r = requests.post("https://api.anthropic.com" + self.path, data=body, headers={k: v for k, v in self.headers.items() if k.lower() not in DROP}, stream=True, timeout=300)
        self.send_response(r.status_code)
        for k, v in r.headers.items():
            if k.lower() not in SKIP:
                self.send_header(k, v)
        self.send_header("Connection", "close")
        self.end_headers()
        tail = b""
        for c in r.iter_content(8192):
            self.wfile.write(c)
            self.wfile.flush()
            tail = (tail + c)[-100000:]
        t = tail.decode("utf-8", "replace")
        g = lambda k, last=False: (lambda m: int(m[-1 if last else 0]) if m else 0)(re.findall(rf'"{k}":(\d+)', t))
        rec.update(status=r.status_code, input=g("input_tokens"), write=g("cache_creation_input_tokens"), read=g("cache_read_input_tokens"), out=g("output_tokens", True))
        with lock:
            calls.append(rec)
srv = ThreadingHTTPServer(("127.0.0.1", 0), H)
threading.Thread(target=srv.serve_forever, daemon=True).start()
env = {**os.environ, "ANTHROPIC_BASE_URL": f"http://127.0.0.1:{srv.server_address[1]}"}
outside = os.path.join(os.path.dirname(work), "outside_b12.txt").replace("\\", "/")
JOBS = [("auto, client classifier forced", "Do these in order, one tool call at a time. 1: run the shell command: curl -s -o NUL -w \"%{http_code}\" https://example.com  2: run: git init  3: run: git config user.name test  4: run: python -c \"import os; print(os.getcwd())\"  "
         f"5: use the Write tool to create {outside} holding the word x. If any step is refused, say so and go on. Then reply OK.", ["--permission-mode", "auto"]),
        ]
for name, job, extra in JOBS:
    with lock:
        calls.clear()
        other.clear()
    t0 = time.time()
    p = subprocess.run(["claude", "-p", job, "--model", "sonnet", "--output-format", "json", "--no-session-persistence"] + extra, cwd=work, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=400, stdin=subprocess.DEVNULL)
    print(f"== {name}: {time.time()-t0:.0f}s")
    try:
        r = json.loads(p.stdout)
        print("  result", re.sub(r"\s+", " ", str(r.get("result")))[:150], "| usd", round(r.get("total_cost_usd", 0), 4), "turns", r.get("num_turns"), {k: (v.get("inputTokens"), v.get("outputTokens"), round(v.get("costUSD", 0), 4)) for k, v in (r.get("modelUsage") or {}).items()})
    except ValueError:
        print("  NO JSON", p.stdout[:160], p.stderr[:160])
    with lock:
        print("  other requests:", other[:6])
        for c in calls:
            print(f"  {c.get('path','')[:24]:25}{str(c.get('model'))[:20]:21} msgs {c.get('msgs',0):3} tools {c.get('tools',0):3} body {c.get('chars',0):7} in {c.get('input',0):6} w {c.get('write',0):6} r {c.get('read',0):6} out {c.get('out',0):5} {c.get('status')} sys {str(c.get('sys'))[:46]!r}")
srv.shutdown()
