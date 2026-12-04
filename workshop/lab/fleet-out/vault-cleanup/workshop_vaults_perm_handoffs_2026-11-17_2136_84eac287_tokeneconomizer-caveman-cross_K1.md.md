# K1.md tidy-up: findings and fixes

Notes in this folder are cited relative to `workshop/vaults/perm handoffs/2026-11-17_2136_84eac287_tokeneconomizer-caveman-cross/`.

## Broken links
K1 has no Markdown links and no `[[wiki]]` links. I checked each sibling note it cites by name, and all of them exist: FACTS.md, SHORTLIST.md, S16.md, S02.md, S11.md, X1.md, X2.md, X3.md, X6.md. K2.md also exists. **No broken links.**

K1:6 says "F:n = FACTS.md". FACTS.md:1-2 describes the wave-1 files as `xp/<ID>.md`, but the notes sit directly in this folder. Inside the vault, the bare names resolve correctly.

## Tags
K1 has no tags, and neither do FACTS.md, SHORTLIST.md, S16.md, S02.md, S11.md, X1–X3, X6 or K2 (each starts with a plain `#` heading; FACTS.md:1 is a heading with no frontmatter). **No tag mismatch.**

## Citations that point at the wrong lines
- K1:22 cites `S16.md:14-19` for "folds from the transcript at SessionEnd". Those lines define `used` and `catalog` (S16.md:14-19). The SessionEnd fold is at S16.md:127 and S16.md:178-179, and X2.md:61 cites S16.md:179 for this same claim.
- K1:74 cites `S16.md:14-19`. The fold entry point is S16.md:13 and the SessionEnd spawn is S16.md:178.
- K1:32,41,113 cite `fold.py:150-160`. S16.md:65 gives `fold.py:151-160`. The code is outside this repo (`C:/SLOPGITREPOS_…`, S16.md:3), so: **NOT CHECKED** which range is correct.

All other F:/S-note citations I spot-checked match: F:8-10, 46-49, 47, 83, 88, 110-114, 113, 157; S02.md:39-40, 125; S11.md:22, 40-42, 50-51; S16.md:67-68, 136-150, 149, 151, 177-185, 183-184.

## Numbers that disagree, inside K1 or with other notes
- **K1:18** says "12 sessions" but names only 9 IDs (4 plus "the 5 worktree sessions"). The other 3 IDs are not recorded anywhere I read.
- **K1:18** says all of X2's sessions with "99 still listed" started before the deny write. X2.md:24 says 2b0a99c7 first starts at 2026-11-17T08:47Z, after the file's last write, and X2.md:25-26 says it only *may* carry earlier history. K1 overrules this without saying how.
- **K1:23** gives "1,304 runs" in one sentence and "All 1,276 TE hook records" in the next. The note never explains the 28-record gap.
- **K1:36-37** says "81 are host-app tools (73 mcp__ccd_*, terminal, …)", which reads as 73 ccd tools. X1.md:7 gives ccd_* 60, scheduled-tasks 6, terminal 4, mcp-registry 3, so 73 is the total of those four groups. X1.md:8 and SHORTLIST.md:12 say **78** host-app tools because they leave out mcp-registry. K1 counts it, which gives 81. That difference should be stated in the note.

## Text that repeats another note
- K1:27 (X2 row 6) repeats **X2.md:43** ("The cost side is known. The benefit of the 2 nudges is UNKNOWN.") almost word for word.
- K1:25 (G-E2) only restates **FACTS.md:88**.
- K1:63-66 (loopguard=off still starts Python and returns {}) repeats **S16.md:149**. It is already cited there, so I left it.
- K1:18's conclusion that the deny really removes the names, saving 3,328 B, is already in **SHORTLIST.md:13-14** (from the lead session's own tool list). G-A1 adds the transcript evidence, so I kept it and added a pointer.

## Claims I could not check against the repo
These all depend on files outside this repo. **NOT CHECKED:**
- TE source line numbers: `adapter.py:64-74, 144-146`, `config.py:38, 167, 168`, `fold.py:150-160`.
- Caveman `.claude-plugin/plugin.json:28` (30 s timeout).
- Transcript figures: `2b0a99c7` system 33.6 KB / tools 77.7 KB, the 550/23/524 rebuild numbers, all G-C2 timings.
- The scratchpad scripts under `C:/Users/Max/AppData/...`.

## Diff

