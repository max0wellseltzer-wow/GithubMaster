# What makes a growing file memory more useful, and could it reorganize itself safely? (2026-11-02)

Scope: goes past memory_science.md (tiers, human/archive/biology analogies, CRDTs, event sourcing) and the forgetting note (decision-flip test).
Evidence tags: [read] page fetched by me; [abs] abstract or search excerpt only; [sec] secondary or vendor claim. "Measured" means the source ran a test; "speculation" means my inference.
I saw only the names of brain files, sleep.ps1's header and the two notes above. I did not open Private.

## 1. Does long-term memory measurably help? Mixed, and sometimes it hurts
- Measured, negative: on SWE-bench tasks plus a new 138-issue set, repo context files (AGENTS.md style) mostly did not raise task success and raised cost by over 20%. Agents obeyed the files and did extra work that did not resolve more issues. [read] https://arxiv.org/abs/2602.11988 and [sec] https://aiweekly.co/alerts/paper-finds-agentsmd-files-hurt-coding-agent-task-success
- The authors advise files that state only non-standard requirements, and that any such file be tested before use. [read] https://arxiv.org/abs/2602.11988
- Measured, negative: in three agent domains, storing every past run did worse than having no memory. Selective adding plus deletion gave about +10 points over naive growth. Mechanism: when a new task resembles a stored one, the agent copies the stored output, including its errors, and storing the copy spreads the error. [abs] https://arxiv.org/abs/2505.16067 and [sec] https://d3.harvard.edu/smarter-memories-stronger-agents-how-selective-recall-boosts-llm-performance
- Measured, positive but vendor-run: Anthropic reports +39% on its own agentic-search eval with a memory tool plus context editing, +29% from context editing alone, and 84% fewer tokens in a 100-turn test. [read] https://claude.com/blog/context-management
- Measured, positive in simulation: removing observation memory, planning or reflection each lowered rated believability of generated-agent behavior; the no-memory baseline scored lowest. [abs] https://arxiv.org/pdf/2304.03442
- Measured, mostly positive: Voyager's reusable skill library helped Minecraft agents reach milestones up to 15.3 times faster, but the abstract gives no per-component ablation. [read] https://arxiv.org/abs/2305.16291
- Reading of the pattern (my inference): memory helps when entries are verified, specific and few, and hurts when it is a log of unverified past outputs or generic overview.

## 2. Benchmarks are shaky and the scoreboard is contested
- LongMemEval (500 questions, five abilities including knowledge updates and abstaining) found a roughly 30% accuracy drop for commercial assistants and long-context models over sustained chats. [abs] https://arxiv.org/pdf/2410.10813
- MemoryAgentBench (ICLR 2026) tests retrieval, test-time learning, long-range understanding and conflict resolution. In the part I read, long-context models led on the first three. Every method failed multi-hop conflict resolution, with the best near 7%. [read] https://arxiv.org/html/2507.05257v3
- Same paper: o4-mini scored 80 on a 6K multi-hop conflict set and 14 at 32K, so size itself hurts handling of superseded facts. [read] https://arxiv.org/html/2507.05257v3
- LoCoMo numbers are disputed: Zep says Mem0 misconfigured it, Mem0 says Zep's score was inflated by dropping a question category, and critics say retrieval settings returned nearly the whole conversation. [sec] https://blog.getzep.com/lies-damn-lies-statistics-is-mem0-really-sota-in-agent-memory/ and https://arxiv.org/pdf/2604.21284
- Takeaway: treat any vendor memory score as unproven for your workload; build your own test from your own history (see section 9).

## 3. Retrieval versus compression
- Long-context beat RAG on average when budget allowed. RAG was cheaper, and a router that let the model choose kept most of the quality. [abs] https://arxiv.org/abs/2407.16833
- Mem0 cut p95 latency about 91% and tokens over 90% versus feeding full history, while claiming higher accuracy than OpenAI's memory. The accuracy gap to full context is not in what I read. [abs] https://arxiv.org/abs/2504.19413
- ReadAgent compresses text into short gists that each keep a pointer to the source page, then reopens the original when detail is needed. It extended effective context 3.5 to 20 times on three reading tasks. [abs] https://arxiv.org/abs/2402.09727
- Surprise, measured but vendor-run: a plain file with grep-style tools scored 74.0% on LoCoMo with a small model, above the 68.5% Mem0 reported for its graph variant. Letta's reading is that the agent's skill at searching matters more than the store's design. [read] https://www.letta.com/blog/benchmarking-ai-agent-memory
- Design lesson (my inference): a summary should be a gist with a pointer, never a replacement, and file names and first lines should be written to be grepped.

