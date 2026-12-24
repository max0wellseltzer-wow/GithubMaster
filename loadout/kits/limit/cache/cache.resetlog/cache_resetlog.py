"""cache.resetlog: tells the owner when the start set changed across a compaction, so its cached copy was written again.

    PreCompact hook:                 python -S -B .claude/hooks/cache_resetlog.py --hook    stores the start set's bytes
    SessionStart hook, source compact: same command, --hook   says the bytes before and after, when they differ
    python cache_resetlog.py --selftest

The start set is what a session loads at its start: CLAUDE.md and CLAUDE.local.md at the repo's root, .claude/rules/*.md,
.claude/settings.json and .mcp.json. Its bytes are the sum of the file sizes; a missing file is 0. The stored number is
in the git folder through hookkit (never tracked). The one line is shown to the owner (systemMessage), never to the model.
Unchanged, or a compaction with no PreCompact before it (the hook was not installed then): nothing is said.
Why: card 152 (bred from `cache.price` x `compact.probe`, crossover): price estimates a break; this child says when
one happened. Until 2026-12-23 it logged every compaction to compact.tsv, which nothing read (metabolismGHM). Card kill test:
dies if the figure is more than 10 percent off the usage record on 5 compactions. Not measured yet.
Cost every session: 0 at start; two hook runs a compaction, 0 tokens. Stdlib only. Measured: not measured.
"""

from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

STATE = "cache-resetlog.json"


def start_set(top: Path) -> list:
    found = [top / "CLAUDE.md", top / "CLAUDE.local.md", top / ".claude" / "settings.json", top / ".mcp.json"]
    rules = top / ".claude" / "rules"
    found += sorted(rules.glob("*.md")) if rules.is_dir() else []
    return found


def weight(top: Path) -> int:
    return sum(path.stat().st_size for path in start_set(top) if path.is_file())


def reply(ev: dict) -> dict | None:
    top = kit.root(ev)
    if ev.get("hook_event_name") == "PreCompact":
        kit.save(top, STATE, {"before": weight(top)})
        return None
    if ev.get("hook_event_name") != "SessionStart" or ev.get("source") != "compact":
        return None
    before = kit.load(top, STATE, {}).get("before")
    if before is None:
        return None
    kit.save(top, STATE, {})
    after = weight(top)
    return {"systemMessage": f"[cache.resetlog] the files read at every start changed across this compaction: {before:,} bytes before, "
                             f"{after:,} after, so their cached copy was written again"} if after != before else None


def selftest() -> int:
    top = kit.sandbox()
    bad = []
    (top / "CLAUDE.md").write_text("x" * 100, encoding="utf-8")
    base = {"hook_event_name": "PreCompact", "cwd": str(top)}
    reply(base)
    (top / "CLAUDE.md").write_text("x" * 150, encoding="utf-8")
    bad += ["a startup was answered"] * (reply({"hook_event_name": "SessionStart", "source": "startup", "cwd": str(top)}) is not None)
    back = {"hook_event_name": "SessionStart", "source": "compact", "cwd": str(top)}
    said = (reply(back) or {}).get("systemMessage", "")
    bad += [f"said {said!r}, want 100 before and 150 after"] * ("100 bytes before, 150 after" not in said)
    bad += ["a compaction with no PreCompact before it was answered"] * (reply(back) is not None)
    reply(base)
    bad += ["an unchanged start set was told"] * (reply(back) is not None)
    return kit.report("cache.resetlog", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
