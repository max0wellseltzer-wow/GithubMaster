---
name: archive-conditions-ended
description: Use this whenever you want to know which skills in skills-archive can no longer arise because a file or command they need is gone, with a dated closing line proposed for each, never deleted.
---

# archive-conditions-ended

1. List entries with Get-ChildItem skills-archive and read README.md for why each was archived.
2. In each skill, collect the paths and commands its steps name using Select-String.
3. Check each with Test-Path. A missing condition means the skill cannot arise now.
4. Propose a line such as "invalid_at 2026-11-01 because path missing" in chat. The dated closing fits only here. Contradiction detection between skills is not claimed.

Born from: mechanism. Lens: Dependent origination. Parents: skill-maestro, archive-never-delete-check.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 2). Not yet run on real work.
