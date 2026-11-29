# Research 3: academic / benchmark evidence on token efficiency for LLM agents (dated 2026-10-31)
READ = page fetched and read (WebFetch summarised by a small model, so numbers are as that tool reported them; some pages truncated at ~100k chars). SNIPPET = search-result text only.
No paper below measured on Claude's tokenizer for format/language questions, except where stated. Claude's tokenizer is not public; only Anthropic's count-tokens API gives true counts.

## 1. Prompt caching
- Don't Break the Cache, arXiv 2601.06007 v2 (Lumer et al., PwC, v1 Jan 2026, v2 31 Jan 2026) READ https://arxiv.org/html/2601.06007v2
  - DeepResearch Bench, 40 sessions per condition per model (>500 total), 10k-token system prompt, Jan 2026 prices, independent t-tests.
  - Cost cut vs no cache: GPT-5.2 79-81%; Claude Sonnet 4.5 77.8-78.5%; Gemini 2.5 Pro 27.8-41.4%; GPT-4o 45.9-47.8%.
  - TTFT gain: Sonnet 4.5 20.9-22.9% (all three strategies); GPT-5.2 9.5-13%; Gemini 6% (exclude-tool-results -2.9%); GPT-4o full-context -8.8% (worse), system-prompt-only +30.9%.
  - Ablation: 50k prompt: Sonnet 4.5 88% saving ($0.667->$0.080). Claude TTFT gain shrank 19% (3 tool calls) -> 5% (50 tool calls).
  - Advice: stable system prompt, no timestamps up front; fixed tool set (changing tools invalidates prefix); cache only reusable content; pruning/summarising old tool calls breaks cached prefix.
  - Weak: one benchmark (web research, one tool), n=40, abstract's 13-31% TTFT range disagrees with Table 1 (6-31%); mechanism for full-context slowdown not tested. Not a coding workload.
- Complexity Trap (below) and ACON (below) both say context rewriting breaks KV cache and weakens savings.

## 2. Observation masking vs summarisation vs compression
- The Complexity Trap, arXiv 2508.21433 v3 (Lindenbauer et al., NeurIPS 2025 DL4Code workshop, v3 27 Oct 2025) READ (first 100k of 135k chars) https://arxiv.org/html/2508.21433v3
  - SWE-agent, SWE-bench Verified n=500 per model, 250 turn cap; paired bootstrap. Models Qwen3-32B, Qwen3-Coder 480B, Gemini 2.5 Flash (+/- thinking). OM window M=10; summary N=21,M=10.
  - Qwen3-Coder 480B: raw 53.4% $1.29; masking 54.8% $0.61 (-52.7%); summary 53.8% $0.64 (-50.4%); differences in solve rate not significant (p=0.39).
  - Gemini 2.5 Flash non-thinking: raw 32.8% $0.41; OM 35.6% $0.18; summary 36.0% $0.24.
  - Gemini 2.5 Flash THINKING: raw 40.4%; OM 36.4% (-9.9%, significant); summary 31.4% (-22.3%, significant). So not free everywhere.
  - Summary calls cost 2.9-7.2% of instance cost; summaries lengthen trajectories 13-15% (Qwen3-Coder). Cost gap vs masking mostly vanishes after summary cost.
  - Hybrid (OM then summary after turn 43): +2.6 pts solve rate, -7% cost vs OM, -11% vs summary, but only n=50 slice.
  - OM window 10 beat 20 (GPT-4.1-mini, 150 instances). OpenHands needed M=58 (retry turns kept); 50 instances, one model.
  - Weak: SWE-bench only; fixed heuristics; thinking-model results negative.
- ACON, arXiv 2510.00615 v2 (Kang et al., KAIST/Microsoft, 1 Oct / 17 Oct 2025; ICLR 2026 page) READ (first 100k of 165k) https://arxiv.org/html/2510.00615v2
  - AppWorld (168 tasks, gpt-4.1): no compression 56.0% acc, peak 9.93k tokens. ACON(ut+co) history 56.5%, peak 7.33k (-26%). FIFO 45.8%, Retrieval 27.4%, LLMLingua 39.3% (history) / 32.1% (observation), naive prompting 43.5%.
  - OfficeBench: none 76.84 / 7.27k; ACON(ut) history 74.74 / 4.93k (-32%).
  - 8-obj QA (100 tasks): none EM 0.366 peak 10.35k; ACON(ut) 0.373, 4.71k (-54.5%).
  - Distilled compressors (Qwen3-14B/8B, Phi-4) keep >95% of teacher. Qwen3-14B agent AppWorld 26.8 -> 33.9%.
  - Paper admits: history compression breaks KV cache and "rarely helps" API cost; observation compression does reduce cost. Only OpenAI models tested. Peak tokens is not dollars.
