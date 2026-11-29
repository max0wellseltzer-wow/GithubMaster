# Prompt 02 - Out-of-distribution design challenge

> **Autotrade binding (read first).** Run this against Autotrade (C:\Autotrade). First use case: Autotrade's own
> research loop - certificates (`tv_core.certificate`) for screener/backtest/gate results, the forward-outcome
> record (`tv-forward`), the Tries Log. Accepted outcome = a result that survives the pre-registered gate and
> later forward evidence. Every number comes from a file or tool result read in this session (name it), else
> *Unknown*. D22 / D1 / D44, append-only records and readability-over-cleverness are not negotiable. Read
> `../../design_state.md` first (its "rejected" list stops you regenerating dead ideas); write the result back.
> The cheap experiments you propose should be runnable here: a seeded stdlib script under `experiments/`.

## Out-of-distribution design challenge

Do not merely extend familiar ideas such as agents, memory, caching, orchestration, trust scores, and workflow automation. Search for architectural possibilities that are non-obvious, while remaining clear about what is speculative.

First, identify assumptions hidden in the brief. Consider whether the system should:
- reduce the need for a network, memory, or AI at all;
- change how work is represented rather than make existing workflows faster;
- optimize for fewer decisions, fewer dependencies, or less future maintenance;
- preserve uncertainty or disagreement instead of prematurely resolving it;
- make some kinds of work impossible, reversible, or unnecessary by design.

Then derive candidate designs by borrowing *mechanisms*, not metaphors, from distant fields: error-correcting codes, compilers, immune systems, markets, scientific instruments, distributed databases, ecology, control theory, reversible computing, and mechanism design. Explain precisely what transfers and what does not.

Generate at least 20 unconventional design hypotheses. For each, provide:
1. The surprising premise.
2. The concrete mechanism.
3. A small example of it in use (prefer an Autotrade example: a gate result, a forward tick, a Tries-Log row).
4. The effort it might eliminate.
5. The new failure mode or cost it introduces.
6. A cheap experiment that could disprove its value.

Include at least five ideas that contradict the apparent goal—for example, deliberately recomputing work, forgetting information, limiting automation, slowing a decision, or refusing to share knowledge. Explain when the contradiction is beneficial.

Do not label an idea "novel" merely because it sounds unusual. Compare it with known patterns, identify likely prior art, and state uncertainty. Prefer a strange idea with a testable mechanism over a grand metaphor.

Finally, select the three strongest ideas using expected impact, feasibility, reversibility, and evidence—not novelty alone. For each, give a prototype plan and a kill criterion. End with one question about the problem itself that, if answered differently, would change the entire architecture.
