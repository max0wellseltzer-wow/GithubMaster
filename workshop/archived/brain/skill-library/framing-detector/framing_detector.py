"""framing-detector - count gain versus loss framing and reframe each sentence the other way (backs framing-detector).

A paired lexicon maps each gain word to its loss twin (win/lose, profit/loss, survive/fail, keep/lose, hit/miss,
success/failure, upside/downside ...). Each sentence gets a gain count and a loss count and a frame (GAIN, LOSS,
MIXED). The REFRAME swaps every framed word for its twin and complements each percentage within four words of a framed
word (90% survive -> 10% fail; lost 30% -> kept 70%), so the same fact is shown in the opposite frame. The text's
overall tilt is (gain - loss) / (gain + loss). Heuristic: word swaps, not grammar.

    python framing_detector.py pitch.md
    python framing_detector.py --selftest
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(SK / "pov-core"))
from pov_core import load_subject, view, run_cli, report, PROBES, sentences  # noqa: E402

KINDS = {"text", "plan"}
PAIRS = """win:lose wins:losses won:lost winning:losing winner:loser winners:losers gain:loss gains:losses gained:lost
profit:loss profits:losses profitable:unprofitable survive:fail survives:fails survived:failed survival:failure
success:failure successes:failures succeeded:failed successful:unsuccessful keep:lose keeps:loses kept:lost
save:lose saves:loses saved:lost hit:miss hits:misses right:wrong upside:downside protect:expose protected:exposed
safe:unsafe rise:fall rises:falls rose:fell beat:trail beats:trails better:worse best:worst earn:forfeit
earned:forfeited correct:incorrect accurate:inaccurate pass:fail passes:fails passed:failed"""
GAIN = dict(p.split(":") for p in PAIRS.split())
LOSS = {"lost": "kept", "lose": "keep", "loses": "keeps", "loss": "gain", "losses": "gains", "fail": "pass",
        "fails": "passes", "failed": "passed", "failure": "success", "failures": "successes"}
for g, l in GAIN.items():
    LOSS.setdefault(l, g)
TWIN = {**GAIN, **LOSS}
PCT = re.compile(r"(\d+(?:\.\d+)?)\s*%")


def _case(src, w):
    return w.upper() if src.isupper() and len(src) > 1 else w.capitalize() if src[0].isupper() else w


def reframe(s):
    """(rewritten sentence, gain hits, loss hits, complemented percentages)."""
    toks = list(re.finditer(r"[A-Za-z]+", s))
    framed = [i for i, m in enumerate(toks) if m.group(0).lower() in TWIN]
    gains = [toks[i].group(0).lower() for i in framed if toks[i].group(0).lower() in GAIN]
    losses = [toks[i].group(0).lower() for i in framed if toks[i].group(0).lower() not in GAIN]
    comps, framed_pos = [], [toks[i].start() for i in framed]

    def comp(m):                                   # positions are in the original sentence: complement first
        near = any(len(s[min(p, m.start()):max(p, m.start())].split()) <= 4 for p in framed_pos)
        signed = m.start() > 0 and s[m.start() - 1] in "-+>"        # a signed change (-79%) is not a share
        v = float(m.group(1))
        if near and not signed and 0 <= v <= 100:
            comps.append((v, 100 - v))
            return f"{100 - v:g}%"
        return m.group(0)
    s2 = PCT.sub(comp, s)
    swap = lambda m: _case(m.group(0), TWIN[m.group(0).lower()]) if m.group(0).lower() in TWIN else m.group(0)
    return re.sub(r"[A-Za-z]+", swap, s2), gains, losses, comps


def apply(subject, kind=None, **opts) -> dict:
    kind, value = load_subject(subject, kind)
    if kind not in KINDS:
        raise ValueError(f"framing-detector reads {sorted(KINDS)}, not {kind}")
    sents = [s for s in (value if kind == "plan" else sentences(value)) if re.search(r"[A-Za-z]{2}", s)]
    if not sents:
        raise ValueError("no sentences to read")
    f, G, L, nc = [], 0, 0, 0
    for i, s in enumerate(sents, 1):
        r, g, l, comps = reframe(s)
        if not g and not l:
            continue
        G, L, nc = G + len(g), L + len(l), nc + len(comps)
        frame = "MIXED" if g and l else "GAIN" if g else "LOSS"
        f.append({"what": f"{frame:5s} #{i} (+{len(g)}/-{len(l)}) \"{s[:70]}\" -> \"{r[:90]}\""
                          + (f"  [{', '.join(f'{a:g}%->{b:g}%' for a, b in comps)}]" if comps else ""),
                  "frame": frame, "n": i, "reframed": r, "gain": g, "loss": l, "complemented": comps})
    tilt = (G - L) / (G + L) if G + L else 0.0
    lean = "gain-framed" if tilt > 0.2 else "loss-framed" if tilt < -0.2 else "balanced"
    summary = (f"{len(f)}/{len(sents)} sentences framed: {G} gain vs {L} loss words, tilt {tilt:+.2f} ({lean}); "
               f"{nc} percentage(s) complemented in the reframe")
    return view("framing-detector", kind, f, summary, gain=G, loss=L, tilt=round(tilt, 3), lean=lean, complemented=nc)


def _selftest() -> bool:
    ok = {}
    v = apply(PROBES["text"])
    ok["probe: 'it never lost' is LOSS-framed and reframed as 'kept'"] = any(
        x["n"] == 1 and "kept" in x["reframed"] for x in v["findings"])
    r, g, l, c = reframe("90% of the strategies survive the holdout.")
    ok["planted: '90% survive' reframes to '10% ... fail'"] = r == "10% of the strategies fail the holdout." and c == [(90.0, 10.0)]
    r2 = reframe("The fund lost 30% in March.")[0]
    ok["planted: 'lost 30%' reframes to 'kept 70%'"] = r2 == "The fund kept 70% in March."
    ok["a far-away or signed percentage is not complemented"] = (
        reframe("Fees were 2% of assets last year and the plan won easily.")[3] == []
        and reframe("It won and cut maxDD -79%.")[3] == [])
    p = apply("We win often. Winners keep winning. We rarely lose.")
    ok["planted gain-heavy text tilts gain-framed"] = p["stats"]["lean"] == "gain-framed" and p["stats"]["gain"] == 4
    ok["case is kept: 'Win' -> 'Lose', 'WIN' -> 'LOSE'"] = reframe("Win. WIN.")[0] == "Lose. LOSE."
    try:
        apply(PROBES["items"])
        ok["planted bad input (items) refused"] = False
    except ValueError:
        ok["planted bad input (items) refused"] = True
    return report(ok)


def main(argv):
    return run_cli("framing-detector", apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
