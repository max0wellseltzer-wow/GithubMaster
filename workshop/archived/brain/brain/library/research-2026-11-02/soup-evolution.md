# Keeping the soup productive after the easy niches fill: evidence review (2026-11-02)

Labels: MEASURED means a number reported by a source or computed from the soup's own files. SPECULATIVE means my inference. SURPRISING marks results that cut against the usual story.
Method note: I read abstracts and HTML pages through a fetch tool that summarises. Where a number came from a summary of a long page, or only from a search snippet, I say so. Several PDFs would not decode, so ablation figures in DGM and AlphaEvolve are qualitative here.

## 0. What the soup's own files show (MEASURED, from ledger.jsonl and living_verdicts.jsonl)
- The ledger holds 572 kept and 478 dead candidates. Of the dead, 324 died as "duplicate", 71 as "not useful enough", 7 as "generic". Duplication is 68% of all deaths.
- Of 15 living-judge kills in living_verdicts.jsonl, 4 name a same-job existing skill as the reason. So duplicates still reach the living judge even after the writer-side stance check.
- The current duplicate defence in forge2.py ranks the three nearest library skills by a lexical ranker and asks two LLM stances to say DUPLICATE or KEEP. There is no numeric similarity gate and the writer never sees the neighbours.
- Living keep rates 1/10, 1/10, 3/10, 0/10, 0/10, 2/10, 1/10 pool to 8/70, about 11%. A 10-item batch cannot tell 1/10 from 3/10: the exact 95% interval for 1/10 runs from about 0.3% to 44%, and for 0/10 from 0% to 31% (my calculation). A "sustained fall in quality" read from keep rate alone is therefore a weak signal.
- Code batch 3/6 against an 11% base rate: a one-sided binomial gives roughly p = 0.03 (my calculation). Suggestive, not settled.

## 1. MAP-Elites and quality-diversity
- MAP-Elites keeps the best solution in each cell of a grid over chosen descriptors and returns a map of good, varied solutions rather than one winner. https://arxiv.org/abs/1504.04909
- Novelty search drops the objective and rewards behaviour unlike earlier behaviour. In the deceptive maze task it found good solutions that objective search missed. https://www.cs.swarthmore.edu/~meeden/cs81/f17/papers/lehman_ecj11.pdf (bibliographic summary via search; I could not read the body)
- MEASURED (search summary): novelty search settings matter a lot, including the nearest-neighbour count, archive use, and how novelty mixes with fitness, so it is not plug and play. https://ciencia.iscte-iul.pt/publications/devising-effective-novelty-search-algorithms-a-comprehensive-empirical-study/26611
- Quality-diversity results depend on how well the descriptor lines up with quality. When the descriptor is unaligned, search fails to find the best solutions on hard problems, and mixing several descriptors helped. https://www.frontiersin.org/articles/10.3389/frobt.2016.00040/pdf (abstract-level, via search snippet)
- QDax is the JAX library that made QD run fast on accelerators. It is built for robot control, so it matters little for text. https://arxiv.org/abs/2308.03665

