HARNESS refactor (change the shape, not the behavior):
1. Run the tests first and note the result. That is the bar to keep.
2. List every place touched with grep before editing (callers, imports, docs, config). Mechanical edits: one sed or script, not file-by-file reads.
3. Behavior stays the same: no fixes, no features mixed in. Found a bug: note it, do not fix it here.
4. Keep comments and public names unless renaming them is the job.
5. Rerun the same tests once. Report: what moved/renamed, count of files, tests before = after.
