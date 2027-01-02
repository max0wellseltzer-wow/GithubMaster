"""The control server: the phone page, its API, live updates, task pages and a read-only share link.

    deck control serve [--port 8767] [--lan]     --lan: reachable from a phone on the same Wi-Fi
    deck share [--hours 24] | deck share --off   a read-only link to the board (no buttons, expires)

Routes: /phone/ (the page), /api/inbox, /api/card, /api/run (POST; web/desktop tokens), /events (server-sent:
inbox changes and run output, live), /task/ID (one page per task), /timeline (every card and log line), /rail
(open tasks as tickets, main and side quests), /share/KEY (read-only). Every route but the
static page and /share needs a surface token (deck phone token [phone|web|desktop]) in X-Deck-Control or ?token=.
"""
import html
import http.server
import json
import os
import re
import secrets
import socket
import threading
import time
import urllib.parse

from deck.interfaces import control, phone
from deck.base import core, store
from deck.run import runner

STATIC = {"index.html": "text/html; charset=utf-8", "manifest.json": "application/manifest+json",
          "sw.js": "text/javascript", "icon.svg": "image/svg+xml"}
RUNS: dict = {}  # name -> {"lines": [...], "done": bool}
_LOCK = threading.Lock()
_PAUSE = threading.Event()  # never set: wait() is a sleep of its own


def share_on(hours: float = 24) -> str:
    if runner.is_agent():
        return "deck share: the user's switch"
    key = secrets.token_urlsafe(12)
    control._put("share.json", {"key": key, "until": time.time() + hours * 3600})
    return f"read-only board: http://<this machine>:8767/share/{key}  (until {time.strftime('%H:%M', time.localtime(time.time() + hours * 3600))}; " \
           "needs deck control serve, --lan for others on the network; deck share --off ends it)"


def share_off() -> str:
    control._put("share.json", {})
    return "share link off"


def _share_ok(key: str) -> bool:
    sh = control._local("share.json", {})
    return bool(sh.get("key")) and secrets.compare_digest(sh["key"], key) and time.time() < sh.get("until", 0)


def start_run(name: str, surface: str) -> str:
    with _LOCK:
        if RUNS.get(name) and not RUNS[name]["done"]:
            return f"{name} is already running"
        RUNS[name] = {"lines": [], "done": False}
    rec = RUNS[name]

    def go():
        try:
            code = runner.run(name, {}, yes=True, by=f"max ({surface})", echo=rec["lines"].append)
            rec["lines"].append(f"exit {code}")
        except Exception as e:  # shown in the stream, never a dead thread with no word
            rec["lines"].append(f"failed: {type(e).__name__}: {e}")
        rec["done"] = True
    threading.Thread(target=go, daemon=True).start()
    return f"started {name}"


def _links(text: str) -> str:
    esc = html.escape(text)
    return re.sub(r"(https?://[^\s<&]+)", r'<a href="\1">\1</a>', esc)


