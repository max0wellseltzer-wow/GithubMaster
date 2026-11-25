"""Separate compilation for sessions: what a long session would have cost cut into short ones joined by handoffs.

Usage: split.py TRANSCRIPT.jsonl [--handoff 3000] [--reorient 15000] [--prefix-cut N] [--helpers DIR]   one table: S (context at which a fresh
                                                                       session starts) -> cost vs the real one
       split.py --selftest

C++ compiles each translation unit alone and links the results; a header is re-read, not the whole program.
A session re-sends its whole context every turn, so one long session costs about the square of its length.
This replays a REAL transcript's turns (each assistant message's billed usage, deduped by message id) and
asks: had a fresh session started whenever the context passed S tokens, carrying a handoff of H tokens and
paying R tokens of re-reading to get going again, what would the same turns have cost?

Model (stated, not hidden): context of a turn = cache_read + cache_write + input. After a split at turn s, a
turn's context is P + H + R + (ctx_t - ctx_s), P the transcript's first-turn context (the fixed prefix). The
first turn of each new session writes its whole context to cache; later turns read it. Output and the real
turns' own new tokens are unchanged. Price weights are list ratios (input 1, cache write 1.25, cache read 0.1,
output 5): the saving is a ratio, so the model's absolute price does not matter. What the model cannot see:
whether the work after a split is as good (a weaker handoff can cost turns); the bench decides that.
"""
import json
import sys
from pathlib import Path

W = dict(inp=1.0, cw=1.25, cr=0.1, out=5.0)
TIERS = {"1h": 0, "5m": 0}       # cache-write tokens per tier seen by turns(); price_writes() sets W["cw"] from them


def price_writes():
    """Cache writes at their real tier: 5-minute 1.25x, 1-hour 2x (a skeptic found this session's were all 1h)."""
    n = TIERS["1h"] + TIERS["5m"]
    W["cw"] = (2.0 * TIERS["1h"] + 1.25 * TIERS["5m"]) / n if n else 1.25


def turns(path):
    seen, out = set(), []
    for line in open(path, encoding="utf-8"):
        try:
            m = json.loads(line)
        except ValueError:
            continue
        msg = m.get("message") or {}
        u, mid = msg.get("usage"), msg.get("id")
        if m.get("type") != "assistant" or not u or mid in seen:
            continue
        seen.add(mid)
        cc = u.get("cache_creation") or {}
        TIERS["1h"] += cc.get("ephemeral_1h_input_tokens", 0)
        TIERS["5m"] += cc.get("ephemeral_5m_input_tokens", 0)
        out.append(dict(inp=u.get("input_tokens", 0), cw=u.get("cache_creation_input_tokens", 0),
                        cr=u.get("cache_read_input_tokens", 0), out=u.get("output_tokens", 0)))
    return out


def cost(t):
    return sum(W[k] * t[k] for k in W)


def simulate(ts, S, H, R):
    """Cost of the same turns with a fresh session whenever context passes S (and has grown since the last start)."""
    if not ts:
        return 0.0, 0
    ctx = [t["inp"] + t["cw"] + t["cr"] for t in ts]
    P = ctx[0]
    total, base, carry, splits = 0.0, None, 0, 0
    for i, t in enumerate(ts):
        c = ctx[i] if base is None else max(P + carry + ctx[i] - base, P + carry)
        fresh = False
        if c > S and i and (base is None or ctx[i - 1] > base):
            splits, base, carry, fresh = splits + 1, ctx[i - 1], H + R, True
            c = max(P + carry + ctx[i] - base, P + carry)
        new = t["inp"] + t["cw"]                # what this turn adds is written either way
        if fresh:                               # first turn of a session: the whole context is written
            total += W["cw"] * c + W["out"] * t["out"]
        else:
            total += W["cr"] * max(c - new, 0) + W["cw"] * new + W["out"] * t["out"]
    return total, splits


