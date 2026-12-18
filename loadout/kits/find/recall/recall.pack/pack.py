"""The best 1,500 tokens for a question: ranked passages in, repeats dropped, the budget filled, a bundle out. Card 027.

    python .claude/hooks/pack.py <question> [--budget 1500] [--ranked] [file ...]
    python pack.py --selftest

Passages come from the files named (cut at blank lines, ranked here by words the question shares, rarer words
counting more) or, with no file, from stdin: blank-line separated passages, which with --ranked are taken as already
ranked by some other index (a grep, a vector search, index.trigram), best first. A passage that repeats a better one
(same words, or 80% of its words shared) is dropped; the rest fill the budget best first (a token taken as 4 bytes;
a best passage over the budget alone is cut to it). Prints the bundle, each passage as "[n] <text>"; prints nothing
when nothing shares a word with the question. Why: card 027, rests on F12 (34 of 36 questions answered at 2,500
tokens against 33 of 36 at 88,600 tokens, Max's cowork test) and system 6. Cost every session: 0 at start; at most
the budget in tokens when used. Measured: not measured (the floor, 30 of 36 frozen cowork questions with the answer
inside the bundle, has not been run). Library: words, rank, select, bundle, run (recall.edges imports them).
"""

from __future__ import annotations

import math
import re
import sys

STOP = set("the and for are but not you all any can had her was one our out has his how its may new now see two who "
           "did get let say she too use what when where which with this that from have been into over then them they "
           "will your about does would could should there their these those than also each such only some".split())


def words(text: str) -> set:
    return {w for w in re.findall(r"[a-z0-9_]{3,}", text.lower()) if w not in STOP}


def cost(text: str) -> int:
    return -(-len(text.encode("utf-8")) // 4)


def split(text: str) -> list:
    return [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]


def rank(question: str, passages: list) -> list:
    """The passages that share a word with the question, best first: the sum of each shared word's rarity (idf)."""
    seen, ask = [words(p) for p in passages], words(question)
    idf = {w: math.log(1 + len(passages) / (1 + sum(w in s for s in seen))) for w in ask}
    score = [sum(idf[w] for w in ask & s) for s in seen]
    order = sorted((i for i in range(len(passages)) if score[i] > 0), key=lambda i: (-score[i], i))
    return [passages[i] for i in order]


def repeats(text: str, kept: list) -> bool:
    mine = words(text)
    return any(not mine or len(mine & words(k)) >= 0.8 * min(len(mine), len(words(k))) for k in kept)


def select(passages: list, budget: int = 1500) -> list:
    """Best first, repeats dropped, as many as fit; a first passage over the budget is cut to it."""
    out, used = [], 0
    for text in passages:
        if repeats(text, out):
            continue
        if not out and cost(text) > budget:
            text = text.encode("utf-8")[: budget * 4].decode("utf-8", "ignore")
        if used + cost(text) <= budget:
            out.append(text)
            used += cost(text)
    return out


def bundle(parts: list) -> str:
    return "\n\n".join(f"[{n}] {p}" for n, p in enumerate(parts, 1))


def run(argv: list, layout=None) -> int:
    budget, ranked, rest = 1500, False, []
    it = iter(argv)
    for a in it:
        if a == "--budget":
            budget = int(next(it, "1500"))
        elif a == "--ranked":
            ranked = True
        else:
            rest.append(a)
    if not rest:
        print("usage: pack.py <question> [--budget N] [--ranked] [file ...]", file=sys.stderr)
        return 2
    question, files = rest[0], rest[1:]
    try:
        text = "\n\n".join(open(f, encoding="utf-8", errors="replace").read() for f in files) if files else sys.stdin.read()
    except OSError as err:
        print(f"pack: {err}", file=sys.stderr)
        return 2
    found = split(text)
    found = found if ranked and not files else rank(question, found)
    parts = layout(found, budget) if layout else select(found, budget)
    if parts:
        print(bundle(parts))
    return 0


def selftest() -> int:
    docs = ["Cache reads cost a tenth of a normal input token.", "The kettle in the kitchen is blue.",
            "cache reads cost a tenth of a normal input token!", "Prompt caching keeps a prefix; a change breaks it for the cache.",
            "Totally unrelated words about lunch." + " pad" * 400]
    got = rank("how do cache reads cost?", docs)
    bad = ["best passage not first"] * (not got or "tenth" not in got[0])
    bad += ["an off-topic passage was ranked"] * any("kettle" in g for g in got)
    sel = select(got, 1500)
    bad += ["a repeat was kept"] * (sum("tenth" in s for s in sel) != 1)
    bad += ["budget overrun"] * (sum(cost(s) for s in select(docs * 50, 200)) > 200)
    bad += ["cut first passage over budget"] * (cost(select(["word " * 2000], 100)[0]) > 100)
    bad += ["spoke with no match"] * (rank("zebra xylophone", docs) != [])
    bad += ["bundle not numbered"] * (not bundle(sel).startswith("[1] "))
    for item in bad:
        print("  " + item)
    print("PACK FAILED" if bad else "PACK OK")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else sys.exit(run(sys.argv[1:]))
