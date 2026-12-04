# Research, 2026-12-04: grounding for the neural lace

Question: what does a Claude Code session spend on, which of that can code do instead of the model, what here already
does it, and what do Anthropic's own docs allow a hook to do? Asked by Max ("map everything so we have the context
actually needed"), for the map `workshop/vaults/wayfinder/neural-lace/` and the workflow `.claude/workflows/lace-loom.js`.

21 readers, one note each. Sourcing: a doc fact is a line `Q| <mirror>/<file> | <verbatim quote>`; a repo fact is
`<repo>/path:line`. Every one was checked by code, not by a model: 979 quotes found in their files and 302 path:line
references valid (2026-12-04, cloud session). `<mirror>` is a folder made by `fetch_docs.py`; `<repo>` is this
checkout; `<scratch>` was the session's temporary folder and is gone. The docs belong to Anthropic and are not kept here.

    python -B workshop/vaults/sources/research/2026-12-04_neural-lace/fetch_docs.py /tmp/claude-docs
    python -B workshop/vaults/sources/research/2026-12-04_neural-lace/quotecheck.py --mirror /tmp/claude-docs

A note's "measured" cell repeats what its source says with its sample size; nothing in the notes was re-measured except
the session ledger, the hook meter, the hindsight replay and the selftests the readers ran. Line numbers in the repo
drift: a failing `path:line` after later commits is expected.

| note | what it holds |
|---|---|
| `notes/docs-hooks.md` | every hook event: what it receives and what its output can change (block, rewrite, replace, add context) |
| `notes/docs-cost.md` | how the cache, TTLs, compaction, thinking and every cost-related setting and variable are documented |
| `notes/docs-surfaces-1.md` | skills, subagents, commands, output styles, plugins, memory, system prompt: what each loads and when |
| `notes/docs-surfaces-2.md` | headless runs, transcripts and session storage, channels, messaging, workflows, telemetry |
| `notes/docs-practice.md` | Anthropic's best practices and engineering posts as ranked principles, with what code could enforce |
| `notes/docs-platform.md` | API levers (context editing, memory tool, tool search, effort ...) and which a session can reach |
| `notes/hooks-plumbing.md` | how hooks are wired here, what each costs in ms, what one dispatcher would need |
| `notes/find-kits.md`, `remember-kits.md`, `limit-kits.md`, `shrink-kits.md` | every piece in those kit groups: mechanism, event, what was measured, what lost |
| `notes/verify-by-code.md` | the checks and guards that hold the model instead of the model checking itself |
| `notes/bench.md` | how a saving is proved here, what is free to run, what an exam costs |
| `notes/evidence.md` | first-whole-preset read for: where cost goes, every saver's number, every dead idea, open leads |
| `notes/presets-and-rulings.md` | the rules a new piece, preset and hook must obey; Max's rulings, quoted |
| `notes/brain-brace.md` | the `.brace` format, its matcher and transcript miner in the brain repo |
| `notes/skill-routing.md` | how a task is matched to a skill today, how fast, how often right |
| `notes/session-ledger.md` | a token ledger of this cloud session's own transcripts, by code |
| `notes/lab-apps-cloud.md` | lab probes, apps, the cloud environment, the top-level `loadout/` tools |
| `notes/vault-lessons.md` | lessons, incidents and judged outside tools already in the vaults |
| `notes/other-repos.md` | assay, autotrade.2 and brain: what a session pays there, and how assay learns from history |

## What the lace was built on (each with its note)

- A `UserPromptSubmit` hook can reject a prompt and show its own text to the user; that text is not added to the
  model's context (`docs-hooks.md`). So code can answer a prompt with no model request. Nothing here ran at prompt
  time before (`hooks-plumbing.md`, gap G2). This is `route.reflex`.
- Measured in this session over 23 transcripts: 94.2% of tokens processed were cache re-reads, 57.3% of prompt tokens
  were the start context read again on every request, thinking was 56.7% of output, and a default workflow agent
  started at about 68,000 tokens (`session-ledger.md`). The lean agent types started under 9,000 in the same session,
  so `lace-loom` uses them.
- On Max's 1,680 transcripts the cost was reads 47.6%, writes 35.0%, output 17.4%; returns after an idle hour were
  10.4% of all cost (`evidence.md`). This is the idle toll in `route.reflex`.
- Text told to every session lost on the bench: rule cards +11% to +15%, a graph map at start +67%, the smallest
  start +43% to +47% (`evidence.md`). So `route.focus` is silent unless its learned table clears a floor.
- No piece gave file pointers at prompt time; the only one with line numbers waits for the model to call it
  (`find-kits.md`). This is `index.synapse` and `route.focus`.

## What it cost

Four reading runs, 21 agents, 4,120,031 subagent tokens (807,200 + 1,001,659 + 994,639 + 1,316,533), on the default
workflow agent at about 68,000 tokens a start. The same runs on the lean agent types would have started about 60,000
tokens smaller each; that mistake is why `lace-loom` names its agent types.
