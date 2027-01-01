"""Goals, tasks, sessions, notes and the run queue. Every change is a named op, so it can be replayed on the newest
shared state (see store.py). Rule held here: at most ONE task is active in each project, so work in two projects
(two repos) goes on side by side. The focus project is the one the brief and the board lead with, and where a new
task goes when none is named."""
import contextlib
import fnmatch
import json
import os
import re
import sys
import threading
import time

from deck.base import store

OPS = {}
LOG_KEEP = 200
RUNS_KEEP = 50
HANDOFFS_KEEP = 5
HISTORY_KEEP = 5
EPISODE_BYTES = 900
NOGO = re.compile(r"\b(tried|failed|did ?n[o']t work|does ?n[o']t work|reverted|dead end|no good)\b", re.I)


# other modules whose @core.op changes join OPS (action cards, asks, mail, plans): all of them, because a process that
# sends another's offline work drops the changes it does not know
OP_MODULES = ("interfaces.control", "work.autopilot")
_ops_loaded = False


def op(fn):
    OPS[fn.__name__] = fn
    return fn


def ops() -> dict:
    """Every named change: core's own, plus OP_MODULES', imported on the first change or read that needs them
    (not at import: a command that never changes state does not pay for loading them)."""
    global _ops_loaded
    if not _ops_loaded:
        import importlib
        for m in OP_MODULES:
            importlib.import_module(f"deck.{m}")
        _ops_loaded = True
    return OPS


def _whole(args: dict) -> dict:
    """A half emoji (a text cut at a length, sent as JSON) can be kept but never written or sent: it becomes "?"."""
    text = json.dumps(args, ensure_ascii=False, default=str)
    try:
        text.encode()
    except UnicodeEncodeError:
        return json.loads(text.encode(errors="replace"))
    return args


def change(_op: str, _sure: bool = False, **args):
    """_sure: only with the shared copy's word for it (store.mutate): offline this raises, and nothing is changed."""
    from deck.base import people
    why = people.may_change(store.load_local(), _op)  # a viewer reads only; an owner changes who is on Deck
    if why:
        raise PermissionError(why)
    why = store.mistaken(_op, args)  # a number typed from memory that a sync has given to something else
    if why:
        raise ValueError(why)
    args = _whole(args)
    args.setdefault("t", store.now())
    for k in ("text", "title", "goal", "note"):  # half an emoji, a stray Latin-1 byte: no file takes it, so it is a ?
        if isinstance(args.get(k), str):
            args[k] = args[k].encode("utf-8", "replace").decode("utf-8")
    if _op == "handoff" or (_op == "note_set" and "handoff" in (args.get("tags") or [])):
        try:  # every handoff is also kept for good, outside state.json (deck/base/store.py archive_handoff)
            store.archive_handoff(str(args.get("text") or ""), str(args.get("who") or ""),
                                  str(args.get("tid") or args.get("key") or ""))
        except OSError as e:
            from deck.base import errlog
            errlog.note("handoff archive", e)
    before = _held() if _op in HOLDS else None
    out = store.mutate(_op, args, ops(), _sure)
    try:  # automations (deck/run/triggers.py): only on the machine that made the change, never on a replay
        from deck.run import triggers
        triggers.fire(_op, args, out)
    except Exception as e:  # a broken trigger must never undo or block the change
        from deck.base import errlog
        errlog.note("trigger fire", e)
    if _op == "task_add" and store.config().get("auto_place"):  # the CPU places new work by itself (deck cpu auto)
        try:
            from deck.sessions import cpu
            cpu.auto_place(args)
        except Exception as e:  # noqa: BLE001 placing never fails the change that made the work
            from deck.base import errlog
            errlog.note("auto place", e, quiet=True)
    if before is not None:
        try:
            _tell(_op, args, before)
        except Exception as e:  # noqa: BLE001 a toast never fails a change
            from deck.base import errlog
            errlog.note("notify", e, quiet=True)
    return out


HOLDS = {"task_start", "task_park", "task_done", "session_drift", "session_hold"}  # the ops that can hold a session


def _held() -> set:
    return {k for k, v in store.load_local()["sessions"].items() if v.get("status") == "held"}


def _tell(_op: str, args: dict, before: set) -> None:
    """Toasts (deck/fix/notify.py): a task finished, and each session this change put on hold."""
    from deck.fix import notify
    if not notify.enabled():
        return
    s = store.load_local()
    if _op == "task_done":
        task = next((t for t in s["tasks"] if t["id"] == args.get("tid")), None)
        if task:
            notify.send("Deck: task finished", f"{task['id']} {task['title']}")
    for sid in sorted(_held() - before):
        se = s["sessions"].get(sid, {})
        notify.send("Deck: session on hold", f"{se.get('label') or sid[:8]}: {se.get('reason') or 'held'}")


def state(max_age: float | None = None) -> dict:
    return store.load(max_age, ops() if max_age is not None and store.remote() else None)  # ops only to sync


def sync() -> str:
    return store.sync(ops())


_command = threading.local()


@contextlib.contextmanager
def command(words):
    """One thing a person or a session asked for, by its words. A sync that must give out new numbers waits until it is
    over (a command that ticks T2 and then marks its save point means one T2), and then says which. (): nobody typed the
    numbers in it (a trigger's), so there is nobody to ask which one is meant."""
    on = getattr(_command, "on", False)
    if on and words != ():  # run by another command (a card)
        yield
        return
    _command.on, words = True, [str(w) for w in words]
    was = store.typed(words)
    try:
        yield
    finally:
        _command.on = on
        store.typed(was)
        if store.due["sync"] and not on:
            try:
                print(sync(), file=sys.stderr if "--json" in words else sys.stdout)
            except (OSError, TimeoutError):  # the change is kept: the next sync takes it
                pass


def _task(s: dict, tid: str) -> dict:
    tid = tid.upper() if tid.lower().startswith("t") else f"T{tid}"
    for t in s["tasks"]:
        if t["id"] == tid:
            return t
    raise KeyError(f"no task {tid}")


def still(task: dict, n: int = 0) -> tuple:
    """(its id by now, the number of its step n by now) of a task as it was read before a string, a gate or another command
    ran: a sync in that time may have given its number to another machine's thing. KeyError when it is no longer there."""
    def like(x):
        return x.get("title") == task.get("title"), x["id"] == task["id"]
    now = max((x for x in state()["tasks"] if x.get("created") == task.get("created") and any(like(x))), key=like, default=None)
    text = task["steps"][n - 1]["text"] if n else ""
    at = [i for i, x in enumerate(now["steps"], 1) if x["text"] == text] if now and n else [n]
    if not now or not at:
        raise KeyError(f"{task['id']}{f' step {n}' if n else ''} ({text or task.get('title')}) is no longer there")
    return now["id"], n if n in at else at[0]


def active(s: dict, project: str | None = None) -> dict | None:
    """The active task of PROJECT; with none named, the focus project's, else the first active anywhere."""
    if project is not None:
        return next((t for t in s["tasks"] if t["status"] == "active" and t["project"] == project), None)
    return active(s, s["focus"] or "") or next((t for t in s["tasks"] if t["status"] == "active"), None)


def actives(s: dict) -> list:
    """Every active task: at most one per project."""
    return [t for t in s["tasks"] if t["status"] == "active"]


def _log(s: dict, t: str, who: str, text: str) -> None:
    s["log"].append({"t": t, "who": who, "text": text, "lc": s.get("rev", 0)})  # lc: Lamport stamp (#217), the state
    # revision this change lands on: every machine replays onto the newest state, so lc orders the log without clocks
    del s["log"][:-LOG_KEEP]


# ---------------- projects and focus ----------------

@op
def project_add(s, name, goal="", done_when="", t=""):
    s["projects"][name] = {"goal": goal, "done_when": done_when, "created": t, "status": "open"}
    if not s["focus"]:
        s["focus"] = name
    _log(s, t, "deck", f"project {name} added")
    return f"project {name}" + (" (focus)" if s["focus"] == name else "")


@op
def focus_set(s, project, t=""):
    if project not in s["projects"]:
        raise KeyError(f"no project {project}")
    s["focus"] = project  # the brief leads with it; another project's active task goes on
    msg = f"focus: {project}"
    _log(s, t, "deck", msg)
    return msg


# ---------------- tasks ----------------

@op
def task_add(s, title, project=None, paths=None, steps=None, flow="", t=""):
    project = project or s["focus"]
    if not project:
        raise ValueError("add a project first: deck project add NAME --goal ...")
    if project not in s["projects"]:
        raise KeyError(f"no project {project}")
    tid = f"T{s['next_id']}"
    s["next_id"] += 1
    task = {"id": tid, "title": title, "project": project, "status": "todo", "paths": paths or [],
            "steps": [_step(x) for x in (steps or [])], "created": t, "notes": []}
    a = active(s, project)
    if a:  # lineage: the task that was active in its project when this one was found
        task["parent"] = a["id"]
    if flow:
        task["flow"] = flow
    s["tasks"].append(task)
    return f"{tid} added to {project}" + (f" (flow {flow}, {len(task['steps'])} steps)" if flow else "")


def _step(x) -> dict:
    """A step is text, or {text, run}: run names a string that does the step (deck next --go runs it)."""
    if isinstance(x, dict):
        st = {"text": x.get("text") or (f"run {x.get('run')}" if x.get("run") else f"tree {x.get('tree')}"), "done": False}
        for k in ("run", "fallback", "when", "tree"):  # fallback/when/tree: a behavior tree runs it (deck/step/bt.py)
            if x.get(k):
                st[k] = x[k]
        if x.get("expect"):  # poka-yoke: the step is ticked only when this file exists
            st["expect"] = x["expect"]
        if x.get("verify"):  # challenge-response: a second tick by someone else completes it
            st["verify"] = True
        if x.get("boss"):  # boss fight: the hardest step, routed to the strongest model (route.decide ctx boss)
            st["boss"] = True
        return st
    return {"text": str(x), "done": False}


