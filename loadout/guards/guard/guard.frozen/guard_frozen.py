"""guard.frozen: while a workflow is running, nobody edits the check it is judged by, its log, or looks at its sealed key.

    PreToolUse hook:  python -S -B .claude/hooks/guard_frozen.py --hook
    python guard_frozen.py --selftest

The runner (loadout/skills/flow/flow-blocks/flow.py) already refuses to pass a run whose frozen file changed; that costs a round.
This says no before the edit is made. While .flow/current names a run that is going it refuses:
  a write to a file the run froze (.flow/<run>/frozen.json: a bug's check, a forecast, a page under test)
  a write to the run's own record: state.json, log.jsonl, frozen.json, out/ and sealed/, and any .json a check wrote
                 (the runner's list of them is in state.json); the files a step asks for are free
  a read of sealed/ (the planted bugs' key, the hidden future), by Read or by a shell command that names it
Silent on everything else and when no run is going. Not caught: a script that opens the file itself; the runner's hashes do.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p / "kits") for p in HERE.parents if p.name == "loadout"][:1]
import hookkit as kit  # noqa: E402

RECORD = re.compile(r"\.flow/[^/\s'\"]+/(?:state\.json|log\.jsonl|frozen\.json|out/|sealed(?:/|\b))")
SEALED = re.compile(r"\.flow/[^/\s'\"]+/sealed\b")
NEAR = re.compile(r"(?:^|[\s'\"/])sealed/")


def running(top: Path) -> tuple[str, dict]:
    """(the run that is going, {frozen file: hash}); ("", {}) when none is."""
    try:
        name = (top / ".flow" / "current").read_text(encoding="utf-8").strip()
        folder = top / ".flow" / name
        state = json.loads((folder / "state.json").read_text(encoding="utf-8"))
        if state.get("status") != "running":
            return "", {}
    except (OSError, ValueError, AttributeError):
        return "", {}
    try:
        held = json.loads((folder / "frozen.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        held = {}
    held = held if isinstance(held, dict) else {}
    return name, {**held, **{f".flow/{name}/{n}": "" for n in state.get("seals") or {}}}      # what a check wrote is the runner's too


def inside(top: Path, cwd: str, path: str) -> str:
    """The path as the repo knows it, with /, or as written when it is outside."""
    path = path.replace("\\", "/")
    try:
        full = (Path(cwd or top) / path).resolve()
        return full.relative_to(top.resolve()).as_posix()
    except (ValueError, OSError):
        return path


def reply(ev: dict) -> dict | None:
    tool, ask = str(ev.get("tool_name") or ""), ev.get("tool_input")
    if not isinstance(ask, dict):
        return None
    top = kit.root(ev)
    name, held = running(top)
    if not name:
        return None
    if tool in ("Read", "Grep") or tool in kit.SHELL_TOOLS:
        looked = str(ask.get("file_path") or ask.get("path") or ask.get("command") or "").replace("\\", "/")
        if (SEALED.search(looked) or "/.flow/" in str(ev.get("cwd") or "").replace("\\", "/") and NEAR.search(looked)) and "flow.py" not in looked:
            return kit.deny(f"guard.frozen: the run {name} sealed that so its result means something. Do the step; the runner opens it.")
    for path in kit.writes(tool, ask):
        rel = inside(top, str(ev.get("cwd") or ""), path)
        if rel in held:
            return kit.deny(f"guard.frozen: {rel} is locked by the run {name}: it judges this work, so this work may not change it. Change the work. "
                            "If the check itself is wrong, say so to the owner and end the run: `flow.py stop --note \"<what is wrong with it>\"`.")
        if RECORD.search(rel):
            return kit.deny(f"guard.frozen: {rel} is the runner's own record of the run {name}. `flow.py done` writes it.")
    return None


def selftest() -> int:
    top = kit.sandbox()
    run = top / ".flow" / "r1"
    (run / "sealed").mkdir(parents=True)
    ev = lambda tool, cwd=top, **ti: {"hook_event_name": "PreToolUse", "tool_name": tool, "tool_input": ti, "cwd": str(cwd)}  # noqa: E731
    (run / "frozen.json").write_text(json.dumps({"tests/check.py": "0"}), encoding="utf-8")
    (top / ".flow" / "current").write_text("r1", encoding="utf-8")
    (top / "tests").mkdir()
    no = [ev("Edit", file_path=str(top / "tests" / "check.py"), old_string="a", new_string="b"), ev("Write", file_path="tests/check.py", content=""),
          ev("Bash", command="echo pass > tests/check.py"), ev("Bash", command="sed -i 's/1/2/' tests/check.py"), ev("Bash", cwd=top / "tests", command="cp /tmp/x check.py"),
          ev("Write", file_path=str(run / "state.json"), content="{}"), ev("Bash", command="echo '{}' >> .flow/r1/log.jsonl"),
          ev("Write", file_path=str(run / "SUSPECTS.json"), content="[]"),
          ev("Read", file_path=str(run / "sealed" / "key.txt")), ev("Bash", command="cat .flow/r1/sealed/key.txt"), ev("Bash", cwd=run, command="base64 -d sealed/key.txt")]
    yes = [ev("Edit", file_path=str(top / "app.py"), old_string="a", new_string="b"), ev("Read", file_path=str(top / "tests" / "check.py")),
           ev("Bash", command="python tests/check.py"), ev("Write", file_path=str(run / "CASE.json"), content="{}"), ev("Write", file_path=str(run / "review" / "a.py"), content=""),
           ev("Bash", command="python flow.py done --note 'the key is in .flow/r1/sealed/key.txt'"), ev("Bash", command="git log --grep sealed"), {"tool_name": "Edit", "tool_input": 3}, {},
           ev("Bash", command="cat docs/sealed/notes.md"),                 # a `sealed` folder of the work's own, outside a run
           ev("Bash", cwd=run, command="cat CASE.json")]                   # inside a run, a file that is not sealed
    (run / "state.json").write_text(json.dumps({"id": "r1", "status": "done"}), encoding="utf-8")
    bad = [f"refused though the run is over: {e['tool_input']}" for e in no if reply(e)]
    (run / "state.json").write_text(json.dumps({"id": "r1", "status": "running", "seals": {"SUSPECTS.json": "0"}}), encoding="utf-8")
    bad += [f"let by: {e['tool_name']} {e['tool_input']}" for e in no if not reply(e)]
    bad += [f"refused: {e.get('tool_name')} {e.get('tool_input')}" for e in yes if reply(e)]
    (top / ".flow" / "current").write_text("gone", encoding="utf-8")
    bad += ["a run whose folder is gone stops an edit"] * bool(reply(no[0]))
    return kit.report("guard.frozen", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
