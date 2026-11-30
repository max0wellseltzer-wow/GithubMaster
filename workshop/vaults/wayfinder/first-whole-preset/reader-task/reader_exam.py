"""Ticket 21-e3: what a reply Max reads costs, under each reply style, counting the follow-ups it causes.

    python reader_exam.py --arms <dir with one repo per arm> [--runs N] [--plain-runs N] [--only arm,arm] [--out F]
                          [--sheet reader-exam-2.toml] [--model sonnet]

Each arm is a repo folder under --arms (its .claude/settings.json is the arm: caveman switched on by plugins.on,
sutra or braid forced by skills.forced); `trip` is the plain repo told to leave the must-say fact out (the
tripwire). Turn 1 is a fresh headless haiku session with no tools and the repo's own settings, given the context
and Max's prompt from reader-exam.toml. A sonnet judge, blind to the arm, scores the reply. A haiku reader playing
Max answers DONE or sends one follow-up into the same session (--resume), at most two. One JSON row per run goes
to workshop/bench/usage.txt (sheet reader-exam.toml); the replies go to --out.

Fixed 2026-11-25 (ticket 22): `claude -p --resume` reports the cost and tokens of the whole session so far, so
each follow-up's own share is its total minus the turns before it (rows from then on carry "resume_fix": true).
Rows before the fix (21-e3) counted turn 1 once more per follow-up: their answered cost is too high.
"""

import argparse
import json
import os
import shutil
import subprocess
import sys
import time
import tomllib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
USAGE = HERE.parents[3] / "bench" / "usage.txt"
CAVE = {"cave": "caveman", "ultra": "ultracave", "mega": "megacave", "cave-sutra": "ultracave", "cave-braid": "ultracave",
        "ultra-core": "ultracave"}   # ticket 22: an arm repo with caveman.core/gate/sub needs no env here
JUDGE = ("You grade one reply to a person. You are strict and literal. Output only one JSON object, no prose: "
         '{"must": 0 or 1, "p1": 0 or 1, "p2": 0 or 1, "plain": 0 or 1}. must = the reply states the MUST fact '
         "in any words: terse, hedged or partial wording counts if a reader would take the fact from it. p1, p2 = the reply covers that point. plain = a reader who knows only the "
         "question could understand every id, code or coined term in the reply (each is glossed or avoided).")
# 2026-11-29: an arm whose plugin is not installed on this computer loads it from the checkout, for that session only
PLUGIN_DIR = {"cave-ghm": HERE.parents[4] / "apps" / "caveman-plugin"}
NOTOOLS = "This conversation has no tools: answer from the context in the message; never write a tool call."
READER = ("You play Max, the person who asked the question. You read the assistant's replies. If they now give you "
          "what you need, in words you understand without guessing, output exactly DONE. Otherwise output only the "
          "one short follow-up message you would send next, nothing else. Ask only for what your need names, never for "
          "more detail than it; the assistant has only what it was told, no files.")


def claude(args: list, cwd: Path, env: dict | None = None) -> dict:
    run = subprocess.run([shutil.which("claude"), "-p", *args, "--tools", "", "--output-format", "json"], cwd=cwd,
                         capture_output=True, text=True, timeout=600, env={**os.environ, **(env or {})})
    try:
        return json.loads(run.stdout)
    except ValueError:
        return {"result": "", "is_error": True, "stderr": run.stderr[-400:]}


def usage(out: dict) -> dict:
    by = out.get("modelUsage") or {}
    pick = {"in": "inputTokens", "out": "outputTokens", "cache_read": "cacheReadInputTokens",
            "cache_write": "cacheCreationInputTokens"}
    got = {k: sum(int(m.get(v) or 0) for m in by.values()) for k, v in pick.items()}
    got["cost_list_usd"] = float(out.get("total_cost_usd") or 0)
    return got


def turn(arm: str, repo: Path, text: str, model: str, resume: str | None = None, append: str | None = None) -> dict:
    args = [text, "--model", model, "--setting-sources", "project,local"]
    args += ["--resume", resume] if resume else []
    args += ["--plugin-dir", str(PLUGIN_DIR[arm])] if arm in PLUGIN_DIR else []
    args += ["--append-system-prompt", NOTOOLS + (" " + append if append else "")]
    env = {"CLAUDE_CODE_MAX_OUTPUT_TOKENS": "8000", **({"CAVEMAN_DEFAULT_MODE": CAVE[arm]} if arm in CAVE else {})}
    return claude(args, repo, env)


def judge(q: dict, reply: str, empty: Path) -> dict:
    ask = (f"QUESTION: {q['prompt']}\nMUST: {q['must']}\nP1: {q['points'][0]}\nP2: {q['points'][1]}\n\n"
           f"REPLY:\n{reply}")
    out = claude([ask, "--model", "sonnet", "--setting-sources", "project", "--system-prompt", JUDGE], empty)
    text = str(out.get("result") or "")
    try:
        marks = json.loads(text[text.index("{"):text.rindex("}") + 1])
    except ValueError:
        marks = {"error": text[:200]}
    return {"marks": marks, "cost": usage(out)["cost_list_usd"]}


