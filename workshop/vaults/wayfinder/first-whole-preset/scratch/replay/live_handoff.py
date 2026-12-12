"""Live: does the size check of cache.handoff hold a real session's stop and get a handoff file written?

    python live_handoff.py <GithubMaster>/loadout [model]

A fresh folder with the piece installed; one headless session told only to say "ready". The size is set to 1,000
tokens for this run, so any conversation is over it. Printed: whether the stop was held, the files written, the
handoff's first lines, the run's usage.
"""
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

loadout, model = Path(sys.argv[1]), (sys.argv[2] if len(sys.argv) > 2 else "haiku")
repo = Path(__file__).parent / "live-handoff"
shutil.rmtree(repo, ignore_errors=True)
repo.mkdir()
subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
subprocess.run([sys.executable, "-B", str(loadout / "kits/limit/cache/cache.handoff/install.py"), str(repo)], check=True)
done = subprocess.run(
    [shutil.which("claude"), "-p", "My ask for this session: use the Write tool to make a file named probe.txt holding the word ok, then reply with the single word ready.", "--model", model, "--setting-sources", "project",
     "--allowedTools", "Write", "Bash(mkdir*)", "--output-format", "stream-json", "--verbose", "--max-turns", "30",
     "--strict-mcp-config", "--disable-slash-commands"],
    cwd=repo, stdin=subprocess.DEVNULL, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=900,
    env={**{k: v for k, v in os.environ.items() if k != "ANTHROPIC_API_KEY" and "COMPACT" not in k}, "GHM_HANDOFF_SIZE": "1000"})
(repo / "stream.jsonl").write_text(done.stdout, encoding="utf-8")
held, result = 0, {}
for line in done.stdout.splitlines():
    try:
        event = json.loads(line)
    except ValueError:
        continue
    if "cache.handoff:" in line and event.get("type") in ("user", "system"):
        held += 1
    if event.get("type") == "assistant":
        for block in (event.get("message") or {}).get("content") or []:
            if block.get("type") == "tool_use":
                print("called", block.get("name"), json.dumps(block.get("input"))[:150])
            elif block.get("type") == "text" and block.get("text", "").strip():
                print("said:", block["text"].strip()[:200].replace("\n", " | "))
    if event.get("type") == "result":
        result = event
notes = [p for p in repo.rglob("*.md") if ".claude" not in p.parts]
print("events carrying the hook's instruction:", held, "| handoff files written:", [p.relative_to(repo).as_posix() for p in notes])
for path in notes[:1]:
    print("--- first lines ---\n" + "\n".join(path.read_text(encoding="utf-8", errors="replace").splitlines()[:22]))
print("cost_usd", result.get("total_cost_usd"), "| turns", result.get("num_turns"), "| exit", done.returncode, "| stderr:", done.stderr[-200:].strip())
