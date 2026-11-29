---
name: anchor-growth-since-seal
description: Compares every chain's entry count in the newest anchor with the file on disk and sorts chains into grown, equal and shrunk. Use this whenever an anchor is cited as proof that nothing was rewritten.
---

# anchor-growth-since-seal

1. Run `python -I -c "import json,os;a=[json.loads(l) for l in open('shared/anchors.chain.jsonl',encoding='utf-8') if l.strip()][-1];ch=a['body']['chains'];r={'grown':[],'equal':[],'shrunk':[],'absent':[]}
for c,v in ch.items():
  n=sum(1 for _ in open(c,encoding='utf-8')) if os.path.exists(c) else None
  r['absent' if n is None else 'grown' if n>v['entries'] else 'equal' if n==v['entries'] else 'shrunk'].append((c,v['entries'],n))
print(a['time_utc'][:19]);[print(k,len(v),v[:4]) for k,v in r.items()]"`.
2. Empty shrunk and absent lists mean no chain lost rows since the seal; grown chains are only unverified past the anchored head, not wrong.
3. Report any shrunk chain by name with both counts; that is the one case an anchor exists to catch. Write nothing.

Born from: birth-by-use. Lens: Lindy. Parents: anchor-count-crucible, chain-tail-link-check.

Status: Method judged by a living Claude (session_012R3CnbBysR87cJLVKjk7Xs (living Claude, cloud), 2026-11-05; useful 3, fascinating 2; Max spot-checks a sample). Its commands ran, status PASS. Not yet shown to help on a real task.
