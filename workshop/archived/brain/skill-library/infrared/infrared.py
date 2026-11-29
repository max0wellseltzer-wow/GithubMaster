"""infrared - rank the warm items of a subject by activity heat: counts weighted by exponential recency decay (backs infrared).

    python infrared.py --selftest
    python infrared.py <file|text|items.json> [--opt half_life=0.25] [--json]
Text: the text is read as chronological; each content word's heat = sum over its mentions of 0.5 ** (age / half_life),
age = distance from the end as a share of the text. Items: needs an age column (age, age_days, days, days_ago) and an
activity column (edits, mentions, count, commits, hits, or --opt col=NAME); heat = activity * 0.5 ** (age / half_life days).
"""
from __future__ import annotations

import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(SK / "pov-core"))
from pov_core import PROBES, STOP, label_of, load_subject, report, run_cli, view, words  # noqa: E402

NAME = "infrared"
AGE_KEYS = ("age", "age_days", "days", "days_ago")
ACT_KEYS = ("edits", "mentions", "count", "commits", "hits")


def _rank_gap(heat: dict, freq: dict, top: int):
    top = min(top, max(1, len(heat) // 2))   # "warm" must be a minority, or nothing can cool off
    by_heat = sorted(heat, key=lambda k: -heat[k])
    by_freq = sorted(freq, key=lambda k: -freq[k])
    rf = {k: i + 1 for i, k in enumerate(by_freq)}
    f = [{"what": f"#{i + 1} {k}: heat {heat[k]:.3g} (raw {freq[k]:g}, raw rank {rf[k]})", "item": k,
          "heat": round(heat[k], 4)} for i, k in enumerate(by_heat[:top])]
    cold = [k for k in by_freq[:top] if k not in by_heat[:top]]
    f += [{"what": f"cooled off: {k} is raw rank {rf[k]} but outside the top {top} by heat", "item": k} for k in cold]
    return by_heat, f, cold


def _text(text, hl, top):
    ws = [w for w in words(text) if w not in STOP and len(w) >= 3]
    if len(ws) < 5:
        raise ValueError("infrared needs a text with 5+ content words")
    n = len(ws)
    heat, freq = {}, {}
    for i, w in enumerate(ws):
        age = (n - 1 - i) / n
        heat[w] = heat.get(w, 0.0) + 0.5 ** (age / hl)
        freq[w] = freq.get(w, 0) + 1
    order, f, cold = _rank_gap(heat, freq, top)
    return view(NAME, "text", f, f"warmest word '{order[0]}' (half-life {hl:.0%} of the text); {len(cold)} frequent word(s) cooled off",
                warmest=order[0], cooled=cold, half_life=hl)


def _items(items, hl, col):
    age_k = next((k for k in AGE_KEYS if all(isinstance(it.get(k), (int, float)) for it in items)), None)
    act_k = col or next((k for k in ACT_KEYS if all(isinstance(it.get(k), (int, float)) for it in items)), None)
    if age_k is None or act_k is None or act_k not in items[0]:
        raise ValueError(f"infrared items need an age column {AGE_KEYS} and an activity column {ACT_KEYS}")
    heat = {label_of(it, i): it[act_k] * 0.5 ** (max(0.0, it[age_k]) / hl) for i, it in enumerate(items)}
    freq = {label_of(it, i): it[act_k] for i, it in enumerate(items)}
    order, f, cold = _rank_gap(heat, freq, min(5, len(items)))
    return view(NAME, "items", f, f"warmest '{order[0]}' by {act_k} decayed on {age_k} (half-life {hl:g})",
                warmest=order[0], cooled=cold, half_life=hl)


def apply(subject, kind=None, half_life=None, col=None, top=6, **opts) -> dict:
    k, v = load_subject(subject, kind)
    if k == "plan":
        k, v = "text", ". ".join(v)
    if k == "text":
        return _text(v, float(half_life or 0.25), int(top))
    if k in ("items", "table"):
        return _items(v, float(half_life or 7), col)
    raise ValueError(f"infrared reads text or items with an age column, not {k}")


def _selftest() -> bool:
    ok = {}
    p = apply(PROBES["text"])
    ok["probe text: a warmest word exists and it is from the last sentences"] = p["stats"]["warmest"] in words(PROBES["text"][-90:])
    planted = "cache " * 6 + "filler words here and there " * 4 + "screener screener screener"
    t = apply(planted)
    ok["planted text: late 'screener' beats frequent early 'cache' on heat"] = t["stats"]["warmest"] == "screener" and "cache" in t["stats"]["cooled"]
    its = [{"name": "old-busy", "edits": 40, "age": 60}, {"name": "new-quiet", "edits": 5, "age": 0}, {"name": "mid", "edits": 10, "age": 7}]
    r = apply(its)
    ok["planted items: 5 edits today beats 40 edits two months ago"] = r["stats"]["warmest"] == "new-quiet" and "old-busy" in r["stats"]["cooled"]
    ok["longer half-life lets the busy old item win"] = apply(its, half_life=1000)["stats"]["warmest"] == "old-busy"
    for bad, label in ((PROBES["items"], "probe items without an age column"), (PROBES["series"], "a series")):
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