def ski(ts, H, R):
    """Ski rental (rent or buy, 2-competitive): keep the session while the rent it has paid above a fresh start's
    context, since the last start, is below the price of one fresh start; then start fresh. No threshold to guess."""
    if not ts:
        return 0.0, 0
    ctx = [t["inp"] + t["cw"] + t["cr"] for t in ts]
    P = ctx[0]
    total, base, carry, splits, rent = 0.0, None, 0, 0, 0.0
    for i, t in enumerate(ts):
        c = ctx[i] if base is None else max(P + carry + ctx[i] - base, P + carry)
        fresh_c = P + H + R
        buy = W["cw"] * fresh_c - W["cr"] * fresh_c          # what one fresh start costs above a normal turn
        fresh = False
        if i and rent >= buy and (base is None or ctx[i - 1] > base):
            splits, base, carry, fresh, rent = splits + 1, ctx[i - 1], H + R, True, 0.0
            c = max(P + carry + ctx[i] - base, P + carry)
        rent += W["cr"] * max(c - fresh_c, 0)
        new = t["inp"] + t["cw"]
        total += (W["cw"] * c if fresh else W["cr"] * max(c - new, 0) + W["cw"] * new) + W["out"] * t["out"]
    return total, splits


def shrink(ts, cut):
    """The same turns with a prefix `cut` tokens smaller (a leaner start: fewer tools, skills, notes listed)."""
    out = []
    for t in ts:
        t = dict(t)
        take = min(cut, t["cr"])
        t["cr"] -= take
        t["cw"] -= min(cut - take, t["cw"])
        out.append(t)
    return out


def table(path, H=3000, R=15000, cut=0, helpers=None):
    real_ts = turns(path)
    price_writes()
    fixed = 0.0                    # helpers are their own sessions: a split of the lead does not change them
    if helpers:
        for h in sorted(Path(helpers).glob("*.jsonl")):
            fixed += sum(cost(t) for t in turns(h))
    ts = shrink(real_ts, cut) if cut else real_ts
    real = sum(cost(t) for t in real_ts) + fixed
    if cut:
        lean = sum(cost(t) for t in ts) + fixed
        print(f"prefix {cut:,} tokens smaller, no splits: {100 * (lean - real) / real:+.0f}%")
    peak = max(t["inp"] + t["cw"] + t["cr"] for t in ts)
    rows = [f"turns {len(ts)}, peak context {peak:,}, real cost {real:,.0f} units (helpers {fixed:,.0f}); cache write "
            f"{W['cw']:.2f}x; handoff {H:,}, re-read {R:,}",
            "S (fresh start at)   splits   cost      vs real"]
    for S in (40_000, 60_000, 80_000, 120_000, 160_000, 250_000):
        c, n = simulate(ts, S, H, R)
        c += fixed
        rows.append(f"{S:>8,}            {n:>4}    {c:>9,.0f}  {100 * (c - real) / real:+.0f}%")
    c, n = ski(ts, H, R)
    c += fixed
    rows.append(f"ski rule            {n:>4}    {c:>9,.0f}  {100 * (c - real) / real:+.0f}%")
    return "\n".join(rows)


def selftest():
    grow = [dict(inp=0, cw=1000, cr=10_000 + 1000 * i, out=100) for i in range(200)]   # 200 turns, +1k a turn
    real = sum(cost(t) for t in grow)
    assert abs(simulate(grow, 10**9, 0, 0)[0] - real) / real < 0.02        # never splitting = the real cost
    c, n = simulate(grow, 50_000, 2000, 5000)
    assert n >= 4 and c < real, (n, c, real)                                 # a growing session gains from splits
    flat = [dict(inp=0, cw=0, cr=30_000, out=100) for _ in range(50)]
    assert simulate(flat, 20_000, 2000, 5000)[1] <= 1                        # one split at most: P alone is > S
    c, n = ski(grow, 2000, 5000)
    assert n >= 1 and c < real, (n, c, real)                                 # the ski rule splits a growing one
    assert ski(flat, 2000, 5000)[1] == 0                                     # and never a flat one
    print("selftest ok")


if __name__ == "__main__":
    a = sys.argv[1:]
    if a == ["--selftest"]:
        selftest()
    elif a:
        H = int(a[a.index("--handoff") + 1]) if "--handoff" in a else 3000
        R = int(a[a.index("--reorient") + 1]) if "--reorient" in a else 15000
        cut = int(a[a.index("--prefix-cut") + 1]) if "--prefix-cut" in a else 0
        hp = a[a.index("--helpers") + 1] if "--helpers" in a else None
        print(table(a[0], H, R, cut, hp))
    else:
        sys.exit(__doc__)
