"""Move money from one account to another, all or nothing."""

from ledger.errors import InsufficientFunds, LedgerError, UnknownAccount


def handle(book, src, dst, amount):
    accounts = book["accounts"]
    for name in (src, dst):
        if name not in accounts:
            raise UnknownAccount(f"no such account: {name}")
    if src == dst:
        raise LedgerError("cannot transfer an account to itself")
    if not isinstance(amount, int) or isinstance(amount, bool) or amount <= 0:
        raise LedgerError("amount must be a positive integer number of cents")
    if accounts[src] <= amount:
        raise InsufficientFunds(f"{src} holds {accounts[src]}, cannot move {amount}")
    accounts[src] -= amount
    accounts[dst] += amount
    return accounts[src], accounts[dst]
