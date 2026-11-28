type: brief (instructions for another session)
status: written 2026-11-24 by the first cloud session (012R3Cnc); Max answered its eight questions the same day ("Max's answers", at the end)

# Brief: write hundreds of new stackables for GithubMaster

You are a new session. This page is your whole assignment. Read it once, then the four pages it names under
"Read first". Do not start from memory of what a "stackable" might be: this repo defines it.

## The aim, in Max's words (2026-11-24)

"I want usage consumption cut to the bone with minimal effect to claude quality. Or at least well struck
bargains of quality drops."

"Most of the stackables you will be prompting to be written will be for the purpose of creating more usage
saving computer scientific cutting edge (software and hardware wise Using really powerful systems programing
languages) stacks of geometric long context perfect memory recall and optimized memory recall, Hard coding
wise and every other way. Some of the stackable you will be prompting will be straight experimental."

Read plainly: (1) cut what a session is billed for; (2) make what a session can recall larger and cheaper,
with real data structures and compiled code where they pay; (3) keep a lane for pure experiments; (4) strike
every loss of quality as a bargain with a measured price, never by accident. "Perfect recall" is the goal, not
a claim: no piece here has shown it, and you report the score a blind test gives, whatever it is.

## Read first (do not re-derive)

1. `README.md`: what a piece, a kind, a stack and a preset are; how the repo guards itself.
2. `workshop/vaults/wayfinder/first-whole-preset/17-the-contest.md`: the 20 entries, the rules of a round,
   what a bench row measures and what none does, the rounds log.
3. `workshop/vaults/wayfinder/first-whole-preset/15-what-the-prefix-costs.md` and `16-fifty-savers.md`: what
   is already measured and already listed. Do not build what is BUILT there.
4. The note `2026-11-24_0611_012R3Cnc_cloud-wide-task-languages-contest.md` in the `perm handoffs` vault: what
   a cloud session can and cannot use.

## What a stackable is here (the form every one of yours must have)

- One folder: `loadout/kits/<family>/<family>.<name>/` (or `guards/`, `checks/`), holding `install.py` and
  whatever it copies into a workspace. Copy the shape of `loadout/kits/find/reads/reads.fence/install.py` (the
  smallest) or `loadout/kits/limit/skills/skills.lang/install.py` (options, a refusal, a selftest).
- `install.py <repo>` only adds, is safe to run twice, and refuses before it writes when something it needs is
  missing. `install.py --selftest` proves it on a temp folder and exits 0.
- Its docstring says what it does, why, what it costs every session (bytes read at start, hook runs), and its
  measured numbers, or "not measured". `workshop/maps/PIECES.md` is generated from that docstring
  (`python -B workshop/bench/benchGHM.py --map`).
- Hooks are Python, standard library only (the checkup's `stdlib` check). A program a piece needs (rtk,
  graphify) is not shipped: it is a row of the table in `loadout/README.md`, and the piece refuses without it.
- Nothing exists twice. Before a new file, search for what already does the job; reuse `settings_merge`,
  `fractal`, the bench. The gate: `config/checks.txt` (dupes, island, every selftest). Run its commands by
  hand before every commit if the commit hook is not active.
- A new folder under `loadout/kits/` is a new family: that is Max's decision. He has agreed to eight new ones: `index`, `recall`,
  `route`, `budget`, `lab`, `ledger`, `sleep`, `lift` ("Max's answers", 6). Any other new family: ask him first.

## The twelve findings of this session your designs must rest on

Each row says where it is recorded, so it can be checked. Commits are on branch `claude/wizardly-gates-l99u1d`.

| # | Finding | Where it is | What it means for a stackable |
|---|---|---|---|
| 1 | sonnet-5-5 never calls Read or Edit: one wide-task run was 20 Bash calls, 0 Read, 0 Edit (`sed -n` to read, scripts to edit). Opus calls Read 4 to 15 times a run. | ticket 17, rounds log, first table; rows of 05:21 and 05:29 in `workshop/bench/usage.txt` | A saver hooked to one tool is blind on a model that does not use that tool. State which tools a piece hooks and test it on the model it is for. |
| 2 | On opus, three runs an arm: taking out `reads.fence` or `reads.once` made runs cheaper (bench verdict COSTS); `reads.outline` no receipt. | ticket 17, "the opus batch finished"; commit `d92eafd` | A piece that sounds like a saving can cost. Every piece gets a leave-one-out arm before it enters a preset. |
| 3 | `lean-deep` read about 0.56 million fewer cached tokens than `bare` and compacted once where bare compacted twice, yet its dollar range (1.34-1.73) touched bare's (1.69-1.98): no receipt. | ticket 17, same section | Fewer tokens is not yet fewer dollars. Judge on the billed total over at least three runs. |
| 4 | A lead that hands wide reading to one haiku helper: $0.060 plus about $0.022 for the helper, against $0.206 reading 29 installers itself; the same 29 answers. One run each. | commit `a00bc08`; `loadout/kits/find/fractal/fractal.herdr/fractal_helper.py`; the handoff note, "What was built" | Delegated reading with a one-card return is the largest single lead of the session. Build on it: routing, helper pools, card formats. |
| 5 | The helper's cost is outside the lead's bench row (it was measured on a separate rerun). | ticket 17, "Not measured by any row" | Any piece that starts another session must report that session's cost itself, or its saving is overstated. |
| 6 | Adding the preset `race-map` (piece `graphify.base+map`) made the wide task's ask ambiguous; a bare run was graded WRONG for a fair reading. | ticket 17, "round 1 stopped after two runs"; commit `114e610` | Adding anything to the repo changes the repo the tasks run on. Re-check that each grade has one right answer after every batch. |
| 7 | A stack whose only piece wires no hook crashed `benchGHM.py --stacks`: the bench assumed `.claude/settings.json` exists. | commit `529755d` (`run_hooks`) | New kinds of piece break old assumptions in the bench. Run `--stacks` on every new stack and fix the bench, not the piece, when the piece is right. |
| 8 | A review workflow found 20 faults in one new piece and its pages, 10 confirmed: a misspelled `--skill` silently installed all eight skills; a selftest that could not fail; numbers on the wrong rows. | commits `b57cd0b` and `25f1afd` | Parse arguments with argparse, make the selftest able to fail, and have every claim in a docstring checked against its source by a second reader. |
| 9 | The hidden grade of the wide task had false passes (a solution that ran every check passed `--only`) and Windows traps (temp folder cleanup, sort order). | commit `dc3a97c` | A grade is code and needs its own adversarial review, with a reference solution that passes and the committed repo that fails. |
| 10 | In a cloud session only three things survive: what is pushed, the cloud environment's settings, the account's skills. `rtk.base` refused where rtk was missing and the bench went on with exit 0. | the handoff note, "The cloud: what holds and what does not"; the session's first pilot | A piece must say what it needs and fail loudly. A piece meant for the cloud must work on Linux with nothing but what the setup script installs. |
| 11 | Real Claude token counts differ from proxy tokenizers: sutra saves 38% (real) where proxies said 43%; terse English tops out near 40%; text as an image stays exact only under about 2.5 text tokens per image token. | `uploads/claude_real.md` and `uploads/Token_efficient_prompt_languages.md` in the brain repo, `brain/library/cowork-2026-11-24/` | Count tokens with the real counter, and treat 40% as the ceiling for any notation. Bigger gains come from not loading, not from shorter words. |
| 12 | Max's own cowork tests: a small context built per question answered 34 of 36 at 2,500 tokens against 33 of 36 with the whole 88,600-token memory; and most "matches or beats" headlines of the map contest were statistical ties. | OPS v1 in the same compilation (`ops-v1/`); `uploads/Proper_testing_for_context_tools.md` | Recall pieces are judged on blind, frozen questions written by someone other than the piece's author, as paired comparisons, and a tie is reported as a tie. |

