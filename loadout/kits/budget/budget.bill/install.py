"""Price a finished session from its transcript: tokens by kind, the turn the context jumped, where the cache broke,
and what each hook put in.

    python <GithubMaster>/loadout/kits/budget/budget.bill/install.py <repo>
    python install.py --selftest

Copies bill.py to <repo>/.claude/hooks/. `python .claude/hooks/bill.py <transcript.jsonl>` answers, with no model:
what was read from cache, written to it (1-hour and 5-minute apart), sent fresh and written out; what helpers
used; at which request the context grew most; at which requests the cache broke; how many bytes each hook added.
It holds three cards of ticket 19 in one reader (12, and 2 and 3 folded into it), so a transcript is parsed once.
Why: every request re-reads the whole history, so the bill is made of cache reads, and a broken cache or one
bloated output decides it (Anthropic, "Manage costs effectively"; arXiv 2601.06007).
Cost every session: nothing at start, no hook wired; it runs only when asked.
Quality floor: its token sums equal the transcript's own usage sums exactly (selftest, on a planted transcript).
Kill test: it misses the planted bloat request or the planted cache break. Dollars are computed only from prices
given on the command line: prices fitted from this repo's bench rows were off by up to 28% on sonnet rows
(2026-11-24, 94 rows; a row mixes models and cache lifetimes), so no price is built in.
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
"""

import json
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = HERE.parents[2]
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402,F401  (every installer resolves the one library; this piece wires no setting)


def install(repo: Path) -> Path:
    dest = Path(repo).resolve() / ".claude" / "hooks" / "bill.py"
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(HERE / "bill.py", dest)
    return dest


def planted(plain: bool = False) -> list[dict]:
    """Six requests: request 4 reads a 40,000-token output (the bloat); request 6 reads almost nothing (the break).
    Request 2 is written twice (one line a content block), one helper request rides along, and a /compact ran:
    its own call (read 9,000, input 2,000, output 600) is in no request line, only in the running total (the last
    cost-state; the early one is smaller), as on the real ptest session (2026-11-24). The total also holds the
    helper in subagents/ (one request: write 2,000, input 10, output 40). plain=True: without the running totals
    and that helper, the session other pieces' selftests were written against (budget.cap, cache.probe)."""
    def total(got: int, wrote: int, five: int, fresh: int, out: int) -> dict:
        return {"type": "cost-state", "modelUsage": {"claude-haiku-5-5": {
            "cacheReadInputTokens": got, "cacheCreationInputTokens": wrote, "cacheCreationEphemeral5mInputTokens": five,
            "inputTokens": fresh, "outputTokens": out}}}

    def request(ident: str, got: int, wrote: int, out: int, helper: bool = False) -> dict:
        return {"type": "assistant", "isSidechain": helper, "message": {"id": ident, "usage": {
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
    start = {"id": "s", "usage": {"input_tokens": 2, "cache_read_input_tokens": 41000, "output_tokens": 4}}
    return [{"type": "stream_event", "event": {"type": "message_start", "message": start}},
            {"type": "assistant", "message": start}, {"type": "assistant", "message": start},
            {"type": "stream_event", "event": {"type": "message_delta", "usage": {"output_tokens": 486}}},
            {"type": "stream_event", "event": {"type": "message_stop"}}]


def selftest() -> int:
    import tempfile
    sys.path.insert(0, str(HERE))
    import bill
    bad, repo = [], Path(tempfile.mkdtemp())
    install(repo)
    bad += ["the copy is not the piece's file"] * (install(repo).read_bytes() != (HERE / "bill.py").read_bytes())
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
    (repo / "s.jsonl").write_text("\n".join(json.dumps(event) for event in streamed()), encoding="utf-8")
    out = [turn["output"] for turn in bill.read(repo / "s.jsonl")["turns"]]
    bad += [f"a stream-json request's output is {out}, not its final 486"] * (out != [486])
    text = "\n".join(bill.report(got))
    bad += ["the compaction line is missing"] * ("(1 compactions;" not in text)
    bad += ["the planted bloat request was not named"] * ("largest growth: request 4 held 40,000" not in text)
    bad += ["the planted cache break was not named, or another was"] * ("cache broke at request: 6\n" not in text + "\n")
    bad += ["hook bytes are wrong"] * ("'fractal': 2 times, 200 bytes" not in text)
    bad += ["dollars were printed with no price given"] * ("$" in text)
    priced = "\n".join(bill.report(got, 1.0, 5.0))
    want = (92500 * 0.1 + 106700 * 2 + 800 * 1.25 + 2080 + 1010 * 5) / 1e6
    bad += [f"dollars are not {want:.4f}"] * (f"${want:.4f}" not in priced)
    for item in bad:
        print("  " + item)
    print("BUDGET BILL FAILED" if bad else "BUDGET BILL OK (6 requests, a planted bloat, a planted break, helpers"
          " inline and in subagents/, a /compact, a stream-json request, hooks)")
    return 1 if bad else 0


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("repo", nargs="?", type=Path)
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        sys.exit(selftest())
    if a.repo is None:
        ap.error("a repo is required (or --selftest)")
    install(a.repo)
    print("budget.bill installed")
