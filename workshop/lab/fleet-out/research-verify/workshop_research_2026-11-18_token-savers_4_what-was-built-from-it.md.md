I can't reach the web, so I couldn't fetch any named source directly (aider, RAPTOR, Letta, the arXiv papers, the GitHub repos and so on). Every external check below is **NOT CHECKED (source unreachable)**.

What I did instead: the folder's README says files 1–3 are the agents' reports "with its sources" (`README.md:3-4`). So I checked each finding against those reports, which record what was found, with these tags: `[V]` checked against a primary page, `[S]` search snippet or secondary source, `[M]` from memory (`README.md:4-5`). That means **SUPPORTED** below only says the research report agrees with the note. It does not confirm the original source. I also checked two of the "became" claims against the code.

## Findings and their named sources

| # | Claim (note line) | Named source | Verdict against the research reports | Sentence from the report |
|---|---|---|---|---|
| 1 | "one map, ranked, held to a budget" (`4_…md:5`) | aider repo-map | SUPPORTED (tag `[S]`; aider.chat was blocked, `2_free-software.md:3`) | "tree-sitter definitions and references, ranked by PageRank, fitted to a token budget (about 1k)." `2_free-software.md:15` |
| 2 | "parents made from children; search all levels at once" (`:6`) | RAPTOR | SUPPORTED (tag `[M]`, from memory only) | "cluster, summarise, recurse into a tree; search the tree or all levels at once." `2_free-software.md:6` |
| 3 | "no model at index time" (`:7`) | LazyGraphRAG | SUPPORTED (tag `[S]`) | "no model at index time; summarising is put off to the question." `2_free-software.md:8` |
| 4 | "a small core always in context, the rest paged" (`:8`) | Letta | SUPPORTED (tag `[M]`) | "core blocks always in context with a hard size limit; the rest is paged." `2_free-software.md:10` |
| 5 | "fold a branch of work to a summary on return" (`:9`) | Context-Folding | SUPPORTED (tag `[S]`) | "a branch of work is folded to a summary on return; context \"up to 10x smaller\". arXiv 2510.11967." `2_free-software.md:12` |
| 6 | "a pointer instead of the payload" (`:10`) | context-mode, caveman, observation masking | PARTLY. context-mode and observation masking fit. caveman's entry describes a terse reply style, not pointers. | "large outputs go to a sandbox and an index" `2_free-software.md:25`; "old tool outputs replaced by placeholders" `:33`; caveman: "33.2% fewer input tokens… its terse style beat \"answer concisely\"" `:26` |
| 7 | "symbol-level reads" (`:11`) | Serena, repomix | PARTLY. Serena fits. repomix is described as cutting bodies, not as symbol-level reads. | "symbol-level tools over a language server" `2_free-software.md:17`; "signatures kept, bodies cut" `:16` |
| 8 | "`up:` / `down:` in frontmatter" (`:12`) | Breadcrumbs, basic-memory | PARTLY. Breadcrumbs fits (`[M]`). For basic-memory the report mentions typed relations, not `up`/`down`. | "**Breadcrumbs** (`up`/`down` frontmatter) [M]" `2_free-software.md:43`; "Markdown notes with typed relations, Obsidian-compatible" `:29` |
| 9 | "rules that load only for matching paths" (`:13`) | Claude Code `.claude/rules` + `paths:` | SUPPORTED | "`.claude/rules/*.md` with `paths:` load only when a matching file is read or edited." `1_claude-code-knobs.md:25` |
| 10 | "a model switch empties the cache" (`:14`) | Claude Code prompt caching, PreModelSwitch | SUPPORTED | "Cache is emptied by: `/model`, …" `1_claude-code-knobs.md:39`; "PreModelSwitch gets `context_tokens`, `prompt_cache_warm`, `estimated_cache_write_usd` and may answer allow, deny or ask." `:34` |
| 11 | "force cheap subagents" (`:15`) | `CLAUDE_CODE_SUBAGENT_MODEL_FORCE` | SUPPORTED | "`CLAUDE_CODE_SUBAGENT_MODEL_FORCE=1` beats the agent file (v2.1.257+)." `1_claude-code-knobs.md:14` |
| 12 | "budget on graph queries, one heading instead of a file" (`:16`) | graphify | SUPPORTED | "`token_budget` on the three query tools. `get_section` for one heading instead of a file." `3_herdr-and-graphify.md:36` |
| 13 | "wait, do not poll" (`:17`) | herdr `hc wait --children` | SUPPORTED | "`hc wait --children all\|any` and `hc events --children-of` instead of reading terminals in a loop." `3_herdr-and-graphify.md:16` |