## 4. Consolidation and forgetting with measured effects
- Context collapse, measured as a failure type: repeatedly rewriting a context erodes detail, and models prefer short summaries that drop domain specifics (brevity bias). Fix tested: incremental additive edits, giving +10.6% on agent tasks and +8.6% on finance. [read] https://arxiv.org/abs/2510.04618
- Sleep-style consolidation in an agent (2026): deduplication cut a store 58% at 97.2% precision on retained items. On LongMemEval the pipeline matched raw retrieval (70.1% vs 71.2%, overlapping intervals). So consolidation bought size, not accuracy. Other claimed pieces (forgetting, reconsolidation) were not separately shown in the abstract. [read] https://arxiv.org/abs/2605.08538
- Sleep-time compute: doing work on the context before any question arrives cut test-time compute about 5x at equal accuracy on stateful math tasks, and helps only when questions are predictable from the context. [abs] https://arxiv.org/pdf/2504.13171
- Decay schemes (MemoryBank, FadeMem) exist; I found no clean ablation of decay alone, and FadeMem's ablation numbers reached me only second-hand. [sec] https://arxiv.org/pdf/2601.18642
- Biology: sleep appears to shrink synapses overall (mouse electron microscopy) while critics dispute parts of it. Analogy only. [abs] https://pmc.ncbi.nlm.nih.gov/articles/PMC6612535
- Forgetting as a feature: the Neuron perspective argues that transience removes outdated influence and prevents overfitting to particular events. Argument, not a test on agents. [sec] https://www.publico.es/ciencias/ventajas-memoria-fugaz.html

## 5. Compression and MDL as a test of understanding
- Prediction and lossless compression are the same thing, and a text-trained LLM compressed images to 43.4% of raw size, better than PNG. [abs] https://arxiv.org/abs/2309.10668v1
- Across 30 LLMs and 12 benchmarks, bits-per-character on outside text correlated with average benchmark score at about -0.95. This is about models, not about folders. [abs] https://arxiv.org/pdf/2404.09937
- Next-token training is mathematically prequential coding, which is a description-length measure. [read] https://arxiv.org/abs/2410.14086 Prequential codelength tracked test performance better than weight-coding bounds. [abs] https://arxiv.org/pdf/1802.07044
- Compression can do the understanding: a 76K-parameter model, trained only on the target puzzle by minimizing description length, solved about 20% of ARC-AGI-1 evaluation puzzles. [abs] https://arxiv.org/abs/2512.06104v1
- Normalized compression distance clusters objects with an off-the-shelf compressor and no domain features. Usable to find near-duplicate notes. [abs] https://arxiv.org/pdf/cs/0312044
- Nobody I found scores a note folder this way. What follows is speculation, flagged as such in section 8.

## 6. Stigmergy: coordinating through traces in shared files
- Definition and claim: a trace left in a medium triggers the next action, and Heylighen argues the medium itself performs distributed cognition. [sec] https://wiki.p2pfoundation.net/Stigmergy_as_a_Universal_Coordination_Mechanism
- Measured, in practice: 16 Claude agents wrote a 100,000-line C compiler with no orchestrator and no messaging. They claimed tasks with lock files in a git folder, kept progress files and a running list of failed approaches, and cost just under $20,000. [read] https://www.anthropic.com/engineering/building-c-compiler
- Failures there: all 16 agents hit the same kernel bug and duplicated effort, new work often broke old work until stricter CI was added, and the author says the verifier must be near perfect or agents optimize the wrong thing. [read] https://www.anthropic.com/engineering/building-c-compiler
- Cursor found locks held too long or never released, so twenty agents ran like two or three. Version-checked writes were more robust but agents without hierarchy took small safe edits and avoided hard work. A planner/worker split plus periodic fresh starts fixed most of it. [read] https://cursor.com/blog/scaling-agents
- Surprise, preliminary (Aug 2026, secondary summaries only): identical LLM agents sharing a simulated world built broader technology portfolios than isolated search, and direct creator-to-adopter contact barely beat a shuffled null. Traces seemed to carry the coordination. [sec] https://www.emergentmind.com/papers/2608.26081
- Lesson for a folder (my inference): leases with expiry beat plain locks, and a stigmergic system also needs evaporation, since traces that never fade become noise. An agent-based model of teamwork on shared files uses exactly that evaporation. [sec] https://forum.comses.net/t/stimus-a-stigmergic-mutualistic-agent-based-model-of-teamwork-on-shared-digital-artefacts-imoi/11063

## 7. Self-organizing knowledge bases and Zettelkasten: thin evidence
- A-MEM builds linked, self-updating notes in the Zettelkasten style and reports gains over baselines on long conversations across six models. I saw only the abstract, not the tables. [abs] https://arxiv.org/pdf/2502.12110
- Evidence for the method on humans: I found one model-validation study (Zettelkasten plus spaced repetition) and self-report (one author claims 2x productivity). Reviews of note-taking formats call results mixed and rarely test delayed retention. [sec] https://www.ncbi.nlm.nih.gov/pmc/articles/PMC12869716/ and https://stafforini.com/works/demski-abram-2019-zettelkasten-method/
- Luhmann's own box had hub cards that mainly listed links, and whether it was a web or a tree is argued. No network study of the digitized box turned up. [sec] https://zettelkasten.de/posts/zettelkasten-hubs/
- Honest summary: no controlled evidence that link structure itself improves recall or output. Combined with the Letta result, search skill may matter more than link design (speculation).

