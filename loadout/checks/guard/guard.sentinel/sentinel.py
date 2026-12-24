"""guard.sentinel: gives every guard hook ordinary work (a Read, git status, a test run, a small Edit and Write); names each that refuses any.

    python -B .claude/hooks/sentinel.py       the PreToolUse hooks this workspace's settings run, each as Claude Code
                                              runs it; one line per hook that refuses ordinary work; exit 1 if any
    python -B sentinel.py [GUARDS_FOLDER]     the hook scripts under a folder (from the GithubMaster checkout:
                                              loadout/guards when none is named), the same lines
    python -B sentinel.py --selftest          proves the scan on planted guards: one refuses, one stays silent

Why: guard.canary proves a guard refuses bad input; nothing proved a guard lets plain work through. A guard that refuses
`git status` costs every session a turn, and one that breaks refuses everything. Bred 2026-12-14 in the primordial soup
from deck's lace/drill.py x a longrun preset, the one child of 160 that its judges kept. Each hook runs in a fresh git
folder holding a README.md, so a refusal there is the guard's, not the folder's, and the checkout is never written.
A hook only reads the event: nothing in it is carried out. `--noise` is still accepted and changes nothing.
Until 2026-12-24 this was the second of two modes. The first fed a fake key to every guard and named each one that let it
through, which was every guard not made to look for keys, so it could never be clean; the key guard is guard.canary's.
Cost every session: 0 at start; on demand only, about one subprocess per guard per input.
Measured: not measured.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


def sentinel_refuses(answer: str) -> bool:
    """True when a hook's stdout is a refusal: a PreToolUse deny or a block."""
    try:
        got = json.loads(answer)
    except ValueError:
        return False
    return isinstance(got, dict) and (got.get("decision") == "block"
                                      or (got.get("hookSpecificOutput") or {}).get("permissionDecision") == "deny")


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


def refused(run: list | str, workdir: Path, matcher: str = "", project: Path | None = None) -> list[str]:
    """The ordinary inputs a hook refuses ([] when it lets all through): by its answer, or by exit code 2."""
    found = []
    env = {**os.environ, **({"CLAUDE_PROJECT_DIR": str(project)} if project else {})}
    for name, ask in noise_inputs().items():
        if matcher not in ("", "*") and not re.fullmatch(matcher, ask["tool_name"]):
            continue
        event = {**ask, "hook_event_name": "PreToolUse", "cwd": str(workdir), "session_id": "sentinel"}
        try:
            done = subprocess.run(run, input=json.dumps(event), capture_output=True, text=True, encoding="utf-8",
                                  errors="replace", timeout=30, cwd=str(workdir), env=env, shell=isinstance(run, str))
        except (OSError, subprocess.SubprocessError):
            continue
        if sentinel_refuses(done.stdout) or (project and done.returncode == 2):
            found.append(name)
    return found


def blank(folder: str) -> Path:
    """A fresh git folder with the README.md the inputs name."""
    (Path(folder) / "README.md").write_text("hello\n", encoding="utf-8")
    subprocess.run(["git", "init", "-q", folder], capture_output=True)
    return Path(folder)


def scan(folder: Path) -> list[str]:
    """One line per hook script under the folder that refuses ordinary work."""
    lines, folder = [], folder.resolve()    # the hooks run from another cwd: their paths must be absolute
    scripts = sorted(p for p in folder.rglob("*.py") if p.name != "install.py" and "__pycache__" not in p.parts
                     and ("hookkit" in p.read_text(encoding="utf-8", errors="replace")
                          or "PreToolUse" in p.read_text(encoding="utf-8", errors="replace")))
    with tempfile.TemporaryDirectory() as tmp:
        for script in scripts:
            found = refused([sys.executable, "-S", "-B", str(script)], blank(tmp))
            if found:
                lines.append(f"{script.relative_to(folder)} refuses ordinary work: {', '.join(found)}")
    return lines


