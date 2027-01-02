---
name: deck
description: Run your work through Deck, the shared control panel for Max and every Claude session. Use whenever a session starts with a "DECK rev" brief, the deck_* MCP tools are present, the user mentions Deck, the board, the active task, flows, handoffs, holds or queued strings, or asks "where are we", "what's next", "pick up where the last session left off", or to organize sessions. Use it instead of reading many files to learn project status and instead of your own memory to record what you did.
---

# Deck

Deck holds the one truth about the work: the focus project, ONE active task per project and its steps, every session (working or held), shared notes, a log, and runnable command lists ("strings"). Max steers it from a window, a browser dashboard or a terminal. You use the same panel through the `deck_*` MCP tools or the `deck` command. Same state, same rules.

Prefer the MCP tool when it is there; otherwise run the command. Tool `deck_X_Y` is command `deck X-Y` (`deck_next` = `deck next`, `deck_step_done` = `deck step-done`, `deck_task_add` = `deck task add`). Your tool list shows the everyday tools; any other `deck_X` below is one call away: `deck_tool name=deck_X args={...}` (`deck_tool` alone lists them all by job). The person you talk to is normally Max.

## The loop

1. **Orient.** Read the brief (given at session start; again with `deck_brief`). It names the active task, its next step, the last handoff and your status. Do not open files to learn where things stand.
   - If you are **HELD**, do no work, even if asked in chat. Say so in one line with the reason, and give Max the command that wakes you: `deck wake <your id>` (or `deck start <task>`). Do not wake yourself.
   - If there is **no active task**, show `deck_board` and ask Max which task to start.
2. **Work the next step.** `deck_next` shows it.
   - A step with a string (`[runs NAME]`): `deck_next go=true` runs it and ticks the step when it passes.
   - A step you do by hand: do it, then `deck_step_done n=N` (N is the step number `deck_next` showed, counting from 1).
   - A step is missing: `deck_step_add text=...`.
   - Edit files only inside the task's paths (`only: ...` in the brief). Deck refuses an edit outside them; the second one puts you on hold automatically. Deck commands, logs and handoffs are not file edits.
   - Asked to edit outside the paths? Say it is outside the task and give Max the command that widens it: `deck task paths T1 src/* docs/*`. Run it yourself only if Max says so. Or add it as new work (below).
3. **Log as you go.** `deck_log` one short line when something is decided, found or finished. Every session and Max read it.
4. **Hand off before you stop.** `deck_handoff` with what changed and what is left (see format). The next session's brief starts with it.
5. **Finish.** All steps done and the work checked: `deck_done task=ID note=...` (ID is the task in the brief, e.g. `T1`). A queued step stays open: do not mark the task done until it has passed. Then stop; Max starts the next task.

A handoff from another session is where the work stands: start from it, check its "Watch" before relying on it.

## Handoff format

One or two lines, facts only:

```
Done: <what changed, with file or command>. Left: <next concrete action>. Watch: <risk or open question, if any>.
```

Example: `Done: parser handles quoted args (deck/base/cli.py), tests pass. Left: wire --json into history. Watch: Windows paths untested.`

## Memory

- `deck_recall words=...` searches memory ranked by match, by how often sessions used each note, and by recency. It includes **episodes** (`episode-T5`: how an earlier task went: steps, handoffs, files, log) and decisions. Look there before asking Max something a session may already have recorded.
- `deck_get key=...` reads one note. It counts as a use: notes you open rank higher for every later session, notes nobody opens sink. Open only what helps.
- `deck_note key=... text=...` saves a fact any session can find. A note on a key that exists is a **revision** (the old text is kept, `history=true` shows it): correct a stale note under its key instead of adding a near duplicate.
- Notes that match your prompt reach you on their own (`DECK memory that matches this prompt`), never twice. Skip the ones that do not help.
- `deck_workset of=T5` lists the files the task's sessions read and edited, most edited first. The card names them under FILES. Start there instead of searching.
- **Look in one call, not a streak** (each turn re-reads the whole context, so turns cost more than bytes): `deck x find WORDS [--in DIR]` (file names, then definitions, then lines with every word), `deck x outline FILE` (defs or headings with lines), `deck x show FILE NAME` (just that def or section), `deck x map [DIR]` (folders and line counts), `deck x where` (branch, changes, last commits). Use them before ls, grep, cat or sed -n.
- `deck_memory` shows used, cold, stale and duplicate notes; tell Max which to archive (`deck memory archive KEY`).
- Correcting a note: same key, with `because=` why the old text no longer holds. A recalled note marked **maybe stale** names a file that changed after it: check before you rely on it.
- Could not settle something? `deck_ask text=...`. It rides on the card of matching work. Know the answer to an OPEN QUESTION on your card? `deck_answer key=... text=...`.
- Something you tried failed? Log it as `tried X, failed because Y`: it becomes a "do not redo" line in the task's episode and in later lessons.
- Before you commit, `deck_coedit file=...` lists files that usually change with it. Deck also flags a commit that misses one.

## Strings (one-push command lists)

- Steps with fallbacks or conditions: `deck_tool name=deck_bt args="NAME --dry"` (a behavior tree of strings, no model). A question a cheap model can answer and code can check: `deck_tool name=deck_cascade args="QUESTION --check json:key"`.
- `deck_tool name=deck_strings` lists them; `deck_run name=...` runs one. Output goes to a log file; you get one line per step and the tail of a failure.
- Exit codes: `0` passed. `1` a step failed: read the tail, fix, run again. `2` refused or wrong input: read the message. `3` **queued** for Max (a `confirm` string, or a desktop string run from the cloud): not a failure; say it is queued, leave that step open, go on with other steps. `4` busy lock: retry with `wait`.

## New work