## 2. LLM-driven variants
- Rainbow Teaming (MEASURED, HTML page summary): a 10 by 10 archive on risk category and attack style. A parent-child BLEU filter at 0.6 discards about 24% of mutants. With the filter, archive self-BLEU is 0.42 against 0.79 without, and attack success is 0.92 against 0.99. So a duplicate filter buys a lot of diversity for a small loss in raw quality. https://arxiv.org/html/2402.16822
- Same paper: removing "stepping stones" (mutating from other cells) cut question-answering fitness from 0.91 to 0.79 and coverage from 0.97 to 0.90. Its judge is pairwise with position swapping, and a score-only variant was reward-hacked. https://arxiv.org/html/2402.16822
- QDAIF (MEASURED): the LLM itself scores quality and labels the descriptor (for example sentiment) for creative text. It beat random-search and few-shot baselines on QD score in every domain. Human and AI agreed on the diversity label 73% of the time, 82% when both annotators agreed. Quality scores near the top of the range showed signs of reward hacking. https://arxiv.org/html/2310.13032
- Promptbreeder (MEASURED, HTML summary): it drops an embedding-similar candidate (BERT cosine above 0.95) in one operator and reports that removing any self-referential operator hurts under nearly all conditions. https://arxiv.org/html/2309.16797
- FunSearch: islands that evolve separately, programs grouped by their score signature on test inputs, selection by score and shortness, and every four hours the worse half of islands is reseeded from a survivor. Run at about a million samples; only 4 of 140 cap-set runs found the 512-cap, so most runs plateau. https://pmc.ncbi.nlm.nih.gov/articles/PMC10794145
- AlphaEvolve: a database inspired by MAP-Elites and islands. Ablations with three seeds showed that removing evolution, problem context, meta-prompt evolution, full-file edits, or the large model each hurt, but I only saw the verdict, not the sizes. https://arxiv.org/html/2506.13131
- Darwin Godel Machine: an archive of agents where parent choice rises with score and falls with the number of children already produced. The ablation that always edits the latest agent does worse than the archive version, and a bad edit makes later edits harder. Values appear only in a figure I could not read. A single run takes about two weeks. https://arxiv.org/html/2505.22954
- ShinkaEvolve (MEASURED, HTML summary): rejects a proposal before evaluation if its embedding similarity to the island exceeds 0.95, then asks a small LLM only about flagged ones. Embedding rejection gave substantial gains; the extra LLM novelty check added marginal gains (SURPRISING: the cheap part does most of the work). Weighted parent sampling beat random and hill climbing; hill climbing started fast and plateaued. https://arxiv.org/html/2509.19349
- OMNI: learnable tasks can still be dull, so it uses a model of human interestingness to pick tasks, and it beat uniform sampling and learning-progress sampling. https://arxiv.org/abs/2306.01711

## 3. Why systems plateau
- MEASURED definitions: MODES gives four measures of open-ended dynamics: change, novelty, complexity, ecological potential. https://peerj.com/preprints/27249v2.html
- Open-endedness is defined relative to an observer as both novel and learnable. https://arxiv.org/abs/2406.04268 (abstract only; the plateau reasons are not on that page)
- Generating from your own outputs loses the tails of the distribution, so rare content disappears first. https://arxiv.org/abs/2305.17493 This is the closest mechanism to a library of 2,500 skills seeding new ones (SPECULATIVE link to the soup).
- Idea generators saturate by themselves. In one study 4,000 LLM research ideas per topic left only about 200 unique at cosine 0.8, and the unique count plateaued as generation went on (MEASURED, HTML summary). https://arxiv.org/html/2409.04109
- SPECULATIVE reading for the soup: the 324 duplicate deaths are this saturation, now visible at library scale. The library is the archive, and a writer that does not see it keeps re-finding its own modes.

## 4. Behaviour descriptors for text artefacts
- Fixed taxonomies (Rainbow Teaming: 10 risk categories times 10 attack styles, with length bins in other domains). https://arxiv.org/html/2402.16822
- LLM-labelled traits with log-probability scoring and bins denser at the ends. 73% agreement with humans on one label. https://arxiv.org/html/2310.13032
- Learned descriptors: AURORA learns them from raw data and performs similarly to hand-coded ones in three robot tasks. https://arxiv.org/abs/2106.05648 QDHF infers them from human similarity judgements and matches hand-crafted metrics on robotics and RL benchmarks (abstract only; judgement counts not on the page). https://arxiv.org/abs/2310.12103
- SPECULATIVE for the soup: the cheapest descriptors need no model call: the object's path or area, the skill's declared job type, command count, whether it reads code or notes. Test whether keep rate varies by cell before adding anything fancier.

## 5. Cheap duplicate pre-filters, measured precision
- Embedding or lexical near-duplicate detection reaches roughly 0.93 to 0.95 precision and recall on news and paper-title duplicates. On CORE: MinHash with LSH at Jaccard 0.5 gave precision 0.929, recall 0.902; LaBSE at cosine 0.88 gave 0.937 and 0.923; the best, RETSim at 0.82, gave 0.945 and 0.941. https://arxiv.org/html/2311.17264
- Caveat: these are near-copy tasks. A skill that does the same job in different words is a paraphrase-level duplicate, and I found no published precision for that on LLM-written text. The search I ran for it came back empty. Treat transfer as SPECULATIVE; calibrate on the soup's own 324 labelled duplicates.
- Production thresholds in the LLM-evolution papers: cosine 0.95 (ShinkaEvolve, Promptbreeder), 0.8 with a small sentence model (the idea study), BLEU 0.6 between parent and child (Rainbow Teaming). These were chosen by the authors, not validated for precision.
- SemDeDup shows removing embedding-near-duplicates can drop about half of a large image-text set with little loss. https://arxiv.org/abs/2303.09540 Exact and near-exact duplicates in text sets are a large share and removing them cut memorised output tenfold. https://arxiv.org/abs/2107.06499

