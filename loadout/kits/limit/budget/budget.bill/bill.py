"""The bill of one finished session, read from its transcript: tokens by kind, turn by turn, what hooks added, and
what each model cost.

    python bill.py <transcript.jsonl> [<transcript.jsonl> ...] [--turns] [--usd-in X --usd-out Y] [--prices <file>]
    Stop hook:  python -S -B .claude/hooks/bill.py --receipt <tracked/file.csv>     (install.py <repo> --receipt <file>)
    python bill.py --ledger [<file.csv>]        the rows read back, one line a preset (default workshop/bench/sessions.csv)

--receipt writes one row a session (date, session, preset, prompts, requests, usd, peak, breaks, cache_hit) into a
file of the workspace, rewritten in place at each Stop; silent, exits 0 always (receipt_hook). Kept in git, the rows
outlive a cloud container, so what real long sessions cost can be read beside the bench (2026-12-18).

Prints: the four kinds of token summed over every request (cache read, cache written for 1 hour and for 5
minutes, input, output), the same for helpers (sidechain requests, and the transcripts in the subagents/ folder
beside this one), what the session's running total holds beyond every request line (a /compact's own model call),
the cost in units of the input price (a cache read 0.1, a 5-minute write 1.25, a 1-hour write 2: Anthropic's
prompt-caching page), the turn where the context grew most (with the largest tool result that came before it), every turn where the cache broke (a request that read
under half of the prompt the request before it held, on the same model, when that prompt held 2,000 tokens or
more), and the bytes each hook put into the session.
The priced total is also split by model and by the tool each request called (shares).
Added: dollars per model, from prices.json beside this file (or --prices). A model is priced only under its own
name: the table's name, with nothing after it but a date (`-20261001`) or a bracket (`[1m]`). Haiku 5.5 takes its
higher tier when a request's prompt is over 100,000 tokens. Any other model, and a request in fast mode, has no
row: its tokens are listed, the total is marked INCOMPLETE and the exit code is 1. Nothing is estimated. With
--usd-in and --usd-out (per million tokens, flat, every request alike) those prices are used instead.
Carries the cache-hit line (cache read over all input-side tokens, every request once, helpers included, lead alone beside it) from spend.cachehit (folded 2026-12-18).
Carries prices.json's age check (STALE over 30 days) from spend.rates (folded 2026-12-18).
Carries `prompts N, requests M` (a one-prompt session is prompts 1; hook notes and sidechains are not prompts) from spend.receipt (folded 2026-12-18).
Carries the five biggest tool outputs by bytes from meter.outputs (folded 2026-12-18). Cost: the same, one pass over the transcript.
Several transcripts in one run are one bill: a request (message id) that is in two of them is counted once.
A running total written before the session's last request is a snapshot, not the total (a live session): it is not
used, and the report says so (2026-11-28: its 'unseen' had gone negative by 15.1 dollars on a live session).
Reads a session transcript and a stream-json one (`claude -p --output-format stream-json`). Not counted: what
server tools (web search, web fetch) are billed a call. Standard library only.
"""

from __future__ import annotations

import datetime
import io
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
KINDS = ("read", "write_1h", "write_5m", "input", "output")
UNITS = {"read": 0.1, "write_1h": 2.0, "write_5m": 1.25, "input": 1.0}
REQUEST_KINDS = ("input", "output", "cache_read", "cache_write_5m", "cache_write_1h")
BREAK_SHARE = 0.50        # a request that reads back less than this share of the prompt before it (same model) broke the cache
PRICES_MAX_DAYS = 30      # prices.json older than this is flagged STALE (carried from spend.rates)
BREAK_FLOOR = 2000        # ... when that prompt was at least this many tokens: a tiny first exchange breaks nothing
TOOLS_SHOWN = 8           # tool lines in the report; the rest are summed into one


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


def price_of(prices: dict, model: str) -> dict | None:
    """The table's row for exactly this model: its name, then nothing but a date or a bracket. `claude-opus-5-9` is
    not `claude-opus-5`, and a request in fast mode (its model ends in ` fast`) has no row."""
    for name, rate in prices["models"].items():
        if re.fullmatch(re.escape(name) + r"(-\d{8})?(\[[^\]]*\])?", str(model)):
            return rate
    return None


def cost(prices: dict, one: dict) -> dict | None:
    """Dollars by kind for one request (REQUEST_KINDS), or None when the table has no row for its model. A prompt
    (input, cache read and write) over the row's `over` tier (Haiku 5.5: 100,000 tokens) is priced at that tier, whole."""
    rate = price_of(prices, one["model"])
    if rate is None:
        return None
    prompt = one["input"] + one["cache_read"] + one["cache_write_5m"] + one["cache_write_1h"]
    over = rate.get("over")
    if over and prompt > over["prompt_tokens"]:
        rate = over
    per = {"input": rate["in"], "output": rate["out"], "cache_read": rate["read"],
           "cache_write_5m": rate["in"] * prices["write_5m_times_input"], "cache_write_1h": rate["in"] * prices["write_1h_times_input"]}
    return {kind: one[kind] * per[kind] / 1e6 for kind in REQUEST_KINDS}


