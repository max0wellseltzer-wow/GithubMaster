# SKILL Maestro: what the published evidence says (online research, 2026-10-18)

Scope: mechanisms for picking the right skills out of 669 SKILL.md folders, from the user's informal prompts, in
stdlib Python with Claude as an optional offline generator or online judge. I only report mechanisms that have
published evidence, and every claim carries a URL.

Labels used below:
- [READ]: I read the abstract or page myself (through WebFetch) and the number is quoted from it.
- [SNIPPET]: the number comes from a search-engine summary of the source, and I did not open the paper.
- [MINE]: my own arithmetic or inference, not from any source.
- [UNVERIFIED]: a plausible claim I could not confirm.

Maestro's own numbers (from the brief, not re-measured): on the 29-prompt frozen test half, the finder scores
top1 5, top3 7, top40 21, and Maestro scores top1 4, top3 7, top40 23. Claude triggered a skill 0 of 10 times
from descriptions alone, with 669 skills installed.

## 0. What the evidence says about Maestro's position

1. **Recall@40 is now the thing to protect. Top-1 is what a cheap reranker should fix.** The SkillSeek paper
   (BM25, then a bi-encoder, then a cross-encoder, then an agent) finds that reranker capacity "helps mainly when
   relevant skills are present in the candidate list but ranked low". The best first-stage depth was 20; going to
   50 or 100 cost 3.5-4.5%. [READ] https://arxiv.org/html/2609.38822
2. **The skill-graph PageRank reading is suspect.** A study close to our setting (690 skills, 117 realistic
   queries, hybrid lexical plus dense ranker) gives these results [READ] https://arxiv.org/abs/2608.06196:
   - A typed skill graph that replaced ranked results at a matched budget did significantly worse, by -11.2
     points (p = 0.0007).
   - 98.6% of graph edges joined skills the ranker had already surfaced together.
   - About 73% of the ranker's misses could not be reached through the graph at all.
   - Author-written queries overstated hit@5 by up to 44 points.

   Maestro's graph is "Pairs with" edges, not LLM edges, so this does not transfer one-to-one. It is still a
   reason to ablate the PageRank reading on the frozen half before keeping it.
3. **Body versus description is unsettled, and both sides have evidence.**
   - SkillRouter (about 80K skills, 75 queries): hiding the skill body cost 37-44 points of routing accuracy.
     [READ] https://arxiv.org/abs/2603.22455
   - SkillSeek: adding the first 800 characters of the body to the index cost 3.2%, and an LLM-generated
     4-tag profile helped (R@5 rose from 0.433 to 0.478 on 34K skills). [READ] https://arxiv.org/html/2609.38822

   Maestro already fuses both kinds of reading, so the open question is the fusion weight. That needs measuring,
   not a decision now.
4. **Loading every skill into the context does not help.** In a SkillSeek pilot, putting all 192 skills in the
   context scored 0.387 against 0.384 with no skills, and cost 59% more tokens. In Demystifying Agent Skills,
   "actual-use precision" with the full pool in context fell from 29.6% at 5 skills to 3.3% at 100.
   [READ] https://arxiv.org/html/2609.38822 and https://arxiv.org/html/2608.14036

   This matches our 0/10 trigger result. Claude Code also drops descriptions when the listing goes over its
   budget, which is 1% of the context window. It drops the least-invoked skills' descriptions first.
   [READ] https://code.claude.com/docs/en/skills (section "Skill descriptions are cut short")

## (a) The mechanisms, ranked (best expected value per unit of cost first)

### M1. Synthetic queries per skill, generated offline (doc2query / Re-Invoke / Toolshed), filtered
- **What it is.** Once, offline, Claude writes 5-10 short, informal user requests per skill, in the user's register
  ("make X buildable", "is this real", "why does Y keep failing"). These are appended to the skill's index
  document as a separate field, or indexed as their own documents that map back to the skill.
