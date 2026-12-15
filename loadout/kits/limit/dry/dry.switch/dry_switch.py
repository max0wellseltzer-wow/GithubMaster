"""While the file .claude/dry exists, the session may read but not write: edits and writing shell commands are refused.

    PreToolUse hook:  python -S -B .claude/hooks/dry_switch.py
    Tool:             python .claude/hooks/dry_switch.py on|off|status [repo]
    python dry_switch.py --selftest

Refused: Write, Edit, MultiEdit, NotebookEdit, and Bash commands with a redirect (> or >>, but not to /dev/null or
2>&1), tee, rm, mv, cp, mkdir, touch, git commit/push/add/reset/checkout, sed -i, pip install, npm install. A command
that only mentions such a word in a quote is refused too: the switch errs toward silence. The owner flips it.
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)]   # installed, then in GithubMaster
if not (HERE / "hookkit.py").is_file() and HERE.parent.name != ".claude":      # beside decides; in GithubMaster the kit's folder, after the standard library
    sys.path += [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

FLAG = Path(".claude") / "dry"
WRITES = re.compile(r"(?<![\w./-])(?:tee|rm|mv|cp|mkdir|touch)(?![\w/.-])|\bgit\s+(?:-C\s+\S+\s+)?(?:commit|push|add|reset|checkout)\b"
                    r"|\bsed\s+(?:-\w+\s+)*-i|\b(?:pip3?|npm)\s+install\b|>")
QUIET = re.compile(r"\d*>&\d+|&?\d*>>?\s*/dev/null")
REASON = "dry mode: read-only. `python .claude/hooks/dry_switch.py off` ends it (the owner decides)"


def reply(ev: dict) -> dict | None:
    if not (kit.root(ev) / FLAG).is_file():
        return None
    if ev.get("tool_name") == "Bash" and not WRITES.search(QUIET.sub("", kit.command(ev))):
        return None
    return kit.deny(REASON)


def switch(word: str, top: Path) -> str:
    flag = top / FLAG
    if word == "on":
        flag.parent.mkdir(parents=True, exist_ok=True)
        flag.write_text("dry mode: read-only\n", encoding="utf-8")
    elif word == "off":
        flag.unlink(missing_ok=True)
    return "dry mode is " + ("on" if flag.is_file() else "off")


def selftest() -> int:
    top, bad = kit.sandbox(), []

    def asks(tool: str, cmd: str = "") -> bool:
        return reply({"cwd": str(top), "tool_name": tool, "tool_input": {"command": cmd}}) is not None

    bad += ["spoke while off"] * (asks("Write") or asks("Bash", "rm x"))
    bad += ["on said off"] * (switch("on", top) != "dry mode is on")
    for tool in ("Write", "Edit", "MultiEdit", "NotebookEdit"):
        bad += [f"{tool} passed"] * (not asks(tool))
    for cmd in ("echo a > f", "ls >> log", "tee f", "rm -rf x", "mv a b", "cp a b", "mkdir d", "touch f", "git commit -m x",
                "git add .", "git push", "git reset --hard", "git checkout main", "sed -i s/a/b/ f", "pip install x",
                "npm install"):
        bad += [f"passed: {cmd}"] * (not asks("Bash", cmd))
    for cmd in ("ls -la", "git status", "git diff", "git log", "cat f 2>&1", "grep a f 2>/dev/null", "python x.py --selftest",
                "python .claude/hooks/dry_switch.py status", "sed -n 1,5p f"):
        bad += [f"refused: {cmd}"] * asks("Bash", cmd)
    bad += ["off said on"] * (switch("off", top) != "dry mode is off")
    bad += ["spoke after off"] * asks("Write")
    me = [sys.executable, "-S", "-B", str(Path(__file__).resolve())]
    for word, want, flag in (("on", "dry mode is on", True), ("status", "dry mode is on", True), ("off", "dry mode is off", False),
                             ("status", "dry mode is off", False)):
        done = subprocess.run([*me, word, str(top)], capture_output=True, text=True)
        bad += [f"`{word}` on the command line: exit {done.returncode}, said {done.stdout.strip()!r}"] * (
            done.returncode != 0 or done.stdout.strip() != want or (top / FLAG).is_file() != flag)
    switch("on", top)                               # as the hook runs: the event on stdin, a refusal on stdout
    event = json.dumps({"hook_event_name": "PreToolUse", "cwd": str(top), "tool_name": "Write", "tool_input": {"file_path": "x"}})
    done = subprocess.run(me, input=event, capture_output=True, text=True)
    bad += [f"the hook did not refuse a write while on: {done.stdout!r}"] * (done.returncode != 0 or "dry mode: read-only" not in done.stdout)
    switch("off", top)
    done = subprocess.run(me, input=event, capture_output=True, text=True)
    bad += [f"the hook spoke while off: {done.stdout!r}"] * (done.returncode != 0 or bool(done.stdout.strip()))
    inst = HERE / "install.py"                      # in GithubMaster only: an installed copy has no installer
    if inst.is_file():
        repo = kit.sandbox()
        done = subprocess.run([sys.executable, "-B", str(inst), str(repo)], capture_output=True, text=True)
        cfg = repo / ".claude" / "settings.json"
        bad += [f"install.py did not wire the hook: {(done.stdout + done.stderr)[-120:]}"] * (
            "dry_switch.py" not in (cfg.read_text(encoding="utf-8") if cfg.is_file() else "")
            or not (repo / ".claude" / "hooks" / "dry_switch.py").is_file())
    return kit.report("DRY.SWITCH", bad)


def main(argv: list) -> int:
    if argv[:1] == ["--selftest"]:
        return selftest()
    if argv[:1] in (["on"], ["off"], ["status"]):
        print(switch(argv[0], kit.root({"cwd": argv[1] if len(argv) > 1 else "."})))
        return 0
    kit.run(reply)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
