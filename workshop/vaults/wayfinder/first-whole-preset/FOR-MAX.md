# For Max: what was built, what is proven, and what waits on you

Written 2026-11-28 by the DOCS finisher (branch ghm/docs-end, on ghm/integration 3de8caf).
Nothing on this page is applied. Each decision waits for your word.

**Update, 2026-11-28, lead session (after this page was written):**
- Question 1 is answered: you said "merge gate". GATE is merged (f701537). Its skip of unchanged checks was seen
  live by the wave 1 verifier (run B: second stop, the check did not run again).
- Question 2 is done: all five wave 3 branches and this page are merged (bb9c586, be17a25, df46628, 959aaf5),
  then master again (0efaf05). The gate passed after each. So where this page says "not merged", read "merged",
  and the usage.txt line numbers below have moved: find a row by its time (`t`) and its sheet.
- Questions 3 to 13 still wait on you.

## How to read this page

- Every number names its row or its run. A row is one line of `workshop/bench/usage.txt`.
- The wave 3 rows are on five branches that are not merged yet. A row is named as branch and line number.
  After a merge the line numbers move. Find the row again by its time (`t`) and its sheet.
- Marks: **seen live** (a session ran and was watched), **read** (in code, docs or the binary), **not checked**.
- Evidence words: one run is a lead. Three runs are a range. Six or more paired rounds are a measure.
  Nothing below is a measure yet.
- Costs are list-price dollars. They are not your plan usage. Your plan usage was not read in any run:
  every wave 3 row carries `plan_void: "null meter"` (the meter is null on this login).
- All wave 3 runs used haiku, CLI 2.1.332, in throwaway folders. Haiku proves that a mechanism works.
  It does not prove the size of a saving on the model you use.

## What was built

1. Wave 1, merged in 7451d8c and 8c058b0: the bench fixes, cache.handoff's fix pack, the state packet, the
   doctor, reads.outline, trim.pointer's byte budget, subagents.lean, checkup, replay fixes, and the bench tools
   pair_verdict, memory_plant, plan_meter, wire_stub, cli_levers, hook_canary and wake_probe.
2. GATE (branch ghm/gate, 9f51ab8) is not merged. It changes check_gate.py and island_check.py and adds
   preflightGHM.py (3 files, 504 lines added). It waits on you: question 1.
3. Wave 2, merged in 0029ce6 and 3de8caf: settings_merge limits and `setting()`, `presetGHM.py live`, the stacks,
   agent.lead, the handoff-long draft preset (loadout/presets/experiments/handoff/handoff-long.json), README and maps.
4. Wave 3, five branches, not merged:
   - ghm/run-idle f58ece6: the cold return in 7 minutes, 3 seeds x 4 ways, and 3 bench fixes.
   - ghm/run-e1 0bdc7b3: E1 (handoff, compaction, nothing), 2 seeds. Results page 21-e1.md there.
   - ghm/run-e1b ad4a6eb: E1's follow-up arms, seed 1. Results page 21-e1b.md there.
   - ghm/run-clear b31166f: tool-result clearing at a cold return, 3 rounds, and the sheet clear-exam.toml.
   - ghm/run-proofs 7f341bd: one-run proofs of wave 1 mechanisms, and three fixes (below).

## What is proven live, with the number

The cold return (ghm/run-idle, usage.txt lines 3458-3577; a range, 3 seeds):
- Setup: about 100,000 tokens of conversation, a 5-minute cache, 400 seconds idle, then one question.
- Staying, with no cut: the first request after the gap wrote 100,179 tokens to the cache (line 3464, cold).
  With a shared prefix still warm it wrote 71,883 and 72,294 (lines 3471, 3478). Whole run $0.06-0.08.
- `/compact` after the gap: it sent 71,329 / 72,031 / 71,692 tokens as plain input (lines 3560, 3568, 3576).
  Whole run $0.06. So compacting after the gap does not avoid the cold cost.
- A handoff note written by the session, then `/clear`: the return wrote 36,662 cold (line 3511), and 8,448 and
  8,453 with the prefix warm (lines 3520, 3529). Writing the note cost $0.015-0.016 (lines 3509, 3518, 3527).
  Whole run $0.03.
- Recall out of 15: handoff 15, 15, 15. Staying 15, 15, 14. Compact 15, 14, 15. Note written by code 12, 14, 13.

