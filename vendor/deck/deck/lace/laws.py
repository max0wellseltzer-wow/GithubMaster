"""laws: the finish rules a repo writes in CLAUDE.md become checks Deck runs itself, not reminders the model keeps.

Repos say things like "Before finishing: `python -B workshop/bench/checkupGHM.py` must print `0 faults`" or
"Before saying done: `python3 -m unittest discover -s tests -q`. Report what it printed." Today the model must
remember the rule through a long context, run the command, wait, read and report: a turn or more each time, and the
rule slips (GithubMaster's checkupGHM rule has no hook behind it). Here Deck reads those sentences (CLAUDE.md in the
repo root and the session's folder), and at a Stop of a session that edited files in that repo:
  - a result for the files as they are now (res_judicata's store) that passed, and printed what the rule wants:
    nothing to say.
  - a result that failed, or lacks the text: the Stop is refused once, with the rule and the output's end.
  - no result yet: Deck starts the checks in the background (one repo at a time, in order) and Max is told; the
    result reaches the session with Max's next prompt, and the next Stop judges it.
Laws recognised: a line that says "before" + finishing/done/stopping/commit/you finish, with commands in `backticks`;
"must print `X`" / "must print X" sets the expected text. `deck lace laws [DIR]` lists what was read.
Two more kinds, checked before a tool runs (refused once per session and path or module; the second try passes):
  walls     "Never search or read `PATH`" / "Do not open `PATH`": a Read, Grep, Glob or shell command on PATH.
  stdlib    "Standard library only" / "No dependencies" / "stdlib only": an edit to a .py file that adds an import of
            a module that is neither in the standard library nor in the repo.
Escape: config "lace_laws": {"skip": ["substring of a command"]}; a Stop refused once goes through the second time.
"""
import os
import re
import sys
import time

from . import common, path, setting

NAME = "laws"
ABOUT = "CLAUDE.md finish rules (before finishing: `CMD` must print X) are run by Deck at Stop"
WHEN = re.compile(r"\bbefore\s+(?:finishing|saying\s+(?:it\s+is\s+|it's\s+)?done|you\s+(?:finish|stop|say\s+done)|"
                  r"stopping|done|a\s+commit|committing|ending|handing\s+off)\b", re.I)
TICKS = re.compile(r"`([^`]{3,200})`")
EXPECT = re.compile(r"must\s+print\s+(?:`([^`]+)`|\"([^\"]+)\"|'([^']+)'|([^.;,]+))", re.I)
CMDISH = re.compile(r"^(?:\S*python[\w.]*|py|pytest|npm|npx|cargo|go|make|deck|node|bash|sh|ruff|mypy|tox|\./)\b")


def read_laws(cwd: str) -> list:
    """[{cmd, expect, src, line}] from CLAUDE.md files of the repo root and cwd."""
    top = common.root(cwd) or cwd
    seen, out = set(), []
    skip = setting(NAME, "skip") or []
    for d in dict.fromkeys([top, cwd]):
        p = os.path.join(d or ".", "CLAUDE.md")
        try:
            with open(p, encoding="utf-8") as f:
                lines = f.read().splitlines()
        except (OSError, UnicodeDecodeError):
            continue
        for i, ln in enumerate(lines, 1):
            if not WHEN.search(ln):
                continue
            em = EXPECT.search(ln)
            expect = next((g for g in em.groups() if g), "").strip() if em else ""
            if em and em.group(4):  # unquoted: up to a parenthesis or a dash aside
                expect = re.split(r"\s+[(\u2014-]", expect)[0].strip()
            for cmd in TICKS.findall(ln):
                cmd = cmd.strip()
                if cmd == expect or not CMDISH.match(cmd) or cmd in seen:
                    continue
                if any(s and s in cmd for s in skip if isinstance(s, str)):
                    continue
                seen.add(cmd)
                out.append({"cmd": cmd, "expect": expect if em and em.start() > ln.find(cmd) else "",
                            "src": p, "line": i})
    return out


WALL = re.compile(r"\bnever\s+(?:search|read|open|cat|grep|look\s+in)(?:\s+or\s+(?:search|read|open))?\s+(?:a\s+|the\s+)?`([^`]+)`",
                  re.I)
LOOK = re.compile(r"^\s*(?:cat|grep|rg|find|head|tail|less|more|ls|tree|wc)\b")
STDLIB = re.compile(r"\b(?:standard[- ]library\s+only|stdlib\s+only|no\s+(?:third[- ]party\s+)?dependencies)\b", re.I)
_walls = {}


