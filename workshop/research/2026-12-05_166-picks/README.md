# 166 GHM ideas and sessions to use later

Date: 2026-12-05

How picked: I read the digest of 253 research and handoff docs and the title list of 253 GHM PRs (past sessions). I skipped the already-sent 111 lexicon ideas and the archive. I favored ideas proposed but not done, results that surprised, and dropped threads over shipped work. Where a digest line was thin I trusted its title and marked status unknown. Every row cites a line or PR I saw. Path shorthand in the source column: R = research/, H = vaults/perm handoffs/, W = vaults/wayfinder/first-whole-preset/, T = H/2026-11-17_2136_84eac287_tokeneconomizer-caveman-cross/. Sizes: S one-line tweak under 1h, M a piece or hook or one session, L multi-session experiment, XL direction or architecture.

| flavor | S | M | L | XL | total |
|---|---|---|---|---|---|
| 1 Cut usage | 8 | 10 | 5 | 1 | 24 |
| 2 Proof and measurement | 4 | 7 | 7 | 3 | 21 |
| 3 Guards and safety | 7 | 8 | 3 | 0 | 18 |
| 4 Memory and handoff | 5 | 11 | 1 | 3 | 20 |
| 5 Self-improving loops and meta-harness | 2 | 6 | 5 | 8 | 21 |
| 6 Owner experience | 11 | 7 | 3 | 0 | 21 |
| 7 Wild, unfinished, surprising | 3 | 5 | 7 | 4 | 19 |
| 8 Computer-science magic | 4 | 10 | 6 | 2 | 22 |
| total | 44 | 64 | 37 | 21 | 166 |

## 1 Cut usage

| # | idea | size | status | source |
|---|---|---|---|---|
| 1 | Set skillListingBudgetFraction to 0.003: it saved 4.4k at start, while 0 loads every skill (34.6k) | S | tried-won | R/2026-11-25_harness-stacking/README.md:47 |
| 2 | Offer a 5-minute cache for interactive sessions; the bench says cheaper but a person who pauses says no | S | idea | W/23-every-saver-saved.md:153 |
| 3 | After a pause over 1 hour, start fresh from a handoff instead of resuming | S | idea | W/23-the-80-playbook.md:68 |
| 4 | One task, one session, /clear between tasks: bare compacted 5 of 5 on the wide task, no lean arm did | S | tried-won | W/23-the-80-playbook.md:70 |
| 5 | Owner flips the two idle-return switches in his own settings file; only he can, and it governs every folder with no piece | S | idea | W/10-where-the-cost-goes.md:45 |
| 6 | Set CLAUDE_CODE_SUBAGENT_MODEL_FORCE=1 so helpers run on the cheap model whatever their agent file says | S | idea | R/2026-11-18_token-savers/1_claude-code-knobs.md:14 |
| 7 | Look up, do not read: a wc -c gate before any read and tail-only logs, zero install cost | S | idea | W/22-loadout/mine-1.md:50 |
| 8 | Test a deny list for rarely used built-in tools: the 35 tool schemas are the largest start cost, 20,745 tokens | M | idea | R/2026-12-04_lace-1-start-load/README.md:94 |
| 9 | Observation masking: replace old tool outputs with placeholders; one paper found about half the cost at the same solve rate | M | idea | R/2026-11-18_token-savers/2_free-software.md:33 |
| 10 | Paired run, 6+ runs an arm, of graphify MCP on or off: one test said -22% median, another +3% | M | unknown | R/2026-12-04_lace-1-start-load/README.md:109 |
| 11 | Put rule files under .claude/rules with paths: so they load only when a matching file is touched | M | idea | R/2026-11-18_token-savers/1_claude-code-knobs.md:25 |
| 12 | Fewer, smaller helpers: each costs about 50k before reading; one blocking command and a 10-line report | M | tried-won | H/2026-11-25_0450_012R3Cnd_great-loadout-waves-and-the-four-sessions.md:23 |
| 13 | Agent count is the cost lever: a single checklist agent was 5x cheaper than fan-out; make one-agent the default | M | idea | W/22-loadout/mine-3.md:51 |
| 14 | SubagentStop saves a report over 3,000 bytes to a file; the parent sees the first 1,500 bytes and the path | M | idea | W/cards/wave-18.md:26 |
| 15 | Startload budget check: bench --startload fails a preset that grows past the budget in its json | M | idea | W/cards/wave-02.md:7 |
| 16 | Warn once when an edit targets a file loaded at start (CLAUDE.md, rules, start hook text) | S | idea | W/cards/wave-02.md:23 |
| 17 | trim.same: a repeated output shrinks more the older its first copy is | M | idea | W/cards/wave-23.md:6 |
| 18 | Required-context set plus id-indexed reference plus per-handoff restart, so a huge plan is never reloaded each start | M | idea | W/22-loadout/mine-1.md:49 |
| 19 | Idle-return guard: 10.4% of all cost (25.5% of the last 14 days) was chats left an hour then rewritten | L | idea | W/MAP.md:50 |
| 20 | Clear-payback rule: turns after a fresh start needed to repay a clear; the best policy flips with the re-read share | L | half-done | W/36-when-to-clear.md:20 |
| 21 | budget.dead: does /compact or /clear taken when the meter says so cut the billed cost of a long task | L | idea | W/32-the-forge.md:377 |
| 22 | Bench the skill listing at start (about 24.7 KB in the cloud): the bench runs with slash commands off so it never shows | L | idea | W/22-the-x-stacks.md:75 |
| 23 | Lazy index: no model at index time, summarising put off to the question (LazyGraphRAG-style, 0.1% of index cost) | L | idea | R/2026-11-18_token-savers/2_free-software.md:8 |
| 24 | Build the playbook for 80% less usage: stack the levers and say where they cannot add up | XL | half-done | W/23-the-80-playbook.md:4 |

