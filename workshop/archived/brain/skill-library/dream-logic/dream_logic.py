"""dream-logic - recombine a text's elements into dream sentences and keep the plausible ones (backs dream-logic).

Each sentence is cut at its first verb (a small verb list, else the first later word ending in -s/-ed: heuristic)
into a SUBJECT and a PREDICATE. Every subject is then joined to every other sentence's predicate - the dream. A
dream is kept only if a BRIDGE exists: a third sentence that mentions a content word of the dream's subject AND a
content word of its predicate, so the text itself already links the two halves without ever stating the dream.
Kept dreams are ranked by bridge count: unstated but plausible hypotheses hidden inside the notes.

    python dream_logic.py notes.md [--opt min_bridge=1] [--opt top=12]
    python dream_logic.py --selftest
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(SK / "pov-core"))
from pov_core import load_subject, view, run_cli, report, PROBES, sentences, STOP  # noqa: E402

KINDS = {"text", "plan"}
VERBS = set("""is are was were will would can could should must has have had does do did came comes come wants want
needs need revises lost loses fails fail stop stops runs run reads read makes make takes take gives shows says rose
fell broke beats beat misses miss feeds feed waits keeps uses use goes went sees saw""".split())
TOK = re.compile(r"[A-Za-z][\w'\-]*|\d[\d.,%]*|[^\s\w]")
MAX_SUBJ, MAX_PRED = 8, 16                     # a subject is a short noun phrase; long run-ons are not cut


def split(sent):
    """(subject, predicate, subject content words, predicate content words) or None."""
    s = sent.strip().rstrip(".!?")
    ms = list(TOK.finditer(s))
    low = [m.group(0).lower() for m in ms]
    v = next((i for i, t in enumerate(low) if t in VERBS), None)
    if v is None:
        v = next((i for i, t in enumerate(low) if i >= 1 and re.fullmatch(r"[a-z]+(?:ed|[^s]s)", t)), None)
    if not v or v > MAX_SUBJ or len(ms) - v > MAX_PRED:
        return None
    content = lambda ts: {t for t in ts if t[0].isalpha() and t not in STOP and t not in VERBS and len(t) > 2}
    cs, cp = content(low[:v]), content(low[v + 1:])
    if not cs or not cp:
        return None
    return s[:ms[v].start()].strip(), s[ms[v].start():].strip(), cs, cp


def apply(subject, kind=None, **opts) -> dict:
    kind, value = load_subject(subject, kind)
    if kind not in KINDS:
        raise ValueError(f"dream-logic reads {sorted(KINDS)}, not {kind}")
    sents = (list(value) if kind == "plan" else sentences(value))[:150]
    parts = {i: p for i, s in enumerate(sents) if (p := split(s))}
    if len(parts) < 2:
        raise ValueError("dream-logic needs >= 2 sentences with a subject and a predicate")
    allw = [{w.lower() for w in re.findall(r"[A-Za-z][\w'\-]*", s)} for s in sents]
    where = {}
    for k, ws in enumerate(allw):
        for w in ws:
            where.setdefault(w, set()).add(k)
    kept, rejected, minb = [], 0, int(opts.get("min_bridge", 1))
    for i, (s_txt, _, s_set, _) in parts.items():
        for j, (_, p_txt, _, p_set) in parts.items():
            if i == j or s_set == parts[j][2]:
                continue
            a = set().union(*(where.get(w, set()) for w in s_set))
            b = set().union(*(where.get(w, set()) for w in p_set))
            br = sorted((a & b) - {i, j})
            if len(br) >= minb:
                kept.append((len(br), i, j, f"{s_txt} {p_txt}.", br))
            else:
                rejected += 1
    kept.sort(key=lambda r: (-r[0], r[1], r[2]))
    f = [{"what": f"DREAM \"{d}\"  (subject of #{i + 1} + predicate of #{j + 1}; bridged by {', '.join('#' + str(k + 1) for k in br)})",
          "dream": d, "bridges": n, "from": [i + 1, j + 1]} for n, i, j, d, br in kept[:int(opts.get("top", 12))]]
    if not kept:
        f.append({"what": "no dream survives: no sentence links any subject to another sentence's predicate"})
    summary = (f"{len(kept)} plausible dream(s) kept, {rejected} rejected from {len(parts)} cut sentences"
               + (f"; strongest: \"{kept[0][3][:70]}\" ({kept[0][0]} bridge(s))" if kept else ""))
    return view("dream-logic", kind, f, summary, kept=len(kept), rejected=rejected, sentences=len(parts))


def _selftest() -> bool:
    ok = {}
    v = apply(PROBES["text"])
    ok["probe text: cuts >= 4 sentences and reports kept + rejected"] = v["stats"]["sentences"] >= 4 and (
        v["stats"]["kept"] + v["stats"]["rejected"]) > 0
    plant = "The cache is slow every morning. The screener misses the open. The cache feeds stale bars at the open."
    pv = apply(plant)
    ok["planted: 'The cache misses the open' is dreamed and bridged by sentence 3"] = any(
        x.get("dream") == "The cache misses the open." and x["from"] == [1, 2] for x in pv["findings"])
    ok["split cuts at the first verb"] = split("The nightly job fails the refresh")[:2] == ("The nightly job", "fails the refresh")
    iso = apply("Apples are green fruit. Rockets need liquid fuel. Violins have four strings.")
    ok["planted unrelated sentences: no dream survives"] = iso["stats"]["kept"] == 0 and iso["stats"]["rejected"] == 6
    ok["deterministic: same text gives the same dreams"] = apply(plant) == pv
    ok["--opt min_bridge=2 keeps fewer than min_bridge=1"] = apply(PROBES["text"], min_bridge=2)["stats"]["kept"] <= v["stats"]["kept"]
    bad = 0
    for b in (PROBES["series"], "Just one sentence here."):
        try:
            apply(b)
        except ValueError:
            bad += 1
    ok["planted bad input (series; a single sentence) refused"] = bad == 2
    return report(ok)


def main(argv):
    return run_cli("dream-logic", apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
