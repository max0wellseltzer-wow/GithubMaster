# w_investigate: transcript investigations (2026-11-01, lean-worker, nothing committed, nothing edited but this file)

Method: one stream over every ~/.claude/projects transcript since 2026-10-24 outside folders with Temp in the name
(347 files, 14,015 replies, $1,120 list), reusing `tools/cost_truth.py` scan_file + finish + PRICE through a tee wrapper.
Scripts and the pickled facts are in `C:\Users\Max\AppData\Local\Temp\claude\C--Autotrade\946c83a1-34aa-4d4b-99c6-da86ea44891d\scratchpad\`
(mainpass.py, a1.py = items 25/75/89/90, a26*.py, a27*.py, a71*.py, churn.py, hooks2/3/4.py, carta.py; outputs a1.out, a26b.out, hooks3.out, hooks2.out).
Files with Temp in the folder name were skipped, so totals differ a little from `ledger.txt` ($1,049 / 12,856 replies, which counted them).

## 25. Stop reasons joined with cache re-writes after a gap
Number: 67 replies re-wrote a cache after the gap outlived it (main gap over 3,300 s, subagent over 280 s); extra cost $67 = 6.0% of $1,120
(ledger.txt said 60 and $58 = 5.3%; the file set differs). Evidence: a1.out section 25 (cost_truth `cold` flag + the stop_reason of the reply before).
- Previous reply stop_reason: tool_use 37 replies, $38.0 (57%); end_turn 30 replies, $29.4 (43%).
- Top cause 1, a tool call that ran long (tool_use then tool_result, 31 replies, $26.4): Bash 11 ($7.9, median gap 1,024 s), PowerShell 7 ($7.7, median ~9,400 s,
  main-session waits), Grep/Read/Glob batches 14 ($13, gaps 420-650 s, mostly in subagents, whose cache lives 5 min, so one slow tool or a stall of 5 min is enough).
- Top cause 2, Max went idle after an end_turn and typed (19 replies, $18.5; gap 1-12 h, 1 h cache). One of these is $3.2-3.9 (162k-200k context).
- Cause 3, a background-task notice arrived after the cache expired (15 replies, $19.1): 5 of them after tool_use (waiting on AskUserQuestion, $10.9), 10 after end_turn.
- Split: subagent files 44 replies $35.6, main 23 replies $31.9. Largest single: $3.94 (0219dacf, 13,066 s gap, 200k context).
- What stops a finer answer: the transcript does not say why a tool took 400-650 s (stall, 429 retry or PC sleep); the gap is all it records.

## 26. Verifier subagents
The "31 runs, $66" label in b22.txt is a regex on "verif" in the first message and mostly catches skill builders ($89 for 31 by that regex), so I redid it.
Strict set (agentType numbers-auditor or edge-adversary, or a description starting audit / recheck / verify / re-judge / judge / spot-check / red-team / code-review):
15 runs, $18.34; 12 are real verifiers ($16.3) after dropping three that only mapped or listed things. A loose description match gives 40 runs, $75, mostly builders. Evidence: a26b.out, a26c output.
Final reports were read from each run's SubagentHandback message. All 12 found at least one defect:
- numbers-auditor x3 ($1.64): 1dc5b89b 23 MATCHES / 3 DIFFERS; b8d0643a verdict FIX THESE (276 vs 275 commits, 29 vs 28 percent, $2,275 vs $2,274); b8ac0e3c 2 MATCHES / 3 DIFFERS ("67 agents" should be 71 and $241; "263 contexts" should be 267; "n=2 Bash calls" was 1).
  Defects are small number slips in notes, not wrong conclusions.
- edge-adversary $2.01: 6 CHANGE items on ring 4's research cards (a coverage-map test gap, a wrong break-even unit, CF1 waits 6.4 years not 7-13 months).
- Re-judge weak DONE rows $3.66: 78 of 249 earlier DONE verdicts were wrong or partial. Blind-sample audit $2.13: 9 of 222 sampled rows NOT-COVERED.
- Guide-lineage verify $1.42: 21 corrections (17 PARTLY). Judge 68 lens runs $1.27: 9 bug repros. /code-review $1.06: 1 real bug (settlement_truth_store.py dropped the pyarrow check).
- Recheck fix-list batches 0-2 ($3.12): 25 fixed, 8 still failing, 2 new-bug flags.
Reading: the verifiers earn their cost when the work product is a table of numbers or verdicts; I did not check whether a human acted on each finding.

## 28. Hook ledger: AFTER COMPACTION and blocked-call (proposals, nothing edited)
Source: `skill-library/hook-cost-ledger/hook_ledger.py --days 2` (21,459 tok / 63 fires and blocked-call 23,132 tok / 29 now, 16,438 / 25 earlier), plus raw attachments (hooks2/3/4.py).
- AFTER COMPACTION = `tools/hooks/after_compact.py` (SessionStart, matcher compact). Its text: header line, up to 15 asks cut at 600 chars by sweep.py line 206,
  an "ASKS n from <uuid>.jsonl" footer from sweep.py line 207, the MANUAL line (about 140 chars), and "Writer: NONE" (133 of 139 fires).
  Over 139 unique fires in 9 days: 208k chars, median 1,256 chars (about 315 tok), median 5 asks.
- Safe edits, simulated on those 139 fires (hooks4.py), nothing lost that the compaction summary or transcript does not hold:
  1. `after_compact.py` report(): `asks = "\n".join(ln[:350] for ln in asks.splitlines() if not ln.startswith("ASKS "))` (drops the footer and caps each ask at 350): 3.7% + 9% = -12.7%.
  2. `MANUAL = "plan work only: PLAN.md section 25 and the newest #41 comments"`: -4.6% more.
  3. In report(), skip the writer line when it is "Writer: NONE": -0.8% more. Together -18.2%, about 65-68 tok a fire; test_after_compact.py line 35 asserts "Writer:" appears, so change that assertion to the writer-present case only.
  Bigger, behaviour-changing: `want: int = 15` to 8 and `--last 8` (together with the above -33%, 125 tok a fire); test_after_compact.py lines 64 asserts ASK-19 and ASK-05 from the last 15, so it needs a matching change. Ask Max first.
- blocked-call row is mostly noise: the ledger test (line 73: "hook error" and "block" anywhere in a tool_result) also matches ordinary outputs that mention those words.
  In the 2-day window 44 of 86 matches were non-error results (115k-char reads of notes, 955k chars in all). The real hook-error results are about 88 in the same window, about 5.2k tokens
  (escape-proof heredoc 39 fires about 65 tok each; Read usage guard 17; pre.py destructive-command 21; rule_gate 4; no_test_weakening timeout 5).
  Edit: hook_ledger.py line 73 add `and b.get("is_error")`; then blocked-call falls from 23k to about 5k and the KEEP verdict stays. No trim is worth making to the block texts (65-75 tokens each).
- Others in the same ledger for later: GENOME SAME HEARTBEAT 7,821 tok / 34 fires (230 each, TRIM), TOPIC SWITCH CHECK 6,132 / 55 (DROP?).

## 27. Guard failure "No module named 'tv_core'"
Found once in real use: subagent aabb85e6503affd27 (session b8ac0e3c, lean-reader on sonnet), 2026-10-31T21:54:14Z, a Read call:
`PreToolUse:Read hook error: [python C:/Autotrade/tv-guard/hooks/pre.py]: guard cannot load (ModuleNotFoundError: No module named 'tv_core'); blocking until it is repaired`.
The other hits are quotes of that line in later notes (b22.txt etc.). Evidence: a27b.py output.
- Cause: pre.py main() does `from guard.hooks import handle` and guard/hooks.py line 33 imports tv_core; tv_core is an editable install (`__editable__.tv_core-1.0.0.pth` in site-packages).
  The same subagent made 80 tool calls with 1 failure: the Read one second earlier and the Read one second later both passed, so the module was importable. It is a transient, not a broken install
  (most likely a parallel burst of Read hooks on a 3.9 GB PC under memory pressure; I could not see the memory state at that second).
- Fail-closed on a transient: yes. pre.py lines 61-67 return exit 2 on any import exception with no retry. Effect that time: the agent gave up on its cold-replication check and said so in its report.
- Proposed edit (not made): wrap the import in pre.py as two tries with a 0.3 s sleep between before returning 2. That keeps fail-closed for a real break and absorbs a one-second blip.

## 66. The 429 first probe in interactive sessions
Evidence: b20_raw.txt, b20_interactive.txt. One capture (n=1): the first /v1/messages call at t=21 s was 315 chars, 0 tools, no system prompt, model sonnet, status 429,
input / write / read / out all 0. The first real request (#2) came at t=50 s, status 200 (15,520 tokens). Billed cost of the probe: $0, 0 tokens.
It is not in the transcripts (nothing records a 429 probe), so I cannot count how often it happens; the proxy capture saw it once in a 2-turn run with no title, summary or classifier calls.
Nothing to cut: it is the CLI's own call (looks like a rate-limit or quota check), costs nothing and the real turn that follows succeeded. What stops more: a second capture to show it recurs.

## 69 and 80. Code rewritten within 7 days, and what corrections cost
69 (git log --since=30.days --no-merges --numstat, code files .py .ps1 .bat .js .ts .tsx .mq5 .sh; a line deleted within 7 days of the commit that added it, newest additions first, per file; churn.py):
root plus 11 submodules, 1,937 commits, 514,936 lines landed, 14,496 deleted within 7 days = 2.8%. Per project: root (tv-lens, tv-forge, tv-desk, tv-exec, tools, plans) 2%, tv-core 4%, tv-screener 5%, tv-harvest 3%, tv-tests 3%,
tv-forward 6%, tv-lab 7%, tv-guard 13% (161 of 1,286 lines), tv-blend 1%, tv-ledger 2%, tv-shapes and quality-kit 0%. With json, toml and yaml counted too it is 7.1% (790,742 landed, 56,491 churned).
Reading: rewrites are rare; only tv-guard and tv-lab are above 6%. Caveat: this counts deleted lines, so an edit of a line counts once, and later (8-30 day) rewrites do not count.
80 (rough): the turns that answer Max's correction-like typed asks cost $15 and the repeat-like ones $21, against $674 of main-session spend (a1/a71 output). The spot check below says about half
of the correction-like and a third of the repeat-like are real, so the corrections after wrong claims cost about $8 (1.2% of main spend) and repeats about $7. I could not link a correction to the exact claim it corrects.

## 71. How often Max repeats an ask or corrects a claim
Heuristic regexes on Max's typed text (main sessions, a71.py): 110 sessions, 804 typed messages; 29 correction-like (3.6%), 31 repeat-like (3.9%, includes word-overlap of 60% or more with one of his last 30 messages).
Sessions with 10 or more asks (26 of them, median 18 asks): 0.85 correction-like and 0.81 repeat-like per session, about 0.37 and 0.35 per 10 asks.
Spot check of 9 matches each: about 5 of 9 correction-like were real corrections ("nope", "no not every open item", "no and no", "how tf is this the first time you told me"); about 3 of 9 repeat-like were real
(the rest are "again" in a new ask such as "hit me with the questions again"). So the real rates are roughly 2% corrections and 1.5% repeats of typed asks, about 0.5 each per session of 10 or more asks.
Highest: cd78402b (74 asks, 5 corrections, 4 repeats), 946c83a1 (25, 3, 2), 22b0013f (85, 2, 3). Not counted: long pasted messages (over 600 chars), and corrections that do not use these words.

## 75. Top repeated failed-call classes with cost
1,069 failed tool calls in 14,015 replies. Cost per class = the reply that issued the failing call, its cost split over that reply's calls (actual), and also failed turns x mean main reply ($0.090). Evidence: a1.out section 75.
1. PowerShell exit code not 0: 337 calls, 334 turns, $28.3 actual ($30.1 mean-priced). Mostly failing test runs and scripts (e.g. buttons.test.tsx), so part is useful signal.
2. Bash escape_check.py hook block (heredoc with backslash or drive path): 118 calls, $9.1 ($10.6). Avoidable: the rule is in CLAUDE.md.
3. Bash exit code not 0: 114 calls, $6.8 ($10.2).
4. AskUserQuestion rejected: 3 calls but $5.4 (large contexts); a choice by Max, not an error.
5. Glob timeout (ripgrep over 20 s): 45 calls, 39 turns, $5.0 ($3.5); matches the "never Glob at the root" rule.
Next: Bash pre.py destructive-command blocks 53 calls $3.8; Edit "file changed since read" 42 calls $3.5; PowerShell auto-mode denials 18 calls $3.4.
All failed calls: $94.5 actual = 8% of spend, an upper bound because those replies also did useful work.

## 89. Write rewrites (33% of Write text)
The 33-34% figure in open_questions_b.txt is an artifact. truth3.py read every line containing `"name":"Write"`, and api-request-blob and api-request-shape rows repeat each Write.
In 40 sampled transcripts: 340 assistant lines, 216 blob lines, 77 shape lines, 55 attachment lines for 336 unique Write ids. Counting by assistant row only (a1.out section 89):
1,952 Writes, 8.89M chars first writes, 0.336M chars rewrites of a path already written in the same file = 3.6% of Write text (76 rewrites).
By how much changed (lines of the new text that were in the old text): 18 rewrites at 80% or more unchanged (125k chars): Edit would write about 19k (saves 85%); 30 at 40-80% (117k): saves 38%;
28 under 40% (94k, new content, mostly note41.md, commit_msg.txt, msg.txt, plants_gt88.json): saves 13%. By type .md 127k, .py 115k, .tsv 30k, .json 27k.
Edit instead of Write on all rewrites would save about 161k chars = 46k tokens = about $0.9 at $20/M output. Not worth a rule.

## 90. What a 71k restart loads, by part
157 restarts inside main sessions, median context 71,845 (matches the 71k). For the 138 with 55-90k I summed transcript row sizes between the last reply before and the restart reply (a90b.py), then fitted tokens per character
(R2 0.83, parts are collinear, treat each as plus or minus 50%). Median chars per part and fitted tokens:
- Compaction summary (user text "This session is being continued"): 15.7k chars, about 4.1k tokens.
- Files restored (att:file, compact_file_reference, plan_file_reference): 26k chars, about 4.3k tokens (up to 7.5k at 3.5 chars a token); plan_file_reference alone is 30k chars when present (17 of 138).
- Invoked skills re-loaded (att:invoked_skills, in 123 of 138): 27k chars, 2.6k to 7.7k tokens.
- SessionStart:compact hook text (AFTER COMPACTION): 3.8k chars, about 1.1k to 1.8k tokens (item 28).
- Tool results and other user rows: 7.6k chars, about 1.2k to 2.2k tokens. CLAUDE.md instructions: 7.9k chars (about 2.2k tokens at 3.5; the fit cannot separate it).
- Skill listing 113k chars and agent/deferred/MCP/env listings 25k chars: always present, so the fit puts them in the 44.6k intercept with the system prompt and tool schemas
  (headless measured 15.5k to 15.9k for system plus tools, b20). So about 15-24k tokens of the 72k vary by what the work held; about 48-57k is the fixed start every restart pays again.
What stops a finer split: the parts present in every restart are not separable by regression; a direct count would need the proxy (b20 style) on one real restart.

## 22 tail. ClaudeUnattendedAudit and ClaudeTranscriptArchive
Neither calls the model. Both run `pythonw.exe C:\Users\Max\.claude\scripts\<name>.py` (schtasks list in packet old_results/bojqxqwsx_unread.txt lines 35-36).
`unattended_audit.py` (docstring lines 1-30): checks task state, RAM, disk, settings and hooks; it uses subprocess for powershell and to time the hooks in settings.json (line 151, hook commands only), writes `~/.claude/state/audit.json`.
`transcript_archive.py` (docstring lines 1-27): compresses idle transcripts in place with `compact /exe:lzx` (line 76); no claude, anthropic or network call in either file (grep for claude, anthropic, urllib, requests: no hits).

## 436b9a9d leftovers
1. PostToolUse hook errors, 273: they are in session 1758d721 (not 436b9a9d), on 2026-10-19 to 10-22 (83, 91, 62, 72 a day for all sessions). Cause: a plugin hook
   `python3 ${CLAUDE_PLUGIN_ROOT}/hooks/scripts/drift-scanner.py` (design-drift@synced) failing with `/usr/bin/bash: line 1: python3: command not found` (Git Bash on Windows has python, not python3); 306 hits in 9 days.
   About 21 tokens each, about 6k tokens in all. After 10-22 it fires once (10-30: "Plugin directory does not exist ... design-drift@synced"), so it is gone. A separate 9 errors on 10-30 come from the old
   `~/.claude/skills/token-thrift/usage_hooks.py batch` (5 no stderr, 3 "Resource temporarily unavailable" fork failures under memory pressure, 1 SyntaxError at line 225 while the file was being edited).
2. "carta-investors" block at session start (data, not instructions): a SessionStart hook_additional_context of two `<EXTREMELY_IMPORTANT>` paragraphs ("You have carta-investors tools available via the Carta MCP server...", plus a feedback-command
   paragraph; a carta-cap-table variant also exists). Source: the Carta Claude plugins, hook command `"${CLAUDE_PLUGIN_ROOT}/hooks/dispatch.sh" inject-context` (same plugin also ran capture-model, capture-slash-skill and prune-session-data).
   Seen at startup, resume and compact in sessions from 2026-10-05 to 10-22 (carta.py), about 2.3k tokens a fire (hook_ledger: 2 fires, 4,536 tok in 7 days). Nothing after 10-22; carta is not in
   `~/.claude/plugins/installed_plugins.json` or settings `enabledPlugins` now (only the plugin catalog cache names it). So it is already gone; a similar "<EXTREMELY_IMPORTANT> You have ..." block, 6 fires at 1,783 tok, appears in the ledger and I did not trace it.
3. /context 31.8k vs first reply 40.6k: this is session 0219dacf, not 436b9a9d (brain/ideas/2026-10-29_token-cuts.md line 74-76). First reply context is 40,647 tokens. Rows that entered before the first reply and that
   `claude -p "/context all"` (the 31.8k, measured headless) would not hold: SessionStart hook outputs 4.0k chars, system rows 3.9k, the pasted /context table 2.4k plus Max's ask 1.4k, environment/model/session_context/date/credential
   rows 10.3k, deferred_tools_delta 4.4k, agent_listing_delta 8.2k, mcp_instructions_delta 4.6k = 39.2k chars, about 9.8k tokens at 4 chars a token, against a gap of 8.8k. So the gap is explained to within about 1k;
   the interactive-only listings and hook text are the larger share, the pasted table about 0.6k.
