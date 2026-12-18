"""Does anything a session is told at its start change from one start to the next? Exit 1 when something does.

    python cache_lint.py [<repo>] [--wait SECONDS] [--runs N]     (--gap is an old name for --wait)

Runs every SessionStart command hook of the repo's .claude/settings.json and settings.local.json the way Claude Code
would, each time as a new session (a new session_id, and a transcript_path that is a new empty file): once to settle
(a hook may build something once), then --runs times (2 unless given), --wait seconds apart (1.1 unless given). What
the compared runs print must be the same bytes. A hook whose text changes is named with its first changing line, and
so is how many bytes of steady text come after it: the prompt cache is a strict prefix, so those bytes are written
again at every start instead of read. A hook under a matcher is run as the first of startup, resume, clear and compact
that the matcher allows.

A hook that does not exit 0 in every run, or runs past 900 seconds, is not judged: it is counted apart, and its text
may move. Two notes are not faults: a hook whose settling run differed from the compared ones (one cache write after
a change of state), and a time or date that stood still (a date moves once a day; a time to the minute needs
--wait 61 to be caught moving).

A counter that moves slowly is steady for a second, so each run also keeps what every hook said
(.claude/cache-lint.last.json) and the next run names a hook that says something else than last time. That is
told, not failed: a map of the code changes when the code does. It runs the repo's own hooks and nothing else.
Standard library only.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import tempfile
import time
import uuid
from pathlib import Path

HERE_KIT = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE_KIT)] + [str(p / "kits") for p in HERE_KIT.parents if p.name == "loadout"][:1]   # hookkit beside it, or loadout/kits
import hookkit as kit  # noqa: E402

EVENT = "SessionStart"
SOURCES = ("startup", "resume", "clear", "compact")
TIMEOUT = 900                                       # seconds a hook may run, as Claude Code allows a command hook
CLOCK = re.compile(r"\b\d{1,2}:\d{2}(:\d{2})?\b|\b\d{4}-\d{2}-\d{2}\b")


def start_hooks(repo: Path) -> list[tuple[str, str]]:
    """[(command, the source to run it as)] for each command hook under SessionStart. Malformed parts are skipped."""
    commands = []
    for name in ("settings.json", "settings.local.json"):
        path = repo / ".claude" / name
        settings = json.loads(path.read_text(encoding="utf-8-sig")) if path.is_file() else {}
        hooks = kit.wired(repo, settings) if isinstance(settings, dict) else None
        groups = hooks.get(EVENT) if isinstance(hooks, dict) else None
        for group in groups if isinstance(groups, list) else []:
            if not isinstance(group, dict):
                continue
            source = source_for(group.get("matcher") or "")
            items = group.get("hooks")
            for hook in items if isinstance(items, list) else []:
                if not isinstance(hook, dict) or hook.get("type", "command") != "command" or source is None:
                    continue
                if isinstance(hook.get("command"), str) and hook["command"]:
                    commands.append((hook["command"], source))
    return commands


def source_for(matcher) -> str | None:
    """The first source the matcher allows (a regex on the source; empty or * allows all); None when it allows none."""
    if not isinstance(matcher, str):
        return None
    try:
        return next((s for s in SOURCES if not matcher or matcher == "*" or re.fullmatch(matcher, s)), None)
    except re.error:
        return None


def said(repo: Path, command: str, source: str, scratch: Path) -> tuple[int, str]:
    """(exit code, stdout) of one run as a new session. -1 when it timed out or could not start."""
    session = f"cache-lint-{uuid.uuid4().hex}"
    transcript = scratch / f"{session}.jsonl"
    transcript.write_text("", encoding="utf-8")
    payload = {"hook_event_name": EVENT, "session_id": session, "transcript_path": str(transcript),
               "cwd": repo.as_posix(), "source": source}
    text = command.replace("$CLAUDE_PROJECT_DIR", repo.as_posix())
    try:
        done = subprocess.run(text, shell=True, input=json.dumps(payload), capture_output=True, text=True, cwd=repo,
                              timeout=TIMEOUT, encoding="utf-8", errors="replace",
                              env=dict(os.environ, CLAUDE_PROJECT_DIR=repo.as_posix()))
    except (OSError, subprocess.TimeoutExpired):
        return -1, ""
    return done.returncode, done.stdout


def lint(repo: Path, wait: float = 1.1, runs: int = 2) -> list[dict]:
    """One row per start hook. A judged row has the changed pair (or None), the steady bytes after it, the text of
    the last run and notes; a row that is not judged has its exit codes."""
    commands = start_hooks(repo)
    with tempfile.TemporaryDirectory(prefix="cache-lint-") as tmp:
        scratch = Path(tmp)
        rounds = []
        for number in range(runs + 1):              # round 0 settles; the rounds after it are compared
            if number > 1:
                time.sleep(wait)
            rounds.append([said(repo, command, source, scratch) for command, source in commands])
    out = []
    for i, (command, source) in enumerate(commands):
        codes = sorted({rnd[i][0] for rnd in rounds})
        row = {"command": command, "source": source, "judged": codes == [0], "codes": codes, "bytes": 0,
               "changed": None, "steady_after": 0, "text": "", "notes": []}
        if row["judged"]:
            texts = [rnd[i][1] for rnd in rounds[1:]]
            first = texts[0]
            moved = next((text for text in texts[1:] if text != first), None)
            row.update(bytes=len(first.encode("utf-8")), text=texts[-1])
            if moved is not None:
                row["changed"] = first_change(first, moved)
            else:
                if rounds[0][i][1] != first:
                    row["notes"].append("its settling run differed from the compared runs: one cache write after a change of state")
                stamp = CLOCK.search(first)
                if stamp:
                    row["notes"].append(f"prints `{stamp.group(0)}`, which looks like a time or a date and stood still for {wait:g} s")
        out.append(row)
    for i, row in enumerate(out):
        row["steady_after"] = sum(later["bytes"] for later in out[i + 1:] if later["judged"] and not later["changed"])
    return out


def first_change(old: str, new: str) -> tuple[str, str]:
    return next(((a, b) for a, b in zip(old.splitlines() + [""], new.splitlines() + [""]) if a != b), ("(a shorter text)", "(a longer text)"))


def since_last(repo: Path, found: list[dict]) -> list[tuple[str, str, str]]:
    """Hooks steady now that said something else at the last lint; then this run is kept for the next. A hook that
    was not judged is neither compared nor kept."""
    kept = repo / ".claude" / "cache-lint.last.json"
    last = json.loads(kept.read_text(encoding="utf-8")) if kept.is_file() else {}
    judged = [row for row in found if row["judged"]]
    moved = [(row["command"], *first_change(last[row["command"]], row["text"])) for row in judged
             if not row["changed"] and last.get(row["command"], row["text"]) != row["text"]]
    kept.parent.mkdir(parents=True, exist_ok=True)
    kept.write_text(json.dumps({row["command"]: row["text"] for row in judged}), encoding="utf-8")
    return moved


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("repo", nargs="?", type=Path, default=Path("."))
    ap.add_argument("--wait", "--gap", dest="wait", type=float, default=1.1,
                    help="seconds between the compared starts (61 catches a time to the minute)")
    ap.add_argument("--runs", type=int, default=2, help="how many starts after the settling one are compared (at least 2)")
    a = ap.parse_args()
    if a.runs < 2:
        ap.error("--runs must be at least 2")
    repo = a.repo.resolve()
    found = lint(repo, a.wait, a.runs)
    for row in found:
        label = row["command"] + ("" if row["source"] == "startup" else f"  [run as {row['source']}]")
        if not row["judged"]:
            why = ", ".join("timed out or did not start" if code == -1 else f"exit {code}" for code in row["codes"])
            print(f"NOT JUDGED ({why}): {label}")
        elif row["changed"]:
            print(f"CHANGES: {label}\n  one start: {row['changed'][0][:160]}\n  the next:  {row['changed'][1][:160]}\n"
                  f"  {row['steady_after']:,} bytes of steady text come after it")
        else:
            print(f"steady ({row['bytes']:,} bytes): {label}")
        for note in row["notes"]:
            print(f"  note: {note}")
    for command, old, new in since_last(repo, found):
        print(f"SINCE THE LAST LINT: {command}\n  then: {old[:160]}\n  now:  {new[:160]}")
    changing = sum(bool(row["changed"]) for row in found)
    unjudged = sum(not row["judged"] for row in found)
    print(f"cache.lint: {len(found)} SessionStart hooks, {changing} whose text changes between starts"
          + (f"; {unjudged} not judged (did not exit 0)" if unjudged else ""))
    sys.exit(1 if changing else 0)
