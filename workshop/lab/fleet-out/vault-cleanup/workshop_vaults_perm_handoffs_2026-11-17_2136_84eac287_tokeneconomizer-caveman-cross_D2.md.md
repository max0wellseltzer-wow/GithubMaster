# D2.md tidy-up: broken links, tags, repeated text and stale claims

## Links (does each target exist?)
- `FACTS.md`, `W2.md`, `SHORTLIST.md`, `S11.md`, `S12.md`, `H09.md` all exist in the folder. I opened each one.
- **`CROSS_BENCH_PROTOCOL.md` is broken.** It is not in the folder; reading `<folder>/CROSS_BENCH_PROTOCOL.md` returned "File does not exist". W2.md:7 puts it at `C:/SLOPprotocols/CROSS_BENCH_PROTOCOL.md`, and "the compendium" at W2.md:8 (`C:/SLOPprotocols/CROSS_POLLINATION_COMPENDIUM.md`).
- Some FACTS line numbers point at the wrong line:
  - D2:116 cites `FACTS:82`, but "Savings: unknown" is at FACTS.md:83.
  - D2:141 cites `FACTS:104`, but "loop detection (4 events)" is at FACTS.md:103.
  - D2:136 cites `FACTS:47-49`, but the "180 s timeout" starts at FACTS.md:46.
- The FACTS citations I checked are correct: FACTS:8-10, 23, 26, 40, 44, 67, 68, 70-76, 88, 144, 160.
- **`H09 s.8 row 6` (D2:40) is the wrong row.** That row is the graphify worktree with "no record" (H09.md:79). The point that the record is "written from intent" comes from H09.md:65: the entries are recorded at denylist.py line 258, before the write at line 259.
- `427 B` (D2:99) has no source. It matches FACTS.md:69.
- `user settings.json:4` for skillListingBudgetFraction (D2:13, 48, 148) matches H09.md:46. But H09.md:45 says the env block spans lines 4-18, so H09 contradicts itself. The settings file is outside the repo. NOT CHECKED.
- The TE source (config.py, cli.py, hook.py, fold.py, controller.py, rules.py, adapter.py, stage.py), te-hook and the caveman files are all outside this repo. Every line number cited into them is NOT CHECKED.

## Tags compared with the rest of the folder
- None of the notes I read has frontmatter tags. The folder's evidence tags are `[me]` / `[agent]` / `[own]` (FACTS.md:1-2).
- D2:15 uses `[read]`, which no other note uses. Its meaning (checked by the session itself) is `[me]`.
- D2:67 says "UNDOCUMENTED here". The folder's words are "NOT DOCUMENTED" (S11.md:4) or UNKNOWN (W2.md:14-15).

## Text that repeats another note
- D2:121-122 copies SHORTLIST.md:47-49 word for word ("RECEIPTED / STRUCTURAL / DORMANT / HARMFUL … names really absent from the tool list; nudges against judge spend; mode ever on").
- D2:117-118 restates FACTS.md:152-153 and S11.md:40-42, 50-51, including "None was run in this mission" and the ask-list remark.

## Claims that no longer match the repo
- **`settings_merge.py:203-213` (D2:14, via S12)** is out of date. The module is now `loadout/settings_merge.py`, imported that way at `loadout/kits/limit/plugins/plugins.lean/install.py:19-21`. The add-only-when-absent logic is `plugins()` at loadout/settings_merge.py:335-345, with `have.setdefault(name, on)` at :342.
- **`benchGHM.py:251-274` (D2:84) and `:251-310` (D2:119)** are out of date. `run_hooks()` is now at workshop/bench/benchGHM.py:408-438, `measure()` at :508-518 and `skill_lists()` at :521-542.
- `run_hooks` times all hooks for one event together, not "a hook". Per-hook timing is now `--meter` (`meter()`, benchGHM.py:25-26 and 446-505).
- **"GithubMaster has no piece measuring use (S12 job 11)" (D2:123)** may be out of date. benchGHM's selftests now include `("bench --rent, --startload", rent_selftest())` (benchGHM.py:586). I did not find or read the `--rent` code, so whether it measures use is NOT CHECKED.
- The bench also runs selftests for GithubMaster's own plugins under `apps/<plugin>/hooks/`, including "the caveman plugin's rules and hooks" (benchGHM.py:566-568). D2 makes no claim about this directly. Section D's options may need to be re-read with it in mind: NOT CHECKED.

