"""token_usage_guide - price a model switch, a clear or compact, a subagent or a lower effort against staying
put, from the claude-api price table and cache rules (backs the token-usage-guide skill).

    python token_usage_guide.py switch --context 120k --from opus --to haiku --steps 20 [--away-min 25]
    python token_usage_guide.py clear --context 150k --model opus --summary 6k --steps 30 [--how compact]
    python token_usage_guide.py subagent --context 150k --main opus --sub haiku --steps 15 [--brief 15k]
    python token_usage_guide.py effort --context 150k --model opus --steps 20 --out-now 3k --out-lower 1k
    python token_usage_guide.py prices
    python token_usage_guide.py --selftest

Each pricing command also takes --per-step-in and --per-step-out (thinking counts as output), --ttl 5m|1h,
--plan api|subscription and --price MODEL=IN,OUT[,READ] in $ per million tokens (repeatable). switch and
subagent also take --token-factor F: the second model's token count for text that is 1 token on the first.
Pure stdlib and read-only: it prints and writes nothing.
"""
from __future__ import annotations

import argparse
import contextlib
import io
import math
import sys

PRICES_AS_OF = "2026-10-06"
SOURCE = "claude-api skill (shared/models.md for prices, shared/prompt-caching.md for cache rules)"

# $ per million tokens: (largest prompt the tier covers, or None), input, output, cache read (None = 0.1x input).
TABLE = {
    "claude-fable-5-1": [(None, 10.0, 50.0, 0.25)],
    "claude-fable-5": [(None, 10.0, 50.0, 1.0)],
    "claude-opus-5-5": [(None, 4.0, 20.0, 0.20)],
    "claude-opus-5": [(None, 5.0, 25.0, None)],
    "claude-sonnet-5-5": [(None, 2.0, 10.0, 0.20)],
    "claude-haiku-5-5": [(100_000, 0.10, 0.50, None), (None, 0.50, 2.50, None)],
}
ALIASES = {"fable": "claude-fable-5-1", "opus": "claude-opus-5-5", "sonnet": "claude-sonnet-5-5",
           "haiku": "claude-haiku-5-5"}
WRITE = {"5m": 1.25, "1h": 2.0}  # cache write price as a multiple of input, by cache lifetime
TTL_MIN = {"5m": 5.0, "1h": 60.0}
READ_DEFAULT = 0.1               # cache read multiple where the docs state no read price
BAND = 0.05                      # within 5% of staying put reads as break-even (proposed, not measured)
SEARCH = 400                     # steps searched for the step where a plan starts paying
MAX_STEPS = 10_000
FACTOR_RANGE = (0.5, 3.0)        # --token-factor bounds (proposed); the docs put tokenizer gaps at about 1x to 1.35x
GUESS = {"per_step_in": 3000, "per_step_out": 1000, "min_per_step": 1.0, "summary": 5000, "base": 0,
         "brief": 15000, "result": 1500, "later": 0}  # proposed defaults; every one used is printed


def _key(name: str) -> str:
    k = name.strip().lower().replace(".", "-").replace("_", "-")
    return ALIASES.get(k, k)


def resolve(name: str, table: dict) -> str:
    k = _key(name)
    for cand in (k, "claude-" + k):
        if cand in table:
            return cand
    raise ValueError(f"unknown model {name!r}. Known: {', '.join(table)}. "
                     f"Add it with --price {name}=IN,OUT[,READ] in $ per million tokens.")


def add_price(spec: str, table: dict) -> None:
    name, sep, nums = spec.partition("=")
    try:
        vals = [float(p) for p in nums.split(",")] if sep else []
    except ValueError:
        vals = []
    if (not name.strip() or len(vals) not in (2, 3) or vals[0] <= 0
            or any(v < 0 or not math.isfinite(v) for v in vals)):
        raise ValueError(f"--price wants MODEL=IN,OUT[,READ] as plain numbers in $ per million tokens, got {spec!r}")
    try:
        key = resolve(name, table)
    except ValueError:
        key = _key(name)
    table[key] = [(None, vals[0], vals[1], vals[2] if len(vals) == 3 else None)]


def rates(table: dict, model: str, prompt: int) -> tuple:
    """(input, output, cache read) in $ per token for one request whose prompt is `prompt` tokens."""
    for cap, tin, tout, tread in table[model]:
        if cap is None or prompt <= cap:
            return tin / 1e6, tout / 1e6, (tin * READ_DEFAULT if tread is None else tread) / 1e6
    raise ValueError(f"{model}: the last price tier must have no cap")


