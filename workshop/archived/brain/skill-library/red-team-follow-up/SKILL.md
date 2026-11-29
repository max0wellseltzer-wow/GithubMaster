---
name: red-team-follow-up
description: Checks that each finding in a red team file has a recorded fix or reply. Use this whenever tv-screener/RED_TEAM_2026-10-06.md is mentioned.
---

# red-team-follow-up

1. List findings with Grep.
2. Search git log for matching commits.
3. Mark each FIXED, OPEN or UNKNOWN with the commit.
4. Report counts.

Parents: blocker-provenance (cite what binds it) x gate-registry (proof recorded) x HONESTY

Status: Method only: not yet tested on this project.
