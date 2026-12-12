"""inflate - expand each therefore-step of a text into its unstated premises (backs the inflate skill).

An inference step is found by its marker: "A because B", "since B, A", "B, so A", "B therefore A", "B, hence A",
"B, which means A", "if B, (then) A", or a sentence opening with So/Therefore/Thus/Hence (its reason is the
previous sentence). Each step is written out in full:
  reason      B
  conclusion  A
  bridge      the generalisation the step needs but never states: "whenever <B>, <A>"
  ungrounded  the conclusion's content words that appear nowhere in the reason - each is a jump the bridge must carry
The widest leap is the step with the most ungrounded terms.

    python inflate.py <file|text> [--json]
    python inflate.py --selftest
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(SK / "pov-core"))
from pov_core import PROBES, STOP, load_subject, report, run_cli, sentences, view, words  # noqa: E402

KINDS = {"text", "plan"}
PATTERNS = [  # (regex with groups r = reason and c = conclusion, label); first match wins
    (re.compile(r"^if (?P<r>.+?),\s*(?:then )?(?P<c>.+)$", re.I), "conditional"),
    (re.compile(r"^since (?P<r>.+?),\s*(?P<c>.+)$", re.I), "since"),
    (re.compile(r"^(?P<c>.+?)\s+because(?: of)?\s+(?P<r>.+)$", re.I), "because"),
    (re.compile(r"^(?P<r>.+?),?\s+(?:so|therefore|hence|thus|which means)\s+(?P<c>.+)$", re.I), "so"),
]
OPEN = re.compile(r"^(?:so|therefore|thus|hence|consequently),?\s+(?P<c>.+)$", re.I)


def _content(s):
    return {w for w in words(s) if w not in STOP and len(w) > 2}


def _clean(s):
    return s.strip().rstrip(".!?;").strip()


def apply(subject, kind=None, **opts) -> dict:
    k, val = load_subject(subject, kind)
    if k not in KINDS:
        raise ValueError(f"inflate reads text, not {k}")
    sents = [_clean(s) for s in sentences(". ".join(val) if k == "plan" else val)]
    steps = []
    for i, s in enumerate(sents):
        m = OPEN.match(s)
        if m and i > 0:
            steps.append(("therefore-opener", sents[i - 1], m.group("c")))
            continue
        for rx, label in PATTERNS:
            m = rx.match(s)
            if m:
                steps.append((label, _clean(m.group("r")), _clean(m.group("c"))))
                break
    findings = []
    for label, r, c in steps:
        gap = sorted(_content(c) - _content(r))
        findings.append({"what": f"[{label}] '{c}' <= '{r}'; unstated bridge: whenever {r[0].lower() + r[1:]}, "
                                 f"{c[0].lower() + c[1:]}; ungrounded terms: {', '.join(gap) or 'none'}",
                         "kind": label, "reason": r, "conclusion": c, "ungrounded": gap})
    if not findings:
        return view("inflate", k, [], f"no inference steps found in {len(sents)} sentences", steps=0)
    wide = max(findings, key=lambda f: len(f["ungrounded"]))
    return view("inflate", k, findings, f"{len(findings)} inference steps inflated; widest leap '{wide['conclusion'][:60]}' "
                f"needs {len(wide['ungrounded'])} terms the reason never grounds", steps=len(findings),
                widest=wide["conclusion"])


def _selftest() -> bool:
    ok = {}
    v = apply(PROBES["text"])
    be = next((f for f in v["findings"] if f["kind"] == "because"), None)
    ok["probe: the because-step splits launch from the backtest reason"] = (
        be is not None and be["conclusion"].startswith("We will obviously launch") and "Sharpe was 3.4" in be["reason"])
    ok["probe: launch and screener are ungrounded by the backtest"] = be is not None and {"launch", "screener"} <= set(be["ungrounded"])
    ok["probe: the if-step is a conditional (nightly job fails -> stop)"] = any(
        f["kind"] == "conditional" and "nightly job" in f["reason"] for f in v["findings"])
    t = apply("The fund lost money in March. Therefore the manager is incompetent.")
    ok["planted: a Therefore-opener takes the previous sentence as its reason"] = (
        t["findings"][0]["kind"] == "therefore-opener" and set(t["findings"][0]["ungrounded"]) == {"manager", "incompetent"})
    ok["planted: a text with no inference has 0 steps"] = apply("Bars are cached. The cache is rebuilt nightly.")["stats"]["steps"] == 0
    try:
        apply(PROBES["series"])
        ok["planted bad input (a series) is refused"] = False
    except ValueError:
        ok["planted bad input (a series) is refused"] = True
    return report(ok)


def main(argv):
    return run_cli("inflate", apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
