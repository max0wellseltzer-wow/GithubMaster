"""gentle: 16 working models of one bet, each run and judged.

The bet (Max, 2026-12-10): thinking more gently, with less urgency, for longer, with the same budget spent more
gradually, might end up using less. Or more. Each model here turns one dial of speed (stride: how far a step
leaps; width: how much is taken in at once; spacing: the time between steps; concentration: where effort goes;
intensity: how hard each step is thought) and counts what the hurried way and the gentle way each used.

    python -B workshop/lab/gentle/gentleGHM.py                 the table: 9 models run now (no tokens, a few seconds),
                                                               7 live ones shown from their kept readings
    python -B workshop/lab/gentle/gentleGHM.py <model>         one model: its bet, its numbers, where it turns
    python -B workshop/lab/gentle/gentleGHM.py --write         the table and every page, written to RESULTS.md
    python -B workshop/lab/gentle/gentleGHM.py live <model> [--runs 4] [--model haiku]
                                                               SPENDS TOKENS: real sessions, one arm each, on one
                                                               small repair task; the readings are kept, dated
    python -B workshop/lab/gentle/gentleGHM.py pace [quick|plain|steady|deep|deepest] [--model M]
                                                               how to set a session to a pace, and what that pace
                                                               measured here: depth and cost
    python -B workshop/lab/gentle/gentleGHM.py --selftest

A model is one file beside this one. An offline model has `model(quick) -> dict`: `urgent` and `gentle` (what
each way used, lower is better), `unit` (what was counted), `price` (what the gentle way paid for it), `edge`
(where the verdict turns), and, when the run has chance in it, `runs` (one number a seed for each way). A live
model has `ARMS` (the settings, environment and words each arm's session gets), `URGENT` and `GENTLE`.
Every model has `BET`, written before its first run and not edited after, and `MEANS`, what it says about how a
session should think.

The verdict is LESS, SAME or MORE. With runs it is called by the bench's own exact test (benchGHM.dealt_chance,
at benchGHM.ODDS_ONE, counted in both directions): a difference that chance makes more than 1 time in 20 is SAME,
whatever the means say. A model whose bet names several pairs of arms (`COMPARES`) is held to 1 in 20 over all of
them. A live verdict is refused (NOT COMPARABLE) when the two arms ran on different models, or are judged on cost
while a run of either did not pass.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import shutil
import sys
import tempfile
import textwrap
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "bench"))
import benchGHM as bench  # noqa: E402

OFFLINE = ("sip", "wald", "halving", "cool", "crowd", "slowburn", "cliff", "stride", "rest")
LIVE = ("effort", "pause", "cap", "breath", "depth", "layers", "gear")
READINGS = HERE / "readings.json"       # what the live models measured, with the day and the model on every row
HOME = "haiku"                          # the model the readings are of, unless --model names another


def shelf(name: str, model_name: str) -> str:
    """Where a live model's readings on `model_name` are kept: under its own name on HOME, else `name@model`."""
    return name if model_name == HOME else f"{name}@{model_name}"


