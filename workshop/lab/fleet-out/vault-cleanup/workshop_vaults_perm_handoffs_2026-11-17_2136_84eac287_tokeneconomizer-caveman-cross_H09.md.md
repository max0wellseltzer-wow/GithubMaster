# H09 tidy-up: link check, tags, repeats and outdated claims

I read the note, its sibling notes H01, H03, H05 and H11, and the repo copies of `.claude/settings.json`, `.claude/settings.local.json` and `.git/info/exclude`. The note has drifted a lot from the current repo, so most of the diff is dated "Now" notes. Each one keeps the 2026-11-17 finding and adds what the repo shows today.

## Links
- The note has no markdown links or wiki-links.
- It refers to H01, H03, H05 and H11 by name. All four files exist.
- **H03/H05:** H09:39 says the CV and TO hooks "come from plugin hooks.json" and that H01/H03/H05 cover them. That is only partly right:
  - H01:11 covers TE's `hooks/hooks.json`.
  - H03:7-13 shows CV's hooks are in `plugin.json`, not a hooks.json.
  - H05:1 is about CV state, not TO.
- **C:/ paths:** none of the Windows paths in sections 1–8 could be checked from here. NOT CHECKED.

## Tags
- H09 has no frontmatter or tags. H01, H03, H05 and H11 have none either, so there is nothing to fix.
- H02, H04, H06–H08 and H10: NOT CHECKED.

## Repeats
- **H09:61 and H11:** H09:61 repeats the 101/0 claim "from the brief, not checked". H11:16-17 is the actual status output: GithubMaster has a non-empty list, and the graphify worktree shows `applied: -`. H11:8 says the count is UNKNOWN, so the 101 figure is not confirmed there. The diff replaces the line with a pointer to H11.
- **H09:89 and H11:16:** H09:89 repeats tool names from H11:16. This overlap is minor and I left it.

## Problems inside the note
- **H09:30:** "other 37" plus cowork makes 38, but the row says 39 entries.
- **H09:45 vs H09:46:** H09:45 puts the env block at lines 4-18, and H09:46 puts `skillListingBudgetFraction` at line 4. Both cannot be right.
- **H09:85:** the "last write (08:40:55)" time does not appear in any table row.

## Claims that no longer match the repo
| H09 claim | Repo now |
|---|---|
| GM has 3 enabledPlugins and TE/CV/TO are "-" (H09:21-32) | 7 entries; TE and TO are true, caveman is false (.claude/settings.json:396-404) |
| GM.local has ruflo x5 set to False (H09:27, 90) | No ruflo entries; 5 entries, all false (.claude/settings.local.json:185-191) |
| GM.local outputStyle is not set (H09:42) | `"Concise"` (.claude/settings.local.json:196) |
| GM env is RTK_SUPPRESS_HOOK_WARNING only, at line 122 (H09:47) | 11 names at .claude/settings.json:383-395 |
| No env name mentions token optimizer (H09:49) | `TOKEN_OPTIMIZER_READ_CACHE_MODE`, plus CAVEMAN_* names (.claude/settings.json:386-388) |
| GM.local holds 101 deny entries (H09:77) | 153 entries (.claude/settings.local.json:4-156), and the file now also has env and hooks |
| TE's comment is in .git/info/exclude:8-9 (H09:84) | No TE comment; `/.claude/settings.local.json` is at line 10 |
| GM settings.json has 17 deny entries, hooks at lines 50-109, proven-config.json beside it (H09:87) | 149 deny entries (lines 5-153); hooks at lines 168-382; `.claude/proven-config.json` does not exist |
| Two worktree settings.local.json files (H09:78-79) | Both files no longer exist |

