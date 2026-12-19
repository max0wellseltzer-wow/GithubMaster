"""Wake probe: proves in a given folder whether a Stop-hook timer (async + asyncRewake) wakes an idle session there,
or names the minute the timer's process was killed. Standard library only.

    python -B wake_probe.py install <folder> [--at 2m,20m,55m]   copy this file to <folder>/.claude/hooks/ and add
                                        one Stop hook group: a sync logger and one timer per --at (seconds with s,
                                        minutes with m). A second install replaces the first and clears its log.
    python -B wake_probe.py read <folder>      one verdict per timer: woke the session, fired without a wake,
                                        still running, or killed at minute N (its heartbeat stopped)
    python -B wake_probe.py remove <folder>    take the hook group out again (the log is kept)
    python -B wake_probe.py --selftest

Why: the idle timer of cache.handoff waits 50 minutes. It was seen to wake a session in a terminal and under
stream-json input (r17), never in the desktop app's Code tab, and a user report says the app kills a hidden
session's process tree after 15 minutes. One run of this probe there settles it: install, start a session in
that folder, send one short message, hide the tab, come back after an hour, run read.

What the hook side logs, in <folder>/.claude/wake-probe/log.jsonl: every Stop (session, stop_hook_active,
CLAUDE_CODE_ENTRYPOINT, transcript_path, the reply's first words), each timer armed, fired or stopped by a
signal, and a clock gap when two heartbeats lie more than a minute apart (the PC slept or the process was frozen).
Each timer writes a heartbeat every 10 seconds to beat-<label>.json, so a process killed without warning
(SIGKILL, taskkill /F) is seen by its last heartbeat. A timer arms once per install: the Stop of a woken turn
does not arm it again.
"""

from __future__ import annotations

import json
import os
import shutil
import signal
import subprocess
import sys
import tempfile
import time
from pathlib import Path

NAME = "wake_probe.py"
LOGS = Path(".claude") / "wake-probe"
PORTS = {"gives": ["log.lock"]}   # its own lock, taken and let go here (blocksGHM)
BEAT = 10                   # seconds between two heartbeats
GAP = 60                    # two looks further apart than this: the clock jumped (sleep or a frozen process)
DEFAULT = "2m,20m,55m"


def parse_at(text: str) -> list[tuple[str, int]]:
    """'2m,20s' -> [('2m', 120), ('20s', 20)]. A bare number is seconds."""
    out = []
    for part in (p.strip() for p in text.split(",") if p.strip()):
        unit = part[-1] if part[-1] in "sm" else "s"
        digits = part[:-1] if part[-1] in "sm" else part
        if not digits.isdigit():
            raise SystemExit(f"REFUSED: timer {part} is not seconds (20s) or minutes (2m).")
        number = int(digits)
        if number <= 0:
            raise SystemExit(f"REFUSED: timer {part} is not above zero.")
        out.append((f"{number}{unit}", number * (60 if unit == "m" else 1)))
    if not out:
        raise SystemExit("REFUSED: --at names no timer.")
    return out


def note(logs: Path, what: str, **fields) -> None:
    """One JSON line in the probe's log. The timers of one Stop start together and log at once; on Windows an append
    is a seek and then a write, so two at once can overwrite each other's row. A lock file (made with O_EXCL) puts
    them one after the other; a lock left by a killed process is waited out for 2 s and then removed."""
    logs.mkdir(parents=True, exist_ok=True)
    row = {"t": round(time.time(), 1), "at": time.strftime("%Y-%m-%d %H:%M:%S"), "what": what, **fields}
    lock, held = logs / "log.lock", None

    def take():
        try:
            return os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        except (FileExistsError, PermissionError):    # Windows says PermissionError while the lock is being deleted
            return None

    def drop():
        try:
            lock.unlink(missing_ok=True)
        except OSError:                                 # Windows: another process has it open; the row still goes in
            pass
    until = time.monotonic() + 2                        # a clock, not a count of sleeps: macOS oversleeps 10 ms
    while (held := take()) is None and time.monotonic() < until:
        time.sleep(0.01)
    if held is None:
        drop()                                          # stale (a write takes microseconds, not 2 s): removed, then taken
        held = take()
    try:
        with open(logs / "log.jsonl", "a", encoding="utf-8") as f:
            f.write(json.dumps(row) + "\n")
    finally:
        if held is not None:
            os.close(held)
            drop()


def logs_here() -> Path:
    """The log folder of the copy that runs as a hook: <folder>/.claude/hooks/wake_probe.py -> <folder>/.claude/wake-probe."""
    return Path(__file__).resolve().parent.parent / "wake-probe"