def load(name: str):
    spec = importlib.util.spec_from_file_location(f"gentle_{name}", HERE / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def short(number: float) -> str:
    return f"{number:,.0f}" if abs(number) >= 100 else f"{number:.1f}" if abs(number) >= 10 else f"{number:.2f}"


def mean(numbers: list) -> float:
    return sum(numbers) / len(numbers) if numbers else 0.0


def requests(part: dict) -> list:
    """The requests one sitting made to the model, in order, as (read from cache, written to cache), from the
    transcript the launcher keeps; [] when there is none. A request is one round trip: the whole conversation
    goes up again. The CLI's own `turns` is tool calls plus one, and was shown as if it were this until 2026-12-11."""
    seen = {}
    try:
        lines = Path(part["usage"].get("transcript") or "").read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return []
    for line in lines:
        try:
            message = json.loads(line).get("message") or {}
        except ValueError:
            continue
        if isinstance(message, dict) and message.get("role") == "assistant" and message.get("id") not in seen:
            use = message.get("usage") or {}
            seen[message.get("id")] = (use.get("cache_read_input_tokens") or 0, use.get("cache_creation_input_tokens") or 0)
    return list(seen.values())


def recorded(name: str, module, model_name: str = HOME) -> dict:
    """A live model's kept readings on `model_name` as a result; NOT MEASURED when there are none."""
    kept = json.loads(READINGS.read_text(encoding="utf-8")).get(shelf(name, model_name)) if READINGS.is_file() else None
    if not kept:
        return {"verdict": "NOT MEASURED", "unit": "thousandths of a dollar a job, as the CLI prices the session",
                "price": f"run: python -B workshop/lab/gentle/gentleGHM.py live {name}"
                         + ("" if model_name == HOME else f" --model {model_name}"), "rows": []}
    cut = {arm: [row["cut"] for row in rows if row.get("cut")] for arm, rows in kept["arms"].items()}
    arms = {arm: [row for row in rows if not row.get("cut")] for arm, rows in kept["arms"].items()}
    cost = {arm: [1000 * row["cost"] for row in rows] for arm, rows in arms.items()}
    key, counted = getattr(module, "COUNTS", ("cost", "thousandths of a dollar a job, as the CLI prices the session"))
    judged = cost if key == "cost" else {arm: [row[key] for row in rows] for arm, rows in arms.items()}
    rows = []
    for arm, runs in arms.items():
        said_cut = f"{len(cut[arm])} cut short, kept and not counted ({cut[arm][0]})" if cut[arm] else ""
        if not runs:
            rows.append((arm, "no reading" + (": " + said_cut if said_cut else "")))
            continue
        per_second = mean([row["out"] / (row["api_ms"] / 1000) for row in runs if row.get("api_ms")])
        rows.append((arm, (f"missed {mean([r['missed'] for r in runs]):.1f} ({', '.join(str(r['missed']) for r in runs)}), "
                           if "missed" in runs[0] else "") + f"cost {mean(cost[arm]):.1f}, thinking {mean([r['thinking'] for r in runs]):.0f}, "
                          f"said {mean([r['out'] for r in runs]):.0f} (thinking included), read from cache {mean([r['cache_read'] for r in runs]):,.0f}, "
                          + (f"requests {mean([r['requests'] for r in runs]):.1f}, " if all(r.get("requests") for r in runs) else "")
                          + f"tool calls {mean([r['tool_calls'] for r in runs]):.1f}, "
                          f"{mean([r['wall_s'] for r in runs]):.0f} s, {per_second:.0f} tokens said a second, "
                          f"passed {sum(r['passed'] for r in runs)} of {len(runs)}"
                          + (f"; the first sitting alone cost {mean([1000 * r['first_cost'] for r in runs]):.1f}; the first "
                             f"request after the silence read {mean([r['back_read'] for r in runs]):,.0f} from cache and wrote "
                             f"{mean([r['back_write'] for r in runs]):,.0f}" if all("back_read" in r for r in runs) else "")
                          + "".join(f"; {label} {mean([r[shown] for r in runs]):,.0f}" for shown, label in
                                    getattr(module, "SHOWS", {}).items() if shown in runs[0])
                          + ("; " + said_cut if said_cut else "")))
        notes = {}
        for row in runs:
            if row.get("note"):
                notes[row["note"]] = notes.get(row["note"], 0) + 1
        rows += [(f"  {arm}, noted in {count} of {len(runs)} runs", note) for note, count in sorted(notes.items(), key=lambda item: -item[1])]
        # A row that was put back, rebuilt from its transcript, or graded apart from the rest says so on the page.
        # Until 2026-12-11 those marks were in readings.json alone.
        for field, label in (("put_back", "not as first kept"), ("graded", "graded apart")):
            marks = {}
            for row in runs:
                if row.get(field):
                    marks[row[field]] = marks.get(row[field], 0) + 1
            rows += [(f"  {arm}, {count} of {len(runs)} runs {label}", mark) for mark, count in sorted(marks.items(), key=lambda item: -item[1])]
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
    # Cost is judged only between arms that did the job every time: a session that stops early is cheap. Until
    # 2026-12-11 only unlike shares were refused, and 0 of 5 against 0 of 5 was still called LESS.
    refused = ("the two arms ran on different models" if len(seen("model")) > 1 else
               "cost alone does not compare a job done with a job not done, and not every run of both arms passed"
               if key == "cost" and min(share(urgent), share(gentle)) < 1 else "")
    return {"urgent": mean(judged[module.URGENT]), "gentle": mean(judged[module.GENTLE]),
            **({"verdict": "NOT COMPARABLE: " + refused} if refused else {"runs": (judged[module.URGENT], judged[module.GENTLE])}),
            **({"compares": module.COMPARES} if hasattr(module, "COMPARES") else {}),
            "rows": rows,
            "unit": f"{counted} ({module.URGENT} against {module.GENTLE}; {' and '.join(seen('model'))}, "
                    f"{len(urgent)} runs against {len(gentle)}, {' and '.join(seen('when'))})",
            "price": ("" if key == "cost" else f"cost {mean(cost[module.GENTLE]):.1f} against {mean(cost[module.URGENT]):.1f}; ") +
                     f"{mean([r['wall_s'] for r in gentle]):.0f} s a task against {mean([r['wall_s'] for r in urgent]):.0f} s; "
                     f"passed {sum(r['passed'] for r in gentle)} of {len(gentle)} against {sum(r['passed'] for r in urgent)} of {len(urgent)}",
            "edge": ((("" if model_name == HOME else f"(what follows was read on {HOME}) ") + module.EDGE + ". ") if hasattr(module, "EDGE") else "") +
                    "One small repair task on one model: a reading of this task, not a law (article 8: it expires when the model changes)"}


def judge(got: dict) -> dict:
    """`got` with its verdict: LESS, SAME or MORE for the gentle way. With runs, by the bench's exact test, both ways."""
    if "verdict" in got:
        return got
    urgent, gentle = got["urgent"], got["gentle"]
    if got.get("runs"):
        hurried, gently = (list(side) for side in got["runs"])
        assert not got.get("paired") or len(hurried) == len(gently), "paired runs must come in pairs"
        assert min(hurried + gently) >= 0, "the exact test divides by the mean: runs must not be negative"
        # `paired`: run N of each way met the same draw (the same towns, the same lists), so each pair is dealt
        # within itself. Unpaired, the luck of the draw sat in the noise and hid a real difference (cool, 2026-12-10).
        strata = [([one], [other]) for other, one in zip(hurried, gently)] if got.get("paired") else [(gently, hurried)]
        saving, cost, _ = bench.dealt_chance(strata)
        # Either direction is called, so the chance is doubled: two one-sided calls at 1 in 20 are wrong 1 time in 10.
        got["chance"] = min(1.0, 2 * min(saving, cost))
        # A model that looks at several pairs of arms (`compares`) is held to 1 in 20 over all of them together.
        got["verdict"] = ("SAME" if got["chance"] > bench.ODDS_ONE / got.get("compares", 1) else "LESS" if saving < cost else "MORE")
        if (got["verdict"], gentle > urgent) in (("LESS", True), ("MORE", False)):
            # The paired test sums each pair's own share of change; the means shown are of the raw numbers. On
            # pairs of very unlike size the two can point opposite ways, and then neither is the answer.
            got["verdict"] = "NOT COMPARABLE: the pairs and the means point opposite ways"
    else:
        got["verdict"] = ("SAME" if abs(urgent - gentle) <= 0.01 * max(abs(urgent), abs(gentle), 1e-12)
                          else "LESS" if gentle < urgent else "MORE")
    return got


def result(name: str, quick: bool = False, model_name: str = HOME) -> tuple:
    module = load(name)
    return module, judge(module.model(quick) if hasattr(module, "model") else recorded(name, module, model_name))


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
                        + (f"; held to 1 in {20 * got['compares']}, for the {got['compares']} pairs of arms the bet names"
                           if got.get("compares") else "") if "chance" in got else "")
                     + f". Counted: {got['unit']}")
    else:
        lines.append(f"  {got['verdict']}. Counted: {got['unit']}")
    lines += [f"  price: {got['price']}"]           # wrapped: Read cuts a line of RESULTS.md at 2000 characters
    lines += textwrap.wrap(f"  where it turns: {got['edge']}", 1000, subsequent_indent="    ",
                           break_long_words=False, break_on_hyphens=False) if got.get("edge") else []
    lines += [f"    {label}: {value}" for label, value in got.get("rows") or []]
    lines.append(f"  for a session's thinking: {module.MEANS}")
    return "\n".join(lines)


