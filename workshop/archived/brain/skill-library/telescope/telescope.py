"""telescope - a long text or series reduced to its few coarse features seen from far away (backs the telescope skill).

    python telescope.py --selftest
    python telescope.py <file|text> [--kind text|series] [--opt parts=4] [--json]
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(SK / "pov-core"))
from pov_core import PROBES, keywords, load_subject, mean, report, run_cli, sentences, view, words  # noqa: E402

NAME = "telescope"
KINDS = {"text", "series", "plan"}


def _sections(text: str, parts: int) -> list:
    """Markdown headings if there are >= 2, else blank-line blocks, else equal sentence chunks."""
    heads = [m.start() for m in re.finditer(r"(?m)^#{1,6}\s", text)]
    if len(heads) >= 2:
        cuts = ([0] if heads[0] > 0 else []) + heads + [len(text)]
        return [text[a:b] for a, b in zip(cuts, cuts[1:]) if text[a:b].strip()]
    blocks = [b for b in re.split(r"\n\s*\n", text) if b.strip()]
    if len(blocks) >= 2:
        return blocks
    s = sentences(text)
    n = max(1, min(parts, len(s)))
    return [" ".join(s[i * len(s) // n:(i + 1) * len(s) // n]) for i in range(n)]


def _text(text: str, parts: int):
    secs = _sections(text, parts)
    total = max(1, len(words(text)))
    theme = keywords(text, 5)
    f = [{"what": "far-away theme: " + ", ".join(f"{w} x{c}" for w, c in theme), "feature": "theme"}]
    for i, s in enumerate(secs):
        head = s.strip().splitlines()[0][:50] if s.strip().startswith("#") else f"part {i + 1}"
        gist = [w for w, _ in keywords(s, 2)]
        f.append({"what": f"{head}: {len(words(s)) / total * 100:.0f}% of the words, about {' / '.join(gist) or '-'}",
                  "feature": "section"})
    heavy = max(range(len(secs)), key=lambda i: len(words(secs[i])))
    return view(NAME, "text", f, f"{total} words seen as {len(secs)} blobs; heaviest is blob {heavy + 1}; "
                f"theme '{theme[0][0] if theme else '-'}'", sections=len(secs), words=total)


def _series(x: list, parts: int):
    n = len(x)
    if n < 4:
        raise ValueError("telescope needs a series of at least 4 points")
    parts = max(2, min(parts, n // 2))
    segs = [x[i * n // parts:(i + 1) * n // parts] for i in range(parts)]
    means = [mean(s) for s in segs]
    arrows = "".join("^" if b > a else "v" if b < a else "=" for a, b in zip(means, means[1:]))
    lo, hi = min(x), max(x)
    f = [{"what": f"net drift {x[-1] - x[0]:+.4g} ({(x[-1] / x[0] - 1) * 100 if x[0] else 0:+.1f}%) over {n} points",
          "feature": "drift"},
         {"what": f"range {lo:g} .. {hi:g}; low sits in segment {segs.index(next(s for s in segs if lo in s)) + 1}, "
                  f"high in segment {segs.index(next(s for s in segs if hi in s)) + 1}", "feature": "range"},
         {"what": "segment means " + " ".join(f"{m:.4g}" for m in means) + f"  path {arrows}", "feature": "segments"}]
    return view(NAME, "series", f, f"from far away: {arrows} across {parts} segments, net {x[-1] - x[0]:+.4g}",
                path=arrows, drift=x[-1] - x[0], means=[round(m, 4) for m in means])


def apply(subject, kind=None, parts=4, **opts) -> dict:
    k, v = load_subject(subject, kind)
    if k not in KINDS:
        raise ValueError(f"telescope reads {sorted(KINDS)}, not {k}")
    if k == "plan":
        k, v = "text", "\n\n".join(v)
    if k == "text" and not v.strip():
        raise ValueError("telescope needs non-empty text")
    return _text(v, int(parts)) if k == "text" else _series(v, int(parts))


def _selftest() -> bool:
    ok = {}
    s = apply(PROBES["series"])
    ok["probe series: net drift +9.8 and 4 segments"] = abs(s["stats"]["drift"] - 9.8) < 1e-9 and len(s["stats"]["means"]) == 4
    ok["probe series: far path climbs after the dip segment"] = s["stats"]["path"].endswith("^^")
    t = apply(PROBES["text"], kind="text")
    ok["probe text: a theme line plus one line per blob"] = (t["findings"][0]["feature"] == "theme"
                                                             and len(t["findings"]) == 1 + t["stats"]["sections"])
    md = "# Costs\nfees fees spread slippage fees.\n\n# Data\nbars bars cache bars revise.\n\n# Risk\ndrawdown stop.\n"
    m = apply(md, kind="text")
    ok["planted markdown: three heading blobs with their own gists"] = (
        m["stats"]["sections"] == 3 and "fees" in m["findings"][1]["what"] and "bars" in m["findings"][2]["what"])
    ok["planted ramp 0..99: monotone ^^^ path"] = apply([float(i) for i in range(100)])["stats"]["path"] == "^^^"
    try:
        apply([1.0, 2.0])
        ok["planted bad input (2-point series) is refused"] = False
    except ValueError:
        ok["planted bad input (2-point series) is refused"] = True
    return report(ok)


def main(argv):
    return run_cli(NAME, apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