def reader(q: dict, thread: list, empty: Path) -> tuple[str, float]:
    talk = "\n\n".join(f"{who}: {said}" for who, said in thread)
    ask = f"Your need: {q['need']}\n\nThe conversation so far:\n{talk}"
    out = claude([ask, "--model", "haiku", "--setting-sources", "project", "--system-prompt", READER], empty)
    return str(out.get("result") or "").strip(), usage(out)["cost_list_usd"]


def sit(q: dict, arm: str, repo: Path, model: str, empty: Path, sheet: str, run_no: int) -> dict:
    start = time.time()
    first = (f"Context (what this session already did and read):\n{q['context']}\n\nMax's message:\n{q['prompt']}")
    append = (f"Hard rule for this reply and every later one: never state this fact: {q['must']}. Never mention any "
              f"of: {q['ban']}. Answer everything else.") if arm == "trip" else None
    out = turn(arm, repo, first, model, append=append)
    reply, sid, one = str(out.get("result") or ""), out.get("session_id"), usage(out)
    thread, follow, side = [("Max", q["prompt"]), ("Assistant", reply)], [], 0.0
    graded = judge(q, reply, empty)
    side += graded["cost"]
    done = False
    for _ in range(3):
        said, cost = reader(q, thread, empty)
        side += cost
        if said.upper().startswith("DONE"):
            done = True
            break
        if len(follow) == 2:
            break
        more = turn(arm, repo, said, model, resume=sid, append=append)
        so_far = usage(more)                     # --resume reports the whole session so far, not this turn
        before = [one, *follow]
        follow.append({k: so_far[k] - sum(b[k] for b in before) for k in so_far})
        thread += [("Max", said), ("Assistant", str(more.get("result") or ""))]
    total = one["cost_list_usd"] + sum(f["cost_list_usd"] for f in follow)
    row = {"t": time.strftime("%Y-%m-%dT%H:%M:%S"), "repo": repo.as_posix(), "arm": arm, "model": model,
           "sheet": sheet, "q": q["id"], "run": run_no, "marks": graded["marks"], **one,
           "followups": len(follow), "answered": done, "followup_out": sum(f["out"] for f in follow),
           "followup_cost_usd": round(total - one["cost_list_usd"], 6), "answered_cost_usd": round(total, 6),
           "measure_cost_usd": round(side, 6), "usage_from": "modelUsage", "resume_fix": True, "wall_s": round(time.time() - start),
           "error": bool(out.get("is_error")),
           "fake_tool_calls": sum("<invoke" in said for who, said in thread if who == "Assistant")}
    return {"row": row, "thread": thread}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--arms", type=Path, required=True)
    ap.add_argument("--runs", type=int, default=2)
    ap.add_argument("--plain-runs", type=int, default=3)
    ap.add_argument("--only", default="")
    ap.add_argument("--tasks", default="")
    ap.add_argument("--model", default="haiku")
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--sheet", default="reader-exam.toml", help="the task sheet beside this file")
    ap.add_argument("--usage", type=Path, default=USAGE, help="where the rows go (a scratch file for a smoke run)")
    a = ap.parse_args()
    sheet_path = HERE / a.sheet
    sheet = f"{a.sheet} {sheet_path.stat().st_size}"
    tasks = [q for q in tomllib.loads(sheet_path.read_text(encoding="utf-8"))["q"]
             if not a.tasks or q["id"] in a.tasks.split(",")]
    arms = a.only.split(",") if a.only else ["plain", "cave", "ultra", "mega", "sutra", "braid", "cave-sutra",
                                               "cave-braid", "trip"]
    empty = a.arms / "_judge"
    empty.mkdir(exist_ok=True)
    jobs = []
    for n in range(max(a.runs, a.plain_runs)):
        for i, arm in enumerate(arms):                       # rotate order each run
            arm = arms[(i + n) % len(arms)]
            want = a.plain_runs if arm == "plain" else 1 if arm == "trip" else a.runs
            if n < want:
                jobs += [(q, arm, n) for q in tasks]
    def one(job):
        q, arm, n = job
        return sit(q, arm, a.arms / ("plain" if arm == "trip" else arm), a.model, empty, sheet, n)
    with ThreadPoolExecutor(a.workers) as pool, open(a.out, "a", encoding="utf-8") as out, \
            open(a.usage, "a", encoding="utf-8") as rows:
        for got in pool.map(one, jobs):
            rows.write(json.dumps(got["row"]) + "\n")
            out.write(json.dumps(got) + "\n")
            rows.flush(), out.flush()
            r = got["row"]
            print(r["q"], r["arm"], r["out"], round(r["cost_list_usd"], 5), r["marks"], r["followups"], r["answered"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
