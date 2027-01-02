"""The dashboard: one page with a button for every string, the focus, tasks, sessions and the queue.

    deck serve [--port 8765]     prints the address to open (127.0.0.1 only, with a secret key in the link)
Max starts it. A Claude session cannot (it would be able to press Max's buttons).
"""
import html
import http.server
import secrets
import threading
import urllib.parse

from deck.base import core, store
from deck.work import flows
from deck.run import runner

RUNNING: dict = {}  # run name -> list of screen lines


def token() -> str:
    return store.secret("web_token", 18)


def _bg_run(name: str, args: dict) -> None:
    lines = RUNNING.setdefault(name, [])
    lines.clear()

    def go():
        try:
            runner.run(name, args, yes=True, by="max (button)", echo=lines.append)
        finally:
            lines.append("__end__")
    threading.Thread(target=go, daemon=True).start()


def _bg_queue(q: dict) -> None:
    why = runner.claim(q, pressed=True)
    if why:
        raise ValueError(why)
    lines = RUNNING.setdefault(core.queued(q)[0], [])
    lines.clear()

    def go():
        runner.run_queued(q, f"max (queue {q['id']})", lines.append)
        lines.append("__end__")
    threading.Thread(target=go, daemon=False).start()  # a stopped dashboard still ends this run and writes it down


def act(form: dict) -> str:
    with core.command(v for k, v in form.items() if k not in ("n", "step")):  # a step's button also sends its text: checked
        return _act(form)


def _act(form: dict) -> str:
    a, v = form.get("a", ""), form.get("v", "")
    if a == "run":
        args = dict(x.split("=", 1) for x in form.get("args", "").split() if "=" in x)
        _bg_run(v, args)
        return f"started {v}"
    if a == "runq":
        q = next((q for q in core.state()["queue"] if q["id"] == v), None)
        if q is None:
            return f"no queue item {v} (dropped or done already)"
        _bg_queue(q)
        return f"running {v}"
    table = {"start": ("task_start", "tid"), "done": ("task_done", "tid"), "park": ("task_park", "tid"),
             "hold": ("session_hold", "sid"), "wake": ("session_wake", "sid"), "forget": ("session_end", "sid"),
             "approve": ("queue_set", "qid"), "drop": ("queue_set", "qid"), "focus": ("focus_set", "project")}
    if a == "done":
        from deck.commands import done
        said: list = []
        t = core._task(core.state(), v)
        code, why = done.gate(core.state(), v, said.append, yes=True)
        if code:
            return f"{why}: {''.join(said[-1:])}"
        v = core.still(t)[0]
    if a in table:
        name, key = table[a]
        extra = {"status": "approved"} if a == "approve" else {"status": "dropped"} if a == "drop" else {}
        return core.change(name, **{key: v}, **extra)
    if a == "addtask" and form.get("title"):
        paths = [x for x in form.get("paths", "").replace(",", " ").split() if x]
        steps, fname = [], form.get("flow", "")
        if fname:
            f = flows.get(fname)
            steps, paths = list(f.get("steps", [])), paths or list(f.get("paths", []))
        return core.change("task_add", title=form["title"], paths=paths, steps=steps, flow=fname)
    if a == "tick":
        t = core._task(core.state(), v)
        nxt = core.next_step(t)
        if form.get("n"):  # the step the button named: the page can be older than the task (a page of an older Deck: no n)
            st = core.step_at(t, form["n"])
            if not st or st["done"] or st["text"].split() != form.get("step", "").split():  # split: a form sends \n as \r\n
                return f"{t['id']} step {form['n']} was ticked or changed since this page was drawn; nothing was ticked"
            nxt = (int(form["n"]), st)
        return core.tick(t["id"], nxt[0]) if nxt else f"{t['id']}: all steps done"
    if a == "handoff" and form.get("text"):
        return core.change("handoff", tid=v, who="max", text=form["text"])
    if a == "name" and form.get("label"):
        return core.change("session_name", sid=v, label=form["label"])
    if a == "log" and form.get("text"):
        return core.change("log_add", who="max", text=form["text"])
    if a == "sync":
        return core.sync()
    if a in ("archive", "restore") and v:
        from deck.remember import memory
        add, rem = ([memory.ARCHIVED], []) if a == "archive" else ([], [memory.ARCHIVED])
        return core.change("note_tag", key=v, add=add, remove=rem)
    if a == "distil":
        from deck.remember import memory
        return "; ".join(memory.distil(core.state(), core.change)) or "no group of 3+ similar episodes yet"
    if a == "autorun":
        cfg = store.config()
        cfg["autorun"] = v == "on" if v else not cfg.get("autorun")  # what the button said, not the other of what is now
        store.save_config(cfg)
        return f"autorun {'ON' if cfg['autorun'] else 'off'}"
    if a == "rebirth":
        from deck.handoff import cycle
        from deck.sessions import live
        se = (live.call("state", wait_ms=800).get("state", {}).get("sessions") or {}).get(v) or {}
        if not se:
            return f"no live session {v[:8]}"
        return cycle.rebirth(v, se.get("cwd") or "", se.get("model") or "", se.get("effort") or "", se.get("pid") or 0)
    if a in ("tell", "retire", "yield", "give"):
        import io
        from contextlib import redirect_stdout
        from deck.base import cli
        buf = io.StringIO()
        with redirect_stdout(buf):
            cli.main([a, v] + ([form.get("text", "")] if a == "tell" else []))
        return buf.getvalue().strip()[:2000]
    return "?"


