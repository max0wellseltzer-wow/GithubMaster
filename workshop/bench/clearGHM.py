"""clearGHM.py: a real /clear plus a handoff, at the turn a sheet names, on benchGHM's own exam (ticket 44).

    python -B workshop/bench/clearGHM.py --exam . --questions <sheet> --model sonnet --arm <preset>   costs tokens
    python -B workshop/bench/clearGHM.py --selftest                                                   no session

Why: ticket 36 (breakevenGHM.py) prices a clear by replaying transcripts; every saving there is counterfactual and its
next decider asks for one real measure: the long task in one session against the same task cleared partway with a
handoff. benchGHM already has the clear itself. A question with `fresh = "budget"` asks budget.fresh's verdict after
each turn (`fresh_says`); when it speaks, the old session finishes cache.handoff's note and the next ask goes to a new
session told where the note is (rows `fresh_hop`). On the long task that verdict never speaks (ticket 22-race), so the
hop never happens. This runs benchGHM's main() with fresh_says replaced by one that speaks exactly once, when the
session has had `clear_at` turns (the key on the sheet's question), and never otherwise: budget.fresh's own word is
not followed. The handoff, the new session, the rows and the grade are all benchGHM's, unchanged.

What a row says: at the forced clear `fresh_check.speaks` is true while `rent_buy` is budget.fresh's own ratio at
that turn (under 1 means budget.fresh itself would not have spoken). Rows carry `fresh_hop` as any hop does.

Refused (exit 2, no session): a sheet whose questions carrying `fresh` are not exactly one, or whose one is not a
`build` question with `fresh = "budget"` (the only value benchGHM hops on), `then` turns and a whole `clear_at` from 1
to the number of `then` turns (benchGHM asks fresh_says before each `then` turn, when the session has had 1 to
len(then) turns; a larger clear_at never fires); `--keep`; more than one `--arm`, or none. One command is one run of one
arm, so "once" means once a run. After benchGHM returns, a run in which the clear did not fire exits 4 with
`CLEAR DID NOT FIRE` on stderr: its rows carry no `fresh_hop` and are one-session rows under the cleared label, not to
be counted (second reader, ticket 44).

Costs every session: nothing (a bench tool, no hook). Quality floor, written before the selftest was run: with
clear_at = 3 the replacement is silent at 1 and 2 turns, speaks at 3, is silent at 3 again and at 4; it ignores
budget.fresh's own yes; it does not speak when the last turn's transcript is missing (cache.handoff needs it) and
speaks at the next call that has one; the refusals above each refuse; main() hands benchGHM the forced caller (a stub
benchGHM.main sees it speak) and exits 4 when the stub never lets it speak. Measured: ticket 44. Not measured: any other
clear point than the one ticket 44 ran.
"""
from __future__ import annotations

import sys
import tomllib
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import benchGHM as bench  # noqa: E402


def forced_clear(at: int, real):
    """fresh_says for one run: (True, rent/buy, requests) once, at the call whose session has had `at` turns and
    whose last turn has a transcript (or the first call after it that has one); (False, ...) every other time, whatever `real` (budget.fresh) says."""
    done = []

    def says(streams: list) -> tuple:
        _, ratio, requests = real(streams)
        if not done and len(streams) >= at and streams[-1]:
            done.append(at)
            return True, ratio, requests
        return False, ratio, requests
    says.done = done          # main() reads it after the run: empty means the clear never fired
    return says


def clear_plan(sheet: dict, arms: list) -> tuple[int | None, str]:
    """(clear_at, '') for a sheet and arms this tool can run; (None, why) otherwise."""
    marked = [q for q in sheet.get("q") or [] if "fresh" in q or "clear_at" in q]
    if len(marked) != 1:
        return None, f"the sheet needs one question with `fresh` and `clear_at`, and no other with either; it has {len(marked)}"
    q = marked[0]
    if q.get("fresh") != "budget" or not q.get("build") or not q.get("then"):
        return None, "the question needs fresh = \"budget\", build = true and `then` turns (benchGHM hops only there)"
    at, most = q.get("clear_at"), len(q["then"])
    if not isinstance(at, int) or isinstance(at, bool) or not 1 <= at <= most:
        return None, f"clear_at must be a whole number of turns from 1 to {most} (the `then` turns); it is {at!r}"
    if len(arms) != 1:
        return None, f"one --arm a run (the clear fires once a run); {len(arms)} given"
    return at, ""


