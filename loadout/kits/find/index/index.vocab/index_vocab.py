"""index.vocab: the words this repo's notes actually use, counted at each stop into scratch/vocab.txt, for query rewriting.

    Stop hook:  python -S -B .claude/hooks/index_vocab.py --hook     rewrites scratch/vocab.txt, says nothing
    python -B index_vocab.py --selftest

Card 198, bred from index.words x sleep.index (crossover: a vocabulary file of words used in the notes, rebuilt at stop).
Why: a query that uses the words of a different author misses the notes; the words the repo itself uses are the ones to
rewrite a query into. Counts the words of the markdown notes (*.md, not under .git, .claude, scratch, node_modules; at
most 2,000 files of 200 KB, spread evenly over all by name when there are more), lower case, words of 3 or more
letters; writes "<count> <word>" lines, most used first, to scratch/vocab.txt. Writes nothing when there are no notes.
Never blocks a stop. Cost every session: no reads at start;
the hook runs once a stop, under 100 ms on 2,000 notes (not measured here). Measured: not measured (the floor, a query
improved by a rewrite from it, is not run). Standard library only; hookkit.py sits beside it.
"""

import re
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

SKIP = {".git", ".claude", "scratch", "node_modules"}
WORD = re.compile(r"[a-z][a-z0-9_-]{2,}")
MAX_FILES, MAX_BYTES = 2000, 200_000


def notes(top: Path) -> list:
    # sorted by text: Windows paths compare without case, so README.md would sort after a/ there and not here
    found = [p for p in sorted(top.rglob("*.md"), key=lambda p: p.as_posix()) if not SKIP & set(p.relative_to(top).parts)]
    found = [p for p in found if p.stat().st_size <= MAX_BYTES]
    if len(found) <= MAX_FILES:
        return found
    # over the cap: an even spread, first to last, not the first MAX_FILES by name (on this repo the first 2,000 of
    # 10,758 held no workshop/ note and 65% of the words used; the spread holds 95%)
    return [found[round(i * (len(found) - 1) / max(MAX_FILES - 1, 1))] for i in range(MAX_FILES)]


def vocab(top: Path) -> list:
    """[(count, word)], most used first; [] when there are no notes."""
    count = Counter()
    for note in notes(top):
        count.update(WORD.findall(note.read_text(encoding="utf-8", errors="replace").lower()))
    return sorted(((n, w) for w, n in count.items()), key=lambda row: (-row[0], row[1]))


def reply(ev: dict):
    top = kit.root(ev)
    rows = vocab(top)
    if rows:
        out = top / "scratch" / "vocab.txt"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text("".join(f"{n} {w}\n" for n, w in rows), encoding="utf-8", newline="\n")
    return None


def selftest() -> int:
    bad = []
    top = kit.sandbox()
    (top / "a.md").write_text("Deploy the deploy script. Deploy again.\n", encoding="utf-8")
    (top / "sub").mkdir()
    (top / "sub" / "b.md").write_text("The script runs.\n", encoding="utf-8")
    (top / "scratch").mkdir()
    (top / "scratch" / "c.md").write_text("zebra zebra zebra\n", encoding="utf-8")
    reply({"cwd": str(top)})
    got = (top / "scratch" / "vocab.txt").read_text(encoding="utf-8").splitlines()
    bad += [f"top word is not '3 deploy': {got[:1]}"] * (got[:1] != ["3 deploy"])
    bad += [f"scratch/ was counted: {got}"] * any("zebra" in line for line in got)
    quiet = kit.sandbox()
    reply({"cwd": str(quiet)})
    bad += ["a repo with no notes wrote a vocab file"] * (quiet / "scratch" / "vocab.txt").exists()
    global MAX_FILES
    wide, keep = kit.sandbox(), MAX_FILES
    for name in ("a/1.md", "a/2.md", "a/3.md", "z/1.md"):
        (wide / name).parent.mkdir(exist_ok=True)
        (wide / name).write_text(("zulu" if name.startswith("z") else "alpha") + "\n", encoding="utf-8")
    MAX_FILES = 2
    try:
        picked = [p.relative_to(wide).as_posix() for p in notes(wide)]
    finally:
        MAX_FILES = keep
    bad += [f"over the cap, the notes kept are not spread first to last: {picked}"] * (picked != ["README.md", "z/1.md"])
    return kit.report("index.vocab", bad)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    kit.run(reply)
