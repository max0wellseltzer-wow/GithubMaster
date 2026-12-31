"""Negative space: what sessions looked for here and did not find, told to the next one so it does not look again.

    PostToolUse and PostToolUseFailure hook (Glob, Grep, Read), and SessionStart:  python -S -B .claude/hooks/absent.py
    python .claude/hooks/absent.py list
    python absent.py --selftest

Every memory a repo keeps is of what is there. Nothing keeps what is not: the config file a session was sure
existed, the function it grepped for under three names, the test folder it globbed for. The next session, sure of
the same thing, searches again, and each empty answer is a turn read back on every later one. This hook writes down
each search that found nothing: a Glob or a Grep with no file and no line (the tool and its pattern, path, glob and
type), and a Read of a file that does not exist (PostToolUseFailure). The same search finding something later, or the
missing file appearing, takes it off; so does the tree changing between sessions: at start a Glob is matched again
against the file list and a Grep against the files changed since it (300 at most). At SessionStart (startup, clear,
compact) the session is given the newest SHOWN of them, each with its date, in one block, as a lead: what was absent
then may exist now, and one search shows it. An absence older than DAYS days is dropped. Silent when there is none.
A search paged with `offset` is no miss: past its last match it is empty too. Kept in .claude/absent.jsonl in the
repo, listed in the clone's own .git/info/exclude, so git status stays as it was.
nearest: recall.ledger (what this session read and edited, given back after a compaction); delta: here it is what
was not found, and it outlives the session. Cost every session: the block at start, SHOWN lines at most (none when
nothing was missed); one hook process after every search; one walk of the tree at start (about 0.1 s for 27k
files). Standard library only.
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


def hide(path: Path) -> None:
    """The store, listed once in the clone's .git/info/exclude unless git ignores or tracks it already."""
    import subprocess
    root, rel = path.parent.parent, ".claude/" + path.name
    git = lambda *a: subprocess.run(["git", "-C", str(root), *a], capture_output=True, text=True, timeout=10)  # noqa: E731
    try:
        if git("check-ignore", "-q", rel).returncode != 1 or git("ls-files", "--error-unmatch", rel).returncode == 0:
            return                                           # ignored already, tracked, or no git here
        found = Path(git("rev-parse", "--git-path", "info/exclude").stdout.strip())
        found = found if found.is_absolute() else root / found
        found.parent.mkdir(parents=True, exist_ok=True)
        old = found.read_text(encoding="utf-8") if found.is_file() else ""
        found.write_text(old + ("\n" if old and not old.endswith("\n") else "") + rel + "\n", encoding="utf-8")
    except (OSError, subprocess.SubprocessError):
        pass


def save(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.is_file():
        hide(path)
    path.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")


def ask_of(tool: str, given: dict) -> dict:
    return {"tool": tool, **{key: given[key] for key in KEYS if given.get(key)}}


def empty(tool: str, out) -> bool:
    if not isinstance(out, dict):
        return False
    if tool == "Glob":
        return not out.get("filenames") and not out.get("numFiles")
    return not out.get("filenames") and not out.get("numFiles") and not str(out.get("content") or "").strip()


def tree_files(root: Path) -> list[tuple[str, float]]:
    """Every file under root (no .git, node_modules), relative posix path and mtime: one walk, about 0.1 s for 27k."""
    found = []
    for top, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if d not in (".git", "node_modules", "__pycache__")]
        for name in files:
            full = os.path.join(top, name)
            try:
                found.append((Path(full).relative_to(root).as_posix(), os.path.getmtime(full)))
            except (OSError, ValueError):
                pass
    return found


