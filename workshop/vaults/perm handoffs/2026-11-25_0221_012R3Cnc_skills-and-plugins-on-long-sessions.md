# Handoff: every skill and plugin Max named, tested on long sessions (2026-11-24/25, cloud session 012R3Cnc)

Written in the vault on Max's word (he typed `/handoff`; that command is not installed in cloud sessions, so
this note was written by hand). It points; the files hold the state. The whole experiment is ticket 20.

## Start here

1. Branch `claude/sleepy-volta-v7j4by`, draft pull request 14 on `max0wellseltzer-wow/GithubMaster`. Not merged.
   `git log origin/master..origin/claude/sleepy-volta-v7j4by` is this session, commit by commit.
2. Read `workshop/vaults/wayfinder/first-whole-preset/20-skills-on-long-sessions.md`: Max's words, every arm,
   the results table, the fault found, what is open. That page is the whole state.
3. Work in a worktree (`.claude/worktrees/<name>`); the main folder refuses edits. A cloud container is gone
   after the session: only what is pushed remains, and the plugins installed in it are gone too.

## What Max asked, in order (verbatim)

- "are we even using constant skills in our favorite workflow stack-present? Skills such as mega cave man,
  /indra /indra-corpus / /token-optimizer:token-optimizer" ... "also /anthropic-skills:sutra
  /anthropic-skills:sutra-glyph /anthropic-skills:learn /anthropic-skills:braid"
- "should we add any of these skills to one of our constant workflows made and operated by a stackable?"
- "Literally all of them need to be tested for longer session-project-contexts All of them and a few more";
  "okay test all the skills I listen and dozens more"
- Answers: model sonnet; measure first; save the plan; "Make it longer"; cap $250.
- "yes install both and a dozen others that have any chance at all at cutting down on usage or helping claude
  at usage efficiently recalling memory"; the baseline "should be like my PC or better then my PC".

## The answer to his first question

Only caveman was constant in lean-long (`CAVEMAN_DEFAULT_MODE=ultracave`), and **in the cloud it did nothing:
the caveman plugin was not installed there, so every cloud row before 2026-11-24 ran without it.** The other
skills were not in lean-long at all (`lean-lang` lists four of them). A listed skill is only used when Claude
picks it; a forced one needs a hook.

## Built (each: selftest passes, dupes and island checks pass)

| What | Where | What it does |
|---|---|---|
| late turns in `exam()` | `workshop/bench/benchGHM.py` | a build question's `then` list goes into the same session (`--resume`): questions graded at once, more work graded after by its own test; `late_turn()` counts each turn's own share (`--resume` reports the whole session so far); `checks` on every row |
| the long task for the cloud | `first-whole-preset/long-task/long-cloud-exam.toml`, `hidden_test_more.py`, `long-more.reference.patch` | the wide task's 4 changes, then 3 more and 7 questions taking turns: 10 checks, compacts 1-3 times. `--keep` OK |
| `skills.forced` | `loadout/kits/skills/skills.forced/` | forces named languages: a SessionStart hook gives their rules at every start, /clear and compaction |
| `compact.indra` | `loadout/kits/compact/compact.indra/` | the compaction summary written in indra's layers; stacks on compact.base |
| `plugins.on` | `loadout/kits/plugins/plugins.on/` | switches named plugins on in a repo's own settings, so they load where user settings are not read |
| 44 arm presets | `loadout/presets/t20-*.json` | `t20-pc` = lean-long + caveman + context7 on (Max's PC); every other t20 arm is t20-pc + one lever |

## Result (sonnet, long task, $66.80 list spent of the $250 cap; 816 rows in `workshop/bench/usage.txt`)

- 45 arms screened once, 12 in finals three runs each. Every finals run 10/10.
- **lean-long beats bare** by 24% (median $0.739 against $0.971), every run under every bare run.
- **lean-long beats t20-pc** (Max's PC setup: caveman ultracave + context7): ranges apart, about 8% cheaper.
- **No skill, language or plugin beat lean-long.** compact.indra's median was 2% lower: a tie. Forced
  sutra+indra, forced longrun, claude-mem, claude-token-reducer and the rest cost more. Every caveman mode cost
  more than caveman off.
- Not measured: what Max reads. Caveman shortens replies to a person; the bench has no person reading.

## Waiting on Max (asked in chat, not answered)

Change lean-long? A: switch caveman and context7 off in its repos. B: add compact.indra as judged (a tie).
C: both. D: neither. Claude's pick: A, plus a test of caveman on replies Max reads before dropping it on his PC.
"The preset always always always wins": nothing in lean-long was changed.

## Traps this session paid for

- **Run `--keep` after every batch of new presets, not only new pieces.** The wide grade counts a preset once
  per time it names a piece; plugin arms named `plugins.on` twice, and every screened arm read 9/10 for it.
  Fixed (one `plugins.on` line per preset); the costs stayed valid. Rows before the fix: read the 9 later checks.
- `claude -p --resume` reports cost and tokens for the whole session so far. The first long row summed to
  $3.16; the truth was $0.57. `late_turn()` fixes it; those six rows are marked `corrected`.
- Editing a sheet's comment changes its label, and rows pool by label. The first bare row is under
  `3fc634c98c8a`; screening and finals are under `338c0599881e`.
- Installing a plugin at user level would load it into the working session itself after a restart. Every test
  plugin was switched off in `~/.claude/settings.json`; each arm switches its own on in its repo.
- A headless bench session (`--setting-sources project,local`) loads none of the account's skills and none of
  the user's plugins: bare is bare. Checked from the init event.
- Plugins needing setup or earlier sessions (basic-memory, llmdoc, claude-mem, tokeneconomizer) were screened
  as installed; they may do better with that setup.
- Not tested: `learn` (does not load in bench sessions; saves nothing), ruflo, humanizer, trailofbits (not
  installed), effort-optimizer and llm-tldr (no marketplace), claude-context (needs an OpenAI key).
