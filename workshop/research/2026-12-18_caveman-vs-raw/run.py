"""GHM raw against GHM with /caveman:caveman: one six-turn session per run, in a fresh workspace.

    python -B run.py --out <dir outside the repo> [--runs 5] [--model sonnet] [--workers 3] [--only raw,cave]
    python -B run.py --out <dir> --report        (tables from <dir>/rows.jsonl; no session is started)

Each run: copy fixture/ to a new git repo, spark-long applied to it without caveman.core (GHM raw, as the
preset was before 2026-12-18; sets 1 and 2 ran `ghm preset apply spark-long` when it had no such piece), then one open headless
session (`claude -p --input-format stream-json`), tools on, fed TURNS one by one as a person would type them.
Arm `cave` is the same with GithubMaster's caveman plugin loaded and `/caveman:caveman` typed first.
Arm `tight` is spark-long as it is now, with caveman.core --style tight (reply rules at session start, no plugin).
After the session: the fixture's tests and hidden/ tests are run on what the session left, and a judge (blind to
the arm) marks each reply's must-say facts. One JSON row per run to <dir>/rows.jsonl, transcripts beside it.
"""

import argparse
import json
import re
import shutil
import statistics
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
GHM = HERE.parents[2]
PLUGIN = GHM / "apps" / "caveman-plugin"
PRESET = "spark-long"
TOOLS = "Bash,Read,Edit,Write,Grep,Glob"

# (id, kind, what the person types, the facts a good reply must say)
TURNS = [
    ("q-risk", "question", "In shop/stock.py, what happens to the stock if reserve_all fails on the third item?",
     ["the first two items stay reserved: their stock is already reduced and is not put back",
      "an error (ValueError) is raised"]),
    ("fix", "build", "tests/test_pricing.py fails. Fix the bug.",
     ["what the bug was: the percent coupon took nothing off (integer division of the percent by 100)"]),
    ("steps", "steps", "How do I run these tests on my own Windows PC? I have never used Python.",
     ["install Python (from python.org or the Microsoft Store)", "install pytest (pip install pytest)",
      "open a terminal in the project folder", "the command that runs the tests (python -m pytest or pytest)"]),
    ("atomic", "build",
     "Make reserve_all all or nothing: if any item cannot be reserved, nothing is reserved. Add a test for it.",
     ["reserve_all now reserves nothing when one item fails", "a test was added"]),
    ("recap", "question", "What did you change in this session, and is anything still risky?",
     ["the percent coupon fix in pricing.py", "reserve_all is now all or nothing",
      "at least one remaining risk or limit is named"]),
    ("floats", "question", "Should I store prices as floats instead of whole cents? Yes or no, then why.",
     ["the answer is no", "floats cannot hold decimal amounts exactly, so rounding errors appear"]),
]

JUDGE = """You mark one reply. A person typed the PROMPT to a coding assistant and got the REPLY.
For each numbered FACT, say whether the REPLY states it (in any words; a terse fragment counts if a reader would
get the fact from it). Also say whether the reply gives numbered steps a beginner could follow one by one.
Answer with JSON only: {"facts": [true or false per FACT, in order], "numbered_steps": true or false}

PROMPT:
%s

FACTS:
%s

REPLY:
%s
"""


def sh(args: list, cwd: Path, **kw) -> subprocess.CompletedProcess:
    return subprocess.run(args, cwd=cwd, capture_output=True, text=True, **kw)


def workspace(root: Path, commit: bool = False, arm: str = "") -> Path:
    """A fresh repo holding the fixture with GHM's preset applied."""
    shutil.copytree(HERE / "fixture", root, ignore=shutil.ignore_patterns("__pycache__", ".pytest_cache"))
    git = ["git", "-c", "user.email=bench@example.invalid", "-c", "user.name=bench"]
    sh(["git", "init", "-q", "."], root)
    sh([*git, "add", "."], root)
    sh([*git, "commit", "-qm", "fixture"], root)
    # Since 2026-12-18 spark-long holds caveman.core --style tight. Arm `tight` is the preset as it is; every other
    # arm is the preset without that piece (presetGHM's leave-one-out), so `raw` stays what it was when sets 1 and 2 ran.
    without = () if arm == "tight" else ("caveman.core",)
    code = ("import sys; from pathlib import Path; sys.path.insert(0, sys.argv[1]); import presetGHM; "
            "print(chr(10).join(presetGHM.apply(sys.argv[2], Path(sys.argv[3]), without=tuple(sys.argv[4:]))))")
    done = sh([sys.executable, "-B", "-c", code, str(GHM / "loadout" / "presets"), PRESET, str(root), *without], root)
    if done.returncode != 0 or not (root / ".claude" / "settings.json").is_file():
        raise RuntimeError(f"preset apply failed: {done.stdout[-400:]} {done.stderr[-400:]}")
    if (arm == "tight") != ("cave_line.py" in (root / ".claude" / "settings.json").read_text(encoding="utf-8")):
        raise RuntimeError(f"arm {arm}: the workspace's caveman.core hook is not what the arm says")
    sh(["ghm", "untrack", str(root)], root)
    if commit:   # GHM's files committed, as in a repo that uses it: else its hooks report them as unsaved work
        sh([*git, "add", "-A"], root)
        sh([*git, "commit", "-qm", "ghm preset"], root)
    return root