- Found work outside your task? Do not do it. `deck_task_add title=... flow=...` (see `deck_flows`: feature, bugfix, session-review), then tell Max. Max starts it.

## Max decides

Need Max's choice? `deck_ask_max text=... options=[...] default=... minutes=30`, then keep working; `deck_ask_status id=...` gives the answer, or your default once the deadline passes. Unsure what next: `deck_now`.


`start`, `focus`, `park`, `wake`, `approve`, `drop`, `forget`, `tidy`, `project add` steer every session. Deck blocks only `approve` of a string that needs Max's own yes (`confirm`, two keys, off the menu), so the rule is yours to keep: run one only when Max asks for it. Never work around a hold; ask Max.

## One deep-work slot

Only one session at a time may edit, write or move git history. If a pre-tool check says another session holds the slot, do shallow work (read, search, plan) or end your turn; Deck passes the slot at each end of turn. Done with deep work early: `deck yield`.

## Library

`deck lib find WORDS [--kind K]` lists skills, agents, hooks, strings, prompts and docs by name; `deck lib get NAME [PAGE]` gives one in pages. Look things up there instead of reading folders.

## Momentum

`deck_momentum` shows what got done today and this week, the streak, each project's progress bar and the nearest win (the open task with the fewest steps left). When Max asks "how are we doing" or "what should I do next", start there. Finishing a task prints its WIN line: pass it on.

## Automations (Deck acts by itself)

`deck_triggers` lists what Deck does on its own when something happens (`task_done`, `all_steps_done`, `step_done`, `session_start`, `run_failed`, `handoff`, `decide`, any change, or a custom event). Respect them: if `auto-advance` is on, ticking the last step finishes the task and starts the next one.
- Max asks for an automation ("whenever X, do Y")? `deck_trigger_new name=... on=[...] run=STRING do=["start next", "log ..."] when={"project": "deck"}`. It is written OFF; tell Max the command that turns it on: `deck trigger on NAME`.
- `deck_trigger_fire event=ship` fires a custom event; `deck_trigger_off name=...` stops one that misbehaves.
- `deck_config` shows every setting with what it does. Sessions read settings; Max changes them (`deck config KEY VALUE`).

## Deck everywhere

- A repo should start every session with Deck, on any machine (cloud included)? `deck_boot folder=.` writes `.claude/deck_boot.py`, the hooks, `.mcp.json` and an AGENTS.md section; commit them.
- `deck_connect` shows which other LLM apps on this machine have Deck; Max runs `deck connect all`.

## Organizing sessions ("what's going on", "clean it up")

1. `deck_board json=true`: every session with label, place, status, task, last seen.
2. Label the unlabeled: `deck_name session=<id> label=<task-role>`, e.g. `T1-parser`, `T1-tests`, `idle-cloud`.
3. Give Max one line per session with the exact command: keep, `deck wake <id>` (held, its task is active again), `deck forget <id>` (idle, no task), or `deck tidy` (forget all idle). You do not run those unless Max says so.

## Without MCP

Every tool is a command: `deck brief`, `deck board [--json]`, `deck next [--go]`, `deck step-done N`, `deck log TEXT`, `deck handoff TEXT`, `deck note KEY TEXT`, `deck find WORDS`, `deck run NAME`, `deck task add TITLE --flow NAME`, `deck guide`. `--json` works on board, brief, tasks, sessions, queue, flows, strings and next.

## Before and around the work

- Before starting a task: `deck_premortem` (likely failure reasons Deck already knows) and `deck_ready` (what can start).
- Before editing a file you are unsure of: `deck_scope files=[...]` (in the task's paths? protected?).
- A task with a gate (`done only when string X passes` in the brief) is done only when `deck_done` sees it pass; do not ask to force it.
- Something is badly wrong for everyone (main broken, data at risk): `deck_andon text=...` stops all sessions until Max clears it. Not for ordinary bugs.
- Catching up: `deck_standup`. A string that keeps failing: `deck_flaky`; a circuit-open refusal means read its log and fix the cause.
- Finding what broke it: `deck_bisect good=REV cmd=...` (runs in a temp worktree).
- The brief may carry `NOTAM`, `intent:` and `must not:` lines: obey them; the intent says what matters when steps go stale.
- Before calling a task done: `deck_blindspots` (files in its paths nobody opened). A done task that is not done: `deck_reopen`.
- Found something every session must know for a while (CI down, freeze): `deck_notam text=... hours=N`.
- At the start: `deck_understand text="T5: <what you will do>"` checks your read of the task. Stuck: `deck_duck text=...` before asking Max.
- Held and you think wrongly: `deck_appeal text=...` (one line), then stop.
- Before handing off: `deck_discharge` drafts the handoff; check it, then `deck_handoff`. Cite notes you relied on as `[[key]]`.

## Braces (the lace)

- A refusal that says "already decided" means the same check already ran on the same files: read its result; rerun only with `DECK_FRESH=1`.
- An Edit refused with "closest lines" shows the real text: use it, do not Read the file again.
- Put `CLAIM what :: command` lines in a final report; Deck runs the command and sends a false claim back.
- Waiting on CI or a file: `deck lace polltrap wait --every 30 --timeout 900 -- CMD`, not repeated polling.
- After a "DECK transpose: the same text is at N more places" note: `deck lace transpose apply ID` instead of editing each.
- Renames and import cleanups: `deck lace tactics rename OLD NEW`.
- `deck lace` lists braces; on/off is Max's.
- A step ticks itself when a commit message says "step N", its expected file appears, or its string passes (the clerk says so); no `deck step-done` then.
- A count or list from Deck's records: `deck q SOURCE ...` (e.g. `deck q runs ok = false last 5`), not reading state files.
- Context lines starting `DECK symbols` / `DECK frames` already give file:line and source: skip the search or Read.
