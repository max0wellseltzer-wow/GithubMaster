"""Single entry point: run(book, op, **kwargs) dispatches to a handler module by name."""

import importlib

from ledger.errors import InsufficientFunds, LedgerError, UnknownAccount

__all__ = ["run", "new_book", "LedgerError", "InsufficientFunds", "UnknownAccount"]

HANDLERS = {
    "open": "open_account",
    "deposit": "deposit",
    "withdraw": "withdraw",
    "transfer": "transfer",
    "balance": "balance",
}


def new_book():
    return {"accounts": {}}


def run(book, op, **kwargs):
    try:
        name = HANDLERS[op]
    except KeyError:
        raise LedgerError(f"unknown operation: {op!r}") from None
    module = importlib.import_module(f"ledger.handlers.{name}")
    return module.handle(book, **kwargs)
