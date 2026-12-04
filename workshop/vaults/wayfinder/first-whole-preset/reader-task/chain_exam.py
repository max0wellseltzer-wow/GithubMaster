"""Ticket 22-E2: many replies in ONE session. Does a reply style's one-time cost pay back over a long talk?

    python chain_exam.py --arms <dir with one repo per arm> --only plain,ultra,core,gate [--runs N] [--model M]

Every question of reader-exam.toml and reader-exam-2.toml, in one fixed order, is asked as the next turn of one
headless session (`--resume`), each with its own context. Each reply is judged as reader_exam.py judges it (same
judge, same marks). No follow-ups: this measures what the style costs per reply once its load is shared. Each
turn's own share is its running total minus the turns before (`--resume` reports the whole session so far).
One JSON row per session to workshop/bench/usage.txt, sheet `chain <both sheets' sizes>`.
"""

import argparse
import json
import sys
import time
import tomllib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
# importing reader_exam wrote __pycache__/ beside the exam, which checkupGHM calls a cache folder among the code
sys.dont_write_bytecode = True
import reader_exam as rx  # noqa: E402

SHEETS = ("reader-exam.toml", "reader-exam-2.toml")


def tasks(sheets: tuple = SHEETS) -> list[dict]:
    return [q for name in sheets for q in tomllib.loads((rx.HERE / name).read_text(encoding="utf-8"))["q"]]


def chain(arm: str, repo: Path, model: str, empty: Path, sheet: str, run_no: int, sheets: tuple = SHEETS) -> dict:
    start, sid, before, turns = time.time(), None, None, []
    for q in tasks(sheets):
        text = f"Context (what this session already did and read):\n{q['context']}\n\nMax's message:\n{q['prompt']}"
        out = rx.turn(arm, repo, text, model, resume=sid)
        sid = sid or out.get("session_id")
        so_far = rx.usage(out)
        own = {k: so_far[k] - (before or {}).get(k, 0) for k in so_far}
        before = so_far
        graded = rx.judge(q, str(out.get("result") or ""), empty)
        turns.append({"q": q["id"], **own, "marks": graded["marks"], "judge_cost": graded["cost"],
                      "error": bool(out.get("is_error")), "reply": str(out.get("result") or "")})  # --out only
    keys = ("in", "out", "cache_read", "cache_write", "cost_list_usd")
    total = {k: round(sum(t[k] for t in turns), 6) for k in keys}
    marks = {m: sum(int(t["marks"].get(m, 0) or 0) for t in turns) for m in ("must", "p1", "p2", "plain")}
    row = {"t": time.strftime("%Y-%m-%dT%H:%M:%S"), "repo": repo.as_posix(), "arm": arm, "model": model,
           "sheet": sheet, "q": f"chain{len(turns)}", "run": run_no, "marks": marks, **total, "turns": len(turns),
           "per_turn_cost": [round(t["cost_list_usd"], 6) for t in turns],
           "per_turn_out": [t["out"] for t in turns], "measure_cost_usd": round(sum(t["judge_cost"] for t in turns), 6),
           "usage_from": "modelUsage", "resume_fix": True, "wall_s": round(time.time() - start),
           "error": any(t["error"] for t in turns)}
    return {"row": row, "turns": turns}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--arms", type=Path, required=True)
    ap.add_argument("--only", default="plain,ultra,core,gate")
    ap.add_argument("--runs", type=int, default=3)
    ap.add_argument("--model", default="sonnet")
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--usage", type=Path, default=rx.USAGE)
    ap.add_argument("--sheets", default=",".join(SHEETS), help="the sheets, in order (2026-11-29: add reader-exam-steps.toml)")
    a = ap.parse_args()
    sheets = tuple(a.sheets.split(","))
    sheet = "chain " + " ".join(f"{n} {(rx.HERE / n).stat().st_size}" for n in sheets)
    empty = a.arms / "_judge"
    empty.mkdir(exist_ok=True)
    arms = a.only.split(",")
    jobs = [(arms[(i + n) % len(arms)], n) for n in range(a.runs) for i in range(len(arms))]
    with ThreadPoolExecutor(a.workers) as pool, open(a.out, "a", encoding="utf-8") as out, \
            open(a.usage, "a", encoding="utf-8") as rows:
        for got in pool.map(lambda job: chain(job[0], a.arms / job[0], a.model, empty, sheet, job[1], sheets), jobs):
            rows.write(json.dumps(got["row"]) + "\n")
            out.write(json.dumps(got) + "\n")
            rows.flush(), out.flush()
            r = got["row"]
            print(r["arm"], r["run"], r["out"], round(r["cost_list_usd"], 4), r["marks"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
