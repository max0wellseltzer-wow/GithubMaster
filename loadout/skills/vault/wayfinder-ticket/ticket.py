"""ticket.py - the tickets of one wayfinder map: the frontier, and open, claim or close one ticket.

    python3 -B ticket.py frontier <map folder>                             # read only: open, unblocked, unclaimed tickets
    python3 -B ticket.py open <map folder> <slug> "<question>" [--blocked-by "01, 03"] [--type research] [--write]
    python3 -B ticket.py claim <ticket.md> "<who>" [--write]
    python3 -B ticket.py close <ticket.md> "<resolution>" [--write]
    python3 -B ticket.py --selftest

A ticket is NN-<slug>.md with three header lines, `type:`, `status:` and `blocked-by:`, then `## Question`. Closing adds
`## Resolution`. The frontier is every open, unclaimed ticket whose blockers are all closed. Without --write nothing is
changed: the command prints the planned file. Standard library only.
"""
from __future__ import annotations

import datetime as dt
import re
import sys
import tempfile
from pathlib import Path

DONE = ("closed", "done", "measured")


def tickets(folder: Path) -> dict[str, dict]:
    """Every ticket by its file's stem, not its number: two tickets can share one (21-e0, 21-syn), and both count.
    Blockers are the numbers before any other words: `9` and `4, 7 (since 2026)` are [9] and [4, 7]."""
    out = {}
    for path in sorted(folder.glob("[0-9][0-9]*-*.md")):
        if path.name.endswith(".findings.md"):                     # a ticket's companion, not a ticket
            continue
        head = path.read_text(encoding="utf-8").split("\n## ", 1)[0]
        fields = dict(re.findall(r"^(type|status|blocked-by):[ \t]*(.*)$", head, re.M))
        lead = re.match(r"\s*\d+(\s*,\s*\d+)*", fields.get("blocked-by", ""))
        out[path.stem] = {"path": path, "slug": path.stem.split("-", 1)[1], "number": int(re.match(r"\d+", path.name).group()), "status": fields.get("status", ""),
                          "type": fields.get("type", ""), "blocked": [int(n) for n in re.findall(r"\d+", lead.group())] if lead else []}
    return out


def closed_like(status: str) -> bool:
    return status.lower().startswith(DONE)          # `done; built ...` and `Closed` too, as makeGHM.py reads them


def frontier(folder: Path) -> list[str]:
    found = tickets(folder)
    waiting = {info["number"] for info in found.values() if not closed_like(info["status"])}
    closed = {info["number"] for info in found.values()} - waiting  # a shared number is closed when all its tickets are
    ready = []
    for info in found.values():
        if info["status"].startswith("open") and closed.issuperset(info["blocked"]):
            ready.append(f"{info['number']:02d}  {info['type']:<10} {info['slug']}")
    return ready


def selftest() -> int:
    folder = Path(tempfile.mkdtemp())
    (folder / "01-a.md").write_text("type: research\nstatus: closed 2026-11-20\nblocked-by: none\n## Question\nq\n")
    (folder / "02-b.md").write_text("type: task\nstatus: open\nblocked-by: 01\n## Question\nq\n")
    (folder / "03-c.md").write_text("type: task\nstatus: open\nblocked-by: 02\n## Question\nq\n")
    problems = []
    if [line[:2] for line in frontier(folder)] != ["02"]:
        problems.append(f"frontier wrong: {frontier(folder)}")
    (folder / "02-b.md").write_text("type: task\nstatus: closed 2026-11-28\nblocked-by: 01\n## Question\nq\n")
    if [line[:2] for line in frontier(folder)] != ["03"]:
        problems.append("03 did not come to the frontier after 02 closed")
    (folder / "03-c.md").write_text("type: task\nstatus: closed 2026-11-29\nblocked-by: 02\n## Question\nq\n")
    (folder / "04-d.md").write_text("type: task\nstatus: open\nblocked-by: none\n## Question\nq\n")
    (folder / "04-e.md").write_text("type: task\nstatus: closed 2026-11-29\nblocked-by: none\n## Question\nq\n")
    (folder / "05-f.md").write_text("type: task\nstatus: open\nblocked-by: 4\n## Question\nq\n")
    if [line.split()[0] + line.split()[2] for line in frontier(folder)] != ["04d"]:
        problems.append(f"two tickets numbered 04 (one open), and 05 blocked by `4`: frontier wrong: {frontier(folder)}")
    (folder / "06-g.md").write_text("type: task\nstatus: done; built\nblocked-by: none\n## Question\nq\n")
    (folder / "100-h.md").write_text("type: task\nstatus: open\nblocked-by: 6\n## Question\nq\n")
    if "100  task       h" not in frontier(folder):
        problems.append(f"ticket 100, blocked by one closed as `done;`, is not on the frontier: {frontier(folder)}")
    print("\n".join(problems) or "selftest: ok")
    return 1 if problems else 0


def main(argv: list[str]) -> int:
    if argv[:1] == ["--selftest"]:
        return selftest()
    if len(argv) < 2 or argv[0] not in ("frontier", "open", "claim", "close"):
        print(__doc__)
        return 0
    write = "--write" in argv
    if argv[0] == "frontier":
        rows = frontier(Path(argv[1]))
        print(f"FRONTIER {len(rows)}")
        print("\n".join(rows))
        return 0
    if argv[0] == "open":
        folder, slug, question = Path(argv[1]), argv[2], argv[3]
        blocked = argv[argv.index("--blocked-by") + 1] if "--blocked-by" in argv else "none"
        kind = argv[argv.index("--type") + 1] if "--type" in argv else "research"
        num = f"{max([t["number"] for t in tickets(folder).values()] or [0]) + 1:02d}"
        path = folder / f"{num}-{slug}.md"
        text = (f"type: {kind}\nstatus: open\nblocked-by: {blocked}\n\n## Question\n\n{question}\n")
        print(f"PLANNED: {path}\n{text}")
    else:
        path = Path(argv[1])
        info = tickets(path.parent)[path.stem]
        status = info["status"].split()[0] if info["status"] else ""
        if argv[0] == "claim":
            if status != "open":
                print(f"REFUSED: ticket is {status or 'without status'}, not open")
                return 1
            text = path.read_text(encoding="utf-8").replace(f"status: {info['status']}", f"status: claimed by {argv[2]}", 1)
        else:
            if status not in ("open", "claimed"):
                print(f"REFUSED: ticket is {status or 'without status'}")
                return 1
            stamp = dt.date.today().isoformat()
            text = path.read_text(encoding="utf-8").replace(f"status: {info['status']}", f"status: closed {stamp}", 1)
            text = text.rstrip("\n") + f"\n\n## Resolution\n\n{argv[2]}\n"
            print(f"DECISION LINE for the map's Decisions: {info['slug']}: {argv[2]}")
        print(f"PLANNED: {path} ({argv[0]})")
    if not write:
        print("NOT WRITTEN: dry run. Ask the user, then add --write.")
        return 0
    path.write_text(text, encoding="utf-8")
    print(f"WRITTEN: {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