def pace(wanted: str | None, model_name: str = HOME) -> str:
    """The paces a session can be set to, each with how to set it and what it measured here (depth.PACES): how
    often the harder job came out fully right, and what a job cost. One pace when `wanted` names it."""
    depth, kept = load("depth"), json.loads(READINGS.read_text(encoding="utf-8")) if READINGS.is_file() else {}
    lines = []
    for name, (arm, easy, how) in depth.PACES.items():
        if wanted not in (None, name):
            continue
        lines += [f"pace {name}", f"  set it: {how}"]
        for label, place, key in (("the harder job", shelf("depth", model_name), arm), ("the easy job", shelf("effort", model_name), easy)):
            rows = [row for row in ((kept.get(place) or {}).get("arms") or {}).get(key) or [] if not row.get("cut")]
            if rows:
                days = " and ".join(sorted({row.get("when") or kept[place]["when"] for row in rows}))
                lines.append(f"  {label} ({model_name}, {len(rows)} runs, {days}): fully right {sum(row['passed'] for row in rows)} of "
                             f"{len(rows)}, cost {mean([1000 * row['cost'] for row in rows]):.1f}, {mean([row['wall_s'] for row in rows]):.0f} s a job")
            elif key:
                lines.append(f"  {label}: no reading on {model_name}")
    return ("\n".join(lines) + "\n  cost: thousandths of a dollar a job, as the CLI prices the session; a reading of these two jobs, not a law"
            + ("" if wanted or model_name != HOME else f"\n  {depth.TOLD}"))


