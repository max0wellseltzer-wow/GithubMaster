type: experiment
status: closed 2026-11-27 (written 2026-11-25 to 2026-11-27 by cloud session 012R3Cnc on Max's ask, as ticket 23; numbered 25 when it reached master, where 22-24 were taken. Its arms are named `x22-*` and `x22b-*` from its first number; they live in `loadout/presets/experiments/x22/`)
blocked-by: 20 (its finals and deep mine are not redone here)

# 25: what more cuts the TOLL of a long session, and what avoids REPAY?

## Max's words (verbatim)

- 2026-11-25: "so githubmaster is still using to many tokens as well as usage and bytes and everything anthropic
  charges us for. Address all of it fully and fundamentally-utterly-completely-conceptually. [...] Do not argue
  just run dozens of crazy experiments. Some using cross pollination and some not. Some using hard code as a
  scaffold for you to use in githubmaster stackables and some not. Some inspired by harnesses of mine [...] some
  inspired by articles of your choice [...] Shift them using the primordial soup and brain and /skills and claude
  impliments"
- 2026-11-25: "apply all upgrades", then "apply all upgrades (fascinate your self and I in the sublime completion
  of this task)".
- 2026-11-25, naming what Anthropic bills: chose **TOLL (+ REPAY)**, taught in lean-long's start text.
- 2026-11-27: "Try again" (after the weekly limit stopped the first try).

## The words

- TOLL: every unit Anthropic bills: input, output, cache writes and reads, thinking, subagents, plan-window use,
  context bytes.
- REPAY: what is paid again when a session forgets (reads after a compaction or /clear, re-proving, redoing).

## Question (one falsifiable sentence)

Does any of 77 arms (code scaffolds, Max's harnesses, rules after articles, soup crosses, plugins, settings) make
ticket 20's long task (`long-task/long-cloud-exam.toml`: 4 changes, then 9 late turns in the same session, 10
checks by code) cheaper than lean-long with every check passing: all 3 of its runs under all of lean-long's?

## What was built for this

