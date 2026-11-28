"""Before an edit to a file that loads at every start: one line saying what the edit costs the cache.

    PreToolUse hook for Edit, Write and MultiEdit:  python -S -B .claude/hooks/cache_edit.py
    python cache_edit.py --selftest

A session's start (its CLAUDE.md, and each rule file with no `paths:`) is the first part of the prompt, and the
prompt cache holds it only while it is byte for byte the same. An edit to one of those files changes the start, so
the next request writes the whole start to the cache again, at the cache-write price, and every turn after that
is priced from the new copy. The hook names that file and its size in bytes and tokens (2.45 bytes a token: the
densest this repo measured, packet.handbrief), and says to batch the edits. It says nothing about any other file.

Output: when the file is one that loads at start, one JSON line with hookSpecificOutput.additionalContext. Otherwise
nothing. It never blocks: no permission decision is written, and it exits 0 on every input, including input it cannot
read. Not covered: a shell write (sed -i, a redirect) to such a file, which the hook does not see.
Standard library only. Costs: one small file read per edit of a file in the repo, none at start, none per turn.
"""

from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

BYTES_PER_TOKEN = 2.45          # packet.handbrief's measured density for this repo's text
RULE_PATHS = re.compile(rb"\A(\xef\xbb\xbf)?---\r?\n(.*?\n)?paths:", re.S)


def start_files(root: Path) -> dict:
    """The files of this repo that load at every start, as resolved path -> label: CLAUDE.md (root and .claude/),
    CLAUDE.local.md, and each rule file under .claude/rules/ that has no `paths:` in its front matter."""
    found = {}
    for name in ("CLAUDE.md", "CLAUDE.local.md", ".claude/CLAUDE.md"):
        page = root / name
        if page.is_file():
            found[page.resolve()] = name
    for page in sorted((root / ".claude" / "rules").glob("*.md")) if (root / ".claude" / "rules").is_dir() else []:
        if not RULE_PATHS.match(page.read_bytes()[:4096]):
            found[page.resolve()] = page.relative_to(root).as_posix()
    return found


def reply(told: dict, root: Path | None = None) -> str:
    """The line for an edit of a start-loaded file, or "" for any other input."""
    if not isinstance(told, dict) or told.get("tool_name") not in ("Edit", "Write", "MultiEdit"):
        return ""
    tool_input = told.get("tool_input")
    target = tool_input.get("file_path") if isinstance(tool_input, dict) else None
    if not isinstance(target, str) or not target:
        return ""
    base = root or Path(os.environ.get("CLAUDE_PROJECT_DIR") or told.get("cwd") or ".")
    path = Path(target) if Path(target).is_absolute() else base / target
    loads = start_files(base).get(path.resolve())
    if loads is None:
        return ""
    size = path.stat().st_size if path.is_file() else 0
    tokens = round(size / BYTES_PER_TOKEN)
    text = (f"cache.edit: {loads} loads at every start. Editing it changes the cached start: the next request writes "
            f"all {size:,} bytes (about {tokens:,} tokens) to the cache again, at the cache-write price. Batch the edits to "
            f"this file into one.")
    return json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "additionalContext": text}})


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        import subprocess
        import tempfile
        here = Path(__file__).resolve()
        os.environ.pop("CLAUDE_PROJECT_DIR", None)          # the cases name their folder through the input's cwd
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            (repo / ".claude" / "rules").mkdir(parents=True)
            (repo / "CLAUDE.md").write_text("x" * 980, encoding="utf-8")
            (repo / ".claude" / "rules" / "always.md").write_text("y" * 100, encoding="utf-8")
            (repo / ".claude" / "rules" / "scoped.md").write_text('---\npaths:\n  - "src/**"\n---\n' + "z" * 50, encoding="utf-8")
            (repo / "src").mkdir()
            (repo / "src" / "a.py").write_text("print(1)\n", encoding="utf-8")
            call = lambda name, file, cwd=repo: {"tool_name": name, "tool_input": {"file_path": file}, "cwd": str(cwd)}
            problems = []
            warned = [
                reply(call("Edit", str(repo / "CLAUDE.md"))),
                reply(call("Write", "CLAUDE.md")),
                reply(call("Edit", str(repo / ".claude" / "rules" / "always.md"))),
                reply(call("MultiEdit", str(repo / "CLAUDE.md"))),
            ]
            quiet = [
                reply(call("Edit", str(repo / ".claude" / "rules" / "scoped.md"))),
                reply(call("Edit", str(repo / "src" / "a.py"))),
                reply(call("Read", str(repo / "CLAUDE.md"))),
                reply(call("Edit", "/etc/hosts")),
                reply(call("Edit", str(repo / "src" / ".." / "CLAUDE.md.bak"))),
                reply({"tool_name": "Edit", "tool_input": "CLAUDE.md"}),
                reply(["Edit"]),
                reply({}),
            ]
            if not all(warned):
                problems.append(f"an edit of a start-loaded file was silent: {warned}")
            if any(quiet):
                problems.append(f"an edit of a file that does not load at start was named: {quiet}")
            if warned[0] and ("980 bytes" not in warned[0] or '"permissionDecision"' in warned[0]):
                problems.append("the line does not give the size, or it writes a permission decision")
            env = {**os.environ, "CLAUDE_PROJECT_DIR": str(repo)}
            for raw in ("not json", "[1, 2]", ""):
                done = subprocess.run([sys.executable, "-S", "-B", str(here)], input=raw, capture_output=True,
                                      text=True, env=env)
                if done.returncode != 0 or done.stdout.strip():
                    problems.append(f"input {raw!r} was not silent with exit 0: {done.returncode} {done.stdout[:80]}")
            done = subprocess.run([sys.executable, "-S", "-B", str(here)], input=json.dumps(call(
                "Edit", str(repo / "CLAUDE.md"))), capture_output=True, text=True, env=env)
            if done.returncode != 0 or "additionalContext" not in done.stdout:
                problems.append("the hook run on a start-loaded edit gave no context line, or exited non-zero")
        for line in problems:
            print("  " + line, file=sys.stderr)
        print("CACHE.EDIT " + ("FAILED" if problems else "OK (4 warned, 8 quiet, 3 bad inputs silent)"))
        sys.exit(1 if problems else 0)
    try:
        told = json.loads(sys.stdin.buffer.read().decode("utf-8-sig", "replace") or "{}")
        line = reply(told)
        if line:
            print(line)
    except Exception:                                   # a hook that cannot read is no reason to stop an edit
        pass
    sys.exit(0)
