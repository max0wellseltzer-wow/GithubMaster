"""Warm standby: claude workers started ahead of time, idle and costing nothing, each waiting for one task.

A worker is `claude -p --input-format stream-json --output-format stream-json` with its tools, MCP servers, hooks
and CLAUDE.md loaded. An idle worker sends no model request (checked 2026-12-06 against a fake API: no request
in 12 s idle). `deck pool run TASK` hands an idle worker the card and the task at once, so no start-up wait; the
worker does that one task with a fresh context, then exits, and a new standby takes its place.
Lives inside the live link (it holds the workers' pipes).

Self-cycling (no one has to watch it): a worker stays on its task across turns (`deck pool say WID TEXT`). Deck reads
each turn's context size from the worker's own stream. When the ski-rental rule (live.bloated) says the context now
costs more to carry than a rebirth, Deck kills the worker and hands the next message to a warm standby together with
the card (task, where it stopped, Deck's task card): one request, no start-up wait, a context sized to the task again.
The worker's id stays the same, so whoever drives it never notices; deck journal records the rebirth.
"""
import json
import os
import shutil
import subprocess
import threading
import time

from deck.base import errlog, store


class Pool:
    def __init__(self):
        self.workers, self.want, self.n, self.lock = [], {}, 0, threading.RLock()
        self.routed = set()  # worker shapes whose standby count a route set (Max's `pool up` is never overridden)
        self.docks = {}  # crossdock (deck/sessions/paid.py): worker id -> tasks that start from its result
        self.joins = []  # fan-in (deck split): {"wait": set of worker ids, "text", "model", "effort", "cwd"}

    def _cmd(self, model: str, effort: str) -> list:
        exe = shutil.which("claude") or "claude"
        cmd = [exe, "-p", "--input-format", "stream-json", "--output-format", "stream-json", "--verbose"]
        cmd += (["--model", model] if model else []) + (["--effort", effort] if effort else [])
        return cmd + list(store.config().get("pool_args", []))

    def _spawn(self, model: str, effort: str, cwd: str) -> dict:
        self.n += 1
        wid = f"w{self.n}"
        d = os.path.join(store.home(), "pool")
        os.makedirs(d, exist_ok=True)
        log = os.path.join(d, f"{time.strftime('%Y%m%d-%H%M%S')}-{wid}.jsonl")
        kw = {"start_new_session": True} if os.name != "nt" else {}
        proc = subprocess.Popen(  # raises OSError when claude is missing; up/run turn that into a message
self._cmd(model, effort), cwd=cwd or None, stdin=subprocess.PIPE,
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8",
                                errors="replace", bufsize=1, **kw)
        w = {"id": wid, "proc": proc, "state": "standby", "model": model, "effort": effort, "cwd": cwd,
             "log": log, "since": time.time(), "task": "", "result": "", "ctxs": [], "seen": [], "lives": 1}
        threading.Thread(target=self._read, args=(w,), daemon=True).start()
        self.workers.append(w)
        return w

    def _read(self, first: dict) -> None:
        proc = first["proc"]
        with open(first["log"], "a", encoding="utf-8") as log:
            for ln in proc.stdout:
                w = first.get("proc_owner") or first  # a rebirth hands this process to the old worker's place
                log.write(ln)
                log.flush()
                if w["proc"] is not proc:  # a worker killed by a rebirth: its last words are logged, not used
                    continue
                try:
                    m = json.loads(ln)
                except ValueError:
                    continue
                if not isinstance(m, dict):
                    continue
                msg = m.get("message") if m.get("type") == "assistant" else None
                if isinstance(msg, dict) and isinstance(msg.get("usage"), dict) and msg.get("id") not in w["seen"]:
                    w["seen"] = (w["seen"] + [msg.get("id")])[-50:]  # a streamed message repeats its usage
                    u = msg["usage"]
                    w["now"] = sum(int(u.get(k) or 0) for k in ("input_tokens", "cache_creation_input_tokens",
                                                                 "cache_read_input_tokens"))
                if m.get("type") == "result":
                    w["result"] = str(m.get("result") or m.get("subtype") or "")[:4000]
                    w["cost"] = m.get("total_cost_usd")
                    if "now" in w:  # this turn's context: what the next turn re-reads. A turn with no usage (an
                        w["ctxs"].append(w.pop("now"))  # early error) says nothing: a 0 read as a drop reset the rent
                    with self.lock:
                        w["state"] = "done" if not m.get("is_error") else "failed"
                        if w.pop("understudy", False):  # it read the card: a briefed standby, not a finished task
                            w.update(state="standby", result="", primed=True)
                        docks = self.docks.pop(w["id"], [])
                        ready = self._joined(w["id"])
                    for j in ready:  # fan-in: the merge starts once every part has answered
                        threading.Thread(target=self._start_join, args=(j,), daemon=True).start()
                    for d in docks:  # crossdock: the waiting tasks start from this result
                        threading.Thread(target=self._undock, args=(w, d), daemon=True).start()
                    if w.get("route_key"):  # a routed task: its ledger row (deck/handoff/route.py)
                        try:
                            from deck.handoff import route
                            if m.get("is_error"):
                                self._escalate(w, route.value(w["route_key"], "escalation", "none"))
                            route.close(w.pop("route_key"), result={"cost": m.get("total_cost_usd"),
                                                                   "failed": bool(m.get("is_error"))})
                        except Exception as e:  # noqa: BLE001 a ledger problem never stops a worker
                            errlog.note("pool route ledger", e, quiet=True)
                    if w.get("one_shot"):
                        try:
                            w["proc"].stdin.close()
                        except OSError:
                            pass
        proc.wait()
        for pipe in (proc.stdin, proc.stdout):  # each exited worker held 2 pipe handles until the live link stopped
            try:
                pipe.close()
            except OSError:  # stdin's last flush hits a closed pipe: nothing left to send anyway
                pass
        w = first.get("proc_owner") or first
        with self.lock:
            if w["proc"] is proc and w["state"] in ("standby", "busy"):
                w["state"] = "exited"
        self.refill()

    def _escalate(self, w: dict, how: str) -> None:
        """The escalation dial: a routed task that failed runs once more, one step up (effort_up or model_up). Its
        retry carries no route key: one ledger row per task, graded on the first try."""
        if how not in ("effort_up", "model_up") or w.get("escalated"):
            return
        from deck.sessions import dials
        model, effort = w.get("model") or "", w.get("effort") or ""
        if how == "model_up":
            model = dials.step("model", model or dials.fixed("model"), +1)
        else:
            effort = dials.step("effort", effort or dials.fixed("effort"), +1)
        task = w.get("full_task") or w.get("task") or ""

        def go():
            try:
                self.run(task, model, effort, w.get("cwd") or "", escalated=True)
            except OSError:
                pass
        threading.Thread(target=go, daemon=True).start()

    def refill(self) -> None:
        from deck.sessions import paid
        want = dict(self.want)
        if paid.on("reorder"):  # reorder point: as many warm standbys as ready tasks
            from deck.base import core
            want[("", "", "")] = max(want.get(("", "", ""), 0), paid.reorder_n(core.state(max_age=60)))
        with self.lock:
            for (model, effort, cwd), n in want.items():
                have = sum(1 for w in self.workers if (w["state"] == "standby" or w.get("understudy"))
                           and (w["model"], w["effort"], w["cwd"]) == (model, effort, cwd))
                for _ in range(max(0, n - have)):
                    self._understudy(self._spawn(model, effort, cwd))

    def _understudy(self, w: dict) -> None:
        """Understudy (deck/sessions/paid.py, off by default): the new standby reads the active task's card now, one request."""
        from deck.base import core
        from deck.sessions import paid
        if not paid.on("understudy") or not core.active(core.state(max_age=60)):
            return
        self._send(w, self.card(w).replace("DECK REBIRTH: a fresh context for the same task; nothing below needs "
                                           "re-checking.", "DECK UNDERSTUDY: read this; a task comes next.")
                   + "\n\nReply READY and nothing else.")
        w["understudy"] = True

    def dock(self, after: str, text: str, model: str = "", effort: str = "", cwd: str = "") -> str:
        """Crossdock (deck/sessions/paid.py, off by default): TEXT starts from worker AFTER's result when it has one."""
        from deck.sessions import paid
        if not paid.on("crossdock"):
            return "pool: crossdock is off (deck paid on crossdock)"
        with self.lock:
            w = next((x for x in self.workers if x["id"] == after and x["state"] != "gone"), None)
            if w is None:
                return f"pool: no worker {after}"
            if w["state"] not in ("done", "failed"):
                self.docks.setdefault(after, []).append((text, model, effort, cwd))
                return f"pool: docked behind {after}: it starts from {after}'s result"
        return self.run(paid.docked(w["result"], text), model, effort, cwd)

    def join(self, afters: list, text: str, model: str = "", effort: str = "", cwd: str = "") -> str:
        """Fan-in (deck split): TEXT starts once every worker in AFTERS has finished, from all their results."""
        with self.lock:
            known = {x["id"]: x for x in self.workers if x["state"] != "gone"}
            missing = [a for a in afters if a not in known]
            if missing:
                return f"pool: no worker {', '.join(missing)}"
            j = {"wait": {a for a in afters if known[a]["state"] not in ("done", "failed")}, "parts": list(afters),
                 "text": text, "model": model, "effort": effort, "cwd": cwd}
            if j["wait"]:
                self.joins.append(j)
                return f"pool: merge waits for {', '.join(sorted(j['wait']))}"
        return self._start_join(j)

    def _joined(self, wid: str) -> list:
        """Under the lock: the joins this worker's finish completes (taken off the list)."""
        ready, keep = [], []
        for j in self.joins:
            j["wait"].discard(wid)
            (keep if j["wait"] else ready).append(j)
        self.joins = keep
        return ready

    def _start_join(self, j: dict) -> str:
        with self.lock:
            by = {x["id"]: x for x in self.workers}
            parts = [f"PART {wid} ({by[wid]['state'] if wid in by else 'gone'}): "
                     f"{(by.get(wid) or {}).get('result') or '(no result)'}" for wid in j["parts"]]
        try:
            return self.run("RESULTS OF THE PARTS:\n" + "\n\n".join(parts) + "\n\n" + j["text"], j["model"],
                            j["effort"], j["cwd"])
        except OSError as e:
            errlog.note("pool join", e, quiet=True)
            return f"pool: merge could not start ({e})"

    def _undock(self, w: dict, d: tuple) -> None:
        from deck.sessions import paid
        text, model, effort, cwd = d
        try:
            self.run(paid.docked(w.get("result") or "", text), model, effort, cwd)
        except OSError as e:
            errlog.note("pool crossdock", e, quiet=True)

    def pair(self, text: str, model: str = "", effort: str = "", cwd: str = "") -> str:
        """Symbiosis (deck/sessions/paid.py, off by default): a cheap reader gathers the facts, the writer starts from them."""
        from deck.sessions import paid
        if not (paid.on("symbiosis") and paid.on("crossdock")):
            return "pool: symbiosis needs symbiosis and crossdock on (deck paid on ...)"
        reader = str(store.config().get("symbiosis_reader") or paid.READER)
        got = self.run(paid.READ_ONLY + text, reader, "", cwd)
        wid = got.split(" ", 1)[0]
        if not wid.startswith("w"):
            return got
        return f"reader {got}\n" + self.dock(wid, text, model, effort, cwd)

    def up(self, n: int, model: str = "", effort: str = "", cwd: str = "") -> str:
        with self.lock:
            self.want[(model, effort, cwd)] = n
        try:
            self.refill()
        except OSError as e:
            return f"pool: cannot start claude ({e})"
        return f"pool: {n} standby worker(s) {model or 'default model'} {effort or ''} in {cwd or 'the live link folder'}".rstrip()

    def run(self, text: str, model: str = "", effort: str = "", cwd: str = "", route_key: str = "",
            escalated: bool = False) -> str:
        rv = (lambda d, dflt: _route_safe(route_key, d, dflt)) if route_key else (lambda d, dflt: dflt)
        if not escalated:  # backpressure: no new work while Max's queue is long (config backpressure, 0 is off)
            from deck.base import core
            from deck.work import crossbred
            waiting, limit = crossbred.pressure(core.state())
            if limit and waiting >= limit:
                return f"pool: not taking new work: {waiting} strings wait for the user (deck asks)"
        with self.lock:
            if rv("batch", "split") == "batch":  # small tasks share one worker: a finished one of the same shape
                b = next((x for x in self.workers if x["state"] in ("done", "failed") and x["proc"].poll() is None
                          and (not model or x["model"] == model) and (not effort or x["effort"] == effort)
                          and (not cwd or x["cwd"] == cwd) and not _bloated(x["ctxs"])), None)
                if b is not None:
                    try:
                        b.update(task=(text.splitlines() or [""])[-1][:120], full_task=text[-2000:],
                                 route_key=route_key, escalated=escalated)
                        self._send(b, text)
                        return f"{b['id']} took it (batched: same context, {(b['ctxs'] or [0])[-1] // 1000}k)"
                    except OSError:
                        b["state"] = "exited"
            w = None if rv("worker", "warm") == "cold" else next(  # worker dial: cold starts its own, standbys stay
                (w for w in self.workers if w["state"] == "standby" and w["proc"].poll() is None
                 and (not model or w["model"] == model) and (not effort or w["effort"] == effort)
                 and (not cwd or w["cwd"] == cwd)), None)
            cold = w is None
            try:
                if cold:
                    w = self._spawn(model, effort, cwd)
                w.update(task=(text.splitlines() or [""])[-1][:120], full_task=text[-2000:], route_key=route_key,
                         escalated=escalated)
                if w.pop("primed", False) and "\n\nTASK: " in text:  # an understudy already read the card
                    text = "TASK: " + text.split("\n\nTASK: ", 1)[1]
                shape = (w["model"], w["effort"], w["cwd"])
                warm_n = rv("pool_warm", None)
                if warm_n is not None and (shape not in self.want or shape in self.routed):
                    self.want[shape] = int(warm_n)
                    self.routed.add(shape)
                self._send(w, text)
            except OSError as e:  # claude missing, or the worker died between poll and write
                if w is not None:
                    w["state"] = "exited"
                return f"pool: could not hand the task over ({e}); run it again"
        try:  # refill now, not when the old worker exits (claude takes seconds to exit on Windows)
            self.refill()
        except OSError:
            pass
        return (f"{w['id']} took it ({'cold start' if cold else 'warm, no start-up wait'}"
                + (", escalated retry" if escalated else "") + f"); log {w['log']}")

    def _send(self, w: dict, text: str) -> None:
        w.update(state="busy", started=time.time())
        w["proc"].stdin.write(json.dumps({"type": "user", "message": {"role": "user", "content": text}}) + "\n")
        w["proc"].stdin.flush()

    def say(self, wid: str, text: str, on_cycle=None) -> str:
        """The next message for a worker's task. If its context has outgrown the task, it is reborn first."""
        from deck.sessions import live
        with self.lock:
            w = next((x for x in self.workers if x["id"] == wid and x["state"] in ("done", "failed")), None)
            if w is None:
                return f"pool: {wid} is not waiting for a message (deck pool)"
            if w["proc"].poll() is None and not live.bloated(w["ctxs"]):
                self._send(w, text)
                return f"{wid} took it (same context, {(w['ctxs'] or [0])[-1] // 1000}k)"
            old_ctx = (w["ctxs"] or [0])[-1]
            nw = next((x for x in self.workers if x["state"] == "standby" and x["proc"].poll() is None
                       and (x["model"], x["effort"], x["cwd"]) == (w["model"], w["effort"], w["cwd"])), None)
            warm = nw is not None
            try:
                nw = nw or self._spawn(w["model"], w["effort"], w["cwd"])
            except OSError as e:
                return f"pool: {wid} needs a rebirth but claude cannot start ({e})"
            if w["proc"].poll() is None:
                w["proc"].terminate()
            self.workers.remove(nw)  # the new process takes the old id and place: whoever drives it sees no change
            w.update(proc=nw["proc"], log=nw["log"], ctxs=[], seen=[], lives=w["lives"] + 1)
            nw["proc_owner"] = w
            self._send(w, self.card(w) + "\n\nNEXT MESSAGE:\n" + text)
        if on_cycle:
            on_cycle(w, old_ctx)
        try:
            self.refill()
        except OSError:
            pass
        return (f"{wid} reborn ({'warm' if warm else 'cold'}): its {old_ctx // 1000}k context outgrew the task; "
                f"it goes on from the card (life {w['lives']})")

    @staticmethod
    def card(w: dict) -> str:
        from deck.handoff import card
        from deck.base import core
        s = core.state(max_age=60)
        parts = [card.build(s, "", "", w["cwd"])] if core.active(s) else []
        parts += [f"WORKER TASK: {w.get('full_task') or w['task']}", f"WHERE IT STOPPED: {w['result'][-1200:]}"]
        return "DECK REBIRTH: a fresh context for the same task; nothing below needs re-checking.\n" + "\n".join(parts)

    def rows(self) -> list:
        t = time.time()
        return [{k: w.get(k) for k in ("id", "state", "model", "effort", "cwd", "task", "result", "cost", "log",
                                       "lives")} | {"ctx": (w.get("ctxs") or [0])[-1]}
                | {"age": round(t - w["since"])} for w in self.workers if w["state"] != "gone"]

    def down(self) -> str:
        with self.lock:
            self.want.clear()
            n = 0
            for w in self.workers:
                if w["proc"].poll() is None:
                    w["proc"].terminate()
                    n += 1
                w["state"] = "gone"
        return f"pool: {n} worker(s) stopped"


def _route_safe(key: str, dial: str, default):
    from deck.handoff import route
    return route.safe(key, dial, default)


def _bloated(ctxs: list) -> bool:
    from deck.sessions import live
    return live.bloated(ctxs)


POOL = Pool()
