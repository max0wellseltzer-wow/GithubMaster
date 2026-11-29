"""peripheral-vision - what sits at the edges of a text that a center-first read skips (backs peripheral-vision).

    python peripheral_vision.py --selftest
    python peripheral_vision.py <file|text> [--json]
Edges: parentheticals, note/footnote/PS lines, the last sentence, trailing 'etc', one-off proper names, asides after 'also'.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(SK / "pov-core"))
from pov_core import PROBES, STOP, load_subject, report, run_cli, sentences, view, words  # noqa: E402

NAME = "peripheral-vision"
PAREN = re.compile(r"\(([^()]{3,200})\)")
NOTE = re.compile(r"(?im)^\s*(?:note|nb|n\.b\.|ps|p\.s\.|footnote|caveat|aside|\[\^?\d+\]|\*+|\^\d+)\s*[:.)\]]?\s*(.+)$")
TRAIL = re.compile(r"[^.!?\n]*\b(?:etc\.?|and so on|and the like|among others|or whatever)[^.!?\n]*[.!?]?", re.I)
ALSO = re.compile(r"[^.!?\n]*\b(?:also|by the way|incidentally|side note|oh and)\b[^.!?\n]*[.!?]?", re.I)


def apply(subject, kind=None, **opts) -> dict:
    k, text = load_subject(subject, kind or (None if isinstance(subject, (list, tuple)) else "text"))
    if k == "plan":
        text = "\n\n".join(text)
    elif k != "text":
        raise ValueError(f"peripheral-vision reads text, not {k}")
    sents = sentences(text)
    if not sents:
        raise ValueError("peripheral-vision needs non-empty text")
    f = []
    f += [{"what": f"parenthetical: ({m.group(1).strip()[:120]})", "edge": "parenthetical"} for m in PAREN.finditer(text)]
    f += [{"what": f"note line: {m.group(1).strip()[:120]}", "edge": "note"} for m in NOTE.finditer(text)]
    f += [{"what": f"trailing-off: {m.group(0).strip()[:120]}", "edge": "trail"} for m in TRAIL.finditer(text)
          if m.group(0).strip()]
    f += [{"what": f"aside: {m.group(0).strip()[:120]}", "edge": "aside"} for m in ALSO.finditer(text) if m.group(0).strip()]
    if len(sents) >= 3:
        f.append({"what": f"last line: {sents[-1][:120]}", "edge": "last"})
    lower = words(text)
    seen = set()
    for s in sents:
        for w in re.findall(r"\b([A-Z][A-Za-z0-9]+)", s):
            if w.lower() in STOP or w in seen or s.startswith(w):
                continue
            seen.add(w)
            if lower.count(w.lower()) == 1:
                f.append({"what": f"one-off name: {w} (mentioned once, never explained again)", "edge": "one-off"})
    edges = {}
    for d in f:
        edges[d["edge"]] = edges.get(d["edge"], 0) + 1
    return view(NAME, "text", f, f"{len(f)} things at the edges of {len(sents)} sentences: "
                + ", ".join(f"{n} {e}" for e, n in edges.items()), edges=edges)


def _selftest() -> bool:
    ok = {}
    p = apply(PROBES["text"], kind="text")
    ok["probe: trailing 'etc' sentence is caught"] = any(d["edge"] == "trail" and "old version" in d["what"] for d in p["findings"])
    ok["probe: last line 'crowd is always wrong' is caught"] = any(d["edge"] == "last" and "crowd" in d["what"] for d in p["findings"])
    ok["probe: TradingView is a one-off name"] = any(d["edge"] == "one-off" and "TradingView" in d["what"] for d in p["findings"])
    planted = ("The job runs nightly (except on Fridays when the VPN is down). It writes the cache.\n"
               "Note: the cache is stale after 3 days.\nWe also skip ETFs.")
    q = apply(planted)
    ok["planted parenthetical exception is found"] = any(d["edge"] == "parenthetical" and "Fridays" in d["what"] for d in q["findings"])
    ok["planted note line and 'also' aside are found"] = (
        any(d["edge"] == "note" and "stale" in d["what"] for d in q["findings"])
        and any(d["edge"] == "aside" and "ETFs" in d["what"] for d in q["findings"]))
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
