# Beyond keywords: published mechanisms for SKILL Maestro (2026-10-18)

Scope: tool/skill selection for an agent over a library of ~690 skills, where BM25/TF-IDF + RRF got the right
first pick on about 4/29 held-out real prompts. Every claim carries a URL. Grades: **[V]** = the number or
mechanism was read this session in the abstract or a search summary of the source; **[S]** = from a
secondary summary only; **[M]** = from memory, URL not re-fetched this session (treat as unverified).
Nothing here was replicated by us.

## 1. Why keywords fail here (the base rate)

- **ToolRet** (Findings of ACL 2025): 7.6k retrieval tasks over 43k tools; IR models strong on MTEB/BEIR
  "struggle significantly"; best ~33.8 NDCG@10 without instructions, ~47.2 with; query-to-tool ROUGE-L only
  0.06 vs 0.27-0.34 on normal IR benchmarks; swapping oracle tools for retrieved ones cut GPT-3.5 pass rate on
  ToolBench-G1 from 62.0% to 50.6% [S]. https://arxiv.org/abs/2503.01763
  *Maestro:* our 4/29 is the expected result, not a tuning bug - prompts and SKILL.md descriptions share almost
  no words, so the fix must change *what is indexed* or *how the choice is made*, not the ranking formula.
- **LiveMCPBench** (2025): 70 servers, 527 tools, 95 tasks; retrieval errors are "nearly half of all failures";
  best model 78.95%, most 30-50% [V]. https://arxiv.org/abs/2508.01780
  *Maestro:* report Maestro failures split into "right skill never surfaced" vs "surfaced but not picked" - they
  need different fixes.
- **RAG-MCP** (2025): retrieving tool descriptions before the prompt raised selection accuracy 13.62% -> 43.13%
  and cut prompt tokens >50%; an MCP "needle-in-a-haystack" stress test shows accuracy falling as the pool grows
  [V]. https://arxiv.org/abs/2505.03275
  *Maestro:* build the same stress test: plant one correct skill among N=50/200/690 decoys and plot pick rate vs N.
- **Anthropic Tool Search Tool** (`defer_loading`): tools kept out of context and found on demand (regex or BM25,
  or custom); Anthropic reports Opus 4 49% -> 74% and Opus 4.5 79.5% -> 88.1% on its MCP evals, ~85% fewer tokens
  [S, vendor-internal evals]. https://www.anthropic.com/engineering/advanced-tool-use ,
  https://platform.claude.com/docs/en/agents-and-tools/tool-use/tool-search-tool
  *Maestro:* the gain comes from the model reading a short candidate list, not from BM25 being good - so the
  retriever's job is recall@20, and the LLM does the pick.
- **Agent Skills progressive disclosure**: name+description always visible, SKILL.md loaded when relevant,
  scripts executed rather than read [V/S]. https://www.anthropic.com/engineering/equipping-agents-for-the-real-world-with-agent-skills
  *Maestro:* capability cards are the missing middle layer between the one-line description and the full SKILL.md.

## 2. Retrieval that changes what is indexed (index-side and query-side rewriting)

- **Re-Invoke** (Google, Findings of EMNLP 2024): at index time, an LLM writes a diverse set of synthetic user
  queries per tool document; at query time, an LLM extracts the underlying intent(s); ranking is multi-view over
  intents, no training [V]. https://arxiv.org/abs/2408.01875
  *Maestro:* generate 10-20 "how a real person would ask for this" queries per skill and index those, and turn
  each prompt into 1-3 intents before matching - this attacks the 0.06-overlap problem directly.
- **Tool2Vec** (2024): a tool's vector is the centroid of embeddings of real queries that used it, not of its
  description; plus a ToolRefiner reranker and a multi-label classifier; up to +27.28 Recall@K on ToolBench,
  +30.5 on ToolBank [V]. https://arxiv.org/abs/2409.02141
  *Maestro:* we have transcripts of Max's real prompts and which skills were then used (demand-scan); index each
  skill by those prompts (leave-one-out on the dev set to avoid leakage).
- **Toolshed / Advanced RAG-Tool Fusion** (2024/25): enriched tool documents (pre-retrieval), query decomposition
  and rewriting (intra), rerank + self-reflection (post); +46/+56/+47 points recall@5 on ToolE single, ToolE multi,
  Seal-Tools [V]. https://arxiv.org/abs/2410.14594 . Follow-up **Graph RAG-Tool Fusion** adds traversal of
  tool dependencies: +71.7% / +22.1% mAP@10 over naive RAG on ToolLinkOS / ToolSandbox [S].
  https://arxiv.org/abs/2502.07223
  *Maestro:* the three-stage split is a clean architecture for our pipeline; decomposition matters because many of
  Max's prompts ask 3-5 things.
