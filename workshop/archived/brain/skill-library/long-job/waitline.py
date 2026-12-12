"""waitline - wait until a log's FINAL line matches an anchored regex (UTF-8 or UTF-16 logs).

    python waitline.py LOG REGEX --once                   # check now: exit 0 matched, 1 not yet
    python waitline.py LOG REGEX [--interval 20] [--timeout 1750] [--settle 5] [--also REGEX]
    python waitline.py --selftest

Rules that each cost real time on 2026-10-15:
  * REGEX must start with '^' (refused otherwise, exit 2): an unanchored 'CHECK_ALL PASSED' matched the text quoted
    inside tv-core's test output and the waiter woke early.
  * Only the LAST non-empty line counts (the verdict line check_all prints last), and in wait mode the file must be
    unchanged for --settle seconds, so a copy that is briefly the last line mid-run does not count.
  * Logs written by PowerShell (Tee-Object, Out-File, '>') are UTF-16 LE with a BOM; grep sees NULs and never matches.
    The encoding is sniffed (BOM, or NUL bytes) on every read.
Wait mode prints the matched line and exits 0; prints nothing and exits 4 at --timeout (re-arm); 3 if the file never
appears before the timeout. --also REGEX prints each new matching line (any position) as a progress event, for Monitor.
Run wait mode with run_in_background or inside Monitor - never as a foreground loop.
"""
from __future__ import annotations

import argparse
import re
import sys
import tempfile
import time
from pathlib import Path


