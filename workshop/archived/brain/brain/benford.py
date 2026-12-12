"""Benford forensics: do the numbers in the brain's notes have the leading digits that honest counts have?

Real quantities that span several orders of magnitude (file counts, tokens, seconds, bytes) begin with 1 about 30% of the
time and with 9 about 5% (Benford's law). Invented numbers, and numbers rounded to taste, do not. This reads every number
in the brain's notes, drops the ones that are not quantities (dates, times, years, ids such as #41, D192, GT10, LP-004,
commit shas, versions, ordinals, list numbers) and compares first-digit distributions with Benford. The whole brain
(tens of thousands of numbers) is judged by Nigrini's mean absolute deviation (MAD): under 0.006 close, to 0.012
acceptable, to 0.015 marginal, above 0.015 nonconformity. A single note is judged by a chi-square test with 8 degrees
of freedom, because MAD bands assume large samples and a 50-number note is mostly sampling noise (the council of
2026-11-05 predicted that, and an honest note, savings/2026-11-02_context-rent.md, proved it: MAD 0.044, chi-square
9.9, no flag): "fits" under 20.09 (p 0.01), "look" to 26.12 (p 0.001), "flag" above. A flag is a reason to look, not
a verdict: a note full of percentages in one band deviates for innocent reasons. Report only.

Usage: python -I -B brain/benford.py [--min N] [--top K] [--units] [--selftest]
       python -I -B brain/benford.py --note REL [--units]      one note: its verdict, sample size, digits and commonest values
Writes brain/library/benford.tsv (one row per note with at least N numbers, default 30) and prints the whole brain's
line, then the K most deviant notes (default 10). --units keeps only measured quantities: a number followed by a unit
(bytes, KB, MB, GB, tokens, s, ms, minutes, hours, days, %, files, lines, notes, commits, rows ...) or preceded by $,
which is what the council of 2026-11-05 asked for; the sample is smaller and the verdicts are about measurements only.
"""
import math
import pathlib
import sys
import re

ROOT = pathlib.Path(__file__).resolve().parent
SKIP = ("_archive/", "_me/", "_sleep/", "library/texts/", "handoffs/archive/")
NOT_A_QUANTITY = re.compile(
    r"\d{4}-\d{2}-\d{2}(?:[T_ ]\d{2}:?\d{2}(?::\d{2})?)?"  # dates, with or without a time
    r"|\b\d{1,2}:\d{2}(?::\d{2})?\b"  # clock times
    r"|\b(?=[0-9a-f]*[a-f])[0-9a-f]{7,64}\b"  # commit shas and hashes (hex with at least one letter)
    r"|\b(?:19|20)\d{2}\b"  # years
    r"|(?:#|GT|D|LP-|PR ?#?|v|S|G)\d+(?:\.\d+)*\b"  # ids: #41, GT10, D192, LP-004, v3, S53
    r"|\b\d+\.\d+\.\d+\b"  # versions
    r"|\b\d+(?:st|nd|rd|th)\b"  # ordinals
    r"|^\s*\d+\.\s"  # list numbers at the start of a line
    r"|session_[0-9A-Za-z]+",
    re.M)
NUMBER = re.compile(r"(?<![\w.])(\d{1,3}(?:,\d{3})+|\d+)(\.\d+)?(?![\w.])")
UNIT = (r"(?:%|USD|bytes?|B|KB|MB|GB|TB|tokens?|tok|ms|s|sec|secs|seconds?|min|mins|minutes?|h|hours?|d|days?|weeks?|"
        r"files?|lines?|notes?|commits?|calls?|items?|skills?|rows?|words?|chars?|pages?|cards?|tests?|runs?|sessions?|prompts?|dollars?)")
UNIT_NUMBER = re.compile(r"(?:(?<![\w.])\$\s?(\d{1,3}(?:,\d{3})+|\d+)(\.\d+)?(?![\w.]))"
                         r"|(?:(?<![\w.])(\d{1,3}(?:,\d{3})+|\d+)(\.\d+)?\s?" + UNIT + r"(?!\w))")