def _memory_html(s: dict, k: str, btn) -> str:
    """Memory health (roadmap step 5): what is used, cold, stale or duplicated, and one click to archive."""
    from deck.remember import memory
    e = html.escape
    rows = memory.health(s, 30)
    out = ["<h2>Memory</h2>", "<pre>" + e(memory.report_text(memory.report(s)) + "\n" + memory.eval_text(memory.evaluate()))
           + "</pre>", btn("distil", "all", "distil lessons"), "<table>"]
    for r in rows:
        act = btn("restore", r["key"], "restore") if "archived" in r["flags"] else btn("archive", r["key"], "archive")
        out.append(f"<tr><td><b>{e(r['key'])}</b><br><small>{r['kind']}</small></td><td>{r['used']}/{r['shown']}</td>"
                   f"<td>{e(', '.join(r['flags']))}</td><td><small>{e(r['text'])}</small></td><td>{act}</td></tr>")
    return "".join(out) + "</table>"


def _live_html(k: str) -> str:
    """The live link's view: who holds the slot, each session's context size, tell / retire / yield."""
    from deck.sessions import live
    e = html.escape
    try:
        got = live.call("state", wait_ms=800).get("state", {})
    except (OSError, ValueError):
        return "<h2>Live</h2><div>live link not running (deck live)</div>"
    rows = ["<h2>Live</h2>", *(f"<div>{e(ln)}</div>" for ln in live.slot_lines(got)), "<table>"]
    form = lambda a, sid, extra="", label="": (f'<form method=post action="/act"><input type=hidden name=k value="{k}">'  # noqa: E731
                                               f'<input type=hidden name=a value="{a}"><input type=hidden name=v value="{e(sid)}">'
                                               f'{extra}<button>{label}</button></form>')
    from deck.sessions import cpu
    sched = {r["sid"]: r for r in cpu.table(got)}  # deck cpu: need, verdict and why per session
    for sid, v in sorted(got.get("sessions", {}).items(), key=lambda kv: -(kv[1].get("seen") or 0)):
        c = sched.get(sid, {})
        rows.append(f"<tr><td>{e(sid[:8])}</td><td>{e(v.get('state') or '')}</td><td>{(v.get('ctx') or 0) // 1000}k"
                    + f" / need {c.get('need', 0) // 1000}k"
                    + (f" <b class=held title='{e(c.get('why', ''))}'>{e(c['verdict'])}</b>"
                       if c.get("verdict") in ("rebirth", "swap", "heavy") else "") + "</td><td>"
                    + form("tell", sid, "<input type=text name=text placeholder='instruction'>", "tell")
                    + form("rebirth", sid, "", "⟳ rebirth") + form("give", sid, "", "give slot") + form("yield", sid, "", "pass slot") + form("retire", sid, "", "retire") + "</td></tr>")
    return "\n".join(rows) + "</table>"


