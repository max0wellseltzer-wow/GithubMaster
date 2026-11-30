---
name: unevidenced-claims-expiry
description: Lists bullet and numbered claims in the soup-evolution review with no link or MEASURED label, and dates each for quarantine. Use this whenever a research note mixes sourced numbers with the writer's own inference.
---

# unevidenced-claims-expiry

1. Run `python3 -c "import re,datetime as d;L=[l for l in open('brain/library/research-2026-11-02/soup-evolution.md',encoding='utf-8') if re.match(r'\s*(- |\d+\. )',l)];e=[l for l in L if 'http' in l or 'MEASURED' in l];print(len(L),'claims',len(e),'with evidence',len(L)-len(e),'expire on',d.date.today()+d.timedelta(30))"`.
2. Print the unevidenced lines separately from the evidenced ones.
3. Mark the numbered plan steps in the last two sections as proposals, not claims, and subtract them from the expiry count.

Born from: evidence-expiry. Parents: claim-status-labels, an-scoreboard.

Status: Read and kept by a living Claude (useful 2, fascinating 1): counts claims with no link or MEASURED label in a research note and gives them a quarantine date; proposals subtracted. Commands checked, status PASS. Not yet shown to help on a real task.
