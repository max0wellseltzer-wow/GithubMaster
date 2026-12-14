"""drift.carry: carries the open drifted claims from the session ledger into HANDOFF.md, and shows them at the next start.

    Stop hook:              python -S -B .claude/hooks/drift_carry.py --hook    appends the open rows to HANDOFF.md
    SessionStart (startup): python -S -B .claude/hooks/drift_carry.py --hook    prints the open rows, 300 bytes at most
    python drift_carry.py --selftest

Card 246, bred from `drift-ledger-carry` x `sleep.handoff` (crossover: the ledger tags drift but ends with the session;
the handoff survives but has no tags). The session ledger is config/ledger.jsonl (the ledger.drift piece's file); a row
with the keys claim, file and verdict is a drift row, and it is open while its verdict is `drifted`. Stop appends each
open row as `- claim | file | verdict` under a `## Open drift` heading in HANDOFF.md at the checkout's root, skipping a
line already there; it creates nothing when HANDOFF.md is absent. SessionStart (startup) reads that section and prints
the lines, capped at 300 bytes. Floor (card): every open row reaches the next session (0 lost in 50); not re-run here.
Cost every session: under 300 bytes at start; two hook runs (Stop and SessionStart).
Measured: not measured. Standard library only; helpers in loadout/kits/hookkit.py.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

LEDGER, HANDOFF = Path("config") / "ledger.jsonl", Path("HANDOFF.md")
HEADING, CAP = "## Open drift", 300


def open_rows(top: Path) -> list[str]:
    out = []
    for line in (top / LEDGER).read_text(encoding="utf-8", errors="replace").splitlines() if (top / LEDGER).is_file() else []:
        try:
            row = json.loads(line)
        except ValueError:
            continue
        if isinstance(row, dict) and {"claim", "file", "verdict"} <= row.keys() and row["verdict"] == "drifted":
            out.append(f"- {row['claim']} | {row['file']} | {row['verdict']}")
    return out


def carried_lines(text: str) -> list[str]:
    if HEADING not in text:
        return []
    section = text.split(HEADING, 1)[1].split("\n## ", 1)[0]
    return [line for line in section.splitlines() if line.startswith("- ")]


def reply(ev: dict) -> dict | None:
    top = kit.root(ev)
    where = top / HANDOFF
    if ev.get("hook_event_name") == "Stop":
        if not where.is_file():
            return None
        text = where.read_text(encoding="utf-8", errors="replace")
        fresh = [row for row in open_rows(top) if row not in text]
        if fresh:
            head = "" if HEADING in text else f"\n{HEADING}\n"
            where.write_text(text.rstrip("\n") + "\n" + head + "\n".join(fresh) + "\n", encoding="utf-8")
        return None
    if ev.get("hook_event_name") != "SessionStart" or ev.get("source") != "startup" or not where.is_file():
        return None
    rows, shown, size = carried_lines(where.read_text(encoding="utf-8", errors="replace")), [], 0
    for row in rows:
        if size + len(row) + 1 > CAP:
            break
        shown.append(row)
        size += len(row) + 1
    return kit.context("SessionStart", "[drift.carry: claims found drifted last session]\n" + "\n".join(shown)) if shown else None


def selftest() -> int:
    top = kit.sandbox()
    (top / "config").mkdir()
    (top / "config" / "ledger.jsonl").write_text("\n".join([
        json.dumps({"claim": "cache is 30s", "file": "src/cache.py", "verdict": "drifted"}),
        json.dumps({"claim": "port is 80", "file": "app.py", "verdict": "held"}),
        "not json",
    ]) + "\n", encoding="utf-8")
    stop = {"hook_event_name": "Stop", "cwd": str(top)}
    start = {"hook_event_name": "SessionStart", "source": "startup", "cwd": str(top)}
    bad = []
    reply(stop)
    bad += ["a Stop created a handoff that was not there"] * (top / HANDOFF).exists()
    (top / HANDOFF).write_text("# Handoff\n", encoding="utf-8")
    reply(stop)
    reply(stop)
    text = (top / HANDOFF).read_text(encoding="utf-8")
    bad += ["the open row did not reach the handoff"] * ("- cache is 30s | src/cache.py | drifted" not in text)
    bad += ["a held claim was carried"] * ("port is 80" in text)
    bad += ["a row was written twice"] * (text.count("cache is 30s") != 1)
    got = (reply(start) or {}).get("hookSpecificOutput", {}).get("additionalContext", "")
    bad += ["the next start did not show the open row"] * ("cache is 30s" not in got)
    bad += ["a resumed session spoke"] * (reply({**start, "source": "resume"}) is not None)
    return kit.report("DRIFT CARRY", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