def request_cost(table: dict, model: str, read: int, write: int, out: int, ttl: str) -> float:
    """One request: `read` tokens from this model's cache, `write` tokens into it, `out` tokens of output."""
    tin, tout, tread = rates(table, model, read + write)
    return read * tread + write * tin * WRITE[ttl] + out * tout


def scaled(n: int, factor: float) -> int:
    """The token count on another tokenizer for text that is `n` tokens on this one."""
    return int(round(n * factor))


def walk_rows(table, model, cached, ctx, add_in, add_out, ttl, limit, cold=False):
    """Steps on one model. Each sends the context plus add_in, reads what is cached, writes the rest and
    makes add_out of output; `cold` means the cache expires between steps. Yields (step, total so far,
    cached after, context after)."""
    total = 0.0
    for n in range(1, limit + 1):
        prompt = ctx + add_in
        cached = 0 if cold else cached
        total += request_cost(table, model, cached, prompt - cached, add_out, ttl)
        cached, ctx = prompt, prompt + add_out
        yield n, total, cached, ctx


def cache_breakeven(ttl: str, read_mult: float = READ_DEFAULT):
    """Fewest requests sharing one prefix for which caching beats sending it uncached (None if never)."""
    if read_mult >= 1:
        return None
    k = 1
    while WRITE[ttl] + (k - 1) * read_mult >= k:
        k += 1
    return k


def verdict(stay: float, other: float) -> str:
    gap = stay - other
    if gap > BAND * stay:
        return "WORTH IT"
    if gap < -BAND * stay:
        return "WASTEFUL"
    return "BREAK-EVEN"


def _track(res: dict, n: int, steps: int, stay: float, other: float, **extra) -> None:
    """Grow the runs of plan lengths that cost no more than staying put; keep the planned length's numbers.
    A switch can pay at short lengths, stop when A's cache expires, then pay again, so these are runs."""
    if other <= stay:
        spans = res["spans"]
        if spans and spans[-1][1] == n - 1:
            spans[-1][1] = n
        else:
            spans.append([n, n])
    if n == steps:
        res.update(stay=stay, other=other, **extra)


def price_switch(table, a, b, ctx, add_in, add_out, ttl, steps, pace, factor=1.0) -> dict:
    """Stay on A, or go to B for `steps` and come back. Both sides are priced through the first request back on
    A, the only later request whose cost differs: A's cache holds the old context if it is still warm. Sizes are
    in A's tokens; B counts the same text as `factor` times as many, and the trip back is in A's tokens again."""
    cold = pace >= TTL_MIN[ttl]
    expires = math.ceil(TTL_MIN[ttl] / pace - 1e-9) if pace > 0 else None
    b_ctx, b_in, b_out = (scaled(n, factor) for n in (ctx, add_in, add_out))
    res = {"spans": [], "expires_at": expires, "cold": cold, "b_ctx": b_ctx,
           "b_first": request_cost(table, b, 0, b_ctx + b_in, b_out, ttl),
           "step_a": request_cost(table, a, ctx, add_in + add_out, add_out, ttl),
           "step_b": request_cost(table, b, b_ctx, b_in + b_out, b_out, ttl)}
    limit = max(steps, SEARCH)
    rows = zip(walk_rows(table, a, ctx, ctx, add_in, add_out, ttl, limit, cold),
               walk_rows(table, b, 0, b_ctx, b_in, b_out, ttl, limit, cold))
    for (n, on_a, cached, now), (_, on_b, _, _) in rows:
        back = now + add_in
        warm = expires is None or n < expires
        kept = ctx if warm else 0
        cached = 0 if cold else cached
        extra = (request_cost(table, a, kept, back - kept, 0, ttl)
                 - request_cost(table, a, cached, back - cached, 0, ttl))
        _track(res, n, steps, on_a, on_b + extra, on_b=on_b, back_extra=extra, warm=warm)
    return res


def price_clear(table, m, ctx, base, summary, add_in, add_out, ttl, steps, how) -> dict:
    """Carry the whole context, or clear (or compact) to `summary` tokens on top of `base`, the system prompt
    and tools, which stay cached on the same model."""
    setup = request_cost(table, m, ctx, 0, summary, ttl) if how == "compact" else 0.0
    res = {"spans": [], "setup": setup,
           "fresh_first": request_cost(table, m, base, summary + add_in, add_out, ttl)}
    limit = max(steps, SEARCH)
    rows = zip(walk_rows(table, m, ctx, ctx, add_in, add_out, ttl, limit),
               walk_rows(table, m, base, base + summary, add_in, add_out, ttl, limit))
    for (n, keep, _, _), (_, fresh, _, _) in rows:
        _track(res, n, steps, keep, fresh + setup)
    return res


