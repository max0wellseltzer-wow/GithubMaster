---
name: harvest-ceilings
description: Pull data from an external JSON HTTP API robustly - decode Windows subprocess curl output as UTF-8 (the cp1252 default corrupts it), measure the real limit cap instead of trusting the number you asked for, switch from offset to keyset/cursor pagination past the offset ceiling, and guard the one call that returns an error dict instead of a list. Use whenever harvesting from a REST/JSON endpoint (prediction markets, feeds, any paginated API), and whenever a harvest returns too few rows, errors past a certain page, or yields None or garbage on this PC. Pairs with measure-first, feed-poller-add, data-hygiene.
---

# harvest-ceilings

Every paginated API lies a little about its own limits. These four traps each cost real time here; check them before trusting a harvest's row count.

## 1. Windows subprocess curl: decode UTF-8 explicitly

Running `curl` via `subprocess` on this PC, decode stdout as UTF-8 **explicitly** - `subprocess.run(..., encoding="utf-8", errors="replace")`. The Windows cp1252 default silently corrupts non-ASCII bytes or returns `None`, and your JSON parser then gets empty or garbage input. This is the FIRST thing to check when a curl-fed harvest comes back empty or malformed.

## 2. `limit` silently CAPS

The `limit` you pass is often not the limit you get - the server caps it (e.g. a gamma endpoint caps at 100 even when you ask for 500). Do not trust the number; measure the real max once, then page at that real cap. A short last page is normal; a short EVERY page means you hit the cap.

## 3. `offset` has a CEILING - switch to keyset

Deep `offset` paging often has a ceiling (e.g. ~2000) beyond which the API errors instead of returning rows. For reads deeper than that, switch to **keyset / cursor** pagination: page by the last-seen id or timestamp, not by a growing offset. Record the real ceiling you found in a comment so the next harvest starts keyset from the start.

## 4. Guard the SHAPE - it may return an error dict

An endpoint that returns a list of rows on success may return a **non-list error dict** past a ceiling, on a bad param, or when rate-limited. Guard before you iterate:

```python
if not isinstance(batch, list):
    break   # or: log the error dict and stop; never iterate it as rows
```

Without the guard you either crash or silently ingest `{"error": ...}` as data.

## The tool (ships with this skill)

`http_json.py` (in this skill's folder) implements all four guards, pure stdlib, with a no-network selftest:

```
from http_json import curl_json, paginate, real_limit_cap
rows = paginate(lambda p: curl_json(url, params=p), limit=100, offset_ceiling=2000, keyset_of=lambda r: r["id"])
python http_json.py --selftest      # 6/6 against a fake API that caps limit, errors past the offset ceiling
```

`curl_json` does the explicit UTF-8 decode; `paginate` learns the server's REAL page cap from the first batch (never trusts the requested `limit`), stops at a genuinely short page, switches to keyset past the offset ceiling, and shape-guards every response. `real_limit_cap` discovers the cap.

## Proof (this workspace, 2026-10-13)

Polymarket gamma (`gamma-api.polymarket.com/markets`): `limit` capped at 100, `offset` ceiling ~2000 returned an error dict, so deeper reads went keyset; a `not isinstance(batch, list)` guard stopped the error-dict ingest; curl stdout was decoded UTF-8 to end the cp1252 `None`. See `experiments/prediction_market_calibration.py` (`_get`, `harvest_markets`).