- **Evidence.**
  - Re-Invoke, a training-free method that generates synthetic queries per tool and extracts intent at query
    time, reports a +20% relative gain in nDCG@5 for single-tool retrieval and +39% for multi-tool on ToolE.
    [READ] https://arxiv.org/abs/2408.01875
  - Toolshed enriches each tool document with hypothetical questions and key topics, and transforms the query.
    It reports absolute Recall@5 gains of +46% (ToolE single), +56% (ToolE multi) and +47% (Seal-Tools). The
    abstract does not split this gain by component. [READ] https://arxiv.org/abs/2410.14594
  - Doc2Query with BM25 gained about 15%, and MS MARCO R@1000 went from 85.3 to 89.3. [SNIPPET]
    https://arxiv.org/abs/1904.08375
  - Doc2Query-- shows that unfiltered generated queries hallucinate. Filtering out the worst ones gave up to +16%
    and a 33% smaller index. [SNIPPET] https://arxiv.org/abs/2301.03266
- **Stdlib implementation.**
  1. `gen_queries.py` writes a prompt file per skill (name, description, the first 60 lines of the body, and 10
     real the user prompts as style examples, taken from the dev half ONLY).
  2. Claude fills `synthetic_queries.jsonl` once.
  3. Filter: keep a query only if the current BM25 ranks its own skill in the top 10 against the other 668. This
     is a Doc2Query-- style self-consistency filter.
  4. Index the surviving queries as a fourth reading, fused by RRF or by max-sim over the skill's queries.
- **Expected effect** [MINE]. The largest gain should come on informal prompts with vocabulary mismatch:
  top3 +2-5 and recall@40 +2-4 on 80 probes. Top1 should rise a little.
- **Cost.** One offline Claude pass, about 669 × 300 output tokens. Generated text must be regenerated when a
  skill changes (keep a hash per skill).
- **Proof on about 80 probes.** Freeze the probes before generating anything. Generate with dev-half examples
  only. Compare paired on the test half: recall@40 by a paired randomization test, top1 and top3 by exact
  McNemar (see M14).
- **Leak guard.** No probe text, and no paraphrase of one, may appear in the prompt Claude sees while
  generating.

### M2. A cheap listwise rerank of the top 20-40 by Claude (the judge), with pool order randomised
- **What it is.** Claude already judges the 40-skill pool. Make that step an explicit listwise rerank:
  - Show the candidates in shuffled order.
  - Show each one's description plus its 3 best synthetic queries.
  - Ask for an ordered top-5, with one line of evidence each.
- **Evidence.**
  - SkillSeek: a cross-encoder reranker over the top 20 lifted R@5 from 0.391 to 0.433 on 34K skills (0.478
    with tag profiles), and helped more on the large pool than on the small one. [READ]
    https://arxiv.org/html/2609.38822
  - SkillRouter: a two-stage retrieve-and-rerank pipeline reached 74.0% Hit@1. [READ]
    https://arxiv.org/abs/2603.22455
  - Anthropic's contextual retrieval: adding a reranker cut failed retrievals from -49% to -67% (top-20 failure
    rate 2.9% to 1.9%). [READ] https://www.anthropic.com/news/contextual-retrieval
  - Counter-evidence. On ToolRet, LLM and cross-encoder rerankers gave "limited or even negative" gains without
    task instructions (MonoT5 went from 33.83 to 28.92), and gpt-3.5 RankGPT was below the dense retriever
    alone. [READ] https://arxiv.org/html/2503.01763

  The lesson is to give the reranker the task framing and good candidate text.
- **Implementation.** No retrieval code changes. The judge prompt gets a fixed rubric and shuffled order.
  Position bias in LLM list judging is well documented (Maestro already has a list-position-bias skill). Run two
  shuffles and keep the skills that are stable across both. [MINE]
- **Expected effect** [MINE]. This is the main lever for top1 and top3. Recall@40 is unchanged by construction.
- **Cost.** One Claude call per task, which is already being paid.
- **Test.** On the frozen half, measure top1 and top3 of the judge's ordered list against the fused order,
  paired, with exact McNemar.

### M3. Learn the fusion weights from the probes: convex combination vs RRF, few parameters
- **What it is.** Maestro uses weighted RRF. Bruch et al. find these points [SNIPPET]
  https://arxiv.org/abs/2210.11934:
  - A convex combination of min-max normalised scores beat RRF in and out of domain.
  - RRF is sensitive to k, which contradicts earlier claims.
  - The single CC weight "needs few training examples" to tune.

  Original RRF fixed k = 60 in a pilot and never tuned it. [SNIPPET]
  https://plg.uwaterloo.ca/~gvcormac/cormacksigir09-rrf.pdf

  A tool-search hybrid measured on 2,700 queries over 270 tools found 0.2·BM25 + 0.8·TF-IDF best: top1 21% vs
  14% for BM25 alone, top5 90% vs 87%, with alpha 0.1-0.2 flat. [READ]
  https://stackone.com/blog/mcp-tool-search-bm25-tfidf-hybrid/
