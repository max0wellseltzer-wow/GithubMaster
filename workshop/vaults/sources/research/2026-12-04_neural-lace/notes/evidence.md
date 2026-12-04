# Evidence: what is proven, dead and open about saving claude-usage

Source: `<repo>/workshop/vaults/wayfinder/first-whole-preset/` (notes dated 2026-11-22 to 2026-12-03; re-checks
2026-11-30). Read most of MAP, 01-17, 20-23, 25, 26, 28, 29, 30, 31, 35 by grep and range; not read: 18, 19, 19-the-hundred-cards,
21-e*, 24, 27, 32-34. No repo code was read: every fact is what a note states, reported with its sample size.

Evidence lines: `Q| <absolute mirror path> | <verbatim quote>`.

## 0. Where a session's cost goes (the numbers the lace must respect)

- Cost shares on Max's real transcripts (1,680 files, 2026-10-04 to 2026-11-23, units at list-price multipliers, not a
  bill): cache reads 47.6%, cache writes 35.0%, output 17.4%, subagents 27.0%. By tokens, cache reads are 97.3%.

Q| <repo>/workshop/vaults/wayfinder/first-whole-preset/10-where-the-cost-goes.md | Cache reads are 47.6% of cost, cache writes 35.0%, output 17.4%. Subagents are 27.0%.

- Returns after an idle hour: 294 main-session returns wrote 91,760,705 tokens again, 10.4% of all cost (25.5% of the
  last 14 days). Cause on that PC: `autoCompactEnabled: false` and `idleCompaction: false`.

Q| <repo>/workshop/vaults/wayfinder/first-whole-preset/10-where-the-cost-goes.md | 294 times a main session was picked up after an hour or more, found no cache, and wrote 91,760,705 tokens again: 10.4% of all cost.

- Where a prompt grows from (fitted, R squared 0.9914 on 56,945 request pairs): tool results 47.8%, visible output 18.2%,
  thinking 13.3%, an unexplained constant 8.8%, user text 1.8%, hook text 0.2%. Tool output is 2.45 bytes per token.

Q| <repo>/workshop/vaults/wayfinder/first-whole-preset/10-where-the-cost-goes.md | Tool output is 2.45 bytes per token (2.40 to 2.52 by model).

- What rides along, as a share of prompt tokens read: Bash results 14.7%, Read results 8.3%, skill listing 7.3%, user text 4.3%.
- Start context (haiku, one turn): GithubMaster as this PC starts it 22,179 tokens; bare repo from the desktop app 32,998
  tokens and 30 tools; with tools.lean 16,027 and 15 tools; denying ToolSearch too 58,533.

Q| <repo>/workshop/vaults/wayfinder/first-whole-preset/15-what-the-prefix-costs.md | A bare repo started from the desktop app: 32,998 tokens and 30 tools; with tools.lean 16,027 and 15 tools.

- Output is small. From the 16 note: "Output is ~15% of cost, tool output 3.3% in the largest study".

Q| <repo>/workshop/vaults/wayfinder/first-whole-preset/16-fifty-savers.md | Output is ~15% of cost, tool output 3.3% in the largest study, the prefix and re-reads most of the rest (1, 7).

- Start-context cost is re-paid every turn. Hook text is added after the first prompt, and the first 10,729 tokens
  (tools, system prompt) are read and about 6,700 re-saved in each new session (wave 8).

Q| <repo>/workshop/vaults/wayfinder/first-whole-preset/22-the-great-loadout.md | a system message after the user's first prompt, so it can never be read from cache across sessions; the start's

- Thinking is 13.3% of what a prompt grows from, but the effort trio is a tie on a long task (section 1, effort row).
- Cache-write tier on this PC is the one-hour kind, billed at 2x input, not 1.25x.

Q| <repo>/workshop/vaults/wayfinder/first-whole-preset/15-what-the-prefix-costs.md | Cache writes in these runs are the one-hour kind (`ephemeral_1h`), billed at twice the input price, not 1.25x.


## 1. What exists

Columns: name | what model work it replaces or avoids | Claude Code event or command | mechanism | measured effect (n, task) | evidence file.
Measured means a note shows rows; "lead" means one or two runs; "estimate" means a model over transcripts.

