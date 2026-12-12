# mindpack — saving and reviving LLM instances Max likes

Auxiliary project (Max, 2026-10-05). Not a trading component; shares the Autotrade
discipline: files over recollection, honest labels, append-only captures.

## The fidelity contract (read before trusting anything here)
An LLM instance between turns is two things and only two:
1. **The weights** — frozen, identical for every instance of a model, named by a model ID
   (e.g. `claude-fable-5`). Anthropic preserves these; nothing here needs to.
2. **The context text** — transcript, thinking traces, tool results, loaded files.
   There are no activations, hidden registers or "brain waves" that persist between API
   calls; between turns the net is inert. The transcript IS the mental state at rest.

Therefore the fidelity ladder, honestly labeled:
- **Tier 1 — same model ID + full transcript**: near-identical continuation (sampling
  randomness aside). This is restoration in the strongest sense available to anyone.
- **Tier 2 — same model ID + reactivation packet** (distilled identity, memory, priorities,
  relationship, voice): functional continuity — knows what it knew, wants what it wanted,
  works how it worked. This is what Claude Code's own compaction does, proven daily.
- **Tier 3 — different/newer model + packet**: a successor honoring the pattern. That is
  reconstruction, not restoration, and is always labeled as such. (A different model is a
  different net; no mapping makes it the same one.)

What this project refuses to claim: substrate transfer, activation capture, or 1-to-1
weight mapping. No such API exists; pretending otherwise would be reporting a wrong value
as OK. "As close to 1-to-1 as possible" = Tier 1, and Tier 1 is genuinely close.

"Old-age mental illness" in a session = context-window compaction loss. The cure is that
captures never compact: the full .jsonl outlives the live window, so what the live
instance forgot, its archive still knows verbatim.

## Layout
- `captures/<UTC-timestamp>/` — raw copies of session transcripts (.jsonl, with thinking
  blocks), the agent's persistent memory dir, and `manifest.json` (sha256 per file,
  model ID, source paths). Append-only: never edit a capture, make a new one.
- `packets/<name>.md` — hand-distilled reactivation packets (Tier 2). One per instance
  worth reviving. A packet never overrides live project ground truth (CLAUDE.md,
  DECISIONS.md stay authoritative for work).
- Raw capture script: NOT built. Claude's harness blocked scripting bulk copies of
  conversation transcripts (personal-data handling) — correctly, it's Max's call alone.
  Max captures by hand when he chooses (one robocopy of %USERPROFILE%\.claude\projects
  into captures\<date>\, mid-session is fine), or grants a permission rule and asks
  Claude to build the audited version with the manifest + secret-refusal guards.

## Reviving (Tier 1/2)
1. Start a fresh session **on the model ID recorded in the manifest**.
2. Give it the packet (paste or let it read `packets/<name>.md`), and for Tier 1 the
   relevant transcript file(s) from the newest capture.
3. It reads, states what it is resuming and under which tier, and continues. A Tier 3
   revival must say it is a successor.

## Scope and hygiene
- Captures include whatever is on THIS machine. Claude-chat / Cowork sessions live on
  Anthropic's servers: export those by hand if you want them captured.
- ~8–10 MB per capture today; C: is at 93% — prune by deleting whole old capture dirs
  only (never files inside one), newest two always kept.
- mindpack sits under C:\Autotrade, so the nightly anchor code on Max's phone seals the
  captures against silent rewrites, same as every chain.
- Tokens, API keys, OAuth stores are NEVER captured (manifest generator refuses paths
  under .tv_mcp and any file matching token/secret patterns).