def price_subagent(table, main, sub, ctx, brief, result, add_in, add_out, ttl, steps, later, factor=1.0) -> dict:
    """Do the steps inline on the main model, or on a subagent that starts fresh from `brief` tokens and hands
    back `result` tokens. Each of `later` main steps then reads the inline turns, or only the result. Sizes are
    in the main model's tokens; the subagent counts the same text as `factor` times as many."""
    handback = request_cost(table, main, ctx, result, 0, ttl)
    read_main = rates(table, main, ctx)[2]
    s_brief, s_in, s_out = (scaled(n, factor) for n in (brief, add_in, add_out))
    res = {"spans": [], "handback": handback, "sub_start": s_brief,
           "sub_first": request_cost(table, sub, 0, s_brief + s_in, s_out, ttl)}
    limit = max(steps, SEARCH)
    rows = zip(walk_rows(table, main, ctx, ctx, add_in, add_out, ttl, limit),
               walk_rows(table, sub, 0, s_brief, s_in, s_out, ttl, limit))
    for (n, inline, _, now), (_, on_sub, _, _) in rows:
        carried = now - ctx - result
        tail = later * carried * read_main
        _track(res, n, steps, inline + tail, on_sub + handback, inline=inline, tail=tail, on_sub=on_sub,
               carried=carried)
    return res


def price_effort(table, m, ctx, base, add_in, out_now, out_lower, ttl, steps, change) -> dict:
    """Keep the effort, or change it. A top-level change loses the messages cache once and keeps `base` (some
    models lose that too: leave --base at 0 for the safe case); a per-message change keeps the cache."""
    kept = ctx if change == "per-message" else base
    res = {"spans": [],
           "rewrite": request_cost(table, m, kept, ctx - kept, 0, ttl) - request_cost(table, m, ctx, 0, 0, ttl)}
    limit = max(steps, SEARCH)
    rows = zip(walk_rows(table, m, ctx, ctx, add_in, out_now, ttl, limit),
               walk_rows(table, m, kept, ctx, add_in, out_lower, ttl, limit))
    for (n, now, _, _), (_, low, _, _) in rows:
        _track(res, n, steps, now, low)
    return res


def usd(x: float) -> str:
    return ("-" if x < 0 else "") + f"${abs(x):,.3f}"


def tokens(text: str) -> int:
    t = text.strip().lower().replace(",", "").replace("_", "")
    mult = {"k": 1_000, "m": 1_000_000}.get(t[-1:], 1)
    try:
        v = float(t[:-1] if mult > 1 else t) * mult
    except ValueError:
        raise argparse.ArgumentTypeError(f"not a token count: {text!r} (try 120000 or 120k)") from None
    if not math.isfinite(v):
        raise argparse.ArgumentTypeError(f"not a token count: {text!r}")
    return int(round(v))


def factor_arg(text: str) -> float:
    lo, hi = FACTOR_RANGE
    try:
        v = float(text)
    except ValueError:
        raise argparse.ArgumentTypeError(f"not a number: {text!r} (try 1.3)") from None
    if not (math.isfinite(v) and lo <= v <= hi):
        raise argparse.ArgumentTypeError(f"must be from {lo:g} to {hi:g}, got {text!r}")
    return v


def _fill(args, *names) -> list:
    assumed = []
    for name in names:
        if getattr(args, name, None) is None:
            setattr(args, name, GUESS[name])
            assumed.append(f"--{name.replace('_', '-')} {GUESS[name]:g}")
    return assumed


def _sizes(**named) -> None:
    for name, v in named.items():
        low = 1 if name == "steps" else 0
        if v is None or not math.isfinite(v) or v < low:
            raise ValueError(f"--{name.replace('_', '-')} must be {low} or more, got {v}")
        if name in ("steps", "later") and v > MAX_STEPS:
            raise ValueError(f"--{name} above {MAX_STEPS:,} is not a plan this tool prices")


