"""gate.still: the gate (gate.base's check_gate.py), except it does not send a session back for the same failure twice.

    Stop hook     python -S -B .claude/hooks/still_gate.py   (in place of check_gate.py's Stop hook; install.py swaps them)
                  GithubMaster runs it in place: loadout/checks/gate/gate.still/still_gate.py (Max, 2026-12-04)
    --selftest

Everything is check_gate's (the list, LIMIT, the notice to the owner, the worktree rule, --run and --list), but one
thing: before a send-back it takes a fingerprint of the failure (the command and its output) and of the work (git
status and the diff). If the session was sent back last time with the same fingerprint, nothing it did since changed
the failure or the files, so sending it back again only buys another turn of the same answer: the response stops
there and the owner is shown the failure (check_gate's own `continue: false`, said plainly).
Why (ticket 22 wave 9, gatefire, haiku 3 v 3): a selftest broken by a change that was not the session's, which needs
the owner's decision. The model said so each time; the gate sent it back 16 times a run (8 a message, its LIMIT), for
$0.0134 against $0.0037 with no gate. A failure the session is fixing changes the diff, so it is sent back as before.
Measured (ticket 22 wave 9, 3 v 3): gatefire -57%, send-backs 48 -> 6; gateown unchanged (the gate never fired).
GithubMaster's own gate since 2026-12-04 (Max: "yes replace"); ship-guarded installs it after gate.base. (The wiring was on a branch that never
landed; this port of 2026-12-13 had only the piece, so both ran check_gate again until 2026-12-24.)
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import os
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
STATE = "gate-still.json"
VARIES = re.compile(r"(?:/tmp|/private/var|/var/folders|[A-Z]:\\\S*\\Temp)[/\\]\S*|\btmp\w{8}\b|\b0x[0-9a-f]+\b|\b[0-9a-f]{7,}\b|\d+(?:[.,:]\d+)*", re.I)


def gate():
    """check_gate as a module: beside this file (an install), else GithubMaster's own copy."""
    top = Path(os.environ.get("CLAUDE_PROJECT_DIR") or HERE.parents[1])
    for path in (HERE / "check_gate.py", top / "loadout/checks/gate/gate.base/check_gate.py",
                 HERE.parent / "gate.base" / "check_gate.py"):
        if path.is_file():
            spec = importlib.util.spec_from_file_location("check_gate", path)
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            return mod
    raise SystemExit(0)         # no gate here: nothing to check


def fingerprint(g, command: str, tail: str) -> str:
    """The failure, the last commit, and the bytes of every changed or new file (git's diff leaves out new files). Numbers,
    hex and temp paths in the output are left out (VARIES): every real test runner prints a time that differs."""
    h = hashlib.sha256("\0".join((command, VARIES.sub("#", tail), g.git("rev-parse", "HEAD"))).encode("utf-8", "replace"))
    for line in sorted(g.git("status", "--porcelain", "-uall").splitlines()):
        h.update(line.encode("utf-8", "replace"))
        path = g.ROOT / line[3:].split(" -> ")[-1].strip('"')
        try:
            h.update(path.read_bytes() if path.is_file() else b"")
        except OSError:
            pass
    return h.hexdigest()[:16]


def same_as_last(g, event: dict, mark: str) -> bool:
    """True when this turn was sent back last time for exactly this. Keeps the newest mark per session."""
    folder, session = g.git_folder(), str(event.get("session_id") or "?")
    path = folder / STATE if folder else None
    try:
        last = json.loads(path.read_text(encoding="utf-8")).get(session) if path and path.is_file() else None
    except (OSError, ValueError):
        last = None
    try:
        if path:
            path.write_text(json.dumps({session: mark}), encoding="utf-8")
    except OSError:
        pass
    return bool(event.get("stop_hook_active")) and last == mark


def install_into(g) -> None:
    """Wrap check_gate.run so the first failing command's fingerprint is checked before check_gate sends back."""
    base_run, base_sent_back = g.run, g.sent_back
    seen = {}

    def run_marked(command: str):
        ok, tail = base_run(command)
        if not ok and "mark" not in seen:
            seen["mark"], seen["command"], seen["tail"] = fingerprint(g, command, tail), command, tail
        return ok, tail

    def sent_back_unless_same(event: dict) -> int:
        if same_as_last(g, event, seen.get("mark", "")):
            print(json.dumps({"continue": False, "stopReason":
                  f"GATE STILL: `{seen['command']}` fails exactly as it did when the session was last sent back, and "
                  f"no file changed since. Sending it back again would repeat the same answer, so {g.OWNER} decides. "
                  f"This work is not finished.\n{seen['tail']}"}))
            raise SystemExit(0)
        return base_sent_back(event)

    g.run, g.sent_back = run_marked, sent_back_unless_same


def main() -> int:
    g = gate()
    if "--list" in sys.argv or "--run" in sys.argv:
        return g.main()
    install_into(g)
    return g.main()


def selftest() -> int:
    import subprocess
    import tempfile
    bad = []
    with tempfile.TemporaryDirectory() as t:
        repo = Path(t)
        run = lambda *a: subprocess.run(a, cwd=repo, capture_output=True, text=True)  # noqa: E731
        run("git", "init", "-q")
        (repo / "config").mkdir()
        (repo / "config/checks.txt").write_text("python -c \"import sys; sys.exit(open('x').read().strip() != 'ok')\"\n")
        (repo / "x").write_text("bad\n")
        hooks = repo / ".claude/hooks"
        hooks.mkdir(parents=True)
        (hooks / "check_gate.py").write_bytes((HERE.parent / "gate.base/check_gate.py").read_bytes())
        (hooks / "still_gate.py").write_bytes(Path(__file__).read_bytes())
        env = {k: v for k, v in os.environ.items() if k != "CLAUDE_PROJECT_DIR"}

        def stop(active: bool):
            ev = json.dumps({"session_id": "s", "stop_hook_active": active, "cwd": str(repo)})
            return subprocess.run([sys.executable, "-S", "-B", str(hooks / "still_gate.py")], input=ev, cwd=repo,
                                  capture_output=True, text=True, env=env)
        one = stop(False)
        bad += ["a first failure was not sent back"] * (one.returncode != 2 or "CHECK FAILED" not in one.stderr)
        two = stop(True)
        bad += ["the same failure with nothing changed was sent back again"] * (two.returncode != 0 or
                                                                                 "GATE STILL" not in two.stdout)
        (repo / "x").write_text("still bad\n")
        three = stop(True)
        bad += ["a failure after a change was not sent back"] * (three.returncode != 2)
        # 2026-12-24: "Ran 11 tests in 0.017s" differs each time, so a real test runner was sent back 5 times, not once
        (repo / "config/checks.txt").write_text(
            "python -c \"import sys, time, tempfile; print('Ran 3 tests in', time.time(), tempfile.mkdtemp(), hex(id(sys))); sys.exit(1)\"\n")
        first, again = stop(True), stop(True)
        bad += ["a failure that prints another time was sent back twice"] * (first.returncode != 2 or "GATE STILL" not in again.stdout)
        (repo / "config/checks.txt").write_text("python -c \"import sys; sys.exit(open('x').read().strip() != 'ok')\"\n")
        (repo / "x").write_text("ok\n")
        four = stop(True)
        bad += ["a passing list was stopped"] * (four.returncode != 0 or bool(four.stdout.strip()))
    for b in bad:
        print("  " + b)
    print("GATE STILL FAILED" if bad else "GATE STILL OK")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(selftest() if sys.argv[1:2] == ["--selftest"] else main())