- **COLT** (2024): retrieval should return a *complete* set, not redundant near-duplicates; graph learning over
  query-scene-tool bipartite graphs; BERT-mini + COLT beats BERT-large [V/S]. https://arxiv.org/abs/2405.16089
  *Maestro:* add a "coverage" metric - does the top-k cover every question in the task card - and penalise
  near-duplicate skills (we have many lens/view variants).
- **Tool documentation enables zero-shot tool use** (Hsieh et al. 2023): documentation-only prompts match
  few-shot demos on existing benchmarks and beat demos-without-docs on a new set with hundreds of APIs [V].
  https://arxiv.org/abs/2308.00675
  *Maestro:* evidence that *what a card says* drives correct use; it justifies spending effort on card quality.

## 3. Search and hierarchy over the choice (beyond one-shot ranking)

- **ToolLLM / DFSDT** (ICLR 2024): depth-first search decision tree over tool-call paths, with backtracking and
  pruning instead of a single ReAct chain; DFSDT beats ReAct for all models on ToolBench pass and win rates
  (ToolLLaMA ~57-77 vs ~25-33 per group, per-group table) [S]. https://arxiv.org/abs/2307.16789
  *Maestro:* treat the pick as a search: if the first skill's probe fails its precondition, backtrack to the next
  candidate instead of stopping.
- **AnyTool** (ICML 2024): hierarchical retriever over 16k+ APIs (category -> tool -> API agents), a solver, and
  a self-reflection loop that reactivates on failure; +35.4% average pass rate over ToolLLM on ToolBench; also shows
  the earlier eval protocol inflated pass rates [V]. https://arxiv.org/abs/2402.04253
  *Maestro:* group 690 skills into ~30 families (statistics, git/landing, perception lenses...) and route
  family-first; and adopt their warning - check our own grading protocol can fail.
- **MCP-Zero** (2025): the agent *writes* a structured tool request ("server: ..., tool: ...") when it needs a
  capability; coarse-to-fine server-then-tool retrieval; iterative re-request; -98% tokens on APIBank at "high
  accuracy"; 308 servers / 2,797 tools [V]. https://arxiv.org/abs/2506.01056
  *Maestro:* this is our task card, already shown to work - the AI describes the capability it needs in the
  card's vocabulary, so query and index speak the same language.
- **ToolNet** (2024): tools as a weighted directed graph of observed transitions; the LLM walks successors;
  thousands of tools at moderate token cost, resilient to tool failure [V/S].
  https://arxiv.org/abs/2403.00839
  *Maestro:* mine "skill A was followed by skill B" from transcripts; after the first pick, propose successors
  (pre-register -> forward-score, backtest-verdict -> deflated-sharpe).
- **Gorilla** (NeurIPS 2024): retriever-aware training (the model learns retrieved docs may be wrong); AST-match
  evaluation that can measure hallucinated API calls [V/S]. https://arxiv.org/abs/2305.15334
  *Maestro:* score a Maestro answer structurally (did it name an existing skill and a valid flag?) so
  "hallucinated skill" is a separate counted failure.

## 4. Skill libraries that learn from use

- **Voyager** (2023): growing library of executable code skills, indexed by description, written and kept only
  after self-verification; 3.3x more unique items, up to 15.3x faster milestones; library transfers to new worlds
  [V]. https://arxiv.org/abs/2305.16291
  *Maestro:* a skill earns "trusted" only after a verified successful use - matches our receipts idea.
- **ExpeL** (AAAI 2024): agent distils natural-language *insights* from successes and failures, recalls them at
  inference; beats ReAct/Act on HotpotQA, ALFWorld, WebShop [V/S]. https://arxiv.org/abs/2308.10144
  *Maestro:* store per-skill lessons ("calibration-check needs outcomes, not just prices") and show them on the
  card at pick time.
- **Agent Workflow Memory** (ICML 2025): induces reusable workflows from past trajectories; +24.6% / +51.1%
  relative success on Mind2Web / WebArena; online AWM gains 8.9-14.0 points as train-test gap widens [V].
  https://arxiv.org/abs/2409.07429
  *Maestro:* save multi-skill *recipes* (task kind -> ordered skills), retrievable as a unit.

## 5. Contracts, types and preconditions

