"""Stand-in for a claim of githubmaster.toml whose real test is not built yet: it always fails (exit 1) and says
what test would prove the claim. Replace the claim's `run` with the real test when it exists, one at a time.

    python -B workshop/bench/working/unbuilt.py <claim id>
"""

import sys

NEEDS = {
    "no-worse-answers": "a check that reads creditGHM's verdicts and fails when any piece is called WORSE on RIGHT",
    "saves-usage": "a check that reads benchGHM --odds and fails unless every kept preset SAVES against bare",
    "answers-right": "a check that fails when a kept preset or piece shows a lower RIGHT rate than bare",
    "nothing-forgotten": "longhaul's scan of every session: 0 unreadable, every PR and branch in its log",
    "no-junk": "a check that fails on files nothing uses, needs or proves (orphans.unref plus dead pieces)",
    "helpers-finish": "a run of small-model helpers on set tasks that fails if one gets stuck or quits",
    "helpful-merges": "a check over merged PRs: every merge had all checks green, a review, and a proven gain or a fix",
}

if __name__ == "__main__":
    cid = sys.argv[1] if len(sys.argv) > 1 else ""
    print(f"NO TEST BUILT YET for {cid!r}: needs {NEEDS.get(cid, 'a test')}")
    sys.exit(1)
