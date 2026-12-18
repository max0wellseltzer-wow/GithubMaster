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
| 9 | doctorGHM + rtk_guard read a switchboard's slots as the hooks they are | `doctorGHM.py .`: 11 false "not run" faults -> 0; start text "RTK IS OFF" 111 B -> 0, and the rtk installer no longer re-runs at every start | KEPT | loadout/doctorGHM.py through_board, rtk_guard.py boarded |
