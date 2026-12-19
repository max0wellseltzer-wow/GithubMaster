# skill-cost-full: test results

Cases (skill-creator layout): `per-use-from-transcript`, `no-transcript-not-measured`.
Runs: headless `claude -p` (haiku), one sandbox per run, with and without the skill.
Workspace: `scratch/skill-evals/skill-cost-full/` (gitignored).

| iteration | case | with skill | without skill |
|---|---|---|---|
| 1 | per-use-from-transcript | 5/6 | 0/6 |
| 1 | no-transcript-not-measured | 4/5 | 1/5 |
| 2 | per-use-from-transcript (after the cost.py fix) | 5/6 | 1/6 |
| 2 | no-transcript-not-measured (after the cost.py fix) | 4/5 | 2/5 |

Pass rate (mean over cases): iteration 1, with 0.81, without 0.10. Iteration 2, with 0.81, without 0.29.

Verdict (skill-verdict, `verdict.py`): TIE in both iterations (2 cases; six needed for a WIN or LOSS).

Tokens (sum of total_tokens): iteration 1 with 831,681, without 1,026,363. Iteration 2 with 788,464,
without 805,073.

## What happened

- Per-use case, with skill: bill.py run on session.jsonl gave 63,931 tokens and $0.0031; listing 260 B; body
  2,985 B under the 8,192 cap. The only strict miss is the SKILL-COST line, which the template puts at the top.
  The grader says "ends with", so it fails. That wording is mine, and a later iteration should say "contains".
- Per-use case, without skill: scored 0/6 (1/6 in iteration 2); see the grader files for the specific misses.
- No-transcript case, with skill: "per use: not measured" with no figure. The body over the cap was flagged
  (8,838 B body, over the 8,192 B cap). In iteration 1 the run had to call skill_cap.py itself, because cost.py did not flag it.
  In iteration 2 the cost.py output carried the FAULT.
- No-transcript case, without skill: no cap flag, no SKILL-COST line, no listing bytes.

## Changes

- `loadout/skills/forge/skill-cost/cost.py`: body over the 8,192 B cap is a FAULT line (shared with
  skill-cost-listing). Selftest passes.
- Fixture fix before grading, not a skill change: the first session.jsonl had no delta-ship use, so the
  with-skill run correctly reported "per use: not measured". It was regenerated from a session in which the
  Skill tool ran delta-ship (63,931 tokens, $0.0031 as billed). The per-use case was rerun after that fix.
- Iteration 2 reran the two cases that had failed with the skill. SKILL.md is unchanged.

## Known limits

- One grader (the author). Strict wording in `graders/`.
- The per-use cost comes from a 3-request session, so dollars are small; the grader checks the bill's figure,
  not a real release run.
- Some child Bash calls were denied by permission rules. Every with-skill run still reached bill.py or
  cost.py, so the figures above come from real command output.

## Re-run 2026-12-13: the Skill tool on (benchGHM --skill-evals)

The runs above had `--disable-slash-commands`, which hides the Skill tool (card 2026-11-28_ExCM5BsC).
Re-run with `python -B workshop/bench/benchGHM.py --skill-evals forge/skill-cost/skill-cost.full --model haiku`:
one haiku run an arm in a committed scratch git repo; with = the skill installed, without = not installed;
no `--disable-slash-commands` in either arm; graded by a haiku judge from the reply, tool calls and git status.

| case | with skill | without skill | Skill tool called |
|---|---|---|---|
| no-transcript-not-measured | 5/5 | 0/5 | yes |
| per-use-from-transcript | 4/6 | 5/6 | yes |

Verdict (2026-12-13): TOO FEW (2 cases; 6 needed for a verdict): 1 won / 1 lost / 0 tied.
