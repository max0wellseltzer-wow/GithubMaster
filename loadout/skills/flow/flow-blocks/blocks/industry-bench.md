---
name: industry-bench
kind: check
does: Run arms on the industry boards that read the scaffold: SWE-bench Verified (official Docker grader) and Terminal-Bench 2.0 (Harbor).
in: last
out: swe/rows.jsonl, tbench_rows.jsonl
cost: 3
---
Both need dockerd running (`nohup dockerd &`) and Docker Hub pulls that are not rate-limited (429 in a shared cloud
container: run on a PC, or log Docker in). Arms are GHM preset names; bare is the agent unchanged.

SWE-bench Verified: `pip install swebench datasets`.
`python3 -B {{GHM}}/workshop/research/2026-12-17_start-layers/swe/swe_arms.py select` writes the seeded instance list
(before any run), then `swe_arms.py run ARM ...` (arm order shuffled per instance), then `swe_arms.py grade`.
Saturated at the frontier (97% on the public board, 2026-09): run it on haiku, where it still ranks.

Terminal-Bench 2.0: `pip install harbor`, `harbor download terminal-bench@2.0 -o /tmp/tb2`, ANTHROPIC_API_KEY set
(the task containers call the API themselves).
`python3 -B {{GHM}}/workshop/research/2026-12-19_crown/tbench_arms.py select` (seeded 4 easy, 8 medium, 4 hard), then
`tbench_arms.py run ARM ...`, then `tbench_arms.py rows`. Harbor's own tests grade; it records $ and tokens per task.

Report resolved per arm, paired by task. `crownGHM.py status` reads both row files.