def clear_selftest() -> bool:
    yes = lambda streams: (True, 0.25, len(streams))       # budget.fresh saying yes every time: never followed
    says = forced_clear(3, yes)
    got = [says(["t"] * n)[0] for n in (1, 2, 3, 3, 4)]
    late = forced_clear(2, yes)
    gap = [late(["t", None])[0], late(["t", None, "t"])[0], late(["t", None, "t", "t"])[0]]
    kept = forced_clear(1, lambda s: (False, 0.75, 9))(["t"])
    a = {"id": "a", "build": True, "fresh": "budget", "clear_at": 5, "then": [{"id": str(n)} for n in range(9)]}
    one = {"q": [a, {"id": "b"}]}
    plans = [clear_plan(one, ["lean-bone"])[0], clear_plan({"q": [{**a, "clear_at": 9}]}, ["x"])[0],
             clear_plan({"q": [a, a]}, ["x"])[0],
             clear_plan({"q": [{k: v for k, v in a.items() if k != "fresh"}]}, ["x"])[0],
             clear_plan({"q": [{**a, "fresh": "yes"}]}, ["x"])[0],
             clear_plan({"q": [{**a, "clear_at": 10}]}, ["x"])[0],
             clear_plan({"q": [{**a, "build": False}]}, ["x"])[0],
             clear_plan({"q": [a, {"id": "b", "fresh": "budget"}]}, ["x"])[0],
             clear_plan({"q": [{**a, "clear_at": 0}]}, ["x"])[0],
             clear_plan({"q": [{**a, "clear_at": True}]}, ["x"])[0],
             clear_plan(one, ["x", "y"])[0], clear_plan(one, [])[0]]
    return (got == [False, False, True, False, False] and gap == [False, True, False] and kept == (True, 0.75, 9)
            and plans == [5, 9] + [None] * 10 and main_selftest(a))


def main_selftest(question: dict) -> bool:
    """main() against a stub benchGHM.main: it must hand over the forced caller, refuse --keep, and exit 4 when the
    clear never fired. benchGHM's own main and fresh_says are put back after."""
    import contextlib, io, tempfile
    real_main, real_says, real_argv = bench.main, bench.fresh_says, sys.argv
    seen = []

    def stub(turns: int):
        def run() -> int:
            seen.append([bench.fresh_says(["t"] * n)[0] for n in range(1, turns + 1)])
            return 0
        return run
    try:
        bench.fresh_says = lambda streams: (False, 0.5, len(streams))
        with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stderr(io.StringIO()):
            sheet = Path(tmp) / "s.toml"
            sheet.write_text("[[q]]\nid = 'a'\nbuild = true\nfresh = 'budget'\nclear_at = 5\n"
                             + "".join(f"[[q.then]]\nid = 't{n}'\n" for n in range(9)), encoding="utf-8")
            run = ["--exam", ".", "--questions", str(sheet), "--arm", "lean-bone"]
            bench.main = stub(9)
            fired = main(run)
            bench.main = stub(4)                  # a run that ends before turn 5: the clear never fires
            silent = main(run)
            bench.main = stub(9)
            kept = main([*run, "--keep"])
    finally:
        bench.main, bench.fresh_says, sys.argv = real_main, real_says, real_argv
    return (fired, silent, kept) == (0, 4, 2) and seen == [[False] * 4 + [True] + [False] * 4, [False] * 4]


def main(argv: list | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if args == ["--selftest"]:
        ok = clear_selftest()
        print("CLEAR OK" if ok else "CLEAR FAILED")
        return 0 if ok else 1
    if "--questions" not in args or "--exam" not in args or "--keep" in args:
        print("REFUSED: clearGHM runs a paid exam: --exam REPO --questions SHEET --arm PRESET (see its docstring)",
              file=sys.stderr)
        return 2
    sheet = Path(args[args.index("--questions") + 1])
    arms = [args[i + 1] for i, word in enumerate(args[:-1]) if word == "--arm"]
    at, why = clear_plan(tomllib.loads(sheet.read_text(encoding="utf-8")), arms)
    if at is None:
        print(f"REFUSED: {why}", file=sys.stderr)
        return 2
    forced = bench.fresh_says = forced_clear(at, bench.fresh_says)
    sys.argv = [str(HERE / "benchGHM.py"), *args]
    code = bench.main()
    if not forced.done:
        print(f"CLEAR DID NOT FIRE: no session had {at} turns with a transcript; this run's rows carry no fresh_hop "
              "and are one-session rows under the cleared sheet's label: do not count them", file=sys.stderr)
        return code or 4
    return code


if __name__ == "__main__":
    if sys.argv[1:2] in (["--help"], ["-h"]):
        sys.exit(print(__doc__))
    sys.exit(main())
