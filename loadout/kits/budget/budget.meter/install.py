"""The price of the next turn, published after every reply in one small file that other pieces read.

    python <GithubMaster>/loadout/kits/budget/budget.meter/install.py <repo>
    python install.py --selftest

Installs budget.bill (the prices and the transcript reader), copies meter.py to <repo>/.claude/hooks/ and adds one
Stop hook that runs it. After each reply the session's folder holds .claude/price.json: the context's size, the
price of the next request if the cache holds and if it does not (meter.py's docstring says exactly what each is).
Why: every request sends the whole context again, so a long session's next turn has a price before anyone types,
and nothing showed it. Pieces that act on that price (a thermostat, a stop, a warning before a cache is thrown
away) read this one file instead of each working it out their own way.

nearest: budget.bill (what a finished session cost); delta: the same arithmetic for the turn that has not happened,
kept current by a hook.
Cost every session: one hook run after every reply (0.04 s on a 2.6 MB transcript, cloud, 2026-11-24: it reads the
transcript's last 400,000 bytes only). No tokens: it prints nothing.
Quality floor, written before testing (card 007 of ticket 19): "the published price is within 5% of what
`budget.bill` later says that turn cost."
Measured, on the one real transcript on the machine it was built on (this piece's own building session, fable,
`meter.py --check`; the transcript grew while it was measured: 78 next requests at first, 147 later): the billed
input side was within 5% of the published warm price for 25 of 78, later 62 of 147; within 20% for 51 of 78, later
108 of 147; lowest 0.929 times it, highest 14.939, median 1.085, later 1.058. THE FLOOR IS NOT MET: a turn that
brings in a large tool result costs far more than what was known before it. Read the file as the price of
re-sending what the session already holds, not as a forecast of the turn. One transcript, one model: a lead.
A second review (2026-11-24) found the hook could crash, write into a subfolder, lose a request past its tail and
price a quiet 5-minute request at the 1-hour rate; each is fixed and tested here. Claude Code's own status line
is handed some of this (`context_window`, `cost.total_cost_usd`, `prompt_cache.recache_tokens_if_cold`, per its
docs page, read 2026-11-24): this piece puts it in a file other hooks can read, which a status line does not.
Not measured: any session's spend with a piece that acts on the file; no bench row exists.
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

NAME = "meter.py"
BILL = G / "kits" / "budget" / "budget.bill" / "install.py"
HOOK = 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/meter.py"'


def install(repo: Path) -> Path:
    dest = settings_merge.place(HERE, settings_merge.piece(BILL).install(repo).parents[2], NAME)
    settings_merge.merge(dest.parents[2], {"Stop": [{"hooks": [{"type": "command", "command": HOOK}]}]})
    return dest


def selftest() -> int:
    import subprocess
    import tempfile
    bad, repo = [], Path(tempfile.mkdtemp())
    tool = install(repo)
    install(repo)
    wired = json.loads((repo / ".claude" / "settings.json").read_text(encoding="utf-8"))["hooks"]["Stop"]
    bad += [f"two installs left {sum(len(g['hooks']) for g in wired)} Stop hooks"] * (sum(len(g["hooks"]) for g in wired) != 1)
    line = settings_merge.piece(BILL).line                    # the transcript lines budget.bill's own selftest plants
    use = lambda i, o, r, w5, w1: {"input_tokens": i, "output_tokens": o, "cache_read_input_tokens": r,  # noqa: E731
                                   "cache_creation_input_tokens": w5 + w1,
                                   "cache_creation": {"ephemeral_5m_input_tokens": w5, "ephemeral_1h_input_tokens": w1}}
    talk, work = repo / "session.jsonl", repo / "worktree"
    (work / ".git").mkdir(parents=True)                       # a checkout of its own, as a worktree is
    import os
    env = {**{k: v for k, v in os.environ.items() if k != "CLAUDE_PROJECT_DIR"}, "CLAUDE_PROJECT_DIR": str(repo)}

    def after(*lines: str) -> dict:
        talk.write_text("\n".join(lines) + "\n", encoding="utf-8")
        target = work / ".claude" / "price.json"
        target.unlink(missing_ok=True)
        done = subprocess.run([sys.executable, "-S", "-B", str(tool)], capture_output=True, text=True, env=env,
                              input=json.dumps({"cwd": str(work), "transcript_path": str(talk), "session_id": "s-1"}))
        bad.extend([f"the hook exited {done.returncode} or printed: {done.stdout}{done.stderr}"] * (done.returncode != 0 or bool(done.stdout)))
        return json.loads(target.read_text(encoding="utf-8")) if target.is_file() else {}

    # By hand, sonnet-5-5 (0.10 read; a 5-minute write is 2 x 1.25 = 2.5; a 1-hour write is 2 x 2 = 4, per million):
    #   it held 10 + 21000 + 3000 = 24010 and answered 1000, so the context is 25010.
    #   warm: 24010 x 0.10 + 1000 x 2.5 = 4901 -> 0.004901        cold: 25010 x 2.5 = 62525 -> 0.062525
    said = after(line(1, "claude-sonnet-5-5", use(1000, 500, 0, 20000, 0)), line(2, "claude-sonnet-5-5", use(10, 1000, 21000, 3000, 0)),
                 line(3, "claude-haiku-5-5", use(100, 100, 0, 0, 0), helper=True))          # a helper's line is last, and is not the session
    want = {"model": "claude-sonnet-5-5", "context_tokens": 25010, "next_turn_usd_warm": 0.004901, "next_turn_usd_cold": 0.062525,
            "write_lifetime": "5m", "session_id": "s-1", "transcript": str(talk)}
    bad += [f"{key}: published {said.get(key)!r}, by hand {value!r}" for key, value in want.items() if said.get(key) != value]
    #   the same request with a 1-hour write: warm 24010 x 0.10 + 1000 x 4 = 6401 -> 0.006401; cold 25010 x 4 -> 0.10004
    hour = after(line(2, "claude-sonnet-5-5", use(10, 1000, 21000, 0, 3000)))
    bad += [f"a 1-hour session: {hour}"] * ((hour.get("next_turn_usd_warm"), hour.get("next_turn_usd_cold")) != (0.006401, 0.10004))
    #   a 5-minute session whose last request wrote nothing is still a 5-minute session: 24010 + 1000 held, answered 500:
    #   warm 25010 x 0.10 + 500 x 2.5 = 3751 -> 0.003751; cold 25510 x 2.5 = 63775 -> 0.063775
    quiet = after(line(2, "claude-sonnet-5-5", use(10, 1000, 21000, 3000, 0)), line(3, "claude-sonnet-5-5", use(10, 500, 25000, 0, 0)))
    bad += [f"a 5-minute session, last request with no write: {quiet}"] * (
        (quiet.get("next_turn_usd_warm"), quiet.get("next_turn_usd_cold"), quiet.get("write_lifetime")) != (0.003751, 0.063775, "5m"))
    none_yet = after(line(1, "claude-sonnet-5-5", use(1000, 10, 0, 0, 0)))
    bad += [f"a session with no write yet is not priced at the dearer rate and said so: {none_yet}"] * (
        none_yet.get("write_lifetime") != "1h (no write seen)" or none_yet.get("next_turn_usd_cold") != 0.00404)
    unknown = after(line(1, "some-other-model", use(10, 10, 0, 0, 0)))
    bad += [f"a model with no price: {unknown}"] * (unknown.get("next_turn_usd_warm") is not None or "no price" not in unknown.get("fault", "")
                                                    or unknown.get("context_tokens") != 20)
    bad += ["an empty transcript did not say so"] * ("no request" not in after('{"type": "user"}').get("fault", ""))
    bad += ["the file was written in the main folder, not the session's"] * (repo / ".claude" / "price.json").exists()
    gone = subprocess.run([sys.executable, "-S", "-B", str(tool)], input=json.dumps({"cwd": str(work), "transcript_path": str(repo / "none")}),
                          capture_output=True, text=True, env=env)
    fault = json.loads((work / ".claude" / "price.json").read_text(encoding="utf-8")).get("fault", "")
    bad += [f"a missing transcript: exit {gone.returncode}, fault {fault!r}"] * (gone.returncode != 0 or "FileNotFoundError" not in fault)
    hook = lambda told, **how: subprocess.run([sys.executable, "-S", "-B", str(tool)], input=told, capture_output=True, text=True, env=env, **how)  # noqa: E731
    garbage = hook("not json")
    said_so = json.loads((repo / ".claude" / "price.json").read_text(encoding="utf-8")).get("fault", "") if (repo / ".claude" / "price.json").is_file() else ""
    bad += [f"garbage on stdin: exit {garbage.returncode}, the project's file says {said_so!r}"] * (garbage.returncode != 0 or "not JSON" not in said_so)
    (repo / ".claude" / "price.json").unlink(missing_ok=True)
    deep = repo / "src" / "deep"
    deep.mkdir(parents=True)
    hook(json.dumps({"cwd": str(deep), "transcript_path": str(talk)}))
    bad += ["a session in a subfolder started a price file there"] * ((deep / ".claude").exists() or not (repo / ".claude" / "price.json").is_file())
    hook(json.dumps({"cwd": str(repo / "never" / "made"), "transcript_path": str(talk)}))
    bad += ["a folder that did not exist was made"] * (repo / "never").exists()
    no_bill = repo / "alone"
    no_bill.mkdir()
    (no_bill / "meter.py").write_bytes(tool.read_bytes())
    lonely = subprocess.run([sys.executable, "-S", "-B", str(no_bill / "meter.py")], input=json.dumps({"cwd": str(work), "transcript_path": str(talk)}),
                            capture_output=True, text=True, env=env)
    fault = json.loads((work / ".claude" / "price.json").read_text(encoding="utf-8")).get("fault", "")
    bad += [f"meter.py without bill.py: exit {lonely.returncode}, stderr {lonely.stderr[-80:]!r}, fault {fault!r}"] * (
        lonely.returncode != 0 or lonely.stderr or "bill.py" not in fault)

    # --check, on two requests whose next-request bill is known: request 2 is billed 10 x 2 + 21000 x 0.10 + 3000 x 2.5
    # = 9620 -> 0.00962 on its input side; after request 1 the meter published (21000 x 0.10 + 500 x 2.5) = 3350 -> 0.00335.
    meter = settings_merge.piece(tool)
    talk.write_text(line(1, "claude-sonnet-5-5", use(1000, 500, 0, 20000, 0)) + "\n" + line(2, "claude-sonnet-5-5", use(10, 1000, 21000, 3000, 0)) + "\n",
                    encoding="utf-8")
    found = meter.check(talk, json.loads((tool.parent / "prices.json").read_text(encoding="utf-8")))
    bad += [f"--check: {found}"] * (found["pairs"] != 1 or abs(found["ratios"][0] - 0.00962 / 0.00335) > 1e-9)
    big = repo / "big.jsonl"                                  # the last request is found in a transcript longer than the tail read
    big.write_text(line(1, "claude-sonnet-5-5", use(1, 1, 0, 0, 0)) + "\n" + ("x" * 999 + "\n") * 600
                   + line(2, "claude-sonnet-5-5", use(10, 1000, 21000, 3000, 0)) + "\n", encoding="utf-8")
    bad += ["the last request of a transcript longer than the tail was not found"] * (
        big.stat().st_size <= meter.TAIL or (meter.last_request(big) or {}).get("output") != 1000)
    far = repo / "far.jsonl"                                  # the last request, then more than a tail of other lines
    far.write_text(line(2, "claude-sonnet-5-5", use(10, 1000, 21000, 3000, 0)) + "\n" + ('{"type": "user", "x": "' + "y" * 990 + '"}\n') * 500, encoding="utf-8")
    bad += ["a request followed by more than a tail of other lines was lost"] * (
        far.stat().st_size <= meter.TAIL or (meter.last_request(far) or {}).get("output") != 1000)
    far.unlink()
    for path in (no_bill, deep.parent):
        shutil.rmtree(path)
    bad += ["something was written beside the transcript"] * (sorted(p.name for p in repo.iterdir() if p.is_file()) != ["big.jsonl", "session.jsonl"])

    for item in bad:
        print("  " + item)
    print("BUDGET METER FAILED" if bad else "BUDGET METER OK (warm and cold price to the cent of a hand-worked case; a helper's line, "
          "an unknown model, a missing transcript each handled; never blocks a reply)")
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
    print(f"budget.meter installed: {install(a.repo)}")