**Read this before trusting rows 1 to 3.** After this table was written the session found that the hidden test
lay in every copy the bench made, and 7 of 43 sessions had opened it (ticket 17, "declared not valid"; `TESTS.md`
[void]). Rows 1 to 3 rest on those runs: finding 1 (which tools a model uses) is read from tool counts and
stands as an observation; findings 2 and 3 (costs and verdicts) are leads only, and another session was
re-running them on the fixed bench. So, a thirteenth finding, the dearest of the session:

| # | Finding | Where it is | What it means for a stackable |
|---|---|---|---|
| 13 | The answer key was inside the thing being tested. A hidden grade kept in the repo is copied into every run. | ticket 17, "the contest so far declared not valid"; the fix is in `benchGHM.py` `exam` (the copy leaves out the sheet's folder and what it lists under `hide`) | Before any round: build one copy the way the bench does and search it for the grade's file names and for the names the task asks for. After any round: search every transcript for the grade's file name. A round where one run saw the key is void. |

## Twenty-two sources from the web

Each was opened on 2026-11-24 by a search agent and opened again by a second agent that checked the finding
against the page. Numbers are the sources' own. (Three more that passed the same check and are worth reading:
tree-sitter's README, tantivy's ARCHITECTURE.md, restic's design document on content-defined chunking.)

| # | Source | Its finding | A family it grounds |
|---|---|---|---|
| 1 | Anthropic, "Prompt caching" (platform.claude.com/docs/en/build-with-claude/prompt-caching) | a cache read is 0.1x input, a 5-minute write 1.25x, a 1-hour write 2x; the cache is a strict prefix (tools, system, messages); the page lists per-model exceptions to the read price, so read them for the model you price | budget, cache |
| 2 | Anthropic, "How Claude Code uses prompt caching" (code.claude.com/docs/en/prompt-caching) | the match is exact; a model switch, compaction or a tool-list change rewrites everything after it; subagents and workflows default to a 5-minute cache | cache, route |
| 3 | Anthropic, "Manage costs effectively" (code.claude.com/docs/en/costs) | every request re-reads the whole history; the sample session is 940.0k cache-read tokens against 1.2k input and 5.3k output | budget |
| 4 | Lumer and others, "Don't Break the Cache" (arxiv.org/abs/2601.06007) | over 500 agent sessions, caching cut cost 41-80%; where the dynamic content sits decides it | cache |
| 5 | Chroma, "Context Rot" (trychroma.com/research/context-rot) | all 18 models tested get less reliable as input grows, even on simple tasks | budget, recall |
| 6 | Liu and others, "Lost in the Middle" (arxiv.org/abs/2307.03172) | accuracy is highest when the needed item is first or last in the input | recall (packing order) |
| 7 | Anthropic, "Managing context on the Claude Developer Platform" (claude.com/blog/context-management) | clearing stale tool results cut tokens 84% in a 100-turn evaluation | trim, compact |
| 8 | Anthropic, "Writing effective tools for agents" (anthropic.com/engineering/writing-tools-for-agents) | a concise tool response used about a third of the tokens of a detailed one (72 against 206) | tools, trim |
| 9 | Anthropic, "Code execution with MCP" (anthropic.com/engineering/code-execution-with-mcp) | tools read on demand and data filtered before the model sees it: 150,000 tokens to 2,000 | tools, index |
| 10 | Packer and others, "MemGPT" (arxiv.org/abs/2310.08560) | the context as RAM, storage as disk, paged by the model | memory tiers |
| 11 | Rasmussen and others, "Zep" (arxiv.org/abs/2501.13956) | a knowledge graph that keeps when a fact was true: 94.8% against MemGPT's 93.4% on deep memory retrieval | memory (dated facts) |
| 12 | Lin and others, "Sleep-time Compute" (arxiv.org/abs/2504.13171) | thinking about a context before any question arrives cuts test-time compute about 5x | memory (work done at session end) |
| 13 | Anthropic, "Introducing Contextual Retrieval" (anthropic.com/news/contextual-retrieval) | a short situating line per chunk plus BM25 cuts retrieval failures 49%; with a reranker 67% | recall |
| 14 | Gutiérrez and others, "HippoRAG" (arxiv.org/abs/2405.14831) | a fact graph walked by Personalized PageRank does multi-hop recall in one step, 10-30 times cheaper than iterative retrieval | recall (graph) |
| 15 | Malkov and Yashunin, HNSW (arxiv.org/abs/1603.09320) | a layered proximity graph gives nearest-neighbour search whose cost grows with the logarithm of the store | index (geometry) |
| 16 | Kusupati and others, "Matryoshka Representation Learning" (arxiv.org/abs/2205.13147) | embeddings whose prefixes are usable: up to 14x smaller at the same accuracy | index (geometry) |
| 17 | Gao and Long, "RaBitQ" (arxiv.org/abs/2405.12497) | one bit a dimension with a proven error bound, distances by bit operations | index (geometry, compiled code) |
| 18 | Pan and others, "LLMLingua-2" (arxiv.org/abs/2403.12968) | keep-or-drop token classification compresses 2x-5x, 3x-6x faster than earlier compressors | trim |
| 19 | Cheng and others, "Glyph" (arxiv.org/abs/2510.17800) | text read as images: 3-4x compression; the rendering settings were found by search, not by hand | lab |
| 20 | Sourcegraph, zoekt design document (github.com/sourcegraph/zoekt, doc/design.md) | a positional trigram index answers substring search from the two rarest trigrams; the index is about 3x the corpus | index (compiled code) |
| 21 | Aider, "Building a better repository map with tree sitter" (github.com/Aider-AI/aider, website/_posts) | a ranked map of definitions built by a parser, sized to a token budget | index, recall |
| 22 | BurntSushi, ripgrep README (github.com/BurntSushi/ripgrep) | why a search tool in a systems language is fast: its own benchmarks and design notes | index (compiled code) |

## Sixteen more sources that passed the same double check

Read these too; each is a lead for at least one piece. Prompt Cache: Modular Attention Reuse (arxiv.org/abs/2311.04934:
where caching comes from); Anthropic, "Prompt caching with Claude" (claude.com/blog/prompt-caching: a 100,000-token
cached prompt from 11.5 s to 2.4 s); Mem0 (arxiv.org/abs/2504.19413: salient facts kept and consolidated, over 90% of
token cost saved against full history); Generative Agents (arxiv.org/abs/2304.03442: an append-only record, reflected
on in passes); Late Chunking (arxiv.org/abs/2409.04701); ColBERT (arxiv.org/abs/2004.12832); DiskANN (Microsoft
Research: a billion vectors searched from disk); Poincaré Embeddings (arxiv.org/abs/1705.08039: hierarchies in
hyperbolic space); The Faiss library (arxiv.org/abs/2401.08281); LLMLingua (arxiv.org/abs/2310.05736); Selective
Context (arxiv.org/abs/2310.06201); DeepSeek-OCR (arxiv.org/abs/2510.18234: about 97% read back within 10x, about 60%
at 20x); Petrov and others on tokenizers (arxiv.org/abs/2305.15425: the same content up to 15x the tokens by
language); tantivy's ARCHITECTURE.md (immutable segments, a finite state transducer for terms); tree-sitter's README
(incremental parsing in dependency-free C); restic's design document (content-defined chunks addressed by SHA-256,
so an edit re-stores only what changed). Three candidates did not pass and are not listed.

## Thirty-nine more, to make 77 (second search, same double check)

