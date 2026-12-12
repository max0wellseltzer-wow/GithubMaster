---
name: swallowed-publish-scan
description: Finds except blocks under tools/ whose whole body is a print, a pass or a bare return, the places where a failed chain write or publish leaves no record. Use this whenever a record is missing and no error was seen.
---

# swallowed-publish-scan

1. Run `python -I -c "import ast,glob;[print(f,h.lineno,ast.unparse(h.body[0])[:70]) for f in sorted(glob.glob('tools/*.py')) for h in ast.walk(ast.parse(open(f,encoding='utf-8-sig').read())) if isinstance(h,ast.ExceptHandler) and len(h.body)==1 and (isinstance(h.body[0],ast.Pass) or (isinstance(h.body[0],ast.Return)) or (isinstance(h.body[0],ast.Expr) and isinstance(h.body[0].value,ast.Call) and getattr(h.body[0].value.func,'id','')=='print'))]"`.
2. An empty list means every except under tools/ does more than print, pass or return; the missing record then has another cause.
3. For each hit, say what is lost when that branch runs and whether a chain row could carry it instead. Change nothing.

Born from: birth-by-use. Lens: Stoic assent. Parents: nightly-absence-and-overlap, cache-return-moved-rename-check.

Status: Method judged by a living Claude (session_012R3CnbBysR87cJLVKjk7Xs (living Claude, cloud), 2026-11-05; useful 3, fascinating 2; Max spot-checks a sample). Its commands ran, status PASS. Not yet shown to help on a real task.