- SWE-Effi, arXiv 2509.09853 (Sept 2025) READ https://arxiv.org/html/2509.09853
  - 50 SWE-bench Verified issues, 5 scaffolds x 3 small models. "Token snowball": SWE-agent+GPT-4o-mini 181 calls, 8,143k input tokens avg; unresolved runs 8,867k tokens vs resolved 1,865k (4.8x). Model choice mattered more than scaffold. Agentless best (48% Qwen3-32B). Weak: n=50, small models, July 2025 prices.
- Confucius Code Agent, arXiv 2512.10398 (Dec 2025) READ (first 100k) https://arxiv.org/html/2512.10398
  - SWE-Bench-Pro 100-example subset: Claude 4 Sonnet context management 42.0 -> 48.6; Claude 4.5 Sonnet 51.0 -> 51.6 (only +0.6). Without context control many trajectories hit token limits.
  - Thinking budget, Claude 4 Sonnet, SWE-Bench-Verified subset (size not stated): 8k 67.3, 16k 68.4, 32k 68.7 resolve rate; authors say diminishing returns past 16k, but budget does not control actual length.

## 3. LLMLingua family and compression accuracy
- LLMLingua, arXiv 2310.05736 (Jiang et al., EMNLP 2023) READ https://arxiv.org/html/2310.05736
  - GPT-3.5-Turbo-0301 (also Claude-v1.3): GSM8K EM 78.85 original -> 79.08 at 5x, 77.41 at 14x, 77.33 at 20x. BBH 70.07 -> 70.11 at 3x, 61.60 at 5x, 56.85 at 7x. Token counts via tiktoken (gpt-3.5), so not Claude tokenizer. Notes performance drops at 25-30x. Few-shot demos compress well; this is old-model, math/QA, not agent transcripts.
- Empirical Study on Prompt Compression, arXiv 2505.00019 (Apr 2025) READ https://arxiv.org/html/2505.00019
  - 6 methods, 13 datasets, GPT-3.5-turbo / GPT-4o-mini / Claude-3-Haiku, ratio 0.5. (Long)LLMLingua and LLMLingua-2 best. All methods raise hallucination (MaHR LLMLingua-2 ~0.21, random ~0.70). Short contexts: accuracy falls as compression rises. Long context: moderate compression can help (LongBench synthetic: 0.582 vs 0.174 original). Removing "a" hurt; removing "the" barely. Per-prompt compress time 115-2410 ms. Not code or agents.
- Perplexity Paradox, arXiv 2602.15843 (Feb 2026, preprint) READ https://arxiv.org/html/2602.15843
  - MBPP, 1,800 trials (300 per ratio), Claude 3 Haiku / DeepSeek-Chat / GPT-4o-mini (model-to-number mapping unclear). Pass rate r=1.0 54.67%, 0.7 42.67%, 0.6 32.33%, 0.5 23.33%, 0.4 11.33%, 0.3 3.67%. Paper claims code is robust to r>=0.6 (quality 0.993) but the raw pass rates fall steadily. Internally inconsistent (planned 9,000 trials, 1,800 reported; comparison of methods has no results). Treat as weak. Python syntax tokens have very high perplexity so token-dropping compressors delete them.
- Less is More: DocString Compression, arXiv 2410.22793 SNIPPET only: existing prompt compression gets ~10% before code quality degrades; ShortenDoc 25-40%.

## 4. Terse output / think less
- Chain of Draft, arXiv 2502.18600 (Xu et al., Zoom, Feb 2025) READ https://arxiv.org/html/2502.18600
  - GPT-4o and Claude 3.5 Sonnet. GSM8K few-shot: Claude CoT 95.8% 190 tokens; CoD 91.4% 39.8 tokens (-79%); standard 64.6%. GPT-4o CoT 95.4% / 205 tok; CoD 91.1% / 43.9. Sports: CoD 97.3-98.3% beats CoT. Coin flip 100% both (n=250).
  - ZERO-SHOT (no CoD exemplars) GSM8K: Claude CoD 65.5% vs CoT 90.4% (barely above direct 61.9%); GPT-4o 84.4% vs 94.8%. Small models (1.5-3B): CoD 24-52% vs CoT 33-71%. Sample sizes mostly not stated. All math/commonsense, no code. Authors suspect the style is rare in training data.
