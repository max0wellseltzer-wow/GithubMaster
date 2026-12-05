I found no broken links and no tag mismatches. I'm proposing three fixes: an arithmetic error, a passage that repeats H09, and claims that no longer match the repo's current settings file.

### Broken links
- The note has no wiki-links or Markdown links, so there was nothing to check. In-text mentions of other notes (H09, H10) are not links.
- The paths it quotes (`C:/Users/Max/...`, `C:\Autotrade`, ...) are on Max's Windows machine, not in this repo. NOT CHECKED.

### Tags
- H11 has no tags, and neither do its sibling notes H01, H09, H10 and H12 (each starts with a plain `# Hnn ...` heading: H01.md:1, H09.md:1, H10.md:1, H12.md:1). They are consistent, so no change.
- I could only read the notes named here. I can't list folders, so any other notes there are NOT CHECKED. There is no README.md or H13.md in the folder.

### Text that repeats another note
- **H09.md** §8 already covers the 101 vs 0 split in tools applied (H09.md:61, :81, :95). It explains why the graphify worktree shows `applied: -`: TE's record `untool_applied.json` has no entry for that path, even though its settings file holds a copy of the same 101 denials (H09.md:79, :81).
- H11 Discrepancy 1 (H11.md:38) restates that split and calls it unexplained ("path-dependent"). The fix replaces it with a short pointer to H09.

### Claims that no longer match the repo
- **Arithmetic:** 4.8 + 34.9 + 100.3 + 0.912 = 140.912, so the total is ≈140.9M, not 141.0M (H11.md:30).
- **The repo has moved:** the GithubMaster checkout is now `/home/user/GithubMaster`, not `C:\GithubMaster`. Its settings file sets `"GHM_HOME": "/home/user/GithubMaster"` (.claude/settings.local.json:182).
- **The GithubMaster tool list has changed:** the row lists FetchInboxMessage among the GithubMaster applied tools (H11.md:16). The current `permissions.deny` list (.claude/settings.local.json:3-157) does not contain FetchInboxMessage. It still contains ListAgents (:108), ListPlugins (:111), ListSkills (:112) and SearchSkills (:123). The list now also has non-tool entries such as `Read(./.env)` (:4) and git force-push denies (:11+). It is no longer only TE's 101 tool names.
- **The worktrees:** there is no `.claude/settings.local.json` under `.claude/worktrees/graphify-meaning-storage-design-df8efc/` or `.claude/worktrees/multi-agent-system-design-2b34f0/` in this checkout. Whether the worktree folders exist at all is NOT CHECKED.
- I did not touch the TE status figures themselves (sessions, tokens, turns). They come from that session's output and from `index.json`, neither of which is in the repo. NOT CHECKED.

### Diff

```diff
--- a/workshop/vaults/perm handoffs/2026-11-17_2136_84eac287_tokeneconomizer-caveman-cross/H11.md
+++ b/workshop/vaults/perm handoffs/2026-11-17_2136_84eac287_tokeneconomizer-caveman-cross/H11.md
@@ -6,6 +6,8 @@
 Source of paths: `C:/Users/Max/.tokeneconomizer/index.json` lines 11-42 (`checkouts`, 8 paths). Existence checked with `test -d`: all 8 exist. Two entries (`multi-agent-system-design-2b34f0`, `graphify-meaning-storage-design-df8efc`) are worktrees of GithubMaster; TE maps them to the same state folder as GithubMaster (`githubmaster-1822d08cfc`). Note: the status output does not report one consistent view across those three paths (see Discrepancies).
 
+Later check (2026-11-30): this repo is now checked out at `/home/user/GithubMaster` (`.claude/settings.local.json:182`, `GHM_HOME`), not `C:\GithubMaster`. The `C:\` paths below are as of the 2026-11-17 run. Neither worktree has a `.claude/settings.local.json` in this checkout.
+
 Figures below are copied from each command's output. Tool names are shortened per the brief. The `applied` tool count was NOT computed by script, so it is UNKNOWN here.
 
 ## Table
@@ -27,7 +29,7 @@
 - Distinct state folders reporting: 6 (the GithubMaster state is counted once; its three paths repeat its figures).
 - Sessions folded (distinct state folders, excluding history): 5 + 7 + 17 + 0 + 5 + 0 = 34 (script not run; arithmetic from the table).
 - Plus history sessions read: 78 (Autotrade) + 62 (Max) = 140, as CLAIMED by TE.
-- Effective tokens: 4.8M + 34.9M + 100.3M + 0.912M ≈ 141.0M (sum of rounded displayed figures; approximate).
+- Effective tokens: 4.8M + 34.9M + 100.3M + 0.912M ≈ 140.9M (sum of rounded displayed figures; approximate).
 - Plugin overhead: 18.9k + 50.0k = 68.9k (approximate).
 - Microskills facts injected: 0 in every repo (CLAIMED by TE status, "0 fact(s) injected at session start").
 - Tools ever pruned: yes, CLAIMED. The `applied:` list is non-empty for Autotrade, Autotrade.3, GithubMaster (main path run), the multi-agent worktree run and Max. The total count is UNKNOWN (not script-counted).
@@ -35,8 +37,9 @@
 
 ## Discrepancies and caveats
 
-1. The GithubMaster state folder is reported with different `applied:` lists depending on the `--cwd` path. The graphify worktree run shows `applied: -`, while the GithubMaster run and the multi-agent worktree run show non-empty lists. The status is path-dependent, so the figures above are CLAIMED by TE and not verified against the state files (not read, per the brief).
+1. The `applied:` list differs by `--cwd` path (graphify worktree `-`; GithubMaster and multi-agent worktree non-empty). H09 §8 explains why: TE's record `untool_applied.json` is keyed by settings-file path and has no graphify entry, though that worktree's file holds a copy of the same 101 denials. Not repeated here.
 2. The Autotrade, Autotrade.3, and Max outputs carry a `note:` line saying the session is recorded under GithubMaster. This is TE's own claim.
 3. The bare repo's history import was still in progress at run time, so its figures are incomplete.
 4. Nothing was executed except the allowed status command. No file was edited.
+5. The GithubMaster `applied:` list in the table is out of date. The current `.claude/settings.local.json` deny list (lines 3-157) has no `FetchInboxMessage`. ListAgents, ListPlugins, ListSkills and SearchSkills are still there (lines 108, 111, 112, 123). The list now also holds non-tool denies (for example `Read(./.env)`, line 4).
```
