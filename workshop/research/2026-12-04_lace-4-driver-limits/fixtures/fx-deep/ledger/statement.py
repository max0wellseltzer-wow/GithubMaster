"""Statement lines: one line per account in sorted order, then a grand total."""
from ledger.totals import total_in


def money(minor):
    """Format integer minor units as a decimal string with two places."""
    sign = "-" if minor < 0 else ""
    whole, cents = divmod(abs(minor), 100)
    return f"{sign}{whole}.{cents:02d}"


def statement_lines(entries, base, on_day, table):
    """Return the printed statement as a list of lines."""
    totals = total_in(entries, base, on_day, table)
    lines = [f"Statement {on_day} {base}"]
    for account in sorted(totals):
        lines.append(f"{account} {money(totals[account])}")
    lines.append(f"Total {money(sum(totals.values()))}")
    return lines