- How Well do LLMs Compress Their Own CoT?, arXiv 2503.01141 v2 READ https://arxiv.org/html/2503.01141v2
  - GPT-4o, 4o-mini, Claude 3.5 Sonnet, Claude 3.5 Haiku, Llama 3.3 70B; MATH-500, GSM8K 500, MMLU-Pro Math 500; 31 prompts. MMLU-Pro Math Claude 3.5 Sonnet: NoCoT 48% / 8 tok; DefaultCoT 81% / 324 tok; BeConcise 78% / 227; OnlyNumbers 77% / 130; NoProperGrammar 77% / 173. A "universal" accuracy-vs-length curve: to cut tokens much you lose accuracy; BeConcise only 1.2-1.5x fewer tokens. Math only.
- Brevity Constraints Reverse Performance Hierarchies, arXiv 2604.00025 (Hakim, 11 Mar 2026; single author) READ https://arxiv.org/html/2604.00025
  - 31 models, 1,485 problems, 5 NON-code benchmarks. Telling large models "under 50 words" lifted accuracy from 40.2% to 66.5% on 115 problems that were chosen post hoc because small models beat large ones: strong regression-to-the-mean risk; no whole-set effect reported. Weak.
- Compound Prompt Constraints in Code Gen, arXiv 2609.03156 (Sept 2026) READ https://arxiv.org/html/2609.03156
  - HumanEval+ 164 x 27 conditions x 5 OpenAI models, greedy. Baseline pass@1 GPT-4o-mini 73.8, GPT-4o 79.3, GPT-4.1 89.6. Single constraints are harmless; combos on GPT-4o-mini lose up to 12.2 pp (73.2 vs 85.4 predicted); GPT-4.1 unaffected (+1.3 pp). No conciseness constraint tested. Message: stacked instructions hurt weaker models, little on strong ones.
- Improving ChatGPT Prompt for Code Generation, arXiv 2305.08360 SNIPPET: asking for concise output helped Java-from-text, slightly hurt code-to-code translation.
- Thinking budget: Confucius numbers above (8k->32k: +1.4 pts). Elastic Reasoning arXiv 2505.05315 SNIPPET: E1-Code-14B LiveCodeBench 37.3 (1k budget) -> 44.1 (3k); unconstrained output cut 17.8k -> 11.1k tokens with slightly better score (trained model, not a prompt).
- Gap: I found NO paper that tests a "be brief / caveman English" system prompt on SWE-bench or HumanEval-class code with a Claude model. Blog "caveman" claims are unverified.

## 5. Format and language token density
- Does Prompt Formatting Matter?, arXiv 2411.10541 (He et al., Microsoft/MIT, Nov 2024) READ https://arxiv.org/html/2411.10541v1
  - GPT-3.5 and GPT-4 (2023 versions) only; no token counts given. HumanEval n=164: GPT-3.5-0613 plain 40.2%, Markdown 54.3%, YAML 42.7%, JSON 59.8%. GPT-4-32k JSON collapses to 21.95% vs plain 76.22%. GPT-4-1106: all formats 82.9-86.6%. MMLU GPT-3.5 JSON 59.7 vs Markdown 50.0; GPT-4-1106 JSON 73.9 vs 81.3. Best format flips by model. Paper's headline "40%" and "42%" claims do not match its own tables. Message: no format wins; newer strong models more robust. These formats wrap the PROMPT, not data tables.
- TOON / table formats (SNIPPET only, vendor/blog): TOON repo claims 73.9% vs JSON 69.7% on 209 questions, 4 LLMs, 39.6% fewer tokens (self-reported) https://github.com/johannschopplich/toon . Independent ImprovingAgents test (Oct 2025; 1,000 records, 1,000 questions, 11 formats, model reported inconsistently as GPT-4.1 nano/mini): Markdown-KV 60.7% best, XML 56.0, YAML 54.7, natural language 49.6, CSV 44.3 (cheapest, 19.5k tokens). Source: https://gigazine.net/gsc_news/en/20251007-ai-table-format ; https://medium.com/softserve-technical-communication/rethinking-llm-inputs-json-against-toon-and-markdown-kv-b713bcbe7eb5 . HF token-cost dataset https://huggingface.co/datasets/JOHNISKING/token-cost-by-format : 20-row table, o200k tokens: Markdown table 539, minified JSON 763, YAML 997. Tokenizers: OpenAI/other, not Claude. Original post not read.
- SimPy AI-oriented grammar, arXiv 2404.16333 v2 (Sun et al., ISSTA 2024) READ https://arxiv.org/html/2404.16333v2
  - Token reduction on 14 tokenizers: GPT-3.5/GPT-4 10.4%, CodeLlama 13.5%, StarCoder 8.6%, GPT-2/CodeBERT 34.7%. No Claude. Accuracy: needed continued training (HumanEval n=164, models <=1.1B). Training from scratch on SimPy dropped CodeGen 4.51->2.93 and TinyLlama 10.0->5.91 pass@1. Needs a converter and fine-tuning; for an off-the-shelf API model there is no evidence it helps (the model never saw SimPy). Only syntax-token savings (~10%).
