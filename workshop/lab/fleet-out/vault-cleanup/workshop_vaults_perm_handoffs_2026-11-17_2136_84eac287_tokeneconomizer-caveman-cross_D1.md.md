# D1.md: links, tags, repeated text and stale claims

## What I found

**Broken links**
- `D1.md:4` says `F:n = xp/FACTS.md line n`, but that file does not exist. `FACTS.md` is in the note's own folder, and K1 cites it that way (K1.md:6).
- Every other note D1 cites exists in the same folder: K1, K2, SHORTLIST, S11, S12, X6 and H10.
- Some repo paths have moved:
  - `loadout/stacks/doctorGHM.py` does not exist. The file is now `loadout/doctorGHM.py` (doctorGHM.py:3).
  - `loadout/kits/settings/settings.base/settings_merge.py` does not exist. The file is now `loadout/settings_merge.py`, imported from `loadout/` (plugins.lean/install.py:19-21).
  - Kits now have a group level, `kits/<group>/<thing>/<thing>.<variant>` (settings_merge.py:183; full.txt:5-30). So `kits/style/style.terse` no longer fits the layout.
- **NOT CHECKED:** hooklab L5/L8 READMEs (outside the repo), `doctor.base install.py`, `sweep.repokit`, and which stacks include `gate.base`.

**Line citations that have drifted**
- Master layout: guard.py:75-81 is now guard.py:87-91. The templates entry moved to `loadout/kits/remember/templates/**` (guard.py:89).
- `run_hooks()`: benchGHM.py:251-274 is now 408-438. It still counts stdout only (benchGHM.py:433).
- `skill_lists()`: 289-310 is now 521-542.
- The selftest scan: benchGHM.py:315 is now 569.
- `plugins()`/`env()`: settings_merge.py:183-207 is now 335-359.
- Loop-detection fact: F:104 should be F:103.
- Listing budget: F:147 should be F:146-147.
- "Use is not a receipt" is at X6.md:5, so X6.md:3-4 should be X6.md:3-5.

**Claims that no longer match**
- **K1 and K2 are no longer stubs** (D1.md:7-9). Their verdicts:
  - A: RESTRICTED, and the static floor is a TE setting (K1.md:54-56).
  - B: KILLED as stated (K2.md:46-48).
  - D: KILLED as "replace Concise" and limited to a measurement first (K2.md:99-102).
  - E: RESTRICTED to a record-only report (K1.md:106-110).
  - F: KILLED as a new piece (K2.md:151).
- **Concise is no longer UNKNOWN.** It is 1,385 B, plus a 94 B per-turn reminder that a custom style would lose (K2.md:62-67, 75).
- **Host-app count:** K1 recounts 81 of 101, not 78 (K1.md:36).
- **"Today a selftest in loadout/stacks is never run" is obsolete.** benchGHM.py:569 now scans `loadout/*.py` as well as starts, presets and every kind.
- **New neighbours a rent table must not duplicate:**
  - the bench now has `meter()`, which times each hook on its own (benchGHM.py:446-505);
  - `measure()` now also runs PostToolUse and SubagentStart (benchGHM.py:516).
- **GithubMaster now has caveman plugin hooks under `apps/`** (benchGHM.py:566-568). That may make "There is no other style piece (S12.md:26)" false. **NOT CHECKED.**
- **Whether `doctorGHM.py` has a selftest now:** NOT CHECKED.

**Tags**
- D1 has no tags or frontmatter. Neither do K1, K2, SHORTLIST, S11, S12, X6, H10 or FACTS. FACTS' "Tags:" line (FACTS.md:1-2) is about where facts came from, not note tags. So D1 matches the notes I read and needs no tag change.
- Other notes in the folder: NOT CHECKED, because I could not list the folder.

**Repeated text**
- The class definitions in §2.2 (D1.md:82-88) repeat X6.md:3-5, with small changes. The diff replaces them with a pointer to X6 and keeps only what D1 adds.
- The "Classes" rename and the X6.md:3-5 citation fix are both in the §2.2 hunk.

## Diff

