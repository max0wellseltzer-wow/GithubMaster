---
name: purpose-log-removal-gate
description: Applies a validate.py style gate to plans/PURPOSE_LOG.jsonl and asks which one field or entry could be removed before anything is added. Use this whenever a new log field, question or rule is proposed.
---

# purpose-log-removal-gate

1. Run `python -c "import json;rows=[json.loads(l) for l in open('plans/PURPOSE_LOG.jsonl')];print(len(rows),'rows; always null',sorted(k for k in rows[0] if all(r.get(k) is None for r in rows)))"`.
2. Run `wc -c plans/PURPOSE_LOG.jsonl` and compare with the 32768 byte cap. Run `grep -o '"question": "[^"]*"' plans/PURPOSE_LOG.jsonl | sort | uniq -c` to catch repeated questions.
3. Name the single removal, such as an always-null field, and compare it against each proposed addition.
4. Report only. Do not edit the log.

Born from: register. Lens: Taleb's via negativa. Parents: retire-a-rule, purpose-month-commit-link.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
