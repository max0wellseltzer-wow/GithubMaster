"""rewindGHM.py: finished sessions played again with one dial turned. Where did the usage go, and which dial would have
kept most of it? Reads transcripts. No session, no tokens.

    python -B workshop/bench/rewindGHM.py [--days 7] [--projects DIR] [--limit N]    the bill by cause, then each dial
    python -B workshop/bench/rewindGHM.py ... --json                                 the same as one JSON
    python -B workshop/bench/rewindGHM.py --selftest

Three toys of GHM modular made into one meter: Rewind (a finished session on a tape), the knobs (the same tape at each
setting of one dial) and hatch (a setting is chosen on the older sessions and judged on the newer ones it never saw).

THE BILL, by cause. Every request pays for four things: the text written to the cache for the first time (`start` for
the first request, `grew` after it), text written AGAIN because the cache had gone (`again`), text read back from the
cache (`re-read`), and what Claude wrote (`output`).

THE DIALS, each alone, on the same requests:
  cache life     the 5-minute cache against the 1-hour one. A pause longer than the cache's life writes the whole
                 context again; a shorter life is a cheaper write (1.25 against 2 times the input price).
  one step       look-ups made one after another though the second never needed the first one's answer (steps_fold's
                 needs()): each such step re-read the whole context for nothing.

What it cannot know: how a session would have gone on. A dial changes what the same requests cost, never what Claude
would have done, so `one step` is the most that joining steps could have kept, not a promise.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import sys
import tempfile
import time
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LIMIT = ROOT / "loadout" / "kits" / "limit"
LIVES = {"5m": 300, "1h": 3600}
SHARE = 0.5                          # a request that reads back under half of the prompt before it lost the cache (bill.py's rule)


def part(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


bill = part("bill_for_rewind", LIMIT / "budget" / "budget.bill" / "bill.py")
fold = part("steps_fold", LIMIT / "steps" / "steps.fold" / "steps_fold.py")
PRICES = json.loads((LIMIT / "budget" / "budget.bill" / "prices.json").read_text(encoding="utf-8"))


def tape(path: Path) -> list[dict]:
    """The session's requests in order: {id, model, at, tokens by kind, prompt, cut (a compaction came before it),
    calls [(id, name, input)], answers {id: (text, failed)}}. A helper's lines inside a lead's file are left out."""
    rows, turns, by_id, owner, cut = [], [], {}, {}, False
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            row = json.loads(line)
        except ValueError:
            continue
        if isinstance(row, dict):
            rows.append(row)
    helper = all(r.get("isSidechain") for r in rows if r.get("type") == "assistant")
    for row in rows:
        if row.get("isSidechain") and not helper:
            continue
        cut = cut or row.get("subtype") == "compact_boundary" or bool(row.get("isCompactSummary"))
        message = row.get("message") if isinstance(row.get("message"), dict) else {}
        blocks = [b for b in message.get("content") or [] if isinstance(b, dict)] if isinstance(message.get("content"), list) else []
        if row.get("type") == "assistant" and isinstance(message.get("usage"), dict):
            used = bill.tally(message["usage"])
            if not any(used.values()):
                continue
            key = message.get("id") or f"no id {len(turns)}"
            turn = by_id.get(key)
            if turn is None:
                try:
                    at = datetime.fromisoformat(str(row.get("timestamp")).replace("Z", "+00:00")).timestamp()
                except ValueError:
                    at = None
                turn = by_id[key] = {"id": key, "model": str(message.get("model") or ""), "at": at, "cut": cut, "calls": [],
                                     "answers": {}, **used, "fast": message["usage"].get("speed") == "fast"}
                turns.append(turn)
                cut = False
            turn["output"] = max(turn["output"], used["output"])
            for b in blocks:
                if b.get("type") == "tool_use" and b.get("id") not in owner:
                    owner[b.get("id")] = turn
                    turn["calls"].append((b.get("id"), str(b.get("name") or ""), b.get("input") if isinstance(b.get("input"), dict) else {}))
        elif row.get("type") == "user":
            for b in blocks:
                if b.get("type") == "tool_result" and b.get("tool_use_id") in owner:
                    owner[b["tool_use_id"]]["answers"][b["tool_use_id"]] = (fold.text_of(b.get("content")), bool(b.get("is_error")))
            if turns and not any(b.get("type") == "tool_result" for b in blocks) and not row.get("isMeta"):
                turns[-1]["spoken"] = True                     # a person spoke after it: the next step answers them
    for turn in turns:
        turn["prompt"] = turn["read"] + turn["write_1h"] + turn["write_5m"] + turn["input"]
    return turns


def rate_of(turn: dict) -> dict | None:
    rate = None if turn["fast"] else bill.price_of(PRICES, turn["model"])
    over = (rate or {}).get("over")
    return over if over and turn["prompt"] > over["prompt_tokens"] else rate


def lost(before: dict | None, turn: dict) -> bool:
    """The cache was gone at this request: it read back under half of what the request before it held."""
    return bool(before and not turn["cut"] and before["model"] == turn["model"] and before["prompt"] >= bill.BREAK_FLOOR
                and turn["read"] < SHARE * before["prompt"])


def usd(turn: dict, rate: dict) -> float:
    return (turn["read"] * rate["read"] + turn["input"] * rate["in"] + turn["write_1h"] * rate["in"] * 2
            + turn["write_5m"] * rate["in"] * 1.25 + turn["output"] * rate["out"]) / 1e6


def at_life(turns: list[dict], life: str) -> float:
    """The same requests with a cache that lives this long. One lost for another reason than time stays lost."""
    total, before = 0.0, None
    times = {"5m": 1.25, "1h": 2.0}[life]
    for turn in turns:
        rate = rate_of(turn)
        if rate is None:
            before = turn
            continue
        read, wrote = turn["read"], turn["write_1h"] + turn["write_5m"]
        gap = turn["at"] - before["at"] if before and before["at"] and turn["at"] else 0
        native = LIVES["1h" if before and before["write_1h"] >= before["write_5m"] else "5m"]
        if before and not turn["cut"] and before["model"] == turn["model"]:
            if gap > LIVES[life]:                                  # gone under this dial, whatever happened that day
                read, wrote = 0, read + wrote
            elif lost(before, turn) and gap > native:               # gone that day only because time ran out
                kept = min(before["prompt"], read + wrote)
                read, wrote = kept, read + wrote - kept
        total += (read * rate["read"] + turn["input"] * rate["in"] + wrote * rate["in"] * times + turn["output"] * rate["out"]) / 1e6
        before = turn
    return total


def session(path: Path) -> dict | None:
    turns = tape(path)
    if not turns:
        return None
    out = {"path": path.name, "at": turns[0]["at"] or 0, "helper": "subagents" in path.parts, "requests": len(turns), "unpriced": 0, "usd": 0.0,
           "start": 0.0, "grew": 0.0, "again": 0.0, "re-read": 0.0, "output": 0.0, "lost": 0, "lost_idle": 0,
           "folds": 0, "fold_usd": 0.0, "looks": 0, "steps": 0, "life": {}, "start_tokens": turns[0]["prompt"], "late5": 0,
           "wrote_1h": sum(t["write_1h"] for t in turns), "wrote_5m": sum(t["write_5m"] for t in turns)}
    before = None
    for turn in turns:
        rate = rate_of(turn)
        if rate is None:
            out["unpriced"] += 1
            before = turn
            continue
        wrote = (turn["write_1h"] * 2 + turn["write_5m"] * 1.25) * rate["in"] / 1e6 + turn["input"] * rate["in"] / 1e6
        out["usd"] += usd(turn, rate)
        out["re-read"] += turn["read"] * rate["read"] / 1e6
        out["output"] += turn["output"] * rate["out"] / 1e6
        gap = turn["at"] - before["at"] if before and before["at"] and turn["at"] else 0
        out["late5"] += gap > 300
        if before is None:
            out["start"] += wrote
        elif lost(before, turn):
            again = min(1.0, max(0, before["prompt"] - turn["read"]) / max(1, turn["write_1h"] + turn["write_5m"] + turn["input"]))
            out["again"] += wrote * again
            out["grew"] += wrote * (1 - again)
            out["lost"] += 1
            out["lost_idle"] += gap > (3600 if before["write_1h"] >= before["write_5m"] else 300)
        else:
            out["grew"] += wrote
        if turn["calls"]:
            out["steps"] += 1
            out["looks"] += fold.kind([(n, i) for _, n, i in turn["calls"]]) == "look"
            if before and before["calls"] and not before.get("spoken") and not turn["cut"]:
                was = [(n, i, *before["answers"].get(k, ("", True))) for k, n, i in before["calls"]]
                if fold.foldable(was, [(n, i) for _, n, i in turn["calls"]]):
                    out["folds"] += 1
                    out["fold_usd"] += before["prompt"] * rate["read"] / 1e6
        before = turn
    out["life"] = {life: at_life(turns, life) for life in LIVES}
    return out


def report(rows: list[dict]) -> list[str]:
    total = lambda key, some=rows: sum(r[key] for r in some)                   # noqa: E731
    whole = total("usd") or 1e-9
    pct = lambda x: f"{100 * x / whole:.0f}%"                                 # noqa: E731
    lines = [f"{len(rows)} sessions ({sum(r['helper'] for r in rows)} of them helpers), {total('requests'):,} requests, "
             f"${total('usd'):.2f} at list prices ({total('unpriced')} requests have no price row and are left out)", "",
             "WHERE IT WENT",
             f"  start     ${total('start'):8.2f}  {pct(total('start')):>4}   the first text of each session, median {sorted(r['start_tokens'] for r in rows)[len(rows) // 2]:,} tokens",
             f"  grew      ${total('grew'):8.2f}  {pct(total('grew')):>4}   new text on the way: tool output, replies, notes",
             f"  again     ${total('again'):8.2f}  {pct(total('again')):>4}   written again because the cache was gone: {total('lost')} times, {total('lost_idle')} after a pause",
             f"  re-read   ${total('re-read'):8.2f}  {pct(total('re-read')):>4}   the context read back at every step",
             f"  output    ${total('output'):8.2f}  {pct(total('output')):>4}   what Claude wrote",
             f"  cache written for an hour {total('wrote_1h'):,} tokens, for five minutes {total('wrote_5m'):,}", "", "THE DIALS, each alone"]
    order = sorted(rows, key=lambda r: r["at"])
    cut = int(len(order) * .7)
    for who, some in (("lead", [r for r in order if not r["helper"]]), ("helper", [r for r in order if r["helper"]])):
        if not some:
            continue
        cut = max(1, int(len(some) * .7))
        old, new = some[:cut], some[cut:]
        sums = {life: sum(r["life"][life] for r in old) for life in LIVES}
        best = min(sums, key=sums.get)
        said = f"  cache life, {who} sessions: " + ", ".join(f"{k} ${sum(r['life'][k] for r in some):.2f}" for k in LIVES) + f" (as it was ${total('usd', some):.2f}). The older {len(old)} pick {best}"
        if new:
            other = next(k for k in LIVES if k != best)
            a, b = (sum(r["life"][k] for r in new) for k in (best, other))
            said += f"; on the newer {len(new)} it costs ${a:.2f} against ${b:.2f} ({100 * (a - b) / (b or 1e-9):+.0f}%)"
        lines.append(said)
        lines.append(f"      requests after a pause over 5 minutes: {total('late5', some)} of {total('requests', some):,}")
    lines.append(f"  one step: {total('folds')} of {total('steps'):,} steps with tools could have gone with the one before ({total('looks')} steps were look-ups only), "
                 f"at most ${total('fold_usd'):.2f} of re-reading ({100 * total('fold_usd') / whole:.1f}%)")
    return lines


def main() -> int:
    ap = argparse.ArgumentParser(description=(__doc__ or "").split("\n\n")[0])
    ap.add_argument("--days", type=float, default=7)
    ap.add_argument("--projects", type=Path, default=Path.home() / ".claude" / "projects")
    ap.add_argument("--limit", type=int, default=0, help="only the newest N transcripts")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        return selftest()
    if not a.projects.is_dir():
        print(f"REFUSED: no folder {a.projects}", file=sys.stderr)
        return 1
    found = [(p.stat().st_mtime, p) for p in a.projects.rglob("*.jsonl")]
    found = sorted((m, p) for m, p in found if m > time.time() - a.days * 86400)
    rows = [r for r in (session(p) for _, p in (found[-a.limit:] if a.limit else found)) if r]
    if not rows:
        print(f"no session in the last {a.days:g} days under {a.projects}")
        return 0
    print(json.dumps(rows) if a.json else "\n".join(report(rows)))
    return 0


def selftest() -> int:
    bad, folder = [], Path(tempfile.mkdtemp())
    rows = []
    def step(n, second, read, wrote, calls=(), out=10, model="claude-opus-5-5"):
        rows.append({"type": "assistant", "timestamp": datetime.fromtimestamp(1.7e9 + second).astimezone().isoformat(),
                     "message": {"id": f"m{n}", "model": model, "usage": {"input_tokens": 0, "output_tokens": out,
                                 "cache_read_input_tokens": read, "cache_creation_input_tokens": wrote},
                                 "content": [{"type": "tool_use", "id": f"u{n}{i}", "name": c[0], "input": c[1]} for i, c in enumerate(calls)]}})
        for i, c in enumerate(calls):
            rows.append({"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": f"u{n}{i}", "content": c[2]}]}})
    step(1, 0, 0, 10000, [("Read", {"file_path": "/r/alpha.py"}, "def one(): pass")])
    step(2, 10, 10000, 1000, [("Read", {"file_path": "/r/beta.py"}, "import gamma_tool")])       # never needed alpha.py
    step(3, 20, 11000, 1000, [("Read", {"file_path": "/r/gamma_tool.py"}, "x")])               # beta.py named it
    step(4, 20 + 600, 12000, 1000)                                                             # ten minutes later, the hour cache held
    step(5, 620 + 7200, 0, 14000)                                                              # two hours: gone under both
    file = folder / "a.jsonl"
    file.write_text("\n".join(json.dumps(r) for r in rows) + "\nnot json\n", encoding="utf-8")
    got = session(file)
    bad += [f"folds {got['folds']}, not 1"] * (got["folds"] != 1)
    bad += [f"lost {got['lost']}/{got['lost_idle']}, not 1/1"] * ((got["lost"], got["lost_idle"]) != (1, 1))
    bad += ["the causes do not add up to the bill"] * (abs(sum(got[k] for k in ("start", "grew", "again", "re-read", "output")) - got["usd"]) > 1e-9)
    five = ((10000 + 1000 + 1000 + 13000 + 14000) * 4 * 1.25 + 21000 * .2 + 50 * 20) / 1e6
    hour = ((10000 + 1000 + 1000 + 1000 + 14000) * 4 * 2 + 33000 * .2 + 50 * 20) / 1e6
    bad += [f"5m {got['life']['5m']} not {five}"] * (abs(got["life"]["5m"] - five) > 1e-9)
    bad += [f"1h {got['life']['1h']} not {hour}"] * (abs(got["life"]["1h"] - hour) > 1e-9)
    bad += ["the report broke"] * ("WHERE IT WENT" not in "\n".join(report([got])))
    for item in bad:
        print("  " + item)
    print("REWIND FAILED" if bad else "REWIND OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main())
