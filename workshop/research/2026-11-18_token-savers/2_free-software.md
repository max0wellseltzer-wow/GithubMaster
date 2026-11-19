# Free software and published techniques (2026-11-18)

blog.jetbrains.com and aider.chat were blocked in that session, so those two rest on arXiv and secondary sources.

## Hierarchical retrieval
- **RAPTOR** [M]: cluster, summarise, recurse into a tree; search the tree or all levels at once. MIT. github.com/parthsarthi03/raptor
- **GraphRAG** [M]: entity graph, Leiden community hierarchy, a model-written report per community. MIT. Indexing is expensive. github.com/microsoft/graphrag
- **LazyGraphRAG** [S]: no model at index time; summarising is put off to the question. Microsoft's own figures: indexing at 0.1% of GraphRAG's cost.
- **LightRAG** [M] (MIT), **HippoRAG** [M] (MIT, PageRank seeded from the question's entities).
- **Letta / MemGPT** [M]: core blocks always in context with a hard size limit; the rest is paged. Apache-2.0.
- **A-MEM** [V]: Zettelkasten-style agent notes. MIT, needs ChromaDB, no token claim.
- **Context-Folding** [S]: a branch of work is folded to a summary on return; context "up to 10x smaller". arXiv 2510.11967.

## Code maps
- **aider repo-map** [S]: tree-sitter definitions and references, ranked by PageRank, fitted to a token budget (about 1k).
- **repomix --compress** [V]: signatures kept, bodies cut; "~70%", method not given. MIT.
- **Serena** [V]: symbol-level tools over a language server; no numbers. GPL-3.0.
- **codebase-memory-mcp** [V]: one binary, graph in SQLite, no model. Its preprint: 10x fewer tokens across 31 repos. MIT. Has a Windows build.
- **claude-context** [V]: needs Milvus and an embedding provider. "~40%" by its own test. MIT. Heavy.
- **graphify** [V]: the "80%" claim is for the paid cloud product only.

## Claude Code tools
- **rtk** [V]: 60-90% on command output, from an estimate, not a token count. CLI Apache-2.0; engine BUSL-1.1 (not open source).
- **claude-mem** [V]: index row, then timeline, then full record. Its README says the 1/10 ratio is not a measured saving. Apache-2.0.
- **context-mode** [V]: large outputs go to a sandbox and an index; median 99.4% smaller in bytes on 36 rows. Elastic License 2.0 (not open source).
- **caveman** [V]: 33.2% fewer input tokens on 6 synthetic tasks; its terse style beat "answer concisely" by 3% at the median; its rules cost about 1,160 tokens. Apache-2.0.
- **Headroom** [V]: 21-57% fewer input tokens on 4 seeded cases. Apache-2.0.
- **TokenEconomizer** [S]: 23.6% (Sonnet) and 30.9% (Opus) lower cost at equal pass rate, vendor numbers. arXiv 2610.22732.
- **basic-memory** [V]: Markdown notes with typed relations, Obsidian-compatible. AGPL-3.0.
- **ruflo / claude-flow** [V]: no token-saving claim.

## Compression
- **Observation masking** [S]: old tool outputs replaced by placeholders: about half the cost, same solve rate as model summaries (SWE-bench Verified). arXiv 2508.21433.
- **Anthropic context editing + memory tool** [S]: 84% fewer tokens on a 100-turn web-search test.
- **Code execution with MCP** [V]: "150k to 2k tokens" is an illustration with no method given.
- **ACE** [S]: bullets with ids merged by code, not rewritten by a model. arXiv 2510.04618.
- **LLMLingua-2** [V]: lossy on code; needs torch.
- **TOON** [V]: about 59% fewer tokens than indented JSON on flat data; CSV is smaller still on pure tables.

## Obsidian
- **Obsidian CLI** [S]: official since 1.12; it drives the running app.
- **JSON Canvas** [M]: open format; group nodes give containment.
- **Bases** [M], **Dataview**, **Breadcrumbs** (`up`/`down` frontmatter) [M].

## Licence cautions
context-mode (ELv2) and the rtk engine (BUSL) are source-available. basic-memory is AGPL, Serena GPL. Ideas were taken, no code.
