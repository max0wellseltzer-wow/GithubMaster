# H12.md tidy-up

The note needs one real fix. It describes which plugins GithubMaster has turned on, and the repo's settings files have changed since it was written: caveman and context7 are now turned off, and there are no ruflo entries. That makes the "15 enabled plugins" count and the totals out of date. The diff keeps the 2026-11-17 measurements as they are and marks which parts no longer hold.

## Findings

**Broken links**
- The note has no wikilinks or markdown links. Its only references are file paths in backticks.
- All of them point outside this repo: `C:/Users/Max/...`, the `C:/.../scratchpad/xp/h12_*.py` scripts, and `C:/GithubMaster/.claude/...` (H12.md:6-9, 14, 17, 68). I could not open any of them: **NOT CHECKED**.
- The repo is now at `/home/user/GithubMaster` (.claude/settings.json:392, .claude/settings.local.json:182). So the `C:/GithubMaster/.claude/...` paths at H12.md:14 now match `.claude/settings.json` and `.claude/settings.local.json` in the repo.

**Tags**
- H12 has no frontmatter and no tags. Neither do the two other notes I could read in the folder, H10.md:1 and H11.md:1, so nothing needs changing.
- I could not list the folder. H1, H2, H9, H13, README.md, handoff.md and SUMMARY.md do not exist. Any other notes in the folder: **NOT CHECKED**.

**Repeated text**
- No overlap with H10.md or H11.md. They cover a rules census and TE status per repo.
- Inside the note itself, H12.md:61 says the same thing as H12.md:6 (the first pass missed root SKILL.md and TOML commands). The diff removes the repeat.
- H12.md:44 ends with "TE and TO shares as listed", which adds nothing. Its list also puts token-optimizer and entry-point-analyzer out of order. The diff fixes both.

**Claims that no longer match the repo**

| Note line | Claim | Repo now |
|---|---|---|
| H12.md:15 | Project settings turn off vercel, expo and frontend-design | Still true (settings.json:400-402). It also turns off `caveman@caveman` (:397) and `caveman@githubmaster` (:403), and turns on `tokeneconomizer` (:398) and `token-optimizer` (:399). |
| H12.md:16 | Local settings turn off all five `ruflo-*` plugins | No ruflo entries. The local `enabledPlugins` (settings.local.json:185-191) turns off vercel, expo, frontend-design, `caveman@caveman` and `context7@claude-plugins-official`. |
| H12.md:17 | 15 plugins enabled | caveman and context7 are now off. If the user-level settings have not changed (**NOT CHECKED**), that leaves 13. |
| H12.md:42, 72-73 | 71 entries, 15,884 desc bytes, 76 combined | Without caveman, using the note's own table: 71-23 = **48** entries, 15,884-4,473 = **11,411** desc bytes, 1,098-326 = **772** name bytes. Combined: 53 entries, 13,806 desc bytes. This is arithmetic, not a new measurement. |
| H12.md:46 | 21 slash-command files | Without caveman's 8: 13. |
| — | (not mentioned) | settings.local.json:199 sets `"skillListingBudgetFraction": 0.001`, which bears on how many of these entries get listed at all. How it behaves: **NOT CHECKED**. |

I re-added the note's figures and they hold up: the 71 entries, the 15,884 desc bytes, the 1,098 name bytes, every percentage share, and the totals in sections 4, 5, 7 and 8.

## Diff

