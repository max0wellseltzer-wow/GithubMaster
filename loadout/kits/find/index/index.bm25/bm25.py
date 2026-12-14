"""index.bm25: ranks the sections of the markdown notes by BM25 for a query, where index.words lists them unranked.

Card 183, bred from index.words x information-retrieval-scientist (heterosis): the words index says which notes hold a
word; BM25 says which section answers best. Its floor is the recall of index.words.

    python -B bm25.py "<words>" [-n 5] [--root DIR]    prints "path:line score" for the top sections, nothing when none match
    python -B bm25.py --selftest

A section is a markdown heading and the lines under it, up to the next heading. Terms are lowercase letters and
digits. Constants k1 = 1.5, b = 0.75. Builds the core only: the postings are built from the files on each run and are
not kept in the index.words format. Cost every session: 0 at start; one run per query. Measured: not measured.
"""

import math
import re
import sys
import tempfile
from collections import Counter
from pathlib import Path

K1, B = 1.5, 0.75
WORD = re.compile(r"[a-z0-9]+")


def sections(root: Path) -> list:
    out = []
    for path in sorted(root.rglob("*.md")):
        if any(part.startswith(".") for part in path.relative_to(root).parts):
            continue
        start, body = 1, []
        for number, line in enumerate(path.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
            if line.startswith("#") and body:
                out.append((path, start, body))
                start, body = number, []
            body.append(line)
        if body:
            out.append((path, start, body))
    return out


def search(root: Path, query: str, n: int) -> list:
    docs = [(path, line, Counter(WORD.findall(" ".join(body).lower()))) for path, line, body in sections(root)]
    terms = WORD.findall(query.lower())
    if not docs or not terms:
        return []
    avg = sum(sum(tf.values()) for _, _, tf in docs) / len(docs) or 1.0
    scored = []
    for path, line, tf in docs:
        length = sum(tf.values())
        score = 0.0
        for term in set(terms):
            if tf[term] == 0:
                continue
            df = sum(1 for _, _, other in docs if other[term])
            idf = math.log((len(docs) - df + 0.5) / (df + 0.5) + 1)
            score += idf * tf[term] * (K1 + 1) / (tf[term] + K1 * (1 - B + B * length / avg))
        if score > 0:
            scored.append((score, str(path), line))
    scored.sort(key=lambda row: (-row[0], row[1], row[2]))
    return [(path, line, score) for score, path, line in scored[:n]]


def selftest() -> int:
    root = Path(tempfile.mkdtemp())
    (root / "retry.md").write_text("# Retry\nthe retry budget caps every retry at three tries\n# Other\nunrelated words\n",
                                   encoding="utf-8")
    (root / "color.md").write_text("# Palette\nthe palette is amber and teal\n", encoding="utf-8")
    bad = []
    top = search(root, "retry budget", 5)
    bad += ["the right section was not first"] * (not top or Path(top[0][0]).name != "retry.md" or top[0][1] != 1)
    bad += ["a query with no match printed hits"] * (search(root, "zebra", 5) != [])
    bad += ["-n was not honoured"] * (len(search(root, "the", 1)) != 1)
    bad += ["scores were not in order"] * any(a[2] < b[2] for a, b in zip(top, top[1:]))
    print("INDEX BM25 FAILED" if bad else "INDEX BM25 OK")
    for item in bad:
        print("  " + item)
    return 1 if bad else 0


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["--selftest"]:
        sys.exit(selftest())
    root, n = Path.cwd(), 5
    if "--root" in a:
        root = Path(a[a.index("--root") + 1])
        del a[a.index("--root"):a.index("--root") + 2]
    if "-n" in a:
        n = int(a[a.index("-n") + 1])
        del a[a.index("-n"):a.index("-n") + 2]
    if len(a) != 1:
        sys.exit('usage: bm25.py "<words>" [-n 5] [--root DIR] | --selftest')
    for path, line, score in search(root, a[0], n):
        print(f"{Path(path).relative_to(root).as_posix()}:{line} {score:.3f}")
