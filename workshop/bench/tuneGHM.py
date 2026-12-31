"""Self-tuning presets: bench rows set each session type's limits.

    python -B workshop/bench/tuneGHM.py              # change the presets' limits where the rows are clear
    python -B workshop/bench/tuneGHM.py --dry-run    # say what it would change; change nothing
    python -B workshop/bench/tuneGHM.py --plan       # the bench commands that collect rows enough to tune
    python -B workshop/bench/tuneGHM.py --selftest

A row (workshop/bench/usage.txt) says which limit value it ran under by arm "<type>@<KEY>=<value>"
(e.g. "deep@GHM_SEAL_AT=200000") or by "preset": "<type>" plus "limits": {"<KEY>": "<value>"}.
Two values are compared only on the questions both answered (same sheet, question and model), so a value never wins by
having run on an easier exam or a cheaper model. A run is a whole session (armsGHM.whole_sessions) at its whole cost.
One value beats another when each has MIN_ROWS such runs and it is ahead by MARGIN_RIGHT of right share, or not behind on
right and cheaper by MARGIN_COST, and dealing the same runs out at random does as well at most ODDS of the time.
A value is changed only to one that beats every value it can be compared with, the current one included when it ran.
Otherwise the guess stays, with the reason.
Missing files or bad rows never fail the run. Limits live in loadout/presets/experiments/rhythm/<type>.json "env"."""
import json
import os
import random
import sys
from collections import defaultdict
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import rowsGHM  # noqa: E402  the append-only logs, one file per row
from armsGHM import cost, whole_sessions  # noqa: E402  a run's whole cost, and what one run is

HERE = Path(__file__).resolve().parent
USAGE = HERE / "usage.txt"
PRESETS = HERE.parent.parent / "loadout/presets/experiments/rhythm"
TUNABLE = ("GHM_SEAL_AT",)          # env limits a preset reads; add a key here to let the bench tune it
MIN_ROWS = 5                        # runs a value needs on the shared questions before it counts
MARGIN_RIGHT = 0.10                 # best must beat the next by this much right share
MARGIN_COST = 0.15                  # not behind on right, by this share of cost
ODDS = 0.10                         # a lead that a random deal of the same runs matches more often than this is luck
DEALS = 4000                        # random deals per comparison (seeded: the same rows always give the same answer)


def read_rows(path: Path) -> list[dict]:
    rows = []
    try:
        for line in rowsGHM.lines(path, "replace"):
            try:
                r = json.loads(line)
            except ValueError:
                continue
            if isinstance(r, dict) and r.get("stop") != "api_error":   # a run the API killed is no verdict (armsGHM.load)
                rows.append(r)
    except OSError:
        pass
    return rows


def tag(r: dict):
    """(type, key, value) a row ran under, or None."""
    arm = str(r.get("arm") or "")
    if "@" in arm and "=" in arm.split("@", 1)[1]:
        typ, rest = arm.split("@", 1)
        key, val = rest.split("=", 1)
        return typ, key, val
    lim = r.get("limits")
    if r.get("preset") and isinstance(lim, dict) and len(lim) == 1:
        (key, val), = lim.items()
        return str(r["preset"]), key, str(val)
    return None


def lead(pairs: list[tuple[list, list]]) -> float:
    """How far side A sits above side B: each question's difference of means, weighted by how much its runs can say."""
    top = weight = 0.0
    for a, b in pairs:
        w = len(a) * len(b) / (len(a) + len(b))
        top, weight = top + w * (sum(a) / len(a) - sum(b) / len(b)), weight + w
    return top / weight


def chance(pairs: list[tuple[list, list]]) -> float:
    """The share of random deals, inside each question, that put A at least as far above B as the runs did."""
    seen, rng, hits = lead(pairs), random.Random(0), 0
    for _ in range(DEALS):
        dealt = []
        for a, b in pairs:
            both = rng.sample(a + b, len(a) + len(b))
            dealt.append((both[:len(a)], both[len(a):]))
        hits += lead(dealt) >= seen - 1e-12
    return (hits + 1) / (DEALS + 1)


def versus(one: dict, two: dict) -> dict | None:
    """Value `one` against `two` on the questions both answered. {question: [runs]} each. None under MIN_ROWS runs a side."""
    shared = sorted(set(one) & set(two), key=str)
    if min(sum(len(v[q]) for q in shared) for v in (one, two)) < MIN_ROWS:
        return None
    right = [tuple([float(r["verdict"] == "RIGHT") for r in v[q]] for v in (one, two)) for q in shared]
    paid = [tuple([-cost({"cost_list_usd": 0.0, **r}) for r in v[q]] for v in (one, two)) for q in shared]   # minus: cheaper is ahead
    ahead, saved = lead(right), lead(paid)
    mean = sum(-sum(b) for _, b in paid) / sum(len(b) for _, b in paid)
    share = saved / mean if mean > 0 else 0.0
    if ahead >= MARGIN_RIGHT:
        luck = chance(right)
    elif ahead >= 0 and share >= MARGIN_COST:
        luck = chance(paid)
    else:
        luck = 1.0
    return {"ahead": ahead, "saved": share, "luck": luck, "beats": luck <= ODDS, "shared": len(shared)}


