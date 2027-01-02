"""Systems: Deck operates the sibling repos (brain, autotrade.2, GithubMaster, assay, Forge, Ember) by name.

One TOML file per system in deck/systems/ (shared) or DECK_HOME/systems/ (this machine only):

    about = "what the system is"
    folders = ["GithubMaster", "githubmaster"]   # folder names looked for next to deck, in ~, at C:/
    names = ["ghm"]                              # other names it answers to
    python_min = "3.13"                          # older Python: refused (or set config var python_<system>)
    env = { PYTHONPATH = "src" }                 # added to the environment of every action
    words = ["workspace", "stack"]               # what work belongs here (routing)
    probe = "version"                            # a quick read action `deck sys status` runs

    [actions.doctor]
    about = "is a workspace alive"
    cmd = "{python} -B loadout/ghmGHM.py doctor {args}"
    kind = "read"            # read | test | heavy | net | write | service
    args = "[FOLDER]"        # what {args} takes; [..] means optional
    default_args = "{deck}"  # used when no args are given
    flags = ["--cap"]        # the only dash arguments passed on ([] = none); without the key every argument passes
    needs = ["forge/teeth.py"]  # files of the system the action needs; a copy without them is refused, no lock taken
    words = ["doctor", "faults"]

Kinds: read and test run at once; heavy holds one machine-wide lock (one heavy job at a time); net needs --net;
write needs Max (--yes; a Claude session is refused); service is started, listed and stopped (start/ps/stop).
An action that runs a command its caller names (forge teeth --check CMD, an exam's own check) is heavy, not read.
The cwd of every action is the system's folder, so a relative path argument is read from there: pass absolute paths.
Nothing that trades or spends money runs: an action whose name or command looks like it is refused, always.

Every run is an ordinary Deck run named sys:SYSTEM:ACTION (log in DECK_HOME/runs, recorded on the board), so a task
step can carry it: deck step ID TEXT --run sys:brain:test.
"""
import json
import os
import re
import shlex
import signal
import subprocess
import sys
import time
from contextlib import contextmanager

from deck.base import core, store
from deck.run import runner

KINDS = ("read", "test", "heavy", "net", "write", "service")
FREE = ("read", "test")
MONEY = re.compile(r"\b(buy|sell|orders?|place[\s_-]*orders?|broker|brokerage|live[\s_-]*(account|trad\w*)|"
                   r"trade|trades|trading|withdraw\w*|deposit\w*|transfer|payment|pay|purchase|checkout|"
                   r"metatrader|mt[45]|alpaca|ibkr|stripe|invoice)\b", re.I)
STOP_WAIT = 2.5  # seconds `deck sys stop` waits for a service's processes to end
STOP = set("a an the of to in on for is it its and or do does did what which how me my show tell run get any all "
           "this that there are be with from by at as".split())


# ---------------- the systems ----------------

def system_dirs() -> list:
    return store.kind_dirs("systems")


FIELDS = {str: ("about", "probe", "cmd", "args", "default_args"), dict: ("env", "actions"), list: ("names", "folders"),
          (list, str): ("words", "flags", "needs")}  # of a system or an action: what the code below takes for granted


def _checked(spec: dict) -> dict:
    """The system, or ValueError for a field of another type than Deck reads, which would stop the others too."""
    acts = spec.get("actions", {})
    for where, x in [("", spec), *((f"actions.{n}: ", a) for n, a in (acts.items() if isinstance(acts, dict) else ()))]:
        if not isinstance(x, dict):
            raise ValueError(f"{where}a table of about, cmd, kind, ... is wanted, not {x!r:.40}")
        for kind, names in FIELDS.items():
            for k in names:
                v = x.get(k)
                if v is not None and not (isinstance(v, kind) and (not isinstance(v, list) or all(isinstance(i, str) for i in v))):
                    raise ValueError(f"{where}{k} = {v!r:.40} is no " + (
                        {str: "text", dict: "table"}.get(kind) or "list of texts"))
        float(x.get("timeout") or 0)
    return spec


