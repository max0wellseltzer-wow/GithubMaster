---
type: finding
source: oracle-agent-memory.txt
sha256: 6cb089ed1f4fde4db4a51307e6415721292bd0f08cd023044893b15d2a408ffd
characters: 21890
generated: { by: claude/haiku, at: 2026-11-17T04:19Z }
verified:
---

- Treat the memory as a typed store with governed writes: redact secrets and PII before any embedding or enrichment, then enrich, scope, embed, and save with episode links. "We do redaction first. Then we can enrich the memory."
- Store memories in four types (episodic, semantic, procedural, working state), since each type is searched differently. "We have episodic memory... We have semantic memory... We have procedural memory... And we have working state." (NOT FOUND IN THE SOURCE)
- Use a single multimodel store for vectors, full-text, relational entities, graph links and temporal facts, so one query connection serves hybrid search. "I think multimodel databases are especially useful because they allow you to not work with your rows, columns, vector embeddings, full text search..." (NOT FOUND IN THE SOURCE)
- Run hybrid retrieval by querying several branches (vector, lexical, entity, graph, temporal) and merging them with tunable weights. "we take these branches we apply weights to them we're going to wait differently as needed"
- Return results as a context card with scored evidence and provenance, not raw hits. "we can take these results, we can fuse them, apply thresholds, do reranking, and then we get a context card with scored evidence."
- Give each memory a schema with an ID, content, embedding, vector and text indexes, graph edges, temporal validity and last-used fields, and audit events. "Who created this memory? What did they use it for?"
- Scope memories to agent, workflow, team and user on both write and read to prevent cross-context leaks. "So this needs to happen on write and on read."
- Keep a human review path to suppress stale or poisoned memories and resolve conflicts. "We need appropriate admin approvals, review, and ability to suppress stale or poison data."
- Record feedback on every use (helpful, stale, irrelevant, harmful) and feed it back into ranking and lifecycle decisions. "it needs to store your memory layer needs to store whether memories were helpful, stale, irrelevant, harmful, etc."
- Store distilled facts, not raw transcripts, and link the transcript slices they came from as episodes for provenance. "This is not a raw transcript dump."
- Expect stale facts when the project changes (for example, a build tool switch) and add validity windows so old memories expire. "How long is it valid for? may only be valid for a certain time window."
- Monitor memory quality as the store grows, because retrieval that works at a thousand records can drift at fifty thousand. "Maybe it works freaking awesome at like a thousand records. But then when I have 50,000 or a million or more, it's I'm getting all these weird results"
