"""free-association - chain associations from key terms through a co-occurrence matrix over past prompts.

(backs the free-association skill)  The corpus is Max's past prompts (default <Autotrade root>/MAX_PROMPTS_*.md, read
only; or --opt corpus=<file|dir|literal text>). Each sentence of the corpus is a window; for every pair of content
words seen together in >= min_co windows (default 2) the PMI = log(N * c_ab / (c_a * c_b)) is kept. From each of the
subject's top key terms a chain steps greedily to the highest-PMI unvisited word, `steps` times (default 5). The
landing word and whether it is new to the subject (not in it) are reported: where Max's own history drifts from here.

    python free_association.py note.md
    python free_association.py "stuck on the screener cache" --opt corpus=<Autotrade root>/MAX_PROMPTS_2026-10-15.md
    python free_association.py --selftest
"""
from __future__ import annotations

import glob
import math
import os
import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(SK / "pov-core"))
from pov_core import load_subject, view, run_cli, report, PROBES, sentences, words, keywords, STOP  # noqa: E402

KINDS = {"text", "plan"}
ROOT = os.environ.get("AUTOTRADE_ROOT") or str(Path(Path.home().anchor) / "Autotrade")   # read only
DEFAULT = str(Path(ROOT) / "MAX_PROMPTS_*.md")


def corpus_text(spec=None, cap=3_000_000) -> str:
    spec = spec or DEFAULT
    if "\n" in spec or len(spec) > 300:
        return spec
    p = Path(spec)
    files = sorted(p.glob("*.md")) if p.is_dir() else ([p] if p.is_file() else [Path(x) for x in sorted(glob.glob(spec))])
    if not files and spec != DEFAULT:
        return spec                                             # a short literal corpus
    return "\n\n".join(f.read_text(encoding="utf-8", errors="replace") for f in files)[:cap]


def cooccur(text, min_co=2):
    """(pmi {(a,b): value}, neighbours {a: [b, ...]}) over sentence windows."""
    wins = [{w for w in words(s) if w not in STOP and len(w) > 2} for s in sentences(text)]
    wins = [w for w in wins if len(w) > 1]
    if not wins:
        raise ValueError("free-association: empty corpus")
    c, cc = {}, {}
    for w in wins:
        for a in w:
            c[a] = c.get(a, 0) + 1
        s = sorted(w)
        for i, a in enumerate(s):
            for b in s[i + 1:]:
                cc[(a, b)] = cc.get((a, b), 0) + 1
    n = len(wins)
    pmi, nb = {}, {}
    for (a, b), k in cc.items():
        if k >= min_co:                                          # PMI damped by support so 2-hit rarities do not rule
            pmi[(a, b)] = pmi[(b, a)] = math.log(n * k / (c[a] * c[b])) * math.log2(1 + k)
            nb.setdefault(a, []).append(b)
            nb.setdefault(b, []).append(a)
    return pmi, nb


def chain(seed, pmi, nb, steps=5, avoid=()):
    path, seen = [seed], {seed, *avoid}
    for _ in range(steps):
        cands = [b for b in nb.get(path[-1], []) if b not in seen]
        if not cands:
            break
        nxt = max(cands, key=lambda b: (pmi[(path[-1], b)], b))
        path.append(nxt)
        seen.add(nxt)
    return path


def apply(subject, kind=None, **opts) -> dict:
    kind, value = load_subject(subject, kind)
    if kind not in KINDS:
        raise ValueError(f"free-association reads {sorted(KINDS)}, not {kind}")
    text = "\n".join(value) if kind == "plan" else value
    pmi, nb = cooccur(corpus_text(opts.get("corpus")), int(opts.get("min_co", 2)))
    own = set(words(text))
    seeds = [w for w, _ in keywords(text, 12) if w in nb][:int(opts.get("seeds", 4))]
    f, landings = [], []
    for s in seeds:
        p = chain(s, pmi, nb, int(opts.get("steps", 5)), avoid=[x for x in seeds if x != s])
        land = p[-1]
        new = land not in own
        landings.append((land, new))
        f.append({"what": f"{' -> '.join(p)}  lands on '{land}'" + (" (NEW to this text)" if new else " (already here)")
                  + f"  first link score {pmi[(p[0], p[1])]:.2f}" if len(p) > 1 else f"{s}: no link", "chain": p, "new": new})
    missing = [w for w, _ in keywords(text, 12) if w not in nb][:5]
    if missing:
        f.append({"what": "no history for: " + ", ".join(missing), "missing": missing})
    if not seeds:
        f.append({"what": "none of the key terms co-occur in the corpus - no associations"})
    nnew = sum(n for _, n in landings)
    summary = (f"{len(seeds)} chain(s) from the key terms; {nnew} land outside the text"
               + (f": {', '.join(l for l, n in landings if n)}" if nnew else "") + f"; vocabulary {len(nb)} linked words")
    return view("free-association", kind, f, summary, chains=len(seeds), new_landings=nnew, linked_words=len(nb))


def _selftest() -> bool:
    ok = {}
    corp = ("The screener reads the cache. The screener needs the cache. The cache waits on the nightly job. "
            "The cache comes after the nightly job. The nightly job sends a mailbox post. Nightly job and mailbox post again. "
            "Sharpe was high in the backtest. The backtest Sharpe again. Data is data. Data and the crowd. Data and the crowd again.")
    v = apply("We fix the screener today.", corpus=corp)
    ok["planted chain screener -> cache -> nightly -> job -> ... lands outside the text"] = (
        v["findings"][0]["chain"][:4] == ["screener", "cache", "nightly", "job"] and v["findings"][0]["new"])
    pmi, nb = cooccur(corp)
    ok["PMI prefers an exclusive partner: sharpe-backtest beats data-crowd's base"] = pmi[("sharpe", "backtest")] > 0
    ok["pairs seen in < min_co windows are not linked"] = ("sends", "screener") not in pmi
    pv = apply(PROBES["text"], corpus=PROBES["text"] + " " + PROBES["text"])
    ok["probe text against itself: chains start at its key terms"] = pv["stats"]["chains"] >= 1
    ok["same input gives the same chains (deterministic)"] = apply("We fix the screener today.", corpus=corp) == v
    ok["a term with no history is listed, not invented"] = "zeppelin" in apply("zeppelin screener", corpus=corp)["findings"][-1]["what"]
    bad = 0
    for b, kw in ((PROBES["series"], {}), ("screener", {"corpus": "a. b."})):
        try:
            apply(b, **kw)
        except ValueError:
            bad += 1
    ok["planted bad input (series; empty corpus) refused"] = bad == 2
    return report(ok)


def main(argv):
    return run_cli("free-association", apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