EXPECTED = {d: math.log10(1 + 1 / d) for d in range(1, 10)}
BANDS = ((0.006, "close"), (0.012, "acceptable"), (0.015, "marginal"), (float("inf"), "nonconformity"))


def values(text, units=False):
    """The quantities in a text as strings: integers of 10 or more and any number with a decimal part; with units, only
    numbers carrying a unit or a leading $."""
    text = NOT_A_QUANTITY.sub(" ", text)
    out = []
    if units:
        for m in UNIT_NUMBER.finditer(text):
            whole, frac = (m.group(1) or m.group(3)).replace(",", ""), m.group(2) or m.group(4)
            out.append(whole + (frac or ""))
        return out
    for m in NUMBER.finditer(text):
        whole, frac = m.group(1).replace(",", ""), m.group(2)
        if int(whole) >= 10 or frac:
            out.append(whole + (frac or ""))
    return out


def numbers(text, units=False):
    """Leading digits of the quantities in a text."""
    out = []
    for v in values(text, units):
        lead = v.lstrip("0.")
        if lead:
            out.append(int(lead[0]))
    return out


def mad(digits):
    n = len(digits)
    obs = {d: digits.count(d) / n for d in range(1, 10)}
    return sum(abs(obs[d] - EXPECTED[d]) for d in range(1, 10)) / 9, obs


def band(m):
    return next(name for limit, name in BANDS if m < limit)


def chi2(digits):
    """Chi-square against Benford, 8 degrees of freedom: 20.09 is p 0.01, 26.12 is p 0.001."""
    n = len(digits)
    return sum((digits.count(d) - n * EXPECTED[d]) ** 2 / (n * EXPECTED[d]) for d in range(1, 10))


def verdict(n, x, m):
    """Under 500 numbers the chi-square decides (MAD bands assume large samples); from 500 the MAD bands decide
    (chi-square flags trivial deviations once n is large, Nigrini's excess-power problem)."""
    if n >= 500:
        return "fits" if m < 0.012 else ("look" if m < 0.015 else "flag")
    return "fits" if x < 20.09 else ("look" if x < 26.12 else "flag")


def notes(root):
    for p in sorted(root.rglob("*.md")):
        rel = p.relative_to(root).as_posix()
        if not rel.startswith(SKIP):
            yield rel, p.read_text(encoding="utf8", errors="replace")


def one(root, rel, units=False):
    """One note, in full: sample size, verdict, digit table and the commonest values, so a flag can be judged by eye."""
    import collections
    text = (root / rel).read_text(encoding="utf8", errors="replace")
    vals = values(text, units)
    d = numbers(text, units)
    print(f"{rel}: {len(d)} quantities" + (" with units" if units else "") + f", {len(set(vals))} distinct")
    if len(d) < 5:
        print("  too few to judge (the whole brain is the only sample large enough to trust)")
        return
    m, obs = mad(d)
    x = chi2(d)
    print(f"  verdict {verdict(len(d), x, m)}: chi-square {x:.1f} (20.09 is p 0.01, 26.12 is p 0.001; decides under 500 numbers), MAD {m:.4f} ({band(m)}; decides from 500 numbers)"
          + ("" if len(d) >= 30 else "; under 30 numbers: indicative only"))
    print("  digit   " + " ".join(f"{dd:>5}" for dd in range(1, 10)))
    print("  seen    " + " ".join(f"{obs[dd]:5.2f}" for dd in range(1, 10)))
    print("  Benford " + " ".join(f"{EXPECTED[dd]:5.2f}" for dd in range(1, 10)))
    print("  commonest values: " + ", ".join(f"{v} x{n}" for v, n in collections.Counter(vals).most_common(8)))


