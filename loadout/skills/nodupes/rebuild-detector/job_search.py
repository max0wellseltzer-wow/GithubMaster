"""Before new code is written: which names in the repo already do a similar job? Reads only; free (no model).

    python -S -B job_search.py <repo> <word> [<word> ...]     names of two words or more, sharing a word with yours
    python -S -B job_search.py --selftest

Each word is split the way the duplicate guard splits names (guard_edit -> guard, edit). A defined name that shares
a word with the query is listed with its file, most shared words first. The names and their files come from
dupes_guard.index(), so this search and the guard that refuses a twin read the same repo the same way.
Standard library only.
"""

from __future__ import annotations

import sys
import tempfile
from pathlib import Path

LOADOUT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(LOADOUT / "guards" / "dupes" / "dupes.graph"))
import dupes_guard as guard  # noqa: E402

LIMIT = 15


def related(words: list[str], known: dict) -> list[tuple[int, str, str, str]]:
    """(shared words, name, file, the shared words) for names with two words or more that share a word."""
    want = {w for word in words for w in guard.sequence(word) if len(w) > 2}
    found = []
    for name, files in known.items():
        have = set(guard.sequence(name))
        shared = sorted(want & have)
        if len(have) >= 2 and shared:
            for file in sorted(files):
                found.append((len(shared), name, file, " ".join(shared)))
    return sorted(found, key=lambda row: (-row[0], row[1]))


def search(repo: Path, words: list[str]) -> int:
    guard.ROOT = repo.resolve()
    rows = related(words, guard.index())
    if not rows:
        print(f"no defined name in {repo} shares a word with: {' '.join(words)}. A new name is not a twin by name.")
        return 0
    print(f"{len(rows)} name(s) share a word with: {' '.join(words)} (most shared first)")
    for shared, name, file, words_shared in rows[:LIMIT]:
        print(f"  {shared}  {name}  in {file}  [{words_shared}]")
    if len(rows) > LIMIT:
        print(f"  (+{len(rows) - LIMIT} more)")
    return 0


def selftest() -> int:
    with tempfile.TemporaryDirectory() as tmp:
        repo = Path(tmp)
        (repo / "src" / "orders").mkdir(parents=True)
        (repo / "src" / "orders" / "book.py").write_text("def build_order_index(rows):\n    return {}\n", encoding="utf-8")
        guard.ROOT = repo.resolve()
        rows = related(["order", "index"], guard.index())
        checks = [
            ("the existing name is found", any(name == "build_order_index" for _, name, _, _ in rows)),
            ("its file is named", any(file.endswith("book.py") for _, _, file, _ in rows)),
            ("an unrelated word finds nothing", related(["payment"], guard.index()) == []),
        ]
        bad = [name for name, ok in checks if not ok]
        print("selftest:", "PASS" if not bad else "FAIL " + ", ".join(bad))
        return 1 if bad else 0


def main() -> int:
    if "--selftest" in sys.argv:
        return selftest()
    if len(sys.argv) < 3:
        print(__doc__)
        return 2
    return search(Path(sys.argv[1]), sys.argv[2:])


if __name__ == "__main__":
    sys.exit(main())
