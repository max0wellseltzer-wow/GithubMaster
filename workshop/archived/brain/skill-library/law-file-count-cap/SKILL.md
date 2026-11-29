---
name: law-file-count-cap
description: Counts how many files act as law for a mission and offers the cut when there are more than three. Use this whenever a start-of-session ritual or a new skill wants to pull in another rules file.
---

# law-file-count-cap

1. Open skill-library/autotrade-start/SKILL.md and list every file it tells a session to read.
2. Mark each as law, method or project state. Run pk.py loadout on the law ones.
3. If the law count is above three, rank by which one the mission fails without and propose the cut as a list.
4. Send the cut to Max as a question. Do not edit any rules file.

Parents: autotrade-start (the start-of-session read list) x plan-closure (every pointer must resolve) x LOADOUT

Status: Method using protocol-kit's commands; not yet tested on this project.
