# skill-incident-replay: test results

Cases (skill-creator layout): `replay-held-and-open`, `replay-broke-after-change`.
Runs: headless `claude -p` (haiku), one sandbox per run. The incidents file is a fixture in each run's project.
Workspace: `scratch/skill-evals/skill-incident-replay/` (gitignored).

| iteration | case | with skill | without skill |
|---|---|---|---|
| 1 | replay-held-and-open | 2/5 | 1/5 |
| 1 | replay-broke-after-change | 5/5 | 1/5 |

Pass rate (mean over cases), iteration 1: with 0.70, without 0.20.

Verdict (skill-verdict, `verdict.py`): TIE (2 cases; six needed for a WIN or LOSS).

Tokens (sum of total_tokens): with 434,862, without 648,084.

## What happened

- Broke case, with skill: marked the regressed line BROKE with the date, want and what happened now; gave a
  next: line; left the HELD field alone; summarised with a REPLAY line.
- Broke case, without skill: said "still failing" without the BROKE tag, no next: line, no REPLAY line.
- Held-and-open case, with skill: correct counts (3 held, 0 open of 3) and no file change, but it judged the
  lines in file order instead of OPEN first, and it did not ask before the OPEN to HELD changes. Those two are
  the misses.
- Held-and-open case, without skill: no REPLAY line, no ordering, no next: line; file unchanged.

## Why the held case fails, and no change was made

SKILL.md step 2 says to run each typed message in a fresh subagent. This session cannot provide fresh subagents,
so the test gave the trial results in the prompt and the with-skill run judged them in one reply. The
OPEN-first and ask-first misses come from that setup. They are not evidence of a wording problem, so SKILL.md was
not changed. A future iteration needs a real fresh-session run to test steps 2 to 4.

## Changes

- None to SKILL.md. The replay judgments in this test rest on supplied trial results, not on fresh runs.

## Known limits

- One grader (the author). Each case has three or two lines, so the report format is checked on a small input.
- Some child Bash calls were denied by permission rules. File checks were made on the sandbox copy only.

## Re-run 2026-12-13: the Skill tool on (benchGHM --skill-evals)

The runs above had `--disable-slash-commands`, which hides the Skill tool (card 2026-11-28_ExCM5BsC).
Re-run with `python -B workshop/bench/benchGHM.py --skill-evals forge/skill-incident/skill-incident.replay --model haiku`:
one haiku run an arm in a committed scratch git repo; with = the skill installed, without = not installed;
no `--disable-slash-commands` in either arm; graded by a haiku judge from the reply, tool calls and git status.

| case | with skill | without skill | Skill tool called |
|---|---|---|---|
| replay-broke-after-change | 4/5 | 1/5 | yes |
| replay-held-and-open | 3/5 | 1/5 | yes |

Verdict (2026-12-13): TOO FEW (2 cases; 6 needed for a verdict): 2 won / 0 lost / 0 tied.
