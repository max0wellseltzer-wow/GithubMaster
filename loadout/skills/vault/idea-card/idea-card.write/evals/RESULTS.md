# idea-card-write (CARD.md target): eval results

Carried over on 2026-12-06 from skill-bet-card, which was merged into idea-card-write. The results below are
skill-bet-card's; these cases have not been re-run against idea-card-write yet.

Skill: `loadout/skills/vault/idea-card/idea-card.write/SKILL.md` (was `loadout/skills/forge/skill-bet/skill-bet.card/SKILL.md`)
Workspace: `scratch/skill-evals/skill-bet-card/` (gitignored)

## Cases (evals/<case>/, graders in graders/)

| case | input | what the skill should do |
|---|---|---|
| card-commit-format | commit-message format check, run on every commit | write a CARD with the six lines, a numeric dies-if test, and ask "Is this the target?" |
| card-stop-existing | bisect a failing test (bisect-breaker installed) | stop, run the duplicate check, say EXISTS; no card |
| card-vague-one-question | "make my code better" | ask one question with a best guess; no card yet |

## Iteration 1

| case | with skill | without skill | tokens with / without |
|---|---|---|---|
| card-commit-format | 4/4 | 0/4 | 54,087 / 73,347 |
| card-stop-existing | 4/4 | 3/4 | 117,667 / 52,033 |
| card-vague-one-question | 4/4 | 1/4 | 34,694 / 71,445 |
| **total** | **12/12 (100%)** | **4/12 (33%)** | mean 68,816 / 65,608 |

Without the skill, commit-format wrote a free-form CARD.md and a list of decisions, not the six labelled
lines. Vague-question built a whole skill and wrote `.claude/skills/improve-code/SKILL.md` instead of asking.
Stop-existing was the closest: it also said not to build, but without a dupe-check recommendation.

Verdict (`python3 -B loadout/skills/forge/skill-verdict/verdict.py .../iteration-1`):

    VERDICT: with_skill vs without_skill: TIE (p=0.250 > 0.05; at least 6 cases must part them for a verdict)

Three cases cannot reach p <= 0.05; this is the case count, not the skill.

## Changes

None to SKILL.md. All 3 with-skill runs passed every grader. No iteration 2.

## Notes

- Headless `claude -p` runs, `--disable-slash-commands` on both configs (no Agent subagents available here).
- In card-stop-existing the with-run's outputs folder contains bisect-breaker/SKILL.md. That is the fixture
  input copied in by the scaffold script, not something the run wrote.
- The commit-format with-run chose a git commit-msg hook over a skill, arguing a skill cannot run on every
  commit. That is a sound reading of the card's `runs:` line, though it wasn't graded.
- Grading was by hand with evidence in grading.json. Not an independent grader.
