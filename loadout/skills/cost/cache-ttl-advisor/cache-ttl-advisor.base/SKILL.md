---
name: cache-ttl-advisor
description: Compares the 5-minute and 1-hour prompt cache on recent sessions and says which cost less. Use when choosing cache length, cache writes look expensive, or asked 'which cache time should I use'.
---

# Cache TTL advisor

A 5-minute cache is cheaper to write but expires sooner; a 1-hour cache costs more to write and survives longer
pauses. This replays the newest sessions with both and says which would have cost less. It reads only.

## Steps

1. Run the replay on the newest 20 transcripts on this PC:
   ```bash
   python3 -B {{GHM}}/workshop/bench/benchGHM.py --ttl 20
   ```
2. Read which cache length would have cost less over these sessions, and by how much.
3. Note the pauses that decided it. A short session with long pauses favours the 1-hour cache; a session of quick
   turns favours the 5-minute one.
4. If the owner wants the answer applied, setting the cache length is a settings change in the environment. Ask
   first. The setting is `CLAUDE_CODE_PROMPT_CACHE_TTL`, with `5m` or `1h`.

## Report

```
SESSIONS: <n> newest transcripts replayed
5m:       <dollars or tokens> (about)
1h:       <dollars or tokens> (about)
cheaper:  <5m | 1h>, by <percent>
pauses:   <the gap pattern that decided it>
```

## Rules

- The replay is of this PC's own sessions. Say so when you give the answer for another repo.
- The setting is never changed here. The owner decides.

## When

Compare the 5-minute and the 1-hour prompt cache on this PC's recent sessions, using the gaps between their turns, and say which one would have cost less. Use when choosing the prompt cache length, when cache writes look expensive, or when asked which cache time to use.
