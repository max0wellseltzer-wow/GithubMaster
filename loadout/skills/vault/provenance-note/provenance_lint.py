"""provenance_lint.py - check a vault note's provenance header: who made it, what it rests on, when it goes stale, what kills it.

    python3 -B provenance_lint.py check <note.md> [<note.md> ...]     # exit 1 on any FAULT; WARN lines do not fail
    python3 -B provenance_lint.py --selftest

Header keys (Open Knowledge Format v0.2, as in workshop/vaults/demo/templates): type, status, date, generated,
verified, sources, stale_after. FAULT: a key missing; generated.by empty; a source with no [^KEY] citation in the
text; no "What would kill it" line in a finding. WARN: verified is empty (UNVERIFIED); stale_after has passed.
Reads the header itself: skillsGHM.header skips keys with an underscore (stale_after). Standard library only. Reads only.
"""
from __future__ import annotations

import datetime as dt
import re
import sys
import tempfile
from pathlib import Path

KEYS = ("type", "status", "date", "generated", "verified", "sources", "stale_after")
KILL = re.compile(r"(?im)^\*\*What would kill it")


def header_of(text: str) -> dict:
    block = text.split("---", 2)[1] if text.startswith("---") and text.count("---") >= 2 else ""
    fields, key = {}, None
    for line in block.splitlines():
        pair = re.match(r"^([a-z_-]+):\s*(.*)$", line)
        if pair:
            key, fields[key] = pair.group(1), pair.group(2).strip()
        elif key and line.startswith(" "):
            fields[key] = (fields[key] + " " + line.strip()).strip()
    return fields


def lint(note: Path, today: dt.date) -> list[str]:
    text = note.read_text(encoding="utf-8")
    fields = header_of(text)
    body = text.split("---", 2)[2] if text.count("---") >= 2 else text
    out = [f"FAULT: {key} missing" for key in KEYS if key not in fields]
    if "generated" in fields and not re.search(r"by:\s*[^,}\s]", fields["generated"]):
        out.append("FAULT: generated.by is empty (who wrote this?)")
    for key in re.findall(r"id:\s*([^,}\s]+)", fields.get("sources", "")):
        if f"[^{key}]" not in body:
            out.append(f"FAULT: source {key} is not cited as [^{key}] in the text")
    if fields.get("type") == "finding" and not KILL.search(body):
        out.append("FAULT: no '**What would kill it' line")
    if not fields.get("verified", "").strip():
        out.append("WARN: UNVERIFIED (verified is empty)")
    stale = fields.get("stale_after", "").strip()
    if stale:
        try:
            if dt.date.fromisoformat(stale[:10]) < today:
                out.append(f"WARN: stale since {stale[:10]}")
        except ValueError:
            out.append(f"FAULT: stale_after is not a date: {stale}")
    return out


def selftest() -> int:
    folder = Path(tempfile.mkdtemp())
    good = folder / "good.md"
    good.write_text("---\ntype: finding\nstatus: open\ndate: 2026-11-01\nsupersedes:\n"
                    "generated: { by: human:max, at: 2026-11-01T10:00:00Z }\nverified: { by: human:max, at: 2026-11-02T09:00:00Z }\n"
                    "sources:\n  - { id: K1, resource: notes/x.md }\nstale_after: 2027-01-01\n---\n"
                    "# Good\n\nResult cites [^K1].\n\n**What would kill it:** a rerun that differs.\n", encoding="utf-8")
    bad = folder / "bad.md"
    bad.write_text("---\ntype: finding\nstatus: open\ndate: 2026-11-01\ngenerated: { by: , at: }\nverified:\n"
                   "sources:\n  - { id: K2, resource: x }\nstale_after: 2026-02-01\n---\n# Bad\n", encoding="utf-8")
    today = dt.date(2026, 11, 28)
    got_good, got_bad = lint(good, today), lint(bad, today)
    problems = [] if not any(line.startswith("FAULT") for line in got_good) else [f"good note: {got_good}"]
    problems += [] if "WARN: UNVERIFIED (verified is empty)" not in got_good else ["verified filled but still UNVERIFIED"]
    for wanted in ("FAULT: generated.by is empty", "FAULT: source K2", "FAULT: no '**What would kill it",
                   "WARN: stale since 2026-02-01", "WARN: UNVERIFIED"):
        problems += [] if any(wanted in line for line in got_bad) else [f"bad note missed: {wanted}"]
    def stale_note(value: str) -> Path:
        note = folder / f"stale-{len(list(folder.iterdir()))}.md"
        note.write_text(good.read_text(encoding="utf-8").replace("stale_after: 2027-01-01", f"stale_after: {value}"),
                        encoding="utf-8")
        return note

    problems += [] if lint(stale_note("2026-11-28"), today) == [] else ["stale_after == today must not be stale"]
    problems += [] if lint(stale_note("2026-11-27"), today) == ["WARN: stale since 2026-11-27"] else ["day before today must be stale"]
    problems += [] if lint(stale_note("2026-11-29"), today) == [] else ["stale_after tomorrow must not be stale"]
    try:
        got = lint(stale_note("soon"), today)
    except ValueError:
        got = ["crashed"]
    problems += [] if got == ["FAULT: stale_after is not a date: soon"] else [f"malformed stale_after: {got}"]
    print("\n".join(problems) or "selftest: ok")
    return 1 if problems else 0


def main(argv: list[str]) -> int:
    if argv[:1] == ["--selftest"]:
        return selftest()
    if len(argv) < 2 or argv[0] != "check":
        print(__doc__)
        return 0
    worst, today = 0, dt.date.today()
    for name in argv[1:]:
        lines = lint(Path(name), today)
        print(f"{name}: " + ("; ".join(lines) if lines else "ok"))
        worst = worst or any(line.startswith("FAULT") for line in lines)
    return 1 if worst else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
