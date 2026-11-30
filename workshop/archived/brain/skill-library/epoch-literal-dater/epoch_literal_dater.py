"""epoch_literal_dater.py - decode every Unix-time integer in code, chains or a diff and check it against the date
written next to it. Pure stdlib (re, ast, tokenize, json, datetime).

    python epoch_literal_dater.py PATH [PATH ...] [--fail-only] [--json] [--week-anchor thu|mon]
    git diff --cached -U3 | python epoch_literal_dater.py --diff -      # added lines only (pre-commit, review)
    python epoch_literal_dater.py --diff change.patch
    python epoch_literal_dater.py --selftest

A literal is any integer (or a constant sum such as `1791504000 + 31 * 60`) that decodes to 2000-2100 as seconds,
milliseconds, microseconds or nanoseconds. Its label is the date written near it, strongest first:
  comment   the same line's comment (its dates are alternatives; `one year before D` is resolved)
  name      END_2026_11_07, cutoff_20261107
  sibling   a JSON key with the same stem holding an ISO date (cutoff_ts next to cutoff_utc)
  line      in prose or markdown: the date nearest it on the same line
  near      strings and whole-line comments within 2 lines    docstring  the enclosing def/class docstring
Dates read: YYYY-MM-DD[ time zone], YYYY/MM/DD, `Nov 7, 2026`, `7 November 2026` (never D.M.YYYY or M/D/YYYY).
A strong label (comment, name, sibling, line) must match; of the weak ones (near, docstring) one matching is enough.
A label over a year off (not the same month-day, no time of day) counts only when the name or comment names a time
(ts, utc, cutoff, end, bar, seal, ...): `MAX_BYTES = 2_000_000_000  # raised 2026-11-05` is UNDATED with a note.
Not read: float literals (1762473600.0), negative ones (-1762473600 is 1914), numbers inside .py strings.

Statuses (exit 1 on any MISMATCH or NOT_ALIGNED):
  MATCH        the decoded instant is the labelled day (or the labelled instant, when the label carries a time)
  MISMATCH     with a signed gap in days, sub-flagged OFF_BY_ONE_YEAR (365/366 days, or same month-day in another
               year), OFF_BY_TZ (under 1 day), UNIT (the name or comment says seconds and the value is ms, ...)
  UNDATED      no label: the decoded date is printed for a human. Never a pass.
  NOT_ALIGNED  labelled 00:00 UTC but not on the day grid, or labelled a weekly bar/open but off the week grid
               (epoch-aligned Thursday 00:00 UTC, Kraken interval 10080; --week-anchor mon for Monday-open weeks)
Findings are places to look; read each one.
"""
from __future__ import annotations

import argparse
import ast
import datetime as dt
import io
import json
import re
import sys
import tempfile
import tokenize
from dataclasses import dataclass, field
from pathlib import Path

UTC = dt.timezone.utc
DAY, WEEK = 86400, 7 * 86400
LO, HI = 946684800, 4102444800                                   # 2000-01-01 .. 2100-01-01 in seconds
UNITS = (("s", 1), ("ms", 10**3), ("us", 10**6), ("ns", 10**9))
ANCHORS = {"thu": 0, "mon": 4 * DAY}                             # 1970-01-01 was a Thursday
FAILING = ("MISMATCH", "NOT_ALIGNED")
NEAR = 2
PROSE_REACH = 80                                                 # characters between a number and its prose date

ISO_RE = re.compile(r"(?<!\d)(20\d\d|2100)-(0[1-9]|1[0-2])-(0[1-9]|[12]\d|3[01])"
                    r"(?:[T ](\d\d):(\d\d)(?::(\d\d)(?:\.\d+)?)?)?(?:\s*(Z|UTC|GMT|[+-]\d\d:?\d\d))?(?!\d)")
NAME_DATE_RE = re.compile(r"(?<!\d)(20\d\d)[_-]?(0[1-9]|1[0-2])[_-]?(0[1-9]|[12]\d|3[01])(?!\d)")
MONTHS = "Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|June?|July?|Aug(?:ust)?|Sep(?:t(?:ember)?)?|Oct(?:ober)?" \
         "|Nov(?:ember)?|Dec(?:ember)?"
OTHER_DATE_RES = (                                               # unambiguous non-ISO forms, read as date-only labels
    ("ymd", re.compile(r"(?<![\w/.])(20\d\d|2100)/(0?[1-9]|1[0-2])/(0?[1-9]|[12]\d|3[01])(?![\w/])")),
    ("mdy", re.compile(rf"\b({MONTHS})\.?\s+([1-9]|[12]\d|3[01])(?:st|nd|rd|th)?,?\s+(20\d\d|2100)(?!\d)")),
    ("dmy", re.compile(rf"(?<![\d.])([1-9]|0[1-9]|[12]\d|3[01])(?:st|nd|rd|th)?\s+({MONTHS})\.?,?\s+(20\d\d|2100)(?!\d)")),
)
AMBIG_DATE_RE = re.compile(r"(?<![\w./])\d{1,2}[./]\d{1,2}[./](?:20\d\d|2100)(?![\w/])")   # 07.11.2026: D.M or M.D?
COUNT_WORDS = {w: i for i, w in enumerate("zero one two three four five six seven eight nine ten eleven twelve".split())}
COUNT_WORDS.update(a=1, an=1)
REL_RE = re.compile(r"\b(\d{1,4}|" + "|".join(COUNT_WORDS) + r")\s+(day|week|month|year)s?\s+"
                    r"(before|after|prior to|earlier than|later than|from|since|ahead of)\s*$", re.I)
