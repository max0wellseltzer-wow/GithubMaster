"""List the open items of one or more ledgers, with file and line, so a "done" report is built from the record instead of
from memory. A lens: free-form ledgers mean every line it prints is verified by a human before it is reported.

    python open_items.py <repo>\\SESSION_LEDGER_2026-10-12_max-a1.md [more ledgers or a folder] [--all]
    python open_items.py --selftest      (hermetic: synthetic ledgers in a temp dir)

Picks up (1) every line of a section whose heading names an open state (open, queue, todo, next, blocked, waiting,
pending, still, not done), up to the next heading of the same or higher level, and (2) anywhere else, lines carrying an open
marker (NOT DONE, NOT STARTED, PARTLY, BLOCKED, STILL OPEN, waiting on/for, not yet, - [ ], TODO). Lines that say DONE /
LANDED / ✓ without an open marker are dropped. With a folder it reads the newest SESSION_LEDGER_*.md unless --all.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

OPEN_HEADING = re.compile(r"\b(open|queue|todo|next|blocked|waiting|pending|still|not done|unfinished)\b", re.I)
OPEN_LINE = re.compile(r"NOT DONE|NOT STARTED|\bPARTLY\b|\bBLOCKED\b|STILL OPEN|\bwaiting (?:on|for)\b|\bnot yet\b|"
                       r"^\s*[-*] \[ \]|\bTODO\b", re.I)
CLOSED = re.compile(r"\bDONE\b|\bLANDED\b|\u2713|\[x\]", re.I)
HEADING = re.compile(r"^(#+)\s+(.*)")


def items(path: Path) -> list[tuple[int, str]]:
    out: list[tuple[int, str]] = []
    in_open: int | None = None                       # heading level of the open section we are inside
    for n, line in enumerate(path.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
        h = HEADING.match(line)
        if h:
            level = len(h.group(1))
            if in_open is not None and level <= in_open:
                in_open = None
            if in_open is None and OPEN_HEADING.search(h.group(2)) and not CLOSED.search(h.group(2)):
                in_open = level
                out.append((n, line.strip()))
            continue
        text = line.strip()
        if not text:
            continue
        marked = bool(OPEN_LINE.search(line))
        if (in_open is not None and not (CLOSED.search(text) and not marked)) or marked:
            out.append((n, text))
    return out


def targets(args: list[str], every: bool) -> list[Path]:
    out: list[Path] = []
    for a in args:
        p = Path(a)
        if p.is_dir():
            found = sorted(p.glob("SESSION_LEDGER_*.md"), key=lambda f: f.stat().st_mtime)
            out += found if every else found[-1:]
        elif p.is_file():
            out.append(p)
    return out


def _selftest() -> bool:
    """Hermetic: synthetic ledgers in a temp dir. Prints PASS/FAIL per check."""
    import io
    import os
    import shutil
    import tempfile
    from contextlib import redirect_stdout

    ledger = "\n".join([
        "# Ledger",                       # 1
        "## Open queue",                  # 2  open section starts
        "- wire the scorer",              # 3  in the open section
        "- the cache: DONE",              # 4  closed, no open marker -> dropped
        "- tests PARTLY DONE",            # 5  marker wins over DONE
        "### detail",                     # 6  deeper heading stays inside
        "- sub item",                     # 7
        "## Landed today",                # 8  same level ends the section
        "- shipped the page",             # 9  not open
        "- [ ] forgot this checkbox",     # 10 marker outside an open section
        "- waiting on Max for the key",   # 11 marker
        "## Next (all DONE)",             # 12 a closed heading does not open
        "- nothing here",                 # 13
    ]) + "\n"
    ok: dict[str, bool] = {}
    tmp = Path(tempfile.mkdtemp(prefix="open_items_selftest_"))
    try:
        p = tmp / "SESSION_LEDGER_2026-10-01_a.md"
        p.write_text(ledger, encoding="utf-8")
        got = [n for n, _ in items(p)]
        ok["open-section lines are listed with their line numbers"] = {2, 3, 7}.issubset(got)
        ok["planted: a DONE line inside an open section is dropped"] = 4 not in got
        ok["an open marker beats DONE on the same line"] = 5 in got
        ok["a same-level heading ends the open section"] = 9 not in got
        ok["planted: open markers outside a section are caught"] = {10, 11}.issubset(got)
        ok["a heading that says DONE does not open a section"] = 12 not in got and 13 not in got
        newer = tmp / "SESSION_LEDGER_2026-10-02_b.md"
        newer.write_text("## TODO\n- x\n", encoding="utf-8")
        os.utime(p, (1_000_000_000, 1_000_000_000))
        ok["a folder reads the newest ledger, --all reads every one"] = (
            targets([str(tmp)], False) == [newer] and len(targets([str(tmp)], True)) == 2)
        with redirect_stdout(io.StringIO()):
            ok["no ledger given -> usage, exit 2"] = main([str(tmp / "missing.md")]) == 2
    except Exception as e:  # a crash is a FAIL line, not a traceback
        ok[f"temp-dir checks ran ({type(e).__name__}: {e})"] = False
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    for name, passed in ok.items():
        print(f"{'PASS' if passed else 'FAIL'} {name}")
    return all(ok.values())


def main(argv: list[str]) -> int:
    if argv and argv[0] == "--selftest":
        return 0 if _selftest() else 1
    paths = targets([a for a in argv if not a.startswith("--")], "--all" in argv)
    if not paths:
        print(__doc__)
        return 2
    total = 0
    for p in paths:
        found = items(p)
        total += len(found)
        print(f"== {p.name}: {len(found)} open line(s)")
        for n, text in found:
            print(f"  {n:>5}: {text[:200]}")
    print(f"{total} open line(s) in {len(paths)} ledger(s). Verify each against git and files before reporting it as open.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
