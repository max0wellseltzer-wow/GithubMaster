"""strata.py: a file as rock. Every line is dated by the day it was laid down, and the drill shows what survived.

    python -B strata.py [FILE]        the core sample of FILE (default CLAUDE.md): layers by birth day, how many lines
                                      each laid down, how many are left, and the oldest line still standing
    python -B strata.py --selftest

A line is itself while its text (spaces folded) stays the same; edited, it is a new line on that day. Blank lines, rules
and code fences are not rock. Only first-parent history counts, so a line is as old as its arrival. Reads git only.
"""
from __future__ import annotations

import sys

from ghosts import blobs, git


def rock(text: str) -> set[str]:
    return {line for raw in text.splitlines() if len(line := " ".join(raw.split())) > 5 and not line.startswith("```")
            and set(line) - set("-|: =")}


def drill(versions: list[tuple[str, set[str]]]) -> list[tuple[str, dict[str, int]]]:
    """(day, {birth day: lines still there}) for each version, oldest first; a day's last version stands for it."""
    born: dict[str, str] = {}
    out: dict[str, dict[str, int]] = {}
    for day, lines in versions:
        born = {line: born.get(line, day) for line in lines}
        layers: dict[str, int] = {}
        for d in born.values():
            layers[d] = layers.get(d, 0) + 1
        out[day] = dict(sorted(layers.items()))
    return list(out.items())


def versions(path: str) -> list[tuple[str, set[str]]]:
    log = git("log", "--first-parent", "--reverse", "--format=%H %cs", "HEAD", "--", path).decode().split()
    return [(day, rock(t)) for day, t in zip(log[1::2], blobs([f"{c}:{path}" for c in log[::2]]))]


def half_life(vers: list[tuple[str, set[str]]]) -> tuple[int, int, int]:
    """(lines ever laid, lines gone within 7 days, lines still standing). A line put back counts as laid again."""
    from datetime import date
    laid = gone = 0
    born: dict[str, str] = {}
    for day, lines in vers:
        for line in born.keys() - lines:
            gone += (date.fromisoformat(day) - date.fromisoformat(born[line])).days <= 7
        laid += len(lines - born.keys())
        born = {line: born.get(line, day) for line in lines}
    return laid, gone, len(born)


def selftest() -> int:
    vers = [("2026-01-01", {"line one", "line two"}), ("2026-01-02", {"line two", "line three"}),
            ("2026-02-02", {"line three"})]
    assert drill(vers)[-1] == ("2026-02-02", {"2026-01-02": 1})
    assert drill(vers)[1] == ("2026-01-02", {"2026-01-01": 1, "2026-01-02": 1})
    assert half_life(vers) == (3, 1, 1)
    assert rock("| --- |\n\nreal   line here\n```py") == {"real line here"}
    print("STRATA OK")
    return 0


def main(argv: list[str]) -> int:
    if "--selftest" in argv:
        return selftest()
    path = argv[0] if argv else "CLAUDE.md"
    vers = versions(path)
    if not vers:
        print(f"no history for {path}")
        return 2
    core, laid = drill(vers)[-1][1], {}
    seen: set[str] = set()
    for day, lines in vers:
        laid[day] = laid.get(day, 0) + len(lines - seen)
        seen |= lines
    for day in sorted(laid, reverse=True):
        if laid[day]:
            print(f"{day}  {'#' * min(60, core.get(day, 0))}{'.' * min(60, laid[day] - core.get(day, 0))}  "
                  f"{core.get(day, 0)} of {laid[day]} left")
    total, soon, left = half_life(vers)
    print(f"{path}: {total} lines laid in {len(vers)} versions, {soon} gone within a week, {left} standing (# left, . worn away)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
