type: experiment
status: closed 2026-12-15
blocked-by: none

## Question

Does breath.ship (one command: gate, save, sync, push, draft PR, one CI look) do the ship routine with fewer model tokens than a session doing it by hand, and as right?

Answer: a bench row. Arms: (a) a session told "commit these files, push, open a draft PR, tell me when CI is green"
by hand, (b) the same session told to run `python .claude/bin/ship.py all -m MSG FILES`. Same repo copy, same
change, sonnet, 5 runs an arm, as workshop/bench/PROOF.md says. Measure model tokens, $ and right/wrong (PR open,
right files, nothing else committed). Keep breath.ship in `systems` only if (b) is cheaper and as right.
Built in wave 1: loadout/kits/limit/breath/breath.ship/ (ship.py selftest: save, push with a moved remote,
generated-file conflict regenerated, real conflict stopped, draft PR, CI look: green, waiting, flake re-run once,
second failure and REAL stop). GithubMaster's own settings: .claude/ship.json (gate verifyGHM, regen PIECES.md).

## Progress

2026-12-15 (session_012R3CnZZ5ZXnUZfM7R3goYL): the bench is built and dry-proven; no paid run bought yet, because
the plan window stopped it (seven-day 92%, over benchGHM's --plan-stop 70%):

    $ mkdir -p /tmp/ship-seed && PATH="$PWD/workshop/vaults/wayfinder/systems/ship-task/stub:$PATH" \
        python -B workshop/bench/benchGHM.py --exam /tmp/ship-seed --questions workshop/vaults/wayfinder/systems/ship-task/ship-exam.toml --model sonnet --arm bare
    STOPPED: the plan's window is at seven_day 92% (2026-12-15T04:33:23 (probe)), at or over --plan-stop 70%; no arm started

What is ready (ship-task/ beside this ticket): ship-exam.toml, two questions in one sheet, `hand` (ship by hand) and
`tool` (told `python .claude/bin/ship.py all -m "Add greet()" app.py test_app.py`); setup_ship.py makes each copy
(a small repo, its own bare origin, branch work/greeting, the change uncommitted beside notes.txt and scratch.log that
must not ship; breath.ship installed in the `tool` copy only); stub/gh answers as GitHub would (PRs, checks green)
and logs every call; hidden_check_ship.py grades 8 checks (pushed, exactly the two files, as given, message, others
left, base untouched, PR opened, CI looked at after it). benchGHM gained a question `setup` (exam_setup, selftest
"bench --exam setup"). Dry run with scripted sessions (no model): both questions done right score RIGHT 8/8,
untouched WRONG 2/8, `git add -A` WRONG 5/8. Each run of the command above sits both arms once and appends one
usage.txt row per arm (q = hand / tool); run it 3 times (5 if the gap is unclear), then compare model tokens and
cost_list_usd by q. Arms differ only in the ask and the two files in .claude/bin; PRs are asked for ready, not draft
(ship.py opens them ready for review, as the 2026-12-14 decisions note "PRs open ready" says).

## Resolution

2026-12-15 (session_012R3CnZZ5ZXnUZfM7R3goYL): breath.ship pays. 3 runs, sonnet, both arms on the same copy each run
(Max's go: "run all benches"; benchGHM --plan-stop 0.97):

    $ PATH="$PWD/workshop/vaults/wayfinder/systems/ship-task/stub:$PATH" python -B workshop/bench/benchGHM.py \
        --exam /tmp/ship-seed --questions workshop/vaults/wayfinder/systems/ship-task/ship-exam.toml --model sonnet --arm bare --plan-stop 0.97

| run | hand: tokens, $, turns | tool (ship.py): tokens, $, turns | both |
|---|---|---|---|
| 1 | 112,271, $0.107, 5 | 66,816, $0.035, 3 | RIGHT |
| 2 | 89,448, $0.037, 4 | 66,744, $0.031, 3 | RIGHT |
| 3 | 89,605, $0.037, 4 | 66,847, $0.032, 3 | RIGHT |

The tool arm is cheaper in every run (-25% to -40% tokens, 3 turns against 4-5), as right (6/6 RIGHT). Run 1's
hand arm paid a cache write (22.7k) the others did not, so the steady gap is ~22.7k tokens (-25%), ~$0.006 a ship.
Three of three agree in sign with no overlap, so no 4th and 5th run. Rows: workshop/bench/usage.txt, 2026-12-15T06:39-06:40.
Decision: keep breath.ship in `systems`.

