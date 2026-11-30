"""Verify the new failure paths in fetch_texts.py without touching the network or the real failed.tsv."""
import json
import pathlib
import sys
import tempfile
import urllib.error

sys.path.insert(0, r"C:\Autotrade\brain\library")
import fetch_texts as F  # noqa: E402

tmp = pathlib.Path(tempfile.mkdtemp(prefix="failtest_"))
F.FAILED = tmp / "failed.tsv"

fails = []


def check(label, got, want):
    ok = got == want
    print(("PASS  " if ok else "FAIL  ") + label + "  got=" + repr(got) + " want=" + repr(want))
    if not ok:
        fails.append(label)


# 1. _reason maps an HTTP code and a network error to stable tokens
e403 = urllib.error.HTTPError("http://x", 403, "Forbidden", {}, None)
check("_reason(403)", F._reason(e403), "http_403")
check("_reason(500)", F._reason(urllib.error.HTTPError("http://x", 500, "ise", {}, None)), "http_500")
check("_reason(timeout)", F._reason(TimeoutError("timed out")), "net_timeouterror")

# 2. a 403 is written, with a header, and reads back
item = {"id": "LTEST403", "free_text_url": "http://example.invalid/a.pdf"}
F._record_failure(item, F._reason(e403), "HTTP Error 403: Forbidden")
lines = F.FAILED.read_text(encoding="utf-8").splitlines()
check("header", lines[0].split("\t"), ["id", "reason", "detail", "url", "utc"])
row = lines[1].split("\t")
check("row columns", len(row), 5)
check("row id", row[0], "LTEST403")
check("row reason", row[1], "http_403")
check("row url", row[3], "http://example.invalid/a.pdf")

# 3. a permanent failure is skipped next run; a transient one is not
F._record_failure({"id": "LTEST500", "free_text_url": "u"}, "http_500", "")
F._record_failure({"id": "LTESTBIG", "free_text_url": "u"}, "too_big", "99 bytes")
F._record_failure({"id": "LTESTHTML", "free_text_url": "u"}, "not_text", "text/html")
blocked = F._blocked()
check("403 blocked", "LTEST403" in blocked, True)
check("too_big blocked", "LTESTBIG" in blocked, True)
check("not_text blocked", "LTESTHTML" in blocked, True)
check("500 NOT blocked (transient)", "LTEST500" in blocked, False)

# 4. the real 403 from the background run is a real catalog item with a real url
cat = pathlib.Path(r"C:\Autotrade\brain\library\catalog.jsonl")
if not cat.is_file():      # off the machine it came from: the archived catalog beside this test
    cat = pathlib.Path(__file__).resolve().parent / "catalog.jsonl"
hit = None
with open(cat, encoding="utf-8") as f:
    for line in f:
        if '"L081311"' in line:
            hit = json.loads(line)
            break
check("L081311 is in the catalog", hit is not None, True)
if hit:
    print("      L081311 url: " + str(hit.get("free_text_url")))

# 5. a log that cannot be written does not raise
# under a file, which no system lets be a folder: Z:\... was unwritable on Windows only, and on Linux it is a plain
# file name, so the case wrote a stray file beside this test and passed without testing anything
F.FAILED = pathlib.Path(__file__).resolve() / "nonexistent" / "failed.tsv"
try:
    F._record_failure(item, "http_403", "x")
    print("PASS  unwritable log does not raise")
except Exception as e:  # noqa: BLE001
    print("FAIL  unwritable log raised: " + repr(e))
    fails.append("unwritable")

print()
print("FAILURES: " + str(fails) if fails else "ALL PASSED")
sys.exit(1 if fails else 0)