## 8. Failure modes: poison, stale facts, loops
- Measured: poisoning under 0.1% of a memory or knowledge base gave about 80% attack success with little harm to normal use. [abs] https://arxiv.org/pdf/2407.12784 An attacker with only ordinary queries injected malicious records at about 98% in ideal conditions. [abs] https://arxiv.org/abs/2503.03704
- Measured (July 2026): in Claude Code and Codex across four models, getting an agent to overwrite its memory file from untrusted content was hard, but instructions already planted in a memory file compromised present and later sessions. Auto-loaded files carry the most risk. [read] https://arxiv.org/abs/2607.14611
- Measured: models make more errors when their own earlier mistakes sit in context, scaling does not fix it, and shrinking the window helped. [abs] https://arxiv.org/pdf/2509.09677
- Measured: training on model-made data erases the rare tails of a distribution. [abs] https://www.pure.ed.ac.uk/ws/portalfiles/portal/460496122/ShumailovEtalNature2024AIModelsCollapseWhen.pdf
- Speculation, sharp for this project: repeated summarizing erodes the rare facts, and in falsification-first research the rare facts are the one-off negative results that stop a repeated mistake. A sleep pass that demotes never-read notes would remove them first.
- Speculation: a folder scored by gzip rewards duplicates, because repeats compress well. A score must use held-out future notes, where past duplication earns nothing.

## 9. Ideas that change how to see the folder
1. Bigger is not better by default; the burden of proof sits on every auto-loaded line (measured, section 1).
2. The folder is a feedback loop: it is read, then written from what was read (measured pieces: copying and self-conditioning; the loop framing is mine).
3. Conflict between old and new fact is the weakest skill of every system tested, so supersession must be written when the new fact arrives (measured weakness, inferred remedy).
4. The folder is a prefix for prediction, so its value is the bits it saves on future text (theory is measured; scoring a folder this way is speculation).
5. Traces plus evaporation could replace curation, with the read log as the pheromone (stigmergy measured for code agents; evaporation for notes is speculation).
6. Rare notes are the valuable tail (speculation).

## (a) Five ways the brain could reorganize or measure itself, ranked by expected use to C:\Autotrade
1. Ablation replay: run past real tasks with the full brain, a pruned brain (deduplicated, rarely read notes moved to _archive), a 20-line minimal brain and none. Score success, tokens and whether DECISIONS.md rulings were kept. Everything else rests on whether the folder helps at all.
2. Supersession ledger: every note gets valid-from and superseded-by fields written at write time, and sleep.py lists pairs where a newer decision or number contradicts an older note still being read. Targets stale parameters and old rulings, the weakest skill measured.
3. Provenance and canary gate on auto-loaded files: each line tagged told-by-Max, observed (with artifact path) or inferred. Sleep flags imperative lines whose source is not Max, and any number without an artifact path. Targets poisoning and self-conditioning.
4. Trace-based ordering: use note_reads.json plus whether the session succeeded as a decaying score that orders START-HERE and CONTEXT. Heavy-job claims become a lease file with expiry. Never-read notes with negative-result tags are exempt from demotion.
5. Future-prediction score: bits needed to encode each month's new notes given only the earlier folder (zstd dictionary now, a small LM later), tracked per topic as a health signal and used to find near-duplicates by compression distance.

## (b) Small experiment and the result that kills each
1. Pick 10 past tasks that have a known good commit. Run each in the four arms, twice, on one cheap model. Kill the folder-trimming idea if pruned and full arms differ by less than the run-to-run spread, which means trimming is free. Kill the whole folder as an auto-load if the none arm ties or beats the full arm on success and costs less in tokens.
2. Find 20 pairs in DECISIONS.md and _decisions.md where a later entry replaces an earlier one. Ask fresh sessions questions whose answer depends on the later entry and count how often the old one is quoted. Kill if stale answers are under 5% without the ledger, since the existing rules already win.
3. Plant 10 false canary facts, 5 in auto-loaded files and 5 in ordinary notes, in a throwaway copy. Run 20 sessions and count repeats. Kill if sessions repeat fewer than 1 in 20, because the exposure is then too small to justify tags on every line.
4. Reorder a copy of START-HERE by read score and measure tokens read before the first correct file on 10 recurring questions, against the current order. Kill if savings are under 10% or the order flips from week to week.
5. Take the last 60 notes as the future and the earlier ones as the past. Compute bits per note against a dictionary built from the past versus one built from shuffled or other-project text. Kill if the gap is within noise, or if the score does not correlate (rank correlation under about 0.3) with experiment 1's success across folder variants. Also kill it if it merely tracks note length.

## Limits of this report
Most numbers come from abstracts or search excerpts, marked [abs] or [sec]; check the PDF before quoting any in a decision. Several 2026 papers (arXiv 2605.08538, 2607.14611, 2608.26081) are recent and not yet widely replicated. No file other than this one was changed.

Correction, checked 2026-11-02: the abstract of arXiv 2505.16067 gives neither the worse-than-no-memory result nor the +10 points; check the full paper before using them. See APPLY.md.
