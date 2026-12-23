"""Self-tuning presets: bench rows set each session type's limits.

    python -B workshop/bench/tuneGHM.py              # change the presets' limits where the rows are clear
    python -B workshop/bench/tuneGHM.py --dry-run    # say what it would change; change nothing
    python -B workshop/bench/tuneGHM.py --plan       # the bench commands that collect rows enough to tune
    python -B workshop/bench/tuneGHM.py --selftest

A row (workshop/bench/usage.txt) says which limit value it ran under by arm "<type>@<KEY>=<value>"
(e.g. "deep@GHM_SEAL_AT=200000") or by "preset": "<type>" plus "limits": {"<KEY>": "<value>"}.
Per value: right answers first (share of verdict RIGHT), then lower mean cost (cost_list_usd).
A value is changed only if at least two values each have MIN_ROWS rows and the best beats the next
by MARGIN_RIGHT (right share) or, on equal right share, by MARGIN_COST (cost). Otherwise the guess stays, with the reason.
Missing files or bad rows never fail the run. Limits live in loadout/presets/experiments/rhythm/<type>.json "env"."""
import json
import os
import sys
from collections import defaultdict
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import rowsGHM  # noqa: E402  the append-only logs, one file per row

HERE = Path(__file__).resolve().parent
USAGE = HERE / "usage.txt"
PRESETS = HERE.parent.parent / "loadout/presets/experiments/rhythm"
TUNABLE = ("GHM_SEAL_AT",)          # env limits a preset reads; add a key here to let the bench tune it
MIN_ROWS = 5                        # rows a value needs before it counts
MARGIN_RIGHT = 0.10                 # best must beat the next by this much right share
MARGIN_COST = 0.15                  # on equal right share, by this share of cost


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


def judge(rows: list[dict], typ: str, key: str, current: str) -> tuple[str, str | None]:
    """(plain sentence, new value or None)."""
    by = defaultdict(list)
    for r in rows:
        t = tag(r)
        if t and t[:2] == (typ, key) and r.get("verdict") in ("RIGHT", "WRONG"):   # only graded rows count
            by[t[2]].append(r)
    name = f"{typ} {key}"
    stats = {}
    for val, rs in by.items():
        if len(rs) >= MIN_ROWS:
            cost = [x.get("cost_list_usd") for x in rs if isinstance(x.get("cost_list_usd"), (int, float))]
            stats[val] = (sum(x.get("verdict") == "RIGHT" for x in rs) / len(rs), sum(cost) / len(cost) if cost else 0.0)
    thin = ", ".join(f"{v} has {len(rs)}" for v, rs in sorted(by.items()) if len(rs) < MIN_ROWS)
    if len(stats) < 2:
        return (f"{name}: not enough data, kept {current} (need {MIN_ROWS} rows each for 2 values; "
                f"{len(by)} value(s) seen" + (f": {thin}" if thin else "") + ")", None)
    ranked = sorted(stats.items(), key=lambda kv: (-kv[1][0], kv[1][1]))
    (best, (br, bc)), (nxt, (nr, nc)) = ranked[0], ranked[1]
    clear = br - nr >= MARGIN_RIGHT or (abs(br - nr) < 1e-9 and nc > 0 and (nc - bc) / nc >= MARGIN_COST)
    if not clear:
        return (f"{name}: no clear winner, kept {current} ({best} and {nxt} are within the margin: "
                f"right {br:.0%} vs {nr:.0%}, cost {bc:.4f} vs {nc:.4f})", None)
    if best == current:
        return f"{name}: {current} is already the best ({br:.0%} right, cost {bc:.4f})", None
    return f"{name}: changed {current} -> {best} ({br:.0%} right vs {nr:.0%} for {nxt}, cost {bc:.4f} vs {nc:.4f})", best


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
    sys.exit(main(sys.argv[1:]))
