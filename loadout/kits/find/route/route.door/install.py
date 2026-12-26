"""route.door: registers GithubMaster's MCP server in a workspace's .mcp.json: six core tools and one door (ghm_tool) to the rest of the read-only ghm surface.

Why: a session that wants GHM's answers runs `ghm ...` through Bash (and in a cloud session `ghm` was not on PATH),
or opens loadout/ to find a piece. The server (apps/mcp/ghm_mcp.py) answers ghm_status, ghm_doctor, ghm_plan,
ghm_usage, ghm_pulse and ghm_find_piece (the pieces, found from plain words), and ghm_tool reaches every other
read-only command: Deck's door pattern (deck/interfaces/mcp.py), so tools/list stays at 2,142 bytes (its selftest).
What it adds: the "ghm" entry of <repo>/.mcp.json (settings_merge.mcp_server). In GithubMaster itself the path is
under ${CLAUDE_PROJECT_DIR}, so any clone runs it; elsewhere it names this PC's GithubMaster. A ghm-lean plugin
user gets the same server from the plugin (loadout/plugins/ghm-lean/mcp.json) and needs no install.
Cost every session: tools/list 2,142 bytes once the server is approved; 0 per turn until a tool is called.
Measured: tools/list bytes measured by `python -B apps/mcp/ghm_mcp.py --selftest`; a session's use not measured.

    python -B install.py <repo>          adds; safe to run twice
    python -B install.py --selftest      proves it on a temp folder; exit 0 means it works
"""

import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
LOADOUT = next(p for p in HERE.parents if p.name == "loadout")
sys.path.insert(0, str(LOADOUT))
import settings_merge  # noqa: E402

SERVER = LOADOUT.parent / "apps" / "mcp" / "ghm_mcp.py"


def spec(repo: Path) -> dict:
    repo = Path(repo).resolve()
    inside = SERVER.resolve().is_relative_to(repo)
    path = "${CLAUDE_PROJECT_DIR:-.}/" + SERVER.resolve().relative_to(repo).as_posix() if inside else SERVER.as_posix()
    return {"command": "python", "args": ["-B", path]}


def install(repo: Path) -> None:
    if not Path(repo).is_dir():
        raise SystemExit(f"REFUSED: {repo} is not a folder.")
    if not SERVER.is_file():
        raise SystemExit(f"REFUSED: {SERVER} is missing. Nothing was written.")
    settings_merge.mcp_server(Path(repo).resolve(), "ghm", spec(repo))


def selftest() -> int:
    import tempfile
    bad, repo = [], Path(tempfile.mkdtemp())
    (repo / "keep").mkdir()
    (repo / ".mcp.json").write_text('{"mcpServers": {"other": {"command": "x"}}}', encoding="utf-8")
    install(repo)
    install(repo)
    got = json.loads((repo / ".mcp.json").read_text(encoding="utf-8"))["mcpServers"]
    bad += ["another server was lost"] * ("other" not in got)
    bad += [f"ghm server not registered: {got.get('ghm')}"] * (got.get("ghm", {}).get("args", [""])[-1] != SERVER.as_posix())
    own = spec(LOADOUT.parent)["args"][-1]
    bad += [f"in GithubMaster the path is not portable: {own}"] * (own != "${CLAUDE_PROJECT_DIR:-.}/apps/mcp/ghm_mcp.py")
    try:
        install(repo / "ghost")
        bad.append("a path that is no folder was not refused")
    except SystemExit:
        pass
    served = subprocess.run([sys.executable, "-B", str(SERVER), "--selftest"], capture_output=True, text=True, timeout=300)
    bad += [f"the server's own selftest: {served.stdout.strip()[-200:]}"] * (served.returncode != 0)
    for item in bad:
        print("  " + item)
    print("route.door FAILED" if bad else "route.door OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("route.door installed")
