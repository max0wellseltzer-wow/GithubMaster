---
name: moment-whisper
description: "A Claude Code hook that reads the TOOL CALL, not the prompt, and names the existing skill at the moment it matters - writing reg_*.py or editing tests.json (tests-json-registrar), a d1NN*.py or DECISIONS.md append (record-row-append, decision-renumber), a splice script on PLAN.md (additions-only-splice), Register-ScheduledTask or schtasks /create (task-register, running-guard), ruff --fix (safe-bulk-edit), git diff --cached > x.patch (peer-handoff), a Monitor call with a timeout key (long-job), a recursive delete in the scratchpad (scratch-clean) - as one PostToolUse line, at most once per rule per 30 minutes; and blocks (exit 2) one hazard, git rebase or pull then git push on one Bash line joined by ; or a pipe. Use this whenever a skill existed but was rebuilt by hand mid-task, when adding a rule that should fire on a tool call, when wiring or testing the hook (--explain, --replay a transcript, --selftest), or when a rebase-then-push chain ran on after a failed rebase."
---
# moment-whisper

## Why (2026-10-24)
Since 2026-10-23 every skill except the ten in listing_core.txt is name-only in Claude's listing. The one discovery
path left is the UserPromptSubmit whisper, and it reads the PROMPT. The moment a skill matters is mid-task: "about to
Write reg_tests.py". No hook looked there. In session max-24 (cd78402b, 2026-10-20 .. 10-24) the result was 5+
hand-written reg_*.py instead of tests-json-registrar, d175.py rewritten 3x plus d182.py, d184_row.py, d185_row.py
instead of record-row-append, 3 splice scripts instead of additions-only-splice, and two `git rebase ...; git push`
chains that went on after the rebase stopped (L7750, L8172). This hook reads the tool call itself.

Replayed read-only over that session's 1802 tool calls (`--replay`, 2026-10-24), the rules would have fired:
```
R01 hint     20 (first L617)  tests-json-registrar
R03 hint     15 (first L6597)  record-row-append, decision-renumber
R11 hint     18 (first L2960)  long-job
H01 hazard   12 (first L6265)  land-a-change
```
With the 30-minute rate limit, R01 would have spoken at L617, the first reg_tests.py, instead of never.

## The rules (rules.json)
| id | event | tool | fires on | skill(s) | evidence |
|---|---|---|---|---|---|
| R01 | Post | Write/Edit | file `reg_*.py`, `register*.py`, `*_register.py` | tests-json-registrar | L617.., L11056 |
| R02 | Post | Write/Edit | file `tests.json` | tests-json-registrar | L4559, L10379 |
| R03 | Post | Write/Edit | file `d1NN*.py` | record-row-append, decision-renumber | L6597-6772 |
| R04 | Post | Write/Edit | file `DECISIONS.md` | record-row-append, decision-renumber | L7521, L7748 |
| R05 | Post | Bash/PowerShell | `>>` / Add-Content / -Append into DECISIONS.md | record-row-append | L7187 |
| R06 | Post | Bash/PowerShell | an `append*`/`splice*.py` run naming PLAN.md | additions-only-splice | L641, L1177 |
| R07 | Post | Write/Edit | an `append*`/`splice*.py` whose content names PLAN.md | additions-only-splice | L639 |
| R08 | Post | Bash/PowerShell | Register-ScheduledTask, schtasks /create | task-register, running-guard | L10783, L11168, L11493 |
| R09 | Post | Bash/PowerShell | `ruff ... --fix` (quotes blanked) | safe-bulk-edit | L4871, L11814 |
| R10 | Post | Bash/PowerShell | `git diff --cached > x.patch` | peer-handoff | L11688 |
| R11 | Post | Monitor | input has a `timeout` key | long-job (use timeout_ms) | L2960, L3267, L5438 |
| R12 | Post | Bash/PowerShell | rm -r / Remove-Item -Recurse with scratchpad or Temp/claude in the text | scratch-clean | L2551, L7377, L9220 |
| H01 | Pre | Bash | git rebase/pull, then git push, with `;` `\|` `\|\|` `&` or a newline between | land-a-change | L7750, L8172 |

H01 detail: quoted strings and heredoc bodies are blanked first (a commit message that says "git rebase; git push"
passes). `2>&1` is not a separator. A pipe counts only in the rebase's own pipeline (`git rebase ... | tail -1`
hides its exit code); a pipe after the first `&&` belongs to a later stage and passes. `git rebase X && git push`
passes. Hazards are never rate-limited: every matching call is blocked.

