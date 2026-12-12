"""http_json - robust reads from a paginated JSON HTTP API (backs the harvest-ceilings skill).

Pure stdlib. The network read goes through curl with an EXPLICIT UTF-8 decode (the Windows cp1252 default
corrupts non-ASCII / yields None), and the paginator handles the two ceilings that silently truncate a
harvest: a `limit` that caps below what you asked, and an `offset` that errors past a ceiling (switch to
keyset). Every page is shape-guarded so an error dict returned instead of a list stops the harvest instead
of crashing or being ingested as rows.

    from http_json import curl_json, paginate, real_limit_cap
    rows = paginate(lambda p: curl_json(url, params=p), limit=100, offset_ceiling=2000,
                    keyset_of=lambda r: r["id"])
    python http_json.py --selftest      # fake in-process API; checks can fail; no network
"""
from __future__ import annotations

import json
import subprocess
import urllib.parse


def curl_json(url: str, params: dict | None = None, timeout: int = 20, headers: dict | None = None):
    """GET url (+ params) via curl and parse JSON. Decodes stdout as UTF-8 explicitly - the cp1252 default
    on Windows corrupts bytes or returns None, which then looks like an empty/broken response to the parser.
    Returns the parsed object (list OR dict); callers must shape-guard (see paginate)."""
    if params:
        url = url + ("&" if "?" in url else "?") + urllib.parse.urlencode(params)
    cmd = ["curl", "-s", "-m", str(timeout)]
    for k, v in (headers or {}).items():
        cmd += ["-H", f"{k}: {v}"]
    cmd.append(url)
    out = subprocess.run(cmd, capture_output=True, timeout=timeout + 5,
                         encoding="utf-8", errors="replace").stdout  # <-- explicit UTF-8
    if not out:
        return None
    return json.loads(out)


def real_limit_cap(fetch, ask: int = 500) -> int:
    """Ask for `ask` rows and see how many actually come back - the server's real per-page cap, which is
    often far below what you requested. Returns the observed cap (len of the batch), or `ask` if uncapped."""
    batch = fetch({"limit": ask, "offset": 0})
    n = len(batch) if isinstance(batch, list) else 0
    return min(n, ask) if n else ask


def paginate(fetch, *, limit: int = 100, offset_ceiling: int = 2000,
             keyset_of=None, max_rows: int | None = None) -> list:
    """Page `fetch` to exhaustion, robustly.

    fetch(params: dict) -> list on success, or a non-list (error dict / None) which STOPS paging.
    Offset phase: page by offset until a short page (true end), a non-list (guard), or the offset ceiling.
    Keyset phase: if `keyset_of` is given and the ceiling was hit, continue by last-seen key past the ceiling.
    Returns the accumulated rows (capped at `max_rows` if set)."""
    rows: list = []
    offset = 0
    page_size = None          # the server's REAL cap, learned from the first batch (not the requested limit)
    hit_ceiling = False
    while True:
        if offset >= offset_ceiling:
            hit_ceiling = True
            break
        batch = fetch({"limit": limit, "offset": offset})
        if not isinstance(batch, list) or not batch:   # error dict, None, or empty -> stop
            return rows[:max_rows] if max_rows else rows
        rows += batch
        if page_size is None:
            page_size = len(batch)                      # <-- learn the effective cap; do NOT trust `limit`
        if max_rows and len(rows) >= max_rows:
            return rows[:max_rows]
        if len(batch) < page_size:                      # genuine last page (short vs the real cap)
            return rows
        offset += len(batch)
    # deeper than the offset ceiling: switch to keyset / cursor paging
    if hit_ceiling and keyset_of and rows:
        ps = page_size or limit
        after = keyset_of(rows[-1])
        while True:
            batch = fetch({"limit": limit, "after": after})
            if not isinstance(batch, list) or not batch:
                break
            rows += batch
            if max_rows and len(rows) >= max_rows:
                return rows[:max_rows]
            if len(batch) < ps:
                break
            after = keyset_of(rows[-1])
    return rows[:max_rows] if max_rows else rows


def _selftest() -> bool:
    ok = {}
    # A fake API over 2500 rows: limit silently caps at 100; offset>=2000 returns an ERROR DICT (ceiling);
    # keyset via ?after=<id> works past the ceiling.
    DATA = [{"id": i, "v": f"row-{i}"} for i in range(2500)]
    CAP = 100
    calls = {"n": 0}

    def fake(params):
        calls["n"] += 1
        lim = min(params.get("limit", CAP), CAP)       # server caps the limit
        if "after" in params:                           # keyset branch
            start = params["after"] + 1
            return DATA[start:start + lim]
        off = params.get("offset", 0)
        if off >= 2000:                                 # offset ceiling -> error dict, not a list
            return {"error": "offset too large"}
        return DATA[off:off + lim]

    ok["real_limit_cap finds the server cap (100, not 500)"] = (real_limit_cap(fake, ask=500) == CAP)

    # Without keyset: paging stops at the offset ceiling (~2000) and does NOT crash on the error dict.
    rows_no_keyset = paginate(fake, limit=500, offset_ceiling=2000)   # limit will be capped to 100
    ok["no-keyset harvest stops at the offset ceiling (truncated, no crash)"] = (
        len(rows_no_keyset) == 2000 and rows_no_keyset[0]["id"] == 0 and rows_no_keyset[-1]["id"] == 1999)

    # With keyset: harvest reaches ALL rows, in order, no duplicates.
    rows_all = paginate(fake, limit=100, offset_ceiling=2000, keyset_of=lambda r: r["id"])
    ids = [r["id"] for r in rows_all]
    ok["keyset harvest reaches ALL 2500 rows"] = (len(rows_all) == 2500)
    ok["rows are in order with no duplicates"] = (ids == list(range(2500)))

    # Shape guard: a fetch that returns an error dict on the FIRST call yields [] (not an exception).
    ok["non-list first response -> [] (guarded, no throw)"] = (
        paginate(lambda p: {"error": "boom"}, limit=100) == [])

    # max_rows is honoured.
    ok["max_rows caps the harvest"] = (len(paginate(fake, limit=100, keyset_of=lambda r: r["id"],
                                                     max_rows=250)) == 250)
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


if __name__ == "__main__":
    import sys
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(0 if _selftest() else 1)
    print(__doc__)
