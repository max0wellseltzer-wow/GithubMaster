"""Deck as an operating system: the parts it lacked, and a map of all of them.

Deck already had a scheduler (the slot), preemption (give), interrupts (tell), a reaper (archive) and paging (cards,
packets). It had no `init`, no clock and no exit status: Max picked every task, opened every session and judged every
result. This module adds those three:

 init [--dir D] [--go]          the loader: picks the next program (task) and boots a session on it.
                                 Without --go it prints the pick, why, and the launcher; --go (Max) starts the task and
                                 opens the session in a new window.
 clock [--every MIN] [--go] [--max N] [--grace MIN] [--once]
                                 the clock: every tick, when no session runs the active task, init loads the next one.
                                 A task it loaded is not loaded again within --grace minutes (15): the session needs
                                 time to boot.
 exit [ID] [--dir D]            a finished task's exit status, like a process's: 0 proven (its gate passed at done and
                                 has not failed since), 1 regressed (its gate failed after done), 2 unproven (commits or
                                 evidenced steps, no gate), 3 on paper (no evidence at all). An open task is running.
 exits [--dir D]                every done task's status, and each flow's record (how often its work returns 0).
 os                             the map: each part of an operating system, the Deck piece that plays it, and status.
 pipe FROM TO [--and] | pipe FROM TO --off | pipes | input ID
                                 pipes: TO waits for FROM and starts with FROM's output (its exit status and handoff)
                                 in its boot card. With --and (&&) init loads TO only if FROM exits 0.
 fork TEXT [--go] | forks [FID] | fork run FID | join FID RESULT
                                 fork(): a session splits off a child session on the same task for one side job. The
                                 child ends with `deck join FID RESULT`; the result goes to the parent's inbox and to
                                 `deck forks FID` (wait()). A session's fork waits as pending: Max (fork run, or
                                 clock --go) opens it. At most fork_limit (3) open forks per parent.

The loader prefers programs that can return 0: unblocking first, then tasks with a gate, then tasks with steps.
"""
import os
import re
import time

from deck.base import args, core, store
from deck.see import insight
from deck.run import runner
from deck.work import guard

EXIT = {0: "proven", 1: "regressed", 2: "unproven", 3: "on paper"}


# ---------------- exit status ----------------

def _gate_runs(s: dict, task: dict) -> list:
    """(stamp, ok) of the task's gate runs, oldest first."""
    g = task.get("gate")
    if not g:
        return []
    runs = sorted((r for r in s.get("runs", []) if r.get("string") == g and insight._run_stamp(r)),
                  key=guard.run_order)
    return [(insight._run_stamp(r), bool(r.get("ok"))) for r in runs]


def _commits(task: dict, root: str) -> int | None:
    """Files changed in the task's paths between its start and done; None when it cannot be known."""
    if not root or not task.get("paths") or not task.get("finished"):
        return None
    if not os.path.isdir(os.path.join(root, ".git")):
        return None
    since = task.get("started") or task.get("created") or ""
    log = insight._git(root, "log", f"--since={since} +0000", f"--until={task['finished']} +0000",
                       "--name-only", "--format=")
    return len({f for f in (x.strip() for x in log.splitlines()) if f and core.in_scope(task, f, root)})


def exit_status(s: dict, task: dict, root: str = "") -> dict:
    """The task's exit status and the evidence behind it."""
    out = {"task": task["id"], "title": task["title"], "flow": task.get("flow") or "",
           "reopened": int(task.get("reopened") or 0)}
    if task["status"] != "done":
        return {**out, "code": None, "status": "running" if task["status"] == "active" else task["status"],
                "why": ["not done"]}
    end = task["finished"]
    runs = _gate_runs(s, task)
    at_done = [ok for t, ok in runs if t <= end]
    after = [ok for t, ok in runs if t > end]
    ticked = insight.audit(s, task)
    evidenced = sum(1 for _, _, e in ticked if e)
    files = _commits(task, root)
    why = []
    if task.get("gate"):
        why.append(f"gate {task['gate']}: " + ("passed at done" if at_done and at_done[-1] else
                                                 "failed at done" if at_done else "never ran before done"))
        if after:
            why.append(f"since done: {after.count(True)} pass, {after.count(False)} fail, last "
                       + ("pass" if after[-1] else "FAIL"))
    if ticked:
        why.append(f"{evidenced}/{len(ticked)} ticked steps have evidence")
    if files is not None:
        why.append(f"{files} file(s) committed in its paths")
    if out["reopened"]:
        why.append(f"reopened {out['reopened']}x")
    if after and not after[-1]:
        code = 1
    elif at_done and at_done[-1]:
        code = 0
    elif (files or 0) > 0 or evidenced:
        code = 2
    else:
        code = 3
    return {**out, "code": code, "status": EXIT[code], "why": why}


