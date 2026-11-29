"""Work out a feed poller's pace from the server's own hints, the way the feed-poller-add recipe requires.

Recipe steps 2, 4 and 8: Cache-Control / Expires / ETag decide the polling pace; the Source's min_interval is a
FLOOR and the server's max-age wins when larger; deprecation headers go into the source's note. `next_delay`
returns the seconds to wait before the next poll: the largest of min_interval, Cache-Control max-age (less the
Age header), the Expires date (relative to the response Date), and Retry-After (seconds or an HTTP date) on a
429/503; no-store / no-cache never shorten the floor. `conditional_headers` turns ETag / Last-Modified into
If-None-Match / If-Modified-Since for the next request (a 304 costs almost nothing). `deprecation_note` builds
the note text from Deprecation, Sunset and a `Link: <...>; rel="successor-version"`. Pure functions on a header
dict (case-insensitive); in-repo `screener/feeds/pollers.py` remains the place a Source is registered.

Usage:
    from poll_pace import next_delay, conditional_headers, deprecation_note
    wait_s, why = next_delay(resp_headers, min_interval=300, status=200)
    req_headers.update(conditional_headers(resp_headers))
    note = deprecation_note(resp_headers)       # "" when the feed is not deprecated
    python poll_pace.py --selftest
"""
import email.utils
import re
import sys


def _h(headers):
    return {k.lower(): v for k, v in (headers or {}).items()}


def _http_date(value):
    try:
        d = email.utils.parsedate_to_datetime(value)
        return d.timestamp() if d is not None else None
    except (TypeError, ValueError, IndexError):
        return None


def parse_cache_control(value):
    out = {}
    for part in (value or "").split(","):
        part = part.strip()
        if not part:
            continue
        k, _, v = part.partition("=")
        out[k.strip().lower()] = v.strip().strip('"') if v else True
    return out


def next_delay(headers, min_interval, status=200, now=None):
    """(seconds_to_wait, reason). min_interval is a floor; server hints can only lengthen it."""
    h = _h(headers)
    candidates = [(float(min_interval), "min_interval floor")]
    cc = parse_cache_control(h.get("cache-control"))
    if "max-age" in cc and not cc.get("no-store"):
        try:
            age = float(h.get("age", 0) or 0)
            candidates.append((max(0.0, float(cc["max-age"]) - age), "Cache-Control max-age"))
        except ValueError:
            pass
    elif "expires" in h and not cc.get("no-store") and not cc.get("no-cache"):
        exp = _http_date(h["expires"])
        base = _http_date(h["date"]) if "date" in h else now
        if exp is not None and base is not None:
            candidates.append((max(0.0, exp - base), "Expires"))
    if status in (429, 503) and "retry-after" in h:
        ra = h["retry-after"].strip()
        if re.fullmatch(r"\d+", ra):
            candidates.append((float(ra), "Retry-After seconds"))
        else:
            t = _http_date(ra)
            base = _http_date(h["date"]) if "date" in h else now
            if t is not None and base is not None:
                candidates.append((max(0.0, t - base), "Retry-After date"))
    wait, why = max(candidates, key=lambda c: c[0])
    return wait, why


def conditional_headers(headers):
    h = _h(headers)
    out = {}
    if h.get("etag"):
        out["If-None-Match"] = h["etag"]
    if h.get("last-modified"):
        out["If-Modified-Since"] = h["last-modified"]
    return out


def deprecation_note(headers):
    h = _h(headers)
    bits = []
    if "deprecation" in h:
        bits.append("DEPRECATED (Deprecation: %s)" % h["deprecation"])
    if "sunset" in h:
        bits.append("sunset %s" % h["sunset"])
    m = re.search(r"<([^>]+)>\s*;\s*rel=\"?successor-version\"?", h.get("link", ""))
    if m:
        bits.append("successor %s" % m.group(1))
    return "; ".join(bits)


def _selftest():
    ok = True

    def check(cond, desc):
        nonlocal ok
        print(("PASS " if cond else "FAIL ") + desc)
        ok = ok and bool(cond)

    check(next_delay({"Cache-Control": "public, max-age=900"}, 300) == (900.0, "Cache-Control max-age"),
          "server max-age larger than the floor wins")
    check(next_delay({"Cache-Control": "max-age=60"}, 300) == (300.0, "min_interval floor"),
          "a smaller max-age can NOT shorten the floor")
    check(next_delay({"cache-control": "max-age=900", "Age": "850"}, 10)[0] == 50.0, "Age header is subtracted from max-age")
    check(next_delay({"Cache-Control": "no-store, max-age=900"}, 120)[0] == 120.0, "no-store ignores max-age and keeps the floor")
    exp = {"Date": "Wed, 14 Oct 2026 12:00:00 GMT", "Expires": "Wed, 14 Oct 2026 13:00:00 GMT"}
    check(next_delay(exp, 60) == (3600.0, "Expires"), "Expires measured against the response Date")
    check(next_delay({"Retry-After": "120"}, 30, status=429) == (120.0, "Retry-After seconds")
          and next_delay({"Retry-After": "120"}, 30, status=200)[0] == 30.0, "Retry-After honoured on 429 only")
    check(next_delay({"Date": "Wed, 14 Oct 2026 12:00:00 GMT", "Retry-After": "Wed, 14 Oct 2026 12:10:00 GMT"}, 5, status=503)[0] == 600.0,
          "Retry-After as an HTTP date")
    check(next_delay({"Cache-Control": "max-age=abc"}, 45)[0] == 45.0 and next_delay({"Expires": "0"}, 45)[0] == 45.0,
          "garbage hints fall back to the floor instead of crashing")
    check(conditional_headers({"ETag": 'W/"abc"', "Last-Modified": "Tue, 13 Oct 2026 00:00:00 GMT"}) ==
          {"If-None-Match": 'W/"abc"', "If-Modified-Since": "Tue, 13 Oct 2026 00:00:00 GMT"}, "ETag/Last-Modified become conditional request headers")
    dep = {"Deprecation": "true", "Link": '<https://api.frankfurter.dev/v2>; rel="successor-version"'}
    check(deprecation_note(dep) == "DEPRECATED (Deprecation: true); successor https://api.frankfurter.dev/v2"
          and deprecation_note({"Content-Type": "x"}) == "", "deprecation + successor link captured; clean feed gives empty note")
    return ok


def main(argv):
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
