"""Notes kept terse on disk; the search index holds each note's expansion, so a plain-English query finds it.

    python sugram_index.py build <notes dir> [--codebook F] [--index F]   index every *.md note with its coined terms' meanings added
    python sugram_index.py find "<query>" [--index F] [--top N]           note names, best first
    python sugram_index.py --selftest

The notes are never changed and stay short; only the index (default .claude/sugram_index.json) grows, by each term's
meaning once per note that uses it. Codebook form `term = meaning`, read by lab.codebook's codebook.read (copied beside
this file by install.py). Ranking: shared words (lower case, plural/-ed/-ing stem). Builds the core only: no
blind-set measure of "found as often as the uncompressed twin"; selftest checks one pair by hand.
"""

import json
import re
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents[2].glob("test/lab/lab.codebook")]
import codebook  # noqa: E402

STOP = {"the", "a", "an", "of", "to", "is", "and", "in", "that", "for", "by", "it", "on", "be", "or", "with", "as", "this"}


def words(text: str) -> list:
    out = []
    for w in re.findall(r"[a-z0-9]+", text.lower()):
        w = re.sub(r"(ing|ed|es|s)$", "", w) if len(w) > 4 else w
        if w not in STOP:
            out.append(w)
    return out


def expansion(text: str, terms: dict) -> str:
    held = set(re.findall(r"[a-z0-9_]+", text.lower()))
    return text + "\n" + "\n".join(m for t, m in terms.items() if t in held)


def build(notes: Path, terms: dict) -> dict:
    return {p.name: words(expansion(p.read_text(encoding="utf-8"), terms)) for p in sorted(notes.glob("*.md"))}


def find(index: dict, query: str, top: int = 5) -> list:
    q = set(words(query))
    ranked = sorted(((len(q & set(ws)), name) for name, ws in index.items()), key=lambda x: (-x[0], x[1]))
    return [name for score, name in ranked if score][:top]


def selftest() -> int:
    d, bad = Path(tempfile.mkdtemp()), []
    (d / "a.md").write_text("deadclaim on lane 3: release it.\n", encoding="utf-8")
    (d / "b.md").write_text("cache warm at start: yes.\n", encoding="utf-8")
    (d / "cb.txt").write_text("deadclaim = a claim held by a session that is gone\n", encoding="utf-8")
    terms = codebook.read(d / "cb.txt")
    plain, wide = build(d, {}), build(d, terms)
    q = "which claim was left by a session that is gone"
    bad += ["plain index found it (test is void)"] * (find(plain, q) != [])
    bad += ["expansion did not find the note"] * (find(wide, q)[:1] != ["a.md"])
    bad += ["note text changed"] * ((d / "a.md").read_text(encoding="utf-8") != "deadclaim on lane 3: release it.\n")
    bad += ["unrelated query matched"] * bool(find(wide, "zebra migration"))
    bad += ["wrong note won"] * (find(wide, "cache at start")[:1] != ["b.md"])
    for item in bad:
        print("  " + item)
    print("INDEX SUGRAM FAILED" if bad else "INDEX SUGRAM OK")
    return 1 if bad else 0


if __name__ == "__main__":
    a = sys.argv[1:]
    opt = lambda k, d=None: a[a.index(k) + 1] if k in a else d
    idx = Path(opt("--index", ".claude/sugram_index.json"))
    if a[:1] == ["--selftest"]:
        sys.exit(selftest())
    try:
        if a[:1] == ["build"] and len(a) > 1:
            built = build(Path(a[1]), codebook.read(Path(opt("--codebook", ".claude/codebook.md"))))
            idx.parent.mkdir(parents=True, exist_ok=True)
            idx.write_text(json.dumps(built), encoding="utf-8")
            print(f"sugram_index: {len(built)} notes, {idx.stat().st_size} bytes -> {idx}")
        elif a[:1] == ["find"] and len(a) > 1:
            print("\n".join(find(json.loads(idx.read_text(encoding="utf-8")), a[1], int(opt("--top", 5)))))
        else:
            sys.exit("usage: sugram_index.py build|find|--selftest")
    except (OSError, ValueError) as err:
        sys.exit(f"REFUSED: {err}")
