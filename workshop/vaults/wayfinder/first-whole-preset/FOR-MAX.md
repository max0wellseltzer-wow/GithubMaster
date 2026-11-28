# For Max: what the 2026-11-24 build plan leaves to you

Written 2026-11-28 by the DOCS package of the build plan (branch ghm/docs). Nothing below is applied; each line
waits for your word. Marks: seen live / measured / read / not checked, with date and CLI version.

## Your decisions, by plan item

| item | what is yours |
|---|---|
| 3 cache-handoff fix pack | what a session on the 5-minute cache should do instead of the 50-minute note (built default: silent plus a note by code; env overrides) |
| 5 the right note | the layout guard is copied into workspaces and checks its own hash: installed copies change only when you re-apply (command below) |
| 10 cold-return guard (fork F6) | whether a hook may hold your typed prompt at all, whether it is ever on by default, its floor and its wording; it ships in no preset and is not installed in GithubMaster |
| 12 E1: handoff, compaction, nothing | the verdict on compact.window in lean-long; how much usage to spend past the haiku pilot and first sonnet rounds; the opus/fable confirm at 300,000 (about $80 list) |
| 13 PreCompact and PostCompact arms | whether a handoff may ever refuse a compaction by default; whether compact.window stays in lean-long beside the handoff (open gate) |
| 15 subagent start text | the hook entries in .claude/settings.json are yours to edit (diff below) |
| 16 subagents.lean | whether it joins lean-long in place of the env lever; the reader's model; the default cap |
| 17 doctor | the doctor hook's path in your settings file (see the diff notes) |
| 19 reads.outline (fork F7) | whether it moves into lean-long (it is in lean-deep only) and which mode is the default |
| 20 trim.pointer | taking BASH_MAX_OUTPUT_LENGTH out of lean-long, or swapping to bashOutputMaxChars, on the rows |
| 21 handoff-long draft | whether it exists as a preset, its 400,000 window and idleCompaction false; lean-long's judged/outside text fixes are proposed only |
| 23 the note's graph block | wikilinks against the house markdown-link style; any edit to the existing perm handoffs notes |
| 26 skill listing | the 0.03 budget is your closed ruling; the new fact and table are below. No preset value changes, and no plugin or skill is cut or set name-only, without your word |
| 27 plan meter | one run on your PC; the three-load calibration (several plan points, a quiet account) |
| 30 gate | 'Keep 8' send-backs stands; no line is added to config/checks.txt |
| 31 checkup | README.md's doubled presets row and missing stacks are a proposed diff; lean-deep naming reads.once is your ruling, not a fault |
| 32 replay | promoting the replay scripts to replayGHM (fork F5) |
| 33 E1 follow-up arms | the usage spent |
| 34 tool-result clearing | CLAUDE_CODE_EXTRA_BODY is an undocumented door, ignored from project settings; the result is a lead only and nothing ships without your word |
| 35 /handoff, /resume | the end-of-session hold stays off until you turn it on; whether the commands duplicate the mattpocock handoff skill you use |
| 36 where handoffs go | the folder per repo and the vault's name; nothing is set for GithubMaster |
| 37 wake probe | running it once in the desktop app's Code tab |
| 38 agent.lead | the tool cut is closed (tools.lean in lean-long, deny.tools in solo-recall); this is a third stackable only |
| 39 your rulings, pulled by code | every row; you accept them by hand |
| 40 these pages | closing or reopening a ticket (23-what-a-compaction-costs.md is opened as a question, status open); the 0.03 value; the practices rows; the evidence rule proposed in MAP.md |

Items 1, 2, 4, 6, 7, 8, 9, 11, 14, 18, 22, 24, 25, 28, 29 leave you nothing to decide.

## Prepared diff for .claude/settings.json

State on 2026-11-28 (read in the file on branch claude/festive-pascal-q7zel7): the five doubled hooks are already
gone (commit aff53f3, "GithubMaster's own hooks run once each"), and the doctor hook already runs from
`$CLAUDE_PROJECT_DIR`, not a C:/ path. On your PC check that your copy matches after a pull (not checked there).
Two changes are left, below:

