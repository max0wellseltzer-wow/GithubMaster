I found no broken links and no tag mismatches to fix. The changes are some overlap with H07, numbers that don't match H07's, and a few small edits inside H06 itself. None of H06's claims point at a file in this repo, so I couldn't check them against the repo.

## Links
- H06 has no wikilinks or markdown links (H06.md:1-91), so none can be broken.
- It names script and output files: `h06/census_out.txt`, `h06/scan_result.json` and the scripts (H06.md:5, 26, 80-87). They all live under a Windows temp folder (`C:/Users/Max/AppData/Local/Temp/...`, H06.md:80). `h06/scan_result.json` is not next to the note in the vault (that read failed: "File does not exist"). The temp-folder paths themselves: NOT CHECKED, because they are not in this repo.

## Tags
- H06 has no tags or frontmatter. The other notes I opened have none either: H01:1, H02:1, H03:1, H04:1, H05:1, H07:1, H08:1, H09:1 and H10:1 all start straight with a `#` heading. Nothing to make consistent. I didn't check for notes numbered above H10 or for other files in the folder (NOT CHECKED).

## Text that repeats another note
- **H07** counts the same transcript folder again. It repeats 1,479 files (H07:23 vs H06:7), 280 GithubMaster files (H07:3 vs H06:18) and 19 GithubMaster sessions (H07:33 vs H06:33). Four figures disagree with H06 because the folder was still growing during the scans (H07:46):
  - lines: 599,397 (H07:24) vs 599,793 (H06:32)
  - unique message ids: 58,592 (H07:26) vs 58,629 (H06:32)
  - sessions: 272 vs 273 (H07:33 vs H06:32)
  - GithubMaster ids: 2,699 vs 2,736 (H07:33 vs H06:33)

  H07:46 also says 1,478 files at first count, while H06:7 says "the brief said about 1,472". The diff adds a caveat that points to H07 instead of copying its text.
- The "Harness model ID" section (H06:89-91) is the same closing line found in H07:52, H08:148-149, H04:127-129 and H01:61. Each note is a separate agent's report, so I left it.

## Small fixes inside H06
- The tool lists say they are top entries but are out of order: Skill 202 comes before Glob 424 (H06:39), and Skill 43 before WebFetch 61 (H06:41).
- H06:69 says "not counted as invocations" and then "These are mentions in text, not invocations." in the same sentence group. The diff keeps only the first.

## Claims vs repo
Every figure in H06 comes from transcripts on `C:/Users/Max/.claude/projects` and from scripts in the temp folder, not from files in this repo. NOT CHECKED. The only checks I could make were inside the note, and these totals add up: the Agent model counts sum to the Agent call count (ALL 1,243, GM 317; H06:39,41,49), and the caveman rows sum to the union figures 19 and 15 (H06:59-65).

```diff
--- a/workshop/vaults/perm handoffs/2026-11-17_2136_84eac287_tokeneconomizer-caveman-cross/H06.md
+++ b/workshop/vaults/perm handoffs/2026-11-17_2136_84eac287_tokeneconomizer-caveman-cross/H06.md
@@ -36,9 +36,9 @@
 
 ## 4. Tool names (raw counts; top entries, ALL)
 
-Bash 36,937; Read 10,163; Edit 8,909; Write 8,719; PowerShell 7,187; Grep 3,546; WebFetch 2,369; WebSearch 1,942; Agent 1,243; SubagentHandback 959; SendMessage 679; Skill 202; Glob 424. The full list is in scan_result.json.
+Bash 36,937; Read 10,163; Edit 8,909; Write 8,719; PowerShell 7,187; Grep 3,546; WebFetch 2,369; WebSearch 1,942; Agent 1,243; SubagentHandback 959; SendMessage 679; Glob 424; Skill 202. The full list is in scan_result.json.
 
-GithubMaster: Bash 2,945; Read 1,139; Edit 798; Grep 509; Write 461; Agent 317; Skill 43; WebFetch 61; WebSearch 33.
+GithubMaster: Bash 2,945; Read 1,139; Edit 798; Grep 509; Write 461; Agent 317; WebFetch 61; Skill 43; WebSearch 33.
 
 ## 5. Skills, agents, slash commands
 
@@ -66,7 +66,7 @@
 
 tokeneconomizer and token-optimizer: zero matches as tool name, Skill, Agent type or slash command, in ALL and in GithubMaster.
 
-Raw substring hits (rawcount.py, any record type, not counted as invocations): 633 lines contain "tokeneconomizer", 962 "token-optimizer", 22 "token_optimizer", 2,142 "token optimizer", 1,980 "caveman". These are mentions in text, not invocations.
+Raw substring hits (rawcount.py, any record type, not counted as invocations): 633 lines contain "tokeneconomizer", 962 "token-optimizer", 22 "token_optimizer", 2,142 "token optimizer", 1,980 "caveman".
 
 Tool-input mentions (tekey.py): 428 pre-filtered lines hold a tool_use whose input contains a TE or TO name (286 assistant, 142 api-request-blob). Assistant tool_use blocks by name: Bash 122 (8 sessions), Read 54 (2), Grep 31 (1), Write 27 (6), Agent 14 (2), Edit 8, SubagentHandback 7, Glob 3, WebFetch 2, plus 2 others. These are paths or commands that touch the plugin folders, not calls to the plugins.
 
@@ -76,6 +76,7 @@
 - Lines not pre-filtered were not parsed. Their absence of the target names is shown only by the raw substring counts in section 6.
 - A raw Grep count over the transcripts timed out and was discarded. The Python count replaces it.
 - Session count is distinct sessionId on assistant records, not on all records.
+- The transcript folder was live during the scan. H07 scanned the same 1,479 files and got different counts: 599,397 lines, 58,592 message ids, 272 sessions, GM 2,699 ids (H07, "Counters" and "Results"). H07 also saw 1,478 files at first count. Use H07 for token totals and this note for tool counts; do not mix the two.
 
 ## Scripts (C:/Users/Max/AppData/Local/Temp/claude/233f0306938c1df5/84eac287-d278-444a-a20f-8ea23c3bcc45/scratchpad/xp/h06/)
 
```
