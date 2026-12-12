---
name: baseline-autopsy-count
description: Use this whenever the vague claim that this environment still matches shared/env_baseline.chain.jsonl needs an observable test with counts, and the failed theory should be recorded with what survived.
---

# baseline-autopsy-count

1. State the dead-or-alive theory in one line. The installed packages equal the pinned specs.
2. Run `python -I -c "import json,importlib.metadata as m;s=json.load(open('shared/env_baseline.chain.jsonl'))['body']['specs'];v={d.metadata['Name'].lower().replace('-','_'):d.version for d in m.distributions()};print(len(s),'pinned;',sum(v.get(k.lower())==x for k,x in s.items()),'match;',sum(k.lower() not in v for k in s),'absent')"`.
3. Print a MARK line giving survivors (matches) and casualties (differing plus absent). Do not write it to any file.

Born from: operation. Lens: Turing's replacement. Parents: chain-query, unreleased-claim-test.

Status: Method judged by two blind Sonnet judges (useful 3, 3; fascinating 1, 2). Its commands ran, status PASS. Not yet shown to help on a real task.

Run 2026-11-05 on the cloud container, not the PC: 78 pinned, 23 match, 44 absent; says nothing about the PC (HARVEST_2026-11-05.md).
