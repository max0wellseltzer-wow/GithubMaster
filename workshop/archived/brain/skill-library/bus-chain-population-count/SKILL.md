---
name: bus-chain-population-count
description: Treats bus.chain.jsonl rows as a population, counting broken links and distinct topics, then sets them beside the tv-core errata to see which source each claim rests on. Use this whenever the bus is cited as history.
---

# bus-chain-population-count

1. Run `python -c "import json;r=[json.loads(l) for l in open('shared/bus.chain.jsonl',encoding='utf-8')];print(len(r),sum(1 for a,b in zip(r,r[1:]) if b['prev']!=a['hash']),len({x['body']['topic'] for x in r}))"` for rows, broken links and topics.
2. Count rows per source with `grep -o '"source":"[a-z-]*"' shared/bus.chain.jsonl | sort | uniq -c`.
3. Count errata entries with `grep -c "^- " tv-core/errata.md` and match each to a bus source.
4. Report what died, survived and recombined with honest counts, and name sources absent from the errata.

Born from: evo. Lens: Territory-based knowing. Parents: bus-proof-gap-rank, bus-cord-pull-ledger.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 1). Its commands ran, status PASS. Not yet shown to help on a real task.
