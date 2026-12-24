# cloud-environment

Copies of what lives on Anthropic's servers and not in git: the Claude cloud environments and the scheduled
tasks. Any of it can be changed by a click nobody reads. If it is not in this repo, it is not safe.

## What is where

| Path | Holds |
|---|---|
| `GithubMaster-research/` | the environment GithubMaster's cloud sessions run in (its setup script runs `loadout/cloudGHM.py`) |
| `Default-unrestricted/`, `Default-limited/` | the two environments both named "Default" (ids in their `network.md`) |
| `ScrapandnotesANDSPARE/` | the environment of that name |
| `neural-lace-bracehybridbrain0/` | the multi-repo environment (GithubMaster, deck, assay, brain, ...); `DECK_REMOTE` puts its sessions on deck's shared memory; its setup script runs `loadout/cloudGHM.py` (since 2026-12-19) |
| `scheduled-tasks/` | the account's scheduled tasks, on and off, with full settings and prompts (`tasks.json`). One-time reminders a session set for itself (PR check-ins) are left out: they live hours |
| `record.py` | writes a new version, only if something changed (below) |
| `nightshift/` | GHM night shift, a Claude Managed Agent that opens one proven fix a run as a draft PR: its prompt, task, rubric and runner (`nightshift/README.md`) |

Each record folder has `CHANGELOG.md` (one line per version) and `versions/vNNN_YYYY-MM-DD/` (one full copy
each). The newest version folder is the current state.

## Rules

1. Never edit or delete an old version folder. Old versions are the undo.
2. Record with `record.py`, not by hand, in the same session as the change. Commit and push. Not pushed means not done.
3. Never write a secret (key, token, password) here. Variables are recorded by name only.

## Record a change

1. Call `get_environment` (the environment's id, or none for this session's) or `list_triggers` (limit 100).
   GithubMaster's own sessions are not handed `list_triggers` since 2026-12-04 (`.claude/settings.json` denies it):
   record scheduled tasks from a session of another repo, or keep the tool first with
   `python loadout/kits/limit/tools/tools.connectors/install.py . --keep mcp__claude-code-remote__list_triggers`
   and start a new session.
2. Save its result, as it came, to a file in the scratchpad.
3. From the repo root run
   `python cloud-environment/record.py env cloud-environment/<folder> <saved.json> --who "<who asked>" --why "<why>"`
   (`tasks` instead of `env` for scheduled tasks). It prints what changed, or says "no change" and writes nothing.

Only the environment a session runs in shows its setup script and variable names; the others record network only.

## Undo a bad change

1. Open the version folder you want back.
2. claude.ai, Code, the environment's settings: paste that version's setup script and hosts. Save.
3. Record again (above), so the undo is a version too.

What a version cannot bring back: variable values and network secret values (never recorded), the environment's
description, and the setup script of an environment no session ran in. A scheduled task is rebuilt by hand from
its entry in `tasks.json`.