def read_walls(cwd: str) -> dict:
    """{"walls": [path...], "stdlib": bool} from the CLAUDE.md files read_laws reads; cached by their mtimes."""
    top = common.root(cwd) or cwd
    files = [os.path.join(d or ".", "CLAUDE.md") for d in dict.fromkeys([top, cwd])]
    stamp = tuple(os.path.getmtime(f) if os.path.isfile(f) else 0 for f in files)
    hit = _walls.get(tuple(files))
    if hit and hit[0] == stamp:
        return hit[1]
    out = {"walls": [], "stdlib": False, "top": top}
    for f in files:
        try:
            with open(f, encoding="utf-8") as fh:
                text = fh.read()
        except (OSError, UnicodeDecodeError):
            continue
        out["stdlib"] = out["stdlib"] or bool(STDLIB.search(text))
        for m in WALL.finditer(text):
            w = m.group(1).strip().rstrip("/")
            if w and " " not in w and not CMDISH.match(w) and w not in out["walls"]:
                out["walls"].append(w)
    _walls[tuple(files)] = (stamp, out)
    return out


def _touches(ev, wall: str) -> bool:
    if ev.tool in ("Read", "Grep", "Glob"):
        target = " ".join(str(ev.inp.get(k) or "") for k in ("file_path", "path", "pattern"))
    elif ev.cmd and LOOK.match(common.strip_cd(ev.cmd)[1]):  # a looking command, not a tool that takes the path
        target = ev.cmd
    else:
        return False
    return ("/" + wall.strip("/") + "/") in ("/" + target.replace("\\", "/") + "/") or wall in target


def _new_imports(ev, top: str) -> list:
    if ev.tool not in ("Edit", "MultiEdit", "Write") or not str(ev.inp.get("file_path") or "").endswith(".py"):
        return []
    import ast
    from .gauge import after
    fp, text = after(ev)
    if text is None:
        return []
    try:
        before = ""
        if os.path.isfile(fp):
            with open(fp, encoding="utf-8") as fh:
                before = fh.read()
    except (OSError, UnicodeDecodeError):
        before = ""

    def mods(src):
        try:
            tree = ast.parse(src)
        except (SyntaxError, ValueError):
            return set()
        got = set()
        for n in ast.walk(tree):
            if isinstance(n, ast.Import):
                got |= {a.name.split(".")[0] for a in n.names}
            elif isinstance(n, ast.ImportFrom) and not n.level and n.module:
                got.add(n.module.split(".")[0])
        return got
    here = os.path.dirname(fp)
    bad = []
    for m in sorted(mods(text) - mods(before)):
        if m in sys.stdlib_module_names or m == "__future__":
            continue
        if any(os.path.exists(os.path.join(d, m)) or os.path.exists(os.path.join(d, m + ".py")) for d in (top, here)):
            continue
        bad.append(m)
    return bad


def pre_tool(ev):
    w = read_walls(ev.cwd)
    if not w["walls"] and not w["stdlib"]:
        return None
    told = common.sess_load(ev.sid, NAME + "_told")
    for wall in w["walls"]:
        if _touches(ev, wall) and not told.get("wall:" + wall):
            told["wall:" + wall] = 1
            common.sess_save(ev.sid, NAME + "_told", told)
            return {"deny": f"deck laws: this repo's CLAUDE.md says never to read or search `{wall}`. If the user asked "
                            "for it, run the same call again (it passes the second time)."}
    if w["stdlib"]:
        bad = [m for m in _new_imports(ev, w["top"]) if not told.get("mod:" + m)]
        if bad:
            for m in bad:
                told["mod:" + m] = 1
            common.sess_save(ev.sid, NAME + "_told", told)
            return {"deny": f"deck laws: this repo's CLAUDE.md says standard library only, and this edit imports "
                            f"{', '.join(bad)} (not in the standard library or the repo). Use the standard library, "
                            "or send the same edit again if the user allowed it."}
    return None


def _key(cmd: str) -> str:
    return common.check_core(cmd) or " ".join(cmd.split())


def judge(cwd: str, law: dict, tree: str) -> tuple:
    """('pass'|'fail'|'none', result row)."""
    from . import res_judicata
    r = res_judicata.lookup(cwd, _key(law["cmd"]), tree)
    if not r:
        return "none", {}
    if r.get("verdict") != "PASS":
        return "fail", r
    if law.get("expect") and law["expect"] not in r.get("tail", ""):
        return "fail", r
    return "pass", r


def _edited(ev) -> bool:
    return bool(common.sess_load(ev.sid, NAME).get("edited"))


