# Findings: tools GithubMaster does not use yet

Read 2026-11-22. Skips everything in `workshop/research/2026-11-18_token-savers/` (RAPTOR, GraphRAG, Letta,
aider repo-map, repomix, Serena, codebase-memory-mcp, claude-context, rtk, claude-mem, context-mode, caveman,
Headroom, TokenEconomizer, basic-memory, observation masking, TOON, Obsidian CLI and the Claude Code knobs).
Marks: [V] read on a primary page or on this PC's own files, [S] search snippet or secondary page, UNVERIFIED.
WebFetch was not available to this session: every web fact is [S]. No number here was measured by us.

## Installed on this PC, not used by GithubMaster
`loadout/` names none of these (grep, 2026-11-22). [V]
- Enabled: token-optimizer, tokeneconomizer, caveman, ruflo (5 plugins: core, console, mods, market-data,
  neural-trader), context7, humanizer, superpowers, mattpocock-skills, trailofbits (8 plugins), expo, vercel,
  frontend-design (the last three are what `plugins.lean` switches off).
- Installed, switched off: effort-optimizer, codex (openai-codex).
- Official, installed, no entry in `enabledPlugins`: session-report, claude-md-management, skill-creator,
  plugin-dev, math-olympiad, math-proof.
- User skills: claudeception, database-migrations, graphify, librarian, skill-maestro.

## Candidates

1. **Token Optimizer** (alexgreensh, installed, enabled). Delta Mode (a re-read returns only what changed),
   Structure Map (an unchanged re-read returns a skeleton), Bash and search compression. Its README: "~20% on
   re-reads", "~30% (up to 99% per file)", "~10%", "~15%", and on the author's 1,644 sessions 24.80M tokens
   saved, "about 8% of spent + saved". Its own numbers, partly estimated. [V] (local README)
   Cost: 15 hook entries on 12 events (hooks.json) [V]; run time UNVERIFIED. Pairs with: solo-recall, the bench.
   Could cost more: its Bash compression and RTK and `trim.pointer` all act on the same output, so two of the
   three are paid for and do nothing.
2. **Codex plugin** (openai-codex, installed, off). Hands a review or a task to Codex. [V] (plugin.json)
   Saving: the task's usage moves to the OpenAI quota; no measured figure. Pairs with: lead-helpers.
   Could cost more: Claude reads and checks Codex's result; a poor result is redone by Claude.
3. **LSP plugins**, e.g. `pyright-lsp@claude-plugins-official`: definitions, references and type errors from a
   language server instead of grep and reads. Saving UNVERIFIED (no figure found). [S]
   claude.com/marketplace/plugins/pyright-lsp. Windows: a user reports only LICENSE and README in the cache
   after install, issue anthropics/claude-code#32268 [S]. Pairs with: fractal.base (cards locate, LSP follows
   references). Could cost more: a broken install on Windows spends turns on retries.
4. **llm-tldr** (PyPI `llm-tldr`, MCP server). Function context from AST, call graph, CFG and DFG. Own table:
   21K to 175 tokens for one function, 104K to 12K for an overview. [S] pypi.org/project/llm-tldr
   Cost: a daemon rebuilds embeddings after 20 changed files; first build 30-60 s [S]. Pairs with: fractal.
   Could cost more: a second code map beside fractal and graphify is a twin; its numbers are against whole-file
   reads, a baseline fractal already beats.
5. **ast-grep** (CLI `sg`, MCP servers such as github.com/ast-grep/ast-grep-mcp, marked experimental).
   Structural search: matches code shapes, so fewer false hits than grep. Saving UNVERIFIED. [S]
   Pairs with: rtk.base, dupes.clones (copied bodies). Could cost more: an MCP server adds tool
   definitions; the CLI through Bash does not.
6. **Context7** (installed, enabled). Library docs through MCP. Saving against web pages UNVERIFIED. [V]
   (installed) Pairs with: deep-read, research tickets. Could cost more: needs `/mcp` sign-in on this PC
   (session notice); a docs answer longer than the page section needed.
7. **mem0** (Apache-2.0). Extracts facts into a store, retrieves a few per turn. Paper: over 90% lower token
   cost and 91% lower p95 latency than full context, on LOCOMO (chat memory, not code). [S]
   arxiv.org/abs/2504.19413. Cost: a model call per extraction, which the 90% may leave out (dev.to post, [S]).
   Pairs with: memory.base, the long-project memory fog. Could cost more: extraction on every turn of a long
   coding session.
8. **claude-code-router** (MIT, github.com/musistudio/claude-code-router). Sends Claude Code's requests to
   other providers or a local model. [S] Saving: routed calls use no Claude usage. Status conflicts: one
   source says it does not work with Claude Code 2.x, npm shows v3.0.18 [S]. Pairs with: lead-helpers (cheap
   helpers). Could cost more: weaker helpers produce work the lead redoes.
9. **effort-optimizer** (installed, off). Picks an effort level per prompt. [V] (plugin.json)
   Saving UNVERIFIED. Could cost more: an effort change empties the prompt cache
   (`1_claude-code-knobs.md`), so a switch per prompt can cost more than it saves. Pairs with: cache.keep.
10. **session-report** (official, installed). A report of a session's usage. Saves nothing itself; it is a
    measure for ticket 01. [V] (installed)

Also seen, not ranked: **jCodeMunch MCP** (symbol retrieval; own figure 99.6% against whole files; an old
listing says free for personal use only, and one PyPI version page is marked quarantined [S]);
**Gemini CLI** as a free large-context reader (free sign-in tiers reported ended 2026-06-18, moved to
Antigravity CLI [S], geminicli.com/docs/resources/quota-and-pricing); **API context editing**
`clear_tool_uses_20250919` (reachable from Claude Code itself: it sends it when `CLAUDE_CODE_EXTRA_BODY` in the shell
environment or in a `--settings` file names it, not from a project settings.json `env`; seen live 2026-11-24,
CLI 2.1.331, haiku, one run, 8,541 tokens cleared, research note r18 findings 14-16 in the session scratchpad;
an undocumented door, a lead only; clearing invalidates the cached prefix [S],
platform.claude.com/docs/en/build-with-claude/context-editing); Claude Code's own microcompact (clears old
tool results, no model call; only reverse-engineered descriptions found, settings UNVERIFIED [S]).

## Ranking by expected net saving, and why
1. Token Optimizer: already installed and running, so testing it costs nothing new; aims at re-reads, which
   fractal and RTK do not touch. Must be measured with RTK and `trim.pointer` off and on, to find the double.
2. Codex plugin: the only candidate that moves whole tasks off Claude usage, and it is already installed.
3. LSP plugin: replaces grep-and-read chains; no start-up text beyond a tool; Windows install is the risk.
4. ast-grep CLI: no hook, no start-up cost, Bash only.
5. Context7: installed; saves only when docs are needed.
6. claude-code-router: large if it works with current Claude Code; unverified that it does.
7. mem0: measured, but not on code, and its extraction cost is unclear.
8. llm-tldr: strong own numbers, but a twin of fractal; take ideas, not the tool.
9. effort-optimizer: likely to cost more than it saves while effort changes empty the cache.
10. session-report: a measure, not a saving.