E1 on a small talk (ghm/run-e1, usage.txt lines 3458-3475; a lead, 2 seeds, about 38,000 tokens):
- Recall out of 15: handoff 15 and 15. Compact 15 and 14. No note at all 5 and 5.
- Cost per run: handoff $0.0093 twice. Compact $0.0069 and $0.0070. No note $0.0060 and $0.0068.
- So when nothing went cold, compaction was about a quarter cheaper than the handoff for the same recall.

E1 follow-up (ghm/run-e1b, usage.txt lines 3458-3538; a lead, one run per arm):
- Leaving any one of the handoff note's 15 sections out still recalled 15/15.
- Leaving out the "By code" block recalled 14/15.
- `/compact` with one sentence of instructions recalled 15/15 at $0.0072. The whole note cost $0.0185.
- A note written late, by `idle_handoff.py finish` on the ended transcript, recalled 15/15 and passed the
  closing check. It cost $0.0180 in all, $0.0105 of that for the note's own run (line 3534 and its sheet c-late).
- No cut at all, quizzed at about 87,000 tokens: 15/15 (line 3532).

Tool-result clearing at a cold return (ghm/run-clear, exp 20261128-150644-s0, lines 3460-3483; a range, 3 rounds):
- The return's prompt was about 44,800 tokens against about 60,030 when staying: 25% less.
- The API reported 19,124-19,134 tokens cleared each time (lines 3463, 3471, 3479).
- Recall 18/18 for both. The cleared arm re-ran 1-2 commands to get the cleared results back.
- The handoff arm recalled 15/18. Its first round lost the three codes said in talk (line 3467).

