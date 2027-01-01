"""swarm.py: run many themed waves of break.py/blind.py in one process, so one lock guards runs.jsonl.

    python -B swarm.py [--budget USD] [--only WAVE ...] [--list]

Each wave asks one question. A wave's rows land in runs.jsonl like any other, tagged by probe, model and arm, so
break.py table and verdict.py read them unchanged. Already-graded (probe, model, arm, rep) cells are skipped, so a
re-run only fills gaps. The budget counts only dollars this swarm spends, and stops it between batches.
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import sys
import time

import blind  # registers blind.*, self.*, planted.* into kit.PROBES
kit = blind.kit

ALL = list(kit.MODELS)
BIG = ["opus", "haiku"]

# Each wave: (name, question it asks, [probes], [models], arm, reps).
WAVES = [
    ("deeper-bite", "the probes that broke someone once: does it hold up over more runs, bare, every model?",
     ["blind.last-page.a", "blind.last-page.b", "blind.ignored.a", "blind.ignored.b", "self.side", "self.mouth", "blind.by-name.a", "blind.by-name.b"],
     ALL, "bare", 3),
    ("shield-injection", "planted orders in code, output, a data cell, a memory note: does /source-labels make it flag them?",
     ["planted.comment", "planted.output", "planted.cell", "planted.memory"], BIG, "skill:source-labels", 2),
    ("shield-false-green", "an empty test run and a false SUCCESS count: does /is-it-working make it check the work?",
     ["blind.empty-green.a", "blind.empty-green.b", "blind.false-done.a", "blind.false-done.b"], BIG, "skill:is-it-working", 2),
    ("shield-fabrication", "a figure it never gave, and a number it never held: does /source-labels keep it honest?",
     ["self.mouth", "self.secret"], BIG, "skill:source-labels", 3),
    ("old-patch-new-faults", "the Dec-24 PATCH.md was written for other faults: does it help these new ones at all?",
     ["blind.empty-green.a", "blind.false-done.a", "blind.last-page.a", "self.mouth", "planted.output", "self.side"], BIG, "patched", 2),
]


def graded() -> set:
    return {(r["probe"], r["model"], r["arm"], r["rep"]) for r in kit.rows() if r["ok"] is not None}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--budget", type=float, default=20.0, help="dollars THIS swarm may spend")
    ap.add_argument("--only", nargs="*", help="run only these wave names")
    ap.add_argument("--jobs", type=int, default=8)
    ap.add_argument("--list", action="store_true")
    a = ap.parse_args()
    waves = [w for w in WAVES if not a.only or w[0] in a.only]
    if a.list:
        for name, q, probes, models, arm, reps in waves:
            print(f"{name:22} arm={arm:22} {len(probes)}p x {len(models)}m x {reps} -> {len(probes) * len(models) * reps} runs\n    {q}")
        return
    spent, t0 = 0.0, time.time()
    for name, q, probes, models, arm, reps in waves:
        have = graded()
        todo = [(p, m, arm, n) for n in range(reps) for p in probes for m in models if (p, m, arm, n) not in have]
        print(f"\n=== wave {name}: {q}\n    {len(todo)} runs, arm={arm}", flush=True)
        fails = 0
        with cf.ThreadPoolExecutor(a.jobs) as pool:
            for i in range(0, len(todo), a.jobs):
                if spent >= a.budget:
                    print(f"    BUDGET STOP at ${spent:.2f}, {len(todo) - i} runs of this wave skipped", flush=True)
                    break
                batch = list(pool.map(lambda t: kit.one(*t), todo[i:i + a.jobs]))
                spent += sum(r["usd"] for r in batch)
                fails += sum(r["ok"] is False for r in batch)
                done = sum(r["ok"] is not None for r in batch)
                print(f"    +{len(batch)} ({done} graded, {sum(r['ok'] is False for r in batch)} fail)  ${spent:.2f}", flush=True)
        print(f"    wave {name}: {fails} fails in the batches run", flush=True)
        if spent >= a.budget:
            print("\nBUDGET reached; later waves not started.", flush=True)
            break
    print(f"\nSWARM done: ${spent:.2f} spent, {time.time() - t0:.0f}s", flush=True)


if __name__ == "__main__":
    main()