def spans_text(spans, limit) -> str:
    """'It pays at 3 to 5 steps and from 24 steps on.' for the runs _track found."""
    if not spans:
        return f"It never pays within {limit:,} steps at these sizes."
    parts = []
    for lo, hi in spans:
        if hi >= limit:
            parts.append(f"from {lo:,} step{'s' if lo > 1 else ''} on")
        elif lo == hi:
            parts.append(f"at exactly {lo:,} step{'s' if lo > 1 else ''}")
        else:
            parts.append(f"at {lo:,} to {hi:,} steps")
    return "It pays " + " and ".join(parts) + "."


def _close(stay, other, spans, what, args, assumed, limit, even="Within 5% either way: decide on quality.") -> int:
    v = verdict(stay, other)
    gap = stay - other
    share = abs(gap) / stay * 100 if stay else 0.0
    if gap >= 0:
        print(f"  VERDICT {v}: {what} saves {usd(gap)}, {share:.0f}% of staying put.")
    else:
        print(f"  VERDICT {v}: {what} costs {usd(-gap)} more, {share:.0f}% above staying put.")
    print("  " + spans_text(spans, limit))
    if v == "BREAK-EVEN":
        print("  " + even)
    if args.plan == "subscription":
        print("  Plan: subscription. The dollars stand in for your share of the usage limit;"
              " read the ratio, not the sum.")
    if assumed:
        print("  Assumed, pass to change: " + ", ".join(assumed) + ".")
    print(f"  Prices: {SOURCE}, table as of {PRICES_AS_OF}. Re-check there before trusting a close call.")
    return 0


def _factor_note(factor, x, y, who, what, size) -> None:
    """Say what --token-factor changed, or warn when the docs do not say the two models count text alike."""
    if factor is not None:
        if factor != 1.0:
            print(f"  Token factor {factor:g}: the same text is {factor:g} times as many tokens on {who}, "
                  f"so its {what} is {size:,} tokens.")
    elif x != y and ({x, y} - set(TABLE) or "claude-haiku-5-5" in (x, y)):
        print(f"  Tokenizer: the docs do not say {x} and {y} count the same text alike.")
        print("  Count a sample on both with count_tokens and pass --token-factor if they differ.")


def cmd_switch(args, table) -> int:
    a, b = resolve(args.from_, table), resolve(args.to, table)
    if a == b:
        raise ValueError("--from and --to name the same model; for a lower effort on one model use `effort`")
    assumed = _fill(args, "per_step_in", "per_step_out")
    if args.away_min is None:
        assumed += _fill(args, "min_per_step")
        args.away_min = args.steps * args.min_per_step
    _sizes(context=args.context, steps=args.steps, per_step_in=args.per_step_in, per_step_out=args.per_step_out,
           away_min=args.away_min)
    pace = args.away_min / args.steps
    factor = 1.0 if args.token_factor is None else args.token_factor
    r = price_switch(table, a, b, args.context, args.per_step_in, args.per_step_out, args.ttl, args.steps, pace,
                     factor)
    print(f"token-usage-guide switch: {a} to {b} for {args.steps:,} steps, then back to {a}")
    print(f"  context {args.context:,} tokens; each step adds {args.per_step_in:,} in and {args.per_step_out:,} out;"
          f" away {args.away_min:g} min; cache lifetime {args.ttl}")
    _factor_note(args.token_factor, a, b, "B", "context", r["b_ctx"])
    print(f"  one warm step at this size: {usd(r['step_a'])} on A, {usd(r['step_b'])} on B")
    print(f"  stay on A:   {usd(r['stay'])}")
    print(f"  steps on B:  {usd(r['on_b'])}, of which the first, writing the whole context on B: {usd(r['b_first'])}")
    why = ("A is still warm and writes only the turns made on B" if r["warm"]
           else "A's cache has expired and it re-writes the whole context")
    print(f"  back on A:   {usd(r['back_extra'])} more than staying would cost ({why})")
    if r["cold"]:
        print(f"  At {pace:g} min a step the {args.ttl} cache expires between steps, so every step starts cold.")
    elif r["expires_at"] is not None:
        print(f"  A's cache expires from step {r['expires_at']:,} at {pace:g} min a step.")
    if r["step_b"] >= r["step_a"]:
        print("  B costs more a step than A: a switch up is a quality decision, not a saving.")
    return _close(r["stay"], r["other"], r["spans"], "the detour", args, assumed, max(args.steps, SEARCH),
                  "Rule of thumb: a short detour costs about what it saves.")


