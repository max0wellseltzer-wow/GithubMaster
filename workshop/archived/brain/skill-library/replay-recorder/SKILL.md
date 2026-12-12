---
name: replay-recorder
description: Record-and-replay cassettes for deterministic offline tests of code that calls external things - wrap an HTTP fetcher, API client, clock or random source; "record" calls the real thing and writes (fn, canonical args, result) to a hash-chained JSON-lines cassette, "replay" returns the recordings with zero real calls and raises with a field-level diff on drift (strict) or falls through (lenient), ordered or unordered matching, frozen clock + seeded RNG in the header, secrets (api_key/token/password/Authorization) redacted from args AND scrubbed from echoed results. Use this whenever Max wants to test a data harvester, poller, downloader or API adapter offline and reproducibly, freeze a real API session into a fixture, stop tests hitting the network, make time/randomness-dependent code deterministic, or check a refactor still makes the same outbound calls. Pairs with api-probe, harvest-ceilings, backoff-retry, token-bucket, content-store and write-ahead-log.
---

# replay-recorder

Tests that hit live APIs are slow, flaky, rate-limited and not reproducible. Record one real session once, then replay it forever: the code under test runs unchanged, but every outside call is answered from a cassette file, and any change in what the code asks for is reported as drift instead of silently passing.

## The tool (ships with this skill)

`replay.py` - pure stdlib, selftest 11/11:

```
from replay import Cassette, CassetteDrift, UnrecordedCall, ReplayedError
with Cassette("tests/cassettes/harvest.jsonl", mode="auto",       # record if missing, else replay
              strict=True, ordered=True, clock_step=1.0) as cas:
    fetch = cas.wrap(http_get, name="http.get")       # or @cas.wrap
    run_harvester(fetch=fetch, now=cas.clock, rng=cas.rng)
    cas.assert_exhausted()                             # every recording was used
python replay.py --selftest
python replay.py --show tests/cassettes/harvest.jsonl  # verify hash chain + per-fn counts
```

- `mode`: `record`, `replay` or `auto`. `strict=False` lets unmatched calls through to the real function and counts them in `cas.passthrough` without recording them. `ordered=False` lets a call match any unused recording.
- Args are bound to parameter names and canonicalized. A drift error shows a diff like `args.url: recorded="../a" call="../c"`. `self`/`cls` are ignored, so methods can be wrapped.
- A result must survive a JSON round trip unchanged. Objects, tuples, sets, NaN and int dict keys raise `RecordError` at record time, and nothing gets written.
- Real exceptions are recorded and replayed as `ReplayedError(etype, msg)`.
- Every line carries a sha256 chain, so an edited, truncated, deleted or swapped line raises `TamperedCassette` on load.
- `cas.clock` is a `FrozenClock(start, step)` taken from the header, and `cas.rng` is `random.Random` seeded from the header. Alternatively, wrap the real `time.time` to replay the exact times that were read.
- Names matching api_key / token / secret / password / authorization / cookie / credential / session_id / signature are stored as `<redacted>`, including inside nested dicts such as headers and params. Their values are also scrubbed from recorded results and error messages.

## Uses and limits

Use it for data harvesters, pollers and API adapters: record against the real endpoint once (respecting its terms and `harvest-ceilings`), commit the cassette, and replay it in CI. Limits:
- A cassette is a snapshot. It cannot tell you that the live API has since changed, so re-record deliberately and pair it with `api-probe`.
- Results must be JSON-shaped. Wrap at a layer that returns parsed data, not at a raw socket or a response object.
- Redaction is name-based plus exact-value scrubbing. A secret passed under an innocuous name, such as a positional `"k"` or a key embedded inside a URL string, is NOT detected, so check the raw cassette before committing it.
- Scrubbing means a replayed result can differ from the live one wherever a secret was echoed.
- Matching is exact on canonical args, so floats must be bit-identical and timestamps inside args will drift. Freeze them with `cas.clock`.
- Not thread-safe, and ordered mode assumes a deterministic call order.
