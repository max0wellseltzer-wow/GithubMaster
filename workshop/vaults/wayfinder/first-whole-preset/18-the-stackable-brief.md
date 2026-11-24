type: brief (instructions for another session)
status: written 2026-11-24 by the first cloud session (012R3Cnc); the eight decisions in "Asked of Max" are not answered yet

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
  whatever it copies into a workspace. Copy the shape of `loadout/kits/reads/reads.fence/install.py` (the
  smallest) or `loadout/kits/skills/skills.lang/install.py` (options, a refusal, a selftest).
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
- A new folder under `loadout/kits/` is a new family: that is Max's decision (see "Asked of Max", 6).

## The twelve findings of this session your designs must rest on

Each row says where it is recorded, so it can be checked. Commits are on branch `claude/wizardly-gates-l99u1d`.

| # | Finding | Where it is | What it means for a stackable |
|---|---|---|---|
| 1 | sonnet-5-5 never calls Read or Edit: one wide-task run was 20 Bash calls, 0 Read, 0 Edit (`sed -n` to read, scripts to edit). Opus calls Read 4 to 15 times a run. | ticket 17, rounds log, first table; rows of 05:21 and 05:29 in `workshop/bench/usage.txt` | A saver hooked to one tool is blind on a model that does not use that tool. State which tools a piece hooks and test it on the model it is for. |
| 2 | On opus, three runs an arm: taking out `reads.fence` or `reads.once` made runs cheaper (bench verdict COSTS); `reads.outline` no receipt. | ticket 17, "the opus batch finished"; commit `d92eafd` | A piece that sounds like a saving can cost. Every piece gets a leave-one-out arm before it enters a preset. |
| 3 | `lean-deep` read about 0.56 million fewer cached tokens than `bare` and compacted once where bare compacted twice, yet its dollar range (1.34-1.73) touched bare's (1.69-1.98): no receipt. | ticket 17, same section | Fewer tokens is not yet fewer dollars. Judge on the billed total over at least three runs. |
| 4 | A lead that hands wide reading to one haiku helper: $0.060 plus about $0.022 for the helper, against $0.206 reading 29 installers itself; the same 29 answers. One run each. | commit `a00bc08`; `loadout/kits/fractal/fractal.herdr/fractal_helper.py`; the handoff note, "What was built" | Delegated reading with a one-card return is the largest single lead of the session. Build on it: routing, helper pools, card formats. |
| 5 | The helper's cost is outside the lead's bench row (it was measured on a separate rerun). | ticket 17, "Not measured by any row" | Any piece that starts another session must report that session's cost itself, or its saving is overstated. |
| 6 | Adding the preset `race-map` (piece `graphify.base+map`) made the wide task's ask ambiguous; a bare run was graded WRONG for a fair reading. | ticket 17, "round 1 stopped after two runs"; commit `114e610` | Adding anything to the repo changes the repo the tasks run on. Re-check that each grade has one right answer after every batch. |
| 7 | A stack whose only piece wires no hook crashed `benchGHM.py --stacks`: the bench assumed `.claude/settings.json` exists. | commit `529755d` (`run_hooks`) | New kinds of piece break old assumptions in the bench. Run `--stacks` on every new stack and fix the bench, not the piece, when the piece is right. |
| 8 | A review workflow found 20 faults in one new piece and its pages, 10 confirmed: a misspelled `--skill` silently installed all eight skills; a selftest that could not fail; numbers on the wrong rows. | commits `b57cd0b` and `25f1afd` | Parse arguments with argparse, make the selftest able to fail, and have every claim in a docstring checked against its source by a second reader. |
| 9 | The hidden grade of the wide task had false passes (a solution that ran every check passed `--only`) and Windows traps (temp folder cleanup, sort order). | commit `dc3a97c` | A grade is code and needs its own adversarial review, with a reference solution that passes and the committed repo that fails. |
| 10 | In a cloud session only three things survive: what is pushed, the cloud environment's settings, the account's skills. `rtk.base` refused where rtk was missing and the bench went on with exit 0. | the handoff note, "The cloud: what holds and what does not"; the session's first pilot | A piece must say what it needs and fail loudly. A piece meant for the cloud must work on Linux with nothing but what the setup script installs. |
| 11 | Real Claude token counts differ from proxy tokenizers: sutra saves 38% (real) where proxies said 43%; terse English tops out near 40%; text as an image stays exact only under about 2.5 text tokens per image token. | `uploads/claude_real.md` and `uploads/Token_efficient_prompt_languages.md` in the brain repo, `brain/library/cowork-2026-11-24/` | Count tokens with the real counter, and treat 40% as the ceiling for any notation. Bigger gains come from not loading, not from shorter words. |
| 12 | Max's own cowork tests: a small context built per question answered 34 of 36 at 2,500 tokens against 33 of 36 with the whole 88,600-token memory; and most "matches or beats" headlines of the map contest were statistical ties. | OPS v1 in the same compilation (`ops-v1/`); `uploads/Proper_testing_for_context_tools.md` | Recall pieces are judged on blind, frozen questions written by someone other than the piece's author, as paired comparisons, and a tie is reported as a tie. |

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

