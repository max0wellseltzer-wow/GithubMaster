"""Add money to an existing account."""

from ledger.errors import LedgerError, UnknownAccount


def handle(book, name, amount):
    accounts = book["accounts"]
    if name not in accounts:
        raise UnknownAccount(f"no such account: {name}")
    if not isinstance(amount, int) or isinstance(amount, bool) or amount <= 0:
        raise LedgerError("amount must be a positive integer number of cents")
    accounts[name] += amount
    return accounts[name]
