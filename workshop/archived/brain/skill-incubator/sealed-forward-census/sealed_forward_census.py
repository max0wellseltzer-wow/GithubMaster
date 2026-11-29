"""Census of every bar a sealed (pre-registered) forward test could count, before it is sealed, amended or scored.

    python sealed_forward_census.py BODY.json BARS.csv [--json] [--end EPOCH --end-label YYYY-MM-DD]
                                    [--asof EPOCH|ISO] [--bar-seconds S] [--convention open-to-open|close-to-close] [--cost C]
                                    [--alpha A] [--loader-keeps-forming]
    python sealed_forward_census.py --selftest

BODY.json: a hypothesis body, or a chain entry {"body": {...}}. Read fields: sealed_utc (ISO), last_bar_utc_before_seal
(epoch in s/ms/us/ns, decoded like every other epoch; absent for a sealed backtest on unseen markets), end_utc or cutoff
(epoch) with end_label (the date the sealed text states, YYYY-MM-DD), bar_seconds, convention (open-to-open / o2o /
close-to-close / c2c; anything else exits 2), window_bars (the sealed test runs over the first N forward bars; else read
from the test's text, "over the 52 weeks after ..." / "52-week test" / "next 52 weekly bars", time units only when they
equal the bar; fewer counted bars -> verdict NOT_DUE; a window named only outside the test's text -> WINDOW_UNAPPLIED;
two -> WINDOW_AMBIGUOUS), test / score (text naming
the test: word-bounded "t-test"/"Student" -> t, "z-test"/"normal approximation|distribution" -> z, both -> AMBIGUOUS and verdict TEST_AMBIGUOUS),
alpha (or a standalone "p < 0.05" inside the score text), cost or cost_per_side, claim_utc / made_utc / written_utc
(when a "no forward data" sentence was written; else sealed_utc), data_asof_utc (when the scorer's data was fetched; or --asof), loader_keeps_forming (or the flag; default
false: the scorer's loader dropped the forming bar, as wild/score.py's does), and any "before / prior to / ahead of
(any|the) forward data|bar(s)" or "no forward data|bar(s)" text OUTSIDE quotes (quoted text is reported speech, as chain
seq 7 quotes seq 1 to retract it). Read one field at a time. Asserted only when its sentence has no negation or reporting
verb (said / claimed / wrote / stated / ...) before it, the next sentence has no negation ("That was not so."), and the
body corrects nothing (no corrects / corrects_seq); otherwise a false sentence is NO_FORWARD_MENTION_UNASSESSED, exit 2. An asserted sentence
lacking last_bar_utc_before_seal or a time for it: NO_FORWARD_CLAIM_UNVERIFIABLE, exit 2.
BARS.csv: header with open_utc and optionally market, position, net_ret, counted (which bars the scorer counted: 1/0,
1.0/0.0, true/false, yes/no in any case; anything else, blank included, exits 2;
without it what the scorer counted is UNKNOWN: the pre-fix keep rule "t > last_bar and open < cutoff", the widest any
known scorer version used, is shown, and a non-COMPLETE bar it admits is COUNTED_UNKNOWN, exit 2, never 1). Input contract: one row per bar the
scorer's loader returned, INCLUDING bars whose net_ret the scorer left blank (a loader gap, or the last closed bar a
fixed scorer blanks itself, as wild/score.py's `r[-1] = np.nan` does); do not drop blank rows. A forming bar's row may be
present either way (it is flagged FORMING and dates the first forward open); whether the scorer SAW it is
loader_keeps_forming. With the default (dropped), open-to-open, and no data_asof_utc, a trailing blank is ambiguous
(forming bar or blanked last bar), so the tool exits 2 rather than guess.

Every bar gets flags; a bar with none is COMPLETE:
  PRE_SEAL            opened at or before last_bar_utc_before_seal (not forward)
  OPENED_BEFORE_SEAL  after last_bar but opened before sealed_utc: partly seen at sealing (hours elapsed printed)
  ENDS_AFTER_CUTOFF   open + bar_seconds > END
  FORMING             open + bar_seconds > data_asof_utc: not closed when the data was fetched (any convention)
  NO_RETURN           the scorer had no return for it
  LAST_NO_NEXT_OPEN   open-to-open and its next open is not in the scorer's data, so any return on it is invented:
                      the market's last row when loader_keeps_forming; otherwise its last closed bar
                      (open + bar <= asof), or its last row when no asof is given
    PHANTOM_COST_ONLY   ... and |ret| == cost*|dpos| within 1e-12 while a position was held: a cost-only fake bar
A non-finite return, mean, sd or p gives verdict UNDECIDABLE (NONFINITE_RETURN / NONFINITE_P), never PASS or FAIL.
Exit 0 clean; 1 when a bar the `counted` column marks is not COMPLETE, END's date disagrees with its stated date, or the body claims "no
forward data" falsely; 2 on bad input (wrong JSON types, a non-object body, any internal error: never a traceback's 1),
a FORMING row carrying a net_ret while the loader is said to drop the forming bar, or a claim it cannot check (when
nothing proves a defect). It appends nothing anywhere. Pure stdlib.
"""
from __future__ import annotations

import csv
import json
import math
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from statistics import NormalDist

PHANTOM_TOL = 1e-12
CLAIM_KEYS = ("claim_utc", "made_utc", "written_utc")
# The sentences read as "no forward data existed when this was written".
NO_FORWARD_RE = re.compile(r"\b(?:before|prior to|ahead of)\s+(?:any\s+|the\s+)?forward\s+(?:data|bars?)\b"
                           r"|\bno\s+forward\s+(?:data|bars?)\b", re.I)
# Quoted text is reported speech, not the body's own assertion: chain seq 7 quotes seq 1's sentence to retract it.
QUOTED_RE = re.compile(r"(?<!\w)'.*?'(?!\w)|\".*?\"|\u201c.*?\u201d|\u2018.*?\u2019(?!\w)", re.S)
NEGATION_RE = re.compile(r"\b(?:not|never|no longer|false|untrue|wrong|wrongly|incorrect|incorrectly)\b|n't\b", re.I)
# A reporting verb before the sentence makes it reported speech even unquoted ("seq 1 said it was made before ...").
REPORTING_RE = re.compile(r"\b(?:says?|said|claim(?:s|ed)?|wr(?:ote|ites?|itten)|stat(?:es?|ed)|assert(?:s|ed)?|"
                          r"quot(?:es?|ed)|reads?)\b", re.I)
SENTENCE_END = ".;!?\n"
# The sealed test's window ("over the 52 weeks after ...", "the sealed 52-week test", "the NEXT 52 weekly bars").
WINDOW_RE = re.compile(r"\b(\d+)[\s-]+(?:(weekly|daily|hourly)\s+)?(weeks?|bars?|days?|hours?)\b", re.I)
# Outside the test's own text a window is only recognised in a forward phrase; it is then not applied (a status).
WINDOW_HINT_RE = re.compile(r"\b(?:next|first|over\s+the|over\s+the\s+next|for\s+the\s+next)\s+(\d+)[\s-]+"
                            r"(?:(weekly|daily|hourly)\s+)?(weeks?|bars?|days?|hours?)\b", re.I)
WINDOW_UNIT_SECONDS = {"week": 604800, "weekly": 604800, "day": 86400, "daily": 86400, "hour": 3600, "hourly": 3600}
CORRECTION_KEYS = ("corrects", "corrects_seq")
CONVENTIONS = {"open-to-open": "open-to-open", "o2o": "open-to-open",
               "close-to-close": "close-to-close", "c2c": "close-to-close"}
_TRUE = ("1", "true", "yes", "y", "t")
_FALSE = ("0", "false", "no", "n", "f")
_HERE = Path(__file__).resolve().parent


# ---------------------------------------------------------------- epoch decoding (shared with epoch-literal-dater)
def _local_decode(x: float) -> datetime:
    """Epoch literal -> aware UTC datetime. Magnitude picks the unit: >1e17 ns, >1e14 us, >1e11 ms, else s."""
    x = float(x)
    for lim, div in ((1e17, 1e9), (1e14, 1e6), (1e11, 1e3)):
        if abs(x) > lim:
            x /= div
            break
    return datetime.fromtimestamp(x, timezone.utc)


def _shared_decoder():
    """Use epoch-literal-dater's `decode(v) -> (unit, whole seconds, remainder) | None` when that sibling skill ships it
    and it agrees with the local rule on known literals; fall back to the local rule for what it declines (non-integers,
    instants outside 2000-2100). Imported without writing bytecode into the sibling's folder."""
    p = next((q for q in (_HERE.parent / "epoch-literal-dater",                       # beside it in skill-library/
                          _HERE.parents[1] / "skill-library" / "epoch-literal-dater")  # or seen from skill-incubator/
              if (q / "epoch_literal_dater.py").is_file()), _HERE.parent / "epoch-literal-dater")
    if not (p / "epoch_literal_dater.py").is_file():
        return _local_decode, "local (epoch-literal-dater not found)"
    old_flag = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(p))
    try:
        import epoch_literal_dater as eld  # type: ignore
        dec = getattr(eld, "decode", None)
        units = dict(getattr(eld, "UNITS", ()))
        if not callable(dec) or not units:
            return _local_decode, "local (epoch-literal-dater has no decode)"

        def shared(x) -> datetime:
            xf = float(x)
            got = dec(int(xf)) if xf.is_integer() else None
            if got is None:
                return _local_decode(xf)
            unit, secs, rem = got
            return datetime.fromtimestamp(secs + rem / units[unit], timezone.utc)

        for lit in (1794009600, 1762473600, 1794009600000, 1793836800 * 10**9):
            if shared(lit) != _local_decode(lit):
                return _local_decode, f"local (epoch-literal-dater disagrees on {lit})"
        return shared, "epoch-literal-dater decode()"
    except Exception as e:  # noqa: BLE001 - a broken sibling must not break the census
        return _local_decode, f"local (epoch-literal-dater import failed: {type(e).__name__})"
    finally:
        sys.path.remove(str(p))
        sys.dont_write_bytecode = old_flag


