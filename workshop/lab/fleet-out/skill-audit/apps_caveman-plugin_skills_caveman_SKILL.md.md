# Audit: `apps/caveman-plugin/skills/caveman/SKILL.md`

**Verdict:** Mostly yes. The rules, the priority order and the switches match the description, and every switch it names has a skill folder. The defects are small: the description says more than the hook code does, two trigger lists don't match, and the "off" rules are listed three different ways.

## Scores

| Criterion | Score | Why |
|---|---|---|
| Description matches body | 4/5 | The body gives the style, the steps rule and the off switches it promises (SKILL.md:11, :32-34, :65). But "every session start" and the "be brief" / "less tokens" triggers are not what the hooks do (defects 1 and 2). |
| Steps a model can follow | 4/5 | 12 rules that can each be checked, plus a priority order (SKILL.md:15-21). Some references are vague: "Concise output style" has no path, and the preset is quoted wrongly (defects 4 and 5). |
| Named files exist | 5/5 | All exist: `.claude/preset.md`, `skills/{off,steps,explain,status}/SKILL.md`, `hooks/hooks.json`, `hooks/cave.py`, and `caveman@githubmaster` (marketplace.json:2, :19). The "Concise output style" names no file, so I could not check it: NOT CHECKED. |
| No step contradicts another | 3/5 | Three different lists say what still holds when it is off (defect 3). Rule 5 drops recaps, yet line 24 lets a lower-ranked preset add an end recap (defect 6). |

## Defects

1. **SKILL.md:5-6**: "hooks load it at every session start" is wrong. On a resume the hook gives only a one-line note, and when the session is off it gives `OFF_START` (cave.py:113). It also reloads the rules after `/clear` and compaction (hooks.json:2).
   **Fix:** "The plugin's hooks load it at startup, /clear and compaction (a resume gets a one-line reminder)."

2. **SKILL.md:5**: The triggers "be brief" and "less tokens" never switch the session state back on. The `ON` pattern only matches `/caveman`, `/caveman:caveman` and "caveman on" (cave.py:36). So after `/caveman:off`, saying "be brief" loads the skill text, but the hooks still treat the session as off: no reminder (cave.py:124), and `OFF_START` at the next start or compaction (cave.py:113).
   **Fix:** add `\bbe brief\b|\bless tokens\b` to `ON` at cave.py:36, or drop both phrases from the description.

3. **SKILL.md:65 against off/SKILL.md:12-15 and cave.py:57**: Three different lists of what still holds when it is off:
   - SKILL.md:65 says rules 1-4 and 6-8.
   - off/SKILL.md lists 1, 2, 3, 4, part of 6, and 8. It leaves out rule 7 (bash blocks).
   - `OFF_START` names only steps, exact words and checked claims.

   SKILL.md:65 also drops rules 10-12, which are Max's own rules (dated "Max, 2026-11-30"). They rank second at SKILL.md:19, above this skill, so turning the skill off should not drop them.
   **Fix:** use one list ("rules 1-4, 6-8, 10-12") in all three places, and add rule 7 to off/SKILL.md.

4. **SKILL.md:24**: The preset is quoted as "End: three lines (RESULT / FILES / OPEN)". The real line is `End: RESULT / FILES / OPEN.` (.claude/preset.md:10). It says nothing about "three lines". SKILL.md:25 also limits it to replies that changed files, and the preset does not.
   **Fix:** quote preset.md:10 word for word, and state the narrowing as this skill's own choice.

5. **SKILL.md:21, :24**: "the Concise output style" and its "no closing recap" have no file path, so the model cannot look them up. NOT CHECKED.
   **Fix:** give the path to the output style file.

6. **SKILL.md:15 against :24-25 and :39**: Line 15 says "A lower rule never overrides a higher one". Rule 5 (this skill, rank 3) drops recaps, but line 24 lets the preset (rank 4) add an end block that recaps the result.
   **Fix:** add to line 24: "RESULT/FILES/OPEN is not a recap under rule 5."

7. **SKILL.md:6 and :65**: The off phrases leave out "talk normally". The hook accepts it (cave.py:35) and so does off/SKILL.md:5. The `GHM_CAVE=off` switch (cave.py:83) is not mentioned anywhere in the skill.
   **Fix:** add "talk normally" to both places, and add a table row for `GHM_CAVE=off`.

8. **SKILL.md:48 against cave.py:43** (hook, not the skill itself): Any "why is/did…" prompt adds the explain line. That pushes simple one-fact questions toward long answers, against rule 11.
   **Fix:** narrow the `why` part of the `EXPLAIN` pattern, or accept it and say so in rule 11.

## Not checked

- I did not run the selftest (`cave.py --selftest`). The claim that it passes is NOT CHECKED.
- The Concise output style text: NOT CHECKED.
- I read only lines 1-357 of marketplace.json's 951. That was enough to confirm `caveman@githubmaster` (lines 2 and 19).
