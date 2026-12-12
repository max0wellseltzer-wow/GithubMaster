"""intrusive-thought - find the phrase that keeps recurring across many separate prompts (backs intrusive-thought).

The subject (or --opt corpus=<file|dir|glob>) is cut into separate documents: '### ' headings (one per prompt in
the MAX_PROMPTS archives), else '---' rules, else blank-line paragraphs, else sentences. Every 2-4 word phrase that
neither starts nor ends on a stop word is counted ONCE per document (document frequency). A phrase is dropped when a
longer phrase containing it recurs in the same documents (it is the same thought). For each phrase in >= min_docs
(default 3) documents: its share of documents, first and last appearance, and RETURNS - how many times it comes
back after at least one document without it. An intrusive thought recurs widely AND keeps returning.

    python intrusive_thought.py <Autotrade root>/MAX_PROMPTS_2026-10-15.md --kind text
    python intrusive_thought.py x --opt corpus="<Autotrade root>/MAX_PROMPTS_*.md"
    python intrusive_thought.py --selftest
"""
from __future__ import annotations

import glob
import re
import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(SK / "pov-core"))
from pov_core import load_subject, view, run_cli, report, PROBES, sentences, words, STOP  # noqa: E402

KINDS = {"text", "plan"}


def documents(text):
    for rx in (r"^###\s.*$", r"^-{3,}\s*$", r"\n\s*\n"):
        parts = [p for p in re.split(rx, text, flags=re.M) if re.search(r"[A-Za-z]{3}", p)]
        if len(parts) >= 3:
            return parts
    return sentences(text)


def phrases(doc):
    ws = words(doc)
    out = set()
    for n in (2, 3, 4):
        for i in range(len(ws) - n + 1):
            g = ws[i:i + n]
            if g[0] not in STOP and g[-1] not in STOP and len(g[0]) > 2 and len(g[-1]) > 2:
                out.add(" ".join(g))
    return out


def apply(subject, kind=None, **opts) -> dict:
    if opts.get("corpus"):
        files = [Path(x) for x in sorted(glob.glob(str(opts["corpus"])))] or [Path(str(opts["corpus"]))]
        subject = "\n\n".join(f.read_text(encoding="utf-8", errors="replace") for f in files if f.is_file()) or str(opts["corpus"])
        kind = "text"
    kind, value = load_subject(subject, kind)
    if kind not in KINDS:
        raise ValueError(f"intrusive-thought reads {sorted(KINDS)}, not {kind}")
    docs = list(value) if kind == "plan" else documents(value)
    if len(docs) < 3:
        raise ValueError("intrusive-thought needs >= 3 separate prompts, sections or sentences")
    where = {}
    for d, doc in enumerate(docs):
        for p in phrases(doc):
            where.setdefault(p, []).append(d)
    k = int(opts.get("min_docs", 3))
    rec = {p: ds for p, ds in where.items() if len(ds) >= k}
    keep = {p: ds for p, ds in rec.items()
            if not any(p != q and f" {p} " in f" {q} " and len(rec[q]) == len(ds) for q in rec)}
    rows = []
    for p, ds in keep.items():
        returns = sum(1 for a, b in zip(ds, ds[1:]) if b - a > 1)
        rows.append((len(ds), returns, p, ds))
    rows.sort(key=lambda r: (-r[0], -r[1], -len(r[2].split()), r[2]))
    n = len(docs)
    f = [{"what": f"'{p}' in {c}/{n} documents ({c / n:.0%}), first #{ds[0] + 1}, last #{ds[-1] + 1}, returns {r}x after absence",
          "phrase": p, "docs": c, "returns": r, "first": ds[0] + 1, "last": ds[-1] + 1}
         for c, r, p, ds in rows[:int(opts.get("top", 12))]]
    top = f[0] if f else None
    summary = (f"{len(keep)} phrase(s) recur in >= {k} of {n} documents"
               + (f"; most intrusive: '{top['phrase']}' ({top['docs']} docs, returns {top['returns']}x)" if top else ""))
    return view("intrusive-thought", kind, f, summary, documents=n, recurring=len(keep), top=top["phrase"] if top else None)


def _selftest() -> bool:
    ok = {}
    corp = "\n".join(f"### P{i}\n{t}" for i, t in enumerate([
        "check the nightly job status", "write the screener docs", "keep going on skills", "the nightly job failed again",
        "keep going on skills now", "keep going on skills please", "is the nightly job done", "random words about lunch",
        "the nightly job needs a fix"], 1))
    v = apply(corp)
    by = {r["phrase"]: r for r in v["findings"]}
    ok["planted: 'nightly job' recurs in 4 prompts and is the most intrusive"] = v["stats"]["top"] == "nightly job" and by["nightly job"]["docs"] == 4
    ok["planted: 'nightly job' returns 3x after absence (prompts 1, 4, 7, 9)"] = by["nightly job"]["returns"] == 3
    ok["subsumption: 'keep going on skills' kept, its same-docs parts 'keep going' / 'going on skills' dropped"] = (
        "keep going on skills" in by and "going on skills" not in by and "keep going" not in by)
    ok["consecutive 'keep going' run: 3 docs, 1 return"] = by["keep going on skills"]["docs"] == 3 and by["keep going on skills"]["returns"] == 1
    ok["probe text: sentences as documents, no phrase recurs in 3+"] = apply(PROBES["text"])["stats"]["recurring"] == 0
    ok["phrases never start or end on a stop word"] = phrases("the nightly job of the day") == {"nightly job", "job of the day"}
    bad = 0
    for b in (PROBES["series"], "one. two."):
        try:
            apply(b)
        except ValueError:
            bad += 1
    ok["planted bad input (series; fewer than 3 documents) refused"] = bad == 2
    return report(ok)


def main(argv):
    return run_cli("intrusive-thought", apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