1. The SessionStart `graph_map.py` entry still prints the code graph's map at start: 15,863 bytes (seen live
   2026-11-28, `echo '{}' | python -S -B loadout/kits/graphify/graphify.base+map/graph_map.py | wc -c`), though
   lean-long says it leaves "graphify's map at start (cards do it)".
2. `GHM_HANDOFF_DIR` is absent. Without it the handoff goes to the first of docs/80-sessions/handoffs,
   brain/handoffs, handoffs that the repo has (read in idle_handoff.py on branch ghm/handoff): `handoffs/` here.
   The line below only makes that explicit; the folder's name and place are yours (item 36).

```diff
--- a/.claude/settings.json
+++ b/.claude/settings.json
@@ -263,15 +263,6 @@
         "hooks": [
           {
             "type": "command",
-            "command": "python -S -B \"$CLAUDE_PROJECT_DIR/loadout/kits/graphify/graphify.base+map/graph_map.py\"",
-            "timeout": 1800
-          }
-        ]
-      },
-      {
-        "hooks": [
-          {
-            "type": "command",
             "command": "python -S -B \"$CLAUDE_PROJECT_DIR/loadout/kits/rtk/rtk.base/rtk_guard.py\" --start",
             "timeout": 1800
           }
@@ -380,7 +371,8 @@
     "CLAUDE_CODE_FILE_READ_MAX_OUTPUT_TOKENS": "8000",
     "MAX_MCP_OUTPUT_TOKENS": "8000",
     "GHM_HOME": "/home/user/GithubMaster",
-    "CLAUDE_CODE_IDLE_COMPACT_MIN_TOKENS": "100000"
+    "CLAUDE_CODE_IDLE_COMPACT_MIN_TOKENS": "100000",
+    "GHM_HANDOFF_DIR": "handoffs"
   },
   "enabledPlugins": {
     "caveman@caveman": true,
```

Checked 2026-11-28: `git apply --check` accepts it on that branch and the result parses as JSON. Not checked: a
session started with it applied.

Seen in the same file, for your judgment, not in the diff: compaction fires at 257,600 (window 300,000 at this
host's 92%), under cache.handoff's 270,000 size trigger, with idleCompaction true (see
23-what-a-compaction-costs.md); `CAVEMAN_DEFAULT_MODE: ultracave` is set though lean-long lists it as left out;
`GHM_HOME` is the cloud path /home/user/GithubMaster.

## Re-applying the layout guard (item 5)

Installed copies of loadout/guards/layout/guard.py change only when re-applied (read in code, 2026-11-28; not run):

```
python <GithubMaster>/loadout/starts/seed/seed.base/seed.py <repo> --update               # a seeded repo (.claude/guard.py)
python <GithubMaster>/loadout/guards/layout/layout.project/install.py <repo>              # a project workspace (.claude/hooks/session_guard.py)
```

## The 0.03 table (item 26)

Read in the binary, 2026-11-24, CLI 2.1.331 (research note r22): the listing budget in characters is
SLASH_COMMAND_TOOL_CHAR_BUDGET if set, else floor(context window x 4 x skillListingBudgetFraction), and the
fraction's default is 0.01 ("Raise to opt in to higher per-turn context cost"). So 0.03 is three times the default
allowance, not a cap under it. 69 preset and piece files in loadout set 0.03, 5 set 0.01 (counted 2026-11-28).

| skillListingBudgetFraction | 200,000 window | 1,000,000 window |
|---|---|---|
| 0.01 (the CLI's default) | 8,000 chars | 40,000 chars |
| 0.03 (lean-long and most presets) | 24,000 chars | 120,000 chars |

Over budget, the least-used skills fall to their name only; names always stay (read in code). Whether the
listing in your sessions is over 1%, so that 0.03 makes it larger, is not measured (plan item 26 measures it).
Ticket 10: the listing is 7.3% of all prompt tokens read (measured on your transcripts, 2026-11-23).
