"""Take money out of an existing account, never below zero."""

from ledger.errors import InsufficientFunds, LedgerError, UnknownAccount


def handle(book, name, amount):
    accounts = book["accounts"]
    if name not in accounts:
        raise UnknownAccount(f"no such account: {name}")
    if not isinstance(amount, int) or isinstance(amount, bool) or amount <= 0:
        raise LedgerError("amount must be a positive integer number of cents")
    if accounts[name] < amount:
        raise InsufficientFunds(f"{name} holds {accounts[name]}, cannot take {amount}")
    accounts[name] -= amount
    return accounts[name]
