<!-- rank 11; operator reassortment (L3); generation 3; parents: skill:context-compression x lomilo; roots: deck:commands/fact.py, idea:12-9, preset:t20-force-receipt-cage, skill:context-compression, skill:idea-content-address, skill:mutation-overfit-guard; fitness 0.3427 = novelty 0.599 x heredity 0.452 x (0.6 + density 0.5) x (1 + outcross 0.15) -->
# font
---
name: context-compression
description: "This skill should be used when long-running agent sessions need context compression, structured summarization, compaction, token-per-task optimization, or durable handoff summaries that preserve decisions, files, risks, and next actions."
---
# Context Compression Strategies

When agent sessions generate millions of tokens of conversation history, compression becomes mandatory. The naive approach is aggressive compression to minimize tokens per request. The correct optimization target is tokens per task: total tokens consumed to complete a task, including re-fetching costs when compression loses critical information.
## organelle: deck:commands/fact.py
3. Run `grep -o '[0-9-]*_[a-z-]*\.md' brain/ideas/2026-10-27_how-ideas-reproduce.md | sort -u` to list the idea files it cites.
3. Score the final survivor on the held-out period.
"""deck fact: claims that re-prove themselves when old
4. Hash each cited file the same way and show each identity beside the file that cites it.
4. Report the in-sample and held-out gap and number of generations.
Tests that run it: COVERED_BY."""
Born from: free-play. Lens: Git and Merkle trees. Parents: idea-offspring-citation-check, safe-bulk-edit.
## Core Concepts

Context compression trades token savings against information loss. Select from three production-ready approaches based on session characteristics:

1. **Anchored Iterative Summarization**: Implement this for long-running sessions where file tracking matters. Maintain structured, persistent summaries with explicit sections for session intent, file modifications, decisions, and next steps. When compression triggers, summarize only the newly-truncated span and merge with the existing summary rather than regenerating from scratch. This prevents drift that accumulates when summaries are regenerated wholesale — each regeneration risks losing details the model considers low-priority but the task requires. Structure forces preservation because dedicated sections act as checklists the summarizer must populate, catching silent information loss.

2. **Opaque Compression**: Reserve this for short sessions where re-fetching costs are low and maximum token savings are required. It produces compressed representations optimized for reconstruction fidelity, achieving 99%+ compression ratios but sacrificing interpretability entirely. The tradeoff matters: there is no way to verify what was preserved without running probe-based evaluation, so never use this when debugging or artifact tracking is critical.

### Optimize for Tokens-Per-Task, Not Tokens-Per-Request

Measure total tokens consumed from task start to completion, not tokens per individual request. When compression drops file paths, error messages, or decision rationale, the agent must re-explore, re-read files, and re-derive conclusions — wasting far more tokens than the compression saved. A strategy saving 0.5% more tokens per request but causing 20% more re-fetching costs more overall. Track re-fetching frequency as the primary quality signal: if the agent repeatedly asks to re-read files it already processed, compression is too aggressive.