def requests_in(text: str, billed: set | None = None) -> list[dict]:
    """Every request in transcript text once, in order: {id, model, helper, tools (the names it called), and its tokens by REQUEST_KINDS}.
    A message id that repeats (one line a content block) is counted once, at its largest output count; a stream-json
    line carries a message's output count at its start, and its message_delta the final one. Given `billed` (the ids
    counted earlier in the run), a request already in it is left out and the rest are added to it (see fresh)."""
    seen, late, current, called = {}, {}, None, {}
    names, biggest, after = {}, None, {}          # the largest lead tool result since the last request (budget.plot's)
    for line in text.split("\n"):
        if '"usage"' not in line and '"tool_result"' not in line:
            continue
        try:
            event = json.loads(line)
        except ValueError:
            continue
        body = (event.get("message") or {}).get("content")
        for block in body if isinstance(body, list) and not event.get("isSidechain") else []:
            if isinstance(block, dict) and block.get("type") == "tool_use":
                names[block.get("id")] = block.get("name", "?")
            elif isinstance(block, dict) and block.get("type") == "tool_result":
                c = block.get("content")
                size = len(c) if isinstance(c, str) else sum(len(x.get("text", "")) for x in c or [] if isinstance(x, dict))
                if biggest is None or size >= biggest[1]:
                    biggest = (names.get(block.get("tool_use_id"), "?"), size)
        streamed = (event.get("event") if event.get("type") == "stream_event" else None) or {}
        current = (streamed.get("message") or {}).get("id", current)
        if streamed.get("type") == "message_delta":
            late[current] = max(late.get(current, 0), tally(streamed.get("usage") or {})["output"])
        message = event.get("message") or {}
        used = message.get("usage")
        if event.get("type") != "assistant" or not isinstance(used, dict):
            continue
        turn = tally(used)
        if not any(turn.values()):
            continue                                          # no tokens: a notice, not a request
        key = message.get("id") or f"no id {len(seen)}"
        if key not in after and not event.get("isSidechain"):
            after[key], biggest = biggest, None
        for block in body if isinstance(body, list) else []:      # one line a content block, so the calls are gathered by id
            if isinstance(block, dict) and block.get("type") == "tool_use":
                called.setdefault(key, {})[block.get("id")] = block.get("name", "?")
        one = {"id": key, "model": (message.get("model") or "") + (" fast" if used.get("speed") == "fast" else ""),
               "helper": bool(event.get("isSidechain")),
               "input": turn["input"], "output": turn["output"], "cache_read": turn["read"],
               "cache_write_5m": turn["write_5m"], "cache_write_1h": turn["write_1h"]}
        if key not in seen or one["output"] >= seen[key]["output"]:
            seen[key] = one
    for key, one in seen.items():
        one["output"] = max(one["output"], late.get(key, 0))
        one["after"] = after.get(key)
        one["tools"] = list(called.get(key, {}).values())
    found = list(seen.values())
    return fresh(found, billed) if billed is not None else found


def requests(path: Path, billed: set | None = None) -> list[dict]:
    """requests_in for a transcript file."""
    return requests_in(Path(path).read_text(encoding="utf-8", errors="replace"), billed)


def fresh(found: list[dict], billed: set) -> list[dict]:
    """The requests of `found` not yet in `billed`, which this call adds to it: one run's transcripts bill a request
    once. A message without an id is never shared between files (its id is only unique within its own file)."""
    new = [one for one in found if one["id"].startswith("no id ") or one["id"] not in billed]
    billed.update(one["id"] for one in new if not one["id"].startswith("no id "))
    return new


def turn_of(one: dict) -> dict:
    """A request as read() keeps it: its tokens under the kind names of KINDS, and its model."""
    return {"read": one["cache_read"], "write_1h": one["cache_write_1h"], "write_5m": one["cache_write_5m"],
            "input": one["input"], "output": one["output"], "model": one["model"], "after": one.get("after")}