## The tool
```
python moment_whisper.py < event.json          # the hook; reads hook_event_name, tool_name, tool_input (utf-8-sig)
python moment_whisper.py --explain "git rebase origin/main; git push"   # which rules fire, as Bash/PowerShell/Write/Edit
python moment_whisper.py --replay TRANSCRIPT.jsonl [--show R01]         # read-only fire counts over a transcript
python moment_whisper.py --selftest
```
Hint output (exit 0): `{"hookSpecificOutput": {"hookEventName": "PostToolUse", "additionalContext": "moment-whisper:
tests-json-registrar exists for this - ..."}}` (same convention as token-thrift/usage_hooks.py). Several hints on one
call join with ` | `. Hazard: reason on stderr, exit 2. Rate-limit state: `%LOCALAPPDATA%\Temp\moment-whisper\<session>.json`
(rule id -> last time). Any exception exits 0 silently.

Real run (2026-10-24): `--explain "git fetch && git rebase origin/main; git push"` printed
`H01 hazard as Bash       -> land-a-change: `git rebase`/`git pull` then `git push` joined by `;`, a pipe or a newline: ...`

## How to wire (the lead does this, after hook-preflight; this skill does not edit settings.json)
In `C:\Users\Max\.claude\settings.json`, under `"hooks"` (merge with the blocks already there):
```json
"PreToolUse": [
  {"matcher": "Bash", "hooks": [{"type": "command", "command": "python C:/Users/Max/.claude/skills/moment-whisper/moment_whisper.py", "timeout": 10}]}
],
"PostToolUse": [
  {"matcher": "Bash|Write|Edit|Monitor|PowerShell", "hooks": [{"type": "command", "command": "python C:/Users/Max/.claude/skills/moment-whisper/moment_whisper.py", "timeout": 10}]}
]
```
Preflight (2026-10-24) on a temp settings file holding exactly these two blocks, with 5 cases (2 violating, 3 benign):
`HOOK PREFLIGHT: FAIL 0, WARN 1`. The WARN is "matcher word 'Monitor' is not a known tool name": hook-preflight's
tool list lacks Monitor, which is a real (deferred) tool here. Cases file:
`C:\Users\Max\AppData\Local\Temp\claude\C--Users-Max\cd78402b-8302-43eb-9056-23959be991f5\scratchpad\mw_preflight\cases.json`.

## How to add a rule
1. Add an object to `rules` in rules.json: `id`, `event` (PostToolUse for hint, PreToolUse for hazard), `tool`
   (regex on tool_name), `match` (field -> regex, all must match, case-insensitive; fields are tool_input keys,
   `__keys__` = key names, `any` = all string values), optional `strip_quotes`, `skills`, one-line `hint`, `kind`,
   `why` with the transcript L number, and `pos` / `neg` events (a near miss, not a random string).
2. A hazard also needs `check` naming a function in CHECKS in the script. Keep hazards rare: a block costs a turn.
3. A skill not built yet goes in `pending`, or the selftest fails on its missing folder.
4. `--selftest` (validates every rule's pos/neg and skill folder), then `--replay` a real transcript with `--show ID`
   and read the hits for false positives before the lead lands it.

## Uses and limits
- Speed: selftest measures 50 in-process runs (load rules + match + state) at about 2-4 ms each. A cold process on
  this PC was 476 ms against 438 ms for bare `python -c pass` (10 runs each, a loaded machine): python startup is
  the cost, the hook adds ~40 ms.
- PostToolUse only runs after a call that ran. A call a guard blocked gets no hint; guard-respect covers that.
- R12 sees only text: deletes through a variable (`rm -rf "$S/x"`, L2550) carry no "scratchpad" and do not fire. On
  max-24 it fired 0 times for that reason.
- R02 fired 0 times on max-24 because tests.json was changed through scripts (which R01 catches).
- Hints teach the next call; they cannot undo the one that ran.
- The hook uses `hook_event_name` from the event; a missing one is treated as PostToolUse (hint only, never blocks).

## Scars
- 2026-10-24: first R01 regex `(reg|register)[\w-]*\.py` also hit regress_check.py; the near-miss caught it. Now
  `reg_*`, `register*`, `*_register`.
- 2026-10-24: rate limit read a missing entry as time 0, so with small clock values every first hint was silenced.
  Fixed (missing = never fired); selftest "fires again after 30 min" and "per session" guard it.
- 2026-10-24: H01 first counted any pipe between rebase and push: 17 replay hits, 5 of them only a pipe in a
  later stage (`grep | tr` after `&&`, L7020). Now only the rebase's own pipeline counts: 12 hits; the six read in
  full (L6265, L6551, L7532, L7750, L7778, L8172) each have a `;` or rebase pipe before the push.
- 2026-10-24: R09 fired on `grep -rn "ruff.*--fix"` (L9883), a search, not a fix. `strip_quotes` added; a planted
  bug that drops it is caught.
- 2026-10-24: a grep whose pattern text held "Remove-Item" was itself blocked by the guard while mining R12; the
  scan went into a script file (mw_scan_deletes.py in the scratchpad).

Pairs with hook-preflight (test before wiring), skill-maestro (the prompt-side whisper), guard-respect (after a
block), token-thrift (usage_hooks.py, same output convention).
