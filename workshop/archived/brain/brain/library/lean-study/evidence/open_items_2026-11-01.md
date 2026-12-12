# Open items worked 2026-11-01 (session da4dfb85 helper). Numbers come from scripts run in this session; scripts are in the session scratchpad (m12.py, m49.py, m47.py) and b15_one.py
Load at run time: benchmark holds the heavy slot; free RAM 228 MB (wmic) when measured. Headless runs used: 1 of 3 (item 46).

## 11 git-prompt noise line. DONE
Answer: gone from live sessions. The line is `/etc/profile.d/git-prompt.sh: line 28: ...git-completion.bash: No such file or directory`.
Evidence: sessions started 11-01 04:52Z (0f77bdf2, 167 Bash calls) and 4723a0fd (104 Bash calls): 0 occurrences. 946c83a1 (106 calls): 0. Last live sighting: sessions 10-31 (0219dacf 10, b8ac0e3c 121, b8d0643a 54 lines). The one hit in a18b5c5f (11-01) is a quoted file listing, not live output. ~/.config/git/ still holds only `ignore`, so the strip is the mod's.
Limit: I did not check which sessions began after the mod restart; the zero counts are what is shown.

## 12 hook times against before figures. DONE (measured; not a quiet machine, so not clean)
Method: b10_shell section D (tool_use to tool_result seconds, main sessions), windows ending now.
| window | Read n p10/p50 | Edit n p10/p50 | Bash n p10/p50 |
|---|---|---|---|
| before (item) | 5.2 / 18 | 7.6 / 39 | 5.0 / 31 |
| last 12 h | 51: 1.7 / 3.6 | 119: 1.8 / 7.8 | 227: 3.2 / 13.0 |
| last 24 h | 163: 2.7 / 10.2 | 263: 2.6 / 15.2 | 500: 4.6 / 27.4 |
| last 3 d | 695: 1.3 / 3.6 | 800: 1.8 / 10.2 | 906: 3.2 / 15.3 |
Hook timeouts (attachments type hook_cancelled, timedOut true, all hooks, all transcripts): by ISO week W41 348, W42 160, W43 236, W44 489 (through 11-01). By day: 10-24 142, 10-28 45, 10-31 387, 11-01 20 (partial day). 10-31: 291 were `usage_hooks.py` without `-S -B`, 11 with it. 11-01: 6 on `-S -B usage_hooks`, 4 on `-S -B turn_log`, no unflagged ones in the top rows.
Limit: not the "once quiet" re-measure. Shorter windows are faster but also later in the day and the p50 includes the model-free wait for permission prompts; the windows overlap, so the three rows are not independent. Free RAM was 228 MB, benchmark running. The 8-in-8-days figure counted one hook (no_test_weakening) so it is not comparable to my all-hooks counts. `tools/usage_meter.py` not run (about 80 s heavy).
Say: latencies lower in every window; cause (flags, chain patch, WINELOADERNOEXEC, or just less load) NOT separable here.

## 27 guard "No module named tv_core". DONE (diagnosis); fix NEEDS MAX
Transcript line: ~/.claude/projects/C--Autotrade/b8ac0e3c-64f4-4f6c-a81f-2be100087420/subagents/agent-aabb85e6503affd27.jsonl line 61, 2026-10-31T21:54:14Z, tool_result is_error: "PreToolUse:Read hook error: [python C:/Autotrade/tv-guard/hooks/pre.py]: guard cannot load (ModuleNotFoundError: No module named 'tv_core'); blocking until it is repaired". It blocked a Read of skill-library/comparative-physiologist/SKILL.md. (Other grep hits are quotes of that text.) This is the only real one I found; the cold-replication block in skill_ideas 7 is the same string.
Import path: settings.json runs `python C:/Autotrade/tv-guard/hooks/pre.py` (no -S -B). pre.py:65 `from guard.hooks import handle`; tv-guard/guard/hooks.py:33-34 `from tv_core.chain import Chain`, `from tv_core.paths import data_dir`. Neither guard nor tv_core is on sys.path by itself: both come from pip editable installs (`__editable__.tv_core-1.0.0.pth` runs a finder with MAPPING tv_core -> C:\Autotrade\tv-core\tv_core). Today both import fine (`python -c "import guard, tv_core"` ok).
Fails closed on a transient? Yes: any exception on that import returns exit 2 (pre.py:66-68), by design (hardened 2026-10-07). It blocks the one tool call; the caller can retry. No retry inside the hook.
Cause of the transient: not proven. The .pth path is consistent with a site-packages/.pth load failure under memory pressure; I have no run that reproduces it.
Recommended fix (not applied): in pre.py main(), on ImportError/ModuleNotFoundError retry the import once after about 0.5 s; if it still fails, insert the two repo roots (C:/Autotrade/tv-guard, C:/Autotrade/tv-core) into sys.path and try a third time; only then exit 2. Keeps fail-closed for a really broken install and removes dependence on the .pth. Needs Max: edit tv-guard (his security-reviewed file); also whether to add `-S -B` to the command in settings.json (that would REQUIRE the sys.path fallback, since -S skips the .pth files).

