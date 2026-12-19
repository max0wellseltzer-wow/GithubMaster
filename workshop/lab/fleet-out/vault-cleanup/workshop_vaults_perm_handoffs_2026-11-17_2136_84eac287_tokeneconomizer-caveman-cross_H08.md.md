# H08 tidy-up: what needs fixing

**Links:** H08 has no wikilinks or markdown links, so there are no broken links. Its only cross-reference is "H09 covers the env block" (line 122), and that holds: H09 has an env section (H09.md:44-49).

**Tags:** H08 has no frontmatter or tags. The sibling notes I read (H01, H05, H06, H07, H09, H10) have none either. Nothing to fix.

**Text that repeats another note:**
- **Repeats H09.** Line 122 says the live values of the feature variables are unknown and points to H09. H09 has already answered it: "No env name mentioning tokeneconomizer, token optimizer or TO in any file read" (H09.md:49). H08 should give that result and cite it.
- **Repeats H08 itself.** The "Parse and read failures" section (lines 142-146) restates line 55 (the 4,096 B files that fail to open, the 3-vs-4 errors, the 7 empty DBs) and line 3 (counts drifting between reads). It can be cut down to pointers.

**Claims that no longer match the repo:**
- Line 140 names `C:\GithubMaster\workshop\bench\bench.py`. That file is gone: `workshop/bench/bench.py` does not exist. The bench script is now `workshop/bench/benchGHM.py` (workshop/bench/benchGHM.py:1-6), and H10 also refers to it that way (H10.md:48). The codemap event itself is historical TO data, so the path stays as recorded with a note added.

**Places where H08 contradicts itself (flagged, not resolved):**
- Line 17 says about 30 lock/lease files. Line 43 counts 67 `.candidate-*`, 18 `.lease`, 2 `.reclaim-*` and 1 `.stale-*` in the main store alone (88 total).
- Line 47 says 178 `.db` files, but line 43 counts `.db` 176 in the main store. Line 44 lists no `.db` files in the checkpoints root and line 45 lists none in backups.
- Line 132 says bash_compress_pipeline might be MEASURED "if counts come from actual tokenizer runs". Line 127 already shows they come from bytes ÷ 4 (`coverage_funnel.py:104`).
- Line 10 puts `quality-cache-*.json` in the `.claude/token-optimizer` root. Line 105 puts them under `config/` and `data/` of the data root. NOT CHECKED: I can't reach the live files to say which is right.

**NOT CHECKED:** All plugin code references (`archive_result.py`, `coverage_funnel.py`, `bash_compress_hook.py`, `lean_resume_carry.py`, `read_cache.py`, `measure.py`, `configuration.mdx`) and every data figure. They are under `C:/Users/Max/...`, outside this repo. I also didn't read sibling notes H02, H03, H04 or H11, so I can't rule out overlap with those.

```diff
--- a/workshop/vaults/perm handoffs/2026-11-17_2136_84eac287_tokeneconomizer-caveman-cross/H08.md
+++ b/workshop/vaults/perm handoffs/2026-11-17_2136_84eac287_tokeneconomizer-caveman-cross/H08.md
@@ -14,7 +14,7 @@
 Two levels deep, data root (sizes from the script below):
 - `data/`: `session-store/` 255 files, 29,180,765 B; `tool-archive/` 384 files, 3,771,702 B; `codemap/` 3 files, 675,840 B; `diagnostics/` 1 file, 46,119 B; `logs/` 3 files, 18,363 B; `read-cache/` 26 files, 54,409 B; `status-bar/` 37 files, 24,293 B; `keepwarm-owner-*` 19 files of about 41 B; top-level `transcript-index.db` 94,273,536 B, `trends.db` 1,785,856 B, `dashboard.html` 2,570,037 B, `dashboard-server.py` 47,934 B, `compaction_sizes.json` 63,498 B.
 - `config/`: `config.json` 372 B, `settings_heal/` 6 files, 12,300 B, many `*.candidate-*` lease files (about 166 B each).
-- About 30 files are `.candidate-`, `.reclaim-`, `.stale-` or `.lease` artefacts (lock/lease files, 160 to 170 B each).
+- `.candidate-`, `.reclaim-`, `.stale-` and `.lease` artefacts (lock/lease files, 160 to 170 B each): 88 in the main store by the extension counts below (67 + 2 + 1 + 18). An earlier figure of "about 30" did not match those counts.
 
 Script used for the totals and the 15 largest files (code condensed):
 ```
@@ -44,7 +44,7 @@
 Checkpoints root (453): `.json` 189, `.candidate-*` 130, `.md` 104, extensionless 19, `.qlease` 11.
 Backups (2): `.html` 1, `.json` 1.
 
-## 2. SQLite databases (178 `.db` files, excluding lock candidates)
+## 2. SQLite databases (178 `.db` files, excluding lock candidates; the extension count above gives 176 in the main store, unresolved)
 
 Script (condensed): open each `.db` with `sqlite3.connect("file:"+p+"?mode=ro", uri=True)`; list tables from `sqlite_master`; `pragma table_info`; `select count(*)`; group by table-and-column signature.
 
