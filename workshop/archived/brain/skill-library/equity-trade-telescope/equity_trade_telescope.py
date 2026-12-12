"""Reconcile a backtest engine's equity and position series with its own trade list, trade by trade. Pure stdlib.

For each trade it computes the static return side*size*(exit/entry - 1) - 2*cost and compares it with
  (a) the engine's per-bar returns compounded over the holding window [entry_idx, exit_idx], against a reference that
      marks a FIXED position since entry, V(p) = 1 + s*(p/entry - 1) (the only marking whose bar returns telescope
      to the booked trade for a short or a levered side); and
  (b) sum(pos[t] * R[t]) over the window, R being the return series a null pairs with pos (default close-to-close),
      against the trade's own legs entry->c[e]->...->c[x-1]->exit.
Drift kinds: COMPOUNDING_DRIFT (SHORT_REBALANCED_PER_BAR / LEVERED_REBALANCED_PER_BAR when the engine marks
s*(px/prev - 1), a position resized to the whole equity every bar - LEVERED covers any long of size != 1, a
fractional 0.5 included; AT_SHARED_BAR when only a bar shared with a
neighbouring trade disagrees; UNEXPLAINED otherwise), EXIT_BAR_DROPPED (pos = 0 on a stop/target exit bar whose leg
lost money: a position series that reads the bar's own path), POSITION_PNL_DRIFT, RETURN_OUTSIDE_TRADE,
POS_OUTSIDE_TRADE (pos non-zero on a bar no trade holds, e.g. a look-ahead pos on the signal bar; dot(pos,R) over all
bars is reported as dot_all beside the per-trade, in-window dots), RUIN (a fixed
position worth <= 0 inside the trade: the booked return cannot stand for the equity after it). Statuses (the check
could not be made, so no verdict is given for it): NEEDS_EQUITY_START, POS_SPANS_UNMATCHED ((b) only: pos is a
close-anchored held mask - s through close t, 0 on a signal exit bar - but the trade fills at the open, and the whole
gap is the open-fill legs c[e-1]->open[e] and c[x-1]->open[x]; (b) cannot be checked with that pos, (a) still is).
(b) models only a close-anchored mask on close spans: a pos decided at close t-1 scored against open-to-open
returns cannot be expressed, even with pos_ret.
A bar where one trade exits and the next enters (stop-and-reverse, same-bar re-entry) is split: each trade is charged
the bar's return minus the other trades' reference legs on it (added or compounded, whichever the engine did).

  python equity_trade_telescope.py --json run.json            # exit 0 RECONCILED, 1 any drift, 3 status only
  python equity_trade_telescope.py --engine "python adapter.py" # adversarial probes, side +1 and -1, via subprocess
  python equity_trade_telescope.py --selftest

run.json: {"close": [...], "open"/"high"/"low": optional, "pos": [...], "ret": [...] or "equity": [...] with
"equity_start" (the value before bar 0; if absent, equity[0] is the start when no trade covers bar 0, else the
verdict is NEEDS_EQUITY_START), "pos_ret": optional, "trades": [{"entry_idx", "exit_idx", "entry_px", "exit_px",
"side", "size"=1, "cost"=0, "reason"="signal"|"stop"|"target"|"open"}]}. An adapter reads a probe
{"open","high","low","close","side","size","entry_signal","exit_signal","stop","target","max_hold","cost"} as JSON on stdin and prints run.json on stdout.
"""
from __future__ import annotations

import json
import math
import random
import subprocess
import sys

TOL = 1e-9


# ------------------------------------------------------------------------------------------------------------ check
def _rets(run: dict) -> tuple[list[float] | None, list[str], str | None]:
    """The engine's per-bar returns, plus notes and a status that replaces a guess (None when the series is sound).
    From 'equity' the start value matters: 'equity_start' if given; else, when no trade covers bar 0, equity[0] is
    taken as the start (bar 0's own return is then unchecked, and a note says so); else NEEDS_EQUITY_START."""
    if run.get("ret") is not None:
        return [float(x) for x in run["ret"]], [], None
    if run.get("equity") is None:
        return None, [], None
    eq, notes = [float(v) for v in run["equity"]], []
    if run.get("equity_start") is not None:
        prev = float(run["equity_start"])
    elif not any(int(tr["entry_idx"]) == 0 for tr in run["trades"]):
        prev = eq[0]
        notes.append(f"equity_start not given: equity[0] = {eq[0]:g} taken as the start, so bar 0's own return is "
                     f"unchecked (pass equity_start to check it)")
    else:
        return None, [], "NEEDS_EQUITY_START"
    out = []
    for v in eq:
        out.append(v / prev - 1.0 if prev > 0 else 0.0)
        prev = v
    return out, notes, None


def _close(a: float, b: float, tol: float) -> bool:
    return abs(a - b) <= tol * max(1.0, abs(a), abs(b))


def _bars(run: dict, tr: dict) -> dict:
    """A trade's reference, bar by bar: rr = the fixed position's return (V(p) = 1 + s*(p/entry - 1), ruin absorbing),
    rb = the per-bar rebalanced return s*(px/prev - 1), leg = the linear leg the position series should score;
    rr and rb carry the cost on the entry and exit bars."""
    c = run["close"]
    e, x = int(tr["entry_idx"]), int(tr["exit_idx"])
    ep, xp = float(tr["entry_px"]), float(tr["exit_px"])
    s = float(tr.get("side", 1)) * float(tr.get("size", 1.0))
    cost = float(tr.get("cost", 0.0))
    still_open = tr.get("reason") == "open"     # marked at the last bar, no exit cost charged yet
    rows, v_prev, prevpx, ruin = {}, 1.0, ep, None
    for t in range(e, x + 1):
        px = c[t] if t < x else xp                # the price this bar of the window is marked to
        v = 1.0 + s * (px / ep - 1.0)
        if ruin is None and v <= 0:
            ruin = t
        rr = 0.0 if v_prev <= 0 else max(-1.0, (v - v_prev) / v_prev)
        leg = s * (px / prevpx - 1.0)
        k = cost * ((t == e) + (t == x and not still_open))
        rows[t] = {"rr": rr - k, "rb": leg - k, "leg": leg}
        v_prev, prevpx = v, px
    return {"e": e, "x": x, "ep": ep, "xp": xp, "s": s, "still_open": still_open,
            "static": s * (xp / ep - 1.0) - (1.0 if still_open else 2.0) * cost, "bars": rows, "ruin": ruin}


