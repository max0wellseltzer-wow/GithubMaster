# research_5_crossfield: ideas from outside LLM practice mapped onto token rent

Date 2026-10-31. READ = page fetched (WebFetch returns a small-model digest of the page, not raw text; 4 PDFs failed and were replaced by HTML copies). SNIPPET = search result text only. "Derived" = my own algebra, not a published result.

## Notation (all measurable)
- p = base input price per token = 1 unit. Write (1h cache) w = 2. Read r = 0.1 (the user's figure). Output omega = 5.
- Anthropic's pricing page (READ) lists Opus 5.5 / Sonnet 5.5 reads at 0.05x and Fable 5.1 / Mythos 5.1 at 0.025x, and 5-min write at 1.25x. Every formula below keeps r symbolic; plug the model's real r.
- C = context size now; n = replies remaining; o = output tokens per reply; Delta = tokens added to context per reply; g = idle gap; T = cache TTL (1h); F = fixed cached prefix (system, tools, CLAUDE.md); S = summary/handoff size; S0 = F + S.

## 0. Token life cost (derived; basis for everything)
A token that enters the context as input and stays n replies costs w + r*n = 2 + 0.1n. An output token costs omega + w + r*n = 7 + 0.1n. Rent overtakes the one-off write at n = w/r = 20 replies (40 at r = 0.05). Rent vs output per reply: rent r*C equals output cost omega*o when o = C/50, so the ratio 50*o/C says whether to trim context or trim output.

## 1. Ski rental -> compact or keep paying
Sources:
- https://en.wikipedia.org/wiki/Ski_rental_problem READ. Break-even (rent until rent paid = buy price, then buy) is the best deterministic algorithm, ratio 2 - 1/b (1.9 for b=10). Randomised: buy day i with prob p_i = ((b-1)/b)^(b-i) / (b(1-(1-1/b)^b)), ratio e/(e-1) = 1.58, optimal.
- https://ar5iv.labs.arxiv.org/html/2010.11443 READ (Wei & Zhang 2020, which restates Kumar-Purohit-Svitkina 2018). With prediction y and lambda in (0,1): if prediction says "long", buy at day ceil(lambda*B); else at ceil(B/lambda). Consistency 1+lambda, robustness 1+1/lambda, tight. Randomised: robustness 1/(1-e^-(lambda-1/B)), consistency lambda/(1-e^-lambda).
Mapping (derived): rent = the extra per-reply cost of carrying stale tokens, buy = one compaction (or clear plus handoff).
- Compaction price B = r*C (the compaction reply re-reads C) + (omega + w)*S = 0.1C + 7S.
- Stale tokens U = C - S0. Excess rent per reply = r*U.
- Break-even wait k* = B/(r*U) = (C + 70*S)/U replies (for r=0.1).
Rule: once U tokens have become stale (finished subtask, dead-end, big tool output), keep going k* replies, then compact. Worst case cost <= 2x the hindsight-best. Example C=100k, S=5k, U=60k: k*=7.5; U=20k: k*=22.5.
Rule with a belief (KPS, mapping derived): if you expect the session to run past k* more replies, compact after lambda*k* replies; if you expect it to end sooner, wait k*/lambda. lambda=0.5 gives 1.5x if you are right, 3x worst case. Pick lambda lower the more you trust the belief.

## 2. Sawtooth threshold (economic order quantity; derived)
Context restarts at S0 and grows Delta per reply; compact after m replies. Average cost per reply = r*S0 + r*Delta + (r*Delta/2)*m + (r*S0 + 7S)/m. Minimum at
m* = sqrt( 2*(r*S0 + 7*S) / (r*Delta) ), compaction trigger C_max = S0 + Delta*m*.
Example (r=0.1): F=15k, S=5k, Delta=2k: m*=19 replies, C_max=58k. F=10k, S=3k: m*=15, C_max=43k. Delta=6k, F=15k, S=5k: m*=11, C_max=87k. At r=0.05: F=15k,S=5k,Delta=2k gives m*=27, C_max=74k.
Flatness: being 1.5x off m* raises the m-dependent part of the cost only about 8% ((x+1/x)/2). So the exact threshold matters little; being 5x off matters a lot.
Supporting evidence:
- https://arxiv.org/html/2609.26779 READ (CliffCompaction; first 100k of 121k chars). Rule "never compact a compaction": append-only context so the cache stays valid, compact at a fixed token threshold B (tested 45K, 32K, 16K, 8K), drop tool results >500 chars, keep tool-call signatures so they can be re-issued, keep first message and last K turns. Cost model identical in spirit to the above (cache-read of the previous prompt, full price on the drop). Cost -50% typical (-25 to -65%), best quality at 16K-32K, quality falls at 8K. Kimi K2.6 SWE-bench saved only 8%, so gains depend on workload. Prices there differ from Anthropic's.
- https://blakecrosley.com/blog/agent-context-compaction READ (secondary blog on SelfCompact, arXiv 2606.23525; https://arxiv.org/pdf/2606.23525 SNIPPET only). Threshold triggers fire mid-derivation and force re-work; fire when a subtask has resolved, suppress when mid-derivation or stuck. Reported 30-70% lower cost per question than fixed-interval summarising. Treat the numbers as single-study.
Rule: set the trigger near m* but apply it at a subtask boundary within about +/-30% of m*.

## 3. Idle gap and cache expiry (ski rental on TTL; derived from priced facts)
- Anthropic caching page READ: https://platform.claude.com/docs/en/build-with-claude/prompt-caching . 5-min write 1.25x, 1h write 2x, read 0.1x (default); each hit refreshes the TTL free; a hit needs a byte-identical prefix; changes to tools/system/earlier messages invalidate everything after them; the TTL runs from the start of the request.
- If g > T the next reply pays w*C instead of r*C: penalty (w - r)*C = 1.9C.
Rule A (compact before leaving): if you expect g > 1h and will compact soon anyway, compact first. It saves about 1.9C (compact now: 0.1C + 7S, after return: 2C + 7S). If you would not otherwise compact, compact before leaving when C > (2F + 9S)/1.9 (F=15k, S=5k: C > 39k).
Rule B (keep-alive pings, ski rental): a ping costs r*C every T. Pinging beats expiry for floor(g/T) < (w-r)/r = 19 pings (1h TTL) or 11.5 (5-min TTL, about 57 minutes). If g is unknown, ping until total ping cost = rewrite penalty then stop (2-competitive). Tool support for pings is a separate question.
Rule C (1h vs 5-min TTL): 1h costs 0.75 extra per newly written token; 5-min risks a rewrite of 1.15C on a gap of 5-60 min. Use 1h if the share q5 of replies that follow a 5-60 min gap exceeds 0.65*Delta/C (Delta=2k, C=60k: 2%).

## 4. Belady, LRU, Denning, thrashing -> what to keep
- https://en.wikipedia.org/wiki/Page_replacement_algorithm READ. Belady's OPT evicts the page used farthest in the future (impractical, the benchmark). LRU is a marking algorithm, k-competitive; no deterministic online paging policy beats k, so no heuristic eviction has a tight guarantee.
- https://en.wikipedia.org/wiki/Working_set READ (Denning 1968). W(t, tau) = pages referenced in (t - tau, t]; keep a process only if its whole working set fits, else swap it out ("all or nothing"); too little memory gives a fault storm (thrashing).
- https://arxiv.org/html/2507.07400v1 READ (KVFlow, NeurIPS 2025). LRU evicts the cache of an agent that will run again in a few steps; their "steps-to-execution" estimate (max/min over the dependency graph, +1) is Belady with a prediction. Speedups 1.1x-2.2x, shrinking as decode output grows.
- https://arxiv.org/html/2602.22603 READ (SideQuest). Tool outputs can be irrelevant for turns and critical later, so attention-score heuristics fail; a model-driven forked thread (every k=4 turns) flags stale tool responses; peak tokens -56 to -65%, accuracy -2% (in-distribution) to -5% (out-of-distribution).
Rule (Belady by probability; derived): when you choose what the summary keeps verbatim, drop an item of s tokens (leave a pointer: path plus command) if q < q*, q = chance you need it again within the next n replies:
q* = r*s*n / (w*s + omega*o_c + (r/2)*s*n), o_c = output tokens of the re-fetch call.
For s >> o_c: q* = 0.1n/(2 + 0.05n): n=5 -> 0.22, n=10 -> 0.40, n=20 -> 0.67, n=40 -> 1.0. Short remaining sessions: keep almost everything. Do the dropping only at a compaction boundary: removing a mid-context item rewrites everything after it (2x), see item 8.
Rule (Denning window; derived): tau = number of replies since an item was last referenced. Anything with tau > tau* is outside the working set, where tau* is the reuse gap beyond which q(tau) < q*. Measure q(tau) from your own session logs (files read twice).
Thrashing signal: R = tokens re-read in the 5 replies after a compaction / tokens in the summary. R > 0.5 means the compaction fired at the wrong time or the summary dropped the working set; raise S or move the trigger to a subtask boundary.

## 5. Restart theory -> when to abandon a session
- https://ar5iv.labs.arxiv.org/html/2304.11017 READ (Black-box acceleration of Las Vegas algorithms; restates Luby-Sinclair-Zuckerman 1993). Constant cutoff t: expected cost = E[min(T,t)] / P(T<=t). Optimal fixed cutoff ell* = inf over alpha of E[min(T,alpha)]/P(T<=alpha), and (1/2)*inf_q Q(q)/q <= ell* <= inf_q Q(q)/q where Q(q) is the q-quantile of the cost. The Luby universal sequence (1,1,2,1,1,2,4,...) needs no distribution but costs up to 192*ell*(log ell* + 5), and a log factor is unavoidable without the distribution. Fixed-quantile geometric cutoffs S_k = (1 - q/2)^(-k) get 4*Q(q)/q.
- https://cs.uwaterloo.ca/~vanbeek/Publications/cp07.pdf and https://arxiv.org/pdf/0907.5032: PDF fetch failed; SNIPPET only. Their caveat: the theory assumes independent restarts, but solvers that keep learned clauses break it.
Mapping: a task is a randomised search whose "time" is cumulative cost (tokens, dollars, or replies) to a success you can recognise (tests pass, change merged). A fresh session with a handoff note is a restart; the handoff keeps learning, so restarts are cheaper than the pure theory says.
Rule (measurable; formulas published, application derived): log cost-to-success per task, with abandoned or failed tasks counted at their cost. For each quantile q compute Q(q)/q; the minimiser q* gives the cutoff t = Q(q*), and ell ~ Q(q*)/q* (within 2x of optimal). Abandon a session at spend t, hand off, restart; with no history use a geometric ladder (cutoffs 1, 2, 4 units, double after each restart). Cutoff on a single unfinished session is never "exceeds average"; it is the quantile cutoff.
Rule (stagnation; derived): continue while recent progress per cost (milestones per unit over the last window) >= 1/(ell* + B_h), where B_h = 0.1C + 7*S_h is the handoff price. Restart when it falls below.

## 6. Coase, group commit, memoisation, lazy evaluation, pushdown
- https://en.wikipedia.org/wiki/Transaction_cost READ. Coase 1937: costs of using the price mechanism decide what is done inside the firm versus bought on the market; do it in-house when external transaction cost > internal.
- Group commit: https://en.wikipedia.org/wiki/Group_commit returned 404, so none read. Standard idea (not sourced here): share one fixed-cost sync across many writes.
- https://dremio.com/wiki/predicate-pushdown SNIPPET (and Airbyte, Polars, Coginiti search hits). Pushdown = move WHERE filters to the source so fewer rows move; projection pushdown = read only needed columns; needs statistics to be chosen well.
Mappings and rules (all derived):
- A reply is a transaction with fixed cost r*C regardless of its content. Batching b independent calls into one reply saves (b-1)*r*C. At C=100k one saved round trip = 10k input-equivalents = the cost of 2,000 output tokens.
- Coase make-or-buy: write a script (the "firm") instead of r more replies when its cost L*(omega + w + r*n) < r_saved * r*C, i.e. L < replies_saved * 0.1C / (7 + 0.1n). C=100k, 3 replies saved, n=20: L < 3.3k tokens.
- Pushdown at tool level: with s tokens of output of which fraction f is needed, filter first if (1 - f)*s*(2 + 0.1n) > 7*o_cmd + q_miss*(cost of rerun). Concretely: use rg -l before rg -n before Read slices; head/jq/rg limits on every command. n=20, s=5k, f=0.1: saves 18k vs a 30-token command.
- Pushdown at agent level (SideQuest-like fork, or a subagent): net saving = r*s_tot*(n - k/2) - (w + r*n)*r_report - 2*F_sub (cold subagent prompt), k = subagent replies, r_report = report tokens. Wins when n is large and the report is small.
- Memoisation / delta / content addressing: before re-reading a file, check it is unchanged (hash or mtime) and already in context; for a changed file read git diff, saving (size - diff)*(2 + 0.1n). Duplicate copies of one file both pay rent.
- Lazy evaluation: an always-loaded startup item of s tokens costs s*(r*n + w*m), m = chance the prefix cache is cold at session start. Load lazily if P(use) < P* = (0.1n + 2m) / (2 + 0.05n). n=30, m=0.5: P* >1 (always lazy); m=0 (warm shared prefix): P* = 0.86. Only near-certain items belong in the startup prefix.
- Don't Break the Cache, https://arxiv.org/html/2601.06007v2 READ: caching only the system prompt gave the most consistent savings (cost -41% to -81%; Claude Sonnet 4.5 -78%, TTFT -22%); full-context caching can write entries for tool results that are rarely reused; changing the tool set breaks the prefix; pruning old tool calls breaks cached prefixes. Rule: edit nothing before the tail except at a compaction; keep tool definitions fixed across a session.

## 7. Information theory: how small can a summary be
- https://en.wikipedia.org/wiki/Rate%E2%80%93distortion_theory READ. R(D) = min mutual information I(X;Y) subject to E[d(X,Y)] <= D. Gaussian: R(D) = (1/2)log2(sigma^2/D); Bernoulli(p): R(D) = Hb(p) - Hb(D). Shape: convex, steep near zero rate, flat near high rate, so the first compression is cheap and the last is costly in distortion.
- https://en.wikipedia.org/wiki/Minimum_description_length READ. L(D) = min over H of [L(H) + L(D|H)]; the hypothesis is paid once, data as deviations from it.
Mapping: the distortion measure is a decision, not a character. Define d(S) = share of post-compaction decisions/re-fetches that differ from what full context would give (replay 10-20 past checkpoints at summary sizes S = 1k, 2k, 4k, 8k).
Rule (derived): choose S to minimise total(S) = 7S + 0.1*S*n + n*c*d(S), c = rework cost per flipped decision. If d(S) = d0*exp(-S/Sc) (an assumed shape, from the exponential R-D curve), S* = Sc * ln( n*c*d0 / (Sc*(7 + 0.1n)) ).
MDL rule: the summary holds H (decisions, invariants, state, file list, open questions: small and non-regenerable) plus pointers that regenerate D (path + command). Keep raw data only if regenerating it costs more than carrying it (the q* test above). CliffCompaction's "keep tool-call signature, drop result" is this exactly.

## 8. Budgets, FinOps, Jevons, Goodhart, Pigou
- https://en.wikipedia.org/wiki/Goodhart%27s_law READ. "When a measure becomes a target, it ceases to be a good measure"; Campbell's law gives the same.
- https://en.wikipedia.org/wiki/Jevons_paradox READ. Efficiency raises total use only when demand is elastic; rebound >100% is the paradox (20% efficiency gain -> 40% more travel). No computing content; page's "See also" lists Wirth's law and Andy and Bill's law.
- FinOps for AI: SNIPPET only (https://oneuptime.com/blog/post/2026-07-21-ai-llm-spend-showback/markdown , https://www.techtarget.com/ai/tip/How-to-apply-FinOps-to-optimize-agentic-AI-costs , vendor blogs): cost per token is a resource metric, cost per outcome is the unit metric; keep quality guardrails; separate estimated from reconciled savings. Vendor-heavy sources.
- Pigouvian tax: https://energyeducation.ca/encyclopedia/Pigovian_tax SNIPPET only: tax = marginal external cost, MSC = MPC + MEC.
- Token-budget-aware reasoning, https://arxiv.org/html/2412.18547v5 READ (TALE): zero-shot prompt asking for a budget cut output tokens about 68% (461 -> 149) for -2.7 points accuracy on GPT-4o-mini; "token elasticity": a budget below a sensible range makes the model write more (10-token budget -> 157 tokens, vs 86 at 50 tokens, 258 unbudgeted).
Mappings and rules (derived):
- Pigou: a token's external cost is the rent it imposes on all later replies. Shadow price per token = 2 + 0.1n (input) or 7 + 0.1n (output). Charge yourself this price when a tool dumps s tokens: s*(2+0.1n). A 5k-token dump with 20 replies left costs 20k units.
- Unit economics: u = spend / accepted changes (merged commits, passing tasks). Guard metric: revert or rework rate. Optimise u under a guard, not tokens.
- Goodhart: cache-hit ratio rises when context is bloated (more tokens re-read cheaply), so do not target it; tokens-per-reply can be gamed by splitting work into more replies, which raises rent; targeting short summaries raises d(S). Rent share (64%) and u are the honest numbers.
- Jevons: track rebound R = %increase in usage / %decrease in unit cost. If R > 1 after an efficiency change, total spend rose; keep a daily or weekly spend cap next to u.
- TALE caution: do not cut output budgets to extremes; stay inside the range where the model obeys. Output trimming pays when 50*o/C > 1.

## 9. Published work connecting these (summary)
- Cache management for agent workflows: KVFlow (2507.07400), SideQuest (2602.22603), MemDecay (https://www.alphaxiv.org/abs/2607.10582 SNIPPET), cache engineering with explicit drops (https://hyper.ai/ja/papers/2610.28577 SNIPPET, secondhand summary).
- Compaction cost: CliffCompaction (2609.26779), SelfCompact (2606.23525), Parallel Context Compaction (https://arxiv.org/pdf/2605.23296 SNIPPET), AgentFold (https://huggingface-gw-kz.just-ai.com/papers/2510.24699 SNIPPET).
- Prompt-cache evaluation: Don't Break the Cache (2601.06007).
- Token-budget-aware: TALE (2412.18547).
- Ski rental with predictions: Kumar-Purohit-Svitkina (NeurIPS 2018, via Wei-Zhang https://arxiv.org/pdf/2010.11443).
- I found no published paper that models agent context rent as ski rental or applies Luby restarts to agent sessions; those two mappings are mine.

## Limits
- Models assume constant C between compactions, constant Delta, perfect cache hits and the user's price ratios; real quality loss from compaction is not priced except through q and d(S).
- Fetch digests came from a small model; formula transcriptions (KPS, LSZ) match the papers' known statements but check the original before citing.