def read(path: Path, nested: bool = False, billed: set | None = None) -> dict:
    """Every request once (see requests_in), in order, with a message id counted once across the files that share
    `billed`; hooks by event and command; the last running total, by model, which counts a /compact's call no request
    line holds; and the helpers in subagents/ beside the transcript (not those of a helper: nested=True)."""
    billed = set() if billed is None else billed
    text = Path(path).read_text(encoding="utf-8", errors="replace")
    hooks, compactions, state, state_at, last_request = {}, 0, {}, -1, -1
    prompts, names, outputs = 0, {}, []
    for index, line in enumerate(text.splitlines()):
        try:
            event = json.loads(line)
        except ValueError:
            continue
        if event.get("type") == "assistant" and isinstance((event.get("message") or {}).get("usage"), dict):
            last_request = index                              # the running total must be written after this line
        body = (event.get("message") or {}).get("content")
        blocks = [b for b in body if isinstance(b, dict)] if isinstance(body, list) else []
        if (event.get("type") == "user" and not event.get("isSidechain") and not event.get("isMeta")
                and (isinstance(body, str) or not any(b.get("type") == "tool_result" for b in blocks))):
            prompts += 1                                      # a typed prompt, not a tool result or a hook's note
        for b in blocks:
            if b.get("type") == "tool_use":
                names[b.get("id")] = b.get("name", "?")
            elif b.get("type") == "tool_result":
                raw = b.get("content")
                said = raw if isinstance(raw, str) else "".join(x.get("text", "") for x in raw or [] if isinstance(x, dict))
                outputs.append((len(said.encode("utf-8")), names.get(b.get("tool_use_id"), "?")))
        note = event.get("attachment") or {}
        if str(note.get("type", "")).startswith("hook_") and "error" not in note["type"]:
            # what entered the session is `content`; a PreToolUse decision is JSON on stdout with content "" and enters
            # nothing (seen 2026-11-25: 10 such hooks were billed 3,596 bytes they never added)
            said = note["content"] if "content" in note else (note.get("stdout") or "")
            said = "\n".join(said) if isinstance(said, list) else str(said)
            key = (note.get("hookName", "?"), note.get("command", ""), said.split(":")[0][:30].strip())
            count, size = hooks.get(key, (0, 0))
            hooks[key] = (count + 1, size + len(said.encode("utf-8")))
        compactions += event.get("subtype") == "compact_boundary"
        if isinstance(event.get("modelUsage"), dict):
            state, state_at = {model: tally(used) for model, used in event["modelUsage"].items()}, index
    seen = requests_in(text)
    own = fresh(seen, billed)
    # The glob reaches every depth, so a helper read here does not look for helpers of its own: counted once.
    subs = [] if nested else [read(sub, True, billed) for sub in sorted(Path(path).with_suffix("").glob("subagents/**/agent-*.jsonl"))]
    everything = seen + [one for sub in subs for one in sub["seen"]]
    helpers = add([turn_of(one) for one in own if one["helper"]] + [sub["helpers"] for sub in subs] +
                  [turn for sub in subs for turn in sub["turns"]])
    counted = add([turn_of(one) for one in everything])
    total = add(list(state.values())) if state else None
    # A running total written before the last request is a snapshot of an earlier moment (a live session: seen 2026-11-28,
    # the last cost-state 178 lines before the last request, 15.1 dollars of its "unseen" went negative). It is not the
    # session's total, so nothing is taken from it. A total that holds fewer tokens than the requests does the same.
    stale = total is not None and (state_at < last_request or any(total[kind] < counted[kind] for kind in KINDS))
    if stale:
        total, state = None, {}
    unseen_requests = []
    for model, used in state.items():
        mine = add([turn_of(one) for one in everything if one["model"] == model])
        rest = {kind: used[kind] - mine[kind] for kind in KINDS}
        if any(rest.values()):
            unseen_requests.append({"model": model, "input": rest["input"], "output": rest["output"], "cache_read": rest["read"],
                                    "cache_write_5m": rest["write_5m"], "cache_write_1h": rest["write_1h"]})
    return {"prompts": prompts, "outputs": sorted(outputs, reverse=True)[:5] + [o for sub in subs for o in sub["outputs"]],
            "turns": [turn_of(one) for one in own if not one["helper"]], "sides": [turn_of(one) for one in own if one["helper"]],
            "helpers": helpers, "hooks": hooks, "subagents": len(subs), "compactions": compactions,
            "unseen": total and {kind: total[kind] - counted[kind] for kind in KINDS}, "unseen_requests": unseen_requests,
            "stale_total": stale or any(sub["stale_total"] for sub in subs),
            "requests": own + [one for sub in subs for one in sub["requests"]], "seen": everything}


def merge_bills(bills: list[dict]) -> dict:
    """Several reads (one run's transcripts) as one bill: their turns in order, and the sums of the rest."""
    out = {"prompts": 0, "outputs": [], "turns": [], "sides": [], "helpers": add([]), "hooks": {}, "subagents": 0, "compactions": 0, "unseen": None,
           "unseen_requests": [], "stale_total": False, "requests": [], "seen": []}
    for bill in bills:
        out["prompts"] += bill["prompts"]
        out["outputs"] = sorted(out["outputs"] + bill["outputs"], reverse=True)[:5]
        out["turns"] += bill["turns"]
        out["sides"] += bill["sides"]
        out["helpers"] = add([out["helpers"], bill["helpers"]])
        for key, (count, size) in bill["hooks"].items():
            had = out["hooks"].get(key, (0, 0))
            out["hooks"][key] = (had[0] + count, had[1] + size)
        out["subagents"] += bill["subagents"]
        out["compactions"] += bill["compactions"]
        out["unseen_requests"] += bill["unseen_requests"]
        out["stale_total"] = out["stale_total"] or bill["stale_total"]
        out["requests"] += bill["requests"]
        out["seen"] += bill["seen"]
        if bill["unseen"] is not None:
            out["unseen"] = add([out["unseen"] or add([]), bill["unseen"]])
    return out


def priced(bill: dict, prices: dict) -> dict:
    """What the bill costs at the table's rows: dollars, and the tokens of each model the table has no row for."""
    usd, unpriced = 0.0, {}
    for one in bill["requests"] + bill["unseen_requests"]:
        spent = cost(prices, one)
        if spent is None:
            unpriced[one["model"]] = unpriced.get(one["model"], 0) + sum(one[kind] for kind in REQUEST_KINDS)
        else:
            usd += sum(spent.values())
    return {"usd": usd, "unpriced": unpriced}


