import pytest

from ledger.statement import statement_lines

TABLE = {
    ("EUR", "USD"): [("2026-03-01", 1_100_000), ("2026-01-01", 1_080_000)],
    ("GBP", "USD"): [("2026-01-01", 1_250_000)],
}

ENTRIES = [
    {"day": "2026-01-15", "account": "cash", "ccy": "EUR", "minor": 10000},
    {"day": "2026-03-01", "account": "cash", "ccy": "EUR", "minor": 10000},
    {"day": "2026-02-10", "account": "fx", "ccy": "GBP", "minor": 5000},
    {"day": "2026-03-15", "account": "cash", "ccy": "USD", "minor": 2550},
    {"day": "2026-04-01", "account": "cash", "ccy": "EUR", "minor": 99999},
]


def test_statement_sums_each_account_in_base_currency():
    assert statement_lines(ENTRIES, "USD", "2026-03-31", TABLE) == [
        "Statement 2026-03-31 USD",
        "cash 243.50",
        "fx 62.50",
        "Total 306.00",
    ]


def test_rate_boundary_day_a():
    entries = [{"day": "2026-03-01", "account": "cash", "ccy": "EUR", "minor": 10000}]
    assert statement_lines(entries, "USD", "2026-03-01", TABLE) == [
        "Statement 2026-03-01 USD",
        "cash 110.00",
        "Total 110.00",
    ]


def test_entries_after_the_statement_day_are_left_out():
    assert statement_lines(ENTRIES, "USD", "2026-01-31", TABLE) == [
        "Statement 2026-01-31 USD",
        "cash 108.00",
        "Total 108.00",
    ]


def test_rounding_is_half_up_and_negatives_keep_their_sign():
    entries = [
        {"day": "2026-03-01", "account": "cash", "ccy": "EUR", "minor": 5},
        {"day": "2026-03-02", "account": "bank", "ccy": "USD", "minor": -250},
    ]
    assert statement_lines(entries, "USD", "2026-03-31", TABLE) == [
        "Statement 2026-03-31 USD",
        "bank -2.50",
        "cash 0.06",
        "Total -2.44",
    ]


def test_no_rate_yet_is_a_lookup_error():
    entries = [{"day": "2026-02-09", "account": "fx", "ccy": "GBP", "minor": 100}]
    table = {("GBP", "USD"): [("2026-02-10", 1_250_000)]}
    with pytest.raises(LookupError, match="2026-02-09"):
        statement_lines(entries, "USD", "2026-02-28", table)


def test_rate_boundary_day_b():
    table = {("CHF", "USD"): [("2026-02-20", 1_120_000), ("2026-01-01", 1_100_000)]}
    entries = [{"day": "2026-02-20", "account": "vault", "ccy": "CHF", "minor": 10000}]
    assert statement_lines(entries, "USD", "2026-02-20", table) == [
        "Statement 2026-02-20 USD",
        "vault 112.00",
        "Total 112.00",
    ]


def test_rate_boundary_day_c():
    table = {("AUD", "USD"): [("2026-03-01", 650_000), ("2026-04-07", 660_000)]}
    entries = [{"day": "2026-04-07", "account": "reserve", "ccy": "AUD", "minor": 20000}]
    assert statement_lines(entries, "USD", "2026-04-07", table) == [
        "Statement 2026-04-07 USD",
        "reserve 132.00",
        "Total 132.00",
    ]
