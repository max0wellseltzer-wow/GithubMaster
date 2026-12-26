"""Tell the owner, once, when a session's spend passes the limit set for it, and name the handbrief.

    python <GithubMaster>/loadout/kits/limit/budget/budget.cap/install.py <repo> [--limit <dollars>] [--usd-in X --usd-out Y]
    python install.py --selftest

Installs budget.bill (the transcript reader and the list prices), copies budget_cap.py to <repo>/.claude/hooks/ and
adds it as a Stop and a UserPromptSubmit hook; the limit and, for an owner whose prices are not the list's, the prices
(dollars per million tokens) go in the settings' env: GHM_CAP_USD, GHM_CAP_USD_IN, GHM_CAP_USD_OUT. A message that
starts with `cap: <dollars>` sets the limit for its own session, over the settings'. After each reply the hook compares the session's spend so far with the limit;
past it, one line to the owner, once a session (budget_cap.py's docstring says where the spend comes from).
Why: every request re-reads the whole history, so a long task's spend grows faster than anyone sees (Anthropic,
"Manage costs effectively"); ticket 18's budget family: "a stop when a task's spend passes a set limit". It tells
and never stops: a cap that ends a run fails its card under the limit and throws away the work in flight over it;
packet.handbrief keeps that work for a /clear.
The card says it reads budget.meter's file. It does not, and needs no budget.meter: that file (`.claude/price.json`
on the branch claude/eloquent-feynman-jrvk5k, `.claude/state/price.json` on claude/wizardly-gates-l99u1d; neither is
on master) holds the price of the NEXT turn, not what was spent, so the cap reads the transcript through bill.py.
Cost every session: one hook run after every reply and one at every prompt (0.06 s for a 1.5 MB transcript and its six helpers'
transcripts, cloud, 2026-11-24). No tokens: the line is a systemMessage, shown to the owner and not sent to the
model (seen: a resumed second turn was 34,724 input tokens after the cap spoke and 34,725 when it had not, and the
model, asked, had seen no such message). One line, once.
Quality floor (the card's): it never speaks under the limit; answers under it are unchanged (it prints nothing).
Kill test: it stops a run under its limit. It cannot: it never blocks and exits 0 on every path (selftest).
Seen on real data, 2026-11-24, this machine: in two real headless sessions (haiku) it spoke once over a limit of
$0.000001 and was silent under $100, and both ran to their answer. Replayed at each of the 4 real Stops of the lead
session's transcript, with a limit set between two Stops, it spoke at exactly the first Stop past it, 4 of 4, and
never again. Claude Code's own cost (`cost-state`) priced haiku 5.5 at exactly $0.10 in and $0.50 out per million
on three runs; on a session with a /compact it was $0.00729 where the transcript's requests come to $0.0052 at those
prices: 29% was the compaction's own call, which no request line shows (bill.py now finds it in the running
total and the cap adds it, 2026-11-24). The lead session's helpers'
transcripts held 3.6 times the lead's own input-side spend: a cap on the lead alone would have been far short.
Before 2026-12-24 it took a cache read for 0.1 of input on every model and so counted double on Opus 5.6 ($0.12
told, $0.06 true), and with no prices given it was silent in a running session. Now each request is priced at its
model's own row, by default at the list prices. A model with no row counts for nothing unless prices are given, and
the line says how many tokens that leaves out. A limit or price that is 0, nan or inf is
refused; with bill.py missing the hook still exits 0 and uses Claude Code's own total (selftest).
Not measured: a bench row; whether a session that is told ends sooner. Safe to run again.
"""
from __future__ import annotations

import json
import math
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")   # loadout/, at any depth
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

HOOK = 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/budget_cap.py"'
BILL = HERE.parent / "budget.bill" / "install.py"


