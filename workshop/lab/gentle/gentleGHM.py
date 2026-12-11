"""gentle: 14 working models of one bet, each run and judged.

The bet (Max, 2026-12-10): thinking more gently, with less urgency, for longer, with the same budget spent more
gradually, might end up using less. Or more. Each model here turns one dial of speed (stride: how far a step
leaps; width: how much is taken in at once; spacing: the time between steps; concentration: where effort goes;
intensity: how hard each step is thought) and counts what the hurried way and the gentle way each used.

    python -B workshop/lab/gentle/gentleGHM.py                 the table: 9 models run now (no tokens, a few seconds),
                                                               5 live ones shown from their kept readings
    python -B workshop/lab/gentle/gentleGHM.py <model>         one model: its bet, its numbers, where it turns
    python -B workshop/lab/gentle/gentleGHM.py --write         the table and every page, written to RESULTS.md
    python -B workshop/lab/gentle/gentleGHM.py live <model> [--runs 4] [--model haiku]
                                                               SPENDS TOKENS: real sessions, one arm each, on one
                                                               small repair task; the readings are kept, dated
    python -B workshop/lab/gentle/gentleGHM.py --selftest

A model is one file beside this one. An offline model has `model(quick) -> dict`: `urgent` and `gentle` (what
each way used, lower is better), `unit` (what was counted), `price` (what the gentle way paid for it), `edge`
(where the verdict turns), and, when the run has chance in it, `runs` (one number a seed for each way). A live
model has `ARMS` (the settings, environment and words each arm's session gets), `URGENT` and `GENTLE`.
Every model has `BET`, written before its first run and not edited after, and `MEANS`, what it says about how a
session should think.

The verdict is LESS, SAME or MORE. With runs it is called by the bench's own exact test (benchGHM.dealt_chance,
at benchGHM.ODDS_ONE, counted in both directions): a difference that chance makes more than 1 time in 20 is SAME,
whatever the means say. A live verdict is refused (NOT COMPARABLE) when the two arms ran on different models, or
are judged on cost while passing a different share of their runs.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import shutil
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "bench"))
import benchGHM as bench  # noqa: E402

OFFLINE = ("sip", "wald", "halving", "cool", "crowd", "slowburn", "cliff", "stride", "rest")
LIVE = ("effort", "pause", "cap", "breath", "depth")
READINGS = HERE / "readings.json"       # what the live models measured, with the day and the model


def load(name: str):
    spec = importlib.util.spec_from_file_location(f"gentle_{name}", HERE / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def short(number: float) -> str:
    return f"{number:,.0f}" if abs(number) >= 100 else f"{number:.1f}" if abs(number) >= 10 else f"{number:.2f}"


def mean(numbers: list) -> float:
    return sum(numbers) / len(numbers) if numbers else 0.0


def recorded(name: str, module) -> dict:
    """A live model's kept readings as a result; NOT MEASURED when there are none."""
    kept = json.loads(READINGS.read_text(encoding="utf-8")).get(name) if READINGS.is_file() else None
    if not kept:
        return {"verdict": "NOT MEASURED", "unit": "thousandths of a dollar a job, as the CLI prices the session",
                "price": f"run: python -B workshop/lab/gentle/gentleGHM.py live {name}", "rows": []}
    cut = {arm: [row["cut"] for row in rows if row.get("cut")] for arm, rows in kept["arms"].items()}
    arms = {arm: [row for row in rows if not row.get("cut")] for arm, rows in kept["arms"].items()}
    cost = {arm: [1000 * row["cost"] for row in rows] for arm, rows in arms.items()}
    key, counted = getattr(module, "COUNTS", ("cost", "thousandths of a dollar a job, as the CLI prices the session"))
    judged = cost if key == "cost" else {arm: [row[key] for row in rows] for arm, rows in arms.items()}
    rows = []
    for arm, runs in arms.items():
        said_cut = f"{len(cut[arm])} cut short by the API, kept and not counted ({cut[arm][0]})" if cut[arm] else ""
        if not runs:
            rows.append((arm, "no reading" + (": " + said_cut if said_cut else "")))
            continue
        per_second = mean([row["out"] / (row["api_ms"] / 1000) for row in runs if row.get("api_ms")])
        rows.append((arm, (f"missed {mean([r['missed'] for r in runs]):.1f} ({', '.join(str(r['missed']) for r in runs)}), "
                           if "missed" in runs[0] else "") + f"cost {mean(cost[arm]):.1f}, thinking {mean([r['thinking'] for r in runs]):.0f}, "
                          f"said {mean([r['out'] for r in runs]):.0f} (thinking included), read from cache {mean([r['cache_read'] for r in runs]):,.0f}, "
                          f"turns {mean([r['turns'] or 0 for r in runs]):.1f}, tool calls {mean([r['tool_calls'] for r in runs]):.1f}, "
                          f"{mean([r['wall_s'] for r in runs]):.0f} s, {per_second:.0f} tokens said a second, "
                          f"passed {sum(r['passed'] for r in runs)} of {len(runs)}"
                          + (f"; the second sitting read {mean([r['second_read'] for r in runs]):,.0f} from cache and wrote "
                             f"{mean([r['second_write'] for r in runs]):,.0f}" if "second_read" in runs[0] else "")
                          + ("; " + said_cut if said_cut else "")))
        which = {}
        for row in runs:
            for check in row.get("which") or []:
                which[check] = which.get(check, 0) + 1
        if which:
            rows.append((f"  what {arm} missed", ", ".join(f"{check} ({count} of {len(runs)} runs)" for check, count in
                                                             sorted(which.items(), key=lambda item: -item[1]))))
    urgent, gentle = arms.get(module.URGENT), arms.get(module.GENTLE)
    if not urgent or not gentle:
        return {"verdict": "NOT MEASURED", "unit": "thousandths of a dollar a job, as the CLI prices the session", "rows": rows,
                "price": f"no reading yet for {module.GENTLE if urgent else module.URGENT!r}: "
                         f"python -B workshop/lab/gentle/gentleGHM.py live {name}"}
    seen = lambda key: sorted({row.get(key) or kept[key] for row in urgent + gentle})    # noqa: E731
    share = lambda runs: sum(row["passed"] for row in runs) / len(runs)                  # noqa: E731
    refused = ("the two arms ran on different models" if len(seen("model")) > 1 else
               "the arms passed a different share of their runs, and cost alone does not compare a job done with a job "
               "not done" if key == "cost" and share(urgent) != share(gentle) else "")
    return {"urgent": mean(judged[module.URGENT]), "gentle": mean(judged[module.GENTLE]),
            **({"verdict": "NOT COMPARABLE: " + refused} if refused else {"runs": (judged[module.URGENT], judged[module.GENTLE])}),
            "rows": rows,
            "unit": f"{counted} ({module.URGENT} against {module.GENTLE}; {' and '.join(seen('model'))}, "
                    f"{len(urgent)} runs against {len(gentle)}, {' and '.join(seen('when'))})",
            "price": ("" if key == "cost" else f"cost {mean(cost[module.GENTLE]):.1f} against {mean(cost[module.URGENT]):.1f}; ") +
                     f"{mean([r['wall_s'] for r in gentle]):.0f} s a task against {mean([r['wall_s'] for r in urgent]):.0f} s; "
                     f"passed {sum(r['passed'] for r in gentle)} of {len(gentle)} against {sum(r['passed'] for r in urgent)} of {len(urgent)}",
            "edge": (getattr(module, "EDGE", "") + ". " if hasattr(module, "EDGE") else "") +
                    "One small repair task on one model: a reading of this task, not a law (article 8: it expires when the model changes)"}


