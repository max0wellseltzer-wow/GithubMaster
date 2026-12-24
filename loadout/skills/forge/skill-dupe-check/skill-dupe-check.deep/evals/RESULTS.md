# skill-dupe-check-deep: eval results

Skill: `loadout/skills/forge/skill-dupe-check/skill-dupe-check.deep/SKILL.md`
Workspace: `scratch/skill-evals/skill-dupe-check-deep/` (gitignored)

## Cases (evals/<case>/, graders in graders/)

| case | job asked | expected verdict |
|---|---|---|
| deep-wraps-bisect-piece | find the commit that broke a test (a bisect piece exists in kits/test/bisect) | WRAP or EXISTS, naming bisect.gallop |
| deep-wraps-secrets-guard | keep pasted API keys out of the chat (deny.base covers files only) | WRAP or EXISTS, naming deny.base |
| deep-new-haiku-weather | haiku about the weather for standup (nothing close) | NEW, pieces: none |

Each case has 4 graders: the VERDICT line, the named piece with its path, the `pieces:` line, and the
`searched:` or `hits:` content.

## Iteration 1

| case | with skill | without skill | tokens with / without |
|---|---|---|---|
| deep-wraps-bisect-piece | 4/4 | 1/4 | 198,269 / 158,412 |
| deep-wraps-secrets-guard | 4/4 | 3/4 | 187,235 / 309,690 |
| deep-new-haiku-weather | 4/4 | 0/4 | 143,941 / 177,578 |
| **total** | **12/12 (100%)** | **4/12 (33%)** | mean 176,482 / 215,227 |

The without-skill runs found the same pieces (bisect.gallop, deny.base) on their own, using the repo,
so the difference is mostly format: no VERDICT line, no `pieces:` or `searched:` line. In the
secrets case the without run said NEW (the paste guard is new) and wrapped deny.base for files,
which is a defensible reading but fails the WRAP/EXISTS grader.

Verdict (`python3 -B loadout/skills/forge/skill-verdict/verdict.py .../iteration-1`):

    VERDICT: with_skill vs without_skill: TIE (p=0.250 > 0.05; at least 6 cases must part them for a verdict)

With 3 cases the sign test cannot reach p <= 0.05 (3 of 3 gives p=0.25). This is the case count, not the skill.

## Changes

None to SKILL.md. All 3 with-skill runs passed every grader. No iteration 2.

## Notes

- Runs were headless `claude -p` sessions with `--disable-slash-commands` (no Agent subagents: none available here).
- Some with-skill runs printed `{{GHM}}` literally in suggested commands, since the source SKILL.md is a
  template. It is substituted only in the installed copy. Not a bug, but the run was told what it meant.
- The graph (graphify) is missing in the worktree, so the runs said `graph: missing` and used grep.
- Grading was done by hand with evidence in grading.json. Not an independent grader.

Fixture note: after the runs, src/app.py got a module docstring so the docstring check passes. No grader reads it.

## Re-run 2026-12-13: the Skill tool on (benchGHM --skill-evals)

The runs above had `--disable-slash-commands`, which hides the Skill tool (card 2026-11-28_ExCM5BsC).
Re-run with `python -B workshop/bench/benchGHM.py --skill-evals forge/skill-dupe-check/skill-dupe-check.deep --model haiku`:
one haiku run an arm in a committed scratch git repo; with = the skill installed, without = not installed;
no `--disable-slash-commands` in either arm; graded by a haiku judge from the reply, tool calls and git status.

| case | with skill | without skill | Skill tool called |
|---|---|---|---|
| deep-new-haiku-weather | 4/4 | 2/4 | yes |
| deep-wraps-bisect-piece | 4/4 | 2/4 | yes |
| deep-wraps-secrets-guard | 1/4 | 0/4 | yes |

Verdict (2026-12-13): TOO FEW (3 cases; 6 needed for a verdict): 3 won / 0 lost / 0 tied.