| name | replaces or avoids | event / command | mechanism | measured effect | evidence |
|---|---|---|---|---|---|
| tools.lean | tool schemas in every request | settings deny list (built-in tools) | denies unused built-ins; ToolSearch left on | start 32,998 to 16,027 tokens; lean-long without it median $0.365 vs $0.213 (sonnet long task, 5 runs) | 15, 02, 23 |
| subagents.lean | the lead reading wide files itself | SubagentStart text; helper model | reading handed to haiku helpers, short returns | 5 v 5 haiku, 3,515 vs 22,708 units (-85%); on the long task the same rule COSTS +39% (1 run) | 23, 25 |
| reads.once | a re-read of an unchanged file | hook on Read (event not named in note) | answers an unchanged re-read in one line | 197 repeats = 7.0% of read bytes in real sessions; bench shows nothing (long task re-reads one file in five runs); opus 3 runs $0.243 and $0.310 (COSTS, on a void sheet, contested) | 02, 23, 16 |
| trim.pointer | long tool output in context | tool-output hook (event not named in note) | long output to a file, head and tail to the model; failing pytest kept whole | saves 1.8% of all cost; 2 of 20 cuts read back, net 1.45%; head/tail 20 lines simulated 2.7% | 10 |
| compact.window | compaction fired late or never | `compact.window` in lean-long; compaction env | window 300,000, idle floor 100,000 | simulated: firing at 200k-250k saves 32.6-33.2% of cost on Max's transcripts; live once: fired at 271,080, 12.9% cheaper, n=1 | 10, 23 |
| compact.indra | compaction summary that loses decisions | compaction summary form | short L0/L1-style summary keeps decisions with reasons | without it +19%, 6-8 compactions vs 5-6 (sonnet, 3 runs each, ranges apart) | 26 |
| compact.base | facts lost in a compaction | compaction summary | tells the summary what to keep | no receipt (-3%, then 0%); kept 5 of 20 planted facts vs 20 of 20 with no compaction | 26, 23 |
| recall.ledger | re-reads after a compaction | after each compaction | gives back files already read and edited | COSTS +35% (full, up to 40 lines; compactions 5/9/9); `--edits` version (10 lines) TIE -7% | 26 |
| packet.state | re-orientation after /clear | SessionStart / resume | code-written state packet | session 2 cost $0.14-0.16 in 5 of 5 with it vs $0.16-0.35 without; packet carried 14 of 32 facts vs 98 of 104 for model-written notes | 02, 23 |
| cache TTL 5m (`CLAUDE_CODE_PROMPT_CACHE_TTL`) | 1-hour write price (2x) on runs nobody pauses | env var | 5-minute writes cost 1.25x | long task lean-long 0.160 (5m) vs 0.213 (1h), 3 runs each; race-short -40% vs bare; with a person who pauses 5m costs 17-26% more | 15, 17, 25 |
| cache.keep | a model or effort switch mid-task | piece | no switch; each model has its own cache | race-short~cache.keep $0.390 vs race-short $0.273 (1 run each) | 22-the-x-stacks, 16 |
| fractal.base + fractal.rules | whole-file reads | pieces | locate by card, read by range | lean-long $0.16-0.26 every run vs bare $0.36-0.47 every run; haiku input -43% | 23, 02 |
| skills.base (finder line) | a listing of 60+ skills | prompt listing | one finder line instead of listing | -32% median 5 v 5 haiku (-47% in an earlier round); 60 listed skills +21% to +56% | 23, 16 |
| recall.focus | a whole memory read per question | CLI by question | ~2,675 tokens per question | 30/31 right vs 31/31 at 81,580 tokens (-97%); on Max's 22 handoffs 28/36 vs 31/36 (quality floor NOT met) | 23 |
| rtk.base | shell output size | Bash output filter | filters shell output | sign disputed: alone +71% (n=1); c8fc sonnet holders $0.286 vs non-holders $0.349 (skeptic recount) | 22-the-x-stacks, 28 |
| tool output caps (BASH_MAX_OUTPUT_LENGTH, FILE_READ_MAX_OUTPUT_TOKENS) | big outputs | env vars | caps before any hook sees output | no separate number; named with fewer tools and Skill denied as the saving on the 8-message job; 5 v 5 short task +1% to -4% (no effect) | 22-the-great-loadout, 22-levers |
| effort low / thinking off | output and thinking tokens | `CLAUDE_CODE_EFFORT_LEVEL`, `CLAUDE_CODE_DISABLE_THINKING` | less thinking | short task -14% median, ranges inside base; long task TIE -7% to +2% (alone) | 22-levers, 25 |
| lean-long (preset) | all of the above | `presetGHM.py apply lean-long` | stack of the pieces | -33% clean contest (RECEIPT); long task -24% (816 rows, 36 runs); wide sonnet -33%; haiku -42% | 23, 20, 17 |
| lean-short (preset) | cache write price on runs nobody pauses | preset | lean-long with 5m cache | -19% vs lean-long on long task (3 and 8 runs); finals -12% then TIE by $0.003 | 25 |
| x-apex (stack) | the whole workflow | multiple | race-short minus rtk, effort low, no Explore/Plan agents, haiku subagents, 14 tools denied, a 4-turn written workflow | wide sonnet -65% (4 runs, every bare run dearer); long task 20 of 30 right vs bare 30 of 30 (p 0.0008) | 22-the-x-stacks, 28 |
| lean stack (haiku lookups) | a lookup's whole context | stack | system prompt replaced (part of the saving) | -72% / -81% on 7 haiku lookups, 35/35 right; "answers still right" NOT SHOWN (bare never wrong) | 28 |
| budget.fresh / cut at 200k | context growth | a new session with a 5,000-token handoff | model over transcripts | lead -25%, whole session -19% (ESTIMATE only; no paid run) | 31 |
| graphify.base | grep-style reads | graph query CLI | answers from graph | 10 lookups 11.2k vs 31.6k chars (-65%); grep wins on rare names | 23 |
| index.defs | a model reading definitions | CLI | definitions map | 20/20 names in 2,375 tokens vs 6,471 for the graph map | 23 |
| lift.changed | a full test run | gate | tests of changed files only | 0.7 s vs 24.8 s (time, not billed usage) | 23 |
| tools.connectors / MCP denies | start tokens of unused servers | settings deny | deny never-called servers | 8 of 8 MCP servers never called in 1,660 transcripts; MCP part of start 894 tokens (small) | 02, 16 |
| `benchGHM.py --startload` | unknown start cost | bench command | counts start tokens by part | measured 22,179 for this PC's start | 02 |
| `benchGHM.py --rent` | a saving that is noise | bench command | RECEIPT only if every run without the piece is dearer than every run with it | the rule itself; it turned several 1-run leads (-9% to -10%) into ties | 23, 25, 17 |
| `benchGHM.py --ttl N` | wrong cache TTL | bench command | replays gaps between calls under a 5-minute cache | 9.1% of calls after a gap over 5 minutes; 5m would cost 1.261x 1h on Max's 400 newest transcripts | 15 |

