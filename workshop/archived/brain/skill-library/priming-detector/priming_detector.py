"""priming-detector - find concepts mentioned first that shape the later items of a text (backs priming-detector).

The OPENING is the first 20% of sentences (or plan steps; at least one; --opt head=N). Its content words (crudely
stemmed to their first 5 letters) are the PRIMES. A prime's CARRY is the share of later units that reuse it. The
BASELINE is how far a word introduced later reaches: the mean share of the units after its first appearance that
reuse it. LIFT = carry / baseline; a prime with lift >= 2 and carry >= 0.3 is STEERING the text. The primed share
of later units and the later units that contain no prime at all (free of the opening's influence) are listed too.

    python priming_detector.py brief.md [--opt head=2]
    python priming_detector.py --selftest
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(SK / "pov-core"))
from pov_core import load_subject, view, run_cli, report, PROBES, sentences, words, STOP  # noqa: E402

KINDS = {"text", "plan"}


def stems(u):
    return {w[:5] for w in words(u) if w not in STOP and len(w) > 2}


def apply(subject, kind=None, **opts) -> dict:
    kind, value = load_subject(subject, kind)
    if kind not in KINDS:
        raise ValueError(f"priming-detector reads {sorted(KINDS)}, not {kind}")
    units = [u for u in (value if kind == "plan" else sentences(value)) if re.search(r"[A-Za-z]{3}", u)]
    if len(units) < 3:
        raise ValueError("priming-detector needs >= 3 sentences or steps")
    S = [stems(u) for u in units]
    h = int(opts.get("head", max(1, round(0.2 * len(units)))))
    h = min(max(1, h), len(units) - 1)
    later = S[h:]
    primes = sorted(set().union(*S[:h]))
    first = {}
    for i, s in enumerate(S):
        for w in s:
            first.setdefault(w, i)
    reach = [sum(w in s for s in S[i + 1:]) / (len(S) - i - 1) for w, i in first.items() if i >= h and i < len(S) - 1]
    base = (sum(reach) / len(reach)) if reach and sum(reach) else 1.0 / len(later)
    rows = []
    for p in primes:
        carry = sum(p in s for s in later) / len(later)
        lift = carry / base
        rows.append((lift, carry, p))
    rows.sort(key=lambda r: (-r[0], r[2]))
    full = {w[:5]: w for u in units for w in words(u)}
    f = []
    for lift, carry, p in rows:
        if carry == 0:
            continue
        tag = "STEERING" if lift >= 2 and carry >= 0.3 else "carries"
        f.append({"what": f"{tag:8s} '{full.get(p, p)}' reused in {carry:.0%} of later units (lift {lift:.1f}x vs "
                          f"baseline {base:.0%})", "prime": full.get(p, p), "carry": round(carry, 3), "lift": round(lift, 2),
                  "steering": tag == "STEERING"})
    free = [h + i + 1 for i, s in enumerate(later) if not (s & set(primes))]
    primed = 1 - len(free) / len(later)
    if free:
        f.append({"what": f"UNPRIMED units (no opening concept): {', '.join('#' + str(n) for n in free[:10])} - e.g. "
                          f"{units[free[0] - 1][:80]}", "unprimed": free})
    steer = [r["prime"] for r in f if r.get("steering")]
    summary = (f"opening = first {h} of {len(units)} units; {primed:.0%} of later units reuse an opening concept; "
               f"{len(steer)} steering prime(s)" + (f": {', '.join(steer[:5])}" if steer else ""))
    return view("priming-detector", kind, f, summary, head=h, primed_share=round(primed, 3), steering=steer,
                baseline=round(base, 3), unprimed=len(free))


def _selftest() -> bool:
    ok = {}
    v = apply(PROBES["text"])
    ok["probe text: opening is the first sentence and later units are scored"] = v["stats"]["head"] == 1 and v["findings"]
    plant = ("Volatility is the whole story here. Volatility rose in March. The screener ignored volatility. "
             "Costs were small. Volatility targeting cut the drawdown. We should watch volatility daily. Lunch was good.")
    pv = apply(plant)
    ok["planted: 'volatility' from the opening is STEERING"] = pv["stats"]["steering"][:1] == ["volatility"]
    ok["planted: 'Costs were small' and 'Lunch was good' are UNPRIMED"] = pv["findings"][-1]["unprimed"] == [4, 7]
    flat = apply("Apples are red. Rockets fly high. Violins sing well. Rivers run deep. Clocks tick on.")
    ok["planted no-reuse text: nothing steers and primed share is 0"] = (flat["stats"]["steering"] == []
                                                                         and flat["stats"]["primed_share"] == 0)
    ok["plan kind: steps are the units"] = apply(PROBES["plan"])["kind"] == "plan"
    ok["--opt head widens the opening"] = apply(plant, head=2)["stats"]["head"] == 2
    bad = 0
    for b in (PROBES["items"], "One sentence. Two sentences."):
        try:
            apply(b)
        except ValueError:
            bad += 1
    ok["planted bad input (items; 2 sentences) refused"] = bad == 2
    return report(ok)


def main(argv):
    return run_cli("priming-detector", apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
