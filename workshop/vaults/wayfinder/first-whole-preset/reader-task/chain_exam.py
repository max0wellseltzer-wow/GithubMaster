"""Ticket 22-E2: many replies in ONE session. Does a reply style's one-time cost pay back over a long talk?

    python chain_exam.py --arms <dir with one repo per arm> --only plain,ultra,core,gate [--runs N] [--model M]

Every question of reader-exam.toml and reader-exam-2.toml, in one fixed order, is asked as the next turn of one
headless session (`--resume`), each with its own context. Each reply is judged as reader_exam.py judges it (same
judge, same marks). No follow-ups: this measures what the style costs per reply once its load is shared. Each
turn's own share is its running total minus the turns before (`--resume` reports the whole session so far).
One JSON row per session to workshop/bench/usage.txt, sheet `chain <both sheets' sizes>`.

--live (2026-12-03, from ticket 22-cave): one `claude -p --input-format stream-json` process per session, fed the
turns one by one, as a person's open session is. Without it every turn is a new `--resume` process, and a resume
fires SessionStart again: every start hook (a preset's packet, a caveman plugin's whole ruleset) is put in once
more on every turn (measured 2026-12-04: within 3% of --live, page 36). Rows from --live carry "live": true.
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

sys.path.insert(0, str(Path(__file__).resolve().parent))
# importing reader_exam wrote __pycache__/ beside the exam, which checkupGHM calls a cache folder among the code
sys.dont_write_bytecode = True
import reader_exam as rx  # noqa: E402

SHEETS = ("reader-exam.toml", "reader-exam-2.toml")


def tasks(sheets: tuple = SHEETS) -> list[dict]:
    return [q for name in sheets for q in tomllib.loads((rx.HERE / name).read_text(encoding="utf-8"))["q"]]


class Live:
    """One open headless session: rx.turn's arguments, but a turn is a line on stdin, not a new --resume process."""

    def __init__(self, arm: str, repo: Path, model: str):
        args = ["--model", model, "--setting-sources", "project,local", "--tools", "",
                "--input-format", "stream-json", "--output-format", "stream-json", "--verbose"]
        args += ["--plugin-dir", str(rx.PLUGIN_DIR[arm])] if arm in rx.PLUGIN_DIR else []
        args += ["--append-system-prompt", rx.NOTOOLS]
        env = {"CLAUDE_CODE_MAX_OUTPUT_TOKENS": "8000", **({"CAVEMAN_DEFAULT_MODE": rx.CAVE[arm]} if arm in rx.CAVE else {})}
        self.p = subprocess.Popen([shutil.which("claude"), "-p", *args], cwd=repo, env={**os.environ, **env},
                                  stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)

    def turn(self, text: str) -> dict:
        """The turn's result event: like `claude -p --output-format json`, its totals are the session's so far."""
        try:
            self.p.stdin.write(json.dumps({"type": "user", "message": {"role": "user", "content": text}}) + "\n")
            self.p.stdin.flush()
        except OSError:
            return {"result": "", "is_error": True}
        for line in self.p.stdout:
            try:
                event = json.loads(line)
            except ValueError:
                continue
            if event.get("type") == "result":
                return event
        return {"result": "", "is_error": True}

    def close(self) -> None:
        try:
            self.p.stdin.close()
            self.p.wait(timeout=60)
        except (OSError, subprocess.TimeoutExpired):
            self.p.kill()


def chain(arm: str, repo: Path, model: str, empty: Path, sheet: str, run_no: int, sheets: tuple = SHEETS,
          live: bool = False) -> dict:
    start, sid, before, turns = time.time(), None, None, []
    session = Live(arm, repo, model) if live else None
    for q in tasks(sheets):
        text = f"Context (what this session already did and read):\n{q['context']}\n\nMax's message:\n{q['prompt']}"
        out = session.turn(text) if session else rx.turn(arm, repo, text, model, resume=sid)
        sid = sid or out.get("session_id")
        so_far = rx.usage(out)
        own = {k: so_far[k] - (before or {}).get(k, 0) for k in so_far}
        before = so_far
        graded = rx.judge(q, str(out.get("result") or ""), empty)
        turns.append({"q": q["id"], **own, "marks": graded["marks"], "judge_cost": graded["cost"],
                      "error": bool(out.get("is_error")), "reply": str(out.get("result") or "")})  # --out only
    if session:
        session.close()
    keys = ("in", "out", "cache_read", "cache_write", "cost_list_usd")
    total = {k: round(sum(t[k] for t in turns), 6) for k in keys}
    marks = {m: sum(int(t["marks"].get(m, 0) or 0) for t in turns) for m in ("must", "p1", "p2", "plain")}
    row = {"t": time.strftime("%Y-%m-%dT%H:%M:%S"), "repo": repo.as_posix(), "arm": arm, "model": model,
           "sheet": sheet, "q": f"chain{len(turns)}", "run": run_no, "marks": marks, **total, "turns": len(turns),
           "per_turn_cost": [round(t["cost_list_usd"], 6) for t in turns],
           "per_turn_out": [t["out"] for t in turns], "measure_cost_usd": round(sum(t["judge_cost"] for t in turns), 6),
           "usage_from": "modelUsage", "resume_fix": True, "live": live, "wall_s": round(time.time() - start),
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
    ap.add_argument("--live", action="store_true", help="one open session per run, not a --resume process per turn")
    a = ap.parse_args()
    sheets = tuple(a.sheets.split(","))
    sheet = "chain " + " ".join(f"{n} {(rx.HERE / n).stat().st_size}" for n in sheets)
    empty = a.arms / "_judge"
    empty.mkdir(exist_ok=True)
    arms = a.only.split(",")
    jobs = [(arms[(i + n) % len(arms)], n) for n in range(a.runs) for i in range(len(arms))]
    with ThreadPoolExecutor(a.workers) as pool, open(a.out, "a", encoding="utf-8") as out, \
            open(a.usage, "a", encoding="utf-8") as rows:
        for got in pool.map(lambda job: chain(job[0], a.arms / job[0], a.model, empty, sheet, job[1], sheets, a.live), jobs):
            rows.write(json.dumps(got["row"]) + "\n")
            out.write(json.dumps(got) + "\n")
            rows.flush(), out.flush()
            r = got["row"]
            print(r["arm"], r["run"], r["out"], round(r["cost_list_usd"], 4), r["marks"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