Not measured or not built (name | status): caveman every mode (measured COSTS, +47%); sutra or braid for replies to Max
(COSTS +53%, +81%); Codex whole-task routing (IDEA, ticket 08); Token Optimizer, TokenEconomizer (installed, not measured,
05); cache.edit warning before editing a file loaded at start (IDEA, card 24, not measured); memory tiers, sleep.digest
(none built).

Q| <repo>/workshop/vaults/wayfinder/first-whole-preset/02-what-is-measured-already.md | None of the four presets has a measured number.

Q| <repo>/workshop/vaults/wayfinder/first-whole-preset/16-fifty-savers.md | No row is MEASURED yet: a saving counts only when


## 2. Mechanisms worth copying (the how, with the evidence that it works)

1. Cost as units. Input 1; cache read 0.1 (0.05 on some models); 1-hour write 2; 5-minute write 1.25; output 5. A least-squares
   fit of the CLI's `total_cost_usd` over 51 rows reproduces it with residual 0 (22-levers). Keep this as the meter, and
   check the meter: `DISABLE_PROMPT_CACHING=1` must cost more (it did, +251%), so the meter sees a real move.
   Caveat: `bill.py`'s tier rule (prompts over 100,000 tokens priced higher) and the CLI total disagree on bare's price by
   about 5x (28). Settle it by reading one real bill before trusting either.