def shares(bill: dict, prices: dict) -> list[str]:
    """The priced total split two ways: by model, and by the tool each request called. A request that called several
    gives each call an equal part, so the tool lines add up to the total; requests with no tool, and what only the
    running total holds, have their own lines. This is what the calling requests cost, not what carrying a tool's
    result cost later."""
    models, tools = {}, {}                                     # name -> [dollars, requests or calls, not priced]
    for one in bill["requests"] + bill["unseen_requests"]:
        spent = cost(prices, one)
        usd = sum(spent.values()) if spent else 0.0
        called = one.get("tools", [])
        none = "(no tool called)" if "tools" in one else "(no request line)"
        row = models.setdefault(one["model"], [0.0, 0, 0])
        row[0], row[1], row[2] = row[0] + usd, row[1] + 1, row[2] + (spent is None)
        for name in called or [none]:
            row = tools.setdefault(name, [0.0, 0, 0])
            row[0], row[1] = row[0] + usd / max(len(called), 1), row[1] + 1
        for name in set(called or [none]):
            tools[name][2] += spent is None

    def line(kind: str, name: str, row: list, unit: str, joined: str) -> str:
        return (f"{kind} {name}: ${row[0]:.4f}{joined}{row[1]} {unit}{'s' * (row[1] != 1)}"
                + (f", {row[2]} request{'s' * (row[2] != 1)} not priced" if row[2] else ""))
    most = lambda item: (-item[1][0], item[0])
    ranked = sorted(tools.items(), key=most)
    out = [line("model", name, row, "request", " in ") for name, row in sorted(models.items(), key=most)]
    out += [line("by tool", name, row, "request" if name.startswith("(") else "call", ", ") for name, row in ranked[:TOOLS_SHOWN]]
    rest = ranked[TOOLS_SHOWN:]
    if rest:
        out.append(f"by tool ({len(rest)} others): ${sum(row[0] for _, row in rest):.4f}")
    return out


def held(turn: dict) -> int:
    return turn["read"] + turn["write_1h"] + turn["write_5m"] + turn["input"]


def units(total: dict, out_ratio: float = 0.0) -> float:
    return sum(total[kind] * rate for kind, rate in UNITS.items()) + total["output"] * out_ratio


def cache_breaks(turns: list[dict]) -> list[int]:
    """The requests (numbered from 1) that broke the cache: each read back under BREAK_SHARE of the prompt the last
    request on its own model held, when that prompt held at least BREAK_FLOOR tokens."""
    before, broke = {}, []
    for number, turn in enumerate(turns, 1):
        prior = before.get(turn["model"])
        if prior is not None and prior >= BREAK_FLOOR and turn["read"] < BREAK_SHARE * prior:
            broke.append(number)
        before[turn["model"]] = held(turn)
    return broke


def cache_hit(rows: list[dict]) -> tuple[int, int]:
    """(tokens read from cache, all input-side tokens: input + cache read + cache written) over `rows` (requests)."""
    got = sum(r["cache_read"] for r in rows)
    return got, got + sum(r["input"] + r["cache_write_5m"] + r["cache_write_1h"] for r in rows)


def report(bill: dict, usd_in: float = 0.0, usd_out: float = 0.0, every: bool = False, prices: dict | None = None,
           today: datetime.date | None = None) -> list[str]:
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
    if bill.get("stale_total"):
        lines.append("running total not used: it was written before the last request (or holds less than the requests); "
                     "the requests are the bill, and a /compact's call, if any, is not counted")
    lines.append(f"prompts {bill.get('prompts', 0)}, requests {len(turns)} (a long session of one prompt is prompts 1)")
    got, whole = cache_hit(bill.get("requests") or [])
    lead = cache_hit([one for one in bill.get("requests") or [] if not one["helper"]])
    if whole:
        lines.append(f"cache hit: {100 * got / whole:.1f}% of input-side tokens came from cache ({got:,} of {whole:,}; every request "
                     f"counted once, helpers included; lead alone {100 * lead[0] / max(lead[1], 1):.1f}%)")
    lines.append(f"input side in units of the input price: {units(total):,.0f} (a token read from cache 0.1, written 1.25 or 2)")
    if usd_in and usd_out:
        both = add([total, bill["helpers"]] + [unseen] * bool(unseen))
        dollars = (units(both) * usd_in + both["output"] * usd_out) / 1e6
        lines.append(f"at the prices given (helpers priced as the lead, which is wrong when they run another model): ${dollars:.4f}")
    elif prices is not None:
        got = priced(bill, prices)
        try:
            days = ((today or datetime.date.today()) - datetime.date.fromisoformat(str(prices["read_on"]))).days
            lines.append(f"prices.json is {days} days old (limit {PRICES_MAX_DAYS})" +
                         (": STALE, check the table against Anthropic's price list" if days > PRICES_MAX_DAYS else ""))
        except (KeyError, ValueError):
            lines.append("prices.json has no readable read_on date: its age is not known")
        lines.append(f"dollars at prices.json ({prices['read_on']}; {prices['unit']}), each model at its own row: ${got['usd']:.4f}"
                     + (" (INCOMPLETE: some tokens are not priced, below)" if got["unpriced"] else ""))
        lines += [f"not priced, no row in the table for {model!r}: {tokens:,} tokens" for model, tokens in got["unpriced"].items()]
        lines += shares(bill, prices)
    else:
        lines.append("dollars: not computed (give --usd-in and --usd-out, or a prices file)")
    grew = [(held(turn) - held(turns[i]), i + 2) for i, turn in enumerate(turns[1:])]
    if grew:
        most, at = max(grew)
        came = turns[at - 1].get("after")
        lines.append(f"largest growth: request {at} held {most:,} tokens more than the one before it"
                     + (f", after a {came[0]} result of {came[1]:,} characters" if came else ""))
    lines += [f"biggest tool output: {size:,} bytes {tool}" for size, tool in bill.get("outputs") or []]
    lines.append("cache broke at request: " + (", ".join(map(str, cache_breaks(turns))) or "never"))
    for (name, command, starts), (count, size) in sorted(bill["hooks"].items(), key=lambda item: -item[1][1]):
        lines.append(f"hook {name} {command} '{starts}': {count} times, {size:,} bytes into the session")
    if every:
        lines += [f"  {i + 1}: " + " ".join(f"{kind} {turn[kind]}" for kind in KINDS) for i, turn in enumerate(turns)]
    return lines


