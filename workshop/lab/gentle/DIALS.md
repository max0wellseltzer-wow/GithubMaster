# Dials: what changes how a Claude Code session spends, and from where

Checked on 2026-12-10 for Claude Code 2.1.341 (the sessions of `depth`, `layers` and `gear` ran on 2.1.345), three ways: the docs at code.claude.com (hooks, settings,
model-config, environment variables), the name tables of the installed binary (it is compiled, so names could be
read and code paths could not), and, where a row says "measured", a live model in this folder. Each doc claim
was given to a second agent to refute. This page expires when the CLI changes (article 8).

## Can a hook turn it?

**No hook output sets reasoning effort, the thinking budget, the output cap or the model.** A hook can read the
effort (`$CLAUDE_EFFORT`) and cannot write it. What a hook can do:

| Hook lever | What moves | Standing |
|---|---|---|
| `PreToolUse` `updatedInput`: rewrite a tool call (cap a Read's `limit`) | what the tool gives back | documented; measured in `cap` |
| a `PreToolUse` command that waits | seconds; no difference in cost was shown | measured in `pause`: 3.3 against 3.0, chance 0.111 at 5 runs a side |
| `PreToolUse` `permissionDecision: deny`, or exit 2 | the call is not made; the model spends turns going round it | documented |
| `additionalContext` (SessionStart, UserPromptSubmit, PreToolUse, PostToolUse, Stop; 10,000 characters a time) | adds input tokens; can carry words about pace | documented; pace by words measured in `breath` |
| `Stop` with `decision: block`, or exit 2 | adds turns | documented |
| `PostToolBatch` exit 2; `continue: false` on the events that honour it | ends the loop early | documented (some events discard `continue`) |
| `PreCompact`: stdout shapes the summary, a block skips the compaction | context size from then on | documented |
| `PreModelSwitch` deny | stops a requested `/model` switch; cannot pick a model, cannot stop a fallback | documented |
| `CLAUDE_ENV_FILE` at SessionStart | the environment of later Bash commands only, never the CLI itself | documented |
| `PostToolUse` `updatedToolOutput` (replace what the model sees of a result) | tool result tokens | one reading of the docs found it, the check did not: unsettled |
| a hook that rewrites the project's settings file mid-session | nothing within the turn: the level the session reports and its thinking both stay those of the start | measured in `gear`, headless, one prompt, CLI 2.1.345: in 20 sessions rewritten before the main think (the file seen changed in each) every later hook was told the starting level, and thinking after was 3,909 tokens geared down against 3,672 left high and 1,257 left low. A later turn, an interactive session and `/effort` were not tested |

## Set when the session starts

| Dial | How | Standing |
|---|---|---|
| reasoning effort | `--effort <low\|medium\|high\|xhigh\|max>`; `CLAUDE_CODE_EFFORT_LEVEL` (beats the rest); `effortLevel` in project settings or `--settings` (the docs say a user-level one is ignored on the 5.5 models); `/effort` mid-session | measured in `effort`; `effortLevel: "max"` ran like the default |
| a ceiling or a lock on effort | `maxEffortLevel`, `lockedEffortLevel` | documented, not measured |
| thinking off | `MAX_THINKING_TOKENS=0`, `alwaysThinkingEnabled: false`, `CLAUDE_CODE_DISABLE_THINKING` | only on models that can turn thinking off. Haiku 5.5 cannot: with `MAX_THINKING_TOKENS=0` one session still thought 494 tokens |
| how much a command or a tool may give back | `BASH_MAX_OUTPUT_LENGTH` (characters), `MAX_MCP_OUTPUT_TOKENS` | `BASH_MAX_OUTPUT_LENGTH` measured in `cap` |
| output cap per request | `CLAUDE_CODE_MAX_OUTPUT_TOKENS` | documented, not measured |
| a ceiling on the run | `--max-turns`, `--max-budget-usd`, `--task-budget` | documented, not measured |
| the model | `--model`, `ANTHROPIC_MODEL`, `/model`; fast mode (`/fast`: faster output at a higher price) | `--model` is how every live model here picks its model |
| how long the prompt cache lives | `promptCacheTtl` or `CLAUDE_CODE_PROMPT_CACHE_TTL` (`5m` or `1h`) | measured in `pause`: these sessions write a 1-hour cache unless told otherwise |
| prompt cache off | `DISABLE_PROMPT_CACHING` | documented, not measured |
| when compaction runs | `CLAUDE_CODE_AUTO_COMPACT_WINDOW`, `autoCompactWindow`, `DISABLE_AUTO_COMPACT` | documented, not measured |

## The short answer

The dials that change how hard a session thinks are set from outside it, when it starts: a setting, a variable
or a flag. Hooks work on what goes in and out around the model: they can wait, trim, refuse, stop or add words.
Four of the seven live models here turn one dial of each kind: `effort` (a setting), `pause` (a hook that waits),
`cap` (a hook that rewrites, plus a variable) and `breath` (words, and a tool). `depth` and `layers` turn effort
and GithubMaster stacks on harder jobs, and `gear` tries the one indirect route from a hook to effort.
