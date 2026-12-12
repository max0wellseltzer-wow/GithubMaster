"""attention_tempo - measure where time and attention went per topic across a conversation transcript
(backs the attention-tempo skill).

Turns are `Speaker: ...` lines when present, else blank-line paragraphs, else sentences. The topic vocabulary is the
transcript's top content words. Each turn takes the topic word it uses most. Per topic it reports the share of words,
the turns, the longest unbroken run and the returns (times the talk came back to it after leaving). Over topics it
reports an attention Gini (topic words must recur in 2+ turns; turns with none fall into "(other)") (0 = spread evenly, 1 = all on one topic) and words per speaker.

    python attention_tempo.py <transcript file|text> [--json] [--opt topics=8]
    python attention_tempo.py --selftest
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(SK / "pov-core"))
from pov_core import PROBES, keywords, load_subject, report, run_cli, sentences, view, words  # noqa: E402

KINDS = {"text"}
SPEAKER = re.compile(r"^\s*([A-Za-z][\w .\-]{0,24}):\s+(.*)$")


def turns(text: str) -> list:
    lines = [ln for ln in text.splitlines() if ln.strip()]
    if lines and sum(bool(SPEAKER.match(ln)) for ln in lines) >= max(2, len(lines) // 2):
        out = []
        for ln in lines:
            m = SPEAKER.match(ln)
            if m:
                out.append((m.group(1).strip(), m.group(2)))
            elif out:
                out[-1] = (out[-1][0], out[-1][1] + " " + ln)
        return out
    paras = [p for p in re.split(r"\n\s*\n", text) if p.strip()]
    return [("", p) for p in (paras if len(paras) >= 3 else sentences(text))]


def gini(xs: list) -> float:
    xs = sorted(xs)
    n, s = len(xs), sum(xs)
    return 0.0 if n < 2 or s == 0 else sum((2 * (i + 1) - n - 1) * x for i, x in enumerate(xs)) / (n * s)


def apply(subject, kind=None, topics=8, **opts) -> dict:
    k, text = load_subject(subject, kind or "text")
    if k not in KINDS:
        raise ValueError(f"attention-tempo reads a transcript (text), not {k}")
    ts = turns(text)
    if len(ts) < 2:
        raise ValueError("need at least 2 turns to measure attention")
    df = {}
    for _, body in ts:
        for w in set(words(body)):
            df[w] = df.get(w, 0) + 1
    vocab = [w for w, _ in keywords(text, 10 ** 6) if df.get(w, 0) >= 2][:int(topics)]   # recurring words only
    seq, stats, speakers = [], {}, {}
    for spk, body in ts:
        ws = words(body)
        counts = {t: ws.count(t) for t in vocab}
        top = max(vocab, key=lambda t: (counts[t], -vocab.index(t))) if vocab and max(counts.values()) > 0 else "(other)"
        seq.append(top)
        st = stats.setdefault(top, {"words": 0, "turns": 0, "run": 0, "returns": 0})
        st["words"] += len(ws)
        st["turns"] += 1
        if spk:
            speakers[spk] = speakers.get(spk, 0) + len(ws)
    i = 0
    while i < len(seq):
        j = i
        while j + 1 < len(seq) and seq[j + 1] == seq[i]:
            j += 1
        st = stats[seq[i]]
        st["run"] = max(st["run"], j - i + 1)
        if seq[i] in seq[:i]:
            st["returns"] += 1
        i = j + 1
    total = sum(s["words"] for s in stats.values()) or 1
    findings = []
    for t, s in sorted(stats.items(), key=lambda kv: -kv[1]["words"]):
        findings.append({"what": f"{t}: {100 * s['words'] / total:.0f}% of words over {s['turns']} turn(s), "
                                 f"longest run {s['run']}, came back {s['returns']} time(s)", "topic": t,
                         "share": round(s["words"] / total, 3), **s})
    for spk, n in sorted(speakers.items(), key=lambda kv: -kv[1]):
        findings.append({"what": f"speaker {spk}: {100 * n / total:.0f}% of words", "speaker": spk, "words": n})
    g = gini([s["words"] for s in stats.values()])
    switches = sum(1 for a, b in zip(seq, seq[1:]) if a != b)
    top = findings[0]
    summary = (f"{len(ts)} turns, {len(stats)} topics, {switches} topic switches; most attention on "
               f"'{top['topic']}' ({100 * top['share']:.0f}%); attention Gini {g:.2f}")
    return view("attention-tempo", k, findings, summary, turns=len(ts), switches=switches, gini=round(g, 3),
                sequence=seq)


def _selftest() -> bool:
    ok = {}
    v = apply(PROBES["text"])
    ok["probe: every sentence is a turn and shares sum to 1"] = (
        v["stats"]["turns"] == len(sentences(PROBES["text"]))
        and abs(sum(f["share"] for f in v["findings"] if "share" in f) - 1) < 0.01)
    t = ("Max: the cache cache is slow\nClaude: cache rebuilt\nMax: lunch lunch lunch lunch lunch lunch today and a long walk after lunch\n"
         "Claude: lunch sounds good\nMax: back to the cache again")
    p = apply(t)
    by = {f["topic"]: f for f in p["findings"] if "topic" in f}
    ok["planted: lunch holds the most words, cache came back once"] = (
        p["findings"][0]["topic"] == "lunch" and by["cache"]["returns"] == 1 and by["cache"]["run"] == 2)
    ok["planted: speakers detected with word counts"] = {f["speaker"] for f in p["findings"] if "speaker" in f} == {"Max", "Claude"}
    ok["gini is 0 for even attention and near 1 for one topic"] = gini([5, 5, 5]) == 0 and gini([0, 0, 0, 10]) > 0.7
    ok["switch count matches the planted sequence"] = p["stats"]["switches"] == 2
    try:
        apply("just one line", kind="text")
        ok["planted bad input (a single turn) is refused"] = False
    except ValueError:
        ok["planted bad input (a single turn) is refused"] = True
    return report(ok)


def main(argv):
    return run_cli("attention-tempo", apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
