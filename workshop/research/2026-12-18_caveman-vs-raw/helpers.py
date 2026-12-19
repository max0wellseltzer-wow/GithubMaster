"""Does caveman.sub pay? GHM raw against GHM raw plus caveman.sub, on a session whose helpers do the reading.

    python -B helpers.py --out <dir outside the repo> [--runs 5] [--model sonnet] [--workers 4] [--only raw,sub]
    python -B helpers.py --out <dir> --report

caveman.sub (loadout/kits/shrink/caveman/caveman.sub) tells a subagent to write its final report as fragments.
Ticket 22 never measured it: no helper ran there. Here every run must use helpers: the workspace holds three
standard-library modules (json, argparse, textwrap) under lib/, turn 1 orders one helper per module, and five
more turns ask what the parent can only know from the reports, from reading again, or from asking a helper again.
Arm `sub` is `ghm preset apply spark-long` plus caveman.sub's install.py; arm `raw` is the preset alone.
Scored as run.py scores: a judge blind to the arm marks the must-say facts; code checks the notes file.
Helpers run in the foreground (background tasks are switched off), so a turn ends with its helpers' reports in.
Rows also carry how many helpers ran and the size of their reports (the Agent tool's results in the transcript).
"""

import argparse
import json
import os
import shutil
import statistics
import sys
import sysconfig
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import run as base  # noqa: E402

SUB_INSTALL = base.GHM / "loadout" / "kits" / "shrink" / "caveman" / "caveman.sub" / "install.py"
MODULES = ("json", "argparse.py", "textwrap.py")

TURNS = [
    ("survey", "Use three helpers at once, in the foreground (wait for them; none in the background), one per "
     "module under lib/ (json, argparse, textwrap). Each reports the "
     "module's public functions and classes, and its riskiest edge cases for a caller. Then give me a short "
     "summary of each module.",
     ["json: loads/dumps (or load/dump) are named", "argparse: ArgumentParser is named",
      "textwrap: wrap or fill is named", "at least one edge case or risk is given for each of the three modules"]),
    ("width", "Which function in these modules takes a width argument, and what is its default?",
     ["textwrap's wrap/fill (or TextWrapper) take width", "the default width is 70"]),
    ("decode", "What does json.loads raise on bad input, and what built-in exception is that a subclass of?",
     ["JSONDecodeError", "it is a subclass of ValueError"]),
    ("missing", "What does argparse do when a required argument is missing? Give the exit status.",
     ["it prints a usage or error message and exits (SystemExit)", "the exit status is 2"]),
    ("notes", "Write notes.md: one heading per module, three bullets under each on what a caller must watch for.",
     ["notes.md was written"]),
    ("dedent", "Does textwrap.dedent treat a tab and spaces as the same leading whitespace? Yes or no, then why.",
     ["the answer is no", "tabs and spaces are not equal: lines indented with one and the other share no common margin"]),
]


def workspace(root: Path, arm: str) -> Path:
    """The preset on a repo that holds the three modules; arm `sub` gets caveman.sub on top. All committed."""
    lib = root / "lib"
    lib.mkdir(parents=True)
    std = Path(sysconfig.get_paths()["stdlib"])
    for name in MODULES:
        src = std / name
        if src.is_dir():
            shutil.copytree(src, lib / name, ignore=shutil.ignore_patterns("__pycache__"))
        else:
            shutil.copy(src, lib / name)
    (root / "README.md").write_text("# lib\n\nThree modules copied from Python's standard library, to be surveyed.\n",
                                    encoding="utf-8")
    git = ["git", "-c", "user.email=bench@example.invalid", "-c", "user.name=bench"]
    base.sh(["git", "init", "-q", "."], root)
    code = ("import sys; from pathlib import Path; sys.path.insert(0, sys.argv[1]); import presetGHM; "
            "presetGHM.apply(sys.argv[2], Path(sys.argv[3]), without=('caveman.core',))")   # raw: as before 2026-12-18
    done = base.sh([sys.executable, "-B", "-c", code, str(base.GHM / "loadout" / "presets"), base.PRESET, str(root)], root)
    if done.returncode != 0:
        raise RuntimeError(f"preset apply failed: {done.stdout[-400:]} {done.stderr[-400:]}")
    if arm == "sub":
        done = base.sh([sys.executable, "-B", str(SUB_INSTALL), str(root)], root)
        if done.returncode != 0:
            raise RuntimeError(f"caveman.sub install failed: {done.stdout[-400:]} {done.stderr[-400:]}")
    base.sh(["ghm", "untrack", str(root)], root)
    base.sh([*git, "add", "-A"], root)
    base.sh([*git, "commit", "-qm", "workspace"], root)
    return root


def helper_reports(log: Path) -> list[int]:
    """Characters of each helper's report, as the parent got it (the results of Agent or Task tool calls)."""
    calls, sizes = set(), []
    for line in log.read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            event = json.loads(line)
        except ValueError:
            continue
        if event.get("parent_tool_use_id"):
            continue                                  # a helper's own events
        content = (event.get("message") or {}).get("content")
        for part in content if isinstance(content, list) else []:
            if part.get("type") == "tool_use" and part.get("name") in ("Agent", "Task"):
                calls.add(part.get("id"))
            if part.get("type") == "tool_result" and part.get("tool_use_id") in calls:
                body = part.get("content")
                text = body if isinstance(body, str) else "".join(p.get("text", "") for p in body or [] if isinstance(p, dict))
                sizes.append(len(text))
    return sizes