2. Replay ledger. Walk each transcript request by request; for each request count everything that entered the context since
   the previous request. No session is started and no token is spent (10, method). It gave 11 planted answers back on a made-up
   table before it ran on real data.
3. Idle-return detector. Count requests whose previous request was more than an hour earlier and that found no cache. This is
   the 294-return count in section 0.
4. Gap replay for the TTL decision: take each call's gap to the previous call; under a 5-minute cache a gap over 300 s rewrites
   the whole context. Median gap 41 s on Max's 400 newest transcripts (15). The decision rule is "a person pauses, keep 1h;
   nobody pauses, 5m" and it was checked against a cloud session with a person in it (25: 5m would cost 17% more there).
5. Rent rule and leave-one-out. A piece counts only as RECEIPT when every run without it costs more than every run with it
   (5 v 5 minimum). Leave-one-out arms `preset~piece` measure what each piece is worth (23, 16).
6. Tripwire. Plant a known-waste arm (bare) in each sheet and require the bench to show it. If it cannot, every verdict on that
   sheet is VOID (21-syn; it fired as planted: lean-long -20% vs bare). Pre-register the predicted outcome before any run (21-syn).
7. Whole-run usage. Read `modelUsage`, not the usage slice after the last compaction; the slice can be short (15, 02).
8. One process per whole session. `claude -p --resume` per message re-ran SessionStart hooks 15 times (26.7k characters) and
   showed +31% false cost. Feeding 8 messages to one stream-json process, as a chat is, gave the right number (wave 8).
9. Start by parts: count start tokens by part (tools, system prompt, skills listing, hooks, MCP) before any run (02, 15).
10. Mutation gate for selftests: plant mutants per piece and report survivors (29). Result: the 15 weakest pieces caught 12-44% of
    planted mutants (25 mutants, one seed). Use it to rank which selftests to distrust.
11. Claim audit by script: 711 figures screened against 23 pages; 96 DIFFER; a screen only (30). The cite checker finds 0 tags
    on 8 pages, so its "CITE OK" proves nothing (30). Treat any checker as unproven until it can fail.
12. Compaction window: 300,000 with idle floor 100,000 (compact.window) is the only compaction setting with a live run behind
    it (10 row 14); simulated optimum 200k-250k (10 row 5).
13. Fresh-session cut as a model, not a run: cut at 200k with a 5,000-token handoff, the lead -25%, whole session -19%, and
    sensitivity: if a fresh start reads a warm 65k prefix, -36% (31). The model assumes no file is re-read after a cut.
14. Resume test: session 2 of a two-session task, graded by code; packet cost measured on five runs an arm (02).

## 3. Limits and traps (what died, why, and the skeptic's objections)

### 3a. Ideas tried and refuted or costing more

- Caveman, every mode: +47% $ per answered question (E3); ultracave +10% and 7/12 must-say words vs 10/12 (23).
- Forced rules, article rules, Max's harnesses told to the session: TIE at best; loadout-card +15%, notes +13%, response-budget-compact +11% (25).

