"""Running balances per account, computed from entries in date order."""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from decimal import Decimal
from typing import Iterable

from ledger.entries import Entry


@dataclass(frozen=True)
class Step:
    day: str
    account: str
    payee: str
    amount: Decimal
    balance: Decimal


def running(entries: Iterable[Entry]) -> list[Step]:
    ordered = sorted(entries, key=lambda e: (e.day, e.account, e.payee))
    totals: dict[str, Decimal] = defaultdict(lambda: Decimal("0"))
    steps = []
    for entry in ordered:
        totals[entry.account] += entry.amount
        steps.append(
            Step(entry.day.isoformat(), entry.account, entry.payee, entry.amount, totals[entry.account])
        )
    return steps


def closing(entries: Iterable[Entry]) -> dict[str, Decimal]:
    out: dict[str, Decimal] = {}
    for step in running(entries):
        out[step.account] = step.balance
    return out


def overdrawn(entries: Iterable[Entry]) -> list[str]:
    return sorted(acct for acct, bal in closing(entries).items() if bal < 0)


def first_negative(entries: Iterable[Entry]) -> Step | None:
    for step in running(entries):
        if step.balance < 0:
            return step
    return None