def all_systems() -> dict:
    import tomllib
    out = {}
    for d in system_dirs():
        for f in sorted(os.listdir(d)):
            if not f.endswith(".toml"):
                continue
            try:
                with open(os.path.join(d, f), "rb") as fh:
                    spec = _checked(tomllib.load(fh))
            except (OSError, ValueError, TypeError) as e:  # ValueError: not TOML, not UTF-8, or not what a system holds
                spec = {"about": f"BROKEN: {e}", "actions": {}}
            spec["file"] = os.path.join(d, f)
            out[f[:-5]] = spec
    return out


def resolve(name: str, systems: dict | None = None) -> tuple:
    systems = all_systems() if systems is None else systems
    n = name.lower()
    for k, v in systems.items():
        if n == k.lower() or n in [x.lower() for x in v.get("names", []) + v.get("folders", [])]:
            return k, v
    raise KeyError(f"no system {name!r}. Have: {', '.join(systems) or 'none'}")


def _env_name(key: str) -> str:
    return "DECK_" + re.sub(r"\W", "_", key.upper())


def folder(key: str, spec: dict) -> str:
    """The system's folder on this machine, or '' when it is not here."""
    v = store.config().get("vars", {}).get(key) or os.environ.get(_env_name(key))
    if v:
        return os.path.expanduser(v)
    for f in spec.get("folders", [key]):
        d = runner.repo_dir(f)
        if os.path.isdir(d):
            return d
    return ""


def python_for(key: str, spec: dict) -> tuple:
    """(command that starts Python for this system, '' or why it cannot run)."""
    own = store.config().get("vars", {}).get("python_" + key)
    if own:
        return own, ""
    exe = _quote(sys.executable)
    need = spec.get("python_min")
    if need:
        want = tuple(int(x) for x in str(need).split("."))
        if sys.version_info[:len(want)] < want:
            have = ".".join(map(str, sys.version_info[:2]))
            return exe, (f"{key} needs Python {need}, this is {have}: set it once with "
                         f"deck sys python {key} \"PATH-TO-PYTHON{need}\"")
    return exe, ""


def _quote(x: str) -> str:
    return subprocess.list2cmdline([x]) if os.name == "nt" else shlex.quote(x)


def money(*texts) -> str:
    for t in texts:
        m = MONEY.search(t or "")
        if m:
            return m.group(0)
    return ""


def _required(argspec: str) -> list:
    return [w for w in (argspec or "").split() if not w.startswith("[")]


def lacks(where: str, a: dict) -> list:
    """The files an action needs (`needs`, relative to the system's folder) that this copy of the system has not got."""
    return [n for n in a.get("needs", []) if not os.path.exists(os.path.join(where, n))]


def _action(system: str, action: str) -> dict:
    """The action's spec, or {} when the system or the action is not known (run() then says which)."""
    try:
        return resolve(system)[1].get("actions", {}).get(action, {})
    except KeyError:
        return {}


def _lacks_text(key: str, action: str, where: str, gone: list) -> str:
    return (f"{key} {action} is not in this copy of {key} (no {', '.join(gone)} in {where}): "
            f"update that folder, then run it again")


