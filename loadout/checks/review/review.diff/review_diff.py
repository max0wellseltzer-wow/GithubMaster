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
sys.path[:0] = [str(HERE)] + [str(p / "kits") for p in HERE.parents if p.name == "loadout"][:1]
import hookkit as kit  # noqa: E402

MIN_LINES = 20
STATE = "ghm-review-diff.json"
REVIEW = re.compile(r"\breview", re.I)
SKIP = (".json", ".jsonl", ".canvas", ".lock", ".csv")   # data and generated files: not counted
HELPERS = ("Agent", "Task")
# A shell command that writes a file: a redirect into a path (not /dev/null, not a 2>&1), tee, sed -i, perl -pi,
# or Python's write_text / open(..., "w"). Sessions write code this way too (seen 2026-11-30 in a live run).
SHELL_WRITE = re.compile(r"(?<![0-9&])>>?\s*(?!/dev/null|&)[\"']?[\w./~-]+|\btee\b|\bsed\s+-i|\bperl\s+-pi|"
                         r"\.write_(?:text|bytes)\(|\bopen\([^)]*,\s*[\"'][wa]", re.M)
HEREDOC = re.compile(r"<<-?\s*[\"']?(\w+)[\"']?[^\n]*\n(.*?)\n\s*\1\s*$", re.S | re.M)


def written(name: str, ask: dict) -> tuple:
    """(lines written, file) of one edit tool call; (0, "") for anything else."""
    if name == "Edit":
        text = str(ask.get("new_string") or "")
    elif name == "Write":
        text = str(ask.get("content") or "")
    elif name == "MultiEdit":
        text = "\n".join(str(e.get("new_string") or "") for e in ask.get("edits") or [] if isinstance(e, dict))
    elif name == "NotebookEdit":
        text = str(ask.get("new_source") or "")
    elif name == "Bash":
        command = str(ask.get("command") or "")
        if not SHELL_WRITE.search(command):
            return 0, ""
        bodies = [body for _, body in HEREDOC.findall(command)]
        return (sum(b.count("\n") + 1 for b in bodies) if bodies else 1), "(shell)"
    else:
        return 0, ""
    return text.count("\n") + 1, str(ask.get("file_path") or ask.get("notebook_path") or "")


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
            got, path = written(str(name), ask if isinstance(ask, dict) else {})
            if got and not path.lower().endswith(SKIP):
                count, last = count + got, n
                files.add(path)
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
    cases = {"small edit": ([edit(3), say], False),
             "big edit": ([edit(30), say], True),
             "two files add up": ([edit(10), write(12), say], True),
             "reviewed after": ([edit(30), agent("Review this diff: git diff"), say], False),
             "edited after review": ([edit(30), agent("review git diff"), write(25), say], True),
             "helper not a review": ([edit(30), agent("count the files in src"), say], True),
             "helper about a diff, no review": ([edit(30), agent("explain the diff format"), say], True),
             "data file only": ([row({"type": "tool_use", "name": "Write",
                                      "input": {"file_path": "m.json", "content": "{}\n" * 40}}), say], False),
             "no edits": ([say], False),
             "heredoc write": ([row({"type": "tool_use", "name": "Bash", "input": {"command":
                                "cat >> shop/cart.py <<'EOF'\n" + "x = 1\n" * 25 + "EOF"}}), say], True),
             "reading shell only": ([row({"type": "tool_use", "name": "Bash", "input": {"command":
                                     "cat a.py 2>&1 | head -50 > /dev/null; pytest -q"}}), say], False)}
    for i, (name, (lines, blocked)) in enumerate(cases.items()):
        path = top / f"t{i}.jsonl"
        path.write_text("\n".join(lines), encoding="utf-8")
        ev = {"transcript_path": str(path), "cwd": str(top)}
        got = reply(ev)
        bad += [f"{name}: blocked={got is not None}"] * ((got is not None) != blocked)
        bad += [f"{name}: blocked twice in a row"] * (reply({**ev, "stop_hook_active": True}) is not None)
        bad += [f"{name}: asked again about the same edits"] * (reply(ev) is not None)
    bad += ["no transcript spoke"] * (reply({}) is not None)
    return kit.report("REVIEW.DIFF", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
