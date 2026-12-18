"""Pass 1 of idea triage: list lines that look like open ideas. No scoring.
Usage: python3 -I scan.py FILE_OR_DIR [--cap N]   (default cap 15 per file; exact duplicate lines dropped)
Prints: path:line: text. Text files only (.md .txt .py .csv .json .tex .html .log)."""
import os
import re
import sys

MARK = re.compile(r"(open question|unproven|unproved|conjecture|we predict|prediction|falsif|unpursued|"
                  r"not yet (?:tested|verified|checked|run|proved)|to be (?:tested|checked|verified|proved)|"
                  r"could be tested|would test|check whether|verify that|hypothesis|discrepanc|inconsisten|"
                  r"mismatch|contradict|surpris|unexpected|anomal|counterexample|hard-?coded|circular|"
                  r"by construction)", re.I)
EXT = {".md", ".txt", ".py", ".csv", ".json", ".tex", ".html", ".log"}


def files(p):
    if os.path.isfile(p):
        yield p
        return
    for d, _, fs in os.walk(p):
        for f in sorted(fs):
            if os.path.splitext(f)[1].lower() in EXT:
                yield os.path.join(d, f)


def main(a):
    if len(a) < 2:
        print(__doc__)
        return 2
    cap = int(a[a.index("--cap") + 1]) if "--cap" in a else 15
    seen, total = set(), 0
    for f in files(a[1]):
        n = 0
        for i, line in enumerate(open(f, encoding="utf-8", errors="replace"), 1):
            t = " ".join(line.split())
            if t and MARK.search(t) and t.lower() not in seen and n < cap:
                seen.add(t.lower())
                print(f"{f}:{i}: {t[:240]}")
                n += 1
                total += 1
    print(f"-- {total} candidate lines (unscored)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