def _park(s, task, t, why):
    task["status"] = "todo"
    held = []
    for sid, se in s["sessions"].items():
        if se.get("task") == task["id"] and se["status"] == "working":
            se.update(status="held", reason=why, since=t)
            held.append(sid[:8])
    return f"{task['id']} parked" + (f", held {', '.join(held)}" if held else "")


def _line_stopped(s, sid, se, t) -> bool:
    """While the andon is up a held session stays held; what would send it back to work counts when the user clears it."""
    a = s.get("andon")
    if a and se.get("status") == "held":
        se.update(reason=f"andon: {a['text']}", since=t)
        if sid not in a.setdefault("held", []):
            a["held"].append(sid)
        if se.get("task") not in a.setdefault("active", []):
            a["active"].append(se.get("task"))
    return bool(a) and se.get("status") == "held"


@op
def task_start(s, tid, force=False, t=""):
    task = _task(s, tid)
    if task["status"] == "done":
        raise ValueError(f"{task['id']} is done")
    waits = blockers(s, task)
    if waits and not force:
        raise ValueError(f"{task['id']} waits for {', '.join(waits)} (deck ready lists what can start; the user: deck start "
                         f"{task['id']} --force)")
    out = []
    a = active(s, task["project"])  # one active task per project: only this project's is parked
    if a and a is not task:
        out.append(_park(s, a, t, f"focus moved to {task['id']}"))
    s["focus"] = task["project"]
    task["status"] = "active"
    task.setdefault("started", t)
    if task.get("spike") and not task.get("timebox"):  # a spike's clock starts when it starts
        task["timebox"] = {"min": float(task["spike"]), "from": t}
    woken, stay = [], []
    for sid, se in s["sessions"].items():
        if se.get("task") == task["id"] and se["status"] == "held":
            if _line_stopped(s, sid, se, t):
                stay.append(sid[:8])
                continue
            se.update(status="working", reason="", since=t, drift=0)
            woken.append(sid[:8])
    out.append(f"{task['id']} active: {task['title']}")
    if stay:
        out.append(f"held until the user clears the andon: {', '.join(stay)}")
    if woken:
        out.append("woken: " + ", ".join(woken))
    _log(s, t, "deck", "; ".join(out))
    return "; ".join(out)


@op
def task_done(s, tid, note="", files=None, t=""):
    task = _task(s, tid)
    if task["status"] != "done":  # finished again after a reopen: the user's look was at the work before that
        (s.get("control") or {}).get("reviewed", {}).pop(task["id"], None)
    task["status"] = "done"
    task["finished"] = t
    if note:
        task["notes"].append(f"{t} {note}")
    _episode(s, task, files or [], t)
    for se in s["sessions"].values():
        if se.get("task") == task["id"] and se["status"] == "working":
            se.update(status="held", reason=f"{task['id']} is done", since=t)
    _log(s, t, "deck", f"{task['id']} done" + (f": {note}" if note else ""))
    nxt = next((x for x in s["tasks"] if x["status"] == "todo" and x["project"] == task["project"]), None)
    return f"{task['id']} done" + (f"; next up: {nxt['id']} {nxt['title']} (deck start {nxt['id']})" if nxt else "")


@op
def task_park(s, tid, t=""):
    task = _task(s, tid)
    return _park(s, task, t, f"{task['id']} parked by the user")


@op
def task_edit(s, tid, title=None, paths=None, t=""):
    task = _task(s, tid)
    if title:
        task["title"] = title
    if paths is not None:
        task["paths"] = paths
    return f"{task['id']} edited"


@op
def step_add(s, tid, text, run="", expect="", verify=False, t=""):
    task = _task(s, tid)
    extra = {k: v for k, v in (("run", run), ("expect", expect), ("verify", verify)) if v}
    task["steps"].append(_step({"text": text, **extra} if extra else text))
    return f"{task['id']} step {len(task['steps'])} added"


@op
def step_boss(s, tid, n, on=True, t=""):
    task = _task(s, tid)
    n = int(n)
    if not 1 <= n <= len(task["steps"]):
        raise IndexError(f"{task['id']} has {len(task['steps'])} steps, not {n}")
    if on:
        task["steps"][n - 1]["boss"] = True
    else:
        task["steps"][n - 1].pop("boss", None)
    return f"{task['id']} step {n} " + ("is the boss fight: the strongest model by default" if on else "is a plain step")


@op
def step_done(s, tid, n, who="", sid="", t=""):
    """sid: the session that ticks; a session is told apart by it, because its label can change between two ticks."""
    task = _task(s, tid)
    n = int(n)
    if not 1 <= n <= len(task["steps"]):
        raise IndexError(f"{task['id']} has {len(task['steps'])} steps, not {n}")
    st = task["steps"][n - 1]
    if st.get("verify") and not st["done"]:
        if not st.get("claimed"):
            st["claimed"] = {"who": who or "?", "t": t, **({"sid": sid} if sid else {})}
            return f"{task['id']} step {n} claimed by {who or '?'}; a second tick by someone else completes it"
        by = st["claimed"]
        if sid and sid == by.get("sid") or who and who == by["who"] and who != "max":
            raise ValueError(f"step {n} needs a second pair of eyes: {by['who']} claimed it, someone else must tick it")
    task["steps"][n - 1]["done"] = True
    task["steps"][n - 1].setdefault("at", t)
    d = sum(x["done"] for x in task["steps"])
    nxt = next_step(task)
    return f"{task['id']} {d}/{len(task['steps'])} steps done" + (
        f"; next {nxt[0]}: {nxt[1]['text']}" if nxt else "; all steps done (deck done " + task["id"] + ")")


@op
def handoff(s, tid, who, text, t=""):
    """Where the work stands, for the next session on this task. The brief shows the newest one."""
    task = _task(s, tid)
    task["handoff"] = {"t": t, "who": who, "text": text}
    task["handoffs"] = (task.get("handoffs") or [])[-(HANDOFFS_KEEP - 1):] + [task["handoff"]]
    m = re.search(r"\bWatch:\s*(.+)$", text, re.S)
    if m and m.group(1).strip(" .").lower() not in ("none", "nothing", "-", "n/a"):
        _question(s, m.group(1).strip(), task["id"], who, t)
    _log(s, t, who, f"handoff {task['id']}: {text}")
    return f"{task['id']} handoff saved; the next session's brief shows it"


@op
def step_sha(s, tid, n, sha, t=""):
    """Save point: the commit the work stood at when step n was ticked (deck rewind names it)."""
    task = _task(s, tid)
    n = int(n)
    if not 1 <= n <= len(task["steps"]):
        raise IndexError(f"{task['id']} has {len(task['steps'])} steps, not {n}")
    task["steps"][n - 1]["sha"] = str(sha)[:40]
    return f"{task['id']} step {n} save point {str(sha)[:12]}"


@op
def note_erratum(s, key, text, who="", t=""):
    """Errata slip: a correction pinned to a note without rewriting it; shown with it."""
    n = s["notes"].get(key)
    if not n:
        raise KeyError(f"no note {key}")
    n["errata"] = (n.get("errata") or []) + [{"t": t, "text": text, **({"by": who} if who else {})}]
    return f"note {key}: erratum {len(n['errata'])} added"


# ---------------- dependencies, gates, timeboxes, the andon cord ----------------

def blockers(s: dict, task: dict) -> list:
    """The tasks this one waits for (deck after) that are not done yet."""
    done = {t["id"] for t in s["tasks"] if t["status"] == "done"}
    return [x for x in task.get("after") or [] if x not in done]


def _reaches(s: dict, start: str, goal: str) -> bool:
    by = {t["id"]: t.get("after") or [] for t in s["tasks"]}
    seen, todo = set(), [start]
    while todo:
        x = todo.pop()
        if x == goal:
            return True
        if x not in seen:
            seen.add(x)
            todo += by.get(x, [])
    return False


@op
def task_split(s, tid, n=0, t=""):
    """Fan-out (deck split): the task's open steps become N subtasks (one per step by default) that can run at once;
    the task itself keeps one step, the merge, and waits for them all (deck after)."""
    task = _task(s, tid)
    if task["status"] == "done":
        raise ValueError(f"{task['id']} is done")
    todo = [x for x in task["steps"] if not x["done"]]
    if len(todo) < 2:
        raise ValueError(f"{task['id']} has {len(todo)} open step(s): nothing to split (add steps, or split by hand)")
    n = max(2, min(int(n or len(todo)), len(todo)))
    groups = [todo[i::n] for i in range(n)]  # round robin: N groups as even as the steps allow
    kids = []
    for g in groups:
        kid = f"T{s['next_id']}"
        s["next_id"] += 1
        s["tasks"].append({"id": kid, "title": f"{task['title']} / {g[0]['text'][:60]}", "project": task["project"],
                           "status": "todo", "paths": list(task.get("paths") or []), "steps": [dict(x) for x in g],
                           "created": t, "notes": [], "parent": task["id"], "split_of": task["id"]})
        kids.append(kid)
    task["steps"] = [x for x in task["steps"] if x["done"]] + [
        {"text": f"merge the results of {', '.join(kids)}", "done": False}]
    task["after"] = list(dict.fromkeys(list(task.get("after") or []) + kids))
    task["split_into"] = kids
    return f"{task['id']} split into {', '.join(kids)}; it keeps the merge step and waits for them"