def install(repo: Path, limit: float | None = None, usd_in: float | None = None, usd_out: float | None = None) -> Path:
    repo = Path(repo).resolve()
    if any(value is not None and not (math.isfinite(value) and value > 0) for value in (limit, usd_in, usd_out)):
        raise SystemExit("REFUSED: a limit or a price must be a number over 0. Nothing was written.")
    settings_merge.piece(BILL).install(repo)
    dest = repo / ".claude" / "hooks" / "budget_cap.py"
    shutil.copyfile(HERE / "budget_cap.py", dest)
    given = {"GHM_CAP_USD": limit, "GHM_CAP_USD_IN": usd_in, "GHM_CAP_USD_OUT": usd_out}
    settings_merge.env(repo, {name: str(value) for name, value in given.items() if value is not None}, replace=True)
    settings_merge.merge(repo, {"Stop": [{"hooks": [{"type": "command", "command": HOOK}]}],
                                "UserPromptSubmit": [{"hooks": [{"type": "command", "command": HOOK}]}]})
    settings_merge.ignore(repo, [".claude/budget-cap.said"], "budget.cap: the sessions already told, this clone's own")
    return dest


def said(limit: float | None, usd_in: float | None, usd_out: float | None) -> str:
    """The installer's last line: the limit, and whose prices count. One price alone counts for nothing, and it says so."""
    if not limit:
        return "budget.cap installed, no limit set yet (--limit, or a message that starts with `cap: <dollars>`)"
    import budget_cap
    line = f"budget.cap installed, limit {budget_cap.dollars(limit)}"
    if bool(usd_in) != bool(usd_out):
        return line + ". WARNING: one price alone is not used; give both --usd-in and --usd-out. List prices count until then."
    return line + (" at the prices given" if usd_in else " at list prices")