def judge(got: dict) -> dict:
    """`got` with its verdict: LESS, SAME or MORE for the gentle way. With runs, by the bench's exact test, both ways."""
    if "verdict" in got:
        return got
    urgent, gentle = got["urgent"], got["gentle"]
    if got.get("runs"):
        hurried, gently = (list(side) for side in got["runs"])
        # `paired`: run N of each way met the same draw (the same towns, the same lists), so each pair is dealt
        # within itself. Unpaired, the luck of the draw sat in the noise and hid a real difference (cool, 2026-12-10).
        strata = [([one], [other]) for other, one in zip(hurried, gently)] if got.get("paired") else [(gently, hurried)]
        saving, cost, _ = bench.dealt_chance(strata)
        # Either direction is called, so the chance is doubled: two one-sided calls at 1 in 20 are wrong 1 time in 10.
        got["chance"] = min(1.0, 2 * min(saving, cost))
        got["verdict"] = "SAME" if got["chance"] > bench.ODDS_ONE else "LESS" if saving < cost else "MORE"
    else:
        got["verdict"] = ("SAME" if abs(urgent - gentle) <= 0.01 * max(abs(urgent), abs(gentle), 1e-12)
                          else "LESS" if gentle < urgent else "MORE")
    return got


def result(name: str, quick: bool = False) -> tuple:
    module = load(name)
    return module, judge(module.model(quick) if hasattr(module, "model") else recorded(name, module))


