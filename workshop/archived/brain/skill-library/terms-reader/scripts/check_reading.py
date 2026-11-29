"""Check terms readings (TERMS_READING_*.md) before anyone acts on them, and list what needs Max. Reads, writes nothing.

    python check_reading.py FILE [FILE ...]

A reading passes when it states its date and the use case it judged ("Reader context:", "Use case:" or "Intent:"),
and every section that carries a verdict also carries a verbatim quote ("..." of 3+ words, or a > line) and a URL.
A verdict is a `VERDICT:` / `**Verdict:**` / `STATUS:` line, the first line under a "## ... verdict" heading, or a
table row saying NOT READ. Its text must contain one of: ALLOWED, ALLOWED WITH LIMITS, NOT ALLOWED, FORBIDDEN,
UNCLEAR, NOT READ, CONFIRMED (a fact, not a permission). Exit 0 = well-formed and nothing blocks; 3 = well-formed
but something is NOT ALLOWED / FORBIDDEN / NOT READ (ask Max before money or data moves); 1 = malformed; 2 = usage.
"""
from __future__ import annotations

import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

VERDICT_LINE = re.compile(r"^\W*(verdict|status)\W*:\W*(.+)$", re.MULTILINE | re.IGNORECASE)
VERDICT_HEAD = re.compile(r"^#{2,3} .*verdict.*$\n+(?!\s*\|)\W*(.+)$", re.MULTILINE | re.IGNORECASE)   # not a table header
QUALIFIER = re.compile(r"\b(WHILE|ONLY|IF|UNLESS|UNTIL|PROVIDED|EXCEPT|BUT|NOT)\b")
SUMMARY = re.compile(r"overall|summary", re.IGNORECASE)
TABLE_NOT_READ = re.compile(r"^\|.*\bNOT READ\b.*\|\s*$", re.MULTILINE)
WORDS = ("ALLOWED WITH LIMITS", "NOT ALLOWED", "FORBIDDEN", "NOT READ", "UNCLEAR", "ALLOWED", "CONFIRMED")
BLOCKING = {"NOT ALLOWED", "FORBIDDEN", "NOT READ"}
QUOTE = re.compile(r"[\"“][^\"”\n]*\b\w+\W+\w+\W+\w+[^\"”\n]*[\"”]|^\s*>\s*\S", re.MULTILINE)
URL = re.compile(r"https?://\S+")
DATE = re.compile(r"^\W*(Date|Read on|Date read|Reader date)\W*:?\s*\d{4}-\d{2}-\d{2}|^# .*\d{4}-\d{2}-\d{2}",
                  re.MULTILINE | re.IGNORECASE)
USE = re.compile(r"^\W*(Reader context|Use case|Context|Intent)\W*:", re.MULTILINE | re.IGNORECASE)


@dataclass
class Report:
    path: str
    problems: list[str] = field(default_factory=list)
    verdicts: list[tuple[str, str]] = field(default_factory=list)   # (section title, verdict word)

    @property
    def blockers(self) -> list[tuple[str, str]]:
        return [v for v in self.verdicts if v[1] in BLOCKING]


def _word(raw: str) -> str | None:
    """The vocabulary word the verdict LEADS with (after bold/punctuation): 'ANSWERED (ALLOWED ...)' leads with none."""
    lead = raw.lstrip("*_ :-—")
    return next((w for w in WORDS if re.match(rf"{w}\b", lead)), None)


def check_text(text: str, path: str = "<text>") -> Report:
    r = Report(path)
    if not DATE.search(text):
        r.problems.append("NO_DATE: say when the terms were read")
    if not USE.search(text):
        r.problems.append("NO_USE_CASE: a verdict only means something for a stated use (Reader context: ...)")
    for sec in re.split(r"^(?=#{2,3} )", text, flags=re.MULTILINE):
        title = sec.splitlines()[0].lstrip("# ").strip() if sec.strip() else ""
        raws = [m.group(2) for m in VERDICT_LINE.finditer(sec)] + [m.group(1) for m in VERDICT_HEAD.finditer(sec)]
        raws += ["NOT READ"] if TABLE_NOT_READ.search(sec) else []
        for raw in raws:
            word = _word(raw)
            if word is None:
                r.problems.append(f"BAD_VERDICT in '{title}': {raw[:50]!r} has none of {', '.join(WORDS)} "
                                  "(a fact is CONFIRMED)")
                continue
            if word == "ALLOWED" and QUALIFIER.search(raw):
                # 2026-10-13: Massive's "ALLOWED WHILE SUBSCRIBED. NOT indefinite" hid a delete-on-cancel clause
                r.problems.append(f"QUALIFIED_ALLOWED in '{title}': {raw[:50]!r} has a condition; write "
                                  "ALLOWED WITH LIMITS and name the limit (or NOT ALLOWED for the use that fails)")
            r.verdicts.append((title, word))
            if word in ("CONFIRMED", "NOT READ") or SUMMARY.search(title):
                continue     # a fact or a summary of the sections; NOT READ has nothing to quote
            if not QUOTE.search(sec):
                r.problems.append(f"NO_QUOTE in '{title}': a {word} verdict needs the clause verbatim")
            if not URL.search(sec):
                r.problems.append(f"NO_URL in '{title}': say where the clause is")
    if not r.verdicts:
        r.problems.append("NO_VERDICT: no verdict line found")
    return r


