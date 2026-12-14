"""cache.resetlog: Logs the bytes of the start set before and after each compaction, to show what a compaction cost the cache.

    PreCompact hook:                 python -S -B .claude/hooks/cache_resetlog.py --hook    stores the start set's bytes
    SessionStart hook, source compact: same command, --hook   appends `before<TAB>after<TAB>time` to compact.tsv
    python cache_resetlog.py --selftest

The start set is what a session loads at its start: CLAUDE.md and CLAUDE.local.md at the repo's root, .claude/rules/*.md,
.claude/settings.json and .mcp.json. Its bytes are the sum of the file sizes; a missing file is 0. The log and the stored
number are in the git folder through hookkit (never tracked). Silent: nothing is said to the session. A compaction with no
PreCompact before it (the hook was not installed then) writes no row, rather than a wrong one.
Why: card 152 (bred from `cache.price` x `compact.probe`, crossover): price estimates a break; this child records the real
cost of each compaction as prefix bytes before and after. Card kill test: dies if the logged figure is more than 10 percent
off the usage record on 5 compactions. Not measured yet.
Cost every session: 0 at start; two hook runs a compaction; logs only. Stdlib only. Measured: not measured.
"""

from __future__ import annotations

import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

STATE = "cache-resetlog.json"
LOG = "compact.tsv"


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
    path = kit.home(top) / LOG
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as log:
        log.write(f"{before}\t{weight(top)}\t{int(time.time())}\n")
    kit.save(top, STATE, {})
    return None


def selftest() -> int:
    top = kit.sandbox()
    bad = []
    (top / "CLAUDE.md").write_text("x" * 100, encoding="utf-8")
    base = {"hook_event_name": "PreCompact", "cwd": str(top)}
    reply(base)
    (top / "CLAUDE.md").write_text("x" * 150, encoding="utf-8")
    reply({"hook_event_name": "SessionStart", "source": "startup", "cwd": str(top)})
    bad += ["a startup wrote a compaction row"] * (kit.home(top).joinpath(LOG).exists())
    reply({"hook_event_name": "SessionStart", "source": "compact", "cwd": str(top)})
    rows = kit.home(top).joinpath(LOG).read_text(encoding="utf-8").splitlines() if kit.home(top).joinpath(LOG).exists() else []
    bad += [f"row was {rows}, want 100 before and 150 after"] * (not rows or rows[0].split("\t")[:2] != ["100", "150"])
    reply({"hook_event_name": "SessionStart", "source": "compact", "cwd": str(top)})
    bad += ["a compaction with no PreCompact before it wrote a row"] * (
        len(kit.home(top).joinpath(LOG).read_text(encoding="utf-8").splitlines()) != 1)
    return kit.report("cache.resetlog", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
