"""A price meter: once a conversation is long, each prompt is told what the next turn costs and that a /clear is cheaper.

    python <GithubMaster>/loadout/kits/budget/budget.meter/install.py <repo> [--threshold <tokens>]
    python install.py --selftest

Why: every turn re-reads the whole conversation, and neither the session nor its owner sees that price grow.
Copies budget_meter.py to .claude/hooks/ and adds it as a UserPromptSubmit and a Stop hook (its docstring says
what it reads and writes), sets GHM_PRICE_THRESHOLD in the workspace's settings (150000 tokens; --threshold
changes it, a threshold the workspace already has is kept otherwise; one that is not a whole number counts as
150000, to the hook as well) and has git ignore .claude/state/.
Cost per session: nothing read at start. Two hook runs per turn, each reading the transcript once and writing
.claude/state/price.json (about 80 bytes). Into context: nothing under the threshold; over it, one line of about
310 bytes at every prompt. Dollar figures are list prices in the hook's table, to be checked against the pricing
page; a model not in the table gives "unknown-model". Refuses, before writing, a repo that is not a folder and a
threshold under 1. Stacks on anything; packet.state writes the handoff the line asks for. Safe to run again.
Quality floor: on workshop/vaults/wayfinder/first-whole-preset/read-task/wide-exam.toml, a preset with this piece
loses no right answer against the same preset without it (0 lost, three runs a side); under the threshold the
context is byte for byte the same, so any difference there is a fault of the piece. Not measured on the bench:
neither the floor nor whether a session that is shown the line does /clear sooner.
"""

from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = HERE.parents[2]
sys.path[:0] = [str(G), str(HERE)]
import settings_merge  # noqa: E402
import budget_meter  # noqa: E402

HOOK = 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/budget_meter.py"'


def install(repo: Path, threshold: int | None = None) -> int:
    repo = Path(repo).resolve()
    if not repo.is_dir():
        raise SystemExit(f"REFUSED: {repo} is not a folder.")
    if threshold is not None and threshold < 1:
        raise SystemExit(f"REFUSED: a threshold of {threshold} tokens would speak at every prompt; give 1 or more.")
    dest = repo / ".claude" / "hooks" / "budget_meter.py"
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(HERE / "budget_meter.py", dest)
    hook = [{"type": "command", "command": HOOK}]
    settings_merge.merge(repo, {"UserPromptSubmit": [{"hooks": hook}], "Stop": [{"hooks": [dict(hook[0])]}]})
    settings_merge.ignore(repo, [".claude/state/"], "budget.meter")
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
    print("BUDGET METER FAILED" if bad else f"BUDGET METER OK ({len(budget_meter.READ_PRICE)} models priced, default {budget_meter.DEFAULT} tokens)")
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

    code, line, state = run(turn(40000))
    bad += ["under the threshold it spoke"] * bool(line)
    bad += ["under the threshold the state is wrong"] * (state != {"context_tokens": 40000, "next_turn_usd_at_read_price": 0.008, "turn": 2})
    code, line, state = run(turn(400000))
    bad += ["over the threshold the line lacks the size, the price or /clear"] * any(w not in line for w in ("400,000", "$0.08", "/clear"))
    bad += ["the line is not one line"] * (line.count("\n") > 0)
    bad += ["at Stop it spoke, or wrote no state"] * (run(turn(400000), "Stop")[1:] != ("", state))
    bad += ["a byte order mark lost the first line"] * (run("\ufeff" + turn(400000))[2] != state)
    bad += ["a dated id of a priced model got no price"] * (run(said(400000, "claude-fable-5-2-20261101"))[2] != {**state, "turn": 0})
    for model in ("some-model-9", "claude-fable-5-3", "claude-fable-5-10"):
        code, line, state = run(said(400000, model))
        bad += [f"the unknown model {model} got a number"] * (state is None or state["next_turn_usd_at_read_price"] != budget_meter.UNKNOWN
                                                              or "$" in line or budget_meter.UNKNOWN not in line)
    junk = '{"type": "assistant", "message": {"usage": "many"}}\n{"type": "assistant", "message": {"usage": {"input_tokens": Infinity}}}\nnot json\n[1, 2]\n\x00'
    for name, text in (("malformed", junk), ("empty", ""), ("missing", None),
                       ("compacted", said(400000) + "\n" + json.dumps({"type": "system", "subtype": "compact_boundary"}))):
        bad += [f"a {name} transcript: it spoke, wrote or failed"] * (run(text) != (0, "", None))
    bad += ["bad lines before a good one silenced it"] * (not run(junk + "\n" + said(400000))[1])
    bad += ["an event with a usage of zeros hid the size"] * (not run(said(400000) + "\n" + json.dumps(
        {"type": "assistant", "message": {"model": "<synthetic>", "usage": {"input_tokens": 0, "cache_read_input_tokens": 0}}}))[1])
    bad += ["one token over the threshold it was silent"] * (not run(turn(150001))[1])
    bad += ["exactly at the threshold it spoke"] * bool(run(turn(150000))[1])
    for limit in ("150k", None):
        bad += [f"with the threshold {limit}, not the default: silent over it, loud at it, or no state"] * (
            not run(turn(150001), limit=limit)[1] or run(turn(150000), limit=limit)[1:] != ("", {"context_tokens": 150000, "next_turn_usd_at_read_price": 0.03, "turn": 2}))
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
