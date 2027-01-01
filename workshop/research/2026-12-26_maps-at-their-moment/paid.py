"""The paid test of the maps, in one command, on the preset `keel`: the same questions with maps on and off, then Haiku on the ties. Stops at $2.

    python -B paid.py            says what it would do; spends nothing
    python -B paid.py --try      free: makes each arm's copy and asks its hooks, no model, to see that the two arms differ in the maps alone
    python -B paid.py --pay      real usage: only on the owner's yes, and only where Claude Code is signed in

What it leaves: paid-result.txt beside this file, and the bench's own rows in workshop/bench/usage.d/.
"""
import json
import os
import subprocess
import sys
import tempfile
import time
import tomllib
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
SHEET, ARMS, ROUNDS, TIES, STOP = HERE / "maps-exam.toml", ("maps on", "maps off"), 6, 100, 2.0
BENCH = ROOT / "workshop" / "bench"


def hooks_only(copy: Path, question: str) -> int:
    """The bytes a request's own hooks hand over in a copy, as this process has GHM_MAPS: a session of the exam gets the same environment."""
    env = {**os.environ, "CLAUDE_PROJECT_DIR": str(copy)}
    done = subprocess.run([sys.executable, "-S", "-B", str(copy / ".claude/moments/wake.py"), "run", "UserPromptSubmit"], cwd=copy, env=env, capture_output=True, text=True,
                          encoding="utf-8", input=json.dumps({"hook_event_name": "UserPromptSubmit", "session_id": "try", "cwd": str(copy), "prompt": question}))
    return len(((json.loads(done.stdout).get("hookSpecificOutput") or {}).get("additionalContext") or "").encode()) if done.stdout.startswith("{") else 0


def side(arm: str) -> dict:
    """The environment of one arm. The core's preset stays as it is: GHM_MAPS=0 is given from outside."""
    return {**os.environ, "GHM_MAPS": "1" if arm == "maps on" else "0"}


def try_arm() -> int:
    """One arm's copies, made as the exam makes them; the hooks' bytes at four questions, one a line."""
    sys.path.insert(0, str(BENCH))
    import benchGHM as bench
    sheet = {**tomllib.loads(SHEET.read_text(encoding="utf-8")), "_dir": str(HERE)}
    sheet["q"] = sheet["q"][3:7]

    def ask(copy, question, *_, **__):
        print("HEARD", hooks_only(copy, question), flush=True)
        return {"answer": "", "tokens": 1, "seconds": 0, "cost": 0.0, "usage": {}}
    with tempfile.TemporaryDirectory() as folder:
        bench.USAGE = Path(folder) / "usage.txt"
        return bench.exam(ROOT, sheet, "haiku", Path(folder) / "exams.txt", ask=ask, label="try", quiet=True, arm="keel")


def try_free() -> int:
    """An arm a process: the exam loads the copy's own checkup, and a second arm would meet the first one's, its folder gone."""
    heard = []
    for arm in ARMS:
        done = subprocess.run([sys.executable, "-B", str(Path(__file__).resolve()), "--try", "one"], env=side(arm), capture_output=True, text=True, encoding="utf-8")
        heard.append([int(line.split()[1]) for line in done.stdout.splitlines() if line.startswith("HEARD ")])
        print(f"{arm}: bytes handed over at each question {heard[-1]}" + ("" if heard[-1] else done.stderr[-600:]))
    return 0 if len(heard[0]) == len(heard[1]) == 4 and any(heard[0]) and not any(heard[1]) else 1


def rows_since(start: float) -> list:
    out = []
    for page in (BENCH / "usage.d").glob("*"):
        if page.stat().st_mtime >= start:
            out += [json.loads(line) for line in page.read_text(encoding="utf-8").splitlines() if line.startswith("{")]
    return [row for row in out if str(row.get("sheet", "")).startswith(SHEET.name) and time.mktime(time.strptime(row["t"], "%Y-%m-%dT%H:%M:%S")) >= start - 1]


def pay() -> int:
    who = subprocess.run("claude auth status", shell=True, capture_output=True, text=True)
    if '"loggedIn": true' not in who.stdout:
        print("Claude Code is not signed in here, so nothing was run and nothing was spent. Sign in with `claude`, then run this again.")
        return 2
    start, purse = time.time(), Path(tempfile.mkdtemp()) / "purse.jsonl"
    book, had = {arm: [] for arm in ARMS}, 0
    limit = {"GHM_PURSE": str(purse), "GHM_PURSE_CAP": str(STOP - 0.2 + 2), "GHM_PURSE_EACH": "0.10"}     # seriesGHM's purse holds $2 back by itself
    for turn in range(ROUNDS):
        print(f"round {turn + 1} of {ROUNDS}", flush=True)
        for arm in ARMS if turn % 2 == 0 else ARMS[::-1]:                 # an arm a process, as in try_free
            subprocess.run([sys.executable, "-B", str(BENCH / "benchGHM.py"), "--exam", ".", "--questions", str(SHEET), "--model", "haiku", "--no-preflight", "--arm", "keel"], cwd=ROOT, env={**side(arm), **limit})
            rows = sorted(rows_since(start), key=lambda row: row["t"])
            book[arm] += rows[had:]
            had = len(rows)
        if sum(sum((row.get("models") or {}).values()) for row in rows_since(start)) > STOP - 0.4:
            break
    lines = []
    for arm in ARMS:
        mine = book[arm]
        cost, right = sum(sum((row.get("models") or {}).values()) for row in mine), Counter(row.get("verdict") for row in mine)["RIGHT"]
        lines.append(f"{arm}: {len(mine)} sessions, right {right}, ${cost:.4f} in all, ${cost / max(1, right):.5f} a right answer, "
                     f"{sum(row.get('tool_calls') or 0 for row in mine) / max(1, len(mine)):.1f} tool calls a session")
    ties = subprocess.run([sys.executable, "-B", str(HERE / "ties.py"), "--pay", str(TIES)], cwd=HERE, capture_output=True, text=True, encoding="utf-8")
    lines += (ties.stdout + ties.stderr[-500:]).strip().splitlines()
    (HERE / "paid-result.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--pay"]:
        sys.exit(pay())
    if len(sys.argv) == 3 and sys.argv[1] == "--try":
        sys.exit(try_arm())
    if sys.argv[1:] == ["--try"]:
        sys.exit(try_free())
    print(__doc__)
    print(f"{ROUNDS} rounds of 12 questions, maps on and off, on Haiku, then {TIES} ties: about $1 at list price, never past ${STOP:.0f}.")