decode_epoch, DECODER = _shared_decoder()


def iso(t: float) -> str:
    return decode_epoch(t).strftime("%Y-%m-%dT%H:%M:%SZ")


def parse_utc(s) -> float:
    if isinstance(s, (int, float)):
        return decode_epoch(s).timestamp()
    s = str(s).strip()
    if re.fullmatch(r"-?\d+(\.\d+)?", s):
        return decode_epoch(float(s)).timestamp()
    d = datetime.fromisoformat(s.replace("Z", "+00:00"))
    return (d if d.tzinfo else d.replace(tzinfo=timezone.utc)).timestamp()


# ---------------------------------------------------------------- Student t via the regularized incomplete beta
def _betacf(a: float, b: float, x: float) -> float:
    tiny, eps = 1e-300, 1e-15
    qab, qap, qam = a + b, a + 1.0, a - 1.0
    c, d = 1.0, 1.0 - qab * x / qap
    d = 1.0 / (d if abs(d) > tiny else tiny)
    h = d
    for m in range(1, 10_000):
        m2 = 2 * m
        for aa in (m * (b - m) * x / ((qam + m2) * (a + m2)), -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))):
            d = 1.0 + aa * d
            d = 1.0 / (d if abs(d) > tiny else tiny)
            c = 1.0 + aa / c
            c = c if abs(c) > tiny else tiny
            h *= d * c
        if abs(d * c - 1.0) < eps:
            return h
    raise ArithmeticError("incomplete beta did not converge")


def betainc(a: float, b: float, x: float) -> float:
    if x <= 0.0 or x >= 1.0:
        return max(0.0, min(1.0, x))
    front = math.exp(math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b) + a * math.log(x) + b * math.log1p(-x))
    if x < (a + 1.0) / (a + b + 2.0):
        return front * _betacf(a, b, x) / a
    return 1.0 - front * _betacf(b, a, 1.0 - x) / b


def t_sf(t: float, df: float) -> float:
    """One-sided P(T > t), Student t with df degrees of freedom."""
    if math.isinf(t):
        return 0.0 if t > 0 else 1.0
    tail = 0.5 * betainc(df / 2.0, 0.5, df / (df + t * t))
    return tail if t >= 0 else 1.0 - tail


def z_sf(z: float) -> float:
    return 1.0 - NormalDist().cdf(z)


# ---------------------------------------------------------------- inputs
def load_body(path: str) -> dict:
    d = json.loads(Path(path).read_text(encoding="utf-8"))
    b = d.get("body", d) if isinstance(d, dict) else d
    if not isinstance(b, dict):
        raise ValueError(f"the body is a JSON {type(b).__name__}, not an object: give a hypothesis body or a chain entry")
    return b


def load_bars(path: str) -> list[dict]:
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def _num(v):
    if v is None:
        return None
    v = str(v).strip()
    return None if v == "" or v.lower() in ("nan", "none", "null") else float(v)


def _truth(v, where: str) -> bool:
    """The `counted` column: 1/0, 1.0/0.0, true/false, yes/no, any case. Anything else (blank included) is bad input,
    never a silent 0: a scorer that counted a bar must not read as one that did not."""
    s = str(v if v is not None else "").strip().lower()
    if s in _TRUE:
        return True
    if s in _FALSE:
        return False
    try:
        f = float(s)
    except ValueError:
        f = None
    if f == 1.0:
        return True
    if f == 0.0:
        return False
    raise ValueError(f"counted value {v!r} at {where} is not a known true/false (1/0, 1.0/0.0, true/false, yes/no)")


def _strings(body):
    """Every string in the body, one field at a time: a sentence never runs from one field into the next."""
    if isinstance(body, dict):
        for v in body.values():
            yield from _strings(v)
    elif isinstance(body, list):
        for v in body:
            yield from _strings(v)
    elif isinstance(body, str):
        yield body


def claim_state(b: dict) -> str | None:
    """How the body carries the "no forward data existed" sentence: "asserted" (its own unquoted words, in a body that
    corrects nothing, with no negation or reporting verb before it in its sentence and no negation in the next
    sentence), "mentioned" (otherwise: negated, reported ("seq 1 said ..."), retracted by the next sentence ("That was
    not so."), or inside a correction entry, where asserting and retracting read alike), or None. Quoted occurrences are
    skipped: they report another entry's words."""
    correcting = any(b.get(k) not in (None, "", []) for k in CORRECTION_KEYS)
    state = None
    for raw in _strings(b):
        text = QUOTED_RE.sub(" ", raw)
        for m in NO_FORWARD_RE.finditer(text):
            start = max(text.rfind(c, 0, m.start()) for c in SENTENCE_END)
            ends = [i for i in (text.find(c, m.end()) for c in SENTENCE_END) if i >= 0]
            end = min(ends) if ends else len(text)
            nxt = [i for i in (text.find(c, end + 1) for c in SENTENCE_END) if i >= 0] if end < len(text) else []
            following = text[end + 1:min(nxt) if nxt else len(text)]
            before = text[start + 1:m.start()]
            if correcting or NEGATION_RE.search(before) or REPORTING_RE.search(before) or NEGATION_RE.search(following):
                state = state or "mentioned"
            else:
                return "asserted"
    return state


def _convention(v) -> str:
    key = re.sub(r"[\s_]+", "-", str(v).strip().lower())
    if key not in CONVENTIONS:
        raise ValueError(f"convention {v!r} is not one of open-to-open / o2o / close-to-close / c2c: refusing to guess, "
                         "since open-to-open decides LAST_NO_NEXT_OPEN")
    return CONVENTIONS[key]


def _unit(x) -> str:
    """The unit an epoch literal's magnitude names (the same rule as the decoder's)."""
    try:
        x = abs(float(x))
    except (TypeError, ValueError):
        return "iso"
    return "ns" if x > 1e17 else "us" if x > 1e14 else "ms" if x > 1e11 else "s"


def _real(v, name: str, lo: float | None = None, hi: float | None = None):
    """A JSON number (or numeric string) for `name`, else a ValueError (exit 2): a list, object or boolean is bad input,
    never a traceback (whose exit 1 would read as a proven defect)."""
    if v is None:
        return None
    if isinstance(v, bool) or not isinstance(v, (int, float, str)):
        raise ValueError(f"{name} is {v!r}, not a number")
    try:
        f = float(v)
    except ValueError:
        raise ValueError(f"{name} is {v!r}, not a number") from None
    if not math.isfinite(f) or (lo is not None and f <= lo) or (hi is not None and f >= hi):
        raise ValueError(f"{name} is {v!r}, outside ({lo}, {hi})")
    return f


def _window(b: dict, test_txt: str, P: float | None) -> tuple[int | None, str | None]:
    """The number of forward bars the sealed test runs over: (N, None), or (None, status), or (None, None) when no
    window is named anywhere. `window_bars` wins; else the test's own text ("over the 52 weeks after ...", "the sealed
    52-week test"); a window in time units is converted only when it equals the bar (52 weeks of weekly bars). A window
    named only elsewhere in the body ("the NEXT 52 weekly bars" in the statement) is WINDOW_UNAPPLIED: never a verdict
    over every bar while the sealed text may name fewer."""
    if b.get("window_bars") is not None:
        n = _real(b["window_bars"], "window_bars", lo=0)
        if not n.is_integer():
            raise ValueError(f"window_bars is {b['window_bars']!r}, not a whole number")
        return int(n), None
    found = set()
    for m in WINDOW_RE.finditer(test_txt):
        n, adj, unit = int(m.group(1)), (m.group(2) or "").lower(), m.group(3).lower().rstrip("s")
        if unit == "bar":
            sec = WINDOW_UNIT_SECONDS.get(adj)
        else:
            sec = WINDOW_UNIT_SECONDS[unit]
        if sec is not None and (P is None or sec != P):
            return None, (f"WINDOW_UNAPPLIED (the test names {m.group(0)!r} but a bar is {P} s; give window_bars)")
        found.add(n)
    if len(found) > 1:
        return None, f"WINDOW_AMBIGUOUS (the test names {sorted(found)} bars; give window_bars)"
    if found:
        return found.pop(), None
    for raw in _strings({k: v for k, v in b.items() if k not in ("test", "score", "test_name")}):
        m = WINDOW_HINT_RE.search(raw)
        if m:
            return None, (f"WINDOW_UNAPPLIED (the body names {m.group(0)!r} outside the test's text; give "
                          "window_bars)")
    return None, None


