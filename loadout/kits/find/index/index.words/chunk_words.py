"""Chunk names as two words from a list whose words are far apart in spelling, in place of hex.

    python chunk_words.py name <hex> [...] [--reg F]     the word name of each chunk id, kept in the registry
    python chunk_words.py check [--reg F]                exit 1 if two live chunks share a name
    python chunk_words.py --selftest

POOL is WORDS thinned so that no two words are within 2 edits (edit distance >= 3). A chunk id's number picks the
first word, then the second; when that name is held by another id the next number is tried, so no two live chunks
share a name, and the same id always gets its first name back. Registry: {name: hex}, default .claude/chunk_words.json.
Measured: not measured. Whether two words cost fewer real tokens than 8 hex characters is card 008's to decide.
"""

import json
import sys
import tempfile
from pathlib import Path

WORDS = """amber anvil aspen badge basil birch bison cairn camel cedar cider cobra comet coral crane delta drift eagle ember
fable fern finch flint forge frost gale gecko glade grove harbor hazel heron igloo iris ivory jade kayak knoll lark lemon
lilac lotus lunar maple marsh mica moss nectar nova oasis olive onyx orbit otter panda pearl pine plum quail quartz raven
reef ridge robin sable sage slate sorrel spruce stork tidal tiger topaz tulip umber vale velvet violet walnut willow wren
yarrow zebra zinc""".split()


def distance(a: str, b: str) -> int:
    row = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        prev, row = row, [i]
        for j, y in enumerate(b, 1):
            row.append(min(prev[j] + 1, row[j - 1] + 1, prev[j - 1] + (x != y)))
    return row[-1]


def pool() -> list:
    kept: list = []
    for w in sorted(set(WORDS)):
        if all(distance(w, k) >= 3 for k in kept):
            kept.append(w)
    return kept


def name(hexid: str, reg: dict) -> str:
    words, v = pool(), int(hexid, 16)
    for step in range(len(words) ** 2):
        n = v + step
        got = f"{words[n % len(words)]}-{words[n // len(words) % len(words)]}"
        if reg.get(got, hexid) == hexid:
            reg[got] = hexid
            return got
    raise SystemExit("REFUSED: every name is taken")


def selftest() -> int:
    bad, words, reg = [], pool(), {}
    bad += ["pool too small"] * (len(words) < 40)
    bad += ["two words are close"] * any(distance(a, b) < 3 for i, a in enumerate(words) for b in words[i + 1:])
    names = [name(f"{i * 7919:08x}", reg) for i in range(200)]
    bad += ["two chunks share a name"] * (len(set(names)) != 200)
    bad += ["same id got another name"] * (name(f"{7919:08x}", reg) != names[1])
    n = len(words)
    first = name("0", {})
    bad += ["a held name was reused"] * (name(f"{n * n:x}", {first: "0"}) == first or name("0", {first: "ff"}) == first)
    bad += ["distance wrong"] * (distance("kitten", "sitting") != 3)
    for item in bad:
        print("  " + item)
    print("INDEX WORDS FAILED" if bad else "INDEX WORDS OK")
    return 1 if bad else 0


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["--selftest"]:
        sys.exit(selftest())
    path = Path(a[a.index("--reg") + 1] if "--reg" in a else ".claude/chunk_words.json")
    try:
        reg = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}
        if a[:1] == ["name"]:
            ids = [x for x in a[1:] if x != "--reg" and x != str(path)]
            for h in ids:
                print(h, name(h, reg))
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps(reg, indent=1), encoding="utf-8")
        elif a[:1] == ["check"]:
            dup = len(reg) != len(set(reg))
            print("chunk_words: ok" if not dup else "two names collide")
            sys.exit(1 if dup else 0)
        else:
            sys.exit("usage: chunk_words.py name|check|--selftest")
    except (OSError, ValueError) as err:
        sys.exit(f"REFUSED: {err}")