def exits(s: dict, root: str = "") -> dict:
    rows = [exit_status(s, t, root) for t in s["tasks"] if t["status"] == "done"]
    flows = {}
    for r in rows:
        f = flows.setdefault(r["flow"] or "(none)", {"done": 0, **{v: 0 for v in EXIT.values()}})
        f["done"] += 1
        f[r["status"]] += 1
    for f in flows.values():
        f["return_0"] = round(f["proven"] / f["done"], 2)
    return {"tasks": rows, "flows": flows}


# ---------------- the loader ----------------

def _workers(s: dict, tid: str) -> list:
    return [sid for sid, se in s["sessions"].items() if se.get("task") == tid and se.get("status") == "working"]


def pick(s: dict) -> tuple:
    """(task or None, why). The next program to load, or why nothing should be loaded now."""
    if s.get("andon"):
        return None, f"line stopped (andon): {s['andon']['text']}"
    budget = int(store.config().get("error_budget") or 0)
    if budget and insight.gate_failures(s, s.get("focus") or "") > budget:
        return None, "error budget spent: fix work only, the user picks it"
    a = core.active(s)
    if a:
        w = _workers(s, a["id"])
        if w:
            return None, f"{a['id']} is running in {len(w)} session(s): {', '.join(x[:8] for x in w)}"
        return a, f"{a['id']} is active and no session runs it"
    go, _ = insight.ready(s)
    go = [x for x in go if not _and_blocked(s, x[0])]
    if not go:
        return None, "nothing ready in the focus project"
    best = min(go, key=lambda x: (-x[1], not x[0].get("gate"), not x[0].get("steps"), int(x[0]["id"][1:])))
    t, unblocks = best
    why = [f"unblocks {unblocks}"] if unblocks else []
    why += ["has a gate (can return 0)"] if t.get("gate") else ["no gate (can only end unproven)"]
    why += [f"{len(t['steps'])} step(s) written"] if t.get("steps") else ["no steps yet"]
    return t, ", ".join(why)


def boot_text(t: dict, s: dict | None = None) -> str:
    lines = [f"Deck loaded you on {t['id']}: {t['title']}"]
    for i in inputs_of(s, t) if s else []:
        lines.append(f"Input ({i['from']} {i['mode']}, exit {i['code']} {i['status']}): {i['text'] or '(no output)'}")
    if t.get("intent"):
        lines.append(f"Intent: {t['intent']}")
    open_ = [x["text"] for x in t.get("steps", []) if not x["done"]]
    if open_:
        lines.append("Steps left: " + " | ".join(open_[:8]))
    if t.get("gate"):
        lines.append(f"Done means: deck run {t['gate']} passes (deck done runs it).")
    lines.append(f"Start with `deck brief`, then `deck next`. Finish with `deck done {t['id']}`; "
                 "if you stop before that, `deck handoff TEXT`.")
    return "\n".join(lines)


def load(t: dict, cwd: str, go: bool) -> str:
    """Write the boot card and launcher; with go, start the task and open the session."""
    from deck.handoff import fresh
    md, run = fresh.save(f"ld{t['id'][1:]:0>6}", boot_text(t, core.state()), cwd)
    if not go:
        return f"would load {t['id']}: launcher {run} (deck init --go to start it and open the session)"
    msg = ""
    if t["status"] != "active":
        msg = core.change("task_start", tid=t["id"]) + "; "
    opened = fresh.launch(run)
    core.change("log_add", who="deck init", text=f"loaded {t['id']}: {opened}")
    return msg + opened


# ---------------- pipes ----------------

OUTPUT_CAP = 1200


def output_of(s: dict, t: dict) -> dict:
    """What a finished task hands on: its exit status and its last handoff (else its last note)."""
    r = exit_status(s, t)
    text = (t.get("handoff") or {}).get("text") or (t.get("notes") or [""])[-1]
    return {"from": t["id"], "code": r["code"], "status": r["status"], "text": text.strip()[:OUTPUT_CAP]}


def inputs_of(s: dict, t: dict) -> list:
    out = []
    for p in t.get("pipes_in") or []:
        src = core._task(s, p["from"])
        if src["status"] == "done":
            out.append({**output_of(s, src), "mode": p["mode"]})
        else:
            out.append({"from": src["id"], "mode": p["mode"], "code": None, "status": src["status"], "text": ""})
    return out