## The families to write (aim: 200 or more cards; build in batches of 10)

For each family: write a one-card spec for every candidate first (name, the one question it answers, what it
hooks or runs, what it costs every session, the finding or source above it rests on, how it could lose quality,
its kill test). Then build ten, prove or cut them, and only then the next ten.

1. **budget**: spend made visible and bounded. A per-turn price of the next request from the context's size
   (sources 1, 3); a stop when a task's spend passes a set limit; a ledger that prices a finished session by
   kind of token and names the turn where the cache broke (sources 1, 2, 4).
2. **cache**: the prefix kept byte-stable. A linter for dynamic text in what loads at start (source 4;
   ticket 16's item 8); a warning before an action that rewrites a warm cache; the right lifetime per kind of
   run (ticket 15: a 5-minute cache won headless, a 1-hour cache fits Max's interactive sessions).
3. **route**: which model does which step. Reading to a cheap helper with a one-card return (finding 4); the
   lead on the strongest model the saving can pay for. This is where Max's model bargain lives (Asked of Max, 1):
   measure a lead on fable with helpers on haiku against a lead on opus alone, on billed total and on the grade.
   Every routing piece reports the helpers' cost itself (finding 5).
4. **index**: hard-coded search structures built by code, never by a model. A trigram index (source 20), a
   parser-built map of definitions sized to a budget (source 21), compact vector codes (sources 15-17) over
   notes and past sessions. A compiled helper is a separate program a piece calls, with a Python fallback
   (Asked of Max, 4), and it must beat the fallback by a measured factor on one of Max's real repos.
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
8. **lab**: straight experiments. Text as images with searched settings (source 19, finding 11's 2.5 ceiling),
   notations against the 40% ceiling (finding 11), anything that may well fail. A lab piece never enters a
   preset; it is promoted to another family only by a receipt.

## How a stackable is proven (no row, no place in a preset)

1. Its selftest passes; the gate's three checks pass; `--map-check` passes; `--stacks` runs.
2. A preset that adds it, and the same preset without it (`--arm <preset>~<piece>`), on the same task, model
   and machine, at least three runs a side. Tasks that run anywhere: `read-task/wide-exam.toml`,
   `read-task/wide-resume-exam.toml`, `recall-exam.toml`. Long work is proven on Max's PC
   (`long-task/`, C:/Autotrade.3) before a preset takes the piece.
3. The verdict is `benchGHM.py --rent`'s: RECEIPT only when every run without it cost more than every run with
   it. Anything else is "no receipt yet" or COSTS. Rows from another machine are another round.
4. Quality: the right-answer rate may not fall (Asked of Max, 2), unless the piece is marked a bargain with its
   price (Asked of Max, 3). Report what no row measures (ticket 17 lists it) as not measured.
5. A second reader checks every number in the docstring against its source before the commit.

## Traps this session paid for

- A background bench and a second bench at once lose record lines: one bench at a time in a worktree.
- Work in a worktree (`git worktree add .claude/worktrees/<name> -b <name>`); the main folder refuses edits.
- A shell command whose text names the helper-terminal program is refused by the herdr guard: use the Edit tool.
- The layout guard allows a new page only under `workshop/vaults/` and note templates; a new root file is Max's.
- Guards refuse for a reason. Do not route around one; say what was refused and ask.
- Every code line shown to Max says where it runs: CLOUD (the session runs it), YOUR PC (PowerShell), or
  CLAUDE APP (Settings).
- Never put Max's name on words he did not type; quote him exactly or not at all.

## Asked of Max, not answered when this was written (the recommended answer to each is yes)

1. The model bargain means: the saving stacks should make the top model affordable (a lead on fable for about
   half the spend a lead on opus took)?
2. A piece is kept only if its right-answer rate over at least three runs is no lower than without it?
3. A piece may be kept as a marked bargain if it loses at most 1 right answer in 10 runs and saves at least 30%?
4. Hooks stay Python standard library; compiled code only as a separate program with a Python fallback and a
   measured 10x on a real repo?
5. Cards for 200 or more candidates, built in batches of 10, each batch proven or cut before the next?
6. Five new family folders: `index`, `recall`, `route`, `budget`, `lab`?
7. Screening in the cloud on sonnet, finalists on opus or fable, long work on the PC before a preset?
8. This page lives here?
