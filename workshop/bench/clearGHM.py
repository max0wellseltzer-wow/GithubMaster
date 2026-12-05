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

Refused (exit 2, no session): a sheet with no question or more than one carrying `fresh` and a whole `clear_at` of 1
or more; more than one `--arm`, or none. One command is one run of one arm, so "once" means once a run.

Costs every session: nothing (a bench tool, no hook). Quality floor, written before the selftest was run: with
clear_at = 3 the replacement is silent at 1 and 2 turns, speaks at 3, is silent at 3 again and at 4; it ignores
budget.fresh's own yes; it does not speak when the last turn's transcript is missing (cache.handoff needs it) and
speaks at the next call that has one; the refusals above each refuse. Measured: ticket 44. Not measured: any other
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
    return says


def clear_plan(sheet: dict, arms: list) -> tuple[int | None, str]:
    """(clear_at, '') for a sheet and arms this tool can run; (None, why) otherwise."""
    marked = [q for q in sheet.get("q") or [] if q.get("fresh") and "clear_at" in q]
    if len(marked) != 1:
        return None, f"the sheet needs one question with `fresh` and `clear_at`; it has {len(marked)}"
    at = marked[0]["clear_at"]
    if not isinstance(at, int) or isinstance(at, bool) or at < 1:
        return None, f"clear_at must be a whole number of turns, 1 or more; it is {at!r}"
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
    one = {"q": [{"id": "a", "fresh": "budget", "clear_at": 5}, {"id": "b"}]}
    plans = [clear_plan(one, ["lean-bone"])[0],
             clear_plan({"q": [{"id": "a", "fresh": "budget", "clear_at": 5}] * 2}, ["x"])[0],
             clear_plan({"q": [{"id": "a", "clear_at": 5}]}, ["x"])[0],
             clear_plan({"q": [{"id": "a", "fresh": "budget", "clear_at": 0}]}, ["x"])[0],
             clear_plan({"q": [{"id": "a", "fresh": "budget", "clear_at": True}]}, ["x"])[0],
             clear_plan(one, ["x", "y"])[0], clear_plan(one, [])[0]]
    return (got == [False, False, True, False, False] and gap == [False, True, False] and kept == (True, 0.75, 9)
            and plans == [5, None, None, None, None, None, None])


def main() -> int:
    args = sys.argv[1:]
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
    bench.fresh_says = forced_clear(at, bench.fresh_says)
    sys.argv = [str(HERE / "benchGHM.py"), *args]
    return bench.main()


if __name__ == "__main__":
    sys.exit(main())