@@ -102,7 +102,7 @@
 - `data/structural_baseline.json` (701 B): keys `schema`, `ts`, `components`, `immutable`.
 - `config/settings_heal/heal_log.jsonl`: 3 records (keys action, key_count, key_set, timestamp, withheld_keys).
 - `data/status-bar/compactions-<session>.json` (14 files, 134 to 192 B): keys `path`, `size`, `count`.
-- `config/quality-cache-<session>.json` and 20 `data/quality-cache-*.json` (4.2 to 84 KB): quality-score records with about 53 to 68 keys each (score, grade, compactions, signals, ...).
+- `config/quality-cache-<session>.json` and 20 `data/quality-cache-*.json` (4.2 to 84 KB): quality-score records with about 53 to 68 keys each (score, grade, compactions, signals, ...). (Section 1 places `quality-cache-*.json` in the `.claude/token-optimizer` root instead; location unresolved.)
 - `data/logs/`: 3 files, 18,363 B; `data/userpromptsubmit_diagnostics.log` 70,190 B; `data/sessionstart_diagnostics.log` 19,314 B (not parsed; log files).
 - Not checked: `data/` lines of `*.writing` (34 files) and `checkpoints/*.md`.
 
@@ -119,7 +119,7 @@
 
 - The data-folder `config/config.json` does NOT say which features are on. It contains only welcome/probe flags.
 - Feature switches are environment variables documented with defaults at `C:/Users/Max/.claude/plugins/cache/alexgreensh-token-optimizer/token-optimizer/5.13.71/docs-site/src/content/docs/reference/configuration.mdx:42-52`, for example `TOKEN_OPTIMIZER_BASH_COMPRESS` (enabled), `TOKEN_OPTIMIZER_READ_CACHE` (enabled), `TOKEN_OPTIMIZER_READ_CACHE_MODE` (`soft_block`), `TOKEN_OPTIMIZER_LOOP_DETECTION` (enabled), `TOKEN_OPTIMIZER_QUALITY_NUDGES` (enabled), `TOKEN_OPTIMIZER_STRUCTURE_MAP` (off). These defaults are CLAIMED by the docs.
-- The live values of these variables in this session are UNKNOWN from these files. H09 covers the env block in settings.json.
+- No settings file sets any of these variables: H09 section 5 found no env name mentioning token optimizer or TO in any settings file read. So the documented defaults apply unless set in the shell environment (not checked).
 
 ## 6. How the savings are computed (code, CLAIMED method)
 
@@ -129,7 +129,7 @@
 - `read_cache.py:869-913` writes `delta_read` and other events with `net_saved`; `read_cache.py:1751` is the `delta_read` call. The DB has no `delta_read` rows.
 - `measure.py:6766` comment: "_get_savings_summary relocates the event_type to the estimated tier" (CLAIMED by the code's own comment). `measure.py:6862` and `:7004`: behavioral savings are labelled "estimated".
-- MEASURED is the difference of two observed counts; I found no savings figure in these tables built that way, except bash_compress_pipeline if counts come from actual tokenizer runs (not shown). Treat all as ESTIMATED unless proven otherwise.
+- MEASURED is the difference of two observed counts; I found no savings figure in these tables built that way. bash_compress_pipeline counts come from bytes divided by 4 (`coverage_funnel.py:104`, above), so they are ESTIMATED too. Treat all as ESTIMATED.
 
 ## 7. TO's own recorded overhead
 
@@ -137,13 +137,11 @@
 
 ## 8. GithubMaster-specific numbers
 
-`trends.db` has no project column in `savings_events` or `compression_events`. `session_log` has a `project` column but I did not sum it by project; UNKNOWN for a GithubMaster-only split. The `session-store` DB for 84eac287-d278-444a-a20f-8ea23c3bcc45 (this session, 1,105,920 B) and the `codemap` event with `command` `outline` on C:\GithubMaster\workshop\bench\bench.py exist, but no savings figure is tied to them.
+`trends.db` has no project column in `savings_events` or `compression_events`. `session_log` has a `project` column but I did not sum it by project; UNKNOWN for a GithubMaster-only split. The `session-store` DB for 84eac287-d278-444a-a20f-8ea23c3bcc45 (this session, 1,105,920 B) and the `codemap` event with `command` `outline` on C:\GithubMaster\workshop\bench\bench.py exist, but no savings figure is tied to them. (That path no longer exists in the repo; the bench script is now `workshop/bench/benchGHM.py`.)
 
 ## Parse and read failures
-- Some session-store DBs (4,096 B each; 3 or 4 depending on run) fail read-only open ("attempt to write a readonly database"). Reason not determined.
-- 7 session-store DBs are 0 bytes or have no tables (empty).
-- Live-written DBs changed between reads (see the note at the top).
+- Session-store open errors, empty DBs and the count drift: see section 2 (session-store bullet) and the note at the top.
 - `*.candidate-*`, `*.lease`, `*.qlease`, `*.reclaim-*` and `*.stale-*` lock files were not parsed.
 
 ## Model
```
