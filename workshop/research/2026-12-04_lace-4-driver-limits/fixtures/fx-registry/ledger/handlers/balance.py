"""Report the current balance of one account."""

from ledger.errors import UnknownAccount


def handle(book, name):
    accounts = book["accounts"]
    if name not in accounts:
        raise UnknownAccount(f"no such account: {name}")
    return accounts[name]