@op
def task_after(s, tid, before, remove=False, t=""):
    """tid waits for every task in `before` (Make's prerequisites). A cycle is refused."""
    task = _task(s, tid)
    want = [_task(s, b)["id"] for b in (before if isinstance(before, list) else [before])]
    have = list(task.get("after") or [])
    if remove:
        have = [x for x in have if x not in want]
    else:
        for b in want:
            if b == task["id"] or _reaches(s, b, task["id"]):
                raise ValueError(f"{task['id']} after {b} would make a loop")
            if b not in have:
                have.append(b)
    if have:
        task["after"] = have
    else:
        task.pop("after", None)
    return f"{task['id']} waits for {', '.join(have)}" if have else f"{task['id']} waits for nothing"


@op
def task_gate(s, tid, string="", t=""):
    """Definition of done: `deck done` runs this string first and refuses when it fails. Empty removes it."""
    task = _task(s, tid)
    if string:
        task["gate"] = string
        return f"{task['id']} gate: deck done runs {string} first"
    task.pop("gate", None)
    return f"{task['id']} has no gate"


@op
def task_timebox(s, tid, minutes, t=""):
    """A budget in minutes from now; the brief shows time used against it. 0 removes it."""
    task = _task(s, tid)
    m = float(minutes)
    if m <= 0:
        task.pop("timebox", None)
        return f"{task['id']} timebox removed"
    task["timebox"] = {"min": m, "from": t}
    return f"{task['id']} timeboxed to {m:g} min"


@op
def andon_pull(s, who, text, by="", t=""):
    """Toyota's andon cord: anyone stops the line. Every working session is held until Max clears it.
    by: whose stop it is (args.actor), for as long as nobody else pulls the cord too."""
    if s.get("andon"):
        if s["andon"].get("by") and s["andon"]["by"] != by:
            s["andon"]["by"] = ""
            _log(s, t, who, f"pulled the andon too: {text}")
        return f"the line is already stopped: {s['andon']['text']}"
    held = []
    for sid, se in s["sessions"].items():
        if se.get("status") == "working":
            se.update(status="held", reason=f"andon: {text}", since=t)
            held.append(sid)
    s["andon"] = {"t": t, "who": who, "text": text, "held": held, "by": by,
                  "active": [x["id"] for x in s["tasks"] if x["status"] == "active"]}
    _log(s, t, who, f"ANDON pulled: {text}")
    return f"line stopped: {len(held)} session(s) held. The user clears it: deck andon clear"


# ---------------- people (deck/base/people.py) ----------------

@op
def person_set(s, name, role="member", t=""):
    from deck.base import people
    name = people.listed(s["people"], name)
    if role not in people.ROLES:
        raise ValueError(f"role is one of {', '.join(people.ROLES)}")
    if not s["people"] and role != "owner":
        raise ValueError(f"the first person on a Deck is its owner: deck people add {people.me()} owner")
    if s["people"].get(name) == "owner" and role != "owner" and list(s["people"].values()).count("owner") == 1:
        raise ValueError(f"{name} is the last owner")
    s["people"][name] = role
    _log(s, t, "deck", f"{name} is a {role}")
    return f"{name}: {role}"


@op
def person_del(s, name, alone=False, t=""):
    """alone: the user said that this Deck is one person's again, which makes whoever opens it its owner."""
    from deck.base import people
    name = people.listed(s["people"], name)
    if name not in s["people"]:
        raise KeyError(f"no person {name}")
    only = list(s["people"]) == [name]
    if s["people"][name] == "owner" and list(s["people"].values()).count("owner") == 1 and not (alone and only):
        raise ValueError(f"{name} is the last owner; make another owner first (deck people add NAME owner)" + (
            f". To make this Deck one person's again, with no list: deck people remove {name} --yes (the user only)" if only else ""))
    del s["people"][name]
    _log(s, t, "deck", f"{name} left this Deck")
    return f"{name} removed"


def stays_stopped(s, stop=None, by=None) -> str:
    """Why an undo does not lift the andon that stands, or "". stop: the one it is about, by when it was pulled. by: who
    asks, when that is someone who may not clear it: theirs is a stop that nobody else pulled too."""
    a = s.get("andon")
    if not a or stop in (None, a["t"]) and by in (None, a.get("by") or None):
        return ""
    return f"the line stays stopped ({a['who']}: {a['text']}): this undo is not of that stop, or not alone its puller's. " \
        "The user clears it: deck andon clear"


@op
def andon_clear(s, who="max", note="", stop=None, by=None, t=""):
    a = s.get("andon")
    if not a:
        return "the line is running"
    if stays_stopped(s, stop, by):
        raise ValueError(stays_stopped(s, stop, by))
    woken, stay = [], []
    # a task parked or finished while the line was stopped holds its sessions, as it does at any other time
    moved = {x["id"] for x in s["tasks"] if x["status"] != "active" and x["id"] in a.get("active", [])}
    for sid in a.get("held", []):
        se = s["sessions"].get(sid) or {}
        kept = se.get("archived") if se.get("status") == "archived" else None  # what it goes back to when restored
        was = (kept.get("was"), kept.get("was_reason")) if kept else (se.get("status"), se.get("reason"))
        if was[0] != "held" or not str(was[1]).startswith("andon:"):
            continue
        now = ("held", f"{se['task']} is not the active task") if se.get("task") in moved else ("working", "")
        if kept:
            kept.update(was=now[0], was_reason=now[1])
        else:
            se.update(status=now[0], reason=now[1], since=t)
            (stay if se.get("task") in moved else woken).append(sid[:8])
    s.pop("andon", None)
    _log(s, t, who, "andon cleared" + (f": {note}" if note else ""))
    return "line running again" + (f"; woken: {', '.join(woken)}" if woken else "") + (
        f"; still held, their task is not active now: {', '.join(stay)}" if stay else "")


def clip_handoff(text: str, n: int = 300) -> str:
    """A handoff cut to about n characters without losing what is left: Left/Next/Watch are kept whole (up to 2n),
    Done is cut first. Block C (2026-12-07): a 300-character cut dropped Left, and the next session thought it was done."""
    text = " ".join(str(text or "").split())
    if len(text) <= n:
        return text
    m = re.search(r"(?<![A-Za-z])(Left|Next|Watch|R)\s*:", text, re.I)
    if not m or m.start() == 0:
        return text[:2 * n] + ("..." if len(text) > 2 * n else "")
    tail = text[m.start():][:2 * n] + ("..." if len(text) - m.start() > 2 * n else "")
    room = max(60, n - len(tail))
    head = text[:m.start()].rstrip()
    return (head if len(head) <= room else head[:room].rstrip() + "...") + " " + tail


def utc_secs(stamp) -> float:
    """Deck's 'YYYY-mm-dd HH:MM:SS' (UTC) as epoch seconds; 0 when unreadable. No mktime: the clock on the wall is in it."""
    import calendar
    import time as _t
    try:
        return float(calendar.timegm(_t.strptime(str(stamp)[:19], "%Y-%m-%d %H:%M:%S")))
    except (ValueError, OverflowError):
        return 0.0


def minutes_since(stamp: str, now: str) -> float:
    import calendar
    import time as _t
    try:
        f = "%Y-%m-%d %H:%M:%S"
        return (calendar.timegm(_t.strptime(now, f)) - calendar.timegm(_t.strptime(stamp, f))) / 60
    except (TypeError, ValueError):
        return 0.0


@op
def task_reopen(s, tid, why, who="max", t=""):
    """The returns desk: a done task comes back to todo; its episode stays, and says it was reopened."""
    task = _task(s, tid)
    if task["status"] != "done":
        return f"{task['id']} is not done ({task['status']})"
    task["status"] = "todo"
    task.pop("finished", None)
    task["notes"].append(f"{t} reopened: {why}")
    task["reopened"] = int(task.get("reopened", 0)) + 1
    ep = s["notes"].get(f"episode-{task['id']}")
    if ep:
        ep["text"] = f"REOPENED {t[:10]}: {why} | " + ep["text"]
    _log(s, t, who, f"{task['id']} reopened: {why}")
    return f"{task['id']} reopened ({why}); deck start {task['id']} when it is next"


@op
def task_intent(s, tid, text, t=""):
    """Commander's intent: why the task exists, so a session can adapt when the steps go stale."""
    task = _task(s, tid)
    text = " ".join(str(text).split())[:200]
    if text:
        task["intent"] = text
    else:
        task.pop("intent", None)
    return f"{task['id']} intent: {text}" if text else f"{task['id']} intent removed"


@op
def project_antigoal(s, name, text, remove=False, t=""):
    """What the project must NOT become or do; every brief shows it."""
    if name not in s["projects"]:
        raise KeyError(f"no project {name}")
    p = s["projects"][name]
    have = [x for x in p.get("antigoals") or [] if not (remove and x == text)]
    if not remove and text and text not in have:
        have.append(" ".join(text.split())[:160])
    p["antigoals"] = have
    return f"{name} must not: " + ("; ".join(have) if have else "(nothing)")


@op
def notam_add(s, text, until, who="max", t=""):
    """A notice to every session (aviation NOTAM): shown in each brief until it expires."""
    s.setdefault("notams", [])
    nid = f"N{s['next_id']}"
    s["next_id"] += 1
    s["notams"] = [x for x in s["notams"] if not expired(x["until"], t)] + [
        {"id": nid, "text": " ".join(str(text).split())[:200], "until": until, "who": who, "t": t}]
    _log(s, t, who, f"NOTAM {nid} until {until}: {text[:80]}")
    return f"{nid} posted until {until}: every brief shows it"


@op
def notam_del(s, nid, t=""):
    before = len(s.get("notams") or [])
    s["notams"] = [x for x in s.get("notams") or [] if x["id"].upper() != str(nid).upper()]
    return f"{nid} withdrawn" if len(s["notams"]) < before else f"no NOTAM {nid}"


