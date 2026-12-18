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
