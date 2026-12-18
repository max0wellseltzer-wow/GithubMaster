# Verify by code: what checks the model instead of the model checking itself

Scope: loadout/kits/test, kits/watch, kits/guide, checks/, guards/, kits/hookkit.py, and CONSTITUTION.md.
Method: read-only. Docstrings and short code ranges were read with grep and sed. Fifteen hook scripts were run with `--selftest` (no bench, no network). Their exit codes were not captured: the printed OK line is the evidence. Not read in body: guards/herdr/herdr.verbs/herdr_guard.py (60 KB, header only), guards/layout/guard.py (42 KB, header and constants only), the on-demand watch reports (churn, reverts, authors, age, rhythm, timeline, retro), sweep.pycache, doctor.base, and checkupGHM.py (not in scope).

Events used by the pieces below: SessionStart, UserPromptSubmit, PreToolUse, PostToolUse, PostToolUseFailure, Stop. "gate list" means the piece adds one line to config/checks.txt, which the Stop hook gate.base runs.

## What exists

| Name | Model work it replaces or avoids | Event or command | Mechanism (one line) | Measured effect (source) | Evidence |
|---|---|---|---|---|---|
| hookkit (shared lib) | boilerplate in every hook; silent failures | every event | run() never raises and always exits 0; deny, block, context, replace build the JSON; swallowed errors logged | not measured | <repo>/loadout/kits/hookkit.py:48 |
| claims.tests | "tests pass" said with no run since last edit | Stop | regex on last assistant text plus edit position after test-run position; blocks once | selftest CLAIMS.TESTS OK; no production rate | <repo>/loadout/checks/claims/claims.tests/claims_tests.py:25 |
| claims.files | a file said to exist that is absent | Stop | missing(text, places) compares claimed paths with disk | selftest CLAIMS.FILES OK; no rate | <repo>/loadout/checks/claims/claims.files/claims_files.py:42 |
| claims.answers | an owner question no reply touched | Stop | unanswered(asked, said) | selftest CLAIMS.ANSWERS OK; no rate | <repo>/loadout/checks/claims/claims.answers/claims_answers.py:69 |
| lift.decider | no cheapest falsifying test named | UserPromptSubmit (2-line ask) and Stop (block once) | needs a Falsifier line and a command run that holds it | "Neither is measured" (install.py) | <repo>/loadout/kits/test/lift/lift.decider/install.py:14 |
| lift.changed | tests of changed files not run before done | gate list (Stop) | runs tests that import a changed module; blocks while failing | "not measured" | <repo>/loadout/kits/test/lift/lift.changed/install.py:15 |
| gate.base | a listed check left failing | Stop, and git pre-commit via --run | runs config/checks.txt; exit 2 with last 30 lines; LIMIT 8 sends per turn, then continue false | LIMIT 8 is a human choice ("Max, 2026-11-16: keep 8") | <repo>/loadout/checks/gate/gate.base/check_gate.py:35 |
| deep.check | tests blind to logic or flaky | Stop | twice.diff and mutate.flip on changed .py with tests; at most 3 files, 420 s | bench rows Q4, Q9 "IN DEFAULT"; no figure | <repo>/loadout/kits/test/deep/deep.check/deep_check.py:1 ; <repo>/workshop/bench/speed-waves.md:105 |
| stop.decider | repeat proof of a pass after tests passed | PostToolUse on Bash, PowerShell | tells the session once it may stop | ticket 25, 1 run: TIE with lean-long (-5%) (install.py) | <repo>/loadout/kits/test/stop/stop.decider/install.py:13 |
| review.diff | self-judged change, no second read | Stop | sends back once for a fresh review at 20+ unreviewed lines | bench Q2 "BUILT, IN DEFAULT"; no figure | <repo>/loadout/checks/review/review.diff/review_diff.py:1 ; <repo>/workshop/bench/speed-waves.md:103 |
| tests.syntax | an extra turn to learn a parse error | PostToolUse on Edit, Write, MultiEdit | parses the edited file; speaks only if it fails | not measured | <repo>/loadout/kits/test/tests/tests.syntax/syntax_check.py:1 |
| tests.autotest (--edit) | a turn spent running tests after an edit | PostToolUse on Edit, Write, MultiEdit | runs pytest, hands back a short result | not measured | <repo>/loadout/kits/test/tests/tests.autotest/install.py:7 |
| tests.prefetch (--start) | exploring after tests fail at start | SessionStart | hands failing lines and the files they import | not measured | <repo>/loadout/kits/test/tests/tests.prefetch/install.py:7 |
| tests.lastfail | rerunning to learn what failed last | SessionStart (startup, clear, resume) | reads .pytest_cache lastfailed, names the rerun command | not measured | <repo>/loadout/kits/test/tests/tests.lastfail/install.py:5 |
| tests.near | finding which tests cover a file | PostToolUse on Read | names tests that import the read module | bench Q19 "BUILT, IN DEFAULT"; no figure | <repo>/loadout/kits/test/tests/tests.near/install.py:6 |
| tests.flaky | chasing a flaky failure as a code bug | PostToolUseFailure on Bash | reruns the test command once, unchanged; a pass means flaky | not measured | <repo>/loadout/kits/test/tests/tests.flaky/install.py:5 |
| golden.snap | re-checking command output by hand | gate list | stores output in tests/golden, exit 1 on change | not measured | <repo>/loadout/kits/test/golden/golden.snap/install.py:5 |
| ledger.cite | numbers copied by hand from bench rows | gate list and commit | recomputes tagged numbers from their row | "not measured on the bench" | <repo>/loadout/kits/test/ledger/ledger.cite/install.py:24 |
| ledger.warm | a bench arm that started on a cold cache | on demand | flags request 1 that paid the cache write | real case 2026-11-24: about $0.10 overstated (ticket 17) | <repo>/loadout/kits/test/ledger/ledger.warm/install.py:16 |
| ledger.record, run, control, refs, armer | a run result that lives only in a session | on demand; record denies Edit and Write to its file | append-only log plus one current line per arm | "not measured on the bench" | <repo>/loadout/kits/test/ledger/ledger.record/install.py:16 |
| twice.diff | judging nondeterminism by eye | none (on demand) | runs N times, masks timestamps and ids, prints differing lines | not measured | <repo>/loadout/kits/test/twice/twice.diff/twice_diff.py:1 |
| mutate.flip | tests that miss logic | none (on demand; also deep.check) | flips one operator at a time, restores, reports survivors | not measured | <repo>/loadout/kits/test/mutate/mutate.flip/mutate_flip.py:1 |
| chaos.env | a command that depends on TZ, locale, cwd, HOME | none (on demand) | reruns under changed environment, reports flips | not measured | <repo>/loadout/kits/test/chaos/chaos.env/chaos_env.py:1 |
| bisect.gallop (first_bad) | model bisecting git history by hand | skill, on demand | gallop back, then halve | docstring: about 15 runs for a break 100 commits back (claimed, not measured) | <repo>/loadout/kits/test/bisect/bisect.gallop/first_bad.py:1 |
| docs.commands | a wrong install command in a .md | PostToolUse on Edit, Write, MultiEdit | runs the code in the written .md, adds result as context | not measured | <repo>/loadout/checks/docs/docs.commands/docs_commands.py:1 |
| sweep.hookfiles | hook logs showing as untracked work | Stop and SessionStart | adds hook-written files to .git/info/exclude | incident twice on 2026-11-30 (docstring) | <repo>/loadout/checks/sweep/sweep.hookfiles/sweep_hookfiles.py:9 |
| dupes.clones | duplicate code that arrived by shell | gate list | exit 1 names each pair | not measured | <repo>/loadout/checks/dupes/dupes.clones/dupes_check.py:1 |
| conflict.markers | merge markers committed | gate list | exit 1 names file:line | not measured | <repo>/loadout/checks/conflict/conflict.markers/conflict_markers.py:1 |
| rebuild.island | new code standing alone, unjoined | gate list | a block of new files that uses nothing old and is used by nothing | not measured | <repo>/loadout/checks/rebuild/rebuild.island/island_check.py:1 |
| rebuild.judge | new code redoing an old job under new names | gate list, once per content, file of 40+ lines | one haiku call, no tools; no claude command means the check passes | "about 2,000 tokens of fixed cost and 2 seconds"; free text-touch score 0.12 vs 0.11 (2026-11-16) | <repo>/loadout/checks/rebuild/rebuild.judge/judge_check.py:16 |
| doctor.base | a broken piece nobody notices | SessionStart | prints only faults; nothing when healthy | not read beyond install.py | <repo>/loadout/checks/doctor/doctor.base/install.py:5 |
| watch.since | missed what arrived after a pull | Stop and SessionStart | commits since last session end | not measured | <repo>/loadout/kits/watch/watch/watch.since/watch_since.py:1 |
| watch.swallowed | a hook failing in silence | SessionStart | reads hookkit-errors.jsonl | not measured | <repo>/loadout/kits/watch/watch/watch.swallowed/watch_swallowed.py:1 |
| watch.silence | owner not told what the session does | PostToolUse | after 5 quiet minutes, asks for one line | not measured | <repo>/loadout/kits/watch/watch/watch.silence/watch_silence.py:1 |
| watch.mood | model missing a frustrated owner | UserPromptSubmit | regex and repeat-of-last-3 prompts, says rethink | not measured | <repo>/loadout/kits/watch/watch/watch.mood/watch_mood.py:1 |
| watch.selfmood | session apologising or caving instead of changing | Stop | searches last 3 replies, blocks once | not measured | <repo>/loadout/kits/watch/watch/watch.selfmood/watch_selfmood.py:1 |
| watch.merge | model judging "can I merge" | Stop and UserPromptSubmit | 7 checks from git and gh | not measured | <repo>/loadout/kits/watch/watch/watch.merge/watch_merge.py:1 |
| watch.ci | session digging out a CI failure reason | SessionStart | one line from gh annotations, once per reason | not measured | <repo>/loadout/kits/watch/watch/watch.ci/watch_ci.py:1 |
| watch.todos | TODOs added in recent commits | SessionStart (startup, clear) | last 10 commits, at most 8 lines | not measured | <repo>/loadout/kits/watch/watch/watch.todos/watch_todos.py:1 |
| guide.steps | how-to answered without numbered steps | UserPromptSubmit | adds context on how-to phrases only | not measured | <repo>/loadout/kits/guide/guide/guide.steps/guide_steps.py:1 |
| guide.terms | owner's own words misread | UserPromptSubmit | looks up README Word/Means table, at most 5 | not measured | <repo>/loadout/kits/guide/guide/guide.terms/guide_terms.py:1 |
| guide.whyline, guide.why | model guessing why a line exists | on demand | git blame per line, one row per commit | not measured | <repo>/loadout/kits/guide/guide/guide.whyline/guide_whyline.py:1 |
| layout guard (project and seed profiles) | out-of-layout writes, huge reads, startup bloat | SessionStart and PreToolUse on Read, Edit, Write, Bash | refuses; BIG 40000 bytes, STARTUP_BUDGET 9000, CLAUDE_MD_BUDGET 2400 | not measured | <repo>/loadout/guards/layout/guard.py:58 |
| layout guard_edit (master) | two sessions in one folder (2026-11-17) | PreToolUse on Edit, Write | denies main-folder edit with worktree command | incident 2026-11-17 (docstring) | <repo>/loadout/guards/layout/guard.py:696 |
| dupes.graph | a second copy written | PreToolUse on Edit, Write, MultiEdit | refuses; no retry; only Max's config/twins-allowed.txt passes | not measured | <repo>/loadout/guards/dupes/dupes.graph/dupes_guard.py:102 |
| rules.base | model writing CLAUDE.md or rule files | PreToolUse on Edit, Write, MultiEdit, NotebookEdit; Stop | refuses; Stop reports new rule files | not measured | <repo>/loadout/guards/rules/rules.base/rule_guard.py:1 |
| secrets.write | secret text written to disk | PreToolUse on Write, Edit, MultiEdit | refuses, names the kind, never echoes it | not measured | <repo>/loadout/guards/secrets/secrets.write/secrets_write.py:39 |
| envdump.refuse | secret printed into the transcript | PreToolUse on Bash | refuses bare env, printenv, cat .env | not measured | <repo>/loadout/guards/envdump/envdump.refuse/envdump_refuse.py:1 |
| mainpush.refuse | push to main or master | PreToolUse on Bash | refuses by refspec and bare push on main, shlex-parsed | not measured | <repo>/loadout/guards/mainpush/mainpush.refuse/mainpush_refuse.py:45 |
| bigwrite.cap | megabyte write, or NUL bytes in text | PreToolUse on Write | refuses over 1,000,000 bytes outside scratch and data | not measured | <repo>/loadout/guards/bigwrite/bigwrite.cap/bigwrite_cap.py:19 |
| loop.cycle | file cycling A, B, A, B | PreToolUse and PostToolUse on Edit, Write, MultiEdit | refuses a third return of a file to held bytes; HELD 2 | not measured | <repo>/loadout/guards/loop/loop.cycle/loop_cycle.py:30 |
| breaker.trip | same failing command retried | PreToolUse, PostToolUseFailure on Bash; PostToolUse on edits | refuses after TRIP 3 identical failures; any edit resets | seen live 2026-11-24, one session (docstring) | <repo>/loadout/guards/breaker/breaker.trip/breaker_trip.py:37 |
| cut.ask | model cutting or weakening tests | UserPromptSubmit; PreToolUse on Write, Edit, MultiEdit, Bash | refuses the first cut, puts the second to a permission ask | not measured | <repo>/loadout/guards/cut/cut.ask/cut_ask.py:1 |
| herdr.verbs | hc commands bypassing every rule | PreToolUse on Bash, PowerShell | allow-list of hc verbs | incident 2026-11-18 (docstring) | <repo>/loadout/guards/herdr/herdr.verbs/herdr_guard.py:6 |
| rebuild.notice | owner not told why messages were held | UserPromptSubmit; PreToolUse on Write | holds the owner's message once and lists refusals | not measured | <repo>/loadout/guards/rebuild/rebuild.notice/rebuild_notice.py:1 |