## 6. Spending judge time well
- LLM judges are poor stand-ins for taste on open ideas. On research-idea ranking, human reviewers agreed with each other 56.1% of the time and the best LLM ranker got 53.3% against a 50% chance level (MEASURED, HTML summary). SURPRISING for anyone hoping to automate the keep call. https://arxiv.org/html/2409.04109
- Models recognise and favour their own writing, and the effect rises with self-recognition. The living judge is Claude judging Claude-written skills, so some leniency toward own style is plausible (SPECULATIVE application). https://arxiv.org/abs/2404.13076
- Cascades: a cheap judge answers confident cases and abstains on the rest. On a Chatbot Arena subset it met 80% human agreement at almost 80% coverage with a 7B model. Applies to pairwise comparison, not to the soup's keep call directly. https://arxiv.org/abs/2407.18370
- Active testing picks which items to label so an evaluation needs fewer labels, with bias correction. https://arxiv.org/abs/2103.05331
- Prediction-powered inference combines a small labelled set with many machine predictions into valid intervals, whatever the predictor. Useful for estimating a keep rate from fewer judged items. https://arxiv.org/abs/2301.09633
- Evaluation noise ruins selection: in agent-scaffold search, methods picked on small validation sets lost more than 10% on test, versus about 5% for a hand-built majority vote; the authors estimate over 60 repeats per question to get 0.5% noise on AIME (MEASURED). https://arxiv.org/html/2602.16805v1 The soup's n=10 batches are in the same trap.

## 7. LLM idea homogeneity and what moves it
- Stronger or larger models are often less diverse: within a family, larger ones often produce less diverse output (NoveltyBench, 20 models). In-context regeneration helps. https://arxiv.org/abs/2504.05228 The Opus writer's 3/10 versus Haiku's 0/10 says nothing about diversity yet (SPECULATIVE).
- Models agree with each other more than a single model repeats itself (Infinity-Chat, 26K prompts). Mixing models therefore gives less than hoped. https://arxiv.org/abs/2510.22954 SURPRISING. A 2026 product-idea study lists pooling across vendors as one of the mitigations that approach human diversity; abstract only, no size. https://arxiv.org/abs/2607.27553 The two sources disagree in emphasis; untested for skills.
- Temperature is a weak lever: weak correlation with novelty, moderate loss of coherence, no link to typicality (MEASURED, one fixed narrative task). https://arxiv.org/abs/2405.00492
- Prompt structure works better. Verbalized Sampling (ask for several answers with stated probabilities) raised creative-writing diversity 1.6 to 2.1 times, blamed on typicality bias in preference data. https://arxiv.org/abs/2510.01171 Fixation on early output is the individual-level cause; chain-of-thought plus ordinary persona cues gave the highest diversity and beat humans (abstract only, no figures). https://arxiv.org/abs/2602.20408 Attribute-conditioned prompts reached class-conditional quality at 5% of the query cost and removed regional bias. https://arxiv.org/abs/2306.15895
- Multi-agent idea groups lose diversity through interaction structure: dense communication converges early, so keep writers independent. https://arxiv.org/abs/2604.18005 (abstract only)

