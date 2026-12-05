# Wave 01

### 001 `ledger.run`
- asks: where is the record?
- runs: one command that appends a line to the ledger file.
- costs: 0 bytes per request, ~50 tokens per use.
- rests on: the ledger file exists.
- floor: no line is lost.
- dies if: a session answers faster without the ledger, over 10 runs.

### 002 `cache.check`
- asks: a file path.
- runs: reads the cache index and prints the hit count.
- costs: ~20 bytes per request, ~100 tokens per use.
- rests on: the cache index exists.
- floor: never reports a hit for a missing file.
- dies if: the hit count differs from a fresh scan on 5 of 10 repos.
