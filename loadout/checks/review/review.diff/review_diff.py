"""Stop hook: a session that changed enough lines since its last independent review is sent back once to get one.

    Stop hook:  python -S -B .claude/hooks/review_diff.py
    python review_diff.py --selftest

Quality 40, idea Q2 (workshop/bench/speed-waves.md, Max 2026-11-30: spend usage to buy quality). The session that
wrote a change is the worst judge of it: it reads what it meant, not what it wrote. A fresh helper that sees only
the diff reads what is there.

Reads the transcript (the event's transcript_path, JSONL). Counts the lines written by Edit/MultiEdit/Write/
NotebookEdit tool calls, and by shell commands that write files (a redirect, tee, sed -i; a heredoc counts its
lines, any other write 1), after the last review: an Agent (or Task) tool call whose prompt or description holds the word
"review" (a helper asked only about "the diff" is not a review). Lines written to data and generated files (SKIP:
.json, .jsonl, .canvas, .lock, .csv) are not counted. At MIN_LINES or more, the stop is blocked once with the steps of a review. Silent when the event says
stop_hook_active, when the same edits were already asked about (state: ghm-review-diff.json in the git folder), or
when the transcript cannot be read.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)]
if not (HERE / "hookkit.py").is_file() and HERE.parent.name != ".claude":      # beside decides; in GithubMaster the kit's folder, after the standard library
    sys.path += [str(p / "kits") for p in HERE.parents if p.name == "loadout"][:1]
import hookkit as kit  # noqa: E402

MIN_LINES = 80       # was 20 until 2027-01-01: 28 of 65 real asks were for less than 80 lines
STATE = "ghm-review-diff.json"
REVIEW = re.compile(r"\breview", re.I)
SKIP = (".json", ".jsonl", ".canvas", ".lock", ".csv")   # data and generated files: not counted
HELPERS = ("Agent", "Task")



def written(name: str, ask: dict) -> tuple:
    """(lines written, files) of one tool call; (0, []) for anything that writes nothing (kit.writes, kit.lines)."""
    files = kit.writes(name, ask)
    return (kit.lines(name, ask), files) if files else (0, [])


def scan(lines: list) -> tuple:
    """(lines written since the last review, files they touched, position of the last edit)."""
    count, files, last = 0, set(), -1
    for n, line in enumerate(lines):
        try:
            msg = json.loads(line).get("message") or {}
        except (ValueError, AttributeError):
            continue
        parts = msg.get("content") if msg.get("role") == "assistant" else None
        for part in parts if isinstance(parts, list) else []:
            if not isinstance(part, dict) or part.get("type") != "tool_use":
                continue
            name, ask = part.get("name"), part.get("input") or {}
            if name in HELPERS and REVIEW.search(str(ask.get("prompt") or "") + str(ask.get("description") or "")):
                count, files = 0, set()
                continue
            got, paths = written(str(name), ask if isinstance(ask, dict) else {})
            paths = [path for path in paths if not path.lower().endswith(SKIP)]
            if got and paths:
                count, last = count + got, n
                files.update(paths)
    return count, files, last


def reply(ev: dict) -> dict | None:
    if ev.get("stop_hook_active"):
        return None
    try:
        lines = Path(str(ev.get("transcript_path"))).read_text(encoding="utf-8").splitlines()
    except OSError:
        return None
    count, files, last = scan(lines)
    if count < MIN_LINES:
        return None
    top = kit.root(ev)
    seen = kit.load(top, STATE)
    mark = f"{ev.get('transcript_path')}:{last}"
    if seen.get("asked") == mark:
        return None
    kit.save(top, STATE, {"asked": mark})
    return kit.block(
        f"[review.diff] You wrote {count} lines in {len(files)} file(s) since the last independent review. Before "
        "ending: 1. start a fresh read-only helper (apex-reader) with a prompt that holds the word review, the user's "
        "ask in one line, and the command that shows the change (`git diff`, or `git show <commit>` if committed). "
        "2. Ask it for bugs, missed parts of the ask, and claims the diff does not back, each with file:line. "
        "3. Fix what it finds that is real, and say what it found. Asked once per set of edits.")


def selftest() -> int:
    top, bad = kit.sandbox(), []

    def row(*parts: dict) -> str:
        return json.dumps({"type": "assistant", "message": {"role": "assistant", "content": list(parts)}})

    edit = lambda k: row({"type": "tool_use", "name": "Edit", "input": {"file_path": "a.py", "new_string": "x\n" * k}})  # noqa: E731
    write = lambda k: row({"type": "tool_use", "name": "Write", "input": {"file_path": "b.py", "content": "y\n" * k}})  # noqa: E731
    agent = lambda p: row({"type": "tool_use", "name": "Agent", "input": {"prompt": p}})  # noqa: E731
    say = row({"type": "text", "text": "Done."})
    cases = {"small edit": ([edit(70), say], False),
             "big edit": ([edit(80), say], True),
             "just under the mark": ([write(78), say], False),
             "just at the mark": ([write(79), say], True),
             "two files add up": ([edit(40), write(40), say], True),
             "reviewed after": ([edit(90), agent("Review this diff: git diff"), say], False),
             "edited after review": ([edit(90), agent("review git diff"), write(85), say], True),
             "helper not a review": ([edit(90), agent("count the files in src"), say], True),
             "helper about a diff, no review": ([edit(90), agent("explain the diff format"), say], True),
             "data file only": ([row({"type": "tool_use", "name": "Write",
                                      "input": {"file_path": "m.json", "content": "{}\n" * 140}}), say], False),
             "no edits": ([say], False),
             "heredoc write": ([row({"type": "tool_use", "name": "Bash", "input": {"command":
                                "cat >> shop/cart.py <<'EOF'\n" + "x = 1\n" * 85 + "EOF"}}), say], True),
             "reading shell only": ([row({"type": "tool_use", "name": "Bash", "input": {"command":
                                     "cat a.py 2>&1 | head -50 > /dev/null; pytest -q"}}), say], False)}
    for i, (name, (lines, blocked)) in enumerate(cases.items()):
        path = top / f"t{i}.jsonl"
        path.write_text("\n".join(lines), encoding="utf-8")
        ev = {"transcript_path": str(path), "cwd": str(top)}
        # asked first: after a block the same edits are not asked about again, which would hide a second block in a row
        bad += [f"{name}: blocked twice in a row"] * (reply({**ev, "stop_hook_active": True}) is not None)
        got = reply(ev)
        bad += [f"{name}: blocked={got is not None}"] * ((got is not None) != blocked)
        bad += [f"{name}: asked again about the same edits"] * (reply(ev) is not None)
    bad += ["no transcript spoke"] * (reply({}) is not None)
    return kit.report("REVIEW.DIFF", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
