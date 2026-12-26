"""mite_breed: the tournament. Five designed bots a job (founders.txt), five bred from the best of them, all examined.

    python -B mite_breed.py run [--cap 8] [--jobs 8] [--only job,job]    paid: up to 3,200 small Haiku calls, stops at --cap dollars
    python -B mite_breed.py crown                                       free: the log -> mites.json, with who passed
    python -B mite_breed.py --selftest                                  free

Practice: every bot sits 4 questions, those with 2 right or more the other 4. Bred bots come from the hive's own rule
(hive_breed.child: each gene from one parent or the other, one or two then changed at random), parents being the bots with
the lowest spend, a miss priced at MISS; the character comes from either parent, or now and then from another job's bot.
Final: the three best of a job, one of them the plain task with no character (`plain`, the control), sit the held-out questions once.
A bot passes with NEED of them right. The log, mite-log.jsonl beside this file, holds every answer: `run` starts again where it
stopped and never pays for an answer twice. A call that failed is not logged, so it is asked again, not counted wrong.
"""
from __future__ import annotations

import json
import random
import sys
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)]
import mite  # noqa: E402
import mite_jobs as jobs  # noqa: E402

LOG = HERE / "mite-log.jsonl"
MISS, NEED, FINALISTS = 0.01, 0.8, 3            # what a miss costs: the big model then does it itself, about a cent
ALLELES = {"effort": ["", "low", "low", "medium"], "think": ["", "note", "check"], "shots": [0, 0, 1, 2], "votes": [1, 1, 1, 3]}
FIRST = range(jobs.SHOWN, jobs.SHOWN + 4)
SECOND = range(jobs.SHOWN + 4, jobs.SHOWN + jobs.PRACTICE)


def founders() -> dict:
    out = {}
    for line in (HERE / "founders.txt").read_text(encoding="utf-8").splitlines():
        if line.strip() and not line.startswith("#"):
            job, name, genes, say = (x.strip() for x in line.split("|", 3))
            made = dict(g.split("=") for g in genes.split(",") if g)
            out[f"{job}-{name}"] = {"job": job, "born": "designed", "say": say, "genes": {k: int(v) if v.isdigit() else v for k, v in made.items()}}
    return out


def child(a: dict, b: dict, rng: random.Random, strangers: list[str]) -> dict:
    """hive_breed.child's rule on these genes: one gene from either parent, then one or two changed."""
    mum, dad = {**mite.GENES, **a["genes"]}, {**mite.GENES, **b["genes"]}
    genes = {k: rng.choice((mum, dad))[k] for k in ALLELES}
    for k in rng.sample(sorted(ALLELES), rng.choice((1, 1, 2))):
        genes[k] = rng.choice(ALLELES[k])
    say = rng.choice((a["say"], b["say"])) if rng.random() < .75 else rng.choice(strangers)
    return {"job": a["job"], "born": "bred", "say": say, "genes": {k: v for k, v in genes.items() if v != mite.GENES[k]}}


class Book:
    """What has been asked: one row an answer, on disk at once."""

    def __init__(self, cap: float):
        self.lock, self.cap, self.rows, self.failed = threading.Lock(), cap, {}, 0
        for x in LOG.read_text(encoding="utf-8").splitlines() if LOG.is_file() else ():
            r = json.loads(x)
            self.rows[r["stamp"], r["job"], r["n"]] = r
        self.spent = sum(r["cost"] for r in self.rows.values())

    def ask(self, bot: dict, n: int) -> dict | None:
        key = (mite.stamp(bot), bot["job"], n)
        if key in self.rows or self.spent >= self.cap or self.failed >= 40:
            return self.rows.get(key)
        q = jobs.sheet(bot["job"])[n]
        got, cost = mite.answer(bot, q["text"])
        if cost == 0:                                        # no `claude`, no sign-in, no network: not an answer
            with self.lock:
                self.failed += 1
            return None
        row = {"stamp": key[0], "job": bot["job"], "n": n, "ok": jobs.right(bot["job"], got, q), "cost": round(cost, 7), "got": got}
        with self.lock:
            self.rows[key], self.spent = row, self.spent + cost
            with LOG.open("a", encoding="utf-8") as f:
                f.write(json.dumps(row, ensure_ascii=False) + "\n")
        return row

    def score(self, bot: dict, some) -> list[dict]:
        s = mite.stamp(bot)
        return [r for n in some if (r := self.rows.get((s, bot["job"], n)))]


def spend(rows: list[dict]) -> float:
    return sum(r["cost"] + MISS * (not r["ok"]) for r in rows) / len(rows) if rows else 9.0


def held(job: str) -> range:
    return range(jobs.SHOWN + jobs.PRACTICE, len(jobs.sheet(job)))


def practise(book: Book, pool: ThreadPoolExecutor, made: dict) -> None:
    list(pool.map(lambda a: book.ask(*a), [(b, n) for b in made.values() for n in FIRST]))
    good = [b for b in made.values() if sum(r["ok"] for r in book.score(b, FIRST)) >= 2]
    list(pool.map(lambda a: book.ask(*a), [(b, n) for b in good for n in SECOND]))


