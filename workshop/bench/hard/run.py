"""The hard exam: is `--effort low` with thinking off safe? Same questions, same model, two setups, many runs.

    python run.py go [--arms normal,cheap] [--model sonnet] [--reps 2] [--seeds 1,2] [--jobs 6] [--only id,id]
    python run.py go --tools Read,Grep,Glob   no Bash: nothing can be run, every answer is worked out by reading
    python run.py coord [--model sonnet] [--seeds 1,2] [--reps 1]   item 1: a boss that answers itself vs one that fans out to leanp
    python run.py report                      RESULTS.md from results.jsonl (generated; do not edit)
    python run.py --selftest

A thin wrapper around leanp (loadout/kits/limit/run/run.lean/leanp.py): every run is one leanp.ask() in a fresh
copy of the fixture gen.py writes for its seed. The arms differ only in effort and thinking:

    normal   the model's default effort, thinking on
    cheap    --effort low, MAX_THINKING_TOKENS=0

Graded by exact match: the key must stand alone in the one-line answer (a number not inside a bigger number).
Every run appends one line to results.jsonl. Standard library only.
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import statistics
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path[:0] = [str(HERE), str(REPO / "loadout/kits/limit/run/run.lean")]
import gen  # noqa: E402
import leanp  # noqa: E402

ALL = "Bash,Read,Grep,Glob"

ARMS = {"normal": {"effort": "", "think": True}, "cheap": {"effort": "low", "think": False}}
RESULTS = HERE / "results.jsonl"
REPORT = HERE / "RESULTS.md"


def right(answer: str, key: str) -> bool:
    if "," in key:                     # a list: compared with its spaces taken out
        answer = re.sub(r"\s*,\s*", ",", answer)
    return re.search(rf"(?<![\w.,-]){re.escape(key)}(?![\w,]|\.\d)", answer, re.I) is not None


def one(job: tuple, ask=leanp.ask) -> dict:
    arm, model, seed, q, rep, tools = job
    with tempfile.TemporaryDirectory(prefix="hard-") as tmp:
        root = Path(tmp) / "ledgerd"
        qs = {x["id"]: x for x in gen.build(root, seed)}
        got = ask(qs[q]["question"], repo=root, model=model, turns=60, tools=tools, **ARMS[arm])
    row = {"at": time.strftime("%Y-%m-%dT%H:%M"), "arm": arm, "model": model, "seed": seed, "q": q, "rep": rep,
           "tools": tools, "key": qs[q]["answer"], "right": right(got["answer"], qs[q]["answer"]),
           **{k: got[k] for k in ("answer", "ok", "cost_usd", "tokens", "seconds", "turns")}}
    return row


def go(arms: list[str], model: str, reps: int, seeds: list[int], jobs: int, only: list[str] | None,
       tools: str = ALL) -> None:
    with tempfile.TemporaryDirectory() as tmp:
        ids = [q["id"] for q in gen.build(Path(tmp) / "x", 1)]
    ids = [i for i in ids if not only or i in only]
    work = [(arm, model, seed, q, rep, tools) for rep in range(reps) for seed in seeds for q in ids for arm in arms]
    print(f"{len(work)} runs: {len(arms)} arms x {len(ids)} questions x {len(seeds)} seeds x {reps} reps, {model}, tools {tools}")
    with ThreadPoolExecutor(max_workers=jobs) as pool, RESULTS.open("a", encoding="utf-8") as out:
        for row in pool.map(one, work):
            out.write(json.dumps(row) + "\n")
            out.flush()
            print(f"{'ok  ' if row['right'] else 'MISS'} {row['arm']:6} s{row['seed']} {row['q']:14} "
                  f"key={row['key']:8} ${row['cost_usd']:.3f} {row['seconds']:>5}s  {row['answer'][:70]}")
    report()


LEANP = REPO / "loadout/kits/limit/run/run.lean/leanp.py"
COORD = HERE / "coord.jsonl"
SOLO = "Answer each question yourself, using the tools."
FAN = ("You are a coordinator. Do NOT read or search files yourself. Write the questions, one a line and without "
       "their numbers, to questions.txt in the current folder, run exactly: python {leanp} --read --effort low --no-think --fan questions.txt "
       "and reply with the answers it prints.")


def coord(arm: str, model: str, seed: int, rep: int, ask=leanp.ask) -> dict:
    """Item 1 of the 2026-11-27 list: one coordinating session answers the warm questions itself (solo), or only
    plans and sends them to cheap leanp sessions at once (fan). Cost counts the leanp sessions too."""
    with tempfile.TemporaryDirectory(prefix="coord-") as tmp:
        root = Path(tmp) / "ledgerd"
        qs = [q for q in gen.build(root, seed) if not q["id"].startswith(("ledgerscript", "data-rules"))]
        log = Path(tmp) / "leanp.jsonl"
        prompt = ("\n".join(f"{n}. {q['question']}" for n, q in enumerate(qs, 1)) +
                  f"\n\n{SOLO if arm == 'solo' else FAN.format(leanp=LEANP)}\n"
                  f"Final reply: exactly {len(qs)} lines, `n: answer`, nothing else.")
        got = ask(prompt, repo=root, tools=ALL, model=model, effort="", think=True, turns=80, timeout=1500,
                  system="Use the tools to find facts; never guess.", extra_env={"LEANP_LOG": str(log)})
        kids = [json.loads(x) for x in log.read_text().splitlines()] if log.is_file() else []
    lines = dict(re.findall(r"(?m)^\D{0,3}(\d+)\s*[:.)-]\s*(.*)$", got.get("raw", got["answer"])))
    score = sum(right(lines.get(str(n), ""), q["key"] if "key" in q else q["answer"]) for n, q in enumerate(qs, 1))
    return {"at": time.strftime("%Y-%m-%dT%H:%M"), "arm": arm, "model": model, "seed": seed, "rep": rep,
            "right": score, "of": len(qs), "boss_usd": got["cost_usd"], "kids_usd": sum(float(k.get("usd") or 0) for k in kids),
            "kids": len(kids), "boss_tokens": got["tokens"], "seconds": got["seconds"], "answer": got["answer"][:400]}


def report() -> str:
    rows = [json.loads(line) for line in RESULTS.read_text(encoding="utf-8").splitlines()] if RESULTS.is_file() else []
    groups: dict = {}
    for r in rows:
        groups.setdefault((r["model"] + ("" if r.get("tools", ALL) == ALL else " no-bash"), r["arm"]), []).append(r)
    lines = ["# Hard exam results", "", "Generated by `python run.py report` from results.jsonl. Do not edit.", "",
             "| model | arm | runs | right | right % | median $ | median tokens | median s |",
             "|---|---|---|---|---|---|---|---|"]
    for (model, arm), rs in sorted(groups.items()):
        n = len(rs)
        ok = sum(r["right"] for r in rs)
        lines.append(f"| {model} | {arm} | {n} | {ok} | {100 * ok / n:.0f}% | {statistics.median(r['cost_usd'] for r in rs):.3f} | "
                     f"{statistics.median(r['tokens'] for r in rs):,.0f} | {statistics.median(r['seconds'] for r in rs):.0f} |")
    qids = sorted({r["q"] for r in rows})
    arms = sorted(groups)
    lines += ["", "Right / runs per question:", "", "| question | " + " | ".join(f"{m} {a}" for m, a in arms) + " |",
              "|---|" + "---|" * len(arms)]
    for q in qids:
        cells = []
        for key in arms:
            rs = [r for r in groups[key] if r["q"] == q]
            cells.append(f"{sum(r['right'] for r in rs)}/{len(rs)}" if rs else "-")
        lines.append(f"| {q} | " + " | ".join(cells) + " |")
    text = "\n".join(lines) + "\n"
    REPORT.write_text(text, encoding="utf-8")
    print(text)
    return text


def selftest() -> int:
    bad = [f"right({a!r}, {k!r}) should be {want}" for a, k, want in (
        ("90", "90", True), ("The timeout is 90.", "90", True), ("190", "90", False), ("90.5", "90", False),
        ("ember", "ember", True), ("Ember", "ember", True), ("1, -2, 3,4", "1,-2,3,4", True),
        ("1,-2,3,45", "1,-2,3,4", False), ("0,1,-2,3,4", "1,-2,3,4", False), ("embers", "ember", False), ("UNKNOWN", "7", False))
        if right(a, k) != want]
    seen = []

    def fake(question, repo, **kw):
        seen.append((Path(repo), kw))
        return {"answer": "irrelevant", "ok": True, "cost_usd": 0.0, "tokens": 0, "seconds": 0.0, "turns": 1}

    row = one(("cheap", "haiku", 1, "roles", 0, ALL), ask=fake)
    bad += ["the cheap arm did not ask for low effort and no thinking"] * (seen[0][1].get("effort") != "low" or seen[0][1].get("think"))
    bad += ["a row lacks its key"] * (not row["key"])
    bad += ["the copy was not removed"] * seen[0][0].exists()
    one(("normal", "haiku", 1, "roles", 0, "Read,Grep,Glob"), ask=fake)
    bad += ["the normal arm did not keep thinking and default effort"] * (seen[1][1].get("effort") != "" or not seen[1][1].get("think"))
    for item in bad:
        print("  " + item)
    print("HARD RUN FAILED" if bad else "HARD RUN OK")
    return 1 if bad else 0


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    if sys.argv[1:2] == ["--selftest"]:
        return selftest()
    p = argparse.ArgumentParser()
    p.add_argument("cmd", choices=["go", "report", "coord"])
    p.add_argument("--arms", default="normal,cheap")
    p.add_argument("--model", default="sonnet")
    p.add_argument("--reps", type=int, default=2)
    p.add_argument("--seeds", default="1")
    p.add_argument("--jobs", type=int, default=6)
    p.add_argument("--only", default="")
    p.add_argument("--tools", default=ALL, help="e.g. Read,Grep,Glob: no Bash, so no running the code")
    a = p.parse_args()
    if a.cmd == "coord":
        work = [(arm, a.model, s, rep) for rep in range(a.reps) for s in [int(x) for x in a.seeds.split(",")]
                for arm in ("solo", "fan")]
        with ThreadPoolExecutor(max_workers=a.jobs) as pool, COORD.open("a", encoding="utf-8") as out:
            for row in pool.map(lambda w: coord(*w), work):
                out.write(json.dumps(row) + "\n")
                print(f"{row['arm']:4} s{row['seed']} {row['right']}/{row['of']} boss ${row['boss_usd']:.3f} "
                      f"+ {row['kids']} leanp ${row['kids_usd']:.3f} = ${row['boss_usd'] + row['kids_usd']:.3f}  {row['seconds']}s")
        return 0
    if a.cmd == "report":
        report()
        return 0
    go(a.arms.split(","), a.model, a.reps, [int(s) for s in a.seeds.split(",")], a.jobs,
       [x for x in a.only.split(",") if x] or None, a.tools)
    return 0


if __name__ == "__main__":
    sys.exit(main())
