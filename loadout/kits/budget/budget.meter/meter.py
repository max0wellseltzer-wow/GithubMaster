"""What will the next turn cost? A Stop hook that publishes one small file, .claude/price.json, after every reply.
Installed by budget.meter as .claude/hooks/meter.py, beside bill.py and prices.json (budget.bill). Standard library only.

    (as the Stop hook: reads the hook's JSON on stdin, writes <session folder>/.claude/price.json, prints nothing)
    python meter.py <transcript.jsonl>            # the same numbers for a transcript, printed
    python meter.py --check <transcript.jsonl>    # how far the published price was from each next request, in hindsight

Every request sends the whole context again, so the price of the next turn is set by how big the context is now.
From the last request in the transcript this publishes:

    context_tokens        what the next request re-sends: all the last one read, wrote and sent, plus what it answered
    next_turn_usd_warm    if the cache holds: the old context read back, the last answer written to the cache
    next_turn_usd_cold    if the cache is gone (a pause past its lifetime, a model switch): all of it written again
    model, at             the model priced, and the transcript's time of that request

Both prices are the INPUT side only, and of what is known now: what the next turn adds (the next prompt, the tool
results that arrive) and what it answers are not known yet, so the real bill is usually higher, and it can be a
little lower (an answer's thinking is not all sent back). `--check` measures that gap on a finished transcript.

Other pieces read the file and none works the number out again. It is written in the session's own folder (the
hook's `cwd`), so two sessions in two worktrees do not overwrite each other. A model prices.json lacks gives a
file with the tokens and no price. The hook never blocks a reply: whatever goes wrong, it exits 0 and says so in
the file's `fault`.
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.append(str(HERE.parent / "budget.bill"))            # installed: beside it. In GithubMaster: its piece
import bill  # noqa: E402

TAIL = 400_000        # bytes read from the end of the transcript: the last request is there, however long the session
FILE = ".claude/price.json"


def last_request(transcript: Path) -> dict | None:
    """The last request of the session itself (not a helper's), read from the transcript's tail only."""
    path = Path(transcript)
    size = path.stat().st_size
    with path.open("rb") as handle:
        handle.seek(max(0, size - TAIL))
        tail = handle.read().decode("utf-8", "replace")
    own = [one for one in bill.requests_in(tail[tail.find("\n") + 1:] if size > TAIL else tail) if not one["helper"]]
    return own[-1] if own else None


def price(one: dict, prices: dict) -> dict:
    """The published numbers for the request `one`."""
    wrote = one["cache_write_5m"] + one["cache_write_1h"]
    held = one["input"] + one["cache_read"] + wrote
    out = {"at": one["when"], "model": one["model"], "context_tokens": held + one["output"]}
    rate = bill.price_of(prices, one["model"])
    if rate is None:
        return {**out, "next_turn_usd_warm": None, "next_turn_usd_cold": None, "fault": f"no price for model {one['model']!r}"}
    over = rate.get("over")
    if over and out["context_tokens"] > over["prompt_tokens"]:
        rate = over
    hour = one["cache_write_1h"] > 0 or not wrote            # this session writes 1-hour entries, or has shown no write yet
    write = rate["in"] * prices["write_1h_times_input" if hour else "write_5m_times_input"]
    out["next_turn_usd_warm"] = round((held * rate["read"] + one["output"] * write) / 1e6, 6)
    out["next_turn_usd_cold"] = round(out["context_tokens"] * write / 1e6, 6)
    return out


def check(transcript: Path, prices: dict) -> dict:
    """In hindsight: the warm price published after each request against the input side the next request was billed.
    Returns the ratios billed / published, sorted, for the requests that did not break the cache."""
    own = [one for one in bill.requests(transcript) if not one["helper"]]
    ratios, broke = [], 0
    for before, after in zip(own, own[1:]):
        said, spent = price(before, prices), bill.cost(prices, after)
        if spent is None or not said.get("next_turn_usd_warm"):
            continue
        held = before["input"] + before["cache_read"] + before["cache_write_5m"] + before["cache_write_1h"]
        if held >= bill.BREAK_FLOOR and after["cache_read"] < bill.BREAK_SHARE * held:
            broke += 1
            continue
        ratios.append((sum(spent.values()) - spent["output"]) / said["next_turn_usd_warm"])
    ratios.sort()
    return {"pairs": len(ratios), "cache_breaks_left_out": broke, "ratios": ratios}


def hook() -> int:
    target = None
    try:
        asked = json.loads(sys.stdin.read() or "{}")
        target = Path(asked.get("cwd") or os.environ.get("CLAUDE_PROJECT_DIR") or ".") / FILE
        prices = json.loads((HERE / "prices.json").read_text(encoding="utf-8")) if (HERE / "prices.json").is_file() else \
            json.loads((HERE.parent / "budget.bill" / "prices.json").read_text(encoding="utf-8"))
        one = last_request(Path(asked["transcript_path"]))
        out = price(one, prices) if one else {"fault": "the transcript holds no request yet"}
    except Exception as error:                                # a meter that stops a reply is worse than no meter
        out = {"fault": f"{type(error).__name__}: {error}"}
    try:
        if target is not None:
            target.parent.mkdir(parents=True, exist_ok=True)
            tmp = Path(str(target) + ".tmp")
            tmp.write_text(json.dumps(out) + "\n", encoding="utf-8")
            os.replace(tmp, target)
    except OSError:
        pass
    return 0


def main(argv: list) -> int:
    if not argv:
        return hook()
    import argparse
    ap = argparse.ArgumentParser(description="what will the next turn cost?")
    ap.add_argument("transcript", type=Path)
    ap.add_argument("--check", action="store_true", help="how far the published price was from each next request")
    ap.add_argument("--prices", type=Path, default=HERE / "prices.json" if (HERE / "prices.json").is_file()
                    else HERE.parent / "budget.bill" / "prices.json")
    a = ap.parse_args(argv)
    if not a.transcript.is_file():
        print(f"REFUSED: not a file: {a.transcript}")
        return 2
    prices = json.loads(a.prices.read_text(encoding="utf-8"))
    if not a.check:
        one = last_request(a.transcript)
        print(json.dumps(price(one, prices) if one else {"fault": "the transcript holds no request yet"}))
        return 0
    found = check(a.transcript, prices)
    r = found["ratios"]
    if not r:
        print(f"no pair of requests to compare ({found['cache_breaks_left_out']} cache breaks left out)")
        return 0
    within = lambda share: sum(1 for x in r if abs(x - 1) <= share)  # noqa: E731
    print(f"{found['pairs']} next requests compared ({found['cache_breaks_left_out']} cache breaks left out). "
          f"Billed input side / published warm price: lowest {r[0]:.3f}, median {r[len(r) // 2]:.3f}, highest {r[-1]:.3f}. "
          f"Within 5%: {within(0.05)} of {len(r)}; within 20%: {within(0.20)} of {len(r)}.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