def cmd_clear(args, table) -> int:
    m = resolve(args.model, table)
    assumed = _fill(args, "per_step_in", "per_step_out", "summary", "base")
    _sizes(context=args.context, steps=args.steps, per_step_in=args.per_step_in, per_step_out=args.per_step_out,
           summary=args.summary, base=args.base)
    if args.base + args.summary > args.context:
        raise ValueError("--base plus --summary is larger than --context, so there is nothing to clear")
    r = price_clear(table, m, args.context, args.base, args.summary, args.per_step_in, args.per_step_out, args.ttl,
                    args.steps, args.how)
    verb = args.how
    print(f"token-usage-guide {verb}: carry {args.context:,} tokens on {m} for {args.steps:,} steps, or {verb} to a "
          f"{args.summary:,}-token summary first")
    print(f"  keep going:   {usd(r['stay'])}")
    setup = f", and the compact request itself: {usd(r['setup'])}" if verb == "compact" else ""
    print(f"  after {verb}: {usd(r['other'])}, of which the first step writes the summary: "
          f"{usd(r['fresh_first'])}{setup}")
    print("  Not priced: work that needs what the summary dropped, which costs more than this says.")
    return _close(r["stay"], r["other"], r["spans"], f"the {verb}", args, assumed, max(args.steps, SEARCH))


def cmd_subagent(args, table) -> int:
    main_m, sub_m = resolve(args.main, table), resolve(args.sub, table)
    assumed = _fill(args, "per_step_in", "per_step_out", "brief", "result", "later")
    _sizes(context=args.context, steps=args.steps, per_step_in=args.per_step_in, per_step_out=args.per_step_out,
           brief=args.brief, result=args.result, later=args.later)
    r = price_subagent(table, main_m, sub_m, args.context, args.brief, args.result, args.per_step_in,
                       args.per_step_out, args.ttl, args.steps, args.later,
                       1.0 if args.token_factor is None else args.token_factor)
    print(f"token-usage-guide subagent: {args.steps:,} steps on a {sub_m} subagent, or inline on {main_m}")
    print(f"  main context {args.context:,} tokens; the subagent starts from {args.brief:,} and hands back "
          f"{args.result:,}")
    _factor_note(args.token_factor, main_m, sub_m, "the subagent", "start", r["sub_start"])
    print(f"  inline:    {usd(r['inline'])}")
    print(f"  subagent:  {usd(r['on_sub'])}, of which its first step, writing its whole start: {usd(r['sub_first'])}")
    print(f"  hand-off:  {usd(r['handback'])} for the main model to read its context once and write the result")
    if args.later:
        print(f"  later:     inline leaves {r['carried']:+,} tokens more than the result in the main context: "
              f"{usd(r['tail'])} over {args.later:,} later steps")
    print("  The subagent shares no cache and no context with the main model; the brief must carry what it needs.")
    return _close(r["stay"], r["other"], r["spans"], "the subagent", args, assumed, max(args.steps, SEARCH),
                  "Rule of thumb: a short detour costs about what it saves.")


def cmd_effort(args, table) -> int:
    m = resolve(args.model, table)
    assumed = _fill(args, "per_step_in", "base")
    _sizes(context=args.context, steps=args.steps, per_step_in=args.per_step_in, out_now=args.out_now,
           out_lower=args.out_lower, base=args.base)
    if args.base > args.context:
        raise ValueError("--base is larger than --context")
    r = price_effort(table, m, args.context, args.base, args.per_step_in, args.out_now, args.out_lower, args.ttl,
                     args.steps, args.change)
    print(f"token-usage-guide effort: {args.steps:,} steps on {m} at {args.out_now:,} output tokens a step, or "
          f"{args.out_lower:,} at the other effort")
    if args.change == "top-level":
        print(f"  a top-level change loses the messages cache once: {usd(r['rewrite'])}")
    else:
        print("  a per-message change keeps the cache where the model accepts it, and returns a 400 where it does not")
    print(f"  keep the effort:  {usd(r['stay'])}")
    print(f"  change it:        {usd(r['other'])}")
    print("  Not priced: what a lower effort does to the quality of the work.")
    return _close(r["stay"], r["other"], r["spans"], "the change", args, assumed, max(args.steps, SEARCH))