RECEIPT_HEADER = "date,session,preset,prompts,requests,usd,peak,breaks,cache_hit"


def receipt_row(transcript: Path, top: Path, session: str) -> str:
    """One finished session as a CSV row: the date, the session id's first 8 characters, the workspace's preset (the
    first line of .claude/preset.txt), prompts, requests, dollars at prices.json (empty when a model has no row),
    the largest context one request held, cache breaks, and the share of input-side tokens read from cache."""
    bill = read(transcript)
    try:
        preset = ((top / ".claude" / "preset.txt").read_text(encoding="utf-8").splitlines() or [""])[0].strip()
    except OSError:
        preset = ""
    try:
        cost_of = priced(bill, json.loads((HERE / "prices.json").read_text(encoding="utf-8")))
        usd = "" if cost_of["unpriced"] else f"{cost_of['usd']:.4f}"
    except (OSError, ValueError):
        usd = ""
    got, whole = cache_hit(bill.get("requests") or [])
    fields = [datetime.date.today().isoformat(), session[:8], preset, bill["prompts"], len(bill["turns"]), usd,
              max((held(t) for t in bill["turns"]), default=0), len(cache_breaks(bill["turns"])),
              f"{got / whole:.3f}" if whole else ""]
    return ",".join(str(f).replace(",", " ").replace("\n", " ") for f in fields)


def other_work(top: Path, out: Path) -> bool:
    """True when the workspace has uncommitted changes besides `out`, or is no git repo (nothing to keep clean).
    The row is rebuilt from the whole transcript at every Stop, so a skipped write loses nothing: it rides along
    with the next work that is committed. A session that changes nothing writes no row (2026-12-18: a row
    rewritten every turn left the tree dirty after every reply)."""
    import subprocess
    try:
        env = {k: v for k, v in __import__("os").environ.items() if not k.startswith("GIT_")}   # a git hook's GIT_DIR names another repo
        done = subprocess.run(["git", "-C", str(top), "status", "--porcelain", "-uall"], capture_output=True, text=True, timeout=20, env=env)
    except (OSError, subprocess.SubprocessError):
        return True
    root = subprocess.run(["git", "-C", str(top), "rev-parse", "--show-toplevel"], capture_output=True, text=True, timeout=20, env=env)
    if done.returncode != 0 or root.returncode != 0 or not root.stdout.strip():
        return True
    try:
        mine = out.relative_to(Path(root.stdout.strip()).resolve()).as_posix()   # porcelain paths are from the root
    except ValueError:
        return True
    return any(line[3:].strip('"') != mine for line in done.stdout.splitlines() if line.strip())


def ledger(path: Path) -> list[str]:
    """The --receipt rows read back (`bill.py --ledger FILE`): one line a preset, most sessions first, with sessions,
    the median and total dollars of the priced ones, the median largest context, cache breaks a session and the
    median cache-hit share. A row of another shape (an older header's) is counted as skipped, never guessed."""
    import statistics
    if not Path(path).is_file():
        return [f"no ledger at {path}: wire it with budget.bill's install.py <repo> --receipt <file>"]
    by, skipped = {}, 0
    names = RECEIPT_HEADER.split(",")
    for line in Path(path).read_text(encoding="utf-8").splitlines()[1:]:
        cells = line.split(",")
        if len(cells) != len(names):
            skipped += bool(line.strip())
            continue
        row = dict(zip(names, cells))
        try:
            by.setdefault(row["preset"] or "(none)", []).append(
                {"usd": float(row["usd"]) if row["usd"] else None, "peak": int(row["peak"]), "breaks": int(row["breaks"]),
                 "hit": float(row["cache_hit"]) if row["cache_hit"] else None})
        except ValueError:
            skipped += 1
    total = sum(map(len, by.values()))
    out = [f"{path}: {total} session{'s' * (total != 1)}" +(f", {skipped} row{'s' * (skipped != 1)} skipped (another shape)" if skipped else "")]
    for preset, rows in sorted(by.items(), key=lambda kv: (-len(kv[1]), kv[0])):
        usd = [r["usd"] for r in rows if r["usd"] is not None]
        hits = [r["hit"] for r in rows if r["hit"] is not None]
        out.append(f"  {preset}: {len(rows)} session{'s' * (len(rows) != 1)}; "
                   + (f"median ${statistics.median(usd):.2f} ({len(usd)} priced), total ${sum(usd):.2f}; " if usd else "no priced row; ")
                   + f"median peak {statistics.median(r['peak'] for r in rows):,.0f} tokens; "
                   + f"breaks {sum(r['breaks'] for r in rows) / len(rows):.1f} a session"
                   + (f"; median cache hit {statistics.median(hits):.1%}" if hits else ""))
    return out


