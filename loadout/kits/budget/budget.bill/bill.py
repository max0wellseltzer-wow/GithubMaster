"""What a finished session cost, by kind of token, and the turns where its prompt cache broke.
Installed by budget.bill as .claude/hooks/bill.py, with prices.json beside it. Standard library only.

    python bill.py <transcript.jsonl> [<transcript.jsonl> ...] [--json] [--prices <file>]

A transcript is the .jsonl Claude Code keeps for a session. Every request the session made is one assistant
line with a `usage` block; a line repeated for one message id is counted once (its largest output count). Each
request is priced by kind: input, output, cache read, cache written for 5 minutes, cache written for 1 hour.
Where a line does not say which lifetime a write had, it is priced as a 5-minute write and counted under
"write lifetime not stated", so the total is then a lower bound for those tokens.

A cache break is a request, after a session's first, that read back under a tenth of the prompt the request
before it held: nearly everything was written again. The usual causes are a compaction, a model switch, a
changed tool list, an edit to a file loaded at start, or a pause longer than the cache's lifetime. The line
names the turn, when it was, how many tokens were written again and what that request cost.

The prices are prices.json's, which says where and when they were read. A model it lacks is not priced: its
tokens are listed, the total is marked incomplete, and the exit code is 1. Nothing is estimated.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
KINDS = ("input", "output", "cache_read", "cache_write_5m", "cache_write_1h")
BREAK_SHARE = 0.10        # a request that reads back less than this share of the prompt before it broke the cache
BREAK_FLOOR = 2000        # ... when that prompt was at least this many tokens: a tiny first exchange breaks nothing


def price_of(prices: dict, model: str) -> dict | None:
    """The longest model name in the table that the transcript's model string starts with (it may carry a date)."""
    names = [name for name in prices["models"] if str(model).startswith(name)]
    return prices["models"][max(names, key=len)] if names else None


def requests(path: Path) -> list[dict]:
    """One dict a request, in order: model, when, and its tokens by kind."""
    return requests_in(Path(path).read_text(encoding="utf-8", errors="replace"))


def requests_in(text: str) -> list[dict]:
    """The same, for transcript text already read (the meter hands it a transcript's tail)."""
    seen: dict = {}
    for line in text.split("\n"):
        if '"usage"' not in line:
            continue
        try:
            event = json.loads(line)
        except ValueError:
            continue
        message = event.get("message") or {}
        used = message.get("usage")
        if event.get("type") != "assistant" or not isinstance(used, dict):
            continue
        made = used.get("cache_creation") or {}
        wrote = int(used.get("cache_creation_input_tokens") or 0)
        stated = "ephemeral_5m_input_tokens" in made or "ephemeral_1h_input_tokens" in made
        hour = int(made.get("ephemeral_1h_input_tokens") or 0)
        one = {"model": message.get("model") or "", "when": event.get("timestamp") or "", "helper": bool(event.get("isSidechain")),
               "input": int(used.get("input_tokens") or 0), "output": int(used.get("output_tokens") or 0),
               "cache_read": int(used.get("cache_read_input_tokens") or 0),
               "cache_write_5m": int(made.get("ephemeral_5m_input_tokens") or 0) if stated else wrote,
               "cache_write_1h": hour if stated else 0, "unstated": 0 if stated else wrote}
        key = message.get("id") or len(seen)
        if key not in seen or one["output"] >= seen[key]["output"]:
            seen[key] = one
    return list(seen.values())


def cost(prices: dict, one: dict) -> dict | None:
    """Dollars by kind for one request, or None when the table has no such model."""
    rate = price_of(prices, one["model"])
    if rate is None:
        return None
    prompt = one["input"] + one["cache_read"] + one["cache_write_5m"] + one["cache_write_1h"]
    over = rate.get("over")
    if over and prompt > over["prompt_tokens"]:
        rate = over
    per = {"input": rate["in"], "output": rate["out"], "cache_read": rate["read"],
           "cache_write_5m": rate["in"] * prices["write_5m_times_input"], "cache_write_1h": rate["in"] * prices["write_1h_times_input"]}
    return {kind: one[kind] * per[kind] / 1e6 for kind in KINDS}


def bill(paths: list, prices: dict) -> dict:
    out = {"requests": 0, "tokens": dict.fromkeys(KINDS, 0), "usd": dict.fromkeys(KINDS, 0.0), "total_usd": 0.0,
           "unpriced": {}, "write_lifetime_not_stated": 0, "helper_requests": 0, "breaks": []}
    for path in paths:
        before = None
        for turn, one in enumerate(requests(path), 1):
            out["requests"] += 1
            out["helper_requests"] += one["helper"]
            out["write_lifetime_not_stated"] += one["unstated"]
            for kind in KINDS:
                out["tokens"][kind] += one[kind]
            spent = cost(prices, one)
            if spent is None:
                out["unpriced"][one["model"]] = out["unpriced"].get(one["model"], 0) + sum(one[kind] for kind in KINDS)
            else:
                for kind in KINDS:
                    out["usd"][kind] += spent[kind]
            wrote = one["cache_write_5m"] + one["cache_write_1h"]
            if not one["helper"]:                       # a helper has a context of its own: it breaks nobody's cache
                if before is not None and before >= BREAK_FLOOR and one["cache_read"] < BREAK_SHARE * before:
                    out["breaks"].append({"transcript": Path(path).name, "turn": turn, "when": one["when"], "held_before": before,
                                          "read_back": one["cache_read"], "written_again": wrote,
                                          "usd": round(sum(spent.values()), 6) if spent else None})
                before = one["input"] + one["cache_read"] + wrote
    out["total_usd"] = sum(out["usd"].values())
    return out


def render(found: dict, prices: dict) -> list[str]:
    lines = [f"{found['requests']} requests ({found['helper_requests']} by helpers). Prices read {prices['read_on']}; {prices['unit']}.",
             "| kind | tokens | $ |", "|---|---|---|"]
    lines += [f"| {kind} | {found['tokens'][kind]:,} | {found['usd'][kind]:.4f} |" for kind in KINDS]
    lines.append(f"| total | {sum(found['tokens'].values()):,} | {found['total_usd']:.4f}{' (INCOMPLETE)' if found['unpriced'] else ''} |")
    lines += [f"not priced, no such model in the table: {model!r}, {tokens:,} tokens" for model, tokens in found["unpriced"].items()]
    if found["write_lifetime_not_stated"]:
        lines.append(f"write lifetime not stated for {found['write_lifetime_not_stated']:,} tokens: priced as 5-minute writes, a lower bound")
    lines.append(f"cache breaks: {len(found['breaks'])}")
    lines += [f"  {b['transcript']} turn {b['turn']} ({b['when']}): held {b['held_before']:,}, read back {b['read_back']:,}, "
              f"wrote {b['written_again']:,} again" + (f", ${b['usd']:.4f}" if b["usd"] is not None else "") for b in found["breaks"]]
    return lines


def main(argv: list) -> int:
    import argparse
    ap = argparse.ArgumentParser(description="what a finished session cost, by kind of token, and where its cache broke")
    ap.add_argument("transcript", nargs="+", type=Path)
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--prices", type=Path, default=HERE / "prices.json")
    a = ap.parse_args(argv)
    missing = [str(p) for p in [*a.transcript, a.prices] if not p.is_file()]
    if missing:
        print("REFUSED: not a file: " + ", ".join(missing))
        return 2
    prices = json.loads(a.prices.read_text(encoding="utf-8"))
    found = bill(a.transcript, prices)
    print(json.dumps(found, indent=1) if a.json else "\n".join(render(found, prices)))
    return 1 if found["unpriced"] else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
