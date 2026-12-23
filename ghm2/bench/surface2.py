"""surface2: the surface bench (workshop/bench/surfaceGHM.py) run against ghm2's door instead of loadout/ghmGHM.py.

    python -B ghm2/bench/surface2.py        every case of workshop/bench/surface/cases.txt; SURFACE2 HOLDS or the diffs

The snapshots are the old door's, unchanged: ghm2 holds the surface only when it prints exactly what they say.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
CLONE = HERE.parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(CLONE / "workshop" / "bench"))
import surfaceGHM  # noqa: E402

DOOR = HERE.parent / "ghm.py"


def main() -> int:
    said = surfaceGHM.sweep(door=DOOR)
    total = len(surfaceGHM.cases())
    if said:
        print("\n".join(said))
        broken = sum(1 for line in said if line.startswith("surface: "))
        print(f"SURFACE2 BROKEN: {broken} of {total} cases differ")
        return 1
    print(f"SURFACE2 HOLDS: {total} ghm commands print what they promised, from ghm2")
    return 0


if __name__ == "__main__":
    sys.exit(main())