# A claim that the literal IS a weekly bar's open: noun forms only ("weekly bar", "week open", WEEK_OPEN_TS), never
# "the week opened 2026-11-05"; a phrase followed by a different date is about that date, not the literal.
WEEKLY_RE = re.compile(r"week(?:ly)?[ _-]?(?:bar|candle|open|start)(?![a-z])", re.I)
NUM_RE = re.compile(r"(?<![\w.])(\d(?:_?\d){8,18})((?:\s*[-+*]\s*\d(?:_?\d)*(?![\w.]))*)(?![\w.])")
# Words that say a number is a time. Without one, a label more than a year off (and not the same month-day) is taken
# to be a dated note about something else: `MAX_BYTES = 2_000_000_000  # raised 2026-11-05` is UNDATED, not MISMATCH.
TIME_NAME_TOKENS = set("t ts utc gmt unix epoch time timestamp cutoff end start begin seal sealed bar candle open close "
                       "expiry expires deadline until since before after at from to week weekly day daily date s sec "
                       "secs ms us ns millis micros nanos".split())
TIME_TEXT_RE = re.compile(r"\b(?:utc|gmt|unix|epoch|timestamps?|cutoffs?|seal(?:ed|ing)?|bars?|candles?|expir\w*|"
                          r"deadlines?|midnight|window|start|end|weekly|week|seconds|secs|milli\w*|micro\w*|nano\w*)\b",
                          re.I)
FAR_DAYS = 366
NAME_BEFORE_RE = re.compile(r"""["']?([A-Za-z_][\w.]*)["']?\s*(?::|=|\+=|-=|==|<=?|>=?)\s*\(?\s*$""")
STEM_RE = re.compile(r"(?:_(?:utc|ts|unix|epoch|s|sec|secs|ms|us|ns|iso|at|time|date|str|text|human))+$", re.I)


def _unit_hint(text: str | None) -> str | None:
    if not text:
        return None
    t = text.lower()
    for unit, pat in (("ms", r"(?:^|_)(?:ms|msec|millis)$|\bmilliseconds?\b|\b(?:unix|epoch|in) ms\b"),
                      ("us", r"(?:^|_)(?:us|micros)$|\bmicroseconds?\b"),
                      ("ns", r"(?:^|_)(?:ns|nanos)$|\bnanoseconds?\b"),
                      ("s", r"\w_s$|(?:^|_)(?:sec|secs|seconds)$|\b(?:unix|epoch|in) (?:seconds|secs?)\b")):
        if re.search(pat, t):
            return unit
    return None


def _names_a_time(name: str | None, texts) -> bool:
    toks = [t.lower() for t in re.split(r"[_\W\d]+|(?<=[a-z])(?=[A-Z])", name or "") if t]
    return any(t in TIME_NAME_TOKENS or t[:-1] in TIME_NAME_TOKENS for t in toks) or \
        any(TIME_TEXT_RE.search(t or "") for t in texts)


def decode(v: int) -> tuple[str, int, int] | None:
    """-> (unit, whole seconds, sub-second remainder in that unit) if v is an instant in 2000-2100, else None."""
    if isinstance(v, bool) or not isinstance(v, int):
        return None
    for name, f in UNITS:
        if LO * f <= v < HI * f:
            return name, v // f, v % f
    return None


@dataclass
class Label:
    date: dt.date
    time: tuple[int, int, int] | None
    offset: int                      # seconds east of UTC
    text: str
    source: str

    def instant(self) -> int:
        h, m, s = self.time or (0, 0, 0)
        return int(dt.datetime(self.date.year, self.date.month, self.date.day, h, m, s, tzinfo=UTC).timestamp()) \
            - self.offset


def _shift(d: dt.date, n: int, unit: str) -> dt.date:
    if unit in ("day", "week"):
        return d + dt.timedelta(days=n * (7 if unit == "week" else 1))
    months = d.month - 1 + n * (12 if unit == "year" else 1)
    y, mo = d.year + months // 12, months % 12 + 1
    for day in (d.day, 30, 29, 28):
        try:
            return dt.date(y, mo, min(d.day, day))
        except ValueError:
            continue
    raise ValueError(d)


def _relative(text: str, start: int, lab: Label) -> Label:
    """`one year before 2026-11-07` labels 2025-11-07, not 2026-11-07: resolve a counted offset written before it."""
    m = REL_RE.search(text[:start])
    if not m:
        return lab
    cnt, unit, word = m.group(1).lower(), m.group(2).lower(), m.group(3).lower()
    n = int(cnt) if cnt.isdigit() else COUNT_WORDS[cnt]
    sign = -1 if word in ("before", "prior to", "earlier than") else 1
    try:
        return Label(_shift(lab.date, sign * n, unit), lab.time, lab.offset, text[m.start():start] + lab.text,
                     lab.source)
    except (ValueError, OverflowError):
        return lab


