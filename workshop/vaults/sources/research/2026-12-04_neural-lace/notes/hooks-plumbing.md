# hooks-plumbing: how GithubMaster wires its hooks, and what one dispatcher would need

Scope: read-only pass over the hook scripts, the installer, the settings file, README sections and the hook meter.
Measured here: `python -B <repo>/workshop/bench/benchGHM.py --meter /home/user/GithubMaster`, run
2026-12-04 (each hook's median of 5 runs in a throwaway worktree; it writes nothing). Doc facts cite the local mirror.

## What exists

Wiring source: `<repo>/.claude/settings.json`, hooks block (`"hooks"` at line 168). Events wired:
PreToolUse (169), Stop (226), SessionStart (262), PreModelSwitch (337), PostToolUse (348), PreCompact (360), SubagentStart (380).
UserPromptSubmit is not wired at all.

| name | model work it replaces or avoids | event or command | mechanism, one line | measured effect (source) | evidence |
|---|---|---|---|---|---|
| hookkit.py (library) | re-writing stdin/stdout, checkout finding, state files in each hook | imported by every kit hook | `run(reply)` reads stdin JSON, prints reply JSON, always exits 0; swallowed errors go to a 50-line log | not measured | <repo>/.claude/hooks/hookkit.py:48 ; <repo>/.claude/hooks/hookkit.py:62 |
| dupes_guard.py | a second copy of a file or function written | PreToolUse Edit/Write/MultiEdit (settings 171-177) | refuses a new file or name that is a version of an existing one; the only pass is config/twins-allowed.txt | meter: Write 1125 ms, Edit 41 ms (the gap is not explained in code read here) | <repo>/loadout/guards/dupes/dupes.graph/dupes_guard.py:1 |
| layout guard.py | files put in the wrong folder, bad shell writes | PreToolUse Edit/Write/MultiEdit (178-182) and Bash (186-194) | `deny()` prints a hookSpecificOutput with permissionDecision deny and a reason | meter: Edit 52 ms, Bash 48 ms | <repo>/loadout/guards/layout/guard.py:247 |
| rtk_guard.py (Bash) | permission rules missed when rtk rewrites `git x` to `rtk git x` | PreToolUse Bash (196-204) | strips a leading rtk, refuses parts a deny rule covers, asks Max for parts an ask rule covers | meter: 28 ms | <repo>/loadout/kits/shrink/rtk/rtk.base/rtk_guard.py:1 |
| rtk hook claude | shorter command output (external program) | PreToolUse Bash (206-214) | runs the external `rtk` binary as the hook | meter: 15 ms, 144 bytes printed | <repo>/.claude/settings.json:207 ; <repo>/loadout/README.md (program table) |
| herdr_guard.py | a session driving other terminals with `hc` past every rule | PreToolUse Bash and PowerShell (216-224) | refuses `hc` except a few verbs | meter: 45 ms | <repo>/loadout/guards/herdr/herdr.verbs/herdr_guard.py:1 ; <repo>/README.md:273 |
| check_gate.py | "done" claimed with checks failing | Stop (228-235) | when there is work, runs config/checks.txt; a failure returns exit 2 so the session is sent back, up to LIMIT=8, then `{"continue": false}` | meter: 78 ms | <repo>/loadout/checks/gate/gate.base/check_gate.py:35 ; <repo>/loadout/checks/gate/gate.base/check_gate.py:118 |
| state_packet.py (Stop) | the model re-reading the repo to recover the task | Stop (237-244) | at each Stop writes a packet (under 2 KB) to the git folder file ghm-packet.md | meter: 118 ms | <repo>/.claude/hooks/state_packet.py:214 ; <repo>/.claude/hooks/state_packet.py:45 |
| state_packet.py (SessionStart) | the same recovery after /clear, /compact, or a fresh start with a dirty tree | SessionStart (309-316) | returns hookSpecificOutput.additionalContext when source is clear or compact, or startup with a fresh packet and a dirty tree | meter: 122 ms, 0 bytes printed on the meter's run | <repo>/.claude/hooks/state_packet.py:223-229 |
| idle_handoff.py (Stop) | a session losing its context at the size where it would compact | Stop (246-251) | block with a reason when the transcript reaches SIZE=290000 tokens; closing check on a handoff in flight | meter: 52 ms | <repo>/.claude/hooks/idle_handoff.py:55 ; <repo>/.claude/hooks/idle_handoff.py:238 |
| idle_handoff.py --wait | the prompt-cache loss after an idle hour | Stop, async, asyncRewake, timeout 3600 (252-258) | sleeps SETTLE=20 s, then checks every STEP=30 s until WAIT=3000 s; exit 2 with stderr wakes the session | not timed (async) | <repo>/.claude/hooks/idle_handoff.py:58 ; <repo>/.claude/hooks/idle_handoff.py:261 ; <repo>/.claude/hooks/idle_handoff.py:359 |
| graph_fresh.py | a stale code graph, and a model searching files | SessionStart (264-271) | if a commit or changed code file is newer than the graph, rebuilds in background and waits WAIT=20 s | meter: 17110 ms median, 49 bytes (largest cost on the list) | <repo>/loadout/kits/find/graphify/graphify.base/graph_fresh.py:36 |
| graph_map.py | a model exploring to learn what the repo holds | SessionStart (273-280) | prints the README's opening words and one line per code file, most connected first, within CAP | meter: 273 ms, 792 bytes | <repo>/loadout/kits/find/graphify/graphify.base+map/graph_map.py:1 |
| rtk_guard.py --start | silence about RTK being off | SessionStart (282-289) | one status line | meter: 53 ms, 80 bytes | <repo>/loadout/kits/shrink/rtk/rtk.base/rtk_guard.py:1 |
| doctorGHM.py --start | a broken piece nobody sees | SessionStart (291-298) | silent unless a fault; mends untracked hook copies and twin hooks | meter: 7400 ms, 214 bytes | <repo>/loadout/doctorGHM.py:1 |
| fractal.py hook | a model grepping for the root map | SessionStart (300-307) | prints the root card (CAP=1200 bytes) and the workspace preset (900 bytes); a one-line form on resume | meter: 69 ms, 1000 bytes | <repo>/.claude/hooks/fractal.py:34 ; <repo>/.claude/hooks/fractal.py:380 ; <repo>/.claude/hooks/fractal.py:391 |
| compact_keep.py --after | Max's words lost in a compaction | SessionStart, matcher compact (318-326) | puts back the owner's newest typed messages (8000 bytes, 2000 each) saved before the summary | meter: 31 ms, 1 byte (source startup: prints nothing) | <repo>/.claude/hooks/compact_keep.py:140 ; <repo>/.claude/hooks/compact_keep.py:40 |
| readyGHM.py --start | a missing program that a piece needs | SessionStart (328) | silent while all is ready, banner otherwise | meter: 111 ms, 0 bytes | <repo>/loadout/readyGHM.py:1 |
| compact_keep.py (PreCompact) | the summary dropping decisions, open questions, uncommitted files | PreCompact (362-368) | prints the KEEP instruction text and the git status list (40 files max) | meter: 75 ms, 559 bytes | <repo>/.claude/hooks/compact_keep.py:42 ; <repo>/.claude/hooks/compact_keep.py:39 |
| compact_indra.py | the summary's form | PreCompact (371-378) | prints a fixed FORM text: L0 line, L1 decisions with reasons, L2 pointers | meter: 13 ms, 646 bytes | <repo>/.claude/hooks/compact_indra.py:16 ; <repo>/.claude/hooks/compact_indra.py:37 |
| cache_keep.py | a model switch that throws away a warm cache | PreModelSwitch (337-344) | answers permissionDecision ask when the cache is warm and the conversation is 20000 tokens or more | not measured (no meter row) | <repo>/loadout/kits/limit/cache/cache.keep/cache_keep.py:18 ; <repo>/loadout/kits/limit/cache/cache.keep/cache_keep.py:32 |
| trim_pointer.py | a model reading a 100 KB shell output whole | PostToolUse Bash and PowerShell (348-355) | returns updatedToolOutput: head, tail, one line counting what is left out, and the path of the full text | meter: 32 ms. Docstring (author's count, not re-run here): 2,903 Bash outputs cut by 18,308,510 bytes, 2026-10-04 to 2026-11-23 | <repo>/.claude/hooks/trim_pointer.py:32 ; <repo>/.claude/hooks/trim_pointer.py:22 ; <repo>/.claude/hooks/trim_pointer.py:100 |
| subagent_start.py | a subagent starting with no house rules and no map | SubagentStart (380-386) | runs every SessionStart command of settings.json, in order, and returns their stdout as additionalContext, cut to EACH=1600 per hook and CAP=4000 total | not in meter; the SessionStart medians it runs sum to 25169 ms (computed from the meter rows) | <repo>/.claude/hooks/subagent_start.py:25 ; <repo>/.claude/hooks/subagent_start.py:42 ; <repo>/.claude/hooks/subagent_start.py:105 |
| merge_queue_nudge.py | a model doing the merge-queue process unprompted | UserPromptSubmit: NOT WIRED (no such key in settings.json; the only other mention is graphify's cache) | regex on the prompt for merge words plus many-piece words; adds one context line | not measured | <repo>/.claude/hooks/merge_queue_nudge.py:18 ; <repo>/.claude/hooks/merge_queue_nudge.py:30 |
| fractal_rules.py | a model reading a folder card before it edits there | none; run by hand (no hook) | writes one path-scoped rule file per top folder (LIMIT 40) into .claude/rules/fractal/ | not measured | <repo>/.claude/hooks/fractal_rules.py:23 ; <repo>/loadout/doctorGHM.py:70 |
| kit() / place() / merge() (installer) | a person writing hook JSON by hand | run by install.py files | copies a script and hookkit.py into .claude/hooks/, then merges one hook group per event into settings.json | not measured | <repo>/loadout/settings_merge.py:229 ; <repo>/loadout/settings_merge.py:244 ; <repo>/loadout/settings_merge.py:133 |
| subagents.base install.py | (installs subagent_start.py) | run once by a person | copies subagent_start.py, merges one SubagentStart entry | not measured | <repo>/loadout/kits/limit/subagents/subagents.base/install.py:22 ; <repo>/loadout/kits/limit/subagents/subagents.base/install.py:30 |
| ghm run bench/lab/flow | a person finding the workshop tools | shell command, not a hook | maps the word to a workshop program and runs it with `python -B`; refuses if GithubMaster is only the package | not measured | <repo>/loadout/ghmGHM.py:838 |
| benchGHM --meter | guessing what hooks cost | shell command, prints only | times each hook's median of 5 runs in a throwaway worktree | this table | <repo>/workshop/bench/benchGHM.py:3024 |

Doc facts the rows rely on:

Q| <mirror>/https___code_claude_com_docs_en_hooks_md | at the start of the conversation, before the first prompt
Q| <mirror>/https___code_claude_com_docs_en_hooks_md | If a `SessionStart`, `SubagentStart`, or `PostModelSwitch` hook exits with code 2, the session or subagent proceeds.
Q| <mirror>/https___code_claude_com_docs_en_hooks_md | `systemMessage`, and `initialUserMessage` strings, and its plain stdout, are capped at 10,000 characters:
Q| <mirror>/https___code_claude_com_docs_en_hooks_md | `PostToolUse`: `updatedToolOutput` replaces the tool's result.
Q| <mirror>/https___code_claude_com_docs_en_hooks_md | When an event fires, its matching hooks run in parallel.
Q| <mirror>/https___code_claude_com_docs_en_hooks_md | Defaults: 600 for `command`, `http`, and `mcp_tool`
Q| <mirror>/https___code_claude_com_docs_en_hooks_md | Neither channel produces a visible transcript entry.
Q| <mirror>/https___code_claude_com_docs_en_hooks_md | Plain stdout and the `additionalContext` value are each injected as a system reminder that starts with the hook's name; Claude reads both.
Q| <mirror>/https___code_claude_com_docs_en_hooks_md | If `true`, runs in the background and wakes Claude on exit code 2.
Q| <mirror>/https___code_claude_com_docs_en_hooks_md | On `PreToolUse`, a timed-out `command`, `http`, or `mcp_tool` hook doesn't block the tool call
Q| <mirror>/https___code_claude_com_docs_en_hooks_md | Claude Code cancels a `command`, `http`, or `mcp_tool` hook that reaches its
Q| <mirror>/https___code_claude_com_docs_en_hooks_md | `permissionDecision` (allow/deny/ask), `permissionDecisionReason`
Q| <mirror>/https___code_claude_com_docs_en_hooks_md | can't replace the prompt; it only injects `additionalContext` alongside it

## Mechanisms worth copying

M1. Output channels, one per event kind. Each is a JSON object on stdout, or plain stdout where noted.
- Context for the model at start (SessionStart, SubagentStart): `{"hookSpecificOutput": {"hookEventName": NAME, "additionalContext": TEXT}}`.
  Code: <repo>/.claude/hooks/hookkit.py:134 (context()); <repo>/.claude/hooks/state_packet.py:228.
  Plain stdout also reaches the model: the fractal hook just prints (<repo>/.claude/hooks/fractal.py:386).
- Refuse a tool call (PreToolUse): `hookSpecificOutput` with `permissionDecision: "deny"` and `permissionDecisionReason`.
  Code: <repo>/.claude/hooks/hookkit.py:138 (deny()); <repo>/loadout/guards/layout/guard.py:247.
- Send a turn back (Stop): top-level `{"decision": "block", "reason": TEXT}`. Code: <repo>/.claude/hooks/hookkit.py:143 (block()); <repo>/.claude/hooks/idle_handoff.py:238 (at_stop).
  A harder stop: `{"continue": false, "stopReason": ...}` after LIMIT=8 sends (<repo>/loadout/checks/gate/gate.base/check_gate.py:118).
- Replace a shell command's output (PostToolUse): `hookSpecificOutput.updatedToolOutput`, with the original fields kept and stdout replaced.
  Code: <repo>/.claude/hooks/hookkit.py:147 (replace()); <repo>/.claude/hooks/trim_pointer.py:100.
- Wake an idle session (async Stop hook): print the text to stderr and `sys.exit(2)`. Code: <repo>/.claude/hooks/idle_handoff.py:357 to :359.
- Ask before a model switch (PreModelSwitch): `permissionDecision: "ask"`. Code: <repo>/loadout/kits/limit/cache/cache.keep/cache_keep.py:32.
- PreCompact: plain stdout is the instruction text for the summary. Code: <repo>/.claude/hooks/compact_indra.py:37 (`print(FORM)`).

Doc corroboration for M1, as the mirror states it:

Q| <mirror>/https___code_claude_com_docs_en_hooks_md | `hookSpecificOutput.additionalContext` adds context for Claude.
Q| <mirror>/https___code_claude_com_docs_en_hooks_md | Neither channel produces a visible transcript entry.
Q| <mirror>/https___code_claude_com_docs_en_hooks_md | Plain stdout and the `additionalContext` value are each injected as a system reminder that starts with the hook's name; Claude reads both.

M2. The hook helper is one file copied beside each script. `kit()` copies the piece's script and `hookkit.py` into .claude/hooks/, so `python -S` (no site packages) imports it as a neighbour (<repo>/loadout/settings_merge.py:244 to :252; <repo>/.claude/hooks/hookkit.py:2 to :3).

M3. Idempotent merge into settings.json. `merge()` keys a hook by its script name, so `python -S -B x.py` and `python -B "$CLAUDE_PROJECT_DIR/.claude/hooks/x.py"` count as one hook (<repo>/loadout/settings_merge.py:105 to :107). It keeps a timeout already written (<repo>/loadout/settings_merge.py:153 to :154). It stamps 1800 seconds on each new hook (<repo>/loadout/settings_merge.py:56 and :147). A `*.py --start <repo>` program becomes one SessionStart line that a path change rewrites in place (<repo>/loadout/settings_merge.py:206 to :227).

M4. Byte budgets with the cut marked. `clip()` cuts after a whole line and counts the pointer note inside the limit (<repo>/.claude/hooks/subagent_start.py:31 to :39). trim_pointer keeps half the budget from each end and states the line and byte counts up front (<repo>/.claude/hooks/trim_pointer.py:32, :59 to :72). compact_keep keeps the owner's words in a file, 8000 bytes total and 2000 per message (<repo>/.claude/hooks/compact_keep.py:40). state_packet has a cap of 2000 (<repo>/.claude/hooks/state_packet.py:45).

M5. Per-worktree state in the git folder. `home()` asks git for the absolute git folder, so each worktree has its own state (<repo>/.claude/hooks/hookkit.py:115 to :118). `load()` and `save()` write one JSON file there, never tracked (hookkit.py:121 to :131). The packet is ghm-packet.md there (<repo>/.claude/hooks/state_packet.py:59 to :61). Other state: owner words in scratch/compact/<session>.txt (<repo>/.claude/hooks/compact_keep.py:125), shell output in scratch/out/ (<repo>/.claude/hooks/trim_pointer.py:7), the list of sessions shown the fractal card in graphify-out/.fractal-told, the last 50 ids (<repo>/.claude/hooks/fractal.py:351), and the handoff timer in the system temp folder, one file per session (<repo>/.claude/hooks/idle_handoff.py:32).

M6. The transcript is an input. `transcript()` reads the event's transcript_path and returns [] when the file is missing (<repo>/.claude/hooks/hookkit.py:176 to :190). `tool_uses()` yields each tool call (hookkit.py:193 to :201). `shell_writes()` returns the files a shell command writes, heredocs included (hookkit.py:225 to :256). Its selftest cases are at hookkit.py:328 to :334.

M7. Failure is silent by design. `run()` always exits 0 (<repo>/.claude/hooks/hookkit.py:59); a swallowed error goes to hookkit-errors.jsonl, 50 lines kept (hookkit.py:62 and :76 to :77). state_packet's main swallows any exception (<repo>/.claude/hooks/state_packet.py:314).

M8. The measurement is a command. `benchGHM.py --meter REPO` times each hook alone, median of 5, in a throwaway worktree, and writes nothing (<repo>/workshop/bench/benchGHM.py:25). Its usage line says "prints; writes nothing".

Measured numbers this pass (meter, 2026-12-04):
- Median ms, all SessionStart rows: 17110 + 273 + 53 + 7400 + 69 + 122 + 31 + 111 = 25169 ms, run one after another by subagent_start.py.
- Sum of every row's median: 26939 ms. The meter's own note: "A tool call pays only its own event's rows." Docs say hooks of one event run in parallel (Q line above), so this sum is not session wall time.
- Bytes printed at SessionStart on the meter: 49 + 792 + 80 + 214 + 1000 + 0 + 1 + 0 = 2136 bytes (the meter's own payload, not a real session).

Docstring numbers (author's, not re-run here, cite the line):
- Full start hooks: "2.6k of the 6k bytes all start hooks said per session", one-line resume form, lean-long runs: haiku -6% tokens, sonnet -9% (<repo>/.claude/hooks/fractal.py:358).
- State packet: task was the summary in 10 of 10 transcripts before the fix, Max's last typed prompt in 10 of 10 after (<repo>/.claude/hooks/state_packet.py:16).
- Idle handoff: 294 returns after an hour wrote 91,760,705 tokens again; 25.0% of cost saved versus 23.1% for idle compaction, simulated (<repo>/.claude/hooks/idle_handoff.py:14).
- README: briefs.base resume 2,623 B before, 752 B after, 0 B unchanged; "In no stack yet" (<repo>/README.md:318 to :319).

## Limits and traps

1. Same-event hooks run in parallel, but the SubagentStart hook runs its list one after another, each with a 20 s timeout (<repo>/.claude/hooks/subagent_start.py:50 to :59). graph_fresh's median (17110 ms) is 2.9 s under that timeout. On a slow run its output is dropped without a word (subagent_start.py:59 to :60).
2. A subagent gets the full root card every time. The fractal hook prints the short line only when source is "resume" (<repo>/.claude/hooks/fractal.py:380). The subagent payload sets source "startup" (subagent_start.py:47), so it gets the full card. Meter bytes: 1000.
3. Output caps are per hook at 10,000 characters (Q line above). subagent_start's total CAP of 4000 is lower, so a long early hook pushes later hooks out of the subagent's copy.
4. A command hook that reaches its timeout is cancelled and its output discarded. On PreToolUse the call is not blocked (Q lines above). The installer gives 1800 s to every hook it writes (README:296; settings_merge.py:56). The mirror's default is 600 for command hooks (Q line above). The installer comment says UserPromptSubmit gets 30 by default (settings_merge.py:53 to :56), which I did not confirm in the mirror.
5. merge_queue_nudge.py is dormant: copied into .claude/hooks by nobody in settings.json. Its trigger is not running anywhere. A UserPromptSubmit hook is therefore the one event with no code at all.
6. Exit 0 on everything (hookkit.py:59) means a broken hook looks the same as no hook. Only hookkit-errors.jsonl shows it.
7. The git() helper strips every GIT_* variable so a pre-commit sandbox cannot reach the real repo (hookkit.py:82 to :91).
8. Not caught by the guards, by the README's own list: a variable or alias that holds the name, a copy of the program under another name, a script file that calls `hc`, the API pipe itself (<repo>/README.md:281).
9. PowerShell trim: the hook covers it, but the author says it has not been seen acting in a live session (<repo>/.claude/hooks/trim_pointer.py:21 to :23).
10. Hooks run as `python -S -B` (no site packages) in settings.json, except doctorGHM and readyGHM (`python -B`) and `rtk hook claude`. Every script's docstring says it is standard library only.
11. Model-side behaviour is not in any hook: a hook can say "finish the handoff" but cannot check that the file says what it should beyond its own closing check (idle_handoff.py:226, the closing() function, and at_stop at idle_handoff.py:238).
12. Tried and kept or dropped, per the code: the short resume form of the fractal card was kept after a bench (fractal.py:354 to :361); briefs.base (one hook folding all SessionStart output into one budget) is written but in no stack (README:318 to :319); merge_queue_nudge is written but not wired (above); fractal_rules.py was made a hand-run tool and is not a hook (doctorGHM.py:70). I did not find a record of why merge_queue_nudge was not wired; that is NOT IN CONTEXT.

## Gaps for the lace

G1. One dispatcher per event. Today: 23 command entries across 7 events in settings.json, each a fresh Python process. Interpreter floor on this PC is about 13 to 15 ms (compact_indra 13 ms, rtk hook 15 ms in the meter), so 7 SessionStart processes avoided saves about 90 ms of start-up, which is small. The bigger gain is one byte budget and one ordering for everything a session is told. briefs.base already does this for SessionStart (README:316 to :319) but is in no stack. Idea: make briefs.base the only SessionStart entry and give it the same budget for subagent_start.py.

G2. Focus at prompt time, which no code does. Nothing runs when a prompt is typed except the dormant merge nudge. The lace's need (point the model at the exact files and steps) could be a UserPromptSubmit hook that matches the prompt's words against a small table of paths and commands, and returns them as additionalContext. The mirror says it can only add context, not change the prompt (Q line above). The merge nudge's structure (regex, one line, never blocks: merge_queue_nudge.py:18 to :31) is the template. Its timeout default is unconfirmed (see Limit 4).

G3. The subagent start pays for the whole SessionStart set in sequence, and sends every subagent the full card. Idea: have subagent_start.py choose by agent_type (the field exists on the hook input, per the mirror's common fields) and send each agent only its own piece. Whether the SubagentStart payload carries session_id, and so could use the fractal told-file, is NOT IN CONTEXT; checking that needs one live hook log.

G4. Most rows measure time and bytes, not tokens. Only trim_pointer's docstring has a token-scale count (2,903 cuts, 18.3 MB), and the packet uses 2.45 bytes per token (state_packet.py:21). Idea: have hookkit log each hook's bytes to one file, and let benchGHM convert with the same 2.45 divisor, so every row has a token figure beside its ms.

G5. Whether injected text is used is not measured. The mirror says hook text reaches Claude as a system reminder and gives the debug log as the way to check delivery (Q line above). No code reads that log. Idea: a bench row that asks a fresh session a question the injected text answers, with and without the hook, as the exam in benchGHM --exam already does for memory.

G6. The dupes guard's Write cost (1125 ms against 41 ms for Edit) is unexplained in the code read here. NOT IN CONTEXT.

G7. The kits named in the README (shutdown.stub, goal.line, memory.graph, skills.base) are installed by pieces whose code I did not read; their hooks are not in this repo's settings.json. NOT IN CONTEXT for their mechanisms.
