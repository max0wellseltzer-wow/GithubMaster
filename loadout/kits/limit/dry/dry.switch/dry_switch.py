"""While the file .claude/dry exists, the session may read but not write: edits and writing shell commands are refused.

    PreToolUse hook:  python -S -B .claude/hooks/dry_switch.py
    Tool:             python .claude/hooks/dry_switch.py on|off|status [repo]
    python dry_switch.py --selftest

Refused: Write, Edit, MultiEdit, NotebookEdit, and Bash commands with a redirect (> or >>, but not to /dev/null or
2>&1), tee, rm, mv, cp, mkdir, touch, git commit/push/add/reset/checkout, sed -i, pip install, npm install. A command
that only mentions such a word in a quote is refused too: the switch errs toward silence. The owner flips it.
"""

from __future__ import annotations

import re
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
