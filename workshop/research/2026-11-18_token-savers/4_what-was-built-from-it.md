# From finding to piece

| finding | source | became |
|---|---|---|
| one map, ranked, held to a budget | aider repo-map | every card is at most 1,200 bytes and 12 children (`fractal.base`) |
| parents made from children; search all levels at once | RAPTOR | `fractal.py find` |
| no model at index time | LazyGraphRAG | cards are built from graph.json alone, in seconds |
| a small core always in context, the rest paged | Letta | the root card at session start; `open` for the rest |
| fold a branch of work to a summary on return | Context-Folding | `fractal_helper.py fold`: RESULT / FILES / OPEN |
| a pointer instead of the payload | context-mode, caveman, observation masking | `trim.pointer` (PostToolUse `updatedToolOutput`); the helper's brief is a file the lead never reads |
| symbol-level reads | Serena, repomix | a symbol card's `src path:line`, read with offset and limit |
| `up:` / `down:` in frontmatter | Breadcrumbs, basic-memory | `fractal.obsidian` notes; `say:` is read back into the cards |
| rules that load only for matching paths | Claude Code `.claude/rules` + `paths:` | `fractal.rules`: a folder's card arrives when a file there is first touched |
| a model switch empties the cache | Claude Code prompt caching, PreModelSwitch | `cache.keep` asks first, with the token count and price |
| force cheap subagents | `CLAUDE_CODE_SUBAGENT_MODEL_FORCE` | the `deep-read` preset only (elsewhere a chosen model is kept) |
| budget on graph queries, one heading instead of a file | graphify | a document symbol's card names `graphify section`; `deep-read` says `--budget 800` |
| wait, do not poll | herdr `hc wait --children` | the helper flow in `lead-helpers` and `deep-read` |

## Left, and why
- **Rewrite a command before it runs (`updatedInput`)**: in auto mode a changed call can be denied, and answering "allow" would skip Max's ask rules. `trim.pointer` gets the same saving after the command, touching nothing.
- **`hc run --label`**: `herdr.verbs` lets a lead start plain `claude` with `--model` only; a label would be refused.
- **herdr templates for helpers**: the same guard refuses role templates until roles are designed.
- **Model-written summaries on cards**: costs tokens at every rebuild; Max's own `say:` line does the job where a gist is weak.
- **ruflo, claude-context, LLMLingua**: no token claim; needs a vector database; needs torch and is lossy on code.