def selftest() -> int:
    import tempfile
    bad, repo = [], Path(tempfile.mkdtemp())
    hook = install(repo, 0.5, 1.0, 5.0)
    install(repo, 0.5)
    settings = json.loads((repo / ".claude" / "settings.json").read_text(encoding="utf-8"))
    bad += ["the Stop hook is missing or written twice"] * (json.dumps(settings["hooks"]["Stop"]).count("budget_cap.py") != 1)
    bad += [f"the env is not the limit and prices given: {settings.get('env')}"] * (
        {k: settings["env"].get(k) for k in ("GHM_CAP_USD", "GHM_CAP_USD_IN", "GHM_CAP_USD_OUT")} != {
            "GHM_CAP_USD": "0.5", "GHM_CAP_USD_IN": "1.0", "GHM_CAP_USD_OUT": "5.0"})
    bad += ["bill.py is not beside it"] * (not (repo / ".claude" / "hooks" / "bill.py").is_file())
    for wrong in (0, float("nan"), float("inf")):
        try:
            install(repo, wrong)
            bad.append(f"a limit of {wrong} was accepted")
        except SystemExit:
            pass
    bad += ["--limit alone did not say whose prices count"] * ("list prices" not in said(0.5, None, None) or "WARNING" in said(0.5, None, None))
    bad += ["--limit with prices gave a warning"] * ("WARNING" in said(0.5, 1.0, 5.0))
    bad += ["the prompt hook is missing or written twice"] * (json.dumps(settings["hooks"]["UserPromptSubmit"]).count("budget_cap.py") != 1)
    bad += ["one price alone was taken for both"] * ("WARNING" not in said(0.5, 1.0, None) or "WARNING" not in said(0.5, None, 5.0))
    import budget_cap
    bad += [f"dollars read {budget_cap.dollars(1.5)!r}, {budget_cap.dollars(0.99)!r}"] * (
        budget_cap.dollars(1.5) != "$1.50" or budget_cap.dollars(0.99) != "$0.99" or budget_cap.dollars(0.000001) != "$0.000001")
    bad += ["a bad GHM_CAP_USD was a limit"] * (budget_cap.number("abc") != 0.0 or budget_cap.number("-3") != 0.0
                                                 or budget_cap.number(None) != 0.0)

    def say(name: str, events: list, session: str = "s1", **env: str) -> str | None:
        path = repo / f"{name}.jsonl"
        path.write_text("\n".join(map(json.dumps, events)) + "\n", encoding="utf-8")
        done = subprocess.run([sys.executable, "-S", "-B", str(hook)], input=json.dumps(
            {"session_id": session, "transcript_path": str(path), "cwd": str(repo)}), capture_output=True, text=True,
            env={"CLAUDE_PROJECT_DIR": str(repo), "GHM_CAP_USD": "0.5", **env})
        bad.extend([f"exit {done.returncode} on {name}"] * (done.returncode != 0))
        return json.loads(done.stdout)["systemMessage"] if done.stdout.strip() else None

    cost = lambda usd: {"type": "cost-state", "totalCostUSD": usd}  # noqa: E731
    bad += ["it spoke under the limit"] * bool(say("under", [cost(0.2), cost(0.49)]))
    line = say("over", [cost(0.2), cost(0.61)]) or ""
    bad += [f"over the limit it did not say the last total: {line!r}"] * ("$0.61" not in line or "limit of $0.5." not in line)
    bad += ["it named a handbrief that is not there"] * ("install packet.handbrief" not in line)
    bad += ["it spoke twice in one session"] * bool(say("over", [cost(0.9)]))
    brief = say("over", [cost(0.9)], "s2", GHM_PACKET="brief") or ""
    bad += [f"another session was not told, or the handbrief not named: {brief!r}"] * ("/clear now" not in brief)
    planted = settings_merge.piece(BILL).planted(plain=True)           # budget.bill's planted session: 6 requests and a helper
    bad += ["a transcript with no cost and no prices given was not priced at the table"] * (
        "list prices" not in (say("tokens", planted, "s3", GHM_CAP_USD="0.0001") or ""))
    helper = repo / "tokens" / "subagents"
    helper.mkdir(parents=True)
    (helper / "agent-a.jsonl").write_text(json.dumps({**planted[2], "isSidechain": True, "message": {**planted[2]["message"], "id": "ha"}})
                                          + "\n", encoding="utf-8")  # its own request id: a message id shared with the lead is billed once
    sys.path.insert(0, str(HERE))
    import budget_cap
    alone = (83500 * 0.1 + 104800 * 2 + 700 * 1.25 + 70 + 370 * 5) / 1e6          # bill's own selftest total
    got, _ = budget_cap.spent(repo / "tokens.jsonl", 1.0, 5.0)
    want = alone + (9900 * 2 + 100 * 1.25 + 10 + 50 * 5) / 1e6
    bad += [f"tokens priced {got}, not {want} (the helper's transcript beside it included)"] * (abs((got or 0) - want) > 1e-12)
    (repo / "both.jsonl").write_text("\n".join(map(json.dumps, [*planted, cost(0.25)])) + "\n", encoding="utf-8")
    bad += ["of the two lower bounds the smaller was taken"] * (
        budget_cap.spent(repo / "both.jsonl", 1.0, 5.0)[0] != 0.25 or budget_cap.spent(repo / "both.jsonl", 10.0, 50.0)[0] <= 0.25)
    def big(n: int, model: str) -> dict:
        return {"type": "assistant", "message": {"id": f"b{n}", "model": model, "usage": {
            "input_tokens": 0, "cache_read_input_tokens": 150000, "output_tokens": 0}}}
    # 150,000 tokens read from the cache on Opus 5.6 are $0.03 (its read price is 0.05 of input, not 0.1): two are $0.06
    for name, model, at, want in (("the table's prices", "claude-opus-5-6", (0.0, 0.0), 0.06), ("prices given", "claude-opus-5-6", (4.0, 20.0), 0.06),
                                  ("a model with no row, prices given", "some-model-9", (4.0, 20.0), 0.12), ("a model with no row", "some-model-9", (0.0, 0.0), None)):
        (repo / "big.jsonl").write_text("\n".join(json.dumps(big(n, model)) for n in (1, 2)) + "\n", encoding="utf-8")
        got = budget_cap.spent(repo / "big.jsonl", *at)[0]
        bad += [f"two cache reads of 150,000 tokens at {name}: {got}, not {want}"] * (got != want and abs((got or 0) - (want or 9)) > 1e-12)
    def ask(text: str, session: str) -> str:
        return subprocess.run([sys.executable, "-S", "-B", str(hook)], input=json.dumps({"hook_event_name": "UserPromptSubmit", "prompt": text,
                              "session_id": session, "cwd": str(repo)}), capture_output=True, text=True, env={"CLAUDE_PROJECT_DIR": str(repo)}).stdout
    bad += ["`cap: 0.05` was not taken"] * ("$0.05" not in ask("cap: $0.05 and fix the bug", "w1"))
    bad += ["a plain prompt was taken for a cap"] * bool(ask("cap: the bottle", "w1") + ask("set the cap to 5", "w1"))
    twice = [big(1, "claude-opus-5-6"), big(2, "claude-opus-5-6")]
    bad += ["the owner's `cap:` did not hold, or not over the settings' limit"] * ("limit of $0.05" not in (say("worded", twice, "w1", GHM_CAP_USD="9") or ""))
    bad += ["one session's `cap:` held in another"] * bool(say("worded", twice, "w2", GHM_CAP_USD="9"))
    line = say("tokens", planted, "s4", GHM_CAP_USD="0.000001", GHM_CAP_USD_IN="1", GHM_CAP_USD_OUT="5") or ""
    bad += [f"a priced transcript past the limit was not told: {line!r}"] * ("prices given" not in line)
    bad += [f"a tiny limit is not plain dollars: {line!r}"] * ("limit of $0.000001." not in line)
    lone = repo / "lone" / ".claude" / "hooks"
    lone.mkdir(parents=True)
    shutil.copyfile(HERE / "budget_cap.py", lone / "budget_cap.py")
    alone = subprocess.run(
        [sys.executable, "-S", "-B", str(lone / "budget_cap.py")], input=json.dumps({"transcript_path": str(repo / "over.jsonl")}),
        capture_output=True, text=True, env={"GHM_CAP_USD": "0.5", "GHM_CAP_USD_IN": "1", "GHM_CAP_USD_OUT": "5",
                                             "CLAUDE_PROJECT_DIR": str(lone.parent.parent)})
    bad += [f"with no bill.py the hook broke or lost Claude Code's own total: {alone.stderr or alone.stdout!r}"] * (
        alone.stderr != "" or "$0.9 (Claude Code" not in alone.stdout)
    bad += ["GHM_CAP_USD=nan was taken as a limit"] * bool(say("over", [cost(0.9)], "s5", GHM_CAP_USD="nan"))
    bad += ["garbage on stdin broke the hook"] * (subprocess.run([sys.executable, "-S", "-B", str(hook)], input="[1",
                                                                  capture_output=True, text=True).returncode != 0)
    for item in bad:
        print("  " + item)
    print("BUDGET CAP FAILED" if bad else "BUDGET CAP OK (silent under, once over, the larger of two short counts, helpers priced)")
    return 1 if bad else 0


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("repo", nargs="?", type=Path)
    ap.add_argument("--limit", type=float, help="dollars a session may spend before the owner is told")
    ap.add_argument("--usd-in", type=float, help="input price, dollars per million tokens (for a transcript with no cost)")
    ap.add_argument("--usd-out", type=float, help="output price, dollars per million tokens")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        sys.exit(selftest())
    if a.repo is None:
        ap.error("a repo is required (or --selftest)")
    install(a.repo, a.limit, a.usd_in, a.usd_out)
    sys.path.insert(0, str(HERE))
    print(said(a.limit, a.usd_in, a.usd_out))