Max asked for talk and podcast transcripts and for compilations to mine. From a cloud session most transcript
libraries would not open (latent.space, lexfridman.com, news.ycombinator.com, hn.algolia.com, every.to,
huggingface.co are not on the environment's allowed hosts): two transcripts and six compilations were reached.
70 candidates, 58 passed; these 39 were taken across the ten topics, and the other 19 that passed are named
under the table so nothing found is lost.

| # | Source | Kind | Its finding |
|---|---|---|---|
| 39 | Simon Willison, "Simon Willison's Weblog: posts tagged prompt-caching" (simonwillison.net/tags/prompt-caching/) | compilation | A 10-post tag page that lines up cache pricing across vendors in one place: Claude cached reads cost about 10% of uncached input with a 5-minute TTL that resets on each hit, cache writes cost extra, Gemini 2.5 implicit caching gives a 75% discount,... |
| 40 | Anthropic Engineering, "How we built our multi-agent research system" (www.anthropic.com/engineering/multi-agent-research-system) | engineering post | Fan-out is a spend multiplier, not a saving: the page says agents use about 4x more tokens than chat and multi-agent systems about 15x, that token usage by itself explains 80% of performance variance on their eval, and that the multi-agent setup beat... |
| 41 | Dex Horthy, "Dex Horthy on Agents and Context Engineering" (www.trychroma.com/interviews/dex-horthy-context-engineering-ep-1) | podcast transcript | Frontier models reliably follow only about 100-200 (or 150-200) instructions; past that, attention spreads across all of them, so context should be kept as small and dense as possible. Also describes a 'decaying resolution memory' design: daily summaries... |
| 42 | Di Wu, Hongwei Wang, Wenhao Yu, Yuwei Zh, "LongMemEval: Benchmarking Chat Assistants on Long-Term Interactive Memory" (arxiv.org/abs/2410.10813) | paper | 500 curated questions over scalable chat histories test five memory abilities (information extraction, multi-session reasoning, temporal reasoning, knowledge updates, abstention); commercial assistants and long-context LLMs show a 30% accuracy drop across... |
| 43 | Drew Breunig, "How to Fix Your Context" (www.dbreunig.com/2025/06/26/how-to-fix-your-context.html) | engineering post | Tool loadout: past roughly 100 tool definitions the tested model almost always failed, while using RAG to select fewer than 30 tools gave much shorter prompts and up to 3x better tool selection accuracy. The same post reports that a Pokemon-playing Gemini... |
| 44 | Daniel Lemire, Gregory Ssi-Yan-Kai, Owen, "Consistently faster and smaller compressed bitmaps with Roaring" (arxiv.org/abs/1603.06549) | paper | A hybrid container format (uncompressed bitmaps + packed arrays + RLE runs in a two-level tree) is several times faster, up to two orders of magnitude, than RLE-only bitmaps (WAH, Concise, EWAH) while also compressing better; adopted by Lucene, Spark,... |
| 45 | Sourcegraph, "Design rationale for SCIP" (raw.githubusercontent.com/sourcegraph/scip/main/docs/DESIGN.md) | doc | SCIP is a per-document transmission format for code navigation that uses human-readable string symbol IDs and avoids direct graph encoding; file-level incrementality and parallel indexing are explicit goals, and the repetitive textual symbols compress to... |
| 46 | Ruiqi Guo, Philip Sun, Erik Lindgren, Qu, "Accelerating Large-Scale Inference with Anisotropic Vector Quantization" (arxiv.org/abs/1908.10396) | paper | When the goal is top-k by inner product, do not quantize to minimise plain reconstruction error: weight the error component parallel to the datapoint more heavily than the orthogonal component, because parallel error is what changes the score of the... |
| 47 | Carlos E. Jimenez, John Yang, Alexander , "SWE-bench: Can Language Models Resolve Real-World GitHub Issues?" (arxiv.org/abs/2310.06770) | paper | Tool quality should be scored on real repository tasks with an executable pass/fail check, not on impressions: 2,294 problems from real GitHub issues and pull requests across 12 Python repositories, where the best model at the time (Claude 2) resolved 1.96%. |
| 48 | Anthropic, "Context editing" (platform.claude.com/docs/en/build-with-claude/context-editing) | doc | The clear_tool_uses_20250919 strategy starts clearing old tool results once the prompt passes a trigger (default 100,000 input tokens), keeps the most recent tool use/result pairs (default 3), and has an optional clear_at_least minimum because every clear... |
| 49 | Anthropic, "Engineering at Anthropic (blog index)" (www.anthropic.com/engineering) | compilation | The index shows 24 of 29 engineering posts with dates and URLs. Ones not in the already-collected list that bear directly on session cost and recall: "The components of agent memory" (Nov 6, 2026), "Effective context engineering for AI agents" (Sep 29,... |
| 50 | Justin Young, Anthropic, "Effective harnesses for long-running agents" (www.anthropic.com/engineering/effective-harnesses-for-long-running-agents) | engineering post | Cross-session recall is done with files, not context: a first 'initializer' session sets up the environment and a feature list (over 200 features in the claude.ai clone example), then every later session starts by reading git logs and a claude-progress.txt... |
| 51 | Cat Wu and Thariq Shihipar, "A Fireside Chat with Cat and Thariq from the Claude Code team" (simonwillison.net/2026/Jul/21/cat-and-thariq/) | talk transcript | The Claude Code system prompt was cut by 80% for the newer model; the team advises giving more context and fewer 'do not do this' rules, keeping every tool functionally distinct, and notes larger models can be more token-efficient on hard problems than... |
| 52 | Adyasha Maharana, Dong-Ho Lee, Sergey Tu, "Evaluating Very Long-Term Conversational Memory of LLM Agents" (arxiv.org/abs/2402.17753) | paper | LoCoMo conversations average 300 turns and 9K tokens over up to 35 sessions, where prior work covered at most five sessions; long-context LLMs and RAG help but still lag well behind humans, especially on long-range temporal and causal questions. |
| 53 | Simon Willison, quoting Andrej Karpathy , "Context engineering" (simonwillison.net/2025/Jun/27/context-engineering/) | engineering post | Carries Karpathy's definition as primary quoted text: the job is to fill the window with only what the NEXT step needs (task descriptions, few-shot examples, RAG, tools, state, history, compacting), not to load everything up front. No number given. |
| 54 | Meta / facebook/zstd maintainers, "Zstandard - Fast real-time compression algorithm (README, section "The case for " (raw.githubusercontent.com/facebook/zstd/dev/README.md) | doc | Small records compress badly because there is no past data to learn from; a dictionary trained on samples fixes this. Example set is roughly 10K records of about 1KB each; gains come with faster compression and decompression, are mostly effective in the... |
| 55 | Universal Ctags project, "ctags(1) man page source: Generate tag files for source code (man/ctags.1.rst.in" (raw.githubusercontent.com/universal-ctags/ctags/master/man/ctags.1.rst.in) | doc | ctags writes a tag file indexing language objects found in source files; the file is sorted on tag name by default so client tools such as readtags can binary-search it, and output formats include u-ctags, etags, xref and json. No number given. |
| 56 | Herve Jegou, Romain Tavenard, Matthijs D, "Searching in one billion vectors: re-rank with source coding" (arxiv.org/abs/1102.3828) | paper | Product-quantization follow-up by the PQ authors (the original PQ paper's HAL host was unreachable from this session, so this is a substitute, not the starting-point paper). Practice: after a compressed-domain shortlist, refine distances with a second... |
| 57 | METR, "Measuring AI Ability to Complete Long Software Tasks" (metr.org/blog/2025-03-19-measuring-ai-ability-to-complete-long-tasks/) | engineering post | Success depends strongly on task length, so tests must be stratified by length: models had almost 100% success on tasks taking humans under 4 minutes and under 10% on tasks over about 4 hours; the 50%-reliability task length doubled roughly every 7 months... |
| 58 | Anthropic, "Hooks reference" (code.claude.com/docs/en/hooks) | doc | Compaction is hookable on both sides: PreCompact and PostCompact match on what triggered compaction (manual or auto); PreCompact can block compaction (exit code 2 or decision block) and its stdout becomes instructions for the compaction summary;... |
| 59 | Lingrui Mei, "Awesome Context Engineering" (github.com/Meirtz/Awesome-Context-Engineering) | compilation | A curated list of about 22 top-level sections (3.3k stars) accompanying the arXiv survey "A Survey of Context Engineering for Large Language Models" (arXiv 2507.13334, opened separately; its abstract says it reviews over 1,400 papers). Its 2026 update... |
| 60 | Mikaela Grace, Jeremy Hadfield, Rodrigo , "Demystifying evals for AI agents" (www.anthropic.com/engineering/demystifying-evals-for-ai-agents) | engineering post | A usable eval starts small: 20-50 simple tasks drawn from real failures, run over multiple trials because outputs vary between runs, graded on what the agent produced rather than the path it took, with transcripts read to check the graders. The page also... |
| 61 | Addy Osmani, "The Code Agent Orchestra - what makes multi-agent coding work" (addyosmani.com/blog/code-agent-orchestra/) | engineering post (talk | Token cost scales linearly with team size, so orchestration needs hard budgets: per-agent token budgets (180k frontend / 280k backend in his example), auto-pause at 85% of budget, max 8 iterations per teammate, kill after 3+ iterations stuck on the same... |
| 62 | Wanjun Zhong, Lianghong Guo, Qiqi Gao, H, "MemoryBank: Enhancing Large Language Models with Long-Term Memory" (arxiv.org/abs/2305.10250) | paper | Memory is updated with an Ebbinghaus-forgetting-curve rule: items fade with elapsed time and are reinforced when recalled or when significant, so the store stays selective rather than growing without bound (the abstract gives no numeric result). |
| 63 | Armin Ronacher, "Agentic Coding Recommendations" (lucumr.pocoo.org/2025/6/12/agentic-coding/) | engineering post | Tool output is a token cost you control: tools should be fast and produce little useless output, and log verbosity should be tuned so logs stay informative but short. He also prefers plain CLI tools over MCP unless the alternative is too unreliable. No... |
| 64 | Howard Chu, Symas Corp., "Lightning Memory-Mapped Database Manager (LMDB) - lmdb.h mainpage/introduction" (raw.githubusercontent.com/LMDB/lmdb/mdb.master/libraries/liblmdb/lmdb.h) | doc | The whole database is one memory map; fetches return pointers into mapped memory with no malloc or memcpy and no page cache layer; copy-on-write pages mean no recovery step after a crash, no write-ahead log, no compaction; single writer, lock-free readers... |
| 65 | Michael J. Fromberger, "An Overview of Kythe" (raw.githubusercontent.com/kythe/kythe/master/kythe/docs/kythe-overview.txt) | doc | A hub-and-spoke model with language-agnostic protocols and data formats reduces the work to integrate L languages, C clients and B build systems from a worst case of O(L×C×B) to O(L+C+B). |
| 66 | Ping Li, Arnd Christian Konig, "b-Bit Minwise Hashing" (arxiv.org/abs/0910.3349) | paper | MinHash signatures can keep only the lowest b bits of each hash value and still give an unbiased resemblance estimate; with b=1 storage drops by at least 21.3x versus 64-bit values (10.7x versus 32-bit) when the resemblance of interest is above 0.5.... |
| 67 | Anthropic, "A statistical approach to model evaluations" (www.anthropic.com/research/statistical-approach-to-model-evals) | engineering post | Compare two configurations on the same questions and analyse paired differences with standard errors: question-score correlations between frontier models fall between 0.3 and 0.7, which shrinks the error of the difference; clustered standard errors on... |
| 68 | Tao Ge, Jing Hu, Lei Wang, Xun Wang, Si-, "In-context Autoencoder for Context Compression in a Large Language Model" (arxiv.org/abs/2307.06945) | paper | ICAE compresses a long context into a small number of memory slots the LLM can condition on, pretrained with autoencoding plus language modeling and then instruction fine-tuned; it adds about 1% extra parameters and achieves roughly 4x context compression... |
| 69 | Shichun Liu and co-authors of the survey, "Agent-Memory-Paper-List (companion to the survey "Memory in the Age of AI Agents" (github.com/Shichun-Liu/Agent-Memory-Paper-List) | compilation | A paper list of roughly 200 entries (the fetch tool's own approximate count, not stated on the page) organised on three axes: forms (token-level, parametric, latent), functions (factual, experiential, working memory) and dynamics (formation, evolution by... |
| 70 | Anthropic Engineering, "The "think" tool: Enabling Claude to stop and think in complex tool use situatio" (www.anthropic.com/engineering/claude-think-tool) | engineering post | A no-op scratchpad tool placed mid-chain improved policy-heavy tool use: the page reports a pass^1 of 0.812 for the think tool alone against 0.783 for the baseline, and says it helps most in long chains of tool calls. A December 15, 2025 update on the page... |
| 71 | Armin Ronacher, "Agent Design Is Still Hard" (lucumr.pocoo.org/2025/11/21/agents-are-hard/) | engineering post | Explicit cache points make cost and cache use predictable: one cache point after the system prompt, two at the start of the conversation with the last moving along the tail; context editing invalidates the cache, so trimming must be weighed against... |
| 72 | Noah Shinn, Federico Cassano, Edward Ber, "Reflexion: Language Agents with Verbal Reinforcement Learning" (arxiv.org/abs/2303.11366) | paper | Agents write a short verbal reflection after each failed trial and keep it in an episodic memory buffer for the next attempt, with no weight updates; this reaches 91% pass@1 on HumanEval against 80% for the prior GPT-4 state of the art. |
| 73 | Mitchell Hashimoto, "My AI Adoption Journey" (mitchellh.com/writing/my-ai-adoption-journey) | engineering post | "Harness engineering": every time the agent makes a mistake, engineer a fix so it cannot repeat it, either as a line in AGENTS.md or as a tool that lets the agent verify its own work. He reports the AGENTS.md lines almost completely resolved the bad... |
| 74 | Unum Cloud, "USearch README - "One Proximity Graph for Search, Sparse Products & Attention ac" (github.com/unum-cloud/usearch) | doc | A header-only, dependency-free C++ core with small quantized storage types (default bf16, u1, i8, e4m3) builds about 1.9x faster than FAISS HNSW at near-equal search throughput: 161,952 vectors/s build and 173,823 QPS vs FAISS 84,536 and 178,600 on 192... |
| 75 | Microsoft, "Overview (What is the Language Server Index Format?)" (raw.githubusercontent.com/microsoft/language-server-protocol/gh-pages/_overviews/lsif/overview.) | doc | LSIF persists the answers a language server would give (hover, definition, references) as a graph of vertices (documents, ranges, results) and edges (requests), keyed by ranges rather than positions for compactness, so navigation works without the source... |
| 76 | Casper Benjamin Freksen, "An Introduction to Johnson-Lindenstrauss Transforms" (arxiv.org/abs/2103.00564) | paper (survey note) | Survey note on Johnson-Lindenstrauss transforms: random projections that cut dimensionality while preserving key characteristics of the data, with an overview of uses and development since the 1980s and a large reference list. The abstract page states no... |
| 77 | Joel Becker, Nate Rush, Elizabeth Barnes, "Measuring the Impact of Early-2025 AI on Experienced Open-Source Developer Produ" (arxiv.org/abs/2507.09089) | paper | Perceived benefit cannot stand in for measurement: in a randomized trial of 16 experienced developers on 246 tasks, developers forecast a 24% time reduction and afterwards estimated 20%, while measured completion time rose 19% with AI allowed. |

Also passed the check, not in the 77: Awesome Claude Code (README) (raw.githubusercontent.com/hesreallyhim/awesome-claude-code/main/README.md); ScribeSalad (github.com/wa3dbk/ScribeSalad); Building effective agents (www.anthropic.com/engineering/building-effective-agents); How to Fix Your Context (www.dbreunig.com/2025/06/26/how-to-fix-your-context.html); My AI Adoption Journey (mitchellh.com/writing/my-ai-adoption-journey); Voyager: An Open-Ended Embodied Agent with Large Language Models (arxiv.org/abs/2305.16291); Memory tool (platform.claude.com/docs/en/agents-and-tools/tool-use/memory-tool); 3. Own your context window (12-Factor Agents, Factor 3) (github.com/humanlayer/12-factor-agents/blob/main/content/factor-03-own-your-cont); The Ralph Playbook (github.com/ghuntley/how-to-ralph-wiggum); BM25Similarity.java (Apache Lucene source and Javadoc) (raw.githubusercontent.com/apache/lucene/main/lucene/core/src/java/org/apache/luc); Livegrep (README) (raw.githubusercontent.com/livegrep/livegrep/main/README.md); Architecture (rust-analyzer contributing book) (raw.githubusercontent.com/rust-lang/rust-analyzer/master/docs/book/src/contribut); Learning Continuous Hierarchies in the Lorentz Model of Hyperbolic Geo (arxiv.org/abs/1806.03417); PLAID: An Efficient Engine for Late Interaction Retrieval (arxiv.org/abs/2205.09707); Binary Quantization: 40x Faster Vector Search (page heading: Optimizin (raw.githubusercontent.com/qdrant/landing_page/master/qdrant-landing/content/arti); terminal-bench (GitHub repository README) (github.com/laude-institute/terminal-bench); Recursive Language Models (arxiv.org/abs/2512.24601); NoLiMa: Long-Context Evaluation Beyond Literal Matching (arxiv.org/abs/2502.05167); Needle In A Haystack (gkamradt/needle-in-a-haystack) (github.com/gkamradt/LLMTest_NeedleInAHaystack)

## Use Max's languages and his library, and use them better than the first session did

The first session only copied the eight languages into a vault and installed them as skills. That is the least
that could be done with them. You have three stores; read into each before you write a card.

- The eight languages, `workshop/vaults/languages/` (its `VAULT.md` is the map): sutra, sutra-glyph, longrun,
  ops-lean, indra, indra-corpus, braid, receipt-cage.
- The cowork compilation in the repo `max0wellseltzer-wow/brain`, `brain/library/cowork-2026-11-24/` (its
  `README.md` is the catalog): BRAID v1 and its playground with `cage.txt`, LEX and its coined words, OPS v1's 36
  terms (seal, handbrief, focuspack, bootcap...), the token cost simulator's `stackmodel.js`, the project archive's
  state packets LO-001 to LO-019, `tokensave/` (ledger, reports, scripts).
- Max's ~2,500 custom skills, `skill-library/` in the same repo: `python <brain>/skill-library/librarian/find.py
  <words>`. Search it for every family before designing: a skill may already hold the method.

Assignments (each is at least one card; the best become pieces):
1. indra as the memory family's file format, enforced by code: a checker that a memory file has L0, L1 with ids,
   one current value a fact, `was ... until DATE because WHY`; a hook that loads L0 and L1 only and pages L2 by id.
2. The codebook form of indra as a recall index: L1 as a table of current values, L2 as a change log; a script
   answers "as of DATE" from the log without a model.
3. longrun's `focus.py` as a recall piece that runs before the model reads anything (finding 12 is its receipt
   in cowork; no bench row here yet).
4. ops-lean's handbrief as the state packet's shape, held to 600 tokens by code, with the keyword fix Max's test
   found ("closed" and "never" read right where "seal" and "refuse" did not: 14 of 14 against 12 of 14).
5. BRAID's proof marks on what agents hand each other: a helper's card says `saw` or `recall` a claim, and the
   lead's hook refuses a `did` with no receipt.
6. receipt-cage's `cage.py` as a check a session's final report must pass before it stops (its script caught
   1,436 of 1,650 false claims and missed 67% of one kind: say both).
7. sutra applied by code, not by asking: a filter that rewrites what Claude writes for Claude (packets, briefs,
   cards) and never what Max reads; counted with the real token counter (finding 11).
8. OPS terms as a project codebook loaded once: the cached glossary plus delta-only statements that Max's own
   write-up names as the untested next experiment.
9. LEX's coined words as one-token pointers for states a session keeps describing at length (`deadclaim`: a
   corrected claim still in the transcript). A lab piece: it must show a fresh reader recovers the meaning.
10. sutra-glyph for one job only, bulk reference prose, held under 2.5 text tokens an image token by a check.
11. The token cost simulator's model as the budget family's forecaster: predict a task's spend from its levers,
    then compare with the bench row. A forecast that misses is a finding too.
12. The librarian as a piece: a repo's sessions are told the three skills its work needs, found by `find.py`.

## Systems: pieces that only pay together

Max, 2026-11-24: "combine multiple into systems. Do good novel reshuffling of old concepts". A system is two to
five pieces designed as one mechanism, shipped as a stack, and tested whole and with each part left out. Each
below is an old idea moved to a place it has not been used. At least 30 of the first 100 cards are parts of one
of these, and you add systems of your own in the same form: the old idea, where it moves, the parts, the test.

1. **Memory laid out like a cache.** Old idea: a cache is a strict prefix (sources 1, 2). Moved to: memory
   layout. The stable tiers (indra L0 and L1, the codebook) sit first and never change bytes within a session,
   so they are read at the cached price every turn; what changes (the recall bundle for this question) is
   appended last, where the model also reads best (source 6). Parts: a tier loader, a byte-stability linter, a
   tail packer. Test: cache writes and blind recall against the same memory loaded in one block.
2. **The context as a backup store.** Old idea: a backup tool splits files at content-defined cuts and stores
   each chunk once by its hash (restic's design). Moved to: tool output. Every large output is chunked and
   stored by hash; the context gets a pointer; the same output again is the same pointer; a changed file
   re-enters as only its changed chunks. A trigram index (source 20) over the store answers "where did I see
   that" without a re-read. Parts: a chunk store, a pointer hook, a diff-on-reread hook, the index. Test: cache
   read tokens and re-reads on the wide task; exact recall of a line seen 30 turns earlier.
3. **The thermostat.** Old idea: a controller holds one measured value inside a band. Moved to: the price of
   the next turn (context size times the read price, sources 1 and 3). Under the band: go on. Entering it: wide
   reading goes to a helper (finding 4). Above it: seal a handbrief and /clear. Round 1 is the lead: the ten
   cheapest entries never crossed the compaction window, every other entry did. Parts: a meter, a router, a
   sealer. Test: billed total on a long task against the same pieces with the bands off.
4. **Helpers that show their receipts.** Old idea: a claim carries how it is known (BRAID) and a script checks
   it against a log (receipt-cage). Moved to: what a helper hands its lead. The helper's card marks each line
   `saw` or `recall` with a receipt number; the lead's hook checks the receipts by script and refuses a card
   that fails. The lead trusts a card without re-reading the files, which is the whole saving (finding 4) made
   safe. Parts: the card format, the helper's log, the checking hook. Test: plant a false claim in a helper's
   report; count how often the lead acts on it with and without the check.
5. **One ledger for facts and for proof.** Old idea: a fact carries when it became true and when it stopped
   (source 11), kept as a change log (indra's codebook form). Moved to: the repo's own decisions and its bench
   rows in the same structure, each tied to a commit. "What did we believe at commit X, and which row said so"
   is answered by a script. Parts: the ledger writer, an as-of reader, a rent view over it. Test: twenty
   questions about this repo's past decisions, asked blind, against reading the tickets.
6. **Search with no model in the loop.** Old ideas: a rare-trigram shortlist (source 20), one-bit vector codes
   compared by bit counts (source 17), embeddings whose first dimensions already rank (source 16). Moved
   together: shortlist by trigrams, rerank by bit codes, settle ties on the full vector, pack best-first and
   best-last (source 6). All of it compiled, local, in milliseconds; the model sees at most 1,500 tokens.
   Parts: three small programs and a packer. Test: blind questions over the cowork compilation (655 files)
   against `focus.py` and against grep by the session.
7. **Compression by a shared dictionary.** Old idea: a compressor trained on a dictionary both sides hold
   writes only differences. Moved to: language. The project codebook (OPS terms, a few LEX words, the repo's own
   names) is loaded once in the cached prefix; everything Claude writes for Claude is deltas against it in
   sutra; a checker refuses a term the codebook lacks. Max's write-up names this as the untested next step.
   Parts: the codebook, the delta writer, the checker. Test: real token counts and a fresh reader's recovery of
   twenty packets, against plain sutra.
8. **The night shift.** Old idea: think about a context before anyone asks (source 12). Moved to: the gap
   between sessions. At session end, compiled indexers rebuild the trigram index and the definition map
   (source 21), a script folds the session into the ledger and rewrites the handbrief to 600 tokens. The next
   session starts from the handbrief and an index, not from files. In the cloud the results are committed, or
   they are gone (finding 10). Parts: an end-of-session runner, the indexers, the handbrief writer. Test: the
   resume task, second session's cost and turns, against a model-written handoff.
9. **One finder for everything that can be loaded.** Old idea: tools read on demand from a file tree
   (source 9). Moved to: tools, skills (the librarian over 2,541), pieces and memory sections behind one finder
   with one ranking. A session starts with the finder and almost nothing else listed. Round 1 says start size
   decides whether a short task compacts. Parts: the unified index, the finder, a start that lists only it.
   Test: start tokens (`--startload`), and whether the right tool or skill is still found, on twenty tasks.
10. **Grades kept like code.** Old idea: a test suite is rerun after every change. Moved to: the bench's own
    tasks. Each task carries a reference solution; after every batch of new pieces the references are rerun, and
    a grade that no longer has exactly one right answer stops the batch (finding 6 cost a round). Parts: a
    reference store, a rerun command, a gate line. Test: replay this session's `+` ambiguity and see it caught.

## Bred designs: seventeen children and four layers, each with its prior art

Max, 2026-11-24: "crossbreed everything and come up with amazing new stackables and even stack layers that have
never before been thought of". Bred with his own skill (`cross-breed` in the brain repo's skill-library): its
`skill_soup.py` crossed 20 parents (this repo's pieces, his languages, ideas from the checked sources) into 190
named candidates, one reproduction operator each; these 21 were kept as more than one parent lightly edited.

"Never before thought of" was then tested, not asserted: seven agents searched for prior art on each, told to
find it. Verdict for all 21: **partly**. Every one has close relatives; none was found whole. The last column is
what the searches did not find, and "not found" is not proof of new. Build the part that is left, cite the
relative, and do not rebuild what a relative already does well. A child is kept only on hybrid vigor: it must
beat both parents on the measure named in its card, or it is culled and the cull is recorded.

| Child | Cross (operator) | What it is | Closest existing thing | The part not found |
|---|---|---|---|---|
| `receipacket` | state packet x receipt-cage (conjugation) | a handoff whose every line carries a receipt, checked by script before the next session trusts it | the "Handover" handoff linter; a signed audit-trail plugin for Claude Code tool calls | each handoff line tied to a logged command and the next session gated on the check |
| `chumpointer` | trim.pointer x chunk store (pollination) | every tool output stored by content hash; a repeat is "seen above as X" | ContextPilot (arXiv 2511.03475); read-once hooks | the first occurrence kept out of the window too; chunk-level, not whole-response |
| `cachekeet` | cache.keep x thermostat (symbiogenesis) | the dollar price of breaking a warm cache, shown before the action | Claude Code's own warm-cache confirmations and PreModelSwitch hook | a price at the decision point (note: a warm /compact costs a fraction of context size) |
| `sugram` | sutra x trigram (crossover) | notes compressed at rest, expanded only inside the search index | doc2query; Contextual Retrieval; cavemem | indexing the expanded meaning while storing only the shorthand |
| commit-clock memory | indra x dated fact (meiosis) | each fact line stamped with the commit it became true at and the commit that ended it | mnemonic (markdown and git, bi-temporal); Graphiti's valid_at | born-at and superseded-at commits a line, in one flat file |
| `edgecus` | focus x edge packing (crossover) | best passages first and last; the best one at both ends | LongContextReorder (LangChain, LlamaIndex) | repeating the single best passage at both ends |
| `sleeptif` | handbrief x sleep-time (mutation) | handoff notes evolved between sessions; a cheap fresh reader scores variants on held-out questions | GEPA; probe-question scoring of compaction (arXiv 2610.27301) | evolving the handoff itself, selected on score a token |
| `trigrare` | trigram x chunk store (mutation) | outputs sharing their rarest trigrams count as one; only the diff enters | winnowing fingerprints; tool-output dedup pipelines | rarest-trigram match paired with a diff-only insert |
| preset dispatcher | tool cut x thermostat (crossover) | a script reads the task before the first request and picks the whole loadout | pre-execution routers (arXiv 2504.10519); Claude Code profile switchers | choosing the whole configuration by forecast because a later tool change breaks the cache |
| `calper` | cards x helper (mutation) | a helper returns a patch to the card index, not prose | PatchBoard (arXiv 2605.29313) | the patch target being a lasting index of the repository |
| `leptcage` | receipt-cage x ledger (graft) | every number in a page cites a bench row; the gate recomputes it | a CI test that doc numbers map to published benchmark keys (pygraphistry) | recomputing each cited number from its row at commit time |
| `ledgeme` | sleep-time x ledger (heterosis) | nightly: pieces whose receipt lapsed are proposed for removal | SHarP harness pruning (arXiv 2610.04178) | re-judging every installed piece on a schedule from a growing ledger |
| `helpestat` | helper x thermostat (meiosis) | a helper's allowance, capped reply, turn limit, and spend recorded beside the lead's | subagent `maxTurns`; the Agent SDK's budget limit | one package, with the allowance written into the brief |
| `datepacket` | state packet x dated fact (crossover) | handoffs as deltas with a commit range | handoff skills that list recent commits | a chain of deltas read from its tail |
| `captime` | cards x sleep-time (crossover) | the questions most asked of each folder, answered onto its card overnight | Anthropic's "dreaming" between-session consolidation | ranking by questions really asked, a folder at a time |
| `indram` | indra x trigram (graft) | the right detail section paged in by a hook at prompt submission | hooks that inject a file on hand-written triggers | an index of the sections built by code, no triggers to write |
| word-named chunks | sutra x chunk store (conjugation) | chunks named by dictionary words, not hex | word-based ids for agents (id-agent) | choosing the words to be far apart from each other |
| price layer | new layer | one layer publishes the price of the next turn; every other layer reads that number | compaction hooks that sum tokens for one decision | one published number that all layers obey |
| proof layer | new layer | a claim is checked wherever one context hands text to another | delegation contracts with attested provenance (arXiv 2603.18043); a SubagentStop attest hook | one mark and one check at every boundary, pages against data included |
| night layer | new layer | runs only between sessions: indexes, the evolved handoff, lapsed pieces | Anthropic's "dreaming"; Claude Code's auto-dream | the three jobs as one layer with a contract |
| codebook layer | new layer | the project's coined terms in the cached prefix; agents write differences from it | closed inter-agent vocabularies (Slipstream, CRISP) | a glossary a project coins itself, with a checker for unknown terms |

A layer is new to this repo: today a stack is a flat list of pieces. A layer is a role a stack fills once and
one thing it publishes for the others (a file with a fixed name under `.claude/`). Propose the contract to Max
before building the first one; it changes what a stack is.

## Second breeding: far parents (old ideas from other trades)

Max, 2026-11-24: "Make new things and massively cool effective systems out of old concepts remixed in insanely
unique and creative and fun and awesome and favorite ways." The first breeding crossed neighbours. This one
brings a parent from far away each time: an idea that has worked for decades in another trade, crossed with a
piece or a language of this repo. Names are from his `word-sex` tool. Their prior art was searched the same
way as the first breeding's; the verdicts are under the table.

| Child | The far parent | Crossed with | What it is | How it dies (its test) |
|---|---|---|---|---|
| `corbage` | generational garbage collection (runtimes) | trim.pointer | tool outputs are born young; one not referred to again within N turns is collected to a pointer; one referred to is promoted to a kept note | cache read tokens on a long task, and no answer lost that needed a collected output |
| `leidout` | Leitner flashcard boxes (spaced repetition) | what loads at start | every fact and rule sits in a box; a fact a session had to re-derive moves to box 1 (always loaded); a fact loaded and never used sinks a box and loads less often. The start tunes itself from use | start tokens over ten sessions, and re-derivations counted from transcripts |
| `baladger` | double-entry bookkeeping | the bench ledger | every piece posts two entries a round: what it cost and what it bought (usage saved, or right answers gained). A preset's books must balance to no worse than bare. Max's two-sided quality budget, kept as accounts | the gate fails a preset whose books do not balance |
| `surity` | parity bits (error-correcting codes) | sutra | compression removes the redundancy that lets a reader catch a misreading (Max's write-up: one flipped decision). A compressed note ends with one check line made by code: how many decisions, the sum of its numbers, its negations listed. A reader or a script that does not reproduce the line knows the note was misread | planted misreadings caught, against plain sutra, for the tokens the line costs |
| `antigram` | the immune system | incidents, a trigram index | an antibody is the rare-trigram signature of a past mistake's command. A hook matches each new command in milliseconds and says the one-line lesson only on a match. An antibody that fires and is heeded is kept; one that never fires decays | incidents replayed (`--incidents`): caught, and start tokens against loading every lesson |
| `reckonit` | dead reckoning (navigation) | the state packet | do not store the state; store the last fixed position (a commit, the passing tests) and the heading (the next three moves). The resuming session takes one fix (one cheap command) instead of reading | session 2's cost and turns on the resume task |
| `bloon` | Bloom filters | reads.once | a few kilobytes that answer "has this exact content been in the context" for any tool's output, with no copy kept; and across sessions, "is this file unchanged since it was last digested" | repeats caught on opus, false "seen" answers counted (a Bloom filter has them: state the rate) |
| `tiche` | tide tables | the prompt cache's lifetime | the cache ebbs at a known time. A status line shows the ebb; on return after it, a hook prices two roads, re-reading the whole context or starting fresh from the handbrief, and names the cheaper | billed total on a task with a planted 70-minute pause |
| `colper` | two-phase commit (databases) | the helper | a helper's card is first prepared outside the lead's context; the proof layer votes; only a card that passes is committed into the lead. A failed card costs the lead nothing | lead tokens spent on cards later found false |
| `bintext` | bisection (debugging) | a session's transcript | when a session ran dear, replay halves of it headless to find the turn where the cost jumped (the output that bloated everything after it). A tool for after, not a hook | it finds a planted bloat turn in at most log2(turns) replays |
| `raiff` | parity across disks (redundant arrays) | handoffs | two cheap handoffs made independently, one by code (the packet) and one by a small model (the handbrief). A script compares them; only the lines where they disagree are checked by the next session | false handoff lines caught, for the cost of the second handoff |
| `shadol` | the control group (experiments) | the ledger | one bare run rides along on a schedule, so every saving is measured against today's bare and not last week's. A standing control | how far bare drifts between weeks; savings restated against the fresh control |
| `armer` | Max's fascination-forge (plant the truth, starve on noise) | every saver, by pollination | no saver is believed until it sees a planted waste (a session built to waste in exactly the way it claims to fix) and stays quiet on a session with none. A saver that "saves" on the quiet session is breached | each saver's two runs: armed, and starved |

Prior art found for the thirteen (five agents, told to find it): twelve "partly exists", one "exists".
- `shadol` exists: a standing untreated control is standard practice in experimentation. Keep it as a practice
  of the ledger family, not as an invention.
- `bintext` is mostly unnecessary: the per-turn token counts in a transcript already show where cost jumped,
  with no replay. Build the plot, not the bisection.
- `corbage`: Pichay (arXiv 2603.09023) already evicts old tool results to a handle and pins what is asked for
  again. Left: promoting a referenced output to a distilled note.
- `leidout`: memories that strengthen on use and fade exist (MemoryBank, arXiv 2305.10250). Left: boxes that
  schedule what loads at start, with "the session had to re-derive it" as the failed review.
- `baladger`: per-component ablation scores exist (Scylla, arXiv 2602.08765) and so do baseline gates. Left: the
  two joined as a two-sided ledger a commit gate reads.
- `surity`: fidelity of compressed context is checked offline against the source (arXiv 2605.17304). Left: a
  check line that travels with the note, so a reader tests its own reading with no source.
- `antigram`: a lessons plugin with a match-only hook, and an "immunity" preprint with decaying fingerprints,
  were found in search results only (their pages would not open here). Left: rare-trigram signatures, and
  keeping an antibody by whether its lesson was heeded.
- `reckonit`: commit plus test status plus next steps is Anthropic's own long-running practice. Left: storing no
  state summary at all, and one fix command.
- `bloon`: a Bloom filter over tool calls exists; content-hash read dedup exists. Left: one copy-free filter
  over all output, and a cross-session "unchanged since digested".
- `tiche`: Claude Code's status line already gives the cache's expiry and the tokens a cold re-read would cost.
  Left: pricing the re-read against a fresh start from the handoff, for this session.
- `colper`: a verifier that gates a helper's output is established (arXiv 2605.17998). Left: a claim-by-claim
  vote by script and the stated zero cost to the lead of a rejected card.
- `raiff`: one handoff checked against the repo exists. Left: two independent handoffs compared, only the
  disagreeing lines passed on.
- `armer`: planted-waste tests with a clean control exist for waste detectors. Left: making it a gate every
  saver must pass against the waste it claims to fix.

Three systems these make with the first breeding:
- **An immune memory**: `antigram` (recognise), `leidout` (what is kept near), `bloon` (seen before), `corbage`
  (what is let go). Four old ideas about remembering and forgetting, one job each, no model in any of them.
- **Books that must balance**: `baladger` (two entries), `leptcage` (every number cites its row), `shadol` (a
  fresh control), `ledgeme` (nightly rent). The ledger family as an accounting system.
- **A safe relay**: `colper` (prepare, vote, commit), `receipacket` (receipts), `raiff` (two handoffs compared),
  `surity` (a check line), `reckonit` (take a fix). Everything that crosses from one context to another arrives
  checked, and cheap to check.

## The families to write (100 cards, then build; a second hundred built without cards)

Max, 2026-11-24: "it writes a 1 card spec for 100 candidates which you will then build in waves of ten. then the
second hundred you need to build will be built from scratch right there in the moment flow of consciousness
style. So basically no spec cards needed for the second half."

So: write a one-card spec for each of 100 candidates (name, the one question it answers, what it hooks or runs,
what it costs every session, the finding or source it rests on, its quality floor, its kill test). They are built
in waves of ten, each wave proven or cut before the next. The second hundred get no card: each is designed and
built in one go, and its docstring carries what the card would have. The proof is the same for both hundreds.

1. **budget**: spend made visible and bounded. A per-turn price of the next request from the context's size
   (sources 1, 3); a stop when a task's spend passes a set limit; a ledger that prices a finished session by
   kind of token and names the turn where the cache broke (sources 1, 2, 4).
2. **cache**: the prefix kept byte-stable. A linter for dynamic text in what loads at start (source 4;
   ticket 16's item 8); a warning before an action that rewrites a warm cache; the right lifetime per kind of
   run (ticket 15: a 5-minute cache won headless, a 1-hour cache fits Max's interactive sessions).
3. **route**: which model does which step. Reading to a cheap helper with a one-card return (finding 4); the
   lead on the strongest model the saving can pay for. This is where Max's model bargain lives (Max's answers, 1):
   measure a lead on fable with helpers on haiku against a lead on opus alone, on billed total and on the grade.
   Every routing piece reports the helpers' cost itself (finding 5).
4. **index**: hard-coded search structures built by code, never by a model. A trigram index (source 20), a
   parser-built map of definitions sized to a budget (source 21), compact vector codes (sources 15-17) over
   notes and past sessions. A compiled helper is a separate program a piece calls, with a Python fallback
   (Max's answers, 4), and it must beat the fallback by a measured factor on one of Max's real repos. Max
   wants more of this than the first plan had, "as long as it runs lean and is worth it-not slop": write compiled
   code wherever a hot path is searched, hashed, parsed or scored many times a session (indexes, token counting,
   chunking, change detection by content hash, vector codes), in Rust, one small program a job.
5. **recall**: answering from stored context. A small context built per question (finding 12), packed with
   the best records first and last (source 6), chunks that carry a situating line (source 13), multi-hop by a
   graph walk (source 14). Judged on blind, frozen questions; a tie is a tie (finding 12).
6. **memory**: what outlives a session. Tiers with a byte budget each (source 10), facts that carry when they
   were true and the commit they came from (source 11), work done at session end so the next start is cheap
   (source 12). In a cloud session only what is pushed survives (finding 10): a memory piece for the cloud
   writes into the repo, in a place the layout allows.
7. **trim** and **tools**: what enters the context. Stale tool results turned into pointers (source 7),
   concise-by-default outputs for the repo's own commands (source 8), tool definitions read on demand
   (source 9). Hook the tool the model really uses (finding 1): on sonnet that is the shell.
8. **ledger**: every test kept. One command records a run (the arm, the task, the model, the row, the path of
   its transcript, what was decided from it) into a file the repo keeps, in indra's codebook form, so no result
   lives only in a session. Max: "Record your tests well to it would be a shame to loose this memory."
9. **sleep**: work done when nobody waits. At session end or on a schedule: rebuild the indexes, digest the
   last session into the memory tiers, pre-answer the questions the next start always asks (source 12).
10. **lift** (Max, 2026-11-24: "yes lift is the name"): pieces that raise quality for little usage. Max, 2026-11-24:
   "if we can massively improve the quality of Claude with something that doesn't take up much usage at all we
   may also need to use that stackable so we have a quality claude to work with in the first place that way we
   have some actual quality to sacrifice for usage savings." So quality is a budget with two sides: lift pieces
   earn it, saving pieces may spend it, and a preset's sum must not go below bare. Candidates: a check the final
   report must pass before the session stops (system 4's proof at the last boundary); the repo's own tests run
   by a hook before "done" is said; a decider test named at the start of a task; a second cheap reader on the
   diff only; the grade-keeper (system 10). A lift piece is judged the other way round from a saver: it must
   raise the right-answer rate, and its floor is on cost (how much more it may spend, written before testing).
   This needs tasks with headroom: on the wide task all 22 arms of round 1 were right, so no lift can show
   there. Write tasks that bare fails some of the time (three right in ten is a good target) before any lift
   piece is tested, and score more than pass or fail where a grade allows it (how many of its checks pass).
11. **lab**: straight experiments. Text as images with searched settings (source 19, finding 11's 2.5 ceiling),
   notations against the 40% ceiling (finding 11), anything that may well fail. A lab piece never enters a
   preset; it is promoted to another family only by a receipt.

## How a stackable is proven (no row, no place in a preset)

1. Its selftest passes; the gate's three checks pass; `--map-check` passes; `--stacks` runs.
2. Its quality floor is written before it is tested. Every piece has its own, decided when it is designed and
   stated in its docstring: what must not get worse, by how much at most, on which task. Max: "Each stackable has
   its own quality floor that you decide in the moment. (quality floors are vital, do not forgo them out of
   laziness)". A piece with no floor written is not tested. A marked bargain (at most 1 right answer lost in 10
   runs for at least 30% saved) is allowed and is named a bargain wherever the piece is named.
3. A preset that adds it, and the same preset without it (`--arm <preset>~<piece>`), on the same task, model
   and machine, at least three runs a side. Tasks that run anywhere: `read-task/wide-exam.toml`,
   `read-task/wide-resume-exam.toml`, `recall-exam.toml`.
4. The main screening is on fable, and it is long. Max: "literally run long long screenings on fable, Like
   really long ... we are shooting for it to work really great on all the models. Fable is just really important
   for testing." The tasks above are short (2 to 6 minutes): write long ones first (many changes in one session,
   several compactions, a /clear and a resume, questions asked late about things read early), each with a
   hidden grade that a reference solution passes and the committed repo fails. Side tests that do not need the
   long context may use any model, and should use several.
5. No run may see the answer key (finding 13): search every transcript of a round for the grade's file name
   before reading a single cost. Then the verdict is `benchGHM.py --rent`'s: RECEIPT only when every run without it cost more than every run with
   it. Anything else is "no receipt yet" or COSTS. Rows from another machine are another round.
6. Report what no row measures (ticket 17 lists it) as not measured. No significant drop in quality is
   accepted to make the top model affordable: that is the bargain's one fixed term (Max's answers, 1).
7. Every run is recorded (the ledger family's first piece is built first), and a second reader checks every
   number in a docstring against its source before the commit.

## Traps this session paid for

- A background bench and a second bench at once lose record lines: one bench at a time in a worktree.
- Work in a worktree (`git worktree add .claude/worktrees/<name> -b <name>`); the main folder refuses edits.
- A shell command whose text names the helper-terminal program is refused by the herdr guard: use the Edit tool.
- The layout guard allows a new page only under `workshop/vaults/` and note templates; a new root file is Max's.
- Guards refuse for a reason. Do not route around one; say what was refused and ask.
- Every code line shown to Max says where it runs: CLOUD (the session runs it), YOUR PC (PowerShell), or
  CLAUDE APP (Settings).
- Never put Max's name on words he did not type; quote him exactly or not at all.

## Max's answers (2026-11-24, his words; the question in brackets)

1. [The model bargain: the saving stacks make the top model affordable, a lead on fable for about half the spend
   a lead on opus took?] "you got that exactly right, but we still can not accept any significant quality drops
   is the main thing"
2. [One quality rule for all?] "No Each stackable has its own quality floor that you decide in the moment.
   (quality floors are vital, do not forgo them out of laziness)"
3. [A marked bargain: at most 1 right answer lost in 10 runs for at least 30% saved?] "yes"
4. [Hooks stay Python standard library; compiled code as a separate program with a fallback and a measured gain?]
   "Yes to all that accept implement and add even more useful coding then you planned. The only problem is we
   need more then you think. As long as it runs lean and is worth it-not slop."
5. [Cards first, built in batches of 10?] quoted under "The families to write".
6. [Five new family folders: index, recall, route, budget, lab?] "Yes and see if you can think of just a couple
   more." Two were added: ledger and sleep.
7. [Where each proof runs?] quoted under "How a stackable is proven", 4.
8. [This page lives here?] "yes"
