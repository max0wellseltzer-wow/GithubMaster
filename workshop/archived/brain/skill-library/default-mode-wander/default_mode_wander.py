"""default-mode-wander - random-walk an idea graph of past prompts to surface unrelated old ideas (backs the skill).

The corpus is Max's past prompts (default <Autotrade root>/MAX_PROMPTS_*.md, read only; or --opt corpus=<file|dir|glob|
literal>), split into IDEAS at '### ' headings (else blank-line paragraphs). Each idea's top 15 content words form
its node; ideas sharing words are linked with Jaccard weight (>= 0.05, --opt link). The walk starts at the idea most similar to
the subject, follows edges at random in proportion to weight, and teleports back to the start with probability 0.05
(the mind returns to the topic, then drifts again), seeded so it repeats. Surfaced = most-visited ideas weighted by
how UNRELATED they are to the subject (visits x (1 - similarity)), each with its hop count from the start and the words of its last hop.

    python default_mode_wander.py "the screener cache" [--opt steps=400 --opt seed=1]
    python default_mode_wander.py --selftest
"""
from __future__ import annotations

import glob
import os
import random
import re
import sys
from collections import deque
from pathlib import Path

SK = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(SK / "pov-core"))
from pov_core import load_subject, view, run_cli, report, PROBES, keywords  # noqa: E402

KINDS = {"text", "plan"}
ROOT = os.environ.get("AUTOTRADE_ROOT") or str(Path(Path.home().anchor) / "Autotrade")   # read only
DEFAULT = str(Path(ROOT) / "MAX_PROMPTS_*.md")


def ideas(spec=None, cap=3_000_000):
    spec = spec or DEFAULT
    if "\n" in spec or len(spec) > 300:
        text = spec
    else:
        p = Path(spec)
        files = sorted(p.glob("*.md")) if p.is_dir() else ([p] if p.is_file() else [Path(x) for x in sorted(glob.glob(spec))])
        text = "\n\n".join(f.read_text(encoding="utf-8", errors="replace") for f in files)[:cap] if files else spec
    if re.search(r"^###\s", text, re.M):
        bits = re.split(r"^###\s+(.*)$", text, flags=re.M)            # [pre, head1, body1, head2, body2, ...]
        parts = [(f"{bits[k].strip()[:20]}#{k // 2 + 1}", bits[k + 1]) for k in range(1, len(bits) - 1, 2)]
    else:
        parts = [(f"para#{k + 1}", p) for k, p in enumerate(re.split(r"\n\s*\n", text))]
    out = [(name, p.strip()) for name, p in parts if len(keywords(p, 15)) >= 4]
    if len(out) < 3:
        raise ValueError("default-mode-wander needs a corpus of >= 3 ideas")
    return out


def jac(a, b):
    return len(a & b) / len(a | b) if a | b else 0.0


def apply(subject, kind=None, **opts) -> dict:
    kind, value = load_subject(subject, kind)
    if kind not in KINDS:
        raise ValueError(f"default-mode-wander reads {sorted(KINDS)}, not {kind}")
    text = "\n".join(value) if kind == "plan" else value
    me = {w for w, _ in keywords(text, 15)}
    if not me:
        raise ValueError("no key terms in the subject")
    docs = ideas(opts.get("corpus"))
    kw = [{w for w, _ in keywords(t, 15)} for _, t in docs]
    n, thr = len(docs), float(opts.get("link", 0.05))
    nb = [[] for _ in range(n)]
    for i in range(n):
        for j in range(i + 1, n):
            w = jac(kw[i], kw[j])
            if w >= thr:
                nb[i].append((j, w))
                nb[j].append((i, w))
    sim = [jac(me, k) for k in kw]
    start = max(range(n), key=lambda i: (sim[i], -i))
    if sim[start] == 0:
        raise ValueError("no idea in the corpus shares a key term with the subject - no foothold")
    rng = random.Random(f"default-mode-wander/{opts.get('seed', 0)}")
    visits, cur = [0] * n, start
    for _ in range(int(opts.get("steps", 400))):
        if not nb[cur] or rng.random() < 0.05:
            cur = start
        else:
            cur = rng.choices([j for j, _ in nb[cur]], weights=[w for _, w in nb[cur]])[0]
        visits[cur] += 1
    prev, q = {start: None}, deque([start])
    while q:
        u = q.popleft()
        for v, _ in nb[u]:
            if v not in prev:
                prev[v] = u
                q.append(v)
    cands = sorted((i for i in range(n) if i != start and visits[i]), key=lambda i: -visits[i] * (1 - sim[i]))
    first = lambda i: re.sub(r"\s+", " ", docs[i][1])[:70]
    f = [{"what": f"foothold idea {docs[start][0]} (similarity {sim[start]:.2f}): {first(start)}", "idea": docs[start][0]}]
    for i in cands[:int(opts.get("top", 5))]:
        path, u = [], i
        while u is not None:
            path.append(u)
            u = prev.get(u)
        bridge = sorted(kw[path[1]] & kw[path[0]]) if len(path) > 1 else []
        f.append({"what": f"WANDERED to idea {docs[i][0]} ({visits[i]} visits, similarity {sim[i]:.2f}, {len(path) - 1} hop(s) "
                          f"via '{', '.join(bridge[:3])}'): {first(i)}", "idea": docs[i][0], "visits": visits[i],
                  "similarity": round(sim[i], 3), "hops": len(path) - 1})
    reach = sum(1 for v in visits if v)
    summary = (f"{n} past ideas, walk reached {reach}; {len(f) - 1} unrelated old idea(s) surfaced"
               + (f", farthest {max(r['hops'] for r in f[1:])} hop(s) from the foothold" if len(f) > 1 else
                  " - the foothold is an island"))
    return view("default-mode-wander", kind, f, summary, ideas=n, reached=reach, surfaced=len(f) - 1, start=docs[start][0])


def _selftest() -> bool:
    ok = {}
    corp = "\n".join([
        "### P1\nscreener cache rebuild nightly job slow bars",
        "### P2\nnightly job bars refresh cache stocks volume",
        "### P3\nstocks volume momentum signal weekly crypto",
        "### P4\nmomentum signal crypto weekly trend breadth",
        "### P5\ntrend breadth sonnet poem music melody",
        "### P6\nisland orchids garden watering tulips roses"])
    v = apply("the screener cache is slow", corpus=corp)
    ok["planted: foothold is the screener/cache idea P1"] = v["stats"]["start"] == "P1#1"
    w = {r["idea"]: r for r in v["findings"][1:]}
    ok["planted: the walk wanders 2+ hops to unrelated momentum/trend ideas"] = any(r["hops"] >= 2 and r["similarity"] == 0 for r in w.values())
    ok["planted: the disconnected garden idea (island) is never reached"] = "P6#6" not in w
    ok["same seed gives the same walk"] = apply("the screener cache is slow", corpus=corp) == v
    pv = apply(PROBES["text"], corpus=corp)
    ok["probe text finds a foothold (screener / nightly job)"] = pv["stats"]["start"] in ("P1#1", "P2#2")
    try:
        apply("orchids", corpus="### a\nalpha beta gamma delta\n### b\nalpha beta gamma delta\n### c\nalpha beta gamma delta")
        ok["planted: a subject with no shared term is refused (no foothold)"] = False
    except ValueError:
        ok["planted: a subject with no shared term is refused (no foothold)"] = True
    try:
        apply(PROBES["series"])
        ok["planted bad input (series) refused"] = False
    except ValueError:
        ok["planted bad input (series) refused"] = True
    return report(ok)


def main(argv):
    return run_cli("default-mode-wander", apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
