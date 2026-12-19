I couldn't list the folder (the Read tool only opens files), so I checked links by opening each target. Fixes are in the diff at the end. There is only one note called D3.md and it is the one in your path.

## Broken links

| Citation in D3 | Result |
|---|---|
| `OUT/d3/` (D3.md:5) | **Broken in the repo.** `OUT` is a temporary folder outside the repo (W2.md:3). `OUT/d3/probe.py` does not exist in this folder. The line also says "Five" scripts but names seven. |
| `benchGHM.py:251-310`, `:251-274`, `289-310` (D3.md:39, 51-52) | **Line numbers are out of date.** Lines 251-310 now hold `STACKS`, `install()` and `files()` (benchGHM.py:246-304). `run_hooks` is now at benchGHM.py:408-438 and `skill_lists` at benchGHM.py:521-542. |
| `S09:9` (D3.md:105) | **Wrong line.** S09:9 is blank. The total of 20,354,806 bytes is on S09.md:8. |
| FACTS:8-10, 23, 44-45, 48, 84, 88, 94, 152-153, 159 | All checked, all match. |
| H02:3, 39-56, 55, 58-60; H05:61-97; H07:9-21, 33; H08:3, 49, 124-132; S09:20, 53, 62; S11:24, 50-51; SHORTLIST:12 | All checked, all match. |
| benchGHM.py:9-10 ("about a cent and 20 seconds each") | Matches. |
| hooklab L5/L8 README, tax.py, meter.py, caveman-stats.js:369-377, C3, CROSS_BENCH invariant 4 | NOT CHECKED. These files live outside this repo (W2.md:7; D1.md:107). |

## Tags

D3 has no tags, frontmatter or `#tag`s. The other notes I opened (D1, D2, FACTS, S09, S11, SHORTLIST, H02, H05, H07, H08, W2) have none either. The only tag scheme in the folder is FACTS' `[me]/[agent]/[own]` (FACTS.md:1-2), and only FACTS uses it, so there is nothing to fix. One small difference: D1 cites FACTS as `F:n` (D1.md:4), while D3 and D2 use `FACTS:n`. I left that alone.

## Text that repeats another note

- **Native meters bullet (D3.md:56-59)** repeats FACTS.md:152-153 and D2.md:117-118 almost word for word: the `/usage`, `/skill-doctor` and `claude plugin details` list, and "None was run in this mission". The diff cuts it to a citation.
- **benchGHM bullet (D3.md:51-53)** repeats D2.md:119 and D1.md:105 (`run_hooks` / `skill_lists`). I kept it because it is the reuse D3 was asked to cite (W2.md:116), and only fixed the line numbers.
- Item 4 in section 8 (D3.md:139) restates D2.md:118 / S11.md:50-51. It is short and cited, so I left it.

## Claims that no longer match the repo

- **`durationMs` "UNKNOWN" (D3.md:92).** benchGHM now says "a transcript's durationMs is not a hook's own run time (perm handoff 2026-11-17)" (benchGHM.py:447-448).
- **Measuring a hook alone was left to hooklab L5 and a live run (D3.md:46-50, 117-120).** benchGHM now has `--meter <repo>` (benchGHM.py:25-26, 446-505). It runs each hook of a workspace on its own in a throwaway worktree and prints the median of 5 runs. It does run the hook commands, so it is still Max's decision.
- D1.md:57, D1.md:105 and D2.md:84, 119 have the same out-of-date `benchGHM.py:251-…` line numbers. They are outside this task and the diff does not touch them.

