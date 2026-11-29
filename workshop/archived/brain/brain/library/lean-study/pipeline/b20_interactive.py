"""b20_interactive.py: drive an interactive claude TUI in a hidden ConPTY through a logging pass-through proxy (127.0.0.1, no headers logged)."""
import json, os, re, sys, threading, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "pylib"))
import requests
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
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
        rec = {"path": self.path.split("?")[0], "t": round(time.time() - T0)}
        try:
            d = json.loads(body)
            s = d.get("system")
            st = s if isinstance(s, str) else " ".join(b.get("text", "") for b in (s or []) if isinstance(b, dict))
            rec.update(model=d.get("model"), msgs=len(d.get("messages") or []), tools=len(d.get("tools") or []), chars=len(body), sys=re.sub(r"\s+", " ", st)[:110])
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


T0 = time.time()
srv = ThreadingHTTPServer(("127.0.0.1", 0), H)
threading.Thread(target=srv.serve_forever, daemon=True).start()
from winpty import PtyProcess
env = {**os.environ, "ANTHROPIC_BASE_URL": "http://127.0.0.1:%d" % srv.server_address[1]}
p = PtyProcess.spawn("claude --model sonnet", cwd=work, env=env, dimensions=(40, 140))
print("pid", p.pid, flush=True)
buf = []


def rd():
    while True:
        try:
            buf.append(p.read(4096))
        except Exception:
            break


threading.Thread(target=rd, daemon=True).start()


def text():
    return re.sub(r"\x1b\[[0-9;?]*[A-Za-z]", "", "".join(buf))


def wait_calls(n, t):
    e = time.time() + t
    while time.time() < e:
        with lock:
            if len(calls) >= n:
                return True
        time.sleep(1)
    return False


def send(s):
    p.write(s)
    time.sleep(0.7)
    p.write("\r")


try:
    time.sleep(12)
    for _ in range(4):
        if re.search(r"Itrustthisfolder|I trust this folder", text()[-1500:], re.I):
            p.write("\x1b[B")
            time.sleep(1)
            p.write("\r")
            time.sleep(5)
    time.sleep(3)
    send("Reply with the single word OK.")
    wait_calls(1, 90)
    time.sleep(15)
    send("Run python --version with Bash and tell me the result in a few words.")
    time.sleep(8)
    for _ in range(6):
        if re.search(r"Do you want|1\. Yes", text()[-1200:]):
            p.write("1")
            time.sleep(0.7)
            p.write("\r")
            time.sleep(5)
    time.sleep(40)
    print("idle 90 start", round(time.time() - T0), flush=True)
    time.sleep(90)
    send("/exit")
    time.sleep(8)
finally:
    open(os.path.join(work, "..", "screen_b20.txt"), "w", encoding="utf8").write(text()[-4000:])
    try:
        p.terminate(force=True)
    except Exception as e:
        print("kill", e)
    for i, c in enumerate(calls, 1):
        print(i, json.dumps(c))
    print("other", other)
