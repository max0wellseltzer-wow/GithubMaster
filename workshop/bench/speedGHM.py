"""speedGHM: the speed proof. Holds every selftest and every hook to a committed seconds budget, so the wins of
PR 332 (verify 1m54s -> 1m10s) do not creep back.

    python -B workshop/bench/speedGHM.py check                 run `benchGHM --selftests` and time every budgeted hook
                                                               beside it; exit 1 names each one far past its budget
    python -B workshop/bench/speedGHM.py check --since EPOCH --done FILE
                                                               (verifyGHM's form) wait for selftest times written after
                                                               EPOCH; stop waiting once FILE exists (the gate is done)
    python -B workshop/bench/speedGHM.py update                run `benchGHM --selftests` and time the hooks beside it, as
                                                               verify does, and rewrite the budget with headroom
    python -B workshop/bench/speedGHM.py update --missing      the same, but only add budgets for names that have none, each
                                                               selftest timed again with nothing beside it
    python -B workshop/bench/speedGHM.py --selftest

The budget is speed/budget.json (its home is in workshop/maps/HOMES.txt): seconds per selftest (the keys of
~/.cache/ghm/selftest-seconds.json, which `benchGHM --selftests` writes) and per hook (the hook meter's names,
`<event>[ <tool>] | <script> <flags>`), each HEADROOM times what was measured, and the calibration seconds of the
machine that measured them.

Machine speed: a fixed calibration loop (pure Python, a hash, three child interpreters started: what selftests and
hooks spend their time on) runs over and over in a thread while the proof measures, under the same load. Its median
over the budget's calibration is the machine factor; every budget is multiplied by it. A slow cloud box or a CI
runner gets a factor above 1 and does not flap.

Fails only on a large regression: a time more than TIMES x its budget (after the factor) AND more than SECONDS
over it, and, for a selftest, more than PAST x what master's own copy takes on this machine. Each offender is named with its time, its budget and the factor. A selftest or hook with no budget yet is
counted and not failed (`update` gives it one). Exit 0 held, 1 an offender or a kind with nothing timed, 2 the budget could not be read.
"""

from __future__ import annotations

