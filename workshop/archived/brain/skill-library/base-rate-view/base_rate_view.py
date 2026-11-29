"""base-rate-view - put a base rate under the evidence and get the posterior (backs base-rate-view).

    python base_rate_view.py --selftest
    python base_rate_view.py <file|text|json> [--json] [--opt prior=0.02 --opt hit=0.9 --opt false_alarm=0.1]
Bayes rule P(H|+) = p*h / (p*h + (1-p)*f) for base rate p, hit rate h and false-alarm rate f. Items carry keys
prior/base_rate, hit/hit_rate/sensitivity/tpr and false_alarm/fpr; text is parsed for 'base rate 2%', 'hit rate
90%', 'false alarm 10%'. The view also gives P(H|-), the overshoot of the naive reading (taking h as the answer),
flags per true hit, and a 1000-case natural-frequency table. Text with rates but no base rate is reported as such:
the posterior cannot be had until someone states the base rate.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(SK / "pov-core"))
from pov_core import PROBES, label_of, load_subject, numbers_with_units, report, run_cli, sentences, view  # noqa: E402

NAME = "base-rate-view"
KEYS = {"prior": ("prior", "base_rate", "base", "prevalence", "p"),
        "hit": ("hit", "hit_rate", "sensitivity", "tpr", "recall"),
        "false_alarm": ("false_alarm", "fpr", "false_positive", "false_positive_rate", "fa")}
PAT = {"prior": r"(?:base rate|prior|prevalence|base-rate)\D{0,25}?(\d+\.?\d*)\s*%",
       "hit": r"(?:hit rate|sensitivity|true positive rate|catches|detects|recall)\D{0,25}?(\d+\.?\d*)\s*%",
       "false_alarm": r"(?:false (?:positive|alarm)s?(?: rate)?|fpr)\D{0,25}?(\d+\.?\d*)\s*%"}


def bayes(p: float, h: float, fa: float) -> dict:
    for name, v in (("prior", p), ("hit", h), ("false_alarm", fa)):
        if not 0 <= v <= 1:
            raise ValueError(f"{name} must be a probability in [0,1], got {v}")
    pos = p * h + (1 - p) * fa
    neg = p * (1 - h) + (1 - p) * (1 - fa)
    post = p * h / pos if pos else 0.0
    post_neg = p * (1 - h) / neg if neg else 0.0
    n = 1000
    return {"posterior": post, "posterior_if_negative": post_neg, "overshoot": h - post,
            "flags_per_true_hit": (pos / (p * h)) if p * h else float("inf"),
            "table": {"true_hits": round(n * p * h, 1), "false_alarms": round(n * (1 - p) * fa, 1),
                      "missed": round(n * p * (1 - h), 1), "true_quiet": round(n * (1 - p) * (1 - fa), 1)}}


def _pick(d: dict, field: str):
    for k in KEYS[field]:
        if k in d and isinstance(d[k], (int, float)):
            v = float(d[k])
            return v / 100 if v > 1 else v
    return None


def apply(subject, kind=None, **opts) -> dict:
    k, val = load_subject(subject, kind or (None if isinstance(subject, (list, tuple)) else "text"))
    scenarios, loose = [], []
    if k in ("items", "table"):
        for i, it in enumerate(val):
            got = {fld: _pick(it, fld) for fld in KEYS}
            got.update({fld: _pick(opts, fld) for fld in KEYS if got[fld] is None and _pick(opts, fld) is not None})
            if None in got.values():
                raise ValueError(f"{NAME}: item {label_of(it, i)} lacks {[f for f, v in got.items() if v is None]}")
            scenarios.append((label_of(it, i), got))
    elif k in ("text", "plan"):
        text = ". ".join(val) if k == "plan" else val
        got = {fld: (float(m.group(1)) / 100 if (m := re.search(PAT[fld], text, re.I)) else _pick(opts, fld)) for fld in PAT}
        if None not in got.values():
            scenarios.append(("text", got))
        else:
            loose = [(s[:90], [f"{v:g}{u}" for v, u, _ in numbers_with_units(s)]) for s in sentences(text)
                     if numbers_with_units(s)]
            f = [{"what": f"evidence without a base rate: {nums} in '{s}'", "numbers": nums} for s, nums in loose]
            missing = [fld for fld, v in got.items() if v is None]
            return view(NAME, k, f, f"no posterior: {missing} not stated; {len(loose)} sentences carry numbers that "
                        f"need a base rate before they mean anything", missing=missing, posterior=None)
    else:
        raise ValueError(f"{NAME} reads items or text, not {k}")
    f = []
    for lab, g in scenarios:
        b = bayes(g["prior"], g["hit"], g["false_alarm"])
        t = b["table"]
        f.append({"what": f"{lab}: base {g['prior']:.1%}, hit {g['hit']:.0%}, false alarm {g['false_alarm']:.1%} -> "
                          f"P(true|flag) {b['posterior']:.1%} (naive {g['hit']:.0%}, overshoot {b['overshoot']:+.1%}); "
                          f"per 1000: {t['true_hits']} true hits vs {t['false_alarms']} false alarms",
                  "label": lab, **g, **{x: (round(y, 4) if isinstance(y, float) else y) for x, y in b.items()}})
    worst = max(f, key=lambda d: d["overshoot"])
    return view(NAME, k, f, f"{len(f)} scenario(s); worst base-rate neglect: {worst['label']} reads {worst['hit']:.0%} "
                f"but is {worst['posterior']:.1%}", posterior=worst["posterior"])


def _selftest() -> bool:
    ok = {}
    p = apply(PROBES["text"], kind="text")
    ok["probe text: no base rate stated, so no posterior, and Sharpe 3.4 is listed as unanchored evidence"] = (
        p["stats"]["posterior"] is None and any("3.4" in d["what"] for d in p["findings"]))
    try:
        apply(PROBES["items"])
        ok["probe items without rate keys are refused"] = False
    except ValueError:
        ok["probe items without rate keys are refused"] = True
    m = bayes(0.01, 0.8, 0.096)
    ok["planted mammogram case: 1%, 80%, 9.6% -> 7.76%"] = abs(m["posterior"] - 0.0776) < 0.0005
    q = apply("Signals have a base rate of 2% for real edges. The detector hit rate is 90% and its false alarm rate is 10%.")
    ok["planted text rates parse into a posterior of 15.5%"] = abs(q["findings"][0]["posterior"] - 0.1552) < 0.001
    r = apply([{"name": "a", "prior": 50, "hit": 0.9, "fpr": 0.1}, {"name": "b", "prior": 0.001, "hit": 0.99, "fpr": 0.01}])
    ok["items mode: percent prior 50 read as 0.5, and the rare case has the worst overshoot"] = (
        abs(r["findings"][0]["posterior"] - 0.9) < 1e-9 and r["summary"].split("neglect: ")[1].startswith("b"))
    t = bayes(0.1, 0.5, 0.2)["table"]
    ok["natural-frequency table sums to 1000"] = abs(sum(t.values()) - 1000) < 0.5
    try:
        bayes(1.5, 0.5, 0.1)
        ok["planted bad input (prior 1.5) is refused"] = False
    except ValueError:
        ok["planted bad input (prior 1.5) is refused"] = True
    return report(ok)


def main(argv):
    return run_cli(NAME, apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