```diff
--- a/workshop/vaults/perm handoffs/2026-11-17_2136_84eac287_tokeneconomizer-caveman-cross/H09.md
+++ b/workshop/vaults/perm handoffs/2026-11-17_2136_84eac287_tokeneconomizer-caveman-cross/H09.md
@@ -29,4 +29,6 @@
 | cowork-plugin-management@synced | False | - | - | False | False |
-| other 37 "@synced" / "@claude-plugins-official" entries in Autotrade files | - | - | - | all False (39 entries) | all False (13 entries) |
+| other "@synced" / "@claude-plugins-official" entries in Autotrade files (37 + cowork = 38, not the 39 counted; which is right: NOT CHECKED) | - | - | - | all False (39 entries) | all False (13 entries) |
 
 Raw output of the table script (section 10, plugins.py) lists 26 user entries, 3 GM entries, 5 GM.local entries, 39 Autotrade entries, 13 Autotrade.local entries. Autotrade.3 and autotrade.2 and brain have no enabledPlugins.
+
+Now (2026-11-30): GM settings.json enabledPlugins has 7 entries: tokeneconomizer True, token-optimizer True, caveman@caveman False, caveman@githubmaster False, frontend-design/expo/vercel False (.claude/settings.json:396-404). GM settings.local.json has 5, all False (vercel, expo, frontend-design, caveman@caveman, context7) and no ruflo entries (.claude/settings.local.json:185-191). The GM and GM.local columns above are the 2026-11-17 state.
@@ -38,3 +40,3 @@
 - statusLine: `python -S -B C:/Users/Max/.claude/statusline.py` (line 147)
-No TE, CV or TO hooks appear in any settings file. Their hooks come from plugin hooks.json (not read here; H01/H03/H05 cover them).
+No TE, CV or TO hooks appear in any settings file. TE's hooks are in its plugin's hooks/hooks.json (H01:11); CV's are in its plugin.json, not a hooks.json (H03:7-13). Where TO's hooks are: NOT CHECKED.
 
@@ -41,3 +43,3 @@
 ## 4. (c) outputStyle
-- User: `"Concise"` (C:/Users/Max/.claude/settings.json:251). GM, GM.local, Autotrade, Autotrade.3: not set.
+- User: `"Concise"` (C:/Users/Max/.claude/settings.json:251). GM, GM.local, Autotrade, Autotrade.3: not set (2026-11-17). Now GM.local sets `"Concise"` (.claude/settings.local.json:196); GM settings.json still has none.
 
@@ -46,4 +48,4 @@
-- Top-level compaction/context keys (user): skillListingBudgetFraction 0.03 (line 4), autoCompactWindow 150000 (line 266), autoCompactEnabled false (line 318), idleCompaction false (line 319).
-- GM settings.json env: RTK_SUPPRESS_HOOK_WARNING "1" (line 122). Worktree copy: same.
+- Top-level compaction/context keys (user): skillListingBudgetFraction 0.03 (line 4; clashes with the env block at lines 4-18 above, so one line number is wrong: NOT CHECKED), autoCompactWindow 150000 (line 266), autoCompactEnabled false (line 318), idleCompaction false (line 319).
+- GM settings.json env (2026-11-17): RTK_SUPPRESS_HOOK_WARNING "1" (line 122). Worktree copy: same. Now: 11 names at .claude/settings.json:383-395 (RTK_SUPPRESS_HOOK_WARNING, GHM_OWNER, CAVEMAN_DEFAULT_MODE "ultracave", CAVEMAN_REINFORCE, TOKEN_OPTIMIZER_READ_CACHE_MODE, BASH_MAX_OUTPUT_LENGTH, CLAUDE_CODE_FILE_READ_MAX_OUTPUT_TOKENS, MAX_MCP_OUTPUT_TOKENS, GHM_HOME, CLAUDE_CODE_IDLE_COMPACT_MIN_TOKENS, GHM_HANDOFF_DIR); top-level autoCompactEnabled true, idleCompaction true, autoCompactWindow 300000 (:425-427). GM settings.local.json now has its own env (12 names, .claude/settings.local.json:171-184) and top-level keys incl. autoCompactWindow 333000 and skillListingBudgetFraction 0.001 (:192-199).
 - Autotrade settings.json env: names BASH_MAX_OUTPUT_LENGTH, CLAUDE_CODE_DISABLE_GIT_INSTRUCTIONS, CLAUDE_CODE_DISABLE_TERMINAL_TITLE, CLAUDE_CODE_ENABLE_PROMPT_SUGGESTION, CLAUDE_CODE_SUBAGENT_EFFORT, CLAUDE_CODE_SUBAGENT_MODEL, PYTEST_ADDOPTS. Top-level: idleCompaction, precomputeCompactionEnabled.
-- No env name mentioning tokeneconomizer, token optimizer or TO in any file read.
+- No env name mentioning tokeneconomizer, token optimizer or TO in any file read (2026-11-17). Now GM settings.json has TOKEN_OPTIMIZER_READ_CACHE_MODE, CAVEMAN_DEFAULT_MODE and CAVEMAN_REINFORCE (.claude/settings.json:386-388).
@@ -60,3 +62,3 @@
 ## 8. Extra: where a tool prune is written, and who wrote the 101 entries
-Claim from the brief (not checked by me, not run): tokeneconomizer status says 101 tools applied for C:/GithubMaster and 0 for the graphify worktree. Label: CLAIMED.
+Status output for these paths is in H11:16-18 (GithubMaster: non-empty `applied:` list; graphify worktree: `applied: -`). H11:8 leaves the count UNKNOWN, so the brief's "101" is still CLAIMED.
 
@@ -81,2 +83,4 @@
 Record file: C:/Users/Max/.tokeneconomizer/repos/githubmaster-1822d08cfc/claude/untool_applied.json (5185 bytes). Its by_path has GM's path (101) and the multi-agent worktree path (14). No graphify path. This matches the CLAIMED 101/0 split.
+
+Now (2026-11-30): GM settings.local.json holds 153 deny entries (.claude/settings.local.json:4-156), not 101, and also carries env, hooks and other top-level keys (:171-439), so it is no longer TE's permissions-only form. Both worktree settings.local.json files in the last two rows no longer exist (read: file not found). The TE record file now: NOT CHECKED.
 
@@ -84,7 +88,7 @@
-- The 101 GM entries: attributed to TE. Set equal to TE's record; the five local files (rows above) match TE's exact JSON form (json.dump indent=2 with CRLF, as Windows Python writes it); and .git/info/exclude:8-9 holds TE's exact comment line.
-- The multi-agent worktree's first 101 deny entries are a copy of the GM list in the same order. TE then appended its own 14 (its record). So the copy came before TE's last write (08:40:55). Who copied: UNKNOWN. No evidence I found says which step copies the file.
+- The 101 GM entries: attributed to TE. Set equal to TE's record; the five TE-recorded local files (rows above) match TE's exact JSON form (json.dump indent=2 with CRLF, as Windows Python writes it); and .git/info/exclude:8-9 held TE's exact comment line (2026-11-17). Now .git/info/exclude has no TE comment; `/.claude/settings.local.json` is at line 10 (.git/info/exclude:10).
+- The multi-agent worktree's first 101 deny entries are a copy of the GM list in the same order. TE then appended its own 14 (its record). So the copy came before TE's last write (time 08:40:55 is not in any row above; source NOT CHECKED). Who copied: UNKNOWN. No evidence I found says which step copies the file.
 - The graphify worktree's 101 entries are an identical copy with no TE record. Its file is git-ignored through the shared `.git/info/exclude` (git check-ignore: `.git/info/exclude:9`). Writer: UNKNOWN (the copy is the likely source, same as the multi-agent case).
-- GM settings.json (17 deny: Edit/Write of config/checks.txt, twins-allowed.txt, .githooks/pre-commit, .claude/settings.json, .mcp.json; Bash rtk run/bypass; git commit --no-verify) is not in TE's record and is not TE's JSON form (it has `$schema`). It looks kit-written: its hooks point at `loadout/` (lines 50-109) and proven-config.json exists beside it. Exact writer UNKNOWN.
+- GM settings.json (17 deny on 2026-11-17: Edit/Write of config/checks.txt, twins-allowed.txt, .githooks/pre-commit, .claude/settings.json, .mcp.json; Bash rtk run/bypass; git commit --no-verify / -n; git config core.hooksPath) is not in TE's record and is not TE's JSON form (it has `$schema`, .claude/settings.json:2). It looks kit-written: its hooks point at `loadout/`. Now: those 17 are at .claude/settings.json:5-21 of 149 deny entries (:5-153, incl. tool names such as ListAgents, ListPlugins, SearchSkills); hooks are at :168-382; .claude/proven-config.json does not exist. Exact writer UNKNOWN.
 - C:/Autotrade/.claude/settings.json.bak-tokendiet-2026-10-29 (3 deny) and settings.local.json.bak-tokendiet-* exist, dated before TE's Autotrade record. Writer UNKNOWN; not analysed further.
 - Entries in the 101 list: ccd_* (session/sidebar/window tools), claude-in-chrome, scheduled-tasks, terminal, mcp-registry, ListAgents, ListPlugins, ListSkills, SearchSkills, SendMessage, SendToProject, SendToProjectContext, FetchInboxMessage. These are tool names only.
-- The `enabledPlugins` in GM settings.local.json (ruflo x5 False) is not a TE key (TE writes only permissions.deny). Writer UNKNOWN.
+- The `enabledPlugins` in GM settings.local.json (ruflo x5 False on 2026-11-17; now vercel, expo, frontend-design, caveman, context7 all False, .claude/settings.local.json:185-191) is not a TE key (TE writes only permissions.deny). Writer UNKNOWN.
```

## What I could not check
- **Windows and plugin files:** everything under `C:/Users/Max`, `C:/Autotrade*`, `C:/brain` and `C:/SLOPGITREPOS…`. That covers `denylist.py`, `installed_plugins.json` and the TE record file. NOT CHECKED.
- **Worktree settings.json:** H09:12 lists the worktree's settings.json, but only its settings.local.json is confirmed gone. NOT CHECKED.
- **Other sibling notes:** tags in H02, H04, H06–H08 and H10. NOT CHECKED.