- **Synquid** (PLDI 2016, older than the window but the clearest mechanism): synthesis from refinement types;
  specs decompose into component specs, candidates checked by subtyping, backtrack on failure [V].
  https://arxiv.org/abs/1510.08419
  *Maestro:* give each card a typed signature (input kind -> output kind) and refuse compositions whose types do
  not connect; this is a hard filter keywords cannot provide.
- Design-by-contract itself has no 2022-2026 tool-selection paper we found [unverified gap]; the closest published
  evidence is Hsieh (docs drive use) and MCP-Zero (structured requests). Our "testable preconditions + probe
  command" is therefore a new combination, to be measured, not assumed.

## 6. Execution-based selection ("try, then judge")

- **CodeT** (ICLR 2023): generate candidates and tests, run them, pick by *dual execution agreement* (passes many
  tests AND agrees with many other candidates); HumanEval pass@1 65.8%, +18.8 points over code-davinci-002 [V].
  https://arxiv.org/abs/2207.10397
  *Maestro:* run the top 3 skills' probes on the real subject; prefer the one whose output agrees with an
  independent check and passes the card's postconditions.
- **Self-consistency** (ICLR 2023): sample several reasoning paths, take the majority answer; large gains on
  GSM8K and others [M]. https://arxiv.org/abs/2203.11171
  *Maestro:* ask the picker 5 times with shuffled candidate order; disagreement = low confidence, ask for a probe.