Q| <repo>/workshop/vaults/wayfinder/first-whole-preset/25-toll-and-repay.md | Words told to the session (forced rules, Max's harnesses, article rules, sutra, indra) never won: TIE at best,

- Skills forced at start or only listed: did not beat lean-long; 0 Skill calls in 816 turns (23). Plugins switched off: saved 117 tokens (only one was loading) (02).
- Graph map at start (race-map): +67%, n=1 (23). rtk.base alone: +71%, n=1 (23); later judged a sign flip (28).
- packet.delta: +13% vs lean-long (23). ultra-cloud: +46% vs bare over 9 runs (23).
- 1-hour cache for subagents: +5.2% (10 row 10: 117,216,693 units added vs 27,806,548 saved).
- Prompt caching off: +251% (22-levers). Effort/thinking as a long-task lever: TIE (25).
- Cutting the start smaller: tools --min +47%, smallest start +43% (25). x-cross-ultra-min 40 turns, $0.435, more than its base (22-the-x-stacks).
- ToolSearch denial: start 58,533 vs 32,998 (23).
- Flashcard boxes at start: misses 55% of needed facts (23). indra-corpus core alone: 11/31 facts vs focus 30/31 (23).
- Long protocol files (49 KB, 55 KB): +10 and 0 quality at about 2x tokens (23).
- maestro skill pickers: 9-16 s per score vs 0.3 s for the finder, no better pick (23).
- Subagent rule for wide reading on the long task: +39% alone, ties with low effort (25). Fable helpers 3-5x the lead's own reading (31).
- lead-helpers as shipped: -1% vs bare, 0 helpers in 6 runs; moved to experiments (MAP.md, 24).
- Summary of the ledger family: recall.ledger full +35%; compaction makes things worse when the memory given back is large (26).

Q| <repo>/workshop/vaults/wayfinder/first-whole-preset/26-repay-under-compaction.md | than what it saves reading, or it feeds the compaction it means to heal.

- Hooks as a group: each hook group off changes cost -1% to -10%, ranges overlapping (22-the-great-loadout). The Stop gate runs every selftest after each turn: 515 s per job vs 62 s with hooks off.
- Cloud-session 5-minute cache: COSTS 17% on a session with a person (25). Interactive sessions: 1h stays.

### 3b. Hard constraints and traps

- A saving counts only on a task where bare is sometimes wrong. The lookups (bare never wrong), the coding task (bare passes everything),
  the long task on fable (6 of 6 at ceiling) and the harder task (fable 64/64 then 112/112) all have no quality headroom (28, 26, 35).

Q| <repo>/workshop/vaults/wayfinder/first-whole-preset/35-the-harder-task.md | On fable it is still at the ceiling: 64 of 64 checks, then 112 of 112.

- Haiku has headroom, but its grades broke: the wide-resume haiku task was WRONG in all 15 runs, bare included, because the grade
  itself was broken on master (21-syn). Sonnet on the same task: every arm RIGHT (21-syn). Do not read haiku WRONG rows from a
  shared machine: two chains touched each other once (22-the-x-stacks round 4).

Q| <repo>/workshop/vaults/wayfinder/first-whole-preset/21-syn.md | RUIN read: none. Every arm keeps the right answer on sonnet; haiku's 15 WRONGs were the broken grade.

- Five runs a side certify about two digits. A 12-14% median gap with overlapping ranges is NOT certified (22-levers).
  One-run leads of -9% to -10% became ties on 3 runs each (25).
- Cache-TTL, compaction and ledger verdicts depend on whether a person pauses; the bench has no person.
- Meter disagreement: `bill.py` tier rule vs the CLI total differ about 5x on bare's price, so the size of a headline depends on
  which is the bill (28). Plan use is only the status line's percentages; no dollar figure is a bill (01, 10).

Q| <repo>/workshop/vaults/wayfinder/first-whole-preset/28-the-skeptic.md | disagree about bare's price by about 5x, so the size of the headline saving depends on which one is the bill.

- Bench strips Max's user settings and plugins, so start cost and skill listing in a real interactive session are not measured (17, 20, 23).
- Helper cost started by a shell command sits outside the lead's row (about $0.022 beside a $0.060 lead) (17).
- Compaction is the dearest thing a long session does: a task compacting 5-6 times costs about 50% more than the same task with none (26).

Q| <repo>/workshop/vaults/wayfinder/first-whole-preset/26-repay-under-compaction.md | 5-6 times costs $1.00-1.26, about 50% more. Compacting is the dearest thing a long session does.

- Cutting too far backfires: too little guidance means more turns (x-cross-small-effort WRONG, $0.584; x-cross-ultra-min $0.435) (22-the-x-stacks).
- The 80% goal: no single piece reaches it; the best whole preset on one model is about -40%. The only -80% pair is opus work done by sonnet
  with lean-long, one opus run (23-the-80-playbook). Quote:

Q| <repo>/workshop/vaults/wayfinder/first-whole-preset/23-the-80-playbook.md | 1. 80% less means paying one fifth. No single piece does that. The best whole preset on one model is -40%.

- Building costs money: the session that built this cost $63.66 at table prices, helpers 24% (31). Cloud rounds: about $90 list over two days (25).

### 3c. The skeptic's objections (28, re-check 2026-11-30 included)

- x-apex "not proven safe, 1 WRONG run" FALLS: the rows show 10 of 30 WRONG on the long task (p 0.0008). Only the -65% cost on the wide task stands.

Q| <repo>/workshop/vaults/wayfinder/first-whole-preset/28-the-skeptic.md | x-apex is a cost cut that loses right answers on the long task at sonnet.

- The rtk claim FALLS on the rows: holders $0.286 vs non-holders $0.349 on c8fc sonnet wide (23 v 28 arms).

Q| <repo>/workshop/vaults/wayfinder/first-whole-preset/28-the-skeptic.md | arms holding rtk.base have median $0.286, arms without $0.349 (23 v 28 arms).

- The lean lookups' -72% and wild's -81% STAND only for seven haiku lookups, where bare is never wrong; the wild stack also replaces the system prompt,
  so part of its saving is an instruction change, not a cut (28).
- The "answers still right" claim on lookups is NOT SHOWN (no headroom to test it) (28).

Q| <repo>/workshop/vaults/wayfinder/first-whole-preset/28-the-skeptic.md | bare was never wrong on these lookups: 35/35 (round2), 7/7 x 3 (screen.tsv), 35/35 (long2).

- The headroom exam: lean on 3 sittings, 2 of 3 RIGHT, bare 6 of 10. Lead only (28).

Q| <repo>/workshop/vaults/wayfinder/first-whole-preset/28-the-skeptic.md | NOT FALSIFIED on 3 sittings: 2 of 3 RIGHT; bare 6 of 10. Lead only.

- The "lean-long -24%" number is one long task on sonnet with 816 rows, plus the contest's -33%. The "RECEIPT" labels rest on that single task family.
- Data conflicts left open: long-cloud 338 x-apex median $0.017 (20 of 30 right) vs the round-4 note (2/3 right, $0.40) (28).
- Re-check 2026-11-30 (the master changed: 128 to 206 pieces): counts and totals in the frontier, receipts and claim notes went stale
  (25-the-frontier re-check). Example: receipts 74 no-receipt, 129 never-run on 206 pieces (not 33 and 92 of 128).

Q| <repo>/workshop/vaults/wayfinder/first-whole-preset/25-the-frontier.md | 128 pieces: RECEIPT 1, COSTS 2, no receipt yet 33, never run 92; 12 disagreements with the hand list


### 3d. Broken or void evidence (do not reuse)

- Contest round 1 was void: the answer key lay in every copy (17).
- Grades broken on master: runs after compact.probe and index.hash landed failed `--selftests`, so the grade failed whatever the answer (21-syn, 20).
- The late-where key found four extra `def where(` files, so every run read 9 of 10 until it was fixed; now it skips archived/ (26).
- A stale running total in `budget.bill` said $48.57 where requests summed to $63.66: fixed with a selftest (31).
- Contest round 1 copies held the hidden test, so its numbers are not used anywhere (23 resolution; 17).

## 4. Gaps for the lace (model work no code does yet, with an idea of how code could)

1. Idle-return guard. 10.4% of cost (25.5% in the last 14 days) is re-paid after an idle hour. No piece warns before the return. Code
   could read the last request time from the transcript, and when a return is over an hour away and the context is over 100k,
   print one line naming the choice (`/clear` plus packet, or continue). Unmeasured. The idle-compaction live run never happened
   (10, next item 2).
2. Pre-edit warning for files loaded at start. Editing CLAUDE.md or a rules file mid-task rewrites the cached prefix. A PreToolUse
   check could print the cost of the rewrite before the edit. IDEA only (16 row 10; 19 card 24).
3. Delta re-read. A file read again after it changed should come back as a diff against the copy already in context; reads.once
   only answers unchanged re-reads. IDEA (16 row 15).
4. Search results already in context collapse to a line (Grep/Glob with the same result). IDEA (16 row 21). Real sessions: shell
   repeats are 2.7% of bytes, so the value is small unless the Read side is counted too (02).
5. Code-checkable tasks that the prompt cannot give away: a seeded fault, or a performance budget. The model must work it out
   instead of following a list. This is the next decider on the fable ceiling (35, next decider item 1).
6. Routing by predicted failure. A cheap model first, escalating on a predicted failure (SWE-Router, 16 row 34). Needs a grader
   that tells weak from good answers; the headroom sheet meant to give one still passed 91-96% on haiku (35, 23-the-80-playbook). Not built.
7. Memory for a fact that lives in no file and no summary: a number given mid-session in an aside. Code could hold it in a
   store and recall it on match, but the summary may lose it (35, next decider item 2). Compact.base kept 5 of 20 such facts.
8. Summary shortening by code. The compaction summary here kept the first message verbatim, because the message said it would
   not be repeated. Whether a trimmed summary breaks that is untested (35, lead).
9. Trim read-back rate. trim.pointer's 20-line head and tail saves 2.7% on paper; how often a cut is read back is unknown
   (10 row 9, next item 5).
10. Fresh-session cut paid run. The 200k cut (-25% lead, estimate) needs a paid 5 v 5 with handbrief, on fable, priced by bill.py (31).
11. Effort trio on the long task (EFFORT_LEVEL low, DISABLE_THINKING, DISABLE_ADAPTIVE_THINKING), 5 v 5 with answers checked. Named as the
    decider; not run (22-levers, 25).
12. Interactive sessions: plan mode, typed slash commands, a 1-hour idle with the switches on. Not measured in any row (28, 17).
13. A reading-heavy task that resembles Max's sessions (Read 3,581 calls vs 280 shell reads; 23.9% of read bytes above 20,000
    bytes in one read). Read savers are unjudged on the bench because no task reads like that (02, 10 row 12).