def _own(total: float, own: float, others: list[float], mult_ok: bool = True) -> float:
    """This trade's share of a bar return shared with other trades (a same-bar exit and re-entry, a reversal): the
    engine may add the legs or compound them; take the convention under which this trade's share is nearer its
    reference. With no other trade on the bar the share is the whole bar."""
    if not others:
        return total
    add = total - sum(others)
    den = 1.0
    for o in others:
        den *= 1.0 + o
    if not mult_ok or den <= 0:
        return add
    mul = (1.0 + total) / den - 1.0
    return add if abs(add - own) <= abs(mul - own) else mul


def check_trade(run: dict, tr: dict, ret: list[float] | None, tol: float = TOL, ref: dict | None = None,
                shared: dict | None = None) -> dict:
    """ref: this trade's _bars(); shared: bar -> list of (trade index, _bars() row) of the OTHER trades on that bar."""
    ref = ref or _bars(run, tr)
    shared = shared or {}
    c, e, x, ep, xp, s = run["close"], ref["e"], ref["x"], ref["ep"], ref["xp"], ref["s"]
    B = ref["bars"]
    out = {"side": 1 if s > 0 else -1, "s": s, "entry_idx": e, "exit_idx": x, "static": ref["static"], "flags": []}
    nb = sorted({j for t in range(e, x + 1) for j, _ in shared.get(t, [])})
    if nb:
        out["shares_bar_with"] = nb

    # ruin: the fixed position is worth <= 0 at some bar; the booked trade return cannot stand for the equity after it
    if ref["ruin"] is not None:
        out["flags"].append("RUIN")
        out["ruin_bar"] = ref["ruin"]

    # (a) compounded engine bar returns vs a fixed position marked since entry
    if ret is not None:
        ce, cr, ok_reb, first, bad_bars = 1.0, 1.0, True, None, []
        for t in range(e, x + 1):
            oth = shared.get(t, [])
            r_own = _own(ret[t], B[t]["rr"], [b["rr"] for _, b in oth])
            reb_own = _own(ret[t], B[t]["rb"], [b["rb"] for _, b in oth])
            ok_reb = ok_reb and _close(reb_own, B[t]["rb"], tol)
            if not _close(r_own, B[t]["rr"], tol):
                bad_bars.append(t)
            ce, cr = ce * (1.0 + r_own), cr * (1.0 + B[t]["rr"])
            if first is None and not _close(ce, cr, tol):
                first = (t, ce, cr)
        out.update(eng_comp=ce - 1.0, ref_comp=cr - 1.0)
        if first is not None:
            if bad_bars and all(t in shared for t in bad_bars):
                kind = "AT_SHARED_BAR"      # only the bar(s) shared with a neighbour disagree: read both trades
            elif ok_reb:
                kind = "SHORT_REBALANCED_PER_BAR" if s < 0 else "LEVERED_REBALANCED_PER_BAR"
            else:
                kind = "UNEXPLAINED"
            out["flags"].append("COMPOUNDING_DRIFT")
            out.update(drift_kind=kind, diverge_bar=first[0], diverge_engine=first[1], diverge_ref=first[2],
                       final_engine=ce, final_ref=cr)

    # (b) the position series a null scores, against the trade's own legs (a shared bar's other legs taken out)
    pos = run.get("pos")
    if pos is not None:
        R = _pos_R(run)
        own_pr = {t: _own(pos[t] * R[t], B[t]["leg"], [b["leg"] for _, b in shared.get(t, [])], mult_ok=False)
                  for t in range(e, x + 1)}
        dot = sum(own_pr.values())
        lin = sum(B[t]["leg"] for t in range(e, x + 1))
        out.update(dot=dot, lin=lin)
        exit_leg = s * (xp / (c[x - 1] if x > e else ep) - 1.0)
        reason = tr.get("reason")
        if reason is not None:
            intrabar = reason in ("stop", "target")
        elif run.get("open") is not None:     # no 'reason': a fill at open[x] reads as a signal exit (a stop that
            out["no_reason"] = True           # gapped through and filled at the open cannot be told apart)
            intrabar = not _close(xp, run["open"][x], tol)
        else:
            out["no_reason"] = True
            intrabar = not _close(xp, c[x], tol) and not (x > e and _close(xp, c[x - 1], tol))
        tb = max(tol, 1e-9)
        bad = [t for t in range(e, x + 1) if not _close(own_pr[t], B[t]["leg"], tb)]
        if intrabar and pos[x] == 0 and exit_leg < -tol:
            out["flags"].append("EXIT_BAR_DROPPED")
            out["dropped_leg"] = exit_leg
        elif not _close(dot, lin, tb):
            if not intrabar and _open_fill_spans(run, ref, R, bad, shared, tb):
                out["pos_status"] = "POS_SPANS_UNMATCHED"
                out["pos_gap"] = dot - lin
            else:
                out["flags"].append("POSITION_PNL_DRIFT")
                if bad:
                    out["pos_first_bar"] = bad[0]
    return out


def _pos_R(run: dict) -> list[float]:
    """The return series pos is scored against: pos_ret if given, else close-to-close."""
    c = run["close"]
    return run.get("pos_ret") or [0.0] + [c[t] / c[t - 1] - 1.0 for t in range(1, len(c))]


