"""sleep.fold: a night job that copies marked decision lines and quoted words from the transcript into a night ledger.

    python -S -B .claude/hooks/sleep_fold.py [transcript.jsonl]    the job sleep.runner runs (GHM_TRANSCRIPT when no argument)
    python sleep_fold.py --selftest

A line of a message is kept when it starts with `decide:`, `decision:` or `decided:` (a user's or the assistant's), or,
in a user message, with `quote:` (Max's words to keep). No model: a line either has the mark or it has not.
Each kept line is appended to <git folder>/ghm-night/ledger.txt as `DATE COMMIT | decision|quote | text`, the text exactly as
written after the mark (trimmed, nothing else changed), so every text exists word for word in the transcript. A line
already in the ledger is not added twice. Silent (no file written) with no transcript or nothing marked.
"""

from __future__ import annotations

import datetime
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

DECISION, QUOTE = ("decide:", "decision:", "decided:"), ("quote:",)


def lines(transcript: Path):
    """(role, line) for each text line of each user and assistant message."""
    for raw in transcript.read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            msg = json.loads(raw).get("message") or {}
            body = msg.get("content")
        except (ValueError, AttributeError):
            continue
        parts = [body] if isinstance(body, str) else [b.get("text", "") for b in body or [] if isinstance(b, dict) and b.get("type") == "text"]
        for text in parts:
            for line in str(text).splitlines():
                yield msg.get("role"), line.strip()


def night(top: Path, transcript: str) -> int:
    """Lines added to the ledger."""
    path = Path(transcript) if transcript else None
    if not path or not path.is_file():
        return 0
    found = []
    for role, line in lines(path):
        low = line.lower()
        kind = "decision" if low.startswith(DECISION) else "quote" if role == "user" and low.startswith(QUOTE) else ""
        text = line.split(":", 1)[1].strip() if kind else ""
        if text:
            found.append((kind, text))
    ledger = kit.home(top) / "ghm-night" / "ledger.txt"
    have = set(ledger.read_text(encoding="utf-8").splitlines()) if ledger.is_file() else set()
    stamp = f"{datetime.date.today().isoformat()} {kit.git(top, 'rev-parse', '--short', 'HEAD').strip() or 'none'}"
    new = [row for row in dict.fromkeys(f"{stamp} | {kind} | {text}" for kind, text in found) if row not in have]
    if new:
        ledger.parent.mkdir(parents=True, exist_ok=True)
        with ledger.open("a", encoding="utf-8") as out:
            out.write("\n".join(new) + "\n")
    return len(new)


def selftest() -> int:
    import tempfile
    top = kit.sandbox()
    say = lambda role, text: json.dumps({"type": role, "message": {"role": role, "content": text}})
    tr = Path(tempfile.mkdtemp()) / "t.jsonl"
    tr.write_text("\n".join([
        say("user", "hello there\nDecide: use sqlite for the index\nquote: Record your tests well"),
        say("assistant", [{"type": "text", "text": "ok\nDECISION: skip the cache"}, {"type": "tool_use", "name": "x"}]),
        say("assistant", "quote: not Max, not kept"), "not json", say("user", "decide:   "),
    ]), encoding="utf-8")
    ledger = kit.home(top) / "ghm-night" / "ledger.txt"
    bad = ["wrote with no transcript"] * (night(top, "") or night(top, "/no/such") or ledger.exists())
    raw = tr.read_text(encoding="utf-8")
    added = night(top, str(tr))
    rows = ledger.read_text(encoding="utf-8").splitlines() if ledger.is_file() else []
    bad += [f"rows wrong: {rows}"] * (added != 3 or len(rows) != 3 or [r.split(" | ")[1] for r in rows] != ["decision", "quote", "decision"])
    bad += ["text not word for word"] * any(r.split(" | ", 2)[2] not in raw for r in rows)
    bad += ["no commit on the row"] * (not rows or rows[0].split()[1] in ("none", "|"))
    bad += ["added twice"] * (night(top, str(tr)) != 0)
    return kit.report("sleep.fold", bad)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    n = night(kit.root({"cwd": os.getcwd()}), sys.argv[1] if len(sys.argv) > 1 else os.environ.get("GHM_TRANSCRIPT", ""))
    print(f"sleep.fold: {n} lines added")
