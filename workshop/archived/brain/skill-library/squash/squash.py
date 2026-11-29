"""squash - compress a text to N words and report which ideas survive (backs the squash skill).

Each sentence becomes telegraphese: its content tokens (non-stopwords and numbers) in order. Every token weighs its
frequency in the whole text (repeated terms carry the text's ideas; numbers get a +1 bonus). Sentences are taken in
order of mean token weight until the word budget `n` (default 25) is spent; the next sentence then donates its
heaviest tokens to fill the rest. A sentence SURVIVES if at least half its content tokens are kept, is BRUISED if
some are, and is LOST otherwise. Numbers that do not make it into the squash are listed: they are the details a
25-word summary drops.

    python squash.py <file|text> [--opt n=25] [--json]
    python squash.py --selftest
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(SK / "pov-core"))
from pov_core import PROBES, STOP, load_subject, report, run_cli, sentences, view  # noqa: E402

KINDS = {"text", "plan"}
TOK = re.compile(r"\d[\d.,]*%?|[A-Za-z][A-Za-z'\-]*")


def _content(s):
    return [t for t in TOK.findall(s) if t[0].isdigit() or (t.lower() not in STOP and len(t) > 2)]


def apply(subject, kind=None, n=25, **opts) -> dict:
    k, val = load_subject(subject, kind)
    if k not in KINDS:
        raise ValueError(f"squash reads text, not {k}")
    text = ". ".join(val) if k == "plan" else val
    n = int(n)
    if n < 3:
        raise ValueError("budget n must be at least 3 words")
    sents = [s for s in sentences(text) if _content(s)]
    if not sents:
        raise ValueError("no content words to squash")
    freq = {}
    for s in sents:
        for t in _content(s):
            freq[t.lower()] = freq.get(t.lower(), 0) + 1
    wt = lambda t: freq[t.lower()] + (1 if t[0].isdigit() else 0)                      # noqa: E731
    order = sorted(range(len(sents)), key=lambda i: -sum(map(wt, _content(sents[i]))) / len(_content(sents[i])))
    kept, left = {}, n
    for i in order:
        toks = _content(sents[i])
        if left <= 0:
            break
        if len(toks) <= left:
            kept[i] = list(range(len(toks)))
        else:
            kept[i] = sorted(sorted(range(len(toks)), key=lambda j: -wt(toks[j]))[:left])
        left -= len(kept[i])
    squashed = " / ".join(" ".join(_content(sents[i])[j] for j in kept[i]) for i in sorted(kept))
    findings, tally = [], {"SURVIVES": 0, "BRUISED": 0, "LOST": 0}
    for i, s in enumerate(sents):
        frac = len(kept.get(i, [])) / len(_content(s))
        tag = "SURVIVES" if frac >= 0.5 else "BRUISED" if frac > 0 else "LOST"
        tally[tag] += 1
        findings.append({"what": f"{tag:<8} ({frac:.0%} kept) {s[:110]}", "status": tag, "kept": round(frac, 3), "sentence": i})
    used = {t for i in kept for j, t in enumerate(_content(sents[i])) if j in kept[i]}
    lost_nums = [t for s in sents for t in _content(s) if t[0].isdigit() and t not in used]
    findings.insert(0, {"what": f"squashed to {n - max(left, 0)} words: {squashed}", "squashed": squashed})
    if lost_nums:
        findings.insert(1, {"what": "numbers dropped by the squash: " + ", ".join(lost_nums), "lost_numbers": lost_nums})
    return view("squash", k, findings, f"at {n} words {tally['SURVIVES']} of {len(sents)} sentences survive, "
                f"{tally['BRUISED']} bruised, {tally['LOST']} lost; {len(lost_nums)} numbers dropped", budget=n, **tally)


def _selftest() -> bool:
    ok = {}
    v = apply(PROBES["text"])
    ok["probe: the squash fits the 25-word budget"] = len(v["findings"][0]["squashed"].replace(" / ", " ").split()) <= 25
    ok["probe: some sentences are lost at 25 words"] = v["stats"]["LOST"] >= 1
    planted = "The cache rebuild failed. The cache rebuild failed twice because the cache disk filled. Lunch was nice."
    p = {f["sentence"]: f["status"] for f in apply(planted, n=8)["findings"] if "status" in f}
    ok["planted: at 8 words the cache sentences survive and lunch is lost"] = (
        p[0] == "SURVIVES" and p[1] == "SURVIVES" and p[2] == "LOST")
    ok["planted: a generous budget keeps everything"] = apply(planted, n=100)["stats"]["SURVIVES"] == 3
    ok["probe: plan input is squashed too"] = apply(PROBES["plan"], n=8)["stats"]["budget"] == 8
    try:
        apply(PROBES["series"])
        ok["planted bad input (a series) is refused"] = False
    except ValueError:
        ok["planted bad input (a series) is refused"] = True
    return report(ok)


def main(argv):
    return run_cli("squash", apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