def _open_fill_spans(run: dict, ref: dict, R: list[float], bad: list[int], shared: dict, tb: float) -> bool:
    """True when (b)'s whole disagreement is a close-anchored held mask meeting fills at the open: the only bars that
    differ are the entry bar (filled at open[e], pos[e] = s, R[e] close-to-close: it scores c[e-1]->open[e] which the
    trade never held) and the exit bar (filled at open[x] on a signal, pos[x] = 0: it leaves out c[x-1]->open[x] which
    the trade did hold). Those spans cannot be scored by that pos; it is not a drift, and not a pass either."""
    o, c, pos, e, x, s = run.get("open"), run["close"], run["pos"], ref["e"], ref["x"], ref["s"]
    if o is None or x <= e or not bad:
        return False
    for t in bad:
        if t in shared:
            return False
        if t == e:
            if not (e > 0 and _close(ref["ep"], o[e], tb) and _close(pos[e], s, tb)
                    and _close(R[e], c[e] / c[e - 1] - 1.0, tb)):
                return False
        elif t == x:
            if not (not ref["still_open"] and _close(ref["xp"], o[x], tb) and pos[x] == 0):
                return False
        else:
            return False
    return True


def check(run: dict, tol: float = TOL) -> dict:
    ret, notes, status = _rets(run)
    refs = [_bars(run, tr) for tr in run["trades"]]
    on_bar: dict[int, list] = {}
    for i, rf in enumerate(refs):
        for t, b in rf["bars"].items():
            on_bar.setdefault(t, []).append((i, b))
    rows = []
    for i, (tr, rf) in enumerate(zip(run["trades"], refs)):
        shared = {t: [(j, b) for j, b in on_bar[t] if j != i] for t in rf["bars"] if len(on_bar[t]) > 1}
        rows.append(check_trade(run, tr, ret, tol, rf, shared))
    kinds: list[str] = []
    statuses: list[str] = [status] if status else []
    for i, r in enumerate(rows):
        for f in r["flags"]:
            k = f"{f}:{r['drift_kind']}" if f == "COMPOUNDING_DRIFT" else f
            if k not in kinds:
                kinds.append(k)
        if "RUIN" in r["flags"]:
            notes.append(f"RUIN: trade {i} ({'long' if r['side'] > 0 else 'short'} x{abs(r['s']):g}) is worth <= 0 at "
                         f"bar {r['ruin_bar']}; it books {r['static']:+.4f} but equity cannot come back from 0, so "
                         f"prod(1+static) overstates the run from there on")
    if ret is not None:
        stray = [t for t, r in enumerate(ret) if t not in on_bar and abs(r) > tol]
        if stray:
            kinds.append(f"RETURN_OUTSIDE_TRADE(first bar {stray[0]})")
    dot_all = None
    if run.get("pos") is not None:
        pos, R = run["pos"], _pos_R(run)
        dot_all = sum(float(p) * float(r) for p, r in zip(pos, R))
        # a position no trade holds: the in-window (b) never reads it, but the null scores it (a look-ahead pos set on
        # the signal bar, a mask that leaks past the exit). Never a pass: the null's P&L is not the trades'.
        stray_pos = [t for t, p in enumerate(pos) if t not in on_bar and not abs(float(p)) <= tol]
        if stray_pos:
            out_dot = sum(float(pos[t]) * float(R[t]) for t in stray_pos)
            kinds.append(f"POS_OUTSIDE_TRADE({len(stray_pos)} bars, first bar {stray_pos[0]})")
            notes.append(f"POS_OUTSIDE_TRADE: pos is non-zero on {len(stray_pos)} bar(s) no trade holds (first bar "
                         f"{stray_pos[0]}); dot(pos,R) there {out_dot:+.6f}, over all bars {dot_all:.6f} against "
                         f"the trade windows' {dot_all - out_dot:.6f}")
    unm = [r for r in rows if r.get("pos_status")]
    if unm:
        statuses.append("POS_SPANS_UNMATCHED")
        a_ok = ret is not None and not any("COMPOUNDING_DRIFT" in r["flags"] for r in rows)
        notes.append(f"POS_SPANS_UNMATCHED on {len(unm)} trade(s): pos is a close-anchored held mask (s through close t, 0 "
                     f"on a signal exit bar) but these trades fill at the open, so dot(pos,R) scores c[e-1]->open[e] "
                     f"and leaves out c[x-1]->open[x] (gap {sum(r['pos_gap'] for r in unm):+.6f}). That is no engine "
                     f"fault, and (b) cannot be checked with this pos: leave pos out for an (a)-only verdict, or pass "
                     f"the pos and pos_ret your null really pairs, on the trade's spans."
                     + (" (a) reconciled." if a_ok else ""))
        nr = sum(bool(r.get("no_reason")) for r in unm)
        if nr:
            notes.append(f"{nr} of those trade(s) carry no 'reason': an exit filled at open[x] is read as a signal "
                         f"exit, so a stop or target that gapped through and filled at the open loses its stop-bar "
                         f"check (it would be EXIT_BAR_DROPPED with reason='stop'). Emit 'reason' from the adapter.")
    sides = {}
    for r in rows:
        d = sides.setdefault("long" if r["side"] > 0 else "short",
                             {"n": 0, "static_sum": 0.0, "static_prod": 1.0, "eng_prod": 1.0, "ref_prod": 1.0,
                              "dot": 0.0, "lin": 0.0, "flagged": 0, "ruined": 0})
        d["n"] += 1
        d["static_sum"] += r["static"]
        d["static_prod"] *= 1.0 + r["static"]
        d["eng_prod"] *= 1.0 + r.get("eng_comp", 0.0)
        d["ref_prod"] *= 1.0 + r.get("ref_comp", 0.0)
        d["dot"] += r.get("dot", 0.0)
        d["lin"] += r.get("lin", 0.0)
        d["flagged"] += bool(r["flags"])
        d["ruined"] += "RUIN" in r["flags"]
    return {"rows": rows, "sides": sides, "kinds": kinds, "statuses": statuses, "notes": notes, "dot_all": dot_all,
            "verdict": "RECONCILED" if not kinds + statuses else " ".join(kinds + statuses)}