def cmd_prices(args, table) -> int:
    print(f"{'model':<20}{'in':>8}{'out':>8}{'read':>9}  note")
    for name, tiers in table.items():
        for cap, tin, tout, tread in tiers:
            read = tin * READ_DEFAULT if tread is None else tread
            src = ("set by --price" if tiers != TABLE.get(name)
                   else "stated" if tread is not None else "0.1x input")
            tier = "" if len(tiers) == 1 else f"; prompt up to {cap:,}" if cap else "; larger prompts"
            print(f"{name:<20}{tin:>8.2f}{tout:>8.2f}{read:>9.3f}  {src}{tier}")
    print("All prices are $ per million tokens. Cache writes cost 1.25x input at the 5m lifetime and 2x at 1h;"
          " a read refreshes the timer for free.")
    print(f"Caching pays from {cache_breakeven('5m')} requests at 5m and {cache_breakeven('1h')} at 1h (0.1x reads)."
          " Caches are per model, so a switch starts cold.")
    print(f"Source: {SOURCE}, table as of {PRICES_AS_OF}.")
    return 0


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="token_usage_guide.py", description="Price a model switch, a clear or "
                                 "compact, a subagent or a lower effort against staying put.")
    ap.add_argument("--selftest", action="store_true", help="run the built-in checks and print PASS or FAIL")
    pricing = argparse.ArgumentParser(add_help=False)
    pricing.add_argument("--price", action="append", default=[], metavar="MODEL=IN,OUT[,READ]",
                         help="set or add a model's prices in $ per million tokens (repeatable)")
    sizes = argparse.ArgumentParser(add_help=False)
    sizes.add_argument("--context", type=tokens, required=True,
                       help="tokens the model reads each request now: the total /context shows (120k is fine)")
    sizes.add_argument("--steps", type=int, required=True, help="how many steps (requests) the plan lasts")
    sizes.add_argument("--per-step-in", type=tokens,
                       help=f"input each step adds: your message and tool results (default {GUESS['per_step_in']}, a guess)")
    sizes.add_argument("--per-step-out", type=tokens,
                       help=f"output each step makes, thinking included (default {GUESS['per_step_out']}, a guess)")
    sizes.add_argument("--ttl", choices=["5m", "1h"], default="1h",
                       help="cache lifetime: 1h (default, what this PC's Claude Code session reported) or 5m (the API default)")
    sizes.add_argument("--plan", choices=["api", "subscription"], default="api",
                       help="subscription prints the dollars as a stand-in for usage-limit share")
    both = [pricing, sizes]
    sub = ap.add_subparsers(dest="cmd", metavar="COMMAND")
    p = sub.add_parser("switch", parents=both, help="go from model A to B for some steps, then back")
    p.add_argument("--from", dest="from_", required=True, metavar="A")
    p.add_argument("--to", required=True, metavar="B")
    p.add_argument("--away-min", type=float, help="minutes away from A (default: steps times --min-per-step)")
    p.add_argument("--min-per-step", type=float, help=f"minutes a step takes (default {GUESS['min_per_step']:g}, a guess)")
    p.add_argument("--token-factor", type=factor_arg, metavar="F",
                   help="B's token count for text that is 1 token on A (default 1: the same tokenizer)")
    p.set_defaults(func=cmd_switch)
    p = sub.add_parser("clear", parents=both, help="keep a long context, or /clear or /compact to a summary")
    p.add_argument("--model", required=True)
    p.add_argument("--summary", type=tokens, help=f"tokens you restart with (default {GUESS['summary']}, a guess)")
    p.add_argument("--base", type=tokens, help="system prompt and tools tokens, which stay cached (default 0)")
    p.add_argument("--how", choices=["clear", "compact"], default="clear",
                   help="compact also pays for the request that writes the summary")
    p.set_defaults(func=cmd_clear)
    p = sub.add_parser("subagent", parents=both, help="do the steps inline, or in a subagent on another model")
    p.add_argument("--main", required=True)
    p.add_argument("--sub", required=True)
    p.add_argument("--brief", type=tokens,
                   help=f"tokens the subagent starts from: its system prompt, tools and your brief (default {GUESS['brief']}, a guess)")
    p.add_argument("--result", type=tokens, help=f"tokens it hands back (default {GUESS['result']}, a guess)")
    p.add_argument("--later", type=int, help="main steps after it that carry the inline turns (default 0)")
    p.add_argument("--token-factor", type=factor_arg, metavar="F",
                   help="the subagent's token count for text that is 1 token on the main model (default 1)")
    p.set_defaults(func=cmd_subagent)
    p = sub.add_parser("effort", parents=both, help="keep the effort level, or change it on the same model")
    p.add_argument("--model", required=True)
    p.add_argument("--out-now", type=tokens, required=True, help="output a step makes now, thinking included")
    p.add_argument("--out-lower", type=tokens, required=True, help="output a step makes at the other effort")
    p.add_argument("--change", choices=["top-level", "per-message"], default="top-level",
                   help="top-level (default, the safe guess) loses the messages cache once; per-message keeps it")
    p.add_argument("--base", type=tokens, help="system prompt and tools tokens a top-level change keeps (default 0)")
    p.set_defaults(func=cmd_effort)
    p = sub.add_parser("prices", parents=[pricing], help="print the price table and cache rules")
    p.set_defaults(func=cmd_prices)
    return ap


