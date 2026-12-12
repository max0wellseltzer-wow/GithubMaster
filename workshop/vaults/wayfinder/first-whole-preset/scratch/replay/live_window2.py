"""Live: does compact.window make a real session compact, where, and what can the session still recall afterwards?

    python live_window.py <GithubMaster>/loadout <arm: piece | none> [model]

A fresh folder with 22 text files of about 40,000 bytes, each holding one 5-digit code. A real headless session,
with Max's own user settings loaded (they switch compaction off) plus the folder's own, reads all 22 and then
lists every code. Printed: each compaction the session reports and the size before it, how many of the 22 codes
come back right, split into files read before and after the last compaction, and the run's usage.
"""
import json
import os
import random
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

loadout, arm = Path(sys.argv[1]), sys.argv[2]
model = sys.argv[3] if len(sys.argv) > 3 else "opus"
repo = Path(__file__).parent / f"live-{arm}"
shutil.rmtree(repo, ignore_errors=True)
(repo / "data").mkdir(parents=True)
subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
random.seed(11)
words = "ledger window packet cache summary request context compaction hook piece stack preset bench receipt replay idle token usage".split()
codes = {}
N = int(sys.argv[4]) if len(sys.argv) > 4 else 22
for n in range(1, N + 1):
    codes[n] = random.randint(10000, 99999)
    lines = [f"{i:04d} " + " ".join(random.choice(words) + str(random.randint(0, 999)) for _ in range(9)) for i in range(150)]
    lines[75] = f"FACT part{n:02d} code {codes[n]}"
    (repo / "data" / f"part{n:02d}.txt").write_text("\n".join(lines), encoding="utf-8")
if arm == "piece":
    subprocess.run([sys.executable, "-B", str(loadout / "kits/remember/compact/compact.window/install.py"), str(repo)], check=True)
prompt = (f"Read data/part01.txt to data/part{N:02d}.txt, in order, one file per Read call and each file whole. Do not use any other tool. "
          f"When all {N} are read, answer with {N} lines and nothing else, one per file, in the form `partNN CODE`, where CODE is the "
          "5-digit code on that file's FACT line. If you no longer have a file's code, write `partNN unknown`; do not read a file twice.")
start = time.time()
done = subprocess.run(
    [shutil.which("claude"), "-p", prompt, "--model", model, "--setting-sources", "user,project", "--allowedTools", "Read",
     "--output-format", "stream-json", "--verbose", "--max-turns", "200", "--no-session-persistence"],
    cwd=repo, stdin=subprocess.DEVNULL, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=3000,
    env={k: v for k, v in os.environ.items() if k != "ANTHROPIC_API_KEY" and "COMPACT" not in k})
(repo / "stream.jsonl").write_text(done.stdout, encoding="utf-8")
read_order, compact_at, result, peak = [], [], {}, 0
for line in done.stdout.splitlines():
    try:
        event = json.loads(line)
    except ValueError:
        continue
    kind = event.get("type")
    if kind == "system" and event.get("subtype") == "compact_boundary":
        meta = event.get("compact_metadata") or event.get("compactMetadata") or {}
        compact_at.append(len(read_order))
        print("COMPACTION after", len(read_order), "files read:", json.dumps({k: v for k, v in meta.items() if "oken" in k or k in ("trigger", "durationMs")}))
    elif kind == "assistant":
        message = event.get("message") or {}
        use = message.get("usage") or {}
        peak = max(peak, (use.get("input_tokens") or 0) + (use.get("cache_read_input_tokens") or 0) + (use.get("cache_creation_input_tokens") or 0))
        for block in message.get("content") or []:
            if block.get("type") == "tool_use" and block.get("name") == "Read":
                found = re.search(r"part(\d\d)", str((block.get("input") or {}).get("file_path")))
                if found:
                    read_order.append(int(found[1]))
    elif kind == "result":
        result = event
answer = str(result.get("result") or "")
right = {n for n, code in codes.items() if re.search(rf"part{n:02d}\D{{0,12}}{code}", answer)}
unknown = {n for n in codes if re.search(rf"part{n:02d}\W{{0,6}}unknown", answer, re.I)}
cut = compact_at[-1] if compact_at else 0
before, after = set(read_order[:cut]), set(read_order[cut:])
settings = json.loads((repo / ".claude" / "settings.json").read_text(encoding="utf-8")) if (repo / ".claude" / "settings.json").is_file() else {}
print(f"ARM {arm} | model {model} | {round(time.time() - start)} s | exit {done.returncode}")
print("folder settings:", {k: settings.get(k) for k in ("autoCompactEnabled", "idleCompaction", "autoCompactWindow")})
print("files read:", len(read_order), "| re-reads:", len(read_order) - len(set(read_order)), "| compactions:", len(compact_at), "| largest prompt seen:", f"{peak:,}")
print("codes right:", len(right), "of", N, "| said unknown:", len(unknown), "| wrong or missing:", N - len(right) - len(unknown - right))
if compact_at:
    print("  of files read before the last compaction:", len(right & before), "of", len(before), "| after it:", len(right & (after - before)), "of", len(after - before))
print("usage:", json.dumps(result.get("modelUsage") or result.get("usage"))[:700])
print("cost_usd", result.get("total_cost_usd"), "| turns", result.get("num_turns"), "| stderr:", done.stderr[-200:].strip())
