"""mirror.stop: a grafted agent may not say it is finished while the repo's checks fail.

    python .ghm/graft/mirror_stop.py <goose|codex|qwen>    the Stop hook: the event on stdin
    python mirror_stop.py --selftest

mirror.graft stands before each tool; nothing stood at the end of the turn, so goose, Codex and Qwen could report
"done" over a red test. This runs every line of config/checks.txt (gate.base's own list and runner) and answers
{"decision": "block", "reason": ...} while one fails. A line taken out of the list but still in HEAD's copy is run too.
A tree that passed is not run again. One session is sent back LIMIT times for the same state of the tree, then let
go with a note on stderr. It says nothing when the repo has no checks or anything here breaks.
GHM_STOP_SECONDS (540) bounds the whole list: give the host's hook a longer timeout, or it lets the turn end unchecked.
"""

from __future__ import annotations

import importlib.util
import json
import os
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
AGENTS = ("goose", "codex", "qwen")
LIMIT = 3
STATE = "ghm-stop.json"


def gate(top: Path):
    """gate.base's module, beside this file once grafted, pointed at the repo `top`."""
    path = HERE / "check_gate.py"
    if not path.is_file():
        home = next(p for p in HERE.parents if p.name == "loadout")
        path = home / "checks/gate/gate.base/check_gate.py"
    spec = importlib.util.spec_from_file_location("ghm_check_gate", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.ROOT = top
    return module


def reply(ev: dict) -> dict | None:
    start = Path(ev.get("cwd") or ev.get("working_dir") or os.getcwd()).resolve()
    top = next((p for p in (start, *start.parents) if (p / "config/checks.txt").is_file() or (p / ".git").exists()), None)
    if top is None:
        return None
    check = gate(top)
    committed = [s.strip() for s in check.git("show", "HEAD:config/checks.txt").splitlines()]
    listed = list(dict.fromkeys(check.commands() + [s for s in committed if s and not s.startswith("#")]))
    folder = check.git_folder()
    if not listed or folder is None:
        return None
    try:
        state = json.loads((folder / STATE).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        state = {}
    now, session = check.tree(), str(ev.get("session_id") or "?")
    if state.get("passed") == now:
        return None
    end = time.monotonic() + float(os.environ.get("GHM_STOP_SECONDS") or 540)
    failed = None
    for command in listed:
        check.CHECK_TIMEOUT = max(1, round(end - time.monotonic()))
        passed, tail = check.run(command)
        if not passed:
            failed = f"{command}\n{tail}"
            break
    if failed is None:
        (folder / STATE).write_text(json.dumps({"passed": now}), encoding="utf-8")
        return None
    tries = state.get("tries", {})
    sent = tries.get(session, [0, ""])
    count = sent[0] + 1 if sent[1] == now else 1             # work that changed since the last refusal starts again
    (folder / STATE).write_text(json.dumps({"tries": {**tries, session: [count, now]}}), encoding="utf-8")
    if count > LIMIT:
        print(f"ghm stop: still failing after {LIMIT} refusals, letting the turn end NOT PASSED: {failed}", file=sys.stderr)
        return None
    return {"decision": "block", "reason": f"Not finished: a check this repo requires fails ({count} of {LIMIT}). Fix the "
                                           f"work, not the check.\n{failed}"}


def selftest() -> int:
    import subprocess
    import tempfile
    bad = []
    with tempfile.TemporaryDirectory() as t:
        repo = Path(t)
        (repo / "config").mkdir()
        (repo / "check.py").write_text("import sys\nsys.exit(0 if open('work.txt').read().strip() == 'done' else 'work is not done')\n", encoding="utf-8")
        (repo / "config/checks.txt").write_text(f'"{sys.executable}" -B check.py\n', encoding="utf-8")
        (repo / "work.txt").write_text("todo\n", encoding="utf-8")
        for args in (["init", "-q"], ["add", "."], ["-c", "user.name=t", "-c", "user.email=t@example.test", "commit", "-qm", "base"]):
            subprocess.run(["git", "-c", "core.hooksPath=/dev/null", "-c", "core.autocrlf=false", "-c", "core.safecrlf=false",
                            "-c", "commit.gpgsign=false", *args], cwd=t, check=True, capture_output=True)

        def say(session="s", **more) -> dict | None:
            event = json.dumps({"event": "Stop", "session_id": session, "working_dir": t, **more})
            done = subprocess.run([sys.executable, "-B", __file__, "goose"], input=event, capture_output=True, text=True, encoding="utf-8")
            return json.loads(done.stdout) if done.stdout.strip() else None

        first = say()
        bad += ["a failing check did not send goose back"] * (not first or first.get("decision") != "block" or "work is not done" not in first["reason"])
        (repo / "config/checks.txt").write_text("# nothing\n", encoding="utf-8")
        bad += ["an emptied list let the turn end"] * (not say("other"))
        bad += ["the limit did not hold"] * ([bool(say("l")) for _ in range(LIMIT + 1)] != [True] * LIMIT + [False])
        (repo / "work.txt").write_text("done\n", encoding="utf-8")
        bad += ["a passing tree was held"] * bool(say())
        saved = next(repo.glob(".git/ghm-stop.json")).read_text(encoding="utf-8")
        bad += ["the pass was not remembered"] * ("passed" not in saved)
    with tempfile.TemporaryDirectory() as t:
        bad += ["a folder with no checks got an answer"] * (reply({"working_dir": t}) is not None)
    done = subprocess.run([sys.executable, "-B", __file__, "goose"], input="not json [", capture_output=True, text=True, cwd=str(HERE.anchor))
    bad += ["a broken event crashed or spoke"] * (done.returncode != 0 or bool(done.stdout.strip()))
    print("\n".join(bad) or "mirror.stop OK")
    return 1 if bad else 0


def main(argv: list) -> int:
    if argv == ["--selftest"]:
        return selftest()
    if len(argv) != 1 or argv[0] not in AGENTS:
        print(__doc__)
        return 2
    try:
        ev = json.loads(sys.stdin.buffer.read().decode("utf-8", "replace") or "{}")
        said = reply(ev) if isinstance(ev, dict) else None
    except Exception as error:
        print(f"ghm stop: {error}", file=sys.stderr)
        said = None
    if said:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        print(json.dumps(said))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