- Code scaffolds (`loadout/kits/`): `recall.ledger` (after a compaction or /clear, the files already read and
  edited, with their ranges), `stop.decider` (when the checks pass, told once to stop), `skills.forced` (a skill's
  or a rule's text printed at every start, compaction and /clear), `compact.indra`, `plugins.on`; `tools.lean`
  gained `--more` and `--min`.
- Rules (a folder of rule texts, taken out 2026-12-23): batch, noreread, tests-once, subagent, plan-first, grep-first, terse, drill,
  notes (after Anthropic's context engineering), recite (after Manus), read-tool; and copies of ten of Max's
  harnesses from brain (`harness-*.md`, each with its source line).
- The bench: `--plan-stop` (below); every selftest run without the session's `CLAUDE_PROJECT_DIR` and git hook vars.
- Presets in `loadout/presets/experiments/x22/`: `x22-*` (37, wave 1, on lean-long before the 2026-11-25 upgrade), `x22b-*` (24, wave 2, on the
  upgraded lean-long), and the 12 cross and heir contest presets of 2026-11-24 never run on this task.

## Incidents

- **Max's weekly limit was used up by this ticket**, 2026-11-25 06:20 UTC, blocking his account until 2026-11-26
  2pm UTC. The week was at 92% when the batch started; the bench recorded `plan_used` on every row and nothing
  read it. 607 runs after it failed at once ($0, `usage_limit_reached`); they are left out. Fix: `benchGHM.py
  --exam --plan-stop` (default 0.7): before each arm it reads the newest plan reading (a live probe when older
  than an hour) and starts no arm at 70% or more of any window, so 30% stays Max's. The retry ran 2026-11-27
  from 7% to 20% of the week.
- **A selftest failed inside every Claude session**: `packet.receipts`' read `CLAUDE_PROJECT_DIR`, so in a session
  the gate failed and a Stop hook kept the session going (cross-resume-notes: 88 minutes, $2.25, WRONG). Fixed.
- One copy's history was rewritten by its own session while debugging (it ran a selftest with `GIT_DIR` set to
  its repo); that run is counted WRONG, as it was.

## Results (sonnet, 2026-11-25 and 2026-11-27, sheet label `long-cloud-exam.toml 7f09ee25c74e`)

One run each for all 77 arms; 2 more for the 10 that came in under lean-long's cheapest run. A run is valid
when all 10 phases billed and all 10 checks pass. lean-long: 8 runs, $0.730-0.864, median $0.778.
WINS = every run under every lean-long run (ticket 17's rule). An arm with 1 run under lean-long's range that
was not run again is a lead, not a result. "(5m cache)" marks arms with a 5-minute prompt cache.

| arm | what it changes | valid runs ($) | median | vs lean-long | verdict |
|---|---|---|---|---|---|
| x22-subagent-low | lean-long with the subagent rule (wide reading to haiku helpers) and low effort | 0.467 0.553 0.818 | 0.553 | -29% | TIE |
| x22-cache-5m | lean-long with a 5-minute prompt cache (writes cost 1.25x, not 2x) (5m cache) | 0.565 0.566 0.750 | 0.566 | -27% | TIE |
| x22-everything | lean-long with everything at once: tools --more, low effort, tight caps, 5-minute cache, compact.indra, the dr (5m cache) | 0.584 0.588 0.665 | 0.588 | -24% | WINS |
| cross-short-wide | lean-long for runs nobody pauses: a 5-minute cache and a 300,000 compaction window, so fewer compactions and c (5m cache) | 0.551 0.616 0.710 | 0.616 | -21% | WINS |
| x22-low-5m-more | lean-long with low effort, a 5-minute cache, tools --more (5m cache) | 0.583 0.619 0.636 | 0.619 | -20% | WINS |
| lean-auto (now lean-short) | lean-long with a 5-minute cache, for runs nobody pauses | 0.624 0.629 0.697 | 0.629 | -19% | WINS |
| heir-all-short | everything, with a 5-minute cache for runs nobody pauses (5m cache) | 0.620 0.648 0.696 | 0.648 | -17% | WINS |
| x22b-scaffold-drill | lean-long (as upgraded 2026-11-25) with both code scaffolds and the drill rule | 0.702 | 0.702 | -10% | lead (1 run), not tested further |
| x22-stopwaste-drill-low | lean-long with Max's stop-wasting-tokens harness, the drill rule, low effort | 0.704 | 0.704 | -10% | lead (1 run), not tested further |
| x22b-budget-meter | lean-long (as upgraded 2026-11-25) with budget.meter (each prompt told what the next turn costs once the conve | 0.706 | 0.706 | -9% | lead (1 run), not tested further |
| x22b-quiet-decider | lean-long (as upgraded 2026-11-25) with code and rule against re-proving: trim.quiet, stop.decider and the tes | 0.708 | 0.708 | -9% | lead (1 run), not tested further |
| x22b-trim-quiet | lean-long (as upgraded 2026-11-25) with trim.quiet (a passing check prints one line) | 0.720 | 0.720 | -8% | lead (1 run), not tested further |
| cross-small-proven | only what a row has shown to pay: the tool cut, the packet, trim, haiku readers | 0.723 | 0.723 | -7% | lead (1 run), not tested further |
| x22-think-off | lean-long with thinking switched off | 0.725 | 0.725 | -7% | lead (1 run), not tested further |
| heir-long-dry | does lean-long carry a piece that costs? | 0.726 | 0.726 | -7% | lead (1 run), not tested further |
| x22-drill-low | lean-long with the drill rule and low effort | 0.726 | 0.726 | -7% | lead (1 run), not tested further |
| heir-all-trimmed | Contest entry of the third set (2026-11-24), built after round 1 was read | 0.731 | 0.731 | -6% | TIE (1 run) |
| x22b-compact-70 | lean-long (as upgraded 2026-11-25) with compaction at 70% of the window (smaller contexts, more compactions) | 0.687 0.732 0.892 | 0.732 | -6% | TIE |
| x22-rule-drill | lean-long with the rule `drill` forced at every start | 0.733 | 0.733 | -6% | TIE (1 run) |
| cross-long-helper | lean-long with the helper tool: the lead keeps its cards and stops reading widely itself | 0.735 | 0.735 | -6% | TIE (1 run) |
| x22b-loop | lean-long (as upgraded 2026-11-25) with loop.cycle (an edit putting a file back a third time is refused once) | 0.736 | 0.736 | -5% | TIE (1 run) |
| x22b-trims-all | lean-long (as upgraded 2026-11-25) with trim.same, trim.quiet, trim.diff and trim.shell together | 0.736 | 0.736 | -5% | TIE (1 run) |
| x22-harness-self-sweep-before-done | lean-long with Max's harness `self-sweep-before-done` forced at every start | 0.737 | 0.737 | -5% | TIE (1 run) |
| x22b-everything | lean-long (as upgraded 2026-11-25) with every wave-2 code piece and both article rules: ledger, decider, the f | 0.737 | 0.737 | -5% | TIE (1 run) |
| x22-harness-stop-wasting-tokens | lean-long with Max's harness `stop-wasting-tokens` forced at every start | 0.738 | 0.738 | -5% | TIE (1 run) |
| x22b-breaker | lean-long (as upgraded 2026-11-25) with breaker.trip (a command failing the same way three times is refused) | 0.738 | 0.738 | -5% | TIE (1 run) |
| x22b-scaffold | lean-long (as upgraded 2026-11-25) with both code scaffolds, recall.ledger and stop.decider | 0.740 | 0.740 | -5% | TIE (1 run) |
| x22-rule-noreread | lean-long with the rule `noreread` forced at every start | 0.741 | 0.741 | -5% | TIE (1 run) |
| x22b-decider | lean-long (as upgraded 2026-11-25) with stop.decider: when the checks pass, the session is told once that it m | 0.741 | 0.741 | -5% | TIE (1 run) |
| x22-sutra-drill | lean-long with sutra forced and the drill rule | 0.745 | 0.745 | -4% | TIE (1 run) |
| x22-rule-terse | lean-long with the rule `terse` forced at every start | 0.749 | 0.749 | -4% | TIE (1 run) |
| x22-rule-grep-first | lean-long with the rule `grep-first` forced at every start | 0.680 0.750 0.765 | 0.750 | -4% | TIE |
| x22-effort-low | lean-long with main model at low effort | 0.751 | 0.751 | -4% | TIE (1 run) |
| x22b-trim-diff | lean-long (as upgraded 2026-11-25) with trim.diff | 0.752 | 0.752 | -3% | TIE (1 run) |
| x22-batch-low-more | lean-long with the batch rule, low effort, tools --more | 0.754 | 0.754 | -3% | TIE (1 run) |
| x22-rule-plan-first | lean-long with the rule `plan-first` forced at every start | 0.755 | 0.755 | -3% | TIE (1 run) |
| x22-indra-batch-more | lean-long with indra forced, compact.indra, the batch rule, tools --more (5m cache) | 0.765 | 0.765 | -2% | TIE (1 run) |
| heir-sutra-recipes | the two cheap notation and memory levers on the tool cut | 0.766 | 0.766 | -2% | TIE (1 run) |
| x22-think-off-low-more | lean-long with no thinking, low effort, tools --more | 0.772 | 0.772 | -1% | TIE (1 run) |
| x22b-rule-recite | lean-long (as upgraded 2026-11-25) with the recite rule (after Manus: the checklist rewritten in todo.md after | 0.662 0.773 0.822 | 0.773 | -1% | TIE |
| heir-start-small | the ten cheapest entries cut the tool list and none compacted | 0.776 | 0.776 | -0% | TIE (1 run) |
| x22b-cache-handoff | lean-long (as upgraded 2026-11-25) with cache.handoff | 0.776 | 0.776 | -0% | TIE (1 run) |
| lean-long | "longer and cheaper", the one he will use the most) | 0.730 0.745 0.750 0.765 0.792 0.819 0.858 0.864 | 0.778 | +0% | - |
| x22b-trim-same | lean-long (as upgraded 2026-11-25) with trim.same (a repeated identical output becomes one line) | 0.780 | 0.780 | +0% | TIE (1 run) |
| x22b-harness-keystone | lean-long (as upgraded 2026-11-25) with Max's keystone harness (stay-on-goal) forced at every start | 0.782 | 0.782 | +0% | TIE (1 run) |
| cross-long-plain | lean-long without the graph and the cards: do the cards earn the load they add? | 0.783 | 0.783 | +1% | TIE (1 run) |
| lean-deep | big whole reads answered with an outline, generated folders fenced, a solved task's recipe offered on a like p | 0.786 | 0.786 | +1% | TIE (1 run) |
| lean-lang | "I need all my best token saving /skills to be made into awesome, presets, maps, and stackables/stacks for git | 0.786 | 0.786 | +1% | TIE (1 run) |
| x22-nocards | lean-long with without the cards and the graph (fractal.base, fractal.rules, graphify.base) | 0.787 | 0.787 | +1% | TIE (1 run) |
| x22-rule-batch | lean-long with the rule `batch` forced at every start | 0.788 | 0.788 | +1% | TIE (1 run) |
| x22-effort-medium | lean-long with main model at medium effort | 0.792 | 0.792 | +2% | TIE (1 run) |
| x22-noskills | lean-long with no skill listing at all | 0.792 | 0.792 | +2% | TIE (1 run) |
| x22-harness-goal-drift-detector | lean-long with Max's harness `goal-drift-detector` forced at every start | 0.805 | 0.805 | +3% | TIE (1 run) |
| x22-caps-tight | lean-long with output caps a third of lean-long's (Bash 4,000; Read 3,000; MCP 3,000) | 0.811 | 0.811 | +4% | TIE (1 run) |
| x22-harness-coderules | lean-long with two code-rules harnesses (000-project-conventions, 010-python-tooling) forced | 0.811 | 0.811 | +4% | TIE (1 run) |
| x22b-ledger | lean-long (as upgraded 2026-11-25) with recall.ledger: after a compaction or /clear, the files already read an | 0.820 | 0.820 | +5% | TIE (1 run) |
| x22-nortk | lean-long with without rtk.base | 0.822 | 0.822 | +6% | TIE (1 run) |
| x22-harness-do-not-reopen-list | lean-long with Max's harness `do-not-reopen-list` forced at every start | 0.824 | 0.824 | +6% | TIE (1 run) |
| cross-prefix-rtk | everything that shrinks the start, plus the program that shortens every command's output | 0.826 | 0.826 | +6% | TIE (1 run) |
| x22b-trim-shell | lean-long (as upgraded 2026-11-25) with trim.shell (a whole file printed through the shell becomes its outline | 0.830 | 0.830 | +7% | TIE (1 run) |
| x22b-mask | lean-long (as upgraded 2026-11-25) with observation masking by caps (after JetBrains, "The Complexity Trap", 2 | 0.833 | 0.833 | +7% | TIE (1 run) |
| x22b-soup | lean-long (as upgraded 2026-11-25) with a soup cross: sense (trim.same), kill (stop.decider), remember (recall | 0.837 | 0.837 | +8% | TIE (1 run) |
| x22-harness-finders-discipline | lean-long with Max's harness `finders-discipline` forced at every start | 0.840 | 0.840 | +8% | TIE (1 run) |
| x22b-compact-95 | lean-long (as upgraded 2026-11-25) with compaction at 95% of the window (fewer compactions) | 0.848 | 0.848 | +9% | TIE (1 run) |
| cross-cards-helper | find by card, hand wide reading to a haiku helper, with the tool cut under both | 0.851 | 0.851 | +9% | TIE (1 run) |
| t20-tools-more | lean-long with tools.lean --more, which also denies the 13 app tools no long-task turn called (ListConnectors, | 0.794 0.860 0.868 | 0.860 | +10% | TIE |
| x22-harness-response-budget-compact | lean-long with Max's harness `response-budget-compact` forced at every start | 0.865 | 0.865 | +11% | COSTS (1 run) |
| x22b-memory-trio | lean-long (as upgraded 2026-11-25) with three memories: recall.ledger, packet.handbrief and the recite rule | 0.868 | 0.868 | +11% | COSTS (1 run) |
| x22-min-start-low | lean-long with the smallest start and low effort | 0.624 0.872 1.234 | 0.872 | +12% | TIE |
| x22b-rule-notes | lean-long (as upgraded 2026-11-25) with the notes rule (after Anthropic: structured note-taking in NOTES.md) | 0.881 | 0.881 | +13% | COSTS (1 run) |
| x22-harness-loadout-card | lean-long with Max's harness `loadout-card` forced at every start | 0.897 | 0.897 | +15% | COSTS (1 run) |
| x22-reducer-min | lean-long with the claude-token-reducer plugin (tied first in ticket 20) on the smallest start | 1.023 | 1.023 | +31% | COSTS (1 run) |
| x22b-readtool-savers | lean-long (as upgraded 2026-11-25) with the read-tool rule with reads.once and reads.outline, so the Read save | 1.039 | 1.039 | +33% | COSTS (1 run) |
| x22-rule-subagent | lean-long with the rule `subagent` forced at every start | 1.086 | 1.086 | +39% | COSTS (1 run) |
| heir-all-early | everything, compacting at 70% | 1.090 | 1.090 | +40% | COSTS (1 run) |
| x22-min-start | lean-long with the smallest start: tools --min, no skills listed, no cards or graph, tight caps | 1.111 | 1.111 | +43% | COSTS (1 run) |
| x22-tools-min | lean-long with only Bash, Read, Edit, Write and ToolSearch left (tools.lean --min) | 1.142 | 1.142 | +47% | COSTS (1 run) |
| cross-resume-notes | work that stops and resumes: a packet written by code, a told compaction, and Claude's own notes written short | wrong: 2.25 | - | - | WRONG |
| cross-tools-trim | the three cheapest single levers together, no graph and no cards | wrong: 1.77 | - | - | WRONG |
| x22-rule-tests-once | lean-long with the rule `tests-once` forced at every start | wrong: 0.78 | - | - | WRONG |

## Where the money goes (what the table says, against ticket 20's deep mine)

- The start re-read every turn is about half the TOLL (ticket 20). The one lever here that lowers the price of that
  re-read, not its size, is the cache's lifetime: a 5-minute write bills 1.25x input, a 1-hour one 2x. On a run
  nobody pauses, the 1-hour cache buys nothing. That is the whole of every win in this table.
- Words told to the session (forced rules, Max's harnesses, article rules, sutra, indra) never won: TIE at best,
  and several COST (loadout-card +15%, notes +13%, response-budget-compact +11%). Each is a cache write at start
  and more prefix every turn; the session already does most of what they ask (it reads by range, batches, stops).
- Code that watches (recall.ledger, stop.decider, trim.*, loop.cycle, breaker.trip, budget.meter) is a TIE:
  cheap enough to cost nothing, but on this task nothing for it to catch (84 of 87 runs on 2026-11-27 never
  compacted; no loops).
  It stays a stackable for sessions that do compact and loop; this task cannot show its worth.
- Cutting the start smaller COSTS: tools --min +47%, the smallest start +43%, no cards +1%. With fewer tools the
  session does by shell what a tool did in one call, and pays for more turns.
- Effort and thinking: low effort, medium effort, thinking off are TIES alone (-7% to +2%).
- Subagents: the rule that hands wide reading to haiku helpers COSTS alone (+39%, 1 run) and ties with low effort
  ($0.467-0.818): a helper is cheap, but the lead often reads again what the helper read.

## Domains: where waste can and cannot be cut (Max asked which do and do not)

| domain | can a stack cut it? | what this ticket found |
|---|---|---|
| cache price (TTL) | yes, when the pauses are known | 5m for runs nobody pauses: -19% (lean-short) |
| start size (tools, cards, skills listing) | mostly done | lean-long is at the floor; smaller costs more |
| output length (caveman, terse, sutra) | no, on build work | TIE (ticket 22 too); wins only on long talks (lean-talk) |
| turns (batch, plan-first, decider) | not by words | TIE; the model already batches |
| REPAY after a compaction (ledger, packet, indra) | yes, in principle | TIE here: 84 of 87 runs never compacted; needs a task that compacts often |
| plan-window use | yes, by the bench itself | `--plan-stop` |
| subagents | not as a rule | COSTS alone; TIE with low effort |

## Verdict (against the question)

- Yes, one: the 5-minute cache, for runs nobody pauses. lean-long with it (run as `lean-auto`, then folded into
  `lean-short`, which was already lean-long with a 5-minute cache, from ticket 17) WINS: $0.624-0.697 against
  lean-long's $0.730-0.864 (3 and 8 runs, every check passing), median 19% cheaper.
- For Max's interactive sessions nothing beats lean-long: no arm without the 5-minute cache won.
- Three arms are WRONG: cross-resume-notes and cross-tools-trim (old contest hybrids without the deny list;
  8/10 and 7/10 checks), and x22-rule-tests-once (1 run). None goes anywhere.

## What went into the loadout

- `loadout/presets/use/lean-short.json`: rebuilt as lean-long (as upgraded) with `promptCacheTtl` 5m; `measured` holds
  ticket 25's rows. A separate `lean-auto` was made, measured, and folded into it on merging master (a twin).
- `loadout/presets/use/lean-long.json`: unchanged in what it fixes; its `judged` line for the cache points to lean-short.
- `benchGHM.py`: `--plan-stop`; selftests run without the session's vars; `packet.receipts`' selftest fixed.
- The pieces and rules above stay as stackables, marked by this table. No preset adds any of them.

## After merging master (2026-11-27, late)

Master had sorted presets into `use/` and `experiments/<family>/` and added `tools.core` and `graphify.nomcp` to
lean-long. Merged here: lean-long keeps master's pieces and this branch's measured upgrades; lean-short is the
same with the 5-minute cache. Run again, 3 each, sonnet, the long task:

| arm | runs ($) | median | verdict |
|---|---|---|---|
| lean-short (merged) | 0.563 0.578 0.580 | 0.578 | WINS: every run under every lean-long run, -27% |
| lean-long (merged) | 0.715 0.789 0.872 | 0.789 | as before the merge (0.778) |

- The move broke two grades for every answer, both fixed: `read-task/hidden_test_wide.py` listed presets in the
  top folder only, and this sheet's `late-presets` key counted the top folder only (truth 18; all six sessions
  answered 161, the true count). Those six runs are regraded in `usage.txt` (field `regraded` says why). The
  same key was fixed in `race-cloud-exam.toml` and `race-wide-exam.toml`.
- The key's fix changes this sheet's label: from here on `long-cloud-exam.toml 43293319fe39`. Rows under
  `7f09ee25c74e` stay as they are and are not compared with rows under the new label.

## Should cloud sessions default to lean-short? (Max, 2026-11-28: "yes absolutely"; measured first: no)

`benchGHM.py --ttl` logic on this ticket's own cloud session (session 012R3Cnc, 468 API calls): 22 calls came
after a gap over 5 minutes (waits on bench runs, and on Max). With a 5-minute cache each rebuilds the whole
context: 21.4M input-price units against 18.3M with the 1-hour cache, so 5m would have cost **17% more**.
A cloud session with a person or long background waits in it is interactive work: lean-long (1h).
lean-short stays for runs nobody pauses (scheduled tasks, bench copies, headless `claude -p`), as README says.

## Applied 2026-12-03 (Max: "Do all 7 steps now")

- The 5-minute cache is now the default for GithubMaster's own one-shot launchers, the runs nobody pauses:
  `run.lean` (leanp.py, in lean-long), `cache.headless` and `budget.lean`. A value already set in
  CLAUDE_CODE_PROMPT_CACHE_TTL wins (Claude Code reads that variable before any settings file).
  `judge_check`, `index.count` and the bench's own calls already used it.
- Max has no recurring scheduled task: his two scheduled tasks are one-shot check-ins that wake a session
  a person uses, so they stay on 1h.

## Finals and lean-short again (2026-12-03, Max: "Do all 7 steps now tests included"; week at 94%, `--plan-stop 0.99`)

Sonnet, this sheet as on master that day, lean-long as on master that day; every run 10/10.

| arm | runs ($) | median | vs lean-long | verdict |
|---|---|---|---|---|
| lean-short | 0.663 0.692 0.756 | 0.692 | -12% | TIE by $0.003 (lean-long's cheapest run is 0.753); cheaper in 8 of 9 pairs |
| x22b-quiet-decider | 0.740 0.756 0.821 | 0.756 | -3% | TIE |
| x22-stopwaste-drill-low | 0.719 0.798 | 0.759 | -3% | TIE (2 runs: the guard stopped the third at 99% of the week) |
| lean-long | 0.753 0.782 0.989 | 0.782 | 0 | - |
| x22b-scaffold-drill | 0.772 0.787 0.856 | 0.787 | +1% | TIE |
| x22b-budget-meter | 0.730 0.814 0.822 | 0.814 | +4% | TIE |

- The four one-run leads of the screen (-9% to -10%) were noise: on 3 runs each they tie. Nothing is applied.
- lean-short stays cheaper at the median (-12% now, -27% on 2026-11-27) but this time one lean-short run
  touches lean-long's cheapest. It stays the preset for runs nobody pauses; the one-shot launchers' 5-minute
  default (above) rests on the price per write, which does not depend on this race.

## Not done (next, if wanted)

- The 1-run leads inside lean-long's noise (scaffold-drill, stopwaste-drill-low, budget-meter, quiet-decider, all
  -9% to -10%) were not run again; on their one run each they are inside the range a 3-run final would test.
- REPAY needs its own task: one that compacts 3+ times. Done in ticket 26 (26-repay-under-compaction.md): compact.indra saves 19% there; the ledger costs.
- Spend: about $90 list over the two days (every armed row on this sheet since 2026-11-25), 13 points of
  Max's week on 2026-11-27 (7% to 20%).