When compaction fires (seen live by this page's writer, six one-turn haiku runs, $0.0024 each):

| window | override unset | 92 | 70 |
|---|---|---|---|
| 100,000 | 67,000 | 67,000 | 56,000 |
| 300,000 | 267,000 | 257,600 | 196,000 |

- So the rule is: min(window - 33,000, (window - 20,000) x override).
- Your GithubMaster settings set window 300,000. That compacts at 267,000 with no override, or 257,600 at 92.
- Both are under cache.handoff's default size check of 270,000.
- ghm/run-proofs fixes this in code: idle_handoff.limit() puts the size check 40,000 under the real threshold
  (227,000 with no override). Read in its selftest; not seen in a session.

Mechanism proofs (ghm/run-proofs; one run each, so each is a lead; rigs in the session scratchpad, run-proofs/):
- cache.handoff held a stop, wrote and finished its note, and the packet gave it to the new session after /clear.
- With a 100,000 window, PreCompact held an automatic compaction 8 times, then it compacted (81,098 to 12,754).
- On a 5-minute cache the 50-minute timer stayed silent. With a 90-second wait it woke the session at 89 s.
- `idle_handoff.py finish` on a plain session: exit 0, the note passed the closing check, $0.0106.
- The doctor printed each fault it is built for, on a folder with real planted settings.
- trim.pointer on its new code, 3 rounds: no difference. Bash calls: lean-long 3/3/3, lean-long without
  trim.pointer 4/3/3. Cost $0.0155 against $0.0151. All 6 right (usage.txt lines 3458-3463, exp 20261128-153952-s28).

Three things these runs found broken, now fixed on ghm/run-proofs (not merged):
- reads.outline named the Explore agent beside subagents.lean. It now names lean-reader (seen live after the fix).
- doctorGHM and idle_handoff used the wrong threshold rule. Both now use the rule above.
- `benchGHM.py --selftests` did not run the six bench tools' own selftests. It now does.

## What is not proven

- Your plan usage. The meter is null on this login. Every cost here is list price.
- Anything on sonnet, opus or fable. Every wave 3 run was haiku.
- A measure. The most any arm has is 3 seeds. The plan's bar is 6 or more paired rounds.
- E1 at about 100,000 tokens with 6 seeds and `--compare`. The small E1 runs hit the ceiling: both handoff and
  compaction recalled 14-15 of 15, so they cannot tell the two apart.
- A sheet whose facts come from tool output or the model's own conclusions. Until then no section of the
  handoff note can fairly be called useless.
- The interactive cold-return guard (needs a real terminal), the wake in the desktop app, and the timer
  across a sleeping computer.
- GATE's "skip unchanged checks after a passing stop". It cannot be run until GATE is merged.
- idle compaction itself (needs an attended session left about 54 minutes).
- `presetGHM.py live` on a GithubMaster copy: this page's writer tried it and the session's permission check
  refused it. The threshold table above comes from plain `claude -p` runs instead.
- loadout/presets/presetGHM.py `compacts_at()` still uses the old rule (read in code). It gives 73,600 at a
  100,000 window, where the CLI gives 67,000. It is not fixed on any branch.

## Your decisions, as questions

1. **GATE: merge or skip?** The lead session asked you for "merge gate" or "skip gate".
   Recommended: merge. Then run its one missing live proof (a passing stop, then a second stop that skips the
   unchanged checks). Reason: the plan ranks it first because it saves refusal turns for every builder.
   Its live behaviour is not proven yet.
2. **Merge the five wave 3 branches?** Recommended: yes. ghm/run-proofs fixes three real faults seen live.
   The others hold only bench changes, rows and result pages. Two of them make the same one-line change to
   benchGHM.py (ghm/run-e1 and ghm/run-e1b), so expect one small conflict there. The usage.txt and exams.txt
   rows of all five start at the same line, so they will conflict too: keep every row.
3. **compact.window in lean-long, beside cache.handoff (the open gate)?** Recommended: keep it for now. Do not
   close the gate yet. Reason: after a cold gap the handoff wrote about 8,450 tokens against `/compact`'s
   71,329-72,031 (run-idle). But warm, compaction was cheaper ($0.0069 against $0.0093, run-e1). Both recalled
   at the ceiling. Close the gate only after question 4's runs.
4. **Spend usage on bigger runs?** E1 at about 100,000 tokens, 6+ seeds, `--compare`, then the same on sonnet.
   Recommended: yes, on haiku first, with `--max-budget-usd` set per run. Reason: the haiku runs at 100,000
   tokens cost $0.02-0.08 each (run-idle exams.txt). Sonnet costs more per token at list price; how much plan
   usage that is cannot be read here. Run seeds one after another, not side by side (side by side they share a
   warm prefix: run-idle seeds 2 and 3 read 28,216 tokens that were already warm).
5. **What should a session on a 5-minute cache do instead of the 50-minute note?** Built default: stay silent
   and write a note by code. Recommended: keep it. Reason: the timer cannot wake the session before a 5-minute
   cache lapses, and the note by code costs no model turn. But it recalled less: 12, 14, 13 of 15 against the
   session-written note's 15, 15, 15 (run-idle lines 3537, 3545, 3553 and 3511, 3520, 3529).
6. **Shorten the handoff note's 15 sections?** Recommended: no, not yet. Reason: on run-e1b's sheet no section
   mattered, but every fact on that sheet was typed by you, and the By code block already quotes every typed
   prompt. A sheet with tool-output facts must come first (see "What is not proven").
7. **Give `/compact` instructions by default (compact.base)?** Recommended: not yet. Add it as an arm in
   question 4's runs. Reason: one run only (15/15 at $0.0072, run-e1b line 3459).
8. **Tool-result clearing (CLAUDE_CODE_EXTRA_BODY)?** Recommended: do not ship it. Keep it as a lead.
   Reason: the door is undocumented, and the 25% saving is 3 rounds on one small sheet (run-clear).
9. **cache.handoff's size check against your 300,000 window?** Recommended: merge ghm/run-proofs (question 2)
   and set nothing by hand. Reason: limit() then follows the window, 40,000 under its threshold. If you do not
   merge it, set GHM_HANDOFF_SIZE to 227,000 or less in your settings file.
10. **The cold-return guard (item 10, fork F6): ever on by default?** Recommended: keep it off. Reason: its
    screen behaviour (does the message show, does Up bring the prompt back) is not proven. It needs an
    interactive terminal run.
11. **The evidence rule (one run a lead, three a range, six paired a measure)?** Recommended: adopt it as a rule.
    Every page here already uses it as proposed text (MAP.md).
12. **The SessionStart `graph_map.py` entry in .claude/settings.json?** Recommended: apply the diff below.
    Reason: it prints 15,878 bytes at every start (seen 2026-11-28, `echo '{}' | python -S -B
    loadout/kits/find/graphify/graphify.base+map/graph_map.py | wc -c`), and lean-long says it leaves this out.
13. **presetGHM.py `compacts_at()` uses the old threshold rule.** Recommended: let the next INTEGRATION pass
    fix it to the rule above. It is INTEGRATION's file, so this page does not touch it.

## Things only you can run

- The plan meter on your PC (`benchGHM.py --plan`). Here it reads "meter not available on this login".
- The wake probe once in the desktop app's Code tab (wake_probe.py).
- The interactive cold-return guard in a real terminal (question 10).

## Other decisions the build plan leaves to you (unchanged since wave 1)

| item | what is yours |
|---|---|
| 5 the right note | installed copies of the layout guard change only when you re-apply (command below) |
| 12, 33 E1 | how much usage to spend; the opus/fable confirm at 300,000 (about $80 list, the plan's estimate) |
| 13 PreCompact arms | whether a handoff may ever refuse a compaction by default |
| 16 subagents.lean | whether it joins lean-long in place of the env lever; the reader's model; the default cap |
| 19 reads.outline (fork F7) | whether it moves into lean-long (it is in lean-deep only) and which mode is the default |
| 20 trim.pointer | taking BASH_MAX_OUTPUT_LENGTH out of lean-long, or swapping to bashOutputMaxChars |
| 21 handoff-long draft | whether it stays as a preset, with its 400,000 window and idleCompaction false |
| 23 the note's graph block | wikilinks against the house markdown-link style; any edit to old perm handoffs notes |
| 26 skill listing | the 0.03 budget is your closed ruling; the table is below |
| 32 replay | promoting the replay scripts to replayGHM (fork F5) |
| 35 /handoff, /resume | the end-of-session hold stays off until you turn it on |
| 36 where handoffs go | the folder per repo and the vault's name |
| 39 your rulings | every row rulings.py proposes; you accept them by hand |
| 40 these pages | closing or reopening a ticket (23-what-a-compaction-costs.md is open) |

## Prepared diff for .claude/settings.json (question 12)

The five doubled hooks and the C:/ doctor path are already gone on master (commit aff53f3).
`GHM_HANDOFF_DIR` is already set, to the "perm handoffs" folder under workshop/vaults. One change is left:

```diff
--- a/.claude/settings.json
+++ b/.claude/settings.json
@@ -263,15 +263,6 @@
         "hooks": [
           {
             "type": "command",
-            "command": "python -S -B \"$CLAUDE_PROJECT_DIR/loadout/kits/find/graphify/graphify.base+map/graph_map.py\"",
-            "timeout": 1800
-          }
-        ]
-      },
-      {
-        "hooks": [
-          {
-            "type": "command",
             "command": "python -S -B \"$CLAUDE_PROJECT_DIR/loadout/kits/shrink/rtk/rtk.base/rtk_guard.py\" --start",
             "timeout": 1800
           }
```

Checked 2026-11-28: `git apply --check` accepts it on ghm/integration 3de8caf. Not checked: a session started
with it applied.

## Re-applying the layout guard (item 5)

Installed copies of loadout/guards/layout/guard.py change only when re-applied (read in code; not run):

```
python <GithubMaster>/loadout/starts/seed/seed.base/seed.py <repo> --update               # a seeded repo (.claude/guard.py)
python <GithubMaster>/loadout/guards/layout/layout.project/install.py <repo>              # a project workspace (.claude/hooks/session_guard.py)
```

## The 0.03 table (item 26)

Read in the binary, 2026-11-24, CLI 2.1.331 (research note r22): the listing budget in characters is
SLASH_COMMAND_TOOL_CHAR_BUDGET if set, else floor(context window x 4 x skillListingBudgetFraction). The
fraction's default is 0.01 ("Raise to opt in to higher per-turn context cost"). So 0.03 is three times the
default allowance, not a cap under it.

| skillListingBudgetFraction | 200,000 window | 1,000,000 window |
|---|---|---|
| 0.01 (the CLI's default) | 8,000 chars | 40,000 chars |
| 0.03 (lean-long and most presets) | 24,000 chars | 120,000 chars |

Over budget, the least-used skills fall to their name only; names always stay (read in code). Whether your
listing is over 1%, so that 0.03 makes it larger, is not measured. Ticket 10: the listing is 7.3% of all prompt
tokens read (measured on your transcripts, 2026-11-23).
