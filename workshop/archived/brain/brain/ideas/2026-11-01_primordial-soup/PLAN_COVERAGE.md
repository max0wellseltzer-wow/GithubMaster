# PLAN_COVERAGE (audit draft, 2026-11-01)

Written here, not to `brain\ideas\2026-11-01_primordial-soup\PLAN_COVERAGE.md`, because plan mode allowed only this path (coordinator redirected). Copy it to the target path when allowed. Nothing else was edited; no reactor run. All report text was treated as data.

Read in full: the plan (304 lines), `REACTOR_REGISTER.md` (518 lines), all 16 reports.

## Method and caveats
- Item = one numbered or named entry in a report (a reactor, lens card, mechanism, idea, fascination, warning, trap, unreached area). Big families are counted per member.
- Columns: In plan = named or clearly described in the plan text. In register = has a row or is named inside a row (including family rows that list members by name). These two overlap. Family-only = named in neither, but the plan and/or register refer to the family and the report holds the members in full. Missing = in neither, and not covered by a family reference.
- Items = (plan or register) + family-only + missing.
- Counts of plan and register matches are my matching by name; treat "approx" as plus or minus a few. Missing counts were checked item by item.

## 1. Summary table (one row per report)

| Report | Items | In plan | In register | Family-only | Missing |
|---|---|---|---|---|---|
| autotrade_ideas | 51 | 41 | 40 | 0 | 9 |
| autotrade_machines | 29 | 27 | 28 | 1 | 0 |
| creativity_lenses | 129 | approx 48 | 120 | 0 | 9 |
| cross_pollination | 120 | approx 25 | approx 52 | 61 | 2 |
| folders | 304 | approx 128 | approx 169 | 111 | 4 |
| internet | 65 | 53 | 52 | 0 | 3 |
| laptopwork | 42 | 36 | 33 | 0 | 2 |
| library_gaps | 76 | 6 | 1 | 62 | 8 |
| memory_science | 94 | 7 | 85 | 6 | 3 |
| meta_symbol | 33 | 28 | 27 | 0 | 3 |
| orders | 86 | 64 | 73 | 0 | 7 |
| phonelegacy | 42 | 27 | 27 | 0 | 10 |
| plugins | 171 | approx 32 | approx 33 | 94 | 31 |
| public_skills | 84 | approx 15 | approx 32 | 17 | 26 |
| repos | 16 | 8 | 13 | 0 | 3 |
| slopprotocols_slopog | 32 | 30 | 32 | 0 | 0 |
| TOTAL | 1,383 | | | 352 | 120 |

(Items per row: autotrade_ideas = 29 reactors + 10 notions + 12 fascinations. machines = 25 reactors + bus, receipt, nightly, doctor. creativity_lenses = 15 evidence findings + 100 cards + 11 metrics a-k + 2 mitigations + Spark Effect claim. cross_pollination = 44 ways + 17 dial groups + 8 presets + 44-profile set + 10 crossing forms + EXP script + 25 operations + 10 "stopped me" + 4 cracks. folders = 127 memory objects + 62 wishes + 93 lenses + 9 skill groups + 9 empty acts + 4 mismatches. internet = 50 reactors + 15 fascinations. laptopwork = 30 + 12. library_gaps = cluster map + 60 jobs + 4 overgrown bullets + 5 kill-log parts + 6 forgetting findings. memory_science = 79 mechanisms + 7 cross-cutting + 3 weak areas + 4 source conflicts + vendor-claims warning. meta_symbol = 25 reactors + 8 fascinations. orders = 32 orders + 30 reactors + 4 read-not-generators + 12 fascinations + 6 missing engines + main finding + measurement gap. phonelegacy = 25 reactors + 10 fascinations + 6 Grok-habit bullets + letters. plugins = 40 plugins + 33 risky entries + 8 data warnings + 90 ideas. public_skills = 19 collections + 40 ideas + 8 guidance bullets + 11 evidence bullets + 6 cannot-verify. repos = 15 reactors + verdict. slop = 28 reactors + 4 traps.)

