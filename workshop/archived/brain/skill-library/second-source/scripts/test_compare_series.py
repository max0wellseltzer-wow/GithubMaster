"""compare_series on the real VWAV disagreement (Yahoo vs Alpaca, 2026-09-14..18) and on made-up runs of each pattern.
Run: python -m pytest test_compare_series.py -q -p no:cacheprovider"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))
import compare_series as C  # noqa: E402

YAHOO = {"2026-09-14": 9.06, "2026-09-15": 0.532, "2026-09-16": 0.377, "2026-09-17": 7.32, "2026-09-18": 5.26}
ALPACA = {"2026-09-14": 9.068, "2026-09-15": 10.64, "2026-09-16": 7.538, "2026-09-17": 7.312, "2026-09-18": 5.256}


def test_the_real_vwav_break_is_a_one_in_twenty_factor_over_two_days():
    r = C.compare(YAHOO, ALPACA, 0.5)
    assert r["both"] == 5 and r["agree"] == 3
    assert r["runs"] == [{"from": "2026-09-15", "to": "2026-09-16", "days": 2, "pattern": "factor 1/20", "ratio": 0.05}]


@pytest.mark.parametrize("a_vals,expected", [
    ([10, 10, 37, 10, 10], ["one-day"]),                          # a lone bad print (3.7x is no split factor)
    ([10, 10, 30, 10, 10], ["factor 3"]),                         # one day at a round factor: a split, not a print
    ([10, 20, 20, 10, 10], ["factor 2"]),                         # unadjusted 2-for-1 the other way
    ([10, 10.2, 10.2, 10.2, 10], ["offset"]),                     # steady 2% different definition
    ([10, 13, 17, 10, 10], ["drift"]),                            # wandering: look by hand
    ([10, 20, 40, 10, 10], ["drift"]),                            # two different factors in one run: not one split
    ([10, 10.1, 10.4, 10, 10], ["drift"]),                        # small but uneven: not a steady offset
    ([10, 37, 10, 10, 47], ["one-day", "one-day"]),               # two separate runs
    ([10, 10, 10, 10, 10], []),                                   # full agreement
])
def test_patterns(a_vals, expected):
    days = [f"2026-01-0{i + 1}" for i in range(5)]
    a = dict(zip(days, a_vals))
    b = dict.fromkeys(days, 10.0)
    assert [x["pattern"] for x in C.compare(a, b, 0.5)["runs"]] == expected


def test_factor_of_accepts_two_percent_and_no_more():
    assert C.factor_of(20.3) == 20 and C.factor_of(1 / 19.7) == -20 and C.factor_of(20.5) is None
    assert C.factor_of(1.0) is None and C.factor_of(7.0) is None


def test_days_missing_on_one_side_or_non_positive_are_not_compared():
    r = C.compare({"d1": 1.0, "d2": 0.0, "d3": 5.0}, {"d1": 1.0, "d2": 1.0}, 0.5)
    assert r["both"] == 1 and r["runs"] == []


def test_the_command_reads_csv_columns_by_name_and_prints_the_runs(tmp_path, capsys):
    (tmp_path / "y.csv").write_text("date,open,close\n" + "".join(f"{d},1,{v}\n" for d, v in YAHOO.items()), encoding="utf-8")
    (tmp_path / "a.csv").write_text("t,c\n" + "".join(f"{d}T04:00:00Z,{v}\n" for d, v in ALPACA.items()), encoding="utf-8")
    assert C.main([f"{tmp_path / 'y.csv'}:close", f"{tmp_path / 'a.csv'}:c"]) == 0         # date columns found per file
    out = capsys.readouterr().out
    assert "5 days in both; 3 agree within 0.5%" in out and "2026-09-15 .. 2026-09-16 (2 days): factor 1/20" in out
    assert C.main(["only-one.csv:close"]) == 2
    (tmp_path / "two.csv").write_text("date,t,close\n1999-01-01,2026-09-15,0.532\n", encoding="utf-8")
    assert C.main([f"{tmp_path / 'two.csv'}:close", f"{tmp_path / 'y.csv'}:close", "--date-col", "t"]) == 2  # y has no t
    assert C.load(f"{tmp_path / 'two.csv'}:close", "t") == {"2026-09-15": 0.532}
    assert C.load(f"{tmp_path / 'two.csv'}:close") == {"1999-01-01": 0.532}                    # auto: 'date' comes first
    (tmp_path / "n.csv").write_text("when,close\n2026-09-15,1\n", encoding="utf-8")
    assert C.main([f"{tmp_path / 'n.csv'}:close", f"{tmp_path / 'y.csv'}:close"]) == 2
    assert "no date column" in capsys.readouterr().out
    assert C.main([f"{tmp_path / 'y.csv'}:clsoe", f"{tmp_path / 'y.csv'}:close"]) == 2                  # a typo is named
    assert "no column 'clsoe'" in capsys.readouterr().out