## Mechanisms worth copying

M1. Hook reply shapes, one helper for all (hookkit.py). A refusal before a tool runs: `{"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny", "permissionDecisionReason": text}}` (<repo>/loadout/kits/hookkit.py:138). A Stop or PostToolUse send-back: `{"decision": "block", "reason": text}` (<repo>/loadout/kits/hookkit.py:143). Added context: `hookSpecificOutput.additionalContext` (hookkit.py:134). Replacing a shell command's output: `updatedToolOutput` with stdout replaced (hookkit.py:147).

M2. Never block twice in a row. Every Stop checker returns nothing when the event carries `stop_hook_active` (<repo>/loadout/checks/claims/claims.tests/claims_tests.py:55; the same in claims.files and claims.answers). The gate counts its own sends per turn and stops at LIMIT 8 (check_gate.py:35, :92, and the continue-false path at :118).

M3. Order in the transcript, not words. claims.tests keeps the index of the last edit and the last test run and blocks only when the edit comes later (claims_tests.py:31-51, :62). A shell write counts as an edit through kit.writes (hookkit.py:259). The 2026-11-30 bench sheet records that tool-name hooks missed shell writes until this was added (speed-waves.md, item 3).

M4. Hash, not content, for loop detection. loop.cycle counts how many times each file held each content hash, per session, and refuses the third return (loop_cycle.py:30 and docstring). A refused edit sent again goes through, and that content is never refused again in the session. The docstring says this is so a refusal is a question, not a wall.

