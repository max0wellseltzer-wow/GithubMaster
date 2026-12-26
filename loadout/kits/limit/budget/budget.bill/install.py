"""Price a finished session from its transcript: tokens by kind, the turn the context jumped, where the cache broke,
what each hook put in, and what each model cost.

    python <GithubMaster>/loadout/kits/limit/budget/budget.bill/install.py <repo>
    python <GithubMaster>/loadout/kits/limit/budget/budget.bill/install.py <repo> --receipt <tracked/file.csv>
    python install.py --selftest

--receipt also wires one Stop hook, `bill.py --receipt <file>`: one row a session into that file (relative to the
repo, no spaces, kept by git; mark it merge=union in .gitattributes). Without it this piece wires no setting.

Copies bill.py and prices.json to <repo>/.claude/hooks/. `python .claude/hooks/bill.py <transcript.jsonl> [more.jsonl]`
answers, with no model: what was read from cache, written to it (1-hour and 5-minute apart), sent fresh and written out;
what helpers used; at which request the context grew most; at which requests the cache broke; how many bytes each hook
added; and the dollars, each model at its own row of prices.json (--usd-in and --usd-out price every request flat).
Added 2026-11-25, ported from PR 9's budget.bill (claude/eloquent-feynman-jrvk5k), but not its stream-json reader:
- dollars per model from prices.json: an exact name (a date or a bracket after it), Haiku 5.5's tier over 100,000
  prompt tokens; an unknown model or fast mode is left unpriced and marked INCOMPLETE, exit 1 (price_of, cost);
- several transcripts in one run, a request (message id) counted once across them (requests, requests_in);
- the cache break per model, and only when the prompt before held 2,000 tokens or more (BREAK_FLOOR, BREAK_SHARE).
Why: every request re-reads the whole history, so the bill is made of cache reads, and a broken cache or one
bloated output decides it (Anthropic, "Manage costs effectively"; arXiv 2601.06007).
Cost every session: nothing at start, no hook wired; it runs only when asked.
Quality floor: its token sums equal the transcript's own usage sums exactly (selftest, on a planted transcript).
Kill test: it misses the planted bloat request or the planted cache break.
Prices: prices.json is Anthropic's list price as the claude-api reference gives it (its source and read date are in the
file). Prices fitted from this repo's bench rows were off by up to 28% on sonnet rows (2026-11-24, 94 rows; a row mixes
models and cache lifetimes), so the table is not fitted.
Measured: not measured on the bench (it changes no session). Safe to run again.
Three holes closed 2026-11-24, each against real transcripts on this machine:
- stream-json (bench) files: each assistant line carries a message's output count at its start; the final count
  is only in the message_delta. Output on the three probe-row files went 4, 29, 7 -> 486, 658, 535, the rows' own
  counts and the result line's; on all six files the running total now leaves nothing unaccounted. Session
  transcripts already held the final count: their sums did not move on any of 28.
- a /compact's own model call is in no request line, only in the running total (cost-state, last wins; restored on
  resume). It is now the total minus every request: on the 10 compacted sessions here it was 7.5% to 31.5% of the
  spend at $1/$5 per million (ptest: $0.0518 -> $0.0729, the call 29%); on the 17 others it is exactly 0.
- helpers saved as subagents/**/agent-*.jsonl beside the session were not in its helpers line: on the lead
  session here (live, still growing) helper output went from 0 to 523,995 over 7 transcripts when measured. A live
  run with one helper shows the running total holds the helper (input 8 + 2 = 10, output 339 + 4 = 343), so
  helpers are subtracted from it before what is left is called the compaction's.
- a running total written before the session's last request is not the session's total (a live session: 2026-11-28,
  the last cost-state 178 lines before the last request; the bill read $48.57 where its requests summed to $63.66).
  It is not used, and the report says "running total not used". Selftest: an early total, three mutations failed it.
"""

import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")   # loadout/, at any depth
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402  (every installer resolves the one library; this piece wires no setting)