def _and_blocked(s: dict, t: dict) -> list:
    """The && pipes into t whose source ended other than 0."""
    return [i["from"] for i in inputs_of(s, t) if i["mode"] == "&&" and i["code"] not in (0, None)]


# ---------------- fork / join ----------------

def fork_text(s: dict, f: dict) -> str:
    t = core._task(s, f["task"])
    return "\n".join([
        f"You are fork {f['id']}, a child of session {f['parent'][:8] or 'The user'} on {t['id']}: {t['title']}.",
        f"Your one job: {f['text']}",
        "Do only that. Read and run freely; edit only when Deck gives you the slot.",
        f"When finished: `deck join {f['id']} RESULT` (what you found or did, files, what the parent should do next). "
        "Then stop.",
    ])


def open_fork(s: dict, f: dict, cwd: str) -> str:
    from deck.handoff import fresh
    md, run = fresh.save(f"fk{f['id'][1:]:0>6}", fork_text(s, f), cwd)
    opened = fresh.launch(run)
    core.change("fork_set", fid=f["id"], status="running", who="max")
    return f"{f['id']}: {opened}"


# ---------------- the map ----------------

MAP = (  # (OS part, Deck piece, how to see it, status)
    ("CPU", "the deep-work slot: one session edits at a time", "deck slot", "built"),
    ("multi-core", "one slot per repo", "PR 27", "in review"),
    ("scheduler", "slot queue; sessions with an instruction waiting go first", "deck slot", "built"),
    ("time slice", "the slot passes after 600 s with no write (DECK_SLICE)", "deck slot", "built"),
    ("preemption", "The user hands the slot over now", "deck give SID", "built"),
    ("interrupts", "an instruction lands after the holder's next tool call", "deck tell SID TEXT", "built"),
    ("process table", "sessions: working, held, archived", "deck sessions", "built"),
    ("init (PID 1)", "the loader: picks the next task and boots a session on it", "deck init", "new"),
    ("clock / cron", "ticks init whenever the CPU is idle", "deck clock", "new"),
    ("exit status", "0 proven, 1 regressed, 2 unproven, 3 on paper", "deck exit ID", "new"),
    ("syscalls", "the deck_* MCP tools and hooks", "deck mcp", "built"),
    ("boot ROM", "SessionStart hook injects the brief", "deck install --everywhere", "built"),
    ("RAM", "the live link's memory (live_ram.json)", "deck live", "built"),
    ("disk", "state.json, shared on the deck-state branch", "deck remote", "built"),
    ("cache", "the context bank: repeated output sent once", "deck bank", "built"),
    ("paging / swap", "a bloated session swapped out to its card, swapped in fresh", "deck retire SID", "built"),
    ("working set", "rebirth when a context outgrows what its task's own files need, not a fixed 15k", "deck cpu", "new"),
    ("context switch", "a cold cache well past its need: a fresh start costs less than resuming", "deck cpu", "new"),
    ("affinity", "a job goes to the session holding its files in a warm, unbloated context", "deck cpu place", "new"),
    ("signals (SIGTERM)", "a session asked for its handoff before it is reborn", "PR 28", "in review"),
    ("zombie reaper", "sessions whose work is over leave the board", "deck archive", "built"),
    ("watchdog", "a quiet holder loses the slot after 30 min", "DECK_IDLE", "built"),
    ("kernel panic", "andon: every working session held", "deck andon TEXT", "built"),
    ("thermal throttle", "error budget; ski-rental bloat warning", "deck budget", "built"),
    ("mutex", "string locks: two runs never overlap", "locks = [...]", "built"),
    ("file permissions", "task paths, protected globs, user-only switches", "deck scope FILE", "built"),
    ("users", "owner, member, viewer", "PR 27", "in review"),
    ("device drivers", "desktop-only strings run by the PC's worker", "deck worker", "built"),
    ("syslog", "the log and the live journal", "deck journal", "built"),
    ("package manager", "the library, mods, skills", "deck lib", "built"),
    ("fork() / wait()", "a session splits off a child for one side job; its result comes back", "deck fork TEXT", "new"),
    ("pipes (| and &&)", "one task's output is the next task's input; && only on exit 0", "deck pipe A B", "new"),
)


def os_map() -> str:
    w = max(len(x[0]) for x in MAP)
    out = ["Deck as an operating system (status: built, new, in review, missing)", ""]
    for part, piece, see, st in MAP:
        out.append(f" {part:<{w}}  {st:<9}  {piece}" + (f"  [{see}]" if see else ""))
    return "\n".join(out)