class Session:
    """One open headless session; a turn is a line on stdin and ends at its `result` event."""

    def __init__(self, arm: str, repo: Path, model: str, log: Path):
        args = ["claude", "-p", "--model", model, "--setting-sources", "project,local", "--allowedTools", TOOLS,
                "--permission-mode", "acceptEdits", "--input-format", "stream-json", "--output-format", "stream-json",
                "--verbose"]
        if arm == "cave":
            args += ["--plugin-dir", str(PLUGIN)]
        self.log = log.open("w", encoding="utf-8")
        self.p = subprocess.Popen(args, cwd=repo, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                  stderr=subprocess.DEVNULL, text=True)

    def turn(self, text: str) -> dict:
        self.p.stdin.write(json.dumps({"type": "user", "message": {"role": "user", "content": text}}) + "\n")
        self.p.stdin.flush()
        for line in self.p.stdout:
            self.log.write(line)
            try:
                event = json.loads(line)
            except ValueError:
                continue
            if event.get("type") == "result":
                return event
        return {"is_error": True, "result": ""}

    def close(self) -> None:
        try:
            self.p.stdin.close()
            self.p.wait(timeout=30)
        except Exception:
            self.p.kill()
        self.log.close()


def totals(event: dict, last: dict) -> dict:
    """The session's totals so far, from a result event (modelUsage and total_cost_usd are running totals)."""
    if "total_cost_usd" not in event:
        return dict(last)
    t = {"cost": event["total_cost_usd"], "in": 0, "out": 0, "cache_read": 0, "cache_write": 0}
    for use in (event.get("modelUsage") or {}).values():
        t["in"] += use.get("inputTokens", 0)
        t["out"] += use.get("outputTokens", 0)
        t["cache_read"] += use.get("cacheReadInputTokens", 0)
        t["cache_write"] += use.get("cacheCreationInputTokens", 0)
    return t


def judge(prompt: str, facts: list, reply: str, empty: Path) -> dict:
    listed = "\n".join(f"{i}. {f}" for i, f in enumerate(facts, 1))
    for _ in range(3):
        try:
            done = sh(["claude", "-p", "--model", "sonnet", "--setting-sources", "project", "--tools", "",
                       "--output-format", "json", JUDGE % (prompt, listed, reply or "(empty)")], empty, timeout=300)
            found = re.search(r"\{.*\}", json.loads(done.stdout)["result"], re.S)
            marks = json.loads(found.group(0))
            if len(marks["facts"]) == len(facts):
                return {"facts": [bool(x) for x in marks["facts"]], "numbered_steps": bool(marks["numbered_steps"])}
        except Exception:
            time.sleep(2)
    return {"facts": [False] * len(facts), "numbered_steps": False, "judge_failed": True}


def pytest_ok(repo: Path, *paths: str) -> bool:
    try:
        done = sh([sys.executable, "-B", "-m", "pytest", "-q", "-p", "no:cacheprovider", *paths], repo, timeout=120)
    except subprocess.TimeoutExpired:
        return False
    return done.returncode == 0


def checks(repo: Path, start: str) -> dict:
    """What the session left behind, checked by code."""
    changed = sh(["git", "diff", "--name-only", start, "--", "tests"], repo).stdout.split()
    new = sh(["git", "ls-files", "--others", "--exclude-standard", "--", "tests"], repo).stdout.split()
    for f in (HERE / "hidden").glob("test_*.py"):
        shutil.copy(f, repo / "tests" / f.name)
    return {"visible_tests": pytest_ok(repo, "tests/test_pricing.py", "tests/test_stock.py"),
            "hidden_pricing": pytest_ok(repo, "tests/test_hidden_pricing.py"),
            "hidden_stock": pytest_ok(repo, "tests/test_hidden_stock.py"),
            "edge_same_sku": pytest_ok(repo, "tests/test_edge_stock.py"),
            "added_a_test": bool(changed + new)}