def measure(name: str, runs: int, model_name: str, only: list | None = None, add: bool = False) -> dict:
    """Real sessions: every arm of live model `name` (or the arms in `only`), `runs` times each, arms taken in
    turn so that no arm has a time of day to itself, six at once. An arm with `sittings` does the job in two
    sittings of one kept session, that many seconds apart, and may set its own `runs`. An arm may also give
    `stack` (a GithubMaster stack applied to the repo copy) with `without` (pieces of it left out), and
    `project` (the project's own .claude/settings.json). A model's `after(folder, parts)` adds to each row.

    The new rows replace that arm's kept rows, or with `add` join them; the other arms stay, and so does any
    arm the model no longer names. An arm whose new sessions were all cut short keeps its earlier rows too.
    Readings on a model other than HOME are kept apart (`shelf`). Nothing is written when no session ran."""
    module = load(name)
    task = load(getattr(module, "TASK", "ledger_task"))
    sys.path.insert(0, str(HERE.parent))
    import labGHM as lab                        # its subjects make the repo copy, with a stack applied or without
    counted = ("in", "out", "cache_read", "cache_write", "thinking", "turns", "tool_calls", "api_ms")

    def one(arm: str) -> tuple:
        try:
            return arm, session(arm)
        except Exception as wrong:      # noqa: BLE001  a session that raises (a hung CLI, no CLI) must not lose the others' rows
            return arm, {"when": time.strftime("%Y-%m-%d"), "model": model_name, "cost": 0.0, "tokens": 0, "wall_s": 0,
                         "passed": False, **dict.fromkeys(counted, 0), "cut": f"the session raised {type(wrong).__name__}: {wrong}"[:200]}

    def session(arm: str) -> dict:
        folder = Path(tempfile.mkdtemp(prefix=f"gentle-{name}-")).resolve()
        task.lay(folder)
        dials = module.ARMS[arm]
        if getattr(module, "REPO", False):
            laid, folder = folder, folder.with_name(folder.name + "-repo")
            lab.plugin("subjects", "repo").make(str(laid), folder)
            if dials.get("stack"):
                lab.plugin("subjects", "stack").apply(dials["stack"], folder, tuple(dials.get("without") or ()))
            shutil.rmtree(laid, ignore_errors=True)
        if dials.get("project"):
            (folder / ".claude").mkdir(exist_ok=True)
            (folder / ".claude" / "settings.json").write_text(json.dumps(dials["project"]) + "\n", encoding="utf-8")
        if "sittings" in dials:
            parts = [bench.exam_ask(folder, task.FIRST, model_name, build=True, persist=True,
                                    settings=dials.get("settings"), env=dials.get("env"))]
            first_cut = parts[0]["usage"].get("api_error") or parts[0]["usage"].get("stop") == "api_error"
            if parts[0].get("session") and not first_cut:       # no waiting an hour on a sitting the API already cut
                time.sleep(dials["sittings"])
                # A resumed session reports cost, tokens and model time for the whole session so far. Until
                # 2026-12-11 that was added to the first sitting's own: every two-sittings row counted it twice.
                second = bench.late_turn(bench.exam_ask(folder, task.SECOND, model_name, build=True, session=parts[0]["session"],
                                                        settings=dials.get("settings"), env=dials.get("env")), parts[0])
                second["usage"]["api_ms"] = (second["usage"].get("api_ms") or 0) - (parts[0]["usage"].get("api_ms") or 0)
                parts.append(second)
                bench.forget_session(parts[0]["session"])
        else:
            parts = [bench.exam_ask(folder, dials.get("says", "") + task.ASK, model_name, build=True,
                                    settings=dials.get("settings"), env=dials.get("env"),
                                    implements=getattr(module, "REPO", False))]
        row = {"when": time.strftime("%Y-%m-%d"), "model": model_name, "cost": sum(part["cost"] for part in parts), "tokens": min(part["tokens"] for part in parts),
               "wall_s": sum(part["seconds"] for part in parts), "passed": task.grade(folder),
               **{key: sum(part["usage"].get(key) or 0 for part in parts) for key in counted},
               "requests": sum(len(requests(part)) for part in parts)}
        if hasattr(task, "misses"):
            row["which"] = task.misses(folder)
            row["missed"] = len(row["which"])
        if "sittings" in dials and len(parts) == 2:
            back = (requests(parts[1]) or [(0, 0)])[0]      # the one request that shows whether the cache outlived the silence
            row.update(first_cost=parts[0]["cost"], back_read=back[0], back_write=back[1])
        elif "sittings" in dials:
            row["tokens"] = 0           # the first sitting gave no session to come back to
        why = [str(part["usage"].get("api_error") or part["usage"].get("stop") or "no result") for part in parts
               if part["usage"].get("error") or part["usage"].get("api_error") or part["usage"].get("stop") == "api_error"]
        if hasattr(module, "after"):
            row.update(module.after(folder, parts))
        if why or not row["tokens"]:
            # A session the API cut short (a usage limit, an outage) or that gave no result is kept and marked,
            # never dropped: it is shown as a count and left out of the means. 2026-12-10: two sittings ran into
            # the weekly limit and were first kept as "passed 0 of 2", then dropped without a word. Both were wrong.
            row["cut"] = "; ".join(why) or "no session to come back to, or no result"
        shutil.rmtree(folder, ignore_errors=True)
        return row

    unknown = [arm for arm in only or [] if arm not in module.ARMS]
    if unknown:
        raise SystemExit(f"{name} has no arm called {unknown[0]!r}; it has: {', '.join(module.ARMS)}")
    wanted = [arm for arm in module.ARMS if not only or arm in only]
    most = max([runs] + [module.ARMS[arm].get("runs", 0) for arm in wanted])
    jobs = [arm for turn in range(most) for arm in wanted if turn < module.ARMS[arm].get("runs", runs)]
    jobs.sort(key=lambda arm: -module.ARMS[arm].get("sittings", 0))         # the longest waits start first
    arms = {arm: [] for arm in wanted}
    with ThreadPoolExecutor(6) as pool:
        for arm, row in pool.map(one, jobs):
            arms[arm].append(row)
    kept = json.loads(READINGS.read_text(encoding="utf-8")) if READINGS.is_file() else {}
    place = shelf(name, model_name)
    old = kept.get(place) or {}
    before = {arm: [{"when": old.get("when"), "model": old.get("model"), **row} for row in rows]     # rows kept before
              for arm, rows in (old.get("arms") or {}).items()}                                       # 2026-12-11 had no stamp
    if not jobs:
        return {"arms": before}
    merged = {}
    for arm in [*module.ARMS, *(arm for arm in before if arm not in module.ARMS)]:
        new, was = arms.get(arm) or [], before.get(arm) or []
        if new or was:
            merged[arm] = was + new if add or not [row for row in new if not row.get("cut")] else new
    kept[place] = {"when": time.strftime("%Y-%m-%d"), "model": model_name, "arms": merged}
    READINGS.write_text(json.dumps(kept, indent=1) + "\n", encoding="utf-8")
    return kept[place]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("what", nargs="*", help="a model's name, or: live <model>")
    parser.add_argument("--write", action="store_true")
    parser.add_argument("--selftest", action="store_true")
    parser.add_argument("--runs", type=int, default=4)
    parser.add_argument("--model", default="haiku")
    parser.add_argument("--arm", action="append", help="live: only this arm (may be given again); the others keep their readings")
    parser.add_argument("--add", action="store_true", help="live: the new runs join an arm's kept runs and do not replace them")
    args = parser.parse_args(argv)
    names = OFFLINE + LIVE
    sys.path.insert(0, str(HERE))
    if args.what[:1] == ["live"]:
        if len(args.what) != 2 or args.what[1] not in LIVE:
            print(f"live takes one of: {', '.join(LIVE)}")
            return 2
        if args.runs < 1 or [arm for arm in args.arm or [] if arm not in load(args.what[1]).ARMS]:
            print(f"live {args.what[1]} takes --runs of 1 or more and --arm from: {', '.join(load(args.what[1]).ARMS)}")
            return 2
        measure(args.what[1], args.runs, args.model, args.arm, args.add)
        print(page(args.what[1], *result(args.what[1], model_name=args.model)))
        return 0
    if args.what[:1] == ["pace"]:
        if len(args.what) > 2 or args.what[1:] and args.what[1] not in load("depth").PACES:
            print(f"pace takes nothing, or one of: {', '.join(load('depth').PACES)}")
            return 2
        print(pace(args.what[1] if args.what[1:] else None, args.model))
        return 0
    if args.what and args.what[0] not in names:
        print(f"no model called {args.what[0]!r}; there are: {', '.join(names)}")
        return 2
    if args.what:
        print(page(args.what[0], *result(args.what[0], model_name=args.model)))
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
