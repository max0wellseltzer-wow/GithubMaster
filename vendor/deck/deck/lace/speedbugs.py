"""speedbugs: targets set on the gauge (tests >= 150, warnings <= 0), and one gauge line when a reading moves.

What it removes: the model holding targets in its head ("we had 150 tests, are any missing?", "were there warnings
before?"), re-reading notes or old output to compare, and the turn it takes to notice a count went down. The number
is read from the output by code and set against the target on the spot.

How: `deck lace speedbugs set NAME VALUE [--repo PATH] [--min|--max]` keeps a target (tests, failed, warnings,
errors; tests is a minimum, the others a maximum unless said). After a Bash call whose output has a number for a
target (pytest "N passed"/"N failed", unittest "Ran N tests"/"FAILED (failures=N)", "N warnings", "Found N errors"),
one line is added, only when a value changed since this session's last gauge: "gauge: tests 142 ▸ bug 150 (−8)".

Source: Hutchins, "How a cockpit remembers its speeds", Cognitive Science 19 (1995): speed bugs set on the airspeed
gauge turn a memory task into a glance (https://doi.org/10.1207/s15516709cog1903_1).

Escape: a line, never a refusal; `deck lace speedbugs clear NAME` removes a target.
Risk: an output that prints a matching phrase for some other reason gives a wrong reading.
"""
import os
import re

from . import common, path

NAME = "speedbugs"
ABOUT = "targets for test, failure, warning and error counts; one gauge line when a reading changes"
TABLE = "speedbugs.json"
MAX_KIND = ("failed", "warnings", "errors")
GLOBAL = "*"


def read(text: str) -> dict:
    """The gauge readings found in an output: tests, failed, warnings, errors."""
    g = {}
    for m in re.finditer(r"=+ ([^=\n]*\b\d+ (?:passed|failed|errors?|skipped|warnings?)\b[^=\n]*) =+", text):
        line = m.group(1)  # the pytest summary line (the last one wins)
        nums = {k: int(v) for v, k in re.findall(r"\b(\d+) (passed|failed|errors?|skipped|warnings?)\b", line)}
        e = nums.get("error", 0) + nums.get("errors", 0)
        g["tests"] = nums.get("passed", 0) + nums.get("failed", 0) + e
        g["failed"] = nums.get("failed", 0) + e
        if "warning" in nums or "warnings" in nums:
            g["warnings"] = nums.get("warning", 0) + nums.get("warnings", 0)
    ran = re.findall(r"^Ran (\d+) tests?\b", text, re.M)
    if ran:
        g["tests"] = int(ran[-1])
        f = re.findall(r"^FAILED \(([^)]*)\)", text, re.M)
        if f:
            g["failed"] = sum(int(n) for n in re.findall(r"(?:failures|errors)=(\d+)", f[-1]))
        elif re.search(r"^OK\b", text, re.M):
            g["failed"] = 0
    if "warnings" not in g:
        w = re.findall(r"\b(\d+) warnings?\b", text)
        if w:
            g["warnings"] = int(w[-1])
    e = re.findall(r"\bFound (\d+) errors?\b", text)
    if e:
        g["errors"] = int(e[-1])
    elif re.search(r"\bSuccess: no issues found\b|\bAll checks passed!", text):
        g["errors"] = 0
    return g


def _key(p: str) -> str:
    top = common.root(p) or os.path.abspath(p)
    return os.path.normcase(os.path.realpath(top))


def _table() -> dict:
    t = common.load(TABLE, {})
    return t if isinstance(t, dict) else {}


def bugs_for(cwd: str) -> dict:
    t = _table()
    if not t:
        return {}
    out = dict(t.get(GLOBAL) or {})
    if len(t) > (1 if GLOBAL in t else 0):
        out.update(t.get(_key(cwd), {}) if cwd else {})
    return out


def line(readings: dict, bugs: dict) -> str:
    parts = []
    for name, b in bugs.items():
        if name not in readings:
            continue
        v, target, kind = readings[name], b["value"], b.get("kind", "min")
        diff = v - target
        ok = v >= target if kind == "min" else v <= target
        mark = "met" if ok else ("−" if diff < 0 else "+") + f"{abs(diff):g}"
        parts.append(f"{name} {v:g} ▸ bug {target:g} ({mark})")
    return "gauge: " + " · ".join(parts) if parts else ""


def _after(ev):
    if ev.tool not in ("Bash", "PowerShell"):
        return None
    text = ev.text_out()
    r = read(text)
    if not r:
        return None
    bugs = bugs_for(common.cwd_of(ev.cmd, ev.cwd))
    r = {k: v for k, v in r.items() if k in bugs}
    if not r:
        return None
    s = common.sess_load(ev.sid, NAME)
    last = s.get("last") or {}
    if all(last.get(k) == v for k, v in r.items()):
        return None
    s["last"] = {**last, **r}
    common.sess_save(ev.sid, NAME, s)
    g = line(r, bugs)
    return {"context": g + " (targets: `deck lace speedbugs list`; drop one with `clear NAME`)"} if g else None


def post_tool(ev):
    return _after(ev)


def post_fail(ev):
    return _after(ev)


def cli(args: list) -> int:
    a = list(args)
    repo = None
    if "--repo" in a:
        i = a.index("--repo")
        repo = a[i + 1] if i + 1 < len(a) else os.getcwd()
        del a[i:i + 2]
    kind = None
    for f in ("--min", "--max"):
        if f in a:
            kind = f[2:]
            a.remove(f)
    key = _key(repo) if repo else GLOBAL
    t = _table()
    cmd = a[0] if a else "list"
    if cmd == "set" and len(a) >= 3:
        try:
            v = float(a[2])
        except ValueError:
            print(f"not a number: {a[2]}")
            return 2
        v = int(v) if v.is_integer() else v
        kind = kind or ("max" if a[1] in MAX_KIND else "min")
        t.setdefault(key, {})[a[1]] = {"value": v, "kind": kind}
        common.save(TABLE, t)
        print(f"bug set: {a[1]} {'>=' if kind == 'min' else '<='} {v} ({'all repos' if key == GLOBAL else key})")
        return 0
    if cmd == "clear" and len(a) >= 2:
        for k in ([key] if repo else list(t)):
            (t.get(k) or {}).pop(a[1], None)
        t = {k: v for k, v in t.items() if v}
        common.save(TABLE, t)
        print(f"cleared {a[1]}")
        return 0
    if cmd != "list":
        print("usage: deck lace speedbugs set NAME VALUE [--repo PATH] [--min|--max] | list | clear NAME [--repo PATH]")
        return 2
    if not t:
        print(f"no bugs set ({path(TABLE)})")
        return 0
    for k, bugs in sorted(t.items()):
        print("all repos:" if k == GLOBAL else f"{k}:")
        for n, b in bugs.items():
            print(f"  {n} {'>=' if b.get('kind') == 'min' else '<='} {b.get('value')}")
    return 0
