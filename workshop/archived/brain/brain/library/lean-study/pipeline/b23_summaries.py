"""b23_summaries.py: count hidden agent_summary requests: a real interactive claude in a hidden ConPTY, through a logging pass-through proxy (127.0.0.1, no headers logged, no message text saved beyond 90 characters), with one background helper that waits 150 s.
usage: python -B b23_summaries.py <workdir> <default|off> >> ../evidence/b23_summaries.txt"""
import json, os, re, sys, threading, time
for extra in (os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "pylib"), os.environ.get("B23_PYLIB", "")):
    if extra and os.path.isdir(extra):
        sys.path.insert(0, extra)
import requests
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from winpty import PtyProcess

work, arm = sys.argv[1], sys.argv[2]
os.makedirs(work, exist_ok=True)
calls = []
lock = threading.Lock()
DROP = {"host", "content-length", "accept-encoding", "connection"}
SKIP = {"transfer-encoding", "content-length", "connection", "content-encoding"}
T0 = time.time()


def last_text(d):
    msgs = d.get("messages") or []
    if not msgs:
        return ""
    c = msgs[-1].get("content")
    if isinstance(c, list):
        c = " ".join(b.get("text", b.get("type", "")) for b in c if isinstance(b, dict))
    return re.sub(r"\s+", " ", str(c))[:90]


class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def forward(self, method, body=None):
        r = requests.request(method, "https://api.anthropic.com" + self.path, data=body, headers={k: v for k, v in self.headers.items() if k.lower() not in DROP}, stream=True, timeout=600)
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
        return r, tail.decode("utf-8", "replace")

    def do_GET(self):
        self.forward("GET")

    def do_POST(self):
        body = self.rfile.read(int(self.headers.get("content-length", 0)))
        rec = {"path": self.path.split("?")[0], "t": round(time.time() - T0)}
        try:
            d = json.loads(body)
            rec.update(model=d.get("model"), msgs=len(d.get("messages") or []), tools=len(d.get("tools") or []), last=last_text(d))
        except ValueError:
            pass
        r, t = self.forward("POST", body)
        g = lambda k, last=False: (lambda m: int(m[-1 if last else 0]) if m else 0)(re.findall(rf'"{k}":(\d+)', t))
        rec.update(status=r.status_code, input=g("input_tokens"), write=g("cache_creation_input_tokens"), read=g("cache_read_input_tokens"), out=g("output_tokens", True))
        with lock:
            calls.append(rec)


srv = ThreadingHTTPServer(("127.0.0.1", 0), H)
threading.Thread(target=srv.serve_forever, daemon=True).start()
env = {**os.environ, "ANTHROPIC_BASE_URL": "http://127.0.0.1:%d" % srv.server_address[1]}
if arm == "off":
    env["CLAUDE_CODE_AGENT_PROGRESS_SUMMARIES"] = "0"
p = PtyProcess.spawn("claude --model sonnet", cwd=work, env=env, dimensions=(40, 140))
buf = []


def rd():
    while True:
        try:
            buf.append(p.read(4096))
        except Exception:
            break


threading.Thread(target=rd, daemon=True).start()
text = lambda: re.sub(r"\x1b\[[0-9;?]*[A-Za-z]", "", "".join(buf))


def send(s):
    p.write(s)
    time.sleep(0.7)
    p.write("\r")


try:
    time.sleep(15)
    for _ in range(4):
        if re.search(r"Itrustthisfolder|I trust this folder", text()[-1500:], re.I):
            p.write("\x1b[B")
            time.sleep(1)
            p.write("\r")
            time.sleep(5)
    time.sleep(3)
    send('Use the Agent tool once with subagent_type lean-worker. Its whole job: run this with Bash and report the exit code: python -c "import time; time.sleep(150)" . Wait for its notification, then reply with the word DONE.')
    end = time.time() + 300
    while time.time() < end:
        tail = text()[-1200:]
        if re.search(r"Do you want|1\. Yes", tail):
            p.write("1")
            time.sleep(0.7)
            p.write("\r")
        time.sleep(5)
        with lock:
            if any("DONE" in c.get("last", "") for c in calls[1:]) and time.time() - T0 > 200:
                pass
    send("/exit")
    time.sleep(8)
finally:
    try:
        p.terminate(force=True)
    except Exception as e:
        print("kill", e)
    print("ARM", arm, "requests", len(calls))
    for c in calls:
        print(json.dumps(c))
    named = [c for c in calls if re.search(r"describe|summar|progress", c.get("last", ""), re.I)]
    print("ARM", arm, "summary-like", len(named), "tokens", sum(c.get("input", 0) + c.get("write", 0) + c.get("read", 0) for c in named), "all tokens", sum(c.get("input", 0) + c.get("write", 0) + c.get("read", 0) for c in calls))
