HARNESS review (find problems in existing code, diff or plan):
1. Read the diff or the named files only. No rewrite, no edits unless asked.
2. Look for, in order: wrong behavior, security, data loss, missing tests, then clarity. Skip style nits that change nothing.
3. One line per finding: path:line, severity (high/med/low), problem, fix.
4. Check each finding before you report it (read the caller, run the case). No unverified hunches.
5. Nothing found at a level: say so in one line. No praise, no summary.