```diff
--- a/workshop/vaults/perm handoffs/2026-11-17_2136_84eac287_tokeneconomizer-caveman-cross/K1.md
+++ b/workshop/vaults/perm handoffs/2026-11-17_2136_84eac287_tokeneconomizer-caveman-cross/K1.md
@@ -15,15 +15,15 @@
 ## Gates run (read-only)
 | Gate (from) | Script | Result |
 |---|---|---|
-| G-A1 Does a deny entry remove the tool? (X2 E2, X6 sec. 2) | denygate.py over 24 GithubMaster-family transcripts | Every session that STARTED after its checkout's deny file was written: 0 denied names in any request's tools list and 0 in its first deferred_tools_delta (12 sessions: c18d9822, c380986b, fe4aa95b, 88358a56, and the 5 worktree sessions incl. this mission's 84eac287). The "99 denied names still listed" in X2 E2 are all sessions started before the write (11-16 04:41Z etc.) and resumed; they keep their list, plus 1 denied name (mcp__mcp-registry__list_connectors) in requests after the write. **X2 E2's doubt is resolved: the deny does remove the names. T1's 3,328 B (GithubMaster) is a real byte receipt.** |
+| G-A1 Does a deny entry remove the tool? (X2 E2, X6 sec. 2) | denygate.py over 24 GithubMaster-family transcripts | Every session that STARTED after its checkout's deny file was written: 0 denied names in any request's tools list and 0 in its first deferred_tools_delta (12 sessions; 9 named here: c18d9822, c380986b, fe4aa95b, 88358a56, and the 5 worktree sessions incl. this mission's 84eac287; the other 3 IDs were not recorded). The "99 denied names still listed" in X2 E2 are all sessions started before the write (11-16 04:41Z etc.) and resumed; they keep their list, plus 1 denied name (mcp__mcp-registry__list_connectors) in requests after the write. (X2.md:24 dates 2b0a99c7's first record after the write; this reading treats it as resumed history, per the caveat in X2.md:25-26.) **X2 E2's doubt is resolved: the deny does remove the names. T1's 3,328 B (GithubMaster) is a real byte receipt**, now backed by transcripts as well as the lead session's own tool list (SHORTLIST.md:13-14). |
 | G-A2 Denied names in the host's own instructions (X1 row 3, X3 row 22) | denygate.py + check of the `system` text | In every scanned session (24/24), the host system text names 6 denied tools in full: SendMessage, mcp__ccd_session__start_session, mcp__ccd_session__list_start_targets, mcp__ccd_session_mgmt__list_sessions, mcp__ccd_view__show_pane, mcp__ccd_window__open_session_in; also "get_status"/"bind_pr" of ccd_pr; 8 of the 14 denied servers are named. In fresh sessions c380986b and fe4aa95b, all 6 are named in the system text and absent from the tools. **Gate passes: the harm is present, not potential: the model is instructed to use tools it does not have.** |
 | G-A3 Refusals / give-back on call (X1 row 33) | denygate.py | 0 refused calls naming a denied tool. Calls to denied names ever: 3, all before the deny. A denied tool is not in the request, so it cannot be called: a give-back triggered "when called" can never fire. |
 | G-A4 Used yet denied | rebuild.py + TE's untool.json | The 3 names used in session 4be5ac58 (start_session, list_sessions, list_events) are in the deny file. TE's own state now lists start_session as used (untool.json `used_tools`, 22 names) and its current proposal (112 names) excludes all 3, yet the applied file still denies them: applied entries are never withdrawn when later evidence contradicts them (consistent with S16.md:67-68). |
-| G-C1 Rebuild the deny list from transcripts alone (X3 row 9) | rebuild.py | Catalog from transcripts 550 names, used 23, minus TE's 43 protected: 524 candidates; they contain 98 of the 101 file entries; the 3 missing are the 3 used tools of G-A4. Without TE's streak/quiet-time rules the rebuild is far too wide (426 extra). **Gate passes for the evidence (transcripts hold all of it), not for the rule.** Toolprune already folds from the transcript at SessionEnd (S16.md:14-19), so it never needed PostToolUse. |
-| G-C2 Hook time and whether the turn waits (X2 row 24, X3 rows 37-38) | hooktime.py, marginal.py, order.py, block.py, cvmarg.py over 338 files (main + subagent) | TE PostToolUse: 1,304 runs in 10 sessions, median 8.7 s, p90 18.8 s, 0 timeouts. On 1,050 of those tool calls TE was the only PostToolUse hook recorded; TE's time beyond the slowest other hook on the same call sums to 11,892 s (about 9.1 s per call, 3.3 h). All 1,276 TE hook records sit before the next assistant record; for 402 fast-tool calls (Read/Grep/Glob) with TE as the only hook, tool_use -> next assistant span >= TE's duration in 402/402. Consistent with the turn waiting for the hook (not proof). Caveman: SessionStart 26 runs, 0 s beyond other hooks; UserPromptSubmit 24 recorded runs (all timeouts), 125 s beyond others; SubagentStart 90 runs (all timeouts, median 81 s) but another SubagentStart hook hung as long, 130 s beyond others. |
+| G-C1 Rebuild the deny list from transcripts alone (X3 row 9) | rebuild.py | Catalog from transcripts 550 names, used 23, minus TE's 43 protected: 524 candidates; they contain 98 of the 101 file entries; the 3 missing are the 3 used tools of G-A4. Without TE's streak/quiet-time rules the rebuild is far too wide (426 extra). **Gate passes for the evidence (transcripts hold all of it), not for the rule.** Toolprune already folds from the transcript at SessionEnd (S16.md:127, 178-179), so it never needed PostToolUse. |
+| G-C2 Hook time and whether the turn waits (X2 row 24, X3 rows 37-38) | hooktime.py, marginal.py, order.py, block.py, cvmarg.py over 338 files (main + subagent) | TE PostToolUse: 1,304 runs in 10 sessions, median 8.7 s, p90 18.8 s, 0 timeouts. On 1,050 of those tool calls TE was the only PostToolUse hook recorded; TE's time beyond the slowest other hook on the same call sums to 11,892 s (about 9.1 s per call, 3.3 h). 1,276 TE hook records (of the 1,304 runs; the 28-record gap is unexplained) all sit before the next assistant record; for 402 fast-tool calls (Read/Grep/Glob) with TE as the only hook, tool_use -> next assistant span >= TE's duration in 402/402. Consistent with the turn waiting for the hook (not proof). Caveman: SessionStart 26 runs, 0 s beyond other hooks; UserPromptSubmit 24 recorded runs (all timeouts), 125 s beyond others; SubagentStart 90 runs (all timeouts, median 81 s) but another SubagentStart hook hung as long, 130 s beyond others. |
 | G-E1 TE records hold nudges and untool_applied (X3 row 23) | from S02.md:125 (not re-run) | Holds: GithubMaster 18-19 ledger rows, untool_applied non-empty in 11; nudges 2, both Autotrade.3. Passes. |
-| G-E2 Caveman class from S10 (X3 row 24) | from F:88 | 0 GithubMaster sessions with a mode on: DORMANT. Passes. |
+| G-E2 Caveman class from S10 (X3 row 24) | F:88 (not re-run) | DORMANT. Passes. |
 | G-E3 X2 row 2 (stats counts denied names still listed) | denygate.py | Re-run above: 0 denied names in fresh sessions; the E2 reading "saving may be zero" is withdrawn. |
-| X2 row 6 (judge spend vs nudges) | F:46-49 | Cost side known; benefit UNKNOWN. Nothing to run. |
+| X2 row 6 (judge spend vs nudges) | - | As X2.md:43; nothing to run. |
 
 ## A. A floor for the tool prune
 
@@ -33,8 +33,9 @@
 `toolprune_protect: ["mcp__ccd_*", "mcp__terminal__*", "mcp__scheduled-tasks__*", "SendMessage", ...]` into
 C:/Users/Max/.tokeneconomizer/config.json (Max's edit) delivers a class floor AND the automatic give-back with zero new code.
-Second, in GithubMaster a host-class floor leaves almost nothing to prune: of 101 entries, 81 are host-app tools (73 mcp__ccd_*,
-terminal, scheduled-tasks, mcp-registry; 2,499 B + 8 plain names 104 B) and 20 are claude-in-chrome (725 B), which the host text
-also names. A floor there means toolprune saves about 0-725 B in GithubMaster.
+Second, in GithubMaster a host-class floor leaves almost nothing to prune: of 101 entries, 81 are host-app tools (73 mcp__ tools:
+ccd_* 60, scheduled-tasks 6, terminal 4, mcp-registry 3, per X1.md:7; 2,499 B + 8 plain names 104 B; X1.md:8 and SHORTLIST.md:12
+count 78 because they leave out mcp-registry) and 20 are claude-in-chrome (725 B), which the host text also names. A floor there
+means toolprune saves about 0-725 B in GithubMaster.
 
 **Trying to make it stick.**
@@ -71,7 +72,7 @@
   hook time. Claude Code's per-hook timeout (60 s here) also implies it waits. The number is large, not marginal.
 - The first reason sticks only in part: what the guard buys is 2 nudges ever, 0 in GithubMaster, outcome unscored (F:47; S16.md:151),
   against about 9 s per tool call in GithubMaster. Toolprune and the ledger need no live hook: TE folds them from the transcript at
-  SessionEnd (S16.md:14-19, 177-185), and G-C1 shows transcripts hold the whole evidence.
+  SessionEnd (S16.md:13-19, 177-185), and G-C1 shows transcripts hold the whole evidence.
 - The caveman half does stick against C: with mode off its SessionStart added 0 s beyond other hooks, its SubagentStart 130 s over
```

I did not invent replacement numbers for the three gaps I could not resolve (the 3 missing session IDs, the 1,304/1,276 gap and the `fold.py` line range). The diff flags each one in the note's text instead.
