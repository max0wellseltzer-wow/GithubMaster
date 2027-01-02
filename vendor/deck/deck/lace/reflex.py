"""reflex: after an edit, start the check the session almost always runs next, before it asks.

What it removes: the wait (and the idle turn) between "edit done" and "tests done". Deck learns, per repo, how often
each kind of call follows each other kind (a bigram table over common.shape, from lace/calls.jsonl). When an Edit or
Write is followed by one check (Bash:check:*) with p >= p_min (0.6) over >= min_obs (5) observations, Deck runs the
last concrete command of that shape in the background, read-only, and stores the result in res_judicata under the tree
key taken BEFORE the run (and only if the tree is the same after). When the model then runs it, res_judicata answers
at once from the stored result. Branch prediction and speculative execution of read-only work; habit vs deliberation
(Keramati, Dezfouli, Piray 2011, PLoS Comput Biol 7(5): e1002055): a habit is taken when deliberating costs more than
the value it would add.

Hooks: post_tool on Edit/Write (spawns at most one `deck.lace.reflex warm` per repo, lock file with pid).
CLI: `deck lace reflex table [REPO]` (top transitions), `warm --cwd R -- CMD` (the runner).
Escape: DECK_FRESH=1 in front of the command runs it for real; an edit after the warm start makes the stored result
not apply (another tree).
Risk: a wasted background run when the guess is wrong or the model keeps editing; only commands common.check_core
calls pure checks are ever started.
"""
import json
import os
import sys
import time
from collections import defaultdict

from . import common, path, setting

NAME = "reflex"
ABOUT = "after an edit, starts the check this repo usually runs next in the background; its result waits in res_judicata"
EDITS = ("Edit", "Write", "MultiEdit", "NotebookEdit")


# ---- the bigram table ----

def build() -> dict:
    """{repo: {shape: {next shape: count}}} from calls.jsonl, each session's repo from capsule_cmds.jsonl."""
    from . import capsule
    tops = defaultdict(lambda: defaultdict(int))
    for r in capsule.read_rows(capsule.CMDS, 2_000_000):
        if r.get("top"):
            tops[r.get("sid", "")][r["top"]] += 1
    repo_of = {sid: max(c, key=c.get) for sid, c in tops.items()}
    seqs = defaultdict(list)
    for r in capsule.read_rows("calls.jsonl", 2_000_000):
        if r.get("sid") in repo_of and r.get("s"):
            seqs[r["sid"]].append(r["s"])
    table: dict = {}
    for sid, seq in seqs.items():
        t = table.setdefault(repo_of[sid], {})
        for a, b in zip(seq, seq[1:]):
            row = t.setdefault(a, {})
            row[b] = row.get(b, 0) + 1
    return table


def table(max_age: float = 60.0) -> dict:
    """The table, rebuilt when calls.jsonl grew and the cached one is older than max_age seconds."""
    p = path("calls.jsonl")
    try:
        st = os.stat(p)
        stamp = [st.st_size, st.st_mtime_ns]
    except OSError:
        return {}
    c = common.load(os.path.join("reflex", "table.json"), {})
    if c.get("stamp") == stamp or (c.get("repos") is not None and time.time() - c.get("built", 0) < max_age):
        return c.get("repos") or {}
    repos = build()
    common.save(os.path.join("reflex", "table.json"), {"stamp": stamp, "built": time.time(), "repos": repos})
    return repos


def predict(top: str, last: str, tbl: dict = None) -> tuple:
    """(most likely next shape, p, observations of `last`) in repo top."""
    row = ((tbl if tbl is not None else table()).get(top) or {}).get(last) or {}
    n = sum(row.values())
    if not n:
        return "", 0.0, 0
    nxt = max(row, key=row.get)
    return nxt, row[nxt] / n, n


def concrete(top: str, shp: str) -> tuple:
    """(cmd, cwd) of the last command of shape shp that succeeded in repo top, from the logs, then res_judicata."""
    from . import capsule
    for r in reversed(capsule.read_rows(capsule.CMDS, 1_000_000)):
        if r.get("top") == top and r.get("s") == shp and r.get("ok") and common.check_core(r.get("cmd", "")):
            return r["cmd"], r.get("cwd") or top
    last = common.load(os.path.join("last", common.digest(top) + ".json"), {})
    for core in sorted(last, key=lambda k: -last[k].get("t", 0)):
        if common.shape("Bash", {"command": core}) == shp:
            return core, top
    return "", ""


def _lock(top: str) -> str:
    return path("reflex", f"lock_{common.digest(top)}.pid")


# ---- the runner ----

