"""What a finished session cost, by kind of token, and the turns where its prompt cache broke.
Installed by budget.bill as .claude/hooks/bill.py, with prices.json beside it. Standard library only.

    python bill.py <transcript.jsonl> [<transcript.jsonl> ...] [--json] [--prices <file>]

A transcript is the .jsonl Claude Code keeps for a session. Its helpers (subagents) are kept apart, in the folder
beside it named like it, under subagents/: those files are billed with it, as helpers' requests, unless
--no-helpers is given. Every request is one assistant line with a `usage` block; a line repeated for one message
id is counted once (its largest output count), across all the files given, so a transcript named twice is not
billed twice. A line with no tokens at all (Claude Code's own `<synthetic>` notices) is no request.
Each request is priced by kind: input, output, cache read, cache written for 5 minutes, cache written for 1 hour.
Where a line does not say which lifetime a write had, it is priced as a 5-minute write and counted under
"write lifetime not stated", so the total is then a lower bound for those tokens.

A cache break is a request that read back under half of the prompt the request before it, on the same model, held
(when that prompt was at least 2,000 tokens): most of it was written again. The usual causes are a compaction, a
model switch, a changed tool list, an edit to a file loaded at start, or a pause longer than the cache's lifetime.
The line names the request (its number in the file, repeats and helpers left out of nothing: the Nth request
read), when it was, how many tokens were written again and what that request cost. Not seen: a break on a
session's very first request (a resumed session that writes everything again), a break smaller than half, and
breaks inside a helper.

The prices are prices.json's, which says where and when they were read. A model is priced only under its own
name: the name in the table, with nothing after it but a date (`-20261001`) or a bracket (`[1m]`). Any other
name, and any request in fast mode (it has other prices, and the table has none), is not priced: its tokens are
listed, the total is marked INCOMPLETE, and the exit code is 1. Nothing is estimated. Not counted at all: what
server tools (web search, web fetch) are billed a call.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
KINDS = ("input", "output", "cache_read", "cache_write_5m", "cache_write_1h")
BREAK_SHARE = 0.50        # a request that reads back less than this share of the prompt before it broke the cache
BREAK_FLOOR = 2000        # ... when that prompt was at least this many tokens: a tiny first exchange breaks nothing


def price_of(prices: dict, model: str) -> dict | None:
    """The table's row for exactly this model: its name, then nothing but a date or a bracket. `claude-opus-5-6` is
    not `claude-opus-5`, and a request in fast mode (bill marks it ` fast`) has no row."""
    for name, rate in prices["models"].items():
        if re.fullmatch(re.escape(name) + r"(-\d{8})?(\[[^\]]*\])?", str(model)):
            return rate
    return None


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
        fast = " fast" if used.get("speed") == "fast" else ""
        one = {"model": (message.get("model") or "") + fast, "when": event.get("timestamp") or "", "helper": bool(event.get("isSidechain")),
               "input": int(used.get("input_tokens") or 0), "output": int(used.get("output_tokens") or 0),
               "cache_read": int(used.get("cache_read_input_tokens") or 0),
               "cache_write_5m": int(made.get("ephemeral_5m_input_tokens") or 0) if stated else wrote,
               "cache_write_1h": hour if stated else 0, "unstated": 0 if stated else wrote}
        if not any(one[kind] for kind in KINDS):
            continue                                          # no tokens: a notice, not a request
        key = message.get("id") or f"no id {len(seen)}"
        if key not in seen or one["output"] >= seen[key]["output"]:
            seen[key] = {**one, "id": key}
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


def helpers_of(path: Path) -> list[Path]:
    """The transcripts of a session's helpers: <transcript without .jsonl>/subagents/*.jsonl."""
    folder = Path(path).with_suffix("") / "subagents"
    return sorted(folder.glob("*.jsonl")) if folder.is_dir() else []


def bill(paths: list, prices: dict, helpers: bool = True) -> dict:
    out = {"requests": 0, "tokens": dict.fromkeys(KINDS, 0), "usd": dict.fromkeys(KINDS, 0.0), "total_usd": 0.0,
           "unpriced": {}, "write_lifetime_not_stated": 0, "helper_requests": 0, "helper_files": 0, "breaks": []}
    files = [(Path(path), False) for path in paths]
    files += [(helper, True) for path in paths for helper in (helpers_of(path) if helpers else [])]
    out["helper_files"], billed = sum(1 for _path, helper in files if helper), set()
    for path, from_helper in files:
        before: dict = {}                               # the prompt the last request held, a model: each has its own cache
        for turn, one in enumerate(requests(path), 1):
            if one["id"] in billed:
                continue
            billed.add(one["id"])
            one["helper"] = one["helper"] or from_helper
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
                held = before.get(one["model"])
                if held is not None and held >= BREAK_FLOOR and one["cache_read"] < BREAK_SHARE * held:
                    out["breaks"].append({"transcript": path.name, "turn": turn, "when": one["when"], "held_before": held,
                                          "read_back": one["cache_read"], "written_again": wrote,
                                          "usd": round(sum(spent.values()), 6) if spent else None})
                before[one["model"]] = one["input"] + one["cache_read"] + wrote
    out["total_usd"] = sum(out["usd"].values())
    return out


def render(found: dict, prices: dict) -> list[str]:
    lines = [f"{found['requests']} requests ({found['helper_requests']} by helpers, from {found['helper_files']} helper files). "
             f"Prices read {prices['read_on']}; {prices['unit']}.",
             "| kind | tokens | $ |", "|---|---|---|"]
    lines += [f"| {kind} | {found['tokens'][kind]:,} | {found['usd'][kind]:.4f} |" for kind in KINDS]
    lines.append(f"| total | {sum(found['tokens'].values()):,} | {found['total_usd']:.4f}{' (INCOMPLETE)' if found['unpriced'] else ''} |")
    lines += [f"not priced, no row in the table for {model!r}: {tokens:,} tokens" for model, tokens in found["unpriced"].items()]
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
    ap.add_argument("--no-helpers", action="store_true", help="leave out the helpers' transcripts beside each one")
    ap.add_argument("--prices", type=Path, default=HERE / "prices.json")
    a = ap.parse_args(argv)
    missing = [str(p) for p in [*a.transcript, a.prices] if not p.is_file()]
    if missing:
        print("REFUSED: not a file: " + ", ".join(missing))
        return 2
    prices = json.loads(a.prices.read_text(encoding="utf-8"))
    found = bill(a.transcript, prices, helpers=not a.no_helpers)
    print(json.dumps(found, indent=1) if a.json else "\n".join(render(found, prices)))
    return 1 if found["unpriced"] else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