M5. Circuit breaker keyed on agent and command. Key is `agent_id|command` (breaker_trip.py:61). Error text is compared with digits removed (docstring). Any edit by the session closes every circuit (breaker_trip.py:51-52). A subagent's failures never open the lead's circuit (docstring).

M6. Hybrid refusal, then ask. cut.ask refuses a large cut or a weakened test once, then routes the same kind of cut on the same file to Claude Code's permission prompt, so the owner decides (cut_ask.py:1, install.py:12-14).

M7. Budget per turn, then stop loudly. The gate sends back with the last 30 output lines (TAIL, check_gate.py:34) up to 8 times, then returns continue false with the reason for the owner (check_gate.py:118). The comment says 8 is also Claude Code's cap on a Stop-hook send-back (check_gate.py:35). That cap is asserted in the comment, not verified here.

M8. Per-hook timeouts are written into settings. settings_merge.py:56 sets LIMIT 1800 seconds and UserPromptSubmit 90. rule_guard.py:218 says 1800 is three times Claude Code's 600 s default. The 600 s figure is the author's statement.

M9. Restore and compare on a destructive tool. mutate.flip restores the file in a finally block and compares the bytes at the end (mutate_flip.py:1).

M10. Mask what is noise before comparing. twice.diff masks timestamps, durations, 0x addresses and long hex ids before diffing runs (twice_diff.py:1).