## 2 Proof and measurement

| # | idea | size | status | source |
|---|---|---|---|---|
| 25 | Print "best of N arms tried" beside any winner; count every arm ever run on a sheet | S | idea | W/cards/wave-08.md:31 |
| 26 | Verify the verifier: DISABLE_PROMPT_CACHING must raise cost; it did, +251%, so the meter sees real moves | S | tried-won | W/22-levers.md:21 |
| 27 | Read why the two wrong runs were wrong in the goal-line 5 v 5; the grade only says pass or fail | S | idea | W/43-the-goal-line-on-sonnet.md:66 |
| 28 | Ban per-turn rule-injecting hooks: caveman via hook cost +22% over no rule | S | tried-lost | R/2026-11-29_reply-styles/README.md:50 |
| 29 | Score must-say facts per dollar with tools on, on real sessions rather than the reply exam | M | idea | R/2026-11-29_reply-styles/README.md:56 |
| 30 | Make doc pages name their bench sheet: 6 of 8 README claims were CANNOT-check for that reason | M | idea | W/38-the-readme-against-the-rows.md:16 |
| 31 | Re-score the claims audit: 278 claims CANNOT be matched because pages do not name a sheet | M | idea | W/30-twins-and-claims.md:66 |
| 32 | Fix the lean-long resume exam: it got 1 right of 5; read the key_fail text and patch | M | half-done | R/2026-11-28_cost-per-right/README.md:60 |
| 33 | Run the 5 v 5 token-receipt for lean-long on sonnet; cost saving -23% had no token receipt | M | half-done | W/43-the-goal-line-on-sonnet.md:56 |
| 34 | Exams miss work no sheet asks about: add sheets so a cheaper preset is not invisible | L | idea | R/2026-11-30_next-run/README.md:46 |
| 35 | Open-exploration test of the start-of-session card; the 90-session test covered lookups only and saved nothing | L | idea | R/2026-12-04_lace-2-map-ab/README.md:50 |
| 36 | One open session per test: ultra was cheaper by 7 and 8% with the same must-say; rerun on more turns | M | tried-won | W/36-one-open-session.md:35 |
| 37 | Mutation-check every selftest: a mutant must make it fail; rows with a failing baseline are unscored | L | half-done | W/29-selftests-that-can-fail.md:161 |
| 38 | Selftest threshold gaps: antigram passed any threshold 0.28 to 0.58 until mutations were added | M | tried-won | W/41-antigram-precise.md:78 |
| 39 | Next-run buyer: pick the one exam run that shrinks overpayment most per dollar it costs | L | half-done | R/2026-11-30_next-run/README.md:16 |
| 40 | Headroom task: find questions where a strong arm can still lose; sonnet aced the first sheet | L | half-done | W/headroom-task/README.md:112 |
| 41 | wide-resume fails for every arm (3 of 15 right); find why before trusting any handoff piece | L | idea | R/2026-11-28_cost-per-right/README.md:109 |
| 42 | Contest rules: 3+ runs an entry, wrong answer loses, no beat of bare in two rounds deletes the entry | XL | half-done | W/17-the-contest.md:59 |
| 43 | Skeptic pass: no piece class passes the receipt rule on existing rows; rerun with arms chosen before results | XL | idea | W/28-the-skeptic.md:151 |
| 44 | A meter that measures cost and refuses to claim benefit | L | idea | T/X2.md:119 |
| 45 | Stress the meter, the single point of failure, under three weightings before trusting any race | XL | half-done | W/22-race.md:62 |

