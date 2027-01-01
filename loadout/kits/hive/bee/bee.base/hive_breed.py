"""hive_breed: evolve the hive's bots. Eleven strategies are the founders; what survives is written to hive-bots.json.

    python hive_breed.py breed <job> [--rounds 2] [--children 5] [--repo R]    evolve on the dev questions, one job
    python hive_breed.py crown [--repo R]                                 examine the survivors on held-out questions, once
    python hive_breed.py --selftest

A bot is a job and its genes (hive.GENES). Its fitness is what a question costs with it: the bot's own bill, plus, for
each miss, what the big model then pays to look for itself (hive_exam.MISS). So a cheap wrong bot is dear.
Breeding keeps the best bot of each size, not one winner: S under $0.001 a question, M under $0.004, L above. That is the
quality-diversity rule (MAP-Elites): a small bot that is right less often is still the right one for a small question.
Every bot first sits 8 questions; one that is 3 or more behind the best of its size there goes no further.
Breeding sees only the odd questions. `crown` puts every survivor before the even ones and gives out the licences, by
Benjamini and Hochberg's rule over all of them at once, since the best of many is partly luck (constitution, article 6).
scratch/hive/<job>.jsonl keeps every bot tried, its genes and its score, the dead ones too.
nearest: workshop/lab/evolverGHM.py (evolves the presets of whole sessions, paid by the session); delta: these are
genes of single small-model calls, scored on known answers.
"""
from __future__ import annotations

import json
import random
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)]
import hive  # noqa: E402
import hive_exam as exam  # noqa: E402

SIZES = (("S", 0.001), ("M", 0.004), ("L", 9.0))
INDEX = ("seek", "twin", "kin", "ripple")

STRATEGIES = {                         # name: (the idea, its genes for an index job)
    "swarm": ("many scouts each read a part of everything, one judge", {}),
    "sieve": ("code throws most of it out for free, one small call reads the rest", {"sieve": 120, "judge": 0}),
    "thesaurus": ("guess the words the code would use, then sieve", {"expand": 1, "sieve": 150, "judge": 0}),
    "mirage": ("imagine the answer's docstring, then look for its likeness", {"expand": "doc", "sieve": 150, "judge": 0}),
    "chorus": ("read three times in three orders and count votes", {"sieve": 200, "votes": 3, "judge": 0}),
    "eyewitness": ("the judge sees real source, not only titles", {"expand": 1, "sieve": 200, "pull": 10, "peek": 700}),
    "bloodline": ("start from what git and the code tie to it, or hop to the relatives of the first picks", {"sieve": 150, "near": 1, "hop": 1}),
    "ladder": ("a tiny bot first; the whole swarm only when it finds nothing", {"expand": 1, "sieve": 60, "judge": 0, "ladder": 1}),
    "alliance": ("code's best guesses and the scouts' go to one judge", {"free": 10, "pull": 8}),
    "bishop": ("Haiku reads it all, one Sonnet call decides on a list of a few lines", {"expand": 1, "sieve": 250, "pull": 10, "judge": "sonnet", "peek": 300}),
    "whisper": ("say less, think less, see less", {"voice": "caveman", "effort": "low", "view": "short", "sieve": 300, "order": "best", "judge": 0}),
}
TEXT = {                               # the same ideas where there is one text and no catalogue
    "swarm": {"shard": 45_000}, "sieve": {"sieve": 20}, "thesaurus": {"expand": 1, "sieve": 20}, "mirage": {"expand": "doc", "sieve": 20},
    "whisper": {"voice": "caveman", "effort": "low"}, "whole": {},
}
WORK = {"plain": {}, "whisper": {"voice": "caveman", "effort": "low"}, "scorer": {"voice": "scorer"}, "deep": {"effort": "high"},
        "detective": {"voice": "detective"}, "sonnet": {"model": "sonnet", "effort": "low"}}

ALLELES = {
    "expand": [0, 1, "doc"], "sieve": [0, 40, 80, 150, 250, 400, 700], "near": [0, 1], "shard": [15_000, 25_000, 45_000, 90_000],
    "view": ["full", "short", "name"], "votes": [1, 1, 2, 3], "judge": [0, 1, 1, "sonnet"], "voice": list(hive.VOICES),
    "effort": ["", "low", "medium", "high"], "order": ["repo", "best", "last"], "pull": [0, 8, 12, 20], "free": [0, 5, 10, 20],
    "peek": [0, 300, 700, 1500], "hop": [0, 0, 1], "ladder": [0, 0, 1],
}
TEXT_ALLELES = {"expand": [0, 1, "doc"], "sieve": [0, 5, 10, 20, 40], "shard": [20_000, 45_000, 90_000, 200_000],
                "voice": list(hive.VOICES), "effort": ["", "low", "medium", "high"]}
