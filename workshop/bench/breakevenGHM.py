"""When does a fresh session pay? A cut (/clear plus a handoff note) priced against what a real session's later turns
really cost, turn by turn, from its transcript.

    python -B workshop/bench/breakevenGHM.py <transcript.jsonl> [...] [--handoff 5000] [--reread 0,20000,50000] [--within 10]
    python -B workshop/bench/breakevenGHM.py --scan [--min-mb 2]     every transcript under ~/.claude/projects over 2 MB
    python -B workshop/bench/breakevenGHM.py --selftest              a built transcript with a known answer

Why: in one long real session 92% of the lead's spend came after its context passed 200k tokens (ticket 31). Every
turn re-reads the whole context from cache; a /clear and a handoff reset that, at the price of the handoff and of
re-reading what is still needed. This says, per session, when that trade paid, and turns it into one rule.

What it prints, per transcript (one file is one session; a helper's file under subagents/ is a session of its own):
  1. THE CURVE   dollars per turn = a + b x context, least squares on 3 of every 4 turns; the 4th turn is held out and
                 its error is printed (mean absolute error, as dollars and as a share of the mean turn). Context is a
                 turn's input + cache read + cache write tokens; a turn's dollars are bill.py's cost() at prices.json.
  2. THE CUT     for a single cut after turn k: the old session writes a handoff of H output tokens (one more request,
                 reading its whole context); the fresh session starts from S = B + H + R tokens (B: the session's first
                 turn's context, the system prompt and tools; R: what it re-reads to get going) and then grows as the
                 real session grew after k (every rise added, a fall not subtracted, never above the real
                 context: after a /compact the fresh session is assumed no smaller than the compacted one). Its first turn writes all of its context into the cache at the session's own
                 write tier (the tier that wrote most tokens); every later turn is the real turn with the tokens the
                 cut removed taken out, first from its cache read, then its writes, then its input. Saving(k) = what turns
                 k+1.. cost - (handoff + what they would have cost). The best k and its saving, at each R.
  3. THE RULE    from the fitted slope b: a clear at context C pays its one-time price once(C) back within M turns
                 after the fresh start when M x b x (C - S) covers it. once(C) = the handoff request (C read, H out) +
                 the fresh start's write of S - the read of C the fresh first turn replaces, each by bill.cost, so a
                 price tier over 100k prompt tokens (Haiku 5.5) applies; at one flat price it is S w + H o. N is the
                 smallest C with M b (C - S) >= once(C). Printed as
                 "past N k tokens a clear pays back within M turns", and as the turns it takes at 200k, by the fit
                 and by the read price alone (what one turn's cache read costs at 200k less at S, tiers included).
                 Then the rule replayed: a clear every time the context reaches 200k, 400k, 600k (--at), priced
                 turn by turn as in 2.

Prices and the transcript reader are budget.bill's (bill.py, prices.json), imported, not copied.

What is counterfactual, said plainly: the turns after a cut are assumed to happen as they did, with the same output
and the same growth; R stands in for every file the fresh session would read again (its extra tool turns are not
priced); the handoff is assumed to carry what matters. R is shown at 0, 20k and 50k. The number that would pin R down:
the context a fresh session adds between its first turn and its first edit after a real /clear with a handoff.

Costs every session: nothing (a bench tool, no hook). Quality floor, written before the selftest was run: on a built
transcript whose turns grow by a fixed step and read all earlier context, the fit's slope equals the read price to
1e-15 dollars a token, the held-out error is 0, saving(k) equals the closed form (n-k-2)(ctx_k - S)r - S w - H o for
every k to 1e-9 dollars (k counted from 0, ctx_k at least S; below S the fresh start writes only ctx_k and
nothing is removed), the best k is the closed form's, and the rule's N satisfies its own payback equation.
Added after a second reader (ticket 36): the two payback columns against once / ((200k - S) r); a Haiku 5.5 line whose
fresh start is over 100k (every price at the higher tier); a transcript with 5-minute writes, sidechain lines, an
unpriced request and one 50% drop (tier, request count, drop count); the fit held to its training turns; the
held-out sum error; best_ctx the context of the best turn.
Measured: the transcripts on this machine (ticket 36). Not measured: any real /clear; whether answers stay right.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
BILL_DIR = HERE.parents[1] / "loadout" / "kits" / "limit" / "budget" / "budget.bill"
HOLD_EVERY = 4                       # every 4th turn is held out of the fit
RULE_AT = 200_000                    # the context the "turns to pay back" column is quoted at


def load_bill():
    """budget.bill's bill.py, loaded by its path (loadout is not a package)."""
    spec = importlib.util.spec_from_file_location("bill_for_breakeven", BILL_DIR / "bill.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


bill = load_bill()
PRICES = json.loads((BILL_DIR / "prices.json").read_text(encoding="utf-8"))
_rate_memo: dict = {}
_price_lookup = bill.price_of


def _remembered_rate(prices: dict, model: str):
    """bill.price_of, remembered per model: the cut is priced for every k, so cost() is called ~n^2 times."""
    key = (id(prices), model)
    if key not in _rate_memo:
        _rate_memo[key] = _price_lookup(prices, model)
    return _rate_memo[key]


bill.price_of = _remembered_rate


def priced_turns(path: Path, prices: dict) -> tuple[list[dict], int]:
    """The session's own requests in order, each with its context (`ctx`) and its list dollars (`usd`), and how many
    were left out for having no price row. A lead file's sidechain lines are helpers and are left out; a file under
    subagents/ is all sidechain, so there every request is the session's own."""
    found = bill.requests(path)
    own = [one for one in found if not one["helper"]] or found
    out, unpriced = [], 0
    for one in own:
        spent = bill.cost(prices, one)
        if spent is None:
            unpriced += 1
            continue
        out.append(dict(one, ctx=one["input"] + one["cache_read"] + one["cache_write_5m"] + one["cache_write_1h"],
                        usd=sum(spent.values())))
    return out, unpriced


def line_fit(points: list[tuple[float, float]]) -> tuple[float, float]:
    """(a, b) of y = a + b x by least squares."""
    n = len(points)
    mx = sum(x for x, _ in points) / n
    my = sum(y for _, y in points) / n
    sxx = sum((x - mx) ** 2 for x, _ in points)
    b = sum((x - mx) * (y - my) for x, y in points) / sxx if sxx else 0.0
    return my - b * mx, b


def curve_of(turns: list[dict]) -> dict | None:
    """The cost curve: fitted on the turns not held out, scored on the held-out ones."""
    train = [(t["ctx"], t["usd"]) for i, t in enumerate(turns) if i % HOLD_EVERY != HOLD_EVERY - 1]
    test = [(t["ctx"], t["usd"]) for i, t in enumerate(turns) if i % HOLD_EVERY == HOLD_EVERY - 1]
    if len(train) < 3 or not test:
        return None
    a, b = line_fit(train)
    errors = [abs(y - (a + b * x)) for x, y in test]
    mean_cost = sum(y for _, y in test) / len(test)
    mae = sum(errors) / len(errors)
    total = sum(y for _, y in test)
    summed = abs(sum(a + b * x for x, _ in test) - total) / total if total else 0.0
    return {"a": a, "b": b, "mae": mae, "mae_share": mae / mean_cost if mean_cost else 0.0, "held_out": len(test),
            "sum_share": summed}


def write_tier(turns: list[dict]) -> str:
    """The cache tier this session wrote most tokens to."""
    hour = sum(t["cache_write_1h"] for t in turns)
    five = sum(t["cache_write_5m"] for t in turns)
    return "cache_write_1h" if hour >= five else "cache_write_5m"


def strip_context(turn: dict, removed: int) -> dict:
    """The request with `removed` context tokens taken out: from its cache read first, then its writes, then input."""
    new = dict(turn)
    for kind in ("cache_read", "cache_write_1h", "cache_write_5m", "input"):
        take = min(new[kind], removed)
        new[kind] -= take
        removed -= take
    return new


def usd_of(prices: dict, request: dict) -> float:
    return sum(bill.cost(prices, request).values())


def replay_cuts(turns: list[dict], handoff: int, reread: int, prices: dict, tier: str, cut_at: int | None = None,
                clear_past: int | None = None) -> tuple[float, int]:
    """(dollars saved, cuts made) against the real session: one cut after turn `cut_at` (0-based), or a cut after
    every turn whose context (the fresh one, once cut) reaches `clear_past`. Each cut pays a handoff request (its
    whole context read, H tokens out); the next turn is a fresh start (see the module's THE CUT); later turns follow
    the real session's rises and never exceed its context (fresh_contexts)."""
    start = turns[0]["ctx"] + handoff + reread
    saved, cuts, now = 0.0, 0, None                     # now: the fresh context of the turn before, None while uncut
    first = cut_at if cut_at is not None else 0
    for j in range(first, len(turns)):
        turn = turns[j]
        if now is None:
            ctx, paid = turn["ctx"], turn["usd"]
        elif now == "fresh":
            ctx = min(turn["ctx"], start + max(0, turn["ctx"] - turns[j - 1]["ctx"]))
            request = {"model": turn["model"], "input": turn["input"], "output": turn["output"], "cache_read": 0,
                       "cache_write_5m": 0, "cache_write_1h": 0}
            request[tier] = max(0, ctx - turn["input"])
            paid = usd_of(prices, request)
        else:
            ctx = fresh_contexts(now, turns[j - 1]["ctx"], turn["ctx"])
            paid = usd_of(prices, strip_context(turn, turn["ctx"] - ctx))
        saved += turn["usd"] - paid
        cut = j == cut_at if cut_at is not None else (clear_past is not None and ctx >= clear_past)
        if cut and j < len(turns) - 1:
            saved -= usd_of(prices, {"model": turn["model"], "input": 0, "output": handoff, "cache_read": ctx,
                                     "cache_write_5m": 0, "cache_write_1h": 0})
            cuts, now = cuts + 1, "fresh"
        else:
            now = None if (now is None) else ctx
    return saved, cuts


def fresh_contexts(fresh_before: int, real_before: int, real_now: int) -> int:
    """A cut session's next context: it rises as the real one rose (a fall adds nothing) and never exceeds it."""
    return min(real_now, fresh_before + max(0, real_now - real_before))


def main_model(turns: list[dict]) -> str:
    counts: dict = {}
    for t in turns:
        counts[t["model"]] = counts.get(t["model"], 0) + 1
    return max(counts, key=counts.get)


def payback_rule(turns: list[dict], slope: float, handoff: int, reread: int, within: int, prices: dict, tier: str) -> dict:
    """N (context at which a clear pays back within `within` turns) and the turns it takes at RULE_AT. Every price is
    bill.cost's, so a model's tier over 100k prompt tokens applies: the one-time price of a clear at context C is the
    handoff request (C read, H out) plus the fresh start's write of S, less the read of C that the fresh first turn
    replaces; the turns counted are those after the fresh start."""
    model = main_model(turns)
    start = turns[0]["ctx"] + handoff + reread
    def usd(**tokens) -> float:
        return usd_of(prices, dict({"model": model, "input": 0, "output": 0, "cache_read": 0, "cache_write_5m": 0,
                                    "cache_write_1h": 0}, **tokens))
    def once_at(ctx: int) -> float:
        return usd(**{tier: start}) + usd(cache_read=ctx, output=handoff) - usd(cache_read=ctx)
    once = once_at(RULE_AT)
    per_turn = usd(cache_read=RULE_AT) - usd(cache_read=start) if RULE_AT > start else 0.0
    out = {"N": None, "turns_at": None, "once": once, "start": start,
           "turns_at_read": once / per_turn if per_turn > 0 else None}
    if slope > 0:
        n_ctx = start + 1                       # once_at only steps up with C: the fixed point from below is the smallest N
        for _ in range(20):
            nxt = start + once_at(int(n_ctx)) / (within * slope)
            if nxt == n_ctx:
                break
            n_ctx = nxt
        out.update(N=n_ctx, once_N=once_at(int(n_ctx)),
                   turns_at=once / ((RULE_AT - start) * slope) if RULE_AT > start else None)
    return out


def session_report(path: Path, handoff: int, rereads: list[int], within: int, prices: dict = PRICES,
                   marks: tuple = ()) -> dict | None:
    turns, unpriced = priced_turns(path, prices)
    if len(turns) < 2:
        return None
    tier = write_tier(turns)
    out = {"path": str(path), "turns": len(turns), "unpriced": unpriced, "usd": sum(t["usd"] for t in turns),
           "model": main_model(turns), "base": turns[0]["ctx"], "peak": max(t["ctx"] for t in turns), "tier": tier,
           "drops": sum(1 for i in range(1, len(turns)) if turns[i]["ctx"] < 0.7 * turns[i - 1]["ctx"]),
           "curve": curve_of(turns), "cuts": {}, "ctxs": [t["ctx"] for t in turns]}
    for reread in rereads:
        savings = [replay_cuts(turns, handoff, reread, prices, tier, cut_at=k)[0] for k in range(len(turns) - 1)]
        best = max(range(len(savings)), key=savings.__getitem__)
        rule = payback_rule(turns, out["curve"]["b"], handoff, reread, within, prices, tier) if out["curve"] else None
        policies = {mark: replay_cuts(turns, handoff, reread, prices, tier, clear_past=mark)
                    for mark in marks if mark > turns[0]["ctx"] + handoff + reread}
        out["cuts"][reread] = {"savings": savings, "best_k": best, "best_ctx": turns[best]["ctx"],
                               "best_usd": savings[best], "rule": rule, "policies": policies}
    return out


def printed(rep: dict, handoff: int, within: int, every: bool = False, marks: tuple = ()) -> list[str]:
    c = rep["curve"]
    lines = [f"{rep['path']}",
             f"  {rep['turns']} turns ({rep['unpriced']} unpriced, left out), {rep['model']}, ${rep['usd']:.4f}; context "
             f"{rep['base']:,} at turn 1, peak {rep['peak']:,}; writes at {rep['tier']}; {rep['drops']} drops of 30%+"]
    if c:
        lines.append(f"  curve: $/turn = {c['a']:.5f} + {c['b'] * 1e5:.5f} per 100k context; held out {c['held_out']} turns: "
                     f"mean abs error ${c['mae']:.5f} ({c['mae_share']:.0%} of the mean turn); their sum off by {c['sum_share']:.1%}")
    for reread, cut in rep["cuts"].items():
        rule = cut["rule"]
        tail = ""
        if rule and rule["N"] is not None:
            at = f"{rule['turns_at']:.1f}" if rule["turns_at"] is not None else "never (start is past it)"
            by_read = f"{rule['turns_at_read']:.1f}" if rule["turns_at_read"] is not None else "never"
            tail = (f"; rule: past {rule['N'] / 1000:,.0f}k tokens a clear pays back within {within} turns "
                    f"(one-time ${rule['once']:.4f}); at {RULE_AT // 1000}k it takes {at} turns by the fit, "
                    f"{by_read} by the read price alone")
        lines.append(f"  R={reread // 1000}k H={handoff // 1000}k: best cut after turn {cut['best_k'] + 1} "
                     f"(context {cut['best_ctx']:,}) saves ${cut['best_usd']:.4f} = {cut['best_usd'] / rep['usd']:.0%}{tail}")
        for mark in marks:
            k = next((i for i, ctx in enumerate(rep["ctxs"][:-1]) if ctx >= mark), None)
            if k is not None:
                saved = cut["savings"][k]
                lines.append(f"    one cut at the first turn at {mark // 1000}k+ (turn {k + 1}): saves ${saved:.4f} = {saved / rep['usd']:.0%}")
        for mark, (saved, cuts) in cut["policies"].items():
            lines.append(f"    a clear every time the context reaches {mark // 1000}k: {cuts} cuts, saves ${saved:.4f} = {saved / rep['usd']:.0%}")
        if every:
            lines += [f"    k={k + 1} saving ${s:.4f}" for k, s in enumerate(cut["savings"])]
    return lines


def transcripts_over(min_bytes: int) -> list[Path]:
    root = Path.home() / ".claude" / "projects"
    return sorted((p for p in root.glob("**/*.jsonl") if p.stat().st_size > min_bytes), key=lambda p: p.stat().st_size)


def table_rows(reports: list[dict], rereads: list[int], within: int) -> list[str]:
    """One markdown row a session: the ticket's table."""
    head = ("| transcript | MB | turns | model | $ | peak ctx | $/turn per 100k ctx | held-out err: a turn, the sum | "
            + " | ".join(f"best cut R={r // 1000}k: ctx, $ saved (%)" for r in rereads)
            + f" | N for {within} turns (R={rereads[min(1, len(rereads) - 1)] // 1000}k) |")
    rows = [head, "|" + "---|" * (head.count("|") - 1)]
    for rep in reports:
        path = Path(rep["path"])
        sub = "subagents" in path.parts
        name = (path.parents[1].name[:8] + "/" + path.stem[-10:]) if sub else (path.parent.name[-20:] + "/" + path.name[:8])
        c = rep["curve"]
        cells = [name, f"{path.stat().st_size / 1e6:.1f}", str(rep["turns"]), rep["model"].replace("claude-", ""),
                 f"{rep['usd']:.2f}", f"{rep['peak'] / 1000:.0f}k",
                 f"{c['b'] * 1e5:.4f}" if c else "-", f"{c['mae_share']:.0%}, {c['sum_share']:.0%}" if c else "-"]
        for r in rereads:
            cut = rep["cuts"][r]
            cells.append(f"{cut['best_ctx'] / 1000:.0f}k, {cut['best_usd']:.2f} ({cut['best_usd'] / rep['usd']:.0%})")
        rule = rep["cuts"][rereads[min(1, len(rereads) - 1)]]["rule"]
        cells.append(f"{rule['N'] / 1000:.0f}k" if rule and rule["N"] is not None else "-")
        rows.append("| " + " | ".join(cells) + " |")
    return rows


def selftest() -> int:
    """A built transcript: base B, each turn adds G tokens, reads every earlier token, writes its G new ones at the
    1-hour tier, outputs 100. Every number checked against its closed form."""
    import tempfile
    model, base, step, n, handoff, reread = "claude-opus-5-5", 20_000, 10_000, 40, 5_000, 20_000
    rate = bill.price_of(PRICES, model)
    r, o, w = rate["read"] / 1e6, rate["out"] / 1e6, rate["in"] * PRICES["write_1h_times_input"] / 1e6
    lines = []
    for i in range(n):
        ctx = base + i * step
        written = ctx if i == 0 else step
        lines.append(json.dumps({"type": "assistant", "message": {"id": f"m{i}", "model": model, "content": [], "usage": {
            "input_tokens": 0, "output_tokens": 100, "cache_read_input_tokens": ctx - written,
            "cache_creation_input_tokens": written, "cache_creation": {"ephemeral_5m_input_tokens": 0}}}}))
    bad = []
    with tempfile.TemporaryDirectory(prefix="breakeven-test-") as tmp:
        path = Path(tmp) / "built.jsonl"
        path.write_text("\n".join(lines), encoding="utf-8")
        rep = session_report(path, handoff, [reread], 10)
        turns, _ = priced_turns(path, PRICES)
    start = base + handoff + reread
    want = [(n - k - 2) * max(0, base + k * step - start) * r - min(start, base + k * step) * w - handoff * o
            for k in range(n - 1)]
    got = rep["cuts"][reread]["savings"]
    bad += [f"saving at k={k + 1}: {g:.9f}, closed form {e:.9f}" for k, (g, e) in enumerate(zip(got, want)) if abs(g - e) > 1e-9]
    best = max(range(len(want)), key=want.__getitem__)
    bad += [f"best cut after turn {rep['cuts'][reread]['best_k'] + 1}, closed form {best + 1}"] * (rep["cuts"][reread]["best_k"] != best)
    bad += ["the curve was not fitted"] * (rep["curve"] is None)
    for args, want_ctx in (((180, 300, 50), 50), ((50, 50, 60), 60), ((40, 100, 130), 70), ((40, 130, 100), 40)):
        bad += [f"fresh_contexts{args} = {fresh_contexts(*args)}, not {want_ctx}"] * (fresh_contexts(*args) != want_ctx)
    once = replay_cuts(turns, handoff, reread, PRICES, "cache_write_1h", clear_past=base + 29 * step)
    bad += [f"clearing past turn 30's context: {once}, not one cut saving {got[29]:.6f}"] * (
        once[1] != 1 or abs(once[0] - got[29]) > 1e-9)
    # turn 1 writes its whole base (a fresh start) and is off the line, so the slope is checked on turns 2.. only
    clean = [dict(ctx=base + i * step, usd=(base + (i - 1) * step) * r + step * w + 100 * o) for i in range(1, n)]
    cc = curve_of(clean)
    bad += [f"held-out error {cc['mae']:.2e} on a straight line"] * (cc["mae"] > 1e-12)
    bad += [f"curve_of slope {cc['b']:.3e}, read price {r:.3e}"] * (abs(cc["b"] - r) > 1e-15)
    cut = rep["cuts"][reread]
    bad += [f"best_ctx {cut['best_ctx']}, turn {cut['best_k'] + 1} has {turns[cut['best_k']]['ctx']}"] * (
        cut["best_ctx"] != turns[cut["best_k"]]["ctx"])
    rule = payback_rule([{"ctx": base, "model": model}], r, handoff, reread, 10, PRICES, "cache_write_1h")
    payback = 10 * r * (rule["N"] - start)
    bad += [f"rule N={rule['N']:.0f} pays back {payback:.6f}, not its one-time {rule['once_N']:.6f}"] * (abs(payback - rule["once_N"]) > 1e-9)
    bad += [f"one-time price {rule['once']:.6f}, closed form {start * w + handoff * o:.6f}"] * (abs(rule["once"] - (start * w + handoff * o)) > 1e-12)
    for key in ("turns_at", "turns_at_read"):   # slope = read price, so both columns are once / ((200k - S) r)
        want_turns = (start * w + handoff * o) / ((RULE_AT - start) * r)
        bad += [f"{key} {rule[key]}, closed form {want_turns:.6f}"] * (rule[key] is None or abs(rule[key] - want_turns) > 1e-9)
    # Haiku 5.5: every price at its higher tier once a prompt is over 100k tokens
    hk = PRICES["models"]["claude-haiku-5-5"]
    lo, hi = hk, hk["over"]
    for hbase, hre, write_rate in ((70_000, 50_000, hi), (30_000, 0, lo)):   # S = 125k (over) and S = 35k (under)
        s = hbase + handoff + hre
        once_want = s * write_rate["in"] * PRICES["write_5m_times_input"] / 1e6 + handoff * hi["out"] / 1e6
        per_want = (RULE_AT * hi["read"] - s * (hi if s > 100_000 else lo)["read"]) / 1e6
        hr = payback_rule([{"ctx": hbase, "model": "claude-haiku-5-5"}], 1e-7, handoff, hre, 10, PRICES, "cache_write_5m")
        bad += [f"haiku S={s}: one-time {hr['once']:.6f}, closed form {once_want:.6f}"] * (abs(hr["once"] - once_want) > 1e-12)
        bad += [f"haiku S={s}: turns by read price {hr['turns_at_read']}, closed form {once_want / per_want:.6f}"] * (
            abs(hr["turns_at_read"] - once_want / per_want) > 1e-9)
        bad += [f"haiku S={s}: N={hr['N']:.0f} pays back {10 * 1e-7 * (hr['N'] - s):.6f}, not {hr['once_N']:.6f}"] * (
            abs(10 * 1e-7 * (hr["N"] - s) - hr["once_N"]) > 1e-9)
    # a second transcript: 5-minute writes, two sidechain (helper) lines, one unpriced request, one 50% drop
    lines2, ctx2 = [], []
    for i in range(12):
        ctx = 20_000 + i * step if i != 8 else (20_000 + 7 * step) // 2
        written = ctx if i in (0, 8) else step
        ctx2.append(ctx)
        lines2.append(json.dumps({"type": "assistant", "message": {"id": f"q{i}", "model": model, "content": [], "usage": {
            "input_tokens": 0, "output_tokens": 100, "cache_read_input_tokens": ctx - written,
            "cache_creation_input_tokens": written, "cache_creation": {"ephemeral_5m_input_tokens": written}}}}))
    for i in range(2):
        lines2.append(json.dumps({"type": "assistant", "isSidechain": True, "message": {"id": f"h{i}", "model": model,
            "content": [], "usage": {"input_tokens": 5, "output_tokens": 10, "cache_read_input_tokens": 0,
            "cache_creation_input_tokens": 900_000, "cache_creation": {"ephemeral_5m_input_tokens": 0}}}}))
    lines2.append(json.dumps({"type": "assistant", "message": {"id": "u0", "model": "claude-nonesuch", "content": [],
        "usage": {"input_tokens": 10, "output_tokens": 10}}}))
    with tempfile.TemporaryDirectory(prefix="breakeven-test-") as tmp:
        path = Path(tmp) / "built2.jsonl"
        path.write_text("\n".join(lines2), encoding="utf-8")
        rep2 = session_report(path, handoff, [reread], 10)
    bad += [f"tier {rep2['tier']}, the transcript writes at 5m"] * (rep2["tier"] != "cache_write_5m")
    bad += [f"{rep2['turns']} own requests, not 12 (sidechain lines are helpers)"] * (rep2["turns"] != 12)
    bad += [f"{rep2['unpriced']} unpriced, not 1"] * (rep2["unpriced"] != 1)
    bad += [f"{rep2['drops']} drops of 30%+, not 1"] * (rep2["drops"] != 1)
    bad += [f"peak {rep2['peak']}, not {max(ctx2)}"] * (rep2["peak"] != max(ctx2))
    # the fit is held to its training turns: held-out turns lifted by $1 move neither a nor b, and are off by $1 each
    lifted = [dict(ctx=c, usd=c * 1e-6 + (1.0 if i % HOLD_EVERY == HOLD_EVERY - 1 else 0.0))
              for i, c in enumerate(range(10_000, 410_000, 10_000))]
    lc = curve_of(lifted)
    test_sum = sum(t["usd"] for i, t in enumerate(lifted) if i % HOLD_EVERY == HOLD_EVERY - 1)
    bad += [f"fit on lifted held-out turns: b {lc['b']:.3e}, a {lc['a']:.3e}"] * (abs(lc["b"] - 1e-6) > 1e-15 or abs(lc["a"]) > 1e-9)
    bad += [f"held-out error {lc['mae']:.6f}, not 1"] * (abs(lc["mae"] - 1.0) > 1e-9)
    bad += [f"held-out sum error {lc['sum_share']:.6f}, not {lc['held_out'] / test_sum:.6f}"] * (
        abs(lc["sum_share"] - lc["held_out"] / test_sum) > 1e-9)
    for item in bad:
        print("  " + item, file=sys.stderr)
    print("BREAKEVEN " + ("FAILED" if bad else "OK"))
    return 1 if bad else 0


def main(argv: list[str]) -> int:
    if "--selftest" in argv:
        return selftest()
    ap = argparse.ArgumentParser(description="when a /clear with a handoff would have paid, from real transcripts")
    ap.add_argument("transcript", nargs="*", type=Path)
    ap.add_argument("--scan", action="store_true", help="every transcript under ~/.claude/projects over --min-mb")
    ap.add_argument("--min-mb", type=float, default=2.0, help="MiB (2 = 2,097,152 bytes)")
    ap.add_argument("--handoff", type=int, default=5000, help="tokens the handoff note carries (written as output)")
    ap.add_argument("--reread", default="0,20000,50000", help="tokens a fresh session re-reads, comma list")
    ap.add_argument("--within", type=int, default=10, help="turns the rule's payback must fit in")
    ap.add_argument("--table", action="store_true", help="print a markdown table, one row a session")
    ap.add_argument("--every", action="store_true", help="also the saving at every k")
    ap.add_argument("--at", default="200000,400000,600000", help="also the saving of a cut at the first turn at these contexts")
    a = ap.parse_args(argv)
    rereads = [int(x) for x in a.reread.split(",") if x.strip()]
    paths = transcripts_over(int(a.min_mb * 1024 * 1024)) if a.scan else a.transcript
    if not paths:
        print("REFUSED: no transcript given (or none over the size with --scan)")
        return 2
    marks = tuple(int(x) for x in a.at.split(",") if x.strip())
    reports = [rep for rep in (session_report(p, a.handoff, rereads, a.within, marks=marks) for p in paths) if rep]
    for rep in reports:
        print("\n".join(printed(rep, a.handoff, a.within, a.every, marks)))
    if a.table:
        print("\n".join(table_rows(reports, rereads, a.within)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