## 3 Guards and safety

| # | idea | size | status | source |
|---|---|---|---|---|
| 46 | Close the deny-rule gap: `git -C <repo> config core.hooksPath` is not refused | S | idea | H/2026-11-24_0611_012R3Cnc_cloud-wide-task-languages-contest.md:68 |
| 47 | Hooks that read CI tell a billing stop from a code failure | S | half-done | H/2026-11-30_1000_012R3Cnb_native-floor-and-owner-hooks.md:39 |
| 48 | Loop candidate rule: same tool name plus same input 3+ times in a session, no model needed | S | idea | T/D3.md:71 |
| 49 | Stop gate sent a cloud session back 8 times because core.hooksPath was unset; make the gate say it once | S | tried-lost | H/2026-11-25_0445_c9817064_deep-work-pieces-and-the-open-scan.md:52 |
| 50 | Never auto-prune tools: one plugin pruned tools the next session needed after ten prompts | S | tried-lost | T/S15.md:128 |
| 51 | Refuse --no-verify, core.hooksPath=, HUSKY=0 and SKIP= in Bash, telling the model to fix the hook or ask | M | idea | W/cards/wave-32.md:26 |
| 52 | Breaker with half-open probe: after a cool-down that doubles each trip, allow one call | M | idea | W/cards/wave-33.md:8 |
| 53 | Schmitt-trigger breaker: trip at 3 fails, reset only after 2 passes in a row | M | idea | W/cards/wave-33.md:15 |
| 54 | Dead-letter file: park refused or failed calls in scratch/dlq.jsonl so unfinished work is not lost | S | idea | W/cards/wave-34.md:24 |
| 55 | Stop hook counts skip, skipif and xfail marks and prints only a rise, so green cannot hide a hole | M | idea | W/cards/wave-30.md:26 |
| 56 | Second-reader skill: reports faults and numbers that are wrong, lists NOT CHECKED, never judges worth | M | half-done | vaults/proposals/second-reader/SKILL.md:55 |
| 57 | Incidents kind: each real mistake becomes a case the bench replays against the guards | L | half-done | H/2026-11-16_1358_4be5ac58_githubmaster-stacks-and-rebuild-checks.md:26 |
| 58 | Replay of the 10 incident commands live, with and without the antigram lesson, counting fires | L | idea | W/32-the-forge.md:375 |
| 59 | Meta-test: flip a guard to never block and check its selftest fails | S | tried-won | lab/think-become-loop.md:36 |
| 60 | retireGHM: report what a piece costs and the one line that takes it out | M | idea | vaults/proposals/four-structures/PROPOSAL.md:14 |
| 61 | island_check --strict refuses a second build of an idea master already has; needs the owner's call | M | idea | H/2026-11-25_0453_012R3CnbQ_rescue-of-the-lost-branches.md:55 |
| 62 | Constitution held by code, plus a bench that picks its next run | M | tried-won | PR #115 |
| 63 | Foolproof stack: a yes given without reading cannot lower quality | L | half-done | PR #248 |

## 4 Memory and handoff

