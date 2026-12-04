# Fact check: `2_free-software.md` (token-savers research, 2026-11-18)

**Nothing could be checked against its source.** My only tool reads files in this repository. I can't fetch web pages, GitHub or arXiv, so every claim below is **NOT CHECKED (source unreachable)**, and I have no source sentences to quote.

The note says itself that some sources were already missing on the day: "blog.jetbrains.com and aider.chat were blocked in that session, so those two rest on arXiv and secondary sources" (`2_free-software.md:3`). The folder README explains the tags: "`[V]` checked against a primary page that day, `[S]` search snippet or secondary source, `[M]` from memory" (`README.md:4-5`). So any `[M]` claim had no source even when it was written.

## Claims, named sources, verdicts

| line | claim | tag | source named in the note | verdict |
|---|---|---|---|---|
| :6 | RAPTOR clusters, summarises and recurses into a tree, then searches the tree or all levels at once; MIT licence | M | github.com/parthsarthi03/raptor | NOT CHECKED |
| :7 | GraphRAG builds an entity graph with a Leiden community hierarchy and a model-written report per community; MIT; indexing is expensive | M | github.com/microsoft/graphrag | NOT CHECKED |
| :8 | LazyGraphRAG uses no model at index time; Microsoft puts its indexing at 0.1% of GraphRAG's cost | S | "Microsoft's own figures", no URL | NOT CHECKED (no locatable source) |
| :9 | LightRAG is MIT; HippoRAG is MIT and runs PageRank seeded from the question's entities | M | none | NOT CHECKED (no source) |
| :10 | Letta/MemGPT keeps core blocks in context with a hard size limit and pages the rest; Apache-2.0 | M | none | NOT CHECKED (no source) |
| :11 | A-MEM: Zettelkasten-style notes, MIT, needs ChromaDB, no token claim | V | none named | NOT CHECKED |
| :12 | Context-Folding folds a branch of work to a summary on return; context "up to 10x smaller" | S | arXiv 2510.11967 | NOT CHECKED |
| :15 | aider repo-map: tree-sitter definitions and references, ranked by PageRank, fitted to a token budget of about 1k | S | none (aider.chat was blocked, `:3`) | NOT CHECKED |
| :16 | repomix `--compress` keeps signatures and cuts bodies; "~70%" with no method; MIT | V | none named | NOT CHECKED |
| :17 | Serena: symbol-level tools over a language server; no numbers; GPL-3.0 | V | none named | NOT CHECKED (see note 3) |
| :18 | codebase-memory-mcp: one binary, graph in SQLite, no model; its preprint reports 10x fewer tokens across 31 repos; MIT; has a Windows build | V | "Its preprint", no ID | NOT CHECKED |
| :19 | claude-context needs Milvus and an embedding provider; "~40%" by its own test; MIT | V | none named | NOT CHECKED (see note 2) |
| :20 | graphify's "80%" claim is for the paid cloud product only | V | none named | NOT CHECKED (see note 1) |
| :23 | rtk: 60-90% on command output, an estimate rather than a token count; CLI Apache-2.0, engine BUSL-1.1 | V | none named | NOT CHECKED |
| :24 | claude-mem: its README says the 1/10 ratio is not a measured saving; Apache-2.0 | V | "Its README" | NOT CHECKED |
| :25 | context-mode: median 99.4% smaller in bytes on 36 rows; Elastic License 2.0 | V | none named | NOT CHECKED |
| :26 | caveman: 33.2% fewer input tokens on 6 synthetic tasks; beat "answer concisely" by 3% at the median; its rules cost about 1,160 tokens; Apache-2.0 | V | none named | NOT CHECKED |
| :27 | Headroom: 21-57% fewer input tokens on 4 seeded cases; Apache-2.0 | V | none named | NOT CHECKED |
| :28 | TokenEconomizer: 23.6% (Sonnet) and 30.9% (Opus) lower cost at equal pass rate; vendor numbers | S | arXiv 2610.22732 | NOT CHECKED |
| :29 | basic-memory: Markdown notes with typed relations, works with Obsidian; AGPL-3.0 | V | none named | NOT CHECKED |
| :30 | ruflo / claude-flow makes no token-saving claim | V | none named | NOT CHECKED |
| :33 | Observation masking costs about half as much as model summaries with the same solve rate (SWE-bench Verified) | S | arXiv 2508.21433 | NOT CHECKED |
| :34 | Anthropic context editing plus the memory tool: 84% fewer tokens on a 100-turn web-search test | S | none | NOT CHECKED (no source) |
| :35 | Code execution with MCP: "150k to 2k tokens" is an illustration with no method given | V | none named | NOT CHECKED |
| :36 | ACE merges bullets with ids by code instead of having a model rewrite them | S | arXiv 2510.04618 | NOT CHECKED |
| :37 | LLMLingua-2 is lossy on code and needs torch | V | none named | NOT CHECKED |
| :38 | TOON uses about 59% fewer tokens than indented JSON on flat data; CSV is smaller still on pure tables | V | none named | NOT CHECKED |
| :41 | Obsidian CLI has been official since 1.12 and drives the running app | S | none | NOT CHECKED |
| :42 | JSON Canvas is an open format; group nodes give containment | M | none | NOT CHECKED |
| :43 | Bases, Dataview, Breadcrumbs (`up`/`down` frontmatter) | M | none | NOT CHECKED |
| :46 | context-mode (ELv2) and the rtk engine (BUSL) are source-available; basic-memory is AGPL, Serena GPL | — | repeats lines 17, 23, 25 and 29 | NOT CHECKED |

## Notes from other files in this folder

These are not source checks. They are the only evidence in the repository that bears on the claims.

1. **graphify (:20)** – another agent's note in the same session agrees: "Token claims: "80% fewer" is the cloud product's. BENCHMARKS.md says packing a whole repo is "roughly 20x the tokens". No method given." (`3_herdr-and-graphify.md:33`). That note gives graphify's licence as "Apache-2.0 / MIT" (`3_herdr-and-graphify.md:26`). It is still not the primary source.
2. **Contradiction on claude-context (:19)** – `4_what-was-built-from-it.md:24` lists "ruflo, claude-context, LLMLingua" with the reason "no token claim; needs a vector database; needs torch and is lossy on code". That reason doesn't fit claude-context, because `2_free-software.md:19` gives it a "~40%" claim from its own test. The three reasons probably map one-to-one onto the three tools, which would make the "no token claim" part about ruflo. The wording is ambiguous either way.
3. **Serena's licence (:17, :46)** – from memory, Serena (oraios/serena) is MIT-licensed, not GPL-3.0. I could not confirm this, but check it before relying on the GPL caution in `:46`.
4. **Few sources given** – the README says each file comes "with its sources" (`README.md:3-4`). This note names a locatable source for only 7 claims: 2 GitHub repos and 5 arXiv IDs (`:6, :7, :12, :28, :33, :36` cover them). Most `[V]` claims name no URL, so even with web access they would need the tool's repo or README tracked down first.
5. **Files that don't exist** – the README lists `1_claude-code-knobs.md` (`README.md:9`). I did not try that file. I did try `1_paid-tools.md` and `sources.md`, and both returned "File does not exist". I found no saved copies of the sources anywhere in the folder.

To get real SUPPORTED / NOT SUPPORTED verdicts, rerun this check with an agent that can fetch URLs. The best starting points are the five arXiv IDs and the two GitHub repos above.