@op
def queue_expire(s, before, who="max", t=""):
    """Statute of limitations: strings still waiting since before `before` are dropped, with a log line."""
    gone = [q for q in s["queue"] if q["status"] == "waiting" and (q.get("t") or "") < before]
    for q in gone:
        q.update(status="expired", done=t)
    live_ = ("waiting", "approved", "running")
    s["queue"] = [x for x in s["queue"] if x["status"] in live_] + [x for x in s["queue"] if x["status"] not in live_][-20:]
    if gone:
        _log(s, t, who, f"expired {len(gone)} queued: {', '.join(q['id'] + ' ' + q['string'] for q in gone)}")
    return f"expired {len(gone)} queued item(s)" + (f": {', '.join(q['id'] for q in gone)}" if gone else "")


@op
def session_appeal(s, sid, text, t=""):
    """A held session files one line for Max (an appeal); the wake clears it. A newer appeal replaces the old."""
    full = _sid(s, sid)
    se = s["sessions"][full]
    if se.get("status") != "held":
        return f"{full[:8]} is not held; nothing to appeal"
    se["appeal"] = {"t": t, "text": " ".join(str(text).split())[:200]}
    _log(s, t, se.get("label") or full[:8], f"appeal: {se['appeal']['text']}")
    return f"appeal filed; the user sees it beside the wake button (deck wake {full[:8]})"


@op
def task_cue(s, tid, n, text, t=""):
    """A cue sheet line: when the task's next step is N, the brief shows this cue. Empty text removes it."""
    task = _task(s, tid)
    n = int(n)
    if not 1 <= n <= len(task["steps"]):
        raise IndexError(f"{task['id']} has {len(task['steps'])} steps, not {n}")
    cues = {k: v for k, v in (task.get("cues") or {}).items() if k != str(n)}
    if text:
        cues[str(n)] = " ".join(str(text).split())[:200]
    if cues:
        task["cues"] = cues
    else:
        task.pop("cues", None)
    return f"{task['id']} cue at step {n}: {text}" if text else f"{task['id']} cue at step {n} removed"


@op
def task_spike(s, tid, minutes, t=""):
    """A spike (roguelike permadeath): a fixed budget that is never extended; past it, report and drop."""
    task = _task(s, tid)
    task["spike"] = float(minutes)
    if task["status"] == "active" and not task.get("timebox"):
        task["timebox"] = {"min": float(minutes), "from": t}
    return f"{task['id']} is a {float(minutes):g}-minute spike: when the time is up, write what you learned and drop it"


@op
def queue_triage(s, qid, sev, t=""):
    """Severity 1 (urgent) to 3 (whenever) on a queued string; the queue lists urgent first."""
    sev = int(sev)
    if sev not in (1, 2, 3):
        raise ValueError("severity is 1, 2 or 3")
    for q in s["queue"]:
        if q["id"].upper() == str(qid).upper():
            q["sev"] = sev
            return f"{q['id']} severity {sev}"
    raise KeyError(f"no {qid}")


@op
def step_copy(s, tid, text, run="", t=""):
    """Cherry-pick: one step copied onto a task (the CLI reads it from another task or a flow)."""
    task = _task(s, tid)
    task["steps"].append(_step({"text": text, "run": run} if run else text))
    return f"{task['id']} step {len(task['steps'])}: {text}"


def _item(s, kind, prefix, t, **fields):
    s.setdefault(kind, [])
    iid = f"{prefix}{s['next_id']}"
    s["next_id"] += 1
    s[kind].append({"id": iid, "t": t, **fields})
    return iid


def _pop_item(s, kind, iid):
    for x in s.get(kind) or []:
        if x["id"].upper() == str(iid).upper():
            s[kind].remove(x)
            return x
    raise KeyError(f"no {iid}")


@op
def seed_add(s, text, who="", t=""):
    """The seed bank: an idea kept dormant, not a task; it costs nothing until it is grown."""
    iid = _item(s, "seeds", "S", t, text=" ".join(str(text).split())[:300], who=who)
    return f"{iid} banked (deck seeds; grow it: deck grow {iid})"


@op
def seed_drop(s, sid, t=""):
    x = _pop_item(s, "seeds", sid)
    return f"{x['id']} dropped"


@op
def debt_add(s, text, weight=1, who="", t=""):
    """Technical debt with interest: it grows with age x weight, so old heavy debt rises to the top."""
    iid = _item(s, "debts", "B", t, text=" ".join(str(text).split())[:300], weight=int(weight), who=who)
    return f"{iid} recorded (weight {int(weight)}); pay it: deck debt pay {iid}"


@op
def debt_pay(s, did, note="", who="", t=""):
    x = _pop_item(s, "debts", did)
    _log(s, t, who or "deck", f"debt {x['id']} paid: {x['text'][:80]}" + (f" ({note})" if note else ""))
    return f"{x['id']} paid"


@op
def promise_add(s, text, by, who="", t=""):
    """A commitment device: a promise with a date; the brief shows it when due and says so when it is late."""
    iid = _item(s, "promises", "P", t, text=" ".join(str(text).split())[:200], by=by, who=who)
    return f"{iid} promised by {by}"


@op
def promise_keep(s, pid, who="", t=""):
    x = _pop_item(s, "promises", pid)
    late = expired(x["by"], t)
    _log(s, t, who or "deck", f"promise {x['id']} kept{' LATE' if late else ''}: {x['text'][:80]}")
    return f"{x['id']} kept" + (" (late)" if late else " on time")


@op
def draft_add(s, text, ripe, who="", t=""):
    """Fermentation: a decision drafted now and decided only after it has rested (a cooling-off period)."""
    iid = _item(s, "drafts", "F", t, text=" ".join(str(text).split())[:300], ripe=ripe, who=who)
    return f"{iid} fermenting until {ripe}; then: deck ferment decide {iid}"


@op
def draft_drop(s, fid, t=""):
    x = _pop_item(s, "drafts", fid)
    return f"{x['id']} dropped"


@op
def task_predict(s, tid, text, p=None, who="", model="", t=""):
    """Pre-registration: what the task will show, written before it starts; the AAR sets it against the result.
    p (0-1) is how sure the forecaster is; deck outcome judges it and deck calibration scores it."""
    task = _task(s, tid)
    if task.get("prediction"):
        raise ValueError(f"{task['id']} already has a prediction (pre-registered at {task['prediction']['t']}); it is not rewritten")
    task["prediction"] = {"t": t, "text": " ".join(str(text).split())[:300], "before_start": task["status"] == "todo"}
    if p is not None:
        p = float(p)
        if not 0 <= p <= 1:
            raise ValueError("p is a probability: 0 to 1")
        task["prediction"].update(p=p, **({"who": who} if who else {}), **({"model": model} if model else {}))
    return f"{task['id']} prediction registered" + ("" if task["status"] == "todo" else " (after the task started: marked so)")


# ---------------- pipes and forks (deck/base/kernel.py) ----------------

@op
def task_pipe(s, src, dst, mode="|", remove=False, t=""):
    """dst takes src's output as input. "|" flows whatever src ends with; "&&" loads dst only if src exits 0.
    A pipe is also a dependency: dst waits for src."""
    a, b = _task(s, src), _task(s, dst)
    if a is b:
        raise ValueError("a task cannot pipe into itself")
    pipes = b.setdefault("pipes_in", [])
    pipes[:] = [p for p in pipes if p["from"] != a["id"]]
    if remove:
        _log(s, t, "deck", f"pipe {a['id']} -> {b['id']} removed")
        return f"pipe {a['id']} -> {b['id']} removed (it still waits for {a['id']}: deck after {b['id']} {a['id']} --remove)"
    if _reaches(s, a["id"], b["id"]):
        raise ValueError(f"{a['id']} already waits for {b['id']}: a pipe back would be a loop")
    pipes.append({"from": a["id"], "mode": "&&" if mode == "&&" else "|"})
    if a["id"] not in (b.get("after") or []):
        b.setdefault("after", []).append(a["id"])
    _log(s, t, "deck", f"pipe {a['id']} {mode} {b['id']}")
    return f"{a['id']} {mode} {b['id']}: {b['id']} waits for {a['id']} and starts with its output"


@op
def fork_add(s, parent, task, text, who="", t=""):
    """A child session's one job, split off from a parent session on the same task."""
    s.setdefault("forks", [])
    n = 1 + max((int(f["id"][1:]) for f in s["forks"]), default=0)
    f = {"id": f"F{n}", "parent": parent, "task": task, "text": text, "status": "pending", "who": who, "t": t}
    s["forks"].append(f)
    _log(s, t, who or "deck", f"fork F{n} of {parent[:8] or 'max'} on {task}: {text}")
    return f["id"]


@op
def fork_set(s, fid, status, result="", who="", t=""):
    f = next((x for x in s.get("forks") or [] if x["id"] == fid.upper()), None)
    if not f:
        raise KeyError(f"no fork {fid}")
    if f["status"] == "joined":
        raise ValueError(f"{f['id']} already joined")
    f["status"] = status
    f[status] = t
    if result:
        f["result"] = result
    _log(s, t, who or "deck", f"fork {f['id']} {status}" + (f": {result}" if result else ""))
    return f"{f['id']} {status}"


@op
def task_outcome(s, tid, hit, t=""):
    """Judge a prediction once: did it come true."""
    task = _task(s, tid)
    pr = task.get("prediction")
    if not pr:
        raise ValueError(f"{task['id']} has no prediction")
    if "hit" in pr:
        raise ValueError(f"{task['id']}'s prediction was judged already ({'right' if pr['hit'] else 'wrong'})")
    pr.update(hit=bool(hit), judged=t)
    return f"{task['id']} prediction judged {'right' if hit else 'wrong'}" + (f" (said p={pr['p']:g})" if "p" in pr else "")


@op
def task_sham(s, tid, tried, survived, where=None, t=""):
    """Sham gate result: of `tried` deliberate breaks, `survived` still passed the gate."""
    task = _task(s, tid)
    task["sham"] = {"t": t, "tried": int(tried), "survived": int(survived), "where": list(where or [])[:5]}
    return f"{task['id']} sham: {survived} of {tried} breaks got past the gate"


