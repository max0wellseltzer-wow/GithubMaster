# Cloud benchmark brief (Max approved moving heavy work to the cloud, 2026-10-31)
Run a model-cost benchmark on real bug-fix tasks. No submodules needed. Work in brain/library/lean-study/.
1. `mkdir -p brain/library/texts/lean-study && tar xzf brain/library/lean-study/real_trees.tgz -C brain/library/texts/lean-study` (texts is gitignored; never commit it).
2. Install pytest, psutil and what the trees import. Check `claude -p "say ok" --model haiku --output-format json` works. If not, write that in evidence/cloud_bench.md, push, and stop.
3. Prove verifiers with pipeline/oracle_real.py (see real_trees/ORACLE.md): FAIL on parent, PASS with real source. Exclude and record any task that does not reproduce on this OS.
4. From pipeline/: `BENCH_SET=real python -B bench.py /tmp/bench_r ../evidence/bench_real_cloud.jsonl 3 sonnet-medium opus-medium sonnet-low haiku-high sonnet-high opus-high`. Rows with `error` are stuck runs, not failures.
5. After each config, commit that log by name and push to branch `lean-bench-cloud`. Never main, no force-push, no `git add -A`.
6. Write evidence/cloud_bench.md: per config pass rate, mean list dollars, mean seconds; per-task table; spread between trials; exclusions. n=3 is small; say so. Recommend nothing beyond the numbers. Post no secrets; do not publish the trees.