def judge(rows: list[dict], typ: str, key: str, current: str) -> tuple[str, str | None]:
    """(plain sentence, new value or None)."""
    by = defaultdict(lambda: defaultdict(list))
    for r in whole_sessions(rows):
        t = tag(r)
        if t and t[:2] == (typ, key) and r.get("verdict") in ("RIGHT", "WRONG"):   # only graded rows count
            by[t[2]][(r.get("sheet"), r.get("q"), r.get("model"))].append(r)
    name = f"{typ} {key}"
    count = {v: sum(map(len, qs.values())) for v, qs in by.items()}
    enough = [v for v in sorted(by) if count[v] >= MIN_ROWS]
    thin = ", ".join(f"{v} has {n}" for v, n in sorted(count.items()) if n < MIN_ROWS)
    if len(enough) < 2:
        return (f"{name}: not enough data, kept {current} (need {MIN_ROWS} rows each for 2 values; "
                f"{len(by)} value(s) seen" + (f": {thin}" if thin else "") + ")", None)
    met = {(a, b): got for a in enough for b in enough if a != b and (got := versus(by[a], by[b]))}
    if not met:
        return (f"{name}: not comparable, kept {current} (no two values have {MIN_ROWS} rows each on the same questions: "
                "a gap here would be the exam's, not the limit's)", None)
    said = lambda b, g: (f"{g['ahead']:+.0%} right and {g['saved']:+.0%} cheaper than {b} on {g['shared']} shared question(s), "   # noqa: E731
                         f"luck {g['luck']:.0%}")
    for best in enough:
        against = {b: g for (a, b), g in met.items() if a == best}
        if not against or not all(g["beats"] for g in against.values()):
            continue
        why = "; ".join(said(b, g) for b, g in sorted(against.items()))
        if best == current:
            return f"{name}: {current} is already the best ({why})", None
        if current in enough and current not in against:
            return f"{name}: kept {current} ({best} beats the others, but never ran on the questions {current} did)", None
        return f"{name}: changed {current} -> {best} ({why})", best
    (a, b), g = min(met.items(), key=lambda kv: (kv[1]["luck"], -kv[1]["ahead"], -kv[1]["saved"], kv[0]))
    return f"{name}: no clear winner, kept {current} (closest: {a}, {said(b, g)})", None


def tune(rows: list[dict], presets: Path, dry: bool) -> list[str]:
    out = []
    try:
        files = sorted(presets.glob("*.json"))
    except OSError:
        files = []
    for f in files:
        try:
            data = json.loads(f.read_text(encoding="utf-8"))
            env = data.get("env", {})
        except (OSError, ValueError, AttributeError):
            out.append(f"{f.stem}: preset unreadable, skipped")
            continue
        if not isinstance(env, dict):
            out.append(f"{f.stem}: env is not an object, skipped")
            continue
        changed = False
        for key in TUNABLE:
            if key not in env:
                continue
            said, new = judge(rows, f.stem, key, str(env[key]))
            if new is not None:
                if dry:
                    said += " [dry run: not written]"
                else:
                    env[key], changed = new, True
            out.append(said)
        if changed:
            tmp = f.with_name(f.name + ".tmp")
            tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
            os.replace(tmp, f)
    return out or ["no preset has a tunable limit: nothing to tune"]


SHEET = "workshop/vaults/wayfinder/first-whole-preset/long-task/long-cloud-exam.toml"   # a long sheet past the seal point
# (a bare sonnet run of a long sheet used 1.18M tokens, 2026-12-04), pinned by its base.txt so rounds compare
ROUNDS = 5                                              # = MIN_ROWS: each value needs that many graded rows
GRID = {"GHM_SEAL_AT": ("150000", "250000", "350000")}


def plan(presets: Path) -> list[str]:
    """The bench commands that would collect enough rows to tune each type."""
    out = []
    for f in sorted(presets.glob("*.json")):
        try:
            env = json.loads(f.read_text(encoding="utf-8")).get("env", {})
        except (OSError, ValueError, AttributeError):
            continue
        for key in TUNABLE:
            if isinstance(env, dict) and key in env:
                arms = " ".join(f"--arm {f.stem}@{key}={v}" for v in GRID.get(key, ()))
                out.append(f"# {f.stem} {key}: {ROUNDS} rounds x {len(GRID[key])} values, one sheet")
                out.append(f"for i in $(seq {ROUNDS}); do python -B workshop/bench/benchGHM.py --exam . --questions {SHEET} --model sonnet {arms} --plan-stop 0.95; done")
    return out or ["no preset has a tunable limit: nothing to plan"]