```diff
--- a/workshop/vaults/perm handoffs/2026-11-17_2136_84eac287_tokeneconomizer-caveman-cross/D1.md
+++ b/workshop/vaults/perm handoffs/2026-11-17_2136_84eac287_tokeneconomizer-caveman-cross/D1.md
@@ -1,22 +1,28 @@
 # D1 Design: the smallest GithubMaster piece for what survives of A-F
 
 Design only. Nothing was written, installed or run in the GithubMaster worktree
-(GM = C:/GithubMaster/.claude/worktrees/graphify-meaning-storage-design-df8efc). F:n = xp/FACTS.md line n.
+(GM = C:/GithubMaster/.claude/worktrees/graphify-meaning-storage-design-df8efc). F:n = FACTS.md line n.
+Repo paths and line numbers below were re-checked against the repo on 2026-11-30.
 I ran no measurements. Every byte figure marked "estimate" is my own target, not a measurement.
 
-Caveat: K1.md and K2.md (the kill attempts) were still stubs when I read them (146 B and 124 B), so the
-"what survives" column below is my own reading of SHORTLIST, S11, X6 and the GM code. If K1 or K2 kills
-something, drop its row here.
+K1.md and K2.md (the kill attempts) were stubs when this was first written; they are now complete. Their
+verdicts: A RESTRICTED (K1.md:54-56), C SURVIVES for TE's PostToolUse only (K1.md:82-83), E RESTRICTED to an
+on-command record-only report (K1.md:106-110); B KILLED as stated (K2.md:46-48), D KILLED as "replace
+Concise" and RESTRICTED to a measurement first (K2.md:99-102), F KILLED as a new piece (K2.md:151).
+The rows below follow those verdicts.
 
 ## 1. What survives, and what D1 builds for it
 
 | Child | My reading | What D1 builds |
 |---|---|---|
-| A floor for the tool prune | RESTRICTED to detecting and reporting. GM must not prune. The prune is TE's, and the deny entry is native (S11.md:13-15). The harm is real: 101 names denied, 78 of them host-app tools (SHORTLIST.md:11-13). | One fault kind added to the existing doctor, plus one shared classifier function |
-| B hide unused entries | Nothing to build. No documented per-skill switch for plugin skills (F:147-148). Hiding a whole plugin because of its cost breaks Max's rule (F:8-10). The native listing budget already drops the least-invoked descriptions (F:147). | Nothing. The meter (E) shows Max the numbers, and plugins.lean `--off` already carries his decision. |
+| A floor for the tool prune | RESTRICTED to detecting and reporting. GM must not prune. The prune is TE's, and the deny entry is native (S11.md:14-15). The static class floor is a TE setting, `toolprune_protect` (K1.md:54). The harm is real: 101 names denied, 81 of them host-app tools (K1.md:36; SHORTLIST.md:12 said 78). | One fault kind added to the existing doctor, plus one shared classifier function |
+| B hide unused entries | Nothing to build. No documented per-skill switch for plugin skills (F:147-148), confirmed from the binary (K2.md:23-27). Hiding a whole plugin because of its cost breaks Max's rule (F:8-10). The only lever is the global `skillListingBudgetFraction` setting (K2.md:46-49); its priority function is unread (K2.md:30-31). | Nothing. The meter (E) shows Max the numbers, and plugins.lean `--off` already carries his decision. |
 | C no process when there is nothing to do | It applies to the plugins' own hooks.json, which GM does not own. Inside GM it becomes a design constraint. | Nothing new. Rule for D1: no new hook anywhere. The meter reports each plugin's process starts. |
-| D terse style, done the native way | SURVIVES, gated by a measurement. It is the only form of CV's job with no hook, no listing and no process (F:142-144). | One new kit, `kits/style/style.terse` |
-| E one rent ledger | SURVIVES. GM has no piece that measures use (S12.md:33,42). | One new GHM tool, `loadout/stacks/rentGHM.py`, run on command |
-| F loop guard with no second model | Not built by D1. token-optimizer already detects loops (4 events, F:104). Building it in GM risks a twin of a plugin capability. K2 decides whether it is STERILE. | Nothing (see the condition in section 6) |
+| D terse style, done the native way | RESTRICTED to a measurement first: Concise vs Concise + the missing C3/C4 clauses + 3 short examples; build only if it beats Concise (K2.md:99-102). It is the only form of CV's job with no hook, no listing and no process (F:142-144). | One new kit, `kits/<group>/style/style.terse`, only after that measurement |
+| E one rent ledger | RESTRICTED to an on-command, record-only report (K1.md:106-110). GM has no piece that measures use (S12.md:33,42). | One new GHM tool, `loadout/rentGHM.py`, run on command |
+| F loop guard with no second model | KILLED as a new piece (K2.md:151). token-optimizer already detects loops (4 events, F:103). | Nothing |
 
-Result: two new files, edits to three existing files (`settings_merge.py`, `doctorGHM.py`, `benchGHM.py`), and 0 new hooks.
+Result: two new files, edits to three existing files (`loadout/settings_merge.py`, `loadout/doctorGHM.py`,
+`workshop/bench/benchGHM.py`), and 0 new hooks.
 
 ## 2. File by file
 
-### 2.1 `loadout/kits/style/style.terse/install.py` (new; serves D)
+### 2.1 `loadout/kits/<group>/style/style.terse/install.py` (new; serves D; the group is Max's choice, kits are now grouped: settings_merge.py:183)
@@ -30,3 +36,3 @@
   - `<repo>/.claude/output-styles/terse.md`, from a string constant `TEXT` in install.py. GM's master layout refuses a new
-    `.md` under loadout/ (guard.py:75-81), so the text cannot be a separate page.
+    `.md` under loadout/ (loadout/guards/layout/guard.py:87-91), so the text cannot be a separate page.
   - `outputStyle: "terse"` in `<repo>/.claude/settings.json`. A value already set there is kept.
@@ -44,4 +50,5 @@
 - **Bytes printed by hooks:** 0 at session start and 0 per prompt. The real cost is about 2 KB in the system prompt on every
-  request (estimate), prompt-cached (F:142-144), minus the built-in Concise text it replaces. The size of that Concise text
-  is UNKNOWN.
+  request (estimate), prompt-cached (F:142-144), minus the built-in Concise text it replaces: 1,385 B (K2.md:62-63).
+  Replacing Concise also loses its 94 B per-turn reminder, which a custom style cannot carry (K2.md:66-71, 75).
 - **Processes started per event:** 0.
@@ -56,6 +63,7 @@
   - a grid row that is `ok` against every piece;
-  - start bytes and hook ms of every stack unchanged, because the bench measures only hook stdout (benchGHM.py:251-274);
+  - start bytes and hook ms of every stack unchanged, because the bench measures only hook stdout (benchGHM.py:408-438);
   - a new "style B" column (section 3) holding the file's size.
 - **Reuses:** `settings_merge.merge/allow_new`, and one new helper `settings_merge.output_style(repo, name)` (section 3).
-  There is no other style piece (S12.md:26).
+  There was no other style piece (S12.md:26). The repo now holds caveman plugin hooks under `apps/` (benchGHM.py:566-568);
+  whether that is a style piece: NOT CHECKED.
@@ -63,2 +71,2 @@
-### 2.2 `loadout/stacks/rentGHM.py` (new; serves E, and holds A's classifier)
+### 2.2 `loadout/rentGHM.py` (new; serves E, and holds A's classifier; beside `loadout/doctorGHM.py`)
@@ -82,8 +90,7 @@
-- **Classes** (from PROTOCOL_RENT_LEDGER, with X6.md:3-4's warning that use is not a receipt):
-  - USED: invoked at least once.
-  - DORMANT: listed or injected, 0 invocations.
-  - STRUCTURAL: injects nothing and is invoked by nothing.
-  - HARMFUL: only by named rules, at first one: a deny entry hides a tool of the host-app classes.
-  - RECEIPTED: printed only where a record shows an effect, for example denied names absent from `deferred_tools_delta`
-    (X6.md:41-43). The meter cannot give RECEIPTED to a reply style. That needs a live A/B (D3).
+- **Classes:** as defined in X6.md:3-5, plus USED (invoked at least once; not a receipt, X6.md:5). HARMFUL only by named
+  rules, at first one: a deny entry hides a tool of the host-app classes. RECEIPTED only where a record shows an effect
+  (X6.md:41-43; K1.md:18 confirms the deny receipt). Behaviour savings print UNASSESSED, never a number (K1.md:108-109);
+  a reply style needs a live A/B (D3).
@@ -103,7 +110,9 @@
 - **Bench would show:** the selftest result only, and only if section 3's one-word change is made.
 - **Reuses:**
-  - the per-plugin listing count. `benchGHM.skill_lists` (benchGHM.py:289-310) becomes the sum of rentGHM's per-plugin
+  - the per-plugin listing count. `benchGHM.skill_lists` (benchGHM.py:521-542) becomes the sum of rentGHM's per-plugin
     figures, so the count exists once and loadout does not import from workshop;
+  - not hook timing: `benchGHM.meter()` already times each hook of a real workspace on its own (benchGHM.py:446-505);
   - L8's byte split (to be brought in, not copied twice; hooklab is outside GM, C:/SLOPprotocols/FromGithubMaster/hooklab).
@@ -111,2 +120,2 @@
-### 2.3 `loadout/stacks/doctorGHM.py` (existing; one new fault kind; serves A)
+### 2.3 `loadout/doctorGHM.py` (existing; one new fault kind; serves A)
@@ -122,3 +131,3 @@
   The added ms are UNMEASURED.
-- **Selftest:** doctorGHM has no selftest today. The planting is in rentGHM's selftest (above).
+- **Selftest:** whether doctorGHM has a selftest now is NOT CHECKED. The planting is in rentGHM's selftest (above).
 - **Bench would show:** start bytes unchanged, because a bench workspace has no settings.local.json.
@@ -127,9 +136,8 @@
 ## 3. Edits to existing shared files (so nothing exists twice)
-- `loadout/kits/settings/settings.base/settings_merge.py`: add `output_style(repo, name)`. It sets outputStyle only if
-  absent, the same pattern as `plugins()` and `env()` (settings_merge.py:183-207). Add it to the selftest.
+- `loadout/settings_merge.py`: add `output_style(repo, name)`. It sets outputStyle only if
+  absent, the same pattern as `plugins()` and `env()` (settings_merge.py:335-359). Add it to the selftest.
 - `workshop/bench/benchGHM.py`:
-  - `measure()` adds the size of the active output-style file as "style B";
+  - `measure()` (benchGHM.py:508-518) adds the size of the active output-style file as "style B";
   - `skill_lists` sums rentGHM's per-plugin figures;
-  - `selftests()` scans `stacks` as well as starts and KINDS (benchGHM.py:315). Today a selftest in loadout/stacks is never run.
+  - no selftest change: `selftests_in()` already runs every `loadout/*.py` (benchGHM.py:569), so rentGHM's selftest runs.
 - `loadout/stacks/*.txt`: no change until Max picks the stacks (section 5).
@@ -157,3 +165,4 @@
 ## 5. What I could not decide without Max
-1. Whether any custom style should replace "Concise" in GM workspaces, and in which stacks (lean, full, knowing, or none).
-   This is a repo-level outputStyle that overrides his user setting. What is lost: Concise's own text, UNKNOWN.
+1. Whether any custom style should replace "Concise" in GM workspaces, and in which stacks (lean, full, knowing, or none).
+   This is a repo-level outputStyle that overrides his user setting. What is lost: Concise's 1,385 B text and its 94 B
+   per-turn reminder (K2.md:62-67, 75). K2 says measure first (K2.md:100-102).
@@ -166,3 +175,3 @@
-6. Placement of rentGHM: loadout/stacks beside doctorGHM, which serves workspaces (my choice), or workshop/bench.
+6. Placement of rentGHM: loadout/ beside doctorGHM, which serves workspaces (my choice), or workshop/bench.
 7. Whether L8's tax.py comes into GM, and where; it lives outside GM today.
-8. B: whether he wants unused plugin skills hidden at all. There is no native, update-proof means (K2 to confirm).
+8. B: whether he wants unused plugin skills hidden at all. There is no native, update-proof per-skill means (K2.md:46-47);
+   only the global `skillListingBudgetFraction` setting (K2.md:47-49).
@@ -170,10 +180,6 @@
 ## 6. Condition on F
-If K2 finds that token-optimizer's loop detection does not do the job, the smallest GM form is:
-- no new hook;
-- one rule in an existing Stop hook (checks/gate's `check_gate.py`): the last N tool calls of the turn write the same path,
-  or repeat the same command, at least 3 times;
-- one alarm line printed only then (hooklab L3: print only on change);
-- no model call and no send-back, because a send-back on a loop makes a loop.
-
-Before building it: is gate.base in the workspace's stacks (it is only in guarded, judged and project), and is a turn-end
-alarm too late? Both are UNKNOWN.
+Settled by K2: F is KILLED as a new piece. A plain rule is STERILE for retry loops (token-optimizer) and, for
+edit-and-fail loops, is TE's own `is_stuck` (K2.md:145-147). What is left is one question for Max or TE's author: run TE's
+loopguard with judge=None (K2.md:151-155). Nothing for GM to build.
```

Hunk line counts are approximate. Apply by matching the context lines, not the `@@` numbers.
