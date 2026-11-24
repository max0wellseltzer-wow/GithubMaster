"""The bill of one finished session, read from its transcript: tokens by kind, turn by turn, and what hooks added.

    python bill.py <transcript.jsonl> [--turns] [--usd-in X --usd-out Y]

Prints: the four kinds of token summed over every request (cache read, cache written for 1 hour and for 5
minutes, input, output), the same for helpers (sidechain requests), the cost in units of the input price
(a cache read 0.1, a 5-minute write 1.25, a 1-hour write 2: Anthropic's prompt-caching page), the turn where the
context grew most, every turn where the cache broke (a request that read less than half of what the one before
it held), and the bytes each hook put into the session. Dollars only when both prices are given, per million
tokens: no price is built in. Standard library only.
"""

import json
import sys
from pathlib import Path

KINDS = ("read", "write_1h", "write_5m", "input", "output")
UNITS = {"read": 0.1, "write_1h": 2.0, "write_5m": 1.25, "input": 1.0}


def read(path: Path) -> dict:
    """Every request once (a message id repeats, one line a content block), in order; hooks by event and command."""
    turns, helpers, hooks, seen = [], dict.fromkeys(KINDS, 0), {}, set()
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
        message = event.get("message") or {}
        used = message.get("usage")
        if event.get("type") != "assistant" or not used or message.get("id") in seen:
            continue
        seen.add(message.get("id"))
        split = used.get("cache_creation") or {}
        wrote = int(used.get("cache_creation_input_tokens") or 0)
        five = int(split.get("ephemeral_5m_input_tokens") or 0)
        turn = {"read": int(used.get("cache_read_input_tokens") or 0), "write_1h": wrote - five, "write_5m": five,
                "input": int(used.get("input_tokens") or 0), "output": int(used.get("output_tokens") or 0)}
        if event.get("isSidechain"):
            for kind in KINDS:
                helpers[kind] += turn[kind]
        else:
            turns.append(turn)
    return {"turns": turns, "helpers": helpers, "hooks": hooks}


def held(turn: dict) -> int:
    return turn["read"] + turn["write_1h"] + turn["write_5m"] + turn["input"]


def units(total: dict, out_ratio: float = 0.0) -> float:
    return sum(total[kind] * rate for kind, rate in UNITS.items()) + total["output"] * out_ratio


def report(bill: dict, usd_in: float = 0.0, usd_out: float = 0.0, every: bool = False) -> list[str]:
    turns = bill["turns"]
    total = {kind: sum(turn[kind] for turn in turns) for kind in KINDS}
    lines = [f"requests {len(turns)}: " + ", ".join(f"{kind} {total[kind]:,}" for kind in KINDS),
             "helpers: " + ", ".join(f"{kind} {bill['helpers'][kind]:,}" for kind in KINDS),
             f"input side in units of the input price: {units(total):,.0f} (a token read from cache 0.1, written 1.25 or 2)"]
    if usd_in and usd_out:
        both = {kind: total[kind] + bill["helpers"][kind] for kind in KINDS}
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
