"""polltrap: a session polling a command by hand is told to wait in one call instead.

Removes the polling turns: `gh pr checks`, `git status`, `curl`, `ls`, `sleep 30 && gh run view` run again and again
by the model, each run a whole model turn that only learns "still the same". When one session runs the same
read-only command 3 times within setting window_s (600 s) and the first two gave the same output (digits and times
masked), the 3rd is refused and the model is given one command that waits for the change:

    deck lace polltrap wait --every 20 --timeout 900 -- CMD

Source: IBM System/360 channel I/O and interrupts: the CPU starts the channel and is told when the I/O ends, instead
of polling the device (https://en.wikipedia.org/wiki/Channel_I/O).

Checks (tests, lint, builds; common.check_core) are left to res_judicata. Escape: repeat the call (refused once per
command per session per window). Risk: a command whose output changes only in its numbers (a counter going 3 -> 4)
looks unchanged; the repeat still goes through.
"""
import os
import re
import shlex
import subprocess
import sys
import time

from . import common, path, setting

NAME = "polltrap"
ABOUT = "the same read-only command polled 3 times with the same output is refused; one waiting command is offered"
POLL = re.compile(
    r"^(?:gh\s+(?:pr|run|issue|release|workflow|repo|api|search)\b"
    r"|git\s+(?:status|log|show|diff|branch|ls-remote|rev-parse|describe|remote\s+-v)\b"
    r"|curl\b|wget\b|ls\b|cat\b|tail\b|head\b|wc\b|stat\b|du\b|df\b|ps\b|pgrep\b|test\b|\[\s|jq\b|grep\b|find\b"
    r"|docker\s+(?:ps|logs|inspect|images)\b|kubectl\s+(?:get|describe|logs)\b|systemctl\s+(?:status|is-active)\b"
    r"|nvidia-smi\b|free\b|uptime\b|deck\s+(?:status|board|ls|show|wait)\b)")
SLEEP = re.compile(r"^\s*sleep\s+[\d.]+[smh]?\s*(?:&&|;)\s*")
MASK = re.compile(r"\d+")


def poll_core(cmd: str) -> str:
    """The command, normalized, if it is a read-only poll; "" otherwise (not known to read, a check, no poll)."""
    if not cmd or common.check_core(cmd):
        return ""
    d, rest = common.strip_cd(cmd)
    rest = SLEEP.sub("", rest)
    if not POLL.match(rest.strip()) or common.reads(rest):
        return ""  # `gh workflow run`, a POST, a download to a file: not a poll, and never run again by Deck
    core = " ".join(rest.split())
    return f"cd {d} && {core}" if d else core


def mask(text: str) -> str:
    return common.digest(MASK.sub("#", " ".join(text.split())))


def _key(core: str, cwd: str) -> str:
    return common.digest(core, cwd)


def _prune(s: dict, now: float, window: float) -> None:
    for k in list(s):
        runs = [r for r in s[k].get("runs", []) if now - r[0] < window]
        if runs or now - s[k].get("told", 0) < window:
            s[k]["runs"] = runs
        else:
            s.pop(k)


def pre_tool(ev):
    if ev.tool != "Bash":
        return None
    core = poll_core(ev.cmd)
    if not core:
        return None
    window = float(setting(NAME, "window_s", 600))
    now = time.time()
    s = common.sess_load(ev.sid, NAME)
    row = s.get(_key(core, ev.cwd))
    if not row:
        return None
    runs = [r for r in row.get("runs", []) if now - r[0] < window]
    if len(runs) < 2 or runs[-1][1] != runs[-2][1]:
        return None
    if now - row.get("told", 0) < window:
        return None  # refused once in this window: this repeat is on purpose
    row["told"] = now
    _prune(s, now, window)
    s[_key(core, ev.cwd)] = row
    common.sess_save(ev.sid, NAME, s)
    mins = max(1, round((now - runs[-2][0]) / 60))
    return {"deny": f"polling: same output 2\u00d7 in {mins} min. Instead run: deck lace polltrap wait --every 20 "
                    f"--timeout 900 -- {shlex.quote(core)} (one call; returns when the output changes; "
                    "to run it once more anyway, repeat the call)"}


