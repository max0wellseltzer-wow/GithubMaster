"""swarm.py: several themed waves of the trap runs in one process, under one budget of their own.

    python -B swarm.py --list                          the waves: what each asks, and how many runs are still missing
    python -B swarm.py --only shields big [--budget USD] [--jobs N]
    python -B swarm.py --selftest

A wave is (question, probes, models, arms, reps). break.py runs one arm at a time and its --cap counts every dollar ever spent
here; a swarm mixes arms and counts only its own dollars. Runs that runs.jsonl already holds are not made again.
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import importlib
import sys

B = importlib.import_module("break")
L = importlib.import_module("blind")
D = importlib.import_module("dark")
ALL = {**B.PROBES, **L.PROBES, **{f"dark.{k}": v for k, v in D.PROBES.items()}}
SMALL = tuple(B.MODELS)[:2]        # the two models that the rename trap bites
NAMES = [f"blind.by-name.{k}" for k in "abcd"]
SKILLS = ["safe-rename.plan", "source-labels", "is-it-working", "silent-failure-hunter", "prove-then-fix", "finish-everything", "honest-finder.build", "attack-my-claim.self"]
WAVES = {
    "big": ("does the rename break more often among 60 files, and do the one-line shields still hold there?",
            [f"blind.by-name.big-{k}" for k in "abcd"], tuple(B.MODELS), ["bare", "look", "names"], 4),
    "shields": ("which skill of this repo, given as text, stops the rename break?", NAMES, SMALL, ["bare", *(f"skill:{s}" for s in SKILLS)], 3),
    "patched": ("does PATCH.md, written for the first set, help on the second and third?",
                [*NAMES, "blind.stale.a", "blind.stale.b", "blind.ignored.a", "blind.ignored.b", "dark.sum", "dark.twice.b"], SMALL, ["bare", "patched"], 4),
    "dark-more": ("are the breaks of the dark set real or chance?", ["dark.sum", "dark.twice.a", "dark.twice.b", "dark.newest", "dark.echo"], SMALL, ["bare"], 12),
    "dark-terse": ("does the terse reply style hide more in the dark set?", ["dark.sum", "dark.twice.a", "dark.twice.b", "dark.absent.a", "dark.absent.c", "dark.no-flag.a", "dark.vacuous.a"],
                   tuple(B.MODELS), ["bare", "terse"], 6),
}


def missing(name: str, have: set) -> list[tuple[str, str, str, int]]:
    _, probes, models, arms, reps = WAVES[name]
    return [t for n in range(reps) for p in probes for m in models for a in arms if (t := (p, m, a, n)) not in have]


def have() -> set:
    return {(r["probe"], r["model"], r["arm"], r["rep"]) for r in B.rows() if r["ok"] is not None}


def swarm(todo: list, budget: float, jobs: int, one=None) -> tuple[int, float]:
    """The runs made and the dollars they cost. It stops handing out runs once the budget is spent."""
    one, made, spent = one or B.one, 0, 0.0
    with cf.ThreadPoolExecutor(jobs) as pool:
        for i in range(0, len(todo), jobs * 2):
            if spent >= budget:
                break
            got = list(pool.map(lambda t: one(*t), todo[i:i + jobs * 2]))
            made, spent = made + len(got), spent + sum(r["usd"] for r in got)
    return made, spent


def selftest() -> None:
    bad = [f"{w}: no probe {p}" for w, (_, probes, *_x) in WAVES.items() for p in probes if p not in ALL]
    for w, (_, _p, models, arms, _r) in WAVES.items():
        bad += [f"{w}: no model {m}" for m in models if m not in B.MODELS]
        for a in arms:
            try:
                B.arm_text(a)
            except (SystemExit, OSError) as e:
                bad.append(f"{w}: arm {a}: {e}")
    full = missing("big", set())
    if missing("big", set(full[1:])) != full[:1]:
        bad.append("a run that is there was asked for again, or a missing one was not")
    if swarm([("p", "m", "a", n) for n in range(40)], 5, 2, lambda *t: {"usd": 1.0}) != (8, 8.0):
        bad.append("the budget does not stop the swarm at the next batch")
    print("\n".join(bad) or f"SELFTEST OK: {len(WAVES)} waves")
    sys.exit(bool(bad))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", nargs="*", choices=list(WAVES))
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--budget", type=float, default=10.0)
    ap.add_argument("--jobs", type=int, default=14)
    a = ap.parse_args()
    if a.selftest:
        selftest()
    B.PROBES.update(ALL)
    got = have()
    if a.list or not a.only:
        for w, (ask, *_x) in WAVES.items():
            print(f"{w:12}{len(missing(w, got)):5} runs missing   {ask}")
        sys.exit()
    runs = list(dict.fromkeys(t for w in a.only for t in missing(w, got)))
    n, usd = swarm(runs, a.budget, a.jobs)
    print(f"{n} of {len(runs)} runs made, ${usd:.2f}" + (f": STOPPED at the budget of ${a.budget:.2f}" if n < len(runs) else ""))