## 37 cold-replication. DONE
Read the file. One line: it checks a claimed number by rerunning its recipe in a clean room with the claim sealed away; it does not change the benchmark method, but could be used to replicate a headline benchmark result (e.g. the 10-of-10 queue) by a fresh agent. No real receipt has been replicated with it yet (its own note).

## 31 unused_ideas.md and skill_ideas.md. DONE (rough; from the board, ledger, and evidence files already cited, no new tests)
unused_ideas: 1 175k nudge: untested (auto handoff at 200k was removed). 2 cold-window guard: untested, built not live. 3 heredoc line: done. 4 git-prompt.sh: done by other route (item 11); the file itself was not created. 5 .rgignore: partly done (root .ignore, rg 9 s to 4 s; Grep tool at root still times out). 6 ListAgents: untested, no figure. 7 Edit over Write: dead, 3.6% / $0.9. 8 SessionStart text: untested (six hooks removed, no after number). 9 compaction decision-flip: untested. 10 Sonnet main: Max ruled Opus main; 10 of 10 at n=1; closed. 11 lean-main: tested as main agent 10 of 10, $1.407 vs $1.774, n=1; Max decides. 12 stale skills: untested, no evidence found. 13 env switches: CFC dead (0), disableBundledSkills dead (13,184 both ways), attribution/git live, NONESSENTIAL_TRAFFIC needs benchmark. 14 smaller Reads: untested, Read is 4.4% of lifetime cost so bounded. 15 omitClaudeMd: lean-reader done (item 49), lean-worker untested. 16 damping: dead (0 spawns in 16 runs, $3.02 vs $3.20); verify-removal untested. 17 role lines: untested. 18 minify our tools' output: untested (generic output filters dead at 1-6%). 19 learn failures / stuck-check: untested (failed calls 1,530, about $162). 20 HTML comments: untested, needs Max. 21 habits: see 47. 22 measurements due: not due yet (11-07, 11-15). 23 run-at-low then re-run: untested.
skill_ideas: 1 off-transcript spend: untested. 2 cluster bootstrap: untested. 3 listing priced: done (1,142 tokens each). 4 replicate n=1: untested. 5 Haiku cascade: untested. 6 benchmark ceiling: still at ceiling (10 of 10), untested. 7 guard fragility: counted here (item 27: 1 real block); lazy import untested. 8 RAM gate vs timeouts: untested (counts now exist, item 12). 9 cap subagents: dead (cap rejects; 1 of 3 lost). 10 close sessions: untested. 11 CLAUDE.md audit: done (/context 14k to 11.7k). 12 memory prune: dead (auto-memory off). 13 hook ledger re-run: untested. 14 burn gauge: untested. 15 re-write after gap: partly (goal 25: $185, 8.5% of spend; lead). 16 verifier subagents: partly (goal 26: 5 runs, $3.71). 17 version tag: untested.

## 46 free-note test. DONE (5 of 5 scored, hand-scored)
Script and data present (pipeline/b15_note.py, evidence/b15.txt, handoffs, tools/auto_note.py). Ran only the crashed 5th (2026-10-30_1530_ac5d97f1) with a UTF-8 copy of the script: 1 Sonnet low headless run. Free note 4,435 chars (~1,108 tokens).
Fifth result: job found (token/usage cuts, mod buttons); next step given "ask Max what he wants, offer new session to try buttons"; real next step was: tell Max whether the clear/paste/send arrived, fix a failing button, run snapshot.ps1. Partial.
Scoring by me, across the five (n=5, one scorer, not blind): job recovered 5 of 5; exact next step matched 0 of 5; direction roughly right (nothing urgent / ask Max / confirm arrival) 3 of 5 (b8d0643a, 1a81a199, ac5d97f1); wrong or truncated 2 of 5 (0219dacf said check commit state vs real "nothing due"; 436b9a9d truncated in print). Missing in all: dated follow-ups (11-07, 11-15) and named commands.
Limit: free note is cut just before the handoff, real "next step" includes things decided after; small n.

