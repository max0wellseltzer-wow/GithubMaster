"""flaky.vote: runs one claim's test three times and prints how many passed, so one lucky pass does not stand as proof.

    python vote.py <claim-id>             prints '3/3', '2/3', '1/3' or '0/3'; exit 0 at 2 or more, else 1
    python vote.py --selftest

Card 289 (test/flaky; bred from lift.numbers x claims.tests, heterosis: claims.tests checks one run, the child takes
three and a majority). It asks: does the claim hold in two of three runs? claims.md in the repo root has one line per
claim: `- id=<claim-id> test=<pytest node id>`. The node is run three times with pytest, in the repo, and nothing is
written. Run on demand: no hook, no network, no model. Cost every session: 0 at start; three test runs on demand.
Measured: not measured. The card's kill test (a deterministic pass gives 3/3 and a fail 0/3, on 20 claims) has not been run.
"""

from __future__ import annotations

import re
import subprocess
import sys
import tempfile
from pathlib import Path

RUNNER = [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider"]
TIMES = 3


def claim_test(top: Path, claim: str) -> str:
    """The test node named on the claim's line in claims.md, or '' when there is no such claim."""
    try:
        text = (top / "claims.md").read_text(encoding="utf-8")
    except OSError:
        return ""
    for line in text.splitlines():
        if re.search(rf"\bid={re.escape(claim)}(?!\S)", line):
            found = re.search(r"\btest=(\S+)", line)
            return found.group(1) if found else ""
    return ""


def vote(top: Path, claim: str, runner: list = RUNNER) -> tuple:
    """(passes, node): how many of TIMES runs of the claim's test passed. (-1, '') when the claim or its node is missing."""
    node = claim_test(top, claim)
    if not node:
        return -1, ""
    passes = sum(subprocess.run(runner + [node], cwd=str(top), capture_output=True, timeout=600).returncode == 0
                 for _ in range(TIMES))
    return passes, node


def selftest() -> int:
    top = Path(tempfile.mkdtemp(prefix="flaky-vote-"))
    (top / "claims.md").write_text("- id=ok test=good_node\n- id=no test=bad_node\n", encoding="utf-8")
    fake = [sys.executable, "-S", "-c", "import sys; sys.exit(1 if 'bad' in sys.argv[-1] else 0)"]
    bad = []
    bad += ["passing claim not 3/3"] * (vote(top, "ok", fake) != (3, "good_node"))
    bad += ["failing claim not 0/3"] * (vote(top, "no", fake) != (0, "bad_node"))
    bad += ["unknown claim not refused"] * (vote(top, "missing", fake) != (-1, ""))
    # main() holds the majority: 2 of 3 passes is exit 0, 1 or 0 of 3 is 1, a missing claim 2, no claim given 2.
    # The fake passes its first N runs (N = the node's last digit), counted in a file (mutantsGHM, 2026-12-14:
    # `passes >= 2` -> `> 2` survived).
    import contextlib
    import io
    import os
    (top / "claims.md").write_text("".join(f"- id=c{n} test=pass{n}\n" for n in range(4)), encoding="utf-8")
    counting = [sys.executable, "-S", "-c", "import sys, pathlib; p = pathlib.Path('count'); n = int(p.read_text()) if "
                "p.exists() else 0; p.write_text(str(n + 1)); sys.exit(0 if n < int(sys.argv[-1][-1]) else 1)"]
    saved, here, argv = RUNNER[:], os.getcwd(), sys.argv[:]
    RUNNER[:] = counting
    try:
        os.chdir(top)
        for args, want, says in ((["c3"], 0, "3/3  pass3"), (["c2"], 0, "2/3  pass2"), (["c1"], 1, "1/3  pass1"),
                                 (["c0"], 1, "0/3  pass0"), (["gone"], 2, "no claim gone"), ([], 2, "vote.py"),
                                 (["c2", "x"], 2, "vote.py")):
            (top / "count").unlink(missing_ok=True)
            sys.argv = ["vote.py", *args]
            with contextlib.redirect_stdout(io.StringIO()) as out:
                got = main()
            bad += [f"main {args} exit {got}, want {want}"] * (got != want)
            bad += [f"main {args} did not print {says!r}"] * (says not in out.getvalue())
        (top / "claims.md").write_text("- id=bare\n", encoding="utf-8")
        bad += ["a claim with no test= not refused"] * (vote(top, "bare", fake) != (-1, ""))
        (top / "claims.md").unlink()
        bad += ["no claims.md not refused"] * (vote(top, "c1", fake) != (-1, ""))
        with contextlib.redirect_stdout(io.StringIO()) as out:
            bad += ["_report passes a problem"] * (_report(["x"]) != 1 or "FLAKY.VOTE FAILED" not in out.getvalue())
        with contextlib.redirect_stdout(io.StringIO()) as out:
            bad += ["_report fails a clean run"] * (_report([]) != 0 or out.getvalue() != "FLAKY.VOTE OK\n")
    finally:
        RUNNER[:], sys.argv = saved, argv
        os.chdir(here)
    _report(bad)
    return 1 if bad else 0          # not _report's value: a broken _report must not pass its own failure


def _report(bad: list) -> int:
    for item in bad:
        print("  " + item)
    print("FLAKY.VOTE FAILED" if bad else "FLAKY.VOTE OK")
    return 1 if bad else 0


def main() -> int:
    if len(sys.argv) != 2:
        print(__doc__.split("\n\n")[1].strip())
        return 2
    top = Path.cwd()
    passes, node = vote(top, sys.argv[1])
    if passes < 0:
        print(f"no claim {sys.argv[1]} with a test= in claims.md")
        return 2
    print(f"{passes}/{TIMES}  {node}")
    return 0 if passes >= 2 else 1


if __name__ == "__main__":
    sys.exit(selftest() if sys.argv[1:2] == ["--selftest"] else main())
