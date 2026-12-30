"""A price meter: once a conversation is long, the session is told what the next turn costs and that a /clear is cheaper.

    python <GithubMaster>/loadout/kits/limit/budget/budget.meter/install.py <repo> [--threshold <tokens>]
    python install.py --selftest

Why: every turn re-reads the whole conversation, and neither the session nor its owner sees that price grow.
Copies budget_meter.py to .claude/hooks/, with prices.json (budget.bill's list prices) beside it, and adds the hook
as a UserPromptSubmit and a Stop hook (its docstring says what it reads and writes), sets GHM_PRICE_THRESHOLD in the
workspace's settings (150000 tokens; --threshold changes it, a threshold the workspace already has is kept otherwise;
one that is not a whole number counts as 150000, to the hook as well) and has git ignore .claude/state/.
Cost per session: nothing read at start. Two hook runs per turn, each reading the transcript's last 400,000 bytes and
writing .claude/state/price.json (about 250 bytes). Into context: nothing under the threshold; over it, one line of
about 340 bytes, once, and again each time the context grew by another 50,000 tokens (until 2026-12-24 at every
prompt). Dollar figures are list prices in prices.json, to be checked against the pricing
page; a model not in it gives "unknown-model", with a "fault" in the file that says why. Refuses, before writing, a
repo that is not a folder and a threshold under 1. Stacks on anything; packet.state writes the handoff the line asks
for. Safe to run again.
Also writes .claude/layers/price.json (the price layer of the layer contract, ticket 19; ignored by git like state).
Quality floor, Max's of 2026-11-28 (replaces the card's 5%, which was not met): the published warm price is never more
than 10% above the input side the next request is billed. `budget_meter.py --check <transcript>` counts the breaks.
Measured (this session's own transcript, one lead on fable-5-2, 2026-11-28): 53 of 381 next requests broke it, median
ratio 0.92, worst 2.92 times the billed input side. The floor is therefore NOT met on that transcript.
Quality floor (kept, the bench's): on workshop/vaults/wayfinder/first-whole-preset/read-task/wide-exam.toml, a preset
with this piece loses no right answer against the same preset without it (0 lost, three runs a side); under the
threshold the context is byte for byte the same, so any difference there is a fault of the piece. Not measured on the
bench: whether a session that is shown the line does /clear sooner.
"""

from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")   # loadout/, at any depth
sys.path[:0] = [str(G), str(HERE)]
import settings_merge  # noqa: E402
import budget_meter  # noqa: E402

HOOK = 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/budget_meter.py"'


def install(repo: Path, threshold: int | None = None) -> int:
    repo = Path(repo).resolve()
    settings_merge.repo_folder(repo)
    if threshold is not None and threshold < 1:
        raise SystemExit(f"REFUSED: a threshold of {threshold} tokens is no threshold; give 1 or more.")
    dest = repo / ".claude" / "hooks" / "budget_meter.py"
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(HERE / "budget_meter.py", dest)
    shutil.copyfile(HERE.parent / "budget.bill" / "prices.json", dest.parent / "prices.json")
    hook = [{"type": "command", "command": HOOK}]
    settings_merge.merge(repo, {"UserPromptSubmit": [{"hooks": hook}], "Stop": [{"hooks": [dict(hook[0])]}]})
    settings_merge.ignore(repo, [".claude/state/", ".claude/layers/"], "budget.meter")
    return budget_meter.limit(settings_merge.env(repo, {"GHM_PRICE_THRESHOLD": str(threshold or budget_meter.DEFAULT)},
                                                 replace=threshold is not None)["GHM_PRICE_THRESHOLD"])


def selftest() -> int:
    import tempfile
    repo = Path(tempfile.mkdtemp())
    try:
        bad = cases(repo)
    finally:
        shutil.rmtree(repo, ignore_errors=True)
    for item in bad:
        print("  " + item)
    print("BUDGET METER FAILED" if bad else f"BUDGET METER OK ({len(budget_meter.table()['models'])} models priced, default {budget_meter.DEFAULT} tokens)")
    return 1 if bad else 0