@op
def task_hindsight(s, tid, text, who="", files=None, t=""):
    """Hindsight relabelling: what an attempt did achieve, kept as a goal of its own and saved as a note recall finds."""
    task = _task(s, tid)
    text = " ".join(str(text).split())[:300]
    task["hindsight"] = {"t": t, "text": text, **({"by": who} if who else {})}
    _note_set(s, f"hindsight-{task['id']}", f"Achieved (relabelled from {task['id']} \"{task['title']}\", "
              f"{task['status']}): {text}", ["hindsight"], "", who, files or [], "", t)
    return f"{task['id']} hindsight saved as note hindsight-{task['id']}; recall offers it to work that wants this"


# ---------------- sessions ----------------

@op
def session_join(s, sid, kind="desktop", cwd="", link="", task=None, t=""):
    a = active(s, project_of(s, cwd)) or active(s)
    known = sid in s["sessions"]
    se = s["sessions"].get(sid) or {"joined": t, "drift": 0, "status": "working", "reason": ""}
    se.update(kind=kind, cwd=cwd, seen=t)
    if link:
        se["link"] = link
    if task:
        se["task"] = _task(s, task)["id"]
    elif not se.get("task"):
        se["task"] = a["id"] if a else None
    if task or not known:  # a new claim decides the status; a returning session keeps its hold
        if se.get("task") and _task(s, se["task"])["status"] != "active":
            se.update(status="held", reason=f"{se['task']} is not the active task", since=t)
        elif not _line_stopped(s, sid, se, t):
            se.update(status="working", reason="")
    for x in s["tasks"]:
        if cwd and x["id"] == se.get("task"):  # kept when the session has ended: step_lacks looks for a step's file there
            x["cwd"] = cwd
    if known and se.get("status") == "archived":  # an archived session that is resumed is back as it was
        _unarchive(se, t)
    s["sessions"][sid] = se
    return f"{sid[:8]} {se['status']}" + (f" on {se['task']}" if se.get("task") else "")


@op
def session_hold(s, sid, reason="held by the user", t=""):
    se = s["sessions"][_sid(s, sid)]
    se.update(status="held", reason=reason, since=t)
    _log(s, t, "deck", f"held {sid[:8]}: {reason}")
    return f"held {sid[:8]}"


def project_of(s: dict, cwd: str) -> str | None:
    """The project a folder works on: one whose name is a folder in its path (C:/brain/src: brain); else None."""
    parts = [x.lower() for x in (cwd or "").replace("\\", "/").split("/") if x]
    names = {name.lower(): name for name in s["projects"]}
    return next((names[x] for x in reversed(parts) if x in names), None)


@op
def session_wake(s, sid, t=""):
    full = _sid(s, sid)
    se = s["sessions"][full]
    mine = next((x for x in s["tasks"] if x["id"] == se.get("task")), None)
    a = (active(s, mine["project"]) if mine else None) or active(s, project_of(s, se.get("cwd", ""))) or active(s)
    if a:
        se["task"] = a["id"]
    se.pop("archived", None)
    se.pop("appeal", None)
    se.update(status="working", reason="", since=t, drift=0)
    return f"woke {full[:8]}" + (f" on {a['id']}" if a else "")


@op
def session_drift(s, sid, where, limit=2, t=""):
    se = s["sessions"].get(sid)
    if not se:
        return "unknown"
    se["drift"] = se.get("drift", 0) + 1
    if se["drift"] >= int(limit):
        se.update(status="held", reason=f"off track: touched {where} outside {se.get('task')}", since=t)
        _log(s, t, "deck", f"held {sid[:8]} for drift ({where})")
        return "held"
    return f"warned {se['drift']}/{limit}"


@op
def session_archive(s, sid, why, t=""):
    """Out of the board, not forgotten: what it was is kept, so session_restore puts it back (deck/handoff/archive.py)."""
    full = _sid(s, sid)
    se = s["sessions"][full]
    if se.get("status") == "archived":
        return f"{full[:8]} already archived"
    se["archived"] = {"t": t, "why": why, "was": se.get("status", "working"), "was_reason": se.get("reason", "")}
    se.update(status="archived", reason=why, since=t)
    _log(s, t, "deck", f"archived {full[:8]}: {why}")
    return f"archived {full[:8]}: {why}"


def _unarchive(se: dict, t: str) -> None:
    a = se.pop("archived", None) or {}
    se.update(status=a.get("was", "working"), reason=a.get("was_reason", ""), since=t)


@op
def session_restore(s, sid, t=""):
    """Back as it was before the archive; kept from then on (auto-archive leaves it alone until Max archives it)."""
    full = _sid(s, sid)
    se = s["sessions"][full]
    if se.get("status") != "archived":
        return f"{full[:8]} is not archived"
    _unarchive(se, t)
    se["keep"] = True
    _log(s, t, "deck", f"restored {full[:8]}")
    return f"restored {full[:8]} ({se['status']})"


@op
def session_role(s, sid, role, t=""):
    """Brigade (#128): chef, sous or prep (or off). Config `brigade` maps a role to the paths it may edit."""
    full = _sid(s, sid)
    se = s["sessions"][full]
    if role in ("", "off"):
        se.pop("role", None)
        return f"{full[:8]} has no role"
    if role not in BRIGADE:
        raise ValueError(f"role {role!r}: one of {', '.join(BRIGADE)} (or off)")
    se["role"] = role
    _log(s, t, "deck", f"{full[:8]} is {role}")
    return f"{full[:8]} is now {role}"


BRIGADE = ("chef", "sous", "prep")


def role_out(se: dict, file_path: str, cwd: str = "") -> str:
    """'' when the session's role may edit the file; else why not. A role with no paths in config may edit anything."""
    role = se.get("role")
    paths = (store.config().get("brigade") or {}).get(role) if role else None
    if not paths or in_scope({"paths": paths}, file_path, cwd):
        return ""
    return f"deck: a {role} edits only {', '.join(paths)} (config brigade); {file_path} is outside. Ask the chef."


@op
def session_name(s, sid, label, t=""):
    full = _sid(s, sid)
    s["sessions"][full]["label"] = label
    return f"{full[:8]} is now {label!r}"


@op
def sessions_tidy(s, before, t=""):
    """Forget sessions not seen since `before` (a store.now() time). Held ones stay: Max decides those."""
    gone = [k for k, v in s["sessions"].items() if v["status"] != "held" and (v.get("seen") or v.get("joined") or "") < before]
    for k in gone:
        s["sessions"].pop(k)
    return f"forgot {len(gone)} idle session(s)" + (f": {', '.join(k[:8] for k in gone)}" if gone else "")


@op
def session_end(s, sid, t=""):
    full = _sid(s, sid)
    s["sessions"].pop(full, None)
    return f"removed {full[:8]}"


def _sid(s, prefix):
    hits = [k for k in s["sessions"] if k.startswith(prefix)]
    if len(hits) != 1:
        raise KeyError(f"{len(hits)} sessions match {prefix!r}")
    return hits[0]


# ---------------- mail: deck tell with no live link between the machines ----------------

@op
def mail_add(s, sid, text, who="", t=""):
    """An instruction for a session the live link cannot reach (a cloud session with no tunnel): it rides the shared
    state, and the session's next prompt is given it (hooks.py)."""
    full = _sid(s, sid)
    s.setdefault("mail", {}).setdefault(full, []).append({"text": text.strip(), "who": who, "t": t})
    return f"for {full[:8]}: given at its next prompt (shared state)"


@op
def mail_take(s, sid, t=""):
    return ["DECK, from " + (f"another session ({m['who']})" if str(m.get("who")).startswith("claude ") else "the user")
            + ": " + m["text"] for m in s.setdefault("mail", {}).pop(sid, [])]


# ---------------- log, notes, queue, runs ----------------

@op
def log_add(s, who, text, t=""):
    _log(s, t, who, text)
    return "logged"


@op
def note_set(s, key, text, tags=None, why="", who="", files=None, repo="", until="", embargo="", proof=None, was=None, t=""):
    """was: only an undo gives it (_since)."""
    _since(s, key, was)
    had = s["notes"].get(key) or {}
    out = _note_set(s, key, text, tags, why, who, files, repo, t)
    if proof:  # what proves it: fact:NAME (a command kept on one machine) or book:ID (deck/remember/proof.py)
        s["notes"][key]["proof"] = list(dict.fromkeys(proof))
        out += "; proof: " + ", ".join(s["notes"][key]["proof"])
    elif had.get("proof") and had.get("text") == text:
        s["notes"][key]["proof"] = had["proof"]
    elif had.get("proof"):  # new text is a new claim: what proved the old text does not prove this one
        out += "; its proof went with the old text (give --probe or --proof again)"
    slips = had.get("errata") or []
    if had.get("text") == text:
        kept = slips
    else:  # a correction belongs to the text it corrects: it goes to the history with it, and comes back with it
        last = (had.get("history") or [{}])[-1]
        kept = (last.get("errata") or []) if last.get("text") == text else []
        if slips:
            s["notes"][key]["history"][-1]["errata"] = slips
            out += "; pinned to the old text, not to this one: " + " / ".join(e["text"] for e in slips)
    if kept:
        s["notes"][key]["errata"] = kept
    if until:
        s["notes"][key]["until"] = until
    if embargo:  # hidden from recall and cards until that date (journalism's embargo)
        s["notes"][key]["embargo"] = embargo
        out += f"; embargoed until {embargo}"
    return out + (f"; it expires after {until}" if until else "")


def expired(until: str, now: str) -> bool:
    """until is a date (valid through that day) or a full stamp."""
    if not until:
        return False
    return now[:10] > until if len(until) == 10 else now >= until


