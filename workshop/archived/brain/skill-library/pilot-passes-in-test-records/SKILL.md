---
name: pilot-passes-in-test-records
description: Checks whether each skill named in the pilot's sample B pass line appears anywhere in tv-tests/tests.json. Use this whenever a pilot pass is cited as evidence and you need to know who actually recorded it.
---

# pilot-passes-in-test-records

1. Run `python -c "import re;n=open('brain/ideas/2026-11-01_primordial-soup/pilot/RESULT.md',encoding='utf-8').read().splitlines()[-1].split('passes: ')[-1].split(', ');t=open('tv-tests/tests.json',encoding='utf-8').read();print([(x.strip('. '),t.count(x.strip('. '))) for x in n])"`.
2. A count of 0 means only RESULT.md testifies; no test record answers for that skill.
3. A count above 0 is a lead. Read that entry in tv-tests/tests.json before calling it perceived.
4. Report names and counts only. This is research, not a market claim.

Born from: market-fire. Lens: Nyaya pramanas. Parents: numbers-pass, skill-maestro.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