def install(repo: Path, receipt: str | None = None) -> Path:
    """bill.py and prices.json into <repo>/.claude/hooks/ (settings_merge.place); returns bill.py's copy. With
    `receipt` (a path inside the repo), also the Stop hook that writes one row a session there."""
    copied = settings_merge.place(HERE, Path(repo), "bill.py", "prices.json")
    if receipt:
        line = f'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/bill.py" --receipt {receipt}'
        settings_merge.rewire(Path(repo).resolve(), line, {"Stop": ""})
        settings_merge.merge(Path(repo).resolve(), {"Stop": [{"hooks": [{"type": "command", "command": line}]}]})
        settings_merge.allow_new(Path(repo), [receipt], "budget.bill")
    return copied


def receipt_path(to: str) -> str:
    """The --receipt file, refused unless it is relative, inside the repo and free of spaces."""
    from pathlib import PurePosixPath
    path = PurePosixPath(to)
    if not to or to.startswith("-") or path.is_absolute() or ".." in path.parts or " " in to or ":" in to:
        raise SystemExit(f"REFUSED: --receipt needs a relative path inside the repo with no spaces, not {to!r}. Nothing was written.")
    return to


def planted(plain: bool = False) -> list[dict]:
    """Six requests: request 4 reads a 40,000-token output (the bloat); request 6 reads almost nothing (the break).
    Request 2 is written twice (one line a content block), one helper request rides along, and a /compact ran:
    its own call (read 9,000, input 2,000, output 600) is in no request line, only in the running total (the last
    cost-state; the early one is smaller), as on the real ptest session (2026-11-24). The total also holds the
    helper in subagents/ (one request: write 2,000, input 10, output 40). Every request is claude-haiku-5-5, so
    the table prices them. plain=True: without the running totals and that helper, the session other pieces'
    selftests were written against (budget.cap, cache.probe)."""
    def total(got: int, wrote: int, five: int, fresh: int, out: int) -> dict:
        return {"type": "cost-state", "modelUsage": {"claude-haiku-5-5": {
            "cacheReadInputTokens": got, "cacheCreationInputTokens": wrote, "cacheCreationEphemeral5mInputTokens": five,
            "inputTokens": fresh, "outputTokens": out}}}

    def request(ident: str, got: int, wrote: int, out: int, helper: bool = False) -> dict:
        return {"type": "assistant", "isSidechain": helper, "message": {"id": ident, "model": "claude-haiku-5-5", "usage": {
            "input_tokens": 10, "cache_read_input_tokens": got, "cache_creation_input_tokens": wrote, "output_tokens": out,
            "cache_creation": {"ephemeral_1h_input_tokens": wrote - 100, "ephemeral_5m_input_tokens": 100}}}}
    hook = {"type": "attachment", "attachment": {"type": "hook_success", "hookName": "SessionStart:startup",
                                                 "command": "command hook 1", "content": "fractal: " + "x" * 91}}
    whole = [hook, hook, request("a", 0, 10000, 50), total(0, 10000, 100, 10, 50), request("b", 10000, 500, 50),
            request("b", 10000, 500, 50), request("c", 10500, 500, 50), request("h", 0, 3000, 70, helper=True),
            {"type": "system", "subtype": "compact_boundary"}, request("d", 11000, 40000, 50),
            request("e", 51000, 500, 50), request("f", 1000, 51000, 50), total(92500, 107500, 800, 2080, 1010),
            request("s1", 0, 2000, 40, helper=True)]
    return [event for event in whole[:-1] if event["type"] != "cost-state"] if plain else whole


def streamed() -> list[dict]:
    """A request as `claude -p --output-format stream-json` writes it: each assistant line carries the output count
    at the message's start (4), only the message_delta the final one (486, as in the real bench file 184603)."""
    start = {"id": "s", "model": "claude-haiku-5-5", "usage": {"input_tokens": 2, "cache_read_input_tokens": 41000, "output_tokens": 4}}
    return [{"type": "stream_event", "event": {"type": "message_start", "message": start}},
            {"type": "assistant", "message": start}, {"type": "assistant", "message": start},
            {"type": "stream_event", "event": {"type": "message_delta", "usage": {"output_tokens": 486}}},
            {"type": "stream_event", "event": {"type": "message_stop"}}]


