"""defocus - blur a text's specifics into category tokens to expose the bare argument skeleton (backs defocus).

    python defocus.py --selftest
    python defocus.py <file|text> [--json]
Tokens: <PCT> <BPS> <MONEY> <DURATION> <NUM> <TIME> <NAME> <SOURCE>. Heuristic regexes, English only.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(SK / "pov-core"))
from pov_core import PROBES, STOP, load_subject, report, run_cli, sentences, view, words  # noqa: E402

NAME = "defocus"
RULES = [
    ("<SOURCE>", re.compile(r"\b(?:from|according to|per|via|says?|said)\s+(?=[A-Z])[A-Z][\w.-]*(?:\s+[A-Z][\w.-]*)*")),
    ("<TIME>", re.compile(r"\b(?:next|last|this)\s+(?:week|month|year|quarter|time|night)\b|\b(?:today|tomorrow|yesterday|"
                          r"nightly|daily|weekly|monday|tuesday|wednesday|thursday|friday|saturday|sunday|"
                          r"\d{4}-\d{2}-\d{2})\b", re.I)),
    ("<MONEY>", re.compile(r"\$\s?\d[\d,.]*\s*[kmb]?\b|\b\d[\d,.]*\s*(?:usd|dollars)\b", re.I)),
    ("<PCT>", re.compile(r"[-+]?\d[\d,.]*\s*%")),
    ("<BPS>", re.compile(r"\b\d[\d,.]*\s*(?:bps|bp)\b", re.I)),
    ("<DURATION>", re.compile(r"\b\d[\d,.]*\s*(?:ms|sec|seconds?|min|minutes?|h|hrs?|hours?|days?|weeks?|months?|years?)\b", re.I)),
    ("<NUM>", re.compile(r"(?<![<\w])[-+]?\d[\d,]*\.?\d*\b")),
]
CLAIM = re.compile(r"\b(because|so|therefore|if|then|will|never|always|must|should|better|worse|wrong|right|"
                   r"beats?|wins?|loses?|lost|fails?|works?)\b", re.I)


def blur_sentence(s: str):
    hits = {}
    for tok, rx in RULES:
        s, n = rx.subn(tok, s)
        hits[tok] = n
    names = 0

    def name(m):
        nonlocal names
        if m.start() == 0 or m.group(0).lower() in STOP or m.group(0) in ("I", "Max"):
            return m.group(0)
        names += 1
        return "<NAME>"
    s = re.sub(r"(?<!<)\b[A-Z][a-zA-Z0-9]*[A-Z0-9][a-zA-Z0-9]*\b|(?<=\s)[A-Z][a-z]+(?=\s|[.,!?])", name, s)
    hits["<NAME>"] = names
    return s, {k: v for k, v in hits.items() if v}


def apply(subject, kind=None, **opts) -> dict:
    k, text = load_subject(subject, kind or (None if isinstance(subject, (list, tuple)) else "text"))
    if k == "plan":
        text = "\n\n".join(text)
    elif k != "text":
        raise ValueError(f"defocus reads text, not {k}")
    sents = sentences(text)
    if not sents:
        raise ValueError("defocus needs non-empty text")
    f, totals, n_tok, bare = [], {}, 0, 0
    for s in sents:
        b, hits = blur_sentence(s)
        for t, n in hits.items():
            totals[t] = totals.get(t, 0) + n
        n_tok += sum(hits.values())
        left = [w for w in words(re.sub(r"<[A-Z]+>", " ", b)) if w not in STOP and len(w) > 2]
        claim = bool(CLAIM.search(b))
        if not claim and hits:
            bare += 1
        tag = "argues" if claim else "details only" if hits else "plain"
        f.append({"what": f"[{tag}] {b[:150]}", "role": tag, "content_left": len(left)})
    all_words = max(1, len(words(text)))
    spec = n_tok / all_words
    return view(NAME, "text", f, f"{n_tok} specifics blurred ({spec:.0%} of words); {sum(d['role'] == 'argues' for d in f)} "
                f"sentences still argue, {bare} were details only", tokens=totals, specificity=round(spec, 4),
                skeleton=" ".join(d["what"].split("] ", 1)[1] for d in f if d["role"] == "argues"))


def _selftest() -> bool:
    ok = {}
    p = apply(PROBES["text"], kind="text")
    sk = p["stats"]["skeleton"]
    ok["probe: Sharpe 3.4 becomes <NUM> and 'next week' becomes <TIME>"] = "<NUM>" in sk and "<TIME>" in sk
    ok["probe: '5 bps' becomes <BPS>"] = p["stats"]["tokens"].get("<BPS>") == 1
    ok["probe: 'from TradingView' becomes <SOURCE>"] = p["stats"]["tokens"].get("<SOURCE>") == 1
    planted = "Revenue hit $12 m on 2026-10-01, up 40%. The job took 15 hours. Alpaca fills beat IBKR fills, so we switch."
    q = apply(planted)
    ok["planted: money, date, pct, duration all blurred"] = all(t in q["stats"]["tokens"] for t in ("<MONEY>", "<TIME>", "<PCT>", "<DURATION>"))
    ok["planted: only the 'so we switch' sentence still argues"] = [d["role"] for d in q["findings"]] == ["details only", "details only", "argues"]
    try:
        apply([1.0, 2.0, 3.0])
        ok["planted bad input (series) is refused"] = False
    except ValueError:
        ok["planted bad input (series) is refused"] = True
    return report(ok)


def main(argv):
    return run_cli(NAME, apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
