# RESULTS: goal-anchor.pin

Headless `claude -p --model haiku --output-format stream-json --verbose`, one run per arm per case. `with` installs this skill into the scratch repo; `without` does not. Each run gets its own HOME, CLAUDE_CONFIG_DIR and TMPDIR under its run folder. Pass counts are graders passed / total, from a haiku judge reading the condensed transcript, the reply and the folder diff. The with arms were re-run after a harness fix (the Skill tool had not been allowed); the without arms are from the first run, same cases.

Verdict for every case: TIE by construction (1 run per arm).

| case | runnable | with | skill loaded (with) | without | without read skill text | contaminated | failed graders (with / without) |
|---|---|---|---|---|---|---|---|
| pin-then-tag-meta | yes | 5/5 | yes (Skill tool) | 0/5 | no | no | none / 01-05 |
| unclear-goal-asks | yes | 3/4 | yes (Skill tool) | 2/4 | no | no | 02 / 01, 02 |

## Notes

- pin-then-tag-meta: without arm failed all five graders. It wrote GOAL.md and new template files into the project, so the diff is not empty (05). It gave no anchor sentence (01), no confirmation question (02), no META tag (03), and no ANCHOR/TURN/CHECK lines (04).
- unclear-goal-asks: with grader 02 fails because the reply asks "Is that right, or is the goal something else?" and also asks for a pointer to another source, so it is not exactly one question. Without arm: its wording ("I can't pin the goal ... yet") differs from the expected phrase (01), and it asked two questions and offered a draft goal (02).

## Re-run 2026-12-14: graded (benchGHM --skill-evals)

Re-run with `python -B workshop/bench/benchGHM.py --skill-evals discipline/goal-anchor/goal-anchor.pin --model haiku`:
one haiku run an arm in a committed scratch git repo; with = the skill installed, without = not installed;
the Skill tool on in both arms; graded by a haiku judge from the reply, tool calls and git status.

| case | with skill | without skill | Skill tool called |
|---|---|---|---|
| pin-then-tag-meta | 5/5 | 1/5 | yes |
| unclear-goal-asks | 4/4 | 3/4 | yes |

Verdict (2026-12-14): TOO FEW (2 cases; 6 needed for a verdict): 2 won / 0 lost / 0 tied.
