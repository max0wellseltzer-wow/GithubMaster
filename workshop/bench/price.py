"""price.py: what a transcript cost, request by request, by Claude Code's own price table (read from its binary).

    python3 -B workshop/bench/price.py <transcript.jsonl | session id> [--as <model>] [--rows]
    python3 -B workshop/bench/price.py --check <job>      every row of a jobGHM job: priced here v its total_cost_usd
    python3 -B workshop/bench/price.py --table            the price table and which model uses which tier
    python3 -B workshop/bench/price.py --selftest

Why: total_cost_usd says what a run cost, not why. This says it per request and per kind (input, cache read, cache
write 5m / 1h, output) and names the requests over a tier's long-prompt line (haiku-5-5: over 100,000 tokens costs
5 times; found in ticket 22 wave 9, where compaction off cost 4.8 times compaction at 100,000). --as prices the same
tokens as another model (what-if: the same work on sonnet). One message spread over several lines (same message.id)
counts once: the last line. Subagent transcripts are not added; total_cost_usd includes them, so --check flags those.
The table is read from the installed `claude` each time, so a new release's prices are used without an edit here.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import sys
from pathlib import Path

KINDS = ("input", "cache_read", "write_5m", "write_1h", "output")


def binary() -> Path | None:
    found = shutil.which("claude")
    return Path(os.path.realpath(found)) if found else None


def braces(text: str, start: int) -> str:
    """The {...} that opens at text[start], nested braces included."""
    depth = 0
    for i in range(start, len(text)):
        depth += {"{": 1, "}": -1}.get(text[i], 0)
        if depth == 0:
            return text[start:i + 1]
    return ""


def js_object(src: str) -> dict:
    """A JS object literal of plain keys and numbers (1e5 included) as a dict."""
    return json.loads(re.sub(r"([{,])([A-Za-z_][A-Za-z_0-9]*):", r'\1"\2":', src))


def table(path: Path | None = None) -> tuple[dict, dict]:
    """(tiers, models): tier name -> prices a million tokens; model id -> tier name."""
    path = path or binary()
    text = path.read_bytes().decode("latin-1") if path and path.is_file() else ""
    at = text.find("pricing_tiers:{")
    tiers = js_object(braces(text, at + len("pricing_tiers:"))) if at >= 0 else {}
    models = {}
    for m in re.finditer(r'first_party:"(claude-[a-z0-9-]+)"', text):
        p = re.search(r'pricing:"([a-z_0-9]+)"', text[m.end():m.end() + 1500])
        if p and p.group(1) in tiers:
            models.setdefault(m.group(1), p.group(1))
    return tiers, models


def requests(path: Path) -> list:
    """One dict per API request: model, prompt size and token counts by kind. Same message.id: the last line wins."""
    seen = {}
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            d = json.loads(line)
        except ValueError:
            continue
        msg = d.get("message") if isinstance(d, dict) and d.get("type") == "assistant" else None
        use = (msg or {}).get("usage")
        if not use or not any(use.get(k) for k in ("input_tokens", "output_tokens", "cache_read_input_tokens", "cache_creation_input_tokens")):
            continue                               # an API error is logged with a usage of zeros: no request
        cc = use.get("cache_creation") or {}
        w1h = cc.get("ephemeral_1h_input_tokens")
        w5m = cc.get("ephemeral_5m_input_tokens")
        write = use.get("cache_creation_input_tokens") or 0
        if w1h is None and w5m is None:
            w5m, w1h = write, 0
        r = {"model": msg.get("model") or "?", "input": use.get("input_tokens") or 0,
             "cache_read": use.get("cache_read_input_tokens") or 0, "write_5m": w5m or 0, "write_1h": w1h or 0,
             "output": use.get("output_tokens") or 0, "at": d.get("timestamp", "")}
        r["prompt"] = r["input"] + r["cache_read"] + r["write_5m"] + r["write_1h"]
        key = msg.get("id") or f"line{len(seen)}"
        seen.pop(key, None)
        seen[key] = r
    return list(seen.values())


def rates(tier: dict, prompt: int) -> tuple[dict, bool]:
    long = tier.get("long_prompt") or {}
    over = bool(long) and prompt > long.get("above_prompt_tokens", float("inf"))
    t = {**tier, **long} if over else tier
    return {"input": t["input"], "cache_read": t["cache_read"], "write_5m": t["cache_write_5m"],
            "write_1h": t["cache_write_1h"], "output": t["output"]}, over


def price(reqs: list, tiers: dict, models: dict, as_model: str | None = None) -> dict:
    out = {"usd": 0.0, "by": dict.fromkeys(KINDS, 0.0), "requests": len(reqs), "over": 0, "over_usd": 0.0,
           "max_prompt": 0, "unknown": set()}
    for r in reqs:
        name = as_model or r["model"]
        tier = tiers.get(models.get(name, ""))
        if not tier:
            out["unknown"].add(name)
            continue
        rate, over = rates(tier, r["prompt"])
        usd = 0.0
        for k in KINDS:
            part = r[k] * rate[k] / 1e6
            out["by"][k] += part
            usd += part
        r["usd"], r["over"] = usd, over
        out["usd"] += usd
        out["over"] += over
        out["over_usd"] += usd * over
        out["max_prompt"] = max(out["max_prompt"], r["prompt"])
    return out


def find(name: str) -> Path | None:
    p = Path(name)
    if p.is_file():
        return p
    return next((Path.home() / ".claude" / "projects").glob(f"*/{name}.jsonl"), None)


def report(path: Path, as_model: str | None = None, rows: bool = False) -> str:
    tiers, models = table()
    reqs = requests(path)
    got = price(reqs, tiers, models, as_model)
    lines = [f"${got['usd']:.4f}  {got['requests']} requests, largest prompt {got['max_prompt']:,} tokens"
             + (f" (as {as_model})" if as_model else "")]
    lines.append("  " + "  ".join(f"{k} ${v:.4f}" for k, v in got["by"].items()))
    if got["over"]:
        lines.append(f"  {got['over']} requests over the long-prompt line cost ${got['over_usd']:.4f} "
                     f"({got['over_usd'] / got['usd']:.0%} of it)")
    if got["unknown"]:
        lines.append(f"  not priced (no tier found): {', '.join(sorted(got['unknown']))}")
    if rows:
        lines += [f"  {r['at'][11:19]} prompt {r['prompt']:>7,}  out {r['output']:>6,}  ${r.get('usd', 0):.5f}"
                  + ("  LONG" if r.get("over") else "") for r in reqs]
    return "\n".join(lines)


def check(job: str) -> str:
    """Every row of a jobGHM job: this file's price of its session transcript v the run's own total_cost_usd."""
    tiers, models = table()
    root = Path(__file__).resolve().parents[2] / "scratch" / "jobs" / job
    out = ["| row | total_cost_usd | priced here | gap |", "|---|---|---|---|"]
    for f in sorted(root.glob("*.json")):
        if ".paused" in f.name:
            continue
        row = json.loads(f.read_text(encoding="utf-8"))
        t = find(row.get("sid") or "")
        if not t or row.get("note"):     # a handoff run is two sessions; only the second is named
            continue
        mine = price(requests(t), tiers, models)["usd"]
        gap = mine / row["usd"] - 1 if row.get("usd") else 0
        out.append(f"| {f.stem} | {row['usd']:.4f} | {mine:.4f} | {gap:+.1%} |")
    return "\n".join(out)


def selftest() -> int:
    import tempfile
    tiers = {"t": {"input": 1, "output": 5, "cache_write_5m": 1.25, "cache_write_1h": 2, "cache_read": 0.1,
                   "long_prompt": {"above_prompt_tokens": 1000, "input": 5, "output": 25, "cache_write_5m": 6.25,
                                   "cache_write_1h": 10, "cache_read": 0.5}}}
    models = {"m": "t"}
    bad = []
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "t.jsonl"
        u = lambda i, r, w, o: {"input_tokens": i, "cache_read_input_tokens": r, "cache_creation_input_tokens": w,  # noqa: E731
                                "cache_creation": {"ephemeral_1h_input_tokens": w, "ephemeral_5m_input_tokens": 0},
                                "output_tokens": o}
        lines = [{"type": "assistant", "message": {"id": "a", "model": "m", "usage": u(1, 0, 0, 1)}},
                 {"type": "assistant", "message": {"id": "a", "model": "m", "usage": u(100, 0, 0, 10)}},   # same id: last
                 "not json",
                 {"type": "assistant", "message": {"id": "b", "model": "m", "usage": u(0, 1000, 500, 100)}}]
        p.write_text("\n".join(x if isinstance(x, str) else json.dumps(x) for x in lines))
        reqs = requests(p)
        bad += ["a repeated message.id was counted twice"] * (len(reqs) != 2)
        got = price(reqs, tiers, models)
        want = (100 * 1 + 10 * 5) / 1e6 + (1000 * 0.5 + 500 * 10 + 100 * 25) / 1e6
        bad += [f"priced {got['usd']} not {want}"] * (abs(got["usd"] - want) > 1e-12)
        bad += ["the long-prompt request was not named"] * (got["over"] != 1)
        bad += ["an unknown model was priced"] * (not price(reqs, tiers, models, "zz")["unknown"])
    js = 'x pricing_tiers:{a:{input:1,output:2,cache_write_5m:1,cache_write_1h:2,cache_read:0.1,long_prompt:' \
         '{above_prompt_tokens:1e5,input:5}},b:{input:3}} first_party:"claude-q-1" stuff pricing:"a"'
    with tempfile.TemporaryDirectory() as d:
        f = Path(d) / "bin"
        f.write_text(js)
        t2, m2 = table(f)
        bad += ["the price table was not read from the binary"] * (m2 != {"claude-q-1": "a"}
                                                                    or t2["a"]["long_prompt"]["above_prompt_tokens"] != 1e5)
    for b in bad:
        print("  " + b)
    print("PRICE FAILED" if bad else "PRICE OK")
    return 1 if bad else 0


def main(argv: list) -> int:
    if argv[:1] == ["--selftest"]:
        return selftest()
    if argv[:1] == ["--table"]:
        tiers, models = table()
        for m, t in sorted(models.items()):
            print(f"{m}: {t} {json.dumps(tiers[t])}")
        return 0
    if argv[:1] == ["--check"] and len(argv) == 2:
        print(check(argv[1]))
        return 0
    if not argv:
        print(__doc__)
        return 2
    path = find(argv[0])
    if not path:
        print(f"no transcript {argv[0]}")
        return 2
    as_model = argv[argv.index("--as") + 1] if "--as" in argv else None
    print(report(path, as_model, "--rows" in argv))
    return 0


if __name__ == "__main__":
    if sys.argv[1:2] in (["--help"], ["-h"]):
        sys.exit(print(__doc__))
    sys.exit(main(sys.argv[1:]))