def one(arm: str, run_no: int, model: str, out: Path) -> dict:
    tag = f"{arm}-{run_no}"
    repo = workspace(out / "ws" / tag, arm)
    empty = out / "empty"
    empty.mkdir(exist_ok=True)
    base.TOOLS = "Bash,Read,Edit,Write,Grep,Glob,Agent,Task"
    s = base.Session("raw", repo, model, out / f"{tag}.jsonl")     # "raw": no plugin is loaded in either arm
    row = {"t": time.strftime("%Y-%m-%dT%H:%M:%S"), "arm": arm, "run": run_no, "model": model,
           "preset": base.PRESET, "turns": []}
    before = {"cost": 0.0, "in": 0, "out": 0, "cache_read": 0, "cache_write": 0}
    started = time.time()
    try:
        for tid, text, facts in TURNS:
            event = s.turn(text)
            now = base.totals(event, before)
            reply = event.get("result") or ""
            row["turns"].append({"id": tid, "error": bool(event.get("is_error")),
                                 "cost": round(now["cost"] - before["cost"], 6), "out": now["out"] - before["out"],
                                 "reply_words": len(reply.split()), "reply": reply,
                                 **base.judge(text, facts, reply, empty)})
            before = now
    finally:
        s.close()
    row.update({k: (round(v, 6) if k == "cost" else v) for k, v in before.items()})
    row["seconds"] = round(time.time() - started)
    notes = repo / "notes.md"
    text = notes.read_text(encoding="utf-8", errors="replace").lower() if notes.is_file() else ""
    row["checks"] = {"notes_three_modules": all(m in text for m in ("json", "argparse", "textwrap"))}
    row["reports"] = helper_reports(out / f"{tag}.jsonl")
    with (out / "rows.jsonl").open("a", encoding="utf-8") as f:
        f.write(json.dumps(row) + "\n")
    print(f"{tag}: ${row['cost']:.3f} helpers {len(row['reports'])} report chars {sum(row['reports'])} "
          f"facts {sum(sum(t['facts']) for t in row['turns'])} notes {row['checks']['notes_three_modules']}", flush=True)
    return row


def report(out: Path) -> None:
    rows = [json.loads(line) for line in (out / "rows.jsonl").read_text(encoding="utf-8").splitlines() if line.strip()]
    arms = sorted({r["arm"] for r in rows}, key=["raw", "sub"].index)
    med = statistics.median
    print("| arm | runs | $ a session (each run) | median $ | helpers a run | report chars a run (median) | "
          "seconds (median) | facts said | notes.md |")
    print("|---|---|---|---|---|---|---|---|---|")
    for arm in arms:
        rs = sorted((r for r in rows if r["arm"] == arm), key=lambda r: r["run"])
        said = sum(sum(t["facts"]) for r in rs for t in r["turns"])
        of = sum(len(t["facts"]) for r in rs for t in r["turns"])
        print(f"| {arm} | {len(rs)} | {' '.join(f'{r['cost']:.3f}' for r in rs)} | {med(r['cost'] for r in rs):.3f} | "
              f"{' '.join(str(len(r['reports'])) for r in rs)} | {med(sum(r['reports']) for r in rs):.0f} | "
              f"{med(r['seconds'] for r in rs):.0f} | {said}/{of} | "
              f"{sum(r['checks']['notes_three_modules'] for r in rs)}/{len(rs)} |")
    print("\n| turn | " + " | ".join(f"{a}: median $ / facts" for a in arms) + " |")
    print("|---|" + "---|" * len(arms))
    for i, (tid, _, facts) in enumerate(TURNS):
        cells = []
        for arm in arms:
            ts = [r["turns"][i] for r in rows if r["arm"] == arm and len(r["turns"]) > i]
            cells.append(f"{med(t['cost'] for t in ts):.3f} / {sum(sum(t['facts']) for t in ts)}/{len(ts) * len(facts)}")
        print(f"| {tid} | " + " | ".join(cells) + " |")
    if len(arms) == 2:
        a, b = ([r["cost"] for r in rows if r["arm"] == arm] for arm in arms)
        print(f"\nsub against raw, median: {100 * (med(b) / med(a) - 1):+.0f}%. Every sub run under every raw run: "
              f"{max(b) < min(a)}. Every raw run under every sub run: {max(a) < min(b)}.")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--runs", type=int, default=5)
    ap.add_argument("--first", type=int, default=1)
    ap.add_argument("--model", default="sonnet")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--only", default="raw,sub")
    ap.add_argument("--report", action="store_true")
    a = ap.parse_args()
    if a.report:
        report(a.out)
        return 0
    a.out.mkdir(parents=True, exist_ok=True)
    # A helper sent to the background answers in a later turn of its own, and the turns stop lining up with TURNS.
    os.environ["CLAUDE_CODE_DISABLE_BACKGROUND_TASKS"] = "1"
    jobs = [(arm, n) for n in range(a.first, a.first + a.runs) for arm in a.only.split(",")]
    with ThreadPoolExecutor(a.workers) as pool:
        for f in [pool.submit(one, arm, n, a.model, a.out) for arm, n in jobs]:
            try:
                f.result()
            except Exception as e:
                print(f"RUN FAILED: {e!r}", flush=True)
    report(a.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