def build(key: str, spec: dict, action: str, args: list) -> tuple:
    """(action spec, command line, '' or why it may not run)."""
    acts = spec.get("actions", {})
    if action not in acts:
        raise KeyError(f"{key} has no action {action!r}. Have: {', '.join(acts) or 'none'}")
    a = acts[action]
    if a.get("kind", "read") not in KINDS:
        return a, "", f"refused: {key} {action} has kind {a.get('kind')!r}; kinds are {', '.join(KINDS)}"
    hit = money(action, a.get("cmd", ""), a.get("about", ""), " ".join(args))
    if hit or a.get("money"):
        return a, "", (f"refused: {key} {action} looks like it trades or spends money ({hit or 'money = true'}). "
                       f"Deck never runs that; the user runs it themselves.")
    if not args and a.get("default_args"):
        args = [a["default_args"]]
    need = _required(a.get("args", ""))
    if len(args) < len(need):
        return a, "", f"{key} {action} needs {a.get('args')}: deck sys run {key} {action} {a.get('args')}"
    if "flags" in a:  # the action names every flag it passes on, so one that deletes (forge doctor --sweep) is out
        odd = [x for x in args if x.startswith("-") and x.split("=", 1)[0] not in a["flags"]]
        if odd:
            return a, "", (f"refused: {key} {action} does not pass {odd[0][:40]!r} on; it takes "
                           f"{', '.join(a['flags']) or 'no flags'}")
    held = [x for x in args if not re.fullmatch(r"\{\w+\}", x) and os.name == "nt" and re.search(r'[&|<>^%!"\r\n]', x)]
    if held:  # cmd.exe reads these even inside quotes; POSIX quoting (shlex) is whole, so there they are passed as text
        return a, "", f"refused: argument {held[0][:60]!r} holds characters cmd.exe would run; pass plain words and paths"
    py, why = python_for(key, spec)
    cmd = a.get("cmd", "").replace("{python}", py)
    cmd = cmd.replace("{args}", " ".join(x if re.fullmatch(r"\{\w+\}", x) else _quote(x) for x in args))
    return a, cmd.strip(), why


@contextmanager
def _env(extra: dict):
    old = {k: os.environ.get(k) for k in extra}
    try:
        for k, v in extra.items():
            os.environ[k] = str(v) + (os.pathsep + old[k] if old[k] and k.upper().endswith("PATH") else "")
        yield
    finally:
        for k, v in old.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v


def run(system: str, action: str, args: list | None = None, yes: bool = False, net: bool = False, by: str = "",
        wait: float = 0, echo=print) -> int:
    """Run one action of one system as a Deck run. Exit 0 ok, 1 failed, 2 refused, 4 busy."""
    key, spec = resolve(system)
    a, cmd, why = build(key, spec, action, list(args or []))
    if why:
        echo(why)
        return 2
    kind = a.get("kind", "read")
    if kind == "service":
        echo(f"{key} {action} stays running: deck sys start {key} {action}")
        return 2
    if kind == "net" and not net:
        echo(f"{key} {action} uses the network ({a.get('about', '')}); add --net to run it")
        return 2
    if kind == "write":
        if runner.is_agent():
            echo(f"refused: {key} {action} writes files; only the user runs it (deck sys run {key} {action} ... --yes)")
            return 2
        if not yes:
            echo(f"{key} {action} writes files; add --yes to run it")
            return 2
    where = folder(key, spec)
    if not where:
        echo(f"{key} is not on this machine (looked for {', '.join(spec.get('folders', [key]))}; "
             f"set {_env_name(key)} or config vars.{key})")
        return 2
    gone = lacks(where, a)
    if gone:  # an older copy of the system: said plainly here, before any lock is taken or a command fails oddly
        echo(_lacks_text(key, action, where, gone))
        return 2
    locks = [f"sys-{key}"] if kind in ("heavy", "write", "net") else []
    if kind == "heavy":
        locks.append("heavy-job")
    rs = {"about": a.get("about", ""), "cwd": where, "steps": [cmd], "locks": locks,
          "timeout": a.get("timeout", 600), "confirm": kind == "write"}
    with _env(spec.get("env", {})):
        return runner.run(f"sys:{key}:{action}", {}, yes=True, wait=wait, by=by, echo=echo, spec=rs)


def run_named(name: str, args: dict | None = None, yes: bool = False, by: str = "", echo=print, wait: float = 0) -> int:
    """A Deck run name sys:SYSTEM:ACTION[:ARGS...], as a task step or the queue carries it."""
    parts = name.split(":", 3)
    if len(parts) < 3:
        echo(f"a system run is sys:SYSTEM:ACTION, not {name!r}")
        return 2
    from deck.base import plugins
    extra = plugins.split(parts[3]) if len(parts) > 3 else []
    return run(parts[1], parts[2], extra, yes=yes, by=by, wait=wait, echo=echo)


# ---------------- monitor ----------------

