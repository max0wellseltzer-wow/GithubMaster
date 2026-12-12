"""synesthesia - cross the senses: numbers become words, words become numbers (backs the synesthesia skill).
SENSE lens of the point-of-view family.

series -> every value is mapped to a quintile bucket word (deep / low / mid / bright / piercing); the lens reports the
          word melody, its run-length phrase ("bright x3, piercing") and the notes that jump two buckets in one step.
text / plan -> every sentence becomes a feature vector (words, mean word length, digit share, capital share,
          punctuation share); each channel is z-scored and the sentences that stand out (|z| >= 1.5) on any channel
          are named, with the channel.
items -> each numeric column is heard as a melody over the items in order.

    python synesthesia.py --selftest
    python synesthesia.py <file|text> [--json]
"""
from __future__ import annotations

import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]; sys.dont_write_bytecode = True; sys.path.insert(0, str(SK / "pov-core"))
from pov_core import (PROBES, label_of, load_subject, numeric_columns, quantile, report, run_cli, sentences,  # noqa: E402
                      view, words, zscores)

NAME = "synesthesia"
KINDS = {"series", "text", "plan", "items"}
TONES = ["deep", "low", "mid", "bright", "piercing"]
CHANNELS = ("words", "word_len", "digits", "capitals", "punct")


def melody(x):
    if len(x) < 5:
        raise ValueError("synesthesia needs at least 5 values to hear a melody")
    cuts = [quantile(x, q) for q in (0.2, 0.4, 0.6, 0.8)]
    idx = [sum(v > c for c in cuts) for v in x]
    phrase, i = [], 0
    while i < len(idx):
        j = i
        while j + 1 < len(idx) and idx[j + 1] == idx[i]:
            j += 1
        phrase.append(TONES[idx[i]] + (f" x{j - i + 1}" if j > i else ""))
        i = j + 1
    jumps = [(k + 1, TONES[idx[k]], TONES[idx[k + 1]]) for k in range(len(idx) - 1) if abs(idx[k + 1] - idx[k]) >= 2]
    return idx, phrase, jumps


def features(s):
    w = words(s, lower=False)
    n = max(1, len(s))
    return {"words": len(w), "word_len": sum(map(len, w)) / max(1, len(w)),
            "digits": sum(c.isdigit() for c in s) / n, "capitals": sum(c.isupper() for c in s) / n,
            "punct": sum(c in ",;:!?()-%$" for c in s) / n}


def apply(subject, kind=None, **opts) -> dict:
    kd, val = load_subject(subject, kind)
    if kd not in KINDS:
        raise ValueError(f"synesthesia cannot read a {kd} subject")
    if kd == "series":
        idx, phrase, jumps = melody(val)
        f = [{"what": f"melody: {', '.join(phrase)}"}]
        f += [{"what": f"step {k}: {a} -> {b} (two-bucket leap, value {val[k]:g})", "index": k} for k, a, b in jumps]
        return view(NAME, kd, f, f"{len(val)} values heard as {len(phrase)} notes; {len(jumps)} leaps; "
                    f"ends on '{TONES[idx[-1]]}'", tones=idx, leaps=len(jumps))
    if kd == "items":
        f = []
        for col in numeric_columns(val):
            idx, phrase, _ = melody([it[col] for it in val])
            f.append({"what": f"{col}: " + ", ".join(f"{label_of(it, i)}={TONES[t]}" for i, (it, t) in enumerate(zip(val, idx))),
                      "column": col})
        if not f:
            raise ValueError("items have no numeric column to hear")
        return view(NAME, kd, f, f"{len(f)} numeric columns heard over {len(val)} items")
    sents = val if kd == "plan" else sentences(val)
    if len(sents) < 3:
        raise ValueError("synesthesia needs at least 3 sentences to feel a text")
    feats = [features(s) for s in sents]
    z = {c: zscores([ft[c] for ft in feats]) for c in CHANNELS}
    f, loud = [], {}
    for i, s in enumerate(sents):
        hits = [(c, z[c][i]) for c in CHANNELS if abs(z[c][i]) >= 1.5]
        if hits:
            loud[i] = hits
            f.append({"what": f"s{i + 1} " + ", ".join(f"{c} {'loud' if v > 0 else 'hushed'} (z {v:+.1f})" for c, v in hits)
                      + f" | {s[:70]}", "sentence": i + 1, "channels": [c for c, _ in hits]})
    vecs = [[round(feats[i][c], 3) for c in CHANNELS] for i in range(len(sents))]
    return view(NAME, kd, f, f"{len(sents)} sentences felt on {len(CHANNELS)} channels; {len(loud)} stand out",
                channels=list(CHANNELS), vectors=vecs)


def _selftest() -> bool:
    ok = {}
    s = apply(PROBES["series"])
    ok["probe series: a melody of 24 tones, the 105 -> 98.2 crash is a leap"] = (
        len(s["stats"]["tones"]) == 24 and any(x.get("index") == 8 for x in s["findings"]))
    ok["planted spike: the lone 50 in a flat series is 'piercing' at index 5"] = (
        apply([1, 2, 1, 2, 1, 50, 2, 1, 2, 1])["stats"]["tones"][5] == 4)
    t = apply(PROBES["text"])
    ok["probe text: every sentence has a 5-channel vector"] = all(len(v) == 5 for v in t["stats"]["vectors"])
    planted = "The cat sat down. A dog ran off. Pay 123456789 now. The bird flew by. A fox hid well."
    p = apply(planted)
    ok["planted: the digit-heavy sentence is loud on the digits channel"] = any(
        x["sentence"] == 3 and "digits" in x["channels"] for x in p["findings"])
    it = apply(PROBES["items"])
    ok["probe items: three numeric columns heard, trend's sharpe is piercing"] = (
        len(it["findings"]) == 3 and "trend=piercing" in it["findings"][0]["what"])
    for label, bad in (("4-value series", [1, 2, 3, 4]), ("code subject", PROBES["code"])):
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
