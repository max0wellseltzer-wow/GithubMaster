"""past-self - compare a current statement with an older one and measure stance drift (backs the past-self skill).

Two versions: `old` (a file or text passed with --opt old=...), or one subject split at a line of --- / ===
(above = then, below = now). With neither, the text's first half of sentences is "then" and the second half
"now" (drift inside one document). For each topic (content word in both versions) the lens compares the
sentences that carry it: POLARITY (negations), CERTAINTY (absolutes minus hedges) and NUMBERS. Topics only in
"then" are DROPPED, only in "now" are NEW. Drift = changed or dropped/new topics over all topics. Heuristic.

    python past_self.py now.md --opt old=then.md
    python past_self.py --selftest
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(SK / "pov-core"))
from pov_core import load_subject, view, run_cli, report, PROBES, sentences, words, keywords, numbers_with_units  # noqa: E402

KINDS = {"text", "plan"}
NEG = {"not", "no", "never", "dead", "refuted", "stop", "stopped", "removed", "retired", "without", "cannot", "don't",
       "isn't", "won't", "nothing", "none", "superseded", "wrong"}
SURE = {"always", "never", "must", "will", "certainly", "obviously", "proven", "definitely", "only"}
HEDGE = {"maybe", "might", "could", "perhaps", "possibly", "probably", "seems", "likely", "may"}
SEP = re.compile(r"^\s*(?:-{3,}|={3,})\s*$", re.M)


def _profile(text, topic):
    ss = [s for s in sentences(text) if topic in set(words(s))]
    ws = [w for s in ss for w in words(s)]
    return {"neg": sum(w in NEG for w in ws) > 0, "cert": sum(w in SURE for w in ws) - sum(w in HEDGE for w in ws),
            "nums": sorted({round(v, 6) for s in ss for v, _, _ in numbers_with_units(s)})}


def _split(kind, value, old):
    text = "\n".join(value) if kind == "plan" else value
    if old:
        return load_subject(old, "text")[1], text, "old vs subject"
    parts = SEP.split(text, maxsplit=1)
    if len(parts) == 2 and parts[0].strip() and parts[1].strip():
        return parts[0], parts[1], "split at separator"
    ss = sentences(text)
    if len(ss) < 4:
        raise ValueError("past-self needs two versions (--opt old=..., a --- separator, or >= 4 sentences)")
    h = len(ss) // 2
    return " ".join(ss[:h]), " ".join(ss[h:]), "first half vs second half"


def apply(subject, kind=None, old=None, k=25, **opts) -> dict:
    kind, value = load_subject(subject, kind)
    if kind not in KINDS:
        raise ValueError(f"past-self reads {sorted(KINDS)}, not {kind}")
    then, now, how = _split(kind, value, old)
    kt = {w for w, _ in keywords(then, int(k))}
    kn = {w for w, _ in keywords(now, int(k))}
    findings, changed = [], 0
    for t in sorted(kt & kn):
        a, b = _profile(then, t), _profile(now, t)
        diffs = []
        if a["neg"] != b["neg"]:
            diffs.append("polarity flipped " + ("to negative" if b["neg"] else "to positive"))
        if a["cert"] != b["cert"]:
            diffs.append(f"certainty {a['cert']:+d} -> {b['cert']:+d}")
        if a["nums"] and b["nums"] and a["nums"] != b["nums"]:
            diffs.append(f"numbers {a['nums'][:3]} -> {b['nums'][:3]}")
        if diffs:
            changed += 1
            findings.append({"what": f"SHIFTED '{t}': " + "; ".join(diffs), "topic": t, "change": "shifted"})
    dropped, new = sorted(kt - kn), sorted(kn - kt)
    findings += [{"what": f"DROPPED '{t}' (said then, silent now)", "topic": t, "change": "dropped"} for t in dropped]
    findings += [{"what": f"NEW '{t}' (silent then, said now)", "topic": t, "change": "new"} for t in new]
    topics = len(kt | kn)
    drift = (changed + 0.5 * (len(dropped) + len(new))) / max(1, topics)
    summary = (f"stance drift {drift:.2f} ({how}): {changed} shared topic(s) shifted, {len(dropped)} dropped, "
               f"{len(new)} new, {len(kt & kn) - changed} held steady")
    return view("past-self", kind, findings, summary, drift=round(drift, 3), shifted=changed, dropped=len(dropped),
                new=len(new), steady=len(kt & kn) - changed, mode=how)


def _selftest() -> bool:
    ok = {}
    v = apply(PROBES["text"])
    ok["probe text: falls back to first half vs second half"] = v["stats"]["mode"] == "first half vs second half"
    same = apply(PROBES["text"] + "\n---\n" + PROBES["text"])
    ok["probe text against itself has zero drift"] = same["stats"]["drift"] == 0.0
    t = ("The trend signal works on crypto. Sharpe is 1.1 on the holdout. Prediction markets might be biased.\n---\n"
         "The trend signal does not work on crypto. Sharpe is 0.4 on the holdout. Prediction markets are calibrated.")
    p = apply(t)
    sh = {f["topic"]: f["what"] for f in p["findings"] if f["change"] == "shifted"}
    ok["planted: 'works' -> 'does not work' flips polarity on trend"] = "polarity flipped to negative" in sh.get("trend", "")
    ok["planted: Sharpe 1.1 -> 0.4 is a number change"] = "1.1" in sh.get("sharpe", "") and "0.4" in sh.get("sharpe", "")
    ok["planted: 'biased' dropped and 'calibrated' new"] = (any(f["topic"] == "biased" and f["change"] == "dropped" for f in p["findings"])
                                                          and any(f["topic"] == "calibrated" and f["change"] == "new" for f in p["findings"]))
    ok["planted drift is larger than self drift"] = p["stats"]["drift"] > 0.3
    try:
        apply("Only one line.")
        ok["planted bad input (one version) refused"] = False
    except ValueError:
        ok["planted bad input (one version) refused"] = True
    return report(ok)


def main(argv):
    return run_cli("past-self", apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
