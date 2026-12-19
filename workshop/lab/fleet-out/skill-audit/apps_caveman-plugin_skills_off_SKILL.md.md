# Audit: `apps/caveman-plugin/skills/off/SKILL.md`

**Verdict:** Mostly yes. The skill turns caveman off and switches to normal prose, which is what its description says. The hook really does record "off" for every trigger phrase the description lists. Three things need fixing: line 17 claims the switch is recorded even when it may not be, the list of rules that still apply leaves one out, and lines 12–15 don't fully match the other places that describe the off state.

## Files read
- `apps/caveman-plugin/skills/off/SKILL.md` (the skill)
- `apps/caveman-plugin/skills/caveman/SKILL.md`: the skill behind `/caveman:caveman`, which `off/SKILL.md:18` names
- `apps/caveman-plugin/hooks/hooks.json` and `apps/caveman-plugin/hooks/cave.py`: "the prompt hook" named at `off/SKILL.md:17`
- `apps/caveman-plugin/.claude-plugin/plugin.json`: confirms the `caveman` name, so the skill is invoked as `/caveman:off` (`plugin.json:2`)

## Scores

| Criterion | Score | Why |
|---|---|---|
| Description matches body | 5 | The description promises normal, clear prose (`off/SKILL.md:4`) and the body delivers it (`:10`). The four triggers in the description (`:4-5`) all match the hook's `OFF` regex (`cave.py:35`), and the selftest covers each one (`cave.py:151-154`). |
| Steps a model can follow | 4 | The steps are clear and short. But line 17 tells the model to take the hook's recording on trust, and there are paths where nothing gets recorded (defect 1). |
| Named files exist | 5 | The prompt hook is wired at `hooks.json:15-24` to `cave.py --prompt`. `/caveman:caveman` exists at `skills/caveman/SKILL.md:2`. |
| No step contradicts another | 4 | The list of rules that still hold differs from `caveman/SKILL.md:65` and from the hook's off line at `cave.py:57` (defects 2 and 3). |

## Defects

1. **`off/SKILL.md:17`: the skill states without condition that the hook "has already recorded 'off'".** That is only true when the prompt matched `OFF` (`cave.py:35`) and the write succeeded. It can fail in three ways:
   - The model can pick the skill on its own from a prompt the regex misses, such as "turn caveman off".
   - A failed write is silently ignored (`cave.py:96-97`, `except OSError: pass`).
   - `set_mode` is only called inside the `if OFF.search(prompt)` branch (`cave.py:116-117`).
   
   In any of these cases the reminder keeps coming (`cave.py:124-125`) while the skill says it won't.
   **Fix:** Reword line 17 to: "If the prompt hook saw this switch (`/caveman:off`, "stop caveman", "normal mode", "talk normally"), it recorded 'off' and no reminder follows. If a `caveman on …` reminder still arrives, ignore it for this session." You could also widen `OFF` to match `\bcaveman off\b` and `\bturn (off|caveman off)\b`.

2. **`off/SKILL.md:13-15` leaves out rule 7.** `caveman/SKILL.md:65` says that when off, "rules 1-4 and 6-8 still hold". The off skill lists rules 1 (answer first), 4 (claim only what you checked), 3 (exact words), 2 (steps), 6 (exact code and paths) and 8 (ask before saving). Rule 7 is missing: "Commands Max runs go in their own ```bash block, one command per block" (`caveman/SKILL.md:42`).
   **Fix:** Add a bullet: "- Commands Max runs: their own ```bash block, one command per block." Or, if rule 7 is meant to lapse when off, change `caveman/SKILL.md:65` to "rules 1-4, 6 and 8".

3. **`off/SKILL.md:12-15` and `cave.py:57` give different lists of what still holds.** At a session start while off, the model only sees `OFF_START`: "Steps, exact words and checked claims still hold." It drops "answer first", exact code/paths/errors, and ask-before-saving. So after `/clear` or compaction, the model gets a shorter list than this skill gives.
   **Fix:** Make `OFF_START` say: "caveman off in this session (/caveman:caveman turns it on). Still hold: answer first, steps under 👉 YOUR TURN, exact words, checked claims, exact code/paths/errors, ask before saving."

4. **`off/SKILL.md:14` leaves out rule 10 (no empty `👉 YOUR TURN`, `caveman/SKILL.md:45-46`).** With only line 14 to go on, a model in off mode may print an empty YOUR TURN heading. That is a failure Max has already complained about (`caveman/SKILL.md:45-46`).
   **Fix:** Append to line 14: "No `👉 YOUR TURN` when Max has nothing to do."

5. **`off/SKILL.md:17` leaves out the lines that still arrive.** "No reminder comes" is true for `REMIND`. But the steps and explain lines are still injected when off (`cave.py:126-129`, with the comment at `:127`), and both say "caveman; beats every short style". A model in off mode may read those as caveman being on again.
   **Fix:** Add: "The steps and explain lines may still arrive. They are Max's rules, not caveman's, so follow them in normal prose."

6. **The trigger lists elsewhere are shorter than this skill's.** `caveman/SKILL.md:5-6` (description) and `:65` (switch table) list "/caveman:off", "stop caveman" and "normal mode", but not "talk normally". The hook accepts "talk normally" (`cave.py:35`), and so does this skill (`off/SKILL.md:5`).
   **Fix:** Add "talk normally" to `caveman/SKILL.md:6` and to `:65`.

## Not checked
- Whether `/clear` or compaction keeps the same `session_id`. If not, the stored "off" is lost even though line 10 says "for the rest of this session".
- Whether Claude Code passes the literal text `/caveman:off` to `UserPromptSubmit` when a slash command is typed. The `^\s*/caveman:off` regex depends on that.
- The other skills (`steps`, `explain`, `status`), because `off/SKILL.md` doesn't name them.
- Whether `cave.py --selftest` currently passes. I could only read files, not run commands.