## "Left, and why" claims

| # | Claim | Verdict | Sentence |
|---|---|---|---|
| 14 | `updatedInput`: in auto mode a changed call can be denied, and "allow" skips the ask rules (`:20`) | SUPPORTED | "With no `permissionDecision`, auto mode can deny the changed call; with `\"allow\"` the permission prompt is skipped." `1_claude-code-knobs.md:32` |
| 15 | `trim.pointer` uses PostToolUse `updatedToolOutput` (`:10`, `:20`) | Mechanism SUPPORTED. That trim.pointer uses it is NOT CHECKED. | "PostToolUse `updatedToolOutput` replaces what the model sees of a tool's result" `1_claude-code-knobs.md:33` |
| 16 | `hc run --label` would be refused by `herdr.verbs` (`:21`) | NOT CHECKED (I didn't read `herdr.verbs`). The report only confirms that the flag exists. | "`hc run`: `--name --cwd --on --label K=V …`" `3_herdr-and-graphify.md:8` |
| 17 | The same guard refuses role templates (`:22`) | NOT CHECKED | — |
| 18 | Model-written summaries cost tokens at every rebuild (`:23`) | NOT CHECKED (no source named) | — |
| 19 | ruflo has no token claim; claude-context needs a vector DB; LLMLingua needs torch and is lossy on code (`:24`) | SUPPORTED | "**ruflo / claude-flow** [V]: no token-saving claim." `2_free-software.md:30`; "**claude-context** [V]: needs Milvus and an embedding provider." `:19`; "**LLMLingua-2** [V]: lossy on code; needs torch." `:37` |

## "Became" claims checked against the code

- Row 1, "at most 1,200 bytes and 12 children (`fractal.base`)": **SUPPORTED**. `CAP, FAN, TIES = 1200, 12, 5          # bytes per card, children per card, ties per card` (`loadout/kits/find/fractal/fractal.base/fractal.py:34`).
- Row 2, `fractal.py find` searches all levels: **SUPPORTED**. "`find   \"<words>\" [repo] [--budget BYTES]   the best cards at every scale at once`" (`fractal.py:6`).
- Row 3, "built from graph.json alone, in seconds": **SUPPORTED**. "the cards are rebuilt from graph.json alone, in seconds, whenever it is newer." (`fractal.py:20`)
- Row 8, the root card at session start: **SUPPORTED**. "`hook   SessionStart hook: prints the root card`" (`fractal.py:7`).
- Rows 5, 6, 7 and 9–13 (`fractal_helper.py fold`, `trim.pointer`, symbol card `src path:line`, `fractal.obsidian`/`say:`, `fractal.rules`, `cache.keep`, the `deep-read`/`lead-helpers` presets): **NOT CHECKED**.

## Weak spots

- The support for RAPTOR, Letta and Breadcrumbs comes from the agent's memory (`[M]`). aider repo-map, LazyGraphRAG, Context-Folding and observation masking come from search snippets or secondary sources (`[S]`). None of these were checked against a primary page.
- In three rows (6, 7, 8), one of the named sources doesn't back the finding as the reports describe it: caveman, repomix and basic-memory.