def main(argv=None) -> int:
    ap = build_parser()
    try:
        args = ap.parse_args(sys.argv[1:] if argv is None else list(argv))
    except SystemExit as e:
        return e.code if isinstance(e.code, int) else 2
    if args.selftest:
        return 0 if _selftest() else 1
    if not args.cmd:
        ap.print_help()
        return 0
    table = {k: list(v) for k, v in TABLE.items()}
    try:
        for spec in args.price:
            add_price(spec, table)
        return args.func(args, table)
    except ValueError as e:
        print(f"token-usage-guide: {e}", file=sys.stderr)
        return 2


def _run(argv) -> tuple:
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = main(argv)
    return code, out.getvalue(), err.getvalue()


def _selftest() -> bool:
    t = {k: list(v) for k, v in TABLE.items()}
    add_price("x=10,50,1", t)   # round prices so every case below can be checked by hand
    add_price("y=1,5,0.1", t)
    x, y, h = resolve("x", t), resolve("y", t), resolve("haiku", t)

    def near(p, q):
        return abs(p - q) < 1e-9

    ok = {}
    ok["cache break-even matches the docs: 2 requests at 5m (1.35x vs 2x), 3 at 1h (2.2x vs 3x)"] = (
        cache_breakeven("5m") == 2 and cache_breakeven("1h") == 3)
    ok["Haiku 5.5 tier: a 100,000-token prompt bills $0.10/MTok, 100,001 tokens bill $0.50/MTok"] = (
        near(request_cost(t, h, 0, 100_000, 0, "5m"), 100_000 * 0.10 * 1.25 / 1e6)
        and near(request_cost(t, h, 0, 100_001, 0, "5m"), 100_001 * 0.50 * 1.25 / 1e6))
    w = price_switch(t, x, y, 100_000, 0, 0, "1h", 10, 1.0)
    ok["switch, A still warm: $1.00 vs $0.29, nothing extra coming back, pays from step 3 (by hand)"] = (
        near(w["stay"], 1.00) and near(w["other"], 0.29) and near(w["back_extra"], 0.0)
        and w["spans"] == [[3, SEARCH]] and verdict(w["stay"], w["other"]) == "WORTH IT")
    c = price_switch(t, x, y, 100_000, 0, 0, "5m", 10, 4.0)
    ok["switch, A expired: coming back costs $1.15 more, $1.365 vs $1.00 is WASTEFUL, pays from step 15"] = (
        near(c["back_extra"], 1.15) and near(c["other"], 1.365) and c["spans"] == [[15, SEARCH]]
        and verdict(c["stay"], c["other"]) == "WASTEFUL")
    g = price_switch(t, x, y, 100_000, 0, 0, "1h", 10, 10.0)
    z = price_switch(t, x, y, 100_000, 0, 0, "5m", 2, 6.0)
    ok["switch pays at 3 to 5 steps, stops when A expires at 6, pays again from 24; all-cold steps $2.50 vs $0.25"] = (
        g["spans"] == [[3, 5], [24, SEARCH]]
        and spans_text(g["spans"], SEARCH).startswith("It pays at 3 to 5 steps and from 24")
        and z["cold"] and near(z["stay"], 2.50) and near(z["other"], 0.25))
    cl = price_clear(t, x, 100_000, 0, 10_000, 0, 0, "1h", 10, "clear")
    cp = price_clear(t, x, 100_000, 0, 10_000, 0, 0, "1h", 10, "compact")
    ok["clear: $0.29 vs $1.00 from step 3; compact: $0.89 from step 9 (by hand)"] = (
        near(cl["stay"], 1.00) and near(cl["other"], 0.29) and cl["spans"] == [[3, SEARCH]]
        and near(cp["other"], 0.89) and cp["spans"] == [[9, SEARCH]])
    sa = price_subagent(t, x, y, 100_000, 10_000, 1_000, 0, 0, "1h", 10, 0)
    ok["subagent: $1.00 inline vs $0.029 on the subagent plus a $0.12 hand-off (by hand)"] = (
        near(sa["stay"], 1.00) and near(sa["on_sub"], 0.029) and near(sa["handback"], 0.12))
    f1 = price_switch(t, x, h, 80_000, 0, 0, "1h", 1, 1.0)
    f13 = price_switch(t, x, h, 80_000, 0, 0, "1h", 1, 1.0, 1.3)
    fb = price_switch(t, x, y, 80_000, 1_000, 0, "1h", 10, 1.0, 1.3)
    sf = price_subagent(t, x, y, 100_000, 10_000, 1_000, 0, 0, "1h", 10, 0, 2.0)
    ok["token factor: 80k at 1.3 is 104k on Haiku and crosses its tier ($0.104 vs $0.016 to write); staying and "
       "the trip back keep A's tokens ($0.19); a factor-2 subagent starts from 20k ($0.058) (by hand)"] = (
        f13["b_ctx"] == 104_000 and near(f13["b_first"], 0.104) and near(f1["b_first"], 0.016)
        and near(f13["stay"], f1["stay"]) and near(fb["back_extra"], 0.19)
        and sf["sub_start"] == 20_000 and near(sf["on_sub"], 0.058) and near(sf["handback"], 0.12))
    top = price_effort(t, x, 100_000, 0, 0, 2000, 500, "1h", 10, "top-level")
    per = price_effort(t, x, 100_000, 0, 0, 2000, 500, "1h", 10, "per-message")
    ok["effort: a top-level change costs one re-write of the context, $1.90 (by hand)"] = (
        near(top["other"] - per["other"], 1.90) and verdict(per["stay"], per["other"]) == "WORTH IT")
    planted = [_run(a) for a in (
        ["switch", "--context", "-5", "--from", "opus", "--to", "haiku", "--steps", "3"],
        ["switch", "--context", "1000", "--from", "gpt-9", "--to", "haiku", "--steps", "3"],
        ["prices", "--price", "opus=abc"],
        ["switch", "--context", "1000", "--from", "opus", "--to", "opus", "--steps", "3"],
        ["clear", "--context", "lots", "--model", "opus", "--steps", "3"],
        ["clear", "--context", "1000", "--model", "opus", "--steps", "0"],
        ["switch", "--context", "1k", "--from", "opus", "--to", "haiku", "--steps", "3", "--token-factor", "0"],
        ["subagent", "--context", "1k", "--main", "opus", "--sub", "haiku", "--steps", "3", "--token-factor", "nan"])]
    ok["planted bad inputs exit 2: negative context, unknown model, bad --price, A equals B, a word, zero steps, "
       "a token factor of 0 or nan"] = (
        all(code == 2 for code, _, _ in planted) and "--price" in planted[1][2])
    code, out, _ = _run(["switch", "--context", "120k", "--from", "opus", "--to", "haiku", "--steps", "20",
                         "--plan", "subscription"])
    ok["a real run reads 120k, prints a verdict, the subscription note and the price date"] = (
        code == 0 and "context 120,000 tokens" in out and "VERDICT" in out and "usage limit" in out
        and PRICES_AS_OF in out)
    code, out, _ = _run(["switch", "--context", "120k", "--from", "haiku", "--to", "opus", "--steps", "5"])
    ok["a switch up never pays and says it is a quality decision"] = (
        code == 0 and "quality decision" in out and "never pays" in out)
    runs = [_run(["switch", "--context", "80k", "--from", "opus", "--to", "haiku", "--steps", "5"] + extra)
            for extra in (["--token-factor", "1.3"], [], ["--token-factor", "1"])]
    code, out, _ = _run(["subagent", "--context", "150k", "--main", "opus", "--sub", "haiku", "--steps", "15",
                         "--token-factor", "1.3"])
    ok["a real 1.3 run prints B's 104,000 tokens and the subagent's 19,500; with no factor it says count_tokens"] = (
        code == 0 and all(r[0] == 0 for r in runs) and "104,000 tokens" in runs[0][1] and "19,500 tokens" in out
        and "count_tokens" in runs[1][1] and "Token factor" not in runs[2][1]
        and not any("count_tokens" in s for s in (runs[0][1], runs[2][1], out)))
    code, out, _ = _run(["prices"])
    ok["prices lists every model in the table"] = code == 0 and all(m in out for m in TABLE)
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    print(f"{'PASS' if all(ok.values()) else 'FAIL'} ({sum(ok.values())}/{len(ok)})")
    return all(ok.values())


if __name__ == "__main__":
    sys.exit(main())
