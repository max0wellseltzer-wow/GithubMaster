"""cron-parse: parse standard 5-field cron, compute next/previous runs, explain, lint.

Pure stdlib. Fields: minute hour day-of-month month day-of-week, with *, lists,
ranges, steps, JAN-DEC / SUN-SAT names (any case), DOW 7 = Sunday, and the
@hourly/@daily/@midnight/@weekly/@monthly/@yearly/@annually macros.

Day rule (Vixie cron, as implemented by cron/cronie): if the DOM field or the DOW
field STARTS WITH '*', a day must match both; otherwise (both restricted) a day
matches if EITHER matches. So '0 0 13 * FRI' fires every 13th and every Friday,
while '0 0 */2 * FRI' fires only on odd-numbered Fridays (leading '*' -> AND).

Times are naive or UTC-aware datetimes; other offsets are rejected. Local time
zones and DST transitions are OUT OF SCOPE: convert to UTC (or a naive wall clock
with no DST) yourself.

    python cron.py --selftest
    python cron.py "*/15 9-17 * * MON-FRI" [--from 2026-10-15T08:00] [-n 5]
"""
import calendar
import datetime as _dt
import random
import re
import sys

MONTHS = ["JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"]
DOWS = ["SUN", "MON", "TUE", "WED", "THU", "FRI", "SAT"]
DOW_LONG = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"]
MONTH_LONG = list(calendar.month_name)[1:]
# name, lo, hi, name table (value = index + offset)
FIELDS = [("minute", 0, 59, None, 0), ("hour", 0, 23, None, 0), ("day-of-month", 1, 31, None, 0),
          ("month", 1, 12, MONTHS, 1), ("day-of-week", 0, 7, DOWS, 0)]
MACROS = {"@yearly": "0 0 1 1 *", "@annually": "0 0 1 1 *", "@monthly": "0 0 1 * *",
          "@weekly": "0 0 * * 0", "@daily": "0 0 * * *", "@midnight": "0 0 * * *",
          "@hourly": "0 * * * *"}
SEARCH_YEARS = 400  # one full Gregorian cycle: if it never fires in 400 years it never fires
_ONE_MIN = _dt.timedelta(minutes=1)


class CronError(ValueError):
    pass


def _num(tok, field):
    name, lo, hi, names, off = field
    if names and tok.upper() in names:
        return names.index(tok.upper()) + off
    if not re.fullmatch(r"\d+", tok):
        raise CronError(f"{name}: {tok!r} is not a number" + (" or name" if names else ""))
    v = int(tok)
    if not lo <= v <= hi:
        raise CronError(f"{name}: {v} outside {lo}-{hi}")
    return v


def _parse_field(text, field):
    name, lo, hi, names, off = field
    if text == "":
        raise CronError(f"{name}: empty field")
    vals, notes = set(), []
    for tok in text.split(","):
        if tok == "":
            raise CronError(f"{name}: empty list element in {text!r}")
        base, step = tok, 1
        if "/" in tok:
            base, s = tok.split("/", 1)
            if not re.fullmatch(r"\d+", s):
                raise CronError(f"{name}: bad step {s!r}")
            step = int(s)
            if step == 0:
                raise CronError(f"{name}: step 0 in {tok!r}")
        if base == "*":
            a, b = lo, (6 if name == "day-of-week" else hi)
        elif "-" in base:
            sa, sb = base.split("-", 1)
            a, b = _num(sa, field), _num(sb, field)
            if a > b:
                raise CronError(f"{name}: reversed range {base!r}")
        else:
            a = _num(base, field)
            if "/" in tok:   # 'a/s' = a-max/s (cronie accepts; not portable)
                b = 6 if name == "day-of-week" else hi
                notes.append(f"{name} '{tok}' means {a}-{b}/{step}; not every cron accepts this form")
            else:
                b = a
        vals.update(range(a, b + 1, step))
    if name == "day-of-week" and 7 in vals:
        vals.discard(7)
        vals.add(0)
        notes.append("day-of-week 7 = Sunday (accepted, same as 0)")
    return frozenset(vals), notes


