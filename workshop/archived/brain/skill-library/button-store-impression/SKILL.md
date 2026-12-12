---
name: button-store-impression
description: Lists exactly what brain/_me/mods/max-buttons/store.json contains and says whether the memory-tool lint applies. Use this whenever someone proposes a read-first, progress-write check on a file that may not be a session record.
---

# button-store-impression

1. Run `grep -o '"[a-zA-Z_]*":' brain/_me/mods/max-buttons/store.json | sort | uniq -c` to get the bare impression, which is the key names and counts.
2. Judge separately. A read-then-write lint needs session start and end events. If no key holds one, write "analogy only here".
3. List each claim you would add beyond the keys, and mark it unproven.
4. Report only. Do not edit the store.

Born from: mechanism. Lens: Stoic assent. Parents: diff-patch, tests-json-registrar.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
