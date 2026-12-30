"""mapGHM.py: the piece map (workshop/maps/PIECES.md) for any tool that reads it, written first when a clone has none.

PIECES.md is generated (`benchGHM.py --map`, under two seconds) and not committed since 0012ec41: every PR that
touched a piece conflicted on it. So a fresh clone has no map, and a reader that opened it directly crashed
(fulluseGHM, FileNotFoundError, 2026-12-19). Readers call text() instead: it runs the generator when the page is
missing, then returns the page. A folder with no generator (a selftest's temp repo) gets "" and writes nothing.

    python -B workshop/bench/mapGHM.py              print the map's path, writing it first if missing
    python -B workshop/bench/mapGHM.py --selftest
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

GM = Path(__file__).resolve().parents[2]


def path(repo: Path = GM) -> Path:
    return repo / "workshop" / "maps" / "PIECES.md"


def text(repo: Path = GM) -> str:
    """PIECES.md's text, generated first when it is missing and the repo has the generator; "" when it cannot be."""
    page, bench = path(repo), repo / "workshop" / "bench" / "benchGHM.py"
    if not page.is_file() and bench.is_file():
        subprocess.run([sys.executable, "-B", str(bench), "--map"], cwd=repo, capture_output=True,
                       stdin=subprocess.DEVNULL, timeout=300)
    return page.read_text(encoding="utf-8", errors="replace") if page.is_file() else ""


def selftest() -> int:
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        repo = Path(tmp)
        assert text(repo) == "", "no map and no generator: empty, no crash"
        assert not path(repo).exists()
        bench = repo / "workshop" / "bench" / "benchGHM.py"
        bench.parent.mkdir(parents=True)
        bench.write_text("from pathlib import Path\np = Path('workshop/maps/PIECES.md')\np.parent.mkdir(parents=True)\n"
                         "p.write_text('| `kits/a/a.one` | One. |  |  |\\n')\n", encoding="utf-8")
        assert "kits/a/a.one" in text(repo), "a missing map is generated first"
        path(repo).write_text("kept", encoding="utf-8")
        assert text(repo) == "kept", "a map on disk is read, not rewritten"
    print("mapGHM selftest: OK")
    return 0


if __name__ == "__main__":
    if sys.argv[1:2] in (["--help"], ["-h"]):
        sys.exit(print(__doc__))
    if "--selftest" in sys.argv:
        raise SystemExit(selftest())
    text()
    print(path())
