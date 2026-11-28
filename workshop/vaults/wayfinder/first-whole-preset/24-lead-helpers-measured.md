type: experiment
status: claimed by session_012R3CnZ (2026-11-28)
blocked-by: none

## Question

Does lead-helpers cost less than bare on work across several folders, every run right, with its helpers' cost counted?

Why now: `loadout/presets/use/lead-helpers.json` sits in use/ with no `measured`. Max, 2026-11-28: "measure it
please do a good job this is important work". The only figure so far is one run each, Nov 24 (TESTS.md [helper]):
lead $0.060 + helper ~$0.022 vs $0.206 alone, and the helper's cost was counted by hand, outside the lead's row.

## Written before any run (rule-floor, rule-win)

- Sheet: `read-task/wide-exam.toml` (four changes in four big files in four folders, graded by hidden tests the
  session never sees). Model: sonnet, as the contest round and the Nov 24 helper test.
- Arms: bare, lead-helpers, lean-long (the use/ preset for a session with a person in it). 3 runs each, more if a
  result is close.
- Cost = the lead's list cost + its helpers' (`helpers_usd`, new in benchGHM 2026-11-28: the transcripts a run's
  helpers leave, billed by budget.bill). A helper's cost is never left out again.
- Floor for lead-helpers: every run RIGHT, and every run starts at least one helper. A run that starts none did not
  test the preset (the contest's race-helper "started no helper"), and is reported as such.
- RECEIPT only when every bare run costs more than every lead-helpers run. Anything less is "no receipt".
- Rounds: only today's rows (cloud, this repo as of commit with helpers_usd) are compared; the sheet's Nov 24 rows
  are another round and are not pooled.
- Outcome: RECEIPT -> its numbers go in `measured`. No receipt -> lead-helpers moves to experiments/ with the
  numbers, and README's preset table loses its row (Max's yes first).

## Results

### Round 0, 2026-11-28 18:00-18:19: VOID (the grade was broken)

9 runs (bare 3, lead-helpers 3, lean-long 3), all WRONG, $0.29-$0.55 each. Not a result: hidden_test_wide.py read
`loadout/presets/*.json`, and presets have lived in use/ and experiments/ since 2026-11-27, so it found none and
failed every session whatever it did. `--keep` would have said so before the round was paid for (it also found the
reference patch no longer applied). Fixed: the test reads rglob; the reference was redone on today's repo; the sheet
names it, so `--keep` checks it; KEEP OK. The same stale glob was in 5 answer keys of 3 long-task sheets: fixed.
What round 0 still shows, since it does not depend on the grade: lead-helpers started no helper in any of its 3
runs (helpers_usd absent; no fractal_helper.py call). The preset's steps reached the session (its SessionStart
output holds them; the card index builds in 0.3 s), and sonnet did the work itself.

### Round 1

TODO.