Total corrected: the sum of the Items column is 1,383, not 1,374 (arithmetic in my notes was off by 9; use the column).

## 2. MISSING: should be added

Destination key: PLAN = plan section; REG = register group (1 SENSE ... 9 META) or a new appendix. The register has no "Fascinations" appendix; the 23 fascination lines below would fit one.

### autotrade_ideas (9, all fascinations; new REG appendix "Fascinations", or PLAN "What the mine warned")
- F1 "neutrality of the protections with respect to the gap is false" (STATE_PACKET_RECURRENCE_ENGINE.md): a system recorded its safeguards may cost it ability and refused to lower them. Sits with PLAN "Rigor may cost generation".
- F3 "A fingerprint names the recipe, not the dish" (plans\beyond_the_plan_2026-10-13\METAPHYSICS.md): identity gap of a blend's "career".
- F4 "A prompt that lives only in chat is a mood" (tv_core\modgen.py).
- F5 "the only food is beating the null" (null_survival_swarm.py): selection and falsification as one number. Related to REG K12.
- F6 "'Max learns' occurs 0 times" (NEGATIVE_SPACE.md): the 107 holes left for Max outline a decider, not a person. PLAN has the joy/tired list but not this.
- F7 "A tie hides a mutant" (INSPIRATION_PACKET_2026-10-12.md).
- F8 "a thing that cannot be finished cannot be given" (PHILOSOPHY.md).
- F9 "every look at the plan in this session changed it" (METAPHYSICS.md): observatory with no passive lens.
- F10 "A rule whose event is forgotten becomes superstition" (METAPHYSICS.md): rules as scars with dates, revivable.

### creativity_lenses (9; PLAN "Weak spots" / "Judges are optimistic", REG SN65 or SD24 safety)
- Evidence 3: originality variance model 40.9%, prompt 36.4%, model x prompt 12.1%, resampling 10.6% (12 models, 10 prompts); vary model and prompt before adding samples; 50+ samples per cell.
- Evidence 5: "genius" and demographic personas did not reliably raise DAT scores (9,198 humans, 215,542 LLM observations); write lenses as operational questions, judge the set.
- Evidence 6: personas gave no accuracy gain on 2,410 factual questions; keep factual steps lens-free.
- Evidence 11: negative prompting and temperature failed to fix story homogeneity across 10 LLMs (abstract only).
- Evidence 12: temperature is a weak knob; far-pushed gives nonsense.
- Evidence 15: every simulated pool stayed below every human pool; AI Scientist misjudged known ideas as novel by keyword search; claim "diverse relative to baseline" only; check novelty by embedding plus LLM against the existing skills. (PLAN has "nothing called new without a recorded search" but not this finding.)
- Metric (k): fluency and flexibility are weak measures for LLMs. Mitigation not in plan or register: pair every novelty score with Ritchie's typicality and quality.
- Spark Effect +4.76 gain: vendor white paper, confounded with multi-agent set-up (listed as "claims only"; REG TR39 has the other claims-only methods but not this one).