def _git(where: str, *a) -> str:
    try:
        p = subprocess.run(["git", "-C", where, *a], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True,
                           encoding="utf-8", errors="replace",
                           timeout=10)
        return p.stdout.strip() if p.returncode == 0 else ""
    except (OSError, subprocess.TimeoutExpired):
        return ""


def _ago(secs: float) -> str:
    """Whole units, rounded down: 59 minutes 59 seconds is 59m, never 60m."""
    secs = max(0, secs)
    for unit, n in (("d", 86400), ("h", 3600), ("m", 60)):
        if secs >= n:
            return f"{int(secs // n)}{unit}"
    return f"{int(secs)}s"


def probe(key: str, spec: dict, where: str) -> dict:
    """Run the system's probe action straight (not recorded): ok, ms, last line."""
    name = spec.get("probe")
    if not name or name not in spec.get("actions", {}):
        return {"action": None}
    a, cmd, why = build(key, spec, name, [])
    if why or a.get("kind") not in FREE:
        return {"action": name, "ok": False, "line": why or f"probe must be read or test, not {a.get('kind')}"}
    t0 = time.perf_counter()
    try:
        with _env(spec.get("env", {})):
            p = subprocess.run(cmd, shell=True, cwd=where, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                               text=True, encoding="utf-8", errors="replace", timeout=float(a.get("timeout", 60)))
        code, out = p.returncode, p.stdout
    except subprocess.TimeoutExpired:
        code, out = 124, "timed out"
    lines = [x.strip() for x in out.splitlines() if x.strip()]
    return {"action": name, "ok": code == 0, "code": code, "ms": round((time.perf_counter() - t0) * 1000),
            "line": (lines[-1] if lines else "")[:120]}


def status(with_probe: bool = True) -> list:
    runs = core.state().get("runs", [])
    out = []
    for key, spec in all_systems().items():
        where = folder(key, spec)
        row = {"system": key, "about": spec.get("about", ""), "folder": where or None,
               "actions": sorted(spec.get("actions", {}))}
        _, why = python_for(key, spec)
        row["python"] = why or "ok"
        if where:
            row["branch"] = _git(where, "rev-parse", "--abbrev-ref", "HEAD") or None
            dirty = _git(where, "status", "--porcelain")
            row["dirty"] = len(dirty.splitlines()) if dirty else 0
            ct = _git(where, "log", "-1", "--format=%ct")
            row["head_age_s"] = round(time.time() - int(ct)) if ct.isdigit() else None
            if with_probe and not why:
                row["probe"] = probe(key, spec, where)
        mine = [r for r in runs if str(r.get("string", "")).startswith(f"sys:{key}:")]
        row["last_run"] = mine[-1] if mine else None
        row["services"] = [s for s in services() if s["system"] == key]
        out.append(row)
    return out


def status_text(rows: list) -> str:
    lines = []
    for r in rows:
        if not r["folder"]:
            lines.append(f"{r['system']:<13} MISSING  not on this machine")
            continue
        pr = r.get("probe") or {}
        health = "ok" if r["python"] == "ok" and pr.get("ok", True) else "DOWN"
        bits = [f"{r['system']:<13} {health:<8}", f"{r.get('branch') or '?'}", f"{r.get('dirty', 0)} dirty"]
        if r.get("head_age_s") is not None:
            bits.append(f"head {_ago(r['head_age_s'])} old")
        if pr.get("action"):
            bits.append(f"probe {pr['action']} {'ok' if pr.get('ok') else 'FAIL'} {pr.get('ms', '?')}ms")
        if r["python"] != "ok":
            bits.append(r["python"])
        lr = r.get("last_run")
        if lr:
            bits.append(f"last {lr['string'][5 + len(r['system']):]} {'ok' if lr.get('ok') else 'FAILED'}")
        if r["services"]:
            bits.append("up: " + ", ".join(s["action"] for s in r["services"] if s["alive"]))
        lines.append("  ".join(bits))
        if pr.get("action") and not pr.get("ok"):
            lines.append(f"{'':<13}   | {pr.get('line', '')}")
    return "\n".join(lines) or "no systems (add TOML files to deck/systems/ or DECK_HOME/systems/)"


# ---------------- route ----------------

