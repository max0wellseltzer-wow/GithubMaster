---
name: uncited-idea-list
description: Use this whenever you want to see what forgetting has already cost, by listing idea notes that no other note in brain/ideas ever cites.
---

# uncited-idea-list

1. Run `python -c "import glob,os;t={os.path.basename(f)[:-3]:open(f,encoding='utf-8').read() for f in glob.glob('brain/ideas/*.md')};print([k for k in t if not any(k in v for j,v in t.items() if j!=k)])"`.
2. Read brain/ideas/2026-10-31_what-forgetting-costs.md and say whether it appears in that list.
3. Give Max the list with each note's date. He decides what to revive. Delete nothing.

Born from: free-play. Lens: . Parents: idea-content-address, forgetting-cost-convexity.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
