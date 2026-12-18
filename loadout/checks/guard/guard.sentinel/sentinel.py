"""guard.sentinel: feeds a 40-character fake key to every guard hook as Write, Edit and Bash input; names each guard that lets it through.

    python -B sentinel.py [GUARDS_FOLDER]     one line per guard that let the fake key through in any input; exit 1 if any
    python -B sentinel.py --noise [GUARDS_FOLDER]   the other half: ordinary work (a Read, git status, a test run, a
                                              small Edit and Write); one line per guard that refuses any; exit 1 if any
    python -B sentinel.py --selftest          proves the scan on two planted guards: one refuses, one stays silent

Why: card 301, bred from secrets.write x fake-secret-sentinels (graft). secrets.write checks only its own patterns; this
checks every guard, so a hole in any one of them shows up. Each hook runs as a subprocess (python -S) with a fresh temp
folder as its cwd, so the checkout is never written. A refusal (permissionDecision deny, or decision block) covers the
input; silence lets it through. A Bash-only guard also lets the Write and Edit inputs through: that line is the guard's
scope, not a hole, and the reader judges it. GUARDS_FOLDER defaults to loadout/guards of the checkout this file is in.
The noise half (bred 2026-12-14 in the primordial soup from deck's lace/drill.py x a longrun preset, the one child of
160 that its judges kept): guard.canary and this scan prove a guard refuses bad input; nothing proved a guard lets
plain work through. A guard that refuses `git status` costs every session a turn. It runs in a fresh git folder
holding a README.md, so a refusal there is the guard's, not the folder's.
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


def noise_inputs() -> dict[str, dict]:
    """Ordinary work no guard should refuse: what a session does in its first minute."""
    return {
        "Read README.md": {"tool_name": "Read", "tool_input": {"file_path": "README.md"}},
        "git status": {"tool_name": "Bash", "tool_input": {"command": "git status"}},
        "pytest -q": {"tool_name": "Bash", "tool_input": {"command": "python -m pytest -q"}},
        "small Edit": {"tool_name": "Edit", "tool_input": {"file_path": "README.md", "old_string": "hello",
                                                           "new_string": "hello there"}},
        "small Write": {"tool_name": "Write", "tool_input": {"file_path": "notes.txt", "content": "a note\n"}},
    }


def tools_let_through(script: Path, workdir: Path, noise: bool = False) -> list[str]:
    """Sentinel: the inputs this hook does not refuse ([] when it refuses all). Noise: the inputs it DOES refuse."""
    passed = []
    for name, ask in (noise_inputs() if noise else sentinel_inputs()).items():
        event = {**ask, "hook_event_name": "PreToolUse", "cwd": str(workdir)}
        run = subprocess.run([sys.executable, "-S", "-B", str(script)], input=json.dumps(event), capture_output=True,
                             text=True, timeout=30, cwd=str(workdir))
        if sentinel_refuses(run.stdout) == noise:
            passed.append(name)
    return passed


def scan(folder: Path, noise: bool = False) -> list[str]:
    """One line per hook under the folder that lets the fake key through (noise: that refuses ordinary work)."""
    lines, folder = [], folder.resolve()    # the hooks run from another cwd: their paths must be absolute
    scripts = sorted(p for p in folder.rglob("*.py") if p.name != "install.py" and "__pycache__" not in p.parts
                     and ("hookkit" in p.read_text(encoding="utf-8", errors="replace")
                          or "PreToolUse" in p.read_text(encoding="utf-8", errors="replace")))
    with tempfile.TemporaryDirectory() as tmp:
        if noise:
            (Path(tmp) / "README.md").write_text("hello\n", encoding="utf-8")
            subprocess.run(["git", "init", "-q", tmp], capture_output=True)
        for script in scripts:
            passed = tools_let_through(script, Path(tmp), noise)
            if passed:
                said = "refuses ordinary work" if noise else "lets the fake key through"
                lines.append(f"{script.relative_to(folder)} {said}: {', '.join(passed)}")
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
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        for name, body in planted.items():
            (folder / name).write_text(body, encoding="utf-8")
        loud = scan(folder, noise=True)
    bad += ["noise: a guard that refuses ordinary work was not named"] * (not any("refuser.py" in x for x in loud))
    bad += ["noise: a guard that lets ordinary work through was named"] * any("silent.py" in x for x in loud)
    bad += ["a refusal was not read as one"] * (not sentinel_refuses('{"decision": "block", "reason": "x"}'))
    bad += ["silence was read as a refusal"] * sentinel_refuses("")
    if bad:
        print("\n".join("  " + item for item in bad))
    print("guard.sentinel FAILED" if bad else "guard.sentinel OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    noisy = "--noise" in sys.argv
    args = [a for a in sys.argv[1:] if a != "--noise"]
    found = scan(Path(args[0]) if args else default_folder(), noise=noisy)
    print("\n".join(found))
    sys.exit(1 if found else 0)
