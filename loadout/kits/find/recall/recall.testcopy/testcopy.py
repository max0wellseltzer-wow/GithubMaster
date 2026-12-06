"""recall.testcopy: does the memory index still list every note and link? Proved on a temp copy first; exits 1 on a loss.

    python .claude/hooks/testcopy.py <repo dir>      copies the repo's index sources to a temp folder, rebuilds the index
                                                     there, compares notes and links with the live index; exit 1 on a loss
    python -B testcopy.py --selftest

Card 206, bred from memory.boxes x index-notes-selftest (grafting: boxes change the index; the selftest idea proves a change
on a copy first).
Why: a change to how memory is laid out or ranked can silently drop a note or a link from the index, and nobody sees it
until a question goes unanswered. The index is index.sections' index: sections(top) over the sources it reads (CLAUDE.md,
MEMORY.md, memory/, .claude/memory/, docs/). This copies exactly those files to a temp folder, builds the index there,
and compares: notes are the distinct files the index names, links are the "](" and "[[" in its sections. A copy with fewer
of either is a loss; the script exits 1 and says which. It never writes outside the temp folder; the repo is only read.
Cost every session: 0 at start; script on demand. Measured: not measured (the floor, that it passes the index it should and
fails one that lost a note, planted on 5 trials, is checked by selftest on one trial). Standard library; index_sections.py
sits beside it.
"""

import re
import shutil
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
LOADOUT = next((p for p in HERE.parents if p.name == "loadout"), None)
if LOADOUT:                                    # inside the checkout: index.sections is its piece folder
    sys.path.insert(0, str(LOADOUT))
    import settings_merge  # noqa: E402
    sys.path.insert(0, str(settings_merge.find_piece("index.sections")))
sys.path.insert(0, str(HERE))                  # installed: index_sections.py sits beside this file
import index_sections  # noqa: E402

LINK = re.compile(r"\]\(|\[\[")


def stats(index: dict) -> tuple:
    """(notes, links) of an index: distinct files named by its ids, and link marks in its section texts."""
    return len({key.split("#", 1)[0] for key in index}), sum(len(LINK.findall(text)) for text in index.values())


def faults(live: dict, copy: dict) -> list:
    """What the copy's index lost against the live one; [] when it lost nothing."""
    (n_live, l_live), (n_copy, l_copy) = stats(live), stats(copy)
    out = []
    if n_copy < n_live:
        out.append(f"notes: {n_copy} in the temp copy, {n_live} live")
    if l_copy < l_live:
        out.append(f"links: {l_copy} in the temp copy, {l_live} live")
    return out


def rebuilt(top: Path) -> dict:
    """The index built from a temp copy of the sources under top; top itself is only read."""
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        for src in index_sections.sources(top):
            dest = root / src.relative_to(top)
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, dest)
        return index_sections.sections(root)


def selftest() -> int:
    bad = []
    with tempfile.TemporaryDirectory() as tmp:
        repo = Path(tmp) / "repo"
        (repo / "memory").mkdir(parents=True)
        (repo / "CLAUDE.md").write_text("# brain\n## Map\nsee [tools](tools.md) and [[notes]]\n", encoding="utf-8")
        (repo / "memory" / "a.md").write_text("# a\n## Rule\nalways run [[checks]]\n", encoding="utf-8")
        (repo / "memory" / "b.md").write_text("# b\n## Fact\nplain words here\n", encoding="utf-8")
        before = sorted(p.relative_to(repo).as_posix() for p in repo.rglob("*"))
        live = index_sections.sections(repo)
        copy = rebuilt(repo)
        bad += [f"a copy lost something: {faults(live, copy)}"] * bool(faults(live, copy))
        bad += ["the copy has no notes"] * (stats(copy)[0] != 3)
        lost = {key: text for key, text in copy.items() if not key.startswith("memory/b.md")}
        bad += ["a copy that lost a note passed"] * (not faults(live, lost))
        after = sorted(p.relative_to(repo).as_posix() for p in repo.rglob("*"))
        bad += ["the repo was written to"] * (before != after)
    for item in bad:
        print("  " + item)
    print("recall.testcopy FAILED" if bad else "recall.testcopy OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    top = Path(sys.argv[1])
    problems = faults(index_sections.sections(top), rebuilt(top))
    print("testcopy: " + "; ".join(problems) if problems else "testcopy: the copy lost nothing")
    sys.exit(1 if problems else 0)