class Cron:
    """A parsed 5-field cron expression."""

    def __init__(self, expr):
        if not isinstance(expr, str):
            raise CronError("expression must be a string")
        self.source = expr.strip()
        text = MACROS.get(self.source.lower(), self.source)
        if self.source.lower() == "@reboot":
            raise CronError("@reboot is not a time schedule")
        parts = text.split()
        if len(parts) != 5:
            raise CronError(f"need 5 fields (minute hour dom month dow), got {len(parts)}")
        self.fields = parts
        self.notes = []
        sets = []
        for p, f in zip(parts, FIELDS):
            s, n = _parse_field(p, f)
            sets.append(s)
            self.notes += n
        self.minutes, self.hours, self.doms, self.months, self.dows = sets
        self._min_sorted, self._hour_sorted = sorted(self.minutes), sorted(self.hours)
        self.dom_star = parts[2].startswith("*")
        self.dow_star = parts[4].startswith("*")

    # ---- matching
    def day_ok(self, d):
        dom = d.day in self.doms
        dow = (d.isoweekday() % 7) in self.dows
        return (dom and dow) if (self.dom_star or self.dow_star) else (dom or dow)

    def _match(self, t):
        return (t.month in self.months and t.hour in self.hours and t.minute in self.minutes
                and self.day_ok(t))

    def fires_at(self, t):
        """True if the schedule fires in the minute containing t (seconds ignored)."""
        t, _ = _naive(t)
        return self._match(t)

    # ---- search
    def next(self, after, n=1):
        """The next n run times strictly after `after` (list; shorter if it never fires)."""
        t, tz = _naive(after)
        t = t.replace(second=0, microsecond=0) + _ONE_MIN
        out = []
        while len(out) < n:
            r = self._next_from(t)
            if r is None:
                break
            out.append(r)
            if r.year >= 9999 and r.month == 12 and r.day == 31 and r.hour == 23 and r.minute == 59:
                break
            t = r + _ONE_MIN
        return [x.replace(tzinfo=tz) for x in out]

    def prev(self, before):
        """The latest run time strictly before `before` (None if none within 400 years)."""
        t, tz = _naive(before)
        f = t.replace(second=0, microsecond=0)
        t = f if f < t else f - _ONE_MIN
        r = self._prev_from(t)
        return None if r is None else r.replace(tzinfo=tz)

    def _next_from(self, t):
        stop = min(9999, t.year + SEARCH_YEARS)
        while t.year <= stop:
            if t.month not in self.months:
                if t.month == 12:
                    if t.year >= 9999:
                        return None
                    t = _dt.datetime(t.year + 1, 1, 1)
                else:
                    t = _dt.datetime(t.year, t.month + 1, 1)
                continue
            if not self.day_ok(t):
                t = _day_after(t)
                if t is None:
                    return None
                continue
            if t.hour not in self.hours:
                h = next((h for h in self._hour_sorted if h > t.hour), None)
                if h is None:
                    t = _day_after(t)
                    if t is None:
                        return None
                else:
                    t = t.replace(hour=h, minute=0)
                continue
            if t.minute not in self.minutes:
                m = next((m for m in self._min_sorted if m > t.minute), None)
                if m is None:
                    if t.hour == 23:
                        t = _day_after(t)
                        if t is None:
                            return None
                    else:
                        t = t.replace(hour=t.hour + 1, minute=0)
                else:
                    t = t.replace(minute=m)
                continue
            return t
        return None

    def _prev_from(self, t):
        stop = max(1, t.year - SEARCH_YEARS)
        while t.year >= stop:
            try:
                if t.month not in self.months:
                    t = t.replace(day=1, hour=0, minute=0) - _ONE_MIN
                    continue
                if not self.day_ok(t):
                    t = t.replace(hour=0, minute=0) - _ONE_MIN
                    continue
                if t.hour not in self.hours:
                    h = next((h for h in reversed(self._hour_sorted) if h < t.hour), None)
                    t = t.replace(hour=0, minute=0) - _ONE_MIN if h is None else t.replace(hour=h, minute=59)
                    continue
                if t.minute not in self.minutes:
                    m = next((m for m in reversed(self._min_sorted) if m < t.minute), None)
                    t = t.replace(minute=0) - _ONE_MIN if m is None else t.replace(minute=m)
                    continue
            except OverflowError:
                return None
            return t
        return None

    # ---- words
    def explain(self):
        m, h, dom, mon, dow = self.fields
        simple = lambda f: re.fullmatch(r"\d+(,\d+)*", f) is not None
        if simple(m) and simple(h) and len(self.minutes) * len(self.hours) <= 6:
            times = [f"{hh:02d}:{mm:02d}" for hh in self._hour_sorted for mm in self._min_sorted]
            parts = ["at " + _join(times)]
        else:
            md = "every minute" if m == "*" else _desc(m, "minute", lambda v: f"{v}")
            if m != "*" and not md.startswith("every"):
                md = "at minute " + md
            hd = "" if h == "*" else " during hour " + _desc(h, "hour", lambda v: f"{v}")
            if m != "*" and h == "*" and not md.startswith("every"):
                hd = " of every hour"
            parts = [md + hd]
        dd = _desc(dom, "day", str) if dom != "*" else None
        wd = _desc(dow, "day-of-week", lambda v: DOW_LONG[v % 7]) if dow != "*" else None
        if dd and wd:
            joiner = "and" if (self.dom_star or self.dow_star) else "or"
            parts.append(f"on day-of-month {dd} {joiner.upper()} on {wd}")
        elif dd:
            parts.append(f"on day-of-month {dd}")
        elif wd:
            parts.append(f"on {wd}")
        else:
            parts.append("every day")
        if mon != "*":
            parts.append("in " + _desc(mon, "month", lambda v: MONTH_LONG[v - 1]))
        s = ", ".join(parts)
        return s[0].upper() + s[1:]

    def lint(self):
        """Warnings about common mistakes (list of strings)."""
        m, h, dom, mon, dow = self.fields
        w = list(self.notes)
        if m == "*" and h != "*":
            w.append(f"minute is '*' with hour '{h}': fires every minute ({len(self.minutes)} times) "
                     f"in each matching hour - did you mean '0 {h} ...'?")
        if m == "*" and h == "*":
            w.append("fires every minute (1440 times a day)")
        for f, size, label in ((m, 60, "minute"), (h, 24, "hour")):
            for tok in f.split(","):
                mm = re.fullmatch(r"\*/(\d+)", tok)
                if mm and size % int(mm.group(1)):
                    w.append(f"{label} '{tok}' does not divide {size}: the step restarts each "
                             f"{'hour' if label == 'minute' else 'day'}, so intervals are uneven")
        if dom != "*" and dow != "*":
            if self.dom_star or self.dow_star:
                w.append("day-of-month and day-of-week both restricted but one starts with '*': "
                         "Vixie cron ANDs them (both must match)")
            else:
                w.append("day-of-month and day-of-week both restricted: fires when EITHER matches "
                         "(Vixie OR rule), not only when both do")
        if dom != "*" and len(self.dows) == 7:   # day-of-month alone decides the day
            ok = [(mo, d) for mo in self.months for d in self.doms
                  if d <= (29 if mo == 2 else calendar.monthrange(2001, mo)[1])]
            if not ok:
                w.append("never fires: no chosen month has the chosen day-of-month")
            elif all(mo == 2 and d == 29 for mo, d in ok):
                w.append("fires only on Feb 29, i.e. in leap years")
            elif any(d > 28 for d in self.doms):
                w.append("days 29-31 do not exist in every month: those months are skipped")
        return w


