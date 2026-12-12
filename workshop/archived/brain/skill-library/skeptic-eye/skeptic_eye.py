"""skeptic-eye - grade each claim's strength by its evidence markers (backs the skeptic-eye skill).

Every sentence gets two numbers. STATED confidence: absolutes and certainty words (obviously, never, always, will,
must, !). EVIDENCE: numbers with units, a named source or file, a test / measurement verb, a sample size, a
[REAL: ...] label - minus hearsay ("they say", "people think") and vague filler (somehow, etc.). Grade A-F is the
evidence score; the GAP (stated minus evidence) ranks the claims a skeptic attacks first. Heuristic marker lists.

    python skeptic_eye.py report.md
    python skeptic_eye.py --selftest
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(SK / "pov-core"))
from pov_core import load_subject, view, run_cli, report, PROBES, sentences, words, numbers_with_units  # noqa: E402

KINDS = {"text", "plan"}
SURE = {"obviously", "clearly", "certainly", "definitely", "never", "always", "will", "must", "proven", "guaranteed",
        "undeniably", "everyone", "nobody", "every", "impossible", "sure"}
HEDGE = {"maybe", "perhaps", "might", "could", "possibly", "roughly", "about", "seems", "likely", "suggests", "may"}
MEASURE = {"measured", "tested", "backtest", "backtested", "verified", "replicated", "holdout", "sample", "counted",
           "logged", "ran", "selftest", "checked", "observed", "p", "ci", "confidence", "settled", "scored"}
SOURCE = re.compile(r"\[REAL[^\]]*\]|\b(?:from|according to|per|source|via|see)\s+[A-Z\w]|\w+\.(?:py|md|csv|json)\b|"
                    r"https?://|\bn\s*=\s*\d+|#\d+\b")
HEARSAY = re.compile(r"\b(?:they say|people (?:say|think)|it is said|everyone knows|somehow|etc\.?|rumou?r)", re.I)
GRADES = "FEDCBA"


def grade_claim(s):
    ws = words(s)
    sure = sum(w in SURE for w in ws) + s.count("!")
    hedge = sum(w in HEDGE for w in ws)
    nums = [n for n in numbers_with_units(s) if not (1900 <= n[0] <= 2100 and not n[1])]
    ev = min(2, len(nums)) + 2 * bool(SOURCE.search(s)) + min(2, sum(w in MEASURE for w in ws))
    ev -= 2 * len(HEARSAY.findall(s))
    stated = max(0, 1 + 2 * sure - hedge)            # a plain declarative states 1; hedges lower it
    return stated, ev, sure, hedge, len(nums)


def apply(subject, kind=None, **opts) -> dict:
    kind, value = load_subject(subject, kind)
    if kind not in KINDS:
        raise ValueError(f"skeptic-eye reads {sorted(KINDS)}, not {kind}")
    claims = [c for c in (value if kind == "plan" else sentences(value)) if re.search(r"[A-Za-z]{3}", c)]
    if not claims:
        raise ValueError("no claims to grade")
    rows = []
    for i, c in enumerate(claims, 1):
        stated, ev, sure, hedge, nn = grade_claim(c)
        g = GRADES[max(0, min(5, ev + 1))]
        gap = stated - ev                              # hearsay (negative evidence) widens the gap
        rows.append({"what": f"grade {g} gap {gap:+d}  #{i} {c[:100]} (stated {stated}, evidence {ev}: {nn} number(s), "
                             f"{sure} absolute(s), {hedge} hedge(s))", "claim": i, "grade": g, "gap": gap,
                     "stated": stated, "evidence": ev})
    rows.sort(key=lambda r: (-r["gap"], r["evidence"]))
    over = [r for r in rows if r["gap"] >= 2]
    worst = rows[0]
    summary = (f"{len(over)}/{len(claims)} claims state more than they show; most exposed #{worst['claim']} "
               f"(grade {worst['grade']}, gap {worst['gap']:+d}); grades " +
               " ".join(f"{g}:{sum(r['grade'] == g for r in rows)}" for g in "ABCDEF" if any(r['grade'] == g for r in rows)))
    return view("skeptic-eye", kind, rows, summary, overclaims=len(over),
                mean_evidence=round(sum(r["evidence"] for r in rows) / len(rows), 2))


def _selftest() -> bool:
    ok = {}
    v = apply(PROBES["text"])
    by = {r["claim"]: r for r in v["findings"]}
    ok["probe: 'crowd is always wrong!' hearsay is the most exposed claim"] = v["findings"][0]["claim"] == 7
    ok["probe: Sharpe 3.4 claim carries evidence (a number + backtest)"] = by[1]["evidence"] >= 2
    p = apply("The edge is real. Holdout Sharpe was 0.4 on n=212 trades per results.csv. "
              "It will obviously always work!")
    pg = {r["claim"]: r for r in p["findings"]}
    ok["planted: the measured holdout claim grades A or B"] = pg[2]["grade"] in "AB"
    ok["planted: the triple-absolute claim has the largest gap"] = p["findings"][0]["claim"] == 3
    ok["hedged claim states less than a bare one"] = grade_claim("It might work.")[0] < grade_claim("It works.")[0]
    ok["year numbers are not counted as evidence"] = grade_claim("In 2024 it worked.")[4] == 0
    try:
        apply(PROBES["items"])
        ok["planted bad input (items) refused"] = False
    except ValueError:
        ok["planted bad input (items) refused"] = True
    return report(ok)


def main(argv):
    return run_cli("skeptic-eye", apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
