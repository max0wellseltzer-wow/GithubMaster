"""certs: a claim in the final message that carries a command is checked by running the command, not by trust.

What it removes: Max (or the next session) re-running "tests pass" to see if it is true, and the turns lost when a
false "done" is believed. The model may end a claim with a certificate line:
    CLAIM all tests pass :: python3 -m unittest discover -s tests -q
    ✓ lint is clean :: ruff check deck
At stop (not when the stop hook is already active) each certificate is checked by a small checker: the stored
result from res_judicata when the same check ran on these exact files, else the command itself, run with a hard
timeout (config lace_certs.timeout_s, default 4 s) and only when it is read-only. A certificate holds when it
exits 0 (and, for a check command, its output reads PASS). Source: proof-carrying code (G. Necula, POPL 1997,
https://doi.org/10.1145/263699.263712): the producer ships the proof, the consumer only checks it; and the
de Bruijn criterion: trust a checker small enough to read.

A failing certificate sends the session back once with the command's tail; all holding gives Max one line.
A certificate that cannot fail (`true`, `:`, `exit 0`, `echo ...`) is called out as proving nothing.
Every checked claim goes to DECK_HOME/lace/certs.jsonl.

Escape: fix the claim or the work, or drop the CLAIM line; a block happens once per claim, command and tree.
Risk: the command runs in the session's folder. Only a check or a command that common.reads knows to read is run
(pipes into readers are fine), and none that asks an address of the session's choice (curl). A slow command is
not waited for: it is marked "unchecked (slow)".
"""
import json
import os
import re
import signal
import subprocess
import time

from . import common, path, setting

NAME = "certs"
ABOUT = "CLAIM text :: command lines in the final message are run (read-only, short timeout); a false one is sent back"
LINE = re.compile(r"^\s*(?:[-*]\s+)?(?:\*\*)?(?:CLAIM|✓|✔)(?:\*\*)?:?\s+(.+?)\s+::\s+(.+?)\s*$", re.M)
VACUOUS = re.compile(r"^\s*(?:true|:|exit\s+0|echo(?:\s.*)?|printf(?:\s.*)?|/bin/true|test\s+1|\[\s+1\s+\])\s*$")
ASKS_OUT = re.compile(r"\b(?:curl|wget|deck\s+run)\b", re.I)
MAX_CERTS = 8


def parse(text: str) -> list:
    """[(claim, cmd)] from a message; backticks round the command are dropped."""
    out = []
    fence = False
    for line in text.splitlines():
        if line.lstrip().startswith("```"):
            fence = not fence
            continue
        m = LINE.match(line)
        if m:
            claim, cmd = m.group(1).strip(), m.group(2).strip()
            if len(cmd) > 1 and cmd[0] == cmd[-1] == "`":
                cmd = cmd.strip("`").strip()
            if cmd and (claim, cmd) not in out:
                out.append((claim, cmd))
    return out[:MAX_CERTS]


def read_only(cmd: str) -> str:
    """"" when the command may run in a hook; else why not."""
    if ASKS_OUT.search(cmd):
        return "goes to an address, or runs a string"
    return "" if common.check_core(cmd) else common.reads(cmd)


def _run(cmd: str, wd: str, timeout: float):
    """(exit code or None on timeout, output)."""
    try:
        p = subprocess.Popen(cmd, shell=True, cwd=wd or None, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                             stderr=subprocess.STDOUT, start_new_session=True)
    except OSError as e:
        return 127, str(e)
    try:
        out, _ = p.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        try:
            os.killpg(p.pid, signal.SIGKILL)
        except (OSError, AttributeError):
            p.kill()
        p.communicate()
        return None, ""
    return p.returncode, out.decode("utf-8", "replace")