import argparse
import contextlib
import hashlib
import io
import json
import math
import os
import statistics
import subprocess
import sys
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BUDGET = HERE / "speed" / "budget.json"
TIMES = Path.home() / ".cache" / "ghm" / "selftest-seconds.json"   # benchGHM --selftests writes it
HEADROOM = 1.5      # a budget is this many times the time `update` measured
RULE = {"times": 2.0, "seconds": 2.0}   # an offender: over TIMES x budget and over budget by SECONDS
FASTEST = 0.5       # a machine is never taken for more than twice as fast as the budget's own
PAST = 1.25         # over its limit here and in master's copy too: excused up to this many times master's time. 1.5 let a
#                     self-test made 1.4 times slower through (2026-12-24)
BESIDE = max(1, (os.cpu_count() or 1) // 2)     # offenders timed again at once: the other half of the machine stays free
ROUNDS, SURE = 3, 2         # runs against master's copy at most, and the fewest that can call this tree no slower
SKIP = {            # hooks the proof does not time, and why (kept in the budget file, where `update` reads them)
    "SessionStart | graph_fresh.py": "rebuilds the code graph in a fresh worktree: times the graph's age, not the hook",
    "SessionStart | graph_map.py": "rebuilds the code graph in a fresh worktree: times the graph's age, not the hook",
    "Stop | unsaved_push.py --stop": "pushes over the network: times the network",
    "SessionEnd | unsaved_push.py --end": "pushes over the network: times the network",
}
HOOK_RUNS = 3       # the meter's median of this many runs (one run for a hook over 2 s)


def calibrate_once() -> float:
    """One pass of the fixed workload, in seconds."""
    began = time.perf_counter()
    total = 0
    for i in range(200_000):
        total += i * i % 7
    hashlib.sha256(b"ghm" * 1_000_000).digest()
    for _ in range(3):
        subprocess.run([sys.executable, "-S", "-c", "pass"], capture_output=True)
    return time.perf_counter() - began


class Sampler:
    """The calibration loop in a thread, for as long as the proof measures: the samples see the same load."""

    def __init__(self, gap: float = 0.5):
        self.samples: list[float] = []
        self.gap, self.stop = gap, threading.Event()
        self.thread = threading.Thread(target=self.loop, daemon=True)

    def loop(self):
        while not self.stop.is_set():
            self.samples.append(calibrate_once())
            self.stop.wait(self.gap)

    def __enter__(self):
        self.thread.start()
        return self

    def __exit__(self, *_):
        self.stop.set()
        self.thread.join()

    def seconds(self) -> float:
        return statistics.median(self.samples or [calibrate_once()])


def load(path: Path = BUDGET) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def hook_times(keep) -> dict:
    """{hook key: seconds} for every hook keep(key) picks, timed by the bench's hook meter in a throwaway worktree."""
    sys.path.insert(0, str(HERE))
    import benchGHM
    rows = benchGHM.meter_rows(ROOT, HOOK_RUNS, keep=keep)
    if isinstance(rows, str):
        raise SystemExit(rows)
    return {row["key"]: round(row["ms"] / 1000, 3) for row in rows if row["ms"] is not None}


def wait_times(since: float, done: Path | None, wait: float, path: Path = TIMES) -> tuple[dict, str]:
    """The selftest times file once it is newer than `since` (or the gate is done, or `wait` seconds passed);
    ({}, why) if it never is."""
    deadline = time.time() + wait
    fresh = lambda: path.is_file() and path.stat().st_mtime >= since
    while not fresh() and not (done and done.exists()) and time.time() < deadline:
        time.sleep(0.5)
    if not fresh():
        return {}, "no selftest times were written during this run (did the gate run benchGHM --selftests?)"
    try:
        return json.loads(path.read_text(encoding="utf-8")), ""
    except ValueError as error:
        return {}, f"{path} is not JSON: {error}"


def judge(budget: dict, measured: dict, factor: float, rule: dict = RULE) -> tuple[list, list]:
    """(offenders, unbudgeted). measured: {"selftests": {name: s}, "hooks": {name: s}}. An offender is
    (kind, name, took, allowed), where took > rule.times x allowed and took - allowed > rule.seconds, allowed being
    budget x factor."""
    offenders, new = [], []
    for kind in ("selftests", "hooks"):
        for name, took in sorted(measured.get(kind, {}).items()):
            if name not in budget.get(kind, {}):
                new.append((kind, name))
                continue
            allowed = budget[kind][name] * factor
            if took > rule["times"] * allowed and took - allowed > rule["seconds"]:
                offenders.append((kind, name, took, allowed))
    return offenders, new


def alone(budget: dict, offenders: list) -> tuple[list, float]:
    """Time each offender again away from the pool, the calibration sampled meanwhile, and judge it again: (still
    offenders, machine factor). The pool's load is uneven: fractal.bench's selftest took 6.4 s among 843 and 0.66 s
    alone (2026-12-14), which the pool-wide factor (1.16x) did not cover. benchGHM re-runs a pool failure alone for the
    same reason; a real regression is slow both ways. A few run at once (BESIDE): company can only make a time longer,
    so one within its budget here is within it alone, and one that is not goes on to against()."""
    selftests = [name for kind, name, _, _ in offenders if kind == "selftests"]
    hooks = {name for kind, name, _, _ in offenders if kind == "hooks"}
    took: dict = {"selftests": {}, "hooks": {}}
    with Sampler() as sampler:
        with ThreadPoolExecutor(BESIDE) as pool:
            took["selftests"] = dict(zip(selftests, pool.map(lambda name: seconds_of(ROOT, name), selftests)))
        if hooks:
            took["hooks"] = hook_times(lambda key: key in hooks)
    factor = max(FASTEST, sampler.seconds() / budget["calibration"])
    slow = lambda name, seconds: judge(budget, {"selftests": {name: seconds}}, factor, budget.get("rule", RULE))[0]
    still = judge(budget, took, factor, budget.get("rule", RULE))[0]
    kept = [one for one in still if one[0] == "hooks"]
    tests = [one for one in still if one[0] == "selftests"]
    if tests:
        ours = any(not Path(name).is_absolute() for _, name, _, _ in tests)     # a planted piece has no past to check out
        with past_tree() if ours else contextlib.nullcontext() as past, ThreadPoolExecutor(BESIDE) as pool:
            pairs = list(pool.map(lambda one: against(one[1], one[2], past, lambda seconds: not slow(one[1], seconds)), tests))
        for (_, name, _, allowed), (here, there) in zip(tests, pairs):
            if not slow(name, here):
                continue
            if there and here <= PAST * there:
                print(f"note: selftest {name} took {here:.1f} s here and {there:.1f} s as master has it: this machine is slow at "
                      "it, not the change")
            else:
                kept.append(("selftests", name, here, allowed))
    return sorted(kept, key=lambda one: one[0] == "hooks"), factor


def against(name: str, first: float, past: Path | None, fine) -> tuple[float, float]:
    """(here, there): the shortest time of a selftest in this tree and in master's, the two run side by side so that
    whatever holds the machine up holds up both. One run is a guess (graph_fresh.py takes 2.5 s or 4.5 s, on master and
    here alike, and was called slower for it, 2026-12-24), so there are up to ROUNDS of them; fewer once this tree's is
    fine(seconds), or after SURE rounds with this tree's no slower than master's. With no copy in master's tree: this
    tree's alone. `first` is a run already made here."""
    here, there = first, 0.0
    paired = past is not None and not Path(name).is_absolute() and (past / name).is_file()
    ours = []
    for turn in range(1, ROUNDS + 1):
        if paired:
            with ThreadPoolExecutor(2) as pool:
                mine, masters = pool.map(lambda tree: seconds_of(tree, name), (ROOT, past))
            there = min(there or masters, masters)
        elif turn == ROUNDS:                    # `first` was one of the rounds
            break
        else:
            mine = seconds_of(ROOT, name)
        ours.append(mine)
        here = min(here, mine)
        if fine(here) or (paired and turn >= SURE and min(ours) <= there):
            break
    return here, there


def seconds_of(root: Path, name: str, limit: float = 600) -> float:
    began = time.monotonic()
    try:
        subprocess.run([sys.executable, "-B", str(root / name), "--selftest"], cwd=root, capture_output=True,
                       stdin=subprocess.DEVNULL, timeout=limit)
    except subprocess.TimeoutExpired:
        return limit
    return round(time.monotonic() - began, 2)


def alone_times(names: list, root: Path = ROOT, limit: float = 600) -> tuple[dict, float]:
    """({name: seconds}, calibration) with nothing beside them. A limit taken in the pool of a busy machine was up to eight times
    the test's own time, and a run that was cut off at its time limit is no time at all (2026-12-24)."""
    with Sampler() as sampler:
        took = {name: seconds_of(root, name, limit) for name in names if (root / name).is_file()}
    return {name: seconds for name, seconds in took.items() if seconds < limit}, sampler.seconds()


@contextlib.contextmanager
def past_tree(root: Path = ROOT, base: str = "origin/master"):
    """A throwaway checkout of what this tree is compared with, or None: the branch point with master, or, when the tree
    is master's own, the commit before it. The factor knows how fast this machine runs Python, not how fast it starts
    git: in one cloud session git went through a guard, selftests nobody had touched were far over their budget, and the
    branch failed for them (2026-12-24). Master itself had nothing to be compared with, so in such a session it failed
    with no change made at all (2026-12-31)."""
    git = lambda *words: subprocess.run(["git", "-C", str(root), *words], capture_output=True, text=True, encoding="utf-8")
    there = git("merge-base", base, "HEAD").stdout.strip()
    if there and git("diff", "--quiet", there).returncode == 0:
        there = git("rev-parse", "--verify", "--quiet", there + "^1").stdout.strip()
    if not there:
        yield None
        return
    with tempfile.TemporaryDirectory(prefix="speed-before-") as tmp:
        tree = Path(tmp) / "tree"
        if git("worktree", "add", "--detach", "--quiet", str(tree), there).returncode:
            yield None
            return
        try:
            yield tree
        finally:
            git("worktree", "remove", "--force", str(tree))


def report(budget: dict, measured: dict, factor: float, note: str = "", again=None) -> int:
    """Print the verdict; exit code. again(budget, offenders) -> (still offenders, factor) re-times the offenders
    alone (alone() in a real run); one that is within budget then is a note, not a failure."""
    rule = budget.get("rule", RULE)
    offenders, new = judge(budget, measured, factor, rule)
    beside: dict = {}
    pool_factor = factor
    if offenders and again:
        still, alone_factor = again(budget, offenders)
        kept = {(kind, name) for kind, name, _, _ in still}
        for kind, name, took, allowed in offenders:
            if (kind, name) not in kept:
                print(f"note: {kind[:-1]} {name} took {took:.1f} s beside the others ({took / allowed:.1f}x budget) and "
                      f"is within budget alone, or no slower than master's (machine {alone_factor:.2f}x): load-sensitive, not slower")
        # the verdict is the run alone, so its numbers are the ones shown: ghmGHM's selftest failed on 8 s alone and
        # was printed as the pool's 83 s, 8.8x (2026-12-25), a slowdown ten times the real one
        beside = {(kind, name): took for kind, name, took, _ in offenders}
        offenders, factor = still, alone_factor
    for kind, name, took, allowed in offenders:
        print(f"SLOW  {kind[:-1]} {name}: {took:.1f} s, budget {allowed / factor:.1f} s x machine {factor:.2f} = "
              f"{allowed:.1f} s ({took / allowed:.1f}x)"
              + (f"; timed alone, {beside[kind, name]:.1f} s beside the others" if (kind, name) in beside else ""))
    if new:
        print(f"note: {len(new)} with no budget yet (`speedGHM.py update` gives them one): "
              + ", ".join(name for _, name in new[:5]) + (" ..." if len(new) > 5 else ""))
    if note:
        print(f"note: {note}")
    counts = f"{len(measured.get('selftests', {}))} selftests, {len(measured.get('hooks', {}))} hooks; machine {pool_factor:.2f}x"
    if offenders:
        print(f"SPEED FAILED: {', '.join(name for _, name, _, _ in offenders)} "
              f"(over {rule['times']:g}x budget and {rule['seconds']:g} s; {counts})")
        return 1
    unseen = [kind for kind in ("selftests", "hooks") if budget.get(kind) and not measured.get(kind)]
    if unseen:                                  # it timed 0 hooks for a while and said OK (after the switchboard)
        print(f"SPEED FAILED: no {' and no '.join(unseen)} timed, though the budget holds some ({counts})")
        return 1
    print(f"SPEED OK ({counts}; none over {rule['times']:g}x budget and {rule['seconds']:g} s)")
    return 0


def measure(budget: dict, since: float, done: Path, wait: float, every_hook: bool = False) -> tuple[dict, float, str]:
    """Hooks timed now and the selftest times written after `since`, the calibration sampled the whole while:
    (measured, seconds, note). The selftest times of an earlier run are never used: the load they ran under is gone,
    and a factor taken now would misjudge them."""
    skip = budget.get("skip", SKIP)
    keep = (lambda key: key not in skip) if every_hook else (lambda key: key in budget.get("hooks", {}))
    with Sampler() as sampler:
        hooks = hook_times(keep)
        selftests, note = wait_times(since, done, wait)
    return {"selftests": selftests, "hooks": hooks}, sampler.seconds(), note


@contextlib.contextmanager
def alongside(command: list, cwd: Path = ROOT):
    """`command` running beside the block; yields a file that appears once it has ended. Leaving the block waits
    for the command and for the thread that writes the file: left running, that thread wrote the file into the
    temp folder while it was being removed, and the check died with `Directory not empty` (2026-12-25: 50 of 300
    rounds with a child that ends at once, and once in a real `check`)."""
    with tempfile.TemporaryDirectory(prefix="speed-") as tmp:
        done = Path(tmp) / "done"
        child = subprocess.Popen(command, cwd=cwd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        writer = threading.Thread(target=lambda: (child.wait(), done.touch()), daemon=True)
        writer.start()
        try:
            yield done
        finally:
            child.wait()
            writer.join()


def measure_live(budget: dict, every_hook: bool = False) -> tuple[dict, float, str]:
    """measure(), with `benchGHM --selftests` started here beside it, as the gate runs it in verify."""
    since = time.time() - 1
    with alongside([sys.executable, "-B", str(HERE / "benchGHM.py"), "--selftests"]) as done:
        return measure(budget, since, done, 1800, every_hook)


def check(args) -> int:
    try:
        budget = load(Path(args.budget))
    except (OSError, ValueError) as error:
        print(f"SPEED FAILED: the budget {args.budget} could not be read: {error}")
        return 2
    measured, seconds, note = (measure_live(budget) if args.since is None else
                               measure(budget, args.since, Path(args.done) if args.done else None, args.wait))
    factor = max(FASTEST, seconds / budget["calibration"])
    return report(budget, measured, factor, note, again=alone)


def update(args) -> int:
    """Measure as verify does (the selftests running beside the hook meter) and write the budget with headroom."""
    old = load(Path(args.budget)) if Path(args.budget).is_file() else {}
    measured, seconds, note = measure_live({"skip": old.get("skip", SKIP)}, every_hook=True)
    if note:
        print(f"refused: {note}")
        return 1
    up = lambda s: math.ceil(max(s * HEADROOM, 0.1) * 10) / 10
    if getattr(args, "missing", False) and old:
        fresh, calm = alone_times([name for name in measured["selftests"] if name not in old.get("selftests", {})])
        budget = fill_missing(fill_missing(old, {"hooks": measured["hooks"]}, seconds), {"selftests": fresh}, calm)
        added = sum(len(budget[k]) - len(old.get(k, {})) for k in ("selftests", "hooks"))
        Path(args.budget).write_text(json.dumps(budget, indent=1) + "\n", encoding="utf-8")
        print(f"wrote {args.budget}: {added} new budgets added, every old one kept")
        return 0
    budget = {"about": "speedGHM's budget: seconds per selftest and per hook, headroom x measured, on a machine whose "
                       "calibration loop took `calibration` seconds. Rewrite: python -B workshop/bench/speedGHM.py update",
              "measured": time.strftime("%Y-%m-%d"), "calibration": round(seconds, 4), "headroom": HEADROOM,
              "rule": old.get("rule", RULE), "skip": old.get("skip", SKIP),
              "selftests": {name: up(s) for name, s in sorted(measured["selftests"].items())},
              "hooks": {name: up(s) for name, s in sorted(measured["hooks"].items())}}
    Path(args.budget).parent.mkdir(parents=True, exist_ok=True)
    Path(args.budget).write_text(json.dumps(budget, indent=1) + "\n", encoding="utf-8")
    print(f"wrote {args.budget}: {len(budget['selftests'])} selftests, {len(budget['hooks'])} hooks, "
          f"calibration {seconds:.3f} s")
    return 0


def fill_missing(old: dict, measured: dict, seconds: float) -> dict:
    """The old budget with a budget added for each name it lacks, and nothing old changed. A new time is moved to
    the old budget's machine: measured here x (old calibration / this calibration), then headroom. The machine factor is held
    to FASTEST when a budget is judged, so it is here: without that, a limit made on a machine 4.5 times as fast was 6.8 times
    the test's own time where 3 is meant (2026-12-24)."""
    scale = 1 / max(FASTEST, seconds / old.get("calibration", seconds)) if seconds else 1.0
    up = lambda s: math.ceil(max(s * scale * HEADROOM, 0.1) * 10) / 10
    budget = dict(old)
    for kind in ("selftests", "hooks"):
        have = dict(old.get(kind, {}))
        have.update({name: up(s) for name, s in measured.get(kind, {}).items() if name not in have})
        budget[kind] = dict(sorted(have.items()))
    return budget


PLANT = '''import sys, time
def selftest():
    time.sleep({sleep})
    return True
if __name__ == "__main__":
    sys.exit(0 if selftest() else 1)
'''


def selftest() -> bool:
    """A deliberately slow selftest is planted and flagged by name; a normal one passes; the rule's two edges and
    the machine factor hold; a name with no budget is counted, not failed; the bench's done file never races its
    folder's removal; the committed budget reads."""
    ok = True
    with tempfile.TemporaryDirectory(prefix="speed-self-") as tmp:
        took = {}
        for name, sleep in (("fast_piece.py", 0.0), ("slow_piece.py", 3.0)):    # planted pieces, timed as the bench does
            Path(tmp, name).write_text(PLANT.format(sleep=sleep), encoding="utf-8")
            began = time.monotonic()
            subprocess.run([sys.executable, "-B", str(Path(tmp, name)), "--selftest"], capture_output=True, timeout=60)
            took[name] = round(time.monotonic() - began, 2)
    budget = {"calibration": 1.0, "rule": RULE, "selftests": {"fast_piece.py": 0.3, "slow_piece.py": 0.3}, "hooks": {}}
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        code = report(budget, {"selftests": took}, 1.0)
    if code != 1 or "SLOW  selftest slow_piece.py" not in out.getvalue() or "SPEED FAILED: slow_piece.py " not in out.getvalue():
        print(f"FAIL the planted slow selftest is not named ({took}):\n{out.getvalue()}")
        ok = False
    with contextlib.redirect_stdout(io.StringIO()):
        normal = report(budget, {"selftests": {"fast_piece.py": took["fast_piece.py"]}}, 1.0)
    if normal != 0:
        print(f"FAIL a normal run did not pass: {took}")
        ok = False
    held = {**budget, "hooks": {"h": 0.3}}
    for nothing in ({}, {"selftests": {"fast_piece.py": 0.1}, "hooks": {}}, {"hooks": {"h": 0.1}}):
        with contextlib.redirect_stdout(io.StringIO()):
            blind = report(held, nothing, 1.0)
        if blind != 1:
            print(f"FAIL a run that timed no selftest or no hook passed: {nothing}")
            ok = False
    with tempfile.TemporaryDirectory(prefix="speed-alone-") as tmp:       # the pool's load, then the same pieces alone
        for name, sleep in (("loaded_piece.py", 0.0), ("slow_piece.py", 3.0)):
            Path(tmp, name).write_text(PLANT.format(sleep=sleep), encoding="utf-8")
        names = {name: str(Path(tmp, name)) for name in ("loaded_piece.py", "slow_piece.py")}
        loaded = {"calibration": calibrate_once(), "rule": RULE, "hooks": {},
                  "selftests": {names["loaded_piece.py"]: 0.3, names["slow_piece.py"]: 0.3}}
        out = io.StringIO()
        with contextlib.redirect_stdout(out):   # both 9 s in the pool; alone, only the slow one is still slow
            code = report(loaded, {"selftests": {names["loaded_piece.py"]: 9.0, names["slow_piece.py"]: 9.0}}, 1.0, again=alone)
        said = out.getvalue()
        if code != 1 or "load-sensitive" not in said or f"SPEED FAILED: {names['slow_piece.py']} " not in said \
                or f"SLOW  selftest {names['loaded_piece.py']}" in said \
                or "slow_piece.py: 9.0 s" in said or "timed alone, 9.0 s beside the others" not in said:
            print("FAIL re-timed alone, the loaded piece should be a note and the slow one still fail:\n" + said)
            ok = False
    with tempfile.TemporaryDirectory(prefix="speed-past-") as tmp:        # the same piece as master has it, and a slower one here
        git = lambda *words: subprocess.run(["git", "-C", tmp, "-c", "user.name=t", "-c", "user.email=t@t.invalid", "-c", "commit.gpgsign=false",
                                             "-c", "core.hooksPath=", "-c", "core.safecrlf=false", *words], capture_output=True, text=True)
        git("init", "-q", "--template=")
        Path(tmp, "p.py").write_text(PLANT.format(sleep=0.0), encoding="utf-8")
        git("add", "p.py")
        git("commit", "-q", "-m", "p")
        with past_tree(Path(tmp), "HEAD") as tree:
            alone_there = tree
        Path(tmp, "p.py").write_text(PLANT.format(sleep=3.0), encoding="utf-8")
        with past_tree(Path(tmp), "HEAD") as tree:
            edited = tree and Path(tree, "p.py").read_text(encoding="utf-8")
        git("commit", "-q", "-a", "-m", "slower")
        with past_tree(Path(tmp), "HEAD") as tree:
            master = tree and Path(tree, "p.py").read_text(encoding="utf-8")
        quick = PLANT.format(sleep=0.0)
        if alone_there is not None or edited != quick or master != quick or len(git("worktree", "list").stdout.splitlines()) != 1:
            print(f"FAIL the past tree: a first commit gave {alone_there}, an edited tree {edited!r}, master's own {master!r}, and "
                  f"worktrees left: {git('worktree', 'list').stdout}")
            ok = False
    with tempfile.TemporaryDirectory(prefix="speed-cut-") as tmp:         # a run cut off at its limit gives no time, so no budget
        for name, sleep in (("quick.py", 0.0), ("stuck.py", 9.0)):
            Path(tmp, name).write_text(PLANT.format(sleep=sleep), encoding="utf-8")
        got = alone_times(["quick.py", "stuck.py"], Path(tmp), limit=2)[0]
        if set(got) != {"quick.py"}:
            print(f"FAIL a run that was cut off became a time: {got}")
            ok = False
    real = {"seconds_of": seconds_of, "past_tree": past_tree}
    with tempfile.TemporaryDirectory(prefix="speed-pair-") as tmp:
        Path(tmp, "p.py").write_text("", encoding="utf-8")
        for ours, theirs, want, most in (       # seconds of each run here (the first is the one before the pairs) and in master's tree
            ([9.0], [6.8], True, 7),                        # 1.32x master's: slower
            ([7.4], [6.8], False, 7),                       # 1.09x
            ([13.6], [6.8], True, 7),
            ([9.0], None, True, 3),                         # master has no such test
            ([9.0, 9.0, 1.9], None, False, 3),              # held up twice, and quick once
            ([9.0, 9.0, 9.0, 1.9], [1.9], False, 7),        # the same against master's
            ([9.0, 6.8], [6.8], False, 5),                  # no slower than master's, twice: no third pair
            ([9.0], [12.0, 6.8], True, 7),                  # master's held up once: one lucky pair excuses nothing
        ):
            runs = {True: iter(ours + ours[-1:] * 9), False: iter((theirs or []) + (theirs or [0])[-1:] * 9)}
            count = []
            past = Path(tmp) if theirs else None
            globals().update(seconds_of=lambda root, name, runs=runs, count=count: count.append(name) or next(runs[root == ROOT]),
                             past_tree=lambda past=past: contextlib.nullcontext(past))
            try:
                with contextlib.redirect_stdout(io.StringIO()):
                    still = alone({"calibration": 1000.0, "rule": RULE, "selftests": {"p.py": 2.1}, "hooks": {}},   # its limit: 2.1 s
                                  [("selftests", "p.py", 9.0, 0)])[0]
            finally:
                globals().update(real)
            if bool(still) != want or len(count) > most:
                print(f"FAIL {ours} s here against master's {theirs} s: flagged {bool(still)}, want {want}, in {len(count)} runs (at most {most})")
                ok = False
    cases = [   # (budget, took, factor, an offender?)
        (1.0, 2.9, 1.0, False),     # 2.9x but only 1.9 s over: noise on a short test
        (1.0, 3.1, 1.0, True),      # 3.1x and 2.1 s over
        (10.0, 19.0, 1.0, False),   # 9 s over but under 2x
        (10.0, 21.0, 1.0, True),
        (10.0, 21.0, 2.0, False),   # the same time on a machine half as fast: within its budget
        (10.0, 41.0, 2.0, True),
    ]
    for budget_s, took_s, factor, want in cases:
        got = bool(judge({"hooks": {"h": budget_s}}, {"hooks": {"h": took_s}}, factor)[0])
        if got != want:
            print(f"FAIL rule: budget {budget_s} s, took {took_s} s, machine {factor}: flagged {got}, want {want}")
            ok = False
    offenders, new = judge({"selftests": {}}, {"selftests": {"brand_new.py": 99.0}}, 1.0)
    if offenders or new != [("selftests", "brand_new.py")]:
        print(f"FAIL a selftest with no budget: offenders {offenders}, new {new}")
        ok = False
    old = {"calibration": 2.0, "selftests": {"kept.py": 1.0}, "hooks": {"h": 0.5}}
    filled = fill_missing(old, {"selftests": {"kept.py": 9.0, "new.py": 1.0}, "hooks": {"h": 9.0, "h2": 0.2}}, 1.0)
    if filled["selftests"]["kept.py"] != 1.0 or filled["hooks"]["h"] != 0.5:
        print(f"FAIL update --missing changed an old budget: {filled}")
        ok = False
    if filled["selftests"].get("new.py") != math.ceil(1.0 * 2.0 * HEADROOM * 10) / 10 or "h2" not in filled["hooks"]:
        print(f"FAIL update --missing did not add the new names on the old machine's scale: {filled}")
        ok = False
    quick = fill_missing({"calibration": 1.0, "selftests": {}, "hooks": {}}, {"selftests": {"new.py": 10.0}}, 0.1)["selftests"]
    if [bool(judge({"selftests": quick}, {"selftests": {"new.py": s}}, FASTEST)[0]) for s in (10.0, 29.0, 31.0)] != [False, False, True]:
        print(f"FAIL a limit made on a fast machine lets more than TIMES x HEADROOM through on that machine: {quick}")
        ok = False
    try:                    # a command that ends at once: its done file is written before the folder goes, every round
        for _ in range(40):
            with alongside([sys.executable, "-S", "-c", "pass"]) as done:
                pass
            if done.parent.exists():
                raise OSError(f"{done.parent} was left behind")
    except OSError as error:
        print(f"FAIL alongside(): the done file's writer raced the temp folder's removal: {error}")
        ok = False
    with Sampler(gap=0.0) as sampler:
        time.sleep(0.3)
    if not 0 < sampler.seconds() < 30:
        print(f"FAIL the calibration loop took {sampler.seconds()} s")
        ok = False
    try:                                                     # the committed budget reads and holds both kinds
        committed = load()
        if not (committed["calibration"] > 0 and committed["selftests"] and committed["hooks"]):
            print(f"FAIL {BUDGET.name} has no calibration, selftests or hooks")
            ok = False
        # a mutation test of the whole proof, on a made-up clock: a sleep planted in every second selftest of the committed
        # budget, as long as its rule lets none through, must be named, and nothing else (a hand script did it with real minutes, 2026-12-24)
        usual = {name: limit / HEADROOM for name, limit in committed["selftests"].items()}
        rule = committed["rule"]
        slept = {name: max(s * HEADROOM * rule["times"], s * HEADROOM + rule["seconds"]) + 0.01 if i % 2 else s for i, (name, s) in enumerate(usual.items())}
        class Still:                         # no thread and no loop: the machine is as fast as the budget's
            def __enter__(self): return self
            def __exit__(self, *_): pass
            def seconds(self): return committed["calibration"]
        masters = ROOT / "loadout" / ".."    # the same files under another name: seconds_of tells the two trees apart by it
        real, out = {name: globals()[name] for name in ("seconds_of", "past_tree", "Sampler")}, io.StringIO()
        globals().update(seconds_of=lambda root, name, limit=0: (usual if root == masters else slept)[name],
                         past_tree=lambda: contextlib.nullcontext(masters), Sampler=Still)
        try:
            with contextlib.redirect_stdout(out):
                report({**committed, "hooks": {}}, {"selftests": slept}, 1.0, again=alone)
        finally:
            globals().update(real)
        named = {line.split()[2].rstrip(":") for line in out.getvalue().splitlines() if line.startswith("SLOW")}
        wrong = named ^ {name for name in usual if slept[name] > usual[name]}
        if wrong:
            print(f"FAIL a sleep planted in every second selftest: {len(wrong)} missed or named for nothing: {sorted(wrong)[:3]}")
            ok = False
    except (OSError, ValueError, KeyError) as error:
        print(f"FAIL {BUDGET}: {error}")
        ok = False
    print("speedGHM selftest: " + ("ok" if ok else "FAILED"))
    return ok


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    if "--selftest" in sys.argv:
        return 0 if selftest() else 1
    ap = argparse.ArgumentParser(description="the speed proof: selftests and hooks against speed/budget.json")
    sub = ap.add_subparsers(dest="verb", required=True)
    c = sub.add_parser("check")
    c.add_argument("--since", type=float, help="wait for selftest times written after this epoch second")
    c.add_argument("--done", help="stop waiting once this file exists (the gate has finished)")
    c.add_argument("--wait", type=float, default=900, help="seconds to wait for the selftest times at most")
    c.add_argument("--budget", default=str(BUDGET))
    u = sub.add_parser("update")
    u.add_argument("--budget", default=str(BUDGET))
    u.add_argument("--missing", action="store_true", help="only add budgets for names that have none; keep every old one")
    args = ap.parse_args()
    return check(args) if args.verb == "check" else update(args)


if __name__ == "__main__":
    sys.exit(main())
