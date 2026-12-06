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
    return _report(bad)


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