def task_page(tid: str) -> str:
    s = core.state()
    t = core._task(s, tid)
    e = html.escape
    steps = "".join(f"<li>{'&#10003;' if x['done'] else '&#9675;'} {e(x['text'])}"
                    + (f" <code>runs {e(x['run'])}</code>" if x.get("run") else "") + "</li>" for x in t["steps"])
    hos = "".join(f"<li><b>{e(h['who'])}</b> {e(h['t'])}: {_links(h['text'])}</li>"
                  for h in reversed(t.get("handoffs") or []))
    strings = {x.get("run") for x in t["steps"] if x.get("run")} | ({t["gate"]} if t.get("gate") else set())
    runs = "".join(f"<li>{'ok' if r['ok'] else 'FAILED'} {e(r['string'])} {r['secs']}s by {e(str(r.get('by', '')))}</li>"
                   for r in s["runs"] if r["string"] in strings)
    logs = "".join(f"<li>{e(x['t'][5:16])} {e(x['who'])}: {_links(x['text'])}</li>"
                   for x in s["log"] if t["id"] in x["text"].split() or f"{t['id']}:" in x["text"])
    notes = "".join(f"<li><b>{e(k)}</b> {_links(n['text'][:300])}</li>" for k, n in s["notes"].items()
                    if f"task:{t['id']}" in (n.get("tags") or []))
    cards = "".join(f"<li>{e(c['id'])} {e(c['by'])} {e(c['verb'])}: {e(c['result'][:100])}</li>"
                    for c in control._c(s)["cards"] if c["params"].get("task") == t["id"])
    sec = lambda h, body: f"<h2>{h}</h2><ul>{body}</ul>" if body else ""  # noqa: E731
    return _page(f"{t['id']} {t['title']}", f"<h1>{e(t['id'])} {e(t['title'])}</h1><p>{e(t['status'])} · project "
                 f"{e(t['project'])} · paths {e(' '.join(t['paths']) or '-')}</p>"
                 + (f"<p><i>why: {e(t['intent'])}</i></p>" if t.get("intent") else "")
                 + sec("Steps", steps) + sec("Handoffs", hos) + sec("Runs", runs) + sec("Log", logs)
                 + sec("Notes", notes) + sec("Actions", cards))


def timeline_page(n: int = 120) -> str:
    """Conductor's score (IDEAS #111): every action card and log line on one timeline, newest first."""
    s = core.state()
    e = html.escape
    rows = [(c["t"], c["by"], f"{c['verb']} {' '.join(f'{k}={v}' for k, v in c['params'].items())[:80]}",
             ("ok" if c["ok"] else "NO") + (" undone" if c.get("undone") else ""), c["from"])
            for c in control._c(s)["cards"]] + [(x["t"], x["who"], x["text"], "", "log") for x in s["log"]]
    rows.sort(key=lambda r: r[0], reverse=True)
    body = "".join(f"<tr><td>{e(t[5:16])}</td><td>{e(f)}</td><td>{e(w)}</td><td>{_links(x)}</td><td>{e(o)}</td></tr>"
                   for t, w, x, o, f in rows[:n])
    return _page("Deck timeline", "<h1>Timeline</h1><table><tr><th>when</th><th>from</th><th>who</th><th>what</th>"
                 f"<th></th></tr>{body}</table>")


def rail_page(tok: str = "") -> str:
    """Ticket rail (#127) and quest log (#75): open tasks as tickets with time since start; the focus project's
    tasks are the main quest, other projects' are side quests. tok: the token in the address the page was opened with;
    its links carry it on, as a browser sends it no other way."""
    s = core.state()
    e = html.escape
    now, with_ = store.now(), f"?token={urllib.parse.quote(tok)}" if tok else ""

    def ticket(t):
        nxt = core.next_step(t)
        age = core.minutes_since(t["started"], now) if t.get("started") else 0
        dur = f"{age / 60:.1f} h" if age >= 60 else f"{age:.0f} min"
        return (f"<div style='background:#1d1d1d;border-radius:8px;padding:8px;margin:6px 0'><b><a href='/task/"
                f"{e(t['id'])}{with_}'>{e(t['id'])}</a> {e(t['title'])}</b><br>{e(t['status'])}"
                + (f" · {dur} since start" if t.get("started") else "")
                + f" · {sum(x['done'] for x in t['steps'])}/{len(t['steps'])}"
                + (f"<br>next: {e(nxt[1]['text'])}" if nxt else "") + "</div>")
    open_ = [t for t in s["tasks"] if t["status"] != "done"]
    main = [t for t in open_ if t["project"] == s["focus"]]
    side = [t for t in open_ if t["project"] != s["focus"]]
    order = {"active": 0, "todo": 1, "parked": 2}
    main.sort(key=lambda t: (order.get(t["status"], 3), t.get("started", "")))
    return _page("Deck rail", f"<h1>Main quest: {e(s['focus'] or '-')}</h1>" + "".join(map(ticket, main))
                 + ("<h2>Side quests</h2>" + "".join(map(ticket, side)) if side else ""))


