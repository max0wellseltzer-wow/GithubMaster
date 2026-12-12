"""confabulation-check - because-stories told without linked evidence (backs confabulation-check).

    python confabulation_check.py --selftest
    python confabulation_check.py <file|text> [--json]
Finds explanation markers (because, since, due to, caused by, so, therefore, that's why, as a result, the reason)
and splits each sentence into the EFFECT and the offered CAUSE. Evidence = a number, a file path, a URL, a test or
check name, a commit hash, a line reference, a quote, or a witnessing verb (log shows, measured, reproduced, [REAL).
Grades: SUPPORTED (evidence inside the cause clause, or a non-number witness in the next sentence), EFFECT-ONLY (evidence describes what
happened but nothing backs why), UNSUPPORTED (no evidence at all - the confabulation risk).
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(SK / "pov-core"))
from pov_core import PROBES, load_subject, report, run_cli, sentences, view  # noqa: E402

NAME = "confabulation-check"
# (marker, cause side): 'after' = cause follows the marker, 'before' = cause precedes it
MARKERS = [(r"\bbecause(?: of)?\b", "after"), (r"\bdue to\b", "after"), (r"\bcaused by\b", "after"),
           (r"\bthanks to\b", "after"), (r"\bthe reason (?:is|was)\b", "after"), (r"^\s*since\b", "after"),
           (r"\b(?:that's|that is|which is) why\b", "before"), (r"\bas a result\b", "before"),
           (r"\btherefore\b", "before"), (r"\bhence\b", "before"), (r",\s*so\b(?! that)", "before")]
EVIDENCE = [("number", r"(?<![\w.])\d+(?:\.\d+)?\s*(?:%|bps|ms|s|x|rows?|bars?|trades?)?(?![\w])"),
            ("path", r"[\w\-.]+[/\\][\w\-./\\]+|\b[\w\-]+\.(?:py|csv|json|md|log|txt|bat|parquet)\b"),
            ("url", r"https?://\S+"), ("test", r"\btest_\w+|\bcheck_\w+|\bselftest\b"),
            ("commit", r"\b[0-9a-f]{7,40}\b"), ("line-ref", r"\blines? \d+"), ("quote", r"\"[^\"]{4,}\""),
            ("witness", r"\b(?:log(?:s)? show|measured|reproduced|traceback|stack trace|diff shows|\[REAL|confirmed by)\b")]


def evidence(s: str) -> list:
    return [name for name, pat in EVIDENCE if re.search(pat, s, re.I if name != "commit" else 0)]


def apply(subject, kind=None, **opts) -> dict:
    k, text = load_subject(subject, kind or (None if isinstance(subject, (list, tuple)) else "text"))
    if k == "plan":
        text = ". ".join(text)
    elif k != "text":
        raise ValueError(f"{NAME} reads text explanations, not {k}")
    sents = sentences(text)
    if not sents:
        raise ValueError(f"{NAME} needs non-empty text")
    f, grades = [], {"SUPPORTED": 0, "EFFECT-ONLY": 0, "UNSUPPORTED": 0}
    for i, s in enumerate(sents):
        for pat, side in MARKERS:
            m = re.search(pat, s, re.I)
            if not m:
                continue
            cause = s[m.end():] if side == "after" else s[:m.start()]
            effect = s[:m.start()] if side == "after" else s[m.end():]
            ev_c, ev_e = evidence(cause), evidence(effect)
            nxt = [e for e in evidence(sents[i + 1]) if e != "number"] if i + 1 < len(sents) else []
            if ev_c or (nxt and side == "after"):
                g, why = "SUPPORTED", f"cause carries {', '.join(ev_c or nxt)}"
            elif ev_e:
                g, why = "EFFECT-ONLY", f"evidence ({', '.join(ev_e)}) is about what happened, nothing backs why"
            else:
                g, why = "UNSUPPORTED", "no number, path, test, link or witness anywhere near it"
            grades[g] += 1
            f.append({"what": f"{g}: '{effect.strip(' ,.')[:50]}' <- '{m.group(0).strip(', ')}' <- '{cause.strip(' ,.')[:60]}' ({why})",
                      "grade": g, "marker": m.group(0).strip(", ").lower(), "sentence": i})
            break
    f.sort(key=lambda d: ({"UNSUPPORTED": 0, "EFFECT-ONLY": 1, "SUPPORTED": 2}[d["grade"]], d["sentence"]))
    return view(NAME, "text", f, f"{len(f)} explanations: {grades['UNSUPPORTED']} unsupported, "
                f"{grades['EFFECT-ONLY']} effect-only, {grades['SUPPORTED']} supported", **grades)


def _selftest() -> bool:
    ok = {}
    p = apply(PROBES["text"], kind="text")
    ok["probe: the launch 'because ... Sharpe 3.4' is one explanation, supported by a number"] = (
        len(p["findings"]) == 1 and p["findings"][0]["grade"] == "SUPPORTED" and p["findings"][0]["marker"] == "because")
    q = apply("The job failed because the VPN dropped. Ranks moved 12% because momentum is crowded. "
              "The cache was stale, so we rebuilt it. Slippage rose due to the 5 ms delay in fill_log.csv.")
    g = [d["grade"] for d in sorted(q["findings"], key=lambda d: d["sentence"])]
    ok["planted bare story 'failed because the VPN dropped' is UNSUPPORTED"] = g[0] == "UNSUPPORTED"
    ok["planted 'moved 12% because crowded' is EFFECT-ONLY"] = g[1] == "EFFECT-ONLY"
    ok["', so' marker: the cause precedes it and is graded"] = g[2] == "UNSUPPORTED" and q["findings"][0]["sentence"] == 0
    ok["planted cause with a file and a number is SUPPORTED"] = g[3] == "SUPPORTED"
    ok["evidence in the next sentence supports a because"] = apply(
        "It broke because of the merge. The diff shows line 42 changed.")["findings"][0]["grade"] == "SUPPORTED"
    try:
        apply([1.0, 2.0])
        ok["planted bad input (series) is refused"] = False
    except ValueError:
        ok["planted bad input (series) is refused"] = True
    return report(ok)


def main(argv):
    return run_cli(NAME, apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
