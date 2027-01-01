"""The real usage meter: Claude Code hands the status line `rate_limits` (five_hour and seven_day: used_percentage
0-100 and resets_at), the account's own meter, not an estimate. Deck keeps each change in the live link's RAM.

From it:
- now(): plan_used for a ledger row, as GithubMaster's bench writes it ({"seven_day": 0.28, "five_hour": 0.4}, shares).
- forecast(): a Kalman local-level-and-trend filter over this week's readings (autotrade skill-library kalman-filter,
  local_trend) gives the burn rate per hour, the fill expected at the reset, and the chance of reaching 100% first.
- pressure(): the price of a dollar of meter. Every router multiplies cost by (1 + pressure), so all of them get
  cheaper together as the week fills (Lagrangian shadow price), instead of one separate quota router.
- split(): a fractional-Kelly split of what is left of the week across sessions that run at once.
"""
import math
import time

KEEP = 2000          # readings kept per window
WINDOWS = ("five_hour", "seven_day")


def see(ram: dict, rl: dict, t: float) -> bool:
    """Record a status line's rate_limits. True when a value changed (only changes are kept)."""
    if not isinstance(rl, dict):
        return False
    m = ram.setdefault("meter", {})
    changed = False
    for w in WINDOWS:
        got = rl.get(w)
        if not isinstance(got, dict) or not isinstance(got.get("used_percentage"), (int, float)):
            continue
        pct, resets = float(got["used_percentage"]), float(got.get("resets_at") or 0)
        cur = m.get(w) or {}
        if cur.get("pct") == pct and cur.get("resets") == resets:
            continue
        hist = cur.get("hist") or []
        if cur.get("resets") and resets and abs(resets - cur["resets"]) > 3600:  # a new window began
            hist = []
        hist = (hist + [[round(t, 1), pct]])[-KEEP:]
        m[w] = {"pct": pct, "resets": resets, "t": t, "hist": hist}
        changed = True
    return changed


def now(ram: dict) -> dict:
    """plan_used as shares (0-1), GithubMaster's bench row field."""
    m = (ram or {}).get("meter") or {}
    return {w: round(m[w]["pct"] / 100, 4) for w in WINDOWS if isinstance(m.get(w), dict) and "pct" in m[w]}


def local_trend(ys: list, q_level: float = 0.5, q_slope: float = 0.05, r: float = 1.0) -> tuple:
    """Kalman filter for level+slope (per step). Returns (level, slope, var_level, var_slope, cov). Copied in spirit
    from autotrade skill-library/kalman-filter/kalman.py local_trend: stdlib only."""
    if not ys:
        return 0.0, 0.0, 1e6, 1e6, 0.0
    lv, sl = ys[0], 0.0
    p00, p01, p11 = 10.0, 0.0, 1.0
    for y in ys[1:]:
        # predict
        lv, sl = lv + sl, sl
        p00, p01, p11 = p00 + 2 * p01 + p11 + q_level, p01 + p11, p11 + q_slope
        # update
        s = p00 + r
        k0, k1 = p00 / s, p01 / s
        e = y - lv
        lv, sl = lv + k0 * e, sl + k1 * e
        p00, p01, p11 = (1 - k0) * p00, (1 - k0) * p01, p11 - k1 * p01
    return lv, sl, p00, p11, p01


def forecast(ram: dict, window: str = "seven_day", t: float = 0.0) -> dict:
    """{pct, per_hour, at_reset, p_full, hours_left}. Readings are resampled hourly before the filter."""
    t = t or time.time()
    w = ((ram or {}).get("meter") or {}).get(window) or {}
    hist, resets = w.get("hist") or [], float(w.get("resets") or 0)
    out = {"pct": w.get("pct"), "per_hour": 0.0, "at_reset": w.get("pct"), "p_full": 0.0,
           "hours_left": max((resets - t) / 3600, 0) if resets else None}
    if len(hist) < 2:
        return out
    t0 = hist[0][0]
    hours = int((hist[-1][0] - t0) // 3600) + 1
    ys, j = [], 0
    for h in range(hours + 1):
        while j + 1 < len(hist) and hist[j + 1][0] <= t0 + h * 3600:
            j += 1
        ys.append(hist[j][1])
    lv, sl, vl, vs, cv = local_trend(ys)
    left = out["hours_left"] if out["hours_left"] is not None else 0
    mean = lv + max(sl, 0) * left
    var = max(vl + left * left * vs + 2 * left * cv, 1e-6)
    out.update(per_hour=round(max(sl, 0), 3), at_reset=round(min(mean, 100.0), 1),
               p_full=round(1 - _phi((100 - mean) / math.sqrt(var)), 3))
    return out


def _phi(z: float) -> float:
    return 0.5 * (1 + math.erf(z / math.sqrt(2)))


def pressure(ram: dict, t: float = 0.0) -> float:
    """How much more a dollar of meter counts now: 0 at an empty week, rising with fill and with the chance of
    reaching 100% before the reset (both windows; the worse one wins). Max 8."""
    worst = 0.0
    for w in WINDOWS:
        f = forecast(ram, w, t)
        if f["pct"] is None:
            continue
        fill = float(f["pct"]) / 100
        worst = max(worst, 4 * fill * fill + 4 * f["p_full"])
    return round(min(worst, 8.0), 3)


def split(left_pct: float, edges: dict, fraction: float = 0.5) -> dict:
    """Fractional Kelly across sessions running at once: {sid: share of the meter left}. edges: {sid: (p, b)} with p
    the chance its next task needs no reply and b the value per dollar if it does (autotrade kelly-sizing
    kelly_binary: f = p - (1-p)/b). Shares never sum past `fraction` of what is left."""
    raw = {}
    for sid, (p, b) in edges.items():
        f = p - (1 - p) / b if b > 0 else 0.0
        raw[sid] = max(f, 0.0) * fraction
    tot = sum(raw.values())
    cap = fraction
    scale = cap / tot if tot > cap else 1.0
    return {sid: round(v * scale * left_pct / 100, 4) for sid, v in raw.items()}


def line(ram: dict) -> str:
    """For the status line: 'week 42% →61%'."""
    f = forecast(ram, "seven_day")
    if f["pct"] is None:
        return ""
    s = f"week {f['pct']:.0f}%"
    if f["at_reset"] is not None and f["at_reset"] - f["pct"] >= 1:
        s += f" →{f['at_reset']:.0f}%"
    return s + (" ⚠" if f["p_full"] >= 0.5 else "")
