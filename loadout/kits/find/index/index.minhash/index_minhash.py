"""index.minhash: Estimates how near a file is to the files already stored, from 64 MinHash values per file.

    python -S -B .claude/hooks/index_minhash.py <file>   prints "<overlap> <file>" for the stored file it overlaps most, then stores this file
    python index_minhash.py --selftest

The file is cut into 5-word shingles (lowercased; a file under five words is one shingle). For each of 64 seeds, a
blake2b hash salted with the seed is taken of every shingle and the smallest is kept: 64 numbers per file, in the git
folder (index.minhash.json, never tracked). The overlap of two files is the share of the 64 positions where they
agree, an estimate of how much their shingle sets overlap. Silent when no other file is stored yet.
Why: card 192 (index.bloom x trim.novel, heterosis): an estimate of near-duplicate overlap, where a bloom answers
only seen or not. Parents: index.bloom (card 40, the seen test) and trim.novel (card 63, the cut of repeats).
Cost every session: disk only, 64 numbers per file (about 1 KB for 64 files); nothing at start (not measured).
Quality floor (card 192): no exact copy is called new (an exact copy scores 1.00). Kill test: a 90% copy under 70%
on 20 pairs.
Measured: not measured.
Builds the core only: no normalization beyond lowercasing and no stop-word removal.
"""

from __future__ import annotations

import hashlib
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

RECORD, SEEDS, WIDTH = "index.minhash.json", 64, 5


def minhash_sig(text: str) -> list:
    words = text.lower().split()
    shingles = {" ".join(words[i:i + WIDTH]) for i in range(max(1, len(words) - WIDTH + 1))}
    return [min(int.from_bytes(hashlib.blake2b(s.encode("utf-8", "replace"), digest_size=8,
                                                 salt=seed.to_bytes(16, "little")).digest(), "big")
                for s in shingles) for seed in range(SEEDS)]


def minhash_overlap(a: list, b: list) -> float:
    return sum(x == y for x, y in zip(a, b)) / SEEDS


def minhash_run(top: Path, path: Path):
    """(overlap, rel) of the best stored file, or None; then this file's signature is stored."""
    rel = path.relative_to(top).as_posix()
    sig = minhash_sig(path.read_text(encoding="utf-8", errors="replace"))
    record = kit.load(top, RECORD)
    best = max(((minhash_overlap(sig, other), name) for name, other in record.items() if name != rel),
               default=None)
    record[rel] = sig
    kit.save(top, RECORD, record)
    return best


def minhash_cli(argv: list) -> int:
    path = Path(argv[0]).resolve()
    if not path.is_file():
        print(f"index.minhash: no such file: {argv[0]}")
        return 2
    top = kit.root({"cwd": str(path.parent)}).resolve()
    best = minhash_run(top, path)
    if best:
        print(f"{best[0]:.2f} {best[1]}")
    return 0


def selftest() -> int:
    top, bad = kit.sandbox().resolve(), []
    words = [f"w{(i * 37) % 211}x{i % 13}" for i in range(400)]
    (top / "a.md").write_text(" ".join(words), encoding="utf-8")
    if minhash_run(top, top / "a.md") is not None:
        bad.append("the first file had a match")
    (top / "copy.md").write_text(" ".join(words), encoding="utf-8")
    got = minhash_run(top, top / "copy.md")
    if not got or got[0] != 1.0:
        bad.append(f"an exact copy scored {got}")
    near = [w if i % 40 else f"zz{i}" for i, w in enumerate(words)]
    (top / "near.md").write_text(" ".join(near), encoding="utf-8")
    got = minhash_run(top, top / "near.md")
    if not got or got[0] < 0.7:
        bad.append(f"a copy with 2.5% of words changed scored {got}")
    (top / "far.md").write_text(" ".join(f"other{i}q{i % 7}" for i in range(400)), encoding="utf-8")
    got = minhash_run(top, top / "far.md")
    if not got or got[0] > 0.2:
        bad.append(f"unrelated text scored {got}")
    return kit.report("index.minhash", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else sys.exit(minhash_cli(sys.argv[1:2] or [""]))