def _words(text: str) -> list:
    return [w for w in re.findall(r"[a-z0-9_.]+", text.lower().replace("-", " ")) if len(w) > 1 and w not in STOP]


def route(text: str, n: int = 3, systems: dict | None = None) -> list:
    """Score every action against the words of a piece of work: [(score, system, action, about, kind)], best first.
    A system named in the text counts most, then the action's own name and words, then system words, then its about."""
    systems = all_systems() if systems is None else systems
    q = set(_words(text))
    found = []
    for key, spec in systems.items():
        names = {key.lower(), *[x.lower() for x in spec.get("names", []) + spec.get("folders", [])]}
        named = 4.0 if q & names else 0.0
        sys_w = len(q & set(spec.get("words", [])))
        for act, a in spec.get("actions", {}).items():
            s = named + 1.0 * sys_w
            s += 3.0 if act.lower() in q else 0.0
            s += 2.0 * len(q & set(a.get("words", [])))
            s += 0.5 * len(q & set(_words(a.get("about", ""))))
            if s > 0:
                found.append((round(s, 2), key, act, a.get("about", ""), a.get("kind", "read")))
    found.sort(key=lambda x: (-x[0], x[1], x[2]))
    return found[:n]


# ---------------- services ----------------

def _svc_file() -> str:
    return os.path.join(store.home(), "services.json")


def _alive(pid: int) -> bool:
    if os.name == "nt":
        p = subprocess.run(["tasklist", "/FI", f"PID eq {pid}", "/NH"], stdout=subprocess.PIPE, text=True,
                           encoding="utf-8", errors="replace")
        return str(pid) in p.stdout
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    try:  # a child of this process that already ended is a zombie until reaped
        return os.waitpid(pid, os.WNOHANG) == (0, 0)
    except ChildProcessError:  # another process's child: one that ended and was not collected yet is not alive
        return not _ended(pid)


def _born(pid: int) -> str:
    """When this process began, as the system tells it ('' when it does not): a number is given out again after a
    reboot, or once its process ended, so the number alone does not say that it is still the service."""
    if os.name == "nt":
        import ctypes
        k, t = ctypes.windll.kernel32, (ctypes.c_ulonglong * 4)()
        k.OpenProcess.restype = ctypes.c_void_p
        h = k.OpenProcess(0x1000, False, pid)  # PROCESS_QUERY_LIMITED_INFORMATION
        if not h:
            return ""
        got = k.GetProcessTimes(ctypes.c_void_p(h), *(ctypes.byref(t, 8 * i) for i in range(4)))
        k.CloseHandle(ctypes.c_void_p(h))
        return str(t[0]) if got else ""
    try:
        with open(f"/proc/{pid}/stat", "rb") as f:
            return f.read().rpartition(b")")[2].split()[19].decode()
    except (OSError, IndexError):
        pass
    try:  # macOS
        return " ".join(subprocess.run(["ps", "-o", "lstart=", "-p", str(pid)], capture_output=True, text=True,
                                       encoding="utf-8", errors="replace", timeout=10).stdout.split())
    except (OSError, subprocess.SubprocessError):
        return ""


def _taken(v: dict) -> bool:
    """This service's number belongs to another process now: the service ended. False for a row of an older Deck."""
    now = _born(v["pid"]) if v.get("born") else ""
    return bool(now) and now != v["born"]


def _ended(pid: int) -> bool:
    """Linux: the process ended and nobody collected it (a zombie). In a container whose pid 1 collects late or
    never, a service that ended read as up: `start` said "already up" and `stop` waited for it."""
    try:
        with open(f"/proc/{pid}/stat", "rb") as f:
            return f.read().rpartition(b")")[2].split()[:1] == [b"Z"]
    except OSError:
        return False


def services() -> list:
    reg = store._read_json(_svc_file(), {}) or {}
    return [{"system": v["system"], "action": v["action"], "pid": v["pid"], "log": v["log"],
             "started": v["started"], "alive": _alive(v["pid"]) and not _taken(v)} for v in reg.values()]


