"""SubagentStart hook: tell a subagent what the session that started it was told. Installed by
subagents.base as .claude/hooks/subagent_start.py. Standard library only.

A subagent starts with none of it: not the house rules, not what already exists, not what the vault is
for, not what is waiting on Max. It is the unaware instance, inside the session. This hook runs the
workspace's own SessionStart hooks and hands their output to the subagent as context. So a subagent is
told what the session was, by the same hooks: no rule is written a second time here, and a piece added
later reaches subagents without this file changing. Each hook's output is cut at EACH bytes and the whole
at CAP, because every subagent pays for it.

    --selftest
"""

from __future__ import annotations

import json
import os
import shlex
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve()
ROOT = next((p for p in HERE.parents if (p / ".git").exists() or (p / ".claude").is_dir()), HERE.parent)   # copied, or where it lives
CAP = 4_000
EACH = 1_600
HEAD = ("What the session that started this subagent was told about the workspace at its own start "
        "(a subagent is not shown it otherwise):\n")


def clip(text: str, limit: int, more: str = "") -> str:
    """At most `limit` bytes, cut after a whole line, the note saying where the rest is counted inside the limit
    (as OpenAI Codex budgets its "Full hook output saved to" footer first: hooks/src/output_spill.rs)."""
    raw = text.encode()
    if len(raw) <= limit:
        return text
    tail = f"\n(cut; the whole of it: {more})" if more else "\n(cut)"
    kept = raw[:max(0, limit - len(tail.encode()))].decode(errors="ignore")
    return (kept.rsplit("\n", 1)[0] if "\n" in kept else kept) + tail


def told(event: dict) -> str:
    try:
        settings = json.loads((ROOT / ".claude" / "settings.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return ""
    payload = json.dumps(dict(event, hook_event_name="SessionStart", source="startup"))
    env = dict(os.environ, CLAUDE_PROJECT_DIR=ROOT.as_posix())
    parts = []
    for group in settings.get("hooks", {}).get("SessionStart", []):
        for hook in group.get("hooks", []):
            command = str(hook.get("command") or "")
            if not command or "subagent_start.py" in command:
                continue
            try:
                done = subprocess.run(shlex.split(command.replace("$CLAUDE_PROJECT_DIR", ROOT.as_posix())),
                                      input=payload, capture_output=True, text=True, cwd=ROOT, env=env, timeout=20,
                                      encoding="utf-8", errors="replace")
            except (OSError, ValueError, subprocess.TimeoutExpired):
                continue                          # a hook that cannot run tells the subagent nothing; it never stops it
            text = done.stdout.strip()
            if text.startswith("{"):              # a hook may answer in JSON instead of plain text
                try:
                    text = json.loads(text).get("hookSpecificOutput", {}).get("additionalContext") or text
                except ValueError:
                    pass
            if text:
                parts.append(clip(text, EACH, "echo '{}' | " + command.replace("$CLAUDE_PROJECT_DIR", ROOT.as_posix())))
    return clip("\n\n".join(parts), CAP)


def selftest() -> int:
    import tempfile
    global ROOT
    problems = []
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        ROOT = Path(tmp).resolve()
        say = lambda text: {"hooks": [{"type": "command", "command": f'python -S -B -c "print({text!r})"'}]}
        (ROOT / ".claude").mkdir()
        (ROOT / ".claude/settings.json").write_text(json.dumps({"hooks": {"SessionStart": [
            say("RULE ONE"), say("x" * 5000), {"hooks": [{"type": "command", "command": "no-such-program-here"}]},
            {"hooks": [{"type": "command", "command": 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/subagent_start.py"'}]},
        ]}}), encoding="utf-8")
        text = told({"agent_type": "lean-worker"})
        if "RULE ONE" not in text:
            problems.append("a SessionStart hook's output did not reach the subagent")
        if len(text.encode()) > CAP or "x" * (EACH + 50) in text:
            problems.append("the output was not cut, or went over CAP")
        lines = "\n".join(f"line {i} " + "y" * 40 for i in range(200))
        cut = clip(lines, EACH, "python hook.py")
        if len(cut.encode()) > EACH or "(cut; the whole of it: python hook.py)" not in cut:
            problems.append("a cut part went over its limit or does not say where the rest is")
        if any(not row.startswith("line ") or len(row) != len(f"line {i} ") + 40
               for i, row in enumerate(cut.splitlines()[:-1])):
            problems.append("a part was cut in the middle of a line")
        (ROOT / ".claude/settings.json").unlink()
        if told({}) != "":
            problems.append("a workspace with no settings must tell the subagent nothing, not fail")
    for line in problems:
        print("  " + line, file=sys.stderr)
    print("SUBAGENT START " + ("FAILED" if problems else "OK"))
    return 1 if problems else 0


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    if "--selftest" in sys.argv:
        return selftest()
    try:
        event = json.load(sys.stdin)
    except (json.JSONDecodeError, ValueError):
        event = {}
    event = event if isinstance(event, dict) else {}
    text = told(event)
    if text:
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "SubagentStart", "additionalContext": HEAD + text}}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
