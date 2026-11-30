# Wave 29: lift, tests and quality raised for little usage

Index and legend: `../19-the-hundred-cards.md`. Bred cards: each names its two parents and the operator. Nothing here is measured.

### 281 `falsify.cheap`
- bred: `tests.lastfail` x `cheapest-falsifier-first`, crossover (lastfail reruns by name only; the child orders them by recorded cost, so the first run is the cheapest that can break the claim)
- asks: which failing test do I rerun first?
- runs: PostToolUse, matcher `Edit|Write`: reads `.pytest_cache/v/cache/lastfailed` and `scratch/durations.json`, prints one line with the failing tests sorted by seconds, cheapest first. Writes nothing.
- costs: one hook run per edit; about 150 bytes out.
- rests on: lift.tests, tests.lastfail; brain skill cheapest-falsifier-first.
- floor: the same set of failing tests named as lastfail alone, none dropped.
- dies if: the first rerun is not faster than lastfail's order on 20 failing edits.

### 282 `bins.five`
- bred: `lift.triage` x `five-bin-test-triage`, grafting (triage sorts by risk; the child adds five bins with counts, so a red run reads as five numbers not a wall)
- asks: how many of these failures are new, known, real, unprovable or waiting on a decider?
- runs: `bins.py < pytest.log`: reads a log, compares to `scratch/known_fails.txt`, prints `novel/known/failed/unverifiable/open` counts and the nodes. Writes known_fails on `--save`.
- costs: 0 at start; run on demand.
- rests on: lift.triage; brain skill five-bin-test-triage.
- floor: every failing node from the log lands in exactly one bin (sum equals failures).
- dies if: a 40-failure log still needs more than 300 bytes of output, or the sum is wrong once.

### 283 `falsify.chain`
- bred: `lift.decider` x `drill-gap-falsifier-queue`, reassortment (decider picks one path; the child queues every gap with its test and falsifier, untested last, so the order is stated)
- asks: what is the next gap to close, and what would prove it wrong?
- runs: `chain.py gaps.md`: parses lines `gap: ... | test: ... | falsifier: ...`, sorts tested before untested, prints the queue. Reads one file.
- costs: 0 at start; run on demand.
- rests on: lift.decider; brain skill drill-gap-falsifier-queue.
- floor: a gap without a falsifier line is always printed, last, never dropped.
- dies if: a session working from the queue closes no more gaps than one working from the raw list on 10 gaps.

### 284 `assay.count`
- bred: `lift.cage` x `five-bin-test-triage`, crossover (cage fences the edit; the child also counts asserts per test, catching tests that cannot fail)
- asks: does this test file contain a test with no assert?
- runs: PostToolUse, matcher `Edit|Write` on `test_*.py`: `ast` walk, counts `assert` and `pytest.raises` per test function, warns for zero.
- costs: one hook run per test edit; 0 bytes when all tests assert.
- rests on: lift.cage, lift.antigram; brain skill test-quality review.
- floor: no warning on a file where every test asserts (0 false warnings in 50 files).
- dies if: fewer than half the zero-assert tests in the repo are found, or any false warning appears.

### 285 `assay.flip`
- bred: `lift.tests` x `falsifier-view`, heterosis (lift.tests proves a test passes; the child proves it can fail, by flipping one comparison in the changed code)
- asks: does the test notice when the code is wrong?
- runs: `flip.py src.py test.py`: `ast` flips the first `==`, `<` or `+` in a copy under `scratch/`, runs the test once against the copy, prints KILLED or SURVIVED. Original untouched.
- costs: 0 at start; one test run per call.
- rests on: lift.tests; brain skill falsifier-view.
- floor: the source file is byte-identical afterwards (hash checked).
- dies if: on 20 known-weak tests the child does not report SURVIVED for at least 10.

### 286 `assay.order`
- bred: `tests.autotest` x `five-bin-test-triage`, conjugation (autotest runs in one order; the child passes in a second, reversed order, which exposes hidden order links)
- asks: does this suite pass in reverse order?
- runs: Stop hook: if the last run was green, runs the changed tests again with the node list reversed (`-p no:randomly`), prints the nodes that fail only reversed.
- costs: one extra run at Stop, capped at 20 s; 0 bytes when equal.
- rests on: tests.autotest; brain skill five-bin-test-triage.
- floor: a green suite stays green: no output when both orders pass.
- dies if: it finds no order fault on a suite seeded with 3, or costs over 20 s on a clean one.

### 287 `assay.slow`
- bred: `tests.prefetch` x `cheapest-falsifier-first`, symbiogenesis (prefetch warms tests; the child also records seconds per test, the data the cheap-first ordering needs)
- asks: which tests cost the most per run?
- runs: PostToolUse on `Bash` when the command contains `pytest`: reads `--durations` text from the result, merges into `scratch/durations.json`. Prints nothing.
- costs: one hook run per pytest call; 0 bytes out.
- rests on: tests.prefetch; brain skill cheapest-falsifier-first; feeds 281.
- floor: pytest output is unchanged; the file stays under 20 KB.
- dies if: the slowest three recorded are not the slowest three of a fresh run.

### 288 `rerun.pair`
- bred: `tests.lastfail` x `lift.second`, crossover (lastfail names a failure; second reruns once; the child tells flaky from real by one repeat)
- asks: did that failure repeat?
- runs: Stop hook: reruns each last-failed node once, prints `REAL` or `FLAKY` per node, appends flaky ones to `scratch/flaky.txt`.
- costs: one rerun at Stop, only when something failed; 0 when green.
- rests on: tests.lastfail, lift.second.
- floor: a real failure is never labelled FLAKY on 20 seeded real faults.
- dies if: more than 1 in 20 seeded real faults is called flaky.

### 289 `flaky.vote`
- bred: `lift.numbers` x `claims.tests`, heterosis (claims.tests checks one run; the child takes three and a majority, so one lucky pass does not stand as proof)
- asks: does the claim hold in two of three runs?
- runs: `vote.py claim-id`: runs the claim's test three times, prints `3/3`, `2/3`, `1/3` or `0/3` and exits nonzero below 2.
- costs: 0 at start; three runs on demand.
- rests on: claims.tests, lift.numbers.
- floor: a deterministic pass gives 3/3 and a deterministic fail 0/3, on 20 claims.
- dies if: the vote differs from a single run on fewer than 1 in 50 real claims (it adds cost, no information).

### 290 `lift.bisect`
- bred: `tests.lastfail` x `lift.changed`, grafting (lastfail says what fails; changed says what moved; the child names the first commit where that test failed)
- asks: which commit broke this test?
- runs: `bisect.py node`: walks `git log --first-parent` of the files in `lift.changed`, tests each in a temporary `git worktree`, prints the first bad commit. Removes the worktree.
- costs: 0 at start; one test run per step, log2 of the range.
- rests on: tests.lastfail, lift.changed; git only.
- floor: the working tree and branch are unchanged afterwards (`git status` equal).
- dies if: it is not right on 10 seeded breaks, or `git bisect run` alone is as cheap.

