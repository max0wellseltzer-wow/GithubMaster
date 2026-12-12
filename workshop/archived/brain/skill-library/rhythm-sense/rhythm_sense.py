"""rhythm_sense - hear a text's sentence-length rhythm (backs the rhythm-sense skill). SENSE lens of the point-of-view
family.

Each sentence's word count becomes a beat: S (< 0.67 x median), M, L (> 1.5 x median). The lens reports the cadence
string, the coefficient of variation of lengths, the longest monotone run (consecutive sentences within 25% of each
other's length - the flat stretch a reader glazes over), the alternation rate (share of turns where the length
direction flips) and the longest sentence. Verdict: monotone (CV < 0.25 or a run >= 4), choppy (alternation >= 0.8
and CV > 0.6), else varied.

    python rhythm_sense.py --selftest
    python rhythm_sense.py <file|text> [--json]
"""
from __future__ import annotations

import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]; sys.dont_write_bytecode = True; sys.path.insert(0, str(SK / "pov-core"))
from pov_core import PROBES, diff, load_subject, mean, median, report, run_cli, sd, sentences, view, words  # noqa: E402

NAME = "rhythm-sense"
KINDS = {"text", "plan"}


def apply(subject, kind=None, **opts) -> dict:
    kd, val = load(subject, kind)
    sents = val if kd == "plan" else sentences(val)
    lens = [len(words(s)) for s in sents]
    sents = [s for s, n in zip(sents, lens) if n]
    lens = [n for n in lens if n]
    if len(lens) < 4:
        raise ValueError("rhythm-sense needs at least 4 sentences")
    md = median(lens)
    beats = "".join("S" if n < 0.67 * md else "L" if n > 1.5 * md else "M" for n in lens)
    cv = sd(lens) / mean(lens)
    best, start, cur = (1, 0), 0, 1
    for i in range(1, len(lens)):
        if abs(lens[i] - lens[i - 1]) <= 0.25 * max(lens[i], lens[i - 1]):
            cur += 1
        else:
            cur, start = 1, i
        if cur > best[0]:
            best = (cur, start)
    d = [x for x in diff(lens) if x]
    flips = sum((a > 0) != (b > 0) for a, b in zip(d, d[1:]))
    alt = flips / max(1, len(d) - 1)
    verdict = "monotone" if cv < 0.25 or best[0] >= 4 else "choppy" if alt >= 0.8 and cv > 0.6 else "varied"
    run, at = best
    longest = max(range(len(lens)), key=lens.__getitem__)
    f = [{"what": f"cadence {beats} (lengths {lens})"},
         {"what": f"longest flat run: {run} sentences of similar length from s{at + 1} | {sents[at][:60]}",
          "run": run, "start": at + 1},
         {"what": f"alternation {alt:.2f}: the length direction flips on {flips} of {max(1, len(d) - 1)} turns"},
         {"what": f"longest beat s{longest + 1} ({lens[longest]} words, {lens[longest] / md:.1f}x median) | "
                  f"{sents[longest][:60]}", "longest": longest + 1}]
    return view(NAME, kd, f, f"{verdict}: {len(lens)} beats, CV {cv:.2f}, flat run {run}, alternation {alt:.2f}",
                verdict=verdict, cadence=beats, cv=round(cv, 3), run=run, alternation=round(alt, 3))


def load(subject, kind):
    kd, val = load_subject(subject, kind)
    if kd not in KINDS:
        raise ValueError(f"rhythm-sense reads text or plans, not {kd}")
    return kd, val


def _selftest() -> bool:
    ok = {}
    p = apply(PROBES["text"])
    ok["probe text: one beat per sentence and a verdict"] = (
        len(p["stats"]["cadence"]) == 7 and p["stats"]["verdict"] in ("monotone", "choppy", "varied"))
    flat = "The job ran at nine today. The cache was rebuilt last night. The screener scored all the rows. The record was saved to disk now. The note was posted for Max."
    f = apply(flat)
    ok["planted monotone: five equal sentences give a flat run of 5"] = f["stats"]["run"] == 5 and f["stats"]["verdict"] == "monotone"
    chop = ("Stop. The nightly job failed again because the cache rebuild ran past the eight hour limit. Why? "
            "Because refresh-cache now needs about fifteen hours on this small machine with four cores. Fix it. "
            "We split the rebuild into two halves and schedule the second half for the following night instead.")
    c = apply(chop)
    ok["planted choppy: short-long alternation scores 1.0 and reads choppy"] = (
        c["stats"]["alternation"] == 1.0 and c["stats"]["verdict"] == "choppy")
    ok["planted choppy: cadence is S/L alternating"] = c["stats"]["cadence"] == "SLSLSL"
    ok["probe plan reads as six beats"] = len(apply(PROBES["plan"])["stats"]["cadence"]) == 6
    for label, bad in (("series", PROBES["series"]), ("two sentences", "One here. Two there.")):
        try:
            apply(bad)
            ok[f"planted bad input ({label}) is refused"] = False
        except ValueError:
            ok[f"planted bad input ({label}) is refused"] = True
    return report(ok)


def main(argv):
    return run_cli(NAME, apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
