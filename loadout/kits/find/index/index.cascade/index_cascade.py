"""index.cascade: Tells whether a string occurs in the checkout's tracked text files: a bloom filter first, the exact check only on a maybe.

    python -S -B .claude/hooks/index_cascade.py build          a bloom of each tracked file's trigrams, kept in the git folder (index.cascade.json)
    python -S -B .claude/hooks/index_cascade.py <string>       prints "path:line" for each line holding the string; nothing on a miss
    python index_cascade.py --selftest

Each file gets an 8192-bit bloom of its trigrams (three slots per trigram, from blake2b), stored with the file's size
and modification time. A query's trigrams are tested against each bloom; a file missing any of them cannot hold the
string and is skipped. A file that passes, or changed since the build, is read and checked line by line. A string under
three characters skips the bloom. So a changed file is never skipped on a stale bloom; a file added since the build is
not searched until build runs again.
Why: card 193 (index.bloom x index.trigram, grafting): bloom first, trigram only on a maybe, so most misses cost one
lookup. Parents: index.bloom (the first test) and index.trigram (card 021, the second test).
Cost every session: 0 at start; the build reads each tracked file once; a query reads the maybe files only.
Quality floor (card 193): no hit lost against trigram alone on 50 queries (not measured). Kill test: misses not at
least 2 times quicker than trigram alone.
Measured: not measured.
Builds the core only: the second stage is an exact line check on each maybe file, not the index.trigram piece; a
string that spans two lines is not found.
"""

from __future__ import annotations

import hashlib
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

RECORD, BITS = "index.cascade.json", 8192


def cascade_grams(text: str) -> set:
    return {text[i:i + 3] for i in range(len(text) - 2)}


def cascade_slots(gram: str) -> list:
    return [int.from_bytes(hashlib.blake2b(gram.encode("utf-8", "replace"), digest_size=4,
                                            salt=bytes([seed])).digest(), "big") % BITS for seed in range(3)]


def cascade_bloom(grams: set) -> str:
    bits = 0
    for gram in grams:
        for slot in cascade_slots(gram):
            bits |= 1 << slot
    return format(bits, "x")


def cascade_maybe(bloom: str, grams: set) -> bool:
    bits = int(bloom, 16)
    return all((bits >> slot) & 1 for gram in grams for slot in cascade_slots(gram))


def cascade_build(top: Path) -> int:
    record = {}
    for rel in kit.git(top, "ls-files").splitlines():
        path = top / rel
        if not path.is_file():
            continue
        text = path.read_bytes().decode("utf-8", "replace")
        if "\0" in text:
            continue
        stat = path.stat()
        record[rel] = {"bloom": cascade_bloom(cascade_grams(text)), "size": stat.st_size, "mtime": stat.st_mtime_ns}
    kit.save(top, RECORD, record)
    return len(record)


def cascade_find(top: Path, string: str) -> tuple:
    """(hits as path:line, files read): the exact check runs only on files the bloom cannot rule out."""
    record = kit.load(top, RECORD)
    grams = cascade_grams(string) if len(string) >= 3 else set()
    hits, read = [], 0
    for rel, entry in record.items():
        path = top / rel
        if not path.is_file():
            continue
        stat = path.stat()
        fresh = (stat.st_size, stat.st_mtime_ns) == (entry["size"], entry["mtime"])
        if fresh and grams and not cascade_maybe(entry["bloom"], grams):
            continue
        read += 1
        text = path.read_bytes().decode("utf-8", "replace")
        hits += [f"{rel}:{n}" for n, line in enumerate(text.splitlines(), 1) if string in line]
    return hits, read


def cascade_cli(argv: list) -> int:
    top = kit.root({"cwd": str(Path.cwd())})
    if argv[0] == "build":
        print(f"index.cascade: {cascade_build(top)} file(s) in the bloom")
        return 0
    for hit in cascade_find(top, " ".join(argv))[0]:
        print(hit)
    return 0


def selftest() -> int:
    top, bad = kit.sandbox().resolve(), []
    (top / "a.txt").write_text("hello world\nsecond line\n", encoding="utf-8")
    (top / "b.txt").write_text("zzzz qqqq xxxx\n", encoding="utf-8")
    kit.git(top, "add", "-A")
    cascade_build(top)
    hits, read = cascade_find(top, "hello")
    if hits != ["a.txt:1"]:
        bad.append(f"hello gave {hits}")
    if read != 1:
        bad.append(f"the bloom let {read} files through, want 1")
    if cascade_find(top, "nowhere")[0]:
        bad.append("a miss was reported")
    (top / "b.txt").write_text("zzzz qqqq nowhere\n", encoding="utf-8")
    if cascade_find(top, "nowhere")[0] != ["b.txt:1"]:
        bad.append("a file changed after the build was missed")
    if cascade_find(top, "lo")[0] != ["a.txt:1"]:
        bad.append("a string under three characters was not found")
    return kit.report("index.cascade", bad)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    sys.exit(cascade_cli(sys.argv[1:]) if sys.argv[1:] else 2)
