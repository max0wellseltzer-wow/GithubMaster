"""Start context per preset: a one-turn session ('Reply OK') in a fresh copy of a repo with the preset applied.
Measures the first request's prompt tokens (input + cache write + cache read) = what every later turn re-reads."""
import json, shutil, subprocess, sys, tempfile
from pathlib import Path

sys.path.insert(0, "/home/user/GithubMaster/workshop/bench")
import benchGHM  # noqa: E402
sys.path.insert(0, "/tmp/claude-0/s/191553180565/scratchpad"); import hybrids  # noqa

repo = Path(sys.argv[1]); arms = sys.argv[2:]
for arm in arms:
    with tempfile.TemporaryDirectory() as t:
        c = Path(t) / "r"
        shutil.copytree(repo, c, symlinks=True)
        hybrids.apply(arm, c)
        out = subprocess.run(["claude", "-p", "Reply with the single word OK.", "--model", "haiku", "--max-turns", "1",
                              "--output-format", "stream-json", "--verbose", "--no-session-persistence",
                              "--setting-sources", "project,local", "--strict-mcp-config",
                              *(["--mcp-config", str(c / ".mcp.json")] if (c / ".mcp.json").is_file() else [])],
                             cwd=c, capture_output=True, text=True, stdin=subprocess.DEVNULL)
        first = None
        for line in out.stdout.splitlines():
            try:
                e = json.loads(line)
            except ValueError:
                continue
            if e.get("type") == "assistant" and first is None:
                u = e["message"].get("usage", {})
                first = u.get("input_tokens", 0) + u.get("cache_creation_input_tokens", 0) + u.get("cache_read_input_tokens", 0)
            if e.get("type") == "system" and e.get("subtype") == "init" :
                tools = len(e.get("tools", [])); skills = len(e.get("skills", []) or []); mcp = len(e.get("mcp_servers", []) or [])
        print(json.dumps({"repo": repo.name, "arm": arm, "start_tokens": first, "tools": tools, "skills": skills, "mcp": mcp}), flush=True)
