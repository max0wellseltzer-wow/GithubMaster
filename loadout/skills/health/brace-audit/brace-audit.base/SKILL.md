---
name: brace-audit
description: "Audits Deck braces: which never acted, which earned saves, keep or turn off each, with Max's yes. Use when asked 'audit the braces', 'which braces are useless' or about deck lace uptake."
---

# brace-audit

```bash
deck lace uptake --days 30          # "never used: N braces that are on (...)"
deck lace                           # each brace: ON/OFF, acts, saved, what it does
```

For each brace that is on: KEEP if it acted or saved, or guards a rare risk (secrets, egress, injection: keep these
even at 0 acts); else PROPOSE OFF. Print a table `brace | acts | saved | verdict | why`.
Turning one off is `deck lace off NAME`: only after Max says yes, one per name, then re-run `deck lace uptake`.
If the window holds 0 sessions, say "too little evidence" and change nothing.
