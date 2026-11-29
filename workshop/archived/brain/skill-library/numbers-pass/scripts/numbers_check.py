"""Every number in a draft report must appear in its evidence (command output, receipt, log). Lists the ones that don't.

    python numbers_check.py draft.md evidence1.txt [evidence2.txt ...] [--min-digits 2] [--ignore-dates]

A number is a token like 137, 12,747, 0.5, 3.6x, 97.9%, -1.25, 2026-10-12 (dates are numbers too unless --ignore-dates).
It is FOUND when the same digits (commas removed, trailing % or x removed) appear in any evidence file as a whole token.
Numbers with fewer than --min-digits digits are skipped (default 2: "3 files", "1 day" are rarely wrong in a costly way).
Exit 1 when any number is unsupported. This catches the copied-from-memory number ("26 tests" when the run said 19);
it does not prove a found number is used correctly - read those yourself.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

NUMBER = re.compile(r"(?<![\w.])[-+]?\d[\d,]*(?:\.\d+)?(?:[%x])?(?![\w])")
DATE_IN_TEXT = re.compile(r"\b\d{4}-\d\d-\d\d\b")


def norm(token: str) -> str:
    t = token.replace(",", "").rstrip("%x").lstrip("+")
    return t[:-2] if t.endswith(".0") else t


def numbers(text: str, min_digits: int, ignore_dates: bool) -> list[tuple[int, str]]:
    out: list[tuple[int, str]] = []
    for n, line in enumerate(text.splitlines(), 1):
        dates = set(DATE_IN_TEXT.findall(line))
        if not ignore_dates:
            out += [(n, d) for d in sorted(dates)]
        stripped = DATE_IN_TEXT.sub(" ", line)
        for m in NUMBER.finditer(stripped):
            tok = m.group(0)
            if sum(c.isdigit() for c in tok) >= min_digits:
                out.append((n, tok))
    return out


def evidence_set(texts: list[str]) -> set[str]:
    have: set[str] = set()
    for t in texts:
        have |= set(DATE_IN_TEXT.findall(t))
        for m in NUMBER.finditer(DATE_IN_TEXT.sub(" ", t)):
            have.add(norm(m.group(0)))
    return have


def check(draft: str, evidence: list[str], min_digits: int = 2, ignore_dates: bool = False) -> list[tuple[int, str]]:
    have = evidence_set(evidence)
    return [(n, tok) for n, tok in numbers(draft, min_digits, ignore_dates) if norm(tok) not in have]   # a date norms to itself


def _selftest() -> bool:
    """Hermetic, synthetic drafts/evidence in a temp dir: `python numbers_check.py --selftest` (exit 0 = all pass)."""
    import contextlib
    import io
    import shutil
    import tempfile

    ev = "ran 19 tests in 0.42s; rows 12747; hit rate 97.9; speedup 3.6; ratio 5; date 2026-10-12"
    checks: dict[str, bool] = {}
    checks["planted wrong number ('26 tests' when the run said 19) is flagged"] = (
        check("we ran 26 tests", [ev]) == [(1, "26")])
    checks["a supported number passes ('19 tests')"] = check("we ran 19 tests", [ev]) == []
    checks["normalisation: 12,747 / 97.9% / 3.6x / 5.0 / +19 match their evidence"] = (
        check("12,747 rows, 97.9% hits, 3.6x faster, ratio 5.0, delta +19", [ev], min_digits=1) == [])
    checks["whole tokens only: 190 and 1.9 are not supported by 19"] = (
        check("190 and 1.9", ["19"]) == [(1, "190"), (1, "1.9")])
    checks["dates: a wrong date is flagged, --ignore-dates skips it"] = (
        check("on 2026-10-13", [ev]) == [(1, "2026-10-13")] and check("on 2026-10-13", [ev], ignore_dates=True) == []
        and check("on 2026-10-12", [ev]) == [])
    checks["min digits: '7 files' skipped by default, flagged at --min-digits 1"] = (
        check("7 files", [ev]) == [] and check("7 files", [ev], min_digits=1) == [(1, "7")])
    tmp = Path(tempfile.mkdtemp(prefix="numbers_check_selftest_"))
    try:
        draft, good, evf = tmp / "draft.md", tmp / "good.md", tmp / "ev.txt"
        draft.write_text("line one\nwe ran 26 tests on 12,747 rows\n", encoding="utf-8")
        good.write_text("we ran 19 tests on 12,747 rows\n", encoding="utf-8")
        evf.write_text(ev, encoding="utf-8")
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc_bad = main([str(draft), str(evf)])
            rc_good = main([str(good), str(evf), "--min-digits", "2"])
            rc_usage = main([str(draft)])
            rc_unreadable = main([str(draft), str(tmp / "missing.txt")])
            empty = tmp / "empty.md"
            empty.write_text("  \n", encoding="utf-8")
            rc_empty = main([str(empty), str(evf)])
            words = tmp / "words.md"
            words.write_text("no numbers here at all\n", encoding="utf-8")
            rc_words = main([str(words), str(evf)])
        out = buf.getvalue()
        checks["an EMPTY draft exits 2 (nothing was checked); a draft with no numbers still passes"] = (
            rc_empty == 2 and "EMPTY draft" in out and rc_words == 0)
        checks["CLI: planted draft exits 1 naming line 2, clean draft exits 0, usage 2, unreadable 2"] = (
            rc_bad == 1 and rc_good == 0 and rc_usage == 2 and rc_unreadable == 2
            and "line 2: 26 - not in the evidence" in out and "1 of 2 number(s) found" in out)
    except Exception as e:
        checks[f"selftest crashed: {type(e).__name__}: {e}"] = False
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    for name, ok in checks.items():
        print(f"{'PASS' if ok else 'FAIL'} {name}")
    return all(checks.values())


def main(argv: list[str]) -> int:
    if argv and argv[0] == "--selftest":
        return 0 if _selftest() else 1
    min_digits = int(argv[argv.index("--min-digits") + 1]) if "--min-digits" in argv else 2
    files = [a for i, a in enumerate(argv) if not a.startswith("--") and (i == 0 or argv[i - 1] != "--min-digits")]
    if len(files) < 2:
        print(__doc__)
        return 2
    try:
        draft = Path(files[0]).read_text(encoding="utf-8", errors="replace")
        evidence = [Path(f).read_text(encoding="utf-8", errors="replace") for f in files[1:]]
    except OSError as e:
        print(f"cannot read: {e}")
        return 2
    if not draft.strip():                # 2026-10-16 (vacuous-success-audit): "0 of 0 found" used to pass
        print(f"EMPTY draft: {files[0]} has no text, so nothing was checked (wrong path, or never written?)")
        return 2
    missing = check(draft, evidence, min_digits, "--ignore-dates" in argv)
    total = len(numbers(draft, min_digits, "--ignore-dates" in argv))
    for n, tok in missing:
        print(f"  line {n}: {tok} - not in the evidence")
    print(f"{total - len(missing)} of {total} number(s) found in {len(evidence)} evidence file(s)")
    return 1 if missing else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
