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
  window         compact when the context reaches N tokens.
  idle           compact after 50 idle minutes, while the context can still be read cheaply (Claude Code's
                 idleCompaction, or cache.handoff's timer).
  warm           one small request every 55 idle minutes, for up to H hours, so the cache never runs out.
A compaction is priced as a cached read of the context, a summary of SUMMARY tokens, and START plus the summary plus
REREAD tokens written again (what the replays of 2026-11-23 measured on real ones: compact.window's docstring).

COMEBACKS: each return after the cache's hour with BIG tokens or more, by how the session was started and by whether
its folder's settings had idle compaction on. A setting that is on and does not act shows here.

Tried and left out (2026-12-26, 238 real sessions of 14 days): joining look-ups that did not need each other's answers
(346 of 17,904 steps, at most 0.6% of the bill), and fetching Claude's next look-up early (deck's prophet: costs more).

Found in the same 14 days ($3,564 at list prices): 40% was re-reading, 23% was writing again after the cache had gone.
A 300k window: -27%, idle compaction: -26%, the two together: -33%; on the newer 62 sessions 0%, -2% and -2%, so most
of the waste was in older, bigger sessions. 164 of 175 comebacks were written again whole ($719).

What it cannot know: how a session would have gone on. A dial changes what the same requests cost, never what Claude
would have done: files read again after a compaction are an allowance here, and lost quality has no price.
"""
from __future__ import annotations

import argparse
import json
import sys
import tempfile
import time
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LIMIT = ROOT / "loadout" / "kits" / "limit"
LIVES = {"5m": 300, "1h": 3600}
SUMMARY, REREAD, BIG = 5400, 8000, 100_000
WINDOWS, WARM = (150_000, 200_000, 250_000, 300_000, 400_000, 600_000), (2, 4, 8, 14)
SHARE = 0.5                          # a request that reads back under half of the prompt before it lost the cache (bill.py's rule)

sys.path.insert(0, str(LIMIT / "budget" / "budget.bill"))
import bill  # noqa: E402

PRICES = json.loads((LIMIT / "budget" / "budget.bill" / "prices.json").read_text(encoding="utf-8"))


def tape(path: Path) -> list[dict]:
    """The session's requests in order: {id, model, at, tokens by kind, prompt, cut (a compaction came before it)}. A helper's lines inside a lead's file are left out."""
    rows, turns, by_id, cut = [], [], {}, False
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
                turn = by_id[key] = {"id": key, "model": str(message.get("model") or ""), "at": at, "cut": cut,
                                     "cwd": str(row.get("cwd") or ""), "door": str(row.get("entrypoint") or "?"), **used, "fast": message["usage"].get("speed") == "fast"}
                turns.append(turn)
                cut = False
            turn["output"] = max(turn["output"], used["output"])
    for turn in turns:
        turn["prompt"] = turn["read"] + turn["write_1h"] + turn["write_5m"] + turn["input"]
    return turns


def turn_price(turn: dict) -> dict | None:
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
        rate = turn_price(turn)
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


def played(turns: list[dict], window: int = 0, idle: bool = False, warm: float = 0) -> float:
    """The same requests under one dial, in dollars. With none turned it is the bill itself."""
    total, before, gone = 0.0, None, 0                             # gone: tokens a compaction of this dial took out
    small = turns[0]["prompt"] + SUMMARY
    for turn in turns:
        rate = turn_price(turn)
        if rate is None or turn["cut"]:
            gone = 0
        if rate is None:
            before = turn
            continue
        size, read = turn["prompt"] - gone, max(0, turn["read"] - gone)
        gap = turn["at"] - before["at"] if before and before["at"] and turn["at"] else 0
        same = before and not turn["cut"] and before["model"] == turn["model"]
        held = before["prompt"] - gone if before else 0
        cold = same and lost(before, turn) and gap > LIVES["1h"]
        if warm and same and gap > LIVES["1h"] and held >= BIG:
            pings = min(int(gap // 3300), int(warm * 3600 // 3300))
            total += pings * (held * rate["read"] + 50 * rate["out"] + 100 * rate["in"] * 2) / 1e6
            if cold and gap <= warm * 3600 + 3600:
                read = min(held, size)
        shrink = (idle and same and gap > 3000 and held >= BIG) or (window and same and held >= window)
        if shrink and held > small + REREAD:
            total += (held * rate["read"] + SUMMARY * rate["out"]) / 1e6
            gone += held - small - REREAD
            size, read = turn["prompt"] - gone, 0                  # what is left is written again, whole
        wrote = max(0, size - read)
        per = 1.25 if turn["write_5m"] > turn["write_1h"] else 2.0
        fresh = min(turn["input"], wrote)                         # the part that never went to the cache
        total += (read * rate["read"] + fresh * rate["in"] + (wrote - fresh) * rate["in"] * per + turn["output"] * rate["out"]) / 1e6
        before = turn
    return total


def idle_on(folder: str, seen: dict = {}) -> str:                 # noqa: B006  one answer a folder, kept for the run
    """Idle compaction in the settings a session in `folder` loads: on, off, or unset (Claude Code's own default)."""
    if folder not in seen:
        found = "unset"
        for file in (Path.home() / ".claude/settings.json", Path(folder) / ".claude/settings.json", Path(folder) / ".claude/settings.local.json"):
            try:
                said = json.loads(file.read_text(encoding="utf-8-sig"))
            except (OSError, ValueError):
                continue
            for key in ("autoCompactEnabled", "idleCompaction"):
                if said.get(key) is False:
                    found = "off"
                elif said.get(key) is True and key == "idleCompaction":
                    found = "on"
        seen[folder] = found
    return seen[folder]


def session(path: Path) -> dict | None:
    turns = tape(path)
    if not turns:
        return None
    out = {"path": path.name, "at": turns[0]["at"] or 0, "helper": "subagents" in path.parts, "requests": len(turns), "unpriced": 0, "usd": 0.0,
           "start": 0.0, "grew": 0.0, "again": 0.0, "re-read": 0.0, "output": 0.0, "lost": 0, "lost_idle": 0,
           "life": {}, "dials": {}, "comebacks": [], "cuts": 0, "start_tokens": turns[0]["prompt"], "late5": 0,
           "wrote_1h": sum(t["write_1h"] for t in turns), "wrote_5m": sum(t["write_5m"] for t in turns)}
    before = None
    for turn in turns:
        rate = turn_price(turn)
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
        out["cuts"] += turn["cut"]
        if before and gap > 3600 and before["prompt"] >= BIG:       # came back after the hour: shrunk by then, or not
            paid = (turn["write_1h"] * 2 + turn["write_5m"] * 1.25) * rate["in"] / 1e6
            out["comebacks"].append({"door": turn["door"], "idle": idle_on(turn["cwd"]), "held": before["prompt"], "hours": gap / 3600,
                                     "shrunk": bool(turn["cut"]), "lost": lost(before, turn), "usd": paid})
        before = turn
    out["life"] = {life: at_life(turns, life) for life in LIVES}
    out["dials"] = {"as it was": played(turns), **{f"window {n // 1000}k": played(turns, window=n) for n in WINDOWS},
                    "idle": played(turns, idle=True), "idle + window 300k": played(turns, idle=True, window=300_000),
                    **{f"warm {h}h": played(turns, warm=h) for h in WARM}}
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
    leads = [r for r in order if not r["helper"]]
    cut = max(1, int(len(leads) * .7))
    was = [sum(r["dials"]["as it was"] for r in some) or 1e-9 for some in (leads, leads[:cut], leads[cut:])]
    lines += ["", f"  against the lead sessions as they were (${was[0]:.2f}): all, the older {len(leads[:cut])}, the newer {len(leads[cut:])}"]
    for dial in leads[0]["dials"] if leads else []:
        if dial != "as it was":
            now = [sum(r["dials"][dial] for r in some) for some in (leads, leads[:cut], leads[cut:])]
            lines.append(f"    {dial:20}" + "".join(f"{100 * (n - w) / w:+8.1f}%" for n, w in zip(now, was)))
    back = [c for r in rows for c in r["comebacks"]]
    lines += ["", f"COMEBACKS after an hour or more with {BIG:,} tokens or more: {len(back)}; compactions of any kind: {total('cuts')}"]
    for door, idle in sorted({(c["door"], c["idle"]) for c in back}):
        some = [c for c in back if (c["door"], c["idle"]) == (door, idle)]
        hours, held = sorted(c["hours"] for c in some), sorted(c["held"] for c in some)
        lines.append(f"  started by {door}, idle compaction {idle}: {len(some)}, of them shrunk in time {sum(c['shrunk'] for c in some)}, "
                     f"written again whole {sum(c['lost'] for c in some)} (${sum(c['usd'] for c in some if c['lost']):.2f}); "
                     f"median {held[len(held) // 2]:,} tokens, {hours[len(hours) // 2]:.1f} h away")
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
    def step(n, second, read, wrote, out=10, model="claude-opus-5-5", **more):
        rows.append({"type": "assistant", "timestamp": datetime.fromtimestamp(1.7e9 + second).astimezone().isoformat(),
                     "message": {"id": f"m{n}", "model": model, "usage": {"input_tokens": 0, "output_tokens": out,
                                 "cache_read_input_tokens": read, "cache_creation_input_tokens": wrote,
                                 "cache_creation": {"ephemeral_1h_input_tokens": wrote}}}, **more})
    step(1, 0, 0, 10000)
    step(2, 10, 10000, 1000)
    step(3, 20, 11000, 1000)
    step(4, 20 + 600, 12000, 1000)                                                             # ten minutes later, the hour cache held
    step(5, 620 + 7200, 0, 14000)                                                              # two hours: gone under both
    file = folder / "a.jsonl"
    file.write_text("\n".join(json.dumps(r) for r in rows) + "\nnot json\n", encoding="utf-8")
    got = session(file)
    bad += [f"lost {got['lost']}/{got['lost_idle']}, not 1/1"] * ((got["lost"], got["lost_idle"]) != (1, 1))
    bad += ["the causes do not add up to the bill"] * (abs(sum(got[k] for k in ("start", "grew", "again", "re-read", "output")) - got["usd"]) > 1e-9)
    five = ((10000 + 1000 + 1000 + 13000 + 14000) * 4 * 1.25 + 21000 * .2 + 50 * 20) / 1e6
    hour = ((10000 + 1000 + 1000 + 1000 + 14000) * 4 * 2 + 33000 * .2 + 50 * 20) / 1e6
    bad += [f"5m {got['life']['5m']} not {five}"] * (abs(got["life"]["5m"] - five) > 1e-9)
    bad += [f"1h {got['life']['1h']} not {hour}"] * (abs(got["life"]["1h"] - hour) > 1e-9)
    bad += ["no dial turned is not the bill"] * (abs(got["dials"]["as it was"] - got["usd"]) > 1e-9)
    bad += ["a dial moved a session too small for it"] * (len({round(v, 9) for v in got["dials"].values()}) != 1)
    rows.clear()
    step(1, 0, 0, 20000, entrypoint="cli")
    step(2, 60, 20000, 380000, entrypoint="cli")
    step(3, 60 + 7200, 0, 401000, entrypoint="cli")
    step(4, 7300, 401000, 1000, entrypoint="cli")
    file.write_text("\n".join(json.dumps(r) for r in rows), encoding="utf-8")
    big = session(file)
    small, was = 20000 + SUMMARY + REREAD, big["usd"]
    idle = ((20000 + 380000) * 8 + 20000 * .2 + 400000 * .2 + SUMMARY * 20 + (small + 1000) * 8 + (small + 1000) * .2 + 1000 * 8 + 40 * 20) / 1e6
    bad += [f"idle {big['dials']['idle']} not {idle}"] * (abs(big["dials"]["idle"] - idle) > 1e-9)
    warm = ((20000 + 380000) * 8 + 20000 * .2 + 2 * (400000 * .2 + 50 * 20 + 100 * 8) + 400000 * .2 + 1000 * 8 + 401000 * .2 + 1000 * 8 + 40 * 20) / 1e6
    bad += [f"warm {big['dials']['warm 2h']} not {warm}"] * (abs(big["dials"]["warm 2h"] - warm) > 1e-9)
    bad += ["idle or warm did not beat paying again"] * (not max(idle, warm) < was)
    bad += [f"comebacks {big['comebacks']}"] * ([(c["door"], c["shrunk"], c["lost"]) for c in big["comebacks"]] != [("cli", False, True)])
    bad += ["the report broke"] * ("WHERE IT WENT" not in "\n".join(report([got, big])))
    for item in bad:
        print("  " + item)
    print("REWIND FAILED" if bad else "REWIND OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main())
