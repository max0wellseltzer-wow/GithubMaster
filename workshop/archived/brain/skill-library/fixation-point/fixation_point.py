"""fixation-point - the term a text keeps returning to, compared with its stated topic (backs fixation-point).

    python fixation_point.py --selftest
    python fixation_point.py <file|text> [--opt topic="cache rebuild"] [--json]
Stated topic = opt topic, else the first markdown heading, else the first line. Fixation = the content word (5-letter
stem) present in the most sentences; returns = how often the text comes back to it after leaving it.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(SK / "pov-core"))
from pov_core import PROBES, STOP, load_subject, report, run_cli, sentences, view, words  # noqa: E402

NAME = "fixation-point"


def _stems(s: str) -> list:
    return [w[:5] for w in words(s) if w not in STOP and len(w) > 2]


def apply(subject, kind=None, topic=None, **opts) -> dict:
    k, text = load_subject(subject, kind or (None if isinstance(subject, (list, tuple)) else "text"))
    if k == "plan":
        text = "\n\n".join(text)
    elif k != "text":
        raise ValueError(f"fixation-point reads text, not {k}")
    if not topic:
        m = re.search(r"(?m)^#{1,6}\s+(.+)$", text)
        topic = m.group(1) if m else text.strip().splitlines()[0] if text.strip() else ""
        body = text[m.end():] if m else text[len(text.strip().splitlines()[0]):] if text.strip() else ""
    else:
        body = text
    sents = sentences(body)
    tstems = set(_stems(str(topic)))
    if len(sents) < 2 or not tstems:
        raise ValueError("fixation-point needs a stated topic and a body of 2+ sentences")
    pres = [set(_stems(s)) for s in sents]
    vocab = {w for p in pres for w in p}
    full = {w: next(x for x in words(body) if x[:5] == w) for w in vocab}
    share = {w: sum(w in p for p in pres) / len(sents) for w in vocab}
    fix = max(vocab, key=lambda w: (share[w], -min(i for i, p in enumerate(pres) if w in p)))
    returns = sum(1 for a, b in zip(pres, pres[1:]) if fix not in a and fix in b)
    tshare = {w: sum(w in p for p in pres) / len(sents) for w in tstems}
    best_t = max(tshare, key=tshare.get)
    on = fix in tstems
    drift = (not on) and share[fix] >= 2 * max(tshare[best_t], 1 / len(sents))
    f = [{"what": f"fixation '{full[fix]}' sits in {share[fix]:.0%} of sentences, returned to {returns}x after leaving it"},
         {"what": f"stated topic '{str(topic)[:60]}': best topic word '{best_t}' sits in {tshare[best_t]:.0%} of sentences"}]
    tfull = {w[:5]: w for w in words(str(topic)) if w not in STOP and len(w) > 2}
    f += [{"what": f"topic word '{tfull[w]}' never appears in the body"} for w in sorted(tstems) if tshare[w] == 0]
    ranked = sorted(vocab, key=lambda w: -share[w])[:4]
    f.append({"what": "gaze ranking: " + ", ".join(f"{full[w]} {share[w]:.0%}" for w in ranked)})
    verdict = "ON TOPIC" if on else "DRIFTED" if drift else "near topic"
    return view(NAME, "text", f, f"{verdict}: the text fixates on '{full[fix]}' while the stated topic is '{str(topic)[:50]}'",
                fixation=full[fix], topic=str(topic), drift=drift, on_topic=on, share=round(share[fix], 3))


def _selftest() -> bool:
    ok = {}
    p = apply(PROBES["text"], kind="text", topic="launch the new screener")
    ok["probe: topic given, a fixation and a gaze ranking are reported"] = p["stats"]["fixation"] and "gaze ranking" in p["findings"][-1]["what"]
    planted = ("# Cache rebuild plan\nThe Sharpe looked great. Sharpe beat last year. We should raise Sharpe. "
               "Sharpe drives everything. Maybe the cache matters too.")
    q = apply(planted)
    ok["planted: heading is the topic and 'sharpe' is the fixation"] = q["stats"]["topic"] == "Cache rebuild plan" and q["stats"]["fixation"].lower() == "sharpe"
    ok["planted: the drift is flagged"] = q["stats"]["drift"] and q["summary"].startswith("DRIFTED")
    ok["planted: 'rebuild' never appears in the body"] = any("rebuild" in d["what"][:30] and "never" in d["what"] for d in q["findings"])
    good = apply("# Cache rebuild\nThe cache rebuild takes 15 hours. The cache is stale. We rebuild nightly.")
    ok["planted on-topic text reads ON TOPIC"] = good["stats"]["on_topic"]
    try:
        apply(PROBES["series"])
        ok["planted bad input (series) is refused"] = False
    except ValueError:
        ok["planted bad input (series) is refused"] = True
    return report(ok)


def main(argv):
    return run_cli(NAME, apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
