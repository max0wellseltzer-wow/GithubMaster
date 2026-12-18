"""The graders' one helper: check(name, test) prints PASS or FAIL (an exception is a FAIL, named), and done()
prints the last line jobGHM reads: PASSED n/m. A grader is run as: python <grader> <worktree>."""
import sys

_ok = []


def check(name, test):
    try:
        r = bool(test())
    except Exception as e:  # noqa: BLE001 - a grader's test may fail any way; the failure is the answer
        r = False
        name += f" ({type(e).__name__}: {str(e)[:80]})"
    _ok.append(r)
    print(("PASS " if r else "FAIL ") + name)


def done():
    print(f"PASSED {sum(_ok)}/{len(_ok)}")
    sys.exit(0)
