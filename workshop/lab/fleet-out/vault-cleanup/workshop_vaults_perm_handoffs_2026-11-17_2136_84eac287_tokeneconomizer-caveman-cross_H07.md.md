No tags and no links are broken, so the diff has two content fixes. Nothing in the note could be checked against the repo, because every claim describes files under `C:/Users/Max/...`, not repo contents.

## Links
The note has no links: no `[[...]]` and no `[...](...)` anywhere in H07.md:1-53. There was nothing to check.

## Tags
- H07 has no frontmatter and no tags (H07.md:1).
- The sibling notes I opened have none either: H01.md:1, H02.md:1, H03.md:1, H04.md:1, H05.md:1, H06.md:1, H08.md:1, H09.md:1. They all start straight with a `# Hxx ...` heading.
- So H07 already matches its folder. No tag change.
- NOT CHECKED: any other files in the folder (H10, H11, or an index note). I could not list the directory.

## Text that repeats another note
- **H06.md** already counts the GithubMaster folders.
  - H07.md:3 says "280 files, including the worktree folders".
  - H06.md:18 says "5 groups, 280 files, 178,045,198 bytes".
  - The diff points H07 to H06 §1.
- **H06.md** also ran the same transcript scan at a different moment, and its counts differ:
  - lines: 599,793 in H06.md:32 vs 599,397 in H07.md:24
  - distinct assistant message ids: 58,629 vs 58,592 in H07.md:26
  - sessions: 273 vs 272 in H07.md:32
  
  H07 does not mention this. The diff adds a caveat, using the live-file growth H07 already notes (H07.md:46).
- The closing model-ID line (H07.md:52) is a convention every note in the folder uses (e.g. H01.md:61, H08.md:149). It stays.

## Claims checked
- **Arithmetic: everything adds up.**
  - All row: 169,090 + 312,898,457 + 13,783,774,607 + 54,012,122 = 14,150,854,276, matching H07.md:32.
  - GM row: 5,416 + 22,417,852 + 426,224,081 + 4,296,957 = 452,944,306, matching H07.md:33.
  - Cache-excluded denominators 367,079,669 and 26,720,225, and the shares 14.71% and 16.08%, match H07.md:36-37.
  - Usage entries: 164,333 − 13,801 = 150,532, matching H07.md:25-26.
- **Wrong as written:** H07.md:49 says "Cache reads dominate all totals (97%)". The GM row is 94.10% (H07.md:33), so 97% only fits the All row (97.41%). The diff fixes this.
- **NOT CHECKED:** everything about the outside data — the transcript counts, the schema, and the 1,478 → 1,479 file change (H07.md:6-7, 24-26, 46). These are under `C:/Users/Max/.claude/projects`, outside this repo.

## Diff

```diff
--- a/workshop/vaults/perm handoffs/2026-11-17_2136_84eac287_tokeneconomizer-caveman-cross/H07.md
+++ b/workshop/vaults/perm handoffs/2026-11-17_2136_84eac287_tokeneconomizer-caveman-cross/H07.md
@@ -1,6 +1,6 @@
 # H07 transcript token shares
 
-Scope: every .jsonl under C:/Users/Max/.claude/projects (streamed line by line). "GM" = project folders whose name contains "GithubMaster" (280 files, including the worktree folders). Raw counts only, no prices.
+Scope: every .jsonl under C:/Users/Max/.claude/projects (streamed line by line). "GM" = project folders whose name contains "GithubMaster" (the same 280 files as the folder census in H06 §1). Raw counts only, no prices.
 
 ## Schema (checked on one line)
 - Assistant entries: `message.usage` holds `input_tokens`, `cache_creation_input_tokens`, `cache_read_input_tokens`, `output_tokens`, plus other keys (`output_tokens_details`, `iterations`, `service_tier`, etc.).
@@ -44,9 +44,10 @@
 
 ## Caveats
 - The scan was not a frozen snapshot. The folder had 1,478 files at first count and 1,479 at the scan (new file: `C--GithubMaster--claude-worktrees-graphify-meaning-storage-design-df8efc/agent-a73396...jsonl`). The live session file 84eac287-... was also growing during the run. Totals may include a partial last line of a live file; none failed to parse.
+- H06 §3 scanned the same files at a different moment and got 599,793 lines, 58,629 distinct assistant message ids and 273 sessions (here: 599,397, 58,592 and 272). The gap fits the live growth above. Its prefilter and session rule also differ, so the two sets of counts are not interchangeable.
 - Entries without usage (13,801) are excluded from token sums.
 - Last-occurrence de-duplication assumes the final copy of a message id holds the final counts. Not verified against other copies.
-- Cache reads dominate all totals (97%), so the "output share" in the grand total is small by construction. Use the cache-excluded figure for output comparison.
+- Cache reads dominate both totals (97.41% All, 94.10% GM), so the "output share" in the grand total is small by construction. Use the cache-excluded figure for output comparison.
 - Sessions are keyed by sessionId; subagent files may share or have their own ids. Not separated.
 - Raw token counts only. No prices computed.
 - Harness-reported model ID: claude-haiku-5-5.
```

The new caveat says the prefilter and session rule differ between the two scans. That rests on H06.md:28 (prefilter on `"assistant"`, `tool_use` or `command-name`) and H06.md:78 (sessionId taken from assistant records only), compared with H07.md:13 and H07.md:17.