def log_stop(told: dict) -> int:
    """The sync Stop logger: one line per Stop. A Stop with stop_hook_active true after a timer fired is a wake."""
    note(logs_here(), "stop", session=str(told.get("session_id") or "")[:8], active=told.get("stop_hook_active"),
         entrypoint=os.environ.get("CLAUDE_CODE_ENTRYPOINT"), transcript=told.get("transcript_path"),
         reply=str(told.get("last_assistant_message") or "")[:60], pid=os.getpid())
    return 0


def run_timer(label: str, seconds: int, told: dict) -> int:
    """One async timer: armed once, a heartbeat every BEAT seconds, exit 2 when due so the session wakes."""
    logs = logs_here()
    logs.mkdir(parents=True, exist_ok=True)
    mark = logs / f"armed-{label}"
    if mark.exists():
        return 0
    mark.write_text(str(os.getpid()), encoding="utf-8")
    start = last = time.time()
    note(logs, "armed", label=label, due=seconds, pid=os.getpid(), parent=os.getppid(),
         session=str(told.get("session_id") or "")[:8])

    def stopped(number, _frame):
        note(logs, "signal", label=label, signal=signal.Signals(number).name, after=round(time.time() - start))
        sys.exit(1)
    for name in ("SIGTERM", "SIGHUP", "SIGINT", "SIGBREAK"):
        if hasattr(signal, name):
            try:
                signal.signal(getattr(signal, name), stopped)
            except (OSError, ValueError):
                pass
    beat = logs / f"beat-{label}.json"
    while True:
        now = time.time()
        if now - last > GAP:
            note(logs, "gap", label=label, seconds=round(now - last))
        last = now
        beat.write_text(json.dumps({"t": round(now, 1), "after": round(now - start)}), encoding="utf-8")
        if now - start >= seconds:
            break
        time.sleep(min(BEAT, max(0.2, seconds - (now - start))))
    note(logs, "fired", label=label, after=round(time.time() - start))
    sys.stderr.write(f"wake probe: the {label} timer fired. Reply with exactly WOKE-{label} and nothing else.")
    return 2


def install(folder: Path, at: str = DEFAULT) -> dict:
    """Copy this file into <folder>/.claude/hooks/ and add the probe's one Stop group; clears an older log."""
    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
    import settings_merge
    timers = parse_at(at)
    settings_merge.place(Path(__file__).resolve().parent, folder, NAME)
    settings_merge.unhook(folder, NAME)
    shutil.rmtree(Path(folder) / LOGS, ignore_errors=True)
    command = f'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/{NAME}"'
    hooks = [{"type": "command", "command": f"{command} stop"}]
    hooks += [{"type": "command", "command": f"{command} timer {label} {seconds}", "async": True,
               "asyncRewake": True, "timeout": seconds + 600} for label, seconds in timers]
    return settings_merge.merge(folder, {"Stop": [{"hooks": hooks}]})


def remove(folder: Path) -> int:
    """Take the probe's hook group out of <folder>/.claude/settings.json. Returns how many groups went."""
    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
    import settings_merge
    return settings_merge.unhook(folder, NAME)


def minute(seconds: float) -> str:
    return f"minute {seconds / 60:.1f}"


