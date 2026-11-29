# Plugin and repo sweep for the skills mission

**Path shorthand**
- `$P` = `C:\Users\Max\.claude\plugins\marketplaces\ruflo\plugins`
- `$R` = `C:\Users\Max\.claude\plugins\marketplaces\ruflo`
- `$O` = `C:\Users\Max\.claude\plugins\marketplaces\claude-plugins-official\plugins`
- `$C` = `C:\Users\Max\.claude\plugins\cache\ruflo`
- `$A` = `C:\SLOPGITREPOS_andOtherpeoplesFormats\scientific-agents-main\scientific-agents-main\scientific-agents`
- `$B` = `C:\SLOPGITREPOS_andOtherpeoplesFormats\second-brain-blank-folder\brain`
- `dir:x/y` = listing in `C:\Users\Max\.claude\plugins\plugin-directory-cache-v2.json`, repo github.com/x/y. **I read only its summary; the source is not on disk.**
- `cat:` = `C:\Users\Max\.claude\plugins\plugin-catalog-cache.json`. To stay under 90 lines, sections 3 and 4 hold four ideas per line.

## 1. Counts
| Location | SKILL.md | Commands | Agents | hooks.json | .mcp.json | Plugins |
|---|---|---|---|---|---|---|
| `synced\` | 2 | 0 | 0 | 0 | 0 | 1 (cowork-plugin-management) |
| `cache\` | 17 | 4 | 9 | 7 | 1 | 6 installed (7 version folders; ruflo-console has 0.49.2 and 0.49.3) |
| `marketplaces\` official | 33 | 33 | 39 | 7 | 14 | 54 folders |
| `marketplaces\` ruflo | 389 | 491 | 386 | 50 | 5 | 48 folders |
| `C:\SLOPGITREPOS_andOtherpeoplesFormats` | 504 | 0 | 503 | 1 | 0 | 503 scientific-agents + effort-optimizer source |
| **Total (with duplicates)** | **945** | **532** | **937** | **65** | **20** | **about 607 unique** |

- **Duplicates:** ruflo repeats skills across `.claude`, `.agents`, `v3` and `plugins\*\directory`, and `cache\` copies marketplace files.
- **`store\`:** 5 small settings files, no skills.
- **Repos:** benai-effort-optimizer, context-audit (1 skill), scientific-agents-main, second-brain-blank-folder (empty template), plus one PDF.
- **Not installed:** about 3,708 at most, by name matching: 3,605 directory listings, 62 catalog names not in the directory, and 41 of ruflo's 47 marketplace entries (5 installed, 1 already in the directory).
- **Catalog contents:** the 315-plugin catalog records 2,592 skills, 62 plugins with hooks and 160 with MCP. The directory cache records no components, and neither cache states a license (0 of 315 checked in the catalog).

## 2. Top 40 plugins (name | what | hooks; MCP | login | license)
"None stated" means none in the text I read. "Unverified" means the plugin is not on disk.
1. ruflo-rag-memory 0.3.7 | 2 skills, 2 commands, 1 agent; semantic recall | hooks; no .mcp.json, uses ruflo-core's | none stated | MIT
2. ruflo-agentdb 0.4.10 | 2/2/1; causal and hierarchical recall | hooks; none | none stated | MIT
3. ruflo-intelligence 0.4.5 | 3/2/1; retrieve-judge-distill-consolidate | hooks; none | none stated | MIT
4. ruflo-ruvector 0.3.7 | 4/1/1; embeddings, clustering | hooks; set up via npx | none stated | MIT
5. ruflo-rvf 0.3.7 | 2/1/1; portable memory, sessions | hooks; none | none stated | MIT
6. ruflo-knowledge-graph 0.3.6 | 2/1/1; entity extraction, traversal | hooks; none | none stated | MIT
7. ruflo-goals 0.4.5 | 5/1/4; deep research, dossiers, horizon tracking | hooks; none | none stated | MIT
8. ruflo-metaharness 0.2.6 | 13/1/1; scores and evolves harnesses | hooks; none | none stated; `--run` spends money | MIT
9. ruflo-daa 0.3.4 | 2/1/1; adaptive agents, cognitive patterns | hooks; none | none stated | MIT
10. ruflo-arena 0.2.6 | 0/1/0; strategy tournaments; needs `npm install` and build | hooks; none | none stated | MIT
11. ruflo-neural-trader 0.3.6 (installed) | 9/1/4; backtest, regime, risk | hooks; none in plugin | cloud backtest uses Managed Agents | MIT
12. ruflo-market-data 0.3.5 (installed) | 2/1/1; OHLCV ingest, patterns | hooks; none | none stated | MIT
13. ruflo-core 0.2.11 (installed) | 5/2/4; foundation, witness | hooks; local stdio MCP | none stated | MIT
14. ruflo-plugin-creator 0.4.3 | 3/1/1; scaffolds and validates plugins and mods | hooks; none | none stated | MIT
15. ruflo-ai-team 0.3.5 | 6/6/4; team memory with provenance | hooks; remote `team.ruv.io` | auth not checked | MIT
16. scientific-agents | 503 expert profiles (skill + agent each) | none; none | none stated | MIT (`LICENSE.md`)
17. skill-creator | 1 skill; authoring, evals, benchmarks | none; none | none | LICENSE file, not opened
18. claude-md-management | 1 skill, 1 command; session learnings into CLAUDE.md | none; none | none | LICENSE file, not opened
19. plugin-dev | 7/1/3; skill and hook development guides | none; none | none | LICENSE file, not opened
20. math-proof | 2 skills, 3 agents; ledgered proof rounds | none; none | none stated | LICENSE file, not opened
21. math-olympiad | 1 skill; fresh-context adversarial checking | none; none | none stated | LICENSE file, not opened
22. session-report | 1 skill; HTML usage report from transcripts | none; none | none | LICENSE file, not opened
23. hookify | 1/4/1; writes hook rules | hooks; none | none | LICENSE file, not opened
24. remember (`cat:`) | 1 skill, 1 command; compresses conversations | SessionStart, UserPromptSubmit, PostToolUse, SessionEnd; none | not stated | not stated
25. superpowers (`cat:`) | 15 skills incl. brainstorming, writing-skills | SessionStart; none | not stated | not stated
26. mattpocock-skills (`cat:`) | 27 skills incl. grill-me, handoff, retro | none; none | not stated | not stated
27. duckdb-skills (`cat:`) | 9 skills incl. read-memories | none; none | not stated | not stated
28. huggingface-skills (`cat:`) | 25 skills incl. hf-mem, papers | none; 1 MCP | likely HF account | not stated
29. exa (`cat:`) | 2 skills; search, deep research | none listed | not stated | not stated
30. llm-wiki-plugin (`dir:praneybehl/llm-wiki-plugin`) | wiki, local hybrid search, tested lessons | unverified | none stated | not stated
31. Engram (`dir:mattstvartak/engram`) | spreading activation, tier lifecycle | unverified | none stated | not stated
32. engram/SNARC (`dir:dp-web4/engram`) | salience-gated four-tier memory | unverified | none stated | not stated
33. learned-behavior (`dir:lisn0/learned-behavior`) | patterns distilled into rules | unverified | none stated | not stated
34. Continuity (`dir:vikcena01/ai-continuity-plugin`) | git-versioned decisions, rejected paths | unverified | none stated | not stated
35. recall (`dir:raiyanyahya/recall`) | local TF-IDF + TextRank memory | unverified | no API key | not stated
36. singularity-claude (`dir:shmayro/singularity-claude`) | creates, scores, repairs and hardens skills | unverified | none stated | not stated
37. research-superpowers (`dir:leiverkus/research-superpowers`) | idea-to-publication workflow | MCP-aware; unverified | none stated | not stated
38. thinking-partner (`dir:mattnowdev/thinking-partner`) | 150+ mental models | unverified | none stated | not stated
39. QuanterLab (`dir:quanterlab-ug/quanterlab-claude-plugin`) | backtests, walk-forwards, scans | unverified | **yes, QuanterLab account** | not stated
40. TradingCalc (`dir:skalinin909/tradingcalc-mcp`) | 90 deterministic trading-math tools | MCP per repo name; unverified | none stated | not stated

## 3. 60 memory and knowledge ideas
**Forgetting and revision**
- (1) **Evidence prune:** dedupe above cosine 0.92, drop only if 30+ days untouched and zero retrieval hits `$P\ruflo-rag-memory\commands\ruflo-memory.md` ¦ (2) **Smart decay:** auto-recall plus decay `dir:nickjazz/trapic-plugin` ¦ (3) **Tier lifecycle:** spreading activation, temporal inference `dir:mattstvartak/engram` ¦ (4) **SNARC gate:** score surprise, novelty, arousal, reward, conflict at capture `dir:dp-web4/engram`
- (5) **Forget on demand:** recall, update, forget in SQLite `dir:petrovicistefan/claude-code-plugins` (project-memory) ¦ (6) **Quarantine with expiry:** isolate flaky results until a date `dir:artjack/verdict` ¦ (7) **Forgetting guard:** consolidate every 10+ completions `$P\ruflo-intelligence\agents\intelligence-specialist.md` ¦ (8) **Never-delete archive:** finished things move, not vanish `$B\CLAUDE.md`
- (9) **Restorable cleanup:** archive stale notes outside the project `dir:enoevol81/enoevol-plugins` (cut-weight) ¦ (10) **Supersede audit:** find dangling refs and cycles, fail on cycles `$P\ruflo-adr\skills\adr-verify\SKILL.md` ¦ (11) **Deletion reconcile:** rebuild the index when a source is deleted `$P\ruflo-adr\skills\adr-reindex\SKILL.md` ¦ (12) **Rejected paths:** remember what must not change and what was refused `dir:vikcena01/ai-continuity-plugin`

**Truth and provenance**
- (13) **Self-policing memory:** ledger, anchors, integrity hooks `dir:rishabh-choudhry/anchor-memory` ¦ (14) **Cheapest layer:** put each fact in the cheapest layer that still works `dir:nicuk/claude-md-memory-architecture` ¦ (15) **Conflict tracking:** provenance, silent upkeep `dir:noreff/memory-agent` ¦ (16) **Contradiction detection:** flagged inside memory `dir:velixarai/velixar-claude-plugin`
- (17) **Approved-only memory:** per-team, with provenance `$P\ruflo-ai-team\skills\remember-team-context\SKILL.md` ¦ (18) **Evidence vs claims:** separate them at review `$P\ruflo-ai-team\skills\review-team-deliverables\SKILL.md` ¦ (19) **Three-part report:** facts, inference, uncertainty `$P\ruflo-ai-team\agents\researcher.md` ¦ (20) **Fallback honesty:** a score is not probability of truth; check before claiming a ranking ran `$P\ruflo-rag-memory\commands\recall.md`
- (21) **Exact quote recall:** quote, date, resume command `dir:kaboomadin/claude-recall` ¦ (22) **Checked citations:** plus compaction recovery `dir:bledden/claude-recall-plugin` ¦ (23) **Signed facts:** a token another agent verifies offline `dir:vortx-ai/emem` ¦ (24) **Fix witness:** signed record that fixes stayed fixed `$P\ruflo-core\skills\witness\SKILL.md`
- (25) **Stale-lesson drift:** flag explanations the code has outgrown `dir:paynekerz/alexandria` ¦ (26) **Doc drift:** detect docs drifting from code `$P\ruflo-docs\skills\doc-gen\SKILL.md` ¦ (27) **Demonstrated-knowledge ledger:** what you have shown you know `dir:kayashaolu/systemthinkinglab` (scaffold) ¦ (28) **Trajectory verdicts:** track, judge, distill experience `$R\.claude\skills\reasoningbank-agentdb\SKILL.md`

**Learning loops**
- (29) **Patterns to rules:** surface lessons before each task `dir:lisn0/learned-behavior` ¦ (30) **Instinct engine:** catch insight before it evaporates `dir:adelaidasofia/claude-patterns` ¦ (31) **Rollback lessons:** test skill changes, apply or undo `dir:praneybehl/llm-wiki-plugin` ¦ (32) **Memory usefulness score:** one dimension of a scorecard `$P\ruflo-metaharness\skills\harness-score\SKILL.md`
- (33) **Evolve memory policy:** sandbox variants, promote measured wins only `$P\ruflo-metaharness\skills\harness-evolve\SKILL.md` ¦ (34) **Project inheritance:** new projects start with older patterns `$P\ruflo-intelligence\skills\intelligence-transfer\SKILL.md` ¦ (35) **Self-learning injection:** a hook picks context `dir:nessos666/context-bench` ¦ (36) **Learned prompt weights:** five scored dimensions `dir:sunnypatneedi/claude-code-contextstellar`

**Context and continuity**
- (37) **Rule re-pin:** redo the last answer, pin the chat's rules `dir:chatquill/claude-forgot` ¦ (38) **Compact readiness:** stop at a clean stage, save a handoff `dir:bablobanov/compact-ready` ¦ (39) **Post-compaction re-injection:** restore decisions `dir:edo-ceder/session-recharge` ¦ (40) **Self-starting successor:** confirm it runs, pass exact approvals `dir:rurimpa/seat-handoff`
- (41) **Micro-compaction:** elide reads and thinking, keep structure `dir:ruihe774/cc-micro-compaction` ¦ (42) **Thin window:** trim big reads and logs, fresh start after cache expiry `dir:thinwindow/thinwindow` ¦ (43) **Per-prompt rule selection:** 222 rules across 30 domains `dir:fullymiddleaged/clawness` ¦ (44) **Settled-step notes:** a cut-off reply loses nothing `$O\math-proof\skills\solo\SKILL.md`
- (45) **Proved, refuted, open ledger:** kept by a judge `$O\math-proof\skills\siege\SKILL.md` ¦ (46) **Capped counter ledger:** 50 sessions, under 32 KB, no prompt text `$C\ruflo-mods\0.7.1\.claude-plugin\plugin.json` ¦ (47) **Guidance has no authority:** retrieved text cannot authorize tool calls (same file) ¦ (48) **Exit capture:** offer a memory update before `/exit` `dir:manueldelgado/manueldelgado-mods` (exit-memory-update)

**Structure and retrieval**
- (49) **Horizon drift:** track goals across sessions `$P\ruflo-goals\skills\horizon-track\SKILL.md` ¦ (50) **Empty start file:** it only points, holds nothing `$B\CLAUDE.md` ¦ (51) **Move map and log:** plan and record migrations `$B\_the-move\move-map.md` ¦ (52) **Hyperbolic memory:** depth as radius, text embedding as direction `$P\ruflo-ruvector\skills\vector-hyperbolic\SKILL.md`
- (53) **Causal recall:** causal graphs, hierarchical recall `$P\ruflo-agentdb\skills\agentdb-query\SKILL.md` ¦ (54) **Claim dossier:** provenance per claim, budget caps `$P\ruflo-goals\agents\dossier-investigator.md` ¦ (55) **Portable memory file:** cross-platform transfer `$P\ruflo-rvf\skills\rvf-manage\SKILL.md` ¦ (56) **Drift-tolerant replay:** embeddings recover from page changes `$P\ruflo-browser\skills\browser-replay\SKILL.md`
- (57) **Graceful degrade:** SQLite FTS5 when ChromaDB and Ollama are missing `dir:michaeladamgroberman/gr0m_mem` ¦ (58) **No-model condensing:** TF-IDF + TextRank `dir:raiyanyahya/recall` ¦ (59) **Retrieval failure checklist:** LLM-judge circularity, single-vector limits `$A\information-retrieval-scientist\plugin.json` ¦ (60) **Knowledge failure checklist:** hallucinated axioms, open vs closed-world mixing `$A\knowledge-representation-researcher\plugin.json`

## 4. 30 creativity and thinking ideas
- (1) **Keep the contradiction:** take the mechanism it yields `dir:pr1m4lc0d3/janus` ¦ (2) **Kill shot:** ranked attacks with under-an-hour checks, a probability you are wrong `dir:hadicancatak-coder/devils-advocate` ¦ (3) **Steelman the rejected option:** plus a premortem `dir:ajribeiro/naysayer` ¦ (4) **World Model Mapper:** find process gaps before building `dir:jjohnston70/think-before-you-build`
- (5) **Rebuild from scratch:** assumptions, truths, leverage move `dir:adelaidasofia/claude-deconstruct` ¦ (6) **Orientation detection:** across 150+ models `dir:mattnowdev/thinking-partner` ¦ (7) **Reasoning as graph:** typed nodes you correct one by one `dir:jovesun-lab/arcgram` ¦ (8) **Four mode playbooks:** Deep, Drama, War, Kaizen with expert triads `dir:giggsoinc/andie`
- (9) **Route by judgment:** closed, bounded or evolving `dir:harish-here/maddog` ¦ (10) **STORM:** multi-perspective, cited articles `dir:cooltheworld/stanford-oval-storm-skills` ¦ (11) **16 personality debaters:** debate, vote, write `dir:yukurash/16minds-plugin` ¦ (12) **Cross-model courtroom:** Claude proposes, Codex cross-examines `dir:justinedavemagnaye/the-courtroom`
- (13) **30 Bayesian criteria:** scored from the recipient's view `dir:novanoticia/bayesian-compose-plugin` ¦ (14) **Notes, never drafts:** critic only `dir:tessera1985/writers-room` ¦ (15) **Draw out, don't answer:** `dir:mabu-of-sapporo/the-life-edit` ¦ (16) **Whole first, then deeper:** `dir:datamino/tafheem`
- (17) **Card spreads as reflection:** my reading of a tarot plugin `dir:gokimedia/claude-skill-tarot` ¦ (18) **Outside view first:** verdict first, one next action last `dir:dtiger1889-ops/mackforge-skills` (mackforge-outside) ¦ (19) **Scored council:** cross-examination, consensus checks `dir:fusion-software-ltd/decision-council` ¦ (20) **Strategy tournaments:** evolve and co-evolve winners `$P\ruflo-arena\commands\arena.md`
- (21) **Cognitive patterns as assets:** define and manage them `$P\ruflo-daa\skills\cognitive-pattern\SKILL.md` ¦ (22) **Per-finding verifier:** each finding gets its own adversary `$P\ruflo-agent\agents\
ested-reviewer.md` ¦ (23) **Permission not to bluff:** "no confident solution" `$O\math-olympiad\skills\math-olympiad\SKILL.md` ¦ (24) **Counterfactual baselines:** is the choice earning its keep? `$P\ruflo-cost-tracker\skills\cost-counterfactual\SKILL.md`
- (25) **Goal-oriented planning:** preconditions, replanning `$P\ruflo-goals\skills\goal-plan\SKILL.md` ¦ (26) **Playground:** explore by controls, copy out a prompt `$O\playground\skills\playground\SKILL.md` ¦ (27) **Failure modes as first-class:** the template behind all 503 profiles; here strong inference `$A\cognitive-scientist\skills\cognitive-scientist\SKILL.md` ¦ (28) **Surrogate tests:** reject false patterns, useful for trading `$A\
onlinear-dynamics-chaos-scientist\skills\
onlinear-dynamics-chaos-scientist\SKILL.md`
- (29) **Grill-me and wait-what:** skill names only, content unread `cat:` mattpocock-skills ¦ (30) **Anti-template direction:** avoid defaults on purpose `$O\frontend-design\skills\frontend-design\SKILL.md`

## 5. Risky or heavy for a 3.9 GB PC
I did not measure RAM use; these are inferences from the files.
- **Already installed:** ruflo-core advertises 300+ MCP tools and runs node hooks on Bash and Write/Edit calls. Its launcher can fall back to unpinned `npx -y @claude-flow/cli@latest`, and its hook shim always exits 0, so failures stay silent (`$C\ruflo-core\0.2.11\scripts\mcp-launch.cjs`, `hooks\hooks.json`).
- **Local ML:** ruflo-neural-trader (neural training, native backtesting, 112+ MCP tools), ruflo-ruvector (ONNX, 103 MCP tools), ruflo-rag-memory's memory-bridge (ONNX), ruflo-ruvllm, and searching-apple-notes (local embeddings).
- **Docker or browsers:** Memex (`dir:shvmvrshny/memex`, Go service + Qdrant in Docker), official terraform (Docker), playwright (browser, `@latest`), and ruflo-browser (also stores cookie handles).
- **Runaway agents:** math-proof siege (hours, possibly 100+ sub-agent runs), ruflo-agent nested spawns (depth 5), ruflo-swarm, ruflo-loop-workers, and ruflo-metaharness evolve.
- **Supply chain:** serena (`uvx --from git+...`, unpinned), firebase (`npx -y ...@latest`), ruflo-intelligence's IPFS pattern marketplace (a memory-poisoning route), and ruflo-agent's WASM gallery.
- **Data leaving the PC:** cloud memory such as Vertiso (OAuth), Kemory, Velixar and deeplake-hivemind; remote MCP in ruflo-ai-team and ruflo-x-gateway; inbound channels discord, telegram and imessage.
- **Context cost (always-on tokens, Sonnet):** posthog 20,211; scandit-sdk 10,701; twilio 5,798. Hooks that act on every prompt or tool use (Clawness, contextstellar) also add overhead.
- **Review status:** 3,163 of 3,605 directory listings record no reviewer (350 partner, 92 Anthropic).

## Could not read, and data warnings
- **PDF unread:** `C:\SLOPGITREPOS_andOtherpeoplesFormats\The Claude Code Context Cleanup Guide.pdf`, because `pdftoppm` is missing.
- **Source not on disk:** almost all catalog plugins, so hooks, MCP, login and license for them are unverified.
- **Partial or skipped:** some frontmatter lines were omitted as too long, `.trash\` and `data\` were not swept, and per-folder ruflo sizes timed out (`marketplaces\` totals 248 MB). I stayed out of `C:\Users\Max\Private`, ran nothing from these folders and wrote no plan file.
- **Stale catalog:** `plugin-catalog-cache.json` was generated 2026-10-21; the directory cache is from 2026-11-01.
- **Mislabeled skill:** `$R\.claude\skills\skill-builder\SKILL.md` describes generating React components, not building skills.
- **Unverified claims:** ruflo's "150x-12,500x" speedups are the plugin's own and I did not test them.