def wired(workspace: Path) -> tuple[int, list[str]]:
    """(how many PreToolUse hooks the workspace's settings run, one line per hook that refuses ordinary work)."""
    hooks, lines, workspace = [], [], workspace.resolve()
    for name in ("settings.json", "settings.local.json"):
        try:
            settings = json.loads((workspace / ".claude" / name).read_text(encoding="utf-8-sig"))
            hooks += [(str(group.get("matcher") or ""), str(hook["command"])) for group in settings["hooks"]["PreToolUse"]
                      for hook in group["hooks"] if hook.get("command")]
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            continue
    bash = shutil.which("bash") if os.name == "nt" else None          # Claude Code runs hooks through Git Bash there
    with tempfile.TemporaryDirectory() as tmp:
        for matcher, command in hooks:
            found = refused([bash, "-c", command] if bash else command, blank(tmp), matcher, workspace)
            if found:
                lines.append(f"{command[:120]} refuses ordinary work: {', '.join(found)}")
    return len(hooks), lines


def main(args: list) -> int:
    loadout = next((p for p in Path(__file__).resolve().parents if p.name == "loadout"), None)
    if args or loadout:
        folder = Path(args[0]) if args else loadout / "guards"
        found, what = scan(folder), f"the hooks under {folder}"
    else:
        count, found = wired(Path.cwd())
        what = f"{count} PreToolUse hook{'s' * (count != 1)} here"
    print("\n".join(found) if found else f"guard.sentinel: {what}, none refuses ordinary work")
    return 1 if found else 0


def selftest() -> int:
    bad = []
    planted = {
        "refuser.py": '# PreToolUse guard, planted\nimport json, sys\nsys.stdin.read()\nprint(json.dumps({"hookSpecificOutput": {"permissionDecision": "deny"}}))\n',
        "silent.py": "# PreToolUse guard, planted\nimport sys\nsys.stdin.read()\n",
        "exits.py": "# PreToolUse guard, planted\nimport sys\nsys.exit(2 if 'git status' in sys.stdin.read() else 0)\n",
    }
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        for name, body in planted.items():
            (folder / name).write_text(body, encoding="utf-8")
        loud = scan(folder)
    bad += ["a guard that refuses ordinary work was not named"] * (not any("refuser.py" in x for x in loud))
    bad += ["a guard that lets ordinary work through was named"] * any("silent.py" in x for x in loud)
    bad += ["a refusal was not read as one"] * (not sentinel_refuses('{"decision": "block", "reason": "x"}'))
    bad += ["silence was read as a refusal"] * sentinel_refuses("")
    with tempfile.TemporaryDirectory() as tmp:                 # as it is installed: beside a project's own hooks, no loadout
        hooks = Path(tmp) / ".claude" / "hooks"
        hooks.mkdir(parents=True)
        shutil.copyfile(Path(__file__), hooks / "sentinel.py")
        for name, body in planted.items():
            (hooks / name).write_text(body, encoding="utf-8")
        line = lambda name, tool: {"matcher": tool, "hooks": [{"type": "command", "command": f'"{Path(sys.executable).as_posix()}" -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/{name}"'}]}  # noqa: E731
        run = lambda *groups: ((Path(tmp) / ".claude" / "settings.json").write_text(json.dumps({"hooks": {"PreToolUse": groups}}), encoding="utf-8"),  # noqa: E731
                               subprocess.run([sys.executable, "-B", str(hooks / "sentinel.py")], cwd=tmp, capture_output=True, text=True, timeout=120))[1]
        got = run(line("refuser.py", "Edit|Write"), line("silent.py", "Bash"), line("exits.py", "Bash"))
        bad += [f"the project's own refusing hooks were not named: {got.stdout + got.stderr[-200:]}"] * (
            got.returncode != 1 or "refuser.py\" refuses ordinary work: small Edit, small Write" not in got.stdout
            or "exits.py\" refuses ordinary work: git status" not in got.stdout or "silent.py" in got.stdout)
        got = run(line("silent.py", "Bash"))
        bad += [f"a quiet project was not called clean: {got.stdout + got.stderr[-200:]}"] * (got.returncode != 0 or "1 PreToolUse hook here, none" not in got.stdout)
    if bad:
        print("\n".join("  " + item for item in bad))
    print("guard.sentinel FAILED" if bad else "guard.sentinel OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    sys.exit(main([a for a in sys.argv[1:] if a != "--noise"]))