def _desc(field, unit, fmt):
    out = []
    for tok in field.split(","):
        base, step = (tok.split("/", 1) + [None])[:2]
        if base == "*":
            out.append(f"every {step} {unit}s" if step else f"every {unit}")
            continue
        if "-" in base:
            a, b = base.split("-", 1)
            rng = f"{_fmt_val(a, unit, fmt)} through {_fmt_val(b, unit, fmt)}"
            out.append(f"every {step} {unit}s from {rng}" if step else rng)
        else:
            v = _fmt_val(base, unit, fmt)
            out.append(f"every {step} {unit}s starting at {v}" if step else v)
    return _join(out)


def _fmt_val(tok, unit, fmt):
    if unit == "month" and tok.upper() in MONTHS:
        return fmt(MONTHS.index(tok.upper()) + 1)
    if unit == "day-of-week" and tok.upper() in DOWS:
        return fmt(DOWS.index(tok.upper()))
    return fmt(int(tok))


def _join(xs):
    xs = list(xs)
    return xs[0] if len(xs) == 1 else ", ".join(xs[:-1]) + " and " + xs[-1]


def _naive(t):
    if not isinstance(t, _dt.datetime):
        raise TypeError("need a datetime")
    if t.tzinfo is None:
        return t, None
    off = t.utcoffset()
    if off != _dt.timedelta(0):
        raise ValueError(f"only naive or UTC datetimes are supported (got offset {off}); "
                         "convert to UTC first - DST is out of scope")
    return t.replace(tzinfo=None), _dt.timezone.utc


