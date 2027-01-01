"""Long shell output, cut before Claude reads it (PostToolUse updatedToolOutput). Costs no tokens: done by code.

A Bash/PowerShell result over DECK_TRIM_LINES lines (default 120) or DECK_TRIM_BYTES bytes (default 12000) is saved
whole to DECK_HOME/out/ and Claude gets the head, the tail, the lines that look like errors, and the file's path (Read
it with offset/limit for the middle). Colour codes go, and runs of the same line become one line with a count.
A test run that passed (unittest's "Ran N tests ... OK", pytest's "N passed" with nothing failed, jest's "Tests: N
passed") is cut to its summary lines: a green run says nothing a count does not. A failed run keeps the failures:
pytest's FAILURES/ERRORS section is kept whole when it fits, otherwise the usual head, error lines and tail.
Off: `deck trim off` ("trim": false in DECK_HOME/config.json); one command: DECK_TRIM=0 in it. No Deck imports: the fast hook path loads it too.
"""
import json
import os
import re
import time


def _scrub():
    """deck/handoff/scrub.py's scrub: from the package on the full path, from deck/ on sys.path on the fast one (hookrun.py)."""
    import importlib
    return importlib.import_module("deck.handoff.scrub" if __package__ else "scrub").scrub


ANSI = re.compile(r"\x1b\[[0-9;?]*[ -/]*[@-~]|\x1b\][^\x07]*\x07|\r(?!\n)")
ERRORISH = re.compile(r"error|fail|exception|traceback|panic|fatal|assert|warning: unused|^\s*E\s|\bERR!", re.I)  # npm ERR!
# The lines that say whether a run passed: kept from the cut part too, so a trimmed run is never judged on its head and
# tail alone (SLOPOG LEX-C: trimblind, cliphits).
SUMMARYISH = re.compile(r"(?i:\bRan \d+ tests? in\b|\bcollected \d+ items?\b|\b\d+ (?:passed|failed|errors?)\b|"
                        r"\bexit (?:code|status) \d+|\b\d+ faults?\b)|^(?:OK|FAILED)(?: \(.*\))?\s*$", re.M)
HEAD, TAIL, HITS, WIDE = 15, 40, 20, 2000


def _num(env: str, default: int) -> int:
    try:
        return int(os.environ.get(env) or default)
    except ValueError:
        return default


def _home() -> str:
    return os.environ.get("DECK_HOME") or os.path.join(os.path.expanduser("~"), ".deck")


def enabled() -> bool:
    try:
        with open(os.path.join(_home(), "config.json"), encoding="utf-8-sig") as f:
            return json.load(f).get("trim", True) is not False
    except (OSError, ValueError, AttributeError):
        return True


def squeeze(text: str) -> list:
    """Colour codes and carriage-return redraws gone; repeats of one line folded into the line and a count."""
    out, last, n = [], None, 0

    def fold():  # only when the marker is shorter than the lines it stands for: a Python file's two blank lines
        mark = f"    [deck: the line above {n} more time{'s' if n > 1 else ''}]"  # between defs stay two blank lines
        out.extend([mark] if len(mark) < n * (len(last) + 1) else [last] * n)
    for ln in ANSI.sub("", text).split("\n"):
        if ln == last:
            n += 1
            continue
        if n:
            fold()
        out.append(ln)
        last, n = ln, 0
    if n:
        fold()
    return out


SUMMARY = re.compile(r"^Ran \d+ tests? in |^OK( \(.*\))?$|^FAILED \(|^=+ .*\b(passed|failed|errors?|skipped)\b.* =+$|"
                     r"^Tests?:\s+\d+|^Test Suites?:\s+\d+|^\d+ (passing|failing|pending)\b")
PY_FAIL = re.compile(r"^=+ (FAILURES|ERRORS) =+$")


def tests(lines: list, where: str) -> str:
    """A test run's own summary, or '' when this is not a test run (or the run did not pass and has no section)."""
    summ = [ln.strip() for ln in lines if SUMMARY.search(ln.strip())]
    if not summ:
        return ""
    low = " ".join(summ).lower()
    failed = re.search(r"\bfailed\b|\bfailures?=|\berrors?=|\b[1-9]\d* (failed|failing|errors?)\b", low)
    if not failed and (any(x == "OK" or x.startswith("OK (") for x in summ) or re.search(r"\b\d+ (passed|passing)\b", low)):
        return "\n".join(summ[-4:]) + f"\n[deck: test run passed; {len(lines)} lines cut to its summary. Whole output: {where}]"
    at = next((i for i, ln in enumerate(lines) if PY_FAIL.match(ln.strip())), -1)
    if at >= 0 and len(lines) - at <= HEAD + TAIL + 3 * HITS:
        return "\n".join([f"[deck: {at} lines of passing progress cut. Whole output: {where}]"] + lines[at:])
    return ""


