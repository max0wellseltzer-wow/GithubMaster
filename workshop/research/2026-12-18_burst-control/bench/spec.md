# dur.py
Write `parse(s: str) -> int` in dur.py: a duration like "1h30m", "2d", "45s", "1d 2h 3m 4s" to seconds.
Units: d (86400), h, m, s. Spaces between parts are allowed. Each unit at most once, in order d h m s.
Raise ValueError for: empty or blank text, a number with no unit, an unknown unit, a unit twice, units out of order,
negative or fractional numbers.
