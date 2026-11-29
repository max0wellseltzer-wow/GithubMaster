"""reverse-telescope - shrink a big worry by sizing it against the wholes it belongs to (backs reverse-telescope).

    python reverse_telescope.py --selftest
    python reverse_telescope.py <items.json|table.csv|series|text> [--opt focus=NAME --opt col=NAME] [--json]
Items: the worry is --opt focus (else the row with the most extreme z on col); sized as share of the column's gross,
rank, sd units, ratio to the median, and how much the column mean moves without it. Series: the worry is the worst
single step; sized against the full range, the total path length, the net move and the step sd, plus how often a
step at least that bad already happened. Text: the worry is the sentence with the most alarm words; sized as share of
sentences and words.
"""
from __future__ import annotations

import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(SK / "pov-core"))
from pov_core import PROBES, diff, label_of, load_subject, mean, median, numeric_columns, report, run_cli, sd, sentences, view, words, zscores  # noqa: E402

NAME = "reverse-telescope"
ALARM = set("fail fails failed failure risk loss lost lose crash broke broken bug bugs never always wrong worst error errors "
            "disaster danger stop stopped blew blown panic dead".split())


def _items(items, focus, col):
    cols = numeric_columns(items)
    col = col or (cols[0] if cols else None)
    if col not in cols or len(items) < 3:
        raise ValueError("reverse-telescope items need 3+ rows and a numeric column")
    vals = [it[col] for it in items]
    labels = [label_of(it, i) for i, it in enumerate(items)]
    z = zscores(vals)
    i = labels.index(focus) if focus in labels else max(range(len(vals)), key=lambda j: abs(z[j]))
    gross = sum(abs(v) for v in vals) or 1.0
    rank = 1 + sum(abs(v) > abs(vals[i]) for v in vals)
    rest = vals[:i] + vals[i + 1:]
    med = median(vals)
    f = [{"what": f"'{labels[i]}' {col}={vals[i]:g} is {abs(vals[i]) / gross:.0%} of the gross {col} across {len(vals)} rows", "whole": "gross"},
         {"what": f"rank {rank} of {len(vals)} by size; {z[i]:+.2f} sd from the mean", "whole": "population"},
         {"what": f"{vals[i] / med:.2f}x the median" if med else "the median is 0", "whole": "median"},
         {"what": f"without it the mean {col} moves {mean(vals):.4g} -> {mean(rest):.4g}", "whole": "mean"}]
    return f, labels[i], abs(vals[i]) / gross


def _series(x):
    d = diff(x)
    if len(d) < 5:
        raise ValueError("reverse-telescope needs 6+ points")
    i = min(range(len(d)), key=lambda j: d[j])
    w = d[i]
    path, rng, net = sum(abs(v) for v in d), max(x) - min(x), x[-1] - x[0]
    as_bad = sum(v <= w for v in d)
    f = [{"what": f"worst step {w:+.4g} (bar {i + 1}->{i + 2}) is {abs(w) / rng:.0%} of the full range {rng:.4g}", "whole": "range"},
         {"what": f"{abs(w) / path:.0%} of the {path:.4g} total distance travelled", "whole": "path"},
         {"what": f"{abs(w) / sd(d):.1f} step-sd; net move over the whole series is {net:+.4g}", "whole": "sd"},
         {"what": f"steps at least this bad: {as_bad} of {len(d)}", "whole": "frequency"}]
    return f, f"step {i + 1}", abs(w) / path


def _text(text):
    ss = sentences(text)
    if len(ss) < 2:
        raise ValueError("reverse-telescope needs 2+ sentences")
    score = [sum(w in ALARM for w in words(s)) for s in ss]
    i = max(range(len(ss)), key=lambda j: score[j])
    if score[i] == 0:
        raise ValueError("reverse-telescope found no worry (alarm words) in the text")
    nw = sum(len(words(s)) for s in ss)
    calm = sum(c == 0 for c in score)
    f = [{"what": f"worry: '{ss[i][:90]}' ({score[i]} alarm word(s))", "whole": "focus"},
         {"what": f"1 of {len(ss)} sentences ({1 / len(ss):.0%}); {len(words(ss[i])) / nw:.0%} of the words", "whole": "text"},
         {"what": f"{calm} sentence(s) carry no alarm at all", "whole": "calm"}]
    return f, ss[i][:40], len(words(ss[i])) / nw


def apply(subject, kind=None, focus=None, col=None, **opts) -> dict:
    k, v = load_subject(subject, kind)
    if k in ("items", "table"):
        f, foc, share = _items(v, focus, col)
    elif k == "series":
        f, foc, share = _series(v)
    elif k in ("text", "plan"):
        f, foc, share = _text(v if k == "text" else ". ".join(v))
    else:
        raise ValueError(f"reverse-telescope cannot read {k}")
    summ = f"through the wrong end: '{foc}' is {share:.0%} of its whole" + (" - small once sized" if share < 0.2 else " - genuinely large")
    return view(NAME, k, f, summ, focus=foc, share=round(share, 4))


def _selftest() -> bool:
    ok = {}
    s = apply(PROBES["series"])
    ok["probe series: the worry is the 105.0 -> 98.2 drop (step 8), 6.8 of a 31.0 path (22%)"] = s["stats"]["focus"] == "step 8" and abs(s["stats"]["share"] - 6.8 / 31.0) < 1e-3
    ok["probe text: the worry is the never-lost launch sentence (2 alarm words), 1 of 7 sentences"] = (
        apply(PROBES["text"])["stats"]["focus"].startswith("We will obviously") and "1 of 7 sentences" in apply(PROBES["text"])["findings"][1]["what"])
    rows = [{"name": f"t{i}", "pnl": 10.0} for i in range(19)] + [{"name": "ouch", "pnl": -15.0}]
    r = apply(rows)
    ok["planted one -15 loss among nineteen +10 wins: focus 'ouch', under 10% of gross"] = r["stats"]["focus"] == "ouch" and r["stats"]["share"] < 0.1
    big = [{"name": "a", "pnl": 1.0}, {"name": "b", "pnl": 1.0}, {"name": "c", "pnl": -50.0}]
    ok["planted real disaster: -50 among two +1 stays 'genuinely large'"] = apply(big)["summary"].endswith("genuinely large")
    ok["an explicit focus is honoured"] = apply(PROBES["items"], focus="carry")["stats"]["focus"] == "carry"
    try:
        apply("The sun is out. Lunch was good.")
        ok["planted bad input (text with no worry) is refused"] = False
    except ValueError:
        ok["planted bad input (text with no worry) is refused"] = True
    return report(ok)


def main(argv):
    return run_cli(NAME, apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
