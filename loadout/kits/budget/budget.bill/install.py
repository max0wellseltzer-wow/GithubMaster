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


def planted() -> list[dict]:
    """Six requests: request 4 reads a 40,000-token output (the bloat); request 6 reads almost nothing (the break).
    Request 2 is written twice (one line a content block) and one helper request rides along."""
    def request(ident: str, got: int, wrote: int, out: int, helper: bool = False) -> dict:
        return {"type": "assistant", "isSidechain": helper, "message": {"id": ident, "usage": {
            "input_tokens": 10, "cache_read_input_tokens": got, "cache_creation_input_tokens": wrote, "output_tokens": out,
            "cache_creation": {"ephemeral_1h_input_tokens": wrote - 100, "ephemeral_5m_input_tokens": 100}}}}
    hook = {"type": "attachment", "attachment": {"type": "hook_success", "hookName": "SessionStart:startup",
                                                 "command": "command hook 1", "content": "fractal: " + "x" * 91}}
    return [hook, hook, request("a", 0, 10000, 50), request("b", 10000, 500, 50), request("b", 10000, 500, 50),
            request("c", 10500, 500, 50), request("h", 0, 3000, 70, helper=True), request("d", 11000, 40000, 50),
            request("e", 51000, 500, 50), request("f", 1000, 51000, 50)]


def selftest() -> int:
    import tempfile
    sys.path.insert(0, str(HERE))
    import bill
    bad, repo = [], Path(tempfile.mkdtemp())
    install(repo)
    bad += ["the copy is not the piece's file"] * (install(repo).read_bytes() != (HERE / "bill.py").read_bytes())
    log = repo / "t.jsonl"
    log.write_text("\n".join(json.dumps(event) for event in planted()) + "\nnot json\n", encoding="utf-8")
    got = bill.read(log)
    total = {kind: sum(turn[kind] for turn in got["turns"]) for kind in bill.KINDS}
    bad += [f"sums are not the transcript's: {total}"] * (total != {
        "read": 83500, "write_1h": 102500 - 600, "write_5m": 600, "input": 60, "output": 300})
    bad += ["a request written on two lines was counted twice"] * (len(got["turns"]) != 6)
    bad += ["the helper's request is not kept apart"] * (got["helpers"]["write_1h"] != 2900 or got["helpers"]["output"] != 70)
    text = "\n".join(bill.report(got))
    bad += ["the planted bloat request was not named"] * ("largest growth: request 4 held 40,000" not in text)
    bad += ["the planted cache break was not named, or another was"] * ("cache broke at request: 6\n" not in text + "\n")
    bad += ["hook bytes are wrong"] * ("'fractal': 2 times, 200 bytes" not in text)
    bad += ["dollars were printed with no price given"] * ("$" in text)
    priced = "\n".join(bill.report(got, 1.0, 5.0))
    want = (83500 * 0.1 + 104800 * 2 + 700 * 1.25 + 70 + 370 * 5) / 1e6
    bad += [f"dollars are not {want:.4f}"] * (f"${want:.4f}" not in priced)
    for item in bad:
        print("  " + item)
    print("BUDGET BILL FAILED" if bad else "BUDGET BILL OK (6 requests, a planted bloat, a planted break, a helper, hooks)")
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
