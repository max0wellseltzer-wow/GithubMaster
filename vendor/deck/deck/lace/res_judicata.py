"""res_judicata: a check already decided on these exact files is not tried again (law: a matter judged stays judged).

A check is a pure command whose result depends only on the tree: tests, linters, type checks, builds (common.CHECKS).
After it runs, Deck keeps (check, tree key) -> verdict and the output's tail. When any session runs the same check on
the same files again, the call is refused and the refusal carries the stored result: no wait, no output to re-read,
no "let me re-run to confirm" turn. Any edit, commit or new file changes the tree key, so the check runs for real.

Also the memory a handoff loses (coordination thread, PR 32: 0 of 3 endings kept the last test result): every new
or compacted context is told the last result of each check in its repo and whether the files changed since.

In `mypy a.py 2>&1 | tail -3` the exit code is tail's, so a check that never ran (mypy is not installed) looks green.
Behind a pipe a pass is kept only when the check's own words say so, else nothing is kept and it runs again.

Escape: put DECK_FRESH=1 in front of the command. A check that gave two verdicts on one tree is flaky and is never
answered from memory again.
"""
import os
import re
import time

from . import common, path

NAME = "res_judicata"
ABOUT = "a check (tests, lint, build) already run on these exact files is answered from its stored result"
FAILS = re.compile(r"\b\d+ (?:failed|errors?)\b|\bFAILED\b|^FAIL\b|\bERROR:|Traceback \(most recent|error\[E|"
                   r"\berror TS\d|^E\s{3}|\bpanicked at\b|Found \d+ errors?|npm ERR!", re.M)
SAYS_PASS = re.compile(r"^OK\b|\b[1-9]\d* (?:tests? )?passed\b|\btest result: ok\b|^ok\s+\S|\bAll checks passed\b|\bno issues found\b|"
                       r"(?<![\d.,])0 (?:errors|faults|problems)\b|^\s*Finished `?\w+|\b(?:PASS|PASSED|VERIFY OK|GATE OK)\b", re.M)
NOT_RUN = re.compile(r"command not found|: not found$|is not recognized as|No module named|No such file or directory|"
                     r"can't open file|could not determine executable|Permission denied", re.M)
PASS_ZERO = re.compile(r"\bRan 0 tests\b|\bno tests ran\b|\bcollected 0 items\b", re.I)


def _rkey(top: str, core: str, tree: str) -> str:
    return common.digest(top, core, tree)


def _load(key: str) -> dict:
    return common.load(os.path.join("results", key + ".json"), {})


def lookup(cwd: str, core: str, tree: str = "") -> dict:
    """The stored result of check `core` on the tree as it is now ({} when none or flaky)."""
    top = common.root(cwd)
    tree = tree or common.tree_key(cwd)
    if not top or not tree:
        return {}
    r = _load(_rkey(top, core, tree))
    return {} if not r or r.get("flaky") else r


def verdict_of(text: str, failed: bool) -> str:
    if failed or FAILS.search(text):
        return "FAIL"
    if PASS_ZERO.search(text):
        return "EMPTY"  # a green run of nothing is not a pass (SLOPOG nullgreen)
    return "PASS"


def piped_verdict(text: str) -> str:
    """The verdict of a check whose exit code a pipe hid, "" when its output does not tell."""
    v = verdict_of(text, False)
    return "" if v == "PASS" and (NOT_RUN.search(text) or not SAYS_PASS.search(text)) else v


def store(cwd: str, core: str, tree: str, verdict: str, text: str, sid: str = "") -> dict:
    top = common.root(cwd)
    if not top or not tree or not core:
        return {}
    key = _rkey(top, core, tree)
    old = _load(key)
    row = {"core": core, "tree": tree, "root": top, "verdict": verdict, "tail": common.tail(text, 30, 3000),
           "t": time.time(), "sid": sid[:12]}
    if old and old.get("verdict") != verdict:
        row["flaky"] = True  # two verdicts on one tree: never answered from memory again
    common.save(os.path.join("results", key + ".json"), row)
    last = common.load(os.path.join("last", common.digest(top) + ".json"), {})
    last[core] = {k: row[k] for k in ("tree", "verdict", "t", "sid")} | {"line": common.error_line(text)}
    if len(last) > 40:
        for k in sorted(last, key=lambda k: last[k].get("t", 0))[:len(last) - 40]:
            last.pop(k, None)
    common.save(os.path.join("last", common.digest(top) + ".json"), last)
    return row


