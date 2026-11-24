"""The price meter: what the next turn costs, from the transcript's own token counts.

    UserPromptSubmit and Stop hook:  python -S -B .claude/hooks/budget_meter.py

Every turn re-reads the whole conversation, so a long one is paid for again at each prompt. The hook takes the
latest main-thread request in the transcript (input + cache-read + cache-creation tokens: the context as it was
sent) and writes .claude/state/price.json: {context_tokens, next_turn_usd_at_read_price, turn}. That price is the
least the next turn can cost: all of the context read from a warm cache, nothing for new input or output. At
UserPromptSubmit, and only once the context has passed GHM_PRICE_THRESHOLD tokens (150000 when unset), it prints
one line into context. A model with no price below gets the status word "unknown-model", never a guessed number.
A transcript that is missing or cannot be read prints nothing and writes nothing. Standard library only.
"""

import json
import os
import sys
from pathlib import Path

# USD per million cache-read tokens. LIST PRICES, copied 2026-11-24: check them against the pricing page
# (https://platform.claude.com/docs/en/about-claude/pricing) before trusting a dollar figure. Longest prefix wins.
READ_PRICE = {"claude-fable-5-2": 0.20, "claude-mythos-5-2": 0.20, "claude-fable-5-1": 0.25, "claude-mythos-5-1": 0.25,
              "claude-fable-5": 1.00, "claude-mythos-5": 1.00, "claude-opus-5-5": 0.20, "claude-sonnet-5-5": 0.10}
UNKNOWN, DEFAULT = "unknown-model", 150000
PARTS = ("input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens")


def measure(path: str | None) -> dict | None:
    """The context size of the latest main-thread request, its price as a cache read, and the turn number."""
    try:
        lines = Path(path).read_text(encoding="utf-8", errors="replace").splitlines() if path else []
    except OSError:
        return None
    tokens, model, turn = None, "", 0
    for line in lines:
        try:
            event = json.loads(line)
            message = event.get("message") or {}
            if event.get("isSidechain"):
                continue
            if event.get("type") == "user" and "tool_result" not in json.dumps(message.get("content"))[:200]:
                turn += 1
            usage = message.get("usage") if event.get("type") == "assistant" else None
            if usage:
                tokens, model = sum(int(usage.get(part) or 0) for part in PARTS), str(message.get("model") or "")
        except (ValueError, TypeError, AttributeError):
            continue
    if not tokens:
        return None
    known = max((name for name in READ_PRICE if model.startswith(name)), key=len, default=None)
    price = round(tokens * READ_PRICE[known] / 1e6, 4) if known else UNKNOWN
    return {"context_tokens": tokens, "next_turn_usd_at_read_price": price, "turn": turn}


def reply(told: dict, threshold: int = DEFAULT) -> str:
    """Write price.json; return the line for the context, or "" when there is nothing to say."""
    found = measure(told.get("transcript_path"))
    if found is None:
        return ""
    state = Path(os.environ.get("CLAUDE_PROJECT_DIR") or told.get("cwd") or ".") / ".claude" / "state"
    state.mkdir(parents=True, exist_ok=True)
    (state / "price.json").write_text(json.dumps(found) + "\n", encoding="utf-8")
    if told.get("hook_event_name") != "UserPromptSubmit" or found["context_tokens"] <= threshold:
        return ""
    cost = found["next_turn_usd_at_read_price"]
    price = f"at least ${cost:.2f} (list price, all of it read from a warm cache)" if cost != UNKNOWN else f"a price not known ({UNKNOWN})"
    return (f"budget.meter: this conversation is {found['context_tokens']:,} tokens; every further turn re-reads it, "
            f"{price}, and many times that after a pause lets the cache go cold. The cheaper road: write a "
            f"handoff of what is done and what is next, /clear, and go on from the handoff.")


if __name__ == "__main__":
    try:
        line = reply(json.loads(sys.stdin.read() or "{}"), int(os.environ.get("GHM_PRICE_THRESHOLD") or DEFAULT))
        if line:
            print(line)
    except Exception:                                        # a meter that cannot read is no reason to stop a session
        pass
    sys.exit(0)
