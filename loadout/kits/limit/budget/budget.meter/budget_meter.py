"""The price meter: what the next turn costs, from the transcript's own token counts.

    UserPromptSubmit and Stop hook:  python -S -B .claude/hooks/budget_meter.py

Every turn re-reads the whole conversation, so a long one is paid for again at each prompt. The hook reads the last
400,000 bytes of the transcript, takes the latest main-thread request in them (input, cache-read and cache-creation
tokens, and the answer it wrote: the context the next request sends) and writes .claude/state/price.json:
{context_tokens, next_turn_usd_at_read_price, next_turn_usd_cold, write_lifetime, turn}. The first price is the warm
one: the next turn with the cache holding, the context read back and the answer written to the cache. The second is
the cold one: the next turn after the cache has gone (a pause past its lifetime), all of the context written again.
write_lifetime is 5m or 1h, the cache write the session last made in that read (a request that wrote as much of each
is 1h); with none there it is priced at 1h, the dearer, and says "1h (no write seen)". "turn" counts the user messages in that read that are neither tool
results nor meta events. At UserPromptSubmit, and only once the context has passed GHM_PRICE_THRESHOLD tokens
(150000 when unset or not a whole number), it prints one line into context: once a session, and again each time the
context has grown by another STEP (50,000) tokens; after a compaction the count starts anew. What it last said is
kept by session in .claude/state/price-told.json.
The same JSON is also written to .claude/layers/price.json: the price layer, the one file of the layer contract
(ticket 19, "Waiting on Max"; the layer reader is settings_merge.layer). Only this piece writes it. The state file
stays, so a reader of .claude/state/price.json keeps working.

Quality floor (Max, 2026-11-28; it replaces the 5% floor the card first wrote, which was not met): the published
warm price is never more than 10% above the input side the next request is billed. The input side is that request's
input, cache-read and cache-written tokens priced at the same list prices. `--check <transcript>` runs the floor over
a whole transcript: for each pair of consecutive main-thread requests it prices the warm price the first one
publishes against what the second one bills, and counts the next requests that break the floor. It reads and
writes nothing, and says how many pairs it could not price (a model not listed, or a /compact between them).
Prices are the list prices in prices.json beside this file (budget.bill's table, copied here by the installer; a
checkout reads it from budget.bill). A model id it does not list (exactly, or with a date after it) gets "unknown-model"
for both prices, never a guessed number. Where no price can be given the file holds a "fault" saying why: no request in
the last 400 KB, a transcript that cannot be read, a model not listed. Standard library only.
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
UNKNOWN, DEFAULT, TAIL = "unknown-model", 150000, 400_000     # TAIL: bytes read from the transcript's end
STEP = 50_000             # tokens the context grows by before the line is said again
PARTS = ("input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens")


def limit(text: str | None) -> int:
    """GHM_PRICE_THRESHOLD as a number: the default when it is unset, not a whole number, or under 1."""
    try:
        number = int(text or DEFAULT) if isinstance(text, (str, type(None))) else 0
    except ValueError:
        return DEFAULT
    return number if number >= 1 else DEFAULT


def table() -> dict:
    """prices.json: beside this file when installed; in a checkout, budget.bill's."""
    beside = HERE / "prices.json"
    return json.loads((beside if beside.is_file() else HERE.parent / "budget.bill" / "prices.json").read_text(encoding="utf-8"))


def tail(path: str) -> list[str]:
    """The lines in the transcript's last TAIL bytes; where a longer file's read begins, its first, cut line is left out."""
    with Path(path).open("rb") as handle:
        size = handle.seek(0, os.SEEK_END)
        handle.seek(max(0, size - TAIL))
        text = handle.read().decode("utf-8", "replace")
    if size > TAIL:
        text = text[text.find("\n") + 1:]
    elif text.startswith("﻿"):
        text = text[1:]
    return text.splitlines()


def rate_of(model: str, models: dict, context: int) -> dict | None:
    """The prices.json row for a model id: its name, or the name with a date of eight digits after it. The over tier
    of a row when the context is past that tier's prompt size."""
    name = next((n for n in models if model == n or (model.startswith(n + "-") and len(model) == len(n) + 9
                                                     and model[-8:].isdigit())), None)
    if name is None:
        return None
    rate = models[name]
    over = rate.get("over")
    return over if over and context > over["prompt_tokens"] else rate