| # | idea | size | status | source |
|---|---|---|---|---|
| 64 | Carry a task's END in packet.state, keeping "for later" sentences whole, not only its head | S | idea | W/21-e1.md:91 |
| 65 | Stack packet.state with a one-line "leave a handbrief" rule | S | idea | W/21-e1.md:93 |
| 66 | Handoff prints how many bytes the next session will load if it follows it | S | idea | W/cards/wave-25.md:16 |
| 67 | SessionEnd writes dirty-file list; next start reads one line with the count | S | idea | W/cards/wave-27.md:8 |
| 68 | Hold test memory in indra form by code: 11 planted faults fail it | S | tried-won | H/2026-11-24_0959_30078c92_handoff.md:55 |
| 69 | PreCompact saves paths, ids and numbers; SessionStart after compact diffs them and injects what was lost | M | idea | W/cards/wave-25.md:26 |
| 70 | Sleep job builds the next handbrief before the next session asks | M | idea | W/cards/wave-09.md:31 |
| 71 | Leitner boxes for notes: a read that precedes a good call moves the note up, a failure moves it down | M | idea | W/cards/wave-22.md:71 |
| 72 | Clonal failure memory: hash command plus first error line, store the fix that exited 0, show on repeat | M | idea | W/cards/wave-37.md:8 |
| 73 | Changelog form "was X until DATE because WHY" with asof DATE answered by code | M | idea | W/cards/wave-01.md:16 |
| 74 | Snapshot-plus-addenda handoff: only a small snapshot changes per session so the rest stays cache-stable | M | idea | W/22-loadout/mine-3.md:50 |
| 75 | Short ledger after compaction ties; full ledger refills context and costs, so keep it short | M | tried-lost | W/26-repay-under-compaction.md:46 |
| 76 | Idle handoff replaces compaction: 10 minutes to write and save one, allowed by the owner | M | half-done | H/2026-11-24_0026_86ff0984_replay-lab-and-the-idle-handoff.md:50 |
| 77 | Session vault: all 192 past sessions carded, undone list and lost branches (open) | M | half-done | PR #244 |
| 78 | Save ladder: commit, push, merge save points in every workspace (open) | M | half-done | PR #242 |
| 79 | Compaction exam finds hooks lose older values; fix compact.indra (open) | M | half-done | PR #247 |
| 80 | Two-session carry: nothing cost 5.5x net, but packet arms lose planted facts; retry with the end-of-task fix | L | tried-lost | H/2026-11-25_0445_c9817064_handoff.md:72 |
| 81 | Quality tests for long, context-heavy sessions so compaction can be judged, since the owner says it costs quality | XL | idea | H/2026-11-24_0903_012R3Cnb_hundred-cards-wave-1.md:54 |
| 82 | Memory laid out like a cache: strict stable prefix, changing tail | XL | idea | W/18-the-stackable-brief.md:224 |
| 83 | Memory trackers as a recall aid, since short-term recall is the main LLM weakness | XL | idea | H/2026-11-24_0903_012R3Cnb_hundred-cards-wave-1.md:29 |

## 5 Self-improving loops and meta-harness

