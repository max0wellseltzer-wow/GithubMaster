"""evidence-only - delete every sentence with no evidence marker and show what survives (backs evidence-only).

    python evidence_only.py --selftest
    python evidence_only.py <file|text> [--json]
Evidence markers: a number, a source phrase (from, according to, per, cited), a measurement verb (measured, tested,
logged, counted, backtest), a file path or URL, a citation label ([REAL: ...], D123, #41), or a quoted output.
Sentences with none are deleted. The view is the surviving skeleton, the share of characters deleted, and the
longest run of consecutive deleted sentences (the biggest stretch of pure assertion).
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(SK / "pov-core"))
from pov_core import PROBES, load_subject, numbers_with_units, report, run_cli, sentences, view  # noqa: E402

NAME = "evidence-only"
MARKERS = [
    ("source", r"\b(?i:from|according to|per|cited|source[sd]?|reported by|via)\s+(?i:the\s+)?[A-Z0-9`\"]"),
    ("measured", r"\b(?:measured|tested|logged|counted|backtest\w*|benchmark\w*|observed|sampled|replicated|ran)\b"),
    ("path", r"(?:[A-Za-z]:\\|(?<![\w/])/)[\w.\-\\/]+|\b[\w\-]+\.(?:py|md|json|jsonl|csv|txt|log|html)\b|https?://\S+"),
    ("label", r"\[(?:REAL|IMAGINED|FABRICATED)[:\]]|\bD\d{2,3}\b|#\d+\b"),
    ("quote", r"`[^`]{3,}`"),
]


def markers(s: str) -> list:
    got = [name for name, pat in MARKERS if re.search(pat, s, re.I if name != "source" else 0)]
    if any(u or abs(v) >= 2 or v != int(v) for v, u, _ in numbers_with_units(s)):
        got.insert(0, "number")
    return got


def apply(subject, kind=None, **opts) -> dict:
    k, text = load_subject(subject, kind or (None if isinstance(subject, (list, tuple)) else "text"))
    if k == "plan":
        text = "\n".join(t if t.endswith(".") else t + "." for t in text)
    elif k != "text":
        raise ValueError(f"{NAME} reads text, not {k}")
    sents = sentences(text)
    if not sents:
        raise ValueError(f"{NAME} needs non-empty text")
    keep, cut, f = [], [], []
    run = best = 0
    best_end = -1
    for i, s in enumerate(sents):
        m = markers(s)
        if m:
            keep.append(i)
            run = 0
            f.append({"what": f"KEEP s{i} [{'+'.join(m)}] {s[:100]}", "sentence": i, "markers": m, "kept": True})
        else:
            cut.append(i)
            run += 1
            if run > best:
                best, best_end = run, i
            f.append({"what": f"cut  s{i} {s[:100]}", "sentence": i, "kept": False})
    total = sum(len(s) for s in sents)
    cut_chars = sum(len(sents[i]) for i in cut)
    skeleton = " ".join(sents[i] for i in keep)
    stretch = list(range(best_end - best + 1, best_end + 1)) if best else []
    return view(NAME, "text", f, f"kept {len(keep)}/{len(sents)} sentences; {cut_chars / total:.0%} of the text had no "
                f"evidence marker; longest unsupported stretch {best} sentence(s) {stretch}",
                skeleton=skeleton[:2000], cut_share=round(cut_chars / total, 3), kept=keep, longest_cut_run=stretch)


def _selftest() -> bool:
    ok = {}
    p = apply(PROBES["text"], kind="text")
    ok["probe: Sharpe 3.4 sentence, TradingView source and 5 bps survive"] = {0, 2, 3} <= set(p["stats"]["kept"])
    ok["probe: 'Max wants it fast', 'Somehow ...' and 'They say ...' are cut"] = not ({1, 5, 6} & set(p["stats"]["kept"]))
    ok["probe: longest unsupported stretch is s4-s6"] = p["stats"]["longest_cut_run"] == [4, 5, 6]
    q = apply("The fix is great. Tests ran in tests/test_cache.py and passed. It is the best design ever. "
              "Logged under D157. Everyone agrees.")
    ok["planted path and decision label survive, three bare assertions go"] = q["stats"]["kept"] == [1, 3]
    ok["a bare list number like '1' is not evidence, '1.5%' is"] = markers("Step 1 is done.") == [] and markers("Up 1.5% today.")[0] == "number"
    ok["skeleton is exactly the kept sentences joined"] = q["stats"]["skeleton"].startswith("Tests ran") and "Logged under D157." in q["stats"]["skeleton"]
    try:
        apply([{"a": 1}, {"a": 2}])
        ok["planted bad input (items) is refused"] = False
    except ValueError:
        ok["planted bad input (items) is refused"] = True
    return report(ok)


def main(argv):
    return run_cli(NAME, apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