def page(k: str, flash: str = "") -> str:
    runner.end_cut_off()
    s = core.state()
    e = html.escape
    btn = lambda a, v, label, **more: (f'<form method=post action="/act"><input type=hidden name=k value="{k}">'  # noqa: E731
                               f'<input type=hidden name=a value="{a}"><input type=hidden name=v value="{e(v)}">'
                               + "".join(f'<input type=hidden name={x} value="{e(str(y))}">' for x, y in more.items()) +
                               f'<button>{label}</button></form>')
    busy = any(x and x[-1] != "__end__" for x in RUNNING.values())
    out = ["<!doctype html><meta charset=utf-8><title>Deck</title>",
           '<meta http-equiv=refresh content=3>' if busy else "",
           "<style>body{font:14px system-ui;margin:20px;max-width:1100px;background:#111;color:#ddd}"
           "h2{margin:18px 0 6px;color:#9cf}table{border-collapse:collapse;width:100%}td{padding:3px 8px;"
           "border-bottom:1px solid #333;vertical-align:top}form{display:inline}button{margin:1px;background:#2a4;"
           "color:#fff;border:0;padding:4px 10px;border-radius:4px;cursor:pointer}pre{background:#000;padding:8px;"
           "white-space:pre-wrap;max-height:300px;overflow:auto}.held{color:#f96}.working{color:#6f6}"
           "input[type=text]{background:#222;color:#ddd;border:1px solid #444;padding:4px}</style>",
           f"<h1>Deck</h1><div>{e(flash)}</div>", f"<pre>{e(core.board_text(core.board(s)))}</pre>",
           btn("sync", "", "sync with GitHub"), btn("quit", "", "stop dashboard"),
           btn("autorun", *(("off", "autorun ON: turn off") if store.config().get("autorun") else ("on", "autorun off: turn on")))]
    out.append(_live_html(k))
    out.append("<h2>Strings</h2><table>")
    for name, spec in runner.all_strings().items():
        tags = " ".join(x for x in (spec.get("where", "any"), "confirm" if spec.get("confirm") else "",
                                    ("locks: " + ",".join(spec.get("locks", []))) if spec.get("locks") else "") if x)
        live = RUNNING.get(name)
        out.append(f"<tr><td>{btn('run', name, '▶ ' + e(name))}</td><td>{e(spec.get('about', ''))}<br><small>{e(tags)}"
                   f" · {len(spec.get('steps', []))} steps</small>"
                   + (f"<pre>{e(chr(10).join(x for x in live if x != '__end__'))}</pre>" if live else "") + "</td></tr>")
    out.append("</table><h2>Queue</h2><table>")
    for q in s["queue"]:
        acts = (btn("runq", q["id"], "run now") + btn("approve", q["id"], "approve") + btn("drop", q["id"], "drop")
                if q["status"] == "waiting" else btn("drop", q["id"], "clear") if q["status"] != "running" else "")
        out.append(f"<tr><td>{q['id']}</td><td>{e(q['string'])}</td><td>{e(q['by'])}</td><td>{q['status']}</td>"
                   f"<td>{acts}<pre>{e(q.get('result', ''))}</pre></td></tr>" if q.get("result") else
                   f"<tr><td>{q['id']}</td><td>{e(q['string'])}</td><td>{e(q['by'])}</td><td>{q['status']}</td><td>{acts}</td></tr>")
    out.append("</table><h2>Tasks</h2><table>")
    for t in s["tasks"]:
        if t["status"] == "done" and t["project"] != s["focus"]:
            continue
        d = sum(x["done"] for x in t["steps"])
        nxt = core.next_step(t)
        acts = "" if t["status"] == "done" else (btn("start", t["id"], "start") if t["status"] != "active" else
                                                   btn("done", t["id"], "done") + btn("park", t["id"], "park") +
                                                   (btn("tick", t["id"], f"✓ step {nxt[0]}", n=nxt[0], step=nxt[1]["text"]) if nxt else "") +
                                                   (btn("run", nxt[1]["run"], "▶ " + e(nxt[1]["run"])) if nxt and nxt[1].get("run") else "") +
                                                   f'<form method=post action="/act"><input type=hidden name=k value="{k}">'
                                                   f'<input type=hidden name=a value=handoff><input type=hidden name=v value="{t["id"]}">'
                                                   f'<input type=text name=text size=24 placeholder="handoff"><button>save</button></form>')
        out.append(f"<tr><td>{t['id']}</td><td>{e(t['title'])}<br><small>{e(t['project'])} · {d}/{len(t['steps'])} steps"
                   f"{' · only ' + e(', '.join(t['paths'])) if t['paths'] else ''}</small></td><td>{t['status']}</td>"
                   f"<td>{acts}</td></tr>")
    out.append(f'</table><form method=post action="/act"><input type=hidden name=k value="{k}">'
               f'<input type=hidden name=a value=addtask><input type=text name=title placeholder="new task" size=40>'
               f'<input type=text name=paths placeholder="only these paths (globs)" size=30>'
               f'<select name=flow><option value="">no flow</option>'
               + "".join(f"<option>{e(n)}</option>" for n in flows.all_flows()) + '</select><button>add</button></form>')
    out.append("<h2>Sessions</h2><table>")
    for sid, se in s["sessions"].items():
        where = (f'<a href="{e(se["link"])}" style="color:#9cf">open</a>' if se.get("link") else
                 f"<code>claude --resume {e(sid)}</code>")
        acts = btn("wake", sid, "wake") if se["status"] == "held" else btn("hold", sid, "hold")
        name_form = (f'<form method=post action="/act"><input type=hidden name=k value="{k}"><input type=hidden name=a value=name>'
                     f'<input type=hidden name=v value="{e(sid)}"><input type=text name=label size=8 placeholder="label">'
                     f'<button>name</button></form>')
        out.append(f"<tr><td>{sid[:8]}<br><b>{e(se.get('label', ''))}</b></td><td>{se.get('kind')}</td><td class={se['status']}>{se['status']}"
                   f"<br><small>{e(se.get('reason', ''))}</small></td><td>{se.get('task') or '-'}</td><td>{where}</td>"
                   f"<td>{acts}{btn('forget', sid, 'forget')}{name_form}</td></tr>")
    out.append("</table>")
    out.append(_memory_html(s, k, btn))
    out.append("<h2>Projects</h2>")
    for p, info in s["projects"].items():
        out.append(f"<div>{'★ ' if p == s['focus'] else ''}<b>{e(p)}</b> — {e(info.get('goal', ''))} "
                   f"{'' if p == s['focus'] else btn('focus', p, 'make focus')}</div>")
    out.append("<h2>Recent runs</h2><table>")
    for r in reversed(s["runs"][-10:]):
        out.append(f"<tr><td>{'ok' if r['ok'] else 'FAILED'}</td><td>{e(r['string'])}</td><td>{r['secs']}s</td>"
                   f"<td>{e(r.get('by', ''))} @ {e(r.get('host', ''))}</td><td><small>{e(r['id'])}</small></td></tr>")
    out.append("</table><h2>Log</h2><pre>" + e("\n".join(f"{x['t']} {x['who']}: {x['text']}" for x in s["log"][-15:]))
               + f'</pre><form method=post action="/act"><input type=hidden name=k value="{k}">'
               f'<input type=hidden name=a value=log><input type=text name=text size=60 placeholder="note to the log">'
               f"<button>log</button></form>")
    return "".join(out)