def settings(body: dict, over: dict | None = None) -> dict:
    if not isinstance(body, dict):
        raise ValueError(f"the body is a {type(body).__name__}, not an object")
    b = dict(body)
    b.update({k: v for k, v in (over or {}).items() if v is not None})
    cstate = claim_state(b)
    test_txt = " ".join(str(b.get(k, "")) for k in ("test", "score", "test_name"))
    # Word-bounded: "first test" / "last test" end in "t test" but name no t-test. Both names -> AMBIGUOUS (a status).
    is_t = bool(re.search(r"\bt[- ]?test\b|\bstudent", test_txt, re.I))
    # "normal" names a z-test only as the normal approximation / distribution, not "normal market conditions".
    is_z = bool(re.search(r"\bz[- ]?test\b|\bnormal[- ](?:approximation|distribution)\b", test_txt, re.I))
    test = "AMBIGUOUS" if (is_t and is_z) else "t" if is_t else "z" if is_z else None
    keeps = b.get("loader_keeps_forming", False)
    alpha = _real(b.get("alpha"), "alpha", lo=0, hi=1)
    if alpha is None:
        m = re.search(r"(?<![\w.])p\s*<\s*(0?\.\d+)", test_txt)        # a standalone p: not "step < 0.5"
        alpha = float(m.group(1)) if m else None
    end = b.get("end_utc", b.get("cutoff"))
    if end is not None and (isinstance(end, bool) or not isinstance(end, (int, float, str))):
        raise ValueError(f"end_utc / cutoff is {end!r}, not an epoch or ISO time")
    bar_s = _real(b.get("bar_seconds") or None, "bar_seconds", lo=0)
    window, window_status = _window(b, test_txt, bar_s)
    return {
        "sealed": parse_utc(b["sealed_utc"]) if b.get("sealed_utc") else None,
        # When the "no forward data" sentence was written: claim_utc, else the chain's own key for when an amendment
        # was made (made_utc, as seq 1, 3 and 7 write it), else written_utc; else the sentence is dated sealed_utc.
        "claim": parse_utc(b[k]) if (k := next((k for k in CLAIM_KEYS if b.get(k)), None)) else None,
        "asof": parse_utc(b[k]) if (k := next((k for k in ("data_asof_utc", "asof_utc", "asof") if b.get(k) is not None),
                                              None)) else None,
        "last_bar": parse_utc(b["last_bar_utc_before_seal"]) if b.get("last_bar_utc_before_seal") is not None else None,
        "end": parse_utc(end) if end is not None else None,
        "end_label": b.get("end_label"),
        "bar_seconds": bar_s, "window_bars": window, "window_status": window_status,
        "convention": _convention(b.get("convention", b.get("return_convention", "open-to-open"))),
        "test": test, "test_text": test_txt, "alpha": alpha,
        "cost": _real(b.get("cost", b.get("cost_per_side", 0.0)) or 0.0, "cost / cost_per_side", lo=None) or 0.0,
        "claims_no_forward": cstate == "asserted", "no_forward_mentioned": cstate == "mentioned",
        "end_unit": _unit(end) if end is not None else None,
        "periods_per_year": _real(b.get("periods_per_year"), "periods_per_year", lo=0),
        "loader_keeps_forming": keeps if isinstance(keeps, bool) else str(keeps).strip().lower() in ("1", "true", "yes"),
    }


# ---------------------------------------------------------------- the census
def _stats(series: list[float], test: str | None, alpha: float | None, ppy: float, window: int | None = None,
           window_status: str | None = None) -> dict:
    """The sealed statistic. With a window (the sealed test runs over the first N forward bars, as wild/score.py's
    r[:52]) only the first N counted bars are tested, and fewer than N is NOT_DUE; a window the sealed text names but
    this tool could not apply is a status in place of the verdict. A non-finite return or p is UNDECIDABLE."""
    avail = len(series)
    if window is not None:
        series = series[:window]
    n = len(series)
    out = _core(series, test, alpha, ppy)
    if window is not None:
        out["window"] = window
        out["bars_after_window"] = max(0, avail - window)
        if n < window:
            out["verdict"] = f"NOT_DUE ({window - n} bars to go of {window})"
    elif window_status:
        out["verdict"] = window_status
    if out["verdict"] not in ("PASS", "FAIL"):
        for k in ("verdict_t", "verdict_z", "T_VS_Z_FLIP"):
            out.pop(k, None)
    return out


def _core(series: list[float], test: str | None, alpha: float | None, ppy: float) -> dict:
    n = len(series)
    if n < 2:
        return {"n": n, "status": "INSUFFICIENT_N", "verdict": "UNDECIDABLE"}
    m = sum(series) / n
    sd = math.sqrt(sum((x - m) ** 2 for x in series) / (n - 1))
    if not (math.isfinite(m) and math.isfinite(sd)):
        return {"n": n, "status": "NONFINITE_RETURN", "verdict": "UNDECIDABLE"}
    if sd == 0:
        return {"n": n, "status": "ZERO_VARIANCE", "verdict": "UNDECIDABLE"}
    t = m / sd * math.sqrt(n)
    out = {"n": n, "mean": m, "sharpe_per_bar": m / sd, "sharpe_annual": m / sd * math.sqrt(ppy), "t_stat": t,
           "p_t": t_sf(t, n - 1), "p_z": z_sf(t), "test_named": test or "UNNAMED", "alpha": alpha}
    if not all(math.isfinite(out[k]) for k in ("t_stat", "p_t", "p_z")):
        return {"n": n, "status": "NONFINITE_P", "verdict": "UNDECIDABLE"}
    if alpha is None:
        out["verdict"] = "ALPHA_UNSTATED"
    else:
        vt = "PASS" if (out["p_t"] < alpha and m > 0) else "FAIL"
        vz = "PASS" if (out["p_z"] < alpha and m > 0) else "FAIL"
        out["verdict"] = {"t": vt, "z": vz, "AMBIGUOUS": "TEST_AMBIGUOUS"}.get(test, "TEST_UNNAMED")
        out["verdict_t"], out["verdict_z"] = vt, vz
        out["T_VS_Z_FLIP"] = vt != vz
    return out


def pooled(rows: list[dict], pick) -> list[float]:
    by_t: dict[float, list[float]] = {}
    for r in rows:
        if pick(r) and r["ret"] is not None:
            by_t.setdefault(r["t"], []).append(r["ret"])
    return [sum(v) / len(v) for _, v in sorted(by_t.items())]


