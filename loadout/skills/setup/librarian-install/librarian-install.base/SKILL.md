---
name: librarian-install
description: Find a skill in the brain skill library and install it into this workspace's .claude/skills for the session, then take it out after. Use when a library skill fits the task but is not installed.
---

# librarian-install

```bash
L={{GHM}}/loadout/skills/setup/librarian-install/librarian_install.py
python -B $L find <words>                 # top hits from the library (exit 3: no library here; attach brain)
python -B $L add <name> --repo <repo>     # copies the skill folder (no evals); refuses [found] skills and twins
python -B $L remove-session --repo <repo> # at the end: takes out every skill it put in
```

Before `add`: read the hit's SKILL.md (the path find prints) - often reading and following it is enough and costs no
listing. Install only when the session will call it several times. A new session lists it; tell the owner.