- **Implementation.**
  - Min-max normalise each reading within the top 200.
  - Grid-search 2-3 weights (a simplex grid of step 0.1) on the dev half, maximising MRR. MRR is smoother than
    top1 on small n.
  - Fix the weights, then test once.
  - Keep the parameter count at 3 or fewer. With about 40 dev prompts, more knobs overfit.
- **Expected effect** [MINE]. Small, top1 +0-2. The cheapest ablation to run.
- **Test.** Paired randomization test on MRR on the test half. Report the dev-to-test drop as an overfitting
  check.

### M4. Ablate, then probably cut or demote, the PageRank graph reading
- **Evidence.** See section 0.2: graph neighbours lost -11.2 points against ranked results at a matched budget,
  over 690 skills. [READ] https://arxiv.org/abs/2608.06196

  The positive graph evidence is for dependency structure: Graph RAG-Tool Fusion reports a +71.7 point mAP@10
  gain on ToolLinkOS, where tools have 6.3 dependencies each. [SNIPPET] https://arxiv.org/abs/2502.07223
  COLT's collaborative tool-set learning raised COMP@3 on ToolBench I2 from 29.77 to 51.97, but it needs
  training data. [READ] https://arxiv.org/html/2405.16089v2
- **Implementation.** Run with and without the graph reading, and with the graph used only to fill positions
  31-40 ("completion" slots, COLT-style) instead of being fused into the ranking.
- **Expected effect.** Possibly a top1 gain from removing noise (Maestro's top1 4 vs the finder's 5 is the
  hint). [MINE]
- **Test.** Three arms on the same probes. Measure recall@40 and top1, paired.

### M5. Query-by-example from past runs (Tool2Vec idea) as the "opening book", done properly
- **What it is.** Represent each skill also by the real prompts where it was rated useful. Score a new prompt by
  TF-IDF cosine against those past prompts (k-NN), then vote.
- **Evidence.** Tool2Vec builds tool embeddings from usage queries instead of descriptions. It reports Recall@K
  gains of up to +27.28 on ToolBench and +30.5 on ToolBank. [SNIPPET] https://arxiv.org/abs/2409.02141
- **Implementation.**
  - kNN over a ratings ledger, k = 5, with a cosine threshold.
  - The vote is weighted by similarity times (useful - wrong).
  - It enters the fusion as a reading that is silent when no neighbour passes the threshold. This prevents
    cold-start noise.
- **Expected effect** [MINE]. With about 30 ratings it will be silent on most probes. Its value grows with the
  ledger. Exposure to the probes would be fatal: the ledger must NEVER contain test-half prompts.
- **Test.** Time-split: only ratings dated before the probe was written may vote. Report coverage (the share of
  probes where it fires) plus accuracy when it fires.

### M6. An LLM-written profile per skill: 3-5 typed tags plus a "use when" line (doc enrichment)
- **Evidence.**
  - SkillSeek's offline LLM 4-tag profile (file type, primary operation, two secondaries) beat name plus
    description (-2.2% without it), and beat adding the raw body. [READ] https://arxiv.org/html/2609.38822
  - In a BM25 routing test over 20,000 real SKILL.md files, skills with clean routing metadata (a description of
    30 characters or more, with trigger language like "Use when…") reached hit@1 88.5% against 82.6% for
    defective ones. [READ] https://arxiv.org/html/2608.08453v1
  - EasyTool's rewriting of tool documentation into concise, standardised form improved agent tool use. No
    retrieval metric was reported. [SNIPPET] https://arxiv.org/abs/2401.06201
- **Implementation.** Generate `profile` in the same offline Claude pass as M1. Index it as a field of the
  TF-IDF reading. Also run a lint for missing or short descriptions and missing "Use when" wording.