| # | idea | size | status | source |
|---|---|---|---|---|
| 84 | Mark each mined technique in one of five bins: saves-new, saves-known, costs, unmeasurable | S | tried-won | H/2026-11-25_0450_012R3Cnd_great-loadout-waves-and-the-four-sessions.md:54 |
| 85 | Think-become note's next round says which items master has done (open) | S | half-done | PR #243 |
| 86 | Failed-question digest (Agent Debugger style), only after --why proves too thin, since it costs tokens | M | idea | R/2026-11-28_ahe-hybrid/MAP.md:90 |
| 87 | Self-autopsy: find round trips where the next question depends on the last and batch what can be | M | idea | R/2026-12-04_lace-0-self-autopsy/README.md:41 |
| 88 | Hybrid driver with agentic fallback always right but dearer when the driver fails; price a smarter retry | M | tried-lost | R/2026-12-04_lace-4-driver-limits/README.md:55 |
| 89 | SessionStart hook hands an agentic session the failing test text; an earlier milder form was tried | M | unknown | R/2026-12-04_lace-3-code-drives/README.md:89 |
| 90 | Retry with the new failure text found the second bug's file every time; build the two-stage driver | M | idea | R/2026-12-04_lace-4-driver-limits/README.md:53 |
| 91 | Meta-harness claims board: claim and list use git fetch, with stale claims expiring | L | half-done | W/25-the-frontier.md:71 |
| 92 | Receipt rule by code: dealt-chance replaces "every run without costs more" | M | half-done | W/25-the-frontier.md:42 |
| 93 | One-model-call driver: right 18 of 18 at 0.42 to 0.58 of a default session on small fixtures; widen the fixtures | L | tried-won | R/2026-12-04_lace-synthesis/README.md:24 |
| 94 | Driver on open work: a tenth of finding at most; model compute is 28% of find cost, try to script it | L | idea | R/2026-12-04_lace-5-driver-shaped/README.md:56 |
| 95 | Breed pieces: grow stackables 3x (cards done, pieces 189 of 537) and finish building | XL | half-done | H/2026-11-30_0438_3d5b78d9_handoff.md:73 |
| 96 | Deep mine of 1,350 protocol files and 2,552 skills for token-cutting mechanisms | XL | half-done | H/2026-11-25_0450_012R3Cnd_great-loadout-waves-and-the-four-sessions.md:33 |
| 97 | Think-become loop: a reading of one prompt, next round says what is done | L | half-done | lab/think-become-loop.md:36 |
| 98 | Far crosses: immunology, markets, auctions, viruses bred with pieces | XL | idea | W/cards/wave-37.md:6 |
| 99 | Ramble-forge: a spoken idea to one proven piece, then the craft stack of 12 pieces (open) | XL | half-done | PR #144 |
| 100 | Workflow that designs workflows, with forge cards recording each result | XL | half-done | H/2026-12-04_0450_012R3Cnd_githubmaster-eight-tasks-and-the-well-echo.md:23 |
| 101 | What the neural lace should be: six studies in one page, merge with the start-load work | XL | half-done | R/2026-12-04_lace-synthesis/README.md:10 |
| 102 | AHE x GHM hybrid: every outside idea mapped against GHM's own | XL | half-done | R/2026-11-28_ahe-hybrid/MAP.md:1 |
| 103 | Fleet: capped read-only agent jobs on a Console API key (closed unmerged) | XL | unknown | PR #126 |
| 104 | Yield router: send each task to the preset and model with most RIGHT answers per dollar | L | half-done | PR #239 |

## 6 Owner experience

| # | idea | size | status | source |
|---|---|---|---|---|
| 105 | Ask when the owner is stuck, then let a hook own it (owner.todo came this way) | S | tried-won | H/2026-11-30_1000_012R3Cnb_native-floor-and-owner-hooks.md:28 |
| 106 | Never pick a number or word a rule for him: ask | S | tried-won | H/2026-11-16_1358_4be5ac58_githubmaster-stacks-and-rebuild-checks.md:44 |
| 107 | Handoff notes are always saved; do not invent rules about when | S | tried-won | H/2026-11-30_0328_66faf068_handoff.md:42 |
| 108 | Tests are quality only: do not measure their cost | S | tried-won | H/2026-11-24_0903_012R3Cnb_hundred-cards-wave-1.md:65 |
| 109 | Tell the owner what each tool costs before he types (tool-cost view) | S | idea | W/cards/wave-24.md:25 |
| 110 | Reply style file with "ask before saving" rule stays the base for every reply bench | S | tried-won | R/2026-11-29_reply-styles/styles/style-max.md:31 |
| 111 | Reply check: ratio of dropped filler words per reply, logged one line a reply | S | idea | W/cards/wave-36.md:42 |
| 112 | Never leave ids unexplained: a reply cited a new section with no gloss; add a check for unglossed ids | M | half-done | W/21-e3.md:16 |
| 113 | Short, exact reply checks on length and words, one hook run a reply | S | idea | W/cards/wave-35.md:9 |
| 114 | Caveman plugins cut output 31 to 39% yet cost per answered question rose 10 to 46%: no more style hooks | M | tried-lost | W/22-caveman-by-hook.md:18 |
| 115 | Ideas-not-built list of the native-floor session, in order of value, as the owner's next menu | S | idea | H/2026-11-30_1000_012R3Cnb_native-floor-and-owner-hooks.md:42 |
| 116 | Skill picker: 12 of 12 right when the task names the skill; test when it does not | M | half-done | W/21-e68.md:52 |
| 117 | A fifth plugin carrying skills, only on the owner's word, about 50 tokens a skill a session | M | idea | H/2026-11-30_0638_012R3Cnb_four-plugins.md:41 |
| 118 | What an independent review found about guide.brace, so a brace gets its steps (open) | M | half-done | PR #235 |
| 119 | Handoff for merging the open GHM PRs: state, queue, traps (open) | S | half-done | PR #233 |
| 120 | Owner-facing hooks: merge checklist, owner todo, CI reason, flaky re-run | M | tried-won | PR #112 |
| 121 | PC copy done note: back up, robocopy, apply preset locally; reuse as a sync recipe | M | tried-won | H/2026-11-30_1334_012R3Cnc_pc-sync-done.md:23 |
| 122 | Owner's loop: "BUILD EVERYTHING and set up the next turn to continue"; a continue-until-done runner | L | half-done | H/2026-11-23_2132_b0fd42c5_one-place-lean-long.md:69 |
| 123 | Pocket repo: a slim copy for new sessions; make it the default start | L | half-done | PR #236 |
| 124 | Repo easier to navigate for new sessions, then measure how many reads a first answer takes | L | half-done | PR #230 |
| 125 | Show activation instructions for any saver that does not auto-save | S | idea | H/2026-11-23_2132_b0fd42c5_one-place-lean-long.md:73 |

