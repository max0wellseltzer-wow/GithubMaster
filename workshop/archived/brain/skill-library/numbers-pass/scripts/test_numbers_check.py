"""numbers_check on the real "26 tests" mistake and on formats that must match (commas, %, x, dates).
Run: python -m pytest test_numbers_check.py -q -p no:cacheprovider"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import numbers_check as N  # noqa: E402

PYTEST = "20 collected, 1 added\n19 passed in 3.54s\n17 of 17 killed; file restored: True\n"
CROSS = "Massive listed 12,224 stocks\n  listed_by_massive: 12157\n  close_gap_over_half_percent: 50\nas of 2026-10-09\n"


def test_the_copied_from_memory_count_is_caught_and_the_true_ones_pass():
    draft = "alcheck: 26 tests, 17 of 17 planted bugs caught"
    assert N.check(draft, [PYTEST]) == [(1, "26")]
    assert N.check("alcheck: 19 tests, 17 of 17 planted bugs caught", [PYTEST]) == []


def test_commas_percent_and_x_are_normalised_both_ways():
    draft = "Massive listed 12157 of our stocks; 50 gaps over 0.5%; 12,224 in its answer; 2,000 symbols in 3.6x"
    found = N.check(draft, [CROSS, "2000 symbols, 3.6 s"])
    assert found == [(1, "0.5%")]                                 # 0.5 is not in the evidence text; the rest is


def test_dates_are_checked_whole_unless_ignored_and_short_numbers_are_skipped():
    assert N.check("bars of 2026-10-09 and 2026-10-12", [CROSS]) == [(1, "2026-10-12")]
    assert N.check("bars of 2026-10-12", [CROSS], ignore_dates=True) == []
    assert N.check("3 files and 1 day", [""]) == []                # one digit: skipped by default
    assert N.check("3 files", [""], min_digits=1) == [(1, "3")]


def test_a_number_inside_a_word_or_version_is_not_split_into_numbers():
    assert N.check("python3.13 and E52 and tv-core and v2 and 12abc", [""]) == []
    assert N.check("a 3.0x speed-up", ["3 times faster"], min_digits=1) == []      # 3.0 and 3 are the same number
    assert N.check("cost -1.25 per side", ["-1.25"]) == []


def test_the_command_reports_and_exits_one_on_missing(tmp_path, capsys):
    (tmp_path / "d.md").write_text("26 tests\n19 passed\n", encoding="utf-8")
    (tmp_path / "e.txt").write_text(PYTEST, encoding="utf-8")
    assert N.main([str(tmp_path / "d.md"), str(tmp_path / "e.txt")]) == 1
    out = capsys.readouterr().out
    assert "line 1: 26 - not in the evidence" in out and "1 of 2 number(s) found in 1 evidence file(s)" in out
    assert N.main([str(tmp_path / "d.md")]) == 2
    assert N.main([str(tmp_path / "d.md"), str(tmp_path / "none.txt")]) == 2