def table(results: dict) -> str:
    lines = [f"{'#':>2}  {'model':9} {'dial':14} {'hurried':>10} {'gentle':>10} {'change':>7}  {'verdict':14} counted"]
    for number, (name, (module, got)) in enumerate(results.items(), 1):
        if "urgent" in got:
            change = f"{(got['gentle'] - got['urgent']) / got['urgent']:+.0%}" if got["urgent"] else "from 0"
            lines.append(f"{number:>2}  {name:9} {module.DIAL:14} {short(got['urgent']):>10} {short(got['gentle']):>10} "
                         f"{change:>7}  {got['verdict'].partition(':')[0]:14} {got['unit']}")
        else:
            lines.append(f"{number:>2}  {name:9} {module.DIAL:14} {'':>10} {'':>10} {'':>7}  {got['verdict'].partition(':')[0]:14} {got['unit']}")
    tally = {}
    for _, got in results.values():
        tally[got["verdict"].partition(":")[0]] = tally.get(got["verdict"].partition(":")[0], 0) + 1
    lines.append("gentle came out (lower is better: it used less, or lost less for the same spend): " + ", ".join(f"{verdict} in {count}" for verdict, count in sorted(tally.items())) +
                 f" of {len(results)} models")
    return "\n".join(lines)


def page(name: str, module, got: dict) -> str:
    lines = [f"{name}: {module.KIND}, dial: {module.DIAL}", f"  bet (written before the run): {module.BET}"]
    if "urgent" in got:
        lines.append(f"  hurried {short(got['urgent'])}, gentle {short(got['gentle'])}: {got['verdict']}"
                     + (f" (chance makes a gap this large {got['chance']:.3f} of the time, either way)".replace(" 0.000 ", " under 0.001 ")
                        if "chance" in got else "")
                     + f". Counted: {got['unit']}")
    else:
        lines.append(f"  {got['verdict']}. Counted: {got['unit']}")
    lines += [f"  price: {got['price']}"] + ([f"  where it turns: {got['edge']}"] if got.get("edge") else [])
    lines += [f"    {label}: {value}" for label, value in got.get("rows") or []]
    lines.append(f"  for a session's thinking: {module.MEANS}")
    return "\n".join(lines)