def selftest() -> bool:
    import tempfile

    def rs(val, right, wrong, cost):
        return [{"arm": f"deep@GHM_SEAL_AT={val}", "verdict": "RIGHT", "cost_list_usd": cost}] * right + \
               [{"arm": f"deep@GHM_SEAL_AT={val}", "verdict": "WRONG", "cost_list_usd": cost}] * wrong

    def run(rows):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)
            (p / "deep.json").write_text(json.dumps({"env": {"GHM_SEAL_AT": "250000"}}))
            say = tune(rows, p, False)
            return say, json.loads((p / "deep.json").read_text())["env"]["GHM_SEAL_AT"]

    say, v = run(rs("150000", 6, 0, 0.1) + rs("250000", 3, 3, 0.1))          # (a) clear winner
    assert v == "150000" and "changed 250000 -> 150000" in say[0], (say, v)
    say, v = run(rs("150000", 3, 0, 0.1) + rs("250000", 3, 3, 0.1))          # (b) too few rows
    assert v == "250000" and "not enough data" in say[0] and "150000 has 3" in say[0], (say, v)
    say, v = run(rs("150000", 4, 2, 0.1) + rs("250000", 4, 2, 0.1))          # (c) tie
    assert v == "250000" and "no clear winner" in say[0], (say, v)
    on = lambda rows, sheet, model="sonnet": [{**r, "sheet": sheet, "q": "q", "model": model} for r in rows]     # noqa: E731
    say, v = run(on(rs("150000", 9, 0, 0.1), "easy") + on(rs("250000", 0, 9, 0.9), "hard"))   # (d) only the exam differs
    assert v == "250000" and "not comparable" in say[0], (say, v)
    say, v = run(on(rs("150000", 9, 0, 0.1), "s", "haiku") + on(rs("250000", 0, 9, 0.9), "s", "sonnet"))      # or the model
    assert v == "250000" and "not comparable" in say[0], (say, v)
    # (e) ahead when pooled (15 of 20 against 9 of 20), level on every exam: it only ran the easy one more
    say, v = run(on(rs("150000", 14, 1, 0.1) + rs("250000", 4, 0, 0.1), "easy") + on(rs("150000", 1, 4, 0.1) + rs("250000", 5, 11, 0.1), "hard"))
    assert v == "250000" and "no clear winner" in say[0], (say, v)
    say, v = run(rs("150000", 5, 0, 0.1) + rs("250000", 4, 1, 0.1))          # (f) one answer in five is luck
    assert v == "250000" and "no clear winner" in say[0], (say, v)
    say, v = run(rs("150000", 6, 0, 0.1) + rs("250000", 6, 0, 0.2))          # (g) as right and half the price
    assert v == "150000", (say, v)
    say, v = run(rs("150000", 5, 3, 0.1) + rs("250000", 8, 0, 0.2))          # (h) cheaper but less right never wins
    assert v == "250000" and "already the best" in say[0], (say, v)
    say, v = run([])                                                         # no data: no failure
    assert v == "250000" and "not enough data" in say[0], say
    ung = [{"arm": "deep@GHM_SEAL_AT=150000", "cost_list_usd": 0.1}] * 6        # no verdict: not wrong
    say, v = run(ung + rs("250000", 6, 0, 0.1))
    assert v == "250000" and "not enough data" in say[0], (say, v)
    with tempfile.TemporaryDirectory() as d:                                 # non-dict env: skipped, no crash
        (Path(d) / "x.json").write_text(json.dumps({"env": ["a"]}))
        assert "skipped" in tune([], Path(d), False)[0]
    with tempfile.TemporaryDirectory() as d:                                 # atomic: replaced, no temp left
        (Path(d) / "deep.json").write_text(json.dumps({"env": {"GHM_SEAL_AT": "250000"}}))
        real = os.replace
        seen = []
        os.replace = lambda a, b: (seen.append((Path(a).exists(), Path(a).parent == Path(b).parent)), real(a, b))[1]
        try:
            tune(rs("150000", 6, 0, 0.1) + rs("250000", 3, 3, 0.1), Path(d), False)
        finally:
            os.replace = real
        assert seen == [(True, True)] and [p.name for p in Path(d).iterdir()] == ["deep.json"], seen
    assert "--arm deep@GHM_SEAL_AT=150000" in "\n".join(plan(PRESETS))
    assert tune([], Path("/nonexistent-dir"), True) and read_rows(Path("/nonexistent-file")) == []
    with tempfile.TemporaryDirectory() as d:                                 # an api_error row is no verdict
        log = Path(d) / "usage.txt"
        log.write_text(json.dumps({"arm": "a", "verdict": "RIGHT"}) + "\n" + json.dumps({"arm": "a", "verdict": "WRONG", "stop": "api_error"}) + "\n", encoding="utf-8")
        assert [r["verdict"] for r in read_rows(log)] == ["RIGHT"]
    print("tuneGHM selftest OK")
    return True


def main(argv: list[str]) -> int:
    if "--selftest" in argv:
        try:
            return 0 if selftest() else 1
        except AssertionError as e:
            print("tuneGHM selftest FAILED:", e)
            return 1
    if "--plan" in argv:
        print("\n".join(plan(PRESETS)))
        return 0
    for line in tune(read_rows(USAGE), PRESETS, "--dry-run" in argv):
        print(line)
    return 0


if __name__ == "__main__":
    if sys.argv[1:2] in (["--help"], ["-h"]):
        sys.exit(print(__doc__))
    sys.exit(main(sys.argv[1:]))