def last_lines(cwd: str) -> str:
    """One line per check run lately in this repo: its last verdict, when, and whether the files moved since."""
    top = common.root(cwd)
    if not top:
        return ""
    last = common.load(os.path.join("last", common.digest(top) + ".json"), {})
    if not last:
        return ""
    now_tree = common.tree_key(cwd)
    rows = sorted(last.items(), key=lambda kv: -kv[1].get("t", 0))[:6]
    out = []
    for core, r in rows:
        same = "same files as now" if r.get("tree") == now_tree else "files changed since"
        why = f": {r['line']}" if r.get("verdict") == "FAIL" and r.get("line") else ""
        out.append(f"  {r.get('verdict')} `{core}` at {time.strftime('%H:%M', time.localtime(r.get('t', 0)))}"
                   f" ({same}){why}")
    return "DECK last checks in this repo (by code, not by a handoff):\n" + "\n".join(out)


def pre_tool(ev):
    if ev.tool not in ("Bash", "PowerShell"):
        return None
    cmd = ev.cmd
    fresh = bool(common.FRESH.search(" " + cmd))
    core = common.check_core(common.FRESH.sub(" ", " " + cmd).strip() if fresh else cmd)
    if not core:
        return None
    wd = common.cwd_of(cmd, ev.cwd)
    tree = common.tree_key(wd)
    if not tree:
        return None
    pend = common.sess_load(ev.sid, NAME)
    pend[cmd[:500]] = {"core": core, "tree": tree, "wd": wd}
    common.sess_save(ev.sid, NAME, pend)
    if fresh:
        return None
    r = lookup(wd, core, tree)
    if not r:
        return None
    ago = int(time.time() - r.get("t", 0))
    when = f"{ago // 60} min ago" if ago >= 60 else f"{ago} s ago"
    return {"deny": (f"already decided: `{core}` ran {when} on exactly these files (tree {tree[:8]}) and gave "
                     f"{r['verdict']}. Its output's end:\n{r.get('tail', '')}\n"
                     "(Nothing changed since, so a re-run says the same. To run it anyway: DECK_FRESH=1 in front.)")}


def _after(ev, failed: bool):
    if ev.tool not in ("Bash", "PowerShell"):
        return None
    pend = common.sess_load(ev.sid, NAME)
    p = pend.pop(ev.cmd[:500], None)
    if not p:
        return None
    common.sess_save(ev.sid, NAME, pend)
    text = ev.text_out()
    hidden = not failed and "|" in common.strip_cd(ev.cmd)[1] and "pipefail" not in ev.cmd
    verdict = piped_verdict(text) if hidden else verdict_of(text, failed)
    if verdict:
        store(p["wd"], p["core"], p["tree"], verdict, text, ev.sid)
    return None


def post_tool(ev):
    return _after(ev, False)


def post_fail(ev):
    return _after(ev, True)


def session_start(ev):
    if ev.data.get("source") in ("clear", "compact"):
        common.sess_forget(ev.sid)
    t = last_lines(ev.cwd)
    return {"context": t} if t else None


def compact(ev):
    t = last_lines(ev.cwd)
    return {"context": "Keep word for word:\n" + t} if t else None


def cli(args: list) -> int:
    cwd = args[0] if args else os.getcwd()
    print(last_lines(cwd) or "no checks remembered for this repo")
    d = os.path.dirname(path("results", "x"))
    try:
        n = len(os.listdir(d))
    except OSError:
        n = 0
    print(f"{n} results kept in {d}")
    return 0
