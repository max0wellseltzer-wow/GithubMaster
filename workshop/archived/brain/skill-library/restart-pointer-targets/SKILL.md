---
name: restart-pointer-targets
description: Check that every file named inside plans/RESTART_2026-10-29_v8.md exists. Use this whenever a new session is about to rely on it.
---

# restart-pointer-targets

1. Extract path-like tokens from plans/RESTART_2026-10-29_v8.md.
2. Test each with ls.
3. Print missing ones, and for those run git log --diff-filter=D -1 to tell deleted from renamed.

Parents: access-check (can this session reach it) x doc-truth (claims match files) x S4 cheap decider first

Status: passed a job gate read by one Sonnet judge (useful 2, fascinating 0). Not yet run or tested on this project.
