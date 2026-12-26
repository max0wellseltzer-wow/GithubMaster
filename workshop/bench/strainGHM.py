"""strainGHM: strain a changed piece before commit: is it asleep, does a huge input break it, does it repeat itself?

    asleep     it waits for a tool or an event by a name Claude Code no longer uses, so it never runs (sleepers.py)
    swollen    fed a command, prompt or transcript of 1 MB, it crashes or passes its ten seconds, and a guard is gone (supernova.py)
    again      told the same day twice, or on another clock or a Windows pipe, it answers differently (gage.py)

    python -B workshop/bench/strainGHM.py             the pieces changed against origin/master, uncommitted ones too
    python -B workshop/bench/strainGHM.py NAME...     these pieces (route.dupspawn, or a word: guard.)
    python -B workshop/bench/strainGHM.py --all       every piece (about five minutes)
    python -B workshop/bench/strainGHM.py --selftest

A change to loadout/kits/hookkit.py strains the guards, which all read commands through it. Exit 1 when a piece is asleep
or breaks; `slow` and `differs` lines are for you to judge (a line that prints the hour differs by design). Pieces are
installed in throwaway repos and no command is ever run. Why: each strain found a real fault with every selftest green, a
way past the guards on 2026-12-24 and two pieces silent since a tool was renamed on 2026-12-25. The three live in
workshop/research/2026-12-23_strange-wave/, whose README says what the others there are for. verifyGHM runs this.
"""

from __future__ import annotations

import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / "workshop" / "research" / "2026-12-23_strange-wave"))
import gage  # noqa: E402
import sleepers  # noqa: E402
import supernova  # noqa: E402

KIT = "loadout/kits/hookkit.py"


def changed(top: Path = ROOT) -> list[str]:
    """Paths that differ from where this branch left origin/master, the uncommitted and the new ones too."""
    def git(*args: str) -> list[str]:
        return subprocess.run(["git", "-C", str(top), *args], capture_output=True, text=True, encoding="utf-8").stdout.splitlines()

    base = (git("merge-base", "HEAD", "origin/master") or git("rev-parse", "HEAD") or [""])[0]
    return sorted({*git("diff", "--name-only", base), *git("ls-files", "--others", "--exclude-standard")})


def touched(paths: list[str], homes: list[Path]) -> list[Path]:
    """The pieces these paths belong to; the guards when the kit they read commands with is among them."""
    under = [h.relative_to(ROOT).as_posix() for h in homes]
    return [h for h, name in zip(homes, under) if any(p.startswith(name + "/") for p in paths)
            or KIT in paths and name.startswith("loadout/guards/")]


def strain(piece: Path) -> list[tuple[str, str]]:
    """[(word, line)] for one piece: ASLEEP and BREAKS are faults, the others are to look at."""
    out = [({"asleep": "ASLEEP"}.get(state, state), why) for _, state, why in sleepers.look(piece) or []]
    for state, _, event, shape, small, big, why in supernova.swell(piece):
        if state != "holds":
            out.append(({"breaks": "BREAKS"}.get(state, "slow"), f"{event}, {shape}: {small} s, swollen {big} s {why}".rstrip()))
    out += [("differs", f"{event}, {change}: {a!r} then {b!r}") for _, event, change, a, b in gage.gage(piece) or []]
    return out


def selftest() -> int:
    homes = gage.pieces([])
    names = lambda *paths: [h.name for h in touched(list(paths), homes)]  # noqa: E731
    assert names("loadout/kits/find/route/route.dupspawn/route_dupspawn.py") == ["route.dupspawn"]
    assert not names("README.md", "loadout/kits/find/route/README.md") and "guard.forcepush" in names(KIT)
    assert not [w for w, _ in strain(next(h for h in homes if h.name == "guard.grades")) if w in ("ASLEEP", "BREAKS")]
    print("STRAIN OK")
    return 0


def main(argv: list[str]) -> int:
    if argv == ["--selftest"]:
        return selftest()
    if [a for a in argv if a.startswith("-") and a != "--all"]:
        print(__doc__)
        return 2
    words = [a for a in argv if a != "--all"]
    homes = gage.pieces(words)
    if words and not homes:
        print(f"no piece is called {' or '.join(words)}: workshop/maps/PIECES.md lists them")
        return 2
    if not argv:
        homes = touched(changed(), homes)
    with ThreadPoolExecutor(3) as pool:
        rows = [(home.name, *row) for home, got in zip(homes, pool.map(strain, homes)) for row in got]
    for name, word, line in rows:
        print(f"{word:9} {name:24} {line}")
    bad = sorted({name for name, word, _ in rows if word in ("ASLEEP", "BREAKS")})
    print(f"STRAIN FAILED: {', '.join(bad)}" if bad else f"STRAIN OK ({len(homes)} pieces, {len(rows)} lines to look at)")
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