WORK_ALLELES = {"voice": list(hive.VOICES), "effort": ["", "low", "medium", "high"], "model": ["haiku", "haiku", "sonnet"]}


def founders(job: str) -> dict:
    if job in INDEX:
        return {name: genes for name, (_, genes) in STRATEGIES.items()}
    return TEXT if job == "sift" else WORK


def alleles(job: str) -> dict:
    got = dict(ALLELES if job in INDEX else TEXT_ALLELES if job == "sift" else WORK_ALLELES)
    if job != "ripple":
        got.pop("near", None)
    return got


def tidy(genes: dict) -> dict:
    """The genes that change anything: a default left out, and one that another gene silences."""
    g = {**hive.GENES, **genes}
    if not g["judge"]:
        g.update(peek=0, hop=0)
    if not g["sieve"]:
        g.update(ladder=0, near=0)
        if not g["free"] and g["order"] == "repo":
            g["expand"] = 0
    return {k: v for k, v in g.items() if v != hive.GENES[k]}


def child(job: str, a: dict, b: dict, rng: random.Random) -> dict:
    """Each gene from one parent or the other, then one or two changed at random."""
    pool, mum, dad = alleles(job), {**hive.GENES, **a}, {**hive.GENES, **b}
    genes = {k: rng.choice((mum, dad))[k] for k in pool}
    for k in rng.sample(sorted(pool), rng.choice((1, 1, 2))):
        genes[k] = rng.choice(pool[k])
    return tidy(genes)


def size(cost: float) -> str:
    return next(name for name, cap in SIZES if cost < cap)


def elites(rows: list[dict]) -> dict:
    """{size: the row with the lowest spend among those that sat every question}."""
    best = {}
    for r in rows:
        if r["whole"] and (r["size"] not in best or r["spend"] < best[r["size"]]["spend"]):
            best[r["size"]] = r
    return best


def breed(job: str, repo: Path, rounds: int, children: int) -> int:
    rng, room, rows, seen = random.Random(f"breed {job}"), exam.Room(job, repo, "dev"), [], set()
    log = Path("scratch/hive")
    log.mkdir(parents=True, exist_ok=True)

    def trial(name: str, genes: dict, round_: int) -> None:
        genes, began = tidy(genes), time.time()
        key = json.dumps(genes, sort_keys=True)
        if key in seen:
            return
        seen.add(key)
        first, total = 8, len(room.sheet)
        ok, cost, alarms = room.answers(genes, range(first))
        rival = elites(rows).get(size(cost))
        whole = not rival or sum(ok) >= sum(rival["ok"][:first]) - 2
        if whole:
            more, dear, wrong = room.answers(genes, range(first, total))
            ok, cost, alarms = ok + more, (cost * first + dear * (total - first)) / total, alarms + wrong
        rows.append({"job": job, "name": name, "round": round_, "genes": genes, "ok": ok, "right": sum(ok), "of": len(ok), "whole": whole,
                     "cost": round(cost, 6), "size": size(cost), "spend": round(cost + (1 - sum(ok) / len(ok)) * room.miss, 5), "alarms": alarms})
        r = rows[-1]
        print(f"{job} r{round_} {name:<22} {r['right']:>2}/{r['of']:<2} ${r['cost']:.5f} {r['size']} spend {r['spend']:.4f} {time.time() - began:.0f}s {json.dumps(genes)}", flush=True)
        (log / f"{job}.jsonl").write_text("".join(json.dumps(x) + "\n" for x in rows), encoding="utf-8")
    for name, genes in founders(job).items():
        trial(name, genes, 0)
    for n in range(1, rounds + 1):
        best = sorted(elites(rows).values(), key=lambda r: r["spend"])
        spare = sorted((r for r in rows if r["whole"]), key=lambda r: r["spend"])[:5]
        for c in range(children):
            mum, dad = best[c % len(best)], rng.choice(spare)
            trial(f"{mum['name'].split('*')[0]}*{n}{'abcdefgh'[c]}", child(job, mum["genes"], dad["genes"], rng), n)
    for s, r in sorted(elites(rows).items()):
        print(f"ELITE {job} {s}: {r['name']} {r['right']}/{r['of']} ${r['cost']} {json.dumps(r['genes'])}")
    return 0


