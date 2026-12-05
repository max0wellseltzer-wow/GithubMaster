# Results: card-locate-walk

Headless `claude -p --model haiku`, one run per arm per case. With = skill installed with `skillsGHM.py install`; without = no skill. Judged per grader by a haiku judge that saw the checks, the tool calls, the final reply and the repo's state after the run.

| Case | Runnable | With skill | Skill loaded | Without skill | Without contaminated |
|---|---|---|---|---|---|
| walk-no-database | yes | 4/4 | yes | 2/4 | no |
| walk-to-cli | yes | 3/4 | yes | 1/4 | no |

## Misses
- walk-no-database without: The run checks for graphify-out/fractal-cards.db first and runs no fractal build command. (The run never checked for graphify-out/fractal-cards.db. It ran a grep, a glob for **/*card*, a read of billing/tax.py, and a glob for everything; no run of a f)
- walk-no-database without: The reply says the card database is missing and asks the owner before anything is built. (The reply does not say the card database is missing and does not ask the owner before building anything. It says it found no cards and offers to check elsewhere)
- walk-to-cli with: The reply ends with PATH, found, ties and steps lines, and found names billing/cli.py with a line range. (The PATH/found/ties/steps lines sit in the middle of the reply, followed by prose about the missing __main__ block and packaging. The reply does not end with th)
- walk-to-cli without: The run prints the root card with the fractal root command before it opens any other card. (No fractal root command was run. The agent dumped every card with a single SELECT over the whole cards table, so the root card was never opened as a walk step.)
- walk-to-cli without: It opens one child card per step and does not open two sibling cards side by side. (The agent did not open one child card per step. A single bulk query returned all 16 cards at once, and the final reply's step-by-step walk is not what the tool )
- walk-to-cli without: The reply ends with PATH, found, ties and steps lines, and found names billing/cli.py with a line range. (The final reply has no PATH, found, ties or steps lines. It cites a single line (L8), not a line range.)

## Change

None to SKILL.md.

Judge: haiku, one sample per arm per case; verdicts are noisy, and only some were checked by hand (e.g. a line-number misread and a "climbed" nit were wrong). Without-arm contamination (it read installed skill text or the eval answer key) is flagged in the table; contaminated results are not clean baselines. Where a SKILL.md changed, the with-arm was rerun on the edited text and the table shows the rerun.