def _selftest() -> bool:
    """Hermetic, synthetic readings in a temp dir: `python check_reading.py --selftest` (exit 0 = all pass)."""
    import contextlib
    import io
    import shutil
    import tempfile

    head = "# Terms reading: Vendor\n\nDate: 2026-10-13\nReader context: one person, personal backtesting.\n\n"
    good = head + ('## Q1 personal storage\nVERDICT: ALLOWED WITH LIMITS (deleted on cancel)\n'
                   '"you must delete all data within 30 days" - https://vendor.example/terms\n\n'
                   '## Overall verdict\n**ALLOWED WITH LIMITS.** See Q1.\n')
    kinds = lambda r: {p.split(":")[0].split(" ")[0] for p in r.problems}    # noqa: E731
    checks: dict[str, bool] = {}
    r = check_text(good)
    checks["a well-formed reading passes with nothing blocking"] = (
        r.problems == [] and r.blockers == [] and [w for _, w in r.verdicts] == ["ALLOWED WITH LIMITS"] * 2)
    r = check_text(head + "## Verdicts\n| Q | Vendor |\n|---|---|\n| 1 download | UNKNOWN (NOT READ) |\n")
    checks["planted missing reading (NOT READ row) is a blocker, not a pass"] = (
        r.problems == [] and r.blockers == [("Verdicts", "NOT READ")])
    r = check_text(head + "## Q1\nwe looked around and it seemed fine\n")
    checks["a reading with no verdict at all is MALFORMED (NO_VERDICT)"] = "NO_VERDICT" in kinds(r)
    r = check_text(head + '## Q3\nVERDICT: ALLOWED WHILE SUBSCRIBED. NOT indefinite\n"delete all data" https://x.y\n')
    checks["a conditional ALLOWED is refused (QUALIFIED_ALLOWED)"] = "QUALIFIED_ALLOWED" in kinds(r)
    r = check_text("# T\n\n## Q1\nVERDICT: ALLOWED\nthey said it is fine\n")
    checks["missing date, use case, verbatim quote and URL are each named"] = (
        {"NO_DATE", "NO_USE_CASE", "NO_QUOTE", "NO_URL"} <= kinds(r))
    r = check_text(head + '## Q1\n**Verdict: ANSWERED (ALLOWED as a free plan).**\n"live data only here" https://x.y\n')
    checks["a verdict not leading with a vocabulary word is BAD_VERDICT; prose 'allowed' is no verdict"] = (
        "BAD_VERDICT" in kinds(r) and _word("allowed for personal use") is None and _word("**UNCLEAR** x") == "UNCLEAR")
    tmp = Path(tempfile.mkdtemp(prefix="check_reading_selftest_"))
    try:
        ok_f, block_f, bad_f = tmp / "ok.md", tmp / "block.md", tmp / "bad.md"
        ok_f.write_text(good, encoding="utf-8")
        block_f.write_text(good.replace("VERDICT: ALLOWED WITH LIMITS (deleted on cancel)", "VERDICT: NOT ALLOWED here"),
                           encoding="utf-8")
        bad_f.write_text("# T\n\n## Q1\nVERDICT: ALLOWED\n", encoding="utf-8")
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            codes = (main([str(ok_f)]), main([str(block_f)]), main([str(bad_f)]), main([]))
        checks["CLI exit codes: OK 0, NOT ALLOWED 3 with ASK MAX, malformed 1, usage 2"] = (
            codes == (0, 3, 1, 2) and "ASK MAX: NOT ALLOWED" in buf.getvalue())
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
    for stream in (sys.stdout, sys.stderr):    # readings quote em dashes; a cp1252 pipe must not crash on them
        reconf = getattr(stream, "reconfigure", None)
        if reconf is not None:
            reconf(errors="backslashreplace")
    if not argv:
        print(__doc__.strip().splitlines()[2])
        return 2
    reports = [check_text(Path(a).read_text(encoding="utf-8"), a) for a in argv]
    for r in reports:
        state = "MALFORMED" if r.problems else "OK"
        print(f"{r.path}: {state}; verdicts: " + (", ".join(f"{w} ({t[:40]})" for t, w in r.verdicts) or "none"))
        for p in r.problems:
            print(f"  - {p}")
    blockers = [(r.path, t, w) for r in reports for t, w in r.blockers]
    for path, t, w in blockers:
        print(f"ASK MAX: {w} - {t[:60]} ({path})")
    if any(r.problems for r in reports):
        return 1
    return 3 if blockers else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
