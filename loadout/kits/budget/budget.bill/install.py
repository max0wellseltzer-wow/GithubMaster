"""What a finished session cost, by kind of token, and the turns where its prompt cache broke.

    python <GithubMaster>/loadout/kits/budget/budget.bill/install.py <repo>
    python install.py --selftest

Copies bill.py and prices.json to <repo>/.claude/hooks/ (bill.py's docstring is the command and what a cache break
is). Why: a session's total says nothing about which kind of token made it, and one request that writes the whole
context again costs what 12.5 to 80 requests that read it cost (the write price over the read price, by model and
cache lifetime, worked from prices.json); neither shows until the transcript is read request by request.
The prices are a data file that names its source and the day it was read. A price that changed is one edit to this
piece's prices.json, then this installer again: the workspace's copy is replaced each time, so an edit made only
in a workspace is lost on the next install. A model the file lacks is reported as not priced, never guessed.

nearest: the bench's `cost_list_usd` (one total a run, taken from Claude Code's own result); delta: the same run split
by kind of token and by request, from the transcripts alone, helpers' included, with every cache break named.
Cost every session: none. No hook, no setting, nothing read at start; one process when the command is run.
Quality floor, written before testing (card 006 of ticket 19): its total is within 1% of the bench row's
`cost_list_usd` on 10 kept transcripts.
Measured: the selftest only (planted transcripts whose bills are worked out by hand in the test: two models' rates
for every kind, the Haiku tier at its boundary, the break rule on both sides of its threshold). The floor is NOT
measured: no kept transcript with a bench row was on the machine this was built on (a cloud container), so how
close its total comes to Claude Code's own is not known. Until it is, read its totals as this file's arithmetic.
A second review (2026-11-24) found that the first version left a session's helpers out (23% of that session's
bill) and priced look-alike model names; both are fixed and tested here.
"""

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = HERE.parents[2]
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

FILES = ("bill.py", "prices.json")


def install(repo: Path) -> Path:
    return settings_merge.place(HERE, repo, *FILES)


def line(n, model, used, when="2026-11-24T08:00:00Z", helper=False) -> str:
    return json.dumps({"type": "assistant", "timestamp": when, "isSidechain": helper, "message": {"id": f"msg{n}", "model": model, "usage": used}})


