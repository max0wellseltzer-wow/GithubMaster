"""Real token counts for a workspace: Anthropic's own counter asked once a text, the answer kept, never an estimate.

    python <GithubMaster>/loadout/kits/budget/budget.count/install.py <repo>
    python install.py --selftest

Copies count.py to <repo>/.claude/hooks/ (its docstring is the command, what it needs and where it keeps counts).
Why: every claim that a notation or a packet "saves tokens" rests on a count, and a proxy tokenizer miscounts Claude
(ticket 18, finding 11: 43% by proxy where the real counter read 38%). Pieces that judge by tokens (the handbrief's
600-token limit, the lab's notations) call this, and say "not counted" where it cannot answer.

nearest: none in the loadout (the bench reads tokens a finished session was billed; nothing counts a text before
it is sent); delta: a count for any text, by the real counter.
Cost every session: none. No hook, no setting, nothing read at start. A count is one HTTPS request the first
time a text is asked about, and a file read after that. The counting endpoint is not billed as a model call.
Needs: ANTHROPIC_API_KEY in the environment and a network that reaches api.anthropic.com, for a text not yet kept.
Quality floor, written before testing (card 008 of ticket 19): it never prints a proxy number as a count.
Measured (the selftest, with a stand-in for the counter): a text is asked about once and then read from the kept
file; with no key the answer is "not counted", exit 3, and no number. NOT TESTED: the real request. The machine
this was built on had no key, so the request's shape is from Anthropic's reference (the token-counting page of the
claude-api reference bundled with Claude Code 2.1.331) and has not returned one count. What was sent (cloud, 2026-11-24): one request with a key that is no key; the endpoint
answered HTTP 401 `authentication_error`, so the address and headers are read there. The first real count is its test.
Safe to run again.
"""

import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = HERE.parents[2]
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

NAME = "count.py"


def install(repo: Path) -> Path:
    return settings_merge.place(HERE, repo, NAME)


def selftest() -> int:
    import subprocess
    import tempfile
    bad, repo = [], Path(tempfile.mkdtemp())
    tool = install(repo)
    bad += ["a second install changed the copy"] * (install(repo).read_bytes() != (HERE / NAME).read_bytes())
    counter = settings_merge.piece(tool)
    cache, asked = repo / "scratch" / "token-counts.jsonl", []

    def stand_in(text: str, model: str) -> int:
        asked.append((text, model))
        return len(text.split()) + 7

    first = counter.count("one two three", "model-a", cache, stand_in)
    again = counter.count("one two three", "model-a", cache, stand_in)
    other = counter.count("one two three", "model-b", cache, stand_in)
    bad += [f"a first count was {first}, not (10, False)"] * (first != (10, False))
    bad += [f"a second ask of the same text was {again}, not (10, True)"] * (again != (10, True))
    bad += ["another model's count was read from the first model's"] * (other != (10, False))
    bad += [f"the counter was asked {len(asked)} times for two different questions"] * (len(asked) != 2)
    bad += ["the default place for kept counts is not <repo>/scratch/token-counts.jsonl"] * (counter.default_cache() != cache)

    def raises(act) -> str:
        try:
            act()
        except counter.NotCounted as why:
            return str(why)
        return ""

    for what, answer in (("zero", 0), ("a negative number", -5), ("a fraction", 2.5), ("True", True), ("no number", None)):
        bad += [f"an answer of {what} was kept as a count"] * (not raises(lambda: counter.count(f"text for {what}", "model-a", cache, lambda t, m: answer)))
    bad += ["an empty text was counted"] * (not raises(lambda: counter.count("", "model-a", cache, stand_in)))
    kept = cache.read_text(encoding="utf-8").strip().split("\n")
    bad += [f"{len(kept)} lines kept for two counts"] * (len(kept) != 2)

    env = {k: v for k, v in os.environ.items() if k != "ANTHROPIC_API_KEY"}
    run = lambda *args: subprocess.run([sys.executable, "-S", "-B", str(tool), *args], capture_output=True, text=True, env=env)  # noqa: E731
    none = run("--text", "never counted before", "--cache", str(cache))
    bad += [f"with no key: exit {none.returncode}, said {none.stdout.strip()!r}"] * (
        none.returncode != 3 or not none.stdout.startswith("not counted") or any(ch.isdigit() for ch in none.stdout.split("\t")[0]))
    held = run("--text", "one two three", "--model", "model-a", "--cache", str(cache))
    bad += [f"a kept count with no key: exit {held.returncode}, said {held.stdout.strip()!r}"] * (
        held.returncode != 0 or not held.stdout.startswith("10\t") or "(kept)" not in held.stdout)
    bad += ["files and --text together were accepted"] * (run(str(tool), "--text", "x").returncode != 2)
    bad += ["a file that is not there was accepted"] * (run(str(repo / "none.md")).returncode != 2)
    bad += ["a misspelled option was accepted"] * (run("--txet", "x").returncode != 2)

    for item in bad:
        print("  " + item)
    print("BUDGET COUNT FAILED" if bad else "BUDGET COUNT OK (asked once, then kept; no key gives no number; the real counter was NOT asked)")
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
    print(f"budget.count installed: {install(a.repo)}")
