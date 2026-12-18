# Ledger: things built from this session, each with its measurement (Max 2026-12-18: 55 measurable improvements)

Status words: KEPT (in GHM, measured better), DROPPED (measured worse, taken out), FACT (a measured finding saved to
memory that changes what GHM does or believes). Newest last.

| # | What | Measured | Status | Where |
|---|---|---|---|---|
| 1 | `leanp.py --oneshot`: one tool-less call, files packed in, whole files out, check, <=2 repairs | $0.0029 -> $0.0022 (-24%), 17/17 x6 | KEPT | loadout/kits/limit/run/run.lean/leanp.py |
| 2 | No prompt cache on a one-call run | 1,121 tokens of 1-hour cache write (2x) -> 0 per call | KEPT | leanp.py oneshot_command |
| 3 | Thinking cannot be switched off on headless haiku | 5 settings, all 1.4k-2.6k thinking tokens | FACT | memory/facts |
| 4 | Per-message bursts in `leanp --job` (resumed, then fresh) | +24% to +90% vs one live session | DROPPED | rejected.jsonl, README |
| 5 | `benchGHM.run_hooks(prompt=)` + `prompt_replay.py`: real prompts through the prompt hooks | baseline: 6 fires, 2,627 bytes on 20 prompts | KEPT (measuring stick) | workshop/bench/benchGHM.py |
| 6 | `hookkit.own_words` / `asked`: keyword prompt hooks read the person's ask, not a pasted answer | prompt hooks on this session's prompts: 6 fires, 2,627 bytes / 20 -> 1 fire (a real one), 491 bytes / 23 | KEPT | .claude/hooks/hookkit.py (+ bin, loadout/kits copies), skill_cue, merge_queue_nudge, guide_brace |
| 7 | skill_cue profile-first: a timeout that happened, not source code naming one | this session's Bash results: 3 false cues / 90 -> 0 / 92 | KEPT | .claude/hooks/skill_cue.py TIMED_OUT |
| 8 | leanp stacks lowthink/p4: their saving is not from thinking (it cannot be switched off on haiku) | claim corrected against the 3 v 3 probe | KEPT (truth) | leanp.py STACKS comment |
| 9 | doctorGHM `runners()` reads `.claude/switchboard.json` slots that are not off: hooks wired only through the switchboard were called unrun | `ghm doctor` on GithubMaster: 11 false `not run` faults -> 0 | KEPT | loadout/doctorGHM.py switchboard_commands |
| 10 | `leanp --oneshot` with no file named: packs the repo's tracked text files (to 60 KB) and shows a check that already fails | 4 bug-fix fixtures (lace-4), haiku, 3 runs each: 12/12 right both arms, `--edit --check` $0.0018 and 9.9 s -> oneshot $0.0012 and 6.0 s (-31%, -39%); +17% on the two-bug fixture | KEPT | leanp.py tracked(), bench/rows-oneshot-wide.jsonl, drive.py arms leanp + oneshot |
| 11 | route.pool runs the first helper alone, then the rest together (cache warming, idea 34) | 4 haiku helpers on a cold 20 KB brief: $0.0064, $0.0063 -> $0.0026, $0.0025 (-60%), +1 to 2 s | KEPT | loadout/kits/find/route/route.pool/pool.py, bench/poolwarm.py |
| 12 | A leanp start is 2,696 tokens and is cached: 2,071 shared by every repo, 623 the repo's own | cold call $0.00054, warm $0.00003 (18x); 3 parallel calls in a new repo each read 2,071 and wrote 623 | FACT | bench/cacheprobe.py, memory/facts |
| 13 | trim.pointer's 6,000-byte limit holds on a live session (handoff idea 5) | session b626649b: 5 cuts, 23,273 bytes kept out, 1 read back; no change needed | FACT | `trim_pointer.py --rate` |
| 14 | `leanp --edit --check` tries the one call first by itself (check red now, repo under 60 KB whole), then the tool session only if still red: no session has to know a new flag | same 4 fixtures, 3 runs each: 12/12 right, $0.0018 and 9.9 s (LEANP_ONESHOT=0) -> $0.0013 and 6.3 s (-28%); the fallback ran 0 times | KEPT (default) | leanp.py run() FIRST, small(); drive.py arm auto |
