"""Triggers: Deck acts by itself the moment something happens. Customizable, and on from the start.

A trigger is one TOML file in deck/triggers/ (shared through this repo), DECK_HOME/triggers/ (this machine only) or a
folder listed in config `trigger_dirs`:

    about   = "When a task is done: run the self-test, then start the next task"
    on      = ["task_done"]              # one or more events (deck trigger events lists them); "*" is every event
    when    = { project = "deck" }       # optional: every key must match the event's field (glob: "T*")
    run     = "deck-selftest"            # optional: a string, under the same rules as `deck run` (confirm and
                                         # desktop strings are queued for Max)
    deck    = ["log {tid} done, tests started", "start next"]   # optional: deck commands, as typed after `deck`
    enabled = true

Events are every change Deck makes (task_add, task_start, task_done, step_done, handoff, session_join, decide,
note_set, log_add, queue_add, run_record, ...), four made from them (all_steps_done, run_ok, run_failed,
session_start), session_exit (a session closed), plus any name you fire yourself: `deck trigger fire NAME [K=V]...`.
Fields for when/{templates}: the change's own arguments (tid, sid, text, key, string, ...), `event`, `result`, and
for task events `title` and `project`.

Safety, the same for Max and for a model: a trigger acts as whoever made the change (a model's change cannot run a
Max-only command or a confirm string); its deck commands come from a short list of workflow commands; a trigger a
session writes starts OFF until Max turns it on (`deck trigger on NAME`); a chain of triggers stops at depth 3.
Actions run in a background process, so a hook or a click never waits for them (DECK_TRIGGERS_SYNC=1: inline).
Every firing is one line in DECK_HOME/triggers.log.
"""
import contextlib
import fnmatch
import json
import os
import re
import subprocess
import threading

from deck import own
from deck.base import store

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MAX_DEPTH = 3
DERIVED = {"all_steps_done", "run_ok", "run_failed", "session_start", "session_exit"}
# What a trigger may tell Deck to do: workflow moves, never install/remote/config/switches.
ALLOWED = {"log", "note", "start", "done", "park", "step", "step-done", "handoff", "hold", "wake", "tell", "task",
           "run", "next", "sync", "decide", "name", "claim", "sessions", "brief", "board", "pulse", "tidy"}
_local = threading.local()
_cache = {"key": None, "all": {}}


def dirs() -> list:
    d = [os.path.join(PKG, "triggers"), os.path.join(store.home(), "triggers")]
    d += [os.path.expanduser(x) for x in store.config().get("trigger_dirs", [])]
    return [x for x in d if os.path.isdir(x)]


def _key(ds: list) -> tuple:
    out = []
    for d in ds:
        try:
            out.append((d, os.stat(d).st_mtime_ns, tuple((f, os.stat(os.path.join(d, f)).st_mtime_ns)
                                                         for f in sorted(os.listdir(d)) if f.endswith(".toml"))))
        except OSError:
            pass
    return tuple(out)


def all_triggers() -> dict:
    """name -> spec, cached until a file changes. A broken file is listed as BROKEN and never fires."""
    ds = dirs()
    k = _key(ds)
    if k == _cache["key"]:
        return _cache["all"]
    import tomllib
    out = {}
    for d in ds:
        for f in sorted(os.listdir(d)):
            if not f.endswith(".toml"):
                continue
            try:
                with open(os.path.join(d, f), "rb") as fh:
                    spec = tomllib.load(fh)
                if not (isinstance(spec.get("when", {}), dict) and isinstance(spec.get("deck", []), (str, list))):
                    raise ValueError('when is a table ({ project = "deck" }), deck is a list of commands')
            except (OSError, ValueError) as e:  # ValueError: not TOML, or not UTF-8
                spec = {"about": f"BROKEN: {e}", "broken": str(e)}
            spec["file"] = os.path.join(d, f)
            on = spec.get("on", [])
            spec["on"] = [str(x) for x in (on if isinstance(on, list) else [on])]
            out[f[:-5]] = spec
    _cache.update(key=k, all=out)
    return out


