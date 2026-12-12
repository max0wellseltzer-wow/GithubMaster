"""proxytest.py: run one headless session through a local pass-through and log what is really sent: how many API calls, which
models, how big each part of the request is, and the billed usage. Listens on 127.0.0.1 only. Never reads or logs request
headers beyond forwarding them, and stores no credentials. usage: python -I proxytest.py <out_dir>"""
import json, os, re, subprocess, sys, threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "pylib"))
import requests
out = sys.argv[1]
os.makedirs(out, exist_ok=True)
log = open(os.path.join(out, "calls.jsonl"), "w", encoding="utf-8")
lock = threading.Lock()
saved = []
DROP = {"host", "content-length", "accept-encoding", "connection"}
SKIP = {"transfer-encoding", "content-length", "connection", "content-encoding"}


def size(x):
    return len(json.dumps(x, ensure_ascii=False))


class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_POST(self):
        body = self.rfile.read(int(self.headers.get("content-length", 0)))
        rec = {"path": self.path.split("?")[0]}
        try:
            d = json.loads(body)
            sysm = d.get("system")
            blocks = sysm if isinstance(sysm, list) else [sysm] if sysm else []
            tools = d.get("tools") or []
            msgs = d.get("messages") or []
            rec.update(model=d.get("model"), max_tokens=d.get("max_tokens"), system_chars=size(sysm), system_blocks=[size(b) for b in blocks],
                       tools=len(tools), tools_chars=size(tools), deferred=sum(1 for t in tools if t.get("defer_loading")),
                       top_tools=sorted(((size(t), t.get("name")) for t in tools), reverse=True)[:12], messages=len(msgs),
                       messages_chars=size(msgs), thinking=str(d.get("thinking"))[:60], effort=str(d.get("output_config"))[:80])
            if "/messages" in self.path and "count_tokens" not in self.path:
                with lock:
                    if len(saved) < 6:
                        saved.append(1)
                        with open(os.path.join(out, f"request{len(saved)}.json"), "w", encoding="utf-8") as f:
                            json.dump({k: d.get(k) for k in ("model", "system", "messages")} | {"tool_names": [t.get("name") for t in tools]}, f, indent=1)
        except ValueError:
            rec["unparsed"] = len(body)
        hdr = {k: v for k, v in self.headers.items() if k.lower() not in DROP}
        r = requests.post("https://api.anthropic.com" + self.path, data=body, headers=hdr, stream=True, timeout=300)
        self.send_response(r.status_code)
        for k, v in r.headers.items():
            if k.lower() not in SKIP:
                self.send_header(k, v)
        self.send_header("Connection", "close")
        self.end_headers()
        tail = b""
        for chunk in r.iter_content(8192):
            self.wfile.write(chunk)
            self.wfile.flush()
            tail = (tail + chunk)[-200000:]
        text = tail.decode("utf-8", "replace")
        us = re.findall(r'"usage":\s*(\{.*?\})\s*[,}]', text)
        rec.update(status=r.status_code, usage=us[:1] + us[-1:] if us else None)
        with lock:
            log.write(json.dumps(rec) + "\n")
            log.flush()


srv = ThreadingHTTPServer(("127.0.0.1", 0), H)
port = srv.server_address[1]
threading.Thread(target=srv.serve_forever, daemon=True).start()
env = {**os.environ, "ANTHROPIC_BASE_URL": f"http://127.0.0.1:{port}", "MSYS_NO_PATHCONV": "1"}
for name, prompt, extra in (("thinking then a tool", "First reason carefully, step by step, to find how many primes lie below 300 and what they sum to. Then run the shell command: git status --short .claude/agents   and finally reply with the count, the sum and OK.", ["--allowedTools", "Bash(git status:*)"]),):
    p = subprocess.run(["claude", "-p", prompt, "--model", "opus", "--output-format", "json", "--no-session-persistence"] + extra, cwd=r"C:\Autotrade", env=env,
                       capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=300, stdin=subprocess.DEVNULL)
    try:
        r = json.loads(p.stdout)
        print(name, "result", str(r.get("result"))[:40], "usd", round(r.get("total_cost_usd", 0), 4), "turns", r.get("num_turns"), list((r.get("modelUsage") or {}).keys()))
    except ValueError:
        print(name, "NO-JSON", p.stdout[:200], p.stderr[:200])
    with lock:
        log.write(json.dumps({"session_end": name}) + "\n")
        log.flush()
srv.shutdown()