## 8. Do these methods beat plain sampling?
- Yes, in the authors' own ablations: Rainbow Teaming over its stepping-stone ablations and over PAIR (self-BLEU 0.51 against 0.74); QDAIF over random search; ShinkaEvolve weighted sampling over random; DGM archive over latest-only. Sources above. All are self-reported, mostly single-site, and the DGM and AlphaEvolve sizes were not readable by me.
- NEGATIVE, MEASURED: independent random sampling from an LLM matched or beat ShinkaEvolve on 4 of 9 AlphaEvolve math problems under a $20 budget; a simple sequential-conditioning baseline matched or beat AIDE on 6 of 10 Kaggle tasks. The authors say search-space design and evaluation noise matter more than the search algorithm, and a better problem formulation lifted every method. SURPRISING and the most important caution here: single ShinkaEvolve run per problem, no multi-seed. https://arxiv.org/html/2602.16805v1
- Mixed (search snippet only): a classical genetic algorithm beat an LLM arm on bicycle-code search but the budgets were 213k against 14k evaluations. https://arxiv.org/pdf/2606.02418
- SPECULATIVE takeaway: the soup's code batch (3/6) fits the "search space matters most" reading better than any new shuffle machinery. Change the objects before building more evolution.

## 9. Truly surprising, collected
1. Simple IID or sequentially conditioned sampling is competitive with published code-evolution systems. https://arxiv.org/html/2602.16805v1
2. In ShinkaEvolve the cheap embedding gate did most of the work; the LLM novelty judge added little. https://arxiv.org/html/2509.19349
3. LLM rankers scored about chance against experts on research ideas, so the judge's reading time cannot be bought back with a model. https://arxiv.org/html/2409.04109
4. Model mixing and temperature are weak diversity levers; prompt structure and independence are stronger. Sources in section 7.
5. At n=10 per batch, keep-rate swings are mostly noise (my calculation), so the owner's "sustained fall" rule needs a lower-noise companion signal.

## 10. (a) Five changes, ranked by expected value per unit of judge time
1. Numeric similarity gate in front of the living judge. Embed or MinHash each candidate against the 2,500 skills and the batch so far, and drop it above a threshold calibrated on the 324 labelled duplicate deaths. Duplicates are 68% of deaths and still cost the judge reading time. Basis: sections 2, 5. Risk: paraphrase-level duplicates evade lexical methods.
2. Show the writer its nearest existing skills and demand one stated difference, or ask for several candidates with probabilities (verbalized sampling). Basis: fixation and typicality results in section 7, Rainbow's filter in section 2. Cuts duplicates before anyone reads them.
3. Aim batches at cells (object area times job type) weighted by low occupancy, with parent selection falling with occupancy as in DGM, and prefer fresh real source code as the object supply. Basis: sections 1, 2, 8 and the 3/6 code result.
4. Order the judge's queue by a cheap predicted keep score and show each candidate beside its nearest existing skill, so the judge reads a diff, not two documents. Basis: section 6. The judge still makes every keep call.
5. A free novelty-rate monitor per batch (share of candidates whose nearest-neighbour similarity is below the gate) as a low-noise companion to keep rate for the "sustained fall" rule. Reporting only; it never triggers a shuffle on its own. Basis: MODES novelty in section 3 and the noise arithmetic in section 0.

## 11. (b) One small experiment each, and the result that kills it
1. Gate. Offline, no model calls: score every ledger row against its nearest library neighbour, take the threshold where "duplicate" precision is at least 95% on the 324 dead against 572 kept. Then replay it on the living-verdict rows. Kill it if, at that threshold, it catches fewer than 25% of the living judge's duplicate kills, or it would have dropped any living-judge keep.
2. Writer sees neighbours. Two paired batches of 10 on the same objects, with and without the neighbour list. Score the duplicate-death rate with the existing stance check, which needs no new judge time. Kill it if duplicate deaths fall by less than a third, or if the judge's keeps per batch drop in the treated arm in the following judged batch.
3. Cells. Offline first: label the 1,408 ledger rows by object area and job type, and plot keep rate against cell occupancy. Kill it if the slope is flat (keep rate does not fall as cells fill), because then saturation is not the driver. If it passes, run two code-object batches of 10; kill it if the pooled code keep rate over the earlier 6 and the new 20 candidates is not above 20%.
4. Queue order. Train on the first batches' labels, rank the later batches, and measure the keep rate in the top half against the base rate. Kill it if the top half is below 1.5 times the base rate on held-out batches. Labels are a proxy (stance-judge fate, not the living judge) until more living verdicts exist.
5. Monitor. Back-compute the novelty rate for the seven past batches and check whether it moved before or after the keep rate did. Kill it if its batch-to-batch noise is as large as the keep rate's, or if it never leads the keep rate.
