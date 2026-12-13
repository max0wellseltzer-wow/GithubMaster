# Wave 03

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

### 003 `digest.week`
- asks: a week number.
- runs: writes the weekly digest of the ledger to a file.
- costs: ~40 bytes per request, ~300 tokens per use.
- rests on: the ledger has at least one line per day.
- floor: every day of the week appears once.
- dies if: the digest lists fewer than 7 days on 3 of 5 test weeks.
