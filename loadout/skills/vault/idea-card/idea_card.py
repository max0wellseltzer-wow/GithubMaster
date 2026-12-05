"""idea_card.py - check and extend a wayfinder wave file of idea cards (the form in workshop/vaults/wayfinder/first-whole-preset/cards).

    python3 -B idea_card.py lint <wave.md>      # exit 1 on any FAULT; WARN lines do not fail
    python3 -B idea_card.py next <wave.md>      # the id the next card in this wave should take
    python3 -B idea_card.py --selftest

A card starts with `### NNN `name`` and then six bullets, in this order: asks, runs, costs, rests on, floor, dies if.
FAULT: a field missing, out of order, or empty; a duplicate id; ids not counted up from the last one.
WARN: a `dies if` that names a feeling ("users like", "feels", "seems") instead of a result someone could run.
Standard library only. Reads only; `next` prints, it never writes.
"""
from __future__ import annotations

import re
import sys
import tempfile
from pathlib import Path

HEAD = re.compile(r"^### (\d{3}) `([^`]+)`\s*$")
FIELDS = ("asks", "runs", "costs", "rests on", "floor", "dies if")
FEELING = re.compile(r"(?i)\b(users? like|feels?|seems?|looks? good|nice|cool)\b")


def cards(text: str) -> list[tuple[str, str, dict]]:
    found, current = [], None
    for line in text.splitlines():
        head = HEAD.match(line)
        if head:
            current = (head.group(1), head.group(2), {})
            found.append(current)
        elif current and (bullet := re.match(r"^- ([a-z ]+?):\s*(.*)$", line)):
            current[2].setdefault(bullet.group(1), bullet.group(2).strip())
    return found


def lint(text: str) -> list[str]:
    out, seen, previous = [], set(), None
    for cid, name, fields in cards(text):
        where = f"card {cid} `{name}`"
        order = [key for key in fields if key in FIELDS]
        if order != list(FIELDS):
            out.append(f"FAULT: {where}: fields must be {', '.join(FIELDS)} in that order; found {order}")
        for key in FIELDS:
            if key in fields and not fields[key]:
                out.append(f"FAULT: {where}: {key} is empty")
        if cid in seen:
            out.append(f"FAULT: {where}: id {cid} is used twice")
        if previous and int(cid) != int(previous) + 1:
            out.append(f"WARN: {where}: id jumps from {previous}")
        if FEELING.search(fields.get("dies if", "")):
            out.append(f"WARN: {where}: dies if names a feeling, not a result")
        seen.add(cid)
        previous = cid
    return out


def next_id(text: str) -> str:
    ids = [int(cid) for cid, _, _ in cards(text)]
    return f"{(max(ids) if ids else 0) + 1:03d}"


def selftest() -> int:
    good = ("### 001 `ledger.run`\n- asks: where is the record?\n- runs: one command.\n- costs: 0 bytes.\n"
            "- rests on: ticket 18.\n- floor: no run is lost.\n- dies if: a session answers faster without it.\n")
    bad = ("### 002 `memory.x`\n- asks: \n- runs: ok\n- floor: fine\n- costs: 0\n- rests on: ok\n"
           "- dies if: users like it more\n### 002 `memory.y`\n- asks: a\n- runs: b\n- costs: c\n- rests on: d\n"
           "- floor: e\n- dies if: f\n")
    problems = [] if lint(good) == [] else [f"good wave flagged: {lint(good)}"]
    report = " | ".join(lint(bad))
    for wanted in ("fields must be", "asks is empty", "used twice", "names a feeling"):
        problems += [] if wanted in report else [f"bad wave missed: {wanted}"]
    problems += [] if next_id(good) == "002" else ["next id wrong"]
    card = "### {} `c.{}`\n- asks: a\n- runs: b\n- costs: c\n- rests on: d\n- floor: e\n- dies if: f\n"
    jump = lint(card.format("001", "a") + card.format("003", "b"))
    problems += [] if jump == ["WARN: card 003 `c.b`: id jumps from 001"] else [f"id jump not warned: {jump}"]
    step = lint(card.format("001", "a") + card.format("002", "b"))
    problems += [] if step == [] else [f"consecutive ids flagged: {step}"]
    print("\n".join(problems) or "selftest: ok")
    return 1 if problems else 0


def main(argv: list[str]) -> int:
    if argv[:1] == ["--selftest"]:
        return selftest()
    if len(argv) != 2 or argv[0] not in ("lint", "next"):
        print(__doc__)
        return 0
    text = Path(argv[1]).read_text(encoding="utf-8")
    if argv[0] == "next":
        print(next_id(text))
        return 0
    faults = lint(text)
    print("\n".join(faults) or f"{len(cards(text))} cards: ok")
    return 1 if any(line.startswith("FAULT") for line in faults) else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