def _day_after(t):
    try:
        return t.replace(hour=0, minute=0) + _dt.timedelta(days=1)
    except OverflowError:
        return None


# convenience functions
def parse(expr):
    return Cron(expr)


def next_runs(expr, after, n=5):
    return (expr if isinstance(expr, Cron) else Cron(expr)).next(after, n)


def prev_run(expr, before):
    return (expr if isinstance(expr, Cron) else Cron(expr)).prev(before)


def fires_at(expr, t):
    return (expr if isinstance(expr, Cron) else Cron(expr)).fires_at(t)


def explain(expr):
    return (expr if isinstance(expr, Cron) else Cron(expr)).explain()


def lint(expr):
    return (expr if isinstance(expr, Cron) else Cron(expr)).lint()


# -------------------------------------------------------------------- selftest
def _gen_field(rng, lo, hi, names=None, name_off=0):
    """Random field text plus its intended value set and star flag, built WITHOUT the parser."""
    def item():
        k = rng.random()
        if k < 0.35:
            v = rng.randint(lo, hi)
            return str(v), {v}
        if k < 0.65:
            a = rng.randint(lo, hi); b = rng.randint(a, hi)
            return f"{a}-{b}", set(range(a, b + 1))
        a = rng.randint(lo, hi); b = rng.randint(a, hi); s = rng.randint(1, max(1, (hi - lo) // 2))
        return f"{a}-{b}/{s}", set(range(a, b + 1, s))
    k = rng.random()
    if k < 0.25:
        return "*", set(range(lo, hi + 1)), True
    if k < 0.40:
        s = rng.randint(2, max(2, (hi - lo + 1) // 2))
        return f"*/{s}", set(range(lo, hi + 1, s)), True
    if names and k < 0.55:
        a = rng.randint(lo, hi); b = rng.randint(a, hi)
        return f"{names[a - name_off].lower() if rng.random() < .5 else names[a - name_off]}-" \
               f"{names[b - name_off]}", set(range(a, b + 1)), False
    txts, vals = [], set()
    for _ in range(rng.randint(1, 3)):
        t, v = item()
        txts.append(t); vals |= v
    return ",".join(txts), vals, False


def _oracle(spec, start, end, n, backward=False):
    """Brute force: walk every minute in [start, end) (or backward), testing the spec.
    Days whose date fails the day predicate are skipped whole - every minute in them fails."""
    mins, hours, doms, months, dows, dstar, wstar = spec

    def day_ok(d):
        if d.month not in months:
            return False
        a, b = d.day in doms, (d.isoweekday() % 7) in dows
        return (a and b) if (dstar or wstar) else (a or b)

    out = []
    if not backward:
        day = start.date()
        while len(out) < n and _dt.datetime.combine(day, _dt.time()) < end:
            if day_ok(day):
                t = _dt.datetime.combine(day, _dt.time())
                for i in range(1440):
                    if t > start and t < end and t.hour in hours and t.minute in mins:
                        out.append(t)
                        if len(out) == n:
                            break
                    t += _ONE_MIN
            day += _dt.timedelta(days=1)
    else:
        day = start.date()
        while len(out) < n and _dt.datetime.combine(day, _dt.time(23, 59)) >= end:
            if day_ok(day):
                t = _dt.datetime.combine(day, _dt.time(23, 59))
                for i in range(1440):
                    if t < start and t >= end and t.hour in hours and t.minute in mins:
                        out.append(t)
                        if len(out) == n:
                            break
                    t -= _ONE_MIN
            day -= _dt.timedelta(days=1)
    return out


def _selftest():
    rng = random.Random("cron/0")
    results = []

    def check(name, ok, detail):
        print(f"{'PASS' if ok else 'FAIL'} {name}: {detail}")
        results.append(ok)

    # 1. next/prev vs brute force over 2 years, 40 random expressions
    agree, n_runs, n_prev, bad = 0, 0, 0, []
    two_years = _dt.timedelta(days=731)
    for i in range(40):
        fm = _gen_field(rng, 0, 59); fh = _gen_field(rng, 0, 23)
        fd = _gen_field(rng, 1, 31); fmo = _gen_field(rng, 1, 12, MONTHS, 1)
        fw = _gen_field(rng, 0, 6, DOWS, 0)
        if i % 4 == 0:   # make some schedules rare: one month, specific days
            v = rng.randint(1, 12); fmo = (str(v), {v}, False)
        expr = " ".join(f[0] for f in (fm, fh, fd, fmo, fw))
        spec = (fm[1], fh[1], fd[1], fmo[1], fw[1], fd[2], fw[2])
        start = _dt.datetime(2020, 1, 1) + _dt.timedelta(seconds=rng.randint(0, 10 * 365 * 86400))
        c = Cron(expr)
        got = [t for t in c.next(start, 5) if t < start + two_years]
        want = _oracle(spec, start, start + two_years, 5)
        p = c.prev(start)
        pw = _oracle(spec, start, start - two_years, 1, backward=True)
        p_ok = (pw == [] and (p is None or p < start - two_years)) or (pw and p == pw[0])
        fa_ok = all(c.fires_at(t) for t in want) and all(
            c.fires_at(t) == bool(_oracle(spec, t - _ONE_MIN, t + _ONE_MIN, 1))
            for t in (start + _dt.timedelta(minutes=rng.randint(0, 10 ** 6)) for _ in range(5)))
        if got == want and p_ok and fa_ok:
            agree += 1
        else:
            bad.append(expr)
        n_runs += len(want); n_prev += bool(pw)
    check("next_prev_vs_bruteforce", agree == 40,
          f"{agree}/40 expressions agree over 2y ({n_runs} next runs, {n_prev} prev runs, fires_at sampled)"
          + (f" bad={bad[:3]}" if bad else ""))

    # 2. DOM/DOW OR semantics (and the leading-'*' AND quirk)
    y0, y1 = _dt.datetime(2025, 12, 31, 23, 59), _dt.datetime(2026, 12, 31, 23, 59)
    runs = [t for t in Cron("0 12 13 * FRI").next(y0, 200) if t <= y1]
    days = [_dt.date(2026, 1, 1) + _dt.timedelta(d) for d in range(365)]
    expect = sum(1 for d in days if d.day == 13 or d.weekday() == 4)
    and_runs = [t for t in Cron("0 12 */2 * FRI").next(y0, 200) if t <= y1]
    and_expect = sum(1 for d in days if d.day % 2 == 1 and d.weekday() == 4)
    check("dom_dow_or_semantics", len(runs) == expect and len(and_runs) == and_expect,
          f"'0 12 13 * FRI' 2026 runs {len(runs)} (13ths OR Fridays = {expect}); "
          f"'0 12 */2 * FRI' {len(and_runs)} (odd-day AND Friday = {and_expect})")

    # 3. month boundaries: day 31 skips short months
    r = [t.date().isoformat() for t in Cron("0 0 31 * *").next(_dt.datetime(2026, 1, 1), 5)]
    exp = ["2026-01-31", "2026-03-31", "2026-05-31", "2026-07-31", "2026-08-31"]
    r2 = Cron("59 23 30 4 *").next(_dt.datetime(2026, 4, 30, 23, 59), 1)
    check("month_boundaries", r == exp and r2 == [_dt.datetime(2027, 4, 30, 23, 59)],
          f"'0 0 31 * *' -> {r}; '59 23 30 4 *' after the run itself -> {r2[0].isoformat()}")

    # 4. leap day
    c = Cron("0 0 29 2 *")
    n1 = c.next(_dt.datetime(2026, 3, 1), 2)
    n2 = c.next(_dt.datetime(2096, 3, 1), 1)
    p1 = c.prev(_dt.datetime(2027, 1, 1))
    ok = (n1 == [_dt.datetime(2028, 2, 29), _dt.datetime(2032, 2, 29)] and n2 == [_dt.datetime(2104, 2, 29)]
          and p1 == _dt.datetime(2024, 2, 29) and any("leap" in w for w in c.lint()))
    check("leap_day_feb29", ok, f"next {[d.date().isoformat() for d in n1]}, after 2096 -> "
                                f"{n2[0].date().isoformat()} (2100 not leap), prev {p1.date().isoformat()}")

    # 5. steps
    s1 = sorted(Cron("*/15 * * * *").minutes); s2 = sorted(Cron("10-50/20 * * * *").minutes)
    s3 = sorted(Cron("0 0-23/6 * * *").hours)
    nx = Cron("10-50/20 * * * *").next(_dt.datetime(2026, 1, 1, 0, 50), 2)
    ok = (s1 == [0, 15, 30, 45] and s2 == [10, 30, 50] and s3 == [0, 6, 12, 18]
          and nx == [_dt.datetime(2026, 1, 1, 1, 10), _dt.datetime(2026, 1, 1, 1, 30)])
    check("step_ranges", ok, f"*/15={s1} 10-50/20={s2} hours 0-23/6={s3} next after 00:50 -> "
                             f"{[t.strftime('%H:%M') for t in nx]}")

    # 6. names and DOW 7
    c = Cron("0 9 * jan,Mar MON-FRI")
    ok = (c.months == {1, 3} and c.dows == {1, 2, 3, 4, 5} and Cron("0 0 * * 7").dows == {0}
          and Cron("0 0 * * 5-7").dows == {5, 6, 0} and Cron("0 0 * * SUN").dows == {0}
          and Cron("0 0 * * 7").next(_dt.datetime(2026, 10, 15), 1) == [_dt.datetime(2026, 10, 18)])
    check("names_and_dow7", ok, f"months={sorted(c.months)} dows={sorted(c.dows)}; "
                                f"'* * * * 7' next Sunday {Cron('0 0 * * 7').next(_dt.datetime(2026, 10, 15))[0].date()}")

    # 7. planted bad input: invalid expressions rejected
    bad_exprs = ["0 0 * * * *", "60 * * * *", "*/0 * * * *", "5-1 * * * *", "* 24 * * *",
                 "* * 0 * *", "* * 32 * *", "* * * 13 *", "* * * * 8", "1,,2 * * * *", "* * * * MON-FOO",
                 "a * * * *", "* * * *", "@reboot", "1-2-3 * * * *", "*/x * * * *"]
    rejected = []
    for e in bad_exprs:
        try:
            Cron(e)
        except CronError:
            rejected.append(e)
    check("invalid_rejected", len(rejected) == len(bad_exprs),
          f"{len(rejected)}/{len(bad_exprs)} rejected" +
          ("" if len(rejected) == len(bad_exprs) else f" accepted {[e for e in bad_exprs if e not in rejected]}"))

    # 8. lint: '* 9 * * *' fires 60 times in hour 9
    day_runs = [t for t in Cron("* 9 * * *").next(_dt.datetime(2026, 1, 1), 100) if t.date() == _dt.date(2026, 1, 1)]
    w1, w0 = lint("* 9 * * *"), lint("0 9 * * *")
    ok = len(day_runs) == 60 and any("60 times" in w for w in w1) and not w0 \
        and any("Sunday" in w for w in lint("0 0 * * 7")) and any("EITHER" in w for w in lint("0 0 13 * 5"))
    check("lint_common_mistakes", ok, f"'* 9 * * *' runs on 2026-01-01: {len(day_runs)}, warns={len(w1)}; "
                                      f"'0 9 * * *' warns={len(w0)}")

    # 9. explain
    e1, e2, e3 = explain("0 9 * * MON-FRI"), explain("*/15 9-17 * * *"), explain("0 0 13 * FRI")
    ok = ("09:00" in e1 and "Monday through Friday" in e1 and "every 15 minutes" in e2.lower()
          and "9 through 17" in e2 and " OR " in e3)
    check("explain_english", ok, f"{e1!r} | {e2!r} | {e3!r}")

    # 10. timezone handling: UTC-aware in -> aware out; other offsets rejected
    utc = _dt.timezone.utc
    r = next_runs("30 14 * * *", _dt.datetime(2026, 10, 15, 15, 0, tzinfo=utc), 1)
    try:
        next_runs("30 14 * * *", _dt.datetime(2026, 10, 15, tzinfo=_dt.timezone(_dt.timedelta(hours=-4))))
        rejected_tz = False
    except ValueError:
        rejected_tz = True
    never = next_runs("0 0 30 2 *", _dt.datetime(2026, 1, 1), 1)
    ok = r == [_dt.datetime(2026, 10, 16, 14, 30, tzinfo=utc)] and rejected_tz and never == [] \
        and any("never fires" in w for w in lint("0 0 30 2 *"))
    check("utc_and_never_fires", ok, f"UTC in -> {r[0].isoformat()}; -04:00 rejected={rejected_tz}; "
                                     f"'0 0 30 2 *' next={never} (400y search)")

    n_ok = sum(results)
    print(f"{'PASS' if n_ok == len(results) else 'FAIL'} summary: {n_ok}/{len(results)} checks")
    return n_ok == len(results)


def main(argv):
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    expr, n, frm = argv[0], 5, _dt.datetime.now(_dt.timezone.utc).replace(second=0, microsecond=0)
    if "-n" in argv:
        n = int(argv[argv.index("-n") + 1])
    if "--from" in argv:
        frm = _dt.datetime.fromisoformat(argv[argv.index("--from") + 1].replace("Z", "+00:00"))
    try:
        c = Cron(expr)
    except CronError as e:
        print(f"invalid: {e}")
        return 2
    print(c.explain())
    for w in c.lint():
        print(f"  warning: {w}")
    for t in c.next(frm, n):
        print(f"  {t.isoformat()}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