def _note_set(s, key, text, tags, why, who, files, repo, t):
    """A note on a key that exists is revised: the old text goes to its history with why it changed (a wasline:
    "was X because Y" keeps a dead fact from coming back), its tags stay unless given. Expiry and embargo stay."""
    old = s["notes"].get(key)
    if old and old.get("text") != text:
        hist = (old.get("history") or []) + [{"t": old.get("t", ""), "text": old["text"],
                                              **({"why": why} if why else {}), **({"by": who} if who else {})}]
        s["notes"][key] = {"text": text, "tags": tags if tags else old.get("tags") or [], "t": t,
                           "history": hist[-HISTORY_KEEP:], "born": old.get("born") or old.get("t", ""),
                           **({"by": who} if who else {}), **{k: old[k] for k in ("until", "embargo") if old.get(k)}}
        if files:
            s["notes"][key].update(files=list(files), repo=repo)
        return f"note {key} revised (version {len(hist) + 1})"
    s["notes"][key] = {"text": text, "tags": tags or (old or {}).get("tags") or [], "t": t,
                       **({"history": old["history"]} if old and old.get("history") else {}),
                       **({"by": who} if who else {}),
                       **{k: old[k] for k in ("until", "embargo") if old and old.get(k)}}
    if files:  # the files this note is about: it says when git changed them after it (memory.stale)
        s["notes"][key].update(files=list(files), repo=repo)
    return f"note {key} saved"


@op
def decide(s, text, why="", who="", task="", until="", t=""):
    """A closed decision: appended, never edited or deleted (Max can only revoke one, and the revocation is kept)."""
    text = " ".join(str(text).split())[:300]
    if not text:
        raise ValueError("deck decide TEXT: what was decided")
    same = next((d for d in s["decisions"] if d["text"].lower() == text.lower() and not d.get("revoked")), None)
    if same:
        return f"{same['id']} already says that"
    proj = next((x["project"] for x in s["tasks"] if x["id"] == task), None) if task else None
    did = f"D{len(s['decisions']) + 1}"
    s["decisions"].append({"id": did, "text": text, "why": " ".join(str(why).split())[:200], "who": who,
                           "task": task, "project": proj or s.get("focus") or "", "t": t,
                           **({"until": until} if until else {})})
    _log(s, t, who or "deck", f"decided {did}: {text[:80]}")
    return f"{did} decided: it reaches the card of matching work, and is not reopened"


@op
def decision_revoke(s, did, why, who="max", text="", t=""):
    """Max only. text is the decision as Max saw it: replayed on another machine's copy, an id that now names a
    different decision is refused, never revoked by mistake."""
    if who != "max":
        raise PermissionError("a decision is not reopened by a session; only the user revokes one")
    d = next((x for x in s["decisions"] if x["id"].upper() == str(did).upper()), None)
    if not d:
        raise KeyError(f"no decision {did}")
    if text and d["text"] != text:
        raise KeyError(f"{did} is now another decision; look again: deck decisions")
    if d.get("revoked"):
        return f"{d['id']} was already revoked ({d['revoked']['why']})"
    d["revoked"] = {"why": " ".join(str(why).split())[:200], "who": who, "t": t}
    _log(s, t, who, f"revoked {d['id']}: {why[:80]}")
    return f"{d['id']} revoked (kept in the log)"


def decisions_for(s: dict, task: dict | None, n: int = 3) -> list:
    """The open decisions a card shows: those matching the task's words first, then the newest of its project."""
    now = store.now()
    live = [d for d in s.get("decisions", []) if not d.get("revoked") and not expired(d.get("until", ""), now)]
    if task:
        live = [d for d in live if d.get("project") in ("", task.get("project"))]
    q = " ".join([task["title"]] + [x["text"] for x in task.get("steps", []) if not x["done"]][:2]) if task else ""
    from deck.handoff import library
    hit = [live[i] for _, i in library.matching([f"{d['text']} {d.get('why', '')}" for d in live], q)] if q else []
    rest = [d for d in reversed(live) if d not in hit and d.get("project")]  # one with no project only when it matches
    return (hit + rest)[:n]


def _question(s, text, tid, who, t):
    text = " ".join(text.split())[:300]
    for k, n in s["notes"].items():
        if "question" in (n.get("tags") or []) and n["text"].lower() == text.lower():
            return k
    pre = f"q-{tid or 'x'}-"
    num = 1 + max([int(k[len(pre):]) for k in s["notes"] if k.startswith(pre) and k[len(pre):].isdigit()] or [0])
    key = f"{pre}{num}"
    s["notes"][key] = {"text": text, "tags": ["question"] + ([f"task:{tid}"] if tid else []), "t": t, "by": who}
    return key


@op
def question_ask(s, text, tid="", who="", t=""):
    """An open question: what nobody knows yet. It rides on the card of matching work until it is answered."""
    if not " ".join(str(text).split()):
        raise ValueError("deck ask TEXT: the question")
    if tid:
        tid = _task(s, tid)["id"]
    key = _question(s, str(text), tid, who, t)
    return f"{key}: open question (deck answer {key} TEXT closes it)"


@op
def question_answer(s, key, text, who="", t=""):
    n = s["notes"].get(key)
    if not n or "question" not in (n.get("tags") or []):
        raise KeyError(f"no open question {key} (deck questions)")
    hist = (n.get("history") or []) + [{"t": n.get("t", ""), "text": n["text"], "why": "answered"}]
    tags = [x for x in n["tags"] if x != "question"] + ["answered"]
    s["notes"][key] = {**n, "text": f"Q: {n['text']} A: {' '.join(str(text).split())}", "tags": tags, "t": t,
                       "history": hist[-HISTORY_KEEP:], **({"by": who} if who else {})}
    _log(s, t, who or "deck", f"answered {key}")
    return f"{key} answered: it is now a fact any session can recall"


@op
def memstats_put(s, machine, rows, t=""):
    """One machine's memory use counts (grow-only): it replaces only its own row; readers add the rows up."""
    s.setdefault("memstats", {})[str(machine)] = {k: v for k, v in (rows or {}).items() if isinstance(v, list)}
    return f"memory use from {machine}: {len(rows or {})} notes"


@op
def note_tag(s, key, add=None, remove=None, t=""):
    if key not in s["notes"]:
        raise KeyError(f"no note {key}")
    tags = [x for x in s["notes"][key].get("tags") or [] if x not in (remove or [])]
    tags += [x for x in add or [] if x not in tags]
    s["notes"][key]["tags"] = tags
    return f"note {key}: tags {', '.join(tags) or '-'}"


def _episode(s, task, files, t):
    """Task done: one note that keeps how it went (steps, handoffs, files, log), for the next task like it."""
    tid = task["id"]
    parts = [f"{tid} {task['title']} (done {t[:10]})"]
    done = [x["text"] for x in task.get("steps", []) if x["done"]]
    if done:
        parts.append("steps: " + "; ".join(done))
    hs = task.get("handoffs") or ([task["handoff"]] if task.get("handoff") else [])
    if hs:
        parts.append("handoffs: " + " / ".join(h["text"] for h in hs[-3:]))
    if task.get("notes"):
        parts.append("notes: " + " / ".join(n.split(" ", 2)[-1] for n in task["notes"][-2:]))
    nogo = [x for x in [h["text"] for h in hs] + [x["text"] for x in s["log"] if re.search(rf"\b{tid}\b", x["text"])]
            if NOGO.search(x)]
    if nogo:
        parts.append("do not redo: " + " / ".join(dict.fromkeys(n[:160] for n in nogo[-3:])))
    if files:
        parts.append("files: " + ", ".join(str(f) for f in files[:8]))
    mention = re.compile(rf"\b{tid}\b")
    logs = [x["text"] for x in s["log"] if mention.search(x["text"])]
    logs = [x for x in logs if not x.startswith(("handoff ", f"{tid} active", f"{tid} done"))]
    if logs:
        parts.append("log: " + " / ".join(logs[-4:]))
    text, size = [], 0
    for p in parts:
        if size + len(p) > EPISODE_BYTES:
            p = p[:max(EPISODE_BYTES - size, 0)]
        if p:
            text.append(p)
            size += len(p) + 3
    s["notes"][f"episode-{tid}"] = {"text": " | ".join(text), "tags": ["episode", f"task:{tid}", task["project"]], "t": t}


def _since(s, key, was) -> None:
    """The undo of a note takes back the text it was made for (was: its first 200 signs, all a card keeps, and when the
    card was done), and no other: what someone wrote there since, or pinned to it, is theirs."""
    n = s["notes"].get(key)
    if n and was and (n["text"][:200] != was[0] or len(was[0]) == 200 and n.get("t", "") > was[1] or n.get("errata")):
        raise ValueError(f"note {key} was changed since ({n.get('by') or 'it says'}: {n['text'][:80]}), so it was not undone; "
                         f"by hand: deck note {key} TEXT, or deck unnote {key}")


@op
def note_del(s, key, was=None, t=""):
    _since(s, key, was)
    s["notes"].pop(key, None)
    return f"note {key} removed"


@op
def queue_add(s, string, by, where="any", args=None, agent=False, t=""):
    """args: the run's NAME=VALUE pairs; agent: a session named them (the run then holds them to a session's rights).
    The row's `string` becomes the whole line, `ship target=staging`: every list the user approves from shows what will
    run, and another machine's older Deck, which would run ship without its arguments, finds no string of that name."""
    qid = f"Q{s['next_id']}"
    s["next_id"] += 1
    line = " ".join([string] + [f'{k}="{v}"' if " " in v else f"{k}={v}" for k, v in (args or {}).items()])
    s["queue"].append({"id": qid, "string": line, "by": by, "where": where, "status": "waiting", "t": t,
                       **({"name": string, "args": args, "agent": agent} if args else {})})
    return f"{qid} queued: {line} (waits for the user's button or a desktop worker; track it: deck track {qid})"