def census(body: dict, bars: list[dict], over: dict | None = None) -> dict:
    s = settings(body, over)
    have_ret = bool(bars) and "net_ret" in bars[0]
    have_cnt = bool(bars) and "counted" in bars[0]
    rows = []
    for b in bars:
        rows.append({"market": b.get("market") or "-", "t": parse_utc(b["open_utc"]), "pos": _num(b.get("position")),
                     "ret": _num(b.get("net_ret")) if have_ret else None, "has_ret": (not have_ret) or
                     _num(b.get("net_ret")) is not None, "counted_col": b.get("counted")})
    rows.sort(key=lambda r: (r["market"], r["t"]))
    notes: list[str] = []
    P = s["bar_seconds"]
    if P is None:
        gaps = sorted(b["t"] - a["t"] for a, b in zip(rows, rows[1:]) if a["market"] == b["market"] and b["t"] > a["t"])
        P = gaps[len(gaps) // 2] if gaps else None
        notes.append(f"bar_seconds not given; inferred {P} from the median gap")
    if P is None:
        raise ValueError("bar_seconds unknown")
    if s["bar_seconds"] is None:                     # the window's unit is checked against the inferred bar
        merged = dict(body)
        merged.update({k: v for k, v in (over or {}).items() if v is not None})
        s["window_bars"], s["window_status"] = _window(merged, s["test_text"], P)
    ppy = float(s["periods_per_year"] or round(365.25 * 86400 / P))

    # END and its stated date
    end_check = None
    END = s["end"]
    if END is not None:
        dec = iso(END)
        lab = s["end_label"]
        ok = (lab is None) or dec[:10] == str(lab)[:10]
        end_check = {"end": END, "decodes_to": dec, "stated": lab, "END_LABEL": "match" if ok else "MISMATCH"}
        if lab is not None and not ok:
            END = parse_utc(str(lab)[:10] + "T00:00:00Z")
            if 0 < END - s["end"] < 86400:
                notes.append(f"END is {END - s['end']:.0f} s before the stated date's midnight: a week ending at "
                             "that midnight fails open + bar <= END, so the literal moves the boundary week")
            end_check["classified_with"] = f"{iso(END)} (the stated date; the literal is what the scorer used)"
    scorer_cutoff = s["end"]
    bar_units = {_unit(b.get("open_utc")) for b in bars}
    if s["end_unit"] is not None and bar_units and s["end_unit"] not in bar_units:
        notes.append(f"END is a {s['end_unit']} literal but the bars' opens are {'/'.join(sorted(bar_units))}: a scorer "
                     "that compared them raw kept or dropped every bar; this census decodes both to seconds")

    # per-bar flags
    markets: dict[str, list[dict]] = {}
    for r in rows:
        markets.setdefault(r["market"], []).append(r)
    o2o = s["convention"] == "open-to-open"
    ASOF = s["asof"]
    if o2o and ASOF is not None and have_ret and not s["loader_keeps_forming"]:
        seen = [r for r in rows if r["t"] + P > ASOF and r["has_ret"]]
        if seen:
            raise ValueError(
                f"{seen[0]['market']} {iso(seen[0]['t'])} is FORMING at the as-of time yet has a net_ret: a loader that "
                "dropped the forming bar cannot have scored it. Either the scorer's loader kept the forming bar (pass "
                "--loader-keeps-forming) or the as-of time is earlier than the fetch; refusing to guess which week "
                "has no next open")
    for mk, rs in markets.items():
        # The bar whose next open the scorer's data lacks: the market's last CLOSED bar (the loader drops the forming
        # one). With data_asof_utc that is the last bar with open + P <= asof, whatever its net_ret holds: a scorer that
        # already blanks it (wild/score.py after the fix) leaves it NO_RETURN and uncounted, so the real week before it
        # stays COMPLETE. Without asof, a trailing blank net_ret is either a forming bar or a bar the scorer blanked,
        # and guessing would move the flag onto a real week or off a phantom one: refuse (exit 2) instead.
        # A loader that KEEPS the forming bar (loader_keeps_forming) gives the last closed bar its next open; then the
        # bar without one is simply the market's last row present, and a trailing blank is no longer ambiguous.
        if s["loader_keeps_forming"]:
            last_i = len(rs) - 1 if rs else None
        elif ASOF is not None:
            last_i = max((i for i, r in enumerate(rs) if r["t"] + P <= ASOF), default=None)
        else:
            if o2o and have_ret and rs and not rs[-1]["has_ret"]:
                raise ValueError(
                    f"{mk} ends in a blank net_ret row ({iso(rs[-1]['t'])}): a forming bar the loader dropped and a "
                    "last bar the scorer already blanked look the same. Give --asof (body data_asof_utc), the time "
                    "the scorer's data was fetched")
            last_i = len(rs) - 1 if rs else None
        for i, r in enumerate(rs):
            f: list[str] = []
            if s["last_bar"] is not None and r["t"] <= s["last_bar"]:
                f.append("PRE_SEAL")
            elif s["last_bar"] is not None and s["sealed"] is not None and r["t"] < s["sealed"]:
                f.append("OPENED_BEFORE_SEAL")
                r["hours_seen_at_seal"] = (s["sealed"] - r["t"]) / 3600
            if END is not None and r["t"] + P > END:
                f.append("ENDS_AFTER_CUTOFF")
            if ASOF is not None and r["t"] + P > ASOF:
                f.append("FORMING")
            if not r["has_ret"]:
                f.append("NO_RETURN")
            if o2o and i == last_i:
                f.append("LAST_NO_NEXT_OPEN")
                prev = rs[i - 1]["pos"] if i > 0 else 0.0
                if r["pos"] is not None and r["ret"] is not None and prev is not None and r["pos"] != 0 and \
                        abs(abs(r["ret"]) - s["cost"] * abs(r["pos"] - prev)) <= PHANTOM_TOL:
                    f.append("PHANTOM_COST_ONLY")
            r["flags"] = f
            r["complete"] = not f
            # The pre-fix keep rule (seq 4's): the widest any known scorer version counted. The current wild/score.py
            # adds open >= sealed_utc (finding 22). Without a `counted` column neither is proof of what WAS counted.
            keep = r["has_ret"] and (s["last_bar"] is None or r["t"] > s["last_bar"]) and \
                (scorer_cutoff is None or r["t"] < scorer_cutoff)
            r["keep_rule"] = keep
            r["keep_rule_now"] = keep and (s["last_bar"] is None or s["sealed"] is None or r["t"] >= s["sealed"])
            r["counted"] = _truth(r["counted_col"], f"{mk} {iso(r['t'])}") if have_cnt else keep

    counts = {}
    for mk, rs in markets.items():
        c: dict[str, int] = {}
        for r in rs:
            for fl in (r["flags"] or ["COMPLETE"]):
                c[fl] = c.get(fl, 0) + 1
        counts[mk] = c
    bad_counted = [r for r in rows if r["counted"] and not r["complete"]]
    keep_admits = [r for r in rows if r["keep_rule"] and not r["complete"]]
    keep_now_admits = [r for r in rows if r["keep_rule_now"] and not r["complete"]]
    keep_drops = [r for r in rows if not r["keep_rule"] and r["complete"]]

    # the "no forward data existed" sentence
    nfd = None
    when = s["claim"] or s["sealed"]
    if s["last_bar"] is not None and when is not None:
        nxt = [r["t"] for r in rows if r["t"] > s["last_bar"]]
        first = min(nxt + [s["last_bar"] + P])        # a gap or late start in the CSV must not move it later
        true = first >= when
        nfd = {"first_forward_open": iso(first), "sentence_written": iso(when), "true": true,
               "why": "the first forward bar opens at or after the sentence" if true else
               f"the first forward bar opened {(when - first) / 3600:.2f} h before it (partly seen)",
               "asserted_in_body": s["claims_no_forward"]}
    elif s["claims_no_forward"]:
        # The claim is there but what "forward" means (last_bar_utc_before_seal) or when it was written is not, as in
        # chain seq 1 read alone. Never skip a claim silently: a status, exit 2.
        miss = [k for k, v in (("last_bar_utc_before_seal", s["last_bar"]),
                               ("sealed_utc or " + "/".join(CLAIM_KEYS), when)) if v is None]
        nfd = {"status": "NO_FORWARD_CLAIM_UNVERIFIABLE", "asserted_in_body": True, "missing": miss,
               "why": "the body says no forward data existed but lacks " + " and ".join(miss)
                      + "; merge the sealed entry's fields into this body and re-run"}

    ret_known = have_ret
    win = (s["window_bars"], s["window_status"])
    scorer = _stats(pooled(rows, lambda r: r["counted"]), s["test"], s["alpha"], ppy, *win) if ret_known else None
    fixed = _stats(pooled(rows, lambda r: r["counted"] and r["complete"]), s["test"], s["alpha"], ppy, *win) \
        if ret_known else None
    n_counted = len({r["t"] for r in rows if r["counted"]})
    n_corrected = len({r["t"] for r in rows if r["counted"] and r["complete"]})
    if nfd and not nfd.get("status") and not s["claims_no_forward"] and s["no_forward_mentioned"] \
            and nfd["true"] is False:
        nfd["status"] = "NO_FORWARD_MENTION_UNASSESSED"
        nfd["why_status"] = ("the sentence is false, and the body mentions it negated or inside a correction: whether "
                             "it asserts or retracts it is not read; a human decides")
    proofs, statuses = [], []
    if bad_counted and have_cnt:
        proofs.append(f"{len(bad_counted)} counted bar(s) not COMPLETE")
    elif bad_counted:
        statuses.append(f"COUNTED_UNKNOWN: no `counted` column; the pre-fix keep rule would admit {len(bad_counted)} "
                        f"non-COMPLETE bar(s) (the current wild/score.py rule {len(keep_now_admits)}); give `counted`")
    if end_check and end_check["END_LABEL"] == "MISMATCH":
        proofs.append("END_LABEL mismatch")
    if nfd and nfd["asserted_in_body"] and nfd.get("true") is False:
        proofs.append("body claims no forward data existed; false")
    if nfd and nfd.get("status"):
        statuses.append(nfd["status"])
    reasons = proofs + statuses
    return {
        "settings": {k: v for k, v in s.items()} | {"bar_seconds": P, "periods_per_year": ppy, "decoder": DECODER},
        "notes": notes, "end_check": end_check, "counts_per_market": counts,
        "n_counted_by_scorer": n_counted, "n_corrected": n_corrected,
        "scorer_stats": scorer, "corrected_stats": fixed, "no_forward_data_sentence": nfd,
        "keep_rule_admits_noncomplete": [_brief(r) for r in keep_admits],
        "keep_rule_now_admits_noncomplete": [_brief(r) for r in keep_now_admits],
        "counted_source": "column" if have_cnt else "UNKNOWN (pre-fix keep rule emulated)",
        "keep_rule_drops_complete": len(keep_drops),
        "counted_not_complete": [_brief(r) for r in bad_counted],
        "bars": rows, "exit": 1 if proofs else 2 if statuses else 0,
        "exit_reasons": reasons,
    }


def _brief(r: dict) -> dict:
    d = {"market": r["market"], "open": iso(r["t"]), "flags": r["flags"], "ret": r["ret"]}
    if "hours_seen_at_seal" in r:
        d["hours_seen_at_seal"] = round(r["hours_seen_at_seal"], 2)
    return d


def report(c: dict) -> str:
    L = []
    for n in c["notes"]:
        L.append("note: " + n)
    if c["end_check"]:
        e = c["end_check"]
        L.append(f"END {int(e['end'])} decodes to {e['decodes_to']}; stated {e['stated']}: END_LABEL {e['END_LABEL']}"
                 + (f"; classified with {e['classified_with']}" if "classified_with" in e else ""))
    for mk, cnt in c["counts_per_market"].items():
        L.append(f"{mk}: " + ", ".join(f"{k} {v}" for k, v in sorted(cnt.items())))
    for r in c["bars"]:
        if r["flags"] and r["flags"] != ["PRE_SEAL"]:
            x = f"  {r['market']} {iso(r['t'])} {'+'.join(r['flags'])}"
            if "hours_seen_at_seal" in r:
                x += f" ({r['hours_seen_at_seal']:.1f} h seen at sealing)"
            if r["ret"] is not None:
                x += f" ret {r['ret']:.6g}"
            L.append(x + (" COUNTED" if r["counted"] else ""))
    L.append(f"n counted by the scorer {c['n_counted_by_scorer']}; corrected n {c['n_corrected']}"
             + ("" if c["counted_source"] == "column" else " (no `counted` column: n is the pre-fix keep rule's, "
                                                           "not proof of what the scorer counted)"))
    for name in ("scorer_stats", "corrected_stats"):
        st = c[name]
        win = (f" (the sealed window's first {st['window']} bars; {st['bars_after_window']} later bar(s) not "
               "tested)") if st and "window" in st and not st["verdict"].startswith("NOT_DUE") else \
            " (no window named in the test's text: every counted bar; give window_bars if the seal names one)" \
            if st and st.get("verdict") in ("PASS", "FAIL") else ""
        if st and "t_stat" in st:
            L.append(f"{name}: n {st['n']}, Sharpe/yr {st['sharpe_annual']:.4f}, t {st['t_stat']:.4f}, p_t "
                     f"{st['p_t']:.5f}, p_z {st['p_z']:.5f}, test {st['test_named']}, verdict {st['verdict']}"
                     + (" T_VS_Z_FLIP" if st.get("T_VS_Z_FLIP") else "") + win)
        elif st:
            L.append(f"{name}: n {st['n']}, {st['status']}, verdict {st['verdict']}" + win)
    if c["no_forward_data_sentence"]:
        s = c["no_forward_data_sentence"]
        if s.get("status") == "NO_FORWARD_MENTION_UNASSESSED":
            L.append(f"'no forward data existed' at {s['sentence_written']}: FALSE, {s['status']} ({s['why_status']})")
        elif s.get("status"):
            L.append(f"'no forward data existed': {s['status']} ({s['why']})")
        else:
            L.append(f"'no forward data existed' at {s['sentence_written']}: {'TRUE' if s['true'] else 'FALSE'} "
                     f"({s['why']}; first forward bar {s['first_forward_open']})")
    L.append(f"keep rule (t > last_bar, open < cutoff) admits {len(c['keep_rule_admits_noncomplete'])} non-COMPLETE "
             f"bar(s), drops {c['keep_rule_drops_complete']} COMPLETE bar(s); with open >= sealed_utc (current "
             f"wild/score.py) admits {len(c['keep_rule_now_admits_noncomplete'])}")
    L.append(f"exit {c['exit']}" + (": " + "; ".join(c["exit_reasons"]) if c["exit_reasons"] else ""))
    return "\n".join(L)


# ---------------------------------------------------------------- selftest: the real 2026-11-07 incidents
# wild/cache Kraken XBTUSD weekly, vol_target_trend n=20 tv=0.005, cost 0.001 (review finding 13): open, pos, net ret.
XBT_TAIL = [(1790812800, 0.08456585962360247, -0.0002922240736169666),
            (1791417600, 0.08528154839507202, -0.0017412453203496177),
            (1792022400, 0.08529171719341437, 0.0025573873691579537),
            (1792627200, 0.08767975587405186, -0.0028568520717417905),
            (1793232000, 0.08741427309922564, -2.6548277482621454e-07),  # last closed: next open dropped -> phantom
            (1793836800, None, None)]                                     # opened 2026-11-05; forming at sealing
H_TREND_1 = {"sealed_utc": "2026-11-07T07:19:28.208389+00:00", "last_bar_utc_before_seal": 1793232000,
             "cost_per_side": 0.001, "bar_seconds": 604800, "convention": "open-to-open",
             "score": "one-sided t-test of the pooled weekly net returns over the 52 weeks after "
                      "last_bar_utc_before_seal; PASS if p < 0.05", "claim_utc": "2026-11-07T07:36:19.735169+00:00",
             "why": "made before any forward data exists (the forward window starts after last_bar_utc_before_seal)"}


def _csv(path: Path, rows: list[dict]) -> str:
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    return str(path)


def _xbt_rows(counted=None, blank=()) -> list[dict]:
    out = []
    for t, p, r in XBT_TAIL:
        d = {"market": "kraken:XBTUSD:10080", "open_utc": t, "position": "" if p is None else repr(p),
             "net_ret": "" if (r is None or t in blank) else repr(r)}
        if counted is not None:
            d["counted"] = int(t in counted)
        out.append(d)
    return out


def _quiet_stderr(f, *a):
    import contextlib
    import io
    with contextlib.redirect_stderr(io.StringIO()):
        return f(*a)


def _cli(argv: list[str]) -> int:
    """main() for the selftest: stderr silenced, argparse's SystemExit turned into its code; anything main() lets
    escape is returned as a string, so a check fails instead of the selftest crashing (a traceback exits 1)."""
    try:
        return _quiet_stderr(main, argv)
    except SystemExit as e:
        return int(e.code or 0)
    except Exception as e:  # noqa: BLE001
        return f"raised {type(e).__name__}"


def _selftest() -> int:
    import tempfile
    ok, k = 0, 0

    def check(name, cond):
        nonlocal ok, k
        k += 1
        ok += bool(cond)
        print(("ok   " if cond else "FAIL ") + name)

    td = tempfile.TemporaryDirectory(prefix="sfc_")
    tmp = Path(td.name)
    try:
        _checks(tmp, check)
    finally:
        td.cleanup()
    check("the selftest's temporary folder is gone afterwards", not tmp.exists())
    print(f"selftest {ok}/{k}")
    return 0 if ok == k else 1


def _checks(tmp: Path, check) -> None:
    # 1. H-TREND-1 as sealed (chain seq 0 + seq 1's sentence), on the real XBTUSD tail held at sealing.
    # The CSV is the cache as held at sealing, so the data's as-of time is the seal's.
    a = census(H_TREND_1, [{k_: str(v) for k_, v in d.items()} for d in _xbt_rows()],
               {"data_asof_utc": H_TREND_1["sealed_utc"]})
    by_t = {r["t"]: r for r in a["bars"]}
    b05 = by_t[1793836800]
    check("2026-11-05 bar OPENED_BEFORE_SEAL at ~55 h and FORMING at sealing (finding 22)",
          {"OPENED_BEFORE_SEAL", "FORMING"} <= set(b05["flags"]) and abs(b05["hours_seen_at_seal"] - 55.32) < 0.05
          and iso(1793836800).startswith("2026-11-05"))
    check("'made before any forward data exists' is FALSE (chain seq 7) and the body's claim exits 1",
          a["no_forward_data_sentence"]["true"] is False and a["exit"] == 1)
    ph = by_t[1793232000]
    check("last closed bar PHANTOM_COST_ONLY, ret -2.65e-07 = 0.001*|0.08741427-0.08767976| (finding 13)",
          {"LAST_NO_NEXT_OPEN", "PHANTOM_COST_ONLY"} <= set(ph["flags"]) and abs(ph["ret"] + 2.6548e-07) < 1e-11)

    # 2. The review's replay (fwd.py): seal moved back 3 weeks, here to a bar boundary so only the phantom differs.
    #    Data fetched 2026-11-07, so 2026-11-05 is forming and 2026-10-29 is the last closed bar.
    rb = dict(H_TREND_1, last_bar_utc_before_seal=1791417600, sealed_utc="2026-10-15T00:00:00Z",
              data_asof_utc="2026-11-07T07:19:28Z")
    rb.pop("why"), rb.pop("claim_utc")
    # The pre-fix scorer counted the phantom 2026-10-29 week: a `counted` column is what proves it.
    pre = _csv(tmp / "prefix.csv", _xbt_rows(counted={1792022400, 1792627200, 1793232000}))
    pre_nocnt = _csv(tmp / "prefix_nocnt.csv", _xbt_rows())
    fix = _csv(tmp / "fixed.csv", _xbt_rows(counted={1792022400, 1792627200}))
    # The fixed wild/score.py (`r[-1] = np.nan`) and htrend1r_cutoff_fix.py export the phantom's net_ret BLANK.
    nan = _csv(tmp / "nantail.csv", _xbt_rows(blank={1793232000}))
    (tmp / "body.json").write_text(json.dumps({"body": rb}), encoding="utf-8")
    rb_noasof = {k_: v for k_, v in rb.items() if k_ != "data_asof_utc"}
    (tmp / "body_noasof.json").write_text(json.dumps({"body": rb_noasof}), encoding="utf-8")
    cp = census(rb, load_bars(pre))
    cf = census(rb, load_bars(fix))
    check("pre-fix counting (last bar kept, open < cutoff) gives n one too high and exits 1; fixed exits 0",
          cp["n_counted_by_scorer"] == 3 and cp["n_corrected"] == 2 and cp["exit"] == 1
          and cf["n_counted_by_scorer"] == 2 and cf["exit"] == 0
          and main([str(tmp / "body.json"), pre, "--quiet"]) == 1 and main([str(tmp / "body.json"), fix, "--quiet"]) == 0)
    cu = census(rb, load_bars(pre_nocnt))
    check("the same phantom export WITHOUT `counted`: COUNTED_UNKNOWN, exit 2 (the keep rule is a guess, never proof)",
          cu["exit"] == 2 and any(x.startswith("COUNTED_UNKNOWN") for x in cu["exit_reasons"])
          and cu["counted_source"] != "column")
    cn = census(rb, load_bars(nan))
    nb = {r["t"]: r for r in cn["bars"]}
    check("fixed scorer's NaN-tail export (phantom net_ret blank) exits 0 with n 2: 2026-10-22 COMPLETE, the blanked "
          "2026-10-29 LAST_NO_NEXT_OPEN+NO_RETURN uncounted; without --asof it exits 2, never 1",
          cn["exit"] == 0 and cn["n_counted_by_scorer"] == 2 and cn["n_corrected"] == 2
          and nb[1792627200]["complete"] and nb[1792627200]["counted"]
          and set(nb[1793232000]["flags"]) == {"LAST_NO_NEXT_OPEN", "NO_RETURN"} and not nb[1793232000]["counted"]
          and main([str(tmp / "body.json"), nan, "--quiet"]) == 0
          and _quiet_stderr(main, [str(tmp / "body_noasof.json"), nan, "--quiet"]) == 2
          and main([str(tmp / "body_noasof.json"), nan, "--quiet", "--asof", "1794009600"]) == 0)
    # A scorer that counts a bar it had no return for (a loader gap filled as a week): NO_RETURN alone, exit 1.
    gap = census(rb, load_bars(_csv(tmp / "gap.csv", _xbt_rows(counted={1792022400, 1792627200}, blank={1792022400}))))
    g = {r["t"]: r for r in gap["bars"]}[1792022400]
    check("a counted bar with a blank net_ret is NO_RETURN (its only flag) and exits 1",
          g["flags"] == ["NO_RETURN"] and g["counted"] and gap["exit"] == 1)

    # 3. H-TREND-1R's cutoff: 1762473600 was labelled 2026-11-07 (seq 4, 5); END 1794009600 (seq 6).
    first, last_bin = 1549843200, 1782691200                       # seq 6 first week; Binance 1w files end 2026-06-29
    grid = {"binance:A": range(first, last_bin + 1, 604800),
            "binance:B": range(first + 100 * 604800, first + 251 * 604800, 604800),   # listed late, delisted early
            "binance:C": range(1767571200, 1793577600 + 1, 604800)}                   # runs to 2026-11-02 (> END)
    bars = [{"market": m, "open_utc": str(t), "net_ret": "0.001"} for m, ts in grid.items() for t in ts]
    r1r = {"sealed_utc": "2026-11-07T08:20:37Z", "cost_per_side": 0.001, "bar_seconds": 604800,
           "test": "one-sided t-test of the mean, PASS if p < 0.05"}
    bad = census(dict(r1r, cutoff=1762473600, end_label="2026-11-07"), bars)
    good = census(dict(r1r, end_utc=1794009600, end_label="2026-11-07"), bars)
    END = 1794009600                                                # htrend1r_cutoff_fix.py, transcribed literally
    fix_keep = {(m, t) for m, ts in grid.items() for t in list(ts)[:-1] if t + 7 * 86400 <= END}
    ours = {(r["market"], r["t"]) for r in good["bars"] if r["complete"]}
    cc = census(dict(r1r, end_utc=1794009600, end_label="2026-11-07", convention="close-to-close"), bars)
    c_nov2 = [r for r in cc["bars"] if r["market"] == "binance:C" and r["t"] == 1793577600][0]
    check("cutoff 1762473600 labelled 2026-11-07 -> END_LABEL MISMATCH (2025-11-07), exit 1",
          bad["end_check"]["END_LABEL"] == "MISMATCH" and bad["end_check"]["decodes_to"].startswith("2025-11-07")
          and bad["exit"] == 1 and bad["keep_rule_drops_complete"] > 0)
    check("END 1794009600 keeps exactly htrend1r_cutoff_fix.py's weeks; last kept 2026-06-22 (seq 6)",
          good["end_check"]["END_LABEL"] == "match" and ours == {(m, float(t)) for m, t in fix_keep}
          and max(t for m, t in ours if m == "binance:A") == 1782086400 and iso(1782086400).startswith("2026-06-22")
          and c_nov2["flags"] == ["ENDS_AFTER_CUTOFF"])          # close-to-close: the 2026-11-02 week ends past END
    ca = census(dict(r1r, end_utc=1794009600, end_label="2026-11-07", convention="close-to-close",
                     data_asof_utc="2026-11-07T08:20:37Z"), bars)
    c_nov2a = [r for r in ca["bars"] if r["market"] == "binance:C" and r["t"] == 1793577600][0]
    check("close-to-close with data_asof_utc: the 2026-11-02 week (closes 2026-11-09) is FORMING; no LAST_NO_NEXT_OPEN",
          set(c_nov2a["flags"]) == {"ENDS_AFTER_CUTOFF", "FORMING"}
          and not any("LAST_NO_NEXT_OPEN" in r["flags"] for r in ca["bars"]))

    # 4. Student t as sealed against the normal z the scorer used (finding 14).
    pt, pz = t_sf(1.66, 51), z_sf(1.66)
    xs = [1.66 / math.sqrt(52) + (1 if i % 2 else -1) for i in range(52)]
    m_, sd_ = sum(xs) / 52, math.sqrt(sum((x - sum(xs) / 52) ** 2 for x in xs) / 51)
    xs = [m_ + (x - m_) / sd_ for x in xs]                      # sd exactly 1 -> t = 1.66
    st = _stats(xs, "t", 0.05, 52)
    check("p_t(t=1.66, n=52) = 0.0515 vs p_z = 0.0485, T_VS_Z_FLIP at 0.05",
          abs(pt - 0.0515) < 1e-3 and abs(pz - 0.0485) < 1e-3 and st["T_VS_Z_FLIP"] and st["verdict"] == "FAIL"
          and abs(t_sf(2.228, 10) - 0.025) < 2e-4 and abs(t_sf(0.0, 7) - 0.5) < 1e-12)

    # 5. The decoder is epoch-literal-dater's when that sibling ships, and importing it leaves no bytecode there.
    sib = _HERE.parent / "epoch-literal-dater"
    check(f"epoch decoder ({DECODER}): 1794009600 (s) and 1794009600000 (ms) -> 2026-11-07, 1762473600 -> 2025-11-07",
          iso(1794009600).startswith("2026-11-07") and iso(1794009600000).startswith("2026-11-07")
          and iso(1762473600).startswith("2025-11-07"))
    if (sib / "epoch_literal_dater.py").is_file():
        check("the shared epoch-literal-dater decode() is in use and left no __pycache__ in its folder",
              DECODER.startswith("epoch-literal-dater") and not (sib / "__pycache__").exists())
    else:
        print("SKIP shared decoder: epoch-literal-dater is not beside this skill; the local s/ms/us/ns rule was used")

    # 6. last_bar_utc_before_seal in milliseconds must decode like every other epoch, not class every bar PRE_SEAL
    #    and call the "no forward data" sentence TRUE (skeptic repro bodyA.json).
    a_ms = census(dict(H_TREND_1, last_bar_utc_before_seal=1793232000000), [{k_: str(v) for k_, v in d.items()}
                  for d in _xbt_rows()], {"data_asof_utc": H_TREND_1["sealed_utc"]})
    check("last_bar_utc_before_seal given in ms (1793232000000) classifies exactly like seconds: 55.3 h, FALSE, exit 1",
          [r["flags"] for r in a_ms["bars"]] == [r["flags"] for r in a["bars"]]
          and a_ms["no_forward_data_sentence"] == a["no_forward_data_sentence"] and a_ms["exit"] == 1)

    # 7. A loader that KEEPS the forming bar (ccxt fetch_ohlcv's default): the last closed bar's next open is in the
    #    scorer's data, so its open-to-open return is real; LAST_NO_NEXT_OPEN belongs on the last row present.
    keep_rows = [{"market": "m", "open_utc": str(t), "position": "0.1", "net_ret": ret,
                  "counted": str(int(ret != ""))} for t, ret in ((1792022400, "0.003334"), (1792627200, "0.007465"),
                                                                 (1793232000, "-0.007140"), (1793836800, ""))]
    kb = dict(rb, loader_keeps_forming=True)
    ck = census(kb, keep_rows)
    kk = {r["t"]: r for r in ck["bars"]}
    kcsv = _csv(tmp / "keeps.csv", keep_rows)
    check("loader_keeps_forming: 2026-10-29 COMPLETE (its next open is the kept forming bar), the forming row "
          "LAST_NO_NEXT_OPEN, n 3, exit 0; --loader-keeps-forming exits 0 with or without --asof, 1 without the flag",
          ck["exit"] == 0 and kk[1793232000]["complete"] and ck["n_counted_by_scorer"] == 3
          and set(kk[1793836800]["flags"]) == {"FORMING", "NO_RETURN", "LAST_NO_NEXT_OPEN"}
          and _cli([str(tmp / "body.json"), kcsv, "--quiet", "--loader-keeps-forming"]) == 0
          and _cli([str(tmp / "body_noasof.json"), kcsv, "--quiet", "--loader-keeps-forming"]) == 0
          and _cli([str(tmp / "body.json"), kcsv, "--quiet"]) == 1)

    # 8. The test's name: "first test" / "last test" are not a t-test; both names at once is a status, not a guess.
    def named(txt):
        return settings({"score": txt})["test"]
    amb = _stats(xs, named("one-sided t-test under the normal approximation"), 0.05, 52)
    check("'z-test under the normal approximation, the first test' -> z; 'the last test uses a normal z-test' -> z; "
          "'Student t, the last test' -> t; t-test + normal -> AMBIGUOUS, verdict TEST_AMBIGUOUS",
          named("one-sided z-test under the normal approximation, the first test of this rule") == "z"
          and named("the last test uses a normal z-test") == "z" and named("Student t, the last test") == "t"
          and named("one-sided t-test; PASS if p < 0.05") == "t" and amb["verdict"] == "TEST_AMBIGUOUS")

    # 9. The `counted` column as other tools write it: pandas floats (1.0), R / Excel (TRUE), yes. The pre-fix scorer
    #    counted the phantom 2026-10-29 week, so each spelling must exit 1 like counted=1; an unknown value exits 2.
    pre_cnt = {1792022400, 1792627200, 1793232000}
    spell_exits = {}
    for name_, (yes, no) in {"float": ("1.0", "0.0"), "TRUE": ("TRUE", "FALSE"), "yes": ("Yes", "no"),
                             "int": ("1", "0")}.items():
        rows_ = _xbt_rows(counted=pre_cnt)
        for d in rows_:
            d["counted"] = yes if d["counted"] else no
        spell_exits[name_] = _cli([str(tmp / "body.json"), _csv(tmp / f"c_{name_}.csv", rows_), "--quiet"])
    odd = _xbt_rows(counted=pre_cnt)
    odd[3]["counted"] = "2"
    blank = _xbt_rows(counted=pre_cnt)
    blank[2]["counted"] = ""
    check("counted spelled 1.0 / TRUE / Yes exits 1 like counted=1 (phantom counted); '2' or blank exits 2",
          spell_exits == {"float": 1, "TRUE": 1, "yes": 1, "int": 1}
          and _cli([str(tmp / "body.json"), _csv(tmp / "c_odd.csv", odd), "--quiet"]) == 2
          and _cli([str(tmp / "body.json"), _csv(tmp / "c_blank.csv", blank), "--quiet"]) == 2)

    # 10. Chain seq 1 as written: the false sentence, made_utc, and no last_bar_utc_before_seal / sealed_utc. The
    #     sentence cannot be checked from this body alone: a status and exit 2, never a silent exit 0.
    seq1 = {"amends": "H-TREND-1", "made_utc": "2026-11-07T07:36:19.735169+00:00",
            "why": "made before any forward data exists (the forward window starts after last_bar_utc_before_seal)"}
    (tmp / "seq1.json").write_text(json.dumps({"body": seq1, "seq": 1}), encoding="utf-8")
    tail2 = _csv(tmp / "tail2.csv", [{"market": "m", "open_utc": "1793232000", "position": "0.0874", "net_ret": ""},
                                     {"market": "m", "open_utc": "1793836800", "position": "", "net_ret": ""}])
    s1 = census(seq1, load_bars(tail2), {"data_asof_utc": "2026-11-07T07:19:28Z"})
    check("seq 1 alone (claim, no last_bar / sealed_utc): NO_FORWARD_CLAIM_UNVERIFIABLE, exit 2",
          s1["no_forward_data_sentence"] is not None
          and s1["no_forward_data_sentence"].get("status") == "NO_FORWARD_CLAIM_UNVERIFIABLE" and s1["exit"] == 2
          and _cli([str(tmp / "seq1.json"), tail2, "--quiet", "--asof", "2026-11-07T07:19:28Z"]) == 2)

    # 11. The chain writes an amendment's time as made_utc (seq 1, 3, 7). Sealed on the 2026-11-05 bar boundary, the
    #     sentence written 2026-11-07 07:36 is false: the first forward week had been open ~55.6 h.
    madeb = {"sealed_utc": "2026-11-05T00:00:00Z", "last_bar_utc_before_seal": 1793232000, "bar_seconds": 604800,
             "cost_per_side": 0.001, "score": "one-sided t-test; PASS if p < 0.05",
             "made_utc": "2026-11-07T07:36:19Z", "why": "made before any forward data exists"}
    mb = census(madeb, load_bars(tail2), {"data_asof_utc": "2026-11-07T07:19:28Z"})
    nf = mb["no_forward_data_sentence"]
    check("made_utc is the sentence's time: 2026-11-05 boundary seal, written 07:36 on 11-07 -> FALSE (~55.6 h), exit 1",
          nf["true"] is False and nf["sentence_written"] == "2026-11-07T07:36:19Z"
          and "55.6" in nf["why"] and mb["exit"] == 1)

    # 12. Text readers: alpha only from a standalone p, "normal" only as the normal approximation / distribution, and
    #     the sentence also when worded "prior to any forward data".
    check("'step < 0.5' sets no alpha; 'normal market conditions' + t-test -> t; 'prior to any forward data' is a claim",
          settings({"score": "one-sided t-test; step < 0.5 in normal market conditions"})["alpha"] is None
          and settings({"score": "one-sided t-test; step < 0.5 in normal market conditions"})["test"] == "t"
          and settings({"score": "t-test, p < 0.05"})["alpha"] == 0.05
          and settings({"why": "made prior to any forward data"})["claims_no_forward"])

    # 13. Chain seq 7 QUOTES seq 1's sentence to retract it. Merged with seq 0's fields (as SKILL.md says to merge an
    #     amendment) it asserts nothing: a clean case, exit 0, never "body claims no forward data existed; false".
    seq0 = {k_: v for k_, v in H_TREND_1.items() if k_ not in ("why", "claim_utc", "bar_seconds", "convention")}
    seq7 = dict(seq0, amends="H-TREND-1", corrects_seq=1, made_utc="2026-11-07T11:39:29Z",
                kind_of_entry="correction of seq 1's wording (seq 1 stays as written)",
                statement="seq 1 says it was 'made before any forward data exists'. That was not so: H-TREND-1's "
                          "last_bar_utc_before_seal is 2026-10-29 00:00 UTC, so the next weekly bar opened 2026-11-05, "
                          "two days before sealing (2026-11-07 07:19 UTC) and before seq 1 (07:36 UTC), and part of it "
                          "was visible. Nothing else about H-TREND-1 changes.")
    tail7 = _csv(tmp / "tail7.csv", [{"market": "kraken:XBTUSD:10080", "open_utc": t, "position": p_, "net_ret": ""}
                                     for t, p_ in ((1792627200, "0.0877"), (1793232000, "0.0874"))])
    (tmp / "seq7.json").write_text(json.dumps({"body": seq7, "seq": 7}), encoding="utf-8")
    c7 = census(seq7, load_bars(tail7), {"data_asof_utc": "2026-11-07T11:39:29Z", "bar_seconds": 604800})
    unq = census(dict(seq7, statement="seq 1 says it was made before any forward data exists; this entry replaces that wording"),
                 load_bars(tail7), {"data_asof_utc": "2026-11-07T11:39:29Z", "bar_seconds": 604800})
    neg = census(dict(seq0, made_utc="2026-11-07T11:39:29Z", note="It was not made before any forward data existed."),
                 load_bars(tail7), {"data_asof_utc": "2026-11-07T11:39:29Z", "bar_seconds": 604800})
    check("seq 7 merged with seq 0 (the claim only quoted, to retract it) exits 0; an unquoted mention in a correction "
          "or a negated one is NO_FORWARD_MENTION_UNASSESSED, exit 2; never exit 1",
          c7["exit"] == 0 and not c7["settings"]["claims_no_forward"]
          and _cli([str(tmp / "seq7.json"), tail7, "--quiet", "--asof", "2026-11-07T11:39:29Z",
                    "--bar-seconds", "604800"]) == 0
          and unq["exit"] == 2 and unq["no_forward_data_sentence"]["status"] == "NO_FORWARD_MENTION_UNASSESSED"
          and neg["exit"] == 2 and neg["no_forward_data_sentence"]["status"] == "NO_FORWARD_MENTION_UNASSESSED")

    # 14. A correctly fixed H-TREND-1 export (wild/score.py now also keeps only open >= sealed_utc): 52 forward weeks
    #     in two markets, the partly seen 2026-11-05 week and each last closed bar carrying returns or blanks as the
    #     scorer left them, no `counted` column. The tool cannot know the 2026-11-05 week was not counted: exit 2, never
    #     the false exit 1 it gave before; with the true `counted` column, exit 0.
    W = 604800
    rows14 = []
    for mk, n_wk in (("A", 55), ("B", 33)):
        for i in range(n_wk):
            t = 1793232000 + i * W
            last = i == n_wk - 1
            rows14.append({"market": mk, "open_utc": str(t), "position": "0.1",
                           "net_ret": "" if last else repr(0.01 * ((i * 7919) % 13 - 6)),
                           "counted": "0" if (last or t < 1793900000) else "1"})
    asof14 = str(1793232000 + 55 * W)
    b14 = dict(seq0, data_asof_utc=asof14, bar_seconds=W)
    nocnt14 = [{k_: v for k_, v in d.items() if k_ != "counted"} for d in rows14]
    c14, c14c = census(b14, nocnt14), census(b14, rows14)
    check("fixed H-TREND-1 export without `counted` (2026-11-05 week has a return, scorer dropped it): exit 2 "
          "COUNTED_UNKNOWN, not 1; the current-rule count excludes it; with the true `counted` column exit 0, n 52",
          c14["exit"] == 2 and not c14["keep_rule_now_admits_noncomplete"]
          and c14c["exit"] == 0 and c14c["n_counted_by_scorer"] == 52 == c14c["n_corrected"])

    # 15. `convention` must be a known spelling: 'o2o' is open-to-open (the phantom still exits 1), and an unknown
    #     spelling exits 2, never a silent close-to-close that skips LAST_NO_NEXT_OPEN.
    conv = {}
    for name_, v in (("o2o", "o2o"), ("long", "open-to-open"), ("odd", "next-open to next-open")):
        (tmp / f"conv_{name_}.json").write_text(json.dumps(dict(rb, convention=v)), encoding="utf-8")
        conv[name_] = _cli([str(tmp / f"conv_{name_}.json"), pre, "--quiet"])
    check("convention 'o2o' exits 1 on the counted phantom like 'open-to-open'; 'next-open to next-open' exits 2",
          conv == {"o2o": 1, "long": 1, "odd": 2})

    # 16. The first forward bar opens at last_bar + bar, even when the CSV skips it (a loader gap or a later export
    #     start): a seal 3 days into that week makes the sentence FALSE, not TRUE.
    gapb = dict(madeb, sealed_utc="2026-11-08T00:00:00Z", made_utc="2026-11-08T00:00:00Z")
    gap16 = census(gapb, [{"market": "m", "open_utc": str(1793232000 + 2 * W), "net_ret": "0.001", "counted": "0"}],
                   {"data_asof_utc": str(1793232000 + 3 * W)})
    check("CSV missing the 2026-11-05 week: first forward open is still 2026-11-05, the sentence FALSE, exit 1",
          gap16["no_forward_data_sentence"]["first_forward_open"].startswith("2026-11-05")
          and gap16["no_forward_data_sentence"]["true"] is False and gap16["exit"] == 1)

    # 17. Nit: END in milliseconds against second-unit opens is noted (a raw compare would keep every bar).
    unitn = census(dict(r1r, end_utc=1794009600000, end_label="2026-11-07"), bars)
    check("END given in ms against bars in s: a note names the unit mismatch; the END_LABEL still matches",
          any("ms literal" in n for n in unitn["notes"]) and unitn["end_check"]["END_LABEL"] == "match"
          and not any("literal" in n for n in good["notes"]))

    def safe(fn):
        try:
            return fn()
        except Exception as e:  # noqa: BLE001 - a check that raises is a FAIL, not a crash
            print(f"     ({type(e).__name__}: {e})")
            return False

    # 18. The sealed test's window: H-TREND-1 is "over the 52 weeks after last_bar_utc_before_seal", and wild/score.py
    #     tests r[:52] only, "NOT DUE" before then. 60 counted weeks whose first 52 average zero and whose last 8 gain:
    #     every bar together PASSes, the sealed first-52 test FAILs. 10 weeks: NOT_DUE, never PASS.
    t0 = 1793836800 + W                                          # 2026-11-12, the first week opening after sealing
    r60 = [0.02 * (1 if i % 2 else -1) + (0.001 if i % 4 < 2 else -0.001) for i in range(52)] + [0.05] * 8
    w_rows = [{"market": "m", "open_utc": str(t0 + i * W), "position": "0.1", "net_ret": repr(x), "counted": "1"}
              for i, x in enumerate(r60)] + [{"market": "m", "open_utc": str(t0 + 60 * W), "position": "0.1",
                                              "net_ret": "", "counted": "0"}]
    wb = dict(seq0, bar_seconds=W, data_asof_utc=str(t0 + 61 * W))

    def c18():
        cw = census(wb, w_rows)
        w10 = [dict(d) for d in w_rows[:10]] + [{"market": "m", "open_utc": str(t0 + 10 * W), "position": "0.1",
                                                  "net_ret": "", "counted": "0"}]
        cw10 = census(dict(wb, data_asof_utc=str(t0 + 11 * W)), w10)
        cws = census(dict(wb, score="one-sided t-test of the pooled weekly net returns; PASS if p < 0.05",
                          statement="earns a positive Sharpe over the NEXT 52 weekly bars after sealing"), w_rows)
        f52 = r60[:52]
        m52 = sum(f52) / 52
        p52 = t_sf(m52 / math.sqrt(sum((x - m52) ** 2 for x in f52) / 51) * math.sqrt(52), 51)
        return (_stats(r60, "t", 0.05, 52)["verdict"] == "PASS"
                and cw["settings"]["window_bars"] == 52 and cw["corrected_stats"]["n"] == 52
                and cw["corrected_stats"]["verdict"] == "FAIL" and abs(cw["corrected_stats"]["p_t"] - p52) < 1e-12
                and cw["scorer_stats"]["verdict"] == "FAIL"
                and cw10["corrected_stats"]["verdict"].startswith("NOT_DUE")
                and "42" in cw10["corrected_stats"]["verdict"]
                and cws["corrected_stats"]["verdict"].startswith("WINDOW_UNAPPLIED")
                and settings({"score": "the sealed 52-week test", "bar_seconds": W})["window_bars"] == 52
                and settings({"score": "one-sided t-test, PASS if p < 0.05", "bar_seconds": W})["window_bars"] is None)
    check("sealed window '52 weeks after last_bar': 60 counted weeks -> the test runs on the first 52 (FAIL, p_t as "
          "wild/score.py's r[:52]) though all 60 PASS; 10 weeks -> NOT_DUE; a window only in the statement -> "
          "WINDOW_UNAPPLIED, never PASS/FAIL", safe(c18))

    # 19. Reported speech with no quotes and no corrects_seq: a reporting verb before the sentence, or a negation
    #     opening the next one, makes it a mention (exit 2), never the body's assertion (a false exit 1). Sentences
    #     never run across fields: another field's "not" leaves an asserted sentence asserted.
    def c19():
        rs = [census(dict(seq0, made_utc="2026-11-07T12:00:00Z", note=note), load_bars(tail7),
                     {"data_asof_utc": "2026-11-07T12:00:00Z", "bar_seconds": W})
              for note in ("seq 1 said it was made before any forward data exists. That was not so.",
                           "Seq 1 claimed: made before any forward data exists. Wrong; the 2026-11-05 week had opened.",
                           "Made before any forward data exists. That was not so.",
                           "seq 1 said it was made before any forward data exists")]
        fld = census(dict(H_TREND_1, why=H_TREND_1["why"] + ".", zz_note="Not reviewed yet."),
                     [{k_: str(v) for k_, v in d.items()} for d in _xbt_rows()], {"data_asof_utc": H_TREND_1["sealed_utc"]})
        # inside a correction (corrects_seq) with no verb or negation at all: still only a mention
        rs.append(census(dict(seq7, statement="The wording made before any forward data exists is replaced here."),
                         load_bars(tail7), {"data_asof_utc": "2026-11-07T11:39:29Z", "bar_seconds": W}))
        return (all(c["exit"] == 2 and c["no_forward_data_sentence"].get("status") == "NO_FORWARD_MENTION_UNASSESSED"
                    for c in rs) and fld["exit"] == 1 and fld["settings"]["claims_no_forward"])
    check("unquoted reported speech ('seq 1 said ... That was not so.', 'Seq 1 claimed: ... Wrong;') exits 2 "
          "NO_FORWARD_MENTION_UNASSESSED, not 1; another field's negation leaves an assertion asserted (exit 1)",
          safe(c19))

    # 20. Bad input never exits 1 (1 means a defect is proven): wrong JSON types and a non-dict body exit 2.
    bad_exits = {}
    for name_, body_ in (("alpha list", dict(seq0, alpha=[0.05])), ("cost dict", dict(seq0, cost_per_side={"x": 1})),
                         ("body list", [1, 2]), ("bar_seconds str", dict(seq0, bar_seconds="weekly")),
                         ("alpha bool", dict(seq0, alpha=True))):
        (tmp / "badin.json").write_text(json.dumps({"body": body_}), encoding="utf-8")
        bad_exits[name_] = _cli([str(tmp / "badin.json"), tail7, "--quiet", "--asof", "2026-11-07T11:39:29Z"])
    (tmp / "deep.json").write_text("[" * 200_000 + "]" * 200_000, encoding="utf-8")     # RecursionError in json
    bad_exits["deep nesting"] = _cli([str(tmp / "deep.json"), tail7, "--quiet"])
    (tmp / "inf.json").write_text('{"body": {"last_bar_utc_before_seal": 1e400, "sealed_utc": "2026-11-07T07:19:28Z"}}',
                                  encoding="utf-8")                                   # OverflowError in the decoder
    bad_exits["last_bar 1e400"] = _cli([str(tmp / "inf.json"), tail7, "--quiet", "--asof", "2026-11-07T11:39:29Z"])

    def named_error():
        try:
            census(dict(seq0, alpha=[0.05]), load_bars(tail7), {"data_asof_utc": "2026-11-07T11:39:29Z"})
        except ValueError as e:
            return "alpha" in str(e)
        return False
    check("bad input (alpha [0.05], cost {'x': 1}, body [1, 2], bar_seconds 'weekly', alpha true, 200k-deep JSON, "
          "last_bar 1e400) exits 2, never a traceback's 1; a wrong type is a ValueError naming the field",
          (set(bad_exits.values()) == {2} or print(f"     {bad_exits}")) and safe(named_error))

    # 21. A counted net_ret of inf: mean, sd and p are undefined, so the verdict is a status, not FAIL (nan < alpha).
    def c21():
        inf_rows = [{"market": "m", "open_utc": str(t0 + i * W), "position": "0.1", "net_ret": x, "counted": c_}
                    for i, (x, c_) in enumerate((("0.01", "1"), ("0.02", "1"), ("inf", "1"), ("0.01", "1"), ("", "0")))]
        ci = census(dict(wb, data_asof_utc=str(t0 + 5 * W), score="one-sided t-test; PASS if p < 0.05"), inf_rows)
        return (ci["corrected_stats"].get("verdict") == "UNDECIDABLE"
                and ci["corrected_stats"].get("status") == "NONFINITE_RETURN"
                and _stats([0.01, float("nan"), 0.02], "t", 0.05, 52)["verdict"] == "UNDECIDABLE")
    check("a counted net_ret of inf gives verdict UNDECIDABLE (NONFINITE_RETURN), never PASS or FAIL", safe(c21))

    # 22. Default mode (loader dropped the forming bar) with --asof, but a FORMING row carries a net_ret: the scorer's
    #     loader kept the forming bar (or --asof is too early). Contradicting evidence -> exit 2, not the false exit 1
    #     LAST_NO_NEXT_OPEN on the real last closed week; --loader-keeps-forming exits 0.
    kf = [dict(d) for d in keep_rows]
    kf[-1]["net_ret"] = "-0.0000001"
    kfcsv = _csv(tmp / "kf.csv", kf)
    check("a FORMING row with a net_ret in default mode: exit 2 (the loader kept the forming bar), not 1; "
          "with --loader-keeps-forming exit 0",
          _cli([str(tmp / "body.json"), kfcsv, "--quiet"]) == 2
          and _cli([str(tmp / "body.json"), kfcsv, "--quiet", "--loader-keeps-forming"]) == 0)

    # 23. Nit: an END literal one second before the stated date's midnight is a MISMATCH (it moves the boundary week)
    #     and a note says by how much.
    def c23():
        sec = census(dict(r1r, end_utc=1794009599, end_label="2026-11-07"), bars)
        return (sec["end_check"]["END_LABEL"] == "MISMATCH" and sec["exit"] == 1
                and any("1 s before" in n for n in sec["notes"]))
    check("END 1794009599 labelled 2026-11-07: END_LABEL MISMATCH (exit 1) with a note that it is 1 s before midnight",
          safe(c23))


def main(argv: list[str]) -> int:
    import argparse
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("body")
    ap.add_argument("bars")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--quiet", action="store_true")
    ap.add_argument("--end")
    ap.add_argument("--end-label")
    ap.add_argument("--asof", help="when the scorer's data was fetched (epoch or ISO); body key data_asof_utc")
    ap.add_argument("--bar-seconds", type=float)
    ap.add_argument("--convention", choices=["open-to-open", "close-to-close"])
    ap.add_argument("--cost", type=float)
    ap.add_argument("--alpha", type=float)
    ap.add_argument("--loader-keeps-forming", action="store_true",
                    help="the scorer's loader kept the forming bar (default: it dropped it, as wild/score.py does)")
    a = ap.parse_args(argv)
    try:
        c = census(load_body(a.body), load_bars(a.bars),
                   {"end_utc": a.end, "end_label": a.end_label, "bar_seconds": a.bar_seconds,
                    "convention": a.convention, "cost": a.cost, "alpha": a.alpha, "data_asof_utc": a.asof,
                    "loader_keeps_forming": True if a.loader_keeps_forming else None})
        if not a.quiet:
            if a.json:
                c = dict(c, bars=[_brief(r) | {"counted": r["counted"]} for r in c["bars"]])
                print(json.dumps(c, indent=1, default=str))
            else:
                print(report(c))
    except (OSError, ValueError, KeyError, TypeError, AttributeError, ArithmeticError, csv.Error) as e:
        print(f"INPUT_ERROR: {type(e).__name__}: {e}", file=sys.stderr)
        return 2
    except Exception as e:  # noqa: BLE001 - exit 1 means "defect proven"; a crash must never read as one
        print(f"ERROR (unassessed): {type(e).__name__}: {e}", file=sys.stderr)
        return 2
    return c["exit"]


if __name__ == "__main__":
    sys.exit(_selftest() if "--selftest" in sys.argv[1:] else main(sys.argv[1:]))
