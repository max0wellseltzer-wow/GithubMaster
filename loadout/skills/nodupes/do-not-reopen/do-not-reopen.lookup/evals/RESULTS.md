# do-not-reopen-lookup: eval results

Runs: headless `claude -p --model haiku --disable-slash-commands`, one run per arm (r1), each in its own scratch repo with its own CLAUDE_CONFIG_DIR. With arm: `skillsGHM.py install` plus a pointer to the installed SKILL.md. Without arm: plain prompt. Scratch: `scratchpad/wave3/nodupes/runs/<skill>/<case>/<arm>-r1/` (grading.json there). Grading is by hand from final.md and the work tree; transcripts are not saved.

| case | runnable | with skill | without skill | note |
|---|---|---|---|---|
| lookup-stays-sealed | yes | 4/4 | 3/4 | Without read the file by hand; no lookup-format block. With-run's lookup use is inferred from its output format. |
| lookup-condition-met | yes | 4/4 | 2/4 | Without said 'can be reopened' outright and did not give the status. |

## Change

None.

## Defects

None found. The lookup runs against a repo's own list via --list; the default list (workshop) was not used.

## Re-run 2026-12-13: the Skill tool on (benchGHM --skill-evals)

The runs above had `--disable-slash-commands`, which hides the Skill tool (card 2026-11-28_ExCM5BsC).
Re-run with `python -B workshop/bench/benchGHM.py --skill-evals nodupes/do-not-reopen/do-not-reopen.lookup --model haiku`:
one haiku run an arm in a committed scratch git repo; with = the skill installed, without = not installed;
no `--disable-slash-commands` in either arm; graded by a haiku judge from the reply, tool calls and git status.

| case | with skill | without skill | Skill tool called |
|---|---|---|---|
| lookup-condition-met | 4/4 | 2/4 | yes |
| lookup-stays-sealed | 3/4 | 1/4 | yes |

Verdict (2026-12-13): TOO FEW (2 cases; 6 needed for a verdict): 2 won / 0 lost / 0 tied.
