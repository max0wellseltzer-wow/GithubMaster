---
name: missing-pieces-list
description: List what is missing from a result so that a green summary does not hide gaps. Use this whenever a run has covered only part of the declared scope.
---

# missing-pieces-list

1. Write the declared scope as a list of modules or cases.
2. Mark each as run, skipped or never reached.
3. Run `grep -oE '"bin": *"[^"]*"' CLAIMS.json | sort | uniq -c` to count recorded results, and compare against the scope list to find gaps.
4. Add the list to the reply under a heading of its own.

Parents: nightwatch (list the silent failure cases) x swiss-cheese (what no gate catches) x TRIAGE

Status: Method using protocol-kit's commands; not yet tested on this project.

Tested: its commands were run after repair, status EMPTY. Job not re-judged since.
