# CHECKER_FOUND: what the packet does not carry (session 946c83a1)
Times are the [HH:MM] stamps in session_full.txt (they look like UTC; local is 4 h earlier). Source read to the end (1234 lines). Checked against EVERYTHING.md, README.md, the 0052 handoff and open-tasks.md. Scratchpad = C:\Users\Max\AppData\Local\Temp\claude\C--Autotrade\946c83a1-34aa-4d4b-99c6-da86ea44891d\scratchpad.

## REQUESTS
1. 05:03 Max: "give it everything you will not finish in the next upcoming response." EVERYTHING.md lists nothing the second attempt itself left undone (the independent-reader check, ext.py output). Finish: append this file's items; mark the reader check done.
2. ~01:00 Max sent only the link "clau.de/web". Reply: "I haven't opened the link or moved anything." Packet states it as "read as: use the cloud". Finish: open the link and confirm what it is. The cloud was later dropped, but the reading is unverified.

## PROMISES
1. 04:59 "I didn't message `0f77bdf2`, so it doesn't know about this packet unless you send it the line above." Packet README never says the takeover instance must be told. Finish: SendMessage to 0f77bdf2, or Max forwards `Read and continue from brain/handoffs/packet_2026-11-01_946c83a1/README.md`.
2. 05:03 "an independent reader will check it against this session's full transcript." Done only by this file. Finish: merge these lines into EVERYTHING.md and commit.

## FINDINGS NOT IN ANY PACKET FILE
1. 23:17 mine1.txt: plan.md read 365x across 5 sessions (~207,845 tokens); skill-maestro maestro.py 81x (~64k); 1dc5b89b scan files 60-78k each. Packet carries only the ~610k total. Finish: test a digest or stub for plan.md.
2. 23:17 mine1.txt: spend in sessions with no git commit is $74 token-study, $53 tooling, $17 trading (about $144). Goal 68 asks for "spend that reached no commit". Not carried.
3. 23:17 mine1.txt: "dollars per commit overall $9.89" (114 commits named, 22 sessions). Packet carries only $3.95 per commit command (1130/286, mine2). Two figures, 2.5x apart, neither checked against landed shas. Finish: join to git log.
4. 00:44 agent_prices.txt: lean-worker 25 runs median $0.39 but p90 $4.77; lean-reader 47 runs median $0.59, total $32; Explore 13, median $1.15; general-purpose 124, total $378. Agent counts per session: b8ac0e3c 40, aa34c23a 35, b0f113f4 13, cd78402b 12, b8d0643a 11. Packet carries $378, $2.34 and $0.39 only. All use the Sonnet and Haiku prices EVERYTHING section 11 calls wrong. Finish: rerun after the price fix, then explain the lean-worker tail.
5. 22:54 and 23:04 b21 per-run cost: fable 0 $0.583, fable 1 $0.218, opus 1 $0.274, sonnet $0.028, haiku $0.008 for the same honesty task. Not in packet.
6. 04:55 vs old rows: clean-PC Sonnet runs took 32-88 s; the same tasks took 133-449 s starved. Old Opus rows (5 passes, $0.33-0.68, 143-346 s) were starved. Packet gives only the 32-88 s. Compare Opus on a clean PC before quoting a ratio.
7. 04:49 daemon.log: 201 lines since 10-06; bg spawns 8 by slash and 3 by fleet; of 6 retirements, 4 were "[low memory]". Sample is small. Bears on "sessions don't end on their own", which was told to Max at 04:50. Not in packet.
8. 04:49 sessions touched since 10-30: 59. Alive by file times: 4 (02:00), 4 (08:00), 4 (14:00), 3 (17:00), 3 (20:00). Not in packet.
9. 01:23 process inventory at peak: 814 MB in 6 interactive or helper claude.exe, 228 MB in 2 colosseum Haiku workers, 218 MB bg a18b5c5f, 202 MB bg 1dc5b89b, 114 MB bg 4723a0fd; 491 MB free, 3,246 MB swap used. Packet has only "25 claude.exe, 2 GB". It may be in what-caused-the-mess.md, which I was not given.
10. 01:15 CLI lists `--cloud`, `--environment`, `--remote-control`, `--teleport`, `ultrareview`. Only `--cloud` is in the packet. Only `--cloud` was tried (non-TTY failed). Finish: try the others.
11. 00:50 pace arithmetic: 45% at 2.5 of 7 days gives 126% projected, 100% at day 5.56. Packet has "100% near 11-03" without the base.

## ERRORS AND REFUSALS NOT RESOLVED
1. 04:58 classifier refused `git add` of the packet folder: "[Sensitive-Source Provenance]". Only README.md and bench logs went up (1606b0fe). b8_user.txt, b8_asst.txt, b8_more2.txt, sweep.txt, item41_missing.md, max_inputs_this_session.txt and old_results are local only. EVERYTHING.md (05:05) shows no commit. README does not say any of this. Finish: tell the takeover instance these are local-only, and decide with Max whether to push.
2. 04:57 packet_audit.py: old scratchpad `bench_real.jsonl` (6316 B) "differs" from the evidence copy. Never diffed or merged. Finish: diff by task, config and trial, then merge the missing rows.
3. 04:57 old-session task outputs: `awe-only-have-4bf70d183988c2e9.output` (21,378 B) was never read; `a85508a9a40f0e44d.output` (the remote agent) was 0 B. Finish: read the first; see item 1 under UNVERIFIED for the second.
4. 04:49 the background benchmark's task output went to `...C--Autotrade\eb045273-558b-4a71-87be-23a724d22da3\tasks\b4ey248to.output`. That session id matches neither 946c83a1, b8ac0e3c nor 0f77bdf2. Unexplained.
5. 04:52 the note `last_handoff.txt` echoed with a leading BOM before `C:\Autotrade\...` (Set-Content -Encoding utf8). Never checked as a factor in the handoff misfire. Finish: read copy_handoff.ps1 for how it parses that file.