def measure(path: str | None, prices: dict) -> dict:
    """The latest main-thread request in the transcript's tail, priced: its context and both prices; or a fault."""
    if not path:
        return {"turn": 0, "fault": "the hook gave no transcript_path"}
    try:
        lines = tail(path)
    except OSError as error:
        return {"turn": 0, "fault": f"the transcript cannot be read: {error}"}
    tokens, model, out, life, turn = None, "", 0, "", 0
    for line in lines:
        try:
            event = json.loads(line)
            if event.get("isSidechain"):
                continue
            kind, message = event.get("type"), event.get("message") or {}
            if kind == "system" and event.get("subtype") == "compact_boundary":
                tokens = None                                # the size before a /compact is no longer the context
            content = message.get("content")
            if kind == "user" and not event.get("isMeta") and not event.get("isCompactSummary") and (
                    isinstance(content, str) or isinstance(content, list) and not any(
                        isinstance(block, dict) and block.get("type") == "tool_result" for block in content)):
                turn += 1
            usage = message.get("usage") if kind == "assistant" else None
            size = sum(int(usage.get(part) or 0) for part in PARTS) if usage else 0
            if size > 0:                                     # an error or interrupt is logged with a usage of zeros
                tokens, model = size, str(message.get("model") or "")
                out = int(usage.get("output_tokens") or 0)
                five = int((usage.get("cache_creation") or {}).get("ephemeral_5m_input_tokens") or 0)
                hour = int(usage.get("cache_creation_input_tokens") or 0) - five
                if five or hour:                             # the lifetime is that of the last request that wrote
                    life = "1h" if hour >= five else "5m"
        except (ValueError, TypeError, AttributeError, ArithmeticError):
            continue
    if not tokens:
        return {"turn": turn, "fault": "no request in the last 400 KB of the transcript (since the last /compact)"}
    life = life or "1h (no write seen)"
    context = tokens + out
    rate = rate_of(model, prices["models"], context)
    if rate is None:
        return {"context_tokens": context, "next_turn_usd_at_read_price": UNKNOWN, "next_turn_usd_cold": UNKNOWN,
                "write_lifetime": life, "turn": turn, "fault": f"no price for model {model!r} in prices.json"}
    write = rate["in"] * prices["write_1h_times_input" if life.startswith("1h") else "write_5m_times_input"]
    return {"context_tokens": context, "next_turn_usd_at_read_price": round((tokens * rate["read"] + out * write) / 1e6, 6),
            "next_turn_usd_cold": round(context * write / 1e6, 6), "write_lifetime": life, "turn": turn}


FLOOR = 1.10          # the warm price may be at most this many times the input side the next request is billed


def requests(path: str) -> list:
    """Every main-thread request in a whole transcript, in order: its tokens by kind, its model and its answer. A
    /compact is marked on the request after it, because the size before it is no longer the context."""
    out, compacted = [], False
    with Path(path).open("rb") as handle:
        text = handle.read().decode("utf-8", "replace")
    for line in text.splitlines():
        try:
            event = json.loads(line)
        except ValueError:
            continue
        if not isinstance(event, dict) or event.get("isSidechain"):
            continue
        if event.get("type") == "system" and event.get("subtype") == "compact_boundary":
            compacted = True
            continue
        usage = (event.get("message") or {}).get("usage") if event.get("type") == "assistant" else None
        if not isinstance(usage, dict) or not any(usage.get(part) for part in PARTS):
            continue
        five = int((usage.get("cache_creation") or {}).get("ephemeral_5m_input_tokens") or 0)
        ident = event["message"].get("id")
        if out and ident and out[-1]["id"] == ident:         # one reply, one line a content block: the last line holds its count
            compacted = out.pop()["after_compact"]
        out.append({"id": ident, "model": str(event["message"].get("model") or ""), "input": int(usage.get("input_tokens") or 0),
                    "read": int(usage.get("cache_read_input_tokens") or 0), "five": five,
                    "hour": int(usage.get("cache_creation_input_tokens") or 0) - five,
                    "out": int(usage.get("output_tokens") or 0), "after_compact": compacted})
        compacted = False
    return out


