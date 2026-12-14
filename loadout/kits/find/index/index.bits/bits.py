"""index.bits: rerank a shortlist of chunks by the popcount distance between 128-bit codes hashed from words and trigrams.

    python bits.py "query words" path [path ...]     chunks of 30 lines (step 15) of the files, nearest first, top 10
    python bits.py --selftest

code(text): every word (weight 2) and every letter trigram (weight 1) of the text is hashed (blake2b, 16 bytes); each of the
128 bit positions votes +weight for a 1 and -weight for a 0; the code keeps the sign of each vote (a simhash). No embedding
model: whether this keeps the right chunk near the top is the experiment. dist(a, b) = popcount(a xor b), `int.bit_count`
with a `bin().count` fallback for an older Python. A code is 16 bytes a chunk, made when the shortlist is read.
Builds the core only: pure Python, no compiled popcount, no stored codes.
"""

from __future__ import annotations

import hashlib
import re
import sys
from pathlib import Path

BITS, WINDOW, STEP = 128, 30, 15
WORD = re.compile(r"[a-z0-9_]{2,}")


def features(text: str):
    flat = " ".join(WORD.findall(text.lower()))
    for word in set(flat.split()):
        yield word, 2
    for tri in {flat[i:i + 3] for i in range(len(flat) - 2)}:
        yield tri, 1


def code(text: str) -> int:
    votes = [0] * BITS
    for feature, weight in features(text):
        h = int.from_bytes(hashlib.blake2b(feature.encode(), digest_size=BITS // 8).digest(), "big")
        for i, bit in enumerate(format(h, f"0{BITS}b")):
            votes[i] += weight if bit == "1" else -weight
    return int("".join("1" if v > 0 else "0" for v in votes), 2)


try:
    (0).bit_count()
    popcount = lambda x: x.bit_count()          # noqa: E731
except AttributeError:                          # Python before 3.10
    popcount = lambda x: bin(x).count("1")      # noqa: E731


def rerank(query: str, chunks: list) -> list:
    """[(distance, label)] nearest first, for chunks = [(label, text)]; [] for a query with no word."""
    if not WORD.search(query.lower()):
        return []
    q = code(query)
    return sorted((popcount(q ^ code(text)), label) for label, text in chunks)


def split(path: Path) -> list:
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    return [(f"{path}:{a + 1}-{min(a + WINDOW, len(lines))}", "\n".join(lines[a:a + WINDOW])) for a in range(0, max(1, len(lines) - STEP), STEP)]


def selftest() -> int:
    topic = ["the trigram index maps three letter pieces to the files that hold them in sqlite",
             "build the trigram index then look up files by three letter pieces",
             "an index of trigrams answers which files hold a word"]
    decoys = [f"the weather was {w} and the harbour boats sailed past {n} lighthouses before evening" for n, w in
              enumerate(["cold", "warm", "grey", "bright", "windy", "still", "wet", "dry", "foggy", "clear"] * 2)]
    chunks = [("hit", topic[0])] + [(f"decoy{n}", t) for n, t in enumerate(decoys)] + [("near", topic[1])]
    got = [label for _, label in rerank("which files hold this trigram index word", chunks)]
    bad = []
    bad += [f"right chunk not in top 3: {got[:5]}"] * (not {"hit", "near"} <= set(got[:3]))
    bad += ["code not 128 bits"] * (not 0 <= code("abc def") < 1 << BITS)
    bad += ["code not repeatable"] * (code("trigram index") != code("trigram index"))
    bad += ["popcount wrong"] * (popcount(0b1011) != 3 or bin(0b1011).count("1") != 3)
    bad += ["spoke on a query with no word"] * (rerank("? !", chunks) != [])
    bad += ["identical text not nearest"] * (rerank(topic[2], chunks + [("same", topic[2])])[0][1] != "same")
    print("\n".join("  " + b for b in bad) + ("\n" if bad else "") + ("index.bits FAILED" if bad else "index.bits OK"))
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    if len(sys.argv) < 3:
        sys.exit("usage: bits.py \"query words\" path [path ...]")
    pool = [c for p in sys.argv[2:] if Path(p).is_file() for c in split(Path(p))]
    ranked = rerank(sys.argv[1], pool)[:10]
    print("\n".join(f"{label}  {d}" for d, label in ranked), end="\n" if ranked else "")
    sys.exit(0 if ranked else 1)