# ---------------- commands ----------------

_flag, _bool, _json = args.flag, args.boolean, args.out_json


def _refuse_agent(go: bool) -> bool:
    if go and runner.is_agent():
        print("deck init --go: the user's switch (a session does not open sessions); without --go it shows the pick")
        return True
    return False


def init(a, as_json):
    go = _bool(a, "--go")
    if _refuse_agent(go):
        return 2
    cwd = os.path.abspath(_flag(a, "--dir", os.getcwd()))
    t, why = pick(core.state())
    if as_json:
        _json({"task": t["id"] if t else None, "why": why})
        if not go or not t:
            return 0 if t else 1
    if not t:
        print(f"init: nothing to load: {why}")
        return 1
    print(f"init: {t['id']} {t['title']} ({why})")
    print(load(t, cwd, go))
    return 0


def clock(a, as_json):
    go = _bool(a, "--go")
    if _refuse_agent(go):
        return 2
    every = float(_flag(a, "--every", 5)) * 60
    grace = float(_flag(a, "--grace", 15)) * 60
    most = int(_flag(a, "--max", 0))
    once = _bool(a, "--once")
    cwd = os.path.abspath(_flag(a, "--dir", os.getcwd()))
    loaded, n = {}, 0
    try:
        while True:
            st = core.state()
            stamp = time.strftime("%H:%M")
            for f in [x for x in st.get("forks") or [] if x["status"] == "pending"]:
                print(f"{stamp} tick: fork " + (open_fork(st, f, cwd) if go else f"{f['id']} pending (--go opens it)"))
            t, why = pick(st)
            if t and time.time() - loaded.get(t["id"], -1e18) < grace:
                print(f"{stamp} tick: {t['id']} was loaded {int((time.time() - loaded[t['id']]) / 60)} min ago; "
                      "waiting for it to boot")
            elif t:
                print(f"{stamp} tick: load {t['id']} ({why}): {load(t, cwd, go)}")
                loaded[t["id"]] = time.time()
                n += 1
            else:
                print(f"{stamp} tick: idle: {why}")
            if once or (most and n >= most):
                return 0
            time.sleep(every)
    except KeyboardInterrupt:
        print(f"clock stopped after {n} load(s)")
        return 0


def exit_(a, as_json):
    s = core.state()
    root = os.path.abspath(_flag(a, "--dir", os.getcwd()))
    ids = [x for x in a if re.fullmatch(r"T\d+", x)]
    if ids:
        t = core._task(s, ids[0])
    else:
        t = core.session_task(s, args.sid())
        if not t:
            print("deck exit ID")
            return 2
    r = exit_status(s, t, root)
    if as_json:
        _json(r)
    else:
        code = "-" if r["code"] is None else r["code"]
        print(f"{r['task']} exit {code} ({r['status']}): {r['title']}")
        for w in r["why"]:
            print("  " + w)
    return 0


def exits_(a, as_json):
    r = exits(core.state(), os.path.abspath(_flag(a, "--dir", os.getcwd())))
    if as_json:
        _json(r)
        return 0
    if not r["tasks"]:
        print("no done tasks yet")
        return 0
    for x in r["tasks"]:
        print(f" {x['code']}  {x['task']:>5} {x['status']:<9} {x['title'][:60]}")
    print("")
    for name, f in sorted(r["flows"].items(), key=lambda kv: -kv[1]["return_0"]):
        print(f" flow {name}: {f['done']} done, returns 0 in {f['return_0']:.0%} "
              f"({f['proven']} proven, {f['regressed']} regressed, {f['unproven']} unproven, {f['on paper']} on paper)")
    return 0


def os_(a, as_json):
    if as_json:
        _json([dict(zip(("part", "piece", "see", "status"), x)) for x in MAP])
    else:
        print(os_map())
    return 0


def pipe(a, as_json):
    off, both = _bool(a, "--off"), _bool(a, "--and")
    if len(a) != 2:
        print("deck pipe FROM TO [--and] | deck pipe FROM TO --off")
        return 2
    print(core.change("task_pipe", src=a[0], dst=a[1], mode="&&" if both else "|", remove=off))
    return 0


