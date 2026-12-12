"""One live haiku session: does trim.pointer's replaced output reach the model after a PowerShell call?"""
import json
import shutil
import subprocess
import sys
from pathlib import Path

loadout, repo = Path(sys.argv[1]), Path(__file__).parent / "probe-ps"
shutil.rmtree(repo, ignore_errors=True)
repo.mkdir()
subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
subprocess.run([sys.executable, "-B", str(loadout / "kits/shrink/trim/trim.pointer/install.py"), str(repo)], check=True)
prompt = ("Call the PowerShell tool once with exactly this command, then answer with the one word done:\n"
          "1..400 | ForEach-Object { \"line $_ \" + ('x' * 40) }")
done = subprocess.run(
    [shutil.which("claude"), "-p", prompt, "--model", "haiku", "--setting-sources", "project", "--allowedTools", "PowerShell",
     "--output-format", "stream-json", "--verbose", "--max-turns", "4", "--no-session-persistence", "--strict-mcp-config",
     "--disable-slash-commands"], cwd=repo, stdin=subprocess.DEVNULL, capture_output=True, text=True, encoding="utf-8",
    errors="replace", timeout=600,
    env={k: v for k, v in __import__("os").environ.items() if k != "ANTHROPIC_API_KEY"})   # the claude.ai login, not a stray key
for line in done.stdout.splitlines():
    try:
        event = json.loads(line)
    except ValueError:
        continue
    for block in (event.get("message") or {}).get("content") or [] if isinstance((event.get("message") or {}).get("content"), list) else []:
        if block.get("type") == "tool_use":
            print("called", block.get("name"), json.dumps(block.get("input"))[:160])
        if block.get("type") == "tool_result":
            text = block.get("content") if isinstance(block.get("content"), str) else json.dumps(block.get("content"))
            print("result bytes the model got:", len(text.encode()), "| note present:", "[trim.pointer:" in text)
            print("   ", text[text.find("[trim.pointer:"):][:170] if "[trim.pointer:" in text else text[:170])
    if event.get("type") == "result":
        print("cost_usd", event.get("total_cost_usd"), "turns", event.get("num_turns"), "answer", str(event.get("result"))[:60])
kept = list((repo / "scratch" / "out").glob("*.txt")) if (repo / "scratch" / "out").is_dir() else []
print("whole outputs kept:", [(p.name, p.stat().st_size) for p in kept])
print("exit", done.returncode, done.stderr[-300:])