def queued(q: dict) -> tuple:
    """(string name, args) of a queue row."""
    return q.get("name") or q["string"], q.get("args") or {}


def queue_mark(q: dict) -> str:
    """Which queue row this is, whatever its number: a sync may give Q1 to another machine's item while this one runs."""
    return f"{q.get('t')} {q['string']}"


# What a queued string may be told to become, and from where: the list a person presses from (a phone's, a second
# window's) can be older than the queue, so the order that arrives is held against what the item is now. How a run
# ended is a fact, not an order: done and failed are always recorded.
QUEUE_FROM = {"approved": ("waiting", "approved"), "running": ("waiting", "approved"), "waiting": ("approved", "dropped")}


@op
def queue_set(s, qid, status, result="", was="", mark="", at="", t=""):
    """was: the status the caller saw or set; anything else by now refuses the change (an undo, a worker's pick).
    mark: the queue_mark of the row meant; it is found by that, under whatever number it has by now.
    at: the process that runs it (runner.gone)."""
    for q in sorted(s["queue"], key=lambda q: q["id"] != qid):
        if queue_mark(q) == mark if mark else q["id"] == qid:
            qid = q["id"]
            now = q["status"]
            fits = now in QUEUE_FROM.get(status, (now,)) or was == "running"  # its own worker's: that run never started
            if not fits or (was and now != was) or (status == "waiting" and q.get("over")):
                how = f"deck run {q['string']}"
                raise ValueError(f"{qid} is {now} in the queue by now, so it was not set to {status}" + (
                    "" if status != "approved" else f"; if that run was cut off: deck drop {qid}, then {how}"
                    if now == "running" else f"; to run it after all: {how}"))
            if status == "dropped" and now not in ("waiting", "approved", "dropped"):
                q["over"] = True  # it ran or expired before it was cleared: undoing that does not put it back in line
            q.update(status=status, result=result, done=t)
            q.pop("at", None)
            if at:
                q["at"] = at
            s["queue"] = [x for x in s["queue"] if x["status"] in ("waiting", "approved", "running")] + \
                [x for x in s["queue"] if x["status"] not in ("waiting", "approved", "running")][-20:]
            return f"{qid} {status}" + ("; its run had started, and goes on" if (now, status) == ("running", "dropped") else "")
    raise KeyError(f"no {qid}")


@op
def run_record(s, summary, t=""):
    s["runs"].append({**summary, "t": t} if t and "t" not in summary else summary)
    del s["runs"][:-RUNS_KEEP]
    if summary.get("ok") and summary.get("sku"):  # runner.canary asks for it, also when fifty other runs came since
        s.setdefault("passed", {})[summary["string"]] = summary["sku"]
    return "recorded"


# ---------------- reading ----------------

def next_step(task: dict | None):
    """(number, step) of the task's first open step, or None."""
    for i, x in enumerate((task or {}).get("steps", []), 1):
        if not x["done"]:
            return i, x
    return None


def step_at(task: dict, n) -> dict:
    """Step n as the step_done op reads the number ("+1" is step 1 there too); {} when there is none."""
    try:
        return task["steps"][int(n) - 1] if 1 <= int(n) <= len(task["steps"]) else {}
    except (TypeError, ValueError):
        return {}


def step_lacks(s: dict, tid: str, n, cwd: str = "") -> str:
    """Poka-yoke: why step n may not be ticked yet (the file it `expect`s does not exist), or ''. A relative path is
    looked for in cwd (this process's folder when not given), in the folders of the sessions on the task, the last one
    that ended too (the window and the dashboard tick from another folder than the work is in), and in the folder the
    step's own string runs in."""
    task = _task(s, tid)
    st = step_at(task, n)
    if not st.get("expect") or st.get("done"):
        return ""
    want = os.path.expanduser(st["expect"])
    at = [cwd or os.getcwd()] + [se["cwd"] for se in s["sessions"].values() if se.get("task") == task["id"] and se.get("cwd")]
    at += [task["cwd"]] if task.get("cwd") else []
    if st.get("run"):
        from deck.run import runner  # here: runner imports this module
        at.append(os.path.expanduser(runner.fill(str(runner.all_strings().get(st["run"], {}).get("cwd", "")), {})))
    if any(os.path.exists(os.path.join(d, want)) for d in at):
        return ""
    return f"step {n} is not done: {st['expect']} does not exist yet (poka-yoke)"


def tick(tid: str, n, who: str = "") -> str:
    """Tick a step: the way in for every screen and card. The check is here and not in the step_done op, because
    an op is replayed later on the shared state, where this machine's files say nothing."""
    why = step_lacks(state(), tid, n)
    if why:
        raise ValueError(why)
    from deck.base import args  # here: args imports this module
    from deck.run import runner
    sid = args.sid() if runner.is_agent() else ""
    who = who or (args.who() if sid else "")
    return change("step_done", tid=tid, n=n, **({"who": who} if who else {}), **({"sid": sid} if sid else {}))


def session_task(s: dict, sid: str = "") -> dict | None:
    """The task this session works on: its claimed task, else the active one."""
    se = s["sessions"].get(sid or "", {})
    tid = se.get("task")
    return next((t for t in s["tasks"] if t["id"] == tid), None) if tid else active(s)


def _who(s: dict, sid: str) -> str:
    se = s["sessions"].get(sid, {})
    return se.get("label") or sid[:8]


def board(s: dict) -> dict:
    """Everything on one page: the control panel as data (deck board --json, the MCP tool, the app's Board tab)."""
    a = active(s)
    projects = []
    for name, p in s["projects"].items():
        ts = [t for t in s["tasks"] if t["project"] == name]
        projects.append({"name": name, "goal": p.get("goal", ""), "done_when": p.get("done_when", ""),
                         "focus": name == s["focus"], "open": sum(t["status"] != "done" for t in ts),
                         "done": sum(t["status"] == "done" for t in ts)})
    tasks = []
    for t in s["tasks"]:
        if t["status"] == "done" or (t["project"] != s["focus"] and t["status"] != "active"):
            continue  # the focus project's open tasks, and the task active in each other project
        nxt = next_step(t)
        tasks.append({"id": t["id"], "title": t["title"], "project": t["project"], "status": t["status"], "flow": t.get("flow", ""),
                      "steps_done": sum(x["done"] for x in t["steps"]), "steps": len(t["steps"]),
                      "next": ({"n": nxt[0], **nxt[1]} if nxt else None), "paths": t["paths"],
                      "handoff": t.get("handoff"), "waits": blockers(s, t),
                      "sessions": [_who(s, k) for k, v in s["sessions"].items() if v.get("task") == t["id"]]})
    sessions = [{"id": k, "label": v.get("label", ""), "kind": v.get("kind", ""), "status": v["status"],
                 "task": v.get("task"), "reason": v.get("reason", ""), "seen": v.get("seen", ""),
                 "resume": v.get("link") or f"claude --resume {k}",
                 **({"appeal": v["appeal"]["text"]} if v.get("appeal") else {})} for k, v in s["sessions"].items()
                if v.get("status") != "archived"]
    return {"rev": s["rev"], "focus": s["focus"], "active": a["id"] if a else None,
            "actives": [x["id"] for x in actives(s)], "projects": projects,
            "tasks": tasks, "sessions": sessions,
            "archived": sum(v.get("status") == "archived" for v in s["sessions"].values()),
            "queue": [q for q in s["queue"] if q["status"] in ("waiting", "approved", "running")],
            "recent": s["log"][-6:], "last_runs": [{k: r.get(k) for k in ("string", "ok", "secs", "by")} for r in s["runs"][-3:]],
            "pulse": _pulse(s), "automations": _automations()}


def _pulse(s: dict) -> dict:
    from deck.work import momentum
    return momentum.pulse(s)


def _automations() -> list:
    try:
        from deck.run import triggers
        return [triggers.describe(n, sp) for n, sp in triggers.all_triggers().items()]
    except Exception as e:  # a broken trigger file must not hide the board
        from deck.base import errlog
        errlog.note("board automations", e)
        return []


def board_text(b: dict) -> str:
    out = [f"DECK BOARD rev {b['rev']}"]
    for p in b["projects"]:
        out.append(f"{'*' if p['focus'] else ' '} {p['name']}: {p['goal'] or '-'}  ({p['open']} open, {p['done']} done)")
    if not b["projects"]:
        out.append("  no projects yet: deck project add NAME --goal G")
    pl = b.get("pulse")
    if pl:
        from deck.work import momentum
        out.append(f"MOMENTUM  today: {momentum._counts(pl['today'])} | week: {momentum._counts(pl['week'])} | "
                   f"streak {pl['streak']}d" + (f" | nearest win: {pl['nearest_win']['id']} "
                                               f"({pl['nearest_win']['left']} left)" if pl.get("nearest_win") else ""))
    out.append("")
    out.append(f"TASKS in {b['focus'] or '-'}")
    for t in b["tasks"]:
        mark = ">" if t["status"] == "active" else " "
        out.append(f"{mark}{t['id']:>4} {t['status']:<6} [{t['steps_done']}/{t['steps']}] {t['title']}"
                   + (f"  ({t['project']})" if t.get("project", b["focus"]) != b["focus"] else "")
                   + (f"  (flow {t['flow']})" if t["flow"] else "") + (f"  @ {', '.join(t['sessions'])}" if t["sessions"] else "")
                   + (f"  waits {', '.join(t['waits'])}" if t.get("waits") else ""))
        if t["status"] == "active" and t["next"]:
            out.append(f"        next {t['next']['n']}: {t['next']['text']}" + (f"  [runs {t['next']['run']}]" if t["next"].get("run") else ""))
        if t["status"] == "active" and t["handoff"]:
            out.append(f"        handoff ({t['handoff']['who']}): {t['handoff']['text']}")
    if not b["tasks"]:
        out.append("  none open: deck task add TITLE [--flow NAME]")
    out.append("")
    out.append("SESSIONS")
    for x in b["sessions"]:
        out.append(f"  {x['id'][:8]} {x['label'] or '':<12} {x['kind']:<7} {x['status']:<7} {x['task'] or '-':<5} {x['reason']}"
                   + (f"  APPEAL: {x['appeal']}" if x.get("appeal") else ""))
    if not b["sessions"]:
        out.append("  none")
    if b.get("archived"):
        out.append(f"  ({b['archived']} archived: deck archive list)")
    if b["queue"]:
        out.append("")
        out.append("QUEUE")
        out += [f"  {q['id']} {q['status']:<8} {q['string']} (by {q['by']})" for q in b["queue"]]
    on = [x for x in b.get("automations") or [] if x.startswith("ON ")]
    if on:
        out.append("")
        out.append(f"AUTOMATIONS ({len(on)} on; deck triggers)")
        out += ["  " + x[3:].split("   (")[0] for x in on]
    if b["recent"]:
        out.append("")
        out.append("RECENT")
        out += [f"  {x['t']} {x['who']}: {x['text'][:100]}" for x in b["recent"]]
    return "\n".join(out)


