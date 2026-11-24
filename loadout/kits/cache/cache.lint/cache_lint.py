"""Does anything a session is told at its start change from one start to the next? Exit 1 when something does.

    python cache_lint.py [<repo>] [--gap SECONDS]

Runs every SessionStart hook of the repo's settings three times, the way Claude Code would. The first run is
thrown away (a hook may build something once); the second and third, --gap seconds apart, must print the same
bytes. A hook whose text changes is named with its first changing line, and so is how many bytes of steady text
come after it: the prompt cache is a strict prefix, so those bytes are written again at every start instead of
read. A counter that moves slowly is steady for a second, so each run also keeps what every hook said
(.claude/cache-lint.last.json) and the next run names a hook that says something else than last time. That is
told, not failed: a map of the code changes when the code does. It runs the repo's own hooks and nothing else.
Standard library only.
"""

import json
import os
import subprocess
import sys
import time
from pathlib import Path


def start_hooks(repo: Path) -> list[str]:
    commands = []
    for name in ("settings.json", "settings.local.json"):
        path = repo / ".claude" / name
        settings = json.loads(path.read_text(encoding="utf-8-sig")) if path.is_file() else {}
        for group in settings.get("hooks", {}).get("SessionStart", []):
            commands += [hook["command"] for hook in group.get("hooks", []) if hook.get("type") == "command"]
    return commands


def said(repo: Path, command: str) -> str:
    payload = {"hook_event_name": "SessionStart", "session_id": "cache-lint", "cwd": repo.as_posix(), "source": "startup"}
    done = subprocess.run(command.replace("$CLAUDE_PROJECT_DIR", repo.as_posix()), shell=True, input=json.dumps(payload),
                          capture_output=True, text=True, cwd=repo, encoding="utf-8", errors="replace",
                          env=dict(os.environ, CLAUDE_PROJECT_DIR=repo.as_posix()))
    return done.stdout


def lint(repo: Path, gap: float = 1.1) -> list[dict]:
    commands = start_hooks(repo)
    for command in commands:
        said(repo, command)
    second = [said(repo, command) for command in commands]
    time.sleep(gap)
    third = [said(repo, command) for command in commands]
    out = []
    for i, command in enumerate(commands):
        pair = first_change(second[i], third[i]) if second[i] != third[i] else None
        after = sum(len(text.encode("utf-8")) for text, later in zip(second[i + 1:], third[i + 1:]) if text == later)
        out.append({"command": command, "bytes": len(second[i].encode("utf-8")), "changed": pair, "steady_after": after,
                    "text": third[i]})
    return out


def first_change(old: str, new: str) -> tuple[str, str]:
    return next(((a, b) for a, b in zip(old.splitlines() + [""], new.splitlines() + [""]) if a != b), ("(a shorter text)", "(a longer text)"))


def since_last(repo: Path, found: list[dict]) -> list[tuple[str, str, str]]:
    """Hooks steady now that said something else at the last lint; then this run is kept for the next."""
    kept = repo / ".claude" / "cache-lint.last.json"
    last = json.loads(kept.read_text(encoding="utf-8")) if kept.is_file() else {}
    moved = [(row["command"], *first_change(last[row["command"]], row["text"])) for row in found
             if not row["changed"] and last.get(row["command"], row["text"]) != row["text"]]
    kept.parent.mkdir(parents=True, exist_ok=True)
    kept.write_text(json.dumps({row["command"]: row["text"] for row in found}), encoding="utf-8")
    return moved


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("repo", nargs="?", type=Path, default=Path("."))
    ap.add_argument("--gap", type=float, default=1.1)
    a = ap.parse_args()
    found = lint(a.repo.resolve(), a.gap)
    for row in found:
        if row["changed"]:
            print(f"CHANGES: {row['command']}\n  one start: {row['changed'][0][:160]}\n  the next:  {row['changed'][1][:160]}\n"
                  f"  {row['steady_after']:,} bytes of steady text come after it")
        else:
            print(f"steady ({row['bytes']:,} bytes): {row['command']}")
    for command, old, new in since_last(a.repo.resolve(), found):
        print(f"SINCE THE LAST LINT: {command}\n  then: {old[:160]}\n  now:  {new[:160]}")
    changing = sum(bool(row["changed"]) for row in found)
    print(f"cache.lint: {len(found)} SessionStart hooks, {changing} whose text changes between starts")
    sys.exit(1 if changing else 0)
