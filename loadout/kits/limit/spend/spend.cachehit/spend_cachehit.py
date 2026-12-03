"""spend.cachehit: prints what share of input came from cache, once a turn.

    Stop hook:  python -S -B .claude/hooks/spend_cachehit.py --hook      (the hook's JSON on stdin)
    python spend_cachehit.py --selftest

Card 133 (bred: budget.fresh x cohere-cost-governor). budget.fresh shows how old the cache is; this shows the figure
that moves cost: cache_read_input_tokens over all input (input + cache read + cache written), summed over every request
in the transcript's usage lines (budget.bill's reader, copied beside it by the installer). It prints one systemMessage
to the owner, "[spend.cachehit] 87% of input came from cache (N of M tokens)". Silent when the transcript is missing
or has no usage lines (a client that writes none). Cost every session: 0 at start; one hook run a turn that reads the
transcript. Measured: not measured. Standard library only.
"""

from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1] / "budget" / "budget.bill")] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402
import bill  # noqa: E402


def share(path: str) -> tuple[int, int]:
    """(tokens read from cache, all input tokens) over the transcript's requests; (0, 0) when none can be read."""
    try:
        rows = bill.requests(Path(path))
    except (OSError, ValueError):
        return 0, 0
    got = sum(r["cache_read"] for r in rows)
    return got, got + sum(r["input"] + r["cache_write_5m"] + r["cache_write_1h"] for r in rows)


def reply(ev: dict) -> dict | None:
    if ev.get("hook_event_name") != "Stop" or not ev.get("transcript_path"):
        return None
    got, total = share(ev["transcript_path"])
    if not total:
        return None
    return {"systemMessage": f"[spend.cachehit] {round(100 * got / total)}% of input came from cache ({got} of {total} tokens)"}


def selftest() -> int:
    import json
    import tempfile
    path = Path(tempfile.mkdtemp()) / "t.jsonl"
    line = lambda i, **u: json.dumps({"type": "assistant", "message": {"id": f"m{i}", "model": "x", "usage": u}})
    path.write_text("\n".join([line(1, input_tokens=10, cache_creation_input_tokens=90, output_tokens=5),
                               line(2, input_tokens=10, cache_read_input_tokens=100, output_tokens=5)]) + "\n", encoding="utf-8")
    bad = []
    bad += [f"hand sum is 100 of 210, got {share(str(path))}"] * (share(str(path)) != (100, 210))
    said = reply({"hook_event_name": "Stop", "transcript_path": str(path)})
    bad += [f"wrong percent: {said}"] * (said is None or "48%" not in said["systemMessage"])
    bad += ["spoke with no transcript"] * (reply({"hook_event_name": "Stop"}) is not None)
    bad += ["spoke on a missing file"] * (reply({"hook_event_name": "Stop", "transcript_path": str(path) + "x"}) is not None)
    path.write_text('{"type": "user"}\n', encoding="utf-8")
    bad += ["spoke with no usage lines"] * (reply({"hook_event_name": "Stop", "transcript_path": str(path)}) is not None)
    return kit.report("spend.cachehit", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
