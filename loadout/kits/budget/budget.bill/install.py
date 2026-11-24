"""What a finished session cost, by kind of token, and the turns where its prompt cache broke.

    python <GithubMaster>/loadout/kits/budget/budget.bill/install.py <repo>
    python install.py --selftest

Copies bill.py and prices.json to <repo>/.claude/hooks/ (bill.py's docstring is the command and what a cache break
is). Why: a session's total says nothing about which kind of token made it, and one request that writes the whole
context again can cost more than fifty that read it; neither shows until the transcript is read request by request.
The prices are a data file that names its source and the day it was read: a price that changed is one edit there,
and a model the file lacks is reported as not priced, never guessed.

nearest: the bench's `cost_list_usd` (one total a run, taken from Claude Code's own result); delta: the same run split
by kind of token and by request, from the transcript alone, with every cache break named.
Cost every session: none. No hook, no setting, nothing read at start; one process when the command is run.
Quality floor, written before testing (card 006 of ticket 19): its total is within 1% of the bench row's
`cost_list_usd` on 10 kept transcripts.
Measured: the selftest only (planted transcripts whose bill is worked out by hand in the test). The floor is NOT
measured: no kept transcript with a bench row was on the machine this was built on (a cloud container), so how
close its total comes to Claude Code's own is not known. Until it is, read its totals as this file's arithmetic.
Safe to run again.
"""

import json
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = HERE.parents[2]
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

FILES = ("bill.py", "prices.json")


def install(repo: Path) -> Path:
    dest = Path(repo).resolve() / ".claude" / "hooks"
    dest.mkdir(parents=True, exist_ok=True)
    for name in FILES:
        shutil.copyfile(HERE / name, dest / name)
    return dest / FILES[0]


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
    bad += ["a price is not a positive number"] * any(not (v > 0) for rate in prices["models"].values() for v in (rate["in"], rate["out"], rate["read"]))

    for item in bad:
        print("  " + item)
    print("BUDGET BILL FAILED" if bad else f"BUDGET BILL OK (5 kinds to the cent of a hand-worked bill; 1 planted break named; {len(prices['models'])} models priced)")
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