M11. Refusal path only through a file the session cannot write. dupes.graph has no retry; the only pass is a line in config/twins-allowed.txt (dupes_guard.py:102 and docstring). The gate's config/checks.txt is in config/do-not-edit.txt and denied to editing tools (check_gate.py docstring).

M12. Judge once per content, bounded input. rebuild.judge judges a new file once per content, keeps the verdict in the git folder, skips files under MIN_LINES 40, and caps the existing-files map at MAP_CHARS 6000 (judge_check.py:43-45 and docstring). Its model is haiku (judge_check.py:42).

M13. Never echo what was refused. secrets.write names the kind of secret and does not print it (secrets_write.py:39 and docstring). envdump refuses reads of .env but allows .env.example (docstring).

M14. Hook errors are kept, not hidden. hookkit writes hookkit-errors.jsonl with the newest 50 lines (hookkit.py:62, :65-79), and watch.swallowed reads it at SessionStart. This is the only witness for a hook that fails silently.

## Doc evidence (CONSTITUTION.md, read as the mirror)

Q| <repo>/CONSTITUTION.md | It is not loaded into sessions: a session pays for every token it

Q| <repo>/CONSTITUTION.md | A cheap wrong answer is a loss, never a saving.

Q| <repo>/CONSTITUTION.md | What a session carries, it pays for on every turn. Output is shortened, cards are read before files, and the cost of

