"""A small coined word list with one-line meanings, merged into the codebook (.claude/codebook.md).

    python lex.py list                 the words
    python lex.py merge [<repo>]       adds the words the codebook lacks, one `word = meaning` line each
    python lex.py --selftest

WORDS holds `deadclaim` (card 094) and drafts for states a session keeps describing; replace the drafts with LEX's
own words. The cost is these lines in the codebook; whether they cost more real tokens than the phrases they
replace is card 008's to decide and is not run here.
"""

import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parent.glob("*") if p.name == "lab.codebook"]
import codebook  # noqa: E402

WORDS = {"deadclaim": "a claim on a file or lane held by a session that is gone",
         "halfdone": "work started and left with no note of what remains",
         "staleread": "a file read earlier that has changed since",
         "blindedit": "an edit made to a file not read in this session",
         "loopfix": "the same fix tried again with the same result",
         "coldstart": "a session beginning with an empty prompt cache",
         "dryrun": "a command run to show its effect without making it",
         "greenlie": "a check that passes without testing what it names",
         "ghostfile": "a file named in notes that no longer exists"}


def add_words(top: Path) -> int:
    path = top / codebook.FILE
    have = codebook.read(path)
    add = [f"{w} = {m}\n" for w, m in WORDS.items() if w not in have]
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as out:
        out.writelines(add)
    return len(add)


def selftest() -> int:
    top, bad = Path(tempfile.mkdtemp()), []
    bad += ["first merge count wrong"] * (add_words(top) != len(WORDS))
    bad += ["second merge added again"] * (add_words(top) != 0)
    got = codebook.read(top / codebook.FILE)
    bad += ["deadclaim missing"] * ("deadclaim" not in got)
    bad += ["words differ"] * (set(got) != set(WORDS))
    bad += ["a meaning is not one line"] * any("\n" in m or len(m) < 8 for m in WORDS.values())
    for item in bad:
        print("  " + item)
    print("LAB LEX FAILED" if bad else "LAB LEX OK")
    return 1 if bad else 0


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["--selftest"]:
        sys.exit(selftest())
    if a[:1] == ["list"]:
        print("\n".join(WORDS))
    elif a[:1] == ["merge"]:
        print(f"lex: {add_words(Path(a[1] if a[1:] else '.').resolve())} words added")
    else:
        sys.exit("usage: lex.py list | merge [<repo>] | --selftest")
