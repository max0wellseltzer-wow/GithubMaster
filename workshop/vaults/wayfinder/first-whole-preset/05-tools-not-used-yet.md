type: research
status: closed
blocked-by: 02

## Question

Free software and Claude implements (plugins, skills, MCP servers, connectors, prompts, settings) that
GithubMaster does not use yet and that could lower usage on a long project, beyond what
`workshop/research/2026-11-18_token-savers/` already covers. For each: what it does, what it is measured to
save and by whom, what it costs to run, and what in GithubMaster it would pair with.

## Resolution

2026-11-22. Detail in `05-tools-not-used-yet.findings.md`; every web fact is a search snippet [S], none is our
measurement. Installed and unused by `loadout/`: Token Optimizer, TokenEconomizer, caveman, ruflo, Context7,
Trail of Bits; Codex and effort-optimizer installed but off. First to measure: Token Optimizer (targets
re-reads; 15 hooks; may overlap RTK and trim.pointer), then Codex (moves whole tasks off Claude), pyright-lsp,
ast-grep. Likely to cost more than they save: a second code map beside fractal and graphify, and effort switches
that empty the prompt cache.
