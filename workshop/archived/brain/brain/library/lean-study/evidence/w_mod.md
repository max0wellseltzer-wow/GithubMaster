# w_mod (2026-11-01)

Job 1, brain/copy_handoff.ps1: after the window is found, counts interactive claude.exe (Win32_Process, skips -p/--print/stream-json).
More than 1: types nothing, message box (existing $fail) says click the right tab, /clear, send "Read and continue from <path>".
One: unchanged. Seam: env HANDOFF_CLAUDE_COUNT. -DryRun prints "DRYRUN DECISION: ...".
Evidence: HANDOFF_CLAUDE_COUNT=3 -DryRun -> "type nothing; would tell Max to click the right tab..."; =1 -> "would type into the front terminal" then DRYRUN OK. Not run for real.

Job 2, tools.tsx: not changed. COLD_USD_PER_M is already gone (grep: no match) and line 1231 already labels both prices
("about $X on Sonnet or $Y on Opus", 4 and 8 per million). Backup .bak-2026-10-31-item44 named by the coordinator was NOT found under the mod folder.
No test run (no change).

Job 3, skill-library/skill-shelf/shelf.py find: two causes. (a) it searched only installed skills, not skill-library/; (b) a quoted phrase was
one word. Fixed both; "land a change" now returns land-a-change (3rd; ranking is by first-word match, so diff-patch and card-build-receipt rank above it).
Not committed.
