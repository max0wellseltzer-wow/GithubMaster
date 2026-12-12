I checked the note against its sibling notes H01, H03, H04, H05 and S02. The paths under `C:/Users/Max/...` and `C:\SLOPGITREPOS...` are on another machine, so I could not check them from this repo. The note has a few broken script paths, some text that S02.md already covers better, two counts that differ from S02.md, and no tag problems.

## Broken links
- The note has no `[[wiki]]` or markdown links. Its only references to repo files are the script paths at H02.md:6-10.
- `scratchpad/xp/h02_tree.py` and `scratchpad/xp/h02_json.py` do not exist in the repo. I also tried `workshop/scratchpad/xp/h02_tree.py`, which does not exist either.
- `h02_counters.py`, `h02_events.py` and `h02_keys.py`: NOT CHECKED one by one. They are probably missing too, since they share the same folder.
- H03.md:4 and H04.md:14 point to scripts in the session temp scratchpad, not the repo. H04 also includes its script code in full (H04.md:131-236). H02 does neither, so its "code is in these files" line points nowhere.
- The README citation at H02.md:75 (`...\0.1.0\README.md:821`) is outside the repo: NOT CHECKED.

## Tags
- No tag problem. Neither H02 nor H01, H03, H04, H05 or S02 has frontmatter or tags. Every note starts straight with an `# Hxx` heading.
- One difference from the other notes: they all end with a harness model-ID line (H01.md:61, H03.md:84, H04.md:129, S02.md:140), and H02 does not. I can't know H02's value, so the diff doesn't add one.

## Text that repeats another note
- **errors.log** (H02.md:58-60) repeats **S02.md:54-62**. S02 has the full three lines, the exact timestamps and the code path behind them.
- **bin/te** (H02.md:62-63) repeats **S02.md:9**. S02 also says what writes the file (`paths.ensure_launcher`) and that hooks don't use it.
- **Section 9 conclusions** (H02.md:73-75) repeat **S02.md:137**.
- **Repeats inside H02 itself:**
  - Lock counts appear at H02.md:24 and again at H02.md:70.
  - `.index.lock` being 0 bytes appears at H02.md:18 and again at H02.md:70.
  - "6 keys in `checked`" at H02.md:34 says the same thing as "`checked` (6 entries)" earlier on that line.