def warm(cwd: str, cmd: str, timeout: float = 600.0, settle: float = 2.0, sid: str = "reflex") -> dict:
    """Run check cmd in cwd once the tree holds still; store into res_judicata under the tree it ran on.
    Returns the stored row, or {"skip": why}."""
    from . import res_judicata
    from .cells import run_shell
    core = common.check_core(cmd)
    if not core:
        return {"skip": "not a pure check"}
    wd = common.cwd_of(cmd, cwd)
    tree = common.tree_key(wd)
    for _ in range(5):  # wait until the edits stop
        if settle <= 0:
            break
        time.sleep(settle)
        now = common.tree_key(wd)
        if now == tree:
            break
        tree = now
    if not tree:
        return {"skip": "not in git"}
    if res_judicata.lookup(wd, core, tree):
        return {"skip": "already decided on this tree"}
    rc, text = run_shell(core, wd, timeout)
    if rc is None:
        return {"skip": text}
    if common.tree_key(wd) != tree:
        return {"skip": "files changed while it ran"}
    return res_judicata.store(wd, core, tree, res_judicata.verdict_of(text, rc != 0), text, sid)


# ---- hook ----

def _log(ev, ok: bool) -> None:
    """Log the call for learning, unless capsule (the call logger) runs on this same event and logs it already."""
    from . import capsule
    if "capsule" not in getattr(ev, "running", ()):
        capsule.record(ev, ok)


def post_fail(ev):
    _log(ev, False)
    return None


def post_tool(ev):
    _log(ev, True)
    if ev.tool not in EDITS:
        return None
    f = str(ev.inp.get("file_path") or ev.inp.get("notebook_path") or "")
    where = os.path.dirname(f) if f and os.path.isabs(f) and os.path.isdir(os.path.dirname(f)) else ev.cwd
    top = common.root(where) if where else ""
    if not top:
        return None
    shp, p, n = predict(top, common.shape(ev.tool, ev.inp))
    if not shp.startswith("Bash:check:") or p < float(setting(NAME, "p_min", 0.6)) or \
            n < int(setting(NAME, "min_obs", 5)):
        return None
    from .cells import lock_busy, spawn
    tmo = float(setting(NAME, "warm_timeout_s", 600))
    if lock_busy(_lock(top), tmo + 120):
        return None
    cmd, cwd = concrete(top, shp)
    core = common.check_core(cmd)
    if not core:
        return None
    from . import res_judicata
    if res_judicata.lookup(common.cwd_of(cmd, cwd), core):
        return None
    if not spawn(["deck.lace.reflex", "warm", "--cwd", cwd, "--sid", ev.sid[:12], "--", cmd],
                 path("reflex", "warm.log"), top):
        return None
    return {"context": f"Deck started `{core}` in the background (you usually run it next); asking for it soon "
                       "returns the stored result (an edit before then makes it run for real; DECK_FRESH=1 forces it)."}


# ---- cli ----

def cli(args: list) -> int:
    args = list(args)
    sub = args.pop(0) if args else "table"
    if sub == "warm":
        cmd = ""
        if "--" in args:
            i = args.index("--")
            args, cmd = args[:i], " ".join(args[i + 1:])
        opts = dict(zip(args[::2], args[1::2]))
        cwd = opts.get("--cwd", os.getcwd())
        top = common.root(cwd)
        if not cmd or not top:
            print("usage: deck lace reflex warm --cwd REPO -- CMD")
            return 2
        tmo = float(setting(NAME, "warm_timeout_s", 600))
        from .cells import lock_drop, lock_take
        if not lock_take(_lock(top), tmo + 120):
            print("a warm run is already going in this repo")
            return 0
        try:
            r = warm(cwd, cmd, tmo, float(setting(NAME, "settle_s", 2)), opts.get("--sid", "reflex"))
        finally:
            lock_drop(_lock(top))
        print(time.strftime("%H:%M:%S"), json.dumps({k: r.get(k) for k in ("skip", "core", "verdict", "tree") if k in r}))
        return 0
    if sub == "table":
        tbl = table(0)
        top = common.root(args[0]) if args else common.root(os.getcwd())
        repos = [top] if top in tbl else sorted(tbl)
        if not repos:
            print("no transitions learned yet (turn on capsule or reflex; calls are logged from then on)")
            return 0
        for r in repos[:5]:
            rows = []
            for a, nxt in tbl[r].items():
                n = sum(nxt.values())
                b = max(nxt, key=nxt.get)
                rows.append((nxt[b] / n, n, a, b))
            rows.sort(key=lambda x: (-x[1] * x[0], -x[0]))
            print(r)
            for p, n, a, b in rows[:10]:
                flag = "  <- warms" if b.startswith("Bash:check:") and a.split(":")[0] in EDITS and p >= float(
                    setting(NAME, "p_min", 0.6)) and n >= int(setting(NAME, "min_obs", 5)) else ""
                print(f"  {a} -> {b}  p={p:.2f} n={n}{flag}")
        return 0
    print("usage: deck lace reflex table [REPO] | warm --cwd REPO -- CMD")
    return 2


if __name__ == "__main__":
    sys.exit(cli(sys.argv[1:]))