- **Expected effect** [MINE]. A modest top1 and top3 gain, plus better native triggering (M9).
- **Test.** Same paired protocol. Also re-run the 10-prompt native trigger test before and after.

### M7. Query rewriting and intent splitting at query time (Re-Invoke intent extraction, Toolshed query planning)
- **What it is.** the user's prompts carry meta-noise ("use your full array of /skills", "most fascinating
  approach"). Claude (the session model, at no extra cost) rewrites the prompt into 1-3 plain intents. Retrieve
  per intent, then fuse by max or RRF across intents. This is Re-Invoke's multi-view ranking.
- **Evidence.**
  - Re-Invoke attributes part of its +20% and +39% nDCG@5 to intent extraction. [READ]
    https://arxiv.org/abs/2408.01875
  - ToolRet: adding a relevance instruction to the query helped every retriever, with BM25 going from 22.32 to
    36.46 nDCG@10. Caveat: those instructions were generated with knowledge of the gold tools, which inflates
    the gain. [READ] https://arxiv.org/html/2503.01763
  - CoHyDE warns that HyDE-style rewriting can hurt well-formed queries. [SNIPPET]
    https://arxiv.org/abs/2605.29271
- **Note.** Maestro rejected stripping meta words and rejected thesaurus expansion. LLM intent extraction is a
  different mechanism (semantic, not lexical), so it is not ruled out by those results. Keep the original query
  as one of the views so the method cannot do worse than the original on clean prompts.
- **Expected effect** [MINE]. Recall@40 +, top3 +, mostly on multi-part prompts.
- **Test.** Paired, and also split by prompt type (meta-heavy vs plain) as a pre-registered subgroup.

### M8. Two-level routing: family, then skill (AnyTool, MCP-Zero)
- **Evidence.**
  - AnyTool's hierarchical (category, then tool) retriever plus self-reflection gained +35.4% average pass rate
    over ToolLLM on ToolBench. That gain is end to end, not retrieval only. [SNIPPET]
    https://arxiv.org/abs/2402.04253
  - MCP-Zero's server-then-tool routing cut tokens by 98% on API-Bank "while keeping accuracy high". [SNIPPET]
    https://arxiv.org/abs/2506.01056
  - ToolRerank's hierarchy-aware component added only about +1.4 Recall@5. [SNIPPET]
    https://arxiv.org/abs/2403.06551
- **Stdlib implementation.**
  - Cluster the 669 skills into about 20-30 families (the existing tags, or k-means over TF-IDF).
  - Score families by the max and mean of their members.
  - Guarantee the top 3 families at least 4 slots each in the 40-pool. This is a diversity floor, not a hard
    gate.
- **Expected effect** [MINE]. Recall@40 and multi-skill completeness. Hard gating risks losing recall, so use it
  only as a floor.
- **Test.** Paired recall@40, plus COMP@40: the share of probes whose acceptable set is fully covered.
  https://arxiv.org/html/2405.16089v2

### M9. Make native triggering work: one always-visible router skill, and less listing noise
- **Evidence.**
  - Anthropic's Tool Search Tool on MCP evals improved Opus 4 from 49% to 74% and Opus 4.5 from 79.5% to 88.1%,
    with context use down 85%. The recommendation is to keep the 3-5 most-used tools loaded and defer the rest.
    [READ] https://www.anthropic.com/engineering/advanced-tool-use
  - RAG-MCP: retrieving tools first instead of listing all of them took selection accuracy from 13.62% to
    43.13%. [SNIPPET] https://arxiv.org/abs/2505.03275
  - Claude Code facts:
    - It drops descriptions over a 1% context budget, least-invoked skills first.
    - `skillOverrides` can set skills to `"name-only"`.
    - `disable-model-invocation: true` removes a description from the context.
    - `skillListingBudgetFraction` raises the budget.

    [READ] https://code.claude.com/docs/en/skills
- **Implementation.**
  1. Make Maestro (or skill-finder) the one skill whose description names the generic triggers ("which skills",
     "use your skills", "/skills", any multi-step build). Put the key use case first.
  2. Set rarely-invoked or niche skills to `name-only`, so the router's description and the core skills are
     never truncated.
  3. Optionally add a UserPromptSubmit hook that runs Maestro and injects its top-5 as context. This uses the
     harness's deterministic mechanism instead of relying on description triggering.