```diff
--- "a/workshop/vaults/perm handoffs/2026-11-17_2136_84eac287_tokeneconomizer-caveman-cross/D3.md"
+++ "b/workshop/vaults/perm handoffs/2026-11-17_2136_84eac287_tokeneconomizer-caveman-cross/D3.md"
@@ -3,3 +3,3 @@
-Design only. Nothing installed, wired or committed; no plugin program run. Five read-only probe scripts were
-run over records already on disk to show that each number can be read. They are in
-`OUT/d3/` (probe.py, hookms.py, marginal.py, probeA_B.py + probeA_before.py, probeF.py, probeRec.py).
+Design only. Nothing installed, wired or committed; no plugin program run. Seven read-only probe scripts were
+run over records already on disk to show that each number can be read. They were in the mission scratchpad
+`OUT/d3/` (OUT = W2.md:3, outside this repo) (probe.py, hookms.py, marginal.py, probeA_B.py + probeA_before.py, probeF.py, probeRec.py).
@@ -38,3 +38,3 @@
 | `<repo>/.claude/settings.local.json` | `permissions.deny`, file mtime | what the prune wrote, and when | probeA_B.py: 101 bare names, mtime 2026-11-16T21:34 |
-| benchGHM `run_hooks`, `skill_lists` | bytes at start, ms per tool call, listed description bytes in a clean workspace | the cost of a NEW piece before it ships | benchGHM.py:251-310 |
+| benchGHM `run_hooks`, `skill_lists` | bytes at start, ms per tool call, listed description bytes in a clean workspace | the cost of a NEW piece before it ships | benchGHM.py:408-438, 521-542 |
 
@@ -50,10 +50,10 @@
   medians it measured with nothing else running (README:11-13).
-- **benchGHM**: `run_hooks` (benchGHM.py:251-274, fastest of three, bytes printed, refusals) and `skill_lists`
-  (289-310, description bytes per enabled plugin from its files) measure any new piece from D1 before it ships.
-  The meter does not redo them; it measures what happened in real sessions.
+- **benchGHM**: `run_hooks` (benchGHM.py:408-438, fastest of three, bytes printed, refusals) and `skill_lists`
+  (benchGHM.py:521-542, description bytes per enabled plugin from its files) measure any new piece from D1 before it
+  ships. The meter does not redo them; it measures what happened in real sessions. `--meter <repo>`
+  (benchGHM.py:25-26, 446-505) now times each hook of a real workspace alone (median of 5 runs, throwaway
+  worktree) and prints a table: the per-hook floor this design took from L5. The meter should read it.
 - Wave-1 scripts: caveman's latest-row-per-session rule (H05:61-77, same as caveman-stats.js:369-377); TE ledger
   counters (h02_counters.py); read-only sqlite opening (H08:49).
-- Native meters to run FIRST (one command each, Max only; not run in this mission, FACTS:152-153): `/usage`
-  attribution by plugin and skill, `/skill-doctor` (per-skill cost and usage), `claude plugin details <name>`.
-  If `/skill-doctor` already reports use per plugin skill, the meter's CV.listing row duplicates it and should
-  read it rather than recompute.
+- Native meters to run FIRST (FACTS:152-153; one command each, Max only). If `/skill-doctor` already reports
+  use per plugin skill, the meter's CV.listing row duplicates it and should read it rather than recompute.
 
@@ -90,3 +90,3 @@
 Read the TE.hook wall figure as an upper bound: TE's PostToolUse median is 5,206 ms (hookms.py), against 383 ms for a
 bare Python start and 220-2,892 ms for GithubMaster's own hooks measured alone (L5 README:11-14). The PC was busy and
-many hooks run at once. Whether `durationMs` includes waiting time is UNKNOWN.
+many hooks run at once. A transcript's `durationMs` is not a hook's own run time (benchGHM.py:447-448).
@@ -104,3 +104,3 @@
 | E rent ledger | E is this meter | the table changes one decision (a class that a hand count did not give), and agrees with the hand counts (305 -> 0; nudges 2; mode-on sessions 0) | the native `/usage` plus `/skill-doctor` give the same rows, or two runs a week apart change no class | the table above was filled from records in this task, so the data exists |
-| F loop guard without a model | transcript loop candidates, joined with TO's and TE's loop events | loop candidates hold 1%+ of a session's context bytes in 20%+ of sessions, AND TO's 4 events miss most of them | under 0.1% of context bytes, or TO already catches what the rule finds | 7,944 error-run bytes / 20,354,806 (S09:9) = 0.04%: leans no on bytes. Repeated-call bytes and wall time not yet counted |
+| F loop guard without a model | transcript loop candidates, joined with TO's and TE's loop events | loop candidates hold 1%+ of a session's context bytes in 20%+ of sessions, AND TO's 4 events miss most of them | under 0.1% of context bytes, or TO already catches what the rule finds | 7,944 error-run bytes / 20,354,806 (S09:8) = 0.04%: leans no on bytes. Repeated-call bytes and wall time not yet counted |
 
@@ -117,4 +117,5 @@
 - **C, true delay.** Does a hook's `durationMs` hold up the turn, and how much is the busy PC's fault? Run: one
   throwaway repo, 20 scripted tool calls, TE enabled vs `enabledPlugins` false for that project, 3 repeats each
   = 6 runs, compare the turn's wall time. About $0.06 and a few minutes on haiku. It runs TE's plugin, so it
-  is Max's decision (RULES 1).
+  is Max's decision (W2.md:12, RULES 1). Each hook's own time, with no session, is now `benchGHM.py --meter <repo>`
+  (benchGHM.py:25-26, 446-505); it runs every hook command, TE's included, so the same rule applies.
```