- Chinese in vibe coding, arXiv 2604.14210 (Apr 2026) READ https://arxiv.org/html/2604.14210
  - 50 SWE-bench Lite issues, MiniMax-2.7, GPT-5.4-mini, GLM-5 (no Claude). Chinese prompt tokens 1.28x / 1.09x / 0.98x English by model; solve rate lower in Chinese for all three (66.0->61.5, 36.0->26.1, 64.6->55.1). Tokenizer chars/token on cl100k: EN 3.72, ZH 2.46. Conclusion: Chinese is not more efficient; tokenizer decides. No significance tests.
- EfficientXLang arXiv 2507.00246 SNIPPET: reasoning in non-English languages cut tokens 20-40% (3rd-party summary). M-GATE arXiv 2608.03803 SNIPPET: CJK costs 2.5-4.7x per character vs English by tokenizer. No classical-Chinese (Wenyan) prompt-compression paper found. The 2503.01141 paper above included a ChineseCoT prompt but I could not extract its result.
- Line numbers: SWE-Fixer arXiv 2501.05040 SNIPPET: removing line numbers from code input dropped SWE-bench Lite resolve 20.0% -> 14.0%. To Diff or Not to Diff, arXiv 2604.27296 READ (first 100k) https://arxiv.org/html/2604.27296 : fine-tuned Qwen2.5-Coder 7B; models cannot emit line numbers well: UniDiff 33.15 / MinUniDiff 14.07 pass@1 average, with line-numbered input 37.66 / 31.13, vs FullCode 57.07; structure-aware FuncDiff 57.32 (equal to full code) with ~26-28% fewer output tokens on files >300 tokens (80 samples). So: numbered INPUT helps locating; asking model to OUTPUT line numbers is brittle. Fine-tuned small models, not Claude.
- Tokenizer: I found no measured study of Claude's tokenizer vs tiktoken. All numbers above are tiktoken/cl100k/o200k or open tokenizers.

## 6. Context length vs quality
- Lost in the Middle, arXiv 2307.03172 (Liu et al., TACL 2024) READ https://arxiv.org/html/2307.03172
  - NaturalQuestions 2,655 queries, 10/20/30 docs. GPT-3.5-Turbo 20 docs: 75.8% answer first, 53.8% at position 9 (below closed-book 56.1%), 63.2% last. Claude-1.3 20 docs: 59.9 / 55.9 / 60.1 (flatter). Key-value retrieval (500 each): Claude-1.3 near perfect. Old models (2023).
- Context Rot, Chroma (Hong, Troynikov, Huber, 14 Jul 2025) READ https://www.trychroma.com/research/context-rot
  - 18 models (Claude Opus 4/Sonnet 4/3.7/3.5/Haiku 3.5, GPT-4.1, o3, Gemini 2.5, Qwen3). Performance "increasingly unreliable" with input length even on trivial tasks (repeated words 25-10,000 words). Distractors (even one) hurt; Claude models abstain, GPT hallucinate. Shuffled haystacks beat coherent ones. LongMemEval n=306: ~300-token focused prompt beat ~113k full prompt for every model; Claude's gap largest, mostly abstaining. Page gave no numeric tables (charts only); vendor report not peer-reviewed.
- Complexity Trap and Confucius above: SWE agents hit token limits; shorter (masked) context did not reduce solve rate except Gemini thinking. Cost and quality point the same way for tool-output pruning.
- Grep vs vector, "Is Grep All You Need?", arXiv 2605.15184 (PwC, 14 May 2026) READ https://arxiv.org/html/2605.15184
  - NOT code: 116 LongMemEval-S questions; Opus 4.6, Haiku 4.5, GPT-5.4, Gemini 3.1 Pro/Flash-Lite across Chronos, Claude Code, Codex CLI, Gemini CLI. Inline grep beat inline vector in all 10 model/harness pairs (e.g. Opus 4.6 Chronos 93.1 vs 83.6; GPT-5.4 Codex 93.1 vs 75.9). Programmatic delivery: vector ahead in 5 of 10. No token/cost reported. Internal inconsistencies (Opus grep 93.1 vs 89.7). Authors say do not generalise to code.

