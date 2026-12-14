"""Grades for ledger lines: one run is a lead, never a result; a derived line takes its weakest source.

    python grades.py check FILE         every line parses, measured states runs and range, no line claims more than its sources
    python grades.py results FILE       RESULT for proved/measured lines, LEAD for the rest (by the weakest grade in the chain)
    python grades.py quote FILE ID      prints the line as a result, or REFUSES (exit 1) when it is a lead
    python grades.py --selftest

Line: `id | grade | text` or `id | grade | text | from: id,id`. Grades, weakest first: open, speculation, one run,
measured(N runs, RANGE), proved. Standard library only.
"""

import re
import sys
from pathlib import Path

ORDER = ["open", "speculation", "one run", "measured", "proved"]
MEAS = re.compile(r"measured\((\d+) runs?, [^)]+\)\Z")


def rank(grade: str) -> int:
    return ORDER.index("measured" if grade.startswith("measured(") else grade)


def parse(text: str) -> tuple:
    rows, errs = {}, []
    for n, line in enumerate(text.splitlines(), 1):
        if not line.strip() or line.startswith("#"):
            continue
        p = [x.strip() for x in line.split("|")]
        if len(p) not in (3, 4) or not p[0] or (len(p) == 4 and not p[3].startswith("from:")):
            errs.append(f"line {n}: want `id | grade | text [| from: id,id]`")
            continue
        g = p[1]
        if not (g in ORDER and g != "measured") and not MEAS.match(g):
            errs.append(f"line {n}: grade {g!r} is not one of open, speculation, one run, measured(N runs, RANGE), proved")
            continue
        src = [s.strip() for s in p[3][5:].split(",") if s.strip()] if len(p) == 4 else []
        rows[p[0]] = {"grade": g, "text": p[2], "from": src, "line": n}
    return rows, errs


def effective(rows: dict, key: str, seen: tuple = ()) -> int:
    """Rank of a line: its own, or its weakest source's if lower. A cycle or a missing source counts as open."""
    if key not in rows or key in seen:
        return 0
    row = rows[key]
    return min([rank(row["grade"])] + [effective(rows, s, seen + (key,)) for s in row["from"]])


def check(text: str) -> list:
    rows, errs = parse(text)
    for key, row in rows.items():
        errs += [f"line {row['line']}: {key} built from {s}, which is not in the file" for s in row["from"] if s not in rows]
        if rank(row["grade"]) > effective(rows, key):
            errs.append(f"line {row['line']}: {key} claims {row['grade']} but its weakest source is {ORDER[effective(rows, key)]}")
    return errs


def results(text: str) -> list:
    rows, _ = parse(text)
    return [("RESULT" if effective(rows, k) >= 3 else "LEAD") + f" {k} [{ORDER[effective(rows, k)]}] {r['text']}"
            + ("" if effective(rows, k) >= 3 else "  (not a result)") for k, r in rows.items()]


def quote(text: str, key: str) -> tuple:
    rows, _ = parse(text)
    if key not in rows:
        return 1, f"REFUSED: {key} is not in the file"
    if effective(rows, key) < 3:
        return 1, f"REFUSED: {key} is a lead ({ORDER[effective(rows, key)]}), never printed as a result"
    return 0, f"RESULT {key}: {rows[key]['text']}"


def selftest() -> int:
    sample = ("a | proved | x holds\nb | measured(3 runs, 0.4-0.6) | y costs 0.5\nc | one run | z saved 9%\n"
              "d | proved | x and z | from: a, c\ne | measured(2 runs, 1-2) | w | from: a, b\n")
    rows, _ = parse(sample)
    bad = ["a line built from c did not take c's grade"] * (ORDER[effective(rows, "d")] != "one run")
    bad += ["check missed a claim above its sources"] * (not any("d claims proved" in e for e in check(sample)))
    bad += ["check refused a sound line"] * any("e claims" in e for e in check(sample))
    bad += ["check passed measured with no runs"] * (not check("m | measured | y\n"))
    bad += ["one run printed as a result"] * any(x.startswith("RESULT c") or x.startswith("RESULT d") for x in results(sample))
    bad += ["quote of one run not refused"] * (quote(sample, "c")[0] != 1)
    bad += ["quote of proved refused"] * (quote(sample, "a")[0] != 0)
    bad += ["silent case: a clean file gave errors"] * bool(check("a | proved | t\nb | open | q | from: a\n"))
    for item in bad:
        print("  " + item)
    print("ledger.grades FAILED" if bad else "ledger.grades OK")
    return 1 if bad else 0


def main(argv: list) -> int:
    if argv[:1] == ["--selftest"]:
        return selftest()
    if len(argv) < 2 or argv[0] not in ("check", "results", "quote"):
        print(__doc__)
        return 2
    text = Path(argv[1]).read_text(encoding="utf-8")
    if argv[0] == "check":
        errs = check(text)
        print("\n".join(errs) or "grades OK")
        return 1 if errs else 0
    if argv[0] == "results":
        print("\n".join(results(text)))
        return 0
    code, said = quote(text, argv[2] if len(argv) > 2 else "")
    print(said)
    return code


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