def receipt_hook(event_text: str, to: str) -> int:
    """Stop hook (`--receipt FILE`): write this session's row into FILE (relative to the workspace), or rewrite the
    row it wrote at an earlier Stop (same session column), so a session is one line however many turns it has.
    FILE is meant to be tracked (a cloud session keeps only what is pushed; mark it merge=union in .gitattributes).
    Silent, and exits 0 on every path: a broken event, no transcript, a path outside the workspace."""
    try:
        event = json.loads(event_text)
        top = Path(event.get("cwd") or ".").resolve()
        out = (top / to).resolve()
        transcript = Path(event["transcript_path"])
        if top not in out.parents or not transcript.is_file() or not other_work(top, out):
            return 0
        row = receipt_row(transcript, top, str(event.get("session_id") or ""))
        lines = out.read_text(encoding="utf-8").splitlines() if out.is_file() else []
        lines[:1 if lines and lines[0].startswith("date,") else 0] = [RECEIPT_HEADER]
        mine = [i for i, x in enumerate(lines) if i and x.split(",")[1:2] == row.split(",")[1:2]]
        if mine:
            lines[mine[-1]] = row
        else:
            lines.append(row)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        pass
    return 0


def selftest() -> int:
    """Planted: a request written over two lines (counted once, at its larger output), a cache break, a model the
    table has no row for (INCOMPLETE, exit 1), the same request in two transcripts (one bill counts it once), the
    exact-name rule for prices, and Haiku 5.5's higher tier over 100,000 prompt tokens."""
    import tempfile
    prices = json.loads((HERE / "prices.json").read_text(encoding="utf-8"))
    def line(mid: str, model: str, out: int, read: int = 0, wrote: int = 0) -> str:
        return json.dumps({"type": "assistant", "message": {"id": mid, "model": model, "content": [], "usage": {
            "input_tokens": 10, "output_tokens": out, "cache_read_input_tokens": read,
            "cache_creation_input_tokens": wrote, "cache_creation": {"ephemeral_5m_input_tokens": 0}}}})
    bad = []
    with tempfile.TemporaryDirectory(prefix="bill-test-", ignore_cleanup_errors=True) as tmp:
        priced_only = Path(tmp) / "a.jsonl"
        priced_only.write_text("\n".join([line("m1", "claude-opus-5-5", 100, wrote=10_000),
                                          line("m1", "claude-opus-5-5", 200, wrote=10_000),
                                          line("m2", "claude-opus-5-5", 50, read=10_000),
                                          line("m3", "claude-opus-5-5", 5, read=100)]), encoding="utf-8")
        both = Path(tmp) / "b.jsonl"
        both.write_text(priced_only.read_text(encoding="utf-8") + "\n" + line("m4", "claude-opus-5-9", 7), encoding="utf-8")
        text = "\n".join(report(read(priced_only), prices=prices))
        for want in ("requests 3:", "output 255", "write_1h 10,000", "cache broke at request: 3"):
            bad += [f"the bill does not say {want!r}"] * (want not in text)
        bad += ["a priced session was marked INCOMPLETE"] * ("INCOMPLETE" in text)
        # budget.plot folded in (2026-12-16): the largest growth names the tool result that came before it
        call = json.dumps({"type": "assistant", "message": {"id": "t1", "model": "claude-opus-5-5", "content": [
            {"type": "tool_use", "id": "u1", "name": "Read"}], "usage": {"input_tokens": 10, "output_tokens": 5}}})
        back = json.dumps({"type": "user", "message": {"role": "user", "content": [
            {"type": "tool_result", "tool_use_id": "u1", "content": "x" * 4000}]}})
        grown = Path(tmp) / "g.jsonl"
        ask = json.dumps({"type": "user", "message": {"role": "user", "content": "go"}})
        meta = json.dumps({"type": "user", "isMeta": True, "message": {"role": "user", "content": "hook note"}})
        grown.write_text("\n".join([ask, meta, call, back, line("t2", "claude-opus-5-5", 5, read=9_000)]), encoding="utf-8")
        text = "\n".join(report(read(grown), prices=prices))
        bad += [f"the largest growth does not name the Read result before it: {text!r}"] * (
            "after a Read result of 4,000 characters" not in text)
        # folded 2026-12-18: cache-hit line, prices age, prompts vs requests, biggest tool outputs
        import datetime
        quiet = "\n".join(report(read(grown), prices=prices, today=datetime.date.fromisoformat(prices["read_on"]) + datetime.timedelta(days=31)))
        bad += [f"no stale-prices line at 31 days: {quiet!r}"] * ("prices.json is 31 days old (limit 30): STALE" not in quiet)
        text = "\n".join(report(read(grown), prices=prices, today=datetime.date.fromisoformat(prices["read_on"])))
        bad += ["a fresh price table was called stale"] * ("STALE" in text)
        bad += [f"cache-hit line wrong (9,000 of 9,010 plus 10 earlier): {text!r}"] * ("cache hit: 99.8% of input-side tokens came from cache (9,000 of 9,020" not in text)
        bad += [f"prompts/requests line wrong: {text!r}"] * ("prompts 1, requests 2" not in text)
        bad += [f"biggest tool output not listed: {text!r}"] * ("4,000 bytes Read" not in text)
        # dollars by model and by tool (2026-01-01): one request over two lines calls two tools; their shares add up
        def use(mid: str, model: str, out: int, *tools: str) -> str:
            return json.dumps({"type": "assistant", "message": {"id": mid, "model": model, "usage": {"input_tokens": 0, "output_tokens": out},
                               "content": [{"type": "tool_use", "id": f"{mid}-{t}", "name": t} for t in tools]}})
        shares = Path(tmp) / "s.jsonl"
        shares.write_text("\n".join([use("s1", "claude-opus-5-5", 1000, "Bash"), use("s1", "claude-opus-5-5", 1000, "Read"),
                                     use("s2", "claude-opus-5-5", 3000, "Read"), use("s3", "claude-haiku-5-5", 2000),
                                     use("s4", "claude-opus-5-9", 50, "Edit")]), encoding="utf-8")
        text = "\n".join(report(read(shares), prices=prices))
        opus, haiku = price_of(prices, "claude-opus-5-5")["out"] / 1e6, price_of(prices, "claude-haiku-5-5")["out"] / 1e6
        for want in (f"model claude-opus-5-5: ${4000 * opus:.4f} in 2 requests", f"model claude-haiku-5-5: ${2000 * haiku:.4f} in 1 request",
                     f"by tool Read: ${3500 * opus:.4f}, 2 calls", f"by tool Bash: ${500 * opus:.4f}, 1 call",
                     f"by tool (no tool called): ${2000 * haiku:.4f}", "by tool Edit: $0.0000, 1 call, 1 request not priced"):
            bad += [f"the shares do not say {want!r}: {text!r}"] * (want not in text)
        billed = set()
        text = "\n".join(report(merge_bills([read(priced_only, billed=billed), read(both, billed=billed)]), prices=prices))
        bad += ["a request in two transcripts was counted twice"] * ("requests 4:" not in text)
        bad += ["a model with no row was not marked INCOMPLETE"] * ("INCOMPLETE" not in text)
        import contextlib
        with contextlib.redirect_stdout(io.StringIO()):
            codes = (main([str(priced_only)]), main([str(both)]))
        gone = io.StringIO()
        with contextlib.redirect_stdout(gone):
            code = main([str(priced_only), "--prices", str(Path(tmp) / "nope.json")])
        bad += [f"a missing prices.json was not named plainly: {gone.getvalue()!r}"] * (
            code != 2 or "prices.json is missing" not in gone.getvalue() or "--usd-in" not in gone.getvalue())
        bad += [f"exit codes {codes}, not (0, 1)"] * (codes != (0, 1))
        # --receipt (2026-12-18): one row a session at Stop, rewritten in place, into a tracked file
        top = Path(tmp) / "repo"
        (top / ".claude").mkdir(parents=True)
        (top / ".claude" / "preset.txt").write_text('spark-long\n["GHM_START"]\n["promptCacheTtl"]\n', encoding="utf-8")
        event = lambda sid, path: json.dumps({"hook_event_name": "Stop", "cwd": str(top), "session_id": sid, "transcript_path": str(path)})
        out = top / "bench" / "sessions.csv"
        for sid, path in (("sess-one-abcdef", grown), ("sess-one-abcdef", priced_only), ("sess-two", grown)):
            with contextlib.redirect_stdout(io.StringIO()) as said:
                code = receipt_hook(event(sid, path), "bench/sessions.csv")
            bad += [f"--receipt spoke or failed: {code} {said.getvalue()!r}"] * (code != 0 or said.getvalue() != "")
        rows = out.read_text(encoding="utf-8").splitlines() if out.is_file() else []
        bad += [f"receipt header wrong: {rows[:1]}"] * (rows[:1] != [RECEIPT_HEADER])
        bad += [f"two sessions, three Stops, wanted header + 2 rows: {rows}"] * (len(rows) != 3)
        one = rows[1].split(",") if len(rows) == 3 else []
        bad += [f"receipt row wrong (session, preset, prompts, requests, peak, breaks): {one}"] * (
            one[1:5] + one[6:8] != ["sess-one", "spark-long", "0", "3", "10010", "1"] if one else True)
        bad += [f"receipt usd wrong: {one}"] * (not one or not one[5] or float(one[5]) <= 0)
        with contextlib.redirect_stdout(io.StringIO()):
            codes = (receipt_hook("not json", "x.csv"), receipt_hook(event("s3", Path(tmp) / "none.jsonl"), "x.csv"),
                     receipt_hook(event("s4", grown), "../out.csv"))
        bad += [f"--receipt did not fail open: {codes}"] * (codes != (0, 0, 0) or (Path(tmp) / "out.csv").exists())
        # in a git repo the row is written only when other work is uncommitted, so it never alone leaves the tree dirty
        import subprocess
        clean_env = {k: v for k, v in __import__("os").environ.items() if not k.startswith("GIT_")}
        git = lambda *a: subprocess.run(["git", "-C", str(top), "-c", "user.name=t", "-c", "user.email=t@t", "-c", "core.hooksPath=/dev/null", *a],
                                        capture_output=True, env=clean_env)
        git("init", "-q")
        git("add", "-A")
        git("commit", "-qm", "base")
        before = out.read_text(encoding="utf-8")
        with contextlib.redirect_stdout(io.StringIO()):
            receipt_hook(event("sess-three", grown), "bench/sessions.csv")
        bad += ["a clean tree was made dirty by the receipt alone"] * (out.read_text(encoding="utf-8") != before)
        (top / "work.txt").write_text("edit", encoding="utf-8")
        with contextlib.redirect_stdout(io.StringIO()):
            receipt_hook(event("sess-three", grown), "bench/sessions.csv")
        bad += ["with other work uncommitted the row was not written"] * ("sess-thr" not in out.read_text(encoding="utf-8"))
        # --ledger: the rows read back, one line a preset
        led = Path(tmp) / "led.csv"
        led.write_text(RECEIPT_HEADER + "\n" + "\n".join([
            "2026-12-18,a1,spark-long,3,100,4.0000,150000,1,0.980",
            "2026-12-18,a2,spark-long,2,50,2.0000,90000,0,0.990",
            "2026-12-18,a3,spark-long,1,10,,20000,0,0.900",
            "2026-12-18,b1,spark-savers,2,40,1.0000,60000,0,0.970",
            "2026-01-01,1,2,Read",                         # an old 4-column row is skipped, not counted
        ]) + "\n", encoding="utf-8")
        text = "\n".join(ledger(led))
        for want in ("spark-long: 3 sessions", "median $3.00 (2 priced)", "total $6.00", "median peak 90,000",
                     "breaks 0.3 a session", "spark-savers: 1 session", "1 row skipped"):
            bad += [f"--ledger does not say {want!r}: {text!r}"] * (want not in text)
        bad += [f"--ledger on no file did not say so: {ledger(Path(tmp) / 'none.csv')}"] * (
            "no ledger at" not in "\n".join(ledger(Path(tmp) / "none.csv")))
    for model, has in (("claude-opus-5-5-20261001", True), ("claude-opus-5-5[1m]", True), ("claude-opus-5-9", False),
                       ("claude-opus-5-5 fast", False)):
        bad += [f"{model} {'has no' if has else 'has a'} price"] * ((price_of(prices, model) is not None) != has)
    big = {"model": "claude-haiku-5-5", "input": 150_000, "output": 0, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}
    bad += ["Haiku 5.5 over 100,000 tokens was not priced at its higher tier"] * (abs(cost(prices, big)["input"] - 0.075) > 1e-9)
    for item in bad:
        print("  " + item, file=sys.stderr)
    print("BILL " + ("FAILED" if bad else "OK"))
    return 1 if bad else 0


