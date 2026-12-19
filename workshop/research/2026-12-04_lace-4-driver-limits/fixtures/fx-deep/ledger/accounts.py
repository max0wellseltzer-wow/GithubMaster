"""Chart of accounts: names such as assets:bank:main, where the colon path gives each account its parents."""

KINDS = ("assets", "liabilities", "income", "expenses", "equity")


class AccountError(ValueError):
    """An account name that does not fit the chart."""


def split_name(name):
    """Split 'assets:bank:main' into its path segments, checking the kind and each segment."""
    parts = name.split(":")
    if parts[0] not in KINDS:
        raise AccountError(f"unknown kind in {name!r}")
    for part in parts[1:]:
        if not part or not part.replace("_", "").isalnum():
            raise AccountError(f"bad segment in {name!r}")
    return parts


class Chart:
    """Accounts registered by full name, with parent and child lookups along the colon path."""

    def __init__(self):
        self._labels = {}

    def add(self, name, label=""):
        """Register an account and every missing ancestor; re-adding a name only updates its label."""
        parts = split_name(name)
        for depth in range(1, len(parts)):
            self._labels.setdefault(":".join(parts[:depth]), "")
        self._labels[name] = label
        return name

    def __contains__(self, name):
        return name in self._labels

    def label(self, name):
        """The label given at add time, or '' for an ancestor that was never added directly."""
        if name not in self._labels:
            raise AccountError(f"no such account {name!r}")
        return self._labels[name]

    def kind_of(self, name):
        """The top-level kind of an account, such as 'assets'."""
        return split_name(name)[0]

    def parent(self, name):
        """Immediate parent name, or None for a top-level kind."""
        parts = split_name(name)
        return ":".join(parts[:-1]) if len(parts) > 1 else None

    def children(self, name):
        """Immediate children of an account, sorted by name."""
        prefix = name + ":"
        return sorted(n for n in self._labels if n.startswith(prefix) and ":" not in n[len(prefix):])

    def leaves(self):
        """Accounts with no children, sorted by name."""
        names = sorted(self._labels)
        return [n for n in names if not any(m.startswith(n + ":") for m in names)]
