# Audit: `apps/caveman-plugin/skills/status/SKILL.md`

**Verdict:** Mostly yes. When the prompt hook runs, it gives the session's on/off state and a list of hooks, and the skill passes that on unchanged. The weak part is the "no lines" fallback. It gives one diagnosis for several different causes, and some of those causes are wrong or left out.

## How the skill connects to the code
- The skill says the prompt hook adds lines starting with `caveman status:` (`SKILL.md:10`). That hook is set up as `UserPromptSubmit` → `cave.py --prompt` (`hooks/hooks.json:15-25`).
- `cave.py` matches `/caveman:status`, "caveman status" and "is caveman on" (`hooks/cave.py:37`). These are the same triggers the skill's description lists (`SKILL.md:4-5`).
- `status()` returns three lines, each starting with `caveman status:`: the mode, the hooks, and the rules file (`hooks/cave.py:100-104`). `answer()` adds them when the prompt matches (`hooks/cave.py:122-123`).
- The plugin id `caveman@githubmaster` is correct: the marketplace is named `githubmaster` (`.claude-plugin/marketplace.json:2`) and the plugin is named `caveman` (`.claude-plugin/marketplace.json:19`, `apps/caveman-plugin/.claude-plugin/plugin.json:2`).
- The main ruleset lists `/caveman:status` as "says whether caveman is on, and which hooks run" (`skills/caveman/SKILL.md:68`). That matches this skill's description.

## Scores
| Criterion | Score | Why |
|---|---|---|
| Description matches body | 4 | The on/off part is real. "Which of its hooks run" is a fixed string (`hooks/cave.py:103`), not a live check. |
| Steps a model can follow | 3 | The relay step is clear. The fallback steps leave out common causes and don't say what the screen shows. |
| Named files exist | 5 | The skill names no file paths. Everything it points to resolves (see above). |
| No step contradicts another | 4 | No hard contradiction. The fallback steps break the plugin's own step rules (defect 6). |

## Defects

1. **`SKILL.md:13`: a failed hook is reported as "not running."** If `answer()` raises an error, `cave.py` prints only a `systemMessage` saying "caveman plugin hook failed: …" (`hooks/cave.py:211-212`), so no `caveman status:` lines appear. The skill would then say the hooks are not running, which is wrong, and the reinstall steps would not help.
   **Fix:** Add: "If the context has a `caveman plugin hook failed:` line, relay it word for word and say the hook ran but failed."

2. **`SKILL.md:10-13`: the skill assumes it was started by typing a trigger.** The model can also start this skill on its own, for example for "check whether caveman is active." That prompt doesn't match `STATUS` (`hooks/cave.py:37`), so there are no status lines, but the hooks are running fine. The skill would wrongly say they are not.
   **Fix:** Before saying the hooks are off, look for any other line from this plugin in the current prompt's context (for example `REMIND`, `hooks/cave.py:46`). If one is there, say: "hooks run; type `/caveman:status` for the full status."

3. **`SKILL.md:10-11`: old status lines can be relayed.** Status lines from an earlier `/caveman:status` stay in the context. The skill doesn't limit itself to lines added for this prompt, so it could pass on an out-of-date "on" or "off."
   **Fix:** Change to "Relay the `caveman status:` lines added for this prompt only."

4. **`SKILL.md:4` vs `hooks/cave.py:103`: "which of its hooks run" is overstated.** The second status line is a hard-coded list. It doesn't check whether `SessionStart` or `SubagentStart` actually ran.
   **Fix:** Either change the description to "which hooks it has" / "which hooks are set up", or have `status()` record and report when each event last fired.

5. **`SKILL.md:15-18`: the fix-it steps leave out common causes.**
   - The plugin may be installed but disabled. Step 2 only covers "not in the list."
   - The marketplace may not be added yet, so `/plugin install caveman@githubmaster` would fail.
   - Python may be missing. Every hook runs `python3`, falling back to `python` (`hooks/hooks.json:9,20,31`), and if neither exists no lines appear.

   **Fix:** Add these steps: "If it shows as disabled, select it and enable it." "If install says the marketplace is unknown, first type `/plugin marketplace add max0wellseltzer-wow/GithubMaster` (repo from `plugin.json:9`) and press Enter." "Run `python3 --version` in a terminal; if that fails, install Python 3."

6. **`SKILL.md:15-18` vs `skills/caveman/SKILL.md:32-34`: the steps break the plugin's own rules.** Rule 2 says each step should say what Max will see, and steps go under a `👉 YOUR TURN` heading. Neither step 1 nor step 2 says what appears after pressing Enter (the `/plugin` menu, which tab shows installed plugins). Step 3 doesn't say how to start a new session.
   **Fix:** Put the steps under `👉 YOUR TURN`. Add what the screen shows after each action. Make step 3 exact, for example: "Type `/exit`, then run `claude` again in the repo folder."

## Not checked
- Whether Claude Code puts the literal `/caveman:status` text in the `UserPromptSubmit` `prompt` field when a plugin skill is called by slash command. Defect 2 matters more if it does not.
- The exact layout of the `/plugin` screen.
- Only lines 1-357 of the 951-line `.claude-plugin/marketplace.json` were read. The `caveman` entry is at line 19.
- I could not run `cave.py --selftest`.
