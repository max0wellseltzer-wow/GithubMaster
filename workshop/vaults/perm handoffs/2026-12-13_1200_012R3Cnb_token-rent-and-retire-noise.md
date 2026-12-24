# Handoff: token rent in start hooks, and retire's list read against noise

Written 2026-12-13 by session 012R3CnbKypv6kk65xDB7HAL (branch claude/elegant-ptolemy-5s3u45, both repos).
PR #312 (merged 2026-12-13) holds the first two waves; this note's own branch holds the third.

## The aim, in Max's words (2026-12-12)

> "there are a lot of ways that githubmaster causes us to waste tokens. Find the ones that do not help long term
> savings for claude weekly usage. Remove them or edit them ..."
> "do not remove anything that objectively improves quality either"
> "you must know how it helps and what measure of quality it increases to let something that uses excessive
> claude usage to stay"
> "you have to understand the entire context of ghm and the goals and functions of ghm holisticly"

## How it was found (repeat this, do not re-derive)

Run every hook in `.claude/settings.json` with a fake event and count stdout bytes (a 15-line script: load the
settings, replace `$CLAUDE_PROJECT_DIR`, pipe a JSON event, `len(stdout)`). Per-prompt and Stop hooks were all
silent on ordinary prompts; the cost was in start text, in subagent text, and in lines that make a session spend a
whole turn ("tell the owner first"). Each cost was then held against its evidence (PROOF.md,
`workshop/research/2026-12-04_lace-1-start-load`, `lace-2-map-ab`, `retireGHM.py`).

## What was changed, and why each was waste

| Wave | Where | Was | Now |
|---|---|---|---|
| 1 (#312) | `loadout/doctorGHM.py` `user_servers` | graph_serve.py called "not run" in a folder whose graph server graphify.cloud registers in ~/.claude.json: a "tell Max first" turn every cloud start | counted as run |
| 1 | `loadout/readyGHM.py` `DESKTOP` | "obsidian not ready, tell the owner first" in every cloud start; obsidian.inbox needs no app | cloud start silent about desktop apps; `--check` still lists them |
| 1 | `subagents.base/subagent_start.py` `FOR_TYPE` | every subagent paid ~4.3 KB | apex agents 1.8 KB (cards only; their body has the rules), claude-code-guide and statusline-setup 0 |
| 1 | `graph_map.py` | under its 900 B cap no file fits, yet it said "find it below" and "(+1428 more files not shown)" | no false pointer |
| 1 | `idle_handoff.py` `KEEP` | in the cloud the idle wake wrote a note nobody committed: lost with the container | cloud sessions are told to push it |
| 1 | `graph_fresh.py` | a folder of repos said "fresh" per repo every start | silent when all fresh, as one repo was |
| 1, 3 | `fractal.py` `helped` | "BEFORE any grep, run fractal" beside frugal's "graphify before grep" | the line follows the preset: graph-first presets get "card index for folders, files and notes"; fractal-first (brain's sure-quality) keep "BEFORE any grep" |
| 2 (#312) | `workshop/research/2026-12-12_retire-noise-forge/` | (new) | fascination-forge sketch, see below |
| 3 | `workshop/bench/retireGHM.py` `retire_called` | a piece got removal lines when ANY row said COSTS | lines only when `odds()` (all questions, one test, Benjamini-Hochberg) calls it COSTS |
| 3 | brain `.claude/hooks/` | old copies of subagent_start, graph_fresh, fractal | the same edits carried (brain branch of the same name) |

## The finding worth keeping

rent() judges each row alone at 1 in 20. retire listed a piece if any row said COSTS, so a piece with 11 testable
rows is listed by noise alone about 43% of the time. Forge (`forge.py`, 5 s): any-row rule crowned 75/200 no-effect
worlds (BREACHED), the pooled rule 7/120 (CALIBRATED); both caught a planted +25%. reads.fence and reads.once, the
only pieces retire listed, are at noise level and odds() calls neither, matching PROOF.md's long series.

## Kept on evidence (do not reopen without new evidence)

- subagent_start for repo agents: cost per right 0.42 with vs 0.54 without (lace-1, C1).
- idle_handoff: about 25% of cost saved (simulated on Max's transcripts, 2026-11-23).
- frugal preset: $0.834 vs bare $0.846, 30/30 right (stack tournament 2026-12-12).
- the card index itself: only its wording changed.

## Open, and whose

- Max: project skills cost ~2,270 tokens a session in their listing, with no usage evidence; marking unused ones
  `user-invocable-only` is a `.claude/settings.json` edit sessions are denied.
- Max: the Deck block (both CLAUDE.md files) loads every request; `deck` is absent in the cloud. His dated rule.
- Anyone: none of the hook-text changes has a bench run yet. Next long-cloud series on frugal reads them.