## Diff
```diff
--- a/workshop/vaults/perm handoffs/2026-11-17_2136_84eac287_tokeneconomizer-caveman-cross/D2.md
+++ b/workshop/vaults/perm handoffs/2026-11-17_2136_84eac287_tokeneconomizer-caveman-cross/D2.md
@@ -1,6 +1,7 @@
 # D2 Design: nothing new, only switches that already exist
 
-Task D2 of W2.md (batch W2b). Read: FACTS.md, CROSS_BENCH_PROTOCOL.md, the compendium, SHORTLIST.md, S11.md,
+Task D2 of W2.md (batch W2b). Read: FACTS.md, C:/SLOPprotocols/CROSS_BENCH_PROTOCOL.md,
+C:/SLOPprotocols/CROSS_POLLINATION_COMPENDIUM.md (both outside this folder, W2.md:7-8), SHORTLIST.md, S11.md,
 S12.md, H09.md, TE's plugin/config.py, cli.py, hook.py, adapter.py, fold.py, controller.py, loopguard/rules.py,
 the TE cache's scripts/te-hook, caveman's src/hooks/caveman-config.js, caveman-activate.js, skills/ultracave/SKILL.md.
 Nothing was set, installed or run. The only command output used: a read-only count of the 101 deny entries in
@@ -10,9 +11,9 @@
 ## Who may change what (applies to every row)
 | Place | Holds | Who may change it |
 |---|---|---|
-| C:/Users/Max/.claude/settings.json (user) | outputStyle "Concise" (:251), env CAVEMAN_DEFAULT_MODE "off" (:17), skillListingBudgetFraction 0.03 (:4) [H09 s.4-5] | Max only. A session cannot edit settings files (FACTS:160). |
-| <repo>/.claude/settings.json, settings.local.json | enabledPlugins, permissions.deny, env (GM already sets env RTK_SUPPRESS_HOOK_WARNING [H09 s.5]) | Max, or an installer (GithubMaster's settings_merge, which only adds a key when absent: settings_merge.py:203-213 [S12]). TE's toolprune writes settings.local.json deny itself. |
-| TE config: C:/Users/Max/.tokeneconomizer/config.json (global; today holds only `"history_import": true` [read]) and the repo's TE config.json (`te config set` without --global writes `dirname(store.base)/config.json`, cli.py:596-597; for GM none exists today) | every TE setting below | Not a Claude Code settings file. Written by `te config set KEY=VALUE` (cli.py:591-638) or by hand. Precedence: defaults < global file < repo file < TE_* environment variables (config.py:68-70, 322-346). This is Max's decision; no session ran `te` here. |
+| C:/Users/Max/.claude/settings.json (user) | outputStyle "Concise" (:251), env CAVEMAN_DEFAULT_MODE "off" (:17), skillListingBudgetFraction 0.03 (:4; H09.md:45 puts the env block at 4-18, so this line number is NOT CHECKED) [H09 s.4-5] | Max only. A session cannot edit settings files (FACTS:160). |
+| <repo>/.claude/settings.json, settings.local.json | enabledPlugins, permissions.deny, env (GM already sets env RTK_SUPPRESS_HOOK_WARNING [H09 s.5]) | Max, or an installer (GithubMaster's settings_merge, which only adds a key when absent: loadout/settings_merge.py:335-345, `plugins()`). TE's toolprune writes settings.local.json deny itself. |
+| TE config: C:/Users/Max/.tokeneconomizer/config.json (global; today holds only `"history_import": true` [me]) and the repo's TE config.json (`te config set` without --global writes `dirname(store.base)/config.json`, cli.py:596-597; for GM none exists today) | every TE setting below | Not a Claude Code settings file. Written by `te config set KEY=VALUE` (cli.py:591-638) or by hand. Precedence: defaults < global file < repo file < TE_* environment variables (config.py:68-70, 322-346). This is Max's decision; no session ran `te` here. |
 | Caveman: env CAVEMAN_DEFAULT_MODE / CAVEMAN_REINFORCE; else nearest <cwd>/.caveman/config.json or .caveman.json naming the key; else %APPDATA%\caveman\config.json; else defaults (caveman-config.js:14-35, 183-236) | defaultMode, reinforce | The env var WINS over any repo file (caveman-config.js:184-185). Because user settings already set CAVEMAN_DEFAULT_MODE=off, a repo-local .caveman.json has NO effect on defaultMode until that env line is changed. Env lives in settings files: Max or an installer. |
 
 ## A. A floor for the tool prune
@@ -37,7 +38,7 @@
 - Built-in host tools have no class pattern: the 8 are listed by name, so a future host built-in is unguarded.
 - "Never deny a tool the host's instructions name" as a rule (TE cannot read instructions); "give back at once
   when called or named" (give-back happens at fold, i.e. after a session ends, or by `te toolprune restore`);
-  "the applied record is read back from the file" (TE's record stays written from intent, H09 s.8 row 6).
+  "the applied record is read back from the file" (TE's record stays written from intent: H09.md:65, denylist.py:258-259).
 - Order trap: `shadow=true` blocks the protected give-back (fold.py:155 `not ctx.config.shadow`). Set the
   protect list and let one fold run BEFORE any shadow setting.
 Cost of A: the 3,328 bytes of denied names return to the deferred tool list in GM (FACTS:40, 44).
@@ -64,7 +65,7 @@
 user calls still work. It does not switch any plugin off, so Max's rule as worded is not broken (but the motive
 is cost, which the rule's spirit may question: Max to say).
 Stays unmet: per-skill choice (it is a budget, not a list); whether "least invoked" is counted per user, per
-project, or since when: UNDOCUMENTED here; risk that a rarely used but needed skill (superpowers relies on
+project, or since when: NOT DOCUMENTED (S11 item 3); risk that a rarely used but needed skill (superpowers relies on
 descriptions to trigger) loses its description; caveman's 4.4-4.6 KB is not targeted specifically.
 First gate (free with a native meter, on the ask list): `/skill-doctor` or `/context` before and after.
 
@@ -81,7 +82,8 @@
 Stays unmet: all of C. An exit at the shell line or a matcher on TE's hooks needs a change to the plugin's
 hooks.json or te-hook (plugin files, overwritten by updates) or new code.
-First gate: benchGHM run_hooks() (benchGHM.py:251-274 [S12]) times a hook; with and without TE_DISABLE=1.
+First gate: benchGHM `--meter <repo>` (meter(), workshop/bench/benchGHM.py:446-505) times each hook on its own;
+with and without TE_DISABLE=1.
 
 ## D. The terse reply, done the native way and carried by examples
 Settings (pure switches, no new file):
@@ -96,7 +98,7 @@
 - Reaches subagents too (caveman-activate.js:295-307), which a native output style does not (FACTS:144).
 - Per-prompt reminder gone: reinforce off keeps the start injection, drops only the per-turn line
-  (caveman-config.js:228-236): 0 B per prompt instead of 427 B.
+  (caveman-config.js:228-236): 0 B per prompt instead of 427 B (FACTS:69).
 - Measured effect: about -35% output tokens versus the concise control (own, 10 prompts, one run, old rule
   text, OpenAI tokenizer, no quality check), about -41% by GATE1's rates (FACTS:70-76, weak).
@@ -113,15 +115,15 @@
 - TE `shadow=true` (config.py:26-28): every decision computed and logged, none acted on; TE becomes a meter of
   itself. Conflicts with A (see the order trap) and stops loopguard nudges (controller.py:385, 398).
 - `te status --json`, `te toolprune show`, `te toolprune measure` (cli.py:914-925): TE's own accounts.
-- Caveman stats (mode log and output tokens per session; "Savings: unknown" is hard-coded, FACTS:82).
-- Native: `/usage` attribution by skill, subagent, plugin; `/context`; `/skill-doctor`; `claude plugin details
-  <name>` [S11 item 10]. None was run in this mission; `claude plugin ...` is on GithubMaster's ask list.
-- GithubMaster: benchGHM (start bytes, hook ms, listed description bytes: benchGHM.py:251-310 [S12]).
+- Caveman stats (mode log and output tokens per session; "Savings: unknown" is hard-coded, FACTS:83).
+- Native meters as listed in FACTS:152-153 and S11 item 10.
+- GithubMaster: benchGHM (start bytes, hook ms, listed description bytes: run_hooks/measure/skill_lists,
+  workshop/bench/benchGHM.py:408-438, 508-542); benchGHM now also has a `--rent` mode (selftest at
+  benchGHM.py:586; what it counts NOT CHECKED).
 Delivers: each piece's own numbers, in each tool's own place, on command.
-Stays unmet: one table classifying every piece RECEIPTED / STRUCTURAL / DORMANT / HARMFUL from records; "what it
-changed" (names really absent from the tool list; nudges against judge spend; mode ever on). No switch does
-this; GithubMaster has no piece measuring use (S12 job 11).
+Stays unmet: SHORTLIST E as written (SHORTLIST.md:47-49). No switch does this. S12 job 11 (no piece measuring
+use) predates benchGHM `--rent`; whether `--rent` now covers it: NOT CHECKED.
 
 ## F. Loop guarding without a second model process
 Settings:
@@ -134,11 +136,11 @@
   gets a notice telling the person how to stop it (controller.py:390-402).
 Delivers: loop guarding with no `claude -p` call (no 9.4k-10.2k tokens, no 180 s timeout, no te-spawn files from
-the judge path; FACTS:47-49). Not verified: whether the backstop's redirect text is built without any model call
+the judge path; FACTS:46-49). Not verified: whether the backstop's redirect text is built without any model call
 (g.nudge_body, not read).
 Stays unmet: loops shorter than 2.5x the envelope or not matching all three of churn, errors and repetition
 are no longer caught (the judge's job); the guard acts only once an envelope is learned (controller.py:333-334);
 TE's per-call process cost stays (C); "a nudge that is a plain question to the user" exists only as the
-after-redirect notice. Token-optimizer's own loop detection (4 events, FACTS:104) is a neighbour, not checked here.
+after-redirect notice. Token-optimizer's own loop detection (4 events, FACTS:103) is a neighbour, not checked here.
 First gate (free): TE's ledger/log after some sessions: judge calls 0, nudges with reason "backstop".
```

NOT CHECKED: the "Unmet remainder" point 2 and the Summary row E might change once `--rent` has been read. I left them as they are.
