"""Error types raised by the ledger."""


class LedgerError(Exception):
    """Base class for every error the ledger raises on purpose."""


class UnknownAccount(LedgerError):
    """An operation named an account that does not exist."""


class InsufficientFunds(LedgerError):
    """An account does not hold enough money for the requested move."""