def crown(repo: Path) -> int:
    """Every survivor of every job, plus the founders kept as they are, sits the held-out questions once."""
    kept = {}
    for log in sorted(Path("scratch/hive").glob("*.jsonl")):
        rows = [json.loads(x) for x in log.read_text(encoding="utf-8").splitlines()]
        job = rows[0]["job"]
        room = exam.Room(job, repo, "held")
        rivals = room.rivals()
        chosen = list(elites(rows).values())
        chosen += [r for r in sorted((r for r in rows if r["whole"]), key=lambda r: r["spend"]) if r not in chosen][:1]
        for r in chosen:
            row = exam.sit(job, r["genes"], room, rivals)
            kept[f"{job}-{r['name']}"] = {"job": job, "size": size(row["cost"]), "genes": r["genes"], "dev": f"{r['right']}/{r['of']}", "exam": row}
            print(f"{job:<7} {r['name']:<20} {json.dumps(row)}", flush=True)
    for name, ok in licensed({k: v["exam"] for k, v in kept.items()}).items():
        kept[name]["exam"]["passed"] = ok
    (HERE / hive.BOTS).write_text(json.dumps(kept, indent=1) + "\n", encoding="utf-8")
    print(f"{sum(b['exam']['passed'] for b in kept.values())} of {len(kept)} bots licensed")
    return 0


def licensed(rows: dict, rate: float = 0.05) -> dict:
    """{name: passed}: the exam's own three rules, with chance judged over all bots together (Benjamini and Hochberg)."""
    order, line = sorted(rows, key=lambda k: rows[k]["p"]), 0.0
    for n, name in enumerate(order, 1):
        if rows[name]["p"] <= rate * n / len(order):
            line = rows[name]["p"]
    return {k: exam.verdict(r) and r["p"] <= line for k, r in rows.items()}


def main(argv: list[str]) -> int:
    def opt(name, default):
        return argv[argv.index(name) + 1] if name in argv[:-1] else default
    repo = Path(opt("--repo", ".")).resolve()
    if argv[:1] == ["crown"]:
        return crown(repo)
    if argv[:1] == ["breed"] and len(argv) > 1 and argv[1] in hive.BEES:
        return breed(argv[1], repo, int(opt("--rounds", "2")), int(opt("--children", "5")))
    print(__doc__.split("\n\n")[1])
    return 2


def selftest() -> int:
    bad, rng = [], random.Random(1)
    bad += ["there are not eleven strategies"] * (len(STRATEGIES) != 11)
    for job in hive.BEES:
        for name, genes in founders(job).items():
            bad += [f"{job} {name}: a gene hive does not know"] * bool(set(genes) - set(hive.GENES))
        kids = [child(job, *rng.sample(list(founders(job).values()), 2), rng) for _ in range(40)]
        bad += [f"{job}: a child has a value no gene has"] * any(v not in alleles(job).get(k, []) + [f.get(k) for f in founders(job).values()] for g in kids for k, v in g.items())
        bad += [f"{job}: breeding makes the same bot over and over"] * (len({json.dumps(g, sort_keys=True) for g in kids}) < 10)
    bad += ["a silenced gene was kept"] * (tidy({"judge": 0, "peek": 700, "ladder": 1}) != {"judge": 0})
    row = {"right": 20, "of": 24, "alarms": 0, "aliens": 10}
    got = licensed({"good": {**row, "p": 0.001}, "lucky": {**row, "p": 0.04}, "c": {**row, "p": 0.5}, "d": {**row, "p": 0.6}})
    bad += ["a lucky bot among many was licensed"] * (got != {"good": True, "lucky": False, "c": False, "d": False})
    best = elites([{"whole": True, "size": "S", "spend": 2}, {"whole": True, "size": "S", "spend": 1}, {"whole": False, "size": "S", "spend": 0}])
    bad += ["the wrong bot is the best of its size"] * (best["S"]["spend"] != 1)
    for line in bad:
        print("FAIL", line)
    print("selftest " + ("failed" if bad else "ok"))
    return bool(bad)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(selftest() if sys.argv[1:] == ["--selftest"] else main(sys.argv[1:]))
