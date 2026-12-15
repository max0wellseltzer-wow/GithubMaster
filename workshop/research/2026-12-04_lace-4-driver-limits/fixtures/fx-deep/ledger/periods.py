"""Calendar helpers for statements: month bounds, calendar quarters and fiscal quarters for a given start month."""
import calendar
from datetime import date


def month_bounds(year, month):
    """First and last day of a calendar month, as ISO date strings."""
    last = calendar.monthrange(year, month)[1]
    return f"{year:04d}-{month:02d}-01", f"{year:04d}-{month:02d}-{last:02d}"


def quarter_of(day):
    """Calendar quarter, 1 to 4, for an ISO date string."""
    month = int(day[5:7])
    return (month - 1) // 3 + 1


def fiscal_quarter(day, start_month=4):
    """Fiscal quarter, 1 to 4, when the fiscal year begins on the first day of start_month."""
    offset = (date.fromisoformat(day).month - start_month) % 12
    return offset // 3 + 1


def fiscal_year(day, start_month=4):
    """Calendar year in which the fiscal year containing day began."""
    d = date.fromisoformat(day)
    return d.year if d.month >= start_month else d.year - 1


def days_between(start, end):
    """Number of days from one ISO date to another; negative when end is earlier."""
    return (date.fromisoformat(end) - date.fromisoformat(start)).days


def year_months(year):
    """The twelve (first, last) ISO date pairs for a calendar year, January first."""
    return [month_bounds(year, month) for month in range(1, 13)]
