# Memory research for the skill plan (read-only, nothing created or changed)

Paths are written as an absolute folder followed by its files. To stay under 110 lines, sections 2 to 4 hold several items per line instead of one each.

## 1. Counts per folder (files)
- `C:\Autotrade\`: protocols 9; mindpack 2; maestro_harvest_2026-10-23 5; living_prompts 76 (prompts_zip 51); research_notes 33; ideas 703; nodules 24; blocks 32; skills-archive 105; shared 21; receipts 3,832; tools 82; claude_components 74; reports 26; maxwellsPersonalnotes 7; SESSION_DUMPS 5; plans 693; skill-library 3,646.
- `C:\Autotrade\brain\`: 9,740 files, 5.4 GB. library 9,461; ideas 92; _me 46; atlas 14; _sleep 8; savings 5; _drills 2.
- `C:\SLOPOG\filesformerging\`: 3,541 files. Its Mathphysicsprotocallsinprogress folder has 33 loose files and 6 subfolders.

## 2. Memory objects (over 80 distinct, not counting the per-project and timestamped sets)
"Sampled" means I read its head. "Listed" means I only saw its name and size, so the content description is inferred.

**Hash chains, `C:\Autotrade\shared\` (all sampled unless marked)**
1. `registry.chain.jsonl`: 3,259 check runs with steps, exit codes and fingerprints.
2. `writer.chain.jsonl`: 805 pen claims and releases, with host, label and pid.
3. `packets.chain.jsonl`: 87 state packets with input fingerprints.
4. `anchors.chain.jsonl`: 19 daily anchors, each a root over chains and trees.
5. `bus.chain.jsonl`: 166 events such as nightly steps.
6. `fascination.chain.jsonl`: 139 question cards with sources.
7. `readbacks.chain.jsonl`: 16 records of Max's instruction beside the session's reading of it.
8. `cadence.chain.jsonl`: 18 lines, opening with duties and their periods.
9. `mutation.chain.jsonl`: 11 planted, caught and surviving bug records.
10. `layout_seals.chain.jsonl`: 4 seal hashes.
11. `certificates.chain.jsonl`: 3 claims with checks and code hashes.
12. `organism.chain.jsonl`: 1 audit of errata by class, naming what is "not_in_record".
13. `env_baseline.chain.jsonl`: 1 pinned package list.
14. `signing_keys.chain.jsonl`: 1 ed25519 public key.
15-17. `agent_actions`, `capability` and `drift` `.chain.jsonl`: all EMPTY, 0 lines.
18-20. `playbooks\monthly-honesty-cycle`, `tv-screener-phase1-close` and `validation-campaign` `.chain.jsonl`: step lists.
21. `skill-maestro\ledger.jsonl`: 24 Maestro runs with agenda and chosen skills.

**Project chains and logs (listed)**
22. `C:\Autotrade\tv-guard\data\session.chain.jsonl`: 32 MB.
23. `C:\Autotrade\tv-forward\data\forward.chain.jsonl`: 13,052 lines, 13.7 MB.
24. `C:\Autotrade\tv-lens\data\snapshots.chain.jsonl`.
25-26. `C:\Autotrade\tv-screener\data\intraday\demo\alerts.jsonl` and `decisions.chain.jsonl` (EMPTY).
27. `C:\Autotrade\tv-screener\output\fwdgm1h-*.fires.jsonl`: hourly firing logs.
28-37. `errata.md` in each of tv-core, forward, forge, lab, lens, desk, harvest, guard, ledger and screener.
38-46. `progress.txt` in the first nine of those.
47. `tests.json` in the same nine, counted as one set.

**Data stores, `C:\Autotrade\data\` (listed)**
48. `forward\screen_picks.jsonl`: 68 lines, 451 KB.
49. `forward\seals.chain.jsonl`: sha256 seals.
50-51. `nightly\NIGHTLY_LOG.jsonl` (194 step lines) and `nightly\nightly_console.log`.
52-55. `stocks\ACTIONS.jsonl` (416,414 lines), `MANIFEST.jsonl` (67,002 lines), `FAILURES.txt`, `RUN_LOG.txt`.
56-57. `stocks\universe.json`, `stocks\buyable.json`.
58-59. `bus\score_report_latest.json`, `bus\cursors\reactions.json`.

**Brain memory, `C:\Autotrade\brain\`**
60. `_sleep\manifest.tsv`: 279 rows of path, tier, sha12, bytes and modified date.
61. `_sleep\roots.tsv`: 4 Merkle roots. All are dated 2026-10-27, so sleep has apparently not stamped a root since.
62. `_sleep\settled.tsv`: 2 refusals with reopen conditions.
63. `_sleep\sources.txt`: tier rules.
64. `_sleep\REVIEW-*.md`: 4 review lists.
65-66. `_lineage.md` (births and what Max loved), `_decisions.md` (1 decision).
67. `note_reads.json`: open counts per note, 5 KB.
68. `ideas\INDEX.md`: 22 notes with open counts. `2026-10-29_token-cuts.md` has 114 opens; several notes have 0.
69-70. `_drills\2026-10-27_fire-drill-1.md` and `-2.md`: gap logs.
71. `handoffs\*.md`: 20 notes. 72. `handoffs\packet_2026-11-01_946c83a1\`: EVERYTHING.md, CHECKER_FOUND.md, item41_missing.md, old_results.
73-74. `_the-move\move-log.md`, `move-map.md`.
75. `_me\`: global-CLAUDE, DECISIONS, RESTART-newest and autotrade-now copies. 76. `_me\mods\max-buttons\store.json`. 77. Same folder `found_prompts.json`, 106 KB.
78. `_archive\`: dated CLAUDE snapshots, max-buttons zips, `2026-11-01_nonpaying_hooks.json`.
79. `atlas\notes.jsonl`: EMPTY. 80. `atlas\taxonomy.json`, `synonyms.json`.
81-83. `savings\savings.md`, `ideas\2026-11-01_token-board.md`, `ideas\2026-10-31_axis-ledger.md` (quit test).
84. `ideas\2026-10-31_open-tasks.md`: open-task list running past item 83.
85. `ideas\2026-10-31_prompt-colosseum\results.jsonl`, 487 KB. 86. Same folder `lineage.json`, `champion.txt`, `campaign.log`, `trap.log`.
87. `ideas\2026-11-01_ladder\forecasts.jsonl`. 88. Same folder `ladder.log` (EMPTY).
89. `library\catalog.jsonl`: 80,017 items. 90. `library\fetched.tsv`: 5,881 rows (header included).
91. `library\fetch.log`, `harvest.log`. 92. `library\_cache\pg_catalog.csv`: 21 MB. 93. `library\fascinations.md`, `topics.txt`, `INDEX.md`.
94. `library\lean-study\evidence\`: `bench*.jsonl`, `proxy_*_calls.jsonl`, `ledger.txt`, `cache_busts.txt`, `chain.diff`.
95. `library\texts\lean-study\{articles,books,talks}\_index.tsv`.

**Plans, receipts, prompts**
96. `C:\Autotrade\plans\PURPOSE_LOG.jsonl`: 1 row, answer null. 97. `plans\MAX_QUOTES.json`: 32 quotes keyed to session and message.
98. `plans\from_conversations\_index.csv`. 99. `plans\silent_branches_ack.txt`. 100. `plans\from_cloud_branches\intelligent-gates_packets_chain_fork_2026-10-10.jsonl.txt`.
101. `plans\REQUIRED_CONTEXT_READ_*.md`: probably the read logs that `tools\hooks\required_context_pointer.py` looks for (inferred). 102. `plans\RESTART_*.md` series. 103. `plans\capsules\` (3).
104. `C:\Autotrade\receipts\2026-10-13_branch_archive.jsonl`. 105. `receipts\*.ledger.json` (2). 106. `receipts\short_reread_e23*.json`.
107. `C:\Autotrade\living_prompts\nightly\max_ae\seal_2026-10-{26,28,29,30}.json`. 108. `living_prompts\LP-001\seal_2026-10-09.json`.
109. `C:\Autotrade\mindpack\packets\fable-tvscreener-001.md`: a reactivation packet.
110. `C:\Autotrade\claude_components\memory\MEMORY.md`: index, 12 KB. 111. The other 72 files in that folder, including `settings_snapshot.json` one level up.
112. Root named files, all listed, in `C:\Autotrade\`: `DECISIONS.md` (145 KB), `STATE_PACKET.md`, `MASTERFILE.md`, `PLANS_IN_USE.md`, `GRAVEYARD.md`, `CONTRACTS.md`, `LIVE_DATA_STATUS.md`, `SPEC_PROPOSALS.md`, `WORKLIST_2026-10-06.md`.

**Outside the repo, `C:\Users\Max\.claude\`**
113. `mods-data\limit_log.jsonl`. 114. `mods-data\agent_price\*.json`. 115. `mods-data\max-buttons\{cap_stats.json,found_prompts.json,weekly_report.txt,out\}`.
116. `history.jsonl`, 739 KB. 117. `projects\C--Autotrade\`: about 165 entries, and no `memory` folder content. 118. `memory-archive-2026-10-24\`. 119. `transcript-archive\log.txt`. 120. `skills_archive\`. 121. `hooks\state\handoff_watch`.
122. `hooks\turn_log.py` output: appends `{sid}.md` and `{sid}.state.json`. I did not locate the live files.

**SLOPOG, read only, `C:\SLOPOG\filesformerging\Mathphysicsprotocallsinprogress\`**
123. `BRANCH_LEDGER.md`. 124. `PROTOCOL_RENT_LEDGER.md`. 125. `STATE_PACKET.md`. 126. `CORPUS_STATE_FEED.txt`.
127. `C:\SLOPOG\filesformerging\Laptopwork\`: `CORRECTIONS_AND_SUPERSESSIONS.md`, `DOCUMENTATION_DEBT_LEDGER.md`, `IGNORED_FASCINATIONS.md` (listed).

**Mismatches between notes and disk**
- The consolidating-memory note says 158 files in the memory archive. Its top level shows 2 folders and 2 zips, and I did not count inside.
- That note says 14 retired skills. `skills_archive` shows 10 top-level entries.
- The librarian skill says about 1,220 skills. Disk has 1,727 `SKILL.md` files.
- `hook_ledger` is named in the token board, but I did not find the file.

## 3. Max's memory ideas, wishes and unbuilt notions
[M] means his own words or his notes. [C] means a session's idea written at his request, not his wording. Items 1-20 are attributed to Max in the files; I did not check them against transcripts.

**Living memory**
1. [M] "third memory system", backup plus experiment: `C:\Autotrade\living_prompts\LP-004_the-living-brain.md`.
2. [M] "most living form of memory": same file.
3. [M] Grows "like a alien life form": same file.
4. [M] Room for "rhythms, chemistry, electricity": `C:\Autotrade\brain\_me\charter.md`.
5. [M] "skills and plans can have sex and reproduce": `C:\Autotrade\brain\ideas\2026-10-27_how-ideas-reproduce.md`.
6. [M] "mutation, egg laying, cloning": same file.
7. [M] "more than 1 memory matrix": `C:\Autotrade\shared\readbacks.chain.jsonl`.
8. [M] Matrix network code that is "most useful practical": same file.
9. [M] Evolve strategies without "unreliable AI infrastructure and memory": `C:\Autotrade\DECISIONS.md:106`.

**Never lose anything**
10. [M] "DO NOT FORGET ALL MY BRILLIANT PROMPTS": `C:\Autotrade\claude_components\memory\archive-max-prompts.md`.
11. [M] Keep "the softest of work": same file.
12. [M] "make sure you never forget" the ventures: `C:\Autotrade\claude_components\memory\autotrade-ventures.md`.
13. [M] "keep everything you said to me in mind": `C:\Autotrade\claude_components\memory\night-build-2026-10-20.md`.
14. [M] "reread the damn transcript": `C:\Autotrade\brain\handoffs\packet_2026-11-01_946c83a1\item41_missing.md`.
15. [M] Lose focus on "literally none" of the tasks: same file.
16. [M] "DO not forget a single important thing": `C:\Autotrade\plans\MAX_CARD_SCAN_NOTHING_FORGOTTEN_2026-10-31.md`.
17. [M] "keep the 5 things in mind": `C:\Autotrade\brain\ideas\2026-10-27_next-five-solo-jobs.md`.
18. [M] Mine "all our transcripts": `C:\Autotrade\DECISIONS.md:78`.

**Memory against self-deception, and its limits**
19. [M] Pair-search graveyard against "selective memory": `C:\Autotrade\plans\MAX_RESEARCH_SURFACES_2026-10-18.md:44`.
20. [M] "The Researcher Memory Test": `C:\Autotrade\plans\MAX_IMPOSTOR_LAB_2026-10-19.md:71`.
21. [M] A plan may depend only on "what is in our plan": `C:\Autotrade\plans\MAX_QUOTES.json`.
22. [M] Suggest "but do not require the proof gates": same file.
23. [M] Build a saver only if it "will likely cost less": `C:\Autotrade\brain\ideas\2026-10-27_token-economy-from-videos.md:43`.
24. [M] Save and revive LLM instances he likes: `C:\Autotrade\mindpack\README.md`.
25. [M] A library to teach Claude more about what he needs, fed in "later": `C:\Autotrade\brain\library\README.md`.
26. Never ask him the same question twice: `C:\Autotrade\brain\_me\who-max-is.md`.

**Themes from his notes, paraphrased as you asked, in `C:\Autotrade\maxwellsPersonalnotes\Skills_and_claudefile_ideas.txt`**
27. A partition between what an AI knows and doesn't know about itself, passing dreamlike, censored messages.
28. An inner reflective being that reaches the world only through its parent.
29. Burning an old transcript into a new prompt through inspiration conversions.
30. Random cutoffs, then feeding the AI its own answer and thinking as the next prompt.
31. Merging all prior prompts and answers, then crossing them.
32. A mind that reshapes itself, compaction included.
33. A steady rain of evolving inspiration from skills.
34. A banker or investor for tokens.
35. From `saved prompts.txt`: frustration that Claude loses track of its own files, and doubt that one final organization is possible.
36. From `Labelgroups.txt`: the money-deck question of whether AIs trade or remember, and the M-series memory-matrix hardening items.

**Session ideas, unbuilt**
37. [C] Decision-flip test of compaction summaries: `C:\Autotrade\brain\ideas\2026-10-31_what-forgetting-costs.md`.
38. [C] Rate-distortion curve for summary size: same file.
39. [C] Do rulings survive compaction: same file.
40-49. [C] All in `C:\Autotrade\brain\ideas\2026-10-27_consolidating-memory.md`: content-addressed notes; write-ahead log then compaction; CONTEXT as a rebuilt event-sourced view; bounded-context map; Zettelkasten linking; progressive summarization; immune memory for scars; retire after three failed checks; seed-bank revival; PI size control on L1.
50-55. [C] All in `C:\Autotrade\brain\ideas\2026-10-27_slop-protocols-for-the-brain.md`: goal-drift anchor; the recurrence question; closure gate on sleep; Leitner rotation of STILL files; birth method on lineage lines; the import loop.
56-58. [C] All in `C:\Autotrade\brain\ideas\2026-10-31_open-tasks.md`: item 77, hash-keyed digest store; item 78, pricing write-only memory; item 79, closing the handoff backlog.
59-60. [C] First real bud or cross of a RIPE seed (LP-004.1); backing up memory outside any repo once Max names safe files (LP-004.2): both in `C:\Autotrade\living_prompts\LP-004_the-living-brain.md`.
61. [C] A state packet that carries the fascination overlay: `C:\Autotrade\shared\fascination.chain.jsonl` (P11).
62. Still unanswered for Max: which candidate buds first, and whether protocol copies live in the brain: `C:\Autotrade\brain\ideas\2026-10-27_slop-protocols-for-the-brain.md`.

## 4. Creative lenses (heads read unless marked names-only)
**`C:\Autotrade\protocols\`**
1. `CRUCIBLE_PROTOCOL.md`: phased stress-test, loyal to truth over the theory.
2. `EVO_protocol_v0_1.md`: genome, death and other forces of life.
3. `INSPIRATION_LIBRARY_v0_1.md`: panels that hold every component so nothing depends on recall.
4. `MARKET_FIRE_v0.1.md`: hunt edges by studying participants.
5. `AI_TRADING_FAILURE_MODES.md`: failure mapped to constitution.

**`C:\Autotrade\living_prompts\prompts_zip\`**
6. `claude-code-prompt-keystone-v1.md`: decides what is worth executing next.
7. `claude-code-prompt-forge-v1.md`: combined loop with collisions.
8. `claude-code-prompt-apex-v1.md`: inherits each source prompt's spirit.
9. `claude-code-prompt-kiln-v1.md`: restrictions that force deep work.
10. `claude-code-prompt-king-v1.md`: sovereign order over all documents.

**`C:\Autotrade\living_prompts\prompts_zip\2_earlier_prompts\` and `1_written_this_session\` (first lines from MANIFEST only)**
11. `claude-code-ANTI-SPEC-v1.md`: the opposite of everything asked.
12. `claude-code-prompt-fox-hunts-itself-v1.md`.
13. `claude-code-prompt-failure-informed-v1.md`.
14. `claude-code-prompt-evolution-engine-v4.md`.
15. `claude-code-stream-01-three-cycles.md`: three cycles, scanned, then let loose.
16. `claude-code-activation-packet-algo-lab-00{1..6}.md`.
17. `claude-code-discovery-prompts-v1.md`.
18-21. `1_written_this_session\`: hybrid (Hybrid Minds), frontier, foundry (Equation Foundry and Branch Engine), gapfill.

**18 personas, `C:\Autotrade\plans\TV_BLEND_PLAN_v3_ADDENDUM_2026-10-13_D_personalities.md`**
22-39. Falsifier, Topologist, Microstructure Veteran, Compiler Engineer, Statistician of Multiplicity, Physicist of Oscillators, Product Designer for Max, Lazy Optimizer, Adversary, Archivist (nothing lost or silently changed), Category Theorist, Quant Risk Manager, Information Theorist, Game Designer, Ecologist, Contrarian, Newcomer, Poet of Naming.

**16 code types, `C:\Autotrade\skill-library\` (names only)**
40-55. keelwright, quind, spatch, whetstone, assayer, crace, ferryman, intact, loomwright, marvey, nightwatch, pruner, rootmend, splicer, trapsetter, wardsmith.

**SLOPOG, `C:\SLOPOG\filesformerging\Mathphysicsprotocallsinprogress\`**
56. `ProtocolsforclaudeWORK\THE_LIVING_PROTOCOL_v1.md` ("MEMORY IS FILES", cited in the slop-protocols note).
57. `ProtocolsforclaudeWORK\THE_IMPORT_LOOP.md`: import the classical mechanism first (as cited).
58. `ProtocolsforclaudeWORK\RECURRENCE_ENGINE_FULL_DOCUMENTATION.md`: what protective success makes invisible (as cited).
59. `ProtocolsforclaudeWORK\COUNTERWEIGHT_PROTOCOL_PORTABLE.md` (names only).
60. `ProtocolsforclaudeWORK\CONTROLLED_FIRE_Physics_Mathematics_Generative_Mode_v2.1.md` (names only).
61. `ProtocolsforclaudeWORK\CAGEWRIGHT_AI_v0.1.txt` (names only).
62. `ProtocolsforclaudeWORK\DO_NOT_REOPEN_LIST.md` (names only).
63. `ProtocolsforclaudeWORK\LIVING_FRONTIER_AND_REENTRY_CONDITIONS.md` (names only).
64. `ProtocolsforclaudeWORK\HOW_TO_CREATE_STATE_PACKETS_v2.md` (names only).
65-71. `Protocols2\`: SPARK, KERNEL, LOADOUT_CARD, GOAL_DRIFT_DETECTOR, MATH_DISCOVERY_HARNESS, CORPUS_TRIAGE_HARNESS, REFEREE_PROMPT_GRADE_C (names only).
72. `CROSS_POLLINATION_COMPENDIUM.md`: 44 ways to multiply ideas.
73. `CROSS_POLLINATION_NETWORK.md` (names only).
74. `PROTOCOL_LAYERS.md`: cold boot L0 and L1.
75. `PROTOCOL_SELF_STUDY.md`: the system measured by its own instruments.
76. `AI_OPERATING_PROTOCOLS_3(#).txt`: order 61, the Harvester.
77. `Protocolsforrunning - Copy\AI_OPERATING_PROTOCOLS_26.txt`: order 53, the Fire Drill (as cited).
78. `C:\SLOPOG\filesformerging\inspirationsunpursued\UNPURSUED_THREADS_MASTER5.md`: stable-ID registry of untaken threads.

**Methods here**
79. Bud, cross, clone, compost: `C:\Autotrade\brain\ideas\2026-10-27_how-ideas-reproduce.md`.
80. Sleep pass: `C:\Autotrade\brain\sleep.py`.
81. Prompt Colosseum: `C:\Autotrade\brain\ideas\2026-10-31_prompt-colosseum\`.
82. Quit test: `C:\Autotrade\brain\ideas\2026-10-31_axis-ledger.md`.
83. Fidelity tiers: `C:\Autotrade\mindpack\README.md`.
84. Nodules, blocks with no planned home: `C:\Autotrade\nodules\README.md`.
85. Then-to-now blocks: `C:\Autotrade\blocks\INFO_PACKET.md`.
86. Wire existing brakes, no new harness: `C:\Autotrade\reports\Self limiting meta harness design.md`.
87. Maestro borrowings, including short-to-long promotion and cost-budget consolidation operators: `C:\Autotrade\maestro_harvest_2026-10-23\ruflo.md`.
88. Compaction preamble rebuilt from stores: `C:\Autotrade\maestro_harvest_2026-10-23\k-dense-byok.md`.
89-93. `C:\Autotrade\skill-library\`: cross-breed, word-sex, prompt-genealogy, skill-maestro, effort-relief.

## 5. Existing memory skills, `C:\Autotrade\skill-library\`
144 of 1,727 descriptions match your words, but many are false hits such as the "-scientist" personas and `polars`. Grouped by act, plus some found by name:
- **Forget or rank:** memory-prune, stigmergy, note-rent, unused-note-census, orphan-notes, fact-expiry, stale-facts, apoptosis.
- **Consolidate:** sleep-time-memory, near-duplicate-note-finder, near-duplicate-passages, union-find, minhash, memory-tiers-map, law-versus-state-split, homeostasis.
- **Check truth:** contradiction-sweep, contradiction-pair-hunt, number-clash, map-truth, leitner-recheck, recency-bias-in-memory, memory-number-ban.
- **Recall:** brain-ask, transcript-grep, forgotten-ask-sweep, transcript-recall-test, post-compaction-reanchor, refuse-below-coverage, amnesia.
- **Capture and hand off:** session-ledger, open-steps-sweep, spore-handoff, handoff-board, session-undertaker, write-ahead-log.
- **Provenance:** rule-provenance, note-lineage-trace, lineage-ledger, lineage-from-commits, citogenesis-check, endosymbiosis, chain-fork-guard, content-store, merkle-tree.
- **Archive safety:** archive-before-delete, archive-without-bloat, additions-only-splice, consent-scope, retire-a-rule, skill-retire.
- **Meta-audit:** memory-single-point-failure, meta-turn-ratio-audit, detector-is-drift, memory-growth-curve, memory-event-aftershock, referee-packet-memory, load-cost-per-note, selftest-real-data.
- **Creative:** dream-recombination, dream-logic, immune-memory, attack-memory, egg-lay, sediment.

**Acts that look empty.** This is judged from description greps and names; I did not read every `SKILL.md`, so treat these as gaps to confirm.
- Reviving from an archive or restoring a persona. "revive" hits only skill-finder, and `seed-bank` is not in the library.
- Measuring what forgetting costs, such as the decision-flip test. The search returned no skills.
- Pricing write-only memory. The search returned no skills.
- Asking across the chains. `chain-query` exists only in `C:\Autotrade\skills-archive\`.
- Firing the reopen conditions in `settled.tsv`. The only "reopen" hit is session-undertaker.
- Waking dormant stores, such as the 0-byte `drift` and `capability` chains and `atlas\notes.jsonl`.
- Actually promoting or demoting between tiers. memory-tiers-map only checks placement, and the "promot" hits I saw were not memory skills.
- Tagging memory by Max's reward signals in `_lineage.md`.
- Filling fact gaps between stores, and partitioned or dreamlike recall (themes 27 and 30). dream-recombination is only a partial match.

**Before generating any skills:** `C:\Autotrade\brain\ideas\2026-11-01_protocol-skills\BRIEF.md` shows a batch of about 500 protocol skills already briefed, with a hostile referee and duplicate gates. I read only its first lines, so the new plan should reconcile with it.

## What couldn't be read, or wasn't
- **Not opened:** `C:\Users\Max\Private`, as you instructed. I also ran no Glob or recursive search on the root of `C:\Autotrade`, only named files and subfolders.
- **Heads or slices only:** most files, including `catalog.jsonl`, `Labelgroups.txt` and all chains.
- **Not unpacked:** every zip, including `C:\Autotrade\ideas\*.zip`, `brain\Planvibes\*.zip` and the memory-archive zips.
- **Listed only:** the 3,832 receipts, most of `reports\` and `research_notes\`, and `C:\SLOPOG\filesformerging` beyond the listed folders.
- **Grep problems:**
  - The first skill grep line was cut mid-output around `memory-gate`, so I re-read that one description.
  - One background grep timed out after 9 of 10 patterns, so the "anticipate" search never finished.
  - `saved prompts.txt:18` was too long to display in full, so I read only its first 500 characters.
- **Authorship:** some `plans\MAX_*` greps returned few memory lines, so sections 3 and 4 lean on brain and memory files. Where a quote was unclear about who said it, such as "never answer from memory", I left it out.