def line(ident: str, model: str, got: int, wrote: int = 0, out: int = 5, fresh: int = 10, helper: bool = False,
         speed: str = "") -> str:
    """One assistant line of a transcript: `wrote` tokens written for 5 minutes, `got` read from cache."""
    usage = {"input_tokens": fresh, "cache_read_input_tokens": got, "cache_creation_input_tokens": wrote,
             "output_tokens": out, "cache_creation": {"ephemeral_1h_input_tokens": 0, "ephemeral_5m_input_tokens": wrote}}
    if speed:
        usage["speed"] = speed
    return json.dumps({"type": "assistant", "isSidechain": helper, "timestamp": "2026-11-25T10:00:00Z",
                       "message": {"id": ident, "model": model, "usage": usage}})


def selftest() -> int:
    import tempfile
    sys.path.insert(0, str(HERE))
    import bill
    bad, repo = [], Path(tempfile.mkdtemp())
    install(repo)
    bad += ["the copy is not the piece's file"] * (install(repo).read_bytes() != (HERE / "bill.py").read_bytes())
    bad += ["prices.json was not copied beside bill.py"] * (
        (repo / ".claude" / "hooks" / "prices.json").read_bytes() != (HERE / "prices.json").read_bytes())
    log = repo / "t.jsonl"
    *events, sub = planted()
    log.write_text("\n".join(json.dumps(event) for event in events) + "\nnot json\n", encoding="utf-8")
    (repo / "t" / "subagents").mkdir(parents=True)
    (repo / "t" / "subagents" / "agent-a.jsonl").write_text(json.dumps(sub), encoding="utf-8")
    (repo / "t" / "subagents" / "journal.jsonl").write_text(json.dumps(sub), encoding="utf-8")
    nest = repo / "n" / "subagents" / "agent-x" / "subagents"  # a helper's own helper: one file, counted once
    nest.mkdir(parents=True)
    (nest / "agent-y.jsonl").write_text(json.dumps(sub), encoding="utf-8")
    (nest.parent.with_suffix(".jsonl")).write_text("", encoding="utf-8")  # agent-x.jsonl, the middle helper
    (repo / "n.jsonl").write_text("", encoding="utf-8")
    nested = bill.read(repo / "n.jsonl")["helpers"]["output"]
    bad += [f"a nested helper was counted {nested // 40} times, not once"] * (nested != 40)
    plain = dict(planted_bill := bill.read(log), compactions=0)
    bad += ["a leftover with no compaction was called a /compact's call"] * (
        "a /compact's own call" in "\n".join(bill.report(plain)))
    got = planted_bill
    total = {kind: sum(turn[kind] for turn in got["turns"]) for kind in bill.KINDS}
    bad += [f"sums are not the transcript's: {total}"] * (total != {
        "read": 83500, "write_1h": 102500 - 600, "write_5m": 600, "input": 60, "output": 300})
    bad += ["a request written on two lines was counted twice"] * (len(got["turns"]) != 6)
    bad += ["the helpers are not the sidechain line and the one transcript in subagents/"] * (
        got["helpers"]["write_1h"] != 2900 + 1900 or got["helpers"]["output"] != 70 + 40)
    bad += [f"the /compact's own call is not counted: {got.get('unseen')}"] * (got.get("unseen") != {
        "read": 9000, "write_1h": 0, "write_5m": 0, "input": 2000, "output": 600})
    # A running total written before the last request is a snapshot of an earlier moment, not the session's total (a live
    # session: its unseen went negative by 15.1 dollars on 2026-11-28). Nothing is taken from it, and the report says so.
    snapshot = [event for event in events if event.get("type") == "cost-state"]
    rest = [event for event in events if event.get("type") != "cost-state"]
    (repo / "early.jsonl").write_text("\n".join(json.dumps(event) for event in rest[:1] + snapshot[-1:] + rest[1:]) + "\n",
                                      encoding="utf-8")
    early = bill.read(repo / "early.jsonl")
    early_usd = sum(sum(bill.cost(json.loads((HERE / "prices.json").read_text(encoding="utf-8")), one).values())
                    for one in early["requests"] if bill.cost(json.loads((HERE / "prices.json").read_text(encoding="utf-8")), one))
    early_text = "\n".join(bill.report(early, 0.0, 0.0, False, json.loads((HERE / "prices.json").read_text(encoding="utf-8"))))
    bad += ["a running total written before the last request was taken as the session's total"] * (
        early["unseen"] is not None or early["unseen_requests"] or not early["stale_total"])
    bad += ["the dollars moved by a stale running total"] * (abs(bill.priced(early, json.loads(
        (HERE / "prices.json").read_text(encoding="utf-8")))["usd"] - early_usd) > 1e-9)
    bad += ["a stale running total is not named in the report"] * ("running total not used" not in early_text)
    bad += ["a fresh running total was called stale"] * (bill.read(log)["stale_total"] or "running total not used" in "\n".join(bill.report(got)))
    (repo / "s.jsonl").write_text("\n".join(json.dumps(event) for event in streamed()), encoding="utf-8")
    out = [turn["output"] for turn in bill.read(repo / "s.jsonl")["turns"]]
    bad += [f"a stream-json request's output is {out}, not its final 486"] * (out != [486])
    text = "\n".join(bill.report(got))
    bad += ["the compaction line is missing, or does not name the /compact's call"] * ("(1 compactions; a /compact's own call)" not in text)
    bad += ["the planted bloat request was not named"] * ("largest growth: request 4 held 40,000" not in text)
    bad += ["the planted cache break was not named, or another was"] * ("cache broke at request: 6\n" not in text + "\n")
    bad += ["hook bytes are wrong"] * ("'fractal': 2 times, 200 bytes" not in text)
    import tempfile
    with tempfile.TemporaryDirectory() as t:                 # a PreToolUse decision: JSON on stdout, nothing in the session
        quiet = Path(t) / "q.jsonl"
        quiet.write_text(json.dumps({"type": "attachment", "attachment": {"type": "hook_success", "hookName": "PreToolUse:Bash",
            "command": "command hook 2", "content": "", "stdout": '{"hookSpecificOutput": {"permissionDecision": "allow"}}'}}) + "\n")
        said = sum(size for _, size in bill.read(quiet)["hooks"].values())
    bad += [f"a hook that put nothing in was billed {said} bytes"] * bool(said)
    bad += ["dollars were printed with no price given"] * ("$" in text)
    priced = "\n".join(bill.report(got, 1.0, 5.0))
    want = (92500 * 0.1 + 106700 * 2 + 800 * 1.25 + 2080 + 1010 * 5) / 1e6
    bad += [f"dollars are not {want:.4f}"] * (f"${want:.4f}" not in priced)

    # Per model, from the table. Sonnet 5.5 by hand: 1,000 in at $2, 500 out at $10, 10,000 read at $0.10, 2,000 written
    # for 5 minutes at $2.50 (1.25 times input): 2,000 + 5,000 + 1,000 + 5,000 = $0.0130.
    table = json.loads((HERE / "prices.json").read_text(encoding="utf-8"))
    sonnet = {"model": "claude-sonnet-5-5", "input": 1000, "output": 500, "cache_read": 10000, "cache_write_5m": 2000, "cache_write_1h": 0}
    usd = sum(bill.cost(table, sonnet).values())
    bad += [f"a Sonnet 5.5 request costs ${usd:.6f}, not $0.0130 by hand"] * (abs(usd - 0.013) > 1e-9)
    bad += ["a name that starts like a table row was priced as that row"] * (bill.price_of(table, "claude-opus-5-60") is not None)
    bad += ["a dated name was not priced under its own row"] * (bill.price_of(table, "claude-sonnet-5-5-20261001") is None)
    # Haiku 5.5 over 100,000 prompt tokens: a 150,000 read takes the tier, 150,000 x $0.05 + 1,000 x $2.50 = $0.0100;
    # at 90,000 the standard row applies, 90,000 x $0.01 + 1,000 x $0.50 = $0.0014.
    big = {"model": "claude-haiku-5-5", "input": 0, "output": 1000, "cache_read": 150000, "cache_write_5m": 0, "cache_write_1h": 0}
    usd_big = sum(bill.cost(table, big).values())
    usd_small = sum(bill.cost(table, {**big, "cache_read": 90000}).values())
    bad += [f"a Haiku 5.5 prompt over 100,000 costs ${usd_big:.6f}, not $0.0100"] * (abs(usd_big - 0.010) > 1e-9)
    bad += [f"a Haiku 5.5 prompt under 100,000 costs ${usd_small:.6f}, not $0.0014"] * (abs(usd_small - 0.0014) > 1e-9)
    # An unknown model and a fast-mode request have no row: nothing is estimated for them, and the bill says INCOMPLETE.
    bad += ["an unknown model or fast mode was priced"] * (
        bill.cost(table, {**big, "model": "claude-unknown-9"}) is not None or
        bill.cost(table, {**big, "model": "claude-haiku-5-5 fast"}) is not None)
    (repo / "unknown.jsonl").write_text(line("u1", "claude-unknown-9", 0) + "\n", encoding="utf-8")
    run = subprocess.run([sys.executable, "-B", str(HERE / "bill.py"), str(repo / "unknown.jsonl")], capture_output=True, text=True)
    bad += [f"an unknown model was not INCOMPLETE with exit 1: {run.returncode} {run.stdout!r}"] * (
        run.returncode != 1 or "INCOMPLETE" not in run.stdout or "no row in the table for 'claude-unknown-9': 15 tokens" not in run.stdout)
    run = subprocess.run([sys.executable, "-B", str(HERE / "bill.py"), str(log)], capture_output=True, text=True)
    bad += [f"a session priced in full was not exit 0 with dollars: {run.returncode} {run.stdout!r}"] * (
        run.returncode != 0 or "dollars at prices.json" not in run.stdout or "INCOMPLETE" in run.stdout)
    # The command line merges its transcripts into one bill: the merge must keep the /compact's call and the helpers.
    helpers = [row for row in run.stdout.splitlines() if row.startswith("helpers (")]
    bad += [f"the command line lost the helpers or their transcript count: {helpers}"] * (
        len(helpers) != 1 or not helpers[0].startswith("helpers (1 transcripts in subagents/") or not helpers[0].endswith("output 110"))
    bad += ["the command line lost the /compact's own call"] * ("(1 compactions; a /compact's own call)" not in run.stdout)
    half = subprocess.run([sys.executable, "-B", str(HERE / "bill.py"), str(log), "--usd-out", "5"], capture_output=True, text=True)
    bad += ["--usd-out without --usd-in did not price at the table"] * (
        half.returncode != 0 or "dollars at prices.json" not in half.stdout or "at the prices given" in half.stdout)
    lines = bill.report(got)
    bad += ["--turns lines were printed without --turns"] * any(row.startswith("  1: ") for row in lines)
    bad += ["--turns did not print one line a request"] * (
        sum(row.startswith(f"  {n}: ") for row in bill.report(got, every=True) for n in range(1, 7)) != 6)
    # A running total that equals the requests exactly (no compaction, written after the last request): it is the
    # session's total, nothing is unseen, and a request with no output keeps its 0.
    exact = {"type": "cost-state", "modelUsage": {"claude-haiku-5-5": {"cacheReadInputTokens": 3000, "cacheCreationInputTokens": 3100,
             "cacheCreationEphemeral5mInputTokens": 3100, "inputTokens": 20, "outputTokens": 20}}}
    (repo / "exact.jsonl").write_text("\n".join([line("r1", "claude-haiku-5-5", 0, wrote=3000, out=0),
                                                  line("r2", "claude-haiku-5-5", 3000, wrote=100, out=20), json.dumps(exact)]), encoding="utf-8")
    even = bill.read(repo / "exact.jsonl")
    bad += [f"a running total equal to the requests was not taken whole: stale {even['stale_total']}, unseen {even['unseen']}, "
            f"{even['unseen_requests']}"] * bool(even["stale_total"] or even["unseen"] != dict.fromkeys(bill.KINDS, 0) or even["unseen_requests"])
    bad += [f"a request with no output was counted {[t['output'] for t in even['turns']]}"] * ([t["output"] for t in even["turns"]] != [0, 20])
    (repo / "twice.jsonl").write_text("\n".join([line("w1", "claude-haiku-5-5", 0, out=200), line("w1", "claude-haiku-5-5", 0, out=100)]),
                                      encoding="utf-8")
    twice = [t["output"] for t in bill.read(repo / "twice.jsonl")["turns"]]
    bad += [f"a request written twice was not counted at its largest output: {twice}"] * (twice != [200])
    # The /compact's own call is priced too: the dollars are the requests' plus that call's (read 9,000, input 2,000,
    # output 600 on claude-haiku-5-5).
    call = {"model": "claude-haiku-5-5", "input": 2000, "output": 600, "cache_read": 9000, "cache_write_5m": 0, "cache_write_1h": 0}
    asked = sum(sum(bill.cost(table, one).values()) for one in got["requests"]) + sum(bill.cost(table, call).values())
    bad += ["the /compact's own call was not priced"] * (abs(bill.priced(got, table)["usd"] - asked) > 1e-9)
    # Flat prices on a billion input tokens: $1 a million is $1,000.0000 exactly.
    flat = "\n".join(bill.report({"turns": [{**dict.fromkeys(bill.KINDS, 0), "input": 10 ** 9, "model": "m"}],
                                   "helpers": dict.fromkeys(bill.KINDS, 0), "hooks": {}}, 1.0, 5.0))
    bad += ["a billion input tokens at $1 a million was not $1000.0000"] * ("$1000.0000" not in flat)

    # Several transcripts in one run: a request in both is counted once. a.jsonl and b.jsonl share x1.
    (repo / "a.jsonl").write_text("\n".join([line("x1", "claude-haiku-5-5", 0), line("y1", "claude-haiku-5-5", 0)]), encoding="utf-8")
    (repo / "b.jsonl").write_text("\n".join([line("x1", "claude-haiku-5-5", 0), line("z1", "claude-haiku-5-5", 0)]), encoding="utf-8")
    billed = set()
    shared = len(bill.requests(repo / "a.jsonl", billed)) + len(bill.requests(repo / "b.jsonl", billed))
    bad += [f"a request in two transcripts of one run was counted {shared} times, not 3"] * (shared != 3)
    run = subprocess.run([sys.executable, "-B", str(HERE / "bill.py"), str(repo / "a.jsonl"), str(repo / "b.jsonl")],
                         capture_output=True, text=True)
    bad += ["two transcripts of one run did not bill the shared request once"] * ("requests 3: " not in run.stdout)

    # The cache break, per model, from the floor of 2,000. Under the floor (1,510 held, read back nothing): no break.
    (repo / "floor.jsonl").write_text("\n".join([line("p1", "claude-haiku-5-5", 0, wrote=1500),
                                                  line("p2", "claude-haiku-5-5", 0, fresh=100)]), encoding="utf-8")
    floor = [row for row in bill.report(bill.read(repo / "floor.jsonl")) if row.startswith("cache broke")]
    bad += [f"a break under 2,000 tokens was called: {floor}"] * (floor != ["cache broke at request: never"])
    # Per model: a Sonnet 5.5 prompt of 2,510 read back nothing at its third request, though a Haiku request came between.
    (repo / "model.jsonl").write_text("\n".join([line("q1", "claude-sonnet-5-5", 0, wrote=2500), line("q2", "claude-haiku-5-5", 0, wrote=100),
                                                 line("q3", "claude-sonnet-5-5", 0, wrote=10)]), encoding="utf-8")
    per = [row for row in bill.report(bill.read(repo / "model.jsonl")) if row.startswith("cache broke")]
    bad += [f"a break on a model was not named at request 3: {per}"] * (per != ["cache broke at request: 3"])

    (repo / "s.jsonl").write_text("\n".join(json.dumps(event) for event in streamed()), encoding="utf-8")
    for item in bad:
        print("  " + item)
    print("BUDGET BILL FAILED" if bad else "BUDGET BILL OK (6 requests, a planted bloat, a planted break, helpers"
          " inline and in subagents/, a /compact, a stream-json request, hooks; per-model dollars with Haiku's tier and an"
          " unknown model INCOMPLETE, two transcripts with a shared request counted once, a break under 2,000 not called)")
    return 1 if bad else 0


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("repo", nargs="?", type=Path)
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--receipt", help="also wire the Stop hook that writes one row a session into this tracked file")
    a = ap.parse_args()
    if a.selftest:
        sys.exit(selftest())
    if a.repo is None:
        ap.error("a repo is required (or --selftest)")
    to = receipt_path(a.receipt) if a.receipt is not None else None
    install(a.repo, to)
    print("budget.bill installed (bill.py and prices.json)" + (f"; session rows to {to}" if to else ""))
