# The hard2 task

A harder sheet than `headroom-task/`: six changes to one check, `loadout/checks/conflict/conflict.markers/conflict_markers.py`,
one a turn. Each change is graded by six parts of hidden asserts (59 assert or refusal statements in all), and the
score on a usage row is turns passed (`checks`, such as 4/6), as headroom does it. RIGHT only at 6/6.

It is aimed at the failure headroom showed: a later change silently breaking an earlier one, and careless
input handling. Crossings in this sheet: `--json` against the human line (turns 1 and 5), `--skip` against the
folder argument (2 and 3), `--max` against `--json` (6), and the NUL rule against the selftest (4).

Traps the asks set on purpose:
- today a folder git does not know is reported clean with exit 0; turn 3 makes it exit 2 with nothing on stdout;
- `markers(text)` must keep returning opening-line numbers while the rule moves to `spans` (turn 5);
- the NUL rule reaches past byte 8000 (turn 4), and a diff3 base section must not end a conflict.

## What is here

| File | What it is |
|---|---|
| `hard2-exam.toml` | the sheet: one session, six changes to `conflict_markers.py`, one a turn |
| `hidden_test_hard2.py` | the hidden grade: part 1 to 6, one part a turn, put into the copy after the session ends |
| `reference/hard2.patch` | the reference end state of the file, applied the way `--refs` and `--keep` expect |

## Prove the grade (no session)

Run from the repo's root:

    python -B workshop/bench/benchGHM.py --refs workshop/vaults/wayfinder/first-whole-preset/hard2-task/hard2-exam.toml
    python -B workshop/bench/benchGHM.py --exam . --questions workshop/vaults/wayfinder/first-whole-preset/hard2-task/hard2-exam.toml --keep

`--refs` grades only the first turn (the bench grades the first question's reference). The other five parts are
run by hand on the reference end state:

    git apply -C1 workshop/vaults/wayfinder/first-whole-preset/hard2-task/reference/hard2.patch
    for p in 1 2 3 4 5 6; do python -B workshop/vaults/wayfinder/first-whole-preset/hard2-task/hidden_test_hard2.py $p; done
    git checkout -- loadout/checks/conflict/conflict.markers/conflict_markers.py

Result on this commit: on the repo as committed, all six parts fail; with the reference applied, all six print
`hard2 part N ok`.

## Run it (a paid session)

    python -B workshop/bench/benchGHM.py --exam . --questions workshop/vaults/wayfinder/first-whole-preset/hard2-task/hard2-exam.toml --model sonnet --arm bare

Use `--arm <preset>` for each preset to compare. Each usage row carries `checks` (such as `4/6`).

## What bare scored

Not run yet. This sheet was built with no session (the proof above only).