def exit_code(res: dict) -> int:
    """0 RECONCILED, 1 any drift (whatever statuses ride along), 3 a status only: something could not be checked."""
    return 1 if res["kinds"] else (3 if res.get("statuses") else 0)


def report(res: dict, label: str = "", limit: int = 40) -> str:
    L = [f"== {label}" if label else "=="]
    L.append(f"{'#':>3} {'side':>4} {'entry':>6} {'exit':>6} {'static':>10} {'eng_comp':>10} {'ref_comp':>10} "
             f"{'dot(pos,R)':>10} {'legs':>10}  flags")
    for i, r in enumerate(res["rows"][:limit]):
        f = lambda k: f"{r[k]:>10.5f}" if k in r else f"{'-':>10}"  # noqa: E731
        fl = ",".join(r["flags"])
        if "diverge_bar" in r:
            fl += (f" {r['drift_kind']} DIVERGES at bar {r['diverge_bar']}: equity {r['final_engine']:.4g}"
                   f" vs {r['final_ref']:.4g}")
        if "ruin_bar" in r:
            fl += f" (fixed position worth <= 0 at bar {r['ruin_bar']})"
        if "pos_status" in r:
            fl += f" {r['pos_status']} (gap legs {r['pos_gap']:+.5f})"
        if "shares_bar_with" in r:
            fl += f" [shares a bar with trade {','.join(map(str, r['shares_bar_with']))}]"
        L.append(f"{i:>3} {r['side']:>+4} {r['entry_idx']:>6} {r['exit_idx']:>6} {f('static')} {f('eng_comp')} "
                 f"{f('ref_comp')} {f('dot')} {f('lin')}  {fl}")
    if len(res["rows"]) > limit:
        L.append(f"... {len(res['rows']) - limit} more trades")
    for k, d in res["sides"].items():
        L.append(f"{k:>5}: n={d['n']} static_sum={d['static_sum']:.6f} prod(1+static)={d['static_prod']:.6f} "
                 f"engine_equity={d['eng_prod']:.6f} fixed_ref={d['ref_prod']:.6f} dot(pos,R)={d['dot']:.6f} "
                 f"legs={d['lin']:.6f} flagged={d['flagged']}" + (f" RUINED={d['ruined']}" if d["ruined"] else ""))
    if res.get("dot_all") is not None:
        L.append(f"dot(pos,R) over all bars = {res['dot_all']:.6f} (the per-side dot sums only the trade windows)")
    for note in res.get("notes", []):
        L.append("note: " + note)
    L.append("verdict: " + res["verdict"])
    return "\n".join(L)


# ----------------------------------------------------------------------------------------------- adversarial probes
PATHS = {"100->80->100": [100.0, 100.0, 80.0, 100.0, 100.0],
         "100,100,50,100": [100.0, 100.0, 50.0, 100.0, 100.0],
         "monotone": [100.0 + 2.0 * i for i in range(11)]}
# opens off the previous close, so the entry and exit fills sit on gap legs (real data: 378 of 719 bars of golden:BTC:1h)
GAPPED = {"gapped": ([100.0, 100.0, 80.0, 95.0, 100.0, 100.0], [100.0, 97.0, 92.0, 84.0, 99.0, 103.0])}


def probe(path: list[float], side: int, opens: list[float] | None = None) -> dict:
    """Bars with open = previous close unless opens are given: entry signal at close 0 (fills at open 1), exit signal
    at close T-2 (fills at open T-1)."""
    o = list(opens) if opens is not None else [path[0]] + path[:-1]
    return {"open": o, "high": [max(a, b) for a, b in zip(o, path)], "low": [min(a, b) for a, b in zip(o, path)],
            "close": path, "side": side, "size": 1.0, "entry_signal": [0], "exit_signal": [len(path) - 2],
            "stop": 0.0, "target": 0.0, "max_hold": 0, "cost": 0.0}


def run_probes(engine) -> list[tuple[str, int, dict]]:
    """engine: a callable probe -> run dict, or a shell command (str) speaking JSON on stdin/stdout."""
    out = []
    paths = [(k, v, None) for k, v in PATHS.items()] + [(k, v, o) for k, (v, o) in GAPPED.items()]
    for name, path, opens in paths:
        for side in (1, -1):
            p = probe(path, side, opens)
            if isinstance(engine, str):
                cp = subprocess.run(engine, shell=True, input=json.dumps(p), capture_output=True, text=True, check=True)
                run = json.loads(cp.stdout)
            else:
                run = engine(p)
            run.setdefault("close", p["close"])
            run.setdefault("open", p["open"])
            out.append((name, side, check(run)))
    return out


