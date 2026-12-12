---
name: repair-dates-in-components
description: Use this whenever CLAUDE_COMPONENTS.md is cited as the record of what was repaired. It lists each fix line and flags the ones carrying no date of their own.
---

# repair-dates-in-components

1. Run `grep -n -i -E 'fixed|was split|new 2026|none existed|delete them' CLAUDE_COMPONENTS.md | awk '{print ($0 ~ /2026-/ ? "DATED" : "UNDATED"), substr($0,1,60)}'`.
2. Quote each UNDATED line and say what was broken, when, and why, or write "not stated".
3. Count the not-stated ones against the total and report the ratio. Edit nothing.

Born from: visible-repair. Parents: memory-index-latest-date, date-duration-claims.

Status: Read and kept by a living Claude (useful 2, fascinating 1): dated versus undated fix lines in the components record; rerunnable as the file changes. Commands checked, status PASS. Not yet shown to help on a real task.