- **Expected effect.** The trigger rate goes from 0/10 toward the router being invoked on most matching
  prompts. [UNVERIFIED for skills specifically; the tool-search numbers above are for tools.]
- **Test.** Re-run the 10-prompt trigger test, extended to about 30 (should-trigger and should-not-trigger), as
  the docs recommend. Run it once per configuration, in a fresh session.

### M10. Diversity-aware pool filling (COLT "completeness")
- **What it is.** Many probes accept several skills. Instead of the raw top 40, fill the pool with an MMR-style
  rule that penalises near-duplicates (cosine over 0.8 to an already chosen skill).
- **Evidence.** COLT shows that semantic matching returns redundant tools. Modelling the tool set raised COMP@3
  on ToolLens from 54.23 to 80.50 (ANCE backbone, trained). [READ] https://arxiv.org/html/2405.16089v2

  The stdlib MMR variant is an untrained approximation. [MINE]
- **Expected effect.** Recall@40 and COMP@40 up. Top1 unchanged.
- **Test.** Paired COMP@40 and recall@40.

### M11. Thompson-sampling exploration over ratings (Beta-Bernoulli per skill × family)
- **Evidence.** Thompson sampling is a strong, simple baseline in ad and news selection. [READ, abstract level]
  https://papers.nips.cc/paper/2011/hash/e53a0a2978c28872a4505bdb51db06dc-Abstract.html
- **Implementation.**
  - Each skill gets Beta(1 + useful, 1 + wrong) per task family.
  - When choosing the last 3-5 pool slots, sample from that posterior, so unrated skills get shown sometimes.
  - This feeds the ratings ledger without starving new skills.
- **Expected effect** [MINE]. Nothing measurable offline. It improves the ratings data rate over weeks.
- **Test.** Not testable on frozen probes. Track the ledger's coverage of distinct skills over time.

### M12. Antibodies as score dampers, not hard holds
- **Why.** With about 30 ratings, a hard "hold out if wrong on a similar task" can remove the right skill on the
  next task.
- **Evidence (indirect).** Demystifying Agent Skills found that confusable distractors hurt offline
  identification while downstream success stayed stable. [READ] https://arxiv.org/html/2608.14036

  Turning negative evidence into a multiplicative damper (for example ×0.7 per wrong vote, with similarity
  over a threshold) is my design choice. [MINE]
- **Test.** Count probes where an antibody removed an acceptable skill (harm) and probes where it removed a
  wrong top1 (help). Exact McNemar on the two.

### M13. Index separate fields, and stop truncating good text
- **Evidence.**
  - SkillRouter: the body carries a lot of signal (-37 to -44 points without it). [READ]
    https://arxiv.org/abs/2603.22455
  - Name or path alone is poor: hit@1 26.7% vs 88.5% with descriptions. [READ]
    https://arxiv.org/html/2608.08453v1
- **Implementation.** BM25F-style per-field weights (name, description, profile, synthetic queries, body), tuned
  together with M3. Keep the weights to at most 3 free parameters.
- **Test.** As in M3.

### M14. Evaluation hygiene (not a mechanism, but it decides whether any of the above is real)
- **Sources.**
  - Use real prompts, never author-written ones: author-written queries overstated hit@5 by up to 44 points.
    [READ] https://arxiv.org/abs/2608.06196
  - For one-shot comparisons of two systems on the same items, McNemar has acceptable type I error, and the
    two-proportion test does not. [SNIPPET] https://web.engr.oregonstate.edu/~tgd/publications/dietterich-approximate-statistical-tests-nc1998.pdf
  - For graded metrics (MRR, recall@40), use a paired randomization test. Test disagreement grows below 50
    topics, and the randomization test is recommended. [SNIPPET]
    https://ir.webis.de/anthology/2009.sigirconf_conference-2009.82
- **Arithmetic** [MINE]:
  - Top1 5/29 has a Wilson 95% CI of about [7.6%, 34.5%]. The current 5 vs 4 is noise.
  - Exact McNemar (two-sided) needs lopsided discordant pairs, for example 6-0 (p = 0.031) or 8-1 (p = 0.039).
    7-1 gives p = 0.070, which is not significant.
  - On 80 probes, a top1 claim needs about 6 or more net swings in one direction.