def start(system: str, action: str, args: list | None = None, echo=print) -> int:
    key, spec = resolve(system)
    a, cmd, why = build(key, spec, action, list(args or []))
    if why:
        echo(why)
        return 2
    if a.get("kind") != "service":
        echo(f"{key} {action} is a {a.get('kind', 'read')} action, not a service: deck sys run {key} {action}")
        return 2
    where = folder(key, spec)
    if not where:
        echo(f"{key} is not on this machine")
        return 2
    gone = lacks(where, a)
    if gone:
        echo(_lacks_text(key, action, where, gone))
        return 2
    reg = store._read_json(_svc_file(), {}) or {}
    sid = f"{key}:{action}"
    if sid in reg and _alive(reg[sid]["pid"]) and not _taken(reg[sid]):
        echo(f"{sid} already up, pid {reg[sid]['pid']}, log {reg[sid]['log']}")
        return 0
    d = os.path.join(store.home(), "services")
    os.makedirs(d, exist_ok=True)
    logp = os.path.join(d, f"{key}-{action}.log")
    kw = {"creationflags": 0x08000000 | 0x00000200} if os.name == "nt" else {"start_new_session": True}
    with _env(spec.get("env", {})), open(logp, "a") as log:
        p = subprocess.Popen(cmd, shell=True, cwd=where, stdout=log, stderr=subprocess.STDOUT,
                             stdin=subprocess.DEVNULL, **kw)
    p.returncode = 0  # a service, detached on purpose and never waited on: dropping it must not warn "still running"
    reg[sid] = {"system": key, "action": action, "pid": p.pid, "cmd": cmd, "log": logp, "started": time.time(),
                "born": _born(p.pid)}
    store._write_json(_svc_file(), reg)
    echo(f"{sid} up, pid {p.pid}, log {logp}")
    return 0


def _group_left(pgid: int) -> bool:
    """POSIX: a process of this process group still runs. A service is started as the leader of its own group, so
    this sees the service itself when the kept pid is only the `sh -c` wrapper that started it (dash keeps one for a
    plain command). Windows has no such groups (stop ends the whole tree with taskkill /T): never, there."""
    if os.name != "nt":
        try:
            os.killpg(pgid, 0)
        except ProcessLookupError:
            return False
        except PermissionError:
            return True
        return _group_runs(pgid)
    return False


def _group_runs(pgid: int) -> bool:
    """Linux, for a group a signal still reaches: one of it runs. An ended process nobody collected yet does not
    count. Without /proc (macOS) the signal's answer is all there is: yes."""
    try:
        pids = [x for x in os.listdir("/proc") if x.isdigit()]
    except OSError:
        return True
    for x in pids:
        try:
            with open(f"/proc/{x}/stat", "rb") as f:
                state, _ppid, pgrp = f.read().rpartition(b")")[2].split()[:3]
        except (OSError, ValueError):
            continue
        if int(pgrp) == pgid and state not in (b"Z", b"X"):
            return True
    return False


def _end_group(pid: int) -> bool:
    """POSIX: ask the service's whole process group to end and wait up to STOP_WAIT seconds for all of it.
    True when some of it still runs after that."""
    def left() -> bool:  # _alive first: it collects the kept pid when that is a child of this process
        return _alive(pid) or _group_left(pid)
    if not left():
        return False
    if os.name != "nt":
        try:
            os.killpg(pid, signal.SIGTERM)
        except ProcessLookupError:
            pass
    for _ in range(round(STOP_WAIT / 0.05)):
        if not left():
            return False
        time.sleep(0.05)
    return left()