def main(argv: list[str]) -> int:
    if "--selftest" in argv:
        return selftest()
    if argv[:1] == ["--receipt"]:
        return receipt_hook(sys.stdin.read(), argv[1]) if len(argv) > 1 else 0
    if argv[:1] == ["--ledger"]:
        print("\n".join(ledger(Path(argv[1]) if len(argv) > 1 else Path("workshop/bench/sessions.csv"))))
        return 0
    import argparse
    ap = argparse.ArgumentParser(description="what a finished session cost, by kind of token, and where its cache broke")
    ap.add_argument("transcript", nargs="+", type=Path)
    ap.add_argument("--turns", action="store_true", help="also one line a request")
    ap.add_argument("--usd-in", type=float, default=0.0, help="flat input price per million tokens (with --usd-out: used instead of the table)")
    ap.add_argument("--usd-out", type=float, default=0.0, help="flat output price per million tokens")
    ap.add_argument("--prices", type=Path, default=HERE / "prices.json")
    a = ap.parse_args(argv)
    missing = [str(path) for path in a.transcript if not path.is_file()]
    if missing:
        print("REFUSED: no transcript at " + ", ".join(missing))
        return 2
    flat = bool(a.usd_in and a.usd_out)
    prices = None
    if not flat:
        if not a.prices.is_file():
            print(f"REFUSED: prices.json is missing: no file at {a.prices}. bill.py prices from it, and it must sit beside bill.py "
                  "(budget.bill's install.py copies both); or give --usd-in and --usd-out, or --prices <file>")
            return 2
        prices = json.loads(a.prices.read_text(encoding="utf-8"))
    billed = set()
    bill = merge_bills([read(path, billed=billed) for path in a.transcript])
    print("\n".join(report(bill, a.usd_in, a.usd_out, a.turns, prices)))
    return 1 if prices and priced(bill, prices)["unpriced"] else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