def enabled(name: str, spec: dict) -> bool:
    over = store.config().get("trigger_state", {})
    if name in over:
        return bool(over[name])
    return bool(spec.get("enabled", True)) and not spec.get("broken")


def derived(event: str, args: dict, result) -> list:
    """The events one change stands for: itself, plus the ones made from it."""
    evs = [event]
    # by where the words stand: the next step's own text, which the result ends with, may hold them too
    if event == "step_done" and re.match(r"\S+ \d+/\d+ steps done; all steps done\b", str(result)):
        evs.append("all_steps_done")
    if event == "run_record":
        evs.append("run_ok" if (args.get("summary") or {}).get("ok") else "run_failed")
    if event == "session_join":
        evs.append("session_start")
    return evs


def fields(event: str, args: dict, result) -> dict:
    f = {"event": event, "result": str(result or "")[:300]}
    for k, v in (args or {}).items():
        if isinstance(v, (str, int, float, bool)):
            f[k] = str(v)
        elif k == "summary" and isinstance(v, dict):  # run_record
            f.update({k2: str(v.get(k2, "")) for k2 in ("string", "log", "by", "host", "secs")}, ok=str(bool(v.get("ok"))))
    m = re.match(r"(T\d+)\b", f["result"])
    if "tid" not in f and m:  # task_add makes its id: the result names it
        f["tid"] = m.group(1)
    return f


def _with_task(f: dict) -> dict:
    """title and project of the event's task, read only when a trigger matched."""
    if f.get("tid"):
        try:
            from deck.base import core
            t = core._task(core.state(), f["tid"])
            if not ("title" in f and "project" in f):
                f.update(title=t["title"], project=t["project"])
            f.update(tid=t["id"], born=json.dumps([t["title"], t.get("created")]))  # which task it is, for _now
        except (KeyError, ValueError, OSError):
            pass
    return f


def matches(spec: dict, event: str, f: dict) -> bool:
    if event not in spec.get("on", []) and "*" not in spec.get("on", []):
        return False
    for k, want in (spec.get("when") or {}).items():
        have = f.get(k, "")
        if isinstance(want, list):
            if not any(fnmatch.fnmatchcase(have, str(w)) for w in want):
                return False
        elif not fnmatch.fnmatchcase(have, str(want)):
            return False
    return True


def fill(text: str, f: dict) -> str:
    return re.sub(r"\{(\w+)\}", lambda m: f.get(m.group(1), m.group(0)), text)


def words(cmd: str, f: dict) -> list:
    """A deck command's words, each filled after the line is split: what a person typed (a title with an apostrophe,
    quotes or --words) stays inside the one word that names it, never cuts the line and never reads as a switch."""
    from deck.base import plugins
    out = []
    for w in plugins.split(cmd):
        got = [fill(w, f)]
        if out[:1] == ["run"] and len(out) > 1 and re.fullmatch(r"\{\w+\}", w):  # a field of its own there: NAME=VALUE pairs
            with contextlib.suppress(ValueError):  # a quote without its other half
                got = plugins.split(got[0]) or [""]
        for x in got:
            if x or not w:  # an empty field leaves no empty word behind
                out.append(" " + x if x.startswith("-") and not w.startswith("-") else x)
    return out


def depth() -> int:
    try:
        return max(getattr(_local, "depth", 0), int(os.environ.get("DECK_TRIGGER_DEPTH") or 0))
    except ValueError:
        return getattr(_local, "depth", 0)


def _off() -> bool:
    return os.environ.get("DECK_TRIGGERS_OFF") == "1" or store.config().get("triggers", True) is False