## 49 lean-reader / lean-worker in-process start size. DONE
First assistant request (input + cache read + cache write) per helper transcript, from .meta.json agentType, excluding Temp (benchmark) dirs.
| type | before 11-01 (10-31) | 11-01 |
|---|---|---|
| lean-reader | n 47, median 7,743 (min 3,745, max 8,829) | n 19, median 3,433 (min 3,378, max 3,852) |
| lean-worker | n 25, median 11,560 (min 10,013, max 294,594) | n 29, median 10,598 (min 7,766, max 55,620) |
Limit: lean-reader fall (-4,310, -56%) matches omitClaudeMd, but the start-trim (tool list) went live 11-01 as well, so the two causes are not separable. lean-worker -962 (-8%) is within the spread; its max values are resumed or forked runs. All helpers share the dates (10-31 vs 11-01 only), no null pair.

## 57 can the mod run /clear itself? DONE: yes
Types: index.d.ts:4909-4910 `command: { run: (input: CommandRunArgs) => Promise<CommandRunResult> }`; 1828-1831 CommandRunInput.command is the command name without slash ("compact"). hooks/tools.tsx:606-623 answerHandoffAsk already calls `$.command.run({ command: 'clear' })`, inside `$.clock.after(300, ...)`, with comment that it rejects inside a hook the turn waits on; on rejection it toasts "Type /clear". index.d.ts also documents SessionStart source 'clear' (12418). Live: evidence/handoff_live.txt shows `SessionStart:clear` fired 2026-11-01 07:09:42Z, consistent with a clear happening; I did not confirm that it was the mod's call.
Limit: not run; the type file does not say which commands `command.run` may run, so /clear is only shown by the mod's own use.

## 66 first 429 probe in interactive sessions. DONE (identified); why 429 unexplained
It is Claude Code's own startup quota check: in the binary (~/.local/bin/claude.exe) `source:"quota_check"`, `messages:[{role:"user",content:"quota"}]`, `max_tokens:1`, no system prompt, no tools, `maxRetries:0`; it reads the rate-limit headers. Matches b20 row 1 (msgs 1, tools 0, sys "", 315 chars, out 0).
Unexplained: why that probe returned 429 in the b20 run (status 429, while later calls returned 200). The proxy logged no body or headers, and I did not rerun.

## 47 habits /rewind, one message, interview-first. DONE for what can run; rest NOT DONE
/rewind: a rewind shows up as a user message whose parent already has a different child. Across 93 main C--Autotrade sessions: 1 fork. So Max basically never rewinds; benefit cannot be measured from that.
One message / interview-first: no transcript has a controlled outcome. First-message length vs typed-message count was computed but is confounded by session kind (short first messages are mostly 1-message sessions), and my request-count column was broken (0), so no result is reported. Needs a benchmark arm or Max's own tracked trial.

## Backlog C items. One attempt each
- 2 unexplained token gaps: (a) /context 31.8k vs 40.6k: already explained within about 1k in evidence/w_investigate.md item 3 (interactive-only listings and hook text about 9.8k vs gap 8.8k). DONE. (b) 227M vs 244M (usage_meter): NOT DONE; usage_meter takes about 80 s heavy CPU and the benchmark holds the slot. Hypothesis only: the dedup difference (one response logged per content block) could explain it; not tested.
- 273 PostToolUse hook errors: the number 273 does not match my count. hook_non_blocking_error by day: 10-19 83, 10-20 91, 10-21 62, 10-22 88, 10-24 5, 10-25 3, 10-27 3, 10-29 4, 10-30 82, none 10-31 or 11-01 (my pairing of day to command was garbled, so use day totals only). Across all transcripts PostToolUse errors total 571: drift-scanner.py 312 (Edit) + 246 (Write) = `python3: command not found` from a plugin hook (`${CLAUDE_PLUGIN_ROOT}/hooks/scripts/drift-scanner.py`), plus 7 token-thrift batch errors. Cause: plugin hook calls python3, which does not exist on this PC. Stopped after 10-22 (plugin gone per w_investigate). DONE; 273 itself NOT matched.
- maestro cost --listing 186k vs 1.4k: ran it: now "~221,259 tokens per session start", 1,930 described skills (library). Cause: it counts every skill in skill-library as listed; the real listing (billed) is 1,142 tokens (board). Suggested fix, not applied: count only skill folders Claude Code actually loads (~/.claude/skills, plugins, project .claude/skills), or label the figure "if every library skill were installed". DONE.
