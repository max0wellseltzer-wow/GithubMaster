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
| 12 | rtk_guard reads a switchboard's PreToolUse slots; the doctor's other checks (broken path, no limit, dead hook, RTK off) read slots as hooks too | start text "RTK IS OFF" 111 B -> 0, and the rtk installer no longer re-runs at every start | KEPT | rtk_guard.py boarded, loadout/doctorGHM.py through_board |
| 10 | fixtests.py and recall_probe.py: a 5-minute prompt cache where none is set (they ran on the 1-hour default) | one cold haiku call, 3.5k input: $0.000573 at 1 hour -> $0.000361 at 5 minutes (-37%) | KEPT | run.fixtests/fixtests.py short_cache, compact.probe/recall_probe.py run_env |
| 11 | A same-prefix call inside the TTL reads the cache another call wrote; row 2's "never reads it" holds only for a prefix nobody repeats | no cache $0.000348, cold 5m $0.000361 (+3%), warm repeat $0.000037 (-89%) | FACT (corrects the older note) | memory/facts 2026-12-18_1141 |
| 13 | doctorGHM catch-up never fires from a linked worktree; cloudGHM leaves a working graphify alone | verify of a master worktree: `uv tool install --force` ran mid-run, graphify could not start, gate 1 of 7 failed -> selftests green; a setup re-run no longer reinstalls under the live graph server | KEPT | loadout/doctorGHM.py catch_up, loadout/cloudGHM.py graphify_ready |
| 14 | `leanp --oneshot` on a modify-existing-file task (bench/task2) | 17/17 x3 both arms; $0.0019 = $0.0019: no saving there | FACT | bench/task2/run2.sh |
| 15 | Fresh bursts on long jobs (4/8/12 msgs) | +8% / +36% / +23% vs one live session; no crossover | DROPPED | bench/longjob/RESULTS.txt |
| 16 | Cache warming before 4 parallel leanp runs | $0.00079 -> $0.00099 (+25%): cold runs already share the cache | DROPPED | bench/warm.py |
| 17 | hookkit.ask keeps its 5-min cache | lone call -20% without cache, but a repeat call -80% with it | FACT | (audit) |
| 18 | subagent_start: readyGHM fault line goes to the main session only | knowing subagent start 1,409 -> 1,183 B (-16%) | KEPT | subagent_start.py (both copies) |
| 19 | trim_pointer threshold replay | lower LIMIT saves 21-52% but cuts real error lines; needs raw outputs | FACT | bench/trim_replay.py |
| 20 | trim.same installed as switchboard slots | 213 real Bash results: 215,719 -> 192,033 B (-11%) | KEPT | .claude/hooks/trim_same.py, switchboard.json |
| 21 | max-turns cap / output cap / Bash,Edit-only tools on short edit bursts | +0% / -1.5% (noise) / +24% | DROPPED | bench/arms3.py |
| 22 | rules-ledger brace trigger (bench only; brace already cut) | old: 3 fires, 1,203 B, 3/3 false -> proposal: 0 | FACT | rules-ledger-proposal.md |
| 23 | `leanp --oneshot` on a second, different task (modify an existing file, tally.py, 14 hidden checks) | $0.0011 live (3 runs: .0014/.0011/.0008) -> $0.0005 oneshot (3 runs), 14/14 on all 6; the saving holds off dur.py (-55%) | KEPT (claim widened) | bench/mk3.py, hidden3.py, run3.sh |
| 24 | trim_pointer LIMIT (6,000 B) vs real Bash output | this session's 34 Bash results (47 kB): none over 6,000 (max 3,916); a 3,000 limit would cut 8 results / 28 kB, but it is one session, so no change | NO CHANGE (needs more transcripts) | trim_pointer.py |
