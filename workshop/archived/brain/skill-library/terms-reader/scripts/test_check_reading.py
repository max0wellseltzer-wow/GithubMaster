"""Run: python -m pytest -q .claude/skills/terms-reader/scripts/test_check_reading.py"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import check_reading as C

HEAD = "# Terms reading: Vendor\n\nDate: 2026-10-13\nReader context: one US person, personal backtesting, no redistribution.\n\n"
GOOD = HEAD + ('## Q1 personal storage\nVERDICT: ALLOWED WITH LIMITS (deleted on cancel)\n'
               '"you must delete all data within 30 days of termination" - https://vendor.example/terms\n\n'
               '## Overall verdict\n**ALLOWED WITH LIMITS.** See Q1.\n')


def test_good_reading_passes_and_nothing_blocks(tmp_path):
    r = C.check_text(GOOD)
    assert r.problems == [] and [w for _, w in r.verdicts] == ["ALLOWED WITH LIMITS", "ALLOWED WITH LIMITS"]
    f = tmp_path / "TERMS_READING_V.md"
    f.write_text(GOOD, encoding="utf-8")
    assert C.main([str(f)]) == 0


def test_not_allowed_is_well_formed_but_blocks(tmp_path):
    f = tmp_path / "r.md"
    f.write_text(GOOD.replace("VERDICT: ALLOWED WITH LIMITS (deleted on cancel)", "VERDICT: NOT ALLOWED for keep-forever"),
                 encoding="utf-8")
    assert C.main([str(f)]) == 3


def test_qualified_allowed_is_refused():
    # the real Massive Q3 wording that hid the delete-on-cancel clause
    r = C.check_text(HEAD + '## Q3\nVERDICT: ALLOWED WHILE SUBSCRIBED. NOT indefinite\n"delete all data" https://x.y\n')
    assert any(p.startswith("QUALIFIED_ALLOWED") for p in r.problems)


def test_verdict_must_lead_with_a_vocabulary_word():
    r = C.check_text(HEAD + '## Q1\n**Verdict: ANSWERED (ALLOWED as a free plan).**\n"live data only from IEX" https://x.y\n')
    assert any(p.startswith("BAD_VERDICT") for p in r.problems)


def test_missing_quote_and_url_and_header():
    r = C.check_text("# T\n\n## Q1\nVERDICT: ALLOWED\nthey said it is fine\n")
    kinds = {p.split(":")[0].split(" ")[0] for p in r.problems}
    assert {"NO_DATE", "NO_USE_CASE", "NO_QUOTE", "NO_URL"} <= kinds


def test_table_not_read_blocks_and_table_header_is_not_a_verdict():
    text = HEAD + "## Verdicts\n| Q | iShares |\n|---|---|\n| 1 download | UNKNOWN (NOT READ) |\n"
    r = C.check_text(text)
    assert r.problems == [] and r.blockers == [("Verdicts", "NOT READ")]


def test_prose_allowed_is_not_a_verdict():
    assert C._word("allowed for personal use") is None and C._word("**UNCLEAR** - display clause") == "UNCLEAR"
