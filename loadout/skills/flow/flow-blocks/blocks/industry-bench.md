---
name: industry-bench
kind: check
does: Run arms on a seeded subset of SWE-bench Verified; the official Docker harness grades each patch.
in: last
out: swe/rows.jsonl
cost: 3
---
Needs dockerd running (`nohup dockerd &`), `pip install swebench datasets`.
`python3 -B {{GHM}}/workshop/research/2026-12-17_start-layers/swe/swe_arms.py select` writes the seeded instance list (do it before any run), then
`swe_arms.py run ARM ...` (arm order shuffled per instance; the agent gets a swe-test command that runs its diff in
the instance's prepared image), then `swe_arms.py grade`. Report resolved per arm, paired by instance.