## 7 Wild, unfinished, surprising

| # | idea | size | status | source |
|---|---|---|---|---|
| 126 | Cutting the start smaller COSTS: fewest tools +47%, smallest start +43%; find the floor that does not | L | tried-lost | W/25-toll-and-repay.md:160 |
| 127 | Words told to the session (rules, languages, indra, sutra) never won, tied at best; stop adding them | S | tried-lost | W/25-toll-and-repay.md:153 |
| 128 | Ultra-cloud preset cost +107% over lean-long: map which effort setting causes it | S | tried-lost | W/21-preset.md:61 |
| 129 | Receipt-cage lost 3 of 7 replies to the turn cap: keep the logging, raise the cap, retry | M | tried-lost | W/21-e45.md:66 |
| 130 | Do protocol kernels ship fewer false claims at +5 to 15% cost? Run the pre-registered test | L | half-done | W/21-e45.md:13 |
| 131 | Bloom plus trigram index so most misses cost one lookup | M | idea | W/cards/wave-20.md:24 |
| 132 | Later change breaking an earlier one is what costs the small model; build crossing tasks | M | idea | W/headroom-task/README.md:114 |
| 133 | Plugins: ghm-lean carries cache.freeze, ghm-find carries recall.ledger (open) | M | half-done | PR #245 |
| 134 | Clinic experiment: acupuncturist, acupuncture or a hybrid, norm rule under natural variation | M | unknown | R/2026-12-04_clinic-experiment/RESULTS.md:32 |
| 135 | Long-cheap leftovers and an unapplied bench stdin fix, archived: re-read before deleting | S | unknown | PR #104 |
| 136 | Size law "gains flatten by 6KB, cost doubles by 50KB" for law files: test it | L | idea | T/S14.md:37 |
| 137 | Contest round 2 was paused on the owner's word; resume it with the rule 6 deletions | L | idea | W/23-every-saver-saved.md:154 |
| 138 | The fifty-savers catalog: build next the ones with a number behind them | L | half-done | W/16-fifty-savers.md:70 |
| 139 | Foraging, tumors, ethograms: far-cross cards of a second round of breeding | L | idea | W/cards/wave-38.md:9 |
| 140 | C++ floor: port the 12 hot PreToolUse guards one at a time, kept only when parity holds | XL | half-done | R/2026-11-30_cpp-floor/README.md:39 |
| 141 | How far can a model be nurtured into more language structure with no training, and is it worth its context | XL | idea | T/X4.md:86 |
| 142 | Finish the 40+ waves of cards, each wave proven or cut before the next | XL | half-done | H/2026-11-24_0903_012R3Cnb_hundred-cards-wave-1.md:35 |
| 143 | Lessons that fire only on an incident's own form (antigram), grown from every real mistake into a library | XL | half-done | W/41-antigram-precise.md:5 |
| 144 | Stackable first hundred cards, closed unmerged: reopen only the wave-1 measures | L | unknown | PR #9 |

## 8 Computer-science magic

Small, old, proven tricks that do a lot of work for very little. Each row names the trick and where it would plug in. Source is a real GHM or Forge place it ties to; "CS" means the trick comes from computer science, not from GHM's own notes.

