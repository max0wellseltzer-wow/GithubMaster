"""Refuses a packet that uses a coined term the codebook lacks.

    python deltacheck.py <packet file> [--codebook F]    exit 0 clean, 1 and the missing terms, 2 on a bad file
    python deltacheck.py --selftest

A coined term is one a reader cannot take for English: a `backticked` word with no / or . in it, a snake_case or
CamelCase word, or an ALLCAPS word of 3+ letters. Plain words and fenced code are never read. A coined word written
bare (like deadclaim) is not seen: write it in backticks in a packet. Codebook default: .claude/codebook.md.
"""

import re
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parent.glob("*") if p.name == "lab.codebook"]
import codebook  # noqa: E402

TERM = re.compile(r"`([A-Za-z][\w-]{1,39})`|\b([a-z]+(?:_[A-Za-z0-9]+)+|[A-Za-z]+[a-z][A-Z]\w*|[A-Z]{3,})\b")


def missing(text: str, terms: dict) -> list:
    text = re.sub(r"```.*?```", " ", text, flags=re.S)
    seen = [(m[1] or m[2]) for m in TERM.finditer(text)]
    return sorted({t for t in seen if t.lower() not in terms})


def selftest() -> int:
    d, bad = Path(tempfile.mkdtemp()), []
    (d / "cb.md").write_text("deadclaim = a claim held by a gone session\nlane_id = a lane's number\n", encoding="utf-8")
    terms = codebook.read(d / "cb.md")
    bad += ["plain English was flagged"] * bool(missing("The quick brown fox, Fine and Well-known.", terms))
    bad += ["a known term was flagged"] * bool(missing("see `deadclaim` and lane_id", terms))
    bad += ["an unknown term was passed"] * (missing("use `ghostlane` and my_thing, also OPS", terms) != ["OPS", "ghostlane", "my_thing"])
    bad += ["fenced code was read"] * bool(missing("```\nsome_var = 1\n```", terms))
    bad += ["a path in backticks was flagged"] * bool(missing("`a/b.py`", terms))
    (d / "p.txt").write_text("uses `ghostlane`", encoding="utf-8")
    import subprocess
    run = subprocess.run([sys.executable, "-S", "-B", __file__, str(d / "p.txt"), "--codebook", str(d / "cb.md")],
                         capture_output=True, text=True)
    bad += [f"exit/out wrong: {run.returncode} {run.stdout!r}"] * (run.returncode != 1 or "ghostlane" not in run.stdout)
    for item in bad:
        print("  " + item)
    print("LAB DELTACHECK FAILED" if bad else "LAB DELTACHECK OK")
    return 1 if bad else 0


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["--selftest"]:
        sys.exit(selftest())
    cb = Path(a[a.index("--codebook") + 1]) if "--codebook" in a else Path(".claude/codebook.md")
    try:
        gone = missing(Path(a[0]).read_text(encoding="utf-8"), codebook.read(cb))
    except (OSError, IndexError):
        print("REFUSED: give a readable packet file")
        sys.exit(2)
    print("\n".join(f"not in codebook: {t}" for t in gone) or "deltacheck: clean")
    sys.exit(1 if gone else 0)
