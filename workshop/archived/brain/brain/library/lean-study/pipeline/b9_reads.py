"""b9_reads.py: does the harness itself deduplicate a repeat Read? One proxied session reads the same file twice in sequence, then once again after an edit. Reports sizes the model really got back."""
import json, os, subprocess, sys, threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "pylib"))
import requests
work = sys.argv[1]
os.makedirs(work, exist_ok=True)
open(os.path.join(work, "notes.txt"), "w", encoding="utf-8").write("".join(f"line {i} of the note, with some words in it\n" for i in range(400)))
last = {}
DROP = {"host", "content-length", "accept-encoding", "connection"}
SKIP = {"transfer-encoding", "content-length", "connection", "content-encoding"}
class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass
    def do_POST(self):
        body = self.rfile.read(int(self.headers.get("content-length", 0)))
        try:
            d = json.loads(body)
            if d.get("messages"):
                last["messages"] = d["messages"]
        except ValueError:
            pass
        r = requests.post("https://api.anthropic.com" + self.path, data=body, headers={k: v for k, v in self.headers.items() if k.lower() not in DROP}, stream=True, timeout=300)
        self.send_response(r.status_code)
        for k, v in r.headers.items():
            if k.lower() not in SKIP:
                self.send_header(k, v)
        self.send_header("Connection", "close")
        self.end_headers()
        for c in r.iter_content(8192):
            self.wfile.write(c)
            self.wfile.flush()
srv = ThreadingHTTPServer(("127.0.0.1", 0), H)
threading.Thread(target=srv.serve_forever, daemon=True).start()
env = {**os.environ, "ANTHROPIC_BASE_URL": f"http://127.0.0.1:{srv.server_address[1]}"}
prompt = ("Do these one at a time, each in its own turn, never two together. 1: Read notes.txt whole. 2: Read notes.txt whole again. 3: Read notes.txt whole a third time. 4: Read lines 1-5 of notes.txt with limit 5. "
          "5: Use Edit to change 'line 7 of the note' to 'line 7 of THE note'. 6: Read notes.txt whole. Then reply OK.")
p = subprocess.run(["claude", "-p", prompt, "--model", "sonnet", "--allowedTools", "Read,Edit", "--output-format", "json", "--no-session-persistence"], cwd=work, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=400, stdin=subprocess.DEVNULL)
srv.shutdown()
r = json.loads(p.stdout)
print("turns", r.get("num_turns"), "usd", round(r.get("total_cost_usd", 0), 4))
names = {}
for m in last.get("messages", []):
    for b in m["content"] if isinstance(m["content"], list) else []:
        if b.get("type") == "tool_use":
            names[b["id"]] = (b["name"], b.get("input"))
        if b.get("type") == "tool_result":
            n, inp = names.get(b["tool_use_id"], ("?", {}))
            c = b.get("content")
            t = c if isinstance(c, str) else json.dumps(c)
            print(f"  {n:6} {str({k: v for k, v in (inp or {}).items() if k in ('limit','offset')}):26} result chars {len(t):6}  starts {t[:70]!r}")