- **Protocol.**
  - Keep a frozen test half that is touched once per mechanism. Tune on the dev half only.
  - Pre-register the metric and test before each look.
  - Report the dev-to-test gap.
  - Count every configuration tried (the selection cost, the user's finders discipline).
  - Interleaving is far more sensitive than A/B testing in click logs ([SNIPPET] Chapelle et al. 2012,
    https://dl.acm.org/doi/10.1145/2094072.2094078). It does not apply to offline labelled probes.

## (b) The three to build first

1. **M1 + M6 in one offline Claude pass (synthetic queries plus a "use when"/tag profile per skill, filtered).**
   This has the biggest published effects (Re-Invoke +20 and +39% relative nDCG@5; Toolshed +46 to +56 points
   R@5; SkillSeek's profile tags), and it targets Maestro's real failure: vocabulary mismatch between the user's
   informal prompts and the skill text. It costs one generation pass and zero runtime. It also improves native
   triggering, because the better "use when" text can go back into the descriptions.
2. **M4 + M3: ablate the graph, and re-fit the fusion with at most 3 weights on dev only.** This is nearly free.
   The closest published study (690 skills) says graph structure does not extend reach, and Maestro's top1
   regression suggests a noisy reading. It produces a cleaner baseline before anything else is stacked on it.
3. **M2 + M9: make the Claude judge a shuffled listwise reranker, and make the router reliably invoked (a
   router skill description plus `name-only` for the long tail, or a UserPromptSubmit hook).** Rerankers are
   where top1 and top3 gains come from once recall is high (SkillSeek, SkillRouter, contextual retrieval), and
   none of it matters if the router never fires (our 0/10; Anthropic's tool-search results).

## (c) What not to do

- **Do not train anything** (dense fine-tuning, MLC, COLT's graph learning, ToolGen tool tokens
  https://arxiv.org/abs/2410.03439) on about 30-80 labels. Those results rest on tens of thousands of training
  queries (ToolRet-train has 205K, [READ] https://arxiv.org/abs/2503.01763).
- **Do not widen the first stage further for its own sake.** SkillSeek's best k_init was 20, and 50 or 100 was
  worse. [READ] https://arxiv.org/html/2609.38822
- **Do not dump many skills into context and hope the model picks.** Full-pool use precision was 3.3% at 100
  skills, and loading all 192 skills gave no gain over none. [READ] https://arxiv.org/html/2608.14036 and
  https://arxiv.org/html/2609.38822
- **Do not add LLM-generated skill-relation edges.** They gave no gain over embedding neighbours, and the graph
  arm lost 11.2 points. [READ] https://arxiv.org/abs/2608.06196
- **Do not use unfiltered synthetic queries.** Doc2Query-- shows hallucinated expansions hurt. [SNIPPET]
  https://arxiv.org/abs/2301.03266
- **Do not let probes, or paraphrases of them, leak** into generation prompts, the ratings ledger, or hand
  pins. Do not write new probes yourself (the 44-point inflation).
- **Do not claim a top1 improvement from a 1-2 prompt difference** on 29 or 80 probes. Use exact McNemar and
  report the CI.
- **Do not apply HyDE-style rewriting as a replacement for the query.** Use it only as an extra view. HyDE can
  hurt well-formed queries. [SNIPPET] https://arxiv.org/abs/2605.29271

## Searched and not confirmed (status: open)
- The exact figures in Gorilla's retriever-aware training (BM25 vs oracle) were not retrieved.
  https://gorilla.cs.berkeley.edu/blogs/3_retriever_aware_training.html
- The Voyager skill-library ablation numbers were not retrieved. https://arxiv.org/abs/2305.16291
- The per-component ablation of Toolshed's gain was not seen (abstract only).
- The ToolLLM retriever table was not opened. A follow-up paper reports out-of-domain NDCG@1 of 15.84 for BM25,
  46.59 for Ada and 75.73 for ToolRetriever. [SNIPPET] https://arxiv.org/abs/2406.17465
- No source tests Claude Code skill triggering at 669 skills directly. The 1%-budget truncation is documented,
  but how it interacts with selection quality is not measured.
