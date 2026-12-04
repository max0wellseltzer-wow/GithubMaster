I found no broken links and no tags to fix. Four statements no longer match the repo or a later note in the same folder, and the paths block repeats `MISSION_STATE.md`.

**Links.** The note has no markdown or wiki links. Each repo path it names exists:
- `workshop/bench/benchGHM.py`: its docstring mentions `EXPECT` at :46.
- `workshop/maps/PIECES.md` and `workshop/bench/STACKS.md`.
- `config/checks.txt` and `config/twins-allowed.txt`.
- `loadout/guards/layout/guard.py` and `loadout/guards/dupes/dupes.graph/dupes_guard.py`.

Not checked:
- Every `C:/...` path in the note (Windows-only).
- `loadout/README.md`.
- `.claude/settings.json`.
- The functions `measure()`, `skill_lists()` and `run_hooks()` inside `benchGHM.py`.

**Tags.** The note has no frontmatter or tags. The two other notes I read in the folder, `MISSION_STATE.md` and `CROSS_BENCH_MISSION_2_DRAFT.md`, have none either. The draft marks claims with the inline labels **[me] / [agent] / [own]** (`CROSS_BENCH_MISSION_2_DRAFT.md:26-27`). The brief's own label CLAIMED (BRIEFS.md:24) means the same as [own]; the agents were told to use it, so I left it. I did not check the other ~48 files in the folder.

**Text that repeats another note:**
- The "Names and paths" block (BRIEFS.md:7-16) repeats `MISSION_STATE.md:15-22`.
- H12's "earlier measurements" (BRIEFS.md:136-137) repeat `MISSION_STATE.md:26`. Two later lines replace the 1,310-byte figure: `MISSION_STATE.md:44-49` (E2) and `CROSS_BENCH_MISSION_2_DRAFT.md:164-166`.
- S16's config list (BRIEFS.md:303) repeats `MISSION_STATE.md:27`.
- S02's "KNOWN FROM H02" (BRIEFS.md:150-151) repeats `2026-11-17_2136_84eac287_tokeneconomizer-caveman-cross.md:40-41`.

These are agent briefs and had to stand alone, so the diff points to the other notes rather than deleting the repeated text.

**Claims that no longer match:**
1. **Kit path pattern (BRIEFS.md:234).** `loadout/kits/*/*/` meant thing/variant. Kits now sit one folder deeper, in a group (`README.md:139`, `PIECES.md:173`, `PIECES.md:105`). The variants are now at `loadout/kits/*/*/*/`.
2. **`settings.base` (BRIEFS.md:235).** No piece of that name is listed in `PIECES.md:9-194`. Rows after 194 not checked.
3. **H10's layout rule (BRIEFS.md:110).** The README now adds the kit-group case (`README.md:121`).
4. **H12's tokeneconomizer figure (BRIEFS.md:136-137).** The 1,310 bytes was withdrawn as E2. It counted a folder Claude Code does not load; the corrected figure is 670 bytes (`MISSION_STATE.md:44-46`).
5. **Analyst count (BRIEFS.md:3).** The note briefs 30 tasks (H01-H13, S01-S10, S12-S16, O01-O02), not "about 26". S11 has no brief here; it was launched later (`MISSION_STATE.md:109`, `:124`).