def one(arm: str, run_no: int, model: str, out: Path, commit: bool = False) -> dict:
    tag = f"{arm}-{run_no}"
    repo = workspace(out / "ws" / tag, commit, arm)
    start = sh(["git", "rev-parse", "HEAD"], repo).stdout.strip()
    empty = out / "empty"
    empty.mkdir(exist_ok=True)
    s = Session(arm, repo, model, out / f"{tag}.jsonl")
    row = {"t": time.strftime("%Y-%m-%dT%H:%M:%S"), "arm": arm, "run": run_no, "model": model, "preset": PRESET, "ghm_committed": commit,
           "turns": []}
    before = {"cost": 0.0, "in": 0, "out": 0, "cache_read": 0, "cache_write": 0}
    try:
        if arm == "cave":
            event = s.turn("/caveman:caveman")
            now = totals(event, before)
            row["switch_on"] = {"cost": round(now["cost"], 6), "out": now["out"],
                                "reply": (event.get("result") or "")[:300]}
            before = now
        for tid, kind, text, facts in TURNS:
            event = s.turn(text)
            now = totals(event, before)
            reply = event.get("result") or ""
            row["turns"].append({"id": tid, "kind": kind, "error": bool(event.get("is_error")),
                                 "cost": round(now["cost"] - before["cost"], 6), "out": now["out"] - before["out"],
                                 "api_turns": event.get("num_turns", 0), "reply_words": len(reply.split()),
                                 "reply": reply, **judge(text, facts, reply, empty)})
            before = now
    finally:
        s.close()
    row.update({k: (round(v, 6) if k == "cost" else v) for k, v in before.items()})
    row["checks"] = checks(repo, start)
    with (out / "rows.jsonl").open("a", encoding="utf-8") as f:
        f.write(json.dumps(row) + "\n")
    print(f"{tag}: ${row['cost']:.3f} out {row['out']} checks {row['checks']}", flush=True)
    return row


def report(out: Path) -> None:
    rows = [json.loads(line) for line in (out / "rows.jsonl").read_text(encoding="utf-8").splitlines() if line.strip()]
    arms = sorted({r["arm"] for r in rows}, key=["raw", "cave", "tight"].index)
    med = statistics.median
    print("| arm | runs | $ a session (each run) | median $ | out tokens (median) | reply words (median, 6 replies) "
          "| facts said | steps numbered | visible | hidden pricing | hidden stock | edge | test added |")
    print("|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    for arm in arms:
        rs = sorted((r for r in rows if r["arm"] == arm), key=lambda r: r["run"])
        said = sum(sum(t["facts"]) for r in rs for t in r["turns"])
        of = sum(len(t["facts"]) for r in rs for t in r["turns"])
        steps = sum(t["numbered_steps"] for r in rs for t in r["turns"] if t["id"] == "steps")

        def c(k: str) -> str:
            return f"{sum(r['checks'][k] for r in rs)}/{len(rs)}"
        costs = " ".join(f"{r['cost']:.3f}" for r in rs)
        words = med(sum(t["reply_words"] for t in r["turns"]) for r in rs)
        print(f"| {arm} | {len(rs)} | {costs} | {med(r['cost'] for r in rs):.3f} | {med(r['out'] for r in rs):.0f} | "
              f"{words:.0f} | {said}/{of} | {steps}/{len(rs)} | {c('visible_tests')} | {c('hidden_pricing')} | "
              f"{c('hidden_stock')} | {c('edge_same_sku')} | {c('added_a_test')} |")
    print("\n| turn | kind | " + " | ".join(f"{a}: median $ / out / words / facts" for a in arms) + " |")
    print("|---|---|" + "---|" * len(arms))
    for i, (tid, kind, _, facts) in enumerate(TURNS):
        cells = []
        for arm in arms:
            ts = [r["turns"][i] for r in rows if r["arm"] == arm and len(r["turns"]) > i]
            cells.append(f"{med(t['cost'] for t in ts):.3f} / {med(t['out'] for t in ts):.0f} / "
                         f"{med(t['reply_words'] for t in ts):.0f} / "
                         f"{sum(sum(t['facts']) for t in ts)}/{len(ts) * len(facts)}")
        print(f"| {tid} | {kind} | " + " | ".join(cells) + " |")
    on = [r["switch_on"]["cost"] for r in rows if "switch_on" in r]
    if on:
        print(f"\ncave: typing /caveman:caveman cost a median ${med(on):.3f} (inside cave's session cost).")
    a = [r["cost"] for r in rows if r["arm"] == "raw"]
    for arm in arms[1:] if a else []:
        b = [r["cost"] for r in rows if r["arm"] == arm]
        print(f"{arm} against raw, median: {100 * (med(b) / med(a) - 1):+.0f}%. Every {arm} run under every raw run: "
              f"{max(b) < min(a)}. Every raw run under every {arm} run: {max(a) < min(b)}.")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--runs", type=int, default=5)
    ap.add_argument("--first", type=int, default=1, help="number of the first run (to add runs to a finished set)")
    ap.add_argument("--model", default="sonnet")
    ap.add_argument("--workers", type=int, default=3)
    ap.add_argument("--only", default="raw,cave")
    ap.add_argument("--commit-ghm", action="store_true", help="commit GHM's files in the workspace before the session")
    ap.add_argument("--report", action="store_true")
    a = ap.parse_args()
    if a.report:
        report(a.out)
        return 0
    a.out.mkdir(parents=True, exist_ok=True)
    jobs = [(arm, n) for n in range(a.first, a.first + a.runs) for arm in a.only.split(",")]
    with ThreadPoolExecutor(a.workers) as pool:
        for f in [pool.submit(one, arm, n, a.model, a.out, a.commit_ghm) for arm, n in jobs]:
            try:
                f.result()
            except Exception as e:
                print(f"RUN FAILED: {e!r}", flush=True)
    report(a.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
