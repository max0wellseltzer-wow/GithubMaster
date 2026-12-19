"""Create a new account with a zero balance."""

from ledger.errors import LedgerError


def handle(book, name):
    if not isinstance(name, str) or not name.strip():
        raise LedgerError("account name must be a non-empty string")
    accounts = book["accounts"]
    if name in accounts:
        raise LedgerError(f"account already exists: {name}")
    accounts[name] = 0
    return 0
