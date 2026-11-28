"""PostToolUse and SessionStart hook: what this session already read and edited, given back after it forgets.
Installed by recall.ledger as .claude/hooks/read_ledger.py. Standard library only.

REPAY (ticket 22) is what a session pays again when it forgets: after a compaction or a /clear it reads again the
files it had read, to learn what it knew. This keeps the knowing in a file, by code, no model:

  PostToolUse (Read, Bash, Edit, Write): each file read (Read with its offset and limit; `cat`, `sed -n A,Bp`, `head`,
  `tail`, `nl` in a shell command) and each file edited is added to .claude/ledger/<session>.tsv.
  SessionStart, source compact, clear or resume: the newest LIMIT entries come back as context, one line a file:
  the line ranges already read, and whether it was edited after (then the new lines are worth a look; the rest is
  in the summary or can be read by range). Nothing at a fresh start: there is nothing to forget yet.

    --selftest
"""

from __future__ import annotations

import json
import re
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve()
ROOT = next((p for p in HERE.parents if (p / ".claude").is_dir()), HERE.parent)
LIMIT = 40          # files given back after a compaction; past this they are counted
SHELL_READ = re.compile(r"(?:^|[;&|]\s*)(?:cat|nl|head(?:\s+-n?\s*\d+)?|tail(?:\s+-n?\s*\d+)?|sed\s+-n\s+'?\"?(\d+),(\d+)p'?\"?)\s+([^\s;&|<>]+)")


def entries(event: dict) -> list[tuple[str, str]]:
    """(path, what) for one tool call: what is `read a-b`, `read whole` or `edited`."""
    tool, given = event.get("tool_name"), event.get("tool_input") or {}
    if tool == "Read" and given.get("file_path"):
        start = int(given.get("offset") or 1)
        return [(given["file_path"], f"read {start}-{start + int(given['limit']) - 1}" if given.get("limit") else "read whole")]
    if tool in ("Edit", "Write", "MultiEdit") and given.get("file_path"):
        return [(given["file_path"], "edited")]
    if tool in ("Bash", "PowerShell"):
        return [(path, f"read {a}-{b}" if a else "read whole") for a, b, path in SHELL_READ.findall(str(given.get("command", "")))]
    return []


def ledger(root: Path, session: str) -> Path:
    return root / ".claude" / "ledger" / f"{re.sub(r'[^A-Za-z0-9_-]', '_', session or 'session')}.tsv"


def record(root: Path, event: dict) -> int:
    found = entries(event)
    if found:
        target = ledger(root, event.get("session_id", ""))
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("a", encoding="utf-8") as out:
            out.writelines(f"{path}\t{what}\n" for path, what in found)
    return len(found)


def recall(root: Path, session: str) -> str:
    target = ledger(root, session)
    if not target.is_file():
        return ""
    files: dict = {}
    for line in target.read_text(encoding="utf-8").splitlines():
        path, _, what = line.partition("\t")
        files.setdefault(path, [])
        if what == "edited":
            files[path] = [w for w in files[path] if w != "edited (after the reads)"] + ["edited (after the reads)"]
        elif what not in files[path]:
            files[path].append(what)
    newest = list(files)[-LIMIT:]
    lines = [f"- {path}: {', '.join(files[path])}" for path in newest]
    more = len(files) - len(newest)
    return ("What this session read and edited before it forgot (recall.ledger; REPAY is paying for it again): read "
            "only what changed or what you need and do not have; the summary holds the rest.\n" + "\n".join(lines)
            + (f"\n- and {more} older files" if more else ""))


def selftest() -> int:
    bad = []
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / ".claude").mkdir()
        calls = [{"tool_name": "Read", "tool_input": {"file_path": "a.py", "offset": 10, "limit": 20}},
                 {"tool_name": "Bash", "tool_input": {"command": "cd x && sed -n '5,9p' b.py && cat c.md"}},
                 {"tool_name": "Edit", "tool_input": {"file_path": "a.py"}},
                 {"tool_name": "Grep", "tool_input": {"pattern": "x"}}]
        counts = [record(root, {**c, "session_id": "s1"}) for c in calls]
        bad += [f"recorded {counts}, not 1, 2, 1, 0"] * (counts != [1, 2, 1, 0])
        said = recall(root, "s1")
        for want in ("a.py: read 10-29, edited (after the reads)", "b.py: read 5-9", "c.md: read whole"):
            bad += [f"recall lacks {want!r}"] * (want not in said)
        bad += ["another session's ledger was given back"] * (recall(root, "s2") != "")
    for line in bad:
        print("  " + line)
    print("READ LEDGER FAILED" if bad else "READ LEDGER OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(selftest())
    try:
        event = json.loads(sys.stdin.read() or "{}")
    except ValueError:
        sys.exit(0)
    if not isinstance(event, dict):            # not a hook's input: nothing to do, and no hook error
        sys.exit(0)
    if event.get("hook_event_name") == "SessionStart":
        said = recall(ROOT, event.get("session_id", "")) if event.get("source") in ("compact", "clear", "resume") else ""
        if said:
            print(json.dumps({"hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": said}}))
    else:
        record(ROOT, event)
