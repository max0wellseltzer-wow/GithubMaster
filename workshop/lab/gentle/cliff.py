"""cliff: what the pace of a session costs at Anthropic's published prices. Arithmetic on the price list.

A session of 30 steps starts with 20,000 tokens of context and adds 2,000 a step. Every step sends the whole
context again. A cached part is read at 0.1x the input price for as long as the cache lives; the cache lives 5
minutes (written at 1.25x) or 1 hour (written at 2x) and each read renews it. A step that comes after the cache
died writes the whole context again. Read from platform.claude.com/docs/en/about-claude/pricing on 2026-12-10;
the multipliers are the arguments below, so change them when the list changes.
What is counted: input-price tokens for the whole session."""
from __future__ import annotations

KIND = "price model of a session"
DIAL = "spacing"
BET = ("A slow pace inside the cache window costs exactly the same as a fast one. One step past the window costs "
       "several times more. A batch (half price, answers within a day) is cheaper than no cache and dearer than a "
       "warm cache.")
MEANS = ("Inside the cache window the pace of the steps is free; a silence longer than the window is paid for "
         "with the whole context. This is arithmetic on the price list for a session alone on its opening. In "
         "the live run (the pause model) the opening shared with other sessions stayed cached past the silence "
         "and only the session's own tail, about 30% of the context, was written again.")

READ, WRITE_5M, WRITE_1H, BATCH, OUTPUT = 0.1, 1.25, 2.0, 0.5, 5.0
STEPS, START, GROWS, SAYS = 30, 20_000, 2_000, 500


def session(gap: float, lives: float | None, write: float = 1.0) -> float:
    """Cost of the session with `gap` seconds between steps and a cache that lives `lives` seconds (None: no cache)."""
    cost = 0.0
    for step in range(STEPS):
        before = START + (step - 1) * GROWS          # what the step before this one sent, and so cached
        if lives is None:
            cost += START + step * GROWS
        elif step and gap < lives:
            cost += before * READ + GROWS * write
        else:
            cost += (START + step * GROWS) * write
        cost += SAYS * OUTPUT
    return cost


def model(quick: bool = False) -> dict:
    fast = session(10, 300, WRITE_5M)
    rows = [("no cache, any pace", session(10, None)),
            ("5-minute cache, a step every 10 s", fast),
            ("5-minute cache, a step every 4 min", session(240, 300, WRITE_5M)),
            ("5-minute cache, a step every 6 min", session(360, 300, WRITE_5M)),
            ("1-hour cache, a step every 10 s", session(10, 3600, WRITE_1H)),
            ("1-hour cache, a step every 30 min", session(1800, 3600, WRITE_1H)),
            ("1-hour cache, a step every 2 h", session(7200, 3600, WRITE_1H)),
            ("as a batch, no cache, answers within a day (only if no step needs the answer of the one before)",
             session(10, None) * BATCH)]
    past = session(360, 300, WRITE_5M)
    return {"urgent": fast, "gentle": past, "unit": "input-price tokens, 30 steps (a step every 10 s against every 6 min)",
            "price": "the cache dies between steps, so every step writes the whole context again",
            "edge": f"inside the window the pace is free: a step every 4 min costs {session(240, 300, WRITE_5M):,.0f}, the same as every 10 s",
            "rows": [(name, f"{cost:,.0f}") for name, cost in rows]}