def stop(system: str, action: str = "", echo=print) -> int:
    """Exit 0 when every service named was stopped, 1 when one still runs after the wait, 2 when none was up."""
    key, _ = resolve(system)
    reg = store._read_json(_svc_file(), {}) or {}
    hits = [k for k in reg if k.startswith(key + ":") and (not action or k == f"{key}:{action}")]
    if not hits:
        echo(f"nothing of {key} is running under Deck")
        return 2
    code = 0
    for k in hits:
        pid = reg[k]["pid"]
        if _taken(reg[k]):
            echo(f"{k} had already ended (its pid {pid} is another program's now, left alone)")
            del reg[k]
            continue
        if os.name == "nt":
            if _alive(pid):
                subprocess.run(["taskkill", "/PID", str(pid), "/T", "/F"], stdout=subprocess.DEVNULL,
                               stderr=subprocess.DEVNULL)
        elif _end_group(pid):  # kept in the list, so the same stop can be run again; "stopped" would not be true
            echo(f"{k} not stopped (pid {pid}): still running {STOP_WAIT} s after it was told to end; "
                 f"run deck sys stop {k.replace(':', ' ', 1)} again")
            code = 1
            continue
        echo(f"{k} stopped (pid {pid})")
        del reg[k]
    store._write_json(_svc_file(), reg)
    return code


# ---------------- command line ----------------

HELP = """deck sys: operate brain, autotrade.2, GithubMaster, assay, Forge and Ember from Deck
 sys [status] [--json] [--fast]        each system: here?, branch, dirty files, head age, a live probe, last run
 sys list [SYSTEM]                     the systems, or one system's actions with kind and arguments
 sys run SYSTEM ACTION [ARGS]... [--net] [--yes] [--wait S]   one action as a Deck run (logged, on the board);
                                       --json reaches an action that lists it in its flags (forge teeth);
                                       a relative path is read from the system's folder, so pass absolute paths
 sys route TEXT... [--go] [--json]     which system and action fit a piece of work; --go runs the best when it is
                                       a read or test action that needs no arguments; a system that is not on this
                                       machine is marked
 sys start|stop SYSTEM [ACTION] | sys ps          long-running services (the GithubMaster dashboard)
 sys python SYSTEM PATH                which Python runs that system (autotrade.2 needs 3.13)
 A task step runs one too: deck step ID TEXT --run sys:SYSTEM:ACTION[:ARGS]. Nothing that trades or spends runs."""


def _jsonp(x) -> None:
    print(json.dumps(x, indent=1, ensure_ascii=False, default=str))


