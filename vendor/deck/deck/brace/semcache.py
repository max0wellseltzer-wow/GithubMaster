"""The meaning cache: an answer already paid for is handed back when a new question asks the same thing in other
words, instead of asking a model again.

Agents ask the same questions worded differently ("what's the error" / "figure out this bug"). deck cascade's own
cache matches exact text only. This one compares meanings (deck/lace/sense.py: words folded to stems and synonym
groups, cosine of the two bags) and also requires the subject to agree (file names, numbers, names), so "the error
in auth.py" never answers "the error in db.py". Only answers that passed their check are kept, each under a scope
(the check, or the gateway's system prompt and model), for MAX_AGE_H hours.

    deck router cache                 hits, misses, entries
    deck router cache find "QUESTION" the nearest entries and their scores
    deck router cache clear           empty it
config "semcache": false turns it off; "semcache_at": 0.85 sets how near a meaning must be.
"""
import json
import os
import time

from deck.base import store
from deck.lace import sense

FILE = "semcache.jsonl"
AT = 0.85
MAX_AGE_H = 24
KEEP = 2000


def on() -> bool:
    return store.config().get("semcache", True) is not False


def _at() -> float:
    try:
        return float(store.config().get("semcache_at") or AT)
    except (TypeError, ValueError):
        return AT


def rows() -> list:
    return sense.read_jsonl(store.path(FILE))


def put(question: str, answer: str, scope: str = "", model: str = "") -> None:
    if not on() or not answer.strip():
        return
    rs = rows()
    row = {"t": round(time.time(), 1), "scope": scope, "q": question[:2000], "a": answer, "model": model}
    if len(rs) >= KEEP:
        rs = rs[-(KEEP // 2):] + [row]
        with open(store.path(FILE), "w", encoding="utf-8") as f:
            f.writelines(json.dumps(r, ensure_ascii=False) + "\n" for r in rs)
        return
    with open(store.path(FILE), "a", encoding="utf-8") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")


def near(question: str, scope: str = "", n: int = 5, rs: list | None = None) -> list:
    """[(score, row)] best first, live entries of this scope only; score 0 entries left out."""
    cut = time.time() - MAX_AGE_H * 3600
    got = []
    for r in rows() if rs is None else rs:
        if r.get("scope", "") != scope or r.get("t", 0) < cut:
            continue
        s = sense.same_ask(question, r.get("q", ""), 0.0)
        if s > 0:
            got.append((round(s, 3), r))
    got.sort(key=lambda sr: -sr[0])
    return got[:n]


def get(question: str, scope: str = "") -> dict:
    """The cached row for a question of the same meaning, or {}. Every lookup is one telemetry line."""
    if not on():
        return {}
    t0 = sense.clock()
    best = near(question, scope, 1)
    hit = best and best[0][0] >= _at()
    sense.log("semcache", "hit" if hit else "miss", sense.since(t0), score=best[0][0] if best else 0.0,
              scope=scope[:40])
    return {**best[0][1], "score": best[0][0]} if hit else {}


def clear() -> int:
    n = len(rows())
    try:
        os.remove(store.path(FILE))
    except OSError:
        pass
    return n


def main(a: list) -> int:
    if a and a[0] == "clear":
        print(f"meaning cache emptied ({clear()} entries)")
        return 0
    if a and a[0] == "find":
        q = " ".join(a[1:])
        if not q:
            print('deck router cache find "QUESTION"')
            return 2
        scopes = sorted({r.get("scope", "") for r in rows()})
        found = [(s, r) for sc in scopes for s, r in near(q, sc)]
        for s, r in sorted(found, key=lambda x: -x[0])[:8]:
            print(f"{s:.2f} {'HIT ' if s >= _at() else '    '}[{r.get('scope') or '-'}] {r['q'][:90]}")
        if not found:
            print("nothing of that meaning is cached")
        return 0
    rs = [r for r in sense.rows() if r.get("build") == "semcache"]
    hits = sum(1 for r in rs if r.get("decision") == "hit")
    print(f"meaning cache: {len(rows())} entries; {hits} hits of {len(rs)} lookups"
          + (f" ({hits / len(rs):.0%})" if rs else "") + f"; a hit needs {_at():.2f}" + ("" if on() else "; OFF"))
    return 0
