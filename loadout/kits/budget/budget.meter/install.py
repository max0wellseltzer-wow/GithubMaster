"""A price meter: once a conversation is long, each prompt is told what the next turn costs and that a /clear is cheaper.

    python <GithubMaster>/loadout/kits/budget/budget.meter/install.py <repo> [--threshold <tokens>]
    python install.py --selftest

Why: every turn re-reads the whole conversation, and neither the session nor its owner sees that price grow.
Copies budget_meter.py to .claude/hooks/ and adds it as a UserPromptSubmit and a Stop hook (its docstring says
what it reads and writes), sets GHM_PRICE_THRESHOLD in the workspace's settings (150000 tokens; --threshold
changes it, a threshold the workspace already has is kept otherwise) and has git ignore .claude/state/.
Cost per session: nothing read at start. Two hook runs per turn, each reading the transcript once and writing
.claude/state/price.json (about 80 bytes). Into context: nothing under the threshold; over it, one line of about
330 bytes at every prompt. Dollar figures are list prices in the hook's table, to be checked against the pricing
page; a model not in the table gives "unknown-model". Refuses, before writing, a repo that is not a folder and a
threshold under 1. Stacks on anything; packet.state writes the handoff the line asks for. Safe to run again.
Quality floor: on workshop/vaults/wayfinder/first-whole-preset/read-task/wide-exam.toml, a preset with this piece
loses no right answer against the same preset without it (0 lost, three runs a side); under the threshold the
context is byte for byte the same, so any difference there is a fault of the piece. Not measured on the bench:
neither the floor nor whether a session that is shown the line does /clear sooner.
"""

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
    return int(settings_merge.env(repo, {"GHM_PRICE_THRESHOLD": str(threshold or budget_meter.DEFAULT)},
                                  replace=threshold is not None)["GHM_PRICE_THRESHOLD"])


def selftest() -> int:
    import os
    import subprocess
    import tempfile
    bad, repo = [], Path(tempfile.mkdtemp())
    for refused in (lambda: install(repo / "absent"), lambda: install(repo, 0)):
        try:
            refused()
            bad.append("a missing folder or a threshold of 0 was accepted")
        except SystemExit:
            pass
    bad += ["a refusal wrote something"] * any(repo.iterdir())
    install(repo)
    bad += ["a second run changed the threshold it was not given"] * (install(repo, 9000) != 9000 or install(repo) != 9000)
    settings = json.loads((repo / ".claude" / "settings.json").read_text(encoding="utf-8"))
    bad += [f"{event}: not one hook after three runs" for event in ("UserPromptSubmit", "Stop") if len(settings["hooks"][event]) != 1]

    def turn(tokens: int, model: str = "claude-fable-5-2") -> str:
        usage = {"input_tokens": 12, "cache_read_input_tokens": tokens - 512, "cache_creation_input_tokens": 500}
        return "\n".join(json.dumps(e) for e in (
            {"type": "user", "message": {"content": "first"}},
            {"type": "assistant", "message": {"model": model, "usage": {"input_tokens": 3}}},
            {"type": "user", "message": {"content": [{"type": "tool_result", "content": "ok"}]}},
            {"type": "user", "message": {"content": "second"}},
            {"type": "assistant", "message": {"model": model, "usage": usage}},
            {"type": "assistant", "isSidechain": True, "message": {"model": model, "usage": {"input_tokens": 7}}}))

    def run(text: str | None, event: str = "UserPromptSubmit") -> tuple:
        talk, saved = repo / "talk.jsonl", repo / ".claude" / "state" / "price.json"
        saved.unlink(missing_ok=True)
        if text is not None:
            talk.write_text(text, encoding="utf-8")
        done = subprocess.run([sys.executable, "-S", "-B", str(repo / ".claude" / "hooks" / "budget_meter.py")],
                              input=json.dumps({"hook_event_name": event, "cwd": str(repo), "transcript_path":
                                                str(talk if text is not None else repo / "absent.jsonl")}),
                              capture_output=True, text=True, env={**os.environ, "CLAUDE_PROJECT_DIR": str(repo),
                                                                   "GHM_PRICE_THRESHOLD": "150000"})
        return done.returncode, done.stdout.strip(), json.loads(saved.read_text(encoding="utf-8")) if saved.is_file() else None

    code, said, state = run(turn(40000))
    bad += ["under the threshold it spoke"] * bool(said)
    bad += ["under the threshold the state is wrong"] * (state != {"context_tokens": 40000, "next_turn_usd_at_read_price": 0.008, "turn": 2})
    code, said, state = run(turn(400000))
    bad += ["over the threshold the line lacks the size, the price or /clear"] * any(w not in said for w in ("400,000", "$0.08", "/clear"))
    bad += ["the line is not one line"] * (said.count("\n") > 0)
    bad += ["at Stop it spoke, or wrote no state"] * (run(turn(400000), "Stop")[1:] != ("", state))
    code, said, state = run(turn(400000, "some-model-9"))
    bad += ["an unknown model got a number"] * (state is None or state["next_turn_usd_at_read_price"] != budget_meter.UNKNOWN
                                              or "$" in said or budget_meter.UNKNOWN not in said)
    for name, text in (("malformed", '{"type": "assistant", "message": {"usage": "many"}}\nnot json\n[1, 2]\n\x00'),
                       ("empty", ""), ("missing", None)):
        bad += [f"a {name} transcript: it spoke, wrote or failed"] * (run(text) != (0, "", None))
    bad += ["one token over the threshold it was silent"] * (not run(turn(150001))[1])
    bad += ["exactly at the threshold it spoke"] * bool(run(turn(150000))[1])
    for item in bad:
        print("  " + item)
    print("BUDGET METER FAILED" if bad else f"BUDGET METER OK ({len(budget_meter.READ_PRICE)} models priced, default {budget_meter.DEFAULT} tokens)")
    return 1 if bad else 0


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
