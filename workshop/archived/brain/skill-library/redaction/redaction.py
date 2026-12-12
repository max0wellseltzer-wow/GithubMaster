"""redaction - black out all numbers and count the claims that depend on them (backs the redaction skill).

Every number (with its unit) becomes a block. A numeric claim DEPENDS on its number when, after redaction, the block
is the claim's predicate - it follows is/was/are/were/of/at/=/by/to/about/around/maybe/only/over/under/than/":" -
or fewer than three content words are left. Otherwise the number DECORATES a claim that still stands. Claims with
no number stand untouched. The share of all claims that collapse is the text's dependence on its numbers.

    python redaction.py <file|text> [--json]
    python redaction.py --selftest
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):          # survey 2026-10-24: the cp1252 console crashed on the block character
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

SK = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(SK / "pov-core"))
from pov_core import PROBES, STOP, load_subject, report, run_cli, sentences, view, words  # noqa: E402

KINDS = {"text", "plan"}
BLOCK = "██"
NUM = re.compile(r"[-+$]?\d[\d,]*(?:\.\d+)?(?:\s*(?:%|bps\b|bp\b|x\b|k\b|m\b|ms\b|s\b|h\b|days?\b|years?\b))?", re.I)
PRED = re.compile(r"\b(is|was|are|were|of|at|by|to|about|around|maybe|only|over|under|than|be|hit|reached|equals?)\s*" + BLOCK
                  + r"|[=:]\s*" + BLOCK, re.I)


def apply(subject, kind=None, **opts) -> dict:
    k, val = load_subject(subject, kind)
    if k not in KINDS:
        raise ValueError(f"redaction reads text, not {k}")
    sents = sentences(". ".join(val) if k == "plan" else val)
    if not sents:
        raise ValueError("empty text")
    findings, dep, deco, free, out = [], 0, 0, 0, []
    for s in sents:
        red, n = NUM.subn(BLOCK, s)
        out.append(red)
        if n == 0:
            free += 1
            continue
        left = [w for w in words(red) if w not in STOP and len(w) > 2]
        if PRED.search(red) or len(left) < 3:
            dep += 1
            findings.append({"what": f"COLLAPSES ({n} number{'s' * (n > 1)}): {red[:120]}", "status": "depends", "redacted": red})
        else:
            deco += 1
            findings.append({"what": f"stands    ({n} number{'s' * (n > 1)}): {red[:120]}", "status": "decorated", "redacted": red})
    findings.sort(key=lambda f: f["status"] != "depends")
    total = len(sents)
    findings.append({"what": "redacted text: " + " ".join(out)[:300], "text": " ".join(out)})
    if dep + deco == 0:
        return view("redaction", k, findings, f"no numbers in {total} sentences - nothing to redact", depends=0, decorated=0, share=0.0)
    return view("redaction", k, findings, f"{dep} of {dep + deco} numeric claims collapse without their numbers; "
                f"{dep / total:.0%} of all {total} sentences rest on a number", depends=dep, decorated=deco,
                share=round(dep / total, 3))


def _selftest() -> bool:
    ok = {}
    v = apply(PROBES["text"])
    col = " ".join(f["redacted"] for f in v["findings"] if f.get("status") == "depends")
    ok["probe: 'Sharpe was 3.4' collapses"] = "Sharpe was " + BLOCK in col
    ok["probe: 'maybe 5 bps' collapses"] = "maybe " + BLOCK in col
    ok["probe: the redacted text has no digits left"] = not re.search(r"\d", v["findings"][-1]["text"])
    p = apply("We tested 40 strategies on bitcoin and ethereum data across venues.")
    ok["planted: '40 strategies' only decorates a claim that stands"] = p["stats"]["decorated"] == 1 and p["stats"]["depends"] == 0
    ok["planted: 'Return was 12%' collapses"] = apply("Return was 12%.")["stats"]["depends"] == 1
    ok["planted: a number-free text has nothing to redact"] = apply("The cache is rebuilt nightly.")["stats"]["share"] == 0.0
    try:
        apply(PROBES["series"])
        ok["planted bad input (a series) is refused"] = False
    except ValueError:
        ok["planted bad input (a series) is refused"] = True
    return report(ok)


def main(argv):
    return run_cli("redaction", apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