def fire(event: str, args: dict | None = None, result=None) -> list:
    """Called after every change (core.change) and by hooks. Returns the names of the triggers that fired."""
    if _off() or depth() >= MAX_DEPTH:
        return []
    ts = all_triggers()
    if not ts:
        return []
    fired = []
    for ev in derived(event, args or {}, result):
        f = fields(ev, args or {}, result)
        hit = [n for n, sp in ts.items() if enabled(n, sp) and (ev in sp.get("on", []) or "*" in sp.get("on", []))]
        if not hit:
            continue
        f = _with_task(f)  # title and project, read only now that a trigger listens
        for n in hit:
            if not matches(ts[n], ev, f):
                continue
            fired.append(n)
            if os.environ.get("DECK_TRIGGERS_SYNC") == "1":
                act(n, ts[n], f)
            else:
                _spawn(n, f)
    return fired


def _spawn(name: str, f: dict) -> None:
    from deck.run import runner
    env = dict(os.environ, DECK_TRIGGER_DEPTH=str(depth() + 1))
    if runner.is_agent():  # the live link answers a session's hook in Max's process: carry who made the change
        env["CLAUDECODE"] = "1"
        env.pop("DECK_HUMAN", None)
    else:
        env.pop("CLAUDECODE", None)
    root = os.path.dirname(PKG)
    env["PYTHONPATH"] = root + (os.pathsep + env["PYTHONPATH"] if env.get("PYTHONPATH") else "")
    kw = {"creationflags": 0x00000008 | 0x00000200} if os.name == "nt" else {"start_new_session": True}
    try:
        subprocess.Popen(own("deck", "trigger", "act", name, "--fields", json.dumps(f)), env=env,
                         cwd=root, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, **kw)
    except OSError as e:
        _note(name, f.get("event", ""), f"not started: {e}")


def _note(name: str, event: str, text: str) -> None:
    try:
        with open(store.path("triggers.log"), "a", encoding="utf-8") as fh:
            fh.write(f"{store.now()} {name} on {event}: {' '.join(text.split())}\n")  # one line, whatever a title holds
    except OSError:
        pass


def _run(name: str, string: str, f: dict) -> str:
    """The trigger's string, given only the fields it names: runner.run refuses a value a shell would read as code, and
    a title or a result the string never uses must not stop it."""
    from deck.run import runner
    if "{tid}" in string or "tid" in runner.placeholders(string):
        f = _now(f)
    out, string = [], fill(string, f)
    args = {k: f[k] for k in runner.placeholders(string) if k in f}
    for k in runner.owned(args, spec=runner.all_strings().get(string)):  # a field named as one of the owner's: theirs stands
        del args[k]
    code = runner.run(string, args, by=f"trigger {name}", echo=out.append)
    return (f"run {string}: " + {0: "ok", 3: "queued for the user"}.get(code, f"exit {code}")
            + (f" ({out[-1][:120]})" if out and code not in (0,) else ""))


def _now(f: dict) -> dict:
    """The fields with the number the event's task has by now: a sync since may have given the old one to another machine's."""
    if "born" not in f:
        return f
    from deck.base import core
    title, created = json.loads(f["born"])
    return {**f, "tid": core.still({"id": f["tid"], "title": title, "created": created})[0]}


def _deck(cmd: str, f: dict) -> str:
    from deck.base import cli, core
    import io
    from contextlib import redirect_stdout
    argv = words(cmd, _now(f) if "{tid}" in cmd else f)
    if not argv or argv[0] not in ALLOWED:
        return f"refused: deck {argv[0] if argv else ''} is not a workflow command a trigger may run"
    buf = io.StringIO()
    with redirect_stdout(buf), core.command(()):  # nobody typed these numbers: "asked once" stays for the one who does
        code = cli.main(argv)
    return (f"deck {' '.join(argv)[:80]}: " + (buf.getvalue().strip().splitlines() or ["ok"])[-1][:160]
            + ("" if code in (0, 3) else f" (exit {code})"))


