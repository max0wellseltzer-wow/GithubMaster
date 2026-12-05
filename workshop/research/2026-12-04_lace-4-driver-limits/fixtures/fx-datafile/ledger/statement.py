"""Plain-text statement for one account: header, dated lines, closing balance."""
from __future__ import annotations

from decimal import Decimal
from typing import Iterable

from ledger.balance import running
from ledger.currency import format_money
from ledger.entries import Entry

WIDTHS = (12, 20, 14, 14)
RULE = "-" * (sum(WIDTHS) + 6)


def _cell(text: str, width: int, right: bool = False) -> str:
    text = text[:width]
    return text.rjust(width) if right else text.ljust(width)


def _line(cells: tuple[str, str, str, str]) -> str:
    day, payee, amount, balance = cells
    parts = [
        _cell(day, WIDTHS[0]),
        _cell(payee, WIDTHS[1]),
        _cell(amount, WIDTHS[2], right=True),
        _cell(balance, WIDTHS[3], right=True),
    ]
    return "  ".join(parts).rstrip()


def render(entries: Iterable[Entry], account: str, code: str = "USD") -> str:
    steps = [s for s in running(entries) if s.account == account]
    lines = [f"Statement for {account}", _line(("date", "payee", "amount", "balance")), RULE]
    for step in steps:
        lines.append(
            _line(
                (
                    step.day,
                    step.payee,
                    format_money(step.amount, code, parens=True),
                    format_money(step.balance, code, parens=True),
                )
            )
        )
    closing: Decimal = steps[-1].balance if steps else Decimal("0")
    lines.append(RULE)
    lines.append(_line(("closing", "", "", format_money(closing, code, parens=True))))
    return "\n".join(lines) + "\n"