## 7. Retrieval for code agents
- No academic paper found that compares grep vs embeddings vs graphs on SWE-bench with tokens. SNIPPET-only vendor/blog evidence: Augment (jxnl.co 2025-09-11) grep beat embeddings in their SWE-bench agent; Graft 33/50 vs 27/50, -42% tokens (small, vendor); CodeGraph -44% cost across 7 repos (vendor); cAST +2.67 pts Pass@1 SWE-bench from AST chunking (secondhand). URLs: https://jxnl.co/writing/2025/09/11/why-grep-beat-embeddings-in-our-swe-bench-agent-lessons-from-augment/ ; https://pasqualepillitteri.it/en/news/11125/codegraph-cut-coding-agent-tokens
- Where SWE tokens go: Multi-SWE-bench arXiv 2504.02605 SNIPPET: fixed-workflow MagentLess cheaper than agent; 2606.14061 SNIPPET: GPT-5-mini SWE-bench Verified ~639k input vs 9.8k output tokens per instance (input is >98% of tokens). Snowball effect in SWE-Effi above.

## 8. Cascades and routing
- FrugalGPT, arXiv 2305.05176 (Chen, Zaharia, Zou, 2023) READ https://arxiv.org/html/2305.05176
  - Matches GPT-4 accuracy at 98.3% lower cost (HEADLINES, 10,000 ex), 73.3% (OVERRULING, 2,400), 59.2% vs GPT-3 (COQA, 7,982). Cascade of 3 with DistilBERT scorer; needs labelled data and similar distributions. Classification/QA, 2023 models, 2023 prices.
- RouteLLM, arXiv 2406.18665 (Ong et al., LMSYS, 2024) READ https://arxiv.org/html/2406.18665
  - Cost ratio vs random router at 95% of GPT-4 quality on MT-Bench: 3.66x (up to 75% cheaper); MMLU 92% quality at 1.41x; GSM8K 87% at 1.49x. Needed in-domain data augmentation; Arena-only routers ~random on MMLU/GSM8K. Transfers to Claude 3 Opus/Sonnet pairs with ~half the strong-model calls. Two models only; chat/QA, not agents.
- SWE-Router, arXiv 2607.00053 (30 Jun 2026) abstract only READ https://arxiv.org/abs/2607.00053 : cheap model explores a few turns, router decides to escalate; "greatly improves cost efficiency, keeps majority of stronger-model performance"; no numbers visible. CodeRescue arXiv 2607.19338 SNIPPET: GPT-5.4-nano/GPT-5.4, one operating point beats always-escalate solve rate at 35% of recovery cost (page 404, not verified).
- Vendor, unverified: Not Diamond Code -39% cost on Poly-SWE-Bench Verified; Cognition Devin Fusion -46% planner+executor (vendor); Morph ~60% vs all-Opus (40 builds).
- Related: Confucius Appendix B: Claude 3.5 Haiku as summariser 22/50 vs Claude 4 Sonnet 26/50 (n=50): cheap summariser costs about 4 solved tasks.

## Where studies disagree
- Summarisation: Complexity Trap (masking >= summary) vs ACON (learned LLM compression keeps 100% acc at -26% peak) - different benchmarks, ACON's baseline "prompting" summariser is weak (43.5% vs 56.0), and ACON admits no real $ saving for history compression.
- Context: Confucius shows context management +6.6 on Claude 4 Sonnet but +0.6 on Claude 4.5 Sonnet: newer models need it less.
- Brevity: CoD / token-complexity say brevity costs accuracy (zero-shot CoD collapses to 65.5% on Claude 3.5 Sonnet); Hakim says brevity lifts large-model accuracy 26 pts (selection-biased). Neither is code.
- Formats: He et al. say JSON best for GPT-3.5, worst for GPT-4-32k; ImprovingAgents says CSV cheapest but least accurate; TOON README says TOON beats JSON. Self-reported vs independent.
- Grep vs vectors: LongMemEval paper favours grep inline, but programmatic delivery flips 5 of 10 pairs.