def in_scope(task: dict, file_path: str, cwd: str = "") -> bool:
    """True when the task has no paths, or the file matches one of its globs (relative to cwd or absolute)."""
    if not task or not task.get("paths"):
        return True
    p = file_path.replace("\\", "/")
    rel = os.path.relpath(p, cwd).replace("\\", "/") if cwd and os.path.isabs(p) else p
    for g in task["paths"]:
        g = g.replace("\\", "/")
        if fnmatch.fnmatch(rel, g) or fnmatch.fnmatch(p, g) or rel.startswith(g.rstrip("/*") + "/") \
                or p.endswith("/" + g) or fnmatch.fnmatch(p, "*/" + g):
            return True
    return False


HANDOFF_WRITERS, HANDOFF_WINDOW_H = 3, 6


def _cut(text: str, n: int) -> str:
    text = " ".join(str(text).split())
    return text if len(text) <= n else text[:n - 3] + "..."


def handoffs_to_show(task: dict) -> list:
    """The task's newest handoff, then the newest one of each other writer from the HANDOFF_WINDOW_H hours before it
    (HANDOFF_WRITERS in all). Two sessions that hand off minutes apart both reach the next start; before, the brief
    showed only the last one, and on the PC 1 of T1's 5 handoffs reached a later session."""
    hs = list(task.get("handoffs") or ([task["handoff"]] if task.get("handoff") else []))
    if task.get("handoff") and task["handoff"] not in hs:
        hs.append(task["handoff"])
    if not hs:
        return []
    newest = hs[-1]
    try:
        cut = time.mktime(time.strptime(newest["t"], "%Y-%m-%d %H:%M:%S")) - HANDOFF_WINDOW_H * 3600
        cut_s = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(cut))
    except (ValueError, TypeError, KeyError, OverflowError):
        cut_s = ""
    def writer(h):  # "session 18b10994" and "claude 18b10994" are one session
        return str(h.get("who") or "").split()[-1:] or [""]
    out, who = [newest], {tuple(writer(newest))}
    for h in reversed(hs[:-1]):
        if len(out) >= HANDOFF_WRITERS:
            break
        if tuple(writer(h)) not in who and str(h.get("t", "")) >= cut_s:
            who.add(tuple(writer(h)))
            out.append(h)
    return out


def brief(s: dict, sid: str | None = None) -> str:
    """The one short page a session reads at start instead of opening many files."""
    proj = s["projects"].get(s["focus"] or "", {})
    lines = [f"DECK rev {s['rev']} | focus: {s['focus'] or '-'}" + (f" — {proj.get('goal')}" if proj.get("goal") else "")]
    if s.get("andon"):
        lines.append(f"ANDON: the line is stopped ({s['andon']['who']}: {s['andon']['text']}). Do no work; the user: deck andon clear")
    if proj.get("done_when"):
        lines.append(f"  done when: {proj['done_when']}")
    if proj.get("antigoals"):
        lines.append("  must not: " + "; ".join(proj["antigoals"]))
    _now = store.now()
    for n in s.get("notams") or []:
        if not expired(n["until"], _now):
            lines.append(f"NOTAM {n['id']} (until {n['until']}): {n['text']}")
    mine = session_task(s, sid) if sid else None  # a session in another project reads its own project's task
    a = mine if mine and mine["status"] == "active" else active(s)
    if a:
        d = sum(x["done"] for x in a["steps"])
        lines.append(f"ACTIVE {a['id']}: {a['title']} ({d}/{len(a['steps'])} steps)" +
                     (f" | only: {', '.join(a['paths'])}" if a["paths"] else ""))
        if a.get("intent"):
            lines.append(f"  intent: {a['intent']}")
        nxt = next_step(a)
        if nxt:
            lines.append(f"  next step {nxt[0]}: {nxt[1]['text']}" + (f"  (deck next --go runs {nxt[1]['run']})" if nxt[1].get("run") else ""))
            if (a.get("cues") or {}).get(str(nxt[0])):
                lines.append(f"  CUE: {a['cues'][str(nxt[0])]}")
            if nxt[1].get("expect"):
                lines.append(f"  ticks only when {nxt[1]['expect']} exists")
            if nxt[1].get("claimed"):
                lines.append(f"  claimed by {nxt[1]['claimed']['who']}: a second tick by someone else completes it")
        for i, h in enumerate(handoffs_to_show(a)):
            lines.append(f"  handoff from {h['who']} ({h['t']}): " + (h["text"] if not i else clip_handoff(h["text"], 200)))
        if a.get("spike") and a.get("timebox") and minutes_since(a["timebox"]["from"], store.now()) > a["timebox"]["min"]:
            lines.append(f"  SPIKE OVER: write what you learned (deck done {a['id']} NOTE) and drop it; a spike is never extended")
        if a.get("handoff") and "watch:" in a["handoff"]["text"].lower():
            lines.append("  answer the handoff's Watch first (check it, then say what you found)")
        if a.get("timebox"):
            used = minutes_since(a["timebox"]["from"], store.now())
            lines.append(f"  timebox: {used:.0f}/{a['timebox']['min']:g} min" + (" OVER" if used > a["timebox"]["min"] else "")
                         + (" (twice the budget: sunk cost is not a reason to go on; start over smaller, or stop: "
                            "deck aar, deck park)" if used > 2 * a["timebox"]["min"] else ""))
        if a.get("gate"):
            lines.append(f"  done only when string {a['gate']} passes (deck done runs it)")
            sh = a.get("sham") or {}
            if sh.get("survived"):
                lines.append(f"  SHAM: the gate still passed with {sh['survived']} of {sh['tried']} deliberate breaks "
                             f"({sh['t'][:10]}): it may check nothing there (deck sham)")
    else:
        lines.append("ACTIVE: none (no Deck task; work on the prompt you were given, no need to wait for one)")
        hs = sorted(((k, n) for k, n in s["notes"].items() if k.startswith("handoff-")),
                    key=lambda x: str(x[1].get("t") or ""), reverse=True)[:2]
        for k, n in hs:  # taskless handoffs (deck handoff with no task): the newest two
            lines.append(f"  last handoff ({k[8:]}, {str(n.get('t') or '')[:16]}): {clip_handoff(n.get('text'))}")
    if mine and mine is not a and handoffs_to_show(mine):  # a session on a task that is not active: its own handoffs
        lines.append(f"YOUR TASK {mine['id']} ({mine['status']}): {mine['title']}")
        for h in handoffs_to_show(mine):
            lines.append(f"  handoff from {h['who']} ({h['t']}): {clip_handoff(h['text'])}")
    also = [x for x in actives(s) if x is not a]
    if also:
        lines.append("also active: " + "; ".join(f"{x['id']} ({x['project']}) {x['title']}" for x in also[:4]))
    if sid and sid in s["sessions"]:
        se = s["sessions"][sid]
        if se["status"] != "working" or se.get("task") or se.get("reason"):  # a plain WORKING says nothing
            lines.append(f"YOU {se.get('label') or sid[:8]}: {se['status'].upper()}" + (f" on {se['task']}" if se.get("task") else "") + (f" — {se['reason']}" if se.get("reason") else ""))
    held = [k for k, v in s["sessions"].items() if v["status"] == "held"]
    if held:  # the working count is not something a session acts on (stale ones inflate it); a hold is
        lines.append(f"sessions: {len(held)} held")
    todo = [x for x in s["tasks"] if x["status"] == "todo" and x["project"] == s["focus"]][:3]
    if todo:
        lines.append("up next: " + "; ".join(f"{x['id']} {x['title']}" for x in todo))
    wq = [q for q in s["queue"] if q["status"] == "waiting"]
    if wq:
        lines.append(f"queue: {len(wq)} string(s) waiting for the user")
    _today = store.now()
    due = [p for p in s.get("promises") or [] if p["by"][:10] <= _today[:10]]
    for p in due[:3]:
        lines.append(f"PROMISE {p['id']} {'LATE' if expired(p['by'], _today) else 'due today'}: {p['text']}")
    budget = int(store.config().get("error_budget") or 0)
    if budget and a:
        from deck.see import insight
        spent = insight.gate_failures(s, a["project"])
        if spent > budget:
            lines.append(f"ERROR BUDGET SPENT: {spent} gate failures in 7 days (budget {budget}): only fix work until it recovers")
    from deck.work import momentum
    mo = momentum.line(momentum.pulse(s))
    if mo:
        lines.append(mo)
    lines.append("cmds: deck next [--go] | step-done N | log TEXT | handoff TEXT | x find/outline/show/map | guide")
    return "\n".join(lines)