- **LLM-as-judge biases** (Zheng et al. 2023): judges show position bias; swapping answer order gave consistency
  of 65.0% (GPT-4), 46.2% (GPT-3.5), 23.8% (Claude-v1) [S]. https://arxiv.org/abs/2306.05685 . A 2026 preprint
  finds high test-retest reliability (>0.95) can coexist with large position bias and recommends chance-corrected
  agreement (Cohen's kappa) [S, preprint]. https://arxiv.org/abs/2606.19544
  *Maestro:* when an LLM picks or grades, shuffle candidate order and count a pick only if it survives both
  orders; report kappa vs Max's labels, not raw agreement.

## 7. Informativeness: null contrast

- **Sanity Checks for Saliency Maps** (NeurIPS 2018): run the explainer on the trained model and on a
  randomised model; methods whose output barely changes are "independent of the model and data"; an edge detector
  looks like a saliency map [V]. https://arxiv.org/abs/1810.03292 ; critique and fixes (Smooth/Efficient MPRT):
  https://arxiv.org/abs/2405.02383
  *Maestro:* this is exactly our "tasting" idea, with a decade of evidence that visually-plausible outputs can be
  uninformative - and with the critique's warning that the similarity metric itself must be chosen carefully.
- **Metamorphic testing** survey (ACM CSUR 2018): verify outputs without an oracle via relations between
  transformed inputs and outputs [V]. https://doi.org/10.1145/3143561 (open copy:
  https://eprints.nottingham.ac.uk/51607)
  *Maestro:* each card can declare one relation ("shuffle the rows -> output unchanged"; "scale prices -> Sharpe
  unchanged"); a skill whose relation fails on the subject is not fit for it.
- **CheckList** (ACL 2020): behavioural test types - minimum functionality, invariance, directional expectation
  [M]. https://arxiv.org/abs/2005.04118
  *Maestro:* the three test types are a ready template for planted tests of Maestro itself.

## 8. Bandits for routing

- **RouteLLM** (ICLR 2025): routers trained on preference data choose strong vs weak model; >2x cost cut without
  quality loss; transfers to unseen model pairs [V]. https://arxiv.org/abs/2406.18665
- **Contextual bandits for LLM selection**: online selection without offline training (Poon et al. 2025)
  https://arxiv.org/abs/2506.17670 [V abstract]; dueling-bandit routing with posterior sampling from pairwise
  preferences https://arxiv.org/abs/2510.00841 [S]; multi-objective bandit routing (BaRP)
  https://arxiv.org/abs/2510.07429 [S].
- **Thompson sampling tutorial** (Russo et al.) [M]. https://arxiv.org/abs/1707.02038
  *Maestro:* per-(skill, question-kind) Beta posteriors are standard and sound; dueling feedback ("Max preferred A's
  output to B's") is a cheaper verdict than absolute grades. Caveat: with ~49 prompts and 690 arms, the posterior
  will be prior-dominated for months - priors must come from cards and probes, and the bandit only reorders a
  short list.

## 9. Protocols for humans + AIs

- **WHO Surgical Safety Checklist** (Haynes et al., NEJM 2009): 19 items, 8 hospitals, 7,688 patients; deaths
  1.5% -> 0.8%, complications 11.0% -> 7.0%; before/after design, not randomised [V].
  https://pmc.ncbi.nlm.nih.gov/articles/PMC2810011
- **Degani & Wiener, flight-deck checklists** (NASA CR-177549, 1990; Human Factors 1993): design guidelines -
  short, ordered by flow, do-then-verify vs read-do, designed so the crew need not rely on memory, culture and
  production pressure as failure causes [V/S]. https://ntrs.nasa.gov/citations/19910017830
  *Maestro:* the written protocol should be a short read-do card per phase (task card -> shortlist -> probe ->
  verdict), with a "pause point" before acting on a pick; the NEJM caveat (before/after, not RCT) also tells us
  to A/B the protocol, not just introduce it.

## 10. Ranked top-8 mechanisms to build

Each item: why it beats keywords / how to measure on the 49-prompt dev set (D) and planted tests (P). Primary
metric everywhere: top-1 and recall@5 against Max's labels, with a Wilson CI; any gain under ~6 prompts of 49 is
inside noise and must be called so.

1. **Task card -> capability-card matching (MCP-Zero + Re-Invoke intent extraction).** The AI rewrites the prompt
   into the cards' own fields (subject kind, question asked, output wanted), so query and index share vocabulary;
   ToolRet shows vocabulary mismatch is the core failure. D: top-1/recall@5 vs BM25 baseline, same prompts.
   P: 20 paraphrased prompts with zero word overlap with the target SKILL.md.
2. **Synthetic-query + real-query indexing (Re-Invoke, Tool2Vec).** Index each skill by 10-20 generated asks plus
   Max's real prompts that led to it. D: leave-one-out (a prompt never indexes its own label). P: hold out a
   whole skill family's real prompts, check generated queries alone still recall it.
3. **LLM pick over a high-recall shortlist (Anthropic tool search, RAG-MCP).** Retriever optimises recall@30;
   the model chooses, with order shuffled twice and a pick counted only if stable (Zheng et al.). D: recall@30 of
   the retriever and top-1 of the picker reported separately. P: needle test at N = 50/200/690.
4. **Typed signatures and testable preconditions as hard filters (Synquid, contracts).** Removes skills that cannot
   take the subject (needs a return series, got a text file). D: false-exclusion rate (label skill filtered out)
   must be 0-1 of 49. P: subjects of the wrong kind; Maestro must refuse or say NO FIT.
5. **Probe-and-agree execution (CodeT, DFSDT backtracking).** Run the top 2-3 probes on the real subject; keep the
   one that passes postconditions and agrees with an independent check; backtrack on failure. D: top-1 lift on the
   subset with runnable subjects, plus cost in seconds. P: plant a skill whose probe crashes on the subject.
6. **Null-contrast tasting (MPRT, metamorphic relations).** Flag UNINFORMATIVE when output on real vs scrambled
   subject barely differs, using a pre-declared distance and threshold. P: planted "decorative" skills (constant
   output) must be flagged; planted informative skills must not (report both error rates). D: count of current
   picks that turn out UNINFORMATIVE.
7. **Family hierarchy + transition graph (AnyTool, ToolNet, Graph RAG-Tool Fusion, COLT coverage).** Route
   family-first, then propose successors mined from transcripts, and score coverage of every question in the task
   card. D: coverage@5 on multi-question prompts. P: prompts needing a 2-skill recipe.
8. **Verdict memory: Beta/Thompson per (skill, question kind), plus ExpeL-style lessons and AWM recipes.** Only
   reorders the shortlist; priors from cards and probes. D: cannot be judged on 49 static prompts - measure on a
   forward log (pre-registered) as cumulative regret vs fixed ranking. P: simulated users with a known best skill;
   check convergence and that a planted always-fail skill's posterior falls.

Protocol wrapper (not ranked; it carries all eight): a read-do checklist per phase with a pause point before
acting, A/B tested against no-checklist on the dev set (Haynes; Degani & Wiener).

## Unverified / gaps
- [M] items (self-consistency, CheckList, Russo tutorial) were not re-fetched this session.
- DFSDT per-group numbers and ToolRet NDCG figures come from search summaries, not the papers' tables.
- Anthropic tool-search numbers are vendor-internal evals.
- No published 2022-2026 study was found that tests design-by-contract preconditions for LLM tool selection, or
  null-contrast tasting for tool choice; both are our hypotheses.