```diff
--- a/workshop/vaults/perm handoffs/2026-11-17_2136_84eac287_tokeneconomizer-caveman-cross/BRIEFS.md
+++ b/workshop/vaults/perm handoffs/2026-11-17_2136_84eac287_tokeneconomizer-caveman-cross/BRIEFS.md
@@ -1,7 +1,17 @@
 # Briefs for the read-only analysts (wave 1)
 
-You are one of about 26 analysts on Max's Windows PC (Git Bash). Two Claude Code plugins are being merged
+> Read later (2026-11-30): these are the briefs as sent on 2026-11-17 and are kept as sent, apart from the
+> notes marked "Since". The paths and measured figures below also appear in `MISSION_STATE.md:15-27`; the
+> later word on each finding is `CROSS_BENCH_MISSION_2_DRAFT.md` (section 6 errata, section 9). S11 has no
+> brief here: it was launched later (`MISSION_STATE.md:109`, `:124`). Claims are labelled CLAIMED here;
+> the mission file labels the same thing [own].
+
+You are one of about 26 analysts on Max's Windows PC (Git Bash). Two Claude Code plugins are being merged
 into one leaner tool. Do ONLY the task whose ID you were given.
+(Since: the final count of briefs in this note is 30: H01-H13, S01-S10, S12-S16, O01-O02.)
 
 ## Names and paths
+(The same paths, with file counts and bytes: `MISSION_STATE.md:15-22`.)
 - TE = tokeneconomizer. Plugin: C:/Users/Max/.claude/plugins/cache/tokeneconomizer/tokeneconomizer/0.1.0
   State: C:/Users/Max/.tokeneconomizer
 - CV = caveman. Plugin: C:/Users/Max/.claude/plugins/cache/caveman/caveman/4.1.0
@@ -108,6 +118,8 @@
 ### H10 GithubMaster rules census
 In GM, quote with path:line: (a) README.md: piece layout `loadout/<kind>/<thing>/<thing>.<variant>/`,
+   (Since: a kit sits one folder deeper, `loadout/kits/<group>/<thing>/<thing>.<variant>/`;
+   `README.md:121`, `:139`.)
 the kinds, "docstring is the documentation", "a variant holds only what differs", what guards
 GithubMaster runs on itself; (b) each README.md under loadout/, one line; (c) config/checks.txt and
 config/twins-allowed.txt; (d) deny rules in .claude/settings.json; (e) each file in
@@ -135,6 +147,9 @@
 `disable-model-invocation: true` entries separately. Per plugin: skills, commands, agents, model-visible
 entries, summed description bytes, summed name bytes; grand total and shares. Compare with earlier
 measurements and explain differences: caveman 4,649 bytes over 24 entries; token-optimizer 1,294;
 tokeneconomizer 1,310. Also user-level skills under C:/Users/Max/.claude/skills (name, description bytes).
+(Since: these figures are the lead's own from `MISSION_STATE.md:26`. The 1,310 for tokeneconomizer was
+withdrawn as erratum E2: it counted codex-skills/, which Claude Code does not load; 670 description bytes
+over 7 commands per H12. `MISSION_STATE.md:44-49`, `CROSS_BENCH_MISSION_2_DRAFT.md:164-166`.)
 
 ## SONNET TASKS
 
@@ -148,6 +163,7 @@
 ### S02 TE engine trace
 KNOWN FROM H02: C:/Users/Max/.tokeneconomizer/bin/te is a 205-byte shell shim that execs
 C:/SLOPGITREPOS_andOtherpeoplesFormats/TokenEconomizer-main/TokenEconomizer-main/plugin/scripts/te .
+(The same finding is in the handoff note, `../2026-11-17_2136_84eac287_tokeneconomizer-caveman-cross.md:40-41`.)
 The engine's real source is therefore under C:/SLOPGITREPOS_andOtherpeoplesFormats/TokenEconomizer-main/
 (read it there; say whether it is the same version as the plugin cache copy). Also explain, from the
 code, what `untool_applied`, `nudges`, `injected_chars`, `overhead` and "sidecall" mean, and what the
@@ -231,8 +247,11 @@
 
 ### S12 GithubMaster's existing pieces against the jobs
-In GM read loadout/kits/*/*/ (plugins.lean, rtk.base, compact.base, subagents.base, skills.base,
+In GM read loadout/kits/*/*/ (plugins.lean, rtk.base, compact.base, subagents.base, skills.base,
 memory.base, settings.base, deny.base, graphify.*), workshop/bench/benchGHM.py (measure(), skill_lists(),
+(Since: kits now sit in groups, so the pieces are at loadout/kits/*/*/*/ (e.g.
+`kits/limit/plugins/plugins.lean`, `kits/shrink/rtk/rtk.base`; `workshop/maps/PIECES.md:105`, `:173`).
+`settings.base` is not among the pieces in `workshop/maps/PIECES.md:9-194`.)
 run_hooks()), workshop/maps/PIECES.md, workshop/bench/STACKS.md. For each job say which existing piece
 does it (path:line) or NONE: (1) switch off unused plugins per repo; (2) cut skill-list bytes; (3)
 filter shell output; (4) terse reply style; (5) prune the tool list; (6) detect a looping session; (7)
@@ -300,6 +319,7 @@
 which mechanisms are on by default and which were switched off on this PC (config: microskills=off,
 repomap=off, toolprune=auto, loopguard=nudge), and where that config lives.
+(The same config, as the lead read it from TE's status: `MISSION_STATE.md:27`.)
 
 ### S14 Max's protocols as cross subjects (sonnet)
```

**Why the diff adds notes instead of rewriting the brief:** this file is the record of what the agents were told. The diff leaves the original wording in place and adds dated "Since" notes next to the lines that are now out of date. The two `-`/`+` pairs at lines 3 and 234 change nothing; they only mark where a note goes.

**Before applying:** the hunk line numbers are counted by hand. Run `git apply --check` or apply it with `patch --fuzz` first.