def share_page() -> str:
    s = core.state()
    g = control.glance(s)
    return _page("Deck (read-only)", f"<h1>Deck board</h1><p>{html.escape(control.glance_text(g))}</p>"
                 f"<pre>{html.escape(core.board_text(core.board(s)))}</pre><p><i>read-only link</i></p>")


def queue_page(qid: str) -> str:
    """Tracking number (#171): one queued run's status, and its runs since it was queued."""
    s = core.state()
    q = next((x for x in s["queue"] if x["id"] == qid.upper()), None)
    if q is None:
        raise KeyError(f"no {qid} in the queue (finished ones are kept 20 deep)")
    e = html.escape
    runs = "".join(f"<li>{'ok' if r['ok'] else 'FAILED'} {e(r['id'])} {r['secs']}s on {e(str(r.get('host', '')))}</li>"
                   for r in s["runs"] if r["string"] == core.queued(q)[0] and str(r.get("t", "")) >= str(q.get("t", "")))
    return _page(f"{q['id']} {q['string']}", f"<h1>{e(q['id'])} {e(q['string'])}</h1><p><b>{e(q['status'])}</b> · by "
                 f"{e(str(q.get('by', '')))} · where {e(q.get('where', 'any'))} · queued {e(str(q.get('t', '')))}</p>"
                 + (f"<p>{e(str(q['result']))}</p>" if q.get("result") else "")
                 + (f"<h2>Runs</h2><ul>{runs}</ul>" if runs else ""))


def _page(title: str, body: str) -> str:
    return (f"<!DOCTYPE html><html><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,"
            f"initial-scale=1'><title>{html.escape(title)}</title><style>body{{font:16px system-ui;max-width:860px;"
            f"margin:auto;padding:12px;background:#111;color:#eee}}a{{color:#8ab4f8}}pre{{white-space:pre-wrap}}"
            f"</style></head><body>{body}</body></html>")