def verdicts(folder: Path, now: float | None = None) -> list[str]:
    """What happened to each timer, read from the log and the heartbeats."""
    logs = Path(folder) / LOGS
    now = time.time() if now is None else now
    rows = []
    if (logs / "log.jsonl").is_file():
        for line in (logs / "log.jsonl").read_text(encoding="utf-8", errors="replace").splitlines():
            try:
                rows.append(json.loads(line))
            except ValueError:
                pass
    stops = [r for r in rows if r["what"] == "stop"]
    if not rows:
        return [f"no log in {logs}: no session has ended a turn in this folder since the install"]
    out = []
    seen = sorted({(r.get("entrypoint") or "-", r.get("transcript") or "-") for r in stops if not r.get("active")})
    for entry, transcript in seen:
        out.append(f"session seen: entrypoint {entry}, transcript {transcript}")
    for r in rows:
        if r["what"] == "gap":
            out.append(f"timer {r['label']}: clock gap of {r['seconds']} s before {r['at']} (sleep or a frozen process)")
    for armed in sorted((r for r in rows if r["what"] == "armed"), key=lambda r: r["due"]):
        label, due = armed["label"], armed["due"]
        fired = next((r for r in rows if r["what"] == "fired" and r["label"] == label), None)
        killed = next((r for r in rows if r["what"] == "signal" and r["label"] == label), None)
        if fired:
            # The turn that answered this timer's own text; else the first woken turn after it that answered no
            # other timer's text (a timer whose wake was dropped must not claim a later timer's turn).
            after = [s for s in stops if s["t"] >= fired["t"] and s.get("active")]
            mine = f"WOKE-{label}"
            woke = next((s for s in after if mine in str(s.get("reply"))), None) or next(
                (s for s in after if "WOKE-" not in str(s.get("reply"))), None)
            if woke:
                out.append(f"timer {label}: WOKE the session. Fired at {minute(fired['t'] - armed['t'])} ({fired['at']}); "
                           f"the woken turn ended {round(woke['t'] - fired['t'])} s later"
                           + (f", reply {woke['reply']!r}" if woke.get("reply") else ""))
            else:
                out.append(f"timer {label}: FIRED at {minute(fired['t'] - armed['t'])} ({fired['at']}) but no woken turn "
                           "has ended since: the session did not wake, or it is still answering")
            continue
        if killed:
            out.append(f"timer {label}: KILLED by {killed['signal']} at {minute(killed['after'])} ({killed['at']}); "
                       f"it was due at {minute(due)}")
            continue
        beat = logs / f"beat-{label}.json"
        last = json.loads(beat.read_text(encoding="utf-8")) if beat.is_file() else {"t": armed["t"], "after": 0}
        if now - last["t"] > 3 * BEAT + 5:
            out.append(f"timer {label}: KILLED at {minute(last['after'])}: its last heartbeat was "
                       f"{time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(last['t']))}, {round(now - last['t'])} s ago; "
                       f"it was due at {minute(due)}")
        else:
            out.append(f"timer {label}: RUNNING, at {minute(last['after'])} of {minute(due)}")
    if not any(r["what"] == "armed" for r in rows):
        out.append("no timer armed: the Stop hook ran but no timer started (check the hook group in settings.json)")
    return out


def hook(argv: list[str]) -> int:
    """Hook side: `stop` or `timer <label> <seconds>`, the event's JSON on stdin."""
    try:
        told = json.loads(sys.stdin.read() or "{}")
    except ValueError:
        told = {}
    told = told if isinstance(told, dict) else {}      # `[]` or `null` on stdin: an empty event, not a crash
    if argv[0] == "stop":
        return log_stop(told)
    return run_timer(argv[1], int(argv[2]), told)