class Handler(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _ok(self, k: str) -> bool:
        if k and secrets.compare_digest(k, token()):
            return True
        self.send_response(403)
        self.end_headers()
        self.wfile.write(b"wrong key: use the link deck serve printed")
        return False

    def _send(self, body: str) -> None:
        b = body.encode(errors="replace")  # half an emoji in a stored text
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def do_GET(self):
        q = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
        k = q.get("k", [""])[0]
        if self._ok(k):
            self._send(page(k, q.get("m", [""])[0]))

    def do_POST(self):
        n = int(self.headers.get("Content-Length", 0))
        form = {a: b[0] for a, b in urllib.parse.parse_qs(self.rfile.read(n).decode()).items()}
        if urllib.parse.urlparse(self.path).path != "/act":  # the one address a session's calls are watched for (askfirst)
            self.send_error(404, "buttons post to /act")
            return
        k = form.get("k", "")
        if not self._ok(k):
            return
        if form.get("a") == "quit":
            self._send("Deck dashboard stopped. Double-click the Deck icon to start it again.")
            threading.Thread(target=self.server.shutdown, daemon=True).start()
            return
        try:
            msg = act(form)
        except Exception as ex:
            msg = f"error: {ex}"
        self.send_response(303)
        said = urllib.parse.quote(str(msg), errors="replace")
        self.send_header("Location", f"/?k={k}&m={said}")
        self.end_headers()


def serve(port: int = 8765, worker_every: float = 0) -> None:
    if runner.is_agent():
        raise SystemExit("deck serve is the user's: start it yourself in a terminal (a Claude session may not).")
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", port), Handler)
    if worker_every:
        threading.Thread(target=runner.worker, kwargs={"every": worker_every, "echo": lambda x: None},
                         daemon=True).start()
    from deck.sessions import live
    print(live.start_background())
    print(f"Deck: http://127.0.0.1:{port}/?k={token()}   (Ctrl+C stops it)")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    srv.server_close()  # a queued run may go on: the next dashboard can have the port
