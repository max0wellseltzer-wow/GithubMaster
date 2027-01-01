"""Hook for tests.autotest and tests.prefetch, installed as .claude/hooks/tests_hook.py. Standard library only.

    --edit     PostToolUse Edit|Write|MultiEdit: after a .py file is edited, run the repo's tests and hand the
               session a short result, so it needs no separate turn to run them.
    --start    SessionStart: if tests fail when a session starts (or after /clear), hand it the failing lines and
               the repo files those tests import, so it reads those first instead of exploring. Silent when all
               pass, on resume and after a compaction.

Tests run as `python -m pytest -q --tb=line -p no:cacheprovider` in the repo, only when it has a tests/ folder
and pytest is installed. Every run is capped (GHM_TESTS_SECONDS, default 60); a run past it says so, once, and
nothing else. Output is cut to the failing lines and the summary (at most 1,500 characters). Failures the session was
told of already are not told again word for word: "the same 1 failing as before" and the summary (a trial session,
2026-12-28, was handed one old failure ten times, 211 bytes each).
"""

from __future__ import annotations

import importlib.util
import json
import os
import re
import subprocess
import sys
from pathlib import Path

LIMIT = 1500


def root() -> Path:
    return Path(os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd()).resolve()


def pytest(repo: Path) -> tuple[str, bool] | None:
    """(cut output, all passed), or None when there is nothing to run."""
    if not (repo / "tests").is_dir() or importlib.util.find_spec("pytest") is None:
        return None
    seconds = int(os.environ.get("GHM_TESTS_SECONDS") or 60)
    try:
        done = subprocess.run([sys.executable, "-B", "-m", "pytest", "-q", "--tb=line", "-p", "no:cacheprovider"],
                              cwd=repo, capture_output=True, text=True, encoding="utf-8", errors="replace",
                              timeout=seconds)
    except subprocess.TimeoutExpired:
        return f"the tests ran past {seconds} seconds and were stopped (GHM_TESTS_SECONDS)", False
    lines = [line for line in done.stdout.splitlines() if line.strip()]
    keep = [line for line in lines[:-1] if line.startswith(("FAILED", "ERROR", "E ")) or re.search(r"\.py:\d+: ", line)]
    return " | ".join(keep[:12] + lines[-1:])[:LIMIT], done.returncode == 0


def news(repo: Path, event: dict, out: str) -> str:
    """`out`, or only its summary when this session was already told of exactly these failures. Kept in the git folder."""
    failing, page = [part.partition(" - ")[0] for part in out.split(" | ")[:-1] if part.startswith(("FAILED", "ERROR"))], repo / ".git" / "ghm-autotest.json"
    why = [part for part in out.split(" | ") if part.startswith("E ")]
    told = [str(event.get("session_id") or ""), failing, why]
    try:
        before = json.loads(page.read_text(encoding="utf-8")) if page.is_file() else None
        if page.parent.is_dir() and before != told:
            page.write_text(json.dumps(told), encoding="utf-8")
    except (OSError, ValueError):
        return out
    return f"the same {len(failing)} failing as before; {out.split(' | ')[-1]}" if failing and before == told else out


def reached(repo: Path, out: str) -> list[str]:
    """Repo files the failing test files import, and what those import (relative imports one level down)."""
    tests = {m for m in re.findall(r"([\w./\\-]*tests[\w./\\-]*\.py)", out)} or {
        str(p) for p in (repo / "tests").glob("test_*.py")}
    found: list[str] = []
    todo = [(repo / t if not Path(t).is_absolute() else Path(t)) for t in sorted(tests)]
    for path in todo:              # grows while it is walked: what an imported file imports is read too
        if len(found) >= 20:
            break
        try:
            text = path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        names = re.findall(r"^\s*from\s+([\w.]+)\s+import\s+([\w, ]+)", text, re.M)
        names += [(n, "") for n in re.findall(r"^\s*import\s+([\w.]+)", text, re.M)]
        for module, items in names:
            base = path.parent if module.startswith(".") else repo
            dotted = module.lstrip(".").replace(".", "/")
            options = [base / f"{dotted}.py", base / dotted / "__init__.py"]
            options += [base / dotted / f"{item.strip()}.py" for item in items.split(",") if item.strip()]
            for option in options:
                if option.is_file() and repo in option.resolve().parents:
                    rel = option.resolve().relative_to(repo).as_posix()
                    if rel not in found and "tests/" not in rel:
                        found.append(rel)
                        todo.append(option)
    return found[:20]


def say(event: str, text: str) -> None:
    print(json.dumps({"hookSpecificOutput": {"hookEventName": event, "additionalContext": text}}))


def main() -> int:
    try:
        event = json.load(sys.stdin)
    except ValueError:
        event = {}
    event = event if isinstance(event, dict) else {}
    repo = root()
    if "--edit" in sys.argv:
        edited = str((event.get("tool_input") or {}).get("file_path") or "")
        if not edited.endswith(".py"):
            return 0
        result = pytest(repo)
        if result:
            say("PostToolUse", f"autotest after this edit (`python -m pytest -q`): {news(repo, event, result[0])}")
    elif "--start" in sys.argv:
        if event.get("source") in ("resume", "compact"):
            (repo / ".git" / "ghm-autotest.json").unlink(missing_ok=True) if (repo / ".git").is_dir() else None      # what it was told may be summed away
            return 0
        result = pytest(repo)
        if result and not result[1]:
            news(repo, event, result[0])
            files = reached(repo, result[0])
            say("SessionStart", f"Failing tests at session start (`python -m pytest -q --tb=line`): {result[0]}"
                + (f"\nRepo code those tests import (read these first): {', '.join(files)}" if files else ""))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as error:      # a hook that breaks must never stop a session
        print(f"tests_hook: {type(error).__name__}: {error}", file=sys.stderr)
        sys.exit(0)
