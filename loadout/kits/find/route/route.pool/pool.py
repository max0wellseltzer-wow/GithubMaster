"""route.pool: one helper a top folder, in parallel; the cards are merged and their summed cost printed.

    python .claude/hooks/pool.py run --task "<question>" --cmd "<helper start line>" [--repo R]
    python pool.py --selftest

For each top-level folder of the repo (hidden folders and node_modules left out) the --cmd line is started at the
same time in a shell, with GHM_FOLDER (the folder) and GHM_TASK (the question) in its environment. The line must
print `claude -p --output-format json`: `result` is the folder's card, `total_cost_usd` its cost. Output: one
`## folder` section per card in folder order, then `N helpers, summed cost $X`. A helper that fails or prints no
JSON is shown as FAILED, never dropped. WARM: with three folders or more the first helper runs alone and the rest
start when it ends, so one helper writes the shared start of the prompt to the cache and the others read it (measured
2026-12-18, workshop/research/2026-12-18_burst-control/bench/poolwarm.py: 4 haiku helpers on a 20 KB brief nobody had
cached, $0.0064 and $0.0063 all together, $0.0026 and $0.0025 first alone, -60%, for 1 to 2 seconds more). Run one bench at a time (ticket 18). Core only: it starts the helpers and
merges; it does not build briefs (fractal_helper.py brief does that).
Carries the live-helper cap (6 at once, --cap N or GHM_POOL_CAP to change) from route.fanout (folded 2026-12-18). The slot
leak fanout had on a crashed helper is fixed here: a helper that raises (not just exits non-zero) is shown as FAILED and its
slot is free for the next folder. Cost: none beyond the cap.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

CAP = 6
SKIP = {"node_modules", "__pycache__"}


def pool_folders(repo: Path) -> list[str]:
    return sorted(p.name for p in repo.iterdir() if p.is_dir() and not p.name.startswith(".") and p.name not in SKIP)


def pool_one(command: str, repo: Path, folder: str, task: str) -> tuple[str, float | None]:
    env = {**os.environ, "GHM_FOLDER": folder, "GHM_TASK": task}
    try:
        done = subprocess.run(command, shell=True, cwd=str(repo), env=env, capture_output=True, text=True, encoding="utf-8",
                              errors="replace")
    except Exception as err:  # a crashed helper must not take the run, or its slot, down with it
        return f"FAILED (crashed): {type(err).__name__}: {str(err)[:200]}", None
    try:
        got = json.loads(done.stdout)
        return str(got["result"]).strip(), float(got.get("total_cost_usd") or 0)
    except (ValueError, KeyError, TypeError):
        return f"FAILED (exit {done.returncode}): {(done.stderr or done.stdout).strip()[:200]}", None


def pool_run(repo: Path, task: str, command: str, warm: bool = True, cap: int = 0) -> str:
    """warm: the first helper runs alone and the rest start when it ends. Helpers started together each write the
    shared start of their prompt to the cache; after one has written it the others read it at a tenth of the price
    (WARM in the docstring above). It costs the first helper's seconds, so it is skipped under three folders.
    cap: the most helpers live at once (0: GHM_POOL_CAP, else CAP)."""
    folders = pool_folders(repo)
    cap = cap if cap > 0 else int(os.environ.get("GHM_POOL_CAP", "") or CAP)
    first = [pool_one(command, repo, folders[0], task)] if warm and len(folders) > 2 else []
    rest = folders[len(first):]
    with ThreadPoolExecutor(max_workers=max(1, min(len(rest), cap))) as pool:
        got = first + list(pool.map(lambda f: pool_one(command, repo, f, task), rest))
    cost = sum(c for _, c in got if c is not None)
    parts = [f"## {f}\n{text}" for f, (text, _) in zip(folders, got)]
    unknown = sum(1 for _, c in got if c is None)
    parts.append(f"{len(folders)} helpers, summed cost ${cost:.4f}" + (f" ({unknown} failed, cost unknown)" if unknown else ""))
    return "\n\n".join(parts)


def selftest() -> int:
    repo = Path(tempfile.mkdtemp())
    for name in ("alpha", "beta", ".hidden", "node_modules"):
        (repo / name).mkdir()
    code = ("import json,os,sys;f=os.environ['GHM_FOLDER'];"
            "sys.exit(3) if f=='beta' and os.environ.get('BREAK') else None;"
            "print(json.dumps({'result':'card of '+f+' for '+os.environ['GHM_TASK'],'total_cost_usd':0.25}))")
    command = f'"{sys.executable}" -c "{code}"'
    out = pool_run(repo, "q1", command)
    for name in ("gamma", "delta"):
        (repo / name).mkdir()
    stamp = ("import json,os,time;f=os.environ['GHM_FOLDER'];a=time.time();time.sleep(0.3);"
             "print(json.dumps({'result':f+' %f %f'%(a,time.time()),'total_cost_usd':0}))")
    spans = lambda warm: [tuple(map(float, line.split()[1:])) for line in  # noqa: E731
                          pool_run(repo, "q", f'"{sys.executable}" -c "{stamp}"', warm).splitlines() if line[:1].isalpha()]
    w, c = spans(True), spans(False)
    bad_warm = ["the first helper did not end before the others started"] * (not all(w[0][1] <= s for s, _ in w[1:]))
    bad_warm += ["the others did not run together"] * (max(s for s, _ in w[1:]) >= min(e for _, e in w[1:]))
    bad_warm += ["warm=False did not start all together"] * (max(s for s, _ in c) >= min(e for _, e in c))
    for name in ("gamma", "delta"):
        (repo / name).rmdir()
    bad = ["folders wrong"] * (pool_folders(repo) != ["alpha", "beta"])
    bad += bad_warm
    bad += ["cards not merged in order"] * ("## alpha\ncard of alpha for q1\n\n## beta\ncard of beta for q1" not in out)
    bad += ["cost not summed"] * ("2 helpers, summed cost $0.5000" not in out)
    os.environ["BREAK"] = "1"
    broken = pool_run(repo, "q1", command)
    bad += ["a failed helper was dropped"] * ("## beta\nFAILED" not in broken or "1 failed" not in broken)
    import threading
    import time
    for name in ("c1", "c2", "c3", "c4", "c5"):
        (repo / name).mkdir()
    seen, now, lock, real = [], [0], threading.Lock(), pool_one

    def counting(command, repo, folder, task):
        with lock:
            now[0] += 1
            seen.append(now[0])
        time.sleep(0.05)
        with lock:
            now[0] -= 1
        return "ok", 0.0

    globals()["pool_one"] = counting
    pool_run(repo, "q", "x", cap=2)
    globals()["pool_one"] = real
    bad += [f"{max(seen)} helpers live at once, cap was 2"] * (max(seen) > 2)
    bad += ["the cap never let two run at once"] * (max(seen) < 2)
    real_run = subprocess.run

    def crash(*a, **k):
        if k["env"].get("GHM_FOLDER") == "beta":
            raise OSError("spawn failed")
        return real_run(*a, **k)

    subprocess.run = crash
    try:
        os.environ.pop("BREAK", None)
        crashed = pool_run(repo, "q1", command, cap=1)
    finally:
        subprocess.run = real_run
    bad += ["a crashed helper took the run down or was dropped"] * ("## beta\nFAILED (crashed)" not in crashed)
    bad += ["helpers after a crashed one did not run"] * ("## c5\ncard of c5" not in crashed)
    for item in bad:
        print("  " + item)
    print("route.pool FAILED" if bad else "route.pool OK")
    return 1 if bad else 0


if __name__ == "__main__":
    args = sys.argv[1:]
    if args[:1] == ["--selftest"]:
        sys.exit(selftest())
    opt = lambda name: args[args.index(name) + 1] if name in args and args.index(name) + 1 < len(args) else ""
    if args[:1] == ["run"] and opt("--task") and opt("--cmd"):
        print(pool_run(Path(opt("--repo") or ".").resolve(), opt("--task"), opt("--cmd")))
        sys.exit(0)
    print(__doc__)
    sys.exit(2)