def measure(name: str, runs: int, model_name: str, only: list | None = None) -> dict:
    """Real sessions: every arm of live model `name` (or the arms in `only`), `runs` times each, arms taken in
    turn so that no arm has a time of day to itself, six at once. An arm with `sittings` does the job in two
    sittings of one kept session, that many seconds apart, and may set its own `runs`. The readings replace
    those arms in readings.json; the other arms stay."""
    module = load(name)
    task = load(getattr(module, "TASK", "ledger_task"))
    sys.path.insert(0, str(HERE.parent))
    import labGHM as lab                        # its subjects make the repo copy, with a stack applied or without
    counted = ("in", "out", "cache_read", "cache_write", "thinking", "turns", "tool_calls", "api_ms")

    def one(arm: str) -> tuple:
        folder = Path(tempfile.mkdtemp(prefix=f"gentle-{name}-")).resolve()
        task.lay(folder)
        dials = module.ARMS[arm]
        if getattr(module, "REPO", False):
            laid, folder = folder, folder.with_name(folder.name + "-repo")
            lab.plugin("subjects", "stack" if dials.get("stack") else "repo").make(
                f"{dials['stack']} on {laid}" if dials.get("stack") else str(laid), folder)
            shutil.rmtree(laid, ignore_errors=True)
        if "sittings" in dials:
            parts = [bench.exam_ask(folder, task.FIRST, model_name, build=True, persist=True,
                                    settings=dials.get("settings"), env=dials.get("env"))]
            if parts[0].get("session"):
                time.sleep(dials["sittings"])
                parts.append(bench.exam_ask(folder, task.SECOND, model_name, build=True, session=parts[0]["session"],
                                            settings=dials.get("settings"), env=dials.get("env")))
                bench.forget_session(parts[0]["session"])
        else:
            parts = [bench.exam_ask(folder, dials.get("says", "") + task.ASK, model_name, build=True,
                                    settings=dials.get("settings"), env=dials.get("env"),
                                    implements=getattr(module, "REPO", False))]
        row = {"when": time.strftime("%Y-%m-%d"), "model": model_name, "cost": sum(part["cost"] for part in parts), "tokens": min(part["tokens"] for part in parts),
               "wall_s": sum(part["seconds"] for part in parts), "passed": task.grade(folder),
               **{key: sum(part["usage"].get(key) or 0 for part in parts) for key in counted}}
        if hasattr(task, "misses"):
            row["which"] = task.misses(folder)
            row["missed"] = len(row["which"])
        if "sittings" in dials and len(parts) == 2:
            row.update(second_read=parts[1]["usage"].get("cache_read") or 0, second_write=parts[1]["usage"].get("cache_write") or 0)
        elif "sittings" in dials:
            row["tokens"] = 0           # the first sitting gave no session to come back to
        why = [str(part["usage"].get("api_error") or part["usage"].get("stop") or "no result") for part in parts
               if part["usage"].get("error") or part["usage"].get("api_error") or part["usage"].get("stop") == "api_error"]
        if why or not row["tokens"]:
            # A session the API cut short (a usage limit, an outage) or that gave no result is kept and marked,
            # never dropped: it is shown as a count and left out of the means. 2026-12-10: two sittings ran into
            # the weekly limit and were first kept as "passed 0 of 2", then dropped without a word. Both were wrong.
            row["cut"] = "; ".join(why) or "no session to come back to, or no result"
        shutil.rmtree(folder, ignore_errors=True)
        return arm, row

    wanted = [arm for arm in module.ARMS if not only or arm in only]
    most = max([runs] + [module.ARMS[arm].get("runs", 0) for arm in wanted])
    jobs = [arm for turn in range(most) for arm in wanted if turn < module.ARMS[arm].get("runs", runs)]
    jobs.sort(key=lambda arm: -module.ARMS[arm].get("sittings", 0))         # the longest waits start first
    arms = {arm: [] for arm in wanted}
    with ThreadPoolExecutor(6) as pool:
        for arm, row in pool.map(one, jobs):
            arms[arm].append(row)
    kept = json.loads(READINGS.read_text(encoding="utf-8")) if READINGS.is_file() else {}
    before = (kept.get(name) or {}).get("arms") or {}
    kept[name] = {"when": time.strftime("%Y-%m-%d"), "model": model_name,
                  "arms": {arm: arms.get(arm) or before.get(arm) or [] for arm in module.ARMS if arm in arms or arm in before}}
    READINGS.write_text(json.dumps(kept, indent=1) + "\n", encoding="utf-8")
    return kept[name]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("what", nargs="*", help="a model's name, or: live <model>")
    parser.add_argument("--write", action="store_true")
    parser.add_argument("--selftest", action="store_true")
    parser.add_argument("--runs", type=int, default=4)
    parser.add_argument("--model", default="haiku")
    parser.add_argument("--arm", action="append", help="live: only this arm (may be given again); the others keep their readings")
    args = parser.parse_args(argv)
    names = OFFLINE + LIVE
    sys.path.insert(0, str(HERE))
    if args.what[:1] == ["live"]:
        if len(args.what) != 2 or args.what[1] not in LIVE:
            print(f"live takes one of: {', '.join(LIVE)}")
            return 2
        measure(args.what[1], args.runs, args.model, args.arm)
        print(page(args.what[1], *result(args.what[1])))
        return 0
    if args.what and args.what[0] not in names:
        print(f"no model called {args.what[0]!r}; there are: {', '.join(names)}")
        return 2
    if args.what:
        print(page(args.what[0], *result(args.what[0])))
        return 0
    results = {name: result(name, quick=args.selftest) for name in names}
    if args.selftest:
        for name, (module, got) in results.items():
            assert module.BET and module.MEANS and module.KIND and module.DIAL, name
            assert got["verdict"] and got["unit"] and got["price"], name
            assert name in LIVE or (got["urgent"] > 0 and got["gentle"] > 0), name
        print(f"GENTLE HOLDS: {len(results)} models, {len(OFFLINE)} run, {len(LIVE)} from kept readings")
        return 0
    print(table(results))
    if args.write:
        body = ["# gentle: results", "", "Generated by `python -B workshop/lab/gentle/gentleGHM.py --write`. Do not edit by hand.",
                "", "```", table(results), "```", ""]
        for name, (module, got) in results.items():
            body += ["```", page(name, module, got), "```", ""]
        (HERE / "RESULTS.md").write_text("\n".join(body), encoding="utf-8")
        print(f"wrote {HERE / 'RESULTS.md'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
