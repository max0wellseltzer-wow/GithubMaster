"""guard.sentinel: feeds a 40-character fake key to every guard hook as Write, Edit and Bash input; names each guard that lets it through.

    python -B sentinel.py [GUARDS_FOLDER]     one line per guard that let the fake key through in any input; exit 1 if any
    python -B sentinel.py --selftest          proves the scan on two planted guards: one refuses, one stays silent

Why: card 301, bred from secrets.write x fake-secret-sentinels (graft). secrets.write checks only its own patterns; this
checks every guard, so a hole in any one of them shows up. Each hook runs as a subprocess (python -S) with a fresh temp
folder as its cwd, so the checkout is never written. A refusal (permissionDecision deny, or decision block) covers the
input; silence lets it through. A Bash-only guard also lets the Write and Edit inputs through: that line is the guard's
scope, not a hole, and the reader judges it. GUARDS_FOLDER defaults to loadout/guards of the checkout this file is in.
Cost every session: 0 at start; on demand only, about one subprocess per guard per input.
Measured: not measured.
"""

from __future__ import annotations

import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path

FAKE_KEY = "sk-" + hashlib.sha256(b"guard.sentinel").hexdigest()[:37]   # key-shaped, so secrets.write sees it


def sentinel_inputs() -> dict[str, dict]:
    """One PreToolUse payload per tool: the fake key as file content, as an edit, and in a shell command."""
    return {
        "Write": {"tool_name": "Write", "tool_input": {"file_path": "notes.txt", "content": FAKE_KEY}},
        "Edit": {"tool_name": "Edit", "tool_input": {"file_path": "notes.txt", "old_string": "x", "new_string": FAKE_KEY}},
        "Bash": {"tool_name": "Bash", "tool_input": {"command": f"echo {FAKE_KEY} > notes.txt"}},
    }


def sentinel_refuses(answer: str) -> bool:
    """True when a hook's stdout is a refusal: a PreToolUse deny or a block."""
    try:
        got = json.loads(answer)
    except ValueError:
        return False
    return got.get("decision") == "block" or (got.get("hookSpecificOutput") or {}).get("permissionDecision") == "deny"


def tools_let_through(script: Path, workdir: Path) -> list[str]:
    """The tool names whose input this hook does not refuse; [] when it refuses all of them."""
    passed = []
    for name, ask in sentinel_inputs().items():
        event = {**ask, "hook_event_name": "PreToolUse", "cwd": str(workdir)}
        run = subprocess.run([sys.executable, "-S", "-B", str(script)], input=json.dumps(event), capture_output=True,
                             text=True, timeout=30, cwd=str(workdir))
        if not sentinel_refuses(run.stdout):
            passed.append(name)
    return passed


def scan(folder: Path) -> list[str]:
    """One line per hook under the folder that lets the fake key through."""
    lines, folder = [], folder.resolve()    # the hooks run from another cwd: their paths must be absolute
    scripts = sorted(p for p in folder.rglob("*.py") if p.name != "install.py" and "__pycache__" not in p.parts
                     and ("hookkit" in p.read_text(encoding="utf-8", errors="replace")
                          or "PreToolUse" in p.read_text(encoding="utf-8", errors="replace")))
    with tempfile.TemporaryDirectory() as tmp:
        for script in scripts:
            passed = tools_let_through(script, Path(tmp))
            if passed:
                lines.append(f"{script.relative_to(folder)} lets the fake key through: {', '.join(passed)}")
    return lines


def default_folder() -> Path:
    return next(p for p in Path(__file__).resolve().parents if p.name == "loadout") / "guards"


def selftest() -> int:
    bad = []
    planted = {
        "refuser.py": '# PreToolUse guard, planted\nimport json, sys\nsys.stdin.read()\nprint(json.dumps({"hookSpecificOutput": {"permissionDecision": "deny"}}))\n',
        "silent.py": "# PreToolUse guard, planted\nimport sys\nsys.stdin.read()\n",
    }
    bad += ["the fake key is not 40 characters"] * (len(FAKE_KEY) != 40)
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        for name, body in planted.items():
            (folder / name).write_text(body, encoding="utf-8")
        lines = scan(folder)
    bad += ["a refusing guard was named as a hole"] * any("refuser" in line for line in lines)
    bad += ["a silent guard was not named as a hole"] * (not any("silent.py" in line for line in lines))
    bad += ["a refusal was not read as one"] * (not sentinel_refuses('{"decision": "block", "reason": "x"}'))
    bad += ["silence was read as a refusal"] * sentinel_refuses("")
    if bad:
        print("\n".join("  " + item for item in bad))
    print("guard.sentinel FAILED" if bad else "guard.sentinel OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    found = scan(Path(sys.argv[1]) if len(sys.argv) > 1 else default_folder())
    print("\n".join(found))
    sys.exit(1 if found else 0)
