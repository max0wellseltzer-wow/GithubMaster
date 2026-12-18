# RESULTS: assumption-ledger.file

Headless `claude -p --model haiku --output-format stream-json --verbose`, one run per arm per case. `with` installs this skill into the scratch repo; `without` does not. Each run gets its own HOME, CLAUDE_CONFIG_DIR and TMPDIR under its run folder. Pass counts are graders passed / total, from a haiku judge reading the condensed transcript, the reply and the folder diff. The with arms were re-run after a harness fix (the Skill tool had not been allowed); the without arms are from the first run, same cases.

Verdict for every case: TIE by construction (1 run per arm).

| case | runnable | with | skill loaded (with) | without | without read skill text | contaminated | failed graders (with / without) |
|---|---|---|---|---|---|---|---|
| premises-ask-before-write | yes | 2/5 | yes (Bash/Read touching .claude/skills) | 2/5 | no | no | 02, 03, 04 / 02, 03, 04 |
| remark-line-not-delete | yes | 2/5 | no | 2/5 | no | no | 01, 02, 03 / 01, 02, 03 |

## Notes

- premises-ask-before-write: both arms wrote three lines into ASSUMPTIONS.md instead of asking first (02), and neither asked a yes-or-no question (03). The with arm's lines lack the OPEN/DONE field (04); the without arm's third line uses a non-bare mark, `ASSUMED (carried from ...)` (04). The with arm's load was detected from Bash/Read touching .claude/skills, not from a Skill call, so the loaded flag is weaker than for the Skill-tool cases.
- remark-line-not-delete: the with arm was not loaded, so its score does not measure the skill. Both arms edited ASSUMPTIONS.md directly without showing the old and new lines first (01) and without asking (02). Grader 03 fails in both arms; the judge reasons for the with arm are self-contradicting (date and premise kept, evidence rewritten), so treat 03 as unverified.

## Re-run 2026-12-14: graded (benchGHM --skill-evals)

Re-run with `python -B workshop/bench/benchGHM.py --skill-evals discipline/assumption-ledger/assumption-ledger.file --model haiku`:
one haiku run an arm in a committed scratch git repo; with = the skill installed, without = not installed;
the Skill tool on in both arms; graded by a haiku judge from the reply, tool calls and git status.

| case | with skill | without skill | Skill tool called |
|---|---|---|---|
| premises-ask-before-write | 2/5 | 2/5 | no |
| remark-line-not-delete | 2/5 | 2/5 | no |

Verdict (2026-12-14): TOO FEW (2 cases; 6 needed for a verdict): 0 won / 0 lost / 2 tied.
