# Audit: `apps/caveman-plugin/skills/explain/SKILL.md`

**Verdict:** Mostly yes. The body does what the description says. It gives a plain answer first, explains every term on first use, and adds an example. The defects are vague triggers, unclear scope and length, and one small conflict between steps. None of them breaks the skill.

## Files named
- The skill names no files. Its only outside reference is the command `/caveman:explain` (SKILL.md:4).
- That command checks out. The plugin is named `caveman` (`.claude-plugin/plugin.json:2`), the skill is named `explain` (SKILL.md:2), and the plugin description lists `:explain` (`plugin.json:4`).
- The plugin description says there is "one ruleset that says which rule wins" (`plugin.json:4`). I did not find or read that ruleset. Whether it agrees with this skill's "allowed to be longer" (SKILL.md:10) is **NOT CHECKED**.

## Scores (1–5)
| Criterion | Score | Reason |
|---|---|---|
| Description matches body | 4 | "Plain words, for someone new to it" (SKILL.md:4) is covered by steps 1 and 3 (SKILL.md:12, 14–15). But "fully" (SKILL.md:4) pulls against "short numbered points" and "cut of filler" (SKILL.md:10, 13). |
| Steps a model can follow | 4 | Steps are numbered, in order, and each can be checked. Length and scope are left open (SKILL.md:10). |
| Named files exist | 5 | No files are named. The command name resolves through `plugin.json:2,4`. |
| No step contradicts another | 4 | No direct contradictions. Two small conflicts, listed below. |

## Defects and fixes

1. **SKILL.md:5 — the "why" trigger is too broad.** A bare "why" matches almost any question, so this skill could take over normal short replies. "When Max seems confused" also cannot be tested.
   *Fix:* Replace them with clearer signals, e.g. `"why does X…" when Max asks for the reasoning, or Max says he doesn't follow`. Or drop the bare "why".

2. **SKILL.md:10 — "The next reply" has no clear scope.** It does not say what happens on a follow-up question, or whether the normal caveman style comes back afterwards.
   *Fix:* Add: "Applies to this one reply only. Follow-ups go back to the normal caveman style unless Max asks to explain again."

3. **SKILL.md:10 — "allowed to be longer" has no limit,** so the model has to guess the length.
   *Fix:* Give a guide, e.g. "Usually 3–7 points. Stop when the 'why' is covered."

4. **SKILL.md:4 vs SKILL.md:13 — "fully" vs "short numbered points".** This is a small conflict.
   *Fix:* Change the description to "Explain something clearly and completely, in plain words…", or change step 2 to "as many short points as needed, one idea each".

5. **SKILL.md:12 vs SKILL.md:14 — step 1 vs step 3.** Step 1 wants a one-sentence answer, but step 3 requires a gloss for any unusual term the first time it is named. If that happens in the first line, it gets crowded.
   *Fix:* Add to step 1: "Keep jargon out of the first line. If you can't, put the gloss in brackets there."

6. **SKILL.md:16 — "if one exists" doesn't say how to look for one.** The model may invent an example instead of checking.
   *Fix:* "One concrete example you have read in this repo or seen in this chat (cite path:line). If none, skip this step."

7. **SKILL.md:10 — unclear priority against the main caveman rules.** The skill does not say it overrides the brevity rules, but the plugin says a ruleset decides which rule wins (`plugin.json:4`). That ruleset is NOT CHECKED.
   *Fix:* Add one line: "This skill overrides the caveman length limit for this reply. All other caveman rules still apply."