def _iso_labels(text: str, source: str) -> list[tuple[int, Label]]:
    """Dates in text: ISO YYYY-MM-DD (with an optional time and zone), YYYY/MM/DD, `Nov 7, 2026`, `7 November 2026`.
    D.M.YYYY and M/D/YYYY forms are ambiguous and are NOT read (judge() notes them)."""
    out = []
    for kind, rx in OTHER_DATE_RES:
        for m in rx.finditer(text or ""):
            g = m.groups()
            y, mo, d = (g[0], g[1], g[2]) if kind == "ymd" else (g[2], g[0], g[1]) if kind == "mdy" else (g[2], g[1], g[0])
            if not mo.isdigit():
                mo = [x[:3] for x in "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()].index(mo[:3]) + 1
            try:
                lab = Label(dt.date(int(y), int(mo), int(d)), None, 0, m.group(0).strip(), source)
            except ValueError:
                continue
            if re.search(r"\bmidnight\b", text, re.I):
                lab.time = (0, 0, 0)
            out.append((m.start(), _relative(text, m.start(), lab)))
    for m in ISO_RE.finditer(text or ""):
        y, mo, d, hh, mm, ss, tz = m.groups()
        try:
            date = dt.date(int(y), int(mo), int(d))
        except ValueError:
            continue
        tm = (int(hh), int(mm), int(ss or 0)) if hh else None
        if tm is None and re.search(r"\bmidnight\b", text, re.I):
            tm = (0, 0, 0)
        off = 0
        if tz and tz[0] in "+-":
            z = tz.replace(":", "")
            off = (1 if z[0] == "+" else -1) * (int(z[1:3]) * 3600 + int(z[3:5]) * 60)
        out.append((m.start(), _relative(text, m.start(), Label(date, tm, off, m.group(0).strip(), source))))
    return sorted(out, key=lambda r: r[0])


def _name_label(name: str | None) -> Label | None:
    m = NAME_DATE_RE.search(name or "")
    if not m:
        return None
    try:
        return Label(dt.date(*map(int, m.groups())), None, 0, name, "name")
    except ValueError:
        return None


@dataclass
class Finding:
    path: str
    line: int
    expr: str
    value: int
    unit: str
    status: str
    sub: str = ""
    label: str = ""
    source: str = ""
    gap_days: float | None = None
    grid: list[str] = field(default_factory=list)
    note: str = ""

    def decoded(self) -> str:
        u, s, r = decode(self.value)
        frac = f".{r:0{len(str(dict(UNITS)[u])) - 1}d}" if r else ""
        return dt.datetime.fromtimestamp(s, UTC).strftime("%Y-%m-%dT%H:%M:%S") + frac + "Z"

    def text(self) -> str:
        st = self.status + (f"/{self.sub}" if self.sub else "")
        g = "" if self.gap_days is None else f"  gap {self.gap_days:+g}d"
        lab = f'  label {self.source} "{self.label}"' if self.label else ""
        return (f"{self.path}:{self.line}: {st:<28} {self.expr} = {self.decoded()} ({self.unit}){lab}{g}"
                f"  grid {','.join(self.grid) or 'none'}" + (f"  [{self.note}]" if self.note else ""))


def classify(secs: int, lab: Label) -> tuple[str, str, float]:
    """-> (status, sub, signed gap in days) of a decoded instant against one label."""
    dec = dt.datetime.fromtimestamp(secs, UTC)
    delta = secs - lab.instant()
    if lab.time is None:
        if dec.date() == lab.date:
            return "MATCH", "", 0
        gap = float((dec.date() - lab.date).days)
        tz = -14 * 3600 <= delta < 0 or DAY <= delta < DAY + 14 * 3600
    else:
        if delta == 0:
            return "MATCH", "", 0
        gap = round(delta / DAY, 4)
        if abs(delta) < DAY and lab.time == (0, 0, 0) and dec.date() == lab.date and lab.offset == 0:
            return "NOT_ALIGNED", "DAY_GRID", gap
        tz = abs(delta) < DAY
    if tz:
        return "MISMATCH", "OFF_BY_TZ", gap
    if (dec.month, dec.day) == (lab.date.month, lab.date.day) and dec.year != lab.date.year \
            or round(abs(gap)) in (365, 366) and abs(abs(gap) - round(abs(gap))) < 1:
        return "MISMATCH", "OFF_BY_ONE_YEAR", gap
    return "MISMATCH", "", gap


RANK = {"MATCH": 0, "UNDATED": 0, "NOT_ALIGNED": 1, "MISMATCH": 2}


def _comment_label(comment: str, k: int, n: int) -> tuple[list, list[Label]]:
    """(strong, weak) labels from a line's comment for the k-th of n literals on it: by position when it lists one
    date per literal (`A, B = 1775001600, 1782777600  # 2026-04-01 and 2026-06-30`); else its dates are ONE strong
    label for the first literal that any of them satisfies (`END = ...  # window 2025-11-07 to 2026-11-07`), and its
    first date is only a weak hint for the others (`range(a, a + 90 * 86_400)  # 2025-01-01 onward`)."""
    labs = [x for _, x in _iso_labels(comment, "comment")]
    if n > 1 and len(labs) >= n:
        return [labs[k]], []
    if k:
        return [], labs[:1]
    distinct = list({(x.date, x.time, x.offset): x for x in labs}.values())
    return ([distinct] if len(distinct) > 1 else labs[:1]), []


def judge(path, line, expr, value, strong, weak, hint_texts, claim_texts, anchor="thu", time_texts=()) -> Finding:
    unit, secs, _ = decode(value)
    f = Finding(path, line, expr, value, unit, "UNDATED")
    if secs % DAY == 0:
        f.grid.append("day")
    if (secs - ANCHORS[anchor]) % WEEK == 0:
        f.grid.append(f"week-{anchor}")
    def best(labels):                    # the label of a group (one comment's dates) that the literal fits best
        return min(((classify(secs, lb), lb) for lb in labels), key=lambda r: (RANK[r[0][0]], abs(r[0][2])))
    if strong:
        worst = max((best(lb if isinstance(lb, list) else [lb]) for lb in strong),
                    key=lambda r: (RANK[r[0][0]], abs(r[0][2])))
    elif weak:
        worst = best(weak)
        if worst[0][0] != "MATCH" and worst[0][1] != "OFF_BY_ONE_YEAR":   # a nearby date about something else
            f.note = f'nearby {worst[1].source} date "{worst[1].text}" is {worst[0][2]:+g}d away: read it'
            worst = None
    else:
        worst = None
    if worst and worst[0][0] == "MISMATCH" and not worst[0][1] and abs(worst[0][2]) > FAR_DAYS \
            and worst[1].time is None and not _names_a_time(hint_texts[0], [*hint_texts[1:], *time_texts]):
        f.note = (f'{worst[1].source} date "{worst[1].text}" is {worst[0][2]:+g}d away and nothing names it a time '
                  f'(no ts/utc/cutoff/end/bar... word): a count or limit beside a dated note? read it')
        worst = None
    if worst:
        (f.status, f.sub, gap), lb = worst
        f.label, f.source, f.gap_days = lb.text, lb.source, gap
    hint = next((h for h in map(_unit_hint, hint_texts) if h), None)
    if hint and hint != unit:
        f.status, f.sub = "MISMATCH", "+".join(x for x in (f.sub, "UNIT") if x)
        f.note = f"labelled {hint}, value is {unit}"
    if f.status == "UNDATED":
        amb = next((m.group(0) for t in claim_texts for m in AMBIG_DATE_RE.finditer(t or "")), None)
        if amb:
            f.note = (f.note + "; " if f.note else "") + f'"{amb}" is not read (D.M or M.D?): write YYYY-MM-DD'
    dec_day = dt.datetime.fromtimestamp(secs, UTC).date()

    def weekly_claim(t):
        for m in WEEKLY_RE.finditer(t or ""):
            after = _iso_labels(t[m.end():m.end() + 30], "x")
            if not (after and after[0][0] <= 8 and after[0][1].date != dec_day):   # "week open was 2026-11-05"
                return True
        return False
    if any(weekly_claim(t) for t in claim_texts) and f"week-{anchor}" not in f.grid:
        if f.status in ("MATCH", "UNDATED", "NOT_ALIGNED"):
            f.status, f.sub = "NOT_ALIGNED", "WEEK_GRID"
        f.note = (f.note + "; " if f.note else "") + f"labelled a weekly bar, off the {anchor} week grid"
    return f


def _const_int(node: ast.AST, need_big: bool = True) -> int | None:
    leaves: list[int] = []

    def ev(n):
        if isinstance(n, ast.Constant) and type(n.value) is int:
            leaves.append(n.value)
            return n.value
        if isinstance(n, ast.UnaryOp) and isinstance(n.op, ast.USub):
            v = ev(n.operand)
            return None if v is None else -v
        if isinstance(n, ast.BinOp) and isinstance(n.op, (ast.Add, ast.Sub, ast.Mult)):
            a, b = ev(n.left), ev(n.right)
            if a is None or b is None:
                return None
            return a + b if isinstance(n.op, ast.Add) else a - b if isinstance(n.op, ast.Sub) else a * b
        return None
    v = ev(node)
    return v if v is not None and (not need_big or any(abs(x) >= 10**8 for x in leaves)) else None


def _target_name(t: ast.AST) -> str | None:
    if isinstance(t, ast.Name):
        return t.id
    if isinstance(t, ast.Attribute):
        return t.attr
    if isinstance(t, ast.Subscript) and isinstance(t.slice, ast.Constant) and isinstance(t.slice.value, str):
        return t.slice.value
    return None


def _name_of(node, parents) -> str | None:
    cur = node
    for _ in range(8):
        p = parents.get(cur)
        if p is None:
            return None
        if isinstance(p, ast.Assign):
            return _target_name(p.targets[0])
        if isinstance(p, (ast.AnnAssign, ast.AugAssign)):
            return _target_name(p.target)
        if isinstance(p, ast.keyword):
            return p.arg
        if isinstance(p, ast.Dict):
            for k, v in zip(p.keys, p.values):
                if v is cur and isinstance(k, ast.Constant) and isinstance(k.value, str):
                    return k.value
            return None
        if isinstance(p, ast.Compare):
            for o in [p.left, *p.comparators]:
                if o is not cur and _target_name(o):
                    return _target_name(o)
        if isinstance(p, ast.stmt):
            return None
        cur = p
    return None


def scan_python(path: str, src: str, anchor: str = "thu") -> list[Finding]:
    try:
        tree = ast.parse(src)
    except SyntaxError:
        return scan_lines(path, [(i, t, True) for i, t in enumerate(src.splitlines(), 1)], "py", anchor)
    lines = src.splitlines()
    parents = {c: p for p in ast.walk(tree) for c in ast.iter_child_nodes(p)}
    comments: dict[int, str] = {}
    try:
        for tok in tokenize.generate_tokens(io.StringIO(src).readline):
            if tok.type == tokenize.COMMENT:
                comments[tok.start[0]] = tok.string.lstrip("#").strip()
    except (tokenize.TokenError, IndentationError, SyntaxError):
        pass
    strings = [(n.lineno, n.end_lineno or n.lineno, n.value) for n in ast.walk(tree)
               if isinstance(n, ast.Constant) and isinstance(n.value, str)]
    cands, skip = [], set()
    for n in ast.walk(tree):                                       # breadth first: a whole sum before its parts
        if id(n) in skip or not isinstance(n, (ast.BinOp, ast.Constant, ast.UnaryOp)):
            continue
        v = _const_int(n)
        if v is not None and isinstance(n, ast.UnaryOp) and not decode(v):
            skip.update(id(d) for d in ast.walk(n))                # -1762473600 is 1914, not 2025-11-07
            continue
        if v is None or not decode(v):
            continue
        skip.update(id(d) for d in ast.walk(n))
        cands.append((n, v))
    out = []
    for n, v in cands:
        l0, l1 = n.lineno, n.end_lineno or n.lineno
        row = sorted((c.col_offset for c, _ in cands if c.lineno == l0))
        k, nrow = row.index(n.col_offset), len(row)
        own = [comments[i] for i in range(l0, l1 + 1) if i in comments and not lines[i - 1].lstrip().startswith("#")]
        name = _name_of(n, parents)
        strong, weak = [], []
        for c in own:
            st, wk = _comment_label(c, k, nrow)
            strong, weak = strong + st, weak + wk
        if _name_label(name):
            strong.append(_name_label(name))
        for i in range(l0 - NEAR, l1 + NEAR + 1):
            if i in comments and 0 < i <= len(lines) and lines[i - 1].lstrip().startswith("#"):
                weak += [x for _, x in _iso_labels(comments[i], "near")]
        for a, b, s in strings:
            if a <= l1 + NEAR and b >= l0 - NEAR:
                weak += [x for _, x in _iso_labels(s, "near")]
        p = parents.get(n)
        while p is not None and not isinstance(p, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            p = parents.get(p)
        if p is not None and ast.get_docstring(p):
            weak += [x for _, x in _iso_labels(ast.get_docstring(p), "docstring")]
        expr = ast.get_source_segment(src, n) or str(v)
        out.append(judge(path, l0, expr, v, strong, weak, [name, *own], [name, *own], anchor))
    return out


def _split_comment(text: str) -> tuple[str, str]:
    try:
        for tok in tokenize.generate_tokens(io.StringIO(text).readline):
            if tok.type == tokenize.COMMENT:
                return text[:tok.start[1]], tok.string.lstrip("#").strip()
    except (tokenize.TokenError, IndentationError, SyntaxError):
        i = text.find(" #")
        if i >= 0:
            return text[:i], text[i + 2:].strip()
    return text, ""


def scan_lines(path: str, rows: list[tuple[int, str, bool]], kind: str = "text", anchor: str = "thu") -> list[Finding]:
    """rows = (line number, text, is_subject). Only subject lines are reported; every row can label a neighbour."""
    out = []
    for idx, (ln, text, subject) in enumerate(rows):
        if not subject:
            continue
        code, comment = _split_comment(text) if kind == "py" else (text, "")
        nums = list(NUM_RE.finditer(code))
        for k, m in enumerate(nums):
            if re.search(r"(?:^|[^\w)\]\s])\s*-$", code[:m.start()]):   # unary minus: -1762473600 is 1914
                continue
            expr = (m.group(1) + m.group(2)).strip()
            try:
                v = _const_int(ast.parse(expr, mode="eval").body, need_big=False)
            except SyntaxError:
                v = None
            if v is None or not decode(v):
                v, expr = int(m.group(1)), m.group(1)
                if not decode(v):
                    continue
            nm = NAME_BEFORE_RE.search(code[:m.start()])
            name = nm.group(1) if nm else None
            strong, weak = [], []
            if comment:
                st, wk = _comment_label(comment, k, len(nums))
                strong, weak = strong + st, weak + wk
                weak += [x for _, x in _iso_labels(code, "near")]
            else:
                same = _iso_labels(code, "line")
                tok = re.findall(r"\S*$", code[:m.start()])[0] + re.match(r"\S*", code[m.end():]).group(0)
                if same:
                    pos, lab = min(same, key=lambda r: abs(r[0] - m.start()))
                    far = abs(pos - m.start()) > PROSE_REACH
                    if far or "/" in tok or (nm and pos < nm.start()):   # far off; a path or URL; another field's
                        weak += [x for _, x in same]
                    else:
                        strong.append(lab)
            if _name_label(name):
                strong.append(_name_label(name))
            for j in range(max(0, idx - NEAR), min(len(rows), idx + NEAR + 1)):
                if rows[j][0] != ln and abs(rows[j][0] - ln) <= NEAR:
                    weak += [x for _, x in _iso_labels(rows[j][1], "near")]
            out.append(judge(path, ln, expr, v, strong, weak, [name, comment], [name, comment], anchor,
                             () if comment else (code,)))
    return out


def _json_items(obj, key=None, parent=None):
    if isinstance(obj, dict):
        for k, v in obj.items():
            yield from _json_items(v, k, obj)
    elif isinstance(obj, list):
        for v in obj:
            yield from _json_items(v, key, parent)
    elif (type(obj) is int or isinstance(obj, str)) and key is not None:
        yield key, obj, parent


def _stem(k: str) -> str:
    return STEM_RE.sub("", k)


def _json_findings(path, obj, line_of, anchor) -> list[Finding]:
    out = []
    for key, v, parent in _json_items(obj):
        if isinstance(v, str):                                     # prose inside a record: "cutoff 1762473600, which is"
            if NUM_RE.search(v):
                for f in scan_lines(path, [(0, v, True)], "text", anchor):
                    f.line, f.expr = line_of(key, f.value), f"{key}: ...{f.expr}..."
                    out.append(f)
            continue
        if not decode(v):
            continue
        strong = [lb for lb in [_name_label(key)] if lb]
        for k2, v2 in (parent or {}).items():
            if k2 != key and isinstance(v2, str) and ISO_RE.match(v2.strip()) and \
                    (_stem(k2) == _stem(key) or k2.startswith(key + "_")):
                strong += [x for _, x in _iso_labels(v2, f"sibling {k2}")][:1]
        out.append(judge(path, line_of(key, v), f"{key}: {v}", v, strong, [], [key], [key], anchor))
    return out


def scan_json_text(path: str, src: str, jsonl: bool, anchor: str = "thu") -> list[Finding]:
    out = []
    if jsonl:
        for i, line in enumerate(src.splitlines(), 1):
            if not line.strip():
                continue
            try:
                out += _json_findings(path, json.loads(line), lambda k, v, i=i: i, anchor)
            except ValueError:
                out += scan_lines(path, [(i, line, True)], "text", anchor)
        return out
    try:
        obj = json.loads(src)
    except ValueError:
        return scan_lines(path, [(i, t, True) for i, t in enumerate(src.splitlines(), 1)], "text", anchor)

    def line_of(k, v):
        if not isinstance(v, int):
            return 0
        m = re.search(rf'"{re.escape(k)}"\s*:\s*\[?[^\]]*?(?<!\d){v}(?!\d)', src) or re.search(rf"(?<!\d){v}(?!\d)", src)
        return src.count("\n", 0, m.start()) + 1 if m else 0
    return _json_findings(path, obj, line_of, anchor)


def scan_file(p: Path, anchor: str = "thu") -> list[Finding]:
    src = p.read_text(encoding="utf-8", errors="replace")
    if p.suffix == ".py":
        return scan_python(str(p), src, anchor)
    if p.suffix in (".json", ".jsonl"):
        return scan_json_text(str(p), src, p.suffix == ".jsonl", anchor)
    return scan_lines(str(p), [(i, t, True) for i, t in enumerate(src.splitlines(), 1)], "text", anchor)


def scan_diff(text: str, anchor: str = "thu") -> list[Finding]:
    """A unified diff: only ADDED lines are reported; context lines in the same hunk can label them."""
    out, path, rows, old_left, new_left, ln = [], None, [], 0, 0, 0

    def flush():
        if not rows or path is None or not any(r[2] for r in rows):
            return []
        suf = Path(path).suffix
        if suf == ".jsonl":
            res = []
            for n, t, add in rows:
                for f in scan_json_text(path, t, True, anchor) if add else []:
                    f.line = n
                    res.append(f)
            return res
        return scan_lines(path, list(rows), "py" if suf == ".py" else "text", anchor)

    for raw in text.splitlines():
        if old_left > 0 or new_left > 0:
            tag, body = raw[:1], raw[1:]
            if tag == "+":
                rows.append((ln, body, True))
                ln, new_left = ln + 1, new_left - 1
            elif tag == " " or raw == "":
                rows.append((ln, body, False))
                ln, new_left, old_left = ln + 1, new_left - 1, old_left - 1
            elif tag == "-":
                old_left -= 1
            continue
        if raw.startswith("+++ "):
            out += flush()
            rows = []
            p = raw[4:].split("\t")[0].strip()
            path = None if p == "/dev/null" else (p[2:] if p.startswith("b/") else p)
        elif raw.startswith("@@"):
            out += flush()
            rows = []
            m = re.match(r"@@ -\d+(?:,(\d+))? \+(\d+)(?:,(\d+))? @@", raw)
            if m:
                old_left = int(m.group(1) if m.group(1) is not None else 1)
                ln, new_left = int(m.group(2)), int(m.group(3) if m.group(3) is not None else 1)
    out += flush()
    return out


def lint_source(path: str, src: str) -> list[tuple[str, str, int, str]]:
    """The proposed TC-EPOCHLABEL rule, in time-semantics-contract's lint tuple shape (failures only)."""
    return [("TC-EPOCHLABEL", f.path, f.line, f.text().split(": ", 1)[1])
            for f in scan_python(path, src) if f.status in FAILING]


def _walk(paths: list[Path]):
    for p in paths:
        if p.is_dir():
            for q in sorted(p.rglob("*")):
                if q.suffix in (".py", ".json", ".jsonl", ".md") and q.is_file() and \
                        not any(part in (".git", "__pycache__", "node_modules", ".venv") for part in q.parts):
                    yield q
        else:
            yield p


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("paths", nargs="*", type=Path)
    ap.add_argument("--diff", help="a unified diff file, or - for stdin; only added lines are checked")
    ap.add_argument("--fail-only", action="store_true", help="print MISMATCH and NOT_ALIGNED only")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--week-anchor", choices=sorted(ANCHORS), default="thu")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        return _selftest()
    if not a.paths and not a.diff:
        ap.print_help()
        return 2
    found = []
    if a.diff:
        found += scan_diff(sys.stdin.read() if a.diff == "-" else Path(a.diff).read_text(encoding="utf-8"),
                           a.week_anchor)
    for p in _walk(a.paths):
        found += scan_file(p, a.week_anchor)
    shown = [f for f in found if f.status in FAILING] if a.fail_only else found
    if a.json:
        print(json.dumps([{**f.__dict__, "decoded": f.decoded()} for f in shown], indent=1))
    else:
        for f in shown:
            print(f.text())
        counts = {s: sum(f.status == s for f in found) for s in ("MATCH", "UNDATED", "MISMATCH", "NOT_ALIGNED")}
        print("summary " + " ".join(f"{k}={v}" for k, v in counts.items()), file=sys.stderr)
    return 1 if any(f.status in FAILING for f in found) else 0


# ------------------------------------------------------------------------------------------------ selftest
# Verbatim from the record (wild/runs/2026-11-07/, tv-lens/lens/synth.py): the two lines that scored H-TREND-1R on
# chain seqs 4 and 5 with a cutoff one year early, the line that corrected it on seq 6, and the sum form.
BAD_V2 = "cutoff = 1762473600              # 2026-11-07 00:00 UTC: the last complete week before 2026-11-07, as sealed"
BAD_V1 = "cutoff = 1762473600  # 2026-11-07 00:00 UTC: weeks whose bar opened before the sealing day"
GOOD_END = "END = 1794009600                                   # 2026-11-07 00:00 UTC"
SYNTH = "END_S = 1791504000 + 31 * 60          # 2026-10-09T00:31:00Z: a run time inside the :20-:58 window"


def _one(src: str, kind: str = "py") -> Finding:
    fs = scan_python("t.py", src) if kind == "py" else scan_json_text("t.json", src, kind == "jsonl")
    assert len(fs) == 1, [f.text() for f in fs]
    return fs[0]


def _selftest() -> int:
    global classify
    checks: list[tuple[str, bool]] = []
    skipped: list[str] = []

    def check(name, cond):
        checks.append((name, bool(cond)))
        print(("ok   " if cond else "FAIL ") + name)

    for tag, line in (("address_four_limits_v2.py:67", BAD_V2), ("address_four_limits.py:37", BAD_V1)):
        f = _one(line)
        check(f"{tag} cutoff 1762473600 labelled 2026-11-07 -> MISMATCH/OFF_BY_ONE_YEAR gap -365 "
              f"(got {f.status}/{f.sub} {f.gap_days})",
              f.status == "MISMATCH" and f.sub == "OFF_BY_ONE_YEAR" and f.gap_days == -365 and f.decoded()
              .startswith("2025-11-07T00:00:00"))
    f = _one(GOOD_END)
    check(f"htrend1r_cutoff_fix.py END 1794009600 -> MATCH, day-aligned (got {f.status} {f.grid})",
          f.status == "MATCH" and "day" in f.grid)
    f = _one('{"last_bar_utc_before_seal": 1793232000, "last_bar_utc_before_seal_utc": "2026-10-29T00:00:00Z"}', "json")
    check(f"last_bar_utc_before_seal 1793232000 labelled 2026-10-29 -> MATCH on the Thursday week grid "
          f"(got {f.status} {f.grid})", f.status == "MATCH" and "week-thu" in f.grid and f.source.startswith("sibling"))
    f = _one('{"body":{"last_bar_utc_before_seal":1793232000,"sealed_utc":"2026-11-07T07:19:28.208389+00:00"}}',
             "jsonl")
    check(f"chain seq 0's bare last_bar_utc_before_seal (sealed_utc is another field) -> UNDATED 2026-10-29 "
          f"(got {f.status} {f.decoded()})", f.status == "UNDATED" and f.decoded().startswith("2026-10-29"))
    f = _one('{"why":"seq 4 and seq 5 kept weeks before cutoff 1762473600, which is 2025-11-07 00:00 UTC, not '
             '2026-11-07 as their code comment said"}', "jsonl")
    check(f"chain seq 6's prose 'cutoff 1762473600, which is 2025-11-07' -> MATCH on the nearest date "
          f"(got {f.status} {f.label})", f.status == "MATCH" and f.label.startswith("2025-11-07"))
    f = _one(SYNTH)
    check(f"tv-lens synth.py:19 sum form 1791504000 + 31 * 60 -> MATCH (got {f.status} {f.value})",
          f.status == "MATCH" and f.value == 1791505860)
    f = _one("END_MS = 1794009600000  # 2026-11-07 00:00 UTC")
    check(f"1794009600000 decodes as ms and MATCHes (got {f.unit} {f.status})", f.unit == "ms" and f.status == "MATCH")
    f = _one("end_s = 1794009600000  # 2026-11-07 00:00 UTC")
    check(f"a name saying seconds on an ms value -> MISMATCH/UNIT (got {f.status}/{f.sub})",
          f.status == "MISMATCH" and f.sub == "UNIT")
    fs = scan_python("t.py", "Q2_FIRST, Q2_LAST = 1775001600, 1782777600            # 2026-04-01 and 2026-06-30, "
                                 "00:00 UTC\n")
    check(f"two literals, two dates in one comment -> paired by position, both MATCH (got "
          f"{[f.status for f in fs]})", [f.status for f in fs] == ["MATCH", "MATCH"])
    f = _one('DOC = {"s": 1610144640000}  # Sample response')
    check(f"a bare key 's' is not a claim of seconds (got {f.status}/{f.sub})", f.status == "UNDATED")
    fs = scan_lines("t.md", [(1, "https://api.massive.com/v2/aggs/ticker/AAPL/range/1/day/1578114000000/2020-01-10", True)])
    check(f"an epoch inside a URL is not labelled by the URL's other date (got {[f.status for f in fs]})",
          [f.status for f in fs] == ["UNDATED"])
    fs = scan_python("t.py", "pool = np.arange(1_735_689_600, 1_735_689_600 + 90 * 86_400, 3600)  # 2025-01-01 onward\n")
    check(f"one date for two literals labels the first; the end bound is UNDATED (got {[f.status for f in fs]})",
          [f.status for f in fs] == ["MATCH", "UNDATED"])
    f = _one('{"facts": "First: \'{\\"bar\\": \\"2026-10-12T13:44Z\\", \\"bar_end\\": 1791812700}\'"}', "jsonl")
    check(f"another field's date before the literal's own name is not its label (got {f.status})",
          f.status == "UNDATED")
    f = _one("x = 1700000000")
    check(f"bare 1700000000 -> UNDATED, decoded for a human (got {f.status} {f.decoded()})",
          f.status == "UNDATED" and f.decoded() == "2023-11-14T22:13:20Z")
    f = _one("END_2026_11_07 = 1762473600")
    check(f"date in the variable name -> MISMATCH/OFF_BY_ONE_YEAR (got {f.status}/{f.sub})",
          f.status == "MISMATCH" and f.sub == "OFF_BY_ONE_YEAR")
    f = _one("cutoff_20261107 = 1794009600")
    check(f"compact date in the name -> MATCH (got {f.status})", f.status == "MATCH")
    f = _one("t = 1794002400  # 2026-11-07 00:00 UTC")
    check(f"two hours early -> MISMATCH/OFF_BY_TZ (got {f.status}/{f.sub} {f.gap_days})",
          f.status == "MISMATCH" and f.sub == "OFF_BY_TZ")
    f = _one("t = 1794013200  # 2026-11-07 00:00 UTC")
    check(f"labelled 00:00 but 01:00 -> NOT_ALIGNED (got {f.status}/{f.sub})", f.status == "NOT_ALIGNED")
    f = _one("WEEK_OPEN = 1794009600  # weekly bar open, 2026-11-07")
    check(f"a weekly bar on a Saturday -> NOT_ALIGNED/WEEK_GRID (got {f.status}/{f.sub})",
          f.status == "NOT_ALIGNED" and f.sub == "WEEK_GRID")
    f = _one("END = 1794009600  # window 2025-11-07 to 2026-11-07")
    check(f"a range comment's dates are alternatives: the end bound MATCHes its own date (got {f.status} {f.label})",
          f.status == "MATCH" and f.label == "2026-11-07")
    f = _one("END = 1730937600  # window 2025-11-07 to 2026-11-07")
    check(f"...and a literal fitting none of them is still MISMATCH/OFF_BY_ONE_YEAR (got {f.status}/{f.sub})",
          f.status == "MISMATCH" and f.sub == "OFF_BY_ONE_YEAR")
    f = _one("START = 1762473600  # one year before 2026-11-07")
    check(f"'one year before 2026-11-07' labels 2025-11-07 -> MATCH (got {f.status} {f.label})", f.status == "MATCH")
    f = _one("START = 1794009600  # one year before 2026-11-07")
    check(f"...and 2026-11-07 against it is MISMATCH/OFF_BY_ONE_YEAR (got {f.status}/{f.sub})",
          f.status == "MISMATCH" and f.sub == "OFF_BY_ONE_YEAR")
    got = [_one(f"cutoff = 1762473600  # {d}").sub for d in ("2026/11/07", "Nov 7, 2026", "7 November 2026")]
    check(f"YYYY/MM/DD and month-name dates are labels: the year-early cutoff fails in each (got {got})",
          got == ["OFF_BY_ONE_YEAR"] * 3)
    f = _one("cutoff = 1762473600  # 07.11.2026")
    check(f"an ambiguous D.M.YYYY date is not read: UNDATED with a note saying so (got {f.status} [{f.note}])",
          f.status == "UNDATED" and "07.11.2026" in f.note)
    f = _one("T = 1794009600  # 2026-11-07, a Saturday; the week opened 2026-11-05")
    check(f"'the week opened 2026-11-05' is not a claim that T is a weekly open (got {f.status}/{f.sub})",
          f.status == "MATCH")
    f = _one('def score(t):\n    """Weeks before the sealing day, 2026-11-07."""\n    x = 1\n    y = 2\n'
             '    z = 3\n    return t < 1762473600\n')
    check(f"enclosing docstring as the label -> MISMATCH (got {f.status} via {f.source})",
          f.status == "MISMATCH" and f.source == "docstring")
    diff = ("--- a/run.py\n+++ b/run.py\n@@ -64,3 +64,4 @@\n x = 1\n+" + BAD_V2 + "\n " + GOOD_END + "\n y = 2\n")
    fs = scan_diff(diff)
    check(f"--diff: the added bad line is reported at run.py:65, the context line is not (got "
          f"{[(f.line, f.status) for f in fs]})", [(f.path, f.line, f.status) for f in fs] == [("run.py", 65, "MISMATCH")])
    fs = scan_diff("--- a/run.py\n+++ b/run.py\n@@ -1,2 +1,3 @@\n " + BAD_V2 + "\n+y = 2\n z = 3\n")
    check("--diff: an unchanged bad line in context is not reported", fs == [])
    with tempfile.TemporaryDirectory() as d:
        bad, good = Path(d, "planted.py"), Path(d, "good.py")
        bad.write_text(BAD_V2 + "\n" + GOOD_END + "\n")
        good.write_text(GOOD_END + "\n" + SYNTH + "\n")
        out, err, sys.stdout, sys.stderr = sys.stdout, sys.stderr, io.StringIO(), io.StringIO()
        try:
            rc_bad, rc_good = main([str(bad), "--fail-only"]), main([str(good)])
        finally:
            sys.stdout, sys.stderr = out, err
        check(f"CLI exits 1 on the planted file and 0 on the good one (got {rc_bad}, {rc_good})",
              rc_bad == 1 and rc_good == 0)
        real = classify
        classify = lambda secs, lab: ("MATCH", "", 0)              # noqa: E731  the planted no-op rule
        try:
            planted = [f for f in scan_python(str(bad), bad.read_text()) if f.status in FAILING]
        finally:
            classify = real
        check("a planted no-op rule leaves the bad line unreported (so these checks can fail)", planted == [])
    for line in ("MAX_DOWNLOAD_BYTES = 2_000_000_000  # raised 2026-11-05 (Max, D183) after the Kraken pull grew",
                 "INT32_MAX = 2147483647  # see 2026-11-07 overflow note", "seed = 1234567890  # chosen on 2026-11-07",
                 "n = 1000000000  # one billion rows, counted 2026-11-07"):
        fs = scan_python("t.py", line + "\n") + scan_diff("--- a/t.py\n+++ b/t.py\n@@ -0,0 +1 @@\n+" + line + "\n")
        check(f"a byte limit, seed or count beside an unrelated dated note is UNDATED with a note, not a MISMATCH, in a "
              f"file and in --diff ({line.split(' =')[0]}: got {[(f.status, f.note[:20]) for f in fs]})",
              len(fs) == 2 and all(f.status == "UNDATED" and "nothing names it a time" in f.note for f in fs))
    fs = scan_diff("--- a/t.py\n+++ b/t.py\n@@ -0,0 +1 @@\n+cutoff = 1_762_473_600  # 2026-11-07 00:00 UTC\n")
    check(f"--diff reads an underscored literal 1_762_473_600 (got {[(f.status, f.sub) for f in fs]})",
          [(f.status, f.sub) for f in fs] == [("MISMATCH", "OFF_BY_ONE_YEAR")])
    f = _one("cutoff = 1700000000  # 2026-11-07")
    check(f"...but a literal named a time stays MISMATCH however far off (got {f.status} {f.gap_days})",
          f.status == "MISMATCH")
    f = _one("x = 1700000000  # 2026-11-07 00:00 UTC")
    check(f"...and so does one whose label carries a time of day (got {f.status} {f.gap_days})", f.status == "MISMATCH")
    fs = scan_python("t.py", "j = -1762473600  # 2026-11-07\n") + \
        scan_diff("--- a/t.py\n+++ b/t.py\n@@ -0,0 +1 @@\n+j = -1762473600  # 2026-11-07\n")
    check(f"a negative literal (1914, out of range) is not read as +1762473600 (got {[f.text() for f in fs]})", fs == [])
    here = Path(__file__).resolve().parents[2] / "wild" / "runs" / "2026-11-07"
    for name, ln in (("address_four_limits.py", 37), ("address_four_limits_v2.py", 67)):
        p = here / name
        if not p.exists():                         # only in place in the Autotrade checkout: never a silent pass
            skipped.append(f"{name}:{ln}")
            print(f"SKIP the real {name}:{ln} is still caught ({p} not found: run from skill-library/ in Autotrade)")
            continue
        hit = [f for f in scan_file(p) if f.line == ln]
        check(f"the real {name}:{ln} is still caught (got {[(f.status, f.sub) for f in hit]})",
              hit and hit[0].status == "MISMATCH" and hit[0].sub == "OFF_BY_ONE_YEAR")
    ok = sum(c for _, c in checks)
    if skipped:
        print(f"skipped {len(skipped)}: {', '.join(skipped)}")
    print(f"selftest {ok}/{len(checks)}")
    return 0 if ok == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