def cases(repo: Path) -> list:
    import os
    import subprocess
    bad = []
    for refused in (lambda: install(repo / "absent"), lambda: install(repo, 0)):
        try:
            refused()
            bad.append("a missing folder or a threshold of 0 was accepted")
        except SystemExit:
            pass
    bad += ["a refusal wrote something"] * any(repo.iterdir())
    install(repo)
    bad += ["the installed hook has no prices.json beside it"] * (not (repo / ".claude" / "hooks" / "prices.json").is_file())
    bad += ["a second run changed the threshold it was not given"] * (install(repo, 9000) != 9000 or install(repo) != 9000)
    target = repo / ".claude" / "settings.json"
    settings = json.loads(target.read_text(encoding="utf-8"))
    bad += [f"{event}: not one hook after three runs" for event in ("UserPromptSubmit", "Stop") if len(settings["hooks"][event]) != 1]
    settings["env"]["GHM_PRICE_THRESHOLD"] = "150k"
    target.write_text(json.dumps(settings), encoding="utf-8")
    try:
        bad += ["a threshold that is no number was not read as the default"] * (install(repo) != budget_meter.DEFAULT)
    except ValueError:
        bad.append("a threshold that is no number in the settings stopped the installer")

    def said(tokens: int, model: str = "claude-fable-5-2") -> str:
        return json.dumps({"type": "assistant", "message": {"model": model, "usage": {
            "input_tokens": 12, "cache_read_input_tokens": tokens - 512, "cache_creation_input_tokens": 500}}})

    def billed(model: str, i: int, o: int, r: int, w5: int, w1: int) -> str:
        """An assistant line whose usage says what it read, wrote (by lifetime) and answered."""
        return json.dumps({"type": "assistant", "message": {"model": model, "usage": {
            "input_tokens": i, "output_tokens": o, "cache_read_input_tokens": r, "cache_creation_input_tokens": w5 + w1,
            "cache_creation": {"ephemeral_5m_input_tokens": w5, "ephemeral_1h_input_tokens": w1}}}})

    def turn(tokens: int, model: str = "claude-fable-5-2") -> str:
        return "\n".join([json.dumps(e) for e in (
            {"type": "user", "message": {"content": "first"}},
            {"type": "user", "isMeta": True, "message": {"content": "a caveat, not a prompt"}},
            {"type": "user", "isMeta": True, "message": {"content": [{"type": "text", "text": "nor is this"}]}},
            {"type": "assistant", "message": {"model": model, "usage": {"input_tokens": 3}}},
            {"type": "user", "message": {"content": [{"type": "tool_result", "content": "ok"}]}},
            {"type": "user", "message": {"content": "why is tool_result empty?"}})] + [said(tokens, model), json.dumps(
                {"type": "assistant", "isSidechain": True, "message": {"model": model, "usage": {"input_tokens": 7}}})])

    def run(text: str | None, event: str = "UserPromptSubmit", limit: str | None = "150000") -> tuple:
        talk, saved = repo / "talk.jsonl", repo / ".claude" / "state" / "price.json"
        if saved.is_file():
            saved.unlink()
        if text is not None:
            talk.write_text(text, encoding="utf-8")
        env = {k: v for k, v in os.environ.items() if k != "GHM_PRICE_THRESHOLD"}
        env.update({"CLAUDE_PROJECT_DIR": str(repo)}, **({} if limit is None else {"GHM_PRICE_THRESHOLD": limit}))
        done = subprocess.run([sys.executable, "-S", "-B", str(repo / ".claude" / "hooks" / "budget_meter.py")],
                              input=json.dumps({"hook_event_name": event, "cwd": str(repo), "transcript_path":
                                                str(talk if text is not None else repo / "absent.jsonl")}),
                              capture_output=True, text=True, env=env)
        return done.returncode, done.stdout.strip(), json.loads(saved.read_text(encoding="utf-8")) if saved.is_file() else None

    planted = repo / "floor.jsonl"                       # the quality floor, on a planted pair of requests
    first = billed("claude-fable-5-2", 3, 500, 0, 0, 50000)
    planted.write_text("\n".join([first, billed("claude-fable-5-2", 3, 10, 50003, 0, 500)]), encoding="utf-8")
    bad += ["a next request that bills the held context broke the floor"] * (budget_meter.check(str(planted), budget_meter.table())["broke"] != 0)
    planted.write_text("\n".join([first, billed("claude-fable-5-2", 3, 10, 0, 0, 0)]), encoding="utf-8")
    bad += ["a next request that bills none of the held context was not counted as a break"] * (
        budget_meter.check(str(planted), budget_meter.table())["broke"] != 1)
    code, line, state = run(turn(40000))
    bad += ["under the threshold it spoke"] * bool(line)
    bad += ["under the threshold the state is wrong"] * (state != {"context_tokens": 40000, "next_turn_usd_at_read_price": 0.008,
                                                                    "next_turn_usd_cold": 0.64, "write_lifetime": "1h", "turn": 2})
    code, line, state = run(turn(400000))
    layer_file = repo / ".claude" / "layers" / "price.json"
    bad += ["the price layer file is missing or not the state's numbers"] * (
        not layer_file.is_file() or json.loads(layer_file.read_text(encoding="utf-8")) != {**state, "layer": "price"})
    bad += ["over the threshold the line lacks the size, the price or /clear"] * any(w not in line for w in ("400,000", "$0.08", "/clear"))
    bad += ["the line is not one line"] * (line.count("\n") > 0)
    bad += ["at Stop it spoke, or wrote no state"] * (run(turn(400000), "Stop")[1:] != ("", state))
    bad += ["a byte order mark lost the first line"] * (run("﻿" + turn(400000))[2] != state)
    bad += ["a dated id of a priced model got no price"] * (run(said(400000, "claude-fable-5-2-20261101"))[2] != {**state, "turn": 0})
    for model in ("some-model-9", "claude-fable-5-3", "claude-fable-5-10"):
        code, line, state = run(said(400000, model))
        bad += [f"the unknown model {model} got a number"] * (state is None or state["next_turn_usd_at_read_price"] != budget_meter.UNKNOWN
                                                              or "$" in line or budget_meter.UNKNOWN not in line)
    junk = '{"type": "assistant", "message": {"usage": "many"}}\n{"type": "assistant", "message": {"usage": {"input_tokens": Infinity}}}\nnot json\n[1, 2]\n\x00'
    for name, text in (("malformed", junk), ("empty", ""), ("missing", None),
                       ("compacted", said(400000) + "\n" + json.dumps({"type": "system", "subtype": "compact_boundary"}))):
        code, line, state = run(text)
        bad += [f"a {name} transcript: it spoke, failed, or wrote no fault"] * (code != 0 or line != "" or not state or "fault" not in state)
    bad += ["bad lines before a good one silenced it"] * (not run(junk + "\n" + said(400000))[1])
    bad += ["an event with a usage of zeros hid the size"] * (not run(said(400000) + "\n" + json.dumps(
        {"type": "assistant", "message": {"model": "<synthetic>", "usage": {"input_tokens": 0, "cache_read_input_tokens": 0}}}))[1])
    bad += ["one token over the threshold it was silent"] * (not run(turn(150001))[1])
    bad += ["exactly at the threshold it spoke"] * bool(run(turn(150000))[1])
    for limit in ("150k", None):
        bad += [f"with the threshold {limit}, not the default: silent over it, loud at it, or no state"] * (
            not run(turn(150001), limit=limit)[1] or run(turn(150000), limit=limit)[1:] != ("", {
                "context_tokens": 150000, "next_turn_usd_at_read_price": 0.03, "next_turn_usd_cold": 2.4,
                "write_lifetime": "1h", "turn": 2}))

    def prompt(tokens: int, session: str = "s1") -> str:
        """The line at one prompt of a session whose context is `tokens`."""
        (repo / "talk.jsonl").write_text(said(tokens, "claude-opus-5-6"), encoding="utf-8")
        return subprocess.run([sys.executable, "-S", "-B", str(repo / ".claude" / "hooks" / "budget_meter.py")], input=json.dumps(
            {"hook_event_name": "UserPromptSubmit", "cwd": str(repo), "session_id": session, "transcript_path": str(repo / "talk.jsonl")}),
            capture_output=True, text=True, env={**os.environ, "CLAUDE_PROJECT_DIR": str(repo), "GHM_PRICE_THRESHOLD": "150000"}).stdout
    spoke = [bool(prompt(n)) for n in (160000, 161000, 209000, 210000, 215000, 40000, 160000)]
    bad += [f"at 160, 161, 209, 210, 215, 40 (compacted) and 160 thousand tokens it spoke {spoke}"] * (
        spoke != [True, False, False, True, False, False, True])
    bad += ["another session was not told"] * (not prompt(160000, "s2"))
    bad += ["Opus 5.6 has no price"] * ("$0.03" not in prompt(160000, "s3"))

    # The tail: only the last 400,000 bytes are read. A transcript over that size is priced from its latest request;
    # one whose only request lies further back has none in what is read, and says so, where a whole-file read finds it.
    filler = ('{"type": "user", "message": {"content": "' + "y" * 990 + '"}}\n') * 500          # about 500 KB of prompts
    code, line, state = run(said(1000) + "\n" + filler + said(400000))
    bad += [f"a transcript over 400 KB: state {state}"] * (state is None or state.get("context_tokens") != 400000 or "fault" in state)
    code, line, state = run(said(400000) + "\n" + filler)
    bad += ["a request more than 400 KB back was read"] * (state is None or "fault" not in state or "context_tokens" in state)

    # Cold and warm prices, by hand, sonnet 5.5 (read 0.10; a 5-minute write 2.0 x 1.25 = 2.5, a 1-hour write 2.0 x 2 = 4,
    # per million). It held 10 + 21000 + 3000 = 24010 and answered 1000: the context is 25010.
    #   5-minute write: warm 24010 x 0.10 + 1000 x 2.5 = 4901 -> 0.004901; cold 25010 x 2.5 = 62525 -> 0.062525
    #   1-hour write:   warm 24010 x 0.10 + 1000 x 4 = 6401 -> 0.006401;   cold 25010 x 4 = 100040 -> 0.10004
    sonnet = "claude-sonnet-5-5"
    code, line, state = run(billed(sonnet, 10, 1000, 21000, 3000, 0))
    bad += [f"a 5-minute request, by hand: {state}"] * (state != {"context_tokens": 25010, "next_turn_usd_at_read_price": 0.004901,
                                                             "next_turn_usd_cold": 0.062525, "write_lifetime": "5m", "turn": 0})
    code, line, state = run(billed(sonnet, 10, 1000, 21000, 0, 3000))
    bad += [f"a 1-hour request, by hand: {state}"] * (state != {"context_tokens": 25010, "next_turn_usd_at_read_price": 0.006401,
                                                             "next_turn_usd_cold": 0.10004, "write_lifetime": "1h", "turn": 0})

    # The lifetime: the last request that wrote anything sets it. A 5-minute session whose last request wrote nothing is
    # still 5m: held 25010, answered 500, context 25510: warm 25010 x 0.10 + 500 x 2.5 = 3751 -> 0.003751; cold 25510 x 2.5 = 63775 -> 0.063775.
    # A session that has written nothing yet is priced at 1h and says so: 1000 held, answered 10: warm 140 -> 0.00014; cold 1010 x 4 = 4040 -> 0.00404.
    code, line, state = run(billed(sonnet, 10, 1000, 21000, 3000, 0) + "\n" + billed(sonnet, 10, 500, 25000, 0, 0))
    bad += [f"a 5-minute session whose last request wrote nothing: {state}"] * (state != {
        "context_tokens": 25510, "next_turn_usd_at_read_price": 0.003751, "next_turn_usd_cold": 0.063775, "write_lifetime": "5m", "turn": 0})
    code, line, state = run(billed(sonnet, 1000, 10, 0, 0, 0))
    bad += [f"a session with no write yet: {state}"] * (state != {
        "context_tokens": 1010, "next_turn_usd_at_read_price": 0.00014, "next_turn_usd_cold": 0.00404,
        "write_lifetime": "1h (no write seen)", "turn": 0})

    # A request that wrote as much for 5 minutes as for 1 hour is priced at 1h, the dearer (as --check does).
    code, line, state = run(billed(sonnet, 10, 1000, 21000, 1500, 1500))
    bad += [f"a tie of 5m and 1h writes was not 1h: {state}"] * ((state or {}).get("write_lifetime") != "1h")
    # A prompt sent as a list of text blocks (a pasted image does this) is a turn; a tool result is not.
    listed = json.dumps({"type": "user", "message": {"content": [{"type": "text", "text": "look"}, {"type": "image"}]}})
    code, line, state = run(listed + "\n" + said(400000))
    bad += [f"a prompt sent as blocks was not counted as a turn: {state}"] * ((state or {}).get("turn") != 1)
    # Faults are written, not crashed on: no transcript_path, and no prices.json to read.
    bad += ["no transcript_path gave no fault"] * ("fault" not in budget_meter.measure(None, budget_meter.table()))
    (repo / ".claude" / "hooks" / "prices.json").unlink()
    code, line, state = run(said(400000))
    bad += [f"a missing prices.json was not a fault in the file: {state}"] * (
        code != 0 or not state or "prices.json cannot be read" not in state.get("fault", ""))
    install(repo)
    # The threshold: 1 is the least the installer takes, so 1 is a threshold, not the default.
    bad += [f"a threshold of 1 was read as {budget_meter.limit('1')}"] * (budget_meter.limit("1") != 1)

    # --check by hand, sonnet 5.5. A 5-minute request held 10 + 21000 + 3000 = 24010 and answered 1000: warm
    # 24010 x 0.10 + 1000 x 2.5 = 4901. The next one bills 10 x 2 + 24010 x 0.10 + 1000 x 2.5 = 4921: ratio 4901/4921, no break
    # (priced at 1h the warm price would be 6401, a break). A usage with no input_tokens is 0 of them, and a
    # usage with no cache_creation wrote for 1 hour.
    floor = budget_meter.check
    planted.write_text("\n".join([billed(sonnet, 10, 1000, 21000, 3000, 0), billed(sonnet, 10, 10, 24010, 1000, 0)]), encoding="utf-8")
    got = floor(str(planted), budget_meter.table())
    bad += [f"--check on a 5-minute pair, by hand 4901/4921: {got}"] * (
        got["broke"] != 0 or got["pairs_priced"] != 1 or abs((got["worst_ratio"] or 0) - 4901 / 4921) > 1e-12)
    # A tie, 1500 written for 5 minutes and 1500 for 1 hour, is priced at 1h: warm 24010 x 0.10 + 1000 x 4 = 6401, the
    # same next request bills 4921, ratio 6401/4921, a break (at 5m it would be 4901/4921, none).
    planted.write_text("\n".join([billed(sonnet, 10, 1000, 21000, 1500, 1500), billed(sonnet, 10, 10, 24010, 1000, 0)]), encoding="utf-8")
    got = floor(str(planted), budget_meter.table())
    bad += [f"--check on a 5m/1h tie, by hand 6401/4921 at the 1-hour price: {got}"] * (
        got["broke"] != 1 or abs((got["worst_ratio"] or 0) - 6401 / 4921) > 1e-12)
    bare = {"type": "assistant", "message": {"model": sonnet, "usage": {"output_tokens": 1000, "cache_read_input_tokens": 21000,
                                                                         "cache_creation_input_tokens": 3000}}}
    planted.write_text("\n".join([json.dumps(bare), billed(sonnet, 10, 10, 24000, 1000, 0)]), encoding="utf-8")
    got = floor(str(planted), budget_meter.table())     # held 24000; 1h: warm 2400 + 4000 = 6400; billed 20 + 2400 + 2500 = 4920
    bad += [f"--check on a usage with no input_tokens or cache_creation, by hand 6400/4920: {got}"] * (
        abs((got["worst_ratio"] or 0) - 6400 / 4920) > 1e-12)
    planted.write_text("\n".join([first, json.dumps({"type": "system", "subtype": "compact_boundary"}), first]), encoding="utf-8")
    got = floor(str(planted), budget_meter.table())
    bad += [f"a pair across a /compact was not one unpriced pair: {got}"] * ((got["unpriced"], got["pairs_priced"]) != (1, 0))

    # The fault: a model the price table does not list gets the status word and the reason in the file, and the line says so.
    code, line, state = run(billed("some-other-model", 10, 10, 0, 0, 0), limit="10")
    bad += ["an unknown model: no unknown-model prices, or no fault naming it, or no line saying so"] * (
        state is None or state.get("next_turn_usd_at_read_price") != budget_meter.UNKNOWN or state.get("next_turn_usd_cold") != budget_meter.UNKNOWN
        or "some-other-model" not in state.get("fault", "") or state.get("context_tokens") != 20 or "a price not known" not in line)
    code, line, state = run(billed("claude-fable-5-2", 10, 10, 0, 0, 0))
    bad += ["a priced model carries a fault"] * ("fault" in (state or {}))

    return bad


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("repo", nargs="?", type=Path)
    ap.add_argument("--threshold", type=int, metavar="TOKENS", help="context size past which the line is printed (150000)")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        sys.exit(selftest())
    if a.repo is None:
        ap.error("a repo is required (or --selftest)")
    print(f"budget.meter installed (speaks past {install(a.repo, a.threshold):,} tokens)")