## Claims that no longer match the repo
- **H02.md:75** calls the meaning of `nudges` "not confirmed… CLAIMED". S02.md:47 confirms it from code: `nudges` counts loop-guard redirects (controller.py:383, fold.py:495).
- **H02.md:77** lists the meaning of `untool_applied` and the engine source as not checked. S02.md:45 and S02.md:6-13 now cover both. Only the `inject_max_facts` default is still open.
- **Count differences with S02** (the state was live, so these may just be later runs; I can't settle them):
  - GithubMaster session rows: 17 in H02.md:47, 18 in S02.md:46.
  - GithubMaster `events.jsonl`: 120 lines in H02.md:56, while S02.md:125 counts 133 `turn` events alone.
- **These do match S02:**
  - 13 non-empty `untool_applied` rows = 11 + 2 (S02.md:137).
  - autotrade-3 has 4 overhead rows and d19 has 2 (S02.md:125).
  - nudges total 2, injected_chars 0.
  - errors.log is 222 bytes, 3 lines.
- **H02's own sums add up:** 219 files / 3,214,919 bytes, 145 repo files, 174 ledger records, 1,154 items, 159 proposals.

## Diff

```diff
--- a/workshop/vaults/perm handoffs/2026-11-17_2136_84eac287_tokeneconomizer-caveman-cross/H02.md
+++ b/workshop/vaults/perm handoffs/2026-11-17_2136_84eac287_tokeneconomizer-caveman-cross/H02.md
@@ -4,3 +4,3 @@
 
-Scripts (code is in these files):
+Scripts (in the session scratchpad, not in the repo; their code is not reproduced in this note):
 - `scratchpad/xp/h02_tree.py`: tree, index.json shape, repos folder listing
@@ -33,3 +33,3 @@
 ## 3. index.json
-Top keys: `checked` (6 entries), `checkouts` (8 entries), `layout` (2). Repos: 6 keys in `checked` (`checked` values are timestamps). The `checkouts` values each hold a repo key and a `seen` time. The repo keys are not printed here (key names contain "KEY"; values redacted).
+Top keys: `checked` (6 entries, one per repo key; values are timestamps), `checkouts` (8 entries), `layout` (2). The `checkouts` values each hold a repo key and a `seen` time. The repo keys are not printed here (key names contain "KEY"; values redacted).
 Checkout paths: `C:\Autotrade`, `C:\Autotrade.3`, `C:\GithubMaster`, two worktrees under `C:\GithubMaster\.claude\worktrees\`, `C:\SLOPGITREPOS_andOtherpeoplesFormats`, `C:\Users\Max`, and a temp bench folder. Five repo folders exist under `repos/`. The SLOPGITREPOS key has no folder under `repos/`.
@@ -55,3 +55,4 @@
 Session JSON `judge_tokens` and `writer_tokens` are 0 in every file.
 Ledger line counts: 11, 85, 17, 67 (no unparsed lines); `events.jsonl` 74, 30, 120, 21.
+A later read in S02.md found 18 GithubMaster session rows (S02.md:46) and 133 GithubMaster `turn` events (S02.md:125), against 17 and 120 here. The state is live; the difference is not resolved.
 
@@ -58,7 +59,6 @@
 ## 5. errors.log
-3 lines, 222 bytes. Dates 2026-11-16T23:15:31 to 2026-11-17T03:26:56. One distinct message, three times:
-`sidecall claude: no reply (timed out after 180s)`
+3 lines, 222 bytes, one message three times (`sidecall claude: no reply (timed out after 180s)`). Full text, timestamps and the code path: S02.md:54-62.
 
 ## 6. bin/te
-205 bytes, text (shell script starting `#!/bin/sh`). Its single exec line runs `C:\SLOPGITREPOS_andOtherpeoplesFormats\TokenEconomizer-main\TokenEconomizer-main\plugin\scripts\te`. That target exists on disk (checked by existence only). The file says it was written at session start.
+205-byte `#!/bin/sh` shim whose exec line runs `C:\SLOPGITREPOS_andOtherpeoplesFormats\TokenEconomizer-main\TokenEconomizer-main\plugin\scripts\te` (target exists; existence check only). What writes it and what uses it: S02.md:9.
 
@@ -68,10 +68,7 @@
 - `hosts/claude/`: 1 file, 329 bytes, keys `tools` (list of 15), `claude_code_version` (2.1.323), `probed_at`.
 
-## 8. Locks
-`locks/claude/` has per-session lock files: 24 in run 1, 26 in run 2. Root `.index.lock` is 0 bytes.
-
-## 9. Has TE ever done these? (state only)
-- **Injected a fact:** the state shows no. `injected_chars` is 0 in all ledger records and `injection` is empty in all of them. No counter for facts exists.
-- **Applied a tool prune:** the state records it. `untool_applied` has 1,154 items across 13 session records, and `auto_applied` lists exist. The state does not show whether the session's tool list actually changed. That is UNKNOWN from the state alone.
-- **Issued a loop redirect:** the state records 2 `nudges` in one session. The meaning of `nudges` is not confirmed by the state. The plugin README names `spiral_nudges` as a setting (`C:\Users\Max\.claude\plugins\cache\tokeneconomizer\tokeneconomizer\0.1.0\README.md:821`). Treat the mapping as CLAIMED.
+## 8. Has TE ever done these? (state only)
+- **Injected a fact:** no. `injected_chars` is 0 in all ledger records and `injection` is empty in all of them. No counter for facts exists. Why (microskills off by default): S02.md:49.
+- **Applied a tool prune:** yes. `untool_applied` has 1,154 items across 13 session records, and `auto_applied` lists exist. What the field means in code: S02.md:45. Whether a session's visible tool list actually changed is UNKNOWN from the state alone.
+- **Issued a loop redirect:** yes, 2 `nudges` in one autotrade-3 session. S02.md:47 traces `nudges` in code to loop-guard redirects (controller.py:383, fold.py:495).
 
-Not checked: the engine source behind `bin/te`, the `inject_max_facts` default, and what `untool_applied` means in code (outside this task).
+Not checked: the `inject_max_facts` default. Engine location and the code meaning of the counters are in S02.md sections 1 and 3.
```

I removed the old section 8 (Locks) because its two facts are already in the table at H02.md:18 and H02.md:24, then renumbered "Has TE ever done these?" to section 8. I did not check whether any other note links to "H02 section 9", so that is NOT CHECKED.