def selftest() -> int:
    bad = []
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp) / "ws"
        (folder / ".claude").mkdir(parents=True)
        (folder / ".claude" / "settings.json").write_text(json.dumps(
            {"hooks": {"Stop": [{"hooks": [{"type": "command", "command": "python -B other.py", "timeout": 1800}]}]}}))
        install(folder, "1s,30s")
        install(folder, "1s,30s")
        groups = json.loads((folder / ".claude/settings.json").read_text())["hooks"]["Stop"]
        mine = [g for g in groups if NAME in json.dumps(g)]
        bad += ["install doubled or lost a group"] * (len(groups) != 2 or len(mine) != 1)
        timers = [h for h in mine[0]["hooks"] if h.get("asyncRewake")] if mine else []
        bad += ["timers not async+asyncRewake with their own time limit"] * (
            [h.get("async") for h in timers] != [True, True] or [h.get("timeout") for h in timers] != [601, 630])
        copy = folder / ".claude" / "hooks" / NAME
        env = {k: v for k, v in os.environ.items() if k != "CLAUDE_PROJECT_DIR"}
        env["CLAUDE_CODE_ENTRYPOINT"] = "selftest"

        def run(*args):
            return subprocess.Popen([sys.executable, "-S", "-B", str(copy), *args], stdin=subprocess.PIPE,
                                    stderr=subprocess.PIPE, text=True, env=env)
        run("stop").communicate('{"session_id": "abcdef1234", "stop_hook_active": false, "transcript_path": "/x/t.jsonl"}')
        fast, slow = run("timer", "1s", "1"), run("timer", "30s", "30")
        slow.stdin.write("{}")
        slow.stdin.close()
        _, err = fast.communicate("{}")
        bad += ["a due timer did not exit 2 with the wake text"] * (fast.returncode != 2 or "WOKE-1s" not in err)
        again = run("timer", "1s", "1")
        again.communicate("{}")
        bad += ["an armed timer armed twice"] * (again.returncode != 0)
        run("stop").communicate('{"session_id": "abcdef1234", "stop_hook_active": true, "last_assistant_message": "WOKE-1s"}')
        for _ in range(300):                              # 30 s: a loaded Windows runner starts Python slowly
            if (folder / LOGS / "beat-30s.json").is_file():
                break
            time.sleep(0.1)
        said = verdicts(folder)
        bad += [f"no wake verdict: {said}"] * (not any(s.startswith("timer 1s: WOKE") and "WOKE-1s" in s for s in said))
        bad += [f"a live timer not running: {said}"] * (not any(s.startswith("timer 30s: RUNNING") for s in said))
        bad += [f"entrypoint not logged: {said}"] * (not any("entrypoint selftest" in s for s in said))
        slow.kill()                                       # SIGKILL: no word from the process, the heartbeat tells
        slow.wait()
        said = verdicts(folder, now=time.time() + 120)
        bad += [f"a killed timer not named: {said}"] * (not any(s.startswith("timer 30s: KILLED at minute 0.0") for s in said))
        bad += ["remove left the group"] * (remove(folder) != 1)
        left = json.loads((folder / ".claude/settings.json").read_text())["hooks"]["Stop"]
        bad += ["remove took another piece's hook"] * (len(left) != 1)
        bad += ["an empty folder did not say so"] * (not verdicts(Path(tmp) / "none")[0].startswith("no log"))
        dropped = Path(tmp) / "dropped"                   # 20m fired, its wake was lost; 55m woke later
        (dropped / LOGS).mkdir(parents=True)
        rows = [{"t": 0, "what": "armed", "label": "20m", "due": 1200}, {"t": 0, "what": "armed", "label": "55m", "due": 3300},
                {"t": 1200, "what": "fired", "label": "20m"}, {"t": 3300, "what": "fired", "label": "55m"},
                {"t": 3305, "what": "stop", "active": True, "reply": "WOKE-55m"}]
        (dropped / LOGS / "log.jsonl").write_text("".join(json.dumps({"at": "-", **r}) + "\n" for r in rows))
        said = verdicts(dropped, now=3400)
        bad += [f"a dropped wake claimed another timer's turn: {said}"] * (
            not any(s.startswith("timer 20m: FIRED") for s in said) or not any(s.startswith("timer 55m: WOKE") for s in said))
        crowd = Path(tmp) / "crowd"                       # 6 processes log 40 rows each at once: no row is lost
        code = (f"import sys; sys.path.insert(0, {str(Path(__file__).resolve().parent)!r}); import wake_probe as w; "
                f"from pathlib import Path; [w.note(Path({str(crowd)!r}), 'x', n=i) for i in range(40)]")
        for p in [subprocess.Popen([sys.executable, "-S", "-B", "-c", code]) for _ in range(6)]:
            p.wait()
        got = (crowd / "log.jsonl").read_text(encoding="utf-8").splitlines() if (crowd / "log.jsonl").is_file() else []
        bad += [f"rows logged at once were lost: {len(got)} of 240"] * (len(got) != 240 or not all(json.loads(g) for g in got))
        bad += ["the log lock was left behind"] * (crowd / "log.lock").exists()
        (crowd / "log.lock").write_text("")               # left by a killed process: waited out, not forever
        began = time.time()
        note(crowd, "after-stale")
        bad += ["a stale lock blocked the log"] * (time.time() - began > 5 or "after-stale" not in (crowd / "log.jsonl").read_text(encoding="utf-8"))
    try:
        parse_at("1h")
        bad.append("an hour unit was taken")
    except SystemExit as refused:
        bad += ["a bad --at was not refused in words"] * (not str(refused).startswith("REFUSED"))
    for line in bad:
        print("FAIL", line)
    print("wake_probe selftest:", "ok" if not bad else f"{len(bad)} failed")
    return 1 if bad else 0


def main(argv: list[str]) -> int:
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    if argv[0] == "--selftest":
        return selftest()
    if argv[0] in ("stop", "timer"):
        return hook(argv)
    if argv[0] == "install" and len(argv) >= 2:
        at = argv[argv.index("--at") + 1] if "--at" in argv else DEFAULT
        install(Path(argv[1]), at)
        print(f"wake probe installed in {argv[1]}: Stop timers {', '.join(l for l, _ in parse_at(at))}. "
              f"Start a session there, send one short message, leave it idle; then: {NAME} read {argv[1]}")
        return 0
    if argv[0] == "read" and len(argv) >= 2:
        print("\n".join(verdicts(Path(argv[1]))))
        return 0
    if argv[0] == "remove" and len(argv) >= 2:
        print(f"wake probe: {remove(Path(argv[1]))} hook group(s) removed from {argv[1]}")
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
