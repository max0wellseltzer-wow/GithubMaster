# Wave 30: lift, tests and quality raised for little usage

Index and legend: `../19-the-hundred-cards.md`. Bred cards: each names its two parents and the operator. Nothing here is measured.

### 291 `lift.stale`
- bred: `claims.tests` x `ack-hash-falsifier-count`, crossover (claims.tests checks a claim; the child pins the file hash to it and says when the claim's file moved since)
- asks: which passing claims are older than their code?
- runs: SessionStart hook: reads `claims.md` lines with `sha=<8 hex>`, hashes the named file, prints stale claim ids.
- costs: one hook run at start; one line per stale claim.
- rests on: claims.tests; brain skill ack-hash-falsifier-count.
- floor: a claim on an unchanged file is never listed (0 in 100).
- dies if: a changed file escapes the list once in 100.

### 292 `lift.dupes`
- bred: `lift.antigram` x `five-bin-test-triage`, heterosis (antigram spots one bad test; the child finds tests whose bodies are identical after names are stripped)
- asks: which tests say the same thing twice?
- runs: `dupes.py tests/`: `ast.dump` with names blanked, hash per test function, prints groups of two or more.
- costs: 0 at start; run on demand.
- rests on: lift.antigram; brain skill test-suite quality review.
- floor: no group of tests that differ by an assert or a constant.
- dies if: fewer than 3 real duplicates found in the repo's tests, or a false group appears.

### 293 `lift.skips`
- bred: `tests.syntax` x `five-bin-test-triage`, mediant (syntax checks parse; the child counts skip and xfail marks, so a green run cannot hide a growing hole)
- asks: did the number of skipped tests rise?
- runs: Stop hook: counts `skip`, `skipif`, `xfail` marks in `test_*.py` by regex, compares to `scratch/skips.txt`, prints only a rise.
- costs: one hook run at Stop; 0 bytes if not up.
- rests on: tests.syntax; brain skill five-bin-test-triage.
- floor: a run with no new marks prints nothing.
- dies if: no rise is caught on 10 seeded added skips.

### 294 `lift.budget`
- bred: `lift.delta` x `cheapest-falsifier-first`, crossover (delta shows what changed; the child caps the test output at N tokens and keeps failures first)
- asks: how do I see a red run in under N tokens?
- runs: PostToolUse on `Bash` with `pytest`: keeps failure headers and the last assert line of each, drops passing lines, cuts to `BUDGET` bytes (default 1200).
- costs: one hook run per pytest call; at most 1,200 bytes back.
- rests on: lift.delta; brain skill cheapest-falsifier-first.
- floor: every failing node name is still shown on 20 logs.
- dies if: a failing node is lost from output, or bytes saved are under 40 percent on red runs.

### 295 `lift.snapshot`
- bred: `lift.marks` x `falsifier-view`, grafting (marks tags a point; the child stores the passing set at the tag and lists tests that passed then and fail now)
- asks: what stopped passing since the mark?
- runs: `snap.py save|diff`: writes pass/fail per node to `scratch/snap.json`; `diff` prints newly failing and newly missing nodes.
- costs: 0 at start; run on demand.
- rests on: lift.marks; brain skill falsifier-view.
- floor: a test removed is reported missing, not passing.
- dies if: a seeded regression is not listed, or git stash gives the same answer cheaper.

### 296 `lift.nodes`
- bred: `lift.softgap` x `drill-gap-falsifier-queue`, symbiogenesis (softgap finds soft spots; the child writes each as a node with a test name and a refutation line)
- asks: what exactly would show this soft spot is real?
- runs: `nodes.py`: reads softgap output on stdin, emits `gap | test | falsifier` lines with `UNTESTED` where no test name matches, for card 283.
- costs: 0 at start; run on demand.
- rests on: lift.softgap; brain skill drill-gap-falsifier-queue; feeds 283.
- floor: every softgap line gives exactly one node line.
- dies if: over half the nodes come out UNTESTED on a repo with good coverage (name matching fails).

### 297 `lift.mockcount`
- bred: `lift.cage` x `falsifier-view`, crossover (cage fences edits; the child counts mocks against asserts, since a test of mostly mocks refutes nothing)
- asks: is this test checking the code or the mocks?
- runs: PostToolUse on `Edit|Write` of `test_*.py`: `ast` counts `Mock`, `patch`, `MagicMock` calls and asserts; warns when mocks exceed asserts by 3.
- costs: one hook run per test edit; 0 bytes when fine.
- rests on: lift.cage; brain skill test-quality review.
- floor: no warning on tests with at most 2 mocks (0 false in 50).
- dies if: fewer than 5 of 10 seeded mock-heavy tests are flagged.

### 298 `lift.todo`
- bred: `lift.spark` x `falsifier-view`, heterosis (spark nudges effort; the child blocks 'done' when the changed lines carry TODO, `pass` bodies or `NotImplementedError`)
- asks: is anything I call finished still a stub?
- runs: Stop hook: reads `git diff -U0`, regex on added lines, exit 2 with the file:line list once per session.
- costs: one hook run at Stop; 0 bytes when clean.
- rests on: lift.spark; brain skill falsifier-view.
- floor: a clean diff passes at once; blocks at most once a session.
- dies if: a stub is missed on 10 seeded diffs, or the block fires on a legal `pass` in an except clause more than 1 in 20.

### 299 `lift.ledger`
- bred: `lift.changed` x `ack-hash-falsifier-count`, conjugation (changed lists edits; the child logs each 'tests pass' claim with its exit code, so said and ran can be compared)
- asks: did the test run I cited actually exit zero?
- runs: PostToolUse on `Bash` with `pytest`: appends `time rc cmd` to `scratch/ledger.txt`. Stop hook: if the final message holds 'tests pass' and the last rc is nonzero, prints the mismatch.
- costs: one hook run per pytest call; 0 bytes unless a mismatch.
- rests on: lift.changed; brain skill ack-hash-falsifier-count.
- floor: no output when the last rc is 0.
- dies if: no mismatch shows on 10 seeded false 'pass' claims.

### 300 `lift.reach`
- bred: `tests.syntax` x `lift.changed`, mediant (syntax checks the file; changed names the edit; the child names the tests that import the changed module and runs only those)
- asks: which tests can this edit break?
- runs: PostToolUse on `Edit|Write`: `ast` import scan of `test_*.py` for the edited module, runs those files, prints pass or the failing node.
- costs: one hook run per edit; one targeted test run.
- rests on: tests.syntax, lift.changed.
- floor: every test that imports the module is selected (0 missed on 20 edits).
- dies if: the targeted run misses a failure the full suite shows, or is not 3 times faster than the full suite.

## Culled in waves 29-30
| candidate | parents x operator | why culled (sterile / depression / mimicry / duplicate of X / not buildable) |
|---|---|---|
| test.mutate.full | lift.tests x falsifier-view, heterosis | not buildable under 150 lines (full mutation engine) |
| lift.tests2 | lift.tests x tests.autotest, crossover | sterile: autotest lightly edited |
| tests.ratio | tests.prefetch x lift.numbers, mediant | depression: thinner than both |
| lift.review5 | five-bin-test-triage x code review skill, crossover | mimicry: borrows the review skill's name only |
| tests.cover | lift.changed x coverage, grafting | not buildable: needs coverage program |
| lift.judge | lift.decider x model grader, symbiogenesis | not buildable: model call |
| tests.fixture | lift.cage x fixture review, crossover | depression: warns on what 284 and 297 already warn |
| tests.watch | tests.autotest x file watcher, conjugation | not buildable: needs a daemon |
| lift.ci | claims.tests x GitHub Actions, pollination | not buildable: network |
| tests.names | tests.syntax x naming lint, crossover | depression: style only, no named measure |
| lift.order2 | assay.order x lift.second, mediant | duplicate of assay.order |
| lift.flakyseed | rerun.pair x flaky.vote, meiosis | duplicate of rerun.pair |
| lift.graph | lift.changed x graphify, symbiogenesis | duplicate of lift.reach and graphify's affected |
| tests.timeout | tests.prefetch x lift.cage, crossover | sterile: pytest-timeout does it |
| lift.hist | lift.marks x chart skill, far crossover | mimicry: chart skill's name only |
| tests.sound | tests.lastfail x audio alert, far crossover | not buildable: no sound device |
| lift.recipe | lift.decider x cooking mise-en-place, far crossover | depression: no measure beats parents |
| lift.tide | lift.numbers x tide-table skill, far crossover | mimicry: borrows a name only |
| tests.seeds | assay.flip x fuzzing, crossover | not buildable: new program |
| lift.rank | lift.triage x cheapest-falsifier-first, mediant | duplicate of falsify.cheap |

Survival: 20 of 40 candidates (50%).