def pipes(a, as_json):
    s = core.state()
    rows = [(t, p) for t in s["tasks"] for p in t.get("pipes_in") or []]
    if as_json:
        _json([{"from": p["from"], "mode": p["mode"], "to": t["id"]} for t, p in rows])
        return 0
    for t, p in rows:
        src = core._task(s, p["from"])
        flow = output_of(s, src) if src["status"] == "done" else None
        state = (f"exit {flow['code']}" + (" (blocks: && needs 0)" if p["mode"] == "&&" and flow["code"] != 0 else "")
                 if flow else src["status"])
        print(f" {src['id']} {p['mode']:<2} {t['id']}  {state}  {src['title'][:30]} -> {t['title'][:30]}")
    print("" if rows else "no pipes (deck pipe FROM TO [--and])", end="" if rows else "\n")
    return 0


def input_(a, as_json):
    s = core.state()
    if not a:
        print("deck input ID")
        return 2
    rows = inputs_of(s, core._task(s, a[0]))
    if as_json:
        _json(rows)
    for i in [] if as_json else rows:
        code = "-" if i["code"] is None else i["code"]
        print(f"{i['from']} {i['mode']} exit {code} ({i['status']}): {i['text'] or '(not yet)'}")
    if not rows and not as_json:
        print(f"{a[0]}: nothing piped in")
    return 0


def fork(a, as_json):
    _sid, _who = args.sid, args.who
    s = core.state()
    if a and a[0] == "run":
        if runner.is_agent():
            print("deck fork run: the user's switch (a session does not open sessions)")
            return 2
        f = next((x for x in s.get("forks") or [] if x["id"] == (a[1:] or [""])[0].upper()), None)
        if not f or f["status"] != "pending":
            print("deck fork run FID: a pending fork (deck forks)")
            return 2
        print(open_fork(s, f, os.path.abspath(_flag(a, "--dir", os.getcwd()))))
        return 0
    go = _bool(a, "--go")
    if _refuse_agent(go):
        return 2
    cwd = os.path.abspath(_flag(a, "--dir", os.getcwd()))
    if not a:
        print("deck fork TEXT [--go]")
        return 2
    parent = _sid() if runner.is_agent() else ""
    t = core.session_task(s, parent) if parent else core.active(s)
    if not t:
        print("deck fork: no task to fork from (start one first)")
        return 2
    limit = int(store.config().get("fork_limit", 3))
    live_ = [f for f in s.get("forks") or [] if f["parent"] == parent and f["status"] in ("pending", "running")]
    if len(live_) >= limit:
        print(f"deck fork: {len(live_)} forks already open for this parent (fork_limit {limit}); join one first")
        return 2
    fid = core.change("fork_add", parent=parent, task=t["id"], text=" ".join(a), who=_who())
    if go:
        f = next(x for x in core.state()["forks"] if x["id"] == fid)
        print(open_fork(core.state(), f, cwd))
    else:
        print(f"{fid} pending: the user opens it (deck fork run {fid}, or deck clock --go); "
              f"its result comes back with deck join {fid} RESULT")
    return 0


def join(a, as_json):
    _who = args.who
    if len(a) < 2:
        print("deck join FID RESULT")
        return 2
    s = core.state()
    f = next((x for x in s.get("forks") or [] if x["id"] == a[0].upper()), None)
    if not f:
        print(f"no fork {a[0]}")
        return 2
    result = " ".join(a[1:])
    print(core.change("fork_set", fid=f["id"], status="joined", result=result, who=_who()))
    if f["parent"]:
        try:  # the parent's inbox: it gets it at its next tool call while it holds the slot
            from deck.sessions import live
            live.call("tell", to=f["parent"], text=f"fork {f['id']} joined: {result}", wait_ms=1500)
        except Exception:  # noqa: BLE001 expected: the live link may be down; deck forks still shows it
            pass
    return 0


def forks(a, as_json):
    s = core.state()
    rows = s.get("forks") or []
    if a:
        rows = [x for x in rows if x["id"] == a[0].upper()]
        if not rows:
            print(f"no fork {a[0]}")
            return 2
    if as_json:
        _json(rows)
        return 0
    for f in rows:
        print(f" {f['id']} {f['status']:<8} {f['task']} parent {f['parent'][:8] or 'max'}: {f['text'][:60]}")
        if f.get("result"):
            print(f"    result: {f['result']}")
    print("" if rows else "no forks (deck fork TEXT)", end="" if rows else "\n")
    return 0 if not a or rows[0]["status"] == "joined" else 3


COMMANDS = {"init": init, "clock": clock, "exit": exit_, "exits": exits_, "os": os_, "pipe": pipe, "pipes": pipes,
            "input": input_, "fork": fork, "forks": forks, "join": join}
