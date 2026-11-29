"""figure-eight - alternate two views repeatedly and record what each pass adds until nothing new appears (backs figure-eight).

    python figure_eight.py --selftest
    python figure_eight.py <file|text|plan|items.json> [--opt seed=WORD_OR_ROW --opt z=1.0] [--json]
Text/plan: loop A (terms -> sentences: every sentence holding a current term) and loop B (sentences -> terms: every
linking term - a content word found in 2+ sentences - inside the reached sentences), from a seed term (default the
top keyword). Items: loop A (rows -> columns where a reached row is extreme, |z| >= z) and loop B (columns -> rows
extreme on a reached column), from a seed row (default the most extreme row). Stops at the first pass that adds
nothing; reports each pass's additions and what the closure never reached.
"""
from __future__ import annotations

import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(SK / "pov-core"))
from pov_core import PROBES, STOP, keywords, label_of, load_subject, numeric_columns, report, run_cli, sentences, view, words, zscores  # noqa: E402

NAME = "figure-eight"


def _loop(seed_side, step_a, step_b, max_pass=20):
    """Alternate step_a (A-set -> new B items) and step_b (B-set -> new A items) until a pass adds nothing."""
    a, b, log = set(seed_side), set(), []
    for p in range(max_pass):
        add = step_a(a) - b if p % 2 == 0 else step_b(b) - a
        log.append(sorted(add))
        if not add:
            break
        (b if p % 2 == 0 else a).update(add)
    return a, b, log


def _text(units, seed):
    terms = [{w for w in words(u) if w not in STOP and len(w) >= 3} for u in units]
    df = {}
    for t in terms:
        for w in t:
            df[w] = df.get(w, 0) + 1
    link = {w for w, c in df.items() if c >= 2}
    kw = keywords(" ".join(units), 20)
    seed = seed or next((w for w, _ in kw if w in link), kw[0][0] if kw else None)
    if not seed or seed not in df:
        raise ValueError("figure-eight found no content-word seed in the text")
    a, b, log = _loop({seed}, lambda ts: {i for i, t in enumerate(terms) if t & ts},
                      lambda ss: {w for i in ss for w in terms[i] & link})
    f = [{"what": f"pass {i + 1} ({'terms->sentences' if i % 2 == 0 else 'sentences->terms'}): +{len(add)} "
                  + (", ".join((f"s{j + 1}" if i % 2 == 0 else j) for j in add)[:150] if add else "nothing new - closed"), "added": len(add)}
         for i, add in enumerate(log)]
    out = [i for i in range(len(units)) if i not in b]
    f += [{"what": f"never reached: s{i + 1} '{units[i][:70]}'"} for i in out]
    return f, seed, len(b), len(units), len(a), len(log)


def _items(items, seed, zt):
    cols = numeric_columns(items)
    if len(items) < 3 or not cols:
        raise ValueError("figure-eight items need 3+ rows and numeric columns")
    labels = [label_of(it, i) for i, it in enumerate(items)]
    z = {c: zscores([it[c] for it in items]) for c in cols}
    s = labels.index(seed) if seed in labels else max(range(len(items)), key=lambda i: max(abs(z[c][i]) for c in cols))
    a, b, log = _loop({s}, lambda rows: {c for c in cols if any(abs(z[c][i]) >= zt for i in rows)},
                      lambda cs: {i for c in cs for i in range(len(items)) if abs(z[c][i]) >= zt})
    f = [{"what": f"pass {i + 1} ({'rows->columns' if i % 2 == 0 else 'columns->rows'}): +{len(add)} "
                  + (", ".join(str(x) if i % 2 == 0 else labels[x] for x in add) if add else "nothing new - closed"), "added": len(add)}
         for i, add in enumerate(log)]
    f += [{"what": f"never reached: row {labels[i]}"} for i in range(len(items)) if i not in a]
    return f, labels[s], len(a), len(items), len(b), len(log)


def apply(subject, kind=None, seed=None, z=1.0, **opts) -> dict:
    k, v = load_subject(subject, kind)
    if k == "text":
        f, sd_, reached, total, other, passes = _text(sentences(v), seed)
        what, oth = "sentences", "terms"
    elif k == "plan":
        f, sd_, reached, total, other, passes = _text(list(v), seed)
        what, oth = "steps", "terms"
    elif k in ("items", "table"):
        f, sd_, reached, total, other, passes = _items(v, seed, float(z))
        what, oth = "rows", "columns"
    else:
        raise ValueError(f"figure-eight reads text, a plan or items, not {k}")
    summ = f"from '{sd_}': closed after {passes} pass(es), reaching {reached} of {total} {what} via {other} {oth}"
    return view(NAME, k, f, summ, seed=sd_, reached=reached, total=total, linked=other, passes=passes)


def _selftest() -> bool:
    ok = {}
    p = apply(PROBES["text"])
    ok["probe text: no word links two sentences, so the loop closes on the seed's one sentence (6 never reached)"] = (
        p["stats"]["reached"] == 1 and p["stats"]["passes"] == 2 and sum(r["what"].startswith("never") for r in p["findings"]) == 6)
    chain = "The cache feeds the screener. The screener ranks stocks. Stocks need fresh bars. Bars come from the feed. Lunch was pasta today."
    c = apply(chain, seed="cache")
    ok["planted chain: 'cache' walks the 4 linked sentences, the lunch sentence is never reached"] = (
        c["stats"]["reached"] == 4 and any("Lunch" in r["what"] for r in c["findings"]))
    ok["planted chain needs several passes, the last adds nothing"] = c["stats"]["passes"] >= 5 and c["findings"][c["stats"]["passes"] - 1]["added"] == 0
    rows = [{"name": "odd", "a": 10.0, "b": 0.0, "c": 0.0}, {"name": "twin", "a": 0.0, "b": 10.0, "c": 0.0}] + \
           [{"name": f"n{i}", "a": 0.0, "b": 0.0, "c": float(i % 2)} for i in range(6)]
    rows[1]["a"] = 10.0
    it = apply(rows, seed="odd")
    ok["planted items: 'odd' pulls column a, column a pulls 'twin', twin pulls column b"] = it["stats"]["reached"] == 2 and it["stats"]["linked"] == 2
    ok["probe items: a closure from the most extreme row is recorded"] = apply(PROBES["items"])["stats"]["passes"] >= 2
    try:
        apply("It is. So it is.", kind="text")
        ok["planted bad input (text with no content word) is refused"] = False
    except ValueError:
        ok["planted bad input (text with no content word) is refused"] = True
    return report(ok)


def main(argv):
    return run_cli(NAME, apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
