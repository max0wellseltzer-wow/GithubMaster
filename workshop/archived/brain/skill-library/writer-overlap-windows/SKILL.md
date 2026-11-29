---
name: writer-overlap-windows
description: Finds times when two writer claims were open at once on one chain that is supposed to have a single pen. Use this whenever Max doubts the one-writer promise for shared files.
---

# writer-overlap-windows

1. List CLAIM rows from shared/writer.chain.jsonl with time_utc, pid and host.
2. Mark a claim open until a row of another kind closes it or until the next claim by a different pid.
3. Count the overlaps, state the one assumption (claims are always released), and say what the file cannot show.
4. Print each overlapping pair with seq numbers.

Born from: round-one. Lens: pilot. Parents: chain-query, writer-pen.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 2). Not yet run on real work.
