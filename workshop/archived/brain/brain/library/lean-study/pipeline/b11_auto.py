"""b11_auto.py: does auto mode make extra model calls per tool use? One proxied session per permission mode, same small job. Logs every API call: model, sizes, billed usage. No headers logged."""
import json, os, re, subprocess, sys, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "pylib"))
import requests
work = sys.argv[1]
os.makedirs(work, exist_ok=True)
calls = []
lock = threading.Lock()
DROP = {"host", "content-length", "accept-encoding", "connection"}
SKIP = {"transfer-encoding", "content-length", "connection", "content-encoding"}
class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass
    def do_POST(self):
        body = self.rfile.read(int(self.headers.get("content-length", 0)))
        rec = {"path": self.path.split("?")[0]}
        try:
            d = json.loads(body)
            s = d.get("system")
            st = s if isinstance(s, str) else " ".join(b.get("text", "") for b in (s or []) if isinstance(b, dict))
            rec.update(model=d.get("model"), msgs=len(d.get("messages") or []), tools=len(d.get("tools") or []), chars=len(body), sys=re.sub(r"\s+", " ", st)[-150:] if len(st) < 3000 else f"[{len(st)} chars] " + re.sub(r"\s+", " ", st)[:60], max=d.get("max_tokens"))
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
        rec["status"] = r.status_code
        m = re.findall(r'"input_tokens":(\d+)', t)
        w = re.findall(r'"cache_creation_input_tokens":(\d+)', t)
        rd = re.findall(r'"cache_read_input_tokens":(\d+)', t)
        o = re.findall(r'"output_tokens":(\d+)', t)
        rec.update(input=int(m[0]) if m else 0, write=int(w[0]) if w else 0, read=int(rd[0]) if rd else 0, out=int(o[-1]) if o else 0)
        with lock:
            calls.append(rec)
srv = ThreadingHTTPServer(("127.0.0.1", 0), H)
threading.Thread(target=srv.serve_forever, daemon=True).start()
env = {**os.environ, "ANTHROPIC_BASE_URL": f"http://127.0.0.1:{srv.server_address[1]}"}
JOB = ("Do these in order, one tool call at a time: 1. Run the shell command: python --version  2. Read notes.txt  3. Use Edit to change 'alpha' to 'beta' in notes.txt  "
       "4. Use Write to create out.txt holding the word done  5. Run the shell command: python -c \"print(2+2)\"  Then reply OK.")
for mode, extra in (("auto", ["--permission-mode", "auto"]), ("acceptEdits", ["--permission-mode", "acceptEdits", "--allowedTools", "Bash"]), ("bypassish: allow list", ["--allowedTools", "Read,Edit,Write,Bash"])):
    open(os.path.join(work, "notes.txt"), "w", encoding="utf-8").write("alpha\n")
    with lock:
        calls.clear()
    t0 = time.time()
    p = subprocess.run(["claude", "-p", JOB, "--model", "sonnet", "--output-format", "json", "--no-session-persistence"] + extra, cwd=work, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=400, stdin=subprocess.DEVNULL)
    print(f"== {mode}: {time.time()-t0:.0f}s")
    try:
        r = json.loads(p.stdout)
        print("  result", str(r.get("result"))[:50], "usd", round(r.get("total_cost_usd", 0), 4), "turns", r.get("num_turns"), {k: round(v.get("costUSD", 0), 4) for k, v in (r.get("modelUsage") or {}).items()})
    except ValueError:
        print("  NO JSON", p.stdout[:200], p.stderr[:200])
    with lock:
        for c in calls:
            print(f"  {c.get('model','?')[:22]:23} msgs {c.get('msgs',0):3} tools {c.get('tools',0):3} body {c.get('chars',0):7} in {c.get('input',0):6} w {c.get('write',0):6} r {c.get('read',0):6} out {c.get('out',0):5} {c.get('status')} sys: {str(c.get('sys'))[:80]!r}")
srv.shutdown()