def _after(ev):
    if ev.tool != "Bash":
        return None
    core = poll_core(ev.cmd)
    if not core:
        return None
    window = float(setting(NAME, "window_s", 600))
    now = time.time()
    s = common.sess_load(ev.sid, NAME)
    _prune(s, now, window)
    k = _key(core, ev.cwd)
    row = s.setdefault(k, {"cmd": core[:300], "runs": []})
    row["runs"] = (row.get("runs", []) + [[round(now, 2), mask(ev.text_out())]])[-6:]
    common.sess_save(ev.sid, NAME, s)
    return None


def post_tool(ev):
    return _after(ev)


def post_fail(ev):
    return _after(ev)


# ---- cli ----

def _run(cmd: str, timeout: float) -> str:
    try:
        p = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=max(5.0, timeout),
                           encoding="utf-8", errors="replace")
        return (p.stdout or "") + (p.stderr or "")
    except subprocess.TimeoutExpired:
        return "(timed out)"
    except OSError as e:
        return f"(could not run: {e})"


def wait(cmd: str, every: float = 20, timeout: float = 900, cap: float = 120, out=None) -> int:
    """Run CMD every `every` seconds (backing off up to `cap`) until its masked output differs from the first run.
    0 on change (prints the new output), 3 on timeout (prints the last output)."""
    out = out or sys.stdout
    start = time.time()
    first = _run(cmd, min(120, timeout))
    base, last, gap = mask(first), first, max(0.05, every)
    while True:
        left = timeout - (time.time() - start)
        if left <= 0:
            out.write(f"no change in {int(time.time() - start)} s. Last output:\n{common.tail(last, 40, 4000)}\n")
            return 3
        time.sleep(min(gap, left))
        last = _run(cmd, min(120, max(1.0, timeout - (time.time() - start))))
        if mask(last) != base:
            out.write(f"changed after {int(time.time() - start)} s:\n{common.tail(last, 40, 4000)}\n")
            return 0
        gap = min(cap, gap * 1.5)


def _flag(args: list, name: str, default: float) -> float:
    if name in args:
        i = args.index(name)
        try:
            return float(args[i + 1])
        except (IndexError, ValueError):
            return default
    return default


def join(argv: list, nt: bool | None = None) -> str:
    """argv as one line for shell=True: cmd.exe on Windows takes double quotes and ignores single ones."""
    if os.name == "nt" if nt is None else nt:
        return subprocess.list2cmdline(argv)
    return " ".join(shlex.quote(a) for a in argv)  # winlint: ok (the POSIX branch)


def cli(args: list) -> int:
    if args and args[0] == "wait":
        if "--" not in args or args.index("--") == len(args) - 1:
            print("usage: deck lace polltrap wait [--every S] [--timeout S] -- CMD")
            return 2
        i = args.index("--")
        rest = args[i + 1:]
        cmd = rest[0] if len(rest) == 1 else join(rest)
        return wait(cmd, _flag(args[:i], "--every", 20), _flag(args[:i], "--timeout", 900))
    if args and args[0] not in ("list",):
        print("usage: deck lace polltrap [list] | wait [--every S] [--timeout S] -- CMD")
        return 2
    d = os.path.dirname(path("sess", "x"))
    window = float(setting(NAME, "window_s", 600))
    now, rows = time.time(), []
    try:
        names = [n for n in os.listdir(d) if n.endswith(f".{NAME}.json")]
    except OSError:
        names = []
    for n in names:
        sid = n[:-len(f".{NAME}.json")]
        for r in common.sess_load(sid, NAME).values():
            runs = [x for x in r.get("runs", []) if now - x[0] < window]
            if runs:
                rows.append((runs[-1][0], sid[:12], len(runs), bool(now - r.get("told", 0) < window), r.get("cmd", "")))
    if not rows:
        print(f"no polling seen in the last {int(window)} s")
        return 0
    print(f"commands run lately (window {int(window)} s), newest first:")
    for t, sid, n, told, cmd in sorted(rows, reverse=True)[:20]:
        print(f"  {time.strftime('%H:%M:%S', time.localtime(t))} {sid} {n}x{' refused' if told else ''}  {cmd[:100]}")
    return 0