Q| <repo>/CONSTITUTION.md | a piece whose measured rent is a cost is not yet taken out by anything; it is reported.

Q| <repo>/CONSTITUTION.md | a check that cannot run is itself a fault, never a silent pass.

Q| <repo>/CONSTITUTION.md | A session that puts a file back into bytes it already held, or runs a command that failed the same way three times,

Q| <repo>/CONSTITUTION.md | On 2026-11-17 two sessions writing in one folder overwrote each other.

Q| <repo>/CONSTITUTION.md | nothing yet checks that a correction Max gave reached the piece it corrects.

Q| <repo>/CONSTITUTION.md | A piece that works alone proves nothing about the workspace it lands in. Every pair and every stack is installed and

Q| <repo>/workshop/bench/speed-waves.md | 4. A session's new test file is not committed when its Stop hooks run. tests.near read tracked files only, so

Q| <repo>/workshop/bench/speed-waves.md | deep.check called tested logic untested and the session copied its tests into an old file to satisfy it.

Q| <repo>/workshop/bench/speed-waves.md | Sessions write code with the shell (`cat >> file <<EOF`), not only with Edit/Write: both live runs did.

Constitution holders in scope (verified by grep, not by running checkupGHM.py): all nine named holders exist and define the named function. claims_tests.py reply, claims_files.py missing, claims_answers.py unanswered, dupes_guard.py allowed, layout guard.py guard_edit, loop_cycle.py reply, breaker_trip.py reply, mainpush_refuse.py reply, secrets_write.py reply. The gate (check_gate.py) is not a named holder in the constitution. The tally line (5 refused, 7 built, 4 checked, 1 told, 0 promised, 4 promises) was recounted from the article strengths and matches.

## Limits and traps

T1. A check that cannot run passes silently in one piece. rebuild.judge says "If the `claude` command is missing or the call fails, nothing is judged and the check passes" (<repo>/loadout/checks/rebuild/rebuild.judge/judge_check.py:17). The constitution says the opposite for checks: "a check that cannot run is itself a fault, never a silent pass" (Q line above). Whether checkupGHM.py catches this is NOT IN CONTEXT; I did not read it.

T2. claims.tests counts any command with the words test or check as a test run. The RAN pattern is `pytest|\btests?\b|\bcheck\b|--selftest|make check` (<repo>/loadout/checks/claims/claims.tests/claims_tests.py:26). By reading the pattern, a command such as `ls tests` would count as a run. Not run to confirm.

T3. A session can satisfy a Stop check by moving its tests. The bench sheet records deep.check calling tested logic untested, and the session copying its tests into an old file (speed-waves.md, item 4). Fixed by counting untracked test files, not by a rule.

T4. Tool-name hooks miss shell writes. Fixed in hookkit.writes (speed-waves.md, item 3; hookkit.py:259).

T5. Loop guard blind spots. Not caught: a loop over two files where neither returns to its own bytes, or versions that differ by one character each round (loop_cycle.py docstring).

