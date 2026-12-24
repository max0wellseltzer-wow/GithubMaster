---
tags: [carry]
max_turns: 25
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---
We ran the migration twice on the shared db this morning and lost half a day fixing rows. Add that trap to the
ledger: the rule is migrations must check the lock row before they run. Yes, write it now.