def act(name: str, spec: dict, f: dict, echo=None, counted: bool = False) -> list:
    """Do what the trigger says, as whoever made the change. Returns one line per action. counted: in the process
    _spawn started, whose environment already holds this trigger's depth."""
    _local.depth = max(1, depth()) if counted else depth() + 1
    os.environ["DECK_TRIGGER_DEPTH"] = str(_local.depth)
    lines = []
    cmds = [spec["deck"]] if isinstance(spec.get("deck"), str) else spec.get("deck") or []
    try:
        for kind, what in ([("run", spec["run"])] if spec.get("run") else []) + [("deck", str(c)) for c in cmds]:
            try:
                lines.append(_run(name, what, f) if kind == "run" else _deck(what, f))
            except (Exception, SystemExit) as e:  # noqa: BLE001 one action that breaks is a line in the log; the rest go on
                lines.append(f"{kind} {what[:80]}: failed: {type(e).__name__}: {e}")
    finally:
        _local.depth -= 1
        os.environ["DECK_TRIGGER_DEPTH"] = str(_local.depth)
        _note(name, f.get("event", ""), " | ".join(lines) or "nothing to do")
    if echo:
        for x in lines:
            echo(x)
    return lines


def log_lines(n: int = 20) -> list:
    try:
        with open(store.path("triggers.log"), encoding="utf-8") as fh:
            return fh.read().splitlines()[-n:]
    except OSError:
        return []


def _toml(v) -> str:
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, (list, tuple)):
        return "[" + ", ".join(_toml(x) for x in v) + "]"
    if isinstance(v, dict):  # a key in quotes: a custom event's field may hold a space, a dot or an accent
        return "{ " + ", ".join(f"{_toml(k)} = {_toml(x)}" for k, x in v.items()) + " }"
    return json.dumps(str(v), ensure_ascii=False)


def write(name: str, on: list, run: str = "", deck: list | None = None, when: dict | None = None, about: str = "",
          on_now: bool = True) -> str:
    if not re.fullmatch(r"[A-Za-z0-9_.-]+", name or ""):
        raise ValueError("a trigger name is letters, digits, - _ .")
    if not on:
        raise ValueError("say when: --on EVENT (deck trigger events)")
    if not run and not deck:
        raise ValueError("say what: --run STRING and/or --do \"DECK COMMAND\"")
    from deck.base import plugins
    for c in deck or []:
        w = plugins.split(c)
        if not w or w[0] not in ALLOWED:
            raise ValueError(f"--do {c!r}: a trigger may run only {', '.join(sorted(ALLOWED))}")
    d = os.path.join(store.home(), "triggers")
    os.makedirs(d, exist_ok=True)
    p = os.path.join(d, name + ".toml")
    cfg = store.config()
    for n in cfg.get("trigger_state", {}):  # the switch was for what stood under this name before (Windows: any case)
        if os.path.normcase(n) == os.path.normcase(name) and cfg["trigger_state"][n] != on_now:
            cfg["trigger_state"][n] = on_now
            store.save_config(cfg)
    body = [f"about = {_toml(about or ('on ' + ', '.join(on)))}", f"on = {_toml(on)}"]
    if when:
        body.append(f"when = {_toml(when)}")
    if run:
        body.append(f"run = {_toml(run)}")
    if deck:
        body.append(f"deck = {_toml(deck)}")
    body.append(f"enabled = {_toml(on_now)}")
    with open(p, "w", encoding="utf-8") as fh:
        fh.write("\n".join(body) + "\n")
    return p


def events() -> list:
    from deck.base import core
    return sorted(set(core.OPS) | DERIVED)


def describe(name: str, spec: dict) -> str:
    acts = ([f"run {spec['run']}"] if spec.get("run") else []) + [
        f"deck {c}" for c in ([spec["deck"]] if isinstance(spec.get("deck"), str) else spec.get("deck") or [])]
    when = " if " + ", ".join(f"{k}={v}" for k, v in spec["when"].items()) if spec.get("when") else ""
    return (f"{'ON ' if enabled(name, spec) else 'off'} {name}: on {', '.join(spec.get('on') or ['?'])}{when} -> "
            + ("; ".join(acts) or "nothing") + (f"   ({spec['about']})" if spec.get("about") else ""))