def cut(text: str, where: str) -> str:
    """The text Claude gets for one long stream; `where` is the saved whole."""
    lines = [ln if len(ln) <= WIDE else ln[:WIDE] + f" [deck: {len(ln) - WIDE} chars cut]" for ln in squeeze(text)]
    t = tests(lines, where)
    if t:
        return t
    if len(lines) <= HEAD + TAIL + HITS:
        return "\n".join(lines) + f"\n[deck: repeats folded; whole output: {where}]"
    mid = lines[HEAD:-TAIL]
    hits = [f"{HEAD + i + 1}: {ln[:300]}" for i, ln in enumerate(mid) if ERRORISH.search(ln) or SUMMARYISH.search(ln)]
    hits = [h for h in hits if ERRORISH.search(h)] + [h for h in hits if not ERRORISH.search(h)]  # errors first
    more = len(hits) - HITS
    body = lines[:HEAD] + [f"[deck: {len(mid)} lines cut. Whole output ({len(lines)} lines): {where}"
                           + (" -- lines in the cut that look like errors or results:" if hits else "") + "]"]
    body += hits[:HITS] + ([f"[deck: {more} more such lines in the file]"] if more > 0 else [])
    return "\n".join(body + ["[deck: last lines]"] + lines[-TAIL:])


def _routed(sid: str, dial: str, default: int) -> int:
    """The task's route for this dial (deck/handoff/route.py writes route_now/SID.json); read here without Deck's imports."""
    if not sid:
        return default
    try:
        import json
        with open(os.path.join(_home(), "route_now", "".join(c if c.isalnum() or c in "-_" else "_" for c in sid)[:80]
                               + ".json"), encoding="utf-8") as f:
            return int(json.load(f).get(dial) or default)
    except (OSError, ValueError, TypeError, AttributeError):
        return default


def shrink(tool: str, resp, sid: str = "", inp=None) -> tuple:
    """(new tool output, bytes saved) or (None, 0) when the output is short, not shell output, or trim is off.
    DECK_TRIM=0 in the command lets that one output through, as DECK_BANK=0 does for the bank (deck/bank.py)."""
    if tool not in ("Bash", "PowerShell") or not isinstance(resp, dict) or resp.get("isImage"):
        return None, 0
    if isinstance(inp, dict) and "DECK_TRIM=0" in str(inp.get("command") or ""):
        return None, 0
    out, err = str(resp.get("stdout") or ""), str(resp.get("stderr") or "")
    limit_lines, limit_bytes = _num("DECK_TRIM_LINES", _routed(sid, "trim_lines", 120)), _num("DECK_TRIM_BYTES", 12000)
    big = lambda s: s.count("\n") > limit_lines or len(s.encode("utf-8", "replace")) > limit_bytes  # noqa: E731
    if not (big(out) or big(err)) or not enabled():
        return None, 0
    d = os.path.join(_home(), "out")
    os.makedirs(d, exist_ok=True)
    stamp = time.strftime("%Y%m%d-%H%M%S") + f"-{int(time.time() * 1000) % 1000:03d}"
    where = os.path.join(d, f"{(sid or 'x')[:8]}-{stamp}.log")
    with open(where, "w", encoding="utf-8", errors="replace") as f:
        scrub = _scrub()  # Block C: the saved copy never keeps a secret the command printed
        f.write(scrub(out + (("\n--- stderr ---\n" + err) if err else "")))
    new = dict(resp)
    new["stdout"] = cut(out, where) if big(out) else out
    new["stderr"] = cut(err, where) if big(err) else err
    saved = len((out + err).encode("utf-8", "replace")) - len((new["stdout"] + new["stderr"]).encode("utf-8", "replace"))
    if saved <= 0:
        return None, 0
    _prune(d)
    return new, saved


def _prune(d: str, keep: int = 200) -> None:
    try:
        files = sorted(os.listdir(d), key=lambda n: os.path.getmtime(os.path.join(d, n)))
        for name in files[:-keep]:
            os.remove(os.path.join(d, name))
    except OSError:
        pass
