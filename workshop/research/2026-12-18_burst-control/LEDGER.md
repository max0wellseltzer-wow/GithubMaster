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
| 10 | `leanp --oneshot` on a modify-existing-file task (bench/task2) | 17/17 x3 both arms; $0.0019 = $0.0019: no saving there | FACT | bench/task2/run2.sh |
| 11 | Fresh bursts on long jobs (4/8/12 msgs) | +8% / +36% / +23% vs one live session; no crossover | DROPPED | bench/longjob/RESULTS.txt |
| 12 | Cache warming before 4 parallel leanp runs | $0.00079 -> $0.00099 (+25%): cold runs already share the cache | DROPPED | bench/warm.py |
| 13 | hookkit.ask keeps its 5-min cache | lone call -20% without cache, but a repeat call -80% with it | FACT | (audit) |
| 14 | subagent_start: readyGHM fault line goes to the main session only | knowing subagent start 1,409 -> 1,183 B (-16%) | KEPT | subagent_start.py (both copies) |
| 15 | trim_pointer threshold replay | lower LIMIT saves 21-52% but cuts real error lines; needs raw outputs | FACT | bench/trim_replay.py |
| 16 | trim.same installed as switchboard slots | 213 real Bash results: 215,719 -> 192,033 B (-11%) | KEPT | .claude/hooks/trim_same.py, switchboard.json |
| 17 | max-turns cap / output cap / Bash,Edit-only tools on short edit bursts | +0% / -1.5% (noise) / +24% | DROPPED | bench/arms3.py |
| 18 | rules-ledger brace trigger (bench only; brace already cut) | old: 3 fires, 1,203 B, 3/3 false -> proposal: 0 | FACT | rules-ledger-proposal.md |
