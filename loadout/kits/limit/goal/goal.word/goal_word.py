"""One-word starts. Installed by goal.word as .claude/hooks/goal_word.py. Standard library only. No model is
called and nothing is ever refused.

When the whole prompt is exactly one word that names a session type (deep, batch, plan, review, away, ...;
case and surrounding space ignored), the hook puts that type's rules in front of the model, records the choice
in .claude/session-type.txt and tells the model to ask the user for one goal. Any other prompt: no output.
packet.state reads that file and names the type again after a /clear or a compaction, where the rules said here are lost.

The honest limit: a hook cannot change settings mid-session. The pieces and environment limits a preset
sets (`presetGHM.py apply <type> .`) stay as they are; this switches the steps the session follows, for this
session, by saying them. The types are the preset files copied at install into .claude/hooks/session_types.json.

    (no flag)   what Claude Code runs on UserPromptSubmit
    --selftest
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
TYPES = HERE / "session_types.json"


def reply(event: dict, types: Path = TYPES, root: Path | None = None) -> str:
    text = event.get("prompt") if isinstance(event.get("prompt"), str) else ""
    words = text.split()
    if len(words) != 1:
        return ""
    try:
        table = json.loads(types.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return ""
    name = words[0].lower()
    kind = table.get(name) if isinstance(table, dict) else None
    if not isinstance(kind, dict):
        return ""
    base = root or Path(os.environ.get("CLAUDE_PROJECT_DIR") or event.get("cwd") or HERE.parent.parent)
    try:
        (base / ".claude").mkdir(exist_ok=True)
        (base / ".claude" / "session-type.txt").write_text(name + "\n", encoding="utf-8")
    except OSError:
        pass
    steps = "\n".join(str(s) for s in kind.get("workflow", []))
    return (f"SESSION TYPE: {name}. {kind.get('for', '')}\nFollow these steps for this whole session:\n{steps}\n"
            f"Now ask the user for one goal, as `goal: <one line> | done: <command>`. Ask nothing else and do no work until the user answers. "
            f"Limits cannot change mid-session; if the {name} limits are wanted, say: presetGHM.py apply {name} .")


def _piece_checks() -> list:
    """No personal name in the piece; install run twice leaves one hook and the same session_types.json."""
    here = Path(__file__).resolve().parent
    bad = []
    name = "Ma" + "x"
    for f in (here / "goal_word.py", here / "install.py", here / "README.md"):
        if re.search(r"\b" + name + r"\b", f.read_text(encoding="utf-8")):
            bad.append(f"{f.name} holds a personal name")
    try:
        sys.path.insert(0, str(here))
        import install as inst
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp)
            inst.install(ws)
            types = (ws / ".claude" / "hooks" / "session_types.json").read_bytes()
            inst.install(ws)
            cfg = json.loads((ws / ".claude" / "settings.json").read_text(encoding="utf-8"))
            n = sum(1 for g in cfg["hooks"]["UserPromptSubmit"] for h in g["hooks"] if "goal_word.py" in h.get("command", ""))
            if n != 1:
                bad.append(f"install twice left the hook {n} times")
            if (ws / ".claude" / "hooks" / "session_types.json").read_bytes() != types:
                bad.append("install twice changed session_types.json")
    except Exception as e:   # a broken install is a failed check, not a crash
        bad.append(f"install check could not run: {e!r}")
    return bad


def selftest() -> int:
    problems = []
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        types = tmp / "t.json"
        types.write_text(json.dumps({"deep": {"for": "One hard task.", "workflow": ["1. One task."]}}), encoding="utf-8")
        out = reply({"prompt": "  Deep\n"}, types, tmp)
        if "deep" not in out or "one goal" not in out or "1. One task." not in out:
            problems.append("`deep` did not name the preset and ask for the goal")
        if (tmp / ".claude" / "session-type.txt").read_text(encoding="utf-8").strip() != "deep":
            problems.append("the choice was not recorded")
        for other in ("deep please", "hello", "", "deep\ndeep", "batch"):
            if reply({"prompt": other}, types, tmp):
                problems.append(f"{other!r} was not ignored")
        if reply({"prompt": 5}, types, tmp) or reply({}, types, tmp):
            problems.append("a bad event was not ignored")
        for odd in ("[1]", '{"deep": "text"}', "not json"):          # a damaged types file says nothing and never fails
            types.write_text(odd, encoding="utf-8")
            if reply({"prompt": "deep"}, types, tmp):
                problems.append(f"types file {odd!r} was not ignored")
        # the hook as Claude Code runs it: a copy beside its types, the event on stdin, the repo from CLAUDE_PROJECT_DIR
        home, repo, elsewhere = tmp / "hooks", tmp / "repo", tmp / "cwd"
        for d in (home, repo, elsewhere):
            d.mkdir()
        (home / "goal_word.py").write_text(Path(__file__).read_text(encoding="utf-8"), encoding="utf-8")
        (home / "session_types.json").write_text(json.dumps({"deep": {"for": "One hard task.", "workflow": ["1. One task."]}}), encoding="utf-8")
        run = lambda text, **env: subprocess.run([sys.executable, "-S", "-B", str(home / "goal_word.py")], input=text, capture_output=True,  # noqa: E731
                                                  text=True, env={**os.environ, **env})
        done = run(json.dumps({"prompt": "deep", "cwd": str(elsewhere)}), CLAUDE_PROJECT_DIR=str(repo))
        if done.returncode != 0 or "SESSION TYPE: deep. One hard task." not in done.stdout or "1. One task." not in done.stdout:
            problems.append(f"the hook run on its own said {done.stdout!r} (exit {done.returncode})")
        if not (repo / ".claude" / "session-type.txt").is_file() or (elsewhere / ".claude").exists():
            problems.append("the choice was not written in CLAUDE_PROJECT_DIR")
        done = run("not json")
        if done.returncode != 0 or done.stdout:
            problems.append(f"a garbled event was not ignored: {done.returncode} {done.stdout!r}")
    problems += _piece_checks()
    for line in problems:
        print("  " + line, file=sys.stderr)
    print("GOAL WORD " + ("FAILED" if problems else "OK"))
    return 1 if problems else 0


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    if "--selftest" in sys.argv:
        return selftest()
    try:
        event = {} if sys.stdin.isatty() else json.load(sys.stdin)
    except ValueError:
        event = {}
    out = reply(event if isinstance(event, dict) else {})
    if out:
        print(out)
    return 0


if __name__ == "__main__":
    if "--selftest" in sys.argv:    # a crashing selftest must not exit 0 like a hook that never blocks a prompt
        sys.stdout.reconfigure(encoding="utf-8")
        sys.exit(selftest())
    try:
        sys.exit(main())
    except Exception:   # never block a prompt
        sys.exit(0)
