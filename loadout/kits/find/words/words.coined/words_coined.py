"""Lists backticked terms used on 3+ pages that the README "Words" table does not define, for the owner to add.

    python -S -B .claude/hooks/words_coined.py [repo]
    python words_coined.py --selftest

Reads tracked .md pages. A term is a single word or an a.b name in backticks (file names such as `x.py` are not
terms). The Words table is the rows `| word | means |` under a README.md heading that holds "Words". Prints
each candidate with its page count, most used first.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)]
if not (HERE / "hookkit.py").is_file() and HERE.parent.name != ".claude":      # beside decides; in GithubMaster the kit's folder, after the standard library
    sys.path += [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

TERM = re.compile(r"`([A-Za-z_][\w-]{2,}(?:\.[A-Za-z_][\w-]*)?)`")
FILES = {"py", "md", "json", "js", "ts", "txt", "sh", "toml", "yml", "yaml", "jsonl", "cfg", "ini", "lock", "html", "css"}
PAGES = 3


def defined(readme: str) -> set:
    words, inside = set(), False
    for line in readme.splitlines():
        if line.startswith("#"):
            inside = "words" in line.lower()
        elif inside and line.startswith("|"):
            cell = line.split("|")[1].strip().strip("`").strip().lower()
            if cell and not set(cell) <= set("-: "):
                words.add(cell)
    return words


def coined(top: Path) -> list:
    pages = [f for f in kit.git(top, "ls-files").splitlines() if f.endswith(".md")]
    seen = {}
    for f in pages:
        try:
            text = (top / f).read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        for term in set(TERM.findall(text)):
            if term.rsplit(".", 1)[-1].lower() not in FILES or "." not in term:
                seen.setdefault(term, set()).add(f)
    try:
        known = defined((top / "README.md").read_text(encoding="utf-8", errors="replace"))
    except OSError:
        known = set()
    return sorted(((len(p), t) for t, p in seen.items() if len(p) >= PAGES and t.lower() not in known),
                  key=lambda r: (-r[0], r[1]))


def selftest() -> int:
    top = kit.sandbox()
    (top / "README.md").write_text("# T\n\n## Words\n\n| word | means |\n|---|---|\n| `kit` | a thing |\n"
                                   "\n## Other\n\n| `stray` | x |\n", encoding="utf-8")
    for i in range(3):
        (top / f"p{i}.md").write_text("uses `kit` and `gizmo` and `abc.def` and `x.py` and `rare`\n" * (i + 1),
                                      encoding="utf-8")
    (top / "p0.md").write_text("`gizmo` `abc.def` `x.py` `kit` `stray`\n", encoding="utf-8")
    kit.git(top, "add", ".")
    got = dict((t, n) for n, t in coined(top))
    bad = ["gizmo missing or wrong count"] * (got.get("gizmo") != 3) + ["abc.def missing"] * ("abc.def" not in got)
    bad += ["defined word listed"] * ("kit" in got) + ["file name listed"] * ("x.py" in got)
    bad += ["rare word listed"] * ("rare" in got)
    words = defined("## Words\n| word | means |\n|:---|---|\n| `Kit` | a |\n|  | blank |\n")
    bad += [f"the table's header rule or a blank cell was taken as a word: {sorted(words)}"] * (words != {"word", "kit"})
    for i in range(3):
        if True:
            (top / f"q{i}.md").write_text("".join(f"`{n}` `x`\n" for n in ("cfg.json", "doc.md", "run.sh", "pkg.mod")), encoding="utf-8")
    kit.git(top, "add", ".")
    got = dict((t, n) for n, t in coined(top))
    bad += ["a file name was listed as a term"] * any(n in got for n in ("cfg.json", "doc.md", "run.sh"))
    bad += ["pkg.mod, a name with a dot that is no file, was not listed"] * ("pkg.mod" not in got)
    return kit.report("WORDS COINED", bad)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    ask = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ask.add_argument("repo", nargs="?", default=".")
    rows = coined(Path(ask.parse_args().repo).resolve())
    print(f"[words] {len(rows)} term(s) on {PAGES}+ pages, not in the README Words table:")
    print("\n".join(f"  {n:3d} pages  `{t}`" for n, t in rows))