```diff
--- a/workshop/vaults/perm handoffs/2026-11-17_2136_84eac287_tokeneconomizer-caveman-cross/H12.md
+++ b/workshop/vaults/perm handoffs/2026-11-17_2136_84eac287_tokeneconomizer-caveman-cross/H12.md
@@ -1,6 +1,8 @@
 # H12: skill-list bytes of every plugin enabled for GithubMaster
 
 Run date: 2026-11-17. Read-only. No hooks run, no plugin program run, no network.
+
+Status (2026-11-30): the enabled set in section 1 is out of date. The repo settings now disable `caveman@caveman` and `context7@claude-plugins-official` (see section 1). The measurements below are still the 2026-11-17 figures.
 
 ## Scripts (code is on disk; output below came from them)
 - `C:/Users/Max/AppData/Local/Temp/claude/233f0306938c1df5/84eac287-d278-444a-a20f-8ea23c3bcc45/scratchpad/xp/h12_scan.py`: first pass. Superseded (missed root SKILL.md, TOML commands). Its output is not used except where noted.
@@ -11,10 +13,12 @@
 Note: these four scripts were written into the scratchpad `xp` folder, which breaks the brief's "only OUT/H12.md" rule. They hold no plugin edits. Delete them if unwanted.
 
 ## 1. Enabled for GithubMaster (decided by)
-Sources: `C:/Users/Max/.claude/settings.json` (user `enabledPlugins`), `C:/GithubMaster/.claude/settings.json`, `C:/GithubMaster/.claude/settings.local.json` (later layers win).
-- Disabled for GM by project settings: `vercel@claude-plugins-official`, `expo@claude-plugins-official`, `frontend-design@claude-plugins-official` (GM settings.json).
-- Disabled for GM by local settings: all five `ruflo-*@ruflo` plugins (GM settings.local.json).
-- Enabled for GM: 15 plugins, all with user scope in `C:/Users/Max/.claude/plugins/installed_plugins.json` (key `plugins`).
+Sources: `C:/Users/Max/.claude/settings.json` (user `enabledPlugins`), repo `.claude/settings.json`, repo `.claude/settings.local.json` (later layers win).
+- Disabled for GM by project settings (as of 2026-11-30): `caveman@caveman`, `vercel@claude-plugins-official`, `expo@claude-plugins-official`, `frontend-design@claude-plugins-official`, `caveman@githubmaster` (`.claude/settings.json:397-403`). Enabled there: `tokeneconomizer@tokeneconomizer`, `token-optimizer@alexgreensh-token-optimizer` (`:398-399`).
+- Disabled for GM by local settings (as of 2026-11-30): vercel, expo, frontend-design, `caveman@caveman`, `context7@claude-plugins-official` (`.claude/settings.local.json:185-191`). The 2026-11-17 run recorded all five `ruflo-*@ruflo` plugins here; they are no longer listed.
+- Enabled for GM on 2026-11-17: 15 plugins, all with user scope in `C:/Users/Max/.claude/plugins/installed_plugins.json` (key `plugins`). With caveman and context7 now disabled, 13 remain (user-level settings not rechecked).
 - Installed but not enabled for GM: the six `C:\Autotrade` local-scope plugins (skill-creator, plugin-dev, math-proof, math-olympiad, session-report, claude-md-management) have no `enabledPlugins` entry at all, plus codex, effort-optimizer, and the disabled ones above.
 
 ## 2. Method for each enabled plugin
@@ -41,9 +45,11 @@
 
 Grand total (model-visible, skill + agent, deduplicated by kind and name): **71 entries, 15,884 description bytes, 1,098 name bytes.** No name is duplicated across plugins (h12_variants.py).
 
-Shares of 15,884 description bytes: caveman 28.2%; mattpocock 18.9%; superpowers 14.6%; static-analysis 11.6%; differential-review 4.4%; sharp-edges 3.7%; variant-analysis 3.6%; audit-context-building 3.2%; entry-point-analyzer 3.3%; token-optimizer 5.5%; humanizer 1.9%; semgrep-rule-creator 1.1%; TE and TO shares as listed; TE contributes 0 model-visible entries.
+With caveman now disabled (arithmetic from the table, not re-measured): 48 entries, 11,411 description bytes, 772 name bytes.
+
+Shares of 15,884 description bytes: caveman 28.2%; mattpocock 18.9%; superpowers 14.6%; static-analysis 11.6%; token-optimizer 5.5%; differential-review 4.4%; sharp-edges 3.7%; variant-analysis 3.6%; entry-point-analyzer 3.3%; audit-context-building 3.2%; humanizer 1.9%; semgrep-rule-creator 1.1%; tokeneconomizer 0% (no model-visible entries).
 
-Slash commands not in the total: 21 files (caveman 8, token-optimizer 2, tokeneconomizer 7, and one each in differential-review, entry-point-analyzer, insecure-defaults, semgrep-rule-creator). Their description bytes: caveman 595; tokeneconomizer 670; token-optimizer 257; the other four 61, 57, 316, 49.
+Slash commands not in the total: 21 files (caveman 8, token-optimizer 2, tokeneconomizer 7, and one each in differential-review, entry-point-analyzer, insecure-defaults, semgrep-rule-creator); 13 without caveman. Their description bytes: caveman 595; tokeneconomizer 670; token-optimizer 257; the other four 61, 57, 316, 49.
 
 ## 4. Caveman variants (h12_variants.py)
 - skills + agents, DMI excluded: 23 entries, 4,473 desc bytes, 326 name bytes.
@@ -58,7 +64,6 @@
 - token-optimizer 1,294: my model-visible 877 desc bytes (5 entries); with its 2 commands, 1,134 desc bytes. Not reproduced: **UNKNOWN**.
 - tokeneconomizer 1,310: my model-visible count is 0. Its 7 commands carry 670 desc bytes and 48 file-stem name bytes (718). Not reproduced: **UNKNOWN**. If Claude Code lists the commands, the earlier figure may count them; this is not verified.
 - Quote stripping: a first pass that kept the quote marks gave mattpocock 3,009 (vs 3,005) and superpowers 2,325 (vs 2,323). The difference is only quote characters.
-- Earlier pass missed root `SKILL.md` (humanizer) and `*.toml` commands (caveman 8 TOML commands). Both fixed in the final scan.
 
 ## 6. Plugin layout caveats
 - mattpocock manifest lists 28 skill paths; `skills/` holds 38 SKILL.md files. Whether the 10 unlisted folders load: **UNKNOWN** (manifest rule not verified against Claude Code source).
@@ -71,3 +76,5 @@
 
 ## 8. Combined
 Model-visible plugin entries (71, 15,884 desc bytes) plus top-level user skills (5, 2,395 desc bytes) = 76 entries, 18,279 desc bytes. Computed from the above, not measured in a live session.
+
+With caveman now disabled: 48 + 5 = 53 entries, 11,411 + 2,395 = 13,806 desc bytes (arithmetic only). Note `.claude/settings.local.json:199` sets `"skillListingBudgetFraction": 0.001`, which may limit how many of these are listed; its effect is NOT CHECKED.
```