def report(root, least=30, top=10, units=False):
    rows, whole = [], []
    for rel, text in notes(root):
        d = numbers(text, units)
        whole += d
        if len(d) >= least:
            m, obs = mad(d)
            rows.append((chi2(d), len(d), rel, obs[1], m))
    rows.sort(reverse=True)
    out = root / "library" / ("benford_units.tsv" if units else "benford.tsv")
    out.write_text("note\tnumbers\tchi2\tmad\tverdict\tshare_starting_with_1\n" + "".join(
        f"{rel}\t{n}\t{x:.1f}\t{m:.4f}\t{verdict(n, x, m)}\t{s:.2f}\n" for x, n, rel, s, m in rows), encoding="utf8", newline="\n")
    if whole:
        m, obs = mad(whole)
        print(f"WHOLE BRAIN  {len(whole)} quantities{' with units' if units else ''} in {sum(1 for _ in notes(root))} notes  MAD {m:.4f} {band(m)}  "
              f"digits 1..9: " + " ".join(f"{obs[d]:.2f}" for d in range(1, 10)))
        print(f"             Benford expects " + " ".join(f"{EXPECTED[d]:.2f}" for d in range(1, 10)))
    flagged = sum(1 for x, n, rel, s, m in rows if verdict(n, x, m) == "flag")
    print(f"{len(rows)} notes with at least {least} quantities, {flagged} flagged; the {min(top, len(rows))} most deviant by chi-square (see library/{out.name}):")
    for x, n, rel, s, m in rows[:top]:
        print(f"  {verdict(n, x, m):5}  chi2 {x:7.1f}  MAD {m:.4f}  {n:5} numbers  {s:.2f} start with 1  {rel}")
    return rows


def selftest():
    fails = []
    m, _ = mad(numbers(" ".join(str(2 ** k) for k in range(300))))
    if not m < 0.006:
        fails.append(f"powers of two are close to Benford, MAD {m:.4f}")
    m2, _ = mad(numbers(" ".join(str(n) for n in range(10, 100)) * 3))
    if not m2 > 0.015:
        fails.append(f"a flat 10..99 is nonconformity, MAD {m2:.4f}")
    got = numbers("on 2026-11-05 at 13:57 commit a9f9581e D192 GT10 #41 v3 LP-004 2019 1st 1000000\n3. a list item")
    if got != [1]:
        fails.append(f"dates, times, shas, ids, years, ordinals and list numbers are not quantities; 1000000 is: {got}")
    got = numbers("272 memory files, 139.5 s, 1,220 skills, 0.4 s, 7 items, 3.9 GB")
    if got != [2, 1, 1, 4, 3]:
        fails.append(f"quantities keep their leading digit: {got}")
    got = numbers("272 memory files, 139.5 s, 30%, 3.9 GB, 42 of them, $100,000, 55 lines, 12 unrelated", units=True)
    if got != [1, 3, 3, 1, 5]:
        fails.append(f"with --units only measured quantities count (139.5 s, 30%, 3.9 GB, $100,000, 55 lines): {got}")
    small = numbers(" ".join(str(2 ** k) for k in range(50)))
    flat = numbers(" ".join(str(n) for n in range(10, 100)) * 3)
    big = numbers(" ".join(str(3 ** k) for k in range(1000)))
    if verdict(len(small), chi2(small), mad(small)[0]) != "fits" or verdict(len(flat), chi2(flat), mad(flat)[0]) != "flag":
        fails.append(f"under 500 numbers chi-square decides: fifty powers of two fit ({chi2(small):.1f}), a flat 10..99 flags")
    if verdict(len(big), chi2(big), mad(big)[0]) != "fits":
        fails.append(f"from 500 numbers the MAD bands decide: a thousand powers of three fit (chi2 {chi2(big):.1f}, MAD {mad(big)[0]:.4f})")
    for f in fails:
        print("FAIL", f)
    print("selftest", "OK 7/7" if not fails else f"FAIL {7 - len(fails)}/7")
    return 1 if fails else 0


if __name__ == "__main__":
    a = sys.argv[1:]
    if a == ["--selftest"]:
        sys.exit(selftest())
    units = "--units" in a
    if "--note" in a:
        one(ROOT, a[a.index("--note") + 1], units)
        sys.exit(0)
    least = int(a[a.index("--min") + 1]) if "--min" in a else 30
    top = int(a[a.index("--top") + 1]) if "--top" in a else 10
    report(ROOT, least, top, units)
