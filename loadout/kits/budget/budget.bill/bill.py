"""The bill of one finished session, read from its transcript: tokens by kind, turn by turn, and what hooks added.

    python bill.py <transcript.jsonl> [--turns] [--usd-in X --usd-out Y]

Prints: the four kinds of token summed over every request (cache read, cache written for 1 hour and for 5
minutes, input, output), the same for helpers (sidechain requests, and the transcripts in the subagents/ folder
beside this one), what the session's running total holds beyond every request line (a /compact's own model call),
the cost in units of the input price (a cache read 0.1, a 5-minute write 1.25, a 1-hour write 2: Anthropic's
prompt-caching page), the turn where the context grew most, every turn where the cache broke (a request that read
less than half of what the one before it held), and the bytes each hook put into the session. Dollars only when
both prices are given, per million tokens: no price is built in. Reads a session transcript and a stream-json one
(`claude -p --output-format stream-json`). Standard library only.
"""

import json
import sys
from pathlib import Path

KINDS = ("read", "write_1h", "write_5m", "input", "output")
UNITS = {"read": 0.1, "write_1h": 2.0, "write_5m": 1.25, "input": 1.0}


def tally(used: dict) -> dict:
    """The five kinds from an API usage block, or from a running total's camelCase one (cost-state, result)."""
    def get(*names: str) -> int:
        return int(next((used[name] for name in names if used.get(name)), 0))
    wrote = get("cache_creation_input_tokens", "cacheCreationInputTokens")
    five = int((used.get("cache_creation") or {}).get("ephemeral_5m_input_tokens") or 0) or get(
        "cacheCreationEphemeral5mInputTokens")
    return {"read": get("cache_read_input_tokens", "cacheReadInputTokens"), "write_1h": wrote - five, "write_5m": five,
            "input": get("input_tokens", "inputTokens"), "output": get("output_tokens", "outputTokens")}


def add(rows: list[dict]) -> dict:
    return {kind: sum(row[kind] for row in rows) for kind in KINDS}


def read(path: Path, nested: bool = False) -> dict:
    """Every request once (a message id repeats, one line a content block), in order, with the largest output count
    seen for it (a stream-json line carries the count at the message's start, its message_delta the final one);
    hooks by event and command; and the last running total, which counts a /compact's call no other line holds."""
    requests, late, hooks, current, state, compactions = {}, {}, {}, None, None, 0
    for line in Path(path).read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            event = json.loads(line)
        except ValueError:
            continue
        note = event.get("attachment") or {}
        if str(note.get("type", "")).startswith("hook_") and "error" not in note["type"]:
            said = note.get("content") or note.get("stdout") or ""
            said = "\n".join(said) if isinstance(said, list) else str(said)
            key = (note.get("hookName", "?"), note.get("command", ""), said.split(":")[0][:30].strip())
            count, size = hooks.get(key, (0, 0))
            hooks[key] = (count + 1, size + len(said.encode("utf-8")))
        compactions += event.get("subtype") == "compact_boundary"
        if isinstance(event.get("modelUsage"), dict):
            state = add([tally(model) for model in event["modelUsage"].values()])
        streamed = event.get("event") if event.get("type") == "stream_event" else {}
        current = (streamed.get("message") or {}).get("id", current)
        if streamed.get("type") == "message_delta":
            late[current] = max(late.get(current, 0), tally(streamed.get("usage") or {})["output"])
        message = event.get("message") or {}
        if event.get("type") != "assistant" or not message.get("usage"):
            continue
        turn = tally(message["usage"])
        late[message.get("id")] = max(late.get(message.get("id"), 0), turn["output"])
        requests.setdefault(message.get("id"), (turn, event.get("isSidechain")))
    for ident, (turn, _) in requests.items():
        turn["output"] = max(turn["output"], late.get(ident, 0))
    turns = [turn for turn, side in requests.values() if not side]
    # The glob reaches every depth, so a helper read here does not look for helpers of its own: counted once.
    subs = [] if nested else [read(sub, True) for sub in sorted(Path(path).with_suffix("").glob("subagents/**/agent-*.jsonl"))]
    helpers = add([turn for turn, side in requests.values() if side] + [sub["helpers"] for sub in subs] +
                  [turn for sub in subs for turn in sub["turns"]])
    counted = add(turns + [helpers])
    return {"turns": turns, "sides": [turn for turn, side in requests.values() if side], "helpers": helpers, "hooks": hooks, "subagents": len(subs), "compactions": compactions,
            "unseen": state and {kind: state[kind] - counted[kind] for kind in KINDS}}


