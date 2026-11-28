---
name: erratum-link-evidence
description: Lists the files tv-lab errata claims to have fixed and checks whether each exists and whether a count backs the claim. Use this whenever an erratum says a fix reached other files.
---

# erratum-link-evidence

1. Run `grep -oE '[A-Za-z0-9_.-]+\.(json|md|py|txt)' tv-lab/errata.md | sort | uniq -c | sort -rn | head` to list the most cited files.
2. For each name, run find . -name with it to see whether the file exists.
3. Run `grep -nE '[0-9]+ of [0-9]+' tv-lab/errata.md` and label each as shown if a count is given, claimed if not.
4. Report only. Edit nothing.

Born from: free-play. Lens: Mycorrhizal networks (contested). Parents: access-check, link-flow-exact-strings.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 1). Its commands ran, status PASS. Not yet shown to help on a real task.