def check(claim: str, cmd: str, cwd: str, timeout: float, sid: str = "") -> dict:
    """One certificate checked: {"status": hold|fail|slow|vacuous|refused, "code", "tail", "from"}."""
    if VACUOUS.match(common.strip_cd(cmd)[1]):
        return {"status": "vacuous", "code": 0, "tail": "", "from": "lint"}
    why = read_only(cmd)
    if why:
        return {"status": "refused", "code": None, "tail": why, "from": "lint"}
    from . import res_judicata
    wd = common.cwd_of(cmd, cwd)
    core = common.check_core(cmd)
    tree = common.tree_key(wd) if core else ""
    if core and tree:
        r = res_judicata.lookup(wd, core, tree)
        if r:
            ok = r.get("verdict") == "PASS"
            return {"status": "hold" if ok else "fail", "code": "0" if ok else f"(stored {r.get('verdict')})",
                    "tail": common.tail(r.get("tail", ""), 8, 1200),
                    "from": "res_judicata"}
    _, rest = common.strip_cd(cmd)
    code, out = _run(rest, wd, timeout)
    if code is None:
        return {"status": "slow", "code": None, "tail": "", "from": "run"}
    ok, shown = code == 0, str(code)
    if core:
        v = res_judicata.verdict_of(out, code != 0)
        if ok and v != "PASS":
            ok, shown = False, f"0 but the output reads {v}"
        if tree:
            res_judicata.store(wd, core, tree, v, out, sid)
    return {"status": "hold" if ok else "fail", "code": shown, "tail": common.tail(out, 8, 1200), "from": "run"}


def _log(sid: str, claim: str, cmd: str, r: dict) -> None:
    try:
        with open(path("certs.jsonl"), "a", encoding="utf-8") as f:
            f.write(json.dumps({"sid": sid[:12], "claim": claim[:300], "cmd": cmd[:500], "ok": r["status"] == "hold",
                                "status": r["status"], "code": r.get("code"), "from": r.get("from"),
                                "t": round(time.time(), 2)}) + "\n")
    except OSError:
        pass


def stop(ev):
    if ev.again:
        return None
    from . import speechact
    text = speechact.last_text(ev)
    certs = parse(text)
    if not certs:
        return None
    try:
        timeout = float(setting(NAME, "timeout_s", 4) or 4)
    except (TypeError, ValueError):
        timeout = 4.0
    budget = time.monotonic() + max(timeout * 3, timeout + 1)
    results = []
    for claim, cmd in certs:
        if time.monotonic() > budget:
            r = {"status": "slow", "code": None, "tail": "", "from": "budget"}
        else:
            r = check(claim, cmd, ev.cwd or os.getcwd(), timeout, ev.sid)
        _log(ev.sid, claim, cmd, r)
        results.append((claim, cmd, r))
    fails = [x for x in results if x[2]["status"] == "fail"]
    if fails:
        seen = common.sess_load(ev.sid, NAME)
        blocked = set(seen.get("blocked") or [])
        tree = common.tree_key(ev.cwd) if ev.cwd else ""
        new = [x for x in fails if common.digest(x[0], x[1], tree) not in blocked]
        if new:
            blocked.update(common.digest(x[0], x[1], tree) for x in new)
            seen["blocked"] = sorted(blocked)[-200:]
            common.sess_save(ev.sid, NAME, seen)
            lines = [f"certificate failed: CLAIM {c} :: {m} -> exit {r['code']}:\n{r['tail']}" for c, m, r in new]
            return {"block": "\n".join(lines) + "\nFix the claim or the work (or drop the CLAIM line)."}
    n = len(results)
    count = {}
    for _, _, r in results:
        count[r["status"]] = count.get(r["status"], 0) + 1
    if count.get("hold") == n:
        return {"message": f"Deck checked {n} claim{'s' * (n != 1)}: all hold"}
    words = {"hold": "hold", "fail": "FAIL", "slow": "unchecked (slow)", "vacuous": "cannot fail (proves nothing)",
             "refused": "not run (not read-only)"}
    parts = [f"{count[k]} {words[k]}" for k in words if count.get(k)]
    odd = [f"`{m}`" for _, m, r in results if r["status"] in ("vacuous", "refused")][:3]
    return {"message": f"Deck checked {n} claim{'s' * (n != 1)}: " + ", ".join(parts)
            + (f" ({', '.join(odd)})" if odd else "") + ". Details: deck lace certs."}


def cli(args: list) -> int:
    n = int(args[0]) if args and args[0].isdigit() else 10
    try:
        with open(path("certs.jsonl"), encoding="utf-8") as f:
            rows = [json.loads(x) for x in f.read().splitlines()[-n:] if x.strip()]
    except (OSError, ValueError):
        rows = []
    if not rows:
        print("no certificates checked yet (end a claim with: CLAIM text :: command)")
        return 0
    for r in rows:
        when = time.strftime("%m-%d %H:%M", time.localtime(r.get("t", 0)))
        print(f"{when} {r.get('sid', '')[:8]} {r.get('status', '?'):8} {r.get('claim', '')[:50]} :: {r.get('cmd', '')[:60]}")
    return 0
