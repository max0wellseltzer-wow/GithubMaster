---
name: baseline-host-blind
description: Shows that the environment baseline names no host, so a package mismatch cannot tell a drifted PC from a different machine, and prints the mismatch beside the hostname. Use this whenever the baseline is checked outside the PC.
---

# baseline-host-blind

1. Run `python -I -c "import json,platform,importlib.metadata as m;r=json.loads(open('shared/env_baseline.chain.jsonl',encoding='utf-8').readline());b=r['body'];s=b.get('specs',{});v={d.metadata['Name'].lower().replace('-','_'):d.version for d in m.distributions()};k=lambda x:x.lower().replace('-','_');print('host fields in baseline:',[x for x in b if 'host' in x or 'machine' in x or 'node' in x]);print(platform.node(),platform.system(),len(s),'pinned',sum(v.get(k(x))==y for x,y in s.items()),'match',sum(k(x) not in v for x in s),'absent')"`.
2. A full match means this is the baseline's machine or its twin; the file still cannot say which.
3. Report the absent count with the hostname and propose a host field for the next baseline row. Write nothing.

Born from: birth-by-use. Lens: Klein's premortem. Parents: baseline-autopsy-count.

Status: Method judged by a living Claude (session_012R3CnbBysR87cJLVKjk7Xs (living Claude, cloud), 2026-11-05; useful 2, fascinating 1; Max spot-checks a sample). Its commands ran, status PASS. Not yet shown to help on a real task.
