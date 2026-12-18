"""compact.lossdiff: after a compaction, names the paths, ids and numbers the summary dropped from the transcript tail.

    PreCompact hook:                python -S -B .claude/hooks/compact_lossdiff.py --hook    saves the names
    SessionStart (matcher compact): python -S -B .claude/hooks/compact_lossdiff.py --hook    says the lost ones
    python compact_lossdiff.py --selftest

Card 243, bred from `compaction-loss-diff` x `compact.seal` (heterosis: the seal keeps a list but cannot say what the
summary dropped; the diff says what dropped but keeps nothing). PreCompact reads the last 200 lines of the transcript
and keeps, in the git folder, every path (a known extension), every id like ABC-42 or #123, and every number of 3 or
more digits. SessionStart after a compaction finds the compaction summary in the transcript (the entry marked
isCompactSummary) and names the kept items it does not contain, capped at 400 bytes. Silent when nothing is lost.
Floor (card): no false loss on a name still in the summary (0 in 100); not re-run here.
Carries hex hashes (7 to 40 hex characters with a digit and a letter) from compact.numbers (folded 2026-12-18); the
summary is searched as text, so `parser.py` is not lost when the summary says `src/parser.py`.
Cost every session: about 400 bytes after a compaction; two hook runs (PreCompact and SessionStart compact).
Measured: not measured. Standard library only; helpers in loadout/kits/hookkit.py.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

STATE, CAP, TAIL = "lossdiff.json", 400, 200
NAME = re.compile(r"(?<![\w/.-])(?:[\w.-]+/)*[\w.-]+\.(?:py|md|json|jsonl|txt|toml|yml|yaml|sh|js|ts|fzm)(?![\w/-])"
                  r"|\b[A-Z]{2,6}-\d+\b|#\d+\b|\b\d{3,}\b"
                  r"|\b(?=[0-9a-f]*\d)(?=[0-9a-f]*[a-f])[0-9a-f]{7,40}\b")


def tail_lines(path: str) -> list[str]:
    try:
        return Path(path).read_text(encoding="utf-8", errors="replace").splitlines()[-TAIL:]
    except OSError:
        return []


def kept_names(lines: list[str]) -> list[str]:
    return sorted({m.group(0) for line in lines for m in NAME.finditer(line)})


def summary_text(path: str) -> str:
    target, text = Path(path), ""
    for line in target.read_text(encoding="utf-8", errors="replace").splitlines() if target.is_file() else []:
        try:
            row = json.loads(line)
        except ValueError:
            continue
        if isinstance(row, dict) and row.get("isCompactSummary"):
            text = line
    return text


def lost_line(names: list[str]) -> str:
    shown, size = [], 0
    for name in names:
        if size + len(name) + 2 > CAP - 120:
            break
        shown.append(name)
        size += len(name) + 2
    more = f" (+{len(names) - len(shown)} more)" if len(shown) < len(names) else ""
    return "[compact.lossdiff: named before the compaction, not in the summary: " + ", ".join(shown) + more + "]"


def reply(ev: dict) -> dict | None:
    top, event = kit.root(ev), ev.get("hook_event_name")
    if event == "PreCompact":
        kit.save(top, STATE, {"names": kept_names(tail_lines(str(ev.get("transcript_path") or "")))})
        return None
    if event != "SessionStart" or ev.get("source") != "compact":
        return None
    saved = kit.load(top, STATE, {}).get("names") or []
    kit.save(top, STATE, {})
    summary = summary_text(str(ev.get("transcript_path") or ""))
    lost = [name for name in saved if name not in summary]
    return kit.context("SessionStart", lost_line(lost)) if lost and summary else None


def selftest() -> int:
    top = kit.sandbox()
    transcript = top / "t.jsonl"
    before = '{"text": "edit src/app.py; ticket QX-117; limit 4096 bytes"}'
    transcript.write_text(before + "\n", encoding="utf-8")
    ev = lambda name, **more: {"hook_event_name": name, "cwd": str(top), "transcript_path": str(transcript), **more}  # noqa: E731
    bad = []
    bad += ["PreCompact spoke"] * (reply(ev("PreCompact")) is not None)
    transcript.write_text(before + '\n{"isCompactSummary": true, "text": "Worked on src/app.py. Limit 4096 kept."}\n',
                          encoding="utf-8")
    got = reply(ev("SessionStart", source="compact")) or {}
    said = got.get("hookSpecificOutput", {}).get("additionalContext", "")
    bad += ["the dropped ticket was not named"] * ("QX-117" not in said)
    bad += ["a name the summary kept was named as lost"] * ("src/app.py" in said or "4096" in said)
    bad += ["a start that is not a compaction spoke"] * (reply(ev("SessionStart", source="startup")) is not None)
    reply(ev("PreCompact"))
    transcript.write_text(before + '\n{"isCompactSummary": true, "text": "src/app.py, QX-117, 4096."}\n',
                          encoding="utf-8")
    bad += ["nothing lost, yet the hook spoke"] * (reply(ev("SessionStart", source="compact")) is not None)
    transcript.write_text('{"text": "fix parser.py, commit abc1234f, sha 0123456789abcdef0123456789abcdef01234567, word defaced"}\n',
                          encoding="utf-8")
    reply(ev("PreCompact"))
    transcript.write_text(transcript.read_text(encoding="utf-8") + '{"isCompactSummary": true, "text": "Fixed src/parser.py."}\n',
                          encoding="utf-8")
    said = ((reply(ev("SessionStart", source="compact")) or {}).get("hookSpecificOutput") or {}).get("additionalContext", "")
    bad += ["a hex hash the summary lost was not named (from compact.numbers)"] * ("abc1234f" not in said or "0123456789abcdef" not in said)
    bad += ["parser.py was flagged lost when the summary says src/parser.py"] * ("parser.py" in said)
    bad += ["a plain word of hex letters was named as a hash"] * ("defaced" in said)
    return kit.report("COMPACT LOSSDIFF", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