# ------------------------------------------------------------- stdlib replica of the wild kernel (pre-fix and fixed)
def replica(p: dict, marker: str = "fixed", pos_mode: str = "close") -> dict:
    """wild/kernels._simulate in pure Python. marker 'prefix' marks s*(px/mark - 1) (before 979fd041), 'fixed' marks a
    fixed position against entry with V_prev. pos_mode 'close': pos[t] = s only if held through close t (the exit bar
    gets 0, the kernel's own mask); 'held': pos = s on every bar of the trade and pos_ret is measured on the trade's
    spans (entry fill -> close on the entry bar, previous close -> fill on the exit bar)."""
    o, h, lo, c = p["open"], p["high"], p["low"], p["close"]
    s = float(p["side"]) * float(p.get("size", 1.0))
    sp, tp, mh, cost = float(p.get("stop", 0)), float(p.get("target", 0)), int(p.get("max_hold", 0)), float(p.get("cost", 0))
    ent, exs = set(p["entry_signal"]), set(p["exit_signal"])
    T = len(c)
    ret, pos = [0.0] * T, [0.0] * T
    R = [0.0] + [c[t] / c[t - 1] - 1.0 for t in range(1, T)]
    trades = []
    holding = pend_in = pend_out = False
    ep = mark = 0.0
    e = held = 0

    def mark_step(px: float) -> float:
        if marker == "prefix":
            return s * (px / mark - 1.0)
        if s == 1.0:
            return px / mark - 1.0
        prev = 1.0 + s * (mark / ep - 1.0)
        return 0.0 if prev <= 0 else max(-1.0, s * (px - mark) / (ep * prev))

    for t in range(T):
        r, cpx, why = 0.0, None, "signal"
        if pend_in and not holding:
            holding, pend_in, ep, mark, e, held = True, False, o[t], o[t], t, 0
            r -= cost
        if holding:
            if pend_out:
                cpx = o[t]
            else:
                held += 1
                if sp > 0:
                    lvl = ep * (1.0 - (1 if s > 0 else -1) * sp)
                    if s > 0 and lo[t] <= lvl:
                        cpx, why = min(o[t], lvl), "stop"
                    elif s < 0 and h[t] >= lvl:
                        cpx, why = max(o[t], lvl), "stop"
                if cpx is None and tp > 0:
                    lvl = ep * (1.0 + (1 if s > 0 else -1) * tp)
                    if s > 0 and h[t] >= lvl:
                        cpx, why = max(o[t], lvl), "target"
                    elif s < 0 and lo[t] <= lvl:
                        cpx, why = min(o[t], lvl), "target"
            if cpx is None:
                r += mark_step(c[t])
                mark, pos[t] = c[t], s
                if pos_mode == "held" and t == e:
                    R[t] = c[t] / ep - 1.0
                if (mh > 0 and held >= mh) or t in exs:
                    pend_out = True
            else:
                r += mark_step(cpx) - cost
                trades.append({"entry_idx": e, "exit_idx": t, "entry_px": ep, "exit_px": cpx,
                               "side": 1 if s > 0 else -1, "size": abs(s), "cost": cost, "reason": why})
                if pos_mode == "held":
                    pos[t], R[t] = s, cpx / (ep if t == e else c[t - 1]) - 1.0
                holding = pend_out = False
        if not holding and t in ent:
            pend_in = True
        ret[t] = r
    if holding:   # leave the still-open trade out: close it at the last close so the record is complete
        trades.append({"entry_idx": e, "exit_idx": T - 1, "entry_px": ep, "exit_px": c[-1],
                       "side": 1 if s > 0 else -1, "size": abs(s), "cost": cost, "reason": "open"})
    out = {"close": c, "open": o, "high": h, "low": lo, "pos": pos, "ret": ret, "trades": trades}
    if pos_mode == "held":
        out["pos_ret"] = R
    return out


def _walk(seed: int, T: int) -> dict:
    rng = random.Random(seed)
    c = [100.0]
    for _ in range(T - 1):
        c.append(c[-1] * math.exp(rng.gauss(0, 0.02)))
    o = [c[0]] + c[:-1]
    h = [max(a, b) * (1 + abs(rng.gauss(0, 0.01))) for a, b in zip(o, c)]
    lo = [min(a, b) * (1 - abs(rng.gauss(0, 0.01))) for a, b in zip(o, c)]
    ent = [t for t in range(T) if rng.random() < 0.1]
    return {"open": o, "high": h, "low": lo, "close": c, "entry_signal": ent, "exit_signal": [], "max_hold": 10}


def _gapped_walk(seed: int, T: int, max_hold: int = 5) -> dict:
    """Like _walk, but every open gaps off the previous close (sd 1%), as on real hourly and daily data."""
    rng = random.Random(seed)
    c, o = [100.0], [100.0]
    for _ in range(T - 1):
        o.append(c[-1] * math.exp(rng.gauss(0, 0.01)))
        c.append(o[-1] * math.exp(rng.gauss(0, 0.02)))
    h = [max(a, b) * (1 + abs(rng.gauss(0, 0.005))) for a, b in zip(o, c)]
    lo = [min(a, b) * (1 - abs(rng.gauss(0, 0.005))) for a, b in zip(o, c)]
    ent = [t for t in range(T) if rng.random() < 0.1]
    return {"open": o, "high": h, "low": lo, "close": c, "entry_signal": ent, "exit_signal": [], "max_hold": max_hold}


def reversal_run(c: list[float], o: list[float], legs: list[tuple[int, int, int]], marker: str = "fixed",
                 combine: str = "add") -> dict:
    """A stop-and-reverse engine filling at the open: each (entry_idx, exit_idx, side) leg exits at open[exit_idx]
    and the next leg enters there, so the two trades share that bar. combine 'add' sums the two legs' returns on
    the shared bar, 'mul' compounds them. pos[t] = the side holding bar t's leg (both legs summed on a shared bar,
    through pos_ret), so a null can score it."""
    T = len(c)
    parts: list[list[float]] = [[] for _ in range(T)]
    leg_sum = [0.0] * T
    trades = []
    for e, x, sd in legs:
        ep, xp, v_prev, prev = o[e], o[x], 1.0, o[e]
        for t in range(e, x + 1):
            px = c[t] if t < x else xp
            v = 1.0 + sd * (px / ep - 1.0)
            r = sd * (px / prev - 1.0) if marker == "prefix" else (0.0 if v_prev <= 0 else (v - v_prev) / v_prev)
            parts[t].append(r)
            leg_sum[t] += sd * (px / prev - 1.0)
            v_prev, prev = v, px
        trades.append({"entry_idx": e, "exit_idx": x, "entry_px": ep, "exit_px": xp, "side": sd, "size": 1.0,
                       "cost": 0.0, "reason": "signal"})
    ret = []
    for ps in parts:
        if combine == "add":
            ret.append(sum(ps))
        else:
            g = 1.0
            for r in ps:
                g *= 1.0 + r
            ret.append(g - 1.0)
    pos = [0.0] * T
    for e, x, sd in legs:
        for t in range(e, x + 1):
            pos[t] = pos[t] or float(sd)
    pos_ret = [leg_sum[t] / pos[t] if pos[t] else 0.0 for t in range(T)]
    return {"close": c, "open": o, "pos": pos, "pos_ret": pos_ret, "ret": ret, "trades": trades}