### cross_pollination (2; REG group 3 TRANSFORM or 9 META, PLAN "Beyond cross-pollination")
- Operation 18 [N] Method birth: B06 mutates methods and G16 adds new ones, but no file defines a new kind.
- Operation 23 [X] Per-method truth rate: survival rate by method from provenance plus deciders (G07, P04, Q06). (PLAN's lineage yield-by-method is related but not named as an operation.)

### folders (4)
- Existing memory-skill group "Check truth": contradiction-sweep, contradiction-pair-hunt, number-clash, map-truth, leitner-recheck, recency-bias-in-memory, memory-number-ban. REG has the other 8 groups (RF3, RF4, OR23, RM6, RM7, RG2, MT24); this one has no row. PLAN names only `map-truth`. Belongs in REG group 4 KILL.
- Mismatch: the consolidating-memory note says 158 files in the memory archive; top level shows 2 folders and 2 zips (contents not counted).
- Mismatch: that note says 14 retired skills; `skills_archive` shows 10 top-level entries.
- Mismatch: `hook_ledger` is named in the token board but no file was found.

### internet (3 fascinations; REG appendix)
- F9 The Mishnah disputes why dissents are kept, and the dispute keeps a dissent; attribution reverses in the Tosefta (relates to REG RM22, not stated there).
- F14 Wolfram's search found the axiom, someone else supplied the proof: finding and understanding come apart (REG SD44 has the search, not this point).
- F15 Rosen's limit meets Fontana's soup: closure expressed in lambda calculus, the medium of AlChemy; the link is the reporter's own.

### laptopwork (2 fascinations)
- F7 "a spark without a thread ID is a filing failure, not a mood" (COMPLETE_ALL_part18.md near line 265). Same quote as orders F3.
- F11 "CORPUS VERDICT: new-physics discoveries = ZERO" (Claude8\files (12)\constitution_v2.md line 48): the program wrote this of itself at section 201, then continued with Marks XII-XIV.

### library_gaps (8)
- The 25-cluster map of the 1,727 skills (personas 503 measured; pov lenses ~165, 163 name pov-core; nature-metaphor ~105; quant ~70; etc.), with about 55 unplaced. REG/PLAN have no row. Belongs in PLAN "Context" or a REG appendix of library inventory.
- Overgrown: personas are 503 of 1,727 (29%) on one template with near twins (aerospace/aeronautical/astronautical engineer); 163 lenses name pov-core. PLAN mentions only the 18 personas.
- Kill-log "not job verdicts": 27 rows are "same name twice", 10 failed only the 25-word step minimum (branch-memory-landed and screener-order-matters worth redoing; note-path-validity and orphan-file-census duplicate map-truth and orphan-notes). PLAN's "false kills / 231 kills" does not separate these. Belongs in PLAN step 0.
- Forgetting findings 2-6 (PLAN and REG cover only finding 1 via the flip test): task lists leak (a reader found 16 missing items, 52-67, and later lists conflict, item 44 open in 946c83a1, closed by a18b5c5f); wrong claims persist ("Haiku and Fable failed honesty" was a broken verifier; "settings says sonnet" out of date; one session ran to 215k past its handoff advice); costs (re-reads about 610k tokens, at most 1% of spend; re-writes after a gap 5.3% of spend, cause open; re-learning 10.5k tokens, $0.09; handoff figure +11% against simulation, 3-5% against the real bill; AFTER COMPACTION hook 21,459 tokens in 63 fires); delivery failed once (`/handoff` cleared a different tab, `copy_handoff.ps1` cannot name a tab, not fixed); context on rent, not forgetting (auto-compact off, usage atlas).
- Partial only: BRIEF.md "1,210 of 1,270 skills untouched in 30 days" is not in the plan (plan has 18 of 45 and the stale ~1,220).

### memory_science (3 source conflicts; REG RM29/RG22 safety columns)
- LoCoMo conversation length: abstract says about 9K tokens, Zep's blog says 16-26K.
- Jay re-caching: secondary summaries disagree on what cues it.
- Karst field-study count: press says 26 or 28.

### meta_symbol (3 fascinations)
- F4 "errors move to wherever the checking isn't" (contraction_framework_new_mathematics.md:2836): predicts where to aim the next audit.
- F6 "self anihilation for perfect ascended restriction" (Max's notes line 18): restriction as the thing that creates. (Max's text, read only.)
- F8 "the single-point disease, demonstrated live by the rule built to cure it" (same file :2352).

### orders (7)
- Fascinations: F3 (spark without thread ID, duplicate of laptopwork F7); F5 "A tidy structure over ungated claims is still ungated" (PROTOCOL_SOURCE_108-109 :37; the report says it describes itself); F9 "the two largest ancestors were refused outright by one model family's safeguards" (KERNEL :146; loadability as selection pressure); F12 "One strategy, two costs: zero and everything" (CP_RUN.md:33; free vs priced linearisations).
- Missing engines never found and not in plan or register: `one_file.py`, `regen_handoff.py`, `GATE_HELPER`. (cp_network.py, cp_gate.py, IGNORED_FASCINATIONS are in REG.)

### phonelegacy (10)
- Fascinations: F5 "a CONSTANT (not decaying) self-correction rate" (UNPURSUED_THREADS_MASTER_ADDITIONS6.md; errata about once per 9.3 sections); F6 "It was not the deficit; it was the answer, mislabeled" (LOCKED_CARRIER_RESULT.md; 3pi/8 filed as shortfall five gates early); F7 "Identities do not update with data. The file is sealed." (death_certificate_final.md; x135 verdict withdrawn then restored); F8 "THE 'HUNDREDS' HYPOTHESIS IS REFUTED BY MEASUREMENT" (212 raw down to 4 uncovered).
- How Grok's habits differ (5 of 6 bullets): no code in Grok1/Grok 3/Grok 4; small theorem-titled files plus corrected_/reconciled_/recomputed_/honest_status files; corrections left mid-equation (Seven_Concepts_Around_the_Critical_Amplitude.md); asked for 77 concepts it built a generator making more; Claude lineage's audit of Grok (contraction_framework_math_supplement.md section 11al, sign errors in G12). Only the "governing prompt" bullet is in REG MT17.
- Letters (themes only): careful outreach to specialists, reproducible scripts as gifts, novelty claims held down, final send decision reserved for the author; nothing sent as of the manifest (`SEND_MANIFEST.md`).

### plugins (31)
- Top-40 plugins in neither plan nor register: ruflo-goals 0.4.5 (5 skills, deep research, dossiers, horizon tracking); ruflo-daa 0.3.4 (adaptive agents, cognitive patterns); ruflo-arena 0.2.6 (strategy tournaments, needs npm install and build); ruflo-market-data 0.3.5 (installed); ruflo-plugin-creator 0.4.3; hookify (writes hook rules, has hooks); huggingface-skills (25 skills, 1 MCP, likely HF account); exa (search, deep research); QuanterLab (backtests, requires a QuanterLab account); TradingCalc (90 trading-math tools, MCP per repo name). Destination: PLAN "Installs" (enable / fetch / not enabling lists) or a REG plugin row.
- Plugins flagged risky and not named in plan or register (REG RM36 safety mentions only generic ruflo hooks/ONNX/remote MCP/IPFS): ruflo-ruvllm and searching-apple-notes (local ML); ruflo-browser (stores cookie handles); ruflo-agent (nested spawns depth 5; WASM gallery); ruflo-swarm; ruflo-loop-workers; serena (unpinned `uvx --from git+...`); firebase (`npx -y ...@latest`); ruflo-x-gateway (remote MCP); inbound channels discord, telegram, imessage; posthog (20,211 always-on tokens), scandit-sdk (10,701), twilio (5,798); hook-heavy Clawness and contextstellar. Destination: PLAN "Not enabling, and why".
- Data warnings: `plugin-catalog-cache.json` is stale (generated 2026-10-21, directory cache 2026-11-01); `ruflo\.claude\skills\skill-builder\SKILL.md` is mislabeled (describes generating React components); the 315-plugin catalog records 2,592 skills, 62 plugins with hooks, 160 with MCP, and 0 of 315 state a license.

### public_skills (26)
- 13 collections not named by plan or register: anthropics/skills (186k stars, mixed licenses; document skills source-available); ComposioHQ/awesome-claude-skills; travisvn/awesome-claude-skills (license unverified); VoltAgent/awesome-agent-skills; davila7/claude-code-templates; MCP directories Glama, PulseMCP, Smithery, official registry; PatrickJS/awesome-cursorrules (CC0); openai/openai-cookbook (MIT); LangChain Hub (no prompt license, reference only); NeoLabHQ context-engineering-kit (GPL-3.0, reimplement not copy). Destination: PLAN "Installs" clone list, with license verdicts. (Plan names Fabric, obra/superpowers, wshobson/agents, K-Dense, Agent-Skills-for-Context-Engineering, Trail of Bits.)
- 7 Anthropic-guidance bullets (PLAN has only "keep the library unlisted"): description at most 1,024 chars, third person; name at most 64 chars, no "anthropic"/"claude"; Claude Code listing capped at 1,536 chars (description + when_to_use), budget 1% of context window; overflow drops descriptions of least-invoked first, controls `skillListingBudgetFraction`, `SLASH_COMMAND_TOOL_CHAR_BUDGET`, `skillOverrides`; loading cost about 100 tokens per skill, under 5k when triggered, after compaction first 5,000 tokens each within 25,000 combined; API allows 20 skills per request, no stated Claude Code maximum; body under 500 lines, references one level deep; evals before writing with no-skill baseline and at least 3 scenarios; tensions ("pushy" descriptions vs precision; "without context penalty" vs per-turn listing cost). Destination: PLAN "Stop rules and limits" or "Weak spots".
- 6 evidence bullets (PLAN carries only the conclusions): SkillsBench 33.9% to 50.5% (focused skills, at most 3 modules); 34,198-skill study (55.4% force-loaded, 43.5% with distractors, 38.4% curated removed, 35.4% none; Claude loaded a skill in only 16% of runs); task-specific refinement 40.1% to 48.2%; Vercel and Spence triggering data (skill never invoked in 56%; forced-eval 100%); supply quality (66.8% of 137,470 skills in clone pairs; over 99% have a smell; Snyk 36.82% of 3,984 flawed, 76 malicious payloads); claims without data (gotchas "highest-signal", K-Dense 250,000+ self-reported). Destination: PLAN "Weak spots the research exposed".
- Unconfirmed secondary figures the report left out (RAG-MCP 13.62% to 43.13%; Berkeley leaderboard 43% to 2%; 26.1% vulnerability; SkillCenter 11.5% near-duplicates) are not recorded in the register's "Not yet read" paragraph.

### repos (3; REG group 6 ORGANIZE / SD33 safety)
- Profile request form (`.github\ISSUE_TEMPLATE\new-profile.yml`): profession, work mode, specifics, sources; an intake form for new skill requests.
- Blank-brain skeleton (`second-brain-blank-folder\brain\CLAUDE.md`): pointer-only root, one file per idea, decision log, move map; a project scaffold generator (7 one-line stubs). (Only plugin idea 50-51 echo it.)
- Verdict: no dedicated ideation method (TRIZ, morphological analysis) in the repos; those grep hits were false ("matrix", biological "morphological").

### autotrade_machines, slopprotocols_slopog, laptopwork reactors, orders reactors
No missing reactors found; every reactor in those reports has a register row. Exception recorded under "In plan, no register row" below (Seventeen Operators).

## 3. Covered only by family reference

Here the report holds the members in full and the plan and/or register refer to the family.

- folders memory objects: 127 numbered; plan says "120+ memory objects with paths" and names about 30; register says memory objects are inputs, not reactors, and names about 38 inside rows. 72 have no mention (e.g. progress.txt set, tests.json set, forward.chain, snapshots.chain, ACTIONS companions MANIFEST/FAILURES/RUN_LOG, library fetched.tsv/fetch.log/pg_catalog, `RESTART_*`, `capsules`, receipts, `history.jsonl`, `mods-data`, `projects\`).
- folders Max's wishes and notions: plan reactor 8 / register SD36 refer to "62 notions"; 23 of the 62 are not individually named anywhere (items 1-4, 9-23, 25, 26, 35, 36).
- folders lens group "16 code types" (keelwright, quind, spatch, whetstone, assayer, crace, ferryman, intact, loomwright, marvey, nightwatch, pruner, rootmend, splicer, trapsetter, wardsmith): plan gives the count; register has no row; names are only in folders.md.
- cross_pollination: 38 of the 44 ways (the register names 06, 07, 10, 32, 41, 44); the 17 dial groups A-R (counts and members in the report; plan and register give only "247 dials, 8 presets, 44 method profiles"); 5 of 8 presets (Rigor-Max, Paper-Prep, Speedrun, Recipient, Teaching; plan names Wild-Safari, Deep-Drill, Specimen-Hunt); operation 6 Preregistration.
- library_gaps: the 60 empty jobs (M1-M25, G1-G20, A1-A15), register SN49-SN51 gives a sample; plus the kill-log lists of 20 true duplicates and 8 wrong-target duplicates.
- plugins: the 60 memory ideas and 30 creativity ideas (90), plan reactor 29 / register SD49, RF19, K64, OR38, RM38 name about 35; and the 4 cloud-memory plugins (Vertiso, Kemory, Velixar, deeplake-hivemind) covered by the plan's generic "cloud memory".
- public_skills: 17 of the 40 collection ideas (register names 23 across RF20, RM37, K64).
- memory_science: 6 of the 79 mechanisms have no name in the register: expanding vs equal schedules, limits of provenance rules, long-duration oral record (Nunn and Reid), odometer needs compass, event-sourcing snapshots, replay gateways.
- machines: `tools\doctor.py` (a non-reactor; empty job A10 covers it).
- creativity_lenses: the 100 lens cards are named inside 13 register rows by number range (SN57, SN61-SN64, TR39, TR40, SD25, SD26, OR22, MT38, RG23, RM22) and the plan refers to "100 web lens cards" and names about 37 by group. Counted as covered, not family-only.
- internet's 50 reactors: all 50 have a register row; the plan names 43 (not named: xenobot, symbiogenesis merge, rising sea, Lem, Dreyfus frame regress, strange loop, AI Scientist).

## 4. In plan, but no register row (plan says "every reactor there has a register row")

- Seventeen Operators (Mergeddocuments\Merged8-27-26\merged (4.txt line 6367; laptopwork #18): used for the 8:5:4 ratio, no row.
- Reactor 38, "explorer": has a row (SN45) but the plan's numbered list stops at 37; its definition sits only in the Register paragraph.
- "Connections" (graph as an ingredient, "what would this connect?"), "Discoveries about everything else" shelf, and "new-kind test" (cross op 24) have no register row.
- 16 code types (above); Python tools list (sympy, mpmath, networkx, rapidfuzz, duckdb, bm25s, model2vec, youtube-transcript-api); the six clone repos; "Independence first" as a rule.

## 5. Plan statements that disagree with the reports or with each other

1. Status vs items. Status: "Nothing here has started" and "waiting for Max's plain yes"; but items 1, 3, 4 say "Done", item 5 says "344 made, 427 parents; finished in step 0", while "Order of work" step 0 says "Finish the 500+ first" as still to do. Also Status says the 344 are done in commit 8c386494, while "Coverage check" lists "commit the 344 skills and the `ai-address-scan` fix" as "Still open"; register SD13 says "NOT COMMITTED" and MT3 `pk.py` "uncommitted".
2. "The 14 reactors" heading, but the numbered reactors run 1-37 (15-26 "final dozen", 27-37 "closing gaps") and 38 appears only in the Register paragraph. "405 reactors" counts family rows: one row can hold many (SN62 holds 36 lens cards, SN49-51 hold 60 jobs, RM26-29 hold ~55 mechanisms).
3. "7,000": "Reused from the session: ... 7,000 as target" and "Keep the library unlisted (7,000 listed would exceed any window)" vs the 10,000 target in item 6, "Context" and "Stop rules". The reports' arithmetic is for 7,000 (7,000 x 100 tokens = about 700k); at 10,000 that is about 1M.
4. "gathered and verified by six research sweeps" vs 16 reports saved; the reports say they ran nothing, most facts rest on abstracts or summaries, and many items are inference (register: SH 82, CL 257, IN 66). "Verified" overstates.
5. "Max's 62 memory wishes and notions": folders.md section 3 has 26 items attributed to Max (1-26, not checked against transcripts), 10 paraphrased themes from his notes (27-36), 25 session ideas written at his request [C] (37-61), and 1 open question (62). Only about 36 are Max's.
6. "90 sourced memory mechanisms": memory_science lists 79 (14 + 10 + 13 + 12 + 15 + 15) plus 7 cross-cutting ideas = 86. The register's own counts differ from the report: RM27 says 14 oral/sacred (report 13), RM28 says 13 computing (report 15).
7. "130 ideas from the plugin sweep and 40 from public collections": plugins.md has 60 + 30 = 90 ideas; 90 + 40 = 130 total.
8. "123 plugins on disk": no report states 123. plugins.md: ruflo 48 folders, official marketplace 54, cache 6 installed, synced 1, plus 503 scientific-agents; "about 607 unique" (the Installs section uses 607).
9. Plugin state. Plan: "no plugin enabled" and ruflo-core, -neural-trader, -ruvector, -mods, -console "not enabling". plugins.md: ruflo-core, ruflo-neural-trader, ruflo-market-data are already installed (cache lists 6 installed), with node hooks on Bash and Write/Edit and a silent-failure shim. The plan never says to disable them.
10. "Enable (on disk or official, no hooks or servers, 13)": six of the thirteen (research-integrity, coding-skills, agentic-sdlc, coding-standards, design-superpowers, qdrant) are not in plugins.md, so "no hooks or servers" is unverified from the reports. The official marketplace has 7 hooks.json and 14 .mcp.json across 54 folders. License files for skill-creator, claude-md-management, plugin-dev, math-proof, math-olympiad, session-report were "not opened".
11. Register description: plan says the register lists "source path, status, candidates, keep rate and last wave"; the register columns are id, name, source, status, evid, births/decides, light/heavy, safety (no candidates, keep rate, last wave).
12. "The sweeps' full reports are saved beside it": they are in `brain\library\memory-vein\reports\`, not beside the register. `PLAN_COVERAGE.md` "beside the register ... is checked each wave" does not exist yet.
13. "Exaptation (from memory, no source found in this search)": internet.md row 11 gives a source (arxiv 2412.19662, labelled claimed). "Adjacent possible" has no row in internet.md, so that one agrees.
14. Plan items with no support in any report: reactors 15 (Darwin Godel Machine), 16 (Hyperagents), 17 (open-endedness reviews), 18 (shifts in individuality, only echoed by internet #9), 19 (cultural evolution), 24 (humanities account of play). They came from elsewhere; the register keeps them from the plan.
15. Negative space quote: plan lists "joy, tired, friend, love, wonder"; autotrade_ideas F2 lists "joy, boring, tired, sleep, friend, love, wonder".
16. "231 kills" (plan, "to recirculate"): the log has 231 rows but 217 distinct names; 174 come from the metaphor gate, about 40 are wrong-target false kills, 28 are true duplicates (20 right target, 8 wrong target named), 27 are "same name twice", 10 failed only the 25-word minimum. Recirculating all 231 would revive correctly killed duplicates.
17. Findability stop rule "below 18 of 45": library_gaps/BRIEF says the finder's present top-8 is already 18 of 45, so the rule triggers at today's value.
18. "Doubled" beyond-cross-pollination: plan item 15 and the "Doubled" section treat it as done; cross_pollination.md says it kept to the 25 operations and Max would need to ask for 50. The plan's "Doubled" section draws on other sources, not the 25 operations (two of which, 18 and 23, are absent).
19. Register vs reports (the register is part of the plan): K64 says plugin ideas "12-28" (report numbers truth/provenance as 13-28); SN58 and SN63 repeat the same lens cards (59-61, 63-64, 69, 83-84); RM27 and RM28 counts as above.
