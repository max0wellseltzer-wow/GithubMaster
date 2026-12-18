"""At which turn did this session get dear? Cost a turn as a text chart; the biggest jump named with the output before it.

    python plot.py <transcript.jsonl>
    python plot.py --selftest

A turn is one assistant request (one message id; the last usage seen for it). Cost in input-price units: input 1,
cache write 1.25, cache read 0.1, output 5 (the 5-minute prices; a rough shape, not a bill: budget.bill is the bill).
The jump is a turn's cost minus the turn before; it is named with the tool result that arrived between them (tool
name, characters). Standard library only.
"""

import json
import random
import sys
import tempfile
from pathlib import Path


def turns(path: Path) -> list:
    """[{id, cost, tool, chars}] per assistant request; tool/chars describe the result that came before it."""
    order, seen, names, pending = [], {}, {}, ("", 0)
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            msg = json.loads(line).get("message") or {}
        except (ValueError, AttributeError):
            continue
        body = msg.get("content")
        body = body if isinstance(body, list) else []
        if msg.get("role") == "user":
            for b in body:
                if isinstance(b, dict) and b.get("type") == "tool_result":
                    c = b.get("content")
                    size = len(c) if isinstance(c, str) else sum(len(x.get("text", "")) for x in c or [] if isinstance(x, dict))
                    if size >= pending[1]:
                        pending = (names.get(b.get("tool_use_id"), "?"), size)
        elif msg.get("role") == "assistant" and isinstance(msg.get("usage"), dict):
            u, key = msg["usage"], msg.get("id") or f"n{len(order)}"
            for b in body:
                if isinstance(b, dict) and b.get("type") == "tool_use":
                    names[b.get("id")] = b.get("name", "?")
            cost = (u.get("input_tokens", 0) + 1.25 * u.get("cache_creation_input_tokens", 0)
                    + 0.1 * u.get("cache_read_input_tokens", 0) + 5 * u.get("output_tokens", 0))
            if key not in seen:
                seen[key] = {"id": key, "tool": pending[0], "chars": pending[1]}
                order.append(key)
                pending = ("", 0)
            seen[key]["cost"] = cost
    return [seen[k] for k in order]


def chart(rows: list) -> list:
    if not rows:
        return []
    top = max(r["cost"] for r in rows) or 1
    out = [f"{i:>4} {r['cost']:>10.0f} " + "#" * max(1, round(40 * r["cost"] / top)) for i, r in enumerate(rows, 1)]
    jumps = [(rows[i]["cost"] - rows[i - 1]["cost"], i) for i in range(1, len(rows))]
    if jumps:
        gain, i = max(jumps)
        r = rows[i]
        out.append(f"biggest jump: turn {i + 1}, +{gain:.0f} units, after "
                   + (f"a {r['tool']} result of {r['chars']} characters" if r["chars"] else "no tool result"))
    return out


def selftest() -> int:
    rng, bad = random.Random(7), []
    for trial in range(10):
        n, at = rng.randint(8, 20), 0
        at = rng.randint(2, n - 1)
        path = Path(tempfile.mkdtemp(prefix="plot-")) / "t.jsonl"
        lines = []
        for t in range(n):
            if t:
                big = t == at
                lines.append({"message": {"role": "user", "content": [{"type": "tool_result", "tool_use_id": f"u{t - 1}",
                                                                       "content": "x" * (90000 if big else 200)}]}})
            cache = 30000 if t == at else 300
            lines.append({"message": {"role": "assistant", "id": f"m{t}", "content": [{"type": "tool_use", "id": f"u{t}", "name": "Bash" if t == at - 1 else "Read"}],
                                      "usage": {"input_tokens": 10, "cache_creation_input_tokens": cache, "cache_read_input_tokens": 1000 + 300 * t, "output_tokens": 50}}})
            lines.append({"message": {"role": "assistant", "id": f"m{t}", "content": [], "usage": {"input_tokens": 10, "cache_creation_input_tokens": cache,
                                                                                                    "cache_read_input_tokens": 1000 + 300 * t, "output_tokens": 60}}})
        path.write_text("\n".join(json.dumps(x) for x in lines) + "\n", encoding="utf-8")
        got = chart(turns(path))
        bad += [f"trial {trial}: planted turn {at + 1} not named: {got[-1]}"] * (f"turn {at + 1}," not in got[-1] or "Bash result of 90000" not in got[-1])
        bad += [f"trial {trial}: chart has {len(got) - 1} bars, not {n}"] * (len(got) - 1 != n)
    empty = Path(tempfile.mkdtemp(prefix="plot-")) / "e.jsonl"
    empty.write_text("not json\n", encoding="utf-8")
    bad += ["silent case: no turns gave a chart"] * bool(chart(turns(empty)))
    for item in bad:
        print("  " + item)
    print("budget.plot FAILED" if bad else "budget.plot OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    if len(sys.argv) != 2 or not Path(sys.argv[1]).is_file():
        sys.exit(print(__doc__) or 2)
    print("\n".join(chart(turns(Path(sys.argv[1])))) or "no turns with usage in this transcript")