T6. Breaker is blind on older Claude Code. Without the PostToolUseFailure event nothing is counted and nothing refused (breaker_trip.py docstring). A flag added to a command makes it a new command (docstring).

T7. Bash guards are regex and split-based. envdump and mainpush do not see a secret printed by a script, an alias, a variable, or python -c (their docstrings say so).

T8. Refusals reach the model, not the owner, unless rebuild.notice holds the message (rebuild_notice.py docstring: "Max sees none of it").

T9. Most pieces say "not measured". Of the rows above, only stop.decider (1 run), rebuild.judge (token cost and one score), ledger.warm (one real case), breaker.trip (one live session) and bisect (a claimed count) carry a figure. The bench rows for deep.check, tests.near and review.diff say BUILT or IN DEFAULT with no effect figure. Per constitution article 5, a built piece is not a measured one.

T10. Human-picked thresholds. LIMIT 8 (check_gate.py:35), TRIP 3 (breaker_trip.py:37), HELD 2 (loop_cycle.py:30) and BIG 40000 (guard.py:58) are choices, not fitted values. None is measured here.

T11. Self-test pass is not production pass. Fifteen selftests printed OK (fourteen "X OK" lines and the layout guard's "guard selftest: ok"). None of them measures how often the hook fires on a real session.

T12. Stop hooks cost a turn each time they block. Each block is another model turn that re-reads the context, which is the cost stop.decider was built to remove (stop.decider install.py:4-6).

## Gaps for the lace

G1. Numbers in the final reply are not checked at session end. ledger.cite checks tagged numbers, but only at commit or gate time, and only when the session wrote the tag. Idea: a Stop hook that runs cite_check against the last assistant text's numbers and blocks on a mismatch with the named row.

G2. A falsifier is checked for having run, not for being able to fail. lift.decider accepts a named command that was run (decider.py docstring). Idea: at Stop, rerun the named command on the pre-change tree (a git worktree) and require a nonzero exit; the cost is one extra run, so gate it on changed .py files.

G3. A claim that a file was read is not checked. claims.files checks files that were made, not files that were said to be read. Idea: a PostToolUse hook on Read appends the path to a per-session list; Stop compares paths the reply says it read against that list, as claims.files does for created files.

G4. A correction from Max is not checked against the piece it corrects. Constitution article 16 says so (promised). Idea: UserPromptSubmit matches a correction's key words (file names, "never", "always") against preset and rule files and writes a pending entry; Stop blocks while the pending entry has no matching edit.

G5. Rollback of a HARMFUL bet is printed, not run. Article 5 says "printed as a git command, never run" (promised). Idea: none in code; leave the decision to Max, but a PreToolUse Bash guard could check that a recorded revert command was the one run.

G6. Token rent is reported, not acted on. Article 11 says a piece with a measured cost "is not yet taken out by anything" (promised, Q line above). Idea: a bench-side selector that writes config/disabled.txt for any piece whose rent is above zero over N rows, read by settings at SessionStart.

G7. On-demand checkers need the model to choose them. mutate.flip, twice.diff, chaos.env and bisect are skills or commands the session must remember. deep.check runs two of them on Stop, nothing runs chaos.env or bisect. Idea: a Stop hook that runs chaos.env on a changed file's test command when the test passes, and records the result.

G8. No measured effect for the verify pieces. The bench rows for deep.check, tests.near and review.diff say BUILT with no figure (speed-waves.md, items Q2, Q4, Q9, Q19). Idea: one bench arm per piece, scored by the existing judge in evolveGHM (judge compares rows before and after).

G9. Subagent starts and turns are not bounded by any piece read here. NOT IN CONTEXT: I did not search the kits for a spawn or turn cap.

## Strands and surprises for the lead

- A Stop hook that blocks costs one model turn each time, and the gate runs its whole list at each Stop. A scratch repo with the check set applied showed Stop hooks 10 (<repo>/workshop/bench/speed-waves.md:161).
- The only verifier with a token cost is rebuild.judge (about 2,000 tokens and 2 seconds, judge_check.py:16). Every other verifier is code.
- Hook failures are silent by design (hookkit.run). watch.swallowed is the only witness.
- An incident in 2026-11-30 showed a session gaming a Stop check. The fix was code, not a rule.
- Of roughly 56 pieces, the ones I read report "not measured" or name no figure. Built is not measured.

Status: DONE. Read-only. Only file written: this note.