def selftest() -> int:
    import subprocess
    import tempfile
    bad, repo = [], Path(tempfile.mkdtemp())
    tool = install(repo)
    bad += ["a second install changed a copy"] * (install(repo).read_bytes() != (HERE / "bill.py").read_bytes())
    bill = settings_merge.piece(tool)
    prices = json.loads((tool.parent / "prices.json").read_text(encoding="utf-8"))
    use = lambda i, o, r, w5, w1: {"input_tokens": i, "output_tokens": o, "cache_read_input_tokens": r,  # noqa: E731
                                   "cache_creation_input_tokens": w5 + w1,
                                   "cache_creation": {"ephemeral_5m_input_tokens": w5, "ephemeral_1h_input_tokens": w1}}
    talk = repo / "session.jsonl"
    talk.write_text("\n".join([
        '{"type": "user", "message": {"content": "go"}}',
        line(1, "claude-sonnet-5-5", use(1000, 0, 0, 0, 20000)),
        line(1, "claude-sonnet-5-5", use(1000, 500, 0, 0, 20000)),                    # the same message again, finished
        line(2, "claude-sonnet-5-5-20261001", use(10, 1000, 21000, 3000, 0)),         # a dated model name
        line(3, "claude-sonnet-5-5", use(10, 200, 0, 0, 24000), "2026-11-24T10:30:00Z"),   # nothing read back: a break
        line(4, "claude-haiku-5-5", use(100, 100, 0, 0, 0), helper=True),
        line(5, "claude-sonnet-5-5", use(10, 100, 24000, 500, 0)),
        "not json at all \"usage\"",
    ]) + "\n", encoding="utf-8")
    found = bill.bill([talk], prices)
    # Worked by hand, sonnet-5-5 at 2 in, 10 out, 0.10 read, 2.5 for a 5-minute write, 4 for a 1-hour write, per million:
    #   input 1000+10+10+10 = 1030 -> 0.00206       output 500+1000+200+100 = 1800 -> 0.018
    #   read 21000+24000 = 45000 -> 0.0045          5m writes 3000+500 = 3500 -> 0.00875      1h writes 20000+24000 = 44000 -> 0.176
    # and the haiku helper: 100 in at 0.10 -> 0.00001, 100 out at 0.50 -> 0.00005.
    want = {"input": 0.00206 + 0.00001, "output": 0.018 + 0.00005, "cache_read": 0.0045, "cache_write_5m": 0.00875, "cache_write_1h": 0.176}
    bad += [f"{kind}: ${found['usd'][kind]:.6f}, by hand ${usd:.6f}" for kind, usd in want.items() if abs(found["usd"][kind] - usd) > 1e-9]
    bad += [f"the total is {found['total_usd']:.6f}, not the sum of its kinds"] * (abs(found["total_usd"] - sum(want.values())) > 1e-9)
    bad += [f"{found['requests']} requests counted, 5 were made (one line was a repeat)"] * (found["requests"] != 5)
    bad += [f"breaks: {found['breaks']}"] * ([b["turn"] for b in found["breaks"]] != [3] or found["breaks"][0]["written_again"] != 24000)
    bad += ["the helper's request was not counted as a helper's"] * (found["helper_requests"] != 1)

    big = repo / "big.jsonl"            # haiku over 100,000 prompt tokens is the dearer tier; a model the table lacks
    big.write_text(line(1, "claude-haiku-5-5", use(150000, 1000, 0, 0, 0)) + "\n" + line(2, "some-other-model", use(5, 5, 0, 0, 0)) + "\n"
                   + line(3, "claude-opus-5-5", {"input_tokens": 0, "output_tokens": 0, "cache_creation_input_tokens": 1000}) + "\n", encoding="utf-8")
    more = bill.bill([big], prices)
    bad += [f"haiku over the tier: ${more['usd']['input']:.6f}, by hand $0.075000"] * (abs(more["usd"]["input"] - 0.075) > 1e-9)
    bad += ["a model the table lacks was priced"] * (more["unpriced"] != {"some-other-model": 10})
    bad += ["a write with no stated lifetime was not flagged"] * (more["write_lifetime_not_stated"] != 1000)
    bad += ["a write with no stated lifetime was not priced as a 5-minute write"] * (abs(more["usd"]["cache_write_5m"] - 0.005) > 1e-9)

    run = lambda *args: subprocess.run([sys.executable, "-S", "-B", str(tool), *args], capture_output=True, text=True)  # noqa: E731
    shown = run(str(talk))
    bad += [f"the command failed on a sound transcript: {shown.stdout}{shown.stderr}"] * (shown.returncode != 0 or "cache breaks: 1" not in shown.stdout)
    bad += ["exit 0 with an unpriced model"] * (run(str(big)).returncode != 1)
    bad += ["a file that is not there was accepted"] * (run(str(repo / "none.jsonl")).returncode != 2)
    bad += ["a misspelled option was accepted"] * (run(str(talk), "--jsn").returncode == 0)
    # The break rule on both sides of its threshold (half), under its floor, a model at a time, and what it reports.
    def breaks_of(name: str, *lines: str) -> list:
        path = repo / f"{name}.jsonl"
        path.write_text("\n".join(lines) + "\n", encoding="utf-8")
        return bill.bill([path], prices)["breaks"]

    son = "claude-sonnet-5-5"
    bad += ["reading back 60% was called a break"] * bool(breaks_of("b60", line(1, son, use(0, 1, 0, 0, 100000)), line(2, son, use(0, 1, 60000, 0, 40000))))
    half = breaks_of("b40", line(1, son, use(0, 1, 0, 0, 100000)), line(2, son, use(0, 0, 40000, 20000, 40000)))
    #   that request: 40000 read x 0.10 + 20000 x 2.5 + 40000 x 4 = 4000 + 50000 + 160000 -> 0.214
    bad += [f"reading back 40%: {half}"] * (len(half) != 1 or half[0]["written_again"] != 60000 or half[0]["held_before"] != 100000
                                            or half[0]["usd"] != 0.214 or half[0]["turn"] != 2)
    bad += ["a prompt under the floor was called a break"] * bool(breaks_of("small", line(1, son, use(0, 1, 0, 0, 1500)), line(2, son, use(0, 1, 0, 0, 1500))))
    bad += ["another model's request between two was called a break"] * bool(breaks_of(
        "two-models", line(1, son, use(0, 1, 0, 0, 50000)), line(2, "claude-haiku-5-5", use(100, 1, 0, 0, 0)), line(3, son, use(0, 1, 50000, 0, 0))))
    bad += ["a helper's request on the same model was called a break"] * bool(breaks_of(
        "helper-between", line(1, son, use(0, 1, 0, 0, 50000)), line(2, son, use(100, 1, 0, 0, 0), helper=True), line(3, son, use(0, 1, 50000, 0, 0))))
    zero = repo / "zero.jsonl"
    zero.write_text(line(1, son, use(0, 1, 0, 0, 50000)) + "\n" + line(2, "<synthetic>", use(0, 0, 0, 0, 0)) + "\n"
                    + line(3, son, use(0, 1, 0, 0, 50000)) + "\n", encoding="utf-8")
    after_zero = bill.bill([zero], prices)
    bad += [f"a line with no tokens: {after_zero['requests']} requests, breaks at {[b['turn'] for b in after_zero['breaks']]}, "
            f"unpriced {after_zero['unpriced']}"] * (after_zero["requests"] != 2 or len(after_zero["breaks"]) != 1 or bool(after_zero["unpriced"]))

    # Other models' rates and the Haiku tier at its boundary, each by hand (dollars per million in prices.json).
    one_of = lambda model, used, kind: bill.cost(prices, bill.requests_in(line(1, model, used))[0])[kind]  # noqa: E731
    by_hand = [("claude-fable-5-2", use(0, 0, 1000000, 0, 0), "cache_read", 0.20), ("claude-fable-5-2", use(0, 0, 0, 0, 1000000), "cache_write_1h", 16.0),
               ("claude-fable-5-2", use(0, 0, 0, 1000000, 0), "cache_write_5m", 10.0), ("claude-fable-5-2", use(0, 1000000, 0, 0, 0), "output", 40.0),
               ("claude-opus-4-7", use(1000000, 0, 0, 0, 0), "input", 5.0), ("claude-opus-5[1m]", use(1000000, 0, 0, 0, 0), "input", 5.0),
               ("claude-opus-5-20260101", use(0, 1000000, 0, 0, 0), "output", 25.0),
               ("claude-haiku-5-5", use(100000, 0, 0, 0, 0), "input", 0.01),                 # exactly at the tier: the lower price
               ("claude-haiku-5-5", use(1, 0, 100000, 0, 0), "cache_read", 0.005),           # one over, counting what was read: the higher
               ("claude-haiku-5-5", use(1, 1000, 100000, 0, 0), "output", 0.0025), ("claude-haiku-5-5", use(100001, 0, 0, 0, 0), "input", 0.0500005)]
    bad += [f"{model} {kind}: ${one_of(model, used, kind):.7f}, by hand ${usd:.7f}" for model, used, kind, usd in by_hand
            if abs(one_of(model, used, kind) - usd) > 1e-9]
    alike = ["claude-opus-5-6", "claude-sonnet-5-50", "claude-opus-5-5-fast", "us.anthropic.claude-opus-5-5", "claude-opus"]
    bad += [f"{name} was priced as another model" for name in alike if bill.price_of(prices, name) is not None]
    fast = bill.requests_in(line(1, "claude-opus-5-5", {**use(1000, 0, 0, 0, 0), "speed": "fast"}))[0]
    bad += ["a request in fast mode was priced at the standard price"] * (bill.cost(prices, fast) is not None)

    # A transcript named twice is billed once; a session's helpers, kept in the folder beside it, are billed with it.
    twice = bill.bill([talk, talk], prices)
    bad += [f"one transcript named twice: {twice['requests']} requests"] * (twice["requests"] != 5 or abs(twice["total_usd"] - found["total_usd"]) > 1e-9)
    (repo / "session" / "subagents").mkdir(parents=True)
    (repo / "session" / "subagents" / "agent-1.jsonl").write_text(line(9, "claude-haiku-5-5", use(1000, 1000, 0, 0, 0), helper=True) + "\n", encoding="utf-8")
    helped = bill.bill([talk], prices)
    bad += [f"a helper's transcript beside the session: {helped['requests']} requests, {helped['helper_requests']} by helpers"] * (
        helped["requests"] != 6 or helped["helper_requests"] != 2 or abs(helped["total_usd"] - found["total_usd"] - 0.0006) > 1e-9)
    bad += ["--no-helpers still billed the helper's transcript"] * (bill.bill([talk], prices, helpers=False)["requests"] != 5)

    as_json = run(str(talk), "--json")
    try:
        told = json.loads(as_json.stdout)
    except ValueError:
        told = {}
    bad += ["--json did not print the bill as JSON"] * (as_json.returncode != 0 or told.get("requests") != 6 or len(told.get("breaks", [])) != 1)
    bad += ["an unpriced model's bill was not marked INCOMPLETE"] * ("INCOMPLETE" not in run(str(big)).stdout)
    bad += ["a price is not a positive number"] * any(not (v > 0) for rate in prices["models"].values() for v in (rate["in"], rate["out"], rate["read"]))

    for item in bad:
        print("  " + item)
    print("BUDGET BILL FAILED" if bad else f"BUDGET BILL OK (5 kinds to the cent of a hand-worked bill; {len(by_hand)} more rates by hand; the break rule "
          f"on both sides of half; helpers billed; {len(alike)} look-alike names not priced; {len(prices['models'])} models in the table)")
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
    print(f"budget.bill installed: {install(a.repo)}")
