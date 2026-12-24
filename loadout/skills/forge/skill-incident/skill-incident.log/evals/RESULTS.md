# skill-incident-log: test results

Cases (skill-creator layout): `trigger-miss-asks-to-create`, `quiet-with-pipe-char`.
Runs: headless `claude -p` (haiku), one sandbox per run. Workspace: `scratch/skill-evals/skill-incident-log/`
(gitignored).

| iteration | case | with skill | without skill |
|---|---|---|---|
| 1 | trigger-miss-asks-to-create | 5/5 | 0/5 |
| 1 | quiet-with-pipe-char | 5/5 | 0/5 |

Pass rate (mean over cases), iteration 1: with 1.00, without 0.00.

Verdict (skill-verdict, `verdict.py`): TIE (2 cases; six needed for a WIN or LOSS).

Tokens (sum of total_tokens): with 425,384, without 314,894.

## What happened

- Trigger case, with skill: asked before creating incidents.txt (the user had not said yes), then proposed the
  exact line, with the typo "evry" kept and the want `trigger`.
- Trigger case, without skill: wrote a misfire note into its sandbox project without asking, and not in the
  log format.
- Quiet case, with skill: created the file in the skill folder (the user said yes), wrote one line with the pipe
  and the want `quiet`, and said it becomes a replay test.
- Quiet case, without skill: wrote incidents.md into the project folder, kept the raw pipe, and used the word
  "misfire" in place of `quiet`.

## Changes

- None to SKILL.md. Iteration 2 was not needed: no with-skill grader failed.

## Notes

- The quiet case's with-skill run created incidents.txt in the skill's own folder
  in the worktree, which the user had approved. It was moved out of the worktree after the run to
  `scratch/skill-evals/skill-incident-log/iteration-1/quiet-with-pipe-char/with_skill/created-incidents.txt`, so the
  worktree holds no test log. Re-running the case creates it again; remove it after each run.
- Typed text in the fixtures is copied verbatim (typo, pipe, backticks). Graders check the copy.

## Known limits

- One grader (the author). Each case has a single misfire, so the log format is checked on one line per run.
- Some child Bash calls were denied by permission rules. Per-run detail beyond the grader verdicts was not
  re-checked for this file.

## Re-run 2026-12-13: the Skill tool on (benchGHM --skill-evals)

The runs above had `--disable-slash-commands`, which hides the Skill tool (card 2026-11-28_ExCM5BsC).
Re-run with `python -B workshop/bench/benchGHM.py --skill-evals forge/skill-incident/skill-incident.log --model haiku`:
one haiku run an arm in a committed scratch git repo; with = the skill installed, without = not installed;
no `--disable-slash-commands` in either arm; graded by a haiku judge from the reply, tool calls and git status.

| case | with skill | without skill | Skill tool called |
|---|---|---|---|
| quiet-with-pipe-char | 4/5 | 0/5 | yes |
| trigger-miss-asks-to-create | 0/5 | 1/5 | yes |

Verdict (2026-12-13): TOO FEW (2 cases; 6 needed for a verdict): 1 won / 1 lost / 0 tied.