| # | idea | size | status | source |
|---|---|---|---|---|
| 145 | Content hash every file read; a reread of an unchanged file returns "same as before, hash X" instead of the bytes | M | half-done | GHM port loadout/kits/find/reads/reads.hash/ (uncommitted, claude/forge-pollen) |
| 146 | SPRT race: stop a bench as soon as one arm is clearly better, instead of a fixed run count; often 3 runs, not 10 | M | half-done | benchGHM.py sprt (port) and Forge `bench --until-sure` |
| 147 | Mutation testing on every guard: break the code on purpose, a proof must catch it; a guard no test can break is decoration | M | tried-won | Forge `forge prove` mutate 372/465 (80%) |
| 148 | Delta handoff: keep one snapshot, write only what changed each session (like a video keyframe plus diffs) | M | idea | W/22-loadout/mine-3.md:50 |
| 149 | Delta debugging (ddmin): halve a failing prompt or preset again and again until the smallest piece that still fails is left | L | idea | CS; fits the leave-one-out runs in W/ |
| 150 | Bloom filter of "already told the owner": a tiny bit array answers "said this before?" with no transcript read | S | idea | CS; Forge coroner told-once state |
| 151 | Memoize pure tool calls: same command on the same tree hash returns the saved output, zero new tokens | M | idea | CS; Forge gate (passes once per clean tree) |
| 152 | Incremental recompute (make-style): regenerate maps and docs only for files whose hash changed | M | idea | CS; GHM maps regenerate whole each time |
| 153 | Git bisect for usage: find the commit where start-up cost jumped, automatically, in log2(n) runs | M | idea | CS; R/2026-12-04_lace-1-start-load |
| 154 | Prompt-cache-aware ordering: put what never changes first, what changes last, so the cache hits more | S | idea | H08 cache_health: 36.9M wasted tokens, $356 |
| 155 | Copy-on-write sessions: fork a session cheaply from a shared cached prefix instead of reloading context | L | idea | CS; idle-return finding in Start-here 1 |
| 156 | Lazy loading: skills, docs and maps load only on first touch (a stub until then) | S | tried-won | R/2026-11-25_harness-stacking/README.md:47 (0.003 budget) |
| 157 | Information-gain questions: ask the owner the one yes/no that splits the most remaining choices (20-questions style) | M | idea | CS; owner wants fewer, sharper asks |
| 158 | Property-based testing for hooks: generate thousands of odd shell lines, check no guard crashes or is bypassed | M | idea | CS; Forge kit.shell_commands tokenizer |
| 159 | Invariants as code: state rules ("never commit scratch/") as checks that run, not prose a model must remember | S | half-done | Forge LAWS.md and pieces |
| 160 | Merkle tree of the repo: one root hash says "nothing changed" in O(1); walk down only the branches that differ | L | idea | CS; extends 145 and 152 |
| 161 | Fixed-point loop: rerun improve-measure until the output stops changing, then stop (no wasted extra rounds) | M | idea | CS; meta-harness loops in flavor 5 |
| 162 | Multi-armed bandit for presets: route each new session to the preset most likely best, learn from every run for free | L | idea | CS; GHM presets lean-long, x-apex |
| 163 | Rate-distortion budget: give each start-up file a byte price and keep only the set with most value per byte (knapsack) | L | idea | CS; free.py skill-rent idea |
| 164 | Speculative execution: a cheap model drafts, the strong model only verifies; pay strong prices only on the check | L | idea | CS; Start-here 7 one-call driver |
| 165 | Content-addressed memory: store every fact by its hash, so the same fact is never saved twice across brains | XL | idea | CS; fractal-memory .fzm packs |
| 166 | Self-describing tools (quines for harnesses): each piece can print its own proof, doc and example from its code, so docs never drift | XL | half-done | Forge docs/03-pieces.md is generated from pieces |

## Start here: 7 picks

1. Idle-return guard (section 1): 25.5% of the last 14 days of cost was chats rewritten after an hour; the biggest measured waste with no fix yet.
2. Cut per-turn style hooks (section 2): +22% cost is measured, removing them is a one-line change.
3. Carry a task's END in packet.state (section 4): small, and the packet tests showed lost planted facts.
4. Skill listing budget at 0.003 (section 1): 4.4k saved at start, measured, a settings line.
5. Refuse --no-verify and hooksPath edits (section 3): a guard with known bypass holes in cloud clones.
6. Fix the lean-long resume exam (section 2): it got 1 right of 5, a measured hole in the main preset.
7. One-model-call driver on small bugs (section 5): right 18 of 18 at about half the cost; widen to more fixtures.
