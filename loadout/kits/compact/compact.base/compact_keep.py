"""PreCompact hook: say what the summary of a long session must keep. Installed by compact.base as
.claude/hooks/compact_keep.py. Standard library only.

When a session's context fills, Claude Code replaces the conversation with a summary. What the summary
drops is gone: a ruling of Max's becomes "the user gave feedback", a file left uncommitted is forgotten,
a question he has not answered gets answered by guess. Whatever this hook prints becomes instructions for
writing that summary (Claude Code hooks reference, PreCompact). It prints two things:

  KEEP    what to carry over word for word, and what to drop.
  facts   what it can read off the workspace itself, which therefore survives exactly: the files changed
          and not committed, the short-term memory notes and the questions waiting on Max (when
          memory.base is installed).

After a compaction Claude Code runs the SessionStart hooks again, so the rules and the map of what exists
come back on their own; this hook does not repeat them.

    --selftest
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve()
ROOT = next((p for p in HERE.parents if (p / ".git").exists() or (p / ".claude").is_dir()), HERE.parent)   # copied, or where it lives
FILES = 40          # uncommitted files named; past this they are counted
OWNER = os.environ.get("GHM_OWNER") or "the owner"      # what this PC's owner is called: an installer writes it into the settings
KEEP = f"""Keep in the summary, word for word where quoted:
- Every decision or ruling {OWNER} made, in their own words, with what it was about. Never paraphrase one.
- Every question still waiting on {OWNER}. Do not answer it in the summary.
- What was tried and failed, and why, so it is not tried again.
- What is done and proven (the command and its result), apart from what is only claimed.
- The exact next step, and the files it touches.
Drop: tool output already acted on, file contents that can be read again, and the back-and-forth that led to a decision."""


def run(*args: str) -> list[str]:
    try:
        done = subprocess.run(args, cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace",
                              timeout=20)
    except (OSError, subprocess.TimeoutExpired):
        return []
    return [line for line in done.stdout.splitlines() if line.strip()]


def facts() -> str:
    out = []
    changed = run("git", "status", "--porcelain")
    if changed:
        out.append(f"Files changed and not committed right now ({len(changed)}); keep this list exactly:")
        out += ["  " + line for line in changed[:FILES]]
        if len(changed) > FILES:
            out.append(f"  (+{len(changed) - FILES} more: `git status`)")
    memory = ROOT / ".claude" / "hooks" / "memory.py"
    notes = run(sys.executable, "-S", "-B", str(memory), "list", "working") if memory.is_file() else []
    if notes:
        out.append("Short-term memory notes (keep each path; the note holds the detail, so do not restate it):")
        out += ["  " + line for line in notes[:12]]
    return "\n".join(out)


def selftest() -> int:
    import tempfile
    global ROOT
    problems = []
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        ROOT = Path(tmp).resolve()
        if facts() != "":
            problems.append("a folder that is not a git repo must give no facts, not fail")
        subprocess.run(["git", "init", "-q"], cwd=ROOT, capture_output=True)
        (ROOT / "half_done.py").write_text("x = 1\n", encoding="utf-8")
        if "half_done.py" not in facts():
            problems.append("an uncommitted file was not named")
        for number in range(FILES + 5):
            (ROOT / f"f{number}.txt").write_text("x", encoding="utf-8")
        if "more: `git status`" not in facts():
            problems.append("a long list was not cut and counted")
    for line in problems:
        print("  " + line, file=sys.stderr)
    print("COMPACT KEEP " + ("FAILED" if problems else "OK"))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if "--selftest" in sys.argv:
        sys.exit(selftest())
    try:
        event = {} if sys.stdin.isatty() else json.load(sys.stdin)
    except ValueError:
        event = {}
    event = event if isinstance(event, dict) else {}
    # In a git worktree Claude Code runs the main checkout's hooks and names the worktree only in the event,
    # so the checkout judged is the one that holds the file, or the session's folder: never this file's own.
    # Without this the summary is handed the files another session left unfinished in the main checkout.
    asked = event.get("tool_input") if isinstance(event.get("tool_input"), dict) else {}
    at = Path(os.path.abspath(str(asked.get("file_path") or event.get("cwd") or ROOT)))
    ROOT = next((tree for tree in (Path(os.path.abspath(note.parent / note.read_text(encoding="utf-8", errors="replace").strip())).parent
                                   for note in (ROOT / ".git" / "worktrees").glob("*/gitdir")) if tree == at or tree in at.parents), ROOT)
    print(KEEP + ("\n\n" + facts() if facts() else ""))
