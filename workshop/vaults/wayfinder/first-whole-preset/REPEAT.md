# Repeat the long-cheap way of working elsewhere

Max asked (2026-11-23) how to open every setting, piece and Claude implement this map's sessions use to
save usage, in a new project, a new git repo or a new Claude session, and whether a handoff is enough.

A handoff is not enough. It carries what a session knew: decisions, the next step. It does not carry
settings. Those live in four places, and only one of them travels with git.

| where it lives | what | reaches a new session |
|---|---|---|
| Max's settings on this PC (`~/.claude/settings.json`, `~/.claude/skills`, `~/.claude/agents`, `~/.claude/CLAUDE.md`, `C:/Program Files/ClaudeCode/CLAUDE.md`) | model and effort per model, output style Concise, tool search on, skill listing at 3%, 20 skillOverrides, plugin switches, compaction window, auto memory off, git instructions off, goal check-ins off, prompt suggestions off, escape-proof and turn_log hooks; skills graphify, librarian, skill-maestro; agents lean-worker and lean-finder | by itself, in any folder on this PC; on another PC, never |
| programs on this PC | rtk, graphify, git, the skill library at `C:/brain/skill-library` | by itself on this PC; `presetGHM.py show` checks the first three |
| the repo's committed `.claude/settings.json`, `.mcp.json`, `.claude/hooks/`, `.claude/preset.md` | the pieces' hooks, deny rules, the graphify MCP server, the workflow steps | with every clone |
| the repo's `.claude/settings.local.json` (git leaves it out) | the preset's limits (`env`), its `settings` such as promptCacheTtl | not with a clone: apply the preset again |

## A new repo or project

1. The preset is on branch `claude/githubmaster-refactor-932f78` until Max merges it. Before then, use this
   worktree's copy: `C:/GithubMaster/.claude/worktrees/gifted-lamarr-1781ec/loadout/presets/presetGHM.py`.
   After the merge, `C:/GithubMaster/loadout/presets/presetGHM.py`.
2. `python <presetGHM.py> show long-cheap` lists the pieces, the limits, the steps, and checks what it needs
   from outside the repo: `ok`, or `MISSING` with how to get it.
3. `git init` if the folder is not a repo yet, then `python <presetGHM.py> apply long-cheap <folder>`.
4. Open a new Claude Code session in that folder. If it asks whether to use the graphify server from
   `.mcp.json`, say yes. The session starts with the repo's card and the workflow steps.
5. After a fresh clone of that repo, run step 3 again: the limits are in the file git leaves out.

## A new session for the same work

Open it in the same folder. Everything in the table reaches it. What it does not have is this
conversation: give it the handoff (run `/mattpocock-skills:handoff` yourself; Claude may not start that
skill), or, where compact.base+packet is installed, the state packet it prints at start.

## What this map's sessions had that long-cheap does not carry yet

Unmeasured, so left out of the preset until a bench row says each one earns its tokens (ticket 14):

| lever | how to add it by hand |
|---|---|
| caveman voice, ultracave | the caveman plugin is on for every project; put `"CAVEMAN_DEFAULT_MODE": "ultracave"` in the repo's `env`, or type `/ultracave` |
| subagents on haiku | `"CLAUDE_CODE_SUBAGENT_MODEL": "claude-haiku-5-5"` in `settings.local.json` `env` |
| compaction at 70% | `"CLAUDE_AUTOCOMPACT_PCT_OVERRIDE": "70"` in `settings.local.json` `env` |
| a subagent told what its session was told | `python <GithubMaster>/loadout/kits/subagents/subagents.base/install.py <folder>` |
| tokeneconomizer, token-optimizer | plugins, on for every project in Max's settings |

## What only Max can do

- Type a skill marked user-only, such as `/mattpocock-skills:handoff`.
- Authenticate a claude.ai connector (Notion, Asana, Atlassian, HubSpot, Carta): none is proven to save
  usage yet (ticket 10).
- Choose the permission mode and the model in the app when a session starts.
- Merge the branch, so `C:/GithubMaster` itself has the preset.