def decode(raw: bytes) -> str:
    if raw[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return raw.decode("utf-16", errors="replace")
    if raw[:3] == b"\xef\xbb\xbf":
        return raw[3:].decode("utf-8", errors="replace")
    head = raw[:4000]
    if head and head.count(b"\x00") * 4 > len(head):          # UTF-16 without a BOM
        odd_nuls = head[1::2].count(0)
        return raw.decode("utf-16-le" if odd_nuls >= head[0::2].count(0) else "utf-16-be", errors="replace")
    return raw.decode("utf-8", errors="replace")


def lines_of(path: Path) -> list:
    return [ln.rstrip("\r") for ln in decode(Path(path).read_bytes()).split("\n")]


def final_line(path: Path) -> str:
    for ln in reversed(lines_of(path)):
        if ln.strip():
            return ln
    return ""


def check_anchor(regex: str) -> str | None:
    return None if regex.startswith("^") else "regex must start with '^' (anchor it to the start of the line)"


def once(path: Path, rx: re.Pattern) -> str | None:
    if not Path(path).exists():
        return None
    ln = final_line(path)
    return ln if rx.search(ln) else None


def wait(path: Path, rx: re.Pattern, interval: float, timeout: float, settle: float, also=None, out=print,
         clock=time.monotonic, sleep=time.sleep) -> int:
    start = clock()
    seen = 0
    stamp, stable_since = None, None
    while True:
        p = Path(path)
        if p.exists():
            st = p.stat()
            if (st.st_size, st.st_mtime_ns) != stamp:
                stamp, stable_since = (st.st_size, st.st_mtime_ns), clock()
            if also is not None:
                ls = lines_of(p)
                complete = ls[:-1]          # the last piece may be a half-written line
                for ln in complete[seen:]:
                    if also.search(ln):
                        out(ln)
                seen = max(seen, len(complete))
            hit = once(p, rx)
            if hit is not None and clock() - stable_since >= settle:
                out(hit)
                return 0
        if clock() - start >= timeout:
            return 4 if p.exists() else 3
        sleep(interval)


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if argv[:1] == ["--selftest"]:
        return 0 if _selftest() else 1
    ap = argparse.ArgumentParser(prog="waitline")
    ap.add_argument("log")
    ap.add_argument("regex")
    ap.add_argument("--once", action="store_true")
    ap.add_argument("--interval", type=float, default=20.0)
    ap.add_argument("--timeout", type=float, default=1750.0, help="seconds (Monitor expires at 1800)")
    ap.add_argument("--settle", type=float, default=5.0)
    ap.add_argument("--also", help="print each new line matching this as a progress event")
    try:
        a = ap.parse_args(argv)
    except SystemExit:
        return 2
    bad = check_anchor(a.regex)
    if bad:
        print("REFUSED:", bad)
        return 2
    rx = re.compile(a.regex)
    if a.once:
        hit = once(Path(a.log), rx)
        if hit is not None:
            print(hit)
        return 0 if hit is not None else 1
    return wait(Path(a.log), rx, a.interval, a.timeout, a.settle,
                re.compile(a.also) if a.also else None, out=lambda s: print(s, flush=True))


def _selftest() -> bool:
    ok = {}
    d = Path(tempfile.mkdtemp(prefix="waitline_"))
    rx = re.compile(r"^CHECK_ALL (PASSED|FAILED)")
    log = d / "check.log"
    log.write_text("=== tv-core ===\n    assert 'CHECK_ALL PASSED' in out\nCHECK_ALL PASSED inside captured stdout\n"
                   "=== tv-lens ===\n.....\n", encoding="utf-8")
    ok["a quoted copy mid-log is not the final line: not matched"] = once(log, rx) is None
    log.write_text(log.read_text(encoding="utf-8") + "CHECK_ALL FAILED: tv-forge\r\n\r\n", encoding="utf-8")
    ok["the final verdict line matches (CRLF and trailing blank line tolerated)"] = once(log, rx) == "CHECK_ALL FAILED: tv-forge"
    u16 = d / "ps.log"
    u16.write_bytes("=== tv-core ===\r\nCHECK_ALL PASSED\r\n".encode("utf-16"))
    ok["a UTF-16 (BOM) PowerShell log is decoded"] = once(u16, rx) == "CHECK_ALL PASSED"
    ok["the BOM is stripped, so '^=== ' matches the first line"] = lines_of(u16)[0] == "=== tv-core ==="
    u16n = d / "ps_nobom.log"
    u16n.write_bytes("x\r\nCHECK_ALL PASSED\r\n".encode("utf-16-le"))
    ok["a UTF-16 LE log without a BOM is decoded"] = once(u16n, rx) == "CHECK_ALL PASSED"
    ok["an unanchored regex is refused (exit 2)"] = main([str(log), "CHECK_ALL PASSED", "--once"]) == 2
    ok["--once exits 1 when not yet"] = main([str(d / "missing.log"), "^CHECK_ALL", "--once"]) == 1
    t = [0.0]
    events = []

    def fake_sleep(s):
        t[0] += s
        if t[0] >= 30 and "CHECK_ALL" not in late.read_text(encoding="utf-8"):
            late.write_text(late.read_text(encoding="utf-8") + "=== tv-forge ===\nCHECK_ALL PASSED\n", encoding="utf-8")

    late = d / "late.log"
    late.write_text("=== tv-core ===\n", encoding="utf-8")
    code = wait(late, rx, 10, 600, 0, re.compile(r"^=== "), out=events.append, clock=lambda: t[0], sleep=fake_sleep)
    ok["wait returns 0 with the verdict once it is written"] = code == 0 and events[-1] == "CHECK_ALL PASSED"
    ok["--also emits each progress line once"] = events[:-1] == ["=== tv-core ===", "=== tv-forge ==="]
    t[0] = 0.0
    code = wait(log, rx, 10, 600, 15, out=lambda s: None, clock=lambda: t[0],
                sleep=lambda s: t.__setitem__(0, t[0] + s))
    ok["--settle: the verdict counts only after the file is unchanged that long"] = code == 0 and t[0] >= 15
    t[0] = 0.0
    never = d / "never.log"
    never.write_text("running\n", encoding="utf-8")
    ok["timeout without the verdict exits 4 (re-arm)"] = wait(never, rx, 10, 60, 0, clock=lambda: t[0],
                                                               sleep=lambda s: t.__setitem__(0, t[0] + s)) == 4
    t[0] = 0.0
    ok["a log that never appears exits 3"] = wait(d / "absent.log", rx, 10, 60, 0, clock=lambda: t[0],
                                                   sleep=lambda s: t.__setitem__(0, t[0] + s)) == 3
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


if __name__ == "__main__":
    sys.exit(main())