class Handler(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _surface(self, q: dict) -> str:
        tok = self.headers.get("X-Deck-Control") or (q.get("token") or [""])[0]
        return control.surface_of(tok)

    def _send(self, code: int, body, ctype: str = "application/json") -> None:
        data = body if isinstance(body, bytes) else (json.dumps(body, ensure_ascii=False) if not isinstance(body, str)
                                                      else body).encode(errors="replace")  # half an emoji
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        u = urllib.parse.urlparse(self.path)
        q = urllib.parse.parse_qs(u.query)
        p = u.path
        if p in ("/", "/phone"):
            self.send_response(302)
            self.send_header("Location", "/phone/" + (f"?{u.query}" if u.query else ""))
            self.end_headers()
            return
        if p.startswith("/phone/"):
            name = p[len("/phone/"):] or "index.html"
            if name not in STATIC:
                return self._send(404, {"error": "no such file"})
            with open(os.path.join(os.path.dirname(phone.PAGE), name), "rb") as f:
                return self._send(200, f.read(), STATIC[name])
        if p.startswith("/share/"):
            if not _share_ok(p[len("/share/"):]):
                return self._send(403, _page("Deck", "<p>this link has ended</p>"), "text/html; charset=utf-8")
            return self._send(200, share_page(), "text/html; charset=utf-8")
        surface = self._surface(q)
        if not surface:
            return self._send(401, {"error": "token needed: deck phone token on the PC"})
        if p == "/api/inbox":
            return self._send(200, phone.snapshot(surface=surface))
        if p.startswith("/task/"):
            try:
                return self._send(200, task_page(p[len("/task/"):]), "text/html; charset=utf-8")
            except KeyError as e:
                return self._send(404, _page("Deck", html.escape(str(e))), "text/html; charset=utf-8")
        if p.startswith("/q/"):
            try:
                return self._send(200, queue_page(p[len("/q/"):]), "text/html; charset=utf-8")
            except KeyError as e:
                return self._send(404, _page("Deck", html.escape(str(e))), "text/html; charset=utf-8")
        if p == "/events":
            return self._events(surface)
        if p == "/timeline":
            return self._send(200, timeline_page(), "text/html; charset=utf-8")
        if p == "/rail":
            return self._send(200, rail_page((q.get("token") or [""])[0]), "text/html; charset=utf-8")
        return self._send(404, {"error": "no route"})

    def _events(self, surface: str):
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        last, sent = "", {}
        try:
            for _ in range(2400):  # about an hour; the page reconnects
                snap = phone.snapshot(surface=surface)
                key = json.dumps({k: snap[k] for k in ("glance", "items")}, sort_keys=True)
                if key != last:
                    last = key
                    self.wfile.write(f"event: inbox\ndata: {json.dumps(snap, ensure_ascii=False)}\n\n".encode(errors="replace"))
                for name, rec in list(RUNS.items()):
                    n = sent.get(name, 0)
                    if len(rec["lines"]) > n:
                        self.wfile.write(f"event: run\ndata: {json.dumps({'name': name, 'lines': rec['lines'][n:], 'done': rec['done']})}\n\n".encode())
                        sent[name] = len(rec["lines"])
                self.wfile.write(b": tick\n\n")
                self.wfile.flush()
                _PAUSE.wait(1.5)  # not time.sleep: a test that mocks sleep elsewhere never sees this thread
        except (BrokenPipeError, ConnectionResetError, OSError):
            return

    def do_POST(self):
        u = urllib.parse.urlparse(self.path)
        q = urllib.parse.parse_qs(u.query)
        if self.headers.get("Content-Type", "").split(";")[0] != "application/json":
            return self._send(415, {"error": "JSON only"})
        try:
            body = json.loads(self.rfile.read(min(int(self.headers.get("Content-Length", 0)), 65536)) or b"{}")
        except (ValueError, RecursionError):
            body = None
        if not isinstance(body, dict):
            return self._send(400, {"error": "bad JSON: one object is needed"})
        tok = self.headers.get("X-Deck-Control") or body.get("token") or (q.get("token") or [""])[0]
        surface = control.surface_of(tok)
        if not surface:
            return self._send(401, {"error": "token needed: deck phone token on the PC"})
        if u.path == "/api/card":
            return self._send(200, phone.apply_card({**body, "token": tok}))
        if u.path == "/api/run":
            if surface == "phone":
                return self._send(403, {"ok": False, "text": "a phone queues strings (verb run); it does not run them"})
            return self._send(200, {"ok": True, "text": start_run(str(body.get("name", "")), surface)})
        return self._send(404, {"error": "no route"})


def lan_ip() -> str:
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("10.255.255.255", 1))
            return s.getsockname()[0]
    except OSError:
        return "127.0.0.1"


def server(port: int = 8767, lan: bool = False):
    srv = http.server.ThreadingHTTPServer(("0.0.0.0" if lan else "127.0.0.1", port), Handler)
    srv.daemon_threads = True
    return srv


def serve(port: int = 8767, lan: bool = False) -> int:
    if runner.is_agent():
        print("deck control serve: the user starts it (a session could press the user's buttons)")
        return 2
    toks = control.tokens()
    tok = next((k for k, v in toks.items() if v == "phone"), "") or control.make_token("phone")
    host = lan_ip() if lan else "127.0.0.1"
    print(f"Deck control on http://{host}:{port}/phone/\nOn the phone, open once (it keeps the token, then drops it "
          f"from the address):\n  http://{host}:{port}/phone/?token={tok}\nGlance view: add &glance=1. Ctrl+C stops.",
          flush=True)
    srv = server(port, lan)

    def plans():  # if-then plans, the jidoka nudge and the wire, every 15 s while the server runs
        from deck.work import autopilot
        while True:
            time.sleep(15)
            try:
                autopilot.tick()
            except Exception as e:  # a bad plan must not stop the server; say it once per tick
                print(f"plans: {type(e).__name__}: {e}", flush=True)
    threading.Thread(target=plans, daemon=True).start()
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    return 0