def post_tool(ev):
    if ev.tool in ("Edit", "Write", "MultiEdit", "NotebookEdit"):
        m = common.sess_load(ev.sid, NAME)
        if not m.get("edited"):
            m["edited"] = 1
            common.sess_save(ev.sid, NAME, m)
    return None


def _lock(top: str) -> str:
    return path("laws", common.digest(top) + ".lock")


def stop(ev):
    if ev.again or not _edited(ev):
        return None
    laws = read_laws(ev.cwd)
    if not laws:
        return None
    tree = common.tree_key(ev.cwd)
    if not tree:
        return None
    fails, missing = [], []
    for law in laws:
        v, r = judge(ev.cwd, law, tree)
        if v == "fail":
            fails.append((law, r))
        elif v == "none":
            missing.append(law)
    m = common.sess_load(ev.sid, NAME)
    if fails:
        key = tree + "|" + "|".join(sorted(f[0]["cmd"] for f in fails))
        if m.get("blocked") == key:
            return None
        m["blocked"] = key
        common.sess_save(ev.sid, NAME, m)
        law, r = fails[0]
        want = f" must print `{law['expect']}`" if law.get("expect") else " must pass"
        return {"block": (f"A finish rule of this repo fails on the files as they are now: `{law['cmd']}`{want} "
                          f"({os.path.basename(law['src'])} line {law['line']}). Deck ran it; its output ends:\n"
                          f"{r.get('tail', '')[-1500:]}\nFix it, or say why it may stay (this is asked once).")}
    if missing:
        top = common.root(ev.cwd) or ev.cwd
        from . import cells
        if not cells.lock_busy(_lock(top), 3600):
            cells.spawn(["deck.lace.laws", "run", "--cwd", top], path("laws", "run.log"), top)
        return {"message": "Deck is running this repo's finish checks in the background: "
                + ", ".join(f"`{x['cmd']}`" for x in missing[:3]) + ". The result reaches the session with your next "
                "prompt."}
    return None


def prompt(ev):
    """A background law run finished after the last turn: a failure is told to the session once."""
    laws = read_laws(ev.cwd) if _edited(ev) else []
    if not laws:
        return None
    tree = common.tree_key(ev.cwd)
    m = common.sess_load(ev.sid, NAME)
    out = []
    for law in laws:
        v, r = judge(ev.cwd, law, tree)
        if v == "fail" and m.get("told") != tree + law["cmd"]:
            m["told"] = tree + law["cmd"]
            out.append(f"DECK finish rule failed on the current files: `{law['cmd']}`"
                       + (f" (must print `{law['expect']}`)" if law.get("expect") else "")
                       + f"; output ends:\n{r.get('tail', '')[-800:]}")
    if out:
        common.sess_save(ev.sid, NAME, m)
        return {"context": "\n".join(out)}
    return None


def run_all(cwd: str, timeout: float = 900.0) -> int:
    """Run every law whose result for the current files is missing, in order; store each in res_judicata."""
    from . import cells, res_judicata
    top = common.root(cwd) or cwd
    lk = _lock(top)
    if not cells.lock_take(lk, 3600):
        print("laws: another run holds this repo")
        return 4
    bad = 0
    try:
        for law in read_laws(top):
            tree = common.tree_key(top)
            if judge(top, law, tree)[0] != "none":
                continue
            t = time.time()
            rc, out = cells.run_shell(law["cmd"], top, timeout)
            if common.tree_key(top) != tree:
                print(f"laws: files changed while `{law['cmd']}` ran; not stored")
                continue
            verdict = "FAIL" if rc != 0 else res_judicata.verdict_of(out, False)
            res_judicata.store(top, _key(law["cmd"]), tree, verdict, out)
            bad += verdict != "PASS"
            print(f"laws: {verdict} `{law['cmd']}` in {time.time() - t:.0f}s")
    finally:
        cells.lock_drop(lk)
    return 1 if bad else 0


def cli(args: list) -> int:
    if args[:1] == ["run"]:
        cwd = args[args.index("--cwd") + 1] if "--cwd" in args else os.getcwd()
        return run_all(cwd)
    cwd = args[0] if args else os.getcwd()
    laws = read_laws(cwd)
    if not laws:
        print("no finish rules found in CLAUDE.md here")
        return 0
    tree = common.tree_key(cwd)
    for law in laws:
        v, _ = judge(cwd, law, tree)
        print(f"{v:<5} `{law['cmd']}`" + (f" must print `{law['expect']}`" if law["expect"] else "")
              + f"  ({os.path.basename(law['src'])}:{law['line']})")
    return 0


if __name__ == "__main__":
    sys.exit(cli(sys.argv[1:]))
