"""Negative space: what sessions looked for here and did not find, told to the next one so it does not look again.

    PostToolUse and PostToolUseFailure hook (Glob, Grep, Read), and SessionStart:  python -S -B .claude/hooks/absent.py
    python .claude/hooks/absent.py list
    python absent.py --selftest

Every memory a repo keeps is of what is there. Nothing keeps what is not: the config file a session was sure
existed, the function it grepped for under three names, the test folder it globbed for. The next session, sure of
the same thing, searches again, and each empty answer is a turn read back on every later one. This hook writes down
each search that found nothing: a Glob or a Grep with no file and no line (the tool and its pattern, path, glob and
type), and a Read of a file that does not exist (PostToolUseFailure). The same search finding something later, or the
missing file appearing, takes it off. At SessionStart (startup, clear, compact) the session is given the newest
SHOWN of them, each with its date, in one block, as a lead: what was absent then may exist now, and one search shows
it. An absence older than DAYS days is dropped. Silent when there is none. Kept in .claude/absent.jsonl in the repo.
nearest: recall.ledger (what this session read and edited, given back after a compaction); delta: here it is what
was not found, and it outlives the session. Cost every session: the block at start, SHOWN lines at most (none when
nothing was missed); one hook process after every search. Standard library only.
"""
from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path

SHOWN = 12
DAYS = 30
KEYS = ("pattern", "path", "glob", "type", "file_path")


def store(told: dict, root: Path | None) -> Path:
    return Path(root or os.environ.get("CLAUDE_PROJECT_DIR") or told.get("cwd") or ".") / ".claude" / "absent.jsonl"


def load(path: Path) -> list[dict]:
    try:
        return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    except (OSError, ValueError):
        return []


def save(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")


def ask_of(tool: str, given: dict) -> dict:
    return {"tool": tool, **{key: given[key] for key in KEYS if given.get(key)}}


def empty(tool: str, out) -> bool:
    if not isinstance(out, dict):
        return False
    if tool == "Glob":
        return not out.get("filenames") and not out.get("numFiles")
    return not out.get("filenames") and not out.get("numFiles") and not str(out.get("content") or "").strip()


def describe(row: dict) -> str:
    if row["tool"] == "Read":
        return f"file {row.get('file_path')} did not exist"
    where = f" in {row['path']}" if row.get("path") else ""
    only = f" ({row.get('glob') or row.get('type')})" if row.get("glob") or row.get("type") else ""
    return f"{row['tool']} {row.get('pattern')!r}{where}{only} found nothing"


def reply(told: dict, root: Path | None = None, now: float | None = None) -> str:
    event, tool, given = told.get("hook_event_name"), str(told.get("tool_name") or ""), told.get("tool_input") or {}
    path = store(told, root)
    now = now or time.time()
    if event == "SessionStart":
        edge = time.strftime("%Y-%m-%d", time.localtime(now - DAYS * 86400))
        rows = [row for row in load(path) if row.get("date", "") >= edge
                and not (row["tool"] == "Read" and Path(str(row.get("file_path"))).exists())]
        if not rows:
            return ""
        save(path, rows)
        lines = [f"  {row['date']}  {describe(row)}" for row in rows[-SHOWN:]]
        return ("[recall.absent: sessions here looked for these and did not find them. A lead, not a fact: one search "
                "shows whether it exists now.\n" + "\n".join(lines) + "]")
    if tool not in ("Glob", "Grep", "Read"):
        return ""
    ask = ask_of(tool, given)
    rows = [row for row in load(path) if {k: v for k, v in row.items() if k != "date"} != ask]
    missing = ((event == "PostToolUseFailure" and tool == "Read" and "not exist" in str(told.get("error") or "").lower())
               or (event == "PostToolUse" and tool != "Read" and empty(tool, told.get("tool_response"))))
    if missing:
        rows.append({**ask, "date": time.strftime("%Y-%m-%d", time.localtime(now))})
    if missing or len(rows) != len(load(path)):
        save(path, rows[-200:])
    return ""


def selftest() -> int:
    import tempfile
    bad, root = [], Path(tempfile.mkdtemp())
    def search(tool, pattern, out, **more):
        reply({"hook_event_name": "PostToolUse", "tool_name": tool, "tool_input": {"pattern": pattern, **more},
               "tool_response": out}, root)
    start = lambda when=None: reply({"hook_event_name": "SessionStart", "source": "startup"}, root, when)  # noqa: E731
    bad += ["a repo with nothing missed was given a block"] * bool(start())
    search("Glob", "**/settings.yaml", {"filenames": [], "numFiles": 0})
    search("Grep", "def load_config", {"mode": "files_with_matches", "filenames": [], "numFiles": 0}, path="src")
    search("Grep", "def reply", {"mode": "files_with_matches", "filenames": ["a.py"], "numFiles": 1})
    gone = str(root / "config" / "app.toml")
    reply({"hook_event_name": "PostToolUseFailure", "tool_name": "Read", "tool_input": {"file_path": gone},
           "error": "File does not exist."}, root)
    said = start()
    bad += ["an empty Glob was not told"] * ("'**/settings.yaml'" not in said)
    bad += ["an empty Grep was not told with its path"] * ("'def load_config' in src" not in said)
    bad += ["a search that found something was told"] * ("def reply" in said)
    bad += ["a missing file was not told"] * ("app.toml did not exist" not in said)
    search("Glob", "**/settings.yaml", {"filenames": ["conf/settings.yaml"], "numFiles": 1})
    bad += ["a search that later found something was still told"] * ("settings.yaml" in start())
    (root / "config").mkdir()
    Path(gone).write_text("x = 1\n", encoding="utf-8")
    bad += ["a file that now exists was still told missing"] * ("app.toml" in start())
    bad += ["an absence past DAYS was still told"] * bool(start(time.time() + (DAYS + 2) * 86400))
    for item in bad:
        print("  " + item)
    print("RECALL ABSENT FAILED" if bad else "RECALL ABSENT OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    if sys.argv[1:2] == ["list"]:
        for row in load(store({}, None)):
            print(f"{row['date']}  {describe(row)}")
        sys.exit(0)
    try:
        event = json.loads(sys.stdin.read() or "{}")
        event = event if isinstance(event, dict) else {}
        said = reply(event)
        if said:
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
            print(said)
    except Exception:                                        # nothing told is better than a wrong lead
        pass
    sys.exit(0)
