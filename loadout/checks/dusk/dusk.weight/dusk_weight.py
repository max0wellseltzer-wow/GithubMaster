"""dusk.weight: records how many bytes the start loads each session; speaks only when that grows over a week.

Card 266, bred from budget.startgate x graveyard-open-item-idle-days (heterosis: the gate measures start bytes once,
the idle-days half measures change over days; the child shows the start load growing).

    SessionEnd hook:    python -S -B .claude/hooks/dusk_weight.py --hook    appends "date,bytes" to scratch/dusk/weight.csv
    SessionStart hook:  python -S -B .claude/hooks/dusk_weight.py --hook    one line only if growth exceeds 10% over 7 sessions
    python dusk_weight.py --selftest

Bytes counted: CLAUDE.md and .claude/CLAUDE.md, the files this build knows the start reads. Other start loads (memory
index, other hooks' start text) are NOT counted, so the sum does not yet match budget.startgate within 1 percent.
The csv lives in the git folder, never tracked. Stdlib only.
Cost every session: 0 normally; about 90 bytes on growth.
Measured: not measured. Dies if growth never exceeds 10 percent in a month, so it never speaks.
"""

from __future__ import annotations

import datetime
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p / "kits") for p in HERE.parents if p.name == "loadout"][:1]
import hookkit as kit  # noqa: E402

LOADED = ("CLAUDE.md", ".claude/CLAUDE.md")
GROWTH, WINDOW = 0.10, 7


def weight_where(top: Path) -> Path:
    return kit.home(top) / "scratch" / "dusk" / "weight.csv"


def weight_start_bytes(top: Path) -> int:
    return sum((top / name).stat().st_size for name in LOADED if (top / name).is_file())


def recorded(top: Path) -> list:
    """(date, bytes) rows, oldest first; [] when there is no file."""
    try:
        lines = weight_where(top).read_text(encoding="utf-8").splitlines()
    except OSError:
        return []
    rows = [line.split(",") for line in lines]
    return [(r[0], int(r[1])) for r in rows if len(r) == 2 and r[1].isdigit()]


def reply(ev: dict) -> dict | None:
    top = kit.root(ev)
    if ev.get("hook_event_name") == "SessionEnd":
        where = weight_where(top)
        where.parent.mkdir(parents=True, exist_ok=True)
        with where.open("a", encoding="utf-8") as out:
            out.write(f"{datetime.date.today().isoformat()},{weight_start_bytes(top)}\n")
        return None
    rows = recorded(top)
    if len(rows) < WINDOW + 1:
        return None
    latest, base = rows[-1][1], rows[-1 - WINDOW][1]
    if base <= 0 or (latest - base) / base <= GROWTH:
        return None
    grew = (latest - base) / base * 100
    return kit.context("SessionStart", f"[dusk.weight] the start load grew {grew:.0f}% over {WINDOW} sessions: "
                                       f"{latest} bytes now, {base} then")


def selftest() -> int:
    top = kit.sandbox()
    ev = lambda name, **kw: {"hook_event_name": name, "cwd": str(top), **kw}
    bad = []
    (top / "CLAUDE.md").write_text("x" * 1000, encoding="utf-8")
    reply(ev("SessionEnd"))
    bad += ["the end did not record the start bytes"] * (recorded(top)[-1][1] != 1000)
    where = weight_where(top)
    where.write_text("".join(f"2026-11-{n:02d},1000\n" for n in range(1, 8)) + "2026-12-01,1200\n", encoding="utf-8")
    said = reply(ev("SessionStart"))
    text = said["hookSpecificOutput"]["additionalContext"] if said else ""
    bad += ["20 percent growth not reported"] * ("grew 20%" not in text)
    where.write_text("".join(f"2026-11-{n:02d},1000\n" for n in range(1, 9)), encoding="utf-8")
    bad += ["spoke on flat load"] * (reply(ev("SessionStart")) is not None)
    where.write_text("2026-12-01,1200\n", encoding="utf-8")
    bad += ["spoke with too few sessions"] * (reply(ev("SessionStart")) is not None)
    return kit.report("DUSK WEIGHT", bad)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    kit.run(reply)
