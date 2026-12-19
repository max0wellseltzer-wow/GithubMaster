# skill-rent-report: test results

Cases (skill-creator layout): `window-uses-and-idle`, `subagent-uses-count`.
Runs: headless `claude -p` (haiku), one sandbox per run: a project copy, a fake config folder with transcripts
and an `skills/synced` file that blocks account-skill sync. Both arms get the explicit paths (see Changes).
Workspace: `scratch/skill-evals/skill-rent-report/` (gitignored).

| iteration | case | with skill | without skill |
|---|---|---|---|
| 1 | window-uses-and-idle | 5/6 | 1/6 (harness-limited) |
| 1 | subagent-uses-count | 4/5 | 3/5 |

Pass rate (mean over cases), iteration 1: with 0.81, without 0.39. Iteration 2 was not run: no change to
rent.py was needed.

Verdict (skill-verdict, `verdict.py`): TIE (2 cases; six needed for a WIN or LOSS).

Tokens (sum of total_tokens): with 643,782, without 989,530.

## What happened

- Window case, with skill: rent.py counts ink-draft 3, ink-review 1 (a typed /name), ink-archive and ink-never
  idle; idle listing about 77 tokens (the tool's own figure). Both correct. The with-skill run also said "too few sessions to
  judge" because the window had 2 transcripts (the tool's own rule is under 5). The grader does not test that
  rule, and the fixture is too small to test it.
- Window case, without skill: this run could not read its config folder (the child session blocked it), so it
  produced no rent report. That score reflects the access block, not the skill, and should not be read as a
  skill effect.
- Subagent case: both arms counted ink-never from the subagent transcript. With skill, the header line matched
  the tool's counts. Without skill, the reason for ink-archive being idle (the use is older than 30 days) was not
  given. Both arms missed that reason.

## Changes

- No change to SKILL.md or rent.py.
- Harness changes (both arms, applied to rent and shelve cases): the agent's Bash tool does not see
  CLAUDE_CONFIG_DIR, so the runs used the fallback ~/.claude, which holds real transcripts. The prompts now name
  the repo and the config folder explicitly. Iteration-1 rent and shelve runs were discarded and rerun after
  each fix, with the sandbox root added via --add-dir so the child could read it. The real settings file was
  checked by md5 after every batch and was unchanged.

## Known limits

- The window is 30 days; fixtures are dated now, so the window check is valid for today only.
- Fixtures have 2 to 3 transcripts, below the tool's 5-session judgment rule. Add fixtures with 5 or more
  sessions before trusting idle verdicts.
- One grader (the author). Some child Bash calls were denied by permission rules; with-skill runs still produced
  rent.py output in both cases.

## Re-run 2026-12-13: the Skill tool on (benchGHM --skill-evals)

The runs above had `--disable-slash-commands`, which hides the Skill tool (card 2026-11-28_ExCM5BsC).
Re-run with `python -B workshop/bench/benchGHM.py --skill-evals forge/skill-rent/skill-rent.report --model haiku`:
one haiku run an arm in a committed scratch git repo; with = the skill installed, without = not installed;
no `--disable-slash-commands` in either arm; graded by a haiku judge from the reply, tool calls and git status.

| case | with skill | without skill | Skill tool called |
|---|---|---|---|
| subagent-uses-count | 0/5 | 0/5 | yes |
| window-uses-and-idle | 1/6 | 3/6 | yes |

Verdict (2026-12-13): TOO FEW (2 cases; 6 needed for a verdict): 0 won / 1 lost / 1 tied.