def check(path: str, prices: dict) -> dict:
    """The quality floor over a transcript: how many next requests have a warm price more than FLOOR times what they
    bill on their input side. Unpriced pairs are counted, not guessed."""
    try:
        seen = requests(path)
    except OSError as error:
        return {"fault": f"the transcript cannot be read: {error}"}
    models, write5, write1 = prices["models"], prices["write_5m_times_input"], prices["write_1h_times_input"]
    pairs, breaks, unpriced, ratios = 0, [], 0, []
    for prev, nxt in zip(seen, seen[1:]):
        if nxt["after_compact"]:
            unpriced += 1
            continue
        tokens = prev["input"] + prev["read"] + prev["five"] + prev["hour"]
        rate_prev = rate_of(prev["model"], models, tokens + prev["out"])
        rate_next = rate_of(nxt["model"], models, nxt["input"] + nxt["read"] + nxt["five"] + nxt["hour"] + nxt["out"])
        if rate_prev is None or rate_next is None:
            unpriced += 1
            continue
        lifetime_5m = prev["five"] > prev["hour"] if (prev["five"] or prev["hour"]) else False
        write = rate_prev["in"] * (write5 if lifetime_5m else write1)
        warm = (tokens * rate_prev["read"] + prev["out"] * write) / 1e6
        billed = (nxt["input"] * rate_next["in"] + nxt["read"] * rate_next["read"] + nxt["five"] * rate_next["in"] * write5
                  + nxt["hour"] * rate_next["in"] * write1) / 1e6
        pairs += 1
        if billed <= 0:
            breaks.append(round(warm, 6))
            continue
        ratios.append(warm / billed)
        if warm > FLOOR * billed:
            breaks.append(round(warm / billed, 3))
    ratios.sort()
    return {"requests": len(seen), "pairs_priced": pairs, "unpriced": unpriced, "floor": FLOOR, "broke": len(breaks),
            "worst_ratio": ratios[-1] if ratios else None,
            "median_ratio": ratios[len(ratios) // 2] if ratios else None}


def again(state: Path, session: str, tokens: int, threshold: int) -> bool:
    """True when this session has not heard the line yet, or not since its context grew by STEP; keeps the size it
    is told at. Under the threshold the size is forgotten, so a compacted session hears it anew. No session: True."""
    if not session:
        return tokens > threshold
    path = state / "price-told.json"
    try:
        heard = json.loads(path.read_text(encoding="utf-8"))
        heard = {str(k): int(v) for k, v in heard.items()}
    except (OSError, ValueError, TypeError, AttributeError):
        heard = {}
    last = heard.pop(session, None)
    speak = tokens > threshold and (last is None or tokens >= last + STEP or tokens < last - STEP)
    now = tokens if speak else last if tokens > threshold else None
    if now != last:
        kept = dict(list(heard.items())[-19:], **({session: now} if now is not None else {}))   # the last twenty sessions
        path.write_text(json.dumps(kept) + "\n", encoding="utf-8")
    return speak


def reply(told: dict, threshold: int = DEFAULT) -> str:
    """Write price.json (the state file and the price layer); return the line for the context, or "" when there is
    nothing to say."""
    try:
        found = measure(told.get("transcript_path"), table())
    except (OSError, ValueError) as error:
        found = {"turn": 0, "fault": f"prices.json cannot be read: {type(error).__name__}: {error}"}
    root = Path(os.environ.get("CLAUDE_PROJECT_DIR") or told.get("cwd") or ".") / ".claude"
    for folder, body in ((root / "state", found), (root / "layers", dict(found, layer="price"))):
        folder.mkdir(parents=True, exist_ok=True)
        if not (folder / ".gitignore").exists():         # its files are never the repo's own work, whoever runs this script
            (folder / ".gitignore").write_text("*\n", encoding="utf-8")
        (folder / "price.json").write_text(json.dumps(body) + "\n", encoding="utf-8")
    if told.get("hook_event_name") != "UserPromptSubmit" or "context_tokens" not in found or not again(
            root / "state", str(told.get("session_id") or ""), found["context_tokens"], threshold):
        return ""
    cost = found["next_turn_usd_at_read_price"]
    price = f"at least ${cost:.2f} (list price, all of it read from a warm cache)" if cost != UNKNOWN else f"a price not known ({UNKNOWN})"
    return (f"budget.meter: this conversation is {found['context_tokens']:,} tokens; every further turn re-reads it, "
            f"{price}, and many times that after a pause lets the cache go cold. The cheaper road, at the next good "
            f"stop: write a handoff of what is done and what is next, and tell the owner to /clear and go on from it.")


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--check":      # the quality floor over one transcript; writes nothing
        print(json.dumps(check(sys.argv[2], table())))
        sys.exit(0)
    try:
        told = json.loads(sys.stdin.buffer.read().decode("utf-8-sig", "replace") or "{}")
        line = reply(told, limit(os.environ.get("GHM_PRICE_THRESHOLD")))
        if line:
            print(line)
    except Exception:                                        # a meter that cannot read is no reason to stop a session
        pass
    sys.exit(0)
