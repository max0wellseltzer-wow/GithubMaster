---
name: backoff-retry
description: Retry a callable with exponential backoff plus full or decorrelated jitter, an attempt cap and total time budget, retrying only the exception types you list, optionally behind a circuit breaker (CLOSED -> OPEN after N consecutive failures -> HALF_OPEN one trial after a cooldown). Use this whenever Max has a flaky API, feed, download, scraper or network call that times out, rate-limits (429), or fails intermittently, wants "retry with backoff", "don't hammer the server", "stop calling it when it's down", a circuit breaker, retry budget, jitter, or asks why a poller keeps failing or spamming a dead endpoint. Pairs with feed-poller-add, token-bucket, apoptosis.
---

# backoff-retry

Transient failures should be retried, but naive loops retry instantly, in lockstep, forever, and even retry bugs that will never succeed. Exponential backoff with jitter spreads retries out, a budget bounds the total wait, a whitelist of exception types keeps real bugs loud, and a circuit breaker stops calling a service that is clearly down until a cooldown has passed.

## The tool (ships with this skill)

`backoff.py` - pure stdlib, selftest 10/10:

```
from backoff import retry, CircuitBreaker
retry(fetch, url, retry_on=(TimeoutError, ConnectionError), max_attempts=5, max_time=30, jitter="full")
br = CircuitBreaker(threshold=5, cooldown=60); retry(fetch, url, retry_on=(OSError,), breaker=br)
python backoff.py --selftest   # breaker(threshold=2) stops a 10-attempt retry after 2 calls; all sleeps inside the jitter envelope
```

- Full jitter: sleep = uniform(0, min(cap, base*2^k)); decorrelated: sleep = min(cap, uniform(base, 3*prev)); `jitter="none"` for plain exponential.
- Exceptions not in `retry_on` propagate on the first call with no sleep; when attempts or `max_time` run out the last listed exception is re-raised (a sleep that would overrun the budget is never taken).
- `clock`, `sleep`, `rng` are injectable (selftest uses a fake clock and runs instantly); non-listed exceptions do not count as breaker failures.

## Uses and limits

Wrap API pulls, feed polls and downloads so a blip costs a short wait instead of a crashed run, and a dead endpoint costs one fast `CircuitOpenError` instead of minutes of timeouts. Caveat: only retry idempotent calls (a retried order placement can double-fire), and one breaker instance is not thread-safe - share it per process, not across threads, without a lock. Unlike token-bucket's `Refractory` (a fixed quiet period after an event) and apoptosis (permanently retire after sustained failure), this one keeps trying with growing gaps and recovers automatically.