def cli(a: list, by: str = "") -> int:
    from deck.base.args import boolean as _bool, flag as _flag
    as_json = _bool(a, "--json")
    sub = a.pop(0) if a else "status"
    if sub in ("help", "-h", "--help"):
        print(HELP)
    elif sub == "status":
        rows = status(with_probe=not _bool(a, "--fast"))
        _jsonp(rows) if as_json else print(status_text(rows))
        return 0 if all(r["folder"] and r["python"] == "ok" and (r.get("probe") or {}).get("ok", True)
                        for r in rows) else 1
    elif sub == "list":
        systems = all_systems()
        if a:
            key, spec = resolve(a[0], systems)
            if as_json:
                _jsonp(spec)
                return 0
            where = folder(key, spec)
            print(f"{key}: {spec.get('about', '')}  [{where or 'not here'}]")
            for n, x in spec.get("actions", {}).items():
                gone = lacks(where, x) if where else []
                print(f"  {n:<10} {x.get('kind', 'read'):<8} {x.get('args', ''):<22} {x.get('about', '')}"
                      + (f"  [not in this copy: no {', '.join(gone)}]" if gone else ""))
        else:
            if as_json:
                _jsonp({k: {"about": v.get("about", ""), "actions": sorted(v.get("actions", {}))}
                        for k, v in systems.items()})
                return 0
            for k, v in systems.items():
                print(f"{k:<13} {len(v.get('actions', {})):>2} actions  {v.get('about', '')}")
    elif sub == "run":
        yes, net = _bool(a, "--yes"), _bool(a, "--net")
        wait = float(_flag(a, "--wait", 0))
        if len(a) < 2:
            raise ValueError("deck sys run SYSTEM ACTION [ARGS]")
        # --json was taken off the line as Deck's own flag; an action that names it in `flags` gets it back, so
        # this form and the task-step form (sys:SYSTEM:ACTION:ARGS) send the action the same arguments
        mine = as_json and "--json" in _action(a[0], a[1]).get("flags", [])
        return run(a[0], a[1], a[2:] + ["--json"] * mine, yes=yes, net=net, by=by, wait=wait)
    elif sub == "route":
        go = _bool(a, "--go")
        text = " ".join(a)
        systems = all_systems()
        hits = route(text, systems=systems)
        here = {k: bool(folder(k, systems[k])) for k in {h[1] for h in hits}}
        if as_json:
            _jsonp([{"score": s, "system": k, "action": n, "about": ab, "kind": kd, "here": here[k]}
                    for s, k, n, ab, kd in hits])
            return 0 if hits else 1
        if not hits:
            print(f"no system fits {text!r}: deck sys list")
            return 1
        for s, k, n, ab, kd in hits:
            print(f"{s:>5}  deck sys run {k} {n}  ({kd}) {ab}" + ("" if here[k] else "  [not on this machine]"))
        if go:
            s, k, n, _, kd = hits[0]
            need = _required(systems[k]["actions"][n].get("args", ""))
            if kd not in FREE or need:
                print(f"not run: {k} {n} is {kd}" + (f" and needs {' '.join(need)}" if need else "") +
                      "; run it yourself with the line above")
                return 2
            return run(k, n, [], by=by)
    elif sub == "start":
        if len(a) < 2:
            raise ValueError("deck sys start SYSTEM ACTION")
        return start(a[0], a[1], a[2:])
    elif sub == "stop":
        if not a:
            raise ValueError("deck sys stop SYSTEM [ACTION]")
        return stop(a[0], a[1] if len(a) > 1 else "")
    elif sub == "ps":
        rows = services()
        if as_json:
            _jsonp(rows)
        for r in rows if not as_json else []:
            print(f"{r['system']}:{r['action']:<10} {'up' if r['alive'] else 'DEAD'}  pid {r['pid']}  "
                  f"for {_ago(time.time() - r['started'])}  log {r['log']}")
        if not rows and not as_json:
            print("no services started by Deck")
    elif sub == "python":
        if len(a) < 2:
            raise ValueError("deck sys python SYSTEM PATH")
        key, _ = resolve(a[0])
        print(_set_var("python_" + key, a[1]))
    else:
        raise ValueError(f"unknown: deck sys {sub}. See deck sys help")
    return 0


def _set_var(name: str, value: str) -> str:
    cfg = store.config()
    cfg.setdefault("vars", {})[name] = value
    store.save_config(cfg)
    return f"{name} = {value}"


# ---------------- MCP ----------------

_S, _B, _A = "string", "boolean", "array"
MCP_TOOLS = {
    "deck_sys_status": ("Each operated system (brain, autotrade.2, GithubMaster, assay, Forge, Ember): on this "
                        "machine?, branch, dirty files, a live probe, its last run. fast=true skips the probes.",
                        {"fast": (_B, "skip the live probes", False)},
                        lambda d: ["sys", "status", "--json"] + (["--fast"] if d.get("fast") else [])),
    "deck_sys_list": ("The systems Deck operates, or one system's actions with kind and arguments.",
                      {"system": (_S, "a system name", False)},
                      lambda d: ["sys", "list"] + ([d["system"]] if d.get("system") else [])),
    "deck_sys_route": ("Which system and action fit a piece of work, best first. go=true runs the best one when it "
                       "is a read or test action with no arguments.",
                       {"text": (_S, "the work, in words", True), "go": (_B, "run the best fit", False)},
                       lambda d: ["sys", "route", d["text"]] + (["--go"] if d.get("go") else [])),
    "deck_sys_run": ("Run one action of a system (logged as a Deck run). Write actions are the user's; nothing that "
                     "trades or spends runs. net=true allows an action that uses the network.",
                     {"system": (_S, "system name", True), "action": (_S, "action name", True),
                      "args": (_A, "arguments for the action", False), "net": (_B, "allow network", False)},
                     lambda d: ["sys", "run", d["system"], d["action"], *[str(x) for x in d.get("args") or []]]
                     + (["--net"] if d.get("net") else [])),
    "deck_sys_ps": ("Long-running services Deck started for the systems, alive or dead.", {}, lambda d: ["sys", "ps"]),
}
