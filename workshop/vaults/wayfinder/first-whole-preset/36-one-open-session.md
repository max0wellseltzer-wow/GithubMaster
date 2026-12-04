type: experiment
status: closed 2026-12-03 (cloud session 012R3Cnd)

# 36: one open session per test, and does it change the 2026-11-29 reply-style verdict?

## The flaw

`chain_exam.py` (the 2026-11-29 reply-style test, `workshop/research/2026-11-29_reply-styles/`) ran each of a
session's 11 turns as a new `claude -p --resume` process. A resume fires SessionStart again: every start hook (the
preset's packet, a caveman plugin's whole ruleset) goes in once more on every turn. A person's open session pays it
once. Found in ticket 22-cave (data in `cave-task/`), which built a one-open-session runner for its own test.

## The fix

`reader-task/chain_exam.py --live`: one `claude -p --input-format stream-json` process per session, fed the turns
one by one. Same arguments, judge, marks and rows as before; rows carry `"live": true`.

## The rerun (2026-12-03, sonnet, --live, 6 sessions an arm, same 3 sheets, 11 turns; rows in usage.txt)

Arm repos built fresh from the presets: long = lean-long; ultra = lean-long + caveman@caveman at ultracave;
style-max = lean-long + caveman.style (outputStyle Max set in settings.local.json, which lean-long's Concise
otherwise overrides: checked in the session's init event); cave-ghm = lean-talk (caveman@githubmaster).

| arm | live: cost median (range) | vs long | must /66 | steps /18 | 11-29 (--resume) vs long |
|---|---|---|---|---|---|
| long | $0.166 (0.147-0.201) | 0 | 56 | 18 | 0 |
| ultra | $0.153 (0.139-0.159) | -8%, ranges overlap: TIE | 56 | 18 | -7% TIE |
| style-max | $0.189 (0.165-0.206) | +14% LOSS | 54 | 15 | +12% LOSS |
| cave-ghm | $0.208 (0.190-0.227) | +25% LOSS | 60 | 16 | +22% LOSS |

## Verdict

1. The flaw did NOT change the 11-29 result: every arm lands within 3 points of its --resume figure. lean-long's
   verdict stands; no preset changes.
2. ultra is cheaper on both runs (-7%, -8%) with the same steps, and this time the same must-say (56/56). Still a
   TIE by the rule (ranges overlap), and on the long work task with tools on it costs +6% to +8% (ticket 20,
   22-cave E2). Not applied.
3. Use `--live` for any new reply-style test: it is the session a person has. Old rows stay valid for comparison.
