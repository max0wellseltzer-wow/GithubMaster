"""reads.since: a re-read of a file this session already read gets only what changed since, as a diff.

    PreToolUse hook, matcher Read:  python -S -B .claude/hooks/reads_since.py --hook
    python -S -B .claude/hooks/reads_since.py --selftest

The last text read of each path is kept in scratch/reads/<digest of the path>.json in the git folder, never tracked.
The first read of a path passes whole and is silent. A re-read of the same text is refused with one line saying it is
unchanged. A re-read of changed text is refused with a unified diff (3 lines of context) in place of the file; the new
text is kept for the next read. Reads with offset or limit always pass. The refusal is what the session is shown.
Why: card 223 of breed batch 03, bred from reads.once (says only 'seen') x trim.diff (diffs for shell output): the
child answers a re-read of a changed file with just the changed lines. Parents: reads.once, trim.diff.
Cost every session: one hook run per Read and one copy of each file read (in the git folder). Measured: not measured.
The card's floor (applying the diff rebuilds the file exactly) is not checked here.
"""

from __future__ import annotations

import difflib
import hashlib
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
KITS = next((p for p in HERE.parents if p.name == "kits"), HERE)
sys.path[:0] = [str(HERE), str(KITS)]          # beside it, or in the source tree
import hookkit as kit  # noqa: E402


def reads_since_decide(last: str | None, path: str, text: str) -> tuple:
    """(text to keep, refusal text or None). None for last means the path was never read."""
    if last is None:
        return text, None
    if last == text:
        return text, f"[reads.since: {Path(path).name} is unchanged since your last read.]"
    diff = difflib.unified_diff(last.splitlines(keepends=True), text.splitlines(keepends=True),
                                fromfile=f"{path} (last read)", tofile=f"{path} (now)", n=3)
    return text, "[reads.since: changed since your last read; only the change follows.]\n" + "".join(diff)


def reply(ev: dict):
    ask = ev.get("tool_input") or {}
    path = Path(str(ask.get("file_path") or "")) if isinstance(ask, dict) else Path("")
    if ev.get("tool_name") != "Read" or ask.get("offset") or ask.get("limit") or not path.is_file():
        return None
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return None
    top = kit.root(ev)
    key = hashlib.sha1(str(path.resolve()).encode("utf-8")).hexdigest()[:16]
    stored = kit.load(top, f"scratch/reads/{key}.json", {})
    keep, note = reads_since_decide(stored.get("text"), str(path.resolve()), text)
    kit.save(top, f"scratch/reads/{key}.json", {"path": str(path.resolve()), "text": keep})
    return kit.deny(note) if note else None


def selftest() -> int:
    bad = []
    first, note = reads_since_decide(None, "/repo/a.py", "one\ntwo\n")
    bad += ["the first read of a path was refused"] * (note is not None or first != "one\ntwo\n")
    _, note = reads_since_decide("one\ntwo\n", "/repo/a.py", "one\ntwo\n")
    bad += ["an unchanged re-read did not say so in one line"] * (note is None or "\n" in note or "unchanged" not in note)
    _, note = reads_since_decide("one\ntwo\nthree\n", "/repo/a.py", "one\n2 two\nthree\n")
    bad += ["a changed re-read gave no diff of the changed line"] * (note is None or "-two" not in note or "+2 two" not in note)
    bad += ["the diff has no hunk header"] * (note is None or "@@" not in note)
    for item in bad:
        print("  " + item)
    print("reads.since FAILED" if bad else "reads.since OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    kit.run(reply)
