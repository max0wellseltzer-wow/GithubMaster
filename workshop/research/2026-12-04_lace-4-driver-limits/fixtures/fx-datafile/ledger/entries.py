"""Ledger entries: one line per payment, read from CSV text."""
from __future__ import annotations

import csv
import io
from dataclasses import dataclass
from datetime import date
from decimal import Decimal, InvalidOperation

HEADER = ("date", "account", "payee", "amount", "memo")


class EntryError(ValueError):
    """Raised when a CSV row cannot be turned into an Entry."""


@dataclass(frozen=True)
class Entry:
    day: date
    account: str
    payee: str
    amount: Decimal
    memo: str = ""

    @property
    def is_credit(self) -> bool:
        return self.amount > 0

    @property
    def is_debit(self) -> bool:
        return self.amount < 0


def parse_amount(text: str) -> Decimal:
    cleaned = text.strip().replace(",", "")
    if not cleaned:
        raise EntryError("amount is empty")
    try:
        return Decimal(cleaned)
    except InvalidOperation as exc:
        raise EntryError(f"bad amount: {text!r}") from exc


def parse_row(row: dict[str, str]) -> Entry:
    try:
        day = date.fromisoformat(row["date"].strip())
    except (KeyError, ValueError, AttributeError) as exc:
        raise EntryError(f"bad date in row {row!r}") from exc
    account = (row.get("account") or "").strip()
    if not account:
        raise EntryError("account is required")
    return Entry(
        day=day,
        account=account,
        payee=(row.get("payee") or "").strip(),
        amount=parse_amount(row.get("amount") or ""),
        memo=(row.get("memo") or "").strip(),
    )


def parse_csv(text: str) -> list[Entry]:
    reader = csv.DictReader(io.StringIO(text))
    if tuple(reader.fieldnames or ()) != HEADER:
        raise EntryError("expected header " + ",".join(HEADER))
    rows = [row for row in reader if any((v or "").strip() for v in row.values())]
    return [parse_row(row) for row in rows]


def total(entries: list[Entry]) -> Decimal:
    return sum((e.amount for e in entries), Decimal("0"))