def held(turn: dict) -> int:
    return turn["read"] + turn["write_1h"] + turn["write_5m"] + turn["input"]


def units(total: dict, out_ratio: float = 0.0) -> float:
    return sum(total[kind] * rate for kind, rate in UNITS.items()) + total["output"] * out_ratio


def report(bill: dict, usd_in: float = 0.0, usd_out: float = 0.0, every: bool = False) -> list[str]:
    turns, unseen = bill["turns"], bill.get("unseen")
    total = add(turns)
    lines = [f"requests {len(turns)}: " + ", ".join(f"{kind} {total[kind]:,}" for kind in KINDS),
             f"helpers ({bill.get('subagents', 0)} transcripts in subagents/ and sidechain lines): " +
             ", ".join(f"{kind} {bill['helpers'][kind]:,}" for kind in KINDS)]
    if unseen and any(unseen.values()):
        what = "a /compact's own call" if bill.get("compactions") else "no compaction seen: some other model call"
        lines.append(f"in no request line ({bill.get('compactions', 0)} compactions; {what}), from the "
                     "session's running total: " + ", ".join(f"{kind} {unseen[kind]:,}" for kind in KINDS))
    elif bill.get("compactions"):
        lines.append(f"{bill['compactions']} compactions: their own call is not counted (no running total in this file)")
    lines.append(f"input side in units of the input price: {units(total):,.0f} (a token read from cache 0.1, written 1.25 or 2)")
    if usd_in and usd_out:
        both = add([total, bill["helpers"]] + [unseen] * bool(unseen))
        dollars = (units(both) * usd_in + both["output"] * usd_out) / 1e6
        lines.append(f"at the prices given (helpers priced as the lead, which is wrong when they run another model): ${dollars:.4f}")
    else:
        lines.append("dollars: not computed (give --usd-in and --usd-out, per million tokens)")
    grew = [(held(turn) - held(turns[i]), i + 2) for i, turn in enumerate(turns[1:])]
    if grew:
        most, at = max(grew)
        lines.append(f"largest growth: request {at} held {most:,} tokens more than the one before it")
    broke = [i + 2 for i, turn in enumerate(turns[1:]) if turn["read"] < held(turns[i]) / 2]
    lines.append("cache broke at request: " + (", ".join(map(str, broke)) or "never"))
    for (name, command, starts), (count, size) in sorted(bill["hooks"].items(), key=lambda item: -item[1][1]):
        lines.append(f"hook {name} {command} '{starts}': {count} times, {size:,} bytes into the session")
    if every:
        lines += [f"  {i + 1}: " + " ".join(f"{kind} {turn[kind]}" for kind in KINDS) for i, turn in enumerate(turns)]
    return lines


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("transcript", type=Path)
    ap.add_argument("--turns", action="store_true", help="also one line a request")
    ap.add_argument("--usd-in", type=float, default=0.0)
    ap.add_argument("--usd-out", type=float, default=0.0)
    a = ap.parse_args()
    if not a.transcript.is_file():
        sys.exit(f"REFUSED: no transcript at {a.transcript}")
    print("\n".join(report(read(a.transcript), a.usd_in, a.usd_out, a.turns)))
