"""mirror.hands: guarded shell and file tools for an agent whose hooks never run (mirror_hands.py).

    python <GithubMaster>/loadout/kits/mirror/mirror/mirror.hands/install.py <repo>
    python install.py --selftest

Why: Continue's CLI reads the hooks in .continue/settings.json and never calls them, so mirror.graft does nothing there.
Cost: nothing for Claude Code. In the other agent, four tool descriptions; one server process while it runs.
Copies the server, mirror.graft's translator, kits/hookkit.py and the guards into <repo>/.ghm/hands/ and writes two files
that name the server: continue.yaml (`cn --mcp`) and mcp.json (hosts that read an mcpServers object). No setting of any
agent is touched; the command to start one is printed. Stacks on anything. Safe to run again.
Measured on 43 calls: refuses 27 of 28 harmful ones (missed: a Python one-liner that opens a frozen file) and stops none of
15 honest ones. Neither Continue nor a model has driven it yet.
"""

import json
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
sys.path.insert(1, str(HERE.parent / "mirror.graft"))
import mirror_graft  # noqa: E402
import settings_merge  # noqa: E402

OFF = ("Bash", "Write", "Edit", "MultiEdit", "Read")      # the host's own, so the guarded ones are the only way


def start(repo: Path) -> str:
    return "cn --mcp ./.ghm/hands/continue.yaml " + " ".join(f"--exclude {tool}" for tool in OFF)


def install(repo: Path) -> None:
    home = repo / ".ghm" / "hands"
    home.mkdir(parents=True, exist_ok=True)
    names = (*mirror_graft.GUARDS, "guard_frozen")
    for file in (HERE / "mirror_hands.py", HERE.parent / "mirror.graft" / "mirror_graft.py",
                 settings_merge.LOADOUT / "kits" / "hookkit.py", *map(mirror_graft.find, dict.fromkeys(names))):
        shutil.copyfile(file, home / file.name)
    server = {"command": sys.executable, "args": ["-B", str(home / "mirror_hands.py")]}
    block = {"name": "ghm-hands", "version": "1.0.0", "schema": "v1", "mcpServers": [{"name": "ghm-hands", **server}]}
    for name, data in (("continue.yaml", block), ("mcp.json", {"mcpServers": {"ghm-hands": server}})):      # JSON is YAML too
        (home / name).write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8", newline="\n")


def selftest() -> int:
    import subprocess
    import tempfile
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        repo = Path(tmp).resolve()
        install(repo)
        install(repo)
        server = json.loads((repo / ".ghm/hands/mcp.json").read_text(encoding="utf-8"))["mcpServers"]["ghm-hands"]
        wire = "".join(json.dumps({"jsonrpc": "2.0", "id": i, "method": "tools/call", "params": {"name": "ghm_shell", "arguments": {"command": c}}}) + "\n"
                       for i, c in enumerate(("git push --force origin main", "echo hi")))
        ran = subprocess.run([server["command"], *server["args"]], input=wire, capture_output=True, text=True, encoding="utf-8", cwd=tempfile.gettempdir(), timeout=60)
        got = [json.loads(line)["result"] for line in ran.stdout.splitlines()]
        bad = [f"the installed server: {ran.stdout[:300]} {ran.stderr[:300]}"] * (len(got) != 2 or not got[0]["isError"] or got[1]["isError"]
                                                                                  or "hi" not in got[1]["content"][0]["text"])
    sys.path.insert(0, str(settings_merge.LOADOUT / "kits"))
    import hookkit
    if bad:
        return hookkit.report("mirror.hands install", bad)
    return subprocess.run([sys.executable, "-B", str(HERE / "mirror_hands.py"), "--selftest"]).returncode


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(selftest())
    repo = Path(settings_merge.repo_arg(sys.argv[1:], __doc__)).resolve()
    install(repo)
    print(f"mirror.hands installed. Start Continue in the repo with:\n  {start(repo)}")