14. Helper returns under N lines (subagents.base at SubagentStart; IDEA, 16 row 33) and helper digest plus path instead of text
    (-79% unless over 78% of helpers read the file; source perm handoffs FACTS L4, cited in 23 section 5). Not built.
15. Bootcap checker: refuse a start over about 1.5k real tokens or one that changes between sessions (21-syn item 17). Not built.
16. Start-load gate in config checks: a commit that grows a preset's start past budget fails (16 row 6; `--startload` exists, gate not wired).
17. Memory notes scored by use, demoted from start to on demand when unused (16 row 40; rent ledger over memory notes). Not built.
18. Sleep-time digest of a session into memory tiers, with a checker refusing a second value for a fact (21-syn item 14). Not built.
19. Cold-return guard and a read guard that points at a card (23 section 5, "none yet"; source perm handoffs 2026-11-24). Not built.
20. Hook text byte-stability. The 16 note's card 8 assumes hook text could be cached across sessions. Wave 8 says it cannot, because
    hook text sits after the first prompt. The two notes disagree on the premise; NOT RESOLVED. Check where a SessionStart piece's
    text lands in the transcript before building card 8.

Q| <repo>/workshop/vaults/wayfinder/first-whole-preset/22-the-great-loadout.md | a system message after the user's first prompt, so it can never be read from cache across sessions; the start's

21. Stop gate cost. The gate runs every selftest after each turn (515 s per job vs 62 s with hooks off). Code could run only the tests of
    the changed files (lift.changed: 0.7 s vs 24.8 s) between turns and the full set at the end (22-the-great-loadout; 23).
22. Decisions only Max can make, all open: switch off `autoCompactEnabled` and `idleCompaction` in his own settings file (10, next
    item 1); drop caveman and context7 from lean-long (23 section 6); compact.base, packet.state and rtk.base judgments (23 section 6);
    5-minute cache for interactive sessions (rejected by a person who pauses; 25); whether rhythm pieces join `full` (23).
23. Codex whole-task routing and Token Optimizer (installed, not measured) (05, 16 row 35). Pyright LSP and ast-grep: not measured (05).
24. Meter truth: read one real bill for a day with a haiku request over 100,000 tokens and compare with `bill.py` and `total_cost_usd` (28, next item 2).

Open question for the lace designer, flagged: the notes use two different "receipt" thresholds (rent rule at 5 v 5; "a lead" at n=1 or
overlapping ranges). The lace should record n and range with every verdict, not the label alone.
