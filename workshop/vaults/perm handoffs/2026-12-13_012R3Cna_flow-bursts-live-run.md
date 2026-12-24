# Handoff: the first live run of the flow protocol (`bursts`) with its hook installed

Written 2026-12-13 by session 012R3CnayYmG67CsWHTwBWFf (branch claude/gallant-hopper-88pjt9), after PR #304 merged.

## The aim, in Max's words (2026-12-11)

> "a pattern in claude sessions that causes it to work in hyper focused-concentrated bursts ... Multiple bursts
> separated and organized and manipulated and enhanced and evolved and set up by hooks and strings of code ...
> Claude will think and feel about one thing ... in one burst, and then a hook will be in charge of making sure
> the other burst is coordinated and well thought out following the first burst."

Then (2026-12-13): "nothing can be saved as a idea. it must be built", "only implement what is an objective
improvement", "have this stuff easily understandable and workable by future naive claude sessions".

## Your one job

Prove, or disprove, that the flow protocol works in a REAL Claude Code session with its hook installed: a big
prompt is split first, each block is worked by one clean helper burst, a blind judge reads it, and the run is
kept. Write what happened into `workshop/bench/PROOF.md` as a new round. Fix only what the run shows broken.

## Read first (do not re-derive; nothing else is needed)

1. `loadout/kits/guide/flow/flow.split/flow_split.py`: the docstring only (every command, every hook event).
2. `loadout/skills/flow/flow-blocks/flow-blocks.base/SKILL.md`: the "Bursts" section and the Commands table.
3. `loadout/skills/flow/flow-blocks/flows/bursts.flow` and the blocks it names in `blocks/`: split, dream,
   burst, blind-judge, more-blocks, evolve (each under 25 lines).
4. `workshop/bench/PROOF.md`: the top round, for the form your round takes.

## What is true now (2026-12-13)

- On master: hook + plan reader + briefs in `flow_split.py`; 6 blocks and the `bursts` flow in flow-blocks;
  the `flow` stack (`loadout/stacks/flow.txt`, one piece: `kits/guide/flow/flow.split`), whose installer wires
  UserPromptSubmit, PreToolUse and SubagentStop and installs 4 skills (flow-blocks, flow-blocks-sop, save-gate,
  first-hand).
- Proven by code only: `flow_split.py --selftest` (FLOW SPLIT OK), `install.py --selftest` (3 hooks once,
  4 skills), `flow.py --selftest` (FLOW OK, 26 blocks, 6 flows), `flow.py check bursts`, bench STACK OK, and
  a hand-walked end-to-end run in a throwaway repo (gate, plan, angle, brief, judge fail + retry, hand-backs,
  ALL DONE, learn/lessons; `.flow/` stayed out of git).
- NOT proven: any real session. **The hook is installed nowhere**: not in GithubMaster's own `.claude/`,
  not in brain, not in user settings. That is deliberate: install it only in a throwaway repo (below).
- Never run for real: the SubagentStop rule (does a real SubagentStop event carry `agent_transcript_path` and
  `last_assistant_message` as `helper_end()` reads them?), an Agent call whose prompt is a burst brief,
  `--learn` after a real run.

## How to run it (all in a throwaway repo; never install into GithubMaster or brain)

Hooks load when a session starts, from the repo it starts in. So the live session is a child `claude -p`
started inside a throwaway repo that has the stack installed. `claude` is on PATH in the cloud container
(`/opt/node22/bin/claude`, 2.1.x).

```bash
G=/home/user/GithubMaster          # PC: C:\GithubMaster
T=$(mktemp -d) && cd "$T" && git init -q && git commit -q --allow-empty -m init
python -B "$G/loadout/applyGHM.py" "$T" flow           # must print STACK OK flow
grep -c flow_split .claude/settings.json               # 3 (one line per event)
```

Then three runs, cheapest first. Use `--model haiku` and a `--max-budget-usd` cap on every child; stop at the
first run that fails and fix that before the next.

1. **The gate.** `claude -p "<a 200-word ask to build a small CLI with tests and a README, as a numbered list>"
   --model haiku --max-budget-usd 1 --permission-mode acceptEdits --output-format json`.
   Pass: the transcript shows the `[flow.split] SPLIT FIRST` context; the first file written is
   `.flow/plan.md`; `python -B $G/loadout/kits/guide/flow/flow.split/flow_split.py --check` prints OK; any write
   tried before the plan was denied with "Split first".
2. **One burst + its hand-back rule.** In the same repo: `claude -p "run: python $G/loadout/skills/flow/flow-blocks/flow.py
   run bursts --goal '<the ask>'; follow each block it prints; stop after the first blind-judge"` (haiku, cap $3).
   Pass: an Agent call whose prompt starts `FLOW BURST B1`; its reply ends with `HAND-BACK:` lines (if the first
   try lacked them, the SubagentStop hook sent it back once: look for that reason in the transcript); a judge
   helper ending in `VERDICT:`; `.flow/relay/B1.md` exists after a PASS, or `B1.judge.md` after a FAIL.
3. **The whole flow, unattended.** `python $G/loadout/skills/flow/flow-blocks/flow.py drive bursts --model haiku
   --max-usd 5 --goal '<the ask>'`. Pass: `flow.py log` reaches handoff; `flow_split.py --status` says every
   block done (or a STUCK block named to the owner); `flow_split.py --lessons` shows 1 run.

Failure means: no split context on a big prompt; a work write let through before the plan; a burst with no
hand-back that was NOT sent back; the hook crashing (look in `<git dir>/` for hookkit's swallowed-error log);
`.flow/` showing in `git status`.

## Where results go

- A new round at the top of `workshop/bench/PROOF.md`: date, session, each of the three runs (command, cost in
  $, pass/fail with the line that showed it).
- A fix the run forces: in `flow_split.py` or the block files, with a selftest line that fails without it.
- Then `python -B workshop/bench/verifyGHM.py` must print VERIFY OK; commit, push, draft PR.

## Watch

- `config/` is Max's; deleting or renaming anything under `loadout/` needs a line in `config/renames.txt`,
  and only Max approves it (this session's environment would not even stage that file).
- A child session's hooks are the throwaway repo's, not yours: your own session's hooks never see its prompts.
- Keep every child under its $ cap; haiku first. Ask Max before raising a cap above $5.

## Questions for Max (answer here before starting; defaults hold if unanswered)

- Model and cap for the live runs? Default: haiku, $1 / $3 / $5.
- After a pass, install the flow stack anywhere for daily use (brain, a project)? Default: no, report first.