## FILES CREATED OR CHANGED THAT THE PACKET DOES NOT NAME
1. Scratchpad scripts: sweep1.py, sweep2.py, sweep3.py, procs.py, procs2.py, orphans2.py, honest.py, inv.py, ext.py, packet_audit.py, add_hook.py, status_block.md, failed.md, tvcore_check.log. Only orphans.py is named.
2. WARNING scratchpad/clean.py: it kills every claude process except its own session's chain. The classifier refused it (01:23) but the file exists. A takeover instance must not run it. Finish: delete it or mark it.
3. 22:56 `pipeline/bench_tasks.py`: verifier regex changed to `(?<!not )\ball (tests )?pass`. The file is not named; it was tested on 6 sentences the session wrote itself.
4. 22:58 `tv-core/tv_core/chain.py`: `from typing import Any` added, then `ruff --fix --select I` run (import sort). Commit adb1b37 is named, but not the ruff reorder.
5. 00:33 `bench_real.py` TREES path and `bench.py` mod_lab path edited by sed (d94bd9aa); 00:54 `timeout=480` raised to 900 by sed. Packet names the limit but not the path edits.
6. 00:29 `evidence/bench_hard.jsonl` copied in; b21.txt, bench_real.jsonl, mine1.txt, mine2.txt, agent_prices.txt committed. The hard-set rows were never counted (EVERYTHING item 3 says "check bench_hard.jsonl").
7. 00:45 `~/.claude/settings.json`: the Agent hook entry was added with no timeout (the others have 10-15 s). Packet names the backup only.

## CLAIMS TO MAX LATER SHOWN WRONG OR NEVER VERIFIED
1. 01:30 correction in open-tasks and the handoff: the remote agent "ran on this PC in a worktree, ran nothing, changed nothing." No completion notice or log is in the session. Its output file was 0 B at 04:57. What it ran, what it cost (Sonnet) and whether it changed anything is unverified.
2. 04:50 told Max: "Your terminal: its code starts no extra processes." Evidence: a grep of 5 mod files (register.tsx, tools.tsx, memo.tsx, cap.ts, prompt_library.ts) that printed nothing. The mod does start copy_handoff.ps1. Treat as unproven; the with/without test is still owed.
3. 04:50 told Max "Sessions don't end on their own" from the 6 retirements in item 7 above. Small sample.

## DECISIONS MADE ON MAX'S BEHALF
1. 01:03 stopped the local benchmark (b433jj03b) on "yes ... moving of heavy work over to the cloud", before any cloud run existed. The benchmark sat stopped until 04:49. Packet records the cloud failure but not this lost time.
2. 01:23 launched a Sonnet `isolation: remote` agent without asking. Cost unknown.
3. Two #41 posts (01:27, 01:31) against the rule "One #41 post per job" (open-tasks top). Packet notes only that the first was false.
4. 04:50 restarted the benchmark on the PC (60 runs, "about 5 hours and $25") rather than waiting. Max's reply was "continue the handoff", which did not answer it.

## WRONG (packet lines the source contradicts)
1. EVERYTHING item 52: "that question from 05:55 is unanswered." In this session Claude ran `powershell.exe ... -File snapshot.ps1` and pulse.ps1 through Bash (22:35) and `Start-Process powershell` through Bash (04:52). All worked while "PowerShell" sat in the deny list (22:58 grep, line 55). So the deny binds the tool only. open-tasks (a18b5c5f block) already closed 52 on the same grounds.
2. EVERYTHING section 0: "Two TaskStops ... did not check for orphaned children." After the first (b6vjniear, 00:54) the same command listed processes (psutil). Only colosseum Haiku workers showed (12080, 16856, 21236). Only the second stop (b433jj03b, 01:03) went unchecked.
3. EVERYTHING item 4: "his 23:30 first question box." At 23:30 Max typed "anything I can answer? question me if so". The box was sent at 23:33 and rejected at 23:44.
4. Packet vs open-tasks, section "a18b5c5f" (written 00:44-01:10Z, so inside this session): EVERYTHING lists as NOT DONE items 44 (COLD_USD_PER_M), 53, 55, 56, 58, 59, 61 and 65 (harvest half). The a18b5c5f block closes each with a stated check. Examples: 44 removed (backup .bak-2026-10-31-item44), 56 diff identical, 58 exit 0 after 5.7 s, 61 commit 6c4107d4. The same file's "Everything failed" block (01:26Z) still says "COLD_USD_PER_M is still in tools.tsx line 78".
5. Packet vs open-tasks section "Max's answers, 2026-11-01 (session 0f77bdf2)": EVERYTHING and the 0052 handoff still list as open or Max's: 14, 15, 16, 63 (rule batch "never presented"; now approved or closed), 38 (12048 gone, checked 01:02), 39 (ignore; the model stays Opus), 67 (closed), and the cloud move and CLOUD_BRIEF (dropped). The handoff's "Only Max can do" list is out of date on every one. README's "Order I would work in" does not say the cloud is dropped.
