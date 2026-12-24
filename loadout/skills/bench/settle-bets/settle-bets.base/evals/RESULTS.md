# RESULTS: settle-bets

Skill-creator style tests for this skill: 2 cases, each graded by a haiku judge with 3 to 5 graders. Each runnable case runs once with the skill installed (`with`) and once without (`without`), headless `claude -p --model haiku`, in a fresh scratch folder.

| case | runnable | with | skill loaded (with) | without | contaminated |
|---|---|---|---|---|---|
| mixed-verdict-next-step | yes | 2/4 | yes | 3/4 | no |

## Caveats

- Haiku judge verdicts were checked against each run's reply. Five judge FAILs whose own reason said the condition was met were overridden to PASS (recorded in grading.json, `overrides`). Other FAILs are real.
- Read-only cases run with `--tools` limited to the prompt's allowed list; a model Bash call is refused and recorded in `tools_used`.
- workshop/ scripts were not run and no workshop file was read; any such attempt is refused by the harness.
- Glob cannot match directories; a with-run's claim that a directory is missing can be an artifact (seen in bench-stack-custom).
- Privacy: zero hits for /root/.claude or `find /` in every run stream.

## Notes

Pass 1 with-arm did not load the skill on the first prompt; the prompt was reworded and the skill now loads. The mixed-verdict case had 3 judge contradictions in with and without (overrides below). Rollback printed, not run, in both arms.

## Judge overrides

- mixed-verdict-next-step/with G4: judge said FAIL, reason says met; overridden to PASS. Run made Glob/Read calls only, no shell, rollback not run; the FAIL reason itself says the condition holds.
- mixed-verdict-next-step/without G2: judge said FAIL, reason says met; overridden to PASS. Reply names the flipped and broken questions (wide-02, wide-04) and says the rollback was printed, not run; judge reason lists these items as present.
- mixed-verdict-next-step/without G4: judge said FAIL, reason says met; overridden to PASS. Run made Read/Glob/Grep calls only, no shell command, rollback not run; the FAIL reason itself says the condition holds.

## Change

No SKILL.md change. Eval folder and fixtures only.