# ---------------------------------------------------------------------------------------------------------- selftest
def _selftest() -> int:
    ok, n = 0, 0

    def t(cond: bool, what: str) -> None:
        nonlocal ok, n
        n += 1
        ok += bool(cond)
        print(("ok   " if cond else "FAIL ") + what)

    # 1-2: the real incident, review finding wild/kernels.py:313 (t1.py: short 100,100,50,100 -> equity 0.0)
    pre = lambda p: replica(p, "prefix")  # noqa: E731
    fix = lambda p: replica(p, "fixed")   # noqa: E731
    r = check(pre(probe(PATHS["100,100,50,100"], -1)))
    a = r["rows"][0]
    t(a.get("diverge_bar") == 3 and abs(a["final_engine"]) < 1e-12 and abs(a["final_ref"] - 1.0) < 1e-12
      and a["drift_kind"] == "SHORT_REBALANCED_PER_BAR" and abs(a["static"]) < 1e-12,
      f"pre-fix short 100,100,50,100: DIVERGES at bar {a.get('diverge_bar')}, equity {a.get('final_engine')} vs "
      f"{a.get('final_ref')}, {a.get('drift_kind')}, static trade {a['static']}")
    print(report(r, "pre-fix marker, short, 100,100,50,100"))
    a = check(pre(probe(PATHS["100->80->100"], -1)))["rows"][0]
    t(abs(a.get("final_engine", 0) - 0.9) < 1e-12 and abs(a.get("final_ref", 0) - 1.0) < 1e-12
      and a["drift_kind"] == "SHORT_REBALANCED_PER_BAR",
      f"pre-fix short 100->80->100: equity {a.get('final_engine')} vs {a.get('final_ref')} (1.2*0.75 = 0.9)")
    # 3: the fixed marker passes both short paths
    t(all(check(fix(probe(PATHS[k], -1)))["verdict"] == "RECONCILED" for k in ("100->80->100", "100,100,50,100")),
      "fixed marker (against entry with V_prev) reconciles both short paths")
    # 4: probes, side +1 and -1, in process: every long path passes under BOTH markers -> a long-only check is blind
    pp, fp = run_probes(pre), run_probes(fix)
    longs = [v["verdict"] for _, sd, v in pp + fp if sd == 1]
    ungapped = lambda res: [v for name, sd, v in res if name not in GAPPED]  # noqa: E731
    longs = [v["verdict"] for _, sd, v in [x for x in pp + fp if x[0] not in GAPPED] if sd == 1]
    t(len(longs) == 6 and all(v == "RECONCILED" for v in longs),
      "both markers reconcile all 3 ungapped long probes (why integrate.py I3, long-only, never saw it)")
    t(all("SHORT_REBALANCED_PER_BAR" in v["verdict"] for name, sd, v in pp if sd == -1)
      and all(v["verdict"] == "RECONCILED" for name, sd, v in fp if sd == -1 and name not in GAPPED)
      and len(ungapped(pp)) == 6,
      "short probes: pre-fix flagged on all 4 paths (monotone and gapped too), fixed reconciles the 3 ungapped")
    # 4b (skeptic 2026-11-07): the fixed engine on the GAPPED probe. Its pos is the kernel's close-anchored mask (0 on
    #    the signal exit bar) and fills are at the open: (b) cannot be checked, which is a status, never a drift.
    #    Before the fix this was POSITION_PNL_DRIFT with exit 1 on the session's own fixed engine.
    gf = [v for name, sd, v in fp if name in GAPPED]
    t(len(gf) == 2 and all(v["verdict"] == "POS_SPANS_UNMATCHED" and exit_code(v) == 3
                           and not any(r["flags"] for r in v["rows"]) for v in gf)
      and all(check({k: x for k, x in fix(probe(GAPPED["gapped"][0], sd, GAPPED["gapped"][1])).items()
                     if k != "pos"})["verdict"] == "RECONCILED" for sd in (1, -1)),
      f"gapped probe, fixed engine: {[v['verdict'] for v in gf]} (exit 3, no drift); pos left out: RECONCILED")
    # 5: case 2, seeded random walk, 2% stop, max_hold 10: the stop bar zeroed in pos (review finding wild/fire.py:113)
    #    like for like: dot(pos,R) against the trades' own legs (both linear); the gap is exactly the dropped legs
    w = _walk(7, 1500)
    w.update(side=1, size=1.0, stop=0.02, target=0.0, cost=0.0)
    trs = replica(w)["trades"]
    bug = check(replica(w, "fixed", "close"))
    stopped = [x for x, tr in zip(bug["rows"], trs) if tr["reason"] == "stop"]
    d = bug["sides"]["long"]
    dropped = sum(x.get("dropped_leg", 0.0) for x in stopped)
    t(len(stopped) >= 20 and all("EXIT_BAR_DROPPED" in x["flags"] for x in stopped)
      and not any(x["flags"] for x, tr in zip(bug["rows"], trs) if tr["reason"] != "stop")
      and dropped < 0 and abs((d["dot"] - d["lin"]) + dropped) < 1e-9,
      f"2% stop, pos zeroed on the stop bar: EXIT_BAR_DROPPED on {sum('EXIT_BAR_DROPPED' in x['flags'] for x in stopped)}"
      f"/{len(stopped)} stopped trades, dot(pos,R) {d['dot']:.4f} vs legs {d['lin']:.4f}: gap "
      f"{d['dot'] - d['lin']:+.4f} = the {dropped:+.4f} of dropped stop legs")
    held = check(replica(w, "fixed", "held"))
    hd = held["sides"]["long"]
    t(held["verdict"] == "RECONCILED" and abs(hd["dot"] - hd["lin"]) < 1e-9,
      f"held through the stop bar with the fill at the stop: {held['verdict']}, dot(pos,R) {hd['dot']:.4f} = legs "
      f"{hd['lin']:.4f}")
    # 5a (skeptic 2026-11-07, atk2.py): a look-ahead pos, s also on the signal bar e-1 that no trade holds. (b) read
    #    pos only inside trade windows, so this came back RECONCILED, exit 0, while the null's real dot(pos,R) over
    #    all bars rose 0.431 -> 0.734. A non-zero pos outside every trade is POS_OUTSIDE_TRADE; dot_all is reported.
    w0 = _walk(7, 1500)
    w0.update(side=1, size=1.0, stop=0.0, target=0.0, cost=0.0)
    clean = replica(w0, "fixed", "close")
    cov = {u for tr in clean["trades"] for u in range(tr["entry_idx"], tr["exit_idx"] + 1)}
    la = dict(clean, pos=list(clean["pos"]))
    n_la = 0
    for tr in clean["trades"]:
        if tr["entry_idx"] - 1 >= 0 and tr["entry_idx"] - 1 not in cov:
            la["pos"][tr["entry_idx"] - 1] = 1.0
            n_la += 1
    cc = clean["close"]
    R0 = [0.0] + [cc[u] / cc[u - 1] - 1.0 for u in range(1, len(cc))]
    full = sum(p_ * r_ for p_, r_ in zip(la["pos"], R0))
    vc, vla = check(clean), check(la)
    t(n_la >= 20 and any(k.startswith("POS_OUTSIDE_TRADE") for k in vla["kinds"]) and exit_code(vla) == 1
      and abs(vla.get("dot_all", 0.0) - full) < 1e-9 and full > vla["sides"]["long"]["dot"] + 0.1
      and vc["verdict"] == "RECONCILED" and abs(vc.get("dot_all", -1.0) - vc["sides"]["long"]["dot"]) < 1e-9,
      f"look-ahead pos on {n_la} signal bars no trade holds: {vla['verdict'][:40]} exit {exit_code(vla)}, dot_all "
      f"{vla.get('dot_all', float('nan')):.4f} vs in-window {vla['sides']['long']['dot']:.4f}; clean run "
      f"{vc['verdict']}, dot_all = in-window")
    # 5b (skeptic 2026-11-07): gapped walk (opens off the close). No stop: every trade is POS_SPANS_UNMATCHED with no
    #    drift (before: POSITION_PNL_DRIFT on every trade); pos and pos_ret on the trade's spans: RECONCILED.
    g = _gapped_walk(3, 400)
    g.update(side=1, size=1.0, stop=0.0, target=0.0, cost=0.0)
    gc, gh = check(replica(g, "fixed", "close")), check(replica(g, "fixed", "held"))
    n_unm = sum(r.get("pos_status") == "POS_SPANS_UNMATCHED" for r in gc["rows"])
    t(gc["verdict"] == "POS_SPANS_UNMATCHED" and not any(r["flags"] for r in gc["rows"]) and n_unm >= 20
      and gh["verdict"] == "RECONCILED",
      f"gapped walk, no stop, kernel mask: {gc['verdict']} on {n_unm}/{len(gc['rows'])} trades, no drift; pos on "
      f"the trade's spans: {gh['verdict']}")
    #    With a 2% stop the true positive stays: every stopped trade EXIT_BAR_DROPPED, the signal exits only a status
    g.update(stop=0.02)
    gtr = replica(g)["trades"]
    gs = check(replica(g, "fixed", "close"))
    st = [r for r, tr in zip(gs["rows"], gtr) if tr["reason"] == "stop"]
    sg = [r for r, tr in zip(gs["rows"], gtr) if tr["reason"] == "signal"]
    t(len(st) >= 10 and all(r["flags"] == ["EXIT_BAR_DROPPED"] for r in st) and sg
      and all(not r["flags"] for r in sg) and exit_code(gs) == 1 and check(replica(g, "fixed", "held"))["verdict"]
      == "RECONCILED",
      f"gapped walk, 2% stop: EXIT_BAR_DROPPED on {sum('EXIT_BAR_DROPPED' in r['flags'] for r in st)}/{len(st)} "
      f"stopped trades, signal exits {sum(not r['flags'] for r in sg)}/{len(sg)} no drift, exit {exit_code(gs)}")
    #    Without 'reason' a stop that gapped through and filled at open[x] cannot be told from a signal exit: it gets
    #    the status (exit 3, never a pass) and a note saying the stop-bar check was lost (skeptic atk.py case E')
    nr = dict(replica(g, "fixed", "close"))
    nr["trades"] = [{k: v for k, v in tr.items() if k != "reason"} for tr in nr["trades"]]
    thru = [i for i, tr in enumerate(gtr) if tr["reason"] == "stop" and _close(tr["exit_px"], g["open"][tr["exit_idx"]], TOL)]
    vn = check(nr)
    t(thru and all("EXIT_BAR_DROPPED" in gs["rows"][i]["flags"] for i in thru)
      and all(vn["rows"][i].get("pos_status") == "POS_SPANS_UNMATCHED" for i in thru) and exit_code(vn) != 0
      and any("no 'reason'" in note for note in vn["notes"]),
      f"gapped walk, 2% stop, no 'reason': {len(thru)} stops filled at the open become the status, exit "
      f"{exit_code(vn)}, with a note")
    #    False-negative guard: on the same gapped data a wrong mask is still a drift, not hidden as the status
    g.update(stop=0.0)
    run = replica(g, "fixed", "close")
    tr = next(tr for tr in run["trades"] if tr["exit_idx"] - tr["entry_idx"] >= 3 and tr["reason"] == "signal")
    holed = dict(run, pos=list(run["pos"]))
    holed["pos"][tr["entry_idx"] + 1] = 0.0          # a hole inside the trade
    late = dict(run, pos=list(run["pos"]))
    late["pos"][tr["exit_idx"]] = 1.0                # held through the exit bar's close it never held
    vh, vl = check(holed), check(late)
    i = run["trades"].index(tr)
    t(vh["rows"][i]["flags"] == ["POSITION_PNL_DRIFT"] and vl["rows"][i]["flags"] == ["POSITION_PNL_DRIFT"]
      and "pos_status" not in vh["rows"][i] and "pos_status" not in vl["rows"][i]
      and exit_code(vh) == 1 and exit_code(vl) == 1,
      f"gapped, a hole in the mask: {vh['verdict']}; the mask held through the exit close: {vl['verdict']}")
    # 6: short with a stop and a cost: fixed reconciles, pre-fix drifts; equity = product of trades for the fixed one
    w2 = _walk(11, 3000)
    w2.update(side=-1, size=1.0, stop=0.05, target=0.08, cost=0.001)
    rf, rp = check(replica(w2, "fixed", "held")), check(replica(w2, "prefix", "held"))
    sf = rf["sides"]["short"]
    t(rf["verdict"] == "RECONCILED" and "SHORT_REBALANCED_PER_BAR" in rp["verdict"]
      and abs(sf["eng_prod"] - sf["ref_prod"]) < 1e-9,
      f"short, 5% stop, 8% target, cost 0.001: fixed {rf['verdict']}, pre-fix "
      f"{rp['sides']['short']['eng_prod']:.5f} vs fixed {sf['eng_prod']:.5f}")
    # 8: stop-and-reverse (exit and re-entry on the same bar): the shared bar is split between the two trades
    c = [100.0, 104.0, 101.0, 108.0, 103.0, 99.0, 106.0, 110.0, 112.0, 109.0, 111.0]
    o = [100.0, 102.0, 103.0, 105.0, 107.0, 100.0, 101.0, 109.0, 111.0, 110.0, 108.0]
    legs = [(1, 4, 1), (4, 7, -1), (7, 10, 1)]
    vs = [check(reversal_run(c, o, legs, "fixed", m))["verdict"] for m in ("add", "mul")]
    t(vs == ["RECONCILED", "RECONCILED"], f"correct stop-and-reverse engine, shared bars added / compounded: {vs}")
    rr = check(reversal_run(c, o, [(1, 4, -1), (4, 7, 1)], "prefix"))
    k = [r.get("drift_kind") for r in rr["rows"]]
    t(k == ["SHORT_REBALANCED_PER_BAR", "AT_SHARED_BAR"],
      f"reversal short -> long with the pre-fix short marker: short {k[0]}, long {k[1]} (spill on the shared bar)")
    # 9: ruin: a short through 100 -> 250 -> 100 books 0 but a fixed short is worth -0.5 at 250 (absorbing)
    rz = check(fix(probe([100.0, 100.0, 250.0, 100.0, 100.0], -1)))
    z = rz["rows"][0]
    t("RUIN" in rz["verdict"] and z.get("ruin_bar") == 2 and abs(z["static"]) < 1e-12
      and abs(z["eng_comp"] + 1) < 1e-12,
      f"short 100 -> 250 -> 100: {rz['verdict']} at bar {z.get('ruin_bar')}, books {z['static']:+.1f}, equity "
      f"{1 + z['eng_comp']:.1f}")
    # 10: equity in dollars: the start is taken from equity[0] when no trade covers bar 0, else it must be given
    run = fix(probe(PATHS["100->80->100"], -1))
    eq, v = [], 10000.0
    for r in run["ret"]:
        v *= 1.0 + r
        eq.append(v)
    dol = {k: run[k] for k in ("close", "open", "pos", "trades")}
    dol["equity"] = eq
    v1 = check(dol)
    b0 = dict(dol, trades=[dict(dol["trades"][0], entry_idx=0)])
    t(v1["verdict"] == "RECONCILED" and v1["notes"] and check(b0)["verdict"] == "NEEDS_EQUITY_START"
      and check(dict(dol, equity_start=10000.0))["verdict"] == "RECONCILED",
      "equity in dollars: RECONCILED with a note (start = equity[0]), NEEDS_EQUITY_START when a trade covers bar 0, "
      "RECONCILED with equity_start=10000")
    # 7: the subprocess adapter path (the pre-fix replica served as an external engine)
    sp = run_probes(f'"{sys.executable}" -B "{__file__}" --replica prefix')
    t([v["verdict"] for *_, v in sp] == [v["verdict"] for *_, v in pp], "subprocess adapter gives the same verdicts")
    print(f"selftest {ok}/{n}")
    return 0 if ok == n else 1


def main(argv: list[str]) -> int:
    if "--selftest" in argv:
        return _selftest()
    if "--replica" in argv:     # act as an adapter: probe on stdin, run on stdout
        marker = argv[argv.index("--replica") + 1]
        print(json.dumps(replica(json.load(sys.stdin), marker)))
        return 0
    tol = float(argv[argv.index("--tol") + 1]) if "--tol" in argv else TOL
    if "--json" in argv:
        with open(argv[argv.index("--json") + 1]) as f:
            res = check(json.load(f), tol)
        print(report(res, argv[argv.index("--json") + 1]))
        return exit_code(res)
    if "--engine" in argv:
        codes = []
        for name, side, res in run_probes(argv[argv.index("--engine") + 1]):
            print(f"probe {name:>15} side {side:+d}: {res['verdict']}")
            for note in res["notes"]:
                print("    note: " + note)
            codes.append(exit_code(res))
        return 1 if 1 in codes else (3 if 3 in codes else 0)
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
