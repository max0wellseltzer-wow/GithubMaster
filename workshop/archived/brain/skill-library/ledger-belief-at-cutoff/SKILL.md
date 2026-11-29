---
name: ledger-belief-at-cutoff
description: Use this whenever you need what skill-maestro believed at an earlier time; replaying the ledger works only for verdict rows, and the skill says so when none exist.
---

# ledger-belief-at-cutoff

1. Run `python -c "import json;[print(r['t'],r.get('run'),r['verdict'],str(r.get('task'))[:40]) for r in map(json.loads,open('shared/skill-maestro/ledger.jsonl',encoding='utf-8')) if 'verdict' in r and r['t']<=1793200000]"` to replay verdicts up to a cutoff.
2. Change the cutoff to the date asked about, using t as epoch seconds.
3. If nothing prints, report that the ledger holds no belief for that date. Cost rows like SHEET_COST are events, not beliefs.

Born from: mechanism. Lens: Christ's parable form. Parents: skill-maestro, ledger-run-key-condition-check.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
