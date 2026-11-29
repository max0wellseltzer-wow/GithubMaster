"""tunnel-vision-check - how concentrated a text or plan is on one concept, and which checklist topics it never touches.

    python tunnel_vision_check.py --selftest
    python tunnel_vision_check.py <file|text> [--json]
Backs the tunnel-vision-check skill. Concentration = Herfindahl of content-word counts and the sentence share of the top word.
"""
from __future__ import annotations

import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(SK / "pov-core"))
from pov_core import PROBES, STOP, load_subject, report, run_cli, sentences, view, words  # noqa: E402

NAME = "tunnel-vision-check"
CHECKLIST = {
    "cost": "cost costs fee fees spread slippage commission bps price budget expensive cheap",
    "risk": "risk drawdown loss lose worst tail stop exposure danger",
    "data": "data source bars feed dataset sample cache revise",
    "test": "test tests selftest verify check backtest holdout validate",
    "rollback": "rollback revert undo abort backup restore archive",
    "time": "time deadline hours days week schedule nightly when",
    "owner": "owner who max session person team responsible",
    "failure": "fail fails failure error break broken crash timeout",
    "baseline": "baseline benchmark compare versus null random buy-and-hold",
    "outcome": "result outcome goal success measure metric score",
}


def apply(subject, kind=None, **opts) -> dict:
    k, v = load_subject(subject, kind or (None if isinstance(subject, (list, tuple)) else "text"))
    if k not in ("text", "plan"):
        raise ValueError(f"tunnel-vision-check reads text or a plan, not {k}")
    sents = v if k == "plan" else sentences(v)
    text = "\n".join(sents)
    content = [w for w in words(text) if w not in STOP and len(w) > 2]
    if len(content) < 3:
        raise ValueError("tunnel-vision-check needs at least 3 content words")
    counts = {}
    for w in content:
        counts[w[:6]] = counts.get(w[:6], 0) + 1
    tot = len(content)
    hhi = sum((c / tot) ** 2 for c in counts.values())
    top, tc = max(counts.items(), key=lambda kv: kv[1])
    sent_share = sum(any(w.startswith(top) for w in words(s)) for s in sents) / len(sents)
    eff = 1 / hhi
    present, missing = [], []
    stems = {w[:5] for w in words(text)}
    for topic, syn in CHECKLIST.items():
        (present if any(s[:5] in stems for s in syn.split()) else missing).append(topic)
    tunnel = sent_share >= 0.6 or tc / tot >= 0.15
    f = [{"what": f"top concept '{top}' is {tc / tot:.0%} of content words and in {sent_share:.0%} of "
                  f"{'steps' if k == 'plan' else 'sentences'}", "kind": "concentration"},
         {"what": f"Herfindahl {hhi:.3f} = about {eff:.1f} equally weighted concepts", "kind": "concentration"}]
    f += [{"what": f"never mentions {t} ({CHECKLIST[t].split()[0]}, {CHECKLIST[t].split()[1]}, ...)", "kind": "neglected"}
          for t in missing]
    return view(NAME, k, f, f"{'TUNNEL' if tunnel else 'spread'} on '{top}'; {len(missing)} of {len(CHECKLIST)} checklist "
                f"topics untouched: {', '.join(missing) or 'none'}", top=top, hhi=round(hhi, 4),
                sentence_share=round(sent_share, 3), tunnel=tunnel, missing=missing)


def _selftest() -> bool:
    ok = {}
    p = apply(PROBES["plan"])
    ok["probe plan: neglects cost, risk, rollback and failure"] = {"cost", "risk", "rollback", "failure"} <= set(p["stats"]["missing"])
    ok["probe plan: data (bars, cache) and outcome (result) are covered"] = not ({"data", "outcome"} & set(p["stats"]["missing"]))
    t = apply(PROBES["text"], kind="text")
    ok["probe text: costs, data and failure are covered"] = not ({"cost", "data", "failure"} & set(t["stats"]["missing"]))
    planted = "Sharpe is 3.4. The Sharpe beats every Sharpe we had. Sharpe Sharpe Sharpe. Raise the Sharpe more."
    s = apply(planted)
    ok["planted Sharpe fixation is flagged as TUNNEL"] = s["stats"]["tunnel"] and s["stats"]["top"] == "sharpe"
    full = ("Cost is 5 bps. Risk is a 10% drawdown. Data comes from the cache. We test on a holdout. "
            "Rollback restores the backup. It runs nightly. Max owns it. If it fails we stop. "
            "Compare against a baseline. Success is measured by the score.")
    ok["planted complete plan: nothing neglected"] = apply(full)["stats"]["missing"] == []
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