def population(book: Book, only: list[str], pool=None) -> dict:
    """The designed bots and the control, practised, then the bred ones, practised. The same log always gives the same children."""
    designed = {k: b for k, b in founders().items() if b["job"] in only}
    made = {**designed, **{f"{j}-plain": {"job": j, "born": "control", "say": "", "genes": {}} for j in only}}
    if pool:
        practise(book, pool, made)
    says, kids = [b["say"] for b in founders().values()], {}
    for job in only:
        rng = random.Random(f"mites {job}")
        rows = {k: book.score(b, [*FIRST, *SECOND]) for k, b in made.items() if b["job"] == job}
        best = sorted((k for k in rows if rows[k]), key=lambda k: (-len(rows[k]), spend(rows[k]), k))[:4]
        seen = {mite.stamp(b) for b in made.values() if b["job"] == job}
        for c in range(200):
            mine = [k for k in kids if kids[k]["job"] == job]
            if len(mine) == 5 or len(best) < 2:
                break
            mum, dad = rng.sample(best, 2)
            kid = child(made[mum], made[dad], rng, says)
            if mite.stamp(kid) not in seen:
                seen.add(mite.stamp(kid))
                kids[f"{job}-{mum.partition('-')[2]}x{dad.partition('-')[2]}{len(mine) + 1}"] = {**kid, "parents": [mum, dad]}
    if pool:
        practise(book, pool, kids)
    return {**made, **kids}


def finalists(book: Book, bots: dict, job: str) -> list[str]:
    rows = {k: book.score(b, [*FIRST, *SECOND]) for k, b in bots.items() if b["job"] == job}
    whole = sorted((k for k in rows if len(rows[k]) == jobs.PRACTICE), key=lambda k: (spend(rows[k]), k))
    return [k for k in whole if bots[k]["born"] != "control"][:FINALISTS] + [f"{job}-plain"]


def run(cap: float, workers: int, only: list[str]) -> int:
    book = Book(cap)
    with ThreadPoolExecutor(workers) as pool:
        bots = population(book, only, pool)
        print(f"practice done: {len(bots)} bots, ${book.spent:.2f}", flush=True)
        list(pool.map(lambda a: book.ask(*a), [(bots[k], n) for job in only for k in finalists(book, bots, job) for n in held(job)]))
    print(f"{len(book.rows)} answers, ${book.spent:.2f}, {book.failed} calls failed" + (" STOPPED AT THE CAP" if book.spent >= cap else ""))
    return crown() if book.failed < 40 else 1


def crown() -> int:
    book, out = Book(0), {}
    bots = population(book, list(jobs.TASKS))
    for job in jobs.TASKS:
        last = finalists(book, bots, job)
        for k, b in bots.items():
            if b["job"] != job:
                continue
            rows = book.score(b, [*FIRST, *SECOND])
            if rows:
                b["exam"] = {"stamp": mite.stamp(b), "practice": [sum(r["ok"] for r in rows), len(rows)], "cost": round(sum(r["cost"] for r in rows) / len(rows), 6)}
            final = book.score(b, held(job))
            if k in last and len(final) == len(held(job)):
                right = sum(r["ok"] for r in final)
                b["exam"].update(final=[right, len(final)], cost=round(sum(r["cost"] for r in final) / len(final), 6), passed=right >= NEED * len(final))
            if b["genes"].get("shots"):                  # an installed bot has no sheets: it carries its examples
                b["shown"] = [{"text": q["text"], "best": q["best"]} for q in jobs.sheet(job)[:b["genes"]["shots"]]]
            out[k] = b
    (HERE / "mites.json").write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    done = [b for b in out.values() if mite.standing(b) == "PASSED"]
    print(f"{len(out)} bots, {len(done)} passed, {len({b['job'] for b in done})} of {len(jobs.TASKS)} jobs have one")
    return 0


def selftest() -> int:
    bad, f, rng = [], founders(), random.Random(3)
    bad += [f"{j}: {n} designed bots" for j in jobs.TASKS if (n := sum(b["job"] == j for b in f.values())) != 5]
    bad += [f"{k}: a gene or value mite does not know" for k, b in f.items() if any(v not in ALLELES.get(g, ()) for g, v in b["genes"].items())]
    bad += ["two bots say the same"] * (len({b["say"] for b in f.values()}) != len(f))
    pair = [b for b in f.values() if b["job"] == "sum"][:2]
    kids = [child(*pair, rng, ["You are lost."]) for _ in range(60)]
    bad += ["no child got a stranger's character"] * (not any(k["say"] == "You are lost." for k in kids)) + ["the children are all alike"] * (len({mite.stamp(k) for k in kids}) < 10)
    bad += ["a cheap wrong bot is the best"] * (spend([{"cost": 0.0001, "ok": False}]) < spend([{"cost": 0.002, "ok": True}]))
    print("\n".join(bad) or "MITE BREED OK")
    return bool(bad)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    a = sys.argv[1:]
    if a == ["--selftest"]:
        sys.exit(selftest())
    opt = lambda name, default: a[a.index(name) + 1] if name in a[:-1] else default  # noqa: E731
    if a[:1] == ["run"]:
        sys.exit(run(float(opt("--cap", "8")), int(opt("--jobs", "8")), opt("--only", ",".join(jobs.TASKS)).split(",")))
    if a[:1] == ["crown"]:
        sys.exit(crown())
    print(__doc__.split("\n\n")[1])
    sys.exit(2)