def still_absent(row: dict, root: Path, files: list[tuple[str, float]]) -> bool:
    """False when the tree now holds what the search missed: a Glob's file, or a Grep's text in a file changed since."""
    import fnmatch
    import re
    pattern, under = str(row.get("pattern") or ""), str(row.get("path") or "")
    if under:
        try:
            under = Path(under).resolve().relative_to(root.resolve()).as_posix() if os.path.isabs(under) else under
        except ValueError:
            return True                                      # outside this repo: not ours to check
        under = under.strip("./").rstrip("/")
    inside = [(rel, when) for rel, when in files if not under or rel == under or rel.startswith(under + "/")]
    if row["tool"] == "Glob":
        tail = [rel[len(under) + 1:] if under else rel for rel, _ in inside]
        loose = pattern[3:] if pattern.startswith("**/") else None
        return not any(fnmatch.fnmatch(rel, pattern) or (loose and fnmatch.fnmatch(rel, loose)) for rel in tail)
    if row["tool"] != "Grep":
        return True
    since = row.get("at") or time.mktime(time.strptime(row.get("date", "1970-01-01"), "%Y-%m-%d"))
    try:
        rx = re.compile(pattern)
    except re.error:
        rx = re.compile(re.escape(pattern))
    only = row.get("glob")
    changed = [rel for rel, when in inside if when >= since - 2
               and (not only or fnmatch.fnmatch(rel.rsplit("/", 1)[-1], only) or fnmatch.fnmatch(rel, only))]
    for rel in changed[:300]:                    # bounded: an old store after a fresh clone reads 300 at most
        try:
            if rx.search((root / rel).read_bytes()[:1_000_000].decode("utf-8", "replace")):
                return False
        except OSError:
            pass
    return True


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
        if any(row["tool"] != "Read" for row in rows):        # files change between sessions: re-check, forget found
            files = [f for f in tree_files(path.parent.parent) if f[0] != ".claude/absent.jsonl"]   # not our own store
            rows = [row for row in rows if row["tool"] == "Read" or still_absent(row, path.parent.parent, files)]
        if not rows:
            return ""
        save(path, rows)
        lines = [f"  {row['date']}  {describe(row)}" for row in rows[-SHOWN:]]
        return ("[recall.absent: sessions here looked for these and did not find them. A lead, not a fact: one search "
                "shows whether it exists now.\n" + "\n".join(lines) + "]")
    if tool not in ("Glob", "Grep", "Read") or (tool == "Grep" and given.get("offset")):
        return ""
    ask = ask_of(tool, given)
    rows = [row for row in load(path) if {k: v for k, v in row.items() if k not in ("date", "at")} != ask]
    missing = ((event == "PostToolUseFailure" and tool == "Read" and "not exist" in str(told.get("error") or "").lower())
               or (event == "PostToolUse" and tool != "Read" and empty(tool, told.get("tool_response"))))
    if missing:
        rows.append({**ask, "date": time.strftime("%Y-%m-%d", time.localtime(now)), "at": int(now)})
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
    search("Glob", "**/conftest.py", {"filenames": [], "numFiles": 0})
    (root / "tests").mkdir()
    (root / "tests" / "conftest.py").write_text("import pytest\n", encoding="utf-8")   # made outside any search
    bad += ["a Glob whose file now exists was still told"] * ("conftest.py" in start())
    (root / "src").mkdir()
    (root / "src" / "cfg.py").write_text("def load_config():\n    pass\n", encoding="utf-8")
    bad += ["a Grep whose text was since written was still told"] * ("load_config" in start())
    search("Grep", "def never_here", {"mode": "content", "content": "", "numFiles": 0})
    bad += ["a Grep still absent was dropped"] * ("never_here" not in start())
    search("Grep", "def paged", {"mode": "content", "content": "", "numFiles": 0}, path="src", offset=5000)
    bad += ["a Grep paged past its last match was told as finding nothing"] * ("def paged" in start())
    import subprocess
    kept = Path(tempfile.mkdtemp())
    subprocess.run(["git", "init", "-q", "--template=", str(kept)], capture_output=True)
    for word in ("nowhere", "neither"):
        reply({"hook_event_name": "PostToolUse", "tool_name": "Grep", "tool_input": {"pattern": word}, "tool_response": {"filenames": [], "numFiles": 0}}, kept)
    dirty = subprocess.run(["git", "-C", str(kept), "status", "--porcelain", "-uall"], capture_output=True, text=True).stdout
    bad += [f"its own store dirtied the work tree: {dirty!r}"] * bool(dirty or not (kept / ".claude" / "absent.jsonl").is_file())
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
